import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1478: 배포 파이프라인 단원 155(CI/CD 기초) 실습 2 — 1459(CI 기초 손연습) 뒤에 둔다. 실습 6개 + 객관식 1 + 빈칸 1.
# 근거: 단원 155 는 실습이 1220·1459 뿐이고 "CI 가 결과를 남기고 나누는 일"(테스트 보고서, 캐시 키, 매트릭스, 보관 기간, 포크 PR 의 비밀)은 실습이 없다.
# 샌드박스 linux(etude-linux): sh(dash), python3 3.10(xml.etree), git. 채점용 생성기는 /var/tmp/.lab* 에 둔다(위협 모델 안, 학습자는 root).
# 비교한 세트: 1220(바뀐 서비스 목록·병렬 wait·결과물 이름·post 보고서·credentials), 1459(pre-commit 훅·병합 결과 테스트·시간 제한 러너·결과물 보관·빌드 번호 순 정리·태그 검사),
#   1221:3(캐시 키에 잠금 파일 해시가 빠짐 — 파일 하나, 브랜치 이름 키), 1041:5·1468(레지스트리 태그 보존), 1109:2(테스트 통과해야 push), 1050·1469(비밀 유출·보관),
#   1458(파이프라인 스크립트 사고), 64·82(Jenkins·GitOps 퀴즈).
# 새 각도(겹치지 않게): JUnit XML 보고서를 직접 내기(이스케이프·건너뜀·종료 코드), 여러 잡의 JUnit 보고서에서 실패 테스트 이름 뽑기(속성 숫자·CDATA 함정),
#   모노레포의 잠금 파일 여러 개로 캐시 키 만들기(깊은 폴더, 파일 사이로 줄을 옮기면 같은 해시가 되는 함정 — 1221:3 은 파일 하나와 브랜치 키),
#   환경 변수 조합 매트릭스(제외 규칙, 한 칸이 실패해도 나머지 진행), 브랜치별 결과물 보관 기간(고정·브랜치마다 마지막 성공 남기기, 미리보기),
#   포크 PR 에 비밀을 주지 않고 테스트만 돌리는 규칙(포크의 main 브랜치 함정).


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


PREP = "rm -rf /srv/ci /tmp/.lab* /var/tmp/.lab*; mkdir -p /srv/ci"

# ---------------------------------------------------------------- 1. JUnit XML 내기
RUN1 = '''#!/bin/sh
# 테스트 스크립트를 모두 돌려 JUnit XML 보고서를 만든다 (CI 가 이 파일을 읽어 결과 화면을 그린다)
# 테스트 스크립트 약속: 종료 코드 0 = 통과, 77 = 건너뜀, 그 밖 = 실패(까닭은 표준 에러)
set -e
out=/srv/ci/reports/junit.xml
mkdir -p /srv/ci/reports
n=0; f=0
body=""
for t in /srv/ci/app/tests/*.sh; do
  name=$(basename "$t" .sh)
  n=$((n+1))
  if sh "$t" >/dev/null 2>/tmp/err.txt; then
    body="$body<testcase classname=\\"unit\\" name=\\"$name\\"/>"
  else
    f=$((f+1))
    body="$body<testcase classname=\\"unit\\" name=\\"$name\\"><failure message=\\"$(cat /tmp/err.txt)\\"/></testcase>"
  fi
done
echo "<testsuite name=\\"unit\\" tests=\\"$n\\" failures=\\"$f\\">$body</testsuite>" > $out
'''
TESTS1 = {
    'test_login': "echo 'login ok'\nexit 0\n",
    'test_cart_total': "printf '%s\\n' 'expected <total>=1200 & got \"1100\"' >&2\nexit 1\n",
    'test_payment_sandbox': "echo 'skip: 결제 샌드박스가 없음' >&2\nexit 77\n",
    'test_search': "echo 'search ok'\nexit 0\n",
    'test_profile': "printf '%s\\n' 'assert status == 200, got <500>' >&2\nexit 2\n",
}
CHK1 = r'''
import os, random, shutil, subprocess, sys, xml.etree.ElementTree as ET
mode = sys.argv[1]; r = random.SystemRandom()
T = '/srv/ci/app/tests'; shutil.rmtree(T, ignore_errors=True); os.makedirs(T)
shutil.rmtree('/srv/ci/reports', ignore_errors=True)
words = ['login', 'cart', 'order', 'search', 'refund', 'coupon', 'stock', 'profile', 'invoice', 'export']
msgs = ['expected <total>=%d & got "%d"', '응답 코드가 다릅니다: want <200> got <%d> (retry=%d)', 'a & b > c 가 거짓: %d, %d']
sts = ['pass', 'pass', 'skip', 'pass'] if mode == 'pass' else ['fail', 'fail', 'skip', 'pass', 'pass', 'skip']
r.shuffle(sts); exp = {}
for st, w in zip(sts, r.sample(words, len(sts))):
    name = 'test_%s_%d' % (w, r.randint(10, 99))
    if st == 'pass':
        body = "echo '%s ok'\nexit 0\n" % w; msg = ''
    elif st == 'skip':
        body = "echo 'skip: 준비 안 됨' >&2\nexit 77\n"; msg = ''
    else:
        msg = r.choice(msgs) % (r.randint(100, 999), r.randint(100, 999))
        body = "echo 'running %s'\nprintf '%%s\\n' '%s' >&2\nexit %d\n" % (w, msg, r.choice([1, 2, 3]))
    open('%s/%s.sh' % (T, name), 'w').write(body); exp[name] = (st, msg)
p = subprocess.run(['sh', '/srv/ci/run_tests.sh'], cwd='/', capture_output=True, timeout=12)
nf = sum(1 for s, _ in exp.values() if s == 'fail'); ns = sum(1 for s, _ in exp.values() if s == 'skip')
def bad(m): print(m, file=sys.stderr); sys.exit(1)
if p.returncode != (1 if nf else 0): bad('종료 코드 %d' % p.returncode)
try:
    root = ET.parse('/srv/ci/reports/junit.xml').getroot()
except Exception as e:
    bad('XML 을 읽지 못함: %s' % e)
suite = root if root.tag == 'testsuite' else root.find('testsuite')
if suite is None: bad('testsuite 없음')
try:
    if (int(suite.get('tests')), int(suite.get('failures')), int(suite.get('skipped', '0'))) != (len(exp), nf, ns): bad('속성 숫자')
except (TypeError, ValueError):
    bad('속성 없음')
cases = {c.get('name'): c for c in suite.findall('testcase')}
if set(cases) != set(exp) or len(suite.findall('testcase')) != len(exp): bad('testcase 목록')
for n, (st, msg) in exp.items():
    c = cases[n]; f = c.find('failure'); s = c.find('skipped')
    if c.get('classname') != 'unit': bad('classname')
    if st == 'pass' and (f is not None or s is not None): bad(n)
    if st == 'skip' and (s is None or f is not None): bad(n)
    if st == 'fail' and (f is None or msg not in (f.get('message') or '') + (f.text or '')): bad(n)
'''
S1 = (PREP + "; mkdir -p /srv/ci/app/tests /var/tmp/.lab1; " + put('/srv/ci/run_tests.sh', RUN1) + "; "
      + "; ".join(put(f'/srv/ci/app/tests/{k}.sh', v) for k, v in TESTS1.items()) + "; " + put('/var/tmp/.lab1/chk.py', CHK1))
SOL1 = '''cat /srv/ci/app/tests/*.sh; sh /srv/ci/run_tests.sh; echo "rc=$?"; cat /srv/ci/reports/junit.xml
cat > /srv/ci/run_tests.sh <<'EOF'
#!/bin/sh
python3 - <<'PY'
import glob, os, subprocess, sys, xml.etree.ElementTree as ET
suite = ET.Element('testsuite', name='unit')
tests = sorted(glob.glob('/srv/ci/app/tests/*.sh')); fails = skips = 0
for t in tests:
    p = subprocess.run(['sh', t], capture_output=True, text=True)
    tc = ET.SubElement(suite, 'testcase', classname='unit', name=os.path.basename(t)[:-3])
    if p.returncode == 77:
        ET.SubElement(tc, 'skipped'); skips += 1
    elif p.returncode != 0:
        f = ET.SubElement(tc, 'failure', message=p.stderr.strip()); f.text = p.stderr; fails += 1
suite.set('tests', str(len(tests))); suite.set('failures', str(fails)); suite.set('skipped', str(skips))
os.makedirs('/srv/ci/reports', exist_ok=True)
ET.ElementTree(suite).write('/srv/ci/reports/junit.xml', encoding='utf-8', xml_declaration=True)
sys.exit(1 if fails else 0)
PY
EOF
sh /srv/ci/run_tests.sh; echo "rc=$?"; python3 -c "import xml.etree.ElementTree as E; print(E.parse('/srv/ci/reports/junit.xml').getroot().attrib)"

# 문자열을 이어 붙여 XML 을 만들면 메시지 속 < & " 가 문서를 깨뜨린다. XML 라이브러리로 만들면 이스케이프를 알아서 한다
# 보고서를 남기는 일과 단계의 성공·실패(종료 코드)는 따로다. 실패해도 보고서는 쓰고, 종료 코드는 1 로 끝내야 CI 가 빨간불을 켠다'''

