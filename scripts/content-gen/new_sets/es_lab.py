# 세트 1213·1214 가 함께 쓰는 작은 Elasticsearch 흉내 (질의 DSL·집계 일부와 HTTP 서버).
# 샌드박스에는 진짜 Elasticsearch 가 없어서, 학습자가 curl 로 127.0.0.1:9200 에 질의 JSON 을 보내면 이 흉내가 ES 와 같은 꼴로 답한다.
# 채점은 서버를 거치지 않고 이 엔진을 직접 불러, 학습자 질의와 기준 질의의 결과를 setup 데이터와 채점 때 새로 만든 데이터 두 벌에서 비교한다.
# 흉내 범위(학습자에게도 설명에 적는다): 질의 match_all·match·term·terms·range·exists·bool, 정렬·from·size·search_after,
#   집계 terms·date_histogram·range·filter·missing·cardinality·avg·sum·min·max·value_count. 그 밖은 ES 처럼 오류를 돌려준다.
# range 의 날짜 값은 ES 처럼 빠진 성분을 채운다: gte·lt 는 단위의 시작, gt·lte 는 단위의 끝(lte "2026-12-03" → 그날 23:59:59.999,
#   lte "2026-12" → 12월 말일 끝). time_zone(또는 값에 붙은 시간대)의 현지 시각으로 채운 뒤 UTC 로 바꾼다. 날짜 수학(now·||/d 등)은 없다.
# text 필드의 range 는 ES 처럼 색인된 토큰을 글자 순서로 비교한다(정렬·집계만 fielddata 오류).
# 분석은 standard 분석기를 단순화한 규칙(소문자, 영문자·숫자가 아닌 곳에서 자름). 데이터 글자는 이 규칙과 실제 결과가 같은 것만 쓴다.
# terms 집계는 ES 처럼 샤드마다 그 order 로 상위 shard_size(기본 size*1.5+10)개만 모아 합친다(샤드가 여럿일 때). 그래서 근사 오차가 재현된다.
import base64

