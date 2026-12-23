import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 649: 단원 55(쉘 스크립트와 작업 제어)의 짝 실습. 퀴즈로만 본 timeout 종료 코드(124/137), until, case, set -x, kill -0, cat -A, base64, source 를 직접 해 본다.
# 비교한 기존 세트: 리눅스 터미널 전체(1~3 기초, 15·16 로그/장애, 17·335 스크립트 기초(인자·if·for·while·set -e·함수), 21 별칭·tee·diff, 34·35 파이프·for·while read,
#   44·347 find/xargs, 50·350 변수·export·source(설정 파일에 PATH 적기), 229 pgrep·kill, 370 diff·cmp, 382 systemd, 479 "$@"·shift·getopts·set -eu·배열·read·local·trap EXIT).
# 새 각도: (1) timeout 으로 멈춘 명령의 종료 코드 124 와, TERM 을 무시하는 프로세스를 -k 로 끝내 얻는 137.
#   (2) until 과 지수 백오프(1·2·4초)로 불안정한 명령 재시도 — 479 의 set -eu·trap 과 다르게 "시도 횟수 제한과 대기"가 핵심.
#   (3) case 로 start|stop|status 를 처리하는 PID 파일 서비스 스크립트 — 229 의 kill/pgrep 은 명령 한 줄, 여기는 스크립트 설계.
#   (4) set -x(bash -x) 로 공백이 든 경로에서 깨지는 스크립트를 디버깅하고 고치기.
#   (5) xargs -P 와 -I 로 같은 작업을 병렬 실행하고 걸린 시간으로 병렬 여부 확인 (347 의 xargs 는 -n1·-0 위주).
#   (6) kill -0 으로 PID 파일의 낡은 서비스 찾기 (229 는 이름→PID, 여기는 PID 파일→생존 여부).
#   (7) cat -A/grep 으로 CRLF 줄을 찾아 고치고 source 가능하게 만들기 (350 의 source 는 정상 파일).
#   (8) base64 로 풀어 600 권한 .env 를 만들고, 값에 공백이 있어도 안전하게 source(set -a)로 자식 프로세스에 넘기기 (50·350 의 export 는 단순 값).
#   115(동시성 상황집)의 재시도 루프는 최대 5번·1초 고정 간격이고, 651 은 재시도를 다루지 않는다. 여기는 until + 2배씩 늘리는 백오프 + 종료 코드·호출 횟수·경과 시간 채점이라 다르다.
# 학습자는 root (etude-linux, Ubuntu 22.04). 프로세스 확인은 PID 파일이나 앵커 패턴(^...bash /srv/lab/...)과 [x]yz 방식으로 한다.

CLEAN = ("for f in /srv/lab/*.pid /srv/lab/run/*.pid; do kill $(cat $f) 2>/dev/null; done; "
         "pkill -f '^(/bin/|/usr/bin/)?bash /srv/lab/' 2>/dev/null; "
         "rm -rf /srv/lab /tmp/*.txt /tmp/*.out; mkdir -p /srv/lab")

TIMEOUT = CLEAN + r"""
cat > /srv/lab/slow.sh <<'EOF'
#!/bin/bash
echo started >> /srv/lab/slow.log
sleep 30
echo finished >> /srv/lab/slow.log
EOF
cat > /srv/lab/stubborn.sh <<'EOF'
#!/bin/bash
trap '' TERM
echo started >> /srv/lab/stubborn.log
while true; do sleep 1; done
EOF
chmod +x /srv/lab/slow.sh /srv/lab/stubborn.sh"""

RETRY = CLEAN + r"""
cat > /srv/lab/flaky.sh <<'EOF'
#!/bin/bash
n=$(cat /srv/lab/count 2>/dev/null || echo 0)
n=$((n+1))
echo $n > /srv/lab/count
[ "$n" -ge "${OK_AT:-3}" ]
EOF
chmod +x /srv/lab/flaky.sh"""

SVC = CLEAN + r"""
cat > /srv/lab/daemon.sh <<'EOF'
#!/bin/bash
trap 'exit 0' TERM
while true; do sleep 1 & wait $!; done
EOF
chmod +x /srv/lab/daemon.sh"""

DEBUG = CLEAN + r"""
mkdir -p "/srv/lab/in box"
echo 10 > "/srv/lab/in box/a.csv"; echo 20 > "/srv/lab/in box/b.csv"; echo 30 > "/srv/lab/in box/c.csv"
cat > /srv/lab/sum.sh <<'EOF'
#!/bin/bash
DIR="/srv/lab/in box"
total=0
for f in $(ls $DIR/*.csv); do
  total=$((total + $(cat $f)))
done
echo $total > /srv/lab/total.txt
EOF"""

