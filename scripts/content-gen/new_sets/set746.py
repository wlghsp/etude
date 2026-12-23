import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 746: Git 기록 찾기 손연습 2 — 메시지 두 낱말 AND, 모든 브랜치에서 패턴 곡괭이(-S 정규식), 범위 안 파일별 변경 횟수, 날짜로 시점 찾기,
#   브랜치와 이름이 같은 파일의 이력, 경로가 바뀐 파일의 두 시점 비교, blame 무시 목록 설정, 실행 안 되는 커밋이 낀 bisect(건너뛰기).
# 비교한 기존 세트(Git 터미널): 52, 56, 95, 365(log 한 줄·--author·파일 이력·--follow·blame 기본), 373(bisect run 기본·log -S), 491(grep -n·shortlog·describe),
#   656(커밋 값 바꾼 줄), 663·664·673(--since/--until·--grep 낱말 하나·--format), 685(-S 와 -G·log -L·blame -w/-C·--first-parent·태그 시점 grep·--word-diff·--diff-filter=D),
#   696(내 브랜치만 있는 커밋·병합 커밋 읽기)·697(트레일러·릴리스 태그 찾기)·705(병합 커밋 찾기)·721(태그 시점 worktree)·726·731·736(numstat 합계)·741. 형제 파일 set641~747 의 Git 제목·퀴즈도 대조했다.
#   퀴즈: 200(--grep 두 개=OR), 172(두 점·세 점), 149/317/373(bisect 개념·흐름·run 채우기)와 겹치지 않게 했다.
# 새로운 점: 1 메시지에 두 낱말이 모두(AND, 대소문자 무시)인 커밋(--grep 반복은 OR — 퀴즈 200 은 개념만, 터미널에는 없음) /
#   2 모든 브랜치(--all, 병합 안 된 것 포함)에서 정규식 -S 로 "새로 생긴" 커밋만(685 는 -S/-G 차이·한 브랜치) /
#   3 v1.0..HEAD 범위 안 파일별 커밋 횟수 상위(736 은 줄 수 합계, 491 은 작성자별) /
#   4 날짜로 그 시점의 파일 꺼내기(rev-list --before; main@{날짜} 는 reflog 라 틀림 — 655 는 태그 시점) /
#   5 브랜치와 이름이 같은 파일의 이력(-- 로 구분; 685:8 은 지워진 파일) /
#   6 rev:경로 로 경로가 바뀐 파일의 두 시점을 직접 비교(673 은 같은 경로) /
#   7 blame.ignoreRevsFile 로 이름 정리 커밋 건너뛰기(685 는 -w 공백, 이름 정리는 -w 로 안 됨) /
#   8 실행조차 안 되는 커밋이 낀 bisect(373 은 단순 run; 종료 코드 125 건너뛰기).
# 샌드박스 linux. 저장소는 /tmp/proj. 체크는 git -C /tmp/proj 로 본다.

G = 'git -C /tmp/proj'
PRE = r"""git config --global user.name tester && git config --global user.email tester@example.com && git config --global init.defaultBranch main
rm -rf /tmp/proj /tmp/*.txt /tmp/*.conf /tmp/*.diff
git init -q /tmp/proj && cd /tmp/proj
ca() { git add -A && GIT_AUTHOR_NAME="$1" GIT_AUTHOR_EMAIL="$1@example.com" git commit -q -m "$2"; }
cab() { git add -A && GIT_AUTHOR_NAME="$1" GIT_AUTHOR_EMAIL="$1@example.com" git commit -q -m "$2" -m "$3"; }
cad() { git add -A && GIT_AUTHOR_NAME="$1" GIT_AUTHOR_EMAIL="$1@example.com" GIT_AUTHOR_DATE="$3" GIT_COMMITTER_DATE="$3" git commit -q -m "$2"; }
"""

b = SetBuilder(746, 'Git 기록 찾기 손연습: 메시지 두 낱말, 모든 브랜치 검색, 날짜로 시점 찾기, blame 무시 목록, 깨진 커밋이 낀 bisect',
               '기록 속에서 원하는 것을 찾는 법을 한 번 더 익힙니다. 메시지에 두 낱말이 모두 든 커밋, 아직 병합 안 된 브랜치까지 뒤져 주소를 처음 적은 커밋, 어떤 파일이 가장 자주 바뀌었나, 특정 날짜의 파일 내용, 브랜치와 이름이 같은 파일의 이력, 폴더가 옮겨진 파일의 두 시점 비교, 이름 정리 커밋에 가려진 작성자 되찾기, 실행이 안 되는 커밋이 끼어 있는 이력에서 bisect 하기를 직접 해 봅니다.',
               'linux', 'Git', 42, 90, '🕵️',
               [{"title": "git log 문서", "url": "https://git-scm.com/docs/git-log"}, {"title": "git blame 문서", "url": "https://git-scm.com/docs/git-blame"}, {"title": "git bisect 문서", "url": "https://git-scm.com/docs/git-bisect"}, {"title": "git rev-parse 문서(리비전 지정)", "url": "https://git-scm.com/docs/gitrevisions"}], 746)

