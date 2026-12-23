import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from comm_lab import L, LOGD, put, setup, haproxy_cfg, wait_ports
import json
# 세트 1652: 서비스 간 통신 단원 182(실시간 전달: 폴링·롱 폴링·SSE·WebSocket) 첫 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md (2026-12-17 Jiho "진행").
# 샌드박스 linux-comm: comm-lab-start http 의 aiohttp 서버(127.0.0.1:8080)가 event_ms 마다 주문 이벤트를 만든다(/srv/lab/http.json 으로 간격을 정한다).
#   같은 이벤트를 /events?after=N(짧은 폴링), /events/wait?after=N&timeout=초(롱 폴링, 없으면 204), /stream(SSE, Last-Event-ID 로 이어 받기), /ws(WebSocket) 로 받는다.
#   /var/log/commlab/http.log 에 요청마다 "시각 메서드 경로 rid= lei=Last-Event-ID idem=", events.log 에 만든 이벤트(JSON 한 줄씩), ws.log 에 WebSocket 메시지 op.
# 실제로 확인한 것: /stream 은 retry: 3000 을 먼저 보내고 Last-Event-ID(없으면 ?after=) 다음 이벤트부터 보낸다. 없으면 0 부터 쌓인 것을 모두 보낸다.
#   websockets 13 의 sync 클라이언트(websockets.sync.client.connect)와 python3 -m websockets 대화형 클라이언트가 둘 다 된다.
#   HAProxy 를 거친 SSE 는 이벤트 사이가 timeout server 보다 길면 끊긴다(실습 4).
# 겹침: 시스템 설계 분야의 실시간 알림 세트는 설계 비교 퀴즈다. 여기서는 같은 이벤트를 네 방식으로 직접 받는다.

DOCS = [{"title": "MDN: Server-sent events 사용하기", "url": "https://developer.mozilla.org/ko/docs/Web/API/Server-sent_events/Using_server-sent_events"},
        {"title": "MDN: WebSocket API", "url": "https://developer.mozilla.org/ko/docs/Web/API/WebSockets_API"},
        {"title": "websockets 문서: 명령줄 클라이언트", "url": "https://websockets.readthedocs.io/en/stable/reference/cli.html"}]
NOTE = ('이 터미널의 `http://localhost:8080` 서버는 주문 이벤트를 몇 초마다 하나씩 만듭니다(이벤트는 `{"id": 번호, "order": "ord-...", ...}`). '
        '같은 이벤트를 `/events?after=N`(지금까지 쌓인 것 중 N 다음부터 바로 답), `/events/wait?after=N&timeout=초`(새 이벤트가 생길 때까지 붙잡았다가 답, 시간이 지나면 204), '
        '`/stream`(SSE), `/ws`(WebSocket) 로 받을 수 있습니다.')


def conf(ms):
    return put(f'{L}/http.json', json.dumps({'event_ms': ms})) + '\n'


EVORDERS = f"jq -r .order {LOGD}/events.log"


def consecutive(f, n):
    """f 의 n 줄이 이벤트 기록에서 이어진 n 개의 order 다"""
    return (f'[ "$(grep -c . {f})" = {n} ] && {EVORDERS} > /tmp/.ev && '
            f'[ "$(grep -x -A{n - 1} -F "$(head -1 {f})" /tmp/.ev | head -{n})" = "$(cat {f})" ]')


def after_n(f, nfile, k):
    """f 의 k 줄이 id (nfile 값)+1 부터 k 개 이벤트의 order 다"""
    return (f'N=$(tr -d "[:space:]" < {nfile}); [ -n "$N" ] && '
            f'[ "$(jq -r --argjson n "$N" \'select(.id > $n and .id <= $n + {k}) | .order\' {LOGD}/events.log)" = "$(cat {f})" ] && [ "$(grep -c . {f})" = {k} ]')


