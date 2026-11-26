import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 736: Git 기초 손연습 5 — 메시지를 파일에서 읽어 커밋, 공백 실수 점검 뒤 커밋, 어느 폴더에서든 저장소 최상위 찾기,
# 작성자와 공동 작업자를 나눠 기록, 새 파일까지 한 패치로, 무시된 파일만 묶기, 옮겨 가지 않고 브랜치만 만들어 표시, 두 태그 사이 변경량 합계.
# 비교한 기존 터미널 세트(Git 전체): 52(config·init·add/commit·diff·부분 커밋·log·.gitignore), 53, 54, 56, 94~96, 365, 368, 373, 476·477, 486, 491, 495, 504,
#  625~628, 635, 640, 655, 656, 663, 664, 673, 674, 684~686, 696, 697, 704, 705, 715, 716, 721, 726, 731 (같은 단원 짝 656·673·696·716 은 전부 읽음).
#  퀴즈까지 대조: 200(--stat/--numstat/--shortstat 옵션 퀴즈), 323(공백 문제 확인 순서 퀴즈), 326(저장소 최상위·현재 브랜치 빈칸), 322(add -N 퀴즈), 196(빈 커밋·작성/커밋 날짜),
#  716(커밋 날짜·commit.template 퀴즈), 697(꼬리말 읽기 터미널) 와 겹치지 않게 했다. 퀴즈(choice/fill/order)는 위 퀴즈들과 다른 질문만 썼다.
# 새로운 점(터미널 기준):
#  1) 따옴표·백틱·$ 가 섞인 여러 줄 메시지를 -m 이 아니라 파일에서 그대로 읽어 커밋(commit -F)(656 은 -m 두 번, 716 은 메시지 틀 설정, 터미널에 -F 없음)
#  2) 커밋 전에 git diff --check 로 줄 끝 공백·space-before-tab·파일 끝 빈 줄을 찾아 고치고 커밋(323 은 순서 퀴즈뿐, 705 는 병합 충돌의 공백)
#  3) 어느 하위 폴더에서 실행해도 저장소 최상위에 BUILD_INFO 를 쓰는 스크립트(rev-parse --show-toplevel, --show-current)(716:1 은 하위 폴더에서 add, 326 은 빈칸 퀴즈뿐)
#  4) --author 로 작성자를 동료로, 커밋한 사람은 나 그대로, Co-authored-by 꼬리말까지(495·626 은 이미 만든 커밋의 작성자 고치기, 697 은 꼬리말 읽기)
#  5) add -N 으로 새 파일도 git diff 에 보이게 해서 한 패치 파일로 만들기(322 는 퀴즈뿐, 697:3 은 저장소 밖 --no-index, 486 은 format-patch)
#  6) 무시 규칙에 걸려 디스크에만 있는 파일(중첩 .gitignore·info/exclude 포함, 추적 중인 예외 제외)만 tar 로 묶기(96 은 한 파일의 규칙 찾기, 696:2 는 무시 안 되는 새 파일, 655 는 규칙 넣기)
#  7) 옮겨 가지 않고 과거 커밋에 브랜치만 만들어 표시(고치던 파일이 있어 switch -c 는 막힘)(53 은 항상 HEAD 에서 만들고 이동, 656 은 태그에서 따서 이동)
#  8) 두 태그 사이 늘어난·줄어든 줄 합계를 한 줄로(중간 커밋의 오락가락과 변경 없을 때의 0 을 함정으로)(365 는 파일 이름만, 626 은 한 줄 numstat 비교, 200 은 옵션 퀴즈)
# 샌드박스 linux. 작업 저장소는 /tmp/w.

G = 'git -C /tmp/w'
INIT = """rm -f /root/.gitconfig
git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main
rm -rf /tmp/w /srv/lab /tmp/chk* /tmp/*.txt /var/tmp/.s736* && mkdir -p /srv/lab
git init -q /tmp/w && cd /tmp/w
"""

b = SetBuilder(736, 'Git 기초 손연습 5: 파일에서 읽은 메시지로 커밋, 공백 실수 점검, 어디서든 최상위 찾기, 동료와 공동 작성, 새 파일까지 패치로, 무시된 파일 챙기기, 브랜치 표시, 변경량 합계',
               '기초 명령에 익숙해진 뒤 일상에서 마주치는 작은 상황을 하나씩 해 봅니다. 따옴표가 섞인 긴 메시지를 파일에서 읽어 커밋하기, 커밋 전에 공백 실수를 찾아 고치기, 어느 폴더에서 실행해도 저장소 맨 위를 찾는 스크립트 만들기, 동료를 작성자와 공동 작업자로 기록하기, 새 파일까지 한 패치로 묶기, Git 이 무시하는 파일만 골라 백업하기, 옮겨 가지 않고 옛 지점에 이름표 달기, 두 태그 사이에 늘어난 줄 수 세기까지 천천히 따라 해 봅니다.',
               'linux', 'Git', 12, 90, '🧰',
               [{"title": "git commit 문서", "url": "https://git-scm.com/docs/git-commit"}, {"title": "git diff 문서", "url": "https://git-scm.com/docs/git-diff"}, {"title": "git ls-files 문서", "url": "https://git-scm.com/docs/git-ls-files"}, {"title": "git rev-parse 문서", "url": "https://git-scm.com/docs/git-rev-parse"}], 736)