PARALLEL = CLEAN + r"""
printf 'alpha\nbeta\ngamma\ndelta\nepsilon\nzeta\n' > /srv/lab/hosts.txt
cat > /srv/lab/probe.sh <<'EOF'
#!/bin/bash
s=$(date +%s)
sleep 2
e=$(date +%s)
echo "$1 $s $e $(printf '%s' "$1:$s:$e:lab" | cksum | cut -d' ' -f1)" >> /srv/lab/times.log
EOF
chmod +x /srv/lab/probe.sh"""

ALIVE = CLEAN + r"""
mkdir -p /srv/lab/run
printf 'db\nweb\ncache\nqueue\nsearch\n' > /srv/lab/services.txt
for n in db web; do setsid sleep 600 </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/run/$n.pid; done
for n in cache queue; do sleep 600 </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/run/$n.pid; kill $!; wait $! 2>/dev/null; done
sleep 1; true"""

CRLF = CLEAN + r"""
printf 'HOST=db.example.com\r\nPORT=5432\r\n# primary\nNAME=orders\r\n' > /srv/lab/app.env"""

SECRET = CLEAN + r"""
printf "DB_USER=app\nDB_PASS='p@ss word 1'\n" | base64 > /srv/lab/db.env.b64
cat > /srv/lab/connect.sh <<'EOF'
#!/bin/bash
echo run >> /srv/lab/connect.runs
echo "user=$DB_USER pass=$DB_PASS" > /srv/lab/connect.out
EOF
chmod +x /srv/lab/connect.sh"""

SVCCL = "pkill -f '^(/bin/|/usr/bin/)?bash /srv/lab/daemon.sh' 2>/dev/null; rm -f /srv/lab/daemon.pid; sleep 0.3; "
SVCSTART = "bash /srv/lab/svc.sh start </dev/null >/dev/null 2>&1; sleep 0.5; "

b = SetBuilder(649, '쉘 스크립트와 작업 제어 손연습: timeout 종료 코드, until 재시도, case 서비스 스크립트, set -x 디버깅, xargs -P, kill -0, CRLF 정리, base64 와 source',
               '앞 단원에서 퀴즈로 읽어 본 쉘 스크립트와 작업 제어 도구를 터미널에서 직접 써 봅니다. 멈춘 명령을 timeout 으로 끊어 종료 코드 124·137 을 확인하고, until 과 대기 시간을 두 배씩 늘리는 재시도 스크립트를 쓰고, case 로 start·stop·status 를 처리하는 서비스 스크립트를 만들고, set -x 로 공백 경로 버그를 찾아 고치고, xargs -P 로 병렬 실행하고, kill -0 으로 죽은 서비스를 찾고, CRLF 가 섞인 설정 파일을 고치고, base64 로 푼 비밀 파일을 안전하게 source 합니다.',
               'linux', '리눅스', 55, 69, '🧰',
               [{"title": "timeout(1)", "url": "https://man7.org/linux/man-pages/man1/timeout.1.html"},
                {"title": "Bash Reference Manual - Looping Constructs / Conditional Constructs", "url": "https://www.gnu.org/software/bash/manual/bash.html#Looping-Constructs"},
                {"title": "kill(1)", "url": "https://man7.org/linux/man-pages/man1/kill.1.html"},
                {"title": "xargs(1)", "url": "https://man7.org/linux/man-pages/man1/xargs.1.html"},
                {"title": "base64(1)", "url": "https://man7.org/linux/man-pages/man1/base64.1.html"}], 2)

# 1
b.nt('시간 제한을 걸고 종료 코드 확인하기',
     '`/srv/lab/slow.sh` 는 시작하면 "started" 를 기록하고 30초를 자는 스크립트이고, `/srv/lab/stubborn.sh` 는 종료 요청(TERM)을 **무시**하며 계속 도는 스크립트입니다. 둘 다 실행 파일입니다.\n\n1. `slow.sh` 를 **2초** 제한으로 실행하고, 끝난 직후의 종료 코드를 `/tmp/rc_slow.txt` 에 저장하세요.\n2. `stubborn.sh` 를 **2초** 제한으로 실행하되, **종료 요청(TERM)을 먼저 보낸 뒤** 1초 안에 안 끝나면 **강제 종료**하도록 하고, 종료 코드를 `/tmp/rc_stubborn.txt` 에 저장하세요.\n\n(두 스크립트 파일은 고치지 마세요. 실행이 끝난 뒤 `stubborn.sh` 가 남아 있으면 안 됩니다.)',
     '시간 제한을 거는 전용 명령이 있습니다. 그 명령 설명서에서 제한 시간이 지나도 안 끝나는 경우를 위한 옵션을 찾아 보세요. 종료 코드는 명령이 끝난 바로 다음 줄에서 읽어야 합니다.',
     "timeout 2 /srv/lab/slow.sh; echo $? > /tmp/rc_slow.txt\ntimeout -k 1 2 /srv/lab/stubborn.sh; echo $? > /tmp/rc_stubborn.txt\ncat /tmp/rc_slow.txt /tmp/rc_stubborn.txt\n\n# timeout 은 시간이 지나 TERM 으로 끝내면 124. -k 1 은 TERM 뒤 1초 안에 안 끝나면 KILL(9)을 보내고, 이때 종료 코드는 128+9=137. 신호로 죽은 프로세스의 종료 코드는 128+신호 번호",
     TIMEOUT, [chk('slow.sh 를 시간 제한으로 끊고 종료 코드를 저장했다', r'''[ "$(cat /tmp/rc_slow.txt 2>/dev/null)" = 124 ] && grep -qx started /srv/lab/slow.log && ! grep -q finished /srv/lab/slow.log'''),
               chk('stubborn.sh 를 강제로 끝내고 종료 코드를 저장했으며 남은 프로세스가 없다', r'''[ "$(cat /tmp/rc_stubborn.txt 2>/dev/null)" = 137 ] && grep -qx started /srv/lab/stubborn.log && { pgrep -f '^(/bin/|/usr/bin/)?bash /srv/lab/stubborn' > /tmp/left.out; [ ! -s /tmp/left.out ]; }''')])