b = SetBuilder(1652, '실시간 전달 1: 롱 폴링, SSE 이어 받기, WebSocket, 프록시 시간 제한',
               '서버에서 생기는 일을 클라이언트가 바로 알아야 할 때 쓰는 방식들을 같은 이벤트로 비교합니다. '
               '롱 폴링으로 새 이벤트만 받고, 끊긴 SSE 를 Last-Event-ID 로 빠짐없이 이어 받고, WebSocket 으로 구독하고, 프록시의 시간 제한 때문에 끊기는 스트림을 고칩니다.',
               'linux-comm', '서비스 간 통신', 182, 30, '📨', DOCS, 1652)
b.use_case = '알림·대시보드처럼 서버가 먼저 알려야 하는 기능에서 폴링·SSE·WebSocket 중 무엇을 쓸지 고르고, 프록시 뒤에서 끊기는 스트림을 고칠 수 있어요.'

b.choice('1초 폴링의 비용',
         '사용자 1만 명의 화면이 1초마다 `GET /notifications` 로 새 알림을 묻습니다(짧은 폴링). 새 알림은 한 사람에게 하루 몇 번뿐입니다. 이 방식의 가장 큰 문제는?',
         '하루에 오가는 요청 수와 그중 쓸모 있는 응답의 비율을 어림해 보세요.',
         ['대부분 빈 응답인 요청을 초당 1만 건 처리한다', '알림이 생겨도 최대 10초 뒤에야 보인다', '브라우저가 같은 주소를 1초마다 부르지 못한다', '응답이 쌓이면 알림 순서가 반드시 뒤바뀐다'], 0,
         '짧은 폴링은 새 소식이 없어도 매번 요청·응답·인증·DB 조회를 합니다. 1만 명 × 초당 1회 = 초당 1만 건이 거의 다 빈 응답입니다. 지연은 폴링 간격(1초) 이하로 작습니다. '
         '롱 폴링·SSE·WebSocket 은 새 소식이 있을 때만 데이터를 보내 이 낭비를 줄입니다.')
b.choice('SSE 와 WebSocket 을 가르는 기준',
         '주식 시세를 화면에 밀어 주기만 하면 되는 기능(클라이언트는 받기만 함)과, 채팅처럼 양쪽이 수시로 주고받는 기능이 있습니다. 보통의 선택으로 맞는 것은?',
         '데이터가 어느 방향으로 흐르는지, 그리고 평범한 HTTP 응답으로 보낼 수 있는지 보세요.',
         ['시세는 SSE, 채팅은 WebSocket', '시세는 WebSocket, 채팅은 SSE', '둘 다 SSE 만으로 양방향이 된다', '둘 다 짧은 폴링이 가장 단순하고 빠르다'], 0,
         'SSE 는 HTTP 응답 하나를 열어 두고 서버가 `text/event-stream` 으로 계속 보내는 **한 방향** 방식입니다. 자동 재연결·Last-Event-ID 가 표준에 있고 HTTP 그대로라 프록시를 잘 지납니다. '
         'WebSocket 은 연결을 업그레이드해 **양방향** 메시지를 주고받아 채팅·협업 편집에 맞습니다. SSE 로 받는 쪽이 서버에 보내려면 따로 HTTP 요청을 해야 합니다.')
b.choice('롱 폴링이 빈손으로 끝났을 때',
         '롱 폴링 `GET /events/wait?after=41&timeout=25` 가 25초 동안 새 이벤트가 없어 204(본문 없음)로 끝났습니다. 클라이언트가 할 일로 맞는 것은?',
         '롱 폴링은 "기다렸다가 없으면 일단 끊는" 방식입니다.',
         ['after=41 그대로 곧바로 다시 요청한다', 'after 를 42 로 올려 다시 요청한다', '서버 장애로 보고 몇 분 쉬었다가 다시 붙는다', 'timeout 을 매번 두 배로 늘려 다시 요청한다'], 0,
         '204 는 "기다린 동안 새 것이 없었다" 는 정상 응답입니다. 받은 것이 없으니 마지막 id(41)는 그대로 두고 바로 다시 기다립니다. after 를 올리면 그사이 생긴 42 를 놓칩니다. '
         '프록시·로드밸런서의 유휴 시간 제한보다 timeout 을 짧게 잡아야 중간에서 끊기지 않습니다(실습 4 와 같은 문제).')
