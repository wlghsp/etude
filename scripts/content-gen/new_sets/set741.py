import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 741: Git 이력 다듬기 심화 손연습 5 — 충돌로 멈춘 rebase 에서 앞쪽 결과만 살리기, 안 쓰는 worktree 안전하게 정리(브랜치까지),
# 서브모듈 하나만 얕게 받기, 로컬 커밋이 있는 서브모듈을 원격 최신 위로 rebase, 병합 커밋 하나를 release 로 이식(cherry-pick -m),
# 흩어진 수정 커밋 셋을 커밋 하나로 이식(cherry-pick -n), 서브모듈 안 잔여물 때문에 늘 더러운 status 정리(ignore=dirty), 뒤 커밋에 섞인 변경을 앞 커밋으로 보내기.
# 비교한 기존 세트(Git 터미널 전체 + 같은 단원 퀴즈 161·172·176·319·321·322·627·663·674·704·721 의 모든 quest 제목, set64x~740 파일 제목, 특히 726·731·736 전부):
#   476(--onto·fixup·squash·reword·drop·순서·충돌 --continue·--abort·-x), 373(rebase·충돌), 625(포크 rebase), 491(worktree add), 627(서브모듈 추가·--recurse 복제·--remote·팀원 버전·상태·제거),
#   663(range-diff·--autostash·-x 서명·worktree 긴급 수정/prune·중첩 서브모듈·태그 고정·cherry-pick 연속 범위 -x), 674(edit 로 커밋 쪼개기·--rebase-merges·fixup=reword·--skip·worktree lock·set-url/sync·sparse-checkout·--root),
#   704(worktree repair·push on-demand·set-branch·filter-branch·subdirectory-filter·git cherry·absorbgitdirs), 721(서브모듈 포인터 충돌·foreach·submodule.recurse·--submodule=log·fork-point·-X theirs·--edit-todo·태그 시점 worktree),
#   95(detached 커밋 살리기·충돌 병합 중단), 56·368(cherry-pick 한 개·-x), 640(reset·ORIG_HEAD·revert), 686(병합 사전 점검·충돌 읽기), 726(병합 충돌 변형·switch -m), 퀴즈 172(worktree remove 가 브랜치에 하는 일).
# 새로운 점(DB·set 파일 검색: ignore=dirty, cherry-pick -m, cherry-pick -n, submodule update --rebase, submodule --depth, 부분 rebase 결과 살리기, worktree 상태 점검 뒤 정리 결과 0건):
#   1) 충돌로 멈춘 rebase 에서 이미 올라간 앞쪽 커밋만 브랜치로 남기고 원래 브랜치는 그대로 두기(476·373 의 --abort 는 전부 취소, 95 는 detached 커밋 살리기)
#   2) worktree 네 개를 점검해(수정·새 파일·병합 여부) 변경 없는 것만 치우고 합쳐진 브랜치만 지우기(663 은 폴더가 이미 사라진 경우의 prune, 172 퀴즈는 remove 의 효과)
#   3) 서브모듈 여럿 중 하나만, 이력은 커밋 하나로 얕게 받기(627 은 전체 복제, 663 은 중첩 재귀)
#   4) 서브모듈 안에 내 로컬 커밋이 있을 때 원격 최신 위로 얹어 한 줄로 두고 부모에 기록(627·721 은 로컬 커밋 없는 이동·포인터 병합 충돌)
#   5) 병합 커밋 하나를 release 로 가져가기: 부모 번호(-m)를 골라야 함(368·663 은 일반 커밋, 626 은 병합 revert)
#   6) 사이사이 끼어 있는 fix 커밋만 골라 한 커밋으로 이식(-n)(663 은 연속 범위를 하나씩 -x)
#   7) 서브모듈 안의 빌드 잔여물·수정 때문에 부모 status 가 항상 더러울 때 설정으로 가리되 새 커밋은 계속 보이게(627·721 은 상태 기호 읽기)
#   8) 중간 커밋 안에 섞여 들어간 변경 한 줄을 이전 커밋으로 옮기기(674 의 edit 는 파일 단위로 쪼개기).
# 샌드박스 linux(Git 2.34.1, root). 로컬 경로 서브모듈은 protocol.file.allow=always 가 필요하고, 얕은 복제는 file:// 주소여야 동작한다.

INIT = r"""git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main && git config --global protocol.file.allow always
rm -rf /tmp/rb /tmp/proj /tmp/wt-search /tmp/wt-report /tmp/wt-docs /tmp/wt-spike /tmp/work /tmp/app /tmp/seed /tmp/seedapp /tmp/cp /tmp/cn /tmp/mv /tmp/probe /tmp/*.out /srv/lab
mkdir -p /srv/lab
ci() { printf '%s\n' "$2" > "$1"; git add "$1"; git commit -qm "$3"; }
"""

