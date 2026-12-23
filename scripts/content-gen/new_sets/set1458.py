import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1458: 배포 파이프라인 단원 158(장애 대응) 실습 2 — 1221(배포 장애 손연습) 뒤에 둔다. 실습 5개 + 객관식 1 + 빈칸 1.
# 근거: 단원 158 은 116(상황집 퀴즈)·1221(실습)·1232(GitOps 드리프트) 셋뿐이고, 1221 은 릴리스 폴더·링크·캐시·동시 배포·토큰을 다뤘다.
#   이 세트는 "파이프라인 스크립트 자체가 만든 사고" 를 진짜 git 저장소와 sh(dash) 스크립트로 다룬다.
# 샌드박스 linux(etude-linux): git 2.34, dash, bash, python3. 원격은 file:// 맨 저장소(bare). 정답 계산용 생성기는 /var/tmp/.lab* 에 둔다(위협 모델 안).
# 비교한 세트: 1220(바뀐 서비스 목록·병렬 단계 wait·커밋 해시 결과물·얕은 복제의 diff 실패 퀴즈), 1221(캐시 키·flock·set -x 토큰),
#   1367(GitOps revert·승격), 1041·1109(레지스트리 태그), 715:4(export-subst 로 describe 새기기), 491:4·168:7·326:5(describe 읽기),
#   53:9·477:1·697:7(충돌 해결하기), 479:4·197:8(set -eu 기초, :- 기본값), 648:8·677:6·718:6(bash 의 pipefail·PIPESTATUS), 723:6(set -e 단계 실패).
# 새 각도(겹치지 않게): 얕은 clone 에서 태그를 못 찾아 "0.0.0-dev" 로 몰래 빌드되는 버전 계산(실패를 숨기는 대체값까지),
#   다시 쓰는 작업 폴더가 강제 push 뒤 옛 커밋·남은 찌꺼기를 빌드하는 사고(요청한 커밋 그대로 빌드),
#   충돌 표식이 커밋된 설정을 배포 전에 막는 사전 검사(맨 저장소에서 커밋 내용 검사, 비슷한 글자는 통과),
#   변수가 빠져 엉뚱한 폴더를 지운 배포의 복구와 "빈 값" 까지 막는 검사(set -u 만으로는 안 됨),
#   CI 가 sh(dash) 로 돌려 pipefail 을 쓸 수 없는 배포 단계의 실패 전달.


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


GITCFG = ("git config --global user.email ci@example.com; git config --global user.name CI; git config --global init.defaultBranch main; "
          "git config --global advice.detachedHead false")
R = "r() { od -An -tu2 -N2 /dev/urandom | tr -d ' '; }\n"

# ---------------------------------------------------------------- 1. 얕은 clone 과 버전 계산
MK1 = R + '''set -e
rm -rf /srv/ci/origin.git /tmp/.mk1; mkdir -p /tmp/.mk1; cd /tmp/.mk1
git init -q -b main .
m=$(( $(r) % 7 + 3 ))
printf 'print("shop")\\n' > app.py; git add -A; git commit -qm init
i=0; while [ $i -lt $(( $(r) % 3 + 2 )) ]; do echo "# a$i $(r)" >> app.py; git commit -qam "fix a$i"; i=$((i+1)); done
[ "$1" = notag ] || git tag -a v1.$((m-1)).0 -m "release 1.$((m-1)).0"
i=0; while [ $i -lt $(( $(r) % 4 + 2 )) ]; do echo "# b$i $(r)" >> app.py; git commit -qam "feat b$i"; i=$((i+1)); done
[ "$1" = notag ] || git tag -a v1.$m.0 -m "release 1.$m.0"
i=0; while [ $i -lt $(( $(r) % 6 + 2 )) ]; do echo "# c$i $(r)" >> app.py; git commit -qam "change c$i"; i=$((i+1)); done
git clone -q --bare . /srv/ci/origin.git
cd /; rm -rf /tmp/.mk1
'''
PIPE1 = '''#!/bin/sh
# CI 가 main 에 커밋이 들어올 때마다 sh /srv/ci/pipeline.sh 로 돌리는 빌드
set -e
rm -rf /srv/ci/work
git clone -q --depth 1 file:///srv/ci/origin.git /srv/ci/work   # 빨리 받으려고 마지막 커밋만
cd /srv/ci/work
VERSION=$(git describe --tags 2>/dev/null || echo 0.0.0-dev)
echo "$VERSION" > VERSION
mkdir -p /srv/ci/dist
tar czf /srv/ci/dist/app-$VERSION.tar.gz --exclude=.git .
echo "built app-$VERSION"
'''
S1 = ("rm -rf /srv/ci /var/tmp/.lab1; mkdir -p /srv/ci /var/tmp/.lab1; " + GITCFG + "; " + put('/var/tmp/.lab1/mk.sh', MK1) + "; sh /var/tmp/.lab1/mk.sh; "
      + put('/srv/ci/pipeline.sh', PIPE1) + "; chmod +x /srv/ci/pipeline.sh; sh /srv/ci/pipeline.sh > /srv/ci/last-build.log 2>&1")
X1 = ("mkdir -p /tmp/.c1 && rm -rf /tmp/.c1/x && mkdir /tmp/.c1/x && tar xzf \"/srv/ci/dist/app-$exp.tar.gz\" -C /tmp/.c1/x && "
      "[ \"$(cat /tmp/.c1/x/VERSION)\" = \"$exp\" ]")
C1A = ("sh /var/tmp/.lab1/mk.sh && rm -rf /srv/ci/dist && exp=$(git -C /srv/ci/origin.git describe --tags main) && "
       "(cd / && sh /srv/ci/pipeline.sh >/dev/null 2>&1) && [ \"$(ls /srv/ci/dist)\" = \"app-$exp.tar.gz\" ] && " + X1)
C1B = ("sh /var/tmp/.lab1/mk.sh notag && rm -rf /srv/ci/dist && ! (cd / && sh /srv/ci/pipeline.sh >/dev/null 2>&1) && [ -z \"$(ls /srv/ci/dist 2>/dev/null)\" ]; "
       "rc=$?; sh /var/tmp/.lab1/mk.sh; exit $rc")

