import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 704: Git 이력 다듬기 심화 손연습 3 — 옮긴 worktree 등록 복구(repair), 부모 push 때 서브모듈 커밋도 같이 올리기(--recurse-submodules=on-demand),
# 서브모듈이 release 브랜치를 따라가게(set-branch), 모든 이력에서 파일 지우기(filter-branch), 폴더 하나만 독립 저장소로 떼어내기(subdirectory-filter),
# 중간 커밋이 테스트를 깨는 이력 고치기, rebase 뒤 아직 반영 안 된 커밋 가려내기(git cherry), 폴더 안 저장소를 서브모듈로 흡수(absorbgitdirs).
# 비교한 기존 세트(Git terminal 전체 + 퀴즈): 476(--onto·fixup+autosquash·squash·reword·drop·순서·충돌·--abort·-x 로 제목 기록), 373(rebase 기본·bisect run), 477(병합 충돌·rerere),
#   491(worktree add), 627(서브모듈 추가·복제·--remote 최신·팀원 버전·상태·제거), 663(range-diff·--autostash·-x 서명·worktree 긴급 수정/prune·중첩 서브모듈·태그 고정·cherry-pick 범위 -x),
#   674(커밋 쪼개기·--rebase-merges·fixup=reword·--skip·worktree lock·서브모듈 set-url/sync·sparse-checkout·--root), 626(push 한 병합 되돌리기·reflog·잘못된 메일 커밋),
#   640(reset·ORIG_HEAD·revert), 664(훅·bundle·notes·reflog 구조), 685(-S/-G·-L·blame -w/-C), 686(병합 중단·merge-base·squash 정리), 696(옛 시점 빌드·병합 읽기) 과 set64x~697 전체 제목, DB 퀴즈(161·172·176·319·321·322).
# 새로운 점(DB·set 파일 검색 결과 0건: filter-branch, subdirectory-filter, absorbgitdirs, set-branch, worktree repair, recurse-submodules=, git cherry):
#   1) worktree 를 mv 로 옮긴 뒤 등록 위치를 바로잡기(663 은 폴더를 지운 뒤 prune, 674 는 lock) 2) 서브모듈 안에서 만든 커밋을 부모 push 와 함께 올려 팀원이 받게 하기(627 은 --remote 로 새 버전 받기)
#   3) 서브모듈이 main 이 아닌 release 브랜치를 따라가게 하기(627 의 --remote 는 기본 브랜치) 4) 비밀 파일을 모든 커밋·태그·백업 참조에서 지우기(95 는 개념 퀴즈뿐)
#   5) 모노레포 폴더 하나의 이력만 가진 저장소로 떼어내기 6) 중간 커밋만 테스트를 깨는 이력을 정리해 모든 커밋이 통과하게 하기(476 의 -x 는 기록, 663 의 -x 는 서명)
#   7) 해시가 달라진(cherry-pick) 커밋을 patch-id 로 짝지어 미반영분만 가리기(696 의 범위 읽기는 해시 기준) 8) 폴더 안에 통째로 있는 저장소의 .git 을 부모 안으로 흡수하기.
# 샌드박스 linux(Git 2.34.1, root). 로컬 경로 서브모듈은 protocol.file.allow=always 가 필요하다. filter-branch 는 FILTER_BRANCH_SQUELCH_WARNING=1 이 없으면 10초 경고 대기를 한다.

INIT = r"""git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main && git config --global protocol.file.allow always
rm -rf /tmp/proj /tmp/wt-a /tmp/wt-b /tmp/app /tmp/seed /tmp/leak /tmp/platform /tmp/api-only /tmp/ex /tmp/exchk /tmp/ch /tmp/host /tmp/fresh /tmp/*.out /tmp/unmerged.txt /srv/lab
mkdir -p /srv/lab
ci() { printf '%s\n' "$2" > "$1"; git add "$1"; git commit -qm "$3"; }
"""

