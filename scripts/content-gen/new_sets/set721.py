import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 721: Git 이력 다듬기 심화 손연습 4 — 서브모듈 포인터 충돌, 서브모듈 일괄 점검(foreach), submodule.recurse 로 pull 때 자동 맞추기,
# 서브모듈 변경 내용 읽기(diff --submodule=log), 원격이 이력을 고쳐 쓴 뒤 rebase(fork-point), rebase 에서 충돌을 내 쪽으로 자동 해결(-X theirs),
# rebase 가 멈춘 채로 남은 할 일 고치기(--edit-todo), 브랜치 없이 태그 시점 둘을 나란히 열기(worktree).
# 비교한 기존 세트(Git terminal 전체 + 퀴즈 전체): 476(--onto·fixup+autosquash·squash·reword·drop·순서·충돌 --continue·--abort·-x), 373(rebase 기본), 625(포크 upstream rebase),
#   477(병합 충돌·--ours/--theirs·-X theirs 병합·rerere), 491(worktree add), 627(서브모듈 추가·--recurse-submodules 복제·--remote·팀원 버전·상태 읽기·제거),
#   663(range-diff·--autostash·rebase -x 서명·worktree hotfix/prune·중첩 서브모듈·태그 고정·cherry-pick 범위 -x), 674(edit 로 커밋 쪼개기·--rebase-merges·fixup=reword·--skip·worktree lock·set-url/sync·sparse-checkout·--root),
#   704(worktree repair·push on-demand·set-branch·filter-branch·subdirectory-filter·git cherry·absorbgitdirs), 705(병합 사전 점검·병합 멈추기), 686(병합 도구들), 696/697(범위 읽기·옛 시점 빌드), 640(reset·revert),
#   DB 퀴즈 161·172·176·184·319·321·322(rebase -i·worktree·서브모듈 개념·--ours/--theirs 방향 등 개념 퀴즈) 와 set64x~717 제목.
# 새로운 점(DB·set 파일 검색: fork-point 자동 감지, --edit-todo, submodule foreach, submodule.recurse, --submodule=log, 서브모듈 포인터 병합 충돌 결과 0건):
#   1) 서브모듈 포인터가 갈라져서 난 충돌(gitlink)을 서브모듈 안에서 병합해 풀기 — 627 은 한쪽만 올리는 흐름, 477 은 파일 내용 충돌
#   2) 서브모듈 여러 개를 foreach 로 훑어 태그와 어긋난 것 가려내기(627 의 상태 읽기는 status 기호)
#   3) 설정 하나로 pull 만 해도 서브모듈이 따라오게 하기(627 은 update 를 손으로) 4) 부모 커밋 하나가 서브모듈에서 가져온 커밋 제목을 읽기(--submodule=log)
#   5) 원격이 이력을 고쳐 쓴 뒤 인자 없는 rebase 로 지운 커밋이 되살아나지 않게 하기(625 는 앞서간 원본 위로 옮기기, 663 의 --onto 는 기준을 손으로 지정)
#   6) rebase 방향의 -X theirs(477 은 병합 방향 -X, 퀴즈 184 는 개념) 7) rebase 가 이미 멈춘 상태에서 남은 목록을 고치기(476·674 는 시작할 때 목록을 고침)
#   8) 태그 시점 둘을 브랜치 없이 worktree 로 나란히 열기(491 은 브랜치 하나를 새로 따는 흐름).
# 샌드박스 linux(Git 2.34.1, root). 로컬 경로 서브모듈은 protocol.file.allow=always 가 필요하다.

INIT = r"""git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main && git config --global protocol.file.allow always
rm -rf /tmp/app /tmp/seed /tmp/mate /tmp/me /tmp/suite /tmp/proj /tmp/rel-v1 /tmp/rel-v2 /tmp/probe /tmp/*.txt /tmp/*.out /srv/lab
mkdir -p /srv/lab
ci() { printf '%s\n' "$2" > "$1"; git add "$1"; git commit -qm "$3"; }
"""

