import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1377: 스토리지 단원 70 쉬운 실습 — 퀴즈 448(findmnt 로 마운트 살펴보기) 바로 뒤, 실습 1020 앞에 둔다.
# 근거: 2026-12-22 Jiho "계속 하자", "여러분야를 채워도 될듯". 스토리지는 실습 비율(문제 기준)이 35.6% 로 다른 비공개 분야(대부분 47% 이상)보다 낮다.
#   규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조". 퀴즈 448 에서 배운 -T·-D·-R·-s·-t·-o·-n 을 손으로 해 본다.
# 겹침 점검(2026-12-22, 분야 전체 실습 제목 + new_sets·migrations 를 findmnt -T, -D, --df, -R, --submounts, -s, --fstab, -t, --types, --real,
#   "어느 파일시스템", "하위 마운트", "붙지 않은", "안 붙은" 으로 grep):
#   1020 은 findmnt --verify --tab-file 로 fstab 오류를 고치고, 1283 은 mountinfo 의 FSROOT·전파·findmnt -O 를 다룬다(-F 와 -T 를 같이 쓰면 못 찾는다는 것도 거기서 확인).
#   711·729(리눅스 분야)는 findmnt -T 를 noexec 마운트 확인에 한 줄 쓴다. 644(리눅스)는 findmnt 로 루트 파일시스템 종류 하나를 읽는다.
#   여러 경로의 소속 마운트를 -T 로 가리기, -D 로 바이트 단위 사용량, -R 로 umount -R 이 내릴 하위 마운트(이름이 비슷한 형제 마운트 함정),
#   -s 와 지금 마운트를 맞대어 "부팅 때 붙었어야 하는데 안 붙은 것"(noauto·swap 제외), -t 로 디스크 파일시스템만 고르기는 어느 실습에도 없었다.
#   같은 회차 형제 세트: 1376(blkid), 1378(fsck -A·fstab) — 1378 은 fstab 을 fsck 쪽에서 본다.
# 샌드박스 linux(etude-linux, util-linux 2.37.2). 마운트를 못 하므로 1·2 는 이 컨테이너의 진짜 마운트(/etc/hosts 류 bind, /dev/shm, /proc/sys …)를 읽고,
#   채점도 그 자리에서 findmnt·stat -f 로 다시 계산한다(호스트마다 값이 달라도 맞는다). 3~5 는 다른 서버에서 떠 온 모양의 mountinfo·fstab 파일을
#   setup 이 무작위로 만들고 findmnt -F 로 읽는다. python3 는 쓰지 않는다. 기대값은 /var/tmp/.lab_f* (위협 모델 안).
# 확인한 동작(2026-12-22 컨테이너): -T 는 없는 경로에 아무것도 내지 않고 1. -D -b -T /dev/shm 의 SIZE·USED·AVAIL 은 stat -f 의 %b·%f·%a×%S 와 같다.
#   -F mountinfo 에 -R 대상은 마운트 지점과 정확히 같아야 한다(하위 디렉터리를 주면 rc=1). -s -F fstab 은 swap 줄의 TARGET 을 none 으로 보인다.
#   -O nonoauto 는 noauto 가 없는 줄을, -t noswap 은 swap 이 아닌 줄을 고른다. -t ext4,xfs 는 -F 와 함께 된다.

F = '/srv/fm'
PREP = f'set -e\nrm -rf {F} /var/tmp/.lab_f*; mkdir -p {F}\n'


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


def setup(body):
    return put('/var/tmp/.s.sh', PREP + body) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


def same_list(f, lab):
    """빈 줄을 뺀 첫 칸 목록이 기대값과 같다(순서 무관, 중복 없이)"""
    return (f'[ -s {f} ] && [ "$(awk \'NF {{print $1}}\' {f} | sort -u)" = "$(cat /var/tmp/{lab})" ] '
            f'&& [ "$(grep -c . {f})" = "$(grep -c . /var/tmp/{lab})" ]')


