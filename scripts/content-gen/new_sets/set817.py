import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 817: 단원 59(권한·진단·커널 설정 읽기)의 네 번째 짝 실습. 실제 PAM 스택(su)과 실제 프로세스·커널 값을 읽고 결론을 내려 고친다.
# 비교한 기존 세트(리눅스 terminal 전체 + 형제 세트 641~815): 681(limits.d 를 가짜 파서로 검증·cap_net_raw 서비스 끄기·prlimit 로 돌고 있는 프로세스 한도 올리기),
#   711(sysctl.d 승자 파일을 읽어 적기·noexec·묵은 그룹·파일 capability getcap·UID/EUID·listen 백로그), 729(sysctl 오타 키·프로세스 umask·sticky 보호 규칙),
#   761(UMASK·pam_wheel su 제한·faillock·파일 capability 한 개 order), 543(setfacl·setgid·sticky 만들기), 550(sysctl.d 파일 쓰기 기본), 796(setpriv 로 보조 그룹 정리),
#   709(fd 누수 프로세스), 733(setuid 복원), 661·688(권한 문자열·모드 정리), 652(umask 스크립트), 565(ESTABLISHED 임시 포트 읽기), 548(ulimit -n 재현).
# 새 각도:
#   1) 실제 pam_limits(su 로그인)에서 user·@group·* 규칙이 어떻게 겹치는지: 그룹 hard 가 개인 soft 를 눌러 버린다 → 개인 hard 도 함께 적기 (681 은 파서 검증, 파일 쓰기 형식만)
#   2) pam_access 는 첫 일치가 이긴다: 거부 규칙이 허용 예외 위에 있어 예외가 죽는다 → 실제 su 로 5명을 시험 (761 은 pam_wheel 그룹 제한, 여기는 access.conf 순서·EXCEPT 위치)
#   3) sysctl.d 에 내 값을 쓰되 /run 파일과 /etc/sysctl.conf(항상 맨 마지막)에 지지 않게: 실제 sysctl --system 적용 순서를 따라가 최종 값으로 채점 (711 은 승자 파일을 읽어 적기, 550 은 충돌 없는 파일 쓰기)
#   4) 서비스를 root 가 아닌 계정으로, capability 하나(chown)만 앰비언트로 물려 다시 띄우기 (681 은 읽고 끄기, 711 은 파일 capability 회수, 761 은 order 문제)
#   5) 폴더 쓰기 권한·sticky 로 "지울 수 있는 파일"을 가리기: 복사본에서 일반 계정으로 실제 삭제해 보기 (711 은 파일을 "쓸 수 있나", 543 은 폴더 만들기)
#   6) 커널 임시 포트 범위(ip_local_port_range)와 서비스 포트·포트 범위의 겹침 읽기 (565 는 연결 하나의 임시 포트, 701 은 k8s 쪽 설정)
#   7) 계정별 프로세스 수 한도(Max processes): 한도는 프로세스마다 보이지만 세는 것은 그 UID 의 전체 프로세스 → 이미 한도에 닿은 계정 가리기 (709 는 fd, 681 은 nofile)
# 샌드박스 한계: /proc/sys 는 읽기 전용(sysctl -w 불가)이라 커널 값은 읽기와 파일 순서 추적으로만 다룬다. root 에는 CAP_SYS_RESOURCE 가 없어 남의 프로세스 한도는 바꿀 수 없다
#   (프로세스를 띄울 때 걸어야 한다). su·runuser 는 PAM 을 실제로 거치므로 7개 중 1·2 는 진짜 PAM 동작으로 채점한다. 학습자는 root (etude-linux, Ubuntu 22.04).
# 채점 규칙: 체크는 항상 실제 상태(su 결과, /proc 값, sysctl --system 순서)에서 다시 계산하고, 읽을 수 있는 기준 파일은 쓰지 않는다. 숨김 폴더 /var/lib/.lab 에는 정답이 아니라 원본 해시·프로세스 목록만 둔다.

CLEAN = r'''
pkill -9 -u 7101,7102,7103,7104 2>/dev/null
for f in /srv/lab/run/worker.pid; do [ -f $f ] && kill -9 $(cat $f) 2>/dev/null; done
pkill -9 -f '^(/bin/)?sh /srv/lab/worker.sh' 2>/dev/null
sleep 0.3
for u in kim lee park cho sub dana dev1 dev2 svc webuser ingest report mailer exporter; do userdel -r $u >/dev/null 2>&1; done
for g in batch contractors dev; do groupdel $g >/dev/null 2>&1; done
rm -rf /srv/lab /var/lib/.lab /tmp/deletable.txt /tmp/atrisk.txt /tmp/blocked.txt /tmp/.chk /tmp/.chk.* /tmp/.sc-* /tmp/.lab-*
rm -f /etc/security/limits.d/9*.conf /etc/security/limits.d/1*.conf /etc/security/limits.d/2*.conf
sed -i '/pam_access.so/d' /etc/pam.d/su; : > /etc/security/access.conf
for f in /etc/sysctl.d/[2-9]*.conf /run/sysctl.d/*.conf; do [ -e "$f" ] && rm -f "$f"; done
sed -i '/^# lab-begin/,/^# lab-end/d' /etc/sysctl.conf
mkdir -p /srv/lab/run /var/lib/.lab
'''

# ---------- 1 pam_limits 겹침
LIM = CLEAN + r'''
groupadd batch; useradd -m -G batch kim; useradd -m -G batch lee; useradd -m park
printf '* soft nofile 1024\n* hard nofile 4096\n' > /etc/security/limits.d/10-defaults.conf
printf '@batch - nofile 2048\n' > /etc/security/limits.d/20-batch.conf
printf 'kim soft nofile 8192\n' > /etc/security/limits.d/90-kim.conf
md5sum /etc/pam.d/su /etc/pam.d/common-session /etc/security/limits.d/10-defaults.conf /etc/security/limits.d/20-batch.conf > /var/lib/.lab/md5
'''

