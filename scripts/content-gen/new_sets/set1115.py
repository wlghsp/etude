import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1115: 미들웨어 단원 22(검색·로그 저장) 실습 — 1019 뒤에 둔다. 실습 6개(퀴즈 없음).
# 근거: 2026-12-07 Jiho "좋습니다. 진행"(약한 단원부터, 분야별 35% 쪽으로). 단원 22 는 실습 22%(112·113·1019).
#   번호 1100~1149 (코디네이터 배정).
# 샌드박스 linux: Elasticsearch 는 없다. 112·113·1019 처럼 응답·로그·출력 파일을 python3·awk·sed 로 다룬다(etude-linux 에 python3 3.10 이 있다).
#   값은 setup 마다 무작위이고 기대값은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다).
# 비교한 세트(new_sets·migrations·snapshot grep): 112(health·docs.count·검색 JSON·_bulk 요청 만들기·_tasks), 113(미할당 샤드·allocation explain·읽기 전용·삭제),
#   1019(ILM ERROR·보관 기간·디스크 계산·큰 샤드), 62·71·76(퀴즈). slowlog 는 Redis 세트(102·767·794)에만 있었다.
#   겹치지 않게: _bulk 응답에서 실패 항목 뽑기, 429 로 거절된 것만 다시 보낼 요청 만들기, 검색 slowlog 에서 느린 질의(query 단계만),
#   _cat/nodes 에서 힙이 찬 데이터 노드, 매핑의 필드 수(매핑 폭발), thread_pool 거절 수의 증가분만 다룬다.

