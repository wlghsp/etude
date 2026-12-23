import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1221: 배포 파이프라인 단원 158(장애 대응) 실습 — 116(push/pull 오류·인증서·빌드 로그 상황집) 뒤에 둔다.
# 근거: 2026-12-15 미들웨어 나누기 뒤 배포 파이프라인 분야 실습 비율 31%, 단원 158 은 세트 하나뿐이다. 백로그 gap_middleware.md D1(배포 전략과 롤백).
# 샌드박스 linux: 릴리스 폴더·심볼릭 링크·flock·셸 스크립트를 진짜로 다룬다. 값은 실행마다 무작위이고 정답은 /var/tmp/.lab_answer 에 남긴다(위협 모델 안).
# 비교한 세트: 116(레지스트리 push/pull·인증서·빌드 로그·태그 정리), 650:5(current 링크 전환 기본), 662:8·723:6(실패 시 롤백 스크립트 흐름),
#   796:4·1028:1(옛 릴리스를 쓰는 프로세스), 100:9·123:8·677:2(flock 으로 두 번째 실행 건너뛰기), 669:4(옛 릴리스 링크 찾기), 742:8(명령줄 비밀번호),
#   1050(저장소 비밀 유출), 82:8·92(배포 전략 퀴즈). 겹치지 않게: 배포 기록으로 "되돌릴 릴리스" 고르기(배포 뒤 되돌린 것 제외),
#   롤백한 뒤 정리 작업이 지금 릴리스를 지우는 사고, 잠금 파일 해시가 빠진 캐시 키, 두 배포가 섞이지 않게 기다리는 flock,
#   set -x 가 찍는 토큰, 이미 남은 로그(압축본 포함)의 토큰 가리기만 다룬다.


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


def py(src):
    return 'python3 -c "$(echo ' + base64.b64encode(src.encode()).decode() + ' | base64 -d)"'


A = "/srv/app"
PREP = "rm -rf /srv/app /srv/ci /srv/www /tmp/*.txt /var/tmp/.lab*; mkdir -p /srv/app /srv/ci"

# ---------------------------------------------------------------- 1. 되돌릴 릴리스 고르기
GEN1 = r'''
import random, os
r = random.SystemRandom()
n = r.randint(7, 9); day = r.randint(1, 5); rels = []
for i in range(n):
    day += 1; rels.append('202612%02d-%02d%02d' % (day, r.randint(9, 17), r.choice([0, 10, 20, 30, 40, 50])))
t = r.randint(1, n - 4)            # 돌아갈 릴리스
kind = {}
for i in range(n):
    kind[i] = 'ok' if i < t and r.random() < 0.6 else ('fail' if i < t else 'ok')
mid = list(range(t + 1, n - 1))     # t 와 최신 사이: 헬스체크 실패이거나, 통과했지만 배포 뒤 되돌린 것
r.shuffle(mid)
for k, i in enumerate(mid):
    kind[i] = 'rolledback' if k % 2 == 0 else 'fail'
kind[t] = 'ok'; kind[n - 1] = 'fail'
lines = []; good = None
for i, name in enumerate(rels):
    os.makedirs('/srv/app/releases/' + name)
    open('/srv/app/releases/%s/VERSION' % name, 'w').write('1.%d.0\n' % (20 + i))
    d, hm = name.split('-')
    ts = '2026-12-%s %s:%s' % (d[6:8], hm[:2], hm[2:])
    lines.append('%s:05 deploy release=%s version=1.%d.0 health=%s' % (ts, name, 20 + i, 'fail' if kind[i] == 'fail' else 'ok'))
    if kind[i] == 'rolledback' and good:
        lines.append('%s:05 rollback from=%s to=%s reason=error_rate_5xx' % ('2026-12-%s %02d:%s' % (d[6:8], int(hm[:2]) + 3, hm[2:]), name, good))
    if kind[i] == 'ok':
        good = name
open('/srv/app/deploy.log', 'w').write('\n'.join(lines) + '\n')
os.symlink('releases/' + rels[-1], '/srv/app/current')
open('/var/tmp/.lab_answer', 'w').write(rels[t] + '\n')
open('/var/tmp/.lab_n', 'w').write('%d\n' % n)
'''
S1 = PREP + "; " + py(GEN1)

# ---------------------------------------------------------------- 2. 정리 작업
CLEAN = '''#!/bin/sh
# 밤마다 도는 정리 작업: 최근 릴리스 3개만 남기고 지운다 (폴더 이름이 배포 시각이라 이름순 = 시간순)
cd /srv/app/releases || exit 1
ls | sort | head -n -3 | while read -r d; do
  rm -rf "$d"
done
'''
MK2 = r'''
import random, os, sys, shutil
r = random.SystemRandom()
shutil.rmtree('/srv/app/releases', ignore_errors=True)
if os.path.lexists('/srv/app/current'): os.remove('/srv/app/current')
day = r.randint(1, 9); rels = []
for i in range(8):
    day += r.randint(1, 2); rels.append('202612%02d-%02d%02d' % (day, r.randint(9, 17), r.choice([0, 15, 30, 45])))
for x in rels: os.makedirs('/srv/app/releases/' + x)
pick, absolute = int(sys.argv[1]), sys.argv[2] == 'abs'
cur = rels[pick]
os.symlink(('/srv/app/releases/' if absolute else 'releases/') + cur, '/srv/app/current')
print(' '.join(sorted(set(rels[-3:] + [cur]))))
'''
S2 = (PREP + "; " + put(f"{A}/cleanup.sh", CLEAN) + f"; chmod +x {A}/cleanup.sh; " + py(MK2) + " 2 rel >/dev/null; " + put(f"{A}/incident.txt", "어젯밤 23:00 정리 작업 뒤 서비스가 내려갔습니다.\n- 오후에 최신 릴리스에서 문제가 나서 current 를 이전 릴리스로 되돌려 두었습니다.\n- 아침에 보니 current 가 가리키는 폴더가 없습니다(링크가 깨짐).\n"))
def c2(pick, mode):
    return ("exp=$(" + py(MK2) + f" {pick} {mode}) && (cd / && sh {A}/cleanup.sh >/dev/null 2>&1); "
            f"[ \"$(ls {A}/releases | sort | tr '\\n' ' ')\" = \"$exp \" ] && [ -e {A}/current ]")

