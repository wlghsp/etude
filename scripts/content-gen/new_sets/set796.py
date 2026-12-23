import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 796: 단원 51(명령어 한 줄씩 1: 파일·권한·프로세스)의 짝 실습. 손으로 외운 명령이 아니라 "서버가 왜 이렇게 행동하는가" 를 /proc 와 파일 상태에서 읽어 고치는 일곱 가지 수수께끼.
# 비교한 기존 세트(DB 에서 리눅스 terminal 전체 + 같은 단원 퀴즈 127~135·259~263 + 형제 파일 641~795 를 title/description/solution 으로 질의):
#  516(지운 파일을 쥔 프로세스·truncate 로 공간 되찾기), 643·650(쓰는 로그 비우기), 782(옛 실행 파일로 도는 서비스 /proc/PID/exe), 548(/proc/PID/fd 읽기·ulimit),
#  641(HUP 로 설정 다시 읽기), 680(nohup 과 SigIgn), 649·115·210(kill -0 생존 확인), 711(보조 그룹 Groups 줄 읽기·새 그룹 적용), 729(루트도 거부되는 폴더·워커 umask),
#  518(apt 잠금 오류, 오류문에 PID 가 적혀 있음), 123(flock 으로 작업 겹침 막기), 681·761(chattr 는 샘플 읽기·+A), 542·681(sudoers), 543·642(setgid·sticky·ACL), 661·733(setuid·권한 일괄),
#  733(부모 잃은 워커·이름 흉내 프로세스), 709(핸들 쌓는 하나 끄기), 652(프로세스 환경·작업 폴더 읽기), 658(구멍 난 이미지의 겉보기 크기), 708(mv 로 치운 로그).
# 이 세트의 새 점(각 과제의 "같은 도구/같은 상황" 은 위 세트에 없다):
#  1 일꾼 네 개 중 HUP 을 "처리하는" 것만 골라 보내기 — 641 은 한 프로세스에 HUP, 680 은 nohup 의 SigIgn. 여기는 SigCgt/SigIgn 비트를 풀어(기본 동작 일꾼은 HUP 에 죽는다) 가려내고 이름표(r=횟수)로 확인한다.
#  2 root 서비스를 일반 계정 감시 스크립트가 "죽었다" 고 오판 — 649·115·210 은 kill -0 이 root 로 잘 도는 경우. 여기는 EPERM 과 ESRCH 를 구분해야 하는 일반 계정 실행(runuser).
#  3 로그를 비웠더니 한 파일만 앞이 0 바이트로 채워진다 — 516·643·650 은 비우는 방법. 여기는 파일을 `>` 로 열어 둔 쪽과 `>>` 로 연 쪽을 /proc/PID/fdinfo flags 로 가려 그 서비스만 고친다(구멍 난 파일 658 은 이미지 만들기).
#  4 폴더를 지우기 전에 "그 안을 쓰는" 프로세스(작업 폴더·실행 파일·열린 파일, 이름이 비슷한 폴더는 함정)만 끝내기 — 782 는 옛 exe 로 도는 서비스를 재시작, 548 은 알려 준 PID 의 fd, 516 은 삭제된 파일.
#  5 락 파일을 쥔 프로세스를 /proc/locks 로 찾기 — 518 은 오류문이 PID 를 알려 주고 ps 로 확인, 123 은 flock 으로 감싸기. 여기는 오류문이 없고 "열기만 한" 프로세스와 다른 락 프로세스가 섞여 있다.
#  6 chroot 용 폴더에 장치 파일(null·urandom)을 제대로 만들기 — 장치 파일 만들기는 DB 의 어떤 실습에도 없다(mknod 는 681 의 capability 목록, 692 의 FIFO 판정에만 등장).
#  7 권한을 낮췄는데 root 그룹이 남은 서비스 — 711 은 그룹을 "더해서" 적용하는 순서, 여기는 낮추는 launcher 가 root 그룹을 들고 가는 것(Groups: 0)을 찾아 고친다.
# 퀴즈: chattr +a 로그에서 되는 것·안 되는 것(761 은 lsattr -d·샘플 읽기뿐), /proc/PID/status 신호 마스크 줄 이름(670 은 terminal 풀이 안에서만 사용), 권한을 낮추는 순서(711 의 order 는 그룹 추가 뒤 재시작 순서).
# 샌드박스(etude-linux): sudo·visudo·setfacl·lsof·fuser 없음, chattr +i/+a 는 CAP_LINUX_IMMUTABLE 이 없어 불가(그래서 퀴즈로), 학습자는 root. 일반 계정 실험은 runuser, 장치 파일은 mknod 가능(CAP_MKNOD).
#  선택지의 chattr 동작은 `docker run --privileged` 컨테이너의 tmpfs 에서 직접 측정했다(+a: >> 는 되고 > · cp · rm · mv · truncate 는 Operation not permitted).

CLEAN = ("cd /; pkill -f '^perl /srv/lab/' 2>/dev/null; pkill -f '^(/bin/|/usr/bin/)?sh /srv/lab/' 2>/dev/null; pkill -f '^sleep 72[0-9][0-9]$' 2>/dev/null; "
         "pkill -f '^worker' 2>/dev/null; pkill -f '^agent ' 2>/dev/null; pkill -f '^/srv/lab/' 2>/dev/null; "
         "rm -rf /srv/lab; mkdir -p /srv/lab; chmod 755 /srv/lab")

# 체크 공통 도우미: cmd=프로세스 명령줄, st=시작 시각(clock tick), sent=기준 프로세스의 시작 시각
HELP = r'''st(){ sed 's/^.*) //' /proc/$1/stat | awk '{print $20}'; }
cmd(){ tr '\0' ' ' < /proc/$1/cmdline 2>/dev/null | sed 's/ *$//'; }
sent(){ for q in /proc/[0-9]*; do [ "$(cmd ${q#/proc/})" = "$1" ] && { st ${q#/proc/}; return; }; done; }
'''

