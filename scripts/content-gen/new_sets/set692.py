import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 692: 단원 55(쉘 스크립트와 작업 제어)의 짝 실습 — 이 단원에 이미 붙은 479·649·660·677 과 겹치지 않는 7개 과제.
# 비교한 기존 세트: 리눅스 터미널 전체(DB) + 형제 파일 641~697 의 제목.
#  - 이미 있는 것(피함): "$@"·shift·getopts·set -eu·배열·연관 배열·mapfile·read here-string·local·trap EXIT/ERR(479·660·677),
#    timeout·until 재시도·case 서비스·set -x·xargs -P(스크립트 파일)·kill -0·CRLF·base64+set -a(649), wait -n·diff -r·fold·함수 라이브러리·key=value 읽기(660),
#    로그 회전·flock 가드·heredoc 설정 생성·printf %q·${1:?}·PIPESTATUS·프로세스 치환(677), kill -- -PGID 로 프로세스 그룹 끄기(661), HUP·STOP/CONT(641·643).
#  - 1 파이프 뒤 while 의 변수 소실: 위 어디에도 "파이프 단계는 서브쉘" 주제가 없다(641 의 서브쉘은 ulimit, 642/680 도 ulimit). 카운터와 마지막 값이 바깥에서 0/none 이 되는 버그를 고친다.
#  - 2 mkfifo: grep 으로 DB·형제 파일 어디에도 mkfifo 없음. 이름 있는 파이프로 생산자/소비자를 잇고, 생산자의 표준 출력이 실제 fifo 인지까지 본다.
#  - 3 export -f + 함수 병렬: 649 는 "스크립트 파일"을 xargs -P 로 돌린다. 여기는 쉘 함수가 자식 쉘에 안 넘어가는 문제(export -f)가 핵심이고, 토큰으로 실제 함수 호출 여부를 가린다.
#  - 4 USR1 상태 출력 핸들러: 641 은 HUP 을 받는 쪽의 "보내기"만. 여기는 학습자가 trap 핸들러를 직접 쓰고 신호 전에는 쓰지 않고 신호 뒤에도 계속 도는지 본다.
#  - 5 #!/bin/sh 에서 [[ ]]·배열: dash 호환 주제는 어디에도 없다(sh = dash). 셔뱅과 인터프리터 차이.
#  - 6 날짜의 08·09 가 8진수로 읽히는 산술 오류(10#): 어디에도 없음. date +%m 결과를 계산에 쓰는 실무 함정.
#  - 7 exec 로 스크립트 전체 출력을 로그에: "에러까지 파일에" 는 명령 한 줄(15번 단원) 문제였다. 여기는 스크립트 한 줄로 전체를 이어 쓰기(순서 보존, 화면 출력 없음).
# 샌드박스(etude-linux, Ubuntu 22.04): bash 5.1, sh=dash, flock·xargs·setsid 있음, python3·crontab 없음. 학습자는 root.
# 체크는 dash 로 돌므로 체크 안에서는 POSIX 문법만 쓰고, 학습자의 스크립트만 bash 로 실행한다.

CLEAN = "pkill -f '^(/bin/|/usr/bin/)?bash /srv/lab/' 2>/dev/null; rm -rf /srv/lab /tmp/*.txt; mkdir -p /srv/lab"

COUNT = CLEAN + r"""
printf '198.51.100.7 200\n198.51.100.9 500\n192.0.2.12 404\n198.51.100.9 500\n192.0.2.44 500\n198.51.100.20 200\n' > /srv/lab/access.log
cat > /srv/lab/count_err.sh <<'EOF'
#!/bin/bash
n=0
last=none
cat /srv/lab/access.log | while read -r ip code; do
  if [ "$code" = 500 ]; then
    n=$((n+1))
    last=$ip
  fi
done
echo "$n $last" > /srv/lab/err_summary.txt
EOF
chmod +x /srv/lab/count_err.sh"""

FIFO = CLEAN + r"""
cat > /srv/lab/producer.sh <<'EOF'
#!/bin/bash
stat -L -c %F /proc/$$/fd/1 > /srv/lab/prod_fd.txt
readlink /proc/$$/fd/1 >> /srv/lab/prod_fd.txt
for j in build test deploy; do echo "$j"; sleep 0.2; done
EOF
cat > /srv/lab/consumer.sh <<'EOF'
#!/bin/bash
while read -r job; do echo "processed $job" >> /srv/lab/out.log; done
sleep 1
EOF
chmod +x /srv/lab/producer.sh /srv/lab/consumer.sh"""

