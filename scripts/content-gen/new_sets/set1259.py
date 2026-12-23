import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1259: 가상화 단원 48(가상화 기초) 실습 — 1251 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘". 단원 48 은 가상화에서 실습 비율이 낮다(약 28%).
# 주제: VM 디스크·자원을 "숫자에 맞게" 다루는 기초 운영 네 가지.
#   1) 미리 할당(preallocation)한 DB 디스크: 새 디스크를 -o preallocation=falloc|full 로 만들고, 기존 디스크를 늘릴 때 resize --preallocation 으로
#      늘린 부분도 미리 잡기(그냥 resize 하면 늘린 부분은 희소로 남는다 — 확인함)
#   2) 옛 VM 의 통짜 디스크에서 파티션 하나(파일시스템 레이블로 찾음)만 떼어 새 VM 의 qcow2 디스크로: qemu-img 의 raw 드라이버 offset·size
#      (--image-opts) 또는 dd 로 떼고 convert
#   3) 게스트 지표(CPU 사용률·MemAvailable 기준 메모리 사용량) 한 주치로 vCPU·메모리 적정 크기 정하기(95 백분위, 최댓값, 여유율) → XML 고치기
#   4) 도메인 XML 여러 개와 이미지로 VM 목록표(CSV) 만들기: <name>(파일 이름 아님), vcpu current, memory 단위 환산, cdrom 제외,
#      디스크 가상 크기는 XML 이 아니라 qemu-img info 에서(오버레이는 자기 가상 크기)
# 비교한 세트: 단원 48 의 실습 600(dominfo KiB→MiB)·602(오버커밋·balloon 합계)·603·610·614·1014(currentMemory·NUMA)·1018·1108(compare·map·비트맵·LUKS·shrink)·
#   1132·1138(sfdisk·debugfs offset 으로 게스트 디스크 읽기)·1144·1251, 퀴즈 380·381·394·395·406(vcpu current)·407·416·417·599·606,
#   단원 72 의 459(퀴즈: --preallocation 은 오답 보기로만)·460·1009·1010·1032·1033·1034·1036·1039(씬 합계·measure·resize 늘리기·check)·1043(steal 계산)·
#   1046·1047(amend·compat·변환)·583·584(--image-opts 는 퀴즈 빈칸 보기로만)·601(vCPU·메모리 값 바꾸기)·604·605·609·611·612·613·624,
#   스토리지 1037(sfdisk 로 파티션 늘리기)·1044(blkid -O). 겹침 grep(new_sets·migrations·02 스냅숏, 2026-12-15): preallocation=·--preallocation(459 오답 보기만)·
#   driver=raw·offset=·image-opts(1108 은 LUKS 열기, 584 는 보기)·cpu_pct·mem_avail·백분위(가상화에는 없음)·적정·사이징·인벤토리(OpenStack·Ansible 만)·
#   virtual_gib — 가상화 실습에는 없다. 겹치지 않게: 1039 는 디렉터리 전체의 가상 크기 합 하나만, 602 는 출력 샘플의 합계·비율, 601 은 정해 준 값으로 바꾸기만 한다.
# 샌드박스 linux(etude-linux, lt-a 에서 확인): qemu-img 6.2·sfdisk(util-linux 2.37)·dumpe2fs·debugfs·mkfs.ext4(e2fsprogs 1.46.5)·python3 3.10·fallocate 있음,
#   마운트·루프 장치·virsh·libvirt·xmllint 없음. 확인함: raw 를 preallocation=full 로 만든 뒤 그냥 resize 하면 du 가 그대로(늘린 부분 희소),
#   --preallocation=falloc 을 주면 du 가 새 크기만큼 는다. qcow2 의 preallocation=falloc·full 은 actual-size 가 가상 크기 이상, metadata 는 수백 KiB.
#   --image-opts "driver=raw,offset=…,size=…,file.driver=file,file.filename=…" 로 파티션만 qcow2 로 바꿀 수 있고, 결과를 raw 로 되돌린 md5 가 dd 로 뗀 파티션과 같다.
#   debugfs 는 qcow2 를 못 연다(raw 로 되돌려 읽는다). libvirt·게스트 동작은 문서 기준이라 단정하지 않는다. docker exec 의 umask 가 0 이라 setup 에서 022 로 맞춘다.
# 기대값은 /var/tmp/.lab_* (위협 모델 안). 생성·채점 파이썬은 base64 로 감싸 python3 - 로 돌린다.

D = '/srv/vm'
MiB = 1 << 20


def py(src):
    return f"echo {base64.b64encode(src.encode()).decode()} | base64 -d | python3 -"


PRE = r'''import os, json, random, shutil, subprocess, glob, hashlib, uuid, tempfile, math
import xml.etree.ElementTree as ET
os.umask(0o022)
D = '/srv/vm'
MiB = 1 << 20
shutil.rmtree(D, ignore_errors=True)
for f in glob.glob('/var/tmp/.lab_*'):
    os.remove(f)
os.makedirs(D + '/images'); os.makedirs(D + '/domains')
def sh(*a, inp=None):
    return subprocess.run(a, check=True, input=inp, capture_output=True, text=True).stdout
def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()
BIOS = '21686148-6449-6E6F-744E-656564454649'
def mac():
    return '52:54:00:%02x:%02x:%02x' % tuple(random.randrange(256) for _ in range(3))
def dom(name, vcpu, mem, unit, disks, cur=None, curmem=None, cdrom=None):
    # disks: [(경로, 형식, 대상)]  mem: unit 단위 값(unit None 이면 속성 없음 = KiB)
    ua = f" unit='{unit}'" if unit else ''
    out = ["<domain type='kvm'>", f"  <name>{name}</name>", f"  <uuid>{uuid.uuid4()}</uuid>",
           f"  <memory{ua}>{mem}</memory>", f"  <currentMemory{ua}>{mem if curmem is None else curmem}</currentMemory>",
           f"  <vcpu placement='static'" + (f" current='{cur}'" if cur else '') + f">{vcpu}</vcpu>",
           "  <os>", "    <type arch='x86_64' machine='pc-q35-6.2'>hvm</type>", "    <boot dev='hd'/>", "  </os>",
           "  <features>", "    <acpi/>", "    <apic/>", "  </features>", "  <clock offset='utc'/>",
           "  <on_poweroff>destroy</on_poweroff>", "  <on_reboot>restart</on_reboot>", "  <on_crash>destroy</on_crash>",
           "  <devices>", "    <emulator>/usr/bin/qemu-system-x86_64</emulator>"]
    for p, t, tgt in disks:
        out += ["    <disk type='file' device='disk'>", f"      <driver name='qemu' type='{t}'/>", f"      <source file='{p}'/>",
                f"      <target dev='{tgt}' bus='virtio'/>", "    </disk>"]
    if cdrom:
        out += ["    <disk type='file' device='cdrom'>", "      <driver name='qemu' type='raw'/>", f"      <source file='{cdrom}'/>",
                "      <target dev='sda' bus='sata'/>", "      <readonly/>", "    </disk>"]
    out += ["    <interface type='network'>", f"      <mac address='{mac()}'/>", "      <source network='default'/>",
            "      <model type='virtio'/>", "    </interface>", "    <console type='pty'/>", "  </devices>", "</domain>", ""]
    return '\n'.join(out)
def canon(p, drop=None):
    r = ET.parse(p).getroot()
    if drop:
        drop(r)
    for e in r.iter():
        e.text = (e.text or '').strip(); e.tail = ''
    return ET.tostring(r).decode()
'''