# ---------------------------------------------------------------- 2. 다시 쓰는 작업 폴더가 엉뚱한 커밋을 빌드
MK2 = R + '''set -e
rm -rf /srv/ci/origin.git /srv/ci/ws /tmp/.mk2; mkdir -p /tmp/.mk2 /srv/ci/dist; cd /tmp/.mk2
git init -q -b main .
printf 'print("app")\\n' > app.py; printf '[app]\\nmode = prod\\n' > config.ini; printf 'build/\\n*.log\\n' > .gitignore; printf 'OLD = 1\\n' > legacy.py
git add -A; git commit -qm init
for i in 1 2 3; do echo "# v$i $(r)" >> app.py; git commit -qam "change $i"; done
git clone -q --bare . /srv/ci/origin.git; git remote add origin /srv/ci/origin.git
# 지난 빌드가 쓰던 작업 폴더: 로컬 main 이 지금 커밋에 있고, 빌드 찌꺼기와 서버에서 손댄 흔적이 남는다
git clone -q /srv/ci/origin.git /srv/ci/ws
( cd /srv/ci/ws && mkdir -p build && echo "old $(r)" > build/app.bin && echo debug > debug.log && echo 'mode = debug' >> config.ini && echo memo > notes.tmp )
# 원격 main 을 고쳐 강제 push: 마지막 커밋을 다시 만들고, legacy.py 를 지우고, 새 파일을 더한다
git reset -q --hard HEAD~1
echo "# v3-fixed $(r)" >> app.py; git commit -qam "change 3 (fixed)"
git rm -q legacy.py; git commit -qm "remove legacy"
echo "FEATURE = $(r)" > feature.py; git add feature.py; git commit -qm "add feature"
git push -q -f origin main
git checkout -q -b hotfix HEAD~1; echo "HOTFIX = $(r)" >> app.py; git commit -qam hotfix; git push -q origin hotfix
git checkout -q main
git rev-parse main > /srv/ci/requested-commit
case "$1" in
  tip) git rev-parse main;; old) git rev-parse main~1;; hotfix) git rev-parse hotfix;; *) git rev-parse main;;
esac
cd /; rm -rf /tmp/.mk2
'''
BUILD2 = '''#!/bin/sh
# 사용: build.sh 커밋해시 — CI 가 이번에 빌드할 커밋을 넘겨 준다.
# 작업 폴더 /srv/ci/ws 는 매번 clone 하면 느려서 빌드마다 다시 쓴다.
set -e
cd /srv/ci/ws
git fetch -q origin
git checkout -q main
mkdir -p /srv/ci/dist
tar czf /srv/ci/dist/app.tar.gz --exclude=.git .
echo "built $(git rev-parse --short HEAD)"
'''
S2 = ("rm -rf /srv/ci /var/tmp/.lab2; mkdir -p /srv/ci /var/tmp/.lab2; " + GITCFG + "; " + put('/var/tmp/.lab2/mk.sh', MK2) + "; "
      + put('/srv/ci/build.sh', BUILD2) + "; chmod +x /srv/ci/build.sh; sh /var/tmp/.lab2/mk.sh tip >/dev/null; "
      "sh /srv/ci/build.sh $(cat /srv/ci/requested-commit) > /srv/ci/last-build.log 2>&1")
def c2(which):
    return (f"sha=$(sh /var/tmp/.lab2/mk.sh {which}) && rm -f /srv/ci/dist/app.tar.gz && (cd / && sh /srv/ci/build.sh $sha >/dev/null 2>&1) && "
            "rm -rf /tmp/.c2 && mkdir -p /tmp/.c2/a /tmp/.c2/b && tar xzf /srv/ci/dist/app.tar.gz -C /tmp/.c2/a && "
            "git -C /srv/ci/origin.git archive $sha | tar x -C /tmp/.c2/b && diff -r /tmp/.c2/a /tmp/.c2/b >/dev/null")
C2X = ("sh /var/tmp/.lab2/mk.sh tip >/dev/null && rm -f /srv/ci/dist/app.tar.gz && ! (cd / && sh /srv/ci/build.sh 0123456789abcdef0123456789abcdef01234567 >/dev/null 2>&1) && "
       "[ ! -e /srv/ci/dist/app.tar.gz ]")

# ---------------------------------------------------------------- 3. 충돌 표식이 커밋된 설정 막기
MK3 = R + '''set -e
rm -rf /srv/ci/repo.git /tmp/.mk3 /srv/www; mkdir -p /tmp/.mk3 /var/tmp/.lab3 /srv/www; cd /tmp/.mk3
git init -q -b main .
mkdir -p config src
printf 'server:\\n  port: 8080\\n  workers: 4\\nlog_level: info\\n' > config/app.yaml
printf 'upstream app {\\n    server 127.0.0.1:8080;\\n}\\nclient_max_body_size 10m;\\n' > config/nginx.conf
printf 'def banner():\\n    return "a <<<<<<< b"\\n\\nTIMEOUT = 30\\n' > src/main.py
printf 'Deploy notes\\n========\\n\\n>>>>>>>> arrows (8) are not a marker\\n' > README.md
git add -A; git commit -qm base
# 충돌할 파일을 무작위로 고른다(하나 이상)
pick=$(( $(r) % 7 + 1 )); : > /var/tmp/.lab3/badfiles
git checkout -q -b feature
[ $((pick & 1)) = 0 ] || { sed -i '2s/.*/  port: 9090/' config/app.yaml; echo config/app.yaml >> /var/tmp/.lab3/badfiles; }
[ $((pick & 2)) = 0 ] || { sed -i '2s/.*/    server 127.0.0.1:9090;/' config/nginx.conf; echo config/nginx.conf >> /var/tmp/.lab3/badfiles; }
[ $((pick & 4)) = 0 ] || { sed -i '4s/.*/TIMEOUT = 60/' src/main.py; echo src/main.py >> /var/tmp/.lab3/badfiles; }
echo "- feature notes $(r)" >> README.md
git commit -qam "feature: new port"
git checkout -q main
sed -i '2s/.*/  port: 8081/' config/app.yaml; sed -i '2s/.*/    server 127.0.0.1:8081;/' config/nginx.conf; sed -i '4s/.*/TIMEOUT = 45/' src/main.py
git commit -qam "main: tune"
style=merge; [ $(( $(r) % 2 )) = 0 ] || style=diff3
git -c merge.conflictstyle=$style merge -q feature >/dev/null 2>&1 || true
git add -A; git commit -qm "Merge branch 'feature'"
git rev-parse HEAD > /var/tmp/.lab3/bad; cp /var/tmp/.lab3/bad /srv/ci/deployed-commit
# 표식을 고친 다음 커밋(정상): main 쪽 값을 쓴다
git checkout HEAD^1 -- config src
git commit -qam "fix merge"
git rev-parse HEAD > /var/tmp/.lab3/good
sort -o /var/tmp/.lab3/badfiles /var/tmp/.lab3/badfiles
git clone -q --bare . /srv/ci/repo.git
mkdir -p /srv/www/current; git archive "$(cat /var/tmp/.lab3/bad)" | tar x -C /srv/www/current
cd /; rm -rf /tmp/.mk3
'''
DEPLOY3 = '''#!/bin/sh
# 사용: deploy.sh 커밋 — 그 커밋의 파일을 /srv/www/current 로 내보낸다
set -e
rm -rf /srv/www/next && mkdir -p /srv/www/next
git -C /srv/ci/repo.git archive "$1" | tar x -C /srv/www/next
rm -rf /srv/www/current && mv /srv/www/next /srv/www/current
echo "deployed $1"
'''
S3 = ("rm -rf /srv/ci /var/tmp/.lab3; mkdir -p /srv/ci /var/tmp/.lab3; " + GITCFG + "; " + put('/var/tmp/.lab3/mk.sh', MK3) + "; sh /var/tmp/.lab3/mk.sh; "
      + put('/srv/ci/deploy.sh', DEPLOY3) + "; chmod +x /srv/ci/deploy.sh")