# 1
b.nt('여러 줄 메시지를 파일에서 읽어 그대로 커밋하기',
     '`/tmp/w` 의 `notes.txt` 를 고쳤습니다. 커밋 메시지는 이미 `/srv/lab/msg.txt` 에 제목·빈 줄·본문으로 써 두었는데, 따옴표와 백틱과 `$` 가 섞여 있어 명령줄에 붙여 넣기 곤란합니다. 변경을 커밋하되 **메시지는 그 파일의 내용 그대로** 쓰세요. 메시지 파일은 고치지 않습니다.',
     '커밋 명령에는 메시지를 파일에서 읽어 오는 옵션이 있습니다. `git commit -h` 로 옵션 목록을 훑어보세요. 변경을 먼저 스테이징하는 것도 잊지 마세요.',
     "cd /tmp/w\ncat /srv/lab/msg.txt\ngit add notes.txt\ngit commit -F /srv/lab/msg.txt\ngit log -1\n\n# -F 파일 : 파일의 내용을 메시지로 쓴다(-F - 는 표준 입력). 셸이 따옴표·백틱·$ 를 해석할 일이 없어 -m 보다 안전하다\n# 편집기를 거치지 않으므로 # 로 시작하는 줄도 지워지지 않고 그대로 남는다",
     INIT + r"""printf 'v1\n' > notes.txt && git add . && git commit -qm init
printf 'v1\nretry.max=3\n' > notes.txt
t=$(date +%s%N | tail -c 7)
cat > /srv/lab/msg.txt <<'EOF'
재시도 설정 정리 (티켓 @@T@@)

- "재시도 3회" 고정값을 설정 retry.max 로 뺌 ($HOME 은 건드리지 않음)
- `retry.sh` 의 대기 시간을 줄임

#4821 에서 보고된 증상에 대응
EOF
sed -i "s/@@T@@/$t/" /srv/lab/msg.txt
md5sum /srv/lab/msg.txt > /var/tmp/.s736m
""",
     [chk('커밋이 하나 늘었고 고친 내용이 들어갔다', '[ "$(' + G + ' rev-list --count HEAD)" = 2 ] && [ "$(' + G + ' show HEAD:notes.txt | tail -n 1)" = retry.max=3 ] && [ -z "$(' + G + ' status --porcelain)" ]'),
      chk('메시지가 파일 내용과 똑같다', G + ' log -1 --format=%B | git stripspace > /tmp/chk.got; git stripspace < /srv/lab/msg.txt > /tmp/chk.exp; [ -s /tmp/chk.exp ] && cmp -s /tmp/chk.got /tmp/chk.exp'),
      chk('메시지 파일은 그대로다', 'md5sum -c --status /var/tmp/.s736m')])
