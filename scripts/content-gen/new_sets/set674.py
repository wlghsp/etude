import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 674: Git 이력 다듬기 심화 손연습 — 한 커밋 둘로 쪼개기(edit), --rebase-merges, --fixup=reword:, rebase --skip, worktree lock, 서브모듈 주소 바꾸기(sync), sparse-checkout cone, --root.
# 비교한 기존 세트(Git terminal 전체 + set640/655/656/663/664 및 set65x~66x 파일): 476(squash·reword·drop·순서·fixup+autosquash·--onto·충돌 --continue·--abort·-x), 373(rebase 기본·충돌),
#   477(rerere·병합), 491(worktree add), 627(서브모듈 추가·갱신·제거), 663(--autostash·range-diff·signoff·worktree hotfix/prune·중첩/태그 서브모듈·cherry-pick -x), 640(reset·ORIG_HEAD·revert).
# 새로운 점: 1 edit 정지로 커밋 쪼개기(476 은 합치기·고치기·버리기뿐) / 2 병합 커밋을 지키는 rebase / 3 fixup 의 reword 형태로 메시지만 고치기(476 은 내용 fixup)
#   / 4 이미 의미 없어진 커밋을 --skip / 5 worktree lock(663 은 prune·remove) / 6 서브모듈 원격 주소 변경과 sync(627 은 추가·갱신·제거) / 7 sparse-checkout cone / 8 --root 로 첫 커밋 고치기.
# 샌드박스 linux(Git 2.34.1, root). 2.34 에서는 sparse-checkout set --cone 이 동작하지 않아 init --cone 후 set 을 쓴다.

G = 'git -C /tmp/proj'
BASE = """git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main && git config --global protocol.file.allow always
rm -rf /tmp/proj /tmp/mono /tmp/usb-wt /tmp/usb-off /srv/lab && mkdir -p /srv/lab
git init -q /tmp/proj && cd /tmp/proj
"""
NOREB = '[ ! -e /tmp/proj/.git/rebase-merge ] && [ ! -e /tmp/proj/.git/rebase-apply ]'

b = SetBuilder(674, 'Git 이력 다듬기 심화 손연습: 커밋 쪼개기, 병합을 지키는 rebase, 서브모듈 주소 바꾸기, 필요한 폴더만 받기',
               'rebase 는 합치고 고치는 것 말고도 할 수 있는 일이 많습니다. 한 커밋을 둘로 쪼개고, 병합 커밋을 지키며 옮기고, 메시지만 fixup 으로 고치고, 의미 없어진 커밋을 건너뛰고, 맨 처음 커밋을 고칩니다. 또 이동식 디스크 위의 worktree 를 잠그고, 서브모듈 서버 주소가 바뀌었을 때 맞추고, 큰 저장소에서 필요한 폴더만 내려받는 sparse-checkout 도 직접 해 봅니다.',
               'linux', 'Git', 49, 432, '✂️',
               [{"title": "git rebase 문서", "url": "https://git-scm.com/docs/git-rebase"}, {"title": "git commit 문서", "url": "https://git-scm.com/docs/git-commit"}, {"title": "git worktree 문서", "url": "https://git-scm.com/docs/git-worktree"}, {"title": "git submodule 문서", "url": "https://git-scm.com/docs/git-submodule"}, {"title": "git sparse-checkout 문서", "url": "https://git-scm.com/docs/git-sparse-checkout"}], 2)

