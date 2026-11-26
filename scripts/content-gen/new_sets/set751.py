import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 751: Git 되돌리기·복구 손연습 2 — 단원 17(되돌리기와 복구)의 두 번째 실습 세트.
# 비교한 기존 세트(터미널 과제): 56(restore·restore --staged·amend 메시지·reset --soft·revert·stash·reflog), 95(브랜치 되살리기·merge 중단·detached HEAD),
#   96(rm --cached 로 이미 올라간 폴더 추적 끊기), 316·319·323(채우기·순서), 373(clean -n/-f 기본·restore --source 파일 하나), 495(stash -u/apply/branch),
#   626(push 한 병합 revert·force push 복구·stash drop 복구), 640(reset 세 모드·ORIG_HEAD·파일 하나 restore --source·revert 여러 개·revert 충돌·fsck dangling blob),
#   656(지운 파일 되살리기), 664(reflog 까지 지워진 커밋 구조), 685(지워진 파일 찾아 되살리기), 704·726·731·736·741·746(최근 Git 실습).
# 새 과제와 겹치지 않는 이유:
#   1 커밋이 하나도 없는 저장소에서 add 한 일부 빼기 — HEAD 가 없어 restore --staged 가 안 되는 상황은 DB 에 없다(96 은 커밋된 파일의 추적 끊기).
#   2 amend 에 섞여 들어간 변경을 amend 이전 커밋 + 작업 폴더로 되돌리기 — 56 은 amend 메시지 고치기, 640:2 는 reset --hard 직후. 여기는 amend 의 reflog 이동(HEAD@{1})과 작업 폴더 보존이 핵심.
#   3 보관함이 둘일 때 stash 에서 파일 하나만(pop 없이) 꺼내기 — 626:6 은 drop 한 stash 복구, 495:2 는 apply 전체.
#   4 폴더를 옛 태그 시점 그대로(이후 추가된 파일 제거까지) — 640:3·373 은 파일 하나. checkout 과 restore 의 폴더 복원 차이가 핵심.
#   5 충돌한 stash pop 을 취소하고 보관함은 살리기 — 368·495·626:6 은 pop/apply/drop 복구. pop 충돌 뒤 정리(보관함 유지)는 처음.
#   6 clean -x 로 무시된 파일까지 지우되 일부만 남기기 — 373:6 은 -n/-f 기본, 317 은 순서 퀴즈. -x -e 와 중첩 저장소 건너뛰기, 미리보기 저장은 처음.
# 샌드박스 linux. 저장소는 /srv/repo(과제 6만 /srv/site).

G = 'git -C /srv/repo'
HDR = """git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main
rm -rf /srv/repo /srv/site
"""
SUBJ = lambda ref: G + f" log -1 --format=%s {ref}"

b = SetBuilder(751, 'Git 되돌리기 손연습 2: 첫 커밋 전 스테이징 정리, amend 되돌리기, 보관함에서 파일 하나, 폴더째 옛 모습, 충돌한 pop 취소, 안전한 clean',
               '실수는 모양이 제각각입니다. 커밋이 하나도 없을 때 올린 파일 빼기, amend 로 엉뚱한 변경이 섞였을 때 되돌리기, 보관함에서 파일 하나만 꺼내기, 폴더를 옛 시점 모습 그대로 되돌리기, 충돌한 stash pop 취소하기, 지울 것과 남길 것을 나눠 안전하게 clean 하기까지 손으로 해 봅니다.',
               'linux', 'Git', 17, 90, '🛟',
               [{"title": "git restore 문서", "url": "https://git-scm.com/docs/git-restore"}, {"title": "git stash 문서", "url": "https://git-scm.com/docs/git-stash"}, {"title": "git clean 문서", "url": "https://git-scm.com/docs/git-clean"}, {"title": "git reflog 문서", "url": "https://git-scm.com/docs/git-reflog"}], 751)

