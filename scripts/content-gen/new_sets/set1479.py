import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1479: 배포 파이프라인 단원 158(장애 대응) 실습 3 — 1458(파이프라인 스크립트 사고) 뒤에 둔다. 실습 5개 + 객관식 1 + 빈칸 1.
# 근거: 단원 158 은 116(상황집 퀴즈)·1221·1458(실습)·1232(GitOps) 이고, "배포 단계 자체가 만든 장애"(헬스체크 종류, 마이그레이션 순서, 설정 렌더링, 잠금, 롤백 대상)는 실습이 없다.
# 샌드박스 linux(etude-linux): 진짜 HAProxy 2.4(관리 소켓은 nc -U), 파이썬 표준 라이브러리 웹 앱(sqlite3 3.37: RENAME/DROP COLUMN 지원), sh(dash), git, tar.
#   정답 계산용 생성기·원본 도구는 /var/tmp/.lab* 에 둔다(위협 모델 안).
# 비교한 세트: 1221(되돌릴 릴리스 고르기·정리 작업·캐시 키·flock 으로 기다리는 동시 배포·set -x 토큰·열 이름 바꾼 릴리스 객관식 1221:7),
#   1458(얕은 clone 버전·작업 폴더·충돌 표식·빈 변수로 지운 배포·set -e), 1223(블루그린 map 전환·스모크 게이트·카나리·롤링·로그 판정),
#   1223:2 와의 차이: 1223:2 는 스모크 결과로 전환 여부만 가름. 이 세트 1번은 /live 와 /ready 를 구분하고, 8초 상한 안에 준비 안 되면 전환하지 않고 띄운 새 프로세스를 정리한다.
#   1226(LB 헬스체크 장애), 763(readiness 파일), 82·116(퀴즈), 1459:3(시간 제한 러너).
# 새 각도(겹치지 않게): 배포 스크립트가 liveness(/live)로 전환을 결정해 준비 안 된 새 버전에 손님을 보냄 → readiness 로 기다리고 시간 안에 안 되면 전환하지 않기,
#   열 이름 바꾸기 마이그레이션을 확장/축소 파일로 직접 나누고 배포는 확장만 하게 하기(1221:7 은 개념 객관식, 이 세트는 진짜 sqlite 와 무중단 확인),
#   설정 템플릿 렌더링이 빈 값·특수 문자·없는 변수를 놓쳐 haproxy 에 빈 값이 배포됨(검사 뒤 원자적 교체·haproxy -c),
#   PID 잠금 파일이 남아 배포가 막힘(남은 잠금 알아보기·진짜 동시 배포는 바로 실패·신호·실패에도 풀기 — 1221:4 는 flock 으로 기다리기),
#   롤백 스크립트가 소스를 revert 하고 다시 빌드함 → 배포 기록의 결과물을 체크섬 확인 뒤 그대로 되살리기(1221:1 은 남아 있는 폴더로 링크만 바꾸기).


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


C = "/srv/haproxy/haproxy.cfg"
SOCK = "/run/haproxy.sock"
HC = f"nc -U {SOCK}"

APP = r'''import sys, os, time, sqlite3, http.server, socketserver
# 사용: app.py 포트 버전 [준비시간(초, -1 이면 영영 준비되지 않음)] [읽을 열 이름]
# /live 는 프로세스가 살아 있으면 200, /ready 는 준비(캐시 적재 등)가 끝나야 200. 준비 전의 손님 요청은 503
# 열 이름을 주면 손님 요청마다 /srv/db/app.db 의 orders 에서 그 열을 읽는다(실패하면 500)
port, ver = int(sys.argv[1]), sys.argv[2]
warm = float(sys.argv[3]) if len(sys.argv) > 3 else 0
col = sys.argv[4] if len(sys.argv) > 4 else ''
t0 = time.time()
open('/run/app-%d.pid' % port, 'w').write('%d\n' % os.getpid())
def ready():
    return warm >= 0 and time.time() - t0 >= warm
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        p = self.path.split('?')[0]
        if p == '/live':
            code, body = 200, 'alive'
        elif p == '/ready':
            code, body = (200, 'ready') if ready() else (503, 'warming up')
        elif not ready():
            code, body = 503, 'warming up'
        elif col:
            try:
                c = sqlite3.connect('/srv/db/app.db', timeout=5)
                row = c.execute('SELECT %s FROM orders ORDER BY id LIMIT 1' % col).fetchone(); c.close()
                code, body = 200, '%s %s' % (ver, row[0])
            except Exception as e:
                code, body = 500, 'db error: %s' % e
        else:
            code, body = 200, ver
        b = (body + '\n').encode()
        self.send_response(code); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a): pass
class S(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True; allow_reuse_address = True
S(('127.0.0.1', port), H).serve_forever()
'''

START = '''#!/bin/sh
# 사용: start.sh 포트 버전 [열 이름] — 앱을 띄운다. 새 버전의 준비 시간(초)은 /srv/deploy/warmup 에 적혀 있다
w=$(cat /srv/deploy/warmup 2>/dev/null || echo 0)
setsid python3 /srv/deploy/app.py "$1" "$2" "$w" "${3:-}" </dev/null >/dev/null 2>&1 &
'''
STOP = '''#!/bin/sh
# 사용: stop.sh 포트 — 그 포트의 앱을 멈춘다(하던 요청을 마칠 짧은 틈을 준다)
[ -s /run/app-$1.pid ] && sleep 0.3
[ -s /run/app-$1.pid ] && kill $(cat /run/app-$1.pid) 2>/dev/null
rm -f /run/app-$1.pid
exit 0
'''
SWITCH = f'''#!/bin/sh
# 사용: switch.sh blue|green — 손님 요청을 그쪽으로 돌린다(관리 소켓의 map 값과 color.map 파일을 함께 바꾼다)
echo "set map /srv/haproxy/color.map active be_$1" | nc -U {SOCK} >/dev/null
sed -i "s/^active .*/active be_$1/" /srv/haproxy/color.map
'''
HEAD = f'''global
    stats socket {SOCK} mode 600 level admin

defaults
    mode http
    timeout connect 2s
    timeout client 30s
    timeout server 30s

'''
CFG_BG = HEAD + '''frontend web
    bind 127.0.0.1:8080
    # 어느 쪽으로 보낼지는 map 파일의 active 값이 정한다 (없으면 be_blue)
    use_backend %[str(active),map(/srv/haproxy/color.map,be_blue)]

backend be_blue
    server blue 127.0.0.1:8001

backend be_green
    server green 127.0.0.1:8002
'''
HSTART = f"haproxy -D -f {C} -p /run/haproxy.pid"
KILL = r"pkill -x haproxy; pkill -f '^python3 /srv/deploy/app\.py'; pkill -f '^python3 /var/tmp/\.lab_app\.py'"


def wait_port(p, path='/live'):
    return f"i=0; while [ $i -lt 40 ]; do curl -s -m 1 -o /dev/null http://127.0.0.1:{p}{path} && break; sleep 0.1; i=$((i+1)); done"


# 블루그린 바탕: blue(8001)에 옛 버전, 손님은 blue. 배포 도구(start/stop/switch)는 원본으로 되돌린다
def base_bg(ver_old, col='', warm='0'):
    return (KILL + "; rm -rf /srv/haproxy /run/app-*; mkdir -p /srv/haproxy /srv/deploy /var/tmp/.labx; sleep 0.2; "
            + put('/var/tmp/.labx/app.py', APP) + "; cp /var/tmp/.labx/app.py /srv/deploy/app.py; "
            + put('/srv/deploy/start.sh', START) + "; " + put('/srv/deploy/stop.sh', STOP) + "; " + put('/srv/deploy/switch.sh', SWITCH) + "; "
            + "chmod +x /srv/deploy/*.sh; echo 0 > /srv/deploy/warmup; "
            + f"(setsid python3 /srv/deploy/app.py 8001 {ver_old} 0 {col} </dev/null >/dev/null 2>&1 &); " + wait_port(8001) + "; "
            + put('/srv/haproxy/color.map', '# 키 값\nactive be_blue\n') + "; " + put(C, CFG_BG) + "; " + HSTART + f"; echo {warm} > /srv/deploy/warmup; sleep 0.3")


