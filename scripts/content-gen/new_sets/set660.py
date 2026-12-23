import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 660: 단원 55(쉘 스크립트와 작업 제어)의 두 번째 짝 실습. 퀴즈로만 본 연관 배열, mapfile, read -r, jobs/wait, diff -r, cmp, fold, tr -s, 함수·local, type 을 스크립트로 직접 만든다.
# 비교한 기존 세트: 리눅스 터미널 전체 목록(17·335 스크립트 기초, 34·35 파이프·while read, 50·350 변수·export·source·alias, 229 pgrep·kill, 341 로그 집계(awk/sort|uniq -c),
#   344 tr·cut·sed·paste, 370 diff·patch·cmp -s, 479 "$@"·shift·getopts·set -eu·배열·연관 배열 조회·read here-string·local 큰 값·trap EXIT, 480 join·sort,
#   641 wait 로 동시 실행 기다리기, 643 CSV 헤더, 648 comm·${ } 치환, 649 timeout·until·case·set -x·xargs -P·kill -0·CRLF·base64, 650~652, 658~667 의 시각표/표 만들기 계열).
# 새 각도(모두 "스크립트 파일을 만들어 숨은 입력으로 채점"하는 형태):
#   (1) declare -A 로 로그 레벨별 횟수를 세고 많은 순·이름순으로 보고 — 479 는 값 조회, 341 은 sort|uniq -c 한 줄이라 다르다.
#   (2) mapfile -t 로 줄을 배열로 읽어 번호 붙여 처리(빈 줄 건너뛰기, 끝 줄 개행 없음) — 479 는 read·here-string 만 다룬다.
#   (3) IFS='=' read -r 로 key=value 설정을 eval 없이 읽기 — $(...)·백틱·*·역슬래시가 든 값이 실행·확장되지 않아야 한다.
#   (4) 동시에 띄운 작업을 wait -n -p 로 끝나는 순서대로 보고하고 하나라도 실패하면 1 로 끝내기 — 641 은 전부 기다리기(wait)만이고 순서·종료 코드 수집이 없다.
#   (5) diff -r/cmp 로 두 폴더에서 "양쪽에 있고 내용이 다른" 파일만 상대 경로로 뽑는 스크립트 — 370 은 파일 둘 비교이고, 있고 없음과 바뀜을 가르는 점이 새롭다.
#   (6) tr -s 로 겹친 공백을 줄이고 fold -s -w 로 단어 중간을 자르지 않고 줄 바꾸기 — 344 의 tr 은 글자 치환이다.
#   (7) 두 스크립트에 복사해 둔 함수를 라이브러리로 빼 source 하기(어느 폴더에서 실행해도 동작, printf -v 로 줄 만드는 함수) — 650/644 의 source 는 설정 파일이고 함수 라이브러리가 아니다.
#   (8) local 이 없어 호출자의 변수를 덮어쓰는 함수 버그 고치기 — 479 의 local 은 정상 사용 예고 여기는 버그 진단이다.
# 학습자는 root (etude-linux, Ubuntu 22.04, bash 5.1). 채점은 매번 새 입력(숨은 입력)으로 스크립트를 다시 돌려 손으로 쓴 답을 막는다.

CLEAN = ("pkill -f '^(/bin/|/usr/bin/)?bash /srv/lab/' 2>/dev/null; "
         "rm -rf /srv/lab /tmp/*.txt /tmp/*.out /tmp/ao /tmp/an /tmp/alt* /tmp/g.txt; mkdir -p /srv/lab")

LEVELS = CLEAN + r"""
printf '%s\n' \
'2026-11-20 10:01:02 INFO web started' \
'2026-11-20 10:01:05 ERROR db timeout' \
'2026-11-20 10:02:11 INFO web request ok' \
'2026-11-20 10:02:40 WARN cache miss rate high' \
'2026-11-20 10:03:02 INFO web request ok' \
'2026-11-20 10:03:30 ERROR db timeout' \
'2026-11-20 10:04:00 DEBUG pool size 10' \
'2026-11-20 10:04:15 WARN disk 85%' \
'2026-11-20 10:05:01 INFO web request ok' \
'2026-11-20 10:05:44 ERROR upstream 502' \
'2026-11-20 10:06:09 WARN slow query' \
'2026-11-20 10:07:00 INFO web request ok' > /srv/lab/app.log"""

LINES = CLEAN + r"""
printf 'web server 01\n\n  indented line\nlast line without newline' > /srv/lab/hosts.txt"""

CONF = CLEAN + r"""
rm -f /srv/lab/pwned /srv/lab/pwned2
printf '%s\n' '# app settings' 'name=my app' 'url=http://example.com/?a=1&b=2' 'cmd=$(touch /srv/lab/pwned)' 'tick=`touch /srv/lab/pwned2`' 'path=C:\temp\new' '' 'star=*' > /srv/lab/app.conf"""

JOBS = CLEAN + r"""
mkdir -p /srv/lab/jobs
printf '#!/bin/bash\nsleep 1.2\nexit 0\n' > /srv/lab/jobs/alpha.sh
printf '#!/bin/bash\nsleep 0.4\nexit 3\n' > /srv/lab/jobs/beta.sh
printf '#!/bin/bash\nsleep 0.8\nexit 0\n' > /srv/lab/jobs/gamma.sh"""

