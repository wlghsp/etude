import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1497: 로드밸런서 단원 143(장애 대응) 실습 — 단원 143, 세트 1473(Nginx 장애 손연습) 뒤에 둔다. 실습 5개 + 객관식 1 + 빈칸 1(실습 71%).
# 근거: 단원 143 은 98(상황집)·1226·1451(HAProxy 장애 손연습)·1473(Nginx 장애) 네 세트다(2026-12-18 조정자 배정: 진짜 HAProxy 로 새 장애 손연습 하나 더).
# 샌드박스 linux(etude-linux): 진짜 haproxy 2.4 와 openssl 3.0. 뒤 서버·DB·느린 손님은 python3 표준 라이브러리 흉내. 학습자는 root. 기준값은 /var/tmp/.lab* (위협 모델 안). 채점은 dash.
# 비교한 세트: 98(503 포트 오타·DOWN 찾기·cannot bind·L7 404·-sf), 1226(헬스체크 Host·규칙 순서·리다이렉트 루프·뒤 서버 HTTPS·큰 쿠키 400·observe layer7),
#   1451(종료 상태로 503 가르기·maxconn+timeout queue·allbackups·chroot·hard-stop-after·init-addr·헬스 로그), 1473(Nginx 502·404·proxy_pass·worker_connections·499/504),
#   1025(쿠키·redispatch·느린 서버 끊기·maxconn 1), 1112:4·5(IP 당 연결 수·느린 머리 timeout http-request), 1023(TLS 끝내기·PEM 합치기·인증서 바꾸기),
#   566·803·811(openssl 로 인증서 읽기·만료·이름 불일치), 788(앱 쪽 타임아웃·풀 분리), 1225(drain·slowstart).
# 새 각도: 의존 서비스(DB)까지 보는 헬스체크가 DB 장애 때 서버를 모두 DOWN 으로 만드는 연쇄(살아 있음 점검으로 바꾸기),
#   멈춘 서버 하나 때문에 1/3 이 오래 걸릴 때 GET 만 다른 서버로 다시 보내고 POST 는 두 번 가지 않게(retry-on·redispatch·disable-l7-retry),
#   인증서 폴더에 남은 만료된 옛 인증서가 뽑히고 새 도메인은 기본 인증서를 받는 SNI 장애(사내 CA 로 새 인증서 발급),
#   느린 업로드 손님이 global maxconn 을 다 써서 다른 frontend 까지 멈추는 장애(frontend maxconn 으로 칸막이),
#   서버 쪽 keep-alive 가 HAProxy 보다 짧아 다시 쓴 연결에서 응답 없이 끊기는 장애(http-server-close 또는 empty-response 재시도).
#   퀴즈: 어떤 실패면 POST 를 다시 보내도 안전한가, 인증서가 곧 만료되는지 보는 openssl 옵션.


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


C = "/srv/haproxy/haproxy.cfg"
SOCK = "/run/haproxy.sock"

APP_PY = r'''# 실습용 작은 HTTP 서버: python3 app.py 포트 이름
#   응답 머리 X-Server 와 본문 첫 낱말이 서버 이름이다. 받은 요청은 처리하기 전에 /var/tmp/.lab_seen.이름 에 "메서드 경로" 로 한 줄씩 적는다
#   /health/live: 이 서버 프로세스가 제대로 도는지(고장 표시가 있으면 503)
#   /health/ready: 살아 있고 DB(127.0.0.1:9301)에도 붙는지(하나라도 아니면 503)
#   /orders 는 DB 가 필요하다(DB 가 없으면 503 "db down"). 그 밖의 경로는 DB 없이 답한다
#   /srv/lab/flag/broken.이름 이 있으면 고장(헬스체크 503, 요청 500), /srv/lab/flag/hang.이름 이 있으면 헬스체크 말고는 답하지 않고 멈춘다
#   POST /upload 는 본문을 끝까지 받은 뒤 답한다
import os, socket, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
port, name = int(sys.argv[1]), sys.argv[2]
F = '/srv/lab/flag/'
def db_ok():
    try:
        socket.create_connection(('127.0.0.1', 9301), timeout=0.3).close()
        return True
    except OSError:
        return False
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
    def go(self):
        broken = os.path.exists(F + 'broken.' + name)
        if self.path == '/health/live':
            return self.reply(503 if broken else 200, name + (' broken' if broken else ' live'))
        if self.path == '/health/ready':
            ok = not broken and db_ok()
            return self.reply(200 if ok else 503, name + (' ready' if ok else ' not-ready'))
        with open('/var/tmp/.lab_seen.' + name, 'a') as f:
            f.write(self.command + ' ' + self.path + '\n')
        n = int(self.headers.get('Content-Length') or 0)
        while n > 0:
            d = self.rfile.read(min(n, 4096))
            if not d:
                return
            n -= len(d)
        if broken:
            return self.reply(500, name + ' broken')
        if os.path.exists(F + 'hang.' + name):
            time.sleep(600)
        if self.path.startswith('/orders') and not db_ok():
            return self.reply(503, name + ' db down')
        self.reply(200, name + ' ' + self.command + ' ' + self.path)
    do_GET = do_POST = go
ThreadingHTTPServer.daemon_threads = True
ThreadingHTTPServer.request_queue_size = 128
ThreadingHTTPServer(('127.0.0.1', port), H).serve_forever()
'''

DB_PY = r'''# DB 흉내: 127.0.0.1:9301 에서 연결만 받아 준다
import socket
s = socket.socket()
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(('127.0.0.1', 9301))
s.listen(64)
while True:
    c, _ = s.accept()
    c.close()
'''

SVC = r'''#!/bin/sh
# 실습 서버 다루기: svc stop|start 이름 (db, s1, s2, s3)  /  svc break|fix 이름 (고장 내기·고치기)
case "$1" in
stop)
  if [ "$2" = db ]; then pkill -f '^python3 /srv/lab/db.py'; else pkill -f "^python3 /srv/lab/app.py [0-9]+ $2\$"; fi ;;
start)
  if [ "$2" = db ]; then
    pgrep -f '^python3 /srv/lab/db.py' >/dev/null || (setsid python3 /srv/lab/db.py </dev/null >/dev/null 2>&1 &)
  else
    p=$((9100 + ${2#s})); pgrep -f "^python3 /srv/lab/app.py $p $2\$" >/dev/null || (setsid python3 /srv/lab/app.py $p $2 </dev/null >/dev/null 2>&1 &)
  fi
  sleep 0.3 ;;
break) touch /srv/lab/flag/broken.$2 ;;
fix) rm -f /srv/lab/flag/broken.$2 ;;
*) echo "쓰임: svc stop|start|break|fix 이름" >&2; exit 2 ;;
esac
'''

