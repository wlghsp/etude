import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 807: 단원 55(쉘 스크립트와 작업 제어)의 짝 실습 7 — "운영 스크립트를 안전하게" 한 주제로 묶은 8개 과제.
# 비교한 기존 세트: 리눅스 터미널 전체(DB, 942개) + 단원 55 퀴즈 + 형제 파일 640~805 의 과제·퀴즈 제목.
#  특히 읽은 것: 123·677(flock 으로 두 번째 실행 막기), 651·710·723(TERM 으로 lock·임시 파일 치우기, 정중한 중단), 641·660·723·725(동시 실행, wait -n 끝나는 순서),
#  338·347·642·661·677·739(공백 이름·-print0·ls -t | xargs), 649(재시도 2배 대기), 648·718·698(pipefail·$? 가림), 708(읽는 쪽이 반쯤 쓴 파일을 보지 않게 mv),
#  689(cd 실패 뒤 rm), 724·753·739(.tmp 정리), 796(락을 쥔 프로세스를 /proc/locks 로 찾기).
#  - 1 flock 의 잠금은 파일이 아니라 열린 파일 기술자에 붙어서, 뒤로 띄운 자식이 물려받으면 스크립트가 끝나도 잠금이 남는다.
#      123·677 은 flock 을 "붙이는" 문제, 796 은 누가 쥐었는지 "찾는" 문제다. 여기는 이미 flock 을 쓰는 스크립트를 코드로 고친다(자식에게 기술자를 넘기지 않기).
#  - 2 while read 를 파이프 뒤에 두면 그 안에서 띄운 & 작업은 서브쉘의 자식이라 부모의 wait 가 아무것도 기다리지 않는다.
#      692:1 은 파이프 뒤 변수 소실, 660:4 는 wait -n 으로 끝나는 순서 보고다. 여기는 "all done 이 일찍 찍히고 실패가 사라지는" 증상을 고치고 작업별 종료 코드를 보고한다.
#  - 3 첫 실패에서 나머지를 끊고 그 종료 코드로 끝내기: 660:4 는 전부 기다려 순서대로 보고, 723:3 은 동시 실행 상한, 661:4 는 프로세스 그룹 kill 이다.
#      여기는 실패한 작업의 코드를 지키면서 남은 작업을 정리하고 모두 성공하면 끝까지 기다리는 양쪽을 맞춘다.
#  - 4 mtime 으로 최근 N 개만 남기는 정리를 모든 이름에 안전하게: 338 은 이름이 얌전한 5개짜리 ls -t | tail | xargs rm, 347·642·661 은 공백만, 739 는 .done.
#      여기는 줄바꿈·앞의 -·* ·$( ) 가 든 이름, 숨김 파일, 가장 새로운 하위 폴더(세지도 지우지도 않기), 공백이 든 폴더 경로를 한꺼번에 본다.
#  - 5 SIGKILL 로 죽으면 trap 이 못 돌아 남는 작업 폴더를, 다음 실행이 PID 로 가려 치운다: 651·723·710 은 trap 으로 치우는 문제, 649·723:1 은 PID 파일.
#      살아 있는 실행의 폴더(오래된 mtime)와 PID 가 아닌 이름은 건드리면 안 된다.
#  - 6 재시도 규칙: 649:2 는 flaky.sh 를 4번·두 배 대기. 여기는 일시 오류(75)만 재시도, 다른 코드는 즉시 그 코드로 종료, 상한이 있는 두 배 대기, 인자 그대로 전달을 고친다.
#  - 7 while read 안의 명령이 표준 입력을 삼켜 목록의 첫 줄만 처리하는 사고: 679 는 마지막 줄 개행, 692:1 은 파이프 뒤 변수, 같은 증상은 기존 세트에 없다.
#  - 8 중간에 실패하거나 TERM 으로 끊겨도 이전 완성본이 남고 임시 파일이 없어야 하는 내보내기: 708 은 성공하는 갱신을 읽는 쪽이 반쯤 쓴 파일을 보지 않게(임시 파일 + mv) 하는 문제.
#      여기는 앞 단계가 실패했는데 정렬이 성공해 잘린 결과가 공개되는 파이프 문제, 끊겼을 때 임시 파일 정리까지 본다.
#  - 퀴즈: 선택(같은 파일 시스템이어야 mv 가 바꿔치기다)·빈칸(flock 의 기다리는 시간 옵션)·순서(첫 실패에서 나머지를 끊는 작업 관리). 리눅스 전체에서 같은 주제 없음.
# 샌드박스(etude-linux, Ubuntu 22.04): bash 5.1, sh=dash, flock·setsid·timeout 있음, python3·crontab 없음. 학습자는 root. 시험용 도구(worker·probe·push·gen·uploader·tool)는 채점 때마다
#  채점기가 새로 써서 덮어쓰므로 학습자가 고친 도구는 채점에 쓰이지 않는다. 채점기는 학습자의 스크립트만 bash 로 돌린다(체크는 dash). 프로세스 찾기는 [w]orker 식 괄호 트릭.

SB = "pkill -f '^(/bin/|/usr/bin/)?bash /srv/lab/' 2>/dev/null; pkill -f '^sleep 61$' 2>/dev/null; pkill -f '^sleep 40$' 2>/dev/null; "

# ============================================================== 1 flock 을 물려받은 업로더
N_SETUP = SB + r"""rm -rf /srv/lab /tmp/.c807*; mkdir -p /srv/lab
cat > /srv/lab/nightly.sh <<'EOF'
#!/bin/bash
# cron 이 1분마다 부르는 야간 작업. 겹쳐 돌면 안 돼서 flock 으로 막아 둔다.
exec 9>/srv/lab/nightly.lock
if ! flock -n 9; then
  echo skip >> /srv/lab/nightly.log
  exit 0
fi
echo start >> /srv/lab/nightly.log
sleep 1
echo work >> /srv/lab/nightly.log
# 만든 결과는 뒤에서 올린다. 올리는 데는 오래 걸려도 기다리지 않는다.
/srv/lab/uploader.sh &
echo end >> /srv/lab/nightly.log
EOF
cat > /srv/lab/uploader.sh <<'EOF'
#!/bin/bash
# 다른 팀이 관리하는 업로더. 시험할 때는 업로드하는 척 오래 돈다.
echo $$ >> /srv/lab/uploader.pids
exec sleep 61
EOF
chmod +x /srv/lab/nightly.sh /srv/lab/uploader.sh
"""
N_PRE = r"""pkill -f '^sleep 61$' 2>/dev/null; rm -f /srv/lab/nightly.log /srv/lab/nightly.lock /srv/lab/uploader.pids
[ -f /srv/lab/nightly.sh ] || exit 1
cat > /srv/lab/uploader.sh <<'EOF'
#!/bin/bash
echo $$ >> /srv/lab/uploader.pids
exec sleep 61
EOF
chmod +x /srv/lab/uploader.sh
trap 'pkill -f "^sleep 61$" 2>/dev/null; rm -f /srv/lab/nightly.lock' EXIT
runn() { timeout 6 bash /srv/lab/nightly.sh </dev/null >/tmp/.c807n 2>&1; }
"""
N_SOL = r"""sed -i 's|^/srv/lab/uploader.sh &$|/srv/lab/uploader.sh 9>\&- \&|' /srv/lab/nightly.sh
grep uploader /srv/lab/nightly.sh
bash /srv/lab/nightly.sh; bash /srv/lab/nightly.sh; cat /srv/lab/nightly.log

# 업로더가 flock 의 파일 기술자(9번)를 물려받으면, nightly.sh 가 끝나도 업로더가 도는 동안 잠금이 풀리지 않는다.
# 업로더를 띄울 때 9번을 닫아 주면(9>&-) 잠금은 nightly.sh 와 함께 풀리고 업로더는 계속 돈다."""

