import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 685: Git 기록 파고들기 손연습 — -G 만 잡는 커밋, 함수 하나의 이력(-L), blame -w / -C, --first-parent, 지난 시점의 git grep, --word-diff, 지워진 파일 되살리기.
# 비교한 기존 세트(Git 터미널): 52(log 기본), 56(restore·revert·reflog), 95('문자열이 처음 들어온 커밋'=-S), 365(log 한 줄·--author·파일 이력·--follow·diff·blame),
#   373(bisect run·log -S), 491(grep -n·shortlog -sn·describe·diff --name-status), 640(reset·revert), 656(지운 파일만 되살리기=작업 폴더에서 지운 것·값을 바꾼 커밋 show),
#   663·664·673(--since/--until·--grep·--format·두 태그 사이 한 파일 diff)·674. 형제 파일 set640~677 의 Git 제목도 대조했다.
# 새로운 점: 1 -S 로는 안 잡히고 -G 로만 잡히는 커밋(373/95 는 -S 만) / 2 log -L :함수:파일(terminal 에는 없음, 퀴즈 176/180/192/322/327 은 개념만) / 3 blame -w 로 재정렬 커밋 건너뛰기(365 는 기본 blame) /
#   4 blame -C 로 파일 사이 옮긴 줄의 원작자(없음) / 5 --first-parent 본줄기 요약(없음) / 6 지난 태그 시점의 git grep 리비전 인자(491 은 현재 작업 폴더만) /
#   7 diff --word-diff(365 는 일반 diff) / 8 --diff-filter=D 로 지워진 커밋을 찾아 그 앞 버전을 되살림(656 은 HEAD 에 있는 파일을 지운 경우).
# 샌드박스 linux. 저장소는 /tmp/proj. 체크는 git -C /tmp/proj 로 본다.

G = 'git -C /tmp/proj'
PRE = """git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main
rm -rf /tmp/proj /tmp/*.txt
git init -q /tmp/proj && cd /tmp/proj
ca() { git add -A && GIT_AUTHOR_NAME="$1" GIT_AUTHOR_EMAIL="$1@example.com" git commit -q -m "$2"; }
"""

b = SetBuilder(685, 'Git 기록 파고들기 손연습: -G, 함수 하나의 이력(-L), blame -w·-C, --first-parent, 지난 시점 grep, --word-diff, 지워진 파일 되살리기',
               '기록은 보는 방법에 따라 훨씬 많은 것을 알려 줍니다. 문자열 개수는 그대로인데 줄이 바뀐 커밋 찾기, 함수 하나만의 이력 보기, 들여쓰기 정리나 파일 이동에 가려진 진짜 작성자 찾기, 병합을 본줄기로만 요약하기, 예전 태그 시점에서 글자 찾기, 단어 단위로 달라진 곳 보기, 이미 지워진 파일을 찾아 되살리기를 직접 해 봅니다.',
               'linux', 'Git', 42, 447, '🔎',
               [{"title": "git log 문서", "url": "https://git-scm.com/docs/git-log"}, {"title": "git blame 문서", "url": "https://git-scm.com/docs/git-blame"}, {"title": "git grep 문서", "url": "https://git-scm.com/docs/git-grep"}, {"title": "git diff 문서", "url": "https://git-scm.com/docs/git-diff"}], 5)

