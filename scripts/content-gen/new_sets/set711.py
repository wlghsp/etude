import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 711: 단원 59(권한·진단·커널 설정 읽기)의 두 번째 짝 실습. 681 이 다루지 않은 진단 각도를 직접 해 본다.
# 비교한 기존 세트(리눅스 terminal 전체 + 형제 세트 641~707): 10·16·65·75·124·515·517·681(Permission denied 4종·namei 로 막힌 구간·limits.d·chage·baseline 비교·
#   프로세스 capability·prlimit·pwck·sudoers.d 읽기), 432·550(sysctl 키 읽기·sysctl.d 영구 파일·--system 순서 퀴즈), 543(ACL·setgid·sticky), 548(/proc/PID/fd·ulimit -n),
#   652(setuid 파일 점검), 658·661(아무나 쓰는 파일·권한 문자열), 678(ls -l 칸 읽기·프로세스 정리), 688(kill 정확히 하나), 690(oom 점수·nice), 516(df/lsof 로 공간 되찾기).
# 새 각도: 1) 755 인데 Permission denied → 모드가 아니라 마운트 옵션(noexec, /dev/shm) 읽기, 2) usermod -aG 해도 떠 있는 프로세스는 옛 그룹 목록 → /proc/PID/status Groups 로 읽고 재시작,
#   3) 실제 sysctl --system 적용 순서(디렉터리 우선순위 + 같은 이름 가림 + /dev/null 마스크 + 이름순)로 키마다 최종 승자 파일 가리기(432 는 개념 퀴즈, 550 은 파일 쓰기),
#   4) /proc/PID/io 의 wchar 로 가장 많이 쓰는 프로세스 종료(516 은 df/lsof, 652 는 CPU·메모리, 690 은 우선순위), 5) runuser + test -w 로 "누가 쓸 수 있나" 감사 스크립트(661 은 문자열 읽기),
#   6) 실제 UID 와 유효 UID 가 다른 프로세스 찾기(652 는 파일의 setuid 비트), 7) 파일 capability(getcap -r)로 권한 상승 가능한 실행 파일만 되돌리기(681 은 프로세스 capability 읽기),
#   8) ss 의 Send-Q 로 listen 백로그가 somaxconn 에 눌린 서비스 찾기(커널 한도가 앱 설정을 덮는 것).
# 샌드박스 한계: sudo/visudo/strace/tcpdump/getfacl 없음, /proc/sys 는 읽기 전용(sysctl -w 불가), chattr 불가. noexec 는 도커 기본 /dev/shm 에서 확인. 루트는 DAC_OVERRIDE 가 있어 권한 실험은 runuser 로 한다.
# 학습자는 root (etude-linux, Ubuntu 22.04). 체크는 결과를 파일로 받고 상태를 되돌린다.

SYSF = '50-tuning.conf 60-ops.conf 70-fast.conf 90-local.conf 95-vendor.conf'
CLEAN = ("for f in /srv/lab/*.pid /srv/lab/run/*.pid; do [ -f $f ] && kill -9 $(cat $f) 2>/dev/null; done\n"
         "pkill -9 -f '^perl /srv/lab/' 2>/dev/null; pkill -9 -f '^sleep 31[0-9][0-9]$' 2>/dev/null; pkill -9 -f '^sh /srv/lab/' 2>/dev/null; sleep 0.3\n"
         "for u in kim alice bob carol; do userdel -r $u >/dev/null 2>&1; done; for g in deploy dev ops; do groupdel $g >/dev/null 2>&1; done\n"
         "rm -rf /srv/lab /var/lib/.lab /dev/shm/lab-job /tmp/why.txt /tmp/winners.txt /tmp/mixed.txt /tmp/clamped.txt /tmp/.lab-* /tmp/order.txt /opt/tools\n"
         "rm -f /usr/local/bin/jobrun /usr/local/bin/logtail2 /usr/local/bin/dbtool /usr/local/bin/netwatch\n"
         "for d in /etc/sysctl.d /run/sysctl.d /usr/lib/sysctl.d; do for f in " + SYSF + "; do rm -f $d/$f; done; done\n"
         "sed -i '/^# lab-begin/,/^# lab-end/d' /etc/sysctl.conf\n"
         "mkdir -p /srv/lab/run /var/lib/.lab\n")

ALIVE = 'alive() { [ -d /proc/$1 ] && ! grep -q "^State:.*[ZT]" /proc/$1/status; }; '