TREES = CLEAN + r"""
mkdir -p /srv/lab/rel_old/web /srv/lab/rel_old/docs /srv/lab/rel_new/web /srv/lab/rel_new/docs /srv/lab/rel_new/cache
echo 'port=80' > /srv/lab/rel_old/app.conf;  echo 'port=8080' > /srv/lab/rel_new/app.conf
echo 'host=db' > /srv/lab/rel_old/db.conf;   echo 'host=db' > /srv/lab/rel_new/db.conf
echo 'gzip on' > /srv/lab/rel_old/web/site.conf; echo 'gzip off' > /srv/lab/rel_new/web/site.conf
echo 'text/html html' > /srv/lab/rel_old/web/mime.types; echo 'text/html html' > /srv/lab/rel_new/web/mime.types
echo 'old only' > /srv/lab/rel_old/web/legacy.conf
echo 'new only' > /srv/lab/rel_new/cache/redis.conf
echo 'v1' > '/srv/lab/rel_old/docs/notes v2.txt'; echo 'v2' > '/srv/lab/rel_new/docs/notes v2.txt'"""

NOTE = CLEAN + r"""
printf 'Deploy    finished   at   10:32   but   the   cache   warm  up   took   longer   than   expected   so   users   saw   slow   pages\n' > /srv/lab/note.txt"""

LIB = CLEAN + r"""
cat > /srv/lab/deploy.sh <<'EOF'
#!/bin/bash
log() {
  local line
  printf -v line '[%-5s] %s' "$1" "$2"
  echo "$line"
}
log INFO "deploy start"
log WARN "disk 85%"
EOF
cat > /srv/lab/backup.sh <<'EOF'
#!/bin/bash
log() {
  local line
  printf -v line '[%-5s] %s' "$1" "$2"
  echo "$line"
}
log INFO "backup start"
log ERROR "tar failed"
EOF"""

AVG = CLEAN + r"""
printf '10 20\n30 40\n50 60\n' > /srv/lab/groups.txt
cat > /srv/lab/avg.sh <<'EOF'
#!/bin/bash
calc() {
  sum=0
  for n in "$@"; do
    sum=$((sum + n))
  done
  avg=$((sum / $#))
}
sum=0
n=0
while read -r line; do
  calc $line
  echo "avg=$avg"
  sum=$((sum + avg))
  n=$((n + 1))
done < "${1:-/srv/lab/groups.txt}"
echo "groups=$n grand=$sum"
EOF"""

b = SetBuilder(660, '쉘 스크립트 손연습 2: 연관 배열 집계, mapfile, 안전한 설정 읽기, wait -n 작업 제어, diff -r 와 cmp, fold·tr -s, 함수 라이브러리, local 버그',
               '앞 단원에서 퀴즈로 본 쉘 도구를 스크립트로 직접 만들어 봅니다. 로그 레벨별 횟수를 연관 배열로 세어 보고하고, mapfile 로 줄을 배열에 읽어 번호를 붙이고, 값에 $( ) 가 들어 있어도 실행되지 않게 key=value 설정을 읽습니다. 동시에 띄운 작업을 끝나는 순서대로 보고하고, 두 폴더에서 내용이 바뀐 파일만 뽑고, 겹친 공백을 줄여 단어가 잘리지 않게 줄을 나누고, 복사해 둔 함수를 라이브러리로 빼고, 변수를 덮어쓰는 함수 버그를 고칩니다. 채점은 매번 새로운 입력으로 스크립트를 다시 돌려 봅니다.',
               'linux', '리눅스', 55, 74, '🧩',
               [{"title": "Bash Reference Manual - Arrays / Bash Builtins (mapfile, read)", "url": "https://www.gnu.org/software/bash/manual/bash.html#Arrays"},
                {"title": "Bash: Job Control Builtins (wait)", "url": "https://www.gnu.org/software/bash/manual/html_node/Job-Control-Builtins.html"},
                {"title": "diff(1)", "url": "https://man7.org/linux/man-pages/man1/diff.1.html"},
                {"title": "fold(1)", "url": "https://man7.org/linux/man-pages/man1/fold.1.html"},
                {"title": "cmp(1)", "url": "https://man7.org/linux/man-pages/man1/cmp.1.html"}], 3)

# 1
b.nt('연관 배열로 로그 레벨별 횟수 세기',
     '`/srv/lab/app.log` 는 `날짜 시각 레벨 메시지` 형식의 로그입니다. 레벨(셋째 칸)별로 몇 번 나왔는지 세어 보고하는 스크립트 **`/srv/lab/levels.sh`** 를 만드세요. 로그 파일 경로는 첫 번째 인자로 받습니다.\n\n- 레벨별로 한 줄에 `레벨 횟수` 모양으로 **표준 출력**에 낸다\n- **횟수가 많은 순**으로, 횟수가 같으면 **레벨 이름 순**으로 나열한다\n- 횟수는 쉘의 **연관 배열**로 센다(awk 나 `sort | uniq -c` 로 세지 않는다)',
     '이름(문자열)을 칸 번호로 쓰는 배열은 쓰기 전에 선언해야 합니다. 배열의 이름들은 정해진 순서로 나오지 않으니, 마지막 정렬은 출력 뒤에 파이프로 이어서 하면 됩니다.',
     r"""cat > /srv/lab/levels.sh <<'EOF'
#!/bin/bash
declare -A cnt
while read -r d t level rest; do
  [ -n "$level" ] && cnt[$level]=$(( ${cnt[$level]:-0} + 1 ))
done < "$1"
for k in "${!cnt[@]}"; do echo "$k ${cnt[$k]}"; done | sort -k2,2nr -k1,1
EOF
bash /srv/lab/levels.sh /srv/lab/app.log

# declare -A 로 선언한 연관 배열은 cnt[키] 로 값을 읽고 쓴다. ${!cnt[@]} 는 키 목록인데 순서가 정해져 있지 않아 sort 로 정렬한다(-k2,2nr 횟수 큰 순, -k1,1 이름 순)""",
     LEVELS, [chk('연관 배열을 선언해 쓰는 스크립트가 있다', r'''[ -f /srv/lab/levels.sh ] && grep -v '^[[:space:]]*#' /srv/lab/levels.sh | grep -Eq '(declare|typeset|local)[[:space:]]+-[a-zA-Z]*A' && grep -v '^[[:space:]]*#' /srv/lab/levels.sh | grep -Eq '\$\{!?[a-zA-Z_]+\[|[a-zA-Z_]+\[[^]]+\]=' && ! grep -v '^[[:space:]]*#' /srv/lab/levels.sh | grep -Eq '(^|[^a-zA-Z_])(awk|uniq)([^a-zA-Z_]|$)' '''),
             chk('주어진 로그에서 횟수 많은 순·이름 순으로 낸다', r'''bash /srv/lab/levels.sh /srv/lab/app.log </dev/null > /tmp/l1.out 2>/dev/null; awk '{c[$3]++} END{for(k in c) print k, c[k]}' /srv/lab/app.log | sort -k2,2nr -k1,1 > /tmp/l1.exp; [ -s /tmp/l1.out ] && cmp -s /tmp/l1.out /tmp/l1.exp'''),
             chk('다른 로그(숨은 입력)에서도 맞다', r'''printf '%s\n' '2026-01-01 00:00:01 FATAL x' '2026-01-01 00:00:02 INFO a' '2026-01-01 00:00:03 INFO b' '2026-01-01 00:00:04 DEBUG c' '2026-01-01 00:00:05 FATAL d' '2026-01-01 00:00:06 TRACE e' '2026-01-01 00:00:07 INFO f' > /tmp/alt.log; bash /srv/lab/levels.sh /tmp/alt.log </dev/null > /tmp/l2.out 2>/dev/null; printf 'INFO 3\nFATAL 2\nDEBUG 1\nTRACE 1\n' > /tmp/l2.exp; cmp -s /tmp/l2.out /tmp/l2.exp''')])
