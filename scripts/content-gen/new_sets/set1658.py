import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from comm_lab import L, LOGD, put, setup, haproxy_cfg
import json
# 세트 1658: 서비스 간 통신 단원 182(실시간 전달) 두 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-17 Jiho "계속 진행"(단원마다 두 번째 세트).
# 1652 는 롱 폴링·SSE 이어 받기·WebSocket 구독·SSE 프록시 시간 제한이었다. 여기서는 프록시 뒤 WebSocket(timeout tunnel), 끊기는 SSE 를 스스로 이어 받는 클라이언트,
#   짧은 폴링과 롱 폴링의 요청 수 비교, WebSocket 메시지 크기 한도(닫힘 코드 1009)를 다룬다.
# 실제로 확인한 것(HAProxy 2.4, aiohttp 3.8, websockets 13): 업그레이드된 WebSocket 은 HAProxy 의 timeout tunnel 을 따르고, 없으면 timeout client/server 로 끊긴다.
#   aiohttp WebSocketResponse 의 기본 max_msg_size 는 4 MiB(4194304)이고, 넘는 메시지에는 1009(message too big)로 닫는다. JSON 이 아닌 글은 {"type": "echo"} 로 돌려준다.

DOCS = [{"title": "MDN: WebSocket.close() 와 닫힘 코드", "url": "https://developer.mozilla.org/ko/docs/Web/API/WebSocket/close"},
        {"title": "HAProxy 2.4: timeout tunnel", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-timeout%20tunnel"},
        {"title": "HTML 표준: Server-sent events (재연결과 Last-Event-ID)", "url": "https://html.spec.whatwg.org/multipage/server-sent-events.html"}]
NOTE = ('이 터미널의 `http://localhost:8080` 서버는 주문 이벤트를 몇 초마다 만들고, `/events?after=N`(짧은 폴링), `/events/wait?after=N&timeout=초`(롱 폴링), '
        '`/stream`(SSE), `/ws`(WebSocket)로 내보냅니다. 요청 기록은 `/var/log/commlab/http.log`, 만든 이벤트는 `/var/log/commlab/events.log`.')

RESTART = r'''#!/bin/sh
# /srv/lab/haproxy.cfg 로 실습 프록시(127.0.0.1:9460)를 다시 띄운다
haproxy -c -q -f /srv/lab/haproxy.cfg || { haproxy -c -f /srv/lab/haproxy.cfg; exit 1; }
if [ -f /run/commlab/lab-haproxy.pid ]; then p=$(cat /run/commlab/lab-haproxy.pid); kill -0 "$p" 2>/dev/null && grep -q haproxy /proc/$p/cmdline 2>/dev/null && kill "$p"; sleep 0.3; fi
nohup sh -c 'exec haproxy -db -f /srv/lab/haproxy.cfg' >>/var/log/commlab/lab-haproxy.log 2>&1 &
echo $! > /run/commlab/lab-haproxy.pid
i=0; until nc -z 127.0.0.1 9460 2>/dev/null; do i=$((i+1)); [ $i -lt 25 ] || { echo "proxy did not start" >&2; exit 1; }; sleep 0.2; done
echo "proxy restarted"
'''
SHORT = haproxy_cfg('frontend web\n    bind 127.0.0.1:9460\n    default_backend app\n').replace('timeout client 60s', 'timeout client 4s').replace('timeout server 60s', 'timeout server 4s')


def conf(d):
    return put(f'{L}/http.json', json.dumps(d)) + '\n'


def proxied(body):
    return setup('http', body=body, files={f'{L}/haproxy.cfg': SHORT, f'{L}/restart-proxy.sh': RESTART},
                 after='chmod 755 /srv/lab/restart-proxy.sh\nsh /srv/lab/restart-proxy.sh >/dev/null\n')


b = SetBuilder(1658, '실시간 전달 2: 프록시 뒤 WebSocket, 스스로 이어 받는 SSE, 폴링 비용, 메시지 크기 한도',
               '실시간 연결을 운영할 때 부딪히는 문제를 다룹니다. 프록시 뒤에서 조용한 WebSocket 이 끊기는 것을 고치고, 자꾸 끊기는 SSE 를 빠짐없이 이어 받는 클라이언트를 짜고, '
               '짧은 폴링과 롱 폴링의 요청 수를 직접 세어 비교하고, 너무 큰 WebSocket 메시지가 어떤 코드로 끊기는지 한도를 찾아냅니다.',
               'linux-comm', '서비스 간 통신', 182, 32, '📡', DOCS, 1658)
b.use_case = '채팅·알림 연결이 프록시 뒤에서 몇 분마다 끊기거나 큰 메시지에서 닫힐 때, 원인을 설정·닫힘 코드로 찾아 고칠 수 있어요.'

b.choice('브라우저 탭마다 SSE 를 열면',
         'HTTP/1.1 로 서비스되는 사이트에서 사용자가 탭 7개를 열자, 7번째 탭부터 페이지가 멈춘 듯 로딩되지 않습니다. 탭마다 SSE 연결을 하나씩 엽니다. 이유로 맞는 것은?',
         '브라우저는 HTTP/1.1 에서 같은 호스트로 동시에 여는 연결 수에 한도를 둡니다.',
         ['호스트당 연결 6개 한도를 SSE 가 다 차지했다', 'SSE 는 탭 하나에서만 열 수 있게 정해져 있다', '서버가 7번째 연결부터 SSE 를 거절한다', 'SSE 연결은 다른 탭의 쿠키를 지운다'], 0,
         '브라우저는 HTTP/1.1 에서 같은 호스트에 연결을 6개 정도까지만 동시에 엽니다. 끝나지 않는 SSE 응답이 그 자리를 차지하면 다른 요청이 기다립니다. '
         'HTTP/2 로 서비스하면 연결 하나에 스트림을 여럿 열 수 있어 이 문제가 사라집니다. 탭끼리 연결 하나를 나눠 쓰게(BroadcastChannel·SharedWorker) 하기도 합니다.')
b.choice('WebSocket 이 업그레이드되면',
         'HAProxy 뒤의 WebSocket 이 메시지가 없을 때 1분쯤 지나면 끊깁니다. 프록시가 업그레이드된 연결을 어떻게 다루기에 생기는 일인가?',
         '업그레이드가 끝나면 프록시 입장에서 그 연결은 더 이상 HTTP 요청·응답이 아닙니다.',
         ['터널로 보고 터널 유휴 제한을 적용한다', '메시지마다 새 HTTP 요청으로 바꿔 보낸다', '업그레이드된 연결은 시간 제한 없이 둔다', '서버 대신 프록시가 핑을 보내 연결을 지킨다'], 0,
         '업그레이드 뒤 HAProxy 는 연결을 터널로 보고 `timeout tunnel`(없으면 client/server 제한)로 유휴 시간을 잽니다. 그래서 길게 잡은 `timeout tunnel` 이나 '
         '앱 수준 핑(예: 30초마다)으로 연결을 깨워 둡니다. 서버의 WebSocket 핑 프레임도 같은 효과를 냅니다.')
b.choice('닫힘 코드 읽기',
         'WebSocket 클라이언트 기록에 "closed with code 1009" 가 남았습니다. 뜻으로 맞는 것은?',
         '1000 번대 코드는 표준에 정해져 있습니다. 1000 은 정상 종료입니다.',
         ['받는 쪽이 처리할 수 없을 만큼 큰 메시지를 받았다', '서버가 재시작 중이라 잠시 뒤 다시 붙으라는 뜻이다', '인증이 만료되어 서버가 닫았다는 뜻이다', '클라이언트가 정상적으로 연결을 끝냈다는 뜻이다'], 0,
         '1009 는 Message Too Big 입니다. 1000 정상, 1001 떠남(서버 종료·페이지 이동), 1006 비정상 끊김(닫힘 프레임 없이), 1011 서버 내부 오류, 1012 재시작입니다. '
         '큰 데이터는 나눠 보내거나 HTTP 로 올리고 WebSocket 으로는 알림만 보냅니다.')
b.fill('SSE 재연결 정보',
       '서버가 클라이언트에게 "끊기면 5초 뒤에 다시 붙고, 이 이벤트까지 받았다고 알려 달라" 고 보내는 SSE 스트림입니다. 빈칸을 채우세요.',
       '재연결 대기 밀리초를 정하는 필드와, 이벤트 번호 필드입니다.',
       '{0}: 5000\n\n{1}: 107\nevent: order\ndata: {"order": "ord-107"}\n\n: ping\n\n',
       ['retry', 'id', 'timeout', 'seq', 'wait', 'last'], [0, 1],
       '`retry:` 는 끊긴 뒤 다시 붙기 전 기다릴 밀리초, `id:` 는 이벤트 번호로, 다시 붙을 때 `Last-Event-ID` 로 돌아옵니다. '
       '`:` 로 시작하는 줄은 주석이라 클라이언트가 무시합니다. 그래서 `: ping` 을 하트비트로 보내 프록시의 유휴 시간 제한을 넘깁니다.')

# ---- 실습 1: 프록시 뒤 WebSocket
WS_IDLE = r'''python3 -c "
from websockets.sync.client import connect
import json, time, sys
try:
    ws = connect('ws://localhost:9460/ws', open_timeout=3); ws.recv(); time.sleep(6)
    ws.send(json.dumps({'op': 'ping'}))
    m = json.loads(ws.recv(timeout=3)); ws.close(); sys.exit(0 if m.get('type') == 'pong' else 1)
except Exception:
    sys.exit(1)
"'''
b.nt('조용하면 끊기는 프록시 뒤 WebSocket 고치기',
     NOTE + '\n\nWebSocket 을 프록시(`ws://localhost:9460/ws`, 설정 `/srv/lab/haproxy.cfg`) 너머로 쓰는데, 몇 초 동안 메시지가 없으면 연결이 끊깁니다. '
     '프록시의 일반 HTTP 요청 시간 제한(client·server 4초)은 **그대로 두고**, 업그레이드된 WebSocket 연결만 오래(1시간) 유지되게 하세요. '
     '고친 뒤 `sh /srv/lab/restart-proxy.sh`.\n\n'
     '채점은 프록시로 붙어 6초 쉰 뒤 `{"op": "ping"}` 을 보내 `pong` 이 오는지 봅니다.',
     '업그레이드된 연결(터널)에만 적용되는 HAProxy 시간 제한이 따로 있습니다(객관식 참고). defaults 에 넣으면 됩니다.',
     "sed -i 's/^    timeout server 4s$/    timeout server 4s\\n    timeout tunnel 1h/' /srv/lab/haproxy.cfg\nsh /srv/lab/restart-proxy.sh\n"
     "python3 -c \"\nfrom websockets.sync.client import connect\nimport json, time\nws = connect('ws://localhost:9460/ws'); print(ws.recv()); time.sleep(6)\n"
     "ws.send(json.dumps({'op': 'ping'})); print(ws.recv())\n\"\n\n"
     '# timeout client/server 를 1시간으로 올리면 일반 요청이 매달려도 1시간을 기다리게 된다. 터널에만 길게 준다',
     proxied(conf({'event_ms': 60000})),
     [chk('일반 요청 시간 제한은 4초 그대로이고 터널 제한은 10초 이상이다', "grep -qE '^ *timeout client +4s' /srv/lab/haproxy.cfg && grep -qE '^ *timeout server +4s' /srv/lab/haproxy.cfg && "
          "grep -E '^ *timeout tunnel ' /srv/lab/haproxy.cfg | awk '{v=$3; n=v+0; u=v; sub(/^[0-9]+/, \"\", u); s=(u==\"m\")?n*60:(u==\"h\")?n*3600:(u==\"d\")?n*86400:(u==\"s\")?n:n/1000; if (s >= 10) ok=1} END {exit !ok}'"),
      chk('6초 쉰 WebSocket 이 살아 있다', WS_IDLE)])

# ---- 실습 2: 끊기는 SSE 를 스스로 이어 받기
S2 = setup('http', body=conf({'event_ms': 4000}), files={f'{L}/haproxy.cfg': SHORT.replace(' 4s', ' 3s'), f'{L}/restart-proxy.sh': RESTART},
           after=r'''chmod 755 /srv/lab/restart-proxy.sh
sh /srv/lab/restart-proxy.sh >/dev/null
i=0; until [ "$(cat /var/log/commlab/events.log 2>/dev/null | grep -c .)" -ge 2 ]; do i=$((i+1)); [ $i -lt 40 ] || exit 1; sleep 0.25; done
tail -1 /var/log/commlab/events.log | jq .id > /srv/lab/start.txt
cp /srv/lab/start.txt /var/tmp/.lab_start
rm -f /srv/lab/haproxy.cfg /srv/lab/restart-proxy.sh
''')
CHK2 = ('N=$(cat /var/tmp/.lab_start); [ "$(grep -c . /srv/lab/orders.txt)" = 5 ] && '
        '[ "$(jq -r --argjson n "$N" \'select(.id > $n and .id <= $n + 5) | .order\' /var/log/commlab/events.log)" = "$(cat /srv/lab/orders.txt)" ]')
CHK2B = 'N=$(cat /var/tmp/.lab_start); [ "$(grep " GET /stream" /var/log/commlab/http.log | grep -cv "lei=- ")" -ge 2 ] || [ "$(grep -cE " GET /stream\\?after=" /var/log/commlab/http.log)" -ge 3 ]'
b.nt('자꾸 끊기는 SSE 를 빠짐없이 이어 받는 클라이언트',
     NOTE + '\n\nSSE 를 `http://localhost:9460/stream` 프록시로만 받을 수 있는데, 이 프록시는 **고칠 수 없고** 3초 동안 오가는 데이터가 없으면 연결을 끊습니다(이벤트는 4초마다라 이벤트 하나쯤 받고 끊김).\n\n'
     '`/srv/lab/start.txt` 의 이벤트 id **다음부터** 이어지는 5개 이벤트의 `order` 를, 빠지거나 겹치지 않게 순서대로 `/srv/lab/orders.txt` 에 한 줄씩 적으세요. '
     '연결이 끊기면 마지막으로 받은 id 를 알려 주며 다시 붙어야 합니다(브라우저 EventSource 가 하는 일을 직접 합니다).',
     'curl 한 번은 끊기면 끝납니다. 반복문으로 다시 붙되, 받은 `id:` 의 마지막 값을 `Last-Event-ID` 머리글로 보내세요. 이미 받은 이벤트를 다시 받지 않는지 확인하세요.',
     "python3 - <<'PY'\nimport json, urllib.request\nlast = int(open('/srv/lab/start.txt').read()); got = []\n"
     "while len(got) < 5:\n    req = urllib.request.Request('http://localhost:9460/stream', headers={'Last-Event-ID': str(last)})\n"
     "    try:\n        with urllib.request.urlopen(req, timeout=10) as r:\n            for raw in r:\n                line = raw.decode().strip()\n"
     "                if line.startswith('id:'):\n                    last = int(line[3:])\n"
     "                elif line.startswith('data:'):\n                    got.append(json.loads(line[5:])['order'])\n                    if len(got) == 5:\n                        break\n"
     "    except Exception as e:\n        print('reconnect after', last, type(e).__name__)\n"
     "open('/srv/lab/orders.txt', 'w').write('\\n'.join(got[:5]) + '\\n')\nPY\ncat /srv/lab/orders.txt\n\n"
     '# id 를 data 보다 먼저 읽어 두고, 이벤트를 다 받은 뒤에만 last 를 믿는다. 서버는 Last-Event-ID 다음부터 보내 겹치지 않는다',
     S2,
     [chk('다시 붙으며 어디까지 받았는지 알렸다', CHK2B),
      chk('이어지는 5개 이벤트를 빠짐없이 순서대로 받았다', CHK2)])

# ---- 실습 3: 짧은 폴링과 롱 폴링 요청 수
CHK3 = ('S=$(grep -cE " GET /events(\\?| )" /var/log/commlab/http.log); W=$(grep -c " GET /events/wait" /var/log/commlab/http.log); '
        'set -- $(cat /srv/lab/count.txt); [ "$1" = "$S" ] && [ "$2" = "$W" ] && [ "$S" -ge 15 ] && [ "$W" -ge 2 ] && [ "$W" -le 8 ] && [ "$S" -gt $((W * 3)) ]')
b.nt('짧은 폴링과 롱 폴링의 요청 수 세기',
     NOTE + '\n\n이벤트는 3초마다 생깁니다. 같은 일을 두 방식으로 해 보고 요청 수를 비교하세요.\n'
     '1. **짧은 폴링**: 10초 동안 0.5초마다 `GET /events?after=마지막id` 로 새 이벤트를 묻는다.\n'
     '2. **롱 폴링**: 이어서 10초 동안 `GET /events/wait?after=마지막id&timeout=20` 으로 새 이벤트를 기다려 받는다.\n\n'
     '그다음 서버 기록 `http.log` 에서 짧은 폴링 요청 수와 롱 폴링 요청 수를 세어 `/srv/lab/count.txt` 에 `짧은폴링수 롱폴링수` 한 줄로 적으세요. '
     '(처음부터 다시 하려면 `comm-lab-start http`)',
     '`/events?`·`/events ` 와 `/events/wait` 를 grep 으로 구분해 세세요(`/events/wait` 도 `/events` 로 시작합니다). 10초 반복은 `end=$(( $(date +%s) + 10 ))` 처럼 시각으로 끊으면 편합니다.',
     'last=$(curl -s localhost:8080/events | jq ".[-1].id // 0")\n'
     'end=$(( $(date +%s) + 10 )); while [ $(date +%s) -lt $end ]; do r=$(curl -s "localhost:8080/events?after=$last"); l=$(echo "$r" | jq ".[-1].id // empty"); [ -n "$l" ] && last=$l; sleep 0.5; done\n'
     'end=$(( $(date +%s) + 10 )); while [ $(date +%s) -lt $end ]; do r=$(curl -s "localhost:8080/events/wait?after=$last&timeout=20"); l=$(echo "$r" | jq ".[-1].id // empty" 2>/dev/null); [ -n "$l" ] && last=$l; done\n'
     'S=$(grep -cE " GET /events(\\?| )" /var/log/commlab/http.log); W=$(grep -c " GET /events/wait" /var/log/commlab/http.log)\necho "$S $W" > /srv/lab/count.txt; cat /srv/lab/count.txt\n\n'
     '# 같은 이벤트 서너 개를 받는 데 짧은 폴링은 스무 번 가까이, 롱 폴링은 이벤트 수만큼만 요청한다. 대신 롱 폴링은 기다리는 동안 연결을 붙잡아 둔다',
     setup('http', body=conf({'event_ms': 3000})),
     [chk('기록과 같은 수를 적었고 짧은 폴링이 훨씬 많다', CHK3)])

# ---- 실습 4: WebSocket 메시지 크기 한도
b.nt('너무 큰 WebSocket 메시지가 끊기는 한도 찾기',
     NOTE + '\n\n어떤 클라이언트가 `ws://localhost:8080/ws` 로 큰 데이터를 보내면 연결이 끊깁니다. 이 서버는 JSON 이 아닌 글을 받으면 `{"type": "echo", ...}` 로 돌려줍니다.\n\n'
     '1. 큰 글(예: 5MB)을 보내 연결이 끊길 때의 **닫힘 코드**를 확인하세요.\n'
     '2. 끊기지 않고 echo 를 받는 **가장 큰 메시지 크기(바이트)** 를 찾으세요.\n\n'
     '`/srv/lab/ws_limit.txt` 에 `닫힘코드 최대바이트` 한 줄로 적으세요.',
     '`websockets.sync.client.connect(주소, max_size=None)` 로 붙으면 클라이언트 쪽 한도는 없어집니다. 끊기면 `ConnectionClosedError` 에 받은 코드가 있습니다(`e.rcvd.code`). 한도는 대개 1 MiB(1048576바이트)의 배수이니, 배수마다 그 크기와 1바이트 더 큰 크기를 보내 보세요.',
     "python3 - <<'PY'\nfrom websockets.sync.client import connect\n"
     "def ok(n):\n    ws = connect('ws://localhost:8080/ws', max_size=None); ws.recv()\n"
     "    try:\n        ws.send('x' * n); ws.recv(timeout=10); ws.close(); return True, None\n    except Exception as e:\n        return False, getattr(getattr(e, 'rcvd', None), 'code', None)\n"
     "_, code = ok(5 * 1024 * 1024)\nlo, hi = 1, 5 * 1024 * 1024\nwhile lo < hi:\n    mid = (lo + hi + 1) // 2\n    if ok(mid)[0]: lo = mid\n    else: hi = mid - 1\n"
     "open('/srv/lab/ws_limit.txt', 'w').write('%s %d\\n' % (code, lo))\nPY\ncat /srv/lab/ws_limit.txt\n\n"
     '# 1009 Message Too Big. 이 서버(aiohttp)의 기본 한도는 4MiB 다. 큰 파일은 HTTP 로 올리고 WebSocket 으로는 "올라갔다" 알림만 보낸다',
     setup('http', body=conf({'event_ms': 60000})),
     [chk('닫힘 코드와 최대 크기가 맞다', '[ "$(awk \'NF{print $1, $2}\' /srv/lab/ws_limit.txt 2>/dev/null)" = "1009 4194304" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: '''# timeout tunnel 은 WebSocket 처럼 업그레이드된 연결에만 쓰인다
```edit /srv/lab/haproxy.cfg
     timeout server 4s
+    timeout tunnel 1h
 frontend web
```

sh /srv/lab/restart-proxy.sh
(sleep 6; echo '{"op": "ping"}'; sleep 1) | python3 -m websockets ws://localhost:9460/ws   # 6초 쉬어도 pong 이 온다

# timeout client/server 를 1시간으로 올리면 일반 요청이 매달려도 1시간을 기다리게 된다. 터널에만 길게 준다''',
    7: EX + '''# 짧은 폴링: 0.5초마다 스무 번 묻는다. 새 이벤트가 없으면 [] 가 온다
last=0
for i in $(seq 20); do
  curl -s "localhost:8080/events?after=$last" > /tmp/e.json
  last=$(jq ".[-1].id // $last" /tmp/e.json)
  sleep 0.5
done

# 롱 폴링: 새 이벤트가 생길 때마다 답이 온다. 3초마다 하나이니 10초면 세 번쯤이다
for i in 1 2 3; do
  curl -s "localhost:8080/events/wait?after=$last&timeout=20" > /tmp/e.json
  last=$(jq '.[-1].id' /tmp/e.json)
done

grep -c "GET /events?" /var/log/commlab/http.log
grep -c "GET /events/wait" /var/log/commlab/http.log
# 화면에 나온 두 수를 적는다
echo "20 3" > /srv/lab/count.txt

# 같은 이벤트 서너 개를 받는 데 짧은 폴링은 스무 번 가까이, 롱 폴링은 이벤트 수만큼만 요청한다. 대신 롱 폴링은 기다리는 동안 연결을 붙잡아 둔다''',
    8: '''# 5MB 를 보내면 연결이 끊기고 마지막 줄에 닫힘 코드 1009 (message too big) 가 나온다
cat > /tmp/big.py <<'EOF'
import sys
from websockets.sync.client import connect
ws = connect('ws://localhost:8080/ws', max_size=None)
ws.recv()
ws.send('x' * int(sys.argv[1]))
print(ws.recv()[:40])
EOF
python3 /tmp/big.py 5000000

# 한도는 대개 1 MiB(1048576) 의 배수다. 4 MiB 는 되고 1바이트만 더 보내면 끊긴다
python3 /tmp/big.py 4194304
python3 /tmp/big.py 4194305
echo "1009 4194304" > /srv/lab/ws_limit.txt

# 1009 Message Too Big. 이 서버(aiohttp)의 기본 한도는 4MiB 다. 큰 파일은 HTTP 로 올리고 WebSocket 으로는 "올라갔다" 알림만 보낸다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    6: dict(file='/srv/lab/follow.py', runs=['python3 /srv/lab/follow.py', 'cat /srv/lab/orders.txt'], run=True, end='브라우저의 EventSource 는 이 일(id 를 기억하고 다시 붙을 때 Last-Event-ID 를 보내기)을 알아서 한다. 다른 클라이언트에서는 직접 해야 한다', code=r'''
# SSE 로 이벤트 5개를 이어 받아 order 를 /srv/lab/orders.txt 에 적는다
import json, urllib.request

last = int(open('/srv/lab/start.txt').read())   # 마지막으로 받은 이벤트 id
got = []
while len(got) < 5:
    #[ 어디까지 받았는지 Last-Event-ID 머리글로 알린다 (머리글 값은 숫자가 아니라 글자여야 한다)
    #> 서버는 이 머리글을 보고 그 id 다음부터 보낸다
    #| headers = {}
    headers = {'Last-Event-ID': str(last)}
    #]
    req = urllib.request.Request('http://localhost:9460/stream', headers=headers)
    try:
        for raw in urllib.request.urlopen(req, timeout=10):
            line = raw.decode().strip()       # "id: 7" 이나 "data: {...}" 꼴
            if line.startswith('id:') and len(got) < 5:
                #[ 받은 id 를 숫자로 바꿔 last 에 기억해 둔다 (줄 앞의 'id:' 세 글자는 뺀다)
                #> 기억해 두지 않으면 끊길 때마다 같은 이벤트부터 다시 받는다
                #| pass
                last = int(line[3:])
                #]
            if line.startswith('data:') and len(got) < 5:
                got.append(json.loads(line[5:])['order'])
                print(last, got[-1])
            if len(got) == 5:
                break
    except Exception as e:
        print('끊김:', e)

open('/srv/lab/orders.txt', 'w').write('\n'.join(got) + '\n')
'''),
})

if __name__ == '__main__':
    preview(b)
