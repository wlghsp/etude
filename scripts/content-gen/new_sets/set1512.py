import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1512: 배포 파이프라인 단원 158(장애 대응) 실습 4 — 세트 1479 뒤에 둔다. 실습 5개 + 객관식 1 + 빈칸 1(실습 71%).
# 근거: 2026-12-22 6차 보강. 단원 158 은 116(상황집 퀴즈)·1221·1458·1479(실습)·1232(GitOps) 다섯 세트이고, "배포가 끝난 뒤 손님 쪽에서 드러나는 장애"
#   (반쯤 받은 결과물, 릴리스 폴더에 쌓인 업로드, 색마다 다른 서명 키, 버전끼리 섞이는 캐시 형식, 사라진 옛 에셋)는 실습이 없다.
# 샌드박스 linux(etude-linux): 파이썬 표준 라이브러리 웹 앱, 진짜 redis-server 6.0, tar·sha256sum, sh(dash). 정답 기준값은 /var/tmp/.lab* (위협 모델 안).
# 비교한 세트: 1221(되돌릴 릴리스 고르기·롤백 릴리스를 지운 정리·잠금 파일 캐시 키·flock 동시 배포·set -x 토큰·열 이름 객관식·mv -T 빈칸),
#   1458(얕은 clone·작업 폴더·충돌 표식·빠진 환경 변수·set -e), 1479(readiness 전환·확장/축소 마이그레이션·템플릿 렌더링·남은 잠금·결과물로 롤백),
#   1223(블루그린 map 전환·스모크·카나리·롤링), 1232(GitOps 드리프트), 796:4·1028:1(옛 릴리스를 쥔 프로세스, 그래서 이 세트에서 뺐다), 116(상황집 퀴즈).
#   1479:5 와의 차이: 1479:5 는 롤백 스크립트를 다시 짜는 문제다. 이 세트 1번은 배포 도중 디스크가 차서 남은 "반쯤 받은 tar.gz + 반쯤 풀린 폴더" 를 알아보고
#   결과물 저장소의 원본을 체크섬으로 확인해 다시 푸는 복구다(스크립트 작성 아님).
# 새 각도: 반쯤 받은 결과물과 반쯤 풀린 릴리스 복구, 릴리스 폴더에 쌓인 사용자 업로드를 shared 로 모으고 배포 스크립트가 링크를 걸게 하기(ln 이 폴더 안에 링크를 만드는 함정),
#   블루그린 green 이 배포마다 새 서명 키를 만들어 손님이 모두 로그아웃됨, 카나리 v2 가 v1 의 옛 형식 캐시를 읽어 500(진짜 Redis, 키 접두어로 나누기),
#   해시 이름 에셋을 새 릴리스가 지워 캐시된 옛 HTML 이 404(직전 릴리스 에셋만 이어 받기). 객관식은 서명 키 무중단 교체, 빈칸은 해시 에셋의 Cache-Control.


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


KILL = "pkill -f '^python3 /srv/'; pkill -f '^python3 /var/tmp/\\.lab'; pkill -x redis-server; sleep 0.2"


def wait_http(url):
    return f"i=0; while [ $i -lt 50 ]; do curl -s -m 1 -o /dev/null {url} && break; sleep 0.1; i=$((i+1)); done"


# ---------------------------------------------------------------- 1. 반쯤 받은 결과물, 반쯤 풀린 릴리스
GEN1 = r'''
import io, os, random, shutil, subprocess, tarfile, hashlib
r = random.SystemRandom()
for d in ('/srv/app', '/srv/artifacts'):
    shutil.rmtree(d, ignore_errors=True)
for d in ('/srv/app/releases', '/srv/app/incoming', '/srv/app/shared/log', '/srv/artifacts'):
    os.makedirs(d)
def files(ver):
    f = {'VERSION': ver + '\n', 'config/app.ini': '[app]\nversion=%s\nworkers=%d\n' % (ver, r.randint(2, 8))}
    for n in ('main', 'orders', 'billing', 'search', 'users', 'mailer'):
        f['app/%s.py' % n] = '# %s %s\n' % (n, ver) + ''.join('def f%d():\n    return %d\n' % (i, r.randint(0, 10**9)) for i in range(r.randint(400, 900)))
    for n in ('site', 'admin'):
        f['static/%s.css' % n] = ''.join('.c%d{color:#%06x}\n' % (i, r.randint(0, 0xffffff)) for i in range(r.randint(600, 1500)))
    return f
def tgz(fs):
    b = io.BytesIO()
    with tarfile.open(fileobj=b, mode='w:gz') as t:
        for n in sorted(fs):
            data = fs[n].encode(); i = tarfile.TarInfo(n); i.size = len(data); i.mtime = 1797700000; i.mode = 0o644; t.addfile(i, io.BytesIO(data))
    return b.getvalue()
def tree(fs):
    return ''.join('%s  ./%s\n' % (hashlib.sha256(fs[n].encode()).hexdigest(), n) for n in sorted(fs))
prev = '20261219-%02d%02d' % (r.randint(9, 17), r.choice([0, 10, 20, 30, 40, 50]))
new = '20261222-%02d%02d' % (r.randint(13, 15), r.choice([5, 15, 25, 35, 45]))
pf, nf = files('2.%d.0' % r.randint(10, 19)), files('2.%d.0' % r.randint(20, 29))
os.makedirs('/srv/app/releases/' + prev)
with tarfile.open(fileobj=io.BytesIO(tgz(pf))) as t:
    t.extractall('/srv/app/releases/' + prev)
os.symlink('releases/' + prev, '/srv/app/current')
good = tgz(nf); name = 'app-%s.tar.gz' % new; h = hashlib.sha256(good).hexdigest()
open('/srv/artifacts/' + name, 'wb').write(good)
open('/srv/artifacts/' + name + '.sha256', 'w').write('%s  %s\n' % (h, name))
open('/srv/app/incoming/' + name, 'wb').write(good[:int(len(good) * r.uniform(0.45, 0.7))])
open('/srv/app/incoming/' + name + '.sha256', 'w').write('%s  %s\n' % (h, name))
os.makedirs('/srv/app/releases/' + new)
subprocess.run(['tar', '-xzf', '/srv/app/incoming/' + name, '-C', '/srv/app/releases/' + new], capture_output=True)
open('/var/tmp/.lab1/new', 'w').write(new + '\n')
open('/var/tmp/.lab1/want', 'w').write(tree(nf))
open('/var/tmp/.lab1/prev', 'w').write(prev + '\n')
open('/var/tmp/.lab1/prevtree', 'w').write(tree(pf))
open('/srv/app/deploy.log', 'w').write(
    '2026-12-22 %s:01 deploy %s start\n' % (new[9:11], new)
    + '2026-12-22 %s:01 fetch https://artifacts.example.com/app/%s -> /srv/app/incoming/\n' % (new[9:11], name)
    + '2026-12-22 %s:09 curl: (23) Failure writing output to destination\n' % new[9:11]
    + '2026-12-22 %s:09 extract /srv/app/incoming/%s -> /srv/app/releases/%s\n' % (new[9:11], name, new)
    + '2026-12-22 %s:10 gzip: stdin: unexpected end of file\n' % new[9:11]
    + '2026-12-22 %s:10 tar: write error: No space left on device\n' % new[9:11]
    + '2026-12-22 %s:10 deploy %s aborted (current unchanged)\n' % (new[9:11], new)
    + '2026-12-22 16:31:44 ops: removed old core dumps in /var/crash, disk usage 100% -> 61%\n')
'''
S1 = (KILL + "; rm -rf /var/tmp/.lab1; mkdir -p /var/tmp/.lab1; " + put('/var/tmp/.lab1/gen.py', GEN1) + "; python3 /var/tmp/.lab1/gen.py; rm -f /var/tmp/.lab1/gen.py")
TREE1 = "(cd \"$1\" && find . -type f | LC_ALL=C sort | xargs -r sha256sum)"
C1A = ("N=$(cat /var/tmp/.lab1/new); [ -L /srv/app/current ] && [ \"$(readlink -f /srv/app/current)\" = /srv/app/releases/$N ] && "
       "set -- /srv/app/releases/$N && [ \"$" + TREE1 + "\" = \"$(cat /var/tmp/.lab1/want)\" ]")
C1B = ("P=$(cat /var/tmp/.lab1/prev); N=$(cat /var/tmp/.lab1/new); set -- /srv/app/releases/$P && [ \"$" + TREE1 + "\" = \"$(cat /var/tmp/.lab1/prevtree)\" ] && "
       "[ \"$(ls -A /srv/app/releases | LC_ALL=C sort | tr '\\n' ' ')\" = \"$(printf '%s\\n' $P $N | LC_ALL=C sort | tr '\\n' ' ')\" ]")
