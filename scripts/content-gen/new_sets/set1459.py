import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1459: 배포 파이프라인 단원 155(CI/CD 기초) 실습 — 1220(파이프라인 손으로 만들기)·1367(GitOps 손으로) 뒤에 둔다. 실습 5개 + 객관식 1 + 빈칸 1.
# 근거: 단원 155 는 실습 비율이 18/58 로 낮다. Jenkins·GitOps 가 아니라 "CI 가 커밋마다 하는 기본 일" 을 진짜 git·sh·python3 로 손에 익힌다.
# 샌드박스 linux(etude-linux): git 2.34, dash, python3 3.10, coreutils timeout. 원격은 맨 저장소(bare). 채점용 생성기는 /var/tmp/.lab* (위협 모델 안).
# 비교한 세트: 1220(바뀐 서비스 목록, 병렬 단계 wait, 결과물 이름의 커밋 해시·커밋 안 된 변경 거부, Jenkinsfile post·credentials·when),
#   1367(GitOps 승격·revert), 1041:5(레지스트리 태그 보존 규칙), 1109:2·3(테스트 통과해야 push, 덮어쓰인 태그 찾기),
#   491:8(FIXME 훅)·1050:3(비밀 훅)·664:1(공용 훅 폴더)·180(훅 퀴즈), 723:6(set -e 로 단계 멈추기)·807:11(첫 실패에서 끊기 순서),
#   649:1(timeout 종료 코드 기초), 691:1(재현 가능한 tar), 715:4(tarball 에 버전 새기기), 200:1(--is-ancestor 종료 코드 퀴즈), 1458(같은 날 장애 대응 세트).
# 새 각도(겹치지 않게): 스테이징된 내용으로 문법을 검사하는 pre-commit 훅(작업 폴더와 다를 때), PR 브랜치를 최신 main 과 병합한 결과로 테스트,
#   단계 목록 파일을 읽어 단계마다 시간 제한을 걸고 첫 실패에서 멈추는 러너(단계가 표준 입력을 먹는 함정),
#   결과물 이름 규칙(브랜치 이름 정리·빌드 번호·커밋)과 덮어쓰지 않는 보관·빌드 번호 순 보존, 릴리스 태그 검사(주석 태그·VERSION 일치·main 에 있음).


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


GITCFG = ("git config --global user.email ci@example.com; git config --global user.name CI; git config --global init.defaultBranch main; "
          "git config --global advice.detachedHead false")
R = "r() { od -An -tu2 -N2 /dev/urandom | tr -d ' '; }\n"

# ---------------------------------------------------------------- 1. pre-commit 훅
SVC = "/srv/ci/svc"
MK1 = '''set -e
rm -rf /srv/ci/svc; mkdir -p /srv/ci/svc/app /srv/ci/svc/scripts; cd /srv/ci/svc
git init -q -b main .
printf 'def add(a, b):\\n    return a + b\\n' > app/calc.py
printf 'def greet(name):\\n    return "hi " + name\\n' > app/greet.py
printf '#!/bin/sh\\nset -e\\necho "deploying $1"\\n' > scripts/deploy.sh
printf '# svc\\n\\n예시: def broken(:\\n' > README.md
git add -A; git commit -qm init
'''
# 채점: 새 저장소를 만들고 학습자의 훅만 복사해 상황마다 커밋해 본다. 출력: committed / blocked
T1 = '''set -e
s=$1; t=/tmp/.h1; rm -rf $t; mkdir -p $t; cd $t
git init -q -b main .
mkdir -p app scripts
printf 'def add(a, b):\\n    return a + b\\n' > app/calc.py
printf 'def greet(name):\\n    return "hi " + name\\n' > app/greet.py
printf '#!/bin/sh\\necho ok\\n' > scripts/deploy.sh
printf '# svc\\n' > README.md
git add -A; git commit -qm init --no-verify
cp -p /srv/ci/svc/.git/hooks/pre-commit .git/hooks/pre-commit 2>/dev/null || true
BADPY='def add(a, b:\\n    return a + b\\n'; GOODPY='def add(a, b):\\n    return a + b + 0\\n'
case $s in
  badpy)  printf "$BADPY" > app/calc.py; git add app/calc.py;;
  badsh)  printf '#!/bin/sh\\nif [ -n "$1" ]; then\\n  echo deploy\\n' > scripts/deploy.sh; git add scripts/deploy.sh;;
  stagedbad) printf "$BADPY" > app/calc.py; git add app/calc.py; printf "$GOODPY" > app/calc.py;;
  stagedgood) printf "$GOODPY" > app/calc.py; git add app/calc.py; printf "$BADPY" > app/calc.py;;
  delete) git rm -q app/greet.py; printf "$GOODPY" > app/calc.py; printf '# svc\\n예시: def broken(:\\n' > README.md; git add -A;;
  good)  printf "$GOODPY" > app/calc.py; printf '#!/bin/sh\\nif true; then echo ok; fi\\n' > scripts/deploy.sh; git add -A;;
esac
before=$(git rev-parse HEAD)
git commit -qm "try $s" >/dev/null 2>&1 || true
if [ "$(git rev-parse HEAD)" = "$before" ]; then echo blocked; else echo committed; fi
'''
S1 = ("rm -rf /srv/ci /var/tmp/.lab1; mkdir -p /srv/ci /var/tmp/.lab1; " + GITCFG + "; " + put('/var/tmp/.lab1/mk.sh', MK1) + "; sh /var/tmp/.lab1/mk.sh; "
      + put('/var/tmp/.lab1/t.sh', T1))
def t1(s, want):
    return f"[ \"$(sh /var/tmp/.lab1/t.sh {s} 2>/dev/null)\" = {want} ]"