# 배포를 돌리는 동안 손님 요청을 계속 보내 응답 코드를 모은다
def during_deploy(cmd):
    return (f"rm -f /var/tmp/.labx/rc; : > /var/tmp/.labx/codes; (cd / && {cmd} >/dev/null 2>&1; echo $? > /var/tmp/.labx/rc) & dp=$!; "
            "while kill -0 $dp 2>/dev/null; do curl -s -m 2 -o /dev/null -w '%{http_code}\\n' http://127.0.0.1:8080/ >> /var/tmp/.labx/codes; sleep 0.05; done; wait $dp; ")


ALL200 = "[ $(wc -l < /var/tmp/.labx/codes) -ge 5 ] && ! grep -qv '^200$' /var/tmp/.labx/codes"
RC0 = "[ \"$(cat /var/tmp/.labx/rc)\" = 0 ]"

# ---------------------------------------------------------------- 1. liveness 로 전환한 배포
DEPLOY1 = '''#!/bin/sh
# 사용: deploy.sh 버전 — green 자리(8002)에 새 버전을 띄우고, 뜨면 손님을 green 으로 돌린 뒤 blue 를 멈춘다
V=$1
/srv/deploy/stop.sh 8002
/srv/deploy/start.sh 8002 "$V"
until curl -sf -o /dev/null http://127.0.0.1:8002/live; do sleep 0.2; done
/srv/deploy/switch.sh green
/srv/deploy/stop.sh 8001
echo "deployed $V"
'''
S1 = (base_bg('v1.8.0', warm='3') + "; " + put('/srv/deploy/deploy.sh', DEPLOY1) + "; chmod +x /srv/deploy/deploy.sh; "
      + put('/srv/deploy/incident.txt', '어제 v1.9.0 배포 직후 약 3초 동안 손님 요청이 모두 503 이었습니다.\n'
            '새 버전은 뜨자마자 /live 에는 200 을 주지만, 캐시를 다 채우기 전(/ready 가 503)에는 손님 요청에 503 을 줍니다.\n'))
C1A = (base_bg('v1.8.0', warm='2.5') + "; " + during_deploy('sh /srv/deploy/deploy.sh v2.$$') + RC0 + " && " + ALL200
       + " && [ \"$(curl -s -m 2 http://127.0.0.1:8080/)\" = \"v2.$$\" ]")
C1B = (base_bg('v1.8.0', warm='-1') + "; s=$(date +%s); (cd / && sh /srv/deploy/deploy.sh v3.$$ >/dev/null 2>&1); r=$?; e=$(date +%s); "
       "[ $r != 0 ] && [ $((e - s)) -le 11 ] && [ \"$(curl -s -m 2 http://127.0.0.1:8080/)\" = v1.8.0 ] && ! curl -s -m 1 -o /dev/null http://127.0.0.1:8002/live")
SOL1 = '''cat /srv/deploy/incident.txt /srv/deploy/deploy.sh
cat > /srv/deploy/deploy.sh <<'EOF'
#!/bin/sh
# 사용: deploy.sh 버전
V=$1
/srv/deploy/stop.sh 8002
/srv/deploy/start.sh 8002 "$V"
i=0
until curl -sf -o /dev/null http://127.0.0.1:8002/ready; do
  i=$((i+1))
  if [ $i -ge 40 ]; then            # 0.2초 x 40 = 8초
    echo "새 버전이 8초 안에 준비되지 않음, 전환하지 않음" >&2
    /srv/deploy/stop.sh 8002; exit 1
  fi
  sleep 0.2
done
/srv/deploy/switch.sh green
/srv/deploy/stop.sh 8001
echo "deployed $V"
EOF
sh /srv/deploy/deploy.sh v1.9.1; curl -s http://127.0.0.1:8080/

# liveness(/live)는 "살아 있나, 다시 띄워야 하나", readiness(/ready)는 "손님을 받아도 되나" 를 묻는다. 트래픽 전환은 readiness 로 정한다
# 기다림에는 끝이 있어야 한다. 시간 안에 준비되지 않으면 전환하지 않고 새 것을 내려, 손님은 옛 버전에 그대로 둔다'''

# ---------------------------------------------------------------- 2. 확장 → 축소 마이그레이션
MKDB = r'''
import sqlite3, random, os, sys
r = random.SystemRandom()
os.makedirs('/srv/db', exist_ok=True)
for f in ('/srv/db/app.db', '/srv/db/app.db-journal'):
    if os.path.exists(f): os.remove(f)
c = sqlite3.connect('/srv/db/app.db')
c.execute('CREATE TABLE orders (id INTEGER PRIMARY KEY, item TEXT NOT NULL, addr TEXT NOT NULL)')
rows = [(i, r.choice(['book', 'pen', 'cup', 'bag']), '%s-ro %d-gil %d' % (r.choice(['Seoul', 'Busan', 'Daegu', 'Jeju']), r.randint(1, 99), r.randint(1, 300)))
        for i in range(1, r.randint(6, 12))]
c.executemany('INSERT INTO orders VALUES (?, ?, ?)', rows); c.commit()
open('/var/tmp/.labx/orig', 'w').write(''.join('%d|%s\n' % (i, a) for i, _, a in rows))
'''
MIGRATE = '''#!/bin/sh
# 사용: migrate.sh 파일.sql — SQL 파일을 /srv/db/app.db 에 적용한다
python3 -c 'import sqlite3, sys; c = sqlite3.connect("/srv/db/app.db", timeout=5); c.executescript(open(sys.argv[1]).read()); c.commit()' "$1"
'''
WAITREADY = '''#!/bin/sh
# 사용: wait_ready.sh 포트 — /ready 가 200 이 될 때까지 기다린다(최대 8초)
i=0
until curl -sf -o /dev/null http://127.0.0.1:$1/ready; do i=$((i+1)); [ $i -ge 40 ] && exit 1; sleep 0.2; done
'''
DEPLOY2 = '''#!/bin/sh
# 사용: deploy.sh 버전 — DB 마이그레이션을 적용하고, green 자리에 새 버전(address 열을 읽음)을 띄워 손님을 돌린 뒤 blue 를 멈춘다
set -e
V=$1
/srv/deploy/migrate.sh /srv/db/migrations/0042_rename_addr.sql
/srv/deploy/start.sh 8002 "$V" address
/srv/deploy/wait_ready.sh 8002
/srv/deploy/switch.sh green
/srv/deploy/stop.sh 8001
echo "deployed $V"
'''


def base2():
    return (base_bg('v1', col='addr', warm='1') + "; " + put('/var/tmp/.labx/mkdb.py', MKDB) + "; python3 /var/tmp/.labx/mkdb.py; "
            + put('/srv/deploy/migrate.sh', MIGRATE) + "; " + put('/srv/deploy/wait_ready.sh', WAITREADY) + "; chmod +x /srv/deploy/*.sh")


S2 = (base2() + "; mkdir -p /srv/db/migrations; rm -f /srv/db/migrations/*; echo 'ALTER TABLE orders RENAME COLUMN addr TO address;' > /srv/db/migrations/0042_rename_addr.sql; "
      + put('/srv/deploy/deploy.sh', DEPLOY2) + "; chmod +x /srv/deploy/deploy.sh; "
      + put('/srv/deploy/incident.txt', '배포 로그: 마이그레이션 0042 적용 → green 기동 대기 중 blue(옛 버전)가 "no such column: addr" 로 500 을 냄.\n'
            'green 에도 문제가 있어 blue 로 되돌렸지만 옛 버전은 addr 열이 없어 계속 500 이었습니다.\n'))
# 확장만 적용했을 때 옛 질의와 새 질의가 모두 되고 값이 같은가
Q2 = r'''
import sqlite3, sys
c = sqlite3.connect('/srv/db/app.db'); mode = sys.argv[1]
orig = dict(l.rstrip('\n').split('|', 1) for l in open('/var/tmp/.labx/orig'))
cols = [x[1] for x in c.execute('PRAGMA table_info(orders)')]
new = {str(i): a for i, a in c.execute('SELECT id, address FROM orders')}
if new != orig: sys.exit('address 값이 다르다')
if mode == 'expand':
    old = {str(i): a for i, a in c.execute('SELECT id, addr FROM orders')}
    if old != orig: sys.exit('addr 값이 다르다')
elif 'addr' in cols:
    sys.exit('addr 열이 남아 있다')
'''
M = "/srv/db/migrations"
C2A = (base2() + "; " + put('/var/tmp/.labx/q2.py', Q2) + f"; [ -s {M}/0042_expand.sql ] && /srv/deploy/migrate.sh {M}/0042_expand.sql && python3 /var/tmp/.labx/q2.py expand")
C2B = (base2() + "; " + put('/var/tmp/.labx/q2.py', Q2) + "; " + during_deploy('sh /srv/deploy/deploy.sh v2') + RC0 + " && " + ALL200
       + " && curl -s -m 2 http://127.0.0.1:8080/ | grep -q '^v2 ' && python3 /var/tmp/.labx/q2.py expand")