# 2
b.nt('mapfile 로 줄을 배열에 읽어 번호 붙이기',
     '`/srv/lab/hosts.txt` 는 줄마다 이름이 하나씩 적힌 목록입니다. 빈 줄이 섞여 있고 앞쪽에 **공백이 든 줄**도 있으며, 마지막 줄 끝에는 줄바꿈이 없습니다. 이 파일(경로는 첫 번째 인자)을 읽어 번호를 붙여 보여 주는 스크립트 **`/srv/lab/numbered.sh`** 를 만드세요.\n\n- 줄 전체를 **쉘 배열**에 한 번에 읽어 들인다 (`mapfile`/`readarray`)\n- **빈 줄은 건너뛰고** 나머지에 1부터 번호를 붙여 `번호: 줄 내용` 으로 출력한다 (줄 속 공백은 그대로 보존)\n- 맨 끝에 `total=개수` 를 한 줄 더 출력한다',
     '`mapfile` 은 기본 설정이면 각 원소 끝에 줄바꿈 글자가 남습니다. 그것을 떼 주는 옵션이 있습니다. 배열을 돌 때 따옴표를 빼면 공백에서 쪼개지니 주의하세요.',
     r"""cat > /srv/lab/numbered.sh <<'EOF'
#!/bin/bash
mapfile -t lines < "$1"
n=0
for line in "${lines[@]}"; do
  [ -z "$line" ] && continue
  n=$((n+1))
  echo "$n: $line"
done
echo "total=$n"
EOF
bash /srv/lab/numbered.sh /srv/lab/hosts.txt

# mapfile -t 는 줄바꿈을 떼고 한 줄을 원소 하나로 읽는다. 끝 줄에 개행이 없어도 읽힌다. "${lines[@]}" 는 따옴표로 감싸야 공백이 든 줄이 쪼개지지 않는다""",
     LINES, [chk('mapfile(readarray)를 쓰는 스크립트가 있다', r'''[ -f /srv/lab/numbered.sh ] && grep -v '^[[:space:]]*#' /srv/lab/numbered.sh | grep -Eq '(mapfile|readarray)' && grep -v '^[[:space:]]*#' /srv/lab/numbered.sh | grep -Eq '\$\{[a-zA-Z_]+\[|\$\{#[a-zA-Z_]+\[' '''),
             chk('주어진 파일에서 번호·보존·total 이 맞다', r'''bash /srv/lab/numbered.sh /srv/lab/hosts.txt </dev/null > /tmp/n1.out 2>/dev/null; printf '1: web server 01\n2:   indented line\n3: last line without newline\ntotal=3\n' > /tmp/n1.exp; cmp -s /tmp/n1.out /tmp/n1.exp'''),
             chk('다른 파일(숨은 입력)에서도 맞다', r'''printf 'a b\n\n\nc\n\nd  e' > /tmp/alt.txt; bash /srv/lab/numbered.sh /tmp/alt.txt </dev/null > /tmp/n2.out 2>/dev/null; printf '1: a b\n2: c\n3: d  e\ntotal=3\n' > /tmp/n2.exp; cmp -s /tmp/n2.out /tmp/n2.exp''')])