# 1
b.nt('한 커밋을 둘로 쪼개기',
     '`/tmp/proj` 의 커밋 "feat: 로그인과 회원가입" 이 login.txt 와 signup.txt 를 한꺼번에 넣었습니다. 리뷰하기 쉽게 **파일마다 따로 커밋 둘**로 쪼개세요(제목은 자유). 그 뒤의 커밋 "docs: 사용 안내" 는 **그대로 맨 위**에 있어야 하고, 최종 파일 내용은 달라지면 안 됩니다.',
     '쪼갤 커밋에서 rebase 를 멈추게 하는 방법이 있습니다. 멈춘 자리에서 그 커밋을 풀어 변경을 작업 폴더로 내린 뒤 나눠 커밋하고, 이어서 끝내면 됩니다. 편집기를 띄우지 않으려면 todo 를 고치는 환경 변수를 쓰세요.',
     "cd /tmp/proj\nGIT_SEQUENCE_EDITOR=\"sed -i '1s/^pick/edit/'\" git rebase -i HEAD~2   # 첫 줄(쪼갤 커밋)에서 멈춘다\ngit reset -q HEAD~                  # 커밋을 풀고 변경은 작업 폴더에 남긴다\ngit add login.txt && git commit -qm 'feat: 로그인'\ngit add signup.txt && git commit -qm 'feat: 회원가입'\ngit rebase --continue\ngit log --oneline\n\n# rebase 중 edit 로 멈추면 그 커밋이 막 적용된 상태다. reset 으로 풀고 원하는 만큼 나눠 커밋한 뒤 --continue 하면 뒤 커밋이 이어서 올라온다",
     BASE + "printf 'init\\n' > readme.txt && git add . && git commit -qm 'init'\nprintf 'login\\n' > login.txt && printf 'signup\\n' > signup.txt && git add . && git commit -qm 'feat: 로그인과 회원가입'\nprintf 'usage\\n' > usage.txt && git add . && git commit -qm 'docs: 사용 안내'\ngit rev-parse 'HEAD^{tree}' > /srv/lab/tree1 && git rev-parse HEAD~2 > /srv/lab/root1\n",
     [chk('쪼개져서 파일마다 커밋이 하나씩이다', '[ "$(' + G + ' rev-list --count HEAD)" = 4 ] && [ "$(' + G + ' rev-parse HEAD~3)" = "$(cat /srv/lab/root1)" ] && a=$(' + G + ' diff-tree --no-commit-id --name-only -r HEAD~1) && c=$(' + G + ' diff-tree --no-commit-id --name-only -r HEAD~2) && [ "$(printf "%s\\n%s\\n" "$a" "$c" | sort | tr "\\n" " ")" = "login.txt signup.txt " ]'),
      chk('뒤 커밋이 맨 위에 그대로 있다', '[ "$(' + G + ' log -1 --format=%s)" = "docs: 사용 안내" ]'),
      chk('최종 내용은 그대로이고 rebase 가 끝났다', '[ "$(' + G + ' rev-parse "HEAD^{tree}")" = "$(cat /srv/lab/tree1)" ] && ' + NOREB + ' && [ -z "$(' + G + ' status --porcelain)" ]')])

# 2
b.nt('병합 커밋을 지키며 옮기기',
     '`/tmp/proj` 의 work 브랜치는 곁가지(side)를 `--no-ff` 로 병합한 병합 커밋을 가지고 있습니다. 그 사이 main 에 새 커밋이 생겼습니다. work 를 **main 위로 옮기되, 병합 커밋과 곁가지의 모양을 그대로 유지**하세요(이력이 한 줄로 펴지면 안 됩니다). main 은 건드리지 않습니다.',
     'rebase 는 기본적으로 병합 커밋을 버리고 커밋들을 한 줄로 늘어놓습니다. 병합 구조를 다시 만들어 주는 옵션이 있습니다.',
     "cd /tmp/proj\ngit checkout -q work\ngit rebase --rebase-merges main\ngit log --oneline --graph\n\n# --rebase-merges(-r) 는 병합 커밋도 새 바탕 위에서 다시 만든다. 옵션이 없으면 병합은 사라지고 곁가지 커밋이 한 줄로 펴진다",
     BASE + "printf 'base\\n' > base.txt && git add . && git commit -qm 'base' && git branch work\nprintf 'cfg\\n' > config.txt && git add . && git commit -qm 'main: 공통 설정 갱신'\ngit rev-parse main > /srv/lab/main1\ngit checkout -q work && printf 'w1\\n' > w1.txt && git add . && git commit -qm 'work: 기능 1'\ngit checkout -q -b side && printf 's1\\n' > s1.txt && git add . && git commit -qm 'side: 곁가지 작업'\ngit checkout -q work && printf 'w2\\n' > w2.txt && git add . && git commit -qm 'work: 기능 2'\ngit merge -q --no-ff side -m 'merge: side 합치기'\ngit checkout -q main\n",
     [chk('work 가 main 위로 옮겨졌다', G + ' merge-base --is-ancestor main work && [ "$(' + G + ' rev-list --count main..work)" = 4 ]'),
      chk('병합 커밋이 그대로 남아 있다', '[ "$(' + G + ' rev-list --merges --count main..work)" = 1 ]'),
      chk('main 은 그대로다', '[ "$(' + G + ' rev-parse main)" = "$(cat /srv/lab/main1)" ] && ' + NOREB)])