b = SetBuilder(741, 'Git 이력 다듬기 심화 손연습 5: 멈춘 rebase 의 앞부분 살리기, worktree 안전 정리, 서브모듈 얕게 받기와 rebase, 병합 커밋 이식, 변경 한 줄 앞 커밋으로 옮기기',
               '이력을 다듬다 보면 교과서에 없는 상황을 만납니다. 충돌로 멈춘 rebase 에서 이미 잘 옮겨진 앞쪽만 먼저 살리고, 안 쓰는 worktree 를 작업 중인 것은 건드리지 않고 정리하고, 이력이 긴 서브모듈은 필요한 것 하나만 얕게 받고, 내 로컬 커밋이 있는 서브모듈을 원격 최신 위로 얹습니다. 또 병합 커밋 하나를 release 로 가져가고, 흩어진 수정 커밋만 골라 한 커밋으로 옮기고, 서브모듈 안 잔여물 때문에 늘 더러운 status 를 정리하고, 중간 커밋에 섞여 들어간 변경 한 줄을 앞 커밋으로 보내 봅니다.',
               'linux', 'Git', 49, 90, '🧵',
               [{"title": "git rebase 문서", "url": "https://git-scm.com/docs/git-rebase"}, {"title": "git worktree 문서", "url": "https://git-scm.com/docs/git-worktree"}, {"title": "git submodule 문서", "url": "https://git-scm.com/docs/git-submodule"}, {"title": "git cherry-pick 문서", "url": "https://git-scm.com/docs/git-cherry-pick"}, {"title": "gitmodules 문서", "url": "https://git-scm.com/docs/gitmodules"}], 741)

# 1
b.nt('충돌로 멈춘 rebase 에서 앞부분만 살리기',
     '`/tmp/rb` 에서 `feature`(커밋 4개)를 `main` 위로 rebase 하다가 **세 번째 커밋 "feat: 설정 반영"** 에서 충돌이 나 멈춰 있습니다. 충돌은 지금 풀 시간이 없습니다. 다만 앞의 두 커밋(목록 화면·정렬 옵션)은 이미 `main` 위에 깨끗하게 올라가 있어서, 그것만 먼저 리뷰에 올리려 합니다.\n\n그 두 커밋이 main 위에 얹힌 결과를 **`feature-part1` 브랜치**로 남기고, rebase 는 끝내 저장소를 깨끗한 상태로 돌려놓으세요. 원래 `feature`(4개 그대로)와 `main` 은 바뀌면 안 됩니다.',
     'rebase 가 멈춘 지금 HEAD 는 이미 옮겨진 커밋 위에 있습니다. 중단하면 그 위치로 가는 길이 사라지니, 위치에 이름을 붙이는 일과 rebase 를 끝내는 일의 순서를 생각해 보세요.',
     "cd /tmp/rb\ngit status | head -5          # 3번째 커밋에서 멈춤, HEAD 는 앞 두 커밋 위\ngit branch feature-part1     # 지금 위치에 이름 붙이기\ngit rebase --abort           # rebase 끝내고 feature 로 복귀\ngit log --oneline feature-part1\n\n# --abort 만 하면 옮겨 둔 앞 두 커밋은 이름 없이 reflog 에만 남는다. 먼저 이름을 붙인 뒤 abort 한다(--quit 로 상태만 지우고 직접 정리해도 된다)",
     INIT + """git init -q /tmp/rb && cd /tmp/rb
ci conf.txt 'mode=a' 'init: 설정'
git switch -qc feature
ci list.txt list 'feat: 목록 화면'
ci sort.txt sort 'feat: 정렬 옵션'
ci conf.txt 'mode=feature' 'feat: 설정 반영'
ci doc.txt doc 'docs: 사용법'
git switch -q main
ci conf.txt 'mode=main' 'main: 설정 갱신'
git rev-parse main > /srv/lab/main && git rev-parse feature > /srv/lab/feature
git switch -q feature
git rebase main >/dev/null 2>&1 || true
""",
     [chk('앞의 두 커밋이 main 위에 얹힌 브랜치가 있다', 'cd /tmp/rb && [ "$(git rev-parse feature-part1~2 2>/dev/null)" = "$(cat /srv/lab/main)" ] && [ "$(git log --format=%s main..feature-part1 | tr "\\n" "|")" = "feat: 정렬 옵션|feat: 목록 화면|" ] && [ "$(git show feature-part1:conf.txt)" = mode=main ] && [ "$(git show feature-part1~1:list.txt)" = list ] && [ "$(git show feature-part1:sort.txt)" = sort ] && [ "$(git diff-tree --no-commit-id --name-only -r feature-part1~1)" = list.txt ] && [ "$(git diff-tree --no-commit-id --name-only -r feature-part1)" = sort.txt ] && ! git cat-file -e feature-part1:doc.txt 2>/dev/null'),
      chk('원래 feature 와 main 은 그대로다', 'cd /tmp/rb && [ "$(git rev-parse feature)" = "$(cat /srv/lab/feature)" ] && [ "$(git rev-parse main)" = "$(cat /srv/lab/main)" ]'),
      chk('rebase 가 끝났고 작업 폴더가 깨끗하다', 'cd /tmp/rb && [ ! -e .git/rebase-merge ] && [ ! -e .git/rebase-apply ] && [ -z "$(git ls-files -u)" ] && [ -z "$(git status --porcelain)" ]')])