# ---------- 1 noexec
SET1 = CLEAN + r'''mkdir -p /srv/lab/bin
T=$(date +%s%N)
mkdir /dev/shm/lab-job
printf '#!/bin/sh\necho "nightly-report-%s"\n' $T > /dev/shm/lab-job/report.sh
chmod 755 /dev/shm/lab-job/report.sh
cp -p /dev/shm/lab-job/report.sh /var/lib/.lab/report.sh
echo $T > /var/lib/.lab/token
'''
# ---------- 2 stale groups
SET2 = CLEAN + r'''groupadd deploy; useradd -m kim
mkdir -p /srv/lab/data; echo release-notes-1 > /srv/lab/data/release.txt
chown root:deploy /srv/lab/data/release.txt; chmod 640 /srv/lab/data/release.txt
chown kim /srv/lab/run
cat > /srv/lab/reader.sh <<'EOF'
#!/bin/sh
echo $$ > /srv/lab/run/reader.pid
while true; do
  r=OK; cat /srv/lab/data/release.txt >/dev/null 2>&1 || r=DENIED
  echo $r >> /srv/lab/run/reader.log
  sleep 1
done
EOF
setsid runuser -u kim -- sh /srv/lab/reader.sh </dev/null >/dev/null 2>&1 &
sleep 1
usermod -aG deploy kim
sleep 1.5
'''
# ---------- 3 sysctl.d winners
SET3 = CLEAN + r'''mkdir -p /run/sysctl.d
T=$(date +%s); v=$((T%2))
printf 'vm.swappiness = 10\nvm.vfs_cache_pressure = 50\n' > /usr/lib/sysctl.d/50-tuning.conf
printf '# 운영 조정\nvm.swappiness = 30\n' > /etc/sysctl.d/50-tuning.conf
printf 'vm.vfs_cache_pressure = 70\n# vm.swappiness = 5\n' > /run/sysctl.d/60-ops.conf
printf 'vm.vfs_cache_pressure = 20\nvm.dirty_ratio = 15\n' > /usr/lib/sysctl.d/70-fast.conf
ln -s /dev/null /etc/sysctl.d/70-fast.conf
printf 'vm.dirty_ratio = 25\n; vm.swappiness = 1\n' > /etc/sysctl.d/90-local.conf
if [ $v = 0 ]; then printf 'vm.dirty_ratio=18\n' > /usr/lib/sysctl.d/95-vendor.conf
else printf '# lab-begin\nvm.swappiness=40\n# lab-end\n' >> /etc/sysctl.conf; fi
'''
# ---------- 4 /proc/PID/io
SET4 = CLEAN + r'''cat > /srv/lab/w.pl <<'EOF'
my $n = shift; open(R, "<", "/var/lib/.lab/rate-$n") or die; my $sz = <R>; chomp $sz; close R;
open(F, ">", "/srv/lab/spool-$n") or die; my $buf = "x" x $sz;
while (1) { syswrite(F, $buf); sysseek(F, 0, 0); select(undef, undef, undef, 0.05); }
EOF
cat > /srv/lab/scan.pl <<'EOF'
open(F, "<", "/var/lib/.lab/big.dat") or die;
while (1) { sysseek(F, 0, 0); while (sysread(F, $b, 65536)) {} select(undef, undef, undef, 0.05); }
EOF
head -c 2000000 /dev/zero > /var/lib/.lab/big.dat
T=$(date +%s); r=$((T%3)); i=0
for n in a b c; do
  case $(( (i+r)%3 )) in 0) s=2000;; 1) s=20000;; *) s=100000; echo $n > /var/lib/.lab/heavy;; esac
  echo $s > /var/lib/.lab/rate-$n
  setsid perl /srv/lab/w.pl $n </dev/null >/dev/null 2>&1 &
  echo $! > /srv/lab/w-$n.pid
  i=$((i+1))
done
setsid perl /srv/lab/scan.pl </dev/null >/dev/null 2>&1 &
echo $! > /srv/lab/s.pid
sleep 2
'''
# ---------- 5 audit script
SET5 = CLEAN + r'''groupadd dev; groupadd ops; useradd -m -G dev alice; useradd -m -G dev bob; useradd -m -G ops carol
mkdir -p /srv/lab/sample/sub; chmod 755 /srv/lab /srv/lab/sample
mk() { echo data > "/srv/lab/sample/$1"; chown $2:$3 "/srv/lab/sample/$1"; chmod $4 "/srv/lab/sample/$1"; }
mk a.conf alice dev 664; mk b.log bob dev 640; mk c.dat root root 666; mk d.key carol ops 600
mk e.txt alice ops 462; mk "plan b.txt" root dev 660; mk f.sh root dev 755
ln -s a.conf /srv/lab/sample/link.conf; echo x > /srv/lab/sample/sub/inner.txt
'''
# ---------- 6 real != effective uid
SET6 = CLEAN + r'''useradd -m kim; useradd -m alice
K=$(id -u kim); A=$(id -u alice)
T=$(date +%s); r=$((T%6)); i=0
while [ $i -lt 6 ]; do
  case $(( (i+r)%6 )) in 0) ru=$K; eu=$K;; 1) ru=$K; eu=0;; 2) ru=0; eu=$K;; 3) ru=0; eu=0;; 4) ru=$A; eu=$K;; *) ru=$A; eu=$A;; esac
  setsid setpriv --ruid $ru --euid $eu sleep 310$i </dev/null >/dev/null 2>&1 &
  echo $! > /srv/lab/p-$i.pid
  i=$((i+1))
done
sleep 1
'''
# ---------- 7 file capabilities
SET7 = CLEAN + r'''T=$(date +%s); r=$((T%4)); D=/usr/local/bin; [ $((T/4%2)) = 1 ] && D=/opt/tools
mkdir -p $D
NC=$(readlink -f /usr/bin/nc)
i=0
for spec in "/usr/bin/perl cap_setuid+ep bad" "/usr/bin/cp cap_dac_override+ep bad" "$NC cap_net_bind_service+ep ok" "/usr/bin/ping cap_net_raw+ep ok"; do
  set -- $spec
  case $(( (i+r)%4 )) in 0) nm=jobrun;; 1) nm=logtail2;; 2) nm=dbtool;; *) nm=netwatch;; esac
  cp $1 $D/$nm; setcap $2 $D/$nm
  echo "$D/$nm $1" >> /var/lib/.lab/$3
  i=$((i+1))
done
'''
# ---------- 8 listen backlog
SET8 = CLEAN + r'''cat > /srv/lab/listen.pl <<'EOF'
use IO::Socket::INET; my $n = shift; my ($port, $bl);
open(C, "<", "/srv/lab/app-$n.conf") or die; while (<C>) { $port = $1 if /^port=(\d+)/; $bl = $1 if /^backlog=(\d+)/ } close C;
my $s = IO::Socket::INET->new(Listen => $bl, LocalPort => $port, LocalAddr => "127.0.0.1", ReuseAddr => 1) or die "listen: $!";
sleep 3600;
EOF
T=$(date +%s); base=$((20000 + T%2000)); s=$((T%3)); r=$(( (T/3)%3 ))
case $s in 0) x=128;; 1) x=2000;; *) x=5000;; esac
i=0
for n in a b c; do
  case $(( (i+r)%3 )) in 0) bl=10;; 1) bl=$x;; *) bl=100000;; esac
  printf 'name=%s\nport=%s\nbacklog=%s\n' svc-$n $((base + i*7)) $bl > /srv/lab/app-$n.conf; cp /srv/lab/app-$n.conf /var/lib/.lab/app-$n.conf
  setsid perl /srv/lab/listen.pl $n </dev/null >/dev/null 2>&1 &
  echo $! > /srv/lab/l-$n.pid
  i=$((i+1))
done
sleep 1.5
'''