# 3
b.nt('메시지 오타를 fixup 으로 고치기',
     '`/tmp/proj` 의 세 번째 커밋 제목이 "feat: 결재 기능 추가" 인데 **"feat: 결제 기능 추가"** 의 오타입니다. 파일 내용은 그대로 두고 **제목만** 고치세요. 마지막에 `fixup!`·`amend!` 같은 임시 커밋이 남으면 안 되고, 다른 커밋은 변하지 않아야 합니다.\n\n(`git commit --fixup` 에는 메시지만 고치는 형태가 있습니다. 편집기를 대신해 줄 `GIT_EDITOR` 를 써도 됩니다. 편집창에서 새 제목은 3번째 줄(원래 제목이 복사된 본문)에 씁니다. 첫 줄 `amend! ...` 는 그대로 둡니다.)',
     '`--fixup` 에 `종류:커밋` 꼴로 줄 수 있는 두 가지 형태 중 메시지만 다루는 쪽이 있습니다. 임시 커밋을 만든 뒤에는 rebase 에 자동 정렬 옵션을 줘서 합칩니다. 임시 커밋의 첫 줄은 건드리지 마세요.',
     "cd /tmp/proj\nGIT_EDITOR=\"sed -i '3s/.*/feat: 결제 기능 추가/'\" git commit --fixup=reword:HEAD~1   # 3번째 줄이 새 제목이 된다\nGIT_EDITOR=true GIT_SEQUENCE_EDITOR=: git rebase -i --autosquash HEAD~4\ngit log --oneline\n\n# --fixup=reword:<커밋> 은 내용 변경 없이 메시지만 새로 쓸 임시 커밋(amend! ...)을 만든다. --autosquash 가 그 커밋을 대상 바로 뒤로 옮겨 메시지를 바꿔 끼운다",
     BASE + "i=0; for m in 'init' 'feat: 로그인 화면' 'feat: 결재 기능 추가' 'docs: 사용 안내'; do i=$((i+1)); printf '%s\\n' \"$m\" > f$i.txt; git add . && git commit -qm \"$m\"; done\ngit rev-parse 'HEAD^{tree}' > /srv/lab/tree3\n",
     [chk('제목이 바로잡히고 다른 커밋은 그대로다', '[ "$(' + G + ' log --format=%s | tr "\\n" "|")" = "docs: 사용 안내|feat: 결제 기능 추가|feat: 로그인 화면|init|" ]'),
      chk('임시 커밋이 남지 않았고 내용도 같다', '[ "$(' + G + ' rev-parse "HEAD^{tree}")" = "$(cat /srv/lab/tree3)" ] && ' + NOREB),
      chk('작업이 깔끔히 끝났다', '[ -z "$(' + G + ' status --porcelain)" ]')])

# 4
b.nt('이미 의미 없어진 커밋 건너뛰기',
     '`/tmp/proj` 에서 feature 브랜치를 main 위로 rebase 하다가 **멈춰** 있습니다. main 이 이미 `version.txt` 를 version=2 로 올려서, feature 의 "버전 3 으로 올림" 커밋이 충돌합니다. 이 커밋은 더 이상 필요 없다고 합니다. **그 커밋만 버리고** "메모 파일 추가" 커밋은 살려서 rebase 를 끝내세요. 결과의 version.txt 는 main 의 내용이어야 합니다.',
     '충돌을 풀어서 이어 가는 것도, 전부 취소하는 것도 아닙니다. 지금 멈춰 있는 커밋 하나만 적용하지 않고 넘어가는 rebase 명령이 있습니다.',
     "cd /tmp/proj\ngit status | head -5\ngit rebase --skip\ngit log --oneline\ncat version.txt\n\n# --skip 은 지금 충돌한 그 커밋만 적용하지 않고 다음 커밋으로 넘어간다. --continue 는 풀어서 반영, --abort 는 전체를 시작 전으로 되돌린다",
     BASE + "printf 'version=1\\n' > version.txt && git add . && git commit -qm 'init' && git branch feature\nprintf 'version=2\\n' > version.txt && git commit -qam 'main: 버전 2 로 올림'\ngit checkout -q feature && printf 'version=3\\n' > version.txt && git commit -qam 'feature: 버전 3 으로 올림'\nprintf 'memo\\n' > notes.txt && git add . && git commit -qm 'feature: 메모 파일 추가'\ngit rebase main >/dev/null 2>&1 || true\n",
     [chk('rebase 가 끝났다', NOREB + ' && [ "$(' + G + ' symbolic-ref --short HEAD)" = feature ]'),
      chk('필요한 커밋만 main 위에 남았다', '[ "$(' + G + ' rev-list --count main..feature)" = 1 ] && [ "$(' + G + ' log -1 --format=%s)" = "feature: 메모 파일 추가" ] && ' + G + ' merge-base --is-ancestor main feature'),
      chk('version.txt 는 main 의 내용이다', '[ "$(cat /tmp/proj/version.txt)" = version=2 ] && [ -z "$(' + G + ' status --porcelain)" ]')])