# 1
b.nt('메시지에 두 낱말이 모두 든 커밋',
     '`/tmp/proj` 의 커밋 메시지(제목과 본문)에 **`payment` 와 `hotfix` 가 모두** 들어 있는 커밋의 해시를 한 줄에 하나씩 `/tmp/both.txt` 에 저장하세요. 한쪽 낱말만 든 커밋은 빼야 합니다. 팀원마다 `Hotfix`, `HOTFIX` 처럼 대소문자를 다르게 쓰니 **대소문자는 구분하지 않습니다**.',
     '`--grep` 을 두 번 쓰면 기본은 둘 중 하나만 맞아도 나옵니다. 두 조건을 모두 요구하는 옵션이 있습니다. 대소문자를 무시하는 옵션도 따로 필요합니다.',
     "cd /tmp/proj\ngit log --grep=payment --grep=hotfix --format=%s       # 하나만 맞아도 나온다(OR)\ngit log -i --all-match --grep=payment --grep=hotfix --format=%H > /tmp/both.txt\ncat /tmp/both.txt\n\n# --all-match 는 --grep 들을 모두 만족해야 나오게 하고, -i 는 대소문자를 무시한다. 제목과 본문 모두에서 찾는다",
     PRE + r"""c() { echo x >> f.txt; ca "$@"; }
cb() { echo x >> f.txt; cab "$@"; }
c ops 'payment: 환불 API 추가'
cb ops 'hotfix: 로그인 오류 수정' 'payment 모듈과는 무관한 수정입니다.'
c ops 'hotfix: 캐시 만료 시간 조정'
c dev 'hotfix: payment 금액 반올림'
cb dev 'payment: 타임아웃 조정' '운영 반영 전에 점검합니다.'
c dev 'HOTFIX: PAYMENT 검증 누락 보완'
c ops 'Hotfix: 알림 문구 수정'
c ops '결제 화면 문구 정리'
""",
     [chk('내용을 저장했다', '[ -s /tmp/both.txt ]'),
      chk('두 낱말이 모두 든 커밋만 빠짐없이 들어 있다',
          r'''cd /tmp/proj; : > /tmp/both.got; while read h rest; do [ -n "$h" ] && git rev-parse --verify -q "$h^{commit}" >> /tmp/both.got; done < /tmp/both.txt; sort -u /tmp/both.got > /tmp/both.got2; git log -i --all-match --grep=payment --grep=hotfix --format=%H | sort > /tmp/both.exp; [ "$(wc -l < /tmp/both.exp)" = 3 ] && cmp -s /tmp/both.exp /tmp/both.got2; r=$?; rm -f /tmp/both.got /tmp/both.got2 /tmp/both.exp; exit $r''')])