SNAP3 = "(cd /srv/www && find . -type f -exec sha256sum {} + | sort)"
C3A = ("sh /var/tmp/.lab3/mk.sh && out=$(cd / && sh /srv/ci/preflight.sh $(cat /var/tmp/.lab3/bad) 2>/dev/null); rc=$?; [ $rc != 0 ] && "
       "[ \"$(echo \"$out\" | sed 's/^.*://' | grep -v '^$' | sort -u)\" = \"$(cat /var/tmp/.lab3/badfiles)\" ]")
C3B = "sh /var/tmp/.lab3/mk.sh && (cd / && sh /srv/ci/preflight.sh $(cat /var/tmp/.lab3/good) >/dev/null 2>&1)"
C3C = ("sh /var/tmp/.lab3/mk.sh && before=$( " + SNAP3 + ") && ! (cd / && sh /srv/ci/deploy.sh $(cat /var/tmp/.lab3/bad) >/dev/null 2>&1) && [ \"$( " + SNAP3 + ")\" = \"$before\" ] && "
       "(cd / && sh /srv/ci/deploy.sh $(cat /var/tmp/.lab3/good) >/dev/null 2>&1) && rm -rf /tmp/.c3 && mkdir /tmp/.c3 && "
       "git -C /srv/ci/repo.git archive $(cat /var/tmp/.lab3/good) | tar x -C /tmp/.c3 && diff -r /srv/www/current /tmp/.c3 >/dev/null")

# ---------------------------------------------------------------- 4. 변수가 빠진 배포
DEPLOY4 = '''#!/bin/sh
# 사용: APP_ENV=staging|prod sh /srv/ci/deploy.sh — 빌드 결과(/srv/ci/build)를 그 환경 폴더로 바꿔 넣는다
TARGET=/srv/deploy/$APP_ENV
rm -rf "$TARGET"/*
cp -r /srv/ci/build/. "$TARGET"/
echo "deployed to $TARGET"
'''
GEN4 = R + '''set -e
rm -rf /srv/deploy /srv/backup /srv/ci/build; mkdir -p /srv/deploy/staging/static /srv/deploy/prod/static /srv/backup /srv/ci/build/static
echo "VERSION=2.7.$(( $(r) % 50 ))" > /srv/deploy/prod/app.env; echo "VERSION=2.8.$(( $(r) % 50 ))" > /srv/deploy/staging/app.env
for e in staging prod; do echo "print('$e $(r)')" > /srv/deploy/$e/app.py; echo "body{} /* $(r) */" > /srv/deploy/$e/static/site.css; done
echo "db_host=db-prod.internal" > /srv/deploy/prod/db.conf; echo "db_host=db-stg.internal" > /srv/deploy/staging/db.conf
tar czf /srv/backup/deploy-20261216.tar.gz -C /srv/deploy staging prod
echo "VERSION=2.9.0" > /srv/ci/build/app.env; echo "print('new $(r)')" > /srv/ci/build/app.py; echo "body{color:red}" > /srv/ci/build/static/site.css
'''
NOTE4 = ('어젯밤 새로 만든 CI 작업이 배포 단계에서 APP_ENV 를 넣지 않고 deploy.sh 를 돌렸습니다.\n'
         '- 로그: deployed to /srv/deploy/\n- 그 뒤로 staging 과 prod 가 모두 내려갔습니다.\n- 밤마다 뜨는 백업: /srv/backup/deploy-20261216.tar.gz (staging, prod 폴더가 들어 있음)\n')
S4 = ("rm -rf /srv/ci /var/tmp/.lab4; mkdir -p /srv/ci /var/tmp/.lab4; " + put('/var/tmp/.lab4/gen.sh', GEN4) + "; sh /var/tmp/.lab4/gen.sh; "
      "cp -a /srv/ci/build /var/tmp/.lab4/build; " + put('/srv/ci/deploy.sh', DEPLOY4) + "; chmod +x /srv/ci/deploy.sh; "
      + put('/srv/ci/incident.txt', NOTE4) + "; (unset APP_ENV; sh /srv/ci/deploy.sh > /srv/ci/deploy.log 2>&1)")
SNAP4 = "(cd /srv/deploy && find . | sort; find . -type f -exec sha256sum {} + | sort)"
REF4 = "rm -rf /tmp/.c4 && mkdir -p /tmp/.c4/bk && tar xzf /srv/backup/deploy-20261216.tar.gz -C /tmp/.c4/bk && "
C4A = (REF4 + "[ \"$(ls -A /srv/deploy | tr '\\n' ' ')\" = \"prod staging \" ] && diff -r /srv/deploy/prod /tmp/.c4/bk/prod >/dev/null && "
       "{ diff -r /srv/deploy/staging /tmp/.c4/bk/staging >/dev/null || diff -r /srv/deploy/staging /srv/ci/build >/dev/null; }")
# 시험 배포 전후로 /srv/deploy 와 빌드 폴더를 저장·복원한다(채점이 학습자의 복구 결과를 망가뜨리지 않게)
SAVE4 = ("rm -rf /var/tmp/.lab4/save /var/tmp/.lab4/bsave && cp -a /srv/deploy /var/tmp/.lab4/save && cp -a /srv/ci/build /var/tmp/.lab4/bsave && "
         "rm -rf /srv/ci/build && cp -a /var/tmp/.lab4/build /srv/ci/build && echo \"$(date +%N)\" > /srv/ci/build/BUILD_ID && ")
REST4 = "; rc=$?; rm -rf /srv/deploy /srv/ci/build; cp -a /var/tmp/.lab4/save /srv/deploy; cp -a /var/tmp/.lab4/bsave /srv/ci/build; exit $rc"
C4B = (SAVE4 + "mkdir -p /srv/deploy/staging /srv/deploy/prod && echo keep > /srv/deploy/prod/keep.txt && echo keep > /srv/deploy/staging/keep.txt && before=$( " + SNAP4 + ") && "
       "! (cd / && unset APP_ENV; sh /srv/ci/deploy.sh >/dev/null 2>&1) && ! (cd / && APP_ENV= sh /srv/ci/deploy.sh >/dev/null 2>&1) && "
       "! (cd / && APP_ENV=prd sh /srv/ci/deploy.sh >/dev/null 2>&1) && ! (cd / && APP_ENV=../prod sh /srv/ci/deploy.sh >/dev/null 2>&1) && "
       "[ \"$( " + SNAP4 + ")\" = \"$before\" ]" + REST4)
