import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1494: 배포 파이프라인 단원 155(CI/CD 기초) 실습 3 — 세트 1478 뒤에 둔다. 실습 5개 + 객관식 1 + 빈칸 1 (실습 71%).
# 근거: 2026-12-18 5차 보강. 단원 155 는 실습 비율 약 40%(64·82 퀴즈 세트가 크다). 실습은 93·1220·1223·1367·1459·1478 뿐이다.
# 샌드박스 linux(etude-linux: sh=dash, git 2.34, GNU tar 1.34, python3 3.10). make 는 이미지에 없어 "증분 빌드" 는 sh 스크립트로 한다.
# 비교한 세트: 1220(바뀐 서비스만 빌드·병렬 wait·커밋 해시 결과물·Jenkins post·credentials·when), 1459(pre-commit·병합 결과 테스트·시간 제한 러너·결과물 보관·태그 검사),
#   1478(JUnit·캐시 키·매트릭스·보관 기간·포크 PR), 1458(얕은 clone 의 git describe·tee 와 dash 의 실패 놓침·APP_ENV), 1221:3(캐시 키)·1221:4(flock 동시 배포),
#   1041·1109·1125·1468·1489(이미지 태그·승격·digest), 1224(서명·체크섬), Git 715:4(tarball 에 커밋 해시), 734:1(서비스 시작 순서), 816:8(풀어 둔 파일 시각 퀴즈),
#   691:1(같은 체크섬의 tar.gz — tar --sort·--mtime·--owner·gzip -n 은 여기서 이미 배웠다).
#   1494:1 은 691:1 과 쓰는 tar 옵션이 같다. 다른 점은 입력이 "git 체크아웃" 이라는 것: 체크아웃마다 umask 로 권한이 달라지므로 --mode 로 맞추되
#   git 이 저장한 실행 비트(run.sh)만 지키고, 시각은 아무 고정값이 아니라 그 커밋의 커밋 시각(SOURCE_DATE_EPOCH)을 쓴다(커밋이 바뀌면 시각도 따라간다).
#   그래서 691 을 푼 학습자에게는 "이미 아는 tar 옵션을 CI 체크아웃에 맞게 쓰는" 응용 문제로 둔다.
# 새 각도(겹치지 않게): 재현 가능한 빌드(같은 커밋이면 어디서 빌드해도 같은 바이트 — tar 의 시각·주인·순서·권한, SOURCE_DATE_EPOCH),
#   시각이 아니라 내용 해시로 하는 증분 빌드(체크아웃은 시각을 지금으로, 캐시 복원은 옛 시각으로 만든다),
#   needs 로 이어진 작업 그래프(실패한 작업의 하류만 건너뛰고 나머지는 돌린다 — 734:1 은 순서 목록만),
#   지난 실행 시간으로 테스트를 균형 있게 나누기(샤딩, 결정적이어야 함, 지워진 테스트),
#   커밋 메시지(Conventional Commits)로 다음 버전 계산(릴리스 태그 고르기: 버전 정렬·rc·경량·안 합쳐진 브랜치 태그).
# 채점은 채점용 파이썬을 /var/tmp/.lab* 에 두고 새 저장소·새 입력을 만들어 학습자 스크립트를 돌린다(위협 모델: 학습자는 root, 신뢰).


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


PREP = "umask 022; rm -rf /srv/ci /var/tmp/.lab*; mkdir -p /srv/ci"
GITENV = "export GIT_AUTHOR_NAME=ci GIT_AUTHOR_EMAIL=ci@example.com GIT_COMMITTER_NAME=ci GIT_COMMITTER_EMAIL=ci@example.com; "

# ---------------------------------------------------------------- 1. 재현 가능한 빌드
BUILD1 = '''#!/bin/sh
# 사용: sh /srv/ci/build.sh 결과파일   (저장소 폴더 안에서 실행한다)
# src 폴더를 묶어 배포 묶음을 만든다
set -e
tar -czf "$1" src
'''
MK1 = r'''
import os, random, subprocess, sys
r = random.SystemRandom(); d = sys.argv[1]; os.makedirs(d, exist_ok=True)
def w(p, s, x=False):
    p = os.path.join(d, p); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w').write(s)
    os.chmod(p, 0o755 if x else 0o644)
w('README.md', '# shop\n')
w('src/main.py', 'from lib import util\nprint(util.VERSION)\n')
w('src/lib/__init__.py', '')
w('src/lib/util.py', 'VERSION = "%d.%d"\n' % (r.randint(1, 9), r.randint(0, 99)))
w('src/bin/run.sh', '#!/bin/sh\nexec python3 "$(dirname "$0")/../main.py"\n', True)
w('src/static/app.css', 'body { margin: %dpx }\n' % r.randint(0, 20))
w('src/static/img/logo.txt', 'LOGO %d\n' % r.randint(100, 999))
t = '%d +0900' % (1760000000 + r.randint(0, 9000000))
env = dict(os.environ, GIT_AUTHOR_DATE=t, GIT_COMMITTER_DATE=t, GIT_AUTHOR_NAME='ci', GIT_AUTHOR_EMAIL='ci@example.com',
           GIT_COMMITTER_NAME='ci', GIT_COMMITTER_EMAIL='ci@example.com')
for c in (['git', 'init', '-q', '-b', 'main'], ['git', 'add', '-A'], ['git', 'commit', '-q', '-m', 'release build']):
    subprocess.run(c, cwd=d, env=env, check=True)
'''
CHK1 = r'''
import os, random, shutil, subprocess, sys, tarfile, hashlib, time
r = random.SystemRandom(); mode = sys.argv[1]; W = '/var/tmp/.lab1/w-' + mode
shutil.rmtree(W, ignore_errors=True); os.makedirs(W)
def bad(m): print(m, file=sys.stderr); sys.exit(1)
O = W + '/origin'
subprocess.run([sys.executable, '/var/tmp/.lab1/mk.py', O], check=True)
def git(*a, cwd=O): return subprocess.run(['git'] + list(a), cwd=cwd, capture_output=True, text=True, check=True).stdout
ct = int(git('log', '-1', '--format=%ct'))
def clone(name, um, owner, mt):
    p = W + '/' + name; old = os.umask(um)
    try:
        subprocess.run(['git', 'clone', '-q', O, p], check=True)
        if mt:  # 다른 러너: 파일을 거꾸로 다시 만들고, 시각을 흩뜨린다
            fs = sorted(git('ls-files', cwd=p).split('\n'))
            for f in reversed([f for f in fs if f]):
                fp = os.path.join(p, f); data = open(fp, 'rb').read(); mode = os.stat(fp).st_mode
                os.unlink(fp); open(fp, 'wb').write(data); os.chmod(fp, mode & ~um | (mode & 0o111))
            for root, ds, fs2 in os.walk(p):
                for x in ds + fs2:
                    t = time.time() - r.randint(0, 900000); os.utime(os.path.join(root, x), (t, t))
    finally:
        os.umask(old)
    if owner:  # 소스 파일만 다른 주인으로 (저장소 자체를 남의 것으로 만들면 git 이 거부한다)
        for root, ds, fs2 in os.walk(p + '/src'):
            for x in [root] + [os.path.join(root, y) for y in fs2]:
                os.chown(x, owner, owner)
    return p
def build(p, out):
    env = {'PATH': '/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin', 'HOME': '/root'}
    q = subprocess.run(['sh', '/srv/ci/build.sh', out], cwd=p, env=env, capture_output=True, timeout=10)
    if q.returncode != 0 or not os.path.isfile(out): bad('빌드 실패: %s' % q.stderr[-300:])
    return hashlib.sha256(open(out, 'rb').read()).hexdigest()
a = clone('a', 0o022, None, False)
ha = build(a, W + '/a.tgz')
if mode == 'same':
    time.sleep(1.1)
    b = clone('b', 0o002, 2345, True)
    if build(b, W + '/b.tgz') != ha: bad('같은 커밋인데 다른 러너에서 만든 묶음의 바이트가 다르다')
    if build(a, W + '/a2.tgz') != ha: bad('같은 폴더에서 다시 만들었는데 다르다')
elif mode == 'meta':
    want = {}
    for f in git('ls-files', 'src', cwd=a).split('\n'):
        if f: want[f] = open(os.path.join(a, f), 'rb').read()
    got = {}
    with tarfile.open(W + '/a.tgz') as t:
        for m in t.getmembers():
            n = m.name[2:] if m.name.startswith('./') else m.name
            if m.mtime != ct: bad('%s 의 시각이 커밋 시각이 아니다' % n)
            if m.uid != 0 or m.gid != 0: bad('%s 의 주인 번호가 0 이 아니다' % n)
            if m.mode & 0o002: bad('%s 를 누구나 쓸 수 있다' % n)
            if m.isfile():
                ex = os.access(os.path.join(a, n), os.X_OK) if os.path.exists(os.path.join(a, n)) else False
                if bool(m.mode & 0o100) != ex: bad('%s 의 실행 권한' % n)
                got[n] = t.extractfile(m).read()
    if got != want: bad('묶음의 파일 목록이나 내용이 src 와 다르다')
else:
    c = clone('c', 0o022, None, False)
    open(c + '/src/lib/util.py', 'a').write('# %d\n' % r.randint(1, 99999))
    subprocess.run(['git', '-c', 'user.name=ci', '-c', 'user.email=ci@example.com', 'commit', '-qam', 'bump'], cwd=c, check=True)
    if build(c, W + '/c.tgz') == ha: bad('내용이 바뀌었는데 묶음이 같다')
'''
S1 = (PREP + "; mkdir -p /var/tmp/.lab1; " + put('/var/tmp/.lab1/mk.py', MK1) + "; " + put('/var/tmp/.lab1/chk.py', CHK1)
      + "; python3 /var/tmp/.lab1/mk.py /srv/ci/app; " + put('/srv/ci/build.sh', BUILD1))
