import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from comm_lab import L, LOGD, put, setup
# 세트 1673: 서비스 간 통신 단원 185(통신 방식 고르기) 네 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-21 Jiho "보강작업 하자 진행 해줘"(단원당 2세트 → 4세트).
# 1655(HTTP/3·상황별 선택·포트 너머 프로토콜), 1661(병렬 호출·스트리밍·JSON 대 protobuf), 1672(웹훅 서명·재생·일괄 API·필드 고르기)와 겹치지 않게,
#   "무엇을 어떻게 넘길지" 를 고르는 문제를 다룬다: 오래 걸리는 작업은 202 와 상태 조회, 큰 파일은 바이트 대신 만료되는 서명 URL,
#   안 바뀐 것은 다시 받지 않기(ETag·304), 전체 대신 바뀐 것만 받기(커서와 삭제 표시).
#   1656 은 응답 압축·연결 재사용을 다뤘고, 1668 은 메시지 안의 데이터를 다뤘다.
# 샌드박스 linux-comm. setup 이 띄우는 실습 서버(/var/tmp/.lab_bg_srv.py, 127.0.0.1:9300). 기록 /var/log/commlab/lab.log.
#   aiohttp 기본 요청 본문 한도(1MiB)를 넘는 POST /ingest 는 413 이다.
# 실제로 확인한 것(curl 7.81): 본문 없는 304 응답에는 -o 파일을 만들지도 비우지도 않는다(앞 내용이 남는다). 그래도 정답 풀이는 임시 파일에 받고 200 일 때만 옮긴다.

DOCS = [{"title": "MDN: 202 Accepted", "url": "https://developer.mozilla.org/ko/docs/Web/HTTP/Reference/Status/202"},
        {"title": "MDN: HTTP 조건부 요청", "url": "https://developer.mozilla.org/ko/docs/Web/HTTP/Guides/Conditional_requests"},
        {"title": "Microsoft Azure 아키텍처 센터: 비동기 요청-회신 패턴", "url": "https://learn.microsoft.com/ko-kr/azure/architecture/patterns/async-request-reply"}]
NOTE = '이 터미널의 `http://localhost:9300` 은 실습 서버이고, 받은 요청은 `/var/log/commlab/lab.log` 에 한 줄씩 남습니다.'

KILLBG = r'''mkdir -p /run/commlab
for f in /run/commlab/bg-*.pid; do
  [ -f "$f" ] || continue; p=$(cat "$f")
  if kill -0 "$p" 2>/dev/null && grep -q .lab_bg_ /proc/$p/cmdline 2>/dev/null; then pkill -9 -P "$p" 2>/dev/null || true; kill -9 "$p" 2>/dev/null || true; fi
  rm -f "$f"
done
'''