SOL1 = '''cat /srv/app/deploy.log; df -h /srv; readlink /srv/app/current; ls /srv/app/releases /srv/app/incoming /srv/artifacts
N=$(ls /srv/artifacts/*.tar.gz | sed 's/.*app-//; s/.tar.gz$//')
(cd /srv/app/incoming && sha256sum -c app-$N.tar.gz.sha256)      # FAILED: 받다가 끊긴 파일
(cd /srv/artifacts && sha256sum -c app-$N.tar.gz.sha256) || exit 1  # OK: 원본은 멀쩡하다
cp /srv/artifacts/app-$N.tar.gz /srv/app/incoming/
rm -rf /srv/app/releases/$N /srv/app/releases/$N.tmp
mkdir /srv/app/releases/$N.tmp && tar -xzf /srv/app/incoming/app-$N.tar.gz -C /srv/app/releases/$N.tmp
mv /srv/app/releases/$N.tmp /srv/app/releases/$N
ln -sfn releases/$N /srv/app/current.tmp && mv -T /srv/app/current.tmp /srv/app/current
readlink /srv/app/current; cat /srv/app/current/VERSION

# 디스크가 찬 채로 끊긴 배포는 "받은 파일" 과 "푼 폴더" 가 둘 다 반쯤이다. 공간을 비운 뒤 이어서 풀지 말고, 체크섬으로 원본을 확인한 뒤 처음부터 다시 푼다
# 새 폴더는 임시 이름에 풀고 다 풀린 뒤 이름을 바꾼다. 그러면 releases/ 에 보이는 폴더는 늘 완전하다. 롤백 대상인 이전 릴리스는 건드리지 않는다'''

# ---------------------------------------------------------------- 2. 배포하면 올린 파일이 사라진다
GEN2 = r'''
import io, os, random, shutil, tarfile, hashlib
r = random.SystemRandom()
shutil.rmtree('/srv/app', ignore_errors=True)
os.makedirs('/srv/app/releases'); os.makedirs('/srv/app/incoming')
def tgz(ver, path):
    b = io.BytesIO()
    with tarfile.open(fileobj=b, mode='w:gz') as t:
        for n, data in (('public/index.html', '<h1>web %s</h1>\n' % ver), ('public/uploads/.keep', '')):
            d = data.encode(); i = tarfile.TarInfo(n); i.size = len(d); i.mtime = 1797700000; i.mode = 0o644; t.addfile(i, io.BytesIO(d))
    open(path, 'wb').write(b.getvalue())
vers = ['v41', 'v42', 'v43']
base = 1797400000
names = r.sample(['avatar-%d.png' % i for i in range(10, 99)], 6) + r.sample(['invoice-%d.pdf' % i for i in range(100, 999)], 5)
want = {}
k = 0
for vi, v in enumerate(vers):
    d = '/srv/app/releases/' + v
    tgz(v, '/var/tmp/.lab2/t.tar.gz'); os.makedirs(d)
    with tarfile.open('/var/tmp/.lab2/t.tar.gz') as t:
        t.extractall(d)
    cnt = (4, 3, 4)[vi]
    for _ in range(cnt):
        n = names[k]; k += 1
        data = os.urandom(r.randint(200, 3000)); p = d + '/public/uploads/' + n
        open(p, 'wb').write(data); t0 = base + vi * 86400 + r.randint(0, 80000); os.utime(p, (t0, t0))
        want[n] = hashlib.sha256(data).hexdigest()
    os.utime(d, (base + vi * 86400, base + vi * 86400))
# 손님이 v43 에서 avatar 하나를 다시 올렸다(v41 에도 같은 이름이 있다)
again = [n for n in names[:4] if n.startswith('avatar')][0]
data = os.urandom(r.randint(200, 3000)); p = '/srv/app/releases/v43/public/uploads/' + again
open(p, 'wb').write(data); t0 = base + 2 * 86400 + 85000; os.utime(p, (t0, t0)); want[again] = hashlib.sha256(data).hexdigest()
os.symlink('releases/v43', '/srv/app/current')
tgz('v44', '/srv/app/incoming/web-v44.tar.gz')
open('/var/tmp/.lab2/want', 'w').write(''.join('%s %s\n' % (want[n], n) for n in sorted(want)))
open('/var/tmp/.lab2/mk.py', 'w').write('import io, sys, tarfile\n' + 'b = io.BytesIO()\nwith tarfile.open(fileobj=b, mode="w:gz") as t:\n'
    '    for n, data in (("public/index.html", "<h1>web %s</h1>\\n" % sys.argv[1]), ("public/uploads/.keep", "")):\n'
    '        d = data.encode(); i = tarfile.TarInfo(n); i.size = len(d); i.mode = 0o644; t.addfile(i, io.BytesIO(d))\n'
    'open(sys.argv[2], "wb").write(b.getvalue())\n')
'''
DEPLOY2 = '''#!/bin/sh
# 사용: deploy.sh 결과물.tar.gz   예) deploy.sh /srv/app/incoming/web-v44.tar.gz
# 결과물을 새 릴리스 폴더에 풀고 current 링크를 바꾼다
set -e
T=$1
V=$(basename "$T" .tar.gz | sed 's/^web-//')
R=/srv/app/releases/$V
rm -rf "$R"; mkdir -p "$R"
tar -xzf "$T" -C "$R"
ln -sfn "releases/$V" /srv/app/current.tmp && mv -T /srv/app/current.tmp /srv/app/current
echo "deployed $V"
'''
S2 = (KILL + "; rm -rf /var/tmp/.lab2; mkdir -p /var/tmp/.lab2; " + put('/var/tmp/.lab2/gen.py', GEN2) + "; python3 /var/tmp/.lab2/gen.py; rm -f /var/tmp/.lab2/gen.py /var/tmp/.lab2/t.tar.gz; "
      + put('/srv/app/deploy.sh', DEPLOY2) + "; chmod +x /srv/app/deploy.sh; "
      + put('/srv/app/incident.txt', '손님 문의: "어제까지 보이던 프로필 사진과 청구서 파일이 오늘 아침 배포 뒤 모두 사라졌어요."\n'
            '앱은 손님이 올린 파일을 current/public/uploads/ 에 저장합니다. 예전 릴리스 폴더(releases/)는 아직 지우지 않았습니다.\n'
            '다음 배포 대기: /srv/app/incoming/web-v44.tar.gz\n'))
# 모은 업로드가 기준과 같은가(이름과 내용). 채점이 넣고 지운 파일 말고 다른 것이 더 있어도 된다
HAS2 = "while read h n; do [ \"$(sha256sum < \"$1/$n\" 2>/dev/null | cut -d' ' -f1)\" = \"$h\" ] || exit 1; done < /var/tmp/.lab2/want"
C2A = ("[ -d /srv/app/shared/uploads ] && [ ! -L /srv/app/shared/uploads ] && ( set -- /srv/app/shared/uploads; " + HAS2 + " ) && "
       "[ -L /srv/app/current/public/uploads ] && [ \"$(readlink -f /srv/app/current/public/uploads)\" = /srv/app/shared/uploads ]")
C2B = ("V=t$$; O=$(readlink /srv/app/current); ( python3 /var/tmp/.lab2/mk.py $V /var/tmp/.lab2/web-$V.tar.gz && (cd / && sh /srv/app/deploy.sh /var/tmp/.lab2/web-$V.tar.gz >/dev/null 2>&1) && "
       "rm -f /var/tmp/.lab2/web-$V.tar.gz && grep -q \"web $V\" /srv/app/current/public/index.html && [ \"$(readlink -f /srv/app/current)\" = /srv/app/releases/$V ] && "
       "[ -L /srv/app/current/public/uploads ] && [ \"$(readlink -f /srv/app/current/public/uploads)\" = /srv/app/shared/uploads ] && "
       "( set -- /srv/app/current/public/uploads; " + HAS2 + " ) && echo $V > /srv/app/current/public/uploads/probe-$V && [ -f /srv/app/shared/uploads/probe-$V ] && "
       "rm -f /srv/app/shared/uploads/probe-$V && rm -rf /srv/app/releases/$V/public/uploads/uploads && [ ! -e /srv/app/releases/$V/public/uploads/uploads ] ); r=$?; "
       "rm -f /var/tmp/.lab2/web-$V.tar.gz /srv/app/shared/uploads/probe-$V; [ -n \"$O\" ] && ln -sfn \"$O\" /srv/app/current.lab && mv -T /srv/app/current.lab /srv/app/current; "
       "rm -rf /srv/app/releases/$V; exit $r")