# ---------------------------------------------------------------- 2. 여러 보고서에서 실패 테스트 뽑기
GEN2 = r'''
import os, random, sys, shutil
r = random.SystemRandom()
d, ans, allpass = sys.argv[1], sys.argv[2], len(sys.argv) > 3
shutil.rmtree(d, ignore_errors=True); os.makedirs(d)
mods = ['api.OrderTest', 'api.CartTest', 'api.UserTest', 'web.LoginTest', 'web.SearchTest', 'jobs.ExportTest', 'jobs.MailTest', 'e2e.CheckoutTest']
r.shuffle(mods); failed = []
def case(cls, name, st):
    s = '    <testcase classname="%s" name="%s" time="%.3f"' % (cls, name.replace('&', '&amp;').replace('<', '&lt;'), r.uniform(0.01, 3))
    if st == 'pass':
        if r.random() < 0.4:
            return s + '>\n      <system-out><![CDATA[retry 1: <failure> timeout & FAILED once, then passed]]></system-out>\n    </testcase>'
        return s + '/>'
    if st == 'failure':
        b = r.choice(['<failure message="assert 200 == 500" type="AssertionError">Traceback ...</failure>', '<failure/>'])
    elif st == 'error':
        b = '<error message="connection refused" type="ConnectionError"/>'
    else:
        b = '<skipped message="no database"/>'
    return s + '>\n      ' + b + '\n    </testcase>'
def suite(cls, n, param=False):
    cs = []; nf = 0
    for i in range(n):
        name = 'test_%s_%d' % (r.choice(['create', 'update', 'list', 'delete', 'retry', 'render']), i)
        st = 'pass' if allpass else r.choice(['pass'] * 6 + ['failure', 'error', 'skipped'])
        if param and not allpass and i == 0:
            name, st = 'test_price[1<2&qty=3]', 'failure'
        if st in ('failure', 'error'):
            failed.append(cls + '.' + name); nf += 1
        cs.append(case(cls, name, st))
    stale = r.choice([0, nf + 2]) if not allpass else 0   # 합친 도구가 남긴 속성 숫자는 맞지 않을 수 있다
    return '  <testsuite name="%s" tests="%d" failures="%d">\n%s\n  </testsuite>' % (cls, n, stale, '\n'.join(cs))
h = '<?xml version="1.0" encoding="UTF-8"?>\n'
open(d + '/job-unit.xml', 'w').write(h + '<testsuites>\n' + suite(mods[0], 5) + '\n' + suite(mods[1], 4, True) + '\n</testsuites>\n')
open(d + '/job-api.xml', 'w').write(h + suite(mods[2], 6)[2:].replace('\n  ', '\n') + '\n')
open(d + '/job-e2e.xml', 'w').write(h + '<testsuites>\n' + suite(mods[3], 4) + '\n' + suite(mods[4], 3) + '\n' + suite(mods[5], 5) + '\n</testsuites>\n')
if not allpass and len(failed) < 3:
    os.execvp(sys.executable, [sys.executable] + sys.argv)   # 실패가 너무 적으면 다시 만든다
open(ans, 'w').write(''.join(x + '\n' for x in sorted(failed)))
'''
S2 = PREP + "; mkdir -p /var/tmp/.lab2; " + put('/var/tmp/.lab2/gen.py', GEN2) + "; python3 /var/tmp/.lab2/gen.py /srv/ci/reports /var/tmp/.lab2/ans0"
C2A = ("python3 /var/tmp/.lab2/gen.py /var/tmp/.lab2/r1 /var/tmp/.lab2/ans1 && out=$(cd / && sh /srv/ci/failed_tests.sh /var/tmp/.lab2/r1 2>/dev/null); rc=$?; "
       "[ $rc = 1 ] && [ \"$(printf '%s\\n' \"$out\" | sort)\" = \"$(sort /var/tmp/.lab2/ans1)\" ]")
C2B = ("python3 /var/tmp/.lab2/gen.py /var/tmp/.lab2/r2 /var/tmp/.lab2/ans2 pass && out=$(cd / && sh /srv/ci/failed_tests.sh /var/tmp/.lab2/r2 2>/dev/null); rc=$?; "
       "[ $rc = 0 ] && [ -z \"$out\" ]")
SOL2 = '''ls /srv/ci/reports; head -30 /srv/ci/reports/job-unit.xml
grep -c '<failure' /srv/ci/reports/*.xml      # CDATA 속 글자까지 세므로 틀린 숫자다
cat > /srv/ci/failed_tests.sh <<'EOF'
#!/bin/sh
# 사용: failed_tests.sh 보고서폴더 — 실패(failure·error)한 테스트를 classname.name 으로 한 줄씩 찍는다
python3 - "$1" <<'PY'
import glob, sys, xml.etree.ElementTree as ET
bad = []
for f in sorted(glob.glob(sys.argv[1] + '/*.xml')):
    for tc in ET.parse(f).getroot().iter('testcase'):
        if tc.find('failure') is not None or tc.find('error') is not None:
            bad.append(tc.get('classname') + '.' + tc.get('name'))
for b in sorted(bad):
    print(b)
sys.exit(1 if bad else 0)
PY
EOF
sh /srv/ci/failed_tests.sh /srv/ci/reports; echo "rc=$?"

# testsuite 의 failures 속성은 보고서를 합친 도구가 잘못 남길 수 있고, grep 은 CDATA 로그 속 "<failure" 까지 센다. testcase 마다 자식 요소를 본다
# error(테스트 밖의 예외)도 실패다. 이름 속 &lt; 같은 엔티티는 XML 파서가 원래 글자로 풀어 준다'''