E = "/srv/es"
GEN = r'''import json, random, os
r = random.Random()
D = '/srv/es'; H = '/var/tmp'
os.makedirs(D, exist_ok=True)
def w(p, s):
    open(p, 'w').write(s)
ids = [f'ev-{i:03d}' for i in r.sample(range(100, 999), 14)]
st = [201] * 14
pos = r.sample(range(14), 6)
for k in pos[:3]: st[k] = 400
for k in pos[3:]: st[k] = 429
req, items, failed, retry = [], [], [], []
for i, (d, s) in enumerate(zip(ids, st)):
    a = json.dumps({"index": {"_index": "logs-app", "_id": d}}, separators=(',', ':'))
    src = {"@timestamp": f"2026-12-07T10:{i:02d}:00Z", "level": r.choice(["info", "warn", "error"]), "msg": f"order {r.randint(1000,9999)} processed"}
    if s == 400: src["latency_ms"] = "slow"
    b = json.dumps(src, separators=(',', ':'))
    req += [a, b]
    it = {"_index": "logs-app", "_id": d, "status": s}
    if s == 201:
        it.update({"_version": 1, "result": "created", "_shards": {"total": 2, "successful": 2, "failed": 0}, "_seq_no": i, "_primary_term": 1})
    elif s == 400:
        it["error"] = {"type": "mapper_parsing_exception", "reason": "failed to parse field [latency_ms] of type [long] in document with id '%s'. Preview of field's value: 'slow'" % d}
        failed.append(f'{d} 400 mapper_parsing_exception')
    else:
        it["error"] = {"type": "es_rejected_execution_exception", "reason": "rejected execution of primary operation [coordinating_and_primary_bytes=104857500, replica_bytes=0, all_bytes=104857500, primary_operation_bytes=980, max_coordinating_and_primary_bytes=104857600]"}
        failed.append(f'{d} 429 es_rejected_execution_exception')
        retry += [a, b]
    items.append({"index": it})
w(f'{D}/bulk.ndjson', '\n'.join(req) + '\n')
w(f'{D}/bulk_response.json', json.dumps({"took": r.randint(30, 300), "errors": True, "items": items}, separators=(',', ':')) + '\n')
w(f'{H}/.lab_failed', '\n'.join(sorted(failed)) + '\n')
w(f'{H}/.lab_retry', '\n'.join(retry) + '\n')
idx = ['logs-2026.12.06', 'logs-2026.12.07', 'products', 'orders']
ms = r.sample(range(520, 9800), 34)
lines, q = [], []
for i, t in enumerate(ms):
    ix = r.choice(idx); ph = 'query' if i % 5 else 'fetch'
    lvl = 'WARN ' if t >= 5000 else 'INFO '
    lines.append(f'[2026-12-07T09:{i:02d}:{r.randint(10,59)},{r.randint(100,999)}][{lvl}][i.s.s.{ph}] [es-data-{r.randint(1,3)}] [{ix}][{r.randint(0,4)}] '
                 f'took[{t/1000:.1f}s], took_millis[{t}], total_hits[{r.randint(0,90000)} hits], types[], stats[], search_type[QUERY_THEN_FETCH], total_shards[5], '
                 f'source[{{"query":{{"match":{{"msg":"timeout {i}"}}}},"size":20}}], id[], ')
    if ph == 'query': q.append((t, ix))
w(f'{D}/index_search_slowlog.log', '\n'.join(lines) + '\n')
q.sort(reverse=True)
w(f'{H}/.lab_slow', '\n'.join(f'{t} {ix}' for t, ix in q[:3]) + '\n')
names = [f'es-{k}' for k in ['master-1', 'master-2', 'master-3', 'hot-1', 'hot-2', 'hot-3', 'warm-1', 'warm-2']]
rows, hot = [], []
for n in names:
    role = 'm' if 'master' in n else ('dim' if n == 'es-hot-1' else 'di')
    hp = r.randint(40, 98)
    if n == 'es-master-2': hp = r.randint(88, 97)
    rows.append([f'10.0.1.{r.randint(10,99)}', hp, r.randint(60, 99), r.randint(3, 90), f'{r.uniform(0.2,6):.2f}', role, '*' if n == 'es-master-1' else '-', n])
if not any(x[5] != 'm' and x[1] >= 85 for x in rows):
    rows[r.randint(3, 7)][1] = r.randint(86, 95)
hot = [x[7] for x in rows if x[5] != 'm' and x[1] >= 85]
hdr = 'ip         heap.percent ram.percent cpu load_1m node.role master name'
w(f'{D}/cat_nodes.txt', hdr + '\n' + '\n'.join(f'{a:<10} {b:>12} {c:>11} {d:>3} {e:>7} {f:<9} {g:<6} {h}' for a, b, c, d, e, f, g, h in rows) + '\n')
w(f'{H}/.lab_hot', '\n'.join(sorted(hot)) + '\n')
K = r.randint(40, 90); M = r.randint(8, 20)
labels = {f'label_{i}': {"type": "keyword"} for i in range(K)}
headers = {f'h_{i}': {"type": "keyword", "ignore_above": 256} for i in range(M)}
props = {
    "@timestamp": {"type": "date"},
    "message": {"type": "text", "fields": {"keyword": {"type": "keyword", "ignore_above": 256}}},
    "event": {"properties": {"type": {"type": "keyword"}, "action": {"type": "keyword"}, "type_detail": {"type": "text"}}},
    "service": {"properties": {"name": {"type": "keyword"}, "version": {"type": "keyword"}}},
    "labels": {"properties": labels},
    "http": {"properties": {"status": {"type": "short"}, "headers": {"properties": headers}}},
}
def count(p):
    n = 0
    for v in p.values():
        if 'type' in v: n += 1
        if 'properties' in v: n += count(v['properties'])
        if 'fields' in v: n += count(v['fields'])
    return n
per = {k: count({k: v}) for k, v in props.items()}
w(f'{D}/mapping.json', json.dumps({"logs-app-000042": {"mappings": {"properties": props}}}, indent=2) + '\n')
w(f'{H}/.lab_fields', f'{count(props)}\n{max(per, key=per.get)}\n')
tn = ['es-hot-1', 'es-hot-2', 'es-hot-3', 'es-warm-1', 'es-warm-2']
base = {n: r.randint(0, 300) for n in tn}
base['es-warm-1'] = r.randint(5000, 9000)
delta = {n: r.randint(0, 40) for n in tn}
delta['es-warm-1'] = 0
big = r.choice(['es-hot-1', 'es-hot-2', 'es-hot-3'])
delta[big] = r.randint(300, 900)
def tp(c):
    return 'node_name name   active queue rejected\n' + '\n'.join(f'{n:<9} search {r.randint(0,13):>6} {r.randint(0,1000):>5} {c[n]:>8}' for n in tn) + '\n'
w(f'{D}/thread_pool_t0.txt', tp(base))
w(f'{D}/thread_pool_t1.txt', tp({n: base[n] + delta[n] for n in tn}))
w(f'{H}/.lab_reject', f'{big} {delta[big]}\n')
'''
SETUP = (f"rm -rf {E} /tmp/*.txt /tmp/*.ndjson /var/tmp/.lab_*; mkdir -p {E}; "
         f"echo {base64.b64encode(GEN.encode()).decode()} | base64 -d > /var/tmp/.lab_gen.py && python3 /var/tmp/.lab_gen.py; rc=$?; rm -f /var/tmp/.lab_gen.py; exit $rc")

