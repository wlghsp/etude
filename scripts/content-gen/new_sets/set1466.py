import sys, os, base64, gzip; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
import set1456
from set1456 import es_check, CT
# 세트 1466: Elasticsearch 단원 152(기초) 실습 — 문서를 넣고 꺼내는 손연습. 1214 뒤에 둔다.
# 근거: 기초 단원 152 의 실습(1210 분석기·역색인, 1213 검색 질의, 1214 집계)은 모두 "이미 들어 있는 문서를 읽는" 쪽이고, 문서를 넣고 바꾸는 쪽은
#   112(퀴즈·명령 적기: 메서드, _bulk 형식 만들기, docs.count)뿐이다. 인덱스를 만들고 문서를 넣고 고치는 손연습이 없다.
# 샌드박스 linux: Elasticsearch 는 없다. set1456.py 의 상태 흉내 클러스터(ESOPS)는 문서 건수만 세고 내용을 저장하지 않아서,
#   이 원본 안에서 ESOPS 를 감싸 문서 저장소를 더한다(EXT): 문서 내용·_version·_seq_no, refresh 전/후 보이는 문서, if_seq_no 조건부 쓰기,
#   _update(doc·upsert·doc_as_upsert·noop), _bulk(index·create·update·delete), 간단한 질의(_count·_search: match_all·term·terms·match·range·exists·ids·bool,
#   sum·avg·min·max·value_count·terms 집계), refresh=wait_for, 동기 _reindex, ingest pipeline(set·rename·remove·lowercase·uppercase·trim·convert·date·
#   date_index_name·grok·fail·drop, on_failure, _simulate). 응답 꼴은 ES 8.15 를 따른다. 1456·1457 원본과 공유 파일은 고치지 않았다. 세트 1467 도 이 흉내를 쓴다.
# 비교한 세트: 62(refresh·text/keyword 개념), 112:3·4·5·12(메서드, 넣고 검색하는 순서, docs.count, _bulk 형식 만들기), 1210(분석기), 1213·1214(질의·집계),
#   1115:1·2(_bulk 응답에서 실패만 뽑기·429 재전송 요청 만들기, 출력 파일 읽기), 1456:4(dynamic:false 로 필드 수 한도), 1457:1·3(reindex 로 매핑 바꾸기·별칭,
#   대량 색인 동안 refresh 끄기). 겹치지 않는 각도: settings·mappings 를 한 요청으로 + strict, if_seq_no/if_primary_term 으로 잃어버린 갱신 막기(409 받고 다시 읽기),
#   _update 의 doc 과 upsert 를 나눠 써서 있는 문서는 일부만·없는 문서는 기본값으로, 깨진 _bulk 파일(여러 줄 JSON·delete 뒤 본문·마지막 줄바꿈) 고치기,
#   인덱스 설정을 건드리지 않고 refresh=wait_for 로 "넣자마자 세기" 테스트 고치기, 숫자를 문자열로 보내 text 로 잡힌 동적 매핑을 명시 매핑 + reindex 로 고치기.
#   1457:1 은 keyword 하나 바꾸기와 별칭 전환이고, 여기서는 숫자 범위·합계가 틀리는 증상에서 출발해 reindex 가 대상 인덱스를 자동 생성하는 함정을 다룬다.

