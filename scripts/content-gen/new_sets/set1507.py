import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1507: 로드밸런서 단원 141(HAProxy 운영) 실습 — 단원 141, 세트 1472(HAProxy TCP 모드 운영) 뒤에 둔다. 실습 6개 + 객관식 1 + 빈칸 1(실습 75%).
# 근거: 2026-12-22 조정자 배정(로드밸런서 분야, 진짜 haproxy 2.4 런타임 API(stats socket) 손연습). 단원 141 의 런타임 API 는 1225(drain·set weight·
#   server-state-file·agent-check·set server addr)와 1227(map 을 다시 읽지 않고 바꾸기)뿐이라 "지금 도는 HAProxy 를 소켓으로 들여다보고 손대는" 나머지 도구가 없다.
# 샌드박스 linux(etude-linux): 진짜 haproxy 2.4.30. 뒤 서버는 python3 표준 라이브러리 흉내(프로세스 하나가 여러 포트). socat 이 없어 관리 소켓은 `nc -U`.
#   학습자는 root. 기준값은 /var/tmp/.lab* (위협 모델 안). 채점은 dash.
# 비교한 세트(단원 141 전부와 이웃 단원): 72(mode tcp·ACL·헬스체크 경로·backup), 84(로그 타이밍·429·403·balance uri), 1023(TLS), 1025(쿠키·redispatch·maxconn 을 설정 파일로),
#   1225(소켓 drain·set weight·server-state-file·agent-check·set server addr), 1227(map·add map·헤더·점검 페이지), 1472(tcp·mysql-check·stick-table 연결 수 제한·PROXY),
#   98·1226·1451·1497(장애: stats csv 로 DOWN 찾기, 종료 상태, maxconn+queue 를 설정 파일로).
# 새 각도(모두 다시 읽지 않고 소켓으로): show stat 의 hrsp_5xx 로 지난 오류를 낸 서버 찾아 maint, show sess 로 한 손님의 긴 세션만 찾아 shutdown session,
#   stick-table 에서 잘못 막힌 키 하나만 clear table ... key, set maxconn server 로 서버마다 동시 처리 상한(뒤 서버의 풀 크기),
#   2.4 의 experimental add server 로 서버 더하기와 같은 내용을 설정 파일에 남기기(2.4 동적 서버는 check 를 못 받음), show errors 로 400 의 원인 헤더 찾기.
#   퀴즈: maint 로 바꿔도 이미 붙은 세션은 남는다(객관식), add server 앞에 붙이는 모드(빈칸).
# 실측(2026-12-22, haproxy 2.4.30): shutdown session 으로 끊긴 chunked 다운로드의 curl 종료 코드는 18. show errors 는 프록시마다 마지막 오류 하나만 남긴다.
#   'check' option is not accepted for dynamic server(2.4). set maxconn server 는 설정에 maxconn 이 없던 서버에도 된다.


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


C = "/srv/haproxy/haproxy.cfg"
SOCK = "/run/haproxy.sock"

APP_PY = r'''# 실습용 작은 HTTP 서버 (프로세스 하나가 여러 포트): python3 app.py 포트:이름 [포트:이름 ...]
#   /health → ok. /download/... → 0.5초마다 한 줄씩 한 시간 동안 보내는 긴 다운로드(chunked)
#   /work → 0.5초 걸리는 일. 한 서버가 동시에 /srv/lab/flag/pool.이름 개(없으면 무한)보다 많이 받으면 503 "pool exhausted"
#     서버마다 동시 처리 최고치는 /var/tmp/.lab_peak.이름, 모든 서버 합 최고치는 /var/tmp/.lab_peak.all (0 을 쓰면 다시 잰다)
#   /srv/lab/flag/err.이름 에 숫자 N 이 있으면 다음 N 개 요청은 500 (하나마다 1 줄인다). 그 밖에는 본문이 "이름 경로"
import sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
F = '/srv/lab/flag/'
lock = threading.Lock()
cur = {}
tot = [0]
def rd(p, d=0):
    try:
        return int(open(p).read().strip() or d)
    except (OSError, ValueError):
        return d
def wr(p, v):
    with open(p, 'w') as f:
        f.write('%d\n' % v)
def make(name):
    class H(BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'
        def log_message(self, *a): pass
        def reply(self, code, out):
            b = (out + '\n').encode()
            self.send_response(code)
            self.send_header('X-Server', name)
            self.send_header('Content-Type', 'text/plain')
            self.send_header('Content-Length', str(len(b)))
            self.end_headers()
            self.wfile.write(b)
        def do_GET(self):
            if self.path == '/health':
                return self.reply(200, 'ok')
            with lock:
                n = rd(F + 'err.' + name)
                if n > 0:
                    wr(F + 'err.' + name, n - 1)
            if n > 0:
                return self.reply(500, name + ' error')
            if self.path.startswith('/download'):
                self.send_response(200)
                self.send_header('X-Server', name)
                self.send_header('Content-Type', 'text/plain')
                self.send_header('Transfer-Encoding', 'chunked')
                self.end_headers()
                try:
                    for i in range(7200):
                        d = ('%s chunk %d\n' % (name, i)).encode()
                        self.wfile.write(b'%x\r\n%s\r\n' % (len(d), d))
                        self.wfile.flush()
                        time.sleep(0.5)
                    self.wfile.write(b'0\r\n\r\n')
                except OSError:
                    pass
                return
            if self.path.startswith('/work'):
                with lock:
                    cur[name] = cur.get(name, 0) + 1
                    tot[0] += 1
                    c, t = cur[name], tot[0]
                    if c > rd('/var/tmp/.lab_peak.' + name):
                        wr('/var/tmp/.lab_peak.' + name, c)
                    if t > rd('/var/tmp/.lab_peak.all'):
                        wr('/var/tmp/.lab_peak.all', t)
                    lim = rd(F + 'pool.' + name, 10 ** 6)
                try:
                    if c > lim:
                        code, out = 503, name + ' pool exhausted'
                    else:
                        time.sleep(0.5)
                        code, out = 200, name + ' ' + self.path
                finally:
                    # 응답을 보내기 전에 줄인다(HAProxy 가 곧바로 다음 요청을 보낸다)
                    with lock:
                        cur[name] -= 1
                        tot[0] -= 1
                return self.reply(code, out)
            self.reply(200, name + ' ' + self.path)
    return H
ThreadingHTTPServer.daemon_threads = True
ThreadingHTTPServer.allow_reuse_address = True
ThreadingHTTPServer.request_queue_size = 128
for a in sys.argv[1:]:
    p, n = a.split(':')
    s = ThreadingHTTPServer(('127.0.0.1', int(p)), make(n))
    threading.Thread(target=s.serve_forever, daemon=True).start()
while True:
    time.sleep(3600)
'''