# 1
b.nt('첫 커밋 전에 올린 파일 일부 빼기',
     '`/srv/repo` 는 `git init` 만 한 새 저장소이고, 아직 **커밋이 하나도 없습니다.** 그런데 `git add -A` 로 모든 파일을 스테이징해 버렸고 그 안에 비밀 값이 든 `.env` 와 빌드 결과 폴더 `dist` 가 섞여 있습니다.\n\n`.env` 와 `dist` 는 **스테이징에서만 빼고 작업 폴더에는 그대로 두세요.** `src` 와 `README.md` 는 스테이징에 남겨 둡니다. 커밋은 아직 만들지 않습니다.',
     '커밋이 없으면 HEAD 가 없어서 "HEAD 에서 되돌리는" 방식의 명령은 오류가 날 수 있습니다. 스테이징(인덱스)에서만 항목을 빼는 다른 방법을 찾아보세요.',
     "cd /srv/repo\ngit rm -r -q --cached dist .env\ngit status --short\n\n# git reset -- .env dist 도 같은 일을 한다. git restore --staged 는 HEAD 를 찾지 못해 'could not resolve HEAD' 로 실패한다",
     HDR + "mkdir -p /srv/repo/src /srv/repo/dist && cd /srv/repo && git init -q\nprintf 'console.log(1)\\n' > src/app.js\nprintf '# shop\\n' > README.md\nprintf 'DB_PASS=example\\n' > .env\nprintf 'bundle\\n' > dist/bundle.js\nprintf 'map\\n' > dist/bundle.js.map\ngit add -A\n",
     [chk('스테이징에 소스와 README 만 남았다', '[ "$(' + G + ' ls-files | LC_ALL=C grep -v "^.gitignore$" | tr "\\n" " ")" = "README.md src/app.js " ]'),
      chk('빼낸 파일은 작업 폴더에 그대로 있다', '[ "$(cat /srv/repo/.env)" = DB_PASS=example ] && [ "$(cat /srv/repo/dist/bundle.js)" = bundle ] && [ -f /srv/repo/dist/bundle.js.map ] && [ "$(cat /srv/repo/src/app.js)" = "console.log(1)" ]'),
      chk('아직 커밋은 만들지 않았다', '! ' + G + ' rev-parse -q --verify HEAD >/dev/null')])

# 2
b.nt('amend 에 섞여 들어간 변경 되돌리기',
     '`/srv/repo` 에서 "login: 로그인 화면 추가" 커밋에 `login.html` 만 담아 두었는데, 방금 실수로 `git add -A` 후 `git commit --amend --no-edit` 를 해서 **작업 중이던 `settings.cfg` 의 수정과 `debug.log` 까지** 그 커밋에 들어갔습니다. 아직 push 하지 않았습니다.\n\n그 커밋을 **`login.html` 만 담은 원래 모습**으로 되돌리세요. 대신 `settings.cfg` 의 수정과 `debug.log` 는 **지우지 말고 작업 폴더에 남겨** 두어야 합니다. (스테이징 여부는 상관없습니다)',
     'amend 도 HEAD 를 옮기는 동작이라 이동 기록이 남습니다. amend 하기 직전 위치로 가되, 작업 폴더의 파일은 건드리지 않는 모드를 고르세요.',
     "cd /srv/repo\ngit reflog -3        # HEAD@{1} 이 amend 하기 전 커밋\ngit reset HEAD@{1}  # 기본 --mixed: 커밋과 스테이징만 되돌리고 작업 폴더는 그대로\ngit status --short\n\n# --soft 로 하면 두 파일이 스테이징에 남는다. --hard 는 settings.cfg 의 수정을 버리므로 안 된다",
     HDR + "mkdir -p /srv/repo && cd /srv/repo && git init -q\nprintf 'ver=1\\n' > settings.cfg && git add . && git commit -qm 'init: 기본 설정'\nprintf '<form>\\n' > login.html && git add login.html && git commit -qm 'login: 로그인 화면 추가'\nprintf 'ver=1\\nverbose=true\\n' > settings.cfg && printf 'trace\\n' > debug.log\ngit add -A && git commit -q --amend --no-edit\n",
     [chk('커밋이 login.html 만 담은 모습이다', '[ "$(' + G + ' rev-list --count HEAD)" = 2 ] && [ "$(' + SUBJ('HEAD') + ')" = "login: 로그인 화면 추가" ] && [ "$(' + G + ' ls-tree -r --name-only HEAD | tr "\\n" " ")" = "login.html settings.cfg " ] && [ "$(' + G + ' show HEAD:settings.cfg)" = ver=1 ]'),
      chk('settings.cfg 수정이 작업 폴더에 남았다', 'grep -qx verbose=true /srv/repo/settings.cfg && grep -qx ver=1 /srv/repo/settings.cfg'),
      chk('debug.log 도 남았다', '[ "$(cat /srv/repo/debug.log)" = trace ]')])