# ======================================================================= 흉내 서버 확장(ESOPS 뒤, 서버 시작 앞에 넣는다)
EXT = r'''
# ---------------------------------------------------------------- 1466 확장: 문서 저장소·질의·ingest
import datetime, copy
UTC = datetime.timezone.utc
IDYN.update({'index.default_pipeline', 'index.final_pipeline'})
GLOBAL.add('filter_path')
PARAMS['doc'] = set(PARAMS['doc']) | {'version', 'version_type', 'realtime', '_source', '_source_includes', '_source_excludes', 'stored_fields', 'preference'}
PARAMS['update'] = {'refresh', 'retry_on_conflict', 'if_seq_no', 'if_primary_term', 'timeout', 'wait_for_active_shards', 'require_alias', '_source', 'routing'}
PARAMS['count'] = set(PARAMS['count']) | {'df', 'default_operator', 'lenient', 'analyze_wildcard'}
PARAMS['search'] = set(PARAMS['search']) | {'q', 'sort', '_source', 'df', 'default_operator', 'rest_total_hits_as_int', 'lenient', 'seq_no_primary_term', 'version'}
PARAMS['ingest'] = {'master_timeout', 'timeout', 'verbose'}
PARAMS['refresh'] = set(PARAMS['refresh'])
RNG = random.Random()


def eb2(e):
    rc = getattr(e, 'rc', None) or dict({"type": e.typ, "reason": e.reason}, **e.extra)
    out = {"type": e.typ, "reason": e.reason}
    out.update(e.extra)
    if getattr(e, 'cause', None):
        out['caused_by'] = e.cause
    return {"error": {"root_cause": [rc], **out}, "status": e.st}


err_body = eb2


def dinit(ix):
    ix['dstore'] = True
    ix.setdefault('live', {})
    ix.setdefault('snap', {})
    ix.setdefault('seqc', 0)
    ix.setdefault('last_ref', now())


_oci = create_index


def create_index(name, body, created=None):
    ix = _oci(name, body, created)
    dinit(ix)
    # 진짜 ES 는 primary 가 활성화될 때까지 요청을 기다린다. 흉내는 바로 시작된 것으로 둔다
    for c in ix['copies']:
        if c['p'] and c['state'] == 'INITIALIZING':
            c['state'] = 'STARTED'
    return ix


def rms(ix):
    v = str(iset(ix, 'index.refresh_interval'))
    return None if v == '-1' else ptime(v, 'index.refresh_interval')


def drefresh(ix, b=None):
    # b 가 있으면 주기 refresh: 그 시각(b) 전에 쓴 변경만 보이게 한다. b 뒤에 쓴 문서는 이전에 보이던 모습을 그대로 둔다
    if b is None:
        ix['snap'] = json.loads(json.dumps({k: d['src'] for k, d in ix['live'].items()}))
        ix['dts'] = {}
        ix['last_ref'] = now()
        return
    old, dts = ix['snap'], ix.get('dts', {})
    snap = {}
    for k, d in ix['live'].items():
        if d.get('wt', 0) <= b:
            snap[k] = json.loads(json.dumps(d['src']))
        elif k in old:
            snap[k] = old[k]
    for k, t in dts.items():
        if t > b and k in old and k not in ix['live']:
            snap[k] = old[k]
    ix['snap'] = snap
    ix['dts'] = {k: t for k, t in dts.items() if t > b}
    ix['last_ref'] = b


_otick = tick


def tick():
    _otick()
    t = now()
    for ix in S['indices'].values():
        if not ix.get('dstore'):
            continue
        iv = rms(ix)
        if iv is not None and iv > 0 and t - ix['last_ref'] >= iv:
            drefresh(ix, ix['last_ref'] + iv * ((t - ix['last_ref']) // iv))
        n = nshards(ix)
        L = len(ix['live'])
        ix['sdocs'] = [L // n + (1 if i < L % n else 0) for i in range(n)]
        ix['vis'] = len(ix['snap'])


# ---------------------------------------------------------------- 매핑 보강
KNOWN_T = {'text', 'keyword', 'long', 'integer', 'short', 'byte', 'double', 'float', 'half_float', 'scaled_float', 'unsigned_long', 'date', 'date_nanos',
           'boolean', 'object', 'nested', 'ip', 'flattened', 'match_only_text', 'wildcard', 'constant_keyword', 'binary', 'geo_point', 'alias'}
NUMT = {'long', 'integer', 'short', 'byte', 'double', 'float', 'half_float', 'scaled_float', 'unsigned_long'}
_omm = merge_mapping


def check_types(props, pre=''):
    for k, v in (props or {}).items():
        if not isinstance(v, dict):
            continue
        t = v.get('type')
        if t is not None and t not in KNOWN_T:
            raise E(400, 'mapper_parsing_exception', 'Failed to parse mapping: No handler for type [%s] declared on field [%s]' % (t, pre + k))
        for sk, sv in v.get('fields', {}).items():
            if isinstance(sv, dict) and sv.get('type') not in KNOWN_T:
                raise E(400, 'mapper_parsing_exception', 'Failed to parse mapping: No handler for type [%s] declared on field [%s]' % (sv.get('type'), sk))
        if t == 'date' and 'format' in v:
            for f in str(v['format']).split('||'):
                jcompile(f)
        check_types(v.get('properties'), pre + k + '.')


def merge_mapping(cur, new, name):
    extra = {}
    if isinstance(new, dict):
        new = dict(new)
        for k in ('numeric_detection', 'date_detection', 'dynamic_date_formats'):
            if k in new:
                extra[k] = new.pop(k)
        check_types(new.get('properties'))
    out = _omm(cur, new, name)
    out.update(extra)
    return out


NDET = [False, True]
_oinfer = infer


def infer(v):
    if isinstance(v, str):
        if NDET[0] and re.match(r'^-?\d+$', v):
            return {'type': 'long'}
        if NDET[0] and re.match(r'^-?\d*\.\d+$', v):
            return {'type': 'float'}
        if not NDET[1] and DATE_RE.match(v):
            return {'type': 'text', 'fields': {'keyword': {'type': 'keyword', 'ignore_above': 256}}}
    return _oinfer(v)


def fparse_err(f, t, did, v, cause):
    e = E(400, 'document_parsing_exception', "[1:2] failed to parse field [%s] of type [%s] in document with id '%s'. Preview of field's value: '%s'" % (f, t, did, v))
    e.cause = cause
    return e


def validate(ix, doc, did):
    def go(props, obj, pre):
        for k, v in obj.items():
            if k not in props or v is None:
                continue
            f = props[k]
            t = ftype(f)
            vs = v if isinstance(v, list) else [v]
            for x in vs:
                if t == 'object':
                    if isinstance(x, dict):
                        go(f.get('properties', {}), x, pre + k + '.')
                    else:
                        raise E(400, 'document_parsing_exception', "[1:2] object mapping for [%s] tried to parse field [%s] as object, but found a concrete value" % (pre + k, k))
                elif t == 'date':
                    fmt = f.get('format', 'strict_date_optional_time||epoch_millis')
                    try:
                        parse_any(x, fmt.split('||'), 0)
                    except IFail:
                        raise fparse_err(pre + k, t, did, x, {"type": "illegal_argument_exception", "reason": "failed to parse date field [%s] with format [%s]" % (x, fmt)})
                elif t in NUMT:
                    ok = isinstance(x, (int, float)) and not isinstance(x, bool) or (isinstance(x, str) and re.match(r'^\s*-?(\d+\.?\d*|\.\d+)\s*$', x))
                    if not ok:
                        raise fparse_err(pre + k, t, did, x, {"type": "number_format_exception", "reason": 'For input string: "%s"' % x})
                elif t == 'boolean':
                    if not (isinstance(x, bool) or x in ('true', 'false', '')):
                        raise fparse_err(pre + k, t, did, x, {"type": "illegal_argument_exception", "reason": "Failed to parse value [%s] as only [true] or [false] are allowed." % x})
    go(ix['mappings'].get('properties', {}), doc, '')


def dmap(name, ix, doc, did):
    NDET[0] = bool(ix['mappings'].get('numeric_detection'))
    NDET[1] = ix['mappings'].get('date_detection', True) not in (False, 'false')
    try:
        mp = map_doc(name, ix, doc)
    except E as e:
        e.reason = e.reason.replace("with id '?'", "with id '%s'" % did)
        raise
    finally:
        NDET[0], NDET[1] = False, True
    validate(dict(ix, mappings=mp), doc, did)
    return mp


# ---------------------------------------------------------------- 문서 쓰기
def iexists(name):
    return name in S['indices']


def dix(name):
    """읽기용: 인덱스나 인덱스 하나를 가리키는 별칭"""
    if name in S['indices']:
        return name
    mem = alias_members(name)
    if len(mem) == 1:
        return mem[0]
    if len(mem) > 1:
        raise E(400, 'illegal_argument_exception', 'alias [%s] has more than one index associated with it [%s], can\'t execute a single index op' % (name, ', '.join(mem)))
    raise E(404, 'index_not_found_exception', 'no such index [%s]' % name, index=name, **{"resource.type": "index_expression", "resource.id": name, "index_uuid": "_na_"})


def sh_info(ix):
    n = len(ix['copies']) // nshards(ix)
    ok = sum(1 for c in ix['copies'] if c['s'] == 0 and c['state'] in ('STARTED', 'RELOCATING'))
    return {"total": n, "successful": max(1, ok), "failed": 0}


def vconf(ix, name, did, msg):
    return E(409, 'version_conflict_engine_exception', '[%s]: version conflict, %s' % (did, msg), index_uuid=ix['uuid'], shard='0', index=name)


def blocks(name, ix):
    st = ix['settings']
    if truthy(st.get('index.blocks.read_only_allow_delete')):
        raise E(429, 'cluster_block_exception', 'index [%s] blocked by: [TOO_MANY_REQUESTS/12/disk usage exceeded flood-stage watermark, index has read-only-allow-delete block];' % name)
    if truthy(st.get('index.blocks.read_only')):
        raise E(403, 'cluster_block_exception', 'index [%s] blocked by: [FORBIDDEN/5/index read-only (api)];' % name)
    if truthy(st.get('index.blocks.write')):
        raise E(403, 'cluster_block_exception', 'index [%s] blocked by: [FORBIDDEN/8/index write (api)];' % name)


def cond_check(ix, name, did, cur, qs):
    sq, pt = qs.get('if_seq_no'), qs.get('if_primary_term')
    sq = sq[0] if isinstance(sq, list) else sq
    pt = pt[0] if isinstance(pt, list) else pt
    if sq is None and pt is None:
        return False
    if sq is None or pt is None:
        raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: %s;' % ('ifSeqNo is set, but primary term is [0]' if pt is None else 'ifPrimaryTerm is set, but ifSeqNo is [-2]'))
    try:
        sq, pt = int(sq), int(pt)
    except ValueError:
        raise E(400, 'illegal_argument_exception', 'Failed to parse int parameter [if_seq_no] with value [%s]' % sq)
    if cur is None:
        S['hist'].append({'type': 'conflict', 'index': name, 'id': did, 't': now()})
        raise vconf(ix, name, did, 'required seqNo [%d], primary term [%d]. but no document was found' % (sq, pt))
    if cur['seq'] != sq or pt != 1:
        S['hist'].append({'type': 'conflict', 'index': name, 'id': did, 't': now()})
        raise vconf(ix, name, did, 'required seqNo [%d], primary term [%d]. current document has seqNo [%d] and primary term [1]' % (sq, pt, cur['seq']))
    return True


def store(ix, did, src):
    cur = ix['live'].get(did)
    seq = ix['seqc']
    ix['seqc'] += 1
    ver = cur['ver'] + 1 if cur else 1
    ix['live'][did] = {'src': src, 'seq': seq, 'ver': ver, 'wt': now()}
    return seq, ver, cur is None


def resolve_target(name):
    """date math 이름(<prefix{date||/d{fmt|tz}}>)을 실제 이름으로"""
    m = re.match(r'^<(.*)\{([^|{}]+)\|\|/([yMwdhHms])\{([^|{}]+)\|([^{}]+)\}\}>$', name)
    if not m:
        return name
    pre, ds, rnd, fmt, tz = m.groups()
    tzm = tz_min(tz)
    dt = parse_any(ds, ['strict_date_optional_time'], 0)
    return pre + jformat(fmt, rounddt(dt, rnd, tzm), tzm)


def dwrite(target, doc, did, op, qs, pipeline=None, hist=True):
    """문서 하나 쓰기. pipeline=None 이면 요청 qs·인덱스 기본 파이프라인을 따른다. 돌려줌: (상태 코드, 응답)"""
    if not isinstance(doc, dict):
        raise E(400, 'document_parsing_exception', '[1:1] failed to parse: not an object')
    if did is not None and (did == '' or len(did.encode()) > 512):
        raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: id [%s] is too long, must be no longer than 512 bytes but was: %d;' % (did, len(did.encode())))
    pl = pipeline if pipeline is not None else qs.get('pipeline', [None])[0]
    first = write_target(target, auto=False) if (target in S['indices'] or alias_members(target)) else None
    if pl is None and first:
        pl = iset(S['indices'][first], 'index.default_pipeline')
    meta = {'_index': first or target, '_id': did}
    if pl and pl != '_none':
        r = run_named(pl, doc, meta)
        if r is None:
            return 200, {"_index": meta['_index'], "_id": did or '', "_version": -3, "result": "noop", "_shards": {"total": 0, "successful": 0, "failed": 0}}
        doc, meta = r
        did = meta.get('_id') or did
    tname = resolve_target(meta['_index'])
    name = write_target(tname)
    ix = S['indices'][name]
    fp = iset(ix, 'index.final_pipeline')
    if fp and fp != '_none':
        r = run_named(fp, doc, dict(meta, _index=name))
        if r is None:
            return 200, {"_index": name, "_id": did or '', "_version": -3, "result": "noop", "_shards": {"total": 0, "successful": 0, "failed": 0}}
        doc, meta = r
    blocks(name, ix)
    gen = did is None
    did = did or uid(20)
    cur = ix['live'].get(did)
    if op == 'create' and cur is not None:
        S['hist'].append({'type': 'conflict', 'index': name, 'id': did, 't': now()})
        raise vconf(ix, name, did, 'document already exists (current version [%d])' % cur['ver'])
    cond = cond_check(ix, name, did, cur, qs)
    ix['mappings'] = dmap(name, ix, doc, did)
    seq, ver, created = store(ix, did, doc)
    res = {"_index": name, "_id": did, "_version": ver, "result": "created" if created else "updated", "_shards": sh_info(ix), "_seq_no": seq, "_primary_term": 1}
    if hist:
        S['hist'].append({'type': 'dwrite', 'index': name, 'id': did, 'op': op, 'cond': cond, 'refresh': qs.get('refresh', [None])[0], 't': now(), 'result': res['result']})
    return (201 if created else 200), res


def deep_merge(a, b):
    out = copy.deepcopy(a)
    for k, v in b.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


UPD_KEYS = {'doc', 'upsert', 'doc_as_upsert', 'detect_noop', 'script', 'scripted_upsert', '_source', 'if_seq_no', 'if_primary_term'}


def dupdate(target, did, body, qs):
    if not isinstance(body, dict):
        raise E(400, 'x_content_parse_exception', '[1:1] [UpdateRequest] failed to parse object')
    for k in body:
        if k not in UPD_KEYS:
            raise E(400, 'x_content_parse_exception', '[1:2] [UpdateRequest] unknown field [%s]' % k)
    if 'script' in body:
        raise E(400, 'illegal_argument_exception', '[lab] 이 흉내 서버는 script 를 실행하지 않습니다. doc 과 upsert 를 쓰세요')
    if 'doc' not in body:
        raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: script or doc is missing;')
    if not isinstance(body['doc'], dict) or ('upsert' in body and not isinstance(body['upsert'], dict)):
        raise E(400, 'x_content_parse_exception', '[1:9] [UpdateRequest] doc doesn\'t support values of type: VALUE_STRING')
    if body.get('doc_as_upsert') and 'upsert' in body:
        raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: upsert requests don\'t support `doc_as_upsert`;')
    name = write_target(target)
    ix = S['indices'][name]
    blocks(name, ix)
    cur = ix['live'].get(did)
    if cur is None:
        if 'upsert' in body:
            new = body['upsert']
        elif body.get('doc_as_upsert'):
            new = body['doc']
        else:
            raise E(404, 'document_missing_exception', '[%s]: document missing' % did, index_uuid=ix['uuid'], shard='0', index=name)
        cond_check(ix, name, did, cur, qs)
        ix['mappings'] = dmap(name, ix, new, did)
        seq, ver, _ = store(ix, did, copy.deepcopy(new))
        S['hist'].append({'type': 'dupdate', 'index': name, 'id': did, 'result': 'created', 'body': body, 't': now(), 'refresh': qs.get('refresh', [None])[0]})
        return 201, {"_index": name, "_id": did, "_version": ver, "result": "created", "_shards": sh_info(ix), "_seq_no": seq, "_primary_term": 1}
    cond = cond_check(ix, name, did, cur, qs)
    merged = deep_merge(cur['src'], body['doc'])
    if merged == cur['src'] and body.get('detect_noop', True) is not False:
        S['hist'].append({'type': 'dupdate', 'index': name, 'id': did, 'result': 'noop', 'body': body, 't': now()})
        return 200, {"_index": name, "_id": did, "_version": cur['ver'], "result": "noop", "_shards": {"total": 0, "successful": 0, "failed": 0}, "_seq_no": cur['seq'], "_primary_term": 1}
    ix['mappings'] = dmap(name, ix, merged, did)
    seq, ver, _ = store(ix, did, merged)
    S['hist'].append({'type': 'dupdate', 'index': name, 'id': did, 'result': 'updated', 'cond': cond, 'body': body, 't': now(), 'refresh': qs.get('refresh', [None])[0]})
    return 200, {"_index": name, "_id": did, "_version": ver, "result": "updated", "_shards": sh_info(ix), "_seq_no": seq, "_primary_term": 1}


def ddelete(target, did, qs):
    name = write_target(target, auto=False) if (target in S['indices'] or alias_members(target)) else None
    if name is None:
        raise E(404, 'index_not_found_exception', 'no such index [%s]' % target, index=target, **{"resource.type": "index_expression", "resource.id": target, "index_uuid": "_na_"})
    ix = S['indices'][name]
    blocks(name, ix)
    cur = ix['live'].get(did)
    cond_check(ix, name, did, cur, qs)
    seq = ix['seqc']
    ix['seqc'] += 1
    if cur is None:
        return 404, {"_index": name, "_id": did, "_version": 1, "result": "not_found", "_shards": sh_info(ix), "_seq_no": seq, "_primary_term": 1}
    del ix['live'][did]
    ix.setdefault('dts', {})[did] = now()
    S['hist'].append({'type': 'ddelete', 'index': name, 'id': did, 't': now()})
    return 200, {"_index": name, "_id": did, "_version": cur['ver'] + 1, "result": "deleted", "_shards": sh_info(ix), "_seq_no": seq, "_primary_term": 1}


def bump_after_get(ix, name, did):
    b = ix.get('bump')
    if not b or b.get('id') != did or b.get('left', 0) <= 0 or did not in ix['live']:
        return
    b['left'] -= 1
    src = copy.deepcopy(ix['live'][did]['src'])
    src[b['field']] = src.get(b['field'], 0) + b['delta']
    store(ix, did, src)
    ix['snap'][did] = copy.deepcopy(src)
    S['hist'].append({'type': 'bump', 'index': name, 'id': did, 'delta': b['delta'], 't': now()})


# ---------------------------------------------------------------- 질의
def toks(s):
    return re.findall(r'[a-z0-9]+', str(s).lower())


def ffield(ix, f):
    """필드 이름 → (타입, 원본 경로). 하위 필드(name.keyword)는 부모 경로를 쓴다"""
    props = ix['mappings'].get('properties', {})
    ps = f.split('.')
    cur = props
    for i, p in enumerate(ps):
        if p not in cur:
            return None, f
        node = cur[p]
        if i == len(ps) - 1:
            return ftype(node), f
        if 'properties' in node:
            cur = node['properties']
            continue
        rest = '.'.join(ps[i + 1:])
        sub = node.get('fields', {}).get(rest)
        if sub:
            return sub.get('type'), '.'.join(ps[:i + 1])
        return None, f
    return None, f


def gvals(src, path):
    cur = [src]
    for p in path.split('.'):
        nxt = []
        for c in cur:
            if isinstance(c, dict) and p in c:
                v = c[p]
                nxt.extend(v if isinstance(v, list) else [v])
        cur = nxt
    if not cur and path in src:
        v = src[path]
        cur = v if isinstance(v, list) else [v]
    return [x for x in cur if x is not None]


def ffmt(ix, f):
    node = ix['mappings'].get('properties', {})
    ps = f.split('.')
    for i, p in enumerate(ps):
        if not isinstance(node, dict) or p not in node:
            return None
        if i == len(ps) - 1:
            return node[p].get('format')
        node = node[p].get('properties', {})
    return None


def nval(t, v, up=False, fmt=None):
    if t in NUMT:
        try:
            return float(v)
        except (TypeError, ValueError):
            raise E(400, 'search_phase_execution_exception', 'all shards failed')
    if t in ('date', 'date_nanos'):
        if isinstance(v, (int, float)):
            return float(v)
        fs = (fmt or 'strict_date_optional_time||epoch_millis').split('||')
        try:
            return float(parse_any(v, fs, 0).timestamp() * 1000)
        except IFail:
            e = E(400, 'search_phase_execution_exception', 'all shards failed', phase='query', grouped=True)
            r = 'failed to parse date field [%s] with format [%s]' % (v, '||'.join(fs))
            e.rc = {"type": "parse_exception", "reason": r}
            e.cause = {"type": "parse_exception", "reason": r}
            raise e
    if t == 'boolean':
        return str(v).lower() == 'true'
    return str(v)


def qerr(reason, typ='parsing_exception'):
    return E(400, typ, reason, line=1, col=10)


def ev(ix, src, q):
    if not isinstance(q, dict) or len(q) != 1:
        raise qerr('[_na] query malformed, must start with start_object' if not isinstance(q, dict) else '[%s] malformed query, expected [END_OBJECT] but found [FIELD_NAME]' % list(q)[0])
    (k, p), = q.items()
    if k == 'match_all':
        return True
    if k == 'match_none':
        return False
    if k == 'ids':
        return src['__id'] in p.get('values', [])
    if k == 'exists':
        t, path = ffield(ix, p['field'])
        return t is not None and bool(gvals(src, path))
    if k == 'bool':
        for kk in p:
            if kk not in ('must', 'filter', 'should', 'must_not', 'minimum_should_match', 'boost'):
                raise qerr('[bool] query does not support [%s]' % kk)
        L = lambda x: x if isinstance(x, list) else ([x] if x is not None else [])
        if not all(ev(ix, src, c) for c in L(p.get('must')) + L(p.get('filter'))):
            return False
        if any(ev(ix, src, c) for c in L(p.get('must_not'))):
            return False
        sh = L(p.get('should'))
        need = p.get('minimum_should_match', 0 if (p.get('must') or p.get('filter')) else (1 if sh else 0))
        return sum(1 for c in sh if ev(ix, src, c)) >= int(need)
    if k not in ('term', 'terms', 'match', 'range', 'match_phrase', 'prefix'):
        raise qerr('unknown query [%s]' % k)
    if k == 'terms':
        (f, vals), = [(a, b) for a, b in p.items() if a != 'boost']
        return any(ev(ix, src, {'term': {f: v}}) for v in vals)
    (f, spec), = p.items()
    t, path = ffield(ix, f)
    if t is None:
        return False
    vs = gvals(src, path)
    if k == 'range':
        for op in spec:
            if op not in ('gte', 'gt', 'lte', 'lt', 'format', 'time_zone', 'boost'):
                raise qerr('[range] query does not support [%s]' % op)
        dfm = ffmt(ix, f) if t in ('date', 'date_nanos') else None
        for v in vs:
            cands = toks(v) if t == 'text' else [v]
            for c in cands:
                x = nval(t, c, fmt=dfm)
                ok = True
                for op, b in spec.items():
                    if op not in ('gte', 'gt', 'lte', 'lt'):
                        continue
                    y = nval(t, b, fmt=spec.get('format', dfm)) if t != 'text' else str(b).lower()
                    if (op == 'gte' and not x >= y) or (op == 'gt' and not x > y) or (op == 'lte' and not x <= y) or (op == 'lt' and not x < y):
                        ok = False
                if ok:
                    return True
        return False
    val = spec.get('value', spec.get('query')) if isinstance(spec, dict) else spec
    if k == 'prefix':
        return any(str(v).startswith(str(val)) if t != 'text' else any(tk.startswith(str(val)) for tk in toks(v)) for v in vs)
    if t == 'text':
        if k == 'term':
            return any(str(val) in toks(v) for v in vs)
        qt = toks(val)
        if not qt:
            return False
        if k == 'match_phrase':
            return any(' '.join(qt) in ' '.join(toks(v)) for v in vs)
        have = set(t2 for v in vs for t2 in toks(v))
        opr = str(spec.get('operator', 'or')).lower() if isinstance(spec, dict) else 'or'
        return all(x in have for x in qt) if opr == 'and' else any(x in have for x in qt)
    try:
        y = nval(t, val)
    except E:
        return False
    for v in vs:
        try:
            if nval(t, v) == y:
                return True
        except E:
            pass
    return False


def qstring(q):
    """?q= 의 아주 작은 부분: field:value 또는 값 하나"""
    q = q.strip()
    if q in ('', '*', '*:*'):
        return {'match_all': {}}
    m = re.match(r'^([\w.@-]+):(.+)$', q)
    if m:
        v = m.group(2).strip().strip('"')
        return {'match': {m.group(1): v}}
    return {'__any': q}


def hits_of(names, q):
    out = []
    for n in names:
        ix = S['indices'][n]
        for did, src in sorted(ix['snap'].items(), key=lambda kv: kv[0]):
            if isinstance(q, dict) and '__any' in q:
                okk = any(str(q['__any']).lower() in toks(v) or str(v) == q['__any'] for v in flat(src).values())
            else:
                okk = ev(ix, dict(src, __id=did), q)
            if okk:
                out.append((n, did, src))
    return out


def fielddata_err(f, t, n, agg):
    if t == 'text':
        e = E(400, 'search_phase_execution_exception', 'all shards failed', phase='query', grouped=True)
        r = ('Fielddata is disabled on [%s] in [%s]. Text fields are not optimised for operations that require per-document field data like aggregations and sorting, so these operations are disabled by default. '
             'Please use a keyword field instead. Alternatively, set fielddata=true on [%s] in order to load field data by uninverting the inverted index. Note that this can use significant memory.' % (f, n, f))
        e.rc = {"type": "illegal_argument_exception", "reason": r}
        e.cause = {"type": "illegal_argument_exception", "reason": r}
        return e
    r = 'Field [%s] of type [%s] is not supported for aggregation [%s]' % (f, t, agg)
    e = E(400, 'illegal_argument_exception', r)
    return e


def aggs_run(names, hs, spec):
    out = {}
    for an, a in (spec or {}).items():
        kinds = [k for k in a if k not in ('aggs', 'aggregations', 'meta')]
        if len(kinds) != 1:
            raise qerr('Expected [START_OBJECT] under [%s], but got a [VALUE_STRING] in [%s]' % (an, an))
        kind = kinds[0]
        p = a[kind]
        f = p.get('field')
        ts = set()
        for n in names:
            t, path = ffield(S['indices'][n], f)
            if t:
                ts.add(t)
        t = sorted(ts)[0] if ts else None
        vals = []
        for n, did, src in hs:
            tt, path = ffield(S['indices'][n], f)
            if tt:
                vals += [nval(tt, x, fmt=ffmt(S['indices'][n], f)) if tt in ('date', 'date_nanos') else x for x in gvals(src, path)]
        if kind in ('sum', 'avg', 'min', 'max'):
            if t is not None and t not in NUMT and t not in ('date', 'boolean'):
                raise fielddata_err(f, t, names[0], kind) if t == 'text' else E(400, 'illegal_argument_exception', 'Field [%s] of type [%s] is not supported for aggregation [%s]' % (f, t, kind))
            nums = [float(v) for v in vals] if t else []
            if kind == 'sum':
                out[an] = {"value": float(sum(nums))}
            elif kind == 'avg':
                out[an] = {"value": (sum(nums) / len(nums)) if nums else None}
            else:
                out[an] = {"value": (min(nums) if kind == 'min' else max(nums)) if nums else None}
        elif kind == 'value_count':
            if t == 'text':
                raise fielddata_err(f, t, names[0], kind)
            out[an] = {"value": len(vals)}
        elif kind == 'terms':
            if t == 'text':
                raise fielddata_err(f, t, names[0], kind)
            cnt = {}
            for v in vals:
                kk = v if t not in NUMT else (int(float(v)) if float(v).is_integer() else float(v))
                cnt[kk] = cnt.get(kk, 0) + 1
            bs = sorted(cnt.items(), key=lambda kv: (-kv[1], str(kv[0])))
            size = int(p.get('size', 10))
            out[an] = {"doc_count_error_upper_bound": 0, "sum_other_doc_count": sum(c for _, c in bs[size:]),
                       "buckets": [{"key": kk, "doc_count": c} for kk, c in bs[:size]]}
        else:
            raise E(400, 'illegal_argument_exception', '[lab] 이 흉내 서버의 집계는 sum·avg·min·max·value_count·terms 만 압니다')
    return out


def dsearch(names, body, qs, count_only):
    body = body if isinstance(body, dict) else {}
    if 'q' in qs:
        q = qstring(qs['q'][0])
    else:
        q = body.get('query', {'match_all': {}})
    for k in body:
        if k not in ('query', 'size', 'from', 'sort', '_source', 'aggs', 'aggregations', 'track_total_hits', 'seq_no_primary_term', 'version'):
            raise qerr('Unknown key for a START_OBJECT in [%s].' % k)
    hs = hits_of(names, q)
    tot = sum(nshards(S['indices'][n]) for n in names)
    sh = {"total": tot, "successful": tot, "skipped": 0, "failed": 0}
    if count_only:
        S['hist'].append({'type': 'count', 'indices': names, 'n': len(hs), 't': now(), 'q': q})
        return {"count": len(hs), "_shards": sh}
    size = int(qs.get('size', [body.get('size', 10)])[0])
    frm = int(qs.get('from', [body.get('from', 0)])[0])
    sort = body.get('sort')
    if 'sort' in qs:
        sort = [{x.split(':')[0]: (x.split(':') + ['asc'])[1]} for x in qs['sort'][0].split(',')]
    sv = None
    if sort:
        sort = sort if isinstance(sort, list) else [sort]
        spec = []
        for s1 in sort:
            if isinstance(s1, str):
                spec.append((s1, 'asc'))
            else:
                (f, o), = s1.items()
                spec.append((f, o.get('order', 'asc') if isinstance(o, dict) else o))
        for f, o in spec:
            for n in names:
                t, _ = ffield(S['indices'][n], f)
                if t == 'text':
                    raise fielddata_err(f, t, n, 'sort')

        def key(h):
            n, did, src = h
            ks = []
            for f, o in spec:
                t, path = ffield(S['indices'][n], f)
                vs = gvals(src, path) if t else []
                v = nval(t, vs[0], fmt=ffmt(S['indices'][n], f)) if vs else None
                ks.append(v)
            return ks
        import functools

        def cmp(a, b):
            ka, kb = key(a), key(b)
            for (f, o), x, y in zip(spec, ka, kb):
                if x == y:
                    continue
                if x is None:
                    return 1
                if y is None:
                    return -1
                r = -1 if x < y else 1
                return -r if o == 'desc' else r
            return 0
        hs = sorted(hs, key=functools.cmp_to_key(cmp))
        sv = key
    page = hs[frm:frm + size]
    srcf = body.get('_source', qs.get('_source', [True])[0])
    out = []
    for n, did, src in page:
        h = {"_index": n, "_id": did, "_score": None if sort else 1.0}
        if srcf not in (False, 'false'):
            h["_source"] = src
        if sort:
            h["sort"] = [(int(v) if isinstance(v, float) and v.is_integer() else v) for v in sv((n, did, src))]
        out.append(h)
    res = {"took": 1, "timed_out": False, "_shards": sh, "hits": {"total": {"value": len(hs), "relation": "eq"}, "max_score": None if sort or not hs else 1.0, "hits": out}}
    ag = body.get('aggs', body.get('aggregations'))
    if ag:
        res['aggregations'] = aggs_run(names, hs, ag)
    S['hist'].append({'type': 'search', 'indices': names, 'n': len(hs), 't': now()})
    return res


# ---------------------------------------------------------------- 날짜 형식(자바 패턴의 작은 부분)
class IFail(Exception):
    def __init__(self, reason, typ='illegal_argument_exception'):
        Exception.__init__(self, reason)
        self.reason, self.typ = reason, typ


MON = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec']
JT = re.compile(r"'[^']*'|yyyy|uuuu|yy|MMM|MM|M|dd|d|HH|H|mm|ss|SSSSSSSSS|SSSSSS|SSS|S|XXX|XX|X|ZZ|Z|EEE|.")
TZS = {'UTC': 0, 'Z': 0, 'Etc/UTC': 0, 'GMT': 0, 'Asia/Seoul': 540, 'Asia/Tokyo': 540, 'Asia/Shanghai': 480, 'Asia/Singapore': 480, 'Europe/London': 0}


def tz_min(tz):
    if tz is None:
        return 0
    tz = str(tz)
    if tz in TZS:
        return TZS[tz]
    m = re.match(r'^([+-])(\d{1,2}):?(\d{2})?$', tz)
    if not m:
        raise IFail('Unknown time-zone ID: %s' % tz)
    v = int(m.group(2)) * 60 + int(m.group(3) or 0)
    return v if m.group(1) == '+' else -v


def jcompile(fmt):
    named = {'strict_date_optional_time', 'date_optional_time', 'epoch_millis', 'epoch_second', 'ISO8601', 'UNIX', 'UNIX_MS', 'strict_date_time', 'date_time'}
    if fmt in named:
        return fmt
    if not fmt or re.search(r"[a-zA-Z]", re.sub(r"'[^']*'|yyyy|uuuu|yy|MMM|MM|M|dd|d|HH|H|mm|ss|S+|XXX|XX|X|ZZ|Z|EEE", '', fmt)):
        raise IFail('Invalid format: [%s]: Unknown pattern letter: %s' % (fmt, (re.findall(r'[a-zA-Z]', re.sub(r"'[^']*'|yyyy|uuuu|yy|MMM|MM|M|dd|d|HH|H|mm|ss|S+|XXX|XX|X|ZZ|Z|EEE", '', fmt)) or ['?'])[0]))
    rx, keys = '', []
    for tk in JT.findall(fmt):
        if tk.startswith("'"):
            rx += re.escape(tk[1:-1]) if tk != "''" else "'"
        elif tk in ('yyyy', 'uuuu'):
            rx += r'(\d{4})'; keys.append('y')
        elif tk == 'yy':
            rx += r'(\d{2})'; keys.append('yy')
        elif tk == 'MMM':
            rx += r'([A-Za-z]{3})'; keys.append('mon')
        elif tk in ('MM', 'dd', 'HH', 'mm', 'ss'):
            rx += r'(\d{2})'; keys.append(tk[0])
        elif tk in ('M', 'd', 'H'):
            rx += r'(\d{1,2})'; keys.append(tk)
        elif tk.startswith('S'):
            rx += r'(\d{%d})' % len(tk); keys.append('S')
        elif tk in ('Z', 'ZZ', 'XX', 'X', 'XXX'):
            rx += r'(Z|[+-]\d{2}:?\d{2}|[+-]\d{2})'; keys.append('off')
        elif tk == 'EEE':
            rx += r'[A-Za-z]{3}'
        else:
            rx += re.escape(tk)
    return (re.compile('^' + rx + '$'), keys)


def parse_one(v, fmt, tzm):
    s = str(v)
    if fmt in ('epoch_millis', 'UNIX_MS'):
        if re.match(r'^-?\d+(\.\d+)?$', s):
            return datetime.datetime.fromtimestamp(float(s) / 1000.0, UTC)
        raise IFail('x')
    if fmt in ('epoch_second', 'UNIX'):
        if re.match(r'^-?\d+(\.\d+)?$', s):
            return datetime.datetime.fromtimestamp(float(s), UTC)
        raise IFail('x')
    if fmt in ('strict_date_optional_time', 'date_optional_time', 'ISO8601', 'strict_date_time', 'date_time'):
        m = re.match(r'^(\d{4})(?:-(\d{2})(?:-(\d{2})(?:T(\d{2})(?::(\d{2})(?::(\d{2})(?:[.,](\d{1,9}))?)?)?(Z|[+-]\d{2}(?::?\d{2})?)?)?)?)?$', s)
        if not m or (fmt in ('strict_date_time', 'date_time') and not m.group(6)):
            raise IFail('x')
        y, mo, d, h, mi, se, fr, off = m.groups()
        try:
            dt = datetime.datetime(int(y), int(mo or 1), int(d or 1), int(h or 0), int(mi or 0), int(se or 0), int((fr or '0')[:6].ljust(6, '0')), tzinfo=UTC)
        except ValueError:
            raise IFail('x')
        o = tz_min(off if off is None or ':' in off or off == 'Z' or len(off) == 3 else off[:3] + ':' + off[3:]) if off else tzm
        return dt - datetime.timedelta(minutes=o)
    rx, keys = jcompile(fmt)
    m = rx.match(s)
    if not m:
        raise IFail('x')
    f = dict(zip(keys, m.groups()))
    try:
        y = int(f['y']) if 'y' in f else (2000 + int(f['yy']) if 'yy' in f else 1970)
        if 'mon' in f:
            if f['mon'].lower() not in MON:
                raise IFail('x')
            mo = MON.index(f['mon'].lower()) + 1
        else:
            mo = int(f.get('M', 1))
        frac = f.get('S', '0')
        dt = datetime.datetime(y, mo, int(f.get('d', 1)), int(f.get('H', 0)), int(f.get('m', 0)), int(f.get('s', 0)), int(frac[:6].ljust(6, '0')), tzinfo=UTC)
    except ValueError:
        raise IFail('x')
    off = f.get('off')
    o = tz_min('Z' if off == 'Z' else (off if ':' in off or len(off) == 3 else off[:3] + ':' + off[3:])) if off else tzm
    return dt - datetime.timedelta(minutes=o)


def parse_any(v, fmts, tzm):
    if isinstance(v, (int, float)) and not isinstance(v, bool) and any(f in ('epoch_millis', 'UNIX_MS') for f in fmts):
        return datetime.datetime.fromtimestamp(v / 1000.0, UTC)
    for f in fmts:
        try:
            return parse_one(v, f, tzm)
        except IFail:
            continue
    raise IFail('unable to parse date [%s]' % v)


def jformat(fmt, dt, tzm):
    """dt(UTC aware)를 tzm 분 시간대의 자바 패턴 글자로"""
    if fmt in ('strict_date_optional_time', 'ISO8601', 'date_optional_time'):
        fmt = "yyyy-MM-dd'T'HH:mm:ss.SSSXXX"
    lt = dt + datetime.timedelta(minutes=tzm)
    out = ''
    for tk in JT.findall(fmt):
        if tk.startswith("'"):
            out += tk[1:-1] if tk != "''" else "'"
        elif tk in ('yyyy', 'uuuu'):
            out += '%04d' % lt.year
        elif tk == 'yy':
            out += '%02d' % (lt.year % 100)
        elif tk == 'MMM':
            out += MON[lt.month - 1].capitalize()
        elif tk == 'MM':
            out += '%02d' % lt.month
        elif tk == 'M':
            out += str(lt.month)
        elif tk == 'dd':
            out += '%02d' % lt.day
        elif tk == 'd':
            out += str(lt.day)
        elif tk == 'HH':
            out += '%02d' % lt.hour
        elif tk == 'H':
            out += str(lt.hour)
        elif tk == 'mm':
            out += '%02d' % lt.minute
        elif tk == 'ss':
            out += '%02d' % lt.second
        elif tk.startswith('S'):
            out += ('%06d' % lt.microsecond + '000')[:len(tk)]
        elif tk in ('XXX', 'XX', 'X', 'Z', 'ZZ'):
            if tzm == 0 and tk.startswith('X'):
                out += 'Z'
            else:
                sg = '+' if tzm >= 0 else '-'
                a = abs(tzm)
                out += '%s%02d%s%02d' % (sg, a // 60, ':' if tk in ('XXX', 'ZZ') else '', a % 60)
        elif tk == 'EEE':
            out += ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'][lt.weekday()]
        else:
            out += tk
    return out


def rounddt(dt, unit, tzm):
    lt = dt + datetime.timedelta(minutes=tzm)
    if unit == 'y':
        lt = lt.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
    elif unit == 'M':
        lt = lt.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    elif unit == 'w':
        lt = (lt - datetime.timedelta(days=lt.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)
    elif unit == 'd':
        lt = lt.replace(hour=0, minute=0, second=0, microsecond=0)
    elif unit in ('h', 'H'):
        lt = lt.replace(minute=0, second=0, microsecond=0)
    elif unit == 'm':
        lt = lt.replace(second=0, microsecond=0)
    else:
        lt = lt.replace(microsecond=0)
    return lt - datetime.timedelta(minutes=tzm)


# ---------------------------------------------------------------- grok
GP = {'USERNAME': r'[a-zA-Z0-9._-]+', 'USER': '%{USERNAME}', 'INT': r'(?:[+-]?(?:[0-9]+))',
      'BASE10NUM': r'(?<![0-9.+-])(?:[+-]?(?:[0-9]+(?:\.[0-9]+)?|\.[0-9]+))', 'NUMBER': '(?:%{BASE10NUM})', 'BASE16NUM': r'(?<![0-9A-Fa-f])(?:[+-]?(?:0x)?(?:[0-9A-Fa-f]+))',
      'POSINT': r'\b(?:[1-9][0-9]*)\b', 'NONNEGINT': r'\b(?:[0-9]+)\b', 'WORD': r'\b\w+\b', 'NOTSPACE': r'\S+', 'SPACE': r'\s*', 'DATA': r'.*?', 'GREEDYDATA': r'.*',
      'QUOTEDSTRING': r'"(?:[^"\\]|\\.)*"', 'QS': '%{QUOTEDSTRING}', 'UUID': r'[A-Fa-f0-9]{8}-(?:[A-Fa-f0-9]{4}-){3}[A-Fa-f0-9]{12}',
      'IPV4': r'(?<![0-9])(?:(?:[0-1]?[0-9]{1,2}|2[0-4][0-9]|25[0-5])[.](?:[0-1]?[0-9]{1,2}|2[0-4][0-9]|25[0-5])[.](?:[0-1]?[0-9]{1,2}|2[0-4][0-9]|25[0-5])[.](?:[0-1]?[0-9]{1,2}|2[0-4][0-9]|25[0-5]))(?![0-9])',
      'IPV6': r'(?:(?:[0-9A-Fa-f]{1,4}:){7}[0-9A-Fa-f]{1,4}|(?:[0-9A-Fa-f]{1,4}:){1,7}:|(?:[0-9A-Fa-f]{1,4}:){1,6}:[0-9A-Fa-f]{1,4}|::(?:[0-9A-Fa-f]{1,4}:){0,6}[0-9A-Fa-f]{1,4}|::)',
      'IP': '(?:%{IPV6}|%{IPV4})', 'HOSTNAME': r'\b(?:[0-9A-Za-z][0-9A-Za-z-]{0,62})(?:\.(?:[0-9A-Za-z][0-9A-Za-z-]{0,62}))*(?:\.?|\b)',
      'IPORHOST': '(?:%{IP}|%{HOSTNAME})', 'HOSTPORT': '%{IPORHOST}:%{POSINT}',
      'MONTH': r'\b(?:[Jj]an(?:uary)?|[Ff]eb(?:ruary)?|[Mm]ar(?:ch)?|[Aa]pr(?:il)?|[Mm]ay|[Jj]un(?:e)?|[Jj]ul(?:y)?|[Aa]ug(?:ust)?|[Ss]ep(?:tember)?|[Oo]ct(?:ober)?|[Nn]ov(?:ember)?|[Dd]ec(?:ember)?)\b',
      'MONTHNUM': r'(?:0?[1-9]|1[0-2])', 'MONTHDAY': r'(?:(?:0[1-9])|(?:[12][0-9])|(?:3[01])|[1-9])', 'YEAR': r'(?:\d\d){1,2}', 'HOUR': r'(?:2[0123]|[01]?[0-9])',
      'MINUTE': r'(?:[0-5][0-9])', 'SECOND': r'(?:(?:[0-5]?[0-9]|60)(?:[:.,][0-9]+)?)', 'TIME': r'(?<![0-9])%{HOUR}:%{MINUTE}(?::%{SECOND})(?![0-9])',
      'ISO8601_TIMEZONE': r'(?:Z|[+-]%{HOUR}(?::?%{MINUTE}))', 'TIMESTAMP_ISO8601': r'%{YEAR}-%{MONTHNUM}-%{MONTHDAY}[T ]%{HOUR}:?%{MINUTE}(?::?%{SECOND})?%{ISO8601_TIMEZONE}?',
      'HTTPDATE': r'%{MONTHDAY}/%{MONTH}/%{YEAR}:%{TIME} %{INT}',
      'LOGLEVEL': r'(?:[Aa]lert|ALERT|[Tt]race|TRACE|[Dd]ebug|DEBUG|[Nn]otice|NOTICE|[Ii]nfo?(?:rmation)?|INFO?(?:RMATION)?|[Ww]arn?(?:ing)?|WARN?(?:ING)?|[Ee]rr?(?:or)?|ERR?(?:OR)?|[Cc]rit?(?:ical)?|CRIT?(?:ICAL)?|[Ff]atal|FATAL|[Ss]evere|SEVERE|EMERG(?:ENCY)?|[Ee]merg(?:ency)?)',
      'URIPATH': r"(?:/[A-Za-z0-9$.+!*'(){},~:;=@#%&_\-]*)+", 'URIPARAM': r"\?[A-Za-z0-9$.+!*'|(){},~@#%&/=:;_?\-\[\]<>]*", 'URIPATHPARAM': '%{URIPATH}(?:%{URIPARAM})?'}
GREF = re.compile(r'%\{(\w+)(?::([\w.@\[\]-]+))?(?::(int|long|float|double|boolean|string))?\}')


def grok_compile(pat, defs):
    caps = []

    def exp(p, depth):
        if depth > 20:
            raise IFail('circular reference in pattern [%s]' % p)

        def rep(m):
            nm, fld, ty = m.groups()
            d = defs.get(nm, GP.get(nm))
            if d is None:
                raise IFail('Unable to find pattern [%s] in Grok\'s pattern dictionary' % nm)
            inner = exp(d, depth + 1)
            if fld:
                caps.append((fld, ty))
                return '(?P<g%d>%s)' % (len(caps) - 1, inner)
            return '(?:%s)' % inner
        return GREF.sub(rep, p)
    rx = exp(pat, 0)
    try:
        return re.compile(rx), caps
    except re.error as e:
        raise IFail('Invalid regex pattern found in: [%s]. %s' % (pat, e))


# ---------------------------------------------------------------- ingest
PROC_REQ = {'set': ['field'], 'rename': ['field', 'target_field'], 'remove': ['field'], 'lowercase': ['field'], 'uppercase': ['field'], 'trim': ['field'],
            'convert': ['field', 'type'], 'date': ['field', 'formats'], 'date_index_name': ['field', 'date_rounding'], 'grok': ['field', 'patterns'],
            'fail': ['message'], 'drop': [], 'append': ['field', 'value'], 'pipeline': ['name']}
COMMON = {'tag', 'description', 'if', 'ignore_failure', 'on_failure'}
PROC_OPT = {'set': {'value', 'copy_from', 'override', 'ignore_empty_value', 'media_type'}, 'rename': {'ignore_missing', 'override'}, 'remove': {'ignore_missing', 'keep'},
            'lowercase': {'target_field', 'ignore_missing'}, 'uppercase': {'target_field', 'ignore_missing'}, 'trim': {'target_field', 'ignore_missing'},
            'convert': {'target_field', 'ignore_missing'}, 'date': {'target_field', 'timezone', 'locale', 'output_format'},
            'date_index_name': {'index_name_prefix', 'date_formats', 'timezone', 'locale', 'index_name_format'}, 'grok': {'pattern_definitions', 'ignore_missing', 'trace_match', 'ecs_compatibility'},
            'fail': set(), 'drop': set(), 'append': {'allow_duplicates'}, 'pipeline': {'ignore_missing_pipeline'}}


def perr(reason, ptype=None, prop=None, typ='parse_exception'):
    extra = {}
    if prop:
        extra['property_name'] = prop
    if ptype:
        extra['processor_type'] = ptype
    return E(400, typ, reason, **extra)


def vproc(p):
    if not isinstance(p, dict) or len(p) != 1:
        raise perr('[processors] each processor must be an object with a single key')
    (t, cfg), = p.items()
    if t not in PROC_REQ:
        raise perr('No processor type exists with name [%s]' % t, t)
    if not isinstance(cfg, dict):
        raise perr('[%s] processor config must be an object' % t, t)
    for k in PROC_REQ[t]:
        if k not in cfg:
            if t == 'set' and k == 'field':
                pass
            raise perr('[%s] required property is missing' % k, t, k)
    if t == 'set' and 'value' not in cfg and 'copy_from' not in cfg:
        raise perr('[value] required property is missing', t, 'value')
    for k in cfg:
        if k not in COMMON and k not in PROC_OPT[t] and k not in PROC_REQ[t]:
            raise perr('processor [%s] doesn\'t support one or more provided configuration parameters [%s]' % (t, k), t, None, 'illegal_argument_exception')
    if 'if' in cfg:
        raise perr('[lab] 이 흉내 서버는 if 조건(painless)을 실행하지 않습니다. ignore_missing·override·on_failure 로 풀어 보세요', t)
    try:
        if t == 'date':
            if not isinstance(cfg['formats'], list) or not cfg['formats']:
                raise perr('[formats] property isn\'t a list, but of type [java.lang.String]', t, 'formats')
            for f in cfg['formats']:
                jcompile(f)
            tz_min(cfg.get('timezone', 'UTC'))
            if 'output_format' in cfg:
                jcompile(cfg['output_format'])
        if t == 'date_index_name':
            if cfg['date_rounding'] not in ('y', 'M', 'w', 'd', 'h', 'm', 's'):
                raise perr('date_rounding [%s] not supported' % cfg['date_rounding'], t, 'date_rounding')
            for f in cfg.get('date_formats', []):
                jcompile(f)
            tz_min(cfg.get('timezone', 'UTC'))
        if t == 'grok':
            if not isinstance(cfg['patterns'], list) or not cfg['patterns']:
                raise perr('[patterns] List of patterns must not be empty', t, 'patterns')
            for pt in cfg['patterns']:
                grok_compile(pt, cfg.get('pattern_definitions', {}))
        if t == 'convert' and cfg['type'] not in ('integer', 'long', 'float', 'double', 'string', 'boolean', 'auto', 'ip'):
            raise perr('type [%s] not supported, cannot convert field.' % cfg['type'], t, 'type')
    except IFail as f:
        raise perr(f.reason, t)
    for q in cfg.get('on_failure', []) or []:
        vproc(q)


def vpipe(body):
    if not isinstance(body, dict):
        raise perr('[processors] required property is missing', None, 'processors')
    if 'processors' not in body:
        raise perr('[processors] required property is missing', None, 'processors')
    if not isinstance(body['processors'], list):
        raise perr('[processors] property isn\'t a list, but of type [%s]' % type(body['processors']).__name__, None, 'processors')
    for k in body:
        if k not in ('description', 'processors', 'on_failure', 'version', '_meta', 'deprecated'):
            raise perr('pipeline [%s] doesn\'t support one or more provided configuration parameters [%s]' % ('?', k))
    for p in body['processors'] + (body.get('on_failure') or []):
        vproc(p)


class Drop(Exception):
    pass


class PFail(Exception):
    def __init__(self, typ, reason, ptype, tag):
        Exception.__init__(self, reason)
        self.typ, self.reason, self.ptype, self.tag = typ, reason, ptype, tag


def area(D, path):
    if path in ('_index', '_id', '_routing', '_version', '_version_type'):
        return D['meta'], [path]
    if path.startswith('_ingest.'):
        return D['ing'], path.split('.')[1:]
    if path.startswith('_source.'):
        path = path[8:]
    return D['src'], path.split('.')


def dget(D, path):
    root, ps = area(D, path)
    cur = root
    for i, p in enumerate(ps):
        if isinstance(cur, dict) and p in cur:
            cur = cur[p]
        elif isinstance(cur, list) and p.isdigit() and int(p) < len(cur):
            cur = cur[int(p)]
        else:
            raise IFail('field [%s] not present as part of path [%s]' % (p, path))
    return cur


def dhas(D, path):
    try:
        dget(D, path)
        return True
    except IFail:
        return False


def dset(D, path, v):
    root, ps = area(D, path)
    cur = root
    for i, p in enumerate(ps[:-1]):
        if p not in cur or cur[p] is None:
            cur[p] = {}
        if not isinstance(cur[p], dict):
            raise IFail('cannot set [%s] with parent object of type [%s] as part of path [%s]' % (ps[i + 1], jtype(cur[p]), path))
        cur = cur[p]
    cur[ps[-1]] = v


def ddel(D, path):
    root, ps = area(D, path)
    cur = root
    for p in ps[:-1]:
        if not isinstance(cur, dict) or p not in cur:
            raise IFail('field [%s] not present as part of path [%s]' % (p, path))
        cur = cur[p]
    if not isinstance(cur, dict) or ps[-1] not in cur:
        raise IFail('field [%s] not present as part of path [%s]' % (ps[-1], path))
    del cur[ps[-1]]


def jtype(v):
    return {bool: 'java.lang.Boolean', int: 'java.lang.Integer', float: 'java.lang.Double', str: 'java.lang.String', list: 'java.util.ArrayList', dict: 'java.util.LinkedHashMap'}.get(type(v), 'java.lang.Object')


def tmpl(s, D):
    if not isinstance(s, str):
        return s

    def rep(m):
        try:
            v = dget(D, m.group(1).strip())
        except IFail:
            return ''
        return json.dumps(v) if isinstance(v, (dict, list)) else ('true' if v is True else 'false' if v is False else str(v))
    return re.sub(r'\{\{\{\s*([^}]+?)\s*\}\}\}|\{\{\s*([^}]+?)\s*\}\}', lambda m: rep(m) if m.group(1) else rep(type('M', (), {'group': lambda self, i: m.group(2)})()), s)


def strf(D, cfg, t, fn):
    f = tmpl(cfg['field'], D)
    if not dhas(D, f) or dget(D, f) is None:
        if cfg.get('ignore_missing'):
            return
        if dhas(D, f):
            raise IFail('field [%s] is null, cannot %s.' % (f, {'lowercase': 'convert to lowercase', 'uppercase': 'convert to uppercase', 'trim': 'trim whitespace'}[t]))
        dget(D, f)
    v = dget(D, f)
    if isinstance(v, list):
        if not all(isinstance(x, str) for x in v):
            raise IFail('value [%s] of type [%s] in list field [%s] cannot be cast to [java.lang.String]' % (v, jtype(v[0]), f))
        out = [fn(x) for x in v]
    elif not isinstance(v, str):
        raise IFail('field [%s] of type [%s] cannot be cast to [java.lang.String]' % (f, jtype(v)))
    else:
        out = fn(v)
    dset(D, cfg.get('target_field', f), out)


def conv(v, ty, f):
    def one(x):
        if ty == 'string':
            return x if isinstance(x, str) else json.dumps(x) if isinstance(x, (dict, list)) else str(x).lower() if isinstance(x, bool) else str(x)
        if ty in ('integer', 'long'):
            try:
                return int(str(x).strip(), 0) if re.match(r'^\s*[+-]?(0x[0-9a-fA-F]+|\d+)\s*$', str(x)) else int(x) if isinstance(x, (int,)) and not isinstance(x, bool) else (_ for _ in ()).throw(ValueError())
            except (ValueError, TypeError):
                raise IFail('unable to convert [%s] to %s' % (x, ty))
        if ty in ('float', 'double'):
            try:
                return float(x) if not isinstance(x, bool) else (_ for _ in ()).throw(ValueError())
            except (ValueError, TypeError):
                raise IFail('unable to convert [%s] to %s' % (x, ty))
        if ty == 'boolean':
            if str(x).lower() in ('true', 'false'):
                return str(x).lower() == 'true'
            raise IFail('[%s] is not a boolean value, cannot convert to boolean' % x)
        if ty == 'ip':
            return x
        if ty == 'auto':
            s = str(x)
            if re.match(r'^[+-]?\d+$', s):
                return int(s)
            try:
                return float(s)
            except ValueError:
                return x if s.lower() not in ('true', 'false') else s.lower() == 'true'
        return x
    return [one(x) for x in v] if isinstance(v, list) else one(v)


def p_exec(t, cfg, D):
    if t == 'set':
        f = tmpl(cfg['field'], D)
        if not cfg.get('override', True) and dhas(D, f) and dget(D, f) is not None:
            return
        if 'copy_from' in cfg:
            v = copy.deepcopy(dget(D, cfg['copy_from']))
        else:
            v = cfg['value']
            v = tmpl(v, D) if isinstance(v, str) else copy.deepcopy(v)
        if cfg.get('ignore_empty_value') and (v is None or v == ''):
            return
        dset(D, f, v)
    elif t == 'append':
        f = tmpl(cfg['field'], D)
        cur = dget(D, f) if dhas(D, f) else []
        cur = cur if isinstance(cur, list) else [cur]
        add = cfg['value'] if isinstance(cfg['value'], list) else [cfg['value']]
        for x in add:
            x = tmpl(x, D)
            if cfg.get('allow_duplicates', True) or x not in cur:
                cur.append(x)
        dset(D, f, cur)
    elif t == 'rename':
        f, tf = tmpl(cfg['field'], D), tmpl(cfg['target_field'], D)
        if not dhas(D, f):
            if cfg.get('ignore_missing'):
                return
            raise IFail('field [%s] doesn\'t exist' % f)
        if dhas(D, tf) and not cfg.get('override', False):
            raise IFail('field [%s] already exists' % tf)
        v = dget(D, f)
        ddel(D, f)
        dset(D, tf, v)
    elif t == 'remove':
        fs = cfg['field'] if isinstance(cfg['field'], list) else [cfg['field']]
        for f in fs:
            f = tmpl(f, D)
            if not dhas(D, f):
                if cfg.get('ignore_missing'):
                    continue
            ddel(D, f)
    elif t in ('lowercase', 'uppercase', 'trim'):
        strf(D, cfg, t, {'lowercase': lambda s: s.lower(), 'uppercase': lambda s: s.upper(), 'trim': lambda s: s.strip()}[t])
    elif t == 'convert':
        f = cfg['field']
        if not dhas(D, f) or dget(D, f) is None:
            if cfg.get('ignore_missing'):
                return
            if dhas(D, f):
                raise IFail('Field [%s] is null, cannot be converted to type [%s]' % (f, cfg['type']))
            dget(D, f)
        dset(D, cfg.get('target_field', f), conv(dget(D, f), cfg['type'], f))
    elif t == 'date':
        v = dget(D, cfg['field'])
        tzm = tz_min(tmpl(cfg.get('timezone', 'UTC'), D))
        dt = parse_any(v, cfg['formats'], tzm)
        dset(D, cfg.get('target_field', '@timestamp'), jformat(cfg.get('output_format', "yyyy-MM-dd'T'HH:mm:ss.SSSXXX"), dt, tzm))
    elif t == 'date_index_name':
        v = dget(D, cfg['field'])
        tzs = cfg.get('timezone', 'UTC')
        tzm = tz_min(tzs)
        dt = parse_any(v, cfg.get('date_formats', ["yyyy-MM-dd'T'HH:mm:ss.SSSXX"]), tzm)
        pre = tmpl(cfg.get('index_name_prefix', ''), D)
        D['meta']['_index'] = '<%s{%s||/%s{%s|%s}}>' % (pre, jformat("yyyy-MM-dd'T'HH:mm:ss.SSSXX", dt, 0), tmpl(cfg['date_rounding'], D),
                                                        tmpl(cfg.get('index_name_format', 'yyyy-MM-dd'), D), tzs)
    elif t == 'grok':
        f = cfg['field']
        if not dhas(D, f) or dget(D, f) is None:
            if cfg.get('ignore_missing'):
                return
            if dhas(D, f):
                raise IFail('field [%s] is null, cannot process it.' % f)
            dget(D, f)
        v = dget(D, f)
        if not isinstance(v, str):
            raise IFail('field [%s] of type [%s] cannot be cast to [java.lang.String]' % (f, jtype(v)))
        for i, pt in enumerate(cfg['patterns']):
            rx, caps = grok_compile(pt, cfg.get('pattern_definitions', {}))
            m = rx.search(v)
            if m:
                done = set()
                for gi, (fld, ty) in enumerate(caps):
                    x = m.group('g%d' % gi)
                    if x is None or fld in done:
                        continue
                    done.add(fld)
                    if ty in ('int', 'long'):
                        try:
                            x = int(x)
                        except ValueError:
                            x = int(float(x))
                    elif ty in ('float', 'double'):
                        x = float(x)
                    elif ty == 'boolean':
                        x = x.lower() == 'true'
                    dset(D, fld, x)
                if cfg.get('trace_match'):
                    dset(D, '_ingest._grok_match_index', str(i))
                return
        raise IFail('Provided Grok expressions do not match field value: [%s]' % v)
    elif t == 'fail':
        raise IFail(tmpl(cfg['message'], D), 'fail_processor_exception')
    elif t == 'drop':
        raise Drop()
    elif t == 'pipeline':
        name = tmpl(cfg['name'], D)
        if name not in S.get('pipelines', {}):
            if cfg.get('ignore_missing_pipeline'):
                return
            raise IFail('Pipeline processor configured for non-existent pipeline [%s]' % name)
        run_procs(S['pipelines'][name]['processors'], D, None, S['pipelines'][name].get('on_failure'), name)


def run_procs(procs, D, trace, pipe_fail=None, pname=None):
    try:
        for p in procs:
            (t, cfg), = p.items()
            try:
                p_exec(t, cfg, D)
                if trace is not None:
                    trace.append({"processor_type": t, "status": "success", "doc": snapshot(D), **({"tag": cfg['tag']} if 'tag' in cfg else {})})
            except IFail as f:
                if cfg.get('ignore_failure'):
                    if trace is not None:
                        trace.append({"processor_type": t, "status": "error_ignored", "ignored_error": {"error": {"root_cause": [{"type": f.typ, "reason": f.reason}], "type": f.typ, "reason": f.reason}}, "doc": snapshot(D)})
                    continue
                if cfg.get('on_failure'):
                    if trace is not None:
                        trace.append({"processor_type": t, "status": "error", "error": {"root_cause": [{"type": f.typ, "reason": f.reason}], "type": f.typ, "reason": f.reason}})
                    D['ing'].update({'on_failure_message': f.reason, 'on_failure_processor_type': t, 'on_failure_pipeline': pname or ''})
                    if 'tag' in cfg:
                        D['ing']['on_failure_processor_tag'] = cfg['tag']
                    run_procs(cfg['on_failure'], D, trace, None, pname)
                    for k in ('on_failure_message', 'on_failure_processor_type', 'on_failure_processor_tag', 'on_failure_pipeline'):
                        D['ing'].pop(k, None)
                    continue
                if trace is not None:
                    trace.append({"processor_type": t, "status": "error", "error": {"root_cause": [{"type": f.typ, "reason": f.reason}], "type": f.typ, "reason": f.reason}})
                raise PFail(f.typ, f.reason, t, cfg.get('tag'))
    except PFail as f:
        if pipe_fail:
            D['ing'].update({'on_failure_message': f.reason, 'on_failure_processor_type': f.ptype, 'on_failure_pipeline': pname or ''})
            if f.tag:
                D['ing']['on_failure_processor_tag'] = f.tag
            run_procs(pipe_fail, D, trace, None, pname)
            for k in ('on_failure_message', 'on_failure_processor_type', 'on_failure_processor_tag', 'on_failure_pipeline'):
                D['ing'].pop(k, None)
            return
        raise


def snapshot(D):
    m = D['meta']
    out = {"_index": m.get('_index'), "_version": "-3", "_id": m.get('_id') if m.get('_id') is not None else '_id', "_source": copy.deepcopy(D['src'])}
    out["_ingest"] = {k: v for k, v in D['ing'].items()}
    return out


def newD(src, meta):
    return {'src': copy.deepcopy(src), 'meta': dict(meta), 'ing': {'timestamp': iso(now())[:-1] + '000Z'}}


def run_named(name, doc, meta):
    pl = S.get('pipelines', {}).get(name)
    if pl is None:
        raise E(400, 'illegal_argument_exception', 'pipeline with id [%s] does not exist' % name)
    D = newD(doc, meta)
    try:
        run_procs(pl['processors'], D, None, pl.get('on_failure'), name)
    except Drop:
        return None
    except PFail as f:
        e = E(400 if f.typ != 'fail_processor_exception' else 500, f.typ, f.reason)
        raise e
    S['hist'].append({'type': 'ingest', 'pipeline': name, 't': now()})
    return D['src'], D['meta']


def simulate(body, name, qs):
    if not isinstance(body, dict) or 'docs' not in body:
        raise perr('[docs] required property is missing', None, 'docs')
    if name is None:
        if 'pipeline' not in body:
            raise perr('[pipeline] required property is missing', None, 'pipeline')
        pl = body['pipeline']
        vpipe(pl)
    else:
        pl = S.get('pipelines', {}).get(name)
        if pl is None:
            raise E(404, 'resource_not_found_exception', 'pipeline [%s] is missing' % name)
    verbose = 'verbose' in qs and qs['verbose'][0] in ('', 'true')
    out = []
    for d in body['docs']:
        if not isinstance(d, dict) or '_source' not in d:
            raise perr('[_source] required property is missing', None, '_source')
        D = newD(d['_source'], {'_index': d.get('_index', '_index'), '_id': d.get('_id', '_id')})
        trace = [] if verbose else None
        try:
            run_procs(pl['processors'], D, trace, pl.get('on_failure'), name or '_simulate_pipeline')
            if verbose:
                out.append({"processor_results": trace})
            else:
                out.append({"doc": snapshot(D)})
        except Drop:
            if verbose:
                trace.append({"processor_type": "drop", "status": "dropped"})
                out.append({"processor_results": trace})
            else:
                out.append(None)
        except PFail as f:
            if verbose:
                out.append({"processor_results": trace})
            else:
                out.append({"error": {"root_cause": [{"type": f.typ, "reason": f.reason}], "type": f.typ, "reason": f.reason}})
    S['hist'].append({'type': 'simulate', 'pipeline': name, 't': now()})
    return {"docs": out}


# ---------------------------------------------------------------- _bulk(문서 저장소)
BULK_META = {'_index', '_id', 'routing', 'if_seq_no', 'if_primary_term', 'version', 'version_type', 'pipeline', 'require_alias', 'retry_on_conflict', 'dynamic_templates', '_source', 'op_type', 'require_data_stream'}


def dbulk(raw, default, qs):
    txt = raw.decode('utf-8', 'replace')
    if txt and not txt.endswith('\n'):
        raise E(400, 'illegal_argument_exception', 'The bulk request must be terminated by a newline [\\n]')
    lines = txt.split('\n')[:-1] if txt else []
    ops, i = [], 0
    while i < len(lines):
        if not lines[i].strip():
            i += 1
            continue
        try:
            act = json.loads(lines[i])
        except ValueError:
            s = lines[i].strip()
            found = 'VALUE_STRING' if s.startswith('"') else 'END_OBJECT' if s.startswith('}') else 'START_ARRAY' if s.startswith('[') else 'VALUE_NUMBER'
            if s.startswith('{'):
                raise E(400, 'x_content_parse_exception', '[%d:%d] Unexpected end-of-input: expected close marker for Object' % (i + 1, len(lines[i]) + 1))
            raise E(400, 'illegal_argument_exception', 'Malformed action/metadata line [%d], expected START_OBJECT or END_OBJECT but found [%s]' % (i + 1, found))
        if not isinstance(act, dict) or len(act) != 1:
            if isinstance(act, dict) and act:
                raise E(400, 'illegal_argument_exception', 'Malformed action/metadata line [%d], expected field [create], [delete], [index] or [update] but found [%s]' % (i + 1, list(act)[0]))
            raise E(400, 'illegal_argument_exception', 'Malformed action/metadata line [%d], expected START_OBJECT or END_OBJECT but found [%s]' % (i + 1, 'VALUE_STRING'))
        (op, meta), = act.items()
        if op not in ('index', 'create', 'delete', 'update'):
            raise E(400, 'illegal_argument_exception', 'Malformed action/metadata line [%d], expected field [create], [delete], [index] or [update] but found [%s]' % (i + 1, op))
        if not isinstance(meta, dict):
            raise E(400, 'illegal_argument_exception', 'Malformed action/metadata line [%d], expected START_OBJECT but found [%s]' % (i + 1, 'VALUE_STRING'))
        for k in meta:
            if k not in BULK_META:
                raise E(400, 'illegal_argument_exception', 'Action/metadata line [%d] contains an unknown parameter [%s]' % (i + 1, k))
        if not meta.get('_index') and not default:
            raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: index is missing;')
        if op == 'delete':
            ops.append((op, meta, None, i + 1))
            i += 1
            continue
        if i + 1 >= len(lines):
            raise E(400, 'illegal_argument_exception', 'The bulk request must be terminated by a newline [\\n]')
        src = lines[i + 1]
        try:
            doc = json.loads(src)
        except ValueError:
            s = src.strip()
            if s.startswith('{') or not s:
                doc = ValueError('[1:%d] Unexpected end-of-input: expected close marker for Object' % (len(src) + 1))
            else:
                doc = ValueError('[1:1] Unexpected character')
        if op == 'update' and isinstance(doc, dict):
            for k in doc:
                if k not in UPD_KEYS:
                    raise E(400, 'x_content_parse_exception', '[1:2] [UpdateRequest] unknown field [%s]' % k)
        ops.append((op, meta, doc, i + 1))
        i += 2
    items, errors = [], False
    t0 = now()
    rej = S.get('lab_reject')
    seen = {}
    h0 = len(S['hist'])
    for op, meta, doc, ln in ops:
        tgt = meta.get('_index') or default
        did = meta.get('_id')
        mq = {k: [str(meta[k])] for k in ('if_seq_no', 'if_primary_term') if k in meta}
        mq['refresh'] = qs.get('refresh', [None])
        pl = meta.get('pipeline', qs.get('pipeline', [None])[0])
        try:
            if rej and tgt == rej['index']:
                seen[tgt] = seen.get(tgt, 0) + 1
                if seen[tgt] > rej['cap'] or RNG.random() < rej['rate']:
                    nid = S['nodes'][sorted(S['nodes'])[0]]
                    raise E(429, 'es_rejected_execution_exception',
                            'rejected execution of primary operation [shard_detail=[%s][0]][%s/%s] on EsThreadPoolExecutor[name = %s/write, queue capacity = %d, task execution stats = [queued tasks = %d, completed tasks = %d]]'
                            % (tgt, sorted(S['nodes'])[0], nid['id'][:8], sorted(S['nodes'])[0], rej['cap'], rej['cap'], RNG.randint(100000, 900000)))
            if isinstance(doc, ValueError):
                raise E(400, 'document_parsing_exception', str(doc))
            if op == 'delete':
                st, r = ddelete(tgt, did, mq)
            elif op == 'update':
                if did is None:
                    raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: id is missing;')
                st, r = dupdate(tgt, did, doc, mq)
            else:
                st, r = dwrite(tgt, doc, did, op, mq, pipeline=pl if pl is not None else None)
            r = dict(r, status=st)
            items.append({op: r})
            if st >= 400 and not (op == 'delete' and st == 404):
                errors = True  # 진짜 ES 도 지울 문서가 없는 delete(not_found)는 errors 로 치지 않는다
        except E as e:
            errors = True
            d = {"_index": resolve_target(tgt) if tgt else tgt, "_id": did if did is not None else uid(20), "status": e.st, "error": eb2(e)['error']}
            d['error'].pop('root_cause', None)
            items.append({op: d})
    for h in S['hist'][h0:]:
        h['bulk'] = True
    okn = {}
    for it in items:
        (_, d), = it.items()
        if d.get('status') in (200, 201):
            okn[d['_index']] = okn.get(d['_index'], 0) + 1
    S['hist'].append({'type': 'dbulk', 'n': len(ops), 'ok': sum(okn.values()), 'indices': sorted(okn), 't': now(), 'refresh': qs.get('refresh', [None])[0],
                      'pipeline': qs.get('pipeline', [None])[0]})
    return {"errors": errors, "took": max(1, now() - t0), "items": items}, sorted(okn)


# ---------------------------------------------------------------- 동기 reindex(문서 저장소)
def dreindex(body, qs):
    if not isinstance(body, dict) or 'source' not in body or 'dest' not in body:
        raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: use _all if you really want to copy from all existing indexes;2: destination index is missing;')
    src = body['source'].get('index')
    src = ','.join(src) if isinstance(src, list) else src
    dest = body['dest'].get('index')
    if not src or not dest:
        raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: index must be specified;')
    names = resolve(src)
    if dest in names:
        raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: reindex cannot write into an index its reading from [%s];' % dest)
    q = body['source'].get('query', {'match_all': {}})
    hs = hits_of(names, q)
    if 'max_docs' in body:
        hs = hs[:int(body['max_docs'])]
    t0 = now()
    created = updated = 0
    fails = []
    op = body['dest'].get('op_type', 'index')
    pl = body['dest'].get('pipeline')
    auto = dest not in S['indices'] and not alias_members(dest)
    for n, did, s in hs:
        try:
            st, r = dwrite(dest, copy.deepcopy(s), did, op, {}, pipeline=pl if pl else '_none' if not pl and False else pl, hist=False)
            if r.get('result') == 'created':
                created += 1
            elif r.get('result') == 'updated':
                updated += 1
        except E as e:
            fails.append({"index": dest, "id": did, "cause": {"type": e.typ, "reason": e.reason, **({"index_uuid": S['indices'][dest]['uuid'], "index": dest} if dest in S['indices'] else {})}, "status": e.st})
            if body.get('conflicts') != 'proceed' or e.st != 409:
                break
    S['hist'].append({'type': 'dreindex', 'src': names, 'dest': dest, 'auto': auto, 'n': created + updated, 't': now()})
    res = {"took": max(1, now() - t0), "timed_out": False, "total": len(hs), "updated": updated, "created": created, "deleted": 0, "batches": len(hs) // 1000 + 1,
           "version_conflicts": sum(1 for f in fails if f['status'] == 409), "noops": 0, "retries": {"bulk": 0, "search": 0}, "throttled_millis": 0,
           "requests_per_second": -1.0, "throttled_until_millis": 0, "failures": fails}
    return res


# ---------------------------------------------------------------- filter_path
def fpath(obj, pats):
    if not pats:
        return obj
    if isinstance(obj, list):
        out = [fpath(x, pats) for x in obj]
        return [x for x in out if x not in (None, {}, [])]
    if not isinstance(obj, dict):
        return obj
    out = {}
    for k, v in obj.items():
        sub, whole = [], False
        for p in pats:
            if p[0] == '**':
                if len(p) == 1:
                    whole = True
                sub.append(p)
                if len(p) > 1 and fnmatch.fnmatchcase(k, p[1]):
                    if len(p) == 2:
                        whole = True
                    else:
                        sub.append(p[2:])
            elif fnmatch.fnmatchcase(k, p[0]):
                if len(p) == 1:
                    whole = True
                else:
                    sub.append(p[1:])
        if whole:
            out[k] = v
        elif sub:
            r = fpath(v, sub)
            if r not in (None, {}, []) and isinstance(v, (dict, list)):
                out[k] = r
    return out


HB = H


class H2(HB):
    def any(self):
        u = urlsplit(self.path)
        qs = parse_qs(u.query, keep_blank_values=True)
        fp = qs.get('filter_path', [''])[0]
        self._fp = [x.split('.') for x in fp.split(',') if x] if fp else None
        return HB.any(self)

    def send(self, code, obj, pretty=False):
        if getattr(self, '_fp', None) and isinstance(obj, dict):
            obj = fpath(obj, self._fp)
        return HB.send(self, code, obj, pretty)

    def route(self, parts, qs, raw, path):
        self._wait = []
        r = HB.route(self, parts, qs, raw, path)
        if self._wait:
            end = time.time() + 30
            while time.time() < end:
                with LOCK:
                    tick()
                    ok = all(n not in S['indices'] or S['indices'][n]['last_ref'] >= t for n, t in self._wait)
                    if ok:
                        save()
                        break
                time.sleep(0.1)
        return r

    def after_write(self, names, qs):
        rf = qs.get('refresh', [None])[0]
        if rf in ('', 'true'):
            for n in names:
                if n in S['indices']:
                    drefresh(S['indices'][n])
            return True
        if rf == 'wait_for':
            for n in names:
                self._wait.append((n, now()))
        elif rf not in (None, 'false'):
            raise E(400, 'illegal_argument_exception', 'Unknown value for refresh: [%s].' % rf)
        return False

    def route_locked(self, parts, qs, raw, body, path, m, P, need, nd):
        r = self.route_doc(parts, qs, raw, body, path, m, P, need, nd)
        if r is not None:
            return r
        return HB.route_locked(self, parts, qs, raw, body, path, m, P, need, nd)

    def route_doc(self, parts, qs, raw, body, path, m, P, need, nd):
        if not parts:
            return None
        p0 = parts[0]
        S.setdefault('pipelines', {})
        if p0 == '_ingest':
            P('ingest')
            if len(parts) >= 2 and parts[1] == 'pipeline':
                if len(parts) == 3 and parts[2] == '_simulate' or len(parts) == 4 and parts[3] == '_simulate':
                    need('GET', 'POST')
                    return 200, simulate(body, parts[2] if len(parts) == 4 else None, qs)
                if len(parts) == 2:
                    need('GET')
                    return 200, S['pipelines']
                pid = parts[2]
                if m in ('GET', 'HEAD'):
                    names = [x for x in sorted(S['pipelines']) if any(fnmatch.fnmatchcase(x, p) for p in pid.split(','))]
                    if not names:
                        return 404, {}
                    return 200, {x: S['pipelines'][x] for x in names}
                if m == 'PUT':
                    vpipe(body)
                    S['pipelines'][pid] = body
                    S['hist'].append({'type': 'pipeline', 'id': pid, 't': now()})
                    return 200, {"acknowledged": True}
                if m == 'DELETE':
                    if pid not in S['pipelines']:
                        raise E(404, 'resource_not_found_exception', 'pipeline [%s] is missing' % pid)
                    del S['pipelines'][pid]
                    return 200, {"acknowledged": True}
                need('GET', 'PUT', 'DELETE')
            raise E(400, 'illegal_argument_exception', 'no handler found for uri [%s] and method [%s]' % (path, m))
        if p0 == '_bulk' or (len(parts) == 2 and parts[1] == '_bulk'):
            P('bulk')
            need('POST', 'PUT')
            res, names = dbulk(raw, None if p0 == '_bulk' else p0, qs)
            if self.after_write(names, qs):
                pass
            return 200, res
        if p0 == '_reindex':
            P('reindex')
            need('POST')
            srcs = body.get('source', {}).get('index') if isinstance(body, dict) else None
            srcs = ','.join(srcs) if isinstance(srcs, list) else srcs
            if srcs and all(S['indices'][n].get('dstore') for n in resolve(srcs)):
                res = dreindex(body, qs)
                dest = body['dest']['index']
                self.after_write([write_target(dest, auto=False)] if (dest in S['indices'] or alias_members(dest)) else [], qs)
                if qs.get('wait_for_completion', ['true'])[0] == 'false':
                    nid = S['nodes'][sorted(S['nodes'])[0]]['id']
                    S['seq'] += RND.randint(3, 40)
                    tid = '%s:%d' % (nid, S['seq'])
                    S['tasks'][tid] = {'action': 'indices:data/write/reindex', 'desc': 'reindex from [%s] to [%s]' % (srcs, body['dest']['index']), 'start': now(), 'dur': 1,
                                       'total': res['total'], 'made': res['created'], 'src': resolve(srcs), 'dest': body['dest']['index'], 'wfc': False, 'done': True, 'end': now()}
                    return 200, {"task": tid}
                return 200, res
            return None
        if p0 in ('_count', '_search', '_refresh'):
            names = sorted(S['indices'])
            if names and all(S['indices'][n].get('dstore') for n in names):
                return self.route_doc(['_all'] + parts, qs, raw, body, path, m, P, need, nd)
            return None
        if p0.startswith('_') and p0 != '_all':
            return None
        if len(parts) < 2:
            return None
        r0 = parts[1]
        rest = parts[2:]
        if r0 in ('_doc', '_create', '_source') and rest and m in ('GET', 'HEAD'):
            P('doc')
            name = dix(p0)
            ix = S['indices'][name]
            did = rest[0]
            cur = ix['live'].get(did)
            if cur is None:
                if r0 == '_source':
                    raise E(404, 'resource_not_found_exception', 'Document not found [%s]/[%s]' % (name, did))
                return 404, {"_index": name, "_id": did, "found": False}
            res = {"_index": name, "_id": did, "_version": cur['ver'], "_seq_no": cur['seq'], "_primary_term": 1, "found": True, "_source": copy.deepcopy(cur['src'])}
            if r0 == '_source':
                res = res['_source']
            S['hist'].append({'type': 'get', 'index': name, 'id': did, 't': now()})
            bump_after_get(ix, name, did)
            return 200, res
        if r0 in ('_doc', '_create'):
            P('doc')
            if m == 'DELETE' and r0 == '_doc' and rest:
                st, res = ddelete(p0, rest[0], qs)
                self.after_write([res['_index']], qs)
                return st, res
            need('PUT', 'POST', 'GET', 'HEAD', 'DELETE') if r0 == '_doc' else need('PUT', 'POST')
            if m == 'PUT' and not rest:
                raise E(405, 'method_not_allowed', 'Incorrect HTTP method for uri [%s] and method [PUT], allowed: [POST]' % path)
            if r0 == '_create' and not rest:
                raise E(400, 'illegal_argument_exception', 'no handler found for uri [%s] and method [%s]' % (path, m))
            op = 'create' if r0 == '_create' or qs.get('op_type', [''])[0] == 'create' else 'index'
            if raw.strip() == b'':
                raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: source is missing;2: content type is missing;')
            st, res = dwrite(p0, body, rest[0] if rest else None, op, qs)
            if self.after_write([res['_index']], qs):
                res['forced_refresh'] = True
            return st, res
        if r0 == '_update' and rest:
            P('update')
            need('POST')
            st, res = dupdate(p0, rest[0], body, qs)
            if self.after_write([res['_index']], qs):
                res['forced_refresh'] = True
            return st, res
        if r0 in ('_count', '_search', '_refresh'):
            names = resolve(p0)
            if not names or not all(S['indices'][n].get('dstore') for n in names):
                return None
            if r0 == '_refresh':
                P('refresh')
                need('GET', 'POST')
                for n in names:
                    drefresh(S['indices'][n])
                S['hist'].append({'type': 'refresh', 'indices': names, 't': now()})
                tot = sum(len(S['indices'][x]['copies']) for x in names)
                ok = sum(1 for x in names for c in S['indices'][x]['copies'] if c['state'] in ('STARTED', 'RELOCATING'))
                return 200, {"_shards": {"total": tot, "successful": ok, "failed": 0}}
            P('count' if r0 == '_count' else 'search')
            need('GET', 'POST')
            return 200, dsearch(names, body, qs, r0 == '_count')
        return None

    do_GET = do_POST = do_PUT = do_DELETE = do_HEAD = any


H = H2
'''