C2C = (base2() + "; " + put('/var/tmp/.labx/q2.py', Q2) + f"; [ -s {M}/0043_contract.sql ] && /srv/deploy/migrate.sh {M}/0042_expand.sql && /srv/deploy/migrate.sh {M}/0043_contract.sql && python3 /var/tmp/.labx/q2.py contract")
SOL2 = '''cat /srv/deploy/incident.txt /srv/deploy/deploy.sh
cd /srv/db/migrations
cat > 0042_expand.sql <<'EOF'
-- 확장: 새 열을 더하고 값을 채운다. 옛 버전(addr)과 새 버전(address)이 함께 돈다
ALTER TABLE orders ADD COLUMN address TEXT;
UPDATE orders SET address = addr;
EOF
cat > 0043_contract.sql <<'EOF'
-- 축소: 옛 버전으로 돌아갈 일이 없어진 다음 배포에서 옛 열을 지운다
ALTER TABLE orders DROP COLUMN addr;
EOF
rm 0042_rename_addr.sql
sed -i 's|0042_rename_addr.sql|0042_expand.sql|' /srv/deploy/deploy.sh
sh /srv/deploy/deploy.sh v2; curl -s http://127.0.0.1:8080/

# 앱은 링크·map 하나로 되돌릴 수 있어도 스키마는 함께 되돌아가지 않는다. 옛 버전이 쓰는 것을 지우는 변경(이름 바꾸기·삭제)은 배포와 같은 날 하지 않는다
# 확장과 축소 사이에는 두 버전이 함께 쓴다. 새 버전이 address 에만 쓰면 옛 버전이 못 보니, 실제로는 두 열에 함께 쓰거나 트리거로 맞춘다'''

# ---------------------------------------------------------------- 3. 템플릿 렌더링
TMPL = f'''global
    stats socket {SOCK} mode 600 level admin

defaults
    mode http
    timeout connect 2s
    timeout client 30s
    timeout server ${{SERVER_TIMEOUT}}

frontend web
    bind 127.0.0.1:8080
    maxconn ${{MAXCONN}}
    http-response set-header X-Release "${{RELEASE}}"
    default_backend app

backend app
    server app1 ${{BACKEND_ADDR}}
'''
RENDER = f'''#!/bin/sh
# 사용: 환경 변수(SERVER_TIMEOUT MAXCONN RELEASE BACKEND_ADDR)를 넣고 render.sh
# 템플릿을 채워 {C} 에 쓰고 haproxy 를 다시 읽힌다
T=/srv/deploy/haproxy.cfg.tmpl
sed -e "s/\\${{SERVER_TIMEOUT}}/$SERVER_TIMEOUT/g" -e "s/\\${{MAXCONN}}/$MAXCONN/g" \\
    -e "s/\\${{RELEASE}}/$RELEASE/g" -e "s/\\${{BACKEND_ADDR}}/$BACKEND_ADDR/g" $T > {C}
/srv/deploy/reload.sh
'''
RELOAD = f'''#!/bin/sh
# 설정을 다시 읽힌다(새 프로세스가 뜨고 옛 프로세스는 하던 요청을 마치고 내려간다)
haproxy -D -f {C} -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
'''


def base3():
    cfg = TMPL.replace('${SERVER_TIMEOUT}', '30s').replace('${MAXCONN}', '500').replace('${RELEASE}', 'web-2.3.9').replace('${BACKEND_ADDR}', '127.0.0.1:8001')
    return (KILL + "; rm -rf /srv/haproxy /run/app-*; mkdir -p /srv/haproxy /srv/deploy /var/tmp/.labx; sleep 0.2; "
            + put('/var/tmp/.labx/app.py', APP) + "; cp /var/tmp/.labx/app.py /srv/deploy/app.py; "
            + "(setsid python3 /srv/deploy/app.py 8001 web 0 </dev/null >/dev/null 2>&1 &); " + wait_port(8001) + "; "
            + put('/var/tmp/.labx/tmpl', TMPL) + "; cp /var/tmp/.labx/tmpl /srv/deploy/haproxy.cfg.tmpl; "
            + put('/srv/deploy/reload.sh', RELOAD) + "; chmod +x /srv/deploy/reload.sh; " + put(C, cfg) + "; " + HSTART + "; sleep 0.3; "
            + f"cat /run/haproxy.pid > /var/tmp/.labx/pid; sha256sum < {C} > /var/tmp/.labx/cfgsum")


S3 = (base3() + "; " + put('/srv/deploy/render.sh', RENDER) + "; chmod +x /srv/deploy/render.sh; "
      + put('/srv/deploy/incident.txt', '어제 배포에서 RELEASE 를 넘기지 않아 응답 머리글 X-Release 가 빈 값으로 나갔고,\n'
            '그 전 배포에서는 SERVER_TIMEOUT 이 비어 설정 파일이 깨진 채 덮어써졌습니다(다음 reload 가 실패하기 전까지 아무도 몰랐습니다).\n'))
ENV3 = "env -i PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin HOME=/root"
GOOD3 = "SERVER_TIMEOUT=20s MAXCONN=300 BACKEND_ADDR=127.0.0.1:8001"
SAME3 = (f"[ \"$(sha256sum < {C})\" = \"$(cat /var/tmp/.labx/cfgsum)\" ] && [ \"$(cat /run/haproxy.pid)\" = \"$(cat /var/tmp/.labx/pid)\" ] && kill -0 $(cat /var/tmp/.labx/pid) && "
         "curl -s -m 2 -D - -o /dev/null http://127.0.0.1:8080/ | tr -d '\\r' | grep -qix 'x-release: web-2.3.9'")
C3A = (base3() + f"; rel=\"web/2.4.$$&hotfix|r$$\"; (cd / && {ENV3} {GOOD3} RELEASE=\"$rel\" sh /srv/deploy/render.sh >/dev/null 2>&1) && sleep 0.5 && "
       "[ \"$(curl -s -m 2 -D - -o /dev/null http://127.0.0.1:8080/ | tr -d '\\r' | sed -n 's/^[Xx]-[Rr]elease: //p')\" = \"$rel\" ] && "
       f"grep -q 'timeout server 20s' {C} && ! grep -q '[$]{{' {C} && [ \"$(curl -s -m 2 http://127.0.0.1:8080/)\" = web ]")
C3B = (base3() + f"; (cd / && {ENV3} {GOOD3} RELEASE= sh /srv/deploy/render.sh >/dev/null 2>&1); r1=$?; "
       f"(cd / && {ENV3} SERVER_TIMEOUT=20s MAXCONN=300 RELEASE=r1 sh /srv/deploy/render.sh >/dev/null 2>&1); r2=$?; sleep 0.3; "
       "[ $r1 != 0 ] && [ $r2 != 0 ] && " + SAME3)
C3C = (base3() + "; printf '    http-response set-header X-Team \"${TEAM_NAME}\"\\n' >> /srv/deploy/haproxy.cfg.tmpl; "
       f"(cd / && {ENV3} {GOOD3} RELEASE=r2 sh /srv/deploy/render.sh >/dev/null 2>&1); r1=$?; cp /var/tmp/.labx/tmpl /srv/deploy/haproxy.cfg.tmpl; "
       f"(cd / && {ENV3} SERVER_TIMEOUT=20x MAXCONN=300 BACKEND_ADDR=127.0.0.1:8001 RELEASE=r3 sh /srv/deploy/render.sh >/dev/null 2>&1); r2=$?; sleep 0.3; "
       "[ $r1 != 0 ] && [ $r2 != 0 ] && " + SAME3)
