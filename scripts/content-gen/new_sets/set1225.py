import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1225: 로드밸런서 단원 141(HAProxy 운영) 실습 — 1025 뒤에 둔다. 실습 5개 + 객관식 1 + 빈칸 1.
# 근거: 2026-12-15 미들웨어 나누기(docs/specs/spec_middleware_split.md) 뒤 로드밸런서 분야 실습 보강. 조정자 배정(헬스 체크·드레인·무중단 설정 반영, runtime API).
# 샌드박스 linux(etude-linux): 진짜 haproxy 2.4 를 띄운다. 뒤 서버는 python3 작은 HTTP 서버(본문 첫 줄이 서버 이름), 에이전트는 python3 TCP 서버.
#   이 이미지에는 socat 이 없어 관리 소켓은 `nc -U` 로 묻는다(1002 와 같다). 학습자는 root. 정답·기준값은 /var/tmp/.lab* (위협 모델 안). 채점은 dash.
# 비교한 세트: 51(헬스체크·weight 설정 파일), 98(stats csv 로 DOWN 찾기·-sf 서버 추가), 1025(쿠키 고정·redispatch), 72:6(헬스체크 경로),
#   1111:3·4(점검 주기·fall/rise, 소켓 disable server 로 maint), 1117(leastconn·-sf 로 연결 유지), 1002(L4·헬스체크·504), 63(퀴즈: redispatch·maxconn),
#   1223(배포 파이프라인 쪽 각도: 자동 되돌리기 스크립트, 블루그린, 부하 중 롤링 — 런타임 운영 도구 drain·set weight·server-state-file·agent-check 는 이 세트와 1227 이 맡기로 조정).
# 새 각도: 소켓으로 drain(쿠키 손님은 남김), 재시작 없이 카나리 가중치(set weight, % 함정), server-state-file 로 다시 읽어도 상태 유지(reload 스크립트),
#   agent-check 로 서버 쪽 도구가 drain·무게를 정하게, 재시작 없이 서버 주소 바꾸기(set server addr)와 설정 파일 맞추기.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

C = "/srv/haproxy/haproxy.cfg"
SOCK = "/run/haproxy.sock"

APP_PY = r'''# 실습용 작은 HTTP 서버: python3 app.py 포트 이름. /health 는 ok, 그 밖은 본문이 서버 이름이다
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
port, name = int(sys.argv[1]), sys.argv[2]
class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): pass
    def do_GET(self):
        b = ('ok\n' if self.path == '/health' else name + '\n').encode()
        self.send_response(200)
        self.send_header('Content-Type', 'text/plain')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)
ThreadingHTTPServer(('127.0.0.1', port), H).serve_forever()
'''

AGENT_PY = r'''# 서버 옆의 에이전트 흉내: python3 agent.py 포트 상태파일. 연결이 오면 상태 파일 내용 한 줄을 보내고 끊는다
import sys, socketserver
port, f = int(sys.argv[1]), sys.argv[2]
class H(socketserver.BaseRequestHandler):
    def handle(self):
        try:
            t = open(f).read().strip()
        except OSError:
            t = 'up'
        self.request.sendall((t + '\n').encode())
socketserver.ThreadingTCPServer.allow_reuse_address = True
socketserver.ThreadingTCPServer(('127.0.0.1', port), H).serve_forever()
'''

COMMON = r'''pkill -x haproxy 2>/dev/null; pkill -f '^python3 /srv/lab/' 2>/dev/null; sleep 0.3
rm -rf /srv/haproxy /srv/lab /tmp/*.txt /var/tmp/.lab* /var/lib/haproxy/server-state; mkdir -p /srv/haproxy /srv/lab /var/lib/haproxy
waitport() { i=0; while ! nc -z 127.0.0.1 $1 2>/dev/null && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done; }
app() { (setsid python3 /srv/lab/app.py $1 $2 </dev/null >/dev/null 2>&1 &); waitport $1; }
S() { echo "$1" | nc -U -w1 /run/haproxy.sock; }
'''

