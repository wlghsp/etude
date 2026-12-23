import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 723: 단원 55(쉘 스크립트와 작업 제어)의 짝 실습 6 — 이 단원에 이미 붙은 479·649·660·677·692·710 과 겹치지 않는 7개 과제.
# 비교한 기존 세트: 리눅스 터미널 전체(DB) + 단원 55 퀴즈 + 형제 파일 640~722 의 과제·퀴즈 제목(특히 689·691·698·708·718 의 스크립트 과제).
#  - 이미 있는 것(피함): "$@"·shift·getopts·set -eu·배열·연관 배열·mapfile·local·trap EXIT/ERR(479·660·677), timeout·재시도·case 서비스·xargs -P·kill -0·CRLF·base64(649),
#    wait -n 끝나는 순서 보고·함수 라이브러리·호출자 변수 덮어쓰기(660), flock 가드·heredoc 생성·PIPESTATUS(677), 파이프 뒤 while·mkfifo·export -f·USR1·sh 문법·08 진수·exec 로그(692),
#    source 부작용(exit/return)·TERM 전달 래퍼·남의 PID 기다리기·echo 함정·환경 변수 점검·setsid·TERM 뒤 이어서 하는 배치·extglob(710), [ a > b ] 가 파일을 만드는 비교(689),
#    ((n++)) 와 set -e(691), local x=$(cmd) 와 $? 가림(698), 종료 신호로 lock 정리(651), 프로세스 그룹 kill(661).
#  - 1 파이프로 띄운 백그라운드의 $! 는 마지막 명령의 PID: 229·267 의 퀴즈는 "$! 가 방금 띄운 작업의 PID" 까지만 묻는다(파이프 얘기 없음). 649 의 PID 파일 서비스는 단일 명령이다.
#    sed 로 접두어를 붙이려고 파이프를 쓰면 PID 파일이 sed 를 가리켜 stop 이 앱을 못 끄는 사고를 고친다. (SIGPIPE 를 무시하는 앱이라 sed 만 죽으면 앱이 남는다)
#  - 2 같은 이름 함수가 자기 자신을 불러 무한 재귀(ls·cd 래퍼): 660 의 type -a 퀴즈는 이름이 둘일 때 읽는 법, 213 은 command -v 종류 보기. command/builtin 으로 원래 것을 부르는 실습은 없다.
#  - 3 동시 실행 개수를 3개로 묶고 결과는 입력 순서로: 649 는 xargs -P 시간 확인, 660 은 wait -n 으로 "끝나는 순서" 보고 + 종료 코드. 여기는 상한(최대 동시 수)과 "끝나는 순서와 무관한 입력 순서 출력"이다.
#  - 4 trap 에 따옴표 쌍을 잘못 써서 정의 시점의 값으로 굳는 버그: 479·207 은 trap EXIT 가 도는 정상 예, 651 은 신호를 받아 lock 을 치운다. 여기는 "$변수가 trap 을 건 순간에 펼쳐진다".
#  - 5 값이 비어 있는 것과 정해지지 않은 것의 구분(${V-x} 와 ${V:-x}): 350 은 ${NAME:-guest} 한 가지, 677 은 ${1:?}. 두 변수를 서로 다르게 다뤄야 해서 무조건 바꾸면 틀린다.
#  - 6 if 로 부른 함수 안에서는 set -e 가 꺼진다: 197 의 퀴즈가 "set -e 가 멈추지 않는 경우" 를 글로만 묻는다. 479 는 set -eu 기본 동작, 691 은 ((n++)). 여기는 단계가 실패했는데 다음 단계가 이어지는 배포 스크립트를 고친다.
#  - 7 쉘 확장만으로 문자열 다듬기(길이·일부 떼기·대소문자): 193 은 확장자 떼기 퀴즈, 648 은 ${var%/*}, 677 은 ${s//a/b}. 외부 프로그램이 없는 환경(env -i, PATH 없음)에서 돌게 한다.
#  - 퀴즈: 선택(exit 256 이 0 이 되는 이유)·빈칸($_ 로 앞 명령의 마지막 인자 쓰기)·순서(쉘 확장 단계 순서) — 리눅스 전체에서 exit 256·$_·확장 단계 순서가 나오지 않는다(DB·파일 grep 확인).
# 샌드박스(etude-linux, Ubuntu 22.04): bash 5.1, sh=dash, flock·setsid·timeout 있음, python3·crontab 없음. 학습자는 root.
# 체크는 dash 로 돌므로 체크 안에서는 POSIX 문법만 쓰고, 학습자의 스크립트만 bash 로 실행한다. 체크에서 프로세스를 찾을 때는 [e]mitter 처럼 괄호 트릭을 쓴다.

CLEAN = ("pkill -f '^(/bin/|/usr/bin/)?bash /srv/lab/' 2>/dev/null; pkill -f '^(/bin/|/usr/bin/)?bash /srv/lab/emitter' 2>/dev/null; "
         "rm -rf /srv/lab /tmp/*.txt /tmp/.c723*; mkdir -p /srv/lab")

# ---------------------------------------------------------------- 1 $! 와 파이프
EMIT = CLEAN + r"""
cat > /srv/lab/emitter.sh <<'EOF'
#!/bin/bash
# 0.3초마다 한 줄씩 내보내는 시험용 앱. 서버 프로그램이 흔히 그렇듯 SIGPIPE 는 무시한다.
trap '' PIPE
n=0
while true; do
  n=$((n+1))
  echo "tick $n"
  sleep 0.3
done
EOF
cat > /srv/lab/start.sh <<'EOF'
#!/bin/bash
# 앱을 띄우고 PID 를 emitter.pid 에 적는다. 앱의 출력은 줄마다 [emitter] 를 붙여 emitter.log 에 쌓는다.
bash /srv/lab/emitter.sh 2>&1 | sed -u 's/^/[emitter] /' >> /srv/lab/emitter.log &
echo $! > /srv/lab/emitter.pid
EOF
cat > /srv/lab/stop.sh <<'EOF'
#!/bin/bash
kill "$(cat /srv/lab/emitter.pid)"
EOF
(cd /srv/lab && md5sum emitter.sh stop.sh > /srv/lab/.sum)
"""

