import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1495: 배포 파이프라인 단원 157(시크릿 관리) 실습 3 — 세트 1488 뒤에 둔다. 실습 5개 + 객관식 1 + 빈칸 1 (실습 71%).
# 근거: 2026-12-18 5차 보강. 단원 157 은 실습 비율 약 45%(110·111 Vault 퀴즈 세트가 크다).
# 샌드박스 linux(etude-linux: curl 7.81, python3 3.10, util-linux setpriv). Vault 는 없으므로 비밀이 "새는 길" 을 진짜 프로세스·파일·HTTP 로 막는다.
# 비교한 세트: 1008(Vault 상태·정책·만료 없는 토큰 찾기·스냅샷), 1050(유출 커밋·훅·.env·인증서), 1222(Secret 풀기·감사 로그·KV 버전·계정 두 개 로테이션),
#   1469(/proc environ·옵션 파일·암호화 설정·HUP 토큰 교체·덤프 가리기, 퀴즈: 남이 읽는 비밀·umask), 1488(태그 속 키·원격 키·원격 주소 토큰·봉투 암호화·키 교체·.gitignore),
#   1220:5(Jenkinsfile --password-stdin 글), 1221:5(set -x 로그)·1221:6(남은 로그에서 토큰 가리기 — 정규식), 1109:5(러너에 남은 로그인 정보),
#   532:8·744:4·1489:5(이미지 ENV·ARG·레이어의 비밀 — docker 샌드박스 각도는 이미 있어 쓰지 않음), 499:5(SA 짧은 수명 토큰 발급), 607:2(토큰 만료 시각 읽기).
# 새 각도(겹치지 않게): curl -v·URL 쿼리·명령줄 인자로 새는 토큰(헤더를 표준 입력으로, 실행 중 /proc/*/cmdline 감시로 채점),
#   CI 가 단계 출력을 실시간으로 가리는 러너(특수 글자·여러 줄 키·base64 꼴, 파이프가 삼키는 종료 코드 — 1221:6 은 남은 로그를 정규식으로),
#   비밀 파일을 다시 쓸 때 잠깐도 남이 못 열게(미리 열어 둔 파일 설명자·inotify 로 엿보는 사용자로 채점, 임시 파일·원자적 교체·실패 때 그대로),
#   짧은 수명 토큰을 캐시하고 exp 로 미리 갱신, 401 이면 한 번만 새로(JWT base64url 패딩), 서비스 계정마다 자기 비밀만 읽게 소유자·그룹 나누기.
# 채점용 서버·감시 프로그램은 /var/tmp/.lab* 에 둔다(위협 모델: 학습자는 root, 신뢰).


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


PREP = "umask 022; rm -rf /srv/ci /srv/app /var/tmp/.lab*; mkdir -p /srv/ci"
CLEAN_ENV = "{'PATH': '/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin', 'HOME': '/root'}"

# ---------------------------------------------------------------- 1. curl 로 토큰 넘기기
SRV1 = r'''
import http.server, json, time, urllib.parse
L = '/var/tmp/.lab1'
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        n = int(self.headers.get('Content-Length') or 0); body = self.rfile.read(n).decode('utf-8', 'replace')
        valid = open(L + '/valid').read().strip(); auth = self.headers.get('Authorization', '')
        ok = urllib.parse.urlsplit(self.path).path == '/api/releases' and auth == 'Bearer ' + valid
        with open(L + '/req.log', 'a') as f:
            f.write(json.dumps({'path': self.path, 'auth': auth, 'body': body, 'ok': ok}) + '\n')
        time.sleep(1.0)
        out = json.dumps({'id': 'rel-%d' % (int(time.time() * 1000) % 100000), 'status': 'created'} if ok else {'error': 'unauthorized'}).encode()
        self.send_response(201 if ok else 401); self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(out))); self.end_headers(); self.wfile.write(out)
http.server.ThreadingHTTPServer(('127.0.0.1', 8099), H).serve_forever()
'''
UP = r'''
import socket, subprocess, time
def up(port, path):
    for i in range(60):
        try:
            socket.create_connection(('127.0.0.1', port), 0.3).close(); return
        except OSError:
            if i == 0:
                subprocess.Popen(['python3', path], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            time.sleep(0.1)
'''
NOTIFY1 = '''#!/bin/sh
# 사용: sh /srv/ci/notify.sh 버전 — 배포가 끝나면 릴리스 API 에 알린다
# 토큰은 CI 가 파일 /run/secrets/release_token 으로 넣어 준다
TOKEN=$(cat /run/secrets/release_token)
curl -v -fsS "http://127.0.0.1:8099/api/releases?token=$TOKEN" -d "version=$1"
'''
CHK1 = UP + r'''
import json, os, random, string, subprocess, sys, threading, urllib.parse
L = '/var/tmp/.lab1'; mode = sys.argv[1]; r = random.SystemRandom()
def bad(m): print(m, file=sys.stderr); sys.exit(1)
up(8099, L + '/srv.py')
tok = 'rls_' + ''.join(r.choice(string.ascii_letters + string.digits) for _ in range(28))
os.makedirs('/run/secrets', exist_ok=True)
open('/run/secrets/release_token', 'w').write(tok + '\n'); os.chmod('/run/secrets/release_token', 0o600)
open(L + '/valid', 'w').write(tok if mode == 'ok' else 'rls_' + 'x' * 28)
open(L + '/req.log', 'w').close()
seen = []; stop = []
def poll():
    me = str(os.getpid())
    while not stop:
        for p in os.listdir('/proc'):
            if p.isdigit() and p != me:
                try:
                    c = open('/proc/%s/cmdline' % p, 'rb').read()
                except OSError:
                    continue
                if tok.encode() in c: seen.append(c.split(b'\0')[0])
        time.sleep(0.01)
t = threading.Thread(target=poll); t.start()
ver = '%d.%d.%d' % (r.randint(1, 9), r.randint(0, 40), r.randint(0, 9))
try:
    q = subprocess.run(['sh', '/srv/ci/notify.sh', ver], cwd='/', capture_output=True, timeout=12, env=''' + CLEAN_ENV + r''')
finally:
    stop.append(1); t.join()
out = q.stdout + q.stderr
if tok.encode() in out: bad('스크립트 출력에 토큰이 보인다')
if seen: bad('실행 중 명령줄 인자에 토큰이 보였다: %s' % sorted(set(x.decode('utf-8', 'replace') for x in seen)))
reqs = [json.loads(l) for l in open(L + '/req.log') if l.strip()]
if any(tok in x['path'] for x in reqs): bad('URL 에 토큰을 실었다')
if mode == 'ok':
    if q.returncode != 0: bad('종료 코드 %d' % q.returncode)
    good = [x for x in reqs if x['ok'] and urllib.parse.parse_qs(x['body']).get('version') == [ver]]
    if len(good) != 1 or len(reqs) != 1: bad('API 가 헤더의 토큰과 버전을 한 번 받지 못했다')
    if b'created' not in q.stdout: bad('API 응답이 표준 출력에 없다')
else:
    if q.returncode == 0: bad('API 가 거절했는데 종료 코드가 0 이다')
'''
S1 = (PREP + "; mkdir -p /var/tmp/.lab1 /run/secrets; " + put('/var/tmp/.lab1/srv.py', SRV1) + "; " + put('/var/tmp/.lab1/chk.py', CHK1)
      + "; T=rls_$(od -An -tx1 -N14 /dev/urandom | tr -d ' \\n'); echo $T > /run/secrets/release_token; chmod 600 /run/secrets/release_token; echo $T > /var/tmp/.lab1/valid; "
      "pkill -x -f 'python3 /var/tmp/.lab1/srv.py' 2>/dev/null; : > /var/tmp/.lab1/req.log; "
      "(setsid python3 /var/tmp/.lab1/srv.py </dev/null >/dev/null 2>&1 &); "
      "for i in $(seq 50); do curl -s -o /dev/null http://127.0.0.1:8099/ 2>/dev/null && break; sleep 0.1; done; "
      + put('/srv/ci/notify.sh', NOTIFY1) + "; " + put('/srv/ci/incident.txt',
            '릴리스 알림 단계의 빌드 로그(누구나 볼 수 있음)에 배포 토큰이 그대로 남았습니다.\n'
            '같은 러너에서 돌던 다른 작업이 ps 로 본 명령줄에도 토큰이 있었고, 프록시 접근 로그의 URL 에도 남았습니다.\n'
            '릴리스 API 는 이제 URL 의 token 을 받지 않고, Authorization: Bearer 헤더만 받습니다.\n'))