b = SetBuilder(704, 'Git 이력 다듬기 심화 손연습 3: 이력에서 파일 지우기, 폴더 떼어내기, 서브모듈 올리기와 흡수, worktree 복구',
               'rebase 외에도 이력을 다듬을 일은 많습니다. 모든 커밋에서 비밀 파일을 지우고, 모노레포의 폴더 하나를 독립 저장소로 떼어내고, 중간 커밋이 테스트를 깨는 이력을 고치고, cherry-pick 으로 해시가 달라진 커밋 가운데 아직 반영 안 된 것만 가려냅니다. 서브모듈 쪽에서는 안에서 만든 커밋을 부모와 함께 올리고, release 브랜치를 따라가게 하고, 폴더 안 저장소를 서브모듈로 흡수합니다. 또 mv 로 옮겨 버린 worktree 의 등록을 바로잡습니다.',
               'linux', 'Git', 49, 90, '🧹',
               [{"title": "git filter-branch 문서", "url": "https://git-scm.com/docs/git-filter-branch"}, {"title": "git cherry 문서", "url": "https://git-scm.com/docs/git-cherry"}, {"title": "git worktree 문서", "url": "https://git-scm.com/docs/git-worktree"}, {"title": "git submodule 문서", "url": "https://git-scm.com/docs/git-submodule"}, {"title": "git push 문서", "url": "https://git-scm.com/docs/git-push"}], 704)

# 1
b.nt('mv 로 옮겨 버린 worktree 바로잡기',
     '`/tmp/proj` 의 worktree 폴더를 누군가 `/tmp/wt-a` 에서 `/tmp/wt-b` 로 그냥 `mv` 해 버렸습니다. 저장소 쪽 목록은 아직 옛 위치를 가리키고 있어서, 이대로 두면 정리(prune) 때 등록이 지워질 수 있습니다. **폴더를 지우거나 다시 만들지 말고**(안에 커밋 전 파일이 있습니다) 저장소가 새 위치 `/tmp/wt-b` 를 가리키게 맞추세요.',
     '폴더를 옮기면 저장소 쪽 기록과 폴더 쪽 기록이 서로 어긋납니다. worktree 하위 명령 중 어긋난 연결을 새 위치 기준으로 다시 이어 주는 것이 있습니다.',
     "cd /tmp/proj\ngit worktree list\ngit worktree repair /tmp/wt-b\ngit worktree list\ngit worktree prune --dry-run -v\n\n# repair 는 옮겨진 폴더를 경로로 알려 주면 양쪽 기록을 새 위치로 고친다. 폴더 안에서 git worktree repair 만 쳐도 된다. 옛 경로로 mv 해서 되돌리는 것은 \"새 위치로 쓰기\"가 아니다",
     INIT + """git init -q /tmp/proj && cd /tmp/proj
ci a.txt a init
git worktree add -q -b feat /tmp/wt-a
cd /tmp/wt-a && ci f.txt f 'feat: 작업 하나' && printf 'wip memo\\n' > wip.txt
git rev-parse HEAD > /srv/lab/feat1
cd /tmp && mv /tmp/wt-a /tmp/wt-b
""",
     [chk('저장소가 기록한 worktree 위치가 실제 폴더와 맞다', 'git -C /tmp/proj worktree list --porcelain > /tmp/wl.out 2>&1; grep -qx "worktree /tmp/wt-b" /tmp/wl.out && ! grep -q "/tmp/wt-a" /tmp/wl.out && [ -d /tmp/wt-b ]'),
      chk('정리를 해도 지워질 것이 없다', 'git -C /tmp/proj worktree prune --dry-run -v > /tmp/pr.out 2>&1; [ ! -s /tmp/pr.out ] && [ "$(git -C /tmp/proj worktree list | wc -l)" = 2 ]'),
      chk('폴더 안의 작업은 그대로다', '[ "$(cat /tmp/wt-b/wip.txt 2>/dev/null)" = "wip memo" ] && [ "$(git -C /tmp/wt-b symbolic-ref --short HEAD)" = feat ] && [ "$(git -C /tmp/wt-b rev-parse HEAD)" = "$(cat /srv/lab/feat1)" ]')])

