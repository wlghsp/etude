import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from comm_lab import L, LOGD, put, setup, wait_ports
# 세트 1666: 서비스 간 통신 단원 182(실시간 전달) 세 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, Jiho 승인(단원당 2세트 → 4세트 보강).
# 1652(롱 폴링·SSE 이어 받기·WebSocket 구독·프록시 시간 제한), 1658(프록시 뒤 WebSocket·스스로 이어 받는 SSE·폴링 비용·메시지 크기)과 겹치지 않게
#   SSE 이벤트 종류와 여러 줄 data, 순번으로 빠진 메시지 찾아 채우기, 느린 소비자(백프레셔)를 ss 로 찾기, Redis TTL 로 접속 상태(presence)와 하트비트를 다룬다.
# 샌드박스 linux-comm: setup 이 작은 aiohttp 서버(127.0.0.1:8090 /feed·/ws·/history, 127.0.0.1:8092 /stream)를 PID 파일로 띄운다. 기록 /var/log/commlab/rt.log.
#   presence 실습은 기본 이미지의 redis-server(127.0.0.1:6379)를 PID 파일로 띄우고, 접속 중인 사용자 흉내 하트비트 루프를 setup 이 띄운다.
# 실제로 확인한 것: SSE 의 여러 data: 줄은 클라이언트가 "\n" 으로 이어 한 data 로 만든다(HTML 표준). 줄마다 grep 하면 JSON 이 쪼개진다.
#   읽지 않는 TCP 클라이언트에 aiohttp 가 수 MB 를 쓰면, ss -tnp 에서 그 클라이언트 소켓의 Recv-Q 와 서버 쪽 소켓의 Send-Q 가 크게 남는다(다른 소비자는 0).

DOCS = [{"title": "HTML 표준: Server-sent events (이벤트 스트림 해석)", "url": "https://html.spec.whatwg.org/multipage/server-sent-events.html"},
        {"title": "MDN: Server-sent events 사용하기", "url": "https://developer.mozilla.org/ko/docs/Web/API/Server-sent_events/Using_server-sent_events"},
        {"title": "Redis 문서: EXPIRE", "url": "https://redis.io/docs/latest/commands/expire/"},
        {"title": "ss(8) 매뉴얼", "url": "https://man7.org/linux/man-pages/man8/ss.8.html"}]

RT = r'''#!/usr/bin/env python3
# 세트 1666 실습 서버. 127.0.0.1:8090 (/feed SSE, /ws WebSocket, /history), 127.0.0.1:8092 (/stream 대량 이벤트). 설정 /srv/origin/conf.json, 기록 /var/log/commlab/rt.log
import asyncio, json, os, time
from aiohttp import web

CONF = json.load(open('/srv/origin/conf.json')) if os.path.exists('/srv/origin/conf.json') else {}
if os.path.exists('/srv/origin/conf.json'):
    os.remove('/srv/origin/conf.json')


def log(*a):
    with open('/var/log/commlab/rt.log', 'a') as f:
        f.write('%.3f %s\n' % (time.time(), ' '.join(str(x) for x in a)))


async def feed(req):
    resp = web.StreamResponse(headers={'Content-Type': 'text/event-stream', 'Cache-Control': 'no-cache'})
    await resp.prepare(req)
    log('feed open')
    await resp.write(b'retry: 2000\n\n')
    for i, ev in enumerate(CONF.get('feed', [])):
        data = ''.join('data: %s\n' % line for line in ev['data'].split('\n'))
        await resp.write(('id: %d\nevent: %s\n%s\n' % (ev['id'], ev['type'], data)).encode())
        if i % 4 == 3:
            await resp.write(b': keep-alive\n\n')
        await asyncio.sleep(0.03)
    log('feed done')
    return resp


async def ws(req):
    sock = web.WebSocketResponse()
    await sock.prepare(req)
    log('ws open')
    msgs = CONF.get('msgs', [])
    drop = set(CONF.get('drop', []))
    for m in msgs:
        if m['seq'] not in drop:
            await sock.send_json(m)
            await asyncio.sleep(0.02)
    await sock.send_json({'type': 'end', 'last_seq': msgs[-1]['seq'] if msgs else 0})
    await sock.close()
    return sock


async def history(req):
    try:
        seq = int(req.query.get('seq', ''))
    except ValueError:
        raise web.HTTPBadRequest(text='seq must be an integer\n')
    m = [x for x in CONF.get('msgs', []) if x['seq'] == seq]
    log('history seq=%d' % seq)
    if not m:
        raise web.HTTPNotFound()
    return web.json_response(m[0])


async def stream(req):
    peer = req.transport.get_extra_info('peername')
    resp = web.StreamResponse(headers={'Content-Type': 'text/event-stream'})
    await resp.prepare(req)
    log('stream open port=%s' % peer[1])
    filler = ('data: ' + 'x' * 1000 + '\n\n').encode()
    n = 0
    while True:
        await resp.write(filler if n < 4000 else b'data: tick\n\n')
        n += 1
        if n >= 4000:
            await asyncio.sleep(1)


async def main():
    a = web.Application()
    a.router.add_get('/feed', feed)
    a.router.add_get('/ws', ws)
    a.router.add_get('/history', history)
    b = web.Application()
    b.router.add_get('/stream', stream)
    for app, port in ((a, 8090), (b, 8092)):
        r = web.AppRunner(app, access_log=None)
        await r.setup()
        await web.TCPSite(r, '127.0.0.1', port).start()
    await asyncio.Event().wait()

asyncio.run(main())
'''

