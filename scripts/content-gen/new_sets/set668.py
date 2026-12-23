import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 668: 단원 53(운영 도구 한 줄씩: 성능·스케줄·sed·awk)의 짝 실습 3. 앞의 642·652 와 다른 각도로 awk·sed·cron·date·nice 를 손으로 해 본다.
# 비교한 기존 터미널 세트 (리눅스 전체): 480(join 으로 두 파일 합치기, sort|uniq -c), 641(날짜 붙은 백업·날짜 계산·중괄호), 642(좀비·renice·ulimit·setgid/sticky·cron.d 줄·xargs -0·sed ini 구간·awk IP 합계),
#   652(ps --sort 로 먹는 놈 끄기·/proc environ·vmstat 계산·awk 평균 응답·sed 3곳 수정·setuid 점검·umask 스크립트·tee -a), 643(find -newer·printf 표·seq), 648~651(timeout/재시도·pipefail 등), 658~667(find·sort·patch·bash 배열 등).
# 이 세트의 새 각도:
#  1) awk NR==FNR 로 두 파일을 한 번에 합치기(조회표 + 없는 키는 UNKNOWN) — 480 은 join(1) 명령, 여기는 awk 배열 조회와 집계
#  2) awk -v 로 셸 인자를 넘기는 보고서 스크립트 + printf 정렬 + 합계 줄 — 642 는 IP 별 합계(고정 조건), 여기는 인자 받는 스크립트
#  3) sed 범위 주소 안에서 중첩 명령({ })과 //!p — 642 는 구간 안 s 치환
#  4) sed 보류 공간(hold space)으로 줄 순서 뒤집기 — tac 을 치워 둔 서버
#  5) sed 역참조(\1 \2 \3)로 날짜 YYYY-MM-DD → DD/MM/YYYY 재배열
#  6) cron 식 읽고 다음 실행 시각 직접 계산(*/15, 9-18 평일, 6시간 간격 등) — cron.d 줄 쓰기(642)와 반대 방향
#  7) GNU date 로 "다음 토요일 03:00" 스크립트(경계: 같은 시각은 다음 주)
#  8) 같은 CPU 에서 nice 19 와 0 두 루프의 /proc/PID/stat utime 비교 — 642·652 의 renice·ps 와 달리 CPU 몫을 숫자로 확인
# 퀴즈(free -m 해석)는 선택 문제, tr 문자 클래스는 빈칸 문제로 넣었다. 학습자는 root (etude-linux, Ubuntu 22.04, mawk·GNU sed·GNU date).
# 체크의 프로세스 확인은 PID 파일로 한다(pgrep -f 자기 자신 매칭 방지). 체크가 쓰는 임시 파일은 매번 지운다.

CLEAN = ("for f in /srv/lab/*.pid; do kill -9 $(cat $f) 2>/dev/null; done; "
         "pkill -f '^(/bin/|/usr/bin/)?bash /srv/lab/' 2>/dev/null; "
         "rm -rf /srv/lab /tmp/*.txt /tmp/*.out; mkdir -p /srv/lab")

JOIN = CLEAN + r"""
cat > /srv/lab/employees.txt <<'EOF'
101 dev
102 ops
103 dev
104 sec
EOF
cat > /srv/lab/hours.txt <<'EOF'
101 8
102 6
101 7
105 5
103 8
102 4
104 3
106 2
EOF"""

REPORT = CLEAN + r"""
cat > /srv/lab/sales.txt <<'EOF'
kim 120.5
lee 80
park 300.25
choi 99.99
jung 450
han 100
EOF"""

BLOCK = CLEAN + r"""
cat > /srv/lab/deploy.conf <<'EOF'
# BEGIN web
listen 80
keep 3
# END web
# BEGIN backup
dest /mnt/backup
keep 7
schedule nightly
# END backup
# BEGIN backup-old
dest /mnt/old
keep 30
# END backup-old
EOF"""

STEPS = CLEAN + r"""
rm -f /usr/bin/tac
cat > /srv/lab/steps.txt <<'EOF'
점검 공지 올리기
트래픽 돌리기
서비스 중지
서버 업그레이드
서비스 시작
점검 공지 내리기
트래픽 되돌리기
EOF"""