# ---------------------------------------------------------------- 3. 캐시 키
INSTALL = '''#!/bin/sh
# 사용: install.sh 잠금파일 설치폴더 — 잠금 파일에 적힌 버전대로 받아 설치한다(느린 다운로드 흉내)
mkdir -p "$2"
grep '==' "$1" | while IFS= read -r l; do : > "$2/$(echo "$l" | sed 's/==/-/')"; done
echo "install $(date +%T)" >> /srv/ci/install.log
sleep 0.3
'''
BUILD3 = '''#!/bin/sh
# 의존성 캐시를 쓰는 빌드
cd /srv/ci/app || exit 1
key="deps-${BRANCH:-main}"
cache=/srv/ci/cache/$key
if [ -d "$cache" ]; then
  echo "cache hit: $key"
else
  echo "cache miss: $key"
  /srv/ci/bin/install.sh deps.lock "$cache"
fi
rm -rf vendor && cp -r "$cache" vendor
echo "build with: $(ls vendor | tr '\\n' ' ')"
'''
LOCK_OLD = "flask==2.2.5\nredis==4.5.1\nrequests==2.28.0\n"
S3 = (PREP + "; mkdir -p /srv/ci/app /srv/ci/bin /var/tmp/.lab3; " + put('/var/tmp/.lab3/install.sh', INSTALL) + "; cp /var/tmp/.lab3/install.sh /srv/ci/bin/; chmod +x /srv/ci/bin/install.sh; "
      + put('/srv/ci/build.sh', BUILD3) + "; chmod +x /srv/ci/build.sh; " + put('/srv/ci/app/deps.lock', LOCK_OLD) + "; sh /srv/ci/build.sh >/dev/null; "
      "v=2.$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 3 + 30 )).0; sed -i \"s/^requests==.*/requests==$v/\" /srv/ci/app/deps.lock; cp /srv/ci/app/deps.lock /var/tmp/.lab3/deps.lock; "
      "sh /srv/ci/build.sh > /srv/ci/last-build.log 2>&1")
R3 = ("cp /var/tmp/.lab3/install.sh /srv/ci/bin/install.sh && chmod +x /srv/ci/bin/install.sh && cp /var/tmp/.lab3/deps.lock /srv/ci/app/deps.lock && "
      "rm -rf /srv/ci/cache && : > /srv/ci/install.log && ")
B3 = "(cd / && sh /srv/ci/build.sh >/dev/null 2>&1) && "
V3 = "[ \"$(ls /srv/ci/app/vendor | sort | tr '\\n' ' ')\" = \"$(sed 's/==/-/' /srv/ci/app/deps.lock | sort | tr '\\n' ' ')\" ] && "
N3 = lambda k: f"[ $(wc -l < /srv/ci/install.log) = {k} ]"
BUMP3 = "sed -i \"s/^redis==.*/redis==5.0.$(( 1$(date +%N) % 90 ))/\" /srv/ci/app/deps.lock && "
END3 = "; rc=$?; cp /var/tmp/.lab3/deps.lock /srv/ci/app/deps.lock; exit $rc"

# ---------------------------------------------------------------- 4. 동시 배포
COPY = '''#!/bin/sh
# 사용: copy_release.sh 버전 — 웹 폴더의 파일을 하나씩 새 버전으로 바꾼다(느린 복사 흉내)
mkdir -p /srv/www
for f in index.html app.js app.css config.json; do
  echo "$1" > /srv/www/$f
  sleep 0.2
done
'''
DEPLOY4 = '''#!/bin/sh
# 사용: deploy.sh 버전
echo "start $1" >> /srv/ci/deploy.log
/srv/ci/bin/copy_release.sh "$1"
echo "end $1" >> /srv/ci/deploy.log
'''
S4 = (PREP + "; mkdir -p /srv/ci/bin /var/tmp/.lab4; " + put('/var/tmp/.lab4/copy.sh', COPY) + "; cp /var/tmp/.lab4/copy.sh /srv/ci/bin/copy_release.sh; chmod +x /srv/ci/bin/copy_release.sh; "
      + put('/srv/ci/deploy.sh', DEPLOY4) + "; chmod +x /srv/ci/deploy.sh; (sh /srv/ci/deploy.sh v41 &) ; sleep 0.3; sh /srv/ci/deploy.sh v42; sleep 0.6")
# 준비는 ; 로 끊어 전경에서 끝내고, 배포 두 개만 & 로 띄운다(&& 로 이으면 목록 전체가 백그라운드가 된다)
C4 = ("cp /var/tmp/.lab4/copy.sh /srv/ci/bin/copy_release.sh; chmod +x /srv/ci/bin/copy_release.sh; : > /srv/ci/deploy.log; n=$(date +%N); "
      "(cd / && sh /srv/ci/deploy.sh a$n >/dev/null 2>&1) & p1=$!; sleep 0.1; (cd / && sh /srv/ci/deploy.sh b$n >/dev/null 2>&1) & p2=$!; "
      "wait $p1; r1=$?; wait $p2; r2=$?; ")