# 2
SUBBASE = INIT + """git init -q --bare /srv/lab/lib.git
git clone -q /srv/lab/lib.git /tmp/seed 2>/dev/null; cd /tmp/seed && ci lib.txt v1 'lib: v1' && git push -q origin main
"""
b.nt('서브모듈 안에서 만든 커밋을 팀원이 받게 올리기',
     '`/tmp/app` 은 서브모듈 `lib` 를 씁니다. 방금 `lib` 폴더 안에서 커밋을 하나 만들고, 부모(`/tmp/app`)에서도 "lib 를 새 커밋으로 올림"을 커밋했습니다. 아직 **아무것도 push 하지 않았습니다.** 팀원이 `/srv/lab/app.git` 을 `--recurse-submodules` 로 새로 복제했을 때 `lib` 가 **정상적으로 채워지도록** 올리세요. (서브모듈 원격은 `/srv/lab/lib.git`)',
     '부모만 올리면 팀원 쪽에서는 존재하지 않는 커밋을 가리키게 됩니다. 서브모듈 원격에 새 커밋이 먼저 가 있어야 합니다. 부모를 올릴 때 그 일을 같이 시키는 push 옵션도 있고, 손으로 두 번에 나눠도 됩니다.',
     "cd /tmp/app\ngit push --recurse-submodules=on-demand origin main\n\n# on-demand 는 부모가 가리키는 서브모듈 커밋이 원격에 없으면 서브모듈 쪽을 먼저 push 한다. 손으로 하려면 cd lib && git push, 그다음 부모 push 순서다",
     SUBBASE + """git init -q --bare /srv/lab/app.git
git clone -q /srv/lab/app.git /tmp/app 2>/dev/null; cd /tmp/app && ci README.md app init && git submodule -q add /srv/lab/lib.git lib && git commit -qm 'add lib' && git push -q origin main
cd /tmp/app/lib && ci lib.txt v2 'lib: v2 개선'
cd /tmp/app && git add lib && git commit -qm 'lib 를 v2 로 올림'
rm -rf /tmp/seed
""",
     [chk('부모 원격이 최신 커밋을 가리킨다', '[ "$(git --git-dir=/srv/lab/app.git rev-parse main)" = "$(git -C /tmp/app rev-parse HEAD)" ]'),
      chk('새로 복제하면 서브모듈이 채워진다', 'rm -rf /tmp/fresh; git clone -q --recurse-submodules /srv/lab/app.git /tmp/fresh > /tmp/clone.out 2>&1; [ "$(cat /tmp/fresh/lib/lib.txt 2>/dev/null)" = v2 ]'),
      chk('서브모듈 원격의 브랜치에 그 커밋이 들어 있다', 'p=$(git -C /tmp/app rev-parse HEAD:lib); git --git-dir=/srv/lab/lib.git branch --contains "$p" > /tmp/br.out 2>&1; [ -s /tmp/br.out ]')])

# 3
b.nt('서브모듈이 release 브랜치를 따라가게 하기',
     '`/tmp/app` 의 서브모듈 `lib` 는 지금 오래된 커밋에 머물러 있습니다. `lib` 의 원격(`/srv/lab/lib.git`)에는 `main`(개발 중) 과 `release`(출시 라인)가 있는데, 이 앱은 앞으로 **`release` 브랜치의 최신**만 따라가야 합니다. 팀 모두에게 적용되도록 설정을 저장소에 기록하고, 서브모듈을 `release` 의 최신 커밋으로 올려서 **커밋 하나**로 남기세요. push 는 하지 않습니다.',
     '서브모듈이 따라갈 브랜치는 팀이 공유하는 설정 파일에 적어 둘 수 있고, 서브모듈 하위 명령이 그 파일을 고쳐 줍니다. 기록한 브랜치 기준으로 원격의 최신을 받아 오는 옵션은 새 버전으로 올릴 때 씁니다.',
     "cd /tmp/app\ngit submodule set-branch --branch release lib\ngit submodule update --remote lib\ngit add .gitmodules lib\ngit commit -m 'lib 를 release 최신으로'\ngit submodule status\n\n# 브랜치를 안 적어 두면 update --remote 는 원격의 기본 브랜치(main)로 간다. set-branch 는 .gitmodules 의 branch 항목을 고친다",
     SUBBASE + """git switch -qc release && ci lib.txt v1.1 'rel: 1.1' && ci lib.txt v1.2 'rel: 1.2' && git push -q origin release
git switch -q main && ci lib.txt v2-dev 'lib: 실험 기능' && git push -q origin main
git rev-parse main~1 > /srv/lab/v1sha
git init -q --bare /srv/lab/app.git
git clone -q /srv/lab/app.git /tmp/app 2>/dev/null; cd /tmp/app && ci README.md app init && git submodule -q add /srv/lab/lib.git lib && git -C lib checkout -q "$(cat /srv/lab/v1sha)" && git add lib .gitmodules && git commit -qm 'add lib' && git push -q origin main
rm -rf /tmp/seed
""",
     [chk('저장소에 따라갈 브랜치가 기록돼 있다', '[ "$(git -C /tmp/app config --blob HEAD:.gitmodules submodule.lib.branch 2>/dev/null)" = release ]'),
      chk('기록된 서브모듈 커밋이 그 브랜치의 최신이다', '[ "$(git -C /tmp/app rev-parse HEAD:lib 2>/dev/null)" = "$(git --git-dir=/srv/lab/lib.git rev-parse release)" ]'),
      chk('커밋이 하나 늘었고 작업이 깔끔하다', '[ "$(git -C /tmp/app rev-list --count HEAD)" = 3 ] && [ -z "$(git -C /tmp/app status --porcelain)" ]')])