DATES = CLEAN + r"""
cat > /srv/lab/events.log <<'EOF'
2026-11-24 02:30 backup finished, next run 2026-12-01
2026-11-25 09:10 deploy v2.10.4 by kim, previous deploy 2026-11-18
2026-11-25 09:45 build 20261125 ok, cert expires 2027-02-03
2026-11-25 10:00 monthly report 2026-11 queued
EOF"""

CRONS = CLEAN + r"""
cat > /srv/lab/crons.txt <<'EOF'
*/15 * * * *
0 9-18 * * 1-5
30 2 1 * *
0 0 * * 0
5 */6 * * *
15 8 * * 1-5
EOF"""

NEXTSAT = CLEAN

SPIN = CLEAN + r"""
cat > /srv/lab/spin.pl <<'EOF'
my $end = time + 5;
1 while time < $end;
kill 'STOP', $$;
EOF
taskset -c 0 nice -n 19 perl /srv/lab/spin.pl </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/a.pid
taskset -c 0 perl /srv/lab/spin.pl </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/b.pid
sleep 1"""

b = SetBuilder(668, '운영 도구 손연습 3: awk 두 파일 합치기와 보고서, sed 블록·뒤집기·날짜 재배열, cron 다음 실행 시각, date 계산, nice 와 CPU 시간',
               '앞 단원에서 한 줄씩 읽어 본 awk·sed·cron·date·nice 를 다른 각도로 직접 써 봅니다. awk 로 두 파일을 한 번에 합쳐 부서별 합계를 내고, 셸 인자를 받아 정렬된 표와 합계 줄을 찍는 스크립트를 만들고, sed 로 설정 파일의 한 블록만 꺼내고 줄 순서를 뒤집고 날짜 모양을 바꿉니다. cron 식을 읽고 다음 실행 시각을 직접 계산하고, date 로 다음 토요일 새벽 3시를 구하는 스크립트를 만들고, 같은 CPU 에서 nice 값이 다른 두 프로세스의 CPU 시간을 /proc 에서 비교합니다.',
               'linux', '리눅스', 53, 52, '🧰',
               [{"title": "GNU awk User's Guide: Multiple Files (FNR/NR)", "url": "https://www.gnu.org/software/gawk/manual/gawk.html#Records"},
                {"title": "GNU sed Manual: Hold space", "url": "https://www.gnu.org/software/sed/manual/sed.html#Other-Commands"},
                {"title": "crontab(5)", "url": "https://man7.org/linux/man-pages/man5/crontab.5.html"},
                {"title": "GNU date: Date input formats", "url": "https://www.gnu.org/software/coreutils/manual/html_node/Date-input-formats.html"},
                {"title": "proc_pid_stat(5)", "url": "https://man7.org/linux/man-pages/man5/proc_pid_stat.5.html"}], 1)

# 1
b.nt('awk 로 두 파일을 합쳐 부서별 근무 시간 구하기',
     '`/srv/lab/employees.txt` 는 `사번 부서`, `/srv/lab/hours.txt` 는 `사번 시간` (한 사람이 여러 줄 가능) 입니다. 사번으로 두 파일을 이어서 **부서별 시간 합계**를 `/tmp/dept_hours.txt` 에 한 줄에 `부서 합계` 모양으로 저장하세요. 직원 목록에 **없는 사번**의 시간은 부서 이름을 `UNKNOWN` 으로 묶어 합산합니다. (줄 순서는 상관없음)',
     '`awk` 에 파일 두 개를 한꺼번에 주면, 지금 읽는 줄이 첫 파일의 줄인지는 "전체 줄 번호"와 "파일 안 줄 번호"를 비교해 알 수 있습니다. 첫 파일은 배열에 담아 두는 용도로 쓰세요.',
     "awk 'NR==FNR { dept[$1]=$2; next } { d = ($1 in dept) ? dept[$1] : \"UNKNOWN\"; sum[d] += $2 } END { for (d in sum) print d, sum[d] }' /srv/lab/employees.txt /srv/lab/hours.txt > /tmp/dept_hours.txt\ncat /tmp/dept_hours.txt\n\n# NR 은 전체 줄 번호, FNR 은 현재 파일 안의 줄 번호. 첫 파일을 읽는 동안만 둘이 같다. next 로 첫 파일 줄은 거기서 끝내고, 둘째 파일에서는 배열을 조회한다. 파일 순서가 바뀌면 동작하지 않는다",
     JOIN, [chk('결과 파일을 저장했다', '[ -s /tmp/dept_hours.txt ]'),
            chk('부서별 합계가 맞다', r'''[ "$(awk '{$1=$1} 1' /tmp/dept_hours.txt | sort | tr '\n' ';')" = "UNKNOWN 7;dev 23;ops 10;sec 3;" ]'''),
            chk('원본 파일은 그대로다', r'''[ "$(wc -l < /srv/lab/hours.txt)" -eq 8 ] && [ "$(wc -l < /srv/lab/employees.txt)" -eq 4 ]''')])