EM_START = r"""pkill -f '[e]mitter\.sh' 2>/dev/null; sleep 0.3; rm -f /srv/lab/emitter.pid /srv/lab/emitter.log
[ -f /srv/lab/start.sh ] || exit 1
bash /srv/lab/start.sh </dev/null >/tmp/.c723o 2>&1
i=0; p=; while [ $i -lt 10 ]; do p=$(cat /srv/lab/emitter.pid 2>/dev/null); [ -n "$p" ] && break; sleep 0.2; i=$((i+1)); done
"""

# ---------------------------------------------------------------- 2 함수가 같은 이름 명령을 가릴 때
OPS = CLEAN + r"""
mkdir -p /srv/lab/data
cat > /srv/lab/ops.sh <<'EOF'
# 운영 도우미 함수 모음. 점검 스크립트들이 `. /srv/lab/ops.sh` 로 읽어서 쓴다.
FUNCNEST=20   # 함수가 끝없이 자기 자신을 부르는 사고를 막는 안전장치

# ls 를 부를 때마다 기록을 남기고, 한 줄에 하나씩 보여 준다
ls() {
  echo "ls $*" >> /srv/lab/ops.log
  ls -1 "$@"
}

# cd 를 부를 때마다 기록을 남긴다
cd() {
  echo "cd $*" >> /srv/lab/ops.log
  cd "$@"
}
EOF
printf 'x\n' > /srv/lab/data/report.txt
printf 'y\n' > /srv/lab/data/notes.txt
cat > /srv/lab/check_data.sh <<'EOF'
#!/bin/bash
# 점검 스크립트 예: ops.sh 의 함수로 data 폴더를 본다
. /srv/lab/ops.sh
cd /srv/lab/data
ls
EOF
"""

OPS_T = r"""[ -f /srv/lab/ops.sh ] || exit 1
d=/tmp/.c723d; rm -rf $d; mkdir -p $d; t=$(date +%s%N)
: > $d/f${t}b; : > $d/f${t}a; mkdir $d/sub${t}
rm -f /srv/lab/ops.log /tmp/.c723o1 /tmp/.c723o2 /tmp/.c723o3
cat > /tmp/.c723t.sh <<'EOT'
. /srv/lab/ops.sh
d=$1
ls "$d" > /tmp/.c723o1
cd "$d"
pwd > /tmp/.c723o2
type -t ls > /tmp/.c723o3; type -t cd >> /tmp/.c723o3
EOT
(ulimit -v 400000; timeout 5 bash /tmp/.c723t.sh "$d" </dev/null >/dev/null 2>&1)
"""

# ---------------------------------------------------------------- 3 동시 실행 개수 제한
POOL = CLEAN + r"""
mkdir -p /srv/lab/run
cat > /srv/lab/probe.sh <<'EOF'
#!/bin/bash
# 사용: probe.sh 이름 — probe.cfg 의 "이름 걸리는초 결과" 줄대로 일하는 척하고 "이름: 결과" 를 출력한다
name=$1
read -r _ delay res < <(grep "^$name " /srv/lab/probe.cfg)
mkdir "/srv/lab/run/$name"
ls /srv/lab/run | wc -l >> /srv/lab/peak.log
echo "$name $(cat /srv/lab/.token 2>/dev/null)" >> /srv/lab/ran.log
sleep "$delay"
rmdir "/srv/lab/run/$name"
echo "$name: $res"
EOF
cat > /srv/lab/probe.cfg <<'EOF'
zeta-api 1.0 ok
alpha-db 0.2 ok
mid-cache 0.4 FAIL
beta-web 0.6 ok
omega-queue 0.2 ok
gamma-auth 0.8 FAIL
delta-mail 0.3 ok
kappa-search 0.2 ok
EOF
printf 'zeta-api\nalpha-db\nmid-cache\nbeta-web\nomega-queue\ngamma-auth\ndelta-mail\nkappa-search\n' > /srv/lab/hosts.txt
cp /srv/lab/probe.cfg /srv/lab/.probe.orig
chmod +x /srv/lab/probe.sh
"""

POOL_PRE = r"""trap 'cp /srv/lab/.probe.orig /srv/lab/probe.cfg 2>/dev/null; rm -rf /srv/lab/run' EXIT
[ -f /srv/lab/runall.sh ] || exit 1
cp /srv/lab/.probe.orig /srv/lab/probe.cfg
rm -rf /srv/lab/run /srv/lab/peak.log /srv/lab/ran.log; mkdir -p /srv/lab/run
tk=$(date +%s%N); echo $tk > /srv/lab/.token
ran() { while read -r n; do echo "$n $tk"; done < "$1" | sort > /tmp/.c723r1; sort /srv/lab/ran.log > /tmp/.c723r2 2>/dev/null; cmp -s /tmp/.c723r1 /tmp/.c723r2; }
"""

POOL_B = r"""cat > /srv/lab/probe.cfg <<'EOF'
node-q 0.9 ok
zulu-edge 0.3 ok
app-7 0.5 FAIL
ingest 0.2 ok
mail-out 0.7 ok
db-replica 0.2 FAIL
cache-z 0.4 ok
auth 0.2 ok
batch-02 0.6 ok
proxy-1 0.3 FAIL
EOF
printf 'node-q\nzulu-edge\napp-7\ningest\nmail-out\ndb-replica\ncache-z\nauth\nbatch-02\nproxy-1\n' > /tmp/.c723hb
"""

# 목록 파일($1)과 probe.cfg 에서 기대 출력을 만든다
POOL_EXPECT = r"""exp() { while read -r n; do grep "^$n " /srv/lab/probe.cfg | awk '{print $1": "$3}'; done < "$1"; }
"""

# ---------------------------------------------------------------- 4 trap 따옴표
BATCH = CLEAN + r"""
cat > /srv/lab/batch.sh <<'EOF'
#!/bin/bash
# 사용: batch.sh 항목파일 — 줄마다 항목 하나. 항목마다 임시 파일을 만들어 처리하고 지운다.
done_count=0
tmp=""
trap "echo processed=$done_count > /srv/lab/summary.txt; rm -f $tmp" EXIT

while read -r item; do
  tmp=$(mktemp /srv/lab/work.XXXXXX)
  echo "$item" > "$tmp"
  if [ "$item" = BAD ]; then
    echo "항목 BAD 에서 오류" >&2
    exit 3
  fi
  done_count=$((done_count+1))
  rm -f "$tmp"
done < "$1"
EOF
printf 'jan\nfeb\nmar\n' > /srv/lab/items.txt
"""

