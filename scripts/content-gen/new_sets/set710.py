import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 710: 단원 55(쉘 스크립트와 작업 제어)의 짝 실습 4 — 이 단원에 이미 붙은 479·649·660·677·692(그리고 689·698)와 겹치지 않는 8개 과제.
# 비교한 기존 세트: 리눅스 터미널 전체(DB) + 단원 55 퀴즈 + 형제 파일 641~707 의 과제·퀴즈 제목(708~717 도 완성 단계에서 다시 읽어 겹침 없음 확인).
#  - 이미 있는 것(피함): "$@"·shift·getopts·set -eu·배열·연관 배열·mapfile·local·trap EXIT/ERR(479·660·677), timeout·재시도·case 서비스·set -x·xargs -P·kill -0 로 PID 파일 점검(649),
#    wait -n·함수 라이브러리·key=value 읽기·호출자 변수 덮어쓰기(660), flock 가드·heredoc 생성·PIPESTATUS(677), 파이프 뒤 while·mkfifo·export -f·USR1·sh/bash 문법·08 진수·exec 로그(692),
#    ${1:?}·cd 실패 뒤 계속 도는 스크립트(689), 프로세스 그룹 kill·setsid 런처(661), nohup.out(680), STOP/CONT(678), TERM 으로 lock 파일 치우기(651).
#  - 1 source 로 읽는 설정 스크립트가 호출한 쉘을 망가뜨린다: 위 어디에도 "source 되는 파일의 부작용(cd·IFS·set -e 새기, exit 가 호출 쉘을 닫음, return)"이 없다. 단원 55 퀴즈는 source 와 bash 의 차이만 묻는다.
#  - 2 TERM 을 자식 앱에 전달하고 앱이 정리를 마칠 때까지 기다린 뒤 PID 파일을 지우고 앱의 종료 코드로 끝나는 래퍼: 651 은 래퍼 자신의 lock 정리, 649 는 서비스를 끄는 쪽, 85 번 퀴즈는 exec 의 이유만 묻는다. 여기는 exec 를 못 쓰는 "뒷정리가 필요한" 래퍼에서 trap 안의 wait 재진입과 종료 코드까지 본다.
#  - 3 내 자식이 아닌 프로세스(PID)가 끝나길 기다렸다가 이어서 실행: 649 의 kill -0 는 "살아 있는지 한 번 보기"(퀴즈)·PID 파일 점검이고, 660·641 의 wait 는 자기 자식만 기다린다. wait 가 남의 PID 에는 안 먹는 것과 이미 끝난 PID 에서 멈추지 않는 것을 함께 본다.
#  - 4 echo $1 이 -n·-e·* 값을 삼키거나 바꾼다: 204·280 의 echo -n/-e 퀴즈는 옵션 설명뿐이다. 여기는 함수가 값을 그대로 기록하게 고치는 실습(printf '%s\n' 따위).
#  - 5 환경 변수가 빠졌는지 이름을 인자로 받아 점검: 660 은 key=value 파일 파싱, 677 은 ${1:?}. 변수 이름을 담은 변수(간접 참조)와 이름 충돌·명령 주입(eval)을 본다.
#  - 6 시작 스크립트가 서버를 세션에서 떼어 내고(setsid)·출력을 분리(캡처가 멈추지 않게): 680 은 nohup.out 이 안 생기게 하는 것, 661 은 이미 도는 것을 끄는 쪽이다. 여기는 띄우는 쪽: 호출자의 $(...) 가 안 멈추고, 그룹에 HUP·TERM 이 가도 살아남게.
#  - 7 TERM 을 받으면 지금 항목만 마치고 멈췄다가 이어서 하는 배치: 692 의 USR1 은 상태만 적고 계속 돈다(안 멈춤). trap 'exit' 은 항목 중간에 .part 를 남기는 함정이 있다(플래그 방식이 필요).
#  - 8 shopt -s extglob 를 안 켜서 나는 문법 오류(파싱 시점 문제): 662 는 nullglob·dotglob 가 주제였다. 하위 폴더·숨김 파일·공백 이름 폴더까지 안전하게 지운다.
#  - 퀴즈: 선택(서브쉘의 $$ 와 $BASHPID)·빈칸(bash -n)·순서(Ctrl+Z → bg → disown → exit) 모두 리눅스 전체에서 BASHPID·disown·bash -n 이 나오지 않는다(grep 확인).
# 샌드박스(etude-linux, Ubuntu 22.04): bash 5.1, sh=dash, setsid·tail --pid·printenv 있음, python3·crontab 없음. 학습자는 root.
# 체크는 dash 로 돌므로 체크 안에서는 POSIX 문법만 쓰고, 학습자의 스크립트만 bash 로 실행한다.

CLEAN = "pkill -f '^(/bin/|/usr/bin/)?bash /srv/lab/' 2>/dev/null; rm -rf /srv/lab; mkdir -p /srv/lab"

# ---------------------------------------------------------------- 1 source
SRC = CLEAN + r"""
mkdir -p /srv/lab/app
printf 'port=8080\nfeatures=search,billing,mail\n' > /srv/lab/app/app.conf
cat > /srv/lab/env.sh <<'EOF'
#!/bin/bash
# 사용법: . /srv/lab/env.sh   (지금 쉘에 앱 환경 변수를 올린다)
set -e
cd /srv/lab/app
IFS=,
if [ ! -f app.conf ]; then
  echo "app.conf 가 없습니다" >&2
  exit 1
fi
APP_ENV=staging
APP_PORT=$(grep '^port=' app.conf | cut -d= -f2)
n=0
for f in $(grep '^features=' app.conf | cut -d= -f2); do
  n=$((n+1))
done
APP_FEATURES=$n
export APP_ENV APP_PORT APP_FEATURES
EOF"""

SRC_VARS = r'''[ -f /srv/lab/env.sh ] || exit 1
cat > /srv/lab/.probe <<'EOF'
cd /usr
. /srv/lab/env.sh
echo "$APP_ENV $APP_PORT $APP_FEATURES" > /srv/lab/.out
EOF
p=$((9000 + $(date +%s) % 900))
printf 'port=%s\nfeatures=a,b,c,d\n' $p > /srv/lab/app/app.conf
rm -f /srv/lab/.out; bash /srv/lab/.probe </dev/null >/dev/null 2>&1
[ "$(cat /srv/lab/.out 2>/dev/null)" = "staging $p 4" ] || exit 1
printf 'port=%s\nfeatures=x\n' $((p+1)) > /srv/lab/app/app.conf
rm -f /srv/lab/.out; bash /srv/lab/.probe </dev/null >/dev/null 2>&1
[ "$(cat /srv/lab/.out 2>/dev/null)" = "staging $((p+1)) 1" ]'''

SRC_STATE = r'''[ -f /srv/lab/env.sh ] || exit 1
printf 'port=8080\nfeatures=a,b\n' > /srv/lab/app/app.conf
cat > /srv/lab/.probe <<'EOF'
cd /usr
before=$IFS
. /srv/lab/env.sh
case $- in *e*|*u*) o=opts-changed;; *) o=opts-same;; esac
[ "$IFS" = "$before" ] && i=ifs-same || i=ifs-changed
echo "$PWD $i $o" > /srv/lab/.out
EOF
rm -f /srv/lab/.out; bash /srv/lab/.probe </dev/null >/dev/null 2>&1
[ "$(cat /srv/lab/.out 2>/dev/null)" = "/usr ifs-same opts-same" ]'''