# 2
b.nt('커밋 전에 공백 실수를 찾아 고치기',
     '`/tmp/w` 에서 `app.conf`, `notes.md`, `run.sh` 를 고쳤습니다. 커밋하기 전에 Git 의 점검 기능으로 줄 끝 공백 같은 **공백 실수가 섞여 들어가지 않았는지** 확인해, 찾은 실수를 모두 고친 뒤 메시지 `설정 정리` 로 커밋하세요. 글자 내용은 바꾸지 말고, 이번에 건드리지 않은 파일은 손대지 않습니다(`legacy.txt` 의 오래된 공백은 이번 일과 무관합니다).',
     '`git diff` 에는 새로 추가한 줄의 공백 실수를 알려 주는 옵션이 있습니다. 경고가 나온 파일과 줄 번호를 보고 고친 다음, 같은 점검을 다시 해서 조용한지 확인하세요.',
     "cd /tmp/w\ngit diff --check                # 파일:줄 번호와 이유가 나온다\nsed -i 's/[ \\t]*$//' app.conf     # 줄 끝 공백 제거\nsed -i -e :a -e '/^\\n*$/{$d;N;ba' -e '}' notes.md   # 파일 끝의 빈 줄 제거\nsed -i 's/^ *\\t/\\t/' run.sh        # 탭 앞의 공백 제거\ngit diff --check                # 아무것도 안 나오면 통과(종료 코드 0)\ngit commit -am '설정 정리'\n\n# --check 는 이번에 추가한 줄만 본다. 그래서 legacy.txt 의 옛 공백은 나오지 않고, 손대지 않아도 된다",
     INIT + r"""printf 'host=a\n' > app.conf; printf '# 안내\n' > notes.md; printf 'echo start\n' > run.sh
printf 'old line  \nok\n' > legacy.txt
git add . && git commit -qm init
printf 'host=a\nport=80  \ntimeout=5 \n' > app.conf
printf '# 안내\n\n사용법을 적습니다.\n\n\n' > notes.md
printf 'echo start\nif true; then\n  \techo hi\nfi\n' > run.sh
mkdir -p /var/tmp/.s736o && cp app.conf notes.md run.sh /var/tmp/.s736o/
""",
     [chk('커밋이 하나 늘었고 메시지가 맞다', '[ "$(' + G + ' rev-list --count HEAD)" = 2 ] && [ "$(' + G + ' log -1 --format=%s)" = "설정 정리" ] && [ -z "$(' + G + ' status --porcelain)" ]'),
      chk('커밋한 변경에 공백 경고가 하나도 없다', '[ -z "$(' + G + ' ls-files | grep gitattributes)" ] && [ ! -e /tmp/w/.git/info/attributes ] && ' + G + ' -c core.whitespace=blank-at-eol,space-before-tab,blank-at-eof diff --check HEAD~1 HEAD >/dev/null 2>&1'),
      chk('글자 내용은 그대로다', 'ok=1; for f in app.conf notes.md run.sh; do ' + G + ' show HEAD:$f | tr -d " \\t" | grep -v "^$" > /tmp/chk.a; tr -d " \\t" < /var/tmp/.s736o/$f | grep -v "^$" > /tmp/chk.b; cmp -s /tmp/chk.a /tmp/chk.b || ok=0; done; [ $ok = 1 ]'),
      chk('건드리지 않은 파일은 그대로다', G + ' diff --quiet HEAD~1 HEAD -- legacy.txt && [ "$(' + G + ' show HEAD:legacy.txt | head -n 1)" = "old line  " ]')])
# 3
b.nt('어느 폴더에서 실행해도 저장소 맨 위에 빌드 정보 쓰기',
     '`/srv/lab/stamp.sh` 를 만드세요. `bash /srv/lab/stamp.sh` 를 **Git 저장소 안의 어느 폴더에서 실행해도**, 그 저장소의 최상위 폴더에 `BUILD_INFO` 파일을 만들고(이미 있으면 덮어씀) 안에 한 줄 `branch=현재브랜치 commit=해시앞7자리` 를 씁니다(예: `branch=dev commit=1a2b3c4`). 저장소 밖에서 실행하면 오류 메시지를 표준 오류로 내고 0 이 아닌 종료 코드로 끝나며, 어디에도 파일을 만들지 않습니다. 시험용 저장소는 `/tmp/w` 입니다(`src/deep` 같은 하위 폴더가 있습니다).',
     '저장소 최상위 경로와 현재 브랜치 이름을 Git 에게 직접 물어볼 수 있습니다. `git rev-parse` 의 옵션 이름 중에 `toplevel` 이 들어간 것이 있습니다(참고 문서의 git rev-parse 링크 확인). 브랜치 이름은 `git branch -h` 를 훑어보세요. 경로에 공백이 있어도 되도록 따옴표를 쓰세요.',
     "cat > /srv/lab/stamp.sh <<'EOF'\ntop=$(git rev-parse --show-toplevel) || { echo '저장소 안이 아닙니다' >&2; exit 1; }\nprintf 'branch=%s commit=%s\\n' \"$(git branch --show-current)\" \"$(git rev-parse --short=7 HEAD)\" > \"$top/BUILD_INFO\"\nEOF\ncd /tmp/w/src/deep && bash /srv/lab/stamp.sh\ncat /tmp/w/BUILD_INFO\n\n# rev-parse --show-toplevel 은 어느 하위 폴더에서 물어도 같은 최상위 경로를 준다. 저장소 밖이면 fatal 오류와 함께 실패하니 그 종료 코드를 그대로 이용한다",
     INIT + r"""mkdir -p src/deep docs; printf 'x\n' > src/deep/a.txt; printf 'x\n' > docs/g.md
git add . && git commit -qm first
git switch -q -c release/2.1
printf 'y\n' >> docs/g.md && git commit -qam second
""",
     [chk('깊은 하위 폴더에서 실행해도 최상위에 한 줄을 쓴다', 'rm -f /tmp/w/BUILD_INFO /tmp/w/src/deep/BUILD_INFO; printf "old\\nold2\\n" > /tmp/w/BUILD_INFO; (cd /tmp/w/src/deep && bash /srv/lab/stamp.sh >/dev/null 2>&1); r=$?; printf "branch=release/2.1 commit=%s\\n" "$(' + G + ' rev-parse HEAD | cut -c1-7)" > /tmp/chk.exp; cmp -s /tmp/chk.exp /tmp/w/BUILD_INFO; c=$?; e=0; [ -e /tmp/w/src/deep/BUILD_INFO ] && e=1; rm -f /tmp/w/BUILD_INFO /tmp/w/src/deep/BUILD_INFO; [ $r = 0 ] && [ $c = 0 ] && [ $e = 0 ]'),
      chk('다른 저장소(경로에 공백)와 다른 브랜치에서도 맞다', 'rm -rf "/tmp/chk my repo"; git init -q "/tmp/chk my repo"; cd "/tmp/chk my repo"; mkdir -p a/b; printf 1 > a/b/f; git add .; git commit -qm c; git switch -q -c fix/ab-9; printf 2 >> a/b/f; git commit -qam d; (cd a/b && bash /srv/lab/stamp.sh >/dev/null 2>&1); r=$?; printf "branch=fix/ab-9 commit=%s\\n" "$(git rev-parse HEAD | cut -c1-7)" > /tmp/chk.exp; cmp -s /tmp/chk.exp "/tmp/chk my repo/BUILD_INFO"; c=$?; e=0; [ -e "/tmp/chk my repo/a/b/BUILD_INFO" ] && e=1; cd /tmp; rm -rf "/tmp/chk my repo"; [ $r = 0 ] && [ $c = 0 ] && [ $e = 0 ]'),
      chk('저장소 밖에서는 실패하고 파일을 만들지 않는다', 'rm -rf /tmp/chk.out; mkdir -p /tmp/chk.out; (cd /tmp/chk.out && bash /srv/lab/stamp.sh >/dev/null 2>/tmp/chk.err); r=$?; m=0; [ -s /tmp/chk.err ] && m=1; f=0; for p in /tmp/chk.out/BUILD_INFO /tmp/BUILD_INFO /BUILD_INFO; do [ -e $p ] && f=1; done; rm -f /tmp/BUILD_INFO /BUILD_INFO; rm -rf /tmp/chk.out; [ $r != 0 ] && [ $m = 1 ] && [ $f = 0 ]')])