# 2
b.nt('기준 금액 이상만 표로 찍는 보고서 스크립트',
     '`/srv/lab/sales.txt` 는 `이름 금액` 입니다. 최소 금액을 첫 번째 인자로 받아, 그 금액 **이상**인 줄만 열을 맞춘 표로 찍고 마지막에 합계 줄을 붙이는 스크립트 `/srv/lab/report.sh` 를 만드세요.\n\n- 줄 순서는 파일에 나온 순서 그대로\n- 각 줄 형식: 이름은 왼쪽 정렬 8칸, 한 칸 띄우고, 금액은 오른쪽 정렬 8칸에 소수 둘째 자리까지 (`%-8s %8.2f`)\n- 마지막 줄: 이름 자리에 `TOTAL`, 같은 형식으로 찍은 금액의 합\n- 조건에 맞는 줄이 없으면 TOTAL 줄만 `0.00` 으로\n- 최소 금액은 인자로 받아야 하고(`bash /srv/lab/report.sh 100` 처럼 실행), 숫자를 스크립트 안에 고정하지 마세요',
     '셸의 값을 `awk` 프로그램 안으로 넘기는 옵션이 있습니다. 합계는 `END` 에서 찍고, 줄 형식은 `printf` 의 폭 지정으로 맞춥니다.',
     "cat > /srv/lab/report.sh <<'EOF'\n#!/bin/bash\nawk -v min=\"$1\" '$2 >= min { printf \"%-8s %8.2f\\n\", $1, $2; sum += $2 } END { printf \"%-8s %8.2f\\n\", \"TOTAL\", sum }' /srv/lab/sales.txt\nEOF\nbash /srv/lab/report.sh 100\n\n# awk -v 이름=값 으로 셸 값을 awk 변수에 넘긴다(프로그램을 작은따옴표로 두고 \"...$1...\" 를 끼워 넣는 것보다 안전). %-8s 는 왼쪽 정렬 8칸, %8.2f 는 오른쪽 정렬 소수 둘째 자리. 초기화하지 않은 sum 은 0 이라 일치하는 줄이 없어도 0.00 이 나온다",
     REPORT, [chk('기준 100 일 때 표와 합계가 맞다', r'''bash /srv/lab/report.sh 100 > /tmp/r1.out 2>/dev/null; awk -v m=100 '$2+0 >= m+0 {printf "%-8s %8.2f\n",$1,$2; s+=$2} END{printf "%-8s %8.2f\n","TOTAL",s}' /srv/lab/sales.txt > /tmp/e1.out; cmp -s /tmp/r1.out /tmp/e1.out; r=$?; rm -f /tmp/r1.out /tmp/e1.out; exit $r'''),
              chk('다른 기준(0, 120.5, 500)에서도 맞다', r'''r=0; for t in 0 120.5 500 ; do bash /srv/lab/report.sh $t > /tmp/r2.out 2>/dev/null; awk -v m=$t '$2+0 >= m+0 {printf "%-8s %8.2f\n",$1,$2; s+=$2} END{printf "%-8s %8.2f\n","TOTAL",s}' /srv/lab/sales.txt > /tmp/e2.out; cmp -s /tmp/r2.out /tmp/e2.out || r=1; done; rm -f /tmp/r2.out /tmp/e2.out; exit $r'''),
              chk('판매 파일은 그대로다', r'''[ "$(wc -l < /srv/lab/sales.txt)" -eq 6 ]''')])
