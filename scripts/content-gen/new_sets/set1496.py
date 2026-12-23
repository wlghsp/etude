import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1496: 로드밸런서 단원 140(HAProxy 기초) 실습 — 단원 140, 세트 1484(HAProxy 기초 손연습 2) 뒤, 63(퀴즈) 앞에 둔다. 실습 6개 + 객관식 1 + 빈칸 1(실습 75%).
# 근거: 단원 140 은 51·1450·1484(실습)와 63(퀴즈) 네 세트다(2026-12-18 조정자 배정: 51·1450·1484·63 과 겹치지 않는 기초 손연습 하나 더).
#   기초 단원인데 "규칙을 메서드·호스트로 나누기, 돌려보내기·막기, 시간 제한 세 가지가 어디에 걸리는지, maxconn 을 어디에 두는지,
#   다시 읽기를 안전하게 하는 법, defaults 가 어디까지 물려지는지"를 진짜 HAProxy 로 겪어 보는 문제가 없다.
# 샌드박스 linux(etude-linux): 진짜 haproxy 2.4. 뒤 서버는 python3 작은 HTTP 서버(응답 머리 X-Server 와 본문 첫 낱말이 서버 이름).
#   손님 주소는 127.0.0.x 를 curl --interface 로 고른다(lo 는 127/8 전체가 로컬). 학습자는 root. 기준값은 /var/tmp/.lab* (위협 모델 안). 채점은 dash.
# 비교한 세트: 51(roundrobin·경로 acl·헬스체크·stats·weight), 63(퀴즈: leastconn·source·sticky·timeout connect·http-request·maxconn 과 queue·SSL·VIP·retry/redispatch),
#   1450(빈 파일 최소 설정·url_param·http-check expect·path_end·stats CSV·monitor-uri), 1484(프록시 뒤 source·hash-type·check 없는 backup·forwardfor·stats admin·로그 타이머),
#   72(TCP 모드·Host 로 나누기·루트 경로 리다이렉트·backup, 퀴즈: defaults 가 http 일 때 TCP), 84(경로 403·429·balance uri), 98:12(-sf 로 서버 추가),
#   1025(timeout server 줄이기·maxconn 1+timeout queue), 1002:5(timeout server 늘리기), 1112:5(느린 머리 끊기), 1226:2(규칙 순서), 1227(map·헤더로 나누기),
#   1369:6(빈칸: -sf), 1451(sQ 503·-c 는 통과하는데 안 뜸·옛 프로세스 쌓임).
# 새 각도: 메서드로 읽기·쓰기 backend 나누기와 Host 에 붙는 포트 함정, 옛 도메인을 경로·질의 그대로 301 로 돌려보내며 숨은 파일·관리 경로 막기(규칙 순서),
#   시간 제한 세 가지(client·server·connect)를 각각 겪고 알맞은 구역에 두기(연결을 받지 않는 서버 + redispatch),
#   maxconn 을 frontend 에 두면 다른 경로까지 막히고 server 에 두면 HAProxy 줄에 선다는 차이, -D 가 0 으로 끝나도 새 프로세스를 확인하고 실패하면 옛 프로세스를 지키는 다시 읽기 스크립트,
#   중간에 끼운 두 번째 defaults 가 아래 구역에 물려지는 함정(이름 붙인 defaults·from). 퀴즈: http-request 규칙의 순서, 이름 없는 두 번째 defaults 가 앞의 값을 지우는 것(6번의 from 풀이를 알려 주지 않게).


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


C = "/srv/haproxy/haproxy.cfg"

APP_PY = r'''# 실습용 작은 HTTP 서버: python3 app.py 포트 이름 [delay=초] [slow=초] [limit=수] [broken=1]
#   응답 머리 X-Server 와 본문 첫 낱말이 서버 이름이다. delay 는 모든 요청, slow 는 /slow·/api/slow 로 시작하는 경로만 그만큼 늦게 답한다
#   /hang 이 들어간 경로는 오래 붙잡는다. /whoami 는 받은 X-Forwarded-For 를 xff= 뒤에 적는다
#   broken=1 이면 고장 난 서버: /health 는 503, 그 밖의 요청은 500. /health 는 그 밖에는 늘 200
#   limit 를 주면 동시에 처리 중인 요청이 그보다 많을 때 500. /_max 는 지금까지 본 최대 동시 처리 수, /_reset 은 그 값을 0 으로
import sys, time, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
port, name = int(sys.argv[1]), sys.argv[2]
opt = dict(a.split('=', 1) for a in sys.argv[3:])
delay, slow, limit, broken = float(opt.get('delay', 0)), float(opt.get('slow', 0)), int(opt.get('limit', 0)), opt.get('broken') == '1'
lock, cur, top = threading.Lock(), [0], [0]
class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): pass
    def reply(self, code, out):
        b = out.encode()
        self.send_response(code)
        self.send_header('X-Server', name)
        self.send_header('Content-Type', 'text/plain')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(b)
    def go(self):
        n = int(self.headers.get('Content-Length') or 0)
        if n:
            self.rfile.read(n)
        if self.path == '/health':
            return self.reply(503, 'down\n') if broken else self.reply(200, 'ok\n')
        if broken:
            return self.reply(500, 'broken\n')
        if self.path == '/_max':
            return self.reply(200, '%d\n' % top[0])
        if self.path == '/_reset':
            top[0] = 0
            return self.reply(200, 'reset\n')
        with lock:
            cur[0] += 1
            top[0] = max(top[0], cur[0])
            over = limit and cur[0] > limit
        if not over:
            if '/hang' in self.path:
                time.sleep(600)
            time.sleep(delay + (slow if self.path.startswith(('/slow', '/api/slow')) else 0))
        # 응답을 보내기 전에 줄인다(응답을 받은 HAProxy 가 곧바로 다음 요청을 보내므로)
        with lock:
            cur[0] -= 1
        if over:
            return self.reply(500, 'overloaded\n')
        out = name + ' ' + self.command + ' ' + self.path
        if self.path.endswith('/whoami'):
            out = name + ' xff=' + '|'.join(self.headers.get_all('X-Forwarded-For') or [])
        self.reply(200, out + '\n')
    do_GET = do_HEAD = do_POST = do_PUT = do_PATCH = do_DELETE = do_OPTIONS = go
ThreadingHTTPServer.daemon_threads = True
ThreadingHTTPServer.request_queue_size = 64
ThreadingHTTPServer(('127.0.0.1', port), H).serve_forever()
'''

DEAD_PY = r'''# 연결을 받지 않는 서버 흉내(멈춘 서버): 대기 줄(backlog)을 스스로 채워 두어 새 연결 시도에 아무 답도 하지 않는다
import socket, time
s = socket.socket()
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(('127.0.0.1', 9109))
s.listen(0)
hold = []
for i in range(3):
    c = socket.socket()
    c.setblocking(False)
    try:
        c.connect(('127.0.0.1', 9109))
    except BlockingIOError:
        pass
    hold.append(c)
    time.sleep(0.2)
while True:
    time.sleep(100)
'''

ECHO_PY = r'''# DB 흉내: 받은 것을 그대로 돌려주는 TCP 서버. 손님이 끊을 때까지 연결을 붙잡고 있는다
import socketserver
class H(socketserver.BaseRequestHandler):
    def handle(self):
        while True:
            d = self.request.recv(100)
            if not d:
                break
            self.request.sendall(d)
socketserver.ThreadingTCPServer.allow_reuse_address = True
socketserver.ThreadingTCPServer.daemon_threads = True
socketserver.ThreadingTCPServer(('127.0.0.1', 9301), H).serve_forever()
'''

