import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1046: 가상화 단원 72 실습 — 디스크 정리 실습 1033 바로 뒤에 둔다.
# 근거: 2026-12-04 스토리지·가상화 공개 준비. 가상화 실습 비율 27.7%(기준 29%). 진짜 명령 실습 우선.
# 골든 이미지로 VM 을 찍어 낼 때 virt-sysprep 이 하는 일(machine-id 비우기, SSH 호스트 키·기록·로그 지우기, MAC 에 묶인 네트워크 설정 지우기)을
#   마운트 없이 debugfs 로 직접 한다. 게스트 루트 파일시스템은 setup 이 mke2fs -d 로 만든 ext4 raw 이미지다. 끝으로 qemu-img 로 템플릿 qcow2 와
#   그 위 VM 오버레이를 만든다.
# 비교한 세트: 1034(정의 파일 복제의 UUID·MAC), 1036(백킹 체인), 1022(debugfs 로 꺼내기·바꿔 넣기), 603(cloud-init).
# 새 각도: 게스트 디스크 안의 "한 대에만 있어야 할 것"을 찾아 지우기. machine-id 는 지우지 않고 빈 파일로 둔다(systemd 가 첫 부팅에 새로 만든다).

I = "/var/lib/libvirt/images"
G = f"{I}/golden.img"
SETUP = (f"rm -rf {I} /tmp/*.txt /tmp/empty /var/tmp/.lab_*; mkdir -p {I} /var/tmp/.lab_r && cd /var/tmp/.lab_r && "
         "mkdir -p etc/ssh etc/netplan etc/udev/rules.d var/log/nginx root var/lib/dbus home/ops && "
         "od -An -N16 -tx1 /dev/urandom | tr -d ' \\n' > etc/machine-id && echo >> etc/machine-id && ln -s /etc/machine-id var/lib/dbus/machine-id && "
         "h=tpl-$(od -An -N2 -tu2 /dev/urandom | tr -d ' '); echo $h > etc/hostname && "
         "for t in rsa ecdsa ed25519; do head -c 400 /dev/urandom | base64 > etc/ssh/ssh_host_${t}_key; echo \"ssh-$t AAAA$(od -An -N8 -tx1 /dev/urandom | tr -d ' ') root@$h\" > etc/ssh/ssh_host_${t}_key.pub; done && "
         "printf 'PermitRootLogin no\\nPasswordAuthentication no\\n' > etc/ssh/sshd_config && "
         "m=52:54:00:$(od -An -N3 -tx1 /dev/urandom | tr -d '\\n' | sed 's/^ //; s/ /:/g'); "
         "printf 'network:\\n  version: 2\\n  ethernets:\\n    ens3:\\n      match:\\n        macaddress: %s\\n      set-name: ens3\\n      dhcp4: true\\n' $m > etc/netplan/50-cloud-init.yaml && "
         "printf 'SUBSYSTEM==\"net\", ACTION==\"add\", ATTR{address}==\"%s\", NAME=\"ens3\"\\n' $m > etc/udev/rules.d/70-persistent-net.rules && "
         "printf 'mysql -uroot -pS3cr3t!\\nexport AWS_SECRET_ACCESS_KEY=abc123\\n' > root/.bash_history && printf 'ls\\n' > home/ops/.bash_history && "
         "printf 'boot ok\\n' > var/log/syslog.log && printf 'GET /\\n' > var/log/nginx/access.log && printf 'started\\n' > var/log/cloud-init.log && "
         "printf 'ok\\n' > etc/motd && "
         f"truncate -s 64M {G} && mke2fs -q -t ext4 -L rootfs -d . {G} && echo $h > /var/tmp/.lab_host && cat etc/machine-id > /var/tmp/.lab_mid && "
         "cd / && rm -rf /var/tmp/.lab_r")

def dfs(cmd):
    return f"debugfs -R \"{cmd}\" {G} 2>/dev/null"
def exists(path):
    return f"{dfs('stat ' + path)} | grep -q '^Inode:'"
def ls(d):
    return f"{dfs('ls ' + d)} | tr -s ' ' '\\n'"