# 2
b.nt('실패하면 대기 시간을 늘려 가며 다시 시도하기',
     '`/srv/lab/flaky.sh` 는 부를 때마다 횟수를 세고, 정해진 횟수째부터 성공(종료 코드 0)하는 불안정한 명령입니다. 이 명령을 **다시 시도하는 스크립트 `/srv/lab/retry.sh`** 를 만드세요.\n\n- `flaky.sh` 가 성공하면 바로 멈추고 **종료 코드 0** 으로 끝낸다\n- 실패하면 기다렸다가 다시 부른다. 대기는 **1초, 2초, 4초** 처럼 매번 **두 배**로 늘린다\n- 호출은 **최대 4번**까지만 하고, 그래도 실패하면 **종료 코드 1** 로 끝낸다 (마지막 4번째 실패 뒤에는 기다리지 않고 바로 끝낸다)',
     '"성공할 때까지 반복"에 맞는 반복문이 있습니다(조건이 거짓인 동안 도는 쪽). 시도 횟수와 대기 시간을 담는 변수 두 개를 따로 두고 반복마다 갱신해 보세요.',
     "cat > /srv/lab/retry.sh <<'EOF'\n#!/bin/bash\ndelay=1\ntries=0\nuntil /srv/lab/flaky.sh; do\n  tries=$((tries+1))\n  [ \"$tries\" -ge 4 ] && exit 1\n  sleep $delay\n  delay=$((delay*2))\ndone\nEOF\necho 0 > /srv/lab/count; OK_AT=3 bash /srv/lab/retry.sh; echo $?\n\n# until 은 명령이 성공할 때까지 반복한다(while 의 반대). 대기를 2배씩 늘리는 것이 지수 백오프이고, 횟수 상한이 없으면 영원히 도는 스크립트가 된다",
     RETRY, [chk('3번째에 성공하는 경우: 종료 코드 0, 3번 호출, 1+2초 대기', r'''echo 0 > /srv/lab/count; s=$(date +%s); OK_AT=3 timeout 12 bash /srv/lab/retry.sh </dev/null >/dev/null 2>&1; rc=$?; e=$(date +%s); n=$(cat /srv/lab/count); echo 0 > /srv/lab/count; [ $rc -eq 0 ] && [ "$n" = 3 ] && [ $((e-s)) -ge 3 ]'''),
             chk('끝내 실패하는 경우: 정확히 4번만 호출하고 종료 코드 1, 1+2+4초 대기', r'''echo 0 > /srv/lab/count; s=$(date +%s); OK_AT=99 timeout 13 bash /srv/lab/retry.sh </dev/null >/dev/null 2>&1; rc=$?; e=$(date +%s); n=$(cat /srv/lab/count); echo 0 > /srv/lab/count; [ $rc -eq 1 ] && [ "$n" = 4 ] && [ $((e-s)) -ge 7 ]''')])