# 4
b.nt('모든 이력에서 비밀 파일 지우기',
     '`/tmp/leak` 의 이력에 `config.env`(테스트용 키가 들어 있음)가 실수로 여러 커밋에 들어갔고, 주석 태그 `v1.0` 도 그 파일이 든 커밋을 가리킵니다. 이 파일을 **모든 브랜치·태그의 모든 커밋에서** 지우세요. 나머지 커밋의 제목·순서·내용은 그대로여야 하고 `v1.0` 태그도 (새 커밋을 가리키며) 남아 있어야 합니다. 파일만 새 커밋으로 `rm` 하는 것은 이력에 키가 남으므로 안 됩니다. 도구가 만들어 두는 백업 참조에도 옛 이력이 남지 않게 하세요. (요즘 권장 도구는 git filter-repo 지만 이 환경에는 없어 filter-branch 로 연습합니다.)',
     '파일을 한 번 지우는 커밋이 아니라, 지난 커밋을 전부 다시 쓰는 명령이 필요합니다. 태그까지 따라오게 하는 옵션이 따로 있고, 끝나면 이 명령이 만들어 둔 백업이 어디에 남는지 확인해야 합니다. 이 명령은 시작할 때 경고를 띄우고 10초 기다리는데, 환경 변수 FILTER_BRANCH_SQUELCH_WARNING=1 을 주면 건너뜁니다. (요즘 권장 도구는 git filter-repo 지만 이 환경에는 설치돼 있지 않아 filter-branch 로 연습합니다.)',
     "cd /tmp/leak\nexport FILTER_BRANCH_SQUELCH_WARNING=1\ngit filter-branch -f --index-filter 'git rm -q --cached --ignore-unmatch config.env' --tag-name-filter cat -- --all\nrm -rf .git/refs/original\ngit rev-list --all -- config.env | wc -l   # 0\n\n# 주석 태그는 --tag-name-filter cat 이 없으면 옛 커밋을 계속 가리킨다(가벼운 태그는 --all 로 따라온다). filter-branch 는 refs/original/ 아래에 백업을 두므로 지우기 전에는 옛 이력이 --all 에 보인다",
     INIT + """git init -q /tmp/leak && cd /tmp/leak
ci app.txt v1 'init: 앱 뼈대'
printf 'API_KEY=sk-test-4f9a1c\\n' > config.env && printf 'login\\n' > login.txt && git add . && git commit -qm 'feat: 로그인'
ci pay.txt pay 'feat: 결제' && git tag -a -m '1.0 출시' v1.0
printf 'API_KEY=sk-test-4f9a1c\\nDEBUG=1\\n' > config.env && printf 'v2\\n' > app.txt && git add . && git commit -qm 'fix: 설정 갱신'
ci cart.txt cart 'feat: 장바구니'
git log --format=%s > /srv/lab/subj
for f in app.txt login.txt pay.txt cart.txt; do git rev-parse HEAD:$f; done > /srv/lab/blobs
""",
     [chk('어느 브랜치·태그·백업에도 그 파일이 든 커밋이 없다', 'git -C /tmp/leak log --all -p > /tmp/leak-log.out 2>&1; [ -s /tmp/leak-log.out ] && ! grep -q "sk-test-4f9a1c" /tmp/leak-log.out && [ -z "$(git -C /tmp/leak rev-list --all -- config.env | head -1)" ]'),
      chk('나머지 커밋의 제목·순서·내용은 그대로다', 'cd /tmp/leak && git log --format=%s > /tmp/subj-now.out && cmp -s /tmp/subj-now.out /srv/lab/subj && for f in app.txt login.txt pay.txt cart.txt; do git rev-parse HEAD:$f; done > /tmp/blobs-now.out && cmp -s /tmp/blobs-now.out /srv/lab/blobs'),
      chk('v1.0 태그가 남아 새 커밋을 가리킨다', 'cd /tmp/leak && [ "$(git log -1 --format=%s v1.0 2>/dev/null)" = "feat: 결제" ] && [ "$(git rev-list --count v1.0)" = 3 ]')])