# 4
b.nt('동료가 쓴 작업을 작성자와 공동 작업자를 나눠 기록하기',
     '`/tmp/w` 의 `plan.txt` 를 고쳤습니다. 이 작업은 동료 `Su Jin <sujin@example.com>` 이 쓴 내용이고, `Min Ho <minho@example.com>` 이 함께 도왔습니다. 변경을 커밋 메시지 `일정표 초안` 으로 기록하되, **작성자(Author)는 Su Jin**, **커밋한 사람(Committer)은 지금 내 설정 그대로**(내 설정은 바꾸지 않습니다), Min Ho 는 메시지 맨 끝 꼬리말 `Co-authored-by: 이름 <메일>` 로 남기세요.',
     '커밋을 만들 때 작성자만 따로 정하는 옵션이 있습니다(`git commit -h`). 꼬리말은 제목·본문과 빈 줄로 떨어진 마지막 덩어리여야 Git 이 꼬리말로 알아봅니다.',
     "cd /tmp/w\ngit add plan.txt\ngit commit --author='Su Jin <sujin@example.com>' -m '일정표 초안' -m 'Co-authored-by: Min Ho <minho@example.com>'\ngit log -1 --format=fuller\n\n# --author 는 작성자만 바꾼다. 커밋한 사람은 내 user.name/user.email 이다. -m 을 두 번 주면 사이에 빈 줄이 들어가 둘째 -m 이 꼬리말 덩어리가 된다\n# git commit --trailer 'Co-authored-by: ...' 로도 같은 모양이 된다(git 2.32 이상). 호스팅 서비스는 이 꼬리말로 공동 작성자를 표시한다",
     INIT + r"""printf 'day1\n' > plan.txt && git add . && git commit -qm init
printf 'day1\nday2\n' > plan.txt
""",
     [chk('커밋이 하나 늘었고 제목이 맞으며 변경이 들어갔다', '[ "$(' + G + ' rev-list --count HEAD)" = 2 ] && [ "$(' + G + ' log -1 --format=%s)" = "일정표 초안" ] && [ "$(' + G + ' show HEAD:plan.txt | tail -n 1)" = day2 ] && [ -z "$(' + G + ' status --porcelain)" ]'),
      chk('작성자가 Su Jin 이다', '[ "$(' + G + ' log -1 --format="%an|%ae")" = "Su Jin|sujin@example.com" ]'),
      chk('커밋한 사람은 내 설정 그대로다', '[ "$(' + G + ' log -1 --format="%cn|%ce")" = "tester|tester@example.com" ] && [ "$(git config --global user.name)" = tester ] && [ -z "$(' + G + ' config --local user.name)" ]'),
      chk('Min Ho 가 공동 작업자 꼬리말로 들어 있다', '[ "$(' + G + ' log -1 --format="%(trailers:key=Co-authored-by,valueonly)")" = "Min Ho <minho@example.com>" ]')])
