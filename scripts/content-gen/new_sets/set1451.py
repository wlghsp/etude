import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1451: 로드밸런서 단원 143(장애 대응) 실습 — 1226 뒤에 둔다. 실습 6개 + 객관식 1 + 빈칸 1.
# 근거: 단원 143 에는 98(상황집)과 1226(장애 손연습) 두 세트뿐이다(2026-12-17 조정자 배정: 진짜 HAProxy 장애 손연습 하나 더).
# 샌드박스 linux(etude-linux): 진짜 haproxy 2.4 를 띄운다. 뒤 서버는 python3 작은 HTTP 서버, 로그는 python3 UDP 수신기가 /var/log/haproxy.log 에 쌓는다(syslog 없음).
#   관리 소켓은 socat 이 없어 `nc -U`. 학습자는 root. 기준값은 /var/tmp/.lab* (위협 모델 안). 채점은 dash. 공통 도우미는 set1225.py 방식을 이 파일 안에 둔다.
# 비교한 세트: 98(503 포트 오타·stats 로 DOWN·백엔드 이름 오타·bind 충돌로 포트 바꾸기·-sf 서버 추가, 퀴즈: 502/503/504·cannot bind·L7 404),
#   1226(헬스체크 Host·규칙 순서·리다이렉트 루프·ssl ca-file·큰 쿠키 400, 퀴즈: SC 뜻·observe layer7), 1025(쿠키·redispatch·느린 서버 2초·maxconn 1+timeout queue 상한 정하기·source),
#   1002:5(timeout server 늘려 504 고치기), 72:8(backup 서버 하나 두기), 84(로그 타이밍 퀴즈·로그 켜기), 1112:3(대기열 우선순위), 1223:5(샘플 로그로 되돌릴지 판정), 788(앱 쪽 타임아웃).
# 새 각도: 진짜 로그의 종료 상태(SC·sH·sQ)로 같은 503 의 원인 가르기, 너무 빡빡한 maxconn·timeout queue 를 서버 한계에 맞게 풀기,
#   backup 이 하나만 불타는 것(option allbackups), haproxy -c 는 통과하는데 안 뜨는 설정(소켓 폴더·chroot·없는 주소, -D 가 0 으로 끝나는 함정),
#   다시 읽을 때마다 옛 프로세스가 쌓이는 것(hard-stop-after), 이름을 못 풀어 안 뜨는 HAProxy(init-addr).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

C = "/srv/haproxy/haproxy.cfg"
SOCK = "/run/haproxy.sock"
LOG = "/var/log/haproxy.log"

APP_PY = r'''# 실습용 작은 HTTP 서버: python3 app.py 포트 이름 [delay=초] [limit=동시처리한도]
#   /health 는 바로 ok. 그 밖의 경로는 delay 초 뒤 본문이 서버 이름이다
#   limit 를 주면 동시에 처리 중인 요청이 그보다 많을 때 500(overloaded). /_max 는 지금까지 본 최대 동시 처리 수, /_reset 은 그 값을 0 으로
import sys, time, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
port, name = int(sys.argv[1]), sys.argv[2]
opt = dict(a.split('=', 1) for a in sys.argv[3:])
delay, limit = float(opt.get('delay', 0)), int(opt.get('limit', 0))
lock, cur, top = threading.Lock(), [0], [0]
class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): pass
    def reply(self, code, out):
        b = out.encode()
        self.send_response(code)
        self.send_header('Content-Type', 'text/plain')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)
    def do_GET(self):
        if self.path == '/health':
            return self.reply(200, 'ok\n')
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
            time.sleep(delay)
        # 응답을 보내기 전에 줄인다(응답을 받은 HAProxy 가 곧바로 다음 요청을 보내므로)
        with lock:
            cur[0] -= 1
        self.reply(500, 'overloaded\n') if over else self.reply(200, name + '\n')
ThreadingHTTPServer.daemon_threads = True
ThreadingHTTPServer(('127.0.0.1', port), H).serve_forever()
'''

LOGD_PY = r'''# syslog 대신: UDP 5140 으로 온 HAProxy 로그를 /var/log/haproxy.log 에 한 줄씩 쌓는다
import socket
s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
s.bind(('127.0.0.1', 5140))
f = open('/var/log/haproxy.log', 'a', buffering=1)
while True:
    d, _ = s.recvfrom(65535)
    f.write(d.decode(errors='replace').rstrip('\n') + '\n')
'''

HOLD_PY = r'''# 오래 붙어 있는 연결을 받는 TCP 서버(실시간 알림 흉내): 손님이 끊을 때까지 붙잡고 있는다
import socketserver
class H(socketserver.BaseRequestHandler):
    def handle(self):
        while self.request.recv(100):
            pass
socketserver.ThreadingTCPServer.allow_reuse_address = True
socketserver.ThreadingTCPServer.daemon_threads = True
socketserver.ThreadingTCPServer(('127.0.0.1', 9201), H).serve_forever()
'''

COMMON = r'''umask 022; pkill -x haproxy 2>/dev/null; pkill -f '^python3 /srv/lab/' 2>/dev/null; pkill -x nc 2>/dev/null; sleep 0.3
rm -rf /srv/haproxy /srv/lab /tmp/*.txt /var/tmp/.lab* /run/haproxy.pid /run/haproxy /var/lib/haproxy-jail /var/log/haproxy*.log; mkdir -p /srv/haproxy /srv/lab
waitport() { i=0; while ! nc -z 127.0.0.1 $1 2>/dev/null && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done; }
app() { (setsid python3 /srv/lab/app.py "$@" </dev/null >/dev/null 2>&1 &); waitport $1; }
S() { echo "$1" | nc -U -w1 /run/haproxy.sock; }
'''

