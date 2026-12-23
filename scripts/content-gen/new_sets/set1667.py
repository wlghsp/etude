import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from comm_lab import L, LOGD, put, setup, wait_ports
# 세트 1667: 서비스 간 통신 단원 182(실시간 전달) 네 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, Jiho 승인(단원당 2세트 → 4세트 보강).
# 1652·1658·1666 과 겹치지 않게 WebSocket 서버를 여러 대·오래 운영하는 쪽을 다룬다: Redis Pub/Sub 으로 서버 여러 대에 퍼뜨리기(fan-out),
#   업그레이드 핸드셰이크를 손으로(101, Sec-WebSocket-Accept, 하위 프로토콜), 핑·퐁 하트비트로 멈춘 클라이언트 끊기, 연결 수만큼 필요한 파일 디스크립터 한도.
#   재연결 지수 백오프·지터는 단원 184(1653·1659)에 있어 뺐다.
# 샌드박스 linux-comm: setup 이 작은 aiohttp WebSocket 서버(/srv/origin/wsd.py)와 redis-server(127.0.0.1:6379)를 PID 파일로 띄운다. 기록 /var/log/commlab/ws2.log.
#   파이썬 redis 모듈이 이미지에 없어, fan-out 실습은 RESP 를 직접 쓰는 작은 도우미(/srv/lab/resp.py: publish, subscribe)를 준다.
# 실제로 확인한 것(curl 7.81, aiohttp 3.8.1, websockets 13): curl 에 Upgrade 머리글을 손으로 붙이면 101 과 Sec-WebSocket-Accept 를 받고, 이어 오는 첫 텍스트 프레임이
#   0x81 길이 본문 그대로 찍힌다. Accept = base64(sha1(key + 258EAFA5-E914-47DA-95CA-C5AB0DC85B11)).
#   SIGSTOP 한 클라이언트도 커널이 TCP 에 응답해 연결은 그대로 남는다. aiohttp 3.8.1 heartbeat=N 은 N 초 뒤 핑을 보내고 N/2 초 더 퐁을 기다려, 멈춘 연결을 연결 뒤 약 1.5N 초에 닫는다(4→6.0, 5→7.5, 6→9.3초 실측).
#   ulimit -n 64 로 띄운 aiohttp 서버는 연결 50개 남짓부터 accept 가 "Too many open files" 로 실패한다.

DOCS = [{"title": "RFC 6455 The WebSocket Protocol", "url": "https://www.rfc-editor.org/rfc/rfc6455"},
        {"title": "MDN: WebSocket 서버 작성하기", "url": "https://developer.mozilla.org/ko/docs/Web/API/WebSockets_API/Writing_WebSocket_servers"},
        {"title": "Redis 문서: Pub/Sub", "url": "https://redis.io/docs/latest/develop/interact/pubsub/"},
        {"title": "aiohttp 문서: WebSocketResponse", "url": "https://docs.aiohttp.org/en/stable/web_reference.html#websocketresponse"}]

WSD = r'''#!/usr/bin/env python3
# 세트 1667 실습 WebSocket 서버. 사용: wsd.py 포트 모드(hs|plain). 설정 /srv/lab/ws.json(heartbeat), 기록 /var/log/commlab/ws2.log
import asyncio, json, os, sys, time
from aiohttp import web

PORT, MODE = int(sys.argv[1]), sys.argv[2]
CONF = json.load(open('/srv/lab/ws.json')) if os.path.exists('/srv/lab/ws.json') else {}
SECRET = {}
if os.path.exists('/srv/origin/secret.json'):
    SECRET = json.load(open('/srv/origin/secret.json'))
    os.remove('/srv/origin/secret.json')
live = set()


def log(*a):
    with open('/var/log/commlab/ws2.log', 'a') as f:
        f.write('%.3f %d %s\n' % (time.time(), PORT, ' '.join(str(x) for x in a)))


async def ws(req):
    if MODE == 'hs':
        offered = [p.strip() for p in req.headers.get('Sec-WebSocket-Protocol', '').split(',') if p.strip()]
        log('handshake key=%s proto=%s ua=%s' % (req.headers.get('Sec-WebSocket-Key', '-'), ','.join(offered) or '-', (req.headers.get('User-Agent') or '-').replace(' ', '_')))
        if 'lab.v1' not in offered:
            return web.Response(status=400, text='this endpoint speaks subprotocol lab.v1 only: offer it in Sec-WebSocket-Protocol\n')
        sock = web.WebSocketResponse(protocols=('lab.v1',))
        await sock.prepare(req)
        await sock.send_str(SECRET.get('token', 'token'))
        await asyncio.sleep(10)
        await sock.close()
        return sock
    sock = web.WebSocketResponse(heartbeat=CONF.get('heartbeat'))
    await sock.prepare(req)
    live.add(sock)
    log('open n=%d' % len(live))
    try:
        await sock.send_json({'type': 'hello', 'port': PORT})
        async for msg in sock:
            pass
    finally:
        live.discard(sock)
        log('close n=%d code=%s' % (len(live), sock.close_code))
    return sock


async def stats(req):
    return web.json_response({'connected': len(live)})


app = web.Application()
app.router.add_get('/ws', ws)
app.router.add_get('/stats', stats)
web.run_app(app, host='127.0.0.1', port=PORT, access_log=None, print=lambda *_: print('ws ready', flush=True))
'''