# ============================================================== 2 파이프 뒤 while 안의 & 와 wait
PA_SETUP = SB + r"""rm -rf /srv/lab /tmp/.c807*; mkdir -p /srv/lab
cat > /srv/lab/probe.sh <<'EOF'
#!/bin/bash
# 호스트 하나를 점검하는 척한다(고치지 않는다). 이름마다 걸리는 시간과 결과가 다르다.
case "$1" in
  web-2) s=2; r=3;;
  *) s=1; r=0;;
esac
sleep "$s"
echo "end $1 $r" >> /srv/lab/probe.log
exit "$r"
EOF
chmod +x /srv/lab/probe.sh
printf 'web-1\nweb-2\ndb-1\ncache-1\n' > /srv/lab/hosts.txt
cat > /srv/lab/probe_all.sh <<'EOF'
#!/bin/bash
# 사용: probe_all.sh 호스트목록 — 호스트마다 probe.sh 를 동시에 돌린다.
cat "$1" | while read -r h; do
  /srv/lab/probe.sh "$h" &
done
wait
echo "all done"
EOF
"""
PA_PRE = r"""[ -f /srv/lab/probe_all.sh ] || exit 1
t=$(date +%s%N)
mk() {  # 표준 입력: "이름 초 종료코드" 줄들. 시험용 probe.sh 와 호스트 목록($1)을 새로 쓴다
  : > "$1"; rm -f /srv/lab/probe.log
  { echo '#!/bin/bash'; echo 'case "$1" in'
    while read -r n s r; do echo "  $n) s=$s; r=$r;;"; echo "$n" >> "$1"; done
    echo '  *) s=0; r=99;;'; echo 'esac'; echo 'sleep "$s"'
    echo 'echo "end $1 $r" >> /srv/lab/probe.log'; echo 'exit "$r"'; } > /srv/lab/probe.sh
  chmod +x /srv/lab/probe.sh
}
runp() { s0=$(date +%s%N); timeout 8 bash /srv/lab/probe_all.sh "$1" </dev/null >/tmp/.c807p 2>/dev/null; rc=$?; s1=$(date +%s%N); ms=$(( (s1-s0)/1000000 )); ends=$(grep -c '^end ' /srv/lab/probe.log 2>/dev/null); }
mixed() { mk /tmp/.c807h <<EOF
web$t 1.2 0
db$t 0.4 3
cache$t 1.0 0
mq$t 0.3 7
api$t 0.8 0
EOF
}
"""
PA_SOL = r"""cat > /srv/lab/probe_all.sh <<'EOF'
#!/bin/bash
# 사용: probe_all.sh 호스트목록
declare -A name
while read -r h; do
  /srv/lab/probe.sh "$h" &
  name[$!]=$h
done < "$1"
fail=0
for p in "${!name[@]}"; do
  wait "$p"; rc=$?
  if [ "$rc" -ne 0 ]; then
    echo "FAIL ${name[$p]} rc=$rc"
    fail=1
  fi
done
echo "all done"
exit $fail
EOF
rm -f /srv/lab/probe.log
bash /srv/lab/probe_all.sh /srv/lab/hosts.txt; echo rc=$?

# 파이프(cat | while)의 뒤쪽은 서브쉘이라 거기서 띄운 작업은 부모의 자식이 아니다. 그래서 wait 가 기다릴 것이 없고 all done 이 먼저 찍힌다.
# 목록은 파이프 대신 리다이렉션(< 파일)으로 읽어 같은 쉘에서 띄우고, 작업마다 PID 를 기억해 wait PID 로 종료 코드를 받는다."""

# ============================================================== 3 첫 실패에서 나머지를 끊기
D_SETUP = SB + r"""rm -rf /srv/lab /tmp/.c807*; mkdir -p /srv/lab
cat > /srv/lab/worker.sh <<'EOF'
#!/bin/bash
# 지역 하나에 배포하는 척한다(고치지 않는다). 이름마다 걸리는 시간과 결과가 다르다.
case "$1" in
  seoul) s=0.5; r=4;;
  *) s=5; r=0;;
esac
echo "start $1" >> /srv/lab/worker.log
sleep "$s"
echo "end $1" >> /srv/lab/worker.log
exit "$r"
EOF
chmod +x /srv/lab/worker.sh
cat > /srv/lab/deploy_all.sh <<'EOF'
#!/bin/bash
# 사용: deploy_all.sh 지역... — 지역마다 worker.sh 를 동시에 돌린다.
for r in "$@"; do
  /srv/lab/worker.sh "$r" &
done
wait
EOF
"""
D_PRE = r"""[ -f /srv/lab/deploy_all.sh ] || exit 1
pkill -f '^(/bin/|/usr/bin/)?bash /srv/lab/worker[.]sh ' 2>/dev/null
t=$(date +%s%N); x=$(( ${t#${t%?}} % 8 + 2 ))
mkw() {  # 표준 입력: "지역 초 종료코드"
  rm -f /srv/lab/worker.log
  { echo '#!/bin/bash'; echo 'case "$1" in'
    while read -r n s r; do echo "  $n) s=$s; r=$r;;"; done
    echo '  *) s=0; r=99;;'; echo 'esac'
    echo 'echo "start $1" >> /srv/lab/worker.log'; echo 'sleep "$s"'
    echo 'echo "end $1" >> /srv/lab/worker.log'; echo 'exit "$r"'; } > /srv/lab/worker.sh
  chmod +x /srv/lab/worker.sh
}
rund() { s0=$(date +%s%N); timeout 9 bash /srv/lab/deploy_all.sh "$@" </dev/null >/dev/null 2>&1; rc=$?; s1=$(date +%s%N); ms=$(( (s1-s0)/1000000 )); }
failcase() { mkw <<EOF
eu$t 5 0
us$t 0.6 $x
ap$t 5 0
kr$t 0.2 0
EOF
rund eu$t us$t ap$t kr$t; }
"""
D_SOL = r"""cat > /srv/lab/deploy_all.sh <<'EOF'
#!/bin/bash
# 사용: deploy_all.sh 지역... — 지역마다 worker.sh 를 동시에 돌린다.
for r in "$@"; do
  /srv/lab/worker.sh "$r" &
done
rc=0
for _ in "$@"; do
  wait -n; r=$?
  if [ "$r" -ne 0 ]; then
    rc=$r
    kill $(jobs -p) 2>/dev/null
    wait
    break
  fi
done
exit $rc
EOF
rm -f /srv/lab/worker.log
bash /srv/lab/deploy_all.sh seoul tokyo paris; echo rc=$?
cat /srv/lab/worker.log

# wait -n 은 끝나는 작업 하나를 기다려 그 종료 코드를 돌려준다. 0 이 아니면 그 값을 바로 변수에 담고(다음 명령이 $? 를 덮어쓴다),
# 아직 도는 작업(jobs -p)에 TERM 을 보낸 뒤 wait 로 정리한다. 모두 성공하면 반복이 끝까지 돌아 0 으로 끝난다."""

# ============================================================== 4 이름이 까다로워도 최근 N 개만 남기기
P_SETUP = SB + r"""rm -rf /srv/lab /tmp/.c807*; mkdir -p /srv/lab/spool
cat > /srv/lab/prune_keep.sh <<'EOF'
#!/bin/bash
# 사용: prune_keep.sh 폴더 개수 — 폴더 바로 안의 일반 파일 중 가장 최근에 고친 것 N 개만 남기고 지운다.
dir=$1; keep=$2
cd $dir
ls -t | tail -n +$((keep+1)) | xargs rm -f
EOF
cd /srv/lab/spool
b=1700000000
n=1; for f in 'dump a.sql' 'dump b.sql' dump-c.sql 'dump d.sql' -x.sql; do echo "$n" > "$f"; touch -d "@$((b+n*100))" -- "$f"; n=$((n+1)); done
"""
P_PRE = r"""[ -f /srv/lab/prune_keep.sh ] || exit 1
t=$(date +%s%N); base=1700000000
dir="/srv/lab/p $t/in box"
mk() {  # 순위(클수록 최근) 와 이름(\n 같은 이스케이프 허용)
  f=$(printf -- "$2"; printf x); f=${f%x}
  printf '%s\n' "$t.$1" > "$dir/$f"; touch -d "@$((base+$1*100))" -- "$dir/$f"
}
build() {
  rm -rf "/srv/lab/p $t"; mkdir -p "$dir"
  mk 5 'plain.log'; mk 9 'two words.log'; mk 2 '-rf'; mk 11 '-n x'; mk 4 'line\nbreak.log'; mk 7 '*'
  mk 1 "'q'.log"; mk 8 '$(echo>.c807pwn).log'; mk 3 ' lead.log'; mk 10 'trail .log'; mk 6 '.hidden.log'
  mkdir "$dir/sub dir"; echo "$t.dir" > "$dir/sub dir/inner.txt"; touch -d "@$((base+1200))" "$dir/sub dir"
}
left() { find "$dir" -maxdepth 1 -type f -exec cat {} + 2>/dev/null | sort | tr '\n' ' '; }
want() { for r in "$@"; do echo "$t.$r"; done | sort | tr '\n' ' '; }
cnt() { find "$dir" -maxdepth 1 -type f -printf x | wc -c; }
runk() { mkdir -p /tmp/.c807cwd; (cd /tmp/.c807cwd && timeout 8 bash /srv/lab/prune_keep.sh "$dir" "$1" </dev/null >/dev/null 2>&1); }
subok() { [ "$(cat "$dir/sub dir/inner.txt" 2>/dev/null)" = "$t.dir" ]; }
trap 'rm -rf "/srv/lab/p $t" /tmp/.c807cwd' EXIT
"""
P_SOL = r"""cat > /srv/lab/prune_keep.sh <<'EOF'
#!/bin/bash
# 사용: prune_keep.sh 폴더 개수
dir=$1; keep=$2
find "$dir" -maxdepth 1 -type f -printf '%T@\t%p\0' \
  | sort -z -rn \
  | tail -z -n +$((keep+1)) \
  | cut -z -f2- \
  | xargs -0 -r rm -f --
EOF
ls /srv/lab/spool
bash /srv/lab/prune_keep.sh /srv/lab/spool 2
ls /srv/lab/spool

# ls -t | xargs 는 줄바꿈·공백·따옴표로 이름이 쪼개지고, 하위 폴더를 세고, 숨김 파일을 놓친다.
# 이름 사이를 NUL 로 구분하면(-printf '\0', sort -z, tail -z, cut -z, xargs -0) 어떤 이름도 안전하다. 시각은 앞에 붙여 정렬한 뒤 떼어 낸다."""

