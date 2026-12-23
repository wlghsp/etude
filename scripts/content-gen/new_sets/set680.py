import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 680: 단원 53(운영 도구 한 줄씩: 성능·스케줄·sed·awk)의 짝 실습 4. /proc 표본의 두 시점 차이로 읽는 I/O·CPU, 부하·메모리 판정 스크립트, CPU 시간 한도 신호, nohup 출력 위치, sed -i.bak 되돌리기, awk 구분자 정규식 + 비율 보고.
# 비교한 기존 세트(리눅스 터미널 전체 + 같은 단원 퀴즈 162·165·173·177·269·270·272·273 + 형제 파일 641~677):
# - 642/652/668 의 좀비·renice·ulimit -n·vmstat 계산·ps --sort·/proc/PID/environ·nice 의 utime·cron 줄/다음 실행·date 계산·sed 구간/여러 -e/보류 공간·awk 합계/평균/NR==FNR 조인/-v 보고서와 겹치지 않게 골랐다.
# 1 diskstats: 548 은 iostat 샘플 출력을 읽는 것이고, 여기는 커널 원본 /proc/diskstats 두 장의 칸 번호와 차이를 직접 계산한다(읽기 횟수 함정, 파티션 중복).
# 2 loadavg: 162 퀴즈의 "loadavg 읽기"를 스크립트로 — 5분 평균 ÷ 코어 수 판정(인자 있으면 인자, 없으면 /proc 과 nproc).
# 3 meminfo: 162 의 free/available 퀴즈를 임계값 인자를 받는 알림 스크립트로(MemFree 가 아니라 MemAvailable 비율).
# 4 /proc/PID/stat: 668 은 nice 별 CPU 시간 비교(utime), 여기는 두 표본의 utime+stime 차이를 틱·간격으로 CPU% 로 바꾸고 이름에 공백이 든 comm 의 칸 밀림을 다룬다.
# 5 ulimit -t: 642 는 ulimit -n(열 수 있는 파일), 649/650/651 은 timeout(벽시계). 여기는 CPU 시간 소프트/하드 한도와 SIGXCPU trap.
# 6 nohup: 641/172·272 퀴즈는 HUP 무시·로그아웃 후 계속이고, 여기는 nohup.out 이 생기는 위치와 stdout·stderr 리다이렉트 함정을 /proc 의 SigIgn 으로 확인.
# 7 sed -i.bak: 652 는 한 파일에 -e 여러 개, 642 는 구간 s. 여기는 여러 파일 일괄 -i.bak 후 한 파일을 .bak 으로 되돌리기.
# 8 awk -F 정규식 + 비율: 641~677 의 awk 는 고정 구분자/합계/평균/조인이고, 여기는 섞인 구분자(; , |)와 sort|uniq -c 비율 보고(나눗셈, 한 자리 반올림).
# 학습자는 root (etude-linux, Ubuntu 22.04, awk=mawk). 체크는 본인 명령줄과 안 겹치게 [s]pin 처럼 쓴다. 이 세트는 LANG 에 의존하지 않는다.

CLEAN = "pkill -f '^(/bin/|/usr/bin/)?bash /srv/lab/' 2>/dev/null; rm -rf /srv/lab /tmp/*.txt /tmp/*.sh /tmp/.l* /tmp/.m* /tmp/.o* /tmp/.alt* /tmp/nohup.out /root/nohup.out /srv/nohup.out /nohup.out; mkdir -p /srv/lab"

DISK = CLEAN + r"""
cat > /srv/lab/ds1.txt <<'EOF'
   7       0 loop0 10 0 80 5 0 0 0 0 0 4 5 0 0 0 0 0 0
 252       0 vda 100000 800 2400000 90000 5000 1200 160000 7000 0 40000 97000 0 0 0 0 0 0
 252       1 vda1 99000 800 2380000 89000 4900 1200 158000 6900 0 39000 96000 0 0 0 0 0 0
 252      16 vdb 12000 300 400000 9000 90000 2000 3000000 80000 0 70000 89000 0 0 0 0 0 0
 252      17 vdb1 11900 300 399000 8900 89900 2000 2990000 79900 0 69000 88900 0 0 0 0 0 0
EOF
cat > /srv/lab/ds2.txt <<'EOF'
   7       0 loop0 10 0 80 5 0 0 0 0 0 4 5 0 0 0 0 0 0
 252       0 vda 108000 810 2464000 97000 5300 1250 170000 7300 0 45000 104000 0 0 0 0 0 0
 252       1 vda1 107000 810 2444000 96000 5200 1250 168000 7200 0 44000 103000 0 0 0 0 0 0
 252      16 vdb 12100 300 400800 9100 93500 2100 3200000 83000 0 75000 92000 0 0 0 0 0 0
 252      17 vdb1 12000 300 399800 9000 93400 2100 3190000 82900 0 74000 91900 0 0 0 0 0 0
EOF
"""

