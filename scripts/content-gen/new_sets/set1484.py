import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1484: 로드밸런서 단원 140(HAProxy 기초) 실습 — 1450(HAProxy 기초 손연습) 뒤, 63(퀴즈) 앞에 둔다. 실습 6개 + 객관식 1 + 빈칸 1.
# 근거: 단원 140 은 51·1450(실습)과 63(퀴즈) 세 세트뿐이라 가장 얇다. 기초 단원인데 "나누는 방식이 손님을 어떻게 나누는지",
#   "예비 서버·X-Forwarded-For·통계 화면·로그가 실제로 어떻게 동작하는지"를 요청으로 확인하는 손연습이 모자란다(2026-12-18 조정자 배정).
# 샌드박스 linux(etude-linux): 진짜 haproxy 2.4. 뒤 서버는 python3 작은 HTTP 서버(본문 첫 낱말이 서버 이름, /whoami 는 받은 X-Forwarded-For 도 적는다),
#   앞단 CDN 흉내는 python3 프록시(127.0.0.1:8000), 로그는 python3 UDP 수신기가 /var/log/haproxy.log 에 쌓는다(syslog 없음).
#   손님 주소는 127.0.0.11~ 를 curl --interface 로 고른다(lo 는 127/8 전체가 로컬이라 주소를 붙일 필요가 없다).
#   학습자는 root. 기준값은 /var/tmp/.lab* (위협 모델 안). 채점은 dash.
# 비교한 세트: 51(roundrobin 실행·acl·헬스체크로 빠지기·stats 켜기·weight 3:1), 63(퀴즈: leastconn·source·sticky·timeout·VIP), 1450(빈 파일 최소 설정·url_param·
#   http-check expect·path_end·stats CSV 의 chkdown·monitor-uri), 72(backup 기본: check 있는 상태에서 대기 서버 만들기), 1451(503/504 종료 상태 글자·allbackups·
#   chroot·-sf), 1002(option forwardfor 켜기·balance source 켜기), 1025(쿠키·TCP source), 1052(메트릭 127.0.0.1:8405), 84(로그 켜고 GET 줄 세기),
#   1117(leastconn 긴 연결), 1225·1226·1227(운영·L7: X-User-Role 지우기), 1472(TCP 모드), 1460(Nginx ip_hash /24 몰림).
# 새 각도: 앞단 프록시 뒤라 balance source 가 한 서버로 몰림(hdr(X-Forwarded-For) 로 고르기), 서버를 더할 때 손님이 덜 옮겨 가게 hash-type consistent
#   (채점이 설정 사본에 서버를 더해 실제로 옮겨 가는 손님 수를 잰다), 주 서버에 check 가 없어 backup 이 끝내 안 쓰이는 503,
#   option forwardfor 는 손님이 보낸 X-Forwarded-For 를 지우지 않고 한 줄 더 붙인다는 점, 통계 화면을 127.0.0.1 + 비밀번호로 좁히고
#   관리 기능(stats admin)으로 서버를 MAINT 에 넣기, httplog 의 TR/Tw/Tc/Tr/Ta 타이머로 느린 구간 가르기(1451 은 종료 상태 글자).
#   퀴즈: weight 와 backup 이 함께 있을 때 몫, option forwardfor except.


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


C = "/srv/haproxy/haproxy.cfg"
LOG = "/var/log/haproxy.log"

APP_PY = r'''# 실습용 작은 HTTP 서버: python3 app.py 포트 이름 [지연초]
#   본문 첫 낱말이 서버 이름이다. /whoami 는 받은 X-Forwarded-For 줄들을 | 로 이어 xff= 뒤에 적는다
import sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
port, name = int(sys.argv[1]), sys.argv[2]
delay = float(sys.argv[3]) if len(sys.argv) > 3 else 0
class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): pass
    def do_GET(self):
        if delay:
            time.sleep(delay)
        out = name
        if self.path.startswith('/whoami'):
            out += ' xff=' + '|'.join(self.headers.get_all('X-Forwarded-For') or [])
        b = (out + '\n').encode()
        self.send_response(200)
        self.send_header('Content-Type', 'text/plain')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)
ThreadingHTTPServer.daemon_threads = True
ThreadingHTTPServer(('127.0.0.1', port), H).serve_forever()
'''