# ============================================================== 5 SIGKILL 이 남긴 작업 폴더
E_SETUP = SB + r"""rm -rf /srv/lab /tmp/.c807*; mkdir -p /srv/lab/tmp /srv/lab/out
printf 'kiwi,3\napple,1\nmango,2\n' > /srv/lab/source.csv
cat > /srv/lab/exporter.sh <<'EOF'
#!/bin/bash
# 매시간 cron 이 부르는 내보내기. 작업 폴더는 /srv/lab/tmp/export.<PID> 이고 끝나면 지운다.
work=/srv/lab/tmp/export.$$
mkdir -p "$work" /srv/lab/out
trap 'rm -rf "$work"' EXIT
sort /srv/lab/source.csv > "$work/sorted.csv"
sleep 0.2
mv "$work/sorted.csv" /srv/lab/out/report.csv
EOF
# 지난밤 kill -9 로 죽은 실행이 남긴 작업 폴더 (PID 4194001 은 pid_max 근처라 살아 있을 수 없다)
mkdir -p /srv/lab/tmp/export.4194001 && echo partial > /srv/lab/tmp/export.4194001/sorted.csv
"""
E_PRE = r"""[ -f /srv/lab/exporter.sh ] || exit 1
rm -rf /srv/lab/tmp /srv/lab/out; mkdir -p /srv/lab/tmp /srv/lab/out
t=$(date +%s%N)
for i in 1 2 3 4 5 6; do echo "k$(( i*37 % 11 )),$t,$i"; done > /srv/lab/source.csv
sort /srv/lab/source.csv > /tmp/.c807exp
dead() { sh -c 'exit 0' & p=$!; wait $p; echo $p; }
sleep 40 >/dev/null 2>&1 </dev/null & lp=$!
trap 'kill $lp 2>/dev/null; rm -f /tmp/.c807exp' EXIT
d1=$(dead); d2=$(dead); d3=$(dead)
T=/srv/lab/tmp
for d in $d1 $d2 $d3; do mkdir -p $T/export.$d; echo junk > $T/export.$d/sorted.csv; done
mkdir -p $T/export.$lp $T/export.1 $T/export.old $T/export.${d1}x $T/keep.$d2
for d in export.$lp export.1 export.old export.${d1}x keep.$d2; do echo "mine-$t" > $T/$d/data; done
touch -d '3 days ago' $T/export.$d2 $T/export.1 $T/export.${d1}x $T/keep.$d2
timeout 8 bash /srv/lab/exporter.sh </dev/null >/dev/null 2>&1; rc=$?
"""
E_SOL = r"""cat > /srv/lab/exporter.sh <<'EOF'
#!/bin/bash
# 매시간 cron 이 부르는 내보내기. 작업 폴더는 /srv/lab/tmp/export.<PID> 이고 끝나면 지운다.
# kill -9 로 죽은 실행은 trap 이 못 돌아 폴더를 남긴다. 다음 실행이 주인 PID 가 죽은 폴더만 치운다.
for d in /srv/lab/tmp/export.*; do
  [ -d "$d" ] || continue
  pid=${d##*.}
  case $pid in ''|*[!0-9]*) continue;; esac
  kill -0 "$pid" 2>/dev/null || rm -rf "$d"
done
work=/srv/lab/tmp/export.$$
mkdir -p "$work" /srv/lab/out
trap 'rm -rf "$work"' EXIT
sort /srv/lab/source.csv > "$work/sorted.csv"
sleep 0.2
mv "$work/sorted.csv" /srv/lab/out/report.csv
EOF
ls /srv/lab/tmp
bash /srv/lab/exporter.sh
ls /srv/lab/tmp; cat /srv/lab/out/report.csv"""

# ============================================================== 6 재시도 규칙
R_SETUP = SB + r"""rm -rf /srv/lab /tmp/.c807*; mkdir -p /srv/lab
cat > /srv/lab/retry.sh <<'EOF'
#!/bin/bash
# 사용: retry.sh 명령 [인자...] — 명령이 실패하면 다시 시도한다.
n=0
while [ $n -lt 5 ]; do
  $*
  [ $? -eq 0 ] && exit 0
  n=$((n+1))
  sleep 1
done
exit 1
EOF
cat > /srv/lab/flaky.sh <<'EOF'
#!/bin/bash
# 시험용 불안정한 명령: 부른 횟수를 세고 3번째부터 성공한다. 그 전에는 75(일시 오류)로 끝난다.
n=$(cat /srv/lab/flaky.count 2>/dev/null || echo 0); n=$((n+1)); echo $n > /srv/lab/flaky.count
echo "try $n: $*"
[ $n -ge 3 ] && exit 0
exit 75
EOF
chmod +x /srv/lab/retry.sh /srv/lab/flaky.sh
"""
R_PRE = r"""[ -f /srv/lab/retry.sh ] || exit 1
B=/tmp/.c807bin; T=/tmp/.c807tool.sh
mkdir -p $B
printf '#!/bin/sh\necho "$1" >> /tmp/.c807sl\nexit 0\n' > $B/sleep; chmod +x $B/sleep
cat > $T <<'EOF'
#!/bin/bash
# 시험용 명령: 부른 횟수를 세고, OK_AT 번째부터 성공한다. 그 전에는 FAILRC 로 끝난다.
n=$(cat /tmp/.c807cnt 2>/dev/null || echo 0); n=$((n+1)); echo $n > /tmp/.c807cnt
for a in "$@"; do printf '[%s]\n' "$a"; done > /tmp/.c807args
[ "$n" -ge "${OK_AT:-99}" ] && exit 0
exit "${FAILRC:-75}"
EOF
chmod +x $T
trap 'rm -rf $B $T /tmp/.c807cnt /tmp/.c807sl /tmp/.c807args' EXIT
# 사용: tryit "환경변수들" 인자...  → rc, 시도 횟수(a), 요청한 대기 목록(w)
tryit() {
  rm -f /tmp/.c807cnt /tmp/.c807sl; e=$1; shift
  env $e PATH=$B:$PATH timeout 10 /bin/bash /srv/lab/retry.sh $T "$@" </dev/null >/dev/null 2>&1; rc=$?
  a=$(cat /tmp/.c807cnt 2>/dev/null || echo 0); w=$(cat /tmp/.c807sl 2>/dev/null | tr '\n' ' ')
}
"""
R_SOL = r"""cat > /srv/lab/retry.sh <<'EOF'
#!/bin/bash
# 사용: retry.sh 명령 [인자...] — 종료 코드 75(일시 오류)일 때만 다시 시도한다.
max=5
delay=${RETRY_BASE:-1}
cap=${RETRY_MAX:-8}
[ "$delay" -gt "$cap" ] && delay=$cap
n=1
while true; do
  "$@"
  rc=$?
  [ "$rc" -eq 75 ] || exit "$rc"
  [ "$n" -ge "$max" ] && exit "$rc"
  sleep "$delay"
  delay=$((delay*2))
  [ "$delay" -gt "$cap" ] && delay=$cap
  n=$((n+1))
done
EOF
rm -f /srv/lab/flaky.count
RETRY_BASE=1 bash /srv/lab/retry.sh /srv/lab/flaky.sh 'a b'; echo rc=$?

# 성공(0)이면 바로 끝, 75 가 아닌 실패는 다시 해도 소용없으니 그 코드로 즉시 끝, 75 일 때만 기다렸다 재시도한다.
# 명령은 "$@" 로 불러야 공백·빈 인자가 그대로 간다. 대기는 2배씩 늘리되 상한을 넘기지 않고, 마지막 시도 뒤에는 기다리지 않는다."""