b = SetBuilder(711, '권한 거부·커널 값 진단 실전: noexec 마운트, 묵은 그룹, sysctl.d 승자, 프로세스 쓰기량·신원, 쓰기 감사, 파일 capability, 백로그',
               '권한과 커널 설정을 읽는 법을 서로 다른 장애 모양으로 직접 해 봅니다. 모드는 맞는데 실행이 막히는 마운트 옵션, 그룹에 넣었는데도 읽지 못하는 떠 있는 프로세스, 여러 디렉터리의 sysctl 파일 중 마지막에 이기는 파일, 쓰기를 가장 많이 하는 프로세스, 실제 UID 와 유효 UID 가 다른 프로세스, 누가 파일을 쓸 수 있는지 훑는 감사 스크립트, 파일에 붙은 capability, 앱 설정이 커널 한도에 눌린 listen 백로그까지 진단하고 고칩니다.',
               'linux', '리눅스', 59, 90, '🔎',
               [{"title": "findmnt(8)", "url": "https://man7.org/linux/man-pages/man8/findmnt.8.html"},
                {"title": "sysctl.d(5)", "url": "https://man7.org/linux/man-pages/man5/sysctl.d.5.html"},
                {"title": "proc(5)", "url": "https://man7.org/linux/man-pages/man5/proc.5.html"},
                {"title": "capabilities(7)", "url": "https://man7.org/linux/man-pages/man7/capabilities.7.html"}], 711)

# 1
b.nt('755 인데 Permission denied: 파일이 놓인 곳의 옵션',
     '`/dev/shm/lab-job/report.sh` 는 모드가 `755` 이고 소유자도 루트인데, 이름만 쳐서 실행하면 `Permission denied` 가 납니다. 파일 자체는 멀쩡합니다.\n\n1. 막는 원인이 되는 **마운트 옵션 이름**을 한 단어로 `/tmp/why.txt` 에 적으세요.\n2. 스크립트를 내용·모드 그대로 `/srv/lab/bin/report.sh` 에 두고, 그 경로를 **이름만 쳐서(`sh` 없이)** 실행했을 때 보고서 한 줄이 나오게 하세요.',
     '이 파일의 모드가 아니라 파일이 올라가 있는 파일시스템의 마운트 옵션이 문제일 수 있습니다. 경로가 어느 마운트에 속하는지 알려 주는 도구가 있습니다(`--help`).',
     "ls -l /dev/shm/lab-job/report.sh\n/dev/shm/lab-job/report.sh   # Permission denied\nfindmnt -T /dev/shm/lab-job/report.sh\necho noexec > /tmp/why.txt\ncp -p /dev/shm/lab-job/report.sh /srv/lab/bin/report.sh\n/srv/lab/bin/report.sh\n\n# /dev/shm 은 nosuid,nodev,noexec 로 마운트되어 있어 실행 비트가 있어도 직접 실행할 수 없다. 인터프리터로 읽혀 돌리는 sh 파일 은 실행이 아니라 읽기라 통과한다. 해결은 옵션을 바꾸는 것(권한 필요)이 아니라 실행 가능한 파일시스템으로 옮기는 것",
     SET1, [chk('원인 옵션을 한 단어로 적었다', '[ "$(tr -d "[:space:]" < /tmp/why.txt 2>/dev/null)" = noexec ]'),
            chk('옮긴 파일이 원본과 같은 내용이고 실행 가능하다', '[ -x /srv/lab/bin/report.sh ] && cmp -s /srv/lab/bin/report.sh /var/lib/.lab/report.sh'),
            chk('새 위치에서 이름만 쳐서 실행된다', '/srv/lab/bin/report.sh > /tmp/.lab-out1 2>&1; [ "$(cat /tmp/.lab-out1)" = "nightly-report-$(cat /var/lib/.lab/token)" ]; r=$?; rm -f /tmp/.lab-out1; exit $r')])