b = SetBuilder(721, 'Git 이력 다듬기 심화 손연습 4: 서브모듈 충돌과 자동 맞추기, 원격이 고쳐 쓴 이력 위로 rebase, 멈춘 rebase 의 목록 고치기, 태그 시점 나란히 열기',
               'rebase 와 서브모듈과 worktree 는 팀으로 쓰기 시작하면 낯선 상황을 만납니다. 두 브랜치가 서브모듈을 서로 다른 커밋으로 올려서 생긴 충돌, 서브모듈이 여러 개일 때 태그와 어긋난 것 가려내기, pull 만 해도 서브모듈이 따라오게 하는 설정, 부모 커밋 하나로 들어온 서브모듈 변경 읽기를 해 봅니다. 또 원격이 이력을 고쳐 쓴 뒤 내 브랜치 옮기기, rebase 에서 충돌을 내 쪽으로 자동 해결하기, 이미 멈춘 rebase 의 남은 할 일 고치기, 브랜치를 만들지 않고 태그 시점 둘을 나란히 열기까지 직접 합니다.',
               'linux', 'Git', 49, 90, '🧩',
               [{"title": "git submodule 문서", "url": "https://git-scm.com/docs/git-submodule"}, {"title": "git rebase 문서", "url": "https://git-scm.com/docs/git-rebase"}, {"title": "git worktree 문서", "url": "https://git-scm.com/docs/git-worktree"}, {"title": "git diff 문서", "url": "https://git-scm.com/docs/git-diff"}], 721)

# 1
b.nt('서브모듈 버전이 갈라져 난 병합 충돌',
     '`/tmp/app` 에서 `main` 은 서브모듈 `lib` 를 "기능 B" 커밋으로, 브랜치 `feature-a` 는 `lib` 를 "기능 A" 커밋으로 올려 두었습니다. 두 커밋은 같은 조상에서 갈라져 서로의 후손이 아닙니다. `main` 에서 `feature-a` 를 병합하세요. 충돌이 나면 **A 와 B 두 작업이 모두 들어간** 상태로 풀고 병합 커밋까지 마치세요.',
     '서브모듈 충돌은 부모 저장소의 파일을 고쳐서는 풀리지 않습니다. 서브모듈 폴더 안으로 들어가 두 커밋을 하나로 만든 뒤, 부모에게 그 새 위치를 알려 줘야 합니다.',
     "cd /tmp/app\ngit merge feature-a            # Failed to merge submodule lib\ngit status --short           # UU lib\ncd lib\ngit merge $(git -C /tmp/app rev-parse feature-a:lib)   # A 와 B 를 서브모듈 안에서 병합\ncd ..\ngit add lib\ngit commit --no-edit\n\n# 부모는 서브모듈을 커밋 해시 하나로만 기억한다. 서로 후손이 아니면 git 이 고를 수 없어 멈춘다. 한쪽 후손이면 자동으로 앞선 쪽으로 빨리 감기한다",
     INIT + r"""git init -q --bare /srv/lab/lib.git
git clone -q /srv/lab/lib.git /tmp/seed 2>/dev/null; cd /tmp/seed && ci core.txt base 'lib: 기본' && git push -q origin main
git init -q /tmp/app && cd /tmp/app && ci README.md app init && git submodule -q add /srv/lab/lib.git lib && git commit -qm 'lib 추가'
git switch -qc feature-a
cd lib && ci a.txt A 'lib: 기능 A' && cd .. && git add lib && git commit -qm 'lib 를 기능 A 로'
git switch -q main
cd lib && git checkout -q "$(git -C /tmp/app rev-parse main:lib)" && ci b.txt B 'lib: 기능 B' && cd .. && git add lib && git commit -qm 'lib 를 기능 B 로'
rm -rf /tmp/seed
""",
     [chk('병합 커밋이 만들어졌다', '[ "$(git -C /tmp/app rev-list --parents -n1 HEAD | wc -w)" = 3 ] && [ "$(git -C /tmp/app symbolic-ref --short HEAD)" = main ]'),
      chk('기록된 서브모듈 커밋이 양쪽 작업을 모두 담는다', 'a=$(git -C /tmp/app rev-parse HEAD^1:lib 2>/dev/null); c=$(git -C /tmp/app rev-parse HEAD^2:lib 2>/dev/null); g=$(git -C /tmp/app rev-parse HEAD:lib 2>/dev/null); [ -n "$a" ] && [ -n "$c" ] && [ "$a" != "$c" ] && git -C /tmp/app/lib merge-base --is-ancestor "$a" "$g" && git -C /tmp/app/lib merge-base --is-ancestor "$c" "$g"'),
      chk('작업 폴더가 깨끗하고 서브모듈 폴더가 기록과 맞다', '[ -z "$(git -C /tmp/app status --porcelain)" ] && [ "$(git -C /tmp/app/lib rev-parse HEAD)" = "$(git -C /tmp/app rev-parse HEAD:lib)" ] && [ -f /tmp/app/lib/a.txt ] && [ -f /tmp/app/lib/b.txt ]')])

