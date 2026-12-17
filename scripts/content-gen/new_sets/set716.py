import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 716: Git 기초 손연습 4 — 하위 폴더에서 전체 변경 한 커밋, 한글 파일 이름이 8진수로 보일 때, 이미 고친 변경을 새 브랜치로,
# 과거 날짜로 기록, 버전 숫자 순서로 최신 태그 고르기, 내 로컬 설정만 숨기기, 커밋 메시지 틀, 맨 처음 커밋 찾아 태그.
# 비교한 기존 터미널 세트(Git): 52(config·init·add/commit·diff·부분 커밋·log·.gitignore), 53, 54, 56, 94~96, 365, 368, 373, 476·477, 486, 491, 495, 504,
#  625~628, 635, 640, 655, 656, 663, 664, 673, 674, 684~686, 696, 697, 704, 705 (set715 는 다른 단원).
#  퀴즈까지 확인: 200(add . 와 -A 와 -u 구분 퀴즈), 180(assume-unchanged 와 skip-worktree 퀴즈), 323(공백 문제 확인 순서 퀴즈), 168(switch - 오류) 는 글로만 있고 손으로 해 보는 실습은 없다.
# 새로운 점(터미널 기준):
#  1) 하위 폴더 안에서 작업 중일 때 저장소 전체(위쪽 폴더·새 파일 포함)를 한 커밋으로(52·673 은 최상위에서 add, 696 은 폴더 삭제)
#  2) 한글 파일 이름이 \353\263... 로 보이는 문제를 core.quotePath 로 풀기(655 는 줄바꿈·무시 파일, 터미널 세트 없음)
#  3) main 에서 이미 고친(커밋 전) 변경을 그대로 새 브랜치 커밋으로(95 는 이미 한 커밋 옮기기, 663 은 stash·worktree)
#  4) 커밋 날짜를 과거로 기록(--date)(673 은 날짜로 거르기만)
#  5) 1.9 < 1.10 의 버전 순서로 최신 태그 고르는 스크립트(368 은 패턴으로 찾기, 697 은 --contains)
#  6) 추적 중인 설정 파일의 내 로컬 수정만 status·add -A·commit -a 에서 숨기기(180 은 퀴즈뿐, 684 는 모드)
#  7) 커밋 메시지 틀(commit.template)을 정해 편집기에 미리 채우기(486 은 alias·includeIf, 655 는 훅)
#  8) 수백 줄 이력에서 맨 처음 커밋(부모 없는 커밋)을 찾아 태그(674 는 rebase 로 메시지 고치기, 685 는 줄 이력)
# 샌드박스 linux. 작업 저장소는 /tmp/w.

G = 'git -C /tmp/w'
INIT = """rm -f /root/.gitconfig
git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main
rm -rf /tmp/w /srv/lab /tmp/chk* /tmp/*.txt && mkdir -p /srv/lab
git init -q /tmp/w && cd /tmp/w
"""

b = SetBuilder(716, 'Git 기초 손연습 4: 하위 폴더에서 전체 기록, 한글 이름 깨짐, 고친 변경을 새 브랜치로, 과거 날짜 기록, 버전 순서 태그, 로컬 설정 숨기기, 메시지 틀, 첫 커밋 찾기',
               '기초 명령을 익힌 뒤 처음 마주치는 "어, 왜 이러지?" 싶은 상황을 하나씩 해 봅니다. 하위 폴더 안에서 작업하다 저장소 전체를 기록하기, 한글 파일 이름이 이상한 숫자로 보일 때 고치기, main 에서 이미 고쳐 버린 변경을 새 브랜치로 옮겨 기록하기, 깜빡한 작업을 그날 날짜로 기록하기, 1.9 와 1.10 을 제대로 비교해 최신 태그 고르기, 내 컴퓨터에서만 바꾼 설정 파일을 실수로 올리지 않게 숨기기, 커밋 메시지 틀 만들기, 맨 처음 커밋 찾기까지 천천히 따라 해 봅니다.',
               'linux', 'Git', 12, 90, '🔰',
               [{"title": "git add 문서", "url": "https://git-scm.com/docs/git-add"}, {"title": "git config 문서", "url": "https://git-scm.com/docs/git-config"}, {"title": "git tag 문서", "url": "https://git-scm.com/docs/git-tag"}, {"title": "git update-index 문서", "url": "https://git-scm.com/docs/git-update-index"}], 716)