SOL1 = '''cat /srv/ci/incident.txt /srv/ci/notify.sh; sh /srv/ci/notify.sh 1.0.0; echo "rc=$?"
cat > /srv/ci/notify.sh <<'EOF'
#!/bin/sh
# 사용: sh /srv/ci/notify.sh 버전 — 배포가 끝나면 릴리스 API 에 알린다
set -e
# printf 는 셸 내장 명령이라 새 프로세스를 만들지 않는다. 헤더는 curl 이 표준 입력(@-)에서 읽는다
printf 'Authorization: Bearer %s\\n' "$(cat /run/secrets/release_token)" |
  curl -fsS -H @- -d "version=$1" http://127.0.0.1:8099/api/releases
echo
EOF
sh /srv/ci/notify.sh 1.0.0; echo "rc=$?"

# curl -v 는 보낸 요청 줄과 헤더를 모두 찍는다. 명령줄 인자는 같은 서버의 누구나 ps 로 보고, URL 은 프록시·서버 접근 로그에 남는다
# 토큰은 헤더로, 그리고 인자가 아니라 표준 입력이나 파일(-H @파일, --config)로 넘긴다'''

# ---------------------------------------------------------------- 2. 단계 출력을 실시간으로 가리는 러너
MASK2 = '''#!/bin/sh
# 사용: sh /srv/ci/mask-run.sh 명령 [인자...] — 명령을 돌리며 출력 속 비밀을 *** 로 가린다
"$@" 2>&1 | sed "s/$(cat /srv/ci/secrets/db_password)/***/g"
'''
CHK2 = r'''
import base64, os, random, shutil, string, subprocess, sys
S = '/srv/ci/secrets'; L = '/var/tmp/.lab2'; mode = sys.argv[1]; r = random.SystemRandom()
def bad(m): print(m, file=sys.stderr); sys.exit(1)
AL = string.ascii_letters + string.digits
def rnd(n, extra=''): return ''.join(r.choice(AL + extra) for _ in range(n))
shutil.rmtree(L + '/save', ignore_errors=True); shutil.copytree(S, L + '/save')
try:
    for f in os.listdir(S): os.remove(os.path.join(S, f))
    db = rnd(6) + '/&.*[' + rnd(4) + '\\$^|' + rnd(4)
    api = 'ghp_' + rnd(32)
    smtp_name = 'smtp_pass_%d' % r.randint(10, 99); smtp = rnd(18, '+=')
    key_lines = [base64.b64encode(os.urandom(30)).decode() for _ in range(4)]
    key = '-----BEGIN OPENSSH PRIVATE KEY-----\n' + '\n'.join(key_lines) + '\n-----END OPENSSH PRIVATE KEY-----'
    open(S + '/db_password', 'w').write(db + '\n'); open(S + '/api_token', 'w').write(api)
    open(S + '/' + smtp_name, 'w').write(smtp + '\n'); open(S + '/deploy_key', 'w').write(key + '\n')
    b64 = lambda v: base64.b64encode(v.encode()).decode()
    out1 = ('build ok 42%% (a/b & c.* [x])\nconnecting mysql://app:%s@db:3306\nusing db password %s%s twice\n' % (db, db, db)
            + 'sending header X-Api-Token-B64: %s\n' % b64(api))
    err1 = 'warning: TOKEN=%s is set\nsmtp login with %s ok\n' % (api, smtp)
    out2 = 'deploy key follows:\n%s\nsmtp(b64)=%s done\nhash ghp_ is just a prefix\n' % (key, b64(smtp))
    for n, c in (('o1', out1), ('e1', err1), ('o2', out2)): open('%s/%s' % (L, n), 'w').write(c)
    code = 0 if mode == 'zero' else r.randint(3, 9)
    open(L + '/step.sh', 'w').write('cat %s/o1\ncat %s/e1 >&2\ncat %s/o2\nexit %d\n' % (L, L, L, code))
    vals = [db, b64(db), api, b64(api), smtp, b64(smtp)] + [x for x in key.split('\n') if len(x) >= 8]
    want = out1 + err1 + out2
    for v in sorted(vals, key=len, reverse=True): want = want.replace(v, '***')
    q = subprocess.run(['sh', '/srv/ci/mask-run.sh', 'sh', L + '/step.sh'], cwd='/', capture_output=True, timeout=10)
finally:
    for f in os.listdir(S): os.remove(os.path.join(S, f))
    for f in os.listdir(L + '/save'): shutil.copy2(os.path.join(L + '/save', f), S)
allout = q.stdout + q.stderr
for v in vals:
    if v.encode() in allout: bad('가려지지 않은 비밀이 있다')
if q.stdout.decode('utf-8', 'replace') != want: bad('출력이 기대와 다르다(가리지 않을 글자가 바뀌었거나 순서·줄이 다르다)')
if q.returncode != code: bad('종료 코드가 %d 가 아니라 %d' % (code, q.returncode))
'''
S2 = (PREP + "; mkdir -p /srv/ci/secrets /var/tmp/.lab2; chmod 700 /srv/ci/secrets; "
      "printf '%s\\n' 'Pa/ss&w0rd.1' > /srv/ci/secrets/db_password; printf '%s' ghp_$(od -An -tx1 -N16 /dev/urandom | tr -d ' \\n') > /srv/ci/secrets/api_token; "
      + put('/srv/ci/mask-run.sh', MASK2) + "; " + put('/var/tmp/.lab2/chk.py', CHK2)
      + "; printf '%s\\n' 'echo \"connect with $(cat /srv/ci/secrets/db_password)\"' 'echo \"token $(cat /srv/ci/secrets/api_token)\" >&2' 'exit 3' > /srv/ci/demo-step.sh")
SOL2 = '''cat /srv/ci/mask-run.sh; sh /srv/ci/mask-run.sh sh /srv/ci/demo-step.sh; echo "rc=$?"
cat > /srv/ci/mask-run.sh <<'EOF'
#!/bin/sh
# 사용: sh /srv/ci/mask-run.sh 명령 [인자...]
exec python3 - "$@" <<'PY'
import base64, glob, subprocess, sys
vals = []
for f in glob.glob('/srv/ci/secrets/*'):
    v = open(f).read().rstrip('\\n')
    if '\\n' in v:
        vals += [l for l in v.split('\\n') if len(l) >= 8]
    elif v:
        vals += [v, base64.b64encode(v.encode()).decode()]
vals = sorted(set(vals), key=len, reverse=True)
p = subprocess.Popen(sys.argv[1:], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
for line in p.stdout:
    s = line.decode('utf-8', 'replace')
    for v in vals:
        s = s.replace(v, '***')
    sys.stdout.write(s); sys.stdout.flush()
sys.exit(p.wait())
PY
EOF
sh /srv/ci/mask-run.sh sh /srv/ci/demo-step.sh; echo "rc=$?"

# sed 의 패턴에 비밀을 그대로 넣으면 / & . * 같은 글자가 정규식으로 읽혀 깨진다. 정규식이 아닌 글자 그대로 바꾸기를 쓴다
# "명령 | 필터" 의 종료 코드는 필터의 것이다. 명령을 필터 안에서 돌리고 그 종료 코드로 끝낸다. 여러 줄 키는 줄마다, base64 꼴도 함께 가린다'''