RT_START = r'''mkdir -p /run/commlab
if [ -f /run/commlab/rt.pid ]; then p=$(cat /run/commlab/rt.pid); if kill -0 "$p" 2>/dev/null && grep -q rt.py /proc/$p/cmdline 2>/dev/null; then kill -9 "$p" 2>/dev/null || true; fi; rm -f /run/commlab/rt.pid; fi
for f in /run/commlab/cons*.pid /run/commlab/hb*.pid; do [ -f "$f" ] || continue; p=$(cat "$f"); if kill -0 "$p" 2>/dev/null && grep -qE "consumer|presence" /proc/$p/cmdline 2>/dev/null; then kill -9 "$p" 2>/dev/null || true; fi; rm -f "$f"; done
i=0; while nc -z 127.0.0.1 8090 2>/dev/null || nc -z 127.0.0.1 8092 2>/dev/null; do i=$((i+1)); [ $i -lt 25 ] || exit 1; sleep 0.2; done
: >> /var/log/commlab/rt.log
nohup python3 /srv/origin/rt.py >/var/log/commlab/rt.out 2>&1 &
echo $! > /run/commlab/rt.pid
''' + wait_ports([8090, 8092])


def lab(prep='', after='', files=None):
    body = 'rm -rf /srv/origin; mkdir -p /srv/origin\n' + put('/srv/origin/rt.py', RT) + '\n' + prep
    return setup('http', body=body, files=files, after=RT_START + after)


b = SetBuilder(1666, '실시간 전달 3: SSE 이벤트 종류, 빠진 순번 채우기, 느린 소비자, 접속 상태',
               '실시간으로 받은 데이터를 제대로 다루는 쪽을 연습합니다. 여러 종류가 섞이고 data 가 여러 줄인 SSE 를 바르게 해석하고, '
               '순번으로 빠진 메시지를 찾아 그것만 다시 받고, 읽지 못해 쌓이는 느린 소비자를 ss 로 찾아내고, Redis 의 TTL 로 접속 상태와 하트비트를 만듭니다.',
               'linux-comm', '서비스 간 통신', 182, 33, '📶', DOCS, 1666)
b.use_case = '알림·채팅 서버에서 메시지가 빠지거나, 소비자 하나가 느려 서버 메모리가 차거나, "접속 중" 표시가 맞지 않을 때 원인을 찾고 고칠 수 있어요.'