# 1
b.nt('하위 폴더 안에서 저장소 전체를 한 번에 기록하기',
     '`/tmp/w` 에서 오늘 한 작업이 저장소 여기저기에 흩어져 있습니다. 최상위의 `README.md` 와 새 파일 `notes.txt`, `docs` 폴더의 고친 파일과 새 파일, `src` 폴더의 고친 파일과 새 파일입니다. 지금 **`/tmp/w/src` 폴더 안에서 일하고 있다고 생각하고**, 이 변경을 **전부** 커밋 메시지 `오늘 작업 정리` 한 커밋으로 남기세요. 남는 변경이 없어야 합니다.',
     '`git add .` 의 점은 "지금 있는 폴더"입니다. 위쪽 폴더의 파일까지 한 번에 올리는 방법은 여러 가지입니다. 커밋 뒤에 `git status` 가 깨끗한지 꼭 확인하세요.',
     "cd /tmp/w/src\ngit status --short           # 위쪽 파일 경로는 ../ 로 보인다\ngit add -A                 # 폴더와 상관없이 저장소 전체 (git add :/ 도 같다)\ngit commit -m '오늘 작업 정리'\ngit status --short           # 아무것도 안 나와야 한다\n\n# git add . 은 지금 폴더 아래만 올린다. 그래서 src 안에서 add . 만 하면 README.md·docs·notes.txt 가 빠진다",
     INIT + r"""mkdir docs src
printf 'readme\n' > README.md && printf 'guide\n' > docs/guide.md && printf 'app\n' > src/app.txt
git add . && git commit -qm init
printf 'readme2\n' >> README.md && printf 'guide2\n' >> docs/guide.md && printf 'app2\n' >> src/app.txt
printf 'faq\n' > docs/faq.md && printf 'util\n' > src/util.txt && printf 'memo\n' > notes.txt
""",
     [chk('커밋이 하나만 늘었고 메시지가 맞다', '[ "$(' + G + ' rev-list --count HEAD)" = 2 ] && [ "$(' + G + ' log -1 --format=%s)" = "오늘 작업 정리" ]'),
      chk('위쪽 폴더의 변경과 새 파일까지 모두 들어갔다', G + ' ls-tree -r --name-only HEAD > /tmp/chk.names; [ "$(LC_ALL=C sort /tmp/chk.names | tr "\\n" " ")" = "README.md docs/faq.md docs/guide.md notes.txt src/app.txt src/util.txt " ] && [ "$(' + G + ' show HEAD:README.md | tail -n 1)" = readme2 ] && [ "$(' + G + ' show HEAD:docs/guide.md | tail -n 1)" = guide2 ] && [ "$(' + G + ' show HEAD:src/app.txt | tail -n 1)" = app2 ]'),
      chk('남은 변경이 없다', '[ -z "$(' + G + ' status --porcelain)" ]')])