# 3
b.nt('설정 파일에서 backup 블록만 꺼내기',
     '`/srv/lab/deploy.conf` 는 `# BEGIN 이름` 줄과 `# END 이름` 줄로 블록이 나뉘어 있고, 블록마다 `keep` 줄이 있습니다. `backup-old` 처럼 이름이 비슷한 블록도 있으니 주의하세요.\n\n- `# BEGIN backup` 과 `# END backup` 사이의 줄들(**표시 줄 자체는 빼고**)을 `/tmp/backup_block.txt` 에\n- 그 블록 안의 `keep` 줄 하나만 `/tmp/backup_keep.txt` 에 저장하세요.',
     '`sed -n` 에서 시작 패턴과 끝 패턴으로 범위를 주고, 중괄호 안에 명령을 더 넣으면 그 범위에서만 실행됩니다. 표시 줄을 빼는 방법은 sed 설명서의 정규식 항목에서 찾아보세요. 이름이 비슷한 다른 블록과 안 섞이려면 패턴의 양 끝을 붙잡아야 합니다.',
     "sed -n '/^# BEGIN backup$/,/^# END backup$/{//!p}' /srv/lab/deploy.conf > /tmp/backup_block.txt\nsed -n '/^# BEGIN backup$/,/^# END backup$/{/^keep /p}' /srv/lab/deploy.conf > /tmp/backup_keep.txt\ncat /tmp/backup_block.txt /tmp/backup_keep.txt\n\n# 범위 /시작/,/끝/ 뒤의 { } 안에서 명령을 더 걸 수 있다. 빈 패턴 // 은 마지막에 쓴 패턴(여기서는 시작·끝 줄에 맞은 것)을 다시 쓰므로 //!p 는 표시 줄이 아닌 줄만 출력한다. ^ 와 $ 로 감싸지 않으면 BEGIN backup-old 블록도 범위에 걸린다",
     BLOCK, [chk('블록 안의 줄만 저장했다', r'''[ "$(cat /tmp/backup_block.txt 2>/dev/null | tr '\n' ';')" = "dest /mnt/backup;keep 7;schedule nightly;" ]'''),
             chk('keep 줄 하나만 저장했다', r'''[ "$(cat /tmp/backup_keep.txt 2>/dev/null | tr '\n' ';')" = "keep 7;" ]'''),
             chk('설정 파일은 그대로다', r'''[ "$(wc -l < /srv/lab/deploy.conf)" -eq 13 ] && grep -qx '# END backup-old' /srv/lab/deploy.conf''')])
# 4
b.nt('tac 없이 줄 순서 뒤집기',
     '`/srv/lab/steps.txt` 는 작업 순서 7줄입니다. 롤백 순서를 만들려고 **파일 안에서 직접** 줄 순서를 거꾸로 뒤집어야 합니다(첫 줄이 마지막이 되고 마지막 줄이 첫 줄이 되게). 이 서버에는 `tac` 이 지워져 있어서 다른 도구로 해야 합니다. 내용은 한 글자도 바뀌면 안 됩니다.',
     '`sed` 에는 지금 읽는 줄 말고도 줄들을 쌓아 두는 보조 공간이 있고, 새 줄을 그 공간 앞쪽에 붙이며 쌓으면 마지막 줄이 맨 앞에 옵니다. 마지막 줄에서만 출력합니다. (`awk` 로 줄을 배열에 담았다 거꾸로 찍어도 됩니다.)',
     "sed -i '1!G;h;$!d' /srv/lab/steps.txt\ncat /srv/lab/steps.txt\n\n# 줄마다 G(보류 공간 내용을 패턴 공간 뒤에 붙임) 후 h(합친 결과를 보류 공간에 저장). 새 줄이 항상 앞에 오므로 쌓일수록 거꾸로 된다. $!d 는 마지막 줄이 아니면 출력하지 않고 지운다. 첫 줄은 붙일 게 없어 1!G. awk 라면 awk '{a[NR]=$0} END{for(i=NR;i>0;i--) print a[i]}' 를 임시 파일로 받아 옮긴다",
     STEPS, [chk('줄 순서가 거꾸로 되었다', r'''[ "$(cat /srv/lab/steps.txt | tr '\n' ';')" = "트래픽 되돌리기;점검 공지 내리기;서비스 시작;서버 업그레이드;서비스 중지;트래픽 돌리기;점검 공지 올리기;" ]'''),
             chk('줄 수가 그대로 7줄이다', r'''[ "$(wc -l < /srv/lab/steps.txt)" -eq 7 ]''')])