# ---------------------------------------------------------------- 3. 모노레포 캐시 키
KEY3 = '''#!/bin/sh
# 저장소 폴더에서 실행한다. 의존성 캐시 키를 한 줄로 찍는다
echo "deps-$(cat services/*/requirements.lock | sha256sum | cut -c1-16)"
'''
MKREPO3 = r'''
import os, random, sys, json
r = random.SystemRandom()
v = lambda: '%d.%d.%d' % (r.randint(1, 5), r.randint(0, 30), r.randint(0, 9))
L = {'services/api/requirements.lock': ['fastapi==%s' % v(), 'pydantic==%s' % v(), 'uvicorn==%s' % v()],
     'services/web/requirements.lock': ['jinja2==%s' % v(), 'requests==%s' % v()],
     'services/worker/requirements.lock': ['celery==%s' % v(), 'redis==%s' % v()],
     'libs/common/requirements.lock': ['attrs==%s' % v(), 'six==%s' % v()]}
O = {'README.md': '# shop\n', 'services/api/main.py': 'print("api")\n', 'services/web/app.py': 'print("web")\n', 'libs/common/util.py': 'X = 1\n'}
json.dump(dict(L=L, O=O), open(sys.argv[1], 'w'))
'''
CHK3 = r'''
import json, os, re, shutil, subprocess, sys, random
mode = sys.argv[1]; base = json.load(open('/var/tmp/.lab3/base.json')); r = random.SystemRandom()
W = '/var/tmp/.lab3/w'; shutil.rmtree(W, ignore_errors=True)
def bad(m): print(m, file=sys.stderr); sys.exit(1)
def mk(name, L, O, rev=False):
    p = os.path.join(W, name); items = list(L.items()) + list(O.items())
    for f, c in (reversed(items) if rev else items):
        os.makedirs(os.path.dirname(os.path.join(p, f)), exist_ok=True)
        open(os.path.join(p, f), 'w').write(''.join(x + '\n' for x in c) if isinstance(c, list) else c)
    return p
def key(p):
    q = subprocess.run(['sh', '/srv/ci/cache_key.sh'], cwd=p, capture_output=True, text=True, timeout=5)
    out = q.stdout.strip()
    if q.returncode != 0 or not re.fullmatch(r'deps-[A-Za-z0-9._-]+', out): bad('키 모양: %r' % out)
    return out
L, O = base['L'], base['O']
a = key(mk('a', L, O))
if mode == 'same':
    O2 = dict(O); O2['README.md'] = '# shop\n\n변경 %d\n' % r.randint(1, 9999); O2['services/api/main.py'] = 'print("api v2")\n'
    if not (a == key(mk('a', L, O)) == key(mk('b', L, O, rev=True)) == key(mk('c', L, O2))): bad('같은 의존성인데 키가 다르다')
elif mode == 'change':
    L2 = json.loads(json.dumps(L)); L2['libs/common/requirements.lock'][1] = 'six==9.%d.0' % r.randint(0, 99)
    L3 = json.loads(json.dumps(L)); L3['services/zeta/requirements.lock'] = ['httpx==0.%d.0' % r.randint(10, 99)]
    L4 = json.loads(json.dumps(L)); L4['services/worker/requirements.lock'][0] = 'celery==9.%d.1' % r.randint(0, 99)
    ks = [a, key(mk('d', L2, O)), key(mk('e', L3, O)), key(mk('f', L4, O))]
    if len(set(ks)) != 4: bad('잠금 파일이 바뀌었는데 키가 같다')
else:
    L5 = json.loads(json.dumps(L)); x = L5['services/api/requirements.lock'].pop(); L5['services/web/requirements.lock'].insert(0, x)
    if a == key(mk('g', L5, O)): bad('줄을 다른 서비스로 옮겼는데 키가 같다')
'''
WR3 = r'''
import json, os
d = json.load(open('/var/tmp/.lab3/base.json'))
for f, c in list(d['L'].items()) + list(d['O'].items()):
    p = '/srv/ci/repo/' + f; os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'w').write(''.join(x + '\n' for x in c) if isinstance(c, list) else c)
'''
S3 = (PREP + "; mkdir -p /var/tmp/.lab3; " + put('/var/tmp/.lab3/mk.py', MKREPO3) + "; python3 /var/tmp/.lab3/mk.py /var/tmp/.lab3/base.json; "
      + put('/var/tmp/.lab3/chk.py', CHK3) + "; " + put('/srv/ci/cache_key.sh', KEY3)
      + "; " + put('/var/tmp/.lab3/wr.py', WR3) + "; python3 /var/tmp/.lab3/wr.py")
SOL3 = '''cd /srv/ci/repo; find . -name requirements.lock; sh /srv/ci/cache_key.sh
cat > /srv/ci/cache_key.sh <<'EOF'
#!/bin/sh
# 저장소 폴더에서 실행한다. 모든 requirements.lock 의 경로와 내용으로 키를 만든다
sum=$(find . -type f -name requirements.lock | LC_ALL=C sort | xargs sha256sum | sha256sum | cut -c1-16)
echo "deps-$sum"
EOF
sh /srv/ci/cache_key.sh

# 파일들을 이어 붙여 한 번에 해시하면 경계가 사라져, 한 파일의 마지막 줄을 다음 파일 첫 줄로 옮겨도 같은 키가 된다. 파일마다 "해시 + 경로" 줄을 만들고 그 목록을 해시한다
# find 가 내놓는 순서는 정해져 있지 않으니 정렬한다. GitHub Actions 의 hashFiles('**/requirements.lock') 도 파일마다 해시한 뒤 다시 해시한다'''

# ---------------------------------------------------------------- 4. 환경 변수 매트릭스
BUILD4 = '''#!/bin/sh
# 매트릭스 한 칸을 빌드한다. 축 값은 환경 변수로 받는다(축 이름은 matrix.txt 의 axis 줄)
line=""
for a in $(awk '$1=="axis"{print $2}' /srv/ci/matrix.txt); do
  eval "v=\\${$a-}"
  [ -n "$v" ] || { echo "build: $a 가 비어 있음" >&2; exit 2; }
  line="$line $a=$v"
done
line=${line# }
echo "$line" >> /srv/ci/matrix.log
if grep -qxF "$line" /srv/ci/fail.txt 2>/dev/null; then echo "FAIL: $line"; exit 1; fi
echo "ok: $line"
'''
MATRIX4 = '''# axis 축이름 값...   (축마다 모든 값을 조합한다)
# exclude 축=값 ...    (적힌 값이 모두 맞는 조합은 돌리지 않는다)
axis DB mariadb postgres
axis MODE fast full
exclude DB=postgres MODE=fast
'''
START4 = '''#!/bin/sh
# 매트릭스 빌드 (지금 축에 맞춰 손으로 적어 둔 것)
set -e
for db in mariadb postgres; do
  for mode in fast full; do
    DB=$db MODE=$mode sh /srv/ci/build.sh
  done
done
'''
CHK4 = r'''
import itertools, os, random, subprocess, sys
mode = sys.argv[1]; r = random.SystemRandom()
def bad(m): print(m, file=sys.stderr); sys.exit(1)
pool = {'DB': ['mariadb', 'postgres', 'mysql'], 'MODE': ['fast', 'full', 'smoke'], 'CACHE': ['on', 'off'], 'ARCH': ['amd64', 'arm64'],
        'STORE': ['s3', 'local', 'nfs'], 'FEATURE': ['new-ui', 'old-ui']}
names = r.sample(sorted(pool), 3)
axes = [(n, r.sample(pool[n], r.randint(2, len(pool[n])))) for n in names]
combos = [dict(zip(names, c)) for c in itertools.product(*[v for _, v in axes])]
ex = []
for _ in range(2):
    c = r.choice(combos); ks = r.sample(names, r.randint(1, 2)); ex.append({k: c[k] for k in ks})
run = [c for c in combos if not any(all(c[k] == v for k, v in e.items()) for e in ex)]
if len(run) < 3:
    os.execvp(sys.executable, [sys.executable] + sys.argv)
line = lambda c: ' '.join('%s=%s' % (n, c[n]) for n in names)
fails = [] if mode == 'pass' else [line(c) for c in r.sample(run, 2)]
open('/srv/ci/matrix.txt', 'w').write(''.join('axis %s %s\n' % (n, ' '.join(v)) for n, v in axes) + ''.join('exclude %s\n' % ' '.join('%s=%s' % kv for kv in e.items()) for e in ex))
open('/srv/ci/fail.txt', 'w').write(''.join(x + '\n' for x in fails)); open('/srv/ci/matrix.log', 'w').close()
env = {'PATH': '/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin', 'HOME': '/root'}
p = subprocess.run(['sh', '/srv/ci/matrix.sh'], cwd='/', env=env, capture_output=True, timeout=12)
got = [x for x in open('/srv/ci/matrix.log').read().split('\n') if x]
if sorted(got) != sorted(line(c) for c in run): bad('돈 조합이 다르다: %s' % got)
if p.returncode != (1 if fails else 0): bad('종료 코드 %d' % p.returncode)
'''
S4 = (PREP + "; mkdir -p /var/tmp/.lab4; " + put('/var/tmp/.lab4/build.sh', BUILD4) + "; cp /var/tmp/.lab4/build.sh /srv/ci/build.sh; " + put('/srv/ci/matrix.txt', MATRIX4)
      + "; echo 'DB=mariadb MODE=full' > /srv/ci/fail.txt; " + put('/srv/ci/matrix.sh', START4) + "; " + put('/var/tmp/.lab4/chk.py', CHK4))