# 3
b.nt('eval 없이 key=value 설정 안전하게 읽기',
     '`/srv/lab/app.conf` 는 `키=값` 이 한 줄씩 적힌 설정 파일입니다. `#` 로 시작하는 줄과 빈 줄이 있고, 값에는 **`=`·공백·`*`·역슬래시**, 심지어 `$(...)` 와 백틱 같은 글자도 들어 있습니다. 이 파일(경로는 첫 번째 인자)을 읽어 `[키] 값` 모양으로 한 줄씩 출력하는 스크립트 **`/srv/lab/loadconf.sh`** 를 만드세요.\n\n- 첫 `=` 를 기준으로 키와 값으로 나누고, 값은 **글자 그대로** 출력한다 (`=` 가 더 있어도, 역슬래시가 있어도)\n- 값에 든 `$(...)`·백틱이 **실행되면 안 된다**, `*` 가 파일 이름으로 바뀌어도 안 된다\n- `eval`·`source`·`.` 는 쓰지 않는다',
     '`read` 는 `IFS` 에 정한 글자로 줄을 쪼개 변수에 나눠 담고, 변수보다 조각이 많으면 나머지는 마지막 변수에 몽땅 들어갑니다. 역슬래시 처리를 끄는 옵션도 있습니다. 출력할 때 값은 따옴표로 감싸는 것이 안전합니다.',
     r"""cat > /srv/lab/loadconf.sh <<'EOF'
#!/bin/bash
while IFS='=' read -r key value; do
  case "$key" in ''|'#'*) continue ;; esac
  printf '[%s] %s\n' "$key" "$value"
done < "$1"
EOF
bash /srv/lab/loadconf.sh /srv/lab/app.conf; ls /srv/lab

# IFS='=' read -r key value: 첫 = 앞이 key, 나머지(=, 공백 포함)가 모두 value 로 들어간다. -r 은 역슬래시를 그대로 둔다. 값은 변수에 담겨 따옴표 속에서 출력될 뿐이라 $( ) 가 실행되지 않는다. eval 이나 source 로 읽으면 값의 $( ) 가 실행된다""",
     CONF, [chk('eval·source·. 를 쓰지 않는 스크립트가 있다', r'''[ -f /srv/lab/loadconf.sh ] && ! grep -v '^[[:space:]]*#' /srv/lab/loadconf.sh | grep -Eq '(^|[^a-zA-Z_])(eval|source)([^a-zA-Z_]|$)|^[[:space:]]*\.[[:space:]]' '''),
            chk('모든 값이 글자 그대로 나오고 아무것도 실행되지 않는다', r'''rm -f /srv/lab/pwned /srv/lab/pwned2; cd /srv/lab && bash /srv/lab/loadconf.sh /srv/lab/app.conf </dev/null > /tmp/c1.out 2>/dev/null; cd /; printf '%s\n' '[name] my app' '[url] http://example.com/?a=1&b=2' '[cmd] $(touch /srv/lab/pwned)' '[tick] `touch /srv/lab/pwned2`' '[path] C:\temp\new' '[star] *' > /tmp/c1.exp; cmp -s /tmp/c1.out /tmp/c1.exp && [ ! -e /srv/lab/pwned ] && [ ! -e /srv/lab/pwned2 ]'''),
            chk('다른 설정(숨은 입력)도 안전하게 읽는다', r'''rm -f /srv/lab/pwned3; printf '%s\n' '# c' 'k1=a=b=c' 'k2=$(touch /srv/lab/pwned3)' 'k3=?' 'k4=x\ty' > /tmp/alt.conf; cd /srv/lab && bash /srv/lab/loadconf.sh /tmp/alt.conf </dev/null > /tmp/c2.out 2>/dev/null; cd /; printf '%s\n' '[k1] a=b=c' '[k2] $(touch /srv/lab/pwned3)' '[k3] ?' '[k4] x\ty' > /tmp/c2.exp; cmp -s /tmp/c2.out /tmp/c2.exp && [ ! -e /srv/lab/pwned3 ]''')])