# ---------- 2 pam_access 첫 일치
ACC = CLEAN + r'''
groupadd contractors
useradd -m -G contractors kim; useradd -m -G contractors lee; useradd -m -G contractors sub; useradd -m cho; useradd -m dana
echo 'account required pam_access.so' >> /etc/pam.d/su
printf '# 접근 규칙: 권한 : 대상 : 출처 (위에서부터 처음 맞는 줄이 적용된다)\n- : contractors : ALL\n+ : kim : ALL\n' > /etc/security/access.conf
md5sum /etc/pam.d/su > /var/lib/.lab/md5
'''

# ---------- 3 sysctl.d
SYS = CLEAN + r'''
mkdir -p /run/sysctl.d
printf 'vm.swappiness = 60\n' > /etc/sysctl.d/30-base.conf
printf '# DB 서버 조정\nvm.swappiness = 30\nvm.max_map_count = 262144\nvm.vfs_cache_pressure = 100\n' > /etc/sysctl.d/60-db.conf
printf '# 튜닝 프로파일이 만든 파일\nvm.vfs_cache_pressure = 150\n' > /run/sysctl.d/70-profile.conf
printf '# lab-begin\nvm.dirty_ratio = 40\n# lab-end\n' >> /etc/sysctl.conf
md5sum /usr/lib/sysctl.d/99-protect-links.conf > /var/lib/.lab/md5
'''

# ---------- 4 앰비언트 capability
CAP = CLEAN + r'''
useradd -r -M svc; useradd -r -M webuser
mkdir -p /srv/lab/spool /srv/lab/run; chown svc /srv/lab/run
cat > /srv/lab/worker.sh <<'EOF'
#!/bin/sh
# 업로드 폴더에 들어온 파일을 웹 서버 계정 소유로 바꿔 주는 작업기
while true; do
  for f in /srv/lab/spool/*.dat; do
    [ -e "$f" ] || continue
    if [ "$(stat -c %U "$f")" != webuser ]; then
      if chown webuser "$f" 2>/dev/null; then echo "ok $f" >> /srv/lab/run/worker.log; else echo "fail $f" >> /srv/lab/run/worker.log; fi
    fi
  done
  sleep 1
done
EOF
chmod 755 /srv/lab/worker.sh
md5sum /srv/lab/worker.sh > /var/lib/.lab/md5
setsid sh /srv/lab/worker.sh </dev/null >/dev/null 2>&1 &
echo $! > /srv/lab/run/worker.pid
sleep 1
'''

# ---------- 5 지울 수 있는 파일
DEL = CLEAN + r'''
groupadd dev; useradd -m -G dev dev1; useradd -m -G dev dev2
T=$(date +%s%N)
mkdir -p /srv/lab/tree; chmod 755 /srv/lab/tree
awk -v seed="$T" 'BEGIN {
  srand(seed % 2147483647)
  split("root dev1 dev2", O, " "); split("root dev", G, " "); split("644 664 600 640 666 444 660 000", M, " ")
  split("root:root:755 root:dev:775 root:root:1777 dev2:dev:1770 dev1:root:700 dev2:dev:750 dev2:dev:770 root:dev:1775", D, " ")
  for (d = 1; d <= 8; d++) {
    split(D[d], p, ":"); dir = "/srv/lab/tree/d" d
    print "mkdir " dir "; chown " p[1] ":" p[2] " " dir "; chmod " p[3] " " dir
    n = 3 + int(rand() * 2)
    for (i = 1; i <= n; i++) {
      f = dir "/f" i ".dat"
      print "echo x > " f "; chown " O[int(rand() * 3) + 1] ":" G[int(rand() * 2) + 1] " " f "; chmod " M[int(rand() * 8) + 1] " " f
    }
  }
  print "mkdir /srv/lab/tree/d7/sub; chmod 755 /srv/lab/tree/d7/sub"
  print "echo x > /srv/lab/tree/d7/sub/g1.dat; chown dev1 /srv/lab/tree/d7/sub/g1.dat"
  print "echo x > /srv/lab/tree/d7/sub/g2.dat; chown dev2 /srv/lab/tree/d7/sub/g2.dat"
  print "for d in /srv/lab/tree/d*; do chmod u+x $d 2>/dev/null; done"
}' | sh
# 모드가 0 인 폴더가 있어도 root 가 만든 다음이라 목록은 정상
find /srv/lab/tree -type f | sort > /var/lib/.lab/manifest
'''

# ---------- 6 임시 포트
EPH = CLEAN + r'''
set -- $(cat /proc/sys/net/ipv4/ip_local_port_range); lo=$1; hi=$2
cat > /srv/lab/services.conf <<EOF
# 서비스  포트(또는 포트 범위)
gateway      443
orders       $((lo-1))
billing      $lo
search       $((lo+1500))
mailer       $hi
audit        $((hi+1))
cache        6379
reports      $((lo-30))-$((lo+30))
metrics      9090
ingest       $((hi-20))-$((hi+20))
sync         $((lo-60))-$((lo-1))
admin        8443
EOF
cp /srv/lab/services.conf /var/lib/.lab/services.conf
'''

