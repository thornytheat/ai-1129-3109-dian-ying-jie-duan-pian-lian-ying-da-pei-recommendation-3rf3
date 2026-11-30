from copy import deepcopy

import pytest

from filmsets.curatorial_brief.contracts import RequestError
from filmsets.curatorial_brief.service import parse
from filmsets.flow import run_search
from filmsets.settings import case_records,source_records


def base_request(**changes):
    payload=deepcopy(case_records()[0]['request'])
    payload.update(changes)
    return payload


def screening(film_id,title,index_text,facts,revision=1,published='2026-11-20T08:00:00+08:00',effective_to=None,status='live'):
    return {'id':film_id,'revision':revision,'published_at':published,'effective_from':'2026-11-20T08:00:00+08:00',
            'effective_to':effective_to,'status':status,'title':title,'index_text':index_text,'group':'校验厂牌','facts':facts}


RIVER={'motifs':['河岸'],'tone':'剧情','rights':['CN'],'format':'MP4','duration':16,'cert':6,
       'captioned':True,'premiere':False,'changes':0}


def test_rewatched_title_never_returns_even_when_revised():
    # 看过的短片换了版本也不能再入榜
    ledger=source_records()
    first=run_search(base_request(top_k=5),ledger).receipt()
    assert first['audit']['selection_order'][1]=='F-1'
    later=base_request(top_k=5,as_of='2026-11-29T15:00:00+08:00',seen=['F-1'])
    revisited=run_search(later,ledger)
    current={row.key:row for row in revisited.view.rows}['F-1']
    assert current.revision==2 and current.title.endswith('午后修订')
    receipt=revisited.receipt()
    shown=[row['id'] for row in receipt['results']+receipt['alternatives']]
    assert 'F-1' not in shown
    assert [row['id'] for row in receipt['withheld']]==['F-1']
    assert receipt['withheld'][0]['revision']==2
    assert receipt['audit']['counts']['withheld']==1



def test_declared_progress_admits_aliases_but_rejects_malformed():
    payload=base_request(watched=['F-5'])
    assert parse(payload).seen==frozenset({'F-5'})
    receipt=run_search(payload,source_records()).receipt()
    assert 'F-5' not in receipt['audit']['selection_order']
    with pytest.raises(RequestError) as error:
        parse(base_request(seen='F-5'))
    assert 'seen' in error.value.errors
    with pytest.raises(RequestError) as error:
        parse(base_request(seen=['F-5',' ']))
    assert error.value.errors=={'seen':'已看记录含无效标识'}


def test_late_revocation_drops_unwatched_title_from_continuation():
    # 迟到的撤权记录一旦生效，没看的片就从续页撤下
    catalog=[screening('R-1','河岸首映','河流 河岸',RIVER),
             screening('R-2','河岸次映','河流 河岸',RIVER),
             screening('R-3','河岸三映','河流 河岸',RIVER)]
    catalog.append(screening('R-3','河岸三映 · 撤权','河流 河岸',RIVER,revision=2,
                             published='2026-11-29T12:30:00+08:00',status='retired'))
    before=run_search(base_request(top_k=2,seen=['R-1']),catalog).receipt()
    assert before['audit']['selection_order']==['R-2','R-3']
    later=run_search(base_request(top_k=2,seen=['R-1'],as_of='2026-11-29T14:00:00+08:00'),catalog).receipt()
    assert later['audit']['selection_order']==['R-2']
    assert later['audit']['counts']['shown']==1
    assert not {'R-3'}&{row['id'] for row in later['results']+later['alternatives']}


def test_continuation_follows_original_order_without_progress():
    # 沿原榜翻：未登记进度时顺序不变，续页紧接第一页
    receipt=run_search(base_request(top_k=2),source_records()).receipt()
    assert receipt['audit']['selection_order']==['F-5','F-1']
    assert [row['id'] for row in receipt['alternatives']]==['F-8']


def test_retried_continuation_is_stable():
    # 放映资料和看片进度没变，重试的续页名单和顺序保持一致
    payload=base_request(top_k=5,seen=['F-5','F-1'])
    initial=run_search(payload,source_records()).receipt()
    flipped=run_search(payload,source_records()[::-1]).receipt()
    assert initial==flipped
    assert initial['audit']['selection_order']==['F-8']


def test_newly_authorized_title_can_outrank_tail_on_theme():
    # 续页位置有限，新获授权的片凭主题互补也可能更合题
    catalog=[screening('T-1','河岸','河流 河岸',RIVER),
             screening('T-2','河岸','河流 河岸',RIVER),
             screening('T-3','河岸','河流 河岸',RIVER)]
    fresh={**RIVER,'motifs':['河岸','城市'],'tone':'纪实','premiere':True}
    catalog.append(screening('T-9','河岸新授权','河流 河岸 城市',fresh,published='2026-11-29T12:00:00+08:00'))
    receipt=run_search(base_request(top_k=2,seen=['T-1'],as_of='2026-11-29T14:00:00+08:00'),catalog).receipt()
    assert receipt['audit']['selection_order'][0]=='T-9'
    assert {row['id'] for row in receipt['withheld']}=={'T-1'}
    assert receipt['results'][0]['evidence']['theme_rank']==1
    assert receipt['results'][0]['evidence']['continuation_rank']==1


def test_page_size_limits_how_many_new_titles_can_jump():
    # 续页位置有限：一页只放得下 top_k 个，新获授权片只在该页内竞争
    catalog=[screening('W-1','河岸','河流 河岸',RIVER),
             screening('W-2','河岸','河流 河岸',RIVER),
             screening('W-3','河岸','河流 河岸',RIVER),
             screening('W-4','河岸','河流 河岸',RIVER)]
    for index in range(2):
        catalog.append(screening(f'N-{index}','河岸新授权','河流 河岸 城市',
                                 {**RIVER,'motifs':['河岸','城市'],'tone':'纪实'},published='2026-11-29T12:00:00+08:00'))
    receipt=run_search(base_request(top_k=2,seen=['W-1'],as_of='2026-11-29T14:00:00+08:00'),catalog).receipt()
    page=[row['id'] for row in receipt['results']]
    assert len(page)==2
    assert set(page)<={'W-2','W-3','W-4','N-0','N-1'}
    later=[row['id'] for row in receipt['alternatives']]
    assert set(later)=={'W-2','W-3','W-4','N-0','N-1'}-set(page)


def test_continuation_keeps_original_order_when_theme_is_flat():
    catalog=[screening('S-1','河岸','河流 河岸',RIVER),
             screening('S-2','河岸','河流 河岸',RIVER),
             screening('S-3','河岸','河流 河岸',RIVER),
             screening('S-4','河岸','河流 河岸',RIVER)]
    receipt=run_search(base_request(top_k=3,seen=['S-1']),catalog).receipt()
    assert receipt['audit']['selection_order']==['S-2','S-3','S-4']
    assert receipt['audit']['counts']['withheld']==1