# ---------- 1 HUP 을 처리하는 일꾼만
W1 = CLEAN + r'''
cat > /srv/lab/worker.pl <<'EOF'
my $m = $ENV{M}; my $n = 0; $0 = "worker";
if ($m eq 'c') { $SIG{HUP} = sub { $n++; $0 = "worker r=$n" } }
elsif ($m eq 'i') { $SIG{HUP} = 'IGNORE' }
sleep 60 while 1;
EOF
for m in $(printf 'c\nc\ni\nd\n' | sort -R); do M=$m setsid perl /srv/lab/worker.pl </dev/null >/dev/null 2>&1 & done
sleep 1
setsid sleep 7201 </dev/null >/dev/null 2>&1 &
sleep 1
'''
W1_ALIVE = HELP + r'''S=$(sent 'sleep 7201'); [ -n "$S" ] || exit 1; n=0
for q in /proc/[0-9]*; do p=${q#/proc/}; c=$(cmd $p)
  case "$c" in worker|"worker r="*) n=$((n+1)); [ "$(st $p)" -le "$S" ] || exit 1;; esac
done
[ $n -eq 4 ]'''
W1_RELOAD = HELP + r'''n=0
for q in /proc/[0-9]*; do p=${q#/proc/}; c=$(cmd $p)
  case "$c" in worker|"worker r="*)
    m=$(awk '/^SigCgt/{print $2}' $q/status 2>/dev/null)
    case "$m" in *[13579bdfBDF]) n=$((n+1)); case "$c" in "worker r="[1-9]*) ;; *) exit 1;; esac;; esac;;
  esac
done
[ $n -ge 2 ]'''

# ---------- 2 감시 스크립트
W2 = CLEAN + r'''
userdel -r mon >/dev/null 2>&1; useradd -m -u 1234 -s /bin/sh mon
cat > /srv/lab/watch.sh <<'EOF'
#!/bin/sh
# 사용법: watch.sh PID   (그 프로세스가 살아 있으면 up, 없으면 down 을 한 줄로 출력)
if kill -0 "$1" 2>/dev/null; then echo up; else echo down; fi
EOF
chmod 755 /srv/lab/watch.sh
sleep 7202 </dev/null >/dev/null 2>&1 &
echo $! > /srv/lab/svc.pid
sleep 1
'''
W2_RUN = r'''run(){ runuser -u mon -- timeout 5 /srv/lab/watch.sh "$1" > /tmp/.w.out 2>/dev/null </dev/null; tr -d ' \n' < /tmp/.w.out; rm -f /tmp/.w.out; }
'''
W2_C1 = W2_RUN + r'''sleep 600 </dev/null >/dev/null 2>&1 & p=$!; r=$(run $p); kill $p 2>/dev/null; [ "$r" = up ]'''
W2_C2 = W2_RUN + r'''rm -f /tmp/.w.own; runuser -u mon -- sh -c 'sleep 600 </dev/null >/dev/null 2>&1 & echo $! > /tmp/.w.own'; p=$(cat /tmp/.w.own 2>/dev/null); [ -n "$p" ] || exit 1; r=$(run $p); kill $p 2>/dev/null; rm -f /tmp/.w.own; [ "$r" = up ]'''
W2_C4 = r'''[ "$(id -u mon)" = 1234 ] && [ "$(id -g mon)" -ne 0 ] && [ "$(id -u mon)" -ne 0 ] && [ "$(stat -c %a /srv/lab/watch.sh | cut -c3)" -ge 4 ]'''
W2_C3 = W2_RUN + r'''sleep 0.2 </dev/null >/dev/null 2>&1 & p=$!; wait $p; r=$(run $p); [ "$r" = down ]'''

# ---------- 3 구멍 난 로그
W3 = CLEAN + r'''
mkdir -p /srv/lab/log
cat > /srv/lab/writer.sh <<'EOF'
#!/bin/sh
while :; do echo "$(date +%s) $1 tick"; sleep 1; done
EOF
setsid sh /srv/lab/writer.sh auth  >> /srv/lab/log/auth.log  2>&1 </dev/null &
setsid sh /srv/lab/writer.sh api    > /srv/lab/log/api.log    2>&1 </dev/null &
setsid sh /srv/lab/writer.sh batch >> /srv/lab/log/batch.log 2>&1 </dev/null &
sleep 1
setsid sleep 7203 </dev/null >/dev/null 2>&1 &
sleep 2
for n in auth api batch; do : > /srv/lab/log/$n.log; done
sleep 2
'''
W3_C1 = r'''for n in auth api batch; do i=0; while [ "$(wc -l < /srv/lab/log/$n.log)" -lt 3 ] && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done; done
for n in auth api batch; do : > /srv/lab/log/$n.log; done; sleep 3
for n in auth api batch; do f=/srv/lab/log/$n.log; [ -s $f ] || exit 1; [ "$(tr -cd '\000' < $f | wc -c)" -eq 0 ] || exit 1; done'''
W3_C2 = HELP + r'''S=$(sent 'sleep 7203'); [ -n "$S" ] || exit 1
for n in auth api batch; do k=0
  for q in /proc/[0-9]*; do p=${q#/proc/}
    case "$(cmd $p)" in *"/srv/lab/writer.sh $n") ;; *) continue;; esac
    k=$((k+1)); [ "$(readlink $q/fd/1)" = /srv/lab/log/$n.log ] || exit 1
    case $n in auth|batch) [ "$(st $p)" -le "$S" ] || exit 1;; esac
  done
  [ $k -eq 1 ] || exit 1
done'''