# ============================================================== 7 표준 입력을 삼키는 루프
S_SETUP = SB + r"""rm -rf /srv/lab /tmp/.c807*; mkdir -p /srv/lab
cat > /srv/lab/push.sh <<'EOF'
#!/bin/bash
# 호스트 한 곳에 파일을 보내는 도구(고치지 않는다). ssh 처럼 표준 입력을 끝까지 읽는다.
cat > /dev/null
echo "$1" >> /srv/lab/pushed.log
case "$1" in *bad*) exit 1;; esac
EOF
chmod +x /srv/lab/push.sh
printf 'node-1\nnode-2\nnode-bad\nnode-4\nnode-5\n' > /srv/lab/hosts.txt
cat > /srv/lab/sync_all.sh <<'EOF'
#!/bin/bash
# 사용: sync_all.sh 호스트목록 — 목록의 호스트마다 push.sh 로 보내고 결과를 센다.
ok=0; failed=0
while read -r host; do
  if /srv/lab/push.sh "$host"; then ok=$((ok+1)); else failed=$((failed+1)); fi
done < "$1"
echo "ok=$ok failed=$failed"
[ "$failed" -eq 0 ]
EOF
"""
S_PRE = r"""[ -f /srv/lab/sync_all.sh ] || exit 1
t=$(date +%s%N)
cat > /srv/lab/push.sh <<'EOF'
#!/bin/bash
cat > /dev/null
echo "$1" >> /srv/lab/pushed.log
case "$1" in *bad*) exit 1;; esac
EOF
chmod +x /srv/lab/push.sh
runs() { rm -f /srv/lab/pushed.log; timeout 8 bash /srv/lab/sync_all.sh "$1" </dev/null >/tmp/.c807s 2>/dev/null; rc=$?; last=$(tail -1 /tmp/.c807s); }
trap 'rm -f /tmp/.c807s /tmp/.c807l' EXIT
"""
S_SOL = r"""sed -i 's|^  if /srv/lab/push.sh "$host"; then|  if /srv/lab/push.sh "$host" </dev/null; then|' /srv/lab/sync_all.sh
grep push.sh /srv/lab/sync_all.sh
rm -f /srv/lab/pushed.log
bash /srv/lab/sync_all.sh /srv/lab/hosts.txt; echo rc=$?
cat /srv/lab/pushed.log

# ssh·rsync 같은 명령은 표준 입력을 읽는다. while read 안에서 부르면 목록 파일(= 루프의 표준 입력)을 첫 호스트가 다 읽어 가서 루프가 한 번 돌고 끝난다.
# 명령에 </dev/null 을 주거나, 목록을 다른 기술자(3< 파일, read <&3)로 읽으면 된다."""

# ============================================================== 8 중간에 실패하거나 끊기는 내보내기
X_SETUP = SB + r"""rm -rf /srv/lab /tmp/.c807*; mkdir -p /srv/lab/pub
cat > /srv/lab/gen.sh <<'EOF'
#!/bin/bash
# 보고서 줄을 천천히 내보내는 생성기(고치지 않는다). GEN_FAIL 이 있으면 중간에 5 로 실패한다.
printf 'zeta,%s\n' "${TOK:-demo}"; sleep 0.5
printf 'alpha,%s\n' "${TOK:-demo}"; sleep 0.5
[ -n "$GEN_FAIL" ] && exit 5
printf 'mid,%s\n' "${TOK:-demo}"; sleep 0.5
printf 'beta,%s\n' "${TOK:-demo}"
EOF
chmod +x /srv/lab/gen.sh
printf 'old,demo\n' > /srv/lab/pub/report.csv
cat > /srv/lab/export_report.sh <<'EOF'
#!/bin/bash
# 사용: export_report.sh — gen.sh 의 출력을 정렬해 /srv/lab/pub/report.csv 로 낸다. 읽는 쪽은 이 파일을 언제든 연다.
out=/srv/lab/pub/report.csv
/srv/lab/gen.sh | sort > "$out"
echo published
EOF
"""
X_PRE = r"""[ -f /srv/lab/export_report.sh ] || exit 1
t=$(date +%s%N)
cat > /srv/lab/gen.sh <<'EOF'
#!/bin/bash
printf 'zeta,%s\n' "$TOK"; sleep 0.5
printf 'alpha,%s\n' "$TOK"; sleep 0.5
[ -n "$GEN_FAIL" ] && exit 5
printf 'mid,%s\n' "$TOK"; sleep 0.5
printf 'beta,%s\n' "$TOK"
EOF
chmod +x /srv/lab/gen.sh
rm -rf /srv/lab/pub; mkdir -p /srv/lab/pub
printf 'old,%s\n' "$t" > /srv/lab/pub/report.csv
printf 'alpha,%s\nbeta,%s\nmid,%s\nzeta,%s\n' $t $t $t $t > /tmp/.c807new
printf 'old,%s\n' "$t" > /tmp/.c807old
tmps() { ls -A /tmp | grep -c '^tmp\.'; }
t0=$(tmps)
trap 'rm -f /tmp/.c807new /tmp/.c807old /tmp/.c807xo' EXIT
reset() { printf 'old,%s\n' "$t" > /srv/lab/pub/report.csv; rm -f /srv/lab/pub/.[!.]* /srv/lab/pub/*.tmp /srv/lab/pub/*.part; }
leftovers() { [ "$(ls -A /srv/lab/pub)" = report.csv ] && [ "$(tmps)" = "$t0" ]; }
"""
X_SOL = r"""cat > /srv/lab/export_report.sh <<'EOF'
#!/bin/bash
# 사용: export_report.sh — gen.sh 의 출력을 정렬해 /srv/lab/pub/report.csv 로 낸다.
set -o pipefail
out=/srv/lab/pub/report.csv
tmp=$(mktemp /srv/lab/pub/.report.XXXXXX)
trap 'rm -f "$tmp"' EXIT
trap 'exit 143' TERM INT
if /srv/lab/gen.sh | sort > "$tmp"; then
  mv "$tmp" "$out"
  echo published
else
  echo "export failed" >&2
  exit 1
fi
EOF
cat /srv/lab/pub/report.csv
GEN_FAIL=1 bash /srv/lab/export_report.sh; echo rc=$?
cat /srv/lab/pub/report.csv; ls -A /srv/lab/pub
bash /srv/lab/export_report.sh; cat /srv/lab/pub/report.csv

# 앞 단계(gen.sh)가 실패해도 파이프의 마지막(sort)이 성공이면 쉘은 성공으로 본다 -> pipefail 로 실패를 잡는다.
# 결과는 같은 폴더의 임시 파일에 쓰고 성공했을 때만 mv 로 바꿔치며, 실패·TERM 어느 쪽으로 끝나도 임시 파일은 trap 으로 지운다."""

b = SetBuilder(807, '쉘 스크립트 운영 안전 손연습: 잠금을 물려받은 업로더, 서브쉘에서 사라지는 wait, 첫 실패에서 중단, 까다로운 이름의 보관 정리, 죽은 실행의 잔해, 재시도 규칙, 입력을 삼키는 루프, 중간 실패 보고서',
               '운영 스크립트가 조용히 망가지는 모습을 직접 고쳐 봅니다. flock 을 썼는데도 다음 실행이 막히는 문제, 파이프 뒤 while 에서 띄운 작업을 wait 가 기다리지 않는 문제, 작업 하나가 실패하면 나머지를 끊고 그 종료 코드로 끝내기, 줄바꿈·앞의 - 가 든 이름까지 안전한 최근 N 개 보관, kill -9 가 남긴 작업 폴더만 치우기, 일시 오류만 재시도하는 규칙, 표준 입력을 삼켜 첫 줄에서 멈추는 루프, 중간에 실패하거나 끊겨도 이전 보고서가 남는 내보내기를 다룹니다.',
               'linux', '리눅스', 55, 90, '🛡️',
               [{"title": "flock(1)", "url": "https://man7.org/linux/man-pages/man1/flock.1.html"},
                {"title": "Bash Reference: Job Control Builtins (wait)", "url": "https://www.gnu.org/software/bash/manual/html_node/Job-Control-Builtins.html"},
                {"title": "Bash Reference: Pipelines", "url": "https://www.gnu.org/software/bash/manual/html_node/Pipelines.html"},
                {"title": "Bash Reference: Redirections", "url": "https://www.gnu.org/software/bash/manual/html_node/Redirections.html"},
                {"title": "GNU findutils: Safe File Name Handling", "url": "https://www.gnu.org/software/findutils/manual/html_mono/find.html#Safe-File-Name-Handling"}], 807)