# 2
b.nt('그룹에 넣었는데 떠 있는 서비스는 여전히 거부',
     '`kim` 계정으로 도는 점검 서비스(`/srv/lab/reader.sh`, PID 는 `/srv/lab/run/reader.pid`)가 `/srv/lab/data/release.txt`(소유 그룹 `deploy`, 모드 640)를 1초마다 읽고 결과를 `/srv/lab/run/reader.log` 에 `OK`/`DENIED` 로 남깁니다. 방금 kim 을 `deploy` 그룹에 넣었는데도 로그는 계속 `DENIED` 입니다. (`id kim` 에는 deploy 가 보입니다)\n\n**서비스가 kim 으로 새 그룹을 가진 채** 돌고 `OK` 가 찍히게 하세요. 자료 파일의 모드·소유는 바꾸지 마세요.',
     '계정의 그룹 목록과, 이미 떠 있는 프로세스가 실제로 가지고 있는 그룹 목록은 같은 곳에서 읽히지 않습니다. 프로세스 쪽은 `/proc` 아래에 있습니다.',
     "id kim\ngrep ^Groups /proc/$(cat /srv/lab/run/reader.pid)/status   # deploy 번호가 없다\nkill $(cat /srv/lab/run/reader.pid)\nsetsid runuser -u kim -- sh /srv/lab/reader.sh </dev/null >/dev/null 2>&1 &\nsleep 2; tail -n 3 /srv/lab/run/reader.log\n\n# 프로세스의 그룹 목록은 시작할 때 정해져 usermod -aG 가 떠 있는 프로세스에는 영향이 없다. 새로 시작하는 프로세스는 runuser 가 그룹 정보를 다시 읽어 deploy 를 가진다",
     SET2, [chk('자료 파일의 모드와 소유는 그대로다', '[ "$(stat -c "%a %U:%G" /srv/lab/data/release.txt)" = "640 root:deploy" ]'),
            chk('서비스가 kim 으로 새 그룹을 가진 채 돌고 있다',
                'g=$(getent group deploy | cut -d: -f3); k=$(id -u kim); n=0\nfor d in /proc/[0-9]*; do\n  c=$(tr "\\0" " " < $d/cmdline 2>/dev/null)\n  case "$c" in *"/srv/lab/reader.sh ") ;; *) continue;; esac\n  grep -q "^State:.*[ZT]" $d/status && continue\n  u=$(awk "/^Uid:/{print \\$2}" $d/status); gs=$(awk "/^Groups:/{\\$1=\\"\\"; print}" $d/status)\n  if [ "$u" != "$k" ]; then case "${c%% *}" in sh|bash|dash|*/sh|*/bash|*/dash) exit 1;; *) continue;; esac; fi\n  case " $gs " in *" $g "*) n=$((n+1));; *) exit 1;; esac\ndone\n[ $n -ge 1 ]'),
            chk('로그의 마지막 기록이 성공이다', 'i=0; while [ $i -lt 8 ]; do [ "$(tail -n 1 /srv/lab/run/reader.log 2>/dev/null)" = OK ] && exit 0; sleep 0.5; i=$((i+1)); done; exit 1')])
# 3
b.nt('sysctl 설정이 겹칠 때 마지막에 이기는 파일',
     '이 서버는 부팅할 때 `sysctl --system` 과 같은 방식으로 커널 값을 적용합니다. 값을 바꾸는 파일이 여러 디렉터리에 흩어져 있어(`/etc/sysctl.d`, `/run/sysctl.d`, `/usr/lib/sysctl.d`, `/etc/sysctl.conf`) 어느 파일의 값이 최종으로 남는지 헷갈립니다. 키 세 개 `vm.swappiness`, `vm.vfs_cache_pressure`, `vm.dirty_ratio` 각각에 대해 **마지막에 적용되어 이기는 파일의 전체 경로**를 `/tmp/winners.txt` 에 `키 경로` 모양으로 한 줄씩 적으세요(세 줄). 값은 바꾸지 말고(이 샌드박스에서는 바뀌지 않습니다) 읽기만 합니다.',
     '실제로 어떤 파일이 어떤 순서로 읽히는지 보여 주는 실행 방법이 있습니다. 주석 처리된 줄과 읽히지 않는 파일에 있는 줄은 세지 않습니다.',
     "sysctl --system 2>&1 | sed -n 's/^\\* Applying \\(.*\\) \\.\\.\\.$/\\1/p' > /tmp/order.txt\ncat /tmp/order.txt\nfor k in vm.swappiness vm.vfs_cache_pressure vm.dirty_ratio; do w=; while read f; do grep -Eq \"^[[:space:]]*$k[[:space:]]*=\" \"$f\" && w=$f; done < /tmp/order.txt; echo \"$k $w\"; done > /tmp/winners.txt\ncat /tmp/winners.txt\n\n# 같은 이름의 파일은 우선순위 높은 디렉터리의 것만 읽힌다(/dev/null 로 이은 링크는 그 이름을 통째로 끈다). 읽히는 파일은 디렉터리와 상관없이 이름순으로 적용되고 /etc/sysctl.conf 가 맨 끝이라, 키마다 그 순서에서 마지막으로 나오는 파일이 이긴다",
     SET3, [chk('세 줄을 `키 경로` 모양으로 적었다', '[ "$(sed "s/[[:space:]]\\+/ /g" /tmp/winners.txt 2>/dev/null | grep -c "^vm\\.[a-z_]* /")" = 3 ]'),
            chk('세 키 모두 마지막에 적용되는 파일이 맞다',
                'sysctl --system 2>&1 | sed -n "s/^\\* Applying \\(.*\\) \\.\\.\\.\\$/\\1/p" > /tmp/.lab-order\n'
                'for k in vm.swappiness vm.vfs_cache_pressure vm.dirty_ratio; do w=; while read f; do grep -Eq "^[[:space:]]*$k[[:space:]]*=" "$f" 2>/dev/null && w=$f; done < /tmp/.lab-order; echo "$k $w"; done | sort > /tmp/.lab-exp\n'
                'sed "s/[[:space:]]\\+/ /g;s/ \\$//" /tmp/winners.txt | grep . | sort > /tmp/.lab-got\n'
                'cmp -s /tmp/.lab-exp /tmp/.lab-got; r=$?; rm -f /tmp/.lab-order /tmp/.lab-exp /tmp/.lab-got; exit $r')])
