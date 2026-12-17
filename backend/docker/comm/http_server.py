#!/usr/bin/env python3
# 서비스 간 통신 실습용 HTTP 서버 (localhost:8080, HTTP/1.1). comm-lab-start http 가 띄운다.
# 같은 사건(주문 이벤트)을 여러 방식으로 받아 보게 한다: 짧은 폴링 /events, 롱 폴링 /events/wait, SSE /stream, WebSocket /ws.
# 그 밖에 /slow(지연), /flaky(일부러 실패), POST /orders(멱등 키), /stats(경로별 요청 수).
# 설정: /srv/lab/http.json (없으면 기본값). 예) {"event_ms": 2000, "flaky": {"fail_first": 3, "status": 503, "retry_after": 1},
#        "orders": {"fail_after_commit": 1}}
# 기록: /var/log/commlab/http.log (요청이 들어올 때 한 줄: 시각 메서드 경로 rid=X-Request-ID lei=Last-Event-ID idem=Idempotency-Key)
#       /var/log/commlab/events.log (만든 사건), /var/log/commlab/orders.log (실제로 만든 주문)
import asyncio
import json
import os
import random
import time
from collections import Counter

from aiohttp import WSMsgType, web

LOGDIR = '/var/log/commlab'
CONF = '/srv/lab/http.json'


def load_conf():
    try:
        with open(CONF) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


C = load_conf()
EVENT_MS = int(C.get('event_ms', 2000))
FLAKY = C.get('flaky', {})
ORDERS_CONF = C.get('orders', {})
SEED = int(C.get('seed', random.randint(1000, 9999)))

events = []          # [{"id": n, "type": "order", "order": "...", "amount": n, "ts": t}]
new_event = asyncio.Event()
stats = Counter()
flaky_count = Counter()
orders = {}          # 멱등 키 -> 주문
order_seq = [0]
commit_fails = [int(ORDERS_CONF.get('fail_after_commit', 0))]


def append(name, line):
    with open(os.path.join(LOGDIR, name), 'a') as f:
        f.write(line + '\n')


@web.middleware
async def access_log(request, handler):
    stats[request.path] += 1
    append('http.log', '%.3f %s %s rid=%s lei=%s idem=%s' % (
        time.time(), request.method, request.path_qs,
        request.headers.get('X-Request-ID', '-'),
        request.headers.get('Last-Event-ID', '-'),
        request.headers.get('Idempotency-Key', '-')))
    return await handler(request)


async def producer(app):
    rnd = random.Random(SEED)
    n = 0
    while True:
        await asyncio.sleep(EVENT_MS / 1000.0)
        n += 1
        ev = {'id': n, 'type': 'order', 'order': 'ord-%d-%d' % (SEED, n), 'amount': rnd.randint(1, 99) * 100, 'ts': round(time.time(), 3)}
        events.append(ev)
        append('events.log', json.dumps(ev))
        new_event.set()
        new_event.clear()


async def start_producer(app):
    app['producer'] = asyncio.create_task(producer(app))


def after_id(request):
    try:
        return int(request.query.get('after', '0'))
    except ValueError:
        raise web.HTTPBadRequest(text='after must be an integer\n')


async def index(request):
    return web.json_response({'service': 'commlab', 'endpoints': ['/events', '/events/wait', '/stream', '/ws', '/slow', '/flaky', '/orders', '/stats']})


async def poll(request):
    a = after_id(request)
    return web.json_response([e for e in events if e['id'] > a])


async def long_poll(request):
    a = after_id(request)
    try:
        timeout = min(max(float(request.query.get('timeout', '25')), 1.0), 60.0)
    except ValueError:
        raise web.HTTPBadRequest(text='timeout must be a number\n')
    end = time.time() + timeout
    while True:
        got = [e for e in events if e['id'] > a]
        if got:
            return web.json_response(got)
        left = end - time.time()
        if left <= 0:
            return web.Response(status=204)
        try:
            await asyncio.wait_for(new_event.wait(), timeout=left)
        except asyncio.TimeoutError:
            pass