# 3
b.nt('보관함에서 파일 하나만 꺼내기',
     '`/srv/repo` 에는 보관함(stash)이 두 개 있습니다. `git stash list` 로 보면 메시지가 "검색 작업" 인 것과 "장바구니 작업" 인 것입니다. 둘 다 `a.txt` 와 `b.txt` 를 고쳤습니다.\n\n**"검색 작업" 보관함에 든 `b.txt` 만** 지금 작업 폴더로 가져오세요. `a.txt` 와 `c.txt` 는 그대로여야 하고, **보관함 두 개는 하나도 지우지 말고** 그대로 둡니다.',
     '`stash pop` 과 `stash apply` 는 보관함 전체를 적용합니다. 보관함도 커밋의 한 종류라서, 특정 커밋에서 파일 하나만 가져오는 명령에 보관함 이름을 그대로 쓸 수 있습니다.',
     "cd /srv/repo\ngit stash list\ngit restore --source='stash@{1}' -- b.txt   # 목록에서 '검색 작업' 은 stash@{1}\ngit status --short\n\n# git checkout 'stash@{1}' -- b.txt 도 같다(스테이징까지 함께 바뀐다). 보관함은 그대로 남는다",
     HDR + "mkdir -p /srv/repo && cd /srv/repo && git init -q\nprintf 'name=shop\\n' > a.txt && printf 'mode=basic\\n' > b.txt && printf 'x\\n' > c.txt && git add . && git commit -qm init\nprintf 'name=shop-v2\\n' > a.txt && { printf 'mode=search\\n'; for i in 1 2 3 4 5 6 7 8 9 10 11 12; do printf 'shard_%s=on-%s\\n' $i $((i*7)); done; } > b.txt && git stash push -q -m '검색 작업'\nprintf 'name=shop-beta\\n' > a.txt && printf 'mode=cart\\ncoupon=on\\n' > b.txt && git stash push -q -m '장바구니 작업'\n",
     [chk('b.txt 가 "검색 작업" 의 내용이다', '[ "$(cat /srv/repo/b.txt)" = "$(' + G + ' show "stash@{1}:b.txt")" ] && grep -qx mode=search /srv/repo/b.txt && [ "$(wc -l < /srv/repo/b.txt)" = 13 ]'),
      chk('a.txt 와 c.txt 는 그대로다', '[ "$(cat /srv/repo/a.txt)" = name=shop ] && [ "$(cat /srv/repo/c.txt)" = x ] && [ "$(' + G + ' status --porcelain | cut -c4- | tr "\\n" " ")" = "b.txt " ]'),
      chk('보관함 두 개가 그대로 남았다', '[ "$(' + G + ' stash list | wc -l)" = 2 ] && ' + G + ' stash list | grep -q "검색 작업" && ' + G + ' stash list | grep -q "장바구니 작업"')])