# 3
b.nt('case 로 start·stop·status 서비스 스크립트 만들기',
     '`/srv/lab/daemon.sh` 는 계속 도는 작은 서비스입니다. 이것을 켜고 끄는 관리 스크립트 **`/srv/lab/svc.sh`** 를 만드세요. 인자는 `case` 로 나눠 처리합니다. PID 는 **`/srv/lab/daemon.pid`** 에 기록합니다.\n\n- `start`: daemon.sh 를 **백그라운드**로 띄우고 PID 를 파일에 적는다(바로 돌아와야 함). 이미 돌고 있으면 **두 번째로 띄우지 않는다**\n- `stop`: PID 파일의 프로세스를 끝내고 PID 파일을 지운다. 이미 꺼져 있어도 오류 없이 끝낸다\n- `status`: 돌고 있으면 `running` 을 출력하고 종료 코드 0, 아니면 `stopped` 를 출력하고 **종료 코드 3**\n- 그 밖의 인자나 인자 없음: 사용법을 출력하고 **종료 코드 2** (서비스는 건드리지 않는다)\n\n`bash /srv/lab/svc.sh start` 처럼 실행해도 됩니다.',
     '프로세스가 살아 있는지는 신호를 실제로 보내지 않고 확인하는 방법이 있습니다. 반복 확인이 필요한 곳(start 중복 방지, status)에서 쓸 수 있도록 함수로 빼 두면 편합니다.',
     "cat > /srv/lab/svc.sh <<'EOF'\n#!/bin/bash\nPIDFILE=/srv/lab/daemon.pid\nrunning() { [ -s \"$PIDFILE\" ] && kill -0 \"$(cat $PIDFILE)\" 2>/dev/null; }\ncase \"$1\" in\n  start)\n    if running; then echo 'already running'; exit 0; fi\n    /srv/lab/daemon.sh </dev/null >/dev/null 2>&1 &\n    echo $! > \"$PIDFILE\" ;;\n  stop)\n    running && kill \"$(cat $PIDFILE)\"\n    rm -f \"$PIDFILE\" ;;\n  status)\n    if running; then echo running; else echo stopped; exit 3; fi ;;\n  *)\n    echo \"usage: $0 start|stop|status\" >&2; exit 2 ;;\nesac\nEOF\nbash /srv/lab/svc.sh start; bash /srv/lab/svc.sh status; bash /srv/lab/svc.sh stop; bash /srv/lab/svc.sh status; echo $?\n\n# kill -0 은 신호를 보내지 않고 \"그 PID 에 보낼 수 있는가\"만 확인한다. case 의 *) 는 앞의 어느 것도 아닐 때. $! 는 방금 백그라운드로 보낸 프로세스의 PID",
     SVC, [chk('start 로 데몬이 뜨고 PID 파일이 그 프로세스를 가리킨다', SVCCL + r'''bash /srv/lab/svc.sh start </dev/null >/tmp/svc.out 2>&1; sleep 0.5; p=$(cat /srv/lab/daemon.pid 2>/dev/null); ok=1; [ -n "$p" ] && kill -0 "$p" 2>/dev/null && tr '\0' ' ' < /proc/$p/cmdline | grep -q 'daemon.sh' && grep -v '^[[:space:]]*#' /srv/lab/svc.sh | grep -q 'case' && ok=0; ''' + SVCCL + r'''exit $ok'''),
           chk('status 가 running(0) / stopped(3) 으로 구분해 알린다', SVCCL + SVCSTART + r'''bash /srv/lab/svc.sh status </dev/null >/tmp/st1.out 2>&1; r1=$?; ''' + SVCCL + r'''bash /srv/lab/svc.sh status </dev/null >/tmp/st2.out 2>&1; r2=$?; [ $r1 -eq 0 ] && grep -q running /tmp/st1.out && ! grep -q stopped /tmp/st1.out && [ $r2 -eq 3 ] && grep -q stopped /tmp/st2.out'''),
           chk('start 를 두 번 해도 데몬은 하나다', SVCCL + SVCSTART + r'''p1=$(cat /srv/lab/daemon.pid 2>/dev/null); bash /srv/lab/svc.sh start </dev/null >/dev/null 2>&1; sleep 0.5; p2=$(cat /srv/lab/daemon.pid 2>/dev/null); pgrep -f '^(/bin/|/usr/bin/)?bash /srv/lab/daemon.sh' > /tmp/cnt.out; n=$(wc -l < /tmp/cnt.out); ''' + SVCCL + r'''[ -n "$p1" ] && [ "$p1" = "$p2" ] && [ "$n" -eq 1 ]'''),
           chk('stop 이 프로세스를 끝내고 PID 파일을 지우며, 꺼진 상태의 stop 도 정상 종료한다', SVCCL + SVCSTART + r'''p=$(cat /srv/lab/daemon.pid 2>/dev/null); bash /srv/lab/svc.sh stop </dev/null >/dev/null 2>&1; r1=$?; i=0; while kill -0 "$p" 2>/dev/null && [ $i -lt 6 ]; do sleep 0.5; i=$((i+1)); done; bash /srv/lab/svc.sh stop </dev/null >/dev/null 2>&1; r2=$?; dead=1; [ -n "$p" ] && ! kill -0 "$p" 2>/dev/null && dead=0; [ $dead -eq 0 ] && [ ! -e /srv/lab/daemon.pid ] && [ $r1 -eq 0 ] && [ $r2 -eq 0 ]'''),
           chk('낡은 PID 파일(죽은 PID)이 있어도 status 는 stopped(3) 이다', SVCCL + r'''sleep 600 </dev/null >/dev/null 2>&1 & d=$!; kill $d; wait $d 2>/dev/null; echo $d > /srv/lab/daemon.pid; bash /srv/lab/svc.sh status </dev/null >/tmp/st3.out 2>&1; r=$?; rm -f /srv/lab/daemon.pid; [ $r -eq 3 ] && grep -q stopped /tmp/st3.out && ! grep -q running /tmp/st3.out'''),
           chk('낡은 PID 파일이 있어도 start 는 새 데몬을 띄우고 PID 파일을 갱신한다', SVCCL + r'''sleep 600 </dev/null >/dev/null 2>&1 & d=$!; kill $d; wait $d 2>/dev/null; echo $d > /srv/lab/daemon.pid; ''' + SVCSTART + r'''p=$(cat /srv/lab/daemon.pid 2>/dev/null); ok=1; [ -n "$p" ] && [ "$p" != "$d" ] && kill -0 "$p" 2>/dev/null && tr '\0' ' ' < /proc/$p/cmdline | grep -q 'daemon.sh' && ok=0; ''' + SVCCL + r'''exit $ok'''),
           chk('잘못된 인자와 인자 없음은 종료 코드 2 이고 서비스를 띄우지 않는다', SVCCL + r'''bash /srv/lab/svc.sh bogus </dev/null >/dev/null 2>&1; r1=$?; bash /srv/lab/svc.sh </dev/null >/dev/null 2>&1; r2=$?; sleep 0.5; pgrep -f '^(/bin/|/usr/bin/)?bash /srv/lab/daemon.sh' > /tmp/cnt2.out; [ $r1 -eq 2 ] && [ $r2 -eq 2 ] && [ ! -s /tmp/cnt2.out ] && [ ! -e /srv/lab/daemon.pid ]''')])