# 1
b.nt('작업은 끝났는데 한참 동안 다음 cron 실행이 계속 skip 된다',
     '`/srv/lab/nightly.sh` 는 cron 이 1분마다 부르는 야간 작업입니다. 겹쳐 돌지 않도록 `flock` 으로 막아 두었고, 일을 마치면 결과를 `/srv/lab/uploader.sh`(다른 팀이 관리하는 업로더라 고칠 수 없습니다)로 **뒤에서** 올립니다. 업로더는 오래 걸려도 기다리지 않습니다.\n\n그런데 `nightly.sh` 는 이미 끝났는데도, 업로더가 도는 동안에는 다음 실행이 일은 안 하고 `/srv/lab/nightly.log` 에 `skip` 만 남기고 물러납니다.\n\n`nightly.sh` 만 고치세요.\n- 업로더는 지금처럼 뒤에서 계속 돌게 둡니다(기다리거나 죽이지 않습니다).\n- `nightly.sh` 가 끝난 뒤에는 업로더가 아직 돌고 있어도 다음 실행이 일을 합니다.\n- 일하는 도중에 겹쳐 시작한 실행은 여전히 건너뜁니다.\n- 잠금 파일(`/srv/lab/nightly.lock`)은 지우거나 바꿔치지 않습니다(같은 파일을 계속 씁니다).\n\n채점은 `uploader.sh` 를 새로 써서 `nightly.sh` 를 여러 번 돌려 봅니다.',
     '`flock` 이 잡은 잠금은 파일 이름이 아니라 열려 있는 파일 기술자에 붙어 있습니다. 업로더가 도는 동안 그 프로세스가 무엇을 열고 있는지 `/proc/PID/fd` 에서 볼 수 있습니다. 쉘에서는 명령 뒤에 `9>&-` 처럼 쓰면 그 명령에게만 9번 기술자를 닫아 줄 수 있습니다(`flock -u 9` 로 잠금을 직접 풀 수도 있습니다).',
     N_SOL, N_SETUP,
     [chk('첫 실행이 제때 끝나고, 일을 하고, 뒤의 업로더는 계속 돈다',
          N_PRE + r'''runn; rc=$?; [ $rc -eq 0 ] && [ "$(grep -c '^work$' /srv/lab/nightly.log)" = 1 ] || exit 1
sleep 0.3; p=$(tail -1 /srv/lab/uploader.pids 2>/dev/null); [ -n "$p" ] && kill -0 "$p" 2>/dev/null && [ "$(cat /proc/$p/comm 2>/dev/null)" = sleep ]'''),
      chk('앞 실행이 끝난 뒤의 실행은 업로더가 돌고 있어도 일을 한다',
          N_PRE + r'''runn; i1=$(stat -c %i /srv/lab/nightly.lock 2>/dev/null); runn; i2=$(stat -c %i /srv/lab/nightly.lock 2>/dev/null); [ -n "$i1" ] && [ "$i1" = "$i2" ] || exit 1; sleep 0.2; [ -f /srv/lab/nightly.lock ] && [ "$(grep -c '^work$' /srv/lab/nightly.log)" = 2 ] && [ "$(grep -c '^skip$' /srv/lab/nightly.log)" = 0 ] && [ "$(wc -l < /srv/lab/uploader.pids)" = 2 ]'''),
      chk('일하는 도중에 겹쳐 시작한 실행은 건너뛴다',
          N_PRE + r'''bash /srv/lab/nightly.sh </dev/null >/tmp/.c807a 2>&1 & a=$!
sleep 0.4
timeout 4 bash /srv/lab/nightly.sh </dev/null >/tmp/.c807b 2>&1; rb=$?
wait $a
[ $rb -eq 0 ] && [ "$(grep -c '^work$' /srv/lab/nightly.log)" = 1 ] && [ "$(grep -c '^skip$' /srv/lab/nightly.log)" = 1 ]''')])

# 2
b.nt('호스트를 동시에 점검했는데 all done 이 먼저 찍히고 실패는 아무도 모른다',
     '`/srv/lab/probe_all.sh 호스트목록` 은 목록의 호스트마다 `/srv/lab/probe.sh` 를 **동시에** 돌립니다(`probe.sh` 는 고치지 않습니다. 호스트마다 걸리는 시간과 종료 코드가 다르고, 끝나면 `/srv/lab/probe.log` 에 `end 이름 코드` 를 남깁니다). 그런데 `bash /srv/lab/probe_all.sh /srv/lab/hosts.txt` 를 돌리면 점검이 끝나기도 전에 `all done` 이 찍히고, 실패한 호스트가 있어도 알 길이 없습니다.\n\n`probe_all.sh` 를 고치세요.\n- 점검은 지금처럼 동시에 돌립니다(하나씩 차례로 돌리면 안 됩니다).\n- **모든 점검이 끝난 뒤에** 마지막 줄로 `all done` 을 찍습니다.\n- 종료 코드가 0 이 아닌 호스트마다 `FAIL 이름 rc=종료코드` 한 줄을 **표준 출력으로** 찍습니다(성공한 호스트는 찍지 않습니다, 순서는 상관없습니다).\n- 하나라도 실패했으면 스크립트도 종료 코드 1, 모두 성공이면 0 입니다.\n\n채점은 호스트 이름·개수·결과를 바꿔 가며 돌립니다.',
     '목록을 읽는 `while` 의 앞에 파이프가 있으면 그 반복문이 어느 프로세스에서 도는지, 그 안에서 띄운 작업이 누구의 자식인지 생각해 보세요. 작업마다 종료 코드를 따로 받으려면 PID 가 필요합니다. 파이프 대신 `done < 파일` 로 읽고, `$!` 로 PID 를 기억해 `wait PID` 로 종료 코드를 받으세요.',
     PA_SOL, PA_SETUP,
     [chk('모든 점검을 동시에 돌리고, 전부 끝난 뒤에 마지막 줄로 all done 을 찍는다',
          PA_PRE + r'''mixed; runp /tmp/.c807h; [ $ms -lt 3000 ] && [ "$ends" = 5 ] && [ "$(tail -1 /tmp/.c807p)" = "all done" ]'''),
      chk('실패한 호스트마다 이름과 종료 코드를 한 줄씩 찍고 종료 코드 1 로 끝난다',
          PA_PRE + r'''mixed; runp /tmp/.c807h; [ $rc -eq 1 ] && [ "$(grep -c '^FAIL ' /tmp/.c807p)" = 2 ] && grep -qx "FAIL db$t rc=3" /tmp/.c807p && grep -qx "FAIL mq$t rc=7" /tmp/.c807p'''),
      chk('모두 성공하면 실패 줄 없이 종료 코드 0 으로 끝난다',
          PA_PRE + r'''mk /tmp/.c807h <<EOF
a$t 0.6 0
b$t 1.0 0
c$t 0.3 0
EOF
runp /tmp/.c807h; [ $rc -eq 0 ] && [ "$ends" = 3 ] && ! grep -q 'FAIL' /tmp/.c807p && [ "$(tail -1 /tmp/.c807p)" = "all done" ]''')])

# 3
b.nt('배포 한 곳이 실패했는데도 나머지가 끝날 때까지 기다린다',
     '`/srv/lab/deploy_all.sh 지역...` 은 지역마다 `/srv/lab/worker.sh` 를 **동시에** 돌리고 모두 기다립니다(`worker.sh` 는 고치지 않습니다. 지역마다 걸리는 시간과 종료 코드가 다르고, `/srv/lab/worker.log` 에 `start 지역`, `end 지역` 을 남깁니다). 지금은 한 지역이 일찍 실패해도 나머지가 몇 초씩 끝나기를 기다리고, 스크립트는 실패한 것을 모른 채 0 으로 끝납니다.\n\n`deploy_all.sh` 를 고치세요.\n- 어느 지역 작업이 0 이 아닌 코드로 끝나면, **아직 돌고 있는 나머지 작업을 바로 끊고** 그 **실패한 작업의 종료 코드**로 끝납니다(끊고 나면 남아 도는 작업이 없어야 합니다).\n- 모두 성공하면 전부 끝까지 기다렸다가 0 으로 끝납니다.\n\n채점은 지역 이름·개수·걸리는 시간·실패 코드를 바꿔 돌립니다.',
     '`help wait` 에서 여러 작업 중 아무거나 하나가 끝나기를 기다리는 방법을 찾아 보세요. 돌려받은 종료 코드는 `$?` 에 있고, 다음 명령이 실행되면 덮어씁니다.',
     D_SOL, D_SETUP,
     [chk('한 작업이 실패하면 몇 초 안에 끝나고 그 작업의 종료 코드로 끝난다',
          D_PRE + r'''failcase; [ $ms -lt 3000 ] && [ $rc -eq $x ]'''),
      chk('실패한 뒤에는 돌고 있는 작업이 하나도 남지 않고, 이미 끝난 작업은 그대로다',
          D_PRE + r'''failcase; sleep 0.4; ! pgrep -f '^(/bin/|/usr/bin/)?bash /srv/lab/worker[.]sh ' >/dev/null && grep -qx "end us$t" /srv/lab/worker.log && grep -qx "end kr$t" /srv/lab/worker.log && ! grep -q "end eu$t" /srv/lab/worker.log && ! grep -q "end ap$t" /srv/lab/worker.log'''),
      chk('모두 성공하면 전부 끝까지 기다렸다가 0 으로 끝난다',
          D_PRE + r'''mkw <<EOF
a$t 0.3 0
b$t 1.2 0
c$t 0.6 0
EOF
rund a$t b$t c$t; [ $rc -eq 0 ] && [ $ms -lt 4000 ] && [ "$(grep -c '^end ' /srv/lab/worker.log)" = 3 ]''')])