# 2
b.nt('서브모듈 여섯 개 중 태그 버전이 아닌 것 찾기',
     '`/tmp/suite` 는 `vendor/` 아래 서브모듈이 여섯 개입니다. 릴리스에는 **태그가 달린 커밋**에 고정된 서브모듈만 넣을 수 있습니다. 지금 각 서브모듈이 체크아웃한 커밋에 **태그가 달려 있지 않은** 서브모듈의 경로(예: `vendor/xxx`)를 `/tmp/untagged.txt` 에 한 줄에 하나씩 적으세요. 가벼운 태그도 태그입니다. 서브모듈의 상태는 바꾸지 마세요.',
     '서브모듈마다 폴더에 들어가 같은 명령을 실행해 주는 하위 명령이 있습니다. 현재 커밋이 태그와 정확히 같은지 묻는 명령은 기본적으로 주석 태그만 봅니다.',
     "cd /tmp/suite\ngit submodule foreach -q 'git describe --tags --exact-match HEAD >/dev/null 2>&1 || echo $sm_path' > /tmp/untagged.txt\ncat /tmp/untagged.txt\n\n# foreach 는 서브모듈 폴더마다 명령을 실행하고 $sm_path 같은 변수를 준다. describe --exact-match 는 태그와 정확히 같을 때만 성공하고, --tags 가 없으면 가벼운 태그를 못 본다",
     INIT + r"""for n in auth billing cache search mailer report; do
  git init -q --bare /srv/lab/$n.git; git clone -q /srv/lab/$n.git /tmp/seed 2>/dev/null; cd /tmp/seed
  ci f.txt 1 "$n: 1"; git rev-parse HEAD > /srv/lab/$n.c1; ci f.txt 2 "$n: 2"; git rev-parse HEAD > /srv/lab/$n.c2; ci f.txt 3 "$n: 3"; git rev-parse HEAD > /srv/lab/$n.c3
  case $n in
    auth) git tag -a v2.0 -m rel;;
    billing) git tag v1.4;;
    cache) git tag v0.9 "$(cat /srv/lab/$n.c2)";;
    mailer) git tag -a v1.0 -m rel "$(cat /srv/lab/$n.c1)";;
    report) git tag v3.0;;
  esac
  git push -q origin main --tags; cd /; rm -rf /tmp/seed
done
git init -q /tmp/suite && cd /tmp/suite && ci README.md suite init
for n in auth billing cache search mailer report; do git submodule -q add /srv/lab/$n.git vendor/$n; done
git -C vendor/mailer checkout -q "$(cat /srv/lab/mailer.c1)"; git -C vendor/report checkout -q "$(cat /srv/lab/report.c2)"
git add . && git commit -qm '서브모듈 여섯 개'
rm -f /srv/lab/*.c1 /srv/lab/*.c2 /srv/lab/*.c3
""",
     [chk('태그 없는 서브모듈의 경로만 적었다', 'exp=$(cd /tmp/suite && for p in $(git config -f .gitmodules --get-regexp "^submodule\\..*\\.path$" | cut -d" " -f2); do git -C $p describe --tags --exact-match HEAD >/dev/null 2>&1 || echo $p; done | sort); [ -n "$exp" ] && [ "$(sort /tmp/untagged.txt 2>/dev/null | grep -v "^$")" = "$exp" ]'),
      chk('서브모듈은 기록된 커밋 그대로다', '[ "$(git -C /tmp/suite submodule status | grep -c "^[+U-]")" = 0 ] && [ "$(git -C /tmp/suite submodule status | wc -l)" = 6 ] && [ -z "$(git -C /tmp/suite status --porcelain)" ]')])