SRV = r'''# 실습 서버(통신 방식 고르기 4). 127.0.0.1:9300
import asyncio, hashlib, hmac, json, os, random, time
from aiohttp import ClientSession, web

LOG = '/var/log/commlab/lab.log'
STORE = '/var/tmp/.lab_store'
jobs = {}
conf = {'v': 1}
prod = {'seq': 0, 'items': {}}


def log(line):
    with open(LOG, 'a') as f:
        f.write('%.3f %s\n' % (time.time(), line))


async def index(req):
    return web.json_response({'service': 'lab-9300'})


# ---- 오래 걸리는 내보내기
def make_csv():
    rows = ['order,amount']
    rows += ['o%d,%d' % (random.randint(10000, 99999), random.randint(1, 999) * 100) for _ in range(200)]
    return '\n'.join(rows) + '\n'


async def export_sync(req):
    log('POST /export-sync')
    await asyncio.sleep(8)
    return web.Response(text=make_csv(), content_type='text/csv')


async def export_create(req):
    jid = 'j%06d' % random.randint(0, 999999)
    with open('/var/tmp/.lab_job_%s.csv' % jid, 'w') as f:
        f.write(make_csv())
    jobs[jid] = time.time() + 3
    log('POST /exports id=%s status=202' % jid)
    return web.json_response({'id': jid, 'status': 'queued'}, status=202, headers={'Location': '/exports/' + jid, 'Retry-After': '1'})


async def export_status(req):
    jid = req.match_info['id']
    if jid not in jobs:
        log('GET /exports/%s status=404' % jid)
        return web.json_response({'error': 'not found'}, status=404)
    if time.time() < jobs[jid]:
        log('GET /exports/%s state=running' % jid)
        return web.json_response({'id': jid, 'status': 'running'}, headers={'Retry-After': '1'})
    log('GET /exports/%s state=done' % jid)
    return web.json_response({'id': jid, 'status': 'done', 'result': '/files/exports/%s.csv' % jid})


async def export_file(req):
    jid = req.match_info['id']
    log('GET /files/exports/%s.csv' % jid)
    if jid not in jobs or time.time() < jobs[jid]:
        return web.json_response({'error': 'not ready'}, status=404)
    return web.FileResponse('/var/tmp/.lab_job_%s.csv' % jid)


# ---- 저장소와 서명 URL
def secret():
    return open('/srv/lab/url.secret').read().strip().encode()


def expect_sig(path, exp):
    return hmac.new(secret(), ('%s:%s' % (path, exp)).encode(), hashlib.sha256).hexdigest()


async def put_file(req):
    name = req.match_info['name']
    if '/' in name or name.startswith('.'):
        return web.json_response({'error': 'bad name'}, status=400)
    os.makedirs(STORE, exist_ok=True)
    n = 0
    with open(os.path.join(STORE, name), 'wb') as f:
        async for chunk in req.content.iter_chunked(65536):
            f.write(chunk); n += len(chunk)
    log('PUT /files/private/%s bytes=%d status=201' % (name, n))
    return web.json_response({'stored': name, 'bytes': n}, status=201)


async def get_file(req):
    name = req.match_info['name']
    exp, sig = req.query.get('exp', ''), req.query.get('sig', '')
    ok = exp.isdigit() and int(exp) >= time.time() and hmac.compare_digest(sig, expect_sig(req.path, exp)) and os.path.isfile(os.path.join(STORE, name))
    log('GET /files/private/%s exp=%s status=%d' % (name, exp or '-', 200 if ok else 403))
    if not ok:
        return web.json_response({'error': 'forbidden'}, status=403)
    return web.FileResponse(os.path.join(STORE, name))


async def ingest(req):
    body = await req.read()
    log('POST /ingest bytes=%d status=200' % len(body))
    return web.json_response({'ok': True})


async def ingest_url(req):
    raw = await req.read()
    try:
        d = json.loads(raw); url, want = d['url'], d['sha256']
    except Exception:
        log('POST /ingest-url bytes=%d status=400' % len(raw))
        return web.json_response({'error': 'body must be {"url", "sha256"}'}, status=400)
    h = hashlib.sha256(); st = 0
    try:
        async with ClientSession() as s:
            async with s.get(url) as r:
                st = r.status
                async for chunk in r.content.iter_chunked(65536):
                    h.update(chunk)
    except Exception:
        st = 0
    ok = st == 200 and h.hexdigest() == want
    log('POST /ingest-url bytes=%d fetched=%d sha_ok=%d url=%s status=%d' % (len(raw), st, ok, url, 200 if ok else 422))
    return web.json_response({'ok': ok, 'fetched': st}, status=200 if ok else 422)


# ---- 설정과 ETag
def conf_body():
    rnd = random.Random(conf['v'])
    return json.dumps({'version': conf['v'], 'flags': {'flag_%03d' % k: rnd.random() < 0.5 for k in range(400)},
                       'limits': {'rule_%03d' % k: rnd.randint(1, 9999) for k in range(400)}})


async def get_conf(req):
    tag = '"v%d"' % conf['v']
    inm = req.headers.get('If-None-Match', '-')
    if inm == tag:
        log('GET /config inm=%s status=304' % inm)
        return web.Response(status=304, headers={'ETag': tag})
    log('GET /config inm=%s status=200' % inm)
    return web.Response(text=conf_body(), content_type='application/json', headers={'ETag': tag})


async def admin_conf(req):
    return web.Response(text=conf_body(), content_type='application/json')


async def bump(req):
    conf['v'] += 1
    return web.json_response({'version': conf['v']})


# ---- 변경분 동기화
def change(pid, name, price, deleted=False):
    prod['seq'] += 1
    prod['items'][pid] = {'id': pid, 'name': name, 'price': price, 'seq': prod['seq'], 'deleted': deleted}


async def products(req):
    try:
        since = int(req.query.get('since', '0'))
    except ValueError:
        return web.json_response({'error': 'since must be an integer'}, status=400)
    items = sorted(prod['items'].values(), key=lambda i: i['seq'])
    items = [i for i in items if (i['seq'] > since if since else not i['deleted'])]
    log('GET /products since=%d n=%d' % (since, len(items)))
    return web.json_response({'items': items, 'next': prod['seq']})


async def mutate(req):
    live = [i for i in prod['items'].values() if not i['deleted']]
    a, b_, c = random.sample(live, 3)
    change(a['id'], a['name'], a['price'] + 500)
    change(b_['id'], b_['name'] + '-v2', b_['price'])
    change(c['id'], c['name'], c['price'], True)
    change('p%d' % random.randint(10000, 99999), 'new-item', random.randint(1, 99) * 100)
    return web.json_response({'ok': True})


async def snapshot(req):
    return web.json_response({i['id']: {'name': i['name'], 'price': i['price']} for i in prod['items'].values() if not i['deleted']})


for k in random.sample(range(1000, 9999), 40):
    change('p%d' % k, random.choice(['lamp', 'fan', 'dock', 'hub', 'cable']) + str(k % 7), random.randint(1, 99) * 100)
for _ in range(5):   # 이미 지워진 상품도 몇 개 있다
    x = random.choice([i for i in prod['items'].values() if not i['deleted']])
    change(x['id'], x['name'], x['price'], True)

app = web.Application()
app.router.add_get('/', index)
app.router.add_post('/export-sync', export_sync)
app.router.add_post('/exports', export_create)
app.router.add_get('/exports/{id}', export_status)
app.router.add_get('/files/exports/{id}.csv', export_file)
app.router.add_put('/files/private/{name}', put_file)
app.router.add_get('/files/private/{name}', get_file)
app.router.add_post('/ingest', ingest)
app.router.add_post('/ingest-url', ingest_url)
app.router.add_get('/config', get_conf)
app.router.add_get('/admin/config', admin_conf)
app.router.add_post('/admin/config-bump', bump)
app.router.add_get('/products', products)
app.router.add_post('/admin/mutate', mutate)
app.router.add_get('/admin/snapshot', snapshot)
web.run_app(app, host='127.0.0.1', port=9300, access_log=None, print=lambda *_: None)
'''