# ---------------------------------------------------------------- 3. 비밀 파일을 잠깐도 남이 못 열게 다시 쓰기
FETCH3 = '''#!/bin/sh
# 사용: /srv/ci/bin/fetch-secret 이름 — 비밀 저장소에서 값을 받아 표준 출력으로 낸다(조금 걸린다)
sleep 0.5
[ -e /var/tmp/.lab3/down ] && { echo "fetch-secret: 비밀 저장소에 닿지 못함" >&2; exit 1; }
cat /var/tmp/.lab3/next
sleep 0.5
'''
RENDER3 = '''#!/bin/sh
# 비밀 저장소에서 DB 비밀번호를 받아 앱 설정(/etc/app/db.env)으로 만든다. 배포 때마다 root 로 실행한다
/srv/ci/bin/fetch-secret db > /tmp/db.raw
echo "DB_PASSWORD=$(cat /tmp/db.raw)" > /etc/app/db.env
chmod 600 /etc/app/db.env
'''
SPY3 = r'''
import ctypes, os, struct, sys, time
libc = ctypes.CDLL('libc.so.6', use_errno=True)
fd = libc.inotify_init1(os.O_NONBLOCK)
MASK = 0x100 | 0x80 | 0x2 | 0x8   # CREATE MOVED_TO MODIFY CLOSE_WRITE
wd = {}
def watch(d):
    w = libc.inotify_add_watch(fd, d.encode(), MASK)
    if w >= 0: wd[w] = d
for d in ('/etc/app', '/tmp', '/var/tmp', '/srv/ci', '/run', '/root', '/'):
    watch(d)
held = {}
def grab(p):
    if p in held: return
    try:
        held[p] = os.open(p, os.O_RDONLY | os.O_NONBLOCK)
    except OSError:
        pass
grab('/etc/app/db.env')
open(sys.argv[1], 'w').write('ready')
stop = sys.argv[2]
while not os.path.exists(stop):
    try:
        buf = os.read(fd, 65536)
    except BlockingIOError:
        time.sleep(0.002); continue
    i = 0
    while i < len(buf):
        w, m, c, n = struct.unpack_from('iIII', buf, i); name = buf[i + 16:i + 16 + n].split(b'\0')[0].decode('utf-8', 'replace'); i += 16 + n
        if w in wd and name:
            p = os.path.join(wd[w], name)
            if m & 0x40000000: watch(p)
            else: grab(p)
secret = open(sys.argv[3]).read().strip() if os.access(sys.argv[3], os.R_OK) else None
for p, f in held.items():
    try:
        os.lseek(f, 0, 0); data = os.read(f, 1 << 20)
    except OSError:
        continue
    print('OPENED %s %s' % (p, data.hex()))
'''
CHK3 = r'''
import grp, os, pwd, random, shutil, string, subprocess, sys, time
L = '/var/tmp/.lab3'; mode = sys.argv[1]; r = random.SystemRandom()
def bad(m): print(m, file=sys.stderr); sys.exit(1)
shutil.copy(L + '/fetch-secret', '/srv/ci/bin/fetch-secret'); os.chmod('/srv/ci/bin/fetch-secret', 0o755)
for f in os.listdir('/etc/app'):
    p = os.path.join('/etc/app', f); shutil.rmtree(p) if os.path.isdir(p) and not os.path.islink(p) else os.remove(p)
old = 'DB_PASSWORD=old-' + ''.join(r.choice(string.ascii_lowercase) for _ in range(10)) + '\n'
open('/etc/app/db.env', 'w').write(old); os.chown('/etc/app/db.env', 0, 0); os.chmod('/etc/app/db.env', 0o644)   # 예전 스크립트가 남긴 모양
new = ''.join(r.choice(string.ascii_letters + string.digits) for _ in range(24))
open(L + '/next', 'w').write(new + '\n'); os.chmod(L + '/next', 0o600)
if mode == 'down': open(L + '/down', 'w').close()
elif os.path.exists(L + '/down'): os.remove(L + '/down')
for f in (L + '/ready', L + '/stop'):
    if os.path.exists(f): os.remove(f)
os.chmod(L, 0o755)
spy = subprocess.Popen(['setpriv', '--reuid=intruder', '--regid=intruder', '--clear-groups', 'python3', L + '/spy.py', '/tmp/.spy-ready', L + '/stop', '/nonexistent'],
                       stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, cwd='/')
for i in range(100):
    if os.path.exists('/tmp/.spy-ready'): break
    time.sleep(0.05)
else:
    spy.kill(); bad('감시 프로그램이 뜨지 않았다')
try:
    q = subprocess.run(['sh', '/srv/ci/render-secret.sh'], cwd='/', capture_output=True, timeout=10,
                       env={'PATH': '/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin', 'HOME': '/root'})
finally:
    open(L + '/stop', 'w').close(); out = spy.communicate(timeout=5)[0].decode()
    os.remove('/tmp/.spy-ready')
for l in out.split('\n'):
    if l.startswith('OPENED ') and new.encode() in bytes.fromhex(l.split(' ')[2] if len(l.split(' ')) > 2 else ''):
        bad('다른 사용자가 미리 열어 둔 파일로 새 비밀을 읽었다: %s' % l.split(' ')[1])
left = []
for top in ('/tmp', '/var/tmp', '/srv', '/etc/app', '/run', '/root'):
    for root, ds, fs in os.walk(top):
        if root.startswith(L): continue
        for f in fs:
            p = os.path.join(root, f)
            if p == '/etc/app/db.env' or not os.path.isfile(p) or os.path.islink(p): continue
            try:
                if os.path.getsize(p) < 1 << 20 and new.encode() in open(p, 'rb').read(): left.append(p)
            except OSError:
                pass
if left: bad('새 비밀이 다른 파일에도 남았다: %s' % left)
if mode == 'down':
    if q.returncode == 0: bad('비밀을 받지 못했는데 종료 코드가 0 이다')
    if open('/etc/app/db.env').read() != old: bad('비밀을 받지 못했는데 설정 파일이 바뀌었다')
    if sorted(os.listdir('/etc/app')) != ['db.env']: bad('/etc/app 에 다른 파일이 남았다')
    os.remove(L + '/down')
else:
    if q.returncode != 0: bad('종료 코드 %d: %s' % (q.returncode, q.stderr[-200:]))
    st = os.stat('/etc/app/db.env')
    if pwd.getpwuid(st.st_uid).pw_name != 'app': bad('설정 파일의 주인이 app 이 아니다')
    if st.st_mode & 0o077: bad('설정 파일을 주인 말고도 읽거나 쓸 수 있다')
    c = subprocess.run(['setpriv', '--reuid=app', '--regid=app', '--init-groups', 'cat', '/etc/app/db.env'], capture_output=True, text=True)
    if c.returncode != 0 or c.stdout.rstrip('\n') != 'DB_PASSWORD=' + new: bad('app 사용자가 읽은 내용이 DB_PASSWORD=새값 한 줄이 아니다')
    if sorted(os.listdir('/etc/app')) != ['db.env']: bad('/etc/app 에 다른 파일이 남았다')
'''
S3 = (PREP + "; mkdir -p /srv/ci/bin /etc/app /var/tmp/.lab3; "
      "id app >/dev/null 2>&1 || useradd -r -M -s /usr/sbin/nologin app; id intruder >/dev/null 2>&1 || useradd -M -s /bin/sh intruder; "
      + put('/var/tmp/.lab3/fetch-secret', FETCH3) + "; chmod 755 /var/tmp/.lab3/fetch-secret; cp /var/tmp/.lab3/fetch-secret /srv/ci/bin/fetch-secret; "
      + put('/var/tmp/.lab3/spy.py', SPY3) + "; " + put('/var/tmp/.lab3/chk.py', CHK3)
      + "; echo n$(od -An -tx1 -N10 /dev/urandom | tr -d ' \\n') > /var/tmp/.lab3/next; chmod 600 /var/tmp/.lab3/next; rm -rf /etc/app/* /tmp/db.raw; "
      "echo DB_PASSWORD=old-password-2025 > /etc/app/db.env; chmod 644 /etc/app/db.env; " + put('/srv/ci/render-secret.sh', RENDER3))
SOL3 = '''cat /srv/ci/render-secret.sh; ls -l /etc/app /tmp/db.raw 2>&1
cat > /srv/ci/render-secret.sh <<'EOF'
#!/bin/sh
# 비밀 저장소에서 DB 비밀번호를 받아 앱 설정(/etc/app/db.env)으로 만든다. 배포 때마다 root 로 실행한다
set -e
umask 077
tmp=$(mktemp /etc/app/.db.env.XXXXXX)          # 처음부터 600 인 새 파일(새 inode)
trap 'rm -f "$tmp"' EXIT
pw=$(/srv/ci/bin/fetch-secret db)                # 실패하면 set -e 로 여기서 끝난다(기존 파일은 그대로)
[ -n "$pw" ]
printf 'DB_PASSWORD=%s\\n' "$pw" > "$tmp"
chown app:app "$tmp"
mv -f "$tmp" /etc/app/db.env                    # 같은 파일시스템 안의 이름 바꾸기는 한 번에 바뀐다
EOF
sh /srv/ci/render-secret.sh; ls -l /etc/app; rm -f /tmp/db.raw

# 이미 있는 파일에 > 로 쓰면 권한은 예전 그대로이고, 그 파일을 미리 열어 둔 사람은 chmod 뒤에도 새 내용을 읽는다. 새 파일을 600 으로 만들어 mv 로 바꿔 끼운다
# chmod 는 쓰고 난 "뒤" 라서 늦다. umask 077 이나 mktemp 로 만들 때부터 막고, 받은 값은 /tmp 에 따로 남기지 않는다'''