def same(f, h):
    """빈 줄과 줄 끝 공백을 빼고 기대값과 같은지"""
    return f'[ -s {h} ] && [ "$(sed "s/[ \\t]*$//" {f} 2>/dev/null | grep .)" = "$(grep . {h})" ]'

b = SetBuilder(1115, 'Elasticsearch 운영 출력 손연습: _bulk 실패 항목, 거절된 것만 다시 보내기, 느린 검색, 힙이 찬 노드, 매핑 폭발, 거절 수 증가분',
               'Elasticsearch 를 운영하며 받는 응답과 로그를 python3·awk·sed 로 직접 다룹니다. _bulk 응답에서 실패한 문서를 뽑고, 429 로 거절된 것만 다시 보낼 요청을 만들고, '
               '검색 slowlog 에서 느린 질의를 찾고, _cat/nodes 에서 힙이 찬 데이터 노드를 고르고, 매핑의 필드 수를 세고, thread_pool 의 거절 수를 증가분으로 봅니다.',
               'linux', 'Elasticsearch', 153, 0, '🔎',
               [{"title": "Elasticsearch: Bulk API", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/docs-bulk.html"},
                {"title": "Elasticsearch: Slow log", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/index-modules-slowlog.html"},
                {"title": "Elasticsearch: Mapping limit settings", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/mapping-settings-limit.html"},
                {"title": "Elasticsearch: cat thread pool API", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/cat-thread-pool.html"}], 1115)
b.use_case = '로그 적재가 일부만 실패하거나, 검색이 느리거나, 노드가 요청을 거절할 때 응답과 로그에서 원인을 바로 뽑아낼 수 있어요.'

b.nt('_bulk 응답에서 실패한 문서만 뽑기',
     f'로그 적재기가 `{E}/bulk.ndjson` 을 `_bulk` 로 보냈고, 응답이 `{E}/bulk_response.json` 입니다. 맨 앞의 `"errors":true` 는 **하나라도** 실패했다는 뜻일 뿐 HTTP 상태는 200 이었습니다.\n\n'
     '실패한 항목마다 `문서ID 상태코드 오류종류` 를 한 줄씩, **문서 ID 순으로** `/tmp/failed.txt` 에 적으세요. 예: `ev-123 400 mapper_parsing_exception`',
     '응답의 `items` 는 요청 순서대로 `{"index": {"_id": ..., "status": ..., "error": {"type": ...}}}` 를 담습니다. 실패한 항목에만 `error` 가 있습니다. 응답이 한 줄로 길게 붙어 있으니 `grep -o` 로 필요한 부분만 잘라 보면 읽기 쉽습니다.',
     f"python3 - <<'EOF' | sort > /tmp/failed.txt\nimport json\nd = json.load(open('{E}/bulk_response.json'))\nfor it in d['items']:\n    x = next(iter(it.values()))\n"
     "    if 'error' in x:\n        print(x['_id'], x['status'], x['error']['type'])\nEOF\ncat /tmp/failed.txt\n\n"
     "# _bulk 는 항목마다 따로 성공·실패한다. HTTP 200 만 보고 끝내면 일부 문서가 조용히 빠진다. 적재기는 errors 를 꼭 확인한다\n"
     "# 400(mapper_parsing_exception)은 문서가 매핑과 안 맞는 것이라 다시 보내도 또 실패한다. 따로 모아 고친다(dead letter)",
     SETUP,
     [chk('실패한 항목이 빠짐없이 ID 순으로 있다', same('/tmp/failed.txt', '/var/tmp/.lab_failed'))])

b.nt('429 로 거절된 문서만 다시 보낼 _bulk 요청 만들기',
     f'같은 `{E}/bulk.ndjson`(요청)과 `{E}/bulk_response.json`(응답)입니다. 실패 중 **429(es_rejected_execution_exception)** 는 노드가 바빠 거절한 것이라 조금 뒤 다시 보내면 됩니다. '
     '400 은 다시 보내도 또 실패하니 빼야 합니다.\n\n'
     '429 를 받은 문서만 골라, 원래 요청의 **동작 줄과 문서 줄 두 줄씩을 원래 순서대로** 담은 새 요청 `/tmp/retry.ndjson` 을 만드세요(줄 내용은 원래 요청과 글자 하나 다르지 않게).',
     '_bulk 요청은 `동작 줄`(`{"index":{...}}`)과 `문서 줄`이 번갈아 나오고, 응답의 `items[i]` 는 요청의 i 번째 동작에 대응합니다. 먼저 응답에서 429 를 받은 `_id` 를 찾고, 요청에서 그 ID 가 든 동작 줄과 바로 다음 줄을 함께 꺼냅니다(`grep -A1`). 여러 낱말은 `grep -E \'낱말|낱말\'` 로 한 번에 찾습니다.',
     f"python3 - <<'EOF' > /tmp/retry.ndjson\nimport json\nlines = open('{E}/bulk.ndjson').read().splitlines()\nd = json.load(open('{E}/bulk_response.json'))\n"
     "for i, it in enumerate(d['items']):\n    if next(iter(it.values()))['status'] == 429:\n        print(lines[2 * i]); print(lines[2 * i + 1])\nEOF\ncat /tmp/retry.ndjson\n\n"
     "# 실제로는 curl -H 'Content-Type: application/x-ndjson' --data-binary @/tmp/retry.ndjson http://es:9200/_bulk 로 보낸다(끝 줄바꿈 필수)\n"
     "# 다시 보낼 때도 백오프를 둔다. 429 가 계속되면 bulk 크기·동시성을 줄인다. _id 를 정해 보내면 다시 보내도 문서가 두 벌 생기지 않는다",
     SETUP,
     [chk('429 를 받은 문서의 두 줄씩만 원래 순서대로 있다', same('/tmp/retry.ndjson', '/var/tmp/.lab_retry'))])

b.nt('검색 slowlog 에서 가장 느린 질의 찾기',
     f'`{E}/index_search_slowlog.log` 는 검색 slowlog 입니다. 한 검색은 **query 단계**(`[i.s.s.query]`)와 **fetch 단계**(`[i.s.s.fetch]`)로 나뉘어 따로 기록됩니다.\n\n'
     '**query 단계** 줄 중 `took_millis` 가 가장 큰 **3개**를 골라, `took_millis 인덱스이름` 을 큰 것부터 한 줄씩 `/tmp/slow.txt` 에 적으세요. 예: `9442 orders`',
     "줄 모양: `[시각][레벨][i.s.s.query] [노드] [인덱스][샤드] took[9.4s], took_millis[9442], ...`. `grep 'i.s.s.query'` 로 query 단계 줄만 고르고 `took_millis` 가 큰 셋을 찾습니다. 줄이 길면 `grep -o` 로 인덱스 이름부터 `took_millis` 까지만 잘라 봅니다.",
     f"grep 'i.s.s.query' {E}/index_search_slowlog.log | sed -E 's/.* \\[([^]]+)\\]\\[[0-9]+\\] took.*took_millis\\[([0-9]+)\\].*/\\2 \\1/' | sort -rn | head -3 > /tmp/slow.txt\ncat /tmp/slow.txt\n\n"
     "# took[9.4s] 는 반올림된 값이라 정렬에는 took_millis 를 쓴다. 같은 검색이 샤드마다 한 줄씩 찍히므로, 느린 샤드 하나가 전체를 늦추는지도 본다\n"
     "# slowlog 문턱값은 인덱스 설정 index.search.slowlog.threshold.query.warn 등으로 정한다. source 를 보고 무거운 질의(와일드카드, 큰 size)를 찾는다",
     SETUP,
     [chk('query 단계에서 가장 느린 3개가 큰 것부터 있다', same('/tmp/slow.txt', '/var/tmp/.lab_slow'))])

b.nt('_cat/nodes 에서 힙이 찬 데이터 노드 고르기',
     f'`{E}/cat_nodes.txt` 는 `GET _cat/nodes?v&h=ip,heap.percent,ram.percent,cpu,load_1m,node.role,master,name` 의 출력입니다. '
     '힙 사용률(`heap.percent`)이 **85 이상**인 **데이터 노드**(역할 글자에 `d` 가 있는 노드)의 이름을 한 줄에 하나씩 **이름순으로** `/tmp/hot.txt` 에 적으세요. '
     '데이터를 갖지 않는 마스터 전용 노드(역할 `m`)는 넣지 않습니다.',
     '`node.role` 은 역할 글자를 이어 쓴 것입니다(d=data, i=ingest, m=master 후보). 노드가 몇 대뿐이니 `heap.percent` 와 `node.role` 두 열을 눈으로 견주어 보면 됩니다. 바로 옆의 `ram.percent` 와 헷갈리지 마세요.',
     f"awk 'NR > 1 && $6 ~ /d/ && $2 >= 85 {{print $8}}' {E}/cat_nodes.txt | sort > /tmp/hot.txt\ncat /tmp/hot.txt\n\n"
     "# 힙이 75% 를 넘으면 GC 가 잦아지고, 계속 높으면 circuit breaker 가 요청을 막는다. 데이터 노드는 큰 집계·필드데이터·샤드 수를 줄여 본다\n"
     "# ram.percent 는 OS 페이지 캐시까지 세서 늘 높게 보인다. 힙과 헷갈리지 않는다",
     SETUP,
     [chk('힙 85% 이상인 데이터 노드가 빠짐없이 이름순으로 있다', same('/tmp/hot.txt', '/var/tmp/.lab_hot'))])

b.nt('매핑 폭발: 필드 수 세고 주범 찾기',
     f'`{E}/mapping.json` 은 `GET logs-app-000042/_mapping` 의 응답입니다. 앱이 `labels` 같은 곳에 키를 마음대로 만들어 넣어 필드가 계속 늘고 있습니다(기본 한도 `index.mapping.total_fields.limit` 1000).\n\n'
     '`/tmp/fields.txt` 에 두 줄을 적으세요.\n\n'
     '1. 첫 줄: `type` 이 정해진 필드 정의의 수. 하위 필드(`fields` 안의 multi-field, 예: `message.keyword`)도 하나로 셉니다. `properties` 만 가진 객체 필드는 세지 않습니다.\n'
     '2. 둘째 줄: 그 필드가 가장 많이 들어 있는 **최상위** 필드 이름\n\n'
     '(실제 `total_fields.limit` 은 객체 필드와 별칭까지 세니 한도와 비교할 때는 이 수보다 큽니다. 여기서는 `type` 이 정해진 필드만 셉니다.)',
     '`grep -c \'"type"\'` 처럼 글자로 세면 이름이 `type` 인 필드(`event.type`)를 두 번 셉니다. 타입이 정해진 줄은 `"type": "keyword"` 처럼 값이 따옴표로 시작하고, 이름이 `type` 인 필드는 `"type": {` 처럼 중괄호로 시작합니다. 이 차이까지 넣어 세면 됩니다. 둘째 줄은 최상위 필드마다 차지하는 줄 수를 견주어 보세요.',
     f"python3 - <<'EOF' > /tmp/fields.txt\nimport json\nm = json.load(open('{E}/mapping.json'))\nprops = next(iter(m.values()))['mappings']['properties']\n"
     "def count(p):\n    n = 0\n    for v in p.values():\n        n += 'type' in v\n        n += count(v.get('properties', {})) + count(v.get('fields', {}))\n    return n\n"
     "print(count(props))\nprint(max(props, key=lambda k: count({k: props[k]})))\nEOF\ncat /tmp/fields.txt\n\n"
     "# 필드가 늘면 클러스터 상태가 커지고 매핑 갱신이 느려진다. 키가 정해지지 않은 값은 flattened 타입 하나로 넣거나 dynamic: false 로 막는다\n"
     "# total_fields.limit 은 객체 필드(event, labels 등)와 별칭도 센다. 올리는 것은 마지막 수단이다",
     SETUP,
     [chk('필드 수와 주범 최상위 필드가 맞다', same('/tmp/fields.txt', '/var/tmp/.lab_fields'))])

b.nt('thread_pool 의 거절 수를 증가분으로 보기',
     f'검색이 가끔 429 로 거절된다는 신고가 들어왔습니다. 1분 간격으로 찍은 `GET _cat/thread_pool/search?v&h=node_name,name,active,queue,rejected` 결과가 `{E}/thread_pool_t0.txt`(먼저)와 `{E}/thread_pool_t1.txt`(1분 뒤)에 있습니다.\n\n'
     '**그 1분 동안** 거절이 가장 많이 늘어난 노드와 늘어난 수를 `노드이름 증가분` 한 줄로 `/tmp/reject.txt` 에 적으세요. 예: `es-hot-2 412`',
     '`rejected` 는 노드가 켜진 뒤로 **쌓인 누적값**입니다. 값이 가장 큰 노드가 지금 문제인 것은 아닙니다. 두 파일에서 같은 노드의 `rejected` 를 찾아 나중 값에서 먼저 값을 빼세요.',
     f"awk 'FNR == 1 {{next}} NR == FNR {{a[$1] = $5; next}} {{print $1, $5 - a[$1]}}' {E}/thread_pool_t0.txt {E}/thread_pool_t1.txt | sort -k2 -rn | head -1 > /tmp/reject.txt\ncat /tmp/reject.txt\n\n"
     "# 누적 카운터는 두 번 찍어 빼거나 모니터링의 rate() 로 본다. 거절은 queue 가 가득 찼다는 뜻이라 그 노드의 샤드 쏠림·무거운 질의를 본다\n"
     "# 노드가 다시 시작되면 누적값이 0 으로 돌아가 뺀 값이 음수가 된다. 그때는 재시작을 먼저 확인한다",
     SETUP,
     [chk('1분 동안 거절이 가장 많이 늘어난 노드와 증가분이 맞다', same('/tmp/reject.txt', '/var/tmp/.lab_reject'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# 실패한 항목에는 "error" 가 있다. ID, 상태 코드, 오류 종류까지만 잘라 본다
grep -o '"_id":"[^"]*","status":[0-9]*,"error":{"type":"[^"]*"' /srv/es/bulk_response.json | sort

# 나온 것을 "ID 상태코드 종류" 로 옮겨 적는다

cat > /tmp/failed.txt <<'EOF'
ev-146 400 mapper_parsing_exception
ev-231 400 mapper_parsing_exception
ev-263 429 es_rejected_execution_exception
ev-653 429 es_rejected_execution_exception
ev-747 429 es_rejected_execution_exception
ev-775 400 mapper_parsing_exception
EOF

# _bulk 는 항목마다 따로 성공·실패한다. HTTP 200 만 보고 끝내면 일부 문서가 조용히 빠진다. 적재기는 errors 를 꼭 확인한다
# 400(mapper_parsing_exception)은 문서가 매핑과 안 맞는 것이라 다시 보내도 또 실패한다. 따로 모아 고친다(dead letter)''',
    2: EX + '''# 429 를 받은 문서의 ID 를 본다
grep -o '"_id":"[^"]*","status":429' /srv/es/bulk_response.json

# 원래 요청에서 그 ID 의 동작 줄과 바로 다음 줄(-A1)을 함께 꺼낸다. 따옴표까지 넣으면 ID 가 통째로 같은 줄만 나온다
grep -A1 --no-group-separator -E '"(ev-418|ev-643|ev-663)"' /srv/es/bulk.ndjson > /tmp/retry.ndjson
cat /tmp/retry.ndjson

# 실제로는 curl -H 'Content-Type: application/x-ndjson' --data-binary @/tmp/retry.ndjson http://es:9200/_bulk 로 보낸다(끝 줄바꿈 필수)
# 다시 보낼 때도 백오프를 둔다. 429 가 계속되면 bulk 크기·동시성을 줄인다. _id 를 정해 보내면 다시 보내도 문서가 두 벌 생기지 않는다''',
    3: EX + '''# query 단계 줄만 골라, 인덱스 이름부터 took_millis 까지만 자르고 큰 것부터 본다
grep 'i.s.s.query' /srv/es/index_search_slowlog.log | grep -o '\\[[^]]*\\]\\[[0-9]*\\] took.*took_millis\\[[0-9]*\\]' | sort -t'[' -k5 -nr | head -5

# 앞의 세 줄을 "took_millis 인덱스이름" 으로 적는다

cat > /tmp/slow.txt <<'EOF'
9600 products
9451 orders
9206 logs-2026.12.07
EOF

# took[9.4s] 는 반올림된 값이라 정렬에는 took_millis 를 쓴다. 같은 검색이 샤드마다 한 줄씩 찍히므로, 느린 샤드 하나가 전체를 늦추는지도 본다
# slowlog 문턱값은 인덱스 설정 index.search.slowlog.threshold.query.warn 등으로 정한다. source 를 보고 무거운 질의(와일드카드, 큰 size)를 찾는다''',
    4: EX + '''cat /srv/es/cat_nodes.txt

# heap.percent 가 85 이상이고 node.role 에 d 가 있는 노드의 이름을 적는다. ram.percent 는 보지 않는다

cat > /tmp/hot.txt <<'EOF'
es-warm-1
EOF

# 힙이 75% 를 넘으면 GC 가 잦아지고, 계속 높으면 circuit breaker 가 요청을 막는다. 데이터 노드는 큰 집계·필드데이터·샤드 수를 줄여 본다
# ram.percent 는 OS 페이지 캐시까지 세서 늘 높게 보인다. 힙과 헷갈리지 않는다''',
    5: EX + '''# 타입이 정해진 필드는 "type": "keyword" 처럼 값이 글자다. 이름이 type 인 필드("type": {)는 걸리지 않게 따옴표까지 찾는다
grep -c '"type": "' /srv/es/mapping.json

# 최상위 필드와 줄 번호를 본다. 다음 필드까지 줄이 가장 많이 벌어진 것이 주범이다
grep -nE '^ {8}"' /srv/es/mapping.json

cat > /tmp/fields.txt <<'EOF'
95
labels
EOF

# 필드가 늘면 클러스터 상태가 커지고 매핑 갱신이 느려진다. 키가 정해지지 않은 값은 flattened 타입 하나로 넣거나 dynamic: false 로 막는다
# total_fields.limit 은 객체 필드(event, labels 등)와 별칭도 센다. 올리는 것은 마지막 수단이다''',
    6: EX + '''# 맨 끝 열(rejected)이 노드가 켜진 뒤로 쌓인 수다. 두 파일의 차이가 1분 동안 늘어난 수다
cat /srv/es/thread_pool_t0.txt /srv/es/thread_pool_t1.txt

# 가장 많이 늘어난 노드와 늘어난 수를 적는다

echo 'es-hot-2 402' > /tmp/reject.txt

# 누적 카운터는 두 번 찍어 빼거나 모니터링의 rate() 로 본다. 거절은 queue 가 가득 찼다는 뜻이라 그 노드의 샤드 쏠림·무거운 질의를 본다
# 노드가 다시 시작되면 누적값이 0 으로 돌아가 뺀 값이 음수가 된다. 그때는 재시작을 먼저 확인한다''',
})

if __name__ == '__main__':
    preview(b)