# 1
b.nt('문자열 개수는 그대로인데 줄이 바뀐 커밋',
     '`/tmp/proj` 의 app.conf 에는 `retries` 줄이 있습니다. `git log -S retries` 는 이 낱말이 **생기거나 사라진(개수가 변한)** 커밋만 보여 줍니다. 낱말은 그대로 두고 **줄의 값만 바꾼** 커밋은 -S 에 안 잡힙니다.\n\n`retries` 가 들어간 줄이 바뀐 커밋 중 **-S 로는 안 잡히고, 줄의 변경을 보는 방식으로만 잡히는 커밋**의 제목을 `/tmp/gonly.txt` 에 한 줄로 저장하세요.',
     '-S 는 낱말 개수의 변화를, 다른 옵션은 정규식에 맞는 줄이 더해지거나 빠진 것을 봅니다. 두 방식의 결과를 나란히 비교해 보세요.',
     "cd /tmp/proj\ngit log -S retries --format=%s     # 개수가 변한 커밋\ngit log -G retries --format=%s     # 그 낱말이 든 줄이 바뀐 커밋\ngit log -G retries --format=%s > /tmp/g.txt\ngit log -S retries --format=%s > /tmp/s.txt\ngrep -vxFf /tmp/s.txt /tmp/g.txt > /tmp/gonly.txt\ncat /tmp/gonly.txt\n\n# -S: 문자열 등장 횟수가 달라진 커밋 / -G: 정규식에 맞는 줄이 추가·삭제된 커밋",
     PRE + """printf 'timeout=30\\nretries=3\\n' > app.conf && ca ops '설정 파일 추가'
printf '# 안내\\n' > README && ca ops '문서 추가'
printf 'timeout=60\\nretries=3\\n' > app.conf && ca ops '타임아웃 늘림'
printf 'timeout=60\\nretries=5\\n' > app.conf && ca ops '재시도 횟수 조정'
printf 'timeout=60\\n# retries: 실패하면 다시 시도하는 횟수\\nretries=5\\n' > app.conf && ca ops 'retries 설명 주석 추가'
""",
     [chk('내용을 저장했다', '[ -s /tmp/gonly.txt ]'),
      chk('-S 에 안 잡히는 그 커밋 하나만 골랐다', '[ "$(cat /tmp/gonly.txt)" = "재시도 횟수 조정" ]')])
# 2
b.nt('함수 하나의 이력만 보기',
     '`/tmp/proj/tool.sh` 에는 함수 `backup`, `cleanup`, `report` 가 있고 여러 커밋이 파일 곳곳을 고쳤습니다. **`backup` 함수 본문을 바꾼 커밋**의 제목만 모아 `/tmp/backup-history.txt` 에 한 줄에 하나씩 저장하세요. 함수를 처음 만든 커밋도 포함합니다. (파일 전체의 이력이 아니라 함수 하나의 이력입니다.)',
     '`git log` 에는 파일의 줄 범위나 함수 하나를 지정해서 그 부분의 변경만 추적하는 옵션이 있습니다(참고 문서). 제목만 뽑으려면 diff 출력을 끄고 형식을 정하세요.',
     "cd /tmp/proj\ngit log -L :backup:tool.sh -s --format=%s > /tmp/backup-history.txt\ncat /tmp/backup-history.txt\n\n# -L :함수이름:파일 은 그 함수 범위 안의 변경만 따라간다. -s 로 diff 출력을 끄면 제목만 남는다. -L 시작,끝:파일 로 줄 번호 범위도 줄 수 있다",
     PRE + """cat > tool.sh <<'EOF'
backup() {
  tar czf "$1.tgz" "$1"
}

cleanup() {
  rm -f /tmp/old
}

report() {
  echo done
}
EOF
ca ops '도구 스크립트 만들기'
perl -0pi -e 's|rm -f /tmp/old|rm -f /tmp/old /tmp/old.log|' tool.sh && ca ops 'cleanup 에 로그 삭제 추가'
perl -0pi -e 's|tar czf|tar czf --exclude=.git|' tool.sh && ca ops 'backup 제외 옵션 추가'
perl -0pi -e 's|echo done|echo finished|' tool.sh && ca ops 'report 문구 변경'
perl -0pi -e 's|  tar czf|  test -e "\\$1" \\|\\| return 1\\n  tar czf|' tool.sh && ca ops 'backup 대상 검사 추가'
perl -0pi -e 's|/tmp/old.log|/tmp/old.log /tmp/old.tmp|' tool.sh && ca ops 'cleanup 임시 파일도 삭제'
""",
     [chk('내용을 저장했다', '[ -s /tmp/backup-history.txt ]'),
      chk('backup 을 바꾼 커밋 세 개만 있다', '[ "$(sort /tmp/backup-history.txt)" = "$(printf \'backup 대상 검사 추가\\nbackup 제외 옵션 추가\\n도구 스크립트 만들기\\n\' | sort)" ]')])
