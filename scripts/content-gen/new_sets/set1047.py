import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1047: 가상화 단원 72 실습 — 골든 이미지 sysprep 실습 1046 바로 뒤에 둔다.
# 근거: 2026-12-04 스토리지·가상화 공개 준비. 가상화 실습 비율 28.5%(기준 29%). 진짜 명령 실습 우선.
# 다른 하이퍼바이저(VMware·VirtualBox·Hyper-V)에서 넘어온 디스크를 KVM 용 qcow2 로 들여오는 일. 확장자 대신 qemu-img info 로 형식 확인,
#   vmdk·vdi 변환(압축 포함), 오래된 qcow2(compat 0.10)를 제자리에서 amend, 여러 파일로 나뉜 vmdk(디스크립터+extent), OVA(tar) 풀기.
# 비교한 세트: 1039(raw→qcow2, measure, resize, check), 1036(백킹 체인), 459·460(qemu-img 퀴즈).
# 새 각도: 남의 형식을 들여오기. 확장자가 거짓말하는 파일, 디스크립터만 옮기면 안 되는 vmdk, OVA 안의 디스크.
# 원본 raw 는 setup 이 /var/tmp/.lab_src 에 숨겨 두고 채점이 compare 로 내용을 확인한다. disk1.img 의 진짜 형식(vpc 또는 vdi)은 무작위다.

I = "/var/lib/libvirt/images"
IM = "/srv/import"
VM = "/srv/vmware"
SRC = "/var/tmp/.lab_src"
SETUP = (f"rm -rf {IM} {VM} {I} /tmp/*.txt /tmp/ova /var/tmp/.lab_*; mkdir -p {IM} {VM} {I} {SRC} /var/tmp/.lab_ova && cd {SRC} && "
         "for n in web db old disk1 app files; do truncate -s 64M $n.raw; done && "
         "dd if=/dev/urandom of=web.raw bs=1M count=2 seek=8 conv=notrunc status=none && "
         "seq 1 400000 > /var/tmp/.lab_seq && dd if=/var/tmp/.lab_seq of=db.raw bs=1M seek=4 conv=notrunc status=none && rm /var/tmp/.lab_seq && "
         "for n in old disk1 app files; do dd if=/dev/urandom of=$n.raw bs=1M count=1 seek=$(od -An -N1 -tu1 /dev/urandom | tr -d ' ' | awk '{print $1 % 50 + 1}') conv=notrunc status=none; done && "
         "truncate -s 3G big.raw && dd if=/dev/urandom of=big.raw bs=1M count=1 seek=2600 conv=notrunc status=none && "
         f"qemu-img convert -f raw -O vmdk web.raw {IM}/web.vmdk && "
         f"qemu-img convert -f raw -O vdi db.raw {IM}/db.vdi && "
         f"qemu-img convert -f raw -O vhdx files.raw {IM}/files.vhdx && "
         f"qemu-img convert -f raw -O qcow2 -o compat=0.10 old.raw {IM}/old.qcow2 && "
         "set -- vpc vdi; [ $(( $(od -An -N1 -tu1 /dev/urandom) % 2 )) = 0 ] && set -- vdi vpc; "
         f"qemu-img convert -f raw -O $1 disk1.raw {IM}/disk1.img && "
         f"printf 'db.vdi vdi\\ndisk1.img %s\\nfiles.vhdx vhdx\\nold.qcow2 qcow2\\nweb.vmdk vmdk\\n' $1 > /var/tmp/.lab_formats && "
         f"stat -c %i {IM}/old.qcow2 > /var/tmp/.lab_ino && "
         f"qemu-img convert -f raw -O vmdk -o subformat=twoGbMaxExtentSparse big.raw {VM}/big.vmdk && "
         "qemu-img convert -f raw -O vmdk -o subformat=streamOptimized app.raw /var/tmp/.lab_ova/crm-disk1.vmdk && cd /var/tmp/.lab_ova && "
         "printf '<?xml version=\"1.0\"?>\\n<Envelope>\\n  <References>\\n    <File ovf:id=\"file1\" ovf:href=\"crm-disk1.vmdk\"/>\\n  </References>\\n"
         "  <DiskSection>\\n    <Disk ovf:diskId=\"vmdisk1\" ovf:fileRef=\"file1\" ovf:capacity=\"64\" ovf:capacityAllocationUnits=\"byte * 2^20\" "
         "ovf:format=\"http://www.vmware.com/interfaces/specifications/vmdk.html#streamOptimized\"/>\\n  </DiskSection>\\n</Envelope>\\n' > crm.ovf && "
         "sha256sum crm.ovf crm-disk1.vmdk | sed 's/^\\([0-9a-f]*\\)  \\(.*\\)/SHA256(\\2)= \\1/' > crm.mf && "
         f"tar cf {VM}/crm.ova crm.ovf crm.mf crm-disk1.vmdk && cd / && rm -rf /var/tmp/.lab_ova")