C4C = (SAVE4 + "mkdir -p /srv/deploy/staging /srv/deploy/prod && echo stale > /srv/deploy/staging/stale.txt && echo keep > /srv/deploy/prod/keep.txt && "
       "pb=$(cd /srv/deploy/prod && find . -type f -exec sha256sum {} + | sort) && (cd / && APP_ENV=staging sh /srv/ci/deploy.sh >/dev/null 2>&1) && "
       "diff -r /srv/deploy/staging /srv/ci/build >/dev/null && [ \"$(cd /srv/deploy/prod && find . -type f -exec sha256sum {} + | sort)\" = \"$pb\" ]" + REST4)

# ---------------------------------------------------------------- 5. sh 로 도는 배포 단계의 파이프
MIG5 = '''#!/bin/sh
# DB 마이그레이션(흉내). /srv/ci/fail_at 에 "migrate 코드" 가 있으면 그 코드로 실패한다
echo "migrate: 0041_add_index ok"
set -- $(cat /srv/ci/fail_at 2>/dev/null)
if [ "${1:-}" = migrate ]; then echo "migrate: 0042_rename_column FAILED (lock wait timeout)"; exit "${2:-1}"; fi
echo "migrate: 0042_rename_column ok"
'''
SW5 = '''#!/bin/sh
# 트래픽을 새 릴리스로 넘긴다(흉내). /srv/ci/fail_at 에 "switch 코드" 가 있으면 그 코드로 실패한다
set -- $(cat /srv/ci/fail_at 2>/dev/null)
if [ "${1:-}" = switch ]; then echo "switch: health check failed"; exit "${2:-1}"; fi
touch /srv/ci/switched
echo "switch: traffic -> new release"
'''
DEPLOY5 = '''#!/bin/sh
# CI 가 sh /srv/ci/deploy.sh 로 돌리는 배포 단계. 출력은 화면(CI 로그)과 deploy.log 에 함께 남긴다
set -e
/srv/ci/bin/migrate 2>&1 | tee -a /srv/ci/deploy.log
/srv/ci/bin/switch 2>&1 | tee -a /srv/ci/deploy.log
echo "DEPLOY OK" | tee -a /srv/ci/deploy.log
'''
S5 = ("rm -rf /srv/ci /var/tmp/.lab5; mkdir -p /srv/ci/bin /var/tmp/.lab5; " + put('/var/tmp/.lab5/migrate', MIG5) + "; " + put('/var/tmp/.lab5/switch', SW5) + "; "
      "cp /var/tmp/.lab5/migrate /var/tmp/.lab5/switch /srv/ci/bin/; chmod +x /srv/ci/bin/*; " + put('/srv/ci/deploy.sh', DEPLOY5) + "; chmod +x /srv/ci/deploy.sh; "
      "echo 'migrate 3' > /srv/ci/fail_at; sh /srv/ci/deploy.sh > /srv/ci/ci-job-417.log 2>&1; echo \"Finished: SUCCESS (exit $?)\" >> /srv/ci/ci-job-417.log; rm -f /srv/ci/switched")
P5 = ("cp /var/tmp/.lab5/migrate /var/tmp/.lab5/switch /srv/ci/bin/ && chmod +x /srv/ci/bin/migrate /srv/ci/bin/switch && : > /srv/ci/deploy.log && rm -f /srv/ci/switched && "
      "c=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 7 + 3 )) && ")
RUN5 = "out=$(cd / && sh /srv/ci/deploy.sh 2>&1); rc=$?; rm -f /srv/ci/fail_at; "
C5A = (P5 + "echo \"migrate $c\" > /srv/ci/fail_at && { " + RUN5 + "[ $rc = $c ] && [ ! -e /srv/ci/switched ] && ! echo \"$out\" | grep -q 'DEPLOY OK' && "
       "echo \"$out\" | grep -q '0042_rename_column FAILED' && grep -q '0042_rename_column FAILED' /srv/ci/deploy.log; }")
C5B = (P5 + "echo \"switch $c\" > /srv/ci/fail_at && { " + RUN5 + "[ $rc = $c ] && ! echo \"$out\" | grep -q 'DEPLOY OK' && grep -q 'health check failed' /srv/ci/deploy.log; }")
C5C = (P5 + "rm -f /srv/ci/fail_at && { " + RUN5 + "[ $rc = 0 ] && [ -e /srv/ci/switched ] && echo \"$out\" | grep -q 'switch: traffic' && echo \"$out\" | grep -qx 'DEPLOY OK' && "
       "grep -q '0042_rename_column ok' /srv/ci/deploy.log && grep -qx 'DEPLOY OK' /srv/ci/deploy.log; }")


b = SetBuilder(1458, '배포 장애 손연습 2: 태그를 못 찾는 얕은 clone, 엉뚱한 커밋을 빌드한 작업 폴더, 충돌 표식이 남은 설정, 빠진 환경 변수, 실패를 삼키는 파이프',
               '파이프라인 스크립트가 스스로 만든 배포 사고를 진짜 git 저장소와 셸 스크립트로 고쳐 봅니다. 얕은 clone 때문에 버전이 0.0.0-dev 로 나간 빌드, 다시 쓰는 작업 폴더가 강제 push 뒤 옛 커밋을 빌드한 사고, '
               '충돌 표식이 그대로 커밋된 설정 파일, 환경 변수가 빠져 엉뚱한 폴더를 지운 배포, sh 로 돌아 실패를 성공으로 끝낸 배포 단계를 차례로 막습니다.',
               'linux', '배포 파이프라인', 158, 142, '🚑',
               [{"title": "git-describe", "url": "https://git-scm.com/docs/git-describe"},
                {"title": "git-clone (--depth, 얕은 복제)", "url": "https://git-scm.com/docs/git-clone"},
                {"title": "git-clean", "url": "https://git-scm.com/docs/git-clean"},
                {"title": "git-grep", "url": "https://git-scm.com/docs/git-grep"},
                {"title": "POSIX sh: 매개변수 확장(${var:?})", "url": "https://pubs.opengroup.org/onlinepubs/9699919799/utilities/V3_chap02.html#tag_18_06_02"}], 1458)
b.use_case = '파이프라인이 잘못된 버전·커밋·설정을 내보내거나 실패를 성공으로 끝낼 때, 원인을 찾아 스크립트에서 미리 막을 수 있어요.'