# 2
b.nt('병합 안 된 브랜치까지 뒤져 주소를 처음 적은 커밋 찾기',
     '`/tmp/proj` 에는 main 말고도 아직 **병합하지 않은** 시험용 브랜치가 여럿 있습니다. 보안 점검으로, 설정 파일에 **IP 주소(숫자 네 마디)가 새로 생기게 한 커밋**을 **모든 브랜치에서** 찾아 해시를 한 줄에 하나씩 `/tmp/ip-commits.txt` 에 저장하세요. 이미 적혀 있던 주소의 **값만 바꾼** 커밋은 넣지 않습니다.',
     '기본 log 는 지금 서 있는 브랜치에서 닿는 커밋만 봅니다. 모든 브랜치로 범위를 넓히는 옵션이 필요합니다. 주소는 정해진 글자가 아니라 모양이 같을 뿐이니 정규식을 쓸 수 있는 검색 옵션을 고르세요. 변경 내용을 검색하는 옵션이 둘 이상 있으니 log 문서에서 서로 무엇이 다른지 비교해 보세요.',
     "cd /tmp/proj\ngit log -G'[0-9]+[.][0-9]+[.][0-9]+[.][0-9]+' --all --format='%h %s'   # 값만 바꾼 커밋까지 섞인다\ngit log --all --pickaxe-regex -S'[0-9]+\\.[0-9]+\\.[0-9]+\\.[0-9]+' --format=%H > /tmp/ip-commits.txt\ncat /tmp/ip-commits.txt\n\n# -S 는 패턴과 맞는 곳의 개수가 달라진 커밋(생기거나 사라진 경우)을 고른다. 이 이력에는 주소를 지운 커밋이 없고, 값만 바꾼 커밋은 개수가 그대로라 빠지므로 주소가 처음 생긴 커밋만 남는다. --pickaxe-regex 로 -S 에 정규식을 쓰고, --all 로 모든 브랜치를 본다",
     PRE + r"""printf 'name=svc\nhost=db.example.com\n' > deploy.conf && ca ops '배포 설정 추가'
printf 'retries=3\n' >> deploy.conf && ca ops '재시도 추가'
printf 'gateway=198.51.100.1\n' >> deploy.conf && ca ops '게이트웨이 주소 고정'
git switch -q -c exp-hotfix
printf 'fallback=192.0.2.15\n' >> deploy.conf && ca dev '임시 접속 주소 추가'
sed -i 's/192.0.2.15/192.0.2.77/' deploy.conf && ca dev '임시 주소 바꿈'
git switch -q main && git switch -q -c exp-metrics
printf 'collector=203.0.113.5\n' >> deploy.conf && ca dev '수집기 주소 지정'
git switch -q main && git switch -q -c exp-cache
printf 'cache=on\n' >> deploy.conf && ca dev '캐시 켜기'
git switch -q main
printf 'log=warn\n' >> deploy.conf && ca ops '로그 수준 변경'
""",
     [chk('내용을 저장했다', '[ -s /tmp/ip-commits.txt ]'),
      chk('주소가 새로 생긴 커밋만 빠짐없이 들어 있다',
          r'''cd /tmp/proj; : > /tmp/ip.got; while read h rest; do [ -n "$h" ] && git rev-parse --verify -q "$h^{commit}" >> /tmp/ip.got; done < /tmp/ip-commits.txt; sort -u /tmp/ip.got > /tmp/ip.got2; git log --all --pickaxe-regex -S'[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+' --format=%H | sort > /tmp/ip.exp; [ "$(wc -l < /tmp/ip.exp)" = 3 ] && cmp -s /tmp/ip.exp /tmp/ip.got2; r=$?; rm -f /tmp/ip.got /tmp/ip.got2 /tmp/ip.exp; exit $r''')])
# 3
b.nt('릴리스 이후 가장 자주 바뀐 파일 세 개',
     '`/tmp/proj` 에서 태그 `v1.0` **이후**(v1.0 자체는 제외)의 커밋에서 **가장 많은 커밋에 등장한 파일** 상위 세 개를, 많은 순서대로 한 줄에 하나씩 `/tmp/hot.txt` 에 저장하세요(파일 경로만). 병합 커밋은 센 결과에 영향을 주지 않습니다. 전체 이력 기준으로 세면 순위가 달라지니 범위를 정확히 정해야 합니다.',
     '범위는 `태그..HEAD` 모양으로 줄 수 있습니다. log 로 커밋마다 바뀐 파일 이름만 뽑은 뒤, 같은 이름이 몇 번 나왔는지 세어 정렬하면 됩니다. 커밋 제목 줄은 빼야 합니다.',
     "cd /tmp/proj\ngit log --format= --name-only | grep . | sort | uniq -c | sort -rn | head -3   # 전체 이력 기준(답이 아님)\ngit log --format= --name-only v1.0..HEAD | grep . | sort | uniq -c | sort -rn | head -3 | awk '{print $2}' > /tmp/hot.txt\ncat /tmp/hot.txt\n\n# v1.0..HEAD 는 v1.0 에 닿지 않는 커밋들. --format= 으로 제목을 비우면 파일 이름만 나온다",
     PRE + r"""mkdir src docs
for f in src/core.sh src/api.sh src/util.sh src/build.sh docs/guide.md README.md; do printf 'v0\n' > $f; done
ca ops '프로젝트 시작'
n=1; while [ $n -le 6 ]; do printf "core $n\n" >> src/core.sh; ca dev "코어 수정 $n"; n=$((n+1)); done
git tag v1.0
printf 'a\n' >> src/api.sh; ca dev '응답 필드 추가'
printf 'a\n' >> src/api.sh; printf 'u\n' >> src/util.sh; ca dev '오류 처리 보강'
printf 'a\n' >> src/api.sh; ca dev '요청 검사 추가'
printf 'u\n' >> src/util.sh; printf 'g\n' >> docs/guide.md; ca dev '사용 예시 정리'
git switch -q -c feat-readme && printf 'r\n' >> README.md && ca dev '시작 안내 보강' && git switch -q main
git merge -q --no-ff -m 'Merge feat-readme' feat-readme
printf 'a\n' >> src/api.sh; ca dev '타임아웃 처리'
printf 'u\n' >> src/util.sh; ca dev '날짜 변환 수정'
printf 'g\n' >> docs/guide.md; ca dev '문서 오탈자'
printf 'c\n' >> src/core.sh; ca dev '코어 정리'
for f in src/core.sh src/api.sh src/util.sh src/build.sh docs/guide.md README.md; do printf '# fmt\n' >> $f; done
ca ops '전체 서식 맞춤'
""",
     [chk('내용을 저장했다', '[ -s /tmp/hot.txt ]'),
      chk('범위 안에서 많이 바뀐 상위 세 개가 순서대로 있다',
          r'''awk 'NF {print $NF}' /tmp/hot.txt > /tmp/hot.got; printf 'src/api.sh\nsrc/util.sh\ndocs/guide.md\n' > /tmp/hot.exp; cmp -s /tmp/hot.got /tmp/hot.exp; r=$?; rm -f /tmp/hot.got /tmp/hot.exp; exit $r''')])
