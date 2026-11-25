import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 729: 단원 59(권한·진단·커널 설정 읽기)의 세 번째 짝 실습. 517·681·711 이 다루지 않은 진단 각도만 직접 해 본다.
# 비교한 기존 세트(리눅스 terminal·quiz 전체 + 형제 세트 641~732):
#   517(Permission denied 4종: 소유자·모드·그룹·윗길, refused/timed out), 681(namei 로 막힌 구간·limits.d·chage·baseline 비교·프로세스 capability·prlimit·pwck·sudoers.d),
#   711(noexec 마운트·묵은 그룹·sysctl.d 승자·/proc/PID/io·쓰기 감사·UID≠EUID·파일 capability·listen 백로그), 543(setfacl·setgid·sticky 만들기), 550·432(sysctl 키 읽기·sysctl.d 쓰기),
#   652(setuid 점검·umask 스크립트), 574·575(tcpdump 캡처 읽기), 428(strace 퀴즈만), 541(부팅 퀴즈), 548·516·577(lsof·/proc/PID/fd·deleted), 708(실행 중 파일 교체), 670·701(k8s capability·sysctl).
# 새 각도:
#   1) 파일 모드가 666 이어도 루트조차 거부되는 sticky 폴더: 커널 fs.protected_regular·protected_symlinks 읽기 (543 은 sticky 를 "만드는" 쪽, 여기는 "걸려서 진단"하는 쪽, 어느 세트도 protected_* 를 다루지 않음),
#   2) strace 출력(샘플 로그)을 읽어 흔한 ENOENT 노이즈·선택 파일 EACCES 를 가려내고 진짜 막힌 파일 하나만 고치기 (428 은 옵션 퀴즈뿐, strace 는 이 이미지에 없다),
#   3) sysctl -p 가 내는 "cannot stat" 으로 설정 파일의 오타 키만 고치기 (432·550 은 키를 읽고 쓰기만, 711 은 겹침),
#   4) 도커가 bind mount 한 /etc/hosts 는 sed -i 가 Device or resource busy (일반 파일 편집과 다른 점; 18·36·81·235·679 는 hosts 를 쓰거나 가리기만 했음),
#   5) 돌고 있는 프로세스의 umask 를 /proc/PID/status 로 읽어 문제 워커만 설정을 고쳐 재시작 (21·65·652 는 쉘에서 umask 값 정하기),
#   6) cgroup v2 memory.events·memory.current 샘플을 읽어 OOM kill 이 난 서비스와 한도의 90% 이상 쓰는 서비스 가리기 (725 는 cpu.max·nr_throttled·Pods 한도, 77 은 memory.max 읽기 퀴즈라 cpu 항목과 memory.max 변환은 쓰지 않음), 7) /proc/sys/kernel/tainted 비트 풀기 (비트 연산, 어느 세트도 다루지 않음).
# 퀴즈: protected_hardlinks(링크 만들기 거부), /proc/PID/status 의 Umask 줄, sticky 거부 진단 순서.
# 샌드박스 한계: strace·tcpdump·setfacl·getfacl·modprobe·lsmod·sudo 없음, /proc/sys 는 읽기 전용(sysctl 쓰기는 Read-only file system), 마운트·chattr 불가, 루트는 DAC_OVERRIDE 가 있어 권한 실험은 runuser -u kim 으로 한다.
#   protected_* 보호는 호스트 커널의 fs.protected_* 값이 1 이상이어야 재현된다(systemd 가 켜는 현대 배포판 기본값; 이 이미지 검증 환경은 regular=2, symlinks=1, hardlinks=1).
# 학습자는 root (etude-linux, Ubuntu 22.04). 체크는 결과를 파일로 받고 상태를 되돌린다.

CLEAN = ("for f in /srv/lab/run/*.pid; do [ -f $f ] && kill -9 $(cat $f) 2>/dev/null; done; sleep 0.2; "
         "userdel -r kim >/dev/null 2>&1; rm -rf /srv/lab /var/lib/.lab /tmp/*.txt /tmp/.lab-* /tmp/h.new; "
         "grep -v 'old-db' /etc/hosts > /tmp/.lab-h && cat /tmp/.lab-h > /etc/hosts; rm -f /tmp/.lab-h; "
         "mkdir -p /srv/lab/run /var/lib/.lab; chmod 755 /srv/lab; ")

# ---------- 1 sticky 폴더에서 막힌 루트
SET1 = CLEAN + r'''useradd -m kim
mkdir -p /srv/lab/spool /srv/lab/data
chmod 1777 /srv/lab/spool; chmod 755 /srv/lab/data
T=$(date +%s%N); echo $T > /var/lib/.lab/token
echo "report-$T" > /srv/lab/data/report.txt; chmod 644 /srv/lab/data/report.txt
runuser -u kim -- sh -c "echo kim-line-$T > /srv/lab/spool/app.log; chmod 666 /srv/lab/spool/app.log; ln -s /srv/lab/data/report.txt /srv/lab/spool/latest"
cat > /srv/lab/batch.sh <<'EOF'
echo "batch-$(date +%s)" >> /srv/lab/spool/app.log || exit 11
cat /srv/lab/spool/latest > /srv/lab/out.txt || exit 12
echo batch-ok
EOF
md5sum /srv/lab/batch.sh /srv/lab/data/report.txt > /var/lib/.lab/md5
'''

