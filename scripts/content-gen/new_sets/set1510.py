import sys, os, base64, gzip; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
import set1456, set1466, set1477
from set1456 import es_check, CT
# 세트 1510: Elasticsearch 단원 154(장애 대응) 실습 — 장애 손연습 5. 1477 뒤에 둔다.
# 근거: 장애 단원 154 는 113(퀴즈·명령 적기), 1212(노드·breaker·매핑 충돌·샤드 한도를 "출력 읽기"로), 1230(할당 설정, reindex 속도, API 키, 복구 시간),
#   1456(미할당 이유, stale primary, flood stage, 필드 수 한도, 쓰기 인덱스), 1477(복원 충돌, 별칭 뒤 진짜 인덱스, shrink, 실패한 reindex, 남은 클러스터 설정)이다.
#   샤드 수 한도·fielddata breaker 는 1212 에서 출력 파일을 읽고 고를 뿐이었고, 느린 검색 로그는 1115:3 에서 이미 쌓인 파일을 읽기만 했다.
#   살아 있는 클러스터에서 한도 오류를 직접 받고 한도를 올리지 않고 풀기, 느린 로그를 직접 켜서 범인 앱 찾기, breaker 를 집계 필드·캐시로 풀기,
#   새어 나간 scroll 컨텍스트, 빠진 샤드 때문에 조용히 줄어든 합계는 없다.
# 샌드박스 linux: Elasticsearch 는 없다. 흉내 서버는 set1477.py 의 SERVER(set1456 ESOPS + 1466 문서 저장소 + 1477 스냅샷·shrink)를 그대로 쓰고,
#   이 원본 안에서 한 겹 더 감싼다(EXT10): 인덱스를 만들 때·replica 를 늘릴 때 cluster.max_shards_per_node × 데이터 노드 수 한도 검사,
#   인덱스 설정의 search slowlog 기준과 흉내 앱 트래픽이 남기는 slowlog 파일(ECS JSON 꼴, X-Opaque-Id 는 elasticsearch.slowlog.id),
#   text 필드 fielddata 를 집계로 읽을 때의 fielddata breaker(노드 힙 1GB, 기본 40%)·_cache/clear·_nodes/stats·_cat/fielddata,
#   scroll 컨텍스트(열기·이어 읽기·지우기·search.max_open_scroll_context, 만료는 1분 주기 청소를 흉내),
#   primary 가 없는 샤드가 있을 때 부분 결과(_shards.failed)와 allow_partial_search_results=false 거절.
#   공유 파일과 1456·1466·1477 원본은 고치지 않았다. 응답 꼴은 ES 8.15 를 따르려 했지만 오류 문구는 진짜와 다를 수 있다.
#   채점은 /_lab/state(흉내 전용)와 실제 API 호출, 학습자가 고친 스크립트를 채점이 직접 돌린 결과를 본다.
# 비교한 세트: 1212:2·4(breaker 가 가장 많이 끊은 곳 찾기·샤드 한도에서 샤드 세기 — 출력 읽기), 1212:5(오래 도는 검색 취소 명령 만들기), 1115:3(slowlog 파일에서 가장 느린 질의),
#   1456:3·4(flood stage 를 보관 기간대로 지우기, 필드 수 한도), 1477:3(빈 scratch 인덱스 지우기는 shrink 정리의 일부), 1466(fielddata 가 꺼진 text 집계 오류).
#   겹치지 않는 각도: 한도 오류의 숫자(replica 포함)를 읽고 한도·replica 를 건드리지 않고 문서 0 인 테스트 인덱스만 지워 오늘 인덱스 만들기,
#   느린 로그를 한 인덱스에만 켜서 X-Opaque-Id 로 범인 앱 찾기, 이미 켜진 fielddata 가 힙을 잡은 상태에서 대시보드 집계를 keyword 로 바꾸고 캐시 비우기,
#   새어 나간 scroll 로 한도에 걸린 export 고치기(지우기·짧은 keep-alive), 빠진 샤드 때문에 합계가 조용히 줄던 보고 스크립트가 실패를 드러내게 고치기.
#   디스크 워터마크 해제와 필드 수 한도는 1456 에 있어 넣지 않았다.

