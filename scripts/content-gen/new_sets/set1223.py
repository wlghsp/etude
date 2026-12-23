import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1223: 배포 파이프라인 단원 155(CI/CD 기초) 실습 — 1220(파이프라인 손으로 만들기) 뒤에 둔다. 실습 5개 + 객관식 1 + 순서 1.
# 근거: gap_middleware.md D14 "배포 전략(롤링/블루그린/카나리)·롤백" 이 얕음(82 q8·q14 퀴즈, 92 Istio 가중치 표)이고, 권장 D1(배포 전략과 롤백)이 남아 있다.
# 샌드박스 linux: 진짜 HAProxy 2.4 와 파이썬 웹 서버(blue=옛 버전, green=새 버전)로 한다. 관리 소켓은 nc -U 로 쓴다(etude-linux 에 socat 없음). 값은 실행마다 무작위.
# 비교한 세트: 51:10(설정 파일로 가중치 3:1), 92:8(Istio 가중치 합 100), 943:2·3(k8s 복제본 수로 카나리 몫), 98:12·1023:5·1117:2(끊김 없는 reload),
#   1111:4(관리 소켓으로 서버 하나 maint), 1112:2(map 파일로 요금제 한도), 1025(쿠키 고정), 1221(링크 롤백·배포 장애·열 이름 바꾼 릴리스), 1109:2(테스트 통과해야 push),
#   82·64(배포 전략 퀴즈), 같은 날 만든 로드밸런서 세트 1225(drain·set weight 10% 카나리·server-state-file·agent-check·set server addr),
#   1226(헬스체크·규칙 순서·리다이렉트 루프 등 장애), 1227(map 도메인 분기·add/set map·헤더·쿠키로 새 버전에 보내기·헤더 고치기).
#   1227:2 와의 관계: 1223:1 도 "set map 으로 바꾸고 파일도 함께 고친다" 는 같은 교훈을 쓴다. 그 교훈 자체는 1227:2 가 맡고,
#   1223:1 은 블루그린 전환(값 하나로 바꾸고 blue 를 되돌릴 자리로 남기기)을 묻는 문제로 유지한다(해설에서는 1227 을 가리키기만 한다).
#   조정 결정(2026-12-15): 런타임 운영 도구(drain/maint, set weight 로 카나리 몫, server-state-file)는 로드밸런서 분야가 맡는다.
#   이 세트는 배포 쪽 각도만: 값 하나로 블루그린 전환(되돌릴 자리 남기기), 전환 전에 새 버전을 직접 확인하는 스모크 테스트 게이트,
#   단계별로 올리다 green 의 5xx 비율로 스스로 되돌리는 스크립트, 오래 걸리는 요청까지 끝나길 기다리는 롤링 배포(실패 0건),
#   배포 뒤 로그로 green 을 같은 시간대 blue 와 견줘 되돌릴지 판정하기, 롤링 중 버전 섞임(객관식).


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


C = "/srv/haproxy/haproxy.cfg"
SOCK = "/run/haproxy.sock"
HC = f"nc -U {SOCK}"

APP = r'''import sys, os, time, threading, http.server, socketserver
# 사용: app.py 포트 버전 [N] — 본문으로 버전을 돌려준다. N 을 주면 N 번째 요청마다 500 을 돌려준다(0 이면 오류 없음)
# /health 는 준비되면 200, /version 은 버전, /slow 는 오래 걸리는 요청(/slow?ms=3000 처럼 밀리초, 없으면 1500). /health·/version 은 요청 수에 넣지 않는다
port, ver = int(sys.argv[1]), sys.argv[2]
every = int(sys.argv[3]) if len(sys.argv) > 3 else 0
open('/run/app-%d.pid' % port, 'w').write('%d\n' % os.getpid())
LOCK = threading.Lock()  # 요청 수 파일을 여러 스레드가 함께 고쳐 내용이 깨지지 않게
def rd(name, default):
    try:
        return open('/run/app-%d.%s' % (port, name)).read().strip() or default
    except OSError:
        return default
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.split('?')[0]
        code, body = 200, ver
        if path == '/health':
            code = int(rd('health', '200')); body = 'ok' if code == 200 else 'not ready'
        elif path != '/version':
            if path == '/slow':
                q = dict(kv.split('=', 1) for kv in self.path.partition('?')[2].split('&') if '=' in kv)
                time.sleep(int(q.get('ms', '1500')) / 1000.0)
            with LOCK:
                c = int(rd('count', '0')) + 1
                open('/run/app-%d.count' % port, 'w').write('%d\n' % c)
            plan = rd('fail', '')
            if (plan and c <= int(plan)) or (not plan and every and c % every == 0):
                code, body = 500, 'error'
        b = (body + '\n').encode()
        self.send_response(code); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass
class S(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True; allow_reuse_address = True
S(('127.0.0.1', port), H).serve_forever()
'''

KILL = r"pkill -x haproxy; pkill -f '^python3 /var/tmp/\.lab_app\.py'"
PREP = (KILL + "; rm -rf /srv/haproxy /srv/lab /srv/deploy /tmp/*.txt /tmp/.lab* /var/tmp/.lab* /run/app-*; mkdir -p /srv/haproxy /srv/lab /srv/deploy; "
        + put('/var/tmp/.lab_app.py', APP) + "; cp /var/tmp/.lab_app.py /srv/lab/app.py; sleep 0.2")


def start(port, ver, every=0):
    return f"(setsid python3 /var/tmp/.lab_app.py {port} {ver} {every} </dev/null >/dev/null 2>&1 &)"


def wait_ports(*ports):
    # /health 로 묻는다(요청 수·오류 차례에 넣지 않는다)
    cond = ' && '.join(f'curl -s -m 1 -o /dev/null http://127.0.0.1:{p}/health' for p in ports)
    return f"i=0; while [ $i -lt 40 ]; do {cond} && break; sleep 0.1; i=$((i+1)); done"


HSTART = f"haproxy -D -f {C} -p /run/haproxy.pid"

HEAD = f'''global
    stats socket {SOCK} mode 600 level admin

defaults
    mode http
    timeout connect 2s
    timeout client 30s
    timeout server 30s

'''
CFG_W = HEAD + '''frontend web
    bind 127.0.0.1:8080
    default_backend app

backend app
    balance roundrobin
    server blue 127.0.0.1:8001 weight 100
    server green 127.0.0.1:8002 weight 0
'''
CFG_BG = HEAD + f'''frontend web
    bind 127.0.0.1:8080
    # 어느 쪽으로 보낼지는 map 파일의 active 값이 정한다 (없으면 be_blue)
    use_backend %[str(active),map(/srv/haproxy/color.map,be_blue)]

backend be_blue
    server blue 127.0.0.1:8001

backend be_green
    server green 127.0.0.1:8002
'''


def setup_bg(cfg, apps, post=''):
    s = PREP + "; " + "; ".join(start(*a) for a in apps) + "; " + wait_ports(*[a[0] for a in apps]) + "; " + put(C, cfg) + "; " + HSTART + "; sleep 0.3"
    return s + ("; " + post if post else '')


def req(n, extra=''):
    return f"for i in $(seq {n}); do curl -s -m 2 {extra} http://127.0.0.1:8080/; done"


def w(srv):
    return f"$(echo 'get weight app/{srv}' | {HC} | head -1 | cut -d' ' -f1)"


