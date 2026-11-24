import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 673: Git 기초(단원 12) 손연습 2 — 처음 쓰는 사람이 바로 만나는 "고르기·걸러 보기·이름 바꾸기" 도구.
# 비교한 기존 세트 (DB Git 터미널 전체 + 656 + 655/663/664 파일; 658~667·674~677 중 Git 은 없음):
#  - 52 init/config/첫 커밋/diff/일부만 커밋/log/.gitignore → 여기서는 init 의 기본 브랜치 이름 지정(-b)과 "추적 중인 것만 스테이징(add -u)"만 새로 다룸. 52 의 '일부만 골라서 커밋'은 파일을 이름으로 고르는 것이고, 이 세트의 add -u 는 새 파일은 빼고 수정·삭제만 모으는 것이라 다르다.
#  - 365 log 최근·작성자·파일별·blame·두 커밋 비교 → 날짜 범위(--since/--until), 메시지 검색(--grep), 출력 서식(--format), 두 커밋 사이 한 파일만 패치로 저장은 모두 365 에 없다.
#  - 56·368·495 stash(목록·pop·apply·-u) → 여기서는 경로를 정하고 메시지를 붙여 둘로 나눠 치우기(stash push -m -- 파일). 기존은 전부 한 덩어리로 치우기.
#  - 54·94·625 remote(-v, 주소 고치기, upstream 연결) → 원격 이름 바꾸기(remote rename)와 추적 브랜치가 따라오는지.
#  - 656(status -s, 제목+본문, amend, 지운 파일 복구, mv, 옛 값, 태그에서 브랜치, 앞뒤 개수)·96 check-ignore·373 clean 과 겹치지 않게 했다.
# 학습자는 root, 저장소는 /tmp/proj. 처음부터 git 이름·메일은 전역으로 설정해 둔다(init.defaultBranch 는 비워 둠).

G = 'git -C /tmp/proj'
ID = ("git config --global user.name tester && git config --global user.email tester@example.com; "
      "git config --global --unset init.defaultBranch; "
      "rm -rf /tmp/proj /tmp/remote.git /tmp/*.txt /tmp/*.patch /tmp/.chk /tmp/.got /tmp/.exp /tmp/.st; true\n")
INIT = ID + "git init -q -b main /tmp/proj && cd /tmp/proj\n"

b = SetBuilder(673, 'Git 기초 손연습 2: 처음 저장소 이름 정하기, 수정·삭제만 모아 담기, 날짜·메시지로 기록 거르기, 파일 하나의 차이 저장, 나눠 치우기, 원격 이름 바꾸기',
               '저장소를 만들고 기록하는 기본기를 익힌 다음에 바로 필요해지는 도구들을 직접 써 봅니다. 기본 브랜치 이름을 정해 저장소를 만들고, 새 파일은 두고 이미 추적하는 파일의 수정·삭제만 스테이징하고, 날짜 범위나 메시지 글자로 커밋을 걸러 내고, 출력 모양을 바꿔 한 줄 요약을 만들고, 두 시점 사이 파일 하나의 차이를 패치로 저장하고, 하던 일을 이름을 붙여 둘로 나눠 치우고, 연결한 원격의 이름을 바꿔 봅니다.',
               'linux', 'Git', 12, 415, '🌱',
               [{"title": "git init 문서", "url": "https://git-scm.com/docs/git-init"}, {"title": "git log 문서", "url": "https://git-scm.com/docs/git-log"},
                {"title": "git stash 문서", "url": "https://git-scm.com/docs/git-stash"}, {"title": "git remote 문서", "url": "https://git-scm.com/docs/git-remote"}], 3)

# 1
b.nt('기본 브랜치 이름을 정해 첫 저장소 만들기',
     '`/tmp/proj` 에 README.md 만 있고 아직 저장소가 아닙니다. 팀 규칙에 따라 기본 브랜치 이름을 **trunk** 로 하는 저장소로 만들고, README.md 를 첫 커밋으로 남기세요(메시지는 자유). 브랜치는 trunk 하나만 있어야 합니다.',
     '저장소를 만드는 명령에 첫 브랜치 이름을 정하는 옵션이 있습니다. 이미 만든 뒤에 브랜치 이름을 바꿔도 결과는 같습니다.',
     "cd /tmp/proj\ngit init -b trunk\ngit add README.md\ngit commit -m '처음 안내 문서'\ngit branch\n\n# git init 만 하면 이 환경에서는 master 가 만들어진다. 이미 만들었다면 git branch -m trunk 로 이름을 바꾼다",
     ID + "mkdir -p /tmp/proj && printf '# 안내\\n' > /tmp/proj/README.md\n",
     [chk('trunk 브랜치 하나뿐이다', '[ "$(' + G + ' branch --format=%\\(refname:short\\))" = trunk ]'),
      chk('README.md 가 커밋돼 있다', '[ "$(' + G + ' ls-tree -r --name-only HEAD)" = README.md ] && [ "$(' + G + ' rev-list --count HEAD)" = 1 ]'),
      chk('작업이 깔끔히 끝났다', '[ -z "$(' + G + ' status --porcelain)" ]')])