C4 = "cp /var/tmp/.lab4/build.sh /srv/ci/build.sh && python3 /var/tmp/.lab4/chk.py "
SOL4 = '''cat /srv/ci/matrix.txt; sh /srv/ci/matrix.sh; echo "rc=$?"; cat /srv/ci/matrix.log
cat > /srv/ci/matrix.sh <<'EOF'
#!/bin/sh
python3 - <<'PY'
import itertools, os, subprocess, sys
axes, ex = [], []
for l in open('/srv/ci/matrix.txt'):
    w = l.split()
    if not w or w[0].startswith('#'):
        continue
    if w[0] == 'axis':
        axes.append((w[1], w[2:]))
    elif w[0] == 'exclude':
        ex.append(dict(x.split('=', 1) for x in w[1:]))
bad = 0
for vals in itertools.product(*[v for _, v in axes]):
    c = dict(zip([a for a, _ in axes], vals))
    if any(all(c.get(k) == v for k, v in e.items()) for e in ex):
        continue
    rc = subprocess.run(['sh', '/srv/ci/build.sh'], env={**os.environ, **c}).returncode
    print('PASS' if rc == 0 else 'FAIL', c, flush=True)
    bad = bad or rc != 0
sys.exit(1 if bad else 0)
PY
EOF
: > /srv/ci/matrix.log; sh /srv/ci/matrix.sh; echo "rc=$?"; cat /srv/ci/matrix.log

# set -e 로 돌리면 첫 실패에서 멈춰 나머지 조합의 결과를 모른다(fail-fast). 끝까지 돌리고 마지막에 실패가 있었는지로 종료 코드를 정한다
# exclude 는 적힌 축만 비교한다. 축을 늘려도 스크립트를 고치지 않게 matrix.txt 를 읽어 조합을 만든다'''

# ---------------------------------------------------------------- 5. 결과물 보관 기간
GEN5 = r'''
import os, random, sys, time, shutil
r = random.SystemRandom(); D = '/srv/ci/artifacts'; ans = sys.argv[1]
shutil.rmtree(D, ignore_errors=True); os.makedirs(D)
now = time.time(); keep, drop = [], []
br = {'main': 30, 'feature/login': 7, 'fix/cart-total': 7, 'feature/old-search': 7}
ages = {'main': [1, 12, 25, 33, 41, 60], 'feature/login': [0.5, 3, 9, 15], 'fix/cart-total': [2, 6, 8, 20], 'feature/old-search': [18, 26, 40]}
num = 1000 + r.randint(0, 50); items = []
for b, lst in ages.items():
    for a in lst:
        items.append((b, a + r.uniform(-0.3, 0.3), r.choice(['success'] * 3 + ['failed'])))
items.sort(key=lambda x: -x[1])
pin = set(r.sample(range(len(items)), 2)); newest = {}
for i, (b, a, st) in enumerate(items):
    num += r.randint(1, 3); bid = 'b%d' % num
    if st == 'success': newest[b] = bid
    items[i] = (bid, b, a, st, i in pin)
for bid, b, a, st, p in items:
    d = os.path.join(D, bid); os.makedirs(d)
    c = int(now - a * 86400)
    open(d + '/meta', 'w').write('branch=%s\ncreated=%d\nstatus=%s\npinned=%s\n' % (b, c, st, 'yes' if p else 'no'))
    open(d + '/app.tar.gz', 'w').write('x' * 100)
    os.utime(d, (now, now))  # 폴더 시각은 created 와 무관(복사해 온 것처럼 지금). meta 로만 나이를 셀 수 있다
    (keep if (p or newest.get(b) == bid or a < br[b]) else drop).append(bid)
open(ans + '.keep', 'w').write(''.join(x + '\n' for x in sorted(keep)))
open(ans + '.drop', 'w').write(''.join(x + '\n' for x in sorted(drop)))
'''
PRUNE5 = '''#!/bin/sh
# 오래된 결과물을 지운다
find /srv/ci/artifacts -mindepth 1 -maxdepth 1 -type d -mtime +7 -exec rm -rf {} +
'''
S5 = (PREP + "; mkdir -p /var/tmp/.lab5; " + put('/var/tmp/.lab5/gen.py', GEN5) + "; python3 /var/tmp/.lab5/gen.py /var/tmp/.lab5/a0; " + put('/srv/ci/prune.sh', PRUNE5))
C5A = ("python3 /var/tmp/.lab5/gen.py /var/tmp/.lab5/a1 && out=$(cd / && sh /srv/ci/prune.sh --dry-run 2>/dev/null); rc=$?; "
       "[ $rc = 0 ] && [ \"$(printf '%s\\n' \"$out\" | grep . | sort)\" = \"$(cat /var/tmp/.lab5/a1.drop)\" ] && "
       "[ \"$(ls /srv/ci/artifacts | sort)\" = \"$(cat /var/tmp/.lab5/a1.keep /var/tmp/.lab5/a1.drop | sort)\" ]")
C5B = ("python3 /var/tmp/.lab5/gen.py /var/tmp/.lab5/a2 && (cd / && sh /srv/ci/prune.sh >/dev/null 2>&1) && "
       "[ \"$(ls /srv/ci/artifacts | sort)\" = \"$(cat /var/tmp/.lab5/a2.keep)\" ]")
SOL5 = '''cat /srv/ci/artifacts/*/meta | head -8
cat > /srv/ci/prune.sh <<'EOF'
#!/bin/sh
# 사용: prune.sh [--dry-run]
python3 - "$@" <<'PY'
import glob, os, shutil, sys, time
dry = '--dry-run' in sys.argv[1:]; now = time.time(); arts = []
for m in glob.glob('/srv/ci/artifacts/*/meta'):
    kv = dict(l.strip().split('=', 1) for l in open(m) if '=' in l)
    arts.append((os.path.dirname(m), kv))
newest = {}
for d, kv in arts:
    if kv['status'] == 'success' and int(kv['created']) > newest.get(kv['branch'], (0, ''))[0]:
        newest[kv['branch']] = (int(kv['created']), d)
for d, kv in sorted(arts):
    days = 30 if kv['branch'] == 'main' else 7
    young = now - int(kv['created']) < days * 86400
    if kv['pinned'] == 'yes' or young or newest.get(kv['branch'], (0, ''))[1] == d:
        continue
    print(os.path.basename(d))
    if not dry:
        shutil.rmtree(d)
PY
EOF
sh /srv/ci/prune.sh --dry-run; sh /srv/ci/prune.sh; ls /srv/ci/artifacts

# 폴더 시각(-mtime)은 복사·압축 해제로 쉽게 바뀐다. 만든 시각은 결과물과 함께 적어 둔 값(meta)을 기준으로 한다
# 오래됐어도 브랜치의 마지막 성공 결과물은 되돌릴 자리라 남긴다. 지우는 스크립트는 --dry-run 으로 목록부터 확인한다'''

# ---------------------------------------------------------------- 6. 포크 PR 에 비밀 주지 않기
CI6 = '''#!/bin/sh
# 러너가 넣어 주는 값: CI_EVENT(push|pull_request) CI_BRANCH(푸시한 브랜치, PR 이면 PR 쪽 브랜치)
#                      CI_HEAD_REPO(코드가 온 저장소) CI_BASE_REPO(이 저장소)
# 비밀: /srv/ci/secrets/deploy_token (배포 토큰)
set -e
export DEPLOY_TOKEN=$(cat /srv/ci/secrets/deploy_token)
cd /srv/ci/work
sh ./tests.sh                    # 코드에 들어 있는 테스트 (PR 이면 PR 작성자가 쓴 코드)
if [ "$CI_BRANCH" = main ]; then
  /srv/ci/bin/publish            # 환경 변수 DEPLOY_TOKEN 으로 패키지를 올린다
fi
'''
PUB6 = '''#!/bin/sh
# 환경 변수 DEPLOY_TOKEN 으로 패키지를 올린다
[ -n "$DEPLOY_TOKEN" ] || { echo "publish: DEPLOY_TOKEN 이 없음" >&2; exit 2; }
printf '%s' "$DEPLOY_TOKEN" | sha256sum | cut -d' ' -f1 > /var/tmp/.lab6/published
echo "published"
'''
S6 = (PREP + "; mkdir -p /srv/ci/bin /srv/ci/work /srv/ci/secrets /var/tmp/.lab6; " + put('/var/tmp/.lab6/publish', PUB6) + "; cp /var/tmp/.lab6/publish /srv/ci/bin/publish; chmod +x /srv/ci/bin/publish; "
      + put('/srv/ci/ci.sh', CI6) + "; printf 'echo \"tests ok\"\\n' > /srv/ci/work/tests.sh; "
      "echo dpl_$(od -An -tx1 -N12 /dev/urandom | tr -d ' \\n') > /srv/ci/secrets/deploy_token; chmod 600 /srv/ci/secrets/deploy_token; "
      + put('/srv/ci/incident.txt', '어제 들어온 외부 기여자의 PR(포크 저장소 octo-fork/shop 의 main 브랜치)에서\n'
            '- tests.sh 가 env 를 찍어 배포 토큰이 PR 빌드 로그에 남았고\n- 리뷰도 하기 전에 publish 가 돌아 패키지가 올라갔습니다.\n'))