# 채점 도우미: 연결을 열고 아무것도 보내지 않은 채 HAProxy 가 끊을 때까지 몇 초 걸리는지(최대 4.5초) / TCP 연결이 쉰 뒤에도 살아 있는지
IDLE_PY = r'''import socket, sys, time
mode = sys.argv[1]
s = socket.create_connection(('127.0.0.1', int(sys.argv[2])))
t = time.time()
if mode == 'idle':
    s.settimeout(4.5)
    try:
        while s.recv(4096):
            pass
    except OSError:
        pass
    print('%.1f' % (time.time() - t))
else:
    time.sleep(float(sys.argv[3]))
    try:
        s.settimeout(2)
        s.sendall(b'ping')
        print('alive' if s.recv(10) == b'ping' else 'closed')
    except OSError:
        print('closed')
'''

COMMON = r'''umask 022; pkill -x haproxy 2>/dev/null; pkill -f '^python3 /srv/lab/' 2>/dev/null; sleep 0.3
rm -rf /srv/haproxy /srv/lab /tmp/*.txt /var/tmp/.lab* /run/haproxy.pid /run/haproxy*.pid; mkdir -p /srv/haproxy /srv/lab
waitport() { i=0; while ! nc -z 127.0.0.1 $1 2>/dev/null && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done; }
app() { (setsid python3 /srv/lab/app.py "$@" </dev/null >/dev/null 2>&1 &); waitport $1; }
'''


def setup(body, cfg, post=''):
    # 공통 정리가 /srv/lab 을 지우므로 도우미 스크립트는 정리 뒤에 쓴다
    script = (COMMON + put('/srv/lab/app.py', APP_PY) + '\n' + put('/var/tmp/.lab_probe.py', IDLE_PY) + '\n' + body + '\n' + put(C, cfg)
              + f'\nhaproxy -D -f {C} -p /run/haproxy.pid; sleep 1\n' + post + '\n')
    return put('/tmp/.lab_c.sh', script) + '; sh /tmp/.lab_c.sh; rc=$?; rm -f /tmp/.lab_c.sh; exit $rc'


DEF = "defaults\n    mode http\n    timeout connect 1s\n    timeout client 10s\n    timeout server 10s\n\n"
VALID = f'haproxy -c -q -f {C}'
RELOAD = f"haproxy -c -f {C} && haproxy -D -f {C} -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)"
RELOAD_TXT = f'설정을 고친 뒤 다시 읽히기: `{RELOAD}`'
# pidfile 의 프로세스가 이 설정 파일로 뜬 살아 있는 haproxy 인가(좀비 제외)
ALIVE = ('p=$(cat /run/haproxy.pid 2>/dev/null) && [ -n "$p" ] && [ "$(cat /proc/$p/comm 2>/dev/null)" = haproxy ] && ! awk \'{exit $3!="Z"}\' /proc/$p/stat'
         f' && tr "\\0" " " < /proc/$p/cmdline | grep -q "{C}"')
OK0 = chk('설정이 올바르고 이 설정 파일로 띄운 HAProxy 가 살아 있다', VALID + ' && ' + ALIVE)
# 옛 프로세스(-sf)가 연결을 다 넘길 때까지 기다린다: 살아 있는 haproxy 가 하나가 될 때까지 최대 3초
ONE = "k=0; while [ \"$(ps -eo stat=,comm= | awk '$2==\"haproxy\" && $1!~/^Z/' | wc -l)\" -gt 1 ] && [ $k -lt 30 ]; do sleep 0.1; k=$((k+1)); done; "
# 응답한 서버 이름(X-Server 머리). 쓰임: sv 메서드 Host 경로 [curl 옵션...]
SV = ('sv() { m=$1; h=$2; u=$3; shift 3; if [ "$m" = HEAD ]; then o="-I"; else o="-X $m"; fi; '
      'curl -s -m 3 -o /dev/null -D - $o -H "Host: $h" "$@" "localhost:8080$u" | tr -d "\\r" | sed -n "s/^[Xx]-[Ss]erver: //p"; }; ')

