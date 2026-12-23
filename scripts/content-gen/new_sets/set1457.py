import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from set1456 import es_setup, es_check, CT, INTRO
# 세트 1457: Elasticsearch 단원 153(운영) 실습 — 세트 1456 의 상태를 기억하는 흉내 클러스터(ESOPS)로 운영 작업을 직접 한다. 1211 뒤에 둔다.
# 근거: 운영 단원 153 은 71·76(퀴즈), 1019·1115(출력 파일 읽기), 1211(스냅샷·템플릿·alias) 이라 실습이 16/40 이고, 클러스터에 직접 바꾸는 손연습이 없다.
# 샌드박스 linux: Elasticsearch 는 없다. 흉내 서버는 set1456.py 의 ESOPS(127.0.0.1:9200)이고 응답 꼴은 ES 8.15 를 따른다. 1456 원본을 고치면 이 세트도 다시 emit 한다.
#   채점은 /_lab/state(흉내 전용)의 결과 상태와 서버가 남긴 기록(별칭 상태 변화, reindex 작업, 색인 때의 설정, 롤오버 조건)을 본다.
# 비교한 세트: 71(ILM·rollover 개념), 76:6~8(refresh, 재시작 설정, 리밸런싱 속도 퀴즈), 1019(ILM 멈춤·보관 기간·디스크 계산·큰 샤드 출력 읽기),
#   1115(_bulk 실패·거절, slowlog, 힙, 매핑 폭발, thread_pool), 1211:5(alias 를 새 인덱스로 한 번에 옮기기 요청 고치기), 1230:2(reindex rethrottle),
#   1456(장애 손연습 3). 겹치지 않는 각도: 매핑을 바꾸려고 새 인덱스를 먼저 만들고 비동기 reindex 를 _tasks 로 지켜본 뒤 별칭 전환(자동 생성 매핑 함정),
#   _cat/indices 의 h·s 로 삭제 문서 비율이 높은 인덱스만 골라 expunge(절대 수가 큰 함정), 대량 색인 전 refresh_interval·replica 를 끄고 되돌리기,
#   조건부 롤오버를 여러 별칭에 같은 조건으로(나이·샤드 크기), 노드를 빼기 전 exclude 로 비우다 못 옮기는 복사본(replica 2) 처리.