SAMEPID = "[ -s /var/tmp/.lab_pid ] && [ \"$(cat /run/haproxy.pid)\" = \"$(cat /var/tmp/.lab_pid)\" ] && kill -0 $(cat /var/tmp/.lab_pid) 2>/dev/null"
HALIVE = f"[ -s /run/haproxy.pid ] && kill -0 $(cat /run/haproxy.pid) 2>/dev/null || {HSTART}"

SOCK_INTRO = (f'HAProxy 는 관리 소켓 `{SOCK}` 으로 다시 시작하지 않고 값을 보고 바꿀 수 있습니다. 명령 한 줄을 `echo "명령" | nc -U {SOCK}` 처럼 보냅니다'
              f'(`nc -U` 는 유닉스 소켓에 붙습니다. `echo "help" | nc -U {SOCK}` 로 명령 목록을 봅니다).')

# ---------------------------------------------------------------- 1. 블루그린: map 값 하나로 전환
S1 = (PREP + "; " + start(8001, 'v1') + "; " + start(8002, 'v2') + "; " + wait_ports(8001, 8002) + "; " + put('/srv/haproxy/color.map', '# 키 값\nactive be_blue\n')
      + "; " + put(C, CFG_BG) + "; " + HSTART + "; sleep 0.3; cat /run/haproxy.pid > /var/tmp/.lab_pid")

# ---------------------------------------------------------------- 2. 전환 전 스모크 테스트 게이트
SWITCH = '''#!/bin/sh
# 사용: switch.sh blue|green — 손님 요청을 그쪽으로 돌린다(관리 소켓의 map 값과 color.map 파일을 함께 바꾼다)
case "$1" in blue|green) ;; *) echo "usage: switch.sh blue|green" >&2; exit 2;; esac
echo "set map /srv/haproxy/color.map active be_$1" | nc -U /run/haproxy.sock >/dev/null
sed -i "s/^active .*/active be_$1/" /srv/haproxy/color.map
echo "switched to $1"
'''
SWITCH_REC = SWITCH + 'echo "$1" >> /var/tmp/.lab_sw\n'
S2 = (PREP + "; " + start(8001, '2.3.9') + "; " + start(8002, '2.4.0') + "; " + wait_ports(8001, 8002) + "; " + put('/srv/haproxy/color.map', '# 키 값\nactive be_blue\n')
      + "; " + put(C, CFG_BG) + "; " + HSTART + "; sleep 0.3; "
      + put('/var/tmp/.lab_switch.sh', SWITCH) + "; cp /var/tmp/.lab_switch.sh /srv/deploy/switch.sh; chmod +x /srv/deploy/switch.sh")


def run_gate(case):
    # case: ok(버전 맞고 준비됨) / sick(버전 맞지만 /health 500) / prefix(버전이 기대값 뒤에 글자가 더 붙음)
    gv = '"$ev"' if case != 'prefix' else '"${ev}7"'
    s = ("x=$(od -An -tu2 -N2 /dev/urandom | tr -d ' '); ev=\"3.$((x % 9 + 1)).1\"; "
         + put('/var/tmp/.lab_switch_rec.sh', SWITCH_REC) + "; cp /var/tmp/.lab_switch_rec.sh /srv/deploy/switch.sh; rm -f /var/tmp/.lab_sw; "
         "kill $(cat /run/app-8002.pid 2>/dev/null) 2>/dev/null; pkill -f '^python3 /var/tmp/\\.lab_app\\.py 8001 '; sleep 0.2; rm -f /run/app-800*.health; "
         f"(setsid python3 /var/tmp/.lab_app.py 8002 {gv} 0 </dev/null >/dev/null 2>&1 &); " + start(8001, '3.0.0') + "; " + wait_ports(8001, 8002) + "; "
         + ("echo 500 > /run/app-8002.health; " if case == 'sick' else '')
         + f"{HALIVE}; echo 'set map /srv/haproxy/color.map active be_blue' | {HC} >/dev/null; "
         "(cd / && sh /srv/deploy/gate.sh \"$ev\" >/dev/null 2>&1); rc=$?; cp /var/tmp/.lab_switch.sh /srv/deploy/switch.sh; ")
    if case == 'ok':
        return s + f"[ $rc = 0 ] && [ \"$(cat /var/tmp/.lab_sw 2>/dev/null)\" = green ] && [ \"$({req(5)} | sort -u)\" = \"$ev\" ]"
    return s + f"[ $rc != 0 ] && [ ! -s /var/tmp/.lab_sw ] && [ \"$({req(5)} | sort -u)\" = 3.0.0 ]"


# ---------------------------------------------------------------- 3. 카나리 단계 올리기와 자동 되돌리기
LOAD = '''#!/bin/sh
# 사용: load.sh 요청수 — 서비스(127.0.0.1:8080)에 요청을 보낸다(응답은 버린다)
n=${1:-40}; i=0
while [ $i -lt $n ]; do curl -s -o /dev/null -m 2 http://127.0.0.1:8080/; i=$((i+1)); done
'''
# 채점용 load.sh: 부를 때의 green/blue 무게를 기록하고, 그 단계에서 green 이 꼭 20개를 받을 때까지 보낸다.
# 단계별 오류 수는 /var/tmp/.lab_plan("무게 오류수" 줄)이 정한다 — green 은 그 단계의 처음 몇 개에 500 을 준다
LOAD_REC = '''#!/bin/sh
g=$(echo 'get weight app/green' | nc -U /run/haproxy.sock | cut -d' ' -f1)
bw=$(echo 'get weight app/blue' | nc -U /run/haproxy.sock | cut -d' ' -f1)
echo "$g/$bw" >> /var/tmp/.lab_seq
f=$(awk -v g="$g" '$1 == g {print $2}' /var/tmp/.lab_plan)
echo "${f:-0}" > /run/app-8002.fail; echo 0 > /run/app-8002.count
i=0
while [ $i -lt 400 ]; do
  [ "$(cat /run/app-8002.count)" -ge 20 ] && break
  curl -s -o /dev/null -m 2 http://127.0.0.1:8080/; i=$((i+1))
done
'''
S3 = setup_bg(CFG_W, [(8001, 'v1'), (8002, 'v2', 6)],
              post=put('/var/tmp/.lab_load.sh', LOAD) + "; cp /var/tmp/.lab_load.sh /srv/deploy/load.sh; chmod +x /srv/deploy/load.sh; "
              + put('/var/tmp/.lab_load_rec.sh', LOAD_REC))


def run3(plan):
    return (f"cp /var/tmp/.lab_load_rec.sh /srv/deploy/load.sh; printf '{plan}' > /var/tmp/.lab_plan; rm -f /var/tmp/.lab_seq; "
            "pkill -f '^python3 /var/tmp/\\.lab_app\\.py'; sleep 0.2; rm -f /run/app-800*.count /run/app-800*.fail; "
            + start(8001, 'v1') + "; " + start(8002, 'v2') + "; " + wait_ports(8001, 8002) + "; "
            f"{HALIVE}; "
            f"echo 'set weight app/blue 100' | {HC} >/dev/null; echo 'set weight app/green 0' | {HC} >/dev/null; "
            "(cd / && sh /srv/deploy/canary.sh >/dev/null 2>&1); rc=$?; cp /var/tmp/.lab_load.sh /srv/deploy/load.sh; rm -f /run/app-8002.fail; "
            "seq=$(tr '\\n' ' ' < /var/tmp/.lab_seq 2>/dev/null); ")