def setup(body, cfg, post=''):
    # 공통 정리가 /srv/lab 을 지우므로 app.py·agent.py 는 정리 뒤에 쓴다
    script = (COMMON + put('/srv/lab/app.py', APP_PY) + '\n' + put('/srv/lab/agent.py', AGENT_PY) + '\n' + body + '\n'
              + put(C, cfg) + f'\nhaproxy -D -f {C} -p /run/haproxy.pid; sleep 2\n' + post + '\ncat /run/haproxy.pid > /var/tmp/.lab_pid\n')
    return put('/tmp/.lab_c.sh', script) + '; sh /tmp/.lab_c.sh; rc=$?; rm -f /tmp/.lab_c.sh; exit $rc'

def cfg(servers, backend_extra=''):
    return (f"global\n    stats socket {SOCK} mode 600 level admin\n\n"
            "defaults\n    mode http\n    timeout connect 1s\n    timeout client 10s\n    timeout server 10s\n\n"
            "frontend web\n    bind *:8080\n    default_backend app\n\n"
            "backend app\n    balance roundrobin\n" + backend_extra + "    option httpchk GET /health\n" + servers)

# 함수 정의는 학습자 풀이와 채점에서 같이 쓴다
SDEF = f'S() {{ echo "$1" | nc -U -w1 {SOCK}; }}; '
SAME = ('[ "$(ps -eo pid=,stat=,comm= | awk \'$3=="haproxy" && $2!~/^Z/ {print $1}\')" = "$(cat /var/tmp/.lab_pid)" ]')
RELOAD = f"haproxy -c -f {C} && haproxy -D -f {C} -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)"

b = SetBuilder(1225, 'HAProxy 무중단 운영 손연습: 드레인, 카나리 가중치, 다시 읽어도 상태 유지, 에이전트 점검, 서버 주소 바꾸기',
               '진짜 HAProxy 의 관리 소켓(runtime API)으로 다시 시작하지 않고 서버를 다룹니다. 배포할 서버를 드레인하고, 새 버전에 손님 10% 만 보내고, '
               '다시 읽어도 점검 상태가 풀리지 않게 하고, 서버 쪽 에이전트가 무게와 드레인을 정하게 하고, 옮겨 간 서버의 주소를 실행 중에 바꿉니다.',
               'linux', '로드밸런서', 141, 95, '🎛️',
               [{"title": "HAProxy 2.4 관리 설명서: 관리 소켓 명령", "url": "https://docs.haproxy.org/2.4/management.html#9.3"},
                {"title": "HAProxy 2.4 설정 설명서: agent-check", "url": "https://docs.haproxy.org/2.4/configuration.html#5.2-agent-check"},
                {"title": "HAProxy 2.4 설정 설명서: server-state-file", "url": "https://docs.haproxy.org/2.4/configuration.html#3.1-server-state-file"}], 1225)
b.use_case = '배포할 서버를 손님 끊김 없이 빼고, 새 버전에 일부만 보내고, 설정을 다시 읽어도 점검 중인 서버가 돌아오지 않게 할 때 써요.'

S3 = ("    server s1 127.0.0.1:9101 check inter 1s\n    server s2 127.0.0.1:9102 check inter 1s\n    server s3 127.0.0.1:9103 check inter 1s\n")
APPS3 = "app 9101 s1; app 9102 s2; app 9103 s3"

