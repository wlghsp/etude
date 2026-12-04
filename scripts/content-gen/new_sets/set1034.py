import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1034: 가상화 단원 72 실습 — libvirt 인터페이스 옵션 퀴즈 465 바로 뒤, 실습 1009 앞에 둔다.
# 근거: 2026-12-04 스토리지·가상화 공개 준비. 가상화 실습 비율 24%(기준 29%). 진짜 명령 실습 우선.
# 샌드박스 linux 에는 libvirt·virt-clone 이 없다. VM 정의 파일을 cp 로 복제했을 때 생기는 문제(같은 UUID·MAC·이름·디스크)를
#   정의 파일에서 grep·sort·uniq 로 찾고 sed 로 고친다. 새 UUID 는 /proc/sys/kernel/random/uuid, MAC 은 KVM 관례 접두사 52:54:00.
# 비교한 세트: 601(XML 의 vCPU·메모리·NIC 모델 고치기), 465(interface 옵션 퀴즈), 1009·1010(도메인·네트워크 XML 고치기).
# 새 각도: 여러 정의 파일을 가로질러 겹치는 값 찾기, virt-clone 이 대신 해 주는 일(UUID·MAC·이름·디스크 바꾸기)을 손으로.

X = "/etc/libvirt/qemu"
I = "/var/lib/libvirt/images"
# mk 이름 uuid mac 디스크 → 정의 파일. web1·web2·db1·db2·cache1 을 만들고, 무작위 하나(o)를 cp 로 clone.xml 에 복제한다.
# 복제와 상관없는 두 VM(p·q)은 사람이 손으로 고치다 MAC 을 똑같이 만들었다.
SETUP = (f"rm -rf {X} {I} /tmp/*.txt /var/tmp/.lab_*; mkdir -p {X} {I}; "
         "rmac() { printf '52:54:00:%02x:%02x:%02x' $(od -An -N3 -tu1 /dev/urandom); }; "
         f"mk() {{ printf \"<domain type='kvm'>\\n  <name>%s</name>\\n  <uuid>%s</uuid>\\n  <memory unit='KiB'>2097152</memory>\\n  <vcpu>2</vcpu>\\n  <devices>\\n    <disk type='file' device='disk'>\\n      <driver name='qemu' type='qcow2'/>\\n      <source file='{I}/%s.qcow2'/>\\n      <target dev='vda' bus='virtio'/>\\n    </disk>\\n    <interface type='network'>\\n      <mac address='%s'/>\\n      <source network='default'/>\\n      <model type='virtio'/>\\n    </interface>\\n  </devices>\\n</domain>\\n\" $1 $(cat /proc/sys/kernel/random/uuid) $1 ${{2:-$(rmac)}} > {X}/$1.xml; : > {I}/$1.qcow2; }}; "
         "set -- web1 web2 db1 db2 cache1; for n in \"$@\"; do echo \"$(od -An -N2 -tu2 /dev/urandom) $n\"; done | sort -n | awk '{print $2}' > /var/tmp/.lab_order; "
         "o=$(sed -n 1p /var/tmp/.lab_order); p=$(sed -n 2p /var/tmp/.lab_order); q=$(sed -n 3p /var/tmp/.lab_order); "
         "for n in \"$@\"; do [ $n = $q ] || mk $n; done; "
         f"dm=$(sed -n \"s/.*<mac address='\\([^']*\\)'.*/\\1/p\" {X}/$p.xml); mk $q $dm; "
         f"cp {X}/$o.xml {X}/clone.xml; : > {I}/clone.qcow2; "
         "echo $o > /var/tmp/.lab_o; echo \"$p $q\" > /var/tmp/.lab_pq; "
         f"sed -n \"s/.*<mac address='\\([^']*\\)'.*/\\1/p\" {X}/$o.xml {X}/$p.xml | sort > /var/tmp/.lab_macs; "
         f"sed -n 's:.*<uuid>\\(.*\\)</uuid>.*:\\1:p' {X}/$o.xml > /var/tmp/.lab_uuid; "
         f"for n in \"$@\"; do sha256sum {X}/$n.xml; done > /var/tmp/.lab_sums")

UUID_RE = '[0-9a-f]\\{8\\}-[0-9a-f]\\{4\\}-[0-9a-f]\\{4\\}-[0-9a-f]\\{4\\}-[0-9a-f]\\{12\\}'
CLONE = f"{X}/clone.xml"
def val(tag_sed, f=CLONE):
    return f"$(sed -n \"{tag_sed}\" {f})"
