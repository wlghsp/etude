import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 993: 부팅 깊게 — fstab·커널 명령줄·initramfs 를 읽고 고치기. 리눅스 단원 59, 541(부팅 과정과 복구 기본) 뒤 (2026-12-03, 책 보강 후보 12,
#   docs/research/linux_net_books_2026-12-03.md. 참고: How Linux Works 5~6장 — 내용은 새로 씀).
# 샌드박스 linux. 부트로더가 없어 실제 부팅은 못 하므로 /proc/cmdline·blkid·fstab·lsinitrd 표본을 무작위로 만들어 읽고 고친다(표본은 새로 씀).
# 비교한 세트: 541(부팅 순서·target·journalctl -b·커널 파라미터 읽기·emergency 대응 퀴즈), 389(OpenStack rescue),
#   536·447(fstab 의 nofail 을 개념·빈칸으로). 여기 2번은 blkid 와 대조해 없는 디스크 줄을 직접 찾아 그 줄만 고치는 실습이다. fstab nofail, 루트 장치 추적,
#   initramfs 에 빠진 모듈, GRUB 설정 반영, 루트 비밀번호 복구 순서는 없었다.

CLEAN = "rm -rf /srv/lab; mkdir -p /srv/lab; rm -f /tmp/*.txt; true"
U = lambda: "$(od -An -tx1 -N16 /dev/urandom | tr -d ' \\n' | sed 's/^\\(.\\{8\\}\\)\\(.\\{4\\}\\)\\(.\\{4\\}\\)\\(.\\{4\\}\\)\\(.\\{12\\}\\)$/\\1-\\2-\\3-\\4-\\5/')"
VAL = lambda f: f'"$(tr -d "[:space:]" < {f})"'

# 1: 커널 명령줄의 root=UUID 가 어느 장치인지
ROOT = (CLEAN + "; set -- $(printf 'nvme0n1p2\\nnvme0n1p3\\nnvme1n1p1\\n' | shuf); r=$1; "
        "for d in nvme0n1p2 nvme0n1p3 nvme1n1p1 sda1; do u=" + U() + "; t=xfs; [ $d = sda1 ] && t=vfat; echo \"/dev/$d: UUID=\\\"$u\\\" TYPE=\\\"$t\\\"\"; done > /srv/lab/blkid.txt; "
        "u=$(grep \"^/dev/$r:\" /srv/lab/blkid.txt | sed 's/.*UUID=\"\\([^\"]*\\)\".*/\\1/'); "
        "echo \"BOOT_IMAGE=(hd0,gpt2)/vmlinuz-5.14.0-427.el9.x86_64 root=UUID=$u ro crashkernel=1G-4G:192M rd.lvm=0 quiet\" > /srv/lab/cmdline")
RDEV = "u=$(tr ' ' '\\n' < /srv/lab/cmdline | sed -n 's/^root=UUID=//p'); grep \"UUID=\\\"$u\\\"\" /srv/lab/blkid.txt | cut -d: -f1"
b = SetBuilder(993, '부팅 깊게: 커널 명령줄의 루트 장치 찾기, fstab 때문에 멈추는 부팅 막기, initramfs 에 빠진 모듈, GRUB 반영과 비밀번호 복구',
               '부팅이 실패하는 지점을 설정 파일과 표본으로 좁혀 봅니다. 커널 명령줄의 root= 가 어느 장치인지 찾고, 없는 디스크 한 줄 때문에 emergency 로 떨어지는 fstab 을 고치고, 루트를 올리는 데 필요한 드라이버가 initramfs 에 빠졌는지 확인합니다. GRUB 설정을 반영하는 법과 루트 비밀번호 복구 순서는 문제로 다룹니다.',
               'linux', '리눅스', 59, 0, '🥾',
               [{"title": "kernel-command-line(7)", "url": "https://man7.org/linux/man-pages/man7/kernel-command-line.7.html"}, {"title": "fstab(5)", "url": "https://man7.org/linux/man-pages/man5/fstab.5.html"}, {"title": "dracut.cmdline(7)", "url": "https://man7.org/linux/man-pages/man7/dracut.cmdline.7.html"}], 993)
b.use_case = '재부팅 뒤 서버가 올라오지 않을 때 콘솔에서 무엇이 어디서 막혔는지 좁히고, 디스크 교체·커널 업데이트 전에 부팅이 깨지지 않게 미리 점검하는 데 써요.'

b.nt('커널 명령줄의 루트 장치 찾기',
     '`/srv/lab/cmdline` 은 서버의 `/proc/cmdline`, `/srv/lab/blkid.txt` 는 `blkid` 출력입니다. 커널이 **루트 파일시스템으로 올리려는 장치**(`/dev/...`)를 `/tmp/rootdev.txt` 에 적으세요.',
     '커널 명령줄은 빈칸으로 나뉜 옵션들입니다. 루트를 정하는 옵션의 값이 UUID 로 적혀 있으면, blkid 출력에서 같은 UUID 를 가진 장치를 찾습니다.',
     "cat /srv/lab/cmdline\ntr ' ' '\\n' < /srv/lab/cmdline\nu=$(tr ' ' '\\n' < /srv/lab/cmdline | sed -n 's/^root=UUID=//p')\ngrep \"$u\" /srv/lab/blkid.txt | cut -d: -f1 > /tmp/rootdev.txt\n\n"
     "# 장치 이름(sda·nvme0n1)은 디스크를 꽂은 순서나 드라이버가 뜨는 순서에 따라 바뀔 수 있어 UUID 로 적는다. 디스크를 복제하면 UUID 까지 같아져 엉뚱한 쪽이 루트로 올라갈 수 있다",
     ROOT,
     [chk('장치를 저장했다', '[ -s /tmp/rootdev.txt ]'),
      chk('루트 장치가 맞다', 'e=$(' + RDEV + '); [ -n "$e" ] && [ ' + VAL('/tmp/rootdev.txt') + ' = "$e" ]')])

# 2: fstab 에 지금 없는 디스크 한 줄(무작위 위치·마운트 지점)
FST = (CLEAN + "; set -- $(printf '/data\\n/backup\\n/archive\\n' | shuf); m=$1; ru=" + U() + "; bu=" + U() + "; xu=" + U() + "; gone=" + U() + "; "
       "printf '/dev/vda1: UUID=\"%s\" TYPE=\"xfs\"\\n/dev/vda2: UUID=\"%s\" TYPE=\"xfs\"\\n/dev/vdb1: UUID=\"%s\" TYPE=\"xfs\"\\n' $ru $bu $xu > /srv/lab/blkid.txt; "
       "{ echo '# /etc/fstab'; printf 'UUID=%s  /      xfs  defaults  0 0\\n' $ru; printf 'UUID=%s  /boot  xfs  defaults  0 0\\n' $bu; "
       "printf 'UUID=%s  /srv   xfs  defaults  0 0\\n' $xu; printf 'UUID=%s  %s  xfs  defaults  0 0\\n' $gone $m; echo 'tmpfs  /scratch  tmpfs  size=1g  0 0'; } > /srv/lab/fstab; "
       "cp /srv/lab/fstab /srv/lab/.fstab.orig")
MISS = ("while read -r f m t o r; do case \"$f\" in UUID=*) u=${f#UUID=}; grep -q \"UUID=\\\"$u\\\"\" /srv/lab/blkid.txt || echo \"$m\";; esac; done < /srv/lab/.fstab.orig")
b.nt('fstab 때문에 멈추는 부팅 막기',
     '재부팅하면 이 서버가 emergency 모드로 떨어집니다. `/srv/lab/fstab` 은 서버의 `/etc/fstab`, `/srv/lab/blkid.txt` 는 지금 붙어 있는 디스크입니다. 디스크를 떼어 낸 줄이 남아 있는 것이 원인입니다. 그 줄을 지우지 말고(디스크는 나중에 다시 붙습니다), **그 디스크가 없어도 부팅이 멈추지 않게** 그 줄의 옵션만 고치세요. 디스크를 다시 붙이면 다음 부팅 때 **자동으로 마운트되어야** 하고, 다른 줄은 건드리지 마세요.',
     'fstab 의 첫 칸(UUID)을 blkid 의 UUID 와 하나씩 맞춰 보세요. 마운트 옵션에는 "없어도 실패로 치지 않는다" 는 뜻의 옵션이 있습니다(fstab(5), systemd.mount(5)).',
     "cat /srv/lab/fstab\ncat /srv/lab/blkid.txt\nwhile read -r f m t o r; do case \"$f\" in UUID=*) u=${f#UUID=}; grep -q \"$u\" /srv/lab/blkid.txt || echo \"없음: $m\";; esac; done < /srv/lab/fstab\n"
     "m=$(while read -r f m t o r; do case \"$f\" in UUID=*) u=${f#UUID=}; grep -q \"$u\" /srv/lab/blkid.txt || echo \"$m\";; esac; done < /srv/lab/fstab)\n"
     "awk -v m=\"$m\" '$2 == m { $4 = $4 \",nofail\" } { print }' /srv/lab/fstab > /tmp/fstab.new && cat /tmp/fstab.new > /srv/lab/fstab\ncat /srv/lab/fstab\n\n"
     "# 기본은 fstab 의 모든 마운트가 local-fs.target 의 필수 조건이라, 하나라도 실패하면 emergency 로 떨어진다. nofail 을 주면 그 마운트는 실패해도 부팅을 계속한다. 네트워크 디스크라면 _netdev 도 함께 준다. 고친 뒤에는 findmnt --verify 로 문법을 확인한다",
     FST,
     [chk('없는 디스크 줄에 실패해도 넘어가는 옵션이 있다', 'm=$(' + MISS + '); [ -n "$m" ] && awk -v m="$m" \'$2 == m && $4 ~ /(^|,)nofail(,|$)/ && $4 !~ /(^|,)noauto(,|$)/ {f=1} END {exit !f}\' /srv/lab/fstab'),
      chk('그 줄은 남아 있고 다른 줄은 그대로다', 'm=$(' + MISS + '); [ "$(grep -c . /srv/lab/fstab)" = "$(grep -c . /srv/lab/.fstab.orig)" ] && [ "$(awk -v m="$m" \'$2 != m\' /srv/lab/fstab)" = "$(awk -v m="$m" \'$2 != m\' /srv/lab/.fstab.orig)" ] && awk -v m="$m" \'$2 == m {f=1} END {exit !f}\' /srv/lab/fstab')])

# 3: 루트가 소프트웨어 RAID·특정 저장 드라이버 위에 있는데 initramfs 에 그 모듈이 빠짐
INIT = (CLEAN + "; set -- $(printf 'raid1\\nnvme\\nxfs\\n' | shuf); miss=$1; "
        "printf '루트 파일시스템: xfs, /dev/md0 (RAID1) 위. md0 은 NVMe 디스크 두 개(nvme0n1p3·nvme1n1p3)로 만들었다. 가상 디스크(virtio)는 쓰지 않는다.\\n' > /srv/lab/server.txt; "
        "{ echo 'Image: /boot/initramfs-5.14.0-427.el9.x86_64.img: 38M'; echo '========================================================================'; echo 'dracut modules:'; "
        "for m in bash systemd systemd-initrd i18n rootfs-block terminfo udev-rules dracut-systemd usrmount base fs-lib shutdown; do echo $m; done; echo '========================================================================'; "
        "for k in kernel/fs/xfs/xfs.ko.xz kernel/drivers/md/raid1.ko.xz kernel/drivers/md/md-mod.ko.xz kernel/drivers/nvme/host/nvme.ko.xz kernel/drivers/nvme/host/nvme-core.ko.xz kernel/drivers/block/virtio_blk.ko.xz kernel/lib/libcrc32c.ko.xz kernel/drivers/scsi/sd_mod.ko.xz; do "
        "case $k in */$miss.ko.xz) continue;; esac; echo \"-rw-r--r--   1 root     root        $(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 90000 + 9000 )) Nov 28 10:12 usr/lib/modules/5.14.0-427.el9.x86_64/$k\"; done; } > /srv/lab/lsinitrd.txt")
NEED = "for m in xfs md-mod raid1 nvme nvme-core; do grep -q \"/$m.ko\" /srv/lab/lsinitrd.txt || echo $m; done"
b.nt('initramfs 에 빠진 드라이버',
     '커널 업데이트 뒤 이 서버가 루트를 올리지 못하고 dracut 쉘에 멈췄습니다. `/srv/lab/server.txt` 는 디스크 구성, `/srv/lab/lsinitrd.txt` 는 새 initramfs 의 내용(`lsinitrd`)입니다. 루트를 올리는 데 **필요한데 initramfs 에 빠진 모듈 이름**(`.ko` 앞 이름)을 `/tmp/missing.txt` 에 적으세요. 이 서버에 필요 없는 모듈은 빠져 있어도 됩니다.',
     '루트까지 가려면 디스크 드라이버 → RAID → 파일시스템 순서로 필요한 모듈이 모두 initramfs 안에 있어야 합니다. 구성에 나온 장치마다 어떤 모듈이 맡는지 짝지어 보세요.',
     "cat /srv/lab/server.txt\ngrep '\\.ko' /srv/lab/lsinitrd.txt\nfor m in xfs md-mod raid1 nvme nvme-core; do grep -q \"/$m.ko\" /srv/lab/lsinitrd.txt || echo $m; done > /tmp/missing.txt\ncat /tmp/missing.txt\n\n"
     "# initramfs 는 진짜 루트를 올리기 전에 쓰는 작은 루트다. 루트까지 가는 데 필요한 드라이버가 없으면 커널은 루트를 못 찾는다. 고칠 때는 이전 커널로 부팅해 dracut -f --kver 새버전 (필요하면 --add-drivers) 으로 다시 만들고 lsinitrd 로 확인한다",
     INIT,
     [chk('이름을 저장했다', '[ -s /tmp/missing.txt ]'),
      chk('빠진 필수 모듈이 맞다', 'e=$(' + NEED + '); [ -n "$e" ] && [ ' + VAL('/tmp/missing.txt') + ' = "$e" ]')])

b.choice('RHEL 9 에서 커널 옵션 더하기',
         'RHEL 9 서버의 **이미 설치된 모든 커널** 부팅 항목에 커널 옵션 하나를 더하려고 합니다. 가장 알맞은 방법은?',
         'RHEL 9 의 부팅 항목은 커널마다 따로 있는 작은 파일(BLS 항목)에 옵션까지 적혀 있습니다. 그 항목들을 한꺼번에 고치는 도구를 떠올려 보세요.',
         ['grubby --update-kernel=ALL 로 옵션을 더한다', 'dracut -f 로 initramfs 를 다시 만든다', 'systemctl daemon-reload 를 실행한다', '/etc/fstab 의 루트 줄 옵션에 적는다'], 0,
         'RHEL 9 는 커널마다 /boot/loader/entries/*.conf(BLS 항목)에 커널 옵션을 직접 적어 둡니다. grubby --update-kernel=ALL --args="옵션" 이 모든 항목을 고치는 정석입니다. /etc/default/grub 의 GRUB_CMDLINE_LINUX 를 고치고 grub2-mkconfig 만 돌리면 기존 항목의 옵션은 그대로일 수 있으니, 고친 뒤 grubby --info=ALL 이나 재부팅 후 /proc/cmdline 으로 확인합니다. initramfs·daemon-reload·fstab 은 커널 명령줄과 상관없습니다.')

b.choice('initramfs 가 필요한 이유',
         '커널이 부팅 때 initramfs 를 먼저 올리는 이유로 알맞은 것은?',
         '진짜 루트 파일시스템을 읽으려면 무엇이 먼저 있어야 하는지 생각해 보세요.',
         ["루트를 올리는 데 필요한 드라이버·도구를 먼저 쓰려고", "부팅 화면과 로고를 커널보다 먼저 띄워 부팅이 빨라 보이게 하려고", "사용자 홈 디렉터리를 메모리에 미리 읽어 로그인을 빠르게 하려고", "압축된 커널 이미지 자체를 풀어 메모리에 올리는 도구를 쓰려고"], 0,
         '루트가 RAID·LVM·암호화(LUKS)·네트워크 저장소 위에 있으면, 그것을 열 드라이버와 도구가 루트 안에 있어 닭과 달걀 문제가 됩니다. initramfs 는 메모리에 푸는 작은 루트로, 필요한 모듈과 도구로 진짜 루트를 찾아 마운트한 뒤 그쪽으로 넘어갑니다(switch_root). 커널 압축 해제는 커널 스스로 합니다.')

b.order('루트 비밀번호를 잊었을 때 (RHEL 9 계열)',
        '콘솔에 접근할 수 있는 RHEL 9 계열 서버에서 루트 비밀번호를 다시 정하는 순서로 놓으세요(SELinux enforcing).',
        'initramfs 단계에서 멈추면 진짜 루트는 /sysroot 에 읽기 전용으로 붙어 있습니다.',
        ['chroot /sysroot 로 들어가 passwd 로 바꾼다', 'GRUB 메뉴에서 e 를 눌러 커널 줄 끝에 rd.break 를 넣고 부팅한다', 'touch /.autorelabel 을 만들고 빠져나와 재부팅한다', 'mount -o remount,rw /sysroot 로 쓰기 가능하게 한다'], [1, 3, 0, 2],
        'rd.break 는 initramfs 가 진짜 루트로 넘어가기 직전에 쉘을 줍니다 → 루트를 쓰기로 다시 마운트 → chroot 로 진짜 루트에 들어가 passwd → SELinux 레이블이 어긋난 /etc/shadow 를 바로잡도록 /.autorelabel 을 만들고 재부팅합니다(안 하면 로그인이 안 될 수 있다). 이 절차가 가능하므로 콘솔 접근과 GRUB 암호 설정이 물리 보안의 일부입니다.')

b.fill('fstab 를 고친 뒤 미리 점검',
       'fstab 을 고친 뒤 재부팅 전에 문법과 장치를 점검하는 명령입니다. 빈칸을 채우세요.',
       '마운트 정보를 보여 주는 도구에 fstab 을 검사하는 옵션이 있습니다.',
       'findmnt {0}', ['--verify', '--check', '--fstab-test', '--lint'], [0],
       '`findmnt --verify` 는 fstab 의 각 줄을 읽어 장치가 있는지, 파일시스템 종류와 옵션이 맞는지 알려 줍니다. `mount -a` 로 실제로 마운트해 보는 방법도 있지만, 루트에서 잘못되면 위험하니 점검을 먼저 합니다. systemd 는 fstab 을 고친 뒤 `systemctl daemon-reload` 를 해야 새 내용을 마운트 유닛에 반영합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# root= 뒤의 UUID 를 읽고, 그 UUID 를 가진 장치를 찾는다
cat /srv/lab/cmdline
cat /srv/lab/blkid.txt

''' + EX + '''# UUID 의 앞 몇 글자로 찾아 장치 이름을 적는다
grep af9fe413 /srv/lab/blkid.txt
echo /dev/nvme0n1p3 > /tmp/rootdev.txt

# 장치 이름은 디스크를 꽂은 순서에 따라 바뀔 수 있어 부팅 설정에는 UUID 로 적는다''',
    2: '''# fstab 의 UUID 가운데 blkid 에 없는 것을 찾는다
cat /srv/lab/fstab
cat /srv/lab/blkid.txt

''' + EX + '''# 그 줄(여기서는 /archive)의 옵션 defaults 뒤에 ,nofail 을 붙인다. vi 로 열어 고쳐도 된다
sed -i '/\\/archive/s/defaults/defaults,nofail/' /srv/lab/fstab
cat /srv/lab/fstab

# fstab 의 마운트가 하나라도 실패하면 부팅이 emergency 모드로 떨어진다. nofail 을 주면 그 마운트는 실패해도 계속한다. noauto 는 다시 붙여도 자동으로 올라오지 않는다''',
})

if __name__ == '__main__':
    preview(b)