CDN_PY = r'''# 앞단 CDN 흉내: 127.0.0.1:8000 으로 받은 요청을 HAProxy(127.0.0.1:8080)에 넘긴다.
#   CDN 이 HAProxy 에 새로 연결하므로 HAProxy 가 보는 출발 주소는 늘 127.0.0.1 이고, 원래 손님 주소는 X-Forwarded-For 에 붙여 준다
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): pass
    def do_GET(self):
        xff = self.headers.get('X-Forwarded-For')
        xff = (xff + ', ' if xff else '') + self.client_address[0]
        try:
            c = http.client.HTTPConnection('127.0.0.1', 8080, timeout=5)
            c.request('GET', self.path, headers={'Host': 'shop', 'X-Forwarded-For': xff})
            r = c.getresponse(); code, b = r.status, r.read()
        except OSError:
            code, b = 502, b'cdn: upstream error\n'
        self.send_response(code)
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)
ThreadingHTTPServer.daemon_threads = True
ThreadingHTTPServer(('127.0.0.1', 8000), H).serve_forever()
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

COMMON = r'''umask 022; pkill -x haproxy 2>/dev/null; pkill -f '^python3 /srv/lab/' 2>/dev/null; sleep 0.3
rm -rf /srv/haproxy /srv/lab /tmp/*.txt /var/tmp/.lab* /run/haproxy.pid /run/haproxy.sock /var/log/haproxy.log; mkdir -p /srv/haproxy /srv/lab
waitport() { i=0; while ! nc -z 127.0.0.1 $1 2>/dev/null && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done; }
app() { (setsid python3 /srv/lab/app.py "$@" </dev/null >/dev/null 2>&1 &); waitport $1; }
'''


def setup(body, cfg, post='', start=True):
    # 공통 정리가 /srv/lab 을 지우므로 도우미 스크립트는 정리 뒤에 쓴다
    run = f'\nhaproxy -D -f {C} -p /run/haproxy.pid; sleep 1.5\n' if start else '\n'
    script = (COMMON + put('/srv/lab/app.py', APP_PY) + '\n' + body + '\n' + (put(C, cfg) if cfg is not None else '') + run + post + '\n')
    return put('/tmp/.lab_c.sh', script) + '; sh /tmp/.lab_c.sh; rc=$?; rm -f /tmp/.lab_c.sh; exit $rc'


HEAD = ("global\n    stats socket /run/haproxy.sock mode 600 level admin\n\n"
        "defaults\n    mode http\n    timeout connect 1s\n    timeout client 10s\n    timeout server 10s\n\n")
VALID = f'haproxy -c -q -f {C}'
RELOAD = f"haproxy -c -f {C} && haproxy -D -f {C} -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)"
RELOAD_TXT = f'설정을 고친 뒤 다시 읽히기: `{RELOAD}`'
# pidfile 의 프로세스가 이 설정 파일로 뜬 살아 있는 haproxy 인가(좀비 제외)
ALIVE = ('p=$(cat /run/haproxy.pid 2>/dev/null) && [ -n "$p" ] && [ "$(cat /proc/$p/comm 2>/dev/null)" = haproxy ] && ! awk \'{exit $3!="Z"}\' /proc/$p/stat'
         f' && tr "\\0" " " < /proc/$p/cmdline | grep -q "{C}"')
OK0 = chk('설정이 올바르고 이 설정 파일로 띄운 HAProxy 가 살아 있다', VALID + ' && ' + ALIVE)
# 옛 프로세스(-sf)가 연결을 다 넘길 때까지 기다린다: 살아 있는 haproxy 가 하나가 될 때까지 최대 3초
ONE = "k=0; while [ \"$(ps -eo stat=,comm= | awk '$2==\"haproxy\" && $1!~/^Z/' | wc -l)\" -gt 1 ] && [ $k -lt 30 ]; do sleep 0.1; k=$((k+1)); done; "

b = SetBuilder(1484, 'HAProxy 기초 손연습 2: 프록시 뒤의 source, 서버를 더해도 덜 옮기기, check 없는 backup, 두 줄 X-Forwarded-For, 잠근 통계 화면, 로그 타이머',
               '진짜 HAProxy 로 기초 설정이 실제로 어떻게 동작하는지 요청을 보내며 확인합니다. 앞단 프록시 뒤에서 balance source 가 한 서버로 몰리는 이유, '
               '서버를 더해도 손님 대부분이 원래 서버에 남게 하는 해시 방식, 주 서버에 헬스체크가 없어 예비 서버가 끝내 안 쓰이는 503, '
               'option forwardfor 가 손님이 보낸 X-Forwarded-For 를 그대로 두는 함정, 통계 화면을 127.0.0.1 과 비밀번호로 잠그고 그 화면에서 서버를 점검 모드로 넣기, '
               '요청 로그의 타이머로 느린 구간 가르기까지 다룹니다.',
               'linux', '로드밸런서', 140, 53, '🧱',
               [{"title": "HAProxy 2.4 설정 설명서: balance", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-balance"},
                {"title": "HAProxy 2.4 설정 설명서: hash-type", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-hash-type"},
                {"title": "HAProxy 2.4 설정 설명서: option forwardfor", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-option%20forwardfor"},
                {"title": "HAProxy 2.4 설정 설명서: stats admin", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-stats%20admin"},
                {"title": "HAProxy 2.4 설정 설명서: 타이머(8.4)", "url": "https://docs.haproxy.org/2.4/configuration.html#8.4"}], 1484)
b.use_case = 'HAProxy 를 처음 운영할 때 나누기·예비 서버·손님 주소·통계 화면·로그가 바라는 대로 도는지 요청으로 확인하고, 흔한 함정을 설정 한두 줄로 고칠 수 있어요.'

# ---------- 1 앞단 프록시 뒤의 balance source
b.nt('앞단 CDN 뒤로 옮겼더니 balance source 가 한 서버로만 보낸다',
     '쇼핑몰은 로그인 세션을 서버 메모리에 두기 때문에 HAProxy(8080)의 backend app 은 `balance source` 로 "같은 손님은 같은 서버" 를 지켜 왔습니다. '
     '그런데 앞에 CDN(`127.0.0.1:8000`)을 세운 뒤로 **모든 손님이 s1 한 대로만** 가고 s2·s3 는 놉니다. CDN 은 원래 손님 주소를 `X-Forwarded-For` 머리에 붙여 넘깁니다.\n\n'
     f'`{C}` 의 backend app 을 고쳐 CDN 을 거쳐 온 손님이 **원래 손님 주소마다 같은 서버**로 가면서도 **여러 손님이 s1·s2·s3 에 나뉘게** 하고 다시 읽히세요.\n\n'
     '손님 주소를 골라 CDN 으로 보내기: `curl -s --interface 127.0.0.23 localhost:8000/` (127.0.0.11~127.0.0.60 아무거나). 응답 본문은 서버 이름입니다.\n\n' + RELOAD_TXT,
     'CDN 이 HAProxy 에 새로 연결하므로 HAProxy 가 보는 출발 주소가 무엇일지 생각해 보세요. balance 에는 출발 주소 말고 **요청 머리 값**으로 해시하는 방식도 있습니다(설명서 balance 의 hdr).',
     f"sed -i 's/balance source/balance hdr(X-Forwarded-For)/' {C}\n{RELOAD}\nsleep 1\n"
     "for i in 11 12 13 14 15 16; do echo \"$i $(curl -s --interface 127.0.0.$i localhost:8000/)\"; done\n\n"
     "# CDN 이 HAProxy 에 새로 연결하므로 출발 주소는 늘 CDN(127.0.0.1)이고, source 해시는 모든 손님에게 같은 값이 된다\n"
     "# hdr(X-Forwarded-For) 는 머리 값으로 해시하고, 머리가 없는 요청(CDN 을 거치지 않은 요청)은 roundrobin 으로 보낸다",
     setup("app 9101 s1; app 9102 s2; app 9103 s3\n" + put('/srv/lab/cdn.py', CDN_PY) + "\n(setsid python3 /srv/lab/cdn.py </dev/null >/dev/null 2>&1 &); waitport 8000",
           HEAD + "frontend web\n    bind *:8080\n    default_backend app\n\nbackend app\n    balance source\n"
           "    server s1 127.0.0.1:9101 check\n    server s2 127.0.0.1:9102 check\n    server s3 127.0.0.1:9103 check\n"),
     [OK0,
      # 손님 25명(서버 3의 배수가 아님)을 둘째 바퀴는 거꾸로 보낸다. roundrobin·leastconn 은 둘째 바퀴에 서버가 어긋나 실패한다(직접 확인)
      chk('CDN 을 거친 손님 25명이 두 번(순서를 바꿔) 모두 같은 서버로 간다',
          ONE + 'out=$(for k in "seq 11 35" "seq 35 -1 11"; do for i in $($k); do echo "$i $(curl -s --max-time 3 --interface 127.0.0.$i localhost:8000/)"; done; done); '
          '[ "$(echo "$out" | grep -Ec " s[123]$")" = 50 ] && [ "$(echo "$out" | sort -u | wc -l)" = 25 ]'),
      chk('24명이 s1·s2·s3 에 나뉜다 (서버마다 3명 이상)',
          ONE + 'out=$(for i in $(seq 11 34); do curl -s --max-time 3 --interface 127.0.0.$i localhost:8000/; done); '
          'for s in s1 s2 s3; do [ "$(echo "$out" | grep -cx $s)" -ge 3 ] || exit 1; done')])

# ---------- 2 hash-type consistent
b.nt('내일 서버를 한 대 더해도 손님 대부분이 원래 서버에 남게',
     f'`{C}` 의 backend app 은 `balance source` 로 같은 손님을 같은 서버(s1·s2·s3)에 보냅니다. 내일 s4(`127.0.0.1:9104`, 이미 떠 있음)를 더할 계획인데, '
     '지난번 서버를 더했을 때 **손님 대부분의 서버가 바뀌어** 모두 로그인이 풀렸습니다.\n\n'
     '오늘 backend app 을 고쳐 다시 읽히세요. 바뀐 설정에서는:\n\n'
     '- 같은 손님 주소는 계속 같은 서버로 간다.\n'
     '- 이 설정에 **서버 한 대를 더하거나 빼도**, 그 서버 몫의 손님만 옮겨 가고 나머지는 원래 서버에 남는다.\n'
     '- s4 는 아직 넣지 않는다(내일 할 일입니다). `bind`·`server` 줄의 주소는 그대로 둡니다.\n\n'
     '손님 주소는 `curl -s --interface 127.0.0.23 localhost:8080/` 처럼 고릅니다(127.0.0.11~127.0.0.60). '
     '직접 시험하려면 설정 사본에 s4 를 더하고 포트를 바꿔 HAProxy 를 하나 더 띄워 두 결과를 비교해 보세요. (채점도 그렇게 잽니다.)\n\n' + RELOAD_TXT,
     '설명서의 `hash-type` 을 보세요. 기본 방식(map-based)은 해시를 "서버 수로 나눈 나머지" 처럼 써서 서버 수가 바뀌면 거의 모두 자리가 바뀝니다.',
     f"sed -i 's/    balance source/    balance source\\n    hash-type consistent/' {C}\n{RELOAD}\nsleep 1\n"
     "# 시험: 사본에 s4 를 더해 18080 에 띄우고, 같은 손님 40명이 어디로 가는지 비교한다\n"
     f"sed -e 's/:8080/:18080/' -e '/stats socket/d' -e '/server s3 /a\\    server s4 127.0.0.1:9104 check' {C} > /tmp/t.cfg\n"
     "haproxy -D -f /tmp/t.cfg -p /tmp/t.pid; sleep 1\n"
     "n=0; for i in $(seq 11 50); do [ \"$(curl -s --interface 127.0.0.$i localhost:8080/)\" = \"$(curl -s --interface 127.0.0.$i localhost:18080/)\" ] || n=$((n+1)); done; echo \"moved=$n/40\"\n"
     "kill $(cat /tmp/t.pid)\n\n"
     "# hash-type consistent 는 서버를 원 위의 여러 점에 놓고 손님 해시에 가장 가까운 서버를 고른다. 서버를 더하면 그 서버가 차지한 구간의 손님만 옮겨 간다\n"
     "# 기본 map-based 는 서버 수가 3 에서 4 로 바뀌면 약 3/4 이 자리를 옮긴다. hash-type 을 바꾸는 오늘 한 번은 손님 자리가 섞이므로 한가한 시간에 한다",
     setup("app 9101 s1; app 9102 s2; app 9103 s3; app 9104 s4",
           HEAD + "frontend web\n    bind *:8080\n    default_backend app\n\nbackend app\n    balance source\n"
           "    server s1 127.0.0.1:9101 check\n    server s2 127.0.0.1:9102 check\n    server s3 127.0.0.1:9103 check\n"),
     [OK0,
      chk('지금은 s1·s2·s3 만 쓰고, 같은 손님은 두 번 모두 같은 서버로 간다',
          ONE + 'out=$(for k in 1 2; do for i in $(seq 11 40); do echo "$i $(curl -s --max-time 3 --interface 127.0.0.$i localhost:8080/)"; done; done); '
          '[ "$(echo "$out" | grep -Ec " s[123]$")" = 60 ] && [ "$(echo "$out" | sort -u | wc -l)" = 30 ] && [ "$(echo "$out" | cut -d" " -f2 | sort -u | wc -l)" -ge 2 ]'),
      chk('이 설정 사본에 s4 를 더하면 손님 40명 가운데 옮겨 가는 손님이 16명 이하다',
          f'T=/var/tmp/.lab_t; rm -f $T.pid; sed -e "s/:8080/:18080/" -e "/stats socket/d" -e "/server s3 /a\\    server s4 127.0.0.1:9104 check" {C} > $T.cfg && '
          'haproxy -D -f $T.cfg -p $T.pid && sleep 0.8 && n=0 && m=0 && for i in $(seq 11 50); do a=$(curl -s --max-time 3 --interface 127.0.0.$i localhost:8080/); '
          'c=$(curl -s --max-time 3 --interface 127.0.0.$i localhost:18080/); [ "$a" = "$c" ] || n=$((n+1)); [ "$c" = s4 ] && m=$((m+1)); done; '
          'kill $(cat $T.pid) 2>/dev/null; rm -f $T.cfg $T.pid; [ "$n" -le 16 ] && [ "$m" -ge 1 ]')])

# ---------- 3 check 없는 주 서버와 backup
SVC = r'''#!/bin/sh
# 실습 서버 끄고 켜기: svc stop s1 / svc start s1
n=${2#s}; case "$1" in
stop) pkill -f "^python3 /srv/lab/app.py 910$n " ;;
start) pgrep -f "^python3 /srv/lab/app.py 910$n " >/dev/null || (setsid python3 /srv/lab/app.py 910$n s$n </dev/null >/dev/null 2>&1 &); sleep 0.3 ;;
esac
'''
b.nt('예비 서버가 있는데도 주 서버가 모두 죽자 503 만 나왔다',
     f'`{C}` 의 backend app 에는 주 서버 s1·s2 와, 둘이 모두 쓸 수 없을 때만 받는 예비 서버 s3(`backup`)가 있습니다. 어젯밤 s1·s2 가 함께 죽었는데 '
     '**s3 는 멀쩡했는데도 손님은 몇 분 동안 503 만** 받았습니다.\n\n'
     '원인을 찾아 backend app 을 고치고 다시 읽히세요.\n\n'
     '- s1·s2 가 모두 죽으면 **10초 안에** s3 가 손님 요청에 응답한다.\n'
     '- s1·s2 가 살아 있을 때는 s3 가 손님을 받지 않는다(s3 를 주 서버로 바꾸면 안 됩니다).\n\n'
     '서버 끄고 켜기: `/srv/lab/svc stop s1`, `/srv/lab/svc start s1`. 서버 상태 보기: `echo "show stat" | nc -U /run/haproxy.sock | cut -d, -f1,2,18`\n\n' + RELOAD_TXT,
     '`show stat` 의 상태 칸에서 s1·s2 가 무엇으로 보이는지 보세요. HAProxy 가 서버를 DOWN 으로 바꾸는 것은 무엇이 실패했을 때인가요?',
     f"sed -i -E 's/^( *server s[12] 127\\.0\\.0\\.1:910[12])$/\\1 check inter 1s/' {C}\n{RELOAD}\nsleep 1\n"
     "/srv/lab/svc stop s1; /srv/lab/svc stop s2; sleep 4\n"
     "curl -s localhost:8080/    # s3\n"
     "/srv/lab/svc start s1; /srv/lab/svc start s2\n\n"
     "# backup 은 주 서버가 모두 DOWN 일 때만 쓰인다. check 가 없는 서버는 헬스체크를 하지 않아 상태가 늘 'no check'(UP 취급)라, 죽어도 DOWN 이 되지 않는다\n"
     "# 그래서 HAProxy 는 죽은 주 서버에 계속 연결을 시도하다 503 을 낸다. 주 서버에 check 를 붙이면 몇 초 안에 DOWN 이 되고 backup 이 받는다",
     setup("app 9101 s1; app 9102 s2; app 9103 s3\n" + put('/srv/lab/svc', SVC) + "\nchmod 755 /srv/lab/svc",
           HEAD + "frontend web\n    bind *:8080\n    default_backend app\n\nbackend app\n"
           "    server s1 127.0.0.1:9101\n    server s2 127.0.0.1:9102\n    server s3 127.0.0.1:9103 backup check\n"),
     [OK0,
      chk('s1·s2 가 살아 있으면 두 서버가 나눠 받고 s3 는 받지 않는다',
          '/srv/lab/svc start s1; /srv/lab/svc start s2; ' + ONE + 'end=$(( $(date +%s) + 8 )); ok=0; while [ $(date +%s) -lt $end ]; do out=$(for i in 1 2 3 4 5 6; do curl -s --max-time 1 localhost:8080/; done); '
          '[ "$(echo "$out" | grep -cx "s[12]")" = 6 ] && echo "$out" | grep -qx s1 && echo "$out" | grep -qx s2 && ok=1 && break; sleep 0.25; done; [ $ok = 1 ]'),
      chk('s1·s2 를 끄면 10초 안에 s3 가 모든 요청에 200 으로 응답한다',
          '/srv/lab/svc stop s1; /srv/lab/svc stop s2; end=$(( $(date +%s) + 10 )); ok=0; while [ $(date +%s) -lt $end ]; do out=$(for i in 1 2 3 4; do curl -s --max-time 0.5 -w "%{http_code}\\n" localhost:8080/; done); '
          '[ "$(echo "$out" | grep -cx s3)" = 4 ] && [ "$(echo "$out" | grep -cx 200)" = 4 ] && ok=1 && break; sleep 0.25; done; /srv/lab/svc start s1; /srv/lab/svc start s2; [ $ok = 1 ]'),
      chk('s3 는 여전히 backup 이다', 'echo "show stat" | nc -U -w1 /run/haproxy.sock | awk -F, \'$1=="app" && $2=="s3" {print $21}\' | grep -qx 1')])

# ---------- 4 손님이 보낸 X-Forwarded-For
b.nt('option forwardfor 를 켰는데 앱이 손님이 꾸민 주소를 믿는다',
     'HAProxy(8080)는 인터넷에서 손님을 바로 받는 맨 앞 장비이고, 뒤 앱은 `X-Forwarded-For` 머리의 **첫 값**을 손님 주소로 기록합니다(차단·로그인 기록에 씀). '
     'frontend 에 `option forwardfor` 가 있는데도, 보안 점검에서 손님이 `X-Forwarded-For: 10.0.0.1` 을 직접 붙여 보내면 앱이 그 주소를 손님 주소로 기록하는 것이 드러났습니다.\n\n'
     f'`{C}` 를 고쳐 다시 읽히세요. 뒤 서버가 받는 `X-Forwarded-For` 는 손님이 무엇을 보내든(머리 이름의 대소문자가 달라도) **값이 하나뿐이고 그 값이 실제 손님 주소**여야 합니다.\n\n'
     '뒤 서버가 받은 값 보기: `curl -s -H "X-Forwarded-For: 10.0.0.1" --interface 127.0.0.23 localhost:8080/whoami` (머리가 여러 줄이면 `|` 로 이어 보입니다)\n\n' + RELOAD_TXT,
     '`/whoami` 결과에 값이 몇 개 보이는지, 어느 것이 HAProxy 가 붙인 것인지 보세요. option forwardfor 는 손님이 보낸 머리를 어떻게 다루나요? 요청 머리를 지우거나 바꾸는 `http-request` 규칙이 있습니다.',
     f"sed -i 's/^    option forwardfor$/    http-request del-header X-Forwarded-For\\n    option forwardfor/' {C}\n{RELOAD}\nsleep 1\n"
     "curl -s -H 'X-Forwarded-For: 10.0.0.1' --interface 127.0.0.23 localhost:8080/whoami    # s1 xff=127.0.0.23\n\n"
     "# option forwardfor 는 손님이 보낸 X-Forwarded-For 를 지우지 않고 자기 값을 한 줄 더 붙인다. 첫 값을 믿는 앱은 손님이 꾸민 값을 쓰게 된다\n"
     "# 맨 앞 장비라면 먼저 손님 머리를 지우고(del-header, 이름은 대소문자를 가리지 않음) 붙이거나, http-request set-header X-Forwarded-For %[src] 로 덮어쓴다",
     setup("app 9101 s1; app 9102 s2",
           HEAD + "frontend web\n    bind *:8080\n    option forwardfor\n    default_backend app\n\nbackend app\n"
           "    server s1 127.0.0.1:9101 check\n    server s2 127.0.0.1:9102 check\n"),
     [OK0,
      chk('손님이 X-Forwarded-For 를 보내지 않으면 실제 주소 하나가 간다',
          ONE + 'r=$(curl -s --max-time 3 --interface 127.0.0.31 localhost:8080/whoami); echo "$r" | grep -Eqx "s[12] xff=127\\.0\\.0\\.31"'),
      chk('손님이 꾸민 X-Forwarded-For 를 보내도 실제 주소 하나만 간다',
          ONE + 'for i in 1 2; do r=$(curl -s --max-time 3 --interface 127.0.0.32 -H "X-Forwarded-For: 10.0.0.1" localhost:8080/whoami); echo "$r" | grep -Eqx "s[12] xff=127\\.0\\.0\\.32" || exit 1; '
          'r=$(curl -s --max-time 3 --interface 127.0.0.33 -H "x-forwarded-for: 10.0.0.2, 10.0.0.3" -H "X-FORWARDED-FOR: 10.0.0.4" localhost:8080/whoami); echo "$r" | grep -Eqx "s[12] xff=127\\.0\\.0\\.33" || exit 1; done')])

# ---------- 5 통계 화면 잠그고 관리 기능으로 MAINT
PW = 'Lb-ops-2026'
b.nt('바깥에 열린 통계 화면을 잠그고, 그 화면에서 서버 한 대를 점검 모드로',
     f'보안 점검에서 HAProxy 통계 화면(`listen stats`, 포트 8404, 주소 `/haproxy`)이 **모든 주소에 비밀번호 없이** 열려 있다는 지적을 받았습니다. 이 HAProxy 에는 관리 소켓이 없어서, 운영자는 통계 화면에서 서버를 점검 모드로 넣고 싶어 합니다.\n\n'
     f'`{C}` 를 고쳐 다시 읽힌 뒤, 아래를 모두 만족하게 하세요.\n\n'
     '1. 통계 화면은 **127.0.0.1 에서만** 받는다(다른 주소의 8404 로는 연결되지 않는다). 주소 `/haproxy` 는 그대로.\n'
     f'2. 사용자 `ops`, 비밀번호 `{PW}` 를 넣어야 볼 수 있다(없으면 401).\n'
     '3. 그 화면의 **관리 기능**을 켜고, **화면으로** backend app 의 s2 를 점검 모드(MAINT)로 넣는다. 다시 읽기는 MAINT 를 풀므로 설정을 다 고친 뒤에 넣습니다.\n'
     '4. 관리 소켓(`stats socket`)을 더하거나, 설정 파일에 s2 를 `disabled` 로 적지 않는다.\n\n'
     '브라우저가 없으니 화면 조작은 curl 로 폼을 보냅니다: 화면 HTML 에서 `<form` 부분을 보면 보내는 칸 이름(`s`, `action`, `b`)과 값이 있습니다. 예: `curl -u 사용자:비밀번호 -d "s=서버&action=동작&b=백엔드" http://127.0.0.1:8404/haproxy`. '
     '상태는 주소 끝에 `;csv` 를 붙여 CSV 로 볼 수 있습니다(18번째 칸이 상태).\n\n' + RELOAD_TXT,
     '`bind` 에 주소를 적으면 그 주소에서만 받습니다. 비밀번호는 `stats auth`, 관리 기능은 `stats admin if 조건` 입니다(127.0.0.1 에서만 받으니 조건은 `TRUE` 나 `LOCALHOST` 로 충분). '
     '관리 기능을 켜면 화면 HTML 에 서버 선택 칸과 동작 목록(`maint`, `ready` 등)이 생깁니다.',
     f"sed -i -e 's/^    bind \\*:8404$/    bind 127.0.0.1:8404/' -e 's#^    stats uri /haproxy$#    stats uri /haproxy\\n    stats auth ops:{PW}\\n    stats admin if LOCALHOST#' {C}\n{RELOAD}\nsleep 1\n"
     f"curl -s -u ops:{PW} -d 's=s2&action=maint&b=app' -o /dev/null -w '%{{http_code}}\\n' http://127.0.0.1:8404/haproxy    # 303 (;st=DONE 로 돌려보냄)\n"
     f"curl -s -u ops:{PW} 'http://127.0.0.1:8404/haproxy;csv' | cut -d, -f1,2,18 | grep '^app,'\n\n"
     "# bind *:8404 는 모든 주소에서 받는다. 127.0.0.1 로 좁히면 같은 컴퓨터(또는 ssh 터널)에서만 볼 수 있다\n"
     "# stats admin 은 화면에서 서버 상태를 바꾸는 권한이라 반드시 비밀번호(stats auth)와 함께 켠다. 화면·소켓으로 바꾼 상태는 다시 읽으면 사라진다",
     setup("app 9101 s1; app 9102 s2; app 9103 s3",
           "defaults\n    mode http\n    timeout connect 1s\n    timeout client 10s\n    timeout server 10s\n\n"
           "frontend web\n    bind *:8080\n    default_backend app\n\nbackend app\n"
           "    server s1 127.0.0.1:9101 check\n    server s2 127.0.0.1:9102 check\n    server s3 127.0.0.1:9103 check\n\n"
           "listen stats\n    bind *:8404\n    stats enable\n    stats uri /haproxy\n"),
     [OK0,
      chk('통계 화면은 비밀번호가 없거나 틀리면 거절되고, 맞는 비밀번호로만 열린다',
          f'[ "$(curl -s --max-time 3 -o /dev/null -w "%{{http_code}}" http://127.0.0.1:8404/haproxy)" = 401 ] && [ "$(curl -s --max-time 3 -o /dev/null -w "%{{http_code}}" -u ops:{PW} http://127.0.0.1:8404/haproxy)" = 200 ] '
          f'&& [ "$(curl -s --max-time 3 -o /dev/null -w "%{{http_code}}" -u ops:wrong http://127.0.0.1:8404/haproxy)" = 401 ]'),
      chk('127.0.0.1 이 아닌 주소의 8404 로는 연결되지 않는다',
          'for a in 127.0.0.2 $(hostname -I 2>/dev/null); do c=$(curl -s --max-time 2 -o /dev/null -w "%{http_code}" http://$a:8404/haproxy); [ "$c" = 000 ] || exit 1; done'),
      chk('s2 만 MAINT 이고, 설정 파일에는 disabled·stats socket 이 없다',
          f'! sed "s/#.*//" {C} | grep -Eq "(^|[[:space:]])disabled([[:space:]]|$)|stats[[:space:]]+socket" && '
          f'csv=$(curl -s --max-time 3 -u ops:{PW} "http://127.0.0.1:8404/haproxy;csv") && '
          'echo "$csv" | awk -F, \'$1=="app" && $2=="s2" {print $18}\' | grep -qx MAINT && '
          '[ "$(echo "$csv" | awk -F, \'$1=="app" && ($2=="s1" || $2=="s3") && $18 ~ /^UP/\' | wc -l)" = 2 ]'),
      chk('손님 요청은 s1·s3 만 받는다', 'out=$(for i in 1 2 3 4 5 6; do curl -s --max-time 2 localhost:8080/; done); [ "$(echo "$out" | grep -cx "s[13]")" = 6 ]')])