SOL3 = '''cat /srv/deploy/incident.txt /srv/deploy/render.sh
cat > /srv/deploy/render.sh <<'EOF'
#!/bin/sh
set -e
T=/srv/deploy/haproxy.cfg.tmpl
OUT=/srv/haproxy/haproxy.cfg
python3 - "$T" "$OUT.new" <<'PY'
import os, re, sys
t = open(sys.argv[1]).read()
pat = re.compile(r'\\$\\{([A-Za-z_][A-Za-z0-9_]*)\\}')
miss = sorted({n for n in pat.findall(t) if not os.environ.get(n)})
if miss:
    sys.exit('비었거나 없는 변수: ' + ' '.join(miss))
open(sys.argv[2], 'w').write(pat.sub(lambda m: os.environ[m.group(1)], t))
PY
haproxy -c -q -f "$OUT.new" || { echo "설정 검사 실패, 바꾸지 않음" >&2; rm -f "$OUT.new"; exit 1; }
mv "$OUT.new" "$OUT"
/srv/deploy/reload.sh
EOF
SERVER_TIMEOUT=30s MAXCONN=500 BACKEND_ADDR=127.0.0.1:8001 RELEASE='web/2.4.0&hotfix' sh /srv/deploy/render.sh; curl -si http://127.0.0.1:8080/ | grep -i x-release
RELEASE= sh /srv/deploy/render.sh; echo "rc=$?"

# sed 로 값을 끼우면 값 속 / 는 명령을 깨뜨리고 & 는 찾은 글자로 바뀐다. 빈 값은 아무 경고 없이 빈칸이 된다. 렌더링은 "모든 변수가 채워졌는가" 를 먼저 확인한다
# 새 설정은 임시 파일에 쓰고 haproxy -c 로 검사한 뒤 mv 로 한 번에 바꾼다. 검사에 떨어지면 돌고 있는 설정·프로세스는 그대로 둔다'''

# ---------------------------------------------------------------- 4. 남은 배포 잠금
DEPLOY4 = '''#!/bin/sh
# 사용: deploy.sh 버전 — 배포는 한 번에 하나만 돈다(잠금 파일에 배포 중인 프로세스 번호를 적는다)
set -e
LOCK=/srv/deploy/deploy.lock
if [ -e $LOCK ]; then
  echo "다른 배포가 진행 중입니다(PID $(cat $LOCK)). 끝나면 다시 시도하세요." >&2
  exit 1
fi
echo $$ > $LOCK
/srv/deploy/steps.sh "$1"
rm -f $LOCK
'''
STEPS4 = '''#!/bin/sh
# 사용: steps.sh 버전 — 실제 배포 단계(느림). STEP_SLEEP(초), STEP_FAIL=1 이면 실패한다
echo "begin $1" >> /srv/deploy/steps.log
sleep "${STEP_SLEEP:-1}"
[ "${STEP_FAIL:-0}" = 1 ] && { echo "fail $1" >> /srv/deploy/steps.log; exit 1; }
echo "done $1" >> /srv/deploy/steps.log
'''
BASE4 = ("mkdir -p /srv/deploy /var/tmp/.lab4; " + put('/var/tmp/.lab4/steps.sh', STEPS4) + "; cp /var/tmp/.lab4/steps.sh /srv/deploy/steps.sh; chmod +x /srv/deploy/steps.sh; "
         "pkill -f '^sh /srv/deploy/deploy.sh'; rm -f /srv/deploy/deploy.lock; : > /srv/deploy/steps.log; "
         "sh -c 'exit 0' & dead=$!; wait $dead; echo $dead > /srv/deploy/deploy.lock; ")
S4 = (KILL + "; rm -rf /srv/deploy /var/tmp/.lab4; " + BASE4 + put('/srv/deploy/deploy.sh', DEPLOY4) + "; chmod +x /srv/deploy/deploy.sh; "
      "printf 'begin v5.1.0\\n' > /srv/deploy/steps.log; "
      + put('/srv/deploy/incident.txt', '어젯밤 v5.1.0 배포 도중 러너가 재시작되어 배포가 끊겼습니다.\n'
            '그 뒤로 모든 배포가 "다른 배포가 진행 중입니다" 로 바로 실패합니다.\n'))
def d4(envs, ver):
    return f"(cd / && {envs} sh /srv/deploy/deploy.sh {ver} >/dev/null 2>&1)"


C4A = BASE4 + d4('STEP_SLEEP=0.2', 's$$') + " && grep -qx \"done s$$\" /srv/deploy/steps.log"
C4B = (BASE4 + "rm -f /srv/deploy/deploy.lock; "
       "(" + d4('STEP_SLEEP=2', 'a$$') + "; echo $? > /var/tmp/.lab4/rca) & pa=$!; sleep 0.5; "
       "s=$(date +%s%N); " + d4('STEP_SLEEP=0.1', 'b$$') + "; rb=$?; e=$(date +%s%N); wait $pa; "
       "[ $rb != 0 ] && [ $(( (e - s) / 1000000 )) -lt 1200 ] && [ \"$(cat /var/tmp/.lab4/rca)\" = 0 ] && grep -qx \"done a$$\" /srv/deploy/steps.log && ! grep -q \"b$$\" /srv/deploy/steps.log")
C4C = (BASE4 + "rm -f /srv/deploy/deploy.lock; "
       "STEP_SLEEP=3 setsid sh /srv/deploy/deploy.sh k$$ >/dev/null 2>&1 & pk=$!; sleep 0.6; kill -TERM -$pk 2>/dev/null; wait $pk 2>/dev/null; sleep 0.2; "
       + d4('STEP_SLEEP=0.1', 'c$$') + " && grep -qx \"done c$$\" /srv/deploy/steps.log && ! grep -qx \"done k$$\" /srv/deploy/steps.log && "
       "! " + d4('STEP_FAIL=1 STEP_SLEEP=0.1', 'f$$') + " && " + d4('STEP_SLEEP=0.1', 'g$$') + " && grep -qx \"done g$$\" /srv/deploy/steps.log")
SOL4 = '''cat /srv/deploy/incident.txt; cat /srv/deploy/deploy.lock; ps -p "$(cat /srv/deploy/deploy.lock)" || echo "그 프로세스는 없다"
cat > /srv/deploy/deploy.sh <<'EOF'
#!/bin/sh
# 사용: deploy.sh 버전
set -e
LOCK=/srv/deploy/deploy.lock
take() { (set -C; echo $$ > "$LOCK") 2>/dev/null; }    # 파일이 없을 때만 만든다(동시에 둘이 만들지 못함)
if ! take; then
  old=$(cat "$LOCK" 2>/dev/null || true)
  if [ -n "$old" ] && kill -0 "$old" 2>/dev/null; then
    echo "다른 배포가 진행 중입니다(PID $old)" >&2; exit 1
  fi
  echo "남은 잠금(PID $old, 이미 없음)을 치웁니다" >&2
  rm -f "$LOCK"
  take || { echo "다른 배포가 먼저 잠갔습니다" >&2; exit 1; }
fi
trap 'rm -f "$LOCK"' EXIT
trap 'exit 143' INT TERM
/srv/deploy/steps.sh "$1"
EOF
sh /srv/deploy/deploy.sh v5.1.0; cat /srv/deploy/steps.log; ls /srv/deploy/deploy.lock 2>/dev/null || echo "잠금 풀림"

# 잠금 파일이 "있다" 는 것만으로는 배포 중이라는 뜻이 아니다. 적힌 프로세스가 살아 있는지(kill -0) 확인하고, 없으면 남은 잠금으로 보고 치운다
# 실패·신호로 끝나도 풀리게 trap 을 건다(SIGKILL 은 못 막으니 남은 잠금 확인은 그대로 둔다). flock -n 은 프로세스가 죽으면 커널이 잠금을 풀어 줘서 이 문제가 없다'''

