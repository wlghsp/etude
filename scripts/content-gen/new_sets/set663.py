import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 663: Git 이력 다듬기 심화 손연습 — rebase 전후 range-diff 로 비교, --autostash, rebase -x 로 커밋마다 서명 달기,
# 작업 중인 채로 worktree 에서 긴급 수정, 폴더를 손으로 지운 worktree 정리(prune), 중첩 서브모듈 재귀 초기화, 서브모듈을 태그에 고정, cherry-pick -x 범위.
# 비교한 기존 터미널 세트(Git): 476(rebase --onto·fixup+autosquash·squash·reword·drop·순서 바꾸기·충돌 이어가기·--abort·rebase -x 로 제목 기록),
#  373(rebase 기본·충돌 이어가기), 625(포크 upstream rebase), 491(worktree add 로 작업 폴더 하나 더), 627(서브모듈 추가·--recurse-submodules 복제·--remote 로 최신 올리기·팀원 버전 맞추기·상태 읽기·제거),
#  368(cherry-pick 한 개·-x 한 개), 656(릴리스 태그에서 브랜치 따기), 640(reset·revert), 655·657(패치·훅·객체 정리).
# 새로운 점(어느 세트에도 없음 — DB·set6xx 의 range-diff / autostash / worktree prune / --recursive / 태그 고정 / 범위 cherry-pick -x 검색 결과 0건):
#  1) range-diff 로 rebase 전후에서 "내용이 달라진 커밋"만 골라내기(476 은 rebase 를 하는 쪽, 비교 도구는 없음)
#  2) 고치던 파일이 있는 채로 rebase 하기(--autostash, 476·373 은 깨끗한 작업 폴더)
#  3) rebase -x 로 이력을 다시 쓰기(서명 trailer 를 모든 커밋에. 476 의 -x 는 명령 결과를 기록만 함)
#  4) 작업(WIP)을 건드리지 않고 worktree 로 main 긴급 수정(491 은 폴더를 하나 더 만들어 보기만, stash·switch 는 못 쓰게 reflog 로 확인)
#  5) 폴더를 rm 으로 지운 worktree 의 등록 정보 정리(prune) — 브랜치가 "이미 다른 곳에 체크아웃됨"으로 막히는 상황
#  6) 서브모듈 안의 서브모듈까지 재귀로 받기(627 은 한 단계)  7) 서브모듈을 최신이 아니라 특정 태그 버전에 고정(627 은 --remote 최신)
#  8) 연속한 커밋 범위를 cherry-pick -x 로 가져가고 원본 해시 trailer 를 하나씩 대조(368 은 단일 커밋).
# 샌드박스 linux. Git 2.34.1 은 로컬 경로 서브모듈을 기본 거부하므로 setup 에서 protocol.file.allow=always 를 켠다.

INIT = """git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main
git config --global protocol.file.allow always
rm -rf /tmp/rd /tmp/as /tmp/so /tmp/shop /tmp/hotfix /tmp/pr /tmp/wt-exp /tmp/util.git /tmp/core.git /tmp/app.git /tmp/lib.git /tmp/b /tmp/work /tmp/app /tmp/cp /srv/lab /tmp/*.txt
mkdir -p /srv/lab
ci() { printf "$2\\n" > "$1"; git add "$1"; git commit -qm "$3"; }
"""
LOGIN = 'form\\nfield=id\\nfield=pw\\nbutton=ok\\nlabel=login\\nhelp=none'
LOGOUT = 'logout\\nbutton=out\\nlabel=bye\\nredirect=home\\nclear=yes\\nlog=yes'
DOC = 'usage\\nstep=1\\nstep=2\\nstep=3\\nnote=ok\\nend=yes'