# 3
b.nt('pull 만 해도 서브모듈이 따라오게 하기',
     '`/tmp/app` 은 서브모듈 `lib` 를 쓰는 앱입니다. 팀원이 `lib` 를 새 버전으로 올린 커밋을 원격(`/srv/lab/app.git`)에 올렸습니다. 매번 서브모듈을 따로 맞추기 번거로우니, 이 저장소에서 **`git pull` 만 해도 서브모듈이 같이 맞춰지게** 설정하고, 지금 최신을 받아 `lib` 폴더까지 새 버전이 되게 하세요.',
     '서브모듈을 건드리는 명령(pull·checkout·fetch 등)에 서브모듈을 함께 처리하라고 한 번에 알려 주는 설정이 있습니다. 명령마다 붙이는 옵션과는 다릅니다.',
     "cd /tmp/app\ngit config submodule.recurse true\ngit pull\ncat lib/lib.txt\ngit submodule status\n\n# submodule.recurse 를 켜면 pull·checkout·fetch·reset 등이 서브모듈까지 함께 처리한다. 켜지 않으면 pull 뒤에 git submodule update 를 따로 해야 한다",
     INIT + r"""git init -q --bare /srv/lab/lib.git; git init -q --bare /srv/lab/app.git
git clone -q /srv/lab/lib.git /tmp/seed 2>/dev/null; cd /tmp/seed && ci lib.txt v1 'lib: v1' && git push -q origin main; cd /; rm -rf /tmp/seed
git clone -q /srv/lab/app.git /tmp/mate 2>/dev/null; cd /tmp/mate && ci README.md app init && git submodule -q add /srv/lab/lib.git lib && git commit -qm 'lib 추가' && git push -q origin main
git clone -q --recurse-submodules /srv/lab/app.git /tmp/app 2>/dev/null
cd /tmp/mate/lib && ci lib.txt v2 'lib: v2' && git push -q origin HEAD:main && cd /tmp/mate && git add lib && git commit -qm 'lib 를 v2 로 올림' && git push -q origin main
""",
     [chk('저장소 설정으로 서브모듈이 따라오게 해 뒀다', '[ "$(git -C /tmp/app config --get submodule.recurse)" = true ]'),
      chk('지금 받아 lib 폴더가 새 버전이다', '[ "$(cat /tmp/app/lib/lib.txt 2>/dev/null)" = v2 ] && [ "$(git -C /tmp/app/lib rev-parse HEAD)" = "$(git -C /tmp/app rev-parse HEAD:lib)" ] && [ -z "$(git -C /tmp/app status --porcelain)" ]'),
      chk('다음에 팀원이 또 올려도 pull 만으로 따라온다', 't=$(date +%s%N); rm -rf /tmp/probe; cp -a /tmp/app /tmp/probe && cd /tmp/mate/lib && printf "%s\\n" $t > lib.txt && git add lib.txt && git commit -qm "lib: $t" && git push -q origin HEAD:main && cd /tmp/mate && git add lib && git commit -qm "lib $t" && git push -q origin main && cd /tmp/probe && git pull -q > /tmp/pull.out 2>&1; r=$(cat /tmp/probe/lib/lib.txt 2>/dev/null); rm -rf /tmp/probe /tmp/pull.out; [ "$r" = "$t" ]')])

# 4
b.nt('부모 커밋 하나로 들어온 서브모듈 변경 읽기',
     '`/tmp/app` 의 마지막 커밋 "lib 갱신" 은 서브모듈 `lib` 를 새 버전으로 올렸습니다. 이 한 번의 갱신으로 `lib` 에 **새로 들어온 일반 커밋**(병합 커밋은 제외)의 제목을 `/tmp/incoming.txt` 에 한 줄에 하나씩 적으세요. 순서는 상관없습니다. 이전 갱신 때 들어온 커밋이나, 아직 올리지 않은 커밋은 넣지 않습니다.',
     '부모 커밋의 서브모듈 기록은 해시 하나뿐이라 그냥 diff 에는 해시만 나옵니다. 서브모듈 쪽 이력을 풀어서 보여 주는 diff 옵션도 있지만 병합 안쪽 커밋까지 다 보여 주는지는 직접 확인해 보세요. 두 해시 사이의 범위를 서브모듈에서 log 로 보는 방법이 가장 확실합니다.',
     "cd /tmp/app\ngit diff --submodule=log HEAD~1 HEAD      # 훑어보기용. 병합 안쪽 커밋은 빠질 수 있다\nold=$(git rev-parse HEAD~1:lib); new=$(git rev-parse HEAD:lib)\ngit -C lib log --no-merges --format=%s $old..$new > /tmp/incoming.txt\ncat /tmp/incoming.txt\n\n# 부모는 서브모듈을 해시로만 기억하므로, 안에서 old..new 범위를 log 로 보는 것이 곧 이번 갱신의 내용이다",
     INIT + r"""git init -q --bare /srv/lab/lib.git
git clone -q /srv/lab/lib.git /tmp/seed 2>/dev/null; cd /tmp/seed && ci core.txt 0 'lib: 처음' && git push -q origin main
git init -q /tmp/app && cd /tmp/app && ci README.md app init && git submodule -q add /srv/lab/lib.git lib && git commit -qm 'lib 추가'
cd /tmp/seed && ci core.txt 1 'lib: 캐시 도입' && git push -q origin main
cd /tmp/app/lib && git pull -q origin main && cd /tmp/app && git add lib && git commit -qm 'lib 첫 갱신'
cd /tmp/seed && git switch -qc side && ci side.txt s '로그 형식 정리' && git switch -q main && ci core.txt 2 '타임아웃 기본값 조정' && git merge -q --no-ff side -m 'Merge branch side' && ci core.txt 3 '재시도 횟수 추가' && git push -q origin main side
cd /tmp/app/lib && git pull -q origin main && cd /tmp/app && git add lib && git commit -qm 'lib 갱신'
cd /tmp/seed && ci core.txt 4 '아직 반영 안 한 커밋' && git push -q origin main
rm -rf /tmp/seed
""",
     [chk('이번 갱신으로 들어온 일반 커밋 제목만 적었다', 'o=$(git -C /tmp/app rev-parse HEAD~1:lib); n=$(git -C /tmp/app rev-parse HEAD:lib); exp=$(git -C /tmp/app/lib log --no-merges --format=%s $o..$n | sort); [ -n "$exp" ] && [ "$(sort /tmp/incoming.txt 2>/dev/null | grep -v "^$")" = "$exp" ]'),
      chk('저장소는 그대로다', '[ "$(git -C /tmp/app log --format=%s -1)" = "lib 갱신" ] && [ -z "$(git -C /tmp/app status --porcelain)" ]')])