b.fill('SSE 응답의 모양',
       '서버가 SSE 로 이벤트 두 개를 보내는 HTTP 응답입니다. 빈칸을 채우세요.',
       '응답 형식(MIME) 이름과, 끊겼다 다시 붙을 때 "어디까지 받았나" 로 쓰이는 필드 이름입니다.',
       'HTTP/1.1 200 OK\nContent-Type: {0}\nCache-Control: no-cache\n\n{1}: 41\nevent: order\ndata: {"order": "ord-41"}\n\n{1}: 42\nevent: order\ndata: {"order": "ord-42"}\n',
       ['text/event-stream', 'id', 'application/json', 'retry', 'text/plain', 'seq'], [0, 1],
       'SSE 응답은 `Content-Type: text/event-stream` 이고, 이벤트마다 `id:`·`event:`·`data:` 줄을 쓰고 빈 줄로 끝냅니다. '
       '연결이 끊기면 브라우저(EventSource)는 마지막으로 받은 id 를 `Last-Event-ID` 요청 머리글에 실어 다시 붙고, 서버는 그 다음부터 보냅니다. `retry:` 는 다시 붙기 전 기다릴 밀리초입니다.')

# ---- 실습 1: 롱 폴링으로 새 이벤트 4개
S1 = setup('http', body=conf(2000), after=r'''i=0; until [ "$(grep -c . /var/log/commlab/events.log 2>/dev/null)" -ge 1 ]; do i=$((i+1)); [ $i -lt 40 ] || exit 1; sleep 0.25; done
tail -1 /var/log/commlab/events.log | jq .id > /var/tmp/.lab_start
''')
b.nt('롱 폴링으로 새 이벤트 4개 받기',
     NOTE + '\n\n**지금 이후에 새로 생기는** 이벤트 4개의 `order` 값을 받은 순서대로 `/srv/lab/orders.txt` 에 한 줄에 하나씩 적으세요. '
     '조건: 새 이벤트는 **롱 폴링(`/events/wait`)** 으로 기다려 받습니다. 짧은 폴링(`/events`)은 처음 마지막 id 를 알아낼 때만 쓰세요.',
     '처음에 `/events` 로 지금까지의 마지막 id 를 알아 두고, `/events/wait?after=그 id` 가 돌려준 이벤트들의 마지막 id 로 다음 요청을 이어 가세요.',
     'last=$(curl -s localhost:8080/events | jq \'.[-1].id // 0\')\n: > /srv/lab/orders.txt\n'
     'while [ $(wc -l < /srv/lab/orders.txt) -lt 4 ]; do\n'
     '  r=$(curl -s "localhost:8080/events/wait?after=$last&timeout=20")\n'
     '  [ -z "$r" ] && continue                      # 204: 새 것 없음, 같은 after 로 다시\n'
     '  echo "$r" | jq -r \'.[].order\' >> /srv/lab/orders.txt\n'
     '  last=$(echo "$r" | jq \'.[-1].id\')\ndone\n'
     'head -4 /srv/lab/orders.txt > /tmp/o && mv /tmp/o /srv/lab/orders.txt\ncat /srv/lab/orders.txt\n'
     'grep -c "/events/wait" /var/log/commlab/http.log   # 이벤트 수만큼의 요청이면 된다\n\n'
     '# 롱 폴링은 새 것이 생길 때까지 응답을 붙잡아 두어, 짧은 폴링처럼 빈 응답을 계속 받지 않는다',
     S1,
     [chk('이어진 새 이벤트 4개의 order 다', consecutive(f'{L}/orders.txt', 4) + f' && I=$(jq -r --arg o "$(head -1 {L}/orders.txt)" \'select(.order == $o) | .id\' {LOGD}/events.log) && [ "$I" -gt "$(cat /var/tmp/.lab_start)" ]'),
      chk('롱 폴링으로 받았다(요청 4개 이상)', f'[ "$(grep -c " GET /events/wait" {LOGD}/http.log)" -ge 4 ]'),
      chk('짧은 폴링은 세 번 이하다', f'[ "$(grep -cE " GET /events(\\?| )" {LOGD}/http.log)" -le 3 ]')])