SOL2 = '''cat /srv/app/incident.txt; ls -l /srv/app/releases/*/public/uploads/
mkdir -p /srv/app/shared/uploads
# 오래된 릴리스부터 복사한다. 같은 이름은 나중 것이 덮어써서 최근에 올린 파일이 남는다
for v in $(ls -tr /srv/app/releases); do cp -p /srv/app/releases/$v/public/uploads/* /srv/app/shared/uploads/ 2>/dev/null || true; done
ls -l /srv/app/shared/uploads
cur=$(readlink -f /srv/app/current)
rm -rf $cur/public/uploads && ln -s /srv/app/shared/uploads $cur/public/uploads
sed -i 's|^tar -xzf "$T" -C "$R"$|tar -xzf "$T" -C "$R"\\nrm -rf "$R/public/uploads"\\nln -s /srv/app/shared/uploads "$R/public/uploads"|' /srv/app/deploy.sh
cat /srv/app/deploy.sh
sh /srv/app/deploy.sh /srv/app/incoming/web-v44.tar.gz; ls -l /srv/app/current/public/

# 릴리스 폴더는 배포 때마다 새로 만들어지는 "코드" 자리다. 손님이 만든 데이터(업로드·세션 파일·로그)는 릴리스 밖 shared/ 에 두고 링크로 잇는다
# public/uploads 가 폴더로 있으면 ln -s 는 그 안에 uploads 링크를 하나 더 만든다(-n 을 줘도 폴더는 못 바꾼다). 폴더를 먼저 지우고 링크를 건다'''

# ---------------------------------------------------------------- 3. 블루그린 전환 뒤 모두 로그아웃
APP3 = r'''import sys, os, hmac, hashlib, http.server, socketserver
# 사용: SECRET_KEY=... app.py 포트 색 — 세션 쿠키 sid=사용자.서명 을 SECRET_KEY 로 서명하고 확인한다
port, color = int(sys.argv[1]), sys.argv[2]
key = os.environ.get('SECRET_KEY', '')
if len(key) < 16:
    sys.exit('SECRET_KEY 가 없거나 너무 짧습니다')
def sign(u):
    return hmac.new(key.encode(), u.encode(), hashlib.sha256).hexdigest()[:32]
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        p, _, q = self.path.partition('?')
        hdr = {}
        if p == '/login':
            u = q.split('user=', 1)[1].split('&')[0] if 'user=' in q else ''
            if not u.isalnum():
                code, body = 400, 'user=영문숫자'
            else:
                code, body = 200, 'hello ' + u
                hdr['Set-Cookie'] = 'sid=%s.%s; Path=/; HttpOnly' % (u, sign(u))
        elif p == '/me':
            sid = ''
            for c in self.headers.get('Cookie', '').split(';'):
                c = c.strip()
                if c.startswith('sid='):
                    sid = c[4:]
            u, _, s = sid.partition('.')
            if u and hmac.compare_digest(s, sign(u)):
                code, body = 200, u
            else:
                code, body = 401, 'login required'
        elif p == '/version':
            code, body = 200, color
        else:
            code, body = 404, 'not found'
        b = (body + '\n').encode()
        self.send_response(code)
        for k, v in hdr.items():
            self.send_header(k, v)
        self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a):
        pass
class S(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True; allow_reuse_address = True
srv = S(('127.0.0.1', port), H)
open('/run/shop-%d.pid' % port, 'w').write('%d\n' % os.getpid())
srv.serve_forever()
'''
START_BLUE = '''#!/bin/sh
# 사용: start.sh — blue 를 8081 에 띄운다
export SECRET_KEY="$(cat /srv/shop/shared/secret.key)"
setsid python3 /srv/shop/releases/blue/app.py 8081 blue </dev/null >>/srv/shop/shared/log/blue.log 2>&1 &
'''
START_GREEN = '''#!/bin/sh
# 사용: start.sh — green 을 8082 에 띄운다
# 보안 강화(배포 PR #214): 키를 파일에 두지 않고 띄울 때마다 새로 만든다
export SECRET_KEY="$(head -c 24 /dev/urandom | base64)"
setsid python3 /srv/shop/releases/green/app.py 8082 green </dev/null >>/srv/shop/shared/log/green.log 2>&1 &
'''
STOP3 = '''#!/bin/sh
# 사용: stop.sh 포트 — 그 포트의 앱을 멈춘다
[ -s /run/shop-$1.pid ] && kill $(cat /run/shop-$1.pid) 2>/dev/null
rm -f /run/shop-$1.pid
exit 0
'''
S3 = (KILL + "; rm -rf /srv/shop /var/tmp/.lab3 /run/shop-*.pid; mkdir -p /srv/shop/releases/blue /srv/shop/releases/green /srv/shop/shared/log /srv/shop/bin /var/tmp/.lab3; "
      + put('/var/tmp/.lab3/app.py', APP3) + "; cp /var/tmp/.lab3/app.py /srv/shop/releases/blue/app.py; cp /var/tmp/.lab3/app.py /srv/shop/releases/green/app.py; "
      + put('/srv/shop/releases/blue/start.sh', START_BLUE) + "; " + put('/srv/shop/releases/green/start.sh', START_GREEN) + "; " + put('/srv/shop/bin/stop.sh', STOP3) + "; "
      "chmod +x /srv/shop/releases/*/start.sh /srv/shop/bin/stop.sh; (umask 077; head -c 32 /dev/urandom | od -An -tx1 | tr -d ' \\n' > /srv/shop/shared/secret.key); "
      "sha256sum < /srv/shop/shared/secret.key > /var/tmp/.lab3/keysum; "
      "sh /srv/shop/releases/blue/start.sh; sh /srv/shop/releases/green/start.sh; " + wait_http('http://127.0.0.1:8081/version') + "; " + wait_http('http://127.0.0.1:8082/version') + "; "
      "cat /run/shop-8081.pid > /var/tmp/.lab3/bluepid; "
      + put('/srv/shop/incident.txt', '14:00 로드밸런서를 blue(127.0.0.1:8081) 에서 green(127.0.0.1:8082) 으로 돌렸습니다.\n'
            '14:01 부터 "로그인했는데 다시 로그인하래요" 문의가 쏟아졌고, green 의 /me 가 401 을 냅니다. 롤백 대비로 blue 는 그대로 떠 있습니다.\n'
            '로그인: curl -i "http://127.0.0.1:8081/login?user=kim"   세션 확인: curl -H "Cookie: sid=..." http://127.0.0.1:8082/me\n'))
COOKIE3 = "ck() { curl -s -m 2 -D - -o /dev/null \"http://127.0.0.1:$1/login?user=$2\" | tr -d '\\r' | sed -n 's/^[Ss]et-[Cc]ookie: \\(sid=[^;]*\\).*/\\1/p'; }; "
SAME3 = ("[ \"$(sha256sum < /srv/shop/shared/secret.key)\" = \"$(cat /var/tmp/.lab3/keysum)\" ] && [ \"$(cat /run/shop-8081.pid 2>/dev/null)\" = \"$(cat /var/tmp/.lab3/bluepid)\" ] && "
         "kill -0 $(cat /var/tmp/.lab3/bluepid) && cmp -s /srv/shop/releases/blue/app.py /var/tmp/.lab3/app.py && cmp -s /srv/shop/releases/green/app.py /var/tmp/.lab3/app.py")
C3A = (COOKIE3 + "u=u$$; c=$(ck 8081 $u); [ -n \"$c\" ] && [ \"$(curl -s -m 2 -H \"Cookie: $c\" http://127.0.0.1:8082/me)\" = \"$u\" ] && "
       "g=$(ck 8082 g$u); [ -n \"$g\" ] && [ \"$(curl -s -m 2 -H \"Cookie: $g\" http://127.0.0.1:8081/me)\" = \"g$u\" ]")
C3B = ("[ \"$(curl -s -m 2 http://127.0.0.1:8082/version)\" = green ] && gp=$(cat /run/shop-8082.pid) && tr '\\0' ' ' < /proc/$gp/cmdline | grep -q '/srv/shop/releases/green/app.py 8082' && "
       "f=$(head -c 16 /dev/urandom | od -An -tx1 | tr -d ' \\n') && [ \"$(curl -s -m 2 -o /dev/null -w '%{http_code}' -H \"Cookie: sid=u$$.$f\" http://127.0.0.1:8082/me)\" = 401 ] && "
       "[ \"$(curl -s -m 2 -o /dev/null -w '%{http_code}' http://127.0.0.1:8082/me)\" = 401 ] && " + SAME3)