SRC_MISSING = r'''[ -f /srv/lab/env.sh ] || exit 1
rm -f /srv/lab/app/app.conf
cat > /srv/lab/.probe <<'EOF'
cd /usr
. /srv/lab/env.sh
echo "rc=$? alive $PWD" > /srv/lab/.out
EOF
rm -f /srv/lab/.out; bash /srv/lab/.probe </dev/null >/dev/null 2>&1
printf 'port=8080\nfeatures=a,b\n' > /srv/lab/app/app.conf
grep -q '^rc=[1-9][0-9]* alive /usr$' /srv/lab/.out 2>/dev/null'''

# ---------------------------------------------------------------- 2 wrapper
WRAP = CLEAN + r"""
cat > /srv/lab/app.sh <<'EOF'
#!/bin/bash
rc=$((20 + $(date +%s%N) % 40))
echo $rc > /srv/lab/app.rc
d=$((1 + RANDOM % 3))
trap 'echo draining >> /srv/lab/app.log; sleep $d; echo flushed >> /srv/lab/app.log; exit $rc' TERM
echo started >> /srv/lab/app.log
if [ -f /srv/lab/app.once ]; then
  sleep 0.5
  echo finished >> /srv/lab/app.log
  exit $rc
fi
while :; do sleep 0.2; done
EOF
cat > /srv/lab/run.sh <<'EOF'
#!/bin/bash
echo $$ > /srv/lab/run.pid
bash /srv/lab/app.sh
rc=$?
rm -f /srv/lab/run.pid
exit $rc
EOF"""

WRAP_PRE = r'''[ -f /srv/lab/run.sh ] || exit 1
pkill -f '^(/bin/|/usr/bin/)?bash /srv/lab/app[.]sh' 2>/dev/null
rm -f /srv/lab/app.log /srv/lab/app.once /srv/lab/run.pid /srv/lab/app.rc
'''
WRAP_TERM = WRAP_PRE + r'''setsid bash /srv/lab/run.sh </dev/null >/dev/null 2>&1 &
w=$!
i=0; while [ $i -lt 30 ]; do grep -q started /srv/lab/app.log 2>/dev/null && break; i=$((i+1)); sleep 0.1; done
sleep 0.3
rc=$(cat /srv/lab/app.rc)
( sleep 7; kill -KILL $w 2>/dev/null ) </dev/null >/dev/null 2>&1 &
wd=$!
kill -TERM $w
wait $w; got=$?
kill $wd 2>/dev/null
'''

# ---------------------------------------------------------------- 3 wait for pid
WAITPID = CLEAN + r"""
cat > /srv/lab/job.sh <<'EOF'
#!/bin/bash
# 사용법: job.sh 걸리는초 표식 [뒷정리초]  — 끝나면 result.dat 를 완성본으로 바꾸고 뒷정리 시간 뒤에 종료한다
echo partial > /srv/lab/result.dat
sleep "$1"
echo "complete-$2" > /srv/lab/result.dat
sleep "${3:-0}"
EOF
cat > /srv/lab/report.sh <<'EOF'
#!/bin/bash
echo "report of: $(cat /srv/lab/result.dat)" > /srv/lab/report.txt
EOF
setsid sh -c 'bash /srv/lab/job.sh 60 demo </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/demo.pid; wait' </dev/null >/dev/null 2>&1 &
sleep 0.5"""

WAIT_RUN = r'''[ -f /srv/lab/after.sh ] || exit 1
runjob() {
  pkill -f '^(/bin/|/usr/bin/)?bash /srv/lab/job[.]sh' 2>/dev/null
  rm -f /srv/lab/job.pid /srv/lab/report.txt
  setsid sh -c 'bash /srv/lab/job.sh "$0" "$1" "$2" </dev/null >/dev/null 2>&1 & echo $! > /srv/lab/job.pid; wait' $1 $2 ${3:-0} </dev/null >/dev/null 2>&1 &
  i=0; while [ ! -s /srv/lab/job.pid ] && [ $i -lt 30 ]; do sleep 0.1; i=$((i+1)); done
  sleep 0.2
}
'''

# ---------------------------------------------------------------- 4 echo
ECHO = CLEAN + r"""
cat > /srv/lab/log.sh <<'EOF'
#!/bin/bash
# 받은 값을 한 줄로 /srv/lab/values.log 에 이어 적는다
log_value() {
  echo $1 >> /srv/lab/values.log
}
EOF
cat > /srv/lab/collect.sh <<'EOF'
#!/bin/bash
cd /srv/lab
. /srv/lab/log.sh
: > values.log
while IFS= read -r line; do
  log_value "$line"
done < inputs.txt
EOF
printf 'web-01\n-n\n  indented value\na    b\n*\n-e\n\n\\tback\n-E\nweb-02\n' > /srv/lab/inputs.txt"""

# ---------------------------------------------------------------- 5 preflight
PRE = CLEAN

# ---------------------------------------------------------------- 6 detach
DETACH = CLEAN + r"""
cat > /srv/lab/server.sh <<'EOF'
#!/bin/bash
i=0
while :; do
  i=$((i+1))
  echo "tick $i"
  echo $i >> /srv/lab/hb.log
  sleep 0.3
done
EOF
cat > /srv/lab/start.sh <<'EOF'
#!/bin/bash
echo "서버를 시작합니다"
bash /srv/lab/server.sh &
echo $! > /srv/lab/server.pid
echo "시작 요청을 마쳤습니다"
EOF"""

DET_RUN = r'''[ -f /srv/lab/start.sh ] || exit 1
cleanup() {
  [ -s /srv/lab/server.pid ] && kill -KILL $(cat /srv/lab/server.pid) 2>/dev/null
  pkill -KILL -f '^(/bin/|/usr/bin/)?bash /srv/lab/server[.]sh' 2>/dev/null
  rm -f /srv/lab/hb.log /srv/lab/server.pid /srv/lab/server.out /srv/lab/.cap
}
cleanup
setsid sh -c 'x=$(bash /srv/lab/start.sh); echo "$x" > /srv/lab/.cap; sleep 8' </dev/null >/dev/null 2>&1 &
g=$!
i=0; while [ ! -e /srv/lab/.cap ] && [ $i -lt 25 ]; do sleep 0.1; i=$((i+1)); done
'''

# ---------------------------------------------------------------- 7 batch
BATCH = CLEAN + r"""
cat > /srv/lab/item_lib.sh <<'EOF'
process_item() {
  local name=$1
  mkdir -p /srv/lab/out
  echo working > "/srv/lab/out/$name.part"
  sleep 0.4
  echo "result-of-$name" > "/srv/lab/out/$name.part"
  echo "$name" >> /srv/lab/processed.log
  mv "/srv/lab/out/$name.part" "/srv/lab/out/$name.out"
}
EOF
for k in 1 2 3 4 5 6 7 8; do echo "report-$k"; done > /srv/lab/items.txt
cat > /srv/lab/batch.sh <<'EOF'
#!/bin/bash
. /srv/lab/item_lib.sh
while read -r item; do
  process_item "$item"
done < /srv/lab/items.txt
EOF"""