# 4
b.nt('끝나는 순서대로 보고하는 작업 관리 스크립트',
     '`/srv/lab/jobs/` 에는 작업 스크립트(`alpha.sh`, `beta.sh`, `gamma.sh` ...)가 있습니다. 각각 걸리는 시간이 다르고, 일부는 실패(0 이 아닌 종료 코드)로 끝납니다. 이 작업들을 **전부 동시에** 백그라운드로 돌리고, **끝나는 순서대로** 한 줄씩 `작업이름 rc=종료코드` (이름은 `.sh` 를 뗀 것)를 출력하는 스크립트 **`/srv/lab/runall.sh`** 를 만드세요.\n\n- 모든 작업이 끝나면 스크립트도 끝낸다\n- 작업이 **하나라도 실패**했으면 스크립트는 종료 코드 **1**, 모두 성공이면 **0** 으로 끝낸다\n- 작업 목록은 `/srv/lab/jobs/*.sh` 를 읽는다 (채점할 때 작업 이름과 개수, 걸리는 시간을 바꿔 다시 돌립니다)',
     '`wait` 에 옵션을 주면 "아무거나 하나가 끝날 때까지"만 기다리고, 끝난 프로세스의 PID 를 변수에 받는 옵션도 있습니다. 백그라운드로 띄운 직후의 `$!` 로 PID 와 작업 이름을 이어 두면 이름을 알 수 있습니다.',
     r"""cat > /srv/lab/runall.sh <<'EOF'
#!/bin/bash
declare -A name
for f in /srv/lab/jobs/*.sh; do
  bash "$f" &
  name[$!]=$(basename "$f" .sh)
done
fail=0
while [ ${#name[@]} -gt 0 ]; do
  wait -n -p pid
  rc=$?
  echo "${name[$pid]} rc=$rc"
  unset "name[$pid]"
  [ $rc -ne 0 ] && fail=1
done
exit $fail
EOF
bash /srv/lab/runall.sh; echo "exit=$?"

# 작업마다 & 로 띄우고 $! 로 PID→이름 표를 만든다. wait -n 은 아무 작업 하나가 끝날 때 돌아오고 -p pid 는 그 PID 를 변수에 담는다(bash 5.1). 종료 코드는 wait 의 $?""",
     JOBS, [chk('작업이 모두 실패 없이 끝나면 0 이고 끝난 순서대로 낸다', r'''rm -rf /srv/lab/jobs /tmp/ran.*; mkdir -p /srv/lab/jobs; printf '#!/bin/bash\necho $$ >> /tmp/ran.x\nsleep 0.8\nexit 0\n' > /srv/lab/jobs/x.sh; printf '#!/bin/bash\necho $$ >> /tmp/ran.y\nsleep 0.4\nexit 0\n' > /srv/lab/jobs/y.sh; s=$(date +%s%N); timeout 10 bash /srv/lab/runall.sh </dev/null > /tmp/r3.out 2>/dev/null; rc=$?; e=$(date +%s%N); ms=$(( (e-s)/1000000 )); printf 'y rc=0\nx rc=0\n' > /tmp/r3.exp; [ $rc -eq 0 ] && cmp -s /tmp/r3.out /tmp/r3.exp && [ -s /tmp/ran.x ] && [ -s /tmp/ran.y ]'''),
            chk('실패가 섞이면 종료 코드 1 이고, 작업을 실제로 동시에 돌려 끝난 순서·종료 코드가 맞다', r'''rm -rf /srv/lab/jobs /tmp/ran.*; mkdir -p /srv/lab/jobs; printf '#!/bin/bash\necho $$ >> /tmp/ran.alpha\nsleep 1.2\nexit 0\n' > /srv/lab/jobs/alpha.sh; printf '#!/bin/bash\necho $$ >> /tmp/ran.beta\nsleep 0.4\nexit 3\n' > /srv/lab/jobs/beta.sh; printf '#!/bin/bash\necho $$ >> /tmp/ran.gamma\nsleep 0.8\nexit 0\n' > /srv/lab/jobs/gamma.sh; s=$(date +%s%N); timeout 10 bash /srv/lab/runall.sh </dev/null > /tmp/r1.out 2>/dev/null; rc=$?; e=$(date +%s%N); ms=$(( (e-s)/1000000 )); printf 'beta rc=3\ngamma rc=0\nalpha rc=0\n' > /tmp/r1.exp; [ $rc -eq 1 ] && cmp -s /tmp/r1.out /tmp/r1.exp && [ -s /tmp/ran.alpha ] && [ -s /tmp/ran.beta ] && [ -s /tmp/ran.gamma ] && [ $ms -lt 2000 ]'''),
            chk('작업 이름·개수·시간이 달라져도 실제로 돌려서 맞다', r'''rm -rf /srv/lab/jobs /tmp/ran.*; mkdir -p /srv/lab/jobs; printf '#!/bin/bash\necho $$ >> /tmp/ran.alpha\nsleep 0.6\nexit 0\n' > /srv/lab/jobs/alpha.sh; printf '#!/bin/bash\necho $$ >> /tmp/ran.beta\nsleep 1.4\nexit 0\n' > /srv/lab/jobs/beta.sh; printf '#!/bin/bash\necho $$ >> /tmp/ran.gamma\nsleep 1.0\nexit 5\n' > /srv/lab/jobs/gamma.sh; printf '#!/bin/bash\necho $$ >> /tmp/ran.delta\nsleep 0.2\nexit 0\n' > /srv/lab/jobs/delta.sh; s=$(date +%s%N); timeout 10 bash /srv/lab/runall.sh </dev/null > /tmp/r2.out 2>/dev/null; rc=$?; e=$(date +%s%N); ms=$(( (e-s)/1000000 )); printf 'delta rc=0\nalpha rc=0\ngamma rc=5\nbeta rc=0\n' > /tmp/r2.exp; [ $rc -eq 1 ] && cmp -s /tmp/r2.out /tmp/r2.exp && [ -s /tmp/ran.alpha ] && [ -s /tmp/ran.beta ] && [ -s /tmp/ran.gamma ] && [ -s /tmp/ran.delta ] && [ $ms -lt 2600 ]''')])
# 5
b.nt('두 폴더에서 내용이 바뀐 파일만 뽑기',
     '배포 전에 `/srv/lab/rel_old`(현재)와 `/srv/lab/rel_new`(새 버전) 폴더를 비교하려고 합니다. 두 폴더(하위 폴더 포함)를 인자로 받아, **양쪽에 다 있으면서 내용이 다른 파일**의 **폴더 기준 상대 경로**만 한 줄에 하나씩 출력하는 스크립트 **`/srv/lab/changed.sh`** 를 만드세요. (`사용법: changed.sh 옛폴더 새폴더`)\n\n- 한쪽에만 있는 파일은 **내보내지 않는다**, 내용이 같은 파일도 내보내지 않는다\n- 출력은 `diff` 의 `Files ... differ` 같은 문장이 아니라 **경로만** (`web/site.conf` 처럼, 앞에 `./` 없이)\n- 파일 이름에 공백이 있어도 한 줄로 나와야 한다',
     '`diff` 에는 폴더를 통째로 비교하면서 차이가 있다는 사실만 알려 주는 옵션이 있지만, 그 출력에서 경로를 가공하거나 아예 파일마다 두 파일이 같은지 묻는 방법으로 풀 수도 있습니다. 한쪽에만 있는 파일은 `Only in` 으로 따로 나옵니다.',
     r"""cat > /srv/lab/changed.sh <<'EOF'
#!/bin/bash
old=${1%/}; new=${2%/}
( cd "$old" && find . -type f -print0 ) | while IFS= read -r -d '' f; do
  f=${f#./}
  [ -f "$new/$f" ] && ! cmp -s "$old/$f" "$new/$f" && echo "$f"
done
EOF
bash /srv/lab/changed.sh /srv/lab/rel_old /srv/lab/rel_new

# find 로 옛 폴더의 파일을 돌며, 새 폴더에도 있고 cmp -s 가 실패(내용이 다름)하면 출력한다. -print0 와 read -d '' 는 공백이 든 이름을 지킨다. 같은 결과를 diff -rq 를 sed 로 가공해서도 만들 수 있다""",
     TREES, [chk('주어진 두 폴더에서 바뀐 파일만 경로로 나온다', r'''bash /srv/lab/changed.sh /srv/lab/rel_old /srv/lab/rel_new </dev/null 2>/dev/null | sort > /tmp/d1.out; printf 'app.conf\ndocs/notes v2.txt\nweb/site.conf\n' | sort > /tmp/d1.exp; cmp -s /tmp/d1.out /tmp/d1.exp'''),
            chk('다른 폴더 쌍(숨은 입력)에서도 맞다', r'''rm -rf /tmp/ao /tmp/an; mkdir -p /tmp/ao/x/y /tmp/an/x/y; echo 1 > /tmp/ao/same.txt; echo 1 > /tmp/an/same.txt; echo a > /tmp/ao/x/y/z.txt; echo b > /tmp/an/x/y/z.txt; echo 1 > '/tmp/ao/sp ace.txt'; echo 2 > '/tmp/an/sp ace.txt'; echo o > /tmp/ao/only.txt; echo n > /tmp/an/new_only.txt; echo q > /tmp/ao/x/gone.txt; bash /srv/lab/changed.sh /tmp/ao /tmp/an </dev/null 2>/dev/null | sort > /tmp/d2.out; printf 'sp ace.txt\nx/y/z.txt\n' | sort > /tmp/d2.exp; cmp -s /tmp/d2.out /tmp/d2.exp'''),
            chk('같은 내용이면 아무것도 내지 않는다', r'''rm -rf /tmp/ao /tmp/an; mkdir -p /tmp/ao /tmp/an; echo 1 > /tmp/ao/a.txt; echo 1 > /tmp/an/a.txt; echo x > /tmp/ao/b.txt; bash /srv/lab/changed.sh /tmp/ao /tmp/an </dev/null > /tmp/d3.out 2>/dev/null; [ ! -s /tmp/d3.out ]''')])