# ---------- 7 nproc
NPR = CLEAN + r'''
for pair in ingest:7101 report:7102 mailer:7103 exporter:7104; do useradd -M -u ${pair#*:} ${pair%:*}; done
T=$(date +%s); x=$((T%3)); r=$((T%4))
# 네 가지 모양: (프로세스 수 N, 한도 L)  막힘 = N>=L
#  0: N=L(딱 찬 계정)  1: 수는 많지만 한도가 넉넉  2: 수는 적지만 한도도 작아 막힘  3: 한 칸 남음
spawn() { u=$1; n=$2; l=$3; i=0
  while [ $i -lt $n ]; do
    setpriv --reuid=$u --regid=$u --clear-groups bash -c "ulimit -u $l; exec sleep 7203" </dev/null >/dev/null 2>&1 &
    i=$((i+1))
  done; }
k=0
for u in 7101 7102 7103 7104; do
  case $(( (k + r) % 4 )) in
    0) spawn $u $((5+x)) $((5+x));;
    1) spawn $u $((9+x)) $((40+x));;
    2) spawn $u $((2+x)) $((2+x));;
    3) spawn $u $((6+x)) $((7+x));;
  esac
  k=$((k+1))
done
sleep 1.5
ps -eo pid=,args= | awk '$2=="sleep" && $3=="7203" {print $1}' > /var/lib/.lab/pids
'''

b = SetBuilder(817, '권한과 커널 설정 결론 내기: 겹치는 파일 한도, su 접근 규칙, sysctl 최종 값, 필요한 권한만 물려 띄우기, 지울 수 있는 파일, 임시 포트 겹침, 계정별 프로세스 한도',
               '어려운 실습이에요. 막히면 힌트와 풀이를 보며 따라 해도 완료로 인정돼요. 권한·한도·커널 값은 규칙이 여러 곳에 흩어져 있어 "어느 규칙이 이기는지"를 읽어야 합니다. 여기서는 실제 로그인(su)에서 겹친 파일 한도 규칙을 풀고, su 접근 규칙의 첫 일치 문제를 고치고, 여러 sysctl 파일 중 내 값이 최종으로 이기게 만들고, 서비스를 root 대신 필요한 권한 하나만 가진 계정으로 다시 띄우고, 일반 계정이 지울 수 있는 파일을 가려내고, 커널 임시 포트 범위와 겹치는 서비스를 찾고, 프로세스 수 한도에 닿은 계정을 읽어 냅니다.',
               'linux', '리눅스', 59, 90, '🔐',
               [{"title": "pam_limits(8)", "url": "https://man7.org/linux/man-pages/man8/pam_limits.8.html"},
                {"title": "pam_access(8)", "url": "https://man7.org/linux/man-pages/man8/pam_access.8.html"},
                {"title": "sysctl.d(5)", "url": "https://man7.org/linux/man-pages/man5/sysctl.d.5.html"},
                {"title": "capabilities(7)", "url": "https://man7.org/linux/man-pages/man7/capabilities.7.html"},
                {"title": "setpriv(1)", "url": "https://man7.org/linux/man-pages/man1/setpriv.1.html"},
                {"title": "ip(7) - ip_local_port_range", "url": "https://man7.org/linux/man-pages/man7/ip.7.html"}], 817)

# 1
b.nt('한도를 올려 적었는데 새 로그인에서는 그대로이거나 낮다',
     '배치 계정 `kim` 의 **열 수 있는 파일 수**를 soft **8192**, hard **16384** 로 올려야 합니다. 이미 `/etc/security/limits.d/90-kim.conf` 에 한 줄 적어 뒀는데 `su -s /bin/sh kim -c \'ulimit -Sn; ulimit -Hn\'` 으로 새로 로그인해 보면 원하는 값이 아닙니다. \n\n추가로 하나 더: 배치 그룹이 아닌 `park` 의 soft 도 **4096** 이어야 합니다(hard 는 지금 값 그대로).\n\n지킬 것: 같은 `batch` 그룹의 `lee` 는 지금 값을 **그대로** 유지하고, `/etc/pam.d` 와 기존 규칙(`10-defaults.conf`, `20-batch.conf`)은 고치지 마세요.',
     '`limits.d` 아래의 파일은 모두 읽혀서 개인(user)·그룹(@group)·전체(*) 규칙이 겹칩니다. 지금 kim 이 받는 두 값을 먼저 `su` 로 확인하고, soft 값과 hard 값이 각각 어느 규칙에서 오는지 따져 보세요.',
     "# 지금 값 확인\nfor u in kim lee park; do echo $u $(su -s /bin/sh $u -c 'ulimit -Sn; ulimit -Hn'); done\ncat /etc/security/limits.d/*.conf\n\n# kim: 그룹 규칙이 soft·hard 를 2048 로 묶고 있어 개인 soft 8192 가 hard 보다 커져 무시된다 → 개인 hard 도 함께 적는다\ncat > /etc/security/limits.d/90-kim.conf <<'EOF'\nkim soft nofile 8192\nkim hard nofile 16384\nEOF\n# park: 그룹이 아니라 * 규칙(hard 4096)을 받으니 soft 만 4096 으로 올리면 된다\ncat > /etc/security/limits.d/91-park.conf <<'EOF'\npark soft nofile 4096\nEOF\nfor u in kim lee park; do echo $u $(su -s /bin/sh $u -c 'ulimit -Sn; ulimit -Hn'); done\n\n# pam_limits 는 같은 항목이면 개인 > 그룹 > * 순으로 우선하고, soft 가 그 시점의 hard 보다 크면 그 줄은 적용되지 않는다. 새 로그인(su·ssh·cron)에만 반영되고 이미 떠 있는 프로세스는 그대로다",
     LIM, [chk('kim 으로 새로 로그인하면 한도가 요구대로다', r'''[ "$(su -s /bin/sh kim -c 'echo $(ulimit -Sn) $(ulimit -Hn)' 2>/dev/null)" = "8192 16384" ]'''),
           chk('park 의 한도가 요구대로다', r'''[ "$(su -s /bin/sh park -c 'echo $(ulimit -Sn) $(ulimit -Hn)' 2>/dev/null)" = "4096 4096" ]'''),
           chk('lee 의 한도는 이전과 같다', r'''[ "$(su -s /bin/sh lee -c 'echo $(ulimit -Sn) $(ulimit -Hn)' 2>/dev/null)" = "2048 2048" ]'''),
           chk('PAM 설정과 기존 기본 규칙 파일은 그대로다', r'''md5sum -c --quiet /var/lib/.lab/md5 >/dev/null 2>&1 && id -nG kim | grep -qw batch && id -nG lee | grep -qw batch''')])
