import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1033: 가상화 단원 72 실습 — virsh 볼륨 퀴즈 474 바로 뒤, 호스트 인터페이스 퀴즈 475 앞에 둔다.
# 근거: 2026-12-04 스토리지·가상화 공개 준비. 가상화 실습 비율 23%(기준 29%). 진짜 명령 실습 우선.
# 샌드박스 linux 에는 libvirt 가 없다. 대신 libvirt 가 실제로 쓰는 두 곳, 도메인 정의 파일(/etc/libvirt/qemu/*.xml)과
#   이미지 디렉터리(/var/lib/libvirt/images)를 그대로 만들어 두고 grep·find·du·comm 으로 맞춰 본다. 이미지는 희소 파일(truncate)에
#   일부만 실제 데이터를 써서 ls 크기와 du 크기가 다르다.
# 비교한 세트: 609(virsh 출력 샘플로 안 쓰는 볼륨 찾기), 474(vol 명령 퀴즈), 583(시작 실패 상황집).
# 새 각도: 출력 샘플이 아니라 정의 파일과 디스크를 직접 대조한다. 고아 이미지, 없는 디스크를 가리키는 VM, shareable 없이 두 VM 이
#   같이 쓰는 디스크, 고아가 실제로 차지하는 공간, 지우지 않고 격리 디렉터리로 옮기기.

I = "/var/lib/libvirt/images"
X = "/etc/libvirt/qemu"

def dom(name, disks):
    body = ''.join(disks)
    return (f"<domain type='kvm'>\\n  <name>{name}</name>\\n  <memory unit='KiB'>2097152</memory>\\n  <vcpu>2</vcpu>\\n"
            f"  <os><type arch='x86_64' machine='q35'>hvm</type></os>\\n  <devices>\\n{body}"
            f"    <interface type='network'><source network='default'/><model type='virtio'/></interface>\\n  </devices>\\n</domain>\\n")

def disk(path, dev, shareable=False, device='disk', fmt='qcow2'):
    sh = "      <shareable/>\\n" if shareable else ""
    return (f"    <disk type='file' device='{device}'>\\n      <driver name='qemu' type='{fmt}'/>\\n      <source file='{path}'/>\\n"
            f"      <target dev='{dev}' bus='virtio'/>\\n{sh}    </disk>\\n")

BLOCK = "    <disk type='block' device='disk'>\\n      <driver name='qemu' type='raw'/>\\n      <source dev='/dev/sdb'/>\\n      <target dev='vdc' bus='virtio'/>\\n    </disk>\\n"

DOMS = {
    'web1': dom('web1', [disk(f'{I}/web1.qcow2', 'vda'), disk(f'{I}/shared-data.raw', 'vdb', fmt='raw'), disk(f'{I}/ubuntu-22.04.iso', 'sda', device='cdrom', fmt='raw').replace("bus='virtio'", "bus='sata'")]),
    'web2': dom('web2', [disk(f'{I}/web2.qcow2', 'vda'), disk(f'{I}/shared-data.raw', 'vdb', fmt='raw')]),
    'db1': dom('db1', [disk(f'{I}/db1.qcow2', 'vda'), disk(f'{I}/db-data.raw', 'vdb', shareable=True, fmt='raw'), BLOCK]),
    'db2': dom('db2', [disk(f'{I}/db2.qcow2', 'vda'), disk(f'{I}/db-data.raw', 'vdb', shareable=True, fmt='raw')]),
    'report': dom('report', [disk(f'{I}/report.qcow2', 'vda')]),
}