MAC_SED = "s/.*<mac address='\\([^']*\\)'.*/\\1/p"
UUID_SED = "s:.*<uuid>\\(.*\\)</uuid>.*:\\1:p"
NAME_SED = "s:.*<name>\\(.*\\)</name>.*:\\1:p"
SRC_SED = "s/.*<source file='\\([^']*\\)'.*/\\1/p"
OTHERS_SAME = chk('다른 VM 정의는 그대로다', 'sha256sum -c --quiet /var/tmp/.lab_sums >/dev/null 2>&1')

b = SetBuilder(1034, '정의 파일을 복사해 만든 VM 바로잡기: 겹친 MAC·UUID 찾기, 새 UUID·MAC 주기, 이름과 디스크 바꾸기',
               'VM 정의 파일을 cp 로 복제하면 UUID·MAC·이름·디스크까지 원본과 똑같아집니다. 여러 정의 파일을 가로질러 겹치는 값을 찾고, virt-clone 이 대신 해 주는 일을 sed 로 직접 해서 복제본을 바로잡습니다. 샌드박스에는 libvirt 가 없어 정의 파일만 둡니다.',
               'linux', '가상화', 72, 0, '🪞',
               [{"title": "libvirt 도메인 XML: 일반 메타데이터(name·uuid)", "url": "https://libvirt.org/formatdomain.html#general-metadata"}, {"title": "libvirt 도메인 XML: interface 의 mac", "url": "https://libvirt.org/formatdomain.html#network-interfaces"}, {"title": "virt-clone(1)", "url": "https://manpages.ubuntu.com/manpages/jammy/man1/virt-clone.1.html"}], 1034)
b.use_case = 'VM 정의를 복사해 새 VM 을 만들었더니 네트워크가 끊기거나 정의가 안 될 때, 겹친 MAC·UUID·이름·디스크를 찾아 고칠 수 있어요.'

INTRO = (f'`{X}` 에 VM 정의 파일이 있습니다. 누군가 기존 VM 하나의 정의를 `cp` 로 복사해 `clone.xml` 을 만들었고, 디스크는 `{I}/clone.qcow2` 로 따로 만들어 두었습니다. '
         '정의 파일에서 MAC 은 `<mac address=\'...\'/>`, UUID 는 `<uuid>`, 이름은 `<name>` 줄에 있습니다.\n\n')

# 1
b.nt('겹친 MAC 주소 찾기',
     INTRO + '같은 네트워크에 MAC 이 같은 VM 이 둘이면 서로의 통신이 끊깁니다. 정의 파일 **둘 이상에 나오는 MAC 주소**를 정렬해 한 줄에 하나씩 `/tmp/dup_macs.txt` 에 쓰세요.',
     '모든 정의 파일에서 MAC 값만 뽑아 sort 한 뒤, uniq 의 옵션으로 두 번 이상 나온 줄만 남기세요.',
     f"grep -H \"<mac address\" {X}/*.xml\nsed -n \"{MAC_SED}\" {X}/*.xml | sort | uniq -d > /tmp/dup_macs.txt\ncat /tmp/dup_macs.txt\n\n# 하나는 복제 때문에, 하나는 사람이 손으로 고치다 생겼다. 같은 MAC 이면 스위치(브리지)가 프레임을 어느 쪽에 줄지 모르고 DHCP 도 같은 IP 를 준다",
     SETUP,
     [chk('겹친 MAC 을 모두, 그것만 적었다', '[ -s /tmp/dup_macs.txt ] && [ "$(grep -v "^$" /tmp/dup_macs.txt | tr A-F a-f | sort)" = "$(cat /var/tmp/.lab_macs)" ]')])

# 2
b.nt('복제본에 새 UUID 주기',
     INTRO + f'libvirt 는 UUID 가 같은 VM 을 둘 정의하지 않습니다. `clone.xml` 의 UUID 를 **새로 만든 무작위 UUID** 로 바꾸세요. 다른 정의 파일은 건드리지 마세요.',
     '리눅스 커널은 읽을 때마다 새 무작위 UUID 를 주는 파일을 /proc/sys/kernel/random/ 아래에 둡니다. sed 로 <uuid> 줄의 값만 바꾸세요.',
     f"sed -n \"{UUID_SED}\" {X}/*.xml | sort | uniq -d\nu=$(cat /proc/sys/kernel/random/uuid)\nsed -i \"s:<uuid>.*</uuid>:<uuid>$u</uuid>:\" {CLONE}\ngrep uuid {CLONE}\n\n# UUID 줄을 아예 지워도 libvirt 가 정의할 때 새로 만들어 준다. UUID 가 같고 이름이 다르면 virsh define 이 거부하고, 이름까지 같으면 기존 VM 정의를 고쳐 쓴다",
     SETUP,
     [chk('UUID 가 올바른 형식이다', f'echo "{val(UUID_SED)}" | grep -qx "{UUID_RE}"'),
      chk('UUID 가 다른 어떤 VM 과도 겹치지 않는다', f'[ -z "$(sed -n "{UUID_SED}" {X}/*.xml | sort | uniq -d)" ]'),
      OTHERS_SAME])