# 2
b.nt('이미 추적하는 파일의 수정·삭제만 스테이징',
     '`/tmp/proj` 에서 a.txt 를 고치고 old.txt 를 지웠으며, 새 파일 new.txt 도 만들어 두었습니다. **a.txt 의 수정과 old.txt 의 삭제만** 스테이징하세요. 새 파일 new.txt 는 아직 기록하지 않을 것이라 **스테이징하지 않습니다**. 커밋도 하지 않습니다.',
     '`git add .` 은 새 파일까지 모두 올립니다. 이미 기록 중인 파일의 변화만 모으는 옵션이 `git add` 에 있습니다(`git add --help`). 파일을 하나씩 지정해도 됩니다.',
     "cd /tmp/proj\ngit status --short\ngit add -u\ngit status --short\n\n# -u(--update)는 이미 추적 중인 파일의 수정과 삭제만 스테이징한다. 새 파일(??)은 그대로 남는다",
     INIT + "echo a1 > a.txt && echo b1 > b.txt && echo o1 > old.txt && git add . && git commit -qm '첫 기록'\necho a2 > a.txt && rm old.txt && echo n1 > new.txt\n",
     [chk('수정과 삭제가 스테이징됐다', '[ "$(' + G + ' diff --cached --name-status | tr \'\\t\' \' \')" = "$(printf \'M a.txt\\nD old.txt\')" ]'),
      chk('새 파일은 스테이징되지 않았다', '[ "$(' + G + ' ls-files --others --exclude-standard)" = new.txt ] && [ -f /tmp/proj/new.txt ]'),
      chk('커밋은 하지 않았다', '[ "$(' + G + ' rev-list --count HEAD)" = 1 ]')])
# 3
b.nt('10월에 한 커밋만 모아 보기',
     '`/tmp/proj` 의 기록 중에서 **2026년 10월(10월 1일부터 10월 31일까지)** 에 한 커밋만 골라, 한 줄 요약(짧은 해시 + 제목)을 `/tmp/oct.txt` 에 한 줄에 하나씩 저장하세요. 9월과 11월 커밋은 들어가면 안 됩니다.',
     '날짜로 거르는 옵션은 `--since`/`--until` 계열입니다(참고 문서). 기간의 시작과 끝을 각각 주고, 한 줄 요약 옵션과 같이 쓰면 됩니다.',
     "cd /tmp/proj\ngit log --format='%h %ad %s' --date=short   # 먼저 날짜를 보고\ngit log --since=2026-10-01 --until=2026-11-01 --oneline > /tmp/oct.txt\ncat /tmp/oct.txt\n\n# --since/--until 은 날짜가 그 범위 안인 커밋만 보여 준다. 'N weeks ago' 같은 말도 받는다",
     INIT + "c() { echo \"$1\" > f.txt; git add f.txt; GIT_AUTHOR_DATE=\"$2T10:00:00\" GIT_COMMITTER_DATE=\"$2T10:00:00\" git commit -qm \"$3\"; }\n"
     "c 1 2026-09-28 '초기 설정'\nc 2 2026-10-03 '로그인 화면 추가'\nc 3 2026-10-15 '로그인 오류 수정'\nc 4 2026-10-30 '문서 정리'\nc 5 2026-11-04 '릴리스 준비'\n",
     [chk('파일을 저장했다', '[ -s /tmp/oct.txt ]'),
      chk('10월 커밋만 들어 있다', 'for h in $(awk \'{print $1}\' /tmp/oct.txt); do ' + G + ' rev-parse -q --verify "$h^{commit}" || echo BAD; done | sort > /tmp/.got; '
            + G + ' log --since=2026-10-01 --until=2026-11-01 --format=%H | sort > /tmp/.exp; [ "$(wc -l < /tmp/.exp)" = 3 ] && cmp -s /tmp/.got /tmp/.exp')])
