import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1410: Git 단원 12(기초) 실습 — 터미널 5문제, 퀴즈 없음. 2026-12-22 공개 분야 실습 빈틈 채우기.
# 뒤에 둘 세트: 328(Git 일상 명령 정리 2/2 — commit -a, add -A, tag, ... 퀴즈). display_order 는 328 의 값(50)을 그대로 쓴다.
# 비교한 세트: 단원 12 전부(퀴즈 138·315·143·316·149·317·200·328, 실습 52·96·656·673·696·716·736)와 Git 분야 실습 전체 제목·풀이를
#   도구 이름(commit -o/--only, pathspec, tag -f, signoff, gitlink/160000, rm --cached)으로 조회했다. 형제 세트 1411 과도 겹치지 않게 나눴다.
#   - 52:8 은 add 로 파일 하나만 담고 커밋(다른 스테이징 없음) → 여기 1번은 다른 파일이 이미 스테이징된 채로 그것은 두고 한 파일만 커밋(commit -- 경로)
#   - 52:10·96 은 .gitignore 패턴, 673:2 는 add -u, 716:1 은 하위 폴더에서 add → 2번은 셸 글롭이 아니라 Git 경로 패턴('*.sql')으로 여러 폴더를 한 번에
#   - 200:11·328 은 태그 만들고 지우기 퀴즈, 368(단원 14) 은 tag -n·태그 push → 3번은 엉뚱한 커밋에 단 태그를 옮기기(tag -f)
#   - 663:3(단원 49) 은 rebase -x 로 여러 커밋에 서명 붙이기, 736:4 는 Co-authored-by → 4번은 커밋할 때 -s 로 Signed-off-by 꼬리말
#   - 627·684:6(단원 49·50) 은 의도한 서브모듈, 96:9 는 node_modules 추적 끊기 → 5번은 안에 .git 이 남은 폴더가 내용 대신 링크(160000)로 기록된 초보 실수 고치기
# 샌드박스 linux(etude-linux, git 2.34). 작업 저장소는 /tmp/w. 기대값은 /var/tmp/.s1410* 에 남긴다.

G = 'git -C /tmp/w'
INIT = """rm -f /root/.gitconfig
git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main
rm -rf /tmp/w /srv/lab /tmp/chk* /var/tmp/.s1410* && mkdir -p /srv/lab
git init -q /tmp/w && cd /tmp/w
"""

b = SetBuilder(1410, 'Git 기초 손연습 6: 급한 파일 하나만 커밋, 여러 폴더의 같은 종류 파일 담기, 잘못 단 태그 옮기기, 서명 꼬리말, 안에 .git 이 있던 폴더',
               '기초 명령으로 일상에서 자주 부딪히는 작은 상황을 하나씩 풀어 봅니다. 스테이징해 둔 작업은 그대로 두고 급한 파일 하나만 먼저 커밋하기, 여러 폴더에 흩어진 .sql 파일만 한 번에 담기, 엉뚱한 커밋에 단 릴리스 태그 옮기기, 기여 규칙대로 Signed-off-by 꼬리말을 달아 커밋하기, 안에 .git 이 남아 있어 내용 대신 링크로 기록된 폴더를 바로잡기까지 직접 해 봅니다.',
               'linux', 'Git', 12, 50, '🌱',
               [{"title": "git commit 문서", "url": "https://git-scm.com/docs/git-commit"}, {"title": "pathspec (Git 용어집)", "url": "https://git-scm.com/docs/gitglossary#Documentation/gitglossary.txt-aiddefpathspecapathspec"},
                {"title": "git tag 문서", "url": "https://git-scm.com/docs/git-tag"}, {"title": "git rm 문서", "url": "https://git-scm.com/docs/git-rm"}], 1410)
b.use_case = '작업 중에 급한 수정 하나만 먼저 올리거나, 태그·서명·폴더 기록 실수를 혼자 바로잡아야 할 때 바로 쓸 수 있어요.'