# 1
b.nt('얕은 clone 에서 버전이 0.0.0-dev 로 나간 빌드',
     '운영에 `app-0.0.0-dev.tar.gz` 가 배포됐습니다. 빌드 스크립트 `/srv/ci/pipeline.sh` 는 원격 저장소 `/srv/ci/origin.git` 을 받아 `git describe --tags` 로 버전(예: `v1.4.0-3-g1a2b3c4`)을 계산하고, '
     '그 이름으로 결과물을 만듭니다. 마지막 빌드 기록은 `/srv/ci/last-build.log` 입니다.\n\n'
     '`pipeline.sh` 를 고쳐 다음이 되게 하세요.\n\n'
     '- 결과물 이름과 결과물 안의 `VERSION` 이 원격 `main` 의 진짜 `git describe --tags` 값과 같다\n'
     '- 태그를 하나도 찾지 못하면 `0.0.0-dev` 같은 대체값으로 만들지 말고, 결과물 없이 **0 이 아닌 값**으로 끝난다\n\n'
     '채점은 원격 저장소를 새로 만들어(태그 위치가 매번 다름) `sh /srv/ci/pipeline.sh` 를 돌려 봅니다.',
     '`/srv/ci/work` 에서 `git log --oneline | wc -l` 과 `git tag` 를 보세요. describe 는 HEAD 에서 거꾸로 커밋 기록을 따라가며 가장 가까운 태그를 찾습니다. 대체값을 넣는 `|| echo ...` 가 실패를 숨기고 있지는 않은지도 보세요.',
     "cat /srv/ci/last-build.log\ncd /srv/ci/work && git log --oneline | wc -l && git tag | wc -l; cd /\n"
     "sed -i 's|git clone -q --depth 1 |git clone -q |' /srv/ci/pipeline.sh\n"
     "sed -i 's/^VERSION=.*/VERSION=$(git describe --tags)/' /srv/ci/pipeline.sh\n"
     "rm -rf /srv/ci/dist; sh /srv/ci/pipeline.sh; ls /srv/ci/dist\n\n"
     "# --depth 1 은 마지막 커밋 하나만 받는다. 태그를 함께 받아도(fetch --tags) 그 사이 기록이 없으면 describe 는 길을 못 찾는다\n"
     "# 'set -e' 아래에서도 '|| echo 대체값' 은 실패를 성공으로 바꾼다. 버전처럼 틀리면 안 되는 값은 대체값 없이 실패시킨다",
     S1,
     [chk('원격 main 의 진짜 버전으로 결과물을 만든다', C1A),
      chk('태그가 없으면 결과물 없이 실패한다', C1B)])

# 2
b.nt('다시 쓰는 작업 폴더가 엉뚱한 커밋을 빌드했다',
     'CI 는 이번에 빌드할 커밋 해시를 넘겨 `sh /srv/ci/build.sh 커밋` 을 돌립니다(이번 요청: `/srv/ci/requested-commit`). 빌드 시간을 아끼려고 작업 폴더 `/srv/ci/ws` 를 지우지 않고 다시 쓰는데, '
     '어제 누군가 원격 `main` 을 강제 push 로 고친 뒤부터 결과물 `/srv/ci/dist/app.tar.gz` 에 **요청과 다른 커밋의 파일**과 지난 빌드의 찌꺼기가 들어갑니다.\n\n'
     '`build.sh` 를 고쳐, 결과물에 **넘겨받은 커밋의 파일만, 그 커밋의 내용 그대로** 들어가게 하세요.\n\n'
     '- 커밋은 `main` 의 최신이 아닐 수도, 다른 브랜치(`hotfix` 등)의 커밋일 수도 있다\n'
     '- 작업 폴더에 남은 빌드 찌꺼기(`.gitignore` 로 무시되는 것 포함)나 서버에서 손댄 파일이 결과물에 들어가면 안 된다\n'
     '- 없는 커밋을 받으면 결과물을 만들지 않고 0 이 아닌 값으로 끝난다\n\n'
     '작업 폴더는 계속 다시 쓴다고 보고 지우지 마세요(채점은 작업 폴더를 지난 빌드 상태로 만들어 놓고 돌립니다).',
     '`cd /srv/ci/ws && git status --ignored && git log --oneline -1 && git log --oneline -1 origin/main` 으로 지금 상태를 보세요. `git checkout main` 은 로컬 `main` 으로 갈 뿐 원격을 따라가지 않습니다. 추적하지 않는 파일과 무시된 파일을 지우는 것은 `git clean` 입니다.',
     "cd /srv/ci/ws && git status --short --ignored && git log --oneline -1 main && git log --oneline -1 origin/main; cd /\n"
     "cat > /srv/ci/build.sh <<'EOF'\n#!/bin/sh\nset -e\ncd /srv/ci/ws\ngit fetch -q --prune origin\ngit checkout -q --force --detach \"$1\"\ngit clean -q -ffdx\n"
     "mkdir -p /srv/ci/dist\ntar czf /srv/ci/dist/app.tar.gz --exclude=.git .\necho \"built $(git rev-parse --short HEAD)\"\nEOF\n"
     "sh /srv/ci/build.sh $(cat /srv/ci/requested-commit); tar tzf /srv/ci/dist/app.tar.gz\n\n"
     "# 브랜치 이름이 아니라 CI 가 넘긴 커밋 해시로 꺼낸다(--detach). --force 는 서버에서 손댄 파일을, clean -ffdx 는 무시된 찌꺼기까지 지운다\n"
     "# 작업 폴더를 다시 쓰면 늘 '지난 빌드의 흔적' 이 위험하다. 빌드 전에 커밋·작업 폴더를 같은 상태로 되돌리는 것이 CI 체크아웃의 기본이다",
     S2,
     [chk('main 의 최신 커밋을 그대로 빌드한다', c2('tip')),
      chk('예전 커밋과 다른 브랜치 커밋도 그대로 빌드한다', c2('old') + " && " + c2('hotfix')),
      chk('없는 커밋이면 결과물 없이 실패한다', C2X)])