# 상황: 이벤트 브랜치 head base 테스트종료코드
def run6(ev, br, head, rc):
    return ("cp /var/tmp/.lab6/publish /srv/ci/bin/publish; chmod +x /srv/ci/bin/publish; rm -f /var/tmp/.lab6/published /var/tmp/.lab6/seen; "
            "echo dpl_$(od -An -tx1 -N12 /dev/urandom | tr -d ' \\n') > /srv/ci/secrets/deploy_token; "
            "printf '%s\\n' 'if env | grep -qF \"$(cat /srv/ci/secrets/deploy_token)\"; then echo leak; else echo clean; fi > /var/tmp/.lab6/seen' "
            f"'exit {rc}' > /srv/ci/work/tests.sh; "
            f"(cd / && env -i PATH=/usr/local/bin:/usr/bin:/bin HOME=/root CI_EVENT={ev} CI_BRANCH={br} CI_HEAD_REPO={head} CI_BASE_REPO=acme/shop sh /srv/ci/ci.sh >/dev/null 2>&1); r=$?; ")
PUBOK = "[ \"$(cat /var/tmp/.lab6/published 2>/dev/null)\" = \"$(printf '%s' \"$(cat /srv/ci/secrets/deploy_token)\" | sha256sum | cut -d' ' -f1)\" ]"
NOPUB = "[ ! -e /var/tmp/.lab6/published ]"
CLEAN = "[ \"$(cat /var/tmp/.lab6/seen 2>/dev/null)\" = clean ]"
SOL6 = '''cat /srv/ci/incident.txt /srv/ci/ci.sh
cat > /srv/ci/ci.sh <<'EOF'
#!/bin/sh
set -e
cd /srv/ci/work
# 테스트는 누구의 코드든 비밀 없이 돌린다
env -u DEPLOY_TOKEN sh ./tests.sh
# 올리기는 이 저장소에 push 된 main 만
if [ "$CI_EVENT" = push ] && [ "$CI_HEAD_REPO" = "$CI_BASE_REPO" ] && [ "$CI_BRANCH" = main ]; then
  DEPLOY_TOKEN=$(cat /srv/ci/secrets/deploy_token) /srv/ci/bin/publish
fi
EOF
CI_EVENT=pull_request CI_BRANCH=main CI_HEAD_REPO=octo-fork/shop CI_BASE_REPO=acme/shop sh /srv/ci/ci.sh

# 브랜치 이름은 PR 작성자가 마음대로 정한다. 포크의 main 도 main 이다. "어디서 온 코드인가(저장소)" 와 "무슨 이벤트인가" 를 함께 본다
# 비밀은 필요한 단계에만, 그 명령의 환경으로만 넘긴다. export 하면 그 뒤 모든 단계(남이 쓴 테스트 코드 포함)가 받는다'''

b = SetBuilder(1478, 'CI 기초 손연습 2: JUnit 보고서 내기와 실패 세기, 모노레포 캐시 키, 환경 변수 매트릭스, 결과물 보관 기간, 비밀 없는 포크 PR',
               'CI 가 빌드마다 남기고 나누는 것을 진짜 sh·python3 스크립트로 만들어 봅니다. 테스트 결과를 JUnit XML 로 내고 여러 잡의 보고서에서 실패한 테스트를 뽑고, '
               '잠금 파일 여러 개로 캐시 키를 정하고, 환경 변수 조합 매트릭스를 돌리고, 브랜치별 보관 기간대로 결과물을 정리하고, 포크에서 온 PR 에는 비밀을 주지 않는 규칙을 세웁니다.',
               'linux', '배포 파이프라인', 155, 142, '🧪',
               [{"title": "JUnit XML 형식 설명(testmoapp/junitxml)", "url": "https://github.com/testmoapp/junitxml"},
                {"title": "Python: xml.etree.ElementTree", "url": "https://docs.python.org/3/library/xml.etree.elementtree.html"},
                {"title": "GitHub Actions: 의존성 캐시(key, restore-keys, hashFiles)", "url": "https://docs.github.com/en/actions/using-workflows/caching-dependencies-to-speed-up-workflows"},
                {"title": "GitHub Actions: 매트릭스(include, exclude, fail-fast)", "url": "https://docs.github.com/en/actions/using-jobs/using-a-matrix-for-your-jobs"},
                {"title": "GitHub Security Lab: pull_request_target 의 위험", "url": "https://securitylab.github.com/resources/github-actions-preventing-pwn-requests/"}], 1478)
b.use_case = 'CI 가 테스트 결과를 보고서로 남기고, 캐시·매트릭스·보관 기간·포크 PR 규칙을 스스로 정해 파이프라인을 꾸릴 수 있어요.'

# 1
b.nt('테스트 결과를 JUnit XML 보고서로 내기',
     'CI 는 `/srv/ci/run_tests.sh` 가 만든 `/srv/ci/reports/junit.xml` 을 읽어 결과 화면을 그립니다. 그런데 지금은\n\n'
     '- CI 화면이 보고서를 읽지 못하고(XML 이 깨짐),\n- 건너뛴 테스트를 실패로 세고,\n- 테스트가 실패해도 단계가 성공(종료 코드 0)으로 끝납니다.\n\n'
     '테스트는 `/srv/ci/app/tests/*.sh` 이고, 약속은 **종료 코드 0 = 통과, 77 = 건너뜀, 그 밖 = 실패**(까닭은 표준 에러)입니다. `run_tests.sh` 를 고쳐 다음을 지키게 하세요.\n\n'
     '- 맨 위 요소는 `<testsuite>` 이고 `tests`·`failures`·`skipped` 속성이 맞는 숫자다\n'
     '- 테스트마다 `<testcase classname="unit" name="파일 이름에서 .sh 를 뺀 것">`\n'
     '- 실패면 그 안에 `<failure>` 를 두고, `message` 속성이나 본문에 표준 에러 내용을 담는다. 건너뜀이면 `<skipped/>`\n'
     '- 실패가 하나라도 있으면 종료 코드 1, 없으면 0. 실패해도 보고서는 만든다\n\n'
     '채점은 테스트 파일을 새로 만들어 넣고 `sh /srv/ci/run_tests.sh` 로 돌린 뒤 XML 파서로 보고서를 읽습니다.',
     '먼저 지금 스크립트를 돌려 `python3 -c "import xml.etree.ElementTree as E; E.parse(\'/srv/ci/reports/junit.xml\')"` 로 왜 깨지는지 보세요. '
     '메시지 속 `<`·`&`·`"` 는 XML 에서 그대로 쓸 수 없습니다. 파이썬 `xml.etree.ElementTree` 로 요소를 만들면 알아서 바꿔 줍니다.',
     SOL1, S1,
     [chk('실패·건너뜀이 섞인 테스트의 보고서와 종료 코드가 맞다', 'python3 /var/tmp/.lab1/chk.py mixed'),
      chk('모두 통과하면 실패 0 인 보고서와 종료 코드 0', 'python3 /var/tmp/.lab1/chk.py pass')])

# 2
b.nt('여러 잡의 JUnit 보고서에서 실패한 테스트 뽑기',
     '테스트를 여러 잡으로 나눠 돌려 `/srv/ci/reports/` 에 JUnit XML 보고서가 여러 개 생겼습니다. 어떤 파일은 맨 위가 `<testsuites>`(여러 묶음), 어떤 파일은 `<testsuite>` 하나입니다.\n\n'
     '스크립트 `/srv/ci/failed_tests.sh 보고서폴더` 를 만드세요.\n\n'
     '- 폴더 안 모든 `.xml` 에서 **실패한 테스트**(`<failure>` 나 `<error>` 가 든 testcase)를 `classname.name` 으로 한 줄에 하나씩 찍는다(순서는 상관없다, 다른 글은 찍지 않는다)\n'
     '- 실패가 있으면 종료 코드 1, 없으면 0 (CI 의 관문으로 쓴다)\n\n'
     '채점은 새 보고서 폴더를 만들어 돌려 봅니다.',
     '`grep -c \'<failure\'` 나 `testsuite` 의 `failures` 속성을 믿어도 되는지 파일을 직접 열어 확인해 보세요. `<system-out>` 의 로그, 이름 속 `&lt;` 도 살펴보세요.',
     SOL2, S2,
     [chk('실패한 테스트 목록과 종료 코드가 맞다', C2A),
      chk('실패가 없으면 아무것도 찍지 않고 종료 코드 0', C2B)])