FUNC = CLEAN + r"""
cat > /srv/lab/lib.sh <<'EOF'
check_host() {
  sleep 2
  echo "$1 checked $(cat /srv/lab/.token 2>/dev/null)" >> /srv/lab/checked.log
}
EOF
echo ok > /srv/lab/.token
printf 'web1.example.com\nweb2.example.com\nweb3.example.com\nweb4.example.com\nweb5.example.com\nweb6.example.com\n' > /srv/lab/hosts.txt"""

SIG = CLEAN

DEPLOY = CLEAN + r"""
cat > /srv/lab/deploy.sh <<'EOF'
#!/bin/sh
env=${1:-dev}
if [[ $env == prod ]]; then
  hosts=(web1 web2 web3)
else
  hosts=(devbox)
fi
for h in "${hosts[@]}"; do
  echo "deploy to $h" >> /srv/lab/deploy.log
done
EOF
chmod +x /srv/lab/deploy.sh"""

MONTH = CLEAN + r"""
echo 08 > /srv/lab/month.txt
cat > /srv/lab/prev_month.sh <<'EOF'
#!/bin/bash
m=$(cat /srv/lab/month.txt)
prev=$(( (m + 10) % 12 + 1 ))
printf 'report-%02d.txt\n' "$prev" > /srv/lab/report_name.txt
EOF"""

NIGHTLY = CLEAN + r"""
cat > /srv/lab/nightly.sh <<'EOF'
#!/bin/bash
echo "backup start"
ls /srv/lab/no-such-dir
echo "backup copy"
cp /srv/lab/missing.conf /srv/lab/copy.conf
echo "backup end"
EOF"""

b = SetBuilder(692, '쉘 스크립트 손연습 3: 파이프 뒤 변수 소실, mkfifo, export -f 병렬 함수, USR1 상태 출력, sh 와 bash 문법, 08 의 8진수 함정, exec 로그 리다이렉트',
               '앞 단원에서 퀴즈로 본 스크립트 함정들을 직접 고치고 만들어 봅니다. 파이프 뒤 while 안의 변수가 바깥에서 사라지는 문제, 이름 있는 파이프(mkfifo)로 두 프로그램 잇기, 쉘 함수를 export -f 로 넘겨 병렬로 돌리기, USR1 신호를 받으면 현재 상태를 적는 스크립트, #!/bin/sh 에서 깨지는 bash 문법, 날짜 08·09 가 8진수로 읽혀 나는 계산 오류, exec 한 줄로 스크립트 전체의 출력을 로그에 이어 쓰기를 다룹니다.',
               'linux', '리눅스', 55, 28, '🧩',
               [{"title": "Bash Reference: Pipelines", "url": "https://www.gnu.org/software/bash/manual/html_node/Pipelines.html"},
                {"title": "fifo(7)", "url": "https://man7.org/linux/man-pages/man7/fifo.7.html"},
                {"title": "Bash Reference: Shell Arithmetic", "url": "https://www.gnu.org/software/bash/manual/html_node/Shell-Arithmetic.html"},
                {"title": "Bash Reference: Redirections (exec)", "url": "https://www.gnu.org/software/bash/manual/html_node/Redirections.html"}], 692)