# ---------- 2 strace 로그
SET2 = CLEAN + r'''useradd -m kim
mkdir -p /srv/lab/app/conf /srv/lab/app/conf.d /srv/lab/app/secrets /srv/lab/trace
chmod 755 /srv/lab/app /srv/lab/app/conf /srv/lab/app/conf.d /srv/lab/app/secrets
echo 'PORT=8080' > /srv/lab/app/conf/main.conf
echo 'POOL=4' > /srv/lab/app/conf.d/10-pool.conf
echo 'LOG=info' > /srv/lab/app/conf.d/20-log.conf
chmod 644 /srv/lab/app/conf/main.conf /srv/lab/app/conf.d/*.conf
T=$(date +%s%N); echo "db-$T" > /srv/lab/app/secrets/db.pass; echo $T > /var/lib/.lab/token
chown root:root /srv/lab/app/secrets/db.pass; chmod 600 /srv/lab/app/secrets/db.pass
echo '# per-user overrides' > /home/kim/.apprc; chown root:root /home/kim/.apprc; chmod 600 /home/kim/.apprc
cat > /srv/lab/app/start.sh <<'EOF'
. /srv/lab/app/conf/main.conf || exit 1
[ -f /srv/lab/app/conf/local.conf ] && . /srv/lab/app/conf/local.conf
[ -f /etc/app/override.conf ] && . /etc/app/override.conf
for f in /srv/lab/app/conf.d/*.conf; do . "$f" || exit 2; done
( . /home/kim/.apprc ) >/dev/null 2>&1
read DBPASS 2>/dev/null < /srv/lab/app/secrets/db.pass || { echo "startup failed (code 3)"; exit 3; }
echo started
EOF
P=$((20000 + $(date +%s) % 9000))
cat > /srv/lab/trace/start.strace <<EOF
$P execve("/bin/sh", ["sh", "/srv/lab/app/start.sh"], 0x7ffe2c1d9a28 /* 21 vars */) = 0
$P access("/etc/ld.so.preload", R_OK) = -1 ENOENT (No such file or directory)
$P openat(AT_FDCWD, "/etc/ld.so.cache", O_RDONLY|O_CLOEXEC) = 3
$P openat(AT_FDCWD, "/lib/x86_64-linux-gnu/libc.so.6", O_RDONLY|O_CLOEXEC) = 3
$P openat(AT_FDCWD, "/srv/lab/app/start.sh", O_RDONLY) = 3
$P openat(AT_FDCWD, "/srv/lab/app/conf/main.conf", O_RDONLY) = 3
$P newfstatat(AT_FDCWD, "/srv/lab/app/conf/local.conf", 0x7ffe2c1d8e10, 0) = -1 ENOENT (No such file or directory)
$P newfstatat(AT_FDCWD, "/etc/app/override.conf", 0x7ffe2c1d8e10, 0) = -1 ENOENT (No such file or directory)
$P openat(AT_FDCWD, "/srv/lab/app/conf.d", O_RDONLY|O_NONBLOCK|O_CLOEXEC|O_DIRECTORY) = 3
$P getdents64(3, 0x55d0c8a2b2a0 /* 4 entries */, 32768) = 112
$P openat(AT_FDCWD, "/srv/lab/app/conf.d/10-pool.conf", O_RDONLY) = 3
$P openat(AT_FDCWD, "/srv/lab/app/conf.d/20-log.conf", O_RDONLY) = 3
$P openat(AT_FDCWD, "/home/kim/.apprc", O_RDONLY) = -1 EACCES (Permission denied)
$P openat(AT_FDCWD, "/srv/lab/app/secrets/db.pass", O_RDONLY) = -1 EACCES (Permission denied)
$P openat(AT_FDCWD, "/usr/share/locale/ko_KR/LC_MESSAGES/app.mo", O_RDONLY) = -1 ENOENT (No such file or directory)
$P write(1, "startup failed (code 3)\n", 24) = 24
$P exit_group(3) = ?
$P +++ exited with 3 +++
EOF
(cd /srv/lab/app && md5sum start.sh conf/main.conf conf.d/*.conf) > /var/lib/.lab/md5
'''

# ---------- 3 sysctl 오타
SET3 = CLEAN + r'''T=$(date +%s)
swp=$((1 + T % 50)); mapc=$((262144 + (T % 9) * 4096)); somax=$((1024 + (T % 8) * 256)); synk=$((1 + T % 2))
fmax=$((200000 + (T % 5) * 1000)); watch=$((8192 + (T % 6) * 1024)); dirty=$((5 + T % 20))
cat > /srv/lab/tuning.conf <<EOF
# 서버 튜닝 항목 (이전 담당자가 옮겨 적음)
vm.swappiness = $swp
vm.max_map_count = $mapc

# 네트워크
net/core/somaxconn = $somax
net.ipv4.tcp_syncookie = $synk
net.ipv4.ip_local_port_range = 20000 60999

# 파일·메모리
fs.file-max = $fmax
fs.inotfy.max_user_watches = $watch
vm.dirty_rato = $dirty
EOF
printf 'vm.swappiness\nvm.max_map_count\nnet.core.somaxconn\nnet.ipv4.tcp_syncookies\nnet.ipv4.ip_local_port_range\nfs.file-max\nfs.inotify.max_user_watches\nvm.dirty_ratio\n' > /var/lib/.lab/keys.exp
printf '%s\n' $swp $mapc $somax $synk '20000 60999' $fmax $watch $dirty > /var/lib/.lab/vals.exp
grep -E '^[[:space:]]*(#|$)' /srv/lab/tuning.conf > /var/lib/.lab/comments.exp
'''