# 6
b.nt('겹친 공백을 줄이고 단어가 잘리지 않게 줄 나누기',
     '`/srv/lab/note.txt` 는 공백이 여러 칸씩 겹쳐 있는 긴 한 줄짜리 메모입니다. 이 내용을 정리해 **`/srv/lab/note.wrapped`** 로 저장하세요. (원본 `note.txt` 는 그대로 둡니다)\n\n- 겹친 공백은 **한 칸**으로 줄인다\n- 한 줄이 **30글자를 넘지 않게** 줄을 나누되, **단어 중간은 자르지 않고** 가능한 한 한 줄에 많이 채운다\n- 글자 내용(단어와 순서)은 바뀌면 안 된다',
     '글자를 바꿀 때 같은 글자가 연달아 나오면 하나로 줄여 주는 옵션이 있습니다. 줄 나누기는 기본값이면 정확히 정한 너비에서 자르기 때문에 단어가 잘립니다. 공백에서만 끊는 옵션을 설명서에서 찾아보세요.',
     r"""tr -s ' ' < /srv/lab/note.txt | fold -s -w 30 > /srv/lab/note.wrapped
cat /srv/lab/note.wrapped

# tr -s ' ' 는 연속된 공백을 한 칸으로 줄인다. fold -w 30 은 30글자에서 줄을 나누는데 -s 를 주면 공백에서 끊어 단어가 잘리지 않는다. fmt -w 30 으로도 비슷하게 만들 수 있다""",
     NOTE, [chk('겹친 공백이 없고 원본은 그대로다', r'''[ -s /srv/lab/note.wrapped ] && ! grep -q '  ' /srv/lab/note.wrapped && grep -q '   ' /srv/lab/note.txt'''),
            chk('모든 줄이 30글자 이하이고 여러 줄로 나뉘었다', r'''[ "$(wc -l < /srv/lab/note.wrapped)" -ge 3 ] && [ "$(wc -l < /srv/lab/note.wrapped)" -le 8 ] && ! awk 'length($0) > 30 { b = 1 } END { exit !b }' /srv/lab/note.wrapped'''),
            chk('단어가 잘리거나 바뀌지 않았다', r'''tr -s ' \n' '\n\n' < /srv/lab/note.wrapped | grep -v '^$' > /tmp/w1.out; tr -s ' \n' '\n\n' < /srv/lab/note.txt | grep -v '^$' > /tmp/w1.exp; [ -s /tmp/w1.out ] && cmp -s /tmp/w1.out /tmp/w1.exp''')])