# ---------------------------------------------------------------- 5. set -x 와 토큰
NOTIFY = '''#!/bin/sh
# 사용: notify [--token 토큰] 메시지
# --token 을 주지 않으면 환경 변수 DEPLOY_TOKEN 을 쓴다
tok=""
if [ "$1" = --token ]; then tok=$2; shift 2; fi
[ -n "$tok" ] || tok=$DEPLOY_TOKEN
[ -n "$tok" ] || { echo "notify: no token" >&2; exit 2; }
printf '%s' "$tok" | sha256sum | cut -d' ' -f1 > /var/tmp/.notify_got
echo "notified: $*"
'''
REL5 = '''#!/bin/sh
# 릴리스 알림 단계. CI 가 환경 변수 DEPLOY_TOKEN 을 넣어 준다
set -x
VERSION=$1
echo "releasing $VERSION"
/srv/ci/bin/notify --token "$DEPLOY_TOKEN" "released $VERSION"
echo "done"
'''
LOG5 = '''+ VERSION=3.4.1
+ echo releasing 3.4.1
releasing 3.4.1
+ /srv/ci/bin/notify --token dpl_Q8f2kLmN0pRsT4uVwXyZ1a2B released 3.4.1
notified: released 3.4.1
+ echo done
done
'''
S5 = (PREP + "; mkdir -p /srv/ci/bin /srv/ci/logs /var/tmp/.lab5; " + put('/var/tmp/.lab5/notify', NOTIFY) + "; cp /var/tmp/.lab5/notify /srv/ci/bin/notify; chmod +x /srv/ci/bin/notify; "
      + put('/srv/ci/release.sh', REL5) + "; chmod +x /srv/ci/release.sh; " + put('/srv/ci/logs/release-88.log', LOG5))
C5 = ("cp /var/tmp/.lab5/notify /srv/ci/bin/notify && chmod +x /srv/ci/bin/notify && rm -f /var/tmp/.notify_got && n=$(date +%N) && tok=dpl_$(od -An -tx1 -N12 /dev/urandom | tr -d ' \\n') && "
      "out=$(cd / && DEPLOY_TOKEN=$tok sh /srv/ci/release.sh 9.9.$n 2>&1); rc=$?; ")

# ---------------------------------------------------------------- 6. 남은 로그의 토큰 가리기
GEN6 = r'''
import random, os, re, gzip, hashlib, string
r = random.SystemRandom()
A = string.ascii_letters + string.digits
tok = lambda: 'dpl_' + ''.join(r.choice(A) for _ in range(24))
os.makedirs('/srv/ci/logs', exist_ok=True)
ans = []
for k in range(100, 106):
    t = tok(); t2 = tok()
    lines = ['Started by timer', '[Pipeline] sh', '+ VERSION=3.%d.0' % k,
             '+ /srv/ci/bin/notify --token %s released 3.%d.0' % (t, k),
             'notified: released 3.%d.0' % k,
             '+ curl -s -H "Authorization: Bearer %s" https://deploy.example.com/api/v1/releases' % t,
             '{"status":"ok","id":%d}' % (5000 + k),
             '+ echo "token file: /run/secrets/dpl_token_file"', 'token file: /run/secrets/dpl_token_file',
             '+ export DEPLOY_TOKEN=%s' % t2, 'deploy profile: dpl_v2 (cache: dpl_cache)', 'Finished: SUCCESS']
    mid = lines[2:11]; r.shuffle(mid); lines[2:11] = mid
    text = '\n'.join(lines) + '\n'
    exp = re.sub(r'dpl_[A-Za-z0-9]{24}(?![A-Za-z0-9])', 'dpl_****', text)
    name = 'build-%d.log' % k
    if k == 100:
        name += '.gz'; open('/srv/ci/logs/' + name, 'wb').write(gzip.compress(text.encode()))
    else:
        open('/srv/ci/logs/' + name, 'w').write(text)
    ans.append('%s %s' % (name, hashlib.sha256(exp.encode()).hexdigest()))
open('/var/tmp/.lab_answer', 'w').write('\n'.join(ans) + '\n')
'''
S6 = PREP + "; " + py(GEN6)
C6 = ("[ -s /var/tmp/.lab_answer ] && [ \"$(ls /srv/ci/logs | sort | tr '\\n' ' ')\" = \"$(cut -d' ' -f1 /var/tmp/.lab_answer | sort | tr '\\n' ' ')\" ] && "
      "while read -r f h; do case $f in *.gz) c=$(zcat /srv/ci/logs/$f 2>/dev/null | sha256sum);; *) c=$(sha256sum < /srv/ci/logs/$f);; esac; "
      "[ \"${c%% *}\" = \"$h\" ] || exit 1; done < /var/tmp/.lab_answer")