MEM = CLEAN + r"""
cat > /srv/lab/mem_a.txt <<'EOF'
MemTotal:        8000000 kB
MemFree:          200000 kB
MemAvailable:    5200000 kB
Buffers:          100000 kB
Cached:          4900000 kB
SwapTotal:       2000000 kB
SwapFree:        2000000 kB
EOF
cat > /srv/lab/mem_b.txt <<'EOF'
MemTotal:        8000000 kB
MemFree:          100000 kB
MemAvailable:     300000 kB
Buffers:           50000 kB
Cached:           200000 kB
SwapTotal:       2000000 kB
SwapFree:        1000000 kB
EOF
"""

STAT = CLEAN + r"""
echo '4242 (my worker) S 1 4242 4242 0 -1 4194560 1500 0 0 0 12000 3000 0 0 20 0 4 0 99999 123456789 5000 18446744073709551615 1 1 0 0 0 0 0 0 0 0 0 0 17 2 0 0 0 0 0' > /srv/lab/stat1.txt
echo '4242 (my worker) R 1 4242 4242 0 -1 4194560 1530 0 0 0 12250 3100 0 0 20 0 4 0 99999 123456789 5010 18446744073709551615 1 1 0 0 0 0 0 0 0 0 0 0 17 2 0 0 0 0 0' > /srv/lab/stat2.txt
"""

SPIN = CLEAN + r"""
cat > /srv/lab/spin.sh <<'EOF'
#!/bin/bash
trap 'echo cleaned >> /srv/lab/spin.log; exit 3' XCPU
echo "started soft_cpu=$(ulimit -S -t)" >> /srv/lab/spin.log
while :; do :; done
EOF
chmod +x /srv/lab/spin.sh; : > /srv/lab/spin.log
"""

NOHUP = CLEAN + r"""
cat > /srv/lab/job.sh <<'EOF'
#!/bin/bash
echo start
echo "SigIgn=$(awk '/SigIgn/{print $2}' /proc/$$/status)" > /srv/lab/job.sig
echo "warn: disk 91%" >&2
sleep 1
echo done
EOF
chmod +x /srv/lab/job.sh; mkdir -p /srv/lab/run; cd /srv/lab/run
"""

CONFS = CLEAN + r"""
mkdir -p /srv/lab/conf /srv/lab/.ref
for n in web api legacy; do printf '# managed by ops\nname=%s\nport=8080\ndebug=true\n' $n > /srv/lab/conf/$n.conf; done
cp /srv/lab/conf/*.conf /srv/lab/.ref/
"""

ACCESS = CLEAN + r"""
cat > /srv/lab/access.txt <<'EOF'
192.0.2.10;GET /index.html;200
192.0.2.11, GET /api/items , 500
192.0.2.12 | GET /api/users | 200
192.0.2.13;GET /missing;404
192.0.2.10, GET /index.html, 200
192.0.2.14 | GET /old | 404
192.0.2.15;GET /api/items;200
192.0.2.11 | GET /index.html | 200
192.0.2.16, GET /nope, 404
192.0.2.12;GET /api/users;200
192.0.2.17 | GET /api/pay | 500
192.0.2.10;GET /logo.png;200
192.0.2.18, GET /gone, 404
192.0.2.13 | GET /index.html | 200
192.0.2.19;GET /api/items;200
192.0.2.14, GET /api/users, 200
192.0.2.15 | GET /api/pay | 500
192.0.2.16;GET /index.html;200
192.0.2.17, GET /x, 404
192.0.2.18 | GET /index.html | 200
EOF
"""

b = SetBuilder(680, '운영 도구 손연습 4: /proc 표본 두 장으로 읽는 디스크·CPU, 부하·메모리 판정 스크립트, CPU 시간 한도, nohup 출력 위치, sed -i.bak 되돌리기, awk 비율 보고',
               '앞 단원에서 한 줄씩 읽어 본 성능·스케줄·sed·awk 를 터미널에서 직접 해 봅니다. /proc/diskstats 와 /proc/PID/stat 처럼 시각이 다른 표본 두 장의 차이로 초당 쓰기 횟수와 프로세스 CPU 사용률을 계산하고, 부하 평균과 MemAvailable 로 경보를 내는 스크립트를 만듭니다. 프로세스에 CPU 시간 한도를 걸어 정리 신호를 받게 하고, nohup 으로 띄운 작업의 출력이 엉뚱한 곳에 쌓이지 않게 하며, 여러 설정 파일을 -i.bak 으로 고친 뒤 한 파일만 되돌리고, 구분자가 섞인 로그에서 상태 코드별 비율 보고서를 만듭니다.',
               'linux', '리눅스', 53, 52, '📈',
               [{"title": "proc(5) - /proc/diskstats, /proc/PID/stat", "url": "https://man7.org/linux/man-pages/man5/proc.5.html"},
                {"title": "Kernel: I/O statistics fields", "url": "https://www.kernel.org/doc/html/latest/admin-guide/iostats.html"},
                {"title": "getrlimit(2) - RLIMIT_CPU", "url": "https://man7.org/linux/man-pages/man2/getrlimit.2.html"},
                {"title": "nohup(1)", "url": "https://man7.org/linux/man-pages/man1/nohup.1.html"},
                {"title": "GNU sed: Invoking sed (-i)", "url": "https://www.gnu.org/software/sed/manual/html_node/Invoking-sed.html"},
                {"title": "GNU awk: Field Separators", "url": "https://www.gnu.org/software/gawk/manual/html_node/Field-Separators.html"}], 3)