# ---------------------------------------------------------------- 2. 병합 결과로 PR 테스트
MK2 = R + '''set -e
S=$1
rm -rf /srv/ci/origin.git /tmp/.mk2; mkdir -p /tmp/.mk2; cd /tmp/.mk2
git init -q -b main .
printf 'def price(items):\\n    return sum(items)\\n' > shop.py
printf 'import shop\\nassert shop.price([1, 2]) == 3\\nprint("test_shop ok")\\n' > test_shop.py
printf '#!/bin/sh\\n# 모든 test_*.py 를 돌린다. 하나라도 실패하면 실패\\nfor t in test_*.py; do python3 "$t" || exit 1; done\\n' > test.sh
git add -A; git commit -qm init
# 브랜치 넷: 다 main 의 이 시점에서 갈라진다
git checkout -q -b feat-report-$S
printf 'import shop\\ndef report(items):\\n    return "total=%%d" %% shop.price(items)\\n' > report.py
printf 'import report\\nassert report.report([2, 3]) == "total=5"\\nprint("test_report ok")\\n' > test_report.py
git add -A; git commit -qm "add report"
git checkout -q main; git checkout -q -b feat-util-$S
printf 'def clamp(x, lo, hi):\\n    return max(lo, min(x, hi))\\n' > util.py
printf 'import util\\nassert util.clamp(9, 0, 5) == 5\\nprint("test_util ok")\\n' > test_util.py
git add -A; git commit -qm "add util"
git checkout -q main; git checkout -q -b feat-discount-$S
printf 'def price(items):\\n    return sum(items) * 9 // 10\\n' > shop.py
printf 'import shop\\nassert shop.price([10, 10]) == 18\\nprint("test_shop ok")\\n' > test_shop.py
git commit -qam "discount"
git checkout -q main; git checkout -q -b feat-typo-$S
printf 'def clamp(x, lo, hi):\\n    return min(lo, max(x, hi))\\n' > util.py
printf 'import util\\nassert util.clamp(9, 0, 5) == 5\\nprint("test_util ok")\\n' > test_util.py
git add -A; git commit -qm "add util (typo)"
# main 은 그 뒤에 price 를 total 로 이름을 바꿨다
git checkout -q main
printf 'def total(items):\\n    return sum(items)\\n' > shop.py
printf 'import shop\\nassert shop.total([1, 2]) == 3\\nprint("test_shop ok")\\n' > test_shop.py
git commit -qam "rename price -> total"
echo "# $(r)" >> shop.py; git commit -qam "note"
rm -rf /srv/ci/origin.git; git clone -q --bare . /srv/ci/origin.git
cd /; rm -rf /tmp/.mk2
'''
S2 = ("rm -rf /srv/ci /var/tmp/.lab2; mkdir -p /srv/ci /var/tmp/.lab2; " + GITCFG + "; " + put('/var/tmp/.lab2/mk.sh', MK2) + "; sh /var/tmp/.lab2/mk.sh x1")
REFS2 = "git -C /srv/ci/origin.git for-each-ref --format='%(refname) %(objectname)'"
def c2(cases):
    run = " && ".join(f"{'' if ok else '! '}(cd / && sh /srv/ci/pr-check.sh {br}-$S >/dev/null 2>&1)" for br, ok in cases)
    return ("[ -s /srv/ci/pr-check.sh ] && S=s$(date +%N) && sh /var/tmp/.lab2/mk.sh $S && before=$(" + REFS2 + ") && " + run + " && [ \"$(" + REFS2 + ")\" = \"$before\" ]")

# ---------------------------------------------------------------- 3. 단계 러너
RUN3 = '''#!/bin/sh
# /srv/ci/stages.txt 의 단계를 차례로 돌린다
grep -v '^#' /srv/ci/stages.txt | while read -r name limit cmd; do
  echo "== $name"
  sh -c "$cmd"
done
echo "pipeline passed"
'''
STAGES3 = '''# 이름  제한(초)  명령
lint     10  sh /srv/ci/steps/lint.sh
unit     20  sh /srv/ci/steps/unit.sh

integ    5   sh /srv/ci/steps/integ.sh
package  10  sh /srv/ci/steps/package.sh
'''
STEP3 = '''#!/bin/sh
# 흉내 단계. 사용: step.sh 이름 [종료코드] [잠잘초] [stdin]
echo "$1" >> /srv/ci/trace
[ "${4:-}" = stdin ] && cat > /dev/null
[ "${3:-0}" = 0 ] || sleep "$3"
echo "$1 done"
exit "${2:-0}"
'''
S3 = ("rm -rf /srv/ci /var/tmp/.lab3; mkdir -p /srv/ci/steps /var/tmp/.lab3; " + put('/var/tmp/.lab3/step.sh', STEP3) + "; "
      "echo 'sh /var/tmp/.lab3/step.sh lint' > /srv/ci/steps/lint.sh; echo 'sh /var/tmp/.lab3/step.sh unit 0 0 stdin' > /srv/ci/steps/unit.sh; "
      "echo 'sh /var/tmp/.lab3/step.sh integ 0 600' > /srv/ci/steps/integ.sh; echo 'sh /var/tmp/.lab3/step.sh package' > /srv/ci/steps/package.sh; "
      + put('/srv/ci/stages.txt', STAGES3) + "; cp /srv/ci/stages.txt /var/tmp/.lab3/stages.orig; " + put('/srv/ci/run.sh', RUN3) + "; chmod +x /srv/ci/run.sh")
ST = "sh /var/tmp/.lab3/step.sh"
def c3(lines, want_trace, want_status, want_rc, max_s):
    body = "\\n".join(lines)
    return ("n=$(date +%N) && printf '# 시험\\n\\n" + body + "\\n' | sed \"s/@/$n/g\" > /srv/ci/stages.txt && rm -f /srv/ci/trace /srv/ci/status && t0=$(date +%s) && "
            "(cd / && sh /srv/ci/run.sh </dev/null >/dev/null 2>&1); rc=$?; t1=$(date +%s); cp /var/tmp/.lab3/stages.orig /srv/ci/stages.txt; "
            f"[ $rc = {want_rc} ] && [ $((t1 - t0)) -le {max_s} ] && [ \"$(tr '\\n' ' ' < /srv/ci/trace)\" = \"$(echo '{want_trace}' | sed \"s/@/$n/g\")\" ] && "
            f"[ \"$(cat /srv/ci/status 2>/dev/null)\" = \"$(echo '{want_status}' | sed \"s/@/$n/g\")\" ]")
C3A = c3([f"a@ 5 {ST} a@", f"b@ 5 {ST} b@ 0 0 stdin", f"c@  5   {ST} c@", f"d@ 5 {ST} d@"], "a@ b@ c@ d@ ", "passed", 0, 8)
C3B = c3([f"a@ 5 {ST} a@ 0 0 stdin", f"b@ 5 {ST} b@ 6", f"c@ 5 {ST} c@"], "a@ b@ ", "failed b@ 6", 6, 8)
C3C = c3([f"a@ 5 {ST} a@", f"b@ 5 {ST} b@", f"c@ 1 {ST} c@ 0 30", f"d@ 5 {ST} d@"], "a@ b@ c@ ", "failed c@ 124", 124, 6)