# 정의 파일·이미지 만들기. 후보 다섯 개 가운데 무작위 몇 개만 legacy VM 이 쓰고 나머지는 고아가 된다(적어도 셋).
SETUP = (f"rm -rf {I} {X} /tmp/*.txt /var/tmp/.lab_*; mkdir -p {I} {X}; "
         + ''.join(f"printf \"{xml}\" > {X}/{n}.xml; " for n, xml in DOMS.items())
         + f"for f in web1.qcow2 web2.qcow2 db1.qcow2 db2.qcow2 shared-data.raw db-data.raw ubuntu-22.04.iso test-old.qcow2 build-tmp.raw web1-old.qcow2 clone-db1.qcow2 legacy-app.qcow2; do "
         f"truncate -s $(( 10 + $(od -An -N1 -tu1 /dev/urandom) % 30 ))G {I}/$f; head -c $(( 100 + $(od -An -N2 -tu2 /dev/urandom) % 3000 ))K /dev/urandom | dd of={I}/$f conv=notrunc status=none; done; "
         "set -- $(for c in test-old.qcow2 build-tmp.raw web1-old.qcow2 clone-db1.qcow2 legacy-app.qcow2; do echo \"$(od -An -N2 -tu2 /dev/urandom) $c\"; done | sort -n | awk '{print $2}'); "
         "k=$(( $(od -An -N1 -tu1 /dev/urandom) % 3 )); "
         f"printf \"<domain type='kvm'>\\n  <name>legacy</name>\\n  <devices>\\n\" > {X}/legacy.xml; "
         f"i=0; for c in \"$@\"; do [ $i -lt $k ] && printf \"    <disk type='file' device='disk'>\\n      <source file='{I}/%s'/>\\n      <target dev='vd%s' bus='virtio'/>\\n    </disk>\\n\" $c $(echo a b c | cut -d' ' -f$((i+1))) >> {X}/legacy.xml; i=$((i+1)); done; "
         f"printf \"  </devices>\\n</domain>\\n\" >> {X}/legacy.xml; "
         # 정답: 쓰이는 파일 목록과 고아 목록
         f"grep -ho \"source file='[^']*'\" {X}/*.xml | cut -d\"'\" -f2 | sort -u > /var/tmp/.lab_used; "
         f"find {I} -maxdepth 1 -type f | sort | comm -23 - /var/tmp/.lab_used > /var/tmp/.lab_orphans; "
         f"for f in $(cat /var/tmp/.lab_used); do [ -e $f ] && stat -c '%n %i %s %Y' $f; done > /var/tmp/.lab_usedstat; true")

b = SetBuilder(1033, 'VM 디스크 정리: 정의 파일과 이미지 디렉터리 맞춰 보기, 고아 이미지, 없는 디스크, 같이 쓰는 디스크, 차지하는 공간, 격리로 옮기기',
               'libvirt 호스트에 쌓인 디스크 이미지를 VM 정의 파일(/etc/libvirt/qemu/*.xml)과 직접 맞춰 봅니다. 어느 VM 도 쓰지 않는 이미지, 없는 파일을 가리키는 VM, shareable 없이 두 VM 이 함께 쓰는 디스크를 찾고, 고아 이미지가 실제로 차지하는 공간을 재고, 지우지 않고 격리 디렉터리로 옮깁니다. 샌드박스에는 libvirt 가 없어 정의 파일과 이미지만 둡니다.',
               'linux', '가상화', 72, 0, '🧹',
               [{"title": "libvirt 도메인 XML: disk 요소", "url": "https://libvirt.org/formatdomain.html#hard-drives-floppy-disks-cdroms"}, {"title": "du(1)", "url": "https://man7.org/linux/man-pages/man1/du.1.html"}, {"title": "comm(1)", "url": "https://man7.org/linux/man-pages/man1/comm.1.html"}], 1033)
b.use_case = 'VM 호스트 디스크가 차서 정리할 때, 어느 VM 도 안 쓰는 이미지와 위험하게 같이 쓰는 디스크를 정의 파일로 가려 안전하게 치울 수 있어요.'

INTRO = (f'이 호스트의 VM 정의는 `{X}/*.xml`(virsh dumpxml 과 같은 내용)에, 디스크 이미지는 `{I}` 에 있습니다. '
         "VM 이 쓰는 파일은 `<disk type='file'>` 의 `<source file='...'/>` 에 경로로 적혀 있습니다(CD-ROM 도 같습니다). `type='block'` 디스크는 장치라 이 디렉터리와 상관없습니다.\n\n")