START_SRV = KILLBG + put('/var/tmp/.lab_bg_srv.py', SRV) + r'''
: > /var/log/commlab/lab.log; rm -rf /var/tmp/.lab_store
od -An -N16 -tx1 /dev/urandom | tr -d " \n" > /srv/lab/url.secret
nohup python3 /var/tmp/.lab_bg_srv.py >/var/log/commlab/lab-srv.out 2>&1 &
echo $! > /run/commlab/bg-srv.pid
i=0; until nc -z 127.0.0.1 9300 2>/dev/null; do i=$((i+1)); [ $i -lt 75 ] || { tail -5 /var/log/commlab/lab-srv.out; exit 1; }; sleep 0.2; done
'''


def lab(after='', files=None):
    return setup('', files=files, after=START_SRV + after)


b = SetBuilder(1673, '통신 방식 고르기 4: 202 와 상태 조회, 서명 URL 로 넘기기, ETag, 바뀐 것만 받기',
               '"무엇을 어떻게 넘길지" 를 고릅니다. 몇 초 넘게 걸리는 작업은 연결을 붙잡지 않고 202 로 받은 뒤 상태를 조회하고, '
               '큰 파일은 바이트 대신 저장소에 두고 만료되는 서명 URL 만 넘기고, 안 바뀐 설정은 ETag 로 다시 받지 않고, '
               '목록 전체 대신 지난번 이후 바뀐 것(삭제 포함)만 받아 내 사본을 맞춥니다.',
               'linux-comm', '서비스 간 통신', 185, 57, '📦', DOCS, 1673)
b.use_case = '게이트웨이 시간 제한에 걸리는 긴 작업, 본문 한도에 걸리는 큰 파일, 매번 통째로 받던 설정·목록 동기화를 알맞은 방식으로 바꿀 수 있어요.'

b.choice('1~5분 걸리는 보고서 API',
         '보고서 생성 API 가 1~5분 걸립니다. 앞단 게이트웨이는 요청을 60초 넘게 붙잡지 않고, 그사이 연결이 끊기면 같은 보고서를 처음부터 다시 만듭니다. 알맞은 API 모양은?',
         '요청을 받는 일과 결과를 돌려주는 일을 시간상 떼어 놓으면 어떨지 보세요.',
         ['202 와 작업 주소를 바로 주고 그 주소로 결과를 묻게 한다', '게이트웨이 시간 제한을 10분으로 늘려 끝까지 기다리게 둔다', '보고서를 만드는 동안 1초마다 빈 줄을 보내 연결을 계속 살려 둔다', '클라이언트가 실패하면 같은 요청을 다시 보내게 안내해 둔다'], 0,
         '비동기 요청-응답 패턴: 서버는 작업을 접수하고 `202 Accepted` 와 `Location`(상태 주소), 필요하면 `Retry-After` 를 바로 돌려줍니다. 클라이언트는 그 주소를 간격을 두고 묻다가 끝나면 결과를 받습니다(또는 끝났을 때 웹훅으로 알림). '
         '시간 제한을 늘리면 연결·스레드를 오래 묶고 끊기면 처음부터 다시 하며, 빈 줄로 버티기는 프록시마다 동작이 다릅니다.')
b.choice('서비스 사이에 큰 파일 넘기기',
         '영상 서비스가 200MB 원본 파일을 변환 서비스에 넘겨야 합니다. 메시지 큐의 메시지 한도는 1MB 이고, API 게이트웨이의 본문 한도는 10MB 입니다. 알맞은 방법은?',
         '파일 바이트가 꼭 메시지나 API 를 지나가야 할까요?',
         ['파일은 저장소에 두고 만료되는 서명 URL 만 메시지로 넘긴다', '파일을 1MB 조각 200개로 나눠 같은 큐에 차례로 넣어 보낸다', '파일을 base64 로 바꿔 JSON 본문에 그대로 담아 한 번에 보낸다', '메시지 한도와 본문 한도를 모두 200MB 이상으로 늘려 둔다'], 0,
         '큰 데이터는 객체 저장소(S3 등)에 두고, 받는 쪽이 짧은 시간 동안만 쓸 수 있는 서명 URL(또는 저장소 키)만 넘깁니다(클레임 체크 패턴). 큐·게이트웨이는 작은 메시지만 빠르게 나르고, 파일은 저장소에서 바로 내려받습니다. '
         '조각으로 나누면 순서·누락을 직접 맞춰야 하고, base64 는 크기를 약 33% 키우며, 한도를 크게 늘리면 큐와 게이트웨이의 메모리가 위험해집니다.')
b.choice('바뀐 것만 받을 때 삭제는',
         '상품 목록을 `GET /products?since=<커서>` 로 지난번 이후 바뀐 상품만 받아 내 사본을 맞춥니다. 그런데 원본에서 지운 상품이 내 사본에서는 영영 사라지지 않습니다. 어떻게 해야 하나?',
         '"지난번 이후 바뀐 행" 을 고를 때, 지워진 행은 원본 표에 남아 있을까요?',
         ['지운 것도 변경으로 보고 "삭제됨" 표시 행을 내려준다', '받는 쪽이 매번 목록 전체와 비교해 없는 것을 찾아 지운다', '삭제는 드무니 사본에는 영원히 남겨 두어도 문제가 없다', '커서를 쓰지 말고 매번 목록 전체를 통째로 받아 덮어쓴다'], 0,
         '원본에서 행을 지우면 "바뀐 행" 목록에 나타날 수 없습니다. 그래서 지울 때 삭제 표시(tombstone, `deleted: true`)를 남겨 변경으로 내려주고, 받는 쪽은 그 표시를 보고 지웁니다. 표시는 모든 소비자가 받아 갔을 만한 기간이 지나면 정리합니다. '
         '매번 전체를 받거나 비교하면 변경분 동기화를 쓰는 의미가 없어집니다.')