# 5
b.nt('로그의 날짜 모양 바꾸기 (YYYY-MM-DD → DD/MM/YYYY)',
     '`/srv/lab/events.log` 에는 줄마다 날짜가 `2026-11-24` 모양으로 들어 있고, 한 줄에 두 번 나오는 곳도 있습니다. 이 파일 안에서 **직접** 모든 날짜를 `24/11/2026` 모양(일/월/년)으로 바꾸세요. `20261125`(붙여 쓴 숫자), 버전 번호, `2026-11`(일이 없는 것), 시각(`09:10`)은 건드리지 않습니다.',
     '`sed` 의 치환에서 패턴의 괄호로 묶은 부분은 대체 문자열에서 번호로 다시 불러 쓸 수 있고, 순서를 바꿔 넣으면 재배열이 됩니다. 한 줄에 여러 번 나오려면 치환 플래그가 필요합니다. 확장 정규식 옵션을 쓰면 괄호에 역슬래시가 필요 없습니다.',
     "sed -E -i 's/\\b([0-9]{4})-([0-9]{2})-([0-9]{2})\\b/\\3\\/\\2\\/\\1/g' /srv/lab/events.log\ncat /srv/lab/events.log\n\n# 괄호 세 개로 년·월·일을 따로 잡고 \\3/\\2/\\1 로 순서만 바꾼다. 한 줄에 둘 이상이면 g 플래그. \\b 와 글자 수 {4} {2} {2} 로 20261125 나 2026-11 같은 것은 건너뛴다. 구분자를 # 로 바꾸면 슬래시 이스케이프가 필요 없다 (s#...#\\3/\\2/\\1#g)",
     DATES, [chk('모든 날짜가 일/월/년으로 바뀌었다', r'''[ "$(cat /srv/lab/events.log | tr '\n' '|')" = "24/11/2026 02:30 backup finished, next run 01/12/2026|25/11/2026 09:10 deploy v2.10.4 by kim, previous deploy 18/11/2026|25/11/2026 09:45 build 20261125 ok, cert expires 03/02/2027|25/11/2026 10:00 monthly report 2026-11 queued|" ]''')])
# 6
b.nt('cron 식을 읽고 다음 실행 시각 계산하기',
     '`/srv/lab/crons.txt` 에는 cron 식 6개가 한 줄에 하나씩 있습니다(분 시 일 월 요일). **지금이 2026-11-25(수요일) 10:07** 이라고 할 때, 각 식이 **다음에 실행되는 시각**을 같은 순서로 `/srv/lab/next.txt` 에 한 줄에 하나씩 `YYYY-MM-DD HH:MM` 모양으로 빈 줄 없이 적으세요. (지금 시각과 정확히 같은 때는 이미 지난 것으로 봅니다. 요일은 일요일이 0, 월~금이 1~5)',
     '필드를 한 칸씩 읽어 "어느 때에 맞는가"를 따져 보세요. `*/15` 는 0 에서 시작하는 간격이라 어느 분에 맞는지, 범위는 양 끝을 포함하는지, 오늘 이미 지난 시각은 다음 날로 넘어가는지 확인하세요. 달력 계산이 필요하면 `date -d` 를 써도 됩니다.',
     "cat /srv/lab/crons.txt\ncat > /srv/lab/next.txt <<'EOF'\n2026-11-25 10:15\n2026-11-25 11:00\n2026-12-01 02:30\n2026-11-29 00:00\n2026-11-25 12:05\n2026-11-26 08:15\nEOF\ncat /srv/lab/next.txt\n\n# */15 는 0·15·30·45 분 → 10:07 다음은 10:15. 0 9-18 평일은 매 정시, 수요일 11시. 30 2 1 * * 는 매월 1일 02:30 → 다음 달 1일. 0 0 * * 0 은 일요일 자정 → 11/29. 5 */6 은 0·6·12·18시의 5분 → 12:05. 15 8 평일은 오늘 08:15 가 지났으니 목요일. date -d '2026-11-29' +%a 로 요일을 확인할 수 있다",
     CRONS, [chk('여섯 줄을 적었다', r'''[ "$(grep -c . /srv/lab/next.txt 2>/dev/null)" = 6 ]'''),
             chk('식 1~3 의 시각이 맞다', r'''[ "$(sed -n 1,3p /srv/lab/next.txt | awk '{$1=$1} 1' | tr '\n' ';')" = "2026-11-25 10:15;2026-11-25 11:00;2026-12-01 02:30;" ]'''),
             chk('식 4~6 의 시각이 맞다', r'''[ "$(sed -n 4,6p /srv/lab/next.txt | awk '{$1=$1} 1' | tr '\n' ';')" = "2026-11-29 00:00;2026-11-25 12:05;2026-11-26 08:15;" ]''')])