# 1
b.nt('스테이징해 둔 작업은 두고 급한 파일 하나만 먼저 커밋하기',
     '`/tmp/w` 에서 큰 기능을 만들던 중이라 `app.py` 와 `api.py` 의 수정을 **스테이징해 둔** 상태입니다. 그런데 운영에서 타임아웃이 짧다는 연락이 와서 `config/timeout.conf` 의 값을 이미 고쳐 두었습니다(아직 스테이징 안 함).\n\n'
     '`config/timeout.conf` 의 수정**만** 메시지 `타임아웃 늘림` 으로 먼저 커밋하세요. `app.py` 와 `api.py` 는 이번 커밋에 들어가면 안 되고, 커밋이 끝난 뒤에도 **지금처럼 스테이징된 채로** 남아 있어야 합니다.',
     '`git add` 로 담은 뒤 그냥 `git commit` 하면 이미 스테이징된 두 파일까지 같이 들어갑니다. `git commit` 은 명령 끝에 파일 경로를 받을 수 있습니다. 경로를 주면 무엇이 커밋되는지 `git commit -h` 의 `-o` 설명을 읽어 보세요.',
     "cd /tmp/w\ngit status --short                       # M  app.py, M  api.py (스테이징됨),  M config/timeout.conf\ngit commit -m '타임아웃 늘림' -- config/timeout.conf\ngit status --short                       # app.py, api.py 는 그대로 스테이징된 채 남는다\ngit show --stat HEAD\n\n# 커밋 명령에 경로를 주면 기본이 --only(-o) 다: 스테이징 상태와 상관없이 그 경로의 지금 내용만 커밋하고, 다른 스테이징은 건드리지 않는다\n# 같은 결과를 손으로 내려면: git restore --staged app.py api.py → add·commit → 다시 git add app.py api.py",
     INIT + r"""mkdir -p config
printf 'def main():\n    pass\n' > app.py; printf 'def route():\n    pass\n' > api.py; printf 'timeout=30\nretries=2\n' > config/timeout.conf
git add . && git commit -qm init
t=$(( 60 + $(od -An -N1 -tu1 /dev/urandom | tr -d ' ') ))
printf 'def main():\n    run_feature()\n' > app.py; printf 'def route():\n    return "v2"\n' > api.py
git add app.py api.py
printf 'timeout=%s\nretries=2\n' "$t" > config/timeout.conf
echo "$t" > /var/tmp/.s1410t
git ls-files -s app.py api.py > /var/tmp/.s1410i
""",
     [chk('커밋이 하나 늘었고 그 커밋에는 timeout.conf 만 들어갔다', '[ "$(' + G + ' rev-list --count HEAD)" = 2 ] && [ "$(' + G + ' log -1 --format=%s)" = "타임아웃 늘림" ] && [ "$(' + G + ' diff --name-only HEAD~1 HEAD)" = config/timeout.conf ]'),
      chk('커밋된 타임아웃 값이 고친 값이다', '[ "$(' + G + ' show HEAD:config/timeout.conf | head -n 1)" = "timeout=$(cat /var/tmp/.s1410t)" ]'),
      chk('app.py 와 api.py 는 처음처럼 스테이징된 채 남아 있다', '[ "$(' + G + ' ls-files -s app.py api.py)" = "$(cat /var/tmp/.s1410i)" ] && [ "$(' + G + ' diff --cached --name-only | tr "\\n" " ")" = "api.py app.py " ] && [ -z "$(' + G + ' diff --name-only)" ]')])