b.fill('안 바뀌었으면 다시 받지 않기',
       '지난번 응답의 `ETag: "v42"` 를 저장해 두었습니다. 그사이 바뀌지 않았으면 본문 없이 짧은 응답만 받도록 요청하세요. 빈칸을 채우세요.',
       '"이 태그와 다를 때만 달라" 는 요청 머리글과, "안 바뀌었다" 는 응답 코드입니다.',
       'curl -s -D h.txt -o new.json -H \'{0}: "v42"\' localhost:9300/config\n# 안 바뀌었으면 응답 코드는 {1} 이고 본문이 없다',
       ['If-None-Match', '304', 'If-Match', '412', 'ETag', '204'], [0, 1],
       '`If-None-Match` 에 가진 ETag 를 보내면, 서버는 지금 ETag 가 같을 때 `304 Not Modified` 를 본문 없이 돌려줍니다. 다르면 200 과 새 본문·새 ETag 를 줍니다. '
       '`If-Match` 는 반대로 "같을 때만 바꿔라" 는 쓰기용 조건(어긋나면 412)이고, `ETag` 는 응답 머리글, 204 는 본문 없는 성공입니다.')

# ---- 실습 1: 202 와 상태 조회
EXPORT = '''#!/bin/sh
# 주문 내보내기를 받아 /srv/lab/export.csv 에 저장한다.
# 동기 API 는 8초쯤 걸리는데, 앞단 게이트웨이처럼 5초에서 끊는다.
curl -sf -m 5 -X POST localhost:9300/export-sync -o /srv/lab/export.csv
'''
AS = ('rm -f /srv/lab/export.csv; B=$(wc -l < /var/log/commlab/lab.log); S=$(date +%s%N); timeout 9 sh /srv/lab/export.sh >/dev/null 2>&1; E=$(date +%s%N); '
      'tail -n +$((B + 1)) /var/log/commlab/lab.log > /var/tmp/.as_log; J=$(grep "POST /exports id=" /var/tmp/.as_log | sed "s/.*id=//; s/ .*//"); '
      '[ "$(grep -c "POST /exports " /var/tmp/.as_log)" = 1 ] && ! grep -q "export-sync" /var/tmp/.as_log && [ $(( (E - S) / 1000000 )) -lt 6500 ] && '
      'N=$(grep -c "GET /exports/$J " /var/tmp/.as_log) && [ $N -ge 2 ] && [ $N -le 5 ] && '
      '[ "$(grep "GET /exports/$J " /var/tmp/.as_log | awk \'NR > 1 && $1 - p < 0.9 {print} {p = $1}\' | wc -l)" = 0 ] && '
      'cmp -s /srv/lab/export.csv /var/tmp/.lab_job_$J.csv')
b.nt('오래 걸리는 내보내기를 202 로 받고 상태 묻기',
     NOTE + '\n\n`/srv/lab/export.sh` 는 동기 API `POST /export-sync` 로 주문 내보내기를 받는데, 8초쯤 걸려 5초 시간 제한에 늘 실패합니다. 이 서버에는 비동기 API 가 있습니다.\n'
     '```\nPOST /exports            → 202, Location: /exports/<id>, Retry-After: 1\n'
     'GET  /exports/<id>       → {"status": "running"} + Retry-After: 1   또는   {"status": "done", "result": "/files/exports/<id>.csv"}\n'
     'GET  <result 경로>        → CSV 파일\n```\n'
     '`export.sh` 를 비동기 API 로 바꾸세요. 작업은 **한 번만** 만들고, 상태는 `Retry-After` 만큼(1초) 기다렸다가 묻고, 끝나면 결과를 `/srv/lab/export.csv` 에 저장합니다. 전체는 6.5초 안에 끝나야 합니다.\n\n'
     '채점은 `export.sh` 를 실행해 만든 작업 수, 상태 조회 수(2~5번)와 간격(0.9초 이상), 걸린 시간, 저장한 파일을 봅니다.',
     '`curl -s -D 머리글파일 -X POST ...` 로 머리글을 따로 받으면 `Location` 을 꺼낼 수 있습니다(줄 끝 `\\r` 은 `tr -d \'\\r\'` 로 지우기). 상태가 done 이 될 때까지 `sleep 1` 하며 반복하세요.',
     "cat > /srv/lab/export.sh <<'EOF'\n#!/bin/sh\nloc=$(curl -s -D - -o /dev/null -X POST localhost:9300/exports | tr -d '\\r' | sed -n 's/^[Ll]ocation: //p')\n"
     'while :; do\n  sleep 1                                    # Retry-After: 1\n  st=$(curl -s "localhost:9300$loc")\n'
     '  [ "$(echo "$st" | jq -r .status)" = done ] && break\ndone\n'
     'curl -sf "localhost:9300$(echo "$st" | jq -r .result)" -o /srv/lab/export.csv\nEOF\n'
     'sh /srv/lab/export.sh; head -3 /srv/lab/export.csv; grep exports /var/log/commlab/lab.log\n\n'
     '# 접수(202)와 결과 받기를 떼면 연결을 오래 붙잡지 않고, 끊겨도 같은 작업 주소로 다시 물으면 된다. '
     '폴링 대신 끝났을 때 웹훅으로 알려 주는 방식도 있다',
     lab(files={f'{L}/export.sh': EXPORT}),
     [chk('작업을 한 번 만들고 1초 간격으로 물어 결과를 받았다', AS)])