b = SetBuilder(663, 'Git 이력 다듬기 심화 손연습: range-diff 로 전후 비교, --autostash, rebase -x 서명, worktree 긴급 수정과 prune, 중첩 서브모듈, 태그 고정, 범위 cherry-pick -x',
               'rebase 의 기본(squash·reword·--onto 등)을 넘어, 실무에서 이력을 다듬다가 만나는 상황을 직접 해 봅니다. rebase 전후를 range-diff 로 비교해 내용이 달라진 커밋 찾기, 고치던 파일이 있는 채로 rebase 하기, rebase -x 로 모든 커밋에 서명 달기, 작업을 건드리지 않고 worktree 로 긴급 수정하기, 폴더를 손으로 지운 worktree 정리하기, 서브모듈 속 서브모듈까지 받기, 서브모듈을 특정 태그에 고정하기, 연속한 커밋 범위를 출처를 남기며 가져가기까지 다룹니다.',
               'linux', 'Git', 49, 431, '🔬',
               [{"title": "git range-diff 문서", "url": "https://git-scm.com/docs/git-range-diff"}, {"title": "git rebase 문서", "url": "https://git-scm.com/docs/git-rebase"}, {"title": "git worktree 문서", "url": "https://git-scm.com/docs/git-worktree"}, {"title": "git submodule 문서", "url": "https://git-scm.com/docs/git-submodule"}, {"title": "git cherry-pick 문서", "url": "https://git-scm.com/docs/git-cherry-pick"}], 1)

# 1
b.nt('rebase 전후에서 내용이 달라진 커밋 찾기',
     '`/tmp/rd` 에 기능 브랜치의 옛 버전 `feature-old` (태그 `before` 위 커밋 5개)와, 최신 main 위에 다시 올리며 손본 `feature-new` (커밋 5개)가 있습니다. 커밋 제목은 둘이 같지만 **패치 내용이 달라진 커밋이 두 개** 있습니다. 어느 커밋인지 찾아 **제목을 한 줄에 하나씩** `/tmp/changed.txt` 에 적으세요. 브랜치는 건드리지 않습니다.',
     '두 브랜치의 기준이 달라 한 번에 줄 수 없습니다. 이력 두 구간을 나란히 놓고 커밋끼리 짝지어 비교해 주는 명령이 있습니다(참고 문서). 출력의 맨 가운데 기호가 짝의 상태입니다.',
     "cd /tmp/rd\ngit range-diff before..feature-old main..feature-new\n# 가운데 기호: = 같음, ! 패치가 달라짐, < 옛 쪽에만, > 새 쪽에만\ngit range-diff before..feature-old main..feature-new | grep ' ! ' | sed 's/.* ! [0-9]*: *[0-9a-f]* //' > /tmp/changed.txt\ncat /tmp/changed.txt\n\n# git diff feature-old feature-new 는 최종 파일 차이만 보여 주고, range-diff 는 커밋별로 짝지어 어느 커밋이 달라졌는지 알려 준다",
     INIT + """git init -q /tmp/rd && cd /tmp/rd
ci base.txt base init && git tag before
git switch -qc feature-old
ci login.txt '""" + LOGIN + """' 'feat: 로그인 폼'
ci session.txt 'ttl=30\\nrenew=yes\\nstore=memory\\ncookie=sid\\nsecure=yes\\nsamesite=lax\\nhttponly=yes\\npath=/\\ndomain=example.com\\nmax_idle=15\\nrotate=yes\\nlog=audit\\nalert=none\\nnote=ok' 'feat: 세션 만료 처리'
ci logout.txt '""" + LOGOUT + """' 'feat: 로그아웃 버튼'
ci doc.txt '""" + DOC + """' 'docs: 사용법'
ci pw.txt 'min=8\\nupper=yes\\nlower=yes\\ndigit=yes\\nsymbol=no\\nhistory=3\\nexpire=90\\nlockout=5\\nreset=mail\\nhint=off\\nreuse=no\\nbreach=check\\nnote=ok' 'feat: 비밀번호 규칙'
git switch -q main
ci other.txt x 'main: 설정 갱신'
git switch -qc feature-new
ci login.txt '""" + LOGIN + """' 'feat: 로그인 폼'
ci session.txt 'ttl=60\\nrenew=yes\\nstore=memory\\ncookie=sid\\nsecure=yes\\nsamesite=lax\\nhttponly=yes\\npath=/\\ndomain=example.com\\nmax_idle=15\\nrotate=yes\\nlog=audit\\nalert=none\\nnote=ok' 'feat: 세션 만료 처리'
ci logout.txt '""" + LOGOUT + """' 'feat: 로그아웃 버튼'
ci doc.txt '""" + DOC + """' 'docs: 사용법'
ci pw.txt 'min=12\\nupper=yes\\nlower=yes\\ndigit=yes\\nsymbol=no\\nhistory=3\\nexpire=90\\nlockout=5\\nreset=mail\\nhint=off\\nreuse=no\\nbreach=check\\nnote=ok' 'feat: 비밀번호 규칙'
git switch -q main
git rev-parse feature-old feature-new | md5sum > /srv/lab/refs
""",
     [chk('두 줄이 적혀 있다', '[ "$(grep -vc "^[[:space:]]*$" /tmp/changed.txt 2>/dev/null)" = 2 ]'),
      chk('달라진 두 커밋의 제목이다', '[ "$(grep -v "^[[:space:]]*$" /tmp/changed.txt | LC_ALL=C sort | tr "\\n" "|")" = "$(printf "%s\\n%s\\n" "feat: 비밀번호 규칙" "feat: 세션 만료 처리" | LC_ALL=C sort | tr "\\n" "|")" ]'),
      chk('두 브랜치는 그대로다', '[ "$(git -C /tmp/rd rev-parse feature-old feature-new | md5sum)" = "$(cat /srv/lab/refs)" ]')])