# 5
b.nt('폴더를 옛 릴리스 모습 그대로 되돌리기',
     '`/srv/repo` 에서 태그 `release-1` 이후 `config` 폴더가 바뀌었습니다. `app.conf` 를 고쳤고, `db.conf` 를 지웠고, `cache.conf` 를 새로 만들었습니다. `src` 폴더도 함께 바뀌었습니다.\n\n**`config` 폴더만** `release-1` 때 모습 그대로 되돌리세요. 바뀐 파일은 옛 내용으로, 지운 파일은 되살리고, 그 뒤에 새로 생긴 파일은 **없어져야** 합니다. `src` 는 지금 그대로 두고, 커밋은 하지 않습니다.',
     '파일 하나를 옛 커밋에서 가져오는 명령에 폴더를 넘길 수 있습니다. 다만 명령에 따라 "그 뒤에 새로 생긴 파일"을 지워 주는 것도 있고 그대로 두는 것도 있으니, 결과 폴더를 직접 확인하세요.',
     "cd /srv/repo\ngit restore --source=release-1 -- config\nls -A config\ngit status --short\n\n# git checkout release-1 -- config 는 cache.conf 를 지우지 않는다. 그 경우 git rm -f config/cache.conf 로 따로 지워야 한다",
     HDR + "mkdir -p /srv/repo/config /srv/repo/src && cd /srv/repo && git init -q\nprintf 'port=80\\n' > config/app.conf && printf 'host=db1\\n' > config/db.conf && printf 'echo hi\\n' > src/main.sh && git add . && git commit -qm '릴리스 1' && git tag release-1\nprintf 'port=8080\\n' > config/app.conf && git rm -q config/db.conf && printf 'size=10\\n' > config/cache.conf && printf 'echo hello\\n' > src/main.sh && git add -A && git commit -qm '설정과 스크립트 정리'\n",
     [chk('config 폴더가 release-1 때와 같다', '[ "$(ls -A /srv/repo/config | tr "\\n" " ")" = "app.conf db.conf " ] && [ "$(cat /srv/repo/config/app.conf)" = port=80 ] && [ "$(cat /srv/repo/config/db.conf)" = host=db1 ]'),
      chk('src 는 지금 그대로다', '[ "$(cat /srv/repo/src/main.sh)" = "echo hello" ] && ' + G + ' diff --quiet HEAD -- src'),
      chk('커밋은 만들지 않았다', '[ "$(' + SUBJ('HEAD') + ')" = "설정과 스크립트 정리" ] && [ "$(' + G + ' rev-list --count HEAD)" = 2 ]')])

# 7
b.nt('충돌한 stash pop 을 취소하고 보관함은 살리기',
     '`/srv/repo` 에서 `git stash pop` 을 했더니 `f` 파일에서 **충돌**이 났고, 파일이 충돌 표시로 가득합니다. 지금은 아직 정리할 준비가 안 됐습니다.\n\n작업 폴더를 **충돌 이전의 깨끗한 상태**(현재 커밋 그대로)로 되돌리되, **보관함(stash)은 지우지 말고** 그대로 남겨 두세요. 나중에 다시 꺼내 쓸 겁니다. 커밋은 새로 만들지 않습니다.',
     '충돌이 난 상태에서 보관함이 어떻게 되어 있는지 먼저 살펴보세요. 그리고 충돌 때문에 어긋난 파일 상태를 정리하는 방법을 찾아보세요.',
     "cd /srv/repo\ngit status --short        # UU f\ngit stash list           # 보관함은 아직 남아 있다\ngit reset --hard HEAD    # 충돌 상태를 버리고 현재 커밋 모습으로\ngit status --short\ngit stash list\n\n# git restore --source=HEAD --staged --worktree -- f 도 같다. git stash drop 을 하면 보관함이 사라지므로 안 된다",
     HDR + "mkdir -p /srv/repo && cd /srv/repo && git init -q\nprintf 'a\\n' > f && printf 'x\\n' > g && git add . && git commit -qm c1\nprintf 'mine\\n' > f && git stash push -q -m '내 수정'\nprintf 'theirs\\n' > f && git commit -qam c2\ngit stash pop >/dev/null 2>&1 || true\n",
     [chk('충돌 상태가 없고 작업 폴더가 커밋과 같다', '[ -z "$(' + G + ' status --porcelain)" ] && [ "$(cat /srv/repo/f)" = theirs ] && [ -z "$(' + G + ' ls-files -u)" ]'),
      chk('보관함이 그대로 남았다', '[ "$(' + G + ' stash list | wc -l)" = 1 ] && ' + G + ' stash list | grep -q "내 수정" && [ "$(' + G + ' show "stash@{0}:f")" = mine ]'),
      chk('커밋은 늘지 않았다', '[ "$(' + G + ' rev-list --count HEAD)" = 2 ] && [ "$(' + SUBJ('HEAD') + ')" = c2 ]')])