# 2
b.nt('여러 폴더에 흩어진 .sql 파일만 한 번에 담아 커밋하기',
     '`/tmp/w` 에서 여러 파일을 고치고 새로 만들었습니다(`git status` 로 확인). 그중 **확장자가 `.sql` 인 파일의 변경만**(수정한 것과 새로 만든 것 모두, 어느 폴더에 있든) 담아서 메시지 `SQL 정리` 로 커밋하세요. 나머지 파일(`app.py`, `README.md`, `notes.txt` 등)은 커밋하지 않고 지금 상태 그대로 둡니다.\n\n'
     '`.sql` 파일은 맨 위 폴더에도 있고 여러 하위 폴더에도 있습니다. 파일 이름을 하나씩 적지 말고 패턴 한 번으로 담아 보세요.',
     '`git add` 에 `*` 가 든 패턴을 줄 때, 따옴표가 없으면 그 패턴을 Git 보다 **누가 먼저** 해석하는지 생각해 보세요. 그쪽은 지금 폴더에 있는 이름만 압니다. Git 이 직접 해석하는 패턴은 참고 문서의 pathspec 을 보세요. 담은 뒤 `git status --short` 로 확인하세요.',
     "cd /tmp/w\ngit status --short\ngit add '*.sql'           # 따옴표: 셸이 펼치지 않고 Git 이 모든 폴더에서 .sql 을 찾는다\ngit status --short        # .sql 만 스테이징(A·M)되고 나머지는 그대로\ngit commit -m 'SQL 정리'\n\n# 따옴표 없이 git add *.sql 을 쓰면 셸이 맨 위 폴더의 schema.sql 하나로 바꿔 넘겨서 하위 폴더 파일은 빠진다\n# git add -- '*.sql' 이나 git add ':(glob)**/*.sql' 도 같은 결과다",
     INIT + r"""mkdir -p db/migrations db/seeds reports/2026 app
printf 'CREATE TABLE t (id INT);\n' > schema.sql
printf 'ALTER TABLE t ADD c INT;\n' > db/migrations/001_add_c.sql
printf 'print(1)\n' > app.py; printf '# 프로젝트\n' > README.md
git add . && git commit -qm init
r=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')
printf 'CREATE TABLE t (id INT, name VARCHAR(%s));\n' "$r" > schema.sql
printf 'ALTER TABLE t ADD c BIGINT;\n' > db/migrations/001_add_c.sql
printf 'INSERT INTO t VALUES (%s);\n' "$r" > db/seeds/users_$r.sql
printf 'SELECT count(*) FROM t;\n' > reports/2026/q$(( r % 4 + 1 )).sql
[ $(( r % 2 )) = 0 ] && printf 'CREATE INDEX i ON t(c);\n' > db/migrations/002_idx_$r.sql
printf 'print(2)\n' > app.py; printf '# 프로젝트\n설명 추가\n' >> README.md; printf 'memo %s\n' "$r" > notes.txt
printf 'q\n' > app/helper.py
git status --porcelain --untracked-files=all | awk '{print $2}' | grep '\.sql$' | LC_ALL=C sort > /var/tmp/.s1410s
git status --porcelain --untracked-files=all | grep -v '\.sql$' | LC_ALL=C sort > /var/tmp/.s1410o
""",
     [chk('커밋이 하나 늘었고 메시지가 맞다', '[ "$(' + G + ' rev-list --count HEAD)" = 2 ] && [ "$(' + G + ' log -1 --format=%s)" = "SQL 정리" ]'),
      chk('그 커밋에 모든 폴더의 .sql 변경이 빠짐없이, .sql 만 들어갔다', G + ' diff --name-only HEAD~1 HEAD | LC_ALL=C sort > /tmp/chk.got; [ -s /var/tmp/.s1410s ] && cmp -s /tmp/chk.got /var/tmp/.s1410s && [ -z "$(' + G + ' status --porcelain --untracked-files=all | grep "\\.sql$")" ]'),
      chk('나머지 파일은 커밋되지 않고 그대로다', '[ "$(' + G + ' status --porcelain --untracked-files=all | LC_ALL=C sort)" = "$(cat /var/tmp/.s1410o)" ]')])