ENGINE = r'''
import json, re, datetime, zlib, os, math, functools
UTC = datetime.timezone.utc


class EsError(Exception):
    def __init__(self, status, typ, reason):
        Exception.__init__(self, reason)
        self.status, self.typ, self.reason = status, typ, reason


def fail(status, typ, reason):
    raise EsError(status, typ, reason)


def err_body(e):
    return {"error": {"root_cause": [{"type": e.typ, "reason": e.reason}], "type": e.typ, "reason": e.reason}, "status": e.status}


def toks(s):
    return re.findall(r'[a-z0-9]+', str(s).lower())


# strict_date_optional_time: yyyy[-MM[-dd[THH[:mm[:ss[.SSS]]][시간대]]]]. 날짜와 시각 사이는 T 만 받는다
DRE = re.compile(r'^(\d{4})(?:-(\d{2})(?:-(\d{2})(?:T(\d{2})(?::(\d{2})(?::(\d{2})(?:\.(\d{1,9}))?)?)?(Z|[+-]\d{2}:?\d{2})?)?)?)?$')


def tz_min(tz):
    if tz in (None, 'Z', 'UTC', 'Etc/UTC', 'GMT', '+00:00', '+0000'):
        return 0
    if tz == 'Asia/Seoul':
        return 540
    m = re.match(r'^([+-])(\d{2}):?(\d{2})$', str(tz))
    if not m:
        fail(400, 'illegal_argument_exception', 'Unknown time-zone ID: %s' % tz)
    v = int(m.group(2)) * 60 + int(m.group(3))
    return v if m.group(1) == '+' else -v


def to_ms(v, tz=0, up=False):
    """up=True(range 의 gt·lte)면 값에 빠진 성분을 그 단위의 끝으로 채운다(ES 의 round up). 소수 초까지 적었거나 숫자면 그대로"""
    if isinstance(v, bool):
        fail(400, 'parse_exception', 'failed to parse date field [%s]' % v)
    if isinstance(v, (int, float)):
        return int(v)
    s = str(v)
    m = DRE.match(s)
    if not m:
        # 앞 형식(strict_date_optional_time)에 안 맞는 숫자 문자열만 epoch_millis 로 읽는다. 4자리 숫자는 연도다
        if re.match(r'^-?\d+$', s):
            return int(s)
        fail(400, 'parse_exception', 'failed to parse date field [%s] with format [strict_date_optional_time||epoch_millis]' % s)
    y, mo, d, h, mi, se, fr, off = m.groups()
    try:
        dt = datetime.datetime(int(y), int(mo or 1), int(d or 1), int(h or 0), int(mi or 0), int(se or 0), tzinfo=UTC)
    except ValueError:
        fail(400, 'parse_exception', 'failed to parse date field [%s]' % s)
    ms = int(dt.timestamp()) * 1000 + (int((fr + '000')[:3]) if fr else 0)
    if up and not fr:
        if mo is None:
            nx = (dt.replace(year=dt.year + 1) if dt.year < 9999 else None)
        elif d is None:
            nx = dt.replace(year=dt.year + 1, month=1) if dt.month == 12 else dt.replace(month=dt.month + 1)
        else:
            nx = dt + datetime.timedelta(days=1 if h is None else 0, hours=1 if h is not None and mi is None else 0,
                                         minutes=1 if mi is not None and se is None else 0, seconds=1 if se is not None else 0)
        ms = (int(nx.timestamp()) * 1000 if nx else 253402300800000) - 1
    return ms - (tz_min(off) if off else tz) * 60000


def ms_str(ms, tz=0):
    dt = datetime.datetime.fromtimestamp((ms + tz * 60000) / 1000, UTC)
    z = 'Z' if tz == 0 else '%s%02d:%02d' % ('+' if tz > 0 else '-', abs(tz) // 60, abs(tz) % 60)
    return dt.strftime('%Y-%m-%dT%H:%M:%S') + '.%03d' % (ms % 1000) + z


NUM = ('long', 'integer', 'short', 'byte', 'double', 'float')
FIELDDATA = ('Text fields are not optimised for operations that require per-document field data like aggregations and sorting, so these operations are disabled by default. '
             'Please use a keyword field instead. Alternatively, set fielddata=true on [%s] in order to load field data by uninverting the inverted index. Note that this can use significant memory.')


class Index:
    def __init__(self, name, meta, docs):
        self.name, self.meta = name, meta
        self.props = meta['mappings']['properties']
        st = meta.get('settings', {}).get('index', {})
        self.window = int(st.get('max_result_window', 10000))
        self.shards = int(st.get('number_of_shards', 1))
        self.flat = {}
        self.walk(self.props, '')
        self.docs = [(i, d['_id'], d['_source']) for i, d in enumerate(docs)]

    def walk(self, p, pre):
        for k, v in p.items():
            path = pre + k
            if 'properties' in v:
                self.walk(v['properties'], path + '.')
                continue
            self.flat[path] = (v.get('type', 'object'), path)
            for sk, sv in v.get('fields', {}).items():
                self.flat[path + '.' + sk] = (sv.get('type'), path)

    def ftype(self, f):
        return self.flat.get(f, (None, None))[0]

    def vals(self, src, f):
        t, sp = self.flat.get(f, (None, None))
        if t is None:
            return []
        cur = src
        for part in sp.split('.'):
            if not isinstance(cur, dict) or part not in cur:
                return []
            cur = cur[part]
        vs = cur if isinstance(cur, list) else [cur]
        return [x for x in vs if x is not None]


def load(d, name):
    meta = json.load(open(os.path.join(d, name + '.json')))
    docs = [json.loads(l) for l in open(os.path.join(d, name + '.ndjson')) if l.strip()]
    return Index(name, meta, docs)


def norm(ix, f, v, tz=0, up=False):
    """질의 값 하나를 필드 타입의 비교용 값으로. up 은 날짜를 단위의 끝으로 채울지(range 의 gt·lte)"""
    t = ix.ftype(f)
    if t in NUM:
        if isinstance(v, bool):
            fail(400, 'query_shard_exception', 'failed to create query: For input string: "%s"' % v)
        try:
            return float(v)
        except (TypeError, ValueError):
            fail(400, 'query_shard_exception', 'failed to create query: For input string: "%s"' % v)
    if t == 'date':
        return to_ms(v, tz, up)
    if t == 'boolean':
        return str(v).lower()
    if isinstance(v, (dict, list)):
        fail(400, 'parsing_exception', '[term] query does not support array or object values')
    if isinstance(v, bool):
        return 'true' if v else 'false'
    return str(v)


def dv(ix, f, v):
    """문서 값 하나를 비교용 값으로 (정렬·집계·range)"""
    t = ix.ftype(f)
    if t in NUM:
        return float(v)
    if t == 'date':
        return to_ms(v)
    if t == 'boolean':
        return str(v).lower()
    return str(v)


def msm_need(msm, n, name):
    """minimum_should_match 값(정수, 음수, 퍼센트)을 n 개 중 맞아야 할 개수로. ES Queries.calculateMinShouldMatch 와 같은 규칙"""
    m = None if isinstance(msm, bool) else re.match(r'^(-?)(\d+)(%?)$', str(msm).strip())
    if not m:
        fail(400, 'parsing_exception', '[%s] minimum_should_match [%s] is not supported here (use an integer or a percentage)' % (name, msm))
    v = int(m.group(2))
    if m.group(3):
        v = n * v // 100
    need = n - v if m.group(1) else v
    return max(0, need)


def one(name, v):
    if not isinstance(v, dict) or len(v) != 1:
        fail(400, 'parsing_exception', '[%s] query malformed, no start_object after query name' % name)
    return list(v.items())[0]


def ev(ix, src, q):
    if not isinstance(q, dict) or len(q) != 1:
        fail(400, 'parsing_exception', '[query] malformed query, expected a single query object')
    k, v = list(q.items())[0]
    if k == 'match_all':
        return True, 1.0
    if k == 'match':
        f, p = one(k, v)
        if isinstance(p, dict):
            bad = set(p) - {'query', 'operator', 'minimum_should_match', 'boost'}
            if bad or 'query' not in p:
                fail(400, 'parsing_exception', '[match] query does not support [%s]' % (sorted(bad)[0] if bad else 'query'))
            qs, op, msm = p['query'], str(p.get('operator', 'or')).lower(), p.get('minimum_should_match')
        else:
            qs, op, msm = p, 'or', None
        t = ix.ftype(f)
        if t == 'text':
            qt = list(dict.fromkeys(toks(qs)))
            dt = set()
            for x in ix.vals(src, f):
                dt |= set(toks(x))
            n = sum(1 for x in qt if x in dt)
            if op not in ('or', 'and'):
                fail(400, 'parsing_exception', '[match] operator [%s] is not supported' % op)
            need = len(qt) if op == 'and' else max(1, msm_need(msm, len(qt), 'match') if msm is not None else 1)
            return (len(qt) > 0 and n >= need), float(n)
        if t is None:
            return False, 0.0
        want = norm(ix, f, qs)
        return any(dv(ix, f, x) == want for x in ix.vals(src, f)), 1.0
    if k in ('term', 'terms'):
        if k == 'term':
            f, p = one(k, v)
            if isinstance(p, dict):
                if 'value' not in p:
                    fail(400, 'parsing_exception', '[term] query does not support [%s]' % ','.join(p))
                p = p['value']
            ws = [p]
        else:
            items = [(a, b) for a, b in v.items() if a != 'boost']
            if len(items) != 1 or not isinstance(items[0][1], list):
                fail(400, 'parsing_exception', '[terms] query requires a field name and an array of values')
            f, ws = items[0]
        t = ix.ftype(f)
        if t is None:
            return False, 0.0
        if t == 'text':
            dt = set()
            for x in ix.vals(src, f):
                dt |= set(toks(x))
            return any(str(w) in dt for w in ws), 1.0
        want = [norm(ix, f, w) for w in ws]
        return any(dv(ix, f, x) in want for x in ix.vals(src, f)), 1.0
    if k == 'range':
        f, p = one(k, v)
        if not isinstance(p, dict):
            fail(400, 'parsing_exception', '[range] query malformed, no start_object after query name')
        bad = set(p) - {'gt', 'gte', 'lt', 'lte', 'time_zone', 'format', 'boost'}
        if bad:
            fail(400, 'parsing_exception', '[range] query does not support [%s]' % sorted(bad)[0])
        t = ix.ftype(f)
        if t is None:
            return False, 0.0
        tz = tz_min(p.get('time_zone')) if 'time_zone' in p else 0
        b = {op: norm(ix, f, p[op], tz, op in ('gt', 'lte')) for op in ('gt', 'gte', 'lt', 'lte') if op in p}
        # text 는 ES 처럼 색인된 토큰을 글자 순서로 비교한다(경계값은 분석하지 않는다)
        xs = [y for x in ix.vals(src, f) for y in toks(x)] if t == 'text' else [dv(ix, f, x) for x in ix.vals(src, f)]
        for x in xs:
            if ('gt' in b and not x > b['gt']) or ('gte' in b and not x >= b['gte']) or ('lt' in b and not x < b['lt']) or ('lte' in b and not x <= b['lte']):
                continue
            return True, 1.0
        return False, 0.0
    if k == 'exists':
        if not isinstance(v, dict) or 'field' not in v:
            fail(400, 'parsing_exception', '[exists] must be provided with a [field]')
        return len(ix.vals(src, v['field'])) > 0, 1.0
    if k == 'bool':
        if not isinstance(v, dict):
            fail(400, 'parsing_exception', '[bool] query malformed')
        bad = set(v) - {'must', 'filter', 'should', 'must_not', 'minimum_should_match', 'boost'}
        if bad:
            fail(400, 'parsing_exception', '[bool] query does not support [%s]' % sorted(bad)[0])
        L = {c: (v.get(c) if isinstance(v.get(c), list) else ([v[c]] if c in v else [])) for c in ('must', 'filter', 'should', 'must_not')}
        score = 0.0
        for c in L['must']:
            ok, s = ev(ix, src, c)
            if not ok:
                return False, 0.0
            score += s
        for c in L['filter']:
            if not ev(ix, src, c)[0]:
                return False, 0.0
        for c in L['must_not']:
            if ev(ix, src, c)[0]:
                return False, 0.0
        n = 0
        for c in L['should']:
            ok, s = ev(ix, src, c)
            if ok:
                n += 1
                score += s
        msm = v.get('minimum_should_match')
        only_should = L['should'] and not L['must'] and not L['filter']
        need = (1 if only_should else 0) if msm is None else msm_need(msm, len(L['should']), 'bool')
        if only_should:
            need = max(need, 1)   # 필수 조건이 없으면 should 중 하나는 맞아야 한다(Lucene)
        return n >= need, score
    fail(400, 'parsing_exception', 'unknown query [%s]' % k)


def matched(ix, q):
    out = []
    for i, _id, src in ix.docs:
        ok, s = ev(ix, src, q)
        if ok:
            out.append((i, _id, src, s))
    return out


def sort_spec(ix, sort):
    if isinstance(sort, (str, dict)):
        sort = [sort]
    if not isinstance(sort, list):
        fail(400, 'parsing_exception', '[sort] malformed')
    out = []
    for it in sort:
        if isinstance(it, str):
            f, o = it, ('desc' if it == '_score' else 'asc')
        elif isinstance(it, dict) and len(it) == 1:
            f, o = list(it.items())[0]
            if isinstance(o, dict):
                o = o.get('order', 'desc' if f == '_score' else 'asc')
        else:
            fail(400, 'parsing_exception', '[sort] malformed')
        o = str(o).lower()
        if o not in ('asc', 'desc'):
            fail(400, 'illegal_argument_exception', 'Unknown SortOrder [%s]' % o)
        if f not in ('_score', '_doc'):
            t = ix.ftype(f)
            if t is None:
                fail(400, 'query_shard_exception', 'No mapping found for [%s] in order to sort on' % f)
            if t == 'text':
                fail(400, 'illegal_argument_exception', FIELDDATA % f)
        out.append((f, o))
    return out


def sval(ix, h, f, o):
    if f == '_score':
        return h[3]
    if f == '_doc':
        return h[0]
    vs = [dv(ix, f, x) for x in ix.vals(h[2], f)]
    if not vs:
        return None
    return min(vs) if o == 'asc' else max(vs)


def cmpv(a, b, o):
    if a == b:
        return 0
    if a is None:
        return 1
    if b is None:
        return -1
    r = -1 if a < b else 1
    return r if o == 'asc' else -r


def out_sv(ix, f, v):
    if v is None:
        return None
    t = ix.ftype(f) if f not in ('_score', '_doc') else None
    if t == 'date' or (t in NUM and t not in ('double', 'float')) or f == '_doc':
        return int(v)
    return v


def wild(p, x):
    return re.match('^' + '.*'.join(re.escape(t) for t in p.split('*')) + '$', x) is not None


def src_filter(sf):
    """_source 값을 (보낼지, 거를 함수)로. false·true·"패턴"·[패턴...]·{"includes":..., "excludes":...}"""
    if sf is None or sf is True:
        return True, None
    if sf is False:
        return False, None
    if isinstance(sf, str):
        sf = [sf]
    if isinstance(sf, list):
        inc, exc = sf, []
    elif isinstance(sf, dict) and not set(sf) - {'includes', 'excludes'}:
        inc, exc = sf.get('includes', []), sf.get('excludes', [])
        inc, exc = ([inc] if isinstance(inc, str) else inc), ([exc] if isinstance(exc, str) else exc)
    else:
        fail(400, 'parsing_exception', '[_source] malformed, expected a boolean, a string, an array of strings or an object with [includes] and [excludes]')
    if not all(isinstance(x, str) for x in list(inc) + list(exc)):
        fail(400, 'parsing_exception', '[_source] patterns must be strings')

    def go(d, pre, inside):
        out = {}
        for k, v in d.items():
            path = pre + k
            if any(wild(p, path) for p in exc):
                continue
            ok = inside or not inc or any(wild(p, path) for p in inc)
            if isinstance(v, dict):
                sub = go(v, path + '.', ok)
                if sub or (ok and not v):
                    out[k] = sub
            elif ok:
                out[k] = v
        return out
    return True, lambda d: go(d, '', False)


def search(ix, body, info=None):
    """info 에 dict 를 주면 track_total_hits 와 상관없는 전체 매칭 수를 info['matched'] 에 남긴다"""
    if not isinstance(body, dict):
        fail(400, 'parsing_exception', 'request body must be a JSON object')
    for k in body:
        if k not in ('query', 'size', 'from', 'sort', 'search_after', '_source', 'track_total_hits', 'aggs', 'aggregations', 'timeout'):
            fail(400, 'parsing_exception', 'Unknown key for a START_OBJECT in [%s].' % k)
    size, frm = body.get('size', 10), body.get('from', 0)
    if not isinstance(size, int) or not isinstance(frm, int) or size < 0 or frm < 0:
        fail(400, 'illegal_argument_exception', '[from] and [size] must be non-negative integers')
    sa = body.get('search_after')
    if sa is not None and frm > 0:
        fail(400, 'illegal_argument_exception', '`from` parameter must be set to 0 when `search_after` is used.')
    if frm + size > ix.window:
        fail(400, 'illegal_argument_exception', 'Result window is too large, from + size must be less than or equal to: [%d] but was [%d]. '
             'See the scroll api for a more efficient way to request large data sets. This limit can be set by changing the [index.max_result_window] index level setting.' % (ix.window, frm + size))
    hs = matched(ix, body.get('query', {'match_all': {}}))
    if info is not None:
        info['matched'] = len(hs)
    aspec = body.get('aggs', body.get('aggregations'))
    aggs = run_aggs(ix, hs, aspec) if aspec is not None else None
    spec = sort_spec(ix, body['sort']) if 'sort' in body else None
    if spec:
        def c(a, b):
            for f, o in spec:
                r = cmpv(sval(ix, a, f, o), sval(ix, b, f, o), o)
                if r:
                    return r
            return -1 if a[0] < b[0] else (1 if a[0] > b[0] else 0)
        page = sorted(hs, key=functools.cmp_to_key(c))
    else:
        page = sorted(hs, key=lambda h: (-h[3], h[0]))
    if sa is not None:
        if not spec:
            fail(400, 'illegal_argument_exception', 'Sort must contain at least one field.')
        if not isinstance(sa, list) or len(sa) != len(spec):
            fail(400, 'illegal_argument_exception', 'search_after has %d value(s) but sort has %d.' % (len(sa) if isinstance(sa, list) else 1, len(spec)))
        key = [None if x is None else (x if f in ('_score', '_doc') else dv(ix, f, x)) for x, (f, o) in zip(sa, spec)]

        def after(h):
            for (f, o), kv in zip(spec, key):
                r = cmpv(sval(ix, h, f, o), kv, o)
                if r:
                    return r > 0
            return False
        page = [h for h in page if after(h)]
    page = page[frm:frm + size]
    show_src, sfn = src_filter(body.get('_source'))
    tth = body.get('track_total_hits', 10000)
    if not isinstance(tth, (bool, int)) or (not isinstance(tth, bool) and tth < -1):
        fail(400, 'illegal_argument_exception', '[track_total_hits] parameter must be positive or equals to -1, got %s' % tth)
    use_score = (not spec) or any(f == '_score' for f, o in spec)
    hits = []
    for h in page:
        d = {"_index": ix.name, "_id": h[1], "_score": h[3] if use_score else None}
        if show_src:
            d["_source"] = sfn(h[2]) if sfn else h[2]
        if spec:
            d["sort"] = [out_sv(ix, f, sval(ix, h, f, o)) for f, o in spec]
        hits.append(d)
    mx = max([h[3] for h in hs], default=None) if use_score else None
    r = {"took": 3, "timed_out": False, "_shards": {"total": ix.shards, "successful": ix.shards, "skipped": 0, "failed": 0},
         "hits": {"total": {"value": len(hs), "relation": "eq"}, "max_score": mx, "hits": hits}}
    if tth is False:
        del r["hits"]["total"]
    elif tth is not True and tth != -1 and len(hs) > tth:
        r["hits"]["total"] = {"value": tth, "relation": "gte"}
    if aggs is not None:
        r["aggregations"] = aggs
    return r


def count(ix, body):
    for k in body:
        if k != 'query':
            fail(400, 'parsing_exception', 'request does not support [%s]' % k)
    return {"count": len(matched(ix, body.get('query', {'match_all': {}}))), "_shards": {"total": ix.shards, "successful": ix.shards, "skipped": 0, "failed": 0}}


# ---------------- 집계
def field_of(ix, p, kind):
    if not isinstance(p, dict) or 'field' not in p:
        fail(400, 'illegal_argument_exception', 'Required one of fields [field, script], but none were specified.')
    f = p['field']
    t = ix.ftype(f)
    if t == 'text':
        fail(400, 'illegal_argument_exception', FIELDDATA % f)
    return f, t


def metric(ix, hs, p, kind):
    f, t = field_of(ix, p, kind)
    vs = [dv(ix, f, x) for h in hs for x in ix.vals(h[2], f)]
    if kind == 'value_count':
        return {"value": len(vs)}
    if kind == 'cardinality':
        return {"value": len(set(vs))}
    if t not in NUM and t != 'date':
        fail(400, 'illegal_argument_exception', 'Field [%s] of type [%s] is not supported for aggregation [%s]' % (f, t, kind))
    if kind == 'sum':
        return {"value": float(sum(vs))}
    if not vs:
        return {"value": None}
    v = {'avg': sum(vs) / len(vs), 'min': min(vs), 'max': max(vs)}[kind]
    r = {"value": float(v)}
    if t == 'date' and kind in ('min', 'max'):
        r["value_as_string"] = ms_str(int(v))
    return r


def subs(a):
    return a.get('aggs', a.get('aggregations', {}))


def bucket_key_out(ix, f, k):
    t = ix.ftype(f)
    if t == 'date':
        return {"key": int(k), "key_as_string": ms_str(int(k))}
    if t in NUM:
        return {"key": int(k) if t not in ('double', 'float') else k}
    return {"key": k}


def order_spec(o):
    if o is None:
        return [('_count', 'desc')]
    if isinstance(o, dict):
        o = [o]
    out = []
    for it in o:
        if not isinstance(it, dict) or len(it) != 1:
            fail(400, 'parsing_exception', '[order] malformed')
        k, d = list(it.items())[0]
        d = str(d).lower()
        if d not in ('asc', 'desc'):
            fail(400, 'parsing_exception', 'Unknown order direction [%s]' % d)
        out.append((k, d))
    return out


def order_buckets(bs, spec):
    def val(b, k):
        if k == '_count':
            return b['doc_count']
        if k == '_key':
            return b['key']
        name, _, prop = k.partition('.')
        if name not in b:
            fail(400, 'aggregation_execution_exception', 'Invalid aggregation order path [%s]. Unknown aggregation [%s]' % (k, name))
        v = b[name].get(prop or 'value')
        return v

    def c(a, b):
        for k, d in spec + [('_key', 'asc')]:
            r = cmpv(val(a, k), val(b, k), d)
            if r:
                return r
        return 0
    return sorted(bs, key=functools.cmp_to_key(c))


def terms(ix, hs, p, sub):
    f, t = field_of(ix, p, 'terms')
    size = int(p.get('size', 10))
    spec = order_spec(p.get('order'))
    mdc = int(p.get('min_doc_count', 1))
    bad = set(p) - {'field', 'size', 'shard_size', 'order', 'min_doc_count', 'show_term_doc_count_error'}
    if bad:
        fail(400, 'parsing_exception', '[terms] unknown field [%s]' % sorted(bad)[0])
    by = {}
    for h in hs:
        for x in set(dv(ix, f, x) for x in ix.vals(h[2], f)):
            by.setdefault(x, []).append(h)
    total = sum(len(v) for v in by.values())
    err = 0

    def mk(k, v):
        b = bucket_key_out(ix, f, k)
        b['doc_count'] = len(v)
        b.update(run_aggs(ix, v, sub))
        return b
    if ix.shards > 1:
        # 샤드마다 같은 order 로 상위 shard_size 개만 골라 보내고, 조정 노드가 그 후보만 합친다 (order 와 상관없이)
        ss = max(int(p.get('shard_size', int(size * 1.5 + 10))), size)
        keep = {}
        for s in range(ix.shards):
            sb = []
            for k, v in by.items():
                n = [h for h in v if zlib.crc32(h[1].encode()) % ix.shards == s]
                if n:   # 샤드에서는 min_doc_count 를 보지 않는다(shard_min_doc_count 기본 0)
                    sb.append((mk(k, n), k, n))
            top = order_buckets([x[0] for x in sb], spec)
            if len(top) > ss and spec[0] == ('_count', 'desc'):
                err += top[ss - 1]['doc_count']
            chosen = set(id(x) for x in top[:ss])
            for b, k, n in sb:
                if id(b) in chosen:
                    keep.setdefault(k, []).extend(n)
        by = keep
        if spec[0][0] not in ('_count', '_key') or spec[0] == ('_count', 'asc'):
            err = -1   # ES 도 _count 내림차순·_key 가 아닌 order 에서는 오차 상한을 셀 수 없어 -1 로 둔다
    bs = [mk(k, v) for k, v in by.items() if len(v) >= mdc]
    bs = order_buckets(bs, spec)[:size]
    return {"doc_count_error_upper_bound": err, "sum_other_doc_count": total - sum(b['doc_count'] for b in bs), "buckets": bs}


CAL = {'minute': 'm', '1m': 'm', 'hour': 'h', '1h': 'h', 'day': 'd', '1d': 'd', 'week': 'w', '1w': 'w', 'month': 'M', '1M': 'M'}


def date_histogram(ix, hs, p, sub):
    f, t = field_of(ix, p, 'date_histogram')
    bad = set(p) - {'field', 'calendar_interval', 'fixed_interval', 'time_zone', 'min_doc_count', 'format', 'order'}
    if bad:
        fail(400, 'x_content_parse_exception', '[date_histogram] unknown field [%s]' % sorted(bad)[0])
    tz = tz_min(p.get('time_zone')) if 'time_zone' in p else 0
    if ('calendar_interval' in p) == ('fixed_interval' in p):
        fail(400, 'illegal_argument_exception', 'Invalid interval specified, must be non-null and non-empty')
    if 'calendar_interval' in p:
        u = CAL.get(str(p['calendar_interval']))
        if u is None:
            fail(400, 'illegal_argument_exception', 'The supplied interval [%s] could not be parsed as a calendar interval.' % p['calendar_interval'])
        step = None
    else:
        m = re.match(r'^(\d+)(ms|s|m|h|d)$', str(p['fixed_interval']))
        if not m:
            fail(400, 'illegal_argument_exception', 'The supplied interval [%s] could not be parsed as a fixed time interval.' % p['fixed_interval'])
        step = int(m.group(1)) * {'ms': 1, 's': 1000, 'm': 60000, 'h': 3600000, 'd': 86400000}[m.group(2)]
        u = None

    def floor(ms):
        loc = ms + tz * 60000
        if step:
            return loc - loc % step - tz * 60000
        d = datetime.datetime.fromtimestamp(loc // 1000, UTC)
        if u == 'm':
            d = d.replace(second=0)
        elif u == 'h':
            d = d.replace(minute=0, second=0)
        elif u == 'd':
            d = d.replace(hour=0, minute=0, second=0)
        elif u == 'w':
            d = (d - datetime.timedelta(days=d.weekday())).replace(hour=0, minute=0, second=0)
        else:
            d = d.replace(day=1, hour=0, minute=0, second=0)
        return int(d.timestamp()) * 1000 - tz * 60000

    def nxt(k):
        if step:
            return k + step
        if u in ('m', 'h', 'd', 'w'):
            return k + {'m': 60000, 'h': 3600000, 'd': 86400000, 'w': 604800000}[u]
        d = datetime.datetime.fromtimestamp((k + tz * 60000) // 1000, UTC)
        d = d.replace(year=d.year + 1, month=1) if d.month == 12 else d.replace(month=d.month + 1)
        return int(d.timestamp()) * 1000 - tz * 60000
    by = {}
    for h in hs:
        for x in set(floor(dv(ix, f, x)) for x in ix.vals(h[2], f)):
            by.setdefault(x, []).append(h)
    mdc = int(p.get('min_doc_count', 0))
    keys = []
    if by:
        k = min(by)
        while k <= max(by):
            keys.append(k)
            k = nxt(k)
    bs = []
    for k in keys:
        v = by.get(k, [])
        if len(v) < mdc:
            continue
        b = {"key_as_string": ms_str(k, tz), "key": k, "doc_count": len(v)}
        b.update(run_aggs(ix, v, sub))
        bs.append(b)
    if 'order' in p:
        bs = order_buckets(bs, order_spec(p['order']))
    return {"buckets": bs}


def range_agg(ix, hs, p, sub):
    f, t = field_of(ix, p, 'range')
    if t not in NUM:
        fail(400, 'illegal_argument_exception', 'Field [%s] of type [%s] is not supported for aggregation [range]' % (f, t))
    rs = p.get('ranges')
    if not isinstance(rs, list) or not rs:
        fail(400, 'illegal_argument_exception', 'No [ranges] specified for the [range] aggregation')
    bs = []
    for r in rs:
        lo, hi = r.get('from'), r.get('to')
        lo = None if lo is None else float(lo)
        hi = None if hi is None else float(hi)
        v = [h for h in hs if any((lo is None or dv(ix, f, x) >= lo) and (hi is None or dv(ix, f, x) < hi) for x in ix.vals(h[2], f))]
        b = {"key": r.get('key', '%s-%s' % ('*' if lo is None else repr(lo), '*' if hi is None else repr(hi)))}
        if lo is not None:
            b['from'] = lo
        if hi is not None:
            b['to'] = hi
        b['doc_count'] = len(v)
        b.update(run_aggs(ix, v, sub))
        bs.append(b)
    return {"buckets": bs}


def run_aggs(ix, hs, spec):
    if not spec:
        return {}
    if not isinstance(spec, dict):
        fail(400, 'parsing_exception', 'Aggregation definition must be an object')
    out = {}
    for name, a in spec.items():
        if not isinstance(a, dict):
            fail(400, 'parsing_exception', 'Expected [START_OBJECT] under [%s], but got a [VALUE_STRING] in [%s]' % (name, name))
        ts = [k for k in a if k not in ('aggs', 'aggregations', 'meta')]
        if len(ts) != 1:
            fail(400, 'parsing_exception', ('Found two aggregation type definitions in [%s]' if ts else 'Missing definition for aggregation [%s]') % name)
        t, p = ts[0], a[ts[0]]
        sub = subs(a)
        if t == 'terms':
            out[name] = terms(ix, hs, p, sub)
        elif t == 'date_histogram':
            out[name] = date_histogram(ix, hs, p, sub)
        elif t == 'range':
            out[name] = range_agg(ix, hs, p, sub)
        elif t == 'filter':
            v = [h for h in hs if ev(ix, h[2], p)[0]]
            out[name] = dict({"doc_count": len(v)}, **run_aggs(ix, v, sub))
        elif t == 'missing':
            f, _ = field_of(ix, p, 'missing')
            v = [h for h in hs if not ix.vals(h[2], f)]
            out[name] = dict({"doc_count": len(v)}, **run_aggs(ix, v, sub))
        elif t in ('avg', 'sum', 'min', 'max', 'value_count', 'cardinality'):
            out[name] = metric(ix, hs, p, t)
        else:
            fail(400, 'x_content_parse_exception', 'Unknown aggregation type [%s] did you mean [terms]?' % t)
    return out
'''