# 4
b.nt('메시지에 낱말이 들어간 커밋 찾기',
     '"타임아웃" 문제를 다룬 커밋이 어느 것인지 찾아야 합니다. **커밋 메시지에 "타임아웃" 이 들어 있는** 커밋의 해시를 한 줄에 하나씩 `/tmp/hits.txt` 에 저장하세요(짧은 해시도 됩니다). 코드 내용에만 timeout 이 나오는 커밋은 해당하지 않습니다.',
     '`git log` 에는 커밋 메시지의 낱말로 거르는 옵션이 있습니다(`git log --help` 에서 "grep" 을 찾아보세요). 해시만 뽑아도, 한 줄 요약(`--oneline`)을 저장해도 됩니다. 코드 내용에서 찾는 `-S` 와는 찾는 곳이 다릅니다.',
     "cd /tmp/proj\ngit log --oneline\ngit log --grep=타임아웃 --format=%h > /tmp/hits.txt\ncat /tmp/hits.txt\n\n# --grep 은 커밋 메시지, -S 는 바뀐 코드 안의 글자를 찾는다. 메시지에는 없고 코드에만 timeout 이 나오는 커밋은 --grep 에 걸리지 않는다",
     INIT + "echo 'a' > app.txt && git add . && git commit -qm '첫 기록'\n"
     "echo 'login' >> app.txt && git commit -qam '로그인: 타임아웃을 30초로 늘림'\n"
     "echo 'docs' >> app.txt && git commit -qam '문서: 설치 방법 정리'\n"
     "echo 'timeout=30' >> app.txt && git commit -qam '설정 값 정리'\n"
     "echo 'pay' >> app.txt && git commit -qam '결제: 타임아웃 때 한 번 더 시도'\n",
     [chk('파일을 저장했다', '[ -s /tmp/hits.txt ]'),
      chk('메시지에 낱말이 있는 커밋만 들어 있다', 'for h in $(awk \'{print $1}\' /tmp/hits.txt); do ' + G + ' rev-parse -q --verify "$h^{commit}" || echo BAD; done | sort > /tmp/.got; '
            + G + ' log --grep=타임아웃 --format=%H | sort > /tmp/.exp; [ "$(wc -l < /tmp/.exp)" = 2 ] && cmp -s /tmp/.got /tmp/.exp')])
# 5
b.nt('작성자와 제목만 뽑아 요약 만들기',
     '주간 보고에 붙일 요약이 필요합니다. `/tmp/proj` 의 모든 커밋을 **최신부터** 한 줄에 하나씩, `작성자이름: 제목` 모양(예: `kim: 첫 기록`)으로 `/tmp/who.txt` 에 저장하세요. 해시나 날짜는 넣지 않습니다.',
     '`git log` 는 한 커밋을 어떤 모양으로 보여 줄지 직접 정하는 옵션이 있습니다. 작성자 이름과 제목을 나타내는 자리 표시자가 따로 있습니다(참고 문서의 PRETTY FORMATS).',
     "cd /tmp/proj\ngit log --format='%an: %s' > /tmp/who.txt\ncat /tmp/who.txt\n\n# %an 은 작성자 이름, %s 는 제목이다. 앞뒤 글자는 그대로 출력된다. %h(짧은 해시), %ad(날짜) 같은 것도 있다",
     INIT + "echo a > f.txt && git add . && git -c user.name=kim commit -qm '첫 기록'\n"
     "echo b >> f.txt && git -c user.name=lee commit -qam '목록 화면 추가'\n"
     "echo c >> f.txt && git -c user.name=park commit -qam '오타 수정'\n"
     "echo d >> f.txt && git -c user.name=kim commit -qam '설명 보강'\n",
     [chk('파일을 저장했다', '[ -s /tmp/who.txt ]'),
      chk('모든 커밋이 최신부터 같은 모양이다', '[ "$(cat /tmp/who.txt)" = "$(' + G + ' log --format=\'%an: %s\')" ] && [ "$(grep -c "" /tmp/who.txt)" -ge 4 ]')])