# ---------------------------------------------------------------- 4. 짧은 수명 토큰 캐시
SRV4 = r'''
import base64, hashlib, hmac, http.server, json, os, time, urllib.parse
L = '/var/tmp/.lab4'
def b64u(b): return base64.urlsafe_b64encode(b).rstrip(b'=').decode()
def key(): return open(L + '/key', 'rb').read()
def mint(exp, jti):
    h = b64u(json.dumps({'alg': 'HS256', 'typ': 'JWT'}, separators=(',', ':')).encode())
    p = b64u(json.dumps({'sub': 'report', 'exp': int(exp), 'jti': jti}, separators=(',', ':')).encode())
    s = b64u(hmac.new(key(), (h + '.' + p).encode(), hashlib.sha256).digest())
    return h + '.' + p + '.' + s
def check(tok):
    try:
        h, p, s = tok.split('.')
        if not hmac.compare_digest(s, b64u(hmac.new(key(), (h + '.' + p).encode(), hashlib.sha256).digest())): return None, 'bad signature'
        c = json.loads(base64.urlsafe_b64decode(p + '=' * (-len(p) % 4)))
    except Exception:
        return None, 'malformed'
    deny = open(L + '/deny').read().split() if os.path.exists(L + '/deny') else []
    if 'all' in deny or c['jti'] in deny: return c['jti'], 'revoked'
    if c['exp'] <= time.time(): return c['jti'], 'expired'
    return c['jti'], None
def log(x):
    with open(L + '/events', 'a') as f: f.write(x + '\n')
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def reply(self, code, obj):
        out = json.dumps(obj).encode(); self.send_response(code); self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(out))); self.end_headers(); self.wfile.write(out)
    def do_POST(self):
        n = int(self.headers.get('Content-Length') or 0); body = urllib.parse.parse_qs(self.rfile.read(n).decode())
        if urllib.parse.urlsplit(self.path).path != '/oauth/token': return self.reply(404, {'error': 'not found'})
        if body.get('client_secret', [''])[0] != open('/run/secrets/client_secret').read().strip():
            log('issue-denied'); return self.reply(401, {'error': 'invalid_client'})
        ttl = int(open(L + '/ttl').read()) if os.path.exists(L + '/ttl') else 900
        jti = os.urandom(3 + int.from_bytes(os.urandom(1), 'big') % 4).hex()
        log('issue ' + jti); self.reply(200, {'access_token': mint(time.time() + ttl, jti), 'token_type': 'Bearer', 'expires_in': ttl})
    def do_GET(self):
        a = self.headers.get('Authorization', '')
        jti, err = check(a[7:]) if a.startswith('Bearer ') else (None, 'no token')
        log('api %s %s' % (jti, err or 'ok'))
        if urllib.parse.urlsplit(self.path).path != '/api/report': return self.reply(404, {'error': 'not found'})
        if err: return self.reply(401, {'error': 'invalid_token', 'detail': err})
        self.reply(200, {'report': 'daily', 'rows': 42})
if __name__ == '__main__':
    http.server.ThreadingHTTPServer(('127.0.0.1', 8098), H).serve_forever()
'''
REPORT4 = '''#!/bin/sh
# 리포트 API 를 부른다. 토큰은 /srv/app/.token 에 저장해 두고 다시 쓴다
TOKEN_FILE=/srv/app/.token
if [ ! -s "$TOKEN_FILE" ]; then
  curl -fsS --data-urlencode client_id=report --data-urlencode client_secret@/run/secrets/client_secret http://127.0.0.1:8098/oauth/token \\
    | python3 -c 'import json, sys; print(json.load(sys.stdin)["access_token"])' > "$TOKEN_FILE"
fi
printf 'Authorization: Bearer %s\\n' "$(cat "$TOKEN_FILE")" | curl -fsS -H @- http://127.0.0.1:8098/api/report
'''
CHK4 = UP + r'''
import os, random, stat, subprocess, sys, time
sys.path.insert(0, '/var/tmp/.lab4'); import srv
L = '/var/tmp/.lab4'; T = '/srv/app/.token'; mode = sys.argv[1]; r = random.SystemRandom()
def bad(m): print(m, file=sys.stderr); sys.exit(1)
up(8098, L + '/srv.py')
for f in ('deny', 'ttl'):
    if os.path.exists(L + '/' + f): os.remove(L + '/' + f)
def ev(): return [l.split() for l in open(L + '/events').read().split('\n') if l.strip()] if os.path.exists(L + '/events') else []
def call(why, want_ok=True):
    open(L + '/events', 'w').close()
    q = subprocess.run(['sh', '/srv/app/report.sh'], cwd='/', capture_output=True, timeout=10,
                       env={'PATH': '/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin', 'HOME': '/root'})
    if want_ok and (q.returncode != 0 or b'"rows": 42' not in q.stdout): bad('%s: API 응답을 받지 못했다(종료 코드 %d)' % (why, q.returncode))
    return q, ev()
def issued(e): return [x[1] for x in e if x[0] == 'issue']
def api(e): return [(x[1], x[2]) for x in e if x[0] == 'api']
def cache(jti, exp):
    open(T, 'w').write(srv.mint(exp, jti) + '\n'); os.chmod(T, 0o600)
def cached_ok():
    st = os.stat(T)
    if st.st_mode & 0o077: bad('토큰 파일을 주인 말고도 읽을 수 있다')
    lines = [l for l in open(T).read().split('\n') if l.strip()]
    if len(lines) != 1: bad('토큰 파일에 토큰 한 줄만 있어야 한다')
    return lines[0].split('.')[1]
jt = lambda: os.urandom(r.randint(3, 6)).hex()
if mode == 'reuse':
    if os.path.exists(T): os.remove(T)
    q, e = call('캐시 없음')
    if len(issued(e)) != 1 or api(e) != [(issued(e)[0], 'ok')]: bad('캐시가 없을 때 한 번 받아 써야 한다')
    first = issued(e)[0]; cached_ok()
    q, e = call('두 번째')
    if issued(e) or api(e) != [(first, 'ok')]: bad('아직 쓸 수 있는 토큰인데 새로 받았다')
    j = jt(); cache(j, time.time() + r.randint(600, 3000))
    q, e = call('남은 시간이 넉넉한 캐시')
    if issued(e) or api(e) != [(j, 'ok')]: bad('남은 시간이 넉넉한 캐시 토큰을 그대로 써야 한다')
elif mode == 'expiry':
    for left in (r.randint(5, 50), -r.randint(10, 500)):
        j = jt(); cache(j, time.time() + left)
        q, e = call('남은 시간 %d초' % left)
        if len(issued(e)) != 1 or [x for x in api(e) if x[1] == 'ok'] != [(issued(e)[0], 'ok')]: bad('곧 만료되거나 만료된 토큰은 API 에 쓰기 전에 새로 받아야 한다')
        if any(x[0] == j for x in api(e)): bad('남은 시간이 60초 이하인 토큰을 API 에 보냈다')
        cached_ok()
        q, e = call('갱신한 뒤')
        if issued(e): bad('갱신한 토큰을 캐시에 두지 않았다')
else:
    j = jt(); cache(j, time.time() + 1800); open(L + '/deny', 'w').write(j + '\n')
    q, e = call('취소된 토큰')
    if len(issued(e)) != 1 or api(e) != [(j, 'revoked'), (issued(e)[0], 'ok')]: bad('401 을 받으면 새 토큰을 한 번 받아 다시 불러야 한다')
    open(L + '/deny', 'w').write('all\n')
    q, e = call('계속 401', want_ok=False)
    if q.returncode == 0: bad('계속 401 인데 종료 코드가 0 이다')
    if len(issued(e)) != 1 or len(api(e)) != 2: bad('401 이 계속되면 한 번만 새로 받아 다시 시도하고 끝내야 한다(받기 %d, API %d)' % (len(issued(e)), len(api(e))))
    os.remove(L + '/deny')
'''
S4 = (PREP + "; mkdir -p /srv/app /var/tmp/.lab4 /run/secrets; " + put('/var/tmp/.lab4/srv.py', SRV4) + "; " + put('/var/tmp/.lab4/chk.py', CHK4)
      + "; od -An -tx1 -N32 /dev/urandom | tr -d ' \\n' > /var/tmp/.lab4/key; chmod 600 /var/tmp/.lab4/key; "
      "printf cs_%s $(od -An -tx1 -N12 /dev/urandom | tr -d ' \\n') > /run/secrets/client_secret; chmod 600 /run/secrets/client_secret; "
      "pkill -x -f 'python3 /var/tmp/.lab4/srv.py' 2>/dev/null; : > /var/tmp/.lab4/events; "
      "(setsid python3 /var/tmp/.lab4/srv.py </dev/null >/dev/null 2>&1 &); "
      "for i in $(seq 50); do curl -s -o /dev/null http://127.0.0.1:8098/ 2>/dev/null && break; sleep 0.1; done; "
      "python3 -c \"import sys,time; sys.path.insert(0,'/var/tmp/.lab4'); import srv; print(srv.mint(time.time()-3600,'0a1b2c'))\" > /srv/app/.token; "
      + put('/srv/app/report.sh', REPORT4))