b = SetBuilder(1046, '골든 이미지를 손으로 sysprep 하기: 박혀 있는 정체성 읽기, machine-id 비우기, SSH 호스트 키 지우기, 기록·로그 지우기, MAC 에 묶인 설정 지우기, 템플릿과 VM 오버레이 만들기',
               '골든 이미지로 VM 을 여러 대 찍어 내기 전에, 한 대에만 있어야 할 것(machine-id, SSH 호스트 키, 셸 기록, 로그, MAC 에 묶인 네트워크 설정)을 마운트 없이 debugfs 로 게스트 디스크에서 직접 지웁니다. virt-sysprep 이 대신 해 주는 일입니다. 끝으로 qemu-img 로 템플릿과 VM 오버레이를 만듭니다.',
               'linux', '가상화', 72, 0, '🧽',
               [{"title": "virt-sysprep(1): 하는 일 목록", "url": "https://libguestfs.org/virt-sysprep.1.html"}, {"title": "machine-id(5)", "url": "https://www.freedesktop.org/software/systemd/man/latest/machine-id.html"}, {"title": "debugfs(8)", "url": "https://man7.org/linux/man-pages/man8/debugfs.8.html"}], 1046)
b.use_case = '한 VM 을 골든 이미지로 삼아 여러 대를 복제할 때, 복제본끼리 겹치면 안 되는 정체성과 비밀을 디스크에서 미리 지울 수 있어요.'

INTRO = (f'`{G}` 는 설정을 마친 VM 의 루트 파일시스템(ext4, raw)입니다. 이 이미지를 골든 이미지로 삼아 VM 을 여러 대 복제하려 합니다. '
         f'VM 은 꺼져 있고 마운트는 할 수 없으니 `debugfs -R "명령" {G}` 로 읽고(`cat 경로`, `ls -l 경로`), 바꿀 때는 `debugfs -w` 를 씁니다(`rm 경로`, `write 로컬파일 경로`). '
         '이미지 안의 파일을 고치려면 꺼내서(`dump 경로 로컬파일`) 고친 뒤 지우고 다시 넣습니다.\n\n')

# 1
b.nt('박혀 있는 정체성 읽기',
     INTRO + '이 이미지에 박혀 있는 **machine-id** 와 **호스트 이름**을 차례로 한 줄에 하나씩 `/tmp/ids.txt` 에 쓰세요. 이 값들이 복제본마다 똑같아지는 것이 문제입니다.',
     'machine-id 는 /etc/machine-id, 호스트 이름은 /etc/hostname 에 있습니다. debugfs 의 cat 으로 읽으세요.',
     f"debugfs -R 'cat /etc/machine-id' {G} 2>/dev/null > /tmp/ids.txt\ndebugfs -R 'cat /etc/hostname' {G} 2>/dev/null >> /tmp/ids.txt\ncat /tmp/ids.txt\n\n# machine-id 가 같은 VM 들은 DHCP 의 클라이언트 ID, journald 로그, 모니터링 에이전트에서 같은 기계로 보여 IP 가 겹치거나 기록이 섞인다",
     SETUP,
     [chk('machine-id 와 호스트 이름을 차례로 적었다', '[ "$(sed -n 1p /tmp/ids.txt 2>/dev/null)" = "$(cat /var/tmp/.lab_mid)" ] && [ "$(sed -n 2p /tmp/ids.txt 2>/dev/null)" = "$(cat /var/tmp/.lab_host)" ]')])

# 2
b.nt('machine-id 비우기',
     INTRO + '이미지의 `/etc/machine-id` 를 **빈 파일**로 바꾸세요(지우지 말고, 크기 0 인 파일로 남깁니다). 그러면 복제본이 처음 부팅할 때 systemd 가 새 machine-id 를 만듭니다. 다른 파일은 건드리지 마세요.',
     '로컬에 빈 파일을 만들고(: > /tmp/empty), debugfs -w 로 원래 파일을 rm 한 뒤 빈 파일을 write 로 같은 경로에 넣으세요.',
     f": > /tmp/empty\ndebugfs -w -R 'rm /etc/machine-id' {G}\ndebugfs -w -R 'write /tmp/empty /etc/machine-id' {G}\ndebugfs -R 'stat /etc/machine-id' {G} | grep -i size\n\n# 파일을 아예 지우면 루트가 읽기 전용으로 올라오는 환경에서 새 값을 쓸 파일이 없어 곤란할 수 있으니, 빈 파일로 두는 것이 안전하다. /var/lib/dbus/machine-id 는 /etc/machine-id 를 가리키는 링크라 따로 고칠 필요가 없다",
     SETUP,
     [chk('/etc/machine-id 가 크기 0 인 파일로 있다', f'{dfs("stat /etc/machine-id")} | grep -q "Type: regular" && {dfs("stat /etc/machine-id")} | grep -Eq "^User:.*Size: 0([^0-9]|$)"'),
      chk('다른 파일은 그대로다', f'[ "$({dfs("cat /etc/hostname")})" = "$(cat /var/tmp/.lab_host)" ] && {exists("/etc/ssh/ssh_host_rsa_key")} && {dfs("stat /var/lib/dbus/machine-id")} | grep -q "Type: symlink"'),
      chk('파일시스템 점검이 깨끗하다', f'e2fsck -fn {G} >/dev/null 2>&1')])

