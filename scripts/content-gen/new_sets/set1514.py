import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1514: 배포 파이프라인 단원 155(CI/CD 기초) 실습 4 — 세트 1494 뒤에 둔다. 실습 5개 + 객관식 1 + 빈칸 1 (실습 71%).
# 근거: 2026-12-22 6차 보강. 단원 155 는 실습 비율 약 43%(64·82 퀴즈 세트가 크다). 실습은 93·1220·1223·1367·1459·1478·1494 다.
# 샌드박스 linux(etude-linux: sh=dash, git 2.34, GNU tar, python3 3.10). 러너·승인·단계 출력은 세트 안의 작은 셸·파이썬 흉내로 둔다.
# 비교한 세트: 1220(바뀐 서비스만 빌드·병렬 wait·커밋 해시 결과물·Jenkins post·credentials·when·얕은 복제),
#   1459(pre-commit·병합 결과 테스트·시간 제한 러너·결과물 이름과 덮어쓰기 금지·태그 검사), 1478(JUnit·캐시 키·매트릭스·보관 기간·포크 PR),
#   1494(재현 가능한 묶음·내용 해시 증분·needs 그래프·시간으로 테스트 나누기·커밋 메시지로 버전), 1221:4·100:9·123:8·677:2(flock — 브리프 후보였지만 이미 많아 뺐다),
#   1479:5(배포 기록의 체크섬으로 롤백), 1224(서명·체크섬 목록), 1041:6(승격 때 다시 빌드하지 않는 이유 퀴즈), 1360:2(계층별 재시도 곱)·1112(재시도 백오프).
#   1459:4 와의 차이: 1459:4 는 결과물 이름 규칙과 덮어쓰기 금지. 이 세트 1번은 단계마다 새 작업 폴더에서 도는 파이프라인이 "공용 latest" 로 산출물을 넘겨
#   다른 실행의 것을 배포하고 깨진 파일을 못 알아보는 문제 — 실행 번호로 넘기고 받는 쪽이 체크섬을 확인한다.
# 새 각도(겹치지 않게): 단계 사이 산출물 넘기기(실행 번호·SHA256SUMS), 불안정 테스트 재시도와 격리 목록(통과한 테스트는 한 번만, 두 번 실패만 빌드 실패),
#   환경별 설정 합치기(깊은 병합·null 로 지우기·오타 키 거부), 수동 승인 게이트(승인자 목록·작성자 자기 승인 제외·거절·시간 제한),
#   단계 출력 넘기기(GITHUB_OUTPUT 꼴의 여러 줄 값과 구분자). 객관식은 배포 작업의 동시 실행 취소, 빈칸은 실패한 테스트만 다시 돌리는 pytest 옵션.
# 채점은 채점용 파일을 /var/tmp/.lab* 에 두고 새 입력을 만들어 학습자 스크립트를 돌린다(위협 모델: 학습자는 root, 신뢰).


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


PREP = "umask 022; rm -rf /srv/ci /srv/deploy /var/tmp/.lab*; mkdir -p /srv/ci"
GITENV = "export GIT_AUTHOR_NAME=ci GIT_AUTHOR_EMAIL=ci@example.com GIT_COMMITTER_NAME=ci GIT_COMMITTER_EMAIL=ci@example.com; "

# ---------------------------------------------------------------- 1. 단계 사이 산출물 넘기기
RUN1 = '''#!/bin/sh
# 사용: run.sh <실행번호> <단계>   예) run.sh 812 build
# 단계(build·deploy) 스크립트를 새 작업 폴더에서 돌린다. 단계마다 다른 러너에서 돌 수 있어서 앞 단계의 작업 폴더는 남지 않는다.
# 작업 폴더에는 그 실행의 소스(/srv/ci/src)가 복사돼 있고, 환경 변수 RUN_ID(실행 번호)와 ARTIFACTS(산출물 저장소 경로)를 준다.
export RUN_ID=$1 ARTIFACTS=/srv/ci/artifacts
W=$(mktemp -d /srv/ci/work.XXXXXX)
cp -r /srv/ci/src/. "$W"/
cd "$W" || exit 1
rc=0; sh /srv/ci/stages/$2.sh || rc=$?
cd /; rm -rf "$W"
exit $rc
'''
BUILD1 = '''#!/bin/sh
# build 단계: 소스를 묶어 dist/app.tar.gz 를 만들고 산출물 저장소에 올린다
set -e
mkdir -p dist
printf 'run=%s\\n' "$RUN_ID" > BUILD_INFO
tar -czf dist/app.tar.gz --exclude=./dist .
mkdir -p "$ARTIFACTS/latest"
cp dist/app.tar.gz "$ARTIFACTS/latest/app.tar.gz"
echo "built run $RUN_ID"
'''
DEPLOY1 = '''#!/bin/sh
# deploy 단계: build 단계가 올린 산출물을 받아 /srv/deploy/current 에 푼다
set -e
cp "$ARTIFACTS/latest/app.tar.gz" .
rm -rf /srv/deploy/next; mkdir -p /srv/deploy/next
tar -xzf app.tar.gz -C /srv/deploy/next
rm -rf /srv/deploy/current; mv /srv/deploy/next /srv/deploy/current
echo "deployed run $RUN_ID"
'''
S1 = (PREP + "; mkdir -p /srv/ci/stages /srv/ci/src /srv/ci/artifacts /srv/deploy; "
      + put('/srv/ci/run.sh', RUN1) + "; " + put('/srv/ci/stages/build.sh', BUILD1) + "; " + put('/srv/ci/stages/deploy.sh', DEPLOY1) + "; chmod +x /srv/ci/run.sh; "
      "printf '<h1>shop</h1>\\n' > /srv/ci/src/index.html; echo 3.1.0 > /srv/ci/src/VERSION; "
      "sh /srv/ci/run.sh 810 build >/dev/null; sh /srv/ci/run.sh 810 deploy >/dev/null; "
      + put('/srv/ci/incident.txt', '어제 일:\n'
            '- 파이프라인 811(3.2.0)과 812(3.1.1 핫픽스)가 거의 함께 돌았고, 811 의 deploy 단계가 812 의 산출물을 배포했습니다.\n'
            '- 그 전 주에는 저장소 디스크 오류로 산출물 파일이 깨졌는데 deploy 단계가 그대로 풀어 반쪽 배포가 됐습니다.\n'))
SRC1 = "cp /srv/ci/src/VERSION /var/tmp/.lab1v 2>/dev/null; "
RESTORE1 = "cp /var/tmp/.lab1v /srv/ci/src/VERSION; "
C1A = ("[ -f /srv/ci/src/VERSION ] && " + SRC1 + "a=a$$; b=b$$; ok=1; echo 9.$a > /srv/ci/src/VERSION; sh /srv/ci/run.sh $a build >/dev/null 2>&1 || ok=0; "
       "echo 9.$b > /srv/ci/src/VERSION; sh /srv/ci/run.sh $b build >/dev/null 2>&1 || ok=0; " + RESTORE1 +
       "sh /srv/ci/run.sh $a deploy >/dev/null 2>&1 || ok=0; v1=$(cat /srv/deploy/current/VERSION 2>/dev/null); r1=$(cat /srv/deploy/current/BUILD_INFO 2>/dev/null); "
       "sh /srv/ci/run.sh $b deploy >/dev/null 2>&1 || ok=0; v2=$(cat /srv/deploy/current/VERSION 2>/dev/null); "
       "[ $ok = 1 ] && [ \"$v1\" = 9.$a ] && [ \"$r1\" = \"run=$a\" ] && [ \"$v2\" = 9.$b ] && [ -s /srv/ci/artifacts/$a/SHA256SUMS ] && (cd /srv/ci/artifacts/$a && sha256sum -c --quiet SHA256SUMS >/dev/null)")