SOL1 = '''cd /srv/ci/app; sh /srv/ci/build.sh /tmp/a.tgz; tar -tvzf /tmp/a.tgz | head -4
git clone /srv/ci/app /tmp/other; (cd /tmp/other && sh /srv/ci/build.sh /tmp/b.tgz); sha256sum /tmp/a.tgz /tmp/b.tgz   # 다르다
cat > /srv/ci/build.sh <<'EOF'
#!/bin/sh
# 사용: sh /srv/ci/build.sh 결과파일   (저장소 폴더 안에서 실행한다)
set -e
: "${SOURCE_DATE_EPOCH:=$(git log -1 --format=%ct)}"
tar --sort=name --mtime="@$SOURCE_DATE_EPOCH" --owner=0 --group=0 --numeric-owner \\
    --mode='a+rX,u+w,go-w' -cf - src | gzip -n > "$1"
EOF
rm -rf /tmp/other /tmp/a.tgz /tmp/b.tgz; cd /srv/ci/app; sh /srv/ci/build.sh /tmp/a.tgz
git clone /srv/ci/app /tmp/other; (cd /tmp/other && sh /srv/ci/build.sh /tmp/b.tgz); sha256sum /tmp/a.tgz /tmp/b.tgz   # 같다

# tar 는 파일 시각·주인·권한(umask 따라 다름)·폴더를 읽은 순서를 그대로 담는다. 체크아웃마다 달라지는 것을 모두 고정해야 바이트가 같아진다
# 시각은 "지금" 이 아니라 커밋 시각(SOURCE_DATE_EPOCH 관례)으로 둔다. git archive 도 같은 일을 하지만 권한 기본값(tar.umask)을 확인한다'''

# ---------------------------------------------------------------- 2. 내용 해시로 증분 빌드
COMPILE2 = '''#!/bin/sh
# 사용: /srv/ci/bin/compile 모듈이름   (저장소 폴더 안에서) — mods/<모듈>/ 을 out/<모듈>.bin 으로 컴파일한다. 느리다
m=$1
[ -d "mods/$m" ] || { echo "compile: mods/$m 없음" >&2; exit 2; }
mkdir -p out
echo "$m" >> /srv/ci/compile.log
sleep 0.2
python3 - "$m" <<'PY'
import os, sys
m = sys.argv[1]; d = 'mods/' + m; parts = []
for root, ds, fs in os.walk(d):
    for f in fs:
        p = os.path.join(root, f); parts.append((os.path.relpath(p, d), open(p, 'rb').read()))
with open('out/%s.bin' % m, 'wb') as o:
    for n, c in sorted(parts):
        o.write(b'== ' + n.encode() + b'\\n' + c)
PY
'''
BUILD2 = '''#!/bin/sh
# 저장소 폴더 안에서 실행한다. 바뀐 모듈만 다시 컴파일한다
mkdir -p out
for d in mods/*/; do
  m=$(basename "$d")
  if [ ! -e "out/$m.bin" ] || [ -n "$(find "$d" -newer "out/$m.bin")" ]; then
    /srv/ci/bin/compile "$m"
  fi
done
'''
MK2 = r'''
import os, random, sys, json
r = random.SystemRandom(); d = sys.argv[1]
names = r.sample(['auth', 'cart', 'order', 'pay', 'search', 'stock', 'mail', 'report'], 4)
for m in names:
    for i in range(r.randint(2, 4)):
        p = '%s/mods/%s/%s%d.txt' % (d, m, r.choice(['src', 'lib', 'part']), i)
        os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w').write('%s %d\n' % (m, r.randint(1, 10**6)))
    sp = '%s/mods/%s/conf/app settings.ini' % (d, m)
    os.makedirs(os.path.dirname(sp), exist_ok=True); open(sp, 'w').write('[%s]\nlevel=%d\n' % (m, r.randint(1, 9)))
'''
CHK2 = r'''
import os, random, shutil, subprocess, sys, time
r = random.SystemRandom(); W = '/var/tmp/.lab2/w'; LOG = '/srv/ci/compile.log'
shutil.rmtree(W, ignore_errors=True); os.makedirs(W)
shutil.copy('/var/tmp/.lab2/compile', '/srv/ci/bin/compile'); os.chmod('/srv/ci/bin/compile', 0o755)
def bad(m): print(m, file=sys.stderr); sys.exit(1)
A = W + '/a'
subprocess.run([sys.executable, '/var/tmp/.lab2/mk.py', A], check=True)
mods = sorted(os.listdir(A + '/mods'))
def build(p, why):
    open(LOG, 'w').close()
    q = subprocess.run(['sh', '/srv/ci/build.sh'], cwd=p, capture_output=True, timeout=12)
    if q.returncode != 0: bad('%s: 빌드 실패 %s' % (why, q.stderr[-200:]))
    return sorted(x for x in open(LOG).read().split('\n') if x)
def files(p, m):
    out = []
    for root, ds, fs in os.walk('%s/mods/%s' % (p, m)):
        out += [os.path.join(root, f) for f in fs]
    return sorted(out)
def expect_bins(p):
    ref = W + '/ref'; shutil.rmtree(ref, ignore_errors=True); shutil.copytree(p + '/mods', ref + '/mods')
    for m in sorted(os.listdir(ref + '/mods')):
        subprocess.run(['/var/tmp/.lab2/compile', m], cwd=ref, check=True, capture_output=True)
        if open('%s/out/%s.bin' % (ref, m), 'rb').read() != open('%s/out/%s.bin' % (p, m), 'rb').read(): bad('%s 결과물이 최신이 아니다' % m)
def old(path, y=2001):
    t = time.mktime((y, 1, 1, 0, 0, 0, 0, 0, -1)); os.utime(path, (t, t))
mode = sys.argv[1]
if build(A, '처음') != mods: bad('처음에는 모든 모듈을 컴파일해야 한다')
if mode == 'same':
    if build(A, '두 번째') != []: bad('아무것도 안 바뀌었는데 다시 컴파일했다')
    B = W + '/b'; shutil.copytree(A + '/mods', B + '/mods')            # 새 체크아웃: 파일 시각이 모두 지금
    for root, ds, fs in os.walk(B + '/mods'):
        for f in fs: os.utime(os.path.join(root, f), None)
    shutil.copytree(A + '/out', B + '/out')                              # 캐시에서 되살린 out: 옛 시각
    for f in os.listdir(B + '/out'): old(os.path.join(B + '/out', f), 2010)
    if build(B, '새 체크아웃 + 캐시') != []: bad('내용이 같은데 파일 시각 때문에 다시 컴파일했다')
else:
    x, y, z, w = r.sample(mods, 4)
    for root, ds, fs in os.walk(A + '/out'):
        for f in fs: os.utime(os.path.join(root, f), None)
    f = r.choice(files(A, x)); open(f, 'a').write('changed %d\n' % r.randint(1, 10**6)); old(f)
    if build(A, '옛 시각의 수정') != [x]: bad('시각이 옛날인 수정 파일의 모듈만 다시 컴파일해야 한다')
    f = r.choice(files(A, y)); os.rename(f, f + '.moved')
    open('%s/mods/%s/new file.txt' % (A, z), 'w').write('new\n'); old('%s/mods/%s/new file.txt' % (A, z))
    os.unlink('%s/out/%s.bin' % (A, w))
    if build(A, '이름 바꿈·새 파일·없는 결과물') != sorted([y, z, w]): bad('이름을 바꾸거나 파일을 더하거나 결과물이 없는 모듈만 다시 컴파일해야 한다')
    f = r.choice(files(A, x)); os.unlink(f)
    os.makedirs(A + '/mods/zeta'); open(A + '/mods/zeta/a.txt', 'w').write('z\n')
    if build(A, '지운 파일·새 모듈') != sorted([x, 'zeta']): bad('파일을 지운 모듈과 새 모듈만 컴파일해야 한다')
    if build(A, '다시') != []: bad('바뀐 것이 없는데 다시 컴파일했다')
    expect_bins(A)
'''
S2 = (PREP + "; mkdir -p /srv/ci/bin /var/tmp/.lab2; " + put('/var/tmp/.lab2/compile', COMPILE2) + "; chmod 755 /var/tmp/.lab2/compile; cp /var/tmp/.lab2/compile /srv/ci/bin/compile; "
      + put('/var/tmp/.lab2/mk.py', MK2) + "; " + put('/var/tmp/.lab2/chk.py', CHK2) + "; python3 /var/tmp/.lab2/mk.py /srv/ci/mono; "
      + put('/srv/ci/build.sh', BUILD2) + "; : > /srv/ci/compile.log")