# 3
b.nt('들여쓰기 정리에 가려진 진짜 작성자',
     '`/tmp/proj/backup.conf` 의 `retention_days=7` 줄을 **처음 쓴 사람**의 이름을 `/tmp/author.txt` 에 저장하세요(이름만 한 줄). 그냥 blame 을 하면 전체 들여쓰기를 한 칸씩 밀어 정리한 커밋이 나옵니다. 그 정리는 건너뛰고 봐야 합니다.',
     'blame 에는 공백만 달라진 줄은 같은 줄로 보고 원래 쓴 커밋을 찾아 주는 옵션이 있습니다. 이름만 뽑으려면 `--porcelain` 출력의 `author` 줄을 보면 됩니다.',
     "cd /tmp/proj\ngit blame backup.conf                 # retention_days 줄이 정리 커밋으로 보인다\ngit blame -w backup.conf              # 공백 변경을 무시 → 원래 작성자\ngit blame -w --porcelain -L '/retention_days/,+1' backup.conf | sed -n 's/^author //p' > /tmp/author.txt\ncat /tmp/author.txt\n\n# -w 는 공백만 다른 줄을 같은 줄로 본다(들여쓰기 정리 커밋을 건너뛴다)",
     PRE + """printf 'backup_dir=/srv/backup\\nretention_days=7\\ninterval=5\\n' > backup.conf && ca Alice '백업 설정 만들기'
printf 'backup_dir=/srv/backup\\nretention_days=7\\ninterval=10\\n' > backup.conf && ca Bob '주기 조정'
perl -pi -e 's/^/  /' backup.conf && ca Formatter '들여쓰기 정리'
printf '  compress=yes\\n' >> backup.conf && ca Carol '압축 옵션 추가'
""",
     [chk('이름을 저장했다', '[ -s /tmp/author.txt ]'),
      chk('줄을 처음 쓴 사람이다', '[ "$(tr -d "[:space:]" < /tmp/author.txt)" = Alice ]')])
# 4
b.nt('다른 파일로 옮겨진 줄의 원래 작성자',
     '`/tmp/proj/lib.sh` 의 `max_conn=20` 줄은 어떤 커밋에서 old.sh 에 있던 함수를 **통째로 옮겨 온** 것입니다. 이 줄을 **원래 처음 쓴 사람**의 이름을 `/tmp/origin.txt` 에 저장하세요(이름만 한 줄).',
     'blame 은 기본으로 "그 파일에서 줄이 생긴 커밋"을 보여 줍니다. 같은 커밋에서 다른 파일로부터 옮겨졌거나 복사된 줄을 따라가게 하는 옵션이 있습니다(참고 문서). 줄 범위를 좁히지 말고 파일 전체에 써 보세요.',
     "cd /tmp/proj\ngit blame lib.sh                       # 옮긴 사람으로 보인다\ngit blame -C lib.sh                    # 같은 커밋에서 다른 파일에서 옮겨 온 줄을 따라간다\ngit blame -C lib.sh | grep max_conn | sed 's/^[^(]*(\\([^ ]*\\) .*/\\1/' > /tmp/origin.txt\ncat /tmp/origin.txt\n\n# 줄 범위(-L)로 좁히면 복사 탐지가 약해지니 파일 전체에 -C 를 쓴다. -C 를 두세 번 겹치면 다른 커밋·새로 만든 파일에서의 복사까지 더 넓게 찾는다",
     PRE + """cat > old.sh <<'EOF'
echo start
pool_setup() {
  max_conn=20
  idle_timeout=300
  retry_backoff=exponential
  log_connections=enabled
}
EOF
ca Alice '연결 풀 설정 함수'
perl -pi -e 's/echo start/echo begin/' old.sh && ca Bob '시작 문구 변경'
perl -0ne 'print $1 if /(pool_setup\\(\\) \\{.*?\\n\\}\\n)/s' old.sh > lib.sh
perl -0pi -e 's/pool_setup\\(\\) \\{.*?\\n\\}\\n//s' old.sh && ca Dana '함수를 lib.sh 로 옮기기'
""",
     [chk('이름을 저장했다', '[ -s /tmp/origin.txt ]'),
      chk('옮긴 사람이 아니라 처음 쓴 사람이다', '[ "$(tr -d "[:space:]" < /tmp/origin.txt)" = Alice ]')])