# 3
b.nt('충돌 표식이 커밋된 설정을 배포 전에 막기',
     '어제 배포(`sh /srv/ci/deploy.sh 커밋`) 뒤 서비스가 설정을 못 읽었습니다. `/srv/www/current` 의 설정 파일에 병합 충돌 표식이 그대로 들어 있었습니다(배포한 커밋: `/srv/ci/deployed-commit`). '
     '저장소는 맨 저장소(bare) `/srv/ci/repo.git` 입니다.\n\n'
     '배포 전 검사 `/srv/ci/preflight.sh 커밋` 을 만들고 `deploy.sh` 가 먼저 돌리게 하세요(둘 다 `sh` 로 실행됩니다).\n\n'
     '- 그 커밋의 파일 가운데 충돌 표식이 있는 파일의 경로를 한 줄에 하나씩 출력하고 0 이 아닌 값으로 끝난다. 없으면 0 으로 끝난다\n'
     '- 충돌 표식은 줄 맨 앞의 `<<<<<<< `, `||||||| `, `>>>>>>> `(같은 글자 7개 + 공백), 그리고 `=======` 만 있는 줄이다. 글자 수가 다르거나 줄 중간에 있는 것은 표식이 아니다\n'
     '- 검사에 걸리면 `deploy.sh` 는 `/srv/www` 를 전혀 건드리지 않고 0 이 아닌 값으로 끝난다. 통과하면 지금처럼 배포한다\n\n'
     '채점은 저장소를 새로 만들어(표식이 든 파일이 매번 다름) 표식이 남은 커밋과 고친 커밋으로 돌려 봅니다.',
     '맨 저장소에는 작업 폴더가 없으니 커밋 안의 내용을 직접 찾아야 합니다. `git grep` 은 `git grep 패턴 커밋` 처럼 커밋을 줄 수 있고, `-l` 로 파일 이름만 냅니다(앞에 `커밋:` 이 붙습니다). `git grep -E` 는 `|` 로 여러 패턴을 묶는 확장 정규식을 씁니다.',
     "git -C /srv/ci/repo.git grep -n -E '^(<<<<<<< |\\|\\|\\|\\|\\|\\|\\| |=======$|>>>>>>> )' $(cat /srv/ci/deployed-commit)\n"
     "cat > /srv/ci/preflight.sh <<'EOF'\n#!/bin/sh\n# 사용: preflight.sh 커밋 — 충돌 표식이 든 파일이 있으면 실패\n"
     "git -C /srv/ci/repo.git rev-parse -q --verify \"$1^{commit}\" >/dev/null || { echo \"없는 커밋: $1\" >&2; exit 2; }\n"
     "files=$(git -C /srv/ci/repo.git grep -l -E '^(<<<<<<< |\\|\\|\\|\\|\\|\\|\\| |=======$|>>>>>>> )' \"$1\" | sed \"s|^$1:||\")\n"
     "[ -z \"$files\" ] && exit 0\necho \"$files\"\nexit 1\nEOF\n"
     "sed -i 's|^set -e$|set -e\\nsh /srv/ci/preflight.sh \"$1\"|' /srv/ci/deploy.sh\ncat /srv/ci/deploy.sh\n"
     "sh /srv/ci/deploy.sh $(cat /srv/ci/deployed-commit); echo \"exit $?\"\n\n"
     "# 'git commit -a' 로 충돌을 푼 줄 알고 커밋하면 표식이 그대로 들어간다. 배포 전 검사로 막고, 저장소의 pre-commit 훅·CI 에도 같은 검사를 둔다\n"
     "# 표식은 '같은 글자 7개 + 공백(또는 줄 끝)' 이다. ======== 같은 제목 밑줄을 잡지 않게 글자 수와 줄 끝까지 맞춘다(git diff --check 도 같은 규칙)",
     S3,
     [chk('표식이 든 커밋이면 그 파일들을 출력하고 실패한다', C3A),
      chk('비슷한 글자만 있는 커밋은 통과한다', C3B),
      chk('배포가 표식이 든 커밋은 막고, 고친 커밋은 배포한다', C3C)])

# 4
b.nt('환경 변수가 빠져 두 환경을 다 지운 배포',
     '`/srv/ci/incident.txt` 를 읽어 보세요. 배포 스크립트 `/srv/ci/deploy.sh` 가 `APP_ENV` 없이 돌아서 `/srv/deploy` 아래의 `staging` 과 `prod` 를 모두 지우고, 빌드 파일을 `/srv/deploy` 바로 아래에 쏟아 놓았습니다.\n\n'
     '1. 백업으로 되살리세요: `/srv/deploy` 에는 `staging` 과 `prod` 두 폴더만 있어야 하고, `prod` 는 백업과 똑같아야 합니다(`staging` 은 백업과 같거나, 새 빌드를 배포해 둔 상태면 됩니다).\n'
     '2. `deploy.sh` 를 고쳐, `APP_ENV` 가 정확히 `staging` 이나 `prod` 가 아니면(없음, 빈 값, 오타 등) **아무것도 지우거나 복사하지 않고** 0 이 아닌 값으로 끝나게 하세요. 올바른 값이면 지금처럼 그 폴더를 빌드 내용으로 바꿔 넣습니다(옛 파일은 남지 않게).\n\n'
     '채점은 `sh /srv/ci/deploy.sh` 로 여러 값을 넣어 돌려 본 뒤 `/srv/deploy` 를 되돌려 둡니다.',
     '`tar tzf 백업` 으로 안에 무엇이 있는지 먼저 보세요. `set -u` 는 정의되지 않은 변수만 막고, `APP_ENV=` 처럼 빈 값으로 정해진 변수는 막지 못합니다. 허용할 값을 `case` 로 정해 두는 방법을 생각해 보세요.',
     "cat /srv/ci/incident.txt; ls -la /srv/deploy\ntar tzf /srv/backup/deploy-20261216.tar.gz\n"
     "cd /srv/deploy && find . -mindepth 1 -maxdepth 1 ! -name staging ! -name prod -exec rm -rf {} + && tar xzf /srv/backup/deploy-20261216.tar.gz -C /srv/deploy && ls /srv/deploy; cd /\n"
     "cat > /srv/ci/deploy.sh <<'EOF'\n#!/bin/sh\nset -eu\ncase \"${APP_ENV:-}\" in\n  staging|prod) ;;\n  *) echo \"APP_ENV 는 staging 또는 prod 여야 합니다: '${APP_ENV:-}'\" >&2; exit 2;;\nesac\n"
     "TARGET=/srv/deploy/$APP_ENV\nrm -rf \"$TARGET\"/*\ncp -r /srv/ci/build/. \"$TARGET\"/\necho \"deployed to $TARGET\"\nEOF\n"
     "sh /srv/ci/deploy.sh; echo \"exit $?\"; APP_ENV= sh /srv/ci/deploy.sh; echo \"exit $?\"\n\n"
     "# 빈 변수가 경로에 들어가면 /srv/deploy/$APP_ENV 가 /srv/deploy/ 가 되어 상위 폴더 전체를 지운다. 지우는 명령 앞에서는 값을 허용 목록으로 검사한다\n"
     "# set -u 는 '없는 변수' 만, ${APP_ENV:?} 는 '없거나 빈 변수' 까지 막는다. 오타(prd)는 허용 목록만 막는다",
     S4,
     [chk('staging 과 prod 가 되살아나고 쏟아진 파일이 없다', C4A),
      chk('없거나 빈 값·틀린 값이면 아무것도 건드리지 않고 실패한다', C4B),
      chk('올바른 값이면 그 환경만 새 빌드로 바꾼다', C4C)])