# 4
b.nt('쓰기를 가장 많이 한 프로세스 찾아 끝내기',
     '디스크 쓰기가 평소보다 많다는 경보가 왔습니다. `perl /srv/lab/...` 프로세스 네 개가 돌고 있습니다(PID 는 `/srv/lab/*.pid`). 이 중 **지금까지 쓰기 호출로 가장 많은 바이트를 쓴 프로세스 하나만** 종료하세요. 나머지 셋은 계속 돌아야 합니다. CPU 를 많이 쓰는 것이나 읽기를 많이 한 것은 답이 아닐 수 있습니다.',
     '프로세스마다 누적 입출력 통계를 보여 주는 파일이 `/proc/PID` 아래에 있습니다. 읽은 양과 쓴 양이 따로 있습니다.',
     "for p in $(cat /srv/lab/*.pid); do echo $p $(grep -E '^(rchar|wchar)' /proc/$p/io | tr '\\n' ' '); done\nbest=; max=0\nfor f in /srv/lab/w-?.pid; do p=$(cat $f); w=$(awk '/^wchar/{print $2}' /proc/$p/io); [ $w -gt $max ] && { max=$w; best=$p; }; done\nkill $best\n\n# wchar 는 write 계열 호출로 넘긴 누적 바이트, rchar 는 read 쪽이다. scan 프로세스는 rchar 가 가장 크지만 쓰지 않는다. write_bytes 는 실제 디스크에 내려간 양이라 캐시에 머무는 동안은 작게 보일 수 있다",
     SET4, [chk('쓰기를 가장 많이 한 프로세스가 끝났다', 'h=$(cat /var/lib/.lab/heavy); p=$(cat /srv/lab/w-$h.pid); [ ! -d /proc/$p ] || grep -q "^State:.*Z" /proc/$p/status'),
            chk('나머지 프로세스 셋은 계속 돈다', ALIVE + 'h=$(cat /var/lib/.lab/heavy); for f in /srv/lab/w-a.pid /srv/lab/w-b.pid /srv/lab/w-c.pid /srv/lab/s.pid; do [ "$f" = "/srv/lab/w-$h.pid" ] && continue; alive $(cat $f) || exit 1; done')])
# 5
b.nt('누가 이 파일을 쓸 수 있나: 감사 스크립트',
     '권한 정리 전에 폴더 안 파일마다 **실제로 쓸 수 있는 사용자**를 표로 뽑으려 합니다. 대상 사용자는 `alice`, `bob`, `carol` 셋입니다(그룹 `dev`, `ops` 소속이 섞여 있습니다). `/srv/lab/audit.sh` 를 만드세요. `sh /srv/lab/audit.sh 폴더` 로 실행하면 폴더 **바로 아래의 일반 파일**마다 한 줄씩 `이름: 사용자들` 을 출력해야 합니다.\n\n- 줄은 파일 이름 순서(C 로케일 정렬)이고, 사용자는 알파벳순으로 공백 하나씩 띄웁니다. 쓸 수 있는 사람이 없으면 `이름: -` 입니다.\n- 폴더·심볼릭 링크는 건너뜁니다. 이름에 공백이 든 파일도 있습니다.\n- 모드 숫자를 읽어 짐작하지 말고 실제 결과와 같아야 합니다. `/srv/lab/sample` 로 먼저 확인해 보세요. 채점은 다른 폴더로도 돌립니다.',
     '루트로 확인하면 모든 파일에 쓸 수 있다고 나옵니다. 각 사용자의 입장에서 확인할 방법을 찾아 보세요.',
     "cat > /srv/lab/audit.sh <<'EOF'\nd=$1\nls -1 \"$d\" | LC_ALL=C sort | while IFS= read -r n; do\n  [ -f \"$d/$n\" ] && [ ! -L \"$d/$n\" ] || continue\n  l=\n  for u in alice bob carol; do runuser -u $u -- test -w \"$d/$n\" && l=\"$l $u\"; done\n  l=${l# }; [ -n \"$l\" ] || l=-\n  echo \"$n: $l\"\ndone\nEOF\nsh /srv/lab/audit.sh /srv/lab/sample\n\n# 소유자·그룹·기타 중 해당하는 한 칸만 적용되어(소유자인데 소유자 칸에 w 가 없으면 그룹 칸이 w 여도 못 씀) 모드를 눈으로 풀기 까다롭다. 사용자로 test -w 를 돌리는 것이 가장 확실하다",
     SET5, [chk('sample 폴더의 결과가 맞다',
                'truth() { D=$1; ls -1 "$D" | LC_ALL=C sort | while IFS= read -r n; do [ -f "$D/$n" ] && [ ! -L "$D/$n" ] || continue; l=; for u in alice bob carol; do runuser -u $u -- test -w "$D/$n" && l="$l $u"; done; l=${l# }; [ -n "$l" ] || l=-; echo "$n: $l"; done; }\n'
                'truth /srv/lab/sample > /tmp/.lab-exp; sh /srv/lab/audit.sh /srv/lab/sample > /tmp/.lab-got 2>/dev/null; [ -s /tmp/.lab-got ] && cmp -s /tmp/.lab-exp /tmp/.lab-got; r=$?; rm -f /tmp/.lab-exp /tmp/.lab-got; exit $r'),
            chk('처음 보는 폴더에서도 결과가 맞다',
                'truth() { D=$1; ls -1 "$D" | LC_ALL=C sort | while IFS= read -r n; do [ -f "$D/$n" ] && [ ! -L "$D/$n" ] || continue; l=; for u in alice bob carol; do runuser -u $u -- test -w "$D/$n" && l="$l $u"; done; l=${l# }; [ -n "$l" ] || l=-; echo "$n: $l"; done; }\n'
                'D=/tmp/.lab-audit; rm -rf $D; mkdir -p $D/inner; chmod 755 $D; T=$(date +%s); i=0\n'
                'for o in alice bob carol root alice carol bob root alice; do\n'
                '  case $(( (T/ (i+2) + i*3) % 4 )) in 0) g=dev;; 1) g=ops;; 2) g=root;; *) g=dev;; esac\n'
                '  case $(( (T/ (i+3) + i*5) % 9 )) in 0) m=600;; 1) m=640;; 2) m=660;; 3) m=664;; 4) m=666;; 5) m=444;; 6) m=462;; 7) m=604;; *) m=060;; esac\n'
                '  if [ $i = 3 ]; then nm="my file $T.txt"; else nm="r$T-$i.dat"; fi\n'
                '  echo x > "$D/$nm"; chown $o:$g "$D/$nm"; chmod $m "$D/$nm"; i=$((i+1))\n'
                'done\nln -s "r$T-0.dat" $D/lnk.conf\n'
                'truth $D > /tmp/.lab-exp; sh /srv/lab/audit.sh $D > /tmp/.lab-got 2>/dev/null; [ -s /tmp/.lab-got ] && cmp -s /tmp/.lab-exp /tmp/.lab-got; r=$?; rm -rf $D /tmp/.lab-exp /tmp/.lab-got; exit $r')])