C1B = ("[ -f /srv/ci/src/VERSION ] && " + SRC1 + "c=c$$; echo 8.$c > /srv/ci/src/VERSION; sh /srv/ci/run.sh $c build >/dev/null 2>&1; " + RESTORE1 +
       "[ -s /srv/ci/artifacts/$c/SHA256SUMS ] || exit 1; before=$(cat /srv/deploy/current/VERSION 2>/dev/null); "
       "t=/var/tmp/.lab1t$$; rm -rf $t; mkdir -p $t; echo 7.bad$c > $t/VERSION; printf 'run=%s\\n' $c > $t/BUILD_INFO; "
       "for f in /srv/ci/artifacts/$c/*; do [ \"$(basename $f)\" = SHA256SUMS ] || tar -czf $f -C $t .; done; rm -rf $t; "
       "! sh /srv/ci/run.sh $c deploy >/dev/null 2>&1 && [ \"$(cat /srv/deploy/current/VERSION 2>/dev/null)\" = \"$before\" ] && "
       "! sh /srv/ci/run.sh never$$ deploy >/dev/null 2>&1 && [ \"$(cat /srv/deploy/current/VERSION 2>/dev/null)\" = \"$before\" ] && [ -n \"$before\" ]")
SOL1 = '''cat /srv/ci/incident.txt /srv/ci/run.sh /srv/ci/stages/*.sh
cat > /srv/ci/stages/build.sh <<'EOF'
#!/bin/sh
# build 단계: 산출물을 이 실행 번호의 폴더에 올리고 체크섬 목록을 함께 남긴다
set -e
mkdir -p dist
printf 'run=%s\\n' "$RUN_ID" > BUILD_INFO
tar -czf dist/app.tar.gz --exclude=./dist .
D="$ARTIFACTS/$RUN_ID"
mkdir -p "$D"
cp dist/app.tar.gz "$D/"
(cd "$D" && sha256sum app.tar.gz > SHA256SUMS)
echo "built run $RUN_ID"
EOF
cat > /srv/ci/stages/deploy.sh <<'EOF'
#!/bin/sh
# deploy 단계: 같은 실행 번호의 산출물만 받고, 체크섬이 맞을 때만 푼다
set -e
D="$ARTIFACTS/$RUN_ID"
[ -s "$D/SHA256SUMS" ] || { echo "실행 $RUN_ID 의 산출물이 없음" >&2; exit 1; }
cp "$D"/* .
sha256sum -c --quiet SHA256SUMS || { echo "체크섬이 다름" >&2; exit 1; }
rm -rf /srv/deploy/next; mkdir -p /srv/deploy/next
tar -xzf app.tar.gz -C /srv/deploy/next
rm -rf /srv/deploy/current; mv /srv/deploy/next /srv/deploy/current
echo "deployed run $RUN_ID"
EOF
sh /srv/ci/run.sh 900 build && sh /srv/ci/run.sh 900 deploy && cat /srv/deploy/current/BUILD_INFO

# "latest" 같은 공용 이름은 동시에 도는 다른 실행이 덮어쓴다. 산출물은 실행 번호(또는 커밋)로 나눠 올리고 받는 쪽도 그 번호로 찾는다
# 받는 단계가 체크섬을 확인해야 전송·저장 중에 깨진 파일을 풀기 전에 멈춘다. 목록은 올리는 단계가 만들 때 함께 남긴다'''

# ---------------------------------------------------------------- 2. 불안정 테스트 재시도와 격리
RUNT2 = '''#!/bin/sh
# 사용: run-tests.sh 테스트폴더 보고폴더
# 테스트 폴더의 test_*.sh 를 하나씩 `sh 파일` 로 돌린다(종료 코드 0 이면 통과). 하나라도 실패하면 1 로 끝난다.
T=$1; R=$2
mkdir -p "$R"; : > "$R/failed.txt"
rc=0
for t in "$T"/test_*.sh; do
  n=$(basename "$t" .sh)
  if sh "$t" >/dev/null 2>&1; then echo "ok   $n"; else echo "FAIL $n"; echo "$n" >> "$R/failed.txt"; rc=1; fi
done
exit $rc
'''
# 채점용 테스트 묶음을 만든다: mk.py 폴더 깨진테스트를넣을지(1/0)
MK2 = r'''import os, sys
d, broken = sys.argv[1], sys.argv[2] == '1'
os.makedirs(d, exist_ok=True)
def t(name, body):
    open(os.path.join(d, name + '.sh'), 'w').write('#!/bin/sh\necho run >> %s/%s.runs\n%s\n' % (d, name, body))
t('test_login', 'exit 0')
t('test_cart', 'exit 0')
# 처음 한 번은 실패하고 그다음부터 통과한다
t('test_search', 'n=$(cat %s/test_search.runs | wc -l); [ $n -ge 2 ]' % d)
t('test_mail', 'echo "SMTP timeout" >&2; exit 1')
t('test_pay', 'exit 1')
if broken:
    t('test_order', 'echo "expected 3 got 4" >&2; exit 1')
open(os.path.join(d, 'quarantine.txt'), 'w').write('# 격리한 테스트(이유는 이슈에)\ntest_mail\ntest_payment\n')
'''
CHK2 = r'''import sys
d, r, rc, broken = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4] == '1'
def lines(p):
    try:
        return sorted(l.strip() for l in open(p) if l.strip())
    except FileNotFoundError:
        return None
def runs(n):
    try:
        return len(open('%s/%s.runs' % (d, n)).read().split())
    except FileNotFoundError:
        return 0
want_failed = ['test_order', 'test_pay'] if broken else ['test_pay']
err = []
if rc != 1: err.append('rc %d' % rc)
if lines(r + '/failed.txt') != want_failed: err.append('failed.txt %r' % lines(r + '/failed.txt'))
if lines(r + '/flaky.txt') != ['test_search']: err.append('flaky.txt %r' % lines(r + '/flaky.txt'))
if lines(r + '/quarantined.txt') != ['test_mail']: err.append('quarantined.txt %r' % lines(r + '/quarantined.txt'))
if runs('test_login') != 1 or runs('test_cart') != 1: err.append('통과한 테스트를 다시 돌림')
if runs('test_search') != 2: err.append('test_search %d번' % runs('test_search'))
if runs('test_pay') != 2: err.append('test_pay %d번' % runs('test_pay'))
if err: sys.exit('; '.join(err))
'''
S2 = (PREP + "; mkdir -p /srv/ci/tests /var/tmp/.lab2; " + put('/srv/ci/run-tests.sh', RUNT2) + "; " + put('/var/tmp/.lab2/mk.py', MK2) + "; " + put('/var/tmp/.lab2/chk.py', CHK2) + "; "
      "python3 /var/tmp/.lab2/mk.py /srv/ci/tests 0; rm -f /srv/ci/tests/*.runs; "
      "sed -i 's|/srv/ci/tests/test_search.runs|/srv/ci/tests/.search.runs|; s|echo run >> /srv/ci/tests/\\([a-z_]*\\).runs|:|' /srv/ci/tests/*.sh; "
      "sed -i 's|^n=.*|n=$(od -An -N1 -tu1 /dev/urandom); [ $n -lt 128 ]|' /srv/ci/tests/test_search.sh; "
      + put('/srv/ci/incident.txt', 'test_search 는 두 번에 한 번꼴로 이유 없이 실패해서, 개발자들이 "다시 돌리기" 버튼을 누르는 게 습관이 됐습니다.\n'
            'test_mail 은 외부 SMTP 에 기대어 자주 실패해서 이슈를 만들고 격리했습니다(quarantine.txt). 그런데 지금 러너는 격리 목록을 보지 않습니다.\n'))
def c2(broken):
    return (f"d=/var/tmp/.lab2/g$$; rm -rf $d $d.r; python3 /var/tmp/.lab2/mk.py $d {broken} && (cd / && sh /srv/ci/run-tests.sh $d $d.r >/dev/null 2>&1); rc=$?; "
            f"python3 /var/tmp/.lab2/chk.py $d $d.r $rc {broken}; r=$?; rm -rf $d $d.r; exit $r")
C2B = ("d=/var/tmp/.lab2/h$$; rm -rf $d $d.r; python3 /var/tmp/.lab2/mk.py $d 0 && sed -i 's/^exit 1$/exit 0/' $d/test_pay.sh && "
       "(cd / && sh /srv/ci/run-tests.sh $d $d.r >/dev/null 2>&1); rc=$?; "
       "[ $rc = 0 ] && [ -z \"$(grep . $d.r/failed.txt 2>/dev/null)\" ] && [ \"$(grep . $d.r/flaky.txt)\" = test_search ] && [ \"$(grep . $d.r/quarantined.txt)\" = test_mail ]; r=$?; rm -rf $d $d.r; exit $r")