# 1
b.nt('어느 VM 도 쓰지 않는 이미지',
     INTRO + f'`{I}` 바로 아래 파일 가운데 **어느 VM 정의에도 나오지 않는** 이미지의 전체 경로를 이름순으로 한 줄에 하나씩 `/tmp/orphans.txt` 에 쓰세요. 아직 옮기거나 지우지는 않습니다.',
     "정의 파일들에서 source file='...' 의 경로만 뽑아 정렬하고(grep 의 -o 는 맞은 부분만, -h 는 파일 이름 없이 출력합니다), 이미지 디렉터리의 파일 목록과 comm 으로 비교하세요. comm 은 두 입력이 모두 정렬돼 있어야 합니다.",
     f"grep -ho \"source file='[^']*'\" {X}/*.xml | cut -d\"'\" -f2 | sort -u > /tmp/used.txt\nfind {I} -maxdepth 1 -type f | sort > /tmp/all.txt\ncomm -23 /tmp/all.txt /tmp/used.txt > /tmp/orphans.txt\ncat /tmp/orphans.txt\n\n# 실제 호스트에서는 virsh list --all 로 정의된 VM 전부의 virsh domblklist 를 모으는 것과 같다. 꺼져 있는 VM(정의만 있는 것)의 디스크도 \"쓰는\" 디스크다",
     SETUP,
     [chk('고아 이미지를 모두, 그것만 적었다', '[ -s /tmp/orphans.txt ] && [ "$(grep -v "^$" /tmp/orphans.txt)" = "$(cat /var/tmp/.lab_orphans)" ]')])

# 2
b.nt('없는 디스크를 가리키는 VM',
     INTRO + '정의에는 디스크가 있는데 그 파일이 실제로 없는 VM 이 있습니다(그 VM 은 켜지지 않습니다). `VM이름 없는파일경로` 형식으로 `/tmp/missing.txt` 에 쓰세요. VM 이름은 정의 파일의 `<name>` 입니다.',
     '정의 파일마다 source file 경로를 뽑아 [ -e ] 로 있는지 보세요. 정의 파일 이름과 <name> 이 같다고 가정하지 말고 <name> 에서 읽으세요.',
     f"for x in {X}/*.xml; do\n  n=$(sed -n 's:.*<name>\\(.*\\)</name>.*:\\1:p' $x)\n  grep -o \"source file='[^']*'\" $x | cut -d\"'\" -f2 | while read f; do [ -e \"$f\" ] || echo \"$n $f\"; done\ndone > /tmp/missing.txt\ncat /tmp/missing.txt\n\n# 이미지를 정리하다 쓰는 디스크를 지운 경우가 많다. 백업에서 되살리거나, 필요 없는 VM 이면 virsh undefine 으로 정의도 지운다",
     SETUP,
     [chk('VM 과 없는 파일을 적었다', f'[ "$(grep -v "^$" /tmp/missing.txt 2>/dev/null | tr -s " ")" = "report {I}/report.qcow2" ]')])