BATCH_RUN = r"""[ -f /srv/lab/batch.sh ] || exit 1
t=$(date +%s%N)
mk() { : > /tmp/.c723i; i=0; while [ $i -lt $1 ]; do echo "it$t.$i" >> /tmp/.c723i; i=$((i+1)); done; }
runb() { rm -f /srv/lab/summary.txt /srv/lab/work.*; timeout 8 bash /srv/lab/batch.sh /tmp/.c723i >/dev/null 2>&1 </dev/null; echo $?; }
left() { ls /srv/lab | grep -c '^work\.'; }
"""

# ---------------------------------------------------------------- 5 비어 있음과 정해지지 않음
RENDER = CLEAN + r"""
cat > /srv/lab/render.sh <<'EOF'
#!/bin/bash
# 사용: [PREFIX=접두어] [TAG=태그] render.sh 이름 — 로그 파일 이름을 출력한다
prefix=${PREFIX:-app-}
tag=${TAG:-prod}
echo "${prefix}$1-${tag}.log"
EOF
"""

REN_PRE = r"""[ -f /srv/lab/render.sh ] || exit 1
n=svc$(date +%s%N)
r() { env "$@" bash /srv/lab/render.sh "$n" </dev/null 2>/dev/null; }
"""

# ---------------------------------------------------------------- 6 if 안의 set -e
DEPLOY = CLEAN + r"""
mkdir -p /srv/lab/steps
cat > /srv/lab/steps/.tmpl <<'EOF'
#!/bin/bash
me=${0##*/}
echo "$me" >> /srv/lab/calls.log
[ "$(cat /srv/lab/fail_at 2>/dev/null)" = "$me" ] && exit 1
exit 0
EOF
for s in build migrate restart rollback; do cp /srv/lab/steps/.tmpl /srv/lab/steps/$s; chmod +x /srv/lab/steps/$s; done
rm /srv/lab/steps/.tmpl
(cd /srv/lab/steps && md5sum build migrate restart rollback > /srv/lab/.sum)
cat > /srv/lab/deploy.sh <<'EOF'
#!/bin/bash
set -e

deploy() {
  /srv/lab/steps/build
  /srv/lab/steps/migrate
  /srv/lab/steps/restart
  echo "배포 완료"
}

if deploy; then
  echo "SUCCESS"
else
  echo "ROLLBACK"
  /srv/lab/steps/rollback
fi
EOF
"""

DEP_PRE = r"""trap 'rm -f /srv/lab/fail_at /srv/lab/calls.log' EXIT
[ -f /srv/lab/deploy.sh ] || exit 1
runc() { rm -f /srv/lab/calls.log; printf '%s' "$1" > /srv/lab/fail_at; timeout 8 bash /srv/lab/deploy.sh > /tmp/.c723o 2>/dev/null </dev/null; tr '\n' ',' < /srv/lab/calls.log; }
"""

# ---------------------------------------------------------------- 7 쉘 확장만으로
NORM = CLEAN + r"""
printf 'Report_Q3.PDF\narchive.v2.TGZ\nMakefile\nab.TXT\n\nReadMe.Md\n' > /srv/lab/names.txt
"""

b = SetBuilder(723, '쉘 스크립트 손연습 5: 파이프 뒤 $! 의 PID, 같은 이름 함수 감싸기, 동시 실행 개수 제한, trap 따옴표 시점, 비어 있음과 없음 구분, if 안의 set -e, 쉘 확장만으로 문자열 다듬기',
               '퀴즈로 읽은 쉘 스크립트·작업 제어 함정을 직접 고치고 만들어 봅니다. 파이프로 띄운 백그라운드 작업의 $! 가 가리키는 프로세스, ls·cd 를 감싼 함수가 끝없이 자기 자신을 부르는 문제, 동시에 도는 작업을 3개로 묶고 결과는 입력 순서로 내기, trap 문자열의 변수가 언제 값으로 바뀌는지, 변수가 비어 있는 것과 정해지지 않은 것의 차이, if 로 부른 함수 안에서 꺼지는 set -e, 외부 프로그램 없이 쉘 확장만으로 문자열 다듬기를 다룹니다.',
               'linux', '리눅스', 55, 90, '🔧',
               [{"title": "Bash Reference: Job Control Builtins", "url": "https://www.gnu.org/software/bash/manual/html_node/Job-Control-Builtins.html"},
                {"title": "Bash Reference: Shell Functions", "url": "https://www.gnu.org/software/bash/manual/html_node/Shell-Functions.html"},
                {"title": "Bash Reference: Shell Parameter Expansion", "url": "https://www.gnu.org/software/bash/manual/html_node/Shell-Parameter-Expansion.html"},
                {"title": "Bash Reference: The Set Builtin", "url": "https://www.gnu.org/software/bash/manual/html_node/The-Set-Builtin.html"},
                {"title": "Bash Reference: Bourne Shell Builtins (trap)", "url": "https://www.gnu.org/software/bash/manual/html_node/Bourne-Shell-Builtins.html"}], 723)