# ---- 실습 2: 큰 파일은 서명 URL 로 넘기기
HANDOFF = '''#!/bin/sh
# 사용: sh /srv/lab/handoff.sh <파일>
# 변환 서비스(POST /ingest)에 파일을 넘긴다. 지금은 파일 바이트를 본문에 그대로 싣는다.
curl -s -X POST localhost:9300/ingest --data-binary @"$1"
'''
HO = ('T=rep$(date +%s%N | cut -c9-16); head -c 3000000 /dev/urandom > /tmp/$T.bin; SH=$(sha256sum /tmp/$T.bin | cut -d" " -f1); '
      'B=$(wc -l < /var/log/commlab/lab.log); N=$(date +%s); timeout 10 sh /srv/lab/handoff.sh /tmp/$T.bin >/dev/null 2>&1; '
      'tail -n +$((B + 1)) /var/log/commlab/lab.log > /var/tmp/.ho_log; L=$(grep "POST /ingest-url " /var/tmp/.ho_log | grep "sha_ok=1" | tail -1); '
      '[ -n "$L" ] && grep -q "PUT /files/private/$T.bin bytes=3000000 status=201" /var/tmp/.ho_log && ! grep -q "POST /ingest bytes" /var/tmp/.ho_log && '
      'RB=$(echo "$L" | sed "s/.*ingest-url bytes=//; s/ .*//") && [ $RB -lt 1024 ] && '
      'U=$(echo "$L" | sed "s/.* url=//; s/ status=.*//") && X=$(echo "$U" | sed -n "s/.*[?&]exp=\\([0-9]*\\).*/\\1/p") && '
      '[ $((X - N)) -ge 290 ] && [ $((X - N)) -le 310 ] && '
      'C1=$(curl -s -o /var/tmp/.ho_dl -w "%{http_code}" "$U") && [ "$C1" = 200 ] && [ "$(sha256sum < /var/tmp/.ho_dl | cut -d" " -f1)" = "$SH" ]')
b.nt('큰 파일은 저장소에 두고 서명 URL 만 넘기기',
     NOTE + '\n\n`/srv/lab/handoff.sh <파일>` 은 변환 서비스에 파일을 넘기는데, 파일 바이트를 `POST /ingest` 본문에 그대로 실어 **1MiB 넘는 파일은 413** 으로 실패합니다. '
     '`head -c 3000000 /dev/urandom > /tmp/big.bin` 으로 시험해 보세요. 다음 API 로 바꾸세요.\n'
     '```\nPUT  /files/private/<이름>       파일 올리기(저장소, 본문 = 파일 바이트) → 201\n'
     'GET  /files/private/<이름>?exp=<만료 유닉스 초>&sig=<서명>   서명이 맞고 만료 전이면 200, 아니면 403\n'
     '     서명 = HMAC-SHA256(/srv/lab/url.secret 의 내용, "/files/private/<이름>:<exp>") 의 16진수\n'
     'POST /ingest-url  본문 {"url": "http://localhost:9300/files/private/...", "sha256": "<파일의 sha256>"}\n'
     '     변환 서비스가 그 URL 에서 직접 내려받아 sha256 을 맞춰 본다(맞으면 200)\n```\n'
     '`handoff.sh` 가 할 일: 파일을 **원래 이름(basename)** 으로 올리고, **300초 뒤 만료**되는 서명 URL 을 만들어 `/ingest-url` 로 넘긴다.\n\n'
     '채점은 새 3MB 파일로 `handoff.sh` 를 실행해 올리기, 넘긴 본문 크기(1KB 미만), 변환 서비스가 받은 결과, URL 의 만료(약 300초 뒤)를 보고 그 URL 로 같은 파일이 내려받아지는지 봅니다.',
     '서명할 문자열은 `printf \'%s:%s\' "/files/private/$name" "$exp"` 이고, 서명 계산은 `openssl dgst -sha256 -hmac 키 -r` 입니다. 파일 올리기는 `curl -X PUT --data-binary @파일 URL` 또는 `curl -T 파일 URL`.',
     "cat > /srv/lab/handoff.sh <<'EOF'\n#!/bin/sh\nF=$1; n=$(basename \"$F\"); p=/files/private/$n\n"
     'curl -sf -X PUT --data-binary @"$F" "localhost:9300$p" >/dev/null || exit 1          # 1) 저장소에 올리기\n'
     'exp=$(( $(date +%s) + 300 ))\nsig=$(printf \'%s:%s\' "$p" "$exp" | openssl dgst -sha256 -hmac "$(cat /srv/lab/url.secret)" -r | cut -d" " -f1)\n'
     'url="http://localhost:9300$p?exp=$exp&sig=$sig"                                      # 2) 만료되는 서명 URL\n'
     'sh=$(sha256sum "$F" | cut -d" " -f1)\n'
     'curl -sf -X POST localhost:9300/ingest-url -H "Content-Type: application/json" -d "{\\"url\\": \\"$url\\", \\"sha256\\": \\"$sh\\"}"      # 3) URL 만 넘기기\nEOF\n'
     'head -c 3000000 /dev/urandom > /tmp/big.bin; sh /srv/lab/handoff.sh /tmp/big.bin; tail -3 /var/log/commlab/lab.log\n\n'
     '# 큰 바이트는 저장소와 받는 쪽 사이로만 흐르고, API·큐에는 작은 참조만 지나간다(클레임 체크). '
     '서명 URL 은 비밀 키 없이도 그 파일만, 그 시각까지만 열 수 있다. S3 의 미리 서명된 URL(presigned URL)이 같은 생각이다',
     lab(files={f'{L}/handoff.sh': HANDOFF}),
     [chk('파일을 올리고 300초짜리 서명 URL 만 작은 본문으로 넘겨 받는 쪽이 내려받았다', HO)])