# 5
b.nt('모노레포에서 폴더 하나만 이력째 떼어내기',
     '`/tmp/platform` 은 여러 팀이 같이 쓰는 모노레포입니다(`services/api`, `services/web`, `docs` 등). `/tmp/api-only` 는 그 저장소를 복제해 둔 것입니다. 이 **복제본**의 `main` 을 고쳐서, **`services/api` 폴더의 파일이 저장소 맨 위(루트)에 놓이고, 그 폴더를 건드린 커밋의 이력만** 남게 하세요. 원본 `/tmp/platform` 은 건드리면 안 됩니다.',
     '폴더 하나를 새 루트로 삼으면서 이력을 다시 쓰는 방법이 있습니다. 그 폴더와 상관없는 커밋은 자연히 사라집니다. 복제본에서 쓰므로 원본은 안전합니다. (이력을 다시 쓰는 요즘 권장 도구는 git filter-repo 지만 여기에는 없어 filter-branch 로 연습합니다.)',
     "cd /tmp/api-only\nFILTER_BRANCH_SQUELCH_WARNING=1 git filter-branch --subdirectory-filter services/api -- --all\ngit log --oneline\nls\n\n# git subtree split --prefix=services/api -b 새브랜치 도 같은 이력을 만든다(원본에서 하면 원본에 브랜치만 늘어난다). 복제본에서 하는 이유는 원본을 보호하기 위해서다",
     INIT + """git init -q /tmp/platform && cd /tmp/platform
ci README.txt readme 'init: 시작'
mkdir -p services/api services/web docs
ci services/api/server.txt 's1' 'feat: 서버 뼈대'
ci services/web/page.txt 'p1' 'feat: 웹 화면'
printf 's2\\n' > services/api/server.txt && printf 'p2\\n' > services/web/page.txt && git add . && git commit -qm 'feat: 화면 연동'
ci docs/guide.txt guide 'docs: 가이드'
ci services/api/errors.txt e1 'fix: 오류 처리'
git rev-parse main > /srv/lab/plat
git clone -q /tmp/platform /tmp/api-only
""",
     [chk('main 의 맨 위에 그 폴더 안의 파일만 있다', 'cd /tmp/api-only && [ "$(git ls-tree --name-only main | tr "\\n" " ")" = "errors.txt server.txt " ] && [ "$(git rev-parse main:server.txt)" = "$(git -C /tmp/platform rev-parse main:services/api/server.txt)" ]'),
      chk('그 폴더를 건드린 커밋만 순서대로 남았다', '[ "$(git -C /tmp/api-only log main --format=%s | tr "\\n" "|")" = "fix: 오류 처리|feat: 화면 연동|feat: 서버 뼈대|" ]'),
      chk('원본은 그대로고 복제본은 깨끗하다', '[ "$(git -C /tmp/platform rev-parse main)" = "$(cat /srv/lab/plat)" ] && [ "$(git -C /tmp/api-only symbolic-ref --short HEAD)" = main ] && [ -z "$(git -C /tmp/api-only status --porcelain)" ]')])

