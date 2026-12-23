import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 738: 단원 52(명령어 한 줄씩 2: 로그·셸·텍스트)의 짝 실습 — 이 단원에 이미 붙은 641·651·662·679·689·698·718 과 겹치지 않는 8개 과제.
# 비교한 것: DB 의 리눅스 터미널·퀴즈 전체(키워드로 훑음) + 형제 파일 set641~737 의 과제·퀴즈 제목과 본문(set739 는 병렬 작성 중이라 읽을 수 없음, 단원 55 쪽 주제는 피함).
#  - 이미 있는 것(피함): 링크·신호·날짜 계산·wait(641), 구간 로그·curl·trap·ssh config(651), 컨텍스트 grep·시간대별 집계·gz·ex·epoch↔서울 시각·glob(662),
#    known_hosts·포트 스캔·hosts·ip 출력·case·CSV 루프(679), cd 실패·숫자 비교·멱등 설정·"$@"·스택 트레이스(689), 서버별 최신 줄·getopts·짝짓기·ssh 실패 순위(698),
#    따옴표 없는 find -name·-nt 빌드·break 2·로그 대기·sort -c·pipefail·두 줄 기록·sed 메타문자(718), 48(grep -w), 235(curl -w 상태 코드), 548(dmesg OOM 에서 죽은 프로세스 찾기),
#    266(여러 파일 안전하게 지우기 순서 퀴즈 — 와일드카드 확인), 267(로그 파일 하나씩 gzip), 173·169·201(heredoc·xargs 빈 입력 퀴즈), 191(uniq -f), 691(grep -L).
#  - 1 작은따옴표 안의 $1: awk 프로그램에 셸 인자를 넘기는 법. 718 의 sed 는 점·& 메타문자라 다르고, awk -v 는 177(퀴즈)에서 "읽기"만 한다. 메시지 속 같은 단어·이름이 접두어인 레벨로 grep -c 도 막는다.
#  - 2 syslog 날짜 `Nov  6`(한 자리 날짜 앞 공백 두 칸): 719 의 달 이름 정렬·651 의 ISO 시각 구간과 달리 date 의 %e 와 줄 머리 고정 일치(앵커, Nov 1 과 Nov 10·16 구분)를 본다.
#  - 3 글자 그대로 찾기: grep '[WARN]' 이 W·A·R·N 한 글자에 맞는 정규식 함정, --force·-rf 가 옵션으로 읽히는 함정, 점·별·역슬래시. 648 의 grep -P·659 의 -Fwf 목록·718 의 -F 는 쓰임이 다르다.
#  - 4 ANSI 색·커서 제어열 지우기: 669 의 BOM·CRLF, 700 의 탭과 달리 ESC[...m 류. ESC 없는 `[1m` 글자는 지우면 안 되고 m 이 아닌 K·G 로 끝나는 열도 지운다.
#  - 5 dmesg 부팅 후 초 → UTC 시각: 548 은 죽은 프로세스 이름, 662 는 epoch 한 값 변환. 여기는 캡처 시각 − uptime 으로 부팅 시각을 구해 줄마다 더한다. "Kill process" 미끼 줄, 공백이 든 프로세스 이름.
#  - 6 ms·s 단위가 섞인 응답 시간: 652 의 평균·698 의 소요 시간 계산은 단위가 하나다. took= 키로 읽고 timeout=·retry= 의 s 에 속지 않으며 1000ms 는 1초라서 느리지 않다.
#  - 7 가짜 IPv4 가려내기: 698 의 ssh 실패 IP 순위는 모양만 맞으면 센다. 여기는 옥텟 범위(0~255), 길이 경계(192.0.2.1000, 1.2.3.4.5, 앞에 붙은 숫자)를 가린다.
#  - 8 `-` 로 시작하는 파일 이름과 rm *: 셸이 *을 펼친 뒤 rm 이 파일 이름을 옵션으로 읽는다. 폴더 안에 들어가 지우는 습관이 하위 폴더까지 날리는 사고(-rf). rm -- 는 677·739 에 코드로만 나오고 `-` 이름 파일 사고를 다루는 과제는 없다.
# 퀴즈: 선택(grep 대괄호가 맞는 줄), 빈칸(옵션의 끝을 알리는 --), 순서(dmesg 초를 시각으로) — 같은 주제의 기존 퀴즈 없음.
# 샌드박스(etude-linux, Ubuntu 22.04): bash 5.1, sh=dash, awk=mawk 1.3.4(strftime·mktime 은 있고 gensub 만 없음), perl·date·sed(GNU) 있음, python3·crontab·tzdata 없음. 학습자는 root.
# 체크는 dash 로 돌므로 체크 안에서는 POSIX 문법만 쓰고, 학습자의 스크립트만 bash 로 실행한다. 입력 데이터는 체크가 실행 때마다 새로 만들어(토큰) 손으로 쓴 답이 통하지 않게 한다.

CLEAN = "rm -rf /srv/lab /tmp/.chk_*; mkdir -p /srv/lab"

# 1
LEVEL = CLEAN + r"""
cat > /srv/lab/svc.log <<'EOF'
2025-11-12 03:10:01 INFO api request ok
2025-11-12 03:10:02 ERROR api payment failed after WARN from gateway
2025-11-12 03:10:03 WARN api retry after ERROR from db
2025-11-12 03:10:04 ERR api short code used
2025-11-12 03:10:05 ERROR db connection lost
2025-11-12 03:10:06 INFO api INFO about ERROR docs
EOF
cat > /srv/lab/count_level.sh <<'EOF'
#!/bin/bash
# 사용: count_level.sh 레벨 로그파일   (세 번째 칸이 그 레벨인 줄 수를 출력)
awk '$3 == "$1" { n++ } END { print n + 0 }' "$2"
EOF
chmod +x /srv/lab/count_level.sh"""
FX1 = (r"""t=$(date +%s%N); f=/tmp/.chk_s1.txt; g=/tmp/.chk_s2.txt; """
       r"""printf '%s\n' "2025-01-01 00:00:01 ERROR a x$t" "2025-01-01 00:00:02 ERR b ERROR" "2025-01-01 00:00:03 ERROR c ERR" "2025-01-01 00:00:04 DEBUG d ERROR ERROR" "2025-01-01 00:00:05 ERROR e ok" "2025-01-01 00:00:06 FATAL f" > $f; """
       r"""printf '%s\n' "2025-01-01 00:00:01 A.B x" "2025-01-01 00:00:02 AxB y A.B" "2025-01-01 00:00:03 A.B z" "2025-01-01 00:00:04 AAB w" > $g; """
       r"""cnt() { bash /srv/lab/count_level.sh "$1" "$2" > /tmp/.chk_o 2>/dev/null </dev/null; cat /tmp/.chk_o; }; """)