# 2
b.nt('한글 파일 이름이 이상한 숫자로 보일 때',
     '`/tmp/w` 에 한글 이름의 문서 두 개(`보고서.txt`, `회의록 1월.md`)를 만들었는데, `git status --short` 에서 `"\\353\\263\\264..."` 처럼 따옴표와 숫자 덩어리로 보입니다. 설정을 고쳐서 **이름이 한글 그대로 보이게** 하세요. 그리고 두 파일을 커밋 메시지 `한글 문서 추가` 로 기록하세요. 파일 이름은 바꾸지 않습니다.',
     'Git 은 영문·숫자가 아닌 글자가 든 경로를 따옴표로 감싸 숫자로 바꿔 보여 주는 규칙이 있고, 그 규칙을 켜고 끄는 설정이 있습니다. `git config` 문서의 core 항목을 찾아보세요.',
     "cd /tmp/w\ngit status --short                 # \"\\353\\263\\264...\" 로 보인다\ngit config core.quotePath false   # 이 저장소만 (--global 로 전체)\ngit status --short                 # 한글 그대로 보인다\ngit add .\ngit commit -m '한글 문서 추가'\n\n# core.quotePath 가 true 면 ASCII 가 아닌 글자를 8진수로 바꿔 보여 준다. 파일 자체는 처음부터 멀쩡했고 보여 주는 방식만의 문제다",
     INIT + r"""printf '월간 보고\n' > '보고서.txt' && printf '회의 내용\n' > '회의록 1월.md'
""",
     [chk('이름이 한글 그대로 보이게 설정했다', '[ "$(' + G + ' config --type=bool core.quotePath)" = false ]'),
      chk('커밋에 두 한글 파일이 들어 있다', G + ' ls-tree -r --name-only HEAD > /tmp/chk.names 2>/dev/null; grep -qx "보고서.txt" /tmp/chk.names && grep -qx "회의록 1월.md" /tmp/chk.names'),
      chk('메시지가 맞고 남은 변경이 없다', '[ "$(' + G + ' log -1 --format=%s)" = "한글 문서 추가" ] && [ -z "$(' + G + ' status --porcelain)" ]'),
      chk('파일 내용은 그대로다', '[ "$(' + G + ' show HEAD:보고서.txt)" = "월간 보고" ] && [ "$(' + G + ' show "HEAD:회의록 1월.md")" = "회의 내용" ]')])
# 3
b.nt('main 에서 이미 고쳐 버린 변경을 새 브랜치로',
     '`/tmp/w` 의 `main` 위에서 로그인 버그를 고치기 시작했는데, 새 브랜치를 만들고 시작했어야 했다는 걸 뒤늦게 깨달았습니다. 아직 커밋은 하지 않았습니다(`app.txt` 를 고쳤고 새 파일 `retry.txt` 가 있습니다). **`main` 은 원래 상태 그대로** 두고, 이 변경을 새 브랜치 `login-fix` 에 커밋 메시지 `로그인 재시도 수정` 한 커밋으로 남기세요. 작업한 파일은 하나도 잃으면 안 됩니다.',
     '아직 커밋하지 않은 변경은 특정 브랜치의 것이 아니라 "작업 폴더에 있는 것"입니다. 브랜치를 새로 만들며 옮겨 가면 그 변경이 어떻게 되는지 직접 해 보세요.',
     "cd /tmp/w\ngit status --short\ngit switch -c login-fix      # 변경은 그대로 따라온다\ngit add -A\ngit commit -m '로그인 재시도 수정'\ngit log --oneline --all --graph\n\n# 커밋 전의 변경은 작업 폴더 소속이라, 브랜치를 만들어 옮겨 가면 그대로 따라온다(checkout -b 도 같다). 그 위에 커밋하면 main 은 손대지 않는다",
     INIT + r"""printf 'login\n' > app.txt && git add . && git commit -qm 'v1'
printf 'login\nlogout\n' > app.txt && git commit -qam 'v2'
printf 'login\nlogout\ntimeout=30\n' > app.txt && printf 'retry=3\n' > retry.txt
""",
     [chk('main 은 원래 두 커밋 그대로다', '[ "$(' + G + ' rev-list --count main)" = 2 ] && [ "$(' + G + ' log -1 --format=%s main)" = v2 ] && [ "$(' + G + ' show main:app.txt | tr "\\n" " ")" = "login logout " ]'),
      chk('login-fix 에 커밋 하나가 더 있고 내용이 맞다', '[ "$(' + G + ' rev-list --count main..login-fix)" = 1 ] && [ "$(' + G + ' log -1 --format=%s login-fix)" = "로그인 재시도 수정" ] && [ "$(' + G + ' show login-fix:app.txt | tail -n 1)" = timeout=30 ] && [ "$(' + G + ' show login-fix:retry.txt)" = retry=3 ]'),
      chk('작업 폴더에 변경이 남지 않았다', '[ -z "$(' + G + ' status --porcelain)" ]')])