# ---------------------------------------------------------------- 4. 결과물 이름과 보관
OLD4 = '''#!/bin/sh
# 사용: publish.sh 파일 브랜치 빌드번호 커밋해시 — 지금은 늘 같은 이름으로 덮어쓴다
cp "$1" /srv/artifacts/app.tar.gz
'''
P4 = "rm -rf /srv/artifacts /tmp/.c4 && mkdir -p /tmp/.c4 && n=$(date +%N) && "
def pub(f, br, num, sha):
    return f"(cd / && sh /srv/ci/publish.sh {f} \"{br}\" {num} {sha} >/dev/null 2>&1)"
SHA = "$(echo $n$1 | sha1sum | cut -c1-40)"
C4A = (P4 + "echo \"art $n\" > /tmp/.c4/a.tar.gz && h=$(echo $n | sha1sum | cut -c1-40) && " + pub('/tmp/.c4/a.tar.gz', 'feature/Pay#$n', 7, '$h') + " && "
       "d=/srv/artifacts/feature-Pay-$n && f=app-feature-Pay-$n-b7-$(echo $h | cut -c1-7).tar.gz && [ \"$(ls $d | tr '\\n' ' ')\" = \"$f $f.sha256 \" ] && "
       "cmp -s $d/$f /tmp/.c4/a.tar.gz && (cd $d && sha256sum -c --status $f.sha256) && [ \"$(wc -l < $d/$f.sha256)\" = 1 ] && grep -q \" [ *]$f$\" $d/$f.sha256")
C4B = (P4 + "echo \"one $n\" > /tmp/.c4/x && echo \"two $n\" > /tmp/.c4/y && h=$(echo $n | sha1sum | cut -c1-40) && " + pub('/tmp/.c4/x', 'main', 12, '$h') + " && "
       "f=/srv/artifacts/main/app-main-b12-$(echo $h | cut -c1-7).tar.gz && ! " + pub('/tmp/.c4/y', 'main', 12, '$h') + " && cmp -s $f /tmp/.c4/x && "
       + pub('/tmp/.c4/x', 'main', 12, '$h') + " && cmp -s $f /tmp/.c4/x && (cd /srv/artifacts/main && sha256sum -c --status ${f##*/}.sha256)")
C4C = (P4 + "for i in 9 11 8 10 2; do echo \"f $i $n\" > /tmp/.c4/f$i; " + pub('/tmp/.c4/f$i', 'fix/login', '$i', '$(echo $n$i | sha1sum | cut -c1-40)') + " || exit 1; done; "
       "for i in 3 4 5 6; do echo \"m $i $n\" > /tmp/.c4/m$i; " + pub('/tmp/.c4/m$i', 'main', '$i', '$(echo $n$i | sha1sum | cut -c1-40)') + " || exit 1; done; "
       "[ \"$(ls /srv/artifacts/fix-login | sed -n 's/^app-fix-login-b\\([0-9]*\\)-.*\\.tar\\.gz$/\\1/p' | sort -n | tr '\\n' ' ')\" = \"9 10 11 \" ] && "
       "[ $(ls /srv/artifacts/fix-login | wc -l) = 6 ] && [ $(ls /srv/artifacts/fix-login/*.sha256 | wc -l) = 3 ] && "
       "for i in 9 10 11; do cmp -s /srv/artifacts/fix-login/app-fix-login-b$i-$(echo $n$i | sha1sum | cut -c1-7).tar.gz /tmp/.c4/f$i || exit 1; done && "
       "[ $(ls /srv/artifacts/main | wc -l) = 8 ]")

# ---------------------------------------------------------------- 5. 릴리스 태그 검사
MK5 = R + '''set -e
rm -rf /srv/ci/repo /var/tmp/.lab5/tags; mkdir -p /srv/ci/repo; cd /srv/ci/repo
git init -q -b main .
a=$(( $(r) % 20 + 3 )); b=$(( a + 1 )); c=$(( a + 2 ))
echo "1.$a.0" > VERSION; echo 'print("app")' > app.py; git add -A; git commit -qm "release 1.$a.0"
git tag -a v1.$a.0 -m "1.$a.0"                       # good1
echo "1.$b.0" > VERSION; git commit -qam "release 1.$b.0"
git tag v1.$b.0                                       # light: 경량 태그
echo "# work" >> app.py; git commit -qam "work"
git tag -a v1.$c.0 -m "1.$c.0"                       # mismatch: VERSION 은 1.$b.0
echo "1.$c.0" > VERSION; git commit -qam "release 1.$c.0"
git tag -a v1.$c.1 -m "1.$c.1" HEAD~0 2>/dev/null || true   # VERSION 1.$c.0 인데 태그 1.$c.1 → mismatch2
git checkout -q -b experiment
echo "2.0.0" > VERSION; git commit -qam "try 2.0.0"
git tag -a v2.0.0 -m "2.0.0"                         # offmain: main 에 없는 커밋
git checkout -q main
echo "1.$((c+1)).0" > VERSION; git commit -qam "release 1.$((c+1)).0"
git tag -a v1.$((c+1)).0 -m "1.$((c+1)).0"           # good2 (main 최신)
mkdir -p /var/tmp/.lab5
echo "v1.$a.0 v1.$((c+1)).0" > /var/tmp/.lab5/good
echo "v1.$b.0 v1.$c.0 v1.$c.1 v2.0.0 v9.9.9" > /var/tmp/.lab5/bad
git checkout -q experiment
'''
S5 = ("rm -rf /srv/ci /var/tmp/.lab5; mkdir -p /srv/ci /var/tmp/.lab5; " + GITCFG + "; " + put('/var/tmp/.lab5/mk.sh', MK5) + "; sh /var/tmp/.lab5/mk.sh")
C5A = "sh /var/tmp/.lab5/mk.sh && for t in $(cat /var/tmp/.lab5/good); do (cd / && sh /srv/ci/release-check.sh $t >/dev/null 2>&1) || exit 1; done"
C5B = ("[ -s /srv/ci/release-check.sh ] && sh /var/tmp/.lab5/mk.sh && [ -s /var/tmp/.lab5/bad ] && for t in $(cat /var/tmp/.lab5/bad); do (cd / && sh /srv/ci/release-check.sh $t >/dev/null 2>&1) && exit 1; done; "
       "[ \"$(git -C /srv/ci/repo rev-parse --abbrev-ref HEAD)\" = experiment ]")