# 5
b.nt('실패한 배포 단계가 성공으로 끝난다',
     'CI 작업 417 의 기록(`/srv/ci/ci-job-417.log`)을 보면 DB 마이그레이션이 실패했는데도 트래픽 전환까지 이어지고 작업이 성공으로 끝났습니다. 배포 단계 `/srv/ci/deploy.sh` 는 각 명령의 출력을 `tee` 로 화면과 `deploy.log` 에 함께 남깁니다.\n\n'
     '`deploy.sh` 를 고쳐 다음이 되게 하세요. **CI 는 이 파일을 `sh /srv/ci/deploy.sh` 로 실행하고, 이 실행 방식은 바꿀 수 없습니다**(이 이미지의 `sh` 는 dash 입니다).\n\n'
     '- `migrate` 나 `switch` 가 실패하면 뒤 단계를 하지 않고, **실패한 명령의 종료 코드 그대로** 끝난다. `DEPLOY OK` 는 찍지 않는다\n'
     '- 실패해도 그 명령의 출력은 지금처럼 화면과 `/srv/ci/deploy.log` 양쪽에 남는다\n- 모두 성공하면 지금처럼 끝까지 돌고 0 으로 끝난다\n\n'
     '`/srv/ci/bin` 의 두 프로그램은 고치지 마세요. 실패 상황은 `echo "migrate 4" > /srv/ci/fail_at` 처럼 만들 수 있습니다.',
     '파이프의 종료 코드는 마지막 명령(`tee`)의 것입니다. bash 라면 `set -o pipefail` 이 있지만, `sh -c \'set -o pipefail\'` 를 먼저 돌려 보세요. 앞 명령의 종료 코드를 파이프 밖으로 꺼낼 방법(파일에 적기 등)을 생각해 보세요.',
     "cat /srv/ci/ci-job-417.log\nsh -c 'set -o pipefail; echo ok'    # dash: Illegal option -o pipefail\n"
     "cat > /srv/ci/deploy.sh <<'EOF'\n#!/bin/sh\nset -e\n# 명령의 종료 코드를 파일에 적어 두고, 파이프가 끝난 뒤 그 코드로 돌려준다\n"
     "run() {\n  { rc=0; \"$@\" 2>&1 || rc=$?; echo $rc > /tmp/deploy-rc.$$; } | tee -a /srv/ci/deploy.log\n  return \"$(cat /tmp/deploy-rc.$$)\"\n}\n"
     "run /srv/ci/bin/migrate\nrun /srv/ci/bin/switch\necho \"DEPLOY OK\" | tee -a /srv/ci/deploy.log\nEOF\n"
     "echo 'migrate 4' > /srv/ci/fail_at; sh /srv/ci/deploy.sh; echo \"exit $?\"; rm /srv/ci/fail_at; sh /srv/ci/deploy.sh; echo \"exit $?\"\n\n"
     "# dash 에는 pipefail 이 없어(이 이미지 기준) set -o pipefail 을 넣으면 매번 오류로 끝난다. 첫 줄을 bash 로 바꿔도 'sh 파일' 로 부르면 무시된다\n"
     "# 다른 방법: 'exec bash \"$0\"' 로 bash 로 다시 실행해 pipefail 을 쓰거나, 출력을 파일에 먼저 쓰고 cat 으로 보여 준다",
     S5,
     [chk('migrate 가 실패하면 그 코드로 멈추고 출력은 남는다', C5A),
      chk('switch 가 실패해도 그 코드로 끝나고 DEPLOY OK 가 없다', C5B),
      chk('모두 성공하면 끝까지 돌고 0 으로 끝난다', C5C)])

b.choice('태그를 받아 왔는데도 describe 가 실패하는 이유',
         'CI 러너가 `git clone --depth 1` 로 받은 저장소에서 `git describe --tags` 가 `No names found` 로 실패했습니다. 그래서 체크아웃 뒤에 `git fetch --tags` 를 넣었더니 이번에는 `No tags can describe ...` 로 실패합니다. 원인으로 가장 알맞은 것은?',
         'describe 가 "가장 가까운 태그" 를 어떻게 찾는지 생각해 보세요.',
         ['태그는 받았지만 HEAD 에서 태그 커밋까지 이어지는 중간 기록이 없어 길을 못 찾는다',
          '`--tags` 로 받은 태그는 refs/remotes 아래에 들어가서 describe 가 찾는 목록에 없다',
          '얕은 저장소에서 `fetch --tags` 는 주석 태그를 경량 태그로 바꿔 받아서 describe 가 무시한다',
          'describe 는 원격에 태그를 직접 묻는데 얕은 저장소에서는 원격 연결 정보를 지워 둔다'], 0,
         'describe 는 HEAD 에서 부모 커밋을 거꾸로 따라가며 처음 만나는 태그와 그 거리를 셉니다. `--depth 1` 저장소는 마지막 커밋의 부모를 모르므로, 태그 객체를 받아 와도 HEAD 에서 그 커밋으로 가는 길이 끊겨 있습니다. '
         '`git fetch --unshallow`(또는 처음부터 전체 clone, 충분한 `--depth`)로 기록을 받아야 합니다. `fetch --tags` 는 태그를 `refs/tags` 에 그대로 받고, 주석 태그도 주석 태그로 받으며, describe 는 원격에 묻지 않고 로컬 기록만 봅니다.')