# 5
b.nt('원격이 이력을 고쳐 쓴 뒤 내 브랜치 옮기기',
     '`/tmp/me` 의 `feature` 브랜치는 원격 `main` 위에 커밋 둘을 쌓은 것입니다. 그 사이 팀원이 `main` 의 마지막 커밋 "c3" 를 **지우고**("notes 수정" 과 "d4" 를 새로 올림) 강제로 push 했습니다. `feature` 가 새 `main` 끝 위에 **내 커밋 둘만** 얹히도록 옮기세요. 지워진 "c3" 가 내 브랜치를 통해 되살아나면 안 됩니다.',
     '그냥 원격 main 을 기준으로 rebase 하면 지워진 옛 커밋도 내 것으로 보고 다시 얹습니다. 원격 추적 브랜치가 예전에 가리키던 위치를 기억해 두었다가 내 커밋의 출발점을 알아내는 방법이 있습니다.',
     "cd /tmp/me\ngit fetch\ngit rebase                       # 인자 없이: 이 브랜치의 업스트림(origin/main)의 옛 위치(fork-point)를 reflog 로 찾아 내 커밋만 옮긴다\ngit log --oneline\n\n# 또는 git rebase --onto origin/main <옛 main 끝 해시>. git rebase origin/main 처럼 업스트림을 직접 적으면 fork-point 를 쓰지 않아 지워진 커밋이 되살아난다",
     INIT + r"""git init -q --bare /srv/lab/origin.git
git clone -q /srv/lab/origin.git /tmp/mate 2>/dev/null; cd /tmp/mate && ci a.txt 1 'a1' && ci notes.txt 'v1 release' 'notes: 릴리스 노트' && ci c.txt 3 'c3' && git push -q origin main
git clone -q /srv/lab/origin.git /tmp/me 2>/dev/null; cd /tmp/me && git switch -q -c feature --track origin/main && ci f1.txt 1 'feat: 하나' && ci f2.txt 2 'feat: 둘'
cd /tmp/mate && git reset -q --hard HEAD~1 && ci notes.txt 'v1 release (fixed)' 'notes: 수정' && ci d.txt 4 'd4' && git push -q -f origin main
""",
     [chk('feature 가 새 원격 main 끝 바로 위에 있다', 'o=$(git --git-dir=/srv/lab/origin.git rev-parse main); [ "$(git -C /tmp/me rev-parse feature~2 2>/dev/null)" = "$o" ]'),
      chk('내 커밋 둘만 얹혔고 지워진 커밋은 되살아나지 않았다', 'o=$(git --git-dir=/srv/lab/origin.git rev-parse main); [ "$(git -C /tmp/me log --format=%s $o..feature 2>/dev/null)" = "$(printf "feat: 둘\\nfeat: 하나")" ] && ! git -C /tmp/me cat-file -e feature:c.txt 2>/dev/null && [ "$(git -C /tmp/me show feature:notes.txt)" = "v1 release (fixed)" ]'),
      chk('rebase 가 끝났고 feature 위에 있다', '[ "$(git -C /tmp/me symbolic-ref --short HEAD)" = feature ] && [ ! -e /tmp/me/.git/rebase-merge ] && [ ! -e /tmp/me/.git/rebase-apply ] && [ -z "$(git -C /tmp/me status --porcelain)" ]')])