b.choice('느린 소비자를 그냥 두면',
         'WebSocket 서버가 구독자마다 보낼 메시지를 큐에 쌓아 둡니다. 한 구독자의 네트워크가 느려 초당 100건을 받는 동안 1,000건이 쌓인다면, 그대로 둘 때 생기는 일은?',
         '받는 속도보다 넣는 속도가 빠르면 그 차이는 어딘가에 쌓입니다.',
         ['그 큐가 계속 커져 서버 메모리를 다 쓴다', 'TCP 가 알아서 다른 구독자에게 나눠 보낸다', '서버가 그 구독자 몫을 자동으로 압축한다', '메시지가 쌓이면 서버가 보내는 속도를 높인다'], 0,
         '느린 소비자 몫이 서버에 끝없이 쌓이면 메모리가 바닥나 모든 구독자가 함께 죽습니다. 그래서 구독자별 큐에 상한을 두고, 넘치면 오래된 것을 버리거나(최신 값만 중요한 시세), '
         '연결을 끊어 다시 붙게 하거나(1008·1013 등), 보내는 쪽 속도를 줄이는(백프레셔) 정책 중 하나를 정합니다. TCP 흐름 제어는 그 연결 하나의 버퍼만 막을 뿐 서버 큐를 줄여 주지 않습니다.')
b.choice('메시지에 순번을 붙이는 이유',
         '실시간 메시지에 구독 채널마다 1씩 늘어나는 순번(seq)을 붙여 보냅니다. 받는 쪽이 이 순번으로 할 수 있는 일로 가장 알맞은 것은?',
         '7 다음에 9 가 왔다면 무엇을 알 수 있나요?',
         ['빠진 메시지를 알아채고 그것만 다시 요청한다', '메시지를 더 작은 크기로 압축해서 받는다', '서버의 처리 시간을 밀리초까지 정확히 잰다', '받은 메시지를 서버가 바로 지우게 알린다'], 0,
         '순번이 건너뛰면(7 다음 9) 중간이 빠졌다는 뜻이라, 받는 쪽은 8 만 기록 API 로 다시 받아 채웁니다. 같은 순번이 두 번 오면 중복으로 버리고, 늦게 온 것은 순서대로 끼워 넣습니다. '
         '다시 붙을 때 "마지막으로 받은 순번" 을 알려 이어 받는 데도 씁니다(SSE 의 Last-Event-ID 와 같은 생각).')
b.choice('접속 상태를 TTL 키로 두는 이유',
         '"접속 중" 표시를 위해 클라이언트가 3초마다 `SET presence:사용자 1 EX 10` 을 보냅니다. 접속을 끊을 때 키를 지우는 방식만 쓰지 않고 TTL 을 두는 이유는?',
         '앱이 죽거나 네트워크가 끊기면 "나간다" 는 신호를 보낼 수 있을까요?',
         ['비정상 종료로 지우지 못해도 시간이 지나면 사라진다', 'TTL 이 있는 키는 Redis 가 더 빨리 읽는다', 'TTL 을 두면 다른 서버에도 키가 복제된다', '키가 지워질 때 Redis 가 사용자에게 알린다'], 0,
         '앱이 죽거나 전원이 꺼지면 "나간다" 요청을 보내지 못합니다. TTL 을 두면 하트비트가 끊긴 뒤 10초 안에 키가 저절로 사라져 유령 접속자가 남지 않습니다. '
         'TTL 은 하트비트 간격의 2~3배로 잡아 한두 번 늦어도 끊긴 것으로 보지 않게 합니다. 만료를 알리려면 keyspace 알림을 따로 켜야 합니다.')
b.fill('종류가 있는 SSE 이벤트 받기',
       '종류가 `alert` 이고 data 가 두 줄인 SSE 이벤트와, 이것을 브라우저에서 받는 코드입니다. 빈칸을 채우세요.',
       '하나는 받을 이벤트 종류 이름, 하나는 data 줄들이 이어진 본문이 들어 있는 속성입니다.',
       'id: 42\nevent: alert\ndata: {"code": "CPU-001",\ndata:  "level": "crit"}\n\n// 브라우저\nconst es = new EventSource("/feed")\nes.addEventListener("{0}", e => show(JSON.parse(e.{1})))',
       ['alert', 'data', 'message', 'body', 'event', 'lastEventId'], [0, 1],
       '`event:` 가 있는 이벤트는 그 이름으로 `addEventListener("alert", ...)` 해야 받습니다. `onmessage`·`"message"` 는 `event:` 가 없는 이벤트만 받습니다. '
       '`data:` 줄이 여러 개면 브라우저가 줄바꿈으로 이어 `e.data` 하나로 주므로, 여러 줄로 나눠 보낸 JSON 도 그대로 `JSON.parse` 할 수 있습니다. `e.lastEventId` 는 `id:` 값입니다.')

