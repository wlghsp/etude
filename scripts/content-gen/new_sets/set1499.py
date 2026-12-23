import sys, os, base64, gzip; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
import set1456, set1466
from set1456 import es_check, CT
# 세트 1499: Elasticsearch 단원 152(기초) 실습 — 넣고 세고 지우는 손연습 4. 1476 뒤에 둔다.
# 근거: 기초 단원 152 의 실습은 분석기(1210), 질의(1213), 집계(1214), 문서 넣고 고치기(1466), 검색 품질(1476)이다. 1466 은 "한 건씩 바르게 넣기" 라서
#   대량 적재가 일부만 실패했을 때 어떤 것만 다시 보내는지, 첫 문서가 정한 타입 때문에 뒤 문서가 거절되는 동적 매핑, 검색 건수가 10000 에서 멈추는 것,
#   다른 저장소의 버전을 그대로 쓰는 동기화, 검색에 아직 안 보이는 문서를 놓치는 _delete_by_query 같은 "많이 넣고 세고 지울 때" 의 함정이 없다.
# 샌드박스 linux: Elasticsearch 는 없다. 흉내 서버는 set1466.py 의 SERVER(set1456 ESOPS + 1466 문서 저장소 확장)를 그대로 쓰고, 이 원본 안에서
#   한 겹 더 감싼다(EXT9): 검색 응답의 hits.total 을 기본 10000 에서 끊기(track_total_hits·rest_total_hits_as_int), 외부 버전(version_type=external·external_gte,
#   _bulk 동작 줄의 version 포함), _delete_by_query(refresh 된 문서만 보고, 그 뒤 바뀐 문서는 version_conflicts, conflicts=proceed).
#   _bulk 동작 줄의 version 을 dwrite 로 넘기려고 1466 SERVER 문자열의 한 줄을 이 원본 안에서 바꿔 쓴다(공유 파일·1456·1466 원본은 고치지 않았다).
#   응답 꼴은 ES 8.15 를 따른다(공백 없는 JSON). 채점은 /_lab/state(흉내 전용)와 실제 API 호출로 결과 상태를 본다.
# 비교한 세트: 112:12(_bulk 형식 만들기 — 명령 적기), 1115:1·2(_bulk 응답 파일에서 실패만 뽑기·429 재전송 요청 만들기 — 출력 파일 읽기),
#   1466:1(strict 로 오타 필드 거절), 1466:2(if_seq_no 조건부 쓰기), 1466:4(줄 형식이 깨진 _bulk), 1466:5(refresh=wait_for), 1466:6(문자열 숫자가 text 로 굳은 매핑을 reindex 로),
#   1213:5·6(max_result_window 와 search_after), 1210:5·6(keyword 집계·text 집계 오류), 62:12(색인 직후 검색 안 잡힘 — 개념).
#   겹치지 않는 각도: 살아 있는 서버에 _bulk 를 보내 429 항목만 다시 보내고 400 항목은 따로 적기(성공한 문서는 다시 안 보냄 = _version 1),
#   첫 문서의 숫자·날짜 모양 값이 타입을 정해 뒤 문서가 거절되는 동적 매핑을 인덱스를 먼저 만들어 막기(필요한 필드만 적고 나머지는 자동),
#   hits.total 이 10000·gte 에서 멈춘 보고 스크립트 고치기, 외부 버전으로 순서가 뒤섞인 변경 피드를 반영해 _version 을 원본 버전과 맞추기,
#   refresh 가 꺼진 인덱스에서 _delete_by_query 가 놓친 문서까지 지우기. 퀴즈는 external 과 같은 버전, conflicts=proceed.

