from datetime import datetime, timezone
import re
import unicodedata

from .contracts import Span

TOKENS = re.compile(r'[\u3400-\u9fff]|(?:(?![\u3400-\u9fff])[^\W\d_])+|\d+', flags=re.UNICODE)
CJK = re.compile(r'[\u3400-\u9fff]')
MAX_TEXT = 640
MAX_SEEN = 200


def fragments(text):
    cluster_boundaries=[i for i,point in enumerate(text) if i==0 or unicodedata.category(point)[0]!='M']
    cluster_boundaries.append(len(text))
    ranges=list(zip(cluster_boundaries,cluster_boundaries[1:]))
    transforms=[unicodedata.normalize('NFKC',text[a:b]).casefold() for a,b in ranges]
    coordinates=[pair for pair,spelling in zip(ranges,transforms) for _ in spelling]
    return ''.join(transforms),coordinates


def tokenize(text):
    normalized,positions=fragments(text)
    spans=[]
    for token in TOKENS.finditer(normalized):
        start,end=token.span()
        term=token.group()
        spans.append(Span(term,positions[start][0],positions[end-1][1]))
    joined=[]
    for left,right in zip(spans,spans[1:]):
        if left.end==right.start and CJK.fullmatch(left.term) and CJK.fullmatch(right.term):
            joined.append(Span(left.term+right.term,left.start,right.end))
    return tuple(sorted((*spans,*joined),key=lambda span:(span.start,span.end,span.term)))


def instant(value):
    if not isinstance(value,str) or 'T' not in value:
        raise ValueError('需要带时区的 ISO 8601 时间')
    parsed=datetime.fromisoformat(value.replace('Z','+00:00'))
    if parsed.utcoffset() is None:
        raise ValueError('时间必须含时区')
    return parsed.astimezone(timezone.utc)


def typed(value, kind):
    if kind=='text' and isinstance(value,str) and value.strip() and len(value)<=MAX_TEXT:
        return unicodedata.normalize('NFKC',value).strip()
    if kind=='int' and type(value) is int and 0<=value<=1_000_000_000:
        return value
    if kind=='bool' and type(value) is bool:
        return value
    if kind=='tags' and isinstance(value,list) and len(value)<=30:
        if all(isinstance(tag,str) and 0<len(tag.strip())<=80 for tag in value):
            return tuple(dict.fromkeys(unicodedata.normalize('NFKC',tag).strip() for tag in value))
    raise ValueError({'text':'应为非空文本','int':'应为非负整数','bool':'应为布尔值','tags':'应为短文本列表'}[kind])


def identifier(value):
    return isinstance(value,str) and 0<len(value.strip()) and len(value)<=64 and value==value.strip()


PROGRESS_FIELDS=('seen','watched','viewed','exclude')


def declared_progress(form):
    return [name for name in PROGRESS_FIELDS if name in form]


def progress(form, issues):
    """看片进度：按短片标识登记已看内容，换过版本也不应再回榜。"""
    supplied=declared_progress(form)
    if not supplied:
        return frozenset()
    watched=set()
    for name in supplied:
        values=form[name]
        if not isinstance(values,list) or len(values)>MAX_SEEN:
            issues[name]=f'已看记录应为标识列表（至多 {MAX_SEEN} 项）'
            continue
        if not all(identifier(value) for value in values):
            issues[name]='已看记录含无效标识'
            continue
        watched.update(values)
    return frozenset(watched)