# ---------- 6 로그 타이머
GEN_PY = r'''# 손님 흉내: 세 경로에 요청을 보낸다. 느린 손님은 머리를 두 번에 나눠 보낸다
import socket, sys, threading, time
paths = sys.argv[1:4]  # 느린 서버, 줄 서는 서버, 느린 손님
def req(path, slow_client=False):
    s = socket.create_connection(('127.0.0.1', 8080))
    s.sendall(('GET %s HTTP/1.1\r\nHost: shop\r\n' % path).encode())
    if slow_client:
        time.sleep(1.3)
    s.sendall(b'Connection: close\r\n\r\n')
    while s.recv(4096):
        pass
    s.close()
ts = []
for i in range(2):
    ts.append(threading.Thread(target=req, args=(paths[0] + '/%d' % i,)))
for i in range(4):
    ts.append(threading.Thread(target=req, args=(paths[1] + '/%d' % i,)))
for i in range(2):
    ts.append(threading.Thread(target=req, args=(paths[2] + '/%d' % i, True)))
for t in ts:
    t.start()
for t in ts:
    t.join()
'''
TIMERS_SETUP = (put('/srv/lab/logd.py', LOGD_PY) + "\n" + put('/srv/lab/gen.py', GEN_PY) + "\n"
                "(setsid python3 /srv/lab/logd.py </dev/null >/dev/null 2>&1 &); sleep 0.3\n"
                # 세 백엔드에 원인(느린 서버 Tr, 줄 서기 Tw, 느린 손님 TR)을 무작위로 배정한다
                "set -- $(printf 'cart\\npay\\nsearch\\n' | shuf | tr '\\n' ' ')\n"
                "echo \"$1 Tr\" > /var/tmp/.lab_cause; echo \"$2 Tw\" >> /var/tmp/.lab_cause; echo \"$3 TR\" >> /var/tmp/.lab_cause\n"
                "P1=9101; P2=9102; P3=9103\n"
                "for be in cart pay search; do case $be in $1) app $P1 $be 1.2;; $2) app $P2 $be 0.4;; $3) app $P3 $be;; esac; done\n"
                "sv() { case $1 in $X1) echo \"server ${1}1 127.0.0.1:9101\";; $X2) echo \"server ${1}1 127.0.0.1:9102 maxconn 1\";; *) echo \"server ${1}1 127.0.0.1:9103\";; esac; }\n"
                "X1=$1; X2=$2\n"
                "{ printf 'global\\n    log 127.0.0.1:5140 local0\\n\\ndefaults\\n    mode http\\n    log global\\n    option httplog\\n    timeout connect 1s\\n    timeout client 10s\\n    timeout server 10s\\n    timeout queue 10s\\n\\n'\n"
                "  printf 'frontend web\\n    bind *:8080\\n    use_backend %%[path,field(2,/)]\\n\\n'\n"
                "  for be in cart pay search; do printf 'backend %s\\n    %s\\n\\n' $be \"$(sv $be)\"; done; } > " + C + "\n"
                f"haproxy -D -f {C} -p /run/haproxy.pid; sleep 1\n"
                "python3 /srv/lab/gen.py /$1 /$2 /$3; sleep 0.5\n"
                f"cp {LOG} /var/tmp/.lab_log")