SOL2 = '''cd /srv/ci/mono; sh /srv/ci/build.sh; cat /srv/ci/compile.log
touch mods/*/*; : > /srv/ci/compile.log; sh /srv/ci/build.sh; cat /srv/ci/compile.log    # 내용은 그대로인데 모두 다시
cat > /srv/ci/build.sh <<'EOF'
#!/bin/sh
# 저장소 폴더 안에서 실행한다. 입력(경로+내용)의 해시가 지난번과 다른 모듈만 다시 컴파일한다
mkdir -p out
for d in mods/*/; do
  m=$(basename "$d")
  sum=$(cd "$d" && find . -type f -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum | sha256sum | cut -d' ' -f1)
  if [ -e "out/$m.bin" ] && [ "$(cat "out/$m.inputs" 2>/dev/null)" = "$sum" ]; then
    continue
  fi
  /srv/ci/bin/compile "$m" && echo "$sum" > "out/$m.inputs"
done
EOF
: > /srv/ci/compile.log; sh /srv/ci/build.sh; touch mods/*/*; sh /srv/ci/build.sh; cat /srv/ci/compile.log   # 한 번만 모두

# git 은 파일 시각을 저장하지 않아 체크아웃하면 모두 "지금" 이 되고, 캐시·tar 로 되살린 파일은 옛 시각을 가진다. 시각 비교는 둘 다에서 틀린다
# 해시에 파일 경로도 넣어야 이름 바꿈·새 파일이 잡힌다. 기록(out/모듈.inputs)은 결과물 옆에 두어 캐시와 함께 옮겨지게 한다'''

# ---------------------------------------------------------------- 3. needs 로 이어진 작업 그래프
JOBS3 = '''# 이름     필요한_작업(쉼표로, 없으면 -)   명령
deploy     package,lint                   sh /srv/ci/jobs/step.sh deploy
lint       -                              sh /srv/ci/jobs/step.sh lint
package    unit,integ                     sh /srv/ci/jobs/step.sh package
build      -                              sh /srv/ci/jobs/step.sh build
unit       build                          sh /srv/ci/jobs/step.sh unit
integ      build                          sh /srv/ci/jobs/step.sh integ
docs       -                              sh /srv/ci/jobs/step.sh docs
'''
STEP3 = '''#!/bin/sh
# 작업 하나를 흉내 낸다. /srv/ci/fail_at 에 이름이 있으면 실패한다
echo "run $1" >> /srv/ci/jobs.log
if grep -qx "$1" /srv/ci/fail_at 2>/dev/null; then echo "$1: FAILED" >&2; exit 1; fi
echo "$1: ok"
'''
RUN3 = '''#!/bin/sh
# jobs.txt 의 작업을 적힌 차례대로 돌린다
set -e
: > /srv/ci/result.txt
grep -v '^#' /srv/ci/jobs.txt | while read name needs cmd; do
  [ -n "$name" ] || continue
  sh -c "$cmd"
  echo "$name passed" >> /srv/ci/result.txt
done
'''
JOB3 = '''#!/bin/sh
echo "$1" >> /var/tmp/.lab3/ran
grep -qx "$1" /var/tmp/.lab3/fail && exit 1
exit 0
'''
CHK3 = r'''
import os, random, subprocess, sys
r = random.SystemRandom(); mode = sys.argv[1]; L = '/var/tmp/.lab3'
def bad(m): print(m, file=sys.stderr); sys.exit(1)
while True:
    names = r.sample(['fmt', 'lint', 'compile', 'unit', 'integ', 'e2e', 'image', 'scan', 'sbom', 'publish', 'docs', 'notify'], r.randint(8, 10))
    needs = {}
    for i, n in enumerate(names):
        k = r.randint(0, min(2, i)); needs[n] = r.sample(names[:i], k) if i else []
    cand = [n for n in names[:-2] if any(n in v for v in needs.values())]
    if mode != 'pass' and len(cand) < (2 if mode == 'two' else 1): continue
    fails = [] if mode == 'pass' else r.sample(cand, 2 if mode == 'two' else 1)
    status = {}
    for n in names:
        if any(status[x] != 'passed' for x in needs[n]): status[n] = 'skipped'
        else: status[n] = 'failed' if n in fails else 'passed'
    order = names[:]; r.shuffle(order)
    early = any(order.index(x) > order.index(n) for n in names for x in needs[n])
    indep = mode == 'pass' or any(status[n] == 'passed' and order.index(n) > order.index(fails[0]) for n in names)
    if early and indep and (mode == 'pass' or 'skipped' in status.values()):
        break
txt = '# 이름 필요한_작업 명령\n' + ''.join('%-8s %-16s sh %s/job.sh %s --from "ci run"\n' % (n, ','.join(needs[n]) or '-', L, n) for n in order)
orig = open('/srv/ci/jobs.txt').read()
open('/srv/ci/jobs.txt', 'w').write(txt)
open(L + '/fail', 'w').write(''.join(x + '\n' for x in fails)); open(L + '/ran', 'w').close()
try:
    os.remove('/srv/ci/result.txt')
except FileNotFoundError:
    pass
try:
    p = subprocess.run(['sh', '/srv/ci/run.sh'], cwd='/', capture_output=True, timeout=12)
finally:
    open('/srv/ci/jobs.txt', 'w').write(orig)
ran = [x for x in open(L + '/ran').read().split('\n') if x]
if len(ran) != len(set(ran)): bad('같은 작업을 두 번 돌렸다')
if set(ran) != {n for n in names if status[n] != 'skipped'}: bad('돌린 작업 묶음이 다르다: %s' % ran)
for n in ran:
    for x in needs[n]:
        if x not in ran or ran.index(x) > ran.index(n): bad('%s 를 %s 보다 먼저 돌렸다' % (n, x))
try:
    got = dict(l.split() for l in open('/srv/ci/result.txt').read().split('\n') if l.strip())
except (OSError, ValueError):
    bad('result.txt 를 읽지 못했다')
if got != status: bad('result.txt 가 다르다')
if p.returncode != (1 if fails else 0): bad('종료 코드 %d' % p.returncode)
'''
S3 = (PREP + "; mkdir -p /srv/ci/jobs /var/tmp/.lab3; " + put('/srv/ci/jobs.txt', JOBS3) + "; " + put('/srv/ci/jobs/step.sh', STEP3) + "; "
      + put('/srv/ci/run.sh', RUN3) + "; echo integ > /srv/ci/fail_at; " + put('/var/tmp/.lab3/job.sh', JOB3) + "; " + put('/var/tmp/.lab3/chk.py', CHK3))
SOL3 = '''cat /srv/ci/jobs.txt; : > /srv/ci/jobs.log; sh /srv/ci/run.sh; echo "rc=$?"; cat /srv/ci/jobs.log /srv/ci/result.txt
cat > /srv/ci/run.sh <<'EOF'
#!/bin/sh
python3 - <<'PY'
import subprocess, sys
jobs, order = {}, []
for l in open('/srv/ci/jobs.txt'):
    w = l.split(None, 2)
    if len(w) < 3 or w[0].startswith('#'):
        continue
    jobs[w[0]] = ([] if w[1] == '-' else w[1].split(','), w[2].strip()); order.append(w[0])
st = {}
while len(st) < len(jobs):
    for n in order:
        if n in st:
            continue
        needs, cmd = jobs[n]
        if any(st.get(x) in ('failed', 'skipped') for x in needs):
            st[n] = 'skipped'
        elif all(st.get(x) == 'passed' for x in needs):
            st[n] = 'passed' if subprocess.run(['sh', '-c', cmd], cwd='/srv/ci').returncode == 0 else 'failed'
with open('/srv/ci/result.txt', 'w') as f:
    for n in order:
        f.write('%s %s\\n' % (n, st[n]))
sys.exit(1 if 'failed' in st.values() else 0)
PY
EOF
: > /srv/ci/jobs.log; sh /srv/ci/run.sh; echo "rc=$?"; cat /srv/ci/jobs.log /srv/ci/result.txt

# 파일에 적힌 차례가 아니라 needs 를 다 끝낸 작업부터 돌린다. set -e 로 첫 실패에서 멈추면 상관없는 작업(lint, docs)의 결과까지 잃는다
# 실패한 작업에 직접·간접으로 기대는 작업만 skipped 다. skipped 는 실패가 아니지만, 실패가 하나라도 있으면 파이프라인은 1 로 끝난다'''