# 7
b.nt('다음 토요일 새벽 3시를 구하는 스크립트',
     '매주 토요일 03:00 에 도는 작업이 있습니다. 시각을 `YYYY-MM-DD HH:MM` 모양의 **첫 번째 인자**로 받아, 그 시각 **이후(같은 시각은 제외)** 에 처음 오는 토요일 03:00 을 같은 모양으로 한 줄 출력하는 스크립트 `/srv/lab/next_sat.sh` 를 만드세요. (`bash /srv/lab/next_sat.sh "2026-11-25 10:07"` → `2026-11-28 03:00`)\n\n- 토요일 02:59 를 주면 같은 날 03:00, 토요일 03:00 이나 그 뒤를 주면 **다음 주** 토요일\n- 월말·연말·윤년을 넘어가도 맞아야 합니다. 서버 시간대는 UTC 이고 서머타임은 없습니다.',
     'GNU `date -d` 는 날짜 문자열을 해석해 초 단위 에포크 값으로 바꿀 수 있고, 요일 번호(`%u`)도 줄 수 있습니다. 며칠 뒤인지 계산하고 에포크 초로 더해 다시 날짜로 바꾸면 달력 걱정이 사라집니다. 경계는 후보와 지금을 비교해 처리하세요.',
     "cat > /srv/lab/next_sat.sh <<'EOF'\n#!/bin/bash\nnow=$(date -d \"$1\" +%s)\nd=$(date -d \"$1\" +%u)\nadd=$(( (6 - d + 7) % 7 ))\nday=$(date -d \"@$((now + add*86400))\" +%F)\ncand=$(date -d \"$day 03:00\" +%s)\nif [ \"$cand\" -le \"$now\" ]; then cand=$((cand + 7*86400)); fi\ndate -d \"@$cand\" '+%F %H:%M'\nEOF\nbash /srv/lab/next_sat.sh '2026-11-25 10:07'\nbash /srv/lab/next_sat.sh '2026-11-28 03:00'\n\n# %u 는 월=1 … 토=6, 일=7. (6-요일+7)%7 로 이번 토요일까지 남은 날짜 수를 구하고, 그 날 03:00 이 지금보다 이르거나 같으면 7일을 더한다. 에포크 초 연산이라 월말·윤년은 date 가 알아서 처리한다. 주의: date -d '2026-11-25 10:07 + 3 days' 처럼 쓰면 +3 을 시간대로 읽는 함정이 있다",
     NEXTSAT, [chk('설명한 예가 맞다', r'''[ -f /srv/lab/next_sat.sh ] && [ "$(TZ=UTC bash /srv/lab/next_sat.sh '2026-11-25 10:07' 2>/dev/null)" = "2026-11-28 03:00" ] && [ "$(TZ=UTC bash /srv/lab/next_sat.sh '2026-11-28 03:00' 2>/dev/null)" = "2026-12-05 03:00" ]'''),
              chk('토요일 전후와 평일 경계가 맞다', r'''t() { [ "$(TZ=UTC bash /srv/lab/next_sat.sh "$1" 2>/dev/null)" = "$2" ]; }; t '2026-11-28 02:59' '2026-11-28 03:00' && t '2026-11-29 12:00' '2026-12-05 03:00' && t '2026-11-30 00:00' '2026-12-05 03:00' && t '2026-11-28 23:59' '2026-12-05 03:00' '''),
              chk('연말과 윤년을 넘어도 맞다', r'''t() { [ "$(TZ=UTC bash /srv/lab/next_sat.sh "$1" 2>/dev/null)" = "$2" ]; }; t '2026-12-31 23:59' '2027-01-02 03:00' && t '2027-02-27 03:01' '2027-03-06 03:00' && t '2028-02-26 04:00' '2028-03-04 03:00' && t '2028-02-24 10:00' '2028-02-26 03:00' ''')])