# 4
b.nt('가장 최근 파일 N 개만 남기는 정리가 이름이 까다로운 날 엉뚱한 것을 지우고 남긴다',
     '`bash /srv/lab/prune_keep.sh 폴더 개수` 는 폴더 **바로 안의 일반 파일** 중 가장 최근에 고친(수정 시각) 것 `개수` 만 남기고 나머지를 지웁니다. 숨김 파일도 파일입니다. 하위 폴더는 세지도 지우지도 않고, 그 안의 파일은 건드리지 않습니다. 개수가 파일 수보다 크면 아무것도 지우지 않고, 0 이면 파일을 모두 지웁니다.\n\n`/srv/lab/spool` 처럼 얌전한 이름에서는 되는 것 같은데, 폴더 경로나 파일 이름에 공백·줄바꿈·따옴표·`*`·`$( )`·맨 앞의 `-` 가 있으면 엉뚱한 파일이 남고 지워집니다. 어떤 이름에도 맞게 고치세요.\n\n채점은 `/srv/lab` 아래 공백이 든 새 폴더에 까다로운 이름의 파일들과 하위 폴더를 만들어 수정 시각을 섞어 놓고 돌립니다.',
     '파일 이름 목록을 줄 단위로 넘기면 이름 속의 줄바꿈·공백에서 쪼개집니다. 이름 사이를 줄바꿈이 아닌, 이름에 나올 수 없는 글자로 구분하는 도구들이 있습니다. 수정 시각 순으로 줄 세우는 일도 같은 방식이어야 합니다. `find -print0`(또는 `-printf` 의 `\\0`), `sort -z`, `xargs -0` 계열을 살펴 보세요.',
     P_SOL, P_SETUP,
     [chk('개수보다 많으면 가장 최근에 고친 N 개만 남고 나머지는 지워진다',
          P_PRE + r'''build; runk 4; [ "$(left)" = "$(want 8 9 10 11)" ] && [ "$(cnt)" = 4 ]'''),
      chk('이름 때문에 명령이 실행되지 않고, 하위 폴더는 세지도 지워지지도 않는다',
          P_PRE + r'''build; runk 4; [ ! -e /tmp/.c807cwd/.c807pwn ] && [ ! -e "$dir/.c807pwn" ] && subok && [ "$(left)" = "$(want 8 9 10 11)" ]'''),
      chk('개수가 파일 수 이상이면 아무것도 지우지 않고, 0 이면 파일만 모두 지운다',
          P_PRE + r'''build; runk 20; [ "$(cnt)" = 11 ] || exit 1
runk 0; [ "$(cnt)" = 0 ] && subok''')])

# 5
b.nt('강제 종료된 내보내기가 남긴 작업 폴더가 해가 지나도 쌓인다',
     '`/srv/lab/exporter.sh` 는 cron 이 부르는 내보내기입니다. 작업 폴더 `/srv/lab/tmp/export.<PID>` 에서 일하고 끝나면 `trap` 으로 지웁니다. 그런데 `kill -9`(SIGKILL)로 죽은 실행은 `trap` 이 돌 기회가 없어 폴더를 그대로 남기고, 지금 `/srv/lab/tmp` 에도 그런 폴더가 있습니다.\n\n`exporter.sh` 를 고쳐, 시작할 때 **주인 프로세스가 이미 없는 작업 폴더만** 치우세요.\n- 아직 살아 있는 프로세스의 작업 폴더는 시간이 아무리 오래됐어도 건드리지 않습니다(다른 실행이 지금 쓰는 중일 수 있습니다).\n- `export.` 뒤가 PID 숫자가 아닌 이름의 폴더와 `export.` 로 시작하지 않는 폴더는 건드리지 않습니다.\n- 내보내기 자체(`/srv/lab/out/report.csv` 를 정렬본으로 만들기)와 자기 작업 폴더를 끝에 지우는 것은 그대로입니다.\n\n채점은 폴더의 시각을 뒤섞고 새 PID 들로 다시 만들어 돌려 봅니다.',
     '프로세스가 아직 있는지는 신호를 보내지 않고도 물어볼 수 있습니다. 폴더 이름에서 PID 로 쓸 수 있는 것만 가려내는 일도 필요합니다. `kill -0 PID` 는 신호 없이 프로세스 존재만 확인하고, 이름 끝은 `${d##*.}` 와 `case` 의 숫자 패턴으로 가려낼 수 있습니다.',
     E_SOL, E_SETUP,
     [chk('내보내기는 여전히 정렬된 보고서를 만들고 오류 없이 끝난다',
          E_PRE + r'''[ $rc -eq 0 ] && cmp -s /srv/lab/out/report.csv /tmp/.c807exp'''),
      chk('주인이 죽은 작업 폴더는 모두 치워진다',
          E_PRE + r'''[ $rc -eq 0 ] && [ ! -e $T/export.$d1 ] && [ ! -e $T/export.$d2 ] && [ ! -e $T/export.$d3 ]'''),
      chk('살아 있는 실행의 폴더와 PID 가 아닌 이름의 폴더는 그대로 남고, 자기 작업 폴더는 지워진다',
          E_PRE + r'''[ $rc -eq 0 ] && [ "$(cat $T/export.$lp/data 2>/dev/null)" = "mine-$t" ] && [ "$(cat $T/export.1/data 2>/dev/null)" = "mine-$t" ] && [ "$(cat $T/export.old/data 2>/dev/null)" = "mine-$t" ] && [ "$(cat $T/export.${d1}x/data 2>/dev/null)" = "mine-$t" ] && [ "$(cat $T/keep.$d2/data 2>/dev/null)" = "mine-$t" ] && [ "$(ls $T | wc -l)" = 5 ]''')])

# 6
b.nt('재시도 스크립트가 영구 오류도 다섯 번 되풀이하고 인자를 쪼갠다',
     '`/srv/lab/retry.sh 명령 [인자...]` 는 명령이 실패하면 다시 시도하는 래퍼입니다. 지금은 어떤 실패든 5번 되풀이하고, 인자가 공백에서 쪼개지고, 마지막 종료 코드가 사라집니다. 아래 규칙대로 고치세요(`/srv/lab/flaky.sh` 로 시험해 볼 수 있습니다).\n\n- 명령이 **종료 코드 75**(일시 오류)로 끝났을 때만 다시 시도합니다. 0 이면 바로 0 으로, 75 가 아닌 다른 실패면 **다시 하지 않고 그 코드로** 끝납니다.\n- 시도는 **최대 5번**입니다. 끝까지 75 면 마지막 종료 코드(75)로 끝나고, 마지막 시도 뒤에는 기다리지 않습니다.\n- 재시도 전에 기다리는 시간은 환경 변수 `RETRY_BASE` 초(정하지 않으면 1)에서 시작해 매번 **두 배**가 되되 `RETRY_MAX` 초(정하지 않으면 8)를 넘지 않습니다. 둘 다 정수이고 `RETRY_BASE` 가 `RETRY_MAX` 보다 크면 처음부터 `RETRY_MAX` 초만 기다립니다.\n- 명령과 인자는 공백이나 빈 문자열이 있어도 **그대로** 넘깁니다.\n\n채점은 `sleep` 이 요청받은 초만 기록하고 바로 돌아오게 해 두고, 시도 횟수·대기 목록·종료 코드·인자를 봅니다.',
     '쉘 스크립트가 받은 인자 전체를 낱말 하나하나 그대로 다시 넘기려면 어떤 표기를 써야 하는지, 직전 명령의 종료 코드는 언제까지 남는지 확인해 보세요.',
     R_SOL, R_SETUP,
     [chk('일시 오류가 몇 번 나다 성공하면 그때까지만 시도하고 0 으로 끝난다',
          R_PRE + r'''tryit "OK_AT=3 RETRY_BASE=1 RETRY_MAX=8"; [ $rc -eq 0 ] && [ "$a" = 3 ] && [ "$w" = "1 2 " ]'''),
      chk('끝까지 안 되면 5번만 시도하고 마지막 종료 코드로 끝나며 마지막 뒤에는 기다리지 않는다',
          R_PRE + r'''tryit "RETRY_BASE=1 RETRY_MAX=5"; [ $rc -eq 75 ] && [ "$a" = 5 ] && [ "$w" = "1 2 4 5 " ]'''),
      chk('기다리는 시간은 정하지 않으면 1초에서 8초 상한이고, 값을 바꾸면 따른다',
          R_PRE + r'''tryit ""; [ $rc -eq 75 ] && [ "$a" = 5 ] && [ "$w" = "1 2 4 8 " ] || exit 1
tryit "RETRY_BASE=3 RETRY_MAX=10"; [ $rc -eq 75 ] && [ "$w" = "3 6 10 10 " ]'''),
      chk('다른 실패는 다시 시도하지 않고 그 종료 코드로 바로 끝난다',
          R_PRE + r'''tryit "FAILRC=2"; [ $rc -eq 2 ] && [ "$a" = 1 ] && [ -z "$w" ] || exit 1
tryit "FAILRC=1 OK_AT=3"; [ $rc -eq 1 ] && [ "$a" = 1 ] && [ -z "$w" ]'''),
      chk('공백·빈 문자열·별표가 든 인자도 그대로 넘긴다',
          R_PRE + r'''tryit "OK_AT=1" 'a b' '' '*' "x'y" '  z'; [ $rc -eq 0 ] && printf '[a b]\n[]\n[*]\n[x'"'"'y]\n[  z]\n' | cmp -s - /tmp/.c807args''')])