# 2
b.nt('고치던 파일이 있는 채로 rebase 하기',
     '`/tmp/as` 의 `feature` 브랜치를 최신 `main` 위로 rebase 하려는데, `notes.txt` 를 고치던 중이라(아직 커밋하지 않음) git 이 거절합니다. 이 변경을 **커밋하지 말고**, rebase 가 끝난 뒤에도 `notes.txt` 에 **고치던 내용이 그대로 남아 있게** 하세요. feature 의 커밋 1개는 main 위에 그대로 얹혀야 합니다.',
     '작업 폴더가 깨끗하지 않으면 rebase 가 시작되지 않습니다. 변경을 잠깐 치웠다가 끝나면 되돌려 놓는 일을 rebase 가 스스로 해 주는 옵션이 있습니다(참고 문서).',
     "cd /tmp/as\ngit rebase main\n# error: cannot rebase: You have unstaged changes.\ngit rebase --autostash main\ngit status --short\ngit log --oneline\n\n# git config rebase.autoStash true 로 켜 두면 옵션 없이도 같은 일을 한다. 직접 stash → rebase → stash pop 해도 결과는 같다",
     INIT + """git init -q /tmp/as && cd /tmp/as
ci a.txt a1 init && ci b.txt b1 'init b' && ci notes.txt memo 'init notes'
git switch -qc feature
ci a.txt 'a1\\nfeature line' 'feat: 기능 추가'
git switch -q main
ci b.txt 'b1\\nmain line' 'main: b 갱신'
git switch -q feature
printf 'memo\\nWIP: 점검 중\\n' > notes.txt
""",
     [chk('feature 가 main 위에 얹혔다', 'cd /tmp/as && git merge-base --is-ancestor main feature && [ "$(git rev-list --count main..feature)" = 1 ] && [ "$(git log -1 --format=%s feature)" = "feat: 기능 추가" ]'),
      chk('feature 에 있고 변경은 커밋되지 않았다', 'cd /tmp/as && [ "$(git symbolic-ref --short HEAD)" = feature ] && ! git show HEAD:notes.txt | grep -q WIP && [ "$(git status --porcelain)" = " M notes.txt" ]'),
      chk('고치던 내용이 그대로고 보관함은 비었다', 'cd /tmp/as && git show feature:a.txt | grep -q "feature line" && git show feature:b.txt | grep -q "main line" && grep -qx "WIP: 점검 중" notes.txt && [ -z "$(git stash list)" ]')])
# 3
b.nt('rebase 로 모든 커밋에 서명 달기',
     '`/tmp/so` 의 `feature` 브랜치에는 `base` 태그 위에 커밋 3개(`add a`, `add b`, `add c`)가 있습니다. 회사 규칙이 "모든 커밋에 `Signed-off-by` 줄이 있어야 한다"로 바뀌었습니다. **세 커밋 각각**에 서명(현재 git 사용자 이름·이메일)이 들어가도록 이력을 고치세요. 제목과 파일 내용, `base` 위치는 그대로입니다.',
     'rebase 가 커밋마다 명령을 실행해 주는 옵션과, 방금 커밋에 서명만 더하는 방법을 합쳐 보세요.',
     "cd /tmp/so\ngit rebase -x 'git commit --amend --no-edit -s' base\ngit log --format='%s%n%b' base..feature\n\n# git rebase --signoff base 도 같은 결과다. 맨 위 커밋만 --amend -s 하면 나머지 둘에는 서명이 없다",
     INIT + """git init -q /tmp/so && cd /tmp/so
ci init.txt i init && git tag base
git switch -qc feature
ci a.txt a 'add a' && ci b.txt b 'add b' && ci c.txt c 'add c'
git tag orig
""",
     [chk('세 커밋 모두 서명이 한 줄씩 있다', 'cd /tmp/so && [ "$(git rev-list --count base..feature)" = 3 ] && for c in $(git rev-list base..feature); do [ "$(git show -s --format=%B $c | grep -c "^Signed-off-by: tester <tester@example.com>$")" = 1 ] || exit 1; done'),
      chk('제목과 순서가 그대로다', 'cd /tmp/so && [ "$(git log --reverse --format=%s base..feature | tr "\\n" "|")" = "add a|add b|add c|" ]'),
      chk('파일 내용과 기준점은 그대로다', 'cd /tmp/so && git diff --quiet orig feature && [ "$(git merge-base base feature)" = "$(git rev-parse base)" ] && [ "$(git symbolic-ref --short HEAD)" = feature ]')])
