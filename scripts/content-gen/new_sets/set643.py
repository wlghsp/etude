import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 643: 단원 56(find·읽기·출력 서식 모음)의 짝 실습. 퀴즈로만 본 find -newer·-empty·-prune, tail -n +N, truncate, dd, split, printf 서식, seq -w·-s, shuf -n 을 직접 해 본다.
# 근거: 실습 부족 점검(2026-11-24, 사용자 요청). 기본 find -name/-type/-size/-mtime/-exec 는 다른 세트에서 했으므로 새 조건 위주.
# 학습자는 root (etude-linux, Ubuntu 22.04). 검증기는 풀이·셋업·체크를 sh -c(dash)로 돌리므로 중괄호 확장은 쓰지 않는다.
# 체크는 여러 번 돌 수 있어 상태를 바꾸지 않는다. 백그라운드 프로세스는 PID 파일로 다룬다.

CLEAN = "pkill -f '^(/bin/|/usr/bin/)?bash /srv/lab/' 2>/dev/null; rm -rf /srv/lab /tmp/*.txt /tmp/*.csv /tmp/*.sh; mkdir -p /srv/lab"

NEWER = CLEAN + ("; mkdir -p /srv/lab/app/conf /srv/lab/app/bin && cd /srv/lab/app"
                 " && echo a > conf/app.conf && echo b > bin/run.sh && echo c > README && echo d > conf/db.conf && echo e > bin/migrate.sh && echo f > notes.txt && : > .deployed"
                 " && touch -d '2026-11-20 10:00' conf/app.conf bin/run.sh README"
                 " && touch -d '2026-11-22 09:00' .deployed"
                 " && touch -d '2026-11-23 15:00' conf/db.conf bin/migrate.sh notes.txt")

EMPTY = CLEAN + ("; mkdir -p /srv/lab/site/a /srv/lab/site/cache /srv/lab/site/old && cd /srv/lab/site"
                 " && echo hi > keep.txt && echo hello > a/index.html && : > a/empty.txt && : > cache/tmp0 && : > top.lock")

PROJ = CLEAN + ("; mkdir -p /srv/lab/proj/src/lib /srv/lab/proj/test /srv/lab/proj/node_modules/pkg && cd /srv/lab/proj"
                " && echo 1 > src/main.js && echo 1 > src/util.js && echo 1 > src/lib/helper.js && echo 1 > src/style.css"
                " && echo 1 > test/spec.js && echo 1 > node_modules/pkg/index.js && echo 1 > node_modules/dep.js")

USERS = CLEAN + "; mkdir -p /srv/lab/data && printf 'id,name,team\\n1,kim,infra\\n2,lee,db\\n3,park,net\\n4,choi,infra\\n5,jung,sec\\n' > /srv/lab/data/users.csv"

BIGLOG = CLEAN + r"""; seq 1 400000 > /srv/lab/app.log; stat -c %i /srv/lab/app.log > /srv/lab/app.inode
cat > /srv/lab/writer.sh <<'EOF'
#!/bin/bash
exec 3>>/srv/lab/app.log
while true; do echo "tick" >&3; sleep 0.2; done
EOF
nohup bash /srv/lab/writer.sh >/dev/null 2>&1 & echo $! > /srv/lab/writer.pid; sleep 1"""

BIG = CLEAN + "; seq 1 1000 > /srv/lab/big.txt; mkdir -p /srv/lab/parts"

SALES = CLEAN + "; printf '7 apple 3.5\\n42 banana 12\\n105 cherry 0.456\\n3 kiwi 1200.999\\n' > /srv/lab/sales.txt"

SHOTS = CLEAN + "; mkdir -p /srv/lab/shots"

POOL = CLEAN + "; seq -f 'user%02g' 1 50 > /srv/lab/users.txt"