# ---------- 4 폴더를 쓰는 프로세스
W4 = CLEAN + r'''
R=/srv/lab/releases
mkdir -p $R/r1/bin $R/r1/data $R/r10 $R/r1.bak
echo q > $R/r1/data/queue.dat; echo n > $R/r1.bak/notes.txt; echo y > $R/r10/keep.txt
cp -L /usr/bin/perl $R/r1/bin/agent
cat > /srv/lab/svc.pl <<'EOF'
my $n = shift;
if    ($n == 1) { chdir "/srv/lab/releases/r1/bin" }
elsif ($n == 2) { open(F, "<", "/srv/lab/releases/r1/data/queue.dat"); chdir "/" }
elsif ($n == 5) { chdir "/srv/lab/releases/r10" }
elsif ($n == 6) { open(F, "<", "/srv/lab/releases/r1.bak/notes.txt"); chdir "/" }
elsif ($n == 7) { chdir "/srv/lab" }
sleep 60 while 1;
EOF
for n in $(printf '1\n2\n5\n6\n7\n' | sort -R); do setsid perl /srv/lab/svc.pl $n </dev/null >/dev/null 2>&1 & done
setsid perl -e 'exec {"/srv/lab/releases/r1/bin/agent"} "agent", "-e", "sleep 60 while 1"' </dev/null >/dev/null 2>&1 &
sleep 1
'''
W4_C1 = HELP + r'''for q in /proc/[0-9]*; do c=$(cmd ${q#/proc/}); case "$c" in "perl /srv/lab/svc.pl 1"|"perl /srv/lab/svc.pl 2"|"agent -e "*) exit 1;; esac; done
for q in /proc/[0-9]*; do p=${q#/proc/}; [ "$p" = "$$" ] && continue
  for l in $q/cwd $q/exe $q/root $q/fd/*; do t=$(readlink $l 2>/dev/null)
    case "$t" in /srv/lab/releases/r1|/srv/lab/releases/r1/*|"/srv/lab/releases/r1 "*) exit 1;; esac
  done
done
exit 0'''
W4_C2 = HELP + r'''for n in 5 6 7; do k=0
  for q in /proc/[0-9]*; do [ "$(cmd ${q#/proc/})" = "perl /srv/lab/svc.pl $n" ] && k=$((k+1)); done
  [ $k -eq 1 ] || exit 1
done
[ -f /srv/lab/releases/r10/keep.txt ] && [ -f /srv/lab/releases/r1.bak/notes.txt ]'''
W4_C3 = r'''[ ! -e /srv/lab/releases/r1 ]'''

# ---------- 5 락을 쥔 프로세스
W5 = CLEAN + r'''
mkdir -p /srv/lab/run
: > /srv/lab/run/deploy.lock; : > /srv/lab/run/cache.lock
cat > /srv/lab/job.pl <<'EOF'
use Fcntl qw(:flock);
my $f = shift; my $m = $ENV{R};
open(my $fh, $m eq 'r' ? '<' : '>>', $f) or die;
flock($fh, LOCK_EX) if $m eq 'l' or $m eq 'o';
sleep 60 while 1;
EOF
for x in l:deploy r:deploy r:deploy o:cache; do echo $x; done | sort -R | while read x; do
  R=${x%%:*} setsid perl /srv/lab/job.pl /srv/lab/run/${x##*:}.lock </dev/null >/dev/null 2>&1 &
done
sleep 1
'''
W5_C1 = HELP + r'''[ -f /srv/lab/run/deploy.lock ] || exit 1
for q in /proc/[0-9]*; do p=${q#/proc/}
  [ "$(cmd $p)" = "perl /srv/lab/job.pl /srv/lab/run/deploy.lock" ] || continue
  awk -v pid=$p '$5==pid { f=1 } END { exit f }' /proc/locks || exit 1
done
flock -n /srv/lab/run/deploy.lock true'''
W5_C2 = HELP + r'''cnt(){ k=0; for q in /proc/[0-9]*; do [ "$(cmd ${q#/proc/})" = "perl /srv/lab/job.pl /srv/lab/run/$1.lock" ] && k=$((k+1)); done; echo $k; }
[ "$(cnt deploy)" -ge 2 ] && [ "$(cnt cache)" -ge 1 ]'''

# ---------- 6 chroot 장치 파일
W6 = CLEAN + r'''
mkdir -p /srv/lab/jail/dev /srv/lab/jail/tmp
printf 'oops\n' > /srv/lab/jail/dev/null
chmod 644 /srv/lab/jail/dev/null
'''
W6_C1 = r'''[ "$(stat -c '%F %t:%T' /srv/lab/jail/dev/null 2>/dev/null)" = 'character special file 1:3' ] && [ ! -h /srv/lab/jail/dev/null ]'''
W6_C2 = r'''[ "$(stat -c '%F %t:%T' /srv/lab/jail/dev/urandom 2>/dev/null)" = 'character special file 1:9' ] && [ ! -h /srv/lab/jail/dev/urandom ] && [ "$(head -c 8 /srv/lab/jail/dev/urandom | wc -c)" -eq 8 ]'''
W6_C3 = r'''[ "$(stat -c %a /srv/lab/jail/dev/null 2>/dev/null)" = 666 ] && [ "$(stat -c %a /srv/lab/jail/dev/urandom 2>/dev/null)" = 666 ]'''

