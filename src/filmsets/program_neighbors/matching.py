from ..curatorial_brief.service import tokenize, fragments
from collections import Counter
from math import log1p


def lexical(request, records):
    if not request.terms:
        return {}
    required=Counter(span.term for span in request.terms)
    query_phrase=fragments(request.text.strip())[0]
    scores={}
    for record in records:
        title=Counter(token.term for token in tokenize(record.title))
        body=Counter(token.term for token in tokenize(record.index_text))
        matched=required.keys() & (title.keys()|body.keys())
        if not matched:
            continue
        exact=bool(query_phrase and query_phrase in fragments(record.index_text)[0])
        cover=sum(min(required[t],title[t]+body[t]) for t in sorted(matched))/sum(required.values())
        specificity=sum(1/(1+log1p(body[t])) for t in sorted(matched) if title[t])/len(required)
        scores[record.key]=cover+.35*specificity+.25*exact
    if any(not 0<=value<=1.60 for value in scores.values()):
        raise ValueError("关键词评分超出预期范围")
    return scores


def signal(film,request,world):
    motifs=set(film['motifs']).intersection(request['motifs'])
    new_tone=film['tone'] not in request['existing']
    count=len(motifs)
    if not count:
        return 0,{'motifs':[],'novel_tone':new_tone,'affinity':0}
    affinity=(2*count)/(len(set(film['motifs']))+max(1,len(set(request['motifs']))))
    captions_fit=int(film.get('captioned',False)==request.get('captions',False))
    local_rights=int(request.get('country') in film.get('rights',()))
    weight=.84+.09*captions_fit+.07*local_rights
    return weight*affinity*(1+.2*new_tone),{'motifs':sorted(motifs),'novel_tone':new_tone,'affinity':affinity}