# ---------- 4 /etc/hosts
SET4 = CLEAN + r'''grep -q localhost /etc/hosts || echo "127.0.0.1 localhost" >> /etc/hosts
echo "192.0.2.77 old-db db-old.example.com" >> /etc/hosts
echo "192.0.2.78 new-db" >> /etc/hosts
cp /etc/hosts /var/lib/.lab/hosts.before
'''

# ---------- 5 umask 워커
SET5 = CLEAN + r'''mkdir -p /srv/lab/out /srv/lab/conf
cat > /srv/lab/worker.sh <<'EOF'
n=$1
. /srv/lab/conf/worker-$n.conf
umask $UMASK
echo $$ > /srv/lab/run/$n.pid
i=0
while [ $i -lt 1200 ]; do
  : > /srv/lab/out/$n.$(date +%s%N)
  i=$((i+1)); sleep 1
done
EOF
T=$(date +%s); r=$((T % 3)); i=0
for n in a b c; do
  if [ $i -eq $r ]; then u=077; echo $n > /var/lib/.lab/bad; else if [ $(( (T / 3 + i) % 2 )) -eq 0 ]; then u=022; else u=027; fi; fi
  echo "UMASK=$u" > /srv/lab/conf/worker-$n.conf
  setsid sh /srv/lab/worker.sh $n </dev/null >/dev/null 2>&1 &
  i=$((i+1))
done
sleep 1.5
for n in a b c; do cp /srv/lab/run/$n.pid /var/lib/.lab/pid-$n; done
# 설정 파일과 돌고 있는 상태를 일부러 어긋나게 둔다: 문제 워커의 설정은 이미 고쳐졌고, 정상 워커 하나의 설정은 077 이다
bad=$(cat /var/lib/.lab/bad); echo UMASK=027 > /srv/lab/conf/worker-$bad.conf
for n in a b c; do [ $n = $bad ] && continue; echo UMASK=077 > /srv/lab/conf/worker-$n.conf; break; done
'''

# ---------- 6 cgroup v2 메모리 샘플
SET6 = CLEAN + r'''T=$(date +%s); r=$((T % 4)); j=$((T % 47)); i=0
mk() { d=/srv/lab/cg/$1; mkdir -p $d; echo $2 > $d/memory.max; echo $3 > $d/memory.current
  printf 'low 0\nhigh 0\nmax %s\noom %s\noom_kill %s\noom_group_kill 0\n' $4 $5 $6 > $d/memory.events; }
for n in web api batch cache; do
  case $(( (i + r) % 4 )) in
    0) mk $n 536870912 $((500000000 + j * 1000)) $((40 + j)) 3 0;;
    1) mk $n 1073741824 $((600000000 + j * 1000)) 3 2 2;;
    2) mk $n max $((900000000 + j * 1000)) 0 0 0;;
    *) mk $n 268435456 $((250000000 + j * 1000)) 9 1 1;;
  esac
  i=$((i+1))
done
cp -r /srv/lab/cg /var/lib/.lab/cg
'''

# ---------- 7 tainted
SET7 = CLEAN + r'''T=$(date +%s); r=$((T % 10)); k=0
set -- 0 4097 4096 8192 512 12288 1 4608 128 8193
while [ $k -lt $r ]; do a=$1; shift; set -- "$@" $a; k=$((k+1)); done
{ echo '# 서버 이름, /proc/sys/kernel/tainted 값'
  for n in web1 web2 db1 db2 cache1 batch1; do echo "$n $1"; shift; done; } > /srv/lab/tainted.txt
cp /srv/lab/tainted.txt /var/lib/.lab/tainted.txt
'''

TRUTH7 = ('grep -v "^#" /var/lib/.lab/tainted.txt | while read n v; do [ $(( (v & 1) | ((v >> 13) & 1) )) = 1 ] && echo $n; done | sort > /tmp/.lab-exp; '
          'sed "s/[[:space:]]//g" /tmp/tainted-servers.txt 2>/dev/null | grep . | sort > /tmp/.lab-got; ')

b = SetBuilder(729, '권한·커널 진단 세 번째 실습: sticky 보호 규칙, strace 로그 읽기, sysctl 오타, 마운트된 hosts, 프로세스 umask, cgroup 값, tainted 비트',
               '앞 실습에서 다루지 않은 진단 장면을 직접 해 봅니다. 모드가 666 인데도 루트조차 거부되는 공유 폴더를 커널 보호 설정으로 풀고, strace 로그에서 흔한 노이즈와 진짜 막힌 파일을 가려 고치고, sysctl 오류 메시지로 설정 파일의 오타 키를 찾고, 마운트된 hosts 파일을 sed -i 없이 고치고, 돌고 있는 프로세스의 umask 를 읽어 문제 워커만 재시작하고, cgroup v2 메모리 기록에서 OOM 으로 죽은 서비스와 한도에 가까운 서비스를 가려내고, 커널 tainted 값의 비트를 풉니다.',
               'linux', '리눅스', 59, 90, '🧭',
               [{"title": "Kernel docs: sysctl/fs (protected_*)", "url": "https://docs.kernel.org/admin-guide/sysctl/fs.html"},
                {"title": "strace(1)", "url": "https://man7.org/linux/man-pages/man1/strace.1.html"},
                {"title": "Kernel docs: Control Group v2", "url": "https://docs.kernel.org/admin-guide/cgroup-v2.html"},
                {"title": "Kernel docs: Tainted kernels", "url": "https://docs.kernel.org/admin-guide/tainted-kernels.html"}], 729)