# 채점 쪽 공통
CK = r'''import json, sys, os, hashlib, subprocess, xml.etree.ElementTree as ET
MiB = 1 << 20
def canon(p, drop=None):
    r = ET.parse(p).getroot()
    if drop:
        drop(r)
    for e in r.iter():
        e.text = (e.text or '').strip(); e.tail = ''
    return ET.tostring(r).decode()
def md5f(p):
    try:
        return hashlib.md5(open(p, 'rb').read()).hexdigest()
    except OSError:
        return None
def info(p):
    try:
        return json.loads(subprocess.run(['qemu-img', 'info', '--output=json', '-U', p], capture_output=True, text=True, check=True).stdout)
    except Exception:
        return None
'''

b = SetBuilder(1259, 'VM 디스크와 자원을 숫자에 맞추기: 미리 할당한 디스크 늘리기, 파티션 하나를 새 디스크로, 지표로 vCPU·메모리 정하기, VM 목록표',
               'qemu-img 의 preallocation 으로 공간을 미리 잡은 디스크를 만들고 늘리며, 옛 VM 의 통짜 디스크에서 파티션 하나만 떼어 새 VM 의 qcow2 디스크로 옮깁니다. '
               '게스트가 남긴 한 주치 CPU·메모리 지표로 vCPU·메모리 크기를 정해 도메인 XML 을 고치고, 여러 도메인 XML 과 이미지에서 VM 목록표(CSV)를 만듭니다. '
               '샌드박스에는 libvirt 가 없어 정의 파일과 이미지 파일을 직접 다룹니다.',
               'linux', '가상화', 48, 0, '📏',
               [{"title": "QEMU: qemu-img — create, resize --preallocation", "url": "https://www.qemu.org/docs/master/tools/qemu-img.html"},
                {"title": "QEMU: Disk image file formats (preallocation)", "url": "https://www.qemu.org/docs/master/system/qemu-block-drivers.html"},
                {"title": "libvirt: Domain XML — CPU allocation, Memory allocation", "url": "https://libvirt.org/formatdomain.html#cpu-allocation"},
                {"title": "proc_meminfo(5): MemAvailable", "url": "https://man7.org/linux/man-pages/man5/proc_meminfo.5.html"},
                {"title": "sfdisk(8)", "url": "https://man7.org/linux/man-pages/man8/sfdisk.8.html"}], 1259)
b.use_case = 'DB VM 디스크를 공간을 미리 잡아 늘리고, 옛 VM 디스크의 데이터 파티션만 새 VM 에 붙이고, 지표로 VM 크기를 줄이거나 늘리고, 호스트의 VM 목록표를 뽑을 수 있어요.'

# ---------------------------------------------------------------- 1 미리 할당한 디스크
G1 = PRE + r'''
s0 = random.choice([48, 64, 80]); grow = random.choice([16, 32, 48]); wal = random.choice([24, 40, 56])
data = D + '/images/db01-data.raw'; walp = D + '/images/db01-wal.qcow2'
sh('qemu-img', 'create', '-q', '-f', 'raw', '-o', 'preallocation=full', data, f'{s0}M')
with open(data, 'r+b') as f:
    for k in range(0, s0, 8):
        f.seek(k * MiB); f.write(os.urandom(64 * 1024))
os.makedirs(D + '/images/os', exist_ok=True)
osd = D + '/images/os/db01.qcow2'
sh('qemu-img', 'create', '-q', '-f', 'qcow2', osd, '20G')
open(D + '/domains/db01.xml', 'w').write(dom('db01', 4, 8, 'GiB', [(osd, 'qcow2', 'vda'), (data, 'raw', 'vdb'), (walp, 'qcow2', 'vdc')]))
open(D + '/ticket.txt', 'w').write(
    'db01(DB 서버) 디스크 작업. VM 은 꺼 둔 상태\n'
    '- 이 VM 의 데이터·로그 디스크는 처음부터 공간을 모두 미리 잡아(씬 프로비저닝 아님) 쓴다. 호스트 공간이 모자라 DB 가 쓰다 멈추는 일을 막으려는 것\n'
    f'- 데이터 디스크(vdb)를 {s0 + grow} MiB 로 늘린다. 늘린 부분도 미리 잡을 것. 지금 들어 있는 데이터는 그대로\n'
    f'- WAL 디스크(vdc)는 XML 에만 적어 두고 파일을 아직 안 만들었다. XML 에 적힌 경로·형식으로 {wal} MiB, 공간을 미리 잡아서 만든다\n')
json.dump({'s0': s0, 'target': s0 + grow, 'wal': wal, 'head': hashlib.md5(open(data, 'rb').read(s0 * MiB)).hexdigest()},
          open('/var/tmp/.lab_s1', 'w'))
'''
C1a = CK + r'''
s = json.load(open('/var/tmp/.lab_s1'))
p = '/srv/vm/images/db01-data.raw'
i = info(p)
if not i or i['format'] != 'raw' or i['virtual-size'] != s['target'] * MiB:
    sys.exit(1)
st = os.stat(p)
if st.st_blocks * 512 < s['target'] * MiB:
    sys.exit(1)
if hashlib.md5(open(p, 'rb').read(s['s0'] * MiB)).hexdigest() != s['head']:
    sys.exit(1)
'''
C1b = CK + r'''
s = json.load(open('/var/tmp/.lab_s1'))
i = info('/srv/vm/images/db01-wal.qcow2')
if not i or i['format'] != 'qcow2' or i['virtual-size'] != s['wal'] * MiB or i['actual-size'] < s['wal'] * MiB:
    sys.exit(1)
'''