# 1
b.nt('디스크 표본 두 장으로 초당 쓰기 횟수 구하기',
     '`/srv/lab/ds1.txt` 와 `ds2.txt` 는 `/proc/diskstats` 를 **10초 간격**으로 두 번 떠 둔 것입니다. 각 줄은 `주번호 부번호 이름 읽기횟수 … ` 순서이고, **8번째 칸**이 지금까지 끝난 쓰기 횟수(누적)입니다.\n\n물리 디스크(`vda`, `vdb` 처럼 **이름이 숫자로 끝나지 않고** `vd` 로 시작하는 것)만 보고, 10초 동안 **초당 쓰기 횟수가 가장 큰 디스크**를 `/tmp/io.txt` 에 `이름 초당쓰기횟수` 한 줄로 저장하세요. (예: `vdz 12`)',
     '누적 값은 한 번 읽어서는 속도를 알 수 없고, 두 시점의 차이를 시간으로 나눠야 합니다. 두 파일을 한 번에 읽는 awk 패턴이 쓸모 있습니다.',
     "awk 'NR==FNR { if ($3 ~ /^vd[a-z]$/) w[$3]=$8; next }\n     $3 ~ /^vd[a-z]$/ { r=($8-w[$3])/10; if (r>best) { best=r; name=$3 } }\n     END { print name, best }' /srv/lab/ds1.txt /srv/lab/ds2.txt > /tmp/io.txt\ncat /tmp/io.txt\n\n# /proc/diskstats 의 칸: $4 읽기 완료, $8 쓰기 완료, $6 읽은 섹터, $10 쓴 섹터. 모두 부팅 이후 누적이라 (나중 - 먼저) ÷ 초 가 속도다.\n# vda 는 읽기가 많고 vdb 는 쓰기가 많다. vda1·vdb1 같은 파티션은 디스크와 같은 I/O 를 한 번 더 세므로 빼야 한다. 결과: vdb 350",
     DISK, [chk('결과 파일이 한 줄 있다', '[ "$(grep -c . /tmp/io.txt 2>/dev/null)" = 1 ]'),
            chk('초당 쓰기가 가장 큰 물리 디스크와 값이 맞다',
                'read n v rest < /tmp/io.txt; exp=$(awk \'NR==FNR { if ($3 ~ /^vd[a-z]$/) w[$3]=$8; next } $3 ~ /^vd[a-z]$/ { r=($8-w[$3])/10; if (r>best) { best=r; name=$3 } } END { print name, best }\' /srv/lab/ds1.txt /srv/lab/ds2.txt); '
                'en=${exp% *}; ev=${exp#* }; [ "$n" = "$en" ] && [ -z "$rest" ] && awk -v a="$v" -v b="$ev" \'BEGIN { d=a-b; if (d<0) d=-d; exit !(a!="" && d<0.05) }\'')])
# 2
b.nt('5분 부하를 코어 수로 나눠 판정하는 스크립트',
     '부하 평균(load average)은 코어 수와 같이 봐야 합니다. `/tmp/loadcheck.sh` 를 만드세요.\n\n- 첫 번째 인자: `/proc/loadavg` 모양의 파일 경로 (없으면 진짜 `/proc/loadavg`)\n- 두 번째 인자: 코어 수 (없으면 `nproc` 의 값)\n- **5분 평균 ÷ 코어 수** 가 **1 보다 크면** `OVERLOAD`, 아니면(1 이하) `OK` 를 한 줄 출력합니다.\n\n채점은 파일과 코어 수를 바꿔 가며 스크립트를 실행해 봅니다.',
     '`/proc/loadavg` 의 첫 세 칸이 1분·5분·15분 평균입니다. 쉘의 `$(( ))` 는 소수를 못 다루니 소수 나눗셈이 되는 도구를 쓰세요. 인자가 비었을 때의 기본값은 `${변수:-기본값}` 으로 줄 수 있습니다.',
     "cat > /tmp/loadcheck.sh <<'EOF'\nf=${1:-/proc/loadavg}\nc=${2:-$(nproc)}\nawk -v c=\"$c\" '{ print ($2 / c > 1) ? \"OVERLOAD\" : \"OK\" }' \"$f\"\nEOF\ncat /proc/loadavg; nproc\nbash /tmp/loadcheck.sh\necho '0.10 5.00 9.00 1/100 5' > /tmp/l.txt\nbash /tmp/loadcheck.sh /tmp/l.txt 4   # 5.00/4 = 1.25 → OVERLOAD\n\n# 1분 평균은 순간 치솟음이 섞이고 15분 평균은 이미 지난 일이라 판단에는 보통 5분 값을 쓴다. 코어가 4개면 부하 4.0 이 \"꽉 찬\" 것이다",
     CLEAN, [chk('스크립트가 있다', '[ -s /tmp/loadcheck.sh ]'),
             chk('파일만 주면 코어 수는 nproc 로 계산한다 (5분 값이 코어의 2배면 OVERLOAD, 절반이면 OK)',
                 'n=$(nproc); printf "0.01 %s.00 0.01 1/10 5\\n" $((n*2)) > /tmp/.l1; printf "%s.00 %s.50 %s.00 1/10 5\\n" $((n*5)) $((n/2)) $((n*5)) > /tmp/.l2; '
                 'bash /tmp/loadcheck.sh /tmp/.l1 > /tmp/.o1 2>/dev/null </dev/null; bash /tmp/loadcheck.sh /tmp/.l2 > /tmp/.o2 2>/dev/null </dev/null; '
                 '[ "$(cat /tmp/.o1)" = OVERLOAD ] && [ "$(cat /tmp/.o2)" = OK ]'),
             chk('코어 수 인자를 따르고 정확히 1 이면 OK 다',
                 'printf "0.10 2.50 9.00 1/100 5\\n" > /tmp/.l3; printf "9.00 4.00 9.00 1/100 5\\n" > /tmp/.l4; printf "9.00 4.01 9.00 1/100 5\\n" > /tmp/.l5; '
                 'bash /tmp/loadcheck.sh /tmp/.l3 2 > /tmp/.o1 2>/dev/null </dev/null; bash /tmp/loadcheck.sh /tmp/.l3 4 > /tmp/.o2 2>/dev/null </dev/null; '
                 'bash /tmp/loadcheck.sh /tmp/.l4 4 > /tmp/.o3 2>/dev/null </dev/null; bash /tmp/loadcheck.sh /tmp/.l5 4 > /tmp/.o4 2>/dev/null </dev/null; '
                 '[ "$(cat /tmp/.o1)" = OVERLOAD ] && [ "$(cat /tmp/.o2)" = OK ] && [ "$(cat /tmp/.o3)" = OK ] && [ "$(cat /tmp/.o4)" = OVERLOAD ]'),
             chk('인자 없이도 진짜 /proc/loadavg 로 한 단어를 출력한다',
                 'bash /tmp/loadcheck.sh > /tmp/.o1 2>/dev/null </dev/null; [ "$(grep -cx -e OK -e OVERLOAD /tmp/.o1)" = 1 ] && [ "$(grep -c . /tmp/.o1)" = 1 ]')])