TIMERS_ANS = r'''awk -v F=/var/tmp/.lab_cause 'BEGIN { while ((getline l < F) > 0) { split(l, a, " "); c[a[1]] = a[2] } }
{ for (i = 1; i <= NF; i++) if ($i ~ /^[0-9-]+\/[0-9-]+\/[0-9-]+\/[0-9-]+\/[0-9-]+$/) break; if (i > NF) next;
  split($(i-1), bs, "/"); be = bs[1]; if (!(be in c)) next; split($i, t, "/");
  k = (c[be] == "TR") ? 1 : (c[be] == "Tw") ? 2 : 4; if (!(be in m) || t[k] + 0 > m[be]) m[be] = t[k] + 0 }
END { for (be in m) print be, c[be], m[be] }' /var/tmp/.lab_log | sort'''
b.nt('요청 로그의 타이머로 어디서 느렸는지 가르기',
     f'쇼핑몰의 세 경로(`/cart`·`/pay`·`/search`, 경로마다 backend 가 따로 있음)가 모두 "느리다" 는 신고가 들어왔습니다. 방금 들어온 요청들의 HAProxy 로그가 `{LOG}` 에 있습니다(`option httplog`). 한 줄은 이렇게 생겼습니다.\n\n'
     '```\n... web home/home1 0/0/0/1203/1204 200 120 - - ---- 3/3/1/1/0 0/0 "GET /home/0 HTTP/1.1"\n```\n\n'
     '`0/0/0/1203/1204` 가 밀리초 타이머 `TR/Tw/Tc/Tr/Ta` 입니다. TR 은 손님의 요청 머리를 다 받기까지, Tw 는 서버 자리가 날 때까지 줄에서 기다린 시간, Tc 는 서버에 연결하기까지, Tr 은 서버가 응답 머리를 보내기까지, Ta 는 전체 시간입니다.\n\n'
     '세 backend 는 원인이 서로 다릅니다: 하나는 **서버가 느리고**, 하나는 **서버 연결 수 한도 때문에 줄을 서고**, 하나는 **손님이 요청을 느리게 보냅니다**. '
     '로그를 읽고 `/tmp/timers.txt` 에 backend 마다 한 줄씩 `backend이름 타이머 값` 을 쓰세요. 타이머는 그 backend 를 느리게 만든 것(`TR`·`Tw`·`Tc`·`Tr` 가운데 하나, 대소문자 그대로), '
     '값은 그 backend 의 로그 줄들 가운데 **그 타이머의 가장 큰 값**(밀리초 숫자)입니다. 예: `home Tr 1203`',
     '줄마다 `backend/server` 칸 바로 뒤가 타이머 칸입니다. `awk` 로 backend 이름과 타이머 칸을 뽑아 `/` 로 나눠 보세요. 손님이 느린 경우는 서버가 일하기 **전** 단계의 타이머가 커집니다.',
     f"grep -oE '[a-z]+/[a-z]+1 [0-9/-]+' {LOG}    # backend/server 와 TR/Tw/Tc/Tr/Ta\n"
     "# 예: search 는 Tw, cart 는 TR, pay 는 Tr 가 크다면(실습마다 다르다) 각 타이머의 가장 큰 값을 뽑는다\n"
     f"awk '{{for(i=1;i<=NF;i++) if($i ~ /^[0-9-]+\\/[0-9-]+\\/[0-9-]+\\/[0-9-]+\\/[0-9-]+$/) break; split($(i-1),b,\"/\"); split($i,t,\"/\"); "
     "for(k=1;k<=4;k++) if(t[k]+0>m[b[1],k]) m[b[1],k]=t[k]+0; be[b[1]]=1} "
     "END{split(\"TR Tw Tc Tr\",n,\" \"); for(x in be){bk=1; for(k=2;k<=4;k++) if(m[x,k]>m[x,bk]) bk=k; print x, n[bk], m[x,bk]}}' "
     f"{LOG} > /tmp/timers.txt\ncat /tmp/timers.txt\n\n"
     "# Tr 이 크면 서버가 느리다(서버를 본다). Tw 가 크면 maxconn·대기열 때문에 줄을 섰다(한도나 서버 수를 본다)\n"
     "# TR 이 크면 손님이 요청을 늦게 보냈다(서버 탓이 아니다. 느린 손님은 timeout http-request 로 끊는다). Ta 만 보고 서버를 탓하지 않는다",
     setup(TIMERS_SETUP, None, start=False),
     [chk('세 backend 의 원인 타이머가 맞다',
          f'[ -s /tmp/timers.txt ] && [ "$(awk \'NF>0{{print $1, $2}}\' /tmp/timers.txt | sort)" = "$({TIMERS_ANS} | awk \'{{print $1, $2}}\')" ]'),
      chk('세 타이머 값이 로그의 가장 큰 값과 같다',
          f'[ "$(awk \'NF>0{{print $1, $2, $3+0}}\' /tmp/timers.txt | sort)" = "$({TIMERS_ANS})" ] && [ "$({TIMERS_ANS} | wc -l)" = 3 ]')])