# 6
b.nt('실제 UID 와 유효 UID 가 다른 프로세스',
     '`sleep 3100` 부터 `sleep 3105` 까지 여섯 개 프로세스가 돌고 있습니다. 어떤 것은 시작한 사용자(실제 UID)와 지금 권한으로 일하는 사용자(유효 UID)가 **서로 다릅니다**(예: 일반 계정이 띄웠는데 루트 권한으로 도는 것). 보안 점검 보고용으로, 실제 UID 와 유효 UID 가 다른 프로세스의 **PID** 만 작은 수부터 한 줄에 하나씩 `/tmp/mixed.txt` 에 저장하세요. 프로세스는 끄지 마세요.',
     '일반 `ps` 의 사용자 칸은 둘 중 하나만 보여 줍니다. 실제·유효 UID 를 둘 다 보여 주는 출력 방법이나 `/proc/PID` 아래의 파일이 있습니다.',
     "ps -eo pid,ruid,euid,args | grep ' sleep 31'\nps -eo pid,ruid,euid,args | awk '$4==\"sleep\" && $5 ~ /^31/ && $2!=$3 {print $1}' | sort -n > /tmp/mixed.txt\ncat /tmp/mixed.txt\n\n# /proc/PID/status 의 Uid 줄은 실제·유효·저장·파일시스템 UID 네 칸이다. 첫 두 칸이 다르면 setuid 로 권한이 바뀐 프로세스다",
     SET6, [chk('프로세스 여섯 개가 그대로 돌고 있다', 'n=0; for d in /proc/[0-9]*; do c=$(tr "\\0" " " < $d/cmdline 2>/dev/null); case "$c" in "sleep 31"[0-9][0-9]" ") grep -q "^State:.*[ZT]" $d/status || n=$((n+1));; esac; done; [ $n -eq 6 ]'),
            chk('두 UID 가 다른 프로세스만 정확히 골랐다',
                ': > /tmp/.lab-exp\nfor d in /proc/[0-9]*; do c=$(tr "\\0" " " < $d/cmdline 2>/dev/null); case "$c" in "sleep 31"[0-9][0-9]" ") ;; *) continue;; esac\n'
                '  set -- $(awk "/^Uid:/{print \\$2, \\$3}" $d/status); [ "$1" != "$2" ] && echo ${d#/proc/} >> /tmp/.lab-exp; done\n'
                'sort -n /tmp/.lab-exp > /tmp/.lab-exp2; sed "s/[[:space:]]//g" /tmp/mixed.txt 2>/dev/null | grep . | sort -n > /tmp/.lab-got\n'
                '[ -s /tmp/.lab-exp2 ] && cmp -s /tmp/.lab-exp2 /tmp/.lab-got; r=$?; rm -f /tmp/.lab-exp /tmp/.lab-exp2 /tmp/.lab-got; exit $r')])
# 7
b.nt('파일에 붙은 capability 로 권한 상승 가능한 실행 파일',
     '점검 중 `/usr/local/bin` 이나 `/opt/tools` 아래에 직접 복사해 둔 실행 파일 네 개(`jobrun`, `logtail2`, `dbtool`, `netwatch`)에 **파일 capability** 가 붙어 있는 것을 발견했습니다. 포트 열기나 네트워크 진단 같은 용도는 괜찮지만, **아무 파일이나 읽고 쓰게 하거나 신원을 바꿀 수 있게 하는 capability** 가 붙은 파일은 일반 사용자가 루트로 올라가는 통로가 됩니다.\n\n그런 파일에서만 capability 를 제거하세요. 실행 파일 자체는 지우거나 바꾸지 말고, 나머지 파일과 시스템의 `ping` 은 그대로 둡니다.',
     '파일에 붙은 capability 를 전체 파일시스템에서 찾아 읽는 방법과, 붙은 것을 되돌리는 방법이 있습니다(libcap 도구, `--help`). 어떤 capability 가 위험한지는 `man 7 capabilities` 에 나옵니다.',
     "getcap -r / 2>/dev/null\n# 위험한 capability(cap_setuid, cap_dac_override 등)가 붙은 파일만 골라 제거\ngetcap -r / 2>/dev/null | grep -E 'cap_setuid|cap_dac_override' | cut -d' ' -f1 | while read f; do setcap -r \"$f\"; done\ngetcap -r / 2>/dev/null\n\n# cap_setuid 는 임의 UID 로 바꿀 수 있고(루트도 가능), cap_dac_override 는 파일 읽기·쓰기 권한 검사를 모두 건너뛴다. cap_net_bind_service 는 1024 미만 포트 열기, cap_net_raw 는 원시 소켓(ping)이라 이 점검에서는 유지한다",
     SET7, [chk('위험한 capability 가 붙은 파일에서 모두 제거했다', 'for l in $(cut -d" " -f1 /var/lib/.lab/bad); do getcap "$l" 2>/dev/null | grep -Eq "cap_setuid|cap_setgid|cap_dac_override|cap_dac_read_search|cap_chown|cap_fowner|cap_sys_admin" && exit 1; done; [ -f /var/lib/.lab/bad ]'),
            chk('그 파일들은 내용도 실행 권한도 그대로다', 'while read l s; do [ -x "$l" ] && cmp -s "$l" "$s" || exit 1; done < /var/lib/.lab/bad'),
            chk('나머지 파일과 시스템 ping 의 capability 는 그대로다', 'while read l s; do [ -x "$l" ] && cmp -s "$l" "$s" || exit 1; done < /var/lib/.lab/ok; for l in $(cut -d" " -f1 /var/lib/.lab/ok); do getcap "$l" | grep -Eq "cap_net_bind_service|cap_net_raw" || exit 1; done; getcap /usr/bin/ping | grep -q cap_net_raw')])