b.nt('DB 디스크를 공간을 미리 잡은 채로 늘리고 새로 만들기',
     f'`{D}/ticket.txt` 를 읽으세요. VM 정의는 `{D}/domains/db01.xml`, 이미지는 `{D}/images/` 에 있습니다.\n\n'
     '보통 VM 디스크는 쓴 만큼만 호스트 공간을 차지하는 **씬(희소)** 이미지입니다. 호스트 공간이 바닥나면 게스트의 쓰기가 실패하므로, '
     'DB 처럼 멈추면 곤란한 디스크는 만들 때 공간을 **미리 잡아(preallocation)** 둡니다. 미리 잡혔는지는 파일 크기(`ls -l`)가 아니라 '
     '실제로 차지한 블록(`du`, `qemu-img info` 의 `disk size`)으로 봅니다.\n\n'
     '티켓대로 하세요.\n\n'
     '- 데이터 디스크: 티켓의 크기로 늘리고, 늘린 부분까지 **실제로 차지**해야 합니다. 들어 있는 데이터는 그대로 둡니다\n'
     '- WAL 디스크: XML 에 적힌 경로와 형식(`driver type`)으로, 티켓의 크기로 만들고 공간을 미리 잡습니다',
     '`qemu-img create` 는 `-o preallocation=…` 을 받습니다(`off`·`metadata`·`falloc`·`full`). `metadata` 는 qcow2 의 관리 정보만 잡아 데이터 공간은 여전히 씬입니다. '
     '`qemu-img resize` 로 그냥 늘리면 늘린 부분은 희소로 남으니 `du -m` 으로 확인해 보세요. `qemu-img resize --help` 에 `--preallocation` 이 있습니다.',
     f"cd {D}; cat ticket.txt\n"
     "grep -A2 \"<disk\" domains/db01.xml | grep -E 'type=|source'\n"
     "ls -l images/db01-data.raw; du -m images/db01-data.raw\n"
     "T=$(sed -n 's/.*vdb).*를 \\([0-9]*\\) MiB.*/\\1/p' ticket.txt); W=$(sed -n 's/.*형식으로 \\([0-9]*\\) MiB.*/\\1/p' ticket.txt); echo \"data=$T wal=$W\"\n"
     "qemu-img resize -f raw --preallocation=falloc images/db01-data.raw ${T}M\n"
     "qemu-img create -f qcow2 -o preallocation=falloc images/db01-wal.qcow2 ${W}M\n"
     "du -m images/db01-data.raw images/db01-wal.qcow2\n"
     "qemu-img info images/db01-wal.qcow2 | grep -E 'virtual size|disk size'\n\n"
     "# --preallocation 없이 resize 하면 ls -l 은 커져도 du 는 그대로다(늘린 부분은 희소). falloc 은 파일시스템에 공간을 예약하고, full 은 0 을 실제로 써서 보통 더 오래 걸린다\n"
     "# qcow2 의 preallocation=metadata 는 관리 정보(L2 표 등)만 잡아 du 가 작다. 데이터 공간까지 잡으려면 falloc 이나 full\n"
     "# 실제 서버에서는 VM 을 끈 채 이렇게 늘린 뒤 게스트 안에서 파티션·파일시스템을 늘린다",
     py(G1),
     [chk('데이터 디스크가 raw 그대로 목표 크기이고, 늘린 부분까지 실제로 차지하며, 원래 데이터가 그대로다', py(C1a)),
      chk('WAL 디스크가 XML 의 경로에 qcow2 로, 목표 가상 크기만큼 공간을 미리 잡아 있다', py(C1b))])