# ======================================================================= 흉내 서버 확장(1466 SERVER 의 서버 시작 앞에 넣는다)
EXT9 = r'''
# ---------------------------------------------------------------- 1499 확장: hits.total 상한, 외부 버전, _delete_by_query
PARAMS['doc'] = set(PARAMS['doc']) | {'version', 'version_type'}
PARAMS['dbq'] = {'refresh', 'conflicts', 'wait_for_completion', 'slices', 'scroll_size', 'max_docs', 'q', 'timeout', 'requests_per_second', 'scroll',
                 'expand_wildcards', 'ignore_unavailable', 'allow_no_indices', 'routing', 'df', 'default_operator', 'analyzer', 'lenient', 'analyze_wildcard',
                 'search_timeout', 'search_type', 'sort', 'stats', 'terminate_after', 'preference', 'wait_for_active_shards'}


def tbool(v):
    return v in (True, 'true', '')


_ods9 = dsearch


def dsearch(names, body, qs, count_only):
    res = _ods9(names, body, qs, count_only)
    if count_only:
        return res
    body = body if isinstance(body, dict) else {}
    if 'track_total_hits' in qs:
        tth = qs['track_total_hits'][0]
    else:
        tth = body.get('track_total_hits')
    asint = 'rest_total_hits_as_int' in qs and tbool(qs['rest_total_hits_as_int'][0])
    tot = res['hits']['total']['value']
    if tth is None:
        lim = None if asint else 10000
    elif tbool(tth):
        lim = None
    elif tth in (False, 'false'):
        lim = False
    else:
        try:
            lim = int(tth)
        except (TypeError, ValueError):
            raise E(400, 'illegal_argument_exception', 'Failed to parse int parameter [track_total_hits] with value [%s]' % tth)
        if lim < -1:
            raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: [track_total_hits] parameter must be positive or equals to -1, got %d;' % lim)
        if lim == -1:
            lim = False
    if asint and lim is not None:
        raise E(400, 'illegal_argument_exception', '[rest_total_hits_as_int] cannot be used if the tracking of total hits is not accurate, got %s' % tth)
    if lim is False:
        del res['hits']['total']
    elif lim is not None and tot > lim:
        res['hits']['total'] = {"value": lim, "relation": "gte"}
    if asint:
        res['hits']['total'] = res['hits']['total']['value']
    if not res['hits']['hits']:
        res['hits']['max_score'] = None
    if tbool(qs['version'][0] if 'version' in qs else body.get('version', False)):
        for h in res['hits']['hits']:
            ix = S['indices'][h['_index']]
            sv = ix.get('snapver', {}).get(h['_id'])
            cur = ix['live'].get(h['_id'])
            if sv is None and cur is not None and cur['src'] == ix['snap'].get(h['_id']):
                sv = cur['ver']
            if sv is not None:
                h['_version'] = sv
    return res


_odr9 = drefresh


def drefresh(ix, b=None):
    # 검색 hit 의 _version 은 refresh 때 보이게 된 모습의 버전이다
    old = ix.get('snapver', {})
    _odr9(ix, b)
    ix['snapver'] = dict((k, d['ver'] if d['src'] == ix['snap'].get(k) else old.get(k)) for k, d in ix['live'].items() if k in ix['snap'])


_odw9 = dwrite


def qv(qs, k):
    v = qs.get(k)
    return v[0] if isinstance(v, list) else v


def dwrite(target, doc, did, op, qs, pipeline=None, hist=True):
    v, vt = qv(qs, 'version'), qv(qs, 'version_type')
    if v is None and vt is None:
        return _odw9(target, doc, did, op, qs, pipeline, hist)
    if vt not in (None, 'internal', 'external', 'external_gte'):
        raise E(400, 'illegal_argument_exception', 'No version type match [%s]' % vt)
    if vt in (None, 'internal'):
        if v is None:
            return _odw9(target, doc, did, op, dict((k, x) for k, x in qs.items() if k != 'version_type'), pipeline, hist)
        raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: internal versioning can not be used for optimistic concurrency control. '
                'Please use `if_seq_no` and `if_primary_term` instead;')
    if v is None:
        raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: illegal version value [-3] for version type [%s];' % vt.upper())
    try:
        v = int(v)
    except (TypeError, ValueError):
        raise E(400, 'illegal_argument_exception', 'Failed to parse long parameter [version] with value [%s]' % v)
    if v < 0:
        raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: illegal version value [%d] for version type [%s];' % (v, vt.upper()))
    if did is None:
        raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: an id must be provided if version type or value are set;')
    if qv(qs, 'if_seq_no') is not None or qv(qs, 'if_primary_term') is not None:
        raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: compare and write operations can not use versioning;')
    name = write_target(target, auto=False) if (target in S['indices'] or alias_members(target)) else None
    if name:
        ix = S['indices'][name]
        cur = ix['live'].get(did)
        if cur is not None:
            if vt == 'external' and v <= cur['ver']:
                S['hist'].append({'type': 'conflict', 'index': name, 'id': did, 't': now(), 'ext': v})
                raise vconf(ix, name, did, 'current version [%d] is higher or equal to the one provided [%d]' % (cur['ver'], v))
            if vt == 'external_gte' and v < cur['ver']:
                S['hist'].append({'type': 'conflict', 'index': name, 'id': did, 't': now(), 'ext': v})
                raise vconf(ix, name, did, 'current version [%d] is higher than the one provided [%d]' % (cur['ver'], v))
    q2 = dict((k, x) for k, x in qs.items() if k not in ('version', 'version_type'))
    h0 = len(S['hist'])
    st, res = _odw9(target, doc, did, op, q2, pipeline, hist)
    if res.get('result') in ('created', 'updated'):
        ix = S['indices'][res['_index']]
        ix['live'][res['_id']]['ver'] = v
        res['_version'] = v
        for h in S['hist'][h0:]:
            if h.get('type') == 'dwrite':
                h['ext'] = v
    return st, res


# ---------------------------------------------------------------- _delete_by_query: refresh 된 모습(snap)에서 고르고, 그 뒤 바뀐 문서는 충돌
def dbq(names, body, qs):
    body = body if isinstance(body, dict) else {}
    for k in body:
        if k not in ('query', 'max_docs', 'conflicts', 'slice'):
            raise qerr('Unknown key for a START_OBJECT in [%s].' % k)
    conf = qs.get('conflicts', [body.get('conflicts', 'abort')])[0]
    if conf not in ('abort', 'proceed'):
        raise E(400, 'illegal_argument_exception', 'conflicts may only be "proceed" or "abort" but was [%s]' % conf)
    if qs.get('wait_for_completion', ['true'])[0] == 'false':
        raise E(400, 'illegal_argument_exception', '[lab] 이 흉내 서버의 _delete_by_query 는 끝날 때까지 기다리는 방식만 지원합니다')
    if 'q' in qs:
        q = qstring(qs['q'][0])
    else:
        q = body.get('query', {'match_all': {}})
    hs = hits_of(names, q)
    mx = qs.get('max_docs', [body.get('max_docs')])[0]
    if mx is not None:
        hs = hs[:int(mx)]
    t0 = now()
    deleted, vc, fails = 0, 0, []
    for n, did, src in hs:
        ix = S['indices'][n]
        blocks(n, ix)
        cur = ix['live'].get(did)
        if cur is None or cur['src'] != src:
            vc += 1
            if conf != 'proceed':
                why = 'document already deleted' if cur is None else 'required seqNo [%d], primary term [1]. current document has seqNo [%d] and primary term [1]' % (max(0, cur['seq'] - 1), cur['seq'])
                fails.append({"index": n, "id": did, "cause": {"type": "version_conflict_engine_exception", "reason": "[%s]: version conflict, %s" % (did, why),
                                                                "index_uuid": ix['uuid'], "shard": "0", "index": n}, "status": 409})
                break
            continue
        ddelete(n, did, {})
        deleted += 1
    S['hist'].append({'type': 'dbq', 'indices': names, 'deleted': deleted, 'conflicts': vc, 't': now(), 'q': q})
    res = {"took": max(1, now() - t0), "timed_out": False, "total": len(hs), "deleted": deleted, "batches": 1, "version_conflicts": vc, "noops": 0,
           "retries": {"bulk": 0, "search": 0}, "throttled_millis": 0, "requests_per_second": -1.0, "throttled_until_millis": 0, "failures": fails}
    return (409 if fails else 200), res


H9B = H


class H9(H9B):
    def route_locked(self, parts, qs, raw, body, path, m, P, need, nd):
        if len(parts) == 2 and parts[1] == '_delete_by_query' and not parts[0].startswith('_'):
            P('dbq')
            need('POST')
            names = resolve(parts[0])
            if not names or not all(S['indices'][n].get('dstore') for n in names):
                raise E(404, 'index_not_found_exception', 'no such index [%s]' % parts[0], index=parts[0],
                        **{"resource.type": "index_or_alias", "resource.id": parts[0], "index_uuid": "_na_"})
            st, res = dbq(names, body, qs)
            self.after_write(names, qs)
            return st, res
        return H9B.route_locked(self, parts, qs, raw, body, path, m, P, need, nd)


H = H9
'''

MARK = 'ThreadingHTTPServer.allow_reuse_address = True'
BMQ = "mq = {k: [str(meta[k])] for k in ('if_seq_no', 'if_primary_term') if k in meta}"
assert set1466.SERVER.count(MARK) == 1 and set1466.SERVER.count(BMQ) == 1
SERVER = set1466.SERVER.replace(BMQ, "mq = {k: [str(meta[k])] for k in ('if_seq_no', 'if_primary_term', 'version', 'version_type') if k in meta}")
SERVER = SERVER.replace(MARK, EXT9 + '\n\n' + MARK)
START = set1456.START.replace(repr(set1456.ESOPS), repr(SERVER))
assert START != set1456.START


def es_setup(code):
    prog = set1456.BUILD + set1466.DBUILD + "shutil.rmtree('/srv/es', ignore_errors=True); os.makedirs('/srv/es')\n" + code + START
    z = base64.b64encode(gzip.compress(prog.encode(), 9, mtime=0)).decode()
    return (f"rm -rf /tmp/*.txt /tmp/*.json /tmp/*.sh /tmp/*.ndjson /tmp/*.py /var/tmp/.lab_* /var/tmp/.es_ops.json; echo {z} | base64 -d | gunzip > /var/tmp/.lab_setup.py "
            "&& python3 /var/tmp/.lab_setup.py; rc=$?; rm -f /var/tmp/.lab_setup.py; exit $rc")