# 2
WT = INIT + """git init -q /tmp/proj && cd /tmp/proj
ci base.txt base 'init: 시작'
git worktree add -q -b search /tmp/wt-search && (cd /tmp/wt-search && ci s.txt s 'feat: 검색')
git worktree add -q -b report /tmp/wt-report && (cd /tmp/wt-report && ci r.txt r1 'feat: 보고서 틀' && printf 'r2\\n' > r.txt)
git worktree add -q -b docs /tmp/wt-docs
git worktree add -q -b spike /tmp/wt-spike && printf 'memo\\n' > /tmp/wt-spike/notes.txt
git for-each-ref refs/heads > /srv/lab/refs
"""
b.nt('작업 중인 것은 두고 안 쓰는 worktree 정리하기',
     '`/tmp/proj` 에는 작업 폴더(worktree)가 네 개 있습니다: `/tmp/wt-search`, `/tmp/wt-report`, `/tmp/wt-docs`, `/tmp/wt-spike`. 커밋하지 않은 수정이나 새 파일이 **하나라도 있는 폴더는 그대로 두고**, 아무 변경이 없는 폴더만 **치우세요**. 강제 옵션으로 지우다가 작업을 날리면 안 됩니다.\n\n치운 폴더의 브랜치는, `main` 에 이미 합쳐진 것은 **함께 지우고** 합쳐지지 않은 커밋이 있는 것은 **남겨** 두세요. 남겨 둔 폴더의 내용과 `main` 은 그대로여야 합니다.',
     '각 폴더에서 상태를 직접 봐야 어느 쪽이 작업 중인지 알 수 있습니다. 폴더를 지우는 명령은 변경이 있으면 스스로 거절하니, 그 거절을 우회하지 마세요. 브랜치를 지우는 명령도 합쳐지지 않은 커밋이 있으면 거절하는 안전한 형태가 있습니다.',
     "cd /tmp/proj\ngit worktree list\nfor d in /tmp/wt-*; do echo \"== $d\"; git -C $d status --short; done   # 수정·새 파일이 있으면 출력된다\ngit worktree remove /tmp/wt-search\ngit worktree remove /tmp/wt-docs\ngit branch -d docs            # main 에 합쳐진 것만 지워진다(search 는 합쳐지지 않아 남긴다)\ngit worktree list; git branch\n\n# worktree remove 는 수정이나 새 파일이 있으면 거절하고(--force 로 우회하면 작업이 날아간다), branch -d 는 합쳐지지 않은 커밋이 있으면 거절한다. remove 가 브랜치까지 지우지는 않는다",
     WT,
     [chk('변경이 없던 폴더는 치워졌다', 'cd /tmp/proj && for d in search docs; do [ ! -e /tmp/wt-$d ] || exit 1; git worktree list --porcelain | grep -qx "worktree /tmp/wt-$d" && exit 1; done; exit 0'),
      chk('변경이 있던 폴더는 그대로다', 'cd /tmp/proj && [ "$(cat /tmp/wt-report/r.txt 2>/dev/null)" = r2 ] && [ "$(cat /tmp/wt-spike/notes.txt 2>/dev/null)" = memo ] && [ "$(git -C /tmp/wt-report symbolic-ref --short HEAD)" = report ] && [ "$(git -C /tmp/wt-spike symbolic-ref --short HEAD)" = spike ] && [ "$(git worktree list | wc -l)" = 3 ]'),
      chk('합쳐진 브랜치만 지워졌고 나머지 브랜치는 그대로다', 'cd /tmp/proj && grep -v "refs/heads/docs$" /srv/lab/refs > /tmp/refs-exp.out; git for-each-ref refs/heads > /tmp/refs-now.out; cmp -s /tmp/refs-now.out /tmp/refs-exp.out; r=$?; rm -f /tmp/refs-exp.out /tmp/refs-now.out; [ $r = 0 ]')])