COMMON = r'''umask 022; pkill -x haproxy 2>/dev/null; pkill -f '^python3 /srv/lab/' 2>/dev/null; sleep 0.3
rm -rf /srv/haproxy /srv/lab /tmp/*.txt /var/tmp/.lab* /run/haproxy.pid /run/haproxy.sock; mkdir -p /srv/haproxy /srv/lab/flag
waitport() { i=0; while ! nc -z 127.0.0.1 $1 2>/dev/null && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done; }
app() { (setsid python3 /srv/lab/app.py $1 $2 </dev/null >/dev/null 2>&1 &); waitport $1; }
'''


def setup(body, cfg, post=''):
    # 공통 정리가 /srv/lab 을 지우므로 도우미 스크립트는 정리 뒤에 쓴다
    script = (COMMON + put('/srv/lab/app.py', APP_PY) + '\n' + put('/srv/lab/svc', SVC) + '\nchmod 755 /srv/lab/svc\n' + body + '\n' + put(C, cfg)
              + f'\nhaproxy -D -f {C} -p /run/haproxy.pid; sleep 1\n' + post + '\n')
    return put('/tmp/.lab_c.sh', script) + '; sh /tmp/.lab_c.sh; rc=$?; rm -f /tmp/.lab_c.sh; exit $rc'


VALID = f'haproxy -c -q -f {C}'
RELOAD = f"haproxy -c -f {C} && haproxy -D -f {C} -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)"
RELOAD_TXT = f'설정을 고친 뒤 다시 읽히기: `{RELOAD}`'
ALIVE = ('p=$(cat /run/haproxy.pid 2>/dev/null) && [ -n "$p" ] && [ "$(cat /proc/$p/comm 2>/dev/null)" = haproxy ] && ! awk \'{exit $3!="Z"}\' /proc/$p/stat'
         f' && tr "\\0" " " < /proc/$p/cmdline | grep -q "{C}"')
OK0 = chk('설정이 올바르고 이 설정 파일로 띄운 HAProxy 가 살아 있다', VALID + ' && ' + ALIVE)
STAT = f'echo "show stat" | nc -U -w1 {SOCK} | cut -d, -f1,2,18'