# 3
b.nt('MemAvailable 비율로 경보 내는 스크립트',
     '`/tmp/memcheck.sh` 를 만드세요. 첫 번째 인자는 **임계값(%)**, 두 번째 인자는 `/proc/meminfo` 모양의 파일입니다(없으면 진짜 `/proc/meminfo`).\n\n전체 메모리(`MemTotal`) 대비 **쓸 수 있는 메모리(`MemAvailable`)** 의 비율이 임계값보다 **작으면** `ALERT`, 아니면 `OK` 를 한 줄 출력합니다. 연습 파일은 `/srv/lab/mem_a.txt`, `mem_b.txt` 입니다. 채점은 임계값과 파일을 바꿔 가며 실행해 봅니다.',
     '`MemFree` 는 캐시로 쓰이는 메모리를 "쓰는 중"으로 세므로 여유 판단에는 맞지 않습니다. 줄 이름으로 값을 골라 나누는 awk 가 편합니다. 칸 이름 뒤에 콜론이 붙어 있습니다.',
     "cat > /tmp/memcheck.sh <<'EOF'\nawk -v t=\"$1\" '/^MemTotal:/ {total=$2} /^MemAvailable:/ {avail=$2}\n  END { print (avail * 100 / total < t) ? \"ALERT\" : \"OK\" }' \"${2:-/proc/meminfo}\"\nEOF\nbash /tmp/memcheck.sh 20 /srv/lab/mem_a.txt   # 5200000/8000000 = 65% → OK\nbash /tmp/memcheck.sh 80 /srv/lab/mem_a.txt   # 65 < 80 → ALERT\nbash /tmp/memcheck.sh 5 /srv/lab/mem_b.txt    # 3.75% → ALERT\n\n# mem_a 는 MemFree 가 2.5% 뿐이지만 캐시를 되돌려 받으면 65% 를 쓸 수 있다. MemFree 로 판단하면 멀쩡한 서버에 경보가 울린다",
     MEM, [chk('스크립트가 있다', '[ -s /tmp/memcheck.sh ]'),
           chk('캐시가 큰 서버(MemFree 는 작고 MemAvailable 은 큼)는 임계값 20 에서 OK, 80 에서 ALERT',
               'bash /tmp/memcheck.sh 20 /srv/lab/mem_a.txt > /tmp/.o1 2>/dev/null </dev/null; bash /tmp/memcheck.sh 80 /srv/lab/mem_a.txt > /tmp/.o2 2>/dev/null </dev/null; '
               '[ "$(cat /tmp/.o1)" = OK ] && [ "$(cat /tmp/.o2)" = ALERT ]'),
           chk('실제로 부족한 서버는 임계값에 따라 갈린다 (3.75% 기준, 20% 정확히 같으면 OK)',
               'bash /tmp/memcheck.sh 5 /srv/lab/mem_b.txt > /tmp/.o1 2>/dev/null </dev/null; bash /tmp/memcheck.sh 3 /srv/lab/mem_b.txt > /tmp/.o2 2>/dev/null </dev/null; bash /tmp/memcheck.sh 4 /srv/lab/mem_b.txt > /tmp/.o4 2>/dev/null </dev/null; '
               'sed "s/^MemAvailable:.*/MemAvailable:    1600000 kB/" /srv/lab/mem_a.txt > /tmp/.m3; bash /tmp/memcheck.sh 20 /tmp/.m3 > /tmp/.o3 2>/dev/null </dev/null; '
               '[ "$(cat /tmp/.o1)" = ALERT ] && [ "$(cat /tmp/.o2)" = OK ] && [ "$(cat /tmp/.o3)" = OK ] && [ "$(cat /tmp/.o4)" = ALERT ]'),
           chk('파일 없이 부르면 진짜 /proc/meminfo 를 읽는다',
               'bash /tmp/memcheck.sh 0 > /tmp/.o1 2>/dev/null </dev/null; bash /tmp/memcheck.sh 101 > /tmp/.o2 2>/dev/null </dev/null; [ "$(cat /tmp/.o1)" = OK ] && [ "$(cat /tmp/.o2)" = ALERT ]')])