# 3
SHALLOW = INIT + """for n in ui auth billing; do
  git init -q --bare /srv/lab/$n.git && git clone -q /srv/lab/$n.git /tmp/seed 2>/dev/null && cd /tmp/seed
  i=1; while [ $i -le 6 ]; do ci VERSION "$n v$i" "$n: v$i"; i=$((i+1)); done
  git push -q origin main; cd /; rm -rf /tmp/seed
done
git init -q --bare /srv/lab/app.git && git clone -q /srv/lab/app.git /tmp/seedapp 2>/dev/null && cd /tmp/seedapp && ci README.md app init
for n in ui auth billing; do git submodule -q add file:///srv/lab/$n.git vendor/$n; done
git commit -qm '서브모듈 셋' && git push -q origin main; cd /; rm -rf /tmp/seedapp
git clone -q /srv/lab/app.git /tmp/work
"""
b.nt('필요한 서브모듈 하나만 얕게 받기',
     '`/tmp/work` 는 `/srv/lab/app.git` 을 옵션 없이 복제한 것이라 서브모듈 폴더(`vendor/ui`, `vendor/auth`, `vendor/billing`)가 모두 비어 있습니다. 이번 작업에는 **`vendor/ui` 만** 필요하고, 이력이 길어서 **가장 최근 커밋 하나만** 받고 싶습니다. `vendor/ui` 를 부모가 기록한 커밋 그대로 채우되 이력은 커밋 하나로 얕게 받고, **나머지 두 서브모듈은 받지도 등록하지도 마세요.** (부모 저장소에는 새 커밋을 만들지 않습니다)',
     '서브모듈을 받는 명령은 경로를 주면 그 서브모듈만 처리합니다. 얼마나 깊이 받을지 정하는 옵션이 있고, 복제의 얕게 받기와 같은 이름입니다.',
     "cd /tmp/work\ngit submodule update --init --depth 1 vendor/ui\ncat vendor/ui/VERSION\ngit -C vendor/ui rev-list --count HEAD    # 1\ngit submodule status\n\n# .gitmodules 의 주소가 file:// 형태이고 protocol.file.allow 는 setup 이 켜 두었다(얕은 받기는 file:// 주소에서만 동작). 경로를 주지 않으면 세 개가 모두 받아진다. 나머지는 status 에서 '-' 로 남는다(나중에 필요하면 경로를 주고 다시 update --init)",
     SHALLOW,
     [chk('vendor/ui 가 기록된 커밋대로 채워졌다', 'cd /tmp/work && [ "$(cat vendor/ui/VERSION 2>/dev/null)" = "ui v6" ] && [ -n "$(git config --get submodule.vendor/ui.url)" ] && [ -f vendor/ui/.git ] && [ "$(git -C vendor/ui rev-parse HEAD 2>/dev/null)" = "$(git rev-parse HEAD:vendor/ui)" ]'),
      chk('이력이 커밋 하나로 얕다', 'cd /tmp/work/vendor/ui && [ "$(git rev-parse --is-shallow-repository)" = true ] && [ "$(git rev-list --count HEAD)" = 1 ]'),
      chk('나머지 서브모듈은 비어 있고 등록도 안 됐다', 'cd /tmp/work && for n in auth billing; do [ -z "$(ls -A vendor/$n 2>/dev/null)" ] || exit 1; [ -z "$(git config --get submodule.vendor/$n.url)" ] || exit 1; done; [ -z "$(git status --porcelain)" ]')])