# ---- 실습 1: 이벤트 종류와 여러 줄 data
P1 = r'''python3 - <<'PY'
import json, random
codes = ['DISK', 'CPU', 'MEM', 'NET', 'TEMP', 'FAN', 'PSU', 'RAID']
feed = []; alerts = []
for i in range(1, random.randint(28, 40)):
    t = random.choices(['price', 'news', 'alert'], [5, 3, 2])[0]
    code = '%s-%03d' % (random.choice(codes), random.randint(0, 999))
    if t == 'alert':
        d = json.dumps({'code': code, 'level': random.choice(['warn', 'crit']), 'host': 'node-%d' % random.randint(1, 30)}, indent=2)
        alerts.append(code)
    elif t == 'price':
        d = json.dumps({'code': code, 'price': random.randint(100, 9999)})
    else:
        d = json.dumps({'code': code, 'title': random.choice(['release', 'notice', 'maintenance'])})
    feed.append({'id': i, 'type': t, 'data': d})
if not alerts:
    feed[-1] = {'id': feed[-1]['id'], 'type': 'alert', 'data': json.dumps({'code': 'CPU-001', 'level': 'crit', 'host': 'node-1'}, indent=2)}; alerts.append('CPU-001')
json.dump({'feed': feed}, open('/srv/origin/conf.json', 'w'))
open('/var/tmp/.lab_alerts', 'w').write('\n'.join(alerts) + '\n')
PY
'''
b.nt('여러 종류가 섞인 SSE 에서 경보만 골라 읽기',
     '이 터미널의 `http://localhost:8090/feed` 는 SSE 로 `price`, `news`, `alert` 세 종류의 이벤트를 섞어 보내고, 다 보내면 연결을 닫습니다(다시 열면 처음부터). '
     '모든 이벤트의 data 는 JSON 이고 `code` 필드가 있습니다. `alert` 이벤트의 data 는 보기 좋게 **여러 줄**로 나뉘어 옵니다.\n\n'
     '`alert` 이벤트만 골라, 각 data 의 `code` 를 받은 순서대로 `/srv/lab/alerts.txt` 에 한 줄씩 적으세요.\n\n'
     '먼저 `curl -sN http://localhost:8090/feed | head -40` 으로 모양을 보세요.',
     '이벤트는 빈 줄로 끝납니다. 한 이벤트 안의 `data:` 줄들을 줄바꿈으로 이어 붙여야 JSON 이 됩니다. 줄마다 grep 하면 다른 종류의 code 도 섞이고 여러 줄 JSON 이 쪼개집니다. `:` 로 시작하는 줄은 주석입니다.',
     "python3 - <<'PY'\nimport json, urllib.request\nev, data, out = None, [], []\n"
     "for raw in urllib.request.urlopen('http://localhost:8090/feed', timeout=10):\n    line = raw.decode().rstrip('\\n')\n"
     "    if line == '':\n        if ev == 'alert' and data:\n            out.append(json.loads('\\n'.join(data))['code'])\n        ev, data = None, []\n"
     "    elif line.startswith(':'):\n        continue\n    elif line.startswith('event:'):\n        ev = line[6:].strip()\n"
     "    elif line.startswith('data:'):\n        data.append(line[5:].removeprefix(' '))\n"
     "open('/srv/lab/alerts.txt', 'w').write('\\n'.join(out) + '\\n')\nPY\ncat /srv/lab/alerts.txt\n\n"
     '# SSE 는 줄 단위가 아니라 "빈 줄로 끝나는 이벤트" 단위다. event 로 종류를 가르고, data 여러 줄은 \\n 으로 이어 하나로 만든다',
     lab(P1),
     [chk('/feed 를 받았다', f'grep -q " feed open" {LOGD}/rt.log'),
      chk('alert 의 code 만 받은 순서대로 적었다', f'[ -s /var/tmp/.lab_alerts ] && [ "$(sed "/^$/d" {L}/alerts.txt)" = "$(sed "/^$/d" /var/tmp/.lab_alerts)" ]')])