C3_OK = run3('10 0\\n25 0\\n50 0\\n100 0\\n') + f"[ $rc = 0 ] && [ \"$seq\" = '10/90 25/75 50/50 100/0 ' ] && [ {w('green')} = 100 ] && [ {w('blue')} = 0 ] && [ \"$({req(10)} | sort -u)\" = v2 ]"
C3_EXACT = run3('10 1\\n25 1\\n50 1\\n100 1\\n') + f"[ $rc = 0 ] && [ \"$seq\" = '10/90 25/75 50/50 100/0 ' ] && [ {w('green')} = 100 ] && [ {w('blue')} = 0 ]"
C3_BAD = run3('10 0\\n25 2\\n50 0\\n100 0\\n') + f"[ $rc != 0 ] && [ \"$seq\" = '10/90 25/75 ' ] && [ {w('green')} = 0 ] && [ {w('blue')} = 100 ]"

# ---------------------------------------------------------------- 4. 롤링 배포
UPGRADE = '''#!/bin/sh
# 사용: upgrade.sh 서버번호(1~3) 새버전 — 그 서버의 앱을 내리고 새 버전으로 다시 띄운다(내렸다 올리는 데 1초쯤 걸린다)
p=$((8010 + $1))
kill $(cat /run/app-$p.pid) 2>/dev/null
sleep 0.5
(setsid python3 /var/tmp/.lab_app.py $p "$2" 0 </dev/null >/dev/null 2>&1 &)
i=0; while [ $i -lt 50 ]; do curl -s -m 1 -o /dev/null http://127.0.0.1:$p/health && exit 0; sleep 0.1; i=$((i+1)); done
exit 1
'''
CFG_R = HEAD + '''frontend web
    bind 127.0.0.1:8080
    default_backend app

backend app
    balance roundrobin
    server s1 127.0.0.1:8011
    server s2 127.0.0.1:8012
    server s3 127.0.0.1:8013
'''
S4 = (setup_bg(CFG_R, [(8011, 'v1'), (8012, 'v1'), (8013, 'v1')])
      + "; " + put('/var/tmp/.lab_upgrade.sh', UPGRADE) + "; cp /var/tmp/.lab_upgrade.sh /srv/deploy/upgrade.sh; chmod +x /srv/deploy/upgrade.sh")
C4 = ("cp /var/tmp/.lab_upgrade.sh /srv/deploy/upgrade.sh; pkill -f '^python3 /var/tmp/\\.lab_app\\.py'; sleep 0.2; "
      + "; ".join(start(p, 'v1') for p in (8011, 8012, 8013)) + "; " + wait_ports(8011, 8012, 8013) + "; "
      f"{HALIVE}; "
      f"for s in s1 s2 s3; do echo \"set server app/$s state ready\" | {HC} >/dev/null; done; "
      "v=v$(od -An -tu4 -N4 /dev/urandom | tr -d ' '); : > /tmp/.lab_load4; : > /tmp/.lab_slow4; rm -f /tmp/.lab_stop4; "
      # 다른 요청이 없을 때 3초짜리 /slow 셋을 잇달아 보내 세 서버에 하나씩 걸어 둔다(roundrobin). 첫 서버 차례에 2.5초쯤 남아 있어
      # drain 뒤 짧게 고정으로 쉬는 풀이(sleep 1·2)는 처리 중인 요청을 끊는다. 채점 시간은 체크당 15초 상한 안(혼자 돌 때 6초쯤)
      "for ms in 3000 3000 3000; do ( curl -s -o /dev/null -m 6 -w '%{http_code}\\n' http://127.0.0.1:8080/slow?ms=$ms >> /tmp/.lab_slow4 ) & sleep 0.05; done; sleep 0.2; "
      "( while [ ! -f /tmp/.lab_stop4 ]; do curl -s -o /dev/null -m 2 -w '%{http_code}\\n' http://127.0.0.1:8080/ >> /tmp/.lab_load4; done ) & sleep 0.2; "
      "(cd / && sh /srv/deploy/rolling.sh $v >/dev/null 2>&1); rc=$?; sleep 0.3; touch /tmp/.lab_stop4; wait; "
      "[ $rc = 0 ] && [ $(wc -l < /tmp/.lab_load4) -ge 30 ] && [ $(grep -cvx 200 /tmp/.lab_load4) = 0 ] && "
      "[ \"$(sort -u /tmp/.lab_slow4 | tr '\\n' ' ')\" = '200 ' ] && [ $(wc -l < /tmp/.lab_slow4) = 3 ] && "
      f"[ \"$({req(6)} | sort -u)\" = \"$v\" ] && "
      f"[ \"$(echo 'show servers state app' | {HC} | awk '$4 ~ /^s[123]$/ && $6 == 2 && $7 == 0' | wc -l)\" = 3 ]")

# ---------------------------------------------------------------- 5. 배포 뒤 로그로 되돌릴지 판정하기
LOGGEN = r'''import sys, random
# 사용: loggen.py 경우 출력파일 — HAProxy httplog 형식의 카나리 로그를 만들고 기대 판정(KEEP/ROLLBACK)을 찍는다
case, out = sys.argv[1], sys.argv[2]
r = random.SystemRandom()
# (blue 5xx%, green 5xx%, green 4xx%, blue 느림%, green 느림%, <NOSRV> 줄%, URL 에 app/green 이 든 blue 오류 줄 수(green 요청 대비 %))
P = {'A': (1, 2, 15, 1, 2, 0, 0), 'B': (1, 7, 2, 1, 1, 0, 0), 'C': (9, 10, 1, 1, 1, 0, 0),
     'D': (1, 1, 1, 2, 13, 0, 0), 'E': (3, 2, 1, 1, 1, 8, 6)}
if case == 'S':
    case = r.choice('ABCDE')
b5, g5, g4, bs, gs, nos, trap = P[case]
URLS = ['/api/items', '/api/cart', '/api/orders', '/login', '/static/app.js', '/api/items/42']
def verdict(rows):
    n = {'blue': [0, 0, 0], 'green': [0, 0, 0]}
    for srv, st, ta in rows:
        if srv in n:
            n[srv][0] += 1; n[srv][1] += 500 <= st <= 599; n[srv][2] += ta >= 1000
    (bn, be, bsl), (gn, ge, gsl) = n['blue'], n['green']
    de = 100.0 * ge / gn - 100.0 * be / bn; ds = 100.0 * gsl / gn - 100.0 * bsl / bn
    return de, ds
while True:
    bn, gn = r.randint(900, 1200), r.randint(150, 250)
    rows = []
    for srv, n, p5, p4, ps in (('blue', bn, b5, 1, bs), ('green', gn, g5, g4, gs)):
        k5, k4, ks = round(n * p5 / 100), round(n * p4 / 100), round(n * ps / 100)
        idx = list(range(n)); r.shuffle(idx); slow = set(r.sample(range(n), ks))
        st = {}
        for i in idx[:k5]: st[i] = r.choice([500, 502, 503, 504])
        for i in idx[k5:k5 + k4]: st[i] = r.choice([400, 404, 404, 429])
        for i in range(n):
            ta = (1000 if r.random() < 0.2 else r.randint(1000, 3000)) if i in slow else r.randint(5, 400)
            rows.append((srv, st.get(i, r.choice([200, 200, 200, 304])), ta, None))
    for i in range(round(gn * trap / 100)):
        rows.append(('blue', r.choice([500, 502]), r.randint(5, 400), '/app/green/preview'))
    for i in range((bn + gn) * nos // 100):
        rows.append(('<NOSRV>', 503, 0, None))
    de, ds = verdict([(a, b, c) for a, b, c, d in rows])
    if abs(de - 2) >= 0.5 and abs(ds - 5) >= 0.5:
        break
r.shuffle(rows)
with open(out, 'w') as f:
    for i, (srv, st, ta, url) in enumerate(rows):
        s = i * 600 // len(rows)
        tm = '10:%02d:%02d' % (s // 60, s % 60)
        if srv == '<NOSRV>':
            timers, term = '0/-1/-1/-1/%d' % ta, 'SC--'
        else:
            tr = max(ta - 3, 0)
            timers, term = '0/0/1/%d/%d' % (tr, ta), '----'
        f.write('Dec 15 %s lb haproxy[2310]: 192.0.2.%d:%d [15/Dec/2026:%s.%03d] web app/%s %s %d %d - - %s 4/4/1/1/0 0/0 "GET %s HTTP/1.1"\n'
                % (tm, r.randint(10, 250), r.randint(30000, 60000), tm, r.randint(0, 999), srv, timers, st, r.randint(200, 9000), term, url or r.choice(URLS)))
print('ROLLBACK' if de > 2 or ds > 5 else 'KEEP')
'''
S5 = (PREP + "; " + put('/var/tmp/.lab_loggen.py', LOGGEN) + "; python3 /var/tmp/.lab_loggen.py S /srv/deploy/canary.log >/dev/null")