# 4
b.nt('깜빡한 작업을 그날 날짜로 기록하기',
     '`/tmp/w` 에 지난주 목요일에 쓴 `report.txt` 가 있는데 커밋을 깜빡했습니다. 이 파일을 **2026년 3월 5일 오후 3시 30분(한국 시간, +0900)에 작성한 것으로** 커밋 메시지 `주간 보고` 로 기록하세요. 이력에서 날짜가 그날로 보여야 합니다.',
     '커밋에는 날짜를 직접 정해 주는 방법이 있습니다. 명령의 옵션이나, 명령 앞에 붙이는 환경 변수 둘 중 하나입니다. `git log` 로 날짜를 확인하세요.',
     "cd /tmp/w\ngit add report.txt\ngit commit -m '주간 보고' --date='2026-03-05 15:30:00 +0900'\ngit log -1 --format=fuller\n\n# 환경 변수로도 된다: GIT_AUTHOR_DATE='2026-03-05 15:30:00 +0900' git commit -m '주간 보고'\n# --date 는 작성 날짜(Author date)만 바꾼다. 커밋한 날짜(Commit date)는 지금 그대로다",
     INIT + r"""printf 'base\n' > a.txt && git add . && git commit -qm init
printf '이번 주 보고\n' > report.txt
""",
     [chk('커밋이 하나 늘었고 메시지가 맞다', '[ "$(' + G + ' rev-list --count HEAD)" = 2 ] && [ "$(' + G + ' log -1 --format=%s)" = "주간 보고" ]'),
      chk('작성 날짜가 그날 오후 3시 30분(+0900)이다', '[ "$(' + G + ' log -1 --format=%aI)" = "2026-03-05T15:30:00+09:00" ]'),
      chk('report.txt 가 그 커밋에 들어 있다', '[ "$(' + G + ' show HEAD:report.txt)" = "이번 주 보고" ] && [ -z "$(' + G + ' status --porcelain)" ]')])
# 5
LATEST_REPO = r"""mkrepo() { d=$1; shift; rm -rf $d; git init -q $d; i=0
  for t in "$@"; do i=$((i+1)); echo $i > $d/f; git -C $d add f
    GIT_AUTHOR_DATE="@$((1760000000 - i*86400)) +0000" GIT_COMMITTER_DATE="@$((1760000000 - i*86400)) +0000" git -C $d commit -qm "c$i"
    git -C $d tag $t; done; }
"""
b.nt('버전 숫자 순서로 최신 태그 고르기',
     '릴리스 담당자가 매번 `git tag` 목록을 눈으로 훑어 최신 버전을 찾습니다. `/srv/lab/latest.sh` 를 만들어 자동화하세요. `bash /srv/lab/latest.sh 저장소경로` 로 실행하면 그 저장소의 **`v숫자.숫자.숫자` 꼴 태그 중 가장 높은 버전 하나**만 한 줄로 출력해야 합니다(예: `v1.4.2`). `v` 로 시작하지 않는 태그는 무시합니다. 연습용 저장소 `/tmp/w` 에서 먼저 태그 목록을 살펴보세요.',
     '`git tag` 의 기본 목록은 글자 순서라서 `v1.10.0` 이 `v1.9.0` 보다 앞에 놓입니다. `git tag` 에는 정렬 기준을 정하는 옵션이 있고, 그중 버전 숫자로 비교하는 기준이 있습니다. 저장소 경로를 인자로 받으려면 `git -C` 가 편합니다.',
     "cat > /srv/lab/latest.sh <<'EOF'\ngit -C \"$1\" tag --list 'v[0-9]*' --sort=-v:refname | head -n 1\nEOF\nbash /srv/lab/latest.sh /tmp/w\n\n# --sort=-v:refname : 맨 앞에 - 는 내림차순, v:refname 은 숫자 덩어리를 크기로 비교(1.9 < 1.10). 태그를 만든 날짜순(creatordate)은 버전 순서와 다를 수 있다",
     INIT + LATEST_REPO + "mkrepo /tmp/w v1.9.0 v1.2.0 v1.10.1 v1.10.0 stable backup-2025 v1.3.0\n",
     [chk('스크립트가 연습용 저장소에서 최신 태그를 낸다', 'bash /srv/lab/latest.sh /tmp/w > /tmp/chk.out 2>/dev/null; [ "$(cat /tmp/chk.out)" = v1.10.1 ]'),
      chk('다른 저장소에서도 맞게 고른다', LATEST_REPO + 'mkrepo /tmp/chk.b v3.1.0 v3.12.0 v3.2.0 v3.9.0 release-candidate; bash /srv/lab/latest.sh /tmp/chk.b > /tmp/chk.out 2>/dev/null; r=$?; rm -rf /tmp/chk.b; [ $r = 0 ] && [ "$(cat /tmp/chk.out)" = v3.12.0 ]'),
      chk('v 로 시작하는 태그가 하나뿐인 저장소도 다룬다', LATEST_REPO + 'mkrepo /tmp/chk.c latest v0.0.7 nightly; bash /srv/lab/latest.sh /tmp/chk.c > /tmp/chk.out 2>/dev/null; r=$?; rm -rf /tmp/chk.c; [ $r = 0 ] && [ "$(cat /tmp/chk.out)" = v0.0.7 ] && [ "$(wc -l < /tmp/chk.out)" = 1 ]')])