# 4
b.nt('분기 말 시점에 있던 설정 파일 꺼내기',
     '`/tmp/proj` 의 `app.conf` 는 2024년 내내 여러 번 바뀌었습니다. 감사 자료로 **2024년 6월 30일이 끝난 시점(7월 1일 0시 직전, UTC)에 main 에 있던 app.conf** 를 그대로 `/tmp/q2.conf` 에 저장하세요. 작업 폴더의 파일을 되돌려 복사하는 방식은 쓰지 않습니다(작업 폴더는 그대로 둡니다).',
     '날짜를 커밋으로 바꿔 주는 옵션이 log 와 rev-list 에 있습니다. 시각까지 분명하게 적어야 어느 쪽으로 해석할지 흔들리지 않습니다. 커밋을 찾은 뒤 `커밋:경로` 로 그 시점의 파일을 읽을 수 있습니다. 브랜치 이름 뒤에 `@{날짜}` 를 붙이는 방법도 있는데, 이 저장소에서 실제로 되는지 직접 확인해 보세요.',
     "cd /tmp/proj\ngit log --format='%h %cd %s' --date=iso      # 날짜 확인\nr=$(git rev-list -n1 --before='2024-07-01 00:00:00 +0000' main)\ngit show \"$r:app.conf\" > /tmp/q2.conf\ncat /tmp/q2.conf\n\n# main@{날짜} 는 커밋 날짜가 아니라 reflog(이 컴퓨터에서 브랜치가 움직인 기록)를 본다. 이 저장소의 reflog 는 비어 있어 `fatal: log for refs/heads/main is empty` 오류가 난다",
     PRE + r"""printf 'timeout=30\nretries=1\nmode=safe\n' > app.conf && cad ops 'app.conf 만들기' '2024-03-10T09:00:00+0000'
printf 'timeout=45\nretries=1\nmode=safe\n' > app.conf && cad ops '타임아웃 늘림' '2024-05-20T09:00:00+0000'
printf 'timeout=45\nretries=3\nmode=safe\n' > app.conf && cad dev '재시도 늘림' '2024-06-18T14:00:00+0000'
printf 'timeout=45\nretries=3\nmode=fast\n' > app.conf && cad dev '동작 방식 전환' '2024-06-30T23:55:00+0000'
printf 'timeout=90\nretries=3\nmode=fast\n' > app.conf && cad ops '타임아웃 크게' '2024-07-02T09:00:00+0000'
printf 'timeout=90\nretries=2\nmode=fast\n' > app.conf && cad dev '재시도 줄임' '2024-08-15T09:00:00+0000'
git reflog expire --expire=all --all
""",
     [chk('내용을 저장했다', '[ -s /tmp/q2.conf ]'),
      chk('그 시점의 app.conf 와 같다',
          r'''e=$(git -C /tmp/proj log -1 --format=%H --grep='동작 방식 전환'); git -C /tmp/proj show "$e:app.conf" > /tmp/q2.exp; cmp -s /tmp/q2.exp /tmp/q2.conf; r=$?; rm -f /tmp/q2.exp; exit $r'''),
      chk('작업 폴더의 파일은 그대로다', r'[ -z "$(' + G + r' status --porcelain)" ] && [ "$(' + G + r' rev-parse --abbrev-ref HEAD)" = main ]')])