# 3
b.nt('엉뚱한 커밋에 단 릴리스 태그 옮기기',
     '`/tmp/w` 의 `main` 에서 릴리스 태그를 달았는데, 버전을 올린 커밋이 아니라 **그 뒤에 만든 실험 커밋**에 달아 버렸습니다(아직 원격에 올리지 않았습니다). `git tag` 로 보면 태그가 둘 있는데, 잘못 단 것은 **버전이 더 높은 쪽**입니다.\n\n'
     '그 태그가 **`VERSION` 파일의 값을 그 버전으로 바꾼 커밋**(메시지가 `release:` 로 시작)을 가리키도록 옮기세요. 다른 태그와 브랜치, 지금 있는 위치는 건드리지 않습니다.',
     '`git log --oneline --decorate` 로 태그가 지금 어디 붙어 있는지와 버전을 올린 커밋을 찾으세요. 같은 이름의 태그가 이미 있으면 만들기가 거부됩니다. 지운 뒤 다시 만들거나, 기존 태그를 바꿔 다는 옵션을 쓰세요(`git tag -h`).',
     "cd /tmp/w\ngit tag                                  # 태그 이름 확인\ngit log --oneline --decorate             # 태그가 실험 커밋에 붙어 있다\nv=$(git tag --sort=-v:refname | head -n 1)\nc=$(git log --format=%h --grep='^release:' | head -n 1)\ngit tag -f \"$v\" \"$c\"                    # 같은 이름으로 다른 커밋에 다시 단다\ngit log --oneline --decorate\n\n# 지우고 다시 만들어도 된다: git tag -d 이름 → git tag 이름 커밋\n# 이미 push 한 태그라면 남이 받아 간 태그는 저절로 바뀌지 않으므로 함부로 옮기지 말고 새 버전을 내는 편이 안전하다",
     INIT + r"""n=$(( $(od -An -N1 -tu1 /dev/urandom | tr -d ' ') % 7 + 3 ))
old="1.$((n-1)).0"; new="1.$n.0"
printf '%s\n' "$old" > VERSION; printf 'a\n' > app.txt
git add . && git commit -qm init && git tag "v$old"
printf 'a\nb\n' > app.txt && git commit -qam 'feat: 검색 추가'
printf '%s\n' "$new" > VERSION && git commit -qam "release: $new 버전 표기"
git rev-parse HEAD > /var/tmp/.s1410r
k=$(( n % 2 + 1 )); i=0
while [ $i -lt $k ]; do i=$((i+1)); printf 'exp%s\n' $i >> app.txt; git commit -qam "wip: 다음 기능 실험 $i"; done
git tag "v$new"
echo "v$new" > /var/tmp/.s1410v
git rev-parse "v$old" main > /var/tmp/.s1410k
""",
     [chk('릴리스 태그가 버전을 올린 커밋을 가리킨다', 'v=$(cat /var/tmp/.s1410v); [ "$(' + G + ' rev-parse "$v^{commit}" 2>/dev/null)" = "$(cat /var/tmp/.s1410r)" ]'),
      chk('다른 태그와 main 은 그대로다', '[ "$(' + G + ' rev-parse "$(' + G + ' tag | grep -vx "$(cat /var/tmp/.s1410v)")" main 2>/dev/null)" = "$(cat /var/tmp/.s1410k)" ] && [ "$(' + G + ' tag | wc -l)" = 2 ]'),
      chk('지금 위치는 main 그대로다', '[ "$(' + G + ' symbolic-ref --short HEAD 2>/dev/null)" = main ] && [ -z "$(' + G + ' status --porcelain)" ]')])

