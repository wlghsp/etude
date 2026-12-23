import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from set1466 import es_setup, es_check
# 세트 1467: Elasticsearch 단원 153(운영) 실습 — 색인 파이프라인 손연습. 1457 뒤에 둔다.
# 근거: 문서를 넣기 전에 다듬는 ingest pipeline 은 Elasticsearch 분야 어느 세트에도 없다(62·112·1210·1213·1214·1466 은 넣고 읽기, 71·1019·1211·1457 은 인덱스 수명·운영,
#   113·1115·1212·1230·1456 은 장애). 대량 넣기의 429 는 1115:2 가 "출력 파일로 재전송 요청 만들기"만 하고, 실제로 묶음을 나눠 보내며 거절분만 다시 보내는 손연습은 없다.
# 샌드박스 linux: Elasticsearch 는 없다. 흉내 서버는 set1466.py 의 문서 저장소 확장(set1456 ESOPS + ingest·_bulk·reindex)을 그대로 쓴다. 공유 파일과 1456·1457·1466 원본은 고치지 않았다.
#   응답 꼴은 ES 8.15 를 따른다. 채점은 /_lab/state(흉내 전용)의 문서·파이프라인·기록과, 저장된 파이프라인에 채점용 새 문서를 _simulate 로 돌린 결과를 본다.
# 비교한 세트: 1466(문서 API·_bulk 형식·refresh·동적 매핑·reindex 로 매핑 바꾸기), 1457:1·3(reindex 로 매핑 바꾸기와 별칭, 대량 색인 설정), 1115:1·2(_bulk 응답 읽기·재전송 요청 만들기),
#   1214:2(집계의 time_zone). 겹치지 않는 각도: grok·date·rename·set 파이프라인을 _simulate 로 먼저 맞춰 보고 등록, 날짜 형식이 섞인 로그의 date 프로세서 formats·timezone,
#   묶음 크기를 지키며 429 받은 항목만 다시 보내기(재시도 루프), date_index_name 으로 UTC 날짜 일별 인덱스에 나누기(default_pipeline 로 라우팅),
#   on_failure 로 파싱 실패 문서를 버리지 않고 따로 모으기, reindex 의 dest.pipeline 으로 옛 필드 이름 옮기기.