b = SetBuilder(1377, 'findmnt 손연습: 경로가 속한 마운트, 바이트로 본 사용량, umount -R 이 내릴 것, 부팅 때 안 붙은 마운트, 디스크 파일시스템만 고르기',
               'findmnt 퀴즈에서 본 옵션을 이 컨테이너의 진짜 마운트와 다른 서버에서 떠 온 mountinfo·fstab 파일에 직접 써 봅니다. '
               '경로마다 어느 파일시스템에 있는지 가리고, 사용량을 바이트로 읽고, 하위 마운트를 빠짐없이 모으고, fstab 과 지금 마운트를 맞대어 봅니다.',
               'linux', '스토리지', 70, 0, '🗺️',
               [{"title": "findmnt(8)", "url": "https://man7.org/linux/man-pages/man8/findmnt.8.html"},
                {"title": "fstab(5)", "url": "https://man7.org/linux/man-pages/man5/fstab.5.html"},
                {"title": "proc(5): /proc/pid/mountinfo", "url": "https://man7.org/linux/man-pages/man5/proc.5.html"}], 1377)
b.use_case = '"디스크가 찼다"는 경로가 실제로 어느 파일시스템인지, 재부팅 뒤 무엇이 안 붙었는지, 내리려는 마운트 아래에 무엇이 걸려 있는지를 findmnt 한 줄로 확인할 수 있어요.'

# ---------------------------------------------------------------- 1 -T
S1 = setup(f'''R=$RANDOM
mkdir -p {F}/data /dev/shm/app-$R
echo x > {F}/data/report-$R.csv; echo x > /dev/shm/app-$R/lock
pool=(/etc/resolv.conf /etc/hosts /proc/sys/vm/swappiness /dev/mqueue /dev/pts/ptmx)
{{ printf '%s\\n' "${{pool[@]}}" | shuf | head -3; echo {F}/data/report-$R.csv; echo /dev/shm/app-$R/lock; }} | shuf > {F}/paths.txt
cp {F}/paths.txt /var/tmp/.lab_f1
''')
A1 = f'{F}/where.txt'
CK1 = (f'[ -s {A1} ] && exp=$(while read p; do echo "$p $(findmnt -n -o TARGET,FSTYPE -T "$p" | awk \'{{print $1, $2}}\')"; done < /var/tmp/.lab_f1 | sort) && '
       f'[ "$(awk \'NF {{print $1, $2, $3}}\' {A1} | sort)" = "$exp" ] && [ "$(grep -c . {A1})" = 5 ]')
b.nt('경로마다 어느 마운트에 있는지 가리기',
     f'모니터링이 `{F}/paths.txt` 의 경로들에서 "디스크 공간 부족" 을 알렸습니다. 공간은 파일시스템 단위로 차므로, 먼저 각 경로가 **어느 마운트에 들어 있는지** 알아야 합니다.\n\n'
     f'경로마다 `{A1}` 에 `경로 마운트지점 파일시스템종류` 로 한 줄씩 적으세요(예: `/var/log/x.log /var/log xfs`). 순서는 상관없습니다.',
     '`findmnt -T 경로` 는 경로가 마운트 지점이 아니어도 그 경로를 품은 마운트를 보여 줍니다. `-n` 은 제목 줄을 빼고, `-o TARGET,FSTYPE` 는 열을 고릅니다. '
     '디렉터리 이름만 보고 짐작하면 bind 마운트된 파일이나 따로 붙은 하위 마운트를 놓칩니다.',
     f"cd {F}; cat paths.txt\n"
     "while read p; do echo \"$p $(findmnt -n -o TARGET,FSTYPE -T \"$p\")\"; done < paths.txt > where.txt\n"
     "cat where.txt\n\n"
     "# 컨테이너의 /etc/hosts·/etc/resolv.conf 는 호스트 파일을 한 장씩 bind 마운트한 것이라 그 파일 자체가 마운트 지점이다\n"
     "# /proc/sys 는 /proc 아래에 읽기 전용으로 따로 붙어 있고, /dev/shm·/dev/mqueue 도 /dev 와 다른 파일시스템이다. 그래서 df 도 경로를 주어 df 경로 로 본다",
     S1,
     [chk('경로마다 마운트 지점과 종류가 맞다', CK1)])