def run5(case, label):
    return chk(label,
               f"python3 /var/tmp/.lab_loggen.py {case} /tmp/.lab_j.log > /tmp/.lab_jw && want=$(cat /tmp/.lab_jw) && "
               "out=$(cd / && sh /srv/deploy/judge.sh /tmp/.lab_j.log 2>/dev/null); rc=$?; last=$(echo \"$out\" | tail -n 1); "
               "if [ \"$want\" = ROLLBACK ]; then [ $rc = 1 ] && [ \"$last\" = ROLLBACK ]; else [ $rc = 0 ] && [ \"$last\" = KEEP ]; fi")


b = SetBuilder(1223, '배포 전략을 HAProxy 로 직접: 블루그린 전환, 스모크 테스트 게이트, 오류율 보고 스스로 되돌리기, 끊김 없는 롤링, 로그로 되돌릴지 판정',
               '진짜 HAProxy 앞에 옛 버전(blue)과 새 버전(green)을 띄워 두고 배포를 손으로 해 봅니다. 값 하나로 블루그린을 전환하고, 전환 전에 새 버전을 직접 확인하는 게이트를 만들고, '
               '단계마다 몫을 늘리다 오류가 많으면 스스로 되돌리는 스크립트를 쓰고, 오래 걸리는 요청까지 기다리며 서버를 한 대씩 바꾸고, 배포 뒤 로그로 되돌릴지 판정합니다.',
               'linux', '배포 파이프라인', 155, 133, '🚦',
               [{"title": "HAProxy 2.4 관리 가이드: Runtime API(set map, set weight, set server, show stat)", "url": "https://docs.haproxy.org/2.4/management.html#9.3"},
                {"title": "HAProxy 2.4 설정: HTTP 로그 형식", "url": "https://docs.haproxy.org/2.4/configuration.html#8.2.3"},
                {"title": "Martin Fowler: CanaryRelease", "url": "https://martinfowler.com/bliki/CanaryRelease.html"},
                {"title": "Martin Fowler: BlueGreenDeployment", "url": "https://martinfowler.com/bliki/BlueGreenDeployment.html"}], 1223)
b.use_case = '새 버전을 확인한 뒤에만 내보내고, 일부 사용자에게 먼저 보내 보다 문제가 보이면 바로 되돌리고, 서비스를 멈추지 않고 서버를 바꾸는 배포를 직접 할 수 있어요.'

# 1
b.nt('값 하나로 블루그린 전환하기',
     f'HAProxy(`127.0.0.1:8080`, 설정 `{C}`)는 옛 버전 `blue`(8001, 응답 `v1`)와 새 버전 `green`(8002, 응답 `v2`)을 서로 다른 백엔드 `be_blue`·`be_green` 에 두고, '
     '어느 쪽으로 보낼지를 map 파일 `/srv/haproxy/color.map` 의 `active` 값으로 정합니다. 지금은 모두 `blue` 로 갑니다.\n\n'
     '모든 요청이 `green` 으로 가게 전환하세요.\n\n- **HAProxy 를 다시 시작하거나 설정을 다시 읽지 않는다**(지금 프로세스 그대로)\n'
     '- 나중에 설정을 다시 읽어도 `green` 으로 가도록 `color.map` 파일도 맞춘다\n- `blue` 는 끄지 않는다(문제가 생기면 바로 되돌릴 자리입니다)\n\n'
     + SOCK_INTRO + ' 불러온 map 목록은 `show map`, 그 안의 값은 `show map 파일경로`, 값 바꾸기는 `set map 파일경로 키 값` 입니다.',
     '소켓으로 바꾼 값과 파일에 적힌 값이 각각 언제 쓰이는지 생각해 보세요.',
     f"echo 'show map' | {HC}\necho 'show map /srv/haproxy/color.map' | {HC}\n"
     f"echo 'set map /srv/haproxy/color.map active be_green' | {HC}\n"
     "sed -i 's/^active .*/active be_green/' /srv/haproxy/color.map\n"
     "for i in $(seq 5); do curl -s 127.0.0.1:8080/; done    # v2 만\ncurl -s 127.0.0.1:8001/    # blue 는 살아 있다(v1)\n\n"
     "# 소켓 값과 파일을 함께 고치는 까닭은 로드밸런서 세트 1227(다시 읽지 않고 도메인 더하고 옮기기)에서 자세히 다룬다\n"
     "# 블루그린은 두 벌을 다 띄워 두고 '어디로 보낼지' 만 한 번에 바꾼다. 되돌릴 때도 같은 값 하나만 되돌리면 된다",
     S1,
     [chk('HAProxy 를 다시 시작하지 않았다', SAMEPID),
      chk('모든 요청이 green 으로 간다', f"[ \"$({req(20)} | sort -u)\" = v2 ]"),
      chk('map 파일도 green 을 가리킨다', "[ \"$(awk '$1 == \"active\" {print $2}' /srv/haproxy/color.map)\" = be_green ]"),
      chk('blue 는 그대로 살아 있다', "[ \"$(curl -s -m 2 http://127.0.0.1:8001/)\" = v1 ]")])