# 4
b.nt('작업 중인 채로 main 긴급 수정하기',
     '`/tmp/shop` 은 `feature` 브랜치에서 쿠폰 작업 중이라 `cart.txt` 가 고쳐져 있고 `wip-note.txt` 도 있습니다(둘 다 커밋 전). 이때 `main` 의 `VERSION` 파일을 `1.0.1` 로 고치는 **긴급 수정 커밋 하나**를 `main` 에 만들어야 합니다.\n\n작업 중인 변경을 **보관함에 치우거나 브랜치를 옮기지 말고**, 이 저장소에 `main` 용 작업 폴더를 하나 더 만들어서 처리하세요. 끝난 뒤에도 `/tmp/shop` 은 `feature` 에서 작업 중이던 상태 그대로여야 합니다.',
     '한 저장소에서 브랜치마다 폴더를 따로 가질 수 있는 기능이 있습니다. 새 폴더에서 main 을 열어 고치고 커밋하면, 원래 폴더는 건드리지 않습니다.',
     "cd /tmp/shop\ngit worktree add /tmp/hotfix main\ncd /tmp/hotfix\nprintf '1.0.1\\n' > VERSION\ngit commit -am 'hotfix: 1.0.1'\ncd /tmp/shop\ngit worktree remove /tmp/hotfix\ngit status --short\n\n# 같은 브랜치(main)는 한 폴더에서만 열 수 있다. 원래 폴더의 HEAD 는 움직이지 않으므로 작업 중이던 파일이 그대로 남는다",
     INIT + """git init -q /tmp/shop && cd /tmp/shop
ci VERSION 1.0 'release 1.0' && git tag v1.0
git switch -qc feature
ci cart.txt 'cart v1\\nitems=0' 'feat: 장바구니'
printf 'cart v1\\nitems=0\\nWIP: 쿠폰 작업 중\\n' > cart.txt
printf 'todo\\n' > wip-note.txt
git reflog HEAD | wc -l > /srv/lab/rl
""",
     [chk('main 에 수정 커밋 하나가 생겼다', 'cd /tmp/shop && [ "$(git rev-list --count v1.0..main)" = 1 ] && [ "$(git show main:VERSION)" = 1.0.1 ] && [ "$(git diff --name-only v1.0 main)" = VERSION ]'),
      chk('작업 폴더 쪽 HEAD 를 옮기지 않았다', 'cd /tmp/shop && [ "$(git symbolic-ref --short HEAD)" = feature ] && [ "$(git reflog HEAD | wc -l)" = "$(cat /srv/lab/rl)" ]'),
      chk('고치던 파일이 그대로고 보관함은 비었다', 'cd /tmp/shop && grep -qx "WIP: 쿠폰 작업 중" cart.txt && [ -f wip-note.txt ] && [ -z "$(git stash list)" ]')])