# 4
LIBAPP = INIT + """git init -q --bare /srv/lab/lib.git
git clone -q /srv/lab/lib.git /tmp/seed 2>/dev/null; cd /tmp/seed && ci core.txt v1 'lib: v1' && git push -q origin main
git init -q --bare /srv/lab/app.git
git clone -q /srv/lab/app.git /tmp/app 2>/dev/null; cd /tmp/app && ci README.md app init && git submodule -q add /srv/lab/lib.git lib && git commit -qm 'lib 추가' && git push -q origin main
cd /tmp/app/lib && ci local.txt 'local fix' 'lib: 로컬 보정'
cd /tmp/seed && ci core.txt v2 'lib: 원격 개선' && git push -q origin main
rm -rf /tmp/seed
"""
b.nt('내 로컬 커밋이 있는 서브모듈을 원격 최신 위로 얹기',
     '`/tmp/app` 의 서브모듈 `lib` 안에는 아직 올리지 않은 **내 로컬 커밋 "lib: 로컬 보정"** 이 하나 있습니다. 그 사이 `lib` 의 원격(`/srv/lab/lib.git`) main 에 새 커밋 "lib: 원격 개선" 이 올라왔습니다. 내 로컬 커밋을 **버리지 말고**, 병합 커밋 없이 **원격 최신 바로 위에 한 줄로** 얹히게 `lib` 를 갱신하세요. 그다음 부모(`/tmp/app`)에서 `lib` 의 새 위치를 **커밋 하나**로 기록하세요. (push 는 하지 않습니다)',
     '서브모듈을 원격 최신으로 옮기는 명령은 서브모듈 안의 내 커밋을 어떻게 할지 방식을 고를 수 있습니다. 기본 방식은 그 위치로 그냥 옮기기만 합니다.',
     "cd /tmp/app\ngit submodule update --remote --rebase lib\ngit -C lib log --oneline\ngit add lib\ngit commit -m 'lib 갱신: 원격 개선 반영'\n\n# 기본(checkout) 은 내 로컬 커밋을 떼어 놓고 원격 최신으로 가 버리고, --merge 는 병합 커밋을 만든다. lib 안에서 git pull --rebase 를 해도 같은 결과다",
     LIBAPP,
     [chk('lib 가 원격 최신 바로 위에 내 커밋을 얹은 한 줄이다', 'cd /tmp/app/lib && [ "$(git rev-parse HEAD~1 2>/dev/null)" = "$(git --git-dir=/srv/lab/lib.git rev-parse main)" ] && [ "$(git log -1 --format=%s)" = "lib: 로컬 보정" ] && [ "$(cat local.txt 2>/dev/null)" = "local fix" ] && [ "$(cat core.txt)" = v2 ]'),
      chk('부모가 그 위치를 커밋 하나로 기록했다', 'cd /tmp/app && [ "$(git rev-parse HEAD:lib)" = "$(git -C lib rev-parse HEAD)" ] && [ "$(git rev-list --count HEAD)" = 3 ]'),
      chk('작업 폴더가 깨끗하다', '[ -z "$(git -C /tmp/app status --porcelain)" ] && [ -z "$(git -C /tmp/app/lib status --porcelain)" ]')])

# 5
CP = INIT + """git init -q /tmp/cp && cd /tmp/cp
ci app.txt v1 'init' && git tag v1 && git branch release
git switch -qc search
ci s1.txt q1 'feat: 검색 입력창' && ci s2.txt q2 'feat: 검색 결과 목록'
git switch -q main
ci common.txt c1 'main: 공통 설정 갱신'
git merge -q --no-ff search -m 'Merge branch search: 검색 기능'
ci notes.txt n 'docs: 변경 이력'
git rev-parse main > /srv/lab/main
"""
b.nt('병합 커밋 하나를 release 로 가져가기',
     '`/tmp/cp` 의 `main` 에는 `search` 브랜치를 병합한 커밋(제목 "Merge branch search: 검색 기능")이 있습니다. 이 **검색 기능만** `release` 브랜치(태그 v1 위치)에 가져가야 합니다. `release` 에는 **새 커밋이 하나**만 늘어야 하고, 그 안에는 검색 기능의 파일만 있어야 합니다(main 에 따로 들어간 공통 설정·변경 이력은 따라가면 안 됩니다). main 은 그대로 둡니다.',
     '병합 커밋은 부모가 둘이라 그냥 가져오기를 하면 어느 쪽을 기준으로 변경을 만들지 몰라 거절됩니다. 기준이 될 부모를 번호로 알려 주는 옵션이 있습니다. 어느 부모와 비교해야 "병합으로 들어온 것"이 나올지 생각해 보세요.',
     "cd /tmp/cp\ngit switch release\ngit cherry-pick main~1         # error: is a merge but no -m option was given\ngit cherry-pick -m 1 main~1    # 첫 번째 부모(병합을 받은 main 쪽) 기준의 변경 = search 가 가져온 것\ngit log --stat -1\n\n# -m 2 는 search 쪽 기준이라 main 의 공통 설정을 '들어온 변경'으로 취급하고 검색 파일은 빠진다. git merge --squash search 도 같은 파일 내용을 만든다",
     CP,
     [chk('release 에 새 커밋이 하나 늘었다', 'cd /tmp/cp && [ "$(git rev-list --count v1..release)" = 1 ] && [ "$(git rev-list --merges --count v1..release)" = 0 ] && git merge-base --is-ancestor v1 release'),
      chk('검색 기능의 파일만 들어 있다', 'cd /tmp/cp && [ "$(git ls-tree -r --name-only release | tr "\\n" " ")" = "app.txt s1.txt s2.txt " ] && [ "$(git show release:s1.txt)" = q1 ] && [ "$(git show release:s2.txt)" = q2 ]'),
      chk('main 은 그대로고 작업이 깔끔히 끝났다', 'cd /tmp/cp && [ "$(git rev-parse main)" = "$(cat /srv/lab/main)" ] && [ ! -e .git/CHERRY_PICK_HEAD ] && [ -z "$(git status --porcelain)" ]')])