# 1
b.nt('파이프 뒤 while 안의 변수가 바깥에서 0 으로 남는다',
     '`/srv/lab/count_err.sh` 는 `/srv/lab/access.log` 에서 상태 코드가 `500` 인 줄의 **개수**와 **마지막 500 의 IP** 를 `/srv/lab/err_summary.txt` 에 `개수 IP` 한 줄로 적는 스크립트입니다. 그런데 `bash /srv/lab/count_err.sh` 를 돌려 보면 500 이 있는데도 `0 none` 이 나옵니다.\n\n스크립트를 고쳐 올바른 값(이 로그라면 `3 192.0.2.44`)이 나오게 하세요. 채점은 로그 내용을 바꿔서 다시 돌려 봅니다.',
     '파이프로 이어진 각 단계는 별도의 쉘 프로세스에서 돕니다. 루프 안에서 바꾼 변수가 루프가 끝난 뒤의 쉘에 보이려면 루프가 어느 쪽 쉘에서 돌아야 할지 생각해 보세요.',
     "cat > /srv/lab/count_err.sh <<'EOF'\n#!/bin/bash\nn=0\nlast=none\nwhile read -r ip code; do\n  if [ \"$code\" = 500 ]; then\n    n=$((n+1))\n    last=$ip\n  fi\ndone < /srv/lab/access.log\necho \"$n $last\" > /srv/lab/err_summary.txt\nEOF\nbash /srv/lab/count_err.sh\ncat /srv/lab/err_summary.txt\n\n# cat file | while ... 에서 while 은 서브쉘이라 n·last 의 변경이 바깥에 남지 않는다(0 none). 파일을 < 로 직접 넣으면 루프가 현재 쉘에서 돈다. 파이프를 꼭 써야 하면 done < <(명령) 이나 shopt -s lastpipe(작업 제어가 꺼진 스크립트에서) 도 된다",
     COUNT, [chk('로그 내용이 바뀌어도 개수와 마지막 IP 가 맞다(여러 데이터로 시험)',
                 r'''[ -f /srv/lab/count_err.sh ] || exit 1
printf '192.0.2.1 200\n192.0.2.2 500\n192.0.2.3 500\n192.0.2.4 404\n192.0.2.5 500\n192.0.2.6 200\n' > /srv/lab/access.log
rm -f /srv/lab/err_summary.txt; bash /srv/lab/count_err.sh </dev/null >/dev/null 2>&1
[ "$(cat /srv/lab/err_summary.txt 2>/dev/null)" = '3 192.0.2.5' ] || exit 1
printf '192.0.2.9 500\n' > /srv/lab/access.log
rm -f /srv/lab/err_summary.txt; bash /srv/lab/count_err.sh </dev/null >/dev/null 2>&1
[ "$(cat /srv/lab/err_summary.txt 2>/dev/null)" = '1 192.0.2.9' ]'''),
             chk('500 이 하나도 없으면 0 none 이다',
                 r'''[ -f /srv/lab/count_err.sh ] || exit 1
printf '192.0.2.1 200\n192.0.2.2 404\n' > /srv/lab/access.log
rm -f /srv/lab/err_summary.txt; bash /srv/lab/count_err.sh </dev/null >/dev/null 2>&1
[ "$(cat /srv/lab/err_summary.txt 2>/dev/null)" = '0 none' ]'''),
             chk('원래 로그에서 나온 결과를 직접 적지 않고 스크립트가 로그를 읽는다',
                 r'''[ -f /srv/lab/count_err.sh ] && grep -v '^[[:space:]]*#' /srv/lab/count_err.sh | grep -q 'access.log' ''')])
# 2
PIPE_RUN = r"""pkill -f '^(/bin/|/usr/bin/)?bash /srv/lab/consumer.sh' 2>/dev/null; rm -f /srv/lab/out.log /srv/lab/prod_fd.txt; [ -f /srv/lab/pipeline.sh ] || exit 1; """
b.nt('이름 있는 파이프로 생산자와 소비자 잇기',
     '`/srv/lab/producer.sh` 는 `build`, `test`, `deploy` 세 줄을 **표준 출력**으로 내보내고, `/srv/lab/consumer.sh` 는 **표준 입력**으로 받은 줄마다 `/srv/lab/out.log` 에 `processed 이름` 을 적습니다. 두 프로그램은 서로 다른 시간에 서로 모르는 사이로 돌아야 하는 구조라, `producer.sh | consumer.sh` 같은 이름 없는 파이프 대신 **이름 있는 파이프(FIFO)** 로 이으려고 합니다.\n\n`/srv/lab/pipeline.sh` 를 만드세요. FIFO 를 만들고, 읽는 쪽과 쓰는 쪽을 FIFO 로 이어 돌리고, 둘 다 끝난 뒤 끝나야 합니다. 채점은 `out.log` 에 세 줄이 순서대로 있는지, 생산자의 출력이 실제 FIFO 였는지 봅니다. (스크립트가 5초 안에 끝나야 합니다)',
     '이름 있는 파이프는 열 때 반대편이 열릴 때까지 기다립니다. 한쪽만 먼저 열면 그 자리에서 멈추니, 어느 쪽을 어떻게 띄워야 서로 만날지 생각해 보세요. 이름 있는 파이프를 만드는 방법은 `man 7 fifo` 에 나옵니다.',
     "cat > /srv/lab/pipeline.sh <<'EOF'\n#!/bin/bash\nf=/srv/lab/jobs.fifo\nrm -f \"$f\"\nmkfifo \"$f\"\nbash /srv/lab/consumer.sh < \"$f\" &\nbash /srv/lab/producer.sh > \"$f\"\nwait\nrm -f \"$f\"\nEOF\nbash /srv/lab/pipeline.sh\ncat /srv/lab/out.log\n\n# FIFO 는 파일 시스템에 이름이 있는 파이프다. 열기(open)가 반대편이 열릴 때까지 막히므로 읽는 쪽을 백그라운드로 먼저 띄워 두고 쓰는 쪽을 돌린다. 쓰는 쪽이 끝나 FIFO 를 닫으면 읽는 쪽이 EOF 를 받아 끝난다",
     FIFO, [chk('out.log 에 세 줄이 순서대로 쌓이고 스크립트가 시간 안에 끝난다',
                PIPE_RUN + r'''timeout 5 bash /srv/lab/pipeline.sh </dev/null >/dev/null 2>&1; rc=$?
printf 'processed build\nprocessed test\nprocessed deploy\n' > /srv/lab/.exp
if pgrep -f '^(/bin/|/usr/bin/)?bash /srv/lab/consumer.sh' >/dev/null; then pkill -f '^(/bin/|/usr/bin/)?bash /srv/lab/consumer.sh'; exit 1; fi
[ $rc -eq 0 ] && cmp -s /srv/lab/out.log /srv/lab/.exp'''),
            chk('생산자의 표준 출력이 이름 있는 경로의 FIFO 였다',
                PIPE_RUN + r'''timeout 5 bash /srv/lab/pipeline.sh </dev/null >/dev/null 2>&1
pkill -f '^(/bin/|/usr/bin/)?bash /srv/lab/consumer.sh' 2>/dev/null
[ "$(sed -n 1p /srv/lab/prod_fd.txt 2>/dev/null)" = fifo ] && sed -n 2p /srv/lab/prod_fd.txt | grep -q '^/' '''),
            chk('FIFO 를 직접 만든다',
                r'''[ -f /srv/lab/pipeline.sh ] && grep -v '^[[:space:]]*#' /srv/lab/pipeline.sh | grep -Eq 'mkfifo|mknod[^#]* p' ''')])