# 8
b.nt('지울 것과 남길 것을 나눠 clean 하기',
     '`/srv/site` 작업 폴더가 지저분합니다. 추적하지 않는 파일(`memo.txt`, `tmp/`)과 `.gitignore` 에 걸려 무시되는 파일(`build/`, `debug.log`, `old/` 안의 파일)이 쌓였습니다.\n\n이 쓰레기를 **모두 지우되**, 무시 규칙에 걸려 있지만 **`.env.local`(내 로컬 설정)은 남기세요.** `libs/shared` 는 다른 저장소를 통째로 복제해 둔 폴더라 **그대로 남겨야** 하고, 추적 중인 `app.conf` 의 **고친 내용도 건드리면 안 됩니다.** 지우기 전에 **무엇이 지워질지 미리 본 결과를 `/tmp/clean-preview.txt` 에 저장**한 뒤 실제로 지우세요.',
     '`git clean` 은 기본적으로 무시된 파일은 건드리지 않습니다. 무시된 파일까지 포함하는 옵션과, 지울 대상에서 뺄 패턴을 정하는 옵션이 따로 있습니다. 먼저 미리보기 옵션으로 목록을 만들어 파일로 저장하세요(실제 삭제 전에만 의미가 있습니다).',
     "cd /srv/site\ngit clean -ndx -e .env.local > /tmp/clean-preview.txt   # 미리보기 저장: 'Would skip repository libs/shared' 도 보인다\ngit clean -fdx -e .env.local     # 실제로 지움\ngit status --short --ignored\n\n# -x: 무시된 파일까지 / -e: 지울 대상에서 뺄 패턴 / -d: 폴더까지. -f 를 두 번(-ff) 주면 libs/shared 같은 다른 저장소까지 지워지므로 한 번만 쓴다",
     HDR + "mkdir -p /srv/site && cd /srv/site && git init -q\nprintf 'build/\\n*.log\\n.env.local\\nold/\\n' > .gitignore && printf 'c\\n' > app.conf && printf '<html>\\n' > index.html && git add -A && git commit -qm init\nprintf 'tuned=yes\\n' >> app.conf\nmkdir -p build tmp old libs && printf 'o\\n' > build/out.js && printf 'l\\n' > debug.log && printf 'secret=example\\n' > .env.local && printf 't\\n' > tmp/t.bin && printf 'n\\n' > memo.txt && printf 'z\\n' > old/z.dat\ngit init -q libs/shared && cd libs/shared && printf 's\\n' > s.c && git add s.c && git commit -qm s\n",
     [chk('쓰레기가 모두 지워졌다', 'cd /srv/site && [ ! -e build ] && [ ! -e debug.log ] && [ ! -e tmp ] && [ ! -e memo.txt ] && [ ! -e old ]'),
      chk('.env.local 과 복제해 둔 저장소가 남았다', '[ "$(cat /srv/site/.env.local)" = secret=example ] && [ -f /srv/site/libs/shared/s.c ] && git -C /srv/site/libs/shared log -1 --format=%s | grep -qx s'),
      chk('지우기 전 미리보기를 저장해 두었다', 'p=/tmp/clean-preview.txt; [ -s $p ] && grep -q "Would remove build/" $p && grep -q "Would remove debug.log" $p && grep -q "Would remove tmp/" $p && grep -q "Would remove memo.txt" $p && grep -q "Would remove old/" $p && grep -q "Would skip repository libs/shared" $p && ! grep -q "env.local" $p'),
      chk('추적 파일은 그대로다', '[ "$(cat /srv/site/app.conf)" = "$(printf "c\\ntuned=yes")" ] && [ "$(git -C /srv/site status --porcelain --ignored | LC_ALL=C sort | tr "\\n" "|")" = " M app.conf|!! .env.local|?? libs/|" ]')])