# ---- 실습 3: ETag 로 안 바뀐 설정 다시 받지 않기
FETCH = '''#!/bin/sh
# 설정 서비스에서 설정을 받아 /srv/lab/config.json 에 둔다. 1분마다 실행된다.
curl -s localhost:9300/config -o /srv/lab/config.json
'''
ET = ('rm -f /srv/lab/config.json /srv/lab/config.etag; run(){ B=$(wc -l < /var/log/commlab/lab.log); timeout 5 sh /srv/lab/fetch_conf.sh >/dev/null 2>&1; tail -n +$((B + 1)) /var/log/commlab/lab.log | grep "GET /config" | sed "s/.*status=//" | tr "\\n" " "; }; '
      'curl -s localhost:9300/admin/config > /var/tmp/.et_c1; '
      'R1=$(run); [ "$R1" = "200 " ] && cmp -s /srv/lab/config.json /var/tmp/.et_c1 && '
      'R2=$(run); [ "$R2" = "304 " ] && cmp -s /srv/lab/config.json /var/tmp/.et_c1 && '
      'curl -s -X POST localhost:9300/admin/config-bump >/dev/null && curl -s localhost:9300/admin/config > /var/tmp/.et_c2 && '
      'R3=$(run); [ "$R3" = "200 " ] && cmp -s /srv/lab/config.json /var/tmp/.et_c2 && '
      'R4=$(run); [ "$R4" = "304 " ] && cmp -s /srv/lab/config.json /var/tmp/.et_c2')
b.nt('안 바뀐 설정은 다시 받지 않기(ETag 와 304)',
     NOTE + '\n\n`/srv/lab/fetch_conf.sh` 는 1분마다 실행되어 `GET /config` 로 설정(약 20KB)을 **매번 통째로** 받아 `/srv/lab/config.json` 에 둡니다. 설정은 하루에 몇 번 바뀔까 말까 합니다. '
     '`curl -si localhost:9300/config | head` 로 응답 머리글을 보세요.\n\n'
     '`fetch_conf.sh` 를 고치세요.\n- 받은 응답의 `ETag` 값을 `/srv/lab/config.etag` 에 저장하고, 다음 실행 때 그 값을 `If-None-Match` 로 보낸다.\n'
     '- `304` 면 `config.json` 을 **그대로** 둔다. `200` 이면 새 본문과 새 ETag 로 바꾼다.\n- 처음(`config.etag` 가 없을 때)은 조건 없이 받는다.\n\n'
     '채점은 저장된 두 파일을 지우고 `fetch_conf.sh` 를 네 번(중간에 설정을 한 번 바꿔서) 실행하며, 서버가 돌려준 응답 코드와 `config.json` 이 언제나 맞는 설정인지 봅니다.',
     '`-w \'%{http_code}\'` 로 응답 코드를 보고, 머리글은 `-D 파일` 로 받습니다. 받는 중에 끊겨 반쪽 파일이 남지 않게 임시 파일로 받아 200 일 때만 옮기는 것이 안전합니다.',
     "cat > /srv/lab/fetch_conf.sh <<'EOF'\n#!/bin/sh\nset --\n"
     '[ -s /srv/lab/config.etag ] && set -- -H "If-None-Match: $(cat /srv/lab/config.etag)"\n'
     'code=$(curl -s "$@" -D /tmp/conf.h -o /tmp/conf.body -w \'%{http_code}\' localhost:9300/config)\n'
     'if [ "$code" = 200 ]; then\n  mv /tmp/conf.body /srv/lab/config.json\n'
     "  tr -d '\\r' < /tmp/conf.h | sed -n 's/^[Ee][Tt]ag: //p' > /srv/lab/config.etag\nfi                                  # 304 면 그대로 둔다\nEOF\n"
     'sh /srv/lab/fetch_conf.sh; sh /srv/lab/fetch_conf.sh; grep "GET /config" /var/log/commlab/lab.log\n\n'
     '# 조건부 요청은 "바뀌었을 때만" 본문을 받는다. 304 는 머리글뿐이라 전송량이 거의 없다. '
     'ETag 대신 Last-Modified·If-Modified-Since 를 쓰기도 하고, 브라우저와 CDN 캐시도 같은 방식으로 다시 검증한다',
     lab(files={f'{L}/fetch_conf.sh': FETCH}),
     [chk('바뀌지 않으면 304, 바뀌면 200 으로 받고 파일은 늘 맞다', ET)])

# ---- 실습 4: 바뀐 것만 받기
SYNC = '''#!/bin/sh
# 상품 사본 /srv/lab/products.json ({"상품id": {"name", "price"}, ...})을 원본과 맞춘다. 1분마다 실행된다.
# 지금은 매번 목록 전체(since=0)를 받아 통째로 덮어쓴다.
curl -s "localhost:9300/products?since=0" | jq '[.items[] | {key: .id, value: {name, price}}] | from_entries' > /srv/lab/products.json
'''
DS = ('rm -f /srv/lab/products.json /srv/lab/cursor; run(){ B=$(wc -l < /var/log/commlab/lab.log); timeout 5 sh /srv/lab/sync.sh >/dev/null 2>&1; tail -n +$((B + 1)) /var/log/commlab/lab.log | grep "GET /products"; }; '
      'same(){ curl -s localhost:9300/admin/snapshot | jq -S . > /var/tmp/.ds_s; jq -S . /srv/lab/products.json > /var/tmp/.ds_l 2>/dev/null && cmp -s /var/tmp/.ds_s /var/tmp/.ds_l; }; '
      'R1=$(run); echo "$R1" | grep -q "since=0 " && [ "$(echo "$R1" | wc -l)" = 1 ] && same && '
      'curl -s -X POST localhost:9300/admin/mutate >/dev/null && '
      'R2=$(run); [ "$(echo "$R2" | wc -l)" = 1 ] && echo "$R2" | grep -q " n=4$" && ! echo "$R2" | grep -q "since=0 " && same && '
      'R3=$(run); echo "$R3" | grep -q " n=0$" && same')