b = SetBuilder(643, 'find·읽기·출력 서식 손연습: 기준 파일보다 새 파일, 빈 파일 정리, 폴더 건너뛰기, 헤더 빼고 읽기, 쓰는 중인 로그 비우기, dd·split, printf 표, seq·shuf',
               '앞 단원에서 한 줄씩 읽어 본 find 와 파일 읽기·출력 명령을 터미널에서 직접 해 봅니다. 배포 표시 파일보다 새로 바뀐 파일 찾기, 빈 파일·빈 폴더 정리, node_modules 를 건너뛰고 찾기, CSV 헤더 빼고 읽기, 프로세스가 쓰는 중인 로그를 지우지 않고 비우기, dd 로 정확한 크기의 시험 파일 만들기, 큰 파일을 줄 수로 나눴다 다시 합쳐 체크섬 비교하기, printf 로 정렬된 표 만들기, seq 로 번호 이름 만들기, shuf 로 무작위 표본 뽑기를 합니다.',
               'linux', '리눅스', 56, 72, '🔎',
               [{"title": "find(1)", "url": "https://man7.org/linux/man-pages/man1/find.1.html"},
                {"title": "truncate(1)", "url": "https://man7.org/linux/man-pages/man1/truncate.1.html"},
                {"title": "split(1)", "url": "https://man7.org/linux/man-pages/man1/split.1.html"},
                {"title": "printf(1)", "url": "https://man7.org/linux/man-pages/man1/printf.1.html"},
                {"title": "shuf(1)", "url": "https://man7.org/linux/man-pages/man1/shuf.1.html"}], 1)

# 1
b.nt('배포 뒤에 바뀐 파일 찾기',
     '`/srv/lab/app` 에는 배포할 때마다 시각을 남기는 표시 파일 `/srv/lab/app/.deployed` 가 있습니다. **표시 파일보다 나중에 바뀐 파일**만 (폴더는 빼고) `/srv/lab/app/...` 처럼 **절대 경로로** 한 줄에 하나씩 `/tmp/changed.txt` 에 저장하세요. 날짜를 손으로 계산하지 말고, 표시 파일을 기준으로 삼으세요.',
     '`find` 에는 "이 파일보다 수정 시각이 나중인 것"을 고르는 조건이 있습니다. 폴더도 같이 나오니 종류로 한 번 더 거르세요.',
     "find /srv/lab/app -type f -newer /srv/lab/app/.deployed > /tmp/changed.txt\ncat /tmp/changed.txt\n\n# -newer 기준파일 은 기준보다 수정 시각이 나중인 것. -type f 가 없으면 파일이 바뀌며 시각이 갱신된 폴더도 나온다",
     NEWER, [chk('목록을 저장했다', '[ -s /tmp/changed.txt ]'),
             chk('바뀐 파일 목록이 맞다', '[ "$(sort /tmp/changed.txt)" = "$(find /srv/lab/app -type f -newer /srv/lab/app/.deployed | sort)" ]')])
# 2
b.nt('빈 파일과 빈 폴더 정리',
     '`/srv/lab/site` 아래에 내용이 0바이트인 파일과 비어 있는 폴더가 여기저기 흩어져 있습니다. **빈 파일과 빈 폴더를 모두** 지우세요. 내용이 있는 파일은 그대로 남아야 합니다. (`/srv/lab/site` 자체는 남깁니다)\n\n참고: 빈 파일만 들어 있던 폴더는 파일을 지우고 나면 비게 됩니다.',
     '`find` 에 "비어 있음"을 뜻하는 조건이 있고, 파일과 폴더에 모두 쓸 수 있습니다. 지우는 동작도 `find` 가 직접 할 수 있습니다.',
     "find /srv/lab/site -mindepth 1 -empty -delete\nfind /srv/lab/site\n\n# -empty 는 0바이트 파일과 빈 폴더. -delete 는 안쪽부터 처리해서, 빈 파일을 지워 비게 된 cache/ 도 같은 명령 한 번에 지워진다. 먼저 -print 로 목록을 보는 습관을 들일 것",
     EMPTY, [chk('빈 파일과 빈 폴더가 없다', '[ -z "$(find /srv/lab/site -mindepth 1 -empty)" ]'),
             chk('내용 있는 파일은 남아 있다', '[ "$(find /srv/lab/site -type f | wc -l)" -eq 2 ] && [ -s /srv/lab/site/keep.txt ] && [ -s /srv/lab/site/a/index.html ]')])