b = SetBuilder(1459, 'CI 기초 손연습: 스테이징 내용을 보는 훅, 병합 결과로 PR 테스트, 시간 제한 단계 러너, 결과물 이름과 보관, 릴리스 태그 검사',
               'CI 가 커밋마다 하는 기본 일을 진짜 git 과 셸 스크립트로 직접 만들어 봅니다. 커밋하기 전에 스테이징된 내용의 문법을 검사하는 훅, PR 브랜치를 최신 main 과 합친 결과로 돌리는 테스트, '
               '단계마다 시간 제한을 걸고 첫 실패에서 멈추는 러너, 이름 규칙대로 덮어쓰지 않고 보관하는 결과물, 릴리스 태그를 믿어도 되는지 보는 검사를 차례로 씁니다.',
               'linux', '배포 파이프라인', 155, 143, '🔁',
               [{"title": "githooks (pre-commit)", "url": "https://git-scm.com/docs/githooks"},
                {"title": "git-merge", "url": "https://git-scm.com/docs/git-merge"},
                {"title": "GNU coreutils: timeout", "url": "https://www.gnu.org/software/coreutils/manual/html_node/timeout-invocation.html"},
                {"title": "git-merge-base (--is-ancestor)", "url": "https://git-scm.com/docs/git-merge-base"},
                {"title": "git-tag (주석 태그)", "url": "https://git-scm.com/docs/git-tag"}], 1459)
b.use_case = 'CI 서버가 없어도 훅·병합 테스트·단계 러너·결과물 보관·릴리스 검사를 셸로 만들어 보며 CI 가 각 단계에서 무엇을 지키는지 알 수 있어요.'

# 1
b.nt('스테이징된 내용으로 문법을 검사하는 pre-commit 훅',
     f'`{SVC}` 저장소에 문법 오류가 있는 파이썬·셸 파일이 자주 커밋되어 CI 가 늦게서야 실패합니다. 커밋하기 전에 막는 `pre-commit` 훅(`{SVC}/.git/hooks/pre-commit`)을 만드세요.\n\n'
     '- 이번 커밋에 들어갈(스테이징된) `.py` 파일은 파이썬 문법, `.sh` 파일은 `sh -n` 으로 문법을 검사한다. 하나라도 틀리면 커밋을 막는다\n'
     '- 검사 대상은 **스테이징된 내용**이다. 스테이징한 뒤 작업 폴더에서만 고친 파일은 여전히 막고, 반대로 작업 폴더만 망가지고 스테이징된 내용이 맞으면 커밋된다\n'
     '- 지운 파일, `.py`·`.sh` 가 아닌 파일(README 등)은 검사하지 않는다\n\n'
     '채점은 새 저장소에 이 훅 파일만 복사(권한 유지)해 여러 상황으로 커밋해 봅니다.',
     '`git diff --cached --name-only --diff-filter=...` 로 이번 커밋에 들어갈 파일을 고를 수 있습니다. 스테이징된 내용은 `git show :경로` 로 읽습니다. 파이썬 문법만 보려면 `python3 -c \'compile(...)\'` 처럼 실행하지 않고 컴파일만 합니다. 훅은 실행 권한이 있어야 돕니다.',
     f"cat > {SVC}/.git/hooks/pre-commit <<'EOF'\n#!/bin/sh\n# 스테이징된 내용(인덱스)으로 문법을 본다. 작업 폴더의 파일이 아니다\nfail=0\n"
     "for f in $(git diff --cached --name-only --diff-filter=ACMR); do\n  case $f in\n"
     "    *.py) git show \":$f\" | python3 -c 'import sys; compile(sys.stdin.read(), sys.argv[1], \"exec\")' \"$f\" 2>/dev/null || { echo \"문법 오류: $f\"; fail=1; } ;;\n"
     "    *.sh) git show \":$f\" | sh -n 2>/dev/null || { echo \"문법 오류: $f\"; fail=1; } ;;\n  esac\ndone\nexit $fail\nEOF\n"
     f"chmod +x {SVC}/.git/hooks/pre-commit\ncd {SVC} && printf 'def x(:\\n' > app/calc.py && git add app/calc.py && git commit -m bad; git checkout -q HEAD -- app/calc.py; cd /\n\n"
     "# 작업 폴더 파일을 검사하면 '고친 척' 하고 망가진 내용을 커밋할 수 있다. 커밋되는 것은 인덱스다\n"
     "# 훅은 각자 PC 에만 있고 --no-verify 로 건너뛸 수 있으니, 같은 검사를 CI 에서도 다시 돌린다",
     S1,
     [chk('문법이 틀린 파이썬·셸 파일을 막는다', t1('badpy', 'blocked') + " && " + t1('badsh', 'blocked')),
      chk('스테이징된 내용으로 판단한다', t1('stagedbad', 'blocked') + " && " + t1('stagedgood', 'committed')),
      chk('맞는 커밋·지운 파일·다른 파일은 막지 않는다', f"[ -x {SVC}/.git/hooks/pre-commit ] && " + t1('good', 'committed') + " && " + t1('delete', 'committed'))])