# 2
SYSLOG = CLEAN + r"""
cat > /srv/lab/messages.log <<'EOF'
Nov  5 23:59:58 web1 cron[212]: next run scheduled Nov  6 00:00
Nov  6 00:00:03 web1 sshd[311]: Accepted publickey for deploy
Nov  6 09:12:44 web1 kernel: eth0 link up
Nov 16 11:02:10 web1 sshd[402]: Failed password for root
Nov 26 04:30:00 web1 CRON[500]: (root) CMD (run-parts /etc/cron.daily)
Dec  6 07:00:01 web1 systemd[1]: Started daily job
EOF"""
FX2 = (r"""t=$(date +%s%N); f=/tmp/.chk_sl.log; """
       r"""printf '%s\n' "Nov  5 23:59:58 h cron[1]: next run Nov  6 00:00 $t" "Nov  6 00:00:03 h a[2]: first $t" "Nov  1 01:00:00 h x[3]: one $t" "Nov 10 02:00:00 h x[3]: ten $t" "Nov  6 12:00:00 h b[4]: second $t" "Nov 16 12:30:00 h c[5]: sixteen $t" "Dec  6 08:00:00 h d[6]: december $t" "Nov 16 23:59:59 h c[5]: sixteen2 $t" > $f; """
       r"""day() { LC_ALL=$2 bash /srv/lab/day_lines.sh "$1" $f > /tmp/.chk_o 2>/dev/null </dev/null; }; """)

# 3
LIT = CLEAN + r"""
cat > /srv/lab/audit.log <<'EOF'
[WARN] disk 91%
WARN: no brackets here
note W alone
2025-11-12 deploy: git push --force origin main
2025-11-12 deploy: git push origin main
cleanup: rm -rf /tmp/x
cleanup: rm -f /tmp/y
hit a.b and axb
copy a.b only
glob *.tmp removed
tmp files removed
EOF
cat > /srv/lab/count_lit.sh <<'EOF'
#!/bin/bash
# 사용: count_lit.sh 찾을문자열 파일   (그 문자열이 들어 있는 줄 수를 출력)
grep -c "$1" "$2"
EOF
chmod +x /srv/lab/count_lit.sh"""
FX3 = (r"""t=$(date +%s%N); f=/tmp/.chk_lit.log; """
       r"""printf '%s\n' "[req-$t] ok" "req-$t no brackets" "eee" "run --opt-$t now" "run opt-$t now" "x a.b$t y" "x axb$t y" "keep *.tmp$t" "keep atmp$t" 'path C:\temp'$t "-rf$t here" "rf$t here" "[req-$t] twice [req-$t]" > $f; """
       r"""lit() { bash /srv/lab/count_lit.sh "$1" $f > /tmp/.chk_o 2>/dev/null </dev/null; [ "$(cat /tmp/.chk_o)" = "$(grep -cF -e "$1" $f)" ]; }; """)

# 4
COLOR = CLEAN + r"""
E=$(printf '\033')
printf '%s\n' "${E}[1;32mPASSED${E}[0m test_login" "${E}[1;31mFAILED${E}[0m test_pay" "${E}[2K${E}[1Gbuilding 3/7" "${E}[1;31mFAILED${E}[0m test_refund" "done in 4.2s" > /srv/lab/ci.log"""
FX4 = (r"""t=$(date +%s%N); E=$(printf '\033'); i=/tmp/.chk_in.txt; """
       r"""printf '%s\n' "${E}[1;32mPASS${E}[0m ok 한글 $t" "${E}[31mFAIL${E}[0m bad $t" "${E}[2K${E}[1Gbuild $t 3/7" "legend: [1m is bold, [0m resets $t" "" "plain $t" "${E}[38;5;208mwarn${E}[m tail${E}[K" > $i; """
       r"""perl -pe 's/\e\[[0-9;]*[A-Za-z]//g' $i > /tmp/.chk_exp; """)

# 5
DMESG = CLEAN + r"""
cat > /srv/lab/dmesg.txt <<'EOF'
[    0.000000] Linux version 5.15.0-91-generic (buildd@lcy02) (gcc 11.4.0)
[   11.482913] EXT4-fs (sda1): mounted filesystem with ordered data mode
[ 4521.331822] Out of memory: Kill process 7788 (java) score 812 or sacrifice child
[ 4521.331870] Out of memory: Killed process 7788 (java) total-vm:8123456kB, anon-rss:3912344kB
[ 9013.004500] Memory cgroup out of memory: Killed process 9120 (Web Content) total-vm:2111kB
[ 9013.120000] oom_reaper: reaped process 9120 (Web Content), now anon-rss:0kB
[88001.999999] Out of memory: Killed process 31 (cron) total-vm:1kB
EOF
cat > /srv/lab/capture.txt <<'EOF'
captured_at=1763000000
uptime=90061.37
EOF"""
FX5 = (r"""t=$(date +%s); cap=$t; up=$((40000 + t % 30000)); d=/tmp/.chk_dm.txt; m=/tmp/.chk_cap.txt; p1=$((t % 20000 + 100)); p2=$((p1 + 1)); p3=$((p1 + 2)); a=$((t % 3000 + 100)); b=$((t % 7000 + 5000)); c=$((up - 500)); boot=$((cap - up)); """
       r"""printf 'captured_at=%s\nuptime=%s.37\n' $cap $up > $m; """
       r"""{ printf '[%12s] %s\n' 0.000000 'Linux version 5.15.0-91-generic'; printf '[%12s] %s\n' $a.123456 "Out of memory: Kill process $p1 (java) score 812 or sacrifice child"; printf '[%12s] %s\n' $a.123470 "Out of memory: Killed process $p1 (java) total-vm:8123456kB, anon-rss:3912344kB"; printf '[%12s] %s\n' $b.999999 "Memory cgroup out of memory: Killed process $p2 (Web Content) total-vm:2111kB"; printf '[%12s] %s\n' $b.999999 "oom_reaper: reaped process $p2 (Web Content), now anon-rss:0kB"; printf '[%12s] %s\n' $c.500000 "Out of memory: Killed process $p3 (node-12) total-vm:1kB"; } > $d; """
       r"""B=$boot perl -MPOSIX -ne 'if (/^\[\s*(\d+)\.\d+\].*Killed process (\d+) \((.*?)\)/) { print strftime("%F %T", gmtime($ENV{B} + $1)), " $2 $3\n" }' $d > /tmp/.chk_exp; """)