def kill_pid(name, pat):
    return (f'if [ -f /run/commlab/{name}.pid ]; then p=$(cat /run/commlab/{name}.pid); if kill -0 "$p" 2>/dev/null && grep -q {pat} /proc/$p/cmdline 2>/dev/null; then kill -9 "$p" 2>/dev/null || true; fi; rm -f /run/commlab/{name}.pid; fi\n')


def wait_free(ports):
    return ''.join(f'i=0; while nc -z 127.0.0.1 {p} 2>/dev/null; do i=$((i+1)); [ $i -lt 25 ] || exit 1; sleep 0.2; done\n' for p in ports)


# 앞 문제가 띄운 서버들을 PID 파일로 끈다(명령줄 패턴으로 찾지 않는다)
STOP_ALL = ('mkdir -p /run/commlab\n' + kill_pid('wsd', 'wsd') + kill_pid('chat8101', 'chat') + kill_pid('chat8102', 'chat') + kill_pid('redis', 'redis')
            + 'for f in /run/commlab/frozen*.pid; do [ -f "$f" ] || continue; p=$(cat "$f"); kill -CONT "$p" 2>/dev/null || true; if grep -q frozen /proc/$p/cmdline 2>/dev/null; then kill -9 "$p" 2>/dev/null || true; fi; rm -f "$f"; done\n'
            + wait_free([8101, 8102, 8120, 8130, 8140, 6379]))

REDIS_START = r'''mkdir -p /srv/redis /var/log/commlab; rm -rf /srv/redis/*
redis-server --bind 127.0.0.1 --port 6379 --dir /srv/redis --save '' --appendonly no --daemonize yes --pidfile /run/commlab/redis.pid --logfile /var/log/commlab/redis.log
''' + wait_ports([6379])

# wsd 를 다시 띄우는 스크립트(학습자가 설정을 바꾼 뒤 부른다). 포트·모드·추가 셸은 문제마다 다르다
def restart_wsd(port, mode, pre=''):
    return ('#!/bin/sh\n# 실습 WebSocket 서버(127.0.0.1:%d)를 다시 띄운다\n' % port + kill_pid('wsd', 'wsd') + wait_free([port]) + pre +
            f'nohup python3 /srv/origin/wsd.py {port} {mode} >>/var/log/commlab/wsd.out 2>&1 &\necho $! > /run/commlab/wsd.pid\n'
            f'i=0; until nc -z 127.0.0.1 {port} 2>/dev/null; do i=$((i+1)); [ $i -lt 50 ] || {{ tail -5 /var/log/commlab/wsd.out >&2; exit 1; }}; sleep 0.2; done\necho "server restarted"\n')


def lab(prep='', after='', files=None):
    body = STOP_ALL + 'rm -rf /srv/origin; mkdir -p /srv/origin\n' + put('/srv/origin/wsd.py', WSD) + '\n' + prep
    return setup('http', body=body, files=files, after=': >> /var/log/commlab/ws2.log\n' + after)


b = SetBuilder(1667, '실시간 전달 4: 서버 여러 대에 퍼뜨리기, 핸드셰이크 손으로, 하트비트, 연결 수 한도',
               'WebSocket 서버를 여러 대, 오래 운영할 때 필요한 것을 다룹니다. 서버 두 대에 붙은 사용자끼리 Redis Pub/Sub 으로 메시지를 퍼뜨리고, '
               '업그레이드 핸드셰이크를 curl 로 손수 보내 101 과 Sec-WebSocket-Accept 를 확인하고, 멈춘 클라이언트를 핑·퐁으로 끊고, 연결 수만큼 필요한 파일 디스크립터 한도를 늘립니다.',
               'linux-comm', '서비스 간 통신', 182, 34, '📣', DOCS, 1667)
b.use_case = '채팅·알림 서버를 여러 대로 늘렸더니 다른 서버의 사용자에게 메시지가 안 가거나, 유령 연결이 쌓이거나, 연결이 일정 수에서 더 늘지 않을 때 원인을 찾아 고칠 수 있어요.'