# 4
b.nt('/proc/PID/stat 두 장으로 CPU 사용률 구하기',
     '`/srv/lab/stat1.txt` 와 `stat2.txt` 는 프로세스 4242 의 `/proc/4242/stat` 을 **5초 간격**으로 두 번 떠 둔 것입니다. 시간 단위(틱)는 **초당 100** 입니다.\n\n`utime`(사용자 모드, 14번째 칸) 과 `stime`(커널 모드, 15번째 칸) 의 합이 CPU 를 쓴 시간입니다. 5초 동안의 **CPU 사용률(%)** 을 계산해 `/tmp/cpu.txt` 에 숫자만 저장하세요. (100% 는 코어 1개를 꽉 쓴 것)\n\n주의: 이 프로세스의 이름(두 번째 칸)에는 **공백이 들어** 있습니다.',
     '"칸 번호"가 어긋나는 이유를 먼저 확인해 보세요(`cat` 으로 줄을 읽어 보면 보입니다). 이름을 감싼 닫는 괄호 뒤부터 세면 안전합니다. 틱은 초 단위가 아니라는 점에 유의하세요.',
     "# 닫는 괄호 뒤부터 자르면 14번째 칸이 $12, 15번째 칸이 $13 이 된다\nu1=$(sed 's/.*) //' /srv/lab/stat1.txt | awk '{print $12+$13}')\nu2=$(sed 's/.*) //' /srv/lab/stat2.txt | awk '{print $12+$13}')\nawk -v a=$u1 -v b=$u2 'BEGIN { print (b-a) / 100 / 5 * 100 }' > /tmp/cpu.txt\ncat /tmp/cpu.txt\n\n# 이름에 공백이 있으면 \"(my worker)\" 가 두 칸으로 갈려 $14 가 utime 이 아니라 cmajflt 가 된다. 이름은 마지막 ) 로 끝나므로 그 뒤부터 센다. (350틱 ÷ 100 ÷ 5초 = 0.7 코어 = 70%)",
     STAT, [chk('결과 파일이 있다', '[ -s /tmp/cpu.txt ]'),
            chk('utime+stime 차이로 계산한 값(공백 든 이름 보정)과 같다',
                'a=$(sed "s/.*) //" /srv/lab/stat1.txt | awk \'{print $12+$13}\'); b=$(sed "s/.*) //" /srv/lab/stat2.txt | awk \'{print $12+$13}\'); '
                'v=$(tr -d "% \\n" < /tmp/cpu.txt); awk -v a=$a -v b=$b -v v="$v" \'BEGIN { e=(b-a)/5; d=v-e; if (d<0) d=-d; exit !(v!="" && d<0.05) }\'')])
# 5
b.nt('CPU 시간 한도를 걸고 스스로 정리하게 하기',
     '`/srv/lab/spin.sh` 는 CPU 를 계속 태우는 작업입니다. 이 스크립트는 **CPU 시간 한도 신호(SIGXCPU)** 를 받으면 `/srv/lab/spin.log` 에 `cleaned` 를 남기고 **종료 코드 3** 으로 끝나도록 만들어져 있습니다.\n\n작업이 CPU 를 **합쳐서 2초** 쓰면 그 신호를 받아 정리하고 끝나도록 **CPU 시간 한도를 걸어** 한 번 실행하고, 끝난 뒤의 종료 코드를 `/tmp/rc.txt` 에 저장하세요. (현재 쉘에는 한도를 남기지 마세요. 그 뒤 쉘에서 일을 할 수 없게 됩니다)',
     '한도 값은 소프트와 하드 두 가지이고, 옵션 없이 쓰면 둘 다 바뀝니다. 소프트 한도에 닿으면 신호를 받고, 하드 한도에 닿으면 곧바로 죽습니다. 한도를 건 쉘 안에서 실행한 뒤 `$?` 를 읽으세요.',
     "(ulimit -S -t 2; bash /srv/lab/spin.sh); echo $? > /tmp/rc.txt\ncat /tmp/rc.txt /srv/lab/spin.log\n\n# ( ) 서브쉘 안에서만 한도를 걸어 현재 쉘은 그대로다. -S 는 소프트 한도만 바꾼다.\n# ulimit -t 2 (옵션 없음) 는 소프트·하드가 모두 2초라 하드 한도에서 바로 KILL(137)로 죽어 정리할 틈이 없다. 소프트만 걸면 XCPU 를 먼저 받는다. timeout 은 CPU 가 아니라 흘러간 시간을 잰다",
     SPIN, [chk('CPU 시간 한도가 걸린 채 실행됐다', 'grep -Eq "^started soft_cpu=2$" /srv/lab/spin.log'),
            chk('신호를 받아 정리했다', 'grep -qx cleaned /srv/lab/spin.log'),
            chk('종료 코드 3 을 저장했다', '[ "$(tr -d " \\n" < /tmp/rc.txt)" = 3 ]'),
            chk('작업이 더 돌고 있지 않다', '! pgrep -f "[s]pin.sh" >/dev/null')])