def fmt(f):
    return f"qemu-img info {f} 2>/dev/null | grep -q '^file format: qcow2$'"
def same(raw, f):
    return f"qemu-img compare -q -f raw {SRC}/{raw} {f} 2>/dev/null"

b = SetBuilder(1047, '다른 하이퍼바이저 디스크 들여오기: 진짜 형식 확인, vmdk 변환, vdi 압축 변환, 오래된 qcow2 올리기, 나뉜 vmdk, OVA 풀기',
               'VMware·VirtualBox·Hyper-V 에서 넘어온 디스크를 KVM 에서 쓸 qcow2 로 들여옵니다. 확장자 대신 qemu-img info 로 진짜 형식을 확인하고, vmdk·vdi 를 변환하고, 오래된 qcow2 를 제자리에서 올리고, 여러 파일로 나뉜 vmdk 와 OVA 묶음을 다룹니다.',
               'linux', '가상화', 72, 0, '📦',
               [{"title": "qemu-img(1)", "url": "https://www.qemu.org/docs/master/tools/qemu-img.html"}, {"title": "QEMU 디스크 이미지 형식", "url": "https://www.qemu.org/docs/master/system/images.html"}, {"title": "OVF 표준 (DMTF)", "url": "https://www.dmtf.org/standards/ovf"}], 1047)
b.use_case = 'VMware 나 VirtualBox 에서 쓰던 VM 을 KVM 으로 옮길 때, 디스크 형식을 확인하고 qcow2 로 바꿔 들여올 수 있어요.'

INTRO = (f'다른 하이퍼바이저에서 쓰던 VM 디스크를 KVM 으로 옮겨 왔습니다. 낱개 디스크는 `{IM}` 에, VMware 에서 내보낸 것은 `{VM}` 에 있습니다. '
         f'KVM 에서 쓸 디스크는 `{I}` 에 qcow2 로 만듭니다. 원본은 지우거나 바꾸지 마세요(4번만 예외).\n\n')

# 1
b.nt('확장자 말고 진짜 형식 보기',
     INTRO + f'`{IM}` 의 파일 5개 각각의 **진짜 이미지 형식**을 `파일이름 형식` 꼴로 한 줄씩, 파일 이름 순서대로 `/tmp/formats.txt` 에 쓰세요. '
     '형식 이름은 qemu-img 가 부르는 이름(예: qcow2, vmdk)을 씁니다. 확장자를 믿지 마세요.',
     'qemu-img info 파일 의 file format: 줄이 형식입니다. for 로 돌며 basename 과 함께 적으세요. ls 는 이름 순서로 나옵니다.',
     f"for f in {IM}/*; do echo \"$(basename $f) $(qemu-img info $f | sed -n 's/^file format: //p')\"; done > /tmp/formats.txt\ncat /tmp/formats.txt\n\n# Hyper-V 의 옛 VHD 는 qemu-img 에서 vpc 라고 부른다. 확장자 .img 는 보통 raw 라고 여기지만 아무 형식이나 될 수 있다. 형식을 잘못 알고 -f raw 로 다루면 머리말까지 디스크 내용으로 보게 된다",
     SETUP,
     [chk('파일 5개의 형식을 이름 순서로 바르게 적었다', '[ "$(tr -s " \\t" " " < /tmp/formats.txt 2>/dev/null | sed "s/ *$//")" = "$(cat /var/tmp/.lab_formats)" ]')])