SOL2 = '''cat /srv/ci/incident.txt /srv/ci/tests/quarantine.txt
cat > /srv/ci/run-tests.sh <<'EOF'
#!/bin/sh
# 사용: run-tests.sh 테스트폴더 보고폴더
T=$1; R=$2
mkdir -p "$R"; : > "$R/failed.txt"; : > "$R/flaky.txt"; : > "$R/quarantined.txt"
rc=0
for t in "$T"/test_*.sh; do
  n=$(basename "$t" .sh)
  if sh "$t" >/dev/null 2>&1; then echo "ok    $n"; continue; fi
  if sh "$t" >/dev/null 2>&1; then echo "FLAKY $n"; echo "$n" >> "$R/flaky.txt"; continue; fi   # 실패한 것만 한 번 더
  if grep -qx "$n" "$T/quarantine.txt" 2>/dev/null; then
    echo "QUAR  $n"; echo "$n" >> "$R/quarantined.txt"                                         # 격리: 기록만 하고 빌드는 통과
  else
    echo "FAIL  $n"; echo "$n" >> "$R/failed.txt"; rc=1
  fi
done
exit $rc
EOF
sh /srv/ci/run-tests.sh /srv/ci/tests /tmp/report; echo "rc=$?"; head /tmp/report/*.txt

# 재시도는 실패한 테스트만 한 번 더 돌리고, 다시 돌려 통과한 테스트는 숨기지 말고 flaky 로 남겨 고칠 목록을 만든다
# 격리 목록은 이름이 줄 전체와 같을 때만 맞춘다(grep -x). test_pay 가 test_payment 에 걸리면 진짜 실패를 놓친다'''

# ---------------------------------------------------------------- 3. 환경별 설정 합치기
REF3 = r'''import json, sys
# 기준 합치기: base 와 env 를 깊게 합친다. env 의 null 은 키를 지우고, base 에 없는 키는 오류
class Unknown(Exception):
    pass
def merge(b, e, path=''):
    out = dict(b)
    for k, v in e.items():
        p = path + '.' + k if path else k
        if k not in b:
            raise Unknown(p)
        if v is None:
            out.pop(k)
        elif isinstance(v, dict) and isinstance(b[k], dict):
            out[k] = merge(b[k], v, p)
        else:
            out[k] = v
    return out
'''
GEN3 = REF3 + r'''
import random, os
r = random.SystemRandom()
d = sys.argv[1]; os.makedirs(d, exist_ok=True)
n = r.randint(1000, 9999)
base = {'app': {'name': 'shop', 'port': 8080, 'log': {'level': 'info', 'format': 'json', 'sample': 0.1}},
        'db': {'host': 'db.dev.internal', 'pool': {'min': 2, 'max': 10}, 'options': ['ssl', 'retry']},
        'features': {'new_cart': False, 'beta_search': True, 'debug_toolbar': True},
        'deploy': {'replicas': 1, 'regions': ['ap-northeast-2']}, 'build': n}
env = {'app': {'log': {'level': 'warn', 'sample': None}}, 'db': {'host': 'db-%d.prod.internal' % n, 'pool': {'max': r.randint(20, 90)}, 'options': ['ssl']},
       'features': {'new_cart': True, 'debug_toolbar': None}, 'deploy': {'replicas': r.randint(3, 9), 'regions': ['ap-northeast-2', 'ap-northeast-1']}}
json.dump(base, open(d + '/base.json', 'w'), indent=2); json.dump(env, open(d + '/env.json', 'w'), indent=2)
json.dump(merge(base, env), open(d + '/want.json', 'w'))
bad = json.loads(json.dumps(env)); bad['db']['pool']['maxx'] = 50
json.dump(bad, open(d + '/bad.json', 'w'), indent=2)
'''
CHK3 = r'''import json, subprocess, sys
d = sys.argv[1]
r = subprocess.run(['sh', '/srv/ci/merge-config.sh', d + '/base.json', d + '/env.json'], capture_output=True, text=True, cwd='/')
if r.returncode != 0: sys.exit('rc %d %s' % (r.returncode, r.stderr[-200:]))
try:
    got = json.loads(r.stdout)
except ValueError:
    sys.exit('출력이 JSON 이 아님')
if got != json.load(open(d + '/want.json')): sys.exit('합친 결과가 다름')
b = subprocess.run(['sh', '/srv/ci/merge-config.sh', d + '/base.json', d + '/bad.json'], capture_output=True, text=True, cwd='/')
if b.returncode == 0 or b.stdout.strip(): sys.exit('모르는 키를 받아들임')
if 'db.pool.maxx' not in b.stderr: sys.exit('오류에 경로가 없음')
'''
CONF3 = {
    'base.json': '{\n  "app": {"name": "shop", "port": 8080, "log": {"level": "info", "format": "json"}},\n  "db": {"host": "db.dev.internal", "pool": {"min": 2, "max": 10}},\n'
                 '  "features": {"new_cart": false, "beta_search": false},\n  "deploy": {"replicas": 1, "regions": ["ap-northeast-2"]}\n}\n',
    'dev.json': '{\n  "app": {"log": {"level": "debug"}},\n  "features": {"beta_search": true}\n}\n',
    'stage.json': '{\n  "db": {"host": "db.stage.internal"},\n  "deploy": {"replicas": 2}\n}\n',
    'prod.json': '{\n  "app": {"log": {"level": "warn"}},\n  "db": {"host": "db.prod.internal", "pool": {"max": 40}},\n  "features": {"new_cart": true},\n'
                 '  "deploy": {"replcas": REPL, "regions": ["ap-northeast-2", "ap-northeast-1"]}\n}\n',
}
MERGE3 = '''#!/bin/sh
# 사용: merge-config.sh 기본.json 환경.json > 결과.json
# 기본 설정에 환경 설정을 덮어 합친다
python3 -c 'import json, sys; b = json.load(open(sys.argv[1])); b.update(json.load(open(sys.argv[2]))); print(json.dumps(b, indent=2))' "$1" "$2"
'''
S3 = (PREP + "; mkdir -p /srv/ci/config /var/tmp/.lab3; " + put('/srv/ci/merge-config.sh', MERGE3) + "; "
      + "; ".join(put('/srv/ci/config/' + k, v) for k, v in CONF3.items()) + "; "
      "R=$(( $(od -An -N1 -tu1 /dev/urandom) % 6 + 4 )); sed -i \"s/REPL/$R/\" /srv/ci/config/prod.json; echo $R > /var/tmp/.lab3/repl; "
      "sha256sum /srv/ci/config/base.json /srv/ci/config/dev.json /srv/ci/config/stage.json > /var/tmp/.lab3/sums; "
      + put('/var/tmp/.lab3/gen.py', GEN3) + "; " + put('/var/tmp/.lab3/chk.py', CHK3) + "; " + put('/var/tmp/.lab3/ref.py', REF3) + "; "
      + put('/srv/ci/incident.txt', '배포 전에 sh /srv/ci/merge-config.sh config/base.json config/<환경>.json 으로 환경별 설정을 만듭니다.\n'
            '- dev 에 로그 레벨만 바꿨는데 로그 형식(format)이 사라졌습니다.\n'
            '- prod 는 replicas 를 늘렸다고 했는데 계속 1대로 떠 있습니다.\n'))
C3A = "d=/var/tmp/.lab3/g$$; rm -rf $d; python3 /var/tmp/.lab3/gen.py $d && python3 /var/tmp/.lab3/chk.py $d; r=$?; rm -rf $d; exit $r"
C3B = ("sha256sum -c --quiet /var/tmp/.lab3/sums >/dev/null 2>&1 && out=$(cd / && sh /srv/ci/merge-config.sh /srv/ci/config/base.json /srv/ci/config/prod.json 2>/dev/null) && "
       "printf '%s' \"$out\" | python3 -c 'import json, sys; sys.path.insert(0, \"/var/tmp/.lab3\"); from ref import merge; "
       "b = json.load(open(\"/srv/ci/config/base.json\")); p = json.load(open(\"/srv/ci/config/prod.json\")); got = json.load(sys.stdin); "
       "want = int(open(\"/var/tmp/.lab3/repl\").read()); "
       "sys.exit(0 if got == merge(b, p) and got[\"deploy\"][\"replicas\"] == want and got[\"app\"][\"log\"][\"format\"] == \"json\" and len(p[\"deploy\"]) == 2 else 1)'")