# 3
b.nt('node_modules 건너뛰고 찾기',
     '`/srv/lab/proj` 에서 `.js` 파일을 찾아 **절대 경로**를 `/tmp/js.txt` 에 저장하세요. 단 의존성 폴더 `node_modules` 안은 **들어가지도 말고** 제외합니다 (보통 수천 개라서 검색이 느려지고 결과도 지저분해집니다).',
     '`find` 에는 "이 폴더 안으로는 더 들어가지 않는다"는 동작 조건이 있습니다. 그 조건과, 나머지에만 적용할 조건을 "또는"으로 잇고, 무엇을 출력할지 직접 정해 주세요.',
     "find /srv/lab/proj -name node_modules -prune -o -name '*.js' -print > /tmp/js.txt\ncat /tmp/js.txt\n\n# -prune 은 그 폴더를 건너뛰고(안으로 안 들어감), -o 뒤에서 -name '*.js' -print 가 나머지에 적용된다. -print 를 빼면 prune 한 폴더 이름까지 나온다",
     PROJ, [chk('목록을 저장했다', '[ -s /tmp/js.txt ]'),
            chk('node_modules 를 뺀 js 목록이 맞다', r"""[ "$(sort /tmp/js.txt)" = "$(find /srv/lab/proj -name node_modules -prune -o -name '*.js' -print | sort)" ]""")])
# 4
b.nt('CSV 에서 헤더 빼고 읽기',
     '`/srv/lab/data/users.csv` 의 첫 줄은 열 이름(헤더)입니다. 두 파일을 만드세요.\n\n- `/tmp/body.csv`: 헤더를 **뺀** 나머지 줄 전부\n- `/tmp/header.txt`: 헤더 **한 줄만**\n\n원본 파일은 고치지 않습니다.',
     '`tail` 은 끝에서 몇 줄이 아니라 "N번째 줄부터 끝까지"로 읽는 방식도 있습니다(`tail --help`).',
     "tail -n +2 /srv/lab/data/users.csv > /tmp/body.csv\nhead -n 1 /srv/lab/data/users.csv > /tmp/header.txt\ncat /tmp/body.csv /tmp/header.txt\n\n# tail -n +2 는 2번째 줄부터 끝까지(= 첫 줄 건너뛰기). tail -n 2 와는 뜻이 완전히 다르다",
     USERS, [chk('헤더를 뺀 내용이 맞다', '[ -s /tmp/body.csv ] && [ "$(cat /tmp/body.csv)" = "$(tail -n +2 /srv/lab/data/users.csv)" ]'),
             chk('헤더 한 줄이 맞다', '[ -s /tmp/header.txt ] && [ "$(cat /tmp/header.txt)" = "$(head -n 1 /srv/lab/data/users.csv)" ]'),
             chk('원본은 그대로다', '[ "$(wc -l < /srv/lab/data/users.csv)" -eq 6 ]')])
# 5
b.nt('쓰는 중인 로그 비우기',
     '`/srv/lab/writer.sh` 가 백그라운드에서 `/srv/lab/app.log` 에 계속 한 줄씩 쓰고 있고, 로그가 2MB 가 넘게 커졌습니다. **프로세스를 끄지 않고**, 로그 파일을 **같은 파일 그대로 비우세요** (내용만 0바이트로).\n\n`rm` 으로 지우면 안 되는 이유가 이 문제의 핵심입니다. 채점은 파일이 같은 파일(inode)인지, 크기가 줄었는지, 프로세스가 계속 쓰고 있는지 봅니다.',
     '파일을 지우는 대신 크기를 정해 주는 명령이 있습니다. 크기를 0으로 주면 열려 있는 파일도 그 자리에서 비워집니다.',
     "truncate -s 0 /srv/lab/app.log\nls -l /srv/lab/app.log\nsleep 1; ls -l /srv/lab/app.log\n\n# rm 하면 쓰는 프로세스는 지워진 파일에 계속 쓰고(디스크는 안 비워짐) 새 로그는 안 생긴다. truncate -s 0 (또는 : > 파일)은 같은 inode 를 비운다",
     BIGLOG, [chk('같은 파일이 그대로 있다', '[ "$(stat -c %i /srv/lab/app.log)" = "$(cat /srv/lab/app.inode)" ]'),
              chk('로그 크기가 크게 줄었다', '[ "$(stat -c %s /srv/lab/app.log)" -lt 100000 ]'),
              chk('프로세스가 계속 로그를 쓴다', 'kill -0 "$(cat /srv/lab/writer.pid)" && a=$(stat -c %s /srv/lab/app.log) && sleep 1 && b=$(stat -c %s /srv/lab/app.log) && [ "$b" -gt "$a" ]')])