# 2
b.nt('VMware 디스크 변환하기',
     INTRO + f'`{IM}/web.vmdk` 를 같은 내용의 qcow2 `{I}/web.qcow2` 로 바꾸세요. 만든 뒤 두 이미지가 VM 에게 똑같이 보이는지 확인해 보세요.',
     'qemu-img convert -f 원본형식 -O qcow2 원본 대상. 확인은 qemu-img compare 원본 대상 입니다.',
     f"qemu-img convert -f vmdk -O qcow2 {IM}/web.vmdk {I}/web.qcow2\nqemu-img compare {IM}/web.vmdk {I}/web.qcow2\n\n# 옮긴 VM 의 정의에서도 디스크 형식(driver type)을 qcow2 로, 버스를 virtio 로 바꾼다. 윈도 게스트는 virtio 드라이버를 먼저 넣어야 부팅된다",
     SETUP,
     [chk('web.qcow2 가 qcow2 다', fmt(f'{I}/web.qcow2')),
      chk('원본과 내용이 같다', same('web.raw', f'{I}/web.qcow2')),
      chk('원본 web.vmdk 는 그대로다', f"qemu-img info {IM}/web.vmdk 2>/dev/null | grep -q '^file format: vmdk$' && {same('web.raw', f'{IM}/web.vmdk')}")])

# 3
b.nt('VirtualBox 디스크를 압축해 변환하기',
     INTRO + f'`{IM}/db.vdi` 를 `{I}/db.qcow2` 로 바꾸되, 보관용이라 **qcow2 압축**을 켜서 만드세요. 만든 뒤 압축된 클러스터가 있는지 점검 결과로 확인해 보세요.',
     'convert 에 -c 를 주면 qcow2 클러스터를 압축해 씁니다. qemu-img check 의 마지막 줄에 compressed clusters 비율이 나옵니다.',
     f"qemu-img convert -c -f vdi -O qcow2 {IM}/db.vdi {I}/db.qcow2\nqemu-img check {I}/db.qcow2\nls -l {IM}/db.vdi {I}/db.qcow2\n\n# 압축은 변환할 때만 되고, VM 이 나중에 쓰는 데이터는 압축되지 않는다. 읽을 때 풀어야 해서 느리니 보관·배포용 이미지에 쓴다",
     SETUP,
     [chk('db.qcow2 가 qcow2 다', fmt(f'{I}/db.qcow2')),
      chk('원본과 내용이 같다', same('db.raw', f'{I}/db.qcow2')),
      chk('압축된 클러스터가 있다', f"qemu-img check {I}/db.qcow2 2>/dev/null | grep -q 'compressed clusters' && ! qemu-img check {I}/db.qcow2 2>/dev/null | grep -q ' 0.00% compressed'")])

# 4
b.nt('오래된 qcow2 를 제자리에서 올리기',
     INTRO + f'`{IM}/old.qcow2` 는 아주 오래된 qcow2(호환 수준 0.10)라 lazy_refcounts 같은 기능을 쓸 수 없습니다. '
     '이 파일을 **새로 만들지 말고 제자리에서** 호환 수준 1.1 로 올리세요. 내용은 그대로여야 합니다.',
     'qemu-img info 의 compat 를 보세요. qemu-img amend -o 옵션=값 은 이미지를 다시 만들지 않고 형식 옵션을 바꿉니다.',
     f"qemu-img info {IM}/old.qcow2 | grep compat\nqemu-img amend -f qcow2 -o compat=1.1 {IM}/old.qcow2\nqemu-img info {IM}/old.qcow2 | grep compat\n\n# amend 는 VM 이 그 이미지를 쓰고 있지 않을 때 한다. 반대로 -o compat=0.10 을 주면 옛 QEMU 가 읽을 수 있게 다시 내릴 수도 있다",
     SETUP,
     [chk('호환 수준이 1.1 이다', f"qemu-img info --output=json {IM}/old.qcow2 2>/dev/null | grep -q '\"compat\": \"1.1\"'"),
      chk('내용이 그대로다', same('old.raw', f'{IM}/old.qcow2')),
      chk('같은 파일을 제자리에서 바꿨다', f'[ "$(stat -c %i {IM}/old.qcow2 2>/dev/null)" = "$(cat /var/tmp/.lab_ino)" ]')])