# 1
b.nt('모드는 666 인데 루트도 거부되는 공유 폴더',
     '공유 폴더 `/srv/lab/spool` 은 누구나 쓰는 폴더(모드 `1777`)입니다. 일반 계정 `kim` 의 앱이 로그 `app.log`(모드 `666`)를 만들고 최신 보고서를 가리키는 링크 `latest` 도 만들어 두었습니다. 그런데 루트로 돌리는 배치 `sh /srv/lab/batch.sh` 가 이 파일에 쓰고 링크를 읽는 부분에서 `Permission denied` 로 죽습니다. 루트인데도, 모드가 666 인데도 그렇습니다.\n\n`batch.sh`, 보고서 원본, 폴더의 모드(`1777`)는 건드리지 말고, **kim 의 예전 로그 줄을 잃지 않게** 고쳐서 배치가 끝까지 성공하게 하세요. `latest` 는 계속 같은 보고서를 가리키는 링크여야 하고, kim 의 앱도 로그에 계속 쓸 수 있어야 합니다.',
     '루트는 보통 모드를 무시하는데도 막힌다면 커널이 따로 켜 둔 보호 규칙입니다. 설정 값은 `/proc/sys/fs` 아래에서 읽습니다. 규칙의 열쇠는 "누구 소유인가"입니다.',
     "sh /srv/lab/batch.sh                       # Permission denied (exit 11)\nls -ld /srv/lab/spool; ls -l /srv/lab/spool # 폴더는 sticky(t), 파일·링크는 kim 소유\ncat /proc/sys/fs/protected_regular /proc/sys/fs/protected_symlinks\nchown root /srv/lab/spool/app.log\nln -sfn /srv/lab/data/report.txt /srv/lab/spool/latest\nsh /srv/lab/batch.sh\n\n# sticky 이면서 아무나 쓰는 폴더에서는, 폴더 주인도 따르는 사람도 아닌 사용자의 파일을 열 때(protected_regular)나 링크를 따라갈 때(protected_symlinks) 루트라도 거부한다. 파일을 루트 소유로 바꾸고 링크를 루트가 다시 만들면 풀린다",
     SET1, [chk('배치가 오류 없이 끝난다', 'rm -f /srv/lab/out.txt; sh /srv/lab/batch.sh >/tmp/.lab-b 2>&1; r=$?; rm -f /tmp/.lab-b; [ $r = 0 ]'),
            chk('링크 너머 보고서를 읽어 온다', 'rm -f /srv/lab/out.txt; sh /srv/lab/batch.sh >/dev/null 2>&1; [ "$(cat /srv/lab/out.txt 2>/dev/null)" = "report-$(cat /var/lib/.lab/token)" ]'),
            chk('kim 의 예전 로그 줄이 남아 있다', 'grep -qx "kim-line-$(cat /var/lib/.lab/token)" /srv/lab/spool/app.log'),
            chk('폴더 모드와 원본 파일은 그대로다', '[ "$(stat -c %a /srv/lab/spool)" = 1777 ] && cd /srv/lab && md5sum -c --quiet /var/lib/.lab/md5 >/dev/null 2>&1'),
            chk('latest 는 같은 보고서를 가리키는 링크다', '[ -L /srv/lab/spool/latest ] && [ "$(readlink -f /srv/lab/spool/latest)" = /srv/lab/data/report.txt ]'),
            chk('kim 도 계속 로그에 쓸 수 있다', 'runuser -u kim -- sh -c ": >> /srv/lab/spool/app.log" 2>/dev/null')])