# 4
b.nt('set -x 로 따라가며 깨진 스크립트 고치기',
     '`/srv/lab/sum.sh` 는 `/srv/lab/in box` 폴더의 CSV(숫자 한 개씩 든 파일)를 모두 더해 `/srv/lab/total.txt` 에 쓰는 스크립트인데, 합이 **0** 으로 나옵니다.\n\n1. 먼저 스크립트를 **실행 과정을 한 줄씩 보여 주는 모드**로 실행하고, 그 출력(표준 오류)을 `/tmp/trace.txt` 에 저장하세요.\n2. 출력을 보고 원인을 찾아 `sum.sh` 를 고치세요. 고친 뒤 `total.txt` 가 **60** 이 되어야 합니다. 폴더 이름(공백 포함)과 CSV 파일은 바꾸지 마세요.',
     '쉘을 `-x` 옵션으로 실행하면 실제로 실행된 명령이 `+` 로 시작하는 줄로 표준 오류에 찍힙니다. 공백이 든 값이 따옴표 없이 쓰이면 어떻게 되는지 trace 에서 확인해 보세요.',
     "bash -x /srv/lab/sum.sh 2> /tmp/trace.txt\ncat /tmp/trace.txt     # + ls /srv/lab/in 'box/*.csv' 처럼 경로가 둘로 쪼개진 것이 보인다\ncat > /srv/lab/sum.sh <<'EOF'\n#!/bin/bash\nDIR=\"/srv/lab/in box\"\ntotal=0\nfor f in \"$DIR\"/*.csv; do\n  total=$((total + $(cat \"$f\")))\ndone\necho $total > /srv/lab/total.txt\nEOF\nbash /srv/lab/sum.sh; cat /srv/lab/total.txt\n\n# 따옴표 없는 $DIR 은 공백에서 쪼개진다. 파일 목록은 ls 를 거치지 말고 글롭(\"$DIR\"/*.csv)을 직접 반복하면 이름이 안전하다. set -x 는 스크립트 안에서도 켤 수 있다",
     DEBUG, [chk('실행 과정(set -x) 출력이 저장되어 있다', r'''[ "$(grep -c '^+' /tmp/trace.txt 2>/dev/null)" -ge 3 ] && grep -q 'box' /tmp/trace.txt'''),
             chk('고친 스크립트가 새 CSV 가 늘어도 합을 맞게 낸다', r'''rm -f /srv/lab/total.txt; echo 5 > "/srv/lab/in box/d.csv"; bash /srv/lab/sum.sh </dev/null >/dev/null 2>&1; t=$(cat /srv/lab/total.txt 2>/dev/null); rm -f "/srv/lab/in box/d.csv" /srv/lab/total.txt; [ "$t" = 65 ]'''),
             chk('폴더와 CSV 원본은 그대로다', r'''[ "$(cat '/srv/lab/in box/a.csv' '/srv/lab/in box/b.csv' '/srv/lab/in box/c.csv' | tr -d '\n')" = 102030 ] && grep -q 'in box' /srv/lab/sum.sh''')])