# 6
b.nt('중간 커밋이 테스트를 깨는 이력 고치기',
     '`/tmp/ex` 의 `feature` 브랜치에는 `base` 태그 위로 커밋 5개가 있습니다. 저장소의 `test.sh` 는 각 커밋 시점의 파일로 돌려 보는 점검인데, 최종 결과는 통과해도 **중간에 테스트가 깨지는 커밋이 있습니다**(그러면 나중에 버그 추적 때 곤란합니다). **base 이후의 모든 커밋이 각각 `test.sh` 를 통과**하도록 이력을 정리하세요. 최종 파일 내용은 그대로여야 하고, 깨지지 않는 앞쪽 두 커밋의 제목은 그대로 두세요.',
     '먼저 커밋마다 점검 명령을 돌려 주는 rebase 옵션으로 어디서 멈추는지 찾을 수 있습니다. 원인을 찾은 뒤에는 깨진 커밋과 그걸 고치는 커밋의 관계를 생각해 이력을 정리하세요. `git rebase -i` 는 여기서 vim 을 띄웁니다. GIT_SEQUENCE_EDITOR 에 sed 를 주는 방법도 됩니다.',
     "cd /tmp/ex\ngit rebase -x 'sh test.sh' base       # 깨지는 커밋에서 멈춘다 (3번째)\ngit rebase --abort\ngit log --oneline base..feature\nGIT_SEQUENCE_EDITOR=\"sed -i '4s/^pick/fixup/'\" git rebase -i base   # 4번째(고치는 커밋)를 3번째에 합친다\ngit rebase -x 'sh test.sh' base       # 이제 끝까지 통과\n\n# 깨진 커밋 바로 뒤에서 고치는 커밋은 fixup 으로 합쳐 처음부터 안 깨진 것처럼 만든다",
     INIT + """git init -q /tmp/ex && cd /tmp/ex
printf '%s\\n' '[ -f app.conf ] && grep -q "^port=" app.conf' > test.sh
printf 'host=x\\nport=80\\n' > app.conf
git add . && git commit -qm 'init: 테스트와 설정' && git tag base
git switch -qc feature
ci logs.txt log 'feat: 로그 옵션'
ci cache.txt cache 'feat: 캐시'
printf 'host=x\\n' > app.conf && git add . && git commit -qm 'refactor: 설정 정리'
printf 'host=x\\nport=8080\\n' > app.conf && git add . && git commit -qm 'feat: 포트 설정 추가'
ci doc.txt doc 'docs: 안내'
git tag orig
""",
     [chk('base 이후 모든 커밋이 점검을 통과한다', 'cd /tmp/ex && n=0; for c in $(git rev-list base..feature); do n=$((n+1)); rm -rf /tmp/exchk; mkdir -p /tmp/exchk; git archive $c | tar -x -C /tmp/exchk; (cd /tmp/exchk && sh test.sh) || exit 1; done; [ $n -ge 3 ]'),
      chk('최종 내용은 그대로다', 'cd /tmp/ex && git diff --quiet orig feature && [ "$(git symbolic-ref --short HEAD)" = feature ] && [ ! -e .git/rebase-merge ] && [ ! -e .git/rebase-apply ] && [ -z "$(git status --porcelain)" ]'),
      chk('앞쪽 두 커밋은 그대로고 이력만 줄었다', 'cd /tmp/ex && [ "$(git rev-list --count base..feature)" -lt 5 ] && [ "$(git log --reverse --format=%s base..feature | head -2 | tr "\\n" "|")" = "feat: 로그 옵션|feat: 캐시|" ] && [ "$(git log -1 --format=%s)" = "docs: 안내" ]')])