# 5
b.nt('여러 파일로 나뉜 vmdk 변환하기',
     INTRO + f'`{VM}` 에는 VMware 가 2GB 단위로 나눠 저장한 디스크 하나가 파일 3개(`big.vmdk`, `big-s001.vmdk`, `big-s002.vmdk`)로 들어 있습니다. '
     f'이 디스크 **전체**를 `{I}/big.qcow2` 로 바꾸세요.',
     'big.vmdk 는 작은 텍스트(디스크립터)이고 실제 데이터는 -s00N 파일들에 있습니다. head 로 디스크립터를 읽어 보고, convert 에는 디스크립터를 줍니다.',
     f"head -20 {VM}/big.vmdk\nqemu-img convert -f vmdk -O qcow2 {VM}/big.vmdk {I}/big.qcow2\nqemu-img info {I}/big.qcow2\n\n# 디스크립터의 extent 줄이 데이터 파일 이름을 상대 경로로 가리키니, 옮길 때는 파일 셋을 같은 디렉터리에 함께 둔다. 데이터 파일 하나만 변환하면 열리지 않거나 디스크 일부만 나온다",
     SETUP,
     [chk('big.qcow2 가 qcow2 다', fmt(f'{I}/big.qcow2')),
      chk('디스크 전체(3GiB)가 원본과 같다', f"qemu-img info --output=json {I}/big.qcow2 2>/dev/null | grep -q '\"virtual-size\": 3221225472' && {same('big.raw', f'{I}/big.qcow2')}")])

# 6
b.nt('OVA 묶음에서 디스크 꺼내기',
     INTRO + f'`{VM}/crm.ova` 는 VMware 에서 내보낸 VM 묶음(OVA)입니다. 이 묶음을 `/tmp/ova` 에 풀고, 그 안의 OVF 가 가리키는 디스크를 `{I}/crm.qcow2` 로 바꾸세요.',
     'OVA 는 tar 묶음입니다. tar tf 로 목록을, tar xf 묶음 -C 디렉터리 로 풀고, .ovf 의 File href 가 가리키는 vmdk 를 convert 합니다.',
     f"mkdir -p /tmp/ova && tar xf {VM}/crm.ova -C /tmp/ova\nls /tmp/ova\ngrep href /tmp/ova/crm.ovf\nqemu-img convert -f vmdk -O qcow2 /tmp/ova/crm-disk1.vmdk {I}/crm.qcow2\n\n# OVA 안의 vmdk 는 보통 streamOptimized(압축된 스트림) 형식이라 그대로 VM 에 붙이지 않고 변환해서 쓴다. .mf 파일의 해시로 내려받은 묶음이 온전한지 sha256sum 으로 확인할 수 있다",
     SETUP,
     [chk('/tmp/ova 에 묶음을 풀었다', '[ -f /tmp/ova/crm.ovf ] && [ -f /tmp/ova/crm.mf ]'),
      chk('crm.qcow2 가 qcow2 다', fmt(f'{I}/crm.qcow2')),
      chk('OVF 가 가리키는 디스크와 내용이 같다', same('app.raw', f'{I}/crm.qcow2'))])

b.choice('형식을 밝혀 쓰는 이유',
         '자동 감지가 되는데도 qemu-img 나 QEMU 에 -f raw 처럼 이미지 형식을 밝혀 주는 것이 좋다고 합니다. 가장 큰 이유는 무엇일까요?',
         'raw 디스크 앞부분에는 게스트가 아무 바이트나 쓸 수 있다는 점을 떠올려 보세요.',
         ['게스트가 쓴 머리말에 속아 다른 형식으로 열 수 있다', '형식을 밝히면 변환이 더 빠르다', '자동 감지는 vmdk 를 알아보지 못한다', '형식을 밝히지 않으면 원본이 바뀐다'], 0,
         'raw 디스크는 게스트가 첫 섹터에 qcow2 머리말을 쓸 수 있습니다. 감지에 맡기면 그 디스크를 qcow2 로 열어 머리말이 가리키는 백킹 파일(호스트의 다른 파일)을 읽게 될 수 있습니다. 그래서 raw 는 특히 -f raw 로 밝혀 씁니다.')

b.fill('제자리에서 호환 수준 올리기',
       '오래된 qcow2 를 새로 만들지 않고 호환 수준만 올리려 합니다. 빈칸을 고르세요.',
       '바꿀 형식 옵션은 -o 로 줍니다.',
       "qemu-img {0} -f qcow2 -o compat=1.1 old.qcow2",
       ['amend', 'convert', 'rebase', 'resize'], [0],
       '`amend` 는 이미지를 다시 쓰지 않고 형식 옵션(compat, lazy_refcounts 등)을 바꿉니다. convert 는 새 파일을 만들고, rebase 는 백킹 파일을 바꾸고, resize 는 크기를 바꿉니다.')

if __name__ == '__main__':
    preview(b)