# 8
b.nt('같은 CPU 에서 nice 값이 다르면 CPU 시간이 얼마나 갈릴까',
     '같은 CPU(0번)에 묶인 똑같은 계산 루프 두 개가 돌고 있습니다. 하나는 nice 19(가장 양보), 다른 하나는 nice 0 으로 시작했습니다. PID 는 각각 `/srv/lab/a.pid`, `/srv/lab/b.pid` 에 있고, 두 루프는 5초쯤 계산하다가 **스스로 멈춥니다**(상태 T, 멈춘 뒤에는 값이 변하지 않음).\n\n두 프로세스가 멈춘 뒤 `/proc/PID/stat` 에서 **사용자 모드 CPU 시간(utime, 14번째 값, 단위 틱)** 을 읽어 `/tmp/cpu_share.txt` 에 두 줄로 `a=값`, `b=값` 모양으로 적고, CPU 시간을 **더 적게 받은 쪽의 이름**(`a` 또는 `b`)을 `/tmp/starved.txt` 에 적으세요.',
     '`ps` 로 상태와 nice 를 볼 수 있고, `/proc/PID/stat` 는 공백으로 나뉜 한 줄이라 `awk` 로 N번째 값을 뽑으면 됩니다(사용자 모드 시간은 앞에서 14번째입니다). 멈추기 전에 읽으면 값이 계속 늘어나니 상태부터 확인하세요.',
     "for n in a b; do while [ \"$(awk '{print $3}' /proc/$(cat /srv/lab/$n.pid)/stat)\" != T ]; do sleep 1; done; done\nua=$(awk '{print $14}' /proc/$(cat /srv/lab/a.pid)/stat)\nub=$(awk '{print $14}' /proc/$(cat /srv/lab/b.pid)/stat)\nprintf 'a=%s\\nb=%s\\n' $ua $ub > /tmp/cpu_share.txt\nif [ $ua -lt $ub ]; then echo a > /tmp/starved.txt; else echo b > /tmp/starved.txt; fi\ncat /tmp/cpu_share.txt /tmp/starved.txt\n\n# 한 CPU 를 나눠 쓸 때 nice 19 는 nice 0 의 1/50 도 안 되는 몫을 받는다(utime 이 수백 틱 대 한 자릿수). nice 는 CPU 가 남으면 영향이 없고 경쟁할 때만 몫을 가른다. 프로세스는 STOP 신호로 멈춰 있어 값이 고정되고, 틱은 보통 1/100 초",
     SPIN, [chk('두 프로세스의 utime 을 정확히 적었다', r'''A=$(cat /srv/lab/a.pid); B=$(cat /srv/lab/b.pid); [ "$(awk '{print $3}' /proc/$A/stat)" = T ] && [ "$(awk '{print $3}' /proc/$B/stat)" = T ] || exit 1; ua=$(awk '{print $14}' /proc/$A/stat); ub=$(awk '{print $14}' /proc/$B/stat); grep -qx "a=$ua" /tmp/cpu_share.txt && grep -qx "b=$ub" /tmp/cpu_share.txt'''),
             chk('CPU 시간을 적게 받은 쪽을 맞게 적었다', r'''A=$(cat /srv/lab/a.pid); B=$(cat /srv/lab/b.pid); ua=$(awk '{print $14}' /proc/$A/stat); ub=$(awk '{print $14}' /proc/$B/stat); [ "$ua" -lt "$ub" ] && w=a || w=b; [ "$(tr -d ' \n' < /tmp/starved.txt 2>/dev/null)" = "$w" ]''')])
# 9
b.choice('free -m 읽고 증설 판단하기', '아래는 서버의 `free -m` 출력입니다. 새 서비스가 메모리를 약 2.6GB(2600MB) 쓰려고 합니다. 다른 서비스를 건드리지 않고 올릴 수 있는지 가장 알맞게 판단한 것은?\n\n```\n              total   used   free  shared  buff/cache  available\nMem:           7900   5100    300     100        2500       2400\nSwap:             0      0      0\n```',
         '`free` 열과 `available` 열이 각각 무엇을 세는지, 캐시가 어떻게 쓰이는지 생각해 보세요.',
         ['available 이 2400MB 로 2600MB 에 모자라고 스왑도 없어 올리기 어렵다', 'free 300MB 와 buff/cache 2500MB 를 더하면 2800MB 라 충분히 올릴 수 있다', 'total 에서 used 를 뺀 2800MB 가 남아 있으므로 문제없이 올릴 수 있다', 'free 가 300MB 뿐이어도 shared 를 제외한 캐시는 모두 비워지니 올릴 수 있다'], 0,
         'available 은 새 프로그램이 스왑 없이 쓸 수 있는 메모리를 추정한 값이라 증설 판단의 기준입니다. 여기서는 2400MB 로 2600MB 에 모자라고 스왑도 0 이라 OOM killer 가 돌 수 있습니다. free 는 아무도 안 쓰는 메모리만 세므로 매우 작게 나오는 게 정상이고, buff/cache 는 전부 회수 가능한 게 아닙니다(공유 메모리·수정된 페이지 등은 바로 못 돌려줍니다). 단순히 total-used 로 계산하는 것도 맞지 않습니다.')