# ---- 실습 2: SSE 를 Last-Event-ID 로 이어 받기
S2 = setup('http', body=conf(500), after=r'''N=$(( 2 + RANDOM % 5 ))
i=0; until [ "$(grep -c . /var/log/commlab/events.log 2>/dev/null)" -ge $N ]; do i=$((i+1)); [ $i -lt 40 ] || exit 1; sleep 0.25; done
echo $N > /srv/lab/last_id.txt
''')
b.nt('끊긴 SSE 를 빠짐없이 이어 받기',
     NOTE + '\n\n어떤 화면이 `/stream`(SSE)으로 이벤트를 받다가 연결이 끊겼습니다. 마지막으로 받은 이벤트 id 는 `/srv/lab/last_id.txt` 에 있습니다. '
     '**다시 연결해서** 그 다음 이벤트 3개(id 가 하나씩 큰 것)의 `order` 값을 순서대로 `/srv/lab/resumed.txt` 에 한 줄에 하나씩 적으세요.\n\n'
     '조건: 브라우저가 다시 붙을 때와 같은 방법으로, SSE 표준의 **요청 머리글**로 어디까지 받았는지 알려 주세요.',
     'curl 은 `-N`(받는 즉시 출력), `-H \'이름: 값\'`(머리글), `-m 초`(최대 시간)를 씁니다. SSE 의 `data:` 줄에 JSON 이 있습니다.',
     'N=$(cat /srv/lab/last_id.txt)\n'
     'curl -sN -m 5 -H "Last-Event-ID: $N" localhost:8080/stream | grep "^data:" | head -3 | sed "s/^data: //" | jq -r .order > /srv/lab/resumed.txt\n'
     'cat /srv/lab/resumed.txt\n\n'
     '# 서버는 Last-Event-ID 다음 이벤트부터 보낸다. 머리글이 없으면 처음(0)부터 모두 다시 보내 중복이 생긴다',
     S2,
     [chk('Last-Event-ID 머리글을 붙여 /stream 에 다시 붙었다', f'N=$(tr -d "[:space:]" < {L}/last_id.txt); grep -qE " GET /stream.* lei=$N " {LOGD}/http.log'),
      chk('그 다음 이벤트 3개의 order 다', after_n(f'{L}/resumed.txt', f'{L}/last_id.txt', 3))])

# ---- 실습 3: WebSocket 으로 구독
S3 = setup('http', body=conf(700), after=r'''N=$(( 1 + RANDOM % 4 ))
i=0; until [ "$(grep -c . /var/log/commlab/events.log 2>/dev/null)" -ge $N ]; do i=$((i+1)); [ $i -lt 40 ] || exit 1; sleep 0.25; done
echo $N > /srv/lab/after.txt
''')
b.nt('WebSocket 으로 구독하고 핑 보내기',
     NOTE + '\n\n`ws://localhost:8080/ws` 에 붙으면 서버가 `{"type": "hello", ...}` 를 보냅니다. 이 서버의 WebSocket 은 JSON 메시지로 대화합니다:\n'
     '- `{"op": "subscribe", "after": N}` → id N 다음 이벤트부터 하나씩 보내 줍니다.\n'
     '- `{"op": "ping"}` → `{"type": "pong", ...}` 으로 답합니다.\n\n'
     '`/srv/lab/after.txt` 의 값을 N 으로 구독해 **처음 받은 이벤트 2개**의 `order` 를 순서대로 `/srv/lab/ws.txt` 에 적고, 같은 연결에서 `ping` 도 한 번 보내 답을 확인하세요.\n\n'
     '대화형 클라이언트: `python3 -m websockets ws://localhost:8080/ws` (줄을 치면 보내고, `<` 로 시작하는 줄이 받은 메시지, 끝낼 때 Ctrl-D). '
     '파이썬으로 짜도 됩니다(`from websockets.sync.client import connect`).',
     '구독을 보낸 뒤 오는 메시지 가운데 `"type": "order"` 인 것이 이벤트입니다.',
     'N=$(cat /srv/lab/after.txt)\n'
     'python3 - "$N" <<\'PY\'\nimport json, sys\nfrom websockets.sync.client import connect\nn = int(sys.argv[1]); got = []\n'
     'with connect("ws://localhost:8080/ws") as ws:\n    ws.recv()                                   # hello\n'
     '    ws.send(json.dumps({"op": "subscribe", "after": n}))\n    while len(got) < 2:\n        m = json.loads(ws.recv())\n        if m.get("type") == "order":\n            got.append(m["order"])\n'
     '    ws.send(json.dumps({"op": "ping"}))\n    while json.loads(ws.recv()).get("type") != "pong":\n        pass\n'
     'open("/srv/lab/ws.txt", "w").write("\\n".join(got) + "\\n")\nPY\ncat /srv/lab/ws.txt\n\n'
     '# WebSocket 은 연결 하나로 양쪽이 아무 때나 메시지를 보낸다. 구독·핑처럼 클라이언트가 보내는 명령도 같은 연결로 간다',
     S3,
     [chk('WebSocket 으로 구독했다', f'grep -q " op=subscribe" {LOGD}/ws.log'),
      chk('같은 서버에 ping 을 보냈다', f'grep -q " op=ping" {LOGD}/ws.log'),
      chk('구독한 다음 이벤트 2개의 order 다', after_n(f'{L}/ws.txt', f'{L}/after.txt', 2))])