# 2
b.nt('strace 로그에서 진짜로 막힌 파일 하나 고르기',
     '앱 시작 스크립트를 일반 계정 `kim` 으로 돌리면(`runuser -u kim -- sh /srv/lab/app/start.sh`) `startup failed (code 3)` 만 나오고 이유는 알려 주지 않습니다. 다른 서버에서 `strace -f` 로 같은 시작 과정을 떠 둔 로그가 `/srv/lab/trace/start.strace` 에 있습니다(이 샌드박스에는 strace 가 없습니다). 로그에는 "원래 없어도 되는 파일을 찾다 실패한 줄" 같은 흔한 노이즈도 섞여 있습니다.\n\n1. 앱을 **실제로 끝내게 만든** 실패 한 줄의 파일 경로를 `/tmp/blocker.txt` 에 적으세요.\n2. kim 으로 스크립트가 `started` 를 찍고 끝나게 고치세요. 비밀 파일을 다른 사용자에게 열면 안 되고, 시작 스크립트와 설정 파일은 그대로 둡니다.',
     '실패(`-1`)가 찍힌 줄은 여러 개입니다. 오류 이름이 무엇인지, 그 실패 뒤에 프로그램이 계속 진행했는지 끝났는지를 읽으세요. 이 로그에서 "없다"와 "권한 없다"를 가르는 이름은 `ENOENT` 와 `EACCES` 입니다.',
     "cat /srv/lab/trace/start.strace                    # -1 이 붙은 줄만 골라 읽는다\ngrep -n -- '= -1' /srv/lab/trace/start.strace\necho /srv/lab/app/secrets/db.pass > /tmp/blocker.txt\nchown kim /srv/lab/app/secrets/db.pass\nrunuser -u kim -- sh /srv/lab/app/start.sh\n\n# ENOENT 는 선택 파일(local.conf, override.conf, locale)이라 계속 진행한다. .apprc 의 EACCES 도 뒤에 계속 읽기 때문에 노이즈다. 마지막으로 write(오류 메시지)와 exit_group 바로 앞에서 EACCES 가 난 db.pass 가 원인이다",
     SET2, [chk('앱을 끝낸 파일 경로를 적었다', '[ "$(tr -d "[:space:]" < /tmp/blocker.txt 2>/dev/null)" = /srv/lab/app/secrets/db.pass ]'),
            chk('kim 으로 시작 스크립트가 끝까지 돈다', 'runuser -u kim -- sh /srv/lab/app/start.sh >/tmp/.lab-o 2>&1; r=$?; grep -qx started /tmp/.lab-o; g=$?; rm -f /tmp/.lab-o; [ $r = 0 ] && [ $g = 0 ]'),
            chk('비밀 파일은 다른 사용자에게 열리지 않았고 내용도 그대로다', 'case "$(stat -c %a /srv/lab/app/secrets/db.pass)" in *0) ;; *) exit 1;; esac; [ "$(cat /srv/lab/app/secrets/db.pass)" = "db-$(cat /var/lib/.lab/token)" ]'),
            chk('시작 스크립트와 설정은 그대로이고 아무나 쓰는 파일이 없다', 'cd /srv/lab/app && md5sum -c --quiet /var/lib/.lab/md5 >/dev/null 2>&1 && [ -z "$(find /srv/lab/app -perm -0002 ! -type l)" ]')])
# 3
b.nt('sysctl 이 못 찾는 오타 키만 고치기',
     '이전 담당자가 옮겨 적은 커널 설정 파일 `/srv/lab/tuning.conf` 가 있습니다. 이 파일을 커널에 적용하려 하면 몇몇 줄에서 "그런 설정이 없다"는 오류가 납니다(이 샌드박스는 `/proc/sys` 가 읽기 전용이라 값은 실제로 바뀌지 않고, 키가 있는지만 알 수 있습니다). 키 이름에 **오타가 있는 줄만** 올바른 이름으로 고치세요.\n\n- 값과 줄 순서, 주석, 빈 줄은 그대로 두세요. 오류가 나는 줄을 지우거나 오류를 무시하게 바꾸는 방식은 안 됩니다.\n- 오타가 없는 줄은 건드리지 마세요. (점 `.` 대신 `/` 로 쓴 키도 올바른 형식입니다)',
     '커널 설정 파일을 읽어 적용해 보는 방식이 있고, 오류 메시지가 어떤 `/proc/sys` 경로를 못 찾는지 알려 줍니다(`sysctl --help`). 고친 뒤 다시 돌려 같은 오류가 사라졌는지 확인하세요.',
     "sysctl -p /srv/lab/tuning.conf 2>&1 | grep 'cannot stat'\nsed -i 's/^net.ipv4.tcp_syncookie /net.ipv4.tcp_syncookies /;s/^fs.inotfy./fs.inotify./;s/^vm.dirty_rato /vm.dirty_ratio /' /srv/lab/tuning.conf\nsysctl -p /srv/lab/tuning.conf 2>&1 | grep -c 'cannot stat'\n\n# cannot stat /proc/sys/... 는 그 키가 커널에 없다는 뜻이다. 올바른 키의 Read-only file system 메시지는 이 샌드박스 한계라 정상이다",
     SET3, [chk('파일의 키가 모두 실제로 있다', 'grep -vE "^[[:space:]]*(#|$)" /srv/lab/tuning.conf | sed "s/^[[:space:]]*//;s/[[:space:]]*=.*//" | tr / . > /tmp/.lab-k; [ -s /tmp/.lab-k ] && while read k; do [ -e /proc/sys/$(echo $k | tr . /) ] || { rm -f /tmp/.lab-k; exit 1; }; done < /tmp/.lab-k; r=$?; rm -f /tmp/.lab-k; exit $r'),
            chk('줄 순서와 올바른 키 이름이 맞다', 'grep -vE "^[[:space:]]*(#|$)" /srv/lab/tuning.conf | sed "s/^[[:space:]]*//;s/[[:space:]]*=.*//" | tr / . > /tmp/.lab-k; cmp -s /tmp/.lab-k /var/lib/.lab/keys.exp; r=$?; rm -f /tmp/.lab-k; exit $r'),
            chk('값은 그대로다', 'grep -vE "^[[:space:]]*(#|$)" /srv/lab/tuning.conf | sed "s/^[^=]*=[[:space:]]*//;s/[[:space:]]*$//" > /tmp/.lab-v; cmp -s /tmp/.lab-v /var/lib/.lab/vals.exp; r=$?; rm -f /tmp/.lab-v; exit $r'),
            chk('주석과 빈 줄은 그대로다', 'grep -E "^[[:space:]]*(#|$)" /srv/lab/tuning.conf > /tmp/.lab-c; cmp -s /tmp/.lab-c /var/lib/.lab/comments.exp; r=$?; rm -f /tmp/.lab-c; exit $r')])