# ---------- 1 드레인
b.nt('배포할 서버 하나 드레인하기',
     f'`{C}` 의 backend app 은 s1·s2·s3 에 손님을 나누고, `SRV` 쿠키로 로그인한 손님을 처음 붙은 서버에 고정합니다. s2 에 새 버전을 올리려고 합니다.\n\n'
     '**새 손님은 s2 로 보내지 말고, 이미 s2 쿠키를 가진 손님은 일을 마칠 때까지 s2 에 두세요.** HAProxy 를 다시 시작하거나 다시 읽지 말고, 관리 소켓으로만 바꿉니다.\n\n'
     f'관리 소켓에는 `echo "명령" | nc -U {SOCK}` 로 명령 한 줄을 보냅니다(`nc -U` 는 유닉스 소켓에 붙는다). 예: `echo "show servers state app" | nc -U {SOCK}`.',
     '서버를 빼는 상태는 두 가지입니다. maint(`disable server`)는 고정된 손님까지 다른 서버로 보내고, drain 은 새 손님만 막습니다. '
     '`set server 백엔드/서버 state 상태` 로 바꿉니다. 확인은 `curl -s -b SRV=s2 localhost:8080/` 와 쿠키 없는 `curl` 몇 번.',
     f"echo 'set server app/s2 state drain' | nc -U {SOCK}\n"
     f"echo 'show stat' | nc -U {SOCK} | cut -d, -f1,2,18    # s2 가 DRAIN\n"
     "for i in 1 2 3 4 5 6; do curl -s localhost:8080/; done    # s1, s3 만\n"
     "curl -s -b SRV=s2 localhost:8080/                          # s2\n\n"
     "# 손님이 다 빠졌는지는 show stat 의 scur(지금 세션 수) 칸으로 본다. 배포가 끝나면 'set server app/s2 state ready' 로 되돌린다\n"
     "# disable server(maint) 는 쿠키 손님도 다른 서버로 보내 서버 메모리 세션이 끊긴다",
     setup(APPS3, cfg(S3.replace(' check', ' cookie s1 check', 1).replace('9102 check', '9102 cookie s2 check').replace('9103 check', '9103 cookie s3 check'),
                      "    cookie SRV insert indirect nocache\n")),
     [chk('새 손님은 s2 로 가지 않는다',
          'r=$(for i in 1 2 3 4 5 6 7 8 9; do curl -s --max-time 3 localhost:8080/; done | sort -u | tr "\\n" " "); [ "$r" = "s1 s3 " ]'),
      chk('s2 쿠키를 가진 손님은 계속 s2 로 간다', '[ "$(curl -s --max-time 3 -b SRV=s2 localhost:8080/)" = s2 ]'),
      chk('HAProxy 프로세스는 그대로다', SAME)])

# ---------- 2 카나리 가중치
b.nt('새 버전 서버에 손님 10% 만 보내기',
     f'`{C}` 의 backend app 에는 지금 버전 s1·s2(무게 각각 45)와, 새 버전 v2(무게 0, 그래서 손님을 받지 않음)가 있습니다.\n\n'
     '다시 시작하거나 다시 읽지 말고 관리 소켓으로 **새 요청의 10% 가 v2 로 가게** 하세요. s1 과 s2 는 서로 같은 몫을 받아야 합니다. '
     f'소켓은 `echo "명령" | nc -U {SOCK}` 로 씁니다.',
     '`set weight 백엔드/서버 값` 으로 무게를 바꾸고 `get weight 백엔드/서버` 로 확인합니다. 손님 몫은 그 서버 무게 ÷ 모든 서버 무게 합입니다. '
     '`값%` 로 쓰면 설정 파일에 적힌 처음 무게의 몇 % 라는 뜻이라, 처음 무게가 0 인 서버에는 효과가 없습니다.',
     f"echo 'get weight app/v2' | nc -U {SOCK}       # 0 (initial 0)\n"
     f"echo 'set weight app/v2 10' | nc -U {SOCK}    # 10 ÷ (45 + 45 + 10) = 10%\n"
     "for i in $(seq 100); do curl -s localhost:8080/; done | sort | uniq -c\n\n"
     "# 'set weight app/v2 10%' 는 처음 무게 0 의 10% 라 그대로 0 이다\n"
     "# 소켓으로 바꾼 무게는 설정을 다시 읽으면 설정 파일 값으로 돌아간다. 카나리를 늘려 가는 동안 설정 파일에도 맞춰 적거나 상태 파일을 쓴다",
     setup(APPS3.replace('9103 s3', '9103 v2'),
           cfg("    server s1 127.0.0.1:9101 weight 45 check inter 1s\n    server s2 127.0.0.1:9102 weight 45 check inter 1s\n    server v2 127.0.0.1:9103 weight 0 check inter 1s\n")),
     [chk('무게로 셈한 v2 의 몫이 10% 이고 s1·s2 는 같다',
          SDEF + 'S "show servers state app" | awk \'$4=="s1"{a=$8} $4=="s2"{b=$8} $4=="v2"{v=$8} END{t=a+b+v; exit !(t>0 && a==b && a>0 && v*100>=9*t && v*100<=11*t)}\''),
      chk('요청 100개 가운데 v2 가 받은 몫이 10% 안팎이다',
          'n=$(for i in $(seq 100); do curl -s --max-time 3 localhost:8080/; done | grep -c "^v2$"); [ "$n" -ge 8 ] && [ "$n" -le 12 ]'),
      chk('HAProxy 프로세스는 그대로다', SAME)])

