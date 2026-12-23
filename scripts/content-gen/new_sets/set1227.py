import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1227: 로드밸런서 단원 141(HAProxy 운영) 실습 — 1225 뒤에 둔다. 실습 6개 + 객관식 1 + 빈칸 1.
# 근거: 2026-12-15 미들웨어 나누기(docs/specs/spec_middleware_split.md) 뒤 로드밸런서 분야 실습 보강. 조정자 배정(L7: map 파일 도메인 분기·헤더 기반 라우팅·요청·응답 헤더 고치기).
# 샌드박스 linux(etude-linux): 진짜 haproxy 2.4. 뒤 서버는 python3 작은 HTTP 서버(본문 첫 줄이 서버 이름, /headers 는 받은 요청 헤더를 돌려줌).
#   관리 소켓은 socat 이 없어 `nc -U` 로 묻는다. 도메인 배정·바꿀 도메인·점검 안내 번호는 실행마다 무작위이고 기준값은 /var/tmp/.lab_answer(위협 모델 안). 채점은 dash.
# 비교한 세트: 51(acl path 로 나누기), 72:5(Host acl 로 도메인 둘 나누기)·72:7(루트 리다이렉트), 84(403·429·balance uri), 1002:3·7(X-Forwarded-For),
#   1023(HSTS 응답 헤더·HTTP→HTTPS), 1025(쿠키 고정), 1112:2(요금제 한도 map), 1071(API 키 한도), 1080(캐시), 766(nginx 헤더 전달·접두사 떼기),
#   1225(같은 단원: drain·set weight·server-state-file·agent-check·set server addr), 1223(배포 파이프라인 쪽 각도: 자동 되돌리기 스크립트, 블루그린, 부하 중 롤링 — 런타임 운영 도구는 1225·1227 이 맡기로 조정).
# 새 각도: 도메인 여러 개를 map 파일 한 줄로(Host 의 포트·대소문자), 다시 읽지 않고 map 바꾸기(add/set map), 헤더·쿠키 값으로 나누기(req.cook 함정),
#   손님이 꾸민 요청 헤더 지우기와 요청 ID 붙이기, 응답의 내부 주소 Location·버전 노출 헤더 고치기, 서버가 다 빠졌을 때 점검 안내 페이지.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

C = "/srv/haproxy/haproxy.cfg"
SOCK = "/run/haproxy.sock"
MAP = "/srv/haproxy/hosts.map"
ANS = "/var/tmp/.lab_answer"

APP_PY = r'''# 실습용 작은 HTTP 서버: python3 app.py 포트 이름
#   /headers 는 받은 요청 헤더를, /login 은 내부 주소로 302, /partner 는 바깥 주소로 302, 그 밖은 본문이 서버 이름이다
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
port, name = int(sys.argv[1]), sys.argv[2]
class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): pass
    def do_GET(self):
        code, extra, out = 200, [], name + '\n'
        q = self.path.split('?', 1)[1] if '?' in self.path else ''
        if self.path.startswith('/headers'):
            out = name + '\n' + ''.join(f'{k}: {v}\n' for k, v in self.headers.items())
        elif self.path.startswith('/login'):
            code, extra = 302, [('Location', f'http://127.0.0.1:{port}/account/home' + ('?' + q if q else ''))]
        elif self.path.startswith('/partner'):
            code, extra = 302, [('Location', 'https://partner.example.net/welcome')]
        b = out.encode()
        self.send_response(code)
        self.send_header('Content-Type', 'text/plain')
        self.send_header('Content-Length', str(len(b)))
        self.send_header('X-Powered-By', 'Express 4.17.1')
        for k, v in extra:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(b)
ThreadingHTTPServer(('127.0.0.1', port), H).serve_forever()
'''

COMMON = r'''pkill -x haproxy 2>/dev/null; pkill -f '^python3 /srv/lab/' 2>/dev/null; sleep 0.3
rm -rf /srv/haproxy /srv/lab /tmp/*.txt /var/tmp/.lab*; mkdir -p /srv/haproxy /srv/lab
waitport() { i=0; while ! nc -z 127.0.0.1 $1 2>/dev/null && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done; }
app() { (setsid python3 /srv/lab/app.py $1 $2 </dev/null >/dev/null 2>&1 &); waitport $1; }
'''

def setup(body, cfg_cmd, post=''):
    script = (COMMON + put('/srv/lab/app.py', APP_PY) + '\n' + body + '\n' + cfg_cmd
              + f'\nhaproxy -D -f {C} -p /run/haproxy.pid; sleep 1.5\n' + post + '\ncat /run/haproxy.pid > /var/tmp/.lab_pid\n')
    return put('/tmp/.lab_c.sh', script) + '; sh /tmp/.lab_c.sh; rc=$?; rm -f /tmp/.lab_c.sh; exit $rc'

HEAD = (f"global\n    stats socket {SOCK} mode 600 level admin\n\n"
        "defaults\n    mode http\n    timeout connect 1s\n    timeout client 10s\n    timeout server 10s\n\n")

SDEF = f'S() {{ echo "$1" | nc -U -w1 {SOCK}; }}; '
VALID = f'haproxy -c -q -f {C}'
SAME = ('[ "$(ps -eo pid=,stat=,comm= | awk \'$3=="haproxy" && $2!~/^Z/ {print $1}\')" = "$(cat /var/tmp/.lab_pid)" ]')
RELOAD = f"haproxy -c -f {C} && haproxy -D -f {C} -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)"

BES = ['web', 'shop', 'blog', 'api', 'docs']
APPS5 = '; '.join(f'app {9101 + i} {n}' for i, n in enumerate(BES))
BACKENDS = ''.join(f"backend be_{n}\n    server {n}1 127.0.0.1:{9101 + i}\n\n" for i, n in enumerate(BES))
POOL = 'shop store mall blog news story api open-api partner-api docs help manual'