# 6
REQLOG = CLEAN + r"""
cat > /srv/lab/req.log <<'EOF'
2025-11-12 03:00:01 req=a1f0 took=850ms path=/home timeout=30s
2025-11-12 03:00:02 req=b2e1 retry=2s took=1.2s path=/pay
2025-11-12 03:00:03 req=c3d2 took=40ms path=/health retry=9s
2025-11-12 03:00:04 req=d4c3 took=3s path=/report timeout=5s
EOF"""
FX6 = (r"""t=$(date +%s%N); f=/tmp/.chk_rq.log; """
       r"""printf '%s\n' "2025-11-12 03:00:01 req=a$t took=850ms path=/home timeout=30s" "2025-11-12 03:00:02 req=b$t retry=2s took=1.2s path=/pay" "2025-11-12 03:00:03 req=c$t took=1000ms path=/x timeout=1s" "2025-11-12 03:00:04 req=d$t took=1001ms path=/x" "2025-11-12 03:00:05 req=e$t took=1s path=/y" "2025-11-12 03:00:06 req=f$t took=1.0s path=/y" "2025-11-12 03:00:07 req=g$t took=1.001s path=/y" "2025-11-12 03:00:08 req=h$t took=0.9s path=/z timeout=60s" "2025-11-12 03:00:09 req=i$t took=2s path=/z" "2025-11-12 03:00:10 req=j$t took=10ms path=/z retry=9s" "2025-11-12 03:00:11 req=k$t took=120000ms path=/z" "2025-11-12 03:00:12 req=l$t took=999ms path=/z" "2025-11-12 03:00:13 req=m$t retry=9s took=10ms path=/a" "2025-11-12 03:00:14 req=n$t timeout=0.5s took=2s path=/a" > $f; """)

# 7
CLIENTS = CLEAN + r"""
cat > /srv/lab/clients.log <<'EOF'
sshd: Failed password from 203.0.113.7 port 22
src=198.51.100.20, dst=192.0.2.5
proxy peer 192.0.2.5:8080 up
scan from 999.1.1.1 and 256.0.0.1
version 1.2.3.4.5 build 77
EOF"""
FX7 = (r"""t=$(date +%s); v1=203.0.113.$((t % 200 + 1)); v2=198.51.100.$((t % 99 + 1)); v3=192.0.2.$((t % 250 + 1)); f=/tmp/.chk_ip.log; """
       r"""printf '%s\n' "sshd: Failed from $v1 port 22" "src=$v1, dst=$v2" "connect [$v3] ok" "peer ${v2}:8080 up" "bad 999.1.1.1 and 256.0.0.1" "short 1.2.3 here" "ver 1.2.3.4.5 build" "bogus 10.0.0.256 x" "big 300.300.300.300 y" "long 192.0.2.1000 z" "glue 4192.0.2.5 q" "edge 0.0.0.0 and 255.255.255.255" "again $v1 twice $v1" > $f; """
       r"""perl -ne 'while (/(?<![\d.])(\d{1,3}(?:\.\d{1,3}){3})(?![\d.])/g) { $ip = $1; next if grep { $_ > 255 } split /\./, $ip; print "$ip\n" }' $f | LC_ALL=C sort -u > /tmp/.chk_exp; """)

# 8
UPLOAD = CLEAN + r"""
mkdir -p /srv/lab/upload/sub
cd /srv/lab/upload
for n in -rf -i --force "a b.txt" notes.md; do echo x > "./$n"; done
echo keep > sub/keep.txt
cat > /srv/lab/purge.sh <<'EOF'
#!/bin/bash
# 사용: purge.sh 폴더   (폴더 바로 아래의 파일을 모두 지운다. 하위 폴더는 건드리지 않는다)
cd "${1:?폴더 필요}" || exit 1
rm *
EOF
chmod +x /srv/lab/purge.sh"""
FX8 = (r"""t=$(date +%s%N); d=/tmp/.chk_up; rm -rf $d; mkdir -p $d/sub; cd $d; for n in -rf -i --force "a b.txt" "$t.txt"; do echo x > "./$n"; done; echo "$t" > sub/keep.txt; echo y > ./sub/-rf; cd /; """)

b = SetBuilder(738, '로그·셸·텍스트 손연습 8: 작은따옴표 속 변수, 두 칸 공백 날짜, 글자 그대로 찾기, 색 제어열, 부팅 후 초, 단위가 섞인 시간, 가짜 IP, - 로 시작하는 파일',
               '앞에서 한 줄씩 읽어 본 따옴표·와일드카드·grep·awk·date 를 이번에는 사고가 나기 쉬운 자리에서 직접 고치고 만들어 봅니다. 작은따옴표 안의 $1 이 awk 에 그대로 넘어가는 문제, syslog 의 `Nov  6` 처럼 한 자리 날짜 앞에 공백이 두 칸인 줄 고르기, `[WARN]`·`--force` 를 글자 그대로 세기, CI 로그의 색 제어열 지우기, dmesg 의 부팅 후 초를 UTC 시각으로 바꾸기, ms 와 s 가 섞인 응답 시간, 999.1.1.1 같은 가짜 IP 가려내기, - 로 시작하는 파일이 든 폴더에서 rm * 하기를 다룹니다.',
               'linux', '리눅스', 52, 90, '🔎',
               [{"title": "Bash: Quoting", "url": "https://www.gnu.org/software/bash/manual/html_node/Quoting.html"},
                {"title": "GNU grep manual", "url": "https://www.gnu.org/software/grep/manual/grep.html"},
                {"title": "GNU sed manual", "url": "https://www.gnu.org/software/sed/manual/sed.html"},
                {"title": "date invocation (coreutils)", "url": "https://www.gnu.org/software/coreutils/manual/html_node/date-invocation.html"}], 738)