# 5
b.nt('브랜치와 이름이 같은 파일의 이력',
     '`/tmp/proj` 에는 `deploy` 라는 **스크립트 파일**과 `deploy` 라는 **브랜치**가 함께 있습니다. 이 **파일**을 바꾼 커밋의 제목만 최신이 위로 오게 한 줄에 하나씩 `/tmp/deploy-history.txt` 에 저장하세요. 그냥 `git log deploy` 를 치면 오류가 납니다.',
     '오류 메시지가 안내하는 대로, 이름이 리비전인지 경로인지 Git 에게 알려 주는 구분 표시가 있습니다. 경로는 그 표시 뒤에 둡니다.',
     "cd /tmp/proj\ngit log --format=%s deploy                 # 오류: 브랜치인지 파일인지 모호하다\ngit log --format=%s -- deploy > /tmp/deploy-history.txt\ncat /tmp/deploy-history.txt\n\n# -- 앞은 리비전, 뒤는 경로. `git log deploy --` 는 반대로 브랜치의 이력이 나온다",
     PRE + r"""printf 'echo deploy v1\n' > deploy; printf 'notes\n' > NOTES; ca Alice '배포 스크립트 첫 버전'
printf 'more\n' >> NOTES; ca Bob '노트 보강'
printf 'echo retry\n' >> deploy; ca Carol '배포 재시도 추가'
printf 'more2\n' >> NOTES; ca Bob '노트 또 보강'
git branch deploy HEAD~2
printf 'echo log\n' >> deploy; ca Dana '배포 로그 남기기'
""",
     [chk('내용을 저장했다', '[ -s /tmp/deploy-history.txt ]'),
      chk('파일을 바꾼 커밋의 제목이 최신 순으로 있다', r'[ "$(cat /tmp/deploy-history.txt)" = "$(' + G + r' log --format=%s -- deploy)" ] && [ "$(wc -l < /tmp/deploy-history.txt)" = 3 ]')])
# 6
b.nt('폴더가 옮겨진 설정 파일의 두 시점 비교',
     '`/tmp/proj` 의 `app.conf` 는 `v1.0` 과 `v2.0` 사이에 폴더가 옮겨졌고 값도 바뀌었습니다. **v1.0 시점의 app.conf 와 v2.0 시점의 app.conf 를 비교한 diff** 를 `/tmp/conf.diff` 에 저장하세요. 파일 전체가 지워지고 새로 생긴 것으로 보이면 안 되고, **바뀐 값의 줄만** `-`/`+` 로 보여야 합니다. (같은 이름의 `app.conf.sample` 은 다른 파일입니다.)',
     '두 시점의 파일이 어느 경로에 있었는지 먼저 알아야 합니다. diff 에는 파일 이름 대신 "어느 커밋의 어느 경로"를 짝으로 지정해 두 덩어리를 직접 비교하는 표기가 있습니다.',
     "cd /tmp/proj\ngit diff --name-status v1.0 v2.0              # 추가(A) conf/app.conf 와 삭제(D) etc/app.conf 로 따로 나온다\ngit diff v1.0:etc/app.conf v2.0:conf/app.conf > /tmp/conf.diff\ncat /tmp/conf.diff\n\n# 리비전:경로 는 그 커밋의 그 경로에 있는 파일 내용 하나를 가리킨다. 두 개를 주면 서로 다른 경로의 두 파일을 비교한다(고쳐 쓴 양이 많아 기본 이름 변경 감지로는 안 잡힌다. 감지 기준을 낮추는 -M20% 같은 방법도 같은 줄이 나온다)",
     PRE + r"""mkdir etc docs
printf 'timeout=30\nretries=3\nlog=info\nregion=ap-1\n' > etc/app.conf
printf 'sample\n' > docs/app.conf.sample
ca ops '설정 파일 추가' && git tag v1.0
printf 'timeout=60\nretries=3\nlog=info\nregion=ap-1\n' > etc/app.conf && ca ops '타임아웃 늘림'
mkdir conf && git mv etc/app.conf conf/app.conf && ca ops '설정 폴더 이름 정리'
printf 'timeout=60\nretries=5\nlog=warn\nregion=ap-1\n' > conf/app.conf && ca dev '재시도와 로그 수준 조정' && git tag v2.0
printf 'x\n' >> docs/app.conf.sample && ca dev '예시 갱신'
""",
     [chk('내용을 저장했다', '[ -s /tmp/conf.diff ]'),
      chk('바뀐 줄만 보이는 diff 다', r'''grep -q '^@@' /tmp/conf.diff && ''' + G + r''' diff v1.0:etc/app.conf v2.0:conf/app.conf | grep -E '^[-+]' | grep -vE '^(---|[+][+][+])' > /tmp/cd.exp; grep -E '^[-+]' /tmp/conf.diff | grep -vE '^(---|[+][+][+])' > /tmp/cd.got; [ "$(wc -l < /tmp/cd.exp)" = 6 ] && cmp -s /tmp/cd.exp /tmp/cd.got; r=$?; rm -f /tmp/cd.exp /tmp/cd.got; exit $r''')])