# 4
b.nt('기여 규칙대로 Signed-off-by 꼬리말 달아 커밋하기',
     '`/tmp/w` 프로젝트의 `CONTRIBUTING.md` 에는 "모든 커밋 메시지 끝에 `Signed-off-by: 이름 <메일>` 꼬리말을 붙이고, 이름과 메일은 커밋한 사람과 같아야 한다" 는 규칙이 있습니다.\n\n'
     '고쳐 둔 `docs/guide.md` 를 메시지 `가이드 오타 수정` 으로 커밋하되, 이 규칙에 맞는 꼬리말을 붙이세요. 내 Git 이름·메일 설정은 바꾸지 않습니다.',
     '꼬리말을 손으로 적어도 되지만, 커밋 명령에는 내 설정에서 이름과 메일을 읽어 이 꼬리말을 자동으로 붙여 주는 짧은 옵션이 있습니다(`git commit -h` 에서 `signoff` 를 찾아보세요). 결과는 `git log -1` 로 확인하세요.',
     "cd /tmp/w\ngit config user.name; git config user.email   # 꼬리말에 들어갈 내 이름·메일\ngit add docs/guide.md\ngit commit -s -m '가이드 오타 수정'\ngit log -1\n\n# -s(--signoff) 는 user.name·user.email 로 'Signed-off-by: 이름 <메일>' 줄을 메시지 끝에 붙인다\n# 이 줄은 '이 변경을 기여할 권리가 있다'는 개발자의 확인(DCO)으로, 리눅스 커널 등 여러 오픈소스 프로젝트가 요구한다",
     r"""rm -f /root/.gitconfig
rm -rf /tmp/w /srv/lab /tmp/chk* /var/tmp/.s1410* && mkdir -p /srv/lab
set -- 'Kim Minji:minji.kim' 'Park Jun:jun.park' 'Lee Sora:sora.lee' 'Choi Hana:hana.choi'
i=$(( $(od -An -N1 -tu1 /dev/urandom | tr -d ' ') % 4 + 1 )); eval "p=\${$i}"
nm=${p%%:*}; em="${p#*:}$(od -An -N1 -tu1 /dev/urandom | tr -d ' ')@example.com"
git config --global user.name "$nm" && git config --global user.email "$em" && git config --global init.defaultBranch main
printf '%s|%s\n' "$nm" "$em" > /var/tmp/.s1410id
git init -q /tmp/w && cd /tmp/w && mkdir docs
printf '# 기여 규칙\n\n모든 커밋 메시지 끝에 Signed-off-by: 이름 <메일> 꼬리말을 붙이고, 이름과 메일은 커밋한 사람과 같아야 합니다.\n' > CONTRIBUTING.md
printf '설치 방볍\n' > docs/guide.md
git add . && git commit -qm init -s
printf '설치 방법\n' > docs/guide.md
""",
     [chk('커밋이 하나 늘었고 제목과 내용이 맞다', '[ "$(' + G + ' rev-list --count HEAD)" = 2 ] && [ "$(' + G + ' log -1 --format=%s)" = "가이드 오타 수정" ] && [ "$(' + G + ' show HEAD:docs/guide.md)" = "설치 방법" ] && [ -z "$(' + G + ' status --porcelain)" ]'),
      chk('메시지 끝에 내 이름·메일로 된 Signed-off-by 꼬리말이 있다', 'id=$(cat /var/tmp/.s1410id); [ "$(' + G + ' log -1 --format="%(trailers:key=Signed-off-by,valueonly)")" = "${id%%|*} <${id#*|}>" ]'),
      chk('커밋한 사람이 꼬리말과 같고 설정은 그대로다', '[ "$(' + G + ' log -1 --format="%cn|%ce")" = "$(cat /var/tmp/.s1410id)" ] && [ "$(git config --global user.name)|$(git config --global user.email)" = "$(cat /var/tmp/.s1410id)" ] && [ -z "$(' + G + ' config --local --get-regexp "^user\\.")" ]')])