# 1
b.nt('stop.sh 로 꺼도 앱이 살아 있다: PID 파일이 엉뚱한 프로세스를 가리킨다',
     '`/srv/lab/start.sh` 는 시험용 앱 `/srv/lab/emitter.sh` 를 띄우고, 앱이 내보내는 줄마다 `[emitter] ` 를 붙여 `/srv/lab/emitter.log` 에 쌓으면서 PID 를 `/srv/lab/emitter.pid` 에 적습니다. `/srv/lab/stop.sh` 는 그 PID 에 `kill` 을 보냅니다.\n\n그런데 `bash /srv/lab/start.sh` 뒤에 `bash /srv/lab/stop.sh` 를 하면 로그에 줄이 더 안 쌓이는데도 앱 프로세스는 계속 돕니다. (앱은 서버 프로그램처럼 SIGPIPE 를 무시합니다.)\n\n`stop.sh` 는 건드리지 말고 **`start.sh` 만 고쳐서**, PID 파일에 앱의 PID 가 적히고 줄마다 `[emitter] ` 가 붙어 로그에 쌓이게 하세요. 채점은 `start.sh` 를 직접 실행해 봅니다.',
     '`$!` 는 "마지막으로 백그라운드에 보낸 **작업**" 의 PID 인데, 파이프로 이어 붙인 명령이 한 작업일 때 그중 누구의 PID 가 담기는지 `ps` 로 확인해 보세요. 접두어를 붙이는 쪽을 파이프 없이 연결할 방법도 있습니다.',
     "cat > /srv/lab/start.sh <<'EOF'\n#!/bin/bash\nbash /srv/lab/emitter.sh > >(sed -u 's/^/[emitter] /' >> /srv/lab/emitter.log) 2>&1 &\necho $! > /srv/lab/emitter.pid\nEOF\nbash /srv/lab/start.sh\nsleep 1\nps -o pid,args -p \"$(cat /srv/lab/emitter.pid)\"\ntail -n 2 /srv/lab/emitter.log\nbash /srv/lab/stop.sh\n\n# a | b & 에서 $! 는 파이프 맨 끝(b)의 PID 다. 그래서 sed 의 PID 가 파일에 적혔고, stop 은 sed 만 죽였다. 리다이렉션에 프로세스 치환 > >(...) 을 쓰면 앱 자신이 백그라운드 작업이 되어 $! 가 앱의 PID 가 된다",
     EMIT, [chk('emitter.sh 와 stop.sh 는 그대로다', 'cd /srv/lab && md5sum -c /srv/lab/.sum >/dev/null 2>&1'),
            chk('start.sh 가 PID 파일에 앱(emitter)의 PID 를 적는다',
                EM_START + r'''[ -n "$p" ] || { pkill -f '[e]mitter\.sh' 2>/dev/null; exit 1; }
sleep 0.3
if tr '\0' ' ' < /proc/$p/cmdline 2>/dev/null | grep -q '[e]mitter\.sh'; then r=0; else r=1; fi
pkill -f '[e]mitter\.sh' 2>/dev/null
exit $r'''),
            chk('앱의 출력이 줄마다 접두어가 붙어 emitter.log 에 계속 쌓인다',
                EM_START + r'''i=0; n=0; while [ $i -lt 15 ]; do n=$(grep -c '^\[emitter\] tick [0-9][0-9]*$' /srv/lab/emitter.log 2>/dev/null); [ "$n" -ge 3 ] && break; sleep 0.2; i=$((i+1)); done
bad=$(grep -vc '^\[emitter\] ' /srv/lab/emitter.log 2>/dev/null)
pkill -f '[e]mitter\.sh' 2>/dev/null
[ "$n" -ge 3 ] && [ "$bad" = 0 ]'''),
            chk('stop.sh 를 실행하면 앱이 실제로 끝난다',
                EM_START + r'''[ -n "$p" ] || { pkill -f '[e]mitter\.sh' 2>/dev/null; exit 1; }
bash /srv/lab/stop.sh </dev/null >/dev/null 2>&1
i=0; alive=1; while [ $i -lt 15 ]; do pgrep -f '[e]mitter\.sh' >/dev/null || { alive=0; break; }; sleep 0.2; i=$((i+1)); done
pkill -f '[e]mitter\.sh' 2>/dev/null
[ "$alive" = 0 ]''')])
# 2
b.nt('ls 와 cd 를 감싼 함수가 끝없이 자기 자신을 부른다',
     '팀의 점검 스크립트들은 `. /srv/lab/ops.sh` 로 도우미 함수를 읽어 씁니다. `ops.sh` 는 `ls` 와 `cd` 를 같은 이름의 함수로 **감싸서**, 부를 때마다 `/srv/lab/ops.log` 에 기록을 남긴 뒤 원래 일을 하게 만든 파일입니다.\n\n그런데 `bash /srv/lab/check_data.sh` 를 돌리면 `maximum function nesting level exceeded` 오류가 나고 아무것도 못 합니다.\n\n`ops.sh` 를 고쳐서 두 함수가 **같은 이름 그대로 남아 있으면서** (기록을 남기고) 진짜 `ls -1` 과 `cd` 가 일하게 하세요. 안전장치 줄은 그대로 두어도 됩니다. 채점은 새 폴더로 다시 읽어 봅니다.',
     '함수 안에서 `ls` 라고 쓰면 쉘은 무엇을 먼저 찾을까요? 함수나 별칭을 건너뛰고 쉘 내장이나 실제 프로그램을 직접 부르는 방법을 찾아 보세요. `cd` 는 프로그램이 아니라 쉘 안에 들어 있는 명령입니다.',
     "cat > /srv/lab/ops.sh <<'EOF'\n# 운영 도우미 함수 모음.\nFUNCNEST=20\nls() {\n  echo \"ls $*\" >> /srv/lab/ops.log\n  command ls -1 \"$@\"\n}\ncd() {\n  echo \"cd $*\" >> /srv/lab/ops.log\n  builtin cd \"$@\"\n}\nEOF\nbash /srv/lab/check_data.sh\ncat /srv/lab/ops.log\n\n# 함수 안의 ls 도 이름 찾기에서 함수 ls 를 먼저 만나 자기 자신을 부른다. command ls 는 함수·별칭을 건너뛰고 프로그램을, builtin cd 는 쉘 내장을 부른다 (/bin/ls 처럼 경로를 써도 된다)",
     OPS, [chk('감싼 ls 가 기록을 남기고 폴더 내용을 한 줄에 하나씩 보여 준다',
               OPS_T + r'''exp=$(ls -1 $d); [ -s /tmp/.c723o1 ] && [ "$(cat /tmp/.c723o1)" = "$exp" ]'''),
           chk('감싼 cd 가 실제로 그 폴더로 옮겨 간다',
               OPS_T + r'''[ "$(cat /tmp/.c723o2 2>/dev/null)" = "$d" ]'''),
           chk('두 함수는 이름 그대로 남아 있고 호출마다 기록이 한 줄씩 남는다',
               OPS_T + r'''printf 'function\nfunction\n' > /tmp/.c723x1; cmp -s /tmp/.c723o3 /tmp/.c723x1 || exit 1
printf 'ls %s\ncd %s\n' "$d" "$d" > /tmp/.c723x2; cmp -s /srv/lab/ops.log /tmp/.c723x2''')])
# 3
b.nt('동시에 3개까지만 돌리고 결과는 목록 순서대로 내기',
     '`/srv/lab/hosts.txt` 에는 점검할 서버 이름이 한 줄에 하나씩 있고, `/srv/lab/probe.sh 이름` 은 그 서버를 점검하는 척하며 잠깐 걸린 뒤 `이름: ok` 또는 `이름: FAIL` 한 줄을 출력합니다. 서버마다 걸리는 시간이 다릅니다.\n\n`/srv/lab/runall.sh 목록파일` 을 만드세요.\n\n- 목록의 서버를 `probe.sh` 로 점검하되 **동시에 3개를 넘게 돌리지 않습니다** (점검은 목록의 서버마다 `probe.sh` 를 실제로 한 번씩 돌려야 합니다). 하나씩 차례로만 돌려도 안 됩니다.\n- 모든 점검이 끝나면 결과 줄을 **목록에 적힌 순서대로** 출력합니다. 먼저 끝난 것이 앞에 오면 안 됩니다.\n\n채점은 다른 목록 파일과 다른 설정으로도 다시 돌려 봅니다.',
     '지금 돌고 있는 백그라운드 작업이 몇 개인지 쉘이 알려 주는 방법과, 그중 하나가 끝날 때까지 기다리는 방법이 각각 있습니다. 결과를 바로 찍으면 끝나는 순서대로 나오므로 따로 보관했다가 한꺼번에 내야 합니다.',
     "cat > /srv/lab/runall.sh <<'EOF'\n#!/bin/bash\nout=$(mktemp -d)\ni=0\nwhile read -r name; do\n  [ -z \"$name\" ] && continue\n  while [ \"$(jobs -rp | wc -l)\" -ge 3 ]; do wait -n; done\n  i=$((i+1))\n  bash /srv/lab/probe.sh \"$name\" > \"$out/$i\" &\ndone < \"$1\"\nwait\nfor ((k=1; k<=i; k++)); do cat \"$out/$k\"; done\nrm -rf \"$out\"\nEOF\nbash /srv/lab/runall.sh /srv/lab/hosts.txt\nsort -n /srv/lab/peak.log | tail -1\n\n# 돌고 있는 작업 수는 jobs -r 로 세고, 3개가 차면 wait -n 으로 하나가 끝나길 기다린다. 결과는 작업별 파일에 받아 두었다가 번호 순서로 합친다 (xargs -P 3 로 돌리고 결과 파일을 순서대로 합쳐도 된다)",
     POOL, [chk('결과가 끝나는 순서가 아니라 목록 순서대로 나온다',
                POOL_PRE + POOL_EXPECT + r'''timeout 10 bash /srv/lab/runall.sh /srv/lab/hosts.txt > /tmp/.c723a 2>/dev/null </dev/null
exp /srv/lab/hosts.txt > /tmp/.c723e; [ -s /tmp/.c723a ] && cmp -s /tmp/.c723a /tmp/.c723e'''),
            chk('동시에 도는 점검이 둘 이상이고 3개를 넘지 않는다',
                POOL_PRE + r'''timeout 10 bash /srv/lab/runall.sh /srv/lab/hosts.txt >/dev/null 2>&1 </dev/null
m=$(sort -n /srv/lab/peak.log 2>/dev/null | tail -1); [ -n "$m" ] && [ "$m" -ge 2 ] && [ "$m" -le 3 ] && ran /srv/lab/hosts.txt'''),
            chk('다른 목록과 설정으로 다시 돌려도 순서와 동시 개수가 맞다',
                POOL_PRE + POOL_EXPECT + POOL_B + r'''timeout 10 bash /srv/lab/runall.sh /tmp/.c723hb > /tmp/.c723a 2>/dev/null </dev/null
exp /tmp/.c723hb > /tmp/.c723e; cmp -s /tmp/.c723a /tmp/.c723e || exit 1
m=$(sort -n /srv/lab/peak.log 2>/dev/null | tail -1); [ -n "$m" ] && [ "$m" -ge 2 ] && [ "$m" -le 3 ] && ran /tmp/.c723hb''')])
# 4
b.nt('중간에 멈춰도 처리 개수를 남기고 임시 파일을 지워야 하는 배치',
     '`bash /srv/lab/batch.sh 항목파일` 은 줄마다 항목 하나를 임시 파일(`/srv/lab/work.*`)에 담아 처리합니다. 스크립트가 끝날 때는 **정상이든 오류든** `/srv/lab/summary.txt` 에 `processed=처리를 마친 항목 수` 를 적고, 그때 처리 중이던 임시 파일을 지우도록 `trap` 을 걸어 두었습니다. 항목 이름이 `BAD` 이면 오류로 `exit 3` 하며 멈춥니다.\n\n그런데 `bash /srv/lab/batch.sh /srv/lab/items.txt` 를 돌려도 `summary.txt` 는 늘 `processed=0` 이고, `BAD` 에서 멈추면 `work.*` 파일이 남습니다. 종료 코드(3)는 그대로 유지하면서 고치세요. 채점은 항목 수와 위치를 바꿔 가며 돌려 봅니다.',
     '`trap 문자열` 안의 `$변수` 는 trap 이 **실행될 때** 가 아니라 다른 때에 값으로 바뀔 수 있습니다. 문자열을 감싼 따옴표 종류에 따라 언제 바뀌는지 확인해 보세요.',
     "sed -i \"s|^trap .*|trap 'echo processed=\\$done_count > /srv/lab/summary.txt; rm -f \\\"\\$tmp\\\"' EXIT|\" /srv/lab/batch.sh\ngrep '^trap' /srv/lab/batch.sh\nbash /srv/lab/batch.sh /srv/lab/items.txt; cat /srv/lab/summary.txt\n\n# trap \"...\" 의 $done_count·$tmp 는 trap 을 거는 그 줄에서 0 과 빈 값으로 굳는다. 작은따옴표로 감싸면 문자열이 그대로 저장되었다가 종료할 때 그 시점의 값으로 펼쳐진다 (함수를 만들어 trap cleanup EXIT 로 걸어도 된다)",
     BATCH, [chk('정상으로 끝나면 처리한 개수가 기록되고 임시 파일이 남지 않는다',
                 BATCH_RUN + r'''mk 4; rc=$(runb); [ "$rc" = 0 ] && [ "$(cat /srv/lab/summary.txt 2>/dev/null)" = processed=4 ] && [ "$(left)" = 0 ] || exit 1
mk 6; rc=$(runb); [ "$rc" = 0 ] && [ "$(cat /srv/lab/summary.txt 2>/dev/null)" = processed=6 ] && [ "$(left)" = 0 ]'''),
             chk('BAD 에서 멈춰도 종료 코드는 그대로이고, 그때까지의 개수가 기록되고 임시 파일이 남지 않는다',
                 BATCH_RUN + r'''mk 3; echo BAD >> /tmp/.c723i; echo "x$t" >> /tmp/.c723i; echo "y$t" >> /tmp/.c723i
rc=$(runb); [ "$rc" = 3 ] && [ "$(cat /srv/lab/summary.txt 2>/dev/null)" = processed=3 ] && [ "$(left)" = 0 ] || exit 1
mk 5; echo BAD >> /tmp/.c723i
rc=$(runb); [ "$rc" = 3 ] && [ "$(cat /srv/lab/summary.txt 2>/dev/null)" = processed=5 ] && [ "$(left)" = 0 ]'''),
             chk('종료 때 실행되는 trap 이 스크립트에 있고 임시 파일을 계속 쓴다', r'''grep -v '^[[:space:]]*#' /srv/lab/batch.sh | grep -qE 'trap .*EXIT' && grep -v '^[[:space:]]*#' /srv/lab/batch.sh | grep -q 'work\.' '''),
             chk('첫 항목이 BAD 여도, 항목이 하나뿐이어도 맞다',
                 BATCH_RUN + r'''echo BAD > /tmp/.c723i; rc=$(runb); [ "$rc" = 3 ] && [ "$(cat /srv/lab/summary.txt 2>/dev/null)" = processed=0 ] && [ "$(left)" = 0 ] || exit 1
mk 1; rc=$(runb); [ "$rc" = 0 ] && [ "$(cat /srv/lab/summary.txt 2>/dev/null)" = processed=1 ] && [ "$(left)" = 0 ]''')])
# 5
b.nt('접두어를 일부러 비웠는데 기본값이 붙는다',
     '`bash /srv/lab/render.sh 이름` 은 로그 파일 이름을 `접두어이름-태그.log` 모양으로 출력합니다. 접두어는 환경 변수 `PREFIX`, 태그는 `TAG` 로 바꿀 수 있습니다.\n\n- `PREFIX` 를 **아예 정하지 않으면** 접두어는 `app-` 입니다. 그런데 팀원이 "접두어 없이" 쓰려고 `PREFIX=` 처럼 **일부러 빈 값**을 주면 접두어가 없어야 합니다. 지금은 이때도 `app-` 가 붙습니다.\n- `TAG` 는 빈 이름이면 안 되므로, 정하지 않았거나 **빈 값이어도** `prod` 를 씁니다. (이쪽은 지금 동작이 맞습니다.)\n\n예) `bash render.sh web` 은 `app-web-prod.log`. `render.sh` 를 고쳐 두 규칙을 모두 지키게 하세요. 채점은 환경 변수를 여러 조합으로 줘 봅니다.',
     '변수가 "정해지지 않음" 인 것과 "정해졌지만 빈 값" 인 것을 쉘이 구분해 줄 수 있는지 Parameter Expansion 설명에서 찾아 보세요. 두 변수를 같은 방식으로 고치면 한쪽이 틀어집니다.',
     "sed -i 's/\\${PREFIX:-app-}/${PREFIX-app-}/' /srv/lab/render.sh\ncat /srv/lab/render.sh\nbash /srv/lab/render.sh web\nPREFIX= bash /srv/lab/render.sh web\nTAG= bash /srv/lab/render.sh web\n\n# ${V:-x} 는 V 가 없거나 빈 값이면 x, ${V-x} 는 V 가 아예 없을 때만 x 다. 접두어는 빈 값도 의미가 있으니 -, 태그는 빈 값도 기본값으로 바꿔야 하니 :- 를 그대로 둔다 ([[ -v PREFIX ]] 로 가려도 된다)",
     RENDER, [chk('아무것도 정하지 않으면 접두어 app- 와 태그 prod 가 쓰인다',
                  REN_PRE + r'''[ "$(r -u PREFIX -u TAG)" = "app-$n-prod.log" ]'''),
              chk('접두어를 빈 값으로 주면 접두어 없이 나오고, 빈 태그는 prod 로 바뀐다',
                  REN_PRE + r'''[ "$(r -u TAG PREFIX=)" = "$n-prod.log" ] && [ "$(r PREFIX= TAG=)" = "$n-prod.log" ] && [ "$(r -u PREFIX TAG=)" = "app-$n-prod.log" ]'''),
              chk('접두어와 태그를 정하면 그대로 쓰인다',
                  REN_PRE + r'''[ "$(r PREFIX=ab- TAG=dev)" = "ab-$n-dev.log" ] && [ "$(r PREFIX=Q TAG=)" = "Q$n-prod.log" ] && [ "$(r -u PREFIX TAG=v2)" = "app-$n-v2.log" ]''')])