# ---------- 3 다시 읽어도 상태 유지
b.nt('다시 읽어도 점검 중인 서버가 돌아오지 않게',
     f's3 는 디스크 교체 중이라 관리 소켓으로 maint 에 두었습니다. 그런데 지난주 다른 사람이 설정을 고치고 `-sf` 로 다시 읽자, **새 프로세스가 설정 파일만 보고 s3 를 다시 손님에게 열어** 오류가 났습니다.\n\n'
     f'1. `{C}` 를 고쳐 HAProxy 가 시작할 때 서버 상태 파일을 읽게 하세요.\n'
     '2. 앞으로 다시 읽을 때 쓸 `/srv/lab/reload.sh` 를 쓰세요. 지금 서버 상태를 그 파일에 저장 → 설정 검사 → `-sf` 로 다시 읽기를 합니다.\n\n'
     '채점은 소켓으로 임의의 서버를 maint 로 바꾸고 무게도 바꾼 뒤 `sh /srv/lab/reload.sh` 를 실행해, **새 프로세스가 그 상태를 그대로 이어받았는지** 봅니다. '
     f'소켓은 `echo "명령" | nc -U {SOCK}` 로 씁니다.',
     'global 에 `server-state-file 경로`(상태 파일 위치), defaults 나 backend 에 `load-server-state-from-file global`(그 파일에서 읽기)을 적습니다. '
     '파일 내용은 소켓의 `show servers state` 출력 그대로입니다. 다시 읽기는 `haproxy -D -f 설정 -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)`.',
     f"sed -i 's#^    stats socket .*#&\\n    server-state-file /var/lib/haproxy/server-state#' {C}\n"
     f"sed -i 's#^    mode http#&\\n    load-server-state-from-file global#' {C}\n"
     "cat > /srv/lab/reload.sh <<'EOF'\n#!/bin/sh\n"
     f"echo 'show servers state' | nc -U -w1 {SOCK} > /var/lib/haproxy/server-state\n"
     f"haproxy -c -q -f {C} || exit 1\nhaproxy -D -f {C} -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)\nEOF\n"
     "sh /srv/lab/reload.sh\n"
     f"echo 'show servers state app' | nc -U {SOCK}    # s3 의 srv_admin_state 가 1(maint) 그대로\n\n"
     "# 상태 파일에는 maint·drain·무게·주소가 담긴다. 저장과 다시 읽기 사이에 상태를 바꾸면 그 변경은 잃으니 둘을 붙여서 한다\n"
     "# 설정 파일에서 서버 이름을 바꾸면 그 서버의 옛 상태는 이어받지 못한다",
     setup(APPS3, cfg(S3), post='S "disable server app/s3" >/dev/null'),
     [chk('설정이 올바르고 상태 파일을 읽게 되어 있다',
          f'haproxy -c -q -f {C} && grep -Eq "^ *server-state-file +[^ ]+" {C} && grep -Eq "^ *load-server-state-from-file +(global|local)" {C}'),
      chk('reload.sh 로 다시 읽으면 새 프로세스가 바로 전 상태를 이어받는다',
          SDEF + 'r=$(od -An -N2 -tu2 /dev/urandom | tr -d " "); m=s$((r%3+1)); w=$((r/3%8+2)); ws=s$((r/24%3+1)); '
          'for s in s1 s2 s3; do S "enable server app/$s" >/dev/null; S "set weight app/$s 1" >/dev/null; done; S "disable server app/$m" >/dev/null; S "set weight app/$ws $w" >/dev/null; '
          'old=$(cat /run/haproxy.pid); timeout 10 sh /srv/lab/reload.sh >/dev/null 2>&1; '
          'i=0; while :; do p=$(ps -eo pid=,stat=,comm= | awk \'$3=="haproxy" && $2!~/^Z/ {print $1}\'); [ -n "$p" ] && [ "$p" != "$old" ] && [ "$p" = "$(echo $p | cut -d" " -f1)" ] && break; i=$((i+1)); [ $i -ge 50 ] && exit 1; sleep 0.1; done; '
          'S "show servers state app" | awk -v m=$m -v ws=$ws -v w=$w \'$4~/^s[123]$/{n++; if (($4==m) != ($7%2==1)) bad=1; if ($8 != ($4==ws ? w : 1)) bad=1} END{exit !(n==3 && !bad)}\'')])