b.choice('서버를 두 대로 늘리자 생긴 일',
         '채팅 서버(WebSocket)를 로드밸런서 뒤에 두 대로 늘렸더니, 같은 방에 있어도 **다른 서버에 붙은 사람**에게는 메시지가 가지 않습니다. 가장 알맞은 해결은?',
         '각 서버는 자기에게 붙은 연결만 압니다. 서버끼리 메시지를 나눌 통로가 필요합니다.',
         ['서버들이 공용 Pub/Sub 채널로 글을 나눈다', '로드밸런서의 연결 유지 시간을 넉넉하게 늘린다', '서버마다 보낼 수 있는 메시지 크기를 키운다', '클라이언트가 두 서버에 번갈아 다시 붙게 한다'], 0,
         '각 서버가 받은 메시지를 Redis Pub/Sub 같은 공용 채널에 발행하고, 모든 서버가 그 채널을 구독해 자기 연결들에 보냅니다(fan-out). '
         '같은 방 사람을 한 서버로 모으는 고정 라우팅(sticky)도 있지만 방이 커지면 한계가 있습니다. Redis Pub/Sub 은 구독자가 없을 때의 메시지를 보관하지 않으니, 잃으면 안 되면 Streams 처럼 남는 통로를 씁니다.')
b.choice('Sec-WebSocket-Accept 가 하는 일',
         'WebSocket 핸드셰이크에서 클라이언트는 무작위 `Sec-WebSocket-Key` 를 보내고, 서버는 그것으로 계산한 `Sec-WebSocket-Accept` 를 101 응답에 담습니다. 이 확인의 목적은?',
         '보통의 HTTP 서버나 캐시 프록시가 우연히 101 비슷한 응답을 돌려주는 경우를 생각해 보세요.',
         ['상대가 정말 WebSocket 서버인지 확인한다', '이후 프레임을 암호화할 대칭 키를 나눠 갖는다', '클라이언트가 로그인한 사용자인지 확인한다', '연결이 끊긴 뒤 이어 붙일 번호를 정한다'], 0,
         'Accept 는 키에 정해진 GUID 를 붙여 SHA-1 하고 base64 한 값이라, WebSocket 을 아는 서버만 맞게 답할 수 있습니다. 엉뚱한 HTTP 서버나 캐시된 응답을 WebSocket 으로 잘못 믿지 않게 하는 장치입니다. '
         '암호화는 wss(TLS)가 하고, 인증은 쿠키·토큰 같은 별도 방법이 하며, 이어 붙이기 번호는 앱이 정합니다.')
b.choice('멈춘 클라이언트가 남는 이유',
         '노트북을 덮어 절전된 클라이언트의 WebSocket 이 서버의 접속자 수에 몇 시간씩 남아 있습니다. 서버가 이런 연결을 알아채려면?',
         'TCP 는 상대가 조용하기만 하면 연결이 살아 있는지 알지 못합니다.',
         ['주기적으로 핑을 보내 퐁이 없으면 닫는다', '클라이언트가 보낸 마지막 메시지 크기를 본다', 'TCP 연결 수를 운영체제 한도까지 늘린다', '서버가 접속자 수를 1분마다 0 으로 되돌린다'], 0,
         'TCP 는 데이터를 보내기 전에는 상대가 사라진 것을 모릅니다(반쯤 열린 연결). 서버가 WebSocket 핑 프레임을 주기적으로 보내고 정해진 시간 안에 퐁이 없으면 닫으면, 유령 연결이 오래 남지 않습니다. '
         '앱 수준의 핑 메시지로 해도 됩니다. TCP keepalive 는 기본 간격이 2시간이라 이 용도로는 너무 깁니다.')
b.fill('손으로 쓰는 업그레이드 요청',
       'WebSocket 으로 바꾸자는 HTTP/1.1 요청입니다. 빈칸을 채우세요.',
       '하나는 "이 연결을 다른 프로토콜로 바꾸자" 는 머리글 값(Connection 에 들어감), 하나는 바꿀 프로토콜 이름입니다. 서버가 받아들이면 101 로 답합니다.',
       'GET /ws HTTP/1.1\nHost: localhost:8130\nConnection: {0}\nUpgrade: {1}\nSec-WebSocket-Version: 13\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\nSec-WebSocket-Protocol: lab.v1',
       ['Upgrade', 'websocket', 'keep-alive', 'h2c', 'close', 'tcp'], [0, 1],
       '`Connection: Upgrade` 와 `Upgrade: websocket` 이 함께 있어야 서버가 프로토콜 전환을 시작하고, 받아들이면 `101 Switching Protocols` 와 `Sec-WebSocket-Accept` 로 답합니다. '
       '`h2c` 는 TLS 없는 HTTP/2 로 바꿀 때 쓰던 이름입니다. `Sec-WebSocket-Protocol` 은 그 위에서 쓸 하위 프로토콜을 제안하고, 서버가 하나를 골라 같은 머리글로 돌려줍니다.')