b.nt('목록 전체 대신 바뀐 것만 받아 사본 맞추기',
     NOTE + '\n\n`/srv/lab/sync.sh` 는 1분마다 실행되어 상품 목록 **전체**를 받아 사본 `/srv/lab/products.json`(`{"상품id": {"name", "price"}}`)을 덮어씁니다. 원본 API 는 바뀐 것만 줄 수 있습니다.\n'
     '```\nGET /products?since=0       지금 있는 상품 전체 (지워진 것은 빠짐)\nGET /products?since=<커서>   그 커서 이후 바뀐 상품만. 지워진 상품은 "deleted": true 로 온다\n'
     '응답 {"items": [{"id", "name", "price", "seq", "deleted"}, ...], "next": <다음에 쓸 커서>}\n```\n'
     '`sync.sh` 를 고치세요.\n- 응답의 `next` 를 `/srv/lab/cursor` 에 저장하고, 다음 실행부터는 그 커서로 **바뀐 것만** 받는다(커서 파일이 없으면 `since=0`).\n'
     '- 받은 변경을 사본에 적용한다: `deleted` 면 사본에서 지우고, 아니면 넣거나 바꾼다.\n\n'
     '채점은 사본과 커서를 지우고 실행(전체), 원본을 바꾼 뒤 실행(변경 4개만 받는지), 한 번 더 실행(받을 것 없음)하며 사본이 원본과 같은지 봅니다.',
     'jq 는 `-s` 로 여러 파일을 배열 하나로 읽고, `reduce` 로 값을 하나씩 쌓고, `del(.[키])` 로 객체에서 키를 지울 수 있습니다.',
     "cat > /srv/lab/sync.sh <<'EOF'\n#!/bin/sh\nP=/srv/lab/products.json; C=/srv/lab/cursor\n"
     'if [ -s $C ] && [ -s $P ]; then\n  curl -sf "localhost:9300/products?since=$(cat $C)" -o /tmp/chg.json || exit 1\n'
     "  jq -s '.[0] as $cur | .[1].items | reduce .[] as $i ($cur; if $i.deleted then del(.[$i.id]) else .[$i.id] = {name: $i.name, price: $i.price} end)' $P /tmp/chg.json > $P.new\n"
     'else\n  curl -sf "localhost:9300/products?since=0" -o /tmp/chg.json || exit 1\n'
     "  jq '[.items[] | {key: .id, value: {name, price}}] | from_entries' /tmp/chg.json > $P.new\nfi\n"
     'mv $P.new $P && jq .next /tmp/chg.json > $C          # 사본을 바꾼 뒤에 커서를 옮긴다\nEOF\n'
     'sh /srv/lab/sync.sh; cat /srv/lab/cursor; sh /srv/lab/sync.sh; grep "GET /products" /var/log/commlab/lab.log\n\n'
     '# 바뀐 것만 받으면 전송량이 변경 수에 비례한다. 지운 것은 "바뀐 행" 에 나타날 수 없으니 삭제 표시(tombstone)로 내려준다. '
     '사본을 바꾼 뒤에 커서를 저장해야 중간에 죽어도 놓치지 않는다(대신 같은 변경을 다시 받을 수 있으니 적용은 멱등하게)',
     lab(files={f'{L}/sync.sh': SYNC}),
     [chk('처음엔 전체, 그다음은 바뀐 것만 받아 사본이 원본과 같다', DS)])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    7: '''curl -si localhost:9300/config | head

# --etag-compare 는 파일에 적힌 ETag 를 If-None-Match 로 보내고, --etag-save 는 새 ETag 를 적는다. 304 면 두 파일이 그대로다
```edit /srv/lab/fetch_conf.sh
-curl -s localhost:9300/config -o /srv/lab/config.json
+curl -s --etag-compare /srv/lab/config.etag --etag-save /srv/lab/config.etag localhost:9300/config -o /srv/lab/config.json
```

sh /srv/lab/fetch_conf.sh
sh /srv/lab/fetch_conf.sh
grep "GET /config" /var/log/commlab/lab.log

# 조건부 요청은 "바뀌었을 때만" 본문을 받는다. 304 는 머리글뿐이라 전송량이 거의 없다. ETag 대신 Last-Modified·If-Modified-Since 를 쓰기도 하고, 브라우저와 CDN 캐시도 같은 방식으로 다시 검증한다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    5: dict(file='/srv/lab/export.sh', runs=['time sh /srv/lab/export.sh', 'head -n 3 /srv/lab/export.csv', 'grep exports /var/log/commlab/lab.log'], desc=[('`/srv/lab/export.sh` 는 동기 API `POST /export-sync` 로 주문 내보내기를 받는데, 8초쯤 걸려 5초 시간 제한에 늘 실패합니다.', '`/srv/lab/export.sh` 는 주문 내보내기를 받습니다. 원래 쓰던 동기 API `POST /export-sync` 는 8초쯤 걸려 5초 시간 제한에 늘 실패했습니다.')], code=r'''
#!/bin/sh
# 주문 내보내기를 받아 /srv/lab/export.csv 에 저장한다.
curl -s -D /tmp/head.txt -o /dev/null -X POST localhost:9300/exports      # 작업을 만든다
loc=$(tr -d '\r' < /tmp/head.txt | grep -i '^location:' | cut -d ' ' -f 2)      # /exports/<id>
while :; do
  sleep 1                                  # Retry-After: 1
  #[ 작업 주소 localhost:9300$loc 에 상태를 물어 응답을 /tmp/job.json 에 담는다
  #> 만들 때 받은 주소로 묻는다. 여기서 POST 를 또 하면 작업이 하나 더 생긴다
  #| echo '{"status": "done", "result": "/"}' > /tmp/job.json
  curl -s localhost:9300$loc > /tmp/job.json
  #]
  [ "$(jq -r .status /tmp/job.json)" = done ] && break