# ---------- 4 에이전트 점검
AG = '\n'.join(f"(setsid python3 /srv/lab/agent.py 920{i} /srv/lab/agent/s{i} </dev/null >/dev/null 2>&1 &); waitport 920{i}" for i in (1, 2, 3))
b.nt('서버 쪽 에이전트가 무게와 드레인을 정하게',
     '배포 도구는 각 서버 옆의 에이전트(s1·s2·s3 → 포트 9201·9202·9203)에 그 서버 상태를 적습니다. 에이전트는 TCP 로 붙으면 한 줄로 답합니다. '
     '평소에는 `ready up 100%`, 배포 직전에는 `drain`, 캐시를 데우는 동안은 `50%` 처럼 답합니다(`nc 127.0.0.1 9201` 로 직접 볼 수 있습니다).\n\n'
     f'`{C}` 의 세 서버가 **1초마다 자기 에이전트에 물어** 그 답을 따르게 하고 다시 읽게 하세요. 지금의 HTTP 헬스체크(`check`)는 그대로 둡니다. '
     '채점은 에이전트 파일(`/srv/lab/agent/s1` 등)을 바꿔 HAProxy 가 따라가는지 봅니다.',
     'server 줄에 `agent-check` 를 붙이고 `agent-port 포트`, `agent-inter 주기` 를 적습니다. 무게는 `echo "get weight app/s1" | nc -U /run/haproxy.sock`, '
     '상태는 `echo "show stat" | nc -U /run/haproxy.sock | cut -d, -f2,18,19` 로 봅니다. 다시 읽기는 `-sf $(cat /run/haproxy.pid)`.',
     f"for i in 1 2 3; do sed -i \"s#^\\(    server s$i 127.0.0.1:910$i .*\\)#\\1 agent-check agent-port 920$i agent-inter 1s#\" {C}; done\n"
     f"grep server {C}\n{RELOAD}\n"
     f"echo 50% > /srv/lab/agent/s2; sleep 3; echo 'get weight app/s2' | nc -U {SOCK}    # 50 (initial 100)\n"
     "echo 'ready up 100%' > /srv/lab/agent/s2\n\n"
     "# 에이전트 답: ready(드레인·maint 풀기), drain, maint, up, down, 숫자%(처음 무게의 몇 %). 여러 개를 한 줄에 함께 쓸 수 있다\n"
     "# HTTP 헬스체크는 '응답하는가' 를, 에이전트는 '서버가 스스로 판단한 여유(CPU·배포 상태)' 를 알려 준다",
     setup(APPS3 + '\nmkdir -p /srv/lab/agent; for i in 1 2 3; do echo "ready up 100%" > /srv/lab/agent/s$i; done\n' + AG,
           cfg(S3.replace(' check inter 1s', ' weight 100 check inter 1s'))),
     [chk('에이전트가 50% 라고 하면 세 서버 모두 무게가 절반이 된다',
          SDEF + 'for i in 1 2 3; do echo "50%" > /srv/lab/agent/s$i; done; ok=0; k=0; while [ $k -lt 30 ]; do '
          'n=0; for i in 1 2 3; do S "get weight app/s$i" | grep -q "^50 (initial 100)" && n=$((n+1)); done; [ $n = 3 ] && { ok=1; break; }; k=$((k+1)); sleep 0.2; done; '
          'for i in 1 2 3; do echo "ready up 100%" > /srv/lab/agent/s$i; done; '
          'k=0; while [ $k -lt 30 ]; do n=0; for i in 1 2 3; do S "get weight app/s$i" | grep -q "^100 (initial 100)" && n=$((n+1)); done; [ $n = 3 ] && break; k=$((k+1)); sleep 0.2; done; [ $ok = 1 ]'),
      chk('에이전트가 drain 이라고 하면 새 손님이 그 서버로 가지 않는다',
          SDEF + 'echo drain > /srv/lab/agent/s3; k=0; while ! S "show stat" | grep -q "^app,s3,.*,DRAIN" && [ $k -lt 30 ]; do k=$((k+1)); sleep 0.2; done; '
          'r=$(for i in 1 2 3 4 5 6; do curl -s --max-time 3 localhost:8080/; done | sort -u | tr "\\n" " "); echo "ready up 100%" > /srv/lab/agent/s3; '
          'k=0; while S "show stat" | grep -q "^app,s3,.*,DRAIN" && [ $k -lt 30 ]; do k=$((k+1)); sleep 0.2; done; [ "$r" = "s1 s2 " ]'),
      chk('HTTP 헬스체크는 그대로다', f'[ "$(grep -Ec "^ *server s[123] 127\\.0\\.0\\.1:910[123][[:space:]]+(.*[[:space:]])?check( |$)" {C})" = 3 ] && grep -q "^ *option httpchk GET /health" {C}')])