# 2
b.nt('계약직 그룹은 막았는데 팀장 계정까지 su 가 거부된다',
     '`contractors` 그룹(`kim`, `lee`, `sub`)은 이 서버에서 `su` 로 다른 계정이 되지 못하게 `/etc/security/access.conf` 로 막아 두었습니다. 그런데 계약직 팀장인 `kim` 만은 `su` 가 **허용**되어야 합니다. 이미 허용 줄을 적어 두었는데도 `su -s /bin/sh kim -c id` 가 `Permission denied` 입니다. `lee`·`sub` 은 계속 막히고, 계약직이 아닌 `cho`·`dana` 는 계속 허용되어야 합니다.\n\n`/etc/pam.d/su` 와 그룹 구성은 건드리지 마세요(접근 규칙만 고칩니다).',
     'PAM 접근 규칙 파일은 위에서부터 읽다가 **처음으로 맞는 줄**에서 판정이 끝납니다. kim 이 어느 줄에 먼저 걸리는지 보세요. 고친 뒤 다섯 계정을 모두 `su` 로 시험해 보세요.',
     "for u in kim lee sub cho dana; do printf '%s: ' $u; su -s /bin/sh $u -c 'echo ok' 2>&1; done\ncat /etc/security/access.conf\n\n# kim 은 contractors 그룹에도 속해 첫 줄(거부)에 먼저 걸린다. 예외를 거부 줄보다 위로 올린다\ncat > /etc/security/access.conf <<'EOF'\n+ : kim : ALL\n- : contractors : ALL\nEOF\nfor u in kim lee sub cho dana; do printf '%s: ' $u; su -s /bin/sh $u -c 'echo ok' 2>&1; done\n\n# 대안: 거부 줄의 사용자 칸에서 빼기 → \"- : contractors EXCEPT kim : ALL\" (EXCEPT 를 출처 칸 뒤에 붙이면 사용자가 아니라 출처에서 빼므로 효과가 없다). access.conf 에 맞는 줄이 하나도 없으면 허용된다",
     ACC, [chk('kim 은 su 가 된다', r'''[ "$(su -s /bin/sh kim -c 'echo ok' 2>/dev/null)" = ok ]'''),
           chk('lee 와 sub 은 여전히 막힌다', r'''[ "$(su -s /bin/sh lee -c 'echo ok' 2>/dev/null)" != ok ] && [ "$(su -s /bin/sh sub -c 'echo ok' 2>/dev/null)" != ok ]'''),
           chk('cho 와 dana 는 su 가 된다', r'''[ "$(su -s /bin/sh cho -c 'echo ok' 2>/dev/null)" = ok ] && [ "$(su -s /bin/sh dana -c 'echo ok' 2>/dev/null)" = ok ]'''),
           chk('su 의 PAM 설정과 그룹 구성은 그대로다', r'''md5sum -c --quiet /var/lib/.lab/md5 >/dev/null 2>&1 && for u in kim lee sub; do id -nG $u | grep -qw contractors || exit 1; done''')])
# 3
EFF = r'''
sysctl --system 2>&1 | sed -n 's/^\* Applying \(.*\) \.\.\.$/\1/p' > /tmp/.sc-order
eff() { v=; while read -r f; do x=$(awk -v k="$1" '/^[ \t]*[#;]/ {next} {i=index($0,"="); if (i==0) next; kk=substr($0,1,i-1); gsub(/[ \t]/,"",kk); gsub(/\//,".",kk); if (kk==k) {vv=substr($0,i+1); sub(/^[ \t]+/,"",vv); sub(/[ \t\r]+$/,"",vv); r=vv; g=1}} END{if (g) print r}' "$f" 2>/dev/null); [ -n "$x" ] && v=$x; done < /tmp/.sc-order; echo "$v"; }
'''
b.nt('재부팅하면 내 값이 아니라 다른 값이 적용될 것 같다',
     '이 서버는 부팅할 때 `sysctl --system` 처럼 여러 디렉터리의 설정 파일을 모두 읽어 커널 값을 정합니다(이 샌드박스는 `/proc/sys` 가 읽기 전용이라 값이 실제로 바뀌지는 않고, 어느 파일이 최종으로 이기는지만 따라갈 수 있습니다). DB 팀의 요구는 다음과 같습니다.\n\n- `vm.swappiness` = **10**\n- `vm.vfs_cache_pressure` = **50**\n- `vm.dirty_ratio` = **15**\n- `vm.max_map_count` 는 지금 값(262144) 그대로\n\n세 값 모두 **모든 설정 파일을 읽은 뒤의 최종 값**이 위와 같아야 합니다. 이미 있는 파일들 중 필요한 곳만 고치거나 새 파일을 만드세요. `/usr/lib/sysctl.d` 의 파일은 건드리지 마세요.',
     '`sysctl --system` 은 어느 파일을 어떤 순서로 읽는지 한 줄씩 알려 줍니다. 세 키 각각에 대해 마지막으로 값을 적는 파일이 어디인지 따져 보면, 새 파일 하나로 해결되지 않는 키가 있습니다.',
     "sysctl --system 2>&1 | grep Applying | grep -v '/10-'\ngrep -H -E '^(vm.swappiness|vm.vfs_cache_pressure|vm.dirty_ratio)' /etc/sysctl.d/*.conf /run/sysctl.d/*.conf /usr/lib/sysctl.d/*.conf /etc/sysctl.conf\n\n# 이름 순으로 읽히므로 /run 의 70-profile.conf 보다 뒤인 90 번대 이름으로 두 값을 쓰고, /etc/sysctl.conf 는 항상 맨 마지막이라 거기 있는 값은 직접 고친다\ncat > /etc/sysctl.d/90-db.conf <<'EOF'\nvm.swappiness = 10\nvm.vfs_cache_pressure = 50\nEOF\nsed -i 's/^vm.dirty_ratio.*/vm.dirty_ratio = 15/' /etc/sysctl.conf\nsysctl --system 2>&1 | grep Applying | tail -n 4\n\n# 파일은 디렉터리와 상관없이 이름 순으로 적용되고(같은 이름이면 /etc > /run > /usr/lib 중 하나만), /etc/sysctl.conf 가 마지막이다",
     SYS, [chk('vm.swappiness 의 최종 값이 요구와 같다', EFF + r'''[ "$(eff vm.swappiness)" = 10 ]; r=$?; rm -f /tmp/.sc-order; exit $r'''),
           chk('vm.vfs_cache_pressure 의 최종 값이 요구와 같다', EFF + r'''[ "$(eff vm.vfs_cache_pressure)" = 50 ]; r=$?; rm -f /tmp/.sc-order; exit $r'''),
           chk('vm.dirty_ratio 의 최종 값이 요구와 같다', EFF + r'''[ "$(eff vm.dirty_ratio)" = 15 ]; r=$?; rm -f /tmp/.sc-order; exit $r'''),
           chk('max_map_count 와 시스템 파일은 그대로다', EFF + r'''[ "$(eff vm.max_map_count)" = 262144 ] && md5sum -c --quiet /var/lib/.lab/md5 >/dev/null 2>&1; r=$?; rm -f /tmp/.sc-order; exit $r''')])