# ---------------------------------------------------------------- 2 파티션 하나를 새 VM 의 디스크로
G2 = PRE + r'''
old = D + '/images/old-app.raw'; new = D + '/images/app02-data.qcow2'
open(old, 'wb').truncate(64 * MiB)
sz = random.sample([16, 20, 24], 2)
sh('sfdisk', '-q', old, inp=f'label: gpt\nsize=1MiB, type={BIOS}\nsize={sz[0]}MiB, type=L\nsize={sz[1]}MiB, type=L\n')
parts = json.loads(sh('sfdisk', '-J', old))['partitiontable']['partitions'][1:]
k = random.randrange(2)  # appdata 가 들어갈 파티션
for j, p in enumerate(parts):
    src = tempfile.mkdtemp()
    if j == k:
        os.makedirs(src + '/app/uploads'); os.makedirs(src + '/app/db')
        for n in range(3):
            open(f'{src}/app/uploads/file{n}.bin', 'wb').write(os.urandom(random.randrange(20, 200) * 1024))
        open(src + '/app/db/VERSION', 'w').write(uuid.uuid4().hex + '\n')
        label = 'appdata'
    else:
        os.makedirs(src + '/etc'); open(src + '/etc/hostname', 'w').write('old-app\n')
        label = 'root'
    sh('mkfs.ext4', '-q', '-L', label, '-d', src, '-E', f'offset={p["start"] * 512}', old, f'{p["size"] // 2}k')
    shutil.rmtree(src)
p = parts[k]
raw = open(old, 'rb').read()
pm = hashlib.md5(raw[p['start'] * 512:(p['start'] + p['size']) * 512]).hexdigest()
os.makedirs(D + '/images/os', exist_ok=True)
osd = D + '/images/os/app02.qcow2'
sh('qemu-img', 'create', '-q', '-f', 'qcow2', osd, '20G')
open(D + '/domains/old-app.xml', 'w').write(dom('old-app', 2, 4, 'GiB', [(old, 'raw', 'vda')]))
open(D + '/domains/app02.xml', 'w').write(dom('app02', 2, 4, 'GiB', [(osd, 'qcow2', 'vda'), (new, 'qcow2', 'vdb')]))
open(D + '/ticket.txt', 'w').write(
    'old-app 을 새로 설치한 app02 로 옮긴다. old-app 은 꺼 두었고 디스크 하나(old-app.raw)에 OS 와 앱 데이터 파티션이 같이 있다\n'
    '- 앱 데이터는 파일시스템 레이블이 appdata 인 파티션에 있다(파티션 번호는 기록 없음)\n'
    '- app02 의 두 번째 디스크(vdb)로 그 파티션 내용만 옮긴다. 경로·형식은 app02.xml 에 적힌 대로, 가상 크기는 그 파티션 크기와 똑같이\n'
    '- old-app.raw 는 되돌릴 때를 위해 그대로 둔다\n')
json.dump({'size': p['size'] * 512, 'pmd5': pm, 'old': md5(old)}, open('/var/tmp/.lab_s2', 'w'))
'''
C2a = CK + r'''
s = json.load(open('/var/tmp/.lab_s2'))
i = info('/srv/vm/images/app02-data.qcow2')
if not i or i['format'] != 'qcow2' or i['virtual-size'] != s['size'] or i.get('backing-filename'):
    sys.exit(1)
t = '/var/tmp/.lab_c2.raw'
try:
    subprocess.run(['qemu-img', 'convert', '-U', '-f', 'qcow2', '-O', 'raw', '/srv/vm/images/app02-data.qcow2', t], check=True, capture_output=True)
    ok = md5f(t) == s['pmd5']
finally:
    if os.path.exists(t):
        os.remove(t)
sys.exit(0 if ok else 1)
'''
C2b = CK + r'''
s = json.load(open('/var/tmp/.lab_s2'))
sys.exit(0 if md5f('/srv/vm/images/old-app.raw') == s['old'] else 1)
'''

b.nt('옛 VM 디스크에서 데이터 파티션만 새 VM 의 디스크로',
     f'`{D}/ticket.txt` 를 읽으세요. VM 정의는 `{D}/domains/`, 이미지는 `{D}/images/` 에 있습니다.\n\n'
     '옛 VM 의 디스크 이미지는 파티션 표까지 들어 있는 **디스크 통째**입니다. 그 안의 파티션 하나만 다른 VM 에 붙이려면, '
     '파티션이 시작하는 바이트 위치부터 파티션 크기만큼만 떼어 새 이미지로 만듭니다. 그러면 새 VM 에서는 파티션 표 없이 디스크 전체가 곧 그 파일시스템입니다.\n\n'
     '티켓대로 레이블이 `appdata` 인 파티션의 내용만 담은 새 디스크 이미지를 만드세요.\n\n'
     '- 경로와 형식은 `app02.xml` 의 vdb 에 적힌 대로, 가상 크기는 그 파티션 크기와 바이트까지 같게\n'
     '- `old-app.raw` 는 그대로 둡니다',
     '`sfdisk -d 이미지` 의 `start`·`size` 는 512바이트 섹터 단위입니다. 파티션 안의 파일시스템은 `dumpe2fs -h "이미지?offset=바이트"` 로 열어 '
     '`Filesystem volume name` 을 봅니다. 떼어 내기는 `dd` 의 `skip`·`count` 로 해도 되고, qemu-img 에서 바로 '
     '`--image-opts "driver=raw,offset=바이트,size=바이트,file.driver=file,file.filename=이미지"` 를 원본으로 줘도 됩니다. 형식이 맞는지는 `qemu-img info` 로 확인하세요.',
     f"cd {D}/images; cat ../ticket.txt\n"
     "grep -A2 \"<disk\" ../domains/app02.xml | grep -E 'type=|source'\n"
     "sfdisk -d old-app.raw\n"
     "sfdisk -d old-app.raw | sed -n 's/^old-app.raw[0-9]* : start= *\\([0-9]*\\), size= *\\([0-9]*\\),.*/\\1 \\2/p' | while read s n; do\n"
     "  l=$(dumpe2fs -h \"old-app.raw?offset=$((s * 512))\" 2>/dev/null | sed -n 's/^Filesystem volume name: *//p')\n"
     "  echo \"start=$s size=$n label=$l\"\n"
     "  if [ \"$l\" = appdata ]; then\n"
     "    qemu-img convert --image-opts \"driver=raw,offset=$((s * 512)),size=$((n * 512)),file.driver=file,file.filename=old-app.raw\" -O qcow2 app02-data.qcow2\n"
     "  fi\n"
     "done\n"
     "qemu-img info app02-data.qcow2 | head -3\n"
     "qemu-img convert -O raw app02-data.qcow2 /tmp/check.raw && dumpe2fs -h /tmp/check.raw 2>/dev/null | grep 'volume name'; rm -f /tmp/check.raw\n\n"
     "# dd 로 하려면: dd if=old-app.raw of=/tmp/p.raw bs=512 skip=시작 count=크기 → qemu-img convert -f raw -O qcow2 /tmp/p.raw app02-data.qcow2\n"
     "#   dd 결과를 이름만 .qcow2 로 바꾸면 형식은 raw 라 XML 의 type='qcow2' 와 어긋난다\n"
     "# 디스크 통째를 convert 하면 파티션 표와 다른 파티션까지 따라오고 가상 크기도 달라진다\n"
     "# 게스트 fstab 이 파일시스템 UUID 나 레이블로 마운트한다면 UUID 가 그대로라 그대로 쓸 수 있다. 장치 이름(/dev/vda3 등)으로 적혀 있었다면 새 이름(/dev/vdb)으로 바꾼다",
     py(G2),
     [chk('app02 의 vdb 이미지가 qcow2 이고, 가상 크기와 내용이 appdata 파티션과 똑같다', py(C2a)),
      chk('old-app.raw 가 그대로다', py(C2b))])