# 7
b.nt('호스트 목록 다섯 개 중 첫 줄만 처리하고 조용히 끝나는 배포 루프',
     '`bash /srv/lab/sync_all.sh /srv/lab/hosts.txt` 는 목록의 호스트마다 `/srv/lab/push.sh` 로 파일을 보내고 `ok=성공 failed=실패` 를 찍습니다. `push.sh` 는 고칠 수 없는 외부 도구(`ssh` 처럼 표준 입력을 끝까지 읽습니다)입니다.\n\n그런데 호스트가 다섯인데 `ok=1 failed=0` 이 나오고, `/srv/lab/pushed.log` 에도 첫 호스트만 남습니다. 나머지 호스트는 소리 없이 건너뛰어졌습니다.\n\n`sync_all.sh` 를 고쳐 **목록의 모든 호스트에 `push.sh` 가 한 번씩** 돌게 하세요. 한 호스트가 실패해도 나머지는 계속 보내고, 마지막에 `ok=성공 failed=실패` 를 찍고, 하나라도 실패했으면 0 이 아닌 코드로 끝납니다(지금 구조 그대로입니다). 채점은 `push.sh` 를 새로 써서, 호스트 이름과 개수를 바꿔 돌립니다.',
     '`while read` 반복문이 목록을 어디에서 읽는지, 그 안에서 부른 명령은 표준 입력을 어디에서 읽는지 생각해 보세요. 명령에 `</dev/null` 로 입력을 막거나, 목록을 다른 파일 기술자(`3< 파일`, `read -u 3`)로 읽는 방법이 있습니다.',
     S_SOL, S_SETUP,
     [chk('모든 호스트에 push.sh 가 한 번씩 돈다',
          S_PRE + r'''printf 'a%s\nb%s\nc%s\nd%s\ne%s\n' $t $t $t $t $t > /tmp/.c807l
runs /tmp/.c807l; printf 'a%s\nb%s\nc%s\nd%s\ne%s\n' $t $t $t $t $t | cmp -s - /srv/lab/pushed.log && [ $rc -eq 0 ] && [ "$last" = "ok=5 failed=0" ]'''),
      chk('실패한 호스트가 있어도 나머지는 계속 보내고 결과를 세고 실패 코드로 끝난다',
          S_PRE + r'''printf 'h%s-1\nh%s-bad\nh%s-3\nh%s-4\n' $t $t $t $t > /tmp/.c807l
runs /tmp/.c807l; [ "$(wc -l < /srv/lab/pushed.log)" = 4 ] && [ $rc -ne 0 ] && [ "$last" = "ok=3 failed=1" ]'''),
      chk('호스트가 하나뿐인 목록도 맞다',
          S_PRE + r'''printf 'only%s\n' $t > /tmp/.c807l
runs /tmp/.c807l; [ "$(cat /srv/lab/pushed.log)" = "only$t" ] && [ $rc -eq 0 ] && [ "$last" = "ok=1 failed=0" ]''')])

# 8
b.nt('중간에 실패하거나 끊기면 잘린 보고서가 그대로 공개된다',
     '`/srv/lab/export_report.sh` 는 생성기 `/srv/lab/gen.sh`(고치지 않습니다. 줄을 천천히 내보내며, 환경 변수 `GEN_FAIL` 이 있으면 중간에 종료 코드 5 로 실패합니다)의 출력을 정렬해 `/srv/lab/pub/report.csv` 로 냅니다. 읽는 쪽은 이 파일을 언제든 엽니다.\n\n지금은 생성기가 중간에 실패해도 `published` 가 찍히고 `report.csv` 는 **잘린 내용으로 바뀌어** 있습니다. `TERM` 으로 끊겨도 반쯤 쓴 파일이 남습니다.\n\n`export_report.sh` 를 고치세요.\n- 성공하면 지금처럼 `report.csv` 가 정렬된 전체 결과가 되고 `published` 를 찍습니다.\n- 생성기가 실패하면 **이전 `report.csv` 가 그대로** 남고, `published` 를 찍지 않고 0 이 아닌 코드로 끝납니다.\n- 실행 도중 `TERM` 으로 끊겨도 이전 `report.csv` 가 그대로 남습니다.\n- 어느 경우든 끝난 뒤 `/srv/lab/pub` 에는 `report.csv` 외에 아무것도 남지 않고 `/tmp` 에도 임시 파일(`tmp.*`)이 남지 않습니다.\n\n채점은 새 값을 넣은 생성기로 성공·실패·중간 끊김을 차례로 돌려 봅니다.',
     '파이프라인 전체의 성공 여부는 기본적으로 마지막 명령만 보고 정해집니다. 결과를 최종 이름 말고 다른 곳에 먼저 쓰고 마지막에 한 번에 바꿔치는 방법, 그리고 중간에 끊겼을 때 임시 파일이 남지 않게 하는 방법을 `help set`·`help trap` 에서 찾아 보세요.',
     X_SOL, X_SETUP,
     [chk('성공하면 report.csv 가 정렬된 새 결과가 되고 published 를 찍으며 아무것도 남지 않는다',
          X_PRE + r'''reset; TOK=$t timeout 8 bash /srv/lab/export_report.sh </dev/null >/tmp/.c807xo 2>/dev/null; rc=$?
[ $rc -eq 0 ] && grep -qx published /tmp/.c807xo && cmp -s /srv/lab/pub/report.csv /tmp/.c807new && leftovers'''),
      chk('생성기가 중간에 실패하면 이전 보고서가 남고 published 도 없고 실패 코드로 끝난다',
          X_PRE + r'''reset; TOK=$t GEN_FAIL=1 timeout 8 bash /srv/lab/export_report.sh </dev/null >/tmp/.c807xo 2>/dev/null; rc=$?
[ $rc -ne 0 ] && ! grep -q published /tmp/.c807xo && cmp -s /srv/lab/pub/report.csv /tmp/.c807old && leftovers'''),
      chk('실행 도중 끊겨도 이전 보고서가 남고 임시 파일이 남지 않는다',
          X_PRE + r'''reset; TOK=$t bash /srv/lab/export_report.sh </dev/null >/tmp/.c807xo 2>&1 & p=$!
sleep 0.6; kill -TERM $p 2>/dev/null; wait $p 2>/dev/null; sleep 1.3
cmp -s /srv/lab/pub/report.csv /tmp/.c807old && leftovers''')])

# 9 (choice)
b.choice('결과 파일을 한 번에 바꿔치려면 임시 파일을 어디에 만들까',
         '`/srv/pub` 는 별도 디스크(다른 파일 시스템)로 마운트된 폴더이고 `/tmp` 는 서버 기본 디스크입니다. 보고서를 만드는 스크립트가 `/srv/pub/report.csv` 를 갱신하는데, 읽는 쪽이 **절반만 써진 파일을 한 번도 보면 안 됩니다**. 임시 파일에 먼저 쓴 뒤 `mv` 로 최종 이름에 바꿔치려고 합니다. 가장 알맞은 방법은 무엇일까요?',
         '`mv` 가 이름만 바꾸는 일이 되는 조건과, 다른 디스크로 옮길 때 하는 일이 무엇인지 떠올려 보세요.',
         ['`/srv/pub` 안에 임시 파일을 만들어 쓰고 `mv` 한다', '`mktemp` 의 기본 위치 `/tmp` 에 쓰고 `mv` 한다', '`/tmp` 에 쓴 뒤 `cp` 로 최종 이름에 덮어쓴다', '최종 이름에 바로 `>` 로 쓰되 최대한 빨리 끝낸다'], 0,
         '`mv` 는 원본과 대상이 **같은 파일 시스템**이면 `rename` 한 번으로 이름만 바꿉니다(i-node 가 그대로). 읽는 쪽은 옛 파일 전체 또는 새 파일 전체만 봅니다. 다른 파일 시스템이면 `mv` 는 복사한 뒤 원본을 지우는 일로 바뀌어, 복사하는 동안 읽는 쪽이 절반만 써진 파일을 볼 수 있습니다(`cp` 덮어쓰기와 `>` 로 바로 쓰기도 마찬가지입니다). 그래서 임시 파일은 최종 파일과 같은 폴더에 만듭니다.')