# 2
b.nt('PR 브랜치를 최신 main 과 합친 결과로 테스트하기',
     '원격 저장소 `/srv/ci/origin.git` 에는 `main` 과 PR 브랜치 여럿이 있습니다. 지금 CI 는 PR 브랜치 끝만 테스트하는데, 브랜치에서는 통과한 PR 이 합쳐진 뒤 `main` 에서 실패하는 일이 생겼습니다.\n\n'
     '`/srv/ci/pr-check.sh 브랜치이름` 을 만드세요(`sh` 로 실행합니다).\n\n'
     '- 그 브랜치를 **원격의 최신 `main` 에 병합한 결과**로 저장소의 `sh test.sh` 를 돌려, 통과하면 0, 실패하면 0 이 아닌 값으로 끝난다\n'
     '- 병합이 충돌하면 0 이 아닌 값으로 끝난다\n'
     '- 원격 저장소의 브랜치·커밋은 하나도 바꾸지 않는다(push 하지 않는다)\n\n'
     '채점은 원격 저장소를 새로 만들어(브랜치 이름이 매번 다름) 여러 브랜치로 돌려 봅니다. 지금 브랜치는 `git -C /srv/ci/origin.git branch` 로 볼 수 있습니다.',
     '임시 폴더에 clone 하거나 `git worktree` 를 쓰면 원격을 건드리지 않고 병합해 볼 수 있습니다. 브랜치 끝만 테스트할 때와 결과가 다른 브랜치를 먼저 찾아보세요(`git log --oneline --graph --all`). `git branch --format=\'%(refname:short)\'` 는 브랜치 이름만 한 줄씩 냅니다.',
     "git -C /srv/ci/origin.git log --oneline --graph --all\n"
     "cat > /srv/ci/pr-check.sh <<'EOF'\n#!/bin/sh\n# 사용: pr-check.sh 브랜치 — 최신 main + 브랜치를 병합한 결과로 테스트\nset -e\nw=$(mktemp -d)\ntrap 'rm -rf \"$w\"' EXIT\n"
     "git clone -q /srv/ci/origin.git \"$w/r\"\ncd \"$w/r\"\ngit checkout -q main\ngit merge -q --no-edit \"origin/$1\"\nsh test.sh\nEOF\n"
     "for br in $(git -C /srv/ci/origin.git branch --format='%(refname:short)' | grep -v '^main$'); do sh /srv/ci/pr-check.sh $br >/dev/null 2>&1; echo \"$br $?\"; done\n\n"
     "# 브랜치와 main 이 따로는 모두 통과해도, 합친 결과는 다를 수 있다(main 이 이름을 바꿨는데 브랜치가 옛 이름을 새로 씀)\n"
     "# GitHub 의 PR 테스트도 refs/pull/N/merge(가상 병합 커밋)를 받아 돌린다. 머지 큐는 이 검사를 머지 직전에 한 번 더 한다",
     S2,
     [chk('따로는 통과하지만 합치면 깨지는 브랜치를 막는다', c2([('feat-report', False)])),
      chk('충돌하는 브랜치와 스스로 깨진 브랜치를 막는다', c2([('feat-discount', False), ('feat-typo', False)])),
      chk('합쳐도 괜찮은 브랜치는 통과시키고, 원격은 그대로다', c2([('feat-util', True)]))])

# 3
b.nt('단계마다 시간 제한을 걸고 첫 실패에서 멈추는 러너',
     'CI 러너 `/srv/ci/run.sh` 는 `/srv/ci/stages.txt` 의 단계를 차례로 돌립니다(줄마다 `이름 제한초 명령`, `#` 줄과 빈 줄은 무시). 어제는 `integ` 단계가 끝없이 기다려 작업이 몇 시간 멈췄고, '
     '오늘은 `unit` 단계 뒤의 단계들이 **아예 돌지 않았는데도** `pipeline passed` 가 찍혔습니다.\n\n'
     '`run.sh` 를 고쳐 다음이 되게 하세요(`sh /srv/ci/run.sh` 로 실행합니다).\n\n'
     '- 단계를 적힌 순서대로 하나씩 돌리고, 각 단계는 그 줄의 제한 시간을 넘으면 끊는다\n'
     '- 한 단계가 실패하면(시간 초과 포함) 뒤 단계는 돌리지 않고, `/srv/ci/status` 에 `failed 이름 종료코드` 를 적고 그 종료 코드로 끝난다. 시간 초과의 종료 코드는 124 다\n'
     '- 모두 통과하면 `/srv/ci/status` 에 `passed` 를 적고 0 으로 끝난다\n\n'
     '단계 명령은 고치지 마세요. 채점은 `stages.txt` 를 여러 모양으로 바꿔 돌려 본 뒤 되돌립니다.',
     '`timeout 초 명령` 은 시간이 지나면 명령을 끊고 124 로 끝납니다. 뒤 단계가 왜 사라지는지는, 표준 입력을 읽는 단계가 없는지 `steps/unit.sh` 를 보세요.',
     "cat /srv/ci/stages.txt /srv/ci/steps/unit.sh\n"
     "cat > /srv/ci/run.sh <<'EOF'\n#!/bin/sh\n# /srv/ci/stages.txt 의 단계를 차례로 돌린다\nlist=$(mktemp)\ngrep -v -e '^[[:space:]]*#' -e '^[[:space:]]*$' /srv/ci/stages.txt > \"$list\"\n"
     "while read -r name limit cmd; do\n  echo \"== $name\"\n  timeout \"$limit\" sh -c \"$cmd\" < /dev/null\n  rc=$?\n"
     "  if [ $rc -ne 0 ]; then echo \"failed $name $rc\" > /srv/ci/status; rm -f \"$list\"; exit $rc; fi\ndone < \"$list\"\nrm -f \"$list\"\necho passed > /srv/ci/status\necho \"pipeline passed\"\nEOF\n"
     "sh /srv/ci/run.sh; echo \"exit $?\"; cat /srv/ci/status\n\n"
     "# 단계 명령의 표준 입력을 /dev/null 로 막지 않으면, 입력을 읽는 도구(ssh, 확인 질문 등)가 남은 단계 목록을 먹는다\n"
     "# 'cmd | while ...' 대신 'while ... done < 파일' 로 쓰면 루프가 현재 셸에서 돌아 exit 가 스크립트를 끝낸다",
     S3,
     [chk('모든 단계를 순서대로 돌리고 passed 를 적는다', C3A),
      chk('실패한 단계에서 멈추고 그 종료 코드로 끝난다', C3B),
      chk('제한 시간을 넘은 단계를 끊고 124 로 끝난다', C3C)])