# 5
b.nt('xargs 로 같은 작업을 병렬 실행하기',
     '`/srv/lab/hosts.txt` 에는 서버 이름 6개가 한 줄씩 있습니다. `/srv/lab/probe.sh 이름` 은 **2초 걸리는** 점검 작업이고, 끝나면 `/srv/lab/times.log` 에 `이름 시작시각 종료시각 확인값` 을 한 줄 남깁니다. 순서대로 하나씩 하면 12초가 걸립니다.\n\n`hosts.txt` 의 **모든 이름에 대해 probe.sh 를 한 번씩**, **동시에 3개 이상** 돌려서 전체가 **약 4~5초 안에** 끝나게 하세요. (probe.sh 는 고치지 마세요. 다시 해 볼 때는 `rm /srv/lab/times.log` 로 기록을 지우고 시작하세요.)',
     '표준 입력의 줄을 명령의 인자로 바꿔 주는 도구에, 동시에 돌릴 프로세스 수를 정하는 옵션이 있습니다. 입력 한 줄을 명령 중간의 원하는 자리에 넣고 싶다면 자리표시자 옵션도 있습니다.',
     "xargs -P 6 -I{} /srv/lab/probe.sh {} < /srv/lab/hosts.txt\ncat /srv/lab/times.log\n\n# -P 는 동시에 돌릴 개수, -I{} 는 입력 한 줄을 {} 자리에 넣는다(-I 를 쓰면 줄마다 한 번씩 실행). 반복문에서 probe.sh 이름 & 로 띄우고 wait 로 기다려도 같은 결과",
     PARALLEL, [chk('6개 이름 모두 정확히 한 번씩 실행했다', r'''[ "$(cut -d' ' -f1 /srv/lab/times.log 2>/dev/null | sort | tr '\n' ' ')" = "alpha beta delta epsilon gamma zeta " ] && grep -q 'sleep 2' /srv/lab/probe.sh && ok=0 && while read n s e c; do [ "$c" = "$(printf '%s' "$n:$s:$e:lab" | cksum | cut -d' ' -f1)" ] || ok=1; done < /srv/lab/times.log && [ $ok -eq 0 ]'''),
                chk('병렬로 실행해 전체가 5초 안에 끝났다', r'''awk 'NF==4 {n++; if (min=="" || $2<min) min=$2; if ($3>max) max=$3} END {exit !(n==6 && max-min<=5)}' /srv/lab/times.log''')])
# 6
b.nt('PID 파일로 죽은 서비스 찾기',
     '`/srv/lab/services.txt` 에 서비스 이름 5개가 한 줄씩 있고, 각 서비스의 PID 는 `/srv/lab/run/이름.pid` 에 적혀 있습니다. 그런데 일부는 프로세스가 이미 죽어서 **낡은 PID 파일**만 남았고, 아예 PID 파일이 없는 서비스도 있습니다.\n\n**돌고 있지 않은 서비스의 이름**을 `services.txt` 의 순서대로 한 줄씩 `/tmp/down.txt` 에 저장하세요. 살아 있는 서비스는 건드리면 안 됩니다.',
     '프로세스에 실제로 영향을 주지 않고 "그 PID 가 살아 있는가"만 확인하는 방법이 `kill` 에 있습니다(성공/실패는 종료 코드로 나옵니다). 파일이 없는 경우도 "죽은 것"으로 처리해야 합니다.',
     "while read n; do\n  if [ -s /srv/lab/run/$n.pid ] && kill -0 \"$(cat /srv/lab/run/$n.pid)\" 2>/dev/null; then :; else echo $n; fi\ndone < /srv/lab/services.txt > /tmp/down.txt\ncat /tmp/down.txt\n\n# kill -0 은 신호 0 = 실제 신호 없이 존재·권한만 확인. 성공이면 살아 있음. 없는 PID 파일은 cat 이 실패하므로 -s 로 먼저 거른다",
     ALIVE, [chk('죽은 서비스 이름 목록이 순서대로 저장되어 있다', r'''[ "$(cat /tmp/down.txt 2>/dev/null)" = "$(printf 'cache\nqueue\nsearch')" ]'''),
             chk('살아 있는 서비스는 그대로 돌고 있다', r'''kill -0 "$(cat /srv/lab/run/db.pid)" 2>/dev/null && kill -0 "$(cat /srv/lab/run/web.pid)" 2>/dev/null''')])