done
#[ 응답의 result 에 적힌 경로(jq -r .result)에서 결과를 받아 /srv/lab/export.csv 에 저장한다
#> 결과 파일은 작업이 끝난 뒤에만 있다
curl -sf "localhost:9300$(jq -r .result /tmp/job.json)" -o /srv/lab/export.csv
#]
'''),
    6: dict(file='/srv/lab/handoff.sh', runs=['head -c 3000000 /dev/urandom > /tmp/big.bin', 'sh /srv/lab/handoff.sh /tmp/big.bin', 'tail -n 3 /var/log/commlab/lab.log'], code=r'''
#!/bin/sh
# 사용: sh /srv/lab/handoff.sh <파일>
F=$1
path=/files/private/$(basename "$F")
key=$(cat /srv/lab/url.secret)
exp=$(( $(date +%s) + 300 ))              # 300초 뒤 만료
#[ 파일 바이트를 localhost:9300$path 에 PUT 으로 올린다 (curl -X PUT --data-binary @파일)
#> 큰 바이트는 저장소로 바로 보낸다
#| curl -s -X POST localhost:9300/ingest --data-binary @"$F"; exit
curl -sf -X PUT --data-binary @"$F" "localhost:9300$path" >/dev/null || exit 1
#]
#[ "<path>:<exp>" 의 HMAC-SHA256 을 구해 sig 에 담는다 (openssl dgst -sha256 -hmac "$key" -r, 앞 칸만 cut 으로)
#> 이 서명이 있으면 키를 모르는 변환 서비스도 이 파일만, 만료 전까지 받을 수 있다
sig=$(printf '%s' "$path:$exp" | openssl dgst -sha256 -hmac "$key" -r | cut -d ' ' -f 1)
#]
url="http://localhost:9300$path?exp=$exp&sig=$sig"
sum=$(sha256sum "$F" | cut -d ' ' -f 1)
#[ url 과 sha256 을 JSON 으로 POST /ingest-url 에 보낸다
#> 변환 서비스에는 짧은 주소만 넘어간다
curl -sf -X POST localhost:9300/ingest-url -H 'Content-Type: application/json' -d "{\"url\": \"$url\", \"sha256\": \"$sum\"}"
#]
'''),
    8: dict(file='/srv/lab/sync.sh', runs=['sh /srv/lab/sync.sh', 'cat /srv/lab/cursor', 'sh /srv/lab/sync.sh', 'grep "GET /products" /var/log/commlab/lab.log'], desc=[('는 1분마다 실행되어 상품 목록 **전체**를 받아 사본 `/srv/lab/products.json`(`{"상품id": {"name", "price"}}`)을 덮어씁니다. 원본 API 는', '는 1분마다 실행되어 사본 `/srv/lab/products.json`(`{"상품id": {"name", "price"}}`)을 원본과 맞춥니다. 지금은 매번 목록 **전체**를 받습니다. 원본 API 는')], code=r'''
#!/bin/sh
# 상품 사본 /srv/lab/products.json ({"상품id": {"name", "price"}, ...})을 원본과 맞춘다. 1분마다 실행된다.
P=/srv/lab/products.json; C=/srv/lab/cursor
if [ -s $C ]; then
  #[ 지난번에 적어 둔 커서를 since 에 담는다
  #> 이 커서 이후에 바뀐 것만 온다
  #| since=0
  since=$(cat $C)
  #]
else
  since=0; echo '{}' > $P                  # 처음이면 빈 사본에서 시작한다
fi
curl -sf "localhost:9300/products?since=$since" > /tmp/chg.json || exit 1
# 사본($P)에 바뀐 항목을 하나씩 적용한다
jq --slurpfile chg /tmp/chg.json 'reduce $chg[0].items[] as $i (.;
  #[ 지워진 상품($i.deleted)이면 사본에서 지우고(del(.[$i.id])), 아니면 지금처럼 넣거나 바꾼다
  #> 지워진 상품은 deleted 표시로만 알 수 있다
  #| .[$i.id] = {name: $i.name, price: $i.price}
  if $i.deleted then del(.[$i.id]) else .[$i.id] = {name: $i.name, price: $i.price} end
  #]
)' $P > $P.new && mv $P.new $P || exit 1
#[ 응답의 next 를 커서 파일에 적는다 (jq .next /tmp/chg.json)
#> 사본을 바꾼 뒤에 적어야 중간에 죽어도 바뀐 것을 놓치지 않는다
jq .next /tmp/chg.json > $C
#]
'''),
})

if __name__ == '__main__':
    preview(b)