# 7
b.nt('이름만 정리한 커밋을 건너뛰는 blame',
     '`/tmp/proj/price.sh` 의 변수 이름을 모두 바꿔 정리한 커밋이 있어서, 그냥 `git blame price.sh` 를 하면 거의 모든 줄이 그 정리 커밋의 작성자로 나옵니다. **이 저장소에서** 평소처럼 `git blame price.sh` 만 쳐도 그 정리 커밋을 건너뛰고 **줄을 처음 쓴 사람**이 나오게 설정하세요. 정리 이후 **실제로 값을 바꾼 줄**은 그 커밋의 작성자로 남아야 합니다. 이력은 고쳐 쓰지 않습니다.',
     '공백만 바뀐 게 아니라서 `-w` 로는 안 됩니다. blame 에는 "이 커밋들은 줄의 출처로 치지 마라"고 알려 주는 방법이 있고, 해시 목록을 담은 파일을 설정으로 지정할 수 있습니다(참고 문서). 전역이 아니라 이 저장소의 설정이어야 하고, 목록에 적는 해시는 줄이지 않은 전체 해시여야 합니다.',
     "cd /tmp/proj\ngit blame price.sh                      # 거의 전부 정리 커밋 작성자\ngit log --format='%h %an %s'            # 정리 커밋을 찾는다\ngit log --format=%H --grep='변수 이름' > .git-blame-ignore-revs\ngit config blame.ignoreRevsFile .git-blame-ignore-revs\ngit blame price.sh                      # 이제 원래 작성자\n\n# 파일 이름은 자유지만 blame.ignoreRevsFile 로 직접 지정해야 한다(Git 2.34 는 .git-blame-ignore-revs 를 자동으로 읽지 않는다). 한 번만 쓰려면 --ignore-rev 해시 / --ignore-revs-file 파일 도 있다",
     PRE + r"""cat > price.sh <<'EOF'
q=$1
u=$2
sub=$(( q * u ))
tax=$(( sub / 10 ))
echo $(( sub + tax ))
EOF
ca Alice '가격 계산 스크립트'
perl -pi -e 's/\bq\b/qty/g; s/\bu\b/unit/g; s/\bsub\b/subtotal/g' price.sh && ca Bob '변수 이름 정리'
perl -pi -e 's|subtotal / 10|subtotal / 8|' price.sh && ca Carol '세율 변경'
""",
     [chk('이 저장소의 설정으로 목록 파일을 지정했다', r'HOME=/tmp/nohome ' + G + r' config --local --get blame.ignoreRevsFile >/dev/null'),
      chk('정리 커밋은 건너뛰고 값을 바꾼 줄은 그대로 나온다', r'[ "$(HOME=/tmp/nohome ' + G + r' blame --line-porcelain price.sh | sed -n "s/^author //p" | tr "\n" " ")" = "Alice Alice Alice Carol Alice " ]'),
      chk('price.sh 의 이력과 내용은 그대로다', r'[ "$(' + G + r' log --format=%an -- price.sh | tr "\n" ,)" = "Carol,Bob,Alice," ] && ' + G + r' diff --quiet HEAD -- price.sh')])