# ---------------------------------------------------------------- 3 지표로 vCPU·메모리 정하기
G3 = PRE + r'''
os.makedirs(D + '/metrics')
N = 2016  # 5분마다 7일
want, can = {}, {}
def p95(v):
    v = sorted(v); return v[math.ceil(0.95 * len(v)) - 1]
def frac_ok(x):
    f = x - math.floor(x); return 0.15 < f < 0.85
names = ['api01', 'api02', 'db01', 'batch01']
specs = [(4, 8, 'KiB'), (8, 16, 'GiB'), (8, 32, 'MiB'), (4, 8, None)]
random.shuffle(specs)
grow_vm = random.choice(names)  # 이 VM 은 CPU 가 모자라 늘어나야 한다
for name, (vc, gib, unit) in zip(names, specs):
    while True:
        mu = random.uniform(0.75, 0.85) if name == grow_vm else random.uniform(0.12, 0.4)
        cpu = []
        for t in range(N):
            if random.random() < 0.015:
                x = random.uniform(0.92, 1.0)
            else:
                x = min(1.0, max(0.0, random.gauss(mu, 0.06)))
            cpu.append(round(x * 100, 1))
        total = gib * 1024 - random.randrange(150, 260)
        mfrac = random.uniform(0.25, 0.5)
        used = [min(total - 50, int(total * max(0.05, random.gauss(mfrac, 0.04)))) for _ in range(N)]
        cache = [random.randrange(int(total * 0.15), int(total * 0.3)) for _ in range(N)]
        avail = [total - u for u in used]
        free = [max(30, a - c) for a, c in zip(avail, cache)]
        xc = p95(cpu) / 100 * vc * 1.25
        xm = max(used) * 1.25 / 1024
        xf = max(total - f for f in free) * 1.25 / 1024
        xmax = max(cpu) / 100 * vc * 1.25
        wv = max(1, math.ceil(xc)); wm = max(1, math.ceil(xm))
        if frac_ok(xc) and frac_ok(xm) and math.ceil(xf) != wm and (wv, wm) != (vc, gib) and (wv > vc if name == grow_vm else math.ceil(xmax) != wv):
            break
    rows = ['time,cpu_pct,mem_total_mib,mem_free_mib,mem_avail_mib']
    for t in range(N):
        rows.append(f'2026-12-{8 + t // 288:02d}T{(t % 288) * 5 // 60:02d}:{(t % 288) * 5 % 60:02d},{cpu[t]},{total},{free[t]},{avail[t]}')
    open(f'{D}/metrics/{name}.csv', 'w').write('\n'.join(rows) + '\n')
    mem = {'KiB': gib * 1048576, 'MiB': gib * 1024, 'GiB': gib, None: gib * 1048576}[unit]
    x = f'{D}/domains/{name}.xml'
    open(x, 'w').write(dom(name, vc, mem, unit, [(f'{D}/images/{name}.qcow2', 'qcow2', 'vda')]))
    want[name] = [wv, wm]
def drop(r):
    for t in ('vcpu', 'memory', 'currentMemory'):
        for e in r.findall(t):
            r.remove(e)
for x in glob.glob(D + '/domains/*.xml'):
    can[x] = canon(x, drop)
json.dump({'want': want, 'canon': can}, open('/var/tmp/.lab_s3', 'w'))
'''
C3H = CK + r'''
s = json.load(open('/var/tmp/.lab_s3'))
U = {None: 1, 'KiB': 1, 'k': 1, 'K': 1, 'MiB': 1024, 'M': 1024, 'GiB': 1048576, 'G': 1048576}
def kib(e):
    return int(e.text.strip()) * U[e.get('unit')]
roots = {}
try:
    for n in s['want']:
        roots[n] = ET.parse(f'/srv/vm/domains/{n}.xml').getroot()
except Exception:
    sys.exit(1)
'''
C3a = C3H + r'''
for n, (wv, wm) in s['want'].items():
    v = roots[n].findall('vcpu')
    if len(v) != 1 or v[0].text.strip() != str(wv) or v[0].get('current') not in (None, str(wv)):
        sys.exit(1)
'''
C3b = C3H + r'''
for n, (wv, wm) in s['want'].items():
    try:
        m = [kib(e) for t in ('memory', 'currentMemory') for e in roots[n].findall(t)]
    except Exception:
        sys.exit(1)
    if m != [wm * 1048576] * 2:
        sys.exit(1)
'''
C3c = CK + r'''
s = json.load(open('/var/tmp/.lab_s3'))
def drop(r):
    for t in ('vcpu', 'memory', 'currentMemory'):
        for e in r.findall(t):
            r.remove(e)
try:
    ok = all(canon(x, drop) == c for x, c in s['canon'].items())
except Exception:
    ok = False
sys.exit(0 if ok else 1)
'''