# ---------- 7 choice: weight 와 backup
b.choice('무게가 다른 주 서버 둘과 예비 서버 하나',
         '다음 backend 에서 a 가 헬스체크에 떨어져 DOWN 이 되었습니다(b 와 c 는 UP). 그 뒤 새 요청은 어떻게 나뉠까요?\n\n'
         '```\nbackend app\n    balance roundrobin\n    server a 10.0.0.1:80 weight 3 check\n    server b 10.0.0.2:80 weight 1 check\n    server c 10.0.0.3:80 weight 2 check backup\n```',
         'backup 서버가 언제 요청을 받기 시작하는지와, weight 가 무엇끼리의 비율인지 생각해 보세요.',
         ['b 가 모든 요청을 받고 c 는 여전히 받지 않는다',
          'b 와 c 가 무게대로 1:2 로 나눠 받는다',
          'a 의 몫(3)이 c 로 가서 b 와 c 가 1:3 으로 받는다',
          'c 가 모든 요청을 받고 b 는 남은 몫만 받는다'], 0,
         'backup 서버는 backup 이 아닌 서버가 **모두** 쓸 수 없을 때만 요청을 받습니다. b 가 UP 이므로 c 는 계속 쉬고, 남은 주 서버 b 가 모든 요청을 받습니다. '
         'weight 는 같은 무리(주 서버끼리, 또는 backup 끼리) 안에서의 비율이라 a 의 몫이 c 로 넘어가지 않습니다. c 의 weight 2 는 c 가 다른 backup 과 함께 쓰일 때(`option allbackups`)에나 의미가 있습니다. '
         '그래서 주 서버 한 대가 빠지면 남은 주 서버가 그 부하를 다 받아도 버티는지 미리 따져야 합니다.')