# 4
b.nt('결과물을 이름 규칙대로, 덮어쓰지 않고 보관하기',
     '빌드한 결과물을 보관소 `/srv/artifacts` 에 올리는 `/srv/ci/publish.sh 파일 브랜치 빌드번호 커밋해시` 를 만드세요(`sh` 로 실행합니다). 지금은 모두 `app.tar.gz` 하나로 덮어써서 어느 빌드의 것인지 모릅니다.\n\n'
     '- 브랜치 이름은 영문·숫자·`.`·`_`·`-` 만 남기고 나머지 글자는 모두 `-` 로 바꾼다(예: `feature/login` → `feature-login`). 이것을 `<브랜치>` 라고 하자\n'
     '- `/srv/artifacts/<브랜치>/app-<브랜치>-b<빌드번호>-<커밋해시 앞 7자리>.tar.gz` 로 복사하고, 옆에 `같은이름.sha256` 을 둔다(그 폴더에서 `sha256sum -c 같은이름.sha256` 이 통과하는 한 줄)\n'
     '- 이미 같은 이름이 있으면 덮어쓰지 않는다. 내용이 다르면 0 이 아닌 값으로 끝나고, 내용이 같으면(재시도) 0 으로 끝난다\n'
     '- `main` 이 아닌 브랜치는 **빌드 번호가 가장 큰 3개**만 남기고 나머지 결과물과 `.sha256` 을 지운다. `main` 은 모두 남긴다\n\n'
     '채점은 보관소를 비우고 여러 브랜치·빌드 번호로 올려 봅니다.',
     '`tr -c \'A-Za-z0-9._-\' \'-\'` 는 목록에 없는 글자를 바꿉니다(끝의 줄바꿈도 바뀌니 `printf %s` 로 넘기세요). 파일 이름으로 정렬하면 `b10` 이 `b9` 보다 앞에 옵니다. 같은 내용인지는 `cmp -s` 로 봅니다.',
     "cat > /srv/ci/publish.sh <<'EOF'\n#!/bin/sh\n# 사용: publish.sh 파일 브랜치 빌드번호 커밋해시\nset -eu\nsrc=$1 build=$3 sha=$4\nbr=$(printf %s \"$2\" | tr -c 'A-Za-z0-9._-' '-')\n"
     "dir=/srv/artifacts/$br\nname=app-$br-b$build-$(printf %s \"$sha\" | cut -c1-7).tar.gz\nmkdir -p \"$dir\"\n"
     "if [ -e \"$dir/$name\" ]; then\n  cmp -s \"$src\" \"$dir/$name\" || { echo \"이미 있음(내용 다름): $name\" >&2; exit 1; }\nelse\n  cp \"$src\" \"$dir/$name.tmp\" && mv \"$dir/$name.tmp\" \"$dir/$name\"\nfi\n"
     "(cd \"$dir\" && sha256sum \"$name\" > \"$name.sha256\")\n"
     "if [ \"$2\" != main ]; then\n  ls \"$dir\" | sed -n \"s/^app-$br-b\\([0-9]*\\)-.*\\.tar\\.gz$/\\1/p\" | sort -n | head -n -3 | while read -r old; do\n"
     "    rm -f \"$dir\"/app-$br-b$old-*.tar.gz \"$dir\"/app-$br-b$old-*.tar.gz.sha256\n  done\nfi\necho \"$dir/$name\"\nEOF\n"
     "echo hi > /tmp/a.tgz; sh /srv/ci/publish.sh /tmp/a.tgz feature/login 7 0123456789abcdef0123456789abcdef01234567; ls /srv/artifacts/*\n\n"
     "# 결과물은 한 번 올리면 바꾸지 않는다(같은 이름 = 같은 내용). 그래야 '빌드 7 을 배포했다' 는 기록이 늘 같은 파일을 가리킨다\n"
     "# 보존 규칙은 이름순이 아니라 빌드 번호(숫자)로 고른다. 이름순이면 b10 이 b9 보다 '오래된' 것으로 지워진다",
     "rm -rf /srv/ci /srv/artifacts; mkdir -p /srv/ci /srv/artifacts; " + put('/srv/ci/publish.sh', OLD4) + "; chmod +x /srv/ci/publish.sh",
     [chk('브랜치 이름을 정리한 규칙대로 이름과 체크섬을 남긴다', C4A),
      chk('같은 이름은 덮어쓰지 않고, 같은 내용의 재시도는 받아 준다', C4B),
      chk('브랜치마다 빌드 번호가 큰 3개만 남기고 main 은 모두 남긴다', C4C)])

# 5
b.nt('릴리스 태그를 믿어도 되는지 검사하기',
     '릴리스 작업은 태그가 push 되면 돕니다. 그런데 실수로 만든 태그로 릴리스가 나간 일이 있었습니다. 저장소 `/srv/ci/repo` 에서 태그 하나를 검사하는 `/srv/ci/release-check.sh 태그` 를 만드세요(`sh` 로 실행합니다).\n\n'
     '다음을 **모두** 만족할 때만 0, 하나라도 어기면 0 이 아닌 값으로 끝난다.\n\n'
     '- 그 태그가 있고, 경량 태그가 아닌 **주석 태그**다\n'
     '- 태그 이름이 `v` + 그 태그가 가리키는 커밋의 `VERSION` 파일 내용이다(예: `VERSION` 이 `1.4.0` 이면 `v1.4.0`)\n'
     '- 태그가 가리키는 커밋이 `main` 브랜치의 기록 안에 있다(최신일 필요는 없다)\n\n'
     '지금 체크아웃된 브랜치는 바꾸지 마세요. 채점은 저장소를 새로 만들어(버전 숫자가 매번 다름) 여러 태그로 돌려 봅니다.',
     '`git cat-file -t refs/tags/이름` 은 주석 태그면 `tag`, 경량 태그면 `commit` 을 냅니다. 커밋의 파일 내용은 `git show 태그^{commit}:VERSION` 처럼 체크아웃 없이 읽습니다. 한 커밋이 다른 커밋의 조상인지는 `git merge-base --is-ancestor` 의 종료 코드로 봅니다.',
     "cd /srv/ci/repo && git log --oneline --graph --all --decorate; cd /\n"
     "cat > /srv/ci/release-check.sh <<'EOF'\n#!/bin/sh\n# 사용: release-check.sh 태그\nt=$1\ncd /srv/ci/repo || exit 1\n"
     "[ \"$(git cat-file -t \"refs/tags/$t\" 2>/dev/null)\" = tag ] || { echo \"주석 태그가 아니거나 없음: $t\"; exit 1; }\n"
     "v=$(git show \"refs/tags/$t^{commit}:VERSION\" 2>/dev/null) || { echo \"VERSION 없음\"; exit 1; }\n"
     "[ \"$t\" = \"v$v\" ] || { echo \"태그($t)와 VERSION($v)이 다름\"; exit 1; }\n"
     "git merge-base --is-ancestor \"refs/tags/$t^{commit}\" main || { echo \"main 에 없는 커밋\"; exit 1; }\necho \"ok: $t\"\nEOF\n"
     "for t in $(git -C /srv/ci/repo tag); do sh /srv/ci/release-check.sh $t; echo \"  -> $?\"; done\n\n"
     "# 경량 태그는 누가 언제 만들었는지 남지 않고 서명도 못 한다. 릴리스는 주석 태그(-a, 서명은 -s)로 한다\n"
     "# 실험 브랜치에 찍은 태그로 릴리스가 나가지 않게, 태그 커밋이 보호된 브랜치의 기록 안에 있는지 확인한다",
     S5,
     [chk('올바른 릴리스 태그는 통과한다(옛 릴리스 포함)', C5A),
      chk('경량 태그·VERSION 불일치·main 밖·없는 태그는 막는다', C5B)])