# 4
MATCH = r'''case "$c" in "sh /srv/lab/worker.sh "|"/bin/sh /srv/lab/worker.sh "|"bash /srv/lab/worker.sh "|"/bin/bash /srv/lab/worker.sh "|"dash /srv/lab/worker.sh "|"/bin/dash /srv/lab/worker.sh "|"/srv/lab/worker.sh ") ;; *) continue;; esac'''
b.nt('업로드 작업기가 root 로 돌고 있다: 필요한 권한만 가진 계정으로 다시 띄우기',
     '`/srv/lab/worker.sh` 는 업로드 폴더 `/srv/lab/spool` 에 들어온 `*.dat` 파일의 소유자를 웹 서버 계정 `webuser` 로 바꿔 주는 작업기입니다. 지금은 **root 로** 돌고 있습니다(PID 는 `/srv/lab/run/worker.pid`). 보안 점검에서 "필요한 것은 파일 소유자를 바꾸는 능력 하나뿐인데 root 전체 권한을 줄 이유가 없다"고 지적됐습니다.\n\n같은 스크립트를 **`svc` 계정**으로, 가진 특별 권한이 **소유자 변경 하나뿐**인 상태로 다시 띄우세요(백그라운드로). 작업기가 새로 들어온 파일의 소유자를 실제로 바꿔야 합니다. 스크립트는 고치지 말고, `chown` 같은 시스템 실행 파일에 권한을 붙이는 방법은 쓰지 마세요. 예전 root 작업기는 끄세요.',
     '계정을 바꾸면 root 의 권한이 모두 사라집니다. 상속(inheritable)과 앰비언트(ambient) 집합에 넣어 둔 권한만 계정을 바꾼 뒤에도, 자식 프로세스(`chown`)까지 남습니다. 뼈대: `setpriv --reuid=svc --regid=svc --clear-groups --inh-caps=+chown --ambient-caps=+chown sh 스크립트` 를 `setsid ... </dev/null >/dev/null 2>&1 &` 로 백그라운드에 띄우세요. 결과는 `/proc/PID/status` 의 Cap 줄로 확인할 수 있습니다.',
     "kill $(cat /srv/lab/run/worker.pid)\nsetsid setpriv --reuid=svc --regid=svc --clear-groups --inh-caps=+chown --ambient-caps=+chown sh /srv/lab/worker.sh </dev/null >/dev/null 2>&1 &\nsleep 2\nP=$(ps -eo pid=,args= | awk '$2==\"sh\" && $3==\"/srv/lab/worker.sh\" {print $1}')\ngrep -E '^(Uid|Cap(Eff|Prm|Inh|Amb|Bnd))' /proc/$P/status\n\n# 일반 계정으로 바꾸면 보통 허용 집합이 비지만, 상속(inh)·앰비언트(amb) 집합에 chown 을 넣어 두면 execve 를 거쳐도 유지되어 자식인 chown 까지 쓸 수 있다.",
     CAP, [chk('작업기가 svc 계정으로만 돌고 있다(root 로 도는 것은 없다)', r'''s=$(id -u svc); n=0
for d in /proc/[0-9]*; do
  c=$(tr '\0' ' ' < $d/cmdline 2>/dev/null)
  ''' + MATCH + r'''
  grep -q '^State:.*[ZT]' $d/status && continue
  [ "$(awk '/^Uid:/{print $2 $3 $4 $5}' $d/status)" = "$s$s$s$s" ] || exit 1
  n=$((n+1))
done
[ $n -ge 1 ]'''),
           chk('작업기가 가진 특별 권한은 소유자 변경 하나뿐이다', r'''n=0
for d in /proc/[0-9]*; do
  c=$(tr '\0' ' ' < $d/cmdline 2>/dev/null)
  ''' + MATCH + r'''
  grep -q '^State:.*[ZT]' $d/status && continue
  [ "$(awk '/^CapEff:/{print $2}' $d/status)" = 0000000000000001 ] || exit 1
  [ "$(awk '/^CapPrm:/{print $2}' $d/status)" = 0000000000000001 ] || exit 1
  n=$((n+1))
done
[ $n -ge 1 ]'''),
           chk('새로 들어온 파일의 소유자가 실제로 바뀐다', r'''f=/srv/lab/spool/t$(date +%s%N).dat; : > $f; chown svc $f; i=0; ok=
while [ $i -lt 8 ]; do [ "$(stat -c %U $f)" = webuser ] && { ok=1; break; }; sleep 0.5; i=$((i+1)); done
rm -f $f; [ -n "$ok" ]'''),
           chk('스크립트는 그대로이고 실행 파일에 붙인 권한도 없다', r'''md5sum -c --quiet /var/lib/.lab/md5 >/dev/null 2>&1 && ! getcap -r /usr/bin /usr/sbin /bin /sbin /usr/local /srv 2>/dev/null | grep -q cap_chown''')])