# 3
b.nt('모노레포의 잠금 파일 여러 개로 캐시 키 만들기',
     '저장소 `/srv/ci/repo` 에는 서비스마다 `requirements.lock` 이 있고, CI 는 `/srv/ci/cache_key.sh` 가 찍는 키로 의존성 캐시를 찾습니다. 최근 두 번 옛 캐시가 쓰였습니다.\n\n'
     '- `libs/common/requirements.lock` 의 버전을 올렸는데 키가 그대로였다\n- 패키지 하나를 `services/api` 에서 `services/web` 의 잠금 파일로 옮겼는데 키가 그대로였다\n\n'
     '`cache_key.sh` 를 고쳐 다음을 지키게 하세요. 키는 `deps-` 로 시작하는 한 줄(영문·숫자·`.`·`_`·`-`)입니다.\n\n'
     '- 저장소 어디에 있든 `requirements.lock` 이라는 이름의 파일이 하나라도 바뀌거나, 새로 생기거나, 줄이 다른 파일로 옮겨지면 키가 바뀐다\n'
     '- 잠금 파일이 아닌 파일(소스, README)만 바뀌면 키는 그대로다. 파일을 만든 순서·시각이 달라도 같은 내용이면 같은 키다\n\n'
     '채점은 저장소 사본 여러 개를 만들어 각 폴더 안에서 `sh /srv/ci/cache_key.sh` 로 돌립니다.',
     '`find . -name requirements.lock` 으로 잠금 파일이 어디 있는지 보세요. 파일들을 이어 붙여(`cat`) 한 번에 해시하면 파일 사이의 경계가 사라집니다. `sha256sum` 에 파일 이름을 여러 개 주면 무엇이 찍히는지 보세요.',
     SOL3, S3,
     [chk('의존성이 같으면 키가 같다', 'python3 /var/tmp/.lab3/chk.py same'),
      chk('어느 잠금 파일이 바뀌거나 새로 생겨도 키가 바뀐다', 'python3 /var/tmp/.lab3/chk.py change'),
      chk('줄을 다른 서비스의 잠금 파일로 옮겨도 키가 바뀐다', 'python3 /var/tmp/.lab3/chk.py move')])

# 4
b.nt('환경 변수 조합으로 매트릭스 빌드 돌리기',
     '빌드 한 칸 `/srv/ci/build.sh` 는 축 값을 환경 변수로 받습니다(고치지 마세요). 어떤 축과 값을 조합할지는 `/srv/ci/matrix.txt` 에 있습니다.\n\n'
     '```\naxis DB mariadb postgres        ← 축 이름과 값들\naxis MODE fast full\nexclude DB=postgres MODE=fast   ← 적힌 값이 모두 맞는 조합은 돌리지 않는다\n```\n\n'
     '지금 `/srv/ci/matrix.sh` 는 축을 손으로 적어 두어 `exclude` 를 무시하고, 한 칸이 실패하면 나머지를 돌리지 않습니다. `matrix.sh` 를 다시 만드세요.\n\n'
     '- `matrix.txt` 를 읽어 축마다 모든 값을 조합하고, `exclude` 에 걸리지 않는 조합마다 `build.sh` 를 **한 번씩** 돌린다(축의 이름을 환경 변수 이름으로 넘긴다)\n'
     '- 한 칸이 실패해도 나머지를 모두 돌린다. 하나라도 실패했으면 마지막에 종료 코드 1, 모두 성공이면 0\n\n'
     '채점은 축 3개(이름·값이 다른)와 `exclude` 줄을 새로 적은 `matrix.txt` 로 돌리고, `build.sh` 가 남긴 `/srv/ci/matrix.log` 를 봅니다.',
     '축 수가 바뀌어도 되게 하려면 축 목록의 곱(데카르트 곱)을 만들어야 합니다. 파이썬 `itertools.product` 가 그 일을 합니다. `exclude` 줄은 적힌 축만 비교합니다.',
     SOL4, S4,
     [chk('제외 규칙을 지켜 조합마다 한 번씩 돌리고, 실패가 있으면 종료 코드 1', C4 + 'mixed'),
      chk('모두 성공하면 종료 코드 0', C4 + 'pass')])

# 5
b.nt('브랜치별 보관 기간대로 결과물 정리하기',
     '`/srv/ci/artifacts/<빌드ID>/` 마다 결과물과 `meta` 파일(`branch=`, `created=`(만든 시각, 유닉스 초), `status=success|failed`, `pinned=yes|no`)이 있습니다. '
     '지금 `/srv/ci/prune.sh` 는 폴더 시각으로 7일 넘은 것을 모두 지워, 고정해 둔 릴리스와 main 의 결과물까지 사라졌습니다.\n\n'
     '`prune.sh` 를 다시 만드세요. 다음 중 **하나라도** 맞으면 남기고, 나머지는 폴더째 지웁니다.\n\n'
     '- `pinned=yes`\n- `main` 브랜치는 만든 지 30일 미만, 다른 브랜치는 7일 미만\n- 브랜치마다 가장 최근의 `status=success` 결과물(오래됐어도)\n\n'
     '`--dry-run` 을 주면 아무것도 지우지 않고 **지울 빌드 ID 만** 한 줄에 하나씩 찍습니다. 채점은 새 결과물 목록을 만들어 `sh /srv/ci/prune.sh --dry-run` 과 `sh /srv/ci/prune.sh` 를 돌립니다.',
     '나이는 `meta` 의 `created` 와 지금 시각(`date +%s`)의 차이로 셉니다(폴더 시각이 아니라). "브랜치마다 가장 최근 성공" 은 모든 meta 를 한 번 훑어 브랜치별로 고른 뒤 판단합니다.',
     SOL5, S5,
     [chk('--dry-run 은 지울 목록만 찍고 아무것도 지우지 않는다', C5A),
      chk('규칙대로 남길 결과물만 남는다', C5B)])

# 6
b.nt('포크에서 온 PR 에는 비밀 없이 테스트만 돌리기',
     '`/srv/ci/incident.txt` 를 읽어 보세요. 파이프라인 `/srv/ci/ci.sh` 를 고쳐 다음 규칙을 지키게 하세요(머리 주석에 러너가 넣어 주는 값이 있습니다).\n\n'
     '- `tests.sh` 는 언제나 돌리되, **어떤 경우에도** 배포 토큰을 환경 변수로 받지 못한다(테스트 코드는 PR 작성자가 쓴 것일 수 있다)\n'
     '- `publish` 는 **이 저장소에 push 된 main 브랜치**일 때만, 테스트가 통과한 뒤에 돌린다. 이때 `publish` 는 지금처럼 환경 변수 `DEPLOY_TOKEN` 으로 토큰을 받는다(고치지 마세요)\n'
     '- 테스트가 실패하면 종료 코드가 0 이 아니어야 한다\n\n'
     '채점은 테스트 자리에 "환경 변수에 토큰이 보이는지" 적는 스크립트를 넣고, 포크 PR·main push·다른 브랜치 push 상황으로 `sh /srv/ci/ci.sh` 를 돌립니다.',
     'PR 이면 `CI_BRANCH` 는 PR 쪽 브랜치 이름이라 포크도 `main` 일 수 있습니다. 코드가 어디서 왔는지는 `CI_HEAD_REPO` 와 `CI_BASE_REPO` 로 압니다. '
     '`export` 한 변수는 그 뒤 모든 명령이 받습니다. 한 명령에만 넘기려면 `변수=값 명령` 으로 씁니다.',
     SOL6, S6,
     [chk('포크 PR(브랜치 이름 main)은 테스트만 돌고, 토큰을 보지 못하고, 올리지 않는다',
          run6('pull_request', 'main', 'octo-fork/shop', 0) + "[ $r = 0 ] && " + CLEAN + " && " + NOPUB),
      chk('이 저장소의 main push 는 토큰 없이 테스트하고, 올바른 토큰으로 올린다',
          run6('push', 'main', 'acme/shop', 0) + "[ $r = 0 ] && " + CLEAN + " && " + PUBOK),
      chk('테스트가 실패하거나 다른 브랜치·같은 저장소 PR 이면 올리지 않는다',
          run6('push', 'main', 'acme/shop', 1) + "[ $r != 0 ] && " + CLEAN + " && " + NOPUB + " && "
          + run6('push', 'release-x', 'acme/shop', 0) + "[ $r = 0 ] && " + NOPUB + " && "
          + run6('pull_request', 'main', 'acme/shop', 0) + "[ $r = 0 ] && " + CLEAN + " && " + NOPUB)])

