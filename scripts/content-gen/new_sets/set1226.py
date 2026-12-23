import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1226: 로드밸런서 단원 143(장애 대응) 실습 — 상황집 98 뒤에 둔다. 실습 5개 + 객관식 1 + 빈칸 1.
# 근거: 2026-12-15 미들웨어 나누기(docs/specs/spec_middleware_split.md) 뒤 장애 대응 단원은 상황집 98 하나뿐이다. 조정자 배정(진짜 haproxy 로 원인 찾고 고치기).
# 샌드박스 linux(etude-linux): 진짜 haproxy 2.4, openssl, python3(뒤 서버 흉내), curl, nc. 관리 소켓은 socat 이 없어 `nc -U` 로 묻는다(1002 와 같다).
#   학습자는 root. 기준값은 /var/tmp/.lab* (위협 모델 안). 채점은 dash.
# 비교한 세트: 98(503 서버 포트 오타·stats 로 DOWN 찾기·백엔드 이름 오타·포트 충돌·-sf 서버 추가), 72:6(헬스체크 경로가 틀림), 1002:5(timeout server 504),
#   1025(redispatch·느린 서버·maxconn), 84(로그·403 차단·429), 1023(앞단 TLS 종단·HTTP→HTTPS·HSTS), 766(nginx 502/504·413).
# 새 각도(모두 진짜 haproxy 증상): 헬스체크에 Host 가 없어 가상 호스트 앱이 404 → 전부 DOWN, http-request 규칙과 use_backend 의 순서,
#   앞단 TLS 종단 뒤의 리다이렉트 루프(X-Forwarded-Proto), 뒤 서버가 HTTPS 로 바뀐 뒤 502 와 ssl 만 붙이면 안 뜨는 설정(ca-file·verify),
#   큰 쿠키로 나는 400(show errors·tune.bufsize).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

C = "/srv/haproxy/haproxy.cfg"
SOCK = "/run/haproxy.sock"

APP_PY = r'''# 실습용 작은 HTTP 서버: python3 app.py 포트 이름 [host=도메인] [tls=인증서,키]
#   host= 를 주면 Host 헤더가 그 도메인이 아닐 때 404(가상 호스트). /health 는 ok, 그 밖은 본문이 서버 이름이다
import sys, ssl
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
port, name = int(sys.argv[1]), sys.argv[2]
opt = dict(a.split('=', 1) for a in sys.argv[3:])
class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): pass
    def do_GET(self):
        host = (self.headers.get('Host') or '').split(':')[0].lower()
        code, out = 200, ('ok\n' if self.path == '/health' else name + '\n')
        if 'host' in opt and host != opt['host']:
            code, out = 404, 'unknown host\n'
        b = out.encode()
        self.send_response(code)
        self.send_header('Content-Type', 'text/plain')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)
s = ThreadingHTTPServer(('127.0.0.1', port), H)
if 'tls' in opt:
    c, k = opt['tls'].split(',')
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(c, k)
    s.socket = ctx.wrap_socket(s.socket, server_side=True)
s.serve_forever()
'''

COMMON = r'''pkill -x haproxy 2>/dev/null; pkill -f '^python3 /srv/lab/' 2>/dev/null; sleep 0.3
rm -rf /srv/haproxy /srv/lab /tmp/*.txt /var/tmp/.lab*; mkdir -p /srv/haproxy /srv/lab
waitport() { i=0; while ! nc -z 127.0.0.1 $1 2>/dev/null && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done; }
app() { (setsid python3 /srv/lab/app.py "$@" </dev/null >/dev/null 2>&1 &); waitport $1; }
# cert 이름 CN [CA이름]: EC 키와 인증서를 만든다. CA 를 주면 그 CA 로 서명한다
cert() { if [ -n "$3" ]; then
  openssl req -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -keyout $1.key -out $1.csr -subj "/CN=$2" 2>/dev/null
  openssl x509 -req -in $1.csr -CA $3.pem -CAkey $3.key -CAcreateserial -out $1.pem -days 365 2>/dev/null; rm -f $1.csr
else openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -keyout $1.key -out $1.pem -days 365 -subj "/CN=$2" 2>/dev/null; fi; }
'''