# 2
b.nt('새 버전을 직접 확인한 뒤에만 전환하는 게이트',
     f'앞 문제와 같은 블루그린 구성입니다(`blue` 8001, `green` 8002, 지금은 모두 `blue`). 전환은 이미 있는 `sh /srv/deploy/switch.sh green` 이 해 줍니다. '
     '지난번 배포 때 `green` 에 옛 결과물이 올라간 채로 전환해 장애가 났습니다. 그래서 전환 앞에 확인 단계를 두려 합니다.\n\n'
     '`/srv/deploy/gate.sh` 를 만드세요. `sh /srv/deploy/gate.sh 버전` 으로 실행하면:\n\n'
     '- 로드밸런서를 거치지 않고 `green`(`http://127.0.0.1:8002`)을 **직접** 불러 확인한다\n'
     '  - `/health` 가 상태 코드 **200** 이어야 한다(준비 안 되면 500 을 준다)\n'
     '  - `/version` 의 본문이 인자로 받은 버전과 **정확히 같아야** 한다\n'
     '- 둘 다 맞으면 `switch.sh green` 으로 전환하고 종료 코드 0, 하나라도 어긋나면 **전환하지 않고** 0 이 아닌 종료 코드로 끝낸다\n\n'
     '상태 코드만 꺼내 보려면 `curl -s -o /dev/null -w \'%{http_code}\' 주소` 처럼 씁니다(`-o /dev/null` 로 본문은 버리고, `-w` 로 상태 코드를 찍습니다). '
     '채점은 버전이 맞는 green, 준비 안 된 green, 버전이 다른 green 을 띄워 두고 각각 스크립트를 돌린 뒤 전환이 일어났는지 봅니다.',
     'curl 명령이 성공(종료 코드 0)으로 끝나는 것과 서버가 200 을 돌려준 것은 같은 뜻일까요? 버전이 "들어 있는" 것과 "같은" 것도 구분하세요.',
     "cat > /srv/deploy/gate.sh <<'EOF'\n#!/bin/sh\nV=$1\nG=http://127.0.0.1:8002\n"
     "code=$(curl -s -m 3 -o /dev/null -w '%{http_code}' $G/health)\n"
     "[ \"$code\" = 200 ] || { echo \"health: $code\"; exit 1; }\n"
     "ver=$(curl -s -m 3 $G/version)\n"
     "[ \"$ver\" = \"$V\" ] || { echo \"version: want $V, got $ver\"; exit 1; }\n"
     "sh /srv/deploy/switch.sh green\nEOF\n"
     "sh /srv/deploy/gate.sh 2.4.0; echo $?\n"
     "curl -s 127.0.0.1:8080/    # 전환됐으면 2.4.0\n\n"
     "# curl -s 는 500 을 받아도 종료 코드 0 이다. 상태 코드를 직접 비교하거나 curl -f 로 400 이상을 실패로 만든다\n"
     "# grep 3.5.1 은 3.5.17 에도 맞는다. 값은 [ \"$a\" = \"$b\" ] 나 grep -x 로 통째로 비교한다\n"
     "# 로드밸런서로 확인하면 아직 blue 가 답하므로 green 을 볼 수 없다. 전환 전 확인은 늘 새 버전에 직접 한다",
     S2,
     [chk('버전이 맞고 준비된 green 이면 전환한다', run_gate('ok')),
      chk('준비 안 된(/health 500) green 이면 전환하지 않는다', run_gate('sick')),
      chk('버전이 다른 green 이면 전환하지 않는다', run_gate('prefix'))])

# 3
b.nt('카나리 몫을 늘리다 오류가 많으면 스스로 되돌리는 스크립트',
     f'이번 HAProxy(설정 `{C}`)는 한 백엔드 `app` 안에 `blue`(8001, 무게 100)와 `green`(8002, 무게 0)을 두었습니다. 요청은 무게 비율대로 나뉩니다. '
     '카나리 몫을 손으로 늘리는 대신 스크립트로 하려 합니다. `/srv/deploy/canary.sh` 를 만드세요(`sh /srv/deploy/canary.sh` 로 실행합니다). 지금 `green` 은 가끔 `500` 을 돌려줍니다.\n\n'
     '- `green` 의 무게를 **10 → 25 → 50 → 100** 단계로 올리고, 그때마다 `blue` 는 `100 - green`(90 → 75 → 50 → 0)으로 둔다\n'
     '- 단계마다 무게를 바꾼 뒤 `sh /srv/deploy/load.sh 40` 을 **한 번** 불러 요청을 보내고, **그 단계 동안 `green` 이 받은 요청 가운데 5xx 응답의 비율**을 잰다\n'
     '- 그 비율이 **5% 보다 크면**(정확히 5% 는 넘지 않은 것) 곧바로 `green` 0, `blue` 100 으로 되돌리고 종료 코드 1 로 끝낸다(다음 단계로 가지 않는다)\n'
     '- 모든 단계를 넘기면 `green` 100, `blue` 0 인 채로 종료 코드 0 으로 끝낸다\n\n'
     + SOCK_INTRO + ' 무게는 `get weight app/green` 으로 보고 `set weight app/green 10` 처럼 바꿉니다. '
     f'서버별 숫자는 `echo "show stat" | nc -U {SOCK}` 가 CSV 로 줍니다. 첫 줄(`# pxname,svname,...`)이 열 이름이고, `stot` 는 받은 요청 수, `hrsp_5xx` 는 5xx 응답 수입니다. '
     '이 숫자는 프로세스가 떠 있는 동안 쌓이기만 합니다(`clear counters all` 로 0 으로 만들 수 있습니다).\n\n'
     '채점은 `load.sh` 를 그 단계에서 `green` 이 받는 요청 수가 일정하게 맞춰지는 복사본으로 바꿔 두고, 단계별 오류 수를 바꿔 가며 스크립트를 돌립니다. 그래서 요청 수 40 을 셈에 쓰면 안 됩니다.',
     '나눌 몫과 나누는 수가 모두 "이번 단계의 green" 것이어야 합니다. sh 에는 소수가 없으니 곱셈으로 바꿔 정수끼리 비교해 보세요.',
     "echo 'show stat' | nc -U /run/haproxy.sock | head -1 | tr ',' '\\n' | grep -nx -e stot -e hrsp_5xx    # 8, 44\n"
     "cat > /srv/deploy/canary.sh <<'EOF'\n#!/bin/sh\nhc() { echo \"$1\" | nc -U /run/haproxy.sock >/dev/null; }\n"
     "for g in 10 25 50 100; do\n  hc \"set weight app/green $g\"\n  hc \"set weight app/blue $((100 - g))\"\n  hc 'clear counters all'\n  sh /srv/deploy/load.sh 40\n"
     "  line=$(echo 'show stat' | nc -U /run/haproxy.sock | grep '^app,green,')\n  req=$(echo \"$line\" | cut -d, -f8); err=$(echo \"$line\" | cut -d, -f44)\n"
     "  echo \"green ${g}%: req=$req 5xx=$err\"\n  if [ \"$req\" -gt 0 ] && [ $((err * 100)) -gt $((req * 5)) ]; then\n"
     "    hc 'set weight app/green 0'; hc 'set weight app/blue 100'\n    echo 'rollback'; exit 1\n  fi\ndone\necho 'promoted'\nEOF\nsh /srv/deploy/canary.sh; echo $?\n\n"
     "# 비율은 '그 단계에서 green 이 받은 요청' 으로 나눈다. 전체 요청으로 나누면 몫이 작을 때 오류가 묽어지고,\n"
     "# 처음부터 쌓인 숫자로 나누면 앞 단계의 깨끗한 요청이 섞여 늦게 알아챈다(clear counters 대신 단계 전후 차이를 써도 된다)\n"
     "# 단계마다 표본이 적으면 비율이 크게 흔들린다. 실제로는 최소 요청 수와 지켜보는 시간을 함께 둔다(Argo Rollouts·Flagger 의 분석 단계)",
     S3,
     [chk('green 에 오류가 없으면 10·25·50·100 단계를 거쳐 끝까지 올린다', C3_OK),
      chk('오류가 정확히 5% 이면 되돌리지 않고 끝까지 올린다', C3_EXACT),
      chk('한 단계의 오류가 5% 를 넘으면 그 단계에서 멈추고 blue 로 되돌린다', C3_BAD)])