COMMON = r'''umask 022; pkill -x haproxy 2>/dev/null; pkill -f '^python3 /srv/lab/' 2>/dev/null; pkill -f 'localhost:8080/download' 2>/dev/null; sleep 0.3
rm -rf /srv/haproxy /srv/lab /tmp/*.txt /var/tmp/.lab* /run/haproxy.pid /run/haproxy.sock; mkdir -p /srv/haproxy /srv/lab/flag
waitport() { i=0; while ! nc -z 127.0.0.1 $1 2>/dev/null && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done; }
apps() { (setsid python3 /srv/lab/app.py "$@" </dev/null >/dev/null 2>&1 &); for a in "$@"; do waitport ${a%%:*}; done; }
S() { echo "$1" | nc -U -w1 /run/haproxy.sock; }
rnd() { od -An -N2 -tu2 /dev/urandom | tr -d ' '; }
'''

GLOBAL = (f"global\n    stats socket {SOCK} mode 600 level admin\n\n"
          "defaults\n    mode http\n    timeout connect 5s\n    timeout client 30s\n    timeout server 30s\n\n")


def setup(body, cfg, post=''):
    # 공통 정리가 /srv/lab 을 지우므로 app.py 는 정리 뒤에 쓴다. 설정 파일은 body 가 고를 수 있게 cfg 를 먼저 쓴다
    script = (COMMON + put('/srv/lab/app.py', APP_PY) + '\n' + put(C, cfg) + '\n' + body + '\n'
              + f'haproxy -D -f {C} -p /run/haproxy.pid; sleep 1\ncat /run/haproxy.pid > /var/tmp/.lab_pid\nmd5sum {C} > /var/tmp/.lab_cfg\n' + post + '\n')
    return put('/tmp/.lab_c.sh', script) + '; sh /tmp/.lab_c.sh; rc=$?; rm -f /tmp/.lab_c.sh; exit $rc'


SDEF = f'S() {{ echo "$1" | nc -U -w1 {SOCK}; }}; '
# 다시 읽거나 다시 띄우지 않았다: setup 때의 그 프로세스가 아직 살아 있다
SAME = ('p=$(cat /var/tmp/.lab_pid 2>/dev/null) && [ -n "$p" ] && [ "$(cat /proc/$p/comm 2>/dev/null)" = haproxy ] && ! awk \'{exit $3!="Z"}\' /proc/$p/stat'
        ' && [ "$(pgrep -x haproxy | wc -l)" = 1 ]')
OK_SAME = chk('처음 띄운 HAProxy 프로세스가 다시 읽기·재시작 없이 그대로 돈다', SAME)
CFG_SAME = chk('설정 파일은 건드리지 않았다', f'md5sum -c --status /var/tmp/.lab_cfg')
SOCK_TXT = (f'관리 소켓에는 `echo "명령" | nc -U {SOCK}` 로 명령 한 줄을 보냅니다(이 서버에는 socat 이 없습니다). 명령 목록은 `echo help | nc -U {SOCK}`. '
            '**HAProxy 를 다시 읽거나 다시 띄우지 마세요.** 지금 붙어 있는 손님을 끊지 않으려고 소켓으로만 다루는 문제입니다.')