# 5
b.nt('개발 계정이 지울 수 있는 파일은 어느 것인가',
     '`/srv/lab/tree` 아래 폴더들과 그 속의 파일 `*.dat` 는 소유자·그룹·모드가 제각각입니다. 정리 작업 전에 **`dev1` 계정이 지울 수 있는 파일**만 미리 알고 싶습니다. `dev1` 은 `dev` 그룹 소속입니다. 지울 수 있는 파일의 경로를 `/srv/lab/tree` 기준 상대 경로(예: `d1/f2.dat`)로 한 줄에 하나씩, 정렬해서 `/tmp/deletable.txt` 에 저장하세요. **실제 폴더의 파일은 지우지 마세요**(목록만 만듭니다). 모드가 000 인 파일도 있고, 하위 폴더의 파일도 목록 대상입니다.',
     '파일을 지울 수 있느냐는 파일이 아니라 그 파일이 **들어 있는 폴더**의 권한이 정합니다. 폴더에 붙는 특수 권한도 영향을 줍니다. 눈으로 계산하기 어려우면 폴더째 복사본을 만들어 놓고(소유자·권한 유지) 그 계정으로 직접 지워 보는 방법이 있습니다. 다른 계정으로 한 명령 실행: `runuser -u 계정 -- 명령`',
     "rm -rf /tmp/trial && mkdir /tmp/trial && chmod 755 /tmp/trial\ncp -a /srv/lab/tree /tmp/trial/tree\ncd /tmp/trial/tree\nfind . -type f | sort | while IFS= read -r f; do\n  runuser -u dev1 -- rm -f \"$f\" 2>/dev/null\n  [ -e \"$f\" ] || echo \"${f#./}\"\ndone > /tmp/deletable.txt\ncd /\ncat /tmp/deletable.txt\nrm -rf /tmp/trial\n\n# 지울 수 있으려면 그 폴더에 쓰기(w)+들어가기(x)가 있어야 하고, 폴더에 sticky(t)가 있으면 파일 주인이거나 폴더 주인이어야 한다. 파일 자신의 모드는 상관없다. 복사본은 cp -a 로 소유자·모드·sticky 를 그대로 가져온다",
     DEL, [chk('목록을 저장했다', r'''[ -s /tmp/deletable.txt ]'''),
           chk('dev1 이 지울 수 있는 파일만 정확히 골랐다', r'''rm -rf /tmp/.chk; mkdir /tmp/.chk; chmod 755 /tmp/.chk; cp -a /srv/lab/tree /tmp/.chk/tree
(cd /tmp/.chk/tree; find . -type f | sort | while IFS= read -r f; do runuser -u dev1 -- rm -f "$f" 2>/dev/null; [ -e "$f" ] || echo "${f#./}"; done) > /tmp/.chk.exp
sed 's#^\./##;s/[[:space:]]*$//' /tmp/deletable.txt | grep . | LC_ALL=C sort > /tmp/.chk.got
[ -s /tmp/.chk.exp ] && cmp -s /tmp/.chk.exp /tmp/.chk.got; r=$?; rm -rf /tmp/.chk /tmp/.chk.exp /tmp/.chk.got; exit $r'''),
           chk('실제 폴더의 파일은 그대로다', r'''find /srv/lab/tree -type f | sort | cmp -s - /var/lib/.lab/manifest''')])