# 6
b.nt('nohup.out 을 만들지 않고 로그로 받기',
     '`/srv/lab/job.sh` 는 시작 메시지와 경고(오류 출력)와 끝 메시지를 내는 1초짜리 작업입니다.\n\n로그아웃해도 끊기지 않도록 **nohup** 으로 **백그라운드에서** 실행하되, 출력(일반 출력과 오류 출력 **모두**)은 `/srv/lab/job.log` 에 쌓고(두 출력 모두 리다이렉트로 직접 보내세요. nohup 의 자동 처리에 맡기지 마세요), 어느 폴더에서 실행하든 **`nohup.out` 이 생기지 않게** 하세요.',
     'nohup 은 출력을 리다이렉트하지 않으면 기본 파일에 쌓습니다. 오류 출력도 같은 곳으로 가게 하는 방법은 리다이렉트 편에서 본 그것입니다. 작업은 1초 걸리니 끝난 뒤 로그를 확인하세요.',
     "nohup /srv/lab/job.sh > /srv/lab/job.log 2>&1 &\nsleep 2\ncat /srv/lab/job.log\nls nohup.out /nohup.out 2>&1\n\n# 표준 출력이 터미널이면 nohup 은 현재 폴더의 nohup.out 에 쌓는다(쓸 수 없으면 홈 폴더). 직접 > 로 돌리면 nohup.out 은 생기지 않는다. 오류 출력은 2>&1 로 같은 파일에 합친다\n# job.sh 가 남긴 /srv/lab/job.sig 의 SigIgn 비트가 SIGHUP 무시(nohup 의 효과)를 보여 준다",
     NOHUP, [chk('로그에 시작·경고·끝 메시지가 모두 있다',
                 'i=0; while [ $i -lt 25 ]; do grep -qx done /srv/lab/job.log 2>/dev/null && break; sleep 0.2; i=$((i+1)); done; '
                 'grep -qx start /srv/lab/job.log && grep -qx "warn: disk 91%" /srv/lab/job.log && grep -qx done /srv/lab/job.log'),
             chk('SIGHUP 을 무시하는 상태로 실행됐다', 'v=$(sed "s/^SigIgn=//" /srv/lab/job.sig 2>/dev/null | tail -c 2); case "$v" in *[13579bdfBDF]) true ;; *) false ;; esac'),
             chk('어디에도 nohup.out 이 없다', '[ -z "$(find / -xdev -name nohup.out -not -path "/proc/*" 2>/dev/null)" ]')])
# 7
b.nt('여러 설정 파일을 -i.bak 으로 고치고 한 파일만 되돌리기',
     '`/srv/lab/conf` 의 `web.conf`, `api.conf`, `legacy.conf` 모두에서 `port=8080` 을 `port=9090` 으로, `debug=true` 를 `debug=false` 로 바꾸려 합니다. 되돌릴 수 있도록 **sed 한 번**으로 세 파일을 고치되 각 파일의 **원본을 `.bak` 으로 남기세요**.\n\n고친 뒤에 확인해 보니 `legacy.conf` 는 옛 시스템이 8080 고정이라 바꾸면 안 되는 파일이었습니다. 방금 남긴 백업을 이용해 `legacy.conf` 만 **원래대로 되돌리세요**. 나머지 두 파일은 바뀐 채, 그 둘의 `.bak` 은 원본 그대로 남아 있어야 합니다.',
     '`sed -i` 에는 백업 파일을 남기는 옵션 형태가 있습니다(`man sed`). 백업은 고치기 "전"의 내용이어야 합니다.',
     "cd /srv/lab/conf\nsed -i.bak -e 's/^port=8080$/port=9090/' -e 's/^debug=true$/debug=false/' *.conf\nls\ndiff legacy.conf.bak legacy.conf\nmv legacy.conf.bak legacy.conf\ngrep -H port= *.conf\n\n# -i 와 .bak 은 붙여 써야 한다(-i .bak 은 \".bak\" 을 스크립트로 읽는다). *.conf 는 sed 가 실행되기 전에 펼쳐지므로 sed 가 만든 .bak 파일은 이번 목록에 들어가지 않는다\n# 되돌리기: mv(또는 cp) legacy.conf.bak legacy.conf",
     CONFS, [chk('web·api 는 포트와 debug 값이 바뀌었고 다른 줄은 그대로다',
                'for n in web api; do sed -e "s/^port=8080\\$/port=9090/" -e "s/^debug=true\\$/debug=false/" /srv/lab/.ref/$n.conf > /tmp/.m1; cmp -s /tmp/.m1 /srv/lab/conf/$n.conf || exit 1; done'),
            chk('web·api 의 .bak 이 원본 그대로 있다', 'for n in web api; do cmp -s /srv/lab/.ref/$n.conf /srv/lab/conf/$n.conf.bak || exit 1; done'),
            chk('legacy.conf 는 원본과 똑같다', 'cmp -s /srv/lab/.ref/legacy.conf /srv/lab/conf/legacy.conf')])