# 6
b.nt('내 컴퓨터에서만 바꾼 설정을 실수로 올리지 않게 하기',
     '`/tmp/w` 의 `config.ini` 는 팀 저장소에 기록된 파일이라 `server=db.example.com` 이 들어 있습니다. 내 컴퓨터에서 개발하려고 그 줄을 `server=127.0.0.1` 로 바꾸려 합니다. **작업 폴더의 파일은 바꾼 채로 두되**, `git status` 에 나타나지 않고 나중에 다른 파일을 고쳐 `git add -A` 나 `git commit -a` 를 해도 **이 변경은 커밋에 절대 들어가지 않게** 해 두세요.',
     '`.gitignore` 는 아직 추적하지 않는 파일에만 듣습니다. 이미 추적 중인 파일의 변경을 Git 이 못 본 척하게 만드는 `git update-index` 의 플래그가 있습니다(참고 문서). 같은 목적의 플래그 두 가지의 차이도 읽어 보세요.',
     "cd /tmp/w\nsed -i 's/^server=.*/server=127.0.0.1/' config.ini\ngit update-index --skip-worktree config.ini\ngit status --short           # 아무것도 안 나온다\ngit ls-files -v config.ini   # S 로 시작\n\n# 되돌릴 때: git update-index --no-skip-worktree config.ini. 팀원이 이 파일을 바꿔 pull 하면 충돌하니 그때 이 플래그를 풀고 정리한다\n# --assume-unchanged 도 비슷하게 숨기지만 성능용 힌트라 Git 이 필요하면 무시할 수 있다. 로컬 설정 숨기기에는 skip-worktree 가 맞다",
     INIT + r"""printf 'server=db.example.com\nport=5432\n' > config.ini && printf 'hello\n' > readme.txt
git add . && git commit -qm init
""",
     [chk('작업 폴더에는 내 값이 들어 있다', 'grep -qx server=127.0.0.1 /tmp/w/config.ini && grep -qx port=5432 /tmp/w/config.ini'),
      chk('git status 에 나타나지 않는다', '[ -z "$(' + G + ' status --porcelain)" ]'),
      chk('Git 이 이 파일의 변경을 건너뛰도록 표시했다', '[ "$(' + G + ' ls-files -v config.ini | cut -c1)" = S ]'),
      chk('다른 파일을 커밋해도 이 변경은 들어가지 않는다', 'rm -rf /tmp/chk.w; cp -a /tmp/w /tmp/chk.w; printf "more\\n" >> /tmp/chk.w/readme.txt; git -C /tmp/chk.w add -A >/dev/null 2>&1; git -C /tmp/chk.w commit -qam more >/dev/null 2>&1; r1=$(git -C /tmp/chk.w show HEAD:readme.txt | tail -n 1); r2=$(git -C /tmp/chk.w show HEAD:config.ini | head -n 1); rm -rf /tmp/chk.w; [ "$r1" = more ] && [ "$r2" = server=db.example.com ]')])