# 5
b.nt('병합을 본줄기로만 요약하기',
     '`/tmp/proj` 의 main 에는 기능 브랜치 두 개가 병합됐습니다. 릴리스 노트용으로, **main 의 본줄기에 놓인 커밋**의 제목만(브랜치 안에서 만든 커밋은 빼고) 최신이 위로 오게 `/tmp/mainline.txt` 에 한 줄에 하나씩 저장하세요. 병합 커밋과 main 에 직접 한 커밋은 들어가야 합니다.',
     '병합 커밋은 부모가 둘입니다. log 에는 병합을 만났을 때 어느 쪽 부모만 따라갈지 정하는 옵션이 있습니다.',
     "cd /tmp/proj\ngit log --format=%s                    # 브랜치 안의 커밋까지 다 나온다\ngit log --first-parent --format=%s > /tmp/mainline.txt\ncat /tmp/mainline.txt\n\n# --first-parent: 병합 커밋에서 첫 번째 부모(= main 쪽)만 따라간다. --merges 는 병합 커밋만 보여 주고, main 에 직접 한 커밋은 빠진다",
     PRE + """printf 'a\\n' > a.txt && ca ops '프로젝트 시작'
printf 'b\\n' > b.txt && ca ops 'main: 설정 추가'
git switch -q -c feat-login && printf 'l1\\n' > login.txt && ca dev '로그인 화면'
printf 'l2\\n' >> login.txt && ca dev '로그인 검증 추가'
git switch -q main && git merge -q --no-ff -m 'Merge feat-login' feat-login
printf 'doc\\n' > doc.txt && ca ops 'main: 문서 수정'
git switch -q -c feat-search && printf 's1\\n' > search.txt && ca dev '검색 화면'
printf 's2\\n' >> search.txt && ca dev '검색 결과 정렬'
git switch -q main && git merge -q --no-ff -m 'Merge feat-search' feat-search
""",
     [chk('내용을 저장했다', '[ -s /tmp/mainline.txt ]'),
      chk('본줄기 커밋만 최신 순으로 있다', '[ "$(cat /tmp/mainline.txt)" = "$(' + G + ' log --first-parent --format=%s)" ] && [ "$(wc -l < /tmp/mainline.txt)" = 5 ]')])
# 6
b.nt('예전 릴리스 시점에서 글자 찾기',
     '`/tmp/proj` 의 태그 `v1.0` 시점에는 `LEGACY_API` 를 쓰는 파일이 여럿 있었습니다. 지금은 일부만 남았고, 새로 그 이름을 쓰기 시작한 파일도 있습니다. **v1.0 시점**에 `LEGACY_API` 가 들어 있던 파일 경로만 `/tmp/legacy.txt` 에 한 줄에 하나씩 저장하세요. (작업 폴더를 v1.0 으로 옮기지 않고 해 보세요.)',
     'git grep 은 기본으로 작업 폴더를 찾지만, 커밋이나 태그 이름을 주면 그 시점의 내용을 찾습니다. 파일 이름만 나오게 하는 옵션도 있습니다. 출력에 붙는 접두어는 신경 쓰지 않아도 됩니다.',
     "cd /tmp/proj\ngit grep -l LEGACY_API            # 지금 상태 (답이 아님)\ngit grep -l LEGACY_API v1.0 > /tmp/legacy.txt\nsed 's/^v1.0://' /tmp/legacy.txt\ngit status --short    # 작업 폴더는 그대로\n\n# 태그 이름을 주면 \"v1.0:경로\" 형태로 나온다. 체크아웃 없이 과거 시점의 내용을 검색할 수 있다",
     PRE + """mkdir src lib docs
printf 'call LEGACY_API start\\n' > src/a.sh
printf 'call LEGACY_API sync\\necho ok\\n' > lib/b.sh
printf 'LEGACY_API 는 곧 없어진다\\n' > docs/notes.txt
printf 'echo plain\\n' > src/c.sh
ca ops '첫 릴리스 준비' && git tag v1.0
printf 'call NEW_API start\\n' > src/a.sh && ca dev 'a.sh 새 API 로 교체'
printf 'echo plain\\ncall LEGACY_API late\\n' > src/c.sh && ca dev 'c.sh 에서 급히 사용'
""",
     [chk('내용을 저장했다', '[ -s /tmp/legacy.txt ]'),
      chk('v1.0 시점의 파일이다', '[ "$(sed "s/^[^:]*://" /tmp/legacy.txt | sort)" = "$(printf \'docs/notes.txt\\nlib/b.sh\\nsrc/a.sh\\n\')" ]'),
      chk('작업 폴더는 그대로다', '[ "$(' + G + ' rev-parse --abbrev-ref HEAD)" = main ] && [ -z "$(' + G + ' status --porcelain)" ]')])