# 3
FN_RUN = r"""[ -f /srv/lab/check_all.sh ] || exit 1; tk=tk$(date +%s%N); echo $tk > /srv/lab/.token; lk=lk$(date +%s%N); printf 'check_host() {\n  sleep 2\n  echo "$1 verified-%s" >> /srv/lab/checked.log\n}\n' $lk > /srv/lab/lib.sh; rm -f /srv/lab/checked.log; """
b.nt('쉘 함수를 병렬로 돌리기',
     '`/srv/lab/lib.sh` 에 `check_host` 라는 **쉘 함수**가 있습니다. 호스트 이름을 인자로 받아 2초 걸리는 점검을 하고 `/srv/lab/checked.log` 에 한 줄을 남깁니다. `/srv/lab/hosts.txt` 에는 호스트 6개가 한 줄에 하나씩 있어서, 하나씩 돌리면 12초가 걸립니다.\n\n`/srv/lab/lib.sh` 의 함수를 그대로 쓰면서 호스트 목록 전체를 **동시에** 점검하는 스크립트 `/srv/lab/check_all.sh` 를 만드세요. 채점은 호스트 목록을 바꿔 4초 안에 끝나는지, 모든 호스트의 줄이 남는지 봅니다.',
     '함수는 쉘 안에만 정의된 것이라, 새로 띄운 `bash -c` 같은 자식 쉘에는 기본으로 넘어가지 않습니다. 함수를 자식 쉘에 물려줄 방법이 있는지 쉘 내장 명령의 도움말을 찾아보세요.',
     "cat > /srv/lab/check_all.sh <<'EOF'\n#!/bin/bash\n. /srv/lab/lib.sh\nexport -f check_host\nxargs -n 1 -P 8 bash -c 'check_host \"$0\"' < /srv/lab/hosts.txt\nEOF\ntime bash /srv/lab/check_all.sh\ncat /srv/lab/checked.log\n\n# xargs 는 매번 새 bash 를 띄우는데 함수는 자식 쉘에 상속되지 않아 command not found(127)가 난다. export -f 로 함수를 환경에 실어 보내거나, bash -c '. lib.sh; check_host ...' 처럼 자식 안에서 다시 읽는다. for 루프에서 check_host \"$h\" & 를 모아 wait 해도 같은 시간이 걸린다",
     FUNC, [chk('호스트 목록 전체를 동시에 점검해 4초 안에 끝나고 모든 줄이 남는다',
                FN_RUN + r'''printf 'a.example.com\nb.example.com\nc.example.com\nd.example.com\n' > /srv/lab/hosts.txt
s=$(date +%s); timeout 12 bash /srv/lab/check_all.sh </dev/null >/dev/null 2>&1; e=$(date +%s)
for h in a b c d; do echo "$h.example.com verified-$lk"; done | sort > /srv/lab/.exp
sort /srv/lab/checked.log > /srv/lab/.got 2>/dev/null
[ $((e - s)) -le 4 ] && cmp -s /srv/lab/.exp /srv/lab/.got'''),
            chk('hosts.txt 를 읽어 쓴다(목록을 바꿔도 따라간다)',
                FN_RUN + r'''printf 'x1.example.com\nx2.example.com\n' > /srv/lab/hosts.txt
timeout 12 bash /srv/lab/check_all.sh </dev/null >/dev/null 2>&1
printf 'x1.example.com verified-%s\nx2.example.com verified-%s\n' $lk $lk > /srv/lab/.exp
sort /srv/lab/checked.log > /srv/lab/.got 2>/dev/null
cmp -s /srv/lab/.exp /srv/lab/.got''')])
# 4
SG_START = r"""[ -f /srv/lab/worker.sh ] || exit 1; rm -f /srv/lab/status.txt; setsid bash /srv/lab/worker.sh </dev/null >/dev/null 2>&1 & p=$!; """
SG_POLL = r"""n=0; while [ $n -lt 20 ] && ! grep -q '^count=[0-9]' /srv/lab/status.txt 2>/dev/null; do sleep 0.2; n=$((n+1)); done; """
b.nt('USR1 을 받으면 현재 상태를 적는 스크립트',
     '오래 도는 작업 스크립트 `/srv/lab/worker.sh` 를 만드세요(백그라운드에서 `bash /srv/lab/worker.sh` 로 돕니다).\n\n- `count` 를 0 에서 시작해 **0.5초마다 1씩** 올리며 계속 돕니다.\n- **`USR1` 신호**를 받으면 그 순간의 값을 `/srv/lab/status.txt` 에 `count=숫자` 한 줄로 **덮어써** 적고, 끝나지 않고 계속 돕니다.\n- 신호를 받기 전에는 `status.txt` 를 만들지 않습니다.\n\n채점은 스크립트를 띄운 뒤 `USR1` 을 두 번 보내 값이 커졌는지, 프로세스가 아직 살아 있는지 봅니다.',
     '신호를 받았을 때 실행할 명령을 정해 두는 쉘 내장 명령이 있습니다. 쉘은 실행 중인 외부 명령(sleep 등)이 끝나야 그 핸들러를 돌린다는 점도 기억하세요.',
     "cat > /srv/lab/worker.sh <<'EOF'\n#!/bin/bash\ncount=0\ntrap 'echo \"count=$count\" > /srv/lab/status.txt' USR1\nwhile true; do\n  count=$((count+1))\n  sleep 0.5 &\n  wait $!\ndone\nEOF\nsetsid bash /srv/lab/worker.sh </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/worker.pid\nsleep 1.2; kill -USR1 $(cat /srv/lab/worker.pid); sleep 0.5; cat /srv/lab/status.txt\nkill $(cat /srv/lab/worker.pid)\n\n# trap '명령' USR1 로 핸들러를 건다. USR1 은 기본 동작이 종료라 trap 이 없으면 프로세스가 죽는다. 핸들러 문자열은 작은따옴표로 감싸야 신호를 받을 때의 $count 가 쓰인다. 쉘은 포그라운드 sleep 이 끝나야 trap 을 실행하므로 sleep & wait $! 로 바로 반응하게 만든다(그냥 sleep 0.5 도 0.5초 늦을 뿐 동작한다)",
     SIG, [chk('신호를 받기 전에는 status.txt 가 없고, 받으면 count=숫자 가 적힌다',
               SG_START + r'''sleep 1.5; [ ! -e /srv/lab/status.txt ] || { kill -9 $p 2>/dev/null; exit 1; }
kill -USR1 $p; ''' + SG_POLL + r'''kill $p 2>/dev/null; grep -q '^count=[1-9]' /srv/lab/status.txt && [ "$(wc -l < /srv/lab/status.txt)" -eq 1 ]'''),
           chk('신호를 두 번 보내면 값이 커지고 프로세스는 계속 살아 있다',
               SG_START + r'''sleep 1.2; kill -USR1 $p; ''' + SG_POLL + r'''a=$(sed -n 's/^count=//p' /srv/lab/status.txt 2>/dev/null | head -n 1)
sleep 1.2; kill -USR1 $p; n=0; while [ $n -lt 20 ] && [ "$(sed -n 's/^count=//p' /srv/lab/status.txt 2>/dev/null | tail -n 1)" = "$a" ]; do sleep 0.2; n=$((n+1)); done
b=$(sed -n 's/^count=//p' /srv/lab/status.txt 2>/dev/null | tail -n 1)
kill -0 $p 2>/dev/null; alive=$?; kill $p 2>/dev/null; sleep 0.2; kill -9 $p 2>/dev/null
[ "$(wc -l < /srv/lab/status.txt)" -eq 1 ] && [ -n "$a" ] && [ -n "$b" ] && [ "$b" -gt "$a" ] && [ $alive -eq 0 ]''')])
# 5
b.nt('sh 로 실행되면 깨지는 bash 문법',
     '`/srv/lab/deploy.sh` 는 첫 줄이 `#!/bin/sh` 인 배포 스크립트입니다. `/srv/lab/deploy.sh prod` 처럼 **직접 실행**하면 오류가 나면서 `/srv/lab/deploy.log` 에 아무것도 적히지 않습니다(이 서버의 `sh` 는 `dash` 입니다).\n\n스크립트가 직접 실행으로 동작하도록 고치세요. 인자가 `prod` 면 `web1`, `web2`, `web3` 에, 그 외(인자 없음 포함)면 `devbox` 에 `deploy to 이름` 한 줄씩 적어야 합니다. 어느 쪽을 고쳐도 됩니다.',
     '첫 줄의 `#!` 뒤에 적힌 프로그램이 스크립트를 해석합니다. 오류 메시지가 가리키는 문법이 그 프로그램에서 지원되는지 확인해 보세요.',
     "sed -i '1s|.*|#!/bin/bash|' /srv/lab/deploy.sh\nrm -f /srv/lab/deploy.log\n/srv/lab/deploy.sh prod\n/srv/lab/deploy.sh\ncat /srv/lab/deploy.log\n\n# 직접 실행하면 셔뱅의 프로그램이 해석한다. Ubuntu 의 /bin/sh 는 dash 라서 [[ ]]·배열·== 를 모른다. 셔뱅을 bash 로 바꾸거나, [ \"$env\" = prod ] 와 for h in web1 web2 web3 처럼 POSIX 문법으로 다시 쓴다. 쓰는 문법이 bash 전용이면 셔뱅도 bash 여야 한다",
     DEPLOY, [chk('prod 로 직접 실행하면 세 호스트에 적히고 오류가 없다',
                  r'''[ -x /srv/lab/deploy.sh ] || exit 1; rm -f /srv/lab/deploy.log
/srv/lab/deploy.sh prod </dev/null >/dev/null 2>/srv/lab/err.txt || exit 1
printf 'deploy to web1\ndeploy to web2\ndeploy to web3\n' > /srv/lab/.exp
[ ! -s /srv/lab/err.txt ] && cmp -s /srv/lab/.exp /srv/lab/deploy.log'''),
              chk('그 외 인자나 인자 없음은 devbox 하나에만 적힌다',
                  r'''[ -x /srv/lab/deploy.sh ] || exit 1; rm -f /srv/lab/deploy.log
/srv/lab/deploy.sh </dev/null >/dev/null 2>/srv/lab/err.txt || exit 1
/srv/lab/deploy.sh stage </dev/null >/dev/null 2>>/srv/lab/err.txt || exit 1
printf 'deploy to devbox\ndeploy to devbox\n' > /srv/lab/.exp
[ ! -s /srv/lab/err.txt ] && cmp -s /srv/lab/.exp /srv/lab/deploy.log''')])
# 6
MO = r"""[ -f /srv/lab/prev_month.sh ] || exit 1; for m in %s; do echo $m > /srv/lab/month.txt; rm -f /srv/lab/report_name.txt; bash /srv/lab/prev_month.sh </dev/null >/dev/null 2>>/srv/lab/err.txt; echo "$m $(cat /srv/lab/report_name.txt 2>/dev/null)"; done > /srv/lab/.got; rm -f /srv/lab/err.txt; """
b.nt('08 과 09 에서만 계산이 깨지는 월 스크립트',
     '`/srv/lab/prev_month.sh` 는 `/srv/lab/month.txt` 에 적힌 월(`date +%m` 처럼 앞에 0 이 붙은 두 자리 숫자)의 **전달** 보고서 이름을 `/srv/lab/report_name.txt` 에 적습니다. (예: `03` 이면 `report-02.txt`, `01` 이면 `report-12.txt`) 그런데 지금 `month.txt` 에 든 `08` 로 돌려 보면 `value too great for base` 오류가 나고 이름이 틀립니다. `01`~`07`, `10`~`12` 는 멀쩡합니다.\n\n스크립트를 고쳐 **모든 월**에서 맞게 나오게 하세요. (`month.txt` 의 형식은 그대로 두세요)',
     '앞에 0 이 붙은 숫자를 산술 안에서 쓰면 쉘이 숫자를 어떤 진법으로 읽는지 생각해 보세요. 진법을 정해 주는 표기가 있습니다(`man bash` 의 ARITHMETIC EVALUATION).',
     "sed -i 's/(m + 10)/(10#$m + 10)/' /srv/lab/prev_month.sh\nfor m in 01 08 09 12; do echo $m > /srv/lab/month.txt; bash /srv/lab/prev_month.sh; cat /srv/lab/report_name.txt; done\n\n# 산술에서 0 으로 시작하는 숫자는 8진수라 08·09 는 잘못된 숫자다. 10#$m 으로 10진수라고 알려 주거나, ${m#0} 으로 앞의 0 을 떼면 된다. date +%m 이나 %d 의 결과를 계산에 쓸 때 매달 8월·9월에 터지는 전형적인 버그",
     MONTH, [chk('01~12 모든 달에서 전달 보고서 이름이 맞다',
                 MO % '01 03 07 08 09 10 12' + r'''printf '01 report-12.txt\n03 report-02.txt\n07 report-06.txt\n08 report-07.txt\n09 report-08.txt\n10 report-09.txt\n12 report-11.txt\n' > /srv/lab/.exp
cmp -s /srv/lab/.exp /srv/lab/.got'''),
             chk('08·09 에서 오류 메시지가 나오지 않는다',
                 r'''[ -f /srv/lab/prev_month.sh ] || exit 1; rm -f /srv/lab/err.txt
for m in 08 09; do echo $m > /srv/lab/month.txt; bash /srv/lab/prev_month.sh </dev/null >/dev/null 2>>/srv/lab/err.txt; done
[ ! -s /srv/lab/err.txt ]''')])
# 7
NT_RUN = r"""[ -f /srv/lab/nightly.sh ] || exit 1; rm -f /srv/lab/nightly.log /srv/lab/o.txt /srv/lab/e.txt; """
b.nt('스크립트 한 줄로 모든 출력을 로그에 이어 쓰기',
     '`/srv/lab/nightly.sh` 는 단계마다 메시지를 출력하고, 중간의 `ls` 와 `cp` 는 오류 메시지를 냅니다. 이 스크립트를 cron 처럼 **화면에는 아무것도 나오지 않게** 만들되, 모든 출력(표준 출력과 표준 오류, 나온 **순서 그대로**)이 `/srv/lab/nightly.log` 에 **이어 쓰기**로 쌓이게 하세요.\n\n- 명령마다 `>> 로그` 를 붙이지 말고 **스크립트 안의 한 줄**로 해결하세요. (원래 명령줄들은 그대로 둡니다)\n- 두 번 실행하면 로그에 두 번 분량이 쌓여야 합니다. (덮어쓰기는 안 됩니다)',
     '쉘에는 명령을 실행하지 않고 그 쉘 자신의 표준 출력·표준 오류가 향하는 곳만 바꾸는 방법이 있습니다. 그 뒤에 나오는 모든 명령이 그 방향을 물려받습니다.',
     "cat > /srv/lab/nightly.sh <<'EOF'\n#!/bin/bash\nexec >> /srv/lab/nightly.log 2>&1\necho \"backup start\"\nls /srv/lab/no-such-dir\necho \"backup copy\"\ncp /srv/lab/missing.conf /srv/lab/copy.conf\necho \"backup end\"\nEOF\nbash /srv/lab/nightly.sh\ncat /srv/lab/nightly.log\n\n# 명령 없이 exec 에 리다이렉션만 쓰면 그 쉘의 파일 기술자 1(표준 출력)과 2(표준 오류)가 바뀌어 이후 모든 명령이 로그로 간다. 순서가 중요하니 >> 로그 2>&1 의 순서(먼저 로그로, 그다음 2 를 1 에 합치기)를 지킨다. { ...; } >> log 2>&1 로 본문을 묶어도 같은 효과",
     NIGHTLY, [chk('화면(표준 출력·표준 오류)에는 아무것도 나오지 않는다',
                  NT_RUN + r'''bash /srv/lab/nightly.sh </dev/null >/srv/lab/o.txt 2>/srv/lab/e.txt; [ ! -s /srv/lab/o.txt ] && [ ! -s /srv/lab/e.txt ]'''),
              chk('표준 출력과 오류가 나온 순서대로 로그에 있다',
                  NT_RUN + r'''bash /srv/lab/nightly.sh </dev/null >/dev/null 2>&1
a=$(grep -n '^backup start' /srv/lab/nightly.log | head -n 1 | cut -d: -f1)
b=$(grep -n 'no-such-dir' /srv/lab/nightly.log | head -n 1 | cut -d: -f1)
c=$(grep -n '^backup copy' /srv/lab/nightly.log | head -n 1 | cut -d: -f1)
d=$(grep -n 'missing.conf' /srv/lab/nightly.log | head -n 1 | cut -d: -f1)
e=$(grep -n '^backup end' /srv/lab/nightly.log | head -n 1 | cut -d: -f1)
[ -n "$a" ] && [ -n "$b" ] && [ -n "$c" ] && [ -n "$d" ] && [ -n "$e" ] && [ "$a" -lt "$b" ] && [ "$b" -lt "$c" ] && [ "$c" -lt "$d" ] && [ "$d" -lt "$e" ]'''),
              chk('두 번 실행하면 이어 써져 두 번 분량이 쌓인다',
                  NT_RUN + r'''bash /srv/lab/nightly.sh </dev/null >/dev/null 2>&1; bash /srv/lab/nightly.sh </dev/null >/dev/null 2>&1
[ "$(grep -c '^backup start' /srv/lab/nightly.log)" -eq 2 ] && [ "$(grep -c '^backup end' /srv/lab/nightly.log)" -eq 2 ]'''),
              chk('원래 ls·cp 명령줄은 그대로다',
                  r'''grep -v '^[[:space:]]*#' /srv/lab/nightly.sh | grep -q 'ls /srv/lab/no-such-dir' && grep -v '^[[:space:]]*#' /srv/lab/nightly.sh | grep -q 'cp /srv/lab/missing.conf /srv/lab/copy.conf' && ! grep -v '^[[:space:]]*#' /srv/lab/nightly.sh | grep -E '^(ls|cp|echo) .*>>' >/dev/null''')])