# ---------------------------------------------------------------- 4. 지난 실행 시간으로 테스트 나누기
SHARD4 = '''#!/bin/sh
# 사용: sh /srv/ci/shard.sh 번호 개수   — 번호(1부터)번째 러너가 돌릴 테스트 이름을 한 줄에 하나씩 찍는다
sort /srv/ci/tests.txt | awk -v i="$1" -v n="$2" 'NR % n == i % n'
'''
GEN4 = r'''
import random, sys
r = random.SystemRandom(); n = int(sys.argv[1]); tests_f, tim_f = sys.argv[2], sys.argv[3]
while True:
    words = ['api', 'auth', 'cart', 'order', 'pay', 'stock', 'mail', 'user', 'admin', 'search', 'report', 'coupon']
    names = sorted({'test_%s_%s' % (r.choice(words), r.choice(['create', 'list', 'update', 'delete', 'retry', 'export', 'import', 'render'])) for _ in range(40)})[:r.randint(18, 26)]
    if len(names) < 18: continue
    c = r.randrange(n); heavy = [x for i, x in enumerate(names) if i % n == c][:3]
    t = {x: r.randint(5, 40) for x in names}
    for x in heavy: t[x] = r.randint(300, 600)
    new = r.sample([x for x in names if x not in heavy], 2)
    gone = ['test_legacy_%s' % w for w in r.sample(words, 2)]
    est = {x: (60 if x in new else t[x]) for x in names}
    total = sum(est.values()); bound = total / n + max(est.values())
    rr = [sum(est[x] for i, x in enumerate(names) if i % n == k) for k in range(n)]
    per = -(-len(names) // n); chunk = [sum(est[x] for x in names[k * per:(k + 1) * per]) for k in range(n)]
    if max(rr) > bound and max(chunk) > bound:
        break
open(tests_f, 'w').write(''.join(x + '\n' for x in r.sample(names, len(names))))
rows = ['%s %d' % (x, t[x]) for x in names if x not in new] + ['%s %d' % (g, r.randint(5, 400)) for g in gone]
open(tim_f, 'w').write(''.join(x + '\n' for x in r.sample(rows, len(rows))))
'''
CHK4 = r'''
import os, random, shutil, subprocess, sys
r = random.SystemRandom(); L = '/var/tmp/.lab4'
def bad(m): print(m, file=sys.stderr); sys.exit(1)
n = r.randint(3, 5)
save = {f: open('/srv/ci/' + f).read() for f in ('tests.txt', 'timings.txt')}
subprocess.run([sys.executable, L + '/gen.py', str(n), '/srv/ci/tests.txt', '/srv/ci/timings.txt'], check=True, capture_output=True)
names = [x for x in open('/srv/ci/tests.txt').read().split('\n') if x]
tim = {l.split()[0]: int(l.split()[1]) for l in open('/srv/ci/timings.txt') if l.strip()}
est = {x: tim.get(x, 60) for x in names}
outs = []
try:
    for k in range(1, n + 1):
        q = subprocess.run(['sh', '/srv/ci/shard.sh', str(k), str(n)], cwd='/', capture_output=True, text=True, timeout=5)
        if q.returncode != 0: bad('종료 코드 %d' % q.returncode)
        outs.append([x for x in q.stdout.split('\n') if x.strip()])
    q = subprocess.run(['sh', '/srv/ci/shard.sh', '1', str(n)], cwd='/', capture_output=True, text=True, timeout=5)
    again = [x for x in q.stdout.split('\n') if x.strip()]
finally:
    for f, c in save.items(): open('/srv/ci/' + f, 'w').write(c)
flat = [x for o in outs for x in o]
if sorted(flat) != sorted(names): bad('모든 테스트가 정확히 한 번씩 나뉘지 않았다')
if sorted(again) != sorted(outs[0]): bad('같은 입력인데 결과가 달랐다')
if sys.argv[1] == 'balance':
    total = sum(est.values()); worst = max(sum(est[x] for x in o) for o in outs)
    if worst > total / n + max(est.values()): bad('가장 무거운 묶음 %d 초가 너무 크다(평균 %.0f 초)' % (worst, total / n))
'''
S4 = (PREP + "; mkdir -p /var/tmp/.lab4; " + put('/var/tmp/.lab4/gen.py', '') + "; " + put('/var/tmp/.lab4/chk.py', CHK4)
      + "; " + put('/srv/ci/shard.sh', SHARD4))
SOL4 = '''cat /srv/ci/tests.txt; cat /srv/ci/timings.txt
for i in 1 2 3; do echo "== $i"; sh /srv/ci/shard.sh $i 3; done
cat > /srv/ci/shard.sh <<'EOF'
#!/bin/sh
# 사용: sh /srv/ci/shard.sh 번호 개수
python3 - "$1" "$2" <<'PY'
import sys
k, n = int(sys.argv[1]), int(sys.argv[2])
tests = sorted({l.strip() for l in open('/srv/ci/tests.txt') if l.strip()})
tim = {}
for l in open('/srv/ci/timings.txt'):
    w = l.split()
    if len(w) == 2:
        tim[w[0]] = float(w[1])
load = [0.0] * n; mine = []
# 긴 테스트부터, 지금 가장 가벼운 묶음에 넣는다(같으면 번호가 작은 묶음). 정렬 기준을 이름까지 정해 두어 러너마다 같은 답이 나온다
for t in sorted(tests, key=lambda t: (-tim.get(t, 60), t)):
    i = min(range(n), key=lambda j: (load[j], j))
    load[i] += tim.get(t, 60)
    if i == k - 1:
        mine.append(t)
print('\\n'.join(mine))
PY
EOF
for i in 1 2 3; do echo "== $i"; sh /srv/ci/shard.sh $i 3; done

# 개수로 나누면 오래 걸리는 테스트가 한 러너에 몰린다. 지난 실행 시간으로 긴 것부터 가장 가벼운 러너에 넣는다(LPT)
# 러너마다 따로 계산하므로 결과가 늘 같아야 한다(동점 처리까지). 지워진 테스트의 기록은 버리고, 기록 없는 새 테스트는 정한 값(60초)으로 친다'''