b = SetBuilder(1221, '배포 장애 손연습: 되돌릴 릴리스 고르기, 롤백한 릴리스를 지운 정리 작업, 옛 의존성을 주는 캐시, 섞이는 동시 배포, 로그에 찍힌 토큰',
               '배포 뒤에 생기는 장애를 진짜 릴리스 폴더·심볼릭 링크·잠금·셸 스크립트로 직접 고쳐 봅니다. 배포 기록을 읽어 되돌릴 릴리스를 고르고, 롤백한 릴리스를 지우는 정리 작업을 고치고, '
               '옛 의존성을 계속 주는 빌드 캐시의 키를 바로잡고, 동시에 돈 두 배포가 섞이지 않게 하고, 로그에 찍힌 배포 토큰을 막고 가립니다.',
               'linux', '배포 파이프라인', 158, 141, '🚑',
               [{"title": "GNU coreutils: ln (심볼릭 링크)", "url": "https://www.gnu.org/software/coreutils/manual/html_node/ln-invocation.html"},
                {"title": "flock(1)", "url": "https://man7.org/linux/man-pages/man1/flock.1.html"},
                {"title": "GitHub Actions: 의존성 캐시 키(hashFiles)", "url": "https://docs.github.com/en/actions/using-workflows/caching-dependencies-to-speed-up-workflows"},
                {"title": "Martin Fowler: BlueGreenDeployment", "url": "https://martinfowler.com/bliki/BlueGreenDeployment.html"}], 1221)
b.use_case = '배포가 잘못됐을 때 어디로 되돌릴지 고르고, 롤백·캐시·동시 배포·로그 유출처럼 파이프라인이 만든 사고를 직접 고칠 수 있어요.'

# 1
b.nt('배포 기록을 읽고 되돌릴 릴리스 고르기',
     f'방금 배포한 릴리스가 헬스체크에 실패했습니다. 서비스는 `{A}/current`(심볼릭 링크)를 거쳐 `{A}/releases/<배포시각>` 폴더를 씁니다. 배포 기록은 `{A}/deploy.log` 입니다.\n\n'
     '`current` 를 **헬스체크를 통과했고, 그 뒤에 문제로 되돌려진 적도 없는 가장 최근 릴리스**로 바꾸세요. `current` 는 계속 링크여야 하고, 릴리스 폴더는 하나도 지우지 않습니다(망가진 릴리스도 원인 분석용으로 남깁니다).',
     '기록에는 `deploy ... health=` 줄과, 배포 뒤 오류가 늘어 되돌린 `rollback from=` 줄이 있습니다. 링크를 바꾸는 것은 `ln -sfn 대상 링크` 입니다(`-n` 이 없으면 링크가 가리키는 폴더 안에 새 링크가 생깁니다).',
     f"cd {A}\ncat deploy.log\nls releases\nreadlink current\n"
     "bad=$(sed -n 's/.*rollback from=\\([^ ]*\\).*/\\1/p' deploy.log)\n"
     "t=$(grep ' deploy ' deploy.log | grep 'health=ok' | sed 's/.*release=\\([^ ]*\\).*/\\1/' | grep -vxF \"$bad\" | tail -n 1)\necho \"$t\"\n"
     "ln -sfn releases/$t current\nreadlink current; cat current/VERSION\n\n"
     "# 헬스체크를 통과했어도 배포 뒤 오류율이 올라 되돌린 릴리스는 '좋은 릴리스' 가 아니다. 되돌릴 곳은 기록 전체를 보고 고른다\n"
     "# 링크를 끊김 없이 바꾸려면 새 링크를 임시 이름으로 만든 뒤 mv -T 로 바꿔치기한다(rename 은 한 번에 일어난다)",
     S1,
     [chk('current 가 링크이고, 알맞은 릴리스를 가리킨다', f'[ -s /var/tmp/.lab_answer ] && [ -L {A}/current ] && [ "$(readlink -f {A}/current)" = "{A}/releases/$(cat /var/tmp/.lab_answer)" ]'),
      chk('릴리스 폴더를 하나도 지우지 않았다', f'[ "$(ls {A}/releases | wc -l)" = "$(cat /var/tmp/.lab_n)" ]')])

# 2
b.nt('롤백해 둔 릴리스를 지워 버린 정리 작업',
     f'`{A}/incident.txt` 를 읽어 보세요. 밤마다 도는 정리 작업 `{A}/cleanup.sh` 는 "가장 최근 릴리스 3개" 만 남기고 지웁니다. 그런데 이전 릴리스로 롤백해 둔 날에는 '
     '`current` 가 가리키는 릴리스가 최근 3개 안에 들지 않아 지워졌습니다.\n\n'
     '`cleanup.sh` 를 고쳐 **최근 3개와, `current` 가 가리키는 릴리스**를 남기고 나머지만 지우게 하세요. `current` 는 `releases/이름` 같은 상대 경로로도, `/srv/app/releases/이름` 같은 절대 경로로도 걸려 있을 수 있습니다. '
     '채점은 릴리스 폴더를 새로 만들고 `current` 를 여러 곳에 걸어 놓은 뒤 어느 폴더에서든 `sh /srv/app/cleanup.sh` 로 돌려 봅니다.',
     '링크가 실제로 가리키는 폴더는 `readlink -f` 로, 그 폴더 이름만은 `basename` 으로 얻습니다. 지울 후보에서 그 이름을 빼면 됩니다.',
     f"cat > {A}/cleanup.sh <<'EOF'\n#!/bin/sh\ncd /srv/app/releases || exit 1\nkeep=$(basename \"$(readlink -f /srv/app/current)\")\n"
     "ls | sort | head -n -3 | while read -r d; do\n  [ \"$d\" = \"$keep\" ] && continue\n  rm -rf \"$d\"\ndone\nEOF\nls /srv/app/releases; readlink /srv/app/current\n\n"
     "# 정리 작업이 '지금 쓰는 것' 을 몰라서 생기는 사고다. 지우기 전에 사용 중인 것(링크 대상, 돌고 있는 프로세스)을 먼저 빼고 남은 것만 지운다\n"
     "# 롤백할 곳도 남겨야 하므로 보통 '지금 것 + 직전 몇 개' 를 남긴다",
     S2,
     [chk('롤백해 둔 옛 릴리스가 지워지지 않는다', c2(2, 'rel')),
      chk('절대 경로로 걸린 옛 릴리스도 지워지지 않는다', c2(0, 'abs')),
      chk('current 가 최신이면 최근 3개만 남는다', c2(7, 'rel'))])