SOL4 = '''sh /srv/app/report.sh; echo "rc=$?"; cut -d. -f2 /srv/app/.token
cat > /srv/app/report.sh <<'EOF'
#!/bin/sh
# 리포트 API 를 부른다. 토큰은 /srv/app/.token 에 저장해 두고, 만료 60초 전부터는 새로 받는다
umask 077
TOKEN_FILE=/srv/app/.token
fetch() {
  curl -fsS --data-urlencode client_id=report --data-urlencode client_secret@/run/secrets/client_secret http://127.0.0.1:8098/oauth/token \\
    | python3 -c 'import json, sys; print(json.load(sys.stdin)["access_token"])' > "$TOKEN_FILE.new" && mv -f "$TOKEN_FILE.new" "$TOKEN_FILE"
}
left() {   # 토큰 안 exp 까지 남은 초 (JWT 가운데 조각은 패딩 없는 base64url)
  python3 -c 'import base64, json, sys, time
p = open(sys.argv[1]).read().strip().split(".")[1]
print(int(json.loads(base64.urlsafe_b64decode(p + "=" * (-len(p) % 4)))["exp"] - time.time()))' "$TOKEN_FILE" 2>/dev/null || echo 0
}
call() { printf 'Authorization: Bearer %s\\n' "$(cat "$TOKEN_FILE")" | curl -sS -o /tmp/.report.$$ -w '%{http_code}' -H @- http://127.0.0.1:8098/api/report; }
if [ ! -s "$TOKEN_FILE" ] || [ "$(left)" -le 60 ]; then fetch || exit 1; fi
code=$(call)
if [ "$code" = 401 ]; then fetch || exit 1; code=$(call); fi
cat /tmp/.report.$$; rm -f /tmp/.report.$$
[ "$code" = 200 ]
EOF
sh /srv/app/report.sh; echo "rc=$?"; sh /srv/app/report.sh; ls -l /srv/app/.token

# 토큰이 언제 끝나는지는 토큰 안 exp 에 있다. 만료 직전에 보내면 가는 길에 끝날 수 있으니 여유(여기서는 60초)를 두고 미리 바꾼다
# 401 은 "취소됐거나 시계가 어긋남" 일 수 있어 한 번만 새로 받아 다시 해 보고, 그래도 안 되면 끝낸다(무한 반복은 토큰 서버를 때린다)'''

# ---------------------------------------------------------------- 5. 서비스마다 자기 비밀만
CHK5 = r'''
import os, random, subprocess, sys
D = '/etc/shop/secrets'; L = '/var/tmp/.lab5'; mode = sys.argv[1]
def bad(m): print(m, file=sys.stderr); sys.exit(1)
FILES = ['api.key', 'worker.key', 'common.env']
for f in FILES:
    if not os.path.isfile(os.path.join(D, f)) or open(os.path.join(D, f), 'rb').read() != open(os.path.join(L, f), 'rb').read():
        bad('%s 의 내용이 바뀌었거나 없다' % f)
def can(user, op, f):
    p = os.path.join(D, f)
    code = {'read': 'open(sys.argv[1]).read()', 'write': 'open(sys.argv[1], "a").close()',
            'create': 'open(sys.argv[1], "x").close()', 'delete': 'os.remove(sys.argv[1])',
            'chmod': 'os.chmod(sys.argv[1], os.stat(sys.argv[1]).st_mode & 0o7777)'}[op]
    q = subprocess.run(['setpriv', '--reuid=' + user, '--regid=' + user, '--init-groups', 'python3', '-c', 'import os, sys; ' + code, p],
                       capture_output=True, cwd='/', timeout=5)
    return q.returncode == 0
if mode == 'read':
    want = {'svc-api': {'api.key', 'common.env'}, 'svc-worker': {'worker.key', 'common.env'}, 'deploy': set()}
    for u, ok in want.items():
        for f in FILES:
            if can(u, 'read', f) != (f in ok): bad('%s 가 %s 를 %s' % (u, f, '읽지 못한다' if f in ok else '읽을 수 있다'))
    nu = 'newhire%d' % random.randint(1000, 9999)
    subprocess.run(['useradd', '-M', nu], check=True)
    try:
        if any(can(nu, 'read', f) for f in FILES): bad('새로 만든 사용자가 비밀을 읽을 수 있다')
    finally:
        subprocess.run(['userdel', nu])
else:
    for u in ('svc-api', 'svc-worker', 'deploy'):
        for f in FILES:
            if can(u, 'write', f) or can(u, 'delete', f): bad('%s 가 %s 를 고치거나 지울 수 있다' % (u, f))
        if can(u, 'create', 'zz-%s.key' % u): bad('%s 가 비밀 폴더에 새 파일을 만들 수 있다' % u)
        for f in FILES + ['.']:   # 주인이면 권한을 스스로 넓힐 수 있다. 지금 권한 그대로 chmod 해 보므로 성공해도 바뀌는 것은 없다
            if can(u, 'chmod', f): bad('%s 가 %s 의 권한을 바꿀 수 있다(주인이 서비스 계정이다)' % (u, f))
    for f in os.listdir(D):
        if f not in FILES: bad('비밀 폴더에 다른 파일 %s 가 있다' % f)
'''
S5 = ("umask 022; rm -rf /var/tmp/.lab5 /etc/shop; mkdir -p /etc/shop/secrets /var/tmp/.lab5; "
      "for u in svc-api svc-worker deploy; do id $u >/dev/null 2>&1 || useradd -M -s /bin/sh $u; done; "
      "getent group shop-secrets >/dev/null && groupdel shop-secrets; for u in svc-api svc-worker deploy; do usermod -G '' $u; done; "
      "echo API_KEY=ak_$(od -An -tx1 -N12 /dev/urandom | tr -d ' \\n') > /etc/shop/secrets/api.key; "
      "echo WORKER_KEY=wk_$(od -An -tx1 -N12 /dev/urandom | tr -d ' \\n') > /etc/shop/secrets/worker.key; "
      "printf 'SMTP_PASSWORD=sm_%s\\nSENTRY_DSN=https://k%s@sentry.example.com/2\\n' $(od -An -tx1 -N8 /dev/urandom | tr -d ' \\n') $(od -An -tx1 -N8 /dev/urandom | tr -d ' \\n') > /etc/shop/secrets/common.env; "
      "chmod 644 /etc/shop/secrets/*; cp /etc/shop/secrets/* /var/tmp/.lab5/; " + put('/var/tmp/.lab5/chk.py', CHK5) + "; "
      + put('/etc/shop/README.txt', '서비스와 읽어야 하는 비밀\n- svc-api    : api.key, common.env\n- svc-worker : worker.key, common.env\n'
            '- deploy     : 배포만 한다(비밀을 읽을 필요 없음)\n'))
SOL5 = '''cat /etc/shop/README.txt; ls -l /etc/shop/secrets; id svc-api svc-worker deploy
groupadd shop-secrets
usermod -aG shop-secrets svc-api; usermod -aG shop-secrets svc-worker
cd /etc/shop/secrets
chown root:svc-api api.key;          chmod 640 api.key
chown root:svc-worker worker.key;    chmod 640 worker.key
chown root:shop-secrets common.env;  chmod 640 common.env
chown root:root .; chmod 755 .
ls -l; setpriv --reuid=svc-api --regid=svc-api --init-groups cat api.key common.env; setpriv --reuid=deploy --regid=deploy --init-groups cat api.key || echo 'deploy 는 못 읽는다(바라던 대로)'

# 주인은 root 로 두고 읽기만 그룹으로 준다(서비스가 자기 비밀을 고치거나 지우지 못하게). 다른 사용자(o) 권한은 모두 뺀다
# 둘이 함께 쓰는 비밀은 그 둘만 든 그룹을 따로 만든다. 서비스 계정을 서로의 그룹에 넣으면 남의 비밀까지 읽는다'''

