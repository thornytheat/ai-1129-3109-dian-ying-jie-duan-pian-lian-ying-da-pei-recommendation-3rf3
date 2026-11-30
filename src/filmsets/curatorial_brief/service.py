from .contracts import RequestError,ProgramBrief
from .parsing import tokenize,typed,instant,fragments,progress,MAX_TEXT

FIELD_RULES={'motifs': ('tags', '主题'),
 'existing': ('tags', '已排片型'),
 'country': ('text', '放映地'),
 'projection': ('tags', '场地格式'),
 'minutes': ('int', '剩余分钟'),
 'max_cert': ('int', '年龄级别'),
 'captions': ('bool', '必须有字幕')}
BUSINESS_LIMITS={'minutes': (1, 240), 'max_cert': (0, 21)}


def limit_top_k(value):
    if type(value) is int and 1<=value<=30:
        return value
    raise ValueError('应为 1 至 30 的整数')


def limit_search_phrase(value):
    if isinstance(value,str) and len(value)<=MAX_TEXT:
        return value
    raise ValueError('检索文本无效或超长')


def attempt(check,value,name,violations,fallback=None):
    try:
        return check(value)
    except ValueError as reason:
        violations[name]=str(reason)
        return fallback


def verify_attributes(form,issues):
    if not isinstance(form,dict):
        issues['criteria']='业务条件应为对象'
        return {}
    accepted={}
    for key in sorted(form.keys()-FIELD_RULES.keys()):
        issues.setdefault(key,'未知业务条件')
    for key,(kind,name) in FIELD_RULES.items():
        if key not in form:
            issues[key]='缺少'+name
            continue
        result=attempt(lambda value:typed(value,kind),form[key],key,issues)
        if result is None:
            continue
        if key in BUSINESS_LIMITS:
            low,high=BUSINESS_LIMITS[key]
            if not low<=result<=high:
                issues[key]=f'{name}超出登记范围'
        accepted[key]=result
    return accepted


def parse(form):
    if not isinstance(form,dict):
        raise RequestError({'request':'应提交 JSON 对象'})
    issues={}
    sizes=attempt(limit_top_k,form.get('top_k',8),'top_k',issues)
    words=attempt(limit_search_phrase,form.get('text',''),'text',issues)
    captured=attempt(instant,form.get('as_of'),'as_of',issues)
    values=verify_attributes(form.get('criteria'),issues)
    watched=progress(form,issues)
    if issues:
        raise RequestError(issues)
    verify_business_fields(values)
    return ProgramBrief(words,captured,values,tokenize(words),sizes,watched)


def describe_request(packet):
    spans=({'term':t.term,'offset':[t.start,t.end],'excerpt':packet.text[t.start:t.end]} for t in packet.terms)
    return {'text':packet.text,'criteria':packet.curatorial_brief,'top_k':packet.top_k,'as_of':packet.as_of.isoformat(),
            'seen':sorted(packet.seen),'terms':list(spans)}

def verify_business_fields(business):
    invalid={}
    if not business['projection']:
        invalid['projection']='必须登记至少一种可播放格式'
    if invalid:
        raise RequestError(invalid)