# 10
b.fill('제어문자만 지우기', '영문(ASCII) 로그에 `\\0`·벨 같은 제어문자가 섞여 읽기 어렵습니다. **공백과 줄바꿈을 포함해 눈에 보이는 글자는 남기고 제어문자만 지우려고** 합니다. 빈칸에 들어갈 문자 클래스는? (`-c` 는 "이 집합의 보수", `-d` 는 지우기)', '남길 글자 집합을 쓰고 그 외를 지우는 방식입니다. 공백이 들어 있는 집합인지 아닌지 구분해 보세요.',
       "tr -cd '{0}\\n' < raw.log > clean.log", ['[:print:]', '[:graph:]', '[:alnum:]', '[:cntrl:]', '[:alpha:]'], [0],
       '[:print:] 는 공백을 포함한 눈에 보이는 글자 전체라서, -c 로 보수(=제어문자 등)를 만들고 -d 로 지우면 ASCII 로그에서는 제어문자만 사라집니다. 단 tr 은 바이트 단위라 한글 같은 비ASCII 글자와 탭도 함께 지워지므로, 그런 로그에는 쓰면 안 됩니다. 줄바꿈은 제어문자이므로 \\n 을 따로 남겨 둡니다. [:graph:] 는 공백을 빼서 단어 사이 공백이 사라지고, [:alnum:]·[:alpha:] 는 구두점·한글 바이트까지 지웁니다. [:cntrl:] 은 지우려는 집합 자체라 -c 와 함께 쓰면 거꾸로 제어문자만 남깁니다.')
# 11
b.order('두 파일을 합치는 awk 프로그램 짜기', '`users.txt`(`사번 이름`)와 `orders.txt`(`사번 금액`, 여러 줄 가능)를 `awk ... users.txt orders.txt` 로 **users 를 먼저** 읽게 해서 이름별 주문 합계를 찍으려고 합니다. 프로그램에 **위에서 아래로 쓰는 순서**(실행되는 순서와 같게)로 놓으세요.', '입력을 읽기 전에 한 번, 첫 파일에서, 둘째 파일에서, 입력을 다 읽은 뒤에 한 번 실행되는 부분을 구분해 보세요.',
        ['END { for (n in total) print n, total[n] }', 'NR==FNR { name[$1] = $2; next }', 'BEGIN { OFS = "\\t" }', '{ total[name[$1]] += $2 }'], [2, 1, 3, 0],
        'BEGIN 은 입력을 읽기 전에 한 번 실행됩니다. 첫 파일(users)을 읽는 동안에는 NR 과 FNR 이 같으므로 NR==FNR 블록이 이름 표를 만들고 next 로 그 줄을 끝냅니다. 둘째 파일(orders)의 줄은 마지막 블록에서 이름 표를 조회해 합산하고, 입력이 다 끝난 뒤 END 에서 한 번 출력합니다. 파일 순서나 블록 순서가 바뀌면 표가 비어 있을 때 조회하게 됩니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    8: '''# 두 프로세스의 상태가 T(멈춤)가 될 때까지 몇 초 기다린다
sleep 6
ps -o pid,stat,ni,time -p $(cat /srv/lab/a.pid),$(cat /srv/lab/b.pid)

# 14번째 값(utime)을 본다
awk '{print $14}' /proc/$(cat /srv/lab/a.pid)/stat
awk '{print $14}' /proc/$(cat /srv/lab/b.pid)/stat

''' + EX + '''# 두 값을 적고, 더 작은 쪽의 이름을 적는다
echo a=9 > /tmp/cpu_share.txt
echo b=470 >> /tmp/cpu_share.txt
echo a > /tmp/starved.txt

# nice 는 CPU 를 두고 다툴 때만 효과가 있다. CPU 가 남으면 nice 19 도 마음껏 쓴다''',
})

if __name__ == '__main__':
    preview(b)
