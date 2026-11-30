from collections import Counter
from dataclasses import replace
from math import exp,isfinite
from .contracts import FilmPick,Selection
from .scoring import utility,postprocess

BUSINESS_MIX=0.84
REPEAT_COST=0.06
OLD_WEIGHT=2.0
THEME_WEIGHT=4.0
SPREAD=3.0


def eligible_options(eligibility,brief):
    for film in eligibility.admitted:
        evidence=film.evidence.copy()
        value,calc=utility(film.business_row,brief,evidence)
        if not isfinite(value) or value<0 or value>1+1e-10:
            raise ValueError(f'无效可比得分 {film.key}')
        confidence=value*BUSINESS_MIX+film.relevance*(1-BUSINESS_MIX)
        evidence.update(calc)
        yield FilmPick(film.key,film.title,film.group,film.revision,confidence,film.relevance,value,evidence)


def interleave(options):
    waiting=dict((option.key,option) for option in options)
    seen=Counter()
    while waiting:
        rates={ref:film.score-REPEAT_COST*min(seen[film.group],2) for ref,film in waiting.items()}
        ref=min(rates,key=lambda key:(-rates[key],-waiting[key].utility,key))
        choice=waiting.pop(ref)
        info=choice.evidence|{'same_source_before':seen[choice.group]}
        yield replace(choice,score=max(0,rates[ref]),evidence=info)
        seen[choice.group]+=1


def carried(options,brief):
    """已看进度按短片标识核对：同一部片换过版本也不再入榜。"""
    watched=set(brief.seen)
    return tuple(option for option in options if option.key not in watched)


def theme_score(option):
    """主题互补：命中的策展主题数，加上是否带来尚未排过的片型。"""
    evidence=option.evidence
    return len(evidence.get('motifs',()))+.5*bool(evidence.get('novel_tone'))


def continuation(options,brief):
    """续页：旧榜余项沿原榜接续，新获授权片凭主题互补争取更靠前的位置。"""
    remainder=list(options)
    if len(remainder)<2:
        return tuple(remainder),()
    baseline_rank={option.key:index for index,option in enumerate(remainder,1)}
    theme_rank={option.key:index for index,option in
                enumerate(sorted(remainder,key=lambda option:(-theme_score(option),-option.utility,option.key)),1)}
    mass=OLD_WEIGHT+THEME_WEIGHT

    def fused(option):
        return (OLD_WEIGHT*exp(-(baseline_rank[option.key]-1)/SPREAD)
                +THEME_WEIGHT*exp(-(theme_rank[option.key]-1)/SPREAD))/mass

    ranked=sorted(remainder,key=lambda option:(-fused(option),option.key))
    placed=[]
    for position,option in enumerate(ranked,1):
        info=option.evidence|{'continuation_rank':position,'baseline_rank':baseline_rank[option.key],
                              'theme_rank':theme_rank[option.key]}
        placed.append(replace(option,score=min(1,fused(option)),evidence=info))
    return tuple(placed[:brief.top_k]),tuple(placed[brief.top_k:])


def select(brief,eligibility):
    full=tuple(interleave(eligible_options(eligibility,brief.curatorial_brief)))
    watched=set(brief.seen)
    available=carried(full,brief)
    withheld=tuple(option for option in full if option.key in watched)
    if brief.top_k<len(available) and watched:
        chosen,tail=continuation(available,brief)
    else:
        chosen,tail=available[:brief.top_k],available[brief.top_k:]
    return Selection(chosen,tail,postprocess(chosen,brief.curatorial_brief),withheld)


def text_baseline(eligibility,recall,cutoff):
    supported=frozenset(film_pick.key for film_pick in eligibility.admitted)
    indices=(key for key in recall.channels.get('text',()) if key in supported)
    from itertools import islice
    return list(islice(indices,cutoff))

TRADEOFF_FIELDS = (('remaining', 'unused_show_minutes'), ('program_tone', 'screening_category'))


def shortlist_tradeoffs(selection):
    cards=[]
    offering=selection.ordered
    for idea in offering:
        entry={'candidate':idea.key,'group':idea.group}
        for key, label in TRADEOFF_FIELDS:
            entry[label]=idea.evidence[key]
        entry['rank_score']=round(idea.score,6)
        entry['business_weight']=round(idea.utility,6)
        cards.append(entry)
    if not offering:
        return {'leading':None,'score_margin':None,'review_options':[]}
    lead,*remaining=offering
    margin=max(0,lead.score-remaining[0].score) if remaining else None
    return {'leading':lead.key,'score_margin':round(margin,6) if margin is not None else None,
            'review_options':cards,'fallback_sources':sorted({film_pick.group for film_pick in remaining if film_pick.group!=lead.group})}