# 6
b.nt('서비스가 가끔 Address already in use 로 못 뜬다: 임시 포트와 겹치는 서비스',
     '`/srv/lab/services.conf` 는 서비스별로 쓰는 포트(또는 `시작-끝` 포트 범위)를 적은 목록입니다(`#` 줄은 주석). 일부 서비스가 부팅 직후 가끔 `Address already in use` 로 시작에 실패합니다. 이 서버 커널이 **나가는 연결에 임시로 나눠 주는 포트 범위**와 겹치는 서비스를 모두 찾아 이름만 한 줄에 하나씩, 정렬해서 `/tmp/atrisk.txt` 에 저장하세요. 범위의 양 끝 포트도 그 범위에 **포함**됩니다. 커널 값은 읽기만 합니다.',
     '`/proc/sys` 아래 파일(점을 `/` 로 바꾸면 sysctl 키)에서 임시 포트 범위를 읽을 수 있고, 값은 두 칸입니다. 두 범위 [s,e] 와 [시작,끝] 은 s<=끝 이고 e>=시작 이면 겹칩니다. 단일 포트는 s 와 e 가 같은 경우입니다.',
     "cat /proc/sys/net/ipv4/ip_local_port_range\nset -- $(cat /proc/sys/net/ipv4/ip_local_port_range); lo=$1; hi=$2\ngrep -v '^#' /srv/lab/services.conf | awk -v lo=$lo -v hi=$hi 'NF >= 2 { n = split($2, r, \"-\"); s = r[1] + 0; e = (n > 1 ? r[2] : r[1]) + 0; if (s <= hi && e >= lo) print $1 }' | sort > /tmp/atrisk.txt\ncat /tmp/atrisk.txt\n\n# 범위 [s,e] 가 [lo,hi] 와 겹칠 조건은 s<=hi 이고 e>=lo. (참고: dash 의 read 로 /proc/sys 파일을 바로 읽으면 첫 글자만 읽히는 일이 있어 set -- $(cat 파일) 로 읽었다) 임시 포트로 쓰이는 번호는 서비스가 뜨기 전에 다른 연결이 먼저 차지할 수 있다. 서버 포트는 이 범위 밖에 두거나 ip_local_reserved_ports 로 보호한다",
     EPH, [chk('목록을 저장했다', r'''[ -s /tmp/atrisk.txt ]'''),
           chk('겹치는 서비스만 정확히 골랐다', r'''set -- $(cat /proc/sys/net/ipv4/ip_local_port_range); lo=$1; hi=$2
grep -v '^#' /var/lib/.lab/services.conf | awk -v lo=$lo -v hi=$hi 'NF >= 2 { n = split($2, r, "-"); s = r[1] + 0; e = (n > 1 ? r[2] : r[1]) + 0; if (s <= hi && e >= lo) print $1 }' | LC_ALL=C sort > /tmp/.lab-exp
sed 's/[[:space:]]*$//' /tmp/atrisk.txt | grep . | LC_ALL=C sort > /tmp/.lab-got
[ -s /tmp/.lab-exp ] && cmp -s /tmp/.lab-exp /tmp/.lab-got; r=$?; rm -f /tmp/.lab-exp /tmp/.lab-got; exit $r''')])
# 7
b.nt('배치가 fork 실패로 죽는다: 프로세스 수 한도에 이미 닿은 계정',
     '서비스 계정 `ingest`, `report`, `mailer`, `exporter` 가 각자 `sleep` 프로세스 여럿을 띄워 두고 있습니다. 계정마다 프로세스 **수 한도**(`Max processes`)가 걸려 있어서, 이미 한도에 닿은 계정은 새 프로세스를 만들 수 없고 `fork: Resource temporarily unavailable` 로 실패합니다. **지금 새 프로세스를 하나도 더 만들 수 없는 계정**의 이름을 한 줄에 하나씩, 정렬해서 `/tmp/blocked.txt` 에 저장하세요. 프로세스는 끄지 마세요.',
     '한도는 프로세스의 `/proc/PID/limits` 에서 읽고, 세는 대상은 프로세스 개수가 아니라 **그 계정(UID) 이 가진 프로세스 전체**입니다. 프로세스가 가장 많은 계정이 막힌 계정은 아닐 수 있습니다.',
     "for u in ingest report mailer exporter; do\n  p=$(ps -U $u -o pid= | head -n 1 | tr -d ' ')\n  n=$(ps -U $u -o pid= | wc -l)\n  l=$(awk '/^Max processes/ {print $3}' /proc/$p/limits)\n  echo $u 개수=$n 한도=$l\ndone\nfor u in ingest report mailer exporter; do\n  p=$(ps -U $u -o pid= | head -n 1 | tr -d ' ')\n  n=$(ps -U $u -o pid= | wc -l)\n  l=$(awk '/^Max processes/ {print $3}' /proc/$p/limits)\n  [ \"$n\" -ge \"$l\" ] && echo $u\ndone | sort > /tmp/blocked.txt\ncat /tmp/blocked.txt\n\n# 커널은 새 프로세스를 만들 때 \"그 계정의 현재 프로세스 수 >= 한도\" 이면 거부한다(스레드도 하나로 센다). 한도 칸의 첫 숫자가 soft, 둘째가 hard 이고 보통 둘이 같다",
     NPR, [chk('목록을 저장했다', r'''[ -s /tmp/blocked.txt ]'''),
           chk('막힌 계정만 정확히 골랐다', r''': > /tmp/.lab-exp
for a in ingest report mailer exporter; do
  u=$(id -u $a); n=0; l=
  for d in /proc/[0-9]*; do
    [ "$(awk '/^Uid:/{print $2}' $d/status 2>/dev/null)" = "$u" ] || continue
    n=$((n + $(ls $d/task 2>/dev/null | wc -l)))
    [ -z "$l" ] && l=$(awk '/^Max processes/{print $3}' $d/limits 2>/dev/null)
  done
  [ -n "$l" ] && [ "$l" != unlimited ] && [ "$n" -ge "$l" ] && echo $a >> /tmp/.lab-exp
done
LC_ALL=C sort /tmp/.lab-exp > /tmp/.lab-exp2
sed 's/[[:space:]]*$//' /tmp/blocked.txt | grep . | LC_ALL=C sort > /tmp/.lab-got
[ -s /tmp/.lab-exp2 ] && cmp -s /tmp/.lab-exp2 /tmp/.lab-got; r=$?; rm -f /tmp/.lab-exp /tmp/.lab-exp2 /tmp/.lab-got; exit $r'''),
           chk('프로세스는 하나도 끄지 않았다', r'''[ -s /var/lib/.lab/pids ] && for p in $(cat /var/lib/.lab/pids); do [ -d /proc/$p ] && ! grep -q '^State:.*[ZT]' /proc/$p/status || exit 1; done''')])