# ---- 실습 1: Redis Pub/Sub fan-out
RESP = r'''# Redis 에 직접 붙는 아주 작은 도우미 (이 이미지에는 파이썬 redis 모듈이 없다). asyncio 용.
#   await publish('채널', '글')        -> 받은 구독자 수
#   async for text in subscribe('채널'): ...   (끝나지 않는다. 백그라운드 작업으로 돌린다)
import asyncio

HOST, PORT = '127.0.0.1', 6379


def _cmd(*args):
    out = b'*%d\r\n' % len(args)
    for a in args:
        a = a.encode() if isinstance(a, str) else a
        out += b'$%d\r\n%s\r\n' % (len(a), a)
    return out


async def _read(r):
    line = (await r.readline()).rstrip(b'\r\n')
    t, rest = line[:1], line[1:]
    if t == b'*':
        return [await _read(r) for _ in range(int(rest))]
    if t == b'$':
        n = int(rest)
        if n < 0:
            return None
        data = await r.readexactly(n + 2)
        return data[:-2].decode()
    if t == b':':
        return int(rest)
    if t == b'-':
        raise RuntimeError(rest.decode())
    return rest.decode()


async def publish(channel, text):
    r, w = await asyncio.open_connection(HOST, PORT)
    w.write(_cmd('PUBLISH', channel, text))
    await w.drain()
    n = await _read(r)
    w.close()
    return n


async def subscribe(channel):
    r, w = await asyncio.open_connection(HOST, PORT)
    w.write(_cmd('SUBSCRIBE', channel))
    await w.drain()
    while True:
        msg = await _read(r)
        if isinstance(msg, list) and msg and msg[0] == 'message':
            yield msg[2]
'''
CHAT = r'''#!/usr/bin/env python3
# 채팅 서버. 사용: chat.py 포트. 받은 글을 {"from": 포트, "text": 글} 로 모든 접속자에게 보낸다
import asyncio, json, sys
from aiohttp import web, WSMsgType
sys.path.insert(0, '/srv/lab')
import resp  # Redis 도우미: resp.publish(채널, 글), resp.subscribe(채널)

PORT = int(sys.argv[1])
clients = set()


async def broadcast(text):
    for c in list(clients):
        try:
            await c.send_str(text)
        except ConnectionError:
            clients.discard(c)


async def ws(req):
    sock = web.WebSocketResponse()
    await sock.prepare(req)
    clients.add(sock)
    try:
        async for msg in sock:
            if msg.type == WSMsgType.TEXT:
                await broadcast(json.dumps({'from': PORT, 'text': msg.data}))
    finally:
        clients.discard(sock)
    return sock


app = web.Application()
app.router.add_get('/ws', ws)
web.run_app(app, host='127.0.0.1', port=PORT, access_log=None, print=None)
'''
CHAT_RESTART = ('#!/bin/sh\n# 채팅 서버 두 대(127.0.0.1:8101, 8102)를 /srv/lab/chat.py 로 다시 띄운다\n' + kill_pid('chat8101', 'chat') + kill_pid('chat8102', 'chat') + wait_free([8101, 8102]) +
                'for p in 8101 8102; do nohup python3 /srv/lab/chat.py $p >>/var/log/commlab/chat.out 2>&1 & echo $! > /run/commlab/chat$p.pid; done\n'
                'for p in 8101 8102; do i=0; until nc -z 127.0.0.1 $p 2>/dev/null; do i=$((i+1)); [ $i -lt 50 ] || { tail -5 /var/log/commlab/chat.out >&2; exit 1; }; sleep 0.2; done; done\necho "chat servers restarted"\n')