SOL3 = '''cat /srv/shop/incident.txt; cat /srv/shop/releases/blue/start.sh /srv/shop/releases/green/start.sh
c=$(curl -s -D - -o /dev/null "http://127.0.0.1:8081/login?user=kim" | tr -d '\\r' | sed -n 's/^Set-Cookie: \\(sid=[^;]*\\).*/\\1/p')
curl -s -H "Cookie: $c" http://127.0.0.1:8082/me      # login required: green 은 다른 키로 확인한다
sed -i 's|^export SECRET_KEY=.*|export SECRET_KEY="$(cat /srv/shop/shared/secret.key)"|' /srv/shop/releases/green/start.sh
sh /srv/shop/bin/stop.sh 8082; sleep 0.3; sh /srv/shop/releases/green/start.sh; sleep 1
curl -s -H "Cookie: $c" http://127.0.0.1:8082/me      # kim

# 세션 쿠키를 서명하는 키는 "모든 인스턴스가 함께 쓰는 설정" 이다. 색(blue/green)이나 배포마다 키가 다르면 전환하는 순간 모든 세션이 무효가 된다
# 키를 바꾸고 싶다면 배포와 따로, 옛 키로도 확인해 주는 기간을 두고 바꾼다. 공유 키 파일을 새로 만들면 blue 의 세션까지 깨지니 건드리지 않는다'''

# ---------------------------------------------------------------- 4. 카나리가 옛 형식 캐시를 읽는다
APP4 = r'''import sys, os, json, socket, http.server, socketserver
# 사용: app.py 설정파일 — 상품 정보를 Redis(127.0.0.1:6379)에 캐시한다. 키: <CACHE_PREFIX>product:<id>
conf = {}
for line in open(sys.argv[1]):
    line = line.strip()
    if line and not line.startswith('#') and '=' in line:
        k, v = line.split('=', 1); conf[k.strip()] = v.strip()
PORT, PREFIX, VER = int(conf['PORT']), conf.get('CACHE_PREFIX', ''), 'VERSION'
def redis(*args):
    s = socket.create_connection(('127.0.0.1', 6379), timeout=2)
    s.sendall(('*%d\r\n' % len(args) + ''.join('$%d\r\n%s\r\n' % (len(a.encode()), a) for a in args)).encode())
    f = s.makefile('rb'); line = f.readline()
    if line[:1] == b'$':
        n = int(line[1:])
        v = None if n < 0 else f.read(n + 2)[:-2].decode()
    elif line[:1] == b'-':
        raise RuntimeError(line.decode().strip())
    else:
        v = line[1:].decode().strip()
    s.close(); return v
def load(pid):
    return json.load(open('/srv/catalog/products.json'))[str(pid)]
def encode(p):
    return ENCODE
def decode(v):
    return DECODE
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            parts = self.path.strip('/').split('/')
            if parts == ['version']:
                code, body = 200, VER
            elif len(parts) == 2 and parts[0] == 'product' and parts[1].isdigit():
                key = PREFIX + 'product:' + parts[1]
                v = redis('GET', key)
                if v is None:
                    v = encode(load(parts[1])); redis('SET', key, v, 'EX', '604800')
                p = decode(v)
                code, body = 200, OUT
            else:
                code, body = 404, 'not found'
        except Exception as e:
            code, body = 500, 'error: %r' % e
        b = (body + '\n').encode()
        self.send_response(code); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def log_message(self, *a):
        pass
class S(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True; allow_reuse_address = True
srv = S(('127.0.0.1', PORT), H)
open('/run/catalog-%d.pid' % PORT, 'w').write('%d\n' % os.getpid())
srv.serve_forever()
'''
APP4_V1 = (APP4.replace("'VERSION'", "'v1'").replace('ENCODE', "'%s|%d' % (p['name'], p['price'])")
           .replace('DECODE', "dict(zip(('name', 'price'), v.split('|'))) if v.count('|') == 1 else int('형식이 다른 캐시 값')")
           .replace('OUT', "'%s %s' % (p['name'], p['price'])"))
APP4_V2 = (APP4.replace("'VERSION'", "'v2'").replace('ENCODE', "json.dumps({'name': p['name'], 'price': p['price'], 'currency': 'KRW'})")
           .replace('DECODE', 'json.loads(v)').replace('OUT', "json.dumps({'id': int(parts[1]), 'name': p['name'], 'price': p['price'], 'currency': p['currency']})"))
START4 = '''#!/bin/sh
# 사용: start.sh — 이 릴리스를 app.conf 대로 띄운다
D=$(dirname "$(readlink -f "$0")")
setsid python3 $D/app.py $D/app.conf </dev/null >>/srv/catalog/app.log 2>&1 &
'''
STOP4 = '''#!/bin/sh
# 사용: stop.sh 포트 — 그 포트의 앱을 멈춘다
[ -s /run/catalog-$1.pid ] && kill $(cat /run/catalog-$1.pid) 2>/dev/null
rm -f /run/catalog-$1.pid
exit 0
'''
GEN4 = r'''
import json, random
r = random.SystemRandom()
n = r.randint(6, 10)
names = r.sample(['pen', 'cup', 'bag', 'hat', 'mug', 'cap', 'map', 'box', 'jar', 'kit', 'fan', 'mat'], n)
d = {str(i + 1): {'name': names[i], 'price': r.randint(10, 990) * 100} for i in range(n)}
json.dump(d, open('/srv/catalog/products.json', 'w'), indent=1)
'''
S4 = (KILL + "; rm -rf /srv/catalog /var/tmp/.lab4 /run/catalog-*.pid; mkdir -p /srv/catalog/releases/v1 /srv/catalog/releases/v2 /srv/catalog/bin /var/tmp/.lab4; "
      "redis-server --port 6379 --bind 127.0.0.1 --daemonize yes --save '' --appendonly no >/dev/null; "
      + put('/var/tmp/.lab4/gen.py', GEN4) + "; python3 /var/tmp/.lab4/gen.py; "
      + put('/var/tmp/.lab4/v1.py', APP4_V1) + "; " + put('/var/tmp/.lab4/v2.py', APP4_V2) + "; "
      "cp /var/tmp/.lab4/v1.py /srv/catalog/releases/v1/app.py; cp /var/tmp/.lab4/v2.py /srv/catalog/releases/v2/app.py; "
      + put('/srv/catalog/releases/v1/app.conf', '# v1 설정\nPORT=8001\nCACHE_PREFIX=\n') + "; " + put('/srv/catalog/releases/v2/app.conf', '# v2 설정\nPORT=8002\nCACHE_PREFIX=\n') + "; "
      + put('/srv/catalog/releases/v1/start.sh', START4) + "; cp /srv/catalog/releases/v1/start.sh /srv/catalog/releases/v2/start.sh; " + put('/srv/catalog/bin/stop.sh', STOP4) + "; "
      "chmod +x /srv/catalog/releases/*/start.sh /srv/catalog/bin/stop.sh; "
      "i=0; while [ $i -lt 50 ] && ! redis-cli ping >/dev/null 2>&1; do sleep 0.1; i=$((i+1)); done; "
      "sh /srv/catalog/releases/v1/start.sh; sh /srv/catalog/releases/v2/start.sh; " + wait_http('http://127.0.0.1:8001/version') + "; " + wait_http('http://127.0.0.1:8002/version') + "; "
      "for id in $(python3 -c 'import json; print(\" \".join(json.load(open(\"/srv/catalog/products.json\"))))'); do curl -s -o /dev/null http://127.0.0.1:8001/product/$id; done; "
      "cat /run/catalog-8001.pid > /var/tmp/.lab4/v1pid; "
      + put('/srv/catalog/incident.txt', '카나리 배포: 손님 10% 를 v2(127.0.0.1:8002) 로 보냈더니 v2 의 상품 조회가 모두 500 입니다. 나머지 90% 는 v1(8001)이 받고 있고 정상입니다.\n'
            '두 버전은 같은 Redis(127.0.0.1:6379)를 캐시로 씁니다. 카나리는 하루 동안 v1 과 함께 돌릴 예정입니다.\n'
            '확인: curl http://127.0.0.1:8002/product/1\n'))