# ---------- 7 권한을 낮춘 서비스에 남은 그룹
W7 = CLEAN + r'''
id svc >/dev/null 2>&1 || useradd -r -M -s /usr/sbin/nologin svc
mkdir -p /srv/lab/svc; chown svc:svc /srv/lab/svc
echo 'top secret' > /srv/lab/vault.txt; chown root:root /srv/lab/vault.txt; chmod 640 /srv/lab/vault.txt
cat > /srv/lab/svc.pl <<'EOF'
while (1) { if (open(my $h, '>', '/srv/lab/svc/hb')) { print $h time, "\n"; close $h } sleep 1 }
EOF
cat > /srv/lab/launch.sh <<'EOF'
#!/bin/sh
# svc 계정으로 권한을 낮춰 서비스를 띄운다
setpriv --reuid=svc --regid=svc --keep-groups perl /srv/lab/svc.pl </dev/null >/dev/null 2>&1 &
echo $! > /srv/lab/svc.pid
EOF
chmod 755 /srv/lab/launch.sh
sh /srv/lab/launch.sh
sleep 1
'''
RELAUNCH = HELP + r'''for q in /proc/[0-9]*; do case "$(cmd ${q#/proc/})" in "perl /srv/lab/svc.pl"*) kill ${q#/proc/} 2>/dev/null;; esac; done
sleep 0.3; rm -f /srv/lab/svc/hb
timeout 8 sh /srv/lab/launch.sh </dev/null >/dev/null 2>&1
i=0; while [ ! -s /srv/lab/svc/hb ] && [ $i -lt 40 ]; do sleep 0.1; i=$((i+1)); done
cur(){ for q in /proc/[0-9]*; do case "$(cmd ${q#/proc/})" in "perl /srv/lab/svc.pl"*) echo $q;; esac; done; }
'''
W7_C1 = RELAUNCH + r'''[ -s /srv/lab/svc/hb ] && [ "$(stat -c %U /srv/lab/svc/hb)" = svc ] && [ "$(cur | wc -l)" -eq 1 ]'''
W7_C2 = RELAUNCH + r'''q=$(cur | head -n 1); [ -n "$q" ] || exit 1; u=$(id -u svc); g=$(id -g svc)
awk -v u=$u '/^Uid:/ { ok = ($2==u && $3==u && $4==u && $5==u) } END { exit !ok }' $q/status && awk -v g=$g '/^Gid:/ { ok = ($2==g && $3==g && $4==g && $5==g) } END { exit !ok }' $q/status'''
W7_C3 = RELAUNCH + r'''q=$(cur | head -n 1); [ -n "$q" ] || exit 1
awk '/^Groups:/ { f = 1; for (i = 2; i <= NF; i++) if ($i == 0) bad = 1 } END { exit (!f || bad) }' $q/status'''

b = SetBuilder(796, '서버가 왜 이렇게 행동하는지 읽기: HUP 을 처리하는 일꾼, 감시 스크립트의 오판, 구멍 난 로그, 폴더를 쓰는 프로세스, 락을 쥔 프로세스, 장치 파일, 남은 그룹',
               '파일·권한·프로세스 명령을 한 줄씩 읽어 본 다음, 실제 서버에서 겪는 "이상한 행동" 일곱 가지를 /proc 와 파일 상태에서 원인을 읽고 가장 작은 변경으로 고쳐 봅니다. HUP 신호에 죽는 일꾼과 설정을 다시 읽는 일꾼을 가려내고, 일반 계정으로 도는 감시 스크립트의 오판을 고치고, 로그를 비운 뒤 앞이 0 바이트로 채워진 파일의 원인을 찾고, 폴더를 지우기 전에 그 안을 쓰는 프로세스만 끝내고, 락 파일을 쥔 프로세스를 찾고, chroot 용 장치 파일을 만들고, 권한을 낮췄는데 root 그룹이 남은 서비스를 고칩니다.',
               'linux', '리눅스', 51, 90, '🔎',
               [{"title": "proc(5) — /proc/PID/status, fdinfo, locks", "url": "https://man7.org/linux/man-pages/man5/proc.5.html"},
                {"title": "kill(2) — EPERM 과 ESRCH", "url": "https://man7.org/linux/man-pages/man2/kill.2.html"},
                {"title": "mknod(1)", "url": "https://man7.org/linux/man-pages/man1/mknod.1.html"},
                {"title": "setpriv(1)", "url": "https://man7.org/linux/man-pages/man1/setpriv.1.html"},
                {"title": "chattr(1)", "url": "https://man7.org/linux/man-pages/man1/chattr.1.html"}], 796)

# 1
b.nt('HUP 을 보내도 되는 일꾼은 어느 것인가',
     '`worker` 라는 이름으로 일꾼 프로세스 네 개가 돌고 있습니다. 모두 같은 프로그램이지만 HUP(설정 다시 읽기) 신호를 다루는 방식이 서로 다릅니다. 설정을 다시 읽도록 만들어진 일꾼은 HUP 을 받으면 이름 뒤에 `r=횟수` 가 붙고, 어떤 일꾼은 HUP 을 무시하고, 어떤 일꾼은 아무 대비가 없어 HUP 을 받으면 그대로 종료됩니다.\n\n참고: 프로세스의 신호 처리 상태는 `/proc/PID/status` 의 `Sig` 로 시작하는 줄들에 16진수 비트 마스크로 적혀 있고, n 번 신호는 오른쪽에서 n 번째 비트입니다.\n\n**한 개도 종료시키지 말고**, HUP 을 받아 설정을 다시 읽을 수 있는 일꾼이 모두 다시 읽게 하세요.',
     '모든 프로세스에 신호를 뿌리기 전에, 각 프로세스가 어떤 신호를 직접 처리하고 어떤 신호를 무시하는지부터 `/proc/PID/` 아래에서 확인하세요. 신호 번호 하나는 비트 마스크의 한 칸입니다(HUP 은 1번).',
     "for p in /proc/[0-9]*; do\n  c=$(tr '\\0' ' ' < $p/cmdline | sed 's/ *$//'); case \"$c\" in worker|\"worker r=\"*) ;; *) continue;; esac\n  m=$(awk '/^SigCgt/{print $2}' $p/status)\n  grep -E 'SigIgn|SigCgt' $p/status\n  case \"$m\" in *[13579bdfBDF]) kill -HUP ${p#/proc/};; esac\ndone\n\n# SigCgt 는 프로세스가 직접 처리하겠다고 등록한 신호의 16진수 비트 마스크다. 1번 신호(HUP)는 맨 아래 비트라 마지막 자리가 홀수면 켜져 있다.\n# SigIgn 에 켜져 있으면 무시, 어느 쪽에도 없으면 기본 동작(HUP 의 기본 동작은 종료)이다. SigIgn 에 HUP 이 아닌 다른 비트(INT·QUIT 등)가 켜져 있어도 HUP 과는 무관하다(기본 동작 일꾼도 마지막 자리가 짝수인 값을 갖는다)",
     W1, [chk('일꾼 네 개가 처음 시작한 그대로 모두 살아 있다', W1_ALIVE),
          chk('설정을 다시 읽도록 만들어진 일꾼은 모두 다시 읽었다', W1_RELOAD)])