DOCS = [{"title": "Elasticsearch: Ingest pipelines", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/ingest.html"},
        {"title": "Elasticsearch: Simulate pipeline API", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/simulate-pipeline-api.html"},
        {"title": "Elasticsearch: Grok processor", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/grok-processor.html"},
        {"title": "Elasticsearch: Date processor", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/date-processor.html"},
        {"title": "Elasticsearch: Date index name processor", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/date-index-name-processor.html"},
        {"title": "Elasticsearch: Handling pipeline failures", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/ingest.html#handling-pipeline-failures"},
        {"title": "Elasticsearch: Bulk API (429 and retries)", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/docs-bulk.html"}]

b = SetBuilder(1467, 'Elasticsearch 색인 파이프라인 손연습: grok·date 를 _simulate 로 맞추기, 섞인 날짜 형식, 묶음 나눠 넣고 429 만 다시, UTC 일별 인덱스, 실패 문서 따로 모으기',
               '문서를 넣기 전에 다듬는 ingest pipeline 과 대량 넣기를 Elasticsearch 흉내 서버에 직접 합니다. 접근 로그를 grok·date 로 나누는 파이프라인을 _simulate 로 맞춰 보고 등록하기, '
               '형식이 섞인 시각을 timezone 까지 맞춰 읽기, 묶음 크기를 지키며 429 로 거절된 항목만 다시 보내기, 이벤트를 UTC 날짜 일별 인덱스로 나누기, '
               '파싱에 실패한 문서를 버리지 않고 따로 모으기, reindex 에 파이프라인을 걸어 옛 필드를 옮기기를 합니다.',
               'linux', 'Elasticsearch', 153, 128, '🧪', DOCS, 1467)
b.use_case = '로그·이벤트를 Elasticsearch 에 넣을 때 시각·필드를 넣는 순간 바르게 다듬고, 대량 적재에서 거절·파싱 실패로 문서를 잃지 않게 할 수 있어요.'

INTRO = ('이 실습 환경의 `127.0.0.1:9200` 은 Elasticsearch 8 흉내 서버입니다(노드 하나). 문서를 기억하고 ingest pipeline 을 실제로 실행하며, 응답 꼴과 오류(type·reason·상태 코드)도 같습니다. '
         '본문을 보낼 때는 `-H \'Content-Type: application/json\'`(`_bulk` 는 `application/x-ndjson`)을 붙입니다. '
         '프로세서는 set·rename·remove·lowercase·uppercase·trim·convert·date·date_index_name·grok·append·fail·drop·pipeline 만 알고, `if` 조건과 script 는 실행하지 않습니다.')

# 채점 도우미: 시각 문자열을 epoch ms 로
TS = r'''
import datetime
def ms(v):
    v = str(v).replace('Z', '+00:00')
    return int(datetime.datetime.fromisoformat(v).timestamp() * 1000)
'''

# ---------- 1. grok·date 파이프라인을 _simulate 로 맞춰 보고 등록하기
GEN_LINE = r'''
MONS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
def access(rr, host):
    ip = '%d.%d.%d.%d' % (rr.choice([10, 172, 192, 203]), rr.randint(0, 255), rr.randint(0, 255), rr.randint(1, 254))
    method = rr.choice(['GET', 'GET', 'POST', 'PUT', 'DELETE'])
    path = rr.choice(['/api/items', '/api/orders', '/login', '/static/app.js', '/api/cart']) + rr.choice(['', '?page=%d' % rr.randint(1, 9), '/%d' % rr.randint(1, 999)])
    st = rr.choice([200, 200, 201, 204, 301, 404, 500])
    by = rr.randint(0, 90000)
    d, h, mi, se = rr.randint(1, 28), rr.randint(0, 23), rr.randint(0, 59), rr.randint(0, 59)
    line = '%s - - [%02d/Dec/2026:%02d:%02d:%02d +0900] "%s %s HTTP/1.1" %d %d' % (ip, d, h, mi, se, method, path, st, by)
    utc = datetime.datetime(2026, 12, d, h, mi, se, tzinfo=datetime.timezone.utc) - datetime.timedelta(hours=9)
    want = {'message': line, 'host': {'name': host}, 'client': {'ip': ip}, 'http': {'method': method, 'status': st, 'bytes': by}, 'url': {'path': path},
            'event': {'dataset': 'nginx.access'}, '@timestamp': utc.strftime('%Y-%m-%dT%H:%M:%S.000Z')}
    return {'message': line, 'hostname': host}, want
'''

S1 = es_setup(GEN_LINE + r'''
S = new_state('logs-dev')
single(S)
samples = [access(r, 'web-%02d' % r.randint(1, 9))[0] for _ in range(4)]
json.dump({'docs': [{'_source': s} for s in samples]}, open('/srv/es/samples.json', 'w'), indent=2)
open('/srv/es/WANT.txt', 'w').write("""파이프라인 이름: weblog
들어오는 문서: {"message": "<nginx 접근 로그 한 줄>", "hostname": "web-01"}
나가는 문서(필드 이름과 타입을 그대로):
  message          원래 줄 그대로 둔다
  host.name        hostname 을 옮긴다(hostname 은 남기지 않는다)
  client.ip        요청한 IP (문자열)
  http.method      GET, POST ... (문자열)
  url.path         경로와 쿼리 문자열 (문자열)
  http.status      응답 코드 (정수)
  http.bytes       응답 크기 (정수)
  @timestamp       로그 줄의 [ ] 안 시각을 날짜로 읽은 값
  event.dataset    언제나 "nginx.access"
그 밖의 필드(시각을 뽑느라 만든 임시 필드 등)는 남기지 않는다.
""")
lab('wl', {})
''')

C1a = es_check(TS + 'import random\n' + GEN_LINE + r'''
rr = random.Random()
docs, wants = [], []
for _ in range(6):
    d, w = access(rr, 'web-%02d' % rr.randint(10, 30))
    docs.append({'_source': d})
    wants.append(w)
st, r = api('POST', '/_ingest/pipeline/weblog/_simulate', {'docs': docs})
if st != 200:
    sys.exit(1)
for got, w in zip(r['docs'], wants):
    src = (got or {}).get('doc', {}).get('_source')
    if not src or '@timestamp' not in src:
        sys.exit(1)
    if ms(src.pop('@timestamp')) != ms(w.pop('@timestamp')):
        sys.exit(1)
    if src != w:
        sys.exit(1)
''')
C1b = es_check(r'''
s = state()
puts = [h['t'] for h in s['hist'] if h['type'] == 'pipeline' and h['id'] == 'weblog']
sims = [h['t'] for h in s['hist'] if h['type'] == 'simulate' and h['pipeline'] is None]
if not puts or not sims or min(sims) > min(puts):
    sys.exit(1)
''')

b.nt('grok·date 파이프라인을 _simulate 로 맞춰 보고 등록하기',
     INTRO + '\n\n'
     'nginx 접근 로그를 한 줄씩 `{"message": ..., "hostname": ...}` 로 보내는 수집기가 있습니다. 넣는 순간 필드로 나누는 파이프라인 `weblog` 를 만드세요. '
     '나가야 할 문서 모양은 `/srv/es/WANT.txt`, 시험용 문서는 `_simulate` 본문 꼴로 `/srv/es/samples.json` 에 있습니다.\n\n'
     '1. 파이프라인을 등록하기 **전에** `POST _ingest/pipeline/_simulate` 에 파이프라인 정의(`"pipeline": {...}`)와 시험 문서를 함께 보내 결과를 확인합니다.\n'
     '2. 결과가 맞으면 `PUT _ingest/pipeline/weblog` 로 등록합니다.\n\n'
     '채점은 등록된 `weblog` 에 처음 보는 로그 줄 여러 개를 `_simulate` 로 돌려 WANT.txt 대로 나오는지 봅니다.',
     'grok 에는 `%{IP:client.ip}`, `%{WORD:...}`, `%{URIPATHPARAM:...}`, `%{NUMBER:필드:int}`, `%{HTTPDATE:...}` 같은 패턴이 있고, 필드 이름에 점을 쓰면 객체가 됩니다. '
     '`[17/Dec/2026:09:15:02 +0900]` 꼴의 자바 날짜 패턴은 `dd/MMM/yyyy:HH:mm:ss Z` 입니다. `?verbose` 를 붙이면 프로세서마다 결과를 봅니다.',
     "cat /srv/es/WANT.txt; head -12 /srv/es/samples.json\n"
     "cat > /tmp/pl.json <<'EOF'\n"
     "{\"description\": \"nginx access log\", \"processors\": [\n"
     "  {\"grok\": {\"field\": \"message\", \"patterns\": [\"%{IP:client.ip} - - \\\\[%{HTTPDATE:tmp_ts}\\\\] \\\"%{WORD:http.method} %{URIPATHPARAM:url.path} HTTP/%{NUMBER}\\\" %{NUMBER:http.status:int} %{NUMBER:http.bytes:int}\"]}},\n"
     "  {\"date\": {\"field\": \"tmp_ts\", \"formats\": [\"dd/MMM/yyyy:HH:mm:ss Z\"]}},\n"
     "  {\"remove\": {\"field\": \"tmp_ts\"}},\n"
     "  {\"rename\": {\"field\": \"hostname\", \"target_field\": \"host.name\"}},\n"
     "  {\"set\": {\"field\": \"event.dataset\", \"value\": \"nginx.access\"}}\n"
     "]}\n"
     "EOF\n"
     "python3 -c 'import json; p=json.load(open(\"/tmp/pl.json\")); d=json.load(open(\"/srv/es/samples.json\")); d[\"pipeline\"]=p; print(json.dumps(d))' > /tmp/sim.json\n"
     "curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/_ingest/pipeline/_simulate?pretty' -d @/tmp/sim.json | head -40\n"
     "curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/_ingest/pipeline/weblog -d @/tmp/pl.json; echo\n\n"
     "# 등록 전에 _simulate 로 보면 잘못된 패턴이 실제 문서를 400 으로 막거나 엉뚱한 필드로 굳히는 일을 미리 잡는다\n"
     "# date 프로세서는 줄 안의 +0900 을 읽어 같은 순간(시각)으로 @timestamp 에 저장한다. 시각을 문자열로 남겨 두면 날짜 범위·히스토그램이 안 된다",
     S1,
     [chk('weblog 가 처음 보는 로그 줄도 WANT.txt 대로 나눈다', C1a),
      chk('등록 전에 _simulate 로 정의를 시험했다', C1b)])

# ---------- 2. 날짜 형식이 섞인 로그를 timezone 까지 맞춰 읽기
GEN_T = r'''
def mk_time(rr, kind):
    d, h, mi, se = rr.randint(1, 28), rr.randint(0, 23), rr.randint(0, 59), rr.randint(0, 59)
    loc = datetime.datetime(2026, 12, d, h, mi, se, tzinfo=datetime.timezone.utc)
    if kind == 'iso':
        return loc.strftime('%Y-%m-%dT%H:%M:%SZ'), loc
    utc = loc - datetime.timedelta(hours=9)
    if kind == 'legacy':      # 옛 서버: 한국 시간, 시간대 표시 없음
        return loc.strftime('%Y/%m/%d %H:%M:%S'), utc
    return loc.strftime('%d/') + ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'][11] + loc.strftime('/%Y:%H:%M:%S +0900'), utc
'''

S2 = es_setup(GEN_T + r'''
import datetime
S = new_state('app-dev')
single(S)
S['pipelines'] = {'app-logs': {'description': 'app logs: time -> @timestamp', 'processors': [
    {'date': {'field': 'time', 'formats': ['ISO8601'], 'target_field': '@timestamp'}}, {'remove': {'field': 'time'}}]}}
add_dindex(S, 'app-logs-2026.12', 'es-node-1', [], settings={'index.default_pipeline': 'app-logs'},
           mappings={'properties': {'@timestamp': {'type': 'date'}, 'svc': {'type': 'keyword'}, 'level': {'type': 'keyword'}, 'msg': {'type': 'text'}}})
kinds = ['iso'] * 5 + ['legacy'] * 4 + ['gw'] * 3
r.shuffle(kinds)
svc = {'iso': 'orders', 'legacy': 'billing', 'gw': 'gateway'}
lines, want = [], {}
for i, k in enumerate(kinds):
    t, utc = mk_time(r, k)
    did = 'l%03d' % (i + 1)
    src = {'svc': svc[k], 'level': r.choice(['INFO', 'INFO', 'WARN', 'ERROR']), 'msg': r.choice(['payment done', 'cart updated', 'login ok', 'timeout calling upstream', 'retrying']), 'time': t}
    lines += [json.dumps({'index': {'_id': did}}), json.dumps(src)]
    w = {k2: v for k2, v in src.items() if k2 != 'time'}
    w['@timestamp'] = int(utc.timestamp() * 1000)
    want[did] = w
open('/srv/es/batch.ndjson', 'w').write('\n'.join(lines) + '\n')
open('/srv/es/NOTE.txt', 'w').write('billing 서비스(옛 서버)는 시각을 한국 시간으로, 시간대 표시 없이 찍는다.\ngateway 는 nginx 식 시각을 쓴다.\norders 는 UTC ISO 8601 이다.\n')
lab('dt', {'want': want})
''')

C2a = es_check(TS + r'''
w = lab('dt')
live = state()['indices']['app-logs-2026.12']['live']
if set(live) != set(w['want']):
    sys.exit(1)
for did, exp in w['want'].items():
    src = dict(live[did]['src'])
    if '@timestamp' not in src or ms(src.pop('@timestamp')) != exp['@timestamp']:
        sys.exit(1)
    exp = {k: v for k, v in exp.items() if k != '@timestamp'}
    if src != exp:
        sys.exit(1)
''')
C2b = es_check(TS + r'''
import random
rr = random.Random()
d, h, mi = rr.randint(1, 28), rr.randint(0, 8), rr.randint(0, 59)
cases = [('2026/12/%02d %02d:%02d:07' % (d, h, mi), '2026-12-%02dT%02d:%02d:07+09:00' % (d, h, mi)),
         ('%02d/Dec/2026:%02d:%02d:07 +0900' % (d, h, mi), '2026-12-%02dT%02d:%02d:07+09:00' % (d, h, mi)),
         ('2026-12-%02dT%02d:%02d:07Z' % (d, h, mi), '2026-12-%02dT%02d:%02d:07+00:00' % (d, h, mi))]
st, r = api('POST', '/_ingest/pipeline/app-logs/_simulate', {'docs': [{'_source': {'svc': 'x', 'time': t}} for t, _ in cases]})
if st != 200:
    sys.exit(1)
for got, (_, exp) in zip(r['docs'], cases):
    src = (got or {}).get('doc', {}).get('_source', {})
    if 'time' in src or '@timestamp' not in src or ms(src['@timestamp']) != ms(exp):
        sys.exit(1)
''')

b.nt('형식이 섞인 시각을 timezone 까지 맞춰 읽기',
     INTRO + '\n\n'
     '`app-logs-2026.12` 인덱스는 기본 파이프라인 `app-logs` 가 `time` 필드를 날짜로 읽어 `@timestamp` 에 넣습니다. 서비스 세 곳의 로그 묶음 `/srv/es/batch.ndjson` 을 넣으면 '
     '일부가 실패합니다. 서비스마다 시각 모양이 다르기 때문입니다(`/srv/es/NOTE.txt`).\n\n'
     '1. 파일을 `app-logs-2026.12` 에 `_bulk` 로 넣어 보고, 실패한 항목의 `reason` 을 읽습니다.\n'
     '2. 파이프라인 `app-logs` 를 고쳐 **세 가지 모양을 모두** 바른 시각으로 읽게 합니다. 시간대 표시가 없는 시각은 한국 시간입니다. 다른 프로세서(`time` 지우기)는 그대로 둡니다.\n'
     '3. 묶음을 다시 넣어 모든 로그가 들어가게 합니다.\n\n'
     '채점은 들어간 문서의 `@timestamp` 가 실제 순간과 같은지, 그리고 고친 파이프라인이 세 모양의 새 시각도 바르게 읽는지 봅니다.',
     'date 프로세서의 `formats` 는 여러 개를 차례로 시도합니다. 시간대가 없는 값에 쓸 시간대는 따로 줄 수 있습니다(시간대가 적힌 값에는 영향이 없습니다). '
     '`GET _ingest/pipeline/app-logs` 로 지금 정의를 보고, 고친 정의를 `PUT` 으로 통째로 다시 보냅니다.',
     "cat /srv/es/NOTE.txt\n"
     "curl -s -H 'Content-Type: application/x-ndjson' -X POST 127.0.0.1:9200/app-logs-2026.12/_bulk --data-binary @/srv/es/batch.ndjson | grep -o '\"reason\":\"[^\"]*\"' | sort | uniq -c\n"
     "curl -s '127.0.0.1:9200/_ingest/pipeline/app-logs?pretty'\n"
     "curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/_ingest/pipeline/app-logs -d '{\"description\": \"app logs: time -> @timestamp\", \"processors\": ["
     "{\"date\": {\"field\": \"time\", \"target_field\": \"@timestamp\", \"timezone\": \"Asia/Seoul\", \"formats\": [\"ISO8601\", \"yyyy/MM/dd HH:mm:ss\", \"dd/MMM/yyyy:HH:mm:ss Z\"]}}, "
     "{\"remove\": {\"field\": \"time\"}}]}'; echo\n"
     "curl -s -H 'Content-Type: application/x-ndjson' -X POST 127.0.0.1:9200/app-logs-2026.12/_bulk --data-binary @/srv/es/batch.ndjson | grep -o '\"errors\":[a-z]*'\n"
     "curl -s -X POST 127.0.0.1:9200/app-logs-2026.12/_refresh >/dev/null; curl -s '127.0.0.1:9200/app-logs-2026.12/_search?size=3&sort=@timestamp:asc&filter_path=hits.hits._source&pretty'\n\n"
     "# timezone 을 빼면 billing 의 시각이 9시간 늦은 순간으로 저장된다. 오류 없이 들어가서 더 늦게 알아챈다\n"
     "# _id 를 정해 넣는 묶음은 다시 보내도 같은 문서를 덮어써서 중복이 생기지 않는다",
     S2,
     [chk('모든 로그가 실제 순간의 @timestamp 로 들어갔다', C2a),
      chk('고친 파이프라인이 세 모양의 시각을 바르게 읽는다', C2b)])

# ---------- 3. 묶음 크기를 지키며 429 받은 항목만 다시 보내기
S3 = es_setup(r'''
S = new_state('metrics-dev')
single(S)
add_dindex(S, 'metrics-2026.12', 'es-node-1', [], mappings={'properties': {'host': {'type': 'keyword'}, 'cpu': {'type': 'float'}, 'mem': {'type': 'float'}, 'ts': {'type': 'date'}}})
cap = r.choice([200, 250, 300])
S['lab_reject'] = {'index': 'metrics-2026.12', 'cap': cap, 'rate': 0.04}
n = r.randint(1500, 1900)
lines = []
for i in range(n):
    did = 'm%05d' % (i + 1)
    src = {'host': 'node-%02d' % r.randint(1, 40), 'cpu': round(r.uniform(0, 100), 1), 'mem': round(r.uniform(10, 95), 1),
           'ts': '2026-12-17T%02d:%02d:%02dZ' % (i // 3600 % 24, i // 60 % 60, i % 60)}
    lines += [json.dumps({'index': {'_index': 'metrics-2026.12', '_id': did}}), json.dumps(src)]
open('/srv/es/metrics.ndjson', 'w').write('\n'.join(lines) + '\n')
open('/srv/es/LIMIT.txt', 'w').write('이 클러스터의 쓰기 큐 여유: _bulk 요청 하나에 문서 %d 건까지\n' % cap)
lab('rej', {'n': n, 'cap': cap})
''')

C3a = es_check(r'''
import hashlib
w = lab('rej')
live = state()['indices']['metrics-2026.12']['live']
want = {}
L = open('/srv/es/metrics.ndjson').read().split('\n')
if len(live) != w['n']:
    sys.exit(1)
for i in range(0, len(L) - 1, 2):
    a, d = json.loads(L[i]), json.loads(L[i + 1])
    did = a['index']['_id']
    if did not in live or live[did]['src'] != d:
        sys.exit(1)
''')
C3b = es_check(r'''
w = lab('rej')
s = state()
ix = s['indices']['metrics-2026.12']
if len(ix['live']) != w['n'] or any(v['ver'] != 1 for v in ix['live'].values()):
    sys.exit(1)          # 이미 들어간 문서를 다시 보냈다
bs = [h for h in s['hist'] if h['type'] == 'dbulk']
if not bs or any(h['n'] > w['cap'] for h in bs):
    sys.exit(1)
''')

b.nt('묶음 크기를 지키며 429 받은 항목만 다시 보내기',
     INTRO + '\n\n'
     '지표 문서 묶음 `/srv/es/metrics.ndjson`(동작 줄에 인덱스와 `_id` 가 있습니다)을 넣습니다. 한꺼번에 보내면 노드의 쓰기 큐가 넘쳐 많은 항목이 '
     '**429 `es_rejected_execution_exception`** 으로 거절됩니다. 큐 여유는 `/srv/es/LIMIT.txt` 에 있고, 여유 안에서 보내도 바쁠 때는 가끔 몇 건씩 거절됩니다.\n\n'
     '- 파일을 **여유 이하 크기의 묶음**으로 나눠 `_bulk` 로 보냅니다.\n'
     '- 응답이 `"errors":true` 면 `items` 에서 **status 429 인 항목만** 골라 잠깐 쉬었다가 다시 보내고, 거절이 없어질 때까지 되풀이합니다.\n'
     '- 이미 들어간 문서는 다시 보내지 않습니다(같은 `_id` 라도 다시 쓰면 `_version` 이 오르고 쓰기 부하가 그만큼 늘어납니다).\n\n'
     '끝 상태: 파일의 문서가 모두, 한 번씩만 들어가 있어야 합니다.',
     "`_bulk` 응답의 `items` 는 요청의 동작 순서와 같아서, `zip(batch, results)` 로 보낸 것과 결과를 짝지을 수 있습니다. 상태 코드는 `r['status']` 입니다.",
     "cat /srv/es/LIMIT.txt; CAP=$(grep -o '[0-9]*' /srv/es/LIMIT.txt | head -1)\n"
     "rm -f /tmp/part_*; split -l $((CAP * 2)) /srv/es/metrics.ndjson /tmp/part_\n"
     "for f in /tmp/part_*; do\n"
     "  cp \"$f\" /tmp/todo.ndjson\n"
     "  for try in 1 2 3 4 5 6 7 8; do\n"
     "    curl -s -H 'Content-Type: application/x-ndjson' -X POST 127.0.0.1:9200/_bulk --data-binary @/tmp/todo.ndjson > /tmp/resp.json\n"
     "    python3 -c '\n"
     "import json\n"
     "L = open(\"/tmp/todo.ndjson\").read().split(\"\\n\")\n"
     "items = json.load(open(\"/tmp/resp.json\"))[\"items\"]\n"
     "again = [L[2 * k] + \"\\n\" + L[2 * k + 1] + \"\\n\" for k, it in enumerate(items) if list(it.values())[0][\"status\"] == 429]\n"
     "bad = [it for it in items if list(it.values())[0][\"status\"] not in (200, 201, 429)]\n"
     "open(\"/tmp/todo.ndjson\", \"w\").write(\"\".join(again))\n"
     "print(len(items), \"sent,\", len(again), \"rejected(429),\", len(bad), \"other errors\")\n"
     "'\n"
     "    [ -s /tmp/todo.ndjson ] || break\n"
     "    sleep 1\n"
     "  done\n"
     "done\n"
     "curl -s -X POST 127.0.0.1:9200/metrics-2026.12/_refresh >/dev/null; curl -s 127.0.0.1:9200/metrics-2026.12/_count; echo\n\n"
     "# 429 는 '지금 바쁘니 나중에' 라는 뜻이라 같은 문서를 잠시 뒤 다시 보내면 된다. 400(매핑 오류 등)은 다시 보내도 또 실패하니 따로 모은다\n"
     "# 거절된 것까지 통째로 다시 보내면 성공한 문서를 또 쓰게 되어 바쁜 클러스터를 더 바쁘게 만든다",
     S3,
     [chk('파일의 문서가 모두 바른 내용으로 들어갔다', C3a),
      chk('여유 이하 묶음으로 보내고 문서마다 한 번씩만 썼다', C3b)])

# ---------- 4. date_index_name 으로 UTC 날짜 일별 인덱스에 나누기
S4 = es_setup(r'''
import datetime
S = new_state('events-dev')
single(S)
add_dindex(S, 'events', 'es-node-1', [], mappings={'properties': {}})
U = datetime.timezone.utc
evs, want = [], {}
days = r.sample(range(10, 16), 2)
for i in range(r.randint(10, 14)):
    d = r.choice(days)
    h = r.choice([0, 1, 2, 3, 5, 7, 8, 8, 9, 12, 15, 22, 23])     # 한국 시간 0~8시는 UTC 로 전날이다
    loc = datetime.datetime(2026, 12, d, h, r.randint(0, 59), r.randint(0, 59), tzinfo=U)
    utc = loc - datetime.timedelta(hours=9)
    eid = 'e%04d' % r.randint(1000, 9999)
    while eid in want:
        eid = 'e%04d' % r.randint(1000, 9999)
    doc = {'event_id': eid, 'type': r.choice(['signup', 'purchase', 'logout', 'view']), '@timestamp': loc.strftime('%Y-%m-%dT%H:%M:%S+09:00')}
    evs.append(doc)
    want[eid] = 'events-' + utc.strftime('%Y.%m.%d')
open('/srv/es/events.ndjson', 'w').write('\n'.join(json.dumps(e) for e in evs) + '\n')
open('/srv/es/send.sh', 'w').write("""#!/bin/sh
# 앱이 이벤트를 보내는 방식 흉내: 인덱스 이름은 늘 events 다
while read -r L; do
  curl -s -H 'Content-Type: application/json' -X POST 127.0.0.1:9200/events/_doc -d "$L" | grep -o '"_index":"[^"]*"\\|"reason":"[^"]*"'
done < /srv/es/events.ndjson
""")
os.chmod('/srv/es/send.sh', 0o755)
lab('dix', {'want': want, 'days': days})
''')

C4a = es_check(r'''
w = lab('dix')
s = state()
where = {}
for n, ix in s['indices'].items():
    for did, d in ix.get('live', {}).items():
        e = d['src'].get('event_id')
        if e in w['want']:
            where.setdefault(e, []).append(n)
if any(where.get(e) != [n] for e, n in w['want'].items()):
    sys.exit(1)
''')
C4b = es_check(r'''
import random
w = lab('dix')
rr = random.Random()
d = rr.choice(w['days'])
h = rr.randint(0, 8)
eid = 'probe-%d' % rr.randint(100000, 999999)
ts = '2026-12-%02dT%02d:%02d:00+09:00' % (d, h, rr.randint(0, 59))
st, r = api('POST', '/events/_doc', {'event_id': eid, 'type': 'probe', '@timestamp': ts})
ok = st == 201 and r.get('_index') == 'events-2026.12.%02d' % (d - 1)
if st in (200, 201):
    api('DELETE', '/%s/_doc/%s' % (r['_index'], r['_id']))
if not ok:
    sys.exit(1)
''')

b.nt('date_index_name 으로 이벤트를 UTC 날짜 일별 인덱스에 나누기',
     INTRO + '\n\n'
     '앱은 이벤트를 언제나 `POST events/_doc` 으로 보냅니다(`/srv/es/send.sh` 가 그 흉내이고, 보낼 이벤트는 `/srv/es/events.ndjson`). '
     '이벤트의 `@timestamp` 는 한국 시간 오프셋(`+09:00`)이 붙은 값입니다. 보관 정책 때문에 이벤트를 **UTC 날짜별 인덱스** `events-yyyy.MM.dd` 에 나눠 넣기로 했습니다.\n\n'
     '앱 코드는 고칠 수 없으니 서버 쪽에서 나눕니다.\n\n'
     '1. 이벤트 시각으로 대상 인덱스 이름을 정하는 파이프라인을 만듭니다.\n'
     '2. `events` 인덱스의 **기본 파이프라인**으로 걸어, `events` 로 들어오는 문서가 날짜 인덱스로 가게 합니다.\n'
     '3. `sh /srv/es/send.sh` 로 이벤트를 보냅니다. 응답의 `_index` 를 보세요.\n\n'
     '끝 상태: 이벤트마다 UTC 날짜의 인덱스 한 곳에만 있어야 합니다. 채점은 `events` 로 새 이벤트를 보내 어디로 가는지도 봅니다.',
     '`date_index_name` 프로세서는 `field`, `index_name_prefix`, `date_rounding`(`d` 는 하루), `index_name_format`, `date_formats` 를 받습니다. '
     '`date_formats` 를 안 주면 밀리초까지 있는 한 가지 모양만 읽습니다. 인덱스 기본 파이프라인은 `index.default_pipeline` 설정입니다.',
     "head -3 /srv/es/events.ndjson\n"
     "curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/_ingest/pipeline/events-daily -d '{\"processors\": [{\"date_index_name\": {\"field\": \"@timestamp\", "
     "\"index_name_prefix\": \"events-\", \"date_rounding\": \"d\", \"index_name_format\": \"yyyy.MM.dd\", \"date_formats\": [\"ISO8601\"]}}]}'; echo\n"
     "curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/events/_settings -d '{\"index.default_pipeline\": \"events-daily\"}'; echo\n"
     "sh /srv/es/send.sh\n"
     "curl -s '127.0.0.1:9200/_cat/indices/events*?v&h=index,docs.count&s=index'\n\n"
     "# 날짜 문자열 앞 10자(2026-12-15)로 이름을 지으면 한국 시간 0~9시 이벤트가 하루 늦은 인덱스로 간다. date_index_name 은 순간을 UTC(기본 timezone)로 반올림한다\n"
     "# 파이프라인이 _index 를 바꾸면 문서는 새 인덱스로 간다. 그 인덱스가 없으면 자동으로 만들어지니 템플릿으로 매핑을 미리 정해 두는 것이 좋다",
     S4,
     [chk('이벤트마다 UTC 날짜의 인덱스 한 곳에만 있다', C4a),
      chk('events 로 보낸 새 이벤트도 UTC 날짜 인덱스로 간다', C4b)])

# ---------- 5. on_failure 로 파싱 실패 문서를 버리지 않고 따로 모으기
S5 = es_setup(r'''
S = new_state('logs-dev')
single(S)
pat = '%{IP:client.ip} %{WORD:http.method} %{URIPATHPARAM:url.path} %{NUMBER:http.status:int} %{NUMBER:event.duration_ms:int}'
S['pipelines'] = {'gw': {'description': 'gateway access log', 'processors': [{'grok': {'field': 'message', 'patterns': [pat]}}, {'remove': {'field': 'message'}}]}}
add_dindex(S, 'gw-logs', 'es-node-1', [], settings={'index.default_pipeline': 'gw'})
lines, good, bad = [], {}, {}
n = r.randint(10, 14)
badk = set(r.sample(range(n), 3))
for i in range(n):
    did = 'g%03d' % (i + 1)
    ip = '10.%d.%d.%d' % (r.randint(0, 255), r.randint(0, 255), r.randint(1, 254))
    m = r.choice(['GET', 'POST'])
    p = r.choice(['/api/a', '/api/b', '/health', '/api/c?x=1'])
    st, du = r.choice([200, 200, 404, 502]), r.randint(1, 900)
    if i in badk:
        msg = r.choice(['%s %s %s - timeout' % (ip, m, p), 'upstream closed connection while reading %s' % p, '%s %s %s %d' % (ip, m, p, st)])
        bad[did] = msg
    else:
        msg = '%s %s %s %d %d' % (ip, m, p, st, du)
        good[did] = {'client': {'ip': ip}, 'http': {'method': m, 'status': st}, 'url': {'path': p}, 'event': {'duration_ms': du}}
    lines += [json.dumps({'index': {'_id': did}}), json.dumps({'message': msg})]
open('/srv/es/today.ndjson', 'w').write('\n'.join(lines) + '\n')
lab('of', {'good': good, 'bad': bad})
''')

C5a = es_check(r'''
w = lab('of')
s = state()
m = s['indices'].get('gw-logs', {}).get('live', {})
f = s['indices'].get('gw-logs-failed', {}).get('live', {})
if {k: v['src'] for k, v in m.items()} != w['good']:
    sys.exit(1)
if set(f) != set(w['bad']):
    sys.exit(1)
for did, msg in w['bad'].items():
    src = f[did]['src']
    em = (src.get('error') or {}).get('message') if isinstance(src.get('error'), dict) else src.get('error.message')
    if src.get('message') != msg or not em or 'Grok' not in str(em):
        sys.exit(1)
''')
C5b = es_check(r'''
st, r = api('POST', '/_ingest/pipeline/gw/_simulate', {'docs': [{'_index': 'gw-logs', '_id': 'a', '_source': {'message': '10.9.8.7 GET /api/z 200 12'}},
                                                               {'_index': 'gw-logs', '_id': 'b', '_source': {'message': 'garbage line from probe'}}]})
if st != 200:
    sys.exit(1)
a, bb = [x.get('doc') or {} for x in r['docs']]
if a.get('_index') != 'gw-logs' or a.get('_source') != {'client': {'ip': '10.9.8.7'}, 'http': {'method': 'GET', 'status': 200}, 'url': {'path': '/api/z'}, 'event': {'duration_ms': 12}}:
    sys.exit(1)
if bb.get('_index') != 'gw-logs-failed' or bb.get('_source', {}).get('message') != 'garbage line from probe':
    sys.exit(1)
''')

b.nt('파싱에 실패한 문서를 버리지 않고 따로 모으기',
     INTRO + '\n\n'
     '게이트웨이 로그 인덱스 `gw-logs` 는 기본 파이프라인 `gw`(grok 으로 나눈 뒤 `message` 를 지움)를 씁니다. 오늘 묶음 `/srv/es/today.ndjson` 을 넣으면 '
     '모양이 다른 줄 몇 개가 400 으로 거절되어 **사라집니다**. 어떤 장애의 흔적일지 모르니 잃으면 안 됩니다.\n\n'
     '파이프라인 `gw` 를 고쳐, 어느 프로세서에서든 실패한 문서는 거절하지 말고\n\n'
     '- 인덱스 `gw-logs-failed` 로 보내고,\n'
     '- 원래 `message` 를 그대로 두고,\n'
     '- 실패 이유를 `error.message` 필드에 담게 하세요.\n\n'
     '잘 나뉘는 줄은 지금처럼 `gw-logs` 에 나뉜 모양으로 들어가야 합니다. 고친 뒤 묶음을 다시 넣어, 모든 줄이 둘 중 한 곳에 있게 합니다.',
     '파이프라인 전체에 거는 `on_failure` 는 어느 프로세서가 실패하든 실행됩니다. 그 안에서 `_index` 를 `set` 으로 바꿀 수 있고, 실패 이유는 `{{ _ingest.on_failure_message }}` 로 꺼냅니다. '
     '`on_failure` 가 돌 때는 실패 전까지 바뀐 내용이 그대로 남아 있습니다.',
     "curl -s -H 'Content-Type: application/x-ndjson' -X POST 127.0.0.1:9200/gw-logs/_bulk --data-binary @/srv/es/today.ndjson | grep -o '\"status\":4[0-9]*,\"error\":{\"type\":\"[^\"]*\",\"reason\":\"[^\"]*\"'\n"
     "curl -s '127.0.0.1:9200/_ingest/pipeline/gw?pretty'\n"
     "curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/_ingest/pipeline/gw -d '{\"description\": \"gateway access log\", \"processors\": ["
     "{\"grok\": {\"field\": \"message\", \"patterns\": [\"%{IP:client.ip} %{WORD:http.method} %{URIPATHPARAM:url.path} %{NUMBER:http.status:int} %{NUMBER:event.duration_ms:int}\"]}}, "
     "{\"remove\": {\"field\": \"message\"}}], "
     "\"on_failure\": [{\"set\": {\"field\": \"_index\", \"value\": \"gw-logs-failed\"}}, {\"set\": {\"field\": \"error.message\", \"value\": \"{{ _ingest.on_failure_message }}\"}}]}'; echo\n"
     "curl -s -H 'Content-Type: application/x-ndjson' -X POST 127.0.0.1:9200/gw-logs/_bulk --data-binary @/srv/es/today.ndjson | grep -o '\"_index\":\"[^\"]*\"' | sort | uniq -c\n"
     "curl -s -X POST '127.0.0.1:9200/gw-logs-failed/_refresh' >/dev/null; curl -s '127.0.0.1:9200/gw-logs-failed/_search?filter_path=hits.hits._source&pretty'\n\n"
     "# 프로세서 하나에 거는 on_failure 나 ignore_failure 는 그 프로세서만 넘어가서, grok 이 실패한 문서가 나뉘지 않은 채 본 인덱스에 섞인다\n"
     "# 실패 문서 인덱스는 따로 보관 기간을 짧게 두고, 건수를 알림으로 걸어 두면 로그 모양이 바뀐 것을 빨리 안다",
     S5,
     [chk('나뉜 줄은 gw-logs 에, 실패한 줄은 이유와 함께 gw-logs-failed 에 있다', C5a),
      chk('고친 gw 가 새 줄도 같은 규칙으로 나눈다', C5b)])

# ---------- 6. reindex 의 dest.pipeline 으로 옛 필드 이름 옮기기
S6 = es_setup(r'''
S = new_state('users-dev')
single(S)
names = ['minji', 'jisoo', 'hyunwoo', 'seoyeon', 'doyun', 'hayoon', 'junho', 'yerin', 'siwoo', 'jiho', 'eunwoo', 'sua']
r.shuffle(names)
docs, want = [], {}
for i, u in enumerate(names[:r.randint(8, 12)]):
    age = r.randint(19, 70)
    mail = '%s.%s@Example.COM' % (u.capitalize(), r.choice(['Kim', 'Lee', 'Park']))
    src = {'usr': u, 'mail': mail, 'age': str(age), 'debug': {'trace': uid(16), 'build': 'b%d' % r.randint(100, 999)}}
    if i % 4 == 1:
        del src['debug']
    did = 'u%03d' % (i + 1)
    docs.append((did, src))
    want[did] = {'user': {'name': u, 'email': mail.lower()}, 'age': age}
add_dindex(S, 'users-legacy', 'es-node-1', docs, created=NOW - 400 * DAY)
add_dindex(S, 'users-v2', 'es-node-1', [], mappings={'dynamic': 'strict', 'properties': {'user': {'properties': {'name': {'type': 'keyword'}, 'email': {'type': 'keyword'}}},
                                                                                         'age': {'type': 'integer'}}})
lab('mig', {'want': want, 'legacy': {d: s for d, s in docs}})
''')

C6a = es_check(r'''
w = lab('mig')
s = state()
old = s['indices'].get('users-legacy', {}).get('live', {})
if {k: v['src'] for k, v in old.items()} != w['legacy']:
    sys.exit(1)
new = s['indices']['users-v2']['live']
if {k: v['src'] for k, v in new.items()} != w['want']:
    sys.exit(1)
''')
C6b = es_check(r'''
s = state()
if not [h for h in s['hist'] if h['type'] == 'dreindex' and h['dest'] == 'users-v2' and h['n'] > 0]:
    sys.exit(1)
pl = [n for n, p in s.get('pipelines', {}).items()]
ok = False
for n in pl:
    st, r = api('POST', '/_ingest/pipeline/%s/_simulate' % n, {'docs': [{'_source': {'usr': 'probe', 'mail': 'Probe.X@Lab.IO', 'age': '41', 'debug': {'trace': 'x'}}}]})
    if st == 200 and (r['docs'][0] or {}).get('doc', {}).get('_source') == {'user': {'name': 'probe', 'email': 'probe.x@lab.io'}, 'age': 41}:
        ok = True
if not ok:
    sys.exit(1)
''')

b.nt('reindex 에 파이프라인을 걸어 옛 필드 이름 옮기기',
     INTRO + '\n\n'
     '오래된 `users-legacy` 인덱스의 문서를 새 인덱스 `users-v2`(이미 만들어 둠, `dynamic: strict`)로 옮깁니다. 옛 문서 꼴과 새 문서 꼴은 이렇게 다릅니다.\n\n'
     '| 옛 필드 | 새 필드 |\n|---|---|\n| `usr` | `user.name` |\n| `mail` | `user.email` (소문자로) |\n| `age` (문자열 `"34"`) | `age` (정수 `34`) |\n| `debug` (있는 문서도, 없는 문서도 있음) | 버린다 |\n\n'
     '이 변환을 하는 파이프라인을 만들어 `_simulate` 로 확인한 뒤, **reindex 하면서 그 파이프라인을 거쳐** 옮기세요. `users-legacy` 는 그대로 둡니다. '
     '채점은 옮겨진 문서와 함께, 등록된 파이프라인이 새 옛-문서도 같은 꼴로 바꾸는지 봅니다.',
     '`_reindex` 본문의 `dest` 에 `pipeline` 을 줄 수 있습니다. `rename`, `lowercase`, `convert`(`type: integer`), `remove` 를 쓰고, 없을 수 있는 필드에는 `ignore_missing` 을 줍니다. '
     '`users-v2` 는 strict 라 파이프라인이 남긴 필드가 하나라도 맞지 않으면 문서가 거절됩니다(응답의 `failures`).',
     "curl -s '127.0.0.1:9200/users-legacy/_search?size=2&filter_path=hits.hits._source&pretty'\n"
     "curl -s '127.0.0.1:9200/users-v2/_mapping?pretty'\n"
     "cat > /tmp/mig.json <<'EOF'\n"
     "{\"description\": \"users-legacy -> users-v2\", \"processors\": [\n"
     "  {\"rename\": {\"field\": \"usr\", \"target_field\": \"user.name\"}},\n"
     "  {\"rename\": {\"field\": \"mail\", \"target_field\": \"user.email\"}},\n"
     "  {\"lowercase\": {\"field\": \"user.email\"}},\n"
     "  {\"convert\": {\"field\": \"age\", \"type\": \"integer\"}},\n"
     "  {\"remove\": {\"field\": \"debug\", \"ignore_missing\": true}}\n"
     "]}\n"
     "EOF\n"
     "curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/_ingest/pipeline/users-migrate -d @/tmp/mig.json; echo\n"
     "curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/_ingest/pipeline/users-migrate/_simulate?pretty' -d '{\"docs\": [{\"_source\": {\"usr\": \"a\", \"mail\": \"A@B.COM\", \"age\": \"30\"}}]}' | grep -A8 _source\n"
     "curl -s -X POST -H 'Content-Type: application/json' '127.0.0.1:9200/_reindex?refresh=true' -d '{\"source\": {\"index\": \"users-legacy\"}, \"dest\": {\"index\": \"users-v2\", \"pipeline\": \"users-migrate\"}}' | grep -o '\"created\":[0-9]*\\|\"failures\":\\[[^]]*\\]'\n"
     "curl -s '127.0.0.1:9200/users-v2/_search?size=3&filter_path=hits.hits._source&pretty'\n\n"
     "# debug 가 없는 문서에서 remove 가 실패하면 그 문서 하나가 failures 에 남고 옮겨지지 않는다. ignore_missing 으로 막는다\n"
     "# 옛 앱이 아직 users-legacy 꼴로 쓴다면 같은 파이프라인을 users-v2 의 default_pipeline 으로 걸어 둘 수도 있다",
     S6,
     [chk('users-v2 에 모든 사용자가 새 꼴로 옮겨졌고 옛 인덱스는 그대로다', C6a),
      chk('reindex 로 옮겼고 등록된 파이프라인이 같은 변환을 한다', C6b)])

b.fill('시간대 표시가 없는 시각을 한국 시간으로 읽기',
       '로그의 `time` 이 `2026/12/17 09:15:02` 처럼 시간대 표시 없이 한국 시간으로 찍힙니다. date 프로세서가 이 값을 UTC `00:15:02` 로 바르게 저장하게 하려면 빈칸에 무엇을 넣을까요?',
       '형식(formats)과 별개로, 값에 시간대가 없을 때 쓸 기준을 정하는 옵션입니다.',
       '{"date": {"field": "time", "formats": ["yyyy/MM/dd HH:mm:ss"], "{0}": "Asia/Seoul"}}',
       ['timezone', 'locale', 'target_field', 'output_format'], [0],
       '`timezone` 은 시간대가 적히지 않은 값을 그 시간대의 시각으로 읽게 합니다(기본은 UTC 라 빼면 9시간 늦은 순간이 됩니다). `+0900` 처럼 값에 오프셋이 있으면 그 값이 우선합니다. '
       '`locale` 은 `Dec` 같은 달 이름을 읽을 언어, `target_field` 는 결과를 쓸 필드(기본 `@timestamp`), `output_format` 은 결과 문자열의 모양입니다.')

b.choice('_bulk 응답이 200 인데 429 항목이 섞여 있을 때',
         '야간 적재 배치가 `_bulk` 로 문서 5000 건씩 보냅니다. 응답은 HTTP 200 이지만 `"errors":true` 이고 `items` 중 수백 건이 `status: 429`, `es_rejected_execution_exception` 입니다. 가장 알맞은 대응은 무엇일까요?',
         '429 는 문서가 틀렸다는 뜻이 아니라 노드가 지금 받을 여유가 없다는 뜻입니다.',
         ['묶음을 더 작게 나누고, 429 받은 항목만 간격을 늘려 가며 다시 보낸다',
          'HTTP 200 이니 모두 들어간 것으로 보고 다음 묶음으로 넘어간다',
          'thread_pool.write.queue_size 를 크게 올려 거절이 안 나게 하고 그대로 보낸다',
          '429 받은 문서는 형식이 틀린 것이니 실패 파일에 모으고 다시 보내지 않는다'], 0,
         '`_bulk` 는 항목마다 결과가 따로 있어 HTTP 200 이어도 일부가 실패할 수 있습니다. 429 는 쓰기 큐가 찼다는 일시적 거절이라 **그 항목만** 잠시 뒤(지수 백오프) 다시 보내면 들어가고, '
         '묶음을 줄이면 한 번에 큐를 덜 채웁니다. 큐 크기를 키우면 거절 대신 메모리 압박과 지연이 커질 뿐 처리량은 늘지 않습니다. 형식 오류는 400 대이고, 다시 보내도 같은 결과라 따로 모읍니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''cat /srv/es/WANT.txt
head -12 /srv/es/samples.json

# 파이프라인을 파일로 쓴다. grok 의 %{모양:필드이름:타입} 이 로그 한 칸씩이다
cat > /tmp/pl.json <<'EOF'
{"description": "nginx access log", "processors": [
  {"grok": {"field": "message", "patterns": ["%{IP:client.ip} - - \\\\[%{HTTPDATE:tmp_ts}\\\\] \\"%{WORD:http.method} %{URIPATHPARAM:url.path} HTTP/%{NUMBER}\\" %{NUMBER:http.status:int} %{NUMBER:http.bytes:int}"]}},
  {"date": {"field": "tmp_ts", "formats": ["dd/MMM/yyyy:HH:mm:ss Z"]}},
  {"remove": {"field": "tmp_ts"}},
  {"rename": {"field": "hostname", "target_field": "host.name"}},
  {"set": {"field": "event.dataset", "value": "nginx.access"}}
]}
EOF

# samples.json 의 첫 줄({) 자리에 "pipeline" 을 끼워 시험 본문을 만든다
(echo '{"pipeline":'; cat /tmp/pl.json; echo ','; tail -n +2 /srv/es/samples.json) > /tmp/sim.json
curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/_ingest/pipeline/_simulate?pretty' -d @/tmp/sim.json | head -40

# 맞으면 등록한다
curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/_ingest/pipeline/weblog -d @/tmp/pl.json; echo

# 등록 전에 _simulate 로 보면 잘못된 패턴이 실제 문서를 400 으로 막거나 엉뚱한 필드로 굳히는 일을 미리 잡는다
# date 프로세서는 줄 안의 +0900 을 읽어 같은 순간(시각)으로 @timestamp 에 저장한다. 시각을 문자열로 남겨 두면 날짜 범위·히스토그램이 안 된다''',
    2: '''cat /srv/es/NOTE.txt
curl -s -H 'Content-Type: application/x-ndjson' -X POST 127.0.0.1:9200/app-logs-2026.12/_bulk --data-binary @/srv/es/batch.ndjson | grep -o '"reason":"[^"]*"' | sort | uniq -c
curl -s '127.0.0.1:9200/_ingest/pipeline/app-logs?pretty'

# date 의 formats 에 세 모양을 모두 적고, 시간대가 없는 시각은 timezone 으로 정한다. remove 는 그대로 둔다
curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/_ingest/pipeline/app-logs -d '{
  "description": "app logs: time -> @timestamp",
  "processors": [
    {"date": {"field": "time", "target_field": "@timestamp", "timezone": "Asia/Seoul",
              "formats": ["ISO8601", "yyyy/MM/dd HH:mm:ss", "dd/MMM/yyyy:HH:mm:ss Z"]}},
    {"remove": {"field": "time"}}]}'; echo

curl -s -H 'Content-Type: application/x-ndjson' -X POST 127.0.0.1:9200/app-logs-2026.12/_bulk --data-binary @/srv/es/batch.ndjson | grep -o '"errors":[a-z]*'
curl -s -X POST 127.0.0.1:9200/app-logs-2026.12/_refresh; echo
curl -s '127.0.0.1:9200/app-logs-2026.12/_search?size=3&sort=@timestamp:asc&filter_path=hits.hits._source&pretty'

# timezone 을 빼면 billing 의 시각이 9시간 늦은 순간으로 저장된다. 오류 없이 들어가서 더 늦게 알아챈다
# _id 를 정해 넣는 묶음은 다시 보내도 같은 문서를 덮어써서 중복이 생기지 않는다''',
    5: '''curl -s -H 'Content-Type: application/x-ndjson' -X POST 127.0.0.1:9200/gw-logs/_bulk --data-binary @/srv/es/today.ndjson | grep -o '"reason":"[^"]*"'
curl -s '127.0.0.1:9200/_ingest/pipeline/gw?pretty'

# 지금 정의를 그대로 옮기고, processors 와 나란히 on_failure 를 더한다. 어느 프로세서에서 실패해도 이쪽으로 온다
curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/_ingest/pipeline/gw -d '{
  "description": "gateway access log",
  "processors": [
    {"grok": {"field": "message", "patterns": ["%{IP:client.ip} %{WORD:http.method} %{URIPATHPARAM:url.path} %{NUMBER:http.status:int} %{NUMBER:event.duration_ms:int}"]}},
    {"remove": {"field": "message"}}],
  "on_failure": [
    {"set": {"field": "_index", "value": "gw-logs-failed"}},
    {"set": {"field": "error.message", "value": "{{ _ingest.on_failure_message }}"}}]}'; echo

# 다시 넣고 두 인덱스에 몇 건씩 갔는지 본다
curl -s -H 'Content-Type: application/x-ndjson' -X POST 127.0.0.1:9200/gw-logs/_bulk --data-binary @/srv/es/today.ndjson | grep -o '"_index":"[^"]*"' | sort | uniq -c
curl -s -X POST 127.0.0.1:9200/gw-logs-failed/_refresh; echo
curl -s '127.0.0.1:9200/gw-logs-failed/_search?filter_path=hits.hits._source&pretty'

# 프로세서 하나에 거는 on_failure 나 ignore_failure 는 그 프로세서만 넘어가서, grok 이 실패한 문서가 나뉘지 않은 채 본 인덱스에 섞인다
# 실패 문서 인덱스는 따로 보관 기간을 짧게 두고, 건수를 알림으로 걸어 두면 로그 모양이 바뀐 것을 빨리 안다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    3: dict(file='/srv/es/load.py', runs=['cat /srv/es/LIMIT.txt', 'python3 /srv/es/load.py', 'curl -s -X POST 127.0.0.1:9200/metrics-2026.12/_refresh; curl -s 127.0.0.1:9200/metrics-2026.12/_count'], buttons=[], desc=[('끝 상태: 파일의 문서가', '`/srv/es/load.py` 는 다 채운 뒤 한 번만 돌리세요.\n\n끝 상태: 파일의 문서가')], code=r'''
import json, re, time, urllib.request

def bulk(pairs):
    # (동작 줄, 문서 줄) 목록을 _bulk 로 보내고, 항목마다의 결과를 보낸 순서대로 돌려준다
    body = ''.join(a + '\n' + b + '\n' for a, b in pairs).encode()
    req = urllib.request.Request('http://127.0.0.1:9200/_bulk', body, {'Content-Type': 'application/x-ndjson'})
    items = json.load(urllib.request.urlopen(req))['items']
    return [it['index'] for it in items]   # 하나는 {'_id': ..., 'status': ...} 꼴

lines = open('/srv/es/metrics.ndjson').read().splitlines()
pairs = [(lines[i], lines[i + 1]) for i in range(0, len(lines), 2)]

#[ SIZE 에 /srv/es/LIMIT.txt 에 적힌, 요청 하나에 담을 수 있는 문서 수를 적는다
#> 파일에서 첫 숫자를 꺼낸다. 파일을 열어 보고 숫자를 바로 적어도 된다
SIZE = int(re.search('[0-9]+', open('/srv/es/LIMIT.txt').read()).group())
#]

#[ 아래 TODO 를 다 채운 뒤 바로 다음 줄을 지운다. 덜 채운 채 보내면 다시 돌릴 때 문서가 두 번 들어간다
#> 아래를 다 채웠으니 막아 둔 줄을 지운다
#| raise SystemExit('아직 TODO 가 남아 있다')
#]
while pairs:
    batch, pairs = pairs[:SIZE], pairs[SIZE:]   # 앞에서 SIZE 개를 떼어 낸다
    results = bulk(batch)
    again = []
    #[ results 에서 status 가 429 인 항목의 쌍만 골라 again 에 담는다(zip 으로 batch 와 짝지어 본다)
    #> 이미 들어간 문서는 다시 보내지 않는다
    again = [pair for pair, r in zip(batch, results) if r['status'] == 429]
    #]
    print(len(batch), '건 보냄,', len(again), '건 거절됨')
    if again:
        pairs = again + pairs                   # 거절된 것을 앞에 붙여 다시 보낸다
        time.sleep(1)
'''),
})

if __name__ == '__main__':
    preview(b)