# ---------------------------------------------------------------- 5. 결과물로 되돌리기
GEN5 = r'''
import hashlib, io, os, random, shutil, subprocess, sys, tarfile, time
r = random.SystemRandom(); mode = sys.argv[1]
for d in ('/srv/src', '/srv/artifacts', '/srv/app'):
    shutil.rmtree(d, ignore_errors=True)
os.makedirs('/srv/artifacts'); os.makedirs('/srv/app/releases')
def tgz(files):
    b = io.BytesIO()
    with tarfile.open(fileobj=b, mode='w:gz') as t:
        for n, c in files.items():
            data = c.encode(); i = tarfile.TarInfo(n); i.size = len(data); i.mtime = 1765000000; t.addfile(i, io.BytesIO(data))
    return b.getvalue()
def content(build, ver):
    return {'index.html': '<h1>shop %s (build %d)</h1>\n' % (ver, build), 'app.conf': 'version=%s\nbuild=%d\npool=%d\n' % (ver, build, r.randint(5, 40))}
b0 = r.randint(110, 130); builds = []
for k in range(6):
    b0 += r.randint(1, 3); builds.append((b0, '3.%d.%d' % (4 + k // 3, k % 3)))
log = []; sums = {}
for i, (b, v) in enumerate(builds):
    data = tgz(content(b, v)); p = '/srv/artifacts/app-%d.tar.gz' % b
    open(p, 'wb').write(data); sums[b] = hashlib.sha256(data).hexdigest()
# 배포 기록: 0,1,2 배포, 3 은 헬스체크 실패, 4 배포(지금), 5 는 만들었지만 배포 안 함
ts = lambda k: '2026-12-%02d %02d:%02d' % (10 + k, r.randint(9, 17), r.choice([0, 15, 30, 45]))
for k in (0, 1, 2, 3, 4):
    b, v = builds[k]
    kind = 'deploy-failed' if k == 3 else 'deploy'
    log.append('%s %s build=%d version=%s artifact=/srv/artifacts/app-%d.tar.gz sha256=%s' % (ts(k), kind, b, v, b, sums[b]))
open('/srv/deploy/deployed.log', 'w').write('\n'.join(log) + '\n')
cur, prev = builds[4][0], builds[2][0]
d = '/srv/app/releases/%d' % cur; os.makedirs(d)
with tarfile.open('/srv/artifacts/app-%d.tar.gz' % cur) as t: t.extractall(d)
os.symlink('releases/%d' % cur, '/srv/app/current')
with tarfile.open('/srv/artifacts/app-%d.tar.gz' % prev) as t:
    want = hashlib.sha256(t.extractfile('index.html').read()).hexdigest()
open('/var/tmp/.lab5/want', 'w').write('%d %s\n' % (prev, want))
if mode == 'tamper':
    open('/srv/artifacts/app-%d.tar.gz' % prev, 'wb').write(tgz({'index.html': '<h1>tampered</h1>\n', 'app.conf': 'x=1\n'}))
# 소스 저장소(롤백 때 건드리면 안 된다)
os.makedirs('/srv/src')
run = lambda *a: subprocess.run(a, cwd='/srv/src', check=True, capture_output=True)
run('git', 'init', '-q', '-b', 'main', '.')
for b, v in builds:
    open('/srv/src/VERSION', 'w').write(v + '\n'); open('/srv/src/build.sh', 'w').write(BUILD)
    run('git', 'add', '-A'); run('git', '-c', 'user.email=ci@example.com', '-c', 'user.name=CI', 'commit', '-qm', 'release %s' % v)
open('/srv/ci_build.log', 'w').write('')
'''
BUILD5 = '''#!/bin/sh
# 소스에서 결과물을 새로 만든다(의존성은 그때그때 최신, 빌드 시각이 들어간다)
set -e
cd /srv/src
n=$(( $(ls /srv/artifacts | sed 's/[^0-9]//g' | sort -n | tail -1) + 1 ))
t=$(mktemp -d)
printf '<h1>shop %s (build %d, rebuilt %s)</h1>\\n' "$(cat VERSION)" "$n" "$(date +%T)" > $t/index.html
printf 'version=%s\\nbuild=%d\\npool=%d\\n' "$(cat VERSION)" "$n" "$(od -An -tu1 -N1 /dev/urandom | tr -d ' ')" > $t/app.conf
tar -czf /srv/artifacts/app-$n.tar.gz -C $t .
echo "build $n $(date +%T)" >> /srv/ci_build.log
echo /srv/artifacts/app-$n.tar.gz
'''
ROLLBACK5 = '''#!/bin/sh
# 사용: rollback.sh — 바로 전에 배포했던 버전으로 되돌린다
set -e
cd /srv/src
git -c user.email=ci@example.com -c user.name=CI revert --no-edit HEAD >/dev/null
art=$(sh build.sh)
n=$(basename "$art" .tar.gz | sed 's/app-//')
mkdir -p /srv/app/releases/$n
tar -xzf "$art" -C /srv/app/releases/$n
ln -sfn releases/$n /srv/app/current
echo "rolled back (build $n)"
'''
GEN5_FULL = GEN5.replace("open('/srv/src/build.sh', 'w').write(BUILD)", "open('/srv/src/build.sh', 'w').write(open('/var/tmp/.lab5/build.sh').read())")


def prep5(mode):
    return ("mkdir -p /srv/deploy /var/tmp/.lab5; " + put('/var/tmp/.lab5/build.sh', BUILD5) + "; " + put('/var/tmp/.lab5/gen.py', GEN5_FULL)
            + f"; python3 /var/tmp/.lab5/gen.py {mode} && git -C /srv/src rev-parse HEAD > /var/tmp/.lab5/head && readlink /srv/app/current > /var/tmp/.lab5/cur; ")


S5 = (KILL + "; rm -rf /srv/deploy /var/tmp/.lab5; " + prep5('ok') + put('/srv/deploy/rollback.sh', ROLLBACK5) + "; chmod +x /srv/deploy/rollback.sh")
UNTOUCHED = ("[ \"$(git -C /srv/src rev-parse HEAD)\" = \"$(cat /var/tmp/.lab5/head)\" ] && [ -z \"$(git -C /srv/src status --porcelain)\" ] && [ ! -s /srv/ci_build.log ]")
C5A = (prep5('ok') + "(cd / && sh /srv/deploy/rollback.sh >/dev/null 2>&1) && read b h < /var/tmp/.lab5/want && [ -L /srv/app/current ] && "
       "[ \"$(readlink -f /srv/app/current)\" = /srv/app/releases/$b ] && [ \"$(sha256sum < /srv/app/current/index.html | cut -d' ' -f1)\" = \"$h\" ] && " + UNTOUCHED)
C5B = (prep5('tamper') + "! (cd / && sh /srv/deploy/rollback.sh >/dev/null 2>&1) && [ \"$(readlink /srv/app/current)\" = \"$(cat /var/tmp/.lab5/cur)\" ] && "
       "[ -f /srv/app/current/index.html ] && " + UNTOUCHED)
SOL5 = '''cat /srv/deploy/rollback.sh; cat /srv/deploy/deployed.log; ls /srv/artifacts; readlink /srv/app/current
cat > /srv/deploy/rollback.sh <<'EOF'
#!/bin/sh
# 사용: rollback.sh — 배포 기록에서 바로 전에 배포했던 결과물을 그대로 되살린다(소스·빌드는 건드리지 않는다)
set -eu
line=$(grep ' deploy build=' /srv/deploy/deployed.log | tail -n 2 | head -n 1)
b=$(echo "$line" | sed 's/.* build=\\([0-9]*\\).*/\\1/')
art=$(echo "$line" | sed 's/.* artifact=\\([^ ]*\\).*/\\1/')
sum=$(echo "$line" | sed 's/.* sha256=\\([0-9a-f]*\\).*/\\1/')
echo "$sum  $art" | sha256sum -c --quiet - || { echo "체크섬이 배포 때와 다름: $art" >&2; exit 1; }
d=/srv/app/releases/$b
rm -rf "$d.tmp"; mkdir -p "$d.tmp"; tar -xzf "$art" -C "$d.tmp"
rm -rf "$d"; mv "$d.tmp" "$d"
ln -sfn "releases/$b" /srv/app/current.tmp && mv -T /srv/app/current.tmp /srv/app/current
echo "rolled back to build $b"
EOF
sh /srv/deploy/rollback.sh; readlink /srv/app/current; cat /srv/app/current/index.html

# 소스를 되돌려 다시 빌드하면 의존성·빌드 시각이 달라진 "새" 결과물이 나온다. 롤백은 검증해서 배포했던 그 결과물을 그대로 다시 쓰는 일이다
# 기록은 배포에 성공한 것(deploy)만 보고, 만들었지만 배포하지 않았거나 실패한 결과물은 건너뛴다. 꺼내기 전에 체크섬을 맞춰 본다'''