# ---------------------------------------------------------------- 2 -D
S2 = setup(f'''R=$RANDOM; n=$(shuf -n1 -i 7-29)
rm -rf /dev/shm/app-*; mkdir -p /dev/shm/app-$R/cache
dd if=/dev/zero of=/dev/shm/app-$R/cache/blob.bin bs=1M count=$n status=none
echo /dev/shm/app-$R/cache/blob.bin > {F}/path.txt
''')
A2 = f'{F}/usage.txt'
CK2 = ('set -- $(stat -f -c "%b %f %a %S" "$(dirname "$(cat ' + F + '/path.txt)")") && exp="$(($1 * $4)) $((($1 - $2) * $4)) $(($3 * $4))" && '
       f'[ -s {A2} ] && [ "$(grep -c . {A2})" = 1 ] && [ "$(awk \'NF {{print $1, $2, $3}}\' {A2})" = "$exp" ]')
b.nt('바이트 단위로 본 사용량',
     f'`{F}/path.txt` 에 적힌 파일이 든 파일시스템의 **전체 크기, 쓴 양, 남은 양**을 바이트 단위 정수로 `{A2}` 에 `크기 쓴양 남은양` 한 줄로 적으세요. '
     '다른 파일은 만들지 말고 읽기만 하세요(쓰면 값이 바뀝니다).',
     '`findmnt -D` 는 df 처럼 SIZE·USED·AVAIL·USE% 열을 보여 줍니다. 경로가 속한 마운트는 앞 문제처럼 `-T` 로 고르고, '
     '`findmnt -b` 는 크기를 사람이 읽는 단위(M, G) 대신 바이트로 보여 줍니다.',
     f"p=$(cat {F}/path.txt)\nfindmnt -D -T \"$p\"\n"
     f"findmnt -D -b -n -o SIZE,USED,AVAIL -T \"$p\" > {A2}\ncat {A2}\n\n"
     "# -D 는 df 와 같은 statfs 값을 읽는다. 사람용 단위는 반올림되어 스크립트 비교에 쓰기 어렵다. df -B1 경로 도 같은 숫자를 준다\n"
     "# AVAIL 은 일반 사용자가 쓸 수 있는 양이라 ext4 처럼 예약 블록이 있으면 SIZE - USED 보다 작다. tmpfs 는 예약이 없어 둘이 같다",
     S2,
     [chk('크기·쓴 양·남은 양이 맞다', CK2)])

# ---------------------------------------------------------------- 3 -R
S3 = setup(f'''W=$(shuf -n1 -e data media share www files)
c1=$(shuf -n1 -e proj-a proj-b team1 team2); c2=$(shuf -n1 -e scratch export nfs-in)
B=/srv/$W
I=$(shuf -n1 -i 20-40)
nx() {{ I=$((I + RANDOM % 5 + 1)); }}   # 서브셸 없이 번호를 늘린다
nx; r=$I; nx; bo=$I; nx; ru=$I; nx; m=$I; nx; m1=$I; nx; m11=$I; nx; m2=$I; nx; s2=$I; nx; s21=$I; nx; so=$I; nx; so1=$I
{{
echo "$r 1 253:0 / / rw,relatime shared:1 - ext4 /dev/mapper/vg-root rw"
echo "$bo $r 8:1 / /boot rw,relatime shared:2 - ext4 /dev/sda1 rw"
echo "$ru $r 0:24 / /run rw,nosuid,nodev,noexec,relatime shared:3 - tmpfs tmpfs rw,mode=755"
echo "$m $r 8:17 / $B rw,relatime shared:4 - xfs /dev/sdb1 rw,attr2,inode64,noquota"
echo "$s2 $r 8:49 / ${{B}}2 rw,relatime shared:5 - ext4 /dev/sdd1 rw"
echo "$m1 $m 8:33 / $B/$c1 rw,relatime shared:6 - xfs /dev/sdc1 rw,attr2,inode64,noquota"
echo "$so $r 8:65 / $B-old ro,relatime shared:7 - ext4 /dev/sde1 rw"
echo "$s21 $s2 0:51 / ${{B}}2/$c1 rw,relatime shared:8 - tmpfs tmpfs rw,size=1048576k"
echo "$m11 $m1 0:52 / $B/$c1/cache rw,nosuid,nodev,relatime shared:9 - tmpfs tmpfs rw,size=524288k"
echo "$so1 $so 0:53 / $B-old/$c2 rw,relatime shared:10 - tmpfs tmpfs rw"
echo "$m2 $m 0:54 / $B/$c2 rw,relatime shared:11 - nfs4 nas01:/export/$c2 rw,vers=4.2,addr=192.0.2.10"
}} > {F}/file01.mountinfo
printf '%s\\n' "$B" "$B/$c1" "$B/$c1/cache" "$B/$c2" | sort > /var/tmp/.lab_f3
echo "$B" > {F}/target.txt
''')
A3 = f'{F}/under.txt'
b.nt('umount -R 이 함께 내릴 마운트 모으기',
     f'파일 서버 file01 의 데이터 디스크를 교체하려 합니다. `{F}/target.txt` 에 적힌 마운트를 `umount -R` 로 내리면 그 아래에 붙은 것까지 함께 내려갑니다. '
     f'내리기 전에 영향받을 마운트를 확인하려 합니다. file01 의 mountinfo 사본은 `{F}/file01.mountinfo` 입니다.\n\n'
     f'`umount -R` 이 내릴 마운트 지점을 **대상 자신을 포함해** 모두 `{A3}` 에 한 줄에 하나씩 적으세요. 순서는 상관없습니다.',
     '`findmnt -F 파일` 은 지금 시스템 대신 그 파일을 읽습니다. 하위 마운트까지 보여 주는 옵션과 마운트 지점 열만 뽑는 옵션은 앞 퀴즈에서 보았습니다. '
     '경로 글자로만 고르면 이름이 비슷한 다른 마운트가 섞입니다.',
     f"cd {F}; T=$(cat target.txt)\n"
     "findmnt -F file01.mountinfo\n"
     "findmnt -F file01.mountinfo -R \"$T\"\n"
     "findmnt -F file01.mountinfo -R -l -n -o TARGET \"$T\" > under.txt\ncat under.txt\n\n"
     "# grep \"^$T\" 로 고르면 이름이 비슷한 ${T}2·$T-old 와 그 아래 마운트까지 걸린다. -R 은 부모-자식 관계(mountinfo 의 둘째 칸)를 따라간다\n"
     "# umount -R 은 가장 깊은 것부터 내린다. 하나라도 busy 면 거기서 멈추므로, 내리기 전에 이 목록의 각 마운트를 쓰는 프로세스부터 정리한다",
     S3,
     [chk('함께 내려갈 마운트 목록이 맞다', same_list(A3, '.lab_f3'))])