BATCH_PRE = r'''[ -f /srv/lab/batch.sh ] || exit 1
pkill -f '^(/bin/|/usr/bin/)?bash /srv/lab/batch[.]sh' 2>/dev/null
t=$(date +%s%N)
for k in 1 2 3 4 5 6 7 8; do echo "item$k-$t"; done > /srv/lab/items.txt
rm -rf /srv/lab/out /srv/lab/processed.log
setsid bash /srv/lab/batch.sh </dev/null >/dev/null 2>&1 &
p=$!
i=0; while [ $i -lt 40 ]; do [ -s /srv/lab/processed.log ] && break; i=$((i+1)); sleep 0.1; done
sleep 0.1
( sleep 7; kill -KILL $p 2>/dev/null ) </dev/null >/dev/null 2>&1 &
wd=$!
kill -TERM $p
wait $p
kill $wd 2>/dev/null
'''

# ---------------------------------------------------------------- 8 extglob
PURGE = CLEAN + r"""
mkdir -p "/srv/lab/inbox"
cat > /srv/lab/purge.sh <<'EOF'
#!/bin/bash
# 사용법: purge.sh 폴더 — 폴더 안에서 keep- 로 시작하는 파일과 .pdf 파일만 남기고 나머지 파일을 지운다
dir=$1
rm -f -- "$dir"/!(keep-*|*.pdf)
EOF"""

PURGE_MAKE = r'''t=$(date +%s%N); d="/srv/lab/in box $t"; rm -rf "$d"; mkdir -p "$d/sub"
cd "$d" || exit 1
: > keep-1$t.txt; : > keep-2$t; : > a$t.pdf; : > b$t.PDF; : > x$t.log; : > "data $t set.csv"; : > ./-x$t.log; : > .cfg$t; : > sub/x.log
cd /
'''

b = SetBuilder(710, '쉘 스크립트 손연습 4: source 뒷정리, 신호 전달 래퍼, 남의 PID 기다리기, echo 함정, 환경 변수 점검, 세션에서 떼어 내기, 정중한 중단, extglob',
               '앞 단원에서 퀴즈로 본 스크립트와 작업 제어를 실제 상황으로 풀어 봅니다. source 로 읽는 설정 파일이 부른 쉘을 망가뜨리지 않게 고치기, TERM 을 앱에 전달하고 앱이 정리를 끝낼 때까지 기다리는 래퍼, 내 자식이 아닌 프로세스가 끝나길 기다렸다가 이어 실행하기, echo 가 값을 삼키는 문제, 변수 이름을 받아 환경 변수 누락 점검하기, 세션이 끊겨도 살아남는 시작 스크립트, TERM 을 받으면 지금 항목만 마치고 멈췄다 이어 하는 배치, extglob 를 켜지 않아 나는 문법 오류를 다룹니다.',
               'linux', '리눅스', 55, 90, '🧰',
               [{"title": "Bash Reference: Bourne Shell Builtins (return, trap, wait)", "url": "https://www.gnu.org/software/bash/manual/html_node/Bourne-Shell-Builtins.html"},
                {"title": "Bash Reference: Signals", "url": "https://www.gnu.org/software/bash/manual/html_node/Signals.html"},
                {"title": "Bash Reference: Shell Parameter Expansion", "url": "https://www.gnu.org/software/bash/manual/html_node/Shell-Parameter-Expansion.html"},
                {"title": "Bash Reference: Job Control", "url": "https://www.gnu.org/software/bash/manual/html_node/Job-Control.html"},
                {"title": "setsid(1)", "url": "https://man7.org/linux/man-pages/man1/setsid.1.html"}], 710)

# 1
b.nt('source 로 읽었더니 내 쉘이 망가진다',
     '팀원이 만든 `/srv/lab/env.sh` 는 `. /srv/lab/env.sh` 처럼 **현재 쉘에서 읽어** 앱 환경 변수(`APP_ENV`, `APP_PORT`, `APP_FEATURES`)를 올리는 파일입니다. 그런데 읽고 나면 터미널의 현재 폴더가 바뀌고, 단어 쪼개기가 이상해지고, 이후 명령 하나만 실패해도 쉘이 닫혀 버립니다. 설정 파일(`/srv/lab/app/app.conf`)이 없을 때도 터미널이 통째로 닫힙니다.\n\n`env.sh` 를 고쳐서, 읽은 쪽 쉘의 **현재 폴더·`IFS`·쉘 옵션은 그대로** 두고 세 변수 값만 올라오게 하세요. 설정 파일이 없으면 부른 쉘은 살아 있는 채로 **실패 코드**만 돌려줘야 합니다. 채점은 설정 값을 바꿔 가며 다시 읽어 봅니다.',
     '`bash 파일` 로 실행할 때는 그 파일의 변경이 자식 프로세스 안에서 끝나지만, `.` 로 읽으면 같은 쉘 안에서 실행됩니다. 파일 안의 어떤 줄이 부른 쪽 쉘에 남는지, 그리고 파일 안에서 쓸 수 있는 "빠져나가기" 가 두 종류라는 것을 생각해 보세요.',
     "cat > /srv/lab/env.sh <<'EOF'\n#!/bin/bash\n# 사용법: . /srv/lab/env.sh\nconf=/srv/lab/app/app.conf\nif [ ! -f \"$conf\" ]; then\n  echo \"app.conf 가 없습니다\" >&2\n  return 1\nfi\nAPP_ENV=staging\nAPP_PORT=$(grep '^port=' \"$conf\" | cut -d= -f2)\nAPP_FEATURES=$(grep '^features=' \"$conf\" | cut -d= -f2 | tr ',' '\\n' | wc -l)\nexport APP_ENV APP_PORT APP_FEATURES\nEOF\nbash -c 'cd /usr; . /srv/lab/env.sh; echo \"$PWD $APP_PORT $APP_FEATURES\"'\n\n# source 한 파일의 cd·IFS=·set -e 는 부른 쉘에 그대로 남는다. 폴더를 바꾸지 않고 절대 경로로 읽고, IFS 는 건드리지 않고 tr 로 센다. 파일 안에서 exit 는 부른 쉘을 닫으므로 return 으로 빠져나간다",
     SRC, [chk('설정 값이 올라온다 (값을 바꿔 가며 다시 읽어도 맞다)', SRC_VARS),
           chk('읽은 뒤에도 부른 쉘의 폴더·단어 쪼개기·옵션이 그대로다', SRC_STATE),
           chk('설정 파일이 없어도 부른 쉘은 살아 있고 실패로 알려 준다', SRC_MISSING)])