SERVER = r'''
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs
import threading, traceback, sys
DATA = '/srv/es/data'
IX = {n[:-5]: load(DATA, n[:-5]) for n in sorted(os.listdir(DATA)) if n.endswith('.json')}
TOKEN = sys.argv[1] if len(sys.argv) > 1 else ''
# 정렬한 _search 가 200 으로 답할 때마다 (search_after 값, hit 수, 마지막 hit 의 sort, total, track_total_hits 와 상관없는 전체 매칭 수) 를
# 메모리에 남긴다. 채점이 /_lab/history 로 묻는다
HIST, LOCK = [], threading.Lock()
# 경로마다 아는 URL 파라미터. pretty 는 어디서나 받는다
PARAMS = {'_search': {'size', 'from'}, '_cat_indices': {'v'}}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, obj, pretty):
        if isinstance(obj, str):
            b, ct = obj.encode(), 'text/plain; charset=UTF-8'
        else:
            b, ct = (json.dumps(obj, ensure_ascii=False, indent=2 if pretty else None) + ('\n' if pretty else '')).encode(), 'application/json'
        self.send_response(code)
        self.send_header('Content-Type', ct)
        self.send_header('Content-Length', str(len(b)))
        self.send_header('X-Lab-Token', TOKEN)
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(b)

    def any(self):
        u = urlsplit(self.path)
        qs = parse_qs(u.query, keep_blank_values=True)
        parts = [x for x in u.path.split('/') if x]
        n = int(self.headers.get('Content-Length') or 0)
        raw = self.rfile.read(n) if n else b''
        pretty = 'pretty' in qs
        try:
            if raw.strip():
                ct = self.headers.get('Content-Type') or ''
                if 'json' not in ct.lower():
                    # ES 8 은 본문의 Content-Type 을 검사한다. curl -d 에 헤더를 안 주면 application/x-www-form-urlencoded 로 간다
                    return self.send(406, {"error": "Content-Type header [%s] is not supported" % ct, "status": 406}, pretty)
            try:
                body = json.loads(raw) if raw.strip() else {}
            except ValueError as e:
                fail(400, 'x_content_parse_exception', 'Failed to parse request body: %s' % e)
            m = self.command

            def params(kind):
                bad = sorted(k for k in qs if k != 'pretty' and k not in PARAMS.get(kind, ()))
                if bad:
                    fail(400, 'illegal_argument_exception', 'request [%s] contains unrecognized parameter%s: %s' % (u.path, 's' if len(bad) > 1 else '', ', '.join('[%s]' % k for k in bad)))
            if parts == ['_lab', 'history']:
                with LOCK:
                    return self.send(200, list(HIST), False)
            if not parts:
                params('root')
                return self.send(200, {"name": "es-node-1", "cluster_name": "shop-search", "version": {"number": "8.15.0"}, "tagline": "You Know, for Search"}, pretty)
            if parts == ['_cat', 'indices']:
                params('_cat_indices')
                rows = []
                for i in IX.values():
                    rep = int(i.meta.get('settings', {}).get('index', {}).get('number_of_replicas', 1))
                    rows.append(('green' if rep == 0 else 'yellow', 'open', i.name, i.shards, rep, len(i.docs)))   # 노드가 하나라 복제본은 배치되지 못한다
                t = ''.join('%-6s %-5s %-10s %3s %3s %10s\n' % r for r in rows)
                if 'v' in qs:
                    t = '%-6s %-5s %-10s %3s %3s %10s\n' % ('health', 'status', 'index', 'pri', 'rep', 'docs.count') + t
                return self.send(200, t, False)
            name = parts[0]
            if name.startswith('_'):
                fail(400, 'illegal_argument_exception', 'no handler found for uri [%s] and method [%s]' % (u.path, m))
            if name not in IX:
                fail(404, 'index_not_found_exception', 'no such index [%s]' % name)
            ix = IX[name]
            if m not in ('GET', 'POST', 'HEAD'):
                fail(403, 'cluster_block_exception', 'index [%s] blocked by: [FORBIDDEN/8/index write (api)];' % name)
            rest = parts[1:]
            if rest == ['_search']:
                params('_search')
                for k in ('size', 'from'):
                    if k in qs:
                        try:
                            body[k] = int(qs[k][0])
                        except ValueError:
                            fail(400, 'illegal_argument_exception', 'Failed to parse int parameter [%s] with value [%s]' % (k, qs[k][0]))
                info = {}
                r = search(ix, body, info)
                if isinstance(body, dict) and 'sort' in body:
                    hh = r['hits']['hits']
                    with LOCK:
                        HIST.append({"index": name, "search_after": body.get('search_after'), "n": len(hh), "last": hh[-1]['sort'] if hh else None,
                                     "total": r['hits'].get('total', {}).get('value'), "matched": info['matched'], "query": body.get('query')})
                return self.send(200, r, pretty)
            params(rest[0] if rest else 'index')
            if rest == ['_count']:
                return self.send(200, count(ix, body), pretty)
            if rest == ['_mapping']:
                return self.send(200, {name: {"mappings": ix.meta['mappings']}}, pretty)
            if rest == ['_settings']:
                return self.send(200, {name: {"settings": ix.meta.get('settings', {})}}, pretty)
            if rest == []:
                return self.send(200, {name: ix.meta}, pretty)
            if len(rest) == 2 and rest[0] == '_doc':
                for i, _id, src in ix.docs:
                    if _id == rest[1]:
                        return self.send(200, {"_index": name, "_id": _id, "_version": 1, "found": True, "_source": src}, pretty)
                return self.send(404, {"_index": name, "_id": rest[1], "found": False}, pretty)
            fail(400, 'illegal_argument_exception', 'no handler found for uri [%s] and method [%s]' % (u.path, m))
        except EsError as e:
            return self.send(e.status, err_body(e), pretty)
        except Exception as e:
            traceback.print_exc()
            return self.send(500, err_body(EsError(500, 'exception', '%s: %s' % (type(e).__name__, e))), pretty)

    do_GET = do_POST = do_PUT = do_DELETE = do_HEAD = any


ThreadingHTTPServer.allow_reuse_address = True
ThreadingHTTPServer(('127.0.0.1', 9200), H).serve_forever()
'''