# 8
b.nt('실행조차 안 되는 커밋이 낀 이력에서 bisect',
     '`/tmp/proj/calc.sh` 는 `sh /tmp/proj/calc.sh 21` 을 치면 **42** 가 나와야 정상입니다. 태그 `v1.0` 은 정상이었는데 지금(HEAD)은 틀린 값이 나옵니다. 그런데 중간의 몇몇 커밋은 문법 오류로 **아예 실행이 안 되는** 상태입니다. 그 커밋들은 "버그가 있다"고 판정하면 안 됩니다. bisect 로 **버그가 처음 들어간 커밋**의 해시를 `/tmp/culprit.txt` 에 저장하고, 끝나면 bisect 상태를 정리해 main 으로 돌아와 있으세요. 시험 스크립트는 저장소 밖(예: /tmp)에 두세요.',
     '`git bisect run` 은 스크립트의 종료 코드로 좋은지 나쁜지 판정합니다. 판정할 수 없는 경우를 위한 특별한 종료 코드가 있으니 문서의 bisect run 항목에서 종료 코드 규칙을 찾아보세요. 코드가 실행되는지는 실행하지 않고 문법만 검사하는 방법이 있습니다. 끝난 직후에는 bisect 가 가리키는 "나쁜 커밋"이 남아 있습니다.',
     "cd /tmp/proj\ncat > /tmp/t.sh <<'X'\n#!/bin/sh\nsh -n calc.sh 2>/dev/null || exit 125     # 문법 오류: 판정 불가 → 건너뛴다\n[ \"$(sh calc.sh 21)\" = 42 ]                 # 0=좋음, 1=나쁨\nX\ngit bisect start HEAD v1.0\ngit bisect run sh /tmp/t.sh\ngit rev-parse refs/bisect/bad > /tmp/culprit.txt\ngit bisect reset\ncat /tmp/culprit.txt\n\n# 실행이 안 되는 커밋을 그냥 실패(1)로 두면 그 커밋이 첫 나쁜 커밋으로 잘못 찍힌다. 125 는 \"이 커밋은 시험할 수 없다\"는 뜻이다",
     PRE + r"""printf '#!/bin/sh\necho $(( $1 * 2 ))\n' > calc.sh && ca ops '계산 스크립트 추가' && git tag v1.0
printf '#!/bin/sh\n# 두 배로 계산\necho $(( $1 * 2 ))\n' > calc.sh && ca ops '주석 정리'
printf '#!/bin/sh\n# 사용법: calc.sh 숫자\necho $(( $1 * 2 ))\n' > calc.sh && ca ops '사용법 안내 추가'
printf '#!/bin/sh\n# 사용법: calc.sh 숫자\n[ -n "$1" ] || exit 1\necho $(( $1 * 2 )\n' > calc.sh && ca dev '입력 검사 시도'
printf '#!/bin/sh\n# 사용법: calc.sh 숫자\n[ -n "$1" ] || exit 1\necho $(( $1 * 2 )\n# 숫자만 받기\n' > calc.sh && ca dev '입력 검사 이어서'
printf '#!/bin/sh\n# 사용법: calc.sh 숫자\n[ -n "$1" ] || exit 1\necho $(( $1 * 2 )\n# 숫자만 받기\n# 메모\n' > calc.sh && ca dev '입력 검사 정리 중'
printf '#!/bin/sh\n# 사용법: calc.sh 숫자\n[ -n "$1" ] || exit 1\necho $(( $1 * 2 ))\n' > calc.sh && ca dev '입력 검사 마무리'
printf '#!/bin/sh\n# 사용법: calc.sh 숫자\n[ -n "$1" ] || exit 1\nn=$1\necho $(( n * 2 ))\n' > calc.sh && ca ops '변수로 정리'
printf '#!/bin/sh\n# 사용법: calc.sh 숫자\n[ -n "$1" ] || exit 1\nn=$1\necho $(( n * 3 ))\n' > calc.sh && ca dev '단위 환산 반영'
printf '# 도움말\n' > HELP && ca ops '도움말 추가'
printf 'log\n' > LOG && ca ops '로그 설정 추가'
printf 'v\n' > VERSION && ca ops '버전 올림'
""",
     [chk('첫 나쁜 커밋의 해시를 저장했다', r'''h=$(awk 'NF {print $1; exit}' /tmp/culprit.txt); [ -n "$h" ] && [ "$(''' + G + r''' rev-parse --verify -q "$h^{commit}")" = "$(''' + G + r''' log -1 --format=%H --grep='단위 환산 반영' main)" ]'''),
      chk('이력을 옮겨 다니며 확인한 흔적이 있다', r'[ "$(' + G + r' reflog | grep -c "checkout: moving from")" -ge 3 ]'),
      chk('확인을 끝내고 main 으로 돌아와 있다', r'[ ! -e /tmp/proj/.git/BISECT_LOG ] && [ "$(' + G + r' symbolic-ref -q HEAD)" = refs/heads/main ] && [ -z "$(' + G + r' status --porcelain --untracked-files=no)" ]')])