# ---- 실습 4: 프록시 시간 제한 때문에 끊기는 SSE
CFG4 = haproxy_cfg('frontend web\n    bind 127.0.0.1:9460\n    default_backend app\n').replace('timeout client 60s', 'timeout client 3s').replace('timeout server 60s', 'timeout server 3s')
RESTART = r'''#!/bin/sh
# /srv/lab/haproxy.cfg 로 실습 프록시(127.0.0.1:9460)를 다시 띄운다. 설정이 틀리면 haproxy -c 결과를 찍고 멈춘다.
haproxy -c -q -f /srv/lab/haproxy.cfg || { haproxy -c -f /srv/lab/haproxy.cfg; exit 1; }
if [ -f /run/commlab/lab-haproxy.pid ]; then p=$(cat /run/commlab/lab-haproxy.pid); kill -0 "$p" 2>/dev/null && grep -q haproxy /proc/$p/cmdline 2>/dev/null && kill "$p"; sleep 0.3; fi
nohup sh -c 'exec haproxy -db -f /srv/lab/haproxy.cfg' >>/var/log/commlab/lab-haproxy.log 2>&1 &
echo $! > /run/commlab/lab-haproxy.pid
i=0; until nc -z 127.0.0.1 9460 2>/dev/null; do i=$((i+1)); [ $i -lt 25 ] || { echo "proxy did not start" >&2; exit 1; }; sleep 0.2; done
echo "proxy restarted"
'''
S4 = setup('http', body=conf(5000), files={f'{L}/haproxy.cfg': CFG4, f'{L}/restart-proxy.sh': RESTART},
           after='chmod 755 /srv/lab/restart-proxy.sh\nsh /srv/lab/restart-proxy.sh >/dev/null\n')
LIVE = ('L=$(curl -s localhost:8080/events | jq ".[-1].id // 0"); '
        '[ "$(curl -sN -m 12 "http://localhost:9460/stream?after=$L" 2>/dev/null | grep -c "^id:")" -ge 2 ]')
