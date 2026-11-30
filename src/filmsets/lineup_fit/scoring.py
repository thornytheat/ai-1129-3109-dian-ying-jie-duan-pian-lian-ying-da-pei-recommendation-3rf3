from math import exp


def utility(film,request,context):
    shortfall=request['minutes']-context['schedule_minutes']
    fill=exp(-abs(shortfall-2)/12)
    complementary = bool(context.get('novel_tone', False))
    return (.40*context['affinity']+.26*context['novel_tone']+.23*fill+.11*film['premiere'],
            {'remaining':shortfall,'program_tone':film['tone'],'tone_complementary':complementary})


def postprocess(ranked, request):
    scenarios=[]
    for offset,movie in enumerate(ranked):
        for next_movie in ranked[offset+1:]:
            left,right=movie.evidence,next_movie.evidence
            span=left['schedule_minutes']+right['schedule_minutes']
            if span>request['minutes'] or left['program_tone']==right['program_tone']:
                continue
            quality=movie.utility+next_movie.utility
            themes=sorted(set(left['motifs'])|set(right['motifs']))
            scenarios.append((quality,len(themes),-span,movie.key,next_movie.key,themes))
    pair=max(scenarios,default=None)
    return {'compatible_pair':pair[3:5] if pair else (), 'paired_motifs':pair[-1] if pair else [],
            'spare_minutes':request['minutes']+pair[2] if pair else request['minutes'],
            'single_screening_fallback':ranked[0].key if ranked else None}