# 9
b.choice('bisect run 스크립트가 125 로 끝나면', '`git bisect run 스크립트` 가 돌리는 스크립트가 어떤 커밋에서 종료 코드 **125** 로 끝났습니다. bisect 는 그 커밋을 어떻게 다룰까요?', '8번 실습에서 문법 오류가 난 커밋을 어떻게 처리했는지 떠올려 보세요.',
         ['판정 불가로 보고 건너뛴 뒤 다른 커밋을 시험한다', '나쁜 커밋으로 판정하고 앞쪽 범위로 좁혀 나간다', '좋은 커밋으로 판정하고 뒤쪽 범위로 좁혀 나간다', '오류로 보고 그 자리에서 bisect 를 곧바로 멈춘다'], 0,
         '`git bisect run` 은 종료 코드 0 이면 좋음, 125 이면 "시험할 수 없음"(건너뜀), 128 이상이거나 0 미만이면 중단, 그 밖의 1~127 은 나쁨으로 봅니다. 빌드가 깨진 커밋처럼 판정할 수 없는 것을 나쁨(1)으로 두면 그 커밋이 첫 나쁜 커밋으로 잘못 찍힐 수 있습니다.')
# 10
b.fill('blame 이 건너뛸 커밋 목록을 알려 주는 설정', '이름 정리 커밋의 해시를 적은 파일을 blame 이 읽게 하는 설정 키를 완성하세요. 형식은 `git config blame.키 파일경로` 입니다.', '7번 실습에서 설정한 키입니다.',
       'git config blame.{0} .git-blame-ignore-revs', ['ignoreRevsFile', 'ignoreRevsList', 'ignoreRevFile', 'skipRevsFile', 'revsIgnoreFile'], [0],
       '`blame.ignoreRevsFile` 에 지정한 파일의 해시들은 blame 이 줄의 출처로 치지 않고 그 앞 커밋으로 넘어갑니다. 한 번만 쓰려면 `--ignore-rev <해시>` 나 `--ignore-revs-file <파일>` 옵션을 씁니다. 다른 이름은 Git 설정에 없는 키입니다.')
# 11
b.order('blame 이 정리 커밋을 건너뛰게 만드는 순서', '변수 이름을 정리한 커밋 때문에 blame 이 엉뚱한 작성자를 보여 줍니다. 그 커밋을 건너뛰게 설정합니다. 정리 커밋의 해시를 모르면 파일에 적을 수 없습니다. 설정에 경로를 넣은 다음에는 곧바로 blame 을 돌려 결과를 확인하는데, 그때 목록 파일이 없으면 blame 이 오류를 냅니다. 설정을 하기 전에는 blame 결과가 달라졌는지 볼 수 없습니다. 올바른 순서로 놓으세요.', '무엇이 먼저 있어야 다음 일을 할 수 있는지 따져 보세요.',
        ['git blame 으로 줄의 작성자가 원래 사람으로 나오는지 확인한다', '정리 커밋의 해시를 한 줄로 적은 파일을 만든다', 'git log 로 이름만 바꾼 정리 커밋의 해시를 찾는다', '저장소 설정의 blame.ignoreRevsFile 에 그 파일 경로를 넣는다'], [2, 1, 3, 0],
        '해시를 찾고, 그것을 적은 목록 파일을 만들고, 설정에 파일 경로를 알려 준 뒤, blame 으로 결과를 확인합니다. 설정 자체는 파일이 없어도 되지만, 파일이 없는 채로 blame 을 돌리면 `could not open object name list` 오류가 납니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    3: '''cd /tmp/proj

# v1.0 뒤의 커밋에서 바뀐 파일 이름만 뽑아(--format= 은 제목을 비운다) 같은 이름끼리 세고, 많은 순으로 본다
git log --format= --name-only v1.0..HEAD | sort | uniq -c | sort -rn | head -5

# 빈 줄은 빼고 위의 세 파일을 적는다
echo src/api.sh > /tmp/hot.txt
echo src/util.sh >> /tmp/hot.txt
echo docs/guide.md >> /tmp/hot.txt

# v1.0..HEAD 는 v1.0 에 닿지 않는 커밋들이다. 범위를 주지 않으면 src/core.sh 가 1등으로 나와 답이 달라진다''',
})

if __name__ == '__main__':
    preview(b)