G1 = r'''python3 -c "
import json, time, random
from websockets.sync.client import connect
a = connect('ws://127.0.0.1:8101/ws', open_timeout=3); b = connect('ws://127.0.0.1:8102/ws', open_timeout=3)
time.sleep(0.5)
def got(ws, text, wait):
    n, end = 0, time.time() + wait
    while time.time() < end:
        try:
            m = json.loads(ws.recv(timeout=max(0.05, end - time.time())))
        except TimeoutError:
            break
        if m.get('text') == text:
            n += 1
    return n
t1 = 'g1-%d' % random.randint(0, 10**9); a.send(t1)
ok1 = got(b, t1, 2) == 1 and got(a, t1, 0.5) == 1
t2 = 'g2-%d' % random.randint(0, 10**9); b.send(t2)
ok2 = got(a, t2, 2) == 1 and got(b, t2, 0.5) == 1
raise SystemExit(0 if ok1 and ok2 else 1)
" && [ "$(redis-cli PUBSUB NUMSUB chat | tail -1)" -ge 2 ]'''
SOL1 = r'''#!/usr/bin/env python3
import asyncio, json, sys
from aiohttp import web, WSMsgType
sys.path.insert(0, '/srv/lab')
import resp

PORT = int(sys.argv[1])
clients = set()


async def broadcast(text):
    for c in list(clients):
        try:
            await c.send_str(text)
        except ConnectionError:
            clients.discard(c)


async def relay(app):
    async def loop():
        async for text in resp.subscribe('chat'):
            await broadcast(text)
    app['relay'] = asyncio.create_task(loop())


async def ws(req):
    sock = web.WebSocketResponse()
    await sock.prepare(req)
    clients.add(sock)
    try:
        async for msg in sock:
            if msg.type == WSMsgType.TEXT:
                await resp.publish('chat', json.dumps({'from': PORT, 'text': msg.data}))
    finally:
        clients.discard(sock)
    return sock


app = web.Application()
app.router.add_get('/ws', ws)
app.on_startup.append(relay)
web.run_app(app, host='127.0.0.1', port=PORT, access_log=None, print=None)
'''
b.nt('서버 두 대의 접속자에게 메시지 퍼뜨리기',
     '이 터미널에 채팅 서버가 두 대 떠 있습니다: `ws://localhost:8101/ws`, `ws://localhost:8102/ws`(코드 `/srv/lab/chat.py`, 고친 뒤 `sh /srv/lab/restart-chat.sh`). '
     '서버는 받은 글을 `{"from": 포트, "text": 글}` 로 **자기에게 붙은 접속자에게만** 보냅니다. 그래서 8101 에 붙은 사람이 쓴 글이 8102 사람에게 가지 않습니다. Redis 가 `localhost:6379` 에 떠 있습니다.\n\n'
     '`chat.py` 를 고쳐, 어느 서버에서 쓴 글이든 **두 서버의 모든 접속자가 정확히 한 번씩** 받게 하세요. 서버끼리는 Redis Pub/Sub 채널 **`chat`** 으로 나눕니다. '
     '파이썬 redis 모듈이 없어서 `/srv/lab/resp.py` 에 `publish`·`subscribe` 도우미를 두었습니다.\n\n'
     '시험: 터미널 둘에서 `python3 -m websockets ws://localhost:8101/ws` 와 `...8102/ws` 로 붙어 글을 써 보세요.',
     '받은 글을 바로 자기 접속자에게 보내지 말고 `chat` 채널에 발행하고, 서버가 뜰 때 그 채널을 구독하는 백그라운드 작업(aiohttp `app.on_startup` 에서 `asyncio.create_task`)이 받은 글을 자기 접속자에게 보내게 하세요. '
     '둘 다 하면 같은 서버 접속자가 두 번 받습니다.',
     "cat > /srv/lab/chat.py <<'EOF'\n" + SOL1 + "EOF\nsh /srv/lab/restart-chat.sh\nredis-cli PUBSUB NUMSUB chat      # 구독자 2\n\n"
     '# 서버는 받은 글을 채널에 발행만 하고, 보내기는 구독한 쪽에서 한 번만 한다. 그래서 같은 서버 접속자도 한 번, 다른 서버 접속자도 한 번 받는다',
     lab(prep=REDIS_START, files={f'{L}/resp.py': RESP, f'{L}/chat.py': CHAT, f'{L}/restart-chat.sh': CHAT_RESTART},
         after='chmod 755 /srv/lab/restart-chat.sh\nsh /srv/lab/restart-chat.sh >/dev/null\n'),
     [chk('두 서버의 접속자가 서로의 글을 정확히 한 번씩 받고, 두 서버가 chat 채널을 구독한다', G1)])

# ---- 실습 2: 핸드셰이크 손으로
P2 = r'''T="wst-$(head -c 6 /dev/urandom | od -An -tx1 | tr -d ' \n')"; echo $T > /var/tmp/.lab_tok
echo "{\"token\": \"$T\"}" > /srv/origin/secret.json
'''
G2A = f'[ -s /var/tmp/.lab_tok ] && [ "$(tr -d "[:space:]" < {L}/token.txt)" = "$(cat /var/tmp/.lab_tok)" ]'
G2B = ('set -- $(cat ' + L + '/handshake.txt); [ -n "$1" ] && [ -n "$2" ] && [ "$(printf %s "$1" | base64 -d 2>/dev/null | wc -c)" = 16 ] && '
       '[ "$2" = "$(printf %s "${1}258EAFA5-E914-47DA-95CA-C5AB0DC85B11" | sha1sum | cut -d" " -f1 | xxd -r -p | base64)" ] && '
       'grep -F " handshake key=$1 proto=lab.v1 " ' + LOGD + '/ws2.log | grep -q "ua=curl"')