# 4
b.nt('sed -i 가 busy 라며 거부하는 hosts 파일',
     '서버 이전이 끝나서 `/etc/hosts` 에서 **`old-db` 가 들어 있는 줄 하나**(`192.0.2.77`)를 지우려 합니다. 다른 줄(특히 `new-db` 줄)은 모두 그대로여야 합니다. 그런데 평소처럼 줄을 지우는 방법을 쓰면 파일을 바꾸지 못하고 오류가 납니다. 원인을 읽고, `/etc/hosts` 에서 그 줄만 지우세요.',
     '오류 메시지의 "busy" 가 단서입니다. 이 파일이 일반 파일과 어떻게 놓여 있는지 마운트 정보로 볼 수 있는 도구가 있습니다(`--help`). 파일을 통째로 바꿔치지 말고 같은 파일의 내용만 바꾸는 방법을 찾으세요.',
     "sed -i '/old-db/d' /etc/hosts        # Device or resource busy\nfindmnt -T /etc/hosts                 # 컨테이너에 파일 하나만 bind mount 되어 있다\ngrep -v 'old-db' /etc/hosts > /tmp/h.new\ncat /tmp/h.new > /etc/hosts\nrm -f /tmp/h.new\n\n# sed -i 는 임시 파일을 만들어 이름을 바꿔 치우는데(rename), 마운트 지점인 파일은 이름을 바꿔 치울 수 없다. cat > 는 같은 파일의 내용만 덮어쓰기 때문에 된다",
     SET4, [chk('old-db 줄이 사라졌다', '! grep -qE "old-db|192\\.0\\.2\\.77" /etc/hosts'),
            chk('나머지 줄은 그대로다', 'grep -v "old-db" /var/lib/.lab/hosts.before > /tmp/.lab-exp; cmp -s /tmp/.lab-exp /etc/hosts; r=$?; rm -f /tmp/.lab-exp; exit $r'),
            chk('new-db 줄이 남아 있다', 'grep -qE "^192\\.0\\.2\\.78[[:space:]]+new-db$" /etc/hosts')])
# 5
b.nt('돌고 있는 워커 중 umask 가 문제인 하나만 고쳐 재시작',
     '워커 셋(`a`, `b`, `c`)이 `sh /srv/lab/worker.sh 이름` 으로 돌며 `/srv/lab/out/` 에 파일을 계속 만듭니다. 각 워커의 설정은 `/srv/lab/conf/worker-이름.conf` 에 있고, 시작할 때 한 번 읽는 값(`UMASK`)으로 새 파일의 권한이 정해집니다. 설정 파일이 지금 돌고 있는 상태와 같다고 믿지는 마세요. 팀원들이 "한 워커의 파일만 그룹이 읽지 못한다"고 합니다. PID 는 `/srv/lab/run/이름.pid` 에 있습니다.\n\n문제의 워커 **하나만** 찾아, 새 파일을 소유 그룹이 읽을 수 있고 아무나 쓰지는 못하게 해서 같은 방식(`sh /srv/lab/worker.sh 이름`)으로 다시 띄우세요. (설정이 맞지 않으면 고치세요) 나머지 둘은 건드리지 마세요(재시작도 안 됩니다).',
     '설정 파일이 아니라 돌고 있는 프로세스가 지금 쓰는 마스크를 읽어야 합니다. 프로세스 상태 파일(`/proc/PID/status`)에 줄이 있습니다. 설정을 바꿔도 떠 있는 프로세스는 그대로입니다.',
     "for n in a b c; do p=$(cat /srv/lab/run/$n.pid); echo $n $(awk '/^Umask/{print $2}' /proc/$p/status); done\nfor n in a b c; do\n  p=$(cat /srv/lab/run/$n.pid)\n  if [ \"$(awk '/^Umask/{print $2}' /proc/$p/status)\" = 0077 ]; then\n    kill $p\n    echo UMASK=027 > /srv/lab/conf/worker-$n.conf\n    setsid sh /srv/lab/worker.sh $n </dev/null >/dev/null 2>&1 &\n  fi\ndone\n\n# 문제 워커의 설정은 이미 027 이고 정상 워커 하나의 설정이 077 이라, 설정 파일만 보면 엉뚱한 워커를 고른다. 0077 은 소유자 말고는 아무 권한도 주지 않아 파일이 600 이 된다. 027 이면 640(그룹 읽기, 기타 없음). 설정만 고치면 돌고 있는 프로세스는 옛 값을 계속 쓴다",
     SET5, [chk('문제 워커가 새 프로세스로 하나만 돌고 있다',
                'B=$(cat /var/lib/.lab/bad); O=$(cat /var/lib/.lab/pid-$B); N=; c=0\nfor d in /proc/[0-9]*; do x=$(tr "\\0" " " < $d/cmdline 2>/dev/null); case "$x" in *"/srv/lab/worker.sh $B ") grep -q "^State:.*[ZT]" $d/status && continue; N=${d#/proc/}; c=$((c+1));; esac; done\n[ $c -eq 1 ] && [ "$N" != "$O" ]'),
            chk('새 워커의 umask 는 그룹 읽기를 허용하고 아무나 쓰지 못한다',
                'B=$(cat /var/lib/.lab/bad); N=\nfor d in /proc/[0-9]*; do x=$(tr "\\0" " " < $d/cmdline 2>/dev/null); case "$x" in *"/srv/lab/worker.sh $B ") grep -q "^State:.*[ZT]" $d/status && continue; N=${d#/proc/};; esac; done\n[ -n "$N" ] || exit 1; v=$(awk "/^Umask/{print \\$2}" /proc/$N/status); g=$(printf %s "$v" | cut -c3); o=$(printf %s "$v" | cut -c4); [ $((g & 4)) = 0 ] && [ $((o & 2)) = 2 ]'),
            chk('다른 워커 둘은 같은 프로세스로 계속 돈다',
                'B=$(cat /var/lib/.lab/bad); for n in a b c; do [ $n = $B ] && continue; o=$(cat /var/lib/.lab/pid-$n); [ -d /proc/$o ] && ! grep -q "^State:.*[ZT]" /proc/$o/status && [ "$(cat /srv/lab/run/$n.pid)" = "$o" ] || exit 1; done')])