# 5
b.nt('폴더를 지운 worktree 때문에 막힌 브랜치',
     '`/tmp/pr` 에서 `exp` 브랜치에 실험 커밋이 있는데, 예전에 이 브랜치를 위해 만든 작업 폴더 `/tmp/wt-exp` 를 누군가 `rm -rf` 로 지워 버렸습니다. 지금 `git switch exp` 를 하면 "이미 다른 곳에 체크아웃됨"이라며 막힙니다.\n\n**강제로 우회하는 옵션을 쓰지 말고**, 남은 등록 정보를 정리해서 `/tmp/pr` 에서 `exp` 를 체크아웃하세요. worktree 목록에는 `/tmp/pr` 하나만 남아야 하고, `exp` 의 커밋은 그대로여야 합니다.',
     '폴더는 사라졌어도 git 은 그 worktree 를 `.git` 안에 기억하고 있습니다. 목록을 보고, 사라진 폴더의 등록만 지워 주는 정리 명령을 쓰세요.',
     "cd /tmp/pr\ngit worktree list           # /tmp/wt-exp ... prunable 이 보인다\ngit switch exp                # fatal: 'exp' is already checked out at ...\ngit worktree prune\ngit switch exp\ngit worktree list\n\n# git worktree remove --force /tmp/wt-exp 도 가능하다. switch --ignore-other-worktrees 는 등록을 그대로 둔 채 우회할 뿐이라 정리가 아니다",
     INIT + """git init -q /tmp/pr && cd /tmp/pr
ci main.txt m 'init'
git worktree add -q -b exp /tmp/wt-exp
cd /tmp/wt-exp && ci exp.txt 'exp work' 'exp: 실험 커밋'
cd /tmp/pr && git rev-parse exp > /srv/lab/exp
rm -rf /tmp/wt-exp
""",
     [chk('/tmp/pr 이 exp 를 체크아웃했다', '[ "$(git -C /tmp/pr symbolic-ref --short HEAD 2>/dev/null)" = exp ]'),
      chk('worktree 가 /tmp/pr 하나만 남았다', '[ "$(git -C /tmp/pr worktree list | wc -l)" = 1 ] && [ ! -e /tmp/wt-exp ] && [ -z "$(ls /tmp/pr/.git/worktrees 2>/dev/null)" ]'),
      chk('exp 의 실험 커밋이 그대로다', '[ "$(git -C /tmp/pr rev-parse exp)" = "$(cat /srv/lab/exp)" ]')])
# 6
NESTED = INIT + """mkdir -p /tmp/b
git init -q --bare /tmp/util.git
git clone -q /tmp/util.git /tmp/b/util 2>/dev/null; cd /tmp/b/util && ci VERSION 'util v1' 'util v1' && git push -q origin main
git init -q --bare /tmp/core.git
git clone -q /tmp/core.git /tmp/b/core 2>/dev/null; cd /tmp/b/core && ci core.txt 'core v1' 'core v1' && git submodule -q add /tmp/util.git vendor/util && git commit -qm 'add util' && git push -q origin main
git init -q --bare /tmp/app.git
git clone -q /tmp/app.git /tmp/b/app 2>/dev/null; cd /tmp/b/app && ci README.md app 'init' && git submodule -q add /tmp/core.git libs/core && git commit -qm 'add core' && git push -q origin main
git clone -q /tmp/app.git /tmp/work
cd /tmp
"""
b.nt('서브모듈 속 서브모듈까지 받기',
     '`/tmp/work` 는 `/tmp/app.git` 을 **옵션 없이** 복제한 것이라 서브모듈 폴더가 비어 있습니다. 이 앱은 `libs/core` 서브모듈을 쓰고, 그 `libs/core` 안에도 `vendor/util` 서브모듈이 또 들어 있습니다. 복제를 다시 하지 말고 `/tmp/work` 에서 **두 단계 모두** 기록된 커밋대로 받아, `/tmp/work/libs/core/vendor/util/VERSION` 이 보이게 하세요.',
     '서브모듈을 받는 명령을 한 번만 쓰면 한 단계만 채워집니다. 안쪽 서브모듈까지 되풀이해서 들어가 받게 하는 옵션이 있습니다.',
     "cd /tmp/work\ngit submodule update --init --recursive\ncat libs/core/vendor/util/VERSION\ngit submodule status --recursive\n\n# --recursive 가 없으면 libs/core 만 채워지고 vendor/util 은 비어 있다. 처음부터 git clone --recurse-submodules 로 받아도 된다",
     NESTED,
     [chk('가장 안쪽 파일이 보인다', '[ "$(cat /tmp/work/libs/core/vendor/util/VERSION 2>/dev/null)" = "util v1" ]'),
      chk('바깥 서브모듈이 기록된 커밋이다', 'a=$(git -C /tmp/work/libs/core rev-parse HEAD 2>/dev/null); [ -n "$a" ] && [ "$a" = "$(git -C /tmp/work ls-tree HEAD libs/core | awk "{print \\$3}")" ]'),
      chk('안쪽 서브모듈도 기록된 커밋이다', 'a=$(git -C /tmp/work/libs/core/vendor/util rev-parse HEAD 2>/dev/null); [ -n "$a" ] && [ "$a" = "$(git -C /tmp/work/libs/core ls-tree HEAD vendor/util | awk "{print \\$3}")" ]')])