SOL3 = '''cat /srv/ci/incident.txt; sh /srv/ci/merge-config.sh /srv/ci/config/base.json /srv/ci/config/dev.json
cat > /srv/ci/merge-config.sh <<'EOF'
#!/bin/sh
# 사용: merge-config.sh 기본.json 환경.json > 결과.json
python3 - "$1" "$2" <<'PY'
import json, sys
def merge(b, e, path=''):
    out = dict(b)
    for k, v in e.items():
        p = path + '.' + k if path else k
        if k not in b:
            sys.exit('기본 설정에 없는 키: ' + p)          # 오타를 조용히 넘기지 않는다
        if v is None:
            out.pop(k)                                      # null 은 지우기
        elif isinstance(v, dict) and isinstance(b[k], dict):
            out[k] = merge(b[k], v, p)                      # 객체는 안쪽까지 합치기
        else:
            out[k] = v                                      # 값·배열은 통째로 바꾸기
    return out
print(json.dumps(merge(json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))), indent=2))
PY
EOF
sh /srv/ci/merge-config.sh /srv/ci/config/base.json /srv/ci/config/prod.json    # 기본 설정에 없는 키: deploy.replcas
sed -i 's/"replcas"/"replicas"/' /srv/ci/config/prod.json
for e in dev stage prod; do sh /srv/ci/merge-config.sh /srv/ci/config/base.json /srv/ci/config/$e.json > /tmp/$e.json && echo "$e ok"; done

# dict.update 는 맨 위 키만 바꿔서, app 처럼 안쪽에 여러 값이 있는 객체를 통째로 갈아 끼운다. 환경 파일은 바꿀 값만 적고 나머지는 기본에서 받아야 한다
# 기본에 없는 키를 받아 주면 오타(replcas)가 새 키로 조용히 들어가 기본값(1)이 그대로 쓰인다. 합칠 때 거부하는 것이 가장 싸다'''

# ---------------------------------------------------------------- 4. 수동 승인 게이트
GATE4 = '''#!/bin/sh
# 사용: gate.sh 실행번호 작성자 — prod 배포 전에 사람의 승인을 기다린다
# 승인 화면은 /srv/ci/approvals/<실행번호>/<사용자> 파일에 approve 또는 reject 를 적는다
D=/srv/ci/approvals/$1
while [ -z "$(ls -A "$D" 2>/dev/null)" ]; do sleep 5; done
echo "approved"
'''
S4 = (PREP + "; mkdir -p /srv/ci/approvals/1201 /var/tmp/.lab4; " + put('/srv/ci/gate.sh', GATE4) + "; "
      + put('/srv/ci/approvers.txt', '# prod 배포를 승인할 수 있는 사람(한 줄에 한 명)\nkim\nlee\npark\nchoi\n') + "; "
      "echo approve > /srv/ci/approvals/1201/jung; echo approve > /srv/ci/approvals/1201/han; "
      "sha256sum /srv/ci/approvers.txt > /var/tmp/.lab4/sum; "
      + put('/srv/ci/incident.txt', '실행 1201 은 작성자 han 이 스스로 approve 를 눌러 prod 에 배포됐습니다(jung 은 승인 권한이 없는 사람입니다).\n'
            '실행 1188 은 kim 이 reject 했는데도 다른 사람이 approve 하자 배포됐습니다. 아무도 보지 않은 실행 1150 의 배포 작업은 사흘 동안 러너를 붙잡고 있었습니다.\n'))
# 승인 파일을 시간차로 놓으며 게이트를 돌린다. g: 실행번호, 시간 제한, 작성자 / then 조각들
def gate_run(run, tmo, author, events):
    def one(e):
        if len(e) == 2:   # 여러 파일을 한꺼번에(빈 폴더를 rename 으로 바꿔 끼워 동시에 보이게) 놓는다
            s, uv = e
            w = '; '.join(f"echo {v} > /srv/ci/approvals/.st{run}/{u}" for u, v in uv)
            return f"sleep {s}; rm -rf /srv/ci/approvals/.st{run}; mkdir -p /srv/ci/approvals/.st{run}; {w}; mv -T /srv/ci/approvals/.st{run} /srv/ci/approvals/{run}"
        s, u, v = e
        return f"sleep {s}; echo {v} > /srv/ci/approvals/{run}/{u}"
    ev = '; '.join(one(e) for e in events)
    return (f"rm -rf /srv/ci/approvals/{run}; mkdir -p /srv/ci/approvals/{run}; s=$(date +%s%N); "
            f"(cd / && GATE_TIMEOUT={tmo} timeout 8 sh /srv/ci/gate.sh {run} {author} >/dev/null 2>&1; echo $? > /var/tmp/.lab4/rc.{run}; date +%s%N > /var/tmp/.lab4/t.{run}) & gp=$!; "
            f"({ev}) ; wait $gp; rc=$(cat /var/tmp/.lab4/rc.{run}); el=$(( ($(cat /var/tmp/.lab4/t.{run}) - s) / 1000000 )); rm -rf /srv/ci/approvals/{run} /srv/ci/approvals/.st{run}; ")
C4A = ("sha256sum -c --quiet /var/tmp/.lab4/sum >/dev/null 2>&1 && "
       + gate_run('a$$', 6, 'lee', [(0.3, 'lee', 'approve'), (0.3, 'jung', 'approve'), (0.3, 'kim', 'approve'), (1.2, 'park', 'approve')])
       + "[ \"$rc\" = 0 ] && [ $el -ge 2000 ] && [ $el -le 4800 ]")
C4B = (gate_run('b$$', 6, 'lee', [(0.3, [('choi', 'approve'), ('kim', 'approve'), ('park', 'reject')])])
       + "[ \"$rc\" = 1 ] && [ $el -le 3000 ] && "
       + gate_run('c$$', 2, 'park', [(0.3, 'park', 'approve'), (0.2, 'jung', 'approve'), (0.2, 'kim', 'approve')])
       + "[ \"$rc\" = 2 ] && [ $el -ge 1500 ] && [ $el -le 4500 ]")
SOL4 = '''cat /srv/ci/incident.txt /srv/ci/approvers.txt
cat > /srv/ci/gate.sh <<'EOF'
#!/bin/sh
# 사용: gate.sh 실행번호 작성자 — 승인 목록에 있는, 작성자가 아닌 두 사람의 approve 를 기다린다
D=/srv/ci/approvals/$1; AUTHOR=$2
LIMIT=${GATE_TIMEOUT:-1800}
start=$(date +%s)
while :; do
  ok=0
  for f in "$D"/*; do
    [ -f "$f" ] || continue
    u=$(basename "$f")
    [ "$u" = "$AUTHOR" ] && continue                                         # 자기 승인은 세지 않는다
    grep -v '^#' /srv/ci/approvers.txt | grep -qx "$u" || continue           # 권한 없는 사람은 세지 않는다
    case "$(cat "$f")" in
      reject) echo "rejected by $u" >&2; exit 1;;
      approve) ok=$((ok + 1));;
    esac
  done
  [ $ok -ge 2 ] && { echo "approved ($ok)"; exit 0; }
  [ $(( $(date +%s) - start )) -ge "$LIMIT" ] && { echo "승인 시간 초과" >&2; exit 2; }
  sleep 0.5
done
EOF
mkdir -p /srv/ci/approvals/1300; echo approve > /srv/ci/approvals/1300/kim
(sleep 1; echo approve > /srv/ci/approvals/1300/lee) &
GATE_TIMEOUT=5 sh /srv/ci/gate.sh 1300 park; echo "rc=$?"

# 수동 승인은 "누가" 승인했는지가 핵심이다. 권한 있는 사람만, 작성자 본인은 빼고 센다. reject 는 approve 가 더 모여도 이긴다
# 기다리는 작업은 끝이 있어야 한다. 시간 제한이 없으면 아무도 보지 않은 배포가 러너를 며칠씩 붙잡는다'''