# 3
b.nt('잠금 파일을 바꿨는데 옛 의존성으로 빌드된다',
     '`/srv/ci/app/deps.lock` 의 `requests` 버전을 올렸는데, 빌드(`/srv/ci/build.sh`)는 여전히 옛 버전으로 됩니다(`/srv/ci/last-build.log`). 빌드는 설치한 의존성을 `/srv/ci/cache/<키>` 에 보관해 두고 '
     '같은 키면 다시 설치하지 않습니다.\n\n'
     '`build.sh` 의 캐시 키를 고쳐 다음이 되게 하세요.\n\n- 잠금 파일 내용이 같으면 캐시를 다시 쓴다(설치를 다시 하지 않는다)\n- 잠금 파일 내용이 바뀌면 새로 설치한다\n'
     '- 바꿨던 잠금 파일을 예전 내용으로 되돌리면, 예전에 만들어 둔 캐시를 다시 쓴다\n\n'
     '설치 프로그램 `/srv/ci/bin/install.sh` 는 고치지 마세요(설치할 때마다 `/srv/ci/install.log` 에 한 줄 남깁니다). 채점은 캐시를 비우고 잠금 파일을 바꿔 가며 빌드를 여러 번 돌립니다.',
     '지금 키가 무엇으로 만들어지는지 보세요. 내용이 한 글자라도 바뀌면 값이 달라지고, 같으면 늘 같은 값이 나오는 것이 해시(`sha256sum`)입니다.',
     "cat /srv/ci/last-build.log; cat /srv/ci/app/deps.lock\n"
     "sed -i 's|^key=.*|key=\"deps-$(sha256sum deps.lock \\| cut -c1-16)\"|' /srv/ci/build.sh\ngrep '^key=' /srv/ci/build.sh\nsh /srv/ci/build.sh; sh /srv/ci/build.sh\n\n"
     "# 브랜치 이름만으로 만든 키는 의존성이 바뀌어도 그대로라 옛 캐시를 계속 준다. CI 의 캐시 키는 보통 '운영체제 + 잠금 파일 해시' 로 짓는다(GitHub Actions 의 hashFiles)\n"
     "# 의심스러우면 캐시를 지우고 다시 빌드해 차이가 사라지는지 본다",
     S3,
     [chk('잠금 파일이 같으면 캐시를 다시 쓴다', R3 + B3 + V3 + B3 + V3 + N3(1) + END3),
      chk('잠금 파일이 바뀌면 새로 설치해 새 버전으로 빌드한다', R3 + B3 + BUMP3 + B3 + V3 + N3(2) + END3),
      chk('예전 잠금 파일로 되돌리면 예전 캐시를 다시 쓴다', R3 + B3 + BUMP3 + B3 + "cp /var/tmp/.lab3/deps.lock /srv/ci/app/deps.lock && " + B3 + V3 + N3(2) + END3)])

# 4
b.nt('두 파이프라인이 동시에 배포해 파일이 섞였다',
     '두 브랜치의 파이프라인이 거의 동시에 `sh /srv/ci/deploy.sh 버전` 을 돌려서 `/srv/www` 에 `v41` 과 `v42` 파일이 섞였습니다(`cat /srv/www/*`, `/srv/ci/deploy.log`).\n\n'
     '`deploy.sh` 를 고쳐, 배포가 동시에 시작되면 **뒤에 온 배포가 앞 배포가 끝날 때까지 기다렸다가** 이어서 하게 하세요.\n\n'
     '- 두 배포 모두 성공(종료 코드 0)으로 끝나야 한다(뒤에 온 것을 건너뛰면 안 된다)\n- `deploy.log` 에서 한 배포의 `start`~`end` 사이에 다른 배포가 끼지 않는다\n'
     '- 끝나면 `/srv/www` 의 파일은 모두 마지막에 끝난 배포의 버전이다\n\n'
     '복사 프로그램 `/srv/ci/bin/copy_release.sh` 는 고치지 마세요. `flock 잠금파일 명령` 은 잠금 파일에 잠금을 걸고 명령을 실행합니다. 이미 잠겨 있으면 풀릴 때까지 기다립니다(`-n` 을 주면 기다리지 않고 실패합니다).',
     '`start` 를 적는 순간부터 `end` 를 적을 때까지 전체가 잠금 안에 있어야 합니다. `man flock` 의 예에 스크립트 전체에 잠금을 거는 방법도 있습니다.',
     "cat /srv/ci/deploy.log; cat /srv/www/*\ncat > /srv/ci/deploy.sh <<'EOF'\n#!/bin/sh\n# 사용: deploy.sh 버전\nexec 9>/srv/ci/deploy.lock\nflock -w 120 9 || { echo 'lock timeout' >&2; exit 1; }\n"
     "echo \"start $1\" >> /srv/ci/deploy.log\n/srv/ci/bin/copy_release.sh \"$1\"\necho \"end $1\" >> /srv/ci/deploy.log\nEOF\n"
     ": > /srv/ci/deploy.log; sh /srv/ci/deploy.sh v43 & sh /srv/ci/deploy.sh v44; wait; cat /srv/ci/deploy.log /srv/www/*\n\n"
     "# exec 9>파일 로 잠금 파일을 열어 두고 flock 9 로 잠그면, 스크립트가 끝날 때(파일이 닫힐 때) 잠금이 풀린다\n"
     "# 같은 대상에 배포하는 작업은 한 번에 하나만 돌아야 한다. Jenkins 의 lock(resource), GitHub Actions 의 concurrency 가 같은 일을 한다\n"
     "# 기다리게 할지(flock), 건너뛰게 할지(flock -n), 앞 것을 취소할지는 상황에 따라 고른다. 배포는 보통 기다리게 하고 제한 시간(-w)을 둔다",
     S4,
     [chk('두 배포가 모두 성공하고, 기록이 섞이지 않고, 웹 폴더가 마지막 배포의 버전이다',
          C4 + "[ $r1 = 0 ] && [ $r2 = 0 ] && [ $(wc -l < /srv/ci/deploy.log) = 4 ] && x=$(sed -n '1s/^start //p' /srv/ci/deploy.log) && y=$(sed -n '3s/^start //p' /srv/ci/deploy.log) && "
          "[ -n \"$x\" ] && [ -n \"$y\" ] && [ \"$x\" != \"$y\" ] && [ \"$(sed -n 2p /srv/ci/deploy.log)\" = \"end $x\" ] && [ \"$(sed -n 4p /srv/ci/deploy.log)\" = \"end $y\" ] && "
          "echo \"$x $y\" | grep -q a$n && echo \"$x $y\" | grep -q b$n && [ \"$(cat /srv/www/* | sort -u)\" = \"$y\" ]")])