# 7
b.nt('서브모듈을 특정 태그 버전에 고정하기',
     '`/tmp/app` 은 공용 라이브러리 `/tmp/lib.git` 을 `libs/lib` 서브모듈로 쓰는데, 지금은 main 의 맨 끝(아직 출시 전인 커밋)을 가리키고 있습니다. 출시된 **`v2.0` 태그 버전**에 고정해야 합니다. 서브모듈이 `v2.0` 이 가리키는 커밋을 쓰도록 바꾸고, 그 변경을 **커밋 하나**로 남기세요. (`.gitmodules` 는 건드리지 않고, push 는 하지 않습니다)',
     '서브모듈 폴더 안은 독립된 저장소입니다. 그 안에서 원하는 버전으로 옮긴 뒤, 부모 저장소에서 바뀐 포인터를 기록하면 됩니다. "원격 최신으로 올리는" 방식은 태그가 아닌 브랜치 끝으로 갑니다.',
     "cd /tmp/app\ngit -C libs/lib checkout v2.0\ngit status --short           # M libs/lib\ngit add libs/lib\ngit commit -m 'pin lib to v2.0'\ngit submodule status\n\n# 부모는 브랜치 이름이 아니라 커밋 해시를 기록한다. 태그가 가리키는 커밋을 가리키게 한 것이다",
     INIT + """git init -q --bare /tmp/lib.git
git clone -q /tmp/lib.git /tmp/b 2>/dev/null; cd /tmp/b
ci VERSION 'lib v1' 'lib v1' && git tag v1.0
ci VERSION 'lib v2' 'lib v2' && git tag v2.0
ci VERSION 'lib v3 wip' 'lib v3 (출시 전)'
git push -q origin main --tags
git init -q --bare /tmp/app.git
git clone -q /tmp/app.git /tmp/app 2>/dev/null; cd /tmp/app
ci README.md app init && git submodule -q add /tmp/lib.git libs/lib && git commit -qm 'add lib submodule' && git push -q origin main
cd /tmp
""",
     [chk('기록된 포인터가 v2.0 이 가리키는 커밋이다', '[ "$(git -C /tmp/app ls-tree HEAD libs/lib | awk "{print \\$3}")" = "$(git --git-dir=/tmp/lib.git rev-parse v2.0^{commit})" ]'),
      chk('커밋이 하나 늘었고 .gitmodules 는 그대로다', 'cd /tmp/app && [ "$(git rev-list --count HEAD)" = 3 ] && git diff --quiet HEAD~1 HEAD -- .gitmodules'),
      chk('작업이 깔끔히 끝났다', '[ -z "$(git -C /tmp/app status --porcelain)" ]')])
# 8
b.nt('연속한 수정 커밋을 출처 표시와 함께 가져가기',
     '`/tmp/cp` 의 `main` 에는 `base` 태그 뒤로 커밋 4개가 쌓여 있습니다. 앞의 세 개(`fix:` 로 시작)는 연속한 버그 수정이고, 맨 끝 `feat: 새 대시보드 (미완성)` 은 아직 내보내면 안 됩니다. `release` 브랜치로 **앞의 세 수정 커밋만, 같은 순서로** 가져오세요. 각 커밋 메시지에는 **원본 커밋 해시를 알리는 줄**이 자동으로 붙어야 합니다.',
     '커밋 하나씩 반복하지 않고 범위로 줄 수 있습니다. 범위의 시작은 포함되지 않는다는 점에 주의하세요. 출처 줄을 붙이는 옵션은 참고 문서에서 찾습니다.',
     "cd /tmp/cp\ngit switch release\ngit cherry-pick -x base..main~1\ngit log --format='%h %s%n%b' base..release\n\n# base..main~1 은 base 는 빼고 그 뒤부터 main~1 까지(수정 세 개). main~4..main~1 도 같다. -x 가 '(cherry picked from commit ...)' 줄을 붙인다",
     INIT + """git init -q /tmp/cp && cd /tmp/cp
ci app.txt v1 'init' && git tag base && git branch release
ci timeout.txt 'timeout=30' 'fix: 타임아웃 처리'
ci typo.txt 'hello' 'fix: 오타 정정'
ci loglevel.txt 'level=info' 'fix: 로그 레벨 조정'
ci dash.txt 'dashboard wip' 'feat: 새 대시보드 (미완성)'
""",
     [chk('release 에 커밋이 세 개 늘었고 내용이 같다', 'cd /tmp/cp && git diff --quiet main~1 release && [ "$(git rev-list --count base..release)" = 3 ] && git merge-base --is-ancestor base release'),
      chk('제목과 순서가 원본과 같다', 'cd /tmp/cp && git log --reverse --format=%s base..release > /tmp/rel.txt && git log --reverse --format=%s base..main | head -3 > /tmp/ori.txt && cmp -s /tmp/rel.txt /tmp/ori.txt'),
      chk('각 커밋에 원본 해시 줄이 붙었다', 'cd /tmp/cp && set -- $(git rev-list --reverse base..release) && for o in $(git rev-list --reverse base..main | head -3); do c=$1; shift; git show -s --format=%B $c | grep -q "^(cherry picked from commit $o)$" || exit 1; done')])