# 6
b.nt('cgroup 메모리 기록에서 OOM 으로 죽은 서비스와 한도에 가까운 서비스 가리기',
     '컨테이너 서비스 네 개(`web`, `api`, `batch`, `cache`)의 cgroup v2 메모리 정보를 떠 놓은 폴더가 `/srv/lab/cg/서비스이름/` 에 있습니다(`memory.max`, `memory.current`, `memory.events`, 실제 파일과 같은 모양입니다). 메모리 점검을 해 달라는 요청이 왔습니다.\n\n1. 메모리 부족으로 **프로세스가 실제로 죽임을 당한 적이 있는** 서비스 이름을 한 줄에 하나씩 `/tmp/oomkilled.txt` 에 저장하세요.\n2. 한도가 숫자로 정해져 있고 현재 사용량이 한도의 **90% 이상**인 서비스를 `이름 사용률` 모양(예: `web 93`, 사용률은 소수점 아래를 버린 정수 퍼센트)으로 한 줄씩 `/tmp/nearlimit.txt` 에 저장하세요. 한도가 없는 서비스는 쓰지 않습니다.',
     '`memory.events` 의 여러 카운터는 뜻이 다릅니다. 한도에 닿은 횟수와 프로세스를 실제로 죽인 횟수를 구별하세요. `memory.max` 에 숫자 대신 글자가 적힌 서비스는 한도가 없다는 뜻입니다.',
     "cd /srv/lab/cg\ngrep . */memory.events | head -20\nfor n in web api batch cache; do awk -v n=$n '/^oom_kill/{k=$2} END{if (k > 0) print n}' $n/memory.events; done > /tmp/oomkilled.txt\nfor n in web api batch cache; do m=$(cat $n/memory.max); c=$(cat $n/memory.current); [ \"$m\" = max ] && continue; [ $((c * 10)) -ge $((m * 9)) ] && echo \"$n $((c * 100 / m))\"; done > /tmp/nearlimit.txt\n\n# memory.events 의 max 는 한도에 닿아 회수를 시도한 횟수, oom 은 한도 때문에 OOM 상황에 들어간 횟수, oom_kill 은 실제로 죽은 프로세스 수다. 한도가 max 인 서비스는 사용량이 커도 대상이 아니다",
     SET6, [chk('프로세스가 죽은 서비스만 골랐다',
                'for n in web api batch cache; do awk -v n=$n "/^oom_kill/{k=\\$2} END{if (k > 0) print n}" /var/lib/.lab/cg/$n/memory.events; done | sort > /tmp/.lab-exp; sed "s/[[:space:]]//g" /tmp/oomkilled.txt 2>/dev/null | grep . | sort > /tmp/.lab-got; [ -s /tmp/.lab-exp ] && cmp -s /tmp/.lab-exp /tmp/.lab-got; r=$?; rm -f /tmp/.lab-exp /tmp/.lab-got; exit $r'),
            chk('한도의 90% 이상 쓰는 서비스와 사용률이 맞다',
                'for n in web api batch cache; do m=$(cat /var/lib/.lab/cg/$n/memory.max); c=$(cat /var/lib/.lab/cg/$n/memory.current); [ "$m" = max ] && continue; [ $((c * 10)) -ge $((m * 9)) ] && echo "$n $((c * 100 / m))"; done | sort > /tmp/.lab-exp; sed "s/[[:space:]]\\+/ /g;s/ \\$//" /tmp/nearlimit.txt 2>/dev/null | grep . | sort > /tmp/.lab-got; [ -s /tmp/.lab-exp ] && cmp -s /tmp/.lab-exp /tmp/.lab-got; r=$?; rm -f /tmp/.lab-exp /tmp/.lab-got; exit $r')])