# 7
b.nt('CRLF 줄을 찾아 설정 파일 고치기',
     '윈도우 편집기를 거친 `/srv/lab/app.env` 를 `source` 했더니 `PORT` 값 끝에 보이지 않는 문자가 붙어 있습니다. 줄 끝에 윈도우식 줄바꿈(CR)이 섞여 있는 줄이 있습니다.\n\n1. **고치기 전에** 줄 끝에 CR 이 **있는 줄의 번호**를 한 줄에 하나씩 `/tmp/crlf_lines.txt` 에 저장하세요. (숨은 문자를 보여 주는 옵션이나, CR 문자를 직접 찾는 방법을 쓰세요)\n2. `app.env` 를 **파일 안에서 직접** 고쳐 CR 이 하나도 없게 하세요. 내용은 그대로 두세요.',
     '`cat` 에는 줄 끝을 `$` 로, 제어 문자를 `^M` 같은 모양으로 보여 주는 옵션이 있습니다. CR 을 지우는 건 `tr` 이나 `sed` 로 할 수 있는데, 어느 쪽이든 파일 안에서 고치려면 한 단계가 더 필요합니다.',
     "cat -A /srv/lab/app.env        # ^M$ 로 끝나는 줄이 CR 이 있는 줄\ngrep -n \"$(printf '\\r')\" /srv/lab/app.env | cut -d: -f1 > /tmp/crlf_lines.txt\ncat /tmp/crlf_lines.txt\nsed -i 's/\\r$//' /srv/lab/app.env\ncat -A /srv/lab/app.env\n\n# cat -A 는 CR 을 ^M, 줄 끝을 $, 탭을 ^I 로 보여 준다. source 하면 PORT=5432^M 이 되어 숫자 비교가 깨진다. dos2unix 가 없어도 sed 's/\\r$//' 나 tr -d '\\r' 로 된다",
     CRLF, [chk('CR 이 있던 줄 번호(1, 2, 4)를 저장했다', r'''[ "$(cat /tmp/crlf_lines.txt 2>/dev/null | tr -d ' ' | tr '\n' ',')" = "1,2,4," ]'''),
            chk('app.env 에서 CR 이 모두 사라지고 내용은 그대로다', r'''[ "$(grep -c "$(printf '\r')" /srv/lab/app.env)" = 0 ] && [ "$(cat /srv/lab/app.env)" = "$(printf 'HOST=db.example.com\nPORT=5432\n# primary\nNAME=orders')" ]'''),
            chk('고친 파일을 source 하면 PORT 가 정확히 5432 다', r'''( . /srv/lab/app.env; [ "$PORT" = 5432 ] && [ "$NAME" = orders ] )''')])
# 8
b.nt('base64 로 푼 비밀 파일을 안전하게 불러 쓰기',
     '`/srv/lab/db.env.b64` 는 base64 로 인코딩해 둔 접속 정보(`DB_USER`, `DB_PASS` 두 줄짜리 환경 파일)입니다. `DB_PASS` 값에는 **공백**이 있어 따옴표로 묶여 있습니다.\n\n1. 디코딩한 내용을 **`/srv/lab/db.env`** 로 저장하고, **소유자만 읽고 쓸 수 있게(600)** 하세요.\n2. 그 파일의 변수들을 불러와서, **자식 프로세스에서도 보이게** 한 상태로 `/srv/lab/connect.sh` 를 실행하세요. 그러면 `connect.sh` 가 `/srv/lab/connect.out` 에 `user=app pass=...` 를 씁니다. (connect.sh 는 고치지 마세요)',
     '디코딩은 `base64` 의 옵션으로 합니다. 파일의 변수를 현재 쉘로 읽어 들이는 명령과, 그 사이에 읽힌 변수를 모두 export 로 만들어 주는 쉘 옵션 설정/해제 한 쌍이 있습니다. `export $(cat 파일)` 은 값에 공백이 있으면 깨집니다.',
     "base64 -d /srv/lab/db.env.b64 > /srv/lab/db.env\nchmod 600 /srv/lab/db.env\nset -a; . /srv/lab/db.env; set +a\n/srv/lab/connect.sh\ncat /srv/lab/connect.out\n\n# set -a 는 이후 정의되는 변수를 자동으로 export 하고, . (source) 로 파일의 변수 정의를 현재 쉘에 읽는다. 따옴표가 든 값은 source 가 쉘 문법대로 해석해 주므로 공백이 있어도 안전하다. base64 는 암호화가 아니라 단순 변환이라 권한(600)으로 보호해야 한다",
     SECRET, [chk('db.env 가 디코딩 내용 그대로이고 권한이 600 이다', r'''[ "$(stat -c %a /srv/lab/db.env 2>/dev/null)" = 600 ] && [ "$(cat /srv/lab/db.env)" = "$(printf "DB_USER=app\nDB_PASS='p@ss word 1'")" ]'''),
              chk('connect.sh 가 공백이 든 비밀번호까지 환경 변수로 받아 실행되었다', r'''[ "$(cat /srv/lab/connect.out 2>/dev/null)" = "user=app pass=p@ss word 1" ] && [ -s /srv/lab/connect.runs ] && grep -q 'connect.runs' /srv/lab/connect.sh && ! grep -q 'p@ss' /srv/lab/connect.sh''')])