def setup(body, cfg, post='', start=True):
    # 공통 정리가 /srv/lab 을 지우므로 도우미 스크립트는 정리 뒤에 쓴다
    run = f'\nhaproxy -D -f {C} -p /run/haproxy.pid; sleep 1.5\n' if start else '\n'
    script = (COMMON + put('/srv/lab/app.py', APP_PY) + '\n' + put('/srv/lab/logd.py', LOGD_PY) + '\n' + put('/srv/lab/hold.py', HOLD_PY) + '\n'
              + body + '\n' + put(C, cfg) + run + post + '\n')
    return put('/tmp/.lab_c.sh', script) + '; sh /tmp/.lab_c.sh; rc=$?; rm -f /tmp/.lab_c.sh; exit $rc'

LOGD = "(setsid python3 /srv/lab/logd.py </dev/null >/dev/null 2>&1 &); sleep 0.3"
HEAD = (f"global\n    stats socket {SOCK} mode 600 level admin\n\n"
        "defaults\n    mode http\n    timeout connect 1s\n    timeout client 10s\n    timeout server 10s\n\n")
LOGHEAD = (f"global\n    stats socket {SOCK} mode 600 level admin\n    log 127.0.0.1:5140 local0\n\n"
           "defaults\n    mode http\n    log global\n    option httplog\n    timeout connect 1s\n    timeout client 10s\n")

SDEF = f'S() {{ echo "$1" | nc -U -w1 {SOCK}; }}; '
VALID = f'haproxy -c -q -f {C}'
RELOAD = f"haproxy -c -f {C} && haproxy -D -f {C} -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)"
# pidfile 의 프로세스가 살아 있는 haproxy 인가(좀비 제외)
ALIVE = ('p=$(cat /run/haproxy.pid 2>/dev/null) && [ -n "$p" ] && [ "$(cat /proc/$p/comm 2>/dev/null)" = haproxy ] && ! awk \'{exit $3!="Z"}\' /proc/$p/stat')
# 살아 있는 haproxy 프로세스 수
NPROC = "$(ps -eo stat=,comm= | awk '$2==\"haproxy\" && $1!~/^Z/' | wc -l)"
def names(n, url='localhost:8080/'):
    return f'$(for i in $(seq {n}); do curl -s --max-time 3 {url}; done | sort -u | tr "\\n" " ")'