b = SetBuilder(1497, 'HAProxy 장애 손연습 3: DB 따라 모두 DOWN, 멈춘 서버 하나와 두 번 가는 결제, 만료된 옛 인증서와 새 도메인, 느린 업로드가 막은 global maxconn, 짧은 keep-alive',
               '진짜 HAProxy 로 운영 중에 실제로 겪는 장애를 재현하고 고칩니다. DB 까지 확인하는 헬스체크 때문에 DB 장애가 사이트 전체 503 으로 번지는 연쇄, '
               '멈춘 서버 하나 때문에 손님 일부가 오래 기다릴 때 GET 만 다른 서버로 다시 보내고 결제(POST)는 두 번 보내지 않는 재시도, '
               '인증서 폴더에 남은 만료된 옛 인증서와 인증서가 없는 새 도메인(SNI), 느린 업로드 손님이 global maxconn 을 다 써서 다른 서비스까지 멈추는 일, '
               '서버의 keep-alive 가 HAProxy 보다 짧아 다시 쓴 연결이 응답 없이 끊기는 일을 다룹니다.',
               'linux', '로드밸런서', 143, 55, '🚑',
               [{"title": "HAProxy 2.4 설정 설명서: option httpchk", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-option%20httpchk"},
                {"title": "HAProxy 2.4 설정 설명서: retry-on", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-retry-on"},
                {"title": "HAProxy 2.4 설정 설명서: crt(bind)", "url": "https://docs.haproxy.org/2.4/configuration.html#5.1-crt"},
                {"title": "HAProxy 2.4 설정 설명서: maxconn(frontend)", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-maxconn"},
                {"title": "HAProxy 2.4 설정 설명서: HTTP 연결 방식(4)", "url": "https://docs.haproxy.org/2.4/configuration.html#4"},
                {"title": "OpenSSL 3.0 x509 명령", "url": "https://www.openssl.org/docs/man3.0/man1/openssl-x509.html"}], 1497)
b.use_case = 'HAProxy 앞뒤에서 장애가 번질 때 헬스체크·재시도·인증서·연결 한도·keep-alive 가운데 어디가 원인인지 가르고, 같은 일이 다시 번지지 않게 설정으로 막을 수 있어요.'

# ---------- 1 의존 서비스까지 보는 헬스체크
B1 = ("defaults\n    mode http\n    timeout connect 1s\n    timeout client 10s\n    timeout server 5s\n\n"
      "frontend web\n    bind *:8080\n    default_backend app\n\n"
      "backend app\n    option httpchk GET /health/ready\n    default-server check inter 500ms fall 2 rise 2\n"
      "    server s1 127.0.0.1:9101\n    server s2 127.0.0.1:9102\n    server s3 127.0.0.1:9103\n")
b.nt('DB 가 잠깐 내려가자 사이트 전체가 503',
     'DB(127.0.0.1:9301)가 내려가 있는 동안 **모든 요청이 503** 입니다. 주문 화면(`/orders`)은 DB 가 있어야 하지만, 첫 화면(`/`)·상품 화면은 DB 없이도 앱이 답할 수 있습니다. '
     'DB 가 다시 올라와도 몇 초 동안은 503 이 이어집니다. 앱 서버 s1·s2·s3 에 직접 물어보면 모두 멀쩡히 떠 있습니다.\n\n'
     f'`{C}` 를 고쳐 다시 읽히세요.\n\n'
     '- **DB 가 내려가도** 앱 서버는 빠지지 않고 `/` 가 200 이다(주문 화면이 앱의 오류를 내는 것은 괜찮습니다).\n'
     '- **앱 서버 자체가 고장 나면** 그 서버는 2초 안에 빠진다(헬스체크를 끄면 안 됩니다).\n\n'
     '도구: `/srv/lab/svc stop db`, `/srv/lab/svc start db`, `/srv/lab/svc break s2`(앱 고장 내기), `/srv/lab/svc fix s2`. '
     '앱의 점검 주소: `curl -s 127.0.0.1:9101/health/ready`, `curl -s 127.0.0.1:9101/health/live`\n\n' + RELOAD_TXT,
     '앱의 점검 주소 두 개가 각각 무엇을 확인하는지 직접 물어보세요. 로드밸런서가 서버를 빼야 하는 것은 "그 서버로 보내 봐야 소용없을 때" 입니다. '
     'DB 처럼 **모든 서버가 함께 쓰는 것**을 점검에 넣으면 그것이 내려갈 때 서버가 한꺼번에 빠집니다.',
     f"sed -i 's#option httpchk GET /health/ready#option httpchk GET /health/live#' {C}\n{RELOAD}\nsleep 2\n"
     "curl -s -o /dev/null -w '%{http_code}\\n' localhost:8080/    # DB 가 내려가 있어도 200\n"
     "/srv/lab/svc break s2; sleep 2; for i in 1 2 3 4; do curl -s localhost:8080/; done; /srv/lab/svc fix s2\n\n"
     "# /health/ready 는 DB 연결까지 본다. 모든 서버가 같은 DB 를 쓰므로 DB 가 내려가면 서버가 모두 DOWN 이 되어 DB 와 상관없는 화면까지 503 이 된다\n"
     "# 로드밸런서 헬스체크는 그 서버 자신의 상태(/health/live)만 보게 하고, DB 장애는 앱이 해당 화면에서 오류로 알리게 한다(ready 는 배포 순서·k8s 준비 신호에 쓴다)",
     setup(put('/srv/lab/db.py', DB_PY) + "\napp 9101 s1; app 9102 s2; app 9103 s3", B1),
     [OK0,
      chk('DB 가 내려가 있어도 세 앱 서버가 모두 손님을 받는다',
          '/srv/lab/svc fix s1; /srv/lab/svc fix s2; /srv/lab/svc fix s3; /srv/lab/svc stop db; sleep 1.6; '
          'out=$(for i in 1 2 3 4 5 6; do curl -s -m 2 -w "%{http_code}\\n" localhost:8080/; done); '
          '[ "$(echo "$out" | grep -cE "^s[123] GET /$")" = 6 ] && [ "$(echo "$out" | grep -cx 200)" = 6 ] && [ "$(echo "$out" | grep "^s" | cut -d" " -f1 | sort -u | wc -l)" = 3 ]'),
      chk('앱 서버 하나가 고장 나면 2초 안에 빠진다',
          '/srv/lab/svc fix s1; /srv/lab/svc fix s3; /srv/lab/svc break s2; end=$(( $(date +%s) + 3 )); ok=0; while [ $(date +%s) -lt $end ]; do '
          'out=$(for i in 1 2 3 4 5 6; do curl -s -m 1 -w "%{http_code}\\n" localhost:8080/; done); '
          '[ "$(echo "$out" | grep -cE "^s[13] GET /$")" = 6 ] && [ "$(echo "$out" | grep -cx 200)" = 6 ] && ok=1 && break; sleep 0.2; done; /srv/lab/svc fix s2; [ $ok = 1 ]')])

# ---------- 2 멈춘 서버 하나와 두 번 가는 결제
# 실측(2026-12-18, haproxy 2.4.30): 정답 설정에서 멈춘 서버(s1·s2·s3 각각)에 걸린 GET 은 timeout server 1s 한 번 뒤 곧바로 다른 서버로 가 time_total 1.003~1.005초
#   (동시 6개 2회씩), 기준 2초와 1초 틈. 기본 redispatch(마지막 재시도) 이지만 retries 3 을 다 쓰지 않고 첫 재시도에서 넘어갔다.
B2 = ("defaults\n    mode http\n    timeout connect 1s\n    timeout client 10s\n    timeout server 10s\n\n"
      "frontend web\n    bind *:8080\n    default_backend app\n\n"
      "backend app\n    option httpchk GET /health/live\n    default-server check inter 1s\n"
      "    server s1 127.0.0.1:9101\n    server s2 127.0.0.1:9102\n    server s3 127.0.0.1:9103\n")
# 채점: 멈춘 서버를 바꿔 가며 잰다. hang 표시는 setup 이 s3 에 둔다
HANG = 'hang() { rm -f /srv/lab/flag/hang.*; [ -n "$1" ] && touch /srv/lab/flag/hang.$1; }; '
b.nt('서버 하나가 멈추자 손님 셋 중 하나가 10초씩 기다린다, 고치다 결제가 두 번 갈 뻔했다',
     's3 이 가끔 멈춥니다. 프로세스는 살아 있어 헬스체크(`/health/live`)에는 바로 답하지만, 손님 요청에는 답하지 않습니다. 그래서 **요청 셋 중 하나가 10초 기다리다 504** 입니다. '
     '언제 어느 서버가 멈출지 모르니 서버를 빼는 대신 설정으로 버티기로 했습니다.\n\n'
     f'`{C}` 를 고쳐 다시 읽히세요.\n\n'
     '- **어느 서버**가 멈춰 있든 GET 요청은 **2초 안에** 다른 서버의 200 을 받는다.\n'
     '- POST(결제)는 서버에 **한 번만** 간다. 멈춘 서버에 걸린 결제는 손님에게 오류(504)로 끝나도 되지만, 다른 서버로 **다시 보내면 안 됩니다**(이미 처리됐을 수 있음).\n'
     '- server 줄과 헬스체크는 그대로 둡니다.\n\n'
     '각 서버가 받은 요청은 `/var/tmp/.lab_seen.s1` 처럼 서버마다 한 줄씩 쌓입니다. 시험: `curl -s -o /dev/null -w "%{http_code} %{time_total}\\n" localhost:8080/`, '
     '`curl -s -X POST -d x=1 localhost:8080/pay/1001`. 멈춘 서버 바꾸기: `rm /srv/lab/flag/hang.s3; touch /srv/lab/flag/hang.s1`\n\n' + RELOAD_TXT,
     '서버의 답을 기다리는 시간을 줄이는 것만으로는 504 가 빨라질 뿐입니다. 어떤 실패에서 요청을 **다시 보낼지** 정하는 설정과, 다시 보낼 때 **다른 서버**로 가게 하는 옵션을 찾아보세요. '
     '그리고 그 재시도가 POST 에도 일어나는지 서버마다 쌓인 기록으로 확인하세요. 특정 요청에서 재시도를 끄는 http-request 동작이 있습니다.',
     f"sed -i 's/^backend app$/backend app\\n    timeout server 1s\\n    option redispatch\\n    retry-on response-timeout conn-failure\\n    http-request disable-l7-retry unless METH_GET/' {C}\n{RELOAD}\nsleep 1\n"
     "for i in 1 2 3 4 5 6; do curl -s -o /dev/null -w '%{http_code} %{time_total}\\n' localhost:8080/; done\n"
     "for i in 1 2 3; do curl -s -m 5 -o /dev/null -w '%{http_code}\\n' -X POST -d x=1 localhost:8080/pay/50$i; done\n"
     "grep -h 'POST /pay/50' /var/tmp/.lab_seen.* | sort | uniq -c    # 모두 1\n\n"
     "# retry-on response-timeout 은 서버가 timeout server 안에 답하지 않으면 요청을 다시 보내고, option redispatch 가 있어야 다른 서버로 간다(없으면 같은 서버에 다시 보낸다)\n"
     "# 이 재시도는 POST 에도 일어난다. 서버가 이미 받아 처리했을 수 있는 요청은 disable-l7-retry 로 빼고, 연결 실패(conn-failure)처럼 서버에 닿지 않은 경우만 다시 보낸다",
     setup("app 9101 s1; app 9102 s2; app 9103 s3; touch /srv/lab/flag/hang.s3", B2),
     [OK0,
      chk('멈춘 서버가 어느 것이든 GET 은 모두 2초 안에 200 을 받는다',
          HANG + 'r=0; for h in s1 s2; do hang $h; f=/var/tmp/.lab_t2; rm -f $f.*; for i in 1 2 3 4 5 6; do curl -s -m 4 -o /dev/null -w "%{http_code} %{time_total}" localhost:8080/g$i > $f.$i & done; wait; '
          'for i in 1 2 3 4 5 6; do awk \'{exit !($1==200 && $2 < 2)}\' $f.$i || r=1; done; done; hang s3; [ $r = 0 ]'),
      chk('결제 요청은 멈춘 서버에 걸려도 서버에 한 번씩만 간다',
          HANG + 'hang s2; k=$(date +%s%N | cut -c8-16); for i in 1 2 3 4 5 6; do curl -s -m 5 -o /dev/null -X POST -d x=1 localhost:8080/pay/$k$i & done; wait; sleep 0.2; '
          'n=$(cat /var/tmp/.lab_seen.* | grep -c "^POST /pay/$k[1-6]$"); u=$(cat /var/tmp/.lab_seen.* | grep "^POST /pay/$k[1-6]$" | sort -u | wc -l); '
          's2=$(grep -c "^POST /pay/$k[1-6]$" /var/tmp/.lab_seen.s2); hang s3; [ "$n" = 6 ] && [ "$u" = 6 ] && [ "$s2" -ge 1 ]'),
      chk('server 줄과 헬스체크는 그대로다',
          f'[ "$(grep -cxE "    server s[123] 127\\.0\\.0\\.1:910[123]" {C})" = 3 ] && grep -qx "    option httpchk GET /health/live" {C} && grep -qx "    default-server check inter 1s" {C}')])

# ---------- 3 인증서 폴더
CERTS = r'''# 사내 CA 와 인증서 만들기(실습 준비)
set -e
D=/srv/lab/ca; mkdir -p $D/new /srv/haproxy/certs; cd $D
openssl ecparam -name prime256v1 -genkey -noout -out ca.key
openssl req -x509 -new -key ca.key -out ca.crt -days 3650 -subj "/CN=Shop Lab Root CA" 2>/dev/null
: > index.txt; echo 1000 > serial
printf '[ca]\ndefault_ca = lab\n[lab]\ndir = /srv/lab/ca\ndatabase = $dir/index.txt\nnew_certs_dir = $dir/new\nserial = $dir/serial\ncertificate = $dir/ca.crt\nprivate_key = $dir/ca.key\ndefault_md = sha256\npolicy = any\nunique_subject = no\ncopy_extensions = copy\n[any]\ncommonName = supplied\n' > /var/tmp/.lab_ca.cnf
mk() {  # 파일 이름, 도메인, 기간 옵션...
  f=$1; n=$2; shift 2
  openssl ecparam -name prime256v1 -genkey -noout -out /var/tmp/.lab_k.pem
  openssl req -new -key /var/tmp/.lab_k.pem -out /var/tmp/.lab_r.csr -subj "/CN=$n" -addext "subjectAltName=DNS:$n" 2>/dev/null
  openssl ca -batch -config /var/tmp/.lab_ca.cnf -in /var/tmp/.lab_r.csr -out /var/tmp/.lab_c.pem -notext "$@" 2>/dev/null
  cat /var/tmp/.lab_c.pem /var/tmp/.lab_k.pem > /srv/haproxy/certs/$f
}
mk 00-shop.pem shop.test -days 700
mk www-old.pem www.shop.test -startdate 20250101000000Z -enddate 20251231000000Z
mk www.pem www.shop.test -days 700
rm -f /var/tmp/.lab_k.pem /var/tmp/.lab_r.csr /var/tmp/.lab_c.pem
'''
B3 = ("defaults\n    mode http\n    timeout connect 1s\n    timeout client 10s\n    timeout server 10s\n\n"
      "frontend web\n    bind *:8443 ssl crt /srv/haproxy/certs/\n    default_backend app\n\n"
      "backend app\n    server s1 127.0.0.1:9101\n")
TLS = ('tl() { curl -s -m 3 -o /dev/null -w "%{http_code}" --cacert /var/tmp/.lab_ca.crt --resolve $1:8443:127.0.0.1 https://$1:8443/; }; '
       'left30() { echo | openssl s_client -connect 127.0.0.1:8443 -servername $1 2>/dev/null | openssl x509 -noout -checkend 2592000 >/dev/null; }; ')
b.nt('인증서를 갱신했는데 www 는 만료 오류, 새 api 도메인은 이름 불일치',
     'HAProxy 는 `/srv/haproxy/certs/` 폴더의 인증서들을 읽어, 손님이 TLS 로 알려 준 이름(SNI)에 맞는 인증서를 고릅니다. 지난달 `www.shop.test` 인증서를 갱신해 `www.pem` 으로 넣었고, '
     '이번 주에는 같은 HAProxy 로 `api.shop.test` 를 열었습니다. 그런데 손님들이 이렇게 말합니다.\n\n'
     '- `www.shop.test`: **certificate has expired**\n'
     '- `api.shop.test`: **no alternative certificate subject name matches** (이름 불일치)\n\n'
     '두 도메인 모두 사내 CA(`/srv/lab/ca/ca.crt`, 키 `/srv/lab/ca/ca.key`)가 발급한, **앞으로 30일 넘게 유효한** 인증서를 받게 고치고 다시 읽히세요. `shop.test` 는 지금 인증서를 그대로 받아야 합니다. '
     '새 인증서가 필요하면 직접 발급합니다(이름은 SAN 에 넣어야 합니다).\n\n'
     '손님처럼 확인하기: `curl -s --cacert /srv/lab/ca/ca.crt --resolve www.shop.test:8443:127.0.0.1 https://www.shop.test:8443/`\n'
     '받는 인증서 보기: `echo | openssl s_client -connect 127.0.0.1:8443 -servername www.shop.test 2>/dev/null | openssl x509 -noout -subject -enddate`\n\n' + RELOAD_TXT,
     '폴더의 인증서를 하나씩 `openssl x509 -in 파일 -noout -subject -enddate -ext subjectAltName` 으로 보세요. 같은 이름의 인증서가 둘이면 HAProxy 는 하나만 고르고, 고른 것이 만료됐는지는 따지지 않습니다. '
     '맞는 이름이 없으면 폴더에서 처음 읽은 인증서(기본 인증서)를 줍니다. 발급은 요청서(CSR)를 만든 뒤 사내 CA 의 인증서·키로 서명하는 두 단계이고, 이름은 확장 설정 파일로 SAN 에 넣습니다. '
     '키는 `openssl ecparam -name prime256v1 -genkey -noout -out 파일` 로 만들 수 있고, HAProxy 는 인증서 파일 하나에 인증서와 키를 함께 넣어 읽습니다.',
     "cd /srv/haproxy/certs\n"
     "for f in *.pem; do echo \"== $f\"; openssl x509 -in $f -noout -subject -enddate; done\n"
     "mkdir -p /srv/haproxy/certs-old && mv www-old.pem /srv/haproxy/certs-old/\n"
     "openssl ecparam -name prime256v1 -genkey -noout -out /root/api.key\n"
     "openssl req -new -key /root/api.key -subj /CN=api.shop.test -out /root/api.csr\n"
     "printf 'subjectAltName=DNS:api.shop.test\\n' > /root/api.ext\n"
     "openssl x509 -req -in /root/api.csr -CA /srv/lab/ca/ca.crt -CAkey /srv/lab/ca/ca.key -CAcreateserial -days 365 -extfile /root/api.ext -out /root/api.crt\n"
     "cat /root/api.crt /root/api.key > /srv/haproxy/certs/api.pem\n"
     f"cd /; {RELOAD}\nsleep 1\n"
     "for n in shop.test www.shop.test api.shop.test; do curl -s -o /dev/null -w \"$n %{http_code}\\n\" --cacert /srv/lab/ca/ca.crt --resolve $n:8443:127.0.0.1 https://$n:8443/; done\n\n"
     "# 같은 이름(www.shop.test)의 인증서가 폴더에 둘이면 먼저 읽은 것(www-old.pem 이 www.pem 보다 앞)이 쓰이고, 만료 여부는 보지 않는다. 옛 인증서는 폴더 밖으로 옮긴다\n"
     "# 이름에 맞는 인증서가 없으면 기본 인증서(처음 읽은 00-shop.pem)가 나가 이름 불일치가 된다. 새 이름은 SAN 에 넣어 발급한다",
     setup(put('/srv/lab/certs.sh', CERTS) + "\nsh /srv/lab/certs.sh || exit 1\ncp /srv/lab/ca/ca.crt /var/tmp/.lab_ca.crt\napp 9101 s1", B3),
     [OK0,
      chk('www.shop.test 손님이 오류 없이 접속하고, 받은 인증서가 30일 넘게 남았다',
          TLS + '[ "$(tl www.shop.test)" = 200 ] && left30 www.shop.test'),
      chk('api.shop.test 손님이 오류 없이 접속하고, 받은 인증서가 30일 넘게 남았다',
          TLS + '[ "$(tl api.shop.test)" = 200 ] && left30 api.shop.test'),
      chk('shop.test 는 지금 인증서를 그대로 받는다',
          TLS + '[ "$(tl shop.test)" = 200 ] && a=$(echo | openssl s_client -connect 127.0.0.1:8443 -servername shop.test 2>/dev/null | openssl x509 -noout -fingerprint -sha256) && '
          '[ -n "$a" ] && [ "$a" = "$(cat /var/tmp/.lab_shopfp)" ]')])
# 기본 인증서의 지문은 setup 이 적는다
b.Q[-1]['setup'] = setup(put('/srv/lab/certs.sh', CERTS) + "\nsh /srv/lab/certs.sh || exit 1\ncp /srv/lab/ca/ca.crt /var/tmp/.lab_ca.crt\n"
                         "openssl x509 -in /srv/haproxy/certs/00-shop.pem -noout -fingerprint -sha256 > /var/tmp/.lab_shopfp\napp 9101 s1", B3)

# ---------- 4 느린 업로드가 막은 global maxconn
UPLOADER = r'''# 느린 업로드 손님 흉내: python3 uploader.py 연결수 초
#   업로드 머리를 보낸 뒤 본문을 0.5초에 1바이트씩 보낸다(모바일 손님). 정해진 시간이 지나면 끝난다
import socket, sys, time
n, dur = int(sys.argv[1]), float(sys.argv[2])
cs = []
for i in range(n):
    try:
        s = socket.socket()
        s.setblocking(False)
        try:
            s.connect(('127.0.0.1', 8081))
        except BlockingIOError:
            pass
        cs.append(s)
    except OSError:
        pass
time.sleep(0.3)
for s in cs:
    try:
        s.setblocking(True)
        s.settimeout(0.2)
        s.sendall(b'POST /upload HTTP/1.1\r\nHost: files\r\nContent-Length: 100000\r\n\r\n')
    except OSError:
        pass
end = time.time() + dur
while time.time() < end:
    for s in cs:
        try:
            s.send(b'x')
        except OSError:
            pass
    time.sleep(0.5)
'''
B4 = (f"global\n    maxconn 30\n    stats socket {SOCK} mode 600 level admin\n\n"
      "defaults\n    mode http\n    timeout connect 1s\n    timeout client 1m\n    timeout server 1m\n\n"
      "frontend web\n    bind *:8080\n    default_backend shop\n\n"
      "frontend upload\n    bind *:8081\n    default_backend files\n\n"
      "backend shop\n    server s1 127.0.0.1:9101\n\n"
      "backend files\n    server f1 127.0.0.1:9102\n")
b.nt('느린 업로드 손님이 몰리자 쇼핑몰(8080)까지 멈췄다',
     '같은 HAProxy 가 쇼핑몰(8080)과 사진 업로드(8081)를 함께 받습니다. 저녁마다 모바일 손님들이 사진을 아주 천천히 올리는데, 그때 **쇼핑몰까지 응답이 없습니다**. '
     '지금도 느린 업로드 손님 30명이 붙어 있습니다(`/srv/lab/uploader.py` 가 흉내 냅니다). 쇼핑몰 서버 s1 은 멀쩡합니다.\n\n'
     f'`{C}` 를 고쳐 다시 읽히세요.\n\n'
     '- 느린 업로드 손님이 아무리 몰려도(채점은 120명으로 붙입니다) 8080 은 **1초 안에** 답한다.\n'
     '- 업로드는 끊지 않는다. 느린 업로드도 정상이므로 시간 제한을 줄이지 않고, 업로드는 **20명 이상 동시에** 받는다.\n'
     '- 메모리 때문에 HAProxy 전체 연결 한도(global maxconn)는 **100 을 넘기지 않는다**.\n\n'
     f'지금 연결 수 보기: `echo "show info" | nc -U {SOCK} | grep -E "^(Maxconn|CurrConns)"`, frontend 별: `echo "show stat" | nc -U {SOCK} | cut -d, -f1,2,5,7 | grep FRONTEND`(5번째 칸이 지금 연결 수)\n'
     '느린 손님 더 붙이기: `python3 /srv/lab/uploader.py 30 60 &` (30명이 60초 동안)\n\n' + RELOAD_TXT,
     'global maxconn 에 닿으면 HAProxy 는 **모든 frontend** 에서 새 연결을 받지 않습니다. 한 frontend 가 전체 한도를 다 쓰지 못하게 frontend 마다 따로 한도를 둘 수 있습니다. '
     '두 한도의 합이 전체 한도를 넘지 않게 잡으세요.',
     f"sed -i -e 's/^    maxconn 30$/    maxconn 100/' -e 's/^frontend upload$/frontend upload\\n    maxconn 40/' {C}\n{RELOAD}\nsleep 1\n"
     "python3 /srv/lab/uploader.py 120 10 & sleep 1\n"
     "curl -s -m 3 -o /dev/null -w 'shop %{http_code} %{time_total}\\n' localhost:8080/\n"
     f"echo 'show stat' | nc -U {SOCK} | cut -d, -f1,2,5 | grep FRONTEND\n"
     "wait\n\n"
     "# global maxconn 30 을 느린 업로드가 다 쓰면 HAProxy 는 8080 의 새 연결도 받지 않는다(커널 줄에서 기다린다)\n"
     "# frontend upload 에 maxconn 40 을 두면 업로드는 40 까지만 받고 나머지는 기다리게 하므로, 전체 100 가운데 60 은 쇼핑몰 몫으로 남는다",
     setup("app 9101 s1; app 9102 f1\n" + put('/srv/lab/uploader.py', UPLOADER), B4,
           post="(setsid python3 /srv/lab/uploader.py 30 86400 </dev/null >/dev/null 2>&1 &); sleep 1"),
     [OK0,
      chk('global maxconn 이 100 이하다',
          f'm=$(echo "show info" | nc -U -w1 {SOCK} | sed -n "s/^Maxconn: //p") && [ -n "$m" ] && [ "$m" -le 100 ]'),
      chk('느린 업로드 손님 120명이 붙어 있어도 8080 은 1초 안에 답하고, 업로드는 20명 이상 받고 있다',
          "pkill -f '^python3 /srv/lab/uploader.py'; sleep 0.5; (setsid python3 /srv/lab/uploader.py 120 6 </dev/null >/dev/null 2>&1 &); sleep 1.5; "
          'r=$(curl -s -m 3 -o /dev/null -w "%{http_code} %{time_total}" localhost:8080/); '
          f'u=$(echo "show stat" | nc -U -w1 {SOCK} | awk -F, \'$1=="upload" && $2=="FRONTEND" {{print $5}}\'); '
          "pkill -f '^python3 /srv/lab/uploader.py'; "
          'echo "$r" | awk \'{exit !($1==200 && $2 < 1)}\' && [ -n "$u" ] && [ "$u" -ge 20 ]')])

# ---------- 5 짧은 keep-alive
KA_PY = r'''# 다른 팀의 API 서버 흉내: keep-alive 연결을 2초까지만 쓴다.
#   2초 넘게 쉰 연결로 요청이 오면 답하지 않고 끊는다(서버가 연결을 닫는 순간 요청이 도착한 경합을 늘 일어나게 흉내 냄)
import socket, sys, threading, time
def serve(c):
    last, buf = time.time(), b''
    while True:
        try:
            d = c.recv(65536)
        except OSError:
            break
        if not d or time.time() - last > 2:
            break
        buf += d
        while b'\r\n\r\n' in buf:
            h, buf = buf.split(b'\r\n\r\n', 1)
            body = b'api1 ' + h.split(b' ')[1] + b'\n'
            c.sendall(b'HTTP/1.1 200 OK\r\nX-Server: api1\r\nContent-Length: %d\r\n\r\n' % len(body) + body)
            last = time.time()
    c.close()
s = socket.socket()
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
s.bind(('127.0.0.1', 9201))
s.listen(64)
while True:
    c, _ = s.accept()
    threading.Thread(target=serve, args=(c,), daemon=True).start()
'''
CLIENT_PY = r'''# 사내 배치 클라이언트 흉내: HAProxy(8080)에 연결 하나를 열어 두고 쉬엄쉬엄 요청을 보낸다. 요청마다 결과를 한 줄씩 적는다
import http.client, sys, time
gaps = [float(x) for x in (sys.argv[1:] or ['0', '0.5', '2.5', '0.3', '2.5', '0.2'])]
c = http.client.HTTPConnection('127.0.0.1', 8080, timeout=5)
for i, g in enumerate(gaps):
    time.sleep(g)
    try:
        c.request('GET', '/jobs/%d' % i)
        r = c.getresponse()
        print(i, r.status, r.read().decode().strip())
    except Exception as e:
        print(i, 'ERR', type(e).__name__)
        c.close()
        c = http.client.HTTPConnection('127.0.0.1', 8080, timeout=5)
'''
B5 = ("defaults\n    mode http\n    timeout connect 1s\n    timeout client 30s\n    timeout server 10s\n\n"
      "frontend web\n    bind *:8080\n    default_backend api\n\n"
      "backend api\n    server api1 127.0.0.1:9201\n")
b.nt('잠깐 쉬었다 보낸 요청만 응답 없이 끊긴다',
     '사내 배치 클라이언트가 HAProxy 에 연결 하나를 열어 두고(keep-alive) 요청을 쉬엄쉬엄 보냅니다. **2초 넘게 쉬었다가 보낸 요청**만 응답 없이 연결이 끊겨(`RemoteDisconnected`) 배치가 실패합니다. '
     '뒤 API 서버 api1 은 다른 팀 것이라 고칠 수 없는데, 그 팀 말로는 "keep-alive 연결은 2초까지만 쓴다" 고 합니다. 바로 이어 보낸 요청은 늘 잘 됩니다.\n\n'
     '재현: `python3 /srv/lab/client.py` (요청 사이에 쉬는 초를 인자로 줄 수 있습니다: `python3 /srv/lab/client.py 0 3 0.2`)\n\n'
     f'`{C}` 를 고쳐 다시 읽히세요. 클라이언트는 지금처럼 연결 하나를 계속 쓰고, 요청 사이를 몇 초씩 쉬어도 **모든 요청이 200** 이어야 합니다. api1 의 server 줄은 그대로 둡니다.\n\n' + RELOAD_TXT,
     'HAProxy 는 손님 쪽 연결뿐 아니라 **서버 쪽 연결도** 열어 두었다가 다음 요청에 다시 씁니다. 서버가 그 연결을 이미 버리기로 했다면 어떻게 될까요? '
     'HAProxy 가 서버 쪽 연결을 다루는 방식을 바꾸거나, 서버가 아무 답 없이 끊은 요청을 다시 보내게 하는 방법을 찾아보세요.',
     f"sed -i 's/^backend api$/backend api\\n    option http-server-close/' {C}\n{RELOAD}\nsleep 1\n"
     "python3 /srv/lab/client.py 0 3 0.2 3    # 모두 200\n\n"
     "# 손님 연결은 keep-alive 로 두고 서버 쪽 연결만 응답마다 닫으면, 서버가 버린 연결을 다시 쓸 일이 없다(http-server-close)\n"
     "# 다른 방법: retry-on empty-response conn-failure 로 응답 없이 끊긴 요청을 다시 보낸다. 본질은 '서버의 keep-alive 가 프록시가 연결을 다시 쓰는 시간보다 짧은 것' 이다",
     setup(put('/srv/lab/api.py', KA_PY) + "\n(setsid python3 /srv/lab/api.py </dev/null >/dev/null 2>&1 &); waitport 9201\n"
           "sha256sum /srv/lab/api.py > /var/tmp/.lab_api.sha; pgrep -fx 'python3 /srv/lab/api.py' > /var/tmp/.lab_api.pid\n"
           + put('/srv/lab/client.py', CLIENT_PY) + "\ncp /srv/lab/client.py /var/tmp/.lab_client.py", B5),
     [OK0,
      chk('연결 하나로 쉬엄쉬엄 보낸 요청이 모두 200 이다',
          'out=$(python3 /var/tmp/.lab_client.py 0 2.5 0.2 2.5); [ "$(echo "$out" | grep -cE "^[0-3] 200 api1 /jobs/[0-3]$")" = 4 ]'),
      chk('뒤 서버는 그대로 api1 이고, api1 프로그램과 처음 띄운 프로세스도 그대로다',
          f'[ "$(grep -cE "^[[:space:]]*server " {C})" = 1 ] && grep -qxE "[[:space:]]*server api1 127\\.0\\.0\\.1:9201" {C} && '
          'sha256sum -c --status /var/tmp/.lab_api.sha && p=$(cat /var/tmp/.lab_api.pid) && [ -n "$p" ] && '
          '[ "$(tr "\\0" " " < /proc/$p/cmdline 2>/dev/null)" = "python3 /srv/lab/api.py " ]')])

# ---------- 6 choice: 다시 보내도 안전한 POST
b.choice('결제 POST 를 다시 보내도 안전한 실패',
         'HAProxy 뒤 결제 서버에 POST 를 보냈다가 아래 가운데 하나로 실패했습니다. 이 POST 를 **다른 서버로 다시 보내도 결제가 두 번 될 걱정이 없는** 경우는 무엇일까요?',
         '요청이 서버에 닿았는지, 닿았다면 서버가 처리를 시작했을 수 있는지를 기준으로 생각해 보세요.',
         ['서버와 연결이 맺히지 않아 요청을 한 바이트도 보내지 못했다',
          '요청을 다 보냈는데 timeout server 안에 서버의 응답 머리가 오지 않았다',
          '요청을 다 보냈는데 서버가 응답 없이 연결을 끊었다(empty response)',
          '요청을 다 보냈는데 서버가 응답 머리를 보내다 중간에 끊겼다'], 0,
         '연결이 맺히지 않았다면 요청이 서버에 닿지 않았으니 다른 서버로 보내도 두 번 처리될 수 없습니다(retry-on 의 conn-failure). '
         '나머지 셋은 모두 요청을 다 보낸 뒤의 실패라, 서버가 결제를 이미 처리하고 답만 못 했을 수 있습니다. 그래서 응답 시간 초과·빈 응답 재시도는 GET 처럼 여러 번 해도 결과가 같은 요청에만 쓰고, '
         'POST 는 `http-request disable-l7-retry` 로 빼거나 서버가 같은 요청을 알아보는 멱등 키를 함께 둡니다.')

# ---------- 7 fill: openssl -checkend
b.fill('30일 안에 만료되는 인증서 골라내기',
       '인증서 폴더를 매일 점검하는 스크립트에서, 앞으로 30일(2592000초) 안에 만료되는 인증서면 0 이 아닌 값으로 끝나는 명령을 쓰려 합니다. 빈칸을 채우세요.',
       '"이 시간 뒤에도 유효한가" 를 종료 코드로 알려 주는 x509 옵션입니다.',
       'openssl x509 -in /srv/haproxy/certs/www.pem -noout {0} 2592000 || echo "곧 만료: www.pem"',
       ['-checkend', '-enddate', '-days', '-dates'], [0],
       '`-checkend 초` 는 지금부터 그 초가 지난 뒤에도 인증서가 유효하면 0, 그 전에 만료되면 1 로 끝나 스크립트에서 바로 쓸 수 있습니다. '
       '`-enddate`·`-dates` 는 만료 시각을 글자로 보여 줄 뿐 종료 코드로 알려 주지 않고, `-days` 는 새 인증서를 만들 때 유효 기간을 정하는 옵션입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# ready 는 DB 까지 보고, live 는 그 서버만 본다. 모두가 같이 쓰는 DB 때문에 서버를 빼지 않게 한다
```edit /srv/haproxy/haproxy.cfg
 backend app
-    option httpchk GET /health/ready
+    option httpchk GET /health/live
     default-server check inter 500ms fall 2 rise 2
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
sleep 2; curl -s -o /dev/null -w '%{http_code}\\n' localhost:8080/    # DB 가 내려가 있어도 200
/srv/lab/svc break s2; sleep 2; for i in 1 2 3 4; do curl -s localhost:8080/; done; /srv/lab/svc fix s2

# /health/ready 는 DB 연결까지 본다. 모든 서버가 같은 DB 를 쓰므로 DB 가 내려가면 서버가 모두 DOWN 이 되어 DB 와 상관없는 화면까지 503 이 된다
# 로드밸런서 헬스체크는 그 서버 자신의 상태(/health/live)만 보게 하고, DB 장애는 앱이 해당 화면에서 오류로 알리게 한다(ready 는 배포 순서·k8s 준비 신호에 쓴다)''',
    2: '''# 1초 안에 답이 없으면(response-timeout) 다른 서버로(redispatch) 다시 보낸다.
# 결제가 두 번 가지 않게 GET 이 아니면 다시 보내지 않는다
```edit /srv/haproxy/haproxy.cfg
 backend app
+    timeout server 1s
+    option redispatch
+    retry-on response-timeout conn-failure
+    http-request disable-l7-retry unless METH_GET
     option httpchk GET /health/live
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
sleep 1; for i in 1 2 3 4 5 6; do curl -s -o /dev/null -w '%{http_code} %{time_total}\\n' localhost:8080/; done
for i in 1 2 3; do curl -s -m 5 -o /dev/null -w '%{http_code}\\n' -X POST -d x=1 localhost:8080/pay/50$i; done    # 멈춘 서버로 간 결제는 다시 보내지 않아 504 다
grep -h 'POST /pay/50' /var/tmp/.lab_seen.* | sort | uniq -c    # 모두 1

# retry-on response-timeout 은 서버가 timeout server 안에 답하지 않으면 요청을 다시 보내고, option redispatch 가 있어야 다른 서버로 간다(없으면 같은 서버에 다시 보낸다)
# 이 재시도는 POST 에도 일어난다. 서버가 이미 받아 처리했을 수 있는 요청은 disable-l7-retry 로 빼고, 연결 실패(conn-failure)처럼 서버에 닿지 않은 경우만 다시 보낸다''',
    3: '''# 도메인마다 어느 인증서가 있고 언제 끝나는지 본다. www 는 옛 파일이 남아 있고, api 는 인증서가 없다
cd /srv/haproxy/certs
for f in *.pem; do echo "== $f"; openssl x509 -in $f -noout -subject -enddate; done

# 1. 만료된 옛 인증서를 폴더 밖으로 옮긴다. HAProxy 는 이 폴더의 파일을 모두 읽는다
mkdir -p /srv/haproxy/certs-old && mv www-old.pem /srv/haproxy/certs-old/

# 2. api 의 키를 만들고, 그 키로 인증서 요청서(csr)를 만든다
openssl ecparam -name prime256v1 -genkey -noout -out /root/api.key
openssl req -new -key /root/api.key -subj /CN=api.shop.test -out /root/api.csr

# 3. 사내 CA 로 서명한다. 요즘 클라이언트는 CN 이 아니라 subjectAltName 의 이름을 본다
echo 'subjectAltName=DNS:api.shop.test' > /root/api.ext
openssl x509 -req -in /root/api.csr -CA /srv/lab/ca/ca.crt -CAkey /srv/lab/ca/ca.key -CAcreateserial -days 365 -extfile /root/api.ext -out /root/api.crt

# 4. HAProxy 는 인증서와 키를 한 파일로 받는다
cat /root/api.crt /root/api.key > /srv/haproxy/certs/api.pem
haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
sleep 1; for n in shop.test www.shop.test api.shop.test; do curl -s -o /dev/null -w "$n %{http_code}\\n" --cacert /srv/lab/ca/ca.crt --resolve $n:8443:127.0.0.1 https://$n:8443/; done

# 같은 이름(www.shop.test)의 인증서가 폴더에 둘이면 먼저 읽은 것(www-old.pem 이 www.pem 보다 앞)이 쓰이고, 만료 여부는 보지 않는다. 옛 인증서는 폴더 밖으로 옮긴다
# 이름에 맞는 인증서가 없으면 기본 인증서(처음 읽은 00-shop.pem)가 나가 이름 불일치가 된다. 새 이름은 SAN 에 넣어 발급한다''',
    4: '''# 전체가 받을 수 있는 연결 수를 늘린다
```edit /srv/haproxy/haproxy.cfg
 global
-    maxconn 30
+    maxconn 100
     stats socket /run/haproxy.sock mode 600 level admin
```

# 업로드가 쓸 수 있는 몫을 40 으로 묶는다. 나머지는 쇼핑몰 몫으로 남는다
```edit /srv/haproxy/haproxy.cfg
 frontend upload
+    maxconn 40
     bind *:8081
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
python3 /srv/lab/uploader.py 120 10 & sleep 1; curl -s -m 3 -o /dev/null -w 'shop %{http_code} %{time_total}\\n' localhost:8080/; wait    # 업로드가 몰려도 쇼핑몰은 바로 답한다

# global maxconn 30 을 느린 업로드가 다 쓰면 HAProxy 는 8080 의 새 연결도 받지 않는다(커널 줄에서 기다린다)
# frontend upload 에 maxconn 40 을 두면 업로드는 40 까지만 받고 나머지는 기다리게 하므로, 전체 100 가운데 60 은 쇼핑몰 몫으로 남는다''',
    5: '''# 서버가 먼저 끊은 연결을 다시 쓰다가 실패한다. 서버 쪽 연결은 응답마다 닫고 새로 맺게 한다
```edit /srv/haproxy/haproxy.cfg
 backend api
+    option http-server-close
     server api1 127.0.0.1:9201
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
sleep 1; python3 /srv/lab/client.py 0 3 0.2 3    # 모두 200

# 손님 연결은 keep-alive 로 두고 서버 쪽 연결만 응답마다 닫으면, 서버가 버린 연결을 다시 쓸 일이 없다(http-server-close)
# 다른 방법: retry-on empty-response conn-failure 로 응답 없이 끊긴 요청을 다시 보낸다. 본질은 '서버의 keep-alive 가 프록시가 연결을 다시 쓰는 시간보다 짧은 것' 이다''',
})

if __name__ == '__main__':
    preview(b)