# ---------- 5 서버 주소 바꾸기
b.nt('옮겨 간 서버 주소를 다시 시작하지 않고 바꾸기',
     '서버 s2 의 앱이 포트 9102 에서 **9112** 로 옮겨 갔습니다. 9102 에는 이제 아무것도 없어 s2 가 DOWN 입니다. 지금 HAProxy 에는 오래 걸리는 다운로드 손님이 붙어 있어 다시 읽고 싶지 않습니다.\n\n'
     f'1. 관리 소켓으로 실행 중인 HAProxy 의 s2 주소를 `127.0.0.1:9112` 로 바꾸세요.\n2. 다음에 다시 읽을 때도 맞도록 `{C}` 의 s2 줄도 고치세요(다시 읽지는 않습니다).\n\n'
     f'소켓은 `echo "명령" | nc -U {SOCK}` 로 씁니다.',
     '`set server 백엔드/서버 addr 주소 port 포트` 가 실행 중인 서버의 주소를 바꿉니다. 헬스체크가 새 주소로 성공해야 UP 이 되니 몇 초 기다렸다가 '
     '`echo "show stat" | nc -U /run/haproxy.sock | cut -d, -f2,18` 로 봅니다. 설정 파일은 `haproxy -c -f` 로 검사만 합니다.',
     f"echo 'set server app/s2 addr 127.0.0.1 port 9112' | nc -U {SOCK}\n"
     f"sed -i 's/^    server s2 127.0.0.1:9102 /    server s2 127.0.0.1:9112 /' {C}\nhaproxy -c -f {C}\nsleep 3\n"
     f"echo 'show stat' | nc -U {SOCK} | cut -d, -f2,18\nfor i in 1 2 3; do curl -s localhost:8080/; done\n\n"
     "# 소켓으로만 바꾸면 다음 다시 읽기 때 옛 주소로 돌아간다. 설정 파일(또는 상태 파일)과 늘 맞춘다\n"
     "# 주소가 자주 바뀌는 환경(컨테이너)은 resolvers 와 server-template 으로 DNS 에서 주소를 받게 한다",
     setup("app 9101 s1; app 9112 s2; app 9103 s3", cfg(S3)),
     [chk('실행 중인 HAProxy 에서 s2 가 새 주소로 UP 이고 손님을 받는다',
          SDEF + 'k=0; while ! S "show stat" | grep -q "^app,s2,.*,UP," && [ $k -lt 40 ]; do k=$((k+1)); sleep 0.2; done; '
          'S "show servers state app" | awk \'$4=="s2"{p=$19} END{exit p!=9112}\' && '
          'for i in 1 2 3 4 5 6; do curl -s --max-time 3 localhost:8080/; done | grep -qx s2'),
      chk('설정 파일의 s2 도 새 주소이고 설정이 올바르다',
          f'haproxy -c -q -f {C} && grep -Eq "^ *server s2 127\\.0\\.0\\.1:9112( |$)" {C} && ! grep -q "127\\.0\\.0\\.1:9102" {C}'),
      chk('HAProxy 프로세스는 그대로다', SAME)])