b = SetBuilder(1451, 'HAProxy 장애 손연습 2: 로그 종료 상태로 원인 가르기, 줄에서 기다리다 503, backup 하나만 불탈 때, 검사는 통과하는데 안 뜰 때, 쌓이는 옛 프로세스, 이름을 못 풀 때',
               '진짜 HAProxy 에 실제로 겪는 장애를 심어 두었습니다. 로그의 종료 상태 글자로 같은 503 의 원인을 가르고, 너무 빡빡한 연결 상한을 풀고, 대기 서버를 고루 쓰게 하고, '
               '설정 검사는 통과하는데 뜨지 않는 HAProxy 를 살리고, 다시 읽을 때마다 쌓이는 옛 프로세스를 정리하고, 이름을 못 풀어 멈춘 시작을 고칩니다.',
               'linux', '로드밸런서', 143, 100, '🧯',
               [{"title": "HAProxy 2.4 설정 설명서: 세션 종료 상태(termination state)", "url": "https://docs.haproxy.org/2.4/configuration.html#8.5"},
                {"title": "HAProxy 2.4 설정 설명서: option allbackups", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-option%20allbackups"},
                {"title": "HAProxy 2.4 설정 설명서: hard-stop-after", "url": "https://docs.haproxy.org/2.4/configuration.html#3.1-hard-stop-after"},
                {"title": "HAProxy 2.4 설정 설명서: init-addr", "url": "https://docs.haproxy.org/2.4/configuration.html#5.2-init-addr"}], 1451)
b.use_case = '같은 503 이라도 원인이 다를 때 로그로 가르고, 검사는 통과하는데 HAProxy 가 안 뜨거나 다시 읽을 때마다 프로세스가 쌓이는 장애를 직접 고칠 수 있어요.'

# ---------- 1 로그 종료 상태
TRAFFIC = r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d " "); case $((r % 6)) in
0) a=pay; q=search; s=report;; 1) a=pay; q=report; s=search;; 2) a=search; q=pay; s=report;;
3) a=search; q=report; s=pay;; 4) a=report; q=pay; s=search;; *) a=report; q=search; s=pay;; esac
CFG=/srv/haproxy/haproxy.cfg
sed -i "s/@$a@/127.0.0.1:9199/; s/@$q@/127.0.0.1:9102 maxconn 1/; s/@$s@/127.0.0.1:9103/" $CFG
printf "%s SC\n%s sQ\n%s sH\n" $a $q $s | sort > /var/tmp/.lab_causes
'''
GEN = r'''pids=""
for i in 1 2 3 4; do curl -s -o /dev/null localhost:8080/ & pids="$pids $!"; done
for i in 1 2; do curl -s -o /dev/null localhost:8080/$a/api/$i & pids="$pids $!"; done
for i in 1 2; do curl -s -o /dev/null localhost:8080/$s/api/$i & pids="$pids $!"; done
for i in 1 2 3 4; do curl -s -o /dev/null localhost:8080/$q/api/$((i+2)) & pids="$pids $!"; done
for p in $pids; do wait $p; done; sleep 0.5
'''
b.nt('같은 503 인데 원인이 다르다: 로그의 종료 상태로 가르기',
     f'백엔드 세 곳(`pay`·`search`·`report`, 경로 `/pay/...`·`/search/...`·`/report/...`)이 오류를 냅니다. 둘은 **503**, 하나는 **504** 인데, 503 둘의 원인은 서로 다릅니다.\n\n'
     f'HAProxy 는 요청마다 로그(`option httplog`)를 `{LOG}` 에 남깁니다. 한 줄은 이렇게 생겼습니다.\n\n'
     '```\n... web shop/s1 0/0/1/12/15 200 512 - - ---- 4/4/1/1/0 0/0 "GET /shop/cart HTTP/1.1"\n```\n\n'
     '상태 코드(`200`)와 바이트 수 뒤, `- -` 다음의 네 글자가 **종료 상태**입니다. 첫 글자는 세션을 끝낸 쪽(C 손님, S 서버, s 서버 쪽 시간 초과, P 프록시 등), 둘째 글자는 그때 있던 단계(Q 대기열, C 연결, H 응답 헤더, D 데이터 등)입니다.\n\n'
     '로그를 읽고 세 백엔드 각각의 오류 줄에 찍힌 종료 상태 **앞 두 글자**를 `/tmp/causes.txt` 에 한 줄에 하나씩 `백엔드 두글자` 로 쓰세요(예: `pay PR`). 대소문자를 그대로 씁니다.',
     'httplog 한 줄을 공백으로 나눠 `백엔드/서버`, 상태 코드, 종료 상태가 각각 몇 번째 칸인지 세어 보세요(`awk \'{print $8}\'` 처럼 하나씩 찍어 봅니다). '
     '정상으로 끝난 요청은 `----` 이고, 서버를 고르지 못한 줄은 서버 자리에 `<NOSRV>` 가 찍힙니다.',
     f"grep -v ' 200 ' {LOG} | tail -n 20\n"
     f"awk '$10 ~ /^50[34]$/ {{split($8, bs, \"/\"); print bs[1], substr($14, 1, 2)}}' {LOG} | sort -u > /tmp/causes.txt\n"
     "cat /tmp/causes.txt\n\n"
     "# SC: 서버가 연결을 거절(포트에 아무도 없음) / sQ: 서버 동시 연결 상한(maxconn)에 걸려 줄에서 기다리다 timeout queue / sH: 응답 헤더를 기다리다 timeout server(504)\n"
     "# 손님에게는 같은 503 이라도 SC 는 서버를 살리고, sQ 는 서버 상한·대기 시간을 본다. 원인마다 손볼 곳이 다르다",
     setup('app 9102 q delay=1.5; app 9103 s delay=4\n' + LOGD,
           LOGHEAD + "    timeout server 2s\n    timeout queue 1s\n\n"
           "frontend web\n    bind *:8080\n    use_backend pay if { path_beg /pay/ }\n    use_backend search if { path_beg /search/ }\n"
           "    use_backend report if { path_beg /report/ }\n    default_backend web\n\n"
           "backend web\n    server w1 127.0.0.1:9101\n\nbackend pay\n    server p1 @pay@\n\nbackend search\n    server f1 @search@\n\nbackend report\n    server r1 @report@\n",
           start=False,
           post='app 9101 w1\n' + TRAFFIC + f'haproxy -D -f {C} -p /run/haproxy.pid; sleep 1\n' + GEN),
     [chk('/tmp/causes.txt 가 백엔드마다 한 줄이다',
          '[ "$(grep -vE "^[[:space:]]*$" /tmp/causes.txt | awk \'{print $1}\' | sort -u | grep -cE "^(pay|search|report)$")" = 3 ] && [ "$(grep -cvE "^[[:space:]]*$" /tmp/causes.txt)" = 3 ]'),
      chk('백엔드마다 적은 종료 상태가 로그와 맞다',
          '[ -s /var/tmp/.lab_causes ] && [ "$(grep -vE "^[[:space:]]*$" /tmp/causes.txt | awk \'{print $1, $2}\' | sort)" = "$(cat /var/tmp/.lab_causes)" ]')])

# ---------- 2 너무 빡빡한 maxconn·timeout queue
BURST = ('pids=""; : > /tmp/.lab_codes; for i in $(seq {n}); do curl -s --max-time 9 -o /dev/null -w "%{{http_code}}\\n" localhost:8080/work >> /tmp/.lab_codes & pids="$pids $!"; done; '
         'for p in $pids; do wait $p; done; ')
b.nt('몰릴 때마다 503: 줄에서 기다리다 끝나는 요청 살리기',
     f'점심때 요청이 몰리면 손님 일부가 바로 503 을 받습니다. 로그(`{LOG}`)를 보면 503 줄의 종료 상태가 `sQ--` 이고, 시간 칸의 둘째 값(줄에서 기다린 밀리초)이 약 1000 입니다. '
     '`curl` 로 `/work` 를 동시에 여러 개 보내면 재현됩니다(요청 하나는 서버에서 약 0.5초 걸립니다).\n\n'
     '앱 팀에 물어보니 서버 s1 은 **동시에 4개까지** 문제없이 처리하고, 5개부터는 오류(500)를 냅니다. 손님은 **5초까지는** 기다려도 괜찮다고 합니다.\n\n'
     f'`{C}` 를 고쳐 다시 읽히세요. 동시에 20개가 몰려도 모두 200 이어야 하고, s1 에는 한 번에 4개를 넘게 보내면 안 됩니다. 다시 읽기: `{RELOAD}`',
     '서버 줄의 `maxconn` 은 그 서버에 동시에 보내는 요청 수 상한이고, 넘치는 요청은 HAProxy 대기열에서 기다립니다. 줄에서 기다리는 최대 시간은 `timeout queue` 입니다. '
     '동시에 20개, 한 번에 4개씩, 한 개 0.5초면 마지막 요청은 얼마나 기다릴지 셈해 보세요.',
     f"grep ' sQ-- ' {LOG} | head -3\n"
     f"sed -i 's/^    server s1 127.0.0.1:9101 maxconn 1 /    server s1 127.0.0.1:9101 maxconn 4 /; s/^    timeout queue 1s$/    timeout queue 5s/' {C}\n"
     f"grep -E 'maxconn|timeout queue' {C}\n{RELOAD}\n"
     "for i in $(seq 20); do curl -s -o /dev/null -w '%{http_code}\\n' localhost:8080/work & done; sleep 4\n\n"
     "# maxconn 을 아예 지우면 몰린 요청이 한꺼번에 서버로 가 500 이 난다. 서버가 견디는 수만큼만 열고 나머지는 HAProxy 줄에서 기다리게 한다\n"
     "# timeout queue 를 정하지 않으면 timeout connect 값(여기서는 1초)을 쓴다. 줄 길이 × 처리 시간 ÷ 상한으로 기다릴 시간을 어림한다",
     setup('app 9101 s1 delay=0.5 limit=4\n' + LOGD,
           LOGHEAD + "    timeout server 10s\n    timeout queue 1s\n\n"
           "frontend web\n    bind *:8080\n    default_backend app\n\n"
           "backend app\n    option httpchk GET /health\n    server s1 127.0.0.1:9101 maxconn 1 check inter 1s\n",
           post=BURST.format(n=8) + 'rm -f /tmp/.lab_codes'),
     [chk('동시에 20개가 몰려도 모두 200 이다',
          'curl -s --max-time 3 127.0.0.1:9101/_reset >/dev/null; ' + BURST.format(n=20) + 'n=$(grep -cx 200 /tmp/.lab_codes); rm -f /tmp/.lab_codes; [ "$n" = 20 ]'),
      chk('서버에는 한 번에 4개까지만 가고, 4개까지는 쓴다',
          'curl -s --max-time 3 127.0.0.1:9101/_reset >/dev/null; ' + BURST.format(n=12) + 'rm -f /tmp/.lab_codes; [ "$(curl -s --max-time 3 127.0.0.1:9101/_max)" = 4 ]'),
      chk('설정이 올바르다', VALID)])

# ---------- 3 allbackups
b.nt('주 서버가 모두 내려가자 backup 하나만 불탄다',
     f'`{C}` 의 backend app 에는 주 서버 p1·p2 와, 주 서버가 모두 빠졌을 때 받는 대기 서버 b1·b2(`backup`)가 있습니다. '
     '오늘 주 서버 두 대가 모두 점검에 들어가자 **b1 하나에 손님이 몰려** 느려졌고, b2 는 놀고 있습니다.\n\n'
     '설정을 고쳐 다시 읽히세요.\n\n'
     '- 주 서버가 모두 빠지면 b1·b2 **둘 다** 손님을 나눠 받는다.\n'
     '- 주 서버가 하나라도 돌아오면 backup 은 다시 손님을 받지 않는다(b1·b2 를 주 서버로 바꾸면 안 됩니다).\n\n'
     f'서버 상태: `echo "show stat" | nc -U {SOCK} | cut -d, -f2,18,20,21`(이름·상태·주 서버 여부·backup 여부). 다시 읽기: `{RELOAD}`',
     'HAProxy 는 기본으로 주 서버가 모두 빠지면 **첫 번째** backup 서버 하나만 씁니다. backend 에 넣는 옵션 하나로 모든 backup 을 함께 쓰게 할 수 있습니다.',
     f"sed -i 's/^    balance roundrobin$/&\\n    option allbackups/' {C}\n{RELOAD}\nsleep 1\n"
     "for i in 1 2 3 4; do curl -s localhost:8080/; done    # b1 b2 b1 b2\n\n"
     "# backup 이 여럿인데 allbackups 가 없으면 첫 backup 만 받는다. backup 들을 주 서버와 같은 크기로 두지 않았다면 이 상황에서 하나가 먼저 무너진다\n"
     "# backup 서버에도 check 를 켜 둬야 죽은 backup 으로 보내지 않는다",
     setup('app 9111 b1; app 9112 b2',
           HEAD + "frontend web\n    bind *:8080\n    default_backend app\n\n"
           "backend app\n    balance roundrobin\n    option httpchk GET /health\n    default-server check inter 500ms fall 2 rise 2\n"
           "    server p1 127.0.0.1:9101\n    server p2 127.0.0.1:9102\n    server b1 127.0.0.1:9111 backup\n    server b2 127.0.0.1:9112 backup\n"),
     [chk('주 서버가 모두 빠지면 backup 두 대가 함께 받는다',
          SDEF + 'k=0; while [ "$(S "show stat" | grep -cE "^app,p[12],.*,DOWN,")" != 2 ] && [ $k -lt 30 ]; do k=$((k+1)); sleep 0.2; done; '
          f'r={names(8)}; [ "$r" = "b1 b2 " ]'),
      chk('주 서버가 돌아오면 backup 은 받지 않는다',
          SDEF + '(setsid python3 /srv/lab/app.py 9101 p1 </dev/null >/dev/null 2>&1 & echo $! > /var/tmp/.lab_p1); k=0; '
          'while ! S "show stat" | grep -q "^app,p1,.*,UP," && [ $k -lt 40 ]; do k=$((k+1)); sleep 0.2; done; '
          f'r={names(6)}; kill $(cat /var/tmp/.lab_p1) 2>/dev/null; '
          'k=0; while ! S "show stat" | grep -q "^app,p1,.*,DOWN," && [ $k -lt 30 ]; do k=$((k+1)); sleep 0.2; done; [ "$r" = "p1 " ]'),
      chk('backup 구성이 그대로이고 설정이 올바르다',
          VALID + f' && [ "$(grep -Ec "^ *server b[12] 127\\.0\\.0\\.1:911[12] .*backup" {C})" = 2 ]')])

# ---------- 4 검사는 통과하는데 안 뜬다
CFG4 = ("global\n    stats socket /run/haproxy/admin.sock mode 600 level admin\n    chroot /var/lib/haproxy-jail\n\n"
        "defaults\n    mode http\n    timeout connect 1s\n    timeout client 10s\n    timeout server 10s\n\n"
        "frontend web\n    bind 192.0.2.10:8080\n    default_backend app\n\nbackend app\n    server s1 127.0.0.1:9101 check\n")
b.nt('설정 검사는 통과하는데 HAProxy 가 뜨지 않는다',
     f'HAProxy 를 새 장비로 옮겼습니다. 옛 장비의 `{C}` 를 그대로 가져왔고 `haproxy -c -f {C}` 는 `Configuration file is valid` 입니다. '
     f'그런데 `haproxy -D -f {C} -p /run/haproxy.pid` 를 해도 HAProxy 가 떠 있지 않습니다.\n\n'
     '원인을 모두 찾아 고치고 HAProxy 를 띄우세요.\n\n'
     '- 새 장비는 **모든 주소의 8080** 에서 손님을 받는다(`curl localhost:8080/` 이 `s1`).\n'
     '- 감시 도구가 관리 소켓 `/run/haproxy/admin.sock` 를 쓰므로 **소켓 경로는 그대로** 둔다.\n'
     '- 보안 기준에 따라 HAProxy 는 `/var/lib/haproxy-jail` 에 **chroot 한 채로** 돈다(chroot 줄을 지우면 안 됩니다).',
     '`haproxy -c` 는 문법과 참조만 보고, 포트를 열거나 폴더를 쓰는 일은 실제로 띄울 때 합니다. 띄우는 명령의 ALERT 를 한 줄씩 읽으세요. '
     '하나를 고치면 다음 오류가 보일 수 있고, `-D` 는 띄우다 실패해도 종료 코드가 0 일 수 있어 `ps` 나 `curl` 로 확인합니다.',
     f"haproxy -D -f {C} -p /run/haproxy.pid    # cannot bind socket [192.0.2.10:8080], cannot bind UNIX socket [/run/haproxy/admin.sock]\n"
     f"sed -i 's/^    bind 192.0.2.10:8080$/    bind *:8080/' {C}\nmkdir -p /run/haproxy\n"
     f"haproxy -D -f {C} -p /run/haproxy.pid; sleep 0.5; ps -eo pid,stat,comm | grep haproxy    # Cannot chroot: 종료 코드는 0 인데 떠 있지 않다\n"
     f"mkdir -p /var/lib/haproxy-jail\nhaproxy -D -f {C} -p /run/haproxy.pid; sleep 0.5\n"
     "curl -s localhost:8080/\necho 'show info' | nc -U /run/haproxy/admin.sock | head -3\n\n"
     "# 192.0.2.10 은 옛 장비 주소라 새 장비에 없다(Cannot assign requested address). 소켓 폴더(/run 은 재부팅 때 비워진다)와 chroot 폴더는 HAProxy 가 만들지 않는다\n"
     "# 패키지 서비스는 이 폴더들을 만들어 둔다. 손으로 띄우거나 경로를 바꿨다면 시작 스크립트(systemd 의 RuntimeDirectory 등)에서 만들어 둔다",
     setup('app 9101 s1', CFG4, start=False, post=f'haproxy -D -f {C} -p /run/haproxy.pid >/dev/null 2>&1; sleep 0.3'),
     [chk('HAProxy 가 떠서 모든 주소의 8080 에서 답한다', ALIVE + f' && grep -Eq "^ *bind (\\*|0\\.0\\.0\\.0)?:8080( |$)" {C}' + ' && [ "$(curl -s --max-time 3 localhost:8080/)" = s1 ]'),
      chk('관리 소켓이 정해진 경로에서 답한다',
          f'grep -Eq "^ *stats socket /run/haproxy/admin.sock( |$)" {C} && echo "show info" | nc -U -w1 /run/haproxy/admin.sock | grep -q "^Name: HAProxy"'),
      chk('정해진 폴더에 chroot 한 채로 돈다',
          ALIVE + f' && grep -Eq "^ *chroot /var/lib/haproxy-jail/?$" {C} && [ "$(readlink /proc/$p/root)" = /var/lib/haproxy-jail ]')])

# ---------- 5 hard-stop-after
CFG5 = (HEAD + "frontend web\n    bind *:8080\n    default_backend app\n\nbackend app\n    server s1 127.0.0.1:9101\n\n"
        "# 실시간 알림: 손님 연결이 몇 시간씩 붙어 있다\nfrontend notify\n    mode tcp\n    bind *:8090\n    timeout client 1h\n    default_backend notify\n\n"
        "backend notify\n    mode tcp\n    timeout server 1h\n    server n1 127.0.0.1:9201\n")
HOLDC = "(sleep 3600 | nc 127.0.0.1 8090 >/dev/null 2>&1 &); sleep 0.3"
b.nt('다시 읽을 때마다 옛 HAProxy 프로세스가 쌓인다',
     f'`{C}` 의 `notify` 는 손님 연결이 몇 시간씩 붙어 있는 실시간 알림입니다. 설정을 고치고 `-sf` 로 다시 읽을 때마다 옛 프로세스가 **붙어 있는 연결이 끝날 때까지** 남아서, '
     '`ps -eo pid,etimes,args | grep [h]aproxy` 를 보면 HAProxy 가 여러 개 떠 있고 메모리가 계속 늘고 있습니다.\n\n'
     '1. 앞으로는 다시 읽은 뒤 옛 프로세스가 **늦어도 5초 안에** 끝나게(남은 연결은 끊겨도 됩니다) 설정을 고치고 다시 읽히세요.\n'
     '2. 지금 쌓여 있는 옛 프로세스들도 정리해 **HAProxy 가 하나만** 남게 하세요(남은 하나는 `/run/haproxy.pid` 의 프로세스이고 8080 에서 답해야 합니다).\n\n'
     f'다시 읽기: `{RELOAD}`',
     '옛 프로세스는 다시 읽기 신호를 받으면 새 연결을 받지 않고, 붙어 있는 연결이 다 끝나기를 기다립니다. global 에는 "다시 읽은 뒤 이 시간이 지나면 남은 연결을 끊고 끝낸다" 는 설정이 있습니다. '
     '이 설정은 그 설정을 읽고 뜬 프로세스에만 적용되니, 이미 떠 있는 옛 프로세스는 따로 끝내야 합니다.',
     f"ps -eo pid,etimes,args | grep [h]aproxy    # 3개\nsed -i 's/^global$/global\\n    hard-stop-after 5s/' {C}\n{RELOAD}\nsleep 0.5\n"
     "for p in $(pgrep -x haproxy); do [ \"$p\" = \"$(cat /run/haproxy.pid)\" ] || kill $p; done\nsleep 0.5; ps -eo pid,etimes,args | grep [h]aproxy    # 1개\n\n"
     "# kill(TERM) 은 그 프로세스의 남은 연결을 바로 끊는다. 다시 읽기 신호(-sf 가 보내는 USR1)는 연결이 끝나기를 기다린다\n"
     "# 오래 붙는 연결(웹소켓·TCP)이 있는 곳에서 hard-stop-after 가 없으면 다시 읽을 때마다 프로세스가 하나씩 남는다",
     setup("(setsid python3 /srv/lab/hold.py </dev/null >/dev/null 2>&1 &); waitport 9201; app 9101 s1", CFG5,
           post=f"{HOLDC}\nhaproxy -D -f {C} -p /run/haproxy.pid -sf $(cat /run/haproxy.pid); sleep 0.5\n{HOLDC}\n"
                f"haproxy -D -f {C} -p /run/haproxy.pid -sf $(cat /run/haproxy.pid); sleep 0.5\n{HOLDC}"),
     [chk('HAProxy 프로세스가 하나만 남아 8080 에서 답한다',
          ALIVE + f' && [ "{NPROC}" = 1 ] && [ "$(curl -s --max-time 3 localhost:8080/)" = s1 ]'),
      chk('다시 읽으면 옛 프로세스가 5초 안에 끝난다',
          ALIVE + f' && {{ {HOLDC}; }} && old=$p && haproxy -c -q -f {C} && haproxy -D -f {C} -p /run/haproxy.pid -sf $old && '
          'k=0; while [ -d /proc/$old ] && awk \'{exit $3=="Z"}\' /proc/$old/stat 2>/dev/null && [ $k -lt 40 ]; do k=$((k+1)); sleep 0.2; done; '
          f'[ $k -lt 40 ] && ' + ALIVE + f' && [ "{NPROC}" = 1 ]')])

# ---------- 6 init-addr
CFG6 = (HEAD + "frontend web\n    bind *:8080\n    default_backend app\n\n"
        "backend app\n    option httpchk GET /health\n    server s1 127.0.0.1:9101 check inter 1s\n    server s2 app2.internal:9102 check inter 1s\n")
b.nt('서버 이름 하나를 못 풀어 HAProxy 가 통째로 안 뜬다',
     f'장비를 다시 켰더니 HAProxy 가 뜨지 않습니다. `haproxy -D -f {C} -p /run/haproxy.pid` 의 오류는 이렇습니다.\n\n'
     "```\n[ALERT] parsing [/srv/haproxy/haproxy.cfg:16] : 'server s2' : could not resolve address 'app2.internal'.\n[ALERT] Failed to initialize server(s) addr.\n```\n\n"
     's2(`app2.internal`)는 새로 들일 서버인데 DNS 팀이 이름을 아직 등록하지 않았습니다. 그 사이 s1 만으로라도 서비스를 해야 합니다.\n\n'
     '- s2 줄은 **이름(`app2.internal:9102`) 그대로** 둔다(DNS 에 등록되면 그대로 쓰려고).\n'
     '- `/etc/hosts` 에 이름을 적어 우회하지 않는다.\n'
     '- 이름을 못 풀어도 HAProxy 가 떠서 s1 으로 손님을 보내게 설정을 고치고 띄운다.',
     'HAProxy 는 시작할 때 server 줄의 이름을 주소로 바꿉니다. server 줄(또는 `default-server`)에는 시작할 때 주소를 어떤 순서로 얻을지, 모두 실패하면 어떻게 할지 정하는 옵션이 있습니다. '
     f'뜬 뒤 `echo "show stat" | nc -U {SOCK} | cut -d, -f2,18` 로 s2 가 어떤 상태인지 보세요.',
     f"haproxy -c -f {C}    # could not resolve address 'app2.internal'\n"
     f"sed -i 's/^    server s2 app2.internal:9102 check inter 1s$/& init-addr last,libc,none/' {C}\n"
     f"haproxy -c -f {C} && haproxy -D -f {C} -p /run/haproxy.pid; sleep 1\n"
     f"echo 'show stat' | nc -U {SOCK} | cut -d, -f2,18    # s2 MAINT (resolution)\ncurl -s localhost:8080/\n\n"
     "# none 은 주소 없이 s2 를 점검(MAINT) 상태로 두고 뜬다. 뜬 뒤에 이름이 등록돼도 libc 로는 다시 풀지 않으니 resolvers 구역(DNS 서버)을 함께 두거나 다시 읽는다\n"
     "# 이름이 하나라도 안 풀리면 HAProxy 전체가 안 뜨는 것이 기본이다. 장비를 다시 켤 때 DNS 장애가 겹치면 모든 서비스가 멈춘다",
     setup('app 9101 s1', CFG6, start=False, post=f'haproxy -D -f {C} -p /run/haproxy.pid >/dev/null 2>&1; sleep 0.3'),
     [chk('HAProxy 가 떠서 s1 으로 손님을 보낸다', ALIVE + f' && r={names(4)} && [ "$r" = "s1 " ]'),
      chk('s2 는 이름 그대로 설정과 실행 중인 HAProxy 에 있다',
          SDEF + f'grep -Eq "^ *server s2 app2\\.internal:9102( |$)" {C} && S "show servers state app" | awk \'$4=="s2" && $18=="app2.internal"{{f=1}} END{{exit !f}}\''),
      chk('hosts 파일로 우회하지 않았고 설정 검사도 통과한다',
          f'! grep -q "app2\\.internal" /etc/hosts && {VALID}')])

b.choice('다시 읽기에서 새 프로세스가 포트를 못 열면',
         '운영 중인 HAProxy 를 `haproxy -D -f 새설정 -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)` 로 다시 읽었습니다. 그런데 새 설정에 더한 frontend 의 포트를 다른 프로그램이 이미 쓰고 있어 '
         '`cannot bind socket` 오류가 났습니다. 손님은 어떻게 될까요?',
         '`-sf` 로 뜨는 새 프로세스가 옛 프로세스에게 언제 "그만 받아라" 를 알리는지 생각해 보세요.',
         ['옛 프로세스가 옛 설정으로 계속 받고, 새 프로세스만 오류를 내고 끝난다',
          '옛 프로세스가 먼저 멈춰서, 포트 문제를 고쳐 다시 띄울 때까지 손님이 끊긴다',
          '새 프로세스가 쓸 수 있는 포트만 열고 떠서 옛 프로세스를 대신한다',
          '옛 프로세스와 새 프로세스가 둘 다 끝나 모든 frontend 가 내려간다'], 0,
         '새 프로세스는 포트를 모두 연 뒤에야 옛 프로세스에게 그만 받으라고 알립니다. 포트를 못 열면 옛 프로세스를 다시 받게 하고 자신은 끝나므로 서비스는 옛 설정 그대로 이어집니다. '
         '다만 고친 설정이 적용되지 않은 채라는 것을 놓치기 쉬우니, 다시 읽은 뒤에는 종료 코드와 `ps`(프로세스 시작 시각)를 확인합니다. 포트 충돌은 `haproxy -c` 로는 잡히지 않습니다.')

b.fill('서버가 왜 DOWN·UP 을 오갔는지 로그에 남기기',
       '서버가 가끔 DOWN 이 됐다가 돌아오는데, 요청 로그(httplog)에는 그 이유가 없습니다. 헬스체크 결과가 바뀔 때마다 이유(시간 초과, 연결 거절, 응답 코드 등)를 로그에 남기려면 빈칸에 무엇을 적을까요?',
       'backend 나 defaults 에 넣는 option 입니다. 헬스체크(health check)를 로그에 남긴다는 이름입니다.',
       'backend app\n    option httpchk GET /health\n    option {0}\n    server s1 192.0.2.11:8080 check',
       ['log-health-checks', 'httplog', 'dontlognull', 'logasap'], [0],
       '`option log-health-checks` 는 헬스체크 결과가 바뀔 때(실패 시작, DOWN, UP 등) 이유와 함께 로그를 남깁니다. '
       '`httplog` 는 요청 로그 형식, `dontlognull` 은 데이터 없이 끝난 연결을 로그에서 빼는 것, `logasap` 은 응답이 끝나기 전에 로그를 먼저 쓰는 것입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# 오류 줄만 본다. 백엔드 이름은 "pay/p1", "pay/<NOSRV>" 처럼 / 앞에, 종료 상태는 "- -" 바로 뒤에 있다
grep -v ' 200 ' /var/log/haproxy.log

# 백엔드마다 종료 상태의 앞 두 글자를 적는다
cat > /tmp/causes.txt <<'EOF'
pay sH
report sQ
search SC
EOF

# SC: 서버가 연결을 거절(포트에 아무도 없음) / sQ: 서버 동시 연결 상한(maxconn)에 걸려 줄에서 기다리다 timeout queue / sH: 응답 헤더를 기다리다 timeout server(504)
# 손님에게는 같은 503 이라도 SC 는 서버를 살리고, sQ 는 서버 상한·대기 시간을 본다. 원인마다 손볼 곳이 다르다''',
    2: '''# sQ 는 줄(Q)에서 기다리다 시간이 다 됐다는 뜻이다
grep ' sQ-- ' /var/log/haproxy.log | head -3

# 줄에서 1초만 기다리게 해 놓아 뒤에 선 요청이 503 을 받는다. 더 기다리게 한다
```edit /srv/haproxy/haproxy.cfg
     timeout server 10s
-    timeout queue 1s
+    timeout queue 5s
 
```

# 서버가 한 번에 견디는 수까지 올린다. 줄이 그만큼 빨리 준다
```edit /srv/haproxy/haproxy.cfg
     option httpchk GET /health
-    server s1 127.0.0.1:9101 maxconn 1 check inter 1s
+    server s1 127.0.0.1:9101 maxconn 4 check inter 1s
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
for i in $(seq 20); do curl -s -o /dev/null -w '%{http_code}\\n' localhost:8080/work & done; sleep 4

# maxconn 을 아예 지우면 몰린 요청이 한꺼번에 서버로 가 500 이 난다. 서버가 견디는 수만큼만 열고 나머지는 HAProxy 줄에서 기다리게 한다
# timeout queue 를 정하지 않으면 timeout connect 값(여기서는 1초)을 쓴다. 줄 길이 × 처리 시간 ÷ 상한으로 기다릴 시간을 어림한다''',
    3: '''# 살아 있는 backup 을 모두 쓰게 한다. 기본은 첫 backup 하나만 쓴다
```edit /srv/haproxy/haproxy.cfg
     balance roundrobin
+    option allbackups
     option httpchk GET /health
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
sleep 1; for i in 1 2 3 4; do curl -s localhost:8080/; done    # b1 b2 b1 b2

# backup 이 여럿인데 allbackups 가 없으면 첫 backup 만 받는다. backup 들을 주 서버와 같은 크기로 두지 않았다면 이 상황에서 하나가 먼저 무너진다
# backup 서버에도 check 를 켜 둬야 죽은 backup 으로 보내지 않는다''',
    4: '''# 설정 검사는 문법만 본다. 띄워 보면 이유가 나온다
haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid    # cannot bind socket [192.0.2.10:8080], cannot bind UNIX socket [/run/haproxy/admin.sock]

# 이 장비에 없는 주소에서는 받을 수 없다. 모든 주소(*)에서 받게 한다
```edit /srv/haproxy/haproxy.cfg
 frontend web
-    bind 192.0.2.10:8080
+    bind *:8080
     default_backend app
```

# 소켓을 만들 폴더가 없다는 오류도 있었다. 만들고 다시 띄운다
mkdir -p /run/haproxy
haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid; sleep 0.5; ps -eo pid,stat,comm | grep haproxy    # Cannot chroot: 종료 코드는 0 인데 떠 있지 않다

# chroot 에 적힌 폴더도 없다. 만들고 다시 띄운다
mkdir -p /var/lib/haproxy-jail
haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid; sleep 0.5
curl -s localhost:8080/
echo 'show info' | nc -U /run/haproxy/admin.sock | head -3

# 192.0.2.10 은 옛 장비 주소라 새 장비에 없다(Cannot assign requested address). 소켓 폴더(/run 은 재부팅 때 비워진다)와 chroot 폴더는 HAProxy 가 만들지 않는다
# 패키지 서비스는 이 폴더들을 만들어 둔다. 손으로 띄우거나 경로를 바꿨다면 시작 스크립트(systemd 의 RuntimeDirectory 등)에서 만들어 둔다''',
    5: '''ps -eo pid,etimes,args | grep [h]aproxy    # 3개

# 다시 읽은 뒤 옛 프로세스가 5초 안에 끝나게 한다. 이 설정으로 뜬 프로세스부터 적용된다
```edit /srv/haproxy/haproxy.cfg
 global
+    hard-stop-after 5s
     stats socket /run/haproxy.sock mode 600 level admin
```

# 이미 쌓인 옛 프로세스에는 이 설정이 없다. 새 프로세스를 띄우면서 지금 떠 있는 것을 모두 바로 끝낸다
# -sf 는 연결이 끝나길 기다리고, -st 는 기다리지 않는다. pgrep -x haproxy 는 떠 있는 HAProxy 의 번호를 모두 뽑는다
haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -st $(pgrep -x haproxy)
sleep 1; ps -eo pid,etimes,args | grep [h]aproxy    # 1개

# -st 가 보내는 TERM 은 그 프로세스의 남은 연결을 바로 끊는다. -sf 가 보내는 USR1 은 연결이 끝나기를 기다린다
# 오래 붙는 연결(웹소켓·TCP)이 있는 곳에서 hard-stop-after 가 없으면 다시 읽을 때마다 프로세스가 하나씩 남는다''',
    6: '''haproxy -c -f /srv/haproxy/haproxy.cfg    # could not resolve address 'app2.internal'

# 이름을 푸는 방법을 순서대로 적는다. 마지막의 none 은 "못 풀면 주소 없이 뜬다" 는 뜻이다
```edit /srv/haproxy/haproxy.cfg
     server s1 127.0.0.1:9101 check inter 1s
-    server s2 app2.internal:9102 check inter 1s
+    server s2 app2.internal:9102 check inter 1s init-addr last,libc,none
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid; sleep 1
echo 'show stat' | nc -U /run/haproxy.sock | cut -d, -f2,18    # s2 MAINT (resolution)
curl -s localhost:8080/

# none 은 주소 없이 s2 를 점검(MAINT) 상태로 두고 뜬다. 뜬 뒤에 이름이 등록돼도 libc 로는 다시 풀지 않으니 resolvers 구역(DNS 서버)을 함께 두거나 다시 읽는다
# 이름이 하나라도 안 풀리면 HAProxy 전체가 안 뜨는 것이 기본이다. 장비를 다시 켤 때 DNS 장애가 겹치면 모든 서비스가 멈춘다''',
})

if __name__ == '__main__':
    preview(b)