# ---------------------------------------------------------------- 4 -s 와 지금 마운트 맞대기
S4 = setup(f'''u() {{ cat /proc/sys/kernel/random/uuid; }}
{{
echo "# /etc/fstab (app03)"
echo "UUID=$(u) /          ext4  defaults          0 1"
echo "UUID=$(u) /boot      ext4  defaults          0 2"
echo "LABEL=data  /srv/data  xfs   defaults          0 2"
echo "/dev/sdc1   /var/log   xfs   defaults          0 2"
echo "LABEL=backup /backup   ext4  noauto            0 0"
echo "nas01:/export/home /home nfs4 defaults,_netdev 0 0"
echo "UUID=$(u) none       swap  sw                0 0"
echo "tmpfs       /tmp       tmpfs size=2G,mode=1777 0 0"
echo "UUID=$(u) /var/lib/app ext4 defaults,nofail 0 2"
}} > {F}/fstab
miss=($(shuf -n2 -e /srv/data /var/log /home /tmp /var/lib/app))
printf '%s\\n' "${{miss[@]}}" | sort > /var/tmp/.lab_f4
on() {{ ! printf '%s\\n' "${{miss[@]}}" | grep -qx "$1"; }}
I=$(shuf -n1 -i 20-40); r=$I
{{
echo "$r 1 253:0 / / rw,relatime shared:1 - ext4 /dev/mapper/vg-root rw"
for t in /boot /srv/data /var/log /home /tmp /var/lib/app /proc /sys /run /mnt/copy; do
  I=$((I + 1))
  if [ $t = /proc ] || [ $t = /sys ] || [ $t = /run ] || [ $t = /mnt/copy ] || on $t; then
    case $t in
      /boot) echo "$I $r 8:1 / /boot rw,relatime shared:$I - ext4 /dev/sda1 rw" ;;
      /srv/data) echo "$I $r 8:17 / /srv/data rw,relatime shared:$I - xfs /dev/sdb1 rw,attr2,inode64,noquota" ;;
      /var/log) echo "$I $r 8:33 / /var/log rw,relatime shared:$I - xfs /dev/sdc1 rw,attr2,inode64,noquota" ;;
      /home) echo "$I $r 0:60 / /home rw,relatime shared:$I - nfs4 nas01:/export/home rw,vers=4.2,addr=192.0.2.10" ;;
      /tmp) echo "$I $r 0:41 / /tmp rw,nosuid,nodev,relatime shared:$I - tmpfs tmpfs rw,size=2097152k,mode=1777" ;;
      /var/lib/app) echo "$I $r 8:49 / /var/lib/app rw,relatime shared:$I - ext4 /dev/sdd1 rw" ;;
      /proc) echo "$I $r 0:22 / /proc rw,nosuid,nodev,noexec,relatime shared:$I - proc proc rw" ;;
      /sys) echo "$I $r 0:21 / /sys rw,nosuid,nodev,noexec,relatime shared:$I - sysfs sysfs rw" ;;
      /run) echo "$I $r 0:24 / /run rw,nosuid,nodev,noexec,relatime shared:$I - tmpfs tmpfs rw,mode=755" ;;
      /mnt/copy) echo "$I $r 8:65 / /mnt/copy rw,relatime shared:$I - ext4 /dev/sde1 rw" ;;
    esac
  fi
done
}} > {F}/app03.mountinfo
''')
A4 = f'{F}/notmounted.txt'
b.nt('부팅 때 붙었어야 하는데 안 붙은 마운트 찾기',
     f'app03 서버를 재부팅한 뒤 앱 몇 개가 이상합니다. 그 서버의 fstab 사본이 `{F}/fstab`, 지금 마운트 상태(mountinfo 사본)가 `{F}/app03.mountinfo` 입니다.\n\n'
     f'fstab 에 있어 **부팅 때 자동으로 붙었어야 하는데** 지금 붙어 있지 않은 마운트 지점을 `{A4}` 에 한 줄에 하나씩 적으세요. '
     '처음부터 자동으로 붙이지 않게 적힌 줄과 스왑은 빼고, 손으로 따로 붙인 마운트는 신경 쓰지 않아도 됩니다.',
     '`findmnt -s` 는 지금 마운트 대신 fstab 을 읽고, `-F 파일` 을 함께 주면 그 파일을 fstab 으로 씁니다. mountinfo 사본은 `-s` 없이 `-F` 로 읽습니다. '
     '두 목록의 마운트 지점을 `sort` 해 `comm` 으로 맞대어 보세요. fstab 넷째 칸의 `noauto` 는 부팅 때 붙이지 않는다는 뜻이고, 스왑 줄은 마운트 지점이 `none` 입니다. '
     '`findmnt -t 종류` 와 `findmnt -O 옵션` 은 종류·옵션으로 줄을 고르고, 이름 앞에 `no` 를 붙이면 반대로 그것이 아닌(없는) 줄을 고릅니다.',
     f"cd {F}\n"
     "findmnt -s -F fstab -l -o TARGET,FSTYPE,OPTIONS\n"
     "findmnt -s -F fstab -l -n -o TARGET -O nonoauto -t noswap | sort > /tmp/want.txt   # noauto 가 없고 swap 이 아닌 줄\n"
     "findmnt -F app03.mountinfo -l -n -o TARGET | sort > /tmp/now.txt\n"
     "comm -23 /tmp/want.txt /tmp/now.txt > notmounted.txt\ncat notmounted.txt\n\n"
     "# -O nonoauto 는 'noauto 가 없는' 줄을 고른다(no 를 붙이면 반대). -t noswap 도 같은 방식으로 swap 을 뺀다\n"
     "# nofail 이 붙은 줄은 장치가 없어도 부팅은 계속되므로, 부팅이 멀쩡해도 이렇게 맞대어 봐야 빠진 것을 찾는다\n"
     "# 살아 있는 서버라면 -F 없이 findmnt -s 와 findmnt 를 맞댄다. 붙일 때는 mount -a 로 fstab 의 자동 줄을 다시 시도한다",
     S4,
     [chk('안 붙은 마운트 목록이 맞다', same_list(A4, '.lab_f4'))])