# 7
b.nt('cherry-pick 된 커밋을 빼고 아직 반영 안 된 커밋 가려내기',
     '`/tmp/ch` 의 `feature` 브랜치에는 커밋 4개가 있는데, 그중 일부는 이미 누군가 `main` 에 **cherry-pick 으로 옮겨 놓아서 해시가 다릅니다**(제목이 같지만 내용이 다른 커밋도 있습니다). `git log main..feature` 는 4개를 다 보여 줘서 쓸 수 없습니다. **내용(패치) 기준으로 main 에 아직 반영되지 않은 feature 커밋의 제목**을 한 줄에 하나씩 `/tmp/unmerged.txt` 에 적으세요. 브랜치는 건드리지 않습니다.',
     '해시가 아니라 패치 내용이 같은지로 두 브랜치를 짝지어 주는 git 명령이 있습니다. 출력의 맨 앞 기호가 구분을 알려 줍니다. 제목만 비교하면 틀립니다.',
     "cd /tmp/ch\ngit cherry -v main feature\ngit cherry -v main feature | grep '^+' | cut -d' ' -f3- > /tmp/unmerged.txt\ncat /tmp/unmerged.txt\n\n# git log --cherry-pick --right-only --format=%s main...feature 도 같은 결과다. + 는 main 에 같은 패치가 없음, - 는 이미 있음",
     INIT + """git init -q /tmp/ch && cd /tmp/ch
ci base.txt b 'init'
git switch -qc feature
ci t.txt 'timeout=30' 'fix: 타임아웃 조정'
ci l.txt 'level=warn' 'fix: 로그 수준'
ci c.txt 'cache=on' 'feat: 캐시 켜기'
ci s.txt 'size=10' 'fix: 로그 크기'
git switch -q main
git cherry-pick -x feature~3 >/dev/null
ci s.txt 'size=99' 'fix: 로그 크기'
git cherry-pick feature~1 >/dev/null
git rev-parse main feature | md5sum > /srv/lab/refs
""",
     [chk('두 줄이 적혀 있다', '[ "$(grep -vc "^[[:space:]]*$" /tmp/unmerged.txt 2>/dev/null)" = 2 ]'),
      chk('반영 안 된 두 커밋의 제목이다', '[ "$(grep -v "^[[:space:]]*$" /tmp/unmerged.txt | LC_ALL=C sort | tr "\\n" "|")" = "$(printf "%s\\n%s\\n" "fix: 로그 수준" "fix: 로그 크기" | LC_ALL=C sort | tr "\\n" "|")" ]'),
      chk('두 브랜치는 그대로다', '[ "$(git -C /tmp/ch rev-parse main feature | md5sum)" = "$(cat /srv/lab/refs)" ]')])

# 8
b.nt('폴더 안 저장소를 서브모듈로 흡수하기',
     '`/tmp/host` 의 `vendor/util` 은 원래 그냥 복제해서 넣어 둔 저장소였는데, 얼마 전 서브모듈로 등록했습니다. 그런데 그 폴더 안에는 아직 **자기만의 `.git` 폴더**가 통째로 있고, 그 안에 원격에 올리지 않은 로컬 커밋 하나가 있습니다. 이 폴더를 지우거나 다시 받아도 그 커밋이 사라지지 않도록, 서브모듈의 저장소 데이터를 **부모 저장소의 `.git` 안으로 옮겨 정리**하세요. 폴더 안 작업과 커밋은 그대로 쓸 수 있어야 합니다.',
     '서브모듈 하위 명령 중에, 폴더 안에 따로 있는 .git 을 부모의 .git 아래 보관 장소로 옮기고 그 자리에는 연결 파일만 남기는 것이 있습니다.',
     "cd /tmp/host\ngit submodule absorbgitdirs vendor/util\ncat vendor/util/.git\ngit -C vendor/util log --oneline\n\n# 이 상태가 일반적인 submodule update 로 받은 서브모듈의 모양이다. .git 이 폴더로 남아 있으면 부모에서 폴더를 지울 때 로컬 커밋이 같이 사라진다",
     INIT + """git init -q --bare /srv/lab/util.git
git clone -q /srv/lab/util.git /tmp/seed 2>/dev/null; cd /tmp/seed && ci u.txt u1 'util: 첫 커밋' && git push -q origin main; rm -rf /tmp/seed
git init -q /tmp/host && cd /tmp/host && ci README.md host init
mkdir -p vendor && git clone -q /srv/lab/util.git vendor/util
cd vendor/util && ci u.txt u2 'util: 로컬에서만 고친 것'
git rev-parse HEAD > /srv/lab/localsha
cd /tmp/host && git submodule -q add /srv/lab/util.git vendor/util >/dev/null 2>&1; git commit -qm 'add util'
""",
     [chk('서브모듈 폴더의 .git 이 폴더가 아니다', '[ -f /tmp/host/vendor/util/.git ] && [ ! -d /tmp/host/vendor/util/.git ]'),
      chk('로컬 커밋이 부모 저장소 안에 보관돼 있다', 's=$(cat /srv/lab/localsha); git --git-dir=/tmp/host/.git/modules/vendor/util cat-file -e "$s^{commit}" 2>/dev/null'),
      chk('폴더 안에서 이력을 그대로 볼 수 있고 깨끗하다', '[ "$(git -C /tmp/host/vendor/util rev-parse HEAD)" = "$(cat /srv/lab/localsha)" ] && [ -z "$(git -C /tmp/host status --porcelain)" ]')])