# 도메인 배정 만들기: 앞의 python 은 표준 입력 없이 돈다. 결과는 CSV(학습자용)와 기준값(채점용)
GEN1 = r'''python3 - <<'PYEOF'
import random
pool = '%s'.split()
names = random.sample(pool, 9)
bes = ['be_shop', 'be_blog', 'be_api', 'be_docs']
assign = bes + [random.choice(bes) for _ in range(4)]
random.shuffle(assign)
rows = [(n + '.example.com', b) for n, b in zip(names, assign)]
with open('/srv/lab/domains.csv', 'w') as f:
    f.write('domain,backend\n' + ''.join(f'{d},{b}\n' for d, b in rows))
with open('/var/tmp/.lab_answer', 'w') as f:
    f.write(''.join(f'{d} {b}\n' for d, b in rows))
    f.write(f'UNKNOWN {names[8]}.example.com\n')
PYEOF''' % POOL

b = SetBuilder(1227, 'HAProxy L7 손연습: map 파일로 도메인 나누기, 다시 읽지 않고 도메인 바꾸기, 헤더·쿠키로 나누기, 요청·응답 헤더 고치기, 점검 안내 페이지',
               '진짜 HAProxy 에서 요청 내용(Host·헤더·쿠키)을 보고 나누고, 오가는 헤더를 고칩니다. 도메인 여러 개를 map 파일 하나로 나누고, 실행 중에 도메인을 더하고 옮기고, '
               '헤더와 쿠키로 새 버전에 보내고, 손님이 꾸민 헤더를 지우고 요청 ID 를 붙이고, 응답에 새는 내부 주소와 버전을 감추고, 서버가 모두 빠졌을 때 안내 페이지를 돌려줍니다.',
               'linux', '로드밸런서', 141, 95, '🧭',
               [{"title": "HAProxy 2.4 설정 설명서: map 변환기", "url": "https://docs.haproxy.org/2.4/configuration.html#7.3.1-map"},
                {"title": "HAProxy 2.4 설정 설명서: http-request", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-http-request"},
                {"title": "HAProxy 2.4 설정 설명서: http-response", "url": "https://docs.haproxy.org/2.4/configuration.html#4.2-http-response"},
                {"title": "HAProxy 2.4 관리 설명서: add map·set map", "url": "https://docs.haproxy.org/2.4/management.html#9.3-add%20map"}], 1227)
b.use_case = '도메인이 수십 개인 프록시를 한 줄 규칙과 map 파일로 관리하고, 새 버전 시험·헤더 위조 막기·내부 주소 감추기를 프록시에서 할 때 써요.'

# ---------- 1 map 파일로 도메인 나누기
CFG1 = (HEAD + "frontend web\n    bind *:8080\n"
        "    # 도메인마다 acl 두 줄씩 늘어나는 옛 방식. 지금은 두 도메인만 적혀 있다\n"
        "    acl host_a hdr(host) -i DOM_A\n    use_backend BE_A if host_a\n"
        "    acl host_b hdr(host) -i DOM_B\n    use_backend BE_B if host_b\n"
        "    default_backend be_web\n\n" + BACKENDS)
CFG1_CMD = (put(C, CFG1) + "\nset -- $(sed -n '1p;2p' " + ANS + " | tr '\\n' ' ')\n"
            f"sed -i \"s/DOM_A/$1/; s/BE_A/$2/; s/DOM_B/$3/; s/BE_B/$4/\" {C}")
ROUTE1 = (f'grep -v "^UNKNOWN" {ANS} | awk \'{{d=$1; if (NR%2) d=toupper(d); else d=d":8080"; print d, $2}}\' | '
          'while read h be; do [ "$(curl -s --max-time 3 -H "Host: $h" localhost:8080/)" = "${be#be_}" ] || exit 1; done')
b.nt('도메인 여러 개를 map 파일 한 줄로 나누기',
     f'`{C}` 의 frontend web 은 도메인마다 `acl` 과 `use_backend` 를 한 쌍씩 적는 방식이라 두 도메인만 들어가 있습니다. 운영팀이 보낸 `/srv/lab/domains.csv` 에는 '
     '도메인과 보낼 백엔드가 여덟 줄 있습니다.\n\n'
     f'1. CSV 를 HAProxy map 파일 `{MAP}`(한 줄에 `도메인 백엔드`, 빈칸으로 나눔)로 만드세요.\n'
     '2. frontend web 의 도메인 규칙을 **map 을 쓰는 `use_backend` 한 줄**로 바꾸세요. map 에 없는 도메인은 be_web 으로 갑니다.\n'
     '3. 손님의 Host 헤더는 `Shop.Example.com` 처럼 대문자가 섞이거나 `shop.example.com:8080` 처럼 포트가 붙어 올 수 있습니다. 이런 요청도 맞게 가야 합니다.\n\n'
     '다시 읽힌 뒤 `curl -H "Host: 도메인" localhost:8080/` 의 본문이 백엔드 이름(be_ 를 뺀 것)입니다.',
     '`use_backend %[표본,변환기,...]` 처럼 쓰면 요청에서 꺼낸 값으로 백엔드 이름을 정합니다. Host 는 `req.hdr(host)`, 소문자로는 `lower`, '
     '`:` 앞만 남기기는 `field(1,:)`, 파일에서 찾기는 `map(파일경로,못찾을때값)` 변환기입니다. CSV 머리줄은 `tail -n +2`, 쉼표는 `tr , " "` 로 바꿉니다.',
     f"tail -n +2 /srv/lab/domains.csv | tr , ' ' > {MAP}\ncat {MAP}\n"
     f"sed -i '/^    acl host_/d; /^    use_backend /d' {C}\n"
     f"sed -i 's#^    default_backend be_web#    use_backend %[req.hdr(host),field(1,:),lower,map({MAP},be_web)]\\n&#' {C}\n"
     f"{RELOAD}\n"
     "curl -s -H \"Host: $(sed -n 2p /srv/lab/domains.csv | cut -d, -f1 | tr a-z A-Z):8080\" localhost:8080/\n\n"
     "# 도메인이 늘어도 설정은 그대로이고 map 파일 한 줄만 더한다. map 은 해시로 찾아 수천 줄이어도 빠르다\n"
     "# Host 에 포트가 붙는 일은 흔하다(비표준 포트, 일부 클라이언트). 대소문자도 정규화한 뒤 찾는다",
     setup(APPS5 + '\n' + GEN1, CFG1_CMD),
     [chk('CSV 의 도메인이 모두 맞는 백엔드로 간다(대소문자·포트가 섞여도)', ROUTE1),
      chk('map 에 없는 도메인은 be_web 으로 간다', f'u=$(awk \'$1=="UNKNOWN"{{print $2}}\' {ANS}); [ "$(curl -s --max-time 3 -H "Host: $u" localhost:8080/)" = web ]'),
      chk('도메인 규칙이 map 을 쓰는 use_backend 한 줄이다',
          f'[ "$(grep -c "^[[:space:]]*use_backend" {C})" = 1 ] && grep "^[[:space:]]*use_backend" {C} | grep -q "map"'),
      chk('설정이 올바르다', VALID)])

# ---------- 2 다시 읽지 않고 map 바꾸기
GEN2 = r'''python3 - <<'PYEOF'
import random
pool = '%s'.split()
names = random.sample(pool, 7)
bes = ['be_shop', 'be_blog', 'be_api', 'be_docs']
rows = [(n + '.example.com', random.choice(bes)) for n in names[:6]]
new = (names[6] + '.example.com', random.choice(bes))
mv = random.choice(rows)
to = random.choice([x for x in bes if x != mv[1]])
keep = random.choice([r for r in rows if r != mv])
with open('/srv/haproxy/hosts.map', 'w') as f:
    f.write(''.join(f'{d} {b}\n' for d, b in rows))
with open('/srv/lab/ticket.txt', 'w') as f:
    f.write(f'요청 1. 새 도메인 {new[0]} 를 {new[1]} 로 보내 주세요.\n요청 2. {mv[0]} 를 {mv[1]} 에서 {to} 로 옮겨 주세요.\n'
            '지금 큰 파일을 내려받는 손님이 붙어 있으니 HAProxy 를 다시 읽거나 다시 시작하지 마세요.\n')
with open('/var/tmp/.lab_answer', 'w') as f:
    f.write(f'NEW {new[0]} {new[1]}\nMOVE {mv[0]} {to} {mv[1]}\nKEEP {keep[0]} {keep[1]}\n')
PYEOF''' % POOL
CFG2 = (HEAD + "frontend web\n    bind *:8080\n" f"    use_backend %[req.hdr(host),field(1,:),lower,map({MAP},be_web)]\n"
        "    default_backend be_web\n\n" + BACKENDS)
b.nt('다시 읽지 않고 도메인 더하고 옮기기',
     f'도메인은 map 파일 `{MAP}` 으로 나눕니다. `/srv/lab/ticket.txt` 의 요청 두 가지(새 도메인 더하기, 한 도메인을 다른 백엔드로 옮기기)를 처리하세요.\n\n'
     '- **실행 중인 HAProxy 에 바로** 반영합니다(다시 읽기·다시 시작 금지).\n'
     '- 다음에 다시 읽을 때도 남도록 map 파일도 고칩니다. 옮긴 도메인은 파일에 새 백엔드 한 줄만 남아야 합니다.\n\n'
     f'관리 소켓은 `echo "명령" | nc -U {SOCK}` 로 씁니다.',
     f'HAProxy 는 map 파일을 시작할 때 한 번 읽어 메모리에 둡니다. 소켓 명령 `show map {MAP}` 로 메모리 내용을 보고, `add map 파일 키 값` 은 새 줄을 더하고 '
     '`set map 파일 키 값` 은 있는 키의 값을 바꿉니다. 같은 키를 add 로 한 번 더 넣으면 앞의 줄이 먼저 찾아집니다.',
     f"cat /srv/lab/ticket.txt\n"
     "set -- $(awk 'NR==1{print $5, $7} NR==2{print $3, $7}' /srv/lab/ticket.txt)    # 새도메인 새백엔드 옮길도메인 옮길백엔드\n"
     f"echo \"add map {MAP} $1 $2\" | nc -U {SOCK}\n"
     f"echo \"set map {MAP} $3 $4\" | nc -U {SOCK}\n"
     f"echo 'show map {MAP}' | nc -U {SOCK}\n"
     f"echo \"$1 $2\" >> {MAP}\nsed -i \"s/^$3 .*/$3 $4/\" {MAP}\ncat {MAP}\n"
     "curl -s -H \"Host: $1\" localhost:8080/; curl -s -H \"Host: $3\" localhost:8080/\n\n"
     "# 소켓으로만 바꾸면 다음 다시 읽기 때 파일 내용으로 돌아가고, 파일만 고치면 다시 읽기 전까지 반영되지 않는다. 늘 둘 다 한다\n"
     "# 같은 키를 add map 으로 또 넣으면 옛 줄이 먼저 찾아져 '바꿨는데 안 바뀐' 것처럼 보인다(del map 으로 지울 수 있다)",
     setup(APPS5 + '\n' + GEN2, put(C, CFG2)),
     [chk('새 도메인과 옮긴 도메인이 실행 중인 HAProxy 에서 맞게 간다',
          f'while read k d be old; do [ "$(curl -s --max-time 3 -H "Host: $d" localhost:8080/)" = "${{be#be_}}" ] || exit 1; done < {ANS}'),
      chk('map 파일에도 반영했고 옮긴 도메인은 한 줄뿐이다',
          f'set -- $(grep "^NEW" {ANS}); grep -Eq "^$2[[:space:]]+$3[[:space:]]*$" {MAP} && set -- $(grep "^MOVE" {ANS}) && '
          f'[ "$(grep -Ec "^$2[[:space:]]" {MAP})" = 1 ] && grep -Eq "^$2[[:space:]]+$3[[:space:]]*$" {MAP} && set -- $(grep "^KEEP" {ANS}) && grep -Eq "^$2[[:space:]]+$3[[:space:]]*$" {MAP}'),
      chk('HAProxy 프로세스는 그대로다', SAME)])

# ---------- 3 헤더·쿠키로 나누기
CFG3 = (HEAD + "frontend web\n    bind *:8080\n    default_backend stable\n\n"
        "backend stable\n    server st1 127.0.0.1:9101\n\nbackend v2\n    server v21 127.0.0.1:9102\n\nbackend beta\n    server bt1 127.0.0.1:9103\n")
CASES3 = [('', '', 'stable'), ('X-Api-Version: 2', '', 'v2'), ('X-Api-Version: 20', '', 'stable'), ('X-Api-Version: 1', '', 'stable'),
          ('', 'beta=yes', 'beta'), ('', 'lang=ko; beta=yes', 'beta'), ('', 'notbeta=yes', 'stable'), ('', 'beta=no', 'stable'), ('', 'beta=yes2', 'stable'),
          ('X-Api-Version: 2', 'beta=yes', 'beta'), ('X-Api-Version: 2', 'notbeta=yes', 'v2')]
def case3(cases):
    def args(h, c):
        return (f' -H "{h}"' if h else '') + (f' -H "Cookie: {c}"' if c else '')
    return ' && '.join(f'[ "$(curl -s --max-time 3{args(h, c)} localhost:8080/)" = {want} ]' for h, c, want in cases)
b.nt('헤더와 쿠키 값으로 새 버전에 보내기',
     f'`{C}` 의 frontend web 은 모든 요청을 stable 로 보냅니다. 다음처럼 나누게 고치고 다시 읽히세요(본문이 백엔드 이름입니다).\n\n'
     '1. 쿠키 `beta` 의 값이 정확히 `yes` 이면 **beta** (아래 2보다 먼저 봅니다).\n'
     '2. 요청 헤더 `X-Api-Version` 의 값이 정확히 `2` 이면 **v2**.\n'
     '3. 나머지는 **stable**.\n\n'
     '쿠키 헤더에는 `lang=ko; beta=yes` 처럼 여러 쿠키가 함께 오고, `notbeta=yes` 같은 다른 쿠키도 있습니다. 확인 예: `curl -H "Cookie: lang=ko; beta=yes" localhost:8080/`.',
     '헤더 값은 `req.hdr(이름)`, 쿠키 하나의 값은 `req.cook(이름)` 으로 꺼냅니다. 정확히 같은지는 `-m str 값` 으로 봅니다(예: `acl is_x req.hdr(X-Foo) -m str 1`). '
     '쿠키 헤더 전체에서 글자를 찾으면(`hdr_sub(cookie)`) 이름이 비슷한 다른 쿠키에도 걸립니다. use_backend 는 위의 줄부터 봅니다.',
     f"sed -i 's#^    default_backend stable#    acl is_beta req.cook(beta) -m str yes\\n    acl is_v2 req.hdr(x-api-version) -m str 2\\n    use_backend beta if is_beta\\n    use_backend v2 if is_v2\\n&#' {C}\n"
     f"{RELOAD}\n"
     "curl -s -H 'Cookie: lang=ko; beta=yes' localhost:8080/    # beta\ncurl -s -H 'Cookie: notbeta=yes' localhost:8080/          # stable\n"
     "curl -s -H 'X-Api-Version: 2' localhost:8080/            # v2\n\n"
     "# hdr_sub(cookie) beta=yes 는 notbeta=yes 에도, hdr_beg 은 쿠키 순서에 따라 빗나간다. 쿠키는 req.cook 으로 이름을 정확히 꺼낸다\n"
     "# 헤더·쿠키로 나누는 카나리는 손님이 직접 고를 수 있으니 내부 사용자·시험용으로 쓰고, 무작위 비율은 weight 로 나눈다",
     setup('app 9101 stable; app 9102 v2; app 9103 beta', put(C, CFG3)),
     [chk('beta 쿠키가 정확히 yes 일 때만 beta 로 간다', case3([c for c in CASES3 if c[1]])),
      chk('X-Api-Version 이 정확히 2 일 때만 v2 로 간다', case3([c for c in CASES3 if c[0] and not c[1]])),
      chk('아무것도 없으면 stable 로 간다', case3([c for c in CASES3 if not c[0] and not c[1]])),
      chk('설정이 올바르다', VALID)])

# ---------- 4 요청 헤더 고치기
b.nt('손님이 꾸민 헤더 지우고 요청 ID 붙이기',
     '뒤 서버 앱은 `X-User-Role` 헤더가 `admin` 이면 관리자 화면을 보여 줍니다. 이 헤더는 원래 앞단 인증 서버만 붙이는 것인데, **손님이 직접 붙여 보내도 그대로 전달**되고 있습니다. '
     '또 여러 서버 로그를 한 요청으로 묶을 `X-Request-ID` 가 없습니다.\n\n'
     f'`{C}` 를 고쳐 다시 읽히세요.\n\n'
     '1. 손님이 보낸 `X-User-Role` 은 (대소문자가 달라도) 뒤 서버에 가지 않게 지웁니다.\n'
     '2. 모든 요청에 HAProxy 가 새로 만든 `X-Request-ID` 를 하나 붙입니다. 요청마다 달라야 하고, 손님이 같은 이름으로 보낸 값은 쓰지 않습니다.\n\n'
     '`curl -s localhost:8080/headers` 는 뒤 서버가 받은 요청 헤더를 그대로 보여 줍니다.',
     '`http-request del-header 이름` 은 헤더를 지우고(이름은 대소문자를 가리지 않음), `http-request set-header 이름 값` 은 있던 값을 지우고 새로 넣습니다. '
     '값에는 `%[표본]` 을 쓸 수 있고, `uuid` 표본은 요청마다 새 UUID 를 줍니다.',
     f"sed -i 's#^    default_backend app#    http-request del-header X-User-Role\\n    http-request set-header X-Request-ID %[uuid]\\n&#' {C}\n"
     f"{RELOAD}\n"
     "curl -s -H 'X-User-Role: admin' -H 'X-Request-ID: fake' localhost:8080/headers\n\n"
     "# set-header 는 같은 이름의 헤더를 모두 지우고 하나를 넣는다. add-header 는 그대로 두고 하나를 더한다\n"
     "# 손님이 보낸 요청 ID 를 이어 쓰고 싶다면 형식·길이를 검사한 뒤 쓴다. unique-id-format 으로 로그와 같은 ID 를 쓸 수도 있다",
     setup('app 9101 a1', put(C, HEAD + "frontend web\n    bind *:8080\n    default_backend app\n\nbackend app\n    server a1 127.0.0.1:9101\n")),
     [chk('손님이 보낸 X-User-Role 이 뒤 서버에 가지 않는다',
          'r=$(curl -s --max-time 3 -H "X-User-Role: admin" -H "x-user-role: admin" -H "X-Note: keep" localhost:8080/headers); '
          'echo "$r" | grep -qi "^x-note: keep" && ! echo "$r" | grep -qi "^x-user-role"'),
      chk('요청마다 새 X-Request-ID 가 하나씩 붙는다',
          'g() { curl -s --max-time 3 -H "X-Request-ID: fake" localhost:8080/headers | grep -i "^x-request-id:"; }; a=$(g); c=$(g); '
          '[ "$(echo "$a" | grep -c .)" = 1 ] && [ "$(echo "$c" | grep -c .)" = 1 ] && [ "$a" != "$c" ] && '
          'v=$(echo "$a" | cut -d: -f2- | tr -d " \\r"); [ -n "$v" ] && [ "$v" != fake ]'),
      chk('설정이 올바르다', VALID)])

# ---------- 5 응답 헤더 고치기
b.nt('응답에 새는 내부 주소와 버전 감추기',
     '뒤 서버 둘(s1: 9101, s2: 9102)은 자기가 내부 주소에 있다고 생각해서, 로그인 뒤 이동 주소를 `Location: http://127.0.0.1:9101/account/home?...` 처럼 보냅니다. '
     '손님 브라우저는 이 주소로 갈 수 없습니다. 또 응답에 `Server`(파이썬 버전)와 `X-Powered-By`(프레임워크 버전) 헤더가 붙어 공격자에게 버전을 알려 줍니다.\n\n'
     f'`{C}` 를 고쳐 다시 읽히세요.\n\n'
     '1. Location 이 `http://127.0.0.1:포트` 로 시작하면 그 부분을 `https://www.example.com` 으로 바꿉니다. 뒤의 경로와 `?` 뒤 값은 그대로 둡니다. 바깥 주소(`https://partner.example.net/...`)로 가는 Location 은 건드리지 않습니다.\n'
     '2. 응답에서 `Server` 와 `X-Powered-By` 헤더를 지웁니다.\n\n'
     '확인: `curl -s -D - -o /dev/null "localhost:8080/login?t=1"`, `curl -s -D - -o /dev/null localhost:8080/partner`.',
     '응답 헤더는 `http-response` 규칙으로 고칩니다. `http-response replace-header 이름 정규식 바꿀값` 은 그 헤더 값이 정규식에 맞을 때 '
     '값 전체를 바꿀값으로 대체합니다. 그래서 남길 부분은 정규식에서 괄호로 받아 바꿀값에 `\\1`(첫 괄호)로 붙입니다. 지우기는 `http-response del-header 이름`. 두 서버의 포트가 다르니 정규식으로 받습니다.',
     f"sed -i 's#^    default_backend app#    http-response replace-header Location ^http://127\\\\.0\\\\.0\\\\.1:[0-9]+(.*)$ https://www.example.com\\\\1\\n    http-response del-header Server\\n    http-response del-header X-Powered-By\\n&#' {C}\n"
     f"grep http-response {C}\n{RELOAD}\n"
     "for i in 1 2; do curl -s -D - -o /dev/null 'localhost:8080/login?t=1' | grep -i '^location'; done\n"
     "curl -s -D - -o /dev/null localhost:8080/partner | grep -i '^location'\n\n"
     "# 근본 해결은 앱이 X-Forwarded-Host·X-Forwarded-Proto 를 보고 바른 주소를 만드는 것이다. 프록시에서 고치는 것은 앱을 바로 못 고칠 때의 다리다\n"
     "# 버전 헤더를 지워도 공격이 막히지는 않지만, 알려진 취약 버전을 찾아다니는 자동 스캐너의 표적이 되는 것을 줄인다",
     setup('app 9101 s1; app 9102 s2',
           put(C, HEAD + "frontend web\n    bind *:8080\n    default_backend app\n\nbackend app\n    balance roundrobin\n    server s1 127.0.0.1:9101\n    server s2 127.0.0.1:9102\n")),
     [chk('내부 주소 Location 이 바깥 주소로 바뀌고 경로·값은 그대로다',
          't=$(od -An -N4 -tu4 /dev/urandom | tr -d " "); for i in 1 2 3 4; do '
          'l=$(curl -s --max-time 3 -D - -o /dev/null "localhost:8080/login?t=$t" | grep -i "^location:" | cut -d" " -f2- | tr -d "\\r"); '
          '[ "$l" = "https://www.example.com/account/home?t=$t" ] || exit 1; done'),
      chk('바깥 주소로 가는 Location 은 그대로다',
          '[ "$(curl -s --max-time 3 -D - -o /dev/null localhost:8080/partner | grep -i "^location:" | cut -d" " -f2- | tr -d "\\r")" = "https://partner.example.net/welcome" ]'),
      chk('Server·X-Powered-By 헤더가 없고 응답은 그대로다',
          'for i in 1 2; do h=$(curl -s --max-time 3 -D - -o /tmp/.b localhost:8080/); echo "$h" | grep -q "^HTTP/1.1 200" && grep -Eqx "s[12]" /tmp/.b && '
          '! echo "$h" | grep -Eqi "^(server|x-powered-by):" || exit 1; done; rm -f /tmp/.b'),
      chk('설정이 올바르다', VALID)])

# ---------- 6 점검 안내 페이지
MAINT = "/srv/lab/maint.html"
# 앞선 체크가 시간 초과로 끊겨 서버가 멈춘 채 남았으면 다시 띄운다
REVIVE = 'for p in 1 2; do nc -z 127.0.0.1 910$p || (setsid python3 /srv/lab/app.py 910$p s$p </dev/null >/dev/null 2>&1 &); done; '
b.nt('서버가 모두 빠지면 점검 안내 페이지 돌려주기',
     f'backend app 의 서버 둘(s1: 9101, s2: 9102)이 모두 빠지면 지금은 손님이 HAProxy 기본 503 화면을 봅니다. 디자인팀이 만든 `{MAINT}` 를 보여 주려 합니다.\n\n'
     f'`{C}` 를 고쳐 다시 읽히세요.\n\n'
     f'- backend app 에 **쓸 수 있는 서버가 하나도 없을 때만** 상태 503, 본문 `{MAINT}` 내용, 헤더 `Retry-After: 120` 으로 답합니다(Content-Type 은 `text/html; charset=utf-8`).\n'
     '- 한 대라도 살아 있으면 평소처럼 서버가 답합니다. 서버 줄과 헬스체크는 그대로 둡니다.\n\n'
     '채점은 서버를 하나씩 멈췄다가 다시 띄웁니다. 직접 해 보려면 `pkill -f "^python3 /srv/lab/app.py 9101"` 로 멈추고 `(setsid python3 /srv/lab/app.py 9101 s1 >/dev/null 2>&1 &)` 로 다시 띄웁니다.',
     '`nbsrv(백엔드)` 는 그 백엔드에서 지금 쓸 수 있는 서버 수입니다. `http-request return status 코드 content-type "형식" file 경로 hdr 이름 값 if 조건` 은 서버에 보내지 않고 HAProxy 가 바로 답합니다. '
     '조건은 `{ nbsrv(api) lt 2 }` 처럼 중괄호로 그 자리에 적을 수 있습니다.',
     f"sed -i 's#^    default_backend app#    http-request return status 503 content-type \"text/html; charset=utf-8\" file {MAINT} hdr Retry-After 120 if {{ nbsrv(app) eq 0 }}\\n&#' {C}\n"
     f"{RELOAD}\n"
     "pkill -f '^python3 /srv/lab/app.py 910[12]'; sleep 3\ncurl -s -D - localhost:8080/\n"
     "(setsid python3 /srv/lab/app.py 9101 s1 >/dev/null 2>&1 &); (setsid python3 /srv/lab/app.py 9102 s2 >/dev/null 2>&1 &)\nsleep 2\n\n"
     "# errorfile 503 파일 도 비슷하지만 그 파일에 상태 줄·헤더까지 직접 적어야 하고, 모든 503(대기열 시간 초과 등)에 나온다\n"
     "# Retry-After 는 검색 로봇과 클라이언트에게 언제 다시 오라고 알린다. 점검 중 503 은 검색 순위에도 덜 해롭다",
     setup('app 9101 s1; app 9102 s2\n'
           f'n=M-$(od -An -N2 -tu2 /dev/urandom | tr -d " "); echo "$n" > {ANS}\n'
           f'printf \'<!doctype html>\\n<meta charset="utf-8">\\n<h1>지금 점검 중이에요</h1>\\n<p>잠시 뒤 다시 와 주세요. 안내 번호 %s</p>\\n\' "$n" > {MAINT}',
           put(C, HEAD + "frontend web\n    bind *:8080\n    default_backend app\n\n"
               "backend app\n    option httpchk GET /\n    server s1 127.0.0.1:9101 check inter 1s fall 1 rise 1\n    server s2 127.0.0.1:9102 check inter 1s fall 1 rise 1\n")),
     [chk('한 대가 빠져도 남은 서버가 평소처럼 답한다',
          SDEF + REVIVE + 'k=0; while [ "$(S "show stat" | grep -c "^app,s[12],.*,UP")" != 2 ] && [ $k -lt 25 ]; do k=$((k+1)); sleep 0.2; done; '
          "pkill -f '^python3 /srv/lab/app.py 9101'; k=0; while ! S 'show stat' | grep -q '^app,s1,.*,DOWN' && [ $k -lt 25 ]; do k=$((k+1)); sleep 0.2; done; "
          'r=$(for i in 1 2 3 4; do curl -s --max-time 3 -w " %{http_code}" localhost:8080/ | tr -d "\\n"; echo; done | sort -u); '
          '(setsid python3 /srv/lab/app.py 9101 s1 </dev/null >/dev/null 2>&1 &); k=0; while ! S "show stat" | grep -q "^app,s1,.*,UP" && [ $k -lt 25 ]; do k=$((k+1)); sleep 0.2; done; [ "$r" = "s2 200" ]'),
      chk('모두 빠지면 안내 페이지를 503 과 Retry-After 로 준다',
          SDEF + REVIVE + "pkill -f '^python3 /srv/lab/app.py 910[12]'; k=0; while [ \"$(S 'show stat' | grep -c '^app,s[12],.*,DOWN')\" != 2 ] && [ $k -lt 25 ]; do k=$((k+1)); sleep 0.2; done; "
          'h=$(curl -s --max-time 3 -D - -o /tmp/.b localhost:8080/ | tr -d "\\r"); '
          '(setsid python3 /srv/lab/app.py 9101 s1 </dev/null >/dev/null 2>&1 &); (setsid python3 /srv/lab/app.py 9102 s2 </dev/null >/dev/null 2>&1 &); '
          f'ok=0; echo "$h" | grep -q "^HTTP/1.1 503" && echo "$h" | grep -qix "retry-after: 120" && echo "$h" | grep -qi "^content-type: text/html" && grep -qF "$(cat {ANS})" /tmp/.b && cmp -s /tmp/.b {MAINT} && ok=1; rm -f /tmp/.b; '
          'k=0; while [ "$(S "show stat" | grep -c "^app,s[12],.*,UP")" != 2 ] && [ $k -lt 25 ]; do k=$((k+1)); sleep 0.2; done; [ $ok = 1 ]'),
      chk('평소 요청은 서버가 답한다', 'r=$(curl -s --max-time 3 localhost:8080/); [ "$r" = s1 ] || [ "$r" = s2 ]'),
      chk('설정이 올바르다', VALID)])

b.choice('map 파일만 고쳤을 때',
         '도메인을 map 파일로 나누고 있습니다. 새 도메인 한 줄을 map 파일 끝에 더하고 저장만 했습니다(다시 읽기도, 소켓 명령도 하지 않음). 그 도메인으로 오는 요청은 어떻게 될까요?',
         'HAProxy 가 map 파일을 언제 읽는지 생각해 보세요.',
         ['못 찾을 때 값(기본 백엔드)으로 간다', '새 줄대로 바로 그 백엔드로 간다', 'HAProxy 가 파일 바뀜을 알고 스스로 다시 읽는다', '요청이 거절되고 400 이 난다'], 0,
         'HAProxy 는 map 파일을 시작(또는 다시 읽기) 때 한 번 메모리로 읽고 그 뒤로는 파일을 보지 않습니다. 그래서 새 줄은 다시 읽기 전까지 없는 것과 같아 `map(파일,기본값)` 의 기본값이 쓰입니다. '
         '바로 반영하려면 소켓의 `add map`·`set map` 을 함께 씁니다.')

b.fill('쿠키 하나의 값으로 나누기',
       '쿠키 헤더가 `lang=ko; ab=green; sid=1` 처럼 옵니다. 쿠키 `ab` 의 값이 정확히 `green` 일 때만 참인 acl 을 만들려고 합니다. 빈칸에 알맞은 표본을 고르세요.',
       '쿠키 헤더 전체가 아니라 이름 하나의 값을 꺼내는 표본입니다.',
       'acl is_green {0}(ab) -m str green',
       ['req.cook', 'req.hdr', 'hdr_sub', 'path'], [0],
       '`req.cook(ab)` 는 쿠키 헤더에서 이름이 정확히 `ab` 인 쿠키의 값만 꺼냅니다. `req.hdr(ab)` 는 `ab` 라는 이름의 헤더를 찾으니 쿠키가 아니고, '
       '`hdr_sub(cookie)` 처럼 헤더 전체에서 글자를 찾으면 `xab=green` 같은 다른 쿠키에도 걸립니다. `path` 는 요청 경로입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# 첫 줄(열 이름)을 빼고 쉼표를 빈칸으로 바꾸면 map 파일이 된다
tail -n +2 /srv/lab/domains.csv | tr , ' ' > /srv/haproxy/hosts.map
cat /srv/haproxy/hosts.map

# Host 에서 콜론 앞만 떼고(field) 소문자로 바꾼(lower) 이름을 map 에서 찾는다. 없으면 be_web 이다
```edit /srv/haproxy/haproxy.cfg
-    acl host_a hdr(host) -i docs.example.com
-    use_backend be_api if host_a
-    acl host_b hdr(host) -i api.example.com
-    use_backend be_shop if host_b
+    use_backend %[req.hdr(host),field(1,:),lower,map(/srv/haproxy/hosts.map,be_web)]
     default_backend be_web
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
while read d b; do echo "$d $b $(curl -s -H "Host: $d:8080" localhost:8080/)"; done < /srv/haproxy/hosts.map    # 도메인, 적은 백엔드, 실제로 답한 백엔드

# 도메인이 늘어도 설정은 그대로이고 map 파일 한 줄만 더한다. map 은 해시로 찾아 수천 줄이어도 빠르다
# Host 에 포트가 붙는 일은 흔하다(비표준 포트, 일부 클라이언트). 대소문자도 정규화한 뒤 찾는다''',
    2: EX + '''cat /srv/lab/ticket.txt; cat /srv/haproxy/hosts.map

# 지금 도는 HAProxy 에 바로 반영한다. 없던 도메인은 add, 있던 도메인은 set 이다
echo "add map /srv/haproxy/hosts.map partner-api.example.com be_shop" | nc -U /run/haproxy.sock
echo "set map /srv/haproxy/hosts.map api.example.com be_docs" | nc -U /run/haproxy.sock
echo 'show map /srv/haproxy/hosts.map' | nc -U /run/haproxy.sock

# 다음에 다시 읽어도 남게 파일도 똑같이 고친다
echo "partner-api.example.com be_shop" >> /srv/haproxy/hosts.map
sed -i 's/^api.example.com .*/api.example.com be_docs/' /srv/haproxy/hosts.map
cat /srv/haproxy/hosts.map

curl -s -H 'Host: partner-api.example.com' localhost:8080/
curl -s -H 'Host: api.example.com' localhost:8080/

# 소켓으로만 바꾸면 다음 다시 읽기 때 파일 내용으로 돌아가고, 파일만 고치면 다시 읽기 전까지 반영되지 않는다. 늘 둘 다 한다
# 같은 키를 add map 으로 또 넣으면 옛 줄이 먼저 찾아져 '바꿨는데 안 바뀐' 것처럼 보인다(del map 으로 지울 수 있다)''',
    3: '''# 쿠키와 헤더에서 이름을 정확히 꺼내(req.cook, req.hdr) 값이 같은지(-m str) 본다.
# use_backend 는 위에서부터 처음 맞는 줄을 쓴다
```edit /srv/haproxy/haproxy.cfg
     bind *:8080
+    acl is_beta req.cook(beta) -m str yes
+    acl is_v2 req.hdr(x-api-version) -m str 2
+    use_backend beta if is_beta
+    use_backend v2 if is_v2
     default_backend stable
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
curl -s -H 'Cookie: lang=ko; beta=yes' localhost:8080/    # beta
curl -s -H 'Cookie: notbeta=yes' localhost:8080/          # stable
curl -s -H 'X-Api-Version: 2' localhost:8080/            # v2

# hdr_sub(cookie) beta=yes 는 notbeta=yes 에도, hdr_beg 은 쿠키 순서에 따라 빗나간다. 쿠키는 req.cook 으로 이름을 정확히 꺼낸다
# 헤더·쿠키로 나누는 카나리는 손님이 직접 고를 수 있으니 내부 사용자·시험용으로 쓰고, 무작위 비율은 weight 로 나눈다''',
    4: '''# 손님이 보낸 X-User-Role 은 지우고, X-Request-ID 는 새로 만든 값으로 덮는다
```edit /srv/haproxy/haproxy.cfg
     bind *:8080
+    http-request del-header X-User-Role
+    http-request set-header X-Request-ID %[uuid]
     default_backend app
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
curl -s -H 'X-User-Role: admin' -H 'X-Request-ID: fake' localhost:8080/headers

# set-header 는 같은 이름의 헤더를 모두 지우고 하나를 넣는다. add-header 는 그대로 두고 하나를 더한다
# 손님이 보낸 요청 ID 를 이어 쓰고 싶다면 형식·길이를 검사한 뒤 쓴다. unique-id-format 으로 로그와 같은 ID 를 쓸 수도 있다''',
    5: '''# Location 헤더에서 내부 주소와 포트만 바깥 주소로 바꾼다. ( ) 로 잡은 경로를 \\1 로 다시 붙인다.
# 버전을 알려 주는 헤더 두 개는 지운다
```edit /srv/haproxy/haproxy.cfg
     bind *:8080
+    http-response replace-header Location ^http://127\\.0\\.0\\.1:[0-9]+(.*)$ https://www.example.com\\1
+    http-response del-header Server
+    http-response del-header X-Powered-By
     default_backend app
```

grep http-response /srv/haproxy/haproxy.cfg
haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
for i in 1 2; do curl -s -D - -o /dev/null 'localhost:8080/login?t=1' | grep -i '^location'; done
curl -s -D - -o /dev/null localhost:8080/partner | grep -i '^location'

# 근본 해결은 앱이 X-Forwarded-Host·X-Forwarded-Proto 를 보고 바른 주소를 만드는 것이다. 프록시에서 고치는 것은 앱을 바로 못 고칠 때의 다리다
# 버전 헤더를 지워도 공격이 막히지는 않지만, 알려진 취약 버전을 찾아다니는 자동 스캐너의 표적이 되는 것을 줄인다''',
    6: '''# nbsrv(app) 은 app 에서 쓸 수 있는 서버 수다. 0 일 때만 안내 페이지를 돌려준다
```edit /srv/haproxy/haproxy.cfg
     bind *:8080
+    http-request return status 503 content-type "text/html; charset=utf-8" file /srv/lab/maint.html hdr Retry-After 120 if { nbsrv(app) eq 0 }
     default_backend app
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
echo 'disable server app/s1; disable server app/s2' | nc -U /run/haproxy.sock; curl -si localhost:8080/; echo 'enable server app/s1; enable server app/s2' | nc -U /run/haproxy.sock    # 둘 다 뺐다가 다시 넣는다
curl -si localhost:8080/

# errorfile 503 파일 도 비슷하지만 그 파일에 상태 줄·헤더까지 직접 적어야 하고, 모든 503(대기열 시간 초과 등)에 나온다
# Retry-After 는 검색 로봇과 클라이언트에게 언제 다시 오라고 알린다. 점검 중 503 은 검색 순위에도 덜 해롭다''',
})

if __name__ == '__main__':
    preview(b)