# 7
b.nt('바뀐 단어만 콕 집어 보기',
     '`/tmp/proj` 의 notice.txt 는 긴 한 줄짜리 공지입니다. 태그 `v1.0` 과 `v1.1` 사이에 이 파일에서 **단어 몇 개만** 바뀌었는데, 일반 diff 는 줄 전체를 지웠다 더했다고 보여 줍니다. **단어 단위로** 바뀐 곳이 표시된 diff 를 notice.txt 만 대상으로 `/tmp/wd.txt` 에 저장하세요. 바뀐 곳은 `[-지운 단어-]{+더한 단어+}` 같은 모양으로 보여야 합니다.',
     'diff 에는 줄이 아니라 단어를 단위로 비교하는 옵션이 있습니다. 같은 범위의 다른 파일은 빼야 합니다.',
     "cd /tmp/proj\ngit diff v1.0 v1.1 -- notice.txt          # 줄 전체가 바뀐 것처럼 보인다\ngit diff --word-diff v1.0 v1.1 -- notice.txt > /tmp/wd.txt\ncat /tmp/wd.txt\n\n# [-지운 단어-]{+더한 단어+} 로 표시된다. --color-words 는 색으로만 구분해 파일에는 알아보기 어렵다",
     PRE + """printf '이번 점검은 3월 5일 오전 2시부터 4시까지 진행되며 서비스 접속이 잠시 끊길 수 있습니다\\n' > notice.txt
printf 'v1\\n' > other.txt
ca ops '공지 작성' && git tag v1.0
printf '이번 점검은 3월 9일 오전 2시부터 5시까지 진행되며 서비스 접속이 잠시 끊길 수 있습니다\\n' > notice.txt
printf 'v2\\n' > other.txt
ca ops '공지 일정 변경' && git tag v1.1
""",
     [chk('내용을 저장했다', '[ -s /tmp/wd.txt ]'),
      chk('단어 단위 diff 가 맞다', G + ' diff --word-diff v1.0 v1.1 -- notice.txt > /tmp/wd-expect.out && cmp -s /tmp/wd.txt /tmp/wd-expect.out')])
# 8
b.nt('언제 지워졌는지 찾아 되살리기',
     '`/tmp/proj` 의 어딘가에 예전에 `cleanup.sh` 라는 스크립트가 있었는데 지금은 없습니다. 어느 폴더에 있었는지, 언제 지워졌는지 모릅니다. **지워지기 직전 버전**을 **원래 경로 그대로** 되살려 **스테이징까지** 하세요(커밋은 하지 않습니다). 같은 커밋에서 함께 지워진 다른 파일은 되살리지 마세요.',
     '파일이 어느 커밋에서 삭제됐는지만 걸러 보는 log 옵션이 있습니다. 찾은 커밋의 부모 쪽 내용을 꺼내면 됩니다.',
     "cd /tmp/proj\ngit log --diff-filter=D --name-only --format='%h %s' -- '*cleanup.sh'\n# 삭제 커밋 해시와 경로(scripts/ops/cleanup.sh)가 나온다\nd=$(git log --diff-filter=D --format=%h -1 -- '*cleanup.sh')\ngit restore --source=$d^ --staged --worktree -- scripts/ops/cleanup.sh\ngit status --short\n\n# 삭제 커밋 자체에는 파일이 없으므로 d^ (그 부모) 에서 꺼낸다. 처음 버전이 아니라 지워지기 직전 버전이 필요하다",
     PRE + """mkdir -p scripts/ops tools
printf '#!/bin/sh\\nrm -rf /var/tmp/cache # v1\\n' > scripts/ops/cleanup.sh
printf '#!/bin/sh\\necho deploy\\n' > scripts/ops/legacy-deploy.sh
printf 'x\\n' > tools/keep.sh
ca ops '운영 스크립트 추가'
printf '#!/bin/sh\\nrm -rf /var/tmp/cache # v2\\n' > scripts/ops/cleanup.sh && ca ops 'cleanup 수정'
printf '#!/bin/sh\\nrm -rf /var/tmp/cache # v3\\n' > scripts/ops/cleanup.sh && ca ops 'cleanup 한 번 더 수정'
git rm -q scripts/ops/cleanup.sh scripts/ops/legacy-deploy.sh && ca ops '오래된 스크립트 정리'
printf 'y\\n' > tools/more.sh && ca dev '도구 추가'
printf 'z\\n' >> tools/keep.sh && ca dev 'keep 수정'
""",
     [chk('원래 경로에 지워지기 직전 버전이 있다', '[ "$(cat /tmp/proj/scripts/ops/cleanup.sh)" = "$(printf \'#!/bin/sh\\nrm -rf /var/tmp/cache # v3\')" ]'),
      chk('스테이징까지 했고 다른 파일은 안 건드렸다', '[ "$(' + G + ' diff --cached --name-only)" = scripts/ops/cleanup.sh ] && [ ! -e /tmp/proj/scripts/ops/legacy-deploy.sh ] && ' + G + ' diff --quiet -- scripts/ops/cleanup.sh'),
      chk('커밋은 하지 않았다', '[ "$(' + G + ' log -1 --format=%s)" = "keep 수정" ]')])