# 7
b.nt('복사해 둔 함수를 라이브러리로 빼기',
     '`/srv/lab/deploy.sh` 와 `/srv/lab/backup.sh` 에는 똑같은 `log()` 함수가 복사되어 있습니다. 이 함수를 **`/srv/lab/lib/common.sh`** 로 옮겨 한 곳에만 두고, 두 스크립트가 그 파일을 불러와 쓰게 고치세요.\n\n- 두 스크립트 안에서는 `log()` 정의를 **지운다**\n- 두 스크립트를 **어느 폴더에서 실행해도** 이전과 똑같이 동작해야 한다\n- 출력 모양은 그대로 (`[INFO ] deploy start` 처럼)',
     '다른 파일의 함수를 지금 쉘로 불러오는 명령이 있습니다(실행만 하는 `bash 파일` 과 다릅니다). 실행 위치가 달라도 찾을 수 있게 불러올 파일 경로를 어떻게 적을지 생각해 보세요.',
     r"""mkdir -p /srv/lab/lib
cat > /srv/lab/lib/common.sh <<'EOF'
log() {
  local line
  printf -v line '[%-5s] %s' "$1" "$2"
  echo "$line"
}
EOF
cat > /srv/lab/deploy.sh <<'EOF'
#!/bin/bash
source /srv/lab/lib/common.sh
log INFO "deploy start"
log WARN "disk 85%"
EOF
cat > /srv/lab/backup.sh <<'EOF'
#!/bin/bash
source /srv/lab/lib/common.sh
log INFO "backup start"
log ERROR "tar failed"
EOF
cd / && bash /srv/lab/deploy.sh && bash /srv/lab/backup.sh

# source(또는 .) 는 파일을 현재 쉘에서 실행해 함수를 정의한다. 경로는 절대 경로나 $(dirname "$0")/lib/common.sh 처럼 적어 두면 어느 폴더에서 실행해도 찾는다. printf -v 는 결과를 화면이 아니라 변수에 담는다""",
     LIB, [chk('함수가 라이브러리에 한 번만 있다', r'''grep -Eq '^[[:space:]]*(function[[:space:]]+)?log[[:space:]]*(\(\))?[[:space:]]*\{' /srv/lab/lib/common.sh && ! grep -Eq '^[[:space:]]*(function[[:space:]]+)?log[[:space:]]*(\(\))?[[:space:]]*\{' /srv/lab/deploy.sh /srv/lab/backup.sh'''),
           chk('다른 폴더에서 실행해도 출력이 그대로다', r'''cd / && bash /srv/lab/deploy.sh </dev/null > /tmp/lb1.out 2>/dev/null; bash /srv/lab/backup.sh </dev/null > /tmp/lb2.out 2>/dev/null; cd /tmp; printf '[INFO ] deploy start\n[WARN ] disk 85%%\n' > /tmp/lb1.exp; printf '[INFO ] backup start\n[ERROR] tar failed\n' > /tmp/lb2.exp; cmp -s /tmp/lb1.out /tmp/lb1.exp && cmp -s /tmp/lb2.out /tmp/lb2.exp'''),
           chk('라이브러리를 바꾸면 두 스크립트가 함께 따라간다', r'''cp /srv/lab/lib/common.sh /tmp/common.bak; printf '\nlog() { echo "LIB:$1:$2"; }\n' >> /srv/lab/lib/common.sh; cd / && bash /srv/lab/deploy.sh </dev/null > /tmp/lb3.out 2>/dev/null; bash /srv/lab/backup.sh </dev/null > /tmp/lb4.out 2>/dev/null; cd /tmp; cp /tmp/common.bak /srv/lab/lib/common.sh; grep -qx 'LIB:INFO:deploy start' /tmp/lb3.out && grep -qx 'LIB:ERROR:tar failed' /tmp/lb4.out''')])
# 8
b.nt('호출자의 변수를 덮어쓰는 함수 버그 고치기',
     '`/srv/lab/avg.sh` 는 `/srv/lab/groups.txt` 의 각 줄(숫자 여러 개)마다 평균(정수)을 구하고, 마지막에 평균들의 합(`grand`)과 줄 수(`groups`)를 출력합니다. 그런데 결과가 이상합니다. (맞다면 `avg=15`, `avg=35`, `avg=55`, `groups=3 grand=105` 가 나와야 합니다)\n\n실행해 보고 원인을 찾아 스크립트를 고치세요. 파일 경로를 첫 번째 인자로 줘도 동작해야 합니다.',
     '함수 안에서 쓰는 변수가 함수 밖의 같은 이름 변수와 같은 것으로 취급되면 어떤 일이 생기는지 보세요. 함수 안의 변수를 그 함수 안으로만 가두는 선언이 있습니다. 반복문의 변수도 마찬가지입니다.',
     r"""bash /srv/lab/avg.sh        # 호출자가 쓰는 sum, n 을 calc 가 덮어써서 값이 틀린다
cat > /srv/lab/avg.sh <<'EOF'
#!/bin/bash
calc() {
  local sum=0 n
  for n in "$@"; do
    sum=$((sum + n))
  done
  avg=$((sum / $#))
}
sum=0
n=0
while read -r line; do
  calc $line
  echo "avg=$avg"
  sum=$((sum + avg))
  n=$((n + 1))
done < "${1:-/srv/lab/groups.txt}"
echo "groups=$n grand=$sum"
EOF
bash /srv/lab/avg.sh

# 쉘 함수의 변수는 기본이 전역이라 calc 안의 sum·n 이 호출한 쪽의 sum·n 을 그대로 덮어쓴다. local 로 선언하면 함수 안에서만 쓰인다. 결과 avg 는 호출자가 읽어야 해서 일부러 전역으로 둔다""",
     AVG, [chk('주어진 입력에서 맞게 나온다', r'''bash /srv/lab/avg.sh </dev/null > /tmp/a1.out 2>/dev/null; printf 'avg=15\navg=35\navg=55\ngroups=3 grand=105\n' > /tmp/a1.exp; cmp -s /tmp/a1.out /tmp/a1.exp'''),
           chk('다른 입력 파일(숨은 입력)에서도 맞다', r'''printf '7 8 9\n100\n1 2\n5 5 5 5\n' > /tmp/g.txt; bash /srv/lab/avg.sh /tmp/g.txt </dev/null > /tmp/a2.out 2>/dev/null; printf 'avg=8\navg=100\navg=1\navg=5\ngroups=4 grand=114\n' > /tmp/a2.exp; cmp -s /tmp/a2.out /tmp/a2.exp'''),
           chk('줄마다 평균을 내는 구조는 그대로다', r'''grep -v '^[[:space:]]*#' /srv/lab/avg.sh | grep -Eq '^[[:space:]]*(function[[:space:]]+)?calc[[:space:]]*(\(\))?[[:space:]]*\{' && grep -v '^[[:space:]]*#' /srv/lab/avg.sh | grep -Eq '^[[:space:]]*calc[[:space:]]+[^{(]' && grep -q 'groups=' /srv/lab/avg.sh''')])