# 6
b.nt('단계가 실패했는데 다음 단계가 이어지는 배포 스크립트',
     '`bash /srv/lab/deploy.sh` 는 `/srv/lab/steps/` 의 `build` → `migrate` → `restart` 를 차례로 실행하고, 모두 성공하면 `SUCCESS`, 어느 단계든 실패하면 `ROLLBACK` 을 찍고 `rollback` 단계를 **한 번** 실행해야 합니다. 맨 위에 `set -e` 도 걸어 두었습니다.\n\n그런데 `migrate` 가 실패하는 상황(`echo migrate > /srv/lab/fail_at`)에서 돌려 보면 `restart` 까지 이어서 실행되고 `배포 완료` 와 `SUCCESS` 가 찍힙니다.\n\n`deploy.sh` 만 고쳐서, 실패한 단계 **뒤의 단계는 실행하지 않고** 롤백이 한 번 실행되게 하세요. `steps/` 의 스크립트는 고치지 않습니다. 채점은 실패 위치를 바꿔 가며 돌려 봅니다.',
     '`help set` 의 `-e` 설명에서 실패해도 쉘이 끝나지 **않는 자리**가 어디인지 읽어 보세요. 지금 함수가 불리는 자리가 그에 해당합니다.',
     "cat > /srv/lab/deploy.sh <<'EOF'\n#!/bin/bash\nset -e\n\ndeploy() {\n  /srv/lab/steps/build || return 1\n  /srv/lab/steps/migrate || return 1\n  /srv/lab/steps/restart || return 1\n  echo \"배포 완료\"\n}\n\nif deploy; then\n  echo \"SUCCESS\"\nelse\n  echo \"ROLLBACK\"\n  /srv/lab/steps/rollback\nfi\nEOF\necho migrate > /srv/lab/fail_at\nbash /srv/lab/deploy.sh\ncat /srv/lab/calls.log\nrm -f /srv/lab/fail_at /srv/lab/calls.log\n\n# if·&&·|| 의 조건 자리에서 실행되는 함수 안에서는 set -e 가 꺼진다. 그래서 단계마다 || return 으로 직접 빠져나온다 (다른 방법: 함수를 조건 자리 밖에서 부르고 종료 코드를 따로 받기)",
     DEPLOY, [chk('steps 의 단계 스크립트는 그대로다', 'cd /srv/lab/steps && md5sum -c /srv/lab/.sum >/dev/null 2>&1'),
              chk('모두 성공하면 세 단계가 차례로 돌고 SUCCESS 만 찍힌다',
                  DEP_PRE + r'''[ "$(runc '')" = "build,migrate,restart," ] && grep -q SUCCESS /tmp/.c723o && ! grep -q ROLLBACK /tmp/.c723o'''),
              chk('앞 단계(build 또는 migrate)가 실패하면 뒤 단계는 건너뛰고 롤백이 한 번 돈다',
                  DEP_PRE + r'''[ "$(runc migrate)" = "build,migrate,rollback," ] && grep -q ROLLBACK /tmp/.c723o && ! grep -q SUCCESS /tmp/.c723o && ! grep -q '배포 완료' /tmp/.c723o || exit 1
[ "$(runc build)" = "build,rollback," ] && ! grep -q SUCCESS /tmp/.c723o'''),
              chk('마지막 단계가 실패해도 성공으로 보고하지 않고 롤백한다',
                  DEP_PRE + r'''[ "$(runc restart)" = "build,migrate,restart,rollback," ] && grep -q ROLLBACK /tmp/.c723o && ! grep -q SUCCESS /tmp/.c723o && ! grep -q '배포 완료' /tmp/.c723o''')])