# 8
b.nt('앱 설정이 커널 한도에 눌린 listen 백로그',
     '서비스 셋(`svc-a`, `svc-b`, `svc-c`)이 각자 `/srv/lab/app-이름.conf` 에 적힌 포트와 `backlog`(접속 대기 큐 길이 요청값)로 `127.0.0.1` 에서 listen 합니다. 앱이 요청한 값이 항상 그대로 적용되지는 않습니다. **요청한 backlog 보다 실제로 적용된 값이 작은 서비스**만 골라 `/tmp/clamped.txt` 에 `포트 실제값` 모양으로 포트 번호 작은 순서대로 한 줄씩 저장하세요. 커널 값은 이 샌드박스에서 바꿀 수 없으니 읽기만 합니다.',
     '리스닝 소켓의 실제 대기 큐 한도는 소켓 목록 도구의 큐 칸에서 읽을 수 있습니다. 앱이 무엇을 요청하든 커널에는 모든 listen 에 걸리는 상한이 하나 있습니다.',
     "cat /srv/lab/app-?.conf\nsysctl net.core.somaxconn\nss -ltn\nfor n in a b c; do p=$(sed -n 's/^port=//p' /srv/lab/app-$n.conf); r=$(sed -n 's/^backlog=//p' /srv/lab/app-$n.conf); e=$(ss -ltn \"sport = :$p\" | awk 'NR==2{print $3}'); [ \"$e\" -lt \"$r\" ] && echo \"$p $e\"; done | sort -n > /tmp/clamped.txt\ncat /tmp/clamped.txt\n\n# 리스닝 소켓의 Send-Q 칸이 실제 backlog 한도다. 커널은 요청값과 net.core.somaxconn 중 작은 쪽을 쓴다",
     SET8, [chk('서비스 셋이 모두 listen 중이다', 'for n in a b c; do p=$(sed -n "s/^port=//p" /var/lib/.lab/app-$n.conf); ss -ltn "sport = :$p" | grep -q LISTEN || exit 1; done'),
            chk('눌린 서비스만 `포트 실제값` 으로 정확히 적었다',
                ': > /tmp/.lab-exp\nfor n in a b c; do p=$(sed -n "s/^port=//p" /var/lib/.lab/app-$n.conf); r=$(sed -n "s/^backlog=//p" /var/lib/.lab/app-$n.conf); e=$(ss -ltn "sport = :$p" | awk "NR==2{print \\$3}"); [ -n "$e" ] && [ "$e" -lt "$r" ] && echo "$p $e" >> /tmp/.lab-exp; done\n'
                'sort -n /tmp/.lab-exp > /tmp/.lab-exp2; sed "s/[[:space:]]\\+/ /g;s/ \\$//" /tmp/clamped.txt 2>/dev/null | grep . | sort -n > /tmp/.lab-got\n'
                '[ -s /tmp/.lab-exp2 ] && cmp -s /tmp/.lab-exp2 /tmp/.lab-got; r=$?; rm -f /tmp/.lab-exp /tmp/.lab-exp2 /tmp/.lab-got; exit $r')])
# 9
b.choice('이미 떠 있는 프로세스와 새 그룹', 'root 가 `usermod -aG deploy kim` 으로 kim 을 그룹에 넣었습니다. 그 전부터 kim 으로 돌던 서비스 프로세스와, 그 뒤 root 가 `runuser -u kim -- ...` 으로 새로 띄우는 프로세스의 deploy 그룹 권한은?', '프로세스의 그룹 목록이 언제 정해지는지 생각해 보세요.',
         ['떠 있던 것은 그대로, 새로 띄운 것만 deploy 를 가진다', '둘 다 명령이 끝나는 즉시 deploy 그룹 권한을 가진다', '떠 있던 것도 다음 파일 접근 때 /etc/group 을 다시 읽어 반영한다', '새로 띄운 것도 kim 이 다시 로그인하기 전에는 적용되지 않는다'], 0,
         '프로세스의 사용자·그룹 정보는 시작할 때 커널에 설정되어 프로세스가 가지고 있습니다. /etc/group 을 바꿔도 이미 떠 있는 프로세스는 바뀌지 않고, 서비스를 재시작해야 합니다. runuser 는 시작할 때 /etc/group 을 읽어 그룹 목록을 만들기 때문에 새로 띄운 프로세스는 바로 deploy 를 가집니다. 다시 로그인이 필요한 것은 이미 열려 있던 로그인 세션 쪽입니다.')