# 3
b.nt('복제본에 새 MAC 주기',
     INTRO + f'`clone.xml` 의 MAC 을 KVM 관례 접두사 `52:54:00` 으로 시작하는 **새 MAC** 으로 바꾸세요. 다른 VM 의 MAC 과 겹치면 안 됩니다. 다른 정의 파일은 건드리지 마세요.',
     "뒤 세 바이트는 od 로 /dev/urandom 에서 세 바이트를 읽어 printf '%02x' 로 만들 수 있습니다. 바꾼 뒤 1번처럼 겹치는지 다시 확인하세요.",
     f"m=$(printf '52:54:00:%02x:%02x:%02x' $(od -An -N3 -tu1 /dev/urandom))\necho $m\nsed -i \"s/<mac address='[^']*'/<mac address='$m'/\" {CLONE}\ngrep mac {CLONE}\nsed -n \"{MAC_SED}\" {X}/*.xml | sort | uniq -d   # 복제 쪽 겹침은 사라지고 손으로 만든 겹침 하나만 남는다\n\n# 52:54:00 은 QEMU·KVM 이 쓰는 접두사다. 첫 바이트의 맨 아래 비트가 1 이면 멀티캐스트 주소라 NIC 에 쓸 수 없다. virt-clone 은 이 접두사로 겹치지 않는 MAC 을 골라 준다",
     SETUP,
     [chk('MAC 이 52:54:00 으로 시작하는 올바른 형식이다', f'echo "{val(MAC_SED)}" | grep -qix "52:54:00:[0-9a-f][0-9a-f]:[0-9a-f][0-9a-f]:[0-9a-f][0-9a-f]"'),
      chk('복제본의 MAC 이 다른 VM 과 겹치지 않는다', f'm=$(echo "{val(MAC_SED)}" | tr A-F a-f); [ $(sed -n "{MAC_SED}" {X}/*.xml | tr A-F a-f | grep -cx "$m") = 1 ]'),
      OTHERS_SAME])

# 4
b.nt('이름과 디스크 바꾸기',
     INTRO + f'`clone.xml` 은 이름도 원본과 같고, 디스크도 **원본 VM 의 디스크**를 가리킵니다. 이대로 켜면 두 VM 이 한 디스크를 동시에 써 원본 데이터가 깨집니다. 이름을 `clone` 으로, 디스크를 `{I}/clone.qcow2` 로 바꾸세요. 다른 정의 파일은 건드리지 마세요.',
     '<name> 줄과 <source file=...> 줄을 sed 로 각각 바꿉니다. 경로에 / 가 들어 있으니 sed 의 구분자를 : 나 | 로 바꾸면 편합니다.',
     f"grep -E 'name>|source file' {CLONE}\nsed -i -e 's:<name>.*</name>:<name>clone</name>:' -e \"s|<source file='[^']*'|<source file='{I}/clone.qcow2'|\" {CLONE}\ngrep -E 'name>|source file' {CLONE}\n\n# 디스크 경로를 놓치는 것이 가장 위험하다. QEMU 의 이미지 쓰기 잠금이나 virtlockd 가 두 번째 VM 을 막아 주기도 하지만, 잠금이 꺼졌거나 듣지 않는 공유 스토리지에서는 그대로 켜져 파일시스템이 깨진다",
     SETUP,
     [chk('이름이 clone 이다', f'[ "{val(NAME_SED)}" = clone ]'),
      chk('디스크가 clone.qcow2 다', f'[ "{val(SRC_SED)}" = {I}/clone.qcow2 ]'),
      OTHERS_SAME])