b.fill('없거나 빈 변수에서 바로 멈추기',
       '배포 스크립트 맨 위에서 `APP_ENV` 가 **정의되지 않았거나 빈 값이면** 메시지를 찍고 바로 끝나게 하려 합니다(`set -u` 는 빈 값을 막지 못합니다). 빈칸에 들어갈 것은?',
       '`:-` 는 기본값을 쓰는 확장입니다. 기본값 대신 오류를 내는 짝이 있습니다.',
       ': "${APP_ENV{0}APP_ENV 를 staging 또는 prod 로 정하세요}"',
       [':?', ':-', ':=', '?'], [0],
       '`${변수:?메시지}` 는 변수가 없거나 비어 있으면 메시지를 표준 에러에 찍고 스크립트(비대화형 셸)를 끝냅니다. 콜론 없는 `${변수?메시지}` 는 **없을 때만** 멈추고 빈 값은 통과시킵니다. '
       '`:-` 는 기본값으로 바꿔 쓸 뿐이고, `:=` 는 기본값을 변수에 넣기까지 해서 둘 다 멈추지 않습니다. 맨 앞 `:` 는 아무것도 하지 않는 명령이라 확장만 일어나게 합니다. 오타 같은 틀린 값은 이것으로 못 막으니 허용 목록 검사도 함께 둡니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''cat /srv/ci/last-build.log

# --depth 1 로 받으면 마지막 커밋만 있어 태그를 찾아갈 기록이 없다. 기록을 모두 받는다
```edit /srv/ci/pipeline.sh
-git clone -q --depth 1 file:///srv/ci/origin.git /srv/ci/work   # 빨리 받으려고 마지막 커밋만
+git clone -q file:///srv/ci/origin.git /srv/ci/work   # 버전을 계산하려면 태그까지 이어지는 기록이 있어야 한다
 cd /srv/ci/work
```

# 대체값을 빼면 태그가 없을 때 describe 가 실패하고, 위의 set -e 가 거기서 멈춘다
```edit /srv/ci/pipeline.sh
-VERSION=$(git describe --tags 2>/dev/null || echo 0.0.0-dev)
+VERSION=$(git describe --tags)
```

sh /srv/ci/pipeline.sh; ls /srv/ci/dist

# --depth 1 은 마지막 커밋 하나만 받는다. 태그를 함께 받아도(fetch --tags) 그 사이 기록이 없으면 describe 는 길을 못 찾는다
# 'set -e' 아래에서도 '|| echo 대체값' 은 실패를 성공으로 바꾼다. 버전처럼 틀리면 안 되는 값은 대체값 없이 실패시킨다''',
    2: '''# 작업 폴더에 남은 것(!! 는 무시된 파일)과, 원격과 어긋난 main 을 확인한다
cd /srv/ci/ws && git status --short --ignored; git log --oneline -n 1 main; git log --oneline -n 1 origin/main

# 브랜치가 아니라 넘겨받은 커밋($1)을 꺼낸다. --force 는 손댄 파일을 버리고,
# clean -ffdx 는 추적하지 않는 파일과 무시된 찌꺼기(x)까지 지운다
```edit /srv/ci/build.sh
 git fetch -q origin
-git checkout -q main
+git checkout -q --force --detach "$1"
+git clean -q -ffdx
 mkdir -p /srv/ci/dist
```

sh /srv/ci/build.sh $(cat /srv/ci/requested-commit); tar -tzf /srv/ci/dist/app.tar.gz

# 브랜치 이름이 아니라 CI 가 넘긴 커밋 해시로 꺼낸다(--detach). --force 는 서버에서 손댄 파일을, clean -ffdx 는 무시된 찌꺼기까지 지운다
# 작업 폴더를 다시 쓰면 늘 '지난 빌드의 흔적' 이 위험하다. 빌드 전에 커밋·작업 폴더를 같은 상태로 되돌리는 것이 CI 체크아웃의 기본이다''',
    4: '''# 1. 두 환경만 남도록 비우고 백업을 푼다
cat /srv/ci/incident.txt; ls /srv/deploy; ls /srv/backup
rm -rf /srv/deploy/*
tar -xzf /srv/backup/deploy-20261216.tar.gz -C /srv/deploy
ls /srv/deploy

# 2. 허락한 두 값이 아니면 지우기 전에 끝낸다. ${APP_ENV:-} 는 값이 없으면 빈 글자로 친다
```edit /srv/ci/deploy.sh
 # 사용: APP_ENV=staging|prod sh /srv/ci/deploy.sh — 빌드 결과(/srv/ci/build)를 그 환경 폴더로 바꿔 넣는다
+case "${APP_ENV:-}" in
+  staging|prod) ;;
+  *) echo "APP_ENV 는 staging 이나 prod 여야 합니다: '${APP_ENV:-}'" >&2; exit 2 ;;
+esac
 TARGET=/srv/deploy/$APP_ENV
```

# 앞의 grep 은 검사를 넣고 저장했을 때만 시험하게 한다. 검사 없이 돌리면 폴더가 또 지워진다
grep -q 'staging|prod)' /srv/ci/deploy.sh && APP_ENV= sh /srv/ci/deploy.sh; echo "rc=$?"; ls /srv/deploy
grep -q 'staging|prod)' /srv/ci/deploy.sh && APP_ENV=prd sh /srv/ci/deploy.sh; echo "rc=$?"; ls /srv/deploy

# 빈 변수가 경로에 들어가면 /srv/deploy/$APP_ENV 가 /srv/deploy/ 가 되어 상위 폴더 전체를 지운다. 지우는 명령 앞에서는 값을 허용 목록으로 검사한다
# set -u 는 '없는 변수' 만, ${APP_ENV:?} 는 '없거나 빈 변수' 까지 막는다. 오타(prd)는 허용 목록만 막는다''',
    5: '''cat /srv/ci/ci-job-417.log

# 파이프의 종료 코드는 맨 끝 명령(tee)의 것이라 migrate 의 실패가 사라진다.
# 출력을 파일에 먼저 담고 종료 코드를 챙긴 뒤, 그 파일을 tee 로 보여 준다
```edit /srv/ci/deploy.sh
 set -e
-/srv/ci/bin/migrate 2>&1 | tee -a /srv/ci/deploy.log
-/srv/ci/bin/switch 2>&1 | tee -a /srv/ci/deploy.log
+run() {
+  rc=0
+  "$@" > /tmp/step.out 2>&1 || rc=$?
+  tee -a /srv/ci/deploy.log < /tmp/step.out
+  return $rc
+}
+run /srv/ci/bin/migrate
+run /srv/ci/bin/switch
 echo "DEPLOY OK" | tee -a /srv/ci/deploy.log
```

echo 'migrate 4' > /srv/ci/fail_at; sh /srv/ci/deploy.sh; echo "rc=$?"
rm -f /srv/ci/fail_at; sh /srv/ci/deploy.sh; echo "rc=$?"

# dash 에는 pipefail 이 없어(이 이미지 기준) set -o pipefail 을 넣으면 매번 오류로 끝난다. 첫 줄을 bash 로 바꿔도 'sh 파일' 로 부르면 무시된다
# 출력을 파일에 담았다가 보여 주면 단계가 끝날 때까지 화면이 조용하다. 실시간으로 봐야 하면 'exec bash "$0"' 로 bash 로 다시 실행해 pipefail 을 쓴다'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    3: dict(file='/srv/ci/preflight.sh', runs=['sh /srv/ci/preflight.sh $(cat /srv/ci/deployed-commit); echo "rc=$?"', 'sh /srv/ci/deploy.sh $(cat /srv/ci/deployed-commit); echo "rc=$?"'], also=[('/srv/ci/deploy.sh', '\n#!/bin/sh\n# 사용: deploy.sh 커밋 — 그 커밋의 파일을 /srv/www/current 로 내보낸다\nset -e\n#[ preflight.sh 에 커밋($1)을 넘겨 먼저 돌린다\n#> 위의 set -e 덕분에 검사가 실패하면 여기서 끝나고, 아래의 rm 까지 가지 않는다\nsh /srv/ci/preflight.sh "$1"\n#]\nrm -rf /srv/www/next && mkdir -p /srv/www/next\ngit -C /srv/ci/repo.git archive "$1" | tar x -C /srv/www/next\nrm -rf /srv/www/current && mv /srv/www/next /srv/www/current\necho "deployed $1"\n')], desc=[('을 만들고 `deploy.sh` 가 먼저 돌리게 하세요', '을 채우고 `deploy.sh` 가 먼저 돌리게 하세요')], code=r'''
#!/bin/sh
# 사용: preflight.sh 커밋  ->  충돌 표식이 든 파일의 경로를 찍는다. 있으면 실패, 없으면 성공
cd /srv/ci/repo.git
git cat-file -e "$1" || exit 2             # 없는 커밋이면 실패

#[ 커밋 $1 에서 충돌 표식 네 가지가 있는 파일의 이름만 files 에 담는다 (git grep -l -E '모양1|모양2…' 커밋)
#> git grep 에 커밋을 주면 꺼내지 않고 그 커밋의 파일을 찾는다. ^ 는 줄 맨 앞, $ 는 줄 끝, \| 는 글자 | 다
#| files=
files=$(git grep -l -E '^<<<<<<< |^\|\|\|\|\|\|\| |^>>>>>>> |^=======$' "$1")
#]

if [ -n "$files" ]; then
  echo "$files" | cut -d: -f2-               # git grep 은 "커밋:경로" 로 찍으니 경로만 남긴다
  exit 1
fi
'''),
})

if __name__ == '__main__':
    preview(b)