# 6
CONF = r"""printf '[server]\nhost=example.com\nport=80\n\n[limits]\ntimeout=30\n\n[retry]\nretries=3\n\n[logging]\nlevel=info\n' > app.conf"""
b.nt('rebase 하면서 충돌은 내 쪽으로 자동 해결',
     '`/tmp/proj` 의 `feature` 브랜치에는 내 커밋 둘("limits: 타임아웃 60", "retry: 재시도 5")이 있고, `main` 은 같은 줄을 다른 값(타임아웃 45, 재시도 2)으로 바꿨으며 `level=warn` 도 따로 고쳤습니다. `feature` 를 `main` 위로 옮기되, **같은 줄이 겹치면 내 커밋의 값이 남게** 하고 겹치지 않는 `main` 의 변경은 그대로 받으세요. 내 커밋 둘은 제목 그대로 남아야 합니다.',
     '병합 때 충돌한 덩어리만 한쪽으로 자동 선택하는 전략 옵션이 rebase 에도 있습니다. 다만 rebase 는 "누가 내 쪽인지"가 병합과 반대로 보입니다.',
     "cd /tmp/proj\ngit switch feature\ngit rebase -X theirs main\ngit show HEAD:app.conf\ngit log --oneline\n\n# rebase 는 main 위에 내 커밋을 한 개씩 다시 얹는 일이라, 그때 'theirs'(얹히는 쪽)가 내 커밋이다. -X theirs 는 충돌한 덩어리만 내 쪽을 고르고 겹치지 않는 변경(level=warn)은 둘 다 받는다. -X ours 는 main 쪽을 고른다",
     INIT + r"""git init -q /tmp/proj && cd /tmp/proj
""" + CONF + r"""
git add . && git commit -qm 'init: 기본 설정'
git switch -qc feature
sed -i 's/^timeout=30/timeout=60/' app.conf && git commit -qam 'limits: 타임아웃 60'
sed -i 's/^retries=3/retries=5/' app.conf && git commit -qam 'retry: 재시도 5'
git switch -q main
sed -i 's/^timeout=30/timeout=45/; s/^retries=3/retries=2/; s/^level=info/level=warn/' app.conf && git commit -qam 'main: 운영 값 조정'
""",
     [chk('feature 가 main 바로 위에 내 커밋 둘로 남았다', '[ "$(git -C /tmp/proj rev-parse feature~2 2>/dev/null)" = "$(git -C /tmp/proj rev-parse main)" ] && [ "$(git -C /tmp/proj log --format=%s main..feature 2>/dev/null)" = "$(printf "retry: 재시도 5\\nlimits: 타임아웃 60")" ]'),
      chk('겹친 줄은 내 값, 겹치지 않은 줄은 main 의 값이다', 'git -C /tmp/proj show feature:app.conf > /tmp/conf.out 2>&1; grep -qx "timeout=60" /tmp/conf.out && grep -qx "retries=5" /tmp/conf.out && grep -qx "level=warn" /tmp/conf.out && ! grep -q "[<>=]\\{7\\}" /tmp/conf.out; r=$?; rm -f /tmp/conf.out; [ $r = 0 ]'),
      chk('rebase 가 끝났다', '[ ! -e /tmp/proj/.git/rebase-merge ] && [ ! -e /tmp/proj/.git/rebase-apply ] && [ -z "$(git -C /tmp/proj status --porcelain)" ]')])