# 5
b.nt('이동식 디스크의 worktree 를 잠그기',
     '`/tmp/usb-wt` 는 `/tmp/proj` 의 worktree 인데, 이동식 디스크에 두고 가끔 뽑아 둡니다. 디스크가 빠진 사이에 누가 `git worktree prune` 을 하면 등록이 지워질 수 있습니다. **지워지지 않도록 잠그고, 잠근 이유("이동식 디스크" 등 자유)를 함께 남기세요.**',
     'worktree 하위 명령 중에 정리 대상에서 빼 두는 기능이 있습니다. 이유를 적는 옵션도 있습니다.',
     "cd /tmp/proj\ngit worktree lock --reason '이동식 디스크에 있음' /tmp/usb-wt\ngit worktree list\n\n# 잠긴 worktree 는 폴더가 사라져도 prune 이 건드리지 않는다. 풀 때는 git worktree unlock, 잠긴 채 지우려면 remove 를 두 번 강제(-f -f)해야 한다",
     BASE + "printf 'x\\n' > a.txt && git add . && git commit -qm 'init'\ngit worktree add -q -b usb-work /tmp/usb-wt\n",
     [chk('worktree 가 잠겨 있다', '[ -f /tmp/proj/.git/worktrees/usb-wt/locked ]'),
      chk('잠근 이유가 적혀 있다', '[ -s /tmp/proj/.git/worktrees/usb-wt/locked ]'),
      chk('폴더가 잠시 사라져도 정리되지 않는다', '[ -d /tmp/usb-wt ] && mv /tmp/usb-wt /tmp/usb-off; ' + G + ' worktree prune --dry-run -v > /tmp/prune.out 2>&1; [ -d /tmp/usb-off ] && mv /tmp/usb-off /tmp/usb-wt; [ -d /tmp/usb-wt ] && ! grep -q usb-wt /tmp/prune.out')])

# 6
b.nt('서브모듈 서버 주소가 바뀌었을 때',
     '`/tmp/proj` 의 서브모듈 `lib` 의 원본 저장소가 `/srv/lab/lib-old` 에서 **`/srv/lab/lib-new`** 로 이사했습니다(옛 주소는 이제 없습니다). `.gitmodules` 의 주소를 새 주소로 바꾸고, 이미 받아 둔 `lib` 폴더 안 저장소도 **새 주소를 쓰도록** 맞추세요. 이후 `lib` 에서 fetch 가 새 주소로 되어야 합니다.',
     '`.gitmodules` 는 팀이 공유하는 주소이고, 이미 받아 둔 서브모듈은 자기 안에 따로 주소를 저장합니다. 둘을 맞추는 서브모듈 하위 명령이 있습니다.',
     "cd /tmp/proj\ngit submodule set-url lib /srv/lab/lib-new     # .gitmodules 와 lib 안의 origin 을 함께 바꾼다\ngit submodule sync lib                          # (.gitmodules 를 sed 로 손으로 고쳤다면 이 줄이 꼭 필요하다)\ngit -C lib remote get-url origin\ngit -C lib fetch\n\n# set-url 은 .gitmodules 를 고치고 이미 받은 서브모듈의 origin 까지 맞춘다(Git 2.34 에서 확인). .gitmodules 를 손으로 고쳤다면 받은 서브모듈은 옛 주소를 그대로 쓰므로 sync 로 맞춰 줘야 한다",
     BASE + "git init -q /srv/lab/lib-old && printf 'lib\\n' > /srv/lab/lib-old/lib.txt && git -C /srv/lab/lib-old add . && git -C /srv/lab/lib-old commit -qm 'lib: 첫 커밋'\nprintf 'app\\n' > app.txt && git add . && git commit -qm 'init'\ngit submodule add -q /srv/lab/lib-old lib && git commit -qm 'add lib'\nmv /srv/lab/lib-old /srv/lab/lib-new\n",
     [chk('.gitmodules 주소가 바뀌었다', '[ "$(' + G + ' config -f .gitmodules submodule.lib.url)" = /srv/lab/lib-new ]'),
      chk('받아 둔 lib 안의 주소도 바뀌었다', '[ "$(' + G + ' -C /tmp/proj/lib remote get-url origin)" = /srv/lab/lib-new ]'),
      chk('lib 에서 fetch 가 된다', G + ' -C /tmp/proj/lib fetch -q origin > /dev/null 2>&1')])