# 6
b.nt('dd 로 정확한 크기의 시험 파일 만들기',
     '업로드 제한을 시험하려고 **정확히 10MiB(10485760바이트)**짜리 시험 파일 `/srv/lab/test.img` 가 필요합니다. 내용은 0으로 채운 것이면 됩니다. `dd` 로 만들고, 실제 **바이트 크기 숫자만** `/tmp/size.txt` 에 저장해서 맞는지 확인하세요.',
     '`dd` 는 `if=` 로 읽을 곳, `of=` 로 쓸 곳, `bs=` 블록 크기, `count=` 블록 수를 받습니다. 0 을 끝없이 내주는 장치 파일을 입력으로 쓰세요. 크기는 `stat -c %s` 로 볼 수 있습니다.',
     "dd if=/dev/zero of=/srv/lab/test.img bs=1M count=10\nstat -c %s /srv/lab/test.img > /tmp/size.txt\ncat /tmp/size.txt\n\n# bs × count = 크기. bs=1M 은 1048576 바이트, 10개면 10485760. (bs=1MB 는 1000000 이라 크기가 달라진다)",
     CLEAN, [chk('크기가 정확하다', '[ "$(stat -c %s /srv/lab/test.img 2>/dev/null)" = "10485760" ]'),
             chk('0으로 채워져 있다', 'head -c 10485760 /dev/zero | cmp -s - /srv/lab/test.img'),
             chk('확인한 크기를 저장했다', '[ -s /tmp/size.txt ] && [ "$(tr -dc 0-9 < /tmp/size.txt)" = "$(stat -c %s /srv/lab/test.img 2>/dev/null)" ]')])
# 7
b.nt('큰 파일을 나눴다 합치고 체크섬 비교',
     '`/srv/lab/big.txt` (1000줄)를 전송하려고 합니다. 다음 순서로 하세요.\n\n1. **250줄씩** 나눠 `/srv/lab/parts/part_` 로 시작하는 조각 파일로 저장 (폴더는 이미 있습니다)\n2. 조각을 이어 붙여 `/srv/lab/rebuilt.txt` 만들기\n3. 합친 파일의 체크섬(md5)을 `/tmp/sum.txt` 에 저장',
     '`split` 은 줄 수 옵션과 조각 이름의 앞부분(접두사)을 받습니다. 조각 이름은 `aa`, `ab` 순으로 붙으니 `cat` 에 `part_*` 로 주면 순서대로 이어집니다.',
     "split -l 250 /srv/lab/big.txt /srv/lab/parts/part_\ncat /srv/lab/parts/part_* > /srv/lab/rebuilt.txt\nmd5sum /srv/lab/rebuilt.txt > /tmp/sum.txt\nmd5sum /srv/lab/big.txt /srv/lab/rebuilt.txt\n\n# 원본과 합친 파일의 md5 가 같으면 전송·분할 중에 변한 게 없다. split -b 로 바이트 단위로도 나눌 수 있다",
     BIG, [chk('조각이 250줄씩 4개다', '[ "$(ls /srv/lab/parts | wc -l)" -eq 4 ] && for f in /srv/lab/parts/part_*; do [ "$(wc -l < "$f")" -eq 250 ] || exit 1; done'),
           chk('합친 파일이 원본과 같다', 'cmp -s /srv/lab/rebuilt.txt /srv/lab/big.txt'),
           chk('체크섬을 저장했다', r"""[ -s /tmp/sum.txt ] && grep -q "$(md5sum < /srv/lab/big.txt | cut -d' ' -f1)" /tmp/sum.txt""")])