# 2
b.nt('서비스는 멀쩡한데 감시 스크립트가 죽었다고 알린다',
     '`/srv/lab/watch.sh PID` 는 그 프로세스가 살아 있으면 `up`, 없으면 `down` 을 출력하는 감시 스크립트입니다. root 로 돌려 보면 잘 되는데, 감시용 일반 계정 `mon` 으로 돌리면 root 서비스(PID 는 `/srv/lab/svc.pid`)가 멀쩡히 돌고 있는데도 `down` 이라고 하는 바람에 알림이 계속 옵니다.\n\n`mon` 계정으로 실행해도 **살아 있는 프로세스는 누구 소유든 `up`**, **이미 끝난 프로세스는 `down`** 이 나오도록 스크립트를 고치세요. (스크립트는 `mon` 이 실행할 수 있어야 하고, 계정이나 권한 설정은 바꾸지 마세요.)',
     '`mon` 계정으로 직접 실행해 보세요(`runuser -u 계정 -- 명령`). 살아 있는데도 실패한다면, 그 명령이 "없다" 와 "권한이 없다" 를 어떻게 다르게 알려 주는지 살펴보세요.',
     "runuser -u mon -- /srv/lab/watch.sh $(cat /srv/lab/svc.pid)   # down (오판)\ncat > /srv/lab/watch.sh <<'EOF'\n#!/bin/sh\nif [ -d \"/proc/$1\" ]; then echo up; else echo down; fi\nEOF\nrunuser -u mon -- /srv/lab/watch.sh $(cat /srv/lab/svc.pid)   # up\n\n# kill -0 은 신호는 보내지 않고 \"보낼 수 있는가\" 만 확인한다. 없는 프로세스(ESRCH)도, 남의 프로세스라 보낼 권한이 없는 경우(EPERM, Operation not permitted)도 똑같이 실패로 끝난다. 일반 계정이 root 프로세스를 감시하면 EPERM 을 \"죽음\" 으로 읽게 된다.\n# /proc/PID 가 있는지 보면 소유자와 상관없이 존재 여부만 알 수 있다(ps -p PID 도 같다)",
     W2, [chk('감시 계정으로 돌려도 root 가 띄운 살아 있는 프로세스는 up 이다', W2_C1),
          chk('감시 계정이 띄운 살아 있는 프로세스도 up 이다', W2_C2),
          chk('이미 끝난 프로세스는 down 이다', W2_C3),
          chk('감시 계정의 번호는 처음 그대로이다', W2_C4)])
# 3
b.nt('로그를 비웠더니 한 파일만 앞이 0 바이트로 채워졌다',
     '서비스 세 개(`auth`, `api`, `batch`)가 `/srv/lab/log/` 의 같은 이름 `.log` 파일에 한 줄씩 기록합니다. 서비스는 `sh /srv/lab/writer.sh 이름` 모양으로 돌고 출력을 해당 로그로 보냅니다. 어제 로그 정리 작업이 세 파일을 모두 `: > 파일` 로 비웠는데, 그 뒤로 **한 파일만** `ls -l` 의 크기와 실제 내용이 어긋나고(`cat -v` 로 보면 `^@` 가 줄줄이 나옵니다) 앞부분이 0 바이트로 채워졌습니다.\n\n참고: `/proc/PID/fdinfo/번호` 의 `flags` 는 8진수이고, 그중 `02000` 이 "항상 파일 끝에 쓰기(O_APPEND)" 를 뜻합니다.\n\n원인이 되는 서비스를 찾아, **로그가 다시 비워져도 구멍이 생기지 않도록** 고치세요. 그 서비스는 계속 같은 로그에 기록해야 하고, 문제가 없는 두 서비스는 **재시작하지 마세요**.',
     '파일을 연 방식은 `/proc/PID/fdinfo/번호` 의 `flags` 줄에 남습니다. 쉘에서 출력을 파일로 보내는 두 가지 기호가 파일을 여는 방식이 어떻게 다른지 생각해 보세요.',
     "for p in /proc/[0-9]*; do c=$(tr '\\0' ' ' < $p/cmdline | sed 's/ *$//'); case \"$c\" in \"sh /srv/lab/writer.sh \"*) echo \"$c\" $(readlink $p/fd/1) $(grep flags $p/fdinfo/1);; esac; done\n# api 만 flags 의 02000(O_APPEND)이 없다\nfor p in /proc/[0-9]*; do c=$(tr '\\0' ' ' < $p/cmdline | sed 's/ *$//'); [ \"$c\" = 'sh /srv/lab/writer.sh api' ] && kill ${p#/proc/}; done\nsetsid sh /srv/lab/writer.sh api >> /srv/lab/log/api.log 2>&1 </dev/null &\n\n# > 로 연 파일은 쓰기 위치(offset)를 기억한다. 누가 파일을 비워도 서비스는 옛 위치에 이어 써서, 앞쪽이 0 바이트로 채워진 구멍 파일이 된다. >> 는 O_APPEND 로 열어 매번 파일 끝에 쓰므로 비워져도 처음부터 다시 쌓인다",
     W3, [chk('세 로그를 다시 비워도 구멍 없이 계속 기록된다', W3_C1),
          chk('서비스는 이름마다 하나씩 로그에 쓰고, 문제없던 둘은 그대로다', W3_C2)])