# 7
b.nt('tainted 값의 비트를 풀어 지원이 어려운 서버 가리기',
     '`/srv/lab/tainted.txt` 에 서버 여섯 대의 `/proc/sys/kernel/tainted` 값이 적혀 있습니다. 이 값은 "커널이 믿을 수 없는 상태가 된 이유"를 비트마다 하나씩 켜는 합입니다. 그중 이번 점검에서 보는 비트는 둘입니다.\n\n- 0번 비트(값 1): 독점(proprietary) 모듈이 올라갔다\n- 13번 비트(값 8192): 서명 없는(unsigned) 모듈이 올라갔다\n\n(12번 비트인 외부(out-of-tree) 모듈은 이번에는 보지 않습니다.) **둘 중 하나라도 켜진** 서버의 이름을 한 줄에 하나씩 정렬해 `/tmp/tainted-servers.txt` 에 저장하세요. `#` 줄은 설명입니다.',
     '십진수를 2진 비트로 나눠 보는 방법이 필요합니다. 쉘의 산술 안에서 비트를 옮기고 겹쳐 비교하는 연산자가 있습니다. 값이 8192 와 1 을 모두 더한 것처럼 합으로 되어 있다는 점을 떠올리세요.',
     "cat /srv/lab/tainted.txt\ngrep -v '^#' /srv/lab/tainted.txt | while read n v; do\n  [ $(( (v & 1) | ((v >> 13) & 1) )) = 1 ] && echo $n\ndone | sort > /tmp/tainted-servers.txt\ncat /tmp/tainted-servers.txt\n\n# v & 1 은 0번 비트, (v >> 13) & 1 은 13번 비트. 4096(12번)이나 512(9번 경고) 같은 값은 둘이 아니므로 제외. 4097 처럼 합이면 0번이 켜져 포함",
     SET7, [chk('목록을 저장했다', '[ -s /tmp/tainted-servers.txt ]'),
            chk('두 비트 중 하나라도 켜진 서버만 정확히 골랐다', TRUTH7 + '[ -s /tmp/.lab-exp ] && cmp -s /tmp/.lab-exp /tmp/.lab-got; r=$?; rm -f /tmp/.lab-exp /tmp/.lab-got; exit $r')])
# 8
b.choice('일반 계정이 남의 파일에 하드 링크를 못 만들 때', '일반 계정 `kim` 이 루트 소유 파일 `/etc/shadow`(모드 `640`)에 하드 링크를 만들려고 `ln /etc/shadow /home/kim/s` 를 했더니 `Operation not permitted` 가 나왔습니다. 두 경로는 같은 파일시스템입니다. 이 거부의 이유로 알맞은 것은?', '링크를 만드는 사람이 대상 파일과 어떤 관계인지를 따지는 커널 설정이 있습니다.',
         ['폴더 `/home/kim` 에 sticky 비트가 붙어 있어서 새 이름을 못 만든다', '자기 파일도 아니고 읽기·쓰기도 못 하는 파일이라 커널 보호가 막는다', '하드 링크는 같은 사용자가 소유한 파일끼리만 만들 수 있는 파일시스템 규칙이다', '`/etc/shadow` 는 링크 수가 1 로 고정된 특수 파일이라 링크를 허용하지 않는다'], 1,
         '`fs.protected_hardlinks` 가 1 이면 사용자는 자기가 소유하지 않은 파일이거나 읽기·쓰기 권한이 모두 없는 파일에는 하드 링크를 만들 수 없습니다(잘못된 링크로 권한 있는 파일을 붙잡아 두는 공격을 막습니다). 이 규칙은 파일시스템이 아니라 커널 설정이고, 홈 폴더의 sticky 비트와는 관계가 없습니다. 링크 수가 1 로 고정된 특수 파일은 없습니다.')
# 9
b.fill('돌고 있는 프로세스의 마스크 줄', '돌고 있는 프로세스가 새 파일을 만들 때 쓰는 **권한 마스크**(예: `0027`)가 `/proc/1234/status` 의 어느 줄에 적혀 있는지 읽으려 합니다. 빈칸을 채우세요.', '줄 이름은 이 권한 마스크를 부르는 이름과 같습니다.',
       'grep ^{0}: /proc/1234/status', ['Umask', 'Mode', 'Perm', 'Uid', 'CapEff'], [0],
       '`Umask` 줄이 그 프로세스의 현재 마스크입니다(리눅스 4.7 이상). `Mode`·`Perm` 이라는 줄은 없고, `Uid` 는 사용자 번호 네 칸, `CapEff` 는 capability 비트입니다.')
# 10
b.order('sticky 폴더에서 루트가 거부될 때 풀어 가는 순서', '공유 폴더(sticky, `1777`)에서 루트의 쓰기가 `Permission denied` 로 막혔는데 파일 모드는 `666` 입니다. 먼저 증상을 직접 재현해야 하고, 고치기 전에 원인을 모두 확인합니다. 커널 설정 값은 파일과 폴더를 살펴본 다음에 읽고, 고쳤다는 확인은 맨 마지막입니다. 순서대로 놓으세요.', '막힌 이유를 짐작하기 전에 상황을 눈으로 확인하고, 마지막에 같은 시도를 다시 합니다.',
        ['같은 쓰기를 다시 시도해 성공하는지 확인한다', '파일의 소유자를 쓰는 쪽과 같게 바꾼다', '쓰기를 시도해 `Permission denied` 가 나는 것을 먼저 재현한다', '`ls -l` 과 `ls -ld` 로 파일의 소유자와 폴더의 sticky 비트를 본다', '`/proc/sys/fs/protected_regular` 값을 읽어 보호 규칙이 켜져 있는지 본다'], [2, 3, 4, 1, 0],
        '재현 → 파일·폴더 살피기(소유자와 sticky) → 커널 설정 읽기 → 소유자 바꿔 고치기 → 다시 시도해 확인 순서입니다. 보호 규칙은 sticky 이면서 아무나 쓰는 폴더에서 폴더 주인도 따르는 사람도 아닌 사용자의 파일을 열 때 작동하므로 소유자와 폴더 모드를 먼저 봐야 설정 값의 뜻이 읽힙니다.')

if __name__ == '__main__':
    preview(b)