# ---------------------------------------------------------------- 5. 커밋 메시지로 다음 버전
NEXT5 = '''#!/bin/sh
# 저장소 폴더 안에서 실행한다. 다음 릴리스 버전을 찍는다
last=$(git describe --tags --abbrev=0)
n=$(git log --oneline "$last"..HEAD | grep -c 'feat')
v=${last#v}
if [ "$n" -gt 0 ]; then
  echo "$v" | awk -F. '{print $1"."$2+1".0"}'
else
  echo "$v" | awk -F. '{print $1"."$2"."$3+1}'
fi
'''
CHK5 = r'''
import os, random, shutil, subprocess, sys, time
r = random.SystemRandom(); W = '/var/tmp/.lab5/w'; mode = sys.argv[1]
def bad(m): print(m, file=sys.stderr); sys.exit(1)
T0 = [1765000000]
def run(*a, cwd):
    T0[0] += 60; t = '%d +0900' % T0[0]
    env = dict(os.environ, GIT_AUTHOR_DATE=t, GIT_COMMITTER_DATE=t, GIT_AUTHOR_NAME='dev', GIT_AUTHOR_EMAIL='dev@example.com',
               GIT_COMMITTER_NAME='dev', GIT_COMMITTER_EMAIL='dev@example.com')
    return subprocess.run(list(a), cwd=cwd, env=env, check=True, capture_output=True, text=True).stdout
k = [0]
def commit(p, msg):
    k[0] += 1; open(p + '/f.txt', 'a').write('%d\n' % k[0]); run('git', 'add', '-A', cwd=p); run('git', 'commit', '-q', '-m', msg, cwd=p)
def repo(name):
    p = W + '/' + name; os.makedirs(p); run('git', 'init', '-q', '-b', 'main', cwd=p); return p
def ask(p):
    q = subprocess.run(['sh', '/srv/ci/next_version.sh'], cwd=p, capture_output=True, text=True, timeout=5)
    return q.returncode, q.stdout.strip()
NOISE = ['docs: README 고침', 'chore: 의존성 정리', 'ci: 캐시 경로 바꿈', 'test: 장바구니 테스트 더함', 'refactor: 함수 나눔',
         'feature: 새 화면 시안(규칙에 없는 타입)', 'fixed typo in comment', 'docs: feat: 라는 말을 설명에 고침', 'style: 들여쓰기']
FIX = ['fix: 장바구니 합계 반올림', 'fix(api): 빈 목록에서 500', 'perf: 검색 색인 캐시']
FEAT = ['feat: 쿠폰 적용', 'feat(order): 부분 취소']
def base(name, major, minor, patch):
    p = repo(name); commit(p, 'chore: 처음'); old = r.randint(0, 8)
    run('git', 'tag', '-a', 'v%d.9.%d' % (major, old), '-m', 'old', cwd=p)   # 글자 정렬로는 v1.9.x 가 v1.10.0 보다 뒤에 온다
    commit(p, 'fix: 예전 수정')
    run('git', 'tag', '-a', 'v%d.%d.%d' % (major, minor, patch), '-m', 'release', cwd=p)
    commit(p, r.choice(NOISE))
    # 안 합쳐진 브랜치의 더 높은 태그, rc 태그(가장 가까운 주석 태그), 경량 nightly 태그
    run('git', 'checkout', '-q', '-b', 'exp', cwd=p); commit(p, 'feat!: 실험'); run('git', 'tag', '-a', 'v%d.0.0' % (major + 5), '-m', 'exp', cwd=p)
    run('git', 'checkout', '-q', 'main', cwd=p)
    commit(p, r.choice(NOISE)); run('git', 'tag', '-a', 'v%d.%d.0-rc.1' % (major, minor + 1), '-m', 'rc', cwd=p)
    commit(p, r.choice(NOISE)); run('git', 'tag', 'nightly-%d' % r.randint(20260101, 20261231), cwd=p)
    # 옛 1.9 유지보수 가지의 v1.9.(x+1) 를 늦게 합친다: HEAD 에 가장 가까운 릴리스 태그가 가장 큰 태그가 아니다(describe 로는 틀린다)
    run('git', 'checkout', '-q', '-b', 'maint-1.9', 'v%d.9.%d' % (major, old), cwd=p)
    for msg in ('chore: 1.9 유지보수 가지', 'test: 1.9 회귀 테스트', 'docs: 1.9 릴리스 노트'):   # 다른 파일만 고쳐 충돌 없이 합친다
        open(p + '/maint.txt', 'a').write(msg + '\n'); run('git', 'add', '-A', cwd=p); run('git', 'commit', '-q', '-m', msg, cwd=p)
    run('git', 'tag', '-a', 'v%d.9.%d' % (major, old + 1), '-m', 'maint', cwd=p)
    run('git', 'checkout', '-q', 'main', cwd=p); run('git', 'merge', '-q', '--no-ff', '--no-edit', 'maint-1.9', cwd=p)
    return p
shutil.rmtree(W, ignore_errors=True); os.makedirs(W)
M, m, pt = r.randint(1, 3), r.randint(10, 12), r.randint(0, 9)
cases = []
if mode == 'bump':
    p = base('patch', M, m, pt); commit(p, r.choice(FIX)); commit(p, r.choice(NOISE)); cases.append((p, '%d.%d.%d' % (M, m, pt + 1)))
    p = base('minor', M, m, pt); commit(p, r.choice(FIX)); commit(p, r.choice(FEAT)); commit(p, r.choice(NOISE)); cases.append((p, '%d.%d.0' % (M, m + 1)))
elif mode == 'major':
    p = base('bang', M, m, pt); commit(p, r.choice(FEAT)); commit(p, r.choice(['feat(api)!: 주문 응답 모양 바꿈', 'fix!: 옛 토큰 형식 거부'])); cases.append((p, '%d.0.0' % (M + 1)))
    p = base('body', M, m, pt); commit(p, r.choice(FIX)); commit(p, 'refactor: 설정 키 이름 정리\n\n설정 파일을 새 이름으로 읽는다.\n\nBREAKING CHANGE: db_host 대신 database.host 를 쓴다')
    commit(p, r.choice(NOISE)); cases.append((p, '%d.0.0' % (M + 1)))
else:
    p = base('none', M, m, pt)
    for msg in r.sample(NOISE, 4): commit(p, msg)
    cases.append((p, ''))
    p = repo('fresh'); commit(p, 'chore: 처음'); commit(p, r.choice(FEAT)); commit(p, r.choice(FIX)); cases.append((p, '0.1.0'))
for p, want in cases:
    rc, out = ask(p)
    if rc != 0 or out != want: bad('%s: 기대 %r, 실제 %r (종료 코드 %d)' % (os.path.basename(p), want, out, rc))
'''
MK5 = r'''
import os, subprocess, sys
d = sys.argv[1]; os.makedirs(d); T = [1764000000]
def run(*a):
    T[0] += 3600; t = '%d +0900' % T[0]
    env = dict(os.environ, GIT_AUTHOR_DATE=t, GIT_COMMITTER_DATE=t, GIT_AUTHOR_NAME='dev', GIT_AUTHOR_EMAIL='dev@example.com', GIT_COMMITTER_NAME='dev', GIT_COMMITTER_EMAIL='dev@example.com')
    subprocess.run(list(a), cwd=d, env=env, check=True, capture_output=True)
n = [0]
def c(m):
    n[0] += 1; open(d + '/CHANGES.txt', 'a').write('%d\n' % n[0]); run('git', 'add', '-A'); run('git', 'commit', '-q', '-m', m)
run('git', 'init', '-q', '-b', 'main'); c('chore: 처음'); run('git', 'tag', '-a', 'v1.9.0', '-m', 'v1.9.0')
c('fix: 로그인 리다이렉트'); run('git', 'tag', '-a', 'v1.10.0', '-m', 'v1.10.0')
c('feat(cart): 쿠폰 여러 장'); c('docs: 설치 안내')
run('git', 'tag', '-a', 'v1.11.0-rc.1', '-m', 'rc'); c('fix(api): 빈 목록에서 500\n\nBREAKING CHANGE: 빈 목록은 이제 404 대신 200 과 [] 를 준다'); run('git', 'tag', 'nightly-20261217')
'''
S5 = (PREP + "; mkdir -p /var/tmp/.lab5; " + put('/var/tmp/.lab5/chk.py', CHK5) + "; " + put('/var/tmp/.lab5/mk.py', MK5)
      + "; python3 /var/tmp/.lab5/mk.py /srv/ci/repo; " + put('/srv/ci/next_version.sh', NEXT5))
SOL5 = '''cd /srv/ci/repo; git log --oneline --decorate; sh /srv/ci/next_version.sh
cat > /srv/ci/next_version.sh <<'EOF'
#!/bin/sh
# 저장소 폴더 안에서 실행한다
last=$(git tag --merged HEAD --list 'v*' | grep -E '^v[0-9]+\\.[0-9]+\\.[0-9]+$' | sort -V | tail -n 1)
if [ -n "$last" ]; then range="$last..HEAD"; v=${last#v}; else range=HEAD; v=0.0.0; fi
git log --format='%B%x00' $range | python3 -c '
import re, sys
v = sys.argv[1].split("."); bump = 0
for msg in sys.stdin.read().split("\\0"):
    msg = msg.strip("\\n")
    if not msg:
        continue
    m = re.match(r"(\\w+)(\\([^)]*\\))?(!)?: ", msg.split("\\n")[0])
    if not m:
        continue
    if m.group(3) or re.search(r"^BREAKING[ -]CHANGE: ", msg, re.M):
        bump = max(bump, 3)
    elif m.group(1) == "feat":
        bump = max(bump, 2)
    elif m.group(1) in ("fix", "perf"):
        bump = max(bump, 1)
M, m_, p = map(int, v)
if bump == 3: print("%d.0.0" % (M + 1))
elif bump == 2: print("%d.%d.0" % (M, m_ + 1))
elif bump == 1: print("%d.%d.%d" % (M, m_, p + 1))
' "$v"
EOF
sh /srv/ci/next_version.sh

# 기준 태그는 "가장 가까운 태그"(describe)가 아니라 HEAD 에 합쳐진 릴리스 태그(vX.Y.Z) 중 버전이 가장 큰 것이다. rc·nightly·안 합쳐진 브랜치의 태그는 빼고, sort -V 로 1.10 > 1.9 를 맞춘다
# 타입은 제목 맨 앞만 본다(feature:, fixed 는 아니다). ! 나 본문의 BREAKING CHANGE: 줄은 메이저다'''
S4 = S4.replace(put('/var/tmp/.lab4/gen.py', ''), put('/var/tmp/.lab4/gen.py', GEN4)) + "; python3 /var/tmp/.lab4/gen.py 3 /srv/ci/tests.txt /srv/ci/timings.txt >/dev/null"

b = SetBuilder(1494, 'CI 기초 손연습 3: 어디서 빌드해도 같은 묶음, 내용 해시로 하는 증분 빌드, needs 로 이은 작업, 시간으로 나누는 테스트, 커밋 메시지로 다음 버전',
               'CI 의 빌드 단계가 믿을 만한 결과를 내도록 진짜 git·tar·sh·python3 로 고쳐 봅니다. 같은 커밋이면 어느 러너에서든 같은 바이트의 묶음을 만들고, '
               '파일 시각이 아니라 내용으로 다시 빌드할 모듈을 고르고, needs 로 이어진 작업을 실패한 곳의 하류만 건너뛰며 돌리고, 지난 실행 시간으로 테스트를 러너에 고르게 나누고, '
               '커밋 메시지 규칙으로 다음 릴리스 버전을 계산합니다.',
               'linux', '배포 파이프라인', 155, 143, '🧱',
               [{"title": "Reproducible Builds: SOURCE_DATE_EPOCH", "url": "https://reproducible-builds.org/docs/source-date-epoch/"},
                {"title": "Reproducible Builds: 묶음 파일(tar) 만들기", "url": "https://reproducible-builds.org/docs/archives/"},
                {"title": "GitHub Actions: 작업 사이의 needs", "url": "https://docs.github.com/en/actions/using-jobs/using-jobs-in-a-workflow"},
                {"title": "Conventional Commits 1.0.0", "url": "https://www.conventionalcommits.org/ko/v1.0.0/"},
                {"title": "Semantic Versioning 2.0.0", "url": "https://semver.org/lang/ko/"}], 1494)
b.use_case = '빌드 결과가 러너마다 달라지거나, 캐시가 있는데도 매번 다 빌드하거나, 버전 번호를 손으로 정하던 파이프라인을 스스로 고칠 수 있어요.'