# ======================================================================= 흉내 서버 확장(1477 SERVER 의 서버 시작 앞에 넣는다)
EXT10 = r'''
# ---------------------------------------------------------------- 1510 확장: 샤드 수 한도, slowlog, fielddata breaker, scroll, 부분 결과
import zlib
CDEF.update({'indices.breaker.fielddata.limit': '40%', 'search.max_open_scroll_context': '500', 'search.default_allow_partial_results': 'true'})
SLOWK = ['index.search.slowlog.threshold.%s.%s' % (p, l) for p in ('query', 'fetch') for l in ('warn', 'info', 'debug', 'trace')]
IDYN.update(SLOWK)
PARAMS['search'] = set(PARAMS['search']) | {'scroll', 'allow_partial_search_results'}
PARAMS['count'] = set(PARAMS['count']) | {'allow_partial_search_results'}
PARAMS['scroll'] = {'scroll', 'scroll_id', 'rest_total_hits_as_int'}
PARAMS['cache'] = {'fielddata', 'query', 'request', 'fields', 'expand_wildcards', 'ignore_unavailable', 'allow_no_indices', 'index'}
PARAMS['nstats'] = {'level', 'fields', 'fielddata_fields', 'completion_fields', 'groups', 'types', 'include_segment_file_sizes', 'timeout'}
HEAP = 1024 ** 3
LVL = ('warn', 'info', 'debug', 'trace')


# ---------------------------------------------------------------- 샤드 수 한도
def open_shards():
    return sum(len(ix['copies']) for ix in S['indices'].values())


def shard_room(add):
    lim = int(cset('cluster.max_shards_per_node')) * len(S['nodes'])
    cur = open_shards()
    if add > 0 and cur + add > lim:
        raise E(400, 'validation_exception', 'Validation Failed: 1: this action would add [%d] shards, but this cluster currently has [%d]/[%d] maximum normal shards open;' % (add, cur, lim))


_oci10 = create_index


def create_index(name, body, created=None):
    if name not in S['indices']:
        tp = template_for(name) or {}
        st = norm_isettings(tp.get('template', {}).get('settings', {}))
        st.update(norm_isettings((body or {}).get('settings', {})))
        try:
            n, rep = int(st.get('index.number_of_shards') or 1), int(st.get('index.number_of_replicas') or 1)
        except ValueError:
            n, rep = 0, 0
        shard_room(n * (1 + rep))
    return _oci10(name, body, created)


# ---------------------------------------------------------------- 느린 검색 로그(흉내 앱 트래픽이 남긴다)
def slow_thr(ix, lvl):
    v = ix['settings'].get('index.search.slowlog.threshold.query.' + lvl)
    if v in (None, '-1'):
        return None
    try:
        return ptime(v, 'slowlog')
    except E:
        return None


def slow_line(name, ix, a, took):
    lvl = None
    for l in LVL:
        th = slow_thr(ix, l)
        if th is not None and took >= th:
            lvl = l
            break
    if lvl is None:
        return
    t = time.time()
    rec = {"@timestamp": time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime(t)) + ',%03dZ' % (int(t * 1000) % 1000), "log.level": lvl.upper(),
           "elasticsearch.slowlog.id": a['app'], "elasticsearch.slowlog.message": "[%s][%d]" % (name, RND.randrange(nshards(ix))),
           "elasticsearch.slowlog.search_type": "QUERY_THEN_FETCH", "elasticsearch.slowlog.source": json.dumps(a['src'], separators=(',', ':')),
           "elasticsearch.slowlog.stats": "[]", "elasticsearch.slowlog.took": ftime(took), "elasticsearch.slowlog.took_millis": took,
           "elasticsearch.slowlog.total_hits": "%d hits" % RND.randint(a.get('h0', 0), a.get('h1', 200)), "elasticsearch.slowlog.total_shards": nshards(ix),
           "ecs.version": "1.2.0", "event.dataset": "elasticsearch.index_search_slowlog", "service.name": "ES_ECS",
           "elasticsearch.cluster.name": S['cluster'], "elasticsearch.cluster.uuid": S.get('cluster_uuid', ''), "elasticsearch.node.name": sorted(S['nodes'])[0],
           "elasticsearch.node.id": S['nodes'][sorted(S['nodes'])[0]]['id']}
    with open('/srv/es/logs/%s_index_search_slowlog.json' % S['cluster'], 'a') as f:
        f.write(json.dumps(rec, separators=(',', ':')) + '\n')


def traffic():
    while True:
        time.sleep(0.2)
        try:
            with LOCK:
                tr = S.get('traffic')
                if not tr:
                    continue
                a = RND.choices(tr, weights=[x['w'] for x in tr])[0]
                ix = S['indices'].get(a['index'])
                if ix is not None:
                    slow_line(a['index'], ix, a, RND.randint(a['lo'], a['hi']))
        except Exception:
            traceback.print_exc()


threading.Thread(target=traffic, daemon=True).start()


# ---------------------------------------------------------------- fielddata breaker
def fd_limit():
    v = str(cset('indices.breaker.fielddata.limit')).strip()
    if v.endswith('%'):
        return int(HEAP * float(v[:-1]) / 100)
    return pbytes(v, 'indices.breaker.fielddata.limit')


def fd_used():
    return sum(S.get('fd', {}).values())


def fd_on(ix, f):
    node = ix['mappings'].get('properties', {})
    ps = f.split('.')
    for i, p in enumerate(ps):
        if not isinstance(node, dict) or p not in node:
            return False
        x = node[p]
        if i == len(ps) - 1:
            return x.get('type') == 'text' and truthy(x.get('fielddata', False))
        node = x.get('properties', {})
    return False


_oagg10 = aggs_run


def aggs_run(names, hs, spec):
    spec = spec or {}
    fdk = {}
    for an, a in spec.items():
        kinds = [k for k in a if k not in ('aggs', 'aggregations', 'meta')] if isinstance(a, dict) else []
        if len(kinds) == 1 and isinstance(a[kinds[0]], dict):
            f = a[kinds[0]].get('field')
            if f and any(fd_on(S['indices'][n], f) for n in names):
                fdk[an] = (kinds[0], f, a[kinds[0]])
    fd = S.setdefault('fd', {})
    for an, (kind, f, p) in fdk.items():
        for n in names:
            if not fd_on(S['indices'][n], f):
                continue
            key = '%s/%s' % (n, f)
            if key in fd:
                continue
            need = S.get('fdsize', {}).get(key, 2048 * len(S['indices'][n].get('live', {})))
            lim, cur = fd_limit(), fd_used()
            if cur + need > lim:
                S['fdtrip'] = S.get('fdtrip', 0) + 1
                S['hist'].append({'type': 'breaker', 'field': f, 't': now()})
                raise E(429, 'circuit_breaking_exception', '[fielddata] Data too large, data for [%s] would be [%d/%s], which is larger than the limit of [%d/%s]'
                        % (f, cur + need, fbytes(cur + need), lim, fbytes(lim)), bytes_wanted=cur + need, bytes_limit=lim, durability='PERMANENT')
            fd[key] = need
            S['hist'].append({'type': 'fd_load', 'key': key, 't': now()})
    out = _oagg10(names, hs, {k: v for k, v in spec.items() if k not in fdk})
    for an, (kind, f, p) in fdk.items():
        if kind != 'terms':
            raise E(400, 'illegal_argument_exception', '[lab] 이 흉내 서버는 fielddata 를 켠 text 필드에 terms 집계만 압니다')
        cnt = {}
        for n, did, src in hs:
            if not fd_on(S['indices'][n], f):
                continue
            seen = set()
            for v in gvals(src, f):
                seen.update(toks(v))
            for tk in seen:
                cnt[tk] = cnt.get(tk, 0) + 1
        bs = sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))
        size = int(p.get('size', 10))
        out[an] = {"doc_count_error_upper_bound": 0, "sum_other_doc_count": sum(c for _, c in bs[size:]), "buckets": [{"key": k, "doc_count": c} for k, c in bs[:size]]}
    return {k: out[k] for k in spec if k in out}


def cache_clear(names, qs):
    def on(k):
        return k in qs and qs[k][0] in ('', 'true')
    flags = [k for k in ('fielddata', 'query', 'request') if k in qs]
    fdc = on('fielddata') or not flags
    fl = [x for x in qs.get('fields', [''])[0].split(',') if x]
    freed = 0
    if fdc:
        fd = S.setdefault('fd', {})
        for key in list(fd):
            n, f = key.split('/', 1)
            if n in names and (not fl or any(fnmatch.fnmatchcase(f, p) for p in fl)):
                freed += fd.pop(key)
    S['hist'].append({'type': 'cache_clear', 'indices': names, 'fielddata': fdc, 'fields': fl, 'freed': freed, 't': now()})
    tot = sum(len(S['indices'][x]['copies']) for x in names)
    ok = sum(1 for x in names for c in S['indices'][x]['copies'] if c['state'] in ('STARTED', 'RELOCATING'))
    return {"_shards": {"total": tot, "successful": ok, "failed": 0}}


def node_stats(metrics):
    first = sorted(S['nodes'])[0]
    lim = fd_limit()
    out = {}
    for n in sorted(S['nodes']):
        nd = S['nodes'][n]
        est = fd_used() if n == first else 0
        sc = len(S.get('scrolls', {})) if n == first else 0
        o = {"timestamp": now(), "name": n, "transport_address": nd['ip'] + ':9300', "host": nd['ip'], "ip": nd['ip'] + ':9300', "roles": ["data", "ingest", "master"],
             "indices": {"docs": {"count": sum(docs_of(ix) for ix in S['indices'].values()) if n == first else 0, "deleted": 0},
                         "search": {"open_contexts": sc, "query_total": RND.randint(10 ** 5, 10 ** 6), "scroll_current": sc, "scroll_total": S.get('scroll_total', 0) if n == first else 0},
                         "fielddata": {"memory_size_in_bytes": est, "evictions": 0}},
             "breakers": {"request": {"limit_size_in_bytes": int(HEAP * 0.6), "limit_size": fbytes(int(HEAP * 0.6)), "estimated_size_in_bytes": 0, "estimated_size": "0b", "overhead": 1.0, "tripped": 0},
                          "fielddata": {"limit_size_in_bytes": lim, "limit_size": fbytes(lim), "estimated_size_in_bytes": est, "estimated_size": fbytes(est), "overhead": 1.03,
                                        "tripped": S.get('fdtrip', 0) if n == first else 0},
                          "in_flight_requests": {"limit_size_in_bytes": HEAP, "limit_size": fbytes(HEAP), "estimated_size_in_bytes": 0, "estimated_size": "0b", "overhead": 2.0, "tripped": 0},
                          "parent": {"limit_size_in_bytes": int(HEAP * 0.95), "limit_size": fbytes(int(HEAP * 0.95)), "estimated_size_in_bytes": est + 200 * 1024 ** 2,
                                     "estimated_size": fbytes(est + 200 * 1024 ** 2), "overhead": 1.0, "tripped": 0}}}
        if metrics:
            keep = set()
            for m in metrics:
                keep.add('breakers' if m == 'breaker' else m)
            for k in ('indices', 'breakers'):
                if k not in keep and '_all' not in keep:
                    o.pop(k)
        out[nd['id']] = o
    return {"_nodes": {"total": len(out), "successful": len(out), "failed": 0}, "cluster_name": S['cluster'], "nodes": out}


def cat_fielddata(qs):
    cols = {'id': 's', 'host': 's', 'ip': 's', 'node': 's', 'field': 's', 'size': 'bytes'}
    first = sorted(S['nodes'])[0]
    nd = S['nodes'][first]
    agg = {}
    for key, v in S.get('fd', {}).items():
        f = key.split('/', 1)[1]
        agg[f] = agg.get(f, 0) + v
    rows = [{'id': nd['id'][:4], 'host': nd['ip'], 'ip': nd['ip'], 'node': first, 'field': f, 'size': v} for f, v in sorted(agg.items())]
    return cat_table(cols, rows, qs, list(cols))


# ---------------------------------------------------------------- scroll
def scroll_reap():
    t = now()
    sc = S.setdefault('scrolls', {})
    for k in [k for k, v in sc.items() if t > v['last'] + v['ka'] + 60000]:
        del sc[k]


def scroll_err(st, typ, reason):
    e = E(st, 'search_phase_execution_exception', 'all shards failed', phase='query', grouped=True)
    e.rc = {"type": typ, "reason": reason}
    e.cause = {"type": typ, "reason": reason}
    return e


def scroll_open(names, body, qs):
    ka = ptime(qs['scroll'][0], 'scroll')
    if ka > 86400000:
        raise E(400, 'illegal_argument_exception', 'Keep alive for request (%s) is too large. It must be less than (1d). This limit can be set by changing the [search.max_keep_alive] cluster level setting.' % ftime(ka))
    lim = int(cset('search.max_open_scroll_context'))
    if len(S['scrolls']) >= lim:
        S['hist'].append({'type': 'scroll_refused', 't': now()})
        raise scroll_err(429, 'too_many_scroll_contexts_exception', 'Trying to create too many scroll contexts. Must be less than or equal to: [%d]. '
                         'This limit can be set by changing the [search.max_open_scroll_context] setting.' % lim)
    body = dict(body) if isinstance(body, dict) else {}
    size = int(qs.get('size', [body.get('size', 10)])[0])
    q2 = {k: v for k, v in qs.items() if k not in ('scroll', 'size', 'from')}
    b2 = dict(body, size=10 ** 9, **{'from': 0})
    res = dsearch(names, b2, q2, False)
    allh = res['hits']['hits']
    sid = ''.join(RND.choice(string.ascii_letters + string.digits) for _ in range(76)) + '=='
    S['scrolls'][sid] = {'hits': allh[size:], 'size': size, 'ka': ka, 'last': now(), 'total': len(allh)}
    S['scroll_total'] = S.get('scroll_total', 0) + 1
    S['hist'].append({'type': 'scroll_open', 'ka': ka, 'indices': names, 't': now()})
    res['_scroll_id'] = sid
    res['hits']['hits'] = allh[:size]
    return dict([('_scroll_id', sid)] + [(k, v) for k, v in res.items() if k != '_scroll_id'])


def scroll_next(body, qs):
    body = body if isinstance(body, dict) else {}
    sid = qs.get('scroll_id', [body.get('scroll_id')])[0]
    if not sid:
        raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: scrollId is missing;')
    sc = S['scrolls'].get(sid)
    if sc is None:
        raise scroll_err(404, 'search_context_missing_exception', 'No search context found for id [%d]' % (zlib.crc32(sid.encode()) % 100000))
    kv = qs.get('scroll', [body.get('scroll')])[0]
    if kv:
        sc['ka'] = ptime(kv, 'scroll')
    sc['last'] = now()
    page, sc['hits'] = sc['hits'][:sc['size']], sc['hits'][sc['size']:]
    return {"_scroll_id": sid, "took": 1, "timed_out": False, "_shards": {"total": 1, "successful": 1, "skipped": 0, "failed": 0},
            "hits": {"total": {"value": sc['total'], "relation": "eq"}, "max_score": None, "hits": page}}


def scroll_clear(ids):
    sc = S['scrolls']
    if ids == ['_all']:
        k = len(sc)
        sc.clear()
    else:
        k = 0
        for i in ids:
            if sc.pop(i, None) is not None:
                k += 1
    S['hist'].append({'type': 'scroll_clear', 'n': k, 't': now()})
    return (200 if k else 404), {"succeeded": True, "num_freed": k}


# ---------------------------------------------------------------- primary 가 없는 샤드: 부분 결과
def doc_shard(ix, did):
    return zlib.crc32(did.encode()) % nshards(ix)


def missing(names):
    return [(n, s) for n in names for s in range(nshards(S['indices'][n])) if not pri_active(S['indices'][n], s)]


_ohits10 = hits_of


def hits_of(names, q):
    hs = _ohits10(names, q)
    ms = set(missing(names))
    if not ms:
        return hs
    return [h for h in hs if (h[0], doc_shard(S['indices'][h[0]], h[1])) not in ms]


_ods10 = dsearch


def dsearch(names, body, qs, count_only):
    ms = missing(names)
    if ms:
        ap = qs.get('allow_partial_search_results', [None])[0]
        if ap is None:
            ap = cset('search.default_allow_partial_results')
        if str(ap).lower() == 'false':
            raise E(503, 'search_phase_execution_exception', 'Search rejected due to missing shards [%s]. Consider using `allow_partial_search_results` setting to bypass this error.'
                    % ', '.join('[%s][%d]' % x for x in ms), phase='query', grouped=True, failed_shards=[])
    res = _ods10(names, body, qs, count_only)
    if ms:
        sh = res['_shards']
        sh['successful'] = sh['total'] - len(ms)
        sh['failed'] = len(ms)
        sh['failures'] = [{"shard": s, "index": n, "node": None, "reason": {"type": "no_shard_available_action_exception", "reason": None,
                                                                          "index_uuid": S['indices'][n]['uuid'], "shard": str(s), "index": n}} for n, s in ms]
    return res


def lab_shard(up):
    lo = S.get('lost')
    if not lo:
        return
    ix = S['indices'][lo['index']]
    c = [x for x in copies(ix, lo['shard']) if x['p']][0]
    if up:
        c.update(state='STARTED', node=sorted(S['nodes'])[0], nodata=False, un=None)
    else:
        c.update(state='UNASSIGNED', node=None, nodata=True, reloc=None, un=lo['un'])


_otick10 = tick


def tick():
    _otick10()
    scroll_reap()


H10B = H


class H10(H10B):
    def route_locked(self, parts, qs, raw, body, path, m, P, need, nd):
        r = self.route_x(parts, qs, raw, body, path, m, P, need, nd)
        if r is not None:
            return r
        return H10B.route_locked(self, parts, qs, raw, body, path, m, P, need, nd)

    def route_x(self, parts, qs, raw, body, path, m, P, need, nd):
        if not parts:
            return None
        S.setdefault('scrolls', {})
        p0 = parts[0]
        if parts[:2] == ['_lab', 'shard']:
            lab_shard(qs.get('state', ['down'])[0] == 'up')
            tick()
            return 200, {"acknowledged": True}
        if p0 == '_search' and len(parts) >= 2 and parts[1] == 'scroll':
            P('scroll')
            if m == 'DELETE':
                if len(parts) == 3:
                    ids = parts[2].split(',')
                else:
                    v = body.get('scroll_id') if isinstance(body, dict) else None
                    ids = v if isinstance(v, list) else ([x for x in str(v).split(',') if x] if v else [])
                    if not ids:
                        raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: no scroll ids specified;')
                return scroll_clear(ids)
            need('GET', 'POST', 'DELETE')
            if len(parts) == 3:
                qs = dict(qs, scroll_id=[parts[2]])
            return 200, scroll_next(body, qs)
        if parts[:2] == ['_cat', 'fielddata']:
            P('cat')
            need('GET')
            return 200, cat_fielddata(qs)
        if p0 == '_nodes' and 'stats' in parts:
            P('nstats')
            need('GET')
            i = parts.index('stats')
            metrics = parts[i + 1].split(',') if len(parts) > i + 1 else []
            return 200, node_stats(metrics)
        if parts[-2:] == ['_cache', 'clear']:
            P('cache')
            need('POST')
            names = sorted(S['indices']) if len(parts) == 2 else resolve(p0)
            return 200, cache_clear(names, qs)
        if len(parts) == 2 and parts[1] in ('_search', '_count') and not p0.startswith('_') or (p0 == '_search' and len(parts) == 1):
            idx = '_all' if p0 == '_search' else p0
            names = resolve(idx) if idx != '_all' else sorted(S['indices'])
            if 'scroll' in qs and parts[-1] == '_search':
                P('search')
                need('GET', 'POST')
                if names and all(S['indices'][n].get('dstore') for n in names):
                    return 200, scroll_open(names, body, qs)
            return None
        if len(parts) == 2 and parts[1] == '_settings' and m == 'PUT':
            st = norm_isettings(body)
            names = resolve(p0)
            for k, v in st.items():
                if k in SLOWK and v is not None and v != '-1':
                    ptime(v, k)
            if st.get('index.number_of_replicas') is not None and re.match(r'^\d+$', st['index.number_of_replicas']):
                add = sum(nshards(S['indices'][n]) * (int(st['index.number_of_replicas']) - int(iset(S['indices'][n], 'index.number_of_replicas'))) for n in names)
                shard_room(add)
            return None
        return None


H = H10
'''

