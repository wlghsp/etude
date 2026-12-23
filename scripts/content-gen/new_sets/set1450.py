import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1450: 로드밸런서 단원 140(HAProxy 기초) 실습 — 51 뒤, 63(퀴즈) 앞에 둔다. 실습 6개 + 객관식 1 + 빈칸 1.
# 근거: 단원 140 에는 51(첫 실습)과 63(퀴즈) 두 세트뿐이라, 처음 배우는 사람이 설정을 직접 써서 확인하는 손연습이 모자란다(2026-12-17 조정자 배정).
# 샌드박스 linux(etude-linux): 진짜 haproxy 2.4 를 띄운다. 뒤 서버는 python3 작은 HTTP 서버(본문 첫 줄이 서버 이름), 관리 소켓은 socat 이 없어 `nc -U`.
#   학습자는 root. 기준값은 /var/tmp/.lab* (위협 모델 안). 채점은 dash. 공통 도우미는 set1225.py 방식을 이 파일 안에 둔다.
# 비교한 세트: 51(haproxy -c 오타, server 더하기, roundrobin 실행 확인, path_beg /api, 서버 죽여 헬스체크, stats 켜기, weight), 63(퀴즈: leastconn·source·sticky·timeout·maxconn·TLS·VIP),
#   72(mode tcp·Host 로 나누기·헬스체크 경로·리다이렉트·backup), 84(로그·403·429·balance uri), 98(503·stats csv 로 DOWN 찾기·포트 충돌·-sf),
#   1002(L4/L7·httpchk GET /·X-Forwarded-For·balance source·504), 1052(Prometheus 메트릭으로 5xx 서버), 1117(leastconn), 1225·1226·1227(운영·장애·L7).
# 새 각도: 빈 파일에서 경고 없는 최소 설정 쓰기(timeout 경고), url_param 으로 같은 사용자 같은 서버(파라미터 없으면 roundrobin),
#   200 이지만 본문이 degraded 인 서버를 http-check expect 로 빼기, path_end 와 url 의 차이(쿼리 문자열), stats CSV 의 chkdown 으로 깜빡이는 서버 찾기,
#   로드밸런서 자신의 상태 주소(monitor-uri + monitor fail).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

C = "/srv/haproxy/haproxy.cfg"
SOCK = "/run/haproxy.sock"

APP_PY = r'''# 실습용 작은 HTTP 서버: python3 app.py 포트 이름
#   /health 는 /srv/lab/state/이름 파일 내용을 200 으로 준다(파일이 없으면 status: ok, 내용이 fail 로 시작하면 503)
#   그 밖의 경로는 본문이 서버 이름이다. 상태 파일에 degraded 가 들어 있으면 손님 요청에 500 을 준다
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
port, name = int(sys.argv[1]), sys.argv[2]
def state():
    try:
        return open('/srv/lab/state/' + name).read().strip()
    except OSError:
        return 'status: ok'
class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): pass
    def do_GET(self):
        st = state()
        if self.path == '/health':
            code, out = (503 if st.startswith('fail') else 200), st + '\n'
        elif 'degraded' in st:
            code, out = 500, 'db error\n'
        else:
            code, out = 200, name + '\n'
        b = out.encode()
        self.send_response(code)
        self.send_header('Content-Type', 'text/plain')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)
ThreadingHTTPServer(('127.0.0.1', port), H).serve_forever()
'''

COMMON = r'''umask 022; pkill -x haproxy 2>/dev/null; pkill -f '^python3 /srv/lab/' 2>/dev/null; sleep 0.3
rm -rf /srv/haproxy /srv/lab /tmp/*.txt /var/tmp/.lab* /run/haproxy.pid; mkdir -p /srv/haproxy /srv/lab/state
waitport() { i=0; while ! nc -z 127.0.0.1 $1 2>/dev/null && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done; }
app() { (setsid python3 /srv/lab/app.py $1 $2 </dev/null >/dev/null 2>&1 &); waitport $1; }
S() { echo "$1" | nc -U -w1 /run/haproxy.sock; }
'''

def setup(body, cfg, post='', start=True):
    # 공통 정리가 /srv/lab 을 지우므로 app.py 는 정리 뒤에 쓴다
    run = f'\nhaproxy -D -f {C} -p /run/haproxy.pid; sleep 1.5\n' if start else '\n'
    script = COMMON + put('/srv/lab/app.py', APP_PY) + '\n' + body + '\n' + put(C, cfg) + run + post + '\n'
    return put('/tmp/.lab_c.sh', script) + '; sh /tmp/.lab_c.sh; rc=$?; rm -f /tmp/.lab_c.sh; exit $rc'

HEAD = (f"global\n    stats socket {SOCK} mode 600 level admin\n\n"
        "defaults\n    mode http\n    timeout connect 1s\n    timeout client 10s\n    timeout server 10s\n\n")