b.choice('소켓으로 바꾼 무게와 다시 읽기',
         '설정 파일에는 `server v2 127.0.0.1:9103 weight 50 check` 로 적혀 있고, 관리 소켓으로 `set weight app/v2 10` 을 해 두었습니다. 상태 파일 설정(server-state-file)은 없습니다. 다른 사람이 설정 파일에 서버를 하나 더하고 `haproxy -sf` 로 다시 읽으면 v2 의 무게는 어떻게 될까요?',
         '새 프로세스가 시작할 때 무엇을 읽는지 생각해 보세요.',
         ['설정 파일의 무게(50)로 돌아간다', '옛 프로세스에서 10 을 넘겨받는다', '0 이 되어 손님을 받지 않는다', '다시 읽기가 거절된다'], 0,
         '`-sf` 로 뜨는 새 프로세스는 설정 파일만 읽고 옛 프로세스의 소켓 변경은 모릅니다. 그래서 무게·drain·maint·주소처럼 소켓으로 바꾼 것은 설정 파일 값으로 돌아갑니다. '
         '이어받으려면 다시 읽기 직전에 `show servers state` 를 상태 파일에 저장하고 `server-state-file`·`load-server-state-from-file` 로 읽게 하거나, 바꾼 값을 설정 파일에도 적습니다.')