# 2
b.nt('TERM 을 앱에 전달하고 정리가 끝난 뒤에 끝나는 래퍼',
     '`/srv/lab/run.sh` 는 서비스 매니저가 띄우는 래퍼로, `/srv/lab/run.pid` 에 자기 PID 를 적고 `/srv/lab/app.sh` 를 실행했다가, 앱이 끝나면 `run.pid` 를 지우고 앱의 종료 코드로 끝납니다. 앱은 TERM 을 받으면 `/srv/lab/app.log` 에 `draining` 을 적고 몇 초 동안(실행할 때마다 다릅니다) 정리한 뒤 `flushed` 를 적고 종료합니다.\n\n그런데 매니저가 `run.sh` 의 PID 에 TERM 을 보내면 래퍼만 죽고 앱은 고아가 되어 계속 돕니다. `run.sh` 를 고쳐서 **TERM 을 받으면 앱에 TERM 을 전달하고, 앱이 `flushed` 까지 마칠 때까지 기다린 뒤 `run.pid` 를 지우고, 앱의 종료 코드로** 끝나게 하세요. 앱이 스스로 끝나는 평소 경우도 그대로 동작해야 합니다. (래퍼가 뒷정리를 해야 하므로 `run.sh` 가 앱으로 바뀌어 버리는 방식은 쓸 수 없습니다.)',
     '쉘은 포그라운드 명령이 끝나야 신호 핸들러를 돌리지만, 백그라운드 자식을 기다리는 `wait` 는 신호가 오면 바로 깨어납니다. 깨어난 `wait` 의 종료 코드가 무엇을 뜻하는지, 앱이 정말 끝났는지는 어떻게 알 수 있는지 생각해 보세요.',
     "cat > /srv/lab/run.sh <<'EOF'\n#!/bin/bash\necho $$ > /srv/lab/run.pid\nbash /srv/lab/app.sh &\nchild=$!\ntrap 'kill -TERM $child 2>/dev/null' TERM\nwait $child\nrc=$?\nif [ $rc -gt 128 ] && kill -0 $child 2>/dev/null; then\n  wait $child\n  rc=$?\nfi\nrm -f /srv/lab/run.pid\nexit $rc\nEOF\nrm -f /srv/lab/app.log; bash /srv/lab/run.sh & sleep 1; kill -TERM $(cat /srv/lab/run.pid); wait; echo \"래퍼 종료 코드 $?\"; cat /srv/lab/app.log\n\n# 포그라운드 대신 &로 띄워야 trap 이 즉시 돈다. trap 안에서 자식에게 TERM 을 전달하고, 신호 때문에 깨어난 첫 wait 의 값(128+신호)은 앱의 종료 코드가 아니므로 앱이 아직 살아 있으면 wait 를 한 번 더 한다",
     WRAP, [chk('TERM 을 받으면 앱이 flushed 를 적은 뒤에야 끝나고 앱의 종료 코드를 돌려준다',
                WRAP_TERM + r'''pkill -KILL -f '^(/bin/|/usr/bin/)?bash /srv/lab/app[.]sh' 2>/dev/null
[ "$got" = "$rc" ] && grep -q flushed /srv/lab/app.log'''),
            chk('끝난 뒤 run.pid 가 지워지고 앱이 고아로 남지 않는다',
                WRAP_TERM + r'''left=0; pgrep -f '^(/bin/|/usr/bin/)?bash /srv/lab/app[.]sh' >/dev/null && left=1
pkill -KILL -f '^(/bin/|/usr/bin/)?bash /srv/lab/app[.]sh' 2>/dev/null
[ ! -e /srv/lab/run.pid ] && [ $left -eq 0 ] && grep -q flushed /srv/lab/app.log'''),
            chk('앱이 스스로 끝나는 평소 경우도 종료 코드를 그대로 돌려주고 run.pid 를 지운다',
                WRAP_PRE + r''': > /srv/lab/app.once
timeout 8 bash /srv/lab/run.sh </dev/null >/dev/null 2>&1; got=$?
rc=$(cat /srv/lab/app.rc)
rm -f /srv/lab/app.once
[ "$got" = "$rc" ] && [ ! -e /srv/lab/run.pid ] && grep -q finished /srv/lab/app.log''')])
# 3
b.nt('다른 터미널에서 돌고 있는 작업이 끝나면 이어서 실행하기',
     '밤새 도는 집계 작업(`/srv/lab/job.sh`)을 다른 쪽에서 띄워 놓았습니다. 이 작업은 시작하자마자 `/srv/lab/result.dat` 에 `partial` 을 적고, 끝나는 순간 완성본으로 바꿉니다. 완성본이 되기 전에 `/srv/lab/report.sh` 를 돌리면 반쪽짜리 보고서가 나옵니다. 지금 학습 환경에도 예시 작업이 하나 돌고 있고 그 PID 는 `/srv/lab/demo.pid` 에 있습니다.\n\n**PID 를 첫 번째 인자로 받아** 그 프로세스가 끝날 때까지 기다린 다음 `report.sh` 를 실행하는 `/srv/lab/after.sh` 를 만드세요. 그 작업은 이 스크립트가 띄운 자식이 아닙니다. 이미 끝나서 없는 PID 가 오면 기다리지 않고 바로 실행해야 하고, 작업이 끝난 뒤 오래 늑장 부려서도 안 됩니다.',
     '`wait` 는 내가 띄운 자식에게만 듭니다. 자식이 아닌 프로세스가 아직 있는지 알아낼 수단은 `/proc` 와 신호 0, 그리고 `tail` 의 옵션에도 있습니다. 확인 사이에 얼마나 쉬어야 할지도 정해 보세요.',
     "cat > /srv/lab/after.sh <<'EOF'\n#!/bin/bash\npid=$1\nwhile kill -0 \"$pid\" 2>/dev/null; do\n  sleep 0.5\ndone\nbash /srv/lab/report.sh\nEOF\nbash /srv/lab/after.sh $(cat /srv/lab/demo.pid) &\nsleep 1; kill $(cat /srv/lab/demo.pid)\nwait; cat /srv/lab/report.txt\n\n# wait 는 자식이 아니면 바로 127 로 돌아와 아무것도 기다리지 않는다. kill -0 은 신호를 보내지 않고 살아 있는지만 본다(루프로 폴링). tail --pid=PID -f /dev/null 도 같은 일을 한다. 이미 없는 PID 면 루프가 한 번도 안 돌고 곧바로 report 를 만든다",
     WAITPID, [chk('2초가 조금 넘는 작업이 끝난 뒤에야 보고서가 만들어져 완성본이 담긴다',
                   WAIT_RUN + r'''runjob 2.2 tk$(date +%s%N)
timeout 8 bash /srv/lab/after.sh $(cat /srv/lab/job.pid) </dev/null >/dev/null 2>&1
grep -q '^report of: complete-' /srv/lab/report.txt 2>/dev/null'''),
               chk('0.5초짜리 작업이면 끝난 직후에 이어서 실행된다(고정 대기 아님)',
                   WAIT_RUN + r'''runjob 0.5 x
s=$(date +%s%N)
timeout 8 bash /srv/lab/after.sh $(cat /srv/lab/job.pid) </dev/null >/dev/null 2>&1
e=$(date +%s%N)
[ $(( (e - s) / 1000000 )) -lt 2500 ] && grep -q '^report of: complete-' /srv/lab/report.txt 2>/dev/null'''),
               chk('완성본이 먼저 적혀도 프로세스가 끝나기 전에는 이어서 실행되지 않는다',
                   WAIT_RUN + r'''runjob 0.3 early 1.9
s=$(date +%s%N)
timeout 8 bash /srv/lab/after.sh $(cat /srv/lab/job.pid) </dev/null >/dev/null 2>&1
e=$(date +%s%N)
[ $(( (e - s) / 1000000 )) -ge 1500 ] && grep -q '^report of: complete-early$' /srv/lab/report.txt 2>/dev/null'''),
               chk('이미 끝나서 없는 PID 를 주면 멈추지 않고 바로 실행된다',
                   WAIT_RUN + r'''runjob 0.3 gone
sleep 0.8
pid=$(cat /srv/lab/job.pid); [ -d /proc/$pid ] && exit 1
rm -f /srv/lab/report.txt
timeout 4 bash /srv/lab/after.sh $pid </dev/null >/dev/null 2>&1
grep -q '^report of: complete-gone$' /srv/lab/report.txt 2>/dev/null''')])
# 4
b.nt('값이 -n 이거나 * 이면 사라지거나 바뀌는 로그 함수',
     '`/srv/lab/log.sh` 의 `log_value` 는 받은 값을 `/srv/lab/values.log` 에 한 줄로 이어 적는 함수이고, `/srv/lab/collect.sh` 는 `/srv/lab/inputs.txt` 의 줄마다 그것을 부릅니다. 그런데 `bash /srv/lab/collect.sh` 를 돌린 뒤 `values.log` 와 `inputs.txt` 를 비교해 보면 줄이 사라지거나 내용이 달라져 있습니다.\n\n`log.sh` 의 함수를 고쳐서, **값이 무엇이든 한 글자도 바뀌지 않고** 정확히 한 줄로 기록되게 하세요. 채점은 다른 입력으로 함수를 직접 불러 확인합니다.',
     '`inputs.txt` 에서 어떤 줄이 어떻게 달라졌는지 `diff` 로 먼저 보세요. 쉘이 인자를 다루는 두 단계(따옴표 없는 확장, 그리고 명령 자체가 인자를 옵션으로 읽는 것)가 각각 어떤 줄을 망가뜨렸는지 구분해 보면 됩니다.',
     "cat > /srv/lab/log.sh <<'EOF'\n#!/bin/bash\nlog_value() {\n  printf '%s\\n' \"$1\" >> /srv/lab/values.log\n}\nEOF\nbash /srv/lab/collect.sh\ncmp /srv/lab/inputs.txt /srv/lab/values.log && echo 같음\n\n# echo $1 은 두 군데에서 깨진다. 따옴표가 없어 값이 단어로 쪼개지고(공백 압축) * 가 파일 이름으로 풀리며, 값 -n·-e 는 echo 가 옵션으로 먹어 버린다. printf '%s\\n' \"$1\" 은 값을 옵션 자리에 두지 않으므로 어떤 값도 그대로 찍는다",
     ECHO, [chk('여러 특수한 값을 불러 보면 기록이 입력과 한 글자도 다르지 않다',
                r'''[ -f /srv/lab/log.sh ] || exit 1
t=$(date +%s%N)
printf 'host-%s\n-n\n  lead and   inner\n*\n-e\n\n-E\n\\tback\\nslash\n[a-z]?\n$HOME ${t}\n-neE\n--\nend-%s\n' $t $t > /srv/lab/.in
cat > /srv/lab/.drive <<'EOF'
cd /srv/lab
. /srv/lab/log.sh
: > /srv/lab/values.log
while IFS= read -r line; do log_value "$line"; done < /srv/lab/.in
EOF
bash /srv/lab/.drive </dev/null >/dev/null 2>&1
cmp -s /srv/lab/.in /srv/lab/values.log'''),
            chk('원래 수집 스크립트로 돌려도 입력 그대로 옮겨진다',
                r'''[ -f /srv/lab/log.sh ] && [ -f /srv/lab/collect.sh ] || exit 1
printf 'web-01\n-n\n  indented value\na    b\n*\n-e\n\n\\tback\n-E\nweb-02\n' > /srv/lab/inputs.txt
bash /srv/lab/collect.sh </dev/null >/dev/null 2>&1
cmp -s /srv/lab/inputs.txt /srv/lab/values.log''')])
# 5
PRE_LIST = "name var v i n arg a key k x item names missing rc res val value _v _n _name"
b.nt('필요한 환경 변수가 빠졌는지 이름으로 점검하기',
     '배포 전에 필요한 환경 변수가 모두 있는지 보는 `/srv/lab/preflight.sh` 를 만드세요. **점검할 변수 이름을 인자로** 받습니다. (예: `bash /srv/lab/preflight.sh DB_HOST DB_PORT API_KEY`)\n\n- 값이 없거나 **빈 값**인 변수마다 인자 순서대로 `MISSING 이름` 을 한 줄씩 출력합니다. 값이 `0` 이거나 공백이 들어 있어도 "있는 것"입니다.\n- 하나라도 빠졌으면 종료 코드 1, 모두 있으면 아무것도 출력하지 않고 0 으로 끝납니다.\n- 이름은 아무거나 올 수 있습니다. 이름에 든 글자 때문에 다른 명령이 실행되어서도 안 됩니다.',
     '변수 이름이 변수에 담겨 있을 때 그 값을 읽는 방법이 쉘에 있고, 환경에서 값을 읽어 주는 명령도 있습니다. 그런데 점검할 이름이 스크립트 안에서 쓰는 변수 이름과 같으면 어느 쪽 값이 읽히는지 따져 보세요.',
     "cat > /srv/lab/preflight.sh <<'EOF'\n#!/bin/bash\nrc=0\nfor __v in \"$@\"; do\n  if [ -z \"$(printenv -- \"$__v\")\" ]; then\n    echo \"MISSING $__v\"\n    rc=1\n  fi\ndone\nexit $rc\nEOF\nDB_HOST=db1 DB_PORT= bash /srv/lab/preflight.sh DB_HOST DB_PORT API_KEY; echo \"종료 코드 $?\"\n\n# 점검할 값은 환경(exported)에서 읽어야 하고, ${!이름} 으로 읽는다면 루프 변수 이름이 점검 대상과 겹칠 때(예: 이름이 n 인 변수) 스크립트 자신의 변수를 읽게 되어 틀린다. eval 로 \"$이름\" 을 만들면 이름 속 ;touch 같은 글자가 명령으로 실행된다. printenv 는 이름을 그냥 문자열로 찾는다",
     PRE, [chk('일부만 빠진 목록에서 빠진 이름만 순서대로 출력하고 1 로 끝난다',
              r'''[ -f /srv/lab/preflight.sh ] || exit 1
t=$(date +%s%N); a=CHK_A$t; b=CHK_B$t; c=CHK_C$t; d=CHK_D$t; e=CHK_E$t
env -i PATH="$PATH" "$a=x y" "$b=" "$c=0" bash /srv/lab/preflight.sh $a $b $c $d $e </dev/null > /srv/lab/.o 2>/dev/null; rc=$?
printf 'MISSING %s\nMISSING %s\nMISSING %s\n' $b $d $e > /srv/lab/.e
[ $rc -eq 1 ] && cmp -s /srv/lab/.o /srv/lab/.e'''),
            chk('모두 있으면 출력 없이 0 으로 끝난다',
                r'''[ -f /srv/lab/preflight.sh ] || exit 1
t=$(date +%s%N)
env -i PATH="$PATH" "P_A$t=1" "P_B$t=two words" bash /srv/lab/preflight.sh P_A$t P_B$t </dev/null > /srv/lab/.o 2>/dev/null; rc=$?
[ $rc -eq 0 ] && [ ! -s /srv/lab/.o ]'''),
            chk('스크립트 안의 변수와 같은 이름이 와도 환경에 없으면 빠진 것으로 본다',
                r'''[ -f /srv/lab/preflight.sh ] || exit 1
L="''' + PRE_LIST + r'''"
env -i PATH="$PATH" bash /srv/lab/preflight.sh $L </dev/null > /srv/lab/.o 2>/dev/null; rc=$?
for w in $L; do echo "MISSING $w"; done > /srv/lab/.e
[ $rc -eq 1 ] && cmp -s /srv/lab/.o /srv/lab/.e'''),
            chk('이름에 명령이 섞여 있어도 실행되지 않는다',
                r'''[ -f /srv/lab/preflight.sh ] || exit 1
rm -f /srv/lab/pwned /srv/lab/pwned2
env -i PATH="$PATH" bash /srv/lab/preflight.sh 'X;touch /srv/lab/pwned' 'Y$(touch /srv/lab/pwned2)' </dev/null >/dev/null 2>&1; rc=$?
[ ! -e /srv/lab/pwned ] && [ ! -e /srv/lab/pwned2 ] && [ $rc -ne 0 ]''')])
# 6
b.nt('접속을 끊어도 살아 있는 시작 스크립트',
     '`/srv/lab/start.sh` 는 서버(`/srv/lab/server.sh`)를 띄우고 PID 를 `/srv/lab/server.pid` 에 적는 스크립트입니다. 그런데 배포 도구가 `x=$(bash start.sh)` 처럼 출력을 받아 가려 하면 **끝나지 않고 멈춰 버리고**, 운영자가 접속을 끊어 세션의 프로세스들에 HUP·TERM 이 가면 서버도 같이 죽습니다.\n\n`start.sh` 를 고치세요. 호출한 쪽은 **바로 돌아와야** 하고, 호출한 세션의 프로세스 그룹 전체에 HUP 과 TERM 이 가도 **서버는 계속** 돌아야 합니다. `server.pid` 에는 실제로 도는 서버(`server.sh`)의 PID 가 있어야 하고, 서버가 찍는 `tick` 출력은 `/srv/lab/server.out` 에 쌓여야 합니다.',
     '`$(...)` 는 그 안의 모든 프로세스가 출력 통로를 닫을 때까지 끝나지 않습니다. 백그라운드로 보내는 것만으로는 프로세스 그룹과 세션이 호출자와 그대로 이어져 있습니다. 둘을 각각 끊는 방법을 생각해 보세요.',
     "cat > /srv/lab/start.sh <<'EOF'\n#!/bin/bash\necho \"서버를 시작합니다\"\nsetsid bash /srv/lab/server.sh </dev/null >/srv/lab/server.out 2>&1 &\necho $! > /srv/lab/server.pid\necho \"시작 요청을 마쳤습니다\"\nEOF\nx=$(bash /srv/lab/start.sh); echo \"$x\"; sleep 1; tail -2 /srv/lab/server.out; kill $(cat /srv/lab/server.pid)\n\n# 서버가 출력(파이프)을 계속 쥐고 있으면 $(...) 가 서버가 끝날 때까지 안 끝난다 → 표준 출력·오류를 파일로, 입력을 /dev/null 로. 같은 프로세스 그룹이면 그룹에 가는 HUP·TERM 을 같이 맞으므로 setsid 로 새 세션(새 그룹)에서 띄운다. setsid 는 백그라운드 자식이면 exec 되어 $! 가 서버 PID 가 된다",
     DETACH, [chk('출력을 받아 가는 쪽이 기다리지 않고 바로 돌아온다',
                  DET_RUN + r'''ok=1; [ -e /srv/lab/.cap ] || ok=0
kill -s KILL -- -$g 2>/dev/null; cleanup
[ $ok -eq 1 ]'''),
              chk('세션의 프로세스 그룹에 HUP·TERM 이 가도 서버가 계속 돌고 PID 파일이 서버를 가리킨다',
                  DET_RUN + r'''[ -e /srv/lab/.cap ] || { kill -s KILL -- -$g 2>/dev/null; cleanup; exit 1; }
sleep 0.5
n1=$(wc -l < /srv/lab/hb.log 2>/dev/null || echo 0)
kill -s HUP -- -$g 2>/dev/null; kill -s TERM -- -$g 2>/dev/null
sleep 1.2
n2=$(wc -l < /srv/lab/hb.log 2>/dev/null || echo 0)
pid=$(cat /srv/lab/server.pid 2>/dev/null)
ok=0
if [ -n "$pid" ] && [ -d /proc/$pid ] && tr '\0' ' ' < /proc/$pid/cmdline | grep -q 'server[.]sh' && [ "$n2" -gt "$n1" ]; then ok=1; fi
cleanup
[ $ok -eq 1 ]'''),
              chk('서버의 출력은 server.out 에 쌓이고 호출한 쪽 화면(캡처)에는 섞이지 않는다',
                  DET_RUN + r'''[ -e /srv/lab/.cap ] || { kill -s KILL -- -$g 2>/dev/null; cleanup; exit 1; }
sleep 1
ok=0
if grep -q '^tick' /srv/lab/server.out 2>/dev/null && ! grep -q '^tick' /srv/lab/.cap; then ok=1; fi
kill -s KILL -- -$g 2>/dev/null; cleanup
[ $ok -eq 1 ]''')])
# 7
b.nt('TERM 을 받으면 지금 항목만 마치고 멈췄다가 이어서 하는 배치',
     '`/srv/lab/batch.sh` 는 `/srv/lab/items.txt` 의 항목을 하나씩 처리합니다. 항목 하나는 `process_item` 이 처리하는데, 처리 중에는 `/srv/lab/out/이름.part` 가 있다가 끝나면 `이름.out` 으로 바뀌고 `/srv/lab/processed.log` 에 이름이 한 줄 남습니다. 지금은 TERM 으로 멈추면 항목 중간에 끊겨 `.part` 가 남습니다.\n\n`batch.sh` 를 고치세요. **TERM 을 받으면 처리 중인 항목은 끝까지 마치고(`.part` 를 남기지 않고) 다음 항목은 시작하지 않은 채** 끝나야 합니다. 그리고 **다시 실행하면 이미 끝난(`.out` 이 있는) 항목은 건너뛰고** 나머지만 한 번씩 처리해, 최종적으로 모든 항목이 정확히 한 번씩 `processed.log` 에 남아야 합니다. (`item_lib.sh` 는 고치지 않습니다.)',
     '핸들러에서 곧바로 끝내 버리면 항목 처리의 어느 지점에서 끊길지 알 수 없습니다. 신호를 받았다는 사실만 기억해 두고, 끊어도 되는 지점은 어디인지 스크립트 구조에서 찾아보세요.',
     "cat > /srv/lab/batch.sh <<'EOF'\n#!/bin/bash\n. /srv/lab/item_lib.sh\nstop=0\ntrap 'stop=1' TERM\nwhile read -r item; do\n  [ \"$stop\" = 1 ] && break\n  [ -e \"/srv/lab/out/$item.out\" ] && continue\n  process_item \"$item\"\ndone < /srv/lab/items.txt\nEOF\nrm -rf /srv/lab/out /srv/lab/processed.log\nbash /srv/lab/batch.sh & p=$!; sleep 1; kill -TERM $p; wait $p\nls /srv/lab/out\nbash /srv/lab/batch.sh; sort /srv/lab/processed.log | uniq -c\n\n# trap 'exit' TERM 은 현재 명령(sleep)이 끝난 뒤 곧바로 빠져나가 항목 함수의 남은 줄(mv)을 건너뛴다 → .part 가 남는다. 핸들러는 플래그만 세우고, 루프에서 다음 항목을 시작하기 전에 플래그를 본다. 이어 하기는 .out 이 있는 항목을 건너뛰는 한 줄로 된다",
     BATCH, [chk('TERM 을 받으면 처리 중이던 항목까지만 끝내고 .part 없이 멈춘다',
                 BATCH_PRE + r'''np=0; ls /srv/lab/out/*.part >/dev/null 2>&1 && np=1
no=$(ls /srv/lab/out/*.out 2>/dev/null | wc -l)
nl=$(wc -l < /srv/lab/processed.log)
[ $np -eq 0 ] && [ "$no" -ge 1 ] && [ "$no" -le 7 ] && [ "$no" -eq "$nl" ]'''),
             chk('다시 실행하면 끝난 항목은 건너뛰고 모든 항목이 정확히 한 번씩 처리된다',
                 BATCH_PRE + r'''timeout 8 bash /srv/lab/batch.sh </dev/null >/dev/null 2>&1
no=$(ls /srv/lab/out/*.out 2>/dev/null | wc -l)
sort /srv/lab/processed.log > /srv/lab/.s; uniq -d /srv/lab/.s > /srv/lab/.d
np=0; ls /srv/lab/out/*.part >/dev/null 2>&1 && np=1
[ "$no" -eq 8 ] && [ $np -eq 0 ] && [ ! -s /srv/lab/.d ] && [ "$(wc -l < /srv/lab/processed.log)" -eq 8 ]''')])
# 8
b.nt('keep- 와 .pdf 만 남기고 지우는 스크립트가 문법 오류로 죽는다',
     '`/srv/lab/purge.sh 폴더` 는 폴더 안에서 이름이 `keep-` 로 시작하는 파일과 `.pdf` 로 끝나는 파일만 남기고 나머지 **파일**을 지우려는 스크립트인데, 실행하면 시작도 못 하고 문법 오류가 납니다.\n\n`purge.sh` 를 고치세요. 하위 폴더와 점(`.`)으로 시작하는 숨김 파일은 건드리지 않고, 공백이 든 폴더 이름과 `-` 로 시작하는 파일 이름도 안전해야 합니다. 하위 폴더가 있어도, 지울 것이 없는 폴더에서도 오류 메시지 없이 종료 코드 0 으로 끝나야 합니다. (`.PDF` 처럼 대문자 확장자는 `.pdf` 가 아닙니다.)',
     '`bash 파일` 을 돌렸을 때 나는 오류 메시지의 줄을 보세요. 쉘은 명령을 실행하기 전에 한 줄 단위로 문법을 읽는데, 그 문법을 허용하는 스위치는 어떤 명령으로 켜는지, 그리고 켜는 줄과 쓰는 줄의 위치 관계도 생각해 보세요.',
     "cat > /srv/lab/purge.sh <<'EOF'\n#!/bin/bash\ndir=$1\nshopt -s extglob\nfor f in \"$dir\"/!(keep-*|*.pdf); do\n  if [ -f \"$f\" ]; then\n    rm -f -- \"$f\"\n  fi\ndone\nexit 0\nEOF\nmkdir -p \"/srv/lab/t d\"; touch \"/srv/lab/t d/keep-1\" \"/srv/lab/t d/x.log\" \"/srv/lab/t d/a.pdf\"\nbash /srv/lab/purge.sh \"/srv/lab/t d\"; ls -A \"/srv/lab/t d\"\n\n# !(패턴) 은 확장 글롭이라 shopt -s extglob 를 켜야 한다. 쉘은 줄(또는 복합 명령)을 통째로 파싱하므로 켜는 줄이 쓰는 줄과 같은 줄·같은 함수 안에 있으면 이미 늦다. 단독 줄로 먼저 켠다. 하위 폴더에 rm -f 만 쓰면 'Is a directory' 로 종료 코드가 1 이 되므로 일반 파일만 지운다. find -maxdepth 1 -type f ! -name 'keep-*' ! -name '*.pdf' ! -name '.*' -delete 도 같은 결과다",
     PURGE, [chk('남길 것(keep-·소문자 .pdf·숨김 파일·하위 폴더)만 남고 나머지 파일이 지워진다',
                 r'''[ -f /srv/lab/purge.sh ] || exit 1
''' + PURGE_MAKE + r'''bash /srv/lab/purge.sh "$d" </dev/null >/dev/null 2>&1; rc=$?
(cd "$d" && LC_ALL=C ls -A) > /srv/lab/.got
printf '.cfg%s\na%s.pdf\nkeep-1%s.txt\nkeep-2%s\nsub\n' $t $t $t $t > /srv/lab/.exp
ok=0; cmp -s /srv/lab/.got /srv/lab/.exp && [ -e "$d/sub/x.log" ] && [ $rc -eq 0 ] && ok=1
rm -rf "$d"
[ $ok -eq 1 ]'''),
             chk('지울 것이 없는 폴더는 그대로 두고 오류 없이 끝난다',
                 r'''[ -f /srv/lab/purge.sh ] || exit 1
t=$(date +%s%N); d="/srv/lab/keep dir $t"; rm -rf "$d"; mkdir -p "$d"
: > "$d/keep-a"; : > "$d/r.pdf"
bash /srv/lab/purge.sh "$d" </dev/null > /srv/lab/.o 2>&1; rc=$?
n=$(ls -A "$d" | wc -l)
rm -rf "$d"
[ $rc -eq 0 ] && [ "$n" -eq 2 ] && [ ! -s /srv/lab/.o ]''')])
# 9
b.choice('서브쉘 안에서 $$ 와 $BASHPID',
         '쉘 스크립트에서 바깥에서 `echo $$ $BASHPID` 를 하면 두 값이 같은 PID 로 찍힙니다. 같은 명령을 괄호 `( echo $$ $BASHPID )` 로 만든 **서브쉘** 안에서 실행하면 어떻게 될까요?',
         '서브쉘은 새 프로세스입니다.',
         ['`$$` 는 바깥 그대로, `$BASHPID` 만 새 번호', '`$$` 와 `$BASHPID` 모두 새 번호로 바뀐다', '`$$` 와 `$BASHPID` 모두 바깥 번호 그대로다', '`$$` 만 새 번호이고 `$BASHPID` 는 그대로다'], 0,
         '`$$` 는 서브쉘 안에서도 처음 시작한 쉘의 PID 를 그대로 돌려줍니다. 반면 `$BASHPID` 는 지금 코드를 실행 중인 쉘 프로세스의 PID 라서, `( )` 나 `$( )`, 파이프의 각 단계처럼 서브쉘이 되면 새 번호가 됩니다. 그래서 서브쉘마다 따로 임시 파일 이름을 만들려면 `$$` 가 아니라 `$BASHPID` 가 맞습니다.')