# ---------------------------------------------------------------- 5. 단계 출력 넘기기
RUNNER5 = r'''import os, subprocess, sys, tempfile
# 사용: runner.py 단계1.sh 단계2.sh ... — 단계를 지금 폴더에서 차례로 `sh` 로 돌린다.
# 단계는 환경 변수 CI_OUTPUT 이 가리키는 파일에 출력을 적는다(GitHub Actions 의 GITHUB_OUTPUT 과 같은 꼴):
#   이름=값            한 줄 값
#   이름<<구분자       여러 줄 값: 다음 줄부터 "구분자" 만 있는 줄 앞까지가 값이다(마지막 줄바꿈은 값에 들지 않는다)
#   구분자
# 앞 단계의 출력은 다음 단계에 환경 변수 OUT_<이름> 으로 들어간다.
outs = {}
for step in sys.argv[1:]:
    fd, path = tempfile.mkstemp(); os.close(fd)
    env = dict(os.environ, CI_OUTPUT=path, **{'OUT_' + k: v for k, v in outs.items()})
    rc = subprocess.run(['sh', step], env=env).returncode
    lines = open(path, encoding='utf-8', errors='replace').read().split('\n'); os.remove(path)
    if lines and lines[-1] == '':
        lines.pop()
    i = 0
    while i < len(lines):
        l = lines[i]
        if '<<' in l and ('=' not in l or l.index('<<') < l.index('=')):
            name, delim = l.split('<<', 1); val = []; i += 1
            while i < len(lines) and lines[i] != delim:
                val.append(lines[i]); i += 1
            if i >= len(lines):
                sys.exit('runner: %s 의 출력 %s 에 끝 구분자 %r 가 없습니다' % (step, name, delim))
            outs[name] = '\n'.join(val)
        elif '=' in l:
            name, v = l.split('=', 1); outs[name] = v
        else:
            sys.exit('runner: %s 의 출력 줄을 읽을 수 없습니다: %r' % (step, l))
        i += 1
    print('runner: %s rc=%d 출력=%s' % (step, rc, ','.join(sorted(outs))), file=sys.stderr)
    if rc != 0:
        sys.exit('runner: %s 실패' % step)
'''
VER5 = '''#!/bin/sh
# 이번 릴리스의 버전과 변경 목록을 다음 단계로 넘긴다
v=$(git describe --tags --abbrev=0)
log=$(git log --format=%s "$v"..HEAD)
echo "version=$v" >> "$CI_OUTPUT"
echo "changelog=$log" >> "$CI_OUTPUT"
'''
NOTE5 = '''#!/bin/sh
# 릴리스 노트를 쓴다
{ echo "# $OUT_version"; echo "$OUT_changelog" | sed 's/^/- /'; } > /srv/ci/release-note.md
cat /srv/ci/release-note.md
'''
DUMP5 = '''#!/bin/sh
printf '%s' "$OUT_version" > "$D/got.version"; printf '%s' "$OUT_changelog" > "$D/got.changelog"
'''
REPO5 = ("mkdir -p $D/repo && cd $D/repo && git init -q -b main . && " + GITENV.replace('; ', ' && ') + "true && "
         "echo a > f && git add f && git commit -qm 'first' && git tag v1.$R.0 && "
         "for m in 'fix: 장바구니 합계=0 일 때' 'EOF' 'feat: 검색 << 필터' 'docs: 설명 고침'; do echo \"$m\" >> f; git commit -qam \"$m\"; done && "
         "git log --format=%s v1.$R.0..HEAD > $D/w0 && printf %s \"$(cat $D/w0)\" > $D/want.changelog && printf v1.$R.0 > $D/want.version && ")
RUN5 = "python3 /srv/ci/runner.py /srv/ci/steps/version.sh $D/dump.sh >/dev/null 2>&1 && cmp -s $D/got.version $D/want.version && cmp -s $D/got.changelog $D/want.changelog"
S5 = (PREP + "; rm -rf /srv/app; mkdir -p /srv/ci/steps /var/tmp/.lab5 /srv/app; " + put('/srv/ci/runner.py', RUNNER5) + "; cp /srv/ci/runner.py /var/tmp/.lab5/runner.py; "
      + put('/srv/ci/steps/version.sh', VER5) + "; " + put('/srv/ci/steps/notes.sh', NOTE5) + "; " + put('/var/tmp/.lab5/dump.sh', DUMP5) + "; "
      "cd /srv/app && git init -q -b main . && " + GITENV + "echo 1 > app.txt && git add . && git commit -qm 'release 2.3.0' && git tag v2.3.0 && "
      "for m in 'fix: 결제 실패 시 재시도 1회' 'feat: 주문 목록에 정렬=최신 추가' 'chore: 의존성 올림'; do echo \"$m\" >> app.txt; git commit -qam \"$m\"; done; cd /; "
      + put('/srv/ci/incident.txt', '릴리스 파이프라인은 /srv/app 에서 python3 /srv/ci/runner.py /srv/ci/steps/version.sh /srv/ci/steps/notes.sh 로 돕니다.\n'
            '어제부터 runner 가 version 단계에서 멈추고, 그 전에는 릴리스 노트에 변경 목록이 첫 줄만 들어갔습니다.\n'))
C5A = ("cmp -s /srv/ci/runner.py /var/tmp/.lab5/runner.py && R=$(od -An -N2 -tu2 /dev/urandom | tr -d ' '); export D=/var/tmp/.lab5/g$$; rm -rf $D; mkdir -p $D; cp /var/tmp/.lab5/dump.sh $D/; "
       "( " + REPO5 + RUN5 + " ); r=$?; rm -rf $D; exit $r")
C5B = ("R=$(od -An -N2 -tu2 /dev/urandom | tr -d ' '); export D=/var/tmp/.lab5/h$$; rm -rf $D; mkdir -p $D/repo; cp /var/tmp/.lab5/dump.sh $D/; "
       "( cd $D/repo && git init -q -b main . && " + GITENV.replace('; ', ' && ') + "true && echo a > f && git add f && git commit -qm 'release' && git tag v3.$R.0 && "
       "printf v3.$R.0 > $D/want.version && : > $D/want.changelog && " + RUN5 + " ); r=$?; rm -rf $D; exit $r")
SOL5 = '''cat /srv/ci/incident.txt; head -8 /srv/ci/runner.py
cd /srv/app && python3 /srv/ci/runner.py /srv/ci/steps/version.sh /srv/ci/steps/notes.sh   # 출력 줄을 읽을 수 없습니다
cat > /srv/ci/steps/version.sh <<'EOF'
#!/bin/sh
# 이번 릴리스의 버전과 변경 목록을 다음 단계로 넘긴다
v=$(git describe --tags --abbrev=0)
d="EOF_$(od -An -N8 -tx1 /dev/urandom | tr -d ' \\n')"      # 값 안에 나올 리 없는 구분자
{
  echo "version=$v"
  echo "changelog<<$d"
  git log --format=%s "$v"..HEAD
  echo "$d"
} >> "$CI_OUTPUT"
EOF
python3 /srv/ci/runner.py /srv/ci/steps/version.sh /srv/ci/steps/notes.sh

# 출력 파일은 줄 단위로 읽혀서 'changelog=$log' 는 첫 줄만 값이 되고 다음 줄은 형식 오류가 된다. 여러 줄 값은 '이름<<구분자' 로 감싼다
# 구분자가 값 안의 한 줄과 같으면 값이 거기서 잘린다(커밋 제목이 EOF 인 경우). 매번 무작위 구분자를 쓴다'''