# 9
b.choice('git cherry 출력의 - 줄', '`git cherry -v main feature` 의 출력에서 `-` 로 시작하는 줄은 어떤 커밋일까요?', '7번 실습에서 해시가 아니라 무엇을 기준으로 짝을 지었는지 떠올려 보세요.',
         ['feature 에서 이미 취소(revert)된 커밋', 'main 에 같은 패치가 있는 feature 커밋', 'main 에만 있고 feature 에는 없는 커밋', '병합 커밋이라 비교에서 빠진 커밋'], 1,
         '`git cherry` 는 해시가 아니라 패치 내용(patch-id)을 비교해, 뒤쪽 브랜치(feature)의 커밋마다 앞쪽(main)에 같은 패치가 있는지 알려 줍니다. `+` 는 아직 없는 커밋, `-` 는 cherry-pick 등으로 이미 반영된 커밋입니다. main 에만 있는 커밋은 출력에 나오지 않습니다(방향이 feature 쪽 기준).')
# 10
b.fill('서브모듈 커밋이 없으면 push 거절', '부모 저장소를 push 할 때, 가리키는 서브모듈 커밋이 서브모듈 원격에 아직 없으면 **push 를 거절**하게 하려고 합니다(대신 올려 주지는 않습니다). 값을 채우세요.', '2번 실습에서 부모를 올릴 때 서브모듈을 어떻게 다룰지 정하는 옵션을 썼습니다.',
       'git push --recurse-submodules={0}', ['check', 'on-demand', 'only', 'no', 'all'], [0],
       '`check` 는 서브모듈 커밋이 원격에 없으면 부모 push 를 막기만 합니다. `on-demand` 는 필요한 서브모듈 커밋을 먼저 올려 준 뒤 부모를 올리고, `only` 는 서브모듈만 올리고 부모는 올리지 않습니다. `no` 는 서브모듈을 신경 쓰지 않습니다(기본값). `all` 은 이 옵션의 값이 아닙니다.')
# 11
b.order('이력에서 비밀 파일을 지우는 순서', '실수로 커밋한 비밀 파일을 모든 이력에서 지우고 원격에 반영하는 순서입니다. 이력을 다시 쓰기 전에 문제를 확인하고, 다시 쓴 뒤에는 도구가 남긴 백업 참조까지 정리한 다음에 결과를 확인합니다. 원격에 올리는 것은 맨 마지막입니다. 올바른 순서로 놓으세요.', '이력을 바꾸는 일은 확인 사이에 들어갑니다.',
        ['원격에 --force-with-lease 로 덮어 올린다', 'filter-branch 로 모든 브랜치와 태그에서 그 파일을 지운다', 'refs/original 백업 참조를 지운다', 'git log --all -- 파일 로 그 파일이 든 커밋이 있는지 확인한다', '다시 git log --all -- 파일 을 해서 아무 커밋도 안 나오는지 확인한다'], [3, 1, 2, 4, 0],
        '먼저 파일이 정말 이력에 있는지 확인하고, filter-branch 로 모든 커밋을 다시 씁니다. 이 명령은 옛 이력을 `refs/original` 에 백업해 두므로 그것까지 지운 뒤에야 `--all` 확인에서 파일이 사라집니다. 다시 쓴 이력은 원격과 갈라졌으니 마지막에 `--force-with-lease` 로 올리고, 이미 받아 간 사람이 있으면 키 자체를 폐기하는 것이 먼저이고, 다시 쓴 뒤에는 `git reflog expire --expire=now --all` 과 `git gc --prune=now` 로 로컬에 남은 옛 객체도 정리해야 합니다. (요즘 권장 도구는 git filter-repo 지만 이 환경에는 없어 filter-branch 를 썼습니다.)')

if __name__ == '__main__':
    preview(b)