# ---- 실습 2: 빠진 순번 채우기
P2 = r'''python3 - <<'PY'
import json, random
words = ['deploy', 'restart', 'scale', 'rollback', 'alert', 'ack', 'resolve', 'note']
n = random.randint(25, 40)
msgs = [{'seq': i, 'text': '%s-%d' % (random.choice(words), random.randint(100, 999))} for i in range(1, n + 1)]
drop = sorted(random.sample(range(2, n), random.randint(3, 6)))
json.dump({'msgs': msgs, 'drop': drop}, open('/srv/origin/conf.json', 'w'))
open('/var/tmp/.lab_all', 'w').write(''.join(m['text'] + '\n' for m in msgs))
open('/var/tmp/.lab_drop', 'w').write(''.join('%d\n' % d for d in drop))
PY
'''
C2 = (f'[ -s /var/tmp/.lab_all ] && [ "$(sed "/^$/d" {L}/messages.txt)" = "$(sed "/^$/d" /var/tmp/.lab_all)" ] && '
      f'[ "$(grep -o " history seq=[0-9]*" {LOGD}/rt.log | cut -d= -f2 | sort -n | uniq)" = "$(cat /var/tmp/.lab_drop)" ] && '
      f'[ "$(grep -c " history seq=" {LOGD}/rt.log)" -le $(( $(grep -c . /var/tmp/.lab_drop) + 2 )) ]')
b.nt('빠진 순번만 다시 받아 메시지 채우기',
     '이 터미널의 `ws://localhost:8090/ws` 에 붙으면 서버가 운영 메시지 `{"seq": 순번, "text": ...}` 를 순번대로 보내고, 마지막에 `{"type": "end", "last_seq": N}` 을 보낸 뒤 닫습니다. '
     '그런데 중간에 몇 개가 빠집니다(다시 붙어도 같은 것이 빠짐). 빠진 메시지는 `http://localhost:8090/history?seq=순번` 으로 하나씩 받을 수 있습니다.\n\n'
     '순번 1 부터 `last_seq` 까지 **모든 메시지의 `text`** 를 순번 차례로 `/srv/lab/messages.txt` 에 한 줄씩 적으세요. 조건: `/history` 는 **빠진 순번만** 부르세요(채점이 서버 기록을 봅니다).',
     'WebSocket 으로 받은 순번을 모아 두고, 1 부터 last_seq 까지에서 없는 순번을 고르세요. 파이썬 `websockets.sync.client.connect` 로 받으면 편합니다.',
     "python3 - <<'PY'\nimport json, urllib.request\nfrom websockets.sync.client import connect\ngot, last = {}, 0\n"
     "with connect('ws://localhost:8090/ws') as ws:\n    for raw in ws:\n        m = json.loads(raw)\n"
     "        if m.get('type') == 'end':\n            last = m['last_seq']; break\n        got[m['seq']] = m['text']\n"
     "miss = [s for s in range(1, last + 1) if s not in got]\nprint('missing', miss)\n"
     "for s in miss:\n    got[s] = json.load(urllib.request.urlopen('http://localhost:8090/history?seq=%d' % s))['text']\n"
     "open('/srv/lab/messages.txt', 'w').write(''.join(got[s] + '\\n' for s in range(1, last + 1)))\nPY\nwc -l /srv/lab/messages.txt\n\n"
     '# 실시간 경로는 빠르지만 잃을 수 있고, 기록 경로는 느리지만 확실하다. 순번으로 빈 곳만 기록에서 채우면 둘의 장점을 함께 얻는다',
     lab(P2),
     [chk('모든 메시지를 순번 차례로 적었고 /history 는 빠진 순번만 불렀다', C2)])