# 9
b.choice('빨리감기 병합 뒤 HEAD~1', '`main`(c1, c2)에 세 커밋(f1, f2, f3)이 이어진 `feature` 브랜치를 `git merge feature` 로 **빨리감기 병합**했습니다. 병합 커밋은 생기지 않았습니다. 마음이 바뀌어 `git reset --hard HEAD~1` 로 병합 전으로 돌아가려 하면 main 은 어디로 갈까요?', '빨리감기 병합 뒤 main 의 이력이 어떤 모양인지 그려 보세요.',
         ['f2: 가져온 세 커밋 중 마지막 바로 앞 커밋', 'c2: 병합하기 전에 main 이 있던 커밋', 'c1: 병합 전 main 에서 한 칸 더 앞 커밋', '병합 커밋이 없어서 오류로 멈춘다'], 0,
         '빨리감기는 main 이름표를 feature 의 끝(f3)으로 옮기기만 해서 이력이 c1-c2-f1-f2-f3 한 줄이 됩니다. 그래서 `HEAD~1` 은 f2 이고 병합 전(c2)이 아닙니다. 병합 전으로 가려면 `git reset --hard ORIG_HEAD` 나 `git reset --hard main@{1}`(브랜치 reflog)처럼 직전 위치를 이름으로 지정합니다.')

# 10
b.fill('무시된 파일까지 지우되 하나는 남기기', '무시된 파일과 폴더까지 지우되 `.env.local` 만 지울 대상에서 **빼는** 명령을 완성하세요.', '8번 실습에서 쓴 옵션입니다.',
       'git clean -fdx {0} .env.local', ['-e', '-i', '-X', '-n', '--keep'], [0],
       '`-x` 는 무시된 파일까지, `-d` 는 폴더까지, `-f` 는 실제 삭제를 뜻하고, `-e 패턴` 은 그 패턴을 지울 대상에서 뺍니다. `-X` 는 반대로 무시된 파일**만** 지우고, `-n` 은 지우지 않고 미리 보기만, `-i` 는 하나씩 물어보며 지우는 대화형입니다. `--keep` 이라는 옵션은 없습니다.')

# 11
b.order('충돌한 stash pop 을 취소하는 순서', '`git stash pop` 이 충돌로 멈췄을 때 보관함을 지키며 깨끗한 상태로 돌아가는 순서입니다. 무엇이 충돌했는지는 가장 먼저 파악하고, 충돌 상태를 버리는 일은 보관함이 남아 있음을 확인한 **뒤에** 하며, 결과를 확인하는 일은 **맨 마지막**입니다. 올바른 순서로 놓으세요.', '상태를 읽고 판단한 다음에 움직입니다.',
        ['git reset --hard 로 충돌 상태를 버린다', 'git stash list 로 보관함이 남아 있는지 확인한다', 'git status 로 충돌 중인 파일이 무엇인지 읽는다', 'git status 와 git stash list 로 깨끗한 상태이고 보관함도 남았는지 확인한다'], [2, 1, 0, 3],
        '충돌이 난 pop 은 보관함을 지우지 않고 남겨 둡니다. 그래서 `git status` 로 충돌 파일을 읽고, `git stash list` 로 보관함이 살아 있음을 확인한 뒤, `git reset --hard` 로 충돌 상태를 버립니다. 마지막에 작업 폴더가 깨끗하고 보관함이 그대로인지 다시 봅니다. 확인 없이 `git stash drop` 까지 해 버리면 되돌릴 수 없습니다.')

if __name__ == '__main__':
    preview(b)