# 1
b.nt('인자로 받은 레벨의 줄만 세려는데 늘 0 이 나온다',
     '`/srv/lab/count_level.sh 레벨 로그파일` 은 로그의 **세 번째 칸이 그 레벨인 줄**이 몇 줄인지 출력하는 스크립트입니다. 그런데 `/srv/lab/svc.log` 로 `bash /srv/lab/count_level.sh ERROR /srv/lab/svc.log` 를 해 보면 분명히 있는데도 늘 `0` 이 나옵니다.\n\n스크립트 파일을 직접 고쳐서, 어떤 레벨 이름을 주어도 그 레벨인 줄만 정확히 세게 하세요. 메시지 속에 다른 레벨 단어가 들어 있는 줄, 이름이 비슷한 레벨(예: `ERR` 와 `ERROR`)에 속지 않아야 합니다.',
     '`bash -x` 로 스크립트를 실행하면 `awk` 가 실제로 받은 프로그램 글자를 볼 수 있습니다. 작은따옴표 안에 있는 `$1` 을 셸이 어떻게 다루는지 생각해 보세요.',
     "cat > /srv/lab/count_level.sh <<'EOF'\n#!/bin/bash\nawk -v lv=\"$1\" '$3 == lv { n++ } END { print n + 0 }' \"$2\"\nEOF\nbash /srv/lab/count_level.sh ERROR /srv/lab/svc.log\nbash /srv/lab/count_level.sh ERR /srv/lab/svc.log\n\n# 작은따옴표 안에서는 셸이 $1 을 풀어 주지 않아서 awk 는 글자 그대로 \"$1\" 이라는 문자열과 비교한다(그래서 늘 0). awk 변수를 -v 로 넘기고 프로그램은 작은따옴표로 두는 것이 안전하다. 큰따옴표로 바꾸면 $3 까지 셸이 먼저 풀어 버리니 \\$3 으로 막아야 한다. grep -c \"$1\" 로는 메시지 속 같은 단어와 ERR 가 ERROR 에 맞는 문제를 피할 수 없다",
     LEVEL,
     [chk('인자로 준 레벨의 줄만 센다',
          FX1 + r"""[ "$(cnt ERROR $f)" = 3 ] && [ "$(cnt ERR $f)" = 1 ] && [ "$(cnt DEBUG $f)" = 1 ] && [ "$(cnt FATAL $f)" = 1 ]"""),
      chk('점이 든 레벨이나 이름이 겹치는 레벨도 정확히 구분한다',
          FX1 + r"""[ "$(cnt A.B $g)" = 2 ] && [ "$(cnt AxB $g)" = 1 ] && [ "$(cnt AAB $g)" = 1 ]"""),
      chk('없는 레벨이면 0 을 출력한다',
          FX1 + r"""[ "$(cnt ZZZ $f)" = 0 ] && [ "$(cnt ERROR $f)" != 0 ]""")])
# 2
b.nt('날짜를 주면 그날의 시스템 로그만 골라 주기',
     '`/srv/lab/messages.log` 는 syslog 모양의 로그입니다. 줄 머리는 `월 일 시각` 이고 연도는 없습니다.\n\n`/srv/lab/day_lines.sh 날짜 로그파일` 을 만드세요. 날짜는 `2025-11-06` 같은 모양으로 주고(연도는 무시), 로그에서 **그날 찍힌 줄만** 원래 순서대로 출력합니다. 다른 날 줄의 메시지 속에 그 날짜가 적혀 있어도 그 줄은 빼야 하고, 그날 줄이 하나도 없으면 아무것도 출력하지 않습니다.\n\n채점은 새로 만든 로그로 `Nov 1` 과 `Nov 10`·`Nov 16` 처럼 앞부분이 같은 날, 달이 다른 같은 일(`Nov  6`, `Dec  6`)을 구분하는지 봅니다.',
     '`cat -A /srv/lab/messages.log` 로 줄 머리를 글자 하나까지 보세요. `date` 로 같은 모양을 만들려면 `+%b` 말고도 일(日)을 찍는 서식 글자가 둘 있고, 둘의 차이를 직접 실행해 비교해 보세요.',
     "cat > /srv/lab/day_lines.sh <<'EOF'\n#!/bin/bash\nm=$(date -d \"$1\" '+%b %e')\ngrep \"^$m \" \"$2\"\nEOF\nbash /srv/lab/day_lines.sh 2025-11-06 /srv/lab/messages.log\nbash /srv/lab/day_lines.sh 2025-11-16 /srv/lab/messages.log\n\n# syslog 는 한 자리 날짜를 공백 하나로 채워 'Nov  6' (공백 두 칸)처럼 적는다. date 의 %e 는 공백으로, %d 는 0 으로 채우므로 %e 를 써야 같은 모양이 된다. 앞에 ^ 를 붙이지 않으면 5일 줄의 메시지 속 'Nov  6' 에 속고, %e 대신 %-d 로 'Nov 1' 을 만들면 'Nov 10'·'Nov 16' 까지 섞여 들어온다",
     SYSLOG,
     [chk('한 자리 날짜의 줄만 순서대로 고른다 (메시지 속 날짜는 무시)',
          FX2 + r"""r=0; for L in C C.UTF-8; do day 2025-11-06 $L; grep -F -e "first $t" -e "second $t" $f > /tmp/.chk_exp; cmp -s /tmp/.chk_o /tmp/.chk_exp && [ -s /tmp/.chk_o ] || r=1; done; exit $r"""),
      chk('두 자리 날짜와 1일을 정확히 가른다',
          FX2 + r"""r=0; for L in C C.UTF-8; do day 2025-11-16 $L; grep -F -e "sixteen $t" -e "sixteen2 $t" $f > /tmp/.chk_exp; cmp -s /tmp/.chk_o /tmp/.chk_exp && [ -s /tmp/.chk_o ] || r=1; day 2025-11-01 $L; grep -F -e "one $t" $f > /tmp/.chk_exp; cmp -s /tmp/.chk_o /tmp/.chk_exp && [ -s /tmp/.chk_o ] || r=1; done; exit $r"""),
      chk('달이 다른 같은 일을 구분하고, 줄이 없는 날은 빈 출력이다',
          FX2 + r"""day 2025-12-06 C; grep -F -e "december $t" $f > /tmp/.chk_exp; cmp -s /tmp/.chk_o /tmp/.chk_exp && [ -s /tmp/.chk_o ] || exit 1; day 2025-11-07 C; [ ! -s /tmp/.chk_o ] && [ -f /srv/lab/day_lines.sh ]""")])