# 10
b.fill('실행하지 않고 문법만 검사하기',
       '배포 전에 스크립트 `deploy.sh` 를 **실행하지 않고** 문법 오류만 검사하려고 합니다. 빈칸에 알맞은 옵션을 넣으세요.',
       '검사만 하고 명령은 하나도 실행하지 않는 옵션입니다. 실행 과정을 보여 주는 옵션과는 다릅니다.',
       'bash {0} deploy.sh', ['-n', '-x', '-v', '-e'], [0],
       '`bash -n` 은 스크립트를 읽어 문법만 검사하고 명령은 실행하지 않습니다. -x 는 실행하면서 각 명령을 따라 찍고, -v 는 읽는 줄을 그대로 찍으며 실행도 합니다. -e 는 명령이 실패하면 즉시 끝내라는 옵션입니다.')
# 11
b.order('멈추지 않게 앞에서 돌던 작업을 세션에서 떼어 내기',
        '터미널 앞쪽에서 오래 걸리는 작업을 돌리다가, 이대로 접속을 끊어도 작업이 계속 돌게 하려고 합니다. 쉘의 작업 목록에서 뗀 작업은 `bg` 나 `fg` 로 다룰 수 없고, 멈춘 채로 떼면 쉘을 닫아도 계속 멈춰 있습니다. 가장 알맞은 순서로 놓으세요.',
        '앞에서 도는 작업을 어떻게 일단 세워야 쉘에게 다른 명령을 시킬 수 있는지부터 떠올려 보세요.',
        ['bg 로 멈춘 작업을 뒤에서 다시 돌린다', '쉘을 닫고 접속을 끊는다', 'Ctrl+Z 로 앞에서 도는 작업을 멈춘다', 'disown 으로 그 작업을 쉘의 작업 목록에서 뗀다'], [2, 0, 3, 1],
        'Ctrl+Z 로 작업을 멈춰 프롬프트를 되찾고, `bg` 로 뒤에서 다시 돌게 한 다음, `disown` 으로 쉘의 작업 목록에서 떼어야 쉘이 닫힐 때 HUP 을 보내지 않습니다. 떼어 낸 뒤에는 `bg` 가 그 작업을 찾지 못하고, 멈춘 채로 떼면 계속 멈춰 있으므로 반드시 다시 돌게 한 뒤에 뗍니다. 마지막에 쉘을 닫습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# source 로 읽은 파일의 set -e, cd, IFS 는 부른 셸에 그대로 남는다. 셋 다 없애고 파일을 절대 경로로 읽는다. exit 는 부른 셸을 닫으므로 return 으로 바꾼다
```edit /srv/lab/env.sh
-set -e
-cd /srv/lab/app
-IFS=,
-if [ ! -f app.conf ]; then
+conf=/srv/lab/app/app.conf
+if [ ! -f "$conf" ]; then
   echo "app.conf 가 없습니다" >&2
-  exit 1
+  return 1
 fi
```

# 쉼표로 나눠 세는 일은 IFS 를 건드리지 않고 tr 과 wc 로 한다
```edit /srv/lab/env.sh
 APP_ENV=staging
-APP_PORT=$(grep '^port=' app.conf | cut -d= -f2)
-n=0
-for f in $(grep '^features=' app.conf | cut -d= -f2); do
-  n=$((n+1))
-done
-APP_FEATURES=$n
+APP_PORT=$(grep '^port=' "$conf" | cut -d= -f2)
+APP_FEATURES=$(grep '^features=' "$conf" | cut -d= -f2 | tr ',' '\\n' | wc -l)
 export APP_ENV APP_PORT APP_FEATURES
```

# 폴더가 그대로인지, 값이 들어왔는지 새 셸에서 본다
bash -c 'cd /usr; . /srv/lab/env.sh; echo "$PWD $APP_PORT $APP_FEATURES"'

# source 로 읽히는 파일은 부른 셸의 일부처럼 돈다. 그래서 변수 말고는 아무것도 남기지 않게 쓴다''',
    2: '''# 앱을 뒤에서(&) 띄우고 PID 를 기억한 뒤, TERM 을 받으면 앱에 그대로 전한다. wait 는 신호를 받으면 앱이 아직 살아 있어도 돌아오므로(코드 128 초과) 한 번 더 기다린다
```edit /srv/lab/run.sh
 echo $$ > /srv/lab/run.pid
-bash /srv/lab/app.sh
+bash /srv/lab/app.sh &
+child=$!
+trap 'kill -TERM $child 2>/dev/null' TERM
+wait $child
 rc=$?
+if [ $rc -gt 128 ] && kill -0 $child 2>/dev/null; then
+  wait $child
+  rc=$?
+fi
 rm -f /srv/lab/run.pid
```

# 한 번 띄우고 TERM 을 보내 본다
rm -f /srv/lab/app.log
bash /srv/lab/run.sh & sleep 1; kill -TERM $(cat /srv/lab/run.pid); wait; cat /srv/lab/app.log

# 컨테이너의 시작 스크립트도 같은 문제를 겪는다. 뒷정리가 없으면 exec 로 앱에 자리를 넘기는 것이 더 간단하다''',
    7: '''# TERM 을 받으면 표시(stop=1)만 해 두고, 다음 항목을 시작하기 전에 그 표시를 본다. 이미 끝난(.out 이 있는) 항목은 건너뛴다
```edit /srv/lab/batch.sh
 . /srv/lab/item_lib.sh
+stop=0
+trap 'stop=1' TERM
 while read -r item; do
+  [ "$stop" = 1 ] && break
+  [ -e "/srv/lab/out/$item.out" ] && continue
   process_item "$item"
```

# 처음부터 돌리다가 중간에 멈춰 보고, 다시 돌려 나머지를 마친다
rm -rf /srv/lab/out /srv/lab/processed.log
bash /srv/lab/batch.sh & sleep 1; kill -TERM $!; wait; ls /srv/lab/out
bash /srv/lab/batch.sh
sort /srv/lab/processed.log | uniq -c

# trap 안에서 바로 exit 하면 처리하던 항목의 뒷부분을 건너뛰어 .part 가 남는다''',
})

if __name__ == '__main__':
    preview(b)