# 4
b.nt('옛 릴리스 폴더를 지우려는데 쓰고 있는 프로세스가 있다',
     '`/srv/lab/releases/r1` 은 옛 릴리스라 지우려고 합니다. 이 서버에는 `lsof` 도 `fuser` 도 없습니다. 이 폴더 **안**을 쓰고 있는 프로세스를 모두 끝내고 폴더를 지우세요. (작업 중인 터미널이 그 폴더 안에 있으면 그 터미널도 폴더를 쥐고 있는 것입니다.) 폴더를 다른 곳으로 옮겨 치우는 것은 해결이 아닙니다. 이름이 비슷한 다른 폴더나 다른 곳을 쓰는 프로세스는 **계속 돌아야 합니다**.',
     '프로세스가 어떤 폴더를 "쓴다" 는 것은 한 가지 모양이 아닙니다. `/proc/PID/` 아래의 링크들이 각각 무엇을 가리키는지 살펴보세요. 경로를 문자열로 비교할 때 앞부분만 같은 이웃 폴더에 속지 않게 조심하세요.',
     "for p in /proc/[0-9]*; do pid=${p#/proc/}; hit=0\n  for l in $p/cwd $p/exe $p/fd/*; do t=$(readlink $l 2>/dev/null)\n    case \"$t\" in /srv/lab/releases/r1|/srv/lab/releases/r1/*|\"/srv/lab/releases/r1 \"*) hit=1;; esac\n  done\n  [ $hit = 1 ] && { echo \"종료: $pid $(tr '\\0' ' ' < $p/cmdline)\"; kill $pid; }\ndone\nsleep 1; rm -rf /srv/lab/releases/r1\n\n# 작업 폴더(cwd)·실행 파일(exe)·열린 파일(fd) 셋 모두 폴더를 붙잡는다. 끝에 / 를 붙여 비교해야 r10 이나 r1.bak 을 건드리지 않는다. 지운 뒤에도 쥐고 있으면 링크 끝에 (deleted) 가 붙는다",
     W4, [chk('옛 릴리스 폴더 안을 쓰는 프로세스가 하나도 남지 않았다', W4_C1),
          chk('이름이 비슷한 폴더 등 다른 곳을 쓰는 프로세스는 계속 돈다', W4_C2),
          chk('옛 릴리스 폴더가 지워졌다', W4_C3)])
# 5
b.nt('배포 스크립트가 락을 못 잡는다: 락 파일을 연 프로세스가 여럿이다',
     '배포 스크립트가 `flock -n /srv/lab/run/deploy.lock ...` 에서 계속 "이미 실행 중" 으로 물러납니다. 오류 메시지는 누가 쥐고 있는지 알려 주지 않고, 그 락 파일을 열어 둔 프로세스는 여럿입니다(`/srv/lab/job.pl` 이 파일 이름을 인자로 받아 돕니다). 다른 락 파일(`cache.lock`)을 쓰는 프로세스도 있습니다.\n\n**락을 실제로 쥔 프로세스만** 끝내 `deploy.lock` 이 풀리게 하세요. 락 파일을 지우거나, 파일을 열고만 있는 프로세스나 `cache.lock` 의 프로세스를 끝내면 안 됩니다.',
     '`/proc` 아래에 지금 걸려 있는 파일 잠금을 모아 보여 주는 파일이 있습니다. 한 줄은 잠금의 종류, 쥔 프로세스 번호, 그리고 파일을 가리키는 번호(장치:inode)를 보여 줍니다. 락 파일의 inode 는 `stat` 으로 알 수 있습니다. 한 줄의 순서는 `번호: 종류 ADVISORY 읽기/쓰기 PID 장치:장치:inode 범위...` 입니다.',
     "stat -c %i /srv/lab/run/deploy.lock\ncat /proc/locks\nfor p in /proc/[0-9]*; do pid=${p#/proc/}; for l in $p/fd/*; do\n  [ \"$(readlink $l 2>/dev/null)\" = /srv/lab/run/deploy.lock ] || continue\n  ino=$(stat -L -c %i $l)\n  awk -v pid=$pid -v ino=$ino '$5==pid { n=split($6,a,\":\"); if (a[n]==ino) f=1 } END { exit !f }' /proc/locks && kill $pid\ndone; done\n\n# /proc/locks 의 한 줄은 \"FLOCK ADVISORY WRITE 쥔PID 장치:inode ...\" 모양이다. 락 파일의 inode 와 같은 줄의 PID 가 실제로 락을 쥔 프로세스다. 파일을 열기만 한 프로세스는 이 목록에 나오지 않는다",
     W5, [chk('락 파일은 남아 있고 그 락을 쥔 프로세스는 더는 없다', W5_C1),
          chk('파일을 열고만 있던 프로세스와 다른 락 파일의 프로세스는 계속 돈다', W5_C2)])