SDEF = f'S() {{ echo "$1" | nc -U -w1 {SOCK}; }}; '
VALID = f'haproxy -c -q -f {C}'
RELOAD = f"haproxy -c -f {C} && haproxy -D -f {C} -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)"
# 서버 이름 집합(정렬, 공백으로 이음): N 번 요청한 응답 본문
def names(n, url='localhost:8080/'):
    return f'$(for i in $(seq {n}); do curl -s --max-time 3 {url}; done | sort -u | tr "\\n" " ")'

b = SetBuilder(1450, 'HAProxy 기초 손연습: 빈 파일에서 설정 쓰기, 같은 사용자는 같은 서버로, 본문으로 헬스체크, 확장자로 나누기, stats CSV 읽기, 로드밸런서 상태 주소',
               '진짜 HAProxy 설정을 처음부터 손으로 써 봅니다. 경고 없는 최소 설정으로 띄우고, 나누는 방식과 헬스체크·경로 규칙을 바꿔 요청으로 확인하고, '
               '통계 화면의 CSV 에서 자꾸 깜빡이는 서버를 찾고, 앞단 장비가 물어볼 로드밸런서 자신의 상태 주소를 만듭니다.',
               'linux', '로드밸런서', 140, 52, '🧱',
               [{"title": "HAProxy 2.4 설정 설명서: balance", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-balance"},
                {"title": "HAProxy 2.4 설정 설명서: http-check expect", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-http-check%20expect"},
                {"title": "HAProxy 2.4 관리 설명서: CSV 통계 칸", "url": "https://docs.haproxy.org/2.4/management.html#9.1"},
                {"title": "HAProxy 2.4 설정 설명서: monitor-uri", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-monitor-uri"}], 1450)
b.use_case = '새 서비스 앞에 HAProxy 를 처음 세울 때, 설정을 직접 써서 나누기·헬스체크·경로 규칙이 바라는 대로 도는지 요청으로 확인할 수 있어요.'

# ---------- 1 빈 파일에서 최소 설정
b.nt('빈 파일에서 최소 설정을 써서 띄우기',
     f'웹 서버 두 대가 떠 있습니다: s1 은 `127.0.0.1:9101`, s2 는 `127.0.0.1:9102` (응답 본문이 서버 이름). `{C}` 는 주석만 있는 빈 설정입니다.\n\n'
     '이 파일에 설정을 직접 써서 아래를 모두 만족하게 하고 HAProxy 를 띄우세요.\n\n'
     '- 8080 포트에서 HTTP 요청을 받아 s1·s2 에 번갈아 보낸다.\n'
     '- 두 서버 모두 헬스체크를 켠다.\n'
     f'- `haproxy -c -f {C}` 가 **경고(WARNING) 하나 없이** 통과한다.\n'
     f'- `haproxy -D -f {C} -p /run/haproxy.pid` 로 띄운다.',
     '설정은 보통 `defaults`(공통 값), `frontend`(받는 쪽: bind, default_backend), `backend`(보내는 쪽: balance, server) 구역으로 씁니다. '
     '먼저 frontend·backend 만 써서 `haproxy -c` 를 돌려 보고, 경고 문장이 무엇을 채우라고 하는지 읽어 보세요.',
     f"cat > {C} <<'EOF'\ndefaults\n    mode http\n    timeout connect 2s\n    timeout client 30s\n    timeout server 30s\n\n"
     "frontend web\n    bind *:8080\n    default_backend app\n\n"
     "backend app\n    balance roundrobin\n    server s1 127.0.0.1:9101 check\n    server s2 127.0.0.1:9102 check\nEOF\n"
     f"haproxy -c -f {C}\nhaproxy -D -f {C} -p /run/haproxy.pid\n"
     "for i in 1 2 3 4; do curl -s localhost:8080/; done    # s1 s2 s1 s2\n\n"
     "# timeout connect·client·server 가 없으면 '경고만' 나고 뜨기는 한다. 그대로 두면 끊긴 손님 연결이 끝없이 남는다\n"
     "# mode http 를 defaults 에 두면 frontend·backend 가 함께 쓴다. 둘의 mode 가 다르면 설정 검사가 오류를 낸다",
     setup('app 9101 s1; app 9102 s2', '# 여기에 HAProxy 설정을 쓰세요\n', start=False),
     [chk('설정 검사가 경고 없이 통과한다', f'out=$(haproxy -c -f {C} 2>&1) && ! echo "$out" | grep -Eq "WARNING|ALERT"'),
      chk('두 server 줄에 헬스체크가 켜져 있다',
          f'[ "$(grep -Ec "^[[:space:]]*server[[:space:]]+[^[:space:]]+[[:space:]]+127\\.0\\.0\\.1:910[12]([[:space:]].*)?[[:space:]]check([[:space:]]|$)" {C})" = 2 ]'),
      chk('이 설정 파일로 띄운 HAProxy 가 8080 에서 두 서버에 나눈다',
          'p=$(cat /run/haproxy.pid 2>/dev/null) && [ -n "$p" ] && [ "$(cat /proc/$p/comm 2>/dev/null)" = haproxy ] && ! awk \'{exit $3!="Z"}\' /proc/$p/stat && '
          f'tr "\\0" " " < /proc/$p/cmdline | grep -q "haproxy.cfg" && r={names(6)} && [ "$r" = "s1 s2 " ]')])

# ---------- 2 url_param
S3 = "    server s1 127.0.0.1:9101 check inter 1s\n    server s2 127.0.0.1:9102 check inter 1s\n    server s3 127.0.0.1:9103 check inter 1s\n"
b.nt('같은 사용자 ID 는 늘 같은 서버로 (url_param)',
     f'쇼핑몰 앱은 장바구니를 서버 메모리에 둡니다. 요청 주소에는 늘 사용자 ID 가 `?user=아이디` 로 붙어 옵니다(예: `/cart?user=mina`, `/orders?page=2&user=mina`). '
     f'지금 `{C}` 의 backend app 은 s1·s2·s3 에 번갈아 보내서, 요청마다 서버가 바뀌어 장바구니가 비어 보입니다.\n\n'
     '설정을 고쳐 다시 읽히세요.\n\n'
     '- 같은 `user` 값은 경로나 다른 파라미터가 달라도 **늘 같은 서버**로 간다.\n'
     '- 사용자가 여러 명이면 여러 서버에 나뉜다.\n'
     '- `user` 가 없는 요청(첫 화면 등)은 지금처럼 번갈아 나뉜다.\n\n'
     f'다시 읽기: `{RELOAD}`',
     '`balance` 에는 주소의 쿼리 파라미터 하나의 값으로 서버를 고르는 방식이 있습니다. 출발 IP 로 고르는 방식은 모든 손님이 같은 NAT 뒤에 있으면 한 서버로 몰리고, '
     '주소 전체로 고르는 방식은 경로나 다른 파라미터가 바뀌면 서버도 바뀝니다. `curl "localhost:8080/cart?user=mina"` 처럼 주소를 따옴표로 감싸야 셸이 `&` 를 먹지 않습니다.',
     f"sed -i 's/^    balance roundrobin$/    balance url_param user/' {C}\n{RELOAD}\n"
     "for u in mina joon; do curl -s \"localhost:8080/cart?user=$u\"; curl -s \"localhost:8080/orders?page=2&user=$u\"; done\n"
     "for i in 1 2 3; do curl -s localhost:8080/; done    # user 가 없으면 번갈아\n\n"
     "# url_param 은 값이 없으면 roundrobin 으로 돌아간다. 기본 해시(map-based)는 서버 수가 바뀌면 많은 사용자가 다른 서버로 옮겨 간다. hash-type consistent 면 빠진 서버의 사용자만 옮긴다\n"
     "# balance source 는 같은 NAT 뒤 손님을 한 서버로 몰고, balance uri 는 경로·파라미터가 바뀌면 서버가 바뀐다",
     setup('app 9101 s1; app 9102 s2; app 9103 s3', HEAD + "frontend web\n    bind *:8080\n    default_backend app\n\nbackend app\n    balance roundrobin\n" + S3),
     [chk('같은 user 는 경로·파라미터가 달라도 같은 서버로, 여러 user 는 여러 서버로 간다',
          ': > /tmp/.lab_u; for k in $(seq 12); do id=u$(od -An -N2 -tu2 /dev/urandom | tr -d " ")x$k; '
          'a=$(curl -s --max-time 3 "localhost:8080/cart?user=$id"); b=$(curl -s --max-time 3 "localhost:8080/cart?user=$id&page=2"); '
          'c=$(curl -s --max-time 3 "localhost:8080/orders?page=7&user=$id"); [ -n "$a" ] && [ "$a" = "$b" ] && [ "$a" = "$c" ] || exit 1; echo "$a" >> /tmp/.lab_u; done; '
          'n=$(sort -u /tmp/.lab_u | wc -l); rm -f /tmp/.lab_u; [ "$n" -ge 2 ]'),
      chk('user 가 없는 요청은 여러 서버에 나뉜다', f'r={names(6)}; [ "$(echo $r | wc -w)" -ge 2 ]'),
      chk('설정이 올바르다', VALID)])

# ---------- 3 http-check expect
b.nt('200 은 주지만 본문이 degraded 인 서버 빼기 (http-check expect)',
     f'`{C}` 의 backend app 은 `option httpchk GET /health` 로 서버를 점검합니다. 앱은 DB 에 못 붙어도 `/health` 에 **200** 을 주고, 본문에만 상태를 적습니다.\n\n'
     '```\n$ curl -i 127.0.0.1:9102/health\nHTTP/1.1 200 OK\n...\nstatus: degraded (db unreachable)\n```\n\n'
     '지금 s2 가 이 상태라 손님 요청의 절반이 500 입니다. HAProxy 가 **본문에 `status: ok` 가 있을 때만** 서버를 살아 있다고 보게 설정을 고치고 다시 읽히세요. '
     's2 를 손으로 빼면(점검 상태로 두거나 줄을 지우면) 안 됩니다. DB 가 돌아와 s2 가 다시 `status: ok` 를 내면 저절로 돌아와야 합니다.\n\n'
     f'서버 상태는 `echo "show stat" | nc -U {SOCK} | cut -d, -f2,18,37,38` 로 봅니다(이름·상태·점검 결과·점검 코드). 다시 읽기: `{RELOAD}`',
     '`option httpchk` 는 기본으로 상태 코드(2xx·3xx)만 봅니다. `http-check expect` 로 무엇을 기대할지 정할 수 있고, 상태 코드 대신 본문 문자열도 볼 수 있습니다. '
     '점검은 1초마다 돌고, 3번 연속 실패해야 DOWN, 2번 연속 성공해야 UP 이 됩니다.',
     f"sed -i 's#^    option httpchk GET /health$#&\\n    http-check expect string status:\\\\ ok#' {C}\ngrep -A1 httpchk {C}\n{RELOAD}\nsleep 4\n"
     f"echo 'show stat' | nc -U {SOCK} | cut -d, -f2,18,37    # s2 DOWN L7RSP\n"
     "for i in 1 2 3 4; do curl -s localhost:8080/; done    # s1 만\n\n"
     "# 설정 파일에서 문자열 속 공백은 역슬래시로 이스케이프한다(status:\\ ok). rstring 으로 정규식도 쓸 수 있다\n"
     "# 앱이 아플 때 200 을 주면 상태 코드만 보는 점검은 속는다. 가장 좋은 고침은 앱이 아플 때 503 을 주게 하는 것이다",
     setup("echo 'status: ok' > /srv/lab/state/s1; echo 'status: degraded (db unreachable)' > /srv/lab/state/s2; app 9101 s1; app 9102 s2",
           HEAD + "frontend web\n    bind *:8080\n    default_backend app\n\nbackend app\n    balance roundrobin\n    option httpchk GET /health\n"
           "    server s1 127.0.0.1:9101 check inter 1s\n    server s2 127.0.0.1:9102 check inter 1s\n"),
     [chk('degraded 인 s2 는 빠지고 손님은 s1 으로만 간다',
          SDEF + "echo 'status: degraded (db unreachable)' > /srv/lab/state/s2; k=0; "
          'while ! { S "show stat" | grep -q "^app,s2,.*,DOWN," && S "show stat" | grep -q "^app,s1,.*,UP,"; } && [ $k -lt 40 ]; do k=$((k+1)); sleep 0.2; done; '
          f'r={names(6)}; [ "$r" = "s1 " ]'),
      chk('s2 가 다시 status: ok 를 내면 저절로 돌아온다',
          SDEF + "echo 'status: ok' > /srv/lab/state/s2; k=0; while ! S \"show stat\" | grep -q \"^app,s2,.*,UP,\" && [ $k -lt 40 ]; do k=$((k+1)); sleep 0.2; done; "
          f'r={names(6)}; echo "status: degraded (db unreachable)" > /srv/lab/state/s2; '
          'k=0; while ! S "show stat" | grep -q "^app,s2,.*,DOWN," && [ $k -lt 30 ]; do k=$((k+1)); sleep 0.2; done; [ "$r" = "s1 s2 " ]'),
      chk('헬스체크는 켜진 채이고 설정이 올바르다',
          VALID + f' && grep -q "^ *option httpchk" {C} && [ "$(grep -Ec "^ *server s[12] .*[[:space:]]check([[:space:]]|$)" {C})" = 2 ]')])

# ---------- 4 path_end
b.nt('파일 확장자로 정적 서버에 나누기 (path_end)',
     f'`{C}` 에는 backend `app`(본문 `app`)과 `static`(본문 `static`)이 있고, 지금은 모든 요청이 app 으로 갑니다. '
     '이미지·스타일·스크립트 파일은 정적 서버가 받게 하려 합니다.\n\n'
     '- 경로가 `.jpg` `.png` `.css` `.js` 로 끝나면 static 으로 보낸다. 대소문자는 가리지 않는다(`/IMG/A.JPG` 도 static).\n'
     '- 뒤에 쿼리 문자열이 붙어도 경로로 판단한다(`/site.css?v=3` 은 static, `/view?file=a.png` 는 app).\n'
     '- 그 밖은 app 으로 간다.\n\n'
     f'설정을 고쳐 다시 읽히세요. 다시 읽기: `{RELOAD}`',
     '`acl 이름 조건` 으로 조건에 이름을 붙이고 `use_backend 백엔드 if 이름` 으로 씁니다. 경로 끝을 보는 표본은 두 가지가 있습니다. '
     '`path_end` 는 `?` 앞의 경로만, `url_end` 는 쿼리까지 붙은 주소 전체를 봅니다. 값 여러 개는 띄어 쓰고, `-i` 는 대소문자를 가리지 않게 합니다.',
     f"sed -i 's/^    default_backend app$/    acl is_static path_end -i .jpg .png .css .js\\n    use_backend static if is_static\\n&/' {C}\n"
     f"{RELOAD}\n"
     "for u in /IMG/A.JPG '/site.css?v=3' '/view?file=a.png' /api/items; do echo \"$u $(curl -s \"localhost:8080$u\")\"; done\n\n"
     "# url_end 를 쓰면 '/site.css?v=3' 은 app 으로, '/view?file=a.png' 는 static 으로 가 둘 다 틀린다\n"
     "# use_backend 는 위에서부터 처음 맞는 줄을 쓰고, 아무것도 맞지 않으면 default_backend 로 간다",
     setup('app 9101 app; app 9102 static',
           HEAD + "frontend web\n    bind *:8080\n    default_backend app\n\n"
           "backend app\n    server a1 127.0.0.1:9101\n\nbackend static\n    server st1 127.0.0.1:9102\n"),
     [chk('이미지·스타일·스크립트 파일 요청은 대소문자와 쿼리에 상관없이 static 으로 간다',
          'for u in /img/logo.png /IMG/A.JPG "/css/site.css?v=3" /js/App.Js "/a/b.jpg?w=200&h=100"; do [ "$(curl -s --max-time 3 "localhost:8080$u")" = static ] || exit 1; done'),
      chk('그 밖의 요청은 app 으로 간다',
          'for u in / /api/items.json /download/png "/view?file=a.png" /cssx "/js?x=.js"; do [ "$(curl -s --max-time 3 "localhost:8080$u")" = app ] || exit 1; done'),
      chk('설정이 올바르다', VALID)])

# ---------- 5 stats CSV chkdown
FLAP = r'''r=$(od -An -N2 -tu2 /dev/urandom | tr -d " "); n2=$((3 + r % 3)); n3=$((1 + r / 3 % 2)); hi=s2; lo=s3
[ $((r / 6 % 2)) = 1 ] && { hi=s3; lo=s2; }
i=1; while [ $i -le $n2 ]; do
  echo fail > /srv/lab/state/$hi; [ $i -le $n3 ] && echo fail > /srv/lab/state/$lo; sleep 0.8
  echo 'status: ok' > /srv/lab/state/$hi; echo 'status: ok' > /srv/lab/state/$lo; sleep 0.8; i=$((i+1)); done
sleep 0.5
S "show stat" | awk -F, '$1=="app" && $2 ~ /^s[123]$/ {print $2, $23}' | sort -k2,2nr | head -1 > /var/tmp/.lab_flap
'''
b.nt('stats CSV 에서 자꾸 깜빡이는 서버 찾기',
     '지난 몇 분 동안 "가끔 요청이 실패했다가 바로 괜찮아진다" 는 신고가 있었습니다. 지금은 세 서버(s1·s2·s3) 모두 UP 이지만, 그사이 헬스체크에 떨어졌다 돌아오기를 되풀이한 서버가 있습니다.\n\n'
     'HAProxy 통계 화면이 `http://127.0.0.1:8404/stats` 에 켜져 있습니다. 화면 주소 끝에 `;csv` 를 붙이면 같은 내용을 CSV 로 받을 수 있습니다.\n\n'
     '통계에서 backend app 의 서버 가운데 **UP 에서 DOWN 으로 바뀐 횟수가 가장 많은 서버**를 찾아, `서버이름 횟수` 한 줄로 `/tmp/flap.txt` 에 쓰세요(예: `s1 7`).',
     'CSV 첫 줄(`# pxname,svname,...`)이 칸 이름입니다. 칸 이름 줄을 `tr , "\\n" | cat -n` 으로 번호와 함께 보면 원하는 칸이 몇 번째인지 알 수 있습니다. '
     '헬스체크 실패 횟수와 DOWN 으로 바뀐 횟수는 서로 다른 칸입니다. 셸에서 `;` 는 명령 구분자라 주소를 따옴표로 감쌉니다.',
     "curl -s '127.0.0.1:8404/stats;csv' | head -1 | tr , '\\n' | cat -n | sed -n '18p;22,23p'    # status, chkfail, chkdown\n"
     "curl -s '127.0.0.1:8404/stats;csv' | awk -F, '$1==\"app\" && $2 ~ /^s/ {print $2, $23}' | sort -k2,2nr | head -1 > /tmp/flap.txt\n"
     "cat /tmp/flap.txt\n\n"
     "# chkfail 은 점검 하나하나의 실패 수, chkdown 은 UP→DOWN 으로 바뀐 횟수다. 깜빡임은 chkdown 과 lastchg(마지막으로 바뀐 뒤 지난 초)로 본다\n"
     "# 통계 화면은 HAProxy 가 뜬 뒤부터 센다. 다시 읽기(-sf)나 다시 시작을 하면 0 부터 다시 센다",
     setup('app 9101 s1; app 9102 s2; app 9103 s3',
           HEAD + "frontend web\n    bind *:8080\n    default_backend app\n\n"
           "listen stats\n    bind 127.0.0.1:8404\n    stats enable\n    stats uri /stats\n\n"
           "backend app\n    option httpchk GET /health\n"
           "    # 이 실습은 깜빡임을 빨리 만들려고 점검을 아주 자주 한다\n"
           "    server s1 127.0.0.1:9101 check inter 200ms fall 1 rise 1\n    server s2 127.0.0.1:9102 check inter 200ms fall 1 rise 1\n"
           "    server s3 127.0.0.1:9103 check inter 200ms fall 1 rise 1\n",
           post=FLAP),
     [chk('/tmp/flap.txt 가 서버 이름과 횟수 한 줄이다', '[ "$(grep -cvE "^[[:space:]]*$" /tmp/flap.txt)" = 1 ]'),
      chk('적은 서버와 횟수가 통계와 맞다',
          '[ -s /var/tmp/.lab_flap ] && [ "$(grep -vE "^[[:space:]]*$" /tmp/flap.txt | tr -s " \\t" "  " | sed "s/^ //; s/ $//")" = "$(cat /var/tmp/.lab_flap)" ]')])

# ---------- 6 monitor-uri
b.nt('앞단 장비가 물어볼 로드밸런서 상태 주소 만들기',
     '이 HAProxy 앞에 클라우드 로드밸런서를 두려 합니다. 클라우드 로드밸런서는 HAProxy 마다 `GET /lb-health` 를 보내 **200 이면 손님을 보내고, 아니면 그 HAProxy 를 뺍니다.**\n\n'
     f'`{C}` 를 고쳐 다시 읽히세요.\n\n'
     '- `/lb-health` 는 HAProxy 가 **직접** 답한다(뒤 서버로 보내지 않는다).\n'
     '- backend app 에 쓸 수 있는 서버가 하나라도 있으면 200, **하나도 없으면 503** 을 준다(뒤가 다 죽은 HAProxy 로는 손님을 보내지 않게).\n'
     '- 그 밖의 요청은 지금처럼 app 으로 간다.\n\n'
     f'시험할 때는 관리 소켓으로 서버를 잠시 뺐다 넣을 수 있습니다: `echo "disable server app/s1" | nc -U {SOCK}`, 되돌리기는 `enable server`. 다시 읽기: `{RELOAD}`',
     'frontend 에 "이 주소로 오면 HAProxy 가 직접 200 을 준다" 는 설정이 있고, 거기에 "이 조건이면 실패(503)로 답한다" 를 덧붙일 수 있습니다. '
     '백엔드에서 쓸 수 있는 서버 수는 `nbsrv(백엔드)` 로 읽습니다.',
     f"sed -i 's#^    default_backend app$#    monitor-uri /lb-health\\n    monitor fail if {{ nbsrv(app) lt 1 }}\\n&#' {C}\n{RELOAD}\n"
     "curl -s -o /dev/null -w '%{http_code}\\n' localhost:8080/lb-health    # 200\n"
     f"for s in s1 s2; do echo \"disable server app/$s\" | nc -U {SOCK}; done\n"
     "curl -s -o /dev/null -w '%{http_code}\\n' localhost:8080/lb-health    # 503\n"
     f"for s in s1 s2; do echo \"enable server app/$s\" | nc -U {SOCK}; done\n\n"
     "# 상태 주소가 HAProxy 프로세스만 보고 늘 200 이면, 뒤가 모두 죽어도 앞단이 손님을 계속 보낸다\n"
     "# monitor-uri 요청은 로그에도 남지 않는다(앞단이 몇 초마다 보내는 점검이 로그를 덮지 않는다)",
     setup('app 9101 s1; app 9102 s2',
           HEAD + "frontend web\n    bind *:8080\n    default_backend app\n\nbackend app\n    option httpchk GET /health\n"
           "    server s1 127.0.0.1:9101 check inter 1s\n    server s2 127.0.0.1:9102 check inter 1s\n"),
     [chk('/lb-health 는 HAProxy 가 직접 200 으로 답한다',
          SDEF + 'for s in s1 s2; do S "enable server app/$s" >/dev/null; done; k=0; '
          'while [ "$(curl -s --max-time 3 -o /dev/null -w "%{http_code}" localhost:8080/lb-health)" != 200 ] && [ $k -lt 30 ]; do k=$((k+1)); sleep 0.2; done; '
          'r=$(curl -s --max-time 3 localhost:8080/lb-health); [ $k -lt 30 ] && [ "$r" != s1 ] && [ "$r" != s2 ]'),
      chk('쓸 서버가 없으면 503, 돌아오면 다시 200 이다',
          SDEF + 'for s in s1 s2; do S "disable server app/$s" >/dev/null; done; sleep 0.3; c1=$(curl -s --max-time 3 -o /dev/null -w "%{http_code}" localhost:8080/lb-health); '
          'S "enable server app/s2" >/dev/null; k=0; while [ "$(curl -s --max-time 3 -o /dev/null -w "%{http_code}" localhost:8080/lb-health)" != 200 ] && [ $k -lt 30 ]; do k=$((k+1)); sleep 0.2; done; '
          'S "enable server app/s1" >/dev/null; [ "$c1" = 503 ] && [ $k -lt 30 ]'),
      chk('그 밖의 요청은 서버로 간다', f'r={names(4)}; [ "$r" = "s1 s2 " ]'),
      chk('설정이 올바르다', VALID)])

b.choice('어느 규칙에도 맞지 않는 요청',
         '다음 설정에서 `curl localhost:8080/shop` 을 보내면 어떻게 될까요?\n\n```\nfrontend web\n    bind *:8080\n    acl is_api path_beg /api\n    use_backend api if is_api\n\nbackend api\n    server a1 127.0.0.1:9001 check\n```',
         'frontend 에서 요청을 보낼 백엔드가 정해지지 않으면 무슨 일이 생길지 생각해 보세요.',
         ['보낼 백엔드가 정해지지 않아 HAProxy 가 직접 503 을 돌려준다',
          '설정 안의 유일한 백엔드인 api 로 대신 보낸다',
          'HAProxy 가 연결을 바로 끊어 curl 이 빈 응답 오류를 낸다',
          'default_backend 가 없다는 설정 오류로 HAProxy 가 뜨지 않는다'], 0,
         '`use_backend` 가 하나도 맞지 않고 `default_backend` 도 없으면 요청을 보낼 곳이 없어 HAProxy 가 503(No server is available)을 직접 돌려줍니다. '
         '백엔드가 하나뿐이어도 저절로 고르지 않고, `default_backend` 가 없는 설정도 검사를 통과하고 뜹니다. 그래서 "어떤 요청이 503" 이면 규칙에 맞는 경로인지 먼저 봅니다.')

b.fill('frontend 와 backend 를 한 구역에',
       '통계 화면처럼 받는 쪽과 보내는 쪽을 따로 나눌 필요가 없는 작은 서비스는 한 구역에 bind 와 server 를 함께 적을 수 있습니다. 빈칸에 들어갈 구역 이름은 무엇일까요?',
       '받는 쪽(frontend)과 보내는 쪽(backend)을 합친 구역입니다.',
       '{0} stats\n    bind 127.0.0.1:8404\n    stats enable\n    stats uri /stats',
       ['listen', 'frontend', 'defaults', 'peers'], [0],
       '`listen` 은 frontend 와 backend 를 합친 구역이라 bind·acl 과 server·balance 를 함께 적을 수 있습니다. '
       '`frontend` 에는 server 를 못 적고, `defaults` 는 공통 값만 두는 구역이며, `peers` 는 HAProxy 끼리 stick-table 을 나누는 구역입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# defaults: 아래 모든 구역이 함께 쓰는 값. 시간 제한 셋이 없으면 경고가 난다
```edit /srv/haproxy/haproxy.cfg
 # 여기에 HAProxy 설정을 쓰세요
+defaults
+    mode http
+    timeout connect 2s
+    timeout client 30s
+    timeout server 30s
```

# frontend: 손님을 받는 곳. 어느 포트에서 받아 어디로 넘길지 적는다
```edit /srv/haproxy/haproxy.cfg
     timeout server 30s
+
+frontend web
+    bind *:8080
+    default_backend app
```

# backend: 요청을 넘길 서버들. roundrobin 은 번갈아 보내기, check 는 헬스체크다
```edit /srv/haproxy/haproxy.cfg
     default_backend app
+
+backend app
+    balance roundrobin
+    server s1 127.0.0.1:9101 check
+    server s2 127.0.0.1:9102 check
```

haproxy -c -f /srv/haproxy/haproxy.cfg
haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid
for i in 1 2 3 4; do curl -s localhost:8080/; done    # s1 s2 s1 s2

# timeout connect·client·server 가 없으면 '경고만' 나고 뜨기는 한다. 그대로 두면 끊긴 손님 연결이 끝없이 남는다
# mode http 를 defaults 에 두면 frontend·backend 가 함께 쓴다. 둘의 mode 가 다르면 설정 검사가 오류를 낸다''',
    2: '''# 주소의 user= 값으로 서버를 고르게 한다. 경로가 달라도 user 가 같으면 같은 서버다
```edit /srv/haproxy/haproxy.cfg
 backend app
-    balance roundrobin
+    balance url_param user
     server s1 127.0.0.1:9101 check inter 1s
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
for u in mina joon; do curl -s "localhost:8080/cart?user=$u"; curl -s "localhost:8080/orders?page=2&user=$u"; done
for i in 1 2 3; do curl -s localhost:8080/; done    # user 가 없으면 번갈아

# url_param 은 값이 없으면 roundrobin 으로 돌아간다. 기본 해시(map-based)는 서버 수가 바뀌면 많은 사용자가 다른 서버로 옮겨 간다. hash-type consistent 면 빠진 서버의 사용자만 옮긴다
# balance source 는 같은 NAT 뒤 손님을 한 서버로 몰고, balance uri 는 경로·파라미터가 바뀌면 서버가 바뀐다''',
    3: '''# 상태 코드뿐 아니라 본문에 이 글자가 있어야 정상으로 본다. 설정 파일에서는 글자 속 빈칸 앞에 \\ 를 붙인다
```edit /srv/haproxy/haproxy.cfg
     option httpchk GET /health
+    http-check expect string status:\\ ok
     server s1 127.0.0.1:9101 check inter 1s
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
sleep 4; echo 'show stat' | nc -U /run/haproxy.sock | cut -d, -f2,18,37    # s2 DOWN L7RSP
for i in 1 2 3 4; do curl -s localhost:8080/; done    # s1 만

# 설정 파일에서 문자열 속 공백은 역슬래시로 이스케이프한다(status:\\ ok). rstring 으로 정규식도 쓸 수 있다
# 앱이 아플 때 200 을 주면 상태 코드만 보는 점검은 속는다. 가장 좋은 고침은 앱이 아플 때 503 을 주게 하는 것이다''',
    4: '''# path_end 는 ? 뒤를 뺀 경로의 끝을 보고, -i 는 대소문자를 가리지 않는다
```edit /srv/haproxy/haproxy.cfg
     bind *:8080
+    acl is_static path_end -i .jpg .png .css .js
+    use_backend static if is_static
     default_backend app
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
for u in /IMG/A.JPG '/site.css?v=3' '/view?file=a.png' /api/items; do echo "$u $(curl -s "localhost:8080$u")"; done

# url_end 를 쓰면 '/site.css?v=3' 은 app 으로, '/view?file=a.png' 는 static 으로 가 둘 다 틀린다
# use_backend 는 위에서부터 처음 맞는 줄을 쓰고, 아무것도 맞지 않으면 default_backend 로 간다''',
    5: EX + '''# 첫 줄이 열 이름이다. chkdown(UP 에서 DOWN 으로 바뀐 횟수)이 몇 번째 칸인지 찾는다
curl -s '127.0.0.1:8404/stats;csv' | head -1 | tr , '\\n' | cat -n | grep chk

# 이름(1, 2번째)과 chkdown(23번째) 칸만 본다. app 의 s1, s2, s3 가운데 가장 큰 것을 고른다
curl -s '127.0.0.1:8404/stats;csv' | cut -d, -f1,2,23

echo 's3 5' > /tmp/flap.txt

# chkfail 은 점검 하나하나의 실패 수, chkdown 은 UP→DOWN 으로 바뀐 횟수다. 깜빡임은 chkdown 과 lastchg(마지막으로 바뀐 뒤 지난 초)로 본다
# 통계 화면은 HAProxy 가 뜬 뒤부터 센다. 다시 읽기(-sf)나 다시 시작을 하면 0 부터 다시 센다''',
    6: '''# /lb-health 로 물으면 HAProxy 가 직접 200 으로 답한다. app 에 살아 있는 서버가 없으면 503 으로 바꾼다
```edit /srv/haproxy/haproxy.cfg
     bind *:8080
+    monitor-uri /lb-health
+    monitor fail if { nbsrv(app) lt 1 }
     default_backend app
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
curl -si localhost:8080/lb-health    # 200
echo 'disable server app/s1; disable server app/s2' | nc -U /run/haproxy.sock; curl -si localhost:8080/lb-health; echo 'enable server app/s1; enable server app/s2' | nc -U /run/haproxy.sock    # 둘 다 빼면 503

# 상태 주소가 HAProxy 프로세스만 보고 늘 200 이면, 뒤가 모두 죽어도 앞단이 손님을 계속 보낸다
# monitor-uri 요청은 로그에도 남지 않는다(앞단이 몇 초마다 보내는 점검이 로그를 덮지 않는다)''',
})

if __name__ == '__main__':
    preview(b)