# 3
b.nt('shareable 없이 두 VM 이 같이 쓰는 디스크',
     INTRO + '한 디스크 파일을 VM 둘 이상이 함께 쓰면서 그 디스크 정의에 `<shareable/>` 이 없으면, 두 VM 이 동시에 켜졌을 때 파일시스템이 깨질 수 있습니다(QEMU 의 이미지 잠금이 막아 주기도 하지만, 잠금이 꺼진 환경에서는 그대로 깨집니다). 이렇게 **위험하게 같이 쓰는 파일의 경로**를 `/tmp/shared.txt` 에 쓰세요. `<shareable/>` 을 붙여 의도적으로 같이 쓰는 디스크는 해당하지 않습니다.',
     'source file 경로마다 몇 개의 정의에 나오는지 세어 둘 이상인 것을 고르고, 그 디스크 블록 안에 shareable 이 있는지 보세요. 디스크 블록은 <disk 부터 </disk> 까지입니다.',
     f"# 디스크 블록마다 \"경로 shareable여부\" 를 한 줄로\nawk -v q=\"'\" '/<disk /{{f=\"\"; s=0}} /source file=/{{split($0, a, q); f=a[2]}} /<shareable/{{s=1}} /<\\/disk>/{{if (f != \"\") print f, s}}' {X}/*.xml | sort > /tmp/disks.txt\ncat /tmp/disks.txt\nawk '{{n[$1]++; if ($2 == 0) bad[$1] = 1}} END{{for (f in n) if (n[f] > 1 && bad[f]) print f}}' /tmp/disks.txt > /tmp/shared.txt\ncat /tmp/shared.txt\n\n# db-data.raw 는 두 VM 모두 shareable 이라 클러스터 파일시스템(OCFS2·GFS2 등)용으로 의도한 것이다. shared-data.raw 는 그런 표시가 없어, ext4 같은 일반 파일시스템을 두 VM 이 동시에 마운트하면 데이터가 깨진다",
     SETUP,
     [chk('위험하게 같이 쓰는 파일을 적었다', f'[ "$(grep -v "^$" /tmp/shared.txt 2>/dev/null)" = "{I}/shared-data.raw" ]')])

# 4
b.nt('고아 이미지가 실제로 차지하는 공간',
     INTRO + '고아 이미지(어느 VM 도 쓰지 않는 것)를 치우면 디스크가 실제로 얼마나 비는지 KiB 단위 정수로 `/tmp/reclaim.txt` 에 쓰세요. 이미지는 희소 파일이라 `ls -l` 의 크기가 아니라 실제로 할당된 블록이 기준입니다.',
     'du 는 할당된 블록을, du --apparent-size 나 ls -l 은 파일 길이를 셉니다. du -k 로 고아 이미지들의 합을 구하세요(-c 로 합계 줄을 받을 수 있습니다).',
     f"grep -ho \"source file='[^']*'\" {X}/*.xml | cut -d\"'\" -f2 | sort -u > /tmp/used.txt\nfind {I} -maxdepth 1 -type f | sort | comm -23 - /tmp/used.txt > /tmp/orph.txt\nls -l $(cat /tmp/orph.txt)\ndu -k $(cat /tmp/orph.txt)\ndu -ck $(cat /tmp/orph.txt) | tail -1 | cut -f1 > /tmp/reclaim.txt\ncat /tmp/reclaim.txt\n\n# 희소 이미지는 ls 로 수십 GB 여도 실제로는 몇 MB 일 수 있다. 정리 효과를 말할 때는 du 값으로 말한다",
     SETUP,
     [chk('실제 공간이 맞다', 'v=$(tr -d " \\n" < /tmp/reclaim.txt 2>/dev/null); a=$(du -ck $(cat /var/tmp/.lab_orphans) | tail -1 | cut -f1); [ -n "$v" ] && [ "$v" = "$a" ]')])

# 5
b.nt('지우지 말고 격리 디렉터리로 옮기기',
     INTRO + f'고아 이미지를 바로 지우는 대신 `{I}/quarantine/` 디렉터리로 **옮기세요**(이름은 그대로). 한동안 아무도 찾지 않으면 그때 지웁니다. VM 이 쓰는 이미지는 하나도 건드리면 안 됩니다.',
     '1번처럼 고아 목록을 만든 뒤 mv 로 옮깁니다. 목록을 인자로 넘길 때는 xargs 를 쓰고, -r 을 붙이면 목록이 비었을 때 명령을 실행하지 않습니다. 같은 파일시스템 안의 mv 는 데이터를 복사하지 않고 이름만 옮겨 빠릅니다.',
     f"mkdir -p {I}/quarantine\ngrep -ho \"source file='[^']*'\" {X}/*.xml | cut -d\"'\" -f2 | sort -u > /tmp/used.txt\nfind {I} -maxdepth 1 -type f | sort | comm -23 - /tmp/used.txt | xargs -r mv -t {I}/quarantine/\nls {I} {I}/quarantine\n\n# 고아처럼 보여도 정의 없이 수동으로 qemu 를 띄운 경우, 다른 호스트가 NFS 로 같은 디렉터리를 쓰는 경우가 있다. 지우기 전에 격리 기간을 두면 되돌릴 수 있다",
     SETUP,
     [chk('고아 이미지가 모두 격리 디렉터리로 옮겨졌다', f'while read f; do [ -f {I}/quarantine/$(basename $f) ] && [ ! -e $f ] || exit 1; done < /var/tmp/.lab_orphans'),
      chk('VM 이 쓰는 이미지는 그대로다', '[ -s /var/tmp/.lab_usedstat ] && while read n rest; do [ "$(stat -c "%i %s %Y" $n 2>/dev/null)" = "$rest" ] || exit 1; done < /var/tmp/.lab_usedstat')])