# 3
b.nt('SSH 호스트 키 지우기',
     INTRO + '이미지의 `/etc/ssh` 에서 **SSH 호스트 키**(`ssh_host_` 로 시작하는 파일, 공개 키 포함)를 모두 지우세요. 복제본마다 첫 부팅에 새로 만들게 하려는 것입니다. `sshd_config` 는 남겨 두세요.',
     "debugfs 의 ls 로 이름을 보고, 이름마다 rm 을 합니다. 여러 명령은 debugfs -w -f - 이미지 로 표준 입력에서 한꺼번에 줄 수도 있습니다.",
     f"debugfs -R 'ls /etc/ssh' {G} 2>/dev/null | tr -s ' ' '\\n' | grep '^ssh_host_' | sed 's:^:rm /etc/ssh/:' | debugfs -w -f - {G}\ndebugfs -R 'ls /etc/ssh' {G}\n\n# 호스트 키가 같은 서버들은 서로를 사칭할 수 있고, 하나의 키가 새면 모두가 위험하다. 우분투는 키가 없으면 첫 부팅에 cloud-init 이나 ssh 패키지 스크립트가 새로 만든다(ssh-keygen -A)",
     SETUP,
     [chk('ssh_host_ 파일이 하나도 없다', f'{dfs("ls /etc/ssh")} | grep -q sshd_config && ! {ls("/etc/ssh")} | grep -q "^ssh_host_"'),
      chk('sshd_config 는 남았다', f'{dfs("cat /etc/ssh/sshd_config")} | grep -q PermitRootLogin'),
      chk('파일시스템 점검이 깨끗하다', f'e2fsck -fn {G} >/dev/null 2>&1')])

# 4
b.nt('셸 기록과 로그 지우기',
     INTRO + '이미지 안의 **셸 기록**(`/root/.bash_history`, `/home/ops/.bash_history`)과 `/var/log` 아래의 **`.log` 파일**(하위 디렉터리 포함)을 모두 지우세요. 디렉터리와 다른 파일은 남겨 둡니다. 기록에는 비밀번호가 남아 있습니다.',
     'ls 로 /var/log 와 /var/log/nginx 를 보고 .log 파일마다 rm 을 합니다. 파일마다 debugfs -w -R "rm 경로" 를 한 번씩 치면 됩니다.',
     f"{{ echo 'rm /root/.bash_history'; echo 'rm /home/ops/.bash_history'\n  for d in /var/log /var/log/nginx; do debugfs -R \"ls $d\" {G} 2>/dev/null | tr -s ' ' '\\n' | grep '\\.log$' | sed \"s:^:rm $d/:\"; done\n}} | debugfs -w -f - {G}\ndebugfs -R 'ls -l /var/log' {G}\n\n# 골든 이미지의 기록·로그는 모든 복제본에 그대로 퍼진다. 셸 기록의 비밀번호, 로그의 IP·토큰이 대표적이다. 이미지를 만들기 전에 비밀값은 바꾸는 것도 함께 한다",
     SETUP,
     [chk('셸 기록이 없다', f'! {exists("/root/.bash_history")} && ! {exists("/home/ops/.bash_history")}'),
      chk('.log 파일이 없다', f'! {ls("/var/log")} | grep -q "\\.log$" && ! {ls("/var/log/nginx")} | grep -q "\\.log$"'),
      chk('디렉터리와 다른 파일은 남았다', f'{dfs("stat /var/log/nginx")} | grep -q "Type: directory" && {dfs("stat /home/ops")} | grep -q "Type: directory" && {dfs("stat /root")} | grep -q "Type: directory" && {exists("/etc/motd")}'),
      chk('파일시스템 점검이 깨끗하다', f'e2fsck -fn {G} >/dev/null 2>&1')])