# 8
b.nt('구분자가 섞인 로그의 상태 코드 비율 보고',
     '여러 서버에서 모은 접근 기록 `/srv/lab/access.txt` 는 칸을 나누는 기호가 **줄마다 섞여** 있습니다(`;` `,` `|` 중 하나이고, 앞뒤에 공백이 있을 수도 없을 수도 있음). 한 줄은 `IP 구분자 요청 구분자 상태코드` 순서입니다.\n\n`/tmp/share.sh 파일` 을 만드세요. 주어진 파일에서 **상태 코드별 건수와 비율**을 `상태코드 건수 비율%` 형식(비율은 소수 첫째 자리까지, 예: `418 7 35.0%`)으로 **건수가 많은 순서**로 한 줄씩 출력합니다. 비율은 전체 줄 수 기준입니다.\n\n채점은 이 파일과, 숫자가 다른 다른 파일에도 스크립트를 실행해 봅니다.',
     '구분자가 여러 모양이면 awk 의 `-F` 에 정규식(문자 모음 `[ ]` 과 앞뒤 공백)을 줄 수 있습니다. 셈은 배열에 모으거나, 상태 코드 칸을 뽑아 `sort | uniq -c` 한 결과를 awk 로 한 번 더 가공해도 됩니다.',
     "cat > /tmp/share.sh <<'EOF'\nawk -F' *[;,|] *' '{ n[$3]++; t++ } END { for (s in n) printf \"%s %d %.1f%%\\n\", s, n[s], n[s] * 100 / t }' \"$1\" | sort -k2,2nr\nEOF\nbash /tmp/share.sh /srv/lab/access.txt\n\n# -F' *[;,|] *' 는 \"공백 0개 이상 + ; , | 중 하나 + 공백 0개 이상\" 으로 칸을 나눈다. 요청(GET /api/items)에는 공백이 있지만 구분 기호가 아니라 한 칸으로 남는다\n# 다른 방법: sed 로 구분자를 하나로 통일한 뒤 cut | sort | uniq -c | sort -rn | awk. 결과: 200 12 60.0% / 404 5 25.0% / 500 3 15.0%",
     ACCESS, [chk('스크립트가 있다', '[ -s /tmp/share.sh ]'),
              chk('연습 파일의 결과가 맞다',
                  'bash /tmp/share.sh /srv/lab/access.txt > /tmp/.o1 2>/dev/null </dev/null; '
                  'sed "s/ *[;,|] */\\t/g" /srv/lab/access.txt | cut -f3 | sort | uniq -c | sort -k1,1nr | awk \'{ t[NR]=$2; c[NR]=$1; s+=$1 } END { for (i=1;i<=NR;i++) printf "%s %d %.1f%%\\n", t[i], c[i], c[i]*100/s }\' > /tmp/.o2; cmp -s /tmp/.o1 /tmp/.o2'),
              chk('다른 파일(건수가 다른 파일)도 같은 규칙으로 처리한다',
                  'printf "192.0.2.1;GET /a;301\\n192.0.2.2 | GET /b | 301\\n192.0.2.3, GET /c, 301\\n192.0.2.4;GET /d;200\\n192.0.2.5 | GET /e | 200\\n192.0.2.6, GET /f, 503\\n" > /tmp/.alt1.txt; '
                  'bash /tmp/share.sh /tmp/.alt1.txt > /tmp/.o1 2>/dev/null </dev/null; printf "301 3 50.0%%\\n200 2 33.3%%\\n503 1 16.7%%\\n" > /tmp/.o2; cmp -s /tmp/.o1 /tmp/.o2')])
# 9
b.choice('nohup.out 은 어디에 생기나', '터미널에서 `cd /var/tmp` 한 뒤 출력을 리다이렉트하지 않고 `nohup ./batch.sh &` 를 실행했습니다. 맞는 설명은?', '6번 실습에서 nohup.out 이 어디에 쌓이는지, 무엇이 기준인지 떠올려 보세요.',
         ['현재 폴더(/var/tmp)에 nohup.out 이 생긴다', '스크립트가 있는 폴더에 nohup.out 이 생긴다', '/var/log/nohup.out 에 쌓인다', '출력은 버려지고 파일이 만들어지지 않는다'], 0,
         'nohup 은 표준 출력이 터미널이면 현재 작업 폴더의 nohup.out 에 이어 씁니다(그 폴더에 쓸 수 없으면 홈 폴더). 스크립트 위치와는 관계가 없습니다. 파일이 여기저기 생기는 것을 막으려면 > 로 직접 로그 파일을 정하고 2>&1 로 오류 출력도 함께 보냅니다.')