async def sse(request):
    resp = web.StreamResponse(headers={'Content-Type': 'text/event-stream', 'Cache-Control': 'no-cache'})
    await resp.prepare(request)
    try:
        last = int(request.headers.get('Last-Event-ID', request.query.get('after', '0')) or 0)
    except ValueError:
        last = 0
    await resp.write(b'retry: 3000\n\n')
    beat = time.time()
    while True:
        for e in [e for e in events if e['id'] > last]:
            await resp.write(('id: %d\nevent: %s\ndata: %s\n\n' % (e['id'], e['type'], json.dumps(e))).encode())
            last = e['id']
        if time.time() - beat > 15:
            await resp.write(b': ping\n\n')
            beat = time.time()
        try:
            await asyncio.wait_for(new_event.wait(), timeout=5)
        except asyncio.TimeoutError:
            pass


async def ws(request):
    sock = web.WebSocketResponse(heartbeat=20)
    await sock.prepare(request)
    await sock.send_json({'type': 'hello', 'last_id': events[-1]['id'] if events else 0})
    state = {'sub': False, 'last': events[-1]['id'] if events else 0}

    async def pusher():
        while not sock.closed:
            if state['sub']:
                for e in [e for e in events if e['id'] > state['last']]:
                    await sock.send_json(e)
                    state['last'] = e['id']
            try:
                await asyncio.wait_for(new_event.wait(), timeout=5)
            except asyncio.TimeoutError:
                pass

    task = asyncio.create_task(pusher())
    try:
        async for msg in sock:
            if msg.type != WSMsgType.TEXT:
                continue
            try:
                body = json.loads(msg.data)
            except ValueError:
                await sock.send_json({'type': 'echo', 'text': msg.data})
                continue
            op = body.get('op') if isinstance(body, dict) else None
            append('ws.log', '%.3f op=%s' % (time.time(), op))
            if op == 'subscribe':
                state['sub'] = True
                if 'after' in body:
                    state['last'] = int(body['after'])
                await sock.send_json({'type': 'subscribed', 'after': state['last']})
            elif op == 'unsubscribe':
                state['sub'] = False
                await sock.send_json({'type': 'unsubscribed'})
            elif op == 'ping':
                await sock.send_json({'type': 'pong', 'ts': round(time.time(), 3)})
            else:
                await sock.send_json({'type': 'error', 'error': 'unknown op'})
    finally:
        task.cancel()
    return sock


async def slow(request):
    try:
        ms = min(max(int(request.query.get('ms', '500')), 0), 30000)
    except ValueError:
        raise web.HTTPBadRequest(text='ms must be an integer\n')
    await asyncio.sleep(ms / 1000.0)
    return web.json_response({'slept_ms': ms, 'ts': round(time.time(), 3)})


async def flaky(request):
    flaky_count['n'] += 1
    n = flaky_count['n']
    fail_first = int(FLAKY.get('fail_first', 0))
    if n <= fail_first:
        headers = {}
        if FLAKY.get('retry_after') is not None:
            headers['Retry-After'] = str(FLAKY['retry_after'])
        return web.json_response({'error': 'temporarily unavailable', 'attempt': n}, status=int(FLAKY.get('status', 503)), headers=headers)
    return web.json_response({'ok': True, 'attempt': n})


async def create_order(request):
    key = request.headers.get('Idempotency-Key')
    if key and key in orders:
        return web.json_response(orders[key], status=200)
    try:
        body = await request.json()
    except ValueError:
        body = {}
    order_seq[0] += 1
    order = {'order_id': 'o-%d-%d' % (SEED, order_seq[0]), 'item': body.get('item'), 'qty': body.get('qty')}
    append('orders.log', json.dumps(dict(order, key=key or '-')))
    if key:
        orders[key] = order
    if commit_fails[0] > 0:
        # 주문은 만들었지만 응답 전에 실패한 것처럼 보인다(재시도하면 중복이 생기는 상황)
        commit_fails[0] -= 1
        return web.json_response({'error': 'upstream timeout'}, status=504)
    return web.json_response(order, status=201)


async def get_stats(request):
    return web.json_response(dict(stats))


def main():
    os.makedirs(LOGDIR, exist_ok=True)
    app = web.Application(middlewares=[access_log])
    app.router.add_get('/', index)
    app.router.add_get('/events', poll)
    app.router.add_get('/events/wait', long_poll)
    app.router.add_get('/stream', sse)
    app.router.add_get('/ws', ws)
    app.router.add_get('/slow', slow)
    app.router.add_get('/flaky', flaky)
    app.router.add_post('/orders', create_order)
    app.router.add_get('/stats', get_stats)
    app.on_startup.append(start_producer)
    web.run_app(app, host='127.0.0.1', port=8080, access_log=None, print=lambda *_: print('http ready', flush=True))


if __name__ == '__main__':
    main()