CHK4 = r'''
import json, re, socket, subprocess, sys, urllib.request, urllib.error
prods = json.load(open('/srv/catalog/products.json'))
def get(port, pid):
    try:
        with urllib.request.urlopen('http://127.0.0.1:%d/product/%s' % (port, pid), timeout=3) as r:
            return r.status, r.read().decode().strip()
    except urllib.error.HTTPError as e:
        return e.code, ''
mode = sys.argv[1]
if mode == 'serve':
    for pid, p in prods.items():
        c, b = get(8002, pid)
        if c != 200: sys.exit('v2 %s: %s' % (pid, c))
        j = json.loads(b)
        if j['price'] != p['price'] or j['name'] != p['name']: sys.exit('v2 값')
    for pid, p in prods.items():
        c, b = get(8001, pid)
        if c != 200 or b != '%s %s' % (p['name'], p['price']): sys.exit('v1 %s: %s' % (pid, c))
else:
    def cli(*a):
        return subprocess.run(['redis-cli', '--raw'] + list(a), capture_output=True, text=True).stdout
    keys = [k for k in cli('--scan').split('\n') if k]
    old = [k for k in keys if re.fullmatch(r'product:\d+', k)]
    if sorted(old) != sorted('product:' + i for i in prods): sys.exit('v1 키 목록')
    for k in old:
        v = cli('GET', k).rstrip('\n'); p = prods[k.split(':')[1]]
        if v != '%s|%d' % (p['name'], p['price']): sys.exit('v1 키 값 ' + k)
    new = [k for k in keys if k not in old and k.endswith('product:1')]
    if not new or not all(cli('GET', k).startswith('{') for k in new): sys.exit('v2 키')
'''
SAME4 = ("[ \"$(cat /run/catalog-8001.pid 2>/dev/null)\" = \"$(cat /var/tmp/.lab4/v1pid)\" ] && kill -0 $(cat /var/tmp/.lab4/v1pid) && "
         "cmp -s /srv/catalog/releases/v1/app.py /var/tmp/.lab4/v1.py && cmp -s /srv/catalog/releases/v2/app.py /var/tmp/.lab4/v2.py && "
         "[ \"$(curl -s -m 2 http://127.0.0.1:8002/version)\" = v2 ]")
C4A = put('/var/tmp/.lab4/chk.py', CHK4) + " && python3 /var/tmp/.lab4/chk.py serve && " + SAME4
C4B = put('/var/tmp/.lab4/chk.py', CHK4) + " && curl -s -m 2 -o /dev/null http://127.0.0.1:8002/product/1 && curl -s -m 2 -o /dev/null http://127.0.0.1:8001/product/1 && python3 /var/tmp/.lab4/chk.py keys && " + SAME4
SOL4 = '''cat /srv/catalog/incident.txt; curl -s http://127.0.0.1:8002/product/1
redis-cli --scan | head; redis-cli get product:1          # v1 이 넣은 "이름|가격" 형식
grep -n "PREFIX\\|product:" /srv/catalog/releases/v2/app.py | head; cat /srv/catalog/releases/v2/app.conf
sed -i 's/^CACHE_PREFIX=.*/CACHE_PREFIX=v2:/' /srv/catalog/releases/v2/app.conf
sh /srv/catalog/bin/stop.sh 8002; sleep 0.3; sh /srv/catalog/releases/v2/start.sh; sleep 1
curl -s http://127.0.0.1:8002/product/1; curl -s http://127.0.0.1:8001/product/1
redis-cli --scan | sort

# 캐시 값의 형식이 바뀌는 배포에서는 옛 버전과 새 버전이 같은 키를 함께 읽고 쓴다(카나리·블루그린·롤링 모두). 새 버전 키에 버전 접두어를 붙여 서로의 값을 읽지 않게 한다
# FLUSHALL 이나 옛 키를 새 형식으로 바꿔 쓰는 것은 아직 도는 v1 을 깨뜨린다. 접두어를 나누면 롤백해도 v1 캐시가 그대로 남는다'''

# ---------------------------------------------------------------- 5. 배포 직후 옛 HTML 이 찾는 에셋이 404
MK5 = r'''import hashlib, io, os, sys, tarfile
# 사용: mk.py 버전 출력.tar.gz — 해시 이름 에셋이 든 웹 결과물을 만들고, 그 에셋 이름을 찍는다
ver, out = sys.argv[1], sys.argv[2]
salt = open('/var/tmp/.lab5/salt').read().strip()
js = 'console.log("app %s %s");\n' % (ver, salt) * 40
css = 'body{--v:"%s %s"}\n' % (ver, salt) * 40
hj, hc = hashlib.sha256(js.encode()).hexdigest()[:10], hashlib.sha256(css.encode()).hexdigest()[:10]
aj, ac = 'app.%s.js' % hj, 'app.%s.css' % hc
html = '<!doctype html>\n<title>shop %s</title>\n<link rel="stylesheet" href="/assets/%s">\n<script src="/assets/%s"></script>\n' % (ver, ac, aj)
files = {'public/index.html': html, 'public/assets/' + aj: js, 'public/assets/' + ac: css, 'public/assets/manifest.txt': aj + '\n' + ac + '\n'}
b = io.BytesIO()
with tarfile.open(fileobj=b, mode='w:gz') as t:
    for n in sorted(files):
        d = files[n].encode(); i = tarfile.TarInfo(n); i.size = len(d); i.mode = 0o644; i.mtime = 1797700000; t.addfile(i, io.BytesIO(d))
open(out, 'wb').write(b.getvalue())
print(aj); print(ac)
'''
SERVE5 = r'''import http.server, socketserver, functools, os
# /srv/web/current/public 을 8080 에서 내준다(요청마다 링크를 따라가므로 current 를 바꾸면 바로 새 릴리스가 나간다)
class S(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True; allow_reuse_address = True
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt, *a):
        with open('/srv/web/access.log', 'a') as f:
            f.write('%s "%s" %s\n' % (self.log_date_time_string(), self.requestline, a[1] if len(a) > 1 else '-'))
    def log_error(self, *a):
        pass
S(('127.0.0.1', 8080), functools.partial(H, directory='/srv/web/current/public')).serve_forever()
'''
DEPLOY5 = '''#!/bin/sh
# 사용: deploy.sh 결과물.tar.gz   예) deploy.sh /srv/web/incoming/web-43.tar.gz
# 결과물을 새 릴리스 폴더에 풀고 current 링크를 바꾼다(웹 서버는 요청마다 current 를 따라간다)
set -e
T=$1
V=$(basename "$T" .tar.gz | sed 's/^web-//')
R=/srv/web/releases/$V
rm -rf "$R"; mkdir -p "$R"
tar -xzf "$T" -C "$R"
ln -sfn "releases/$V" /srv/web/current.tmp && mv -T /srv/web/current.tmp /srv/web/current
echo "deployed $V"
'''
S5 = (KILL + "; rm -rf /srv/web /var/tmp/.lab5; mkdir -p /srv/web/releases /srv/web/incoming /var/tmp/.lab5; "
      "head -c 8 /dev/urandom | od -An -tx1 | tr -d ' \\n' > /var/tmp/.lab5/salt; "
      + put('/var/tmp/.lab5/mk.py', MK5) + "; " + put('/var/tmp/.lab5/serve.py', SERVE5) + "; " + put('/srv/web/deploy.sh', DEPLOY5) + "; chmod +x /srv/web/deploy.sh; cp /srv/web/deploy.sh /var/tmp/.lab5/deploy.orig; "
      "for v in 41 42 43; do python3 /var/tmp/.lab5/mk.py $v /srv/web/incoming/web-$v.tar.gz >/dev/null; done; "
      "sh /srv/web/deploy.sh /srv/web/incoming/web-41.tar.gz >/dev/null; "
      "(setsid python3 /var/tmp/.lab5/serve.py </dev/null >/dev/null 2>&1 &); " + wait_http('http://127.0.0.1:8080/') + "; "
      "o=$(sed -n 's/.*src=\"\\([^\"]*\\)\".*/\\1/p' /srv/web/current/public/index.html); curl -s -o /dev/null http://127.0.0.1:8080/; curl -s -o /dev/null http://127.0.0.1:8080$o; "
      "sh /srv/web/deploy.sh /srv/web/incoming/web-42.tar.gz >/dev/null; curl -s -o /dev/null http://127.0.0.1:8080$o; curl -s -o /dev/null http://127.0.0.1:8080$o; "
      + put('/srv/web/incident.txt', '어제 web-42 를 배포한 직후 몇 분 동안 화면이 깨졌다는 문의가 많았습니다(접근 기록: /srv/web/access.log).\n'
            'index.html 은 CDN 과 브라우저에 최대 10분 캐시됩니다. 에셋 이름에는 내용 해시가 들어 있고, 빌드는 그 릴리스가 만든 에셋 이름을 public/assets/manifest.txt 에 적습니다.\n'
            '오늘 web-43 을 배포해야 합니다(/srv/web/incoming/web-43.tar.gz).\n'))