# 6
b.nt('chroot 안에서 /dev/null 에 쓰면 파일이 커지고 /dev/urandom 은 없다고 한다',
     '`/srv/lab/jail` 은 서비스를 가둬 돌리려고 만든 작은 루트 폴더(chroot 용)입니다. 안의 서비스가 `/dev/urandom` 이 없다며 시작하지 못하고, 로그를 `/dev/null` 로 버리는데도 `jail/dev/null` 이 일반 파일이라 내용이 쌓입니다.\n\n`/srv/lab/jail/dev/` 안에 이 서버의 `/dev/null`, `/dev/urandom` 과 **같은 종류·같은 번호**의 `null`, `urandom` 을 만들고, 두 파일 모두 **아무나 읽고 쓸 수 있게** 하세요. 이 서버의 진짜 `/dev` 는 건드리지 말고, 심볼릭 링크로 대신하지 마세요(chroot 안에서는 바깥 경로가 보이지 않습니다).',
     '`ls -l /dev/null` 에서 크기가 있어야 할 자리에 쉼표로 구분된 숫자 두 개가 보입니다. 그 숫자의 뜻과, 장치 파일을 직접 만드는 방법을 찾아보세요. 이미 일반 파일이 있는 자리에는 바로 만들 수 없습니다.',
     "ls -l /dev/null /dev/urandom\nrm -f /srv/lab/jail/dev/null /srv/lab/jail/dev/urandom\nmknod -m 666 /srv/lab/jail/dev/null c 1 3\nmknod -m 666 /srv/lab/jail/dev/urandom c 1 9\nls -l /srv/lab/jail/dev\n\n# 장치 파일은 내용이 아니라 (주 번호, 부 번호) 로 커널 드라이버를 가리킨다: null 은 1,3 / urandom 은 1,9. c 는 글자 단위 장치. cp -a /dev/null /dev/urandom /srv/lab/jail/dev/ 도 장치 파일 그대로 복사한다(cp 에 -a 가 없으면 일반 파일이 된다)",
     W6, [chk('jail/dev/null 이 /dev/null 과 같은 종류·번호이다', W6_C1),
          chk('jail/dev/urandom 이 /dev/urandom 과 같은 종류·번호이고 난수가 나온다', W6_C2),
          chk('두 파일 모두 아무나 읽고 쓸 수 있다', W6_C3)])
# 7
b.nt('낮춘 권한인데 서비스가 root 그룹의 파일을 읽을 수 있다',
     '서비스는 `/srv/lab/launch.sh` 로 띄우고, 이 스크립트가 `svc` 계정으로 권한을 낮춰 `perl /srv/lab/svc.pl` 을 실행합니다. `ps` 로 보면 `svc` 소유로 잘 돌고 있습니다. 그런데 보안 점검에서 "이 서비스가 root 그룹 소유의 640 파일(`/srv/lab/vault.txt`)을 읽을 수 있다" 는 지적이 나왔습니다.\n\n원인을 찾아 `launch.sh` 를 고치고 서비스를 새로 띄우세요. 서비스는 계속 `svc` 계정으로 돌고 하트비트(`/srv/lab/svc/hb`)를 남겨야 합니다.',
     '`ps` 의 사용자 칸은 프로세스가 가진 신분의 일부만 보여 줍니다. 돌고 있는 프로세스의 `/proc/PID/status` 에서 신분과 관련된 줄을 모두 읽어 보세요. 권한을 낮추는 명령의 도움말에서 그룹을 다루는 옵션들의 차이도 확인하세요.',
     "grep -E '^(Uid|Gid|Groups)' /proc/$(cat /srv/lab/svc.pid)/status    # Groups: 0 이 남아 있다\nkill $(cat /srv/lab/svc.pid)\ncat > /srv/lab/launch.sh <<'EOF'\n#!/bin/sh\nsetpriv --reuid=svc --regid=svc --init-groups perl /srv/lab/svc.pl </dev/null >/dev/null 2>&1 &\necho $! > /srv/lab/svc.pid\nEOF\nsh /srv/lab/launch.sh; sleep 1\ngrep -E '^(Uid|Gid|Groups)' /proc/$(cat /srv/lab/svc.pid)/status\n\n# uid·gid 만 바꾸고 보조 그룹을 \"유지(--keep-groups)\" 하면 root 의 그룹 0 이 그대로 따라온다. --init-groups 는 svc 의 그룹으로 다시 채우고, --clear-groups 는 비운다. runuser -u svc -- 명령 도 같은 결과다",
     W7, [chk('launch.sh 로 띄운 서비스가 svc 소유의 하트비트를 남긴다', W7_C1),
          chk('서비스의 사용자·기본 그룹이 모두 svc 이다', W7_C2),
          chk('서비스가 들고 있는 보조 그룹에 root 그룹이 없다', W7_C3)])
# 8
b.choice('로그 파일 속성이 -----a---- 일 때', '`lsattr /var/log/audit-app.log` 가 `-----a---------------- /var/log/audit-app.log` 라고 나옵니다. 파일은 root 소유이고 root 로 작업한다면 이 파일에서 되는 일은 무엇일까요?',
         '`lsattr` 의 소문자 `a` 는 어떤 쓰기 방식만 허용하는 속성인지 생각해 보세요. root 라도 속성 앞에서는 같은 규칙입니다.',
         ['`>>` 로 이어 쓰기는 되지만 비우기·삭제·이름 변경은 실패한다', '읽기만 되고, 이어 쓰기를 포함한 모든 쓰기가 실패한다', '이어 쓰기·덮어쓰기·비우기는 되지만 삭제·이름 변경은 실패한다', '`>>` 와 `>` 모두 되지만 chmod·chown 은 실패한다'], 0,
         'a(append only) 속성이 붙은 파일은 파일 끝에 덧붙이는 쓰기만 허용됩니다. 같은 파일시스템에서 측정하면 `>>` 는 성공하고, `>`(덮어쓰기)·`cp /dev/null`·`truncate -s 0`·`rm`·`mv` 는 모두 Operation not permitted 로 실패했습니다. 감사 로그가 지워지거나 잘리지 않게 하려는 속성이라서, 로그 회전도 이 속성을 `chattr -a` 로 먼저 풀어야 합니다. 모두 막히는 쪽은 i(immutable) 속성이어서 이어 쓰기와 chmod 까지 실패합니다.')