# 5
b.nt('새 파일까지 한 패치 파일로 모으기',
     '동료에게 코드 리뷰를 부탁하려고 이번 변경을 `/srv/lab/review.patch` 하나로 보내려 합니다. `/tmp/w` 에서 고친 `deploy.sh` 와 새로 만든 `docs/changelog.md` 가 **둘 다** 들어 있어야 하고, 깨끗한 저장소(HEAD) 위에 `git apply` 하면 지금 작업 폴더와 똑같아져야(무시되는 파일 제외) 합니다. 아직 커밋하지 않으며, 작업이 끝난 뒤 새 파일의 **내용이 스테이징된 채** 남아 있으면 안 됩니다. 작업 폴더의 파일은 그대로 둡니다.',
     '`git diff` 는 Git 이 아직 모르는 새 파일은 보여 주지 않습니다. 그 파일을 "곧 추가할 것"으로만 알려 두는 방법이 있습니다(`git add -h`). 어떤 방법이든 끝난 뒤 스테이징 상태를 확인하세요.',
     "cd /tmp/w\ngit status --short                      # ?? docs/changelog.md 는 diff 에 안 나온다\ngit add -N docs/changelog.md             # 내용 없이 '추가할 예정'으로만 표시\ngit diff > /srv/lab/review.patch\ngit status --short                      #  A docs/changelog.md (내용은 스테이징 안 됨)\n\n# 대안: git add -A 뒤 git diff --cached > 패치 를 만들고 git restore --staged . 로 스테이징을 풀어도 같은 패치다\n# -N 으로 표시해 둔 파일은 나중에 git add 하면 그때 내용이 올라간다",
     INIT + r"""printf '*.tmp\n' > .gitignore
printf '#!/bin/sh\necho deploy\n' > deploy.sh; mkdir docs; printf 'intro\n' > docs/intro.md
git add . && git commit -qm init
printf '#!/bin/sh\necho deploy\necho verify\n' > deploy.sh
printf '# 변경 내역\n- 검증 단계 추가\n' > docs/changelog.md
printf 'scratch\n' > scratch.tmp
""",
     [chk('패치를 깨끗한 HEAD 위에 적용하면 작업 폴더와 똑같아진다', 'rm -rf /tmp/chk.c; mkdir -p /tmp/chk.c; ' + G + ' archive HEAD | tar -x -C /tmp/chk.c; [ -s /srv/lab/review.patch ] && (cd /tmp/chk.c && git apply /srv/lab/review.patch >/dev/null 2>&1) && diff -r -x .git -x scratch.tmp /tmp/chk.c /tmp/w >/dev/null 2>&1'),
      chk('새 파일의 내용이 스테이징된 채 남지 않았다', G + ' diff --cached --quiet && s=$(' + G + ' ls-files -s docs/changelog.md | cut -d" " -f2) && { [ -z "$s" ] || [ "$s" = e69de29bb2d1d6434b8b29ae775ad8c2e48c5391 ]; }'),
      chk('작업 폴더 파일과 이력은 그대로다', '[ "$(' + G + ' rev-list --count HEAD)" = 1 ] && [ "$(tail -n 1 /tmp/w/deploy.sh)" = "echo verify" ] && [ "$(sed -n 2p /tmp/w/docs/changelog.md)" = "- 검증 단계 추가" ]')])