CODE5 = "code() { curl -s -m 2 -o /dev/null -w '%{http_code}' http://127.0.0.1:8080/assets/$1; }; "
# 시험 배포 a·b 를 하고 검사한 뒤, current 를 원래 링크로 되돌리고 시험 릴리스를 지운다
def test5(body):
    return ("O=$(readlink /srv/web/current); ( " + body + " ); r=$?; rm -f /var/tmp/.lab5/web-a$$.tar.gz /var/tmp/.lab5/web-b$$.tar.gz; "
            "[ -n \"$O\" ] && ln -sfn \"$O\" /srv/web/current.lab && mv -T /srv/web/current.lab /srv/web/current; rm -rf /srv/web/releases/a$$ /srv/web/releases/b$$; exit $r")
C5A = test5(CODE5 + "P=$(readlink -f /srv/web/current) && [ -s $P/public/assets/manifest.txt ] && cp $P/public/assets/manifest.txt /var/tmp/.lab5/p.txt && "
       "python3 /var/tmp/.lab5/mk.py a$$ /var/tmp/.lab5/web-a$$.tar.gz > /var/tmp/.lab5/a.txt && python3 /var/tmp/.lab5/mk.py b$$ /var/tmp/.lab5/web-b$$.tar.gz > /var/tmp/.lab5/b.txt && "
       "(cd / && sh /srv/web/deploy.sh /var/tmp/.lab5/web-a$$.tar.gz >/dev/null 2>&1) && (cd / && sh /srv/web/deploy.sh /var/tmp/.lab5/web-b$$.tar.gz >/dev/null 2>&1) && "
       "rm -f /var/tmp/.lab5/web-a$$.tar.gz /var/tmp/.lab5/web-b$$.tar.gz && curl -s -m 2 http://127.0.0.1:8080/ | grep -q \"shop b$$\" && "
       "for a in $(cat /var/tmp/.lab5/b.txt /var/tmp/.lab5/a.txt); do [ \"$(code $a)\" = 200 ] || exit 1; done && "
       "for a in $(cat /var/tmp/.lab5/p.txt); do [ \"$(code $a)\" = 404 ] || exit 1; done")
C5B = test5("python3 /var/tmp/.lab5/mk.py a$$ /var/tmp/.lab5/web-a$$.tar.gz >/dev/null && python3 /var/tmp/.lab5/mk.py b$$ /var/tmp/.lab5/web-b$$.tar.gz >/dev/null && "
       "(cd / && sh /srv/web/deploy.sh /var/tmp/.lab5/web-a$$.tar.gz >/dev/null 2>&1) && (cd / && sh /srv/web/deploy.sh /var/tmp/.lab5/web-b$$.tar.gz >/dev/null 2>&1) && "
       "[ \"$(readlink -f /srv/web/current)\" = /srv/web/releases/b$$ ] && "
       "V=$(readlink -f /srv/web/current) && cnt=$(ls $V/public/assets | grep -cv '^manifest.txt$') && [ \"$cnt\" -le 4 ] && "
       "[ \"$(wc -l < $V/public/assets/manifest.txt)\" = 2 ] && while read a; do [ -f $V/public/assets/$a ] || exit 1; done < $V/public/assets/manifest.txt && "
       "grep -q 'src=\"/assets/' $V/public/index.html && [ -s /srv/web/deploy.sh ]")
SOL5 = '''cat /srv/web/incident.txt; grep ' 404' /srv/web/access.log
cat > /srv/web/deploy.sh <<'EOF'
#!/bin/sh
# 사용: deploy.sh 결과물.tar.gz
set -e
T=$1
V=$(basename "$T" .tar.gz | sed 's/^web-//')
R=/srv/web/releases/$V
P=$(readlink -f /srv/web/current || true)          # 지금 나가고 있는(직전) 릴리스
rm -rf "$R"; mkdir -p "$R"
tar -xzf "$T" -C "$R"
# 직전 릴리스가 만든 에셋만 새 릴리스에 이어 둔다(그 전 것까지 이으면 계속 쌓인다)
if [ -n "$P" ] && [ -f "$P/public/assets/manifest.txt" ]; then
  while read a; do [ -n "$a" ] && cp -n "$P/public/assets/$a" "$R/public/assets/"; done < "$P/public/assets/manifest.txt"
fi
ln -sfn "releases/$V" /srv/web/current.tmp && mv -T /srv/web/current.tmp /srv/web/current
echo "deployed $V"
EOF
sh /srv/web/deploy.sh /srv/web/incoming/web-43.tar.gz; ls /srv/web/current/public/assets

# 캐시된 옛 index.html 은 배포 뒤에도 몇 분 동안 옛 해시 이름의 에셋을 부른다. 새 릴리스에 그 에셋이 없으면 404 로 화면이 깨진다
# 직전 릴리스의 에셋을 이어 두면 된다. 이어 받은 것까지 다시 넘기지 않도록 manifest(그 릴리스가 직접 만든 이름)만 따라간다'''

b = SetBuilder(1512, '배포 장애 손연습 4: 반쯤 받은 결과물, 배포하면 사라지는 업로드, 블루그린 뒤 풀린 로그인, 버전끼리 섞인 캐시, 404 가 난 옛 에셋',
               '배포는 끝났는데 손님 쪽에서 터진 장애를 진짜 파일·웹 앱·Redis 로 복구합니다. 디스크가 차서 반쯤 받고 반쯤 푼 릴리스를 체크섬으로 알아보고 다시 풀고, '
               '릴리스 폴더에 쌓이던 업로드를 shared 로 모으고, 블루그린 전환 뒤 풀린 로그인을 되살리고, 카나리로 띄운 새 버전에서만 나는 500 을 고치고, '
               '캐시된 옛 HTML 이 찾는 에셋을 새 릴리스에 이어 둡니다.',
               'linux', '배포 파이프라인', 158, 144, '🧯',
               [{"title": "GNU tar: 압축 파일 다루기", "url": "https://www.gnu.org/software/tar/manual/html_node/gzip.html"},
                {"title": "Capistrano: 릴리스 폴더 구조(shared, linked_dirs)", "url": "https://capistranorb.com/documentation/getting-started/structure/"},
                {"title": "Python hmac", "url": "https://docs.python.org/3/library/hmac.html"},
                {"title": "Redis SCAN", "url": "https://redis.io/docs/latest/commands/scan/"},
                {"title": "MDN: Cache-Control", "url": "https://developer.mozilla.org/en-US/docs/Web/HTTP/Headers/Cache-Control"}], 1512)
b.use_case = '배포 뒤 "파일이 사라졌어요", "다시 로그인하래요", "새 버전만 500", "화면이 깨져요" 같은 문의가 왔을 때 원인을 찾아 손님 데이터를 지키며 고칠 수 있어요.'

# 1
b.nt('디스크가 차서 멈춘 배포가 남긴 반쪽 릴리스',
     '`/srv/app/deploy.log` 를 읽어 보세요. 오후 배포가 결과물을 받고 푸는 도중 디스크가 가득 차서 멈췄고, 운영자가 공간은 이미 비웠습니다. '
     '`/srv/app/incoming/` 에는 받아 둔 결과물(`app-<릴리스>.tar.gz`)과 체크섬 파일, `/srv/app/releases/` 에는 지금 도는 릴리스와 이번에 풀다 만 릴리스 폴더가 있습니다. '
     '결과물 저장소 원본은 `/srv/artifacts/` 에 있습니다.\n\n'
     '이번 릴리스 배포를 마무리하세요.\n\n'
     '- `/srv/app/releases/<이번 릴리스>` 에는 결과물의 내용이 **빠짐없이 그대로**(파일 목록과 내용 모두) 들어 있다\n'
     '- `/srv/app/current` 는 링크 그대로 두고 이번 릴리스를 가리킨다\n'
     '- 지금 도는 이전 릴리스 폴더는 한 글자도 바뀌지 않는다(롤백 대상)\n'
     '- `/srv/app/releases/` 에는 두 릴리스 폴더만 남는다(임시 폴더나 반쪽 폴더를 남기지 않는다)',
     '반쯤 풀린 폴더에 그대로 덮어 풀기 전에, 풀 재료가 온전한지부터 보세요. 체크섬 파일은 그 파일이 있는 폴더에서 `sha256sum -c` 로 맞춰 봅니다. current 를 바꾼 뒤에는 `ls -l` 로 그것이 여전히 링크인지, 링크가 엉뚱한 폴더 안에 새로 생기지 않았는지 확인해 보세요.',
     SOL1, S1,
     [chk('이번 릴리스 폴더가 결과물과 똑같고 current 가 그쪽을 가리킨다', C1A),
      chk('이전 릴리스는 그대로이고 남은 폴더가 없다', C1B)])