# 10
b.fill('프로세스가 가진 보조 그룹 번호 줄', '돌고 있는 프로세스가 지금 실제로 가진 **보조 그룹 번호 목록**이 적힌 줄을 `/proc/1234/status` 에서 뽑으려고 합니다. 빈칸을 채우세요.', '2번 실습에서 서비스의 그룹 목록을 확인할 때 읽은 줄입니다.',
       'grep ^{0}: /proc/1234/status', ['Groups', 'Gid', 'Uid', 'Group', 'CapEff'], [0],
       'Groups 줄에 보조 그룹 번호가 나열됩니다. Gid 와 Uid 는 실제·유효·저장·파일시스템 번호 네 칸이고, CapEff 는 capability 비트이며, Group 이라는 줄은 없습니다.')
# 11
b.order('새 그룹을 돌고 있는 서비스에 적용하는 순서', '서비스 계정에 새 그룹 권한이 필요해 반영합니다. 계정 쪽 확인(`id`)은 서비스를 건드리기 전에 하고, 프로세스 쪽 확인은 새 프로세스가 뜬 뒤에 합니다. 서비스는 먼저 멈춘 뒤에 다시 띄웁니다. 순서대로 놓으세요.', '이미 떠 있는 프로세스는 계정 정보가 바뀐 것을 모릅니다.',
        ['서비스를 다시 띄운다', '/proc/PID/status 의 Groups 에 새 그룹 번호가 있는지 본다', 'usermod -aG 로 계정을 그룹에 넣는다', '떠 있는 서비스를 멈춘다', 'id 로 계정의 그룹 목록에 반영됐는지 본다'], [2, 4, 3, 0, 1],
        '그룹에 넣은 뒤 id 로 계정 쪽을 확인하고, 서비스를 멈췄다 다시 띄워야 새 프로세스가 새 그룹을 가집니다. 마지막으로 새 프로세스의 /proc/PID/status Groups 를 봐서 실제로 반영됐는지 확인합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    3: '''# 파일이 적용되는 순서를 본다 (값을 바꾸지 못했다는 오류는 무시한다)
sysctl --system 2>/dev/null | grep Applying

# 세 키가 적힌 곳을 모두 찾는다
grep -E '^ *vm\\.(swappiness|vfs_cache_pressure|dirty_ratio)' /etc/sysctl.d/* /run/sysctl.d/* /usr/lib/sysctl.d/* /etc/sysctl.conf

''' + EX + '''# 키마다, 위의 적용 순서에서 가장 나중에 나오는 파일을 적는다. 순서 목록에 없는 파일은 읽히지 않으니 뺀다
cat > /tmp/winners.txt <<'EOF'
vm.swappiness /etc/sysctl.d/50-tuning.conf
vm.vfs_cache_pressure /run/sysctl.d/60-ops.conf
vm.dirty_ratio /usr/lib/sysctl.d/95-vendor.conf
EOF

# 폴더와 상관없이 파일 이름 순으로 적용되고, 이름이 같으면 /etc, /run, /usr/lib 순으로 하나만 읽는다. /dev/null 로 이은 링크는 그 이름을 통째로 끈다''',
    7: '''# 파일에 붙은 capability 를 모두 본다
getcap -r / 2>/dev/null

''' + EX + '''# 신원을 바꾸는 cap_setuid 와 파일 권한 검사를 건너뛰는 cap_dac_override 가 붙은 것만 뗀다
setcap -r /usr/local/bin/jobrun
setcap -r /usr/local/bin/logtail2
getcap -r / 2>/dev/null

# cap_net_bind_service 는 1024 미만 포트 열기, cap_net_raw 는 ping 같은 네트워크 진단용이라 그대로 둔다''',
    6: '''# 실제 UID(RUID)와 유효 UID(EUID)를 나란히 본다
ps -eo pid,ruid,euid,args | grep '[s]leep 31'

''' + EX + '''# 두 칸이 다른 줄의 PID 를 작은 수부터 적는다
printf '%s\\n' 63 64 66 > /tmp/mixed.txt

# 두 값이 다르면 setuid 같은 방법으로 권한이 바뀐 프로세스다. 일할 때 쓰이는 권한은 유효 UID 다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    5: dict(file='/srv/lab/audit.sh', runs=['sh /srv/lab/audit.sh /srv/lab/sample'], end='소유자이면 소유자 칸만 적용된다. 그래서 소유자 칸에 w 가 없으면 그룹 칸에 w 가 있어도 쓰지 못한다', code=r'''
#!/bin/sh
ls -1A "$1" | LC_ALL=C sort | while IFS= read -r name; do
  f="$1/$name"
  #[ 일반 파일이 아니거나 심볼릭 링크면 continue 로 건너뛴다 ([ -f ], [ -L ])
  #> -f 는 링크를 따라가므로 링크인지도 따로 봐야 한다
  if [ ! -f "$f" ] || [ -L "$f" ]; then continue; fi
  #]
  who=
  for u in alice bob carol; do
    #[ runuser 로 그 사용자가 되어 쓸 수 있는지 시험하고(test -w), 되면 who 뒤에 이름을 붙인다
    #> 소유자, 그룹, 기타 중 어느 칸이 적용되는지 머리로 풀지 않고 실제로 물어보는 방법이다
    #| :
    if runuser -u "$u" -- test -w "$f"; then who="$who $u"; fi
    #]
  done
  who=${who# }                      # 맨 앞 공백 떼기
  echo "$name: ${who:--}"           # 비어 있으면 -
done
'''),
})

if __name__ == '__main__':
    preview(b)