# 5
b.nt('set -x 가 배포 토큰을 로그에 찍는다',
     '릴리스 알림 단계 `/srv/ci/release.sh` 는 디버깅을 위해 `set -x` 로 실행하는 명령을 모두 로그에 찍습니다. 그 바람에 배포 토큰이 빌드 로그에 그대로 남았습니다(`/srv/ci/logs/release-88.log`). '
     'CI 는 토큰을 환경 변수 `DEPLOY_TOKEN` 으로 넣어 줍니다.\n\n'
     '`release.sh` 를 고쳐 **로그(표준 출력·표준 에러)에 토큰이 찍히지 않게** 하세요.\n\n- 알림 프로그램 `/srv/ci/bin/notify` 는 지금처럼 올바른 토큰을 받아야 한다(고치지 마세요. 사용법은 파일 머리 주석)\n'
     '- 디버깅용 명령 기록(`+ ...` 줄)은 계속 남아야 한다\n- `releasing 버전` 과 `notified: released 버전` 도 지금처럼 찍힌다\n\n'
     '채점은 무작위 토큰을 넣어 `sh /srv/ci/release.sh 버전` 으로 돌립니다.',
     '`set -x` 는 명령을 실행하기 전에 변수를 모두 펼친 모습을 찍습니다. 토큰을 명령의 인자로 넘기는 한 찍힐 수밖에 없습니다. notify 의 머리 주석에 토큰을 받는 다른 길이 있습니다.',
     "head -3 /srv/ci/bin/notify\nsed -i 's|/srv/ci/bin/notify --token \"$DEPLOY_TOKEN\" |/srv/ci/bin/notify |' /srv/ci/release.sh\ncat /srv/ci/release.sh\n"
     "DEPLOY_TOKEN=dpl_test123 sh /srv/ci/release.sh 1.0.0 2>&1 | grep -c dpl_test123    # 0 이어야 한다\n\n"
     "# 비밀은 명령줄 인자로 넘기지 않는다. set -x 로그뿐 아니라 ps 로 같은 서버의 다른 사용자에게도 보인다. 환경 변수나 파일(권한 600)로 넘긴다\n"
     "# 'export TOKEN=$DEPLOY_TOKEN' 이나 'printf %s \"$DEPLOY_TOKEN\" > 파일' 도 set -x 가 펼친 값을 찍는다. 그 부분만 { set +x; } 2>/dev/null 로 감추는 방법도 있다",
     S5,
     [chk('토큰이 로그에 찍히지 않는다', C5 + "[ $rc = 0 ] && ! echo \"$out\" | grep -qF \"$tok\""),
      chk('알림 프로그램이 올바른 토큰을 받는다', C5 + "[ $rc = 0 ] && [ \"$(cat /var/tmp/.notify_got 2>/dev/null)\" = \"$(printf '%s' \"$tok\" | sha256sum | cut -d' ' -f1)\" ] && echo \"$out\" | grep -qx \"notified: released 9.9.$n\""),
      chk('명령 기록과 릴리스 메시지는 남는다', C5 + "echo \"$out\" | grep -q '^+ ' && echo \"$out\" | grep -qx \"releasing 9.9.$n\"")])