# 2
b.nt('배포하면 손님이 올린 파일이 사라진다',
     '`/srv/app/incident.txt` 를 읽어 보세요. 앱은 손님이 올린 파일을 `current/public/uploads/` 에 저장하는데, 배포 스크립트 `/srv/app/deploy.sh` 는 릴리스마다 새 폴더를 만들어서 '
     '배포할 때마다 업로드가 예전 릴리스 폴더에 남겨집니다.\n\n'
     '- `/srv/app/shared/uploads/`(진짜 폴더)에 **모든 릴리스**에 흩어진 업로드를 모은다. 같은 이름이 여러 릴리스에 있으면 가장 최근 릴리스의 파일이 남는다\n'
     '- 지금 릴리스의 `public/uploads` 는 `/srv/app/shared/uploads` 를 가리키는 링크가 된다\n'
     '- `deploy.sh` 를 고쳐, 앞으로 배포한 새 릴리스의 `public/uploads` 도 그 링크가 되게 한다(결과물 안에는 빈 `public/uploads/` 폴더가 들어 있다)\n\n'
     '채점은 새 결과물을 만들어 `sh /srv/app/deploy.sh 결과물.tar.gz` 로 배포한 뒤, 새 `current` 로 업로드를 읽고 써 봅니다.',
     '릴리스 순서는 폴더 이름과 수정 시각으로 알 수 있습니다. 링크를 걸 자리에 폴더가 이미 있으면 `ln -s` 가 어디에 링크를 만드는지 `ls -l` 로 확인해 보세요.',
     SOL2, S2,
     [chk('흩어진 업로드가 한곳에 모였고 지금 릴리스가 그곳을 쓴다', C2A),
      chk('새로 배포한 릴리스도 같은 업로드를 읽고 쓴다', C2B)])

# 3
b.nt('green 으로 돌리자 모든 손님이 로그아웃됐다',
     '`/srv/shop/incident.txt` 를 읽어 보세요. 같은 앱이 blue(8081)와 green(8082)으로 떠 있고, 세션 쿠키는 환경 변수 `SECRET_KEY` 로 서명합니다. '
     '각 색은 `/srv/shop/releases/<색>/start.sh` 로 띄우고 `/srv/shop/bin/stop.sh 포트` 로 멈춥니다.\n\n'
     '원인을 찾아 고치세요.\n\n'
     '- blue 에서 로그인한 손님의 쿠키가 green 에서도 통하고, 그 반대도 통한다\n'
     '- green 은 `/srv/shop/releases/green/app.py` 로 8082 에 떠 있고, 서명이 틀린 쿠키나 쿠키 없는 요청에는 지금처럼 401 을 준다\n'
     '- 롤백 대비로 떠 있는 blue 프로세스는 재시작하지 않고, 공유 키 파일과 `app.py` 는 바꾸지 않는다',
     '`curl -D - -o /dev/null 주소` 는 응답 머리글(Set-Cookie)만 보여 줍니다. blue 에서 받은 쿠키를 green 의 `/me` 에 보내 보세요. 두 색의 `start.sh` 가 `SECRET_KEY` 를 어디서 얻는지 비교해 봅니다.',
     SOL3, S3,
     [chk('한 색에서 받은 쿠키가 다른 색에서도 통한다', C3A),
      chk('green 은 여전히 서명을 확인하고 blue·키 파일·앱 코드는 그대로다', C3B)])

# 4
b.nt('카나리로 띄운 새 버전만 캐시를 읽다가 500',
     '`/srv/catalog/incident.txt` 를 읽어 보세요. v1(8001)과 카나리 v2(8002)가 함께 돌며 같은 Redis 를 캐시로 씁니다. 각 버전은 `/srv/catalog/releases/<버전>/start.sh` 로 띄우고 '
     '`/srv/catalog/bin/stop.sh 포트` 로 멈추며, 띄울 때 같은 폴더의 `app.conf` 를 읽습니다.\n\n'
     '앱 코드(`app.py`)는 고치지 말고 고치세요.\n\n'
     '- v2 의 모든 상품 조회가 200 이고 값이 맞다. v1 도 계속 200 이다\n'
     '- 두 버전이 서로의 캐시 값을 읽지 않는다. v1 이 쓰는 키(`product:<번호>`)에는 v1 형식 값만 남고, v2 는 자기 키에 자기 형식으로 캐시한다\n'
     '- v1 프로세스는 재시작하지 않는다(카나리 동안 손님 90% 를 받는다)',
     '500 응답 본문에 오류가 찍힙니다. `redis-cli --scan` 으로 어떤 키가 있는지, 값이 어떤 모양인지 보세요. `app.py` 에서 키를 만드는 줄도 읽어 봅니다.',
     SOL4, S4,
     [chk('두 버전의 상품 조회가 모두 맞게 나온다', C4A),
      chk('두 버전의 캐시가 섞이지 않고 v1 은 그대로다', C4B)])

# 5
b.nt('배포 직후 캐시된 옛 화면이 부르는 에셋이 404',
     '`/srv/web/incident.txt` 와 `/srv/web/access.log` 를 읽어 보세요. 웹 서버(127.0.0.1:8080)는 `/srv/web/current/public` 을 내주고, 배포는 `sh /srv/web/deploy.sh 결과물.tar.gz` 로 합니다.\n\n'
     '`deploy.sh` 를 고쳐 다음을 지키게 하세요.\n\n'
     '- 배포가 끝나면 새 릴리스의 에셋과 **바로 전 릴리스가 만든 에셋**이 모두 200 이다\n'
     '- 그보다 더 오래된 릴리스가 만든 에셋은 이어 두지 않는다(배포마다 쌓이지 않게)\n'
     '- 각 릴리스의 `public/assets/manifest.txt` 는 그 릴리스가 만든 에셋 이름만 담은 채 그대로 둔다\n\n'
     '고친 뒤 web-43 을 배포해 보세요. 채점은 새 결과물 두 개를 차례로 배포한 뒤 웹 서버에 에셋을 요청합니다.',
     '404 가 난 이름이 어느 릴리스의 `manifest.txt` 에 있는지 찾아보세요. 이어 둘 에셋은 직전 릴리스 폴더의 `public/assets/` 에 이미 있습니다.',
     SOL5, S5,
     [chk('새 릴리스와 직전 릴리스의 에셋은 나가고 그보다 오래된 것은 나가지 않는다', C5A),
      chk('새 릴리스의 에셋 폴더와 manifest 가 깔끔하다', C5B)])

b.choice('세션 서명 키를 로그아웃 없이 바꾸기',
         '세션 쿠키 서명 키를 정기 교체해야 합니다(유출 의심은 없음). 앱은 blue·green 으로 배포되고 세션은 7일 동안 유효합니다. 손님이 로그아웃되지 않게 키를 바꾸는 방법으로 가장 알맞은 것은?',
         '쿠키는 손님 브라우저에 있어서 서버가 한꺼번에 다시 서명해 줄 수 없습니다. 이미 나간 쿠키를 얼마 동안 어떻게 받아 줄지 생각해 보세요.',
         ['두 색 모두 두 키로 확인하게 먼저 배포한 뒤 새 키로 서명하고, 7일이 지나면 옛 키를 뺀다',
          '새 키는 green 에만 넣고 blue 는 옛 키로 두어, 고정 세션(sticky)으로 손님을 색마다 나눠 보낸다',
          '전환 직전에 blue 에서 모든 손님의 세션 쿠키를 새 키로 다시 서명해 내려보내는 작업을 한 번 돌린다',
          '손님이 가장 적은 새벽에 두 색을 함께 새 키로 재시작해, 로그아웃되는 손님 수를 가장 적게 줄인다'], 0,
         '서명 키 교체의 기본은 "서명은 새 키, 확인은 새 키와 옛 키" 인 겹치는 기간입니다. 순서가 중요합니다. 먼저 두 색 모두 옛 키로 서명하면서 두 키로 확인하게 배포하고, '
         '그 배포가 다 끝난 뒤에 새 키로 서명을 바꿉니다. 한 색이 새 키로 서명하기 시작할 때 다른 색이 아직 옛 키로만 확인하면 그 쿠키가 거절되기 때문입니다. '
         '이미 나간 쿠키는 옛 키로 확인되고, 새로 나가는 쿠키는 새 키로 서명되며, '
         '세션 유효 기간(7일)이 지나면 옛 키로 서명된 쿠키가 남지 않으니 그때 옛 키를 뺍니다. 색마다 키를 다르게 두면 전환하는 순간 반대편 손님이 모두 로그아웃됩니다(실습 3의 사고). '
         '쿠키는 손님 브라우저에 있어 서버가 한꺼번에 다시 서명할 수 없고, 새벽에 바꿔도 그 시각에 로그인해 있던 손님은 모두 로그아웃됩니다.')