# 8
b.choice('FIFO 를 열 때', '이름 있는 파이프(FIFO)를 `mkfifo` 로 만든 뒤, 읽는 프로그램은 띄우지 않고 쓰는 쪽만 `echo hi > 그FIFO` 로 먼저 실행하면 어떻게 될까요?',
         '2번 실습에서 읽는 쪽을 먼저 띄운 이유를 떠올려 보세요.',
         ['읽는 쪽이 열 때까지 멈춰 있다', '내용이 버려지고 바로 끝난다', '파일에 쌓였다가 나중에 읽힌다', '권한 오류로 즉시 끝난다'], 0,
         'FIFO 는 파일처럼 내용을 저장해 두지 않는 통로입니다. 쓰는 쪽이 열려고 하면 반대편(읽는 쪽)이 열릴 때까지 그 자리에서 멈춰 기다립니다. 그래서 읽는 쪽을 백그라운드로 먼저 띄워 둡니다.')
# 9
b.fill('함수를 자식 쉘에 넘기기', '쉘 함수 `check_host` 를 `xargs` 가 새로 띄우는 `bash -c` 에서도 쓸 수 있게 하려고 합니다. 빈칸을 채우세요.', '3번 실습에서 함수가 자식 쉘에서 보이게 만든 방법입니다.',
       'export {0} check_host', ['-f', '-n', '-p', '-F'], [0],
       '`export -f` 는 함수를 환경에 실어 자식 bash 에 물려줍니다. -n 은 export 표시를 없애고, -p 는 export 된 것을 출력하며, -F 는 export 의 옵션이 아닙니다.')