# ---- 실습 3: 느린 소비자
CONSUMER = r'''#!/usr/bin/env python3
# 이벤트 소비자 흉내. 127.0.0.1:8092/stream 에 붙어 이벤트를 받아 처리한다
import json, os, socket, sys, time
name = sys.argv[1]
roles = json.load(open('/srv/origin/roles.json'))
s = socket.create_connection(('127.0.0.1', 8092))
s.sendall(b'GET /stream HTTP/1.1\r\nHost: localhost\r\n\r\n')
if roles.get(name) == 'stuck':
    while True:
        time.sleep(3600)
while True:
    if not s.recv(65536):
        break
'''
P3 = put('/srv/origin/consumer.py', CONSUMER) + '\n'
A3 = r'''python3 -c "
import json, random
names = ['billing', 'search', 'audit', 'mailer', 'stats']
json.dump(dict((n, 'stuck' if i == 0 else 'ok') for i, n in enumerate(random.sample(names, 5))), open('/srv/origin/roles.json', 'w'))"
for n in billing search audit mailer stats; do
  nohup python3 /srv/origin/consumer.py $n >/dev/null 2>&1 &
  echo $! > /run/commlab/cons-$n.pid
done
i=0; until [ "$(grep -c " stream open" /var/log/commlab/rt.log)" -ge 5 ]; do i=$((i+1)); [ $i -lt 50 ] || exit 1; sleep 0.2; done
sleep 1
S=$(jq -r 'to_entries[] | select(.value == "stuck") | .key' /srv/origin/roles.json)
cat /run/commlab/cons-$S.pid > /var/tmp/.lab_slow
for n in billing search audit mailer stats; do [ $n = $S ] || cat /run/commlab/cons-$n.pid; done > /var/tmp/.lab_ok
rm -f /srv/origin/roles.json
'''
DEAD = 'dead() { ! kill -0 "$1" 2>/dev/null || [ "$(sed "s/.*) //" /proc/$1/stat 2>/dev/null | cut -c1)" = Z ]; }; '
C3A = (f'[ -s /var/tmp/.lab_slow ] && [ "$(tr -d "[:space:]" < {L}/slow.txt)" = "$(cat /var/tmp/.lab_slow)" ]')
C3B = DEAD + 'dead $(cat /var/tmp/.lab_slow) && for p in $(cat /var/tmp/.lab_ok); do dead $p && exit 1; done; true'
b.nt('쌓이기만 하는 느린 소비자 찾아 끄기',
     '이 터미널의 이벤트 서버 `localhost:8092` 에 소비자 프로세스 5개(`consumer.py billing`, `search`, `audit`, `mailer`, `stats`)가 붙어 있습니다. '
     '서버는 붙자마자 약 4 MB 의 밀린 이벤트를 보냅니다. 그런데 소비자 하나가 받은 것을 **읽지 않아** 그 연결에 데이터가 쌓여 있습니다.\n\n'
     '그 소비자의 **PID** 를 `/srv/lab/slow.txt` 에 적고, 그 프로세스만 끄세요(다른 소비자는 그대로 둡니다). 소비자 코드를 열어 보지 말고 소켓 상태로 찾으세요.',
     '`ss -tnp` 는 TCP 연결마다 Recv-Q(받았지만 앱이 아직 읽지 않은 바이트)와 Send-Q(보냈지만 상대가 아직 받지 않은 바이트), 그리고 그 소켓을 가진 프로세스를 보여 줍니다. 포트 8092 로 가는 연결만 골라 보세요.',
     "ss -tnp '( dport = :8092 or sport = :8092 )'\n"
     '# 서버 쪽(sport 8092) 한 줄의 Send-Q 가 크고, 짝이 되는 클라이언트 쪽 한 줄의 Recv-Q 가 크다. 그 줄의 users:(("python3",pid=...)) 가 느린 소비자\n'
     "P=$(ss -tnpH '( dport = :8092 )' | sort -k2 -n | tail -1 | grep -oE 'pid=[0-9]+' | cut -d= -f2)\n"
     'ps -o pid,args -p $P\necho $P > /srv/lab/slow.txt\nkill $P\n\n'
     '# 읽지 않는 소비자는 커널 버퍼(Recv-Q·Send-Q)를 채우고, 그다음은 서버의 보낼 큐가 쌓인다. 백프레셔가 없는 서버라면 메모리가 계속 는다',
     lab(P3, after=A3),
     [chk('느린 소비자의 PID 를 적었다', C3A),
      chk('느린 소비자만 꺼졌고 나머지 넷은 살아 있다', C3B)])