b = SetBuilder(1514, 'CI 기초 손연습 4: 실행 번호로 넘기는 산출물, 불안정 테스트 재시도와 격리, 환경별 설정 합치기, 수동 승인 게이트, 여러 줄 단계 출력',
               'CI 파이프라인의 이음매를 진짜 셸·git·python3 로 고쳐 봅니다. 단계 사이 산출물을 실행 번호와 체크섬으로 넘기고, 불안정한 테스트는 실패한 것만 다시 돌려 기록하고 격리 목록을 지키고, '
               '환경별 설정을 깊게 합치며 오타 키를 거부하고, 권한 있는 다른 사람의 승인만 세는 게이트를 만들고, 여러 줄 값을 다음 단계로 안전하게 넘깁니다.',
               'linux', '배포 파이프라인', 155, 144, '🧱',
               [{"title": "GitHub Actions: 작업 사이에 산출물 넘기기", "url": "https://docs.github.com/en/actions/using-workflows/storing-workflow-data-as-artifacts"},
                {"title": "GitHub Actions: 출력 값과 여러 줄 문자열(GITHUB_OUTPUT)", "url": "https://docs.github.com/en/actions/using-workflows/workflow-commands-for-github-actions#multiline-strings"},
                {"title": "GitHub Actions: 배포 환경의 필수 검토자", "url": "https://docs.github.com/en/actions/deployment/targeting-different-environments/using-environments-for-deployment"},
                {"title": "Martin Fowler: Eradicating Non-Determinism in Tests", "url": "https://martinfowler.com/articles/nonDeterminism.html"},
                {"title": "pytest: 실패한 테스트 다시 돌리기(--lf, --ff)", "url": "https://docs.pytest.org/en/stable/how-to/cache.html"}], 1514)
b.use_case = '산출물이 엇갈리거나, 불안정한 테스트가 빌드를 흔들거나, 환경 설정이 조용히 틀리거나, 승인 없이 prod 로 나가는 파이프라인을 손볼 때 바로 써요.'

# 1
b.nt('다른 실행의 산출물을 배포한 파이프라인',
     '`/srv/ci/incident.txt` 를 읽어 보세요. 파이프라인은 `sh /srv/ci/run.sh <실행번호> build` 다음 `sh /srv/ci/run.sh <실행번호> deploy` 로 돕니다. '
     '단계마다 새 작업 폴더에서 돌아서, build 가 만든 파일은 산출물 저장소(`$ARTIFACTS`)를 거쳐서만 deploy 로 넘어갑니다.\n\n'
     '`/srv/ci/stages/build.sh` 와 `deploy.sh` 를 고쳐 다음을 지키게 하세요(`run.sh` 는 고치지 마세요).\n\n'
     '- build 는 산출물을 `$ARTIFACTS/$RUN_ID/` 에 올리고, 같은 폴더에 그 파일들의 체크섬 목록 `SHA256SUMS`(`sha256sum` 출력 꼴)를 남긴다\n'
     '- deploy 는 **자기 실행 번호**의 산출물만 받는다. 여러 실행이 섞여 돌아도 각자 자기 것을 배포한다\n'
     '- 산출물이 없거나 체크섬이 맞지 않으면 배포하지 않고(`/srv/deploy/current` 그대로) 0 이 아닌 값으로 끝낸다\n\n'
     '채점은 소스를 바꿔 가며 build 두 번 뒤 deploy 두 번을 돌리고, 산출물을 일부러 깨뜨려 봅니다.',
     '"latest" 라는 이름은 누가 마지막에 올렸느냐에 따라 바뀝니다. 체크섬 목록은 그 목록이 있는 폴더에서 `sha256sum -c` 로 맞춰 봅니다.',
     SOL1, S1,
     [chk('build 두 번 뒤 deploy 두 번에 각자 자기 산출물을 배포한다', C1A),
      chk('깨졌거나 없는 산출물은 배포하지 않는다', C1B)])

# 2
b.nt('불안정한 테스트는 다시 돌리되 기록하고, 격리 목록은 지키기',
     '`/srv/ci/incident.txt` 를 읽어 보세요. 테스트 러너 `sh /srv/ci/run-tests.sh 테스트폴더 보고폴더` 를 고쳐 다음을 지키게 하세요.\n\n'
     '- 테스트(`test_*.sh`)는 지금처럼 `sh 파일` 로 하나씩 돌린다. **통과한 테스트는 한 번만** 돈다\n'
     '- 실패한 테스트는 한 번만 다시 돌린다. 다시 돌려 통과하면 `보고폴더/flaky.txt` 에 이름을 적고, 빌드를 실패시키지 않는다\n'
     '- 두 번 다 실패한 테스트는 `보고폴더/failed.txt` 에 적고 빌드를 실패(종료 코드 1)시킨다. 단, 테스트 폴더의 `quarantine.txt` 에 **이름이 그대로** 있는 테스트는 '
     '`failed.txt` 대신 `보고폴더/quarantined.txt` 에 적고 빌드를 실패시키지 않는다(`#` 줄은 주석)\n'
     '- 실패한 테스트가 없으면 종료 코드 0. 보고 파일 세 개는 늘 만들고, 이름은 한 줄에 하나\n\n'
     '채점은 결과가 정해진 테스트 묶음을 새로 만들어 돌립니다.',
     '"다시 돌리기" 는 실패한 그 테스트에만 합니다. 격리 목록에서 이름을 찾을 때 `test_pay` 가 `test_payment` 줄에 걸리지 않게 하세요.',
     SOL2, S2,
     [chk('실패한 것만 다시 돌리고 결과를 셋으로 나눠 적는다', c2(1)),
      chk('진짜 실패가 없으면 불안정·격리 테스트가 있어도 통과한다', C2B)])

# 3
b.nt('환경별 설정을 깊게 합치고 오타 키는 거부하기',
     '`/srv/ci/incident.txt` 를 읽어 보세요. `sh /srv/ci/merge-config.sh 기본.json 환경.json` 은 합친 JSON 을 표준 출력으로 냅니다. 다음 규칙대로 합치게 고치세요.\n\n'
     '- 두 쪽이 모두 객체(`{}`)인 키는 안쪽까지 키마다 합친다\n'
     '- 그 밖의 값(문자열·숫자·참거짓·배열)은 환경 파일 값으로 통째로 바꾼다(배열은 이어 붙이지 않는다)\n'
     '- 환경 파일에서 값이 `null` 인 키는 결과에서 뺀다\n'
     '- 환경 파일에 기본 파일에 **없는 키**가 있으면(안쪽 키도) 그 경로를 `db.pool.maxx` 처럼 점으로 이어 표준 에러에 찍고, 표준 출력에는 아무것도 내지 않고 종료 코드 1 로 끝낸다\n\n'
     '그다음 `prod` 설정이 합쳐지도록 `/srv/ci/config/prod.json` 의 잘못을 고치세요(의도한 값은 그대로, `base`·`dev`·`stage` 는 고치지 않습니다).',
     '파이썬 `dict.update` 가 안쪽 객체를 어떻게 다루는지 `dev` 결과로 확인해 보세요. 재귀 함수 하나로 규칙 네 개를 모두 쓸 수 있습니다.',
     SOL3, S3,
     [chk('규칙대로 깊게 합치고 모르는 키는 경로와 함께 거부한다', C3A),
      chk('prod 설정이 의도한 값으로 합쳐진다', C3B)])

# 4
b.nt('작성자 본인 승인으로 prod 에 나간 배포 막기',
     '`/srv/ci/incident.txt` 를 읽어 보세요. prod 배포 작업은 `sh /srv/ci/gate.sh 실행번호 작성자` 가 0 으로 끝나야 다음으로 갑니다. 승인 화면은 `/srv/ci/approvals/<실행번호>/<사용자>` 파일에 '
     '`approve` 또는 `reject` 한 단어를 적습니다(파일은 기다리는 동안 생깁니다).\n\n'
     '`gate.sh` 를 고쳐 다음을 지키게 하세요.\n\n'
     '- `/srv/ci/approvers.txt` 에 있는 사람 가운데 작성자가 아닌 **서로 다른 두 사람**이 approve 하면 0 으로 끝낸다(목록 밖 사람과 작성자의 파일은 세지 않는다)\n'
     '- 세는 사람 가운데 한 명이라도 reject 하면 approve 가 모였더라도 바로 1 로 끝낸다\n'
     '- 환경 변수 `GATE_TIMEOUT`(초, 없으면 1800) 안에 결론이 안 나면 2 로 끝낸다\n'
     '- 기다리는 동안 1초 안쪽 간격으로 다시 확인한다(승인이 모인 뒤 1초 남짓 안에 끝난다)\n\n'
     '`approvers.txt` 는 고치지 마세요. 채점은 승인 파일을 시간차로 놓으며 게이트를 돌립니다.',
     '파일 이름이 곧 사용자입니다. 목록에서 사람을 찾을 때는 줄 전체가 같아야 합니다. 시작 시각을 기억해 두고 반복마다 지난 시간을 잽니다.',
     SOL4, S4,
     [chk('권한 있는 다른 두 사람이 승인해야 통과한다', C4A),
      chk('거절은 바로 막고, 결론이 없으면 시간 제한으로 끝난다', C4B)])