# 9
b.fill('신호 마스크 줄', '프로세스 하나가 **직접 처리하도록 등록해 둔 신호**(핸들러가 있는 신호)의 비트 마스크는 `/proc/PID/status` 의 어느 줄에 적혀 있을까요? 빈칸을 채우세요.', '같은 파일에 "무시하는 신호", "막아 둔 신호", "받았지만 아직 처리 전인 신호" 줄도 따로 있습니다.',
       'grep {0} /proc/1234/status', ['SigCgt', 'SigIgn', 'SigBlk', 'SigPnd', 'ShdPnd'], [0],
       'SigCgt(caught)는 핸들러를 등록해 직접 처리하는 신호, SigIgn 은 무시하는 신호, SigBlk 는 지금 막아 둔(blocked) 신호, SigPnd·ShdPnd 는 막혀서 아직 전달되지 않고 대기 중인 신호(스레드·프로세스 단위)입니다. 같은 파일을 직접 열어 확인한 이름입니다.')
# 10
b.order('서비스 권한을 낮춰 띄우는 순서', '서비스를 root 로 준비한 뒤 `svc` 계정의 권한으로 낮춰 띄우려고 합니다. **root 의 권한이 필요한 준비를 모두 끝낸 다음에** 권한 낮추기를 시작하고, 서비스가 뜬 뒤에는 결과를 확인합니다. 사용자(uid)는 그룹 쪽을 모두 바꾼 뒤 마지막에 바꾸세요.', '한 번 낮춘 권한은 되돌릴 수 없다는 점을 생각해 보세요.',
        ['보조 그룹과 기본 그룹(gid)을 `svc` 의 것으로 바꾼다', '실행 중인 서비스의 `/proc/PID/status` 에서 Uid·Gid·Groups 가 모두 `svc` 의 것인지 확인한다', '사용자(uid)를 `svc` 로 바꾸고 서비스 프로그램을 실행한다', 'root 로 서비스가 쓸 폴더를 만들고 소유자를 `svc` 로 바꾼다'], [3, 0, 2, 1],
        '폴더 만들기와 chown 은 root 권한이 필요하므로 권한을 낮추기 전에 끝내야 합니다. 그룹(보조 그룹·gid)을 바꾸는 일도 root 일 때만 할 수 있으므로 uid 를 바꾸기 전에 해야 합니다. uid 를 먼저 바꾸면 그룹을 바꿀 권한이 사라져 root 의 그룹(0)이 남습니다. 앞의 7번 실습이 바로 그 사례입니다. 마지막으로 /proc 에서 결과를 확인합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# 일꾼 네 개의 PID 를 본다
ps -eo pid,args | grep '[w]orker'

''' + EX + '''# 일꾼마다 직접 처리하는 신호(SigCgt)와 무시하는 신호(SigIgn)를 본다. 네 PID 를 모두 넣는다
grep -E 'SigIgn|SigCgt' /proc/41/status /proc/42/status /proc/43/status /proc/44/status

# HUP 은 1번 신호라 맨 오른쪽 비트다. SigCgt 의 마지막 글자가 홀수(1 3 5 7 9 b d f)인 PID 에만 보낸다
kill -HUP 42 44
ps -eo pid,args | grep '[w]orker'

# SigIgn 에 켜져 있으면 무시하고, 어느 쪽에도 없으면 기본 동작인데 HUP 의 기본 동작은 종료다. 그래서 처리하도록 만들어지지 않은 프로세스에 HUP 을 보내면 죽는다''',
    5: '''# 락 파일의 inode 번호를 본다
stat -c %i /srv/lab/run/deploy.lock

# 지금 걸려 있는 락을 본다. 다섯째 칸이 쥔 PID, 여섯째 칸이 장치:inode 다
cat /proc/locks

''' + EX + '''# 여섯째 칸이 위의 inode 로 끝나는 줄의 PID 만 끝낸다
kill 57
cat /proc/locks

# 파일을 열기만 한 프로세스는 이 목록에 나오지 않는다. lslocks 명령이 같은 내용을 이름과 함께 보여 준다''',
    7: '''# Groups 줄에 0(root)이 남아 있는지 본다
grep -E '^(Uid|Gid|Groups)' /proc/$(cat /srv/lab/svc.pid)/status

# --keep-groups 는 띄운 쪽(root)의 보조 그룹을 그대로 물려준다. svc 계정의 그룹으로 새로 정하는 --init-groups 로 바꾼다
```edit /srv/lab/launch.sh
-setpriv --reuid=svc --regid=svc --keep-groups perl /srv/lab/svc.pl </dev/null >/dev/null 2>&1 &
+setpriv --reuid=svc --regid=svc --init-groups perl /srv/lab/svc.pl </dev/null >/dev/null 2>&1 &
 echo $! > /srv/lab/svc.pid
```

# 옛 프로세스를 끄고 다시 띄워 확인한다
kill $(cat /srv/lab/svc.pid)
sh /srv/lab/launch.sh
grep -E '^(Uid|Gid|Groups)' /proc/$(cat /srv/lab/svc.pid)/status

# 권한은 UID, GID, 보조 그룹 셋으로 정해진다. UID 만 바꾸면 그룹으로 열린 파일은 계속 읽을 수 있다''',
})

if __name__ == '__main__':
    preview(b)