# 3
b.nt('[WARN]과 --force 를 글자 그대로 찾아 줄 수 세기',
     '`/srv/lab/count_lit.sh 찾을문자열 파일` 은 파일에서 그 문자열이 **글자 그대로** 들어 있는 줄이 몇 줄인지 출력하는 스크립트입니다. 그런데 `/srv/lab/audit.log` 로 `count_lit.sh \'[WARN]\' /srv/lab/audit.log`, `count_lit.sh --force /srv/lab/audit.log`, `count_lit.sh a.b /srv/lab/audit.log` 를 해 보면 세 번 모두 기대와 다릅니다.\n\n스크립트를 고쳐서 `[WARN]`, `--force`, `-rf`, `a.b`, `*.tmp` 처럼 기호가 든 문자열도 **정규식이나 옵션이 아니라 글자 그대로** 찾아 그 문자열이 든 줄 수를 세게 하세요. 한 줄에 여러 번 나와도 그 줄은 한 번만 셉니다. 채점은 새 파일과 새 문자열로 합니다.',
     '`bash -x` 로 `grep` 이 받은 인자를 보고, 세 번의 결과가 각각 왜 다른지 따로 생각해 보세요. `grep --help` 에서 패턴을 글자 그대로 취급하는 옵션과, 패턴이 옵션으로 읽히지 않게 하는 방법을 찾아 보세요.',
     "cat > /srv/lab/count_lit.sh <<'EOF'\n#!/bin/bash\ngrep -cF -e \"$1\" \"$2\"\nEOF\nbash /srv/lab/count_lit.sh '[WARN]' /srv/lab/audit.log\nbash /srv/lab/count_lit.sh --force /srv/lab/audit.log\nbash /srv/lab/count_lit.sh a.b /srv/lab/audit.log\nbash /srv/lab/count_lit.sh '*.tmp' /srv/lab/audit.log\n\n# '[WARN]' 은 정규식에서 W·A·R·N 중 한 글자라는 뜻이라 'note W alone' 같은 줄까지 센다. --force 는 grep 의 옵션으로 읽혀 오류가 나고, a.b 의 점은 아무 글자와 맞아서 axb 도 센다. -F 는 패턴을 글자 그대로 보고, -e 는 다음 인자를 무조건 패턴으로 읽게 해서 - 로 시작해도 옵션이 아니다(-- 를 앞에 둬도 같다)",
     LIT,
     [chk('대괄호 문자열을 글자 그대로 센다',
          FX3 + r"""lit "[req-$t]" && lit "req-$t" """),
      chk('- 로 시작하는 문자열도 옵션으로 읽히지 않고 센다',
          FX3 + r"""lit "--opt-$t" && lit "-rf$t" """),
      chk('점과 별이 든 문자열도 글자 그대로 센다',
          FX3 + r"""lit "a.b$t" && lit "*.tmp$t" """)])
# 4
b.nt('색 제어열이 박힌 CI 로그 깨끗이 만들기',
     'CI 도구가 터미널에 색을 입히려고 글자 앞뒤에 `ESC[` 로 시작해 영문자 하나로 끝나는 제어열(예: 색을 바꾸는 `ESC[1;31m`, 줄을 지우는 `ESC[2K`, 커서를 옮기는 `ESC[1G`)을 끼워 넣었습니다. 이 로그를 파일로 저장했더니 화면에서는 `FAILED` 로 시작하던 줄이 `grep \'^FAILED\' /srv/lab/ci.log` 에는 잡히지 않습니다.\n\n`/srv/lab/uncolor.sh` 를 만드세요. **표준 입력**으로 받은 글자에서 이런 제어열만 지워 **표준 출력**으로 내보냅니다. 나머지 글자(한글 포함)와 줄 수는 그대로여야 합니다. 평범한 글자로 적힌 `[1m` 같은 문자열은 ESC 가 없으니 제어열이 아닙니다. 채점은 새 입력을 `bash /srv/lab/uncolor.sh < 입력` 으로 넣어 봅니다.',
     '`cat -v /srv/lab/ci.log` 로 보이지 않는 ESC 문자가 어디에 있는지 확인하세요. `sed` 에서 ESC 글자를 적는 방법이나, 셸이 만들어 주는 방법이 있습니다. `[0-9;]` 만 지우면 어떤 제어열이 남는지도 확인해 보세요.',
     "cat > /srv/lab/uncolor.sh <<'EOF'\n#!/bin/bash\nsed 's/\\x1b\\[[0-9;]*[A-Za-z]//g'\nEOF\nbash /srv/lab/uncolor.sh < /srv/lab/ci.log > /tmp/ci.clean\ncat -v /tmp/ci.clean\ngrep -c '^FAILED' /tmp/ci.clean\n\n# ESC(\\x1b) 다음 [ 와 숫자·세미콜론, 그리고 마지막 영문자 하나(m, K, G 등)까지가 한 제어열이다. m 으로 끝나는 것만 지우면 ESC[2K 같은 열이 남고, ESC 없이 [0-9;]*m 만 지우면 글자로 적힌 [1m 까지 지워진다. tr -d '\\033' 은 ESC 만 지워서 [1;31m 이 글자로 남는다",
     COLOR,
     [chk('제어열만 지우고 나머지는 그대로 둔다 (한글 포함, LC_ALL=C 와 C.UTF-8 모두)',
          FX4 + r"""r=0; for L in C C.UTF-8; do LC_ALL=$L bash /srv/lab/uncolor.sh < $i > /tmp/.chk_out 2>/dev/null; cmp -s /tmp/.chk_out /tmp/.chk_exp || r=1; done; exit $r"""),
      chk('ESC 문자가 하나도 남지 않는다',
          FX4 + r"""bash /srv/lab/uncolor.sh < $i > /tmp/.chk_out 2>/dev/null; [ -s /tmp/.chk_out ] && ! grep -q "$E" /tmp/.chk_out && [ "$(wc -l < /tmp/.chk_out)" = "$(wc -l < $i)" ]"""),
      chk('ESC 없이 글자로 적힌 문자열은 지우지 않는다',
          FX4 + r"""bash /srv/lab/uncolor.sh < $i > /tmp/.chk_out 2>/dev/null; grep -qF "legend: [1m is bold, [0m resets $t" /tmp/.chk_out && grep -q "^FAIL bad $t" /tmp/.chk_out""")])