b = SetBuilder(1507, 'HAProxy 런타임 API 손연습: 지난 5xx 를 낸 서버 찾기, 한 손님의 긴 세션만 끊기, 잘못 막힌 주소 하나 풀기, 서버마다 동시 처리 상한, 서버 더하기, 400 의 원인 헤더',
               '진짜 HAProxy 2.4 의 관리 소켓(stats socket)으로, 다시 읽지 않고 지금 도는 HAProxy 를 들여다보고 손댑니다. '
               '통계(show stat)로 지난 오류를 낸 서버를 찾아 빼고, 세션 목록(show sess)에서 한 손님의 긴 다운로드만 끊고, stick-table 에서 잘못 막힌 주소 하나만 풀고, '
               '뒤 서버의 풀 크기에 맞춰 서버마다 동시 처리 상한을 걸고, 새 서버를 더한 뒤 설정 파일에도 남기고, 400 으로 거절된 요청의 원인 헤더를 show errors 로 찾습니다.',
               'linux', '로드밸런서', 141, 58, '🎛️',
               [{"title": "HAProxy 2.4 관리 소켓(Management Guide 9.3)", "url": "https://docs.haproxy.org/2.4/management.html#9.3"},
                {"title": "HAProxy 2.4 통계 CSV 칸(Management Guide 9.1)", "url": "https://docs.haproxy.org/2.4/management.html#9.1"},
                {"title": "HAProxy 2.4 설정 설명서: stick-table", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-stick-table"},
                {"title": "HAProxy 2.4 설정 설명서: maxconn(server)", "url": "https://docs.haproxy.org/2.4/configuration.html#5.2-maxconn"}], 1507)
b.use_case = '운영 중인 HAProxy 를 다시 읽지 않고 관리 소켓으로 문제 서버·세션·차단 주소·동시 처리 상한·서버 목록을 확인하고 바로 고칠 때 써요.'

# ---------- 1 show stat 으로 지난 5xx 를 낸 서버 찾기
B1 = (GLOBAL + "frontend web\n    bind *:8080\n    default_backend app\n\n"
      "backend app\n    balance roundrobin\n    option httpchk GET /health\n    default-server check inter 1s\n"
      "    server s1 127.0.0.1:9101\n    server s2 127.0.0.1:9102\n    server s3 127.0.0.1:9103\n    server s4 127.0.0.1:9104\n")
b.nt('지난밤 5xx 를 낸 서버를 통계로 찾아 점검 상태로 빼기',
     '`app` 백엔드의 서버 넷(s1~s4)이 손님을 나눠 받습니다. 지난밤 몇 분 동안 **한 서버가 500 을 쏟아냈고**, 지금은 멈췄습니다. 헬스체크(`/health`)는 그때도 지금도 통과라 모두 UP 입니다. '
     '다른 서버도 가끔 500 을 한두 번 냈습니다. 앱팀이 그 서버를 조사할 수 있게 **500 을 쏟아낸 서버 하나만** 점검(maint) 상태로 빼 손님을 받지 않게 하세요. 나머지 셋은 그대로 손님을 받아야 합니다.\n\n'
     '지금 요청을 보내 봐도 500 은 다시 나지 않습니다. HAProxy 가 띄운 뒤부터 서버마다 센 숫자에서 찾아야 합니다.\n\n' + SOCK_TXT,
     '`show stat` 은 CSV 입니다. 첫 줄(`# pxname,svname,...`)이 칸 이름이라 `head -1 | tr , "\\n" | cat -n` 으로 몇 번째 칸인지 보고 `cut -d, -f` 로 고르세요. '
     '응답 코드를 백 단위로 묶어 센 칸들이 있습니다. 서버 상태는 `set server 백엔드/서버 state ...` 로 바꿉니다.',
     f"echo 'show stat' | nc -U {SOCK} | head -1 | tr , '\\n' | cat -n | grep -e svname -e hrsp_5xx   # 2 와 44\n"
     f"echo 'show stat' | nc -U {SOCK} | cut -d, -f1,2,44 | grep '^app,s'    # 한 서버만 수십 개\n"
     f"bad=$(echo 'show stat' | nc -U {SOCK} | awk -F, '$1 == \"app\" && $2 ~ /^s/ {{print $44, $2}}' | sort -n | tail -1 | cut -d' ' -f2)\n"
     f"echo \"set server app/$bad state maint\" | nc -U {SOCK}\n"
     f"echo 'show servers state app' | nc -U {SOCK}           # 그 서버의 srv_admin_state 가 1\n\n"
     "# 통계는 HAProxy 가 뜬 뒤(또는 clear counters 뒤) 누적값이라 지금은 멈춘 오류도 남는다. 다른 서버의 한두 개와 견줘 튀는 서버를 고른다\n"
     "# maint 는 헬스체크 결과와 상관없이 손님을 보내지 않는다(drain 은 쿠키 손님은 받는다). 조사가 끝나면 state ready 로 되돌린다",
     setup("apps 9101:s1 9102:s2 9103:s3 9104:s4\nc=$(( $(rnd) % 4 + 1 )); echo s$c > /var/tmp/.lab_bad\n"
           "for i in 1 2 3 4; do if [ $i = $c ]; then echo $(( 24 + $(rnd) % 9 )) > /srv/lab/flag/err.s$i; else echo $(( $(rnd) % 3 )) > /srv/lab/flag/err.s$i; fi; done", B1,
           post="for i in $(seq 160); do curl -s -o /dev/null localhost:8080/p$i; done; rm -f /srv/lab/flag/err.*"),
     [OK_SAME,
      chk('500 을 쏟아낸 서버만 maint 로 빠졌다',
          SDEF + 'bad=$(cat /var/tmp/.lab_bad); S "show servers state app" | awk -v bad=$bad \'$4 ~ /^s[1-4]$/ {n++; m = ($7 % 2 == 1); if (($4 == bad) != m) x = 1} END {exit !(n == 4 && !x)}\''),
      chk('나머지 세 서버가 손님을 받고 빠진 서버로는 가지 않는다',
          'bad=$(cat /var/tmp/.lab_bad); out=$(for i in 1 2 3 4 5 6 7 8 9; do curl -s -m 3 localhost:8080/q$i | cut -d" " -f1; done); '
          '[ "$(echo "$out" | grep -c "^s[1-4]$")" = 9 ] && ! echo "$out" | grep -qx "$bad" && [ "$(echo "$out" | sort -u | wc -l)" = 3 ]')])

# ---------- 2 show sess 로 한 손님의 긴 세션만 끊기
B2 = (GLOBAL + "frontend web\n    bind *:8080\n    default_backend files\n\n"
      "backend files\n    balance roundrobin\n    option httpchk GET /health\n    default-server check inter 2s\n"
      "    server f1 127.0.0.1:9101\n    server f2 127.0.0.1:9102\n")
DL = ('dl() { k=$1; ip=$2; (setsid sh -c "curl -s --interface $ip -o /dev/null localhost:8080/download/$k; echo \\$? > /var/tmp/.lab_rc.$k" </dev/null >/dev/null 2>&1 &); }\n')
b.nt('긴 다운로드를 여러 개 붙잡은 손님 하나만 끊기',
     '`files` 백엔드(f1·f2)는 큰 파일을 천천히 내려 줍니다. 지금 다운로드 연결 넷이 붙어 있는데, 그중 **한 손님 주소가 연결 둘**을 붙잡고 있습니다(규정 위반 수집기). '
     '나머지 두 연결은 서로 다른 보통 손님입니다.\n\n'
     '**그 수집기 주소의 세션만** 끊으세요. 보통 손님 둘의 다운로드는 계속 이어져야 하고, 서버(f1·f2)를 빼거나 HAProxy 를 다시 띄우면 안 됩니다. '
     '손님 쪽 프로그램을 직접 죽이는 것이 아니라 HAProxy 가 세션을 닫아야 합니다(수집기는 다른 서버에 있다고 생각하세요).\n\n' + SOCK_TXT,
     '지금 붙어 있는 세션 목록을 보는 명령이 있습니다. 줄마다 맨 앞이 세션 번호이고, `src=` 가 손님 주소입니다(관리 소켓에 붙은 자기 자신도 한 줄로 나옵니다). '
     '세션 번호 하나를 골라 닫는 명령은 `help` 에서 `session` 으로 찾아보세요.',
     f"echo 'show sess' | nc -U {SOCK} | grep -o 'src=[0-9.]*' | sort | uniq -c    # 둘인 주소가 수집기\n"
     f"ip=$(echo 'show sess' | nc -U {SOCK} | grep -o 'src=[0-9.]*' | sort | uniq -c | awk '$1 == 2 {{print substr($2, 5)}}')\n"
     f"for id in $(echo 'show sess' | nc -U {SOCK} | grep \"src=$ip:\" | cut -d: -f1); do\n"
     f"  echo \"shutdown session $id\" | nc -U {SOCK}\ndone\n"
     f"echo 'show sess' | nc -U {SOCK} | grep -c 'fe=web'    # 2\n\n"
     "# shutdown sessions server 백엔드/서버 는 그 서버의 세션을 모두 닫아 보통 손님까지 끊는다. 한 손님만이면 show sess 로 번호를 골라 shutdown session\n"
     "# 같은 주소가 다시 붙지 못하게 하려면 그다음 일(ACL·stick-table 로 막기)이다. 세션을 닫는 것만으로는 다시 연결할 수 있다",
     setup("apps 9101:f1 9102:f2\n" + DL +
           "set -- 2 3 4 5 6 7 8 9; i=0; for x in $(for v in 2 3 4 5 6 7 8 9; do echo \"$(rnd) $v\"; done | sort -n | cut -d' ' -f2); do i=$((i+1)); eval a$i=$x; done\n"
           "echo 127.0.0.$a1 > /var/tmp/.lab_scraper", B2,
           # 하나씩 붙기를 기다려 roundrobin 으로 s1·s2 가 서로 다른 서버, n1·n2 도 서로 다른 서버에 붙게 한다(서버마다 수집기 하나·보통 손님 하나)
           post="ws() { i=0; while [ \"$(S 'show sess' | grep -c 'fe=web')\" -lt $1 ] && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done; }\n"
                "dl s1 127.0.0.$a1; ws 1; dl s2 127.0.0.$a1; ws 2; dl n1 127.0.0.$a2; ws 3; dl n2 127.0.0.$a3; ws 4"),
     [OK_SAME,
      chk('수집기의 다운로드 둘이 HAProxy 쪽에서 끊겼다',
          '[ "$(cat /var/tmp/.lab_rc.s1 2>/dev/null)" = 18 ] && [ "$(cat /var/tmp/.lab_rc.s2 2>/dev/null)" = 18 ]'),
      chk('보통 손님 둘의 다운로드는 계속 이어지고 서버는 빠지지 않았다',
          SDEF + '[ ! -e /var/tmp/.lab_rc.n1 ] && [ ! -e /var/tmp/.lab_rc.n2 ] && [ "$(S "show sess" | grep -c "fe=web")" -ge 2 ] && '
          'S "show sess" | grep "fe=web" | grep -v "src=$(cat /var/tmp/.lab_scraper):" | grep -c "srv=f" | grep -qx 2 && '
          'S "show servers state files" | awk \'$4 ~ /^f[12]$/ {n++; if ($7 != 0) x = 1} END {exit !(n == 2 && !x)}\'')])

# ---------- 3 stick-table 에서 잘못 막힌 주소 하나만 풀기
B3 = (GLOBAL + "frontend web\n    bind *:8080\n"
      "    # 10초에 요청 30번을 넘긴 주소는 표시(gpc0)를 남기고 1시간 동안 429\n"
      "    stick-table type ip size 10k expire 1h store gpc0,http_req_rate(10s)\n"
      "    http-request track-sc0 src\n    http-request deny deny_status 429 if { sc0_get_gpc0 gt 0 }\n"
      "    http-request sc-inc-gpc0(0) if { sc0_http_req_rate gt 30 }\n    default_backend app\n\n"
      "backend app\n    server s1 127.0.0.1:9101\n")
b.nt('남용 차단 표에 잘못 걸린 사무실 주소 하나만 풀기',
     '`web` 프런트는 10초에 요청을 30번 넘게 보낸 주소를 **1시간 동안 429** 로 막습니다. 아침에 사무실 배치 작업이 몰리면서 **사무실 NAT 주소**(`cat /srv/lab/office_ip`)가 걸렸고, '
     '같은 시각 진짜 남용 주소들도 걸렸습니다. 사무실 직원들은 지금 모두 429 를 받습니다.\n\n'
     '규칙과 설정 파일은 그대로 두고, **사무실 주소만** 지금 바로 다시 들어오게 하세요. 함께 걸린 남용 주소들은 계속 막혀 있어야 합니다.\n\n'
     '시험: `curl -s --interface $(cat /srv/lab/office_ip) -o /dev/null -w "%{http_code}\\n" localhost:8080/`\n\n' + SOCK_TXT,
     '표 이름은 stick-table 을 가진 프록시 이름입니다. 표 내용을 보는 명령과 지우는 명령이 짝으로 있고, 둘 다 뒤에 `key 값` 같은 거르개를 붙일 수 있습니다. '
     '거르개 없이 지우면 표 전체가 비워집니다.',
     f"echo 'show table web' | nc -U {SOCK}                     # gpc0=1 인 주소들\n"
     f"echo \"clear table web key $(cat /srv/lab/office_ip)\" | nc -U {SOCK}\n"
     f"echo 'show table web' | nc -U {SOCK}                     # 사무실 주소 줄만 사라짐\n"
     "curl -s --interface $(cat /srv/lab/office_ip) -o /dev/null -w '%{http_code}\\n' localhost:8080/   # 200\n\n"
     "# clear table web 만 쓰면 남용 주소의 표시까지 지워져 그들도 풀린다. key 로 한 줄만 지운다\n"
     "# set table web key 주소 data.gpc0 0 으로 표시만 0 으로 바꿔도 되지만, 요청 빈도 값이 그대로라 금방 다시 걸릴 수 있다",
     setup("apps 9101:s1\n"
           "set -- $(for v in 11 12 13 14 15 16 17 18 19; do echo \"$(rnd) $v\"; done | sort -n | cut -d' ' -f2); echo 127.0.0.$1 > /var/tmp/.lab_office; cp /var/tmp/.lab_office /srv/lab/office_ip; echo \"127.0.0.$2 127.0.0.$3\" > /var/tmp/.lab_abuse",
           B3,
           post="for ip in $(cat /var/tmp/.lab_office) $(cat /var/tmp/.lab_abuse); do for i in $(seq 36); do curl -s -o /dev/null --interface $ip localhost:8080/b$i; done & done; wait\n"
                "curl -s -o /dev/null --interface 127.0.0.30 localhost:8080/"),
     [OK_SAME, CFG_SAME,
      chk('사무실 주소의 요청이 다시 200 이다',
          'o=$(cat /var/tmp/.lab_office); out=$(for i in 1 2 3; do curl -s -m 3 --interface $o -o /dev/null -w "%{http_code}\\n" localhost:8080/c$i; done); [ "$(echo "$out" | grep -cx 200)" = 3 ]'),
      chk('함께 걸린 남용 주소들은 여전히 429 이고, 그 기록도 표에 남아 있다',
          SDEF + 'for a in $(cat /var/tmp/.lab_abuse); do [ "$(curl -s -m 3 --interface $a -o /dev/null -w "%{http_code}" localhost:8080/d)" = 429 ] || exit 1; '
          'S "show table web key $a" | grep -q "gpc0=1" || exit 1; done')])

# ---------- 4 set maxconn server
B4 = (GLOBAL + "frontend web\n    bind *:8080\n    default_backend report\n\n"
      "backend report\n    balance roundrobin\n    option httpchk GET /health\n    default-server check inter 2s\n"
      "    server r1 127.0.0.1:9101\n    server r2 127.0.0.1:9102\n")
CHK4 = ('rm -f /var/tmp/.lab4_out; echo 0 > /var/tmp/.lab_peak.r1; echo 0 > /var/tmp/.lab_peak.r2; echo 0 > /var/tmp/.lab_peak.all; '
        'for i in 1 2 3 4 5 6 7 8 9 10 11 12; do curl -s -m 8 -o /dev/null -w "%{http_code}\\n" localhost:8080/work/$i >> /var/tmp/.lab4_out & done; wait; ')
b.nt('뒤 서버의 DB 연결 풀에 맞춰 서버마다 동시 처리 상한 걸기',
     '보고서 서버 r1·r2 는 각자 **DB 연결 풀이 2개**뿐이라, 한 서버가 동시에 셋 이상 받으면 넘친 요청에 바로 `503 pool exhausted` 를 냅니다. '
     '월말이라 손님이 몰려 503 이 나고 있습니다(재현: `for i in $(seq 12); do curl -s -o /dev/null -w "%{http_code}\\n" localhost:8080/work/$i & done; wait`).\n\n'
     '설정 파일을 고쳐 다시 읽을 시간이 없습니다. 지금 도는 HAProxy 에서 **서버마다 동시에 2개까지만** 보내고 넘치는 요청은 HAProxy 에서 잠깐 기다리게 해, 동시에 온 12개가 모두 200 을 받게 하세요. '
     '두 서버는 **둘 다 제 몫(각 2개)을 함께 처리**해야 합니다(전체를 2개로 줄이면 손님이 너무 오래 기다립니다).\n\n' + SOCK_TXT,
     '서버 하나에 동시에 보낼 연결 수의 상한은 server 줄에 적을 수 있는 값이고, 관리 소켓 `help` 에 그 값을 대상(frontend·server·global)별로 바꾸는 명령이 있습니다. '
     '`show stat` 의 `slim` 칸이 지금 상한, `smax` 가 지금까지 최고치, `qcur` 가 기다리는 요청 수입니다.',
     f"echo 'set maxconn server report/r1 2' | nc -U {SOCK}\necho 'set maxconn server report/r2 2' | nc -U {SOCK}\n"
     f"echo 'show stat' | nc -U {SOCK} | cut -d, -f1,2,3,6,7 | grep '^report'    # r1·r2 의 slim 이 2\n"
     "for i in $(seq 12); do curl -s -o /dev/null -w '%{http_code}\\n' localhost:8080/work/$i & done; wait\n\n"
     "# 서버 maxconn 을 넘는 요청은 HAProxy 의 그 서버(또는 백엔드) 대기열에서 기다렸다가 자리가 나면 간다. 뒤 서버의 풀보다 작게 잡아야 503 이 사라진다\n"
     "# set maxconn frontend·global 로 줄이면 HAProxy 가 손님을 덜 받을 뿐 서버마다 나누지 못한다. 다시 읽으면 사라지니 설정 파일에도 maxconn 2 를 적어 둔다",
     setup("apps 9101:r1 9102:r2\necho 2 > /srv/lab/flag/pool.r1; echo 2 > /srv/lab/flag/pool.r2", B4),
     [OK_SAME,
      chk('동시에 온 요청 12개가 모두 200 이다', CHK4 + '[ "$(grep -cx 200 /var/tmp/.lab4_out)" = 12 ]'),
      chk('지금 도는 HAProxy 의 r1·r2 상한이 각각 2 이다',
          SDEF + 'S "show stat" | awk -F, \'$1 == "report" && ($2 == "r1" || $2 == "r2") && $7 == 2 {n++} END {exit n != 2}\''),
      chk('두 서버가 각자 동시에 2개까지만 받았다',
          '[ "$(cat /var/tmp/.lab_peak.r1)" -le 2 ] && [ "$(cat /var/tmp/.lab_peak.r2)" -le 2 ] && [ "$(cat /var/tmp/.lab_peak.r1)" -ge 1 ] && [ "$(cat /var/tmp/.lab_peak.r2)" -ge 1 ]'),
      chk('두 서버가 함께 일해 전체로는 동시에 4개를 처리했다', '[ "$(cat /var/tmp/.lab_peak.all)" -ge 4 ]')])

# ---------- 5 add server (2.4 experimental) 와 설정 파일
B5 = (GLOBAL + "frontend web\n    bind *:8080\n    default_backend app\n\n"
      "backend app\n    balance roundrobin\n    option httpchk GET /health\n    default-server check inter 1s\n"
      "    server s1 127.0.0.1:9101\n    server s2 127.0.0.1:9102\n")
b.nt('다시 읽지 않고 서버 하나 더하고, 같은 내용을 설정 파일에도 남기기',
     '손님이 몰려 새 서버 `s3` 을 띄웠습니다. 주소는 `127.0.0.1` 의 `cat /srv/lab/s3_port` 포트이고 `/health` 에 ok 로 답합니다. `app` 백엔드(s1·s2)는 붙어 있는 손님이 많아 지금 다시 읽고 싶지 않습니다.\n\n'
     '1. 지금 도는 HAProxy 의 `app` 에 **s3 를 더해 바로 손님을 받게** 하세요(s1·s2·s3 이 돌아가며 받기).\n'
     '2. 다음에 누가 다시 읽어도 s3 이 사라지지 않게 **설정 파일 `' + C + '` 에도** s3 을 다른 서버와 같은 방식(헬스체크 포함)으로 적고, `haproxy -c -f ' + C + '` 로 검사만 하세요(다시 읽지는 않습니다).\n\n'
     'HAProxy 2.4 의 서버 더하기는 아직 시험 기능이라 앞에 모드를 켜야 하고, 이 판에서는 소켓으로 더한 서버에 헬스체크를 붙일 수 없습니다. 더한 서버는 점검(maint) 상태로 들어옵니다.\n\n' + SOCK_TXT,
     '`help` 에는 시험 기능 명령이 나오지 않습니다. 모드를 켜는 명령과 서버를 더하는 명령을 `;` 로 이어 **한 줄로** 보내야 합니다(`nc` 는 명령마다 새로 붙어서 모드가 이어지지 않습니다). '
     '더한 뒤 `show servers state app` 의 srv_admin_state 를 보고, 점검 상태를 푸는 명령으로 손님을 받게 합니다.',
     f"P=$(cat /srv/lab/s3_port)\necho \"experimental-mode on; add server app/s3 127.0.0.1:$P\" | nc -U {SOCK}    # New server registered.\n"
     f"echo 'enable server app/s3' | nc -U {SOCK}\n"
     "for i in 1 2 3 4 5 6; do curl -s localhost:8080/; done                    # s1 s2 s3 이 돌아가며\n"
     f"sed -i \"/server s2 127.0.0.1:9102/a\\    server s3 127.0.0.1:$P\" {C}\nhaproxy -c -f {C}\n\n"
     "# 2.4 의 add server 는 experimental-mode 가 켜진 같은 연결에서만 되고, check 를 붙이면 'not accepted for dynamic server' 로 거절된다(2.5 부터 된다)\n"
     "# 소켓으로 바꾼 것은 다시 읽으면 사라진다. 같은 내용을 설정 파일에 적어 두어야 다음 다시 읽기 뒤에도 남고, 그때 default-server 의 check 도 붙는다",
     setup("p=$(( 9150 + $(rnd) % 40 )); echo $p > /var/tmp/.lab_port; cp /var/tmp/.lab_port /srv/lab/s3_port; apps 9101:s1 9102:s2 $p:s3", B5),
     [OK_SAME,
      chk('지금 도는 HAProxy 의 app 에 s3 이 새 서버 주소로 들어가 있고 점검 상태가 아니다',
          SDEF + 'p=$(cat /var/tmp/.lab_port); S "show servers state app" | awk -v p=$p \'$4 == "s3" {f = 1; if ($5 != "127.0.0.1" || $19 != p || $7 != 0) x = 1} END {exit !(f && !x)}\''),
      chk('s1·s2·s3 이 돌아가며 손님을 받는다',
          'out=$(for i in 1 2 3 4 5 6; do curl -s -m 3 localhost:8080/r$i | cut -d" " -f1; done); for s in s1 s2 s3; do [ "$(echo "$out" | grep -cx $s)" = 2 ] || exit 1; done'),
      chk('설정 파일의 app 에도 s3 이 헬스체크와 함께 들어 있고 검사를 통과한다',
          f'p=$(cat /var/tmp/.lab_port); haproxy -c -q -f {C} && d=$(mktemp -d) && '
          f'sed -e "s#^ *stats socket .*#    stats socket $d/s mode 600 level admin#" -e "s#bind \\*:8080#bind 127.0.0.1:18080#" {C} > $d/h.cfg && '
          'haproxy -D -f $d/h.cfg -p $d/pid </dev/null >/dev/null 2>&1; i=0; while [ ! -S $d/s ] && [ $i -lt 30 ]; do sleep 0.1; i=$((i+1)); done; '
          'k=0; ok=0; while [ $k -lt 30 ]; do echo "show stat" | nc -U -w1 $d/s | grep -q "^app,s3,.*,L7OK," && { ok=1; break; }; sleep 0.2; k=$((k+1)); done; '
          'r=$(echo "show servers state app" | nc -U -w1 $d/s | awk -v p=$p \'$4 == "s3" && $19 == p\'); '
          'kill $(cat $d/pid 2>/dev/null) 2>/dev/null; rm -rf $d; [ $ok = 1 ] && [ -n "$r" ]')])

# ---------- 6 show errors 로 400 의 원인 헤더 찾기
B6 = (GLOBAL + "frontend web\n    bind *:8080\n    default_backend app\n\n"
      "frontend pay\n    bind *:8081\n    default_backend app\n\n"
      "backend app\n    server s1 127.0.0.1:9101\n")
b.nt('결제 앱 요청만 400 이 날 때 잘못된 헤더 이름 찾기',
     '결제 앱이 `pay` 프런트(8081)로 보내는 요청이 모두 **400 Bad request** 로 거절되고, 뒤 서버에는 아무것도 오지 않습니다. 결제 앱 팀은 "헤더 하나를 새로 붙였을 뿐" 이라고 합니다. '
     '결제 앱은 이미 멈췄고 다시 보낼 수 없습니다.\n\n'
     'HAProxy 가 거절한 요청을 기억해 둔 곳에서 **결제 앱 요청의 어느 헤더가 문제인지** 찾아, 그 헤더 이름(콜론 앞, 적힌 그대로)을 `/tmp/bad_header.txt` 에 한 줄로 적으세요. '
     '`web` 프런트(8080)에도 다른 손님의 이상한 요청이 거절돼 있으니 헷갈리지 마세요. 직접 이상한 요청을 8081 로 보내면 기억해 둔 요청이 덮이니 주의하세요.\n\n' + SOCK_TXT,
     '관리 소켓에는 프록시마다 마지막으로 거절한 요청·응답을 바이트째 보여 주는 명령이 있습니다(`help` 에서 `errors`). 출력의 `error at position` 이 몇 번째 바이트에서 막혔는지 알려 주고, '
     '아래 덤프 줄 맨 앞 숫자가 그 줄이 시작하는 바이트 위치입니다.',
     f"echo 'show errors pay request' | nc -U {SOCK}\n"
     "#   error at position 52 ...  00038  X-Pay@Ref: 1  ← 38 에서 시작한 줄의 14번째 바이트(@)에서 막힘\n"
     "echo 'X-Pay@Ref' > /tmp/bad_header.txt    # 출력에서 본 이름 그대로. 아래는 같은 일을 awk 로\n"
     f"echo 'show errors pay request' | nc -U {SOCK} | awk '/error at position/ {{p = $NF}} /^  [0-9][0-9][0-9][0-9][0-9]  / {{if ($1 + 0 <= p) l = $0}} END {{sub(/^  [0-9]+  /, \"\", l); sub(/:.*/, \"\", l); print l}}' > /tmp/bad_header.txt\n\n"
     "# 헤더 이름에는 토큰 글자(영문·숫자·!#$%&'*+-.^_`|~)만 쓸 수 있어 @ · 공백 · 괄호 · / 가 들어가면 HAProxy 가 400 으로 거절하고 서버로 보내지 않는다\n"
     "# show errors 는 프록시마다 마지막 오류 하나만 남는다. 원인을 찾기 전에 같은 프런트로 시험 요청을 보내면 증거가 덮인다",
     setup("apps 9101:s1\n"
           "set -- 'X-Pay@Ref' 'X-Order Ref' 'X-Pay(Ref)' 'X-Trace/Id' 'X-Req{Id}' 'X-Pay[Key]'; n=$(( $(rnd) % 6 + 1 )); eval h=\\${$n}; printf '%s\\n' \"$h\" > /var/tmp/.lab_hdr\n"
           "m=$(( n % 6 + 1 )); eval h2=\\${$m}; printf '%s\\n' \"$h2\" > /var/tmp/.lab_hdr2", B6,
           post="h=$(cat /var/tmp/.lab_hdr); h2=$(cat /var/tmp/.lab_hdr2); t=$(rnd)\n"
                "printf 'POST /pay/%s HTTP/1.1\\r\\nHost: pay.shop.local\\r\\nContent-Type: application/json\\r\\n%s: %s\\r\\nContent-Length: 2\\r\\n\\r\\n{}' $t \"$h\" $t | nc -w1 -s 127.0.0.21 127.0.0.1 8081 >/dev/null\n"
                "printf 'GET /old HTTP/1.1\\r\\nHost: www.shop.local\\r\\n%s: 1\\r\\n\\r\\n' \"$h2\" | nc -w1 -s 127.0.0.22 127.0.0.1 8080 >/dev/null"),
     [OK_SAME,
      chk('/tmp/bad_header.txt 에 결제 앱 요청의 잘못된 헤더 이름이 적혀 있다',
          '[ -s /tmp/bad_header.txt ] && [ "$(head -1 /tmp/bad_header.txt | sed "s/^[[:space:]]*//; s/[[:space:]:]*$//")" = "$(cat /var/tmp/.lab_hdr)" ]')])

# ---------- 7 객관식
b.choice('maint 로 바꾼 서버에 붙어 있던 긴 다운로드',
         '`files` 백엔드의 f2 를 배포하려고 `set server files/f2 state maint` 를 보냈습니다. f2 에는 30분째 이어지는 다운로드가 셋 붙어 있습니다. 바로 다음에 일어나는 일로 맞는 것은?',
         '새로 오는 손님을 고르는 일과, 이미 서버와 이어진 세션을 다루는 일을 나눠서 견줘 보세요.',
         ['새 손님만 f2 로 가지 않고 이미 붙은 다운로드 셋은 끝까지 이어진다. 바로 닫으려면 `shutdown sessions server files/f2`',
          '다운로드 셋이 곧바로 닫히고 손님 쪽에는 끊긴 전송으로 보인다. 닫히지 않게 하려면 maint 대신 drain 으로 바꿔 끝날 때까지 기다려야 한다',
          '다운로드 셋은 그 자리에서 f1 로 옮겨 가 이어 받는다. 옮겨 갈 서버가 없으면 HAProxy 가 이어 받지 못한 손님에게 503 을 보낸다',
          'maint 는 헬스체크만 멈추고 손님은 계속 보낸다. f2 로 손님을 그만 보내려면 `disable server files/f2` 를 따로 한 번 더 보낸다'], 0,
         'maint(=`disable server`)와 drain 은 둘 다 새 손님을 고르는 일에만 영향을 줍니다. 이미 서버와 이어진 세션은 그대로 남아 제 할 일을 끝내고, `show stat` 의 scur 로 남은 수를 봅니다. '
         '배포 때문에 바로 끊어야 하면 `shutdown sessions server files/f2`(그 서버의 세션 모두) 또는 `show sess` 로 고른 `shutdown session 번호` 를 씁니다. '
         'HTTP 세션이 다른 서버로 옮겨 가 이어지는 일은 없습니다. drain 은 maint 와 달리 쿠키·stick 으로 고정된 손님은 계속 받습니다.')

# ---------- 8 빈칸
b.fill('2.4 에서 소켓으로 서버를 더할 때 앞에 붙이는 것',
       'HAProxy 2.4 에서 다시 읽지 않고 `app` 에 서버를 더하려고 합니다. `nc -U` 는 명령마다 새로 붙으므로 한 줄로 보냅니다. 빈칸에 들어갈 것을 고르세요.',
       '2.4 에서 서버 더하기는 `help` 목록에 나오지 않는 명령입니다. 관리 소켓의 모드 가운데 어떤 명령들을 열고, 어떤 것은 권한을 바꾸거나 화면 방식만 바꾸는지 견줘 보세요.',
       "echo '{0}; add server app/s4 127.0.0.1:9104' | nc -U /run/haproxy.sock",
       ['experimental-mode on', 'expert-mode on', 'prompt', 'operator'], [0],
       '`experimental-mode on` 은 그 연결에서 시험 단계 명령(2.4 의 `add server`·`del server`)을 열어 줍니다. 같은 연결에서만 유효해 `;` 로 이어 한 줄로 보냅니다. '
       '`expert-mode on` 은 위험한 고급 명령(디버그용)을 여는 다른 모드라 `add server` 를 열지 않고, `prompt` 는 대화식 모드로 바꾸며, `operator` 는 권한을 낮춥니다. '
       '2.4 에서는 더한 서버가 점검 상태로 들어와 `enable server` 가 필요하고, check 를 붙일 수 없습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# 첫 줄이 열 이름이다. 500번대 응답 수(hrsp_5xx)가 몇 번째 칸인지 찾는다
echo 'show stat' | nc -U /run/haproxy.sock | head -1 | tr , '\\n' | cat -n | grep hrsp_5xx

# 서버 이름과 그 칸만 본다. 한 서버만 수십 개다
echo 'show stat' | nc -U /run/haproxy.sock | cut -d, -f1,2,44

echo 'set server app/s3 state maint' | nc -U /run/haproxy.sock
echo 'show stat' | nc -U /run/haproxy.sock | cut -d, -f1,2,18    # s3 가 MAINT

# 통계는 HAProxy 가 뜬 뒤(또는 clear counters 뒤) 누적값이라 지금은 멈춘 오류도 남는다. 다른 서버의 한두 개와 견줘 튀는 서버를 고른다
# maint 는 헬스체크 결과와 상관없이 손님을 보내지 않는다(drain 은 쿠키 손님은 받는다). 조사가 끝나면 state ready 로 되돌린다''',
    2: EX + '''# 맨 앞의 0x… 가 세션 번호(끝의 : 는 뺀다), src= 가 손님 주소다. 주소가 두 번 나오는 손님(127.0.0.5)이 수집기다
echo 'show sess' | nc -U /run/haproxy.sock | cut -d' ' -f1-5

# 그 두 줄의 번호로 세션을 닫는다
echo 'shutdown session 0x5653ab8c7340' | nc -U /run/haproxy.sock
echo 'shutdown session 0x7ff8a403ac00' | nc -U /run/haproxy.sock
echo 'show sess' | nc -U /run/haproxy.sock | cut -d' ' -f1-5

# shutdown sessions server 백엔드/서버 는 그 서버의 세션을 모두 닫아 보통 손님까지 끊는다. 한 손님만이면 show sess 로 번호를 골라 shutdown session
# 같은 주소가 다시 붙지 못하게 하려면 그다음 일(ACL·stick-table 로 막기)이다. 세션을 닫는 것만으로는 다시 연결할 수 있다''',
    5: EX + '''# 새 서버의 포트를 본다
cat /srv/lab/s3_port

# 지금 도는 HAProxy 에 더한다. 점검 상태로 들어오므로 enable 까지 해야 손님을 받는다
echo 'experimental-mode on; add server app/s3 127.0.0.1:9161' | nc -U /run/haproxy.sock
echo 'enable server app/s3' | nc -U /run/haproxy.sock
for i in 1 2 3 4 5 6; do curl -s localhost:8080/; done    # s1 s2 s3 이 돌아가며

# 다시 읽어도 남게 설정 파일에도 적는다. 헬스체크는 위의 default-server 줄이 함께 붙여 준다
```edit /srv/haproxy/haproxy.cfg
     server s2 127.0.0.1:9102
+    server s3 127.0.0.1:9161
```

haproxy -c -f /srv/haproxy/haproxy.cfg

# 2.4 의 add server 는 experimental-mode 가 켜진 같은 연결에서만 되고, check 를 붙이면 'not accepted for dynamic server' 로 거절된다(2.5 부터 된다)
# 소켓으로 바꾼 것은 다시 읽으면 사라진다. 같은 내용을 설정 파일에 적어 두어야 다음 다시 읽기 뒤에도 남고, 그때 default-server 의 check 도 붙는다''',
    6: EX + '''# HAProxy 가 거절한 요청 가운데 pay 프런트 것을 본다
echo 'show errors pay request' | nc -U /run/haproxy.sock

# "error at position 85" 가 막힌 자리다. 아래 줄 앞의 숫자는 그 줄이 몇 번째 글자에서 시작하는지다.
# 85 번째 글자가 든 줄의 헤더 이름에 쓸 수 없는 글자가 있다
echo 'X-Pay(Ref)' > /tmp/bad_header.txt

# 헤더 이름에는 토큰 글자(영문·숫자·!#$%&'*+-.^_`|~)만 쓸 수 있어 @ · 공백 · 괄호 · / 가 들어가면 HAProxy 가 400 으로 거절하고 서버로 보내지 않는다
# show errors 는 프록시마다 마지막 오류 하나만 남는다. 원인을 찾기 전에 같은 프런트로 시험 요청을 보내면 증거가 덮인다''',
})

if __name__ == '__main__':
    preview(b)