# ---- 실습 4: TTL 로 접속 상태
REDIS_START = r'''mkdir -p /run/commlab /srv/redis
if [ -f /run/commlab/redis.pid ]; then p=$(cat /run/commlab/redis.pid); if kill -0 "$p" 2>/dev/null && grep -q redis /proc/$p/cmdline 2>/dev/null; then kill -9 "$p" 2>/dev/null || true; fi; rm -f /run/commlab/redis.pid; fi
i=0; while nc -z 127.0.0.1 6379 2>/dev/null; do i=$((i+1)); [ $i -lt 25 ] || exit 1; sleep 0.2; done
rm -rf /srv/redis/*
redis-server --bind 127.0.0.1 --port 6379 --dir /srv/redis --save '' --appendonly no --daemonize yes --pidfile /run/commlab/redis.pid --logfile /var/log/commlab/redis.log
''' + wait_ports([6379])
A4 = REDIS_START + r'''python3 -c "
import random
names = ['ann', 'bob', 'cho', 'dan', 'eve', 'fay', 'gus']
random.shuffle(names)
k = random.randint(2, 4)
open('/var/tmp/.lab_on', 'w').write('\n'.join(sorted(names[:k])) + '\n')
open('/var/tmp/.lab_ghost', 'w').write(names[k] + '\n')"
for u in $(cat /var/tmp/.lab_on); do
  redis-cli SET presence:$u 1 EX 10 >/dev/null
  nohup sh -c "exec python3 -c \"
import subprocess, time
while True:
    time.sleep(3); subprocess.run(['redis-cli', 'SET', 'presence:$u', '1', 'EX', '10'], stdout=subprocess.DEVNULL)
\" presence-$u" >/dev/null 2>&1 &
  echo $! > /run/commlab/hb-$u.pid
done
redis-cli SET presence:$(cat /var/tmp/.lab_ghost) 1 >/dev/null
'''
C4A = f'[ "$(sed "/^$/d" {L}/online.txt | sort)" = "$(cat /var/tmp/.lab_on)" ] && [ "$(redis-cli EXISTS presence:$(cat /var/tmp/.lab_ghost))" = 0 ]'
C4B = ('a=$(redis-cli PTTL presence:me); [ "$a" -gt 0 ] && [ "$a" -le 10000 ] && sleep 4.5 && b=$(redis-cli PTTL presence:me) && [ "$b" -gt 6000 ] && [ "$b" -le 10000 ]')
b.nt('TTL 하트비트로 접속 상태 만들기',
     '이 터미널의 Redis(`redis-cli` 로 바로 붙음)에 채팅 서비스의 접속 상태가 있습니다. 규칙은 "접속 중인 클라이언트는 3초마다 `presence:사용자` 키를 **10초 TTL** 로 다시 써 둔다" 입니다. '
     '지금도 접속 중인 사용자 몇 명의 하트비트가 돌고 있습니다. 그런데 옛 버전 클라이언트가 남긴, **TTL 없이** 영원히 남는 키가 하나 섞여 있습니다.\n\n'
     '1. 지금 접속 중인 사용자 이름(키의 `presence:` 뒤)을 `/srv/lab/online.txt` 에 한 줄씩 적으세요(옛 버전이 남긴 유령과 3번의 `me` 는 빼고).\n'
     '2. 유령 키는 지우세요.\n'
     '3. 여러분도 사용자 `me` 로 접속하세요: 규칙대로 하트비트를 **백그라운드에서 계속** 돌려 `presence:me` 가 유지되게 하세요(채점이 몇 초 사이를 두고 TTL 이 다시 채워지는지 봅니다).',
     '`SCAN 0 MATCH presence:*` 로 키를 찾고, `TTL 키` 가 -1 이면 만료가 없는 키입니다. 하트비트는 `SET 키 값 EX 초` 를 반복하는 루프를 `nohup ... &` 로 띄우면 됩니다.',
     "for k in $(redis-cli --scan --pattern 'presence:*'); do echo \"$k $(redis-cli TTL $k)\"; done\n"
     "for k in $(redis-cli --scan --pattern 'presence:*'); do t=$(redis-cli TTL $k); if [ \"$t\" = -1 ]; then redis-cli DEL $k >/dev/null; else echo ${k#presence:}; fi; done | sort > /srv/lab/online.txt\n"
     "nohup sh -c 'while :; do redis-cli SET presence:me 1 EX 10 >/dev/null; sleep 3; done' >/dev/null 2>&1 &\n"
     'sleep 1; redis-cli TTL presence:me; cat /srv/lab/online.txt\n\n'
     '# TTL 은 하트비트 간격의 2~3배. 클라이언트가 죽으면 10초 안에 키가 사라진다. TTL 없이 쓴 키는 클라이언트가 죽어도 영원히 "접속 중" 으로 남는다',
     lab(after=A4),
     [chk('접속 중인 사용자를 맞게 적었고 유령 키를 지웠다', C4A),
      chk('presence:me 가 10초 TTL 로 유지되며 하트비트로 다시 채워진다', C4B)])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: '''curl -sN http://localhost:8090/feed > /tmp/feed.txt
head -n 40 /tmp/feed.txt

# event: alert 줄과 그 아래 네 줄만 남기고, 그 안의 code 값만 꺼낸다
grep -A 4 '^event: alert' /tmp/feed.txt | grep '"code"' | cut -d '"' -f 4 > /srv/lab/alerts.txt
cat /srv/lab/alerts.txt

# SSE 는 줄 단위가 아니라 "빈 줄로 끝나는 이벤트" 단위다. event 로 종류를 가르고, data 여러 줄은 \\n 으로 이어 하나로 만든다''',
    6: EX + '''# 받은 줄에서 JSON 만 남긴다
sleep 3 | python3 -m websockets ws://localhost:8090/ws | grep -o '{.*}' > /tmp/msgs.jsonl
tail -n 1 /tmp/msgs.jsonl     # last_seq

# 순번만 늘어놓고 건너뛴 번호를 찾는다
jq .seq /tmp/msgs.jsonl | tr '\\n' ' '

# 빠진 번호만 하나씩 받아 붙인다
curl -s "http://localhost:8090/history?seq=2" >> /tmp/msgs.jsonl
curl -s "http://localhost:8090/history?seq=10" >> /tmp/msgs.jsonl
curl -s "http://localhost:8090/history?seq=27" >> /tmp/msgs.jsonl
curl -s "http://localhost:8090/history?seq=30" >> /tmp/msgs.jsonl

# 순번 차례로 늘어놓고 text 만 적는다
jq -rs 'map(select(.seq)) | sort_by(.seq) | .[].text' /tmp/msgs.jsonl > /srv/lab/messages.txt
wc -l /srv/lab/messages.txt

# 실시간 경로는 빠르지만 잃을 수 있고, 기록 경로는 느리지만 확실하다. 순번으로 빈 곳만 기록에서 채우면 둘의 장점을 함께 얻는다''',
    7: EX + '''# 읽지 않으면 받은 쪽 커널에 데이터가 쌓여 Recv-Q 가 커진다. 8092 로 붙은 줄 가운데 Recv-Q 가 큰 줄의 pid 를 본다
ss -tnp dport = :8092
ps -o pid,args -p 50

echo 50 > /srv/lab/slow.txt
kill 50

# 읽지 않는 소비자는 커널 버퍼(Recv-Q·Send-Q)를 채우고, 그다음은 서버의 보낼 큐가 쌓인다. 백프레셔가 없는 서버라면 메모리가 계속 는다''',
    8: EX + '''# 키마다 남은 시간을 본다. -1 은 만료가 없다는 뜻이니 유령이다
for k in $(redis-cli --scan --pattern 'presence:*'); do echo "$k $(redis-cli TTL $k)"; done
redis-cli DEL presence:dan

cat > /srv/lab/online.txt <<'EOF'
ann
cho
eve
fay
EOF

# 3초마다 10초짜리 키를 다시 쓰는 하트비트를 백그라운드로 돌린다
nohup sh -c 'while true; do redis-cli SET presence:me 1 EX 10; sleep 3; done' > /dev/null 2>&1 &
sleep 1; redis-cli TTL presence:me

# TTL 은 하트비트 간격의 2~3배. 클라이언트가 죽으면 10초 안에 키가 사라진다. TTL 없이 쓴 키는 클라이언트가 죽어도 영원히 "접속 중" 으로 남는다''',
})

if __name__ == '__main__':
    preview(b)