# setup 이 서버를 띄우는 파이썬 조각. 앞의 서버(세트 1230 의 서버 포함)를 pid 파일과 명령줄로 찾아 끄고, 새 서버가 자기 토큰으로 답할 때까지 기다린다
# (옛 서버가 남아 옛 데이터로 답하는 것을 막는다)
START = r'''
import subprocess, time, urllib.request, os, signal, secrets
def _kill_old():
    pids = set()
    try:
        pids.add(int(open('/var/tmp/.es_pid').read()))
    except Exception:
        pass
    for d in os.listdir('/proc'):
        if d.isdigit():
            try:
                if b'/srv/es/bin/es_server.py' in open('/proc/%s/cmdline' % d, 'rb').read():
                    pids.add(int(d))
            except Exception:
                pass
    pids.discard(os.getpid())
    for pid in pids:
        try:
            os.kill(pid, signal.SIGTERM)
        except Exception:
            pass
    if pids:
        time.sleep(0.3)
_kill_old()
TOKEN = secrets.token_hex(8)
p = subprocess.Popen(['python3', '/srv/es/bin/es_server.py', TOKEN], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
open('/var/tmp/.es_pid', 'w').write(str(p.pid))
for i in range(100):
    try:
        if urllib.request.urlopen('http://127.0.0.1:9200/', timeout=1).headers.get('X-Lab-Token') == TOKEN:
            break
    except Exception:
        pass
    if p.poll() is not None:
        raise SystemExit('es server exited')
    time.sleep(0.1)
else:
    raise SystemExit('es server did not start')
'''