b = SetBuilder(1496, 'HAProxy 기초 손연습 3: 메서드·호스트로 나누기, 돌려보내기와 막기, 시간 제한 세 가지, maxconn 을 두는 자리, 안전한 다시 읽기, 두 번째 defaults',
               '진짜 HAProxy 로 기초 설정을 직접 겪어 봅니다. 요청 메서드와 Host 로 backend 를 나누다 Host 에 붙은 포트에 걸리는 함정, 옛 도메인을 경로 그대로 돌려보내면서 숨은 파일과 관리 경로를 막는 규칙, '
               'timeout client·server·connect 가 각각 언제 끊는지와 어느 구역에 둘지, maxconn 을 frontend 에 둘 때와 server 에 둘 때의 차이, '
               '새 프로세스가 정말 떴는지 확인하는 다시 읽기 스크립트, 중간에 끼운 defaults 가 아래 구역에 물려지는 함정까지 다룹니다.',
               'linux', '로드밸런서', 140, 54, '🧱',
               [{"title": "HAProxy 2.4 설정 설명서: ACL 사용법(7)", "url": "https://docs.haproxy.org/2.4/configuration.html#7"},
                {"title": "HAProxy 2.4 설정 설명서: http-request redirect", "url": "https://docs.haproxy.org/2.4/configuration.html#4.4-redirect"},
                {"title": "HAProxy 2.4 설정 설명서: timeout connect", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-timeout%20connect"},
                {"title": "HAProxy 2.4 설정 설명서: 서버 옵션(5.2)", "url": "https://docs.haproxy.org/2.4/configuration.html#5.2"},
                {"title": "HAProxy 2.4 관리 설명서: 멈추기와 다시 시작하기", "url": "https://docs.haproxy.org/2.4/management.html#4"},
                {"title": "HAProxy 2.4 설정 설명서: 프록시 구역(4)", "url": "https://docs.haproxy.org/2.4/configuration.html#4"}], 1496)
b.use_case = 'HAProxy 설정을 새로 짜거나 고칠 때 규칙·시간 제한·maxconn·defaults 가 바라는 자리에서 동작하는지 요청으로 확인하고, 다시 읽기를 사고 없이 할 수 있어요.'

# ---------- 1 메서드·호스트로 나누기
B1 = (DEF + "frontend web\n    bind *:8080\n    use_backend admin if { hdr(host) -i admin.shop }\n    default_backend web\n\n"
      "backend web\n    server w1 127.0.0.1:9101\n\n"
      "backend api_read\n    balance roundrobin\n    server r1 127.0.0.1:9102\n    server r2 127.0.0.1:9103\n\n"
      "backend api_write\n    server m1 127.0.0.1:9104\n\n"
      "backend admin\n    server a1 127.0.0.1:9105\n")
b.nt('읽기는 복제 서버로, 쓰기는 주 서버로, 관리 도메인은 따로',
     f'`{C}` 에는 backend 가 넷 있습니다: `web`(w1), `api_read`(읽기 전용 복제 서버 r1·r2), `api_write`(주 서버 m1), `admin`(a1). 지금은 모든 요청이 `web` 으로 갑니다. '
     '관리 도메인 규칙도 적혀 있는데, 손님은 `Host: admin.shop:8080` 처럼 포트를 붙여 보내서 그 규칙에 한 번도 걸리지 않았습니다.\n\n'
     'frontend web 을 고쳐 아래처럼 나누고 다시 읽히세요.\n\n'
     '1. Host 가 `admin.shop` 인 요청(포트가 붙어도, 대소문자가 달라도)은 경로와 상관없이 `admin`. `admin.shopping` 같은 다른 이름은 해당하지 않습니다.\n'
     '2. 경로가 `/api/` 로 시작하는 요청 가운데 GET·HEAD 는 `api_read`, 그 밖의 메서드(POST·PUT·PATCH·DELETE·OPTIONS 등)는 `api_write`.\n'
     '3. 나머지(`/apiary` 같은 경로 포함)는 `web`.\n\n'
     '어느 서버가 답했는지는 응답 머리 `X-Server` 로 봅니다: `curl -s -D - -o /dev/null -X POST -H "Host: shop" localhost:8080/api/items`\n\n' + RELOAD_TXT,
     '`hdr(host)` 는 머리 값 전체(포트 포함)를 비교합니다. 가져온 값을 구분 글자로 잘라 앞 조각만 쓰는 변환이 있습니다. '
     '메서드는 `method` 로 비교하고, 미리 정의된 ACL 가운데 GET 과 HEAD 를 함께 뜻하는 것이 있습니다. 경로 접두사는 끝의 `/` 까지 적어야 `/apiary` 가 빠집니다.',
     f"sed -i 's#^    use_backend admin if {{ hdr(host) -i admin.shop }}$#    acl is_admin req.hdr(host),field(1,:) -i admin.shop\\n    acl is_api path_beg /api/\\n"
     f"    use_backend admin if is_admin\\n    use_backend api_read if is_api METH_GET\\n    use_backend api_write if is_api#' {C}\n{RELOAD}\nsleep 1\n"
     "for m in GET POST DELETE; do curl -s -D - -o /dev/null -X $m -H 'Host: shop' localhost:8080/api/items | grep -i x-server; done\n"
     "curl -s -I -H 'Host: shop' localhost:8080/api/items | grep -i x-server    # HEAD 는 -I (-X HEAD 는 본문을 기다려 멈춘다)\n"
     "curl -s -D - -o /dev/null -H 'Host: Admin.Shop:8080' localhost:8080/api/items | grep -i x-server    # a1\n\n"
     "# hdr(host) 는 'admin.shop:8080' 전체와 비교하므로 포트가 붙으면 안 맞는다. field(1,:) 로 콜론 앞만 떼거나 hdr_dom 을 쓴다\n"
     "# METH_GET 은 GET 과 HEAD 를 함께 뜻한다. use_backend 는 위에서부터 처음 맞는 줄을 쓰므로 admin 줄을 api 줄보다 먼저 둔다",
     setup("app 9101 w1; app 9102 r1; app 9103 r2; app 9104 m1; app 9105 a1", B1),
     [OK0,
      chk('관리 도메인 요청은 포트·대소문자와 상관없이 a1 로 가고, 비슷한 다른 이름은 가지 않는다',
          SV + ONE + 'for h in admin.shop admin.shop:8080 Admin.SHOP:8080; do for u in / /api/items; do [ "$(sv GET $h $u)" = a1 ] || exit 1; done; done; '
          '[ "$(sv POST admin.shop:8080 /api/items)" = a1 ] && [ "$(sv GET admin.shopping:8080 /)" = w1 ]'),
      chk('/api/ 의 GET·HEAD 는 r1·r2 로 나뉘어 간다',
          SV + ONE + 'out=$(for i in 1 2 3; do sv GET shop:8080 /api/items/$i; sv HEAD shop /api/items; done); '
          '[ "$(echo "$out" | grep -cE "^r[12]$")" = 6 ] && echo "$out" | grep -qx r1 && echo "$out" | grep -qx r2'),
      chk('/api/ 의 다른 메서드는 모두 m1 로 간다',
          SV + ONE + 'for m in POST PUT PATCH DELETE OPTIONS; do [ "$(sv $m shop:8080 /api/items/7)" = m1 ] || exit 1; done'),
      chk('그 밖의 요청은 w1 로 간다',
          SV + ONE + '[ "$(sv GET shop /)" = w1 ] && [ "$(sv GET shop:8080 /apiary)" = w1 ] && [ "$(sv POST shop /cart)" = w1 ] && [ "$(sv DELETE shop /apix/1)" = w1 ]')])

# ---------- 2 돌려보내기와 막기
B2 = DEF + "frontend web\n    bind *:8080\n    default_backend shop\n\nbackend shop\n    server s1 127.0.0.1:9101\n"
CODE = 'cd() { curl -s -m 3 -o /dev/null -w "%{http_code}" "$@"; }; '
b.nt('옛 도메인은 경로 그대로 새 도메인으로, 숨은 파일과 관리 화면은 막기',
     f'쇼핑몰 도메인을 `old-shop.test` 에서 `www.shop.test` 로 바꿨고, 보안 점검에서 지적도 받았습니다. `{C}` 의 frontend web 에 규칙을 더하고 다시 읽히세요.\n\n'
     '1. Host 가 `old-shop.test`(포트가 붙어도, 대소문자가 달라도)인 요청은 **영구 이동(301)** 으로 `https://www.shop.test` 에 **경로와 질의 문자열을 그대로** 붙여 돌려보낸다. '
     '예: `old-shop.test/item/7?color=red` → `https://www.shop.test/item/7?color=red`\n'
     '2. 경로가 `/.` 로 시작하는 숨은 파일(`/.env`, `/.git/config` 등)은 누가 어느 Host 로 물어도 403. 옛 도메인으로 물어도 돌려보내지 말고 403 입니다.\n'
     '3. `/admin` 과 그 아래는 사무실 대역 `127.0.1.0/24` 에서 온 요청만 받고, 다른 곳에서 오면 403. 옛 도메인으로 온 `/admin` 도 같습니다: 바깥에서 오면 403, 사무실에서 오면 1번처럼 301.\n'
     '4. 그 밖의 요청은 지금처럼 s1 이 답한다.\n\n'
     '출발 주소 고르기: `curl -s -o /dev/null -w "%{http_code} %{redirect_url}\\n" --interface 127.0.1.5 -H "Host: old-shop.test" "localhost:8080/item/7?color=red"`'
     '(사무실은 127.0.1.x, 바깥은 127.0.2.x 처럼 고릅니다)\n\n' + RELOAD_TXT,
     '`http-request redirect` 에는 주소 전체를 정하는 방식, 앞부분만 바꾸고 경로·질의를 이어 붙이는 방식, scheme 만 바꾸는 방식이 있습니다. '
     '`http-request` 규칙은 적힌 순서대로 보고, 끝내는 동작(막기·돌려보내기)을 만나면 거기서 멈춥니다. 출발 주소도 ACL 로 비교할 수 있습니다.',
     f"sed -i 's#^    default_backend shop$#    acl office src 127.0.1.0/24\\n    http-request deny if {{ path_beg /. }}\\n    http-request deny if {{ path_beg /admin }} !office\\n"
     f"    http-request redirect prefix https://www.shop.test code 301 if {{ req.hdr(host),field(1,:) -i old-shop.test }}\\n    default_backend shop#' {C}\n{RELOAD}\nsleep 1\n"
     "curl -s -o /dev/null -w '%{http_code} %{redirect_url}\\n' -H 'Host: old-shop.test:8080' 'localhost:8080/item/7?color=red'\n"
     "curl -s -o /dev/null -w '%{http_code}\\n' -H 'Host: old-shop.test' localhost:8080/.env    # 403\n\n"
     "# redirect prefix 는 앞부분만 바꾸고 원래 경로와 질의 문자열을 그대로 붙인다(location 은 주소 전체를 바꿔 경로를 잃는다)\n"
     "# 막는 규칙을 돌려보내기보다 먼저 적어야 옛 도메인으로 온 /.env 도 403 이 된다. deny 는 따로 정하지 않으면 403 을 준다",
     setup("app 9101 s1", B2),
     [OK0,
      chk('옛 도메인 요청은 301 과 함께 새 도메인의 같은 경로·질의로 돌려보낸다',
          CODE + ONE + 'for h in old-shop.test old-shop.test:8080 OLD-Shop.Test; do r=$(curl -s -m 3 -o /dev/null -w "%{http_code} %{redirect_url}" -H "Host: $h" "localhost:8080/item/7?color=red&size=L"); '
          '[ "$r" = "301 https://www.shop.test/item/7?color=red&size=L" ] || exit 1; done; '
          'r=$(curl -s -m 3 -o /dev/null -w "%{http_code} %{redirect_url}" -H "Host: old-shop.test" localhost:8080/); [ "$r" = "301 https://www.shop.test/" ] && '
          '[ "$(curl -s -m 3 -H "Host: www.shop.test" localhost:8080/item/7)" = "s1 GET /item/7" ]'),
      chk('숨은 파일은 어디서 어느 Host 로 물어도 403 이다',
          CODE + ONE + 'for a in 127.0.1.5 127.0.2.5; do for h in www.shop.test old-shop.test:8080; do for u in /.env /.git/config; do '
          '[ "$(cd --interface $a -H "Host: $h" localhost:8080$u)" = 403 ] || exit 1; done; done; done; '
          '[ "$(cd -H "Host: www.shop.test" localhost:8080/static/app.js)" = 200 ]'),
      chk('관리 경로는 사무실 대역에서만 열리고, 다른 곳에서는 403 이다',
          CODE + ONE + '[ "$(curl -s -m 3 --interface 127.0.1.5 -H "Host: www.shop.test" localhost:8080/admin/users)" = "s1 GET /admin/users" ] && '
          '[ "$(cd --interface 127.0.1.77 -H "Host: www.shop.test" localhost:8080/admin)" = 200 ] && '
          '[ "$(cd --interface 127.0.2.5 -H "Host: old-shop.test" localhost:8080/admin)" = 403 ] && [ "$(cd --interface 127.0.1.5 -H "Host: old-shop.test" localhost:8080/admin)" = 301 ] && '
          'for a in 127.0.2.5 127.0.0.1 127.0.10.5; do [ "$(cd --interface $a -H "Host: www.shop.test" localhost:8080/admin/users)" = 403 ] || exit 1; done')])

# ---------- 3 시간 제한 세 가지
# 실측(2026-12-18, haproxy 2.4.30): 정답 설정에서 dead 에 걸린 / 요청은 timeout connect 1s 한 번 뒤 곧바로 s1 로 넘어가 time_total 1.003~1.005초(동시 4개 5회),
#   기준 1.5초와 0.5초 틈. retries 1 을 더해도 같았다. option redispatch 를 빼면 같은 서버로 3번 더 시도해 4.0초 503 이므로 무행동·반쪽 풀이는 실패한다.
B3 = ("defaults\n    mode http\n    timeout connect 5s\n    timeout client 30s\n    timeout server 1s\n\n"
      "frontend web\n    bind *:8080\n    use_backend report if { path_beg /report }\n    use_backend api if { path_beg /api }\n    default_backend app\n\n"
      "backend report\n    server r1 127.0.0.1:9103\n\n"
      "backend api\n    server p1 127.0.0.1:9102\n\n"
      "backend app\n    server dead 127.0.0.1:9109\n    server s1 127.0.0.1:9101\n")
b.nt('시간 제한 세 가지를 하나씩 겪고 알맞은 자리에 두기',
     f'`{C}` 의 defaults 에는 `timeout connect 5s`, `timeout client 30s`, `timeout server 1s` 가 있습니다. 세 가지 불만이 들어왔습니다. 각 불만을 직접 재현해 보고 어느 시간 제한 때문인지 찾아 고친 뒤 다시 읽히세요.\n\n'
     '1. **아무것도 보내지 않고 연결만 열어 둔 손님**이 30초씩 자리를 차지한다. 이런 연결은 **3초 안에** 끊겨야 한다. 재현: `nc -v 127.0.0.1 8080` 을 열어 두고 몇 초 뒤 끊기는지 보기.\n'
     '2. 보고서 `/report` 는 원래 **2초** 걸리는데 늘 504 다. 보고서는 끝까지 받아야 하지만, 다른 backend(예: `/api/slow`, 2초 걸림)는 지금처럼 **1초를 넘으면 504** 로 끊어야 한다.\n'
     '3. backend app 의 `dead` 서버는 멈춰서 연결을 받지 않는다(헬스체크는 다음 주에 붙입니다). 그 서버에 걸린 `/` 요청은 몇 초씩 기다리다 실패한다. '
     '`dead` 가 그대로 있어도 app 요청은 **1.5초 안에 다른 서버의 응답(200)** 을 받아야 한다. `server` 줄은 고치지 않습니다.\n\n'
     '걸린 시간 보기: `curl -s -o /dev/null -w "%{http_code} %{time_total}\\n" localhost:8080/report`\n\n' + RELOAD_TXT,
     'timeout client 는 손님 쪽이 조용할 때, timeout server 는 서버의 답을 기다릴 때, timeout connect 는 서버와 연결을 맺을 때 걸립니다. '
     'backend 하나에만 다른 값을 주려면 그 backend 구역에 적습니다. 연결을 맺지 못해 다시 시도할 때 **다른 서버로** 가게 하는 옵션이 있습니다.',
     f"sed -i -e 's/^    timeout connect 5s$/    timeout connect 1s/' -e 's/^    timeout client 30s$/    timeout client 3s/' "
     f"-e 's/^backend report$/backend report\\n    timeout server 5s/' -e 's/^backend app$/backend app\\n    option redispatch/' {C}\n{RELOAD}\nsleep 1\n"
     "for u in /report /api/slow / / /; do curl -s -o /dev/null -w \"$u %{http_code} %{time_total}\\n\" localhost:8080$u; done\n\n"
     "# 손님 쪽 시간 제한(client)은 요청을 다 받은 뒤 서버를 기다리는 동안에는 걸리지 않아, 3초로 줄여도 2초 보고서는 끝난다\n"
     "# 연결이 안 맺히면 retries 만큼 같은 서버로 다시 시도한다. connect 를 줄이고 option redispatch 를 켜야 다른 서버로 넘어간다",
     setup("app 9101 s1; app 9102 p1 slow=2; app 9103 r1 delay=2\n" + put('/srv/lab/dead.py', DEAD_PY) + "\n(setsid python3 /srv/lab/dead.py </dev/null >/dev/null 2>&1 &); sleep 1", B3),
     [OK0,
      chk('아무것도 보내지 않는 연결은 3초 안에 끊긴다',
          't=$(python3 /var/tmp/.lab_probe.py idle 8080) && awk -v t="$t" \'BEGIN{exit !(t+0 <= 3.5)}\''),
      chk('보고서는 200 으로 끝까지 받고, 다른 backend 의 느린 응답은 1초 남짓에 504 로 끊긴다',
          'f=/var/tmp/.lab_t3; rm -f $f.*; curl -s -m 4 -o $f.r -w "%{http_code}" localhost:8080/report > $f.rc & '
          'a=$(curl -s -m 4 -o /dev/null -w "%{http_code} %{time_total}" localhost:8080/api/slow/1); wait; '
          '[ "$(cat $f.rc)" = 200 ] && grep -q "^r1 " $f.r && echo "$a" | awk \'{exit !($1==504 && $2 < 1.6)}\''),
      chk('멈춘 서버가 있어도 app 요청 넷이 모두 1.5초 안에 200 을 받고, server 줄은 그대로다',
          f'[ "$(grep -cxE "    server (dead 127.0.0.1:9109|s1 127.0.0.1:9101)" {C})" = 2 ] && f=/var/tmp/.lab_t3d; rm -f $f.*; '
          'for i in 1 2 3 4; do curl -s -m 3 -o /dev/null -w "%{http_code} %{time_total}" localhost:8080/ > $f.$i & done; wait; '
          'for i in 1 2 3 4; do awk \'{exit !($1==200 && $2 <= 1.5)}\' $f.$i || exit 1; done')])

# ---------- 4 maxconn 을 두는 자리
B4 = ("defaults\n    mode http\n    timeout connect 5s\n    timeout client 10s\n    timeout server 10s\n\n"
      "frontend web\n    bind *:8080\n    maxconn 3\n    use_backend api if { path_beg /api }\n    default_backend static\n\n"
      "backend api\n    server a1 127.0.0.1:9101\n\n"
      "backend static\n    server st1 127.0.0.1:9102\n")
b.nt('maxconn 을 frontend 에 두었더니 정적 파일까지 느려진다',
     '주문 API 서버 a1 은 **동시에 3개까지만** 처리할 수 있고 4번째부터는 500 을 냅니다(요청 하나에 약 0.6초). 그래서 누군가 frontend web 에 `maxconn 3` 을 적어 두었습니다. '
     'a1 이 터지지는 않게 됐지만, 주문이 몰리는 동안에는 **가벼운 정적 파일 요청(`/static/...`, st1)까지** 몇 초씩 기다립니다.\n\n'
     f'`{C}` 를 고쳐 다시 읽히세요.\n\n'
     '- `/api` 요청이 한꺼번에 12개 와도 **모두 200** 이고, a1 은 **한 번에 3개를 넘게** 받지 않는다(넘친 요청은 HAProxy 에서 기다린다).\n'
     '- 그동안 정적 파일 요청은 **0.5초 안에** 답한다.\n\n'
     '재현: `for i in $(seq 12); do curl -s -o /dev/null -w "%{http_code}\\n" localhost:8080/api/order & done; sleep 0.2; curl -s -o /dev/null -w "static %{time_total}\\n" localhost:8080/static/a.css; wait`\n'
     'a1 이 지금까지 받은 최대 동시 처리 수: `curl -s 127.0.0.1:9101/_max` (`/_reset` 으로 0)\n\n' + RELOAD_TXT,
     'frontend 의 maxconn 은 그 frontend 가 받아들이는 **손님 연결** 수이고, 넘친 연결은 HAProxy 가 받지 않아 경로를 보기 전부터 기다립니다. '
     '서버 하나에 보내는 수를 제한하는 maxconn 은 다른 곳에 적습니다.',
     f"sed -i -e '/^    maxconn 3$/d' -e 's/^    server a1 127.0.0.1:9101$/    server a1 127.0.0.1:9101 maxconn 3/' {C}\n{RELOAD}\nsleep 1\n"
     "curl -s 127.0.0.1:9101/_reset >/dev/null\n"
     "for i in $(seq 12); do curl -s -o /dev/null -w '%{http_code}\\n' localhost:8080/api/order & done; sleep 0.2; curl -s -o /dev/null -w 'static %{time_total}\\n' localhost:8080/static/a.css; wait\n"
     "curl -s 127.0.0.1:9101/_max    # 3\n\n"
     "# frontend maxconn 을 넘친 연결은 accept 되지 않아 정적 파일 요청도 같이 기다린다\n"
     "# server 의 maxconn 을 넘친 요청은 HAProxy 의 줄(queue)에서 timeout queue(없으면 timeout connect)까지 기다리다 자리가 나면 간다",
     setup("app 9101 a1 delay=0.6 limit=3; app 9102 st1", B4),
     [OK0,
      chk('주문 요청 12개가 한꺼번에 와도 모두 200 이고, a1 은 한 번에 3개 넘게 받지 않았다',
          ONE + 'curl -s -m 2 127.0.0.1:9101/_reset >/dev/null; f=/var/tmp/.lab_t4; rm -f $f.*; '
          'for i in $(seq 12); do curl -s -m 9 -o /dev/null -w "%{http_code}" localhost:8080/api/order/$i > $f.$i & done; wait; '
          '[ "$(cat $f.* | grep -o 200 | wc -l)" = 12 ] && [ "$(curl -s -m 2 127.0.0.1:9101/_max)" -le 3 ] && [ "$(curl -s -m 2 127.0.0.1:9101/_max)" -ge 2 ]'),
      chk('주문이 몰리는 동안에도 정적 파일은 0.5초 안에 답한다',
          ONE + 'f=/var/tmp/.lab_t4s; rm -f $f.*; for i in $(seq 12); do curl -s -m 9 -o /dev/null localhost:8080/api/order/$i & done; sleep 0.3; '
          'r=$(curl -s -m 5 -o /dev/null -w "%{http_code} %{time_total}" localhost:8080/static/a.css); wait; echo "$r" | awk \'{exit !($1==200 && $2 < 0.5)}\'')])

# ---------- 5 안전한 다시 읽기 스크립트
NAIVE = f'''#!/bin/sh
# 설정을 다시 읽힌다
haproxy -D -f {C} -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
'''
B5 = "global\n    maxconn 1000\n\n" + DEF + "frontend web\n    bind *:8080\n    default_backend app\n\nbackend app\n    server s1 127.0.0.1:9101\n"
# 채점 시작마다: 원래 설정으로 HAProxy 를 새로 띄운다
FRESH = (f'cp /var/tmp/.lab_cfg {C}; pkill -x haproxy; sleep 0.3; rm -f /run/haproxy*.pid; haproxy -D -f {C} -p /run/haproxy.pid; sleep 0.5; old=$(cat /run/haproxy.pid); ')
LIVE = ('live() { [ -n "$1" ] && [ "$(cat /proc/$1/comm 2>/dev/null)" = haproxy ] && ! awk \'{exit $3!="Z"}\' /proc/$1/stat; }; ')
SAFE = f'''#!/bin/sh
# 설정을 다시 읽힌다: 검사 → 새 프로세스를 옆에 띄움 → 떴는지 확인 → 그때만 옛 프로세스를 물러나게
C={C}
haproxy -c -q -f $C || {{ echo "설정 검사 실패: 아무것도 바꾸지 않았습니다" >&2; exit 1; }}
old=$(cat /run/haproxy.pid)
rm -f /run/haproxy.new.pid
haproxy -D -f $C -p /run/haproxy.new.pid || exit 1
sleep 1
new=$(cat /run/haproxy.new.pid 2>/dev/null)
if [ -n "$new" ] && [ "$(cat /proc/$new/comm 2>/dev/null)" = haproxy ] && ! awk '{{exit $3!="Z"}}' /proc/$new/stat; then
    mv /run/haproxy.new.pid /run/haproxy.pid
    kill -USR1 $old    # -sf 와 같은 신호: 받던 요청을 끝내고 물러난다
    exit 0
fi
echo "새 프로세스가 뜨지 못했습니다: 옛 프로세스를 그대로 둡니다" >&2
exit 1
'''
b.nt('-D 가 0 으로 끝나도 믿지 않는 다시 읽기 스크립트',
     '운영자들은 설정을 고친 뒤 `/srv/lab/reload.sh` 로 HAProxy 를 다시 읽힙니다. 지난주 누군가 설정에 없는 폴더를 `chroot` 로 적고 이 스크립트를 돌렸는데, '
     '스크립트는 **성공(종료 코드 0)** 으로 끝났지만 그 순간 **HAProxy 가 모두 사라져** 사이트가 멈췄습니다(`haproxy -c` 도 통과했습니다).\n\n'
     '`/srv/lab/reload.sh` 를 다시 써서(설정 파일은 고치지 않습니다) 아래를 지키게 하세요. 이 스크립트는 `/srv/lab/reload.sh` 로 직접 실행합니다.\n\n'
     f'1. `{C}` 가 설정 검사에 실패하면 지금 HAProxy 를 건드리지 않고 **0 이 아닌 값**으로 끝난다.\n'
     '2. 검사는 통과했는데 새 프로세스가 뜨지 못하면(예: 없는 chroot 폴더) **0 이 아닌 값**으로 끝나고, 8080 은 **계속 답하며** `/run/haproxy.pid` 는 살아 있는 HAProxy 를 가리킨다.\n'
     '3. 새 설정이 잘 뜨면 **0** 으로 끝나고 `/run/haproxy.pid` 는 새 프로세스를 가리킨다. 다시 읽는 동안 처리 중이던 요청(`/slow`, 2초)은 끝까지 200 으로 받고, 옛 프로세스는 그 뒤 물러난다.\n\n'
     '시험해 보려면 설정 사본을 고쳐 보고 원래대로 돌려 두세요: `cp /srv/haproxy/haproxy.cfg /root/good.cfg`. HAProxy 프로세스 보기: `ps -eo pid,stat,args | grep [h]aproxy` (stat 이 Z 이면 이미 끝난 프로세스)',
     '`-sf 옛PID` 는 새 프로세스가 준비되면 옛 프로세스에 **물러나라는 신호**를 보내는데, 새 프로세스가 그 뒤 chroot 에서 죽으면 둘 다 없어집니다. '
     'Linux 의 HAProxy 는 옛 프로세스와 **같은 포트를 함께 열 수** 있으니, 새 프로세스를 다른 pid 파일로 먼저 띄워 살아 있는지 본 뒤 -sf 가 보내는 것과 같은 신호를 옛 프로세스에 직접 보내는 방법이 있습니다(관리 설명서의 신호 목록). '
     '살아 있는지는 `/proc/PID/comm` 과 `/proc/PID/stat` 의 상태 글자로 봅니다.',
     put('/srv/lab/reload.sh', SAFE) + "\nchmod 755 /srv/lab/reload.sh\n"
     "/srv/lab/reload.sh; echo rc=$?\n"
     f"cp {C} /root/good.cfg; sed -i '/^global$/a\\    chroot /var/empty/nothere' {C}; /srv/lab/reload.sh; echo rc=$?; curl -s localhost:8080/; cp /root/good.cfg {C}\n\n"
     "# haproxy -D 는 자식을 띄우고 곧바로 0 으로 끝나므로, 자식이 chroot 에서 죽어도 알 수 없다. -sf 를 함께 주면 옛 프로세스까지 물러나 아무것도 남지 않는다\n"
     "# 새 프로세스를 먼저 띄워 살아 있는 것을 확인한 뒤 옛 프로세스에 USR1(-sf 와 같은 부드러운 멈춤)을 보내면, 실패해도 옛 프로세스가 손님을 계속 받는다\n"
     "# 새 프로세스는 뜬 직후 chroot 에서 죽기 전까지 아주 짧게 살아 있을 수 있어, 곧바로 보지 않고 sleep 1 뒤에 확인한다",
     setup("app 9101 s1 slow=2\n" + put('/srv/lab/reload.sh', NAIVE) + "\nchmod 755 /srv/lab/reload.sh", B5, post=f'cp {C} /var/tmp/.lab_cfg'),
     [chk('설정 검사에 실패하면 0 이 아닌 값으로 끝나고, 지금 HAProxy 는 그대로 답한다',
          FRESH + LIVE + f'echo "    bogus_keyword on" >> {C}; /srv/lab/reload.sh >/dev/null 2>&1; rc=$?; cp /var/tmp/.lab_cfg {C}; sleep 0.5; '
          '[ $rc -ne 0 ] && [ "$(cat /run/haproxy.pid)" = "$old" ] && live $old && [ "$(curl -s -m 2 localhost:8080/)" = "s1 GET /" ]'),
      chk('새 프로세스가 뜨지 못하면 0 이 아닌 값으로 끝나고, 8080 은 계속 답하며 pid 파일은 살아 있는 HAProxy 를 가리킨다',
          FRESH + LIVE + f'sed -i "/^global\\$/a\\    chroot /var/empty/nothere" {C}; /srv/lab/reload.sh >/dev/null 2>&1; rc=$?; cp /var/tmp/.lab_cfg {C}; sleep 1; '
          '[ $rc -ne 0 ] && live "$(cat /run/haproxy.pid)" && [ "$(curl -s -m 2 localhost:8080/)" = "s1 GET /" ]'),
      chk('새 설정이 잘 뜨면 0 으로 끝나고, 받던 요청은 200 으로 끝나며, 새 프로세스 하나만 남는다',
          FRESH + LIVE + 'f=/var/tmp/.lab_t5; rm -f $f; curl -s -m 6 -o /dev/null -w "%{http_code}" localhost:8080/slow > $f & sleep 0.3; '
          f'sed -i "s/^    default_backend app\\$/    http-response set-header X-Conf v2\\n    default_backend app/" {C}; /srv/lab/reload.sh >/dev/null 2>&1; rc=$?; wait; '
          'new=$(cat /run/haproxy.pid); [ $rc -eq 0 ] && [ "$new" != "$old" ] && live "$new" && [ "$(cat $f)" = 200 ] && '
          'curl -s -m 2 -D - -o /dev/null localhost:8080/ | tr -d "\\r" | grep -qx "x-conf: v2" || exit 1; ' + ONE +
          '[ "$(ps -eo stat=,comm= | awk \'$2=="haproxy" && $1!~/^Z/\' | wc -l)" = 1 ]')])

# ---------- 6 두 번째 defaults
B6 = ("defaults\n    mode http\n    option httpchk GET /health\n    default-server check inter 500ms fall 2 rise 2\n"
      "    timeout connect 1s\n    timeout client 10s\n    timeout server 2s\n\n"
      "frontend web\n    bind *:8080\n    use_backend api if { path_beg /api }\n    default_backend app\n\n"
      "backend app\n    server s1 127.0.0.1:9101\n    server s2 127.0.0.1:9103\n\n"
      "# ---- DB 팀이 붙인 것: 몇 시간씩 붙어 있는 DB 연결용\n"
      "defaults\n    mode tcp\n    timeout connect 1s\n    timeout client 1h\n    timeout server 1h\n\n"
      "listen db\n    bind *:13306\n    server db1 127.0.0.1:9301\n\n"
      "# ---- 지난주 붙인 API (mode 가 맞지 않는다는 오류가 나서 mode http 를 적었다)\n"
      "backend api\n    mode http\n    server a1 127.0.0.1:9102\n    server a2 127.0.0.1:9104\n")
b.nt('파일 끝에 붙인 backend 가 엉뚱한 defaults 를 물려받았다',
     f'`{C}` 의 backend app 은 고장 난 서버 s2(`/health` 가 503)를 1초 안에 빼고, 서버가 멈추면 2초 만에 504 로 끝냅니다. 그런데 지난주 파일 끝에 붙인 backend api 는 '
     '**고장 난 a2 에도 계속 손님을 보내고**(그 요청은 500), 서버가 멈추면 손님이 **한없이 기다립니다**. api 구역에는 app 과 같은 설정을 적은 적이 없습니다.\n\n'
     '원인을 찾아 고치고 다시 읽히세요.\n\n'
     '- api 도 app 처럼 `/health` 로 서버를 점검해 고장 난 a2 를 빼고, 요청은 모두 a1 이 200 으로 답한다.\n'
     '- api 서버가 멈추면(`/api/hang`) app 처럼 약 2초 만에 504 로 끝난다.\n'
     '- `listen db`(13306) 는 지금처럼 몇 시간 쉬어도 끊기지 않는 긴 시간 제한을 그대로 쓴다.\n\n'
     '확인: `for i in 1 2 3 4; do curl -s localhost:8080/api/items; done`, `curl -s -o /dev/null -w "%{http_code} %{time_total}\\n" -m 20 localhost:8080/api/hang`\n\n' + RELOAD_TXT,
     'defaults 구역은 하나만 있는 것이 아닙니다. 각 frontend·backend·listen 은 **파일에서 자기보다 위에 있는 가장 가까운** defaults 를 물려받습니다. '
     '구역의 자리를 옮기거나, defaults 에 이름을 붙여 원하는 것을 골라 물려받게 할 수 있습니다.',
     f"sed -i -e '0,/^defaults$/s//defaults web/' -e 's/^backend api$/backend api from web/' {C}\n"
     f"{RELOAD}\nsleep 2\n"
     "for i in 1 2 3 4; do curl -s localhost:8080/api/items; done    # 모두 a1\n"
     "curl -s -o /dev/null -w '%{http_code} %{time_total}\\n' localhost:8080/api/hang    # 504 2.0\n\n"
     "# 구역은 위에 있는 가장 가까운 defaults(여기서는 DB 용 tcp)를 물려받아 httpchk·default-server check·timeout server 2s 가 빠졌다\n"
     "# 첫 defaults 에 이름(web)을 붙이고 'backend api from web' 으로 골라 물려받게 했다(2.4 부터). backend api 를 DB 쪽 defaults 위로 옮겨도 된다",
     setup("app 9101 s1; app 9102 a1; app 9103 s2 broken=1; app 9104 a2 broken=1\n" + put('/srv/lab/echo.py', ECHO_PY)
           + "\n(setsid python3 /srv/lab/echo.py </dev/null >/dev/null 2>&1 &); waitport 9301", B6),
     [OK0,
      chk('app 과 api 의 요청이 모두 고장 나지 않은 서버에서 200 으로 끝난다',
          'k=0; while :; do out=$(for i in 1 2 3 4; do curl -s -m 2 -w "%{http_code}\\n" localhost:8080/api/items/$i; curl -s -m 2 -w "%{http_code}\\n" localhost:8080/p/$i; done); '
          '[ "$(echo "$out" | grep -cE "^(a1 GET /api/items|s1 GET /p)/[1-4]$")" = 8 ] && [ "$(echo "$out" | grep -cx 200)" = 8 ] && exit 0; k=$((k+1)); [ $k -ge 6 ] && exit 1; sleep 0.5; done'),
      chk('멈춘 api 서버에 간 요청은 3초 안에 504 로 끝나고, DB 연결은 쉬어도 끊기지 않는다',
          'f=/var/tmp/.lab_t6; rm -f $f; python3 /var/tmp/.lab_probe.py tcp 13306 3 > $f & '
          'r=$(curl -s -m 5 -o /dev/null -w "%{http_code} %{time_total}" localhost:8080/api/hang); wait; '
          'echo "$r" | awk \'{exit !($1==504 && $2 < 3)}\' && [ "$(cat $f)" = alive ]')])

# ---------- 7 choice: http-request 규칙의 순서
b.choice('막는 규칙과 돌려보내는 규칙의 순서',
         '아래 frontend 로 손님이 `Host: old-shop.test` 를 붙여 `/.env` 를 요청했습니다. HAProxy 가 이 요청에 무엇을 돌려줄까요?\n\n'
         '```\nfrontend web\n    bind *:80\n    http-request redirect prefix https://www.shop.test code 301 if { hdr(host) -i old-shop.test }\n'
         '    http-request deny if { path_beg /. }\n    default_backend shop\n```',
         'http-request 규칙을 어떤 순서로 보는지, 그리고 돌려보내기를 만난 뒤 다음 규칙을 더 보는지 생각해 보세요.',
         ['301 과 함께 https://www.shop.test/.env 로 돌려보낸다',
          '403 을 준다. deny 는 적힌 자리와 상관없이 redirect 보다 먼저 본다',
          '403 을 준다. 두 규칙에 모두 맞으면 더 엄격한 deny 를 고른다',
          'shop backend 로 보낸다. 두 규칙이 부딪치면 둘 다 건너뛴다'], 0,
         '`http-request` 규칙은 **적힌 순서대로** 보고, redirect·deny 처럼 요청을 끝내는 동작을 만나면 그 뒤 규칙은 보지 않습니다. 여기서는 redirect 가 먼저라 301 로 '
         '`https://www.shop.test/.env` 를 알려 줍니다. 손님은 그 주소로 다시 와서야 막히므로, 옛 도메인에서도 숨은 파일을 바로 막으려면 deny 를 redirect 보다 위에 적습니다. '
         '규칙끼리 "더 엄격한 것"을 고르거나 부딪치면 건너뛰는 일은 없습니다.')

# ---------- 8 fill: 이름 없는 defaults 가 둘일 때(6번의 from 풀이와 겹치지 않게, 새 defaults 가 앞의 값을 지우는지를 묻는다)
b.fill('이름 없는 defaults 가 둘일 때 물려받는 값',
       'HAProxy 2.4 설정 파일이 아래 순서로 적혀 있습니다. `listen db` 가 실제로 쓰는 값을 생각하며 빈칸을 채우세요.\n\n'
       '```\ndefaults\n    mode http\n    timeout connect 1s\n    timeout client 10s\n    timeout server 2s\n\n'
       'frontend web\n    bind *:8080\n    default_backend app\n\nbackend app\n    server s1 10.0.0.5:8080\n\n'
       'defaults\n    mode tcp\n    timeout server 1h\n\n'
       'listen db\n    bind *:13306\n    server db1 10.0.0.9:3306\n```',
       '구역은 자기보다 위에 있는 가장 가까운 defaults 를 물려받습니다. 그 defaults 가 앞의 defaults 와 합쳐지는지 생각해 보세요.',
       '`listen db` 는 mode {0} 와 timeout server {1} 로 동작하고, 첫 defaults 에만 적힌 `timeout client 10s` 는 {2}.',
       ['tcp', 'http', '1h', '2s', '물려받지 못한다(새 defaults 가 앞의 값을 모두 지운다)', '그대로 물려받는다(빠진 값은 앞 defaults 에서 채운다)'], [0, 2, 4],
       '`listen db` 는 바로 위의 두 번째 defaults 를 물려받아 mode tcp, timeout server 1h 입니다. defaults 는 앞의 defaults 에 덧붙는 것이 아니라 **새로 시작**하므로 '
       '첫 defaults 의 timeout connect·client 는 db 에 오지 않습니다. 그래서 `haproxy -c` 가 db 에 "missing timeouts" 경고를 내고, 손님 쪽 시간 제한이 없는 연결이 끝없이 남을 수 있습니다. '
       '두 번째 defaults 에도 필요한 시간 제한을 모두 다시 적어야 합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 포트가 붙어도 맞게 콜론 앞만 떼어 비교하고, /api/ 는 읽기(GET)와 쓰기로 나눈다.
# 위에서부터 처음 맞는 줄을 쓰므로 admin 을 맨 위에 둔다
```edit /srv/haproxy/haproxy.cfg
     bind *:8080
-    use_backend admin if { hdr(host) -i admin.shop }
+    acl is_admin req.hdr(host),field(1,:) -i admin.shop
+    acl is_api path_beg /api/
+    use_backend admin if is_admin
+    use_backend api_read if is_api METH_GET
+    use_backend api_write if is_api
     default_backend web
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
sleep 1; for m in GET POST DELETE; do curl -s -D - -o /dev/null -X $m -H 'Host: shop' localhost:8080/api/items | grep -i x-server; done
curl -s -I -H 'Host: shop' localhost:8080/api/items | grep -i x-server    # HEAD 는 -I (-X HEAD 는 본문을 기다려 멈춘다)
curl -s -D - -o /dev/null -H 'Host: Admin.Shop:8080' localhost:8080/api/items | grep -i x-server    # a1

# hdr(host) 는 'admin.shop:8080' 전체와 비교하므로 포트가 붙으면 안 맞는다. field(1,:) 로 콜론 앞만 떼거나 hdr_dom 을 쓴다
# METH_GET 은 GET 과 HEAD 를 함께 뜻한다. use_backend 는 위에서부터 처음 맞는 줄을 쓰므로 admin 줄을 api 줄보다 먼저 둔다''',
    2: '''# 막는 규칙 둘을 먼저, 옛 도메인을 돌려보내는 규칙을 나중에 적는다. prefix 는 경로와 ? 뒤를 그대로 붙여 준다.
# is_admin 은 두 줄 가운데 하나만 맞아도 참이다. path_beg /admin 하나로 쓰면 /administrator 까지 막힌다
```edit /srv/haproxy/haproxy.cfg
     bind *:8080
+    acl office src 127.0.1.0/24
+    http-request deny if { path_beg /. }
+    acl is_admin path /admin
+    acl is_admin path_beg /admin/
+    http-request deny if is_admin !office
+    http-request redirect prefix https://www.shop.test code 301 if { req.hdr(host),field(1,:) -i old-shop.test }
     default_backend shop
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
sleep 1; curl -s -o /dev/null -w '%{http_code} %{redirect_url}\\n' -H 'Host: old-shop.test:8080' 'localhost:8080/item/7?color=red'
curl -s -o /dev/null -w '%{http_code}\\n' -H 'Host: old-shop.test' localhost:8080/.env    # 403

# redirect prefix 는 앞부분만 바꾸고 원래 경로와 질의 문자열을 그대로 붙인다(location 은 주소 전체를 바꿔 경로를 잃는다)
# 막는 규칙을 돌려보내기보다 먼저 적어야 옛 도메인으로 온 /.env 도 403 이 된다. deny 는 따로 정하지 않으면 403 을 준다''',
    3: '''# 연결은 1초, 손님은 3초만 기다린다
```edit /srv/haproxy/haproxy.cfg
     mode http
-    timeout connect 5s
-    timeout client 30s
+    timeout connect 1s
+    timeout client 3s
     timeout server 1s
```

# 보고서는 원래 오래 걸린다. 이 backend 만 서버를 5초까지 기다린다
```edit /srv/haproxy/haproxy.cfg
 backend report
+    timeout server 5s
     server r1 127.0.0.1:9103
```

# 연결이 안 되는 서버는 포기하고 다른 서버로 보낸다
```edit /srv/haproxy/haproxy.cfg
 backend app
+    option redispatch
     server dead 127.0.0.1:9109
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
sleep 1; for u in /report /api/slow / / /; do curl -s -o /dev/null -w "$u %{http_code} %{time_total}\\n" localhost:8080$u; done

# 손님 쪽 시간 제한(client)은 요청을 다 받은 뒤 서버를 기다리는 동안에는 걸리지 않아, 3초로 줄여도 2초 보고서는 끝난다
# 연결이 안 맺히면 retries 만큼 같은 서버로 다시 시도한다. connect 를 줄이고 option redispatch 를 켜야 다른 서버로 넘어간다''',
    4: '''# 여기 두면 정적 파일까지 셋씩만 받는다. 지운다
```edit /srv/haproxy/haproxy.cfg
     bind *:8080
-    maxconn 3
     use_backend api if { path_beg /api }
```

# 견디지 못하는 것은 API 서버다. 그 서버 줄에 둔다
```edit /srv/haproxy/haproxy.cfg
 backend api
-    server a1 127.0.0.1:9101
+    server a1 127.0.0.1:9101 maxconn 3
 
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
sleep 1; curl -s 127.0.0.1:9101/_reset >/dev/null; for i in $(seq 12); do curl -s -o /dev/null -w '%{http_code}\\n' localhost:8080/api/order & done; sleep 0.2; curl -s -o /dev/null -w 'static %{time_total}\\n' localhost:8080/static/a.css; wait; curl -s 127.0.0.1:9101/_max    # 3

# frontend maxconn 을 넘친 연결은 accept 되지 않아 정적 파일 요청도 같이 기다린다
# server 의 maxconn 을 넘친 요청은 HAProxy 의 줄(queue)에서 timeout queue(없으면 timeout connect)까지 기다리다 자리가 나면 간다''',
    6: '''# 구역은 바로 위에 있는 defaults 를 물려받는다. 웹용 defaults 에 이름을 붙이고
```edit /srv/haproxy/haproxy.cfg
-defaults
+defaults web
     mode http
```

# API 가 그 이름의 defaults 를 물려받게 한다
```edit /srv/haproxy/haproxy.cfg
 # ---- 지난주 붙인 API (mode 가 맞지 않는다는 오류가 나서 mode http 를 적었다)
-backend api
+backend api from web
     mode http
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
sleep 2; for i in 1 2 3 4; do curl -s localhost:8080/api/items; done    # 모두 a1
curl -s -o /dev/null -w '%{http_code} %{time_total}\\n' localhost:8080/api/hang    # 504 2.0

# 구역은 위에 있는 가장 가까운 defaults(여기서는 DB 용 tcp)를 물려받아 httpchk·default-server check·timeout server 2s 가 빠졌다
# 첫 defaults 에 이름(web)을 붙이고 'backend api from web' 으로 골라 물려받게 했다(2.4 부터). backend api 를 DB 쪽 defaults 위로 옮겨도 된다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    5: dict(file='/srv/lab/reload.sh', runs=['/srv/lab/reload.sh; echo rc=$?', 'ps -eo pid,stat,args | grep [h]aproxy', "cp /srv/haproxy/haproxy.cfg /root/good.cfg; sed -i '/^global$/a\\    chroot /var/empty/nothere' /srv/haproxy/haproxy.cfg; /srv/lab/reload.sh; echo rc=$?; curl -s localhost:8080/; cp /root/good.cfg /srv/haproxy/haproxy.cfg    # rc=1 이고 8080 은 계속 답한다"], desc=[('`/srv/lab/reload.sh` 를 다시 써서', '그때의 스크립트는 `haproxy -D -f 설정 -p pid파일 -sf 옛PID` 한 줄이었습니다. 새로 쓰던 `/srv/lab/reload.sh` 를 마저 채워서')], code=r'''
#!/bin/sh
# 설정을 다시 읽힌다: 검사 → 새 프로세스를 옛것 옆에 띄움 → 살아 있으면 그때만 옛 프로세스를 물러나게 함
C=/srv/haproxy/haproxy.cfg

# 그 번호가 지금 살아 있는 HAProxy 면 참이다 (Z 는 이미 끝난 프로세스)
alive() {
    [ "$(cat "/proc/$1/comm" 2>/dev/null)" = haproxy ] && ! grep -q '^State:.*Z' "/proc/$1/status"
}

#[ 설정 검사(haproxy -c -q -f)가 실패하면 여기서 1 로 끝낸다
#> 검사에 걸리면 아무것도 건드리지 않고 끝낸다
haproxy -c -q -f $C || exit 1
#]

old=$(cat /run/haproxy.pid)
rm -f /run/haproxy.new.pid
#[ 새 프로세스를 띄운다. 옛것을 건드리지 않게 -sf 없이, 번호는 /run/haproxy.new.pid 에 따로 적게 한다
#> -sf 를 주면 새 프로세스가 죽어도 옛 프로세스는 이미 물러난다. 옛것을 둔 채 옆에 띄운다
haproxy -D -f $C -p /run/haproxy.new.pid
#]
sleep 1
new=$(cat /run/haproxy.new.pid 2>/dev/null)

if alive "$new"; then
    #[ 새 pid 파일을 /run/haproxy.pid 자리로 옮기고, 옛 프로세스에 -sf 가 보내는 것과 같은 신호(USR1)를 보낸다
    #> 새 프로세스가 살아 있다. 이제 옛 프로세스에 "받던 요청만 마치고 끝내라"(USR1)고 한다
    mv /run/haproxy.new.pid /run/haproxy.pid
    kill -USR1 $old
    #]
    echo "새 프로세스 $new 로 바뀌었다"
    exit 0
fi
echo "새 프로세스가 뜨지 못했다. 옛 프로세스가 그대로 답한다" >&2
exit 1
'''),
})

if __name__ == '__main__':
    preview(b)