# 6
CN = INIT + """git init -q /tmp/cn && cd /tmp/cn
ci app.txt v1 init && git tag base && git branch release
ci pay.txt 'timeout=30' 'fix: 결제 시간 초과'
ci dash.txt wip 'feat: 대시보드 뼈대'
ci coupon.txt 'dedup=on' 'fix: 쿠폰 중복 적용'
ci chart.txt wip 'feat: 차트 연동'
ci logfmt.txt 'fmt=json' 'fix: 로그 형식'
git rev-parse main > /srv/lab/main
"""
b.nt('끼어 있는 수정 커밋만 골라 한 커밋으로 이식하기',
     '`/tmp/cn` 의 `main` 에는 태그 `base` 뒤로 커밋 5개가 있는데, 제목이 `fix:` 로 시작하는 **수정 세 개**와 `feat:` 로 시작하는 미완성 기능 둘이 섞여 있습니다. `release` 브랜치(base 위치)에 **수정 세 개의 변경만** 가져오되, 커밋은 **하나로** 합쳐 만드세요(제목은 자유). 기능 커밋의 내용이 들어가면 안 되고, main 은 그대로 둡니다.',
     '가져온 변경을 커밋하지 않고 작업 폴더에만 쌓아 두는 옵션이 있습니다. 가져올 커밋들은 연속하지 않으니, 제목으로 골라 해시를 모으는 방법을 쓰세요.',
     "cd /tmp/cn\ngit switch release\ngit cherry-pick -n $(git log --reverse --format=%h --grep='^fix:' base..main)\ngit status --short\ngit commit -m 'hotfix: 안정화 3건'\ngit log --stat -1\n\n# -n(--no-commit) 은 변경만 가져오고 커밋은 하지 않는다. --reverse 로 오래된 것부터 가져와야 순서가 맞는다",
     CN,
     [chk('release 에 커밋이 하나만 늘었다', 'cd /tmp/cn && [ "$(git rev-list --count base..release)" = 1 ] && [ "$(git rev-list --merges --count base..release)" = 0 ] && git merge-base --is-ancestor base release'),
      chk('수정 세 건의 내용만 담겼다', 'cd /tmp/cn && [ "$(git ls-tree -r --name-only release | tr "\\n" " ")" = "app.txt coupon.txt logfmt.txt pay.txt " ] && [ "$(git show release:pay.txt)" = timeout=30 ] && [ "$(git show release:coupon.txt)" = dedup=on ] && [ "$(git show release:logfmt.txt)" = fmt=json ]'),
      chk('main 은 그대로고 작업이 깔끔히 끝났다', 'cd /tmp/cn && [ "$(git rev-parse main)" = "$(cat /srv/lab/main)" ] && [ ! -e .git/CHERRY_PICK_HEAD ] && [ ! -e .git/sequencer ] && [ -z "$(git status --porcelain)" ]')])

# 7
IGN = INIT + """git init -q --bare /srv/lab/lib.git
git clone -q /srv/lab/lib.git /tmp/seed 2>/dev/null; cd /tmp/seed && ci cache.conf 'size=10' 'lib: 캐시 설정' && git push -q origin main; cd /; rm -rf /tmp/seed
git init -q /tmp/app && cd /tmp/app && ci README.md app init && git submodule -q add /srv/lab/lib.git lib && git commit -qm 'lib 추가'
printf 'size=99\\n' > lib/cache.conf && printf 'build ok\\n' > lib/build.log
"""
b.nt('서브모듈 안 잔여물 때문에 늘 더러운 status',
     '`/tmp/app` 의 서브모듈 `lib` 안에는 빌드가 만드는 `build.log`(새 파일)와 로컬 설정으로 고쳐 둔 `cache.conf`(추적 파일)가 늘 남아 있어서, 부모 저장소에서 `git status` 를 하면 `lib` 가 항상 수정된 것으로 보입니다. 이 파일들은 지우거나 되돌리지 않고, 부모의 `git status` 가 **깨끗하게 나오도록** 설정하세요. 단, 나중에 `lib` 가 **다른 커밋을 가리키게 되면 status 에 계속 보여야** 합니다. (설정을 팀과 공유하든 나만 쓰든 상관없습니다)',
     '서브모듈마다 "어떤 종류의 변경을 부모의 status 에서 무시할지" 고르는 설정이 있습니다. 가장 넓게 무시하면 가리키는 커밋이 바뀌는 것도 안 보이니 알맞은 단계를 고르세요. 팀 공유 파일(.gitmodules)에 적었다면 그 변경도 커밋해야 status 가 깨끗해집니다.',
     "cd /tmp/app\ngit status --short                       # M lib\ngit config submodule.lib.ignore dirty    # 내 저장소만\ngit status --short                       # (비어 있음)\n\n# 팀과 공유하려면 git config -f .gitmodules submodule.lib.ignore dirty 후 add·commit. dirty 는 서브모듈 안의 수정·새 파일을 무시하고 가리키는 커밋 변경은 계속 보여 준다. all 은 그것까지 가린다",
     IGN,
     [chk('부모의 status 가 깨끗하다', '[ -z "$(git -C /tmp/app status --porcelain)" ]'),
      chk('서브모듈 안의 파일은 그대로 남아 있다', '[ "$(cat /tmp/app/lib/cache.conf 2>/dev/null)" = size=99 ] && [ "$(cat /tmp/app/lib/build.log 2>/dev/null)" = "build ok" ]'),
      chk('서브모듈이 다른 커밋을 가리키면 여전히 보인다', 'rm -rf /tmp/probe; cp -a /tmp/app /tmp/probe && cd /tmp/probe/lib && printf "size=11\\n" > cache.conf && git commit -qam probe > /dev/null 2>&1; s=$(git -C /tmp/probe status --porcelain 2>/dev/null); rm -rf /tmp/probe; [ -n "$s" ]')])