# 5
b.nt('MAC 에 묶인 네트워크 설정 지우기',
     INTRO + '복제본은 MAC 주소가 다르니 MAC 에 묶인 설정이 있으면 NIC 이름이 바뀌거나 네트워크가 안 올라옵니다. '
     '이미지에서 ① `/etc/udev/rules.d/70-persistent-net.rules` 를 지우고 ② `/etc/netplan/50-cloud-init.yaml` 에서 **`match:` 와 `macaddress:`·`set-name:` 줄을 빼** 다시 넣으세요(나머지 줄은 그대로).',
     'netplan 파일은 debugfs 의 dump 로 꺼내 sed 로 세 줄을 지우고, 원래 파일을 rm 한 뒤 write 로 다시 넣습니다.',
     f"debugfs -w -R 'rm /etc/udev/rules.d/70-persistent-net.rules' {G}\ndebugfs -R 'dump /etc/netplan/50-cloud-init.yaml /tmp/np.yaml' {G}\nsed -i -e '/match:/d' -e '/macaddress:/d' -e '/set-name:/d' /tmp/np.yaml\ndebugfs -w -R 'rm /etc/netplan/50-cloud-init.yaml' {G}\ndebugfs -w -R 'write /tmp/np.yaml /etc/netplan/50-cloud-init.yaml' {G}\ndebugfs -R 'cat /etc/netplan/50-cloud-init.yaml' {G}\n\n# cloud-init 을 쓰는 이미지라면 첫 부팅에 이 파일을 새 MAC 으로 다시 만든다. 예전 배포판의 70-persistent-net.rules 는 MAC 이 바뀐 NIC 에 eth1 처럼 새 이름을 붙여 설정이 맞지 않게 만들었다",
     SETUP,
     [chk('udev 규칙 파일이 없다', f'! {exists("/etc/udev/rules.d/70-persistent-net.rules")} && {dfs("stat /etc/udev/rules.d")} | grep -q "Type: directory"'),
      chk('netplan 에 MAC 줄이 없다', f'{dfs("cat /etc/netplan/50-cloud-init.yaml")} | grep -q "dhcp4: true" && ! {dfs("cat /etc/netplan/50-cloud-init.yaml")} | grep -Eq "match:|macaddress|set-name"'),
      chk('netplan 의 나머지 줄은 그대로다', f'[ "$({dfs("cat /etc/netplan/50-cloud-init.yaml")} | tr -d " ")" = "$(printf \'network:\\nversion:2\\nethernets:\\nens3:\\ndhcp4:true\\n\')" ]'),
      chk('파일시스템 점검이 깨끗하다', f'e2fsck -fn {G} >/dev/null 2>&1')])

# 6
b.nt('템플릿과 VM 오버레이 만들기',
     INTRO + f'정리를 마쳤다고 치고, golden.img(raw)를 **qcow2 템플릿** `{I}/template.qcow2` 로 바꾸고, 그 템플릿을 백킹으로 하는 첫 VM 디스크 `{I}/vm1.qcow2` 를 만드세요(백킹은 전체 경로, 형식 명시). 템플릿은 VM 이 직접 쓰지 않습니다.',
     'qemu-img convert -f raw -O qcow2 로 바꾸고, qemu-img create -f qcow2 -b 템플릿 -F qcow2 로 오버레이를 만듭니다.',
     f"qemu-img convert -f raw -O qcow2 {G} {I}/template.qcow2\nqemu-img create -f qcow2 -b {I}/template.qcow2 -F qcow2 {I}/vm1.qcow2\nqemu-img info --backing-chain {I}/vm1.qcow2\n\n# 템플릿은 chmod 444 로 읽기 전용으로 두면 실수로 VM 에 붙여 쓰는 것을 막는다. 템플릿을 고치면 그 위 오버레이가 모두 깨지니, 새 버전은 새 이름으로 만든다",
     SETUP,
     [chk('template.qcow2 가 golden.img 와 같은 내용의 qcow2 다', f'qemu-img info --output=json {I}/template.qcow2 2>/dev/null | grep -q \'"format": "qcow2"\' && ! qemu-img info --output=json {I}/template.qcow2 | grep -q backing-filename && qemu-img compare -q -f raw -F qcow2 {G} {I}/template.qcow2'),
      chk('vm1.qcow2 가 템플릿 위 오버레이다', f'qemu-img info --output=json {I}/vm1.qcow2 2>/dev/null | grep -q \'"backing-filename": "{I}/template.qcow2"\' && qemu-img info --output=json {I}/vm1.qcow2 | grep -q \'"backing-filename-format": "qcow2"\'')])