# 6
b.nt('이미 남은 빌드 로그에서 토큰 가리기',
     '`/srv/ci/logs` 의 빌드 로그(압축해 둔 `.gz` 포함)에 배포 토큰이 여러 모양으로 남아 있습니다. 토큰은 모두 `dpl_` 뒤에 영문·숫자 **24자**가 붙은 모양입니다. 토큰은 폐기했지만 로그를 공유해야 해서 가리려 합니다.\n\n'
     '모든 로그에서 토큰을 `dpl_****` 로 바꾸세요. 그 밖의 내용(토큰이 아닌 `dpl_...` 글자 포함)은 한 글자도 바뀌면 안 되고, 파일 이름도 그대로이며, 압축 파일은 압축된 채로 남아야 합니다.',
     '`grep -o \'dpl_[A-Za-z0-9]*\'` 로 어떤 모양들이 있는지 먼저 보세요. `sed -E` 에서 `{24}` 로 글자 수를 정할 수 있습니다. 압축 파일은 `zcat` 으로 읽어 고친 뒤 다시 `gzip` 으로 묶습니다.',
     "cd /srv/ci/logs\nzcat -f * | grep -o 'dpl_[A-Za-z0-9]*' | sort | uniq -c | sort -n | head\n"
     "sed -i -E 's/dpl_[A-Za-z0-9]{24}/dpl_****/g' *.log\n"
     "for f in *.gz; do zcat \"$f\" | sed -E 's/dpl_[A-Za-z0-9]{24}/dpl_****/g' | gzip > \"$f.new\" && mv \"$f.new\" \"$f\"; done\n"
     "zcat -f * | grep -c 'dpl_[A-Za-z0-9]\\{24\\}'    # 0\n\n"
     "# 로그를 가려도 토큰은 이미 새 나간 것으로 본다. 먼저 폐기(로테이션)하고, 가리기는 그 다음이다\n"
     "# 로그 수집 시스템(ES 등)으로 이미 보낸 사본이 있으면 거기서도 지워야 한다. 처음부터 찍히지 않게 하는 것이 가장 싸다(실습 5)",
     S6,
     [chk('모든 로그의 토큰만 가려졌고 나머지는 그대로다', C6)])

b.choice('열 이름을 바꾼 릴리스를 되돌릴 때',
         '새 릴리스는 `ALTER TABLE orders CHANGE addr address VARCHAR(200)` 마이그레이션을 함께 적용했습니다. 배포 뒤 오류가 늘어 `current` 링크를 이전 릴리스로 되돌렸는데, 이번에는 이전 릴리스가 `Unknown column \'addr\'` 로 실패합니다. 다음부터 이런 일을 막는 방법으로 가장 알맞은 것은?',
         '이전 앱과 새 앱이 같은 DB 를 동시에 또는 번갈아 쓸 수 있어야 롤백이 됩니다.',
         ['새 열을 더해 두 버전이 함께 쓰게 하고, 옛 열은 다음 릴리스에서 지운다',
          '롤백할 때는 링크를 바꾸기 전에 DB 를 마지막 백업으로 먼저 되돌려 둔다',
          '마이그레이션은 앱 배포가 다 끝난 뒤 별도 작업으로 한 번에 적용한다',
          '이전 릴리스 폴더에도 같은 마이그레이션을 넣어 다시 한 번 배포한다'], 0,
         '앱은 링크 하나로 되돌릴 수 있어도 DB 스키마는 함께 되돌아가지 않습니다. 그래서 스키마 변경을 "넓히기(expand) → 옮기기 → 좁히기(contract)" 로 나눕니다. 새 열을 더하고 두 열을 함께 쓰는 동안에는 이전 앱으로 돌아가도 동작하고, '
         '옛 열은 롤백할 일이 없어진 다음 릴리스에서 지웁니다. 백업으로 되돌리면 그 사이 들어온 주문을 잃습니다. 마이그레이션을 나중에 한 번에 적용해도 이전 앱이 쓰는 열이 사라지는 것은 같고, 이전 릴리스에 같은 변경을 넣으면 이전 앱 코드가 여전히 옛 열을 찾습니다.')