b = SetBuilder(1479, '배포 장애 손연습 3: 너무 빨리 통과한 헬스체크, 옛 버전을 깨는 마이그레이션, 빈 값으로 렌더링된 설정, 남은 배포 잠금, 소스를 되돌린 롤백',
               '배포 단계가 스스로 만든 장애를 진짜 HAProxy·sqlite·셸 스크립트로 고쳐 봅니다. liveness 대신 readiness 로 전환 시점을 정하고, 열 이름 바꾸기를 확장/축소 마이그레이션으로 나누고, '
               '설정 템플릿이 빈 값·특수 문자에 무너지지 않게 검사한 뒤 바꾸고, 끊긴 배포가 남긴 잠금을 알아보고, 소스가 아닌 배포했던 결과물로 되돌립니다.',
               'linux', '배포 파이프라인', 158, 143, '🧯',
               [{"title": "Kubernetes: liveness, readiness, startup probe", "url": "https://kubernetes.io/docs/concepts/configuration/liveness-readiness-startup-probes/"},
                {"title": "Martin Fowler: ParallelChange(확장과 축소)", "url": "https://martinfowler.com/bliki/ParallelChange.html"},
                {"title": "HAProxy 2.4 관리 가이드: 설정 검사(-c)와 다시 읽기(-sf)", "url": "https://docs.haproxy.org/2.4/management.html"},
                {"title": "SQLite: ALTER TABLE", "url": "https://www.sqlite.org/lang_altertable.html"},
                {"title": "POSIX sh: set -C(noclobber)와 trap", "url": "https://pubs.opengroup.org/onlinepubs/9699919799/utilities/V3_chap02.html"}], 1479)
b.use_case = '배포 직후의 503, 마이그레이션으로 깨진 옛 버전, 빈 설정값, 막힌 배포, 엉뚱한 롤백처럼 파이프라인이 만든 사고를 원인부터 고칠 수 있어요.'

# 1
b.nt('배포 뒤 헬스체크가 너무 빨리 통과한다',
     '`/srv/deploy/incident.txt` 를 읽어 보세요. 손님 요청은 HAProxy(`127.0.0.1:8080`)를 거쳐 blue(8001, 옛 버전) 또는 green(8002) 으로 갑니다. '
     '배포 스크립트 `/srv/deploy/deploy.sh 버전` 은 green 자리에 새 버전을 띄우고(`start.sh`), 확인되면 손님을 green 으로 돌리고(`switch.sh`) blue 를 멈춥니다.\n\n'
     '앱에는 두 확인 주소가 있습니다. `/live` 는 프로세스가 살아 있으면 200, `/ready` 는 준비(캐시 적재)가 끝나야 200 입니다. `deploy.sh` 를 고쳐 다음을 지키게 하세요.\n\n'
     '- 배포하는 동안 손님 요청이 한 번도 실패(200 이 아닌 응답)하지 않는다\n'
     '- 새 버전이 **8초 안에** 준비되지 않으면 손님을 돌리지 않고, 띄운 새 버전을 멈추고, 종료 코드 1 로 끝낸다(손님은 blue 에 그대로)\n\n'
     '`start.sh`·`stop.sh`·`switch.sh` 는 고치지 마세요. 채점은 준비 시간이 다른 새 버전으로 배포하면서 손님 요청을 계속 보냅니다.',
     '`curl -s -o /dev/null -w "%{http_code}\\n" http://127.0.0.1:8002/live` 와 `/ready` 를 새 버전이 막 떴을 때 함께 찍어 보세요. 기다리는 반복문에는 횟수 제한을 둡니다.',
     SOL1, S1,
     [chk('배포하는 동안 손님 요청이 모두 성공하고, 끝나면 새 버전으로 간다', C1A),
      chk('준비되지 않는 새 버전은 8초 안에 포기하고 손님을 blue 에 둔다', C1B)])

# 2
b.nt('마이그레이션이 먼저 돌아 옛 버전이 깨졌다',
     '`/srv/deploy/incident.txt` 를 읽어 보세요. 옛 버전(blue)은 `orders.addr` 열을, 새 버전은 `orders.address` 열을 읽습니다(DB 는 sqlite 파일 `/srv/db/app.db`). '
     '`deploy.sh` 는 새 버전을 띄우기 전에 `/srv/db/migrations/0042_rename_addr.sql`(열 이름 바꾸기)을 적용해, 전환 전까지 옛 버전이 500 을 냈고 되돌릴 수도 없었습니다.\n\n'
     '열 이름 바꾸기를 두 파일로 나누고 배포 순서를 고치세요.\n\n'
     '- `/srv/db/migrations/0042_expand.sql`: 적용한 뒤 `addr` 와 `address` 를 **둘 다** 읽을 수 있고 값이 같다\n'
     '- `/srv/db/migrations/0043_contract.sql`: 확장 뒤에 적용하면 `addr` 열이 사라지고 `address` 값은 그대로다\n'
     '- `deploy.sh` 는 확장만 적용하고 새 버전으로 전환한다. 배포하는 동안 손님 요청이 한 번도 실패하지 않고, 배포가 끝나도 `addr` 열이 남아 있어 blue 로 되돌릴 수 있다\n\n'
     'SQL 파일은 `/srv/deploy/migrate.sh 파일` 로 적용합니다(sqlite 3.37: `ALTER TABLE ... ADD COLUMN`, `DROP COLUMN` 을 씁니다). 채점은 DB 를 처음 상태로 새로 만들어 확인합니다.',
     '열을 더하는 변경은 옛 버전이 모릅니다(그래서 안전합니다). 옛 버전이 쓰는 열을 지우거나 이름을 바꾸는 일은, 옛 버전으로 돌아갈 일이 없어진 다음으로 미룹니다.',
     SOL2, S2,
     [chk('확장을 적용하면 두 열을 모두 읽을 수 있고 값이 같다', C2A),
      chk('배포하는 동안 손님 요청이 모두 성공하고, 끝나도 옛 열이 남는다', C2B),
      chk('확장 뒤 축소를 적용하면 옛 열만 사라진다', C2C)])

# 3
b.nt('설정 템플릿 렌더링이 실패했는데 빈 값이 배포됐다',
     '`/srv/deploy/incident.txt` 를 읽어 보세요. `/srv/deploy/render.sh` 는 환경 변수로 템플릿 `/srv/deploy/haproxy.cfg.tmpl` 의 `${이름}` 자리를 채워 `/srv/haproxy/haproxy.cfg` 에 쓰고 '
     '`/srv/deploy/reload.sh` 로 HAProxy 를 다시 읽힙니다. `render.sh` 를 고쳐 다음을 지키게 하세요.\n\n'
     '- 템플릿에 있는 `${이름}` 이 **하나라도** 없거나 빈 값이면, 설정 파일을 건드리지 않고 다시 읽히지도 않고 종료 코드 0 이 아닌 값으로 끝낸다(템플릿에 변수가 늘어나도 그대로 지켜져야 한다)\n'
     '- 값은 적힌 그대로 들어간다(`RELEASE=web/2.4.1&hotfix|r3` 처럼 `/`·`&`·`|` 가 있어도)\n'
     '- 채운 설정이 `haproxy -c` 검사에 떨어지면 역시 아무것도 바꾸지 않고 실패로 끝낸다\n'
     '- 모두 통과하면 설정을 바꾸고 다시 읽혀, 응답 머리글 `X-Release` 가 새 값이 된다\n\n'
     '`reload.sh` 는 고치지 마세요. 채점은 `env -i` 로 깨끗한 환경을 만든 뒤 변수만 넣어 `sh /srv/deploy/render.sh` 를 돌립니다.',
     'sed 의 바꿀 글자 안에서 `&` 와 `/` 가 무슨 뜻인지 생각해 보세요. 변수 이름은 템플릿에서 `${...}` 를 찾아 얻을 수 있습니다(파이썬 `re`, `os.environ`). 새 설정은 임시 파일에 쓴 뒤 `haproxy -c -f 임시파일` 로 먼저 검사합니다.',
     SOL3, S3,
     [chk('특수 문자가 든 값도 그대로 들어가 새 설정이 적용된다', C3A),
      chk('빈 값이나 없는 변수가 있으면 아무것도 바꾸지 않는다', C3B),
      chk('템플릿에 늘어난 변수와 검사에 떨어지는 값도 막는다', C3C)])