b.nt('한 주치 지표로 VM 의 vCPU·메모리 크기 정하기',
     f'VM 네 대의 도메인 XML 이 `{D}/domains/` 에, 게스트 안에서 5분마다 모은 한 주치 지표가 `{D}/metrics/<VM 이름>.csv` 에 있습니다. '
     '열은 `time,cpu_pct,mem_total_mib,mem_free_mib,mem_avail_mib` 이고, `cpu_pct` 는 그 VM 의 **vCPU 전체** 대비 사용률(%), 메모리 열은 게스트 `/proc/meminfo` 의 '
     'MemTotal·MemFree·MemAvailable 을 MiB 로 바꾼 값입니다.\n\n'
     '아래 규칙으로 VM 마다 새 크기를 정해 XML 을 고치세요.\n\n'
     '- **vCPU**: 샘플마다 쓴 코어 수 = `cpu_pct` ÷ 100 × 지금 vCPU 수. 그 값의 **95 백분위**(오름차순으로 정렬해 ⌈0.95 × 샘플 수⌉ 번째, 1부터 셈)에 1.25 를 곱해 **올림**(최소 1). '
     '짧게 튀는 값 때문에 크게 잡지 않으려고 최댓값 대신 95 백분위를 씁니다\n'
     '- **메모리**: 샘플마다 사용량 = `mem_total_mib` − `mem_avail_mib`. 그 **최댓값**에 1.25 를 곱해 **GiB 로 올림**(최소 1 GiB). 메모리는 모자라면 바로 문제가 되니 최댓값을 씁니다\n'
     '- `<vcpu>` 값, `<memory>`·`<currentMemory>` 둘 다 새 값으로 바꿉니다(단위는 `unit` 속성으로 아무거나). XML 의 다른 부분은 그대로 둡니다',
     '`mem_free_mib` 는 캐시로 쓰는 메모리를 뺀 값이라, 이것으로 사용량을 계산하면 실제보다 크게 나옵니다. 캐시는 필요하면 비워 줄 수 있어서 MemAvailable 을 씁니다. '
     '95 백분위는 `cut -d, -f2 파일 | tail -n +2 | sort -n | sed -n "${k}p"` 처럼 구할 수 있습니다. XML 의 `unit` 이 없으면 KiB 입니다.',
     f"cd {D}\n"
     "for f in metrics/*.csv; do\n"
     "  n=$(basename $f .csv); x=domains/$n.xml\n"
     "  vc=$(sed -n 's/.*<vcpu[^>]*>\\([0-9]*\\)<.*/\\1/p' $x)\n"
     "  c=$(tail -n +2 $f | wc -l); k=$(( (c * 95 + 99) / 100 ))\n"
     "  p=$(tail -n +2 $f | cut -d, -f2 | sort -n | sed -n \"${k}p\")\n"
     "  mx=$(tail -n +2 $f | awk -F, 'BEGIN{m=0} {u=$3-$5; if (u>m) m=u} END{print m}')\n"
     "  nv=$(awk -v p=$p -v vc=$vc 'BEGIN{x=p/100*vc*1.25; n=int(x); if (n<x) n++; if (n<1) n=1; print n}')\n"
     "  nm=$(awk -v m=$mx 'BEGIN{x=m*1.25/1024; n=int(x); if (n<x) n++; if (n<1) n=1; print n}')\n"
     "  echo \"$n: vcpu $vc -> $nv (p95 $p%), mem max ${mx}MiB -> ${nm}GiB\"\n"
     "  sed -i -e \"s|<vcpu\\([^>]*\\)>[0-9]*</vcpu>|<vcpu\\1>$nv</vcpu>|\" \\\n"
     "    -e \"s|<memory[^>]*>[0-9]*</memory>|<memory unit='GiB'>$nm</memory>|\" \\\n"
     "    -e \"s|<currentMemory[^>]*>[0-9]*</currentMemory>|<currentMemory unit='GiB'>$nm</currentMemory>|\" $x\n"
     "done\n"
     "grep -E '<vcpu|<memory|<currentMemory' domains/*.xml\n\n"
     "# ⌈0.95n⌉ 은 정수로 (n*95+99)/100. sort -n 은 소수점 있는 숫자도 크기순으로 정렬한다\n"
     "# 최댓값으로 vCPU 를 정하면 잠깐 튄 샘플 몇 개 때문에 크게 잡힌다(이 데이터에서는 지금보다도 커질 수 있다). 반대로 메모리를 95 백분위로 정하면 가끔 오는 최고치에서 게스트가 스왑하거나 OOM 이 날 수 있다\n"
     "# 실제 서버에서는 virsh setvcpus·setmaxmem·setmem 에 --config 를 주거나 virsh edit 로 바꾸고 VM 을 껐다 켠다",
     py(G3),
     [chk('VM 마다 vcpu 가 규칙대로다(95 백분위 × 1.25 올림)', py(C3a)),
      chk('VM 마다 memory·currentMemory 가 규칙대로다(MemAvailable 기준 최대 사용량 × 1.25, GiB 올림)', py(C3b)),
      chk('XML 의 다른 부분은 그대로다', py(C3c))])

# ---------------------------------------------------------------- 4 VM 목록표
G4 = PRE + r'''
I = D + '/images'
pool = ['web01', 'web02', 'db01', 'cache01', 'ci-runner', 'mail01', 'mon01']
names = random.sample(pool, 5)
renamed = random.choice(names)  # 이름을 바꿨는데 정의 파일 이름은 옛 이름 그대로
units = [None, 'KiB', 'MiB', 'GiB', 'GiB']
random.shuffle(units)
curvm = random.choice([n for n in names if n != renamed])
cdvm = random.sample(names, 2)
base = I + '/base-ubuntu22.qcow2'
sh('qemu-img', 'create', '-q', '-f', 'qcow2', base, '10G')
iso = I + '/ubuntu-22.04-live-server-amd64.iso'
open(iso, 'wb').truncate(2 * MiB)
rows = []
for n, unit in zip(names, units):
    vc = random.choice([2, 4, 8]); gib = random.choice([2, 4, 8, 16])
    if unit == 'GiB':
        mem = gib
    elif unit == 'MiB':
        mem = gib * 1024 + random.choice([0, 512])
    else:
        mem = gib * 1048576
    mib = mem * {'GiB': 1024, 'MiB': 1, 'KiB': 1, None: 1}[unit] // (1 if unit in ('GiB', 'MiB') else 1024)
    disks, tot = [], 0
    for j in range(random.randint(1, 3)):
        g = random.choice([10, 20, 30, 50, 80]); tgt = 'vd' + 'abc'[j]
        kind = random.choice(['qcow2', 'raw', 'overlay']) if j else random.choice(['qcow2', 'overlay'])
        if kind == 'raw':
            p = f'{I}/{n}-{tgt}.img'; open(p, 'wb').truncate(g << 30); t = 'raw'
        elif kind == 'qcow2':
            p = f'{I}/{n}-{tgt}.qcow2'; sh('qemu-img', 'create', '-q', '-f', 'qcow2', p, f'{g}G'); t = 'qcow2'
        else:
            g = random.choice([20, 40])
            p = f'{I}/{n}-{tgt}.qcow2'; sh('qemu-img', 'create', '-q', '-f', 'qcow2', '-b', base, '-F', 'qcow2', p, f'{g}G'); t = 'qcow2'
        disks.append((p, t, tgt)); tot += g
    cur = random.choice([1, 2]) if n == curvm else None
    vc = max(vc, 4) if cur else vc
    fn = ('old-' + n.split('0')[0] if n == renamed else n)
    open(f'{D}/domains/{fn}.xml', 'w').write(dom(n, vc, mem, unit, disks, cur=cur, cdrom=iso if n in cdvm else None))
    rows.append(f'{n},{cur or vc},{mib},{len(disks)},{tot}')
rows.sort()
json.dump({'rows': ['name,vcpu,memory_mib,disks,disk_gib'] + rows}, open('/var/tmp/.lab_s4', 'w'))
'''
C4H = r'''import json, sys
s = json.load(open('/var/tmp/.lab_s4'))
try:
    got = [l.rstrip('\r\n ').replace(' ', '') for l in open('/srv/vm/inventory.csv')]
except OSError:
    sys.exit(1)
got = [l for l in got if l]
'''
C4a = C4H + r'''
sys.exit(0 if [l.split(',')[0] for l in got] == [l.split(',')[0] for l in s['rows']] else 1)
'''
C4b = C4H + r'''
sys.exit(0 if got == s['rows'] else 1)
'''