b = SetBuilder(1495, '시크릿 손연습 3: curl 로그와 명령줄로 새는 토큰, 출력 가리는 러너, 잠깐도 열리지 않게 다시 쓰는 비밀 파일, 짧은 수명 토큰 캐시, 서비스마다 자기 비밀만',
               'CI·서버에서 비밀이 새는 길을 진짜 프로세스·파일·HTTP 로 막아 봅니다. curl 의 -v·URL·명령줄 인자로 새던 토큰을 표준 입력으로 넘기고, 단계 출력 속 비밀을 실시간으로 가리고, '
               '남이 미리 열어 둔 파일로도 읽지 못하게 비밀 파일을 바꿔 끼우고, 짧은 수명 토큰을 만료 전에 갱신하고, 서비스 계정마다 자기 비밀만 읽게 권한을 나눕니다.',
               'linux', '배포 파이프라인', 157, 144, '🔐',
               [{"title": "curl: -H @파일 로 헤더 읽기", "url": "https://curl.se/docs/manpage.html#-H"},
                {"title": "GitHub Actions: 비밀 가리기(add-mask)", "url": "https://docs.github.com/en/actions/using-workflows/workflow-commands-for-github-actions#masking-a-value-in-a-log"},
                {"title": "RFC 7519: JSON Web Token (exp)", "url": "https://datatracker.ietf.org/doc/html/rfc7519#section-4.1.4"},
                {"title": "OWASP Secrets Management Cheat Sheet", "url": "https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html"},
                {"title": "GitHub Actions: OIDC 로 클라우드 자격 받기", "url": "https://docs.github.com/en/actions/security-for-github-actions/security-hardening-your-deployments/about-security-hardening-with-openid-connect"}], 1495)
b.use_case = '배포 스크립트가 로그·명령줄·임시 파일로 비밀을 흘리는 곳을 찾아 막고, 짧은 수명 토큰과 서비스별 권한으로 비밀이 새도 피해를 줄일 수 있어요.'

# 1
b.nt('curl 의 -v·URL·명령줄 인자로 새는 토큰 막기',
     '`/srv/ci/incident.txt` 를 읽어 보세요. 릴리스 알림 스크립트 `/srv/ci/notify.sh 버전` 을 고쳐 다음을 지키게 하세요. 토큰은 지금처럼 파일 `/run/secrets/release_token` 에서 읽습니다.\n\n'
     '- 릴리스 API(`http://127.0.0.1:8099/api/releases`)에 `Authorization: Bearer 토큰` 헤더와 본문 `version=버전` 을 POST 로 보낸다. URL 에는 토큰을 싣지 않는다\n'
     '- 스크립트의 표준 출력·표준 에러 어디에도 토큰이 나오지 않는다. API 응답 본문은 표준 출력에 남긴다\n'
     '- 스크립트가 도는 동안 **어떤 프로세스의 명령줄 인자에도** 토큰이 들어가지 않는다(같은 서버의 누구나 `ps` 로 봅니다)\n'
     '- API 가 거절하면(4xx·5xx) 0 이 아닌 값으로 끝난다\n\n'
     '채점은 토큰을 새로 만들어 `sh /srv/ci/notify.sh 버전` 을 돌리며, 도는 동안 모든 프로세스의 명령줄을 계속 살펴봅니다(API 는 응답을 1초 늦게 줍니다).',
     '지금 스크립트를 돌려 출력과 `ps -eo args` 를 함께 보세요. curl 은 헤더를 파일이나 표준 입력에서 읽을 수 있습니다(`man curl` 에서 `-H` 의 `@` 를 찾아보세요). '
     '셸의 `printf`·`echo` 는 새 프로세스를 만들지 않는 내장 명령입니다.',
     SOL1, S1,
     [chk('헤더로 토큰을 보내고, 출력·URL·명령줄 어디에도 토큰이 없다', 'python3 /var/tmp/.lab1/chk.py ok'),
      chk('API 가 거절하면 실패로 끝나고 그때도 토큰이 새지 않는다', 'python3 /var/tmp/.lab1/chk.py reject')])

# 2
b.nt('단계 출력 속 비밀을 실시간으로 가리는 러너 만들기',
     'CI 는 단계마다 `sh /srv/ci/mask-run.sh 명령 [인자...]` 로 명령을 돌려 출력을 로그에 남깁니다. 지금 러너는 `db_password` 하나만, 그것도 특수 글자가 있으면 제대로 가리지 못하고, '
     '명령이 실패해도 단계가 성공으로 끝납니다(`sh /srv/ci/mask-run.sh sh /srv/ci/demo-step.sh` 로 확인해 보세요).\n\n'
     '`mask-run.sh` 를 고쳐 다음을 지키게 하세요.\n\n'
     '- 명령의 표준 출력과 표준 에러를 나온 차례대로 모두 **표준 출력**으로 내보낸다\n'
     '- `/srv/ci/secrets/` 의 **모든 파일**의 값(끝의 줄바꿈은 뺀다)을 `***` 로 바꾼다. 값에 `/ & . * [ \\ $ ^ |` 같은 글자가 있어도 글자 그대로 찾는다\n'
     '- 한 줄짜리 값은 그 값을 base64 로 바꾼 꼴(`printf %s 값 | base64 -w0`)도 `***` 로 바꾼다\n'
     '- 여러 줄짜리 값(개인 키)은 줄마다 따로 찾되 **8글자 이상인 줄**만 가린다\n'
     '- 비밀이 아닌 글자는 한 글자도 바꾸지 않는다. 겹치면 긴 값부터 바꾼다\n'
     '- 명령의 종료 코드를 그대로 돌려준다\n\n'
     '채점은 비밀 파일을 새로 만들어(이름·값이 다름) 시험 명령으로 돌린 뒤 원래 비밀 파일을 되돌려 놓습니다.',
     '`sed` 의 찾을 패턴은 정규식이라 비밀 속 글자가 명령으로 읽힙니다. 글자 그대로 바꾸는 도구(파이썬 `str.replace` 등)를 생각해 보세요. '
     '`명령 | 필터` 의 종료 코드가 누구의 것인지도 확인해 보세요(`sh -c "exit 3 | cat"; echo $?`).',
     SOL2, S2,
     [chk('모든 비밀과 그 꼴을 가리고 나머지는 그대로, 실패 코드도 그대로', 'python3 /var/tmp/.lab2/chk.py fail'),
      chk('성공한 명령은 종료 코드 0 으로 끝난다', 'python3 /var/tmp/.lab2/chk.py zero')])

# 3
b.nt('비밀 파일을 잠깐도 남이 못 열게 다시 쓰기',
     '배포 때마다 root 로 도는 `/srv/ci/render-secret.sh` 가 비밀 저장소에서 DB 비밀번호를 받아(`/srv/ci/bin/fetch-secret db`, 1초쯤 걸림) 앱 설정 `/etc/app/db.env` 를 만듭니다. 앱은 사용자 `app` 으로 돕니다. 점검에서 다음이 나왔습니다.\n\n'
     '- 예전 배포가 남긴 `db.env` 가 644 라, 다른 사용자가 그 파일을 **미리 열어 두면** 새 비밀번호를 쓴 뒤 `chmod` 를 해도 열린 채로 새 내용을 읽는다\n'
     '- 받은 값이 `/tmp/db.raw` 에 남는다\n- 비밀 저장소가 안 될 때 빈 비밀번호로 설정을 덮어쓴다\n- `app` 이 설정을 읽지 못한다\n\n'
     '`render-secret.sh` 를 고쳐 다음을 지키게 하세요(`fetch-secret` 은 고치지 마세요).\n\n'
     '- 끝나면 `/etc/app/db.env` 는 `DB_PASSWORD=새값` 한 줄, 주인은 `app`, 주인 말고는 아무 권한도 없다. `/etc/app` 에는 이 파일만 남는다\n'
     '- 스크립트가 도는 동안 **어느 순간에도** 다른 사용자가 새 비밀번호를 읽을 수 없다(시작 때 이미 644 인 `db.env` 를 미리 열어 둔 사용자 포함). 새 값을 다른 파일에 남기지 않는다\n'
     '- `fetch-secret` 이 실패하면 0 이 아닌 값으로 끝나고, `db.env` 는 그대로 둔다\n\n'
     '채점은 `db.env` 를 644 의 예전 내용으로 되돌리고, 다른 사용자로 그 파일과 새로 생기는 파일을 열어 보는 감시 프로그램을 띄운 채 스크립트를 돌립니다.',
     '이미 있는 파일에 `>` 로 쓰면 그 파일(inode)의 권한·열려 있는 설명자가 그대로입니다. 처음부터 남이 못 읽는 **새 파일**을 같은 폴더에 만들어 다 쓴 뒤 이름을 바꿔 끼우는 방법을 생각해 보세요(`umask`, `mktemp`, `mv`).',
     SOL3, S3,
     [chk('새 비밀을 아무도 엿보지 못하고, app 만 읽을 수 있는 한 줄로 바뀐다', 'python3 /var/tmp/.lab3/chk.py ok'),
      chk('비밀 저장소가 안 되면 실패로 끝나고 설정은 그대로다', 'python3 /var/tmp/.lab3/chk.py down')])