# 4
b.nt('오래 걸리는 요청까지 기다리며 서버를 한 대씩 바꾸는 롤링 배포',
     f'HAProxy(설정 `{C}`) 뒤에 같은 앱 세 대 `s1`(8011)·`s2`(8012)·`s3`(8013)가 있습니다. 앱 한 대를 새 버전으로 바꾸는 것은 `sh /srv/deploy/upgrade.sh 번호 버전` 인데, '
     '앱을 바로 내리므로 그 서버가 처리 중이던 요청은 끊기고, 다시 뜨는 1초쯤은 요청을 받지 못합니다. 그냥 세 대를 차례로 바꾸면 요청이 `502`·`503` 으로 실패합니다.\n\n'
     '`/srv/deploy/rolling.sh` 를 만드세요. `sh /srv/deploy/rolling.sh 버전` 으로 실행하면 세 대를 **한 대씩** 새 버전으로 바꾸되, 그동안 들어온 요청이 **하나도 실패하지 않게** 합니다.\n\n'
     '- 바꾸기 전에 그 서버로 새 요청이 가지 않게 빼고, 그 서버가 처리 중인 요청이 **0 이 될 때까지 기다린다**\n'
     '- 바꾼 뒤에는 다시 넣는다. 끝나면 세 대 모두 다시 요청을 받는다\n- `upgrade.sh` 가 실패하면 그 자리에서 멈추고 0 이 아닌 종료 코드로 끝낸다\n\n'
     + SOCK_INTRO + ' 서버 하나는 `set server app/s1 state drain`(새 요청을 보내지 않음)으로 빼고 `set server app/s1 state ready` 로 다시 넣습니다. '
     f'서버별로 지금 처리 중인 요청 수는 `echo "show stat" | nc -U {SOCK}` 의 CSV 에서 `scur` 열입니다(첫 줄이 열 이름).\n\n'
     '채점은 처리에 3초 걸리는 요청(`/slow`)을 세 서버에 하나씩 걸어 두고, 요청을 계속 보내는 동안 무작위 버전으로 스크립트를 돌려 실패한 요청 수를 셉니다.',
     '"새 요청을 막는 것" 과 "이미 받은 요청이 끝나는 것" 사이에는 시간이 걸립니다. 그 사이를 무엇으로 알아챌지 생각해 보세요.',
     "echo 'show stat' | nc -U /run/haproxy.sock | head -1 | tr ',' '\\n' | grep -nx scur    # 5\n"
     "cat > /srv/deploy/rolling.sh <<'EOF'\n#!/bin/sh\nV=$1\nhc() { echo \"$1\" | nc -U /run/haproxy.sock; }\nfor n in 1 2 3; do\n"
     "  hc \"set server app/s$n state drain\" >/dev/null\n"
     "  while [ \"$(hc 'show stat' | awk -F, -v s=s$n '$1 == \"app\" && $2 == s {print $5}')\" != 0 ]; do sleep 0.1; done\n"
     "  sh /srv/deploy/upgrade.sh $n \"$V\" || exit 1\n  hc \"set server app/s$n state ready\" >/dev/null\ndone\nEOF\n"
     "sh /srv/deploy/rolling.sh v2 & for i in $(seq 200); do curl -s -o /dev/null -w '%{http_code}\\n' 127.0.0.1:8080/; done | sort | uniq -c; wait\n"
     "for i in 1 2 3; do curl -s 127.0.0.1:8080/; done\n\n"
     "# 빼기만 하고 바로 바꾸면 처리 중이던 긴 요청이 끊겨 502 가 난다. 빼지도 않으면 꺼진 서버로 보내 503 이 난다\n"
     "# 기다림에는 끝이 있어야 한다. 실제 스크립트에는 '최대 N초 기다린 뒤 멈춤' 같은 상한을 둔다\n"
     "# k8s 의 롤링 업데이트도 같은 일을 한다: readiness 로 빼고, preStop·terminationGracePeriodSeconds 로 기다리고, 새 Pod 가 준비되면 넣는다",
     S4,
     [chk('요청이 도는 동안 긴 요청까지 실패 없이 세 대를 모두 바꾸고 다시 넣는다', C4)])

# 5
b.nt('배포 뒤 로그로 green 을 되돌릴지 판정하기',
     '카나리로 `green` 이 요청 일부를 받는 동안 10분 치 HAProxy 로그가 쌓였습니다(연습용 `/srv/deploy/canary.log`). 한 줄은 이렇게 생겼습니다.\n\n'
     '```\nDec 15 10:03:12 lb haproxy[2310]: 192.0.2.10:51234 [15/Dec/2026:10:03:12.120] web app/green 0/0/1/12/15 200 512 - - ---- 4/4/1/1/0 0/0 "GET /api/items HTTP/1.1"\n```\n\n'
     '`web` 다음이 `백엔드/서버`, 그다음 `0/0/1/12/15` 가 시간들(밀리초, 마지막 값 `Ta` 가 요청 전체에 걸린 시간), 그다음이 상태 코드입니다. '
     '서버를 고르지 못한 요청은 서버 자리에 `<NOSRV>` 가 찍힙니다.\n\n'
     '`/srv/deploy/judge.sh` 를 만드세요. `sh /srv/deploy/judge.sh 로그파일` 로 실행하면 `blue` 와 `green` 을 **같은 로그 안에서 견줘** 판정합니다.\n\n'
     '- 오류율 = 그 서버 요청 가운데 **5xx** 의 비율. `green` 의 오류율이 `blue` 보다 **2%p 넘게** 높으면 되돌린다\n'
     '- 느린 비율 = 그 서버 요청 가운데 `Ta` 가 **1000 이상**인 비율. `green` 이 `blue` 보다 **5%p 넘게** 높으면 되돌린다\n'
     '- 되돌려야 하면 마지막 줄에 `ROLLBACK` 을 찍고 종료 코드 1, 아니면 마지막 줄에 `KEEP` 을 찍고 종료 코드 0 (앞에 숫자를 찍는 것은 자유)\n\n'
     '채점은 경우가 다른 로그 여러 개를 새로 만들어 각각 돌립니다.',
     '"green" 이라는 글자가 줄 어디에 나오는지보다, 그 줄의 어느 칸이 서버인지가 중요합니다. 오류로 세는 상태 코드의 범위도 다시 읽어 보세요.',
     "cat > /srv/deploy/judge.sh <<'EOF'\n#!/bin/sh\n"
     "awk '\n  { srv = $9; st = $11; n = split($10, t, \"/\"); ta = t[n] }\n"
     "  srv == \"app/blue\" || srv == \"app/green\" {\n    c[srv]++\n    if (st >= 500 && st <= 599) e[srv]++\n    if (ta >= 1000) s[srv]++\n  }\n"
     "  END {\n    if (!c[\"app/blue\"] || !c[\"app/green\"]) { print \"no data\"; exit 2 }\n"
     "    be = 100 * e[\"app/blue\"] / c[\"app/blue\"]; ge = 100 * e[\"app/green\"] / c[\"app/green\"]\n"
     "    bs = 100 * s[\"app/blue\"] / c[\"app/blue\"]; gs = 100 * s[\"app/green\"] / c[\"app/green\"]\n"
     "    printf \"5xx blue %.1f%% green %.1f%% / slow blue %.1f%% green %.1f%%\\n\", be, ge, bs, gs\n"
     "    if (ge - be > 2 || gs - bs > 5) { print \"ROLLBACK\"; exit 1 }\n    print \"KEEP\"\n  }' \"$1\"\nEOF\n"
     "sh /srv/deploy/judge.sh /srv/deploy/canary.log; echo $?\n\n"
     "# 4xx 는 손님 쪽 잘못(없는 주소, 너무 잦은 요청)이라 새 버전의 문제로 세지 않는다\n"
     "# blue 도 원래 오류가 있으면 '오류율 5% 넘으면' 같은 고정 기준은 멀쩡한 green 도 되돌린다. 같은 시간대 blue 와 견줘야 날씨(트래픽·외부 장애) 탓을 걸러 낸다\n"
     "# grep green 은 URL 에 green 이 든 blue 줄까지 센다. <NOSRV> 줄은 어느 버전 탓도 아니다\n"
     "# 로그가 비었거나 한쪽 버전 줄이 없으면 0 으로 나누게 된다. 그 경우는 먼저 따로 막는다",
     S5,
     [run5('A', '4xx 는 오류로 세지 않는다'),
      run5('B', 'green 의 5xx 비율이 blue 보다 2%p 넘게 높으면 되돌린다'),
      run5('C', 'blue 도 오류가 많으면 차이로 판정한다'),
      run5('D', '느린 요청 비율도 본다'),
      run5('E', 'green 서버가 아닌 줄은 green 으로 세지 않는다')])