b.fill('되살아난 서버에 손님을 천천히 늘리기',
       '캐시가 비어 있는 서버가 DOWN 에서 UP 으로 돌아오자마자 제 몫의 손님을 한꺼번에 받으면 느려집니다. 돌아온 뒤 30초에 걸쳐 무게를 0 에서 처음 값까지 천천히 올리려면 빈칸에 무엇을 적을까요?',
       'server 줄에 붙이는, 시작 구간의 길이를 정하는 옵션입니다.',
       'server api1 192.0.2.11:8080 check weight 100 {0} 30s',
       ['slowstart', 'inter', 'downinter', 'agent-inter'], [0],
       '`slowstart 30s` 는 서버가 UP 이 된 뒤 30초 동안 무게를 조금씩 올립니다(처음 켤 때는 적용되지 않고 DOWN 에서 돌아올 때 적용). '
       '`inter` 는 헬스체크 주기, `downinter` 는 DOWN 인 서버를 점검하는 주기, `agent-inter` 는 에이전트에 묻는 주기입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    3: '''# 다시 읽는 순서를 스크립트로 적는다: 지금 상태 저장, 설정 검사(틀리면 멈춤), 다시 읽기
cat > /srv/lab/reload.sh <<'EOF'
#!/bin/sh
echo 'show servers state' | nc -U -w1 /run/haproxy.sock > /var/lib/haproxy/server-state
haproxy -c -q -f /srv/haproxy/haproxy.cfg || exit 1
haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
EOF

# 상태를 적어 둔 파일이 어디 있는지 알려 준다
```edit /srv/haproxy/haproxy.cfg
     stats socket /run/haproxy.sock mode 600 level admin
+    server-state-file /var/lib/haproxy/server-state
 
```

# 시작할 때 그 파일에서 서버 상태를 읽게 한다
```edit /srv/haproxy/haproxy.cfg
     mode http
+    load-server-state-from-file global
     timeout connect 1s
```

sh /srv/lab/reload.sh
echo 'show servers state app' | nc -U /run/haproxy.sock    # s3 의 srv_admin_state 가 1(maint) 그대로

# 상태 파일에는 maint·drain·무게·주소가 담긴다. 저장과 다시 읽기 사이에 상태를 바꾸면 그 변경은 잃으니 둘을 붙여서 한다
# 설정 파일에서 서버 이름을 바꾸면 그 서버의 옛 상태는 이어받지 못한다''',
    4: '''# 에이전트가 지금 뭐라고 답하는지 본다
nc 127.0.0.1 9202

# agent-check 를 켜고, 서버마다 자기 에이전트 포트에 1초마다 묻게 한다
```edit /srv/haproxy/haproxy.cfg
-    server s1 127.0.0.1:9101 weight 100 check inter 1s
-    server s2 127.0.0.1:9102 weight 100 check inter 1s
-    server s3 127.0.0.1:9103 weight 100 check inter 1s
+    server s1 127.0.0.1:9101 weight 100 check inter 1s agent-check agent-port 9201 agent-inter 1s
+    server s2 127.0.0.1:9102 weight 100 check inter 1s agent-check agent-port 9202 agent-inter 1s
+    server s3 127.0.0.1:9103 weight 100 check inter 1s agent-check agent-port 9203 agent-inter 1s
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
echo 50% > /srv/lab/agent/s2; sleep 3; echo 'get weight app/s2' | nc -U /run/haproxy.sock; echo 'ready up 100%' > /srv/lab/agent/s2    # 50 (initial 100)

# 에이전트 답: ready(드레인·maint 풀기), drain, maint, up, down, 숫자%(처음 무게의 몇 %). 여러 개를 한 줄에 함께 쓸 수 있다
# HTTP 헬스체크는 '응답하는가' 를, 에이전트는 '서버가 스스로 판단한 여유(CPU·배포 상태)' 를 알려 준다''',
    5: '''# 지금 도는 HAProxy 는 관리 소켓으로 바로 바꾼다
echo 'set server app/s2 addr 127.0.0.1 port 9112' | nc -U /run/haproxy.sock

# 다음에 다시 읽어도 옛 주소로 돌아가지 않게 설정 파일도 같이 고친다
```edit /srv/haproxy/haproxy.cfg
     server s1 127.0.0.1:9101 check inter 1s
-    server s2 127.0.0.1:9102 check inter 1s
+    server s2 127.0.0.1:9112 check inter 1s
     server s3 127.0.0.1:9103 check inter 1s
```

haproxy -c -f /srv/haproxy/haproxy.cfg
sleep 3; echo 'show stat' | nc -U /run/haproxy.sock | cut -d, -f2,18
for i in 1 2 3; do curl -s localhost:8080/; done

# 소켓으로만 바꾸면 다음 다시 읽기 때 옛 주소로 돌아간다. 설정 파일(또는 상태 파일)과 늘 맞춘다
# 주소가 자주 바뀌는 환경(컨테이너)은 resolvers 와 server-template 으로 DNS 에서 주소를 받게 한다''',
})

if __name__ == '__main__':
    preview(b)