# ---------------------------------------------------------------- 5 -t
S5 = setup(f'''I=$(shuf -n1 -i 20-40); r=$I
nx() {{ I=$((I + RANDOM % 4 + 1)); }}   # 서브셸 없이 번호를 늘린다
hex() {{ head -c 16 /dev/urandom | od -An -tx1 | tr -d ' \\n'; }}
: > /var/tmp/.lab_f5
disk() {{ echo "$1 $2" >> /var/tmp/.lab_f5; }}
{{
echo "$r 1 253:0 / / rw,relatime shared:1 - ext4 /dev/mapper/vg-root rw"; disk / /dev/mapper/vg-root
nx; echo "$I $r 0:22 / /proc rw,nosuid,nodev,noexec,relatime shared:2 - proc proc rw"
nx; echo "$I $r 0:21 / /sys rw,nosuid,nodev,noexec,relatime shared:3 - sysfs sysfs rw"
nx; echo "$I $r 0:26 / /sys/fs/cgroup rw,nosuid,nodev,noexec,relatime shared:4 - cgroup2 cgroup2 rw"
nx; b=$I; echo "$b $r 8:2 / /boot rw,relatime shared:5 - ext4 /dev/sda2 rw"; disk /boot /dev/sda2
nx; echo "$I $b 8:1 / /boot/efi rw,relatime shared:6 - vfat /dev/sda1 rw,fmask=0077,dmask=0077"; disk /boot/efi /dev/sda1
nx; ru=$I; echo "$ru $r 0:24 / /run rw,nosuid,nodev,noexec,relatime shared:7 - tmpfs tmpfs rw,mode=755"
nx; d=$I; echo "$d $r 253:2 / /var/lib/docker rw,relatime shared:8 - xfs /dev/mapper/vg-docker rw,attr2,inode64,noquota"; disk /var/lib/docker /dev/mapper/vg-docker
for k in $(seq $(shuf -n1 -i 3-6)); do h=$(hex)
  nx; echo "$I $d 0:$((60 + k)) / /var/lib/docker/overlay2/$h/merged rw,relatime - overlay overlay rw,lowerdir=/var/lib/docker/overlay2/l/A$k:/var/lib/docker/overlay2/l/B$k,upperdir=/var/lib/docker/overlay2/$h/diff,workdir=/var/lib/docker/overlay2/$h/work"
  nx; echo "$I $ru 0:4 net:[40265318$k] /run/docker/netns/$(hex | cut -c1-12) rw shared:$((20 + k)) - nsfs nsfs rw"
done
X=$(shuf -n1 -e /srv/xfs-old /srv/ext4-copy /mnt/xfs-test)
nx; echo "$I $r 0:70 / $X rw,relatime shared:30 - tmpfs tmpfs rw,size=1048576k"
dv=$(shuf -n1 -e sdb1 sdc1 nvme1n1p1); ty=$(shuf -n1 -e xfs ext4)
nx; echo "$I $r 259:3 / /data rw,noatime shared:31 - $ty /dev/$dv rw"; disk /data /dev/$dv
nx; echo "$I $r 0:60 / /mnt/nas rw,relatime shared:32 - nfs4 nas01:/export/share rw,vers=4.2,addr=192.0.2.10"
nx; echo "$I $ru 0:44 / /run/user/1000 rw,nosuid,nodev,relatime shared:33 - tmpfs tmpfs rw,size=812000k,mode=700"
}} > {F}/dock02.mountinfo
sort -o /var/tmp/.lab_f5 /var/tmp/.lab_f5
''')
A5 = f'{F}/disks.txt'
b.nt('디스크에 있는 파일시스템만 고르기',
     f'컨테이너가 많이 도는 dock02 서버의 mountinfo 사본 `{F}/dock02.mountinfo` 에는 마운트가 수십 개 있습니다. 디스크 사용량 점검 대상만 추리려 합니다.\n\n'
     f'파일시스템 종류가 **ext4·xfs·vfat** 인 마운트만 골라 `{A5}` 에 `마운트지점 장치` 로 한 줄씩 적으세요(예: `/boot /dev/sda2`). 순서는 상관없습니다.',
     '`findmnt -t 종류1,종류2` 는 그 종류의 마운트만 보여 줍니다(이름 앞에 `no` 를 붙이면 그 종류를 뺍니다). '
     '`-l -n -o TARGET,SOURCE` 로 원하는 열만 받으세요. 줄 전체를 `grep xfs` 로 고르면 이름에 그 글자가 든 다른 마운트도 걸립니다.',
     f"cd {F}\n"
     "findmnt -F dock02.mountinfo -l -o TARGET,FSTYPE | awk '{print $2}' | sort | uniq -c\n"
     "findmnt -F dock02.mountinfo -t ext4,xfs,vfat -l -n -o TARGET,SOURCE > disks.txt\ncat disks.txt\n\n"
     "# overlay(컨테이너 루트)·nsfs(네트워크 네임스페이스)·tmpfs·proc·sysfs·cgroup2 는 디스크 블록을 직접 쓰지 않는다. overlay 가 쓰는 공간은 /var/lib/docker 의 xfs 에 잡힌다\n"
     "# 살아 있는 시스템에서는 findmnt --real 로 가상 파일시스템을 한꺼번에 뺄 수도 있다(네트워크 파일시스템 nfs4 는 real 쪽에 남는다)",
     S5,
     [chk('고른 마운트와 장치가 맞다',
          f'[ -s {A5} ] && [ "$(awk \'NF {{print $1, $2}}\' {A5} | sort)" = "$(cat /var/tmp/.lab_f5)" ]')])