MARK = 'ThreadingHTTPServer.allow_reuse_address = True'
assert set1477.SERVER.count(MARK) == 1
SERVER = set1477.SERVER.replace(MARK, EXT10 + '\n\n' + MARK)
START = set1456.START.replace(repr(set1456.ESOPS), repr(SERVER))
assert START != set1456.START


def es_setup(code):
    prog = set1456.BUILD + set1466.DBUILD + set1477.MBUILD + "shutil.rmtree('/srv/es', ignore_errors=True); os.makedirs('/srv/es/logs'); os.makedirs('/srv/es/out')\n" + code + START
    z = base64.b64encode(gzip.compress(prog.encode(), 9, mtime=0)).decode()
    return (f"rm -rf /tmp/*.txt /tmp/*.json /tmp/*.sh /tmp/*.ndjson /tmp/*.py /var/tmp/.lab_* /var/tmp/.es_ops.json /root/slow_app.txt; echo {z} | base64 -d | gunzip > /var/tmp/.lab_setup.py "
            "&& python3 /var/tmp/.lab_setup.py; rc=$?; rm -f /var/tmp/.lab_setup.py; exit $rc")


DOCS = [{"title": "Elasticsearch: Cluster-level shard limits (cluster.max_shards_per_node)", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/misc-cluster-settings.html"},
        {"title": "Elasticsearch: Slow log", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/index-modules-slowlog.html"},
        {"title": "Elasticsearch: Circuit breaker settings (fielddata)", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/circuit-breaker.html"},
        {"title": "Elasticsearch: fielddata mapping parameter", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/text.html#fielddata-mapping-param"},
        {"title": "Elasticsearch: Clear cache API", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/indices-clearcache.html"},
        {"title": "Elasticsearch: Paginate search results (scroll, clear scroll)", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/paginate-search-results.html"},
        {"title": "Elasticsearch: Search API (allow_partial_search_results)", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/search-search.html"}]

b = SetBuilder(1510, 'Elasticsearch 장애 손연습 5: 샤드 수 한도, 느린 검색 로그로 범인 찾기, fielddata breaker, 새어 나간 scroll, 조용히 줄어든 합계',
               '흉내 Elasticsearch 클러스터에서 장애를 직접 받고 고칩니다. 샤드 수 한도에 걸린 새 인덱스를 한도를 올리지 않고 만들기, 느린 검색 로그를 한 인덱스에만 켜서 '
               '범인 앱 찾기, fielddata breaker 에 걸린 대시보드를 keyword 집계로 바꾸고 메모리 비우기, 새어 나간 scroll 컨텍스트 때문에 멈춘 내보내기 고치기, '
               '샤드 하나가 빠져 합계가 조용히 줄던 보고 스크립트가 실패를 드러내게 고치기를 합니다.',
               'linux', 'Elasticsearch', 154, 128, '🚨', DOCS, 1510)
b.use_case = 'Elasticsearch 가 400·429 로 요청을 막거나 숫자가 조용히 틀릴 때, 오류와 통계를 읽고 한도를 무작정 올리지 않고 원인을 찾아 고칠 수 있어요.'

INTRO = ('이 실습 환경의 `127.0.0.1:9200` 은 Elasticsearch 8 흉내 서버입니다. 설정·인덱스·문서를 기억하고 응답 꼴은 ES 8 을 따르지만, 오류 문구는 진짜와 조금 다를 수 있습니다. '
         '본문을 보낼 때는 `-H \'Content-Type: application/json\'` 을 붙입니다.')

# ---------- 1. 샤드 수 한도: 한도·replica 를 건드리지 않고 빈 테스트 인덱스만 지워 오늘 인덱스 만들기
S1 = es_setup(r'''
S = new_state('logs-prod')
ns = ['es-data-1', 'es-data-2', 'es-data-3']
for i, n in enumerate(ns):
    add_node(S, n, '10.0.6.%d' % (11 + i), 500, r.randint(40, 80))
S['persistent'] = {'cluster.max_shards_per_node': '40'}
LM = {'properties': {'@timestamp': {'type': 'date'}, 'level': {'type': 'keyword'}, 'svc': {'type': 'keyword'}, 'msg': {'type': 'text'}}}
K = [0]
def put(name, nsh, docs, rep=1):
    add_index(S, name, spread(ns, nsh, rep, K[0]), docs, avg=600, mappings=LM if name.startswith('app-logs') else None)
    K[0] += 1
for d in range(1, 23):
    put('app-logs-2026.12.%02d' % d, 1, r.randint(200000, 600000))
put('orders-v3', 3, r.randint(300000, 900000))
put('customers', 2, r.randint(50000, 90000))
put('products', 1, r.randint(10000, 30000))
full = r.sample(['tmp-migration-check', 'tmp-reindex-verify', 'tmp-dedup-sample', 'tmp-ml-features'], 2)
for x in full:
    put(x, 1, r.randint(800, 5000))
room = r.choice([2, 4])
sizes = [5, 5, 5, 5, 3, 3, 3] if room == 2 else [5, 5, 5, 5, 3, 3, 1, 1]
pool = ['tmp-loadtest-a', 'tmp-loadtest-b', 'tmp-perf-1', 'tmp-perf-2', 'tmp-bench', 'tmp-debug', 'tmp-kibana-test', 'tmp-sample', 'tmp-copy-old']
r.shuffle(pool)
empty = sorted(pool[:len(sizes)])
for x, sh in zip(empty, sizes):
    put(x, sh, 0)
assert sum(len(ix['copies']) for ix in S['indices'].values()) == 120 - room
json.dump({'settings': {'number_of_shards': 3, 'number_of_replicas': 1}, 'mappings': LM}, open('/srv/es/new_index.json', 'w'), indent=2)
open('/srv/es/policy.txt', 'w').write('\n'.join([
    '# 로그 클러스터 운영 원칙',
    '- cluster.max_shards_per_node = 40 은 노드 힙(4GB)에 맞춘 값이다. 올리지 않는다.',
    '- 업무 인덱스(app-logs-*, orders-v3, customers, products)의 replica 를 줄이지 않는다.',
    '- tmp-* 는 테스트용이다. 문서가 0 인 tmp-* 는 지워도 된다(남김없이 정리한다).',
    '  문서가 있는 tmp-* 는 다른 팀이 쓰는 중이니 지우지 않는다.',
]) + '\n')
open('/srv/es/alert.txt', 'w').write('00:00 일별 인덱스 app-logs-2026.12.23 생성 실패 → 앱이 새 날짜 로그를 못 씀. 만들 때 쓰는 본문: /srv/es/new_index.json\n')
lab('sl', {'keep': {n: {'rep': ix['settings']['index.number_of_replicas'], 'docs': ix['vis']} for n, ix in S['indices'].items() if n not in empty}, 'empty': empty})
''')

C1a = es_check(r'''
s = state()
ix = s['indices'].get('app-logs-2026.12.23')
if not ix or ix['settings'].get('index.number_of_shards') != '3' or ix['settings'].get('index.number_of_replicas', '1') != '1':
    sys.exit(1)
want = json.load(open('/srv/es/new_index.json'))['mappings']['properties']
if sorted(ix['mappings'].get('properties', {})) != sorted(want):
    sys.exit(1)
if s['persistent'].get('cluster.max_shards_per_node') != '40' or 'cluster.max_shards_per_node' in s['transient']:
    sys.exit(1)
''')
C1b = es_check(r'''
w = lab('sl')
s = state()
for n, k in w['keep'].items():
    ix = s['indices'].get(n)
    if not ix or ix['settings'].get('index.number_of_replicas') != k['rep'] or ix['vis'] != k['docs']:
        sys.exit(1)
if any(n in s['indices'] for n in w['empty']):
    sys.exit(1)
''')

b.nt('샤드 수 한도에 걸린 오늘 인덱스를 한도를 올리지 않고 만들기',
     INTRO + '\n\n'
     '자정에 만들어야 할 일별 인덱스 `app-logs-2026.12.23` 이 만들어지지 않았습니다(`/srv/es/alert.txt`). 운영 원칙은 `/srv/es/policy.txt` 에 있습니다.\n\n'
     '1. `/srv/es/new_index.json` 본문으로 인덱스를 만들어 보고, 오류 응답의 숫자(더하려는 샤드 수, 지금 열린 샤드 수, 한도)를 읽습니다. '
     '더하려는 샤드 수가 왜 그 값인지도 생각해 보세요.\n'
     '2. 원칙을 지키면서 자리를 만든 뒤 `app-logs-2026.12.23` 을 같은 본문으로 만듭니다.\n\n'
     '끝 상태: 오늘 인덱스가 본문대로(primary 3, replica 1, 같은 매핑) 있고, 한도 설정과 업무 인덱스·문서가 있는 tmp 인덱스는 그대로이며, 문서가 0 인 tmp 인덱스는 하나도 남지 않습니다.',
     '한도는 "노드 하나당 값 × 데이터 노드 수" 이고 primary 와 replica 를 모두 셉니다. 인덱스별 primary·replica·문서 수는 `_cat/indices` 의 `h=` 로 골라 볼 수 있습니다. '
     '이 클러스터는 와일드카드로 인덱스를 지우는 것을 막아 두었으므로 이름을 하나씩(쉼표로 이어도 됩니다) 적어야 합니다.',
     "cat /srv/es/alert.txt /srv/es/policy.txt\n"
     "curl -s -X PUT " + CT + " 127.0.0.1:9200/app-logs-2026.12.23 -d @/srv/es/new_index.json; echo\n"
     "curl -s '127.0.0.1:9200/_cat/indices/tmp-*?v&h=index,pri,rep,docs.count'\n"
     "EMPTY=$(curl -s '127.0.0.1:9200/_cat/indices/tmp-*?h=index,docs.count' | awk '$2 == 0 {print $1}' | paste -sd, -)\n"
     "echo \"$EMPTY\"; curl -s -X DELETE \"127.0.0.1:9200/$EMPTY\"; echo\n"
     "curl -s -X PUT " + CT + " 127.0.0.1:9200/app-logs-2026.12.23 -d @/srv/es/new_index.json; echo\n\n"
     "# 한도는 노드당 40 × 데이터 노드 3 = 120 이고 replica 도 센다. primary 3·replica 1 인 새 인덱스는 6 개를 더하므로 남은 자리보다 많다\n"
     "# 한도를 올리거나 replica 를 줄이면 힙·내구성 문제를 뒤로 미룰 뿐이다. 문서 0 인 테스트 인덱스만 골라 지운다(와일드카드 삭제는 막혀 있다)",
     S1,
     [chk('오늘 인덱스가 본문대로 생겼고 한도 설정은 그대로다', C1a),
      chk('지울 수 있는 인덱스만 지웠다', C1b)])

# ---------- 2. 느린 검색 로그를 한 인덱스에만 켜서 범인 앱 찾기
S2 = es_setup(r'''
S = new_state('shop-prod')
single(S)
PM = {'properties': {'sku': {'type': 'keyword'}, 'name': TK, 'category': {'type': 'keyword'}, 'price': {'type': 'long'}}}
OM = {'properties': {'order_id': {'type': 'keyword'}, 'customer': {'type': 'keyword'}, 'amount': {'type': 'long'}, 'created': {'type': 'date'}}}
CAT = ['phone', 'case', 'charger', 'cable', 'tablet', 'watch', 'earbuds']
add_dindex(S, 'products', 'es-node-1', [('sku-%05d' % i, {'sku': 'sku-%05d' % i, 'name': '%s %s' % (r.choice(['Pro', 'Mini', 'Max', 'Lite']), r.choice(CAT)),
                                         'category': r.choice(CAT), 'price': r.randint(5, 900) * 100}) for i in range(1, 301)], mappings=PM)
add_dindex(S, 'orders', 'es-node-1', [('o%05d' % i, {'order_id': 'o%05d' % i, 'customer': 'c%04d' % r.randint(1, 500), 'amount': r.randint(1, 300) * 100,
                                       'created': '2026-12-%02dT10:00:00Z' % r.randint(1, 21)}) for i in range(1, 201)], mappings=OM)
add_dindex(S, 'customers', 'es-node-1', [('c%04d' % i, {'customer': 'c%04d' % i}) for i in range(1, 101)], mappings={'properties': {'customer': {'type': 'keyword'}}})
pool = ['web-search', 'mobile-api', 'admin-console', 'recommend-batch', 'price-sync', 'partner-feed']
names = r.sample(pool, 4)
ids = ['%s-%04x' % (x, r.randrange(16 ** 4)) for x in names]
culprit, medium, f1, f2 = ids
word = r.choice(CAT)
S['traffic'] = [
    {'app': culprit, 'index': 'products', 'lo': 1100, 'hi': 2600, 'w': 5, 'h0': 20, 'h1': 120,
     'src': {"size": 50, "query": {"query_string": {"query": "*%s*" % word[1:], "fields": ["name"]}}}},
    {'app': medium, 'index': 'products', 'lo': 250, 'hi': 900, 'w': 4, 'h0': 0, 'h1': 0,
     'src': {"size": 0, "aggs": {"by_cat": {"terms": {"field": "category", "size": 50}}}}},
    {'app': f1, 'index': 'products', 'lo': 3, 'hi': 60, 'w': 5, 'src': {"size": 10, "query": {"term": {"sku": "sku-00042"}}}},
    {'app': f2, 'index': 'products', 'lo': 5, 'hi': 90, 'w': 5, 'src': {"size": 20, "query": {"match": {"name": word}}}},
    {'app': 'settle-report-%04x' % r.randrange(16 ** 4), 'index': 'orders', 'lo': 1500, 'hi': 4000, 'w': 3, 'h0': 100, 'h1': 200,
     'src': {"size": 0, "aggs": {"by_c": {"terms": {"field": "customer", "size": 10000}}}}},
]
for n in S['indices']:
    S['indices'][n]['settings']['index.search.slowlog.threshold.query.warn'] = '-1'
open('/srv/es/logs/shop-prod_index_search_slowlog.json', 'w').close()
open('/srv/es/ticket.txt', 'w').write('\n'.join([
    '상품 검색(products 인덱스)이 가끔 1초 넘게 걸린다는 신고. products 는 앱 4개가 함께 검색한다.',
    '앱들은 요청마다 X-Opaque-Id 머리말에 자기 이름을 붙여 보낸다.',
    '느린 검색 로그는 지금 모든 인덱스에서 꺼져 있고, 켜면 /srv/es/logs/ 아래 <클러스터이름>_index_search_slowlog.json 에 쌓인다.',
]) + '\n')
lab('slow', {'app': culprit})
''')

C2a = es_check(r'''
import re
def ms(v):
    m = re.match(r'^\s*([0-9.]+)\s*(ms|s|m)\s*$', str(v))
    return None if not m else float(m.group(1)) * {'ms': 1, 's': 1000, 'm': 60000}[m.group(2)]
s = state()
st = s['indices']['products']['settings']
if ms(st.get('index.search.slowlog.threshold.query.warn')) != 1000:
    sys.exit(1)
for n in ('orders', 'customers'):
    for k, v in s['indices'][n]['settings'].items():
        if 'slowlog' in k and v not in ('-1', None):
            sys.exit(1)
''')
C2b = es_check(r'''
w = lab('slow')
try:
    got = open('/root/slow_app.txt').read().split()
except OSError:
    sys.exit(1)
if got != [w['app']]:
    sys.exit(1)
''')

b.nt('느린 검색 로그를 한 인덱스에만 켜서 범인 앱 찾기',
     INTRO + '\n\n'
     '`/srv/es/ticket.txt` 의 신고를 조사합니다. 흉내 서버 안에서는 앱 여러 개가 계속 검색을 보내고 있습니다.\n\n'
     '1. **products 인덱스에만** 느린 검색 로그를 켜되, query 단계의 warn 기준을 **1초**로 둡니다. 다른 인덱스의 설정은 건드리지 않습니다.\n'
     '2. 로그가 몇 줄 쌓일 때까지 기다린 뒤(몇 초), 1초 넘게 걸린 products 검색을 보낸 앱의 X-Opaque-Id 를 찾아 `/root/slow_app.txt` 에 그 값 하나만 적습니다.\n\n'
     '로그를 켠 설정은 그대로 둡니다(계속 지켜볼 것입니다).',
     '느린 로그 기준은 인덱스 설정이고, 단계(query·fetch)와 수준(warn·info·debug·trace)마다 따로 있습니다. 로그 한 줄은 JSON 이고, 어느 인덱스의 샤드인지와 '
     '요청을 보낸 앱 표시, 걸린 시간(밀리초)이 각각 다른 칸에 들어 있습니다. `tail -n 3` 으로 칸 이름부터 보세요.',
     "cat /srv/es/ticket.txt\n"
     "curl -s -X PUT " + CT + " 127.0.0.1:9200/products/_settings -d '{\"index.search.slowlog.threshold.query.warn\": \"1s\"}'; echo\n"
     "sleep 8; tail -n 2 /srv/es/logs/shop-prod_index_search_slowlog.json\n"
     "python3 -c '\n"
     "import json, collections\n"
     "c = collections.Counter()\n"
     "for l in open(\"/srv/es/logs/shop-prod_index_search_slowlog.json\"):\n"
     "    d = json.loads(l)\n"
     "    if d[\"elasticsearch.slowlog.message\"].startswith(\"[products]\") and d[\"elasticsearch.slowlog.took_millis\"] >= 1000:\n"
     "        c[d[\"elasticsearch.slowlog.id\"]] += 1\n"
     "print(c.most_common(1)[0][0])' > /root/slow_app.txt\n"
     "cat /root/slow_app.txt\n\n"
     "# 느린 로그는 인덱스마다 켜는 설정이라 _all 에 걸면 다른 인덱스의 느린 요청(orders 정산 보고)까지 섞인다\n"
     "# X-Opaque-Id 를 붙여 보내는 앱이면 elasticsearch.slowlog.id 칸으로 누가 보냈는지 바로 가릴 수 있다. source 칸에서 앞에 * 가 붙은 질의도 보인다",
     S2,
     [chk('products 에만 느린 로그 기준을 걸었다', C2a),
      chk('1초 넘는 검색을 보낸 앱을 적었다', C2b)])

# ---------- 3. fielddata breaker: 대시보드를 keyword 로 바꾸고 이미 올라온 fielddata 비우기
S3 = es_setup(r'''
S = new_state('ops-logs')
single(S)
users = ['kim.minsu', 'lee.jiwoo', 'park.hana', 'choi.yuna', 'jung.dohyun', 'han.seojin', 'yoon.taeho']
msgs = ['payment gateway timeout', 'login failed: bad password', 'cache miss for product list', 'order created', 'token expired', 'upstream connection reset']
TF = {'type': 'text', 'fielddata': True, 'fields': {'keyword': {'type': 'keyword', 'ignore_above': 256}}}
LM = {'properties': {'@timestamp': {'type': 'date'}, 'level': {'type': 'keyword'}, 'service': {'type': 'keyword'}, 'user': TF, 'message': TF}}
uw = [r.randint(1, 9) for _ in users]
mw = [r.randint(1, 9) for _ in msgs]
docs = [('ev%05d' % i, {'@timestamp': '2026-12-21T%02d:%02d:%02dZ' % (r.randint(0, 23), r.randint(0, 59), r.randint(0, 59)), 'level': r.choice(['INFO', 'WARN', 'ERROR']),
                        'service': r.choice(['api', 'web', 'auth']), 'user': r.choices(users, uw)[0], 'message': r.choices(msgs, mw)[0]}) for i in range(1, r.randint(280, 340))]
add_dindex(S, 'app-logs', 'es-node-1', docs, mappings=LM)
MB = 1024 ** 2
us, ms = r.randint(250, 290) * MB, r.randint(175, 200) * MB
S['fd'] = {'app-logs/user': us}
S['fdsize'] = {'app-logs/user': us, 'app-logs/message': ms}
S['fdtrip'] = r.randint(3, 9)
json.dump({"size": 0, "aggs": {"top_users": {"terms": {"field": "user", "size": 5}}, "top_messages": {"terms": {"field": "message", "size": 5}}}},
          open('/srv/es/dashboard.json', 'w'), indent=2)
open('/srv/es/ticket.txt', 'w').write('\n'.join([
    '운영 대시보드 패널(/srv/es/dashboard.json 본문으로 app-logs 를 검색)이 429 로 실패한다.',
    '지난주 누가 user 패널을 살리려고 user·message 필드에 fielddata 를 켰다. 그 뒤로 노드 힙 사용량이 높게 유지된다.',
    '패널은 "가장 많이 나온 사용자 5명" 과 "가장 많이 나온 메시지 5개(문장 그대로)" 를 보여 줘야 한다.',
]) + '\n')
lab('fd', {'users': users, 'msgs': msgs, 'n': len(docs)})
''')

C3a = es_check(r'''
w = lab('fd')
body = json.load(open('/srv/es/dashboard.json'))
st, r = api('POST', '/app-logs/_search', body)
if st != 200:
    sys.exit(1)
ag = r.get('aggregations', {})
for name, vals in (('top_users', w['users']), ('top_messages', w['msgs'])):
    a = ag.get(name)
    if not a or not a.get('buckets'):
        sys.exit(1)
    if any(bk['key'] not in vals for bk in a['buckets']):
        sys.exit(1)
    if sum(bk['doc_count'] for bk in a['buckets']) + a.get('sum_other_doc_count', 0) != w['n']:
        sys.exit(1)
''')
C3b = es_check(r'''
s = state()
if s.get('fd'):
    sys.exit(1)
if 'indices.breaker.fielddata.limit' in s['persistent'] or 'indices.breaker.fielddata.limit' in s['transient']:
    sys.exit(1)
st, r = api('GET', '/_nodes/stats/breaker')
if st != 200 or any(n['breakers']['fielddata']['estimated_size_in_bytes'] != 0 for n in r['nodes'].values()):
    sys.exit(1)
''')

b.nt('fielddata breaker 에 걸린 대시보드를 keyword 집계로 바꾸고 메모리 비우기',
     INTRO + '\n\n'
     '`/srv/es/ticket.txt` 를 읽고 대시보드를 살립니다.\n\n'
     '1. 대시보드 본문으로 검색해 오류를 받고, 노드의 breaker 통계와 필드별 fielddata 사용량을 봅니다.\n'
     '2. `/srv/es/dashboard.json` 을 고쳐 fielddata 없이도 집계되게 합니다. 메시지 패널은 문장을 단어로 쪼개지 않고 **문장 그대로** 세야 합니다.\n'
     '3. 이미 힙에 올라와 있는 fielddata 를 비웁니다.\n\n'
     'breaker 한도 설정은 올리지 않습니다. 끝 상태: 고친 본문으로 검색이 200 이고, 검색을 한 뒤에도 fielddata 사용량이 0 이어야 합니다(이 실습의 흉내 서버 기준. 실제 ES 에서는 keyword 집계도 global ordinals 로 조금 잡힐 수 있습니다).',
     'text 필드는 집계하려면 역색인을 거꾸로 펼친 fielddata 를 힙에 올립니다. 매핑을 보면 두 필드 모두 집계에 쓸 수 있는 하위 필드를 이미 가지고 있습니다. '
     '힙에 올라온 fielddata 는 저절로 내려가지 않으니 캐시 지우기 API 로 비웁니다(fielddata 만 고를 수 있습니다).',
     "cat /srv/es/ticket.txt; curl -s 127.0.0.1:9200/app-logs/_mapping; echo\n"
     "curl -s -X POST " + CT + " 127.0.0.1:9200/app-logs/_search -d @/srv/es/dashboard.json; echo\n"
     "curl -s '127.0.0.1:9200/_nodes/stats/breaker?pretty' | grep -A6 '\"fielddata\"'; curl -s '127.0.0.1:9200/_cat/fielddata?v'\n"
     "sed -i 's/\"field\": \"user\"/\"field\": \"user.keyword\"/; s/\"field\": \"message\"/\"field\": \"message.keyword\"/' /srv/es/dashboard.json\n"
     "curl -s -X POST '127.0.0.1:9200/app-logs/_cache/clear?fielddata=true'; echo\n"
     "curl -s -X POST " + CT + " 127.0.0.1:9200/app-logs/_search -d @/srv/es/dashboard.json; echo\n"
     "curl -s '127.0.0.1:9200/_cat/fielddata?v'\n\n"
     "# keyword 는 디스크의 doc_values 로 집계해 문서 값 전체를 힙에 펼치지 않고(global ordinals 는 약간 쓸 수 있다), 문장을 쪼개지 않으니 '문장 그대로' 셀 수 있다\n"
     "# 집계만 바꾸면 이미 올라온 user fielddata 가 힙에 그대로 남는다. _cache/clear?fielddata=true 로 내려야 breaker 사용량이 (흉내 서버에서) 0 이 된다",
     S3,
     [chk('고친 대시보드 본문으로 두 패널이 문장 그대로 집계된다', C3a),
      chk('검색 뒤에도 fielddata 사용량이 0 이고 breaker 한도는 그대로다', C3b)])

# ---------- 4. 새어 나간 scroll 컨텍스트로 멈춘 내보내기
S4 = es_setup(r'''
S = new_state('shop-prod')
single(S)
OM = {'properties': {'order_id': {'type': 'keyword'}, 'customer': {'type': 'keyword'}, 'amount': {'type': 'long'}, 'status': {'type': 'keyword'}}}
N = r.randint(1100, 1400)
docs = [('o%05d' % i, {'order_id': 'o%05d' % i, 'customer': 'c%04d' % r.randint(1, 900), 'amount': r.randint(1, 400) * 100,
                       'status': r.choice(['paid', 'shipped', 'delivered'])}) for i in range(1, N + 1)]
add_dindex(S, 'orders-archive', 'es-node-1', docs, mappings=OM)
S['scrolls'] = {}
for i in range(500):
    sid = ''.join(r.choice(string.ascii_letters + string.digits) for _ in range(76)) + '=='
    S['scrolls'][sid] = {'hits': [], 'size': 500, 'ka': 12 * 3600000, 'last': NOW - r.randint(10, 300) * 60000, 'total': N}
S['scroll_total'] = 500
open('/srv/es/export.py', 'w').write(r"""# 매시 orders-archive 를 통째로 파일로 내보내는 작업(cron). 결과: /srv/es/out/orders.ndjson
import json, urllib.request
ES = 'http://127.0.0.1:9200'


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(ES + path, data, {'Content-Type': 'application/json'}, method=method)
    with urllib.request.urlopen(req, timeout=10) as f:
        return json.load(f)


r = call('POST', '/orders-archive/_search?scroll=12h', {'size': 500, 'query': {'match_all': {}}})
sid = r['_scroll_id']
n = 0
with open('/srv/es/out/orders.ndjson', 'w') as out:
    while r['hits']['hits']:
        for h in r['hits']['hits']:
            out.write(json.dumps(h['_source'], ensure_ascii=False) + '\n')
            n += 1
        r = call('POST', '/_search/scroll', {'scroll': '12h', 'scroll_id': sid})
        sid = r['_scroll_id']
print('exported', n)
""")
open('/srv/es/notice.txt', 'w').write('\n'.join([
    '어젯밤부터 export.py 가 실패한다(urllib.error.HTTPError).',
    '이 클러스터에서 scroll 을 쓰는 것은 export.py 하나뿐이다. 남아 있는 scroll 은 모두 지난 export 가 남긴 것이다.',
    'scroll 한도(search.max_open_scroll_context)는 올리지 않는다.',
]) + '\n')
lab('sc', {'ids': sorted(k for k, _ in docs)})
''')

C4a = es_check(r'''
import subprocess, os
w = lab('sc')
try:
    os.remove('/srv/es/out/orders.ndjson')
except OSError:
    pass
p = subprocess.run(['python3', '/srv/es/export.py'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=12)
if p.returncode != 0:
    sys.exit(1)
ids = [json.loads(l)['order_id'] for l in open('/srv/es/out/orders.ndjson') if l.strip()]
if sorted(ids) != w['ids']:
    sys.exit(1)
''')
C4b = es_check(r'''
import subprocess
h0 = len(state()['hist'])
p = subprocess.run(['python3', '/srv/es/export.py'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=12)
s = state()
if p.returncode != 0 or s.get('scrolls'):
    sys.exit(1)
op = [h for h in s['hist'][h0:] if h['type'] == 'scroll_open']
if not op or any(h['ka'] > 300000 for h in op):
    sys.exit(1)
if 'search.max_open_scroll_context' in s['persistent'] or 'search.max_open_scroll_context' in s['transient']:
    sys.exit(1)
''')

b.nt('새어 나간 scroll 컨텍스트 때문에 멈춘 내보내기 고치기',
     INTRO + '\n\n'
     '`/srv/es/notice.txt` 를 읽고 내보내기 작업 `/srv/es/export.py` 를 살립니다.\n\n'
     '1. `python3 /srv/es/export.py` 를 돌려 실패하는 요청과 오류 응답을 확인하고, 노드 통계에서 열린 검색 컨텍스트 수를 봅니다.\n'
     '2. 지난 내보내기가 남긴 scroll 을 정리합니다.\n'
     '3. `export.py` 를 고쳐 다시는 컨텍스트를 남기지 않게 합니다. 끝나면 자기 scroll 을 지우고, 살려 두는 시간(keep-alive)은 **5분 이하**로 줄입니다.\n\n'
     '끝 상태: 채점이 `export.py` 를 돌리면 모든 주문이 빠짐없이 한 번씩 나오고, 돌린 뒤 열린 scroll 이 0 이어야 합니다. 한도 설정은 건드리지 않습니다.',
     'scroll 응답의 keep-alive 는 "다음 페이지를 가지러 올 때까지" 기다리는 시간입니다. 마지막 페이지를 읽었다고 컨텍스트가 저절로 닫히지 않아서, '
     '쓰고 나면 scroll id 로 지워야 합니다. 지우는 API 는 id 여러 개나 전체(`_all`)도 받습니다. 열린 개수는 `_nodes/stats/indices/search` 의 `open_contexts` 입니다.',
     "cat /srv/es/notice.txt; python3 /srv/es/export.py 2>&1 | tail -n 1\n"
     "curl -s -X POST " + CT + " '127.0.0.1:9200/orders-archive/_search?scroll=1m' -d '{\"size\": 1}'; echo\n"
     "curl -s '127.0.0.1:9200/_nodes/stats/indices/search?pretty' | grep -E 'open_contexts|scroll_current'\n"
     "curl -s -X DELETE 127.0.0.1:9200/_search/scroll/_all; echo\n"
     "sed -i \"s/scroll=12h/scroll=1m/; s/'scroll': '12h'/'scroll': '1m'/\" /srv/es/export.py\n"
     "sed -i \"s/^print('exported', n)/call('DELETE', '\\/_search\\/scroll', {'scroll_id': sid})\\nprint('exported', n)/\" /srv/es/export.py\n"
     "tail -n 3 /srv/es/export.py; python3 /srv/es/export.py\n"
     "curl -s '127.0.0.1:9200/_nodes/stats/indices/search?pretty' | grep open_contexts\n\n"
     "# 마지막 페이지(빈 hits)를 받아도 scroll 컨텍스트는 keep-alive 가 지날 때까지 남는다. 12h 로 매시 돌면 한도(500)까지 계속 쌓인다\n"
     "# 남은 것은 _search/scroll/_all 로 한 번 지우고, 스크립트는 끝에 DELETE _search/scroll 로 자기 id 를 지우고 keep-alive 를 짧게 둔다",
     S4,
     [chk('내보내기가 모든 주문을 한 번씩 적는다', C4a),
      chk('내보내기 뒤 열린 scroll 이 없고 keep-alive 가 짧다', C4b)])

# ---------- 5. 샤드가 빠져 합계가 조용히 줄던 보고 스크립트
S5 = es_setup(r'''
import zlib
S = new_state('sales-prod')
single(S)
SM = {'properties': {'order_id': {'type': 'keyword'}, 'shop': {'type': 'keyword'}, 'amount': {'type': 'long'}, 'ts': {'type': 'date'}}}
total = 0
names = []
k = 0
for d in range(15, 20):
    name = 'sales-2026.12.%02d' % d
    docs = []
    for i in range(r.randint(60, 120)):
        k += 1
        a = r.randint(10, 900) * 100
        total += a
        docs.append(('s%06d' % k, {'order_id': 's%06d' % k, 'shop': r.choice(['seoul', 'busan', 'online']), 'amount': a, 'ts': '2026-12-%02dT%02d:00:00Z' % (d, r.randint(0, 23))}))
    add_mindex(S, name, 3, docs, mappings=SM)
    names.append(name)
li = r.choice(names)
ls = r.randrange(3)
ix = S['indices'][li]
lost = sum(v['src']['amount'] for did, v in ix['live'].items() if zlib.crc32(did.encode()) % 3 == ls)
assert lost > 0
un = {'reason': 'NODE_LEFT', 'at': iso(NOW - 3 * 3600000), 'details': 'node_left [es-node-2]'}
c = [x for x in ix['copies'] if x['s'] == ls and x['p']][0]
c.update(state='UNASSIGNED', node=None, nodata=True, un=un)
S['lost'] = {'index': li, 'shard': ls, 'un': un}
open('/srv/es/report.sh', 'w').write('\n'.join([
    '#!/bin/sh',
    '# 매일 아침 12월 매출 합계를 보고서 파일에 적는다(cron). 재무팀이 이 숫자를 그대로 쓴다.',
    'OUT=/srv/es/out/report.txt',
    "curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/sales-2026.12.*/_search?size=0' -d '{\"aggs\": {\"total\": {\"sum\": {\"field\": \"amount\"}}}}' \\",
    '  | python3 -c \'import json, sys; print(int(json.load(sys.stdin)["aggregations"]["total"]["value"]))\' > "$OUT"',
]) + '\n')
open('/srv/es/incident.txt', 'w').write('\n'.join([
    '어제 저녁 es-node-2 의 디스크가 고장 나 노드를 뺐다. replica 가 없던 인덱스 하나의 샤드 하나가 사라졌고, 디스크를 교체해 내일 스냅샷에서 되살린다.',
    '오늘 아침 보고서의 12월 매출 합계가 평소보다 적었는데 스크립트는 아무 오류 없이 끝났다.',
    '요청: 데이터가 일부라도 빠져 있으면 보고서에 숫자를 적지 말고 실패(0 이 아닌 종료 코드)로 끝나게 report.sh 를 고친다. 다 있을 때는 지금처럼 합계를 적는다.',
]) + '\n')
lab('pr', {'total': total})
''')

C5a = es_check(r'''
import subprocess, os
api('POST', '/_lab/shard?state=down')
try:
    os.remove('/srv/es/out/report.txt')
except OSError:
    pass
p = subprocess.run(['sh', '/srv/es/report.sh'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=12)
if p.returncode == 0:
    sys.exit(1)
if os.path.exists('/srv/es/out/report.txt') and open('/srv/es/out/report.txt').read().strip():
    sys.exit(1)
''')
C5b = es_check(r'''
import subprocess, os
w = lab('pr')
api('POST', '/_lab/shard?state=up')
try:
    try:
        os.remove('/srv/es/out/report.txt')
    except OSError:
        pass
    p = subprocess.run(['sh', '/srv/es/report.sh'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=12)
    ok = p.returncode == 0 and open('/srv/es/out/report.txt').read().split() == [str(w['total'])]
finally:
    api('POST', '/_lab/shard?state=down')
sys.exit(0 if ok else 1)
''')

b.nt('샤드가 빠져 합계가 조용히 줄던 보고 스크립트가 실패를 드러내게 고치기',
     INTRO + '\n\n'
     '`/srv/es/incident.txt` 를 읽고 보고 스크립트 `/srv/es/report.sh` 를 고칩니다.\n\n'
     '1. 스크립트가 보내는 검색을 직접 보내 보고, 응답의 `_shards` 를 봅니다. 상태 코드는 몇인가요?\n'
     '2. 빠진 샤드가 있으면 `report.sh` 가 보고서(`/srv/es/out/report.txt`)에 숫자를 적지 않고 0 이 아닌 종료 코드로 끝나게 고칩니다.\n'
     '3. 샤드가 모두 있을 때는 지금처럼 합계 하나만 적고 0 으로 끝나야 합니다.\n\n'
     '빠진 샤드는 이 실습에서 되살리지 않습니다. 채점은 샤드가 빠진 상태와 모두 있는 상태 두 가지로 `sh /srv/es/report.sh` 를 돌려 봅니다.',
     'Elasticsearch 는 샤드 일부가 없어도 남은 샤드로 답하고 200 을 주는 것이 기본입니다. 요청마다(또는 클러스터 기본값으로) 부분 결과를 거절하게 할 수 있고, '
     '응답의 `_shards.failed` 를 직접 확인할 수도 있습니다. curl 은 `-f` 를 주면 4xx·5xx 에서 0 이 아닌 값으로 끝납니다. '
     '셸의 `> 파일` 은 명령이 실패해도 파일을 먼저 비우거나 만든다는 점도 챙기세요.',
     "cat /srv/es/incident.txt /srv/es/report.sh\n"
     "curl -s -w ' HTTP %{http_code}\\n' -H 'Content-Type: application/json' '127.0.0.1:9200/sales-2026.12.*/_search?size=0' -d '{\"aggs\": {\"total\": {\"sum\": {\"field\": \"amount\"}}}}'\n"
     "cat > /srv/es/report.sh <<'EOF'\n"
     "#!/bin/sh\n"
     "# 매일 아침 12월 매출 합계를 보고서 파일에 적는다(cron). 샤드가 하나라도 빠지면 숫자를 적지 않고 실패한다\n"
     "set -e\n"
     "OUT=/srv/es/out/report.txt\n"
     "R=$(curl -sf -H 'Content-Type: application/json' '127.0.0.1:9200/sales-2026.12.*/_search?size=0&allow_partial_search_results=false' -d '{\"aggs\": {\"total\": {\"sum\": {\"field\": \"amount\"}}}}')\n"
     "V=$(echo \"$R\" | python3 -c 'import json, sys; d = json.load(sys.stdin); assert d[\"_shards\"][\"failed\"] == 0; print(int(d[\"aggregations\"][\"total\"][\"value\"]))')\n"
     "echo \"$V\" > \"$OUT\"\n"
     "EOF\n"
     "sh /srv/es/report.sh; echo \"exit=$?\"; ls -l /srv/es/out/\n\n"
     "# 기본값(allow_partial_search_results=true)에서는 빠진 샤드를 빼고 계산한 합계가 200 으로 온다. _shards.failed 만 0 이 아니다\n"
     "# failed 와 함께 _shards.successful < _shards.total 인지도 보면 빠진 샤드를 놓치지 않는다\n"
     "# 거절하게 하면 503 이 오고 curl -f 가 실패한다. 값을 다 계산한 뒤에만 파일에 써야 '> 파일' 이 빈 보고서를 남기지 않는다",
     S5,
     [chk('샤드가 빠진 상태에서 숫자를 적지 않고 실패한다', C5a),
      chk('샤드가 모두 있을 때는 맞는 합계를 적는다', C5b)])

b.fill('느린 로그에 앱 이름을 남기는 요청 머리말',
       '여러 앱이 같은 인덱스를 검색합니다. 느린 검색 로그와 `_tasks` 출력에서 어느 앱이 보낸 요청인지 가리려면, 앱이 요청마다 아래 머리말을 붙여 보내야 합니다. 빈칸에 들어갈 머리말 이름은?',
       '2번 실습에서 앱 이름이 어느 칸에 남았는지, 그 칸이 어떤 머리말에서 왔는지 떠올려 보세요.',
       "curl -H '{0}: nightly-report' '127.0.0.1:9200/products/_search?q=name:phone'",
       ['X-Opaque-Id', 'X-Request-Id', 'X-Forwarded-For', 'User-Agent'], [0],
       'Elasticsearch 는 `X-Opaque-Id` 머리말 값을 느린 로그(`elasticsearch.slowlog.id`), `_tasks` 의 headers, 사용 중단 경고 로그에 그대로 남깁니다. '
       '`X-Request-Id` 나 `User-Agent` 는 로그 칸으로 옮겨 적지 않고, `X-Forwarded-For` 는 프록시가 붙이는 클라이언트 주소라 앱을 가리지 못합니다. '
       '값은 앱 이름처럼 몇 가지로만 두는 것이 좋습니다(요청마다 다른 값을 넣으면 로그 묶음이 쓸모없어집니다).')

b.choice('샤드 수 한도에 남은 자리 계산하기',
         '데이터 노드 3대, `cluster.max_shards_per_node` 가 100 인 클러스터에 지금 열린 샤드(primary 와 replica 를 모두 센 수)가 297 개 있습니다. '
         'primary 2, replica 1 인 새 인덱스를 만들면 어떻게 될까요?',
         '한도를 셀 때 무엇을 세는지, 노드 수가 어떻게 들어가는지 생각해 보세요.',
         ['거절된다 — replica 까지 4개를 더한 301 이 한도 300 을 넘는다',
          '만들어진다 — 한도는 primary 만 세므로 2개를 더한 299 가 한도 안이다',
          '만들어진다 — 한도는 노드마다 따로 세므로 가장 빈 노드에 자리만 있으면 된다',
          '거절된다 — 한도의 99% 를 넘는 순간부터는 새 인덱스를 아예 받지 않는다'], 0,
         '한도는 노드당 값 × 데이터 노드 수(100 × 3 = 300)이고, 열린 인덱스의 primary 와 replica 를 모두 셉니다. 새 인덱스는 2 × (1 + 1) = 4 개를 더해 301 이 되므로 '
         '`this action would add [4] shards, but this cluster currently has [297]/[300] maximum normal shards open` 처럼 거절됩니다. '
         '노드별로 따로 세지 않고 클러스터 전체 합으로 보며, 99% 같은 별도 경고 기준은 없습니다. 1번 실습처럼 한도를 올리기 전에 지워도 되는 인덱스부터 찾습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /srv/es/alert.txt /srv/es/policy.txt

# 만들어 보면 더하려는 샤드 수, 열린 샤드 수, 한도가 오류에 나온다. replica 도 세니 primary 3개면 6개다
curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/app-logs-2026.12.23 -d @/srv/es/new_index.json; echo

# docs.count 가 0 인 것만 이름을 이어 지운다
curl -s '127.0.0.1:9200/_cat/indices/tmp-*?v&h=index,pri,rep,docs.count'
curl -s -X DELETE 127.0.0.1:9200/tmp-bench,tmp-debug,tmp-loadtest-a,tmp-loadtest-b,tmp-perf-1,tmp-perf-2,tmp-sample; echo

curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/app-logs-2026.12.23 -d @/srv/es/new_index.json; echo

# 한도는 노드당 40 × 데이터 노드 3 = 120 이고 replica 도 센다. primary 3·replica 1 인 새 인덱스는 6 개를 더하므로 남은 자리보다 많다
# 한도를 올리거나 replica 를 줄이면 힙·내구성 문제를 뒤로 미룰 뿐이다. 문서 0 인 테스트 인덱스만 골라 지운다(와일드카드 삭제는 막혀 있다)''',
    2: EX + '''cat /srv/es/ticket.txt
curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/products/_settings -d '{"index.search.slowlog.threshold.query.warn": "1s"}'; echo

# 몇 초 기다린 뒤 누가 보냈는지(slowlog.id)와 걸린 시간만 본다. 1000ms 를 넘긴 줄에 되풀이해 나오는 이름이 답이다
sleep 8; grep -o 'slowlog.id":"[^"]*"\\|"\\[products[^"]*"\\|took_millis":[0-9]*' /srv/es/logs/shop-prod_index_search_slowlog.json | paste - - -

echo 'partner-feed-272f' > /root/slow_app.txt

# 느린 로그는 인덱스마다 켜는 설정이라 _all 에 걸면 다른 인덱스의 느린 요청(orders 정산 보고)까지 섞인다
# X-Opaque-Id 를 붙여 보내는 앱이면 elasticsearch.slowlog.id 칸으로 누가 보냈는지 바로 가릴 수 있다. 로그 줄 전체를 열면 source 칸에 실제 질의도 있다''',
    3: '''cat /srv/es/ticket.txt; curl -s 127.0.0.1:9200/app-logs/_mapping; echo
curl -s -X POST -H 'Content-Type: application/json' 127.0.0.1:9200/app-logs/_search -d @/srv/es/dashboard.json; echo
curl -s '127.0.0.1:9200/_nodes/stats/breaker?pretty' | grep -A6 '"fielddata"'; curl -s '127.0.0.1:9200/_cat/fielddata?v'

# text 대신 하위 필드 keyword 로 집계한다. keyword 는 문장을 쪼개지 않는다
```edit /srv/es/dashboard.json
       "terms": {
-        "field": "user",
+        "field": "user.keyword",
         "size": 5
```

```edit /srv/es/dashboard.json
       "terms": {
-        "field": "message",
+        "field": "message.keyword",
         "size": 5
```

curl -s -X POST '127.0.0.1:9200/app-logs/_cache/clear?fielddata=true'; echo
curl -s -X POST -H 'Content-Type: application/json' 127.0.0.1:9200/app-logs/_search -d @/srv/es/dashboard.json; echo
curl -s '127.0.0.1:9200/_cat/fielddata?v'

# keyword 는 디스크의 doc_values 로 집계해 문서 값 전체를 힙에 펼치지 않고(global ordinals 는 약간 쓸 수 있다), 문장을 쪼개지 않으니 '문장 그대로' 셀 수 있다
# 집계만 바꾸면 이미 올라온 user fielddata 가 힙에 그대로 남는다. _cache/clear?fielddata=true 로 내려야 breaker 사용량이 (흉내 서버에서) 0 이 된다''',
    4: '''cat /srv/es/notice.txt; python3 /srv/es/export.py 2>&1 | tail -n 1
curl -s -X POST -H 'Content-Type: application/json' '127.0.0.1:9200/orders-archive/_search?scroll=1m' -d '{"size": 1}'; echo
curl -s '127.0.0.1:9200/_nodes/stats/indices/search?pretty' | grep -E 'open_contexts|scroll_current'
curl -s -X DELETE 127.0.0.1:9200/_search/scroll/_all; echo

# 5분 이하로 줄인다
```edit /srv/es/export.py
 
-r = call('POST', '/orders-archive/_search?scroll=12h', {'size': 500, 'query': {'match_all': {}}})
+r = call('POST', '/orders-archive/_search?scroll=1m', {'size': 500, 'query': {'match_all': {}}})
 sid = r['_scroll_id']
```

# 이어 읽을 때의 값도 줄이고, 다 읽은 뒤에는 자기 scroll 을 지운다
```edit /srv/es/export.py
             n += 1
-        r = call('POST', '/_search/scroll', {'scroll': '12h', 'scroll_id': sid})
+        r = call('POST', '/_search/scroll', {'scroll': '1m', 'scroll_id': sid})
         sid = r['_scroll_id']
+call('DELETE', '/_search/scroll', {'scroll_id': sid})
 print('exported', n)
```

tail -n 3 /srv/es/export.py; python3 /srv/es/export.py
curl -s '127.0.0.1:9200/_nodes/stats/indices/search?pretty' | grep open_contexts

# 마지막 페이지(빈 hits)를 받아도 scroll 컨텍스트는 keep-alive 가 지날 때까지 남는다. 12h 로 매시 돌면 한도(500)까지 계속 쌓인다
# 남은 것은 _search/scroll/_all 로 한 번 지우고, 스크립트는 끝에 DELETE _search/scroll 로 자기 id 를 지우고 keep-alive 를 짧게 둔다''',
    5: '''cat /srv/es/incident.txt /srv/es/report.sh

# 상태 코드는 200 인데 _shards 의 failed 가 0 이 아니다
curl -s -w ' HTTP %{http_code}\\n' -H 'Content-Type: application/json' '127.0.0.1:9200/sales-2026.12.*/_search?size=0' -d '{"aggs": {"total": {"sum": {"field": "amount"}}}}'

# 빠진 샤드가 있으면 서버가 오류로 답하게 한다(allow_partial_search_results=false)
# curl 의 -f 는 오류 응답을 실패로 돌려주고, set -e 는 실패한 줄에서 스크립트를 끝낸다. 답을 받은 뒤에만 파일에 쓴다
```edit /srv/es/report.sh
-curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/sales-2026.12.*/_search?size=0' -d '{"aggs": {"total": {"sum": {"field": "amount"}}}}' \\
-  | python3 -c 'import json, sys; print(int(json.load(sys.stdin)["aggregations"]["total"]["value"]))' > "$OUT"
+set -e
+R=$(curl -sf -H 'Content-Type: application/json' '127.0.0.1:9200/sales-2026.12.*/_search?size=0&allow_partial_search_results=false' -d '{"aggs": {"total": {"sum": {"field": "amount"}}}}')
+echo "$R" | python3 -c 'import json, sys; print(int(json.load(sys.stdin)["aggregations"]["total"]["value"]))' > "$OUT"
```

sh /srv/es/report.sh; echo "exit=$?"; ls -l /srv/es/out/

# 기본값(allow_partial_search_results=true)에서는 빠진 샤드를 빼고 계산한 합계가 200 으로 온다. _shards.failed 만 0 이 아니다
# failed 와 함께 _shards.successful < _shards.total 인지도 보면 빠진 샤드를 놓치지 않는다
# 거절하게 하면 503 이 오고 curl -f 가 실패한다. 값을 다 계산한 뒤에만 파일에 써야 '> 파일' 이 빈 보고서를 남기지 않는다''',
})

if __name__ == '__main__':
    preview(b)