b.choice('pre-commit 훅이 있는데 CI 에서 같은 검사를 또 돌리는 이유',
         '실습 1 처럼 문법 검사 훅을 만들어 팀에 알렸습니다. 그런데 팀장은 "같은 검사를 CI 에도 넣자" 고 합니다. 그 이유로 가장 알맞은 것은?',
         '훅 파일이 어디에 있고, 누가 그것을 끌 수 있는지 생각해 보세요.',
         ['훅은 clone 으로 따라오지 않는 각자의 파일이고, --no-verify 로 건너뛸 수 있다',
          'git 은 훅의 종료 코드를 경고로만 기록해서, 훅이 실패해도 커밋 자체는 그대로 만들어 둔다',
          '원격 서버가 push 받은 커밋을 다시 쓰면서 훅이 검사한 내용과 다른 파일이 저장소에 남는다',
          '훅은 root 가 아닌 사용자로만 실행되므로, 서버의 배포 계정에서 만든 커밋은 검사하지 못한다'], 0,
         '`.git/hooks` 는 저장소 기록에 들어가지 않아 clone 하는 사람에게 전해지지 않고(`core.hooksPath` 로 공유해도 각자 설정해야 합니다), `git commit --no-verify` 로 언제든 건너뛸 수 있습니다. '
         '그래서 훅은 "빨리 알려 주는 편의" 이고, 막는 것은 모든 커밋에 반드시 도는 CI(와 보호된 브랜치 규칙)가 합니다. pre-commit 이 0 이 아닌 값으로 끝나면 커밋은 만들어지지 않고, 원격은 받은 커밋을 다시 쓰지 않으며, 훅은 root 에서도 돕니다.')

b.fill('빌드 번호 순으로 오래된 결과물 고르기',
       '`ls` 로 본 결과물 이름이 `app-main-b9-1a2b3c4.tar.gz`, `app-main-b10-5d6e7f8.tar.gz`, `app-main-b11-9a0b1c2.tar.gz` 처럼 빌드 번호가 커집니다. 빌드 번호가 작은 것부터 늘어놓아 마지막 3개를 뺀 나머지(지울 것)를 고르려 합니다. 빈칸에 들어갈 옵션은?',
       '그냥 정렬하면 글자 순서라 `b10` 이 `b9` 보다 앞에 옵니다. 이름 안의 숫자 덩어리를 숫자로 비교하는 정렬이 필요합니다.',
       'ls app-main-b*.tar.gz | sort {0} | head -n -3',
       ['-V', '-n', '-r', '-u'], [0],
       '`sort -V`(버전 정렬)는 글자는 글자대로, 숫자 덩어리는 숫자로 비교해서 `b9 < b10 < b11` 로 놓습니다. `-n` 은 줄 맨 앞의 숫자로 비교하는데 이름이 `app-` 로 시작해 모두 0 으로 보고 글자 순서와 다를 바 없게 됩니다. '
       '`-r` 은 순서를 뒤집기만 하고, `-u` 는 같은 줄을 하나로 줄일 뿐입니다. 실습 4 처럼 번호만 뽑아 `sort -n` 하는 방법도 됩니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    3: '''# 앞에 | 가 있으면 while 이 따로 뜬 셸에서 돌아, 안에서 exit 해도 스크립트가 끝나지 않는다.
# 단계 목록을 파일에 담고 done < 파일 로 읽는다. 빈 줄도 함께 거른다
```edit /srv/ci/run.sh
-grep -v '^#' /srv/ci/stages.txt | while read -r name limit cmd; do
+grep -v '^ *#' /srv/ci/stages.txt | grep '[^ ]' > /tmp/stages.list
+while read -r name limit cmd; do
   echo "== $name"
```

# timeout 은 시간을 넘기면 명령을 끊고 124 로 끝난다.
# 단계 명령이 단계 목록을 입력으로 읽어 버리지 않게 입력을 /dev/null 로 막는다
```edit /srv/ci/run.sh
-  sh -c "$cmd"
-done
+  timeout "$limit" sh -c "$cmd" < /dev/null
+  rc=$?
+  if [ $rc -ne 0 ]; then
+    echo "failed $name $rc" > /srv/ci/status
+    exit $rc
+  fi
+done < /tmp/stages.list
+echo passed > /srv/ci/status
 echo "pipeline passed"
```

sh /srv/ci/run.sh; echo "exit $?"; cat /srv/ci/status

# 단계 명령의 표준 입력을 /dev/null 로 막지 않으면, 입력을 읽는 도구(ssh, 확인 질문 등)가 남은 단계 목록을 먹는다
# 'cmd | while ...' 대신 'while ... done < 파일' 로 쓰면 루프가 현재 셸에서 돌아 exit 가 스크립트를 끝낸다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    1: dict(file='/srv/ci/svc/.git/hooks/pre-commit', runs=['cd /srv/ci/svc; echo \'def x(:\' > app/calc.py; git add app/calc.py; git commit -m bad; echo "rc=$?"', 'cd /srv/ci/svc; git checkout HEAD -- app/calc.py; git status --short'], code=r'''
#!/bin/sh
# 스테이징된 파일의 문법을 본다. 0 이 아닌 값으로 끝나면 커밋이 막힌다
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
fail=0
# --diff-filter=ACMR 은 지운 파일을 뺀다
for f in $(git diff --cached --name-only --diff-filter=ACMR); do
  #[ 스테이징된 내용을 "$tmp/file" 에 담는다 (git show 에 ":파일이름" 을 주면 스테이징된 내용이 나온다)
  #> 작업 폴더의 파일을 검사하면, 스테이징한 뒤에 고친 내용을 보게 된다
  git show ":$f" > "$tmp/file"
  #]
  case $f in
    #[ .py 는 python3 -m py_compile 로, .sh 는 sh -n 으로 "$tmp/file" 을 검사하고, 틀리면 fail=1 로 둔다
    #> 두 명령 모두 실행하지 않고 문법만 본다. || 뒤는 앞 명령이 실패했을 때만 돈다
    *.py) python3 -m py_compile "$tmp/file" || fail=1 ;;
    *.sh) sh -n "$tmp/file" || fail=1 ;;
    #]
  esac