# 7
b.nt('큰 저장소에서 필요한 폴더만 받기',
     '`/tmp/mono` 는 폴더가 많은 모노레포입니다. 나는 `services/api` 만 쓰니, **그 폴더만 작업 폴더에 보이게** 하세요. 저장소 이력과 추적 파일 목록은 그대로고, 루트의 README.txt 는 그대로 보이며, 다른 폴더(services/web, docs, tools)는 작업 폴더에서 사라져야 합니다. 폴더를 지워서 흉내 내면 안 됩니다(git status 가 깨끗해야 합니다). 폴더 단위로 지정하는 cone 모드를 쓰세요.',
     'sparse-checkout 에는 폴더 단위로 단순하게 지정하는 cone 모드가 있습니다. Git 버전에 따라 모드를 켜는 단계와 폴더를 지정하는 단계를 나눠야 할 수 있습니다.',
     "cd /tmp/mono\ngit sparse-checkout init --cone\ngit sparse-checkout set services/api\ngit sparse-checkout list\nls\nls services\n\n# 이 샌드박스의 Git(2.34)에서는 set --cone 이 모드 옵션으로 동작하지 않아, init --cone 으로 먼저 켠다. 지워 보이는 것과 달리 파일은 저장소에 그대로 있고 git sparse-checkout disable 로 다시 보인다",
     "git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main\nrm -rf /tmp/mono && git init -q /tmp/mono && cd /tmp/mono\nmkdir -p services/api services/web docs tools && printf 'api\\n' > services/api/main.txt && printf 'web\\n' > services/web/index.txt && printf 'guide\\n' > docs/guide.txt && printf 'build\\n' > tools/build.txt && printf 'readme\\n' > README.txt\ngit add . && git commit -qm 'monorepo'\n",
     [chk('폴더 단위 부분 체크아웃이 켜져 있다', '[ "$(git -C /tmp/mono config core.sparseCheckout)" = true ] && [ "$(git -C /tmp/mono config core.sparseCheckoutCone)" = true ] && [ "$(git -C /tmp/mono sparse-checkout list)" = services/api ]'),
      chk('필요한 폴더만 보인다', '[ -f /tmp/mono/services/api/main.txt ] && [ -f /tmp/mono/README.txt ] && [ ! -e /tmp/mono/services/web ] && [ ! -e /tmp/mono/docs ] && [ ! -e /tmp/mono/tools ]'),
      chk('이력과 파일 목록은 그대로다', '[ "$(git -C /tmp/mono ls-files | wc -l)" = 5 ] && [ -z "$(git -C /tmp/mono status --porcelain)" ]')])

