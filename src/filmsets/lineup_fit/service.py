from collections import Counter
from dataclasses import replace
from math import isfinite
from .contracts import FilmPick,Selection
from .scoring import utility,postprocess

BUSINESS_MIX=0.84
REPEAT_COST=0.06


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


def select(brief,eligibility):
    full=tuple(interleave(eligible_options(eligibility,brief.curatorial_brief)))
    chosen,overflow=full[:brief.top_k],full[brief.top_k:]
    return Selection(chosen,overflow,postprocess(chosen,brief.curatorial_brief))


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