b.nt('WebSocket 핸드셰이크를 curl 로 손수 보내기',
     '이 터미널의 `http://localhost:8130/ws` 는 WebSocket 끝점입니다(기록 `/var/log/commlab/ws2.log`). 업그레이드되면 서버가 **토큰 한 줄을 텍스트 프레임으로** 보냅니다.\n\n'
     'WebSocket 클라이언트 라이브러리 없이 **curl 로 업그레이드 요청을 직접** 만들어 보내세요.\n'
     '1. 무작위 16바이트를 base64 로 만든 값을 `Sec-WebSocket-Key` 로 보내고, `101` 응답을 받으세요. 서버가 거절하면 응답 본문을 읽고 요청을 고치세요.\n'
     '2. 보낸 키와 응답의 `Sec-WebSocket-Accept` 를 `/srv/lab/handshake.txt` 에 `키 Accept값` 한 줄로 적고, Accept 가 키로 계산한 값과 같은지 직접 확인하세요.\n'
     '3. 101 뒤에 온 첫 프레임의 토큰 글자(`wst-` 로 시작)를 `/srv/lab/token.txt` 에 적으세요.',
     'curl 에 `-H` 로 `Connection`, `Upgrade`, `Sec-WebSocket-Version: 13`, `Sec-WebSocket-Key` 를 붙이고 `-i`(응답 머리글 보기), `--max-time 2`(연결이 열린 채 있으니) 를 주세요. '
     'Accept 는 키 뒤에 `258EAFA5-E914-47DA-95CA-C5AB0DC85B11` 을 붙여 SHA-1 한 **바이트**를 base64 한 값입니다(16진 글자를 base64 하면 다름).',
     'K=$(head -c 16 /dev/urandom | base64)\n'
     'H="-H Connection:Upgrade -H Upgrade:websocket -H Sec-WebSocket-Version:13 -H Sec-WebSocket-Key:$K"\n'
     'curl -si --max-time 2 $H http://localhost:8130/ws                       # 400: 하위 프로토콜 lab.v1 을 제안하라\n'
     'curl -si --max-time 2 $H -H "Sec-WebSocket-Protocol: lab.v1" http://localhost:8130/ws > /tmp/hs.out\n'
     'head -c 400 /tmp/hs.out | cat -A | head -8                                # 101, Sec-WebSocket-Accept, 그 뒤 프레임(0x81 길이 토큰)\n'
     'A=$(grep -a -i "^sec-websocket-accept:" /tmp/hs.out | cut -d" " -f2 | tr -d "\\r")\n'
     'printf %s "${K}258EAFA5-E914-47DA-95CA-C5AB0DC85B11" | sha1sum | cut -d" " -f1 | xxd -r -p | base64   # A 와 같다\n'
     'echo "$K $A" > /srv/lab/handshake.txt\ngrep -ao "wst-[0-9a-f]*" /tmp/hs.out > /srv/lab/token.txt\n\n'
     '# 101 뒤로는 HTTP 가 아니라 WebSocket 프레임이다. 첫 바이트 0x81 = FIN + 텍스트, 둘째 바이트 = 길이(서버 프레임은 마스크 없음)',
     lab(P2, files={f'{L}/restart.sh': restart_wsd(8130, 'hs')}, after='sh /srv/lab/restart.sh >/dev/null; rm -f /srv/lab/restart.sh\n'),
     [chk('101 뒤 첫 프레임의 토큰을 적었다', G2A),
      chk('curl 로 lab.v1 을 제안해 보낸 키와 맞는 Accept 를 적었다', G2B)])

# ---- 실습 3: 하트비트로 멈춘 클라이언트 끊기
FROZEN = r'''#!/usr/bin/env python3
# 접속만 해 두는 클라이언트(노트북을 덮으면 이 프로세스가 멈춘 것과 같다)
import sys, time
from websockets.sync.client import connect
ws = connect('ws://127.0.0.1:8120/ws')
ws.recv()
while True:
    time.sleep(3600)
'''
A3 = put('/srv/origin/frozen.py', FROZEN) + r'''
for i in 1 2 3; do nohup python3 /srv/origin/frozen.py >/dev/null 2>&1 & echo $! > /run/commlab/frozen$i.pid; done
i=0; until [ "$(curl -s localhost:8120/stats | jq .connected)" = 3 ]; do i=$((i+1)); [ $i -lt 50 ] || exit 1; sleep 0.2; done
for i in 1 2 3; do kill -STOP $(cat /run/commlab/frozen$i.pid); done
'''
G3 = r'''cnt() { curl -s --max-time 2 localhost:8120/stats | jq -r .connected; }
jq -e '(.heartbeat // 0) > 0 and .heartbeat <= 4' /srv/lab/ws.json >/dev/null || exit 1
nohup python3 /srv/origin/frozen.py >/dev/null 2>&1 & P=$!
echo $P > /run/commlab/frozen9.pid
i=0; base=''
while [ $i -lt 30 ]; do c=$(cnt); [ -n "$c" ] && [ "$c" -ge 1 ] && grep -q " open n=$c$" /var/log/commlab/ws2.log && base=$c && break; i=$((i+1)); sleep 0.1; done
[ -n "$base" ] || { kill -9 $P; exit 1; }
kill -STOP $P; sleep 8
c=$(cnt); kill -CONT $P 2>/dev/null; kill -9 $P 2>/dev/null; rm -f /run/commlab/frozen9.pid
[ "$c" -lt "$base" ] && [ "$c" = 0 ]'''
b.nt('멈춘 클라이언트를 하트비트로 끊기',
     '이 터미널의 WebSocket 서버 `ws://localhost:8120/ws` 는 접속자 수를 `http://localhost:8120/stats` 로 보여 줍니다. 지금 3명이 붙어 있는데, 모두 **멈춘** 클라이언트입니다'
     '(프로세스가 정지돼 TCP 연결만 남음. 노트북을 덮은 것과 같음). 서버는 이 연결들을 영원히 접속자로 셉니다.\n\n'
     '서버 설정 `/srv/lab/ws.json` 의 `heartbeat`(초, 지금 `null` = 끔)를 고쳐, 퐁이 없는 연결을 **8초 안에** 닫게 하고 `sh /srv/lab/restart.sh` 로 다시 띄우세요. '
     '채점은 새 클라이언트를 붙였다가 멈춰 두고, 몇 초 뒤 서버가 그 연결을 스스로 닫았는지 봅니다. 하트비트 간격은 4초 이하로 두세요.',
     'aiohttp 의 `WebSocketResponse(heartbeat=N)` 은 N 초마다 핑을 보내고, 퐁이 정해진 시간(aiohttp 3.8 은 간격의 절반) 안에 오지 않으면 연결을 닫습니다. 그래서 실제로 닫히는 때는 간격보다 늦습니다. 다시 띄운 뒤 `curl localhost:8120/stats` 와 기록 `/var/log/commlab/ws2.log` 를 보세요.',
     "curl -s localhost:8120/stats            # {\"connected\": 3}\necho '{\"heartbeat\": 3}' > /srv/lab/ws.json\nsh /srv/lab/restart.sh\n"
     'curl -s localhost:8120/stats            # 다시 띄우며 옛 연결은 끊겼다. 이제 새로 붙는 멈춘 클라이언트도 몇 초 안에 닫힌다\n\n'
     '# 반쯤 열린 연결은 TCP 만으로는 알 수 없다. 서버가 핑을 보내 답이 없으면 닫아야 접속자 수·메모리가 정확해진다',
     lab(files={f'{L}/ws.json': '{"heartbeat": null}\n', f'{L}/restart.sh': restart_wsd(8120, 'plain')},
         after='chmod 755 /srv/lab/restart.sh\nsh /srv/lab/restart.sh >/dev/null\n' + A3),
     [chk('새로 붙었다가 멈춘 클라이언트를 서버가 8초 안에 닫는다(하트비트 4초 이하)', G3)])