def b64(s):
    return base64.b64encode(s.encode()).decode()


def setup_cmd(gen_code, extra=''):
    """gen_code 는 gen(seed) -> {이름: (meta, docs)} 를 정의한다. 무작위 seed 로 데이터를 쓰고 서버를 띄운다. extra 는 그 뒤에 도는 파이썬(시작 파일 등)."""
    prog = ENGINE + '\n#--END-ENGINE--\n' + gen_code + r'''
import random as _r, shutil
seed = _r.randrange(1, 10**9)
shutil.rmtree('/srv/es', ignore_errors=True)
os.makedirs('/srv/es/data'); os.makedirs('/srv/es/bin')
open('/var/tmp/.es_seed', 'w').write(str(seed))
for name, (meta, docs) in gen(seed).items():
    json.dump(meta, open('/srv/es/data/%s.json' % name, 'w'), indent=2)
    with open('/srv/es/data/%s.ndjson' % name, 'w') as fh:
        for d in docs:
            fh.write(json.dumps(d, ensure_ascii=False) + '\n')
open('/srv/es/bin/es_server.py', 'w').write(open('/var/tmp/.es_setup.py').read().split('#--END-ENGINE--')[0] + SERVER_SRC)
''' + START + extra
    prog = prog.replace('SERVER_SRC', repr(SERVER))
    return (f"rm -rf /tmp/*.txt /tmp/*.json /var/tmp/.lab_*; echo {b64(prog)} | base64 -d > /var/tmp/.es_setup.py && python3 /var/tmp/.es_setup.py; "
            "rc=$?; rm -f /var/tmp/.es_setup.py; exit $rc")


def check_cmd(gen_code, code):
    """채점 파이썬. gen(seed) 와 엔진을 갖고 시작한다. 실패면 종료 코드 1."""
    prog = ENGINE + gen_code + r'''
import sys
def data(seed):
    return {n: Index(n, m, d) for n, (m, d) in gen(seed).items()}
def setup_data():
    return data(int(open('/var/tmp/.es_seed').read()))
def body_of(path):
    try:
        b = json.load(open(path))
    except Exception:
        sys.exit(1)
    if not isinstance(b, dict):
        sys.exit(1)
    return b
def safe(fn, *a):
    try:
        return fn(*a)
    except EsError:
        sys.exit(1)
''' + code
    return f"echo {b64(prog)} | base64 -d | python3 - >/dev/null 2>&1"