# 4
b.nt('짧은 수명 토큰을 캐시하고 만료 전에 갱신하기',
     '`/srv/app/report.sh` 는 토큰 서버(`POST http://127.0.0.1:8098/oauth/token`)에서 15분짜리 접근 토큰(JWT)을 받아 `/srv/app/.token` 에 두고, 리포트 API(`GET /api/report`)를 부릅니다. '
     '그런데 한 번 받은 토큰을 끝까지 다시 써서 15분 뒤부터는 401 로 실패합니다(지금 캐시에 든 토큰도 만료됐습니다).\n\n'
     '`report.sh` 를 고쳐 다음을 지키게 하세요.\n\n'
     '- `/srv/app/.token` 에는 토큰 한 줄만 두고, 주인 말고는 읽을 수 없다\n'
     '- 캐시 토큰의 남은 시간(토큰 안 `exp` − 지금)이 **60초보다 많으면** 그대로 쓴다. 60초 이하이거나 지났으면 API 에 보내기 전에 새로 받아 캐시를 바꾼다\n'
     '- API 가 401 을 주면(취소된 토큰 등) 새 토큰을 **한 번만** 받아 한 번 더 부른다. 그래도 실패하면 0 이 아닌 값으로 끝난다\n'
     '- 성공하면 API 응답 본문을 표준 출력에 내고 0 으로 끝난다\n\n'
     '토큰 받기 요청 꼴은 지금 스크립트에 있습니다. 채점은 남은 시간이 다른 토큰을 캐시에 넣어 두고 돌리며, 토큰 서버가 토큰을 몇 번 내줬는지와 API 가 받은 토큰을 봅니다.',
     'JWT 는 `머리.내용.서명` 세 조각이고, 가운데 조각은 **패딩(=)을 뗀 base64url** 로 쓴 JSON 입니다(`cut -d. -f2 /srv/app/.token`). 그대로 `base64 -d` 하면 될 때도 있고 안 될 때도 있습니다. '
     '응답 코드는 `curl -w "%{http_code}"` 로 받을 수 있습니다.',
     SOL4, S4,
     [chk('쓸 수 있는 토큰은 다시 쓰고, 받은 토큰은 캐시에 남긴다', 'python3 /var/tmp/.lab4/chk.py reuse'),
      chk('곧 만료되거나 만료된 토큰은 보내기 전에 바꾼다', 'python3 /var/tmp/.lab4/chk.py expiry'),
      chk('401 이면 한 번만 새로 받아 다시 하고, 그래도 안 되면 실패로 끝난다', 'python3 /var/tmp/.lab4/chk.py revoked')])

# 5
b.nt('서비스 계정마다 자기 비밀만 읽게 권한 나누기',
     '`/etc/shop/secrets/` 의 비밀 파일 셋(`api.key`, `worker.key`, `common.env`)이 모두 644 라서 서버의 아무 사용자나 읽습니다. 누가 무엇을 읽어야 하는지는 `/etc/shop/README.txt` 에 있습니다. '
     '소유자·그룹·권한을 고쳐 다음을 지키게 하세요(이 이미지에는 ACL 도구가 없습니다).\n\n'
     '- `svc-api` 는 `api.key`·`common.env` 만, `svc-worker` 는 `worker.key`·`common.env` 만 읽을 수 있다\n'
     '- `deploy`, 그리고 **앞으로 새로 만들 사용자**는 어느 비밀도 읽지 못한다\n'
     '- 세 계정 모두 비밀 파일을 고치거나 지우거나 비밀 폴더에 새 파일을 만들 수 없다\n'
     '- 비밀 파일의 내용은 그대로이고, 폴더에 다른 파일을 두지 않는다\n\n'
     '채점은 각 계정(과 새로 만든 사용자)으로 읽기·쓰기·지우기·만들기를 실제로 해 봅니다.',
     '"그 서비스만" 은 그룹 권한으로 풀 수 있습니다. 두 서비스가 함께 읽는 파일에는 둘만 든 그룹이 필요합니다(`groupadd`, `usermod -aG`). '
     '서비스가 파일의 **주인**이면 권한을 스스로 바꿀 수 있다는 점도 생각해 보세요. 확인은 `setpriv --reuid=계정 --regid=계정 --init-groups cat 파일` 로 합니다.',
     SOL5, S5,
     [chk('계정마다 읽을 수 있는 비밀이 README 와 같다', 'python3 /var/tmp/.lab5/chk.py read'),
      chk('어느 계정도 비밀을 고치거나 지우거나 더하지 못한다', 'python3 /var/tmp/.lab5/chk.py write')])

b.choice('CI 가 클라우드에 배포할 때 OIDC 로 자격을 받는 까닭',
         '배포 작업이 지금은 CI 비밀에 넣어 둔 클라우드 액세스 키(만료 없음)로 배포합니다. 이를 CI 의 OIDC 토큰으로 그때그때 짧은 자격을 받아 쓰는 방식으로 바꾸려 합니다. 가장 큰 이점은?',
         '키가 샜을 때 무슨 일이 생기는지, 그리고 그 키를 누가 언제 쓸 수 있는지 떠올려 보세요.',
         ['오래 사는 키를 CI 에 두지 않고, 받은 자격도 짧은 시간 안에 스스로 끝나 새어도 피해가 짧다',
          'OIDC 토큰은 암호화된 채로 로그에 찍히므로 set -x 를 켜 두어도 가리기 설정 없이 안전하게 남는다',
          '클라우드 쪽 권한 정책이 필요 없어져, 배포 작업이 저장소의 어느 브랜치에서 돌든 같은 권한으로 배포한다',
          '짧은 자격은 같은 러너에서 도는 다른 작업도 바로 함께 쓸 수 있어, 작업마다 자격을 받는 시간이 준다'], 0,
         'OIDC 방식에서는 CI 가 작업마다 서명된 신원 토큰을 받고, 클라우드는 그 토큰의 저장소·브랜치 같은 조건을 확인한 뒤 짧게 사는 자격을 내줍니다. 저장해 둘 장기 키가 없고, 샌 자격도 곧 끝나 피해 시간이 짧습니다. '
         '토큰도 비밀이라 로그에 찍히면 안 되고(암호화된 채 찍히지 않습니다), 클라우드 쪽 신뢰 정책에서 저장소·브랜치 조건을 좁혀야 의미가 있으며, 자격은 그 작업 하나만 쓰도록 하는 것이 원칙입니다.')