# ---- 실습 4: 파일 디스크립터 한도
G4 = r'''python3 -c "
import asyncio, websockets
async def one():
    try:
        async with websockets.connect('ws://127.0.0.1:8140/ws', open_timeout=6) as w:
            await asyncio.wait_for(w.recv(), 6)
            await asyncio.sleep(1.5)
            return 1
    except Exception:
        return 0
async def main():
    r = await asyncio.gather(*[one() for _ in range(200)])
    raise SystemExit(0 if sum(r) == 200 else 1)
asyncio.run(main())
"'''
b.nt('연결이 50개 남짓에서 더 늘지 않는 서버 고치기',
     '이 터미널의 WebSocket 서버 `ws://localhost:8140/ws` 는 붙으면 `{"type": "hello"}` 를 보냅니다. 시험해 보니 동시 연결이 50개 남짓을 넘으면 새 연결이 붙지 않습니다. '
     '서버는 `sh /srv/lab/restart.sh` 로 띄우고, 출력은 `/var/log/commlab/wsd.out` 에 남습니다.\n\n'
     '원인을 찾아 고쳐 **동시 연결 200개**가 모두 hello 를 받게 하세요(채점이 200개를 한꺼번에 붙여 봅니다). 서버 코드는 바꾸지 않습니다.\n\n'
     '시험: `python3 -c "import asyncio, websockets\nasync def one():\n    async with websockets.connect(\'ws://127.0.0.1:8140/ws\') as w: await w.recv(); await asyncio.sleep(2)\n'
     'async def main(): print(await asyncio.gather(*[one() for _ in range(100)], return_exceptions=True))\nasyncio.run(main())"`',
     '연결 하나가 파일 디스크립터 하나를 씁니다. 서버 프로세스의 한도는 `/proc/PID/limits` 의 `Max open files` 에서, 지금 연 수는 `ls /proc/PID/fd | wc -l` 로 봅니다. PID 는 `/run/commlab/wsd.pid` 에 있습니다.',
     'tail -3 /var/log/commlab/wsd.out                 # Too many open files\n'
     'grep "open files" /proc/$(cat /run/commlab/wsd.pid)/limits\n'
     'cat /srv/lab/restart.sh                          # ulimit -n 64 로 띄우고 있다\n'
     "sed -i 's/ulimit -n 64/ulimit -n 4096/' /srv/lab/restart.sh\nsh /srv/lab/restart.sh\n"
     'grep "open files" /proc/$(cat /run/commlab/wsd.pid)/limits\n\n'
     '# 실시간 서버는 접속자마다 소켓(파일 디스크립터)을 붙잡고 있다. systemd 는 LimitNOFILE, 컨테이너는 --ulimit nofile 로 정한다. 커널 전체 한도(fs.file-max)와 메모리도 함께 본다',
     lab(files={f'{L}/restart.sh': restart_wsd(8140, 'plain', pre='ulimit -n 64\n')}, after='chmod 755 /srv/lab/restart.sh\nsh /srv/lab/restart.sh >/dev/null\n'),
     [chk('동시 연결 200개가 모두 hello 를 받는다', G4)])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    6: EX + '''openssl rand -base64 16     # 이 값을 키로 쓴다

# 400 이 오고, 본문에 하위 프로토콜 lab.v1 을 제안하라고 나온다
curl -si -m 2 -H "Connection: Upgrade" -H "Upgrade: websocket" -H "Sec-WebSocket-Version: 13" -H "Sec-WebSocket-Key: LWm1vCeBDIVEp67kA5e35w==" http://localhost:8130/ws

# 프로토콜을 제안하면 101 이 오고, 그 뒤에 토큰이 온다
curl -si -m 2 -H "Connection: Upgrade" -H "Upgrade: websocket" -H "Sec-WebSocket-Version: 13" -H "Sec-WebSocket-Key: LWm1vCeBDIVEp67kA5e35w==" -H "Sec-WebSocket-Protocol: lab.v1" http://localhost:8130/ws > /tmp/hs.txt
cat -v /tmp/hs.txt

# 키 뒤에 표준이 정한 문자열을 붙여 SHA-1 을 구하면 Sec-WebSocket-Accept 와 같다
printf %s "LWm1vCeBDIVEp67kA5e35w==258EAFA5-E914-47DA-95CA-C5AB0DC85B11" | openssl dgst -sha1 -binary | base64
echo "LWm1vCeBDIVEp67kA5e35w== o9x8Jf9/LKdZ9SPBPuYeVyLO5fg=" > /srv/lab/handshake.txt
echo wst-37ddfa43553d > /srv/lab/token.txt

# 101 뒤로는 HTTP 가 아니라 WebSocket 프레임이다. 첫 바이트 0x81 = FIN + 텍스트, 둘째 바이트 = 길이(서버 프레임은 마스크 없음)''',
    8: '''# 문제 글의 시험 명령을 한 번 돌린 뒤 기록을 보면 Too many open files 가 있다
tail -n 3 /var/log/commlab/wsd.out

# 접속 하나가 열린 파일 하나를 쓴다. 띄우는 스크립트가 한도를 64 로 묶고 있다
```edit /srv/lab/restart.sh
-ulimit -n 64
+ulimit -n 4096
```

sh /srv/lab/restart.sh
grep "open files" /proc/$(cat /run/commlab/wsd.pid)/limits

# 실시간 서버는 접속자마다 소켓(파일 디스크립터)을 붙잡고 있다. systemd 는 LimitNOFILE, 컨테이너는 --ulimit nofile 로 정한다. 커널 전체 한도(fs.file-max)와 메모리도 함께 본다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    5: dict(file='/srv/lab/chat.py', runs=['sh /srv/lab/restart-chat.sh', 'redis-cli PUBSUB NUMSUB chat'], code=r'''
#!/usr/bin/env python3
# 채팅 서버. 사용: chat.py 포트. 받은 글을 {"from": 포트, "text": 글} 로 모든 접속자에게 보낸다
import asyncio, json, sys
from aiohttp import web, WSMsgType
sys.path.insert(0, '/srv/lab')
import resp  # Redis 도우미: resp.publish(채널, 글), resp.subscribe(채널)