# 7
b.nt('멈춰 있는 rebase 의 남은 목록에서 커밋 빼기',
     '`/tmp/proj` 에서 `feature` 브랜치의 커밋 네 개를 `main` 위로 정리하는 `git rebase -i main` 을 하다가, 첫 커밋("feat: 로그인 폼")에서 **멈춰 있습니다.** 이 상태에서 남은 목록을 보니 임시 출력용 커밋 "debug: 임시 출력"이 들어 있습니다. 새로 시작하지 말고 **멈춘 채로** 그 커밋을 빼고, 나머지 두 커밋은 그대로 살려 rebase 를 끝까지 마치세요.',
     '멈춘 동안에는 이미 적용한 부분은 두고 아직 하지 않은 부분의 할 일 목록만 다시 열어 고칠 수 있습니다. 목록에서 한 줄을 빼는 방법은 시작할 때와 같습니다.',
     "cd /tmp/proj\ngit status | head -5\nGIT_SEQUENCE_EDITOR=\"sed -i 's/^pick \\(.*debug\\)/drop \\1/'\" git rebase --edit-todo\ngit rebase --continue\ngit log --oneline\n\n# 손으로는 git rebase --edit-todo 로 편집기를 열어 debug 줄의 pick 을 drop 으로 바꾸거나 줄을 지운 뒤 저장한다(vi: :wq). 처음부터 다시 하려면 --abort 후 새로 시작해도 된다",
     INIT + r"""git init -q /tmp/proj && cd /tmp/proj && ci README.md init 'init: 시작'
git switch -qc feature
ci login.txt form 'feat: 로그인 폼'; ci trace.txt dbg 'debug: 임시 출력'; ci check.txt ok 'feat: 입력 검증'; ci usage.txt doc 'docs: 사용법'
git switch -q main
git switch -q feature
GIT_SEQUENCE_EDITOR="sed -i '1s/^pick/edit/'" git rebase -i main > /dev/null 2>&1 || true
""",
     [chk('빼기로 한 커밋이 이력에 없고 나머지는 순서 그대로다', '[ "$(git -C /tmp/proj log --format=%s main..feature 2>/dev/null)" = "$(printf "docs: 사용법\\nfeat: 입력 검증\\nfeat: 로그인 폼")" ] && [ "$(git -C /tmp/proj rev-parse feature~3 2>/dev/null)" = "$(git -C /tmp/proj rev-parse main)" ]'),
      chk('그 커밋이 만든 파일도 남지 않았다', '! git -C /tmp/proj cat-file -e feature:trace.txt 2>/dev/null && git -C /tmp/proj cat-file -e feature:check.txt 2>/dev/null && git -C /tmp/proj cat-file -e feature:usage.txt 2>/dev/null'),
      chk('rebase 가 끝났다', '[ "$(git -C /tmp/proj symbolic-ref --short HEAD)" = feature ] && [ ! -e /tmp/proj/.git/rebase-merge ] && [ ! -e /tmp/proj/.git/rebase-apply ] && [ -z "$(git -C /tmp/proj status --porcelain)" ]')])

# 8
b.nt('브랜치를 만들지 않고 태그 시점 둘을 나란히 열기',
     '`/tmp/proj` 에는 태그 `v1.0` 과 `v2.0` 이 있습니다. 두 버전의 코드를 나란히 놓고 비교하려고 합니다. `v1.0` 시점을 `/tmp/rel-v1`, `v2.0` 시점을 `/tmp/rel-v2` 폴더에 열되, **새 브랜치는 만들지 마세요.** 그런 다음 두 버전 사이에 바뀐(내용이 다르거나 한쪽에만 있는) 파일 이름을 `/tmp/changed.txt` 에 한 줄에 하나씩 적으세요.',
     '폴더를 하나 더 여는 명령에 커밋(태그)만 주면 브랜치를 새로 만들지 않고 그 시점에 붙은 상태로 열립니다. 폴더 이름만 주면 그 이름의 새 브랜치가 생기니 주의하세요.',
     "cd /tmp/proj\ngit worktree add /tmp/rel-v1 v1.0\ngit worktree add --detach /tmp/rel-v2 v2.0\ngit worktree list\ngit diff --name-only v1.0 v2.0 > /tmp/changed.txt\ncat /tmp/changed.txt\n\n# 태그를 주면 detached HEAD 로 열려 브랜치가 늘지 않는다(--detach 를 명시해도 같다). 다 보고 나면 git worktree remove /tmp/rel-v1 처럼 정리한다",
     INIT + r"""git init -q /tmp/proj && cd /tmp/proj
printf 'workers=2\ncache=off\n' > conf.ini; printf 'x\n' > core.txt; git add . && git commit -qm 'v1 출시' && git tag v1.0
printf 'workers=4\ncache=on\n' > conf.ini; printf 'on\n' > feature.flag; git add . && git commit -qm 'v2 출시' && git tag -a v2.0 -m v2
ci core.txt y 'v2 이후 수정'
""",
     [chk('두 폴더가 각 태그 시점에 붙어 있다', 'for p in 1:v1.0 2:v2.0; do d=/tmp/rel-v${p%%:*}; t=${p#*:}; [ "$(git -C $d rev-parse HEAD 2>/dev/null)" = "$(git -C /tmp/proj rev-parse $t^{commit})" ] || exit 1; done; git -C /tmp/proj worktree list --porcelain > /tmp/wl.out 2>&1; grep -qx "worktree /tmp/rel-v1" /tmp/wl.out && grep -qx "worktree /tmp/rel-v2" /tmp/wl.out; r=$?; rm -f /tmp/wl.out; [ $r = 0 ]'),
      chk('새 브랜치가 생기지 않았다', '[ "$(git -C /tmp/proj for-each-ref refs/heads | wc -l)" = 1 ]'),
      chk('바뀐 파일 이름만 정확히 적었다', 'exp=$(git -C /tmp/proj diff --name-only v1.0 v2.0 | sort); [ -n "$exp" ] && [ "$(sort /tmp/changed.txt 2>/dev/null | grep -v "^$")" = "$exp" ]')])