done
exit $fail
'''),
    2: dict(file='/srv/ci/pr-check.sh', runs=['git -C /srv/ci/origin.git branch', 'for b in $(git -C /srv/ci/origin.git branch | tr -d \' *\' | grep -v \'^main$\'); do sh /srv/ci/pr-check.sh $b > /dev/null 2>&1; echo "$b rc=$?"; done'], code=r'''
#!/bin/sh
# 사용: pr-check.sh 브랜치  ->  최신 main 과 합친 결과로 테스트한다
set -e                          # 한 명령이라도 실패하면 그 자리에서 실패로 끝난다
w=$(mktemp -d)
trap 'rm -rf "$w"' EXIT         # 끝날 때 임시 폴더를 지운다

#[ /srv/ci/origin.git 을 "$w/repo" 로 받아 들어가고, main 에서 origin/브랜치($1) 를 병합한다 (편집기가 뜨지 않게 --no-edit)
#> 새로 받은 사본에서 합치므로 원격은 바뀌지 않는다. 충돌하면 git merge 가 실패하고 set -e 가 거기서 끝낸다
git clone -q /srv/ci/origin.git "$w/repo"
cd "$w/repo"
git checkout -q main
git merge -q --no-edit "origin/$1"
#]

#[ 합친 결과에서 테스트를 돌린다
#> 마지막 명령의 종료 코드가 스크립트의 종료 코드가 된다
#| exit 1
sh test.sh
#]
'''),
    4: dict(file='/srv/ci/publish.sh', runs=['echo hi > /tmp/a.tgz; for n in 8 9 10 11; do sh /srv/ci/publish.sh /tmp/a.tgz feature/login $n 0123456789abcdef; done; ls /srv/artifacts/*'], desc=[('를 만드세요(`sh` 로 실행합니다). 지금은 모두 `app.tar.gz` 하나로 덮어써서 어느 빌드의 것인지 모릅니다.', '를 마저 채우세요(`sh` 로 실행합니다). 지금까지는 모두 `app.tar.gz` 하나로 덮어써서 어느 빌드의 것인지 몰랐습니다.')], code=r'''
#!/bin/sh
# 사용: publish.sh 파일 브랜치 빌드번호 커밋해시
set -eu
src=$1; build=$3; sha=$4

branch=$2
#[ 영문·숫자·점·밑줄·빼기가 아닌 글자를 모두 - 로 바꾼다 (tr 의 -c 는 "이 글자들이 아닌 것")
#> feature/login 의 / 를 그대로 두면 폴더가 하나 더 생긴다. printf 는 echo 와 달리 끝에 줄바꿈을 붙이지 않는다
branch=$(printf %s "$2" | tr -c 'A-Za-z0-9._-' '-')
#]
dir=/srv/artifacts/$branch
name=app-$branch-b$build-$(printf %s "$sha" | cut -c1-7).tar.gz
mkdir -p "$dir"

#[ 같은 이름이 이미 있으면 내용을 견주어(cmp) 다르면 1 로 끝낸다. 없으면 복사한다
#> cmp -s 는 아무것도 찍지 않고, 내용이 같으면 0 이다. 같은 내용을 다시 올리는 재시도는 성공으로 친다
#| cp "$src" "$dir/$name"
if [ -e "$dir/$name" ]; then
  cmp -s "$src" "$dir/$name" || { echo "내용이 다른 파일이 이미 있습니다: $name" >&2; exit 1; }
else
  cp "$src" "$dir/$name"
fi
#]
cd "$dir"
sha256sum "$name" > "$name.sha256"

if [ "$2" != main ]; then
  # 이 폴더에 있는 빌드 번호들
  builds=$(ls | grep '\.tar\.gz$' | sed 's/.*-b\([0-9]*\)-[^-]*$/\1/')
  old=""
  #[ builds 를 숫자로 정렬해, 가장 큰 3개를 뺀 나머지를 old 에 담는다 (sort 와 head)
  #> 글자로 정렬하면 10 이 9 보다 앞에 온다. head -n -3 은 끝의 3줄만 뺀 나머지다
  old=$(echo "$builds" | sort -n | head -n -3)
  #]
  for b in $old; do
    rm -f app-"$branch"-b"$b"-*
  done
fi
'''),
    5: dict(file='/srv/ci/release-check.sh', runs=['git -C /srv/ci/repo log --oneline --graph --all --decorate', 'for t in $(git -C /srv/ci/repo tag); do sh /srv/ci/release-check.sh $t; echo "rc=$?"; done'], code=r'''
#!/bin/sh
# 사용: release-check.sh 태그  ->  믿어도 되는 릴리스 태그면 0
t=$1
cd /srv/ci/repo || exit 1

kind=""
#[ 태그 refs/tags/$t 의 종류를 kind 에 담는다 (git cat-file -t)
#> 주석 태그는 tag, 경량 태그는 커밋을 바로 가리켜 commit 이 나온다. 태그가 없으면 빈 값이다
kind=$(git cat-file -t "refs/tags/$t" 2>/dev/null)
#]
[ "$kind" = tag ] || { echo "주석 태그가 아니거나 없습니다: $t"; exit 1; }

version=""
#[ 그 태그의 커밋에 든 VERSION 파일 내용을 version 에 담는다 (git show 태그:파일)
#> 작업 폴더의 VERSION 이 아니라 태그가 가리키는 커밋의 것을 본다
version=$(git show "refs/tags/$t:VERSION" 2>/dev/null)
#]
[ "$t" = "v$version" ] || { echo "태그 $t 와 VERSION $version 이 다릅니다"; exit 1; }

#[ 태그가 main 의 기록 안에 없으면 1 로 끝낸다 (git merge-base --is-ancestor 앞 뒤)
#> --is-ancestor A B 는 A 가 B 의 기록 안에 있으면 0 이다
git merge-base --is-ancestor "refs/tags/$t" main || { echo "main 에 없는 커밋입니다"; exit 1; }
#]
echo "ok: $t"
'''),
})

if __name__ == '__main__':
    preview(b)