b.fill('끊김 없이 current 링크 바꿔치기',
       '`ln -sfn` 은 옛 링크를 지운 뒤 새로 만들어서, 아주 짧은 순간 `current` 가 없는 때가 생길 수 있습니다. 새 링크를 임시 이름으로 만든 뒤 한 번에 바꿔치기하려 합니다. 빈칸에 들어갈 옵션은?',
       '목적지가 폴더(를 가리키는 링크)라도 그 안으로 옮기지 말고, 목적지 자체를 바꿔치기하게 하는 옵션입니다.',
       'ln -s releases/20261215-1030 current.tmp && mv {0} current.tmp current',
       ['-T', '-f', '-n', '-b'], [0],
       '`mv -T` 는 목적지를 늘 "파일 하나" 로 보고 rename 한 번으로 바꿔치기합니다. rename 은 한 번에 일어나므로 `current` 가 없는 순간이 생기지 않습니다. `-T` 가 없으면 `current` 가 폴더를 가리키는 링크라서 `current.tmp` 가 그 폴더 **안으로** 옮겨집니다. '
       '`-f` 는 덮어쓸지 묻지 않는 옵션이고, `-n` 은 덮어쓰지 않는 옵션, `-b` 는 덮어쓰기 전에 백업을 남기는 옵션입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/app
readlink current
cat deploy.log

# 아래에서부터 health=ok 인 배포를 찾되, rollback from= 에 나온 릴리스는 건너뛴다.
# 그렇게 처음 만나는 것이 20261207-0900 다. 이미 링크가 있으니 -n 을 붙여 링크 자체를 바꾼다
ln -sfn releases/20261207-0900 current
readlink current; cat current/VERSION

# 헬스체크를 통과했어도 배포 뒤 오류율이 올라 되돌린 릴리스는 '좋은 릴리스' 가 아니다. 되돌릴 곳은 기록 전체를 보고 고른다
# 링크를 끊김 없이 바꾸려면 새 링크를 임시 이름으로 만든 뒤 mv -T 로 바꿔치기한다(rename 은 한 번에 일어난다)''',
    2: '''# current 가 가리키는 폴더 이름을 구해 두고, 지울 차례가 오면 건너뛴다.
# readlink -f 는 상대 경로 링크든 절대 경로 링크든 끝까지 따라간 진짜 경로를 준다
```edit /srv/app/cleanup.sh
 cd /srv/app/releases || exit 1
+keep=$(basename "$(readlink -f /srv/app/current)")
 ls | sort | head -n -3 | while read -r d; do
+  [ "$d" = "$keep" ] && continue
   rm -rf "$d"
```

ls /srv/app/releases; readlink /srv/app/current

# 정리 작업이 '지금 쓰는 것' 을 몰라서 생기는 사고다. 지우기 전에 사용 중인 것(링크 대상, 돌고 있는 프로세스)을 먼저 빼고 남은 것만 지운다
# 롤백할 곳도 남겨야 하므로 보통 '지금 것 + 직전 몇 개' 를 남긴다''',
    3: '''# 로그의 캐시 키가 브랜치 이름뿐이라, 잠금 파일이 바뀌어도 같은 캐시를 쓴다
cat /srv/ci/last-build.log; cat /srv/ci/app/deps.lock

# 잠금 파일의 내용(해시)을 키로 쓰면 내용이 바뀔 때만 키가 바뀐다
```edit /srv/ci/build.sh
 cd /srv/ci/app || exit 1
-key="deps-${BRANCH:-main}"
+key="deps-$(sha256sum deps.lock | cut -c1-16)"
 cache=/srv/ci/cache/$key
```

sh /srv/ci/build.sh
sh /srv/ci/build.sh

# 브랜치 이름만으로 만든 키는 의존성이 바뀌어도 그대로라 옛 캐시를 계속 준다. CI 의 캐시 키는 보통 '운영체제 + 잠금 파일 해시' 로 짓는다(GitHub Actions 의 hashFiles)
# 의심스러우면 캐시를 지우고 다시 빌드해 차이가 사라지는지 본다''',
    4: '''cat /srv/ci/deploy.log; cat /srv/www/*

# 잠금 파일을 9번으로 열어 두고 그 번호를 잠근다. 먼저 잠근 배포가 있으면 끝날 때까지 여기서 기다리고,
# 스크립트가 끝나면 파일이 닫히면서 잠금도 풀린다
```edit /srv/ci/deploy.sh
 # 사용: deploy.sh 버전
+exec 9>/srv/ci/deploy.lock
+flock 9
 echo "start $1" >> /srv/ci/deploy.log
```

sh /srv/ci/deploy.sh v43 & sh /srv/ci/deploy.sh v44; wait; tail -n 4 /srv/ci/deploy.log; cat /srv/www/*

# exec 9>파일 로 잠금 파일을 열어 두고 flock 9 로 잠그면, 스크립트가 끝날 때(파일이 닫힐 때) 잠금이 풀린다
# 같은 대상에 배포하는 작업은 한 번에 하나만 돌아야 한다. Jenkins 의 lock(resource), GitHub Actions 의 concurrency 가 같은 일을 한다
# 기다리게 할지(flock), 건너뛰게 할지(flock -n), 앞 것을 취소할지는 상황에 따라 고른다. 배포는 보통 기다리게 하고 제한 시간(-w)을 둔다''',
    5: '''# notify 는 --token 대신 환경 변수 DEPLOY_TOKEN 도 읽는다
head -n 5 /srv/ci/bin/notify

# CI 가 이미 환경 변수로 넣어 주니 인자에서 빼기만 하면 된다
```edit /srv/ci/release.sh
 echo "releasing $VERSION"
-/srv/ci/bin/notify --token "$DEPLOY_TOKEN" "released $VERSION"
+/srv/ci/bin/notify "released $VERSION"
 echo "done"
```

DEPLOY_TOKEN=dpl_test123 sh /srv/ci/release.sh 1.0.0

# 비밀은 명령줄 인자로 넘기지 않는다. set -x 로그뿐 아니라 ps 로 같은 서버의 다른 사용자에게도 보인다. 환경 변수나 파일(권한 600)로 넘긴다
# 'export TOKEN=$DEPLOY_TOKEN' 이나 'printf %s "$DEPLOY_TOKEN" > 파일' 도 set -x 가 펼친 값을 찍는다. 그 부분만 { set +x; } 2>/dev/null 로 감추는 방법도 있다''',
    6: EX + '''cd /srv/ci/logs; ls

# {24} 는 앞의 글자가 정확히 24번 이어진다는 뜻이다. 더 짧은 dpl_ 글자는 건드리지 않는다
sed -i -E 's/dpl_[A-Za-z0-9]{24}/dpl_****/g' *.log

# 압축한 로그는 풀어서 바꾸고 다시 압축한다
gunzip build-100.log.gz
sed -i -E 's/dpl_[A-Za-z0-9]{24}/dpl_****/g' build-100.log
gzip build-100.log

# 남은 dpl_ 글자를 모두 눈으로 확인한다
zcat -f * | grep -o 'dpl_[A-Za-z0-9*]*' | sort | uniq -c

# 로그를 가려도 토큰은 이미 새 나간 것으로 본다. 먼저 폐기(로테이션)하고, 가리기는 그 다음이다
# 로그 수집 시스템(ES 등)으로 이미 보낸 사본이 있으면 거기서도 지워야 한다. 처음부터 찍히지 않게 하는 것이 가장 싸다(실습 5)'''
})

if __name__ == '__main__':
    preview(b)