# 5
b.nt('dmesg 의 부팅 후 초를 UTC 시각으로 바꾸기',
     '`/srv/lab/dmesg.txt` 는 `dmesg` 출력을 저장한 파일입니다. 줄 머리의 `[ 4521.331822]` 는 시계 시각이 아니라 **부팅한 뒤 지난 초**입니다. 같은 때 적어 둔 `/srv/lab/capture.txt` 에는 저장한 시각(`captured_at`, epoch 초)과 그 순간의 가동 시간(`uptime`, 초)이 들어 있습니다.\n\n`/srv/lab/oom_times.sh dmesg파일 capture파일` 을 만드세요. dmesg 에서 프로세스가 OOM 으로 **죽은**(`Killed process`) 줄마다 `YYYY-MM-DD HH:MM:SS PID 이름` 을 한 줄씩, 로그 순서대로 출력합니다(UTC, 필드는 공백 한 칸). 이름은 괄호 안 전체이고 공백이 들어 있을 수 있습니다. `uptime` 과 줄 머리의 초를 각각 소수점 아래를 버린 정수로 만든 뒤 계산합니다. 채점은 새 파일들로 합니다.',
     '"저장한 시각" 에서 거슬러 올라가면 어떤 시각을 알 수 있을지 생각해 보세요. 비슷해 보이는 다른 줄(`Kill process`, `reaped process`)에 속지 않게 줄을 고르는 글자를 잘 보세요. `date -d @초` 의 서식은 `date --help` 에 있습니다.',
     "cat > /srv/lab/oom_times.sh <<'EOF'\n#!/bin/bash\n. \"$2\"\nboot=$(( captured_at - ${uptime%%.*} ))\ngrep 'Killed process' \"$1\" | while IFS= read -r line; do\n  ts=${line#\\[}; ts=${ts%%.*}; ts=${ts// /}\n  rest=${line#*Killed process }\n  pid=${rest%% *}\n  name=${rest#*\\(}; name=${name%%)*}\n  echo \"$(date -u -d @$((boot + ts)) '+%F %T') $pid $name\"\ndone\nEOF\nbash /srv/lab/oom_times.sh /srv/lab/dmesg.txt /srv/lab/capture.txt\n\n# 부팅 시각 = 저장한 시각 - 가동 시간이고, 줄 머리의 초를 거기에 더하면 그 줄이 찍힌 시계 시각이다. Kill process(죽이기로 고름)는 미끼 줄이라 Killed process 로만 고르고, 이름은 첫 ( 부터 첫 ) 앞까지(공백 포함)다. date -u 로 UTC 로 찍는다",
     DMESG,
     [chk('죽은 프로세스 줄마다 부팅 시각에 더한 UTC 시각과 PID·이름을 출력한다',
          FX5 + r"""bash /srv/lab/oom_times.sh $d $m > /tmp/.chk_out 2>/dev/null </dev/null; cmp -s /tmp/.chk_out /tmp/.chk_exp && [ "$(wc -l < /tmp/.chk_exp)" = 3 ]"""),
      chk('저장 파일의 줄 순서가 달라도 값 이름으로 읽는다 (한 자리 초 포함)',
          FX5 + r"""printf '# captured on host\nuptime=%s.99\ncaptured_at=%s\n' $up $cap > $m; printf '[%12s] %s\n' 5.250000 "Out of memory: Killed process 77 (init-x) total-vm:1kB" >> $d; B=$boot perl -MPOSIX -ne 'if (/^\[\s*(\d+)\.\d+\].*Killed process (\d+) \((.*?)\)/) { print strftime("%F %T", gmtime($ENV{B} + $1)), " $2 $3\n" }' $d > /tmp/.chk_exp; bash /srv/lab/oom_times.sh $d $m > /tmp/.chk_out 2>/dev/null </dev/null; cmp -s /tmp/.chk_out /tmp/.chk_exp && [ "$(wc -l < /tmp/.chk_exp)" = 4 ]"""),
      chk('죽은 줄이 없으면 아무것도 출력하지 않는다',
          FX5 + r"""grep -v 'Killed process' $d > /tmp/.chk_dm2.txt; bash /srv/lab/oom_times.sh /tmp/.chk_dm2.txt $m > /tmp/.chk_out 2>/dev/null </dev/null; [ -f /srv/lab/oom_times.sh ] && [ ! -s /tmp/.chk_out ]""")])
# 6
b.nt('ms 와 s 가 섞인 응답 시간에서 1초 넘은 요청만 뽑기',
     '`/srv/lab/req.log` 한 줄은 `날짜 시각 req=요청번호 ... took=걸린시간 ...` 모양이고, 걸린 시간은 `850ms` 처럼 밀리초나 `1.2s` 처럼 초로 적혀 있습니다. 줄에는 `timeout=30s`, `retry=2s` 같은 다른 항목도 섞여 있고 위치가 일정하지 않습니다.\n\n`/srv/lab/slow.sh 로그파일` 을 만드세요. **걸린 시간이 1초를 넘는**(딱 1초는 아님) 요청의 번호(`req=` 뒤의 값)만 로그 순서대로 한 줄에 하나씩 출력합니다. 느린 요청이 없으면 아무것도 출력하지 않습니다. 채점은 새 로그로 합니다.',
     '`took=` 항목만 골라서 값의 끝이 `ms` 인지 `s` 인지에 따라 같은 단위로 맞춘 뒤 비교해야 합니다. 값을 단위 글자째로 숫자 비교하면 어떻게 되는지 먼저 확인해 보세요.',
     "cat > /srv/lab/slow.sh <<'EOF'\n#!/bin/bash\nawk '{\n  for (i = 1; i <= NF; i++) {\n    if ($i ~ /^req=/) id = substr($i, 5)\n    if ($i ~ /^took=/) {\n      v = substr($i, 6)\n      if (v ~ /ms$/) { sub(/ms$/, \"\", v); v = v / 1000 } else sub(/s$/, \"\", v)\n      if (v + 0 > 1) print id\n    }\n  }\n}' \"$1\"\nEOF\nbash /srv/lab/slow.sh /srv/lab/req.log\n\n# took= 로 시작하는 칸만 읽는다(timeout=·retry= 의 s 는 무시). ms 는 1000 으로 나눠 초로 맞춘 뒤 1 보다 클 때만 고른다. 1000ms 와 1s 는 정확히 1초라 느린 것이 아니다. 단위째로 비교하면 850ms 가 850 으로 읽혀 전부 느리다고 나온다",
     REQLOG,
     [chk('1초를 넘는 요청 번호만 순서대로 출력한다',
          FX6 + r"""perl -ne 'if (/req=(\S+).*?took=([0-9.]+)(ms|s)\b/) { $v = $2; $v /= 1000 if $3 eq "ms"; print "$1\n" if $v > 1 }' $f > /tmp/.chk_exp; bash /srv/lab/slow.sh $f > /tmp/.chk_out 2>/dev/null </dev/null; cmp -s /tmp/.chk_out /tmp/.chk_exp && [ "$(wc -l < /tmp/.chk_exp)" = 6 ]"""),
      chk('느린 요청이 없으면 아무것도 출력하지 않는다',
          FX6 + r"""grep -v -e "req=b$t" -e "req=d$t" -e "req=g$t" -e "req=i$t" -e "req=k$t" -e "req=n$t" $f > /tmp/.chk_rq2.log; bash /srv/lab/slow.sh /tmp/.chk_rq2.log > /tmp/.chk_out 2>/dev/null </dev/null; [ -f /srv/lab/slow.sh ] && [ ! -s /tmp/.chk_out ] && [ "$(wc -l < /tmp/.chk_rq2.log)" = 8 ]""")])