# 8
MV = INIT + """git init -q /tmp/mv && cd /tmp/mv
printf 'host=example.com\\nport=80\\n' > app.conf && git add . && git commit -qm 'feat: 서버 설정 파일'
ci log.txt 'level=info' 'feat: 로그 모듈'
printf 'host=example.com\\nport=80\\ntimeout=30\\n' > app.conf && printf 'ttl=60\\n' > cache.txt && git add . && git commit -qm 'feat: 캐시 모듈'
ci doc.txt usage 'docs: 사용법'
git rev-parse 'HEAD^{tree}' > /srv/lab/tree
"""
b.nt('뒤 커밋에 섞여 들어간 변경을 앞 커밋으로 보내기',
     '`/tmp/mv` 의 세 번째 커밋 "feat: 캐시 모듈" 에는 `app.conf` 에 **`timeout` 줄을 추가한 변경**이 섞여 들어갔습니다. 이 줄은 서버 설정이니 첫 번째 커밋 "feat: 서버 설정 파일" 에 있어야 합니다. 이력을 고쳐서 **첫 커밋의 `app.conf` 에 그 줄이 들어 있고, 세 번째 커밋은 캐시 파일(`cache.txt`)만 바꾸게** 하세요. 마지막 결과 파일 내용과 커밋 제목·순서는 그대로여야 합니다.\n\n(rebase 도중 편집기(vi)가 열리면 `i` 로 입력, `Esc` 후 `:wq` 로 저장하고 나옵니다.)',
     '이력을 고쳐 쓰는 rebase 의 할 일 목록에서 앞 커밋에서 멈추게 하는 단어가 있습니다. 첫 커밋까지 포함하려면 시작 옵션이 따로 필요합니다. 멈춘 자리에서 줄을 더하고 그 커밋에 합친 뒤 이어서 진행하세요. 뒤 커밋은 같은 줄이 이미 있어도 충돌하지 않습니다.',
     "cd /tmp/mv\nGIT_SEQUENCE_EDITOR=\"sed -i '1s/^pick/edit/'\" git rebase -i --root   # 첫 커밋에서 멈춤\nprintf 'timeout=30\\n' >> app.conf\ngit commit -a --amend --no-edit\ngit rebase --continue\ngit log --stat --format=%s\n\n# 뒤 커밋의 같은 줄 추가는 앞에서 이미 들어갔으므로 충돌 없이 합쳐지고, 그 커밋의 변경에서는 빠진다",
     MV,
     [chk('최종 파일 내용과 제목·순서는 그대로다', 'cd /tmp/mv && [ "$(git rev-parse "HEAD^{tree}")" = "$(cat /srv/lab/tree)" ] && [ "$(git log --format=%s | tr "\\n" "|")" = "docs: 사용법|feat: 캐시 모듈|feat: 로그 모듈|feat: 서버 설정 파일|" ]'),
      chk('첫 커밋의 app.conf 에 그 줄이 들어 있다', 'cd /tmp/mv && git show "$(git rev-list --max-parents=0 HEAD)":app.conf | grep -qx timeout=30'),
      chk('세 번째 커밋은 캐시 파일만 바꾼다', 'cd /tmp/mv && c=$(git log -1 --format=%H --grep="^feat: 캐시 모듈") && [ "$(git diff-tree --no-commit-id --name-only -r $c)" = cache.txt ]'),
      chk('rebase 가 끝났고 작업 폴더가 깨끗하다', 'cd /tmp/mv && [ ! -e .git/rebase-merge ] && [ ! -e .git/rebase-apply ] && [ -z "$(git status --porcelain)" ]')])