# 9
b.choice('--first-parent 가 하는 일', '`git log --first-parent` 는 어떻게 동작할까요?', '5번 실습에서 main 에 병합이 있는 이력에 써 보았습니다.',
         ["병합을 만나면 첫 번째 부모만 따라가 브랜치 안 커밋은 건너뛴다", "병합 커밋만 골라서 모아 보여 주고 일반 커밋은 건너뛴다", "가장 오래된 커밋부터 시작해 최근 커밋 순서로 뒤집어 보여 준다", "부모가 없는 맨 처음 커밋 하나만 찾아서 보여 주고 멈춘다"], 0,
         '병합 커밋의 첫 번째 부모는 병합을 받은 쪽(보통 main)입니다. 그쪽만 따라가면 "본줄기에 무엇이 들어왔나"를 한 줄씩 볼 수 있습니다. 병합 커밋만 보려면 `--merges`, 병합을 빼려면 `--no-merges` 를 씁니다.')
# 10
b.fill('공백 변경을 건너뛰는 blame', '들여쓰기만 바뀐 커밋을 건너뛰고 줄을 처음 쓴 커밋을 보여 주는 명령을 완성하세요.', '3번 실습에서 정리 커밋을 건너뛰었습니다.',
       'git blame {0} backup.conf', ['-w', '-s', '-e', '-p', '-l'], [0],
       '`-w` 는 공백만 다른 줄을 같은 줄로 봐서 들여쓰기 정리 커밋 앞의 작성자를 찾아 줍니다. `-s` 는 작성자 이름을 빼고, `-e` 는 이메일을 보이고, `-p` 는 기계가 읽기 좋은 형식으로 바꾸며, `-l` 은 해시를 길게 보입니다.')
# 11
b.order('옛 기록을 파헤치는 도구 고르기', '"어떤 줄이 언제부터 이렇게 됐나"를 따라가는 순서입니다. 처음에 후보 커밋을 넓게 찾고, 범위를 좁힌 뒤, 마지막에 그 커밋의 실제 변경을 확인합니다. 올바른 순서로 놓으세요.', '넓게 찾고 좁힌 다음 확인합니다.',
        ['git show 로 그 커밋이 정말 줄을 그렇게 바꿨는지 확인한다', 'git log -S 나 -G 로 그 낱말이 바뀐 커밋 후보를 찾는다', 'git blame -w 로 지금 그 줄을 마지막으로 쓴 커밋을 본다', '후보가 여럿이면 git log -L 로 그 함수·줄 범위의 이력으로 좁힌다'], [1, 3, 2, 0],
        '낱말로 후보를 넓게 찾고(-S/-G), 함수나 줄 범위로 좁히고(-L), 지금 줄의 주인을 blame 으로 확인한 뒤, show 로 실제 변경 내용을 봅니다. 도구마다 보는 단위(낱말·줄 범위·한 줄·커밋)가 다릅니다.')

if __name__ == '__main__':
    preview(b)