# 9
b.choice('range-diff 출력의 기호 읽기', '`git range-diff 옛범위 새범위` 의 결과에서, 옛 범위에는 **없고** 새 범위에만 새로 생긴 커밋 줄에 붙는 기호는 무엇일까요?', '어느 쪽 범위에서 어느 쪽으로 가는지 방향을 떠올려 보세요.',
         ['>', '<', '=', '!'], 0,
         '`>` 는 새 범위에만 있는 커밋, `<` 는 옛 범위에만 있는 커밋(rebase 도중 drop 한 것 등)입니다. `=` 는 짝이 있고 패치 내용도 같은 커밋, `!` 는 짝은 있지만 패치 내용이 달라진 커밋이라 `!` 줄 아래에 무엇이 달라졌는지가 이어서 나옵니다. 1번 실습에서는 `!` 가 붙은 두 줄만 고르면 됩니다.')
# 10
b.fill('중첩 서브모듈까지 한 번에 받기', '서브모듈 안에 서브모듈이 또 있을 때, 모든 단계를 기록된 커밋대로 받는 명령을 완성하세요.', '6번 실습에서 한 단계만 채워지는 문제를 풀었습니다.',
       'git submodule update --init {0}', ['--recursive', '--remote --depth 1', '--rebase --jobs 4', '--merge --no-fetch', '--force --checkout'], [0],
       '`--recursive` 는 서브모듈 안의 서브모듈까지 되풀이해서 받습니다. `--remote` 는 기록된 커밋이 아니라 원격의 최신으로 가고, `--rebase`·`--merge` 는 받을 때 서브모듈 안의 내 작업과 합치는 방식을 정하며, `--force` 는 작업 폴더의 변경을 버리고 맞춥니다.')
# 11
b.order('rebase 뒤 원격에 덮어 올리는 안전한 순서', '이미 원격에 올린 내 기능 브랜치를 최신 main 위로 다시 올리고(rebase) 원격에 반영하는 순서입니다. 도중에 충돌이 나서 해결하는 경우를 포함하고, 비교는 rebase 가 모두 끝난 뒤에 하며, 비교 결과가 괜찮을 때만 올립니다. 올바른 순서로 놓으세요.', '올리는 것은 가장 마지막입니다.',
        ['git push --force-with-lease 로 원격을 갱신한다', 'git rebase main 으로 최신 main 위에 얹는다', '충돌 파일을 고치고 git add 한 뒤 git rebase --continue 로 끝낸다', 'git branch backup 으로 rebase 전 위치에 이름을 붙여 둔다', 'git range-diff 로 backup 과 현재 이력을 비교해 의도하지 않은 변경이 없는지 본다'], [3, 1, 2, 4, 0],
        '먼저 `backup` 으로 이전 위치를 남겨 두면 rebase 가 잘못돼도 돌아갈 수 있고, 그 이름이 range-diff 의 비교 대상이 됩니다. rebase 와 충돌 해결을 끝낸 뒤 range-diff 로 커밋별 변화를 확인하고, 이력이 바뀐 브랜치는 `--force-with-lease` 로 올려 다른 사람의 새 커밋을 덮지 않게 합니다.')

if __name__ == '__main__':
    preview(b)