b.fill('해시 이름 에셋에 붙이는 캐시 머리글',
       '`app.3f9c2e1a07.js` 처럼 내용 해시가 이름에 든 에셋은 내용이 바뀌면 이름도 바뀝니다. 그래서 브라우저가 한 번 받은 뒤로는 다시 확인하지 않고 오래 쓰게 하려 합니다. 빈칸에 알맞은 지시어는?',
       '보기마다 브라우저나 CDN 에게 무엇을 시키는지 떠올려 보고, "같은 이름이면 내용도 영원히 같다" 는 이 에셋의 성질과 맞는 것을 고르세요.',
       'Cache-Control: public, max-age=31536000, {0}',
       ['immutable', 'no-cache', 'must-revalidate', 'private'], [0],
       '`immutable` 은 유효 기간 안에는 새로 고침을 해도 서버에 다시 묻지 않아도 된다는 뜻이라, 해시 이름 에셋에 맞습니다. 대신 이 에셋을 부르는 `index.html` 은 `no-cache`(쓰기 전에 늘 서버에 확인)로 짧게 둡니다. '
       '그래도 이미 받아 둔 옛 index.html 이 몇 분 동안 옛 이름을 부를 수 있어서, 배포는 직전 릴리스의 에셋을 이어 둡니다(실습 5). '
       '`no-cache`·`must-revalidate` 는 다시 확인하게 만드는 지시어이고, `private` 는 공유 캐시(CDN)에 담지 말라는 뜻이라 에셋에는 맞지 않습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /srv/app/deploy.log

# 받아 둔 파일은 끊긴 것이고(FAILED) 저장소의 원본은 멀쩡하다(OK)
cd /srv/app/incoming && sha256sum -c app-20261222-1505.tar.gz.sha256
cd /srv/artifacts && sha256sum -c app-20261222-1505.tar.gz.sha256

# 원본을 다시 받고, 반쪽 폴더를 지운 뒤 처음부터 푼다. 임시 이름에 다 푼 다음 이름을 바꾼다
cp /srv/artifacts/app-20261222-1505.tar.gz /srv/app/incoming/
cd /srv/app/releases
rm -rf 20261222-1505
mkdir 20261222-1505.tmp
tar -xzf /srv/app/incoming/app-20261222-1505.tar.gz -C 20261222-1505.tmp
mv 20261222-1505.tmp 20261222-1505
ls 20261222-1505

# 다 풀린 뒤에 링크를 바꾼다
ln -sfn releases/20261222-1505 /srv/app/current
readlink /srv/app/current; cat /srv/app/current/VERSION; ls /srv/app/releases

# 디스크가 찬 채로 끊긴 배포는 "받은 파일" 과 "푼 폴더" 가 둘 다 반쯤이다. 공간을 비운 뒤 이어서 풀지 말고, 체크섬으로 원본을 확인한 뒤 처음부터 다시 푼다
# 새 폴더는 임시 이름에 풀고 다 풀린 뒤 이름을 바꾼다. 그러면 releases/ 에 보이는 폴더는 늘 완전하다. 롤백 대상인 이전 릴리스는 건드리지 않는다''',
    2: '''cat /srv/app/incident.txt; ls -l /srv/app/releases/*/public/uploads/

# 오래된 릴리스부터(ls -tr) 복사하면, 같은 이름은 나중에 복사한 최근 파일이 남는다
mkdir -p /srv/app/shared/uploads
cd /srv/app/releases
for r in $(ls -tr); do cp -p $r/public/uploads/* /srv/app/shared/uploads/; done
ls -l /srv/app/shared/uploads

# 폴더가 있는 자리에 ln -s 를 하면 그 안에 링크가 생긴다. 폴더를 지우고 건다
cd /srv/app/current/public
rm -rf uploads
ln -s /srv/app/shared/uploads uploads

# 앞으로 배포할 릴리스도 풀고 나서 같은 일을 한다
```edit /srv/app/deploy.sh
 tar -xzf "$T" -C "$R"
+rm -rf "$R/public/uploads"
+ln -s /srv/app/shared/uploads "$R/public/uploads"
```

ls /srv/app/incoming
sh /srv/app/deploy.sh /srv/app/incoming/web-v44.tar.gz; ls -l /srv/app/current/public/

# 릴리스 폴더는 배포 때마다 새로 만들어지는 "코드" 자리다. 손님이 만든 데이터(업로드·세션 파일·로그)는 릴리스 밖 shared/ 에 두고 링크로 잇는다
# public/uploads 가 폴더로 있으면 ln -s 는 그 안에 uploads 링크를 하나 더 만든다(-n 을 줘도 폴더는 못 바꾼다). 폴더를 먼저 지우고 링크를 건다''',
    3: '''# blue 는 공유 키 파일을 읽는데 green 은 띄울 때마다 새 키를 만든다
cat /srv/shop/incident.txt
diff /srv/shop/releases/blue/start.sh /srv/shop/releases/green/start.sh

```edit /srv/shop/releases/green/start.sh
-# 보안 강화(배포 PR #214): 키를 파일에 두지 않고 띄울 때마다 새로 만든다
-export SECRET_KEY="$(head -c 24 /dev/urandom | base64)"
+export SECRET_KEY="$(cat /srv/shop/shared/secret.key)"
```

# green 만 다시 띄우고, blue 에서 로그인한 쿠키가 green 에서 통하는지 본다
sh /srv/shop/bin/stop.sh 8082; sleep 0.5; sh /srv/shop/releases/green/start.sh; sleep 1
curl -s -c /tmp/cookie 'http://127.0.0.1:8081/login?user=kim'
curl -s -b /tmp/cookie http://127.0.0.1:8082/me

# 세션 쿠키를 서명하는 키는 "모든 인스턴스가 함께 쓰는 설정" 이다. 색(blue/green)이나 배포마다 키가 다르면 전환하는 순간 모든 세션이 무효가 된다
# 키를 바꾸고 싶다면 배포와 따로, 옛 키로도 확인해 주는 기간을 두고 바꾼다. 공유 키 파일을 새로 만들면 blue 의 세션까지 깨지니 건드리지 않는다''',
    4: '''# v2 가 같은 키에서 v1 이 넣은 "이름|가격" 형식의 값을 읽는다
cat /srv/catalog/incident.txt; curl -s http://127.0.0.1:8002/product/1
redis-cli keys '*'; redis-cli get product:1
grep -n PREFIX /srv/catalog/releases/v2/app.py

# v2 의 키 앞에 v2: 를 붙여 서로 다른 키를 쓰게 한다
```edit /srv/catalog/releases/v2/app.conf
-CACHE_PREFIX=
+CACHE_PREFIX=v2:
```

sh /srv/catalog/bin/stop.sh 8002; sleep 0.5; sh /srv/catalog/releases/v2/start.sh; sleep 1
curl -s http://127.0.0.1:8002/product/1; curl -s http://127.0.0.1:8001/product/1
redis-cli keys '*' 

# 캐시 값의 형식이 바뀌는 배포에서는 옛 버전과 새 버전이 같은 키를 함께 읽고 쓴다(카나리·블루그린·롤링 모두). 새 버전 키에 버전 접두어를 붙여 서로의 값을 읽지 않게 한다
# FLUSHALL 이나 옛 키를 새 형식으로 바꿔 쓰는 것은 아직 도는 v1 을 깨뜨린다. 접두어를 나누면 롤백해도 v1 캐시가 그대로 남는다''',
    5: '''cat /srv/web/incident.txt; grep ' 404' /srv/web/access.log

# 새 릴리스를 풀기 전에 지금 나가고 있는 릴리스를 기억해 둔다
```edit /srv/web/deploy.sh
 R=/srv/web/releases/$V
+P=$(readlink -f /srv/web/current || true)
 rm -rf "$R"; mkdir -p "$R"
```

# 직전 릴리스가 직접 만든 에셋(manifest.txt 의 이름)만 이어 둔다. 폴더째 복사하면 그 전 것까지 배포마다 쌓인다
```edit /srv/web/deploy.sh
 tar -xzf "$T" -C "$R"
+if [ -f "$P/public/assets/manifest.txt" ]; then
+  for a in $(cat "$P/public/assets/manifest.txt"); do
+    cp -n "$P/public/assets/$a" "$R/public/assets/"
+  done
+fi
```

sh /srv/web/deploy.sh /srv/web/incoming/web-43.tar.gz; ls /srv/web/current/public/assets

# 캐시된 옛 index.html 은 배포 뒤에도 몇 분 동안 옛 해시 이름의 에셋을 부른다. 새 릴리스에 그 에셋이 없으면 404 로 화면이 깨진다
# 직전 릴리스의 에셋을 이어 두면 된다. 이어 받은 것까지 다시 넘기지 않도록 manifest(그 릴리스가 직접 만든 이름)만 따라간다'''
})

if __name__ == '__main__':
    preview(b)