PORT = int(sys.argv[1])
clients = set()


async def broadcast(text):
    # 이 서버에 붙은 접속자 모두에게 보낸다
    for c in list(clients):
        try:
            await c.send_str(text)
        except ConnectionError:
            clients.discard(c)


async def relay():
    # 서버가 뜰 때 백그라운드로 돌기 시작한다
    #[ 채널 chat 을 구독해 온 글마다 broadcast 로 내 접속자에게 보낸다 (async for text in resp.subscribe(채널))
    #> 두 서버가 모두 채널을 구독하니, 어느 서버에서 쓴 글이든 두 서버의 접속자가 받는다
    #| pass
    async for text in resp.subscribe('chat'):
        await broadcast(text)
    #]


async def ws(req):
    sock = web.WebSocketResponse()
    await sock.prepare(req)
    clients.add(sock)
    try:
        async for msg in sock:
            if msg.type == WSMsgType.TEXT:
                text = json.dumps({'from': PORT, 'text': msg.data})
                #[ 바로 보내지 말고 채널 chat 에 발행한다 (resp.publish)
                #> 여기서 broadcast 까지 하면 이 서버 접속자는 같은 글을 두 번 받는다. 발행만 하고 보내기는 relay 에 맡긴다
                #| await broadcast(text)
                await resp.publish('chat', text)
                #]
    finally:
        clients.discard(sock)
    return sock


async def start_relay(app):
    app['relay'] = asyncio.create_task(relay())


app = web.Application()
app.router.add_get('/ws', ws)
app.on_startup.append(start_relay)
web.run_app(app, host='127.0.0.1', port=PORT, access_log=None, print=None)
'''),
})

if __name__ == '__main__':
    preview(b)