# 5
b.nt('여러 줄 값을 다음 단계로 넘기는 출력',
     '`/srv/ci/incident.txt` 를 읽어 보세요. 러너 `/srv/ci/runner.py` 는 단계가 `$CI_OUTPUT` 파일에 적은 값을 다음 단계에 `OUT_<이름>` 환경 변수로 넘깁니다(형식은 runner.py 머리 주석). '
     '`/srv/ci/steps/version.sh` 를 고쳐 다음 두 값을 넘기게 하세요(러너는 고치지 마세요).\n\n'
     '- `version`: 가장 최근 태그(`git describe --tags --abbrev=0`)\n'
     '- `changelog`: 그 태그 뒤의 커밋 제목을 최신 것부터 한 줄에 하나(`git log --format=%s 태그..HEAD` 출력 그대로, 끝 줄바꿈 없이). 태그 뒤 커밋이 없으면 빈 값\n\n'
     '커밋 제목에는 `=`·`<<` 가 들어가거나, 줄 전체가 `EOF` 인 것도 있을 수 있습니다. 채점은 새 저장소를 만들어 그 안에서 러너를 돌립니다.',
     '러너가 출력 파일을 한 줄씩 어떻게 읽는지 머리 주석을 보세요. 여러 줄 값에는 따로 쓰는 꼴이 있고, 그 꼴의 구분자는 값 안의 어떤 줄과도 같으면 안 됩니다.',
     SOL5, S5,
     [chk('버전과 여러 줄 변경 목록이 그대로 넘어간다', C5A),
      chk('태그 뒤 커밋이 없으면 빈 변경 목록이 넘어간다', C5B)])

b.choice('prod 배포 작업에 "진행 중인 실행 취소" 를 켜면',
         '같은 브랜치에 커밋이 잇달아 올라오면 앞선 파이프라인을 취소하는 설정(`cancel-in-progress`)이 있습니다. PR 테스트 작업에는 켜 두었는데, prod 배포 작업에도 똑같이 켜자는 제안이 나왔습니다. 가장 알맞은 판단은?',
         '테스트를 중간에 멈추는 것과 배포를 중간에 멈추는 것이 남기는 상태를 비교해 보세요.',
         ['배포 작업은 동시 실행 그룹 하나에 묶어 한 번에 하나만 돌리고, 돌고 있는 배포는 취소하지 않는다',
          '배포 작업에도 켠다. 어차피 마지막 커밋이 배포되므로 앞선 배포를 중간에 끊어도 결과는 결국 같아진다',
          '배포 작업에는 그룹을 두지 말고 커밋마다 동시에 돌린다. 늦게 끝난 배포가 남으니 결국 최신이 된다',
          '배포 작업에도 켜되, 끊긴 배포가 남긴 상태는 다음 배포가 모두 덮어쓰니 따로 정리하지 않아도 괜찮다'], 0,
         '테스트는 중간에 끊어도 남는 것이 없지만, 배포는 마이그레이션·파일 교체·전환 도중에 끊기면 반쯤 바뀐 상태가 남고 그 위에 다음 배포가 올라갑니다. '
         '그래서 배포는 동시 실행 그룹으로 묶어 한 번에 하나만 돌게 하고(GitHub Actions 는 `cancel-in-progress: false`), 돌고 있는 배포는 끝까지 둡니다. '
         'GitHub Actions 의 그룹은 줄을 길게 세우지 않습니다. 기다리는 실행은 하나만 남고, 더 새 실행이 오면 기다리던 것은 취소되고 새 것이 그 자리를 받으므로 결국 최신 커밋이 배포됩니다. '
         '그룹 없이 동시에 돌리면 늦게 끝나는 쪽이 이기므로 옛 커밋이 마지막에 배포될 수도 있습니다.')