b.choice('롤링 배포 중에 간간이 나는 404',
         '웹 화면(프런트엔드)과 API 서버를 함께 새 버전으로 바꾸는 롤링 배포 중입니다. 새 화면은 새로 생긴 API `/api/v2/cart` 를 부릅니다. '
         '배포가 진행되는 몇 분 동안만 일부 손님의 장바구니가 `404` 로 실패했고, 배포가 끝나자 사라졌습니다. 가장 알맞은 원인과 대비는?',
         '롤링 배포 중에는 옛 버전과 새 버전이 동시에 요청을 받습니다.',
         ['새 화면이 아직 옛 버전인 API 서버로 간 요청이 404 가 됐다. API 를 먼저 내보내 옛·새 화면을 모두 받게 한 뒤 화면을 바꾼다',
          '롤링 배포는 원래 몇 분간 오류를 내므로 배포를 새벽에 한다',
          'HAProxy 의 헬스체크 주기가 길어서다. inter 를 줄이면 사라진다',
          '새 API 서버의 캐시가 비어서다. slowstart 로 요청을 천천히 늘린다'], 0,
         '롤링 중에는 옛·새 버전이 섞여 응답합니다. 새 화면의 요청이 아직 바뀌지 않은 API 서버로 가면 없는 주소라 404 가 납니다. '
         '받는 쪽(API)을 먼저 내보내 옛 요청과 새 요청을 모두 받게 하고, 부르는 쪽(화면)을 나중에 바꾸면 섞여 있는 동안에도 깨지지 않습니다(되돌릴 때는 거꾸로). '
         '헬스체크 주기나 slowstart 는 서버가 죽었거나 막 살아났을 때의 문제라 "없는 주소" 404 를 설명하지 못하고, 시간대를 옮겨도 섞임은 그대로입니다.')