# 7
b.nt('로그에서 유효한 IPv4 주소만 중복 없이 뽑기',
     '`/srv/lab/clients.log` 에는 접속한 주소가 여러 모양으로 적혀 있습니다(문장 속, `주소:포트`, 대괄호 안 등). 그런데 `999.1.1.1` 처럼 IP 로 보이지만 아닌 숫자도 섞여 있습니다.\n\n`/srv/lab/valid_ips.sh 로그파일` 을 만드세요. 로그에서 **유효한 IPv4 주소**(점으로 이어진 정확히 네 개의 수, 각 수는 0~255)만 한 줄에 하나씩, **중복 없이** 출력합니다. 순서는 상관없습니다. 점으로 이어진 수가 네 개보다 많거나 적은 것, 더 긴 숫자의 일부, 뒤에 점이 이어지는 것은 주소가 아닙니다. 유효한 주소가 없으면 아무것도 출력하지 않습니다. 채점은 새 로그로 합니다.',
     '"네 개의 숫자가 점으로 이어진 것" 만 찾아서는 부족합니다. 앞뒤에 이어지는 글자를 어떻게 다룰지와, 찾은 뒤에 각 수의 범위를 따로 검사하는 방법을 생각해 보세요.',
     "cat > /srv/lab/valid_ips.sh <<'EOF'\n#!/bin/bash\nperl -ne 'while (/(?<![\\d.])(\\d{1,3}(?:\\.\\d{1,3}){3})(?![\\d.])/g) { print \"$1\\n\" unless grep { $_ > 255 } split /\\./, $1 }' \"$1\" | sort -u\nEOF\nbash /srv/lab/valid_ips.sh /srv/lab/clients.log\n\n# 숫자와 점으로 이어진 덩어리를 통째로 보고(앞뒤가 숫자나 점이면 더 긴 덩어리의 일부), 그 덩어리가 네 칸이면서 칸마다 255 이하일 때만 주소로 받는다. grep -Eo '[0-9]+(\\.[0-9]+)+' 로 덩어리를 뽑고 grep -E 로 옥텟 범위를 다시 거르는 방법도 된다",
     CLIENTS,
     [chk('유효한 주소만 중복 없이 뽑는다',
          FX7 + r"""bash /srv/lab/valid_ips.sh $f 2>/dev/null </dev/null | LC_ALL=C sort > /tmp/.chk_out; cmp -s /tmp/.chk_out /tmp/.chk_exp && [ "$(wc -l < /tmp/.chk_exp)" -ge 5 ]"""),
      chk('유효한 주소가 하나도 없으면 아무것도 출력하지 않는다',
          FX7 + r"""grep -e 999 -e 'short' -e 'ver ' -e bogus -e big -e long -e glue $f > /tmp/.chk_ip2.log; bash /srv/lab/valid_ips.sh /tmp/.chk_ip2.log > /tmp/.chk_out 2>/dev/null </dev/null; [ -f /srv/lab/valid_ips.sh ] && [ ! -s /tmp/.chk_out ] && [ "$(wc -l < /tmp/.chk_ip2.log)" = 7 ]""")])
# 8
b.nt('- 로 시작하는 파일이 든 업로드 폴더를 rm * 로 비우면',
     '`/srv/lab/purge.sh 폴더` 는 폴더 안으로 들어가 **바로 아래에 보이는 파일을 모두 지우고 하위 폴더는 그대로 두려는** 스크립트입니다. 그런데 사용자가 올린 파일 중에 `-rf`, `-i`, `--force` 처럼 이름이 `-` 로 시작하는 것이 섞여 있어서 `/srv/lab/upload` 에 써 보니 기대와 다르게 동작했습니다(이 폴더의 `sub` 안에는 지우면 안 되는 `keep.txt` 가 있습니다). 먼저 `ls -A /srv/lab/upload` 로 폴더 상태를 적어 두고 시도하세요.\n\n스크립트를 고쳐서, 어떤 폴더를 주어도 **그 폴더 바로 아래에 보이는 파일은 이름이 어떻든 모두 지우고, 하위 폴더와 그 안은 건드리지 않게** 하세요. 채점은 새 폴더로 합니다. 잘못 지워졌으면 환경 초기화로 되돌릴 수 있습니다.',
     '`cd` 한 뒤 `echo *` 로 셸이 `*` 를 무엇으로 펼치는지 보고, `rm` 에는 그 목록이 어떻게 보일지 생각해 보세요. 이름을 옵션으로 읽지 못하게 하는 방법이 둘 이상 있습니다.',
     "cat > /srv/lab/purge.sh <<'EOF'\n#!/bin/bash\ncd \"$1\" || exit 1\nfind . -maxdepth 1 -type f -delete\nEOF\nbash /srv/lab/purge.sh /srv/lab/upload\nls -A /srv/lab/upload\nls /srv/lab/upload/sub\n\n# 셸은 *를 먼저 --force -i -rf 'a b.txt' notes.md sub 로 펼쳐서 rm 에 넘기고, rm 은 앞의 세 이름을 옵션(-r -f)으로 읽는다. 그래서 파일 이름이 옵션 노릇을 하는 -rf 파일은 남고, 오히려 sub 폴더가 통째로 지워진다. find . -maxdepth 1 -type f -delete 는 이름이 어떻든 바로 아래의 파일만 골라 지우고 .upload 같은 숨김 파일도 지운다. rm -- * (옵션 끝 표시) 나 rm ./* (경로를 붙임)로도 -rf 같은 이름은 해결되지만, 이 둘은 * 가 점으로 시작하는 숨김 파일을 펼치지 않아 숨김 파일은 남고, 폴더 sub 를 지우지 못한다는 메시지도 낸다",
     UPLOAD,
     [chk('폴더 바로 아래의 파일이 이름과 상관없이 모두 지워진다',
          FX8 + r"""bash /srv/lab/purge.sh $d > /dev/null 2>&1 </dev/null; [ -z "$(find $d -maxdepth 1 -type f)" ]; r=$?; rm -rf $d; exit $r"""),
      chk('하위 폴더와 그 안의 파일은 그대로 남는다',
          FX8 + r"""bash /srv/lab/purge.sh $d > /dev/null 2>&1 </dev/null; [ -d $d/sub ] && [ "$(cat $d/sub/keep.txt 2>/dev/null)" = "$t" ] && [ -f "$d/sub/-rf" ]; r=$?; rm -rf $d; exit $r""")])

b.choice('grep 의 대괄호 패턴', '`audit.log` 에 `[WARN] disk`, `WARN: ok`, `a note`, `[INFO] up` 이 한 줄씩 들어 있습니다. `grep \'[WARN]\' audit.log` 는 어떤 줄을 출력할까요?', '3번 실습에서 `[WARN]` 을 센 값이 왜 예상과 달랐는지 떠올려 보세요.',
         ['`[WARN] disk` 와 `WARN: ok` 두 줄, `[INFO] up` 은 빠진다', '`[WARN] disk` 한 줄만, 대괄호까지 글자 그대로 같은 줄이다', '`[WARN] disk`, `WARN: ok`, `[INFO] up` 이 나온다', '`a note` 까지 네 줄이 모두, 괄호 속 글자는 무시된다'], 2,
         '대괄호는 "안에 적힌 글자 중 한 글자" 를 뜻하는 문자 집합입니다. `[WARN]` 은 `W`, `A`, `R`, `N` 중 한 글자가 든 줄에 맞아서 `[WARN] disk`, `WARN: ok` 뿐 아니라 `[INFO] up` (`INFO` 의 `N`) 도 나옵니다. `a note` 는 소문자뿐이라 빠집니다. 글자 그대로 찾으려면 `grep -F \'[WARN]\'` 또는 `grep \'\\[WARN\\]\'` 처럼 씁니다.')