# 6
b.nt('Git 이 무시하는 파일만 골라 묶기',
     '노트북을 바꾸기 전에, `/tmp/w` 프로젝트에서 **무시 규칙 때문에 저장소에 기록되지 않고 디스크에만 있는 파일**을 `/srv/lab/ignored.tar` 로 묶어 두려고 합니다. 무시 규칙은 여러 곳에 흩어져 있을 수 있습니다. 이미 저장소에 기록된 파일과 아직 기록하지 않은 평범한 새 파일은 넣지 않습니다. tar 안의 경로는 `/tmp/w` 기준 상대 경로(`폴더/파일` 꼴)이고, 이름에 공백이 든 파일도 온전해야 합니다. 폴더 항목은 있어도 없어도 됩니다. `/tmp/w` 의 파일은 건드리지 않습니다.',
     '`git ls-files` 에는 아직 추적하지 않는 파일을 고르는 옵션과 그중 무시되는 것만 고르는 옵션, 그리고 무시 규칙을 어디까지 읽을지 정하는 옵션이 있습니다(`git ls-files -h`). 이름을 널 문자로 구분하면 공백이 든 이름도 안전합니다.',
     "cd /tmp/w\ngit ls-files -o -i --exclude-standard     # 무시되는 파일 목록 확인\ngit ls-files -z -o -i --exclude-standard | tar --null -T - -cf /srv/lab/ignored.tar\ntar tf /srv/lab/ignored.tar\n\n# -o 는 추적하지 않는 것, -i 는 무시 규칙에 걸린 것, --exclude-standard 는 .gitignore(중첩 포함)·.git/info/exclude·전역 무시 파일을 모두 쓴다\n# 이미 추적 중인 파일(config/prod.env)은 규칙에 걸려도 -o 목록에 나오지 않는다",
     INIT + r"""mkdir -p svc config
printf '*.env\nbuild/\n.cache/\n*.log\n' > .gitignore
printf 'local-*.json\n' > svc/.gitignore
printf '.idea/\n' >> .git/info/exclude
printf 'run\n' > app.sh; printf 'main\n' > svc/main.sh; printf 'prod\n' > config/prod.env
git add . && git add -f config/prod.env && git commit -qm init
t=$(date +%s%N | tail -c 7)
mkdir -p 'build/sub dir' .cache .idea logs
printf 'dev-%s\n' "$t" > dev.env; printf 'bin-%s\n' "$t" > build/out.bin; printf 'x-%s\n' "$t" > 'build/sub dir/x.txt'
printf 'i-%s\n' "$t" > .cache/idx; printf 'j-%s\n' "$t" > svc/local-db.json; printf 'w-%s\n' "$t" > .idea/ws.xml; printf 'l-%s\n' "$t" > logs/app.log
printf 'todo\n' > TODO.md; printf 'ok\n' > svc/other.json
""",
     [chk('tar 에 무시되는 파일만, 빠짐없이 들어 있다', 'tar tf /srv/lab/ignored.tar 2>/dev/null | sed "s|^\\./||" | grep -v "/$" | LC_ALL=C sort > /tmp/chk.got; ' + G + ' ls-files -o -i --exclude-standard | LC_ALL=C sort > /tmp/chk.exp; [ "$(wc -l < /tmp/chk.exp)" = 7 ] && cmp -s /tmp/chk.got /tmp/chk.exp'),
      chk('묶인 파일의 내용이 온전하다', 'rm -rf /tmp/chk.x; mkdir -p /tmp/chk.x; tar xf /srv/lab/ignored.tar -C /tmp/chk.x 2>/dev/null; ' + G + ' ls-files -o -i --exclude-standard > /tmp/chk.exp; ok=1; while IFS= read -r f; do cmp -s "/tmp/w/$f" "/tmp/chk.x/$f" || ok=0; done < /tmp/chk.exp; rm -rf /tmp/chk.x; [ $ok = 1 ]'),
      chk('프로젝트 폴더는 그대로다', '[ "$(' + G + ' status --porcelain | LC_ALL=C sort | tr "\\n" " ")" = "?? TODO.md ?? svc/other.json " ] && [ -f /tmp/w/dev.env ] && [ -f "/tmp/w/build/sub dir/x.txt" ] && [ "$(' + G + ' rev-list --count HEAD)" = 1 ]')])
# 7
b.nt('옮겨 가지 않고 옛 지점에 이름표 달기',
     '`/tmp/w` 의 `main` 에서 리팩터링을 하던 중입니다. `draft.txt` 를 고치는 중이라 아직 커밋하지 않았습니다. 이력에서 "리팩터링을 시작한 커밋" **바로 앞** 상태를 나중에 돌아볼 수 있도록 `before-refactor` 라는 브랜치로 표시해 두세요. 지금 있는 `main` 에서 움직이지 말고, 고치던 `draft.txt` 도 그대로 둡니다. 다른 브랜치는 만들지 않습니다.',
     '브랜치는 만들기만 하고 그 위로 옮겨 가지 않을 수도 있고, 어느 커밋에서 만들지 정해 줄 수도 있습니다(`git branch -h`). 기준이 될 커밋은 `git log --oneline` 으로 찾으세요.',
     "cd /tmp/w\ngit log --oneline                 # '구조 변경 시작' 바로 아래 커밋을 찾는다\ngit branch before-refactor HEAD~3 # 만들기만 하고 이동하지 않는다 (해시를 써도 된다)\ngit branch\n\n# git switch -c before-refactor HEAD~3 은 고치던 draft.txt 가 그 시점의 파일과 달라 '덮어써진다'며 막힌다\n# git branch 이름 시작점 은 이동 없이 이름표만 만든다. 작업 폴더와 스테이징은 건드리지 않는다",
     INIT + r"""printf 'v1\n' > draft.txt; git add . && git commit -qm 'init'
printf 'doc\n' > USAGE.md; git add . && git commit -qm 'docs: 사용법'
printf 'v3 login\n' > draft.txt; git commit -qam 'feat: 로그인 화면'
printf 'v4\n' > draft.txt; git commit -qam 'refactor: 구조 변경 시작'
printf 'v5\n' > draft.txt; git commit -qam 'refactor: 모듈 분리'
printf 'v6\n' > draft.txt; git commit -qam 'refactor: 이름 정리'
printf 'v6 + 메모\n' > draft.txt
md5sum draft.txt > /var/tmp/.s736d
""",
     [chk('before-refactor 가 리팩터링 시작 커밋의 바로 앞을 가리킨다', 'c=$(' + G + ' log --format=%H --grep="구조 변경 시작" | head -n 1); [ -n "$c" ] && [ "$(' + G + ' rev-parse "before-refactor^{commit}" 2>/dev/null)" = "$(' + G + ' rev-parse "$c^")" ]'),
      chk('main 에 그대로 있고 커밋도 그대로다', '[ "$(' + G + ' symbolic-ref --short HEAD 2>/dev/null)" = main ] && [ "$(' + G + ' rev-list --count main)" = 6 ] && [ "$(' + G + ' log -1 --format=%s main)" = "refactor: 이름 정리" ]'),
      chk('고치던 파일이 그대로 남아 있다', '(cd /tmp/w && md5sum -c --status /var/tmp/.s736d) && [ "$(' + G + ' status --porcelain)" = " M draft.txt" ] && [ -z "$(' + G + ' stash list)" ]'),
      chk('브랜치는 하나만 새로 생겼다', '[ "$(' + G + ' for-each-ref --format="%(refname:short)" refs/heads | LC_ALL=C sort | tr "\\n" " ")" = "before-refactor main " ]')])