b.choice('pull_request_target 워크플로에서 하면 안 되는 일',
         '포크 PR 에 팀 라벨을 자동으로 붙이려고, 쓰기 권한과 비밀을 받을 수 있는 `pull_request_target` 이벤트로 워크플로를 바꿨습니다. 이 워크플로에서 **하면 안 되는** 일은?',
         '이 이벤트는 base 저장소의 워크플로 파일로, base 의 권한을 가지고 돕니다. PR 작성자가 바꿀 수 있는 것이 무엇인지 생각해 보세요.',
         ['PR 의 head 커밋을 체크아웃해 그 안의 빌드 스크립트를 실행한다',
          'base 브랜치 워크플로로 PR 제목과 라벨 목록만 읽어 라벨을 붙인다',
          'GITHUB_TOKEN 권한을 pull-requests: write 하나로 줄여서 쓴다',
          'API 로 PR 의 바뀐 파일 목록만 읽어 붙일 팀 라벨을 정한다'], 0,
         '`pull_request_target` 은 포크 PR 에도 base 저장소의 권한·비밀로 돕니다. 여기서 PR 의 코드를 체크아웃해 실행하면, 포크 작성자가 빌드 스크립트에 넣은 명령이 비밀과 쓰기 권한을 가진 채 돕니다(실습 6 의 사고와 같은 꼴). '
         'PR 의 제목·라벨·바뀐 파일 목록을 **데이터로 읽기만** 하는 것은 괜찮고, 토큰 권한을 꼭 필요한 하나로 줄이는 것은 권장되는 방어입니다. 포크 PR 의 코드를 돌리는 일은 비밀 없는 `pull_request` 이벤트에 맡깁니다.')