# 6
b.nt('두 시점 사이 파일 하나의 차이를 패치로 저장',
     '`/tmp/proj` 에는 태그 v1, v3 가 있고 그 뒤로도 커밋이 더 있습니다. **v1 과 v3 사이에서 config.txt 가 바뀐 부분만** `/tmp/config.patch` 에 저장하세요. app.txt 의 변화는 들어가면 안 됩니다.\n\n채점은 v1 시점의 config.txt 에 이 패치를 적용해 v3 시점의 config.txt 와 같아지는지 봅니다.',
     '`git diff` 는 두 커밋(태그도 됩니다)을 주면 그 둘의 차이를 보여 주고, `--` 뒤에 파일을 적으면 그 파일만 봅니다. 출력을 파일로 보내면 패치가 됩니다.',
     "cd /tmp/proj\ngit tag\ngit diff v1 v3 -- config.txt > /tmp/config.patch\ncat /tmp/config.patch\n\n# 두 시점을 주면 순서대로 '앞 → 뒤' 차이다. 순서를 바꾸면 반대(되돌리는) 패치가 된다. HEAD 는 v3 뒤에도 커밋이 있어 v3 와 다르다",
     INIT + "w() { printf \"$1\" > config.txt; echo \"$2\" > app.txt; git add .; git commit -qm \"$3\"; }\n"
     "w 'port=80\\nmode=dev\\n' app1 '처음'; git tag v1\n"
     "w 'port=8080\\nmode=dev\\n' app2 '포트 변경'\n"
     "w 'port=8080\\nmode=prod\\n' app3 '운영 모드'; git tag v3\n"
     "w 'port=9090\\nmode=prod\\n' app4 '포트 또 변경'\n",
     [chk('패치 파일이 있다', '[ -s /tmp/config.patch ]'),
      chk('config.txt 의 변화만 들어 있다', '[ "$(grep -c \'^diff --git\' /tmp/config.patch)" = 1 ] && grep -q \'^diff --git a/config.txt b/config.txt\' /tmp/config.patch'),
      chk('v1 에 적용하면 v3 가 된다', 'rm -rf /tmp/.chk; mkdir /tmp/.chk && ' + G + ' show v1:config.txt > /tmp/.chk/config.txt && (cd /tmp/.chk && git apply /tmp/config.patch >/dev/null 2>&1) && [ "$(cat /tmp/.chk/config.txt)" = "$(' + G + ' show v3:config.txt)" ]')])
# 7
b.nt('하던 일을 이름 붙여 둘로 나눠 치우기',
     'stash 는 하던 작업을 잠시 치워 두는 보관함입니다.\n\n`/tmp/proj` 에서 a.txt(로그인 화면)와 b.txt(결제 화면)를 둘 다 고치던 중, 급한 일이 생겼습니다. 두 작업을 **따로** stash 에 치우세요. a.txt 의 변경은 메시지 **로그인 화면 작업**, b.txt 의 변경은 메시지 **결제 화면 작업** 으로 각각 하나씩 총 두 개가 되어야 하고, 작업 폴더는 깨끗해져야 합니다.',
     '`git stash` 에는 메시지를 붙이는 옵션이 있고, 맨 뒤에 `--` 와 파일 이름을 적으면 그 파일의 변경만 치웁니다(`git stash --help`). 두 번 나눠서 하면 됩니다.',
     "cd /tmp/proj\ngit status --short\ngit stash push -m '로그인 화면 작업' -- a.txt\ngit stash push -m '결제 화면 작업' -- b.txt\ngit stash list\n\n# 경로를 주면 그 파일의 변경만 치워진다. -m 의 메시지는 git stash list 에 그대로 보여서 나중에 어느 것인지 알아보기 쉽다",
     INIT + "echo a1 > a.txt && echo b1 > b.txt && git add . && git commit -qm '첫 기록'\necho a2 > a.txt && echo b2 > b.txt\n",
     [chk('작업 폴더가 깨끗하다', '[ -z "$(' + G + ' status --porcelain)" ]'),
      chk('stash 가 두 개다', '[ "$(' + G + ' stash list | wc -l)" = 2 ]'),
      chk('메시지와 파일이 짝 맞다', ': > /tmp/.st; for i in 0 1; do m=$(' + G + ' log -1 --format=%s "stash@{$i}" 2>/dev/null); f=$(' + G + ' stash show --name-only "stash@{$i}" 2>/dev/null | tr \'\\n\' \',\'); echo "$m|$f" >> /tmp/.st; done; '
            'grep -q "로그인 화면 작업|a.txt,$" /tmp/.st && grep -q "결제 화면 작업|b.txt,$" /tmp/.st')])