INTRO = ('이 실습 환경의 `127.0.0.1:9200` 은 Elasticsearch 8 흉내 서버입니다(노드 하나). 문서 내용·`_version`·`_seq_no` 를 기억하고, refresh 전에는 검색에 안 보이는 것까지 '
         '진짜처럼 동작하며, 응답 꼴과 오류(type·상태 코드)도 같습니다. 본문을 보낼 때는 `-H \'Content-Type: application/json\'` 을 붙입니다(빼면 406). '
         '질의는 match_all·term·terms·match·range·exists·ids·bool 과 sum·avg·min·max·value_count·terms 집계만 알고, 점수는 계산하지 않습니다. script 는 실행하지 않습니다.')

DOCS = [{"title": "Elasticsearch: Bulk API (response, errors)", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/docs-bulk.html"},
        {"title": "Elasticsearch: Dynamic field mapping (date detection)", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/dynamic-field-mapping.html"},
        {"title": "Elasticsearch: Search API (track_total_hits)", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/search-search.html"},
        {"title": "Elasticsearch: Count API", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/search-count.html"},
        {"title": "Elasticsearch: Index API (versioning, version_type)", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/docs-index_.html"},
        {"title": "Elasticsearch: Delete by query API", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/docs-delete-by-query.html"}]

b = SetBuilder(1499, 'Elasticsearch 기초 손연습 4: _bulk 부분 실패 다시 보내기, 첫 문서가 정한 타입, 10000 에서 멈춘 건수, 외부 버전 동기화, refresh 안 된 문서와 _delete_by_query',
               '문서를 기억하는 Elasticsearch 흉내 서버에 많이 넣고, 세고, 지웁니다. `_bulk` 응답에서 429 항목만 다시 보내고 400 항목은 따로 적기, '
               '첫 문서의 값 모양이 정한 타입 때문에 거절되는 문서를 인덱스를 먼저 만들어 막기, `hits.total` 이 10000 에서 멈춘 보고 스크립트 고치기, '
               '순서가 뒤섞인 변경 피드를 외부 버전으로 반영하기, refresh 가 꺼진 인덱스에서 `_delete_by_query` 가 놓친 문서까지 지우기를 합니다.',
               'linux', 'Elasticsearch', 152, 129, '📦', DOCS, 1499)
b.use_case = '배치로 문서를 대량 적재·동기화·정리할 때, 일부 실패나 숫자 착시로 데이터가 빠지거나 겹치지 않게 Elasticsearch 응답을 읽고 바로잡을 수 있어요.'

# ---------- 1. _bulk 부분 실패: 429 만 다시, 400 은 따로 적기
S1 = es_setup(r'''
S = new_state('shop-dev')
single(S)
OM = {'dynamic': 'strict', 'properties': {'order_id': {'type': 'keyword'}, 'customer': {'type': 'keyword'}, 'amount': {'type': 'long'},
                                          'status': {'type': 'keyword'}, 'created': {'type': 'date'}}}
ix = add_dindex(S, 'orders', 'es-node-1', [], mappings=OM)
n = r.randint(52, 64)
ids = ['A%06d' % x for x in r.sample(range(100000, 999999), n)]
cap = r.randint(18, 22)
# 400 이 날 문서: 앞쪽(처음 보낼 때 바로 400)과 뒤쪽(처음엔 429 에 묻혀 있다가 다시 보낼 때 400) 모두에 둔다
early = r.sample(range(2, cap - 2), 2)
late = r.sample(range(cap + 4, n - 2), r.randint(1, 2))
bad = set(early + late)
lines, good, badids = [], {}, []
for i, did in enumerate(ids):
    src = {'order_id': did, 'customer': 'c%04d' % r.randint(1, 900), 'amount': r.randint(5, 400) * 100, 'status': r.choice(['paid', 'shipped', 'delivered']),
           'created': '2026-12-%02dT%02d:%02d:00Z' % (r.randint(1, 16), r.randint(0, 23), r.randint(0, 59))}
    if i in bad:
        k = r.choice(['amount', 'created'])
        src[k] = r.choice(['12,000원', 'N/A', '-']) if k == 'amount' else r.choice(['어제 오후', 'unknown', '16/12 09:30'])
        badids.append(did)
    else:
        good[did] = src
    lines.append(json.dumps({'index': {'_index': 'orders', '_id': did}}))
    lines.append(json.dumps(src, ensure_ascii=False))
open('/srv/es/orders.ndjson', 'w').write('\n'.join(lines) + '\n')
S['lab_reject'] = {'index': 'orders', 'cap': cap, 'rate': 0}
lab('blk', {'good': good, 'bad': badids})
''')

C1a = es_check(r'''
w = lab('blk')
live = state()['indices']['orders']['live']
if set(live) != set(w['good']):
    sys.exit(1)
for did, src in w['good'].items():
    if live[did]['src'] != src or live[did]['ver'] != 1:
        sys.exit(1)      # 이미 들어간 문서를 다시 보내면 _version 이 오른다
''')
C1b = es_check(r'''
w = lab('blk')
try:
    got = [x.strip() for x in open('/srv/es/rejected.txt').read().splitlines() if x.strip()]
except OSError:
    sys.exit(1)
if len(got) != len(set(got)) or set(got) != set(w['bad']):
    sys.exit(1)
''')

b.nt('_bulk 응답에서 429 항목만 다시 보내고 400 항목은 따로 적기',
     INTRO + '\n\n'
     '주문 `/srv/es/orders.ndjson`(`_bulk` 형식, 동작 줄에 인덱스와 `_id` 가 있음)을 `orders` 인덱스에 넣습니다. 이 서버는 쓰기 큐가 작아서, '
     '요청 하나에 항목이 많으면 뒤쪽 항목을 **429**(큐가 꽉 참)로 돌려보냅니다. 또 파일에는 값이 매핑과 맞지 않아 **400** 으로 거절되는 주문이 섞여 있습니다.\n\n'
     '- 429 로 돌아온 항목은 성공할 때까지 **그 항목만** 다시 보냅니다. 이미 들어간 주문을 다시 보내지 않습니다.\n'
     '- 400 으로 거절된 주문은 다시 보내지 않고, 그 `_id` 를 `/srv/es/rejected.txt` 에 한 줄에 하나씩 적습니다(담당자가 원본을 고칩니다).\n\n'
     '끝 상태: 거절된 주문을 뺀 모든 주문이 `orders` 에 한 번씩 들어 있고, `rejected.txt` 에 거절된 주문만 있어야 합니다.',
     '`_bulk` 는 전체가 HTTP 200 이어도 항목별로 실패할 수 있습니다. 응답 최상위 `errors`, 그리고 `items` 의 순서는 보낸 동작 순서와 같고 항목마다 `status` 가 있습니다. 429 는 다시 보내면 되는 실패이고 400 은 같은 문서를 다시 보내도 또 실패합니다. 다시 보낸 묶음에서도 429 가 나올 수 있습니다. 목록에 넣기는 `목록.append(값)` 입니다.',
     "python3 - <<'EOF'\n"
     "import json, time, urllib.request\n"
     "ls = open('/srv/es/orders.ndjson').read().splitlines()\n"
     "pairs = [(ls[i], ls[i + 1]) for i in range(0, len(ls), 2)]\n"
     "bad = []\n"
     "while pairs:\n"
     "    body = ''.join(a + '\\n' + b + '\\n' for a, b in pairs).encode()\n"
     "    req = urllib.request.Request('http://127.0.0.1:9200/_bulk', body, {'Content-Type': 'application/x-ndjson'})\n"
     "    res = json.load(urllib.request.urlopen(req))\n"
     "    retry = []\n"
     "    for p, it in zip(pairs, res['items']):\n"
     "        r = list(it.values())[0]\n"
     "        if r['status'] == 429:\n"
     "            retry.append(p)\n"
     "        elif r['status'] >= 400:\n"
     "            bad.append(r['_id'])\n"
     "    print(len(pairs), 'sent,', len(retry), 'retry,', len(bad), 'rejected so far')\n"
     "    pairs = retry\n"
     "    if pairs:\n"
     "        time.sleep(1)\n"
     "open('/srv/es/rejected.txt', 'w').write(''.join(x + '\\n' for x in bad))\n"
     "EOF\n"
     "cat /srv/es/rejected.txt\n\n"
     "# 파일 전체를 다시 보내면 이미 들어간 주문이 또 쓰여 _version 이 오른다(index 동작은 덮어쓴다). 429 항목만 골라 다시 보낸다\n"
     "# 400 은 문서 자체의 문제라 몇 번을 보내도 같다. 처음엔 429 에 가려져 있다가 다시 보낼 때 400 이 드러나는 것도 있다",
     S1,
     [chk('거절된 주문 말고는 모두 한 번씩만 들어갔다', C1a),
      chk('거절된 주문 목록 파일이 맞다', C1b)])

# ---------- 2. 첫 문서가 정한 타입: 숫자로 시작한 code, 날짜로 보인 ref
S2 = es_setup(r'''
S = new_state('app-dev')
single(S)
svcs = ['cart', 'payment', 'search', 'auth', 'catalog']
n = r.randint(26, 34)
docs = {}
nbad_code = 0
for i in range(n):
    did = 'ev-%05d' % (1000 + i)
    t = '2026-12-16T%02d:%02d:%02dZ' % (9 + i // 12, (i * 5) % 60, r.randint(0, 59))
    d = {'ts': t, 'service': r.choice(svcs), 'level': r.choice(['info', 'warn', 'error']), 'duration_ms': r.randint(3, 2400)}
    # 첫 문서: code 는 숫자, ref 는 날짜 모양. 뒤로 가면 글자 code·주문번호 ref 가 섞인다
    if i < 3 or r.random() < 0.5:
        d['code'] = r.choice([200, 201, 404, 500, 503])
    else:
        d['code'] = r.choice(['E-1023', 'DB-TIMEOUT', 'E-2001', 'AUTH-401'])
    if i == 0 or r.random() < 0.4:
        d['ref'] = '2026-12-%02d' % r.randint(1, 16)
    else:
        d['ref'] = r.choice(['PO-%04d' % r.randint(1000, 9999), 'batch-%d' % r.randint(1, 40)])
    docs[did] = d
# 글자 code·글자 ref 가 적어도 하나씩 있게
ks = sorted(docs)
docs[ks[-1]]['code'] = 'E-1023'
docs[ks[-2]]['ref'] = 'PO-%04d' % r.randint(1000, 9999)
lines = []
for did in ks:
    lines.append(json.dumps({'index': {'_index': 'app-events', '_id': did}}))
    lines.append(json.dumps(docs[did]))
open('/srv/es/events.ndjson', 'w').write('\n'.join(lines) + '\n')
lab('dyn', {'docs': docs})
''')

C2a = es_check(r'''
w = lab('dyn')
ix = state()['indices'].get('app-events')
if not ix or {k: v['src'] for k, v in ix['live'].items()} != w['docs']:
    sys.exit(1)
''')
C2b = es_check(r'''
ix = state()['indices'].get('app-events')
if not ix:
    sys.exit(1)
mp = ix['mappings']
if str(mp.get('dynamic', 'true')).lower() in ('false', 'strict', 'runtime'):
    sys.exit(1)
P = mp.get('properties', {})
NUM = {'long', 'integer', 'short', 'double', 'float', 'half_float', 'scaled_float'}
def t(f):
    return (P.get(f) or {}).get('type', 'object' if 'properties' in (P.get(f) or {}) else None)
if t('ts') != 'date' or t('duration_ms') not in NUM:
    sys.exit(1)
if t('code') not in ('keyword', 'text') or t('ref') not in ('keyword', 'text'):
    sys.exit(1)
for f in ('service', 'level'):
    if f not in P:
        sys.exit(1)
''')

b.nt('첫 문서가 정한 타입 때문에 거절되는 로그를 인덱스를 먼저 만들어 받기',
     INTRO + '\n\n'
     '앱 로그 `/srv/es/events.ndjson`(`_bulk` 형식)을 아직 없는 `app-events` 인덱스에 넣으려 합니다. 그냥 보내면 인덱스가 자동으로 만들어지면서 '
     '**첫 문서의 값 모양**으로 필드 타입이 정해지고, 뒤쪽 문서 일부가 거절됩니다. 먼저 한 번 보내 보고 어떤 필드가 왜 거절되는지 읽어 보세요.\n\n'
     '고칠 것:\n'
     '- 파일의 **모든** 로그가 그대로(값을 바꾸지 않고) `app-events` 에 들어가야 합니다.\n'
     '- `ts` 는 날짜로 범위 검색이 되고, `duration_ms` 는 숫자로 평균을 낼 수 있어야 합니다.\n'
     '- 로그에는 날마다 새 필드가 붙습니다. 문제가 된 필드만 정하고, **나머지 필드는 지금처럼 자동 매핑**에 맡깁니다(모르는 필드를 거절·무시하게 만들지 않습니다).\n\n'
     '잘못 만들어진 인덱스는 지우고 다시 만들어도 됩니다.',
     '거절 응답 항목의 `error.reason` 에 필드 이름과 그 필드의 현재 타입이 나옵니다. 숫자로 시작한 필드는 숫자 타입이 되고, '
     '`2026-12-01` 같은 글자는 날짜 감지에 걸려 date 가 됩니다. 이미 정해진 필드 타입은 바꿀 수 없으니, 문서를 넣기 **전에** 인덱스를 만들며 그 필드의 타입을 정합니다.',
     "curl -s -H 'Content-Type: application/x-ndjson' -X POST 127.0.0.1:9200/_bulk --data-binary @/srv/es/events.ndjson \\\n"
     "  | python3 -c 'import json, sys; [print(v[\"_id\"], v[\"error\"][\"reason\"]) for it in json.load(sys.stdin)[\"items\"] for v in it.values() if \"error\" in v]' | head\n"
     "curl -s '127.0.0.1:9200/app-events/_mapping?pretty' | grep -B1 -A1 '\"type\"' | head -30\n"
     "curl -s -X DELETE 127.0.0.1:9200/app-events; echo\n"
     "curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/app-events -d '{\"mappings\": {\"properties\": {"
     "\"ts\": {\"type\": \"date\"}, \"duration_ms\": {\"type\": \"long\"}, \"code\": {\"type\": \"keyword\"}, \"ref\": {\"type\": \"keyword\"}}}}'; echo\n"
     "curl -s -H 'Content-Type: application/x-ndjson' -X POST '127.0.0.1:9200/_bulk?refresh=true' --data-binary @/srv/es/events.ndjson | grep -o '\"errors\":[a-z]*'\n"
     "curl -s 127.0.0.1:9200/app-events/_count; echo\n\n"
     "# 동적 매핑은 첫 값만 보고 정한다: 200 → long 이라 뒤의 \"E-1023\" 이 거절되고, \"2026-12-01\" → date 라 뒤의 \"PO-1234\" 가 거절된다\n"
     "# date_detection 을 꺼도 ref 는 풀리지만 ts 까지 글자가 되니 ts 는 date 로 따로 적어야 한다. dynamic 은 그대로 두어 새 필드는 자동으로 받는다",
     S2,
     [chk('파일의 로그가 모두 값 그대로 들어갔다', C2a),
      chk('필드 타입이 값에 맞게 잡혔고 새 필드는 자동으로 받는다', C2b)])

# ---------- 3. hits.total 이 10000 에서 멈춘 보고 스크립트
S3 = es_setup(r'''
S = new_state('shop-dev')
single(S)
ST = ['paid', 'shipped', 'cancelled', 'refunded']
cnt = {'paid': r.randint(10300, 10900), 'shipped': r.randint(1200, 2600), 'cancelled': r.randint(300, 900), 'refunded': r.randint(40, 160)}
docs = []
k = 0
for s in ST:
    for _ in range(cnt[s]):
        k += 1
        docs.append(('o%06d' % k, {'status': s, 'amount': r.randint(5, 400) * 100}))
r.shuffle(docs)
add_dindex(S, 'orders-2026.12', 'es-node-1', docs, mappings={'properties': {'status': {'type': 'keyword'}, 'amount': {'type': 'long'}}})
open('/srv/es/daily_report.sh', 'w').write("""#!/bin/sh
# 사용법: daily_report.sh 상태 [상태...]  → 상태마다 "상태 건수" 한 줄
for S in "$@"; do
  N=$(curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/orders-2026.12/_search' \\
      -d "{\\"size\\": 0, \\"query\\": {\\"term\\": {\\"status\\": \\"$S\\"}}}" \\
      | python3 -c 'import json, sys; print(json.load(sys.stdin)["hits"]["total"]["value"])')
  echo "$S $N"
done
""")
os.chmod('/srv/es/daily_report.sh', 0o755)
lab('tth', {'st': ST})
''')

C3a = es_check(r'''
import subprocess, random
w = lab('tth')
ix = 'orders-2026.12'
rr = random.Random()
add = {'paid': rr.randint(3, 40), rr.choice(['cancelled', 'refunded']): rr.randint(3, 40)}
ids = []
nd = ''
for s, k in add.items():
    for _ in range(k):
        did = 'chk-%d' % rr.randint(10 ** 9, 10 ** 10)
        ids.append(did)
        nd += json.dumps({'index': {'_index': ix, '_id': did}}) + '\n' + json.dumps({'status': s, 'amount': 100}) + '\n'
ok = False
try:
    api('POST', '/_bulk?refresh=true', nd, nd=True)
    snap = state()['indices'][ix]['snap']
    want = {s: sum(1 for d in snap.values() if d.get('status') == s) for s in add}
    out = subprocess.run(['sh', '/srv/es/daily_report.sh'] + list(add), capture_output=True, text=True, timeout=12).stdout
    got = dict(l.split()[:2] for l in out.splitlines() if len(l.split()) >= 2)
    ok = all(got.get(s) == str(want[s]) for s in add)
finally:
    nd = ''.join(json.dumps({'delete': {'_index': ix, '_id': d}}) + '\n' for d in ids)
    api('POST', '/_bulk?refresh=true', nd, nd=True)
sys.exit(0 if ok else 1)
''')

b.nt('10000 에서 멈춘 검색 건수로 쓴 보고 스크립트 고치기',
     INTRO + '\n\n'
     '매일 아침 `/srv/es/daily_report.sh paid shipped ...` 로 `orders-2026.12` 인덱스의 상태별 주문 건수를 보고합니다. 그런데 주문이 많은 `paid` 는 며칠째 '
     '**딱 10000** 으로 나옵니다. 다른 상태는 맞게 나옵니다.\n\n'
     '스크립트를 직접 돌리고 응답 전체를 보아 원인을 찾은 뒤, 어떤 상태든 **정확한 건수**를 내도록 `/srv/es/daily_report.sh` 를 고치세요. '
     '출력 꼴(`상태 건수` 한 줄씩)과 인자 쓰는 법은 그대로 둡니다. 채점은 주문을 몇 건 더 넣은 뒤 스크립트를 다시 돌려 봅니다.',
     '`hits.total` 은 값만 있는 게 아니라 그 값이 정확한지 알려 주는 짝 필드가 있습니다. 검색은 기본으로 일정 건수까지만 세고 멈춥니다. '
     '검색 본문에 끝까지 세게 하는 옵션을 주거나, 건수만 돌려주는 다른 API 를 쓸 수 있습니다.',
     "curl -s -H 'Content-Type: application/json' 127.0.0.1:9200/orders-2026.12/_search -d '{\"size\": 0, \"query\": {\"term\": {\"status\": \"paid\"}}}'; echo\n"
     "sed -i 's/{\\\\\"size\\\\\": 0, /{\\\\\"size\\\\\": 0, \\\\\"track_total_hits\\\\\": true, /' /srv/es/daily_report.sh\n"
     "grep track_total_hits /srv/es/daily_report.sh\n"
     "sh /srv/es/daily_report.sh paid shipped cancelled refunded\n\n"
     "# 검색은 기본으로 10000 건까지만 세고 \"relation\":\"gte\" 를 붙인다(그 이상이라는 뜻). track_total_hits: true 를 주면 끝까지 센다\n"
     "# 건수만 필요하면 _count(같은 query 본문)가 처음부터 정확한 수를 준다. 목록이 아니라 숫자만 쓰는 보고에는 그쪽이 맞다",
     S3,
     [chk('주문을 더 넣어도 스크립트가 상태별 정확한 건수를 낸다', C3a)])

# ---------- 4. 외부 버전으로 순서가 뒤섞인 변경 피드 반영
S4 = es_setup(r'''
import copy
S = new_state('catalog-dev')
single(S)
names = ['desk lamp', 'usb-c hub', 'laptop stand', 'office chair', 'monitor arm', 'webcam', 'mouse pad', 'keyboard', 'headset', 'cable tray']
r.shuffle(names)
docs, cur = [], {}
for i in range(6):
    pid = 'p-%04d' % r.randint(1000, 9999)
    v = r.randint(3, 9)
    src = {'sku': pid, 'name': names[i], 'price': r.randint(10, 300) * 100, 'stock': r.randint(0, 80), 'db_version': v}
    docs.append((pid, src))
    cur[pid] = (v, src)
ix = add_dindex(S, 'products', 'es-node-1', docs, mappings={'properties': {'sku': {'type': 'keyword'}, 'name': TK, 'price': {'type': 'long'}, 'stock': {'type': 'integer'},
                                                                          'db_version': {'type': 'long'}}})
for pid, (v, src) in cur.items():
    ix['live'][pid]['ver'] = v
feed = []
want = {pid: (v, src) for pid, (v, src) in cur.items()}
pids = list(cur)
# 이미 있는 상품: 더 새 버전 1~3개 + 이미 반영된 옛 버전 1개
for pid in pids:
    v0, s0 = cur[pid]
    vs = sorted(r.sample(range(v0 + 1, v0 + 8), r.randint(1, 3)))
    if r.random() < 0.3:
        vs = []
    for v in vs:
        s = dict(s0, price=r.randint(10, 300) * 100, stock=r.randint(0, 80), db_version=v)
        feed.append((pid, v, s))
        if v > want[pid][0]:
            want[pid] = (v, s)
    ov = r.randint(1, v0)
    feed.append((pid, ov, dict(s0, price=r.randint(10, 300) * 100, db_version=ov)))
# 새 상품 둘: 버전 두 개씩
for i in range(6, 8):
    pid = 'p-%04d' % r.randint(1000, 9999)
    a = r.randint(1, 3)
    for v in (a, a + r.randint(1, 4)):
        s = {'sku': pid, 'name': names[i], 'price': r.randint(10, 300) * 100, 'stock': r.randint(0, 80), 'db_version': v}
        feed.append((pid, v, s))
        if pid not in want or v > want[pid][0]:
            want[pid] = (v, s)
# 같은 상품 안에서 새 버전이 옛 버전보다 먼저 오는 줄이 반드시 있게 섞는다
while True:
    r.shuffle(feed)
    seen, inv = {}, False
    for pid, v, s in feed:
        if pid in seen and seen[pid] > v and v > cur.get(pid, (0,))[0]:
            inv = True
        seen[pid] = max(seen.get(pid, 0), v)
    if inv:
        break
open('/srv/es/changes.ndjson', 'w').write(''.join(json.dumps({'id': pid, 'version': v, 'doc': s}) + '\n' for pid, v, s in feed))
lab('ext', {'want': {pid: [v, s] for pid, (v, s) in want.items()}})
''')

C4a = es_check(r'''
w = lab('ext')
live = state()['indices']['products']['live']
if set(live) != set(w['want']):
    sys.exit(1)
for pid, (v, s) in w['want'].items():
    if live[pid]['src'] != s:
        sys.exit(1)
''')
C4b = es_check(r'''
w = lab('ext')
live = state()['indices']['products']['live']
for pid, (v, s) in w['want'].items():
    if pid not in live or live[pid]['ver'] != v:
        sys.exit(1)
''')

b.nt('순서가 뒤섞인 변경 피드를 외부 버전으로 반영하기',
     INTRO + '\n\n'
     '상품 DB 의 변경 피드 `/srv/es/changes.ndjson` 을 `products` 인덱스에 반영합니다. 한 줄이 `{"id": 상품ID, "version": DB 버전, "doc": 문서 전체}` 입니다. '
     '피드는 여러 서버에서 모여 **순서가 뒤섞여** 있고, 이미 반영된 옛 버전도 섞여 있습니다.\n\n'
     '지금 `products` 문서의 `_version` 은 DB 버전과 같게 맞춰져 있습니다(다른 동기화 작업자도 이 값을 기준으로 씁니다). 피드를 반영한 뒤에도:\n\n'
     '- 상품마다 **가장 높은 DB 버전**의 문서가 남아야 합니다(더 낮은 버전이 나중에 와도 덮지 않습니다).\n'
     '- 문서의 `_version` 이 그 DB 버전과 **같아야** 합니다.\n\n'
     '옛 버전을 걸러 내는 판단은 Elasticsearch 가 쓰기 요청에서 직접 하게 하세요(거절된 줄은 무시하면 됩니다).',
     '보통 쓰기는 `_version` 을 1씩 올립니다. 쓰기 요청에 버전 값과 함께 "버전은 바깥에서 정한다" 는 종류를 주면, 그 값이 지금보다 클 때만 받고 그 값을 그대로 `_version` 으로 씁니다. 작거나 같으면 409 로 거절됩니다. 주소 뒤에 `?version=값&version_type=종류` 로 붙입니다.',
     "python3 - <<'EOF'\n"
     "import json, urllib.request, urllib.error\n"
     "for line in open('/srv/es/changes.ndjson'):\n"
     "    c = json.loads(line)\n"
     "    url = 'http://127.0.0.1:9200/products/_doc/%s?version=%d&version_type=external' % (c['id'], c['version'])\n"
     "    req = urllib.request.Request(url, json.dumps(c['doc']).encode(), {'Content-Type': 'application/json'}, method='PUT')\n"
     "    try:\n"
     "        code = urllib.request.urlopen(req).status\n"
     "    except urllib.error.HTTPError as e:\n"
     "        code = e.code\n"
     "    print(c['id'], c['version'], code)\n"
     "EOF\n"
     "for id in $(python3 -c 'import json; print(\" \".join(sorted({json.loads(l)[\"id\"] for l in open(\"/srv/es/changes.ndjson\")})))'); do\n"
     "  curl -s \"127.0.0.1:9200/products/_doc/$id?filter_path=_id,_version,_source.db_version\"; echo\n"
     "done\n\n"
     "# version_type=external 은 보낸 버전이 지금 _version 보다 클 때만 쓰고 그 값을 _version 으로 남긴다. 늦게 온 옛 버전은 409 로 버려진다\n"
     "# 줄을 버전순으로 정렬해 그냥 PUT 하면 내용은 맞아도 _version 이 1씩 올라 DB 버전과 어긋나고, 다른 작업자의 옛 버전 쓰기도 막지 못한다",
     S4,
     [chk('상품마다 가장 새 버전의 내용이 남았다', C4a),
      chk('문서의 _version 이 DB 버전과 같다', C4b)])

# ---------- 5. refresh 가 꺼진 인덱스에서 _delete_by_query 가 놓친 문서
S5 = es_setup(r'''
S = new_state('support-dev')
single(S)
topics = ['login fails', 'refund request', 'invoice copy', 'delivery late', 'password reset', 'address change', 'coupon not applied', 'app crash']
docs, test, keep = [], [], {}
n = r.randint(30, 40)
for i in range(n):
    did = 'T-%05d' % r.randint(10000, 99999)
    env = 'test' if r.random() < 0.25 else 'prod'
    ttl = r.choice(topics)
    if env == 'prod' and r.random() < 0.2:
        ttl = 'test payment ' + ttl   # 제목에 test 가 들어간 진짜 문의
    src = {'ticket_id': did, 'title': ttl, 'env': env, 'priority': r.choice(['low', 'normal', 'high'])}
    docs.append((did, src))
ix = add_dindex(S, 'tickets', 'es-node-1', docs, settings={'index.refresh_interval': '-1'},
                mappings={'properties': {'ticket_id': {'type': 'keyword'}, 'title': {'type': 'text'}, 'env': {'type': 'keyword'}, 'priority': {'type': 'keyword'}}})
# refresh 뒤에 들어온 문서(검색에는 아직 안 보임): test 몇 건과 prod 몇 건
late = []
for i in range(r.randint(4, 6)):
    did = 'T-%05d' % r.randint(10000, 99999)
    env = 'test' if i < 3 else 'prod'
    src = {'ticket_id': did, 'title': r.choice(topics), 'env': env, 'priority': r.choice(['low', 'normal', 'high'])}
    ix['live'][did] = {'src': src, 'seq': ix['seqc'], 'ver': 1, 'wt': NOW}
    ix['seqc'] += 1
    late.append(did)
for did, d in ix['live'].items():
    if d['src']['env'] != 'test':
        keep[did] = d['src']
open('/srv/es/NOTE', 'w').write('tickets 는 적재 중이라 index.refresh_interval 을 -1 로 꺼 두었다. 적재 작업이 끝나면 운영팀이 다시 켠다.\n')
lab('dbq', {'keep': keep, 'uuid': ix['uuid']})
''')

C5a = es_check(r'''
w = lab('dbq')
ix = state()['indices'].get('tickets')
if not ix or ix['uuid'] != w['uuid']:
    sys.exit(1)
if any(d['src'].get('env') == 'test' for d in ix['live'].values()):
    sys.exit(1)
''')
C5b = es_check(r'''
w = lab('dbq')
ix = state()['indices'].get('tickets')
if not ix or set(ix['live']) != set(w['keep']):
    sys.exit(1)
for did, src in w['keep'].items():
    if ix['live'][did]['src'] != src or ix['live'][did]['ver'] != 1:
        sys.exit(1)
''')

b.nt('refresh 가 꺼진 인덱스에서 _delete_by_query 가 놓친 문서까지 지우기',
     INTRO + '\n\n'
     '`tickets` 인덱스에 테스트용 문의(`env` 가 `test`)가 섞여 들어왔습니다. 테스트 문의를 **모두** 지우고, 진짜 문의(`env` 가 `prod`)는 하나도 건드리지 마세요. '
     '인덱스를 지우고 다시 만들지 않습니다. `/srv/es/NOTE` 도 읽어 보세요.\n\n'
     '`_delete_by_query` 로 지운 뒤 `_count` 가 0 이 나와도 끝난 것인지 의심해 보세요. 제목에 "test" 가 들어간 진짜 문의도 있습니다.',
     '`_delete_by_query` 는 검색으로 대상을 고릅니다. 검색에 보이는 것은 마지막 refresh 때까지 들어온 문서뿐입니다. `GET 인덱스/_doc/ID` 는 refresh 와 상관없이 최신 문서를 돌려줍니다. '
     '대상은 `env` 필드의 정확한 값으로 고릅니다.',
     "cat /srv/es/NOTE\n"
     "curl -s '127.0.0.1:9200/tickets/_settings?filter_path=**.refresh_interval'; echo\n"
     "curl -s -X POST 127.0.0.1:9200/tickets/_refresh; echo\n"
     "curl -s -X POST -H 'Content-Type: application/json' '127.0.0.1:9200/tickets/_delete_by_query?refresh=true' -d '{\"query\": {\"term\": {\"env\": \"test\"}}}'; echo\n"
     "curl -s -H 'Content-Type: application/json' 127.0.0.1:9200/tickets/_count -d '{\"query\": {\"term\": {\"env\": \"test\"}}}'; echo\n\n"
     "# refresh 가 꺼져 있으면 마지막 refresh 뒤에 들어온 문서는 검색에 안 보여 _delete_by_query 가 고르지 못하고, _count 도 0 이라 놓친 줄 모른다\n"
     "# 먼저 _refresh 로 보이게 한 뒤 지운다. q=test 처럼 필드 없이 고르면 제목에 test 가 든 진짜 문의까지 지워진다",
     S5,
     [chk('테스트 문의가 하나도 남지 않았다', C5a),
      chk('진짜 문의는 모두 그대로다', C5b)])

b.choice('외부 버전으로 같은 버전을 다시 보냈을 때',
         '`products/_doc/p-7` 은 `version_type=external` 로만 써 왔고 지금 `_version` 이 7 입니다. 동기화 작업자가 재시도하면서 같은 내용을 '
         '`PUT products/_doc/p-7?version=7&version_type=external` 로 한 번 더 보냈습니다. 어떻게 될까요?',
         'external 은 "보낸 버전이 지금보다 커야" 받습니다. 같은 값도 받는 종류는 따로 있습니다.',
         ['409 로 거절되고 문서와 `_version` 7 은 그대로 남는다',
          '200 으로 받아들여지고 `_version` 은 8 로 하나 오른다',
          '200 으로 받아들여지고 `_version` 은 7 그대로 덮어쓴다',
          '내용이 같으니 result 가 noop 이 되고 쓰기 없이 끝난다'], 0,
         '`version_type=external` 은 보낸 버전이 현재 `_version` 보다 **클 때만** 쓰고, 같거나 작으면 409 `version_conflict_engine_exception` 으로 거절합니다. '
         '같은 버전도 받아 덮어쓰는 것은 `external_gte` 입니다. external 쓰기는 `_version` 을 하나 올리지 않고 보낸 값을 그대로 씁니다. '
         'noop 은 `_update` 에서 합친 결과가 같을 때 나오는 결과이고 `_doc` 쓰기에는 없습니다.')

b.fill('충돌 난 문서는 건너뛰고 끝까지 지우기',
       '`_delete_by_query` 가 도는 동안 다른 작업자가 대상 문서 몇 개를 고쳐서, 응답에 `version_conflicts` 가 찍히고 **중간에 멈췄습니다**(409). '
       '충돌 난 문서는 건너뛰고 나머지는 끝까지 지우게 하려면 요청을 어떻게 쓸까요?',
       '충돌을 만났을 때의 동작을 고르는 파라미터입니다. 기본값은 멈추는 쪽입니다.',
       'POST tickets/_delete_by_query?conflicts={0}',
       ['proceed', 'abort', 'skip', 'ignore'], [0],
       '`_delete_by_query` 는 시작할 때 검색으로 본 문서 버전과 지울 때의 버전이 다르면 충돌로 셉니다. 기본값 `conflicts=abort` 는 그 자리에서 멈추고(이미 지운 것은 되돌리지 않습니다), '
       '`conflicts=proceed` 는 충돌 난 문서를 건너뛰고 `version_conflicts` 수만 세며 끝까지 갑니다. `skip`·`ignore` 는 이 파라미터의 값이 아닙니다. '
       '건너뛴 문서는 바뀐 내용으로 남아 있으니 다시 확인해 지울지 정합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    2: '''# 보내 보고 거절된 이유를 읽는다. code 와 ref 가 첫 문서의 값 모양(숫자, 날짜)으로 굳었다
curl -s -H 'Content-Type: application/x-ndjson' -X POST 127.0.0.1:9200/_bulk --data-binary @/srv/es/events.ndjson | grep -o '"reason":"[^"]*"'
curl -s '127.0.0.1:9200/app-events/_mapping?pretty'

# 지우고, 문제가 된 필드와 요청에 나온 필드만 정해 다시 만든다. dynamic 은 건드리지 않아 나머지는 자동으로 잡힌다
curl -s -X DELETE 127.0.0.1:9200/app-events; echo
curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/app-events -d '{"mappings": {"properties": {
  "ts": {"type": "date"},
  "duration_ms": {"type": "long"},
  "code": {"type": "keyword"},
  "ref": {"type": "keyword"}}}}'; echo

curl -s -H 'Content-Type: application/x-ndjson' -X POST '127.0.0.1:9200/_bulk?refresh=true' --data-binary @/srv/es/events.ndjson | grep -o '"errors":[a-z]*'
curl -s 127.0.0.1:9200/app-events/_count; echo

# 동적 매핑은 첫 값만 보고 정한다: 200 → long 이라 뒤의 "E-1023" 이 거절되고, "2026-12-01" → date 라 뒤의 "PO-1234" 가 거절된다
# date_detection 을 꺼도 ref 는 풀리지만 ts 까지 글자가 되니 ts 는 date 로 따로 적어야 한다. dynamic 은 그대로 두어 새 필드는 자동으로 받는다''',
    3: '''curl -s -H 'Content-Type: application/json' 127.0.0.1:9200/orders-2026.12/_search -d '{"size": 0, "query": {"term": {"status": "paid"}}}'; echo

# 검색은 건수를 10000 까지만 센다. 끝까지 세게 한다
```edit /srv/es/daily_report.sh
   N=$(curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/orders-2026.12/_search' \\
-      -d "{\\"size\\": 0, \\"query\\": {\\"term\\": {\\"status\\": \\"$S\\"}}}" \\
+      -d "{\\"size\\": 0, \\"track_total_hits\\": true, \\"query\\": {\\"term\\": {\\"status\\": \\"$S\\"}}}" \\
       | python3 -c 'import json, sys; print(json.load(sys.stdin)["hits"]["total"]["value"])')
```

grep track_total_hits /srv/es/daily_report.sh
sh /srv/es/daily_report.sh paid shipped cancelled refunded

# 검색은 기본으로 10000 건까지만 세고 "relation":"gte" 를 붙인다(그 이상이라는 뜻). track_total_hits: true 를 주면 끝까지 센다
# 건수만 필요하면 _count(같은 query 본문)가 처음부터 정확한 수를 준다. 목록이 아니라 숫자만 쓰는 보고에는 그쪽이 맞다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    1: dict(file='/srv/es/load.py', runs=['python3 /srv/es/load.py', 'cat /srv/es/rejected.txt'], buttons=[], desc=[('끝 상태: 거절된 주문을', '`/srv/es/load.py` 는 다 채운 뒤 한 번만 돌리세요.\n\n끝 상태: 거절된 주문을')], code=r'''
import json, time, urllib.request

def bulk(pairs):
    # (동작 줄, 문서 줄) 목록을 _bulk 로 보내고, 항목마다의 결과를 보낸 순서대로 돌려준다
    body = ''.join(a + '\n' + b + '\n' for a, b in pairs).encode()
    req = urllib.request.Request('http://127.0.0.1:9200/_bulk', body, {'Content-Type': 'application/x-ndjson'})
    items = json.load(urllib.request.urlopen(req))['items']
    return [it['index'] for it in items]   # 하나는 {'_id': ..., 'status': ...} 꼴

lines = open('/srv/es/orders.ndjson').read().splitlines()
pairs = [(lines[i], lines[i + 1]) for i in range(0, len(lines), 2)]
rejected = []                              # 400 으로 거절된 _id

#[ 아래 TODO 를 다 채운 뒤 바로 다음 줄을 지운다. 덜 채운 채 보내면 다시 돌릴 때 문서가 두 번 들어간다
#> 아래를 다 채웠으니 막아 둔 줄을 지운다
#| raise SystemExit('아직 TODO 가 남아 있다')
#]
while pairs:
    retry = []                             # 다시 보낼 (동작 줄, 문서 줄)
    for pair, r in zip(pairs, bulk(pairs)):
        #[ r['status'] 가 429 면 pair 를 retry 에, 400 이면 r['_id'] 를 rejected 에 넣는다
        #> 성공한 것(200, 201)은 어디에도 넣지 않아 다시 보내지 않는다
        if r['status'] == 429:
            retry.append(pair)
        elif r['status'] == 400:
            rejected.append(r['_id'])
        #| pass
        #]
    print(len(pairs), '건 보냄,', len(retry), '건 다시 보낼 것')
    #[ 다음 바퀴에 보낼 pairs 를 정한다(아래 줄을 고친다). 다시 보낼 것만 남겨야 한다
    #> retry 가 비면 반복이 끝난다
    pairs = retry
    #| pairs = []
    #]
    time.sleep(1)

with open('/srv/es/rejected.txt', 'w') as f:
    for i in rejected:
        print(i, file=f)
'''),
    4: dict(file='/srv/es/apply.py', runs=['python3 /srv/es/apply.py', 'curl -s \'127.0.0.1:9200/products/_search?size=50&version=true&pretty\' | grep -E \'"(_id|_version|db_version)"\''], desc=[('옛 버전을 걸러 내는 판단은', '옛 버전을 걸러 내는 판단은')], code=r'''
import json, urllib.request, urllib.error

def put(path, doc):
    # 문서를 PUT 으로 쓰고 상태 코드를 돌려준다. 오류 응답도 예외로 멈추지 않고 코드로 돌려준다
    req = urllib.request.Request('http://127.0.0.1:9200' + path, json.dumps(doc).encode(),
                                 {'Content-Type': 'application/json'}, method='PUT')
    try:
        return urllib.request.urlopen(req).status
    except urllib.error.HTTPError as e:
        return e.code

for line in open('/srv/es/changes.ndjson'):
    c = json.loads(line)          # c['id'], c['version'], c['doc']
    path = None
    #[ path 에 /products/_doc/상품ID 를 쓰고, 뒤에 ?version=값&version_type=종류 를 붙인다. DB 버전을 그대로 쓰게 하는 종류를 고른다
    #> external 은 보낸 버전이 지금 _version 보다 클 때만 쓰고, 그 값을 _version 으로 남긴다
    path = f"/products/_doc/{c['id']}?version={c['version']}&version_type=external"
    #]
    if path:
        print(c['id'], c['version'], put(path, c['doc']))   # 옛 버전이면 409 가 나온다. 무시해도 된다
'''),
})

if __name__ == '__main__':
    preview(b)