b.choice('machine-id 를 어떻게 둘까',
         '골든 이미지를 만들 때 /etc/machine-id 는 어떻게 해 두는 것이 좋을까요?',
         'systemd 가 첫 부팅에 무엇을 보고 새 값을 만드는지 떠올려 보세요.',
         ['빈 파일로 둔다', '아무 값이나 고정해 둔다', '그대로 둔다. 복제본마다 같아도 된다', '/var/lib/dbus/machine-id 만 지운다'], 0,
         'systemd 는 /etc/machine-id 가 비어 있으면 첫 부팅에 새 값을 만들어 씁니다. 같은 값을 두면 복제본들이 DHCP·로그·모니터링에서 한 기계처럼 보입니다. /var/lib/dbus/machine-id 는 보통 /etc/machine-id 를 가리키는 링크입니다.')

b.fill('여러 debugfs 명령 한꺼번에',
       'rm 명령 여러 줄을 표준 입력으로 debugfs 에 한꺼번에 주려 합니다. 빈칸을 고르세요.',
       '명령 파일을 읽는 옵션에 - 를 주면 표준 입력입니다.',
       "printf 'rm /a\\nrm /b\\n' | debugfs -w {0} - golden.img",
       ['-f', '-R', '-c', '-i'], [0],
       '`-f 파일` 은 파일에서 명령을 한 줄씩 읽고, - 는 표준 입력입니다. `-R` 은 명령 하나만, `-c` 는 catastrophic 모드(비트맵을 읽지 않음), `-i` 는 e2image 파일을 엽니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    3: '''debugfs -R 'ls /etc/ssh' /var/lib/libvirt/images/golden.img

# ssh_host_ 로 시작하는 파일을 하나씩 지운다
for f in ssh_host_ecdsa_key ssh_host_ed25519_key ssh_host_rsa_key; do
  debugfs -w -R "rm /etc/ssh/$f" /var/lib/libvirt/images/golden.img
  debugfs -w -R "rm /etc/ssh/$f.pub" /var/lib/libvirt/images/golden.img
done
debugfs -R 'ls /etc/ssh' /var/lib/libvirt/images/golden.img

# 호스트 키가 같은 서버들은 서로를 사칭할 수 있고, 하나의 키가 새면 모두가 위험하다. 우분투는 키가 없으면 첫 부팅에 cloud-init 이나 ssh 패키지 스크립트가 새로 만든다(ssh-keygen -A)''',
    4: '''# 디렉터리마다 .log 파일을 본다. nginx 는 하위 디렉터리다
debugfs -R 'ls /var/log' /var/lib/libvirt/images/golden.img
debugfs -R 'ls /var/log/nginx' /var/lib/libvirt/images/golden.img

debugfs -w -R 'rm /root/.bash_history' /var/lib/libvirt/images/golden.img
debugfs -w -R 'rm /home/ops/.bash_history' /var/lib/libvirt/images/golden.img
debugfs -w -R 'rm /var/log/cloud-init.log' /var/lib/libvirt/images/golden.img
debugfs -w -R 'rm /var/log/syslog.log' /var/lib/libvirt/images/golden.img
debugfs -w -R 'rm /var/log/nginx/access.log' /var/lib/libvirt/images/golden.img

debugfs -R 'ls /var/log' /var/lib/libvirt/images/golden.img

# 골든 이미지의 기록·로그는 모든 복제본에 그대로 퍼진다. 셸 기록의 비밀번호, 로그의 IP·토큰이 대표적이다. 이미지를 만들기 전에 비밀값은 바꾸는 것도 함께 한다''',
})

if __name__ == '__main__':
    preview(b)