b.order('블루그린 배포를 하는 순서',
        '`blue` 에서 옛 버전이 돌고 있습니다. 새 버전을 블루그린으로 내보내고, 문제가 생기면 바로 되돌릴 수 있게 하려 합니다. 일어나는 순서대로 놓으세요.',
        '되돌릴 자리는 언제까지 남겨 두어야 할까요? 사용자 요청이 새 버전에 닿기 전에 확인할 수 있는 것은 무엇일까요?',
        ['오류율을 지켜보다 문제가 보이면 로드밸런서를 blue 로 되돌린다',
         'green 에 새 버전을 띄운다',
         '충분히 지켜본 뒤 blue 를 내려 다음 배포 자리로 둔다',
         '로드밸런서를 거치지 않고 green 을 직접 불러 확인한다',
         '로드밸런서가 green 으로 보내게 바꾼다'],
        [1, 3, 4, 0, 2],
        '새 버전을 먼저 띄우고, 사용자 요청이 닿기 전에 green 을 직접 불러 확인한 다음, 로드밸런서를 한 번에 바꿉니다. 바꾼 뒤에는 지표를 지켜보며 문제가 보이면 같은 스위치로 blue 로 되돌립니다. '
        'blue 는 되돌릴 일이 없다고 판단한 뒤에야 내립니다. 일찍 내리면 되돌릴 곳이 없어집니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 지금 값을 보고, 돌고 있는 HAProxy 의 값을 바꾼다
echo 'show map /srv/haproxy/color.map' | nc -U /run/haproxy.sock
echo 'set map /srv/haproxy/color.map active be_green' | nc -U /run/haproxy.sock

# 소켓으로 바꾼 값은 메모리에만 있다. 다시 읽을 때를 위해 파일도 맞춘다
```edit /srv/haproxy/color.map
-active be_blue
+active be_green
```

for i in 1 2 3 4 5; do curl -s 127.0.0.1:8080/; done
curl -s 127.0.0.1:8001/

# 소켓 값과 파일을 함께 고치는 까닭은 로드밸런서 세트 1227(다시 읽지 않고 도메인 더하고 옮기기)에서 자세히 다룬다
# 블루그린은 두 벌을 다 띄워 두고 '어디로 보낼지' 만 한 번에 바꾼다. 되돌릴 때도 같은 값 하나만 되돌리면 된다'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    2: dict(file='/srv/deploy/gate.sh', runs=['sh /srv/deploy/gate.sh 9.9.9; echo "rc=$?"; curl -s 127.0.0.1:8080/', 'sh /srv/deploy/gate.sh $(curl -s 127.0.0.1:8002/version); echo "rc=$?"; curl -s 127.0.0.1:8080/'], end='로드밸런서로 확인하면 아직 blue 가 답하므로 green 을 볼 수 없다. 전환 전 확인은 늘 새 버전에 직접 한다', code=r'''
#!/bin/sh
# 사용: gate.sh 버전  ->  green 이 준비됐고 버전이 맞을 때만 전환한다
V=$1
G=http://127.0.0.1:8002          # 로드밸런서를 거치지 않고 green 에 직접 묻는다

#[ $G/health 의 상태 코드만 code 에 담는다 (문제에 있는 curl 의 -o 와 -w)
#> curl -s 는 500 을 받아도 종료 코드가 0 이다. 그래서 상태 코드를 꺼내 직접 견준다
#| code=
code=$(curl -s -m 3 -o /dev/null -w '%{http_code}' $G/health)
#]
if [ "$code" != 200 ]; then
  echo "준비되지 않음: $code"
  exit 1
fi

ver=$(curl -s -m 3 $G/version)
#[ ver 가 인자로 받은 버전(V)과 다르면 까닭을 찍고 exit 1 로 끝낸다
#> grep 3.5.1 은 3.5.17 에도 맞는다. 값은 [ ] 로 통째로 견준다
if [ "$ver" != "$V" ]; then
  echo "버전이 다름: $ver"
  exit 1
fi
#]

sh /srv/deploy/switch.sh green
'''),
    3: dict(file='/srv/deploy/canary.sh', runs=['sh /srv/deploy/canary.sh; echo "rc=$?"', "echo 'get weight app/green' | nc -U /run/haproxy.sock"], end='단계마다 표본이 적으면 비율이 크게 흔들린다. 실제로는 최소 요청 수와 지켜보는 시간을 함께 둔다(Argo Rollouts·Flagger 의 분석 단계)', code=r'''
#!/bin/sh
# green 의 몫을 10 -> 25 -> 50 -> 100 으로 늘리다, 오류가 많으면 되돌린다
hc() { echo "$1" | nc -U /run/haproxy.sock > /dev/null; }   # 관리 소켓에 명령 한 줄을 보낸다. 예: hc "set weight app/green 10"

for g in 10 25 50 100; do
  #[ green 의 무게를 $g 로, blue 의 무게를 100 - $g 로 바꾼다
  #> 셸의 셈은 $(( )) 안에 적는다. 두 무게의 합이 100 이면 무게가 곧 몫(%)이다
  hc "set weight app/green $g"
  hc "set weight app/blue $((100 - g))"
  #]

  hc 'clear counters all'          # 앞 단계의 숫자가 섞이지 않게 0 으로 만든다
  sh /srv/deploy/load.sh 40

  # show stat 의 8번째 칸(stot)이 받은 요청 수, 44번째 칸(hrsp_5xx)이 5xx 응답 수다
  line=$(echo 'show stat' | nc -U /run/haproxy.sock | grep '^app,green,')
  req=$(echo "$line" | cut -d, -f8)
  err=$(echo "$line" | cut -d, -f44)
  echo "green $g%: 요청 $req, 5xx $err"

  #[ err 가 req 의 5% 보다 크면 두 무게를 처음(green 0, blue 100)으로 돌리고 exit 1 로 끝낸다. 셸은 소수를 셈하지 못하니 err * 100 과 req * 5 를 견준다
  #> green 이 받은 요청으로 나눈 비율이라야 한다. 보낸 요청 40 으로 나누면 몫이 작을 때 오류가 묽어진다
  if [ $((err * 100)) -gt $((req * 5)) ]; then
    hc 'set weight app/green 0'
    hc 'set weight app/blue 100'
    echo '되돌림'
    exit 1
  fi
  #]
done
echo '전환 완료'
'''),
    4: dict(file='/srv/deploy/rolling.sh', runs=["sh /srv/deploy/rolling.sh v2 & for i in $(seq 200); do curl -s -o /dev/null -w '%{http_code}\\n' 127.0.0.1:8080/; done | sort | uniq -c; wait", 'for i in 1 2 3; do curl -s 127.0.0.1:8080/; done'], end="실제 스크립트에는 '최대 N초 기다린 뒤 멈춤' 같은 상한을 둔다\nk8s 의 롤링 업데이트도 같은 일을 한다: readiness 로 빼고, preStop·terminationGracePeriodSeconds 로 기다리고, 새 Pod 가 준비되면 넣는다", code=r'''
#!/bin/sh
# 사용: rolling.sh 버전  ->  s1, s2, s3 을 한 대씩 새 버전으로 바꾼다
V=$1
hc() { echo "$1" | nc -U /run/haproxy.sock; }              # 관리 소켓에 명령 한 줄을 보낸다. 예: hc "show stat"
busy() { hc 'show stat' | grep "^app,s$1," | cut -d, -f5; }  # 서버 번호를 주면 처리 중인 요청 수(scur)를 찍는다. 예: busy 1

for n in 1 2 3; do
  echo "== s$n"
  #[ 서버 app/s$n 을 drain 상태로 바꾼다 (hc 로 set server 명령을 보낸다)
  #> drain 은 하던 요청은 그대로 두고 새 요청만 보내지 않는다
  hc "set server app/s$n state drain"
  #]

  #[ busy $n 이 0 이 될 때까지 0.1초씩 쉬며 기다린다 (while)
  #> 기다리지 않고 바로 내리면 처리 중이던 긴 요청이 끊겨 502 가 난다
  while [ "$(busy $n)" != 0 ]; do sleep 0.1; done
  #]

  #[ upgrade.sh 로 $n 번을 $V 로 바꾸고 실패하면 exit 1 로 멈춘다. 성공하면 서버를 ready 상태로 다시 넣는다
  #> 실패한 채 다음 서버로 가면 세 대가 모두 망가질 수 있다. || 뒤는 앞 명령이 실패했을 때만 돈다
  sh /srv/deploy/upgrade.sh $n "$V" || exit 1
  hc "set server app/s$n state ready"
  #]
done
'''),
    5: dict(file='/srv/deploy/judge.sh', runs=['sh /srv/deploy/judge.sh /srv/deploy/canary.log; echo "rc=$?"'], end='grep green 은 URL 에 green 이 든 blue 줄까지 센다. <NOSRV> 줄은 어느 버전 탓도 아니다', code=r'''
#!/bin/sh
# 사용: judge.sh 로그파일  ->  blue 와 green 의 오류율과 느린 비율을 견줘 ROLLBACK 이나 KEEP 을 찍는다
# awk 는 줄을 공백으로 나눠 $1, $2 … 에 담는다: $9 백엔드/서버, $10 시간들, $11 상태 코드
awk '
  $9 == "app/blue" || $9 == "app/green" {
    split($10, t, "/")             # t[5] 가 Ta(요청 전체에 걸린 밀리초)
    total[$9]++
    #[ 상태 코드가 5xx 이면 err[$9] 를, Ta 가 1000 이상이면 slow[$9] 를 1 늘린다
    #> 서버 이름($9)을 자리로 쓰면 두 버전의 숫자가 따로 쌓인다. 4xx 는 손님 쪽 잘못이라 세지 않는다
    if ($11 >= 500 && $11 <= 599) err[$9]++
    if (t[5] >= 1000) slow[$9]++
    #]
  }
  END {
    if (!total["app/blue"] || !total["app/green"]) { print "견줄 줄이 없음"; exit 2 }
    be = 100 * err["app/blue"] / total["app/blue"];  ge = 100 * err["app/green"] / total["app/green"]
    bs = 100 * slow["app/blue"] / total["app/blue"]; gs = 100 * slow["app/green"] / total["app/green"]
    printf "5xx blue %.1f%% green %.1f%% / 느림 blue %.1f%% green %.1f%%\n", be, ge, bs, gs
    #[ 오류율 차이나 느린 비율 차이가 문제의 기준을 넘으면 ROLLBACK 을 찍고 exit 1 로 끝낸다 (be·ge 는 오류율, bs·gs 는 느린 비율)
    #> 고정된 기준으로 보면 blue 도 원래 오류가 있을 때 멀쩡한 green 을 되돌린다. 같은 시간대의 blue 와 견준다
    if (ge - be > 2 || gs - bs > 5) { print "ROLLBACK"; exit 1 }
    #]
    print "KEEP"
  }' "$1"
'''),
})

if __name__ == '__main__':
    preview(b)