# 9
b.choice('ignore=dirty 로 가려지지 않는 변화', '서브모듈 `lib` 에 `ignore = dirty` 를 설정한 부모 저장소입니다. `git status` 에 **여전히 나타나는** 변화는 무엇일까요?', '7번 실습에서 서브모듈 안의 파일을 건드린 것과, 부모가 기록한 내용이 달라진 것을 나눠 생각해 보세요.',
         ['lib 가 다른 커밋을 가리키는 것', 'lib 안의 추적 파일을 고쳐 둔 것', 'lib 안에 새로 만든 임시 파일들', 'lib 안에서 스테이징만 해 둔 것'], 0,
         '부모가 서브모듈에 대해 기록하는 것은 커밋 해시 하나입니다. `dirty` 는 서브모듈 작업 폴더 안의 수정·새 파일·스테이징을 모두 무시하고, 가리키는 커밋이 바뀐 것만 보여 줍니다. `untracked` 는 새 파일만 무시하고, `all` 은 커밋 변경까지 가려서 서브모듈이 올라간 것을 놓치기 쉽습니다.')
# 10
b.choice('병합 커밋을 옵션 없이 cherry-pick 하면', '병합 커밋 하나를 그냥 `git cherry-pick 해시` 로 가져오려 하면 `is a merge but no -m option was given` 오류가 납니다. 왜일까요?', '5번 실습에서 부모 번호를 줘야 했던 이유를 떠올려 보세요.',
         ['부모가 둘이라 어느 쪽 기준으로 삼을지 몰라서이다', '병합된 커밋은 이미 합쳐져서 다시 가져올 수 없다', '병합 커밋에는 변경 내용이 하나도 들어 있지 않다', '병합 커밋은 다른 브랜치로 옮기지 못하게 막혀 있다'], 0,
         'cherry-pick 은 "부모와 비교한 변경"을 현재 브랜치에 적용하는데, 병합 커밋은 부모가 둘이라 비교 대상에 따라 변경이 완전히 다릅니다. `-m 1` 은 첫 번째 부모(병합을 받은 브랜치) 기준이라 병합으로 들어온 변경을 가져오고, `-m 2` 는 합쳐 온 브랜치 기준이라 반대쪽 변경이 나옵니다. 병합 커밋도 트리는 있으므로 변경 내용이 없는 것이 아니고, 가져오기가 막힌 것도 아닙니다.')
# 11
b.fill('서브모듈을 커밋 하나만 얕게', '서브모듈 `vendor/ui` 하나만 초기화하면서 이력을 **최근 커밋 1개**만 받는 명령을 완성하세요.', '3번 실습에서 얼마나 깊이 받을지 정하는 옵션을 썼습니다.',
       'git submodule update --init --{0} 1 vendor/ui', ['depth', 'jobs', 'reference', 'single-branch', 'recommend-shallow'], [0],
       '`--depth 1` 은 서브모듈을 받을 때 가장 최근 커밋 하나만 가져옵니다(주소가 file:// 이거나 원격 서버일 때). `--jobs` 는 여러 서브모듈을 동시에 받는 개수, `--reference` 는 이미 있는 저장소에서 객체를 빌려 쓰는 옵션, `--single-branch` 는 브랜치 하나만 받는 옵션이라 이력 깊이와는 다릅니다.')
# 12
b.order('멈춘 rebase 에서 앞부분만 살리는 순서', '`git rebase main` 이 세 번째 커밋 충돌에서 멈췄고, 앞의 두 커밋만 `feature-part1` 브랜치로 살린 채 rebase 를 끝내려 합니다. 먼저 멈춘 위치부터 확인한 다음, 위치를 잃지 않도록 이름은 rebase 를 끝내기 전에 붙이고, 결과를 확인하는 것은 저장소가 정리된 뒤입니다. 올바른 순서로 놓으세요.', '무엇이 일어났는지 아는 것에서 시작해, 정리는 이름을 붙인 다음입니다.',
        ['git rebase --abort 로 rebase 를 끝내고 원래 브랜치로 돌아온다', 'git branch feature-part1 로 지금 위치에 이름을 붙인다', 'git log --oneline feature-part1 로 옮겨진 커밋을 확인한다', 'git status 로 어느 커밋에서 멈췄는지 확인한다'], [3, 1, 0, 2],
        '먼저 `git status` 로 멈춘 위치를 확인하고, HEAD 가 가리키는 위치(이미 옮겨진 앞 두 커밋)에 `git branch` 로 이름을 붙입니다. 그다음 `git rebase --abort` 로 rebase 상태를 정리하면 원래 `feature` 로 돌아오고, 이름 붙인 `feature-part1` 은 남습니다. 이름을 붙이기 전에 abort 하면 앞 두 커밋은 reflog 에만 남아 찾기 어렵습니다.')

if __name__ == '__main__':
    preview(b)