# 10
b.order('이름 있는 파이프로 두 프로그램 잇기', 'FIFO 로 생산자와 소비자를 잇는 스크립트의 단계입니다. 먼저 FIFO 를 만들고, 열 때 멈추지 않도록 읽는 쪽을 먼저 띄운 뒤 쓰는 쪽을 돌리고, 읽는 쪽이 끝날 때까지 기다린 다음, 마지막으로 정리하는 순서로 놓으세요.', '이름 있는 파이프를 열 때 한쪽만 열려 있으면 어떻게 되는지 2번 실습을 떠올려 보세요.',
        ['wait 로 읽는 쪽이 끝나기를 기다린다', '쓰는 쪽을 실행해 FIFO 로 내보낸다', 'mkfifo 로 FIFO 를 만든다', '다 쓴 FIFO 를 rm 으로 지운다', '읽는 쪽을 백그라운드로 먼저 띄운다'], [2, 4, 1, 0, 3],
        'FIFO 를 만든 뒤, 읽는 쪽을 백그라운드로 먼저 열어 두어야 쓰는 쪽이 열 때 멈추지 않습니다. 쓰는 쪽이 끝나 FIFO 를 닫으면 읽는 쪽이 EOF 를 받고 끝나므로, wait 로 그것을 기다린 뒤 FIFO 를 지웁니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 파이프(|) 뒤의 while 은 별도의 셸에서 돌아 n 과 last 가 밖으로 나오지 않는다. 파이프를 없애고 파일을 < 로 넣는다
```edit /srv/lab/count_err.sh
 last=none
-cat /srv/lab/access.log | while read -r ip code; do
+while read -r ip code; do
   if [ "$code" = 500 ]; then
```

# 파일은 반복문 전체의 입력이므로 done 뒤에 적는다
```edit /srv/lab/count_err.sh
   fi
-done
+done < /srv/lab/access.log
 echo "$n $last" > /srv/lab/err_summary.txt
```

bash /srv/lab/count_err.sh
cat /srv/lab/err_summary.txt

# 명령의 출력을 꼭 넣어야 하면 done < <(명령) 을 쓴다''',
})

if __name__ == '__main__':
    preview(b)