def setup(body, cfg, post=''):
    script = (COMMON + put('/srv/lab/app.py', APP_PY) + '\n' + body + '\n' + put(C, cfg)
              + f'\nhaproxy -D -f {C} -p /run/haproxy.pid; sleep 2\n' + post + '\n')
    return put('/tmp/.lab_c.sh', script) + '; sh /tmp/.lab_c.sh; rc=$?; rm -f /tmp/.lab_c.sh; exit $rc'

HEAD = (f"global\n    stats socket {SOCK} mode 600 level admin\n\n"
        "defaults\n    mode http\n    timeout connect 1s\n    timeout client 10s\n    timeout server 10s\n\n")

SDEF = f'S() {{ echo "$1" | nc -U -w1 {SOCK}; }}; '
VALID = f'haproxy -c -q -f {C}'
RELOAD = f"haproxy -c -f {C} && haproxy -D -f {C} -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)"

b = SetBuilder(1226, 'HAProxy 장애 손연습: 헬스체크의 Host, 규칙 순서, 리다이렉트 루프, HTTPS 로 바뀐 뒤 서버, 큰 쿠키 400',
               '진짜 HAProxy 에 실제로 자주 나는 장애를 심어 두었습니다. 증상(503·403·리다이렉트 루프·502·400)에서 출발해 상태 화면·설정 검사·오류 기록으로 원인을 찾고, '
               '설정을 고쳐 끊김 없이 다시 읽힙니다.',
               'linux', '로드밸런서', 143, 99, '🚑',
               [{"title": "HAProxy 2.4 설정 설명서: http-check send", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-http-check%20send"},
                {"title": "HAProxy 2.4 설정 설명서: server ssl·verify·ca-file", "url": "https://docs.haproxy.org/2.4/configuration.html#5.2-verify"},
                {"title": "HAProxy 2.4 관리 설명서: show errors", "url": "https://docs.haproxy.org/2.4/management.html#9.3-show%20errors"}], 1226)
b.use_case = '헬스체크는 다 DOWN 인데 앱은 멀쩡할 때, 규칙을 더했더니 엉뚱한 곳으로 갈 때, HTTPS 리다이렉트가 끝없이 돌 때, 일부 손님만 400 을 받을 때 원인을 찾아 고칠 수 있어요.'

# ---------- 1 헬스체크의 Host
b.nt('앱은 멀쩡한데 서버가 전부 DOWN: 헬스체크 요청 고치기',
     f'`curl -H "Host: app.example.com" localhost:8080/` 이 503 입니다. 그런데 앱 서버 둘(a: 9101, b: 9102)에 직접 붙으면 `curl -H "Host: app.example.com" 127.0.0.1:9101/health` 가 ok 를 줍니다. '
     '이 앱은 한 서버에 여러 사이트를 두는 구조라 **Host 헤더가 app.example.com 이 아닌 요청에는 404** 를 줍니다.\n\n'
     f'원인을 찾아 `{C}` 를 고치고 다시 읽혀서, 두 서버가 헬스체크를 통과하고(점검 코드 200) 손님 요청이 다시 가게 하세요. 헬스체크를 끄거나 404 를 정상으로 보면 안 됩니다.\n\n'
     f'서버 상태와 마지막 점검 결과는 관리 소켓에 물어봅니다: `echo "show stat" | nc -U {SOCK} | cut -d, -f1,2,18,37,38`(이름·상태·점검 결과·점검 코드).',
     '`option httpchk GET /health` 는 Host 헤더 없이 요청합니다. 2.4 에서는 `option httpchk` 아래에 `http-check send` 로 점검 요청을 정합니다. '
     '모양: `http-check send meth 메서드 uri 경로 ver HTTP/1.1 hdr 헤더이름 값`. 다시 읽기는 `-sf $(cat /run/haproxy.pid)`.',
     f"echo 'show stat' | nc -U {SOCK} | cut -d, -f1,2,18,37,38    # L7STS 404\n"
     f"sed -i 's#^    option httpchk GET /health#    option httpchk\\n    http-check send meth GET uri /health ver HTTP/1.1 hdr Host app.example.com#' {C}\n"
     f"{RELOAD}\nsleep 3\necho 'show stat' | nc -U {SOCK} | cut -d, -f1,2,18,37,38    # UP L7OK 200\n"
     "curl -H 'Host: app.example.com' localhost:8080/\n\n"
     "# 점검 요청과 손님 요청이 다르면(Host·경로·인증) 이런 일이 난다. 점검 결과 칸(L7STS)과 코드(404)가 먼저 볼 곳이다\n"
     "# 옛 방식 'option httpchk GET /health HTTP/1.1\\r\\nHost:\\ app.example.com' 도 되지만 2.4 는 경고를 낸다",
     setup('app 9101 a host=app.example.com; app 9102 b host=app.example.com',
           HEAD + "frontend web\n    bind *:8080\n    default_backend app\n\n"
           "backend app\n    balance roundrobin\n    option httpchk GET /health\n"
           "    server a 127.0.0.1:9101 check inter 1s\n    server b 127.0.0.1:9102 check inter 1s\n"),
     [chk('두 서버 모두 헬스체크를 통과한다(UP, L7OK, 200)',
          SDEF + 'k=0; while [ "$(S "show stat" | awk -F, \'$1=="app" && ($2=="a"||$2=="b") && $18=="UP" && $37=="L7OK" && $38==200\' | wc -l)" != 2 ] && [ $k -lt 30 ]; do k=$((k+1)); sleep 0.2; done; [ $k -lt 30 ]'),
      chk('손님 요청이 서버로 간다', 'r=$(curl -s --max-time 3 -H "Host: app.example.com" localhost:8080/); [ "$r" = a ] || [ "$r" = b ]'),
      chk('설정이 올바르다', VALID)])

# ---------- 2 규칙 순서
CFG2 = (HEAD + "frontend web\n    bind *:8080\n"
        "    acl is_api        path_beg /api/\n    acl is_admin_api  path_beg /api/admin/\n    acl from_office   src 127.0.0.2\n"
        "    http-request deny deny_status 403 if is_admin_api\n    http-request allow if is_admin_api from_office\n"
        "    use_backend api   if is_api\n    use_backend admin if is_admin_api\n    default_backend web\n\n"
        "backend web\n    server w1 127.0.0.1:9101\n\nbackend api\n    server p1 127.0.0.1:9102\n\nbackend admin\n    server m1 127.0.0.1:9103\n")
b.nt('사무실에서도 403, 관리 API 가 엉뚱한 서버로: 규칙 순서 고치기',
     f'`{C}` 에 관리 API(`/api/admin/` 으로 시작)를 위한 규칙을 더했습니다. 바라는 동작은 이렇습니다.\n\n'
     '- `/api/admin/` 요청은 **사무실에서만** 받고 admin 백엔드(본문 `admin`)로 보낸다. 사무실 밖이면 403.\n'
     '- 그 밖의 `/api/` 요청은 api 백엔드(본문 `api`), 나머지는 web 백엔드(본문 `web`).\n\n'
     '그런데 사무실에서도 관리 API 가 403 입니다. 이 실습에서는 출발 주소 127.0.0.2 를 사무실로 봅니다(`curl --interface 127.0.0.2 localhost:8080/api/admin/users`). '
     '보통 요청은 127.0.0.1 에서 옵니다. 규칙을 고치고 다시 읽혀 위 동작이 모두 맞게 하세요.',
     '`http-request` 규칙은 위에서부터 차례로 보고 allow·deny 를 처음 만나면 거기서 끝납니다. `use_backend` 도 위에서부터 보고 처음 맞는 줄을 씁니다. '
     '하나를 고치면 다음 증상이 보일 수 있으니 세 가지 요청을 모두 다시 해 봅니다.',
     "curl -s --interface 127.0.0.2 localhost:8080/api/admin/users    # 403\n"
     f"sed -i '/^    http-request allow/d; s/^    http-request deny deny_status 403 if is_admin_api$/    http-request deny deny_status 403 if is_admin_api !from_office/' {C}\n"
     f"sed -i '/^    use_backend api /d; s/^\\(    use_backend admin if is_admin_api\\)$/\\1\\n    use_backend api   if is_api/' {C}\n"
     f"grep -E 'http-request|use_backend' {C}\n{RELOAD}\n"
     "curl -s --interface 127.0.0.2 localhost:8080/api/admin/users    # admin\n"
     "curl -s localhost:8080/api/admin/users                          # 403\n"
     "curl -s localhost:8080/api/orders                               # api\n\n"
     "# 'deny ... if 관리 !사무실' 처럼 조건 하나로 쓰면 순서에 덜 민감하다. 좁은 조건(/api/admin/)을 넓은 조건(/api/)보다 위에 둔다\n"
     "# haproxy -c 는 순서 실수를 잡지 못한다. 규칙을 바꾸면 경우마다 요청을 보내 본다",
     setup('app 9101 web; app 9102 api; app 9103 admin', CFG2),
     [chk('사무실의 관리 API 요청은 admin 으로 간다', '[ "$(curl -s --max-time 3 --interface 127.0.0.2 localhost:8080/api/admin/users)" = admin ]'),
      chk('사무실 밖의 관리 API 요청은 403 이다', '[ "$(curl -s --max-time 3 -o /dev/null -w "%{http_code}" localhost:8080/api/admin/users)" = 403 ]'),
      chk('나머지 API 는 api 로, 그 밖은 web 으로 간다',
          '[ "$(curl -s --max-time 3 localhost:8080/api/orders)" = api ] && [ "$(curl -s --max-time 3 --interface 127.0.0.2 localhost:8080/api/orders)" = api ] && [ "$(curl -s --max-time 3 localhost:8080/)" = web ]'),
      chk('설정이 올바르다', VALID)])

# ---------- 3 리다이렉트 루프
CFG3 = (HEAD + "frontend web\n    bind 127.0.0.1:8080\n    http-request redirect scheme https code 301 unless { ssl_fc }\n    default_backend app\n\n"
        "backend app\n    server a1 127.0.0.1:9101 check inter 1s\n\n"
        "# ---- 아래는 앞단 TLS 종단(클라우드 로드밸런서 역할)이다. 고치지 않는다 ----\n"
        "frontend edge\n    bind 127.0.0.1:8443 ssl crt /srv/lab/edge.pem\n    http-request set-header X-Forwarded-Proto https\n    default_backend to_web\n\n"
        "backend to_web\n    server web 127.0.0.1:8080\n")
EDGE = "awk '/^frontend edge/{p=1} p' " + C
b.nt('HTTPS 로 들어와도 끝없이 HTTPS 로 돌려보낸다: 리다이렉트 루프',
     f'앞단 로드밸런서(이 실습에서는 같은 설정 파일 끝의 `edge`, 127.0.0.1:8443)가 TLS 를 끝내고 우리 HAProxy(`web`, 127.0.0.1:8080)에 평문 HTTP 로 넘깁니다. '
     '넘길 때 원래 손님이 HTTPS 였다는 뜻으로 `X-Forwarded-Proto: https` 헤더를 붙입니다.\n\n'
     '평문으로 온 손님을 HTTPS 로 돌려보내려고 `web` 에 리다이렉트를 넣었더니, 이제 **HTTPS 로 들어온 손님까지** 301 을 받아 브라우저가 "리디렉션 횟수가 너무 많습니다" 를 냅니다. '
     '`curl -sk -D - -o /dev/null -H "Host: www.example.com" https://127.0.0.1:8443/` 로 보면 HTTPS 로 왔는데도 301 과 https 주소의 location 이 돌아옵니다.\n\n'
     '`web` 만 고쳐 다시 읽히세요. HTTPS 로 온 손님은 앱 응답(본문 `a1`)을 받고, 평문으로 직접 온 손님은 여전히 https 주소로 301 을 받아야 합니다. 파일 끝의 edge·to_web 은 고치지 않습니다.',
     '`ssl_fc` 는 "이 HAProxy 에 TLS 로 붙었는가" 입니다. 앞단이 TLS 를 끝냈다면 우리 HAProxy 입장에서는 늘 평문입니다. 앞단이 남긴 헤더는 `req.hdr(헤더이름)` 으로 읽고, '
     '조건은 `unless 조건1 || 조건2` 처럼 이을 수 있습니다. `curl -sk -D - -o /dev/null URL` 로 응답 헤더(Location)를 봅니다.',
     "curl -sk -D - -o /dev/null -H 'Host: www.example.com' https://127.0.0.1:8443/    # 301, location: https://www.example.com/\n"
     f"sed -i 's/unless {{ ssl_fc }}$/unless {{ ssl_fc }} || {{ req.hdr(x-forwarded-proto) -i https }}/' {C}\n{RELOAD}\n"
     "curl -sk -H 'Host: www.example.com' https://127.0.0.1:8443/    # a1\n"
     "curl -s -D - -o /dev/null -H 'Host: www.example.com' http://127.0.0.1:8080/x    # 301 https://www.example.com/x\n\n"
     "# 앞단에서 TLS 를 끝내면 뒤에서는 ssl_fc 가 늘 거짓이다. 앞단이 알려 주는 헤더(X-Forwarded-Proto)를 함께 본다\n"
     "# 이 헤더는 손님도 꾸밀 수 있으니 8080 은 앞단에서만 닿게 둔다(여기서는 127.0.0.1 에만 열었다)",
     setup('app 9101 a1\ncd /srv/lab && cert edge www.example.com && cat edge.pem edge.key > edge.pem.tmp && mv edge.pem.tmp edge.pem && rm -f edge.key; cd /', CFG3,
           post=EDGE + ' > /var/tmp/.lab_edge'),
     [chk('HTTPS 로 온 손님은 앱 응답을 받는다',
          '[ "$(curl -sk --max-time 3 -H "Host: www.example.com" https://127.0.0.1:8443/)" = a1 ]'),
      chk('평문으로 직접 온 손님은 https 주소로 301 을 받는다',
          'for h in "" "X-Forwarded-Proto: http"; do r=$(curl -s --max-time 3 -o /dev/null -w "%{http_code} %{redirect_url}" -H "Host: www.example.com" -H "$h" http://127.0.0.1:8080/x); [ "$r" = "301 https://www.example.com/x" ] || exit 1; done'),
      chk('앞단(edge·to_web) 설정은 그대로다', f'{EDGE} | cmp -s - /var/tmp/.lab_edge'),
      chk('설정이 올바르다', VALID)])

# ---------- 4 뒤 서버가 HTTPS 로
CFG4_RUN = HEAD + "frontend web\n    bind *:8080\n    default_backend app\n\nbackend app\n    server s1 127.0.0.1:9443 check inter 1s\n"
CFG4_DISK = CFG4_RUN.replace('9443 check', '9443 ssl check')
b.nt('뒤 서버가 HTTPS 로 바뀐 뒤 502, ssl 을 붙였더니 안 뜬다',
     '앱 서버 s1(127.0.0.1:9443)이 보안 점검 뒤 HTTPS 로만 받게 바뀌었습니다. 그 뒤로 `curl localhost:8080/` 이 **502** 입니다. '
     f'동료가 `{C}` 의 server 줄에 `ssl` 을 붙이고 다시 읽으려 했지만 실패했고, 지금도 옛 설정의 프로세스가 돌고 있습니다.\n\n'
     '사내 CA 인증서는 `/srv/lab/ca.pem` 입니다. 설정을 고쳐 다시 읽히고, HAProxy 가 **사내 CA 가 서명한 인증서를 가진 서버에만** HTTPS 로 붙게 하세요(인증서 검사를 끄면 안 됩니다). '
     '성공하면 본문 `secure` 가 옵니다.',
     '먼저 `haproxy -c -f 설정` 의 ALERT 를 읽습니다. server 줄의 `ssl` 은 뒤 서버와 TLS 로 이야기한다는 뜻이고, 2.4 는 기본으로 서버 인증서를 검사(`verify required`)하므로 '
     '무엇으로 검사할지(`ca-file 경로`)를 알려 줘야 합니다. `openssl s_client -connect 127.0.0.1:9443 </dev/null` 로 서버가 주는 인증서를 볼 수 있습니다.',
     f"curl -s -o /dev/null -w '%{{http_code}}\\n' localhost:8080/    # 502: 평문 HTTP 를 TLS 포트에 보냈다\nhaproxy -c -f {C}    # verify is enabled by default but no CA file specified\n"
     f"sed -i 's#^    server s1 127.0.0.1:9443 ssl #    server s1 127.0.0.1:9443 ssl verify required ca-file /srv/lab/ca.pem #' {C}\n{RELOAD}\nsleep 2\n"
     "curl -s localhost:8080/    # secure\n\n"
     "# 'verify none' 은 누가 서버인 척해도 붙는다. 내부망이라도 CA 로 검사하고, 이름까지 보려면 verifyhost 나 sni 를 더한다\n"
     "# ssl 을 붙이면 헬스체크도 TLS 로 한다(show stat 의 점검 결과가 L6OK)",
     setup('cd /srv/lab && cert ca "Lab Internal CA" && cert app app.internal ca && rm -f ca.key ca.srl\n'
           'cd /var/tmp && cert .lab_rogue app.internal; cd /\n'
           'app 9443 secure tls=/srv/lab/app.pem,/srv/lab/app.key\n'
           '(setsid python3 /srv/lab/app.py 9444 rogue tls=/var/tmp/.lab_rogue.pem,/var/tmp/.lab_rogue.key </dev/null >/dev/null 2>&1 &); waitport 9444',
           CFG4_RUN, post=put(C, CFG4_DISK)),
     [chk('손님 요청이 HTTPS 로 서버에 닿는다', 'k=0; while [ "$(curl -s --max-time 3 localhost:8080/)" != secure ] && [ $k -lt 20 ]; do k=$((k+1)); sleep 0.2; done; [ $k -lt 20 ]'),
      chk('사내 CA 가 서명하지 않은 서버에는 붙지 않는다',
          SDEF + 'S "set server app/s1 addr 127.0.0.1 port 9444" >/dev/null; sleep 0.3; r=$(curl -s --max-time 4 localhost:8080/); '
          'S "set server app/s1 addr 127.0.0.1 port 9443" >/dev/null; k=0; while [ "$(curl -s --max-time 3 localhost:8080/)" != secure ] && [ $k -lt 25 ]; do k=$((k+1)); sleep 0.2; done; [ "$r" != rogue ]'),
      chk('설정이 올바르다', VALID)])

# ---------- 5 큰 쿠키 400
b.nt('일부 손님만 400 Bad Request: 큰 쿠키',
     '로그인한 손님 일부가 `400 Bad Request` 를 받는다는 신고가 왔습니다. 앱 서버에 직접 붙으면 같은 요청이 잘 됩니다. 마케팅 도구가 쿠키를 잔뜩 붙여 **헤더가 20KB 가 넘는** 손님이 있다고 합니다. '
     '`curl -s -o /dev/null -w "%{http_code}" -H "Cookie: big=$(head -c 20000 /dev/zero | tr "\\0" x)" localhost:8080/` 로 재현됩니다.\n\n'
     f'관리 소켓의 오류 기록으로 HAProxy 가 거절한 요청을 확인하고, `{C}` 를 고쳐 **헤더가 24KB 인 요청까지** 받게 다시 읽히세요. '
     '메모리를 생각해 버퍼는 64KB(65536) 를 넘기지 않습니다.',
     f'`echo "show errors" | nc -U {SOCK}` 는 HAProxy 가 형식이 틀렸거나 너무 커서 거절한 요청을 그 자리(error at position)와 함께 보여 줍니다. '
     '요청 헤더 전체는 버퍼 하나(기본 16384바이트)에 들어가야 합니다. global 의 `tune.bufsize 바이트` 로 버퍼 크기를 바꿉니다. 다시 읽기는 `-sf $(cat /run/haproxy.pid)`.',
     f"echo 'show errors' | nc -U {SOCK} | head -8    # invalid request, len 16320, error at position 16320\n"
     f"sed -i 's/^global$/global\\n    tune.bufsize 32768/' {C}\n{RELOAD}\nsleep 1\n"
     "curl -s -o /dev/null -w '%{http_code}\\n' -H \"Cookie: big=$(head -c 24000 /dev/zero | tr '\\0' x)\" localhost:8080/    # 200\n\n"
     "# bufsize 는 연결마다 버퍼 두 개씩 쓰므로 두 배로 키우면 연결당 메모리도 두 배가 된다. 근본 해결은 쓰지 않는 쿠키를 줄이는 것이다\n"
     "# 손님에게는 400 만 보이고 서버 로그에는 아무것도 없다. 이럴 때 show errors 가 HAProxy 가 거절한 요청을 보여 준다",
     setup('app 9101 a',
           HEAD + "frontend web\n    bind *:8080\n    default_backend app\n\nbackend app\n    server s1 127.0.0.1:9101 check inter 1s\n"),
     [chk('헤더가 24KB 인 요청이 앱에 닿는다',
          'c=$(head -c 24000 /dev/zero | tr "\\0" x); k=0; while [ "$(curl -s --max-time 3 -H "Cookie: big=$c" localhost:8080/)" != a ] && [ $k -lt 15 ]; do k=$((k+1)); sleep 0.2; done; [ $k -lt 15 ]'),
      chk('보통 요청도 그대로 된다', '[ "$(curl -s --max-time 3 localhost:8080/)" = a ]'),
      chk('설정이 올바르고 버퍼는 64KB 이하다',
          VALID + f' && awk \'$1=="tune.bufsize"{{v=$2+0; n++}} END{{exit !(n==0 || v<=65536)}}\' {C}')])

b.choice('로그의 종료 상태 읽기',
         'HAProxy 로그 한 줄 끝 가까이에 손님 연결이 끝난 사정이 네 글자로 찍힙니다. 503 이 난 줄에 `SC--` 가 찍혀 있다면 무슨 뜻일까요? (첫 글자는 누가 끝냈는지, 둘째 글자는 그때 어느 단계였는지)',
         '첫 글자는 연결을 끝낸 쪽, 둘째 글자는 그때 세션이 있던 단계입니다.',
         ['서버가 연결을 거절했다(닫힌 포트 등)', '서버가 응답 헤더를 보내기 전에 timeout server 가 지났다', '손님이 응답을 다 받기 전에 끊었다', 'HAProxy 규칙(deny)이 요청을 거절했다'], 0,
         '`SC--` 는 연결 단계에서 서버(또는 그 앞 장비)가 연결을 거절했다는 뜻입니다(RST 등). 서버 주소·포트·프로세스가 떠 있는지를 봅니다. 연결 시간 초과(timeout connect)는 소문자 `sC--` 로 찍힙니다. '
         '`sH--` 는 서버 응답 헤더를 기다리다 timeout server 가 지난 것(504), `CD--` 는 손님이 데이터 단계에서 끊은 것, `PR--` 는 프록시가 규칙으로 거절한 것입니다.')

b.fill('헬스체크는 통과하는데 실제 요청이 실패하는 서버 빼기',
       '서버 s3 의 /health 는 늘 200 이지만, 실제 손님 요청에는 5xx 를 자주 냅니다. HAProxy 가 손님 요청의 결과를 지켜보다 연속 10번 실패하면 그 서버를 DOWN 으로 만들게 하려면 빈칸에 무엇을 적을까요?',
       '실제 트래픽을 지켜볼 층(layer)을 정하는 옵션입니다. HTTP 응답 코드까지 보려면 7층입니다.',
       'server s3 192.0.2.13:8080 check observe {0} error-limit 10 on-error mark-down',
       ['layer7', 'layer4', 'httpchk', 'agent-check'], [0],
       '`observe layer7` 은 손님 요청의 HTTP 응답(5xx 등)을 지켜보고, `error-limit` 번 연속 실패하면 `on-error` 동작(mark-down 은 DOWN 처리)을 합니다. '
       '`layer4` 는 연결 성공 여부만 봅니다. DOWN 이 된 뒤에는 헬스체크가 다시 성공해야 돌아오므로, /health 가 실제 기능을 반영하게 고치는 것도 함께 합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 상태, 점검 결과, 점검이 받은 코드를 본다
echo 'show stat' | nc -U /run/haproxy.sock | cut -d, -f1,2,18,37,38    # L7STS 404

# 점검 요청에는 Host 헤더가 없어 앱이 404 로 답한다. 손님 요청처럼 Host 를 붙여 보내게 한다
```edit /srv/haproxy/haproxy.cfg
     balance roundrobin
-    option httpchk GET /health
+    option httpchk
+    http-check send meth GET uri /health ver HTTP/1.1 hdr Host app.example.com
     server a 127.0.0.1:9101 check inter 1s
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
sleep 3; echo 'show stat' | nc -U /run/haproxy.sock | cut -d, -f1,2,18,37,38    # UP L7OK 200
curl -H 'Host: app.example.com' localhost:8080/

# 점검 요청과 손님 요청이 다르면(Host·경로·인증) 이런 일이 난다. 점검 결과 칸(L7STS)과 코드(404)가 먼저 볼 곳이다
# 옛 방식 'option httpchk GET /health HTTP/1.1\\r\\nHost:\\ app.example.com' 도 되지만 2.4 는 경고를 낸다''',
    2: '''curl -s --interface 127.0.0.2 localhost:8080/api/admin/users    # 403

# 규칙은 위에서부터 보고 처음 맞는 줄에서 끝난다. deny 가 먼저라 사무실도 막혔으니 "사무실이 아니면"(!from_office)을 붙인다.
# /api/admin/ 은 /api/ 에도 맞으니 admin 줄을 api 줄보다 위로 올린다.
# allow 줄은 이제 할 일이 없어 지운다
```edit /srv/haproxy/haproxy.cfg
     acl from_office   src 127.0.0.2
-    http-request deny deny_status 403 if is_admin_api
-    http-request allow if is_admin_api from_office
+    http-request deny deny_status 403 if is_admin_api !from_office
+    use_backend admin if is_admin_api
     use_backend api   if is_api
-    use_backend admin if is_admin_api
     default_backend web
```

grep -E 'http-request|use_backend' /srv/haproxy/haproxy.cfg
haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
curl -s --interface 127.0.0.2 localhost:8080/api/admin/users    # admin
curl -s localhost:8080/api/admin/users                          # 403
curl -s localhost:8080/api/orders                               # api

# 'deny ... if 관리 !사무실' 처럼 조건 하나로 쓰면 순서에 덜 민감하다. 좁은 조건(/api/admin/)을 넓은 조건(/api/)보다 위에 둔다
# haproxy -c 는 순서 실수를 잡지 못한다. 규칙을 바꾸면 경우마다 요청을 보내 본다''',
    3: '''curl -sk -D - -o /dev/null -H 'Host: www.example.com' https://127.0.0.1:8443/    # 301, location: https://www.example.com/

# 앞단이 https 로 받았다고 알려 준 요청(X-Forwarded-Proto: https)은 돌려보내지 않는다
```edit /srv/haproxy/haproxy.cfg
     bind 127.0.0.1:8080
-    http-request redirect scheme https code 301 unless { ssl_fc }
+    http-request redirect scheme https code 301 unless { ssl_fc } || { req.hdr(x-forwarded-proto) -i https }
     default_backend app
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
curl -sk -H 'Host: www.example.com' https://127.0.0.1:8443/    # a1
curl -s -D - -o /dev/null -H 'Host: www.example.com' http://127.0.0.1:8080/x    # 301 https://www.example.com/x

# 앞단에서 TLS 를 끝내면 뒤에서는 ssl_fc 가 늘 거짓이다. 앞단이 알려 주는 헤더(X-Forwarded-Proto)를 함께 본다
# 이 헤더는 손님도 꾸밀 수 있으니 8080 은 앞단에서만 닿게 둔다(여기서는 127.0.0.1 에만 열었다)''',
    4: '''curl -s -o /dev/null -w '%{http_code}\\n' localhost:8080/    # 502: 평문 HTTP 를 TLS 포트에 보냈다
haproxy -c -f /srv/haproxy/haproxy.cfg    # verify is enabled by default but no CA file specified

# 뒤 서버의 인증서를 어느 CA 로 확인할지 적는다
```edit /srv/haproxy/haproxy.cfg
 backend app
-    server s1 127.0.0.1:9443 ssl check inter 1s
+    server s1 127.0.0.1:9443 ssl verify required ca-file /srv/lab/ca.pem check inter 1s
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
sleep 2; curl -s localhost:8080/    # secure

# 'verify none' 은 누가 서버인 척해도 붙는다. 내부망이라도 CA 로 검사하고, 이름까지 보려면 verifyhost 나 sni 를 더한다
# ssl 을 붙이면 헬스체크도 TLS 로 한다(show stat 의 점검 결과가 L6OK)''',
    5: '''# 24000 글자짜리 쿠키로 400 을 만들고, HAProxy 가 왜 거절했는지 물어본다
curl -s -o /dev/null -w '%{http_code}\\n' -H "Cookie: big=$(head -c 24000 /dev/zero | tr '\\0' x)" localhost:8080/
echo 'show errors' | nc -U /run/haproxy.sock | head -8    # invalid request, len 16320, error at position 16320

# 요청 헤더를 담는 버퍼의 기본값은 16384 바이트다. 큰 쿠키가 들어가게 두 배로 늘린다
```edit /srv/haproxy/haproxy.cfg
 global
+    tune.bufsize 32768
     stats socket /run/haproxy.sock mode 600 level admin
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
sleep 1; curl -s -o /dev/null -w '%{http_code}\\n' -H "Cookie: big=$(head -c 24000 /dev/zero | tr '\\0' x)" localhost:8080/    # 200

# bufsize 는 연결마다 버퍼 두 개씩 쓰므로 두 배로 키우면 연결당 메모리도 두 배가 된다. 근본 해결은 쓰지 않는 쿠키를 줄이는 것이다
# 손님에게는 400 만 보이고 서버 로그에는 아무것도 없다. 이럴 때 show errors 가 HAProxy 가 거절한 요청을 보여 준다''',
})

if __name__ == '__main__':
    preview(b)