MARK = 'ThreadingHTTPServer.allow_reuse_address = True'
assert set1456.ESOPS.count(MARK) == 1
SERVER = set1456.ESOPS.replace(MARK, EXT + '\n\n' + MARK)
START = set1456.START.replace(repr(set1456.ESOPS), repr(SERVER))
assert START != set1456.START

# setup 도우미: 문서를 가진 인덱스를 만든다(단일 노드, replica 0 기본)
DBUILD = r'''
def add_dindex(S, name, node, docs, settings=None, mappings=None, aliases=None, refreshed=True, created=None):
    st = {'index.number_of_replicas': '0'}
    st.update(settings or {})
    rep = int(st['index.number_of_replicas'])
    ix = add_index(S, name, [[node] + [None] * rep], len(docs), avg=500, created=created, settings=st, mappings=mappings, aliases=aliases)
    ix['dstore'] = True
    ix['live'] = {}
    for i, (did, src) in enumerate(docs):
        ix['live'][did] = {'src': src, 'seq': i, 'ver': 1}
    ix['seqc'] = len(docs)
    ix['snap'] = {k: v['src'] for k, v in ix['live'].items()} if refreshed else {}
    ix['vis'] = len(ix['snap'])
    ix['last_ref'] = NOW
    return ix
def single(S, cluster_node='es-node-1'):
    add_node(S, cluster_node, '10.0.9.11', 200, 20)
TK = {'type': 'text', 'fields': {'keyword': {'type': 'keyword', 'ignore_above': 256}}}
'''