# 1
b.nt('같은 커밋이면 어느 러너에서 빌드해도 같은 바이트의 묶음 만들기',
     '보안팀이 "배포한 `app.tgz` 가 정말 그 커밋에서 나왔는지" 확인하려고 같은 커밋을 다시 빌드해 sha256 을 비교했더니 값이 달랐습니다. '
     '`/srv/ci/build.sh` 는 저장소 폴더(`/srv/ci/app`) 안에서 `sh /srv/ci/build.sh 결과파일` 로 실행되고, `src` 폴더를 묶습니다.\n\n'
     '`build.sh` 를 고쳐 다음을 지키게 하세요.\n\n'
     '- **같은 커밋**이면 언제, 어느 폴더에, 어느 umask·주인으로 체크아웃해 빌드하든 결과 파일의 바이트가 같다(파일을 만든 순서·시각이 달라도)\n'
     '- 묶음 안 모든 항목의 수정 시각은 그 커밋의 **커밋 시각**이다\n'
     '- 묶음 안 주인·그룹 번호는 0, 누구나 쓸 수 있는 항목은 없다. 실행 파일(`src/bin/run.sh`)은 실행 권한을 지키고, 나머지 파일에는 실행 권한이 없다\n'
     '- 묶음에는 지금처럼 `src` 아래 파일만 들어가고 내용은 그대로다. 내용이 바뀐 커밋이면 결과도 달라진다\n\n'
     '채점은 새 저장소를 만들어 서로 다른 umask·주인·파일 시각으로 두 번 체크아웃해 빌드해 봅니다.',
     '먼저 다른 폴더에 `git clone` 해서 두 번 빌드하고 `tar -tvzf` 로 두 묶음의 차이를 비교해 보세요. GNU tar 에는 항목 순서·시각·주인·권한을 정하는 옵션이 있습니다(`tar --help | grep -E "sort|mtime|owner|mode"`). '
     '커밋 시각은 `git log -1 --format=...` 로 읽습니다.',
     SOL1, S1,
     [chk('다른 러너에서 같은 커밋을 빌드해도 바이트가 같다', 'python3 /var/tmp/.lab1/chk.py same'),
      chk('묶음 속 시각·주인·권한·파일이 맞다', 'python3 /var/tmp/.lab1/chk.py meta'),
      chk('내용이 바뀌면 묶음도 달라진다', 'python3 /var/tmp/.lab1/chk.py change')])

# 2
b.nt('파일 시각이 아니라 내용으로 다시 빌드할 모듈 고르기',
     '`/srv/ci/mono` 저장소의 `mods/<모듈>/` 마다 `/srv/ci/bin/compile 모듈` 로 `out/<모듈>.bin` 을 만듭니다(느립니다. 컴파일할 때마다 `/srv/ci/compile.log` 에 모듈 이름을 한 줄 남깁니다). '
     'CI 는 매번 새로 체크아웃하고 `out/` 은 지난 빌드의 캐시에서 되살립니다. 그런데\n\n'
     '- 아무것도 안 바뀐 날에도 모든 모듈을 다시 컴파일하고,\n- 압축 파일로 받아 넣은 수정 파일(시각이 옛날)은 다시 컴파일하지 않아 옛 결과물이 배포됐습니다.\n\n'
     '`/srv/ci/build.sh`(저장소 폴더 안에서 `sh /srv/ci/build.sh` 로 실행)를 고쳐 다음을 지키게 하세요. `compile` 은 고치지 마세요.\n\n'
     '- 모듈 폴더 안 파일들의 **경로와 내용**이 지난번 그 모듈을 컴파일할 때와 같으면 다시 컴파일하지 않는다(파일 시각과 상관없이)\n'
     '- 내용 수정, 파일 추가·삭제·이름 바꿈이 있으면 **그 모듈만** 다시 컴파일한다. 새 모듈 폴더와 `out/<모듈>.bin` 이 없는 모듈도 컴파일한다\n'
     '- 판단에 쓰는 기록은 `out/` 안에 둔다(캐시로 `out/` 만 옮겨진다). 파일 이름에 빈칸이 있을 수 있다\n\n'
     '채점은 새 저장소로 첫 빌드, 새 체크아웃 + 캐시 복원, 옛 시각의 수정 등을 차례로 해 보며 `compile.log` 를 봅니다.',
     '`git clone` 직후 파일 시각이 무엇인지, 캐시에서 되살린 `out/` 의 시각은 무엇인지 생각해 보세요. 비교할 것은 "지난번 입력" 입니다. '
     '모듈 폴더 하나를 해시 하나로 줄이는 방법(`find`·`sort`·`sha256sum`)을 찾아보세요.',
     SOL2, S2,
     [chk('내용이 같으면 파일 시각이 바뀌어도 다시 컴파일하지 않는다', 'python3 /var/tmp/.lab2/chk.py same'),
      chk('바뀐 모듈만, 빠짐없이 다시 컴파일한다', 'python3 /var/tmp/.lab2/chk.py change')])

# 3
b.nt('needs 로 이은 작업을 실패한 곳의 하류만 건너뛰며 돌리기',
     '`/srv/ci/jobs.txt` 에는 작업마다 `이름 필요한작업 명령` 이 적혀 있습니다(필요한 작업은 쉼표로 잇고, 없으면 `-`). 지금 `/srv/ci/run.sh` 는 적힌 차례대로 돌다가 첫 실패에서 멈춥니다. '
     '그래서 `integ` 가 실패하면 상관없는 `docs` 도 돌지 않고, 적힌 차례가 needs 와 맞지 않아 `deploy` 가 `package` 보다 먼저 돕니다(`/srv/ci/fail_at` 에 실패시킬 작업 이름을 적어 시험할 수 있습니다).\n\n'
     '`run.sh` 를 고쳐 다음을 지키게 하세요(`sh /srv/ci/run.sh` 로 실행합니다).\n\n'
     '- 작업은 그 작업의 needs 가 **모두 성공한 뒤에만** 한 번 돈다. 적힌 차례와 상관없다\n'
     '- 실패한 작업에 직접이든 건너서든 기대는 작업은 돌리지 않는다(`skipped`). 그 밖의 작업은 모두 돈다\n'
     '- `/srv/ci/result.txt` 에 작업마다 `이름 passed`·`이름 failed`·`이름 skipped` 를 한 줄씩 적는다(순서는 상관없다)\n'
     '- 실패한 작업이 하나라도 있으면 종료 코드 1, 없으면 0\n\n'
     '명령은 `sh -c` 로 돌리면 됩니다. 채점은 작업 이름·needs·실패하는 작업을 새로 정한 `jobs.txt` 로 돌린 뒤 원래 파일로 되돌립니다.',
     '지금 스크립트가 어디서 멈추는지 `sh -x /srv/ci/run.sh` 로 보세요. "필요한 작업이 다 끝난 작업" 을 고르는 일을 모든 작업의 상태가 정해질 때까지 되풀이하면 됩니다.',
     SOL3, S3,
     [chk('작업 하나가 실패하면 그 하류만 건너뛴다', 'python3 /var/tmp/.lab3/chk.py one'),
      chk('두 갈래에서 실패해도 결과와 종료 코드가 맞다', 'python3 /var/tmp/.lab3/chk.py two'),
      chk('모두 성공하면 needs 순서대로 다 돌고 0 으로 끝난다', 'python3 /var/tmp/.lab3/chk.py pass')])

# 4
b.nt('지난 실행 시간으로 테스트를 러너에 고르게 나누기',
     '테스트를 러너 여러 대에 나눠 돌립니다. 러너 `k` 는 `sh /srv/ci/shard.sh k 개수` 가 찍는 테스트만 돌리는데, 지금은 이름순으로 개수만 고르게 나눠서 오래 걸리는 테스트가 한 러너에 몰립니다.\n\n'
     '- `/srv/ci/tests.txt`: 지금 있는 테스트 이름(한 줄에 하나)\n- `/srv/ci/timings.txt`: 지난 실행의 `이름 초`. 이제는 지워진 테스트도 남아 있고, 새로 생긴 테스트는 없다\n\n'
     '`shard.sh` 를 고쳐 다음을 지키게 하세요.\n\n'
     '- 지금 있는 테스트가 모든 러너를 합쳐 **정확히 한 번씩** 나온다(지워진 테스트는 나오지 않는다)\n'
     '- 러너마다 따로 실행하므로, 같은 입력이면 늘 같은 결과를 낸다\n'
     '- 기록이 없는 테스트는 60초로 친다. 이 시간으로 셌을 때 가장 무거운 러너의 합이 `(전체 합 ÷ 러너 수) + 가장 긴 테스트 하나의 시간` 을 넘지 않는다\n\n'
     '채점은 테스트 목록·기록·러너 수(3~5)를 새로 만들어 모든 러너 번호로 돌려 본 뒤 원래 파일로 되돌립니다.',
     '지금 방식으로 러너마다의 시간 합을 계산해 보세요. 긴 테스트부터 하나씩, 그때 가장 가벼운 러너에 넣는 방법을 생각해 보세요. 러너가 서로 다른 답을 내지 않게 하려면 동점일 때 고르는 규칙도 정해야 합니다.',
     SOL4, S4,
     [chk('모든 테스트가 한 번씩, 늘 같게 나뉜다', 'python3 /var/tmp/.lab4/chk.py cover'),
      chk('가장 무거운 러너가 기준보다 무겁지 않다', 'python3 /var/tmp/.lab4/chk.py balance')])