# 8
b.nt('printf 로 정렬된 표 만들기',
     '`/srv/lab/sales.txt` 에는 `번호 이름 금액` 이 공백으로 나뉜 줄이 있습니다. 이 파일을 읽어 아래 모양으로 출력하는 스크립트 `/tmp/report.sh` 를 만드세요.\n\n- 번호: **4자리, 앞을 0으로 채움**\n- 이름: **8칸, 왼쪽 정렬**\n- 금액: **8칸, 소수점 아래 2자리**\n- 세 칸은 공백 한 개로 구분\n\n예: `7 apple 3.5` → `0007 apple        3.50`\n\n채점은 `bash /tmp/report.sh` 의 출력을 비교합니다.',
     '`printf` 서식에서 숫자는 `%d`, 문자열은 `%s`, 소수는 `%f` 이고, 칸 너비와 정렬·0 채우기는 `%` 뒤에 붙이는 숫자와 기호로 정합니다. 줄 끝 줄바꿈은 직접 넣어야 합니다.',
     "cat > /tmp/report.sh <<'EOF'\nwhile read id name amt; do\n  printf '%04d %-8s %8.2f\\n' \"$id\" \"$name\" \"$amt\"\ndone < /srv/lab/sales.txt\nEOF\nbash /tmp/report.sh\n\n# %04d 는 0 채운 4자리, %-8s 는 8칸 왼쪽 정렬, %8.2f 는 8칸에 소수 둘째 자리(반올림). printf 는 echo 와 달리 \\n 을 직접 써야 한다",
     SALES, [chk('printf 를 쓴다', 'grep -q printf /tmp/report.sh'),
             chk('출력 모양이 맞다', r"""[ -s /tmp/report.sh ] && [ "$(bash /tmp/report.sh 2>/dev/null)" = "$(awk '{printf "%04d %-8s %8.2f\n", $1, $2, $3}' /srv/lab/sales.txt)" ]""")])
# 9
b.nt('seq 로 번호 만들기',
     '두 가지를 만드세요.\n\n1. `/srv/lab/shots` 에 `img_001.jpg` ~ `img_120.jpg` 120개의 빈 파일 (번호는 항상 3자리여야 이름순 정렬이 맞습니다)\n2. 1 부터 9 까지 **홀수**를 쉼표로 이은 한 줄 `1,3,5,7,9` 를 `/tmp/odd.txt` 에 저장 (손으로 쓰지 말고 `seq` 로)',
     '`seq` 에는 자릿수를 맞춰 0 으로 채우는 옵션과 구분 글자를 정하는 옵션이 있고, 증가폭은 중간 숫자로 줍니다(`seq 시작 증가폭 끝`).',
     "for n in $(seq -w 1 120); do touch /srv/lab/shots/img_$n.jpg; done\nseq -s, 1 2 9 > /tmp/odd.txt\nls /srv/lab/shots | head -3; cat /tmp/odd.txt\n\n# seq -w 는 가장 긴 숫자에 맞춰 앞을 0 으로 채운다(001..120). seq -s, 는 줄바꿈 대신 쉼표로 잇는다",
     SHOTS, [chk('이름이 3자리 번호로 120개 있다', '[ "$(ls /srv/lab/shots | wc -l)" -eq 120 ] && [ -f /srv/lab/shots/img_001.jpg ] && [ -f /srv/lab/shots/img_120.jpg ] && [ "$(ls /srv/lab/shots | grep -vc \'^img_[0-9][0-9][0-9]\\.jpg$\')" -eq 0 ]'),
             chk('홀수 목록이 맞다', '[ -s /tmp/odd.txt ] && [ "$(cat /tmp/odd.txt)" = "$(seq -s, 1 2 9)" ]')])