b.fill('옵션의 끝을 알리는 표시', '폴더 안에서 `rm` 을 할 때, 이름이 `-rf` 인 파일도 옵션이 아니라 파일 이름으로 읽히게 하려고 합니다. 빈칸을 채우세요.', '8번 실습에서 고친 곳입니다. "여기서부터는 옵션이 아니다" 를 뜻하는 표시입니다.',
       'cd /srv/lab/upload && rm {0} *', ['--', '-', '-f', '-r', '-d'], [0],
       '`--` 는 "여기까지가 옵션이고 이 뒤는 모두 인자" 라는 표시입니다. 그래서 `*` 가 `-rf` 로 펼쳐져도 파일 이름으로 읽힙니다. `rm ./*` 처럼 경로를 붙여 `-` 로 시작하지 않게 해도 같은 효과입니다. `-f`·`-r`·`-d` 는 모두 옵션이고, 글자 하나 `-` 는 보통 표준 입력을 뜻합니다.')
b.order('dmesg 의 부팅 후 초를 시각으로 바꾸는 순서', 'OOM 으로 죽은 프로세스가 기록된 dmesg 줄(`[ 4521.33] ... Killed process ...`)이 **언제 일어난 일인지** 시계 시각으로 알아내려고 합니다. 각 단계는 앞 단계에서 나온 값을 써야 할 수 있습니다. 알맞은 순서로 놓으세요.', '앞 단계의 결과가 있어야 다음 단계를 할 수 있는지로 순서를 가려 보세요.',
        ['사건 줄 머리의 부팅 후 초를 부팅 시각에 더한다', '`date -u -d @초` 로 사람이 읽는 시각으로 바꾼다', '저장한 시각(epoch)과 uptime 초를 읽는다', '저장한 시각에서 uptime 을 빼 부팅 시각을 구한다', '변환한 사건 시각이 보고된 장애 시각과 맞는지 대조한다'], [2, 3, 0, 1, 4],
        'dmesg 의 초는 부팅 시점부터의 경과 시간이라 시계 시각을 알려면 부팅 시각이 필요합니다. 먼저 저장한 시각과 uptime 을 읽고, 저장한 시각에서 uptime 을 빼 부팅 시각을 구합니다. 거기에 줄 머리의 초를 더하면 그 사건의 epoch 이고, `date -u -d @` 로 읽을 수 있는 시각으로 바꿉니다. 마지막으로 변환한 시각이 보고된 장애 시각과 맞는지 대조합니다. 변환 결과가 있어야 대조할 수 있습니다.')

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    5: dict(file='/srv/lab/oom_times.sh', runs=['bash /srv/lab/oom_times.sh /srv/lab/dmesg.txt /srv/lab/capture.txt'], code=r'''
#!/bin/bash
. "$2"    # captured_at 과 uptime 이 변수로 들어온다
#[ 부팅한 시각(epoch 초)을 구한다. 소수점 아래를 버린 값은 ${uptime%%.*} 다
#> 저장한 시각에서 켜져 있던 시간을 빼면 부팅한 시각이다
#| boot=0
boot=$(( captured_at - ${uptime%%.*} ))
#]
grep 'Killed process' "$1" | while IFS= read -r line; do
  ts=${line#\[}; ts=${ts%%.*}; ts=${ts// /}        # 줄 머리의 초
  rest=${line#*Killed process }
  pid=${rest%% *}
  name=${rest#*\(}; name=${name%%)*}               # 괄호 안 전체
  #[ boot 와 ts 를 더한 시각을 date 로 바꾼다 (UTC, 모양은 +%F %T)
  #> date -d @초 가 epoch 초를 시계 시각으로 바꾼다. -u 는 UTC 로 보여 준다
  #| when=
  when=$(date -u -d @$((boot + ts)) '+%F %T')
  #]
  echo "$when $pid $name"
done
'''),
    6: dict(file='/srv/lab/slow.sh', runs=['bash /srv/lab/slow.sh /srv/lab/req.log'], end='took= 로 시작하는 칸만 읽으므로 timeout=30s, retry=2s 에 속지 않는다. 1000ms 와 1s 는 정확히 1초라 느린 것이 아니다', code=r'''
#!/bin/bash
awk '{
  id = ""; v = ""
  # 칸을 하나씩 보며 req= 와 took= 의 값만 꺼낸다
  for (i = 1; i <= NF; i++) {
    if ($i ~ /^req=/)  id = substr($i, 5)
    if ($i ~ /^took=/) v = substr($i, 6)
  }
  if (v == "") next
  #[ v 를 초로 맞춘다. 끝이 ms 면(v ~ /ms$/) 1000 으로 나누고, 아니면 그대로 숫자로 쓴다
  #> 단위가 다르면 비교할 수 없다. awk 에서 "850ms" + 0 은 앞의 숫자 850 만 읽는다
  #| s = 0
  if (v ~ /ms$/) s = (v + 0) / 1000
  else s = v + 0
  #]
  if (s > 1) print id
}' "$1"
'''),
    7: dict(file='/srv/lab/valid_ips.sh', runs=['bash /srv/lab/valid_ips.sh /srv/lab/clients.log'], end='주소 모양만 바로 찾으면 1.2.3.4.5 의 앞부분이나 더 긴 숫자의 일부까지 걸린다. 덩어리를 통째로 뽑은 뒤 검사하면 그런 실수가 없다', code=r'''
#!/bin/bash
# 숫자와 점으로 이어진 덩어리를 통째로 한 줄에 하나씩 뽑는다
grep -oE '[0-9.]+' "$1" | awk -F. '
#[ 점으로 나눈 칸이 정확히 네 개(NF == 4)인 줄만 남긴다. 아니면 next 로 건너뛴다
#> -F. 로 나누면 1.2.3.4 는 네 칸이다. 칸이 더 많거나 적으면 주소가 아니다
NF != 4 { next }
#]
{
  for (i = 1; i <= 4; i++) {
    #[ $i 가 빈칸이거나, 세 자리를 넘거나, 255 보다 크면 next 로 건너뛴다 (길이는 length)
    #> 모양이 맞아도 999.1.1.1 처럼 범위를 벗어나면 주소가 아니다
    if ($i == "" || length($i) > 3 || $i + 0 > 255) next
    #]
  }
  print
}' | sort -u
'''),
})

if __name__ == '__main__':
    preview(b)