# 5
b.nt('커밋 메시지로 다음 릴리스 버전 계산하기',
     '팀은 커밋 제목을 `타입(범위): 설명` 꼴(Conventional Commits)로 씁니다. `/srv/ci/next_version.sh`(저장소 폴더 안에서 `sh` 로 실행)가 다음 릴리스 버전을 찍어야 하는데, '
     '`/srv/ci/repo` 에서 돌리면 엉뚱한 값이 나옵니다. 다음 규칙대로 다시 만드세요.\n\n'
     '- 기준은 **HEAD 의 기록에 들어 있는** 릴리스 태그 `vX.Y.Z`(숫자 셋만) 가운데 **버전이 가장 큰 것**이다. `-rc.1` 이 붙은 태그, `nightly-…` 같은 태그, 합쳐지지 않은 브랜치의 태그는 기준이 아니다. 릴리스 태그가 없으면 `0.0.0` 에서 시작해 모든 커밋을 본다\n'
     '- 기준 뒤의 커밋을 본다. 제목이 `fix:`·`perf:`(범위가 붙어도 된다. 예: `fix(api):`)면 patch, `feat:` 면 minor 를 올린다\n'
     '- 타입 뒤에 `!` 가 있거나(`feat!:`, `fix(api)!:`), 본문에 `BREAKING CHANGE: ` 로 시작하는 줄이 있으면 major 를 올린다\n'
     '- 여러 커밋이면 가장 큰 것 하나만 올린다(minor 를 올리면 patch 는 0, major 를 올리면 나머지는 0). 그 밖의 타입(`docs:`, `chore:` 등)뿐이면 **아무것도 찍지 않는다**\n'
     '- 버전은 `1.11.0` 처럼 `v` 없이 한 줄로 찍고, 종료 코드는 0\n\n'
     '채점은 태그와 커밋을 새로 만든 저장소 여러 개에서 돌려 봅니다.',
     '`git describe --abbrev=0` 이 어떤 태그를 고르는지, `git tag | sort` 가 `v1.9.0` 과 `v1.10.0` 을 어떻게 놓는지 보세요. `git tag --help` 에서 "어느 커밋에 합쳐진 태그만" 고르는 옵션을 찾아보세요. 본문까지 보려면 `git log --format=%B` 를 씁니다.',
     SOL5, S5,
     [chk('patch·minor 를 맞게 올리고 기준 태그를 바르게 고른다', 'python3 /var/tmp/.lab5/chk.py bump'),
      chk('! 와 BREAKING CHANGE 줄은 major 다', 'python3 /var/tmp/.lab5/chk.py major'),
      chk('올릴 것이 없으면 아무것도 찍지 않고, 태그가 없으면 0.0.0 에서 시작한다', 'python3 /var/tmp/.lab5/chk.py none')])

b.choice('CI 가 체크아웃한 파일의 수정 시각',
         '로컬에서는 `make` 가 바뀐 파일만 다시 빌드하는데, CI 러너에서는 `out/` 캐시를 되살려도 늘 전부 다시 빌드합니다. 원인을 가장 바르게 설명한 것은?',
         'git 저장소에 무엇이 기록되는지 떠올려 보세요.',
         ['git 은 파일 시각을 저장하지 않아, 새로 체크아웃한 파일은 모두 체크아웃한 순간의 시각을 가진다',
          'git 은 커밋 시각을 파일마다 저장했다가 체크아웃할 때 그대로 되돌려 주므로, 캐시 쪽 시각이 틀렸다',
          '러너의 시계가 UTC 라서 한국 시각으로 만든 캐시 파일이 늘 아홉 시간 미래로 보인다',
          '캐시를 되살리는 단계가 파일 내용을 바꾸지 않아도 out/ 의 해시를 새로 계산해 다시 빌드를 부른다'], 0,
         'git 은 파일 내용과 실행 권한만 기록하고 수정 시각은 기록하지 않습니다. 그래서 새로 체크아웃한 소스는 모두 "방금" 시각이고, 캐시에서 되살린 결과물은 그보다 옛 시각이라 시각 비교(make, `find -newer`)는 모든 것을 다시 빌드합니다. '
         '커밋 시각을 파일마다 되돌려 주는 기능은 git 에 없고, 시간대는 유닉스 시각 비교에 영향을 주지 않으며, 캐시 복원은 해시를 계산하지 않습니다. 그래서 CI 의 증분 빌드는 내용 해시(Bazel·Gradle·ccache 등)로 판단합니다.')