# 8
b.nt('두 태그 사이에 늘어난 줄과 줄어든 줄 세기',
     '릴리스 노트에 "이번 버전에서 몇 줄이 늘고 몇 줄이 줄었나"를 적으려 합니다. `/srv/lab/churn.sh` 를 만드세요. `bash /srv/lab/churn.sh 저장소경로 시작태그 끝태그` 로 실행하면 두 태그 **사이에 최종적으로** 늘어난 줄 수와 줄어든 줄 수를 `added=숫자 deleted=숫자` 한 줄로 출력합니다. 이진 파일은 줄 수에 넣지 않습니다. 연습용 저장소는 `/tmp/w` 이고 태그는 `v1.0`, `v1.1` 입니다. 두 태그 사이 중간 커밋에서 늘렸다가 도로 줄인 줄도 있습니다. 바뀐 것이 없으면(같은 태그 둘) `added=0 deleted=0` 이 나와야 합니다.',
     '`git diff` 에는 파일별로 늘고 줄어든 줄 수를 숫자로 뽑아 주는 옵션이 있습니다(`git diff -h`). 이진 파일은 숫자 대신 다른 표시가 나옵니다. 합계는 awk 로 낼 수 있습니다. 저장소 경로는 `git -C` 로 넘기세요.',
     "cat > /srv/lab/churn.sh <<'EOF'\ngit -C \"$1\" diff --numstat \"$2\" \"$3\" | awk '$1 != \"-\" { a += $1; d += $2 } END { printf \"added=%d deleted=%d\\n\", a, d }'\nEOF\nbash /srv/lab/churn.sh /tmp/w v1.0 v1.1\n\n# numstat 은 '늘어난줄<TAB>줄어든줄<TAB>파일' 이고 이진 파일은 '-<TAB>-' 로 나와 건너뛴다. 두 태그를 직접 비교(diff)하므로 중간에 늘렸다 줄인 줄은 상쇄된다\n# 커밋마다 합산(log --numstat)하면 그 줄들이 중복으로 세어진다. END 에서 printf %d 를 쓰면 변경이 없어도 0 으로 나온다",
     INIT + r"""seq 1 10 | sed 's/^/l/' > a.txt; seq 1 4 | sed 's/^/b/' > b.txt; seq 1 6 | sed 's/^/c/' > c.txt; printf '\000\001\002A\n' > logo.bin
git add . && git commit -qm 'v1.0 준비' && git tag v1.0
seq 1 20 | sed 's/^/w/' >> c.txt; git commit -qam 'wip'
seq 1 6 | sed 's/^/c/' > c.txt
sed -i '3s/.*/changed3/;4s/.*/changed4/' a.txt; seq 1 3 | sed 's/^/n/' >> a.txt
git rm -q b.txt; seq 1 7 | sed 's/^/d/' > d.txt; printf '\003\004\005B\n' > logo.bin
git add . && git commit -qm 'v1.1 정리' && git tag v1.1
seq 1 50 | sed 's/^/e/' > e.txt; git add . && git commit -qm '다음 작업'
""",
     [chk('연습용 저장소에서 합계를 맞게 낸다', 'bash /srv/lab/churn.sh /tmp/w v1.0 v1.1 > /tmp/chk.o 2>/dev/null; [ "$(cat /tmp/chk.o)" = "added=12 deleted=6" ]'),
      chk('다른 저장소(늘기만 / 줄기만)에서도 맞다', 'rm -rf /tmp/chk.p /tmp/chk.q; git init -q /tmp/chk.p; cd /tmp/chk.p; seq 1 5 > x.txt; printf "\\000a\\n" > i.bin; git add .; git commit -qm a; git tag s1; seq 6 8 >> x.txt; printf "\\000b\\n" > i.bin; git commit -qam b; git tag s2; cd /tmp; git init -q /tmp/chk.q; cd /tmp/chk.q; seq 1 8 > y.txt; git add .; git commit -qm a; git tag t1; seq 1 3 > y.txt; git commit -qam b; git tag t2; cd /tmp; bash /srv/lab/churn.sh /tmp/chk.p s1 s2 > /tmp/chk.o1 2>/dev/null; bash /srv/lab/churn.sh /tmp/chk.q t1 t2 > /tmp/chk.o2 2>/dev/null; rm -rf /tmp/chk.p /tmp/chk.q; [ "$(cat /tmp/chk.o1)" = "added=3 deleted=0" ] && [ "$(cat /tmp/chk.o2)" = "added=0 deleted=5" ]'),
      chk('같은 태그끼리는 0 줄이다', 'bash /srv/lab/churn.sh /tmp/w v1.1 v1.1 > /tmp/chk.o 2>/dev/null; [ "$(cat /tmp/chk.o)" = "added=0 deleted=0" ]')])