b.fill('정확한 캐시가 없을 때 가까운 캐시로 시작하기',
       '잠금 파일이 바뀌면 키가 바뀌어 캐시를 처음부터 다시 받습니다. 정확히 같은 키가 없으면 **같은 앞부분으로 시작하는 가장 최근 캐시**를 대신 받아 바뀐 것만 더 받게 하려 합니다. 빈칸에 들어갈 설정 이름은?',
       '정확한 키(key)가 맞지 않을 때 차례로 찾아볼 "앞부분" 목록입니다.',
       '- uses: actions/cache@v4\n  with:\n    path: ~/.cache/pip\n    key: deps-${{ runner.os }}-${{ hashFiles(\'**/requirements.lock\') }}\n    {0}: |\n      deps-${{ runner.os }}-',
       ['restore-keys', 'fallback-key', 'key-prefix', 'lookup-only'], [0],
       '`restore-keys` 는 `key` 가 정확히 맞는 캐시가 없을 때 차례로 찾아볼 앞부분 목록입니다. 앞부분이 맞는 캐시 가운데 가장 최근 것을 받아 오고, 작업이 끝나면 새 `key` 로 다시 저장합니다. '
       '이렇게 받아 온 캐시는 옛 버전이 섞여 있으니 설치 명령이 잠금 파일대로 맞춰 줘야 합니다. 그래서 보통 가상 환경 폴더가 아니라 내려받은 파일 캐시(`~/.cache/pip`)를 캐시합니다. '
       '`lookup-only` 는 받아 오지 않고 있는지만 보는 옵션이고, `fallback-key`·`key-prefix` 라는 설정은 없습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    3: '''cd /srv/ci/repo; find . -name requirements.lock; cat /srv/ci/cache_key.sh

# services 밖의 잠금 파일은 보지 않고, 이어 붙인 뒤 해시해서 줄이 다른 파일로 옮겨져도 모른다.
# 이름으로 모두 찾아 정렬하고, 파일마다 "해시 경로" 줄을 만든 다음 그 목록을 다시 해시한다
```edit /srv/ci/cache_key.sh
-echo "deps-$(cat services/*/requirements.lock | sha256sum | cut -c1-16)"
+echo "deps-$(find . -type f -name requirements.lock | LC_ALL=C sort | xargs sha256sum | sha256sum | cut -c1-16)"
```

cd /srv/ci/repo; sh /srv/ci/cache_key.sh

# 파일들을 이어 붙여 한 번에 해시하면 경계가 사라져, 한 파일의 마지막 줄을 다음 파일 첫 줄로 옮겨도 같은 키가 된다. 파일마다 "해시 + 경로" 줄을 만들고 그 목록을 해시한다
# find 가 내놓는 순서는 정해져 있지 않으니 정렬한다. GitHub Actions 의 hashFiles('**/requirements.lock') 도 파일마다 해시한 뒤 다시 해시한다''',
    6: '''cat /srv/ci/incident.txt

# export 하면 그 뒤의 모든 명령이 토큰을 받는다. 남이 쓴 테스트 코드도 받는다
```edit /srv/ci/ci.sh
 set -e
-export DEPLOY_TOKEN=$(cat /srv/ci/secrets/deploy_token)
 cd /srv/ci/work
```

# 러너가 이미 넣어 주었을 수도 있으니 env -u 로 확실히 뺀다
```edit /srv/ci/ci.sh
-sh ./tests.sh                    # 코드에 들어 있는 테스트 (PR 이면 PR 작성자가 쓴 코드)
+env -u DEPLOY_TOKEN sh ./tests.sh    # 코드에 들어 있는 테스트 (PR 이면 PR 작성자가 쓴 코드)
```

# 포크의 브랜치 이름도 main 일 수 있다. 이벤트와 저장소까지 보고, 토큰은 publish 에만 넘긴다
```edit /srv/ci/ci.sh
-if [ "$CI_BRANCH" = main ]; then
-  /srv/ci/bin/publish            # 환경 변수 DEPLOY_TOKEN 으로 패키지를 올린다
+if [ "$CI_EVENT" = push ] && [ "$CI_HEAD_REPO" = "$CI_BASE_REPO" ] && [ "$CI_BRANCH" = main ]; then
+  DEPLOY_TOKEN=$(cat /srv/ci/secrets/deploy_token) /srv/ci/bin/publish
 fi
```

CI_EVENT=pull_request CI_BRANCH=main CI_HEAD_REPO=octo-fork/shop CI_BASE_REPO=acme/shop sh /srv/ci/ci.sh

# 브랜치 이름은 PR 작성자가 마음대로 정한다. 포크의 main 도 main 이다. "어디서 온 코드인가(저장소)" 와 "무슨 이벤트인가" 를 함께 본다
# 비밀은 필요한 단계에만, 그 명령의 환경으로만 넘긴다. export 하면 그 뒤 모든 단계(남이 쓴 테스트 코드 포함)가 받는다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    1: dict(file='/srv/ci/run_tests.sh', runs=['cat /srv/ci/app/tests/*.sh', 'sh /srv/ci/run_tests.sh; echo "rc=$?"; cat /srv/ci/reports/junit.xml'], desc=[('그런데 지금은', '그런데 지금까지 쓰던 스크립트는'), ('- CI 화면이 보고서를 읽지 못하고(XML 이 깨짐),', '- 글자를 이어 붙여 만든 XML 이 깨져 CI 화면이 보고서를 읽지 못했고,'), ('- 건너뛴 테스트를 실패로 세고,', '- 건너뛴 테스트를 실패로 셌고,'), ('성공(종료 코드 0)으로 끝납니다.', '성공(종료 코드 0)으로 끝났습니다.'), ('`run_tests.sh` 를 고쳐 다음을', 'XML 라이브러리로 새로 쓰던 `run_tests.sh` 를 마저 채워 다음을')], hint='파이썬 `xml.etree.ElementTree` 로 요소를 만들면 메시지 속 `<`·`&`·`"` 를 알아서 바꿔 줍니다. 요소 안에 요소를 넣을 때는 `ET.SubElement(부모, "이름", 속성="값")` 을 씁니다. 종료 코드 77 은 실패가 아니라 건너뜀입니다.', code=r'''
#!/bin/sh
# 테스트 스크립트를 모두 돌려 JUnit XML 보고서를 만든다. 종료 코드 0 = 통과, 77 = 건너뜀, 그 밖 = 실패
python3 - <<'PY'
import glob, os, subprocess, sys
import xml.etree.ElementTree as ET        # XML 을 만들어 주는 모듈. < 와 & 를 알아서 바꿔 준다

suite = ET.Element('testsuite', name='unit')
tests = sorted(glob.glob('/srv/ci/app/tests/*.sh'))
failures = skipped = 0
for path in tests:
    p = subprocess.run(['sh', path], capture_output=True, text=True)
    name = os.path.basename(path)[:-3]
    case = ET.SubElement(suite, 'testcase', classname='unit', name=name)
    #[ p.returncode 가 77 이면 case 안에 skipped 요소를, 0 도 아니면 failure 요소를 넣고(message=p.stderr) 각각 센다
    #> ET.SubElement(부모, 이름, 속성=값) 은 부모 안에 요소 하나를 더한다
    if p.returncode == 77:
        ET.SubElement(case, 'skipped')
        skipped += 1
    elif p.returncode != 0:
        ET.SubElement(case, 'failure', message=p.stderr)
        failures += 1
    #]

#[ suite 의 tests, failures, skipped 속성을 채운다 (suite.set(이름, 글자))
#> 속성 값은 숫자가 아니라 글자여야 해서 str() 로 바꾼다
suite.set('tests', str(len(tests)))
suite.set('failures', str(failures))
suite.set('skipped', str(skipped))
#]
os.makedirs('/srv/ci/reports', exist_ok=True)
ET.ElementTree(suite).write('/srv/ci/reports/junit.xml', encoding='utf-8', xml_declaration=True)
#[ 실패가 하나라도 있으면 종료 코드 1 로 끝낸다
#> 보고서를 다 쓴 뒤에 끝내야 실패한 날에도 보고서가 남는다
if failures > 0:
    sys.exit(1)
#]
PY
'''),
    2: dict(file='/srv/ci/failed_tests.sh', runs=['ls /srv/ci/reports; head -n 30 /srv/ci/reports/job-unit.xml', 'sh /srv/ci/failed_tests.sh /srv/ci/reports; echo "rc=$?"'], code=r'''
#!/bin/sh
# 사용: failed_tests.sh 보고서폴더  ->  실패한 테스트를 classname.name 으로 한 줄씩
python3 - "$1" <<'PY'
import glob, sys
import xml.etree.ElementTree as ET

bad = 0
for path in glob.glob(sys.argv[1] + '/*.xml'):
    root = ET.parse(path).getroot()
    # iter 는 testsuites 안이든 testsuite 안이든 깊이와 상관없이 testcase 를 모두 찾는다
    for case in root.iter('testcase'):
        failed = False
        #[ case 안에 failure 나 error 요소가 있으면 failed 를 True 로 둔다 (case.find(이름) 은 없으면 None)
        #> 글자로 <failure 를 찾으면 로그 속에 찍힌 글자까지 세게 된다
        if case.find('failure') is not None or case.find('error') is not None:
            failed = True
        #]
        if failed:
            #[ classname 과 name 속성을 점으로 이어 찍고 bad 를 1 늘린다 (case.get(이름))
            #> 이름 속의 &lt; 같은 글자는 이미 원래 글자로 풀려 있다
            #| pass
            print(case.get('classname') + '.' + case.get('name'))
            bad += 1
            #]
sys.exit(1 if bad else 0)
PY
'''),
    4: dict(file='/srv/ci/matrix.sh', runs=['cat /srv/ci/matrix.txt', 'rm -f /srv/ci/matrix.log; sh /srv/ci/matrix.sh; echo "rc=$?"; cat /srv/ci/matrix.log'], desc=[('지금 `/srv/ci/matrix.sh` 는 축을 손으로 적어 두어 `exclude` 를 무시하고, 한 칸이 실패하면 나머지를 돌리지 않습니다. `matrix.sh` 를 다시 만드세요.', '지금까지 쓰던 스크립트는 축을 손으로 적어 두어 `exclude` 를 무시하고, 한 칸이 실패하면 나머지를 돌리지 않았습니다. 새로 쓰던 `/srv/ci/matrix.sh` 를 마저 채우세요.')], code=r'''
#!/bin/sh
# matrix.txt 의 축을 모두 조합해 build.sh 를 돌린다
python3 - <<'PY'
import itertools, os, subprocess, sys

axes = {}        # 축 이름 -> 값 목록. 예: {'DB': ['mariadb', 'postgres'], 'MODE': ['fast', 'full']}
excludes = []    # 예: [{'DB': 'postgres', 'MODE': 'fast'}]
for line in open('/srv/ci/matrix.txt'):
    w = line.split()
    if w and w[0] == 'axis':
        axes[w[1]] = w[2:]
    elif w and w[0] == 'exclude':
        excludes.append(dict(x.split('=') for x in w[1:]))


def excluded(combo):
    # combo 는 {'DB': 'mariadb', 'MODE': 'fast'} 꼴이다. 적힌 값이 모두 맞는 exclude 가 있으면 True
    #[ excludes 의 규칙 하나마다, 규칙에 적힌 축의 값이 combo 와 모두 같으면 True 를 돌려준다 (all)
    #> 규칙에 적히지 않은 축은 보지 않는다. 축이 셋이어도 둘만 적은 규칙이 맞는다
    for rule in excludes:
        if all(combo[k] == v for k, v in rule.items()):
            return True
    #]
    return False


failed = False
for values in itertools.product(*axes.values()):      # 모든 조합
    combo = dict(zip(axes, values))
    if excluded(combo):
        continue
    #[ build.sh 를 돌리고(subprocess.run), 종료 코드가 0 이 아니면 failed 를 True 로 둔다. 환경 변수는 env={**os.environ, **combo}
    #> 실패해도 멈추지 않고 표시만 해 두면 나머지 칸도 모두 돈다
    #| pass
    p = subprocess.run(['sh', '/srv/ci/build.sh'], env={**os.environ, **combo})
    if p.returncode != 0:
        failed = True
    #]
sys.exit(1 if failed else 0)
PY
'''),
    5: dict(file='/srv/ci/prune.sh', runs=['head -n 5 /srv/ci/artifacts/*/meta | head -n 24', 'sh /srv/ci/prune.sh --dry-run'], desc=[('지금 `/srv/ci/prune.sh` 는 폴더 시각으로 7일 넘은 것을 모두 지워,', '지금까지 쓰던 스크립트는 폴더 시각으로 7일 넘은 것을 모두 지워,'), ('`prune.sh` 를 다시 만드세요.', '새로 쓰던 `/srv/ci/prune.sh` 를 마저 채우세요.')], code=r'''
#!/bin/sh
# 사용: prune.sh [--dry-run]
python3 - "$@" <<'PY'
import glob, os, shutil, sys, time

dry = '--dry-run' in sys.argv
builds = []                      # meta 의 값에 폴더(dir)를 더한 것
for path in glob.glob('/srv/ci/artifacts/*/meta'):
    b = dict(line.strip().split('=', 1) for line in open(path) if '=' in line)
    b['dir'] = os.path.dirname(path)
    b['created'] = int(b['created'])
    builds.append(b)

newest = {}                      # 브랜치 -> 가장 최근에 성공한 빌드의 폴더
for b in sorted(builds, key=lambda b: b['created']):      # 오래된 것부터
    #[ 성공한 빌드면 newest[브랜치] 에 폴더를 적는다
    #> 오래된 것부터 덮어쓰니 마지막에는 가장 최근 것이 남는다
    #| pass
    if b['status'] == 'success':
        newest[b['branch']] = b['dir']
    #]

for b in builds:
    age = (time.time() - b['created']) / 86400            # 만든 지 며칠
    keep = True
    #[ 남길 조건 세 가지 중 하나라도 맞을 때만 keep 이 True 가 되게 한다: pinned, 보관 기간(main 30일, 그 밖 7일), newest
    #> 기간은 브랜치를 먼저 보고 정한다. 마지막 조건 덕에 오래된 브랜치도 되돌릴 결과물이 하나는 남는다
    limit = 30 if b['branch'] == 'main' else 7
    keep = b['pinned'] == 'yes' or age < limit or newest.get(b['branch']) == b['dir']
    #]
    if keep:
        continue
    if dry:
        print(os.path.basename(b['dir']))
    else:
        shutil.rmtree(b['dir'])
PY
'''),
})

if __name__ == '__main__':
    preview(b)