b.fill('앞 작업이 실패해도 늘 도는 정리 작업',
       'GitHub Actions 에서 `cleanup` 작업은 `deploy` 다음에 돌되, `deploy` 가 성공하든 실패하든 **늘** 돌아야 합니다(기본은 needs 가 실패하면 건너뜀). 빈칸에 들어갈 함수 이름은?',
       '상태 확인 함수 넷 가운데 어느 결과에서든 참인 것입니다.',
       'jobs:\n  cleanup:\n    needs: deploy\n    if: ${{ {0}() }}\n    runs-on: ubuntu-latest\n    steps:\n      - run: ./scripts/cleanup-preview.sh',
       ['always', 'failure', 'success', 'cancelled'], [0],
       '`needs` 로 이은 작업은 앞 작업이 실패하면 기본으로 건너뜁니다(실습 3 의 skipped). `if: ${{ always() }}` 를 주면 앞 결과와 상관없이 돕니다. '
       '`failure()` 는 앞 작업이 실패했을 때만, `success()` 는 성공했을 때만(기본값), `cancelled()` 는 취소됐을 때만 참이라 "늘" 이 아닙니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 지금은 같은 커밋인데도 값이 다르다
git clone -q /srv/ci/app /tmp/other
cd /srv/ci/app && sh /srv/ci/build.sh /tmp/a.tgz
cd /tmp/other && sh /srv/ci/build.sh /tmp/b.tgz
sha256sum /tmp/a.tgz /tmp/b.tgz; tar -tvzf /tmp/a.tgz

# 체크아웃마다 달라지는 것을 하나씩 고정한다: 담는 순서, 시각(커밋 시각), 주인, 권한.
# 권한 a+rX 는 모두 읽기, 실행은 폴더와 실행 파일만이라는 뜻이다. gzip -n 은 압축한 시각을 적지 않는다
```edit /srv/ci/build.sh
 set -e
-tar -czf "$1" src
+tar --sort=name --mtime="@$(git log -1 --format=%ct)" --owner=0 --group=0 --numeric-owner \\
+    --mode='a+rX,u+w,go-w' -cf - src | gzip -n > "$1"
```

[ -d /tmp/other ] || git clone -q /srv/ci/app /tmp/other; cd /srv/ci/app && sh /srv/ci/build.sh /tmp/a.tgz; cd /tmp/other && sh /srv/ci/build.sh /tmp/b.tgz; sha256sum /tmp/a.tgz /tmp/b.tgz

# tar 는 파일 시각·주인·권한(umask 따라 다름)·폴더를 읽은 순서를 그대로 담는다. 체크아웃마다 달라지는 것을 모두 고정해야 바이트가 같아진다
# 시각은 "지금" 이 아니라 커밋 시각(SOURCE_DATE_EPOCH 관례)으로 둔다. git archive 도 같은 일을 하지만 권한 기본값(tar.umask)을 확인한다''',
    2: '''# 두 번 돌려 본다. 내용이 그대로인데 시각만 새로워도 다시 컴파일한다
cd /srv/ci/mono; sh /srv/ci/build.sh; touch mods/*/*; sh /srv/ci/build.sh; cat /srv/ci/compile.log

# 모듈 폴더의 파일마다 "해시 경로" 줄을 만들고 그 목록을 다시 해시하면 값 하나가 된다.
# 지난번 값(out/모듈.inputs)과 같으면 건너뛴다. -print0, -z, -0 은 빈칸이 든 이름 때문이다
```edit /srv/ci/build.sh
   m=$(basename "$d")
-  if [ ! -e "out/$m.bin" ] || [ -n "$(find "$d" -newer "out/$m.bin")" ]; then
-    /srv/ci/bin/compile "$m"
+  sum=$(cd "$d" && find . -type f -print0 | LC_ALL=C sort -z | xargs -0 -r sha256sum | sha256sum)
+  if [ ! -e "out/$m.bin" ] || [ "$(cat "out/$m.inputs" 2>/dev/null)" != "$sum" ]; then
+    /srv/ci/bin/compile "$m" && echo "$sum" > "out/$m.inputs"
   fi
```

cd /srv/ci/mono; : > /srv/ci/compile.log; sh /srv/ci/build.sh; touch mods/*/*; sh /srv/ci/build.sh; cat /srv/ci/compile.log

# git 은 파일 시각을 저장하지 않아 체크아웃하면 모두 "지금" 이 되고, 캐시·tar 로 되살린 파일은 옛 시각을 가진다. 시각 비교는 둘 다에서 틀린다
# 해시에 파일 경로도 넣어야 이름 바꿈·새 파일이 잡힌다. 기록(out/모듈.inputs)은 결과물 옆에 두어 캐시와 함께 옮겨지게 한다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    3: dict(file='/srv/ci/run.sh', runs=['cat /srv/ci/jobs.txt', 'sh /srv/ci/run.sh; echo "rc=$?"; cat /srv/ci/result.txt'], desc=[('지금 `/srv/ci/run.sh` 는 적힌 차례대로 돌다가 첫 실패에서 멈춥니다. 그래서 `integ` 가 실패하면 상관없는 `docs` 도 돌지 않고, 적힌 차례가 needs 와 맞지 않아 `deploy` 가 `package` 보다 먼저 돕니다(', '지금까지 쓰던 스크립트는 적힌 차례대로 돌다가 첫 실패에서 멈췄습니다. 그래서 `integ` 가 실패하면 상관없는 `docs` 도 돌지 않았고, 적힌 차례가 needs 와 맞지 않아 `deploy` 가 `package` 보다 먼저 돌았습니다('), ('`run.sh` 를 고쳐 다음을', '새로 쓰던 `/srv/ci/run.sh` 를 마저 채워 다음을')], hint='작업 하나의 상태는 needs 의 상태만 보면 정해집니다. 하나라도 `failed` 나 `skipped` 면 건너뛰고, 모두 `passed` 면 돌리고, 아직 정해지지 않은 것(`None`)이 있으면 이번 바퀴에서는 그냥 지나갑니다.', code=r'''
#!/bin/sh
# jobs.txt 의 작업을 needs 에 맞춰 돌린다
python3 - <<'PY'
import subprocess, sys

jobs = {}        # 작업 이름 -> (필요한 작업 목록, 명령)
for line in open('/srv/ci/jobs.txt'):
    w = line.split(None, 2)
    if len(w) == 3 and not w[0].startswith('#'):
        jobs[w[0]] = ([] if w[1] == '-' else w[1].split(','), w[2].strip())

state = {}       # 작업 이름 -> passed, failed, skipped. 아직 정해지지 않은 작업은 없다
progress = True
while progress:                          # 한 바퀴 돌아 아무것도 정해지지 않으면 끝낸다
    progress = False
    for name, (needs, cmd) in jobs.items():
        if name in state:
            continue
        got = [state.get(n) for n in needs]      # 필요한 작업들의 상태. 아직이면 None
        #[ got 에 failed 나 skipped 가 있으면 이 작업을 skipped 로 적는다
        #> 건너뛴 작업에 기대는 작업도 건너뛰니, 실패가 하류로 저절로 퍼진다
        if 'failed' in got or 'skipped' in got:
            state[name] = 'skipped'
        #]
        #[ 아니고 got 이 모두 passed 면 명령을 돌려, 종료 코드에 따라 passed 나 failed 로 적는다 (subprocess.run(['sh', '-c', cmd]).returncode)
        #> 필요한 작업이 없으면 got 이 빈 목록이고, all 은 빈 목록에 True 를 준다. 그래서 바로 돈다
        elif all(g == 'passed' for g in got):
            rc = subprocess.run(['sh', '-c', cmd]).returncode
            state[name] = 'passed' if rc == 0 else 'failed'
        #]
        if name in state:
            progress = True

with open('/srv/ci/result.txt', 'w') as f:
    for name in state:
        f.write(name + ' ' + state[name] + '\n')
#[ failed 가 하나라도 있으면 종료 코드 1 로 끝낸다
#> skipped 만으로는 실패가 아니지만, 건너뛴 작업이 있다면 실패한 작업도 있다
if 'failed' in state.values():
    sys.exit(1)
#]
PY
'''),
    4: dict(file='/srv/ci/shard.sh', runs=['cat /srv/ci/timings.txt', 'for i in 1 2 3; do echo "== 러너 $i"; sh /srv/ci/shard.sh $i 3; done'], desc=[('지금은 이름순으로 개수만 고르게 나눠서 오래 걸리는 테스트가 한 러너에 몰립니다.', '지금까지는 이름순으로 개수만 고르게 나눠서 오래 걸리는 테스트가 한 러너에 몰렸습니다.'), ('`shard.sh` 를 고쳐 다음을', '새로 쓰던 `shard.sh` 를 마저 채워 다음을')], hint='긴 테스트부터 하나씩, 그때 가장 가벼운 러너에 넣습니다. 러너마다 따로 계산해도 같은 답이 나와야 하니, 시간이 같을 때의 순서도 정해 두세요. 뼈대를 채운 뒤 러너마다의 시간 합을 견줘 보세요.', code=r'''
#!/bin/sh
# 사용: shard.sh 번호 개수  ->  이 러너가 돌릴 테스트
python3 - "$1" "$2" <<'PY'
import sys

me, count = int(sys.argv[1]), int(sys.argv[2])
tests = open('/srv/ci/tests.txt').read().split()
sec = {}                                    # 테스트 이름 -> 지난 실행의 초
for line in open('/srv/ci/timings.txt'):
    if len(line.split()) == 2:
        name, t = line.split()
        sec[name] = float(t)

for t in tests:
    #[ 기록이 없는 테스트의 시간을 60 으로 채운다
    #> 새로 생긴 테스트에는 지난 기록이 없다. setdefault 는 없을 때만 넣는다
    #| pass
    sec.setdefault(t, 60)
    #]

#[ tests 를 오래 걸리는 것부터 정렬한다. 시간이 같으면 이름순으로 한다 (sort 의 key 에 (-시간, 이름))
#> 러너마다 따로 계산하므로 순서가 늘 같아야 한다. 이름까지 넣으면 같은 시간이어도 순서가 정해진다
tests.sort(key=lambda t: (-sec[t], t))
#]

load = [0] * count                          # 러너마다 지금까지 맡은 시간의 합
for t in tests:
    i = 0
    #[ 지금 load 가 가장 작은 러너의 번호를 i 에 넣는다 (min 과 index)
    #> 긴 것부터 가장 한가한 러너에 주면 끝나는 시간이 비슷해진다. 같으면 index 가 앞 번호를 고른다
    i = load.index(min(load))
    #]
    load[i] += sec.get(t, 0)
    if i == me - 1:                         # 러너 번호는 1부터, 목록의 번호는 0부터다
        print(t)
PY
'''),
    5: dict(file='/srv/ci/next_version.sh', runs=['cd /srv/ci/repo; git log --oneline --decorate', 'cd /srv/ci/repo; sh /srv/ci/next_version.sh'], desc=[('가 다음 릴리스 버전을 찍어야 하는데, `/srv/ci/repo` 에서 돌리면 엉뚱한 값이 나옵니다. 다음 규칙대로 다시 만드세요.', '는 다음 릴리스 버전을 찍는 스크립트입니다. 지금까지 쓰던 것은 `/srv/ci/repo` 에서 엉뚱한 값을 냈습니다. 새로 쓰던 스크립트를 다음 규칙대로 마저 채우세요.')], code=r'''
#!/bin/sh
# 저장소 폴더 안에서 실행한다. 다음 릴리스 버전을 찍는다
last=""
#[ HEAD 의 기록에 든 태그(git tag --merged HEAD) 가운데 vX.Y.Z 꼴만 골라, 버전이 가장 큰 것을 last 에 담는다 (grep -E, sort -V)
#> 글자로 정렬하면 v1.9.0 이 v1.10.0 보다 뒤에 온다. ^ 와 $ 로 앞뒤를 막아야 v1.2.0-rc.1 이 빠진다
last=$(git tag --merged HEAD | grep -E '^v[0-9]+\.[0-9]+\.[0-9]+$' | sort -V | tail -n 1)
#]
if [ -n "$last" ]; then range="$last..HEAD"; else range=HEAD; last=v0.0.0; fi

subjects=$(git log --format=%s $range)      # 제목만
bodies=$(git log --format=%b $range)        # 본문만

bump=none
if echo "$subjects" | grep -qE '^(fix|perf)(\([^)]*\))?: '; then bump=patch; fi
#[ 제목이 feat: 나 feat(범위): 로 시작하는 커밋이 있으면 bump 를 minor 로 둔다 (윗줄처럼)
#> 작은 것부터 차례로 보고 덮어쓰면, 마지막에는 가장 큰 것이 남는다
if echo "$subjects" | grep -qE '^feat(\([^)]*\))?: '; then bump=minor; fi
#]
#[ 타입 뒤에 ! 가 붙은 제목이 있거나, 본문에 BREAKING CHANGE: 로 시작하는 줄이 있으면 bump 를 major 로 둔다
#> 타입은 무엇이든 되므로 [a-z]+ 로 적는다. 두 조건을 || 로 잇는다
if echo "$subjects" | grep -qE '^[a-z]+(\([^)]*\))?!: ' || echo "$bodies" | grep -q '^BREAKING CHANGE: '; then bump=major; fi
#]

# v1.10.3 을 점으로 나눠 x=1 y=10 z=3 에 담는다
IFS=. read -r x y z <<END
${last#v}
END
case $bump in
  patch) echo "$x.$y.$((z + 1))" ;;
  #[ minor 와 major 일 때 찍을 버전을 적는다
  #> 올린 자리보다 아래는 0 으로 돌아간다
  minor) echo "$x.$((y + 1)).0" ;;
  major) echo "$((x + 1)).0.0" ;;
  #]
esac
'''),
})

if __name__ == '__main__':
    preview(b)