# 8
b.nt('맨 처음 커밋의 메시지 고치기',
     '`/tmp/proj` 의 **가장 첫 커밋** 제목이 "asdf" 로 되어 있습니다. 이것을 **"프로젝트 시작"** 으로 고치세요. 첫 커밋에는 앞선 커밋이 없어서 `HEAD~N` 으로는 잡을 수 없습니다. 이후 커밋 제목과 파일 내용은 그대로여야 하고, 커밋 수도 같아야 합니다.',
     '부모가 없는 맨 처음 커밋까지 포함해서 다시 쓰게 하는 rebase 옵션이 있습니다. 첫 줄에서 reword 하려면 todo 와 메시지 편집기를 모두 대신해도 됩니다.',
     "cd /tmp/proj\nGIT_SEQUENCE_EDITOR=\"sed -i '1s/^pick/reword/'\" GIT_EDITOR=\"sed -i '1s/.*/프로젝트 시작/'\" git rebase -i --root\ngit log --oneline\n\n# --root 는 첫 커밋부터 전부 todo 에 올린다. 앞 커밋이 바뀌면 뒤 커밋도 새 해시가 되지만 내용과 제목은 같다",
     BASE + "i=0; for m in 'asdf' '기능 추가' '문서 보강'; do i=$((i+1)); printf '%s\\n' \"$m\" > f$i.txt; git add . && git commit -qm \"$m\"; done\ngit rev-parse 'HEAD^{tree}' > /srv/lab/tree8\n",
     [chk('첫 커밋 제목이 바뀌었다', '[ "$(' + G + ' log --max-parents=0 --format=%s HEAD)" = "프로젝트 시작" ]'),
      chk('나머지 커밋과 내용은 그대로다', '[ "$(' + G + ' log --format=%s | tr "\\n" "|")" = "문서 보강|기능 추가|프로젝트 시작|" ] && [ "$(' + G + ' rev-parse "HEAD^{tree}")" = "$(cat /srv/lab/tree8)" ]'),
      chk('rebase 가 끝났다', NOREB + ' && [ -z "$(' + G + ' status --porcelain)" ]')])

# 9
b.choice('옵션 없는 rebase 와 병합 커밋', '병합 커밋이 들어 있는 브랜치를 옵션 없이 `git rebase main` 하면 그 병합 커밋은 어떻게 될까요?', '2번 실습에서 옵션을 줘야 했던 이유를 떠올려 보세요.',
         ['병합 커밋은 버려지고 커밋들이 한 줄로 펴진다', '병합 커밋이 그대로 남아 구조도 유지된다', '충돌이 날 때만 병합 커밋이 사라지고 펴진다', '병합 커밋이 하나 더 생겨 두 개가 된다'], 0,
         '기본 rebase 는 병합 커밋을 다시 만들지 않고 건너뛰어, 병합으로 들어온 커밋까지 한 줄로 늘어놓습니다. 병합 구조를 지키려면 `--rebase-merges` 를 줍니다. 이 옵션이 이전의 `--preserve-merges` 를 대신합니다.')
# 10
b.fill('폴더 단위 모드부터 켜기', '큰 저장소에서 폴더 단위(cone)로 필요한 곳만 받으려고 합니다. 먼저 cone 모드로 켜는 명령을 완성하세요.', '7번 실습에서 모드를 켜는 단계와 폴더를 정하는 단계를 나눴습니다.',
       'git sparse-checkout {0} --cone', ['init', 'set', 'list', 'disable', 'reapply'], [0],
       '`init --cone` 이 부분 체크아웃을 폴더 단위 모드로 켭니다. 그 뒤 `set 폴더` 로 보일 폴더를 정합니다. `list` 는 현재 설정을 보고, `disable` 은 전체를 다시 받습니다. `reapply` 는 이미 정한 패턴을 작업 폴더에 다시 맞출 때 씁니다. 이 샌드박스(Git 2.34) 기준이며, 더 새 Git 은 `set --cone` 도 받습니다.')
# 11
b.order('한 커밋을 둘로 쪼개는 순서', '이미 만든 커밋 하나를 파일 단위로 둘로 쪼개는 순서입니다. 쪼갤 커밋은 가장 앞에 있고, 쪼개는 중에 첫 번째 파일을 먼저 커밋합니다. 올바른 순서로 놓으세요.', '이 작업은 rebase 를 중간에 멈추는 데서 시작합니다. 이미 만들어진 커밋을 어떻게 다시 쪼갤 수 있는지 생각해 보세요.',
        ['git rebase --continue 로 나머지 커밋을 이어서 올린다', 'git reset HEAD~ 로 커밋을 풀어 변경을 작업 폴더로 내린다', '쪼갤 커밋을 edit 로 바꿔 rebase -i 를 시작한다', '두 번째 파일을 add 해서 두 번째 커밋을 만든다', '첫 번째 파일을 add 해서 첫 번째 커밋을 만든다'], [2, 1, 4, 3, 0],
        '쪼갤 커밋을 edit 로 지정해 rebase 를 멈추고, reset 으로 커밋을 풀어 변경을 작업 폴더로 내립니다. 파일을 나눠 add·commit 한 뒤 `--continue` 로 뒤의 커밋을 이어서 올립니다. 풀기 전에 add 부터 하면 이미 커밋된 내용과 겹쳐 쪼개지지 않습니다.')

if __name__ == '__main__':
    preview(b)