# 4
b.nt('끊긴 배포가 남긴 잠금 파일이 다음 배포를 막는다',
     '`/srv/deploy/incident.txt` 를 읽어 보세요. `deploy.sh` 는 잠금 파일 `/srv/deploy/deploy.lock` 에 자기 프로세스 번호를 적고 배포 단계(`steps.sh`)를 돈 뒤 잠금을 지웁니다. '
     '배포가 중간에 끊기자 잠금이 남아 그 뒤 배포가 모두 막혔습니다.\n\n'
     '`deploy.sh` 를 고쳐 다음을 지키게 하세요.\n\n'
     '- 잠금 파일이 있어도 적힌 프로세스가 이미 없으면(남은 잠금) 배포를 이어서 한다\n'
     '- 다른 배포가 **정말 돌고 있으면** 기다리지 말고 바로 종료 코드 1 로 끝내고, 돌던 배포는 방해하지 않는다\n'
     '- 배포 단계가 실패하거나 배포가 TERM 신호로 중단돼도 다음 배포가 막히지 않는다. 단계가 실패하면 종료 코드도 0 이 아니다\n\n'
     '`steps.sh` 는 고치지 마세요. 채점은 남은 잠금, 동시 배포, 중단·실패 뒤의 배포를 차례로 돌려 봅니다.',
     '프로세스가 살아 있는지는 `kill -0 PID` 의 종료 코드로 압니다(신호를 실제로 보내지 않습니다). 스크립트가 어떻게 끝나든 정리하려면 `trap` 을 씁니다.',
     SOL4, S4,
     [chk('남은 잠금이 있어도 배포가 진행된다', C4A),
      chk('진짜 배포 중이면 바로 실패하고 돌던 배포는 끝까지 간다', C4B),
      chk('중단·실패한 배포 뒤에도 다음 배포가 막히지 않는다', C4C)])

# 5
b.nt('롤백 스크립트가 결과물이 아니라 소스를 되돌린다',
     '`/srv/deploy/rollback.sh` 는 소스 저장소(`/srv/src`)에서 `git revert` 를 하고 다시 빌드해 배포합니다. 그래서 롤백할 때마다 시간이 오래 걸리고, 의존성·빌드 시각이 다른 **처음 보는 결과물**이 배포됩니다.\n\n'
     '`rollback.sh` 를 다시 만드세요.\n\n'
     '- 배포 기록 `/srv/deploy/deployed.log` 에서 **지금 것 바로 전에 배포에 성공한** 결과물을 찾는다(`deploy` 줄만 배포 성공이다)\n'
     '- 기록된 `sha256` 과 결과물 파일의 체크섬이 다르면 아무것도 바꾸지 않고 실패로 끝낸다\n'
     '- 결과물(tar.gz, 안에 `index.html` 등이 바로 들어 있음)을 `/srv/app/releases/<빌드번호>` 에 풀고, `/srv/app/current` 링크를 그 폴더로 바꾼다(지금은 그 폴더가 없다)\n'
     '- 소스 저장소와 빌드는 건드리지 않는다(커밋을 만들지 않고 `build.sh` 를 돌리지 않는다)\n\n'
     '채점은 새 기록과 결과물을 만들어 `sh /srv/deploy/rollback.sh` 를 돌립니다.',
     '`/srv/artifacts` 에는 배포하지 않은 더 새 결과물도 있고, 기록에는 `deploy-failed` 줄도 있습니다. 체크섬은 `echo "해시  파일" | sha256sum -c -` 로 맞춰 볼 수 있습니다.',
     SOL5, S5,
     [chk('바로 전에 배포한 결과물을 그대로 되살리고 소스는 건드리지 않는다', C5A),
      chk('결과물이 배포 때와 다르면 아무것도 바꾸지 않는다', C5B)])

b.choice('liveness 확인에 DB 연결을 넣으면',
         '앱의 `/live` 가 "DB 에 쿼리가 되면 200" 을 돌려주도록 바뀌었고, 오케스트레이터는 `/live` 가 세 번 실패하면 앱을 다시 띄웁니다. DB 가 2분 동안 멈췄을 때 일어날 일로 가장 알맞은 것은?',
         'liveness 실패에 대한 대응은 "다시 띄우기" 입니다. 다시 띄워서 DB 가 살아나는지 생각해 보세요.',
         ['멀쩡한 앱 인스턴스가 모두 재시작을 되풀이해 DB 가 돌아와도 한동안 서비스가 없다',
          'DB 가 멈춘 동안 앱 인스턴스가 손님 목록에서만 빠졌다가 DB 가 돌아오면 바로 복귀한다',
          'DB 가 멈춘 동안 오케스트레이터가 새 버전 배포를 막아 롤백이 일어나지 않게 지켜 준다',
          'DB 오류는 앱 안에서 500 으로만 보이므로 /live 결과와 재시작에는 아무 영향이 없다'], 0,
         'liveness 는 "이 프로세스를 다시 띄우면 나아지는가" 를 묻습니다. 바깥 의존성(DB)이 멈췄을 때 실패하게 만들면, 다시 띄워도 낫지 않는 문제로 모든 인스턴스가 함께 재시작을 되풀이하고 '
         'DB 가 돌아온 뒤에도 기동·준비 시간만큼 서비스가 비어 있습니다. 손님 목록에서만 잠시 빼는 일은 readiness 가 하는 일입니다. liveness 는 프로세스 자신의 상태(멈춤·교착)만 보게 하고, '
         '의존성 문제는 readiness 나 앱 안의 오류 처리로 다룹니다.')