# 7
b.nt('커밋 메시지 틀 만들어 두기',
     '팀에서 커밋 메시지를 두 항목으로 쓰기로 했습니다. `/tmp/w` 에서 메시지 없이 `git commit` 만 했을 때 열리는 편집기에 **미리 이런 두 줄이 채워져 있게** 해 두세요: 첫 줄 `무엇을:` 둘째 줄 `왜:` (각각 한 줄에 이 글자만). 틀 파일은 어디에 두어도 됩니다. 저장소의 파일 내용은 건드리지 마세요.',
     'Git 에는 커밋 메시지의 초안이 될 파일을 정해 주는 설정이 있습니다. 파일을 만든 뒤 그 경로를 설정에 넣어 보세요. 이 저장소에서만 쓰려면 `--global` 은 필요 없습니다.',
     "cd /tmp/w\nprintf '무엇을:\\n왜:\\n' > /tmp/w/.git/msg-template.txt\ngit config commit.template /tmp/w/.git/msg-template.txt\ngit config --get commit.template\n\n# 이제 -m 없이 git commit 을 하면 편집기에 그 틀이 미리 들어 있다(-m 으로 쓰면 틀은 쓰이지 않고, 스테이징한 변경이 없으면 편집기도 열리지 않는다). # 로 시작하는 줄은 저장할 때 메시지에서 빠진다",
     INIT + r"""printf 'hello\n' > readme.txt && git add . && git commit -qm init
""",
     [chk('편집기가 열릴 때 두 줄 틀이 그 순서로 미리 채워져 있다', 'rm -rf /tmp/chk.w /tmp/chk.seen; cp -a /tmp/w /tmp/chk.w; printf "x\\n" >> /tmp/chk.w/readme.txt; git -C /tmp/chk.w add readme.txt; printf "#!/bin/sh\\ncp \\"\\$1\\" /tmp/chk.seen\\nexit 1\\n" > /tmp/chk.ed.sh; chmod +x /tmp/chk.ed.sh; GIT_EDITOR=/tmp/chk.ed.sh git -C /tmp/chk.w commit >/dev/null 2>&1; a=$(grep -nx "무엇을:" /tmp/chk.seen | head -n 1 | cut -d: -f1); w=$(grep -nx "왜:" /tmp/chk.seen | head -n 1 | cut -d: -f1); rm -rf /tmp/chk.w /tmp/chk.ed.sh /tmp/chk.seen; [ -n "$a" ] && [ -n "$w" ] && [ "$a" -lt "$w" ]'),
      chk('저장소 파일과 이력은 그대로다', '[ "$(' + G + ' rev-list --count HEAD)" = 1 ] && [ -z "$(' + G + ' status --porcelain --untracked-files=no)" ]')])
# 8
b.nt('맨 처음 커밋을 찾아 태그 달기',
     '`/tmp/w` 에는 커밋이 서른 개 넘게 쌓여 있고 병합도 있습니다. 프로젝트의 **맨 처음 커밋**에 태그 `v0-start` 를 다세요. 현재 브랜치와 위치는 그대로 두어야 합니다(이름으로 찍어 보면 같은 제목의 커밋이 둘이니 조심하세요).',
     '맨 처음 커밋의 특징은 부모가 없다는 것입니다. `git log` 를 끝까지 내려 보거나, 부모 수로 거르는 방법도 있습니다. 태그는 `git tag 이름 커밋` 처럼 커밋을 지정해서 달 수 있습니다.',
     "cd /tmp/w\ngit rev-list --max-parents=0 HEAD      # 부모가 0 개인 커밋 = 맨 처음 커밋\ngit tag v0-start $(git rev-list --max-parents=0 HEAD)\ngit show -s --format='%h %s' v0-start\n\n# git log --reverse --format=%h | head -1 도 같은 곳을 가리킨다. 제목('chore: 시작')으로 찾으면 두 개가 나온다",
     INIT + r"""printf '0\n' > f.txt && git add . && git commit -qm 'chore: 시작'
for i in 1 2 3 4 5 6 7 8 9 10 11 12; do printf '%s\n' $i > f.txt; git commit -qam "feat: 항목 $i"; done
git switch -q -c side && for i in 1 2 3; do printf 's%s\n' $i > s.txt; git add s.txt; git commit -qm "side: $i"; done
git switch -q main && for i in 13 14 15 16 17 18; do printf '%s\n' $i > f.txt; git commit -qam "feat: 항목 $i"; done
git merge -q --no-ff side -m 'side 병합'
printf 'again\n' > f.txt && git commit -qam 'chore: 시작'
for i in 19 20 21 22 23 24 25 26 27 28; do printf '%s\n' $i > f.txt; git commit -qam "feat: 항목 $i"; done
printf 'end\n' > f.txt && git commit -qam 'feat: 마무리'
""",
     [chk('v0-start 가 맨 처음 커밋을 가리킨다', '[ "$(' + G + ' rev-parse "v0-start^{commit}" 2>/dev/null)" = "$(' + G + ' rev-list --max-parents=0 HEAD)" ]'),
      chk('현재 브랜치와 위치는 그대로다', '[ "$(' + G + ' symbolic-ref --short HEAD 2>/dev/null)" = main ] && [ "$(' + G + ' log -1 --format=%s)" = "feat: 마무리" ] && [ "$(' + G + ' rev-list --count HEAD)" = 35 ]'),
      chk('태그는 하나만 새로 생겼다', '[ "$(' + G + ' tag | tr "\\n" " ")" = "v0-start " ]')])