# 9
b.choice('종료 코드 143 의 뜻', '백그라운드로 돌리던 작업을 `wait` 로 기다렸더니 종료 코드가 **143** 이었습니다. 가장 알맞은 해석은?', '128 에 신호 번호를 더한 값이라고 보면 됩니다.',
         ["종료 요청 신호(TERM)를 받고 끝났다", "아무 문제 없이 정상으로 끝났고 출력만 버려졌다", "실행할 명령을 PATH 에서 찾지 못해 시작되지 못했다", "강제 종료 신호(KILL)를 받아 정리 없이 끝났다"], 0,
         '신호를 받아 죽은 프로세스의 종료 코드는 128 + 신호 번호입니다. 143 = 128 + 15(SIGTERM)로, kill 기본 신호나 timeout 이 보낸 종료 요청입니다. 137 은 128 + 9(SIGKILL), 정상은 0, 명령을 못 찾으면 127, 실행 권한이 없으면 126 입니다. (timeout 이 시간 초과로 끝냈을 때 자기 자신은 124 를 돌려줍니다.)')
# 10
b.fill('신호 없이 살아 있는지만 확인하기', '다음 줄은 PID 파일의 프로세스가 **살아 있는지만** 확인합니다. 실제로는 아무 신호도 보내지 않아야 합니다. 빈칸을 채우세요.', '"0번 신호"는 존재와 권한만 확인합니다.',
       'kill {0} "$(cat app.pid)" 2>/dev/null && echo alive', ['-0', '-9', '-1', '-l', '-15'], [0],
       'kill -0 은 신호를 보내지 않고 그 PID 에 신호를 보낼 수 있는지(존재와 권한)만 확인합니다. 성공하면 종료 코드 0 이라 && 뒤가 실행됩니다. -9 는 강제 종료, -1 은 HUP(설정 다시 읽기), -15 는 종료 요청이라 서비스에 영향을 주고, -l 은 신호 이름 목록을 보여 줄 뿐 PID 를 확인하지 않습니다.')
# 11
b.order('서비스를 정중하게 끝내는 stop 순서', '서비스 스크립트의 `stop` 을 "정중하게 먼저, 안 되면 강제로" 방식으로 만들려고 합니다. 실제 처리 순서대로 놓으세요. (TERM 은 종료 요청, KILL 은 강제 종료입니다. PID 파일 삭제는 모든 처리가 끝난 마지막 단계입니다)', '프로세스에게 정리할 기회를 먼저 주는 쪽을 생각해 보세요.',
        ['아직 살아 있으면 강제 종료(KILL)를 보낸다', 'PID 파일에서 PID 를 읽는다', 'PID 파일을 삭제한다', '정해진 시간 동안 kill -0 으로 끝났는지 확인한다', '종료 요청(TERM)을 보낸다'], [1, 4, 3, 0, 2],
        '대상 PID 를 알아낸 뒤 TERM 으로 정리할 기회를 주고, kill -0 으로 일정 시간 기다리며 끝났는지 확인합니다. 그래도 살아 있으면 KILL 로 강제 종료하고, 마지막에 PID 파일을 지웁니다. 먼저 지우면 다음 확인이 어긋나고, KILL 부터 보내면 서비스가 정리(열린 파일 닫기 등)할 기회를 잃습니다.')

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    3: dict(file='/srv/lab/svc.sh', runs=['bash /srv/lab/svc.sh start', 'bash /srv/lab/svc.sh status', 'bash /srv/lab/svc.sh stop', 'bash /srv/lab/svc.sh status; echo $?'], end='systemd 를 쓰는 서버에서는 유닛 파일이 이 일을 대신한다', code=r'''
#!/bin/bash
PIDFILE=/srv/lab/daemon.pid
# PID 파일이 있고 그 프로세스가 살아 있으면 참
running() { [ -s "$PIDFILE" ] && kill -0 "$(cat "$PIDFILE")" 2>/dev/null; }

case "$1" in
  start)
    if running; then echo 'already running'; exit 0; fi
    #[ daemon.sh 를 뒤에서(&) 띄우고, 그 PID($!)를 PIDFILE 에 적는다. 입출력은 /dev/null 로 돌린다
    #> 입출력을 떼어 놓지 않으면 터미널을 닫거나 출력을 받는 쪽이 끝나길 기다리다 멈출 수 있다
    /srv/lab/daemon.sh </dev/null >/dev/null 2>&1 &
    echo $! > "$PIDFILE"
    #]
    ;;
  stop)
    #[ running 이면 그 PID 를 kill 하고, 어느 쪽이든 PIDFILE 을 지운다 (rm -f)
    #> 이미 꺼져 있어도 오류 없이 끝나야 하므로 살아 있을 때만 kill 한다
    if running; then kill "$(cat "$PIDFILE")"; fi
    rm -f "$PIDFILE"
    #]
    ;;
  status)
    #[ running 이면 running 을 출력하고, 아니면 stopped 를 출력하고 exit 3 한다
    #> 꺼져 있을 때 3 을 돌려주는 것이 리눅스 서비스 스크립트의 약속이다
    if running; then echo running; else echo stopped; exit 3; fi
    #]
    ;;
  *)
    echo "usage: $0 start|stop|status" >&2
    exit 2
    ;;
esac
'''),
})

if __name__ == '__main__':
    preview(b)