# 8
b.choice('NoNewPrivs 가 켜진 프로세스가 setuid 파일을 실행하면', '일반 사용자(uid 1000)의 프로세스에 `no_new_privs` 플래그가 켜져 있습니다(`/proc/PID/status` 의 `NoNewPrivs: 1`). 이 프로세스가 소유자 root 에 setuid 비트가 걸린 실행 파일을 실행하면 어떻게 될까요?',
         '이 플래그의 이름이 "새로운 권한을 얻지 않는다"입니다. 실행(exec) 자체를 막는지, 실행하면서 얻는 것을 막는지 생각해 보세요.',
         ['실행은 되지만 유효 UID 가 root 로 오르지 않고 유지된다', '실행이 거부되어 Operation not permitted 오류로 끝난다', 'setuid 가 정상 적용되어 유효 UID 가 root 가 된다', '파일 소유자와 실행자가 같을 때만 유효 UID 가 오른다'], 0,
         '`no_new_privs` 는 execve 를 거치며 setuid·setgid 비트나 파일 capability 로 권한이 **늘어나는 것**을 막는 플래그입니다. 실행은 막지 않습니다. 실제로 setuid root 로 복사한 `id` 를 시험하면 평소에는 `euid=0(root)` 가 보이지만 이 플래그가 켜진 채 실행하면 uid 만 나오고 euid 가 오르지 않습니다. 이 플래그는 한 번 켜면 자식에게 이어지고 되돌릴 수 없어서, 컨테이너의 `no-new-privileges` 옵션이 이것을 켭니다.')
# 9
b.fill('bash 로 계정당 프로세스 수 한도 보기', '현재 쉘에서 걸려 있는 **사용자당 최대 프로세스 수**(`Max processes`) 한도를 보려고 합니다. bash 의 `ulimit` 에 줄 옵션 글자를 채우세요.', '`help ulimit` 로 옵션 표를 볼 수 있습니다. 파일 수·프로세스 수·CPU 시간 옵션이 서로 다릅니다.',
       'ulimit -{0}', ['u', 'n', 'p', 'l', 't'], [0],
       '`-u` 가 사용자 프로세스 수(`Max processes`)입니다. `-n` 은 열 수 있는 파일 수, `-p` 는 파이프 버퍼 크기, `-l` 은 잠글 수 있는 메모리, `-t` 는 CPU 시간(초)입니다. 참고로 dash(`sh`)의 `ulimit` 에는 `-u` 가 없어 bash 에서 써야 합니다.')
# 10
b.order('PAM 설정을 고칠 때 잠기지 않게 하는 순서', '운영 서버의 PAM 접근 규칙을 고칩니다. 규칙이 틀리면 모든 사용자의 로그인이 막혀 서버에 들어갈 수 없게 될 수 있습니다. 잘못돼도 되돌릴 통로(이미 로그인해 둔 root 세션)는 어떤 작업보다 먼저 확보해 두고, 고치기 전에 원본을 보관하며, 고친 뒤에는 이미 열린 세션이 아니라 **새로 인증하는 방식**으로 결과를 시험하고, 시험이 모두 끝난 뒤에야 통로를 정리합니다. 이 순서에 맞게 놓으세요.', '실수가 나도 서버에 다시 들어갈 수 있는지, 그리고 변경이 실제로 먹혔는지를 어떤 시점에 확인하는지 생각해 보세요.',
        ['규칙 파일을 고친다', '새 로그인(su 등)으로 허용·거부가 의도대로인지 시험한다', '루트 세션을 하나 더 열어 두고 유지한다', '확인이 끝나면 여분의 루트 세션을 닫는다', '고치기 전의 원본 파일을 복사해 보관한다'], [2, 4, 0, 1, 3],
        '이미 열린 루트 세션은 설정을 바꿔도 끊기지 않으므로 잘못 고쳤을 때 되돌릴 수 있는 유일한 통로입니다. 그래서 가장 먼저 확보하고, 그 상태에서 원본을 보관한 뒤 수정합니다. 수정 결과는 이미 인증이 끝난 세션이 아니라 새로 인증을 거치는 su·ssh 로 시험해야 의미가 있고, 모든 시험이 끝난 뒤에야 안전망을 닫습니다.')

b.advanced = True  # 심화: PAM·capability·sysctl 순서 등 중급 이상 (점검 권고, docs/specs/spec_advanced_sets.md)

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    4: '''# 지금 도는 작업기를 끈다
kill $(cat /srv/lab/run/worker.pid)

# 계정을 svc 로 바꾸고, 소유자 변경(chown) 능력 하나만 넘겨 뒤에서 띄운다
setpriv --reuid=svc --regid=svc --clear-groups --inh-caps=+chown --ambient-caps=+chown sh /srv/lab/worker.sh </dev/null >/dev/null 2>&1 &

# 계정과 능력을 확인한다
sleep 1
grep -E '^(Uid|CapEff|CapAmb)' /proc/$(pgrep -f '^sh /srv/lab/worker.sh')/status

# root 에서 일반 계정으로 바뀌면 능력이 모두 사라진다. ambient 에 넣어 둔 것만 남고, 작업기가 부르는 chown 명령까지 이어진다''',
    7: '''# 계정마다 도는 프로세스 수를 센다
ps -eo user | sort | uniq -c

# 계정마다 프로세스 하나를 골라 한도를 본다. 첫 숫자가 지금 적용되는 한도다
for u in ingest report mailer exporter; do
  echo "== $u"
  grep 'Max processes' /proc/$(pgrep -o -u $u)/limits
done

''' + EX + '''# 수가 한도와 같거나 큰 계정을 이름 순으로 적는다
printf '%s\\n' ingest mailer > /tmp/blocked.txt

# 한도는 프로세스 하나가 아니라 그 계정의 전체 수로 센다. 스레드도 하나로 센다''',
    6: '''# 커널이 임시로 나눠 주는 포트 범위와 서비스 목록을 본다
cat /proc/sys/net/ipv4/ip_local_port_range
cat /srv/lab/services.conf

# 32768~60999 안에 드는 서비스를 이름 순으로 적는다. 포트 범위는 한 포트라도 겹치면 넣는다
printf '%s\\n' billing ingest mailer reports search > /tmp/atrisk.txt

# 나가는 연결이 먼저 그 포트를 임시로 쓰고 있으면 서비스가 자리를 잡지 못한다. 포트를 범위 밖으로 옮기거나 ip_local_reserved_ports 에 적어 비워 둔다''',
})

if __name__ == '__main__':
    preview(b)