# 10
b.nt('무작위로 5명 뽑기',
     '`/srv/lab/users.txt` 에 사용자 50명이 한 줄씩 있습니다. 점검 대상으로 **서로 다른 5명**을 무작위로 뽑아 `/tmp/sample.txt` 에 한 줄에 한 명씩 저장하세요.',
     '`shuf` 는 줄을 섞어 내보내고, 개수를 정하는 옵션이 있습니다. 같은 줄이 두 번 나올 수 있는 옵션(`-r`)은 쓰지 마세요.',
     "shuf -n 5 /srv/lab/users.txt > /tmp/sample.txt\ncat /tmp/sample.txt\n\n# shuf -n 5 는 섞은 뒤 5줄만 낸다(중복 없음). -r 은 복원 추출이라 같은 줄이 또 나올 수 있고, -e 는 파일 대신 인자를 섞는다",
     POOL, [chk('5줄이고 서로 다르다', '[ "$(wc -l < /tmp/sample.txt 2>/dev/null)" -eq 5 ] && [ "$(sort -u /tmp/sample.txt | wc -l)" -eq 5 ]'),
            chk('모두 원래 목록에 있는 사용자다', '[ "$(grep -Fxf /srv/lab/users.txt /tmp/sample.txt 2>/dev/null | wc -l)" -eq 5 ]')])
# 11
b.choice('printf 서식 되풀이', "`printf '%d-%d\\n' 1 2 3` 을 실행하면 어떻게 될까요?", '인자가 서식보다 많으면 서식을 다시 처음부터 씁니다. 모자라는 자리는 어떻게 채워질까요?',
         ['두 줄이 나온다: 1-2 와 3-0', '한 줄만 나온다: 1-2 (남은 3은 버린다)', '오류가 나고 아무것도 출력되지 않는다', '두 줄이 나온다: 1-2 와 3-3'], 0,
         '인자가 서식 칸보다 많으면 서식을 처음부터 되풀이해서 인자를 다 씁니다. 두 번째 줄에서 %d 가 하나 남는데 인자가 없으면 숫자 칸은 0(문자 칸은 빈 문자열)으로 채웁니다. 그래서 1-2 다음 줄은 3-0 입니다.')
# 12
b.fill('16진수로 출력하기', '10진수 255 를 소문자 16진수 `ff` 로 출력하려고 합니다. 빈칸을 채우세요.', '`printf` 의 변환 문자 중 16진수를 뜻하는 것이 있습니다. 대문자와 소문자의 출력이 다릅니다.',
       "printf '{0}\\n' 255", ['%x', '%X', '%d', '%o', '%s'], [0],
       '%x 는 소문자 16진수(ff), %X 는 대문자(FF), %o 는 8진수(377), %d 는 10진수, %s 는 문자열 그대로(255)입니다.')
# 13
b.order('나눠 보내고 합쳐서 검증하는 순서', '큰 파일을 줄 단위로 나눠 보낸 뒤, 받는 쪽에서 합쳐 원본과 같은지 확인하려고 합니다. 올바른 순서로 놓으세요.', '비교할 기준값은 언제 만들어 두어야 할까요?',
        ['split -l 250 big.txt part_ 로 250줄씩 나눈다', '합친 파일의 md5sum 과 적어 둔 값을 비교한다', '나누기 전에 원본 big.txt 의 md5sum 을 적어 둔다', 'cat part_* > rebuilt.txt 로 조각을 이어 붙인다'], [2, 0, 3, 1],
        '원본의 체크섬은 나누기 전에 적어 두어야 기준이 됩니다. 그다음 split 으로 나누고(전송), cat 으로 이어 붙인 뒤 두 체크섬이 같으면 중간에 변한 게 없다는 뜻입니다. 조각 이름이 aa, ab 순이라 part_* 가 원래 순서로 이어집니다.')

if __name__ == '__main__':
    preview(b)
