def screen(film,request,context):
    expected=film['duration']+2+2*film['changes']
    context['schedule_minutes']=expected
    checks=[(bool(context['motifs']),'主题不匹配'),(request['country'] in film['rights'],'本地无放映授权'),
            (film['format'] in request['projection'],'场地格式不支持'),(expected<=request['minutes'],'联映超时'),
            (film['cert']<=request['max_cert'],'超年龄级别'),(film['captioned'] or not request['captions'],'缺可用字幕')]
    return [reason for passes,reason in checks if not passes]


def collection_requirements(film, curatorial_brief, context):
    return {'minutes_to_recover':max(0,context['schedule_minutes']-curatorial_brief['minutes']),
            'territory_available':film['rights'],'delivery_format':film['format'],'scene_changes':film['changes'],
            'needs_caption_copy':curatorial_brief['captions'] and not film['captioned']}