# ---------- 8 fill: option forwardfor except
b.fill('같은 서버의 사이드카에서 온 요청에는 X-Forwarded-For 를 붙이지 않기',
       '뒤 서버 앞의 사이드카 프록시가 같은 컴퓨터(127.0.0.1)에서 HAProxy 로 요청을 보내면서 이미 원래 손님 주소를 `X-Forwarded-For` 로 붙여 옵니다. 이 요청에 HAProxy 가 `127.0.0.1` 을 또 붙이지 않게 하려고 합니다. 빈칸을 채우세요.',
       'option forwardfor 뒤에 "이 대역에서 온 요청은 빼고" 라는 뜻의 낱말과 대역을 적습니다.',
       'frontend web\n    bind *:8080\n    option forwardfor {0} 127.0.0.0/8\n    default_backend app',
       ['except', 'if-none', 'unless', 'header'], [0],
       '`option forwardfor except 127.0.0.0/8` 은 출발 주소가 그 대역인 요청에는 머리를 붙이지 않습니다. `if-none` 은 손님 요청에 이미 머리가 있으면 붙이지 않는 옵션이라 출발지와 상관없이 꾸민 머리도 그대로 믿게 됩니다. '
       '`header` 는 머리 이름을 바꾸는 옵션(`header X-Client-IP`)이고, `unless` 는 이 옵션의 낱말이 아닙니다(acl 조건에 쓰는 말).')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# 손님의 실제 주소는 CDN 이 붙인 X-Forwarded-For 헤더에 있다. 그 값으로 서버를 고른다