b.choice('스크립트에서 마운트 여부 확인하기',
         '백업 스크립트가 `/backup` 에 디스크가 붙어 있을 때만 돌게 하려 합니다. 붙지 않았는데 돌면 백업이 루트 파일시스템에 쌓입니다. 조건으로 알맞은 것은 무엇일까요?',
         '경로를 위로 거슬러 올라가며 찾는 옵션이 있다는 것을 떠올려 보세요.',
         ['`findmnt /backup` — /backup 이 마운트 지점일 때만 0 으로 끝난다',
          '`findmnt -T /backup` — /backup 이 붙지 않았으면 1 로 끝난다',
          '`findmnt -s /backup` — fstab 에 줄이 있으면 지금 붙어 있다',
          '`test -d /backup` — 디렉터리가 있으면 디스크가 붙어 있다'], 0,
         '`findmnt /backup` 은 그 경로가 마운트 지점(또는 장치)일 때만 줄을 내고 0 으로, 아니면 아무것도 내지 않고 1 로 끝납니다(`mountpoint -q /backup` 도 같은 용도). '
         '`-T` 는 마운트 지점이 아닌 경로면 그 경로를 품은 마운트(보통 /)를 찾아 0 으로 끝나므로 붙지 않았어도 통과합니다. '
         '`-s` 는 fstab 만 보므로 지금 붙어 있는지와 상관없고, 디렉터리는 붙기 전에도 있습니다.')