# 9
b.choice('type -a 가 보여 준 이름이 둘일 때', '배포 스크립트를 점검하다가 `type -a deploy` 를 실행했더니 아래처럼 두 줄이 나왔습니다. 쉘에 `deploy` 라고만 입력하면 무엇이 실행될까요?\n\n```\ndeploy is a function (함수 본문 생략)\ndeploy is /usr/local/bin/deploy\n```',
         '`type -a` 는 같은 이름을 찾을 수 있는 곳을 모두 보여 주는데, 그 나열 순서에 의미가 있습니다. 쉘이 이름을 해석하는 순서를 떠올려 보세요.',
         ['함수가 실행된다. 목록의 맨 위가 우선순위가 가장 높고 파일(PATH)은 그다음이다', 'PATH 의 실행 파일이 실행된다. 함수는 파일이 없을 때만 대신 쓰인다', '함수가 먼저 돌고, 그 뒤에 이어서 파일이 한 번 더 실행된다', '같은 이름이 둘이라 어느 쪽인지 정해지지 않아 오류로 거부된다'], 0,
         '쉘은 이름을 별칭 → 함수 → 내장 명령 → PATH 의 파일 순서로 찾고, type -a 는 그 순서대로 찾은 것을 모두 나열합니다. 그래서 맨 위의 함수가 쓰이고 아래 파일은 가려집니다. 가려진 파일을 실행하려면 command deploy 나 /usr/local/bin/deploy 처럼 풀 경로를 씁니다. 두 개가 연달아 실행되지도, 오류가 나지도 않습니다.')
# 10
b.fill('다른 바이트의 개수', '길이가 같은 두 파일 `a.bin`, `b.bin` 에서 **값이 다른 바이트가 모두 몇 개인지** 세려고 합니다. 파일의 어긋난 곳을 한 줄에 하나씩 모두 나열하는 `cmp` 옵션을 채우세요.', '`cmp` 는 기본으로 첫 번째 차이만 알려 주고 끝납니다. 차이를 전부, 한 줄씩 보여 주는 옵션이 필요합니다.',
       'cmp {0} /srv/lab/a.bin /srv/lab/b.bin | wc -l', ['-l', '-s', '-b', '-n 1', '-i 1'], [0],
       'cmp -l 은 다른 바이트마다 한 줄씩(위치와 두 파일의 값, 8진수) 출력하므로 줄 수가 곧 다른 바이트 수입니다. -s 는 아무것도 출력하지 않고 종료 코드로만 알리고, -b 는 첫 차이 한 곳의 바이트를 글자로 보여 주고 멈춥니다. -n 1 은 첫 1바이트만 비교하고 -i 1 은 처음 1바이트를 건너뛰고 비교합니다.')
# 11
b.order('배포 전에 설정 폴더 비교하고 반영하기', '운영 설정 폴더를 새 설정으로 바꾸려고 합니다. **달라진 파일 목록을 먼저 보고**, 내용을 읽어 의도한 변경인지 확인한 뒤, **되돌릴 수 있게 백업**을 하고 반영합니다. 마지막으로 반영이 제대로 됐는지 확인하는 순서로 놓으세요.', '되돌릴 길은 바꾸기 전에 마련하고, 확인은 바꾼 뒤에 합니다.',
        ['cp 로 달라진 파일을 새 설정으로 덮어쓴다', 'diff -rq 로 두 폴더에서 어느 파일이 다른지 목록만 본다', 'cmp -s 로 반영한 파일이 새 파일과 같은지 확인한다', 'diff -u 로 다른 파일의 바뀐 줄을 읽어 의도한 변경인지 확인한다', 'cp -a 로 현재 설정 폴더를 통째로 백업해 둔다'], [1, 3, 4, 0, 2],
        '먼저 diff -rq 로 어느 파일이 다른지 넓게 보고, diff -u 로 바뀐 줄을 읽어 의도한 변경인지 확인합니다. 그다음 문제가 생겨도 되돌릴 수 있게 cp -a 로 백업하고, cp 로 반영한 뒤, 마지막에 cmp -s 로 반영한 파일이 새 파일과 같은지 확인합니다. 백업 없이 덮어쓰면 되돌릴 방법이 없고, 반영 전에 확인하는 단계가 빠지면 의도하지 않은 변경이 그대로 운영에 들어갑니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    8: '''# 먼저 돌려 본다. calc 가 부른 쪽의 sum 과 n 을 덮어써서 합계가 틀린다
bash /srv/lab/avg.sh

# 함수 안에서만 쓸 변수는 local 로 선언한다
```edit /srv/lab/avg.sh
 calc() {
-  sum=0
+  local sum=0 n
   for n in "$@"; do
```

bash /srv/lab/avg.sh

# 셸 함수의 변수는 따로 말하지 않으면 스크립트 전체가 함께 쓴다. avg 는 부른 쪽이 읽어야 하므로 local 로 만들지 않는다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    4: dict(file='/srv/lab/runall.sh', runs=['bash /srv/lab/runall.sh; echo "exit=$?"'], end='인자 없는 wait 만 쓰면 모두 끝난 뒤에야 알 수 있고, 누가 실패했는지도 모른다', code=r'''
#!/bin/bash
declare -A name                 # PID 를 넣으면 작업 이름이 나오는 표
for f in /srv/lab/jobs/*.sh; do
  bash "$f" &
  #[ 방금 띄운 작업의 PID($!)에 작업 이름(basename "$f" .sh)을 짝지어 name 에 적는다
  #> 끝났다는 소식은 PID 로 오므로 이름을 찾을 표가 있어야 한다
  name[$!]=$(basename "$f" .sh)
  #]
done
fail=0
while [ ${#name[@]} -gt 0 ]; do
  #[ 아무 작업이나 하나 끝나길 기다리며 그 PID 를 pid 에 받는다 (wait -n -p pid). 종료 코드 $? 는 rc 에 담는다
  #> wait -n 은 가장 먼저 끝난 작업의 종료 코드를 돌려준다. -p 는 bash 5.1 부터 쓸 수 있다
  #| break
  wait -n -p pid
  rc=$?
  #]
  echo "${name[$pid]} rc=$rc"
  unset "name[$pid]"
  [ $rc -ne 0 ] && fail=1
done
exit $fail
'''),
})

if __name__ == '__main__':
    preview(b)