b.nt('도메인 XML 과 이미지로 VM 목록표 만들기',
     f'이 호스트의 VM 정의가 `{D}/domains/*.xml` 에, 디스크 이미지가 `{D}/images/` 에 있습니다. 용량 점검용으로 VM 목록표를 `{D}/inventory.csv` 에 만드세요.\n\n'
     '첫 줄은 `name,vcpu,memory_mib,disks,disk_gib` 이고, 그 아래에 VM 하나당 한 줄을 **name 오름차순**으로 씁니다(공백 없이, 쉼표로 구분).\n\n'
     '- `name`: XML 의 `<name>` (정의 파일 이름과 다를 수 있습니다)\n'
     '- `vcpu`: 켜질 때 쓰는 vCPU 수. `<vcpu current=\'N\'>` 이 있으면 N, 없으면 `<vcpu>` 값\n'
     '- `memory_mib`: `<memory>`(최대 메모리)를 MiB 로. `unit` 속성이 없으면 KiB 입니다\n'
     '- `disks`: `device=\'disk\'` 인 디스크 수(CD-ROM 은 빼고)\n'
     '- `disk_gib`: 그 디스크들의 **가상 크기** 합(GiB, 정수). XML 에는 크기가 없으니 이미지에서 읽습니다',
     '디스크 크기는 `qemu-img info --output=json 이미지` 의 `virtual-size`(바이트)입니다. 백킹 파일 위의 오버레이는 오버레이 자신의 가상 크기를 씁니다. '
     'raw 파일도 `ls -l` 크기가 곧 가상 크기입니다. XML 은 `python3` 의 `xml.etree.ElementTree` 로 읽으면 편합니다.',
     "python3 - <<'EOF'\n"
     "import glob, json, subprocess, xml.etree.ElementTree as ET\n"
     "U = {None: 1, 'KiB': 1, 'k': 1, 'MiB': 1024, 'M': 1024, 'GiB': 1024 ** 2, 'G': 1024 ** 2}\n"
     "rows = []\n"
     f"for x in glob.glob('{D}/domains/*.xml'):\n"
     "    r = ET.parse(x).getroot()\n"
     "    v = r.find('vcpu'); vcpu = int(v.get('current', v.text))\n"
     "    m = r.find('memory'); mib = int(m.text) * U[m.get('unit')] // 1024\n"
     "    disks = [d for d in r.iter('disk') if d.get('device', 'disk') == 'disk']\n"
     "    size = 0\n"
     "    for d in disks:\n"
     "        out = subprocess.run(['qemu-img', 'info', '--output=json', d.find('source').get('file')], capture_output=True, text=True, check=True).stdout\n"
     "        size += json.loads(out)['virtual-size']\n"
     "    rows.append(f\"{r.findtext('name')},{vcpu},{mib},{len(disks)},{size // 2 ** 30}\")\n"
     f"open('{D}/inventory.csv', 'w').write('name,vcpu,memory_mib,disks,disk_gib\\n' + '\\n'.join(sorted(rows)) + '\\n')\n"
     "EOF\n"
     f"cat {D}/inventory.csv\n\n"
     "# 정의 파일 이름은 VM 이름이 아니다(virsh 는 <name> 으로 찾는다). 이름을 바꾼 VM 은 파일 이름과 <name> 이 다를 수 있다\n"
     "# <vcpu current='2'>4</vcpu> 는 최대 4개까지 늘릴 수 있고 켜질 때는 2개라는 뜻이다\n"
     "# 오버레이의 qemu-img info 는 백킹 파일 크기가 아니라 오버레이 자신의 가상 크기를 보여 준다. ISO(CD-ROM)는 VM 디스크 용량에 넣지 않는다\n"
     "# 실제 서버에서는 virsh list --all --name 과 virsh dumpxml·domblklist·domblkinfo 로 같은 표를 만들 수 있다",
     py(G4),
     [chk('머리줄 아래 VM 이름이 <name> 기준으로 모두, 오름차순으로 있다', py(C4a)),
      chk('VM 마다 vcpu·memory_mib·disks·disk_gib 가 맞다', py(C4b))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/vm
cat ticket.txt
grep -B1 'source file' domains/db01.xml

# 늘린 부분까지 미리 잡으며 늘린다
qemu-img resize -f raw --preallocation=falloc images/db01-data.raw 80M

# WAL 디스크는 XML 에 적힌 대로 qcow2 다
qemu-img create -f qcow2 -o preallocation=falloc images/db01-wal.qcow2 40M

# 실제로 차지한 크기를 본다
du -m images/db01-data.raw images/db01-wal.qcow2

# --preallocation 없이 resize 하면 ls -l 은 커져도 du 는 그대로다(늘린 부분은 희소). falloc 은 파일시스템에 공간을 예약하고, full 은 0 을 실제로 써서 보통 더 오래 걸린다
# qcow2 의 preallocation=metadata 는 관리 정보(L2 표 등)만 잡아 du 가 작다. 데이터 공간까지 잡으려면 falloc 이나 full
# 실제 서버에서는 VM 을 끈 채 이렇게 늘린 뒤 게스트 안에서 파티션·파일시스템을 늘린다''',
    2: EX + '''cd /srv/vm/images
cat ../ticket.txt
grep -B1 'source file' ../domains/app02.xml

# 파티션의 시작과 크기를 보고, 하나씩 열어 레이블을 읽는다
sfdisk -d old-app.raw | grep start
dumpe2fs -h 'old-app.raw?offset='$((2048 * 512)) 2>/dev/null | grep 'volume name'
dumpe2fs -h 'old-app.raw?offset='$((4096 * 512)) 2>/dev/null | grep 'volume name'
dumpe2fs -h 'old-app.raw?offset='$((53248 * 512)) 2>/dev/null | grep 'volume name'

# appdata 가 나온 것은 시작 53248, 크기 40960 섹터다. 그만큼만 떼어 낸다
dd if=old-app.raw of=/var/tmp/part.raw bs=512 skip=53248 count=40960
qemu-img convert -f raw -O qcow2 /var/tmp/part.raw app02-data.qcow2
rm /var/tmp/part.raw
qemu-img info app02-data.qcow2

# dd 로 하려면: dd if=old-app.raw of=/tmp/p.raw bs=512 skip=시작 count=크기 → qemu-img convert -f raw -O qcow2 /tmp/p.raw app02-data.qcow2
#   dd 결과를 이름만 .qcow2 로 바꾸면 형식은 raw 라 XML 의 type='qcow2' 와 어긋난다
# 디스크 통째를 convert 하면 파티션 표와 다른 파티션까지 따라오고 가상 크기도 달라진다
# 게스트 fstab 이 파일시스템 UUID 나 레이블로 마운트한다면 UUID 가 그대로라 그대로 쓸 수 있다. 장치 이름(/dev/vda3 등)으로 적혀 있었다면 새 이름(/dev/vdb)으로 바꾼다''',
    3: EX + '''cd /srv/vm
grep '<vcpu' domains/*.xml

# 샘플 수는 머리말을 뺀 2016개라 95 백분위는 0.95 × 2016 을 올린 1916번째다
wc -l metrics/*.csv

# VM 마다 cpu_pct 의 1916번째 값과 메모리 사용량(total - avail)의 최댓값을 본다
for v in api01 api02 batch01 db01; do
  echo $v
  tail -n +2 metrics/$v.csv | cut -d, -f2 | sort -n | sed -n 1916p
  tail -n +2 metrics/$v.csv | awk -F, '{print $3 - $5}' | sort -n | tail -1
done

# api01: 24.0 ÷ 100 × 8 × 1.25 을 올려 vCPU 3개, 20841 × 1.25 ÷ 1024 를 올려 26 GiB
# 나머지도 같은 식으로 계산해 고친다. 편집기로 고쳐도 된다
sed -i -e 's|>[0-9]*</vcpu>|>3</vcpu>|' -e 's|<memory[ >].*|<memory unit="GiB">26</memory>|' -e 's|<currentMemory[ >].*|<currentMemory unit="GiB">26</currentMemory>|' domains/api01.xml
sed -i -e 's|>[0-9]*</vcpu>|>3</vcpu>|' -e 's|<memory[ >].*|<memory unit="GiB">4</memory>|' -e 's|<currentMemory[ >].*|<currentMemory unit="GiB">4</currentMemory>|' domains/api02.xml
sed -i -e 's|>[0-9]*</vcpu>|>5</vcpu>|' -e 's|<memory[ >].*|<memory unit="GiB">4</memory>|' -e 's|<currentMemory[ >].*|<currentMemory unit="GiB">4</currentMemory>|' domains/batch01.xml
sed -i -e 's|>[0-9]*</vcpu>|>3</vcpu>|' -e 's|<memory[ >].*|<memory unit="GiB">10</memory>|' -e 's|<currentMemory[ >].*|<currentMemory unit="GiB">10</currentMemory>|' domains/db01.xml

# ⌈0.95n⌉ 은 정수로 (n*95+99)/100. sort -n 은 소수점 있는 숫자도 크기순으로 정렬한다
# 최댓값으로 vCPU 를 정하면 잠깐 튄 샘플 몇 개 때문에 크게 잡힌다(이 데이터에서는 지금보다도 커질 수 있다). 반대로 메모리를 95 백분위로 정하면 가끔 오는 최고치에서 게스트가 스왑하거나 OOM 이 날 수 있다
# 실제 서버에서는 virsh setvcpus·setmaxmem·setmem 에 --config 를 주거나 virsh edit 로 바꾸고 VM 을 껐다 켠다''',
    4: EX + '''cd /srv/vm

# 정의에서 이름, vCPU, 메모리, 디스크를 본다. vcpu 에 current 가 있으면 그 값을 쓰고, device='cdrom' 은 세지 않는다
grep -h -e '<name>' -e '<vcpu' -e '<memory' -e '<disk' -e 'source file' domains/*.xml

# 이미지마다 가상 크기를 본다
for i in images/*; do echo $i; qemu-img info $i | grep 'virtual size'; done

cat > inventory.csv <<'EOF'
name,vcpu,memory_mib,disks,disk_gib
cache01,2,16896,2,60
ci-runner,2,16384,3,70
mail01,8,2048,2,40
web01,2,2048,1,40
web02,1,16384,3,130
EOF

# 정의 파일 이름은 VM 이름이 아니다(virsh 는 <name> 으로 찾는다). 이름을 바꾼 VM 은 파일 이름과 <name> 이 다를 수 있다
# <vcpu current='2'>4</vcpu> 는 최대 4개까지 늘릴 수 있고 켜질 때는 2개라는 뜻이다
# 오버레이의 qemu-img info 는 백킹 파일 크기가 아니라 오버레이 자신의 가상 크기를 보여 준다. ISO(CD-ROM)는 VM 디스크 용량에 넣지 않는다
# 실제 서버에서는 virsh list --all --name 과 virsh dumpxml·domblklist·domblkinfo 로 같은 표를 만들 수 있다''',
})

if __name__ == '__main__':
    preview(b)