# 9
b.choice('커밋한 날짜까지 과거로', '4번 실습처럼 `--date` 로 작성 날짜(AuthorDate)를 과거로 정한 커밋을 만들었습니다. `git log --format=fuller` 로 보니 커밋한 날짜(CommitDate)는 여전히 지금입니다. 이 날짜까지 과거로 맞추려면 어떻게 할까요?', '`git log --format=fuller` 로 두 날짜를 나란히 열어 보세요.',
         ["`GIT_COMMITTER_DATE` 환경 변수를 함께 준다", "`--date` 를 한 번 더 주면 두 번째 값이 커밋한 날짜가 된다", "`--commit-date` 옵션을 더해 커밋한 날짜를 따로 지정한다", "`git config core.commitDate` 설정을 과거 날짜로 바꾼다"], 0,
         '`--date` 와 `GIT_AUTHOR_DATE` 는 작성 날짜만 정하고, 커밋한 날짜는 `GIT_COMMITTER_DATE` 환경 변수로 따로 정합니다. `--date` 를 여러 번 줘도 작성 날짜 하나만 바뀌고, `--commit-date` 옵션과 `core.commitDate` 설정은 Git 에 없습니다. 기본 `git log` 가 보여 주는 날짜는 작성 날짜입니다.')
# 10
b.fill('버전 순서로 정렬해 목록 보기', '`v1.9.0`, `v1.10.0` 같은 태그를 **버전 숫자로 비교해, 가장 높은 버전이 맨 위에 오도록** 나열하는 명령을 완성하세요.', '5번 실습에서 고른 정렬 기준입니다. 맨 앞 글자 하나가 순서의 방향을 정합니다.',
       "git tag --list 'v*' --sort={0}", ['-v:refname', '-refname', '-creatordate', 'v:refname', 'refname'], [0],
       "`v:refname` 은 이름 속 숫자 덩어리를 크기로 비교해(1.9 < 1.10) 정렬하고, 앞의 `-` 가 내림차순으로 뒤집어 가장 높은 버전이 맨 위에 옵니다. `refname` 은 글자 순서라 `v1.10.0` 이 `v1.9.0` 보다 앞에 오고, `creatordate` 는 만든 날짜 순서라 버전과 다를 수 있습니다. 앞에 `-` 가 없으면 가장 낮은 버전이 맨 위입니다.")
# 11
b.order('커밋 메시지 틀을 도입하는 순서', '팀의 커밋 메시지 틀을 이 저장소에 처음 도입합니다. 올바른 순서로 놓으세요.', '틀이 쓰이려면 파일과 설정이 먼저 있어야 합니다.',
        ['메시지 없이 git commit 을 실행해 편집기에 틀이 채워져 있는지 본다', '편집기에서 항목을 채우고 저장해 커밋을 마친다', '틀 파일에 항목 줄을 적는다', 'git config 로 틀 파일의 경로를 설정에 넣는다'], [2, 3, 0, 1],
        '틀 파일을 만들고(항목 줄을 적고), 설정에 경로를 넣은 뒤(`commit.template`), 메시지 없이 커밋하면 편집기에 틀이 미리 채워져 나옵니다. 항목을 채워 저장하면 커밋이 끝납니다. 스테이징한 변경이 없으면 편집기가 열리지 않고, `-m` 으로 쓰면 틀은 쓰이지 않습니다.')

if __name__ == '__main__':
    preview(b)