# 5
b.nt('안에 .git 이 남아 있던 폴더를 내용째 기록하기',
     '`/tmp/w` 에 차트 라이브러리를 `git clone` 으로 받아 `vendor/chartlib` 에 두고 `git add .` 후 커밋했습니다. 그런데 동료가 저장소를 받아 보니 `vendor/chartlib` 가 **빈 폴더**였습니다. 받은 폴더 안에 라이브러리 자체의 `.git` 이 남아 있어서, 우리 저장소에는 파일 내용 대신 "다른 저장소의 커밋을 가리키는 항목" 하나만 기록됐기 때문입니다.\n\n'
     '라이브러리의 자체 이력은 필요 없습니다. 동료가 이미 받아 간 커밋은 고쳐 쓰지 말고, 그 위에 `vendor/chartlib` 의 **파일들이 우리 저장소에 보통 파일로 기록되는** 새 커밋을 하나 더하세요(서브모듈로 만드는 것이 아닙니다). 라이브러리 파일의 내용은 바꾸지 않습니다.',
     '`git ls-tree HEAD vendor/` 로 이 항목의 종류를 보세요. 보통 폴더(tree)가 아닙니다. 고치려면 두 가지를 다 정리해야 합니다: 인덱스에 기록된 링크 항목, 그리고 폴더 안에 남아 있는 라이브러리 자체 저장소.',
     "cd /tmp/w\ngit ls-tree HEAD vendor/                    # 160000 commit ... vendor/chartlib ← 내용이 아니라 링크\ngit rm --cached vendor/chartlib             # 추적 목록에서만 뺀다(파일은 그대로)\nrm -rf vendor/chartlib/.git                 # 라이브러리 자체 이력 제거\ngit add vendor/chartlib\ngit commit -m '차트 라이브러리를 파일로 기록'\ngit ls-tree -r HEAD vendor/ | head\n\n# git add 할 때 'adding embedded git repository' 경고가 바로 이 상황이다. 모드 160000 은 서브모듈과 같은 'gitlink' 항목으로, 커밋 해시만 담는다\n# 라이브러리를 이력째 따로 관리하고 싶다면 git submodule add 로 .gitmodules 와 함께 정식 서브모듈로 등록한다",
     INIT + r"""printf 'app\n' > main.txt && git add . && git commit -qm init
rm -rf /srv/lab/chartlib-src && git init -q /srv/lab/chartlib-src && cd /srv/lab/chartlib-src
r=$(od -An -N4 -tx4 /dev/urandom | tr -d ' ')
mkdir -p src themes; printf 'export const version = "%s";\n' "$r" > src/index.js; printf 'line\n' > src/line.js; printf 'dark-%s\n' "$r" > themes/dark.css; printf 'MIT\n' > LICENSE
git add . && git commit -qm 'chartlib release'
cd /tmp/w && mkdir -p vendor && git clone -q /srv/lab/chartlib-src vendor/chartlib
git add . 2>/dev/null && git commit -qm '차트 라이브러리 추가'
(cd vendor/chartlib && find . -path ./.git -prune -o -type f -print | sed 's|^\./||' | LC_ALL=C sort | while IFS= read -r f; do printf '%s %s\n' "$(git hash-object "$f")" "vendor/chartlib/$f"; done) > /var/tmp/.s1410f
rm -rf /srv/lab/chartlib-src
git rev-parse HEAD > /var/tmp/.s1410h
""",
     [chk('커밋에 라이브러리 파일이 보통 파일로 빠짐없이 들어 있다', G + ' ls-tree -r HEAD vendor/chartlib | awk "{print \\$1, \\$3, \\$4}" > /tmp/chk.got; sed "s/^/100644 /" /var/tmp/.s1410f > /tmp/chk.exp; [ -s /tmp/chk.exp ] && cmp -s /tmp/chk.got /tmp/chk.exp'),
      chk('커밋 어디에도 다른 저장소를 가리키는 항목(gitlink)이나 서브모듈 설정이 없다', '! ' + G + ' ls-tree -r HEAD | grep -q "^160000" && ! ' + G + ' cat-file -e HEAD:.gitmodules 2>/dev/null'),
      chk('이미 받아 간 커밋 위에 새 커밋을 더했고 폴더 안의 .git 은 없어졌다', '[ "$(' + G + ' rev-parse HEAD~1 2>/dev/null)" = "$(cat /var/tmp/.s1410h)" ] && [ ! -e /tmp/w/vendor/chartlib/.git ] && [ -z "$(' + G + ' status --porcelain)" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    3: '''cd /tmp/w

# 버전이 높은 태그가 실험 커밋(wip)에 붙어 있다. release: 로 시작하는 커밋의 해시를 찾는다
git log --oneline --decorate

''' + EX + '''# 같은 이름의 태그를 그 커밋에 다시 단다 (-f 는 이미 있는 태그를 옮긴다)
git tag -f v1.5.0 b039830
git log --oneline --decorate

# 지우고 다시 만들어도 된다: git tag -d 이름 → git tag 이름 커밋
# 이미 push 한 태그라면 남이 받아 간 태그는 저절로 바뀌지 않으므로 함부로 옮기지 말고 새 버전을 내는 편이 안전하다''',
})

if __name__ == '__main__':
    preview(b)