def es_setup(code):
    prog = set1456.BUILD + DBUILD + "shutil.rmtree('/srv/es', ignore_errors=True); os.makedirs('/srv/es')\n" + code + START
    z = base64.b64encode(gzip.compress(prog.encode(), 9, mtime=0)).decode()
    return (f"rm -rf /tmp/*.txt /tmp/*.json /tmp/*.sh /tmp/*.ndjson /tmp/*.py /var/tmp/.lab_* /var/tmp/.es_ops.json; echo {z} | base64 -d | gunzip > /var/tmp/.lab_setup.py "
            "&& python3 /var/tmp/.lab_setup.py; rc=$?; rm -f /var/tmp/.lab_setup.py; exit $rc")


INTRO = ('이 실습 환경의 `127.0.0.1:9200` 은 Elasticsearch 8 흉내 서버입니다(노드 하나). 문서 내용·`_version`·`_seq_no` 를 기억하고, refresh 전에는 검색에 안 보이는 것까지 '
         '진짜처럼 동작하며, 응답 꼴과 오류(type·reason·상태 코드)도 같습니다. 본문을 보낼 때는 `-H \'Content-Type: application/json\'` 을 붙입니다(빼면 406). '
         '질의는 match_all·term·terms·match·range·exists·ids·bool 과 sum·avg·min·max·value_count·terms 집계만 알고, 점수는 계산하지 않습니다. script 는 실행하지 않습니다. 정렬(`sort`)을 주지 않은 검색 결과의 순서는 진짜처럼 보장하지 않습니다.')