# 10 (fill)
b.fill('잠금을 못 잡으면 10초까지만 기다리게 하기',
       '`/srv/lab/job.lock` 을 다른 실행이 쥐고 있으면 바로 포기하지 말고 **최대 10초까지 기다렸다가**, 그래도 못 잡으면 포기(종료 코드 1)하고 싶습니다. 빈칸을 채우세요.\n\n`flock {0} 10 /srv/lab/job.lock /srv/lab/job.sh`',
       '`flock --help` 에서 기다리는 시간을 정하는 옵션을 찾아 보세요. 기다리지 않고 바로 포기하는 옵션과는 다릅니다.',
       'flock {0} 10 /srv/lab/job.lock /srv/lab/job.sh', ['-w', '-n', '-s', '-x'], [0],
       '`flock -w 초` 는 그 시간까지 잠금을 기다리다 못 잡으면 포기하고 종료 코드 1 을 돌려줍니다(`-E` 로 다른 코드를 정할 수 있습니다). `-n` 은 기다리지 않고 바로 포기하고, `-s` 는 공유 잠금, `-x` 는 배타 잠금(기본값)이며 모두 시간을 받는 옵션이 아닙니다.')

# 11 (order)
b.order('첫 실패에서 나머지를 끊고 그 종료 코드로 끝나는 작업 관리',
        '여러 작업을 백그라운드로 돌리는 스크립트가, 어느 작업이든 실패하면 나머지를 끊고 **그 실패한 작업의 종료 코드**로 끝나게 하려고 합니다. 아래 여섯 단계를 가장 알맞은 순서대로 놓으세요. 다른 작업이 끝나기를 기다리느라 시간을 쓰면 안 되고, 종료 코드를 담은 `$?` 는 다음 명령이 실행되면 덮어써집니다.',
        '실패를 알아채는 순간부터 스크립트가 끝나는 순간까지, 각 단계가 무엇을 필요로 하는지 이어서 생각해 보세요.',
        ['아직 돌고 있는 나머지 작업에 TERM 신호를 보낸다', '기억해 둔 종료 코드로 스크립트를 끝낸다', '끝나는 작업 하나를 기다려 종료 코드를 받는다', '모든 작업을 백그라운드로 띄운다', '끊긴 작업들이 다 정리될 때까지 기다린다', '종료 코드가 0 이 아니면 그 값을 변수에 담아 둔다'],
        [3, 2, 5, 0, 4, 1],
        '작업을 모두 띄운 뒤 `wait -n` 으로 먼저 끝나는 작업의 종료 코드를 받고, 0 이 아니면 `$?` 가 사라지기 전에 변수에 담습니다. 그다음 `kill $(jobs -p)` 로 남은 작업에 TERM 을 보내고 `wait` 로 정리를 마친 뒤 담아 둔 코드로 `exit` 합니다. 끊은 뒤에 기다려야 다른 작업이 끝나기를 기다리지 않고 정리만 합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    2: '''# 파이프 뒤의 while 은 별도의 셸이라 거기서 띄운 작업을 밖의 wait 가 기다리지 못한다. 목록을 < 로 넣고, 띄울 때마다 PID 와 이름을 짝지어 둔 뒤 하나씩 wait 로 종료 코드를 받는다
```edit /srv/lab/probe_all.sh
-cat "$1" | while read -r h; do
+declare -A name
+while read -r h; do
   /srv/lab/probe.sh "$h" &
-done
-wait
+  name[$!]=$h
+done < "$1"
+fail=0
+for p in "${!name[@]}"; do
+  wait "$p"; rc=$?
+  if [ "$rc" -ne 0 ]; then
+    echo "FAIL ${name[$p]} rc=$rc"
+    fail=1
+  fi
+done
 echo "all done"
+exit $fail
```

bash /srv/lab/probe_all.sh /srv/lab/hosts.txt; echo rc=$?

# wait 만 쓰면 모두 기다리지만 누가 실패했는지는 알 수 없다. wait PID 는 그 작업의 종료 코드를 돌려준다''',
    3: '''# wait -n 은 아무 작업이나 하나 끝나면 돌아온다. 그때 실패한 것이 있으면 나머지(jobs -p)를 끊고 그 코드로 끝낸다
```edit /srv/lab/deploy_all.sh
 done
-wait
+rc=0
+for _ in "$@"; do
+  wait -n; r=$?
+  if [ "$r" -ne 0 ]; then
+    rc=$r
+    kill $(jobs -p) 2>/dev/null
+    wait
+    break
+  fi
+done
+exit $rc
```

rm -f /srv/lab/worker.log
bash /srv/lab/deploy_all.sh seoul tokyo paris; echo rc=$?
cat /srv/lab/worker.log

# kill 뒤의 wait 는 끊은 작업이 정말 끝날 때까지 기다린다. 빼면 스크립트가 끝난 뒤에도 잠깐 남아 돌 수 있다''',
    5: '''# 시작할 때 export.<PID> 폴더를 하나씩 보며, 뒤가 숫자이고 그 PID 가 살아 있지 않은(kill -0 이 실패하는) 폴더만 지운다
```edit /srv/lab/exporter.sh
+for d in /srv/lab/tmp/export.*; do
+  [ -d "$d" ] || continue
+  pid=${d##*.}
+  case $pid in ''|*[!0-9]*) continue;; esac
+  kill -0 "$pid" 2>/dev/null || rm -rf "$d"
+done
 work=/srv/lab/tmp/export.$$
```

ls /srv/lab/tmp
bash /srv/lab/exporter.sh
ls /srv/lab/tmp

# kill -0 은 신호를 보내지 않고 그 PID 가 있는지만 본다. 폴더의 나이로 지우면 오래 도는 정상 작업까지 망가뜨린다''',
    6: '''# 명령을 "$@" 로 부르면 공백이나 빈 인자도 그대로 간다. 75 가 아니면 그 코드로 바로 끝내고, 75 면 기다렸다가 다시 한다. 기다리는 시간은 두 배씩 늘리되 cap 을 넘기지 않는다
```edit /srv/lab/retry.sh
-n=0
-while [ $n -lt 5 ]; do
-  $*
-  [ $? -eq 0 ] && exit 0
+delay=${RETRY_BASE:-1}
+cap=${RETRY_MAX:-8}
+n=1
+while true; do
+  "$@"
+  rc=$?
+  [ "$rc" -eq 75 ] || exit "$rc"
+  [ "$n" -ge 5 ] && exit "$rc"
+  [ "$delay" -gt "$cap" ] && delay=$cap
+  sleep "$delay"
+  delay=$((delay*2))
   n=$((n+1))
-  sleep 1
 done
-exit 1
```

rm -f /srv/lab/flaky.count
bash /srv/lab/retry.sh /srv/lab/flaky.sh 'a b'; echo rc=$?

# 고칠 수 없는 오류(잘못된 인자, 권한 없음)를 되풀이하면 시간만 쓴다. 다시 해 볼 만한 오류를 종료 코드로 구분하는 것이 핵심이다''',
    8: '''# 결과를 같은 폴더의 임시 파일에 먼저 쓰고, 끝까지 성공했을 때만 mv 로 바꿔치기한다. pipefail 이 있어야 sort 앞의 gen.sh 가 실패한 것을 알 수 있다
```edit /srv/lab/export_report.sh
+set -o pipefail
 out=/srv/lab/pub/report.csv
-/srv/lab/gen.sh | sort > "$out"
-echo published
+tmp=$(mktemp /srv/lab/pub/.report.XXXXXX)
+trap 'rm -f "$tmp"' EXIT
+trap 'exit 143' TERM INT
+if /srv/lab/gen.sh | sort > "$tmp"; then
+  mv "$tmp" "$out"
+  echo published
+else
+  echo "export failed" >&2
+  exit 1
+fi
```

# 일부러 실패시켜 이전 보고서가 그대로인지 보고, 제대로 한 번 더 돌린다
GEN_FAIL=1 bash /srv/lab/export_report.sh; echo rc=$?
cat /srv/lab/pub/report.csv
bash /srv/lab/export_report.sh
ls -A /srv/lab/pub

# 같은 파일시스템 안의 mv 는 이름만 바꾸는 일이라 읽는 쪽은 옛 파일이나 새 파일 중 하나만 본다. EXIT 의 trap 이 어떤 경우든 임시 파일을 치운다''',
})

if __name__ == '__main__':
    preview(b)