# 7
NORM_RUN = r'''[ -f /srv/lab/normalize.sh ] || exit 1
'''
b.nt('외부 프로그램 없이 쉘 확장만으로 파일 이름 다듬기',
     '복구용 최소 환경에는 `bash` 말고는 쓸 수 있는 프로그램이 없다고 합니다. 표준 입력으로 파일 이름을 한 줄에 하나씩 받아 아래 세 값을 공백으로 이어 한 줄로 출력하는 `/srv/lab/normalize.sh` 를 만드세요.\n\n1. 확장자 (마지막 점 뒤, **소문자**로). 점이 없으면 `-`\n2. 확장자를 뺀 이름의 **글자 수**\n3. 확장자를 뺀 이름의 **앞 3글자를 대문자로** (3글자보다 짧으면 있는 만큼)\n\n빈 줄은 건너뜁니다. 이름은 영문·숫자·`_`·`.` 만 나옵니다. 예) `Report_Q3.PDF` → `pdf 9 REP` (`/srv/lab/names.txt` 로 시험해 볼 수 있습니다).\n\n`sed`·`awk`·`tr` 같은 프로그램을 **하나도 쓰지 않고** 쉘 확장만으로 만들어야 합니다. 채점은 `PATH` 에 아무 폴더도 없는 환경에서도 돌려 봅니다.',
     'bash 설명서의 Shell Parameter Expansion 에는 값의 길이, 일부만 떼어 내기, 앞이나 뒤의 패턴 지우기, 대소문자 바꾸기가 모두 들어 있습니다. 점이 있는지는 쉘 조건식으로 가릴 수 있습니다.',
     "cat > /srv/lab/normalize.sh <<'EOF'\n#!/bin/bash\nwhile read -r f; do\n  [ -z \"$f\" ] && continue\n  if [[ $f == *.* ]]; then\n    ext=${f##*.}; name=${f%.*}\n  else\n    ext=-; name=$f\n  fi\n  head=${name:0:3}\n  echo \"${ext,,} ${#name} ${head^^}\"\ndone\nEOF\nbash /srv/lab/normalize.sh < /srv/lab/names.txt\n\n# ${f##*.} 는 마지막 점 뒤, ${f%.*} 는 마지막 점 앞, ${#name} 은 길이, ${name:0:3} 은 앞 3글자, ${x,,}·${x^^} 는 소문자·대문자 변환이다. [[ == *.* ]] 도 쉘 문법이라 외부 프로그램이 필요 없다",
     NORM, [chk('확장자(소문자)·이름 글자 수·앞 세 글자(대문자)가 맞다',
               NORM_RUN + r'''printf 'Photo_2026.JPeG\nx.y\nab.TXT\nReport_Q3.PDF\n' > /tmp/.c723in
printf 'jpeg 10 PHO\ny 1 X\ntxt 2 AB\npdf 9 REP\n' > /tmp/.c723ex
bash /srv/lab/normalize.sh < /tmp/.c723in > /tmp/.c723out 2>/dev/null; cmp -s /tmp/.c723out /tmp/.c723ex'''),
           chk('점이 없거나 여럿인 이름도, 빈 줄이 섞여도 맞다',
               NORM_RUN + r'''printf 'backup.tar.GZ\nLICENSE\n\nZ\nNotes.v3.Final.Docx\n' > /tmp/.c723in
printf 'gz 10 BAC\n- 7 LIC\n- 1 Z\ndocx 14 NOT\n' > /tmp/.c723ex
bash /srv/lab/normalize.sh < /tmp/.c723in > /tmp/.c723out 2>/dev/null; cmp -s /tmp/.c723out /tmp/.c723ex'''),
           chk('외부 프로그램을 찾을 수 없는 환경에서도 같은 결과가 나온다',
               NORM_RUN + r'''printf 'Data.CSV\nlogs.2026.GZ\nrun\nQ.sh\n' > /tmp/.c723in
printf 'csv 4 DAT\ngz 9 LOG\n- 3 RUN\nsh 1 Q\n' > /tmp/.c723ex
env -i PATH=/nonexistent /bin/bash /srv/lab/normalize.sh < /tmp/.c723in > /tmp/.c723out 2>/dev/null; cmp -s /tmp/.c723out /tmp/.c723ex || exit 1
! grep -v '^#!' /srv/lab/normalize.sh | grep -qE '(^|[^A-Za-z0-9_$.{])/(usr|bin|sbin|opt)/' ''')])
# 8
b.choice('종료 코드가 256 이면', '배포 검증 스크립트가 실패한 서버 수를 세어 `failed` 에 담고, 마지막에 `exit "$failed"` 로 끝납니다. 서버 300대 중 **정확히 256대**가 실패해 `failed=256` 이 되었습니다. 이 스크립트를 부른 쪽이 `$?` 로 받는 값은 무엇일까요?',
         '종료 코드가 운영체제에서 몇 비트로 전해지는지 생각해 보세요.',
         ['0 — 성공처럼 보인다', '1 — 일반적인 실패 코드', '255 — 최댓값에서 멈춘다', '256 — 그대로 전달된다'], 0,
         '종료 코드는 8비트(0~255)만 전해지므로 `exit` 에 준 숫자는 256 으로 나눈 나머지가 됩니다. 256 은 0, 257 은 1 이 되어, 실패가 정확히 256대면 성공(0)으로 보입니다. 실패 개수를 그대로 종료 코드로 쓰지 말고 `[ "$failed" -gt 0 ] && exit 1` 처럼 0/1 로 줄이세요.')