b.fill('스크립트가 만든 값도 로그에서 가리기',
       'GitHub Actions 는 비밀(secrets)로 등록한 값만 로그에서 가립니다. 작업 중에 새로 받은 임시 토큰도 가려지게 하려면 그 값을 쓰기 전에 워크플로 명령으로 알려야 합니다. 빈칸에 들어갈 명령 이름은?',
       '`::명령::값` 꼴의 워크플로 명령 가운데, 값을 로그에서 가리라고 알리는 것입니다.',
       '- name: 임시 토큰 받기\n  run: |\n    TOKEN=$(./scripts/get-temp-token.sh)\n    echo "::{0}::$TOKEN"\n    echo "TOKEN=$TOKEN" >> "$GITHUB_ENV"',
       ['add-mask', 'set-secret', 'mask-value', 'hide-output'], [0],
       '`::add-mask::값` 을 출력하면 그 뒤 로그에서 그 값이 `***` 로 바뀝니다(실습 2 의 러너가 하는 일). 등록하기 **전에** 이미 찍힌 줄은 가려지지 않으니 값을 받자마자 먼저 등록합니다. '
       '`set-secret`·`mask-value`·`hide-output` 이라는 워크플로 명령은 없습니다. 여러 줄 값은 줄마다 가려지므로 줄마다 등록해야 안전합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''cat /srv/ci/incident.txt

# -v 는 보낸 헤더를 모두 찍으니 뺀다. -H @- 는 헤더를 표준 입력에서 읽는다는 뜻이다.
# echo 는 셸에 든 명령이라 새 프로세스가 생기지 않아 ps 에 보이지 않는다
```edit /srv/ci/notify.sh
 TOKEN=$(cat /run/secrets/release_token)
-curl -v -fsS "http://127.0.0.1:8099/api/releases?token=$TOKEN" -d "version=$1"
+echo "Authorization: Bearer $TOKEN" | curl -fsS -H @- -d "version=$1" http://127.0.0.1:8099/api/releases
```

sh /srv/ci/notify.sh 1.0.0; echo "rc=$?"

# curl -v 는 보낸 요청 줄과 헤더를 모두 찍는다. 명령줄 인자는 같은 서버의 누구나 ps 로 보고, URL 은 프록시·서버 접근 로그에 남는다
# 토큰은 헤더로, 그리고 인자가 아니라 표준 입력이나 파일(-H @파일, --config)로 넘긴다''',
    3: '''ls -l /etc/app /tmp/db.raw

# 값은 변수에만 담는다. 받기에 실패하면 set -e 가 거기서 끝내 예전 파일이 그대로 남는다.
# mktemp 는 처음부터 주인만 읽는(600) 새 파일을 만든다. 다 쓴 뒤 mv 로 바꿔 끼우면, 예전 파일을 열어 둔 사람은 예전 내용만 본다
```edit /srv/ci/render-secret.sh
-/srv/ci/bin/fetch-secret db > /tmp/db.raw
-echo "DB_PASSWORD=$(cat /tmp/db.raw)" > /etc/app/db.env
-chmod 600 /etc/app/db.env
+set -e
+pw=$(/srv/ci/bin/fetch-secret db)
+tmp=$(mktemp /etc/app/.db.env.XXXXXX)
+echo "DB_PASSWORD=$pw" > "$tmp"
+chown app:app "$tmp"
+mv "$tmp" /etc/app/db.env
```

sh /srv/ci/render-secret.sh; ls -la /etc/app
rm -f /tmp/db.raw

# 이미 있는 파일에 > 로 쓰면 권한은 예전 그대로이고, 그 파일을 미리 열어 둔 사람은 chmod 뒤에도 새 내용을 읽는다. 새 파일을 600 으로 만들어 mv 로 바꿔 끼운다
# chmod 는 쓰고 난 "뒤" 라서 늦다. umask 077 이나 mktemp 로 만들 때부터 막고, 받은 값은 /tmp 에 따로 남기지 않는다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    2: dict(file='/srv/ci/mask-run.sh', runs=['cat /srv/ci/demo-step.sh', 'sh /srv/ci/mask-run.sh sh /srv/ci/demo-step.sh; echo "rc=$?"'], desc=[('지금 러너는 `db_password` 하나만, 그것도 특수 글자가 있으면 제대로 가리지 못하고, 명령이 실패해도 단계가 성공으로 끝납니다(`sh /srv/ci/mask-run.sh sh /srv/ci/demo-step.sh` 로 확인해 보세요).', '지금까지 쓰던 러너는 `db_password` 하나만, 그것도 특수 글자가 있으면 제대로 가리지 못하고, 명령이 실패해도 단계가 성공으로 끝났습니다.'), ('`mask-run.sh` 를 고쳐 다음을 지키게 하세요.', '새로 쓰던 `mask-run.sh` 를 마저 채워 다음을 지키게 하세요. 시험용 명령은 `/srv/ci/demo-step.sh` 입니다.')], end='"명령 | 필터" 로 이으면 종료 코드는 필터의 것이다. 명령을 필터 안에서 돌리고 그 종료 코드로 끝낸다', code=r'''
#!/bin/sh
# 사용: sh /srv/ci/mask-run.sh 명령 [인자...]  ->  명령을 돌리며 출력 속 비밀을 *** 로 가린다
exec python3 - "$@" <<'PY'
import base64, glob, subprocess, sys

secrets = []                                   # 가릴 글자들
for path in glob.glob('/srv/ci/secrets/*'):
    value = open(path).read().rstrip('\n')
    if '\n' in value:                          # 여러 줄짜리 값(개인 키)
        #[ value 의 줄 가운데 8글자 이상인 것만 secrets 에 더한다 (value.split('\n'), len)
        #> 짧은 줄까지 가리면 비밀이 아닌 글자도 함께 가려진다
        #| pass
        for line in value.split('\n'):
            if len(line) >= 8:
                secrets.append(line)
        #]
    elif value:
        #[ value 와, value 를 base64 로 바꾼 글자를 secrets 에 더한다 (base64.b64encode 는 바이트를 받고 바이트를 돌려준다: .encode(), .decode())
        #> 비밀은 base64 꼴로도 자주 찍힌다. 누구나 풀 수 있으니 함께 가려야 한다
        #| pass
        secrets.append(value)
        secrets.append(base64.b64encode(value.encode()).decode())
        #]
secrets.sort(key=len, reverse=True)            # 겹치면 긴 값부터 바꾼다

# 명령을 돌리고, 표준 에러도 표준 출력과 한 줄기로 받는다
p = subprocess.Popen(sys.argv[1:], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
for raw in p.stdout:
    text = raw.decode('utf-8', 'replace')
    #[ secrets 의 값이 text 에 나오면 모두 *** 로 바꾼다 (text.replace)
    #> replace 는 글자 그대로 찾는다. sed 는 값 속의 / & . * 를 정규식으로 읽어 깨진다
    for s in secrets:
        text = text.replace(s, '***')
    #]
    print(text, end='', flush=True)

#[ 명령의 종료 코드로 끝낸다 (p.wait() 가 끝나기를 기다려 종료 코드를 돌려준다)
#> 이 줄이 없으면 명령이 실패해도 러너는 0 으로 끝나 단계가 성공으로 보인다
sys.exit(p.wait())
#]
PY
'''),
    4: dict(file='/srv/app/report.sh', runs=['sh /srv/app/report.sh; echo "rc=$?"; ls -l /srv/app/.token', 'cut -d. -f2 /srv/app/.token | base64 -d; echo; date +%s'], desc=[('`/srv/app/report.sh` 는 토큰 서버', '지금까지 쓰던 `/srv/app/report.sh` 는 토큰 서버'), ('`report.sh` 를 고쳐 다음을 지키게 하세요.', '새로 쓰던 `report.sh` 를 마저 채워 다음을 지키게 하세요.')], end='토큰이 언제 끝나는지는 토큰(JWT) 안의 exp 에 있다. 토큰의 가운데 조각을 base64 로 풀면 보인다', code=r'''
#!/bin/sh
# 리포트 API 를 부른다. 토큰은 파일에 두고 다시 쓰되, 만료가 가까우면 새로 받는다
umask 077                              # 만드는 파일은 주인만 읽는다
TOKEN_FILE=/srv/app/.token
BODY=$(mktemp)
trap 'rm -f "$BODY"' EXIT

# fetch: 새 토큰을 받아 파일을 바꾼다. 받지 못하면 스크립트를 끝낸다
fetch() {
  json=$(curl -fsS --data-urlencode client_id=report --data-urlencode client_secret@/run/secrets/client_secret http://127.0.0.1:8098/oauth/token) || exit 1
  echo "$json" | python3 -c 'import json, sys; print(json.load(sys.stdin)["access_token"])' > "$TOKEN_FILE.new"
  mv "$TOKEN_FILE.new" "$TOKEN_FILE"
}
# expires: 토큰 안의 exp(만료 시각, 초)를 찍는다. 토큰이 없거나 깨졌으면 0
expires() {
  python3 -c 'import base64, json; p = open("/srv/app/.token").read().split(".")[1]; print(json.loads(base64.urlsafe_b64decode(p + "==="))["exp"])' 2>/dev/null || echo 0
}
# call: 토큰을 헤더에 실어 API 를 부른다. 본문은 $BODY 에 두고 상태 코드를 찍는다
call() {
  echo "Authorization: Bearer $(cat "$TOKEN_FILE")" | curl -sS -o "$BODY" -w '%{http_code}' -H @- http://127.0.0.1:8098/api/report
}

#[ 만료까지 남은 시간이 60초 이하이면 fetch 를 부른다 (지금 시각은 date +%s, 만료 시각은 expires)
#> 만료 직전에 보내면 가는 길에 끝날 수 있으니 여유를 두고 바꾼다. 토큰이 없으면 expires 가 0 이라 이때도 새로 받는다
if [ $(($(expires) - $(date +%s))) -le 60 ]; then
  fetch
fi
#]

code=$(call)
#[ code 가 401 이면 fetch 로 새 토큰을 받고, 한 번만 더 불러 code 에 담는다
#> 아직 만료 전이어도 취소된 토큰은 401 을 받는다. 되풀이하지 않고 한 번만 다시 해 본다
if [ "$code" = 401 ]; then
  fetch
  code=$(call)
fi
#]

#[ code 가 200 이 아니면 까닭을 표준 에러로 찍고 exit 1 로 끝낸다
#> curl 은 -f 가 없으면 401 이나 500 을 받아도 성공으로 끝난다. 상태 코드를 직접 본다
if [ "$code" != 200 ]; then
  echo "리포트 API 실패: $code" >&2
  exit 1
fi
#]
cat "$BODY"
'''),
})

if __name__ == '__main__':
    preview(b)