b.choice('ls 는 40G 인데 du 는 12M',
         '희소 raw 이미지 web1-old.raw 를 `ls -lh` 로 보면 40G, `du -h` 로 보면 12M 입니다. 이 파일을 지우면 디스크에서 얼마가 빌까요?',
         '두 명령이 각각 무엇을 세는지 떠올려 보세요.',
         ['약 12M. du 가 실제로 할당된 블록을 센다', '40G. ls 가 파일의 진짜 크기다', '40G 와 12M 의 차이만큼', '이미지 파일은 지워도 공간이 바로 돌아오지 않는다'], 0,
         '희소 파일(raw 이미지 등)은 쓰지 않은 부분에 블록을 할당하지 않습니다. ls -l 은 파일 길이를, du 는 실제로 할당된 블록을 셉니다. 지웠을 때 돌아오는 공간은 du 값입니다. 단, 그 파일을 연 프로세스가 있으면 프로세스가 놓을 때까지 돌아오지 않습니다. qcow2 는 쓴 만큼만 파일이 커져 ls 와 du 가 비슷하고, 가상 크기는 qemu-img info 의 virtual size 로 봅니다.')

b.fill('두 목록에서 한쪽에만 있는 줄',
       '정렬된 all.txt(모든 이미지)와 used.txt(쓰는 이미지)에서 all.txt 에만 있는 줄을 뽑으려 합니다. 빈칸을 고르세요.',
       'comm 은 세 칸(첫 파일에만, 둘째 파일에만, 둘 다)을 내놓고, 숫자 옵션은 그 칸을 숨깁니다.',
       'comm {0} all.txt used.txt',
       ['-23', '-13', '-12', '-3'], [0],
       '-2 는 둘째 파일에만 있는 줄을, -3 은 둘 다에 있는 줄을 숨기므로 -23 이면 첫 파일에만 있는 줄이 남습니다. -12 는 둘 다에 있는 줄만 남깁니다. 두 입력이 정렬돼 있어야 결과가 맞습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''# 정의에 적힌 파일과 실제로 있는 파일을 견준다
grep -e '<name>' -e 'source file' /etc/libvirt/qemu/*.xml
ls /var/lib/libvirt/images

echo 'report /var/lib/libvirt/images/report.qcow2' > /tmp/missing.txt

# 이미지를 정리하다 쓰는 디스크를 지운 경우가 많다. 백업에서 되살리거나, 필요 없는 VM 이면 virsh undefine 으로 정의도 지운다''',
    3: EX + '''cd /etc/libvirt/qemu

# 두 번 이상 나오는 파일만 본다
grep -ho "source file='[^']*'" *.xml | sort | uniq -d

# 그 디스크 정의에 <shareable/> 이 있는지 본다
grep -A3 -e db-data.raw -e shared-data.raw *.xml

echo /var/lib/libvirt/images/shared-data.raw > /tmp/shared.txt

# db-data.raw 는 두 VM 모두 shareable 이라 클러스터 파일시스템(OCFS2·GFS2 등)용으로 의도한 것이다. shared-data.raw 는 그런 표시가 없어, ext4 같은 일반 파일시스템을 두 VM 이 동시에 마운트하면 데이터가 깨진다''',
})

if __name__ == '__main__':
    preview(b)