# 9
b.choice('커밋 메시지 파일 속 # 로 시작하는 줄', '메시지 파일에 `#4821 에서 보고된 증상` 처럼 `#` 로 시작하는 줄이 있습니다. `git commit -F 그파일` 로 커밋하면 이 줄은 어떻게 될까요?', '편집기를 열어 메시지를 쓸 때와 파일에서 읽어 올 때를 나눠 생각해 보세요.',
         ['메시지에 그대로 남아서 저장된다', '주석 줄이라 저장할 때 지워진다', '# 줄이 있으면 커밋이 거부된다', '맨 앞 제목 줄로 옮겨 저장된다'], 0,
         '`-F` 는 편집기를 거치지 않으므로 파일 내용이 그대로 메시지가 됩니다(앞뒤 빈 줄과 줄 끝 공백만 정리됩니다). `#` 줄을 주석으로 보고 지우는 것은 편집기로 메시지를 쓸 때의 기본 동작입니다. `#4821` 같은 이슈 번호를 본문에 남기고 싶으면 `-F` 나 `-m` 을 쓰면 됩니다.')
# 10
b.fill('꼬리말만 뽑아 보기', '`Co-authored-by: 이름 <메일>` 같은 꼬리말 줄만 뽑아서 출력하도록 `git log` 서식 자리표시자를 채우세요.', '제목·본문이 아니라 메시지 맨 끝 덩어리를 가리키는 이름입니다.',
       "git log -1 --format='%({0})'", ['trailers', 'body', 'subject', 'notes', 'footnotes'], [0],
       "`%(trailers)` 는 메시지 끝의 `키: 값` 꼬리말 덩어리만 출력합니다. `%(body)` 는 제목 아래의 본문 전체를, `%(subject)` 는 제목 한 줄을 출력하고 `%(notes)` 는 `git notes` 의 메모를 출력합니다. `%(footer)` 라는 자리표시자는 없습니다.")
# 11
b.order('무시된 파일을 새 PC 로 옮기는 순서', '옛 PC 의 프로젝트에서 Git 이 무시하는 파일(`.env`, 빌드 설정 등)을 새 PC 로 옮깁니다. 새 PC 에는 저장소를 이미 복제해 둔 상태입니다. 올바른 순서로 놓으세요.', '앞 단계의 결과물이 다음 단계의 재료가 됩니다.',
        ['새 PC 의 저장소 폴더에서 tar 를 풀어 파일을 제자리에 놓는다', '옛 PC 에서 git ls-files 로 무시되는 파일 목록을 뽑는다', '만들어 둔 tar 파일을 새 PC 로 옮긴다', '새 PC 에서 git status 를 열어 풀어 놓은 파일이 변경으로 잡히지 않는지 본다', '그 목록대로 파일을 tar 로 묶는다'], [1, 4, 2, 0, 3],
        '목록을 뽑아야(`ls-files -o -i --exclude-standard`) 그 목록으로 tar 를 만들 수 있고, tar 가 있어야 새 PC 로 옮길 수 있으며, 옮긴 뒤에야 저장소 폴더에 풀 수 있습니다. 푼 파일은 무시 규칙에 걸려 있으므로 `git status` 에 변경으로 나타나지 않는 것이 정상입니다.')

if __name__ == '__main__':
    preview(b)