# 9
b.fill('앞 명령의 마지막 인자를 다시 쓰기', '`mkdir -p /srv/lab/releases/v2` 로 새 폴더를 만든 뒤, 같은 경로를 다시 치지 않고 **바로 앞 명령의 마지막 인자**를 받아 그 폴더로 이동하려고 합니다. 빈칸을 채우세요.\n\n`mkdir -p /srv/lab/releases/v2 && cd {0}`',
       '쉘이 직전 명령의 마지막 낱말을 기억해 두는 특수 변수가 있습니다. 종료 코드나 PID 를 담는 변수와 헷갈리지 마세요.',
       'mkdir -p /srv/lab/releases/v2 && cd {0}', ['$?', '$_', '$!', '$$'], [1],
       '`$_` 는 직전 명령의 마지막 인자로 바뀌는 변수라 `mkdir -p 경로 && cd $_` 로 쓸 수 있습니다. `$?` 는 종료 코드, `$!` 는 마지막 백그라운드 작업의 PID, `$$` 는 현재 쉘의 PID 입니다. (대화형 터미널에서는 히스토리 확장 `!$` 도 비슷하게 쓰지만, 스크립트 안에서는 `$_` 를 씁니다.)')
# 10
b.order('쉘이 명령줄 한 줄을 풀어 가는 순서', '쉘은 명령을 실행하기 전에 한 줄을 여러 단계로 풀어 갑니다. 아래 다섯 단계를 쉘이 **처리하는 순서대로**, 가장 먼저 하는 것부터 놓으세요. (틸드·프로세스 치환·리다이렉션은 빼고 생각합니다.)',
        '`n=3; echo {1..$n}` 은 숫자로 펼쳐지지 않고 글자 그대로 나옵니다. 왜 그럴지 생각해 보세요.',
        ['경로명 확장: `*`·`?` 를 맞는 파일 이름으로 바꾼다', '중괄호 확장: `{a,b}` 를 여러 낱말로 펼친다', '따옴표 제거: 남은 따옴표를 없애 최종 인자를 만든다', '변수·명령 치환·산술 확장: `$x`, `$(...)`, `$((...))` 를 값으로 바꾼다', '단어 쪼개기: 따옴표 밖의 확장 결과를 공백 등으로 나눈다'], [1, 3, 4, 0, 2],
        '순서는 중괄호 확장 → 변수·명령 치환·산술 확장 → 단어 쪼개기 → 경로명 확장 → 따옴표 제거입니다. 중괄호 확장이 변수보다 먼저라서 `{1..$n}` 은 `$n` 이 값이 되기 전에 처리되어 펼쳐지지 않고, 따옴표로 감싸면 단어 쪼개기와 경로명 확장을 건너뜁니다. 따옴표는 맨 마지막에야 벗겨집니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    6: '''# if 의 조건으로 부른 함수 안에서는 set -e 가 꺼진다. 단계마다 실패하면 바로 return 1 로 빠져나오게 한다
```edit /srv/lab/deploy.sh
 deploy() {
-  /srv/lab/steps/build
-  /srv/lab/steps/migrate
-  /srv/lab/steps/restart
+  /srv/lab/steps/build || return 1
+  /srv/lab/steps/migrate || return 1
+  /srv/lab/steps/restart || return 1
   echo "배포 완료"
```

# migrate 가 실패하게 해 두고, restart 를 부르지 않고 ROLLBACK 으로 가는지 본다
echo migrate > /srv/lab/fail_at
bash /srv/lab/deploy.sh
cat /srv/lab/calls.log
rm -f /srv/lab/fail_at /srv/lab/calls.log

# set -e 는 if, while, &&, || 의 조건 자리에서는 듣지 않는다. 그 안에서 부른 함수의 속까지 모두 그렇다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    3: dict(file='/srv/lab/runall.sh', runs=['time bash /srv/lab/runall.sh /srv/lab/hosts.txt'], end='xargs -P 3 도 동시에 세 개까지 돌리지만, 결과가 끝난 순서로 섞여 나온다', code=r'''
#!/bin/bash
out=$(mktemp -d)       # 결과를 작업 번호별 파일에 받아 둘 폴더
i=0
while read -r name; do
  [ -z "$name" ] && continue
  #[ 돌고 있는 작업(jobs -rp 의 줄 수)이 3개 이상이면 wait -n 으로 하나가 끝나길 기다린다. while 로 감싼다
  #> 자리가 나면 바로 다음 것을 띄우므로 늘 세 개까지만 돈다
  while [ "$(jobs -rp | wc -l)" -ge 3 ]; do wait -n; done
  #]
  i=$((i + 1))
  #[ probe.sh 를 뒤에서(&) 돌리고 결과를 "$out/$i" 파일에 받는다
  #> 끝나는 순서는 제각각이라 화면에 바로 내보내지 않고 번호를 붙여 받아 둔다
  bash /srv/lab/probe.sh "$name" > "$out/$i" &
  #]
done < "$1"
wait                   # 남은 작업을 모두 기다린다
for ((k = 1; k <= i; k++)); do cat "$out/$k"; done
rm -rf "$out"
'''),
})

if __name__ == '__main__':
    preview(b)