# 10
b.fill('여유 메모리 줄', '메모리 경보 스크립트에서 "새 프로그램이 쓸 수 있는 메모리"의 추정치(캐시 중 회수할 수 있는 것을 포함)를 `/proc/meminfo` 에서 뽑으려고 합니다. 빈칸을 채우세요.', '3번 실습에서 MemFree 대신 쓴 줄입니다.',
       "awk '/^{0}:/ {print $2}' /proc/meminfo", ['MemAvailable', 'MemFree', 'Cached', 'Buffers', 'SwapFree'], [0],
       'MemAvailable 은 커널이 "프로그램이 새로 요청해도 줄 수 있다"고 추정한 양으로, 회수 가능한 캐시를 포함합니다. MemFree 는 아무도 쓰지 않는 메모리만 세서 캐시가 큰 건강한 서버에서도 작게 보입니다. Cached·Buffers 는 일부분일 뿐이고 SwapFree 는 스왑 영역입니다.')
# 11
b.order('두 표본으로 프로세스 CPU 사용률 계산하기', '`/proc/PID/stat` 의 누적 CPU 시간으로 사용률을 구합니다. 표본을 뜨고 계산하는 순서대로 놓으세요.', '누적 값 하나만으로는 속도를 알 수 없었습니다.',
        ['두 시점의 (utime+stime) 차이를 틱 수(초당 100)와 간격(초)으로 나눠 퍼센트로 바꾼다', '정해 둔 간격(예: 5초)만큼 기다린다', '두 번째로 같은 파일에서 utime 과 stime 을 읽는다', '이름의 닫는 괄호 뒤에서 utime 과 stime 을 읽어 첫 번째 표본으로 저장한다'], [3, 1, 2, 0],
        '누적 값은 처음 읽은 값을 기억해 두고, 일정 시간 뒤 다시 읽어 차이를 내야 속도가 됩니다. 계산은 두 번째 표본까지 얻은 뒤에 합니다: (틱 차이 ÷ 100) ÷ 간격(초) × 100. top·ps 의 CPU% 도 같은 원리입니다(ps 는 프로세스 수명 전체 평균).')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 디스크 줄만 골라 두 표본을 견준다. 8번째 칸이 쓰기 횟수다
grep -E ' vd[a-z] ' /srv/lab/ds1.txt /srv/lab/ds2.txt

# 늘어난 만큼을 10초로 나눈다. 앞이 vda, 뒤가 vdb 다
echo $(( (5300 - 5000) / 10 )) $(( (93500 - 90000) / 10 ))
echo 'vdb 350' > /tmp/io.txt

# 값은 모두 부팅 뒤로 쌓인 누적이라 한 번 본 수로는 속도를 알 수 없다. vda1 같은 파티션은 디스크와 같은 일을 한 번 더 센 것이라 뺀다''',
    4: '''# 이름 (my worker) 이 두 칸으로 갈려 보인다. 닫는 괄호 뒤부터 세면 S 가 3번째 칸이다
cat /srv/lab/stat1.txt
cat /srv/lab/stat2.txt

# 14·15번째 값은 첫 표본에서 12000 과 3000, 둘째 표본에서 12250 과 3100 이다. 늘어난 틱을 초당 100틱, 5초로 나눠 백분율로 만든다
echo $(( (12250 + 3100 - 12000 - 3000) * 100 / (100 * 5) )) > /tmp/cpu.txt
cat /tmp/cpu.txt

# awk 로 $14 를 바로 꺼내면 이름의 공백 때문에 한 칸씩 밀린 값이 나온다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    3: dict(file='/tmp/memcheck.sh', runs=['bash /tmp/memcheck.sh 20 /srv/lab/mem_a.txt', 'bash /tmp/memcheck.sh 80 /srv/lab/mem_a.txt', 'bash /tmp/memcheck.sh 5 /srv/lab/mem_b.txt'], end='mem_a 는 MemFree 가 2.5% 뿐이지만 65% 를 쓸 수 있다. MemFree 로 판단하면 멀쩡한 서버에 경보가 울린다', code=r'''
#!/bin/bash
limit=$1
file=${2:-/proc/meminfo}        # 둘째 인자가 없으면 진짜 파일
#[ 전체(MemTotal)와 쓸 수 있는(MemAvailable) 값을 total 과 avail 에 담는다. awk 로 첫 칸이 맞는 줄의 $2 를 꺼낸다
#> MemFree 는 캐시를 뺀 값이라 늘 작다. 실제로 쓸 수 있는 양은 MemAvailable 이다
#| total=1; avail=1
total=$(awk '$1 == "MemTotal:" {print $2}' "$file")
avail=$(awk '$1 == "MemAvailable:" {print $2}' "$file")
#]
#[ avail 의 비율이 limit 보다 작으면 ALERT, 아니면 OK 를 출력한다. avail * 100 과 total * limit 을 견준다
#> 셸은 소수를 계산하지 못한다. 나누지 않고 곱해서 견주면 정확하다
if [ $(( avail * 100 )) -lt $(( total * limit )) ]; then echo ALERT; else echo OK; fi
#]
'''),
})

if __name__ == '__main__':
    preview(b)