DOCS = [{"title": "Elasticsearch: Reindex API", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/docs-reindex.html"},
        {"title": "Elasticsearch: Task management API", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/tasks.html"},
        {"title": "Elasticsearch: cat indices API", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/cat-indices.html"},
        {"title": "Elasticsearch: Tune for indexing speed", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/tune-for-indexing-speed.html"},
        {"title": "Elasticsearch: Rollover API", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/indices-rollover-index.html"},
        {"title": "Elasticsearch: Cluster-level shard allocation filtering", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/modules-cluster.html#cluster-shard-allocation-filtering"}]

b = SetBuilder(1457, 'Elasticsearch 운영 손연습 3: reindex 로 매핑 바꾸고 별칭 옮기기, 삭제 문서 많은 인덱스만 정리, 대량 색인 설정과 되돌리기, 조건부 롤오버, 노드 비우기',
               '상태를 기억하는 Elasticsearch 흉내 클러스터에 운영 작업을 직접 합니다. 매핑을 바꾼 새 인덱스로 reindex 하고 작업(_tasks)을 지켜본 뒤 별칭을 옮기기, '
               '_cat API 로 삭제 문서가 많은 인덱스만 골라 정리하기, 대량 색인 동안 refresh·replica 를 끄고 되돌리기, 같은 조건으로 여러 별칭 롤오버하기, '
               '노드를 빼기 전에 샤드를 비우기를 합니다.',
               'linux', 'Elasticsearch', 153, 127, '🛠️', DOCS, 1457)
b.use_case = '운영 중인 Elasticsearch 에서 매핑 변경, 대량 적재, 인덱스 교체, 노드 교체를 서비스 중단 없이 하고, 끝난 뒤 설정을 원래대로 돌려 놓을 수 있어요.'

# ---------- 1. 매핑 변경: 새 인덱스 + 비동기 reindex + _tasks + 별칭 한 번에 전환
S1 = es_setup(r'''
S = new_state('shop-prod')
ns = ['es-data-1', 'es-data-2', 'es-data-3']
for i, n in enumerate(ns):
    add_node(S, n, '10.0.6.%d' % (11 + i), 500, 60)
base = r.choice(['products', 'catalog', 'items'])
v = r.randint(1, 4)
old, new = '%s-v%d' % (base, v), '%s-v%d' % (base, v + 1)
tk = {'type': 'text', 'fields': {'keyword': {'type': 'keyword', 'ignore_above': 256}}}
props = {'sku': {'type': 'text'}, 'name': {'type': 'text'}, 'brand': {'type': 'keyword'}, 'category': tk,
         'price': {'type': 'long'}, 'stock': {'type': 'integer'}, 'updated_at': {'type': 'date'}}
add_index(S, old, spread(ns, 2, 1), r.randint(110000, 170000), avg=900, created=NOW - 300 * DAY, mappings={'properties': props}, aliases={base: {}})
add_index(S, 'orders-2026.12', spread(ns, 2, 1, 1), r.randint(200000, 400000))
lab('re', {'alias': base, 'old': old, 'new': new, 'props': props, 'uuid': S['indices'][old]['uuid']})
''')

C1a = es_check(r'''
w = lab('re')
ix = state()['indices'].get(w['new'])
if not ix:
    sys.exit(1)
p = ix['mappings']['properties']
if p.get('sku', {}).get('type') != 'keyword':
    sys.exit(1)
for k, v in w['props'].items():
    if k != 'sku' and p.get(k, {}).get('type') != v['type']:
        sys.exit(1)
''')
C1b = es_check(r'''
w = lab('re')
s = state()
o, n = s['indices'].get(w['old']), s['indices'].get(w['new'])
if not o or o['uuid'] != w['uuid'] or not n or sum(n['sdocs']) != sum(o['sdocs']):
    sys.exit(1)
ok = [t for t, k in s['tasks'].items() if k['dest'] == w['new'] and w['old'] in k['src'] and k.get('done') and not k.get('cancelled') and not k['wfc']]
if not ok:
    sys.exit(1)
''')
C1c = es_check(r'''
w = lab('re')
s = state()
mem = [n for n, ix in s['indices'].items() if w['alias'] in ix['aliases']]
if mem != [w['new']]:
    sys.exit(1)
end = min([k['end'] for k in s['tasks'].values() if k['dest'] == w['new'] and k.get('done') and not k.get('cancelled')] or [0])
first = None
for h in s['hist']:
    if h['type'] != 'aliases':
        continue
    cur = [x[0] for x in h['state'].get(w['alias'], [])]
    if len(cur) != 1:
        sys.exit(1)          # 별칭이 비거나 두 인덱스를 함께 가리킨 순간이 있었다
    if cur == [w['new']] and first is None:
        first = h['t']
if first is None or not end or first < end:
    sys.exit(1)
''')

b.nt('매핑을 바꾼 새 인덱스로 reindex 하고 별칭 옮기기',
     INTRO + '\n\n'
     '상품 검색 앱은 별칭(`_cat/aliases?v` 로 확인)으로 상품 인덱스를 씁니다. 그런데 `sku` 가 `text` 로 매핑되어 있어 SKU 로 정확히 찾거나 집계할 수 없습니다. '
     '이미 만든 필드의 타입은 바꿀 수 없으니(`PUT _mapping` 은 400), 새 인덱스로 옮깁니다.\n\n'
     '1. 지금 인덱스 이름의 버전 숫자를 하나 올린 새 인덱스(예: `items-v2` → `items-v3`)를 **먼저 만듭니다**. 매핑은 지금 인덱스와 같게 하되 `sku` 만 `keyword` 로 합니다.\n'
     '2. `POST _reindex?wait_for_completion=false` 로 복사를 시작합니다. 응답의 `task` 값으로 `GET _tasks/<task>` 를 불러 `"completed":true` 가 될 때까지 지켜봅니다. '
     '기다리는(동기) reindex 는 쓰지 않습니다. 큰 인덱스면 요청이 끝나기 전에 연결이 끊기거나 시간 초과가 납니다.\n'
     '3. 문서 수가 같은지 `_count` 로 맞춰 본 뒤, **요청 하나로** 별칭을 옛 인덱스에서 빼고 새 인덱스에 붙입니다. 옛 인덱스는 되돌릴 때를 위해 지우지 않습니다.',
     '대상 인덱스를 미리 만들지 않고 reindex 하면 자동으로 만들어지는데, 그때 매핑은 원본 매핑이 아니라 문서 값으로 추론한 동적 매핑입니다. `_aliases` 의 `actions` 배열에 remove 와 add 를 함께 넣으면 한 번에 적용됩니다.',
     "curl -s '127.0.0.1:9200/_cat/aliases?v'\n"
     "A=$(curl -s '127.0.0.1:9200/_cat/aliases?h=alias' | head -1); OLD=$(curl -s \"127.0.0.1:9200/_cat/aliases/$A?h=index\")\n"
     "NEW=$(echo \"$OLD\" | awk -F-v '{print $1 \"-v\" $2+1}')\n"
     "curl -s \"127.0.0.1:9200/$OLD/_mapping?pretty\"\n"
     "curl -s \"127.0.0.1:9200/$OLD/_mapping\" | python3 -c 'import json,sys; m=list(json.load(sys.stdin).values())[0][\"mappings\"]; m[\"properties\"][\"sku\"]={\"type\":\"keyword\"}; print(json.dumps({\"mappings\": m}))' > /tmp/new.json\n"
     "curl -s -X PUT " + CT + " \"127.0.0.1:9200/$NEW\" -d @/tmp/new.json\n"
     "T=$(curl -s -X POST " + CT + " '127.0.0.1:9200/_reindex?wait_for_completion=false' -d \"{\\\"source\\\": {\\\"index\\\": \\\"$OLD\\\"}, \\\"dest\\\": {\\\"index\\\": \\\"$NEW\\\"}}\" | python3 -c 'import json,sys; print(json.load(sys.stdin)[\"task\"])')\n"
     "until curl -s \"127.0.0.1:9200/_tasks/$T\" | grep -q '\"completed\":true'; do sleep 1; done\n"
     "curl -s -X POST \"127.0.0.1:9200/$NEW/_refresh\" >/dev/null; curl -s \"127.0.0.1:9200/$OLD/_count\"; curl -s \"127.0.0.1:9200/$NEW/_count\"; echo\n"
     "curl -s -X POST " + CT + " 127.0.0.1:9200/_aliases -d \"{\\\"actions\\\": [{\\\"remove\\\": {\\\"index\\\": \\\"$OLD\\\", \\\"alias\\\": \\\"$A\\\"}}, {\\\"add\\\": {\\\"index\\\": \\\"$NEW\\\", \\\"alias\\\": \\\"$A\\\"}}]}\"\n\n"
     "# 큰 reindex 를 기다리는 요청으로 돌리면 연결이 끊겨도 작업은 계속 돈다. 비동기로 돌리고 task id 로 진행(status.created/total)과 완료를 본다\n"
     "# 별칭 remove·add 를 따로 보내면 그 사이에 별칭이 비어 앱이 404 를 받는다. actions 한 요청은 한 번에 적용된다",
     S1,
     [chk('새 인덱스의 매핑이 sku 만 keyword 로 바뀌었다', C1a),
      chk('비동기 reindex 작업이 끝나 문서 수가 같다', C1b),
      chk('작업이 끝난 뒤 별칭이 끊김 없이 새 인덱스로만 옮겨졌다', C1c)])

# ---------- 2. 삭제 문서 비율이 높은 인덱스만 expunge
S2 = es_setup(r'''
S = new_state('cms-prod')
ns = ['es-data-1', 'es-data-2']
for i, n in enumerate(ns):
    add_node(S, n, '10.0.7.%d' % (11 + i), 800, 60)
pool = ['articles', 'comments', 'drafts', 'tags', 'authors', 'media', 'revisions', 'sessions', 'pages', 'menus']
r.shuffle(pool)
specs = []
for nm in pool[:2]:
    specs.append((nm, r.uniform(0.32, 0.55), r.randint(60000, 400000)))
specs.append((pool[2], r.uniform(0.30, 0.31) if r.random() < 0.5 else r.uniform(0.33, 0.6), r.randint(20000, 90000)))
specs.append((pool[3], r.uniform(0.11, 0.15), r.randint(6000000, 9000000)))      # 삭제 수는 가장 크지만 비율은 낮다
specs.append((pool[4], r.uniform(0.26, 0.29), r.randint(100000, 300000)))       # 기준 바로 아래
for nm in pool[5:8]:
    specs.append((nm, r.uniform(0.0, 0.08), r.randint(50000, 900000)))
want = []
for k, (nm, ratio, docs) in enumerate(specs):
    dl = int(docs * ratio / (1 - ratio))
    add_index(S, nm, spread(ns, r.choice([1, 2]), 1, k), docs, deleted=dl, avg=r.randint(500, 1500))
    if dl / float(docs + dl) >= 0.30:
        want.append(nm)
lab('fm', {'want': sorted(want), 'all': sorted(n for n, _, _ in specs)})
''')

C2a = es_check(r'''
w = lab('fm')
s = state()
for n in w['want']:
    ix = s['indices'].get(n)
    if not ix or sum(ix['sdel']) != 0:
        sys.exit(1)
''')
C2b = es_check(r'''
w = lab('fm')
s = state()
if set(s['indices']) != set(w['all']):
    sys.exit(1)
done = set()
for h in s['hist']:
    if h['type'] == 'forcemerge':
        done |= set(h['indices'])
if done - set(w['want']):
    sys.exit(1)
''')

b.nt('_cat/indices 로 삭제 문서가 많은 인덱스만 골라 정리하기',
     INTRO + '\n\n'
     '문서를 자주 고치거나 지우는 CMS 클러스터입니다. Elasticsearch 는 문서를 지우거나 고칠 때 바로 없애지 않고 "삭제 표시"만 해 두었다가 세그먼트 병합 때 없앱니다. '
     '그래서 디스크와 검색 비용이 늘어납니다.\n\n'
     '삭제 표시 문서가 **전체(`docs.count + docs.deleted`)의 30% 이상**인 인덱스만 골라 `POST 인덱스/_forcemerge?only_expunge_deletes=true` 로 정리하세요. '
     '그 밖의 인덱스는 병합하지 않습니다(강제 병합은 I/O 를 많이 쓰는 작업입니다).\n\n'
     '`_cat/indices` 는 `h=열,열`(고를 열), `s=열:desc`(정렬), `bytes=b`(크기를 바이트 숫자로), `v`(머리 줄)를 받습니다.',
     '`docs.deleted` 가 큰 순서로만 고르면 문서가 아주 많은 인덱스가 앞에 옵니다. 비율로 따지세요. 인덱스 여러 개는 쉼표로 이어 한 요청에 보낼 수 있습니다.',
     "curl -s '127.0.0.1:9200/_cat/indices?v&h=index,docs.count,docs.deleted,store.size&s=docs.deleted:desc'\n"
     "T=$(curl -s '127.0.0.1:9200/_cat/indices?h=index,docs.count,docs.deleted' | awk '($2+$3) > 0 && $3 / ($2+$3) >= 0.30 {print $1}' | paste -sd, -)\n"
     "echo \"$T\"\n"
     "curl -s -X POST \"127.0.0.1:9200/$T/_forcemerge?only_expunge_deletes=true\"\n"
     "curl -s '127.0.0.1:9200/_cat/indices?v&h=index,docs.count,docs.deleted&s=index'\n\n"
     "# only_expunge_deletes 는 삭제 표시가 많은 세그먼트만 다시 써서 지운다(max_num_segments=1 처럼 전부를 하나로 합치지 않는다)\n"
     "# 계속 쓰는 인덱스를 하나로 합쳐 두면 다음 병합 때 큰 세그먼트가 또 생기니, 강제 병합은 쓰기가 끝난 인덱스에 주로 한다",
     S2,
     [chk('비율이 높은 인덱스의 삭제 표시 문서가 정리됐다', C2a),
      chk('다른 인덱스는 병합하지 않았다', C2b)])

# ---------- 3. 대량 색인 동안 refresh·replica 끄고 되돌리기
S3 = es_setup(r'''
S = new_state('search-prod')
ns = ['es-data-1', 'es-data-2']
for i, n in enumerate(ns):
    add_node(S, n, '10.0.8.%d' % (11 + i), 800, 60)
name = r.choice(['catalog-2026', 'listings-2026', 'goods-2026'])
add_index(S, name, spread(ns, 2, 1), 0, avg=800, created=NOW - 3600000, settings={'index.refresh_interval': '1s'},
          mappings={'properties': {'sku': {'type': 'keyword'}, 'title': {'type': 'text'}, 'price': {'type': 'long'}}})
add_index(S, 'orders-2026.12', spread(ns, 1, 1, 1), r.randint(100000, 300000))
os.makedirs('/srv/es/batches')
total = 0
for k in range(r.randint(5, 7)):
    n = r.randint(250, 400)
    total += n
    with open('/srv/es/batches/b%02d.ndjson' % (k + 1), 'w') as f:
        for i in range(n):
            f.write(json.dumps({'index': {'_id': 'p%d-%d' % (k, i)}}) + '\n')
            f.write(json.dumps({'sku': 'SKU-%06d' % r.randint(0, 999999), 'title': 'item %d' % i, 'price': r.randint(1, 500) * 100}) + '\n')
open('/srv/es/load.sh', 'w').write('#!/bin/sh\n# 상품 대량 적재: batches/ 의 묶음을 차례로 _bulk 로 보낸다\nfor f in /srv/es/batches/*.ndjson; do\n'
                                    '  curl -s -H "Content-Type: application/x-ndjson" -X POST 127.0.0.1:9200/%s/_bulk --data-binary @$f | grep -o \'"errors":[a-z]*\'\n'
                                    'done\n' % name)
os.chmod('/srv/es/load.sh', 0o755)
lab('bulk', {'index': name, 'total': total})
''')

C3a = es_check(r'''
w = lab('bulk')
s = state()
bs = [h for h in s['hist'] if h['type'] in ('bulk', 'write') and h['index'] == w['index']]
if sum(h['n'] for h in bs) < w['total'] or any(h['refresh'] != '-1' or h['replicas'] != '0' for h in bs):
    sys.exit(1)
''')
C3b = es_check(r'''
w = lab('bulk')
s = settle(lambda s: all(started(ix) for ix in s['indices'].values()), 3)
ix = s['indices'][w['index']]
if ix['settings'].get('index.refresh_interval', '1s') != '1s' or ix['settings'].get('index.number_of_replicas') != '1':
    sys.exit(1)
if len(ix['copies']) != 4 or not started(ix):
    sys.exit(1)
''')
C3c = es_check(r'''
w = lab('bulk')
st, r = api('GET', '/%s/_count' % w['index'])
if st != 200 or r['count'] != w['total']:
    sys.exit(1)
''')

b.nt('대량 색인 동안 refresh 와 replica 를 끄고 끝나면 되돌리기',
     INTRO + '\n\n'
     '새 상품 인덱스에 묶음 파일 여러 개를 한꺼번에 넣습니다. 넣는 스크립트는 `/srv/es/load.sh` 입니다(내용을 열어 어느 인덱스에 넣는지 확인하세요). '
     '그대로 돌리면 1초마다 refresh 로 새 세그먼트를 만들고, 문서마다 replica 에도 똑같이 색인해 느립니다.\n\n'
     '1. 적재 **전에** 그 인덱스의 `index.refresh_interval` 을 `-1`(끄기), `index.number_of_replicas` 를 `0` 으로 바꿉니다.\n'
     '2. `sh /srv/es/load.sh` 로 적재합니다(오류 없이 `"errors":false` 만 나와야 합니다).\n'
     '3. 끝나면 **원래 값**(`_settings` 로 미리 적어 두세요)으로 되돌리고, replica 가 다 복사되어 인덱스가 green 이 될 때까지 기다립니다. 넣은 문서가 모두 검색되는지 `_count` 로 확인합니다.',
     '인덱스 설정은 `PUT 인덱스/_settings` 에 `{"index": {"키": 값}}` 으로 바꿉니다. 되돌린 뒤 `_cluster/health/인덱스?wait_for_status=green&timeout=30s` 로 기다릴 수 있습니다. refresh 를 꺼 둔 동안 넣은 문서는 refresh 전까지 검색에 안 보입니다.',
     "cat /srv/es/load.sh\n"
     "I=$(grep -o '9200/[a-z0-9-]*' /srv/es/load.sh | cut -d/ -f2)\n"
     "curl -s \"127.0.0.1:9200/$I/_settings?pretty&flat_settings=true\" | grep -E 'refresh|replicas'\n"
     "curl -s -X PUT " + CT + " \"127.0.0.1:9200/$I/_settings\" -d '{\"index\": {\"refresh_interval\": \"-1\", \"number_of_replicas\": 0}}'\n"
     "sh /srv/es/load.sh\n"
     "curl -s -X PUT " + CT + " \"127.0.0.1:9200/$I/_settings\" -d '{\"index\": {\"refresh_interval\": \"1s\", \"number_of_replicas\": 1}}'\n"
     "curl -s -X POST \"127.0.0.1:9200/$I/_refresh\" >/dev/null\n"
     "curl -s \"127.0.0.1:9200/_cluster/health/$I?wait_for_status=green&timeout=30s&pretty\" | grep status\n"
     "curl -s \"127.0.0.1:9200/$I/_count\"\n\n"
     "# replica 0 으로 넣은 뒤 1 로 올리면 replica 는 문서를 다시 색인하지 않고 primary 의 세그먼트 파일을 복사해 만든다(그래서 빠르다)\n"
     "# 끄고 잊는 것이 가장 흔한 사고다. refresh 가 꺼져 있으면 새 문서가 계속 안 보이고, replica 0 이면 노드 하나만 죽어도 데이터를 잃는다",
     S3,
     [chk('모든 묶음을 refresh 와 replica 를 끈 상태에서 넣었다', C3a),
      chk('설정을 원래 값으로 되돌리고 replica 까지 배치됐다', C3b),
      chk('넣은 문서가 모두 검색된다', C3c)])

# ---------- 4. 조건부 롤오버를 여러 별칭에
S4 = es_setup(r'''
S = new_state('logs-prod')
ns = ['es-data-1', 'es-data-2', 'es-data-3']
for i, n in enumerate(ns):
    add_node(S, n, '10.0.9.%d' % (11 + i), 4000, 100)
kinds = ['app-logs', 'audit-logs', 'access-logs']
r.shuffle(kinds)
age_one, size_one, none_one = kinds
plan = {}
for k, al in enumerate(kinds):
    S['templates'][al] = {'index_patterns': [al + '-*'], 'priority': 100, 'template': {'settings': {'number_of_shards': 2, 'number_of_replicas': 1}}}
    num = r.randint(3, 12)
    for j in range(num - 2, num + 1):
        nm = '%s-%06d' % (al, j)
        last = j == num
        if not last:
            add_index(S, nm, spread(ns, 2, 1, j), r.randint(20000000, 40000000), avg=2000, created=NOW - (num - j + 1) * 8 * DAY,
                      aliases={al: {'is_write_index': False}})
            continue
        if al == age_one:
            created, shard_gb = NOW - r.randint(8 * 24 + 2, 10 * 24) * 3600000, r.uniform(8, 25)
        elif al == size_one:
            created, shard_gb = NOW - r.randint(30, 100) * 3600000, r.uniform(41, 49)
        else:
            created, shard_gb = NOW - r.randint(2 * 24, 6 * 24) * 3600000, r.uniform(15, 37)
        docs = int(shard_gb * GB / 2000) * 2
        add_index(S, nm, spread(ns, 2, 1, j), docs, avg=2000, created=created, aliases={al: {'is_write_index': True}})
        plan[al] = {'old': nm, 'new': '%s-%06d' % (al, j + 1), 'roll': al != none_one}
lab('ro', plan)
''')

C4a = es_check(r'''
plan = lab('ro')
s = state()
for al, p in plan.items():
    new = s['indices'].get(p['new'])
    old = s['indices'][p['old']]
    if p['roll']:
        if not new or new['aliases'].get(al, {}).get('is_write_index') is not True or old['aliases'].get(al, {}).get('is_write_index') is not False:
            sys.exit(1)
    elif new is not None or old['aliases'].get(al, {}).get('is_write_index') is not True:
        sys.exit(1)
''')
C4b = es_check(r'''
plan = lab('ro')
s = state()
want = {'max_age': 7 * 86400000, 'max_primary_shard_size': 40 * 1024 ** 3}
for al, p in plan.items():
    hs = [h for h in s['hist'] if h['type'] == 'rollover' and h['alias'] == al and not h['dry']]
    if not hs or any(h['conds'] != want for h in hs):
        sys.exit(1)
''')

b.nt('같은 조건으로 여러 별칭 롤오버하기',
     INTRO + '\n\n'
     '로그 별칭 세 개(`app-logs`, `audit-logs`, `access-logs`)는 각각 쓰기 인덱스(`is_write_index: true`) 하나에 쓰고, 옛 인덱스들도 별칭에 남아 검색됩니다. '
     '팀 규칙은 **"쓰기 인덱스가 만들어진 지 7일이 지났거나, primary 샤드 하나가 40GB 이상이면 새 인덱스로 넘긴다"** 입니다. '
     'ILM 을 붙이기 전까지는 사람이 같은 요청을 보내기로 했습니다.\n\n'
     '세 별칭 모두에 **이 조건을 담은 롤오버 요청**(`POST 별칭/_rollover`)을 보내세요. 조건에 맞는 별칭만 넘어가고 나머지는 그대로여야 합니다. '
     '조건 없이 보낸 롤오버는 무조건 넘어가니 주의하세요.\n\n'
     '- 롤오버 본문: `{"conditions": {"조건": 값, ...}}`. 조건 이름은 `max_age`, `max_docs`, `max_primary_shard_size` 등이고, 값은 `7d`, `40gb` 처럼 단위를 붙입니다.\n'
     '- 응답의 `conditions` 에 조건마다 맞았는지(`true`/`false`), `rolled_over` 에 넘어갔는지가 나옵니다. `?dry_run` 을 붙이면 실제로 넘기지 않고 판단만 봅니다.\n'
     '- 인덱스의 나이·샤드 크기는 `_cat/indices?v&h=index,creation.date.string,pri,pri.store.size` 와 `_cat/shards` 로 볼 수 있습니다.',
     '조건이 여럿이면 하나만 맞아도 넘어갑니다(max_* 끼리는 "또는"). 새 인덱스 이름은 옛 이름 끝 숫자를 하나 올려 자동으로 정해집니다.',
     "curl -s '127.0.0.1:9200/_cat/aliases?v&s=alias,index'\n"
     "curl -s '127.0.0.1:9200/_cat/indices/*-logs-*?v&h=index,creation.date.string,pri,pri.store.size&s=index'\n"
     "for A in app-logs audit-logs access-logs; do\n"
     "  curl -s -X POST " + CT + " \"127.0.0.1:9200/$A/_rollover?pretty\" -d '{\"conditions\": {\"max_age\": \"7d\", \"max_primary_shard_size\": \"40gb\"}}' | grep -E 'new_index|rolled_over|max_'\n"
     "done\n"
     "curl -s '127.0.0.1:9200/_cat/aliases?v&s=alias,index'\n\n"
     "# max_primary_shard_size 는 primary 샤드 하나의 크기를 본다. 인덱스 전체 크기(max_size)는 샤드 수에 따라 뜻이 달라져 요즘은 샤드 기준을 권한다\n"
     "# is_write_index 가 true 인 별칭은 롤오버 뒤 옛 인덱스를 false 로 남겨 계속 검색되게 한다",
     S4,
     [chk('조건에 맞는 별칭만 새 쓰기 인덱스로 넘어갔다', C4a),
      chk('세 별칭 모두에 규칙대로의 조건을 담아 보냈다', C4b)])

# ---------- 5. 노드를 빼기 전에 exclude 로 비우기
S5 = es_setup(r'''
S = new_state('shop-prod')
ns = ['es-data-1', 'es-data-2', 'es-data-3']
for i, n in enumerate(ns):
    add_node(S, n, '10.0.10.%d' % (11 + i), 600, r.randint(40, 80))
out = r.choice(ns)
names = ['orders-2026.11', 'orders-2026.12', 'customers', 'products-v4', 'reviews']
for k, nm in enumerate(names):
    add_index(S, nm, spread(ns, r.choice([2, 3]), 1, k), r.randint(100000, 600000), avg=1200)
mt = r.choice(['metrics-cache', 'geo-lookup'])
add_index(S, mt, spread(ns, 1, 2), r.randint(5000, 20000), avg=900)
reps = {n: ix['settings']['index.number_of_replicas'] for n, ix in S['indices'].items()}
open('/srv/es/DRAIN_NODE', 'w').write(out + '\n')
lab('drain', {'node': out, 'mt': mt, 'reps': reps, 'uuids': {n: ix['uuid'] for n, ix in S['indices'].items()}})
''')

C5a = es_check(r'''
w = lab('drain')
s = state()
v = s['transient'].get('cluster.routing.allocation.exclude._name', s['persistent'].get('cluster.routing.allocation.exclude._name', ''))
if w['node'] not in [x.strip() for x in v.split(',')]:
    sys.exit(1)
if any(c['node'] == w['node'] or (c.get('reloc') or {}).get('to') == w['node'] for ix in s['indices'].values() for c in ix['copies']):
    sys.exit(1)
''')
C5b = es_check(r'''
w = lab('drain')
s = settle(lambda s: all(started(ix) for ix in s['indices'].values()), 3)
if {n: ix['uuid'] for n, ix in s['indices'].items()} != w['uuids']:
    sys.exit(1)
for n, ix in s['indices'].items():
    rep = ix['settings'].get('index.number_of_replicas')
    if n == w['mt']:
        if rep not in ('1',):
            sys.exit(1)
    elif rep != w['reps'][n]:
        sys.exit(1)
    if not started(ix):
        sys.exit(1)
''')

b.nt('노드를 빼기 전에 샤드를 다른 노드로 비우기',
     INTRO + '\n\n'
     '데이터 노드 셋 중 하나를 장비 교체로 뺍니다. 빼는 노드 이름은 `/srv/es/DRAIN_NODE` 에 있습니다. 그냥 끄면 그 노드의 샤드가 한꺼번에 미할당이 되어 yellow 가 되고 복구가 몰리므로, '
     '**끄기 전에 샤드를 다른 노드로 옮겨 그 노드를 비웁니다.**\n\n'
     '1. 클러스터 설정 `cluster.routing.allocation.exclude._name` 에 그 노드를 넣습니다(`PUT _cluster/settings`, `persistent`).\n'
     '2. 샤드가 옮겨지는 동안 `_cat/allocation?v`, `_cat/shards`, `_cluster/health` 로 지켜봅니다.\n'
     '3. 끝까지 옮겨지지 않는 샤드가 있으면 `_cluster/allocation/explain` 에 그 샤드를 지정해(`"primary"`, `"current_node"` 포함) 이유를 읽고, '
     '**노드 둘로도 운영할 수 있게** 그 인덱스 설정을 고칩니다.\n\n'
     '끝 상태: 그 노드에 샤드가 하나도 없고 클러스터가 green 이어야 합니다. 인덱스를 지우거나, 다른 인덱스의 replica 수를 바꾸지 않습니다. 고치는 인덱스도 replica 는 1 개를 유지합니다(0 으로 줄이지 않습니다).',
     '같은 샤드의 복사본은 한 노드에 둘 이상 둘 수 없습니다. 복사본이 노드 수보다 많아지면 어떻게 되는지 생각해 보세요.',
     "N=$(cat /srv/es/DRAIN_NODE)\n"
     "curl -s -X PUT " + CT + " 127.0.0.1:9200/_cluster/settings -d \"{\\\"persistent\\\": {\\\"cluster.routing.allocation.exclude._name\\\": \\\"$N\\\"}}\"\n"
     "curl -s '127.0.0.1:9200/_cluster/health?wait_for_no_relocating_shards=true&timeout=60s' >/dev/null\n"
     "curl -s '127.0.0.1:9200/_cat/allocation?v&h=node,shards'\n"
     "curl -s \"127.0.0.1:9200/_cat/shards?v\" | grep \" $N\\$\"\n"
     "I=$(curl -s '127.0.0.1:9200/_cat/shards?h=index,prirep,node' | awk -v n=\"$N\" '$3==n{print $1; exit}')\n"
     "P=$(curl -s '127.0.0.1:9200/_cat/shards?h=index,prirep,node' | awk -v n=\"$N\" '$3==n{print ($2==\"p\") ? \"true\" : \"false\"; exit}')\n"
     "curl -s " + CT + " '127.0.0.1:9200/_cluster/allocation/explain?pretty' -d \"{\\\"index\\\": \\\"$I\\\", \\\"shard\\\": 0, \\\"primary\\\": $P, \\\"current_node\\\": \\\"$N\\\"}\" | grep -E 'can_|explanation' | head\n"
     "curl -s \"127.0.0.1:9200/$I/_settings?flat_settings=true\"; echo\n"
     "curl -s -X PUT " + CT + " \"127.0.0.1:9200/$I/_settings\" -d '{\"index\": {\"number_of_replicas\": 1}}'\n"
     "curl -s '127.0.0.1:9200/_cluster/health?wait_for_status=green&wait_for_no_relocating_shards=true&timeout=60s&pretty' | grep -E 'status|relocating'\n"
     "curl -s '127.0.0.1:9200/_cat/allocation?v&h=node,shards'\n\n"
     "# replica 2(복사본 3개)인 인덱스는 노드가 둘이면 세 번째 복사본을 둘 곳이 없어(same_shard) exclude 된 노드에 그대로 남는다\n"
     "# 노드를 다 뺀 뒤에는 exclude 설정을 null 로 지운다. 남겨 두면 같은 이름으로 새 노드를 붙였을 때 샤드가 가지 않는다",
     S5,
     [chk('빼는 노드를 exclude 하고 그 노드가 비었다', C5a),
      chk('클러스터가 green 이고 다른 인덱스의 replica 는 그대로다', C5b)])

b.fill('reindex 를 기다리지 않고 작업 ID 받기',
       '문서 수천만 건을 reindex 합니다. 요청이 끝날 때까지 터미널을 붙잡지 않고, 작업 ID 만 받아 나중에 `GET _tasks/<id>` 로 진행을 보려면 주소를 어떻게 쓸까요?',
       '요청이 작업 완료까지 기다릴지 정하는 파라미터입니다.',
       'POST _reindex?{0}=false',
       ['wait_for_completion', 'refresh', 'slices', 'requests_per_second'], [0],
       '`wait_for_completion=false` 를 주면 바로 `{"task":"노드ID:번호"}` 를 돌려주고 작업은 뒤에서 돕니다. 끝난 결과는 `.tasks` 인덱스에 남아 `GET _tasks/<id>` 의 `response` 로 볼 수 있습니다. '
       '`refresh` 는 끝난 뒤 대상 인덱스를 refresh 할지, `slices` 는 몇 갈래로 나눠 병렬로 돌릴지, `requests_per_second` 는 속도 제한입니다.')

b.choice('is_write_index 없이 인덱스 하나만 가리키는 별칭을 롤오버하면',
         '`web-logs` 별칭이 `web-logs-000004` 하나만 가리키고, `is_write_index` 는 적혀 있지 않습니다. 앱은 쓰기와 검색 모두 이 별칭으로 합니다. 여기에 롤오버가 일어나면 어떻게 될까요?',
         '롤오버가 별칭을 "옮기는지", "더하는지"는 is_write_index 를 적었는지에 따라 다릅니다.',
         ['별칭이 새 인덱스로 옮겨가 옛 인덱스 문서가 별칭 검색에서 빠진다',
          '별칭이 두 인덱스를 모두 가리키고 새 인덱스에 쓰기 표시가 붙는다',
          '쓰기 인덱스가 정해져 있지 않아 롤오버가 400 오류로 거절된다',
          '옛 인덱스는 읽기 전용 블록이 걸린 채 별칭에 남고 쓰기만 넘어간다'], 0,
         '`is_write_index` 를 적지 않은 단일 인덱스 별칭은 롤오버 때 옛 인덱스에서 빠지고 새 인덱스로 **옮겨집니다**. 그래서 별칭으로 검색하던 앱은 옛 데이터를 못 보게 됩니다. '
         '`is_write_index: true` 를 적어 두면 옛 인덱스는 `false` 로 남고 새 인덱스가 `true` 가 되어 읽기는 둘 다, 쓰기는 새 쪽으로 갑니다. '
         '인덱스가 하나뿐이면 쓰기 대상이 분명해서 거절되지 않고, 롤오버는 블록을 걸지 않습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''curl -s '127.0.0.1:9200/_cat/aliases?v'
curl -s '127.0.0.1:9200/catalog-v4/_mapping?pretty'

# 새 인덱스를 먼저 만든다. 매핑은 그대로 옮기고 sku 만 keyword 로 바꾼다
curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/catalog-v5 -d '{"mappings": {"properties": {
  "sku": {"type": "keyword"},
  "name": {"type": "text"},
  "brand": {"type": "keyword"},
  "category": {"type": "text", "fields": {"keyword": {"type": "keyword", "ignore_above": 256}}},
  "price": {"type": "long"},
  "stock": {"type": "integer"},
  "updated_at": {"type": "date"}
}}}'; echo

# 복사를 시작하면 응답에 작업 ID 가 나온다. T 에 담아 둔다
T=$(curl -s -X POST -H 'Content-Type: application/json' '127.0.0.1:9200/_reindex?wait_for_completion=false' -d '{"source": {"index": "catalog-v4"}, "dest": {"index": "catalog-v5"}}' | cut -d'"' -f4)
echo $T

# completed 가 true 가 될 때까지 몇 초 간격으로 본다
sleep 5; curl -s "127.0.0.1:9200/_tasks/$T?pretty" | grep -E '"(completed|total|created)"'
sleep 5; curl -s "127.0.0.1:9200/_tasks/$T?pretty" | grep '"completed"'

# 문서 수가 같은지 본다
curl -s -X POST 127.0.0.1:9200/catalog-v5/_refresh; echo
curl -s 127.0.0.1:9200/catalog-v4/_count; curl -s 127.0.0.1:9200/catalog-v5/_count; echo

# 별칭은 한 요청으로 옮긴다
curl -s -X POST -H 'Content-Type: application/json' 127.0.0.1:9200/_aliases -d '{"actions": [
  {"remove": {"index": "catalog-v4", "alias": "catalog"}},
  {"add": {"index": "catalog-v5", "alias": "catalog"}}]}'; echo

# 큰 reindex 를 기다리는 요청으로 돌리면 연결이 끊겨도 작업은 계속 돈다. 비동기로 돌리고 task id 로 진행(status.created/total)과 완료를 본다
# 별칭 remove·add 를 따로 보내면 그 사이에 별칭이 비어 앱이 404 를 받는다. actions 한 요청은 한 번에 적용된다''',
    2: EX + '''curl -s '127.0.0.1:9200/_cat/indices?v&h=index,docs.count,docs.deleted&s=docs.deleted:desc'

# 비율을 계산해 붙여 본다. 둘째 열이 docs.count, 셋째 열이 docs.deleted 다
curl -s '127.0.0.1:9200/_cat/indices?h=index,docs.count,docs.deleted' | awk '{print $1, $3 / ($2 + $3)}'

# 0.3 이상인 인덱스만 정리한다
curl -s -X POST '127.0.0.1:9200/pages,revisions,sessions/_forcemerge?only_expunge_deletes=true'; echo
curl -s '127.0.0.1:9200/_cat/indices?v&h=index,docs.count,docs.deleted&s=index'

# only_expunge_deletes 는 삭제 표시가 많은 세그먼트만 다시 써서 지운다(max_num_segments=1 처럼 전부를 하나로 합치지 않는다)
# 계속 쓰는 인덱스를 하나로 합쳐 두면 다음 병합 때 큰 세그먼트가 또 생기니, 강제 병합은 쓰기가 끝난 인덱스에 주로 한다''',
    3: EX + '''# 어느 인덱스에 넣는지, 지금 값이 얼마인지 본다
cat /srv/es/load.sh
curl -s '127.0.0.1:9200/catalog-2026/_settings?pretty&flat_settings=true' | grep -E 'refresh|replicas'

# 적재하는 동안만 끈다
curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/catalog-2026/_settings -d '{"index": {"refresh_interval": "-1", "number_of_replicas": 0}}'; echo
sh /srv/es/load.sh

# 처음에 본 값으로 되돌린다
curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/catalog-2026/_settings -d '{"index": {"refresh_interval": "1s", "number_of_replicas": 1}}'; echo
curl -s '127.0.0.1:9200/_cluster/health/catalog-2026?wait_for_status=green&timeout=30s&pretty' | grep status
curl -s -X POST 127.0.0.1:9200/catalog-2026/_refresh; echo
curl -s 127.0.0.1:9200/catalog-2026/_count; echo

# replica 0 으로 넣은 뒤 1 로 올리면 replica 는 문서를 다시 색인하지 않고 primary 의 세그먼트 파일을 복사해 만든다(그래서 빠르다)
# 끄고 잊는 것이 가장 흔한 사고다. refresh 가 꺼져 있으면 새 문서가 계속 안 보이고, replica 0 이면 노드 하나만 죽어도 데이터를 잃는다''',
    5: EX + '''cat /srv/es/DRAIN_NODE
curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/_cluster/settings -d '{"persistent": {"cluster.routing.allocation.exclude._name": "es-data-2"}}'; echo

# 옮기기가 끝날 때까지 기다린 뒤, 그 노드에 남은 샤드를 본다
curl -s '127.0.0.1:9200/_cluster/health?wait_for_no_relocating_shards=true&timeout=60s'; echo
curl -s '127.0.0.1:9200/_cat/shards?v' | grep es-data-2

# 남은 샤드가 왜 못 옮기는지 물어본다. 인덱스와 primary(p 면 true, r 이면 false)는 위에 나온 줄대로, current_node 는 비울 노드 이름으로 적는다
curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/_cluster/allocation/explain?pretty' -d '{"index": "metrics-cache", "shard": 0, "primary": false, "current_node": "es-data-2"}' | grep explanation

# 남은 인덱스는 replica 가 2 라 복사본이 셋이다. 같은 샤드의 복사본은 한 노드에 둘 수 없어 노드 둘로는 자리가 없다
curl -s '127.0.0.1:9200/_cat/indices?v&h=index,pri,rep'
curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/metrics-cache/_settings -d '{"index": {"number_of_replicas": 1}}'; echo

curl -s '127.0.0.1:9200/_cluster/health?wait_for_status=green&wait_for_no_relocating_shards=true&timeout=60s&pretty' | grep -E 'status|relocating'
curl -s '127.0.0.1:9200/_cat/allocation?v&h=node,shards'

# replica 2(복사본 3개)인 인덱스는 노드가 둘이면 세 번째 복사본을 둘 곳이 없어(same_shard) exclude 된 노드에 그대로 남는다
# 노드를 다 뺀 뒤에는 exclude 설정을 null 로 지운다. 남겨 두면 같은 이름으로 새 노드를 붙였을 때 샤드가 가지 않는다''',
})

if __name__ == '__main__':
    preview(b)