# 9
b.choice('서브모듈 포인터를 서로 다르게 올린 병합', '브랜치 A 는 서브모듈 `lib` 를 커밋 v2 로, 브랜치 B 는 같은 `lib` 를 v3 로 올렸습니다. v3 는 v2 위에 쌓인 커밋(v2 의 후손)입니다. A 에서 B 를 병합하면 어떻게 될까요?',
         '1번 실습에서는 두 커밋이 서로의 후손이 아니었습니다. 이번에는 한쪽이 다른 쪽을 포함합니다.',
         ['충돌 없이 더 앞선 v3 로 기록된다', '항상 충돌이라 직접 골라야 한다', '두 커밋의 파일을 줄 단위로 합친다', '먼저 병합을 시작한 브랜치의 값이 이긴다'], 0,
         '서브모듈 포인터는 파일이 아니라 커밋 해시 하나입니다. 한쪽이 다른 쪽의 후손이면 git 이 "더 앞선 쪽이 두 작업을 모두 담고 있다"고 판단해 자동으로 v3 를 고릅니다(빨리 감기). 서로 후손이 아니면(갈라졌으면) 어느 쪽을 골라도 한쪽 작업이 빠지므로 `Failed to merge submodule` 로 멈추고, 서브모듈 안에서 두 커밋을 병합해 풀어야 합니다. 서브모듈의 파일을 줄 단위로 합치는 일은 부모가 하지 않습니다.')
# 10
b.fill('서브모듈 변경을 커밋 제목으로 보기', '부모 저장소의 두 커밋 사이 diff 에서, 서브모듈이 가리키는 해시만 보이지 않고 **그 사이 서브모듈에 들어온 커밋의 제목 목록**으로 보이게 하는 명령을 완성하세요.', '4번 실습에서 서브모듈 쪽 이력을 풀어서 보여 주는 옵션을 썼습니다.',
       'git diff --submodule={0} HEAD~1 HEAD', ['log', 'diff', 'short', 'list', 'full'], [0],
       '`--submodule=log` 는 서브모듈의 옛 해시와 새 해시를 적고 그 사이에 들어온 커밋 제목을 `>` 로 나열합니다(병합 안쪽에서 들어온 커밋은 빠지고 본 줄기만 나옵니다). `short`(기본값)는 해시 두 개만, `diff` 는 서브모듈 안 파일들의 diff 까지 펼쳐 보여 줍니다. `list` 와 `full` 은 이 옵션의 값이 아닙니다.')
# 11
b.order('서브모듈 포인터 충돌을 푸는 순서', '두 브랜치가 서브모듈을 서로의 후손이 아닌 커밋으로 올려서 병합이 서브모듈 충돌로 멈춥니다. 두 작업을 모두 살려 병합을 끝내는 순서입니다. 올바른 순서로 놓으세요.', '충돌은 부모가 아니라 서브모듈 안에서 먼저 풉니다.',
        ['부모 저장소에서 git add 로 서브모듈의 새 위치를 확정한다', 'git merge 로 병합을 시작해 서브모듈 충돌이 났음을 확인한다', 'git commit 으로 병합 커밋을 마친다', '서브모듈 폴더 안에서 양쪽 커밋을 병합해 새 커밋을 만든다'], [1, 3, 0, 2],
        '병합을 시작하면 부모는 `Failed to merge submodule` 로 멈추고 `git status` 에는 서브모듈이 `UU` 로 나옵니다. 서브모듈 폴더로 들어가 두 커밋을 병합해 두 작업을 담은 새 커밋을 만들고, 부모에서 `git add` 로 그 커밋을 가리키게 한 뒤 `git commit` 으로 병합을 끝냅니다. 부모만 만져서는 해시 하나를 고를 수 없습니다.')

if __name__ == '__main__':
    preview(b)