```edit /srv/haproxy/haproxy.cfg
 backend app
-    balance source
+    balance hdr(X-Forwarded-For)
     server s1 127.0.0.1:9101 check
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
sleep 1; for i in 11 12 13 14 15 16; do echo "$i $(curl -s --interface 127.0.0.$i localhost:8000/)"; done

# CDN 이 HAProxy 에 새로 연결하므로 출발 주소는 늘 CDN(127.0.0.1)이고, source 해시는 모든 손님에게 같은 값이 된다
# hdr(X-Forwarded-For) 는 머리 값으로 해시하고, 머리가 없는 요청(CDN 을 거치지 않은 요청)은 roundrobin 으로 보낸다''',
    2: '''# 기본 방식은 해시를 서버 수로 나눈 나머지로 고르므로, 서버 수가 바뀌면 거의 모두 자리를 옮긴다.
# consistent 는 더해진 서버 몫의 손님만 옮긴다
```edit /srv/haproxy/haproxy.cfg
     balance source
+    hash-type consistent
     server s1 127.0.0.1:9101 check
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
for i in 11 12 13 14 15 16; do echo "$i $(curl -s --interface 127.0.0.$i localhost:8080/)"; done    # 여러 번 해도 손님마다 같은 서버다

# hash-type consistent 는 서버를 원 위의 여러 점에 놓고 손님 해시에 가장 가까운 서버를 고른다. 서버를 더하면 그 서버가 차지한 구간의 손님만 옮겨 간다
# 기본 map-based 는 서버 수가 3 에서 4 로 바뀌면 약 3/4 이 자리를 옮긴다. hash-type 을 바꾸는 오늘 한 번은 손님 자리가 섞이므로 한가한 시간에 한다''',
    3: '''# check 가 없으면 서버가 죽어도 HAProxy 는 모른다. 주 서버가 DOWN 이 되어야 backup 이 나선다
```edit /srv/haproxy/haproxy.cfg
 backend app
-    server s1 127.0.0.1:9101
-    server s2 127.0.0.1:9102
+    server s1 127.0.0.1:9101 check inter 1s
+    server s2 127.0.0.1:9102 check inter 1s
     server s3 127.0.0.1:9103 backup check
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
/srv/lab/svc stop s1; /srv/lab/svc stop s2; sleep 4; curl -s localhost:8080/; /srv/lab/svc start s1; /srv/lab/svc start s2    # s3

# backup 은 주 서버가 모두 DOWN 일 때만 쓰인다. check 가 없는 서버는 헬스체크를 하지 않아 상태가 늘 'no check'(UP 취급)라, 죽어도 DOWN 이 되지 않는다
# 그래서 HAProxy 는 죽은 주 서버에 계속 연결을 시도하다 503 을 낸다. 주 서버에 check 를 붙이면 몇 초 안에 DOWN 이 되고 backup 이 받는다''',
    4: '''# 손님이 보낸 값을 먼저 지운다. 그러면 forwardfor 가 붙이는 실제 주소만 남는다
```edit /srv/haproxy/haproxy.cfg
     bind *:8080
+    http-request del-header X-Forwarded-For
     option forwardfor
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
sleep 1; curl -s -H 'X-Forwarded-For: 10.0.0.1' --interface 127.0.0.23 localhost:8080/whoami    # s1 xff=127.0.0.23

# option forwardfor 는 손님이 보낸 X-Forwarded-For 를 지우지 않고 자기 값을 한 줄 더 붙인다. 첫 값을 믿는 앱은 손님이 꾸민 값을 쓰게 된다
# 맨 앞 장비라면 먼저 손님 머리를 지우고(del-header, 이름은 대소문자를 가리지 않음) 붙이거나, http-request set-header X-Forwarded-For %[src] 로 덮어쓴다''',
    5: '''# 이 컴퓨터에서만 열리게 좁히고, 비밀번호를 걸고, 화면에서 서버 상태를 바꿀 수 있게 한다
```edit /srv/haproxy/haproxy.cfg
 listen stats
-    bind *:8404
+    bind 127.0.0.1:8404
     stats enable
     stats uri /haproxy
+    stats auth ops:Lb-ops-2026
+    stats admin if LOCALHOST
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
sleep 1; curl -s -u ops:Lb-ops-2026 -d 's=s2&action=maint&b=app' -o /dev/null -w '%{http_code}\\n' http://127.0.0.1:8404/haproxy    # 303 (;st=DONE 로 돌려보냄)
curl -s -u ops:Lb-ops-2026 'http://127.0.0.1:8404/haproxy;csv' | cut -d, -f1,2,18 | grep '^app,'

# bind *:8404 는 모든 주소에서 받는다. 127.0.0.1 로 좁히면 같은 컴퓨터(또는 ssh 터널)에서만 볼 수 있다
# stats admin 은 화면에서 서버 상태를 바꾸는 권한이라 반드시 비밀번호(stats auth)와 함께 켠다. 화면·소켓으로 바꾼 상태는 다시 읽으면 사라진다''',
    6: EX + '''# backend 이름 뒤의 TR/Tw/Tc/Tr/Ta 를 backend 별로 모아 본다
grep -oE '(cart|pay|search)/[a-z0-9]+ [0-9/-]+' /var/log/haproxy.log | sort

# backend 마다 유난히 큰 칸이 하나씩 있다. 첫째 칸은 TR, 둘째는 Tw, 넷째는 Tr 이다(다섯째 Ta 는 모두 더한 전체 시간이라 뺀다).
# 그 칸에서 가장 큰 값을 골라 적는다
cat > /tmp/timers.txt <<'EOF'
pay TR 1306
cart Tw 1243
search Tr 1210
EOF

# Tr 이 크면 서버가 느리다(서버를 본다). Tw 가 크면 maxconn·대기열 때문에 줄을 섰다(한도나 서버 수를 본다)
# TR 이 크면 손님이 요청을 늦게 보냈다(서버 탓이 아니다. 느린 손님은 timeout http-request 로 끊는다). Ta 만 보고 서버를 탓하지 않는다''',
})

if __name__ == '__main__':
    preview(b)