b.nt('프록시 뒤에서 끊기는 SSE 고치기',
     NOTE + '\n\n이 서버 앞에 HAProxy(`http://localhost:9460`, 설정 `/srv/lab/haproxy.cfg`)가 있습니다. 이벤트는 5초마다 생기는데, '
     '프록시를 거쳐 `/stream` 을 받으면 새 이벤트가 오기 전에 연결이 끊깁니다(직접 `8080` 에 붙으면 괜찮음).\n\n'
     '프록시 설정을 고쳐 **프록시를 거친 SSE 가 새 이벤트를 받을 때까지 끊기지 않게** 하세요. 고친 뒤 `sh /srv/lab/restart-proxy.sh` 로 프록시를 다시 띄웁니다.\n\n'
     '확인: `curl -sN "http://localhost:9460/stream?after=$(curl -s localhost:8080/events | jq \'.[-1].id\')"` 가 끊기지 않고 새 이벤트를 계속 찍어야 합니다(10초 넘게 두 개 이상).',
     '`curl -v` 로 몇 초 만에 끊기는지 재 보고, 설정의 `timeout` 줄들을 보세요. 이벤트 간격(5초)보다 짧은 유휴 시간 제한이 있습니다.',
     'curl -sN -m 10 -w "\\n%{time_total}s\\n" "http://localhost:9460/stream?after=999999"   # 약 3초에 끊긴다\n'
     'sed -i "s/timeout client 3s/timeout client 60s/; s/timeout server 3s/timeout server 60s/" /srv/lab/haproxy.cfg\n'
     'sh /srv/lab/restart-proxy.sh\n\n'
     '# 스트림은 이벤트 사이에 아무 데이터도 안 흐르는 시간이 있다. 프록시의 유휴 시간 제한이 그보다 짧으면 끊긴다.\n'
     '# 서버가 주기적으로 주석 줄(: ping)을 보내는 하트비트로 막기도 한다. WebSocket 이면 HAProxy 는 timeout tunnel 을 본다',
     S4,
     [chk('프록시 설정이 올바르다', 'haproxy -c -q -f /srv/lab/haproxy.cfg'),
      chk('프록시를 거친 SSE 가 끊기지 않고 새 이벤트를 두 번 받는다', LIVE)])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: '''# 지금까지의 마지막 id 를 알아낸다
last=$(curl -s "localhost:8080/events" | jq '.[-1].id // 0')
echo $last

# 새 이벤트를 하나 받을 때마다 last 를 그 id 로 바꾸고 다시 기다린다. 이것을 네 번 한다
for i in 1 2 3 4; do
  curl -s "localhost:8080/events/wait?after=$last&timeout=30" > /tmp/e.json
  jq -r '.[].order' /tmp/e.json >> /tmp/orders.txt
  last=$(jq '.[-1].id' /tmp/e.json)
done
head -n 4 /tmp/orders.txt > /srv/lab/orders.txt
cat /srv/lab/orders.txt

# 롱 폴링은 새 것이 생길 때까지 응답을 붙잡아 두어, 짧은 폴링처럼 빈 응답을 계속 받지 않는다''',
    7: EX + '''cat /srv/lab/after.txt

# 메시지를 한 줄씩 보내고 잠깐씩 기다린다. 대화형으로 띄워 놓고 두 줄을 직접 쳐도 된다
(echo '{"op": "subscribe", "after": 2}'; sleep 5; echo '{"op": "ping"}'; sleep 1) | python3 -m websockets ws://localhost:8080/ws

# "type": "order" 인 줄 가운데 처음 두 개의 order 를 적는다. ping 에는 "type": "pong" 이 왔다
echo ord-3199-3 > /srv/lab/ws.txt
echo ord-3199-4 >> /srv/lab/ws.txt

# WebSocket 은 연결 하나로 양쪽이 아무 때나 메시지를 보낸다. 구독·핑처럼 클라이언트가 보내는 명령도 같은 연결로 간다''',
    8: '''curl -sN -m 10 -w "\\n%{time_total}s\\n" "http://localhost:9460/stream?after=999999"   # 약 3초에 끊긴다

# 이벤트가 5초마다 오니 그보다 넉넉히 길게 둔다
```edit /srv/lab/haproxy.cfg
     timeout connect 5s
-    timeout client 3s
-    timeout server 3s
+    timeout client 60s
+    timeout server 60s
 frontend web
```

sh /srv/lab/restart-proxy.sh
curl -sN -m 12 "http://localhost:9460/stream"

# 스트림은 이벤트 사이에 아무 데이터도 안 흐르는 시간이 있다. 프록시의 유휴 시간 제한이 그보다 짧으면 끊긴다.
# 서버가 주기적으로 주석 줄(: ping)을 보내는 하트비트로 막기도 한다. WebSocket 이면 HAProxy 는 timeout tunnel 을 본다''',
})

if __name__ == '__main__':
    preview(b)