b.fill('fstab 에서 스왑을 빼고 보기',
       '`/etc/fstab` 의 줄을 findmnt 로 보되 **스왑 줄은 빼고** 마운트 지점만 보려 합니다. 빈칸을 채우세요.',
       '-t 에 종류 이름을 주면 그 종류만, 이름 앞에 무언가를 붙이면 반대가 됩니다.',
       'findmnt -s -n -o TARGET -t {0}',
       ['noswap', 'swap', '!swap', '-swap'], [0],
       '`-t` 의 종류 목록에서 이름 앞에 `no` 를 붙이면 그 종류를 뺍니다(`-t noswap`, 여러 개는 `-t noswap,notmpfs`). `-t swap` 은 반대로 스왑만 보여 주고, `!`·`-` 는 쓰지 않는 표기입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/fm
cat paths.txt

# 경로를 하나씩 넣어 어느 마운트에 있는지 본다
while read p; do echo "$p"; findmnt -n -o TARGET,FSTYPE -T "$p"; done < paths.txt

cat > where.txt <<'EOF'
/dev/shm/app-20607/lock /dev/shm tmpfs
/dev/mqueue /dev/mqueue mqueue
/srv/fm/data/report-20607.csv /      overlay
/proc/sys/vm/swappiness /proc/sys proc
/dev/pts/ptmx /dev/pts devpts
EOF

# 컨테이너의 /etc/hosts·/etc/resolv.conf 는 호스트 파일을 한 장씩 bind 마운트한 것이라 그 파일 자체가 마운트 지점이다
# /proc/sys 는 /proc 아래에 읽기 전용으로 따로 붙어 있고, /dev/shm·/dev/mqueue 도 /dev 와 다른 파일시스템이다. 그래서 df 도 경로를 주어 df 경로 로 본다''',
})

if __name__ == '__main__':
    preview(b)