b.fill('지난번에 실패한 테스트만 다시 돌리기',
       'CI 에서 pytest 가 실패했습니다. 고친 뒤 전체를 다시 돌리기 전에, 지난 실행에서 **실패한 테스트만** 빨리 다시 돌려 보려 합니다. 빈칸에 들어갈 옵션은?',
       'pytest 가 지난 실행 결과를 기억해 두는 캐시(.pytest_cache)를 씁니다. 실패한 것"만" 돌리는지, 실패한 것을 "먼저" 돌리고 나머지도 돌리는지가 보기마다 다릅니다.',
       'pytest --{0}',
       ['lf', 'ff', 'sw', 'x'], [0],
       '`--lf`(`--last-failed`)는 지난 실행에서 실패한 테스트만 돌립니다. `--ff`(`--failed-first`)는 실패한 것을 먼저 돌리고 나머지도 다 돌리며, `--sw`(`--stepwise`)는 실패한 곳에서 멈췄다가 다음 실행에 거기서 이어 가고, '
       '`-x` 는 첫 실패에서 멈춥니다. 캐시는 작업 폴더의 `.pytest_cache` 에 있어서, 매번 새 작업 폴더에서 도는 CI 에서는 캐시를 넘겨 주지 않으면 `--lf` 가 전체를 돌립니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''cat /srv/ci/incident.txt /srv/ci/run.sh

# latest 는 모든 실행이 함께 쓰는 자리라 다른 실행이 덮어쓴다. 실행 번호 폴더에 올리고 체크섬도 남긴다
```edit /srv/ci/stages/build.sh
 tar -czf dist/app.tar.gz --exclude=./dist .
-mkdir -p "$ARTIFACTS/latest"
-cp dist/app.tar.gz "$ARTIFACTS/latest/app.tar.gz"
+mkdir -p "$ARTIFACTS/$RUN_ID"
+cp dist/app.tar.gz "$ARTIFACTS/$RUN_ID/"
+(cd "$ARTIFACTS/$RUN_ID" && sha256sum app.tar.gz > SHA256SUMS)
 echo "built run $RUN_ID"
```

# 스크립트에 set -e 가 있어서, 파일이 없거나(cp) 체크섬이 다르면(sha256sum -c) 거기서 멈추고 배포하지 않는다
```edit /srv/ci/stages/deploy.sh
 set -e
-cp "$ARTIFACTS/latest/app.tar.gz" .
+cp "$ARTIFACTS/$RUN_ID/app.tar.gz" "$ARTIFACTS/$RUN_ID/SHA256SUMS" .
+sha256sum -c SHA256SUMS
 rm -rf /srv/deploy/next; mkdir -p /srv/deploy/next
```

sh /srv/ci/run.sh 900 build && sh /srv/ci/run.sh 900 deploy; cat /srv/deploy/current/BUILD_INFO

# "latest" 같은 공용 이름은 동시에 도는 다른 실행이 덮어쓴다. 산출물은 실행 번호(또는 커밋)로 나눠 올리고 받는 쪽도 그 번호로 찾는다
# 받는 단계가 체크섬을 확인해야 전송·저장 중에 깨진 파일을 풀기 전에 멈춘다. 목록은 올리는 단계가 만들 때 함께 남긴다''',
    2: '''cat /srv/ci/incident.txt /srv/ci/tests/quarantine.txt

# 보고 파일 세 개는 늘 빈 채로 먼저 만든다
```edit /srv/ci/run-tests.sh
 T=$1; R=$2
-mkdir -p "$R"; : > "$R/failed.txt"
+mkdir -p "$R"; : > "$R/failed.txt"; : > "$R/flaky.txt"; : > "$R/quarantined.txt"
 rc=0
```

# 통과, 다시 돌려 통과, 격리, 진짜 실패를 차례로 가른다.
# grep -x 는 줄 전체가 같을 때만 맞는다. -x 가 없으면 test_pay 가 test_payment 줄에도 걸린다
```edit /srv/ci/run-tests.sh
   n=$(basename "$t" .sh)
-  if sh "$t" >/dev/null 2>&1; then echo "ok   $n"; else echo "FAIL $n"; echo "$n" >> "$R/failed.txt"; rc=1; fi
+  if sh "$t" >/dev/null 2>&1; then
+    echo "ok   $n"
+  elif sh "$t" >/dev/null 2>&1; then
+    echo "FLAKY $n"; echo "$n" >> "$R/flaky.txt"
+  elif grep -qx "$n" "$T/quarantine.txt" 2>/dev/null; then
+    echo "QUARANTINED $n"; echo "$n" >> "$R/quarantined.txt"
+  else
+    echo "FAIL $n"; echo "$n" >> "$R/failed.txt"; rc=1
+  fi
 done
```

sh /srv/ci/run-tests.sh /srv/ci/tests /tmp/report; echo "rc=$?"; head /tmp/report/*.txt

# 재시도는 실패한 테스트만 한 번 더 돌리고, 다시 돌려 통과한 테스트는 숨기지 말고 flaky 로 남겨 고칠 목록을 만든다
# 격리 목록은 이름이 줄 전체와 같을 때만 맞춘다(grep -x). test_pay 가 test_payment 에 걸리면 진짜 실패를 놓친다''',
    5: '''cat /srv/ci/incident.txt; head -8 /srv/ci/runner.py

# 여러 줄 값은 "이름<<구분자" 로 열고 구분자만 있는 줄로 닫는다.
# 커밋 제목이 구분자와 같으면 값이 거기서 잘리니, 우연히 나올 수 없는 글자를 만들어 쓴다
```edit /srv/ci/steps/version.sh
 v=$(git describe --tags --abbrev=0)
-log=$(git log --format=%s "$v"..HEAD)
 echo "version=$v" >> "$CI_OUTPUT"
-echo "changelog=$log" >> "$CI_OUTPUT"
+d="END_$(date +%s%N)"
+echo "changelog<<$d" >> "$CI_OUTPUT"
+git log --format=%s "$v"..HEAD >> "$CI_OUTPUT"
+echo "$d" >> "$CI_OUTPUT"
```

cd /srv/app && python3 /srv/ci/runner.py /srv/ci/steps/version.sh /srv/ci/steps/notes.sh

# 출력 파일은 줄 단위로 읽혀서 'changelog=$log' 는 첫 줄만 값이 되고 다음 줄은 형식 오류가 된다. 여러 줄 값은 '이름<<구분자' 로 감싼다
# 구분자가 값 안의 한 줄과 같으면 값이 거기서 잘린다(커밋 제목이 EOF 인 경우). 매번 다른 구분자를 쓴다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    3: dict(file='/srv/ci/merge-config.sh', runs=['cd /srv/ci; sh merge-config.sh config/base.json config/prod.json; echo "rc=$?"', "sed -i 's/replcas/replicas/' /srv/ci/config/prod.json", 'cd /srv/ci; for e in dev stage prod; do echo "== $e"; sh merge-config.sh config/base.json config/$e.json; done'], buttons=['cd /srv/ci; for e in dev stage prod; do echo "== $e"; sh merge-config.sh config/base.json config/$e.json; done'], desc=[('다음 규칙대로 합치게 고치세요.', '다음 규칙대로 합치도록 새로 쓰던 스크립트를 마저 채우세요.')], hint='객체 안에 객체가 들어 있으니, 안쪽도 같은 함수로 합치면 됩니다(함수가 자기를 다시 부르는 재귀). 다 채운 뒤 `prod` 를 합치면 오타가 난 키의 자리가 나옵니다.', show='cd /srv/ci; sh merge-config.sh config/base.json config/prod.json; echo "rc=$?"\n\n# prod.json 의 replcas 는 replicas 의 오타다. 키 이름만 고친다\nsed -i \'s/replcas/replicas/\' /srv/ci/config/prod.json\ncd /srv/ci; for e in dev stage prod; do echo "== $e"; sh merge-config.sh config/base.json config/$e.json; done', code=r'''
#!/bin/sh
# 사용: merge-config.sh 기본.json 환경.json > 결과.json
python3 - "$1" "$2" <<'PY'
import json, sys


def merge(base, env, path=''):
    # base 에 env 를 덮어 합친 결과를 돌려준다. path 는 지금 보고 있는 자리(예: 'db.pool.')다
    out = dict(base)
    for key, value in env.items():
        #[ 기본에 없는 키면 path + key 를 표준 에러에 찍고 1 로 끝낸다 (sys.exit 에 글자를 주면 그렇게 한다)
        #> 받아 주면 오타가 새 키로 조용히 들어가고, 고치려던 값은 기본값 그대로 쓰인다
        if key not in base:
            sys.exit(path + key)
        #]
        if value is None:
            del out[key]                      # null 이면 뺀다
        #[ 양쪽 값이 모두 객체(dict)면 merge 를 다시 불러 안쪽을 합친다. path 에는 key 와 점을 이어 준다
        #> isinstance(값, dict) 로 객체인지 본다. 함수가 자기를 다시 부르니 몇 겹이든 같은 규칙으로 합쳐진다
        elif isinstance(value, dict) and isinstance(base[key], dict):
            out[key] = merge(base[key], value, path + key + '.')
        #]
        else:
            out[key] = value                  # 그 밖의 값은 통째로 바꾼다
    return out


base = json.load(open(sys.argv[1]))
env = json.load(open(sys.argv[2]))
print(json.dumps(merge(base, env), indent=2))
PY
'''),
    4: dict(file='/srv/ci/gate.sh', runs=['mkdir -p /srv/ci/approvals/1300; echo approve | tee /srv/ci/approvals/1300/kim /srv/ci/approvals/1300/lee', 'GATE_TIMEOUT=3 sh /srv/ci/gate.sh 1300 park; echo "rc=$?"', 'GATE_TIMEOUT=3 sh /srv/ci/gate.sh 1300 kim; echo "rc=$?"'], desc=[('`gate.sh` 를 고쳐 다음을', '새로 쓰던 `gate.sh` 를 마저 채워 다음을')], code=r'''
#!/bin/sh
# 사용: gate.sh 실행번호 작성자  ->  0 승인, 1 거절, 2 시간 초과
dir=/srv/ci/approvals/$1; author=$2
limit=${GATE_TIMEOUT:-1800}
start=$(date +%s)
while true; do
  ok=0
  for f in "$dir"/*; do
    [ -f "$f" ] || continue
    user=$(basename "$f")
    #[ 작성자 본인이면 건너뛴다. approvers.txt 에 없는 사람도 건너뛴다 (줄 전체가 같을 때만: grep -x)
    #> continue 는 다음 파일로 넘어간다. -x 가 없으면 kim 이 kimsu 줄에도 걸린다
    [ "$user" = "$author" ] && continue
    grep -qx "$user" /srv/ci/approvers.txt || continue
    #]
    #[ 파일 내용이 reject 면 바로 1 로 끝내고, approve 면 ok 를 1 늘린다
    #> 거절은 승인이 몇 개든 이기므로 세지 않고 그 자리에서 끝낸다
    case $(cat "$f") in
      reject) echo "$user 이(가) 거절했습니다" >&2; exit 1 ;;
      approve) ok=$((ok + 1)) ;;
    esac
    #]
  done
  #[ ok 가 2 이상이면 0 으로 끝낸다. start 부터 limit 초가 지났으면 2 로 끝낸다
  #> 시간 제한이 없으면 아무도 보지 않은 배포가 러너를 며칠씩 붙잡는다
  [ $ok -ge 2 ] && exit 0
  [ $(( $(date +%s) - start )) -ge "$limit" ] && exit 2
  #]
  sleep 0.5
done
'''),
})

if __name__ == '__main__':
    preview(b)