b.fill('잠금에 적힌 프로세스가 살아 있는지 보기',
       '잠금 파일에 적힌 PID 의 프로세스가 아직 있는지, 신호를 실제로 보내지 않고 확인하려 합니다. 빈칸에 들어갈 것은?',
       '신호 번호 가운데 "보내지 않고 권한과 존재만 확인" 하는 특별한 번호가 있습니다.',
       'old=$(cat /srv/deploy/deploy.lock)\nif kill {0} "$old" 2>/dev/null; then echo "배포 중"; else echo "남은 잠금"; fi',
       ['-0', '-9', '-HUP', '-STOP'], [0],
       '`kill -0 PID` 는 신호를 보내지 않고, 그 프로세스가 있고 신호를 보낼 권한이 있으면 종료 코드 0 을 돌려줍니다. 그래서 잠금이 살아 있는지 확인하는 데 씁니다. '
       '`-9`(KILL)는 그 프로세스를 바로 죽이고, `-HUP` 은 설정 다시 읽기나 종료를, `-STOP` 은 멈춤을 일으키니 확인용으로 쓰면 안 됩니다. '
       'PID 는 다시 쓰일 수 있어 아주 드물게 다른 프로세스를 "살아 있다" 고 볼 수 있습니다. 그래서 커널이 잠금을 관리하는 `flock` 이 더 튼튼합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''cat /srv/deploy/incident.txt

# /live 는 떴다는 뜻일 뿐이다. 손님을 받아도 되는지는 /ready 로 묻는다.
# 0.2초씩 40번이면 8초다. 그때까지 안 되면 새 버전만 내리고 끝낸다
```edit /srv/deploy/deploy.sh
 /srv/deploy/start.sh 8002 "$V"
-until curl -sf -o /dev/null http://127.0.0.1:8002/live; do sleep 0.2; done
+i=0
+until curl -sf -o /dev/null http://127.0.0.1:8002/ready; do
+  i=$((i + 1))
+  if [ $i -ge 40 ]; then
+    echo "8초 안에 준비되지 않아 전환하지 않습니다" >&2
+    /srv/deploy/stop.sh 8002
+    exit 1
+  fi
+  sleep 0.2
+done
 /srv/deploy/switch.sh green
```

sh /srv/deploy/deploy.sh v1.9.1; echo "rc=$?"; curl -s http://127.0.0.1:8080/

# liveness(/live)는 "살아 있나, 다시 띄워야 하나", readiness(/ready)는 "손님을 받아도 되나" 를 묻는다. 트래픽 전환은 readiness 로 정한다
# 기다림에는 끝이 있어야 한다. 시간 안에 준비되지 않으면 전환하지 않고 새 것을 내려, 손님은 옛 버전에 그대로 둔다''',
    2: '''cat /srv/deploy/incident.txt

# 확장: 새 열을 더하고 값을 채운다. 옛 버전과 새 버전이 함께 돌 수 있다
cd /srv/db/migrations
cat > 0042_expand.sql <<'EOF'
ALTER TABLE orders ADD COLUMN address TEXT;
UPDATE orders SET address = addr;
EOF

# 축소: 옛 버전으로 돌아갈 일이 없어진 뒤에 옛 열을 지운다
cat > 0043_contract.sql <<'EOF'
ALTER TABLE orders DROP COLUMN addr;
EOF
rm 0042_rename_addr.sql

```edit /srv/deploy/deploy.sh
 V=$1
-/srv/deploy/migrate.sh /srv/db/migrations/0042_rename_addr.sql
+/srv/deploy/migrate.sh /srv/db/migrations/0042_expand.sql
 /srv/deploy/start.sh 8002 "$V" address
```

sh /srv/deploy/deploy.sh v2; curl -s http://127.0.0.1:8080/

# 앱은 링크·map 하나로 되돌릴 수 있어도 스키마는 함께 되돌아가지 않는다. 옛 버전이 쓰는 것을 지우는 변경(이름 바꾸기·삭제)은 배포와 같은 날 하지 않는다
# 확장과 축소 사이에는 두 버전이 함께 쓴다. 새 버전이 address 에만 쓰면 옛 버전이 못 보니, 실제로는 두 열에 함께 쓰거나 트리거로 맞춘다''',
    4: '''# 적힌 프로세스는 이미 없는데 잠금 파일만 남아 있다
cat /srv/deploy/incident.txt
ps -p $(cat /srv/deploy/deploy.lock)

# 파일이 있느냐로 판단하지 말고 kill -0 으로 적힌 프로세스가 살아 있는지 묻는다(신호는 보내지 않는다).
# trap ... EXIT 은 실패로 끝나도 돌고, TERM 을 exit 로 바꿔 두면 중단돼도 돈다
```edit /srv/deploy/deploy.sh
 LOCK=/srv/deploy/deploy.lock
-if [ -e $LOCK ]; then
+if [ -s $LOCK ] && kill -0 $(cat $LOCK) 2>/dev/null; then
   echo "다른 배포가 진행 중입니다(PID $(cat $LOCK)). 끝나면 다시 시도하세요." >&2
   exit 1
 fi
 echo $$ > $LOCK
+trap 'rm -f $LOCK' EXIT
+trap 'exit 143' TERM
 /srv/deploy/steps.sh "$1"
-rm -f $LOCK
```

sh /srv/deploy/deploy.sh v5.1.0; echo "rc=$?"; ls /srv/deploy/

# 잠금 파일이 "있다" 는 것만으로는 배포 중이라는 뜻이 아니다. SIGKILL 은 trap 으로도 못 막으니, 적힌 프로세스가 살아 있는지도 함께 봐야 한다
# 확인하고 적는 사이에 똑같은 순간에 시작한 배포가 끼어들 수는 있다. 그 틈까지 막으려면 flock -n 을 쓴다. 프로세스가 죽으면 커널이 잠금을 풀어 준다'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    3: dict(file='/srv/deploy/render.sh', runs=["SERVER_TIMEOUT=30s MAXCONN=500 BACKEND_ADDR=127.0.0.1:8001 RELEASE='web/2.4.0&hotfix' sh /srv/deploy/render.sh; curl -si http://127.0.0.1:8080/ | grep -i x-release", 'SERVER_TIMEOUT=30s MAXCONN=500 BACKEND_ADDR=127.0.0.1:8001 RELEASE= sh /srv/deploy/render.sh; echo "rc=$?"'], desc=[('`/srv/deploy/render.sh` 는 환경 변수로', '지금까지 쓰던 `/srv/deploy/render.sh` 는 환경 변수로'), ('`render.sh` 를 고쳐 다음을 지키게 하세요.', '새로 쓰던 `render.sh` 를 마저 채워 다음을 지키게 하세요.')], end='sed 로 값을 끼우면 값 속 / 는 명령을 깨뜨리고 & 는 찾은 글자로 바뀐다. 빈 값은 아무 경고 없이 빈칸이 된다', code=r'''
#!/bin/sh
set -e                                   # 한 명령이라도 실패하면 그 자리에서 실패로 끝난다
export OUT=/srv/haproxy/haproxy.cfg

# 템플릿을 채워 $OUT.new 에 쓴다. 돌고 있는 설정은 아직 건드리지 않는다
python3 - <<'PY'
import os, re, sys
text = open('/srv/deploy/haproxy.cfg.tmpl').read()
names = set(re.findall(r'\$\{(\w+)\}', text))      # 템플릿에 나온 ${이름} 의 이름들

#[ names 가운데 환경 변수가 없거나 빈 것이 하나라도 있으면 sys.exit('까닭') 으로 끝낸다 (os.environ.get(이름))
#> sys.exit 에 글을 주면 그 글을 찍고 종료 코드 1 로 끝난다. 템플릿에 변수가 늘어도 names 가 따라 늘어난다
for name in names:
    if not os.environ.get(name):
        sys.exit('없거나 빈 변수: ' + name)
#]

#[ names 마다 text 의 ${이름} 을 환경 변수의 값으로 바꾼다 (text.replace)
#> replace 는 글자를 그대로 바꾼다. sed 는 값 속의 / 와 & 를 특별한 글자로 읽는다
for name in names:
    text = text.replace('${' + name + '}', os.environ[name])
#]
open(os.environ['OUT'] + '.new', 'w').write(text)
PY

#[ haproxy -c -f 로 "$OUT.new" 를 검사하고, 통과하면 mv 로 "$OUT" 을 바꾼다
#> 검사에 떨어지면 set -e 가 거기서 끝내므로, 돌고 있는 설정은 그대로 남는다
haproxy -c -f "$OUT.new"
mv "$OUT.new" "$OUT"
#]
/srv/deploy/reload.sh
'''),
    5: dict(file='/srv/deploy/rollback.sh', runs=['cat /srv/deploy/deployed.log; ls /srv/artifacts', 'sh /srv/deploy/rollback.sh; echo "rc=$?"; readlink /srv/app/current; cat /srv/app/current/index.html'], desc=[('`/srv/deploy/rollback.sh` 는 소스 저장소', '지금까지 쓰던 `/srv/deploy/rollback.sh` 는 소스 저장소'), ('`rollback.sh` 를 다시 만드세요.', '새로 쓰던 `rollback.sh` 를 마저 채우세요.')], end='소스를 되돌려 다시 빌드하면 의존성·빌드 시각이 달라진 "새" 결과물이 나온다. 롤백은 검증해서 배포했던 그 결과물을 그대로 다시 쓰는 일이다\n기록은 배포에 성공한 것(deploy)만 보고, 만들었지만 배포하지 않았거나 실패한 결과물은 건너뛴다', code=r'''
#!/bin/sh
# 바로 전에 배포했던 결과물을 그대로 되살린다. 소스와 빌드는 건드리지 않는다
set -e                                   # 한 명령이라도 실패하면 그 자리에서 실패로 끝난다

#[ deployed.log 의 deploy 줄 가운데 끝에서 둘째 줄을 line 에 담는다 (grep, tail, head)
#> 마지막 deploy 줄이 지금 것이다. tail -n 2 로 두 줄을 남기고 그 가운데 첫 줄을 고르면 바로 전 것이다
#| line=
line=$(grep ' deploy ' /srv/deploy/deployed.log | tail -n 2 | head -n 1)
#]

# line 에서 build=, artifact=, sha256= 뒤의 값을 꺼낸다
build=$(echo "$line" | grep -o 'build=[^ ]*' | cut -d= -f2)
art=$(echo "$line" | grep -o 'artifact=[^ ]*' | cut -d= -f2)
sum=$(echo "$line" | grep -o 'sha256=[^ ]*' | cut -d= -f2)

#[ art 파일의 체크섬이 sum 과 같은지 확인한다 ("체크섬  파일" 한 줄을 sha256sum -c - 에 넘긴다. 사이는 공백 두 칸)
#> 다르면 sha256sum 이 실패하고 set -e 가 거기서 끝내므로 아무것도 바뀌지 않는다
echo "$sum  $art" | sha256sum -c -
#]

d=/srv/app/releases/$build
mkdir -p "$d"
#[ art 를 $d 에 풀고, /srv/app/current 링크를 $d 로 바꾼다
#> 다 풀린 다음에 링크를 바꿔야 반쪽 폴더가 손님에게 보이지 않는다. 링크가 이미 있으니 ln 에 -n 을 붙여 링크 자체를 바꾼다
tar -xzf "$art" -C "$d"
ln -sfn "$d" /srv/app/current
#]
echo "빌드 $build 로 되돌림"
'''),
})

if __name__ == '__main__':
    preview(b)