DOCS = [{"title": "Elasticsearch: Create index API", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/indices-create-index.html"},
        {"title": "Elasticsearch: dynamic mapping parameter (strict)", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/dynamic.html"},
        {"title": "Elasticsearch: Optimistic concurrency control", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/optimistic-concurrency-control.html"},
        {"title": "Elasticsearch: Update API (doc, upsert)", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/docs-update.html"},
        {"title": "Elasticsearch: Bulk API", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/docs-bulk.html"},
        {"title": "Elasticsearch: refresh parameter", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/docs-refresh.html"},
        {"title": "Elasticsearch: Dynamic field mapping", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/dynamic-field-mapping.html"}]

b = SetBuilder(1466, 'Elasticsearch 기초 손연습 3: 설정·매핑 함께 만들기, 조건부 쓰기와 409, _update 와 upsert, 깨진 _bulk 파일, refresh 전 안 보이는 문서, 동적 매핑 함정',
               '문서를 기억하는 Elasticsearch 흉내 서버에 직접 인덱스를 만들고 문서를 넣고 고칩니다. 설정과 매핑을 한 요청으로 만들어 오타 필드를 막기, '
               '`if_seq_no` 로 다른 작업자의 변경을 덮어쓰지 않기, `_update` 의 doc 과 upsert 나눠 쓰기, 줄 형식이 깨진 `_bulk` 파일 고치기, '
               '넣자마자 세는 테스트를 `refresh=wait_for` 로 고치기, 문자열로 들어와 text 로 잡힌 숫자·날짜 필드를 새 인덱스로 바로잡기를 합니다.',
               'linux', 'Elasticsearch', 152, 128, '✍️', DOCS, 1466)
b.use_case = '앱이나 배치에서 Elasticsearch 에 문서를 넣고 고칠 때, 데이터를 덮어써 잃거나 매핑이 잘못 굳는 일 없이 처음부터 바르게 넣을 수 있어요.'

# ---------- 1. 설정·매핑을 한 요청으로 + strict 로 오타 필드 거절
S1 = es_setup(r'''
S = new_state('member-dev')
single(S)
name = r.choice(['members', 'customers', 'subscribers']) + '-v1'
first = ['Kim', 'Lee', 'Park', 'Choi', 'Jung', 'Kang', 'Cho', 'Yoon', 'Jang', 'Lim', 'Han', 'Oh']
given = ['Minji', 'Jisoo', 'Hyunwoo', 'Seoyeon', 'Doyun', 'Hayoon', 'Junho', 'Yerin', 'Siwoo', 'Jiho']
n = r.randint(8, 12)
ids = ['M%04d' % x for x in r.sample(range(1000, 9999), n)]
bad = r.randrange(n)
want, lines = {}, []
for i, did in enumerate(ids):
    src = {'member_id': did, 'name': '%s %s' % (r.choice(first), r.choice(given)), 'grade': r.choice(['bronze', 'silver', 'gold']),
           'points': r.randint(0, 5000), 'joined_at': '2026-%02d-%02dT%02d:%02d:00Z' % (r.randint(1, 11), r.randint(1, 28), r.randint(0, 23), r.randint(0, 59))}
    want[did] = src
    out = dict(src)
    if i == bad:
        out = {('ponits' if k == 'points' else k): v for k, v in src.items()}
    lines.append(json.dumps({'index': {'_index': name, '_id': did}}))
    lines.append(json.dumps(out, ensure_ascii=False))
open('/srv/es/members.ndjson', 'w').write('\n'.join(lines) + '\n')
open('/srv/es/SPEC.txt', 'w').write('인덱스 이름: %s\n샤드: primary 1개, replica 0개\n필드(이 다섯 개 말고 다른 필드가 든 문서는 받지 않는다)\n'
                                    '  member_id  keyword\n  name       text\n  grade      keyword\n  points     integer\n  joined_at  date\n' % name)
lab('mem', {'name': name, 'want': want})
''')

C1a = es_check(r'''
w = lab('mem')
s = state()
ix = s['indices'].get(w['name'])
if not ix:
    sys.exit(1)
st = ix['settings']
if st.get('index.number_of_shards') != '1' or st.get('index.number_of_replicas') != '0':
    sys.exit(1)
mp = ix['mappings']
if str(mp.get('dynamic')).lower() != 'strict':
    sys.exit(1)
if {k: v.get('type') for k, v in mp['properties'].items()} != {'member_id': 'keyword', 'name': 'text', 'grade': 'keyword', 'points': 'integer', 'joined_at': 'date'}:
    sys.exit(1)
for h in s['hist']:
    if h['t'] >= ix['created'] and h['type'] in ('mapping', 'isettings') and (w['name'] in h.get('indices', []) or h.get('index') == w['name']):
        sys.exit(1)      # 만든 뒤에 매핑·설정을 따로 고쳤다
''')
C1b = es_check(r'''
w = lab('mem')
ix = state()['indices'].get(w['name'])
if not ix or {k: v['src'] for k, v in ix['live'].items()} != w['want']:
    sys.exit(1)
''')

b.nt('설정과 매핑을 한 요청에 담아 인덱스를 만들고 오타 필드 막기',
     INTRO + '\n\n'
     '회원 데이터를 새 인덱스에 넣습니다. 인덱스 이름·샤드 수·필드는 `/srv/es/SPEC.txt` 에 있고, 넣을 데이터는 `_bulk` 형식의 `/srv/es/members.ndjson` 입니다(동작 줄에 인덱스 이름이 들어 있습니다).\n\n'
     '1. 인덱스를 **요청 하나로** 만듭니다. 본문에 `settings`(샤드·replica 수)와 `mappings`(필드 타입)를 함께 넣고, 명세에 없는 필드가 든 문서는 '
     '**거절되게** 합니다. 만든 뒤에 `_mapping`·`_settings` 로 따로 고치지 않습니다(틀렸으면 지우고 다시 만드세요).\n'
     '2. 데이터 파일을 `_bulk` 로 넣고 응답의 `errors` 와 실패 항목을 봅니다. 거절된 문서는 원인을 찾아 **파일을 고쳐** 다시 넣습니다.\n\n'
     '끝 상태: 명세대로의 인덱스에 파일의 회원이 모두, 명세의 필드 이름으로 들어 있어야 합니다.',
     '`PUT 인덱스` 본문은 `{"settings": {...}, "mappings": {"dynamic": ..., "properties": {...}}}` 꼴입니다. `dynamic` 값 중 새 필드를 조용히 무시하는 것과 문서를 거절하는 것이 따로 있습니다. '
     '`_bulk` 파일은 `curl --data-binary @파일` 로 보냅니다(`-d` 는 줄바꿈을 지웁니다).',
     "cat /srv/es/SPEC.txt\n"
     "I=$(sed -n 's/^인덱스 이름: //p' /srv/es/SPEC.txt)\n"
     "curl -s -X PUT -H 'Content-Type: application/json' \"127.0.0.1:9200/$I\" -d '{\"settings\": {\"number_of_shards\": 1, \"number_of_replicas\": 0}, "
     "\"mappings\": {\"dynamic\": \"strict\", \"properties\": {\"member_id\": {\"type\": \"keyword\"}, \"name\": {\"type\": \"text\"}, \"grade\": {\"type\": \"keyword\"}, "
     "\"points\": {\"type\": \"integer\"}, \"joined_at\": {\"type\": \"date\"}}}}'; echo\n"
     "curl -s -H 'Content-Type: application/x-ndjson' -X POST 127.0.0.1:9200/_bulk --data-binary @/srv/es/members.ndjson | grep -o '\"errors\":[a-z]*\\|\"reason\":\"[^\"]*\"'\n"
     "sed -i 's/\"ponits\"/\"points\"/' /srv/es/members.ndjson\n"
     "curl -s -H 'Content-Type: application/x-ndjson' -X POST 127.0.0.1:9200/_bulk --data-binary @/srv/es/members.ndjson | grep -o '\"errors\":[a-z]*'\n"
     "curl -s \"127.0.0.1:9200/$I/_count\"; echo\n\n"
     "# dynamic:false 는 모르는 필드를 _source 에만 두고 색인하지 않아 오타가 조용히 묻힌다. strict 는 400(strict_dynamic_mapping_exception)으로 바로 드러낸다\n"
     "# 문서를 먼저 넣으면 인덱스가 자동으로 만들어져 동적 매핑으로 굳는다. 인덱스를 먼저 만드는 것이 순서다",
     S1,
     [chk('명세대로의 설정·매핑(새 필드 거절)을 만들 때 한 번에 넣었다', C1a),
      chk('회원이 모두 명세의 필드 이름으로 들어 있다', C1b)])

# ---------- 2. if_seq_no / if_primary_term 로 잃어버린 갱신 막기
S2 = es_setup(r'''
S = new_state('shop-dev')
single(S)
items = ['wireless mouse', 'usb-c hub', 'laptop stand', 'mechanical keyboard', 'webcam 1080p', 'monitor arm']
r.shuffle(items)
docs = []
for k in range(5):
    sku = 'SKU-%05d' % r.randint(10000, 99999)
    docs.append((sku, {'sku': sku, 'name': items[k], 'warehouse': r.choice(['icn-1', 'icn-2', 'pus-1']), 'stock': r.randint(20, 80)}))
sku, src = r.choice(docs)
n = r.choice([10, 12, 15, 20, 24, 30])
k = r.randint(2, 6)
ix = add_dindex(S, 'inventory', 'es-node-1', docs, mappings={'properties': {'sku': {'type': 'keyword'}, 'name': TK, 'warehouse': {'type': 'keyword'}, 'stock': {'type': 'integer'}}})
ix['bump'] = {'id': sku, 'field': 'stock', 'delta': -k, 'left': 1}
open('/srv/es/RECEIPT', 'w').write('%s %d\n' % (sku, n))
lab('inv', {'sku': sku, 'n': n, 'orig': src})
''')

C2a = es_check(r'''
w = lab('inv')
s = state()
cur = s['indices']['inventory']['live'].get(w['sku'])
bumps = [h['delta'] for h in s['hist'] if h['type'] == 'bump' and h['id'] == w['sku']]
if not cur or not bumps:
    sys.exit(1)
if cur['src'] != dict(w['orig'], stock=w['orig']['stock'] + sum(bumps) + w['n']):
    sys.exit(1)
''')
C2b = es_check(r'''
w = lab('inv')
s = state()
ws = [h for h in s['hist'] if h['type'] in ('dwrite', 'dupdate') and h.get('id') == w['sku'] and h.get('result') != 'noop']
if len(ws) != 1 or not ws[0].get('cond'):
    sys.exit(1)
''')

b.nt('if_seq_no 로 다른 작업자의 변경을 덮어쓰지 않기',
     INTRO + '\n\n'
     '창고 입고 처리를 맡았습니다. `/srv/es/RECEIPT` 에 `SKU 수량` 이 있습니다. `inventory` 인덱스의 그 SKU 문서를 읽어 `stock` 에 입고 수량을 더해 저장하세요. '
     '문서의 다른 필드는 그대로 둡니다.\n\n'
     '같은 문서를 주문 처리기도 수시로 고칩니다(재고를 줄입니다). "읽고 → 계산하고 → 쓰는" 사이에 주문 처리기가 고치면, 그냥 쓰는 순간 그 변경이 사라집니다. '
     '그래서 **읽을 때 본 버전 그대로일 때만 저장되는 조건부 쓰기**로 저장하고, 거절되면 **다시 읽어 다시 계산**합니다. '
     '문서는 `GET inventory/_doc/SKU` 로 읽습니다. 조건 없이 쓰는 요청은 보내지 않습니다.',
     '`GET` 응답의 `_seq_no` 와 `_primary_term` 을 쓰기 요청의 `?if_seq_no=..&if_primary_term=..` 에 넣습니다. 그 사이 문서가 바뀌었으면 409 `version_conflict_engine_exception` 이 옵니다. '
     '`curl -w \'%{http_code}\'` 로 상태 코드를 볼 수 있습니다.',
     "set -- $(cat /srv/es/RECEIPT); SKU=$1; N=$2\n"
     "for i in 1 2 3 4 5; do\n"
     "  curl -s \"127.0.0.1:9200/inventory/_doc/$SKU\" > /tmp/cur.json\n"
     "  SEQ=$(python3 -c 'import json; print(json.load(open(\"/tmp/cur.json\"))[\"_seq_no\"])')\n"
     "  PT=$(python3 -c 'import json; print(json.load(open(\"/tmp/cur.json\"))[\"_primary_term\"])')\n"
     "  python3 -c 'import json,sys; d=json.load(open(\"/tmp/cur.json\"))[\"_source\"]; d[\"stock\"]+=int(sys.argv[1]); print(json.dumps(d))' \"$N\" > /tmp/new.json\n"
     "  C=$(curl -s -o /tmp/res.json -w '%{http_code}' -X PUT -H 'Content-Type: application/json' \"127.0.0.1:9200/inventory/_doc/$SKU?if_seq_no=$SEQ&if_primary_term=$PT\" -d @/tmp/new.json)\n"
     "  echo \"try $i: $C\"; [ \"$C\" = 200 ] && break\n"
     "done\n"
     "curl -s \"127.0.0.1:9200/inventory/_doc/$SKU\"; echo\n\n"
     "# 첫 시도는 읽은 직후 주문 처리기가 재고를 줄여 409 를 받는다. 다시 읽은 값에 더해야 둘 다 반영된다\n"
     "# _version 으로 조건을 거는 방식(?version=)은 내부 버전에는 더 이상 쓰지 않는다. seq_no 와 primary_term 의 쌍이 기준이다",
     S2,
     [chk('최종 재고가 두 쪽의 변경을 모두 반영했다', C2a),
      chk('문서를 조건부 쓰기 한 번으로 저장했다', C2b)])

# ---------- 3. _update 의 doc 과 upsert
S3 = es_setup(r'''
S = new_state('app-dev')
single(S)
names = ['minji', 'jisoo', 'hyunwoo', 'seoyeon', 'doyun', 'hayoon', 'junho', 'yerin', 'siwoo', 'jiho', 'eunwoo', 'sua', 'taeyang', 'nari']
r.shuffle(names)
have = names[:8]
newc = names[8:11]
docs = []
orig = {}
for u in have:
    src = {'user_id': u, 'display_name': u.capitalize(), 'plan': r.choice(['pro', 'team', 'free']), 'marketing_opt_in': r.choice([True, False]),
           'last_login': '2026-11-%02dT%02d:%02d:00Z' % (r.randint(1, 30), r.randint(0, 23), r.randint(0, 59))}
    docs.append((u, src))
    orig[u] = src
add_dindex(S, 'profiles', 'es-node-1', docs, mappings={'properties': {'user_id': {'type': 'keyword'}, 'display_name': TK, 'plan': {'type': 'keyword'},
                                                                         'marketing_opt_in': {'type': 'boolean'}, 'last_login': {'type': 'date'}}})
seen = r.sample(have, 4) + newc + [newc[0]]
r.shuffle(seen)
while seen[-1] != newc[0] and seen.index(newc[0]) == len(seen) - 1:
    r.shuffle(seen)
lines, want = [], {u: dict(s) for u, s in orig.items()}
t = 0
for u in seen:
    t += r.randint(3, 50)
    ts = '2026-12-16T%02d:%02d:00Z' % (9 + t // 60, t % 60)
    lines.append('%s,%s' % (u, ts))
    if u in want:
        want[u]['last_login'] = ts
    else:
        want[u] = {'user_id': u, 'plan': 'free', 'marketing_opt_in': False, 'last_login': ts}
open('/srv/es/logins.csv', 'w').write('\n'.join(lines) + '\n')
lab('up', {'want': want, 'have': have})
''')

C3a = es_check(r'''
w = lab('up')
live = state()['indices']['profiles']['live']
for u in w['have']:
    if u not in live or live[u]['src'] != w['want'][u]:
        sys.exit(1)
''')
C3b = es_check(r'''
w = lab('up')
live = state()['indices']['profiles']['live']
if set(live) != set(w['want']):
    sys.exit(1)
for u in set(w['want']) - set(w['have']):
    if live[u]['src'] != w['want'][u]:
        sys.exit(1)
''')

b.nt('_update 의 doc 과 upsert 로 있는 문서는 일부만, 없는 문서는 기본값으로',
     INTRO + '\n\n'
     '로그인 기록 `/srv/es/logins.csv`(`user_id,시각`, 시간 순)를 `profiles` 인덱스에 반영합니다. 줄마다:\n\n'
     '- 그 사용자의 프로필 문서(`_id` = user_id)가 **있으면** `last_login` 만 그 시각으로 바꿉니다. 이름·요금제·수신 동의 같은 다른 필드는 그대로 둡니다.\n'
     '- **없으면** 새 프로필을 만듭니다. 새 프로필은 정확히 `{"user_id": 아이디, "plan": "free", "marketing_opt_in": false, "last_login": 시각}` 입니다.\n\n'
     '문서 전체를 다시 쓰는 `PUT _doc` 이나, 문서를 미리 읽어 보고 갈라 보내는 방식 대신 **`_update` 요청 하나**가 두 경우를 함께 처리하게 하세요.',
     '`POST 인덱스/_update/ID` 본문의 `doc` 은 있는 문서에 합칠 일부 필드이고, `upsert` 는 문서가 없을 때 그대로 넣을 전체 문서입니다. '
     '`doc_as_upsert: true` 는 없을 때 `doc` 을 그대로 넣으니 기본값이 빠집니다. CSV 는 `while IFS=, read U T; do ...; done < 파일` 로 읽을 수 있습니다.',
     "while IFS=, read U T; do\n"
     "  curl -s -X POST -H 'Content-Type: application/json' \"127.0.0.1:9200/profiles/_update/$U\" "
     "-d \"{\\\"doc\\\": {\\\"last_login\\\": \\\"$T\\\"}, \\\"upsert\\\": {\\\"user_id\\\": \\\"$U\\\", \\\"plan\\\": \\\"free\\\", \\\"marketing_opt_in\\\": false, \\\"last_login\\\": \\\"$T\\\"}}\" | grep -o '\"result\":\"[a-z]*\"'\n"
     "done < /srv/es/logins.csv\n"
     "curl -s -X POST 127.0.0.1:9200/profiles/_refresh >/dev/null; curl -s '127.0.0.1:9200/profiles/_search?size=20&filter_path=hits.hits._source&pretty'\n\n"
     "# PUT _doc 은 문서를 통째로 바꾼다. last_login 만 보내면 plan·display_name 이 사라진다\n"
     "# 같은 사용자가 두 번 나오면 첫 줄은 upsert 로 만들어지고(created) 둘째 줄은 doc 이 합쳐진다(updated). 값이 같으면 noop 이다",
     S3,
     [chk('있던 프로필은 last_login 만 바뀌었다', C3a),
      chk('없던 사용자는 기본값 프로필로 만들어졌다', C3b)])

# ---------- 4. 줄 형식이 깨진 _bulk 파일 고치기
S4 = es_setup(r'''
S = new_state('cms-dev')
single(S)
words = ['release', 'notes', 'guide', 'faq', 'update', 'policy', 'event', 'notice', 'review', 'tips', 'summary', 'howto']
docs = []
for i in range(6):
    did = 'a%d' % (100 + i)
    docs.append((did, {'title': '%s %s %d' % (r.choice(words), r.choice(words), i), 'views': r.randint(0, 900), 'status': 'published'}))
add_dindex(S, 'articles', 'es-node-1', docs, mappings={'properties': {'title': TK, 'views': {'type': 'integer'}, 'status': {'type': 'keyword'}}})
want = {d: dict(s) for d, s in docs}
ids = [d for d, _ in docs]
up, de = r.sample(ids, 2)
news = [('a%d' % (200 + i), {'title': '%s %s new' % (r.choice(words), r.choice(words)), 'views': 0, 'status': 'draft'}) for i in range(3)]
pretty = r.randrange(3)
out = []
for k, (did, src) in enumerate(news):
    out.append(json.dumps({'index': {'_index': 'articles', '_id': did}}))
    out.append(json.dumps(src, indent=2) if k == pretty else json.dumps(src))
    want[did] = src
out.append(json.dumps({'update': {'_index': 'articles', '_id': up}}))
out.append(json.dumps({'doc': {'status': 'archived'}}))
want[up]['status'] = 'archived'
out.append(json.dumps({'delete': {'_index': 'articles', '_id': de}}))
out.append(json.dumps({'title': want[de]['title']}))
del want[de]
nops = 5
# 마지막 줄에 줄바꿈이 없다
open('/srv/es/fix.ndjson', 'w').write('\n'.join(out))
lab('bulkfix', {'want': want, 'nops': nops})
''')

C4a = es_check(r'''
w = lab('bulkfix')
live = state()['indices']['articles']['live']
if {k: v['src'] for k, v in live.items()} != w['want']:
    sys.exit(1)
''')
C4b = es_check(r'''
w = lab('bulkfix')
s = state()
if not [h for h in s['hist'] if h['type'] == 'dbulk' and h['n'] == w['nops'] and h['ok'] == w['nops']]:
    sys.exit(1)
if [h for h in s['hist'] if h['type'] in ('dwrite', 'dupdate', 'ddelete') and not h.get('bulk')]:
    sys.exit(1)          # _bulk 밖에서 따로 넣거나 지웠다
''')

b.nt('줄 형식이 깨진 _bulk 파일 고치기',
     INTRO + '\n\n'
     '동료가 만든 `/srv/es/fix.ndjson` 을 `articles` 인덱스에 `_bulk` 로 보내면 400 이 납니다. 이 파일에는 새 글 넣기 3개, 글 하나 보관 처리(update), 글 하나 삭제가 들어 있습니다.\n\n'
     '파일을 `_bulk` 형식에 맞게 고쳐(새 파일로 만들어도 됩니다) **`_bulk` 요청 한 번**으로 다섯 동작이 모두 성공(`"errors":false`)하게 보내세요. '
     '내용(문서 값·대상 ID)은 바꾸지 않고 형식만 고칩니다. 문서 API 로 하나씩 따로 보내지 않습니다.\n\n'
     '오류 응답의 `reason` 에 몇 번째 줄에서 무엇이 잘못됐는지 나옵니다. 하나를 고치면 다음 오류가 보일 수 있습니다.',
     '`_bulk` 본문 규칙: 한 줄에 JSON 하나(문서를 여러 줄로 펼치면 안 됨), `index`·`create`·`update` 는 동작 줄 + 본문 줄, `delete` 는 동작 줄만, 마지막 줄도 줄바꿈으로 끝남. 파일이 열 줄 남짓이라 편집기에서 바로 고치면 됩니다.',
     "curl -s -H 'Content-Type: application/x-ndjson' -X POST 127.0.0.1:9200/_bulk --data-binary @/srv/es/fix.ndjson; echo\n"
     "python3 -c '\n"
     "import json\n"
     "t = open(\"/srv/es/fix.ndjson\").read(); dec = json.JSONDecoder(); i = 0; objs = []\n"
     "while True:\n"
     "    while i < len(t) and t[i].isspace(): i += 1\n"
     "    if i >= len(t): break\n"
     "    o, i = dec.raw_decode(t, i); objs.append(o)\n"
     "ops = {\"index\", \"create\", \"update\", \"delete\"}; out = []; k = 0\n"
     "while k < len(objs):\n"
     "    a = objs[k]; out.append(a); k += 1\n"
     "    if \"delete\" in a:\n"
     "        if k < len(objs) and not (set(objs[k]) & ops): k += 1\n"
     "        continue\n"
     "    out.append(objs[k]); k += 1\n"
     "open(\"/tmp/fixed.ndjson\", \"w\").write(\"\".join(json.dumps(o, ensure_ascii=False) + \"\\n\" for o in out))\n"
     "'\n"
     "cat /tmp/fixed.ndjson\n"
     "curl -s -H 'Content-Type: application/x-ndjson' -X POST 127.0.0.1:9200/_bulk --data-binary @/tmp/fixed.ndjson | grep -o '\"errors\":[a-z]*'\n\n"
     "# delete 뒤에 본문 줄을 두면 그 줄을 다음 동작 줄로 읽어 'expected field [create], [delete], [index] or [update]' 오류가 난다\n"
     "# 문법 오류는 요청 전체를 400 으로 막지만, 문서 하나의 실패(매핑 오류 등)는 200 에 errors:true 로 그 항목만 실패한다",
     S4,
     [chk('다섯 동작이 모두 반영됐다', C4a),
      chk('_bulk 요청 한 번으로 모두 성공했다', C4b)])

# ---------- 5. refresh=wait_for 로 넣자마자 세는 테스트 고치기
S5 = es_setup(r'''
S = new_state('ci-dev')
single(S)
add_dindex(S, 'signup-test', 'es-node-1', [('seed', {'user': 'seed', 'email': 'seed@example.com'})], settings={'index.refresh_interval': '3s'},
           mappings={'properties': {'user': {'type': 'keyword'}, 'email': {'type': 'keyword'}}})
open('/srv/es/test_signup.sh', 'w').write("""#!/bin/sh
# 가입 테스트: 회원 하나를 넣고 바로 그 아이디로 세어 1 이어야 한다
ID=u$(date +%s%N)
curl -s -H 'Content-Type: application/json' -X PUT "127.0.0.1:9200/signup-test/_doc/$ID" -d "{\\"user\\": \\"$ID\\", \\"email\\": \\"$ID@example.com\\"}" >/dev/null
N=$(curl -s -H 'Content-Type: application/json' "127.0.0.1:9200/signup-test/_count" -d "{\\"query\\": {\\"term\\": {\\"user\\": \\"$ID\\"}}}" | grep -o '"count":[0-9]*' | cut -d: -f2)
if [ "$N" = 1 ]; then echo PASS; else echo "FAIL count=$N"; exit 1; fi
""")
os.chmod('/srv/es/test_signup.sh', 0o755)
lab('rf', {})
''')

C5a = es_check(r'''
import subprocess
s0 = state()
t0 = int(time.time() * 1000)
rc = subprocess.run(['sh', '/srv/es/test_signup.sh'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=12).returncode
s = state()
ix = s['indices'].get('signup-test')
if rc != 0 or not ix or ix['settings'].get('index.refresh_interval') != '3s':
    sys.exit(1)
new = [h for h in s['hist'] if h['t'] >= t0]
ws = [h for h in new if h['type'] == 'dwrite' and h['index'] == 'signup-test']
cs = [h for h in new if h['type'] == 'count' and h['n'] == 1]
if len(ws) != 1 or ws[0]['refresh'] != 'wait_for' or not cs or cs[-1]['t'] < ws[0]['t']:
    sys.exit(1)
if [h for h in new if h['type'] == 'refresh']:
    sys.exit(1)
''')
C5b = es_check(r'''
s = state()
ix = s['indices'].get('signup-test')
if not ix or ix['settings'].get('index.refresh_interval') != '3s' or [h for h in s['hist'] if h['type'] == 'isettings']:
    sys.exit(1)
if len([h for h in s['hist'] if h['type'] == 'dwrite' and h['index'] == 'signup-test' and h.get('refresh') == 'wait_for']) < 1:
    sys.exit(1)
''')

b.nt('넣자마자 세는 테스트를 refresh=wait_for 로 고치기',
     INTRO + '\n\n'
     '`/srv/es/test_signup.sh` 는 회원 하나를 넣고 바로 `_count` 로 세어 1 인지 보는 통합 테스트입니다. 그런데 거의 항상 `FAIL count=0` 으로 끝납니다. '
     '`sh /srv/es/test_signup.sh` 로 직접 돌려 보세요.\n\n'
     '테스트 스크립트를 고쳐 **넣은 문서가 검색에 보이게 된 뒤에** 넣기 요청이 끝나도록 하세요. 이렇게 고쳐야 합니다.\n\n'
     '- 인덱스 설정(`refresh_interval` 등)은 바꾸지 않습니다. 운영과 같은 설정으로 테스트해야 합니다.\n'
     '- `_refresh` API 를 부르거나 넣을 때 강제로 refresh 를 일으키지 않습니다. 테스트가 동시에 많이 돌면 작은 세그먼트가 쏟아집니다.\n'
     '- `sleep` 으로 기다리지 않습니다(느리고, 언젠가 또 깨집니다).\n\n'
     '채점은 고친 스크립트를 직접 돌려 봅니다.',
     '문서를 넣는 요청의 `refresh` 파라미터에는 `true`, `false`, 그리고 "다음 refresh 를 기다렸다 응답" 하는 값이 있습니다. `GET signup-test/_settings` 로 refresh 주기를 보세요.',
     "sh /srv/es/test_signup.sh\n"
     "curl -s '127.0.0.1:9200/signup-test/_settings?filter_path=**.refresh_interval'; echo\n"
     "sed -i 's|/_doc/\\$ID\"|/_doc/$ID?refresh=wait_for\"|' /srv/es/test_signup.sh\n"
     "grep -n refresh /srv/es/test_signup.sh\n"
     "sh /srv/es/test_signup.sh\n\n"
     "# 문서는 넣자마자 GET _doc/ID(실시간)로는 보이지만, 검색(_search·_count)에는 다음 refresh 뒤에야 보인다\n"
     "# refresh=true 는 그 자리에서 refresh 를 일으켜 작은 세그먼트를 만들고, wait_for 는 다음 주기 refresh 까지 응답만 늦춘다",
     S5,
     [chk('고친 테스트가 통과하고 넣기 요청이 refresh 를 기다린다', C5a),
      chk('인덱스 설정은 그대로 두었다', C5b)])

# ---------- 6. 문자열로 들어와 text 로 굳은 숫자·날짜 필드 바로잡기
S6 = es_setup(r'''
S = new_state('sales-dev')
single(S)
docs = []
big = 0
for i in range(r.randint(28, 40)):
    amt = r.choice([r.randint(9, 99) * 100, r.randint(100, 999) * 100, r.randint(1000, 3000) * 100])
    big += amt >= 10000
    docs.append(('O-%d' % (1001 + i), {'order_id': 'O-%d' % (1001 + i), 'customer': 'c%03d' % r.randint(1, 60), 'amount': str(amt), 'qty': str(r.randint(1, 9)),
                                        'status': r.choice(['paid', 'paid', 'paid', 'refunded']),
                                        'ordered_at': '2026-12-%02d %02d:%02d:%02d' % (r.randint(1, 15), r.randint(0, 23), r.randint(0, 59), r.randint(0, 59))}))
props = {k: TK for k in ('order_id', 'customer', 'amount', 'qty', 'status', 'ordered_at')}
add_dindex(S, 'orders-v1', 'es-node-1', docs, mappings={'properties': props}, created=NOW - 20 * DAY)
lab('dyn', {'n': len(docs), 'big': big, 'uuid': S['indices']['orders-v1']['uuid']})
''')

C6a = es_check(r'''
s = state()
ix = s['indices'].get('orders-v2')
if not ix:
    sys.exit(1)
p = ix['mappings']['properties']
t = lambda f: p.get(f, {}).get('type')
if t('amount') not in ('long', 'integer') or t('qty') not in ('integer', 'long', 'short', 'byte') or t('ordered_at') != 'date':
    sys.exit(1)
if any(t(f) != 'keyword' for f in ('order_id', 'customer', 'status')):
    sys.exit(1)
''')
C6b = es_check(r'''
w = lab('dyn')
s = state()
o, n = s['indices'].get('orders-v1'), s['indices'].get('orders-v2')
if not o or o['uuid'] != w['uuid'] or len(o['live']) != w['n'] or not n or len(n['live']) != w['n']:
    sys.exit(1)
for k in range(30):
    st, r = api('POST', '/orders-v2/_count', {'query': {'range': {'amount': {'gte': 10000}}}})
    if st == 200 and r['count'] == w['big']:
        break
    time.sleep(0.2)
else:
    sys.exit(1)
st, r = api('POST', '/orders-v2/_search', {'size': 0, 'query': {'range': {'ordered_at': {'gte': '2026-12-01 00:00:00', 'lt': '2026-12-16 00:00:00', 'format': 'yyyy-MM-dd HH:mm:ss'}}}, 'aggs': {'s': {'sum': {'field': 'amount'}}}})
if st != 200 or r['hits']['total']['value'] != w['n']:
    sys.exit(1)
''')

b.nt('문자열로 들어와 text 로 굳은 숫자·날짜 필드를 새 인덱스로 바로잡기',
     INTRO + '\n\n'
     '매출팀이 `orders-v1` 에서 `amount` 가 10000 이상인 주문을 세면 숫자가 이상하고(9000·2500 같은 작은 금액이 섞여 들어와 건수가 실제 10000 이상 주문 수와 다릅니다), 금액 합계(`sum` 집계)는 400 오류가 납니다. '
     '주문 시각으로 범위를 걸어도 엉뚱합니다. 앱이 처음에 숫자와 날짜를 **따옴표 친 문자열**로 보내 인덱스가 자동 생성될 때 동적 매핑으로 굳은 것입니다.\n\n'
     '1. `_mapping` 과 문서 몇 개를 보고 어떤 필드가 잘못 잡혔는지 찾습니다.\n'
     '2. 바른 매핑의 새 인덱스 `orders-v2` 를 **먼저** 만듭니다. 금액·수량은 정수, 주문 시각은 날짜(지금 값 모양 그대로 받아들이게), 나머지 문자열 필드(`order_id`·`customer`·`status`)는 정확히 일치·집계용으로 합니다.\n'
     '3. `orders-v1` 의 문서를 `orders-v2` 로 모두 옮깁니다. `orders-v1` 은 지우지 않습니다.\n\n'
     '끝 상태: `orders-v2` 에서 금액 범위 질의·합계, 주문 시각 범위 질의가 바르게 됩니다.',
     '이미 만든 필드의 타입은 바꿀 수 없습니다. date 필드는 `format` 으로 받아들일 모양을 정합니다(자바 날짜 패턴: `yyyy`, `MM`, `dd`, `HH`, `mm`, `ss`). '
     '`"15000"` 같은 숫자 문자열은 숫자 필드에 넣으면 숫자로 바뀝니다. 옮기기는 `POST _reindex` 입니다.',
     "curl -s '127.0.0.1:9200/orders-v1/_mapping?pretty' | head -30\n"
     "curl -s '127.0.0.1:9200/orders-v1/_search?size=2&pretty' | grep -A8 _source | head -20\n"
     "curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/orders-v2 -d '{\"mappings\": {\"properties\": {\"order_id\": {\"type\": \"keyword\"}, \"customer\": {\"type\": \"keyword\"}, "
     "\"status\": {\"type\": \"keyword\"}, \"amount\": {\"type\": \"long\"}, \"qty\": {\"type\": \"integer\"}, \"ordered_at\": {\"type\": \"date\", \"format\": \"yyyy-MM-dd HH:mm:ss\"}}}}'; echo\n"
     "curl -s -X POST -H 'Content-Type: application/json' '127.0.0.1:9200/_reindex?refresh=true' -d '{\"source\": {\"index\": \"orders-v1\"}, \"dest\": {\"index\": \"orders-v2\"}}' | grep -o '\"total\":[0-9]*,\\|\"created\":[0-9]*\\|\"failures\":\\[[^]]*\\]'\n"
     "curl -s -H 'Content-Type: application/json' 127.0.0.1:9200/orders-v2/_count -d '{\"query\": {\"range\": {\"amount\": {\"gte\": 10000}}}}'; echo\n\n"
     "# text 필드의 range 는 숫자가 아니라 글자 순서로 비교해 \"9000\" > \"10000\" 이 된다. 'yyyy-MM-dd HH:mm:ss' 는 기본 날짜 감지에 걸리지 않아 text 가 됐다\n"
     "# orders-v2 를 먼저 만들지 않고 reindex 하면 대상이 같은 동적 매핑으로 자동 생성되어 그대로 문자열이 된다",
     S6,
     [chk('orders-v2 의 매핑이 숫자·날짜·keyword 로 바르게 만들어졌다', C6a),
      chk('문서가 모두 옮겨져 범위 질의와 합계가 바르게 된다', C6b)])

b.choice('PUT _doc 으로 필드 하나만 보낸 결과',
         '`products/_doc/p-7` 문서는 `{"name": "desk lamp", "price": 32000, "stock": 14, "tags": ["light", "home"]}` 입니다. '
         '가격만 바꾸려고 `PUT products/_doc/p-7` 에 본문 `{"price": 29000}` 을 보냈고 `"result":"updated"` 를 받았습니다. 이제 `GET products/_doc/p-7` 의 `_source` 는 무엇일까요?',
         '`_doc` 으로 같은 ID 에 쓰는 것은 "고치기" 가 아니라 "새 문서로 갈아 끼우기" 입니다.',
         ['`{"price": 29000}` 만 남고 다른 필드는 없어진다',
          '네 필드가 모두 남고 price 만 29000 으로 바뀐다',
          '이미 있는 문서라 409 가 나야 하는데 흉내라서 updated 가 나왔다',
          'price 는 바뀌지만 배열인 tags 만 비워지고 나머지는 남는다'], 0,
         '`PUT 인덱스/_doc/ID` 는 그 ID 의 문서를 보낸 본문으로 **통째로 바꿉니다**(`_version` 이 오르고 result 는 updated). 일부만 바꾸려면 `POST 인덱스/_update/ID` 에 `{"doc": {"price": 29000}}` 을 보내야 합니다. '
         '이미 있을 때 409 를 받는 것은 `_create` 나 `op_type=create` 를 쓸 때이고, 배열 필드를 따로 다루는 규칙은 없습니다.')

b.fill('이미 있으면 덮어쓰지 않고 409 받기',
       '주문 수집기가 같은 주문을 두 번 보내는 일이 있습니다. 주문 ID 로 넣되, **이미 있는 주문이면 덮어쓰지 않고 409 로 거절**되게 하려면 주소를 어떻게 쓸까요?',
       '문서 API 중 "새로 만들기만" 하는 끝점이 있습니다.',
       'PUT orders/{0}/A-20261217-0042',
       ['_create', '_doc', '_update', '_source'], [0],
       '`PUT 인덱스/_create/ID`(또는 `PUT 인덱스/_doc/ID?op_type=create`)는 그 ID 가 없을 때만 만들고, 있으면 409 `version_conflict_engine_exception`(document already exists)을 돌려줍니다. '
       '`_doc` 은 있으면 덮어쓰고, `_update` 는 있는 문서를 고치는 요청이며 없으면 404 입니다. `_source` 는 문서 본문만 읽는 GET 끝점입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /srv/es/SPEC.txt

# settings 와 mappings 를 한 본문에 넣는다. dynamic 을 strict 로 두면 명세에 없는 필드가 든 문서를 거절한다
curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/members-v1 -d '{
  "settings": {"number_of_shards": 1, "number_of_replicas": 0},
  "mappings": {"dynamic": "strict", "properties": {
    "member_id": {"type": "keyword"},
    "name": {"type": "text"},
    "grade": {"type": "keyword"},
    "points": {"type": "integer"},
    "joined_at": {"type": "date"}}}}'; echo

# 넣어 보고 거절된 이유를 읽는다
curl -s -H 'Content-Type: application/x-ndjson' -X POST 127.0.0.1:9200/_bulk --data-binary @/srv/es/members.ndjson | grep -o '"errors":[a-z]*\\|"reason":"[^"]*"'

# 필드 이름 points 를 잘못 적은 줄이 있다
```edit /srv/es/members.ndjson
-{"member_id": "M6545", "name": "Cho Seoyeon", "grade": "gold", "ponits": 335, "joined_at": "2026-09-20T19:54:00Z"}
+{"member_id": "M6545", "name": "Cho Seoyeon", "grade": "gold", "points": 335, "joined_at": "2026-09-20T19:54:00Z"}
```

curl -s -H 'Content-Type: application/x-ndjson' -X POST 127.0.0.1:9200/_bulk --data-binary @/srv/es/members.ndjson | grep -o '"errors":[a-z]*'
curl -s -X POST 127.0.0.1:9200/members-v1/_refresh; echo
curl -s 127.0.0.1:9200/members-v1/_count; echo

# dynamic:false 는 모르는 필드를 _source 에만 두고 색인하지 않아 오타가 조용히 묻힌다. strict 는 400(strict_dynamic_mapping_exception)으로 바로 드러낸다
# 문서를 먼저 넣으면 인덱스가 자동으로 만들어져 동적 매핑으로 굳는다. 인덱스를 먼저 만드는 것이 순서다''',
    4: EX + '''# 오류에 몇째 줄이 잘못됐는지 나온다
curl -s -H 'Content-Type: application/x-ndjson' -X POST 127.0.0.1:9200/_bulk --data-binary @/srv/es/fix.ndjson; echo
cat -n /srv/es/fix.ndjson

# 문서 하나는 한 줄이어야 한다. 여러 줄로 펼친 문서를 한 줄로 붙인다
```edit /srv/es/fix.ndjson
-{
-  "title": "guide release new",
-  "views": 0,
-  "status": "draft"
-}
+{"title": "guide release new", "views": 0, "status": "draft"}
```

# delete 에는 문서 줄이 없다
```edit /srv/es/fix.ndjson
 {"delete": {"_index": "articles", "_id": "a100"}}
-{"title": "notice review 0"}
```

# 맨 끝 줄도 줄바꿈으로 끝나야 한다. 이 sed 는 끝에 줄바꿈이 없을 때만 붙인다
sed -i '$a\\' /srv/es/fix.ndjson
curl -s -H 'Content-Type: application/x-ndjson' -X POST 127.0.0.1:9200/_bulk --data-binary @/srv/es/fix.ndjson | grep -o '"errors":[a-z]*'

# delete 뒤에 본문 줄을 두면 그 줄을 다음 동작 줄로 읽어 'expected field [create], [delete], [index] or [update]' 오류가 난다
# 문법 오류는 요청 전체를 400 으로 막지만, 문서 하나의 실패(매핑 오류 등)는 200 에 errors:true 로 그 항목만 실패한다''',
    5: '''sh /srv/es/test_signup.sh
curl -s '127.0.0.1:9200/signup-test/_settings?filter_path=**.refresh_interval'; echo

# 넣기 요청이 다음 refresh 까지 기다렸다가 끝나게 한다
```edit /srv/es/test_signup.sh
 ID=u$(date +%s%N)
-curl -s -H 'Content-Type: application/json' -X PUT "127.0.0.1:9200/signup-test/_doc/$ID" -d "{\\"user\\": \\"$ID\\", \\"email\\": \\"$ID@example.com\\"}" >/dev/null
+curl -s -H 'Content-Type: application/json' -X PUT "127.0.0.1:9200/signup-test/_doc/$ID?refresh=wait_for" -d "{\\"user\\": \\"$ID\\", \\"email\\": \\"$ID@example.com\\"}" >/dev/null
 N=$(curl -s -H 'Content-Type: application/json' "127.0.0.1:9200/signup-test/_count" -d "{\\"query\\": {\\"term\\": {\\"user\\": \\"$ID\\"}}}" | grep -o '"count":[0-9]*' | cut -d: -f2)
```

grep -n refresh /srv/es/test_signup.sh
sh /srv/es/test_signup.sh

# 문서는 넣자마자 GET _doc/ID(실시간)로는 보이지만, 검색(_search·_count)에는 다음 refresh 뒤에야 보인다
# refresh=true 는 그 자리에서 refresh 를 일으켜 작은 세그먼트를 만들고, wait_for 는 다음 주기 refresh 까지 응답만 늦춘다''',
    6: '''# amount, qty, ordered_at 이 text 로 잡혀 있다
curl -s '127.0.0.1:9200/orders-v1/_mapping?pretty'
curl -s '127.0.0.1:9200/orders-v1/_search?size=2&pretty'

# 바른 타입으로 새 인덱스를 먼저 만든다. 날짜는 지금 값의 모양을 format 에 적는다
curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/orders-v2 -d '{"mappings": {"properties": {
  "order_id": {"type": "keyword"},
  "customer": {"type": "keyword"},
  "status": {"type": "keyword"},
  "amount": {"type": "long"},
  "qty": {"type": "integer"},
  "ordered_at": {"type": "date", "format": "yyyy-MM-dd HH:mm:ss"}}}}'; echo

curl -s -X POST -H 'Content-Type: application/json' '127.0.0.1:9200/_reindex?refresh=true' -d '{"source": {"index": "orders-v1"}, "dest": {"index": "orders-v2"}}'; echo
curl -s -H 'Content-Type: application/json' 127.0.0.1:9200/orders-v2/_count -d '{"query": {"range": {"amount": {"gte": 10000}}}}'; echo

# text 필드의 range 는 숫자가 아니라 글자 순서로 비교해 "9000" > "10000" 이 된다. 'yyyy-MM-dd HH:mm:ss' 는 기본 날짜 감지에 걸리지 않아 text 가 됐다
# orders-v2 를 먼저 만들지 않고 reindex 하면 대상이 같은 동적 매핑으로 자동 생성되어 그대로 문자열이 된다''',
}, no_run=[1, 4])

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    2: dict(file='/srv/es/receive.sh', runs=['cat /srv/es/RECEIPT; bash /srv/es/receive.sh'], buttons=[], desc=[('조건 없이 쓰는 요청은 보내지 않습니다.', '조건 없이 쓰는 요청은 보내지 않습니다.\n\n`bash /srv/es/receive.sh` 는 한 번만 돌리세요. 성공한 뒤 또 돌리면 입고가 두 번 더해집니다.')], code=r'''
#!/bin/bash
# 입고 처리: 읽고 -> 더하고 -> 조건부로 쓴다. 거절되면 처음부터 다시 한다
read -r SKU N < /srv/es/RECEIPT
URL=127.0.0.1:9200/inventory/_doc/$SKU

for i in 1 2 3 4 5; do
  curl -s "$URL" > /tmp/cur.json                                  # 지금 문서를 읽는다
  SEQ=$(grep -o '"_seq_no":[0-9]*' /tmp/cur.json | cut -d: -f2)
  TERM_NO=$(grep -o '"_primary_term":[0-9]*' /tmp/cur.json | cut -d: -f2)
  # _source 만 꺼내 stock 에 N 을 더한 새 본문을 만든다
  python3 -c '
import json, sys
d = json.load(open("/tmp/cur.json"))["_source"]
d["stock"] += int(sys.argv[1])
print(json.dumps(d))' "$N" > /tmp/new.json

  COND=""
  #[ COND 에 "읽을 때 본 SEQ 와 TERM_NO 그대로일 때만 쓴다" 는 주소 뒤 조건을 적는다(?if_seq_no=값&if_primary_term=값)
  #> 그 사이 누가 고쳤으면 _seq_no 가 달라져 409 로 거절된다
  COND="?if_seq_no=$SEQ&if_primary_term=$TERM_NO"
  #]
  [ -n "$COND" ] || { echo "조건이 비어 있다"; exit 1; }
  CODE=$(curl -s -o /dev/null -w '%{http_code}' -X PUT -H 'Content-Type: application/json' "$URL$COND" -d @/tmp/new.json)
  echo "$i 번째: $CODE"
  [ "$CODE" = 200 ] && break      # 409 면 그대로 돌아 다시 읽는다
done
curl -s "$URL"; echo
'''),
})

if __name__ == '__main__':
    preview(b)