# 8
b.nt('원격 이름 바꾸기',
     '원격은 서버 쪽 저장소에 붙인 별명입니다.\n\n`/tmp/proj` 의 원격은 `origin` 이라는 이름으로 연결돼 있고 main 이 origin/main 을 따라갑니다. 이 원격의 이름을 **upstream** 으로 바꾸세요. 주소는 그대로여야 하고, main 이 따라가는 대상도 **upstream/main** 으로 이어져 있어야 합니다.',
     '원격을 지우고 다시 만들면 따라가는 연결이 끊깁니다. 이름만 바꾸는 하위 명령이 `git remote` 에 있습니다(`git remote --help`).',
     "cd /tmp/proj\ngit remote -v\ngit remote rename origin upstream\ngit remote -v\ngit rev-parse --abbrev-ref main@{upstream}\n\n# rename 은 원격 이름뿐 아니라 origin/main 같은 추적 참조와 브랜치의 따라가기 설정도 함께 바꾼다. remove 후 add 로 하면 따라가기가 끊긴다",
     ID + "git init -q --bare -b main /tmp/remote.git && git init -q -b main /tmp/proj && cd /tmp/proj && echo hi > README.md && git add . && git commit -qm '첫 기록' && git remote add origin /tmp/remote.git && git push -q -u origin main 2>/dev/null\n",
     [chk('원격 이름이 upstream 하나뿐이다', '[ "$(' + G + ' remote)" = upstream ]'),
      chk('주소는 그대로다', '[ "$(' + G + ' remote get-url upstream)" = /tmp/remote.git ]'),
      chk('main 이 upstream/main 을 따라간다', '[ "$(' + G + ' rev-parse --abbrev-ref main@{upstream} 2>/dev/null)" = upstream/main ]')])
# 9
b.choice('원격 이름을 바꾸면', '`git remote rename origin upstream` 을 실행하면 브랜치 main 이 따라가던 `origin/main` 은 어떻게 될까요?', '8번 실습에서 `main@{upstream}` 이 가리키는 곳이 어디로 바뀌었는지 떠올려 보세요.',
         ['upstream/main 으로 따라가는 연결이 함께 바뀐다', '연결이 끊겨 다시 지정해야 한다', 'origin/main 이 그대로 남고 upstream 은 따로 생긴다', '원격 저장소의 브랜치 이름이 바뀐다'], 0,
         '`git remote rename` 은 설정 파일의 원격 이름만이 아니라 `origin/main` 같은 원격 추적 참조와 브랜치의 따라가기 설정도 새 이름으로 옮깁니다. 원격 서버의 저장소나 브랜치는 건드리지 않습니다. `remove` 로 지우고 `add` 로 새로 만들면 이 연결이 끊겨 `git branch -u` 로 다시 지정해야 합니다.')
# 10
b.fill('이름 붙여 치운 stash 중 지정하기', 'stash 가 두 개 쌓였고 가장 **먼저** 치운 것(목록에서 두 번째)을 작업 폴더로 되살리되 목록에는 남기려 합니다. 빈칸을 채우세요.', '`git stash list` 는 최근 것이 맨 위이고, 번호는 0 부터 셉니다.',
       'git stash apply {0}', ['stash@{1}', 'stash@{2}', 'stash@1', 'HEAD@{1}', 'stash{1}'], [0],
       'stash 는 `stash@{번호}` 로 가리키고, 가장 최근 것이 0 번입니다. 두 번째로 최근(먼저 치운) 것은 `stash@{1}` 입니다. `apply` 는 되살리고 목록에 남기며, `pop` 은 되살린 뒤 목록에서 지웁니다. `HEAD@{1}` 은 reflog 의 이전 HEAD 를 뜻하는 전혀 다른 표기입니다.')
# 11
b.order('저장소를 만들고 첫 기록 남기는 순서', '아직 저장소가 아닌 폴더에서 README.md 를 만들어 첫 커밋을 남기는 순서입니다. 저장소를 만드는 일부터 시작하고, 커밋 직전에 무엇이 올라가 있는지 확인합니다. 올바른 순서로 놓으세요.', '저장소가 먼저 있어야 하고, 확인은 커밋하기 바로 전에 합니다.',
        ['git add README.md 로 스테이징한다', 'git commit -m "첫 기록" 으로 커밋한다', 'git init 으로 저장소를 만든다', 'git status 로 올라간 파일을 확인한다', 'echo "# 안내" > README.md 로 파일을 만든다'], [2, 4, 0, 3, 1],
        '저장소를 만든 뒤(init) 파일을 만들고(echo), 스테이징하고(add), 커밋 직전에 올라간 것을 확인한(status) 다음 커밋합니다. 파일을 먼저 만들어 두고 init 을 해도 되지만, 이 순서에서는 init 이 가장 먼저입니다. status 로 확인하면 의도하지 않은 파일이 기록되는 실수를 줄일 수 있습니다.')

if __name__ == '__main__':
    preview(b)