# 5
b.nt('복제본 한 번에 점검하기',
     INTRO + f'복제본을 바로잡았는지 한 번에 확인하는 점검을 해 봅니다. `clone.xml` 의 이름·UUID·MAC·디스크 경로를 모두 고쳐, **어느 값도 다른 VM 정의와 겹치지 않게** 하세요(이름은 `clone`, 디스크는 `{I}/clone.qcow2`). 그리고 네 값이 각각 몇 개의 정의 파일에 나오는지 `값 개수` 형식으로 `/tmp/check.txt` 에 쓰세요(모두 1 이어야 합니다).',
     '앞 문제들을 이어서 하고, 각 값을 grep -l 로 몇 파일에 나오는지 세세요.',
     f"u=$(cat /proc/sys/kernel/random/uuid); m=$(printf '52:54:00:%02x:%02x:%02x' $(od -An -N3 -tu1 /dev/urandom))\nsed -i -e 's:<name>.*</name>:<name>clone</name>:' -e \"s:<uuid>.*</uuid>:<uuid>$u</uuid>:\" -e \"s/<mac address='[^']*'/<mac address='$m'/\" -e \"s|<source file='[^']*'|<source file='{I}/clone.qcow2'|\" {CLONE}\nfor v in '<name>clone</name>' \"$u\" \"$m\" '{I}/clone.qcow2'; do echo \"$v $(grep -lF \"$v\" {X}/*.xml | wc -l)\"; done > /tmp/check.txt\ncat /tmp/check.txt\n\n# virt-clone --original 원본 --name clone --file {I}/clone.qcow2 가 이 네 가지를 한 번에 해 주고 디스크 복사까지 한다. 정의 파일을 cp 로 복사하지 않는 이유다",
     SETUP,
     # 마지막 점검은 기록 형식만 본다. 실제 값이 겹치지 않는지는 앞 두 항목이 clone.xml 에서 직접 확인한다
     [chk('이름·디스크가 바뀌었다', f'[ "{val(NAME_SED)}" = clone ] && [ "{val(SRC_SED)}" = {I}/clone.qcow2 ]'),
      chk('UUID·MAC 이 바뀌어 겹치지 않는다', f'[ "{val(UUID_SED)}" != "$(cat /var/tmp/.lab_uuid)" ] && [ -z "$(sed -n "{UUID_SED}" {X}/*.xml | sort | uniq -d)" ] && m=$(echo "{val(MAC_SED)}" | tr A-F a-f) && [ -n "$m" ] && [ $(sed -n "{MAC_SED}" {X}/*.xml | tr A-F a-f | grep -cx "$m") = 1 ]'),
      chk('점검 결과가 모두 1 이다', '[ $(grep -c . /tmp/check.txt 2>/dev/null) -ge 4 ] && awk \'$NF != 1 {bad=1} END{exit bad}\' /tmp/check.txt'),
      OTHERS_SAME])

b.choice('MAC 이 겹친 두 VM',
         '같은 libvirt 네트워크에 붙은 두 VM 의 MAC 이 같습니다. 어떤 증상이 나타날까요?',
         '스위치와 DHCP 가 MAC 으로 무엇을 구분하는지 떠올려 보세요.',
         ['두 VM 이 같은 IP 를 받거나 통신이 번갈아 끊긴다', '나중에 켠 VM 이 자동으로 새 MAC 을 받는다', 'UUID 가 달라 아무 문제가 없다', 'libvirt 가 두 번째 VM 정의를 거부한다'], 0,
         '브리지는 MAC 으로 프레임을 보낼 포트를 정하고, DHCP 는 MAC 으로 주소를 기억합니다. MAC 이 같으면 응답이 엉뚱한 VM 으로 가거나 같은 IP 가 두 VM 에 나갑니다. libvirt 는 UUID·이름이 같으면 막지만 MAC 겹침은 정의 단계에서 막지 않습니다.')

b.fill('겹친 줄만 남기기',
       '정렬된 MAC 목록에서 두 번 이상 나온 값만 보려 합니다. 빈칸을 고르세요.',
       'uniq 의 옵션 가운데 중복된 줄만 한 번씩 보여 주는 것입니다.',
       "sed -n \"s/.*<mac address='\\([^']*\\)'.*/\\1/p\" *.xml | sort | uniq {0}",
       ['-d', '-u', '-c', '-i'], [0],
       '`uniq -d` 는 연속으로 반복된 줄만 한 번씩 출력합니다. 그래서 앞에 sort 가 필요합니다. `-u` 는 반대로 한 번만 나온 줄, `-c` 는 줄마다 횟수를 붙입니다.')

if __name__ == '__main__':
    preview(b)
