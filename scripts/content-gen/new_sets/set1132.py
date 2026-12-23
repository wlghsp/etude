import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1132: 가상화 단원 48(가상화 기초) 실습 — 1108 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘". 단원 48 은 실습 21.9% 로 가상화에서 낮다.
#   단원 72 는 qemu-img 명령(snapshot·rebase·commit·compare·measure·map·amend·convert·LUKS·비트맵)을 이미 많이 다루므로 qemu-img 드릴은 늘리지 않고,
#   퀴즈 380(디스크 이미지 형식)·394(상태 보존·백킹 체인)·416(가상 네트워크) 의 개념을 진짜 파일로 손에 익히게 한다.
# 비교한 세트: 단원 48 실습 600·602·603·610·614·1014·1018·1108, 단원 72 의 1009(disk driver cache·io)·1010(네트워크 XML·DHCP 고정 할당·서브넷 밖 범위)·
#   1032(백킹 체인 따라가기·끊긴 체인)·1033(고아 이미지·없는 디스크)·1034(복제본 UUID·MAC)·1036(오버레이·rebase·commit)·1047(확장자 말고 진짜 형식)·609(풀·볼륨),
#   519(도커 Pool overlaps). 겹치지 않게: 도메인 XML 의 driver type 이 실제 이미지 형식과 어긋난 것 고치기(libvirt 는 형식을 추측하지 않는다),
#   VM 이 꺼진 상태에서 외부 스냅샷을 손으로 만들고 도메인 XML 을 오버레이로 돌리기(raw 디스크는 driver type 까지 바뀜),
#   UEFI VM 을 다른 호스트에서 되살릴 백업 목록(상대 경로 백킹 체인 + NVRAM, 펌웨어 코드·ISO 제외), 기존 망·호스트 경로와 겹치지 않는 새 NAT 네트워크 XML.
# 샌드박스 linux(etude-linux): qemu-img·qemu-io(6.2)·python3 3.10 은 있고 libvirt·virsh·xmllint·KVM 은 없다. XML 은 python3(xml.etree)·sed 로 다룬다.
#   qemu-img 6.2 는 -b 만 주고 -F 를 빼면 'Backing file specified without backing format' 으로 거절하고, -F 를 틀리게 주면 'Image is not in qcow2 format' 으로 거절한다(확인함).
# 기대값은 /var/tmp/.lab_* (위협 모델 안). 생성·채점 파이썬은 base64 로 감싸 python3 - 로 돌린다.

D = '/srv/vm'


def py(src):
    return f"echo {base64.b64encode(src.encode()).decode()} | base64 -d | python3 -"


PRE = r'''import os, json, random, shutil, subprocess, glob, hashlib, uuid
D = '/srv/vm'
shutil.rmtree(D, ignore_errors=True)
for f in glob.glob('/var/tmp/.lab_*'):
    os.remove(f)
def sh(*a):
    subprocess.run(a, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()
def dom(name, mem_mib, vcpu, disks, os_extra=''):
    out = [f"<domain type='kvm'>", f"  <name>{name}</name>", f"  <uuid>{uuid.uuid4()}</uuid>",
           f"  <memory unit='KiB'>{mem_mib * 1024}</memory>", f"  <vcpu placement='static'>{vcpu}</vcpu>",
           "  <os>", "    <type arch='x86_64' machine='pc-q35-6.2'>hvm</type>"]
    out += [os_extra] if os_extra else []
    out += ["  </os>", "  <devices>", "    <emulator>/usr/bin/qemu-system-x86_64</emulator>"]
    for dev, typ, path, tgt in disks:
        out += [f"    <disk type='file' device='{dev}'>", f"      <driver name='qemu' type='{typ}'/>", f"      <source file='{path}'/>",
                f"      <target dev='{tgt}' bus='{'sata' if dev == 'cdrom' else 'virtio'}'/>"]
        out += ["      <readonly/>"] if dev == 'cdrom' else []
        out += ["    </disk>"]
    mac = '52:54:00:%02x:%02x:%02x' % tuple(random.randrange(256) for _ in range(3))
    out += ["    <interface type='network'>", f"      <mac address='{mac}'/>", "      <source network='default'/>",
            "      <model type='virtio'/>", "    </interface>", "  </devices>", "</domain>", ""]
    return '\n'.join(out)
'''

# 도메인 XML 을 driver type 만 빼고 비교하는 정규형 (1번 채점)
CANON = r'''import xml.etree.ElementTree as ET
def canon(p):
    r = ET.parse(p).getroot()
    for e in r.iter():
        e.text = (e.text or '').strip(); e.tail = ''
    for d in r.iter('disk'):
        for drv in d.findall('driver'):
            drv.attrib.pop('type', None)
    return ET.tostring(r).decode()
'''

b = SetBuilder(1132, '가상화 기초 실습: 디스크 형식 선언 맞추기, 외부 스냅샷을 손으로, UEFI VM 백업 목록, 겹치지 않는 NAT 네트워크',
               'libvirt 가 읽는 XML 과 진짜 디스크 이미지를 함께 다룹니다. 도메인 XML 에 적힌 디스크 형식을 실제 형식에 맞추고, 꺼진 VM 에 외부 스냅샷을 손으로 걸고, '
               'UEFI VM 을 다른 호스트에서 되살리는 데 필요한 파일을 빠짐없이 고르고, 기존 망과 겹치지 않는 NAT 네트워크를 정의합니다.',
               'linux', '가상화', 48, 0, '🖥️',
               [{"title": "libvirt: Domain XML — disk driver", "url": "https://libvirt.org/formatdomain.html#hard-drives-floppy-disks-cdroms"},
                {"title": "libvirt: Domain XML — BIOS bootloader (loader, nvram)", "url": "https://libvirt.org/formatdomain.html#bios-bootloader"},
                {"title": "qemu-img: create -b -F, info --backing-chain", "url": "https://www.qemu.org/docs/master/tools/qemu-img.html"},
                {"title": "libvirt: Network XML format", "url": "https://libvirt.org/formatnetwork.html"}], 1132)
b.use_case = 'VM 정의와 디스크가 어긋나 못 뜨거나 망가지는 일을 막고, 패치 전 스냅샷·다른 호스트로의 복원·새 가상 네트워크 추가를 libvirt 없이도 정확히 준비할 수 있어요.'

# ---------------------------------------------------------------- 1 driver type 맞추기
G1 = PRE + CANON + r'''
os.makedirs(D + '/images'); os.makedirs(D + '/domains')
vms = [('web01', ['os']), ('db01', ['os', 'data']), ('mon01', ['os']), ('ci01', ['os', 'cache'])]
disks = [(v, r) for v, rs in vms for r in rs]
real = {f'{D}/images/{v}-{r}.img': random.choice(['raw', 'qcow2']) for v, r in disks}
paths = list(real)
a, c = random.sample(range(len(paths)), 2)
real[paths[a]] = 'qcow2'; real[paths[c]] = 'raw'
decl = {p: f for p, f in real.items()}
decl[paths[a]] = 'raw'; decl[paths[c]] = 'qcow2'
for p in paths:
    if p not in (paths[a], paths[c]) and random.random() < 0.3:
        decl[p] = 'raw' if real[p] == 'qcow2' else 'qcow2'
for p, f in real.items():
    sh('qemu-img', 'create', '-q', '-f', f, p, '%dM' % random.choice([64, 128, 256]))
canon_all = {}
for v, rs in vms:
    ds = [('disk', decl[f'{D}/images/{v}-{r}.img'], f'{D}/images/{v}-{r}.img', 'vd' + 'ab'[i]) for i, r in enumerate(rs)]
    x = f'{D}/domains/{v}.xml'
    open(x, 'w').write(dom(v, random.choice([1024, 2048, 4096]), random.choice([1, 2, 4]), ds))
    canon_all[x] = canon(x)
json.dump(real, open('/var/tmp/.lab_fmt1', 'w')); json.dump(canon_all, open('/var/tmp/.lab_x1', 'w'))
'''

C1a = CANON + r'''
import json, sys
real = json.load(open('/var/tmp/.lab_fmt1'))
try:
    for x in json.load(open('/var/tmp/.lab_x1')):
        for d in ET.parse(x).getroot().iter('disk'):
            p = d.find('source').get('file'); t = d.find('driver').get('type')
            if t != real[p]:
                sys.exit(1)
except Exception:
    sys.exit(1)
'''
C1b = CANON + r'''
import json, sys, subprocess
real = json.load(open('/var/tmp/.lab_fmt1'))
for p, f in real.items():
    r = subprocess.run(['qemu-img', 'info', '-U', '--output=json', p], capture_output=True, text=True)
    if r.returncode or json.loads(r.stdout)['format'] != f:
        sys.exit(1)
try:
    for x, c in json.load(open('/var/tmp/.lab_x1')).items():
        if canon(x) != c:
            sys.exit(1)
except Exception:
    sys.exit(1)
'''

b.nt('도메인 XML 의 디스크 형식을 실제 형식에 맞추기',
     f'`{D}/domains/` 의 VM 정의 네 개가 `{D}/images/*.img` 디스크를 씁니다. 확장자가 모두 `.img` 라서 누군가 XML 의 `<driver type=...>` 을 짐작으로 적었고, '
     '그중 몇 개는 **실제 이미지 형식과 다릅니다**.\n\n'
     '모든 디스크의 `driver type` 이 **실제 형식과 같도록 XML 을 고치세요**. 이미지 파일은 바꾸지 말고(변환 금지), XML 의 다른 부분도 그대로 둡니다.',
     '`qemu-img info 파일` 의 `file format:` 줄이 실제 형식입니다. libvirt 는 형식을 짐작하지 않고 XML 에 적힌 대로 엽니다. '
     '각 XML 의 `<source file=...>` 와 그 바로 위 `<driver ... type=...>` 를 짝지어 봅니다. 고치는 것은 `sed` 로 해도 되고 `python3` 의 `xml.etree` 로 해도 됩니다.',
     f"cd {D}; for i in images/*.img; do echo \"$i $(qemu-img info $i | sed -n 's/^file format: //p')\"; done\n"
     "grep -H \"driver\\|source\" domains/*.xml\n"
     "for x in domains/*.xml; do python3 - \"$x\" <<'EOF'\n"
     "import sys, json, subprocess, xml.etree.ElementTree as ET\n"
     "t = ET.parse(sys.argv[1])\n"
     "for d in t.getroot().iter('disk'):\n"
     "    p = d.find('source').get('file')\n"
     "    f = json.loads(subprocess.run(['qemu-img', 'info', '--output=json', p], capture_output=True, text=True).stdout)['format']\n"
     "    if d.find('driver').get('type') != f:\n"
     "        print(sys.argv[1], p, d.find('driver').get('type'), '->', f)\n"
     "        d.find('driver').set('type', f)\n"
     "t.write(sys.argv[1])\n"
     "EOF\ndone\n\n"
     "# qcow2 를 raw 로 적으면 게스트가 qcow2 머리(메타데이터)를 디스크 내용으로 본다. 부팅이 안 되고, 게스트가 쓰면 이미지가 망가진다\n"
     "# raw 를 qcow2 로 적으면 QEMU 가 'Image is not in qcow2 format' 으로 열지 않는다\n"
     "# libvirt 가 형식을 짐작하지 않는 것은 보안 때문이다. raw 디스크를 쓰는 게스트가 qcow2 머리를 써 넣어 호스트의 다른 파일을 백킹으로 가리키게 할 수 있다\n"
     "# 실제 서버에서는 virsh edit VM 으로 고친다",
     py(G1),
     [chk('모든 디스크의 driver type 이 실제 형식과 같다', py(C1a)),
      chk('이미지는 변환하지 않았고 XML 의 다른 부분은 그대로다', py(C1b))])

# ---------------------------------------------------------------- 2 외부 스냅샷을 손으로
G2 = PRE + r'''
os.makedirs(D + '/images'); os.makedirs(D + '/domains')
tag = 'prepatch-%04d' % random.randrange(10000)
osd, dat = f'{D}/images/app02-os.qcow2', f'{D}/images/app02-data.raw'
sh('qemu-img', 'create', '-q', '-f', 'qcow2', osd, '%dM' % random.choice([256, 512]))
sh('qemu-img', 'create', '-q', '-f', 'raw', dat, '%dM' % random.choice([64, 96, 128]))
sh('qemu-io', '-f', 'qcow2', '-c', 'write -P 0x%02x 0 1M' % random.randrange(1, 255), osd)
sh('qemu-io', '-f', 'raw', '-c', 'write -P 0x%02x 0 1M' % random.randrange(1, 255), dat)
open(D + '/domains/app02.xml', 'w').write(dom('app02', 2048, 2, [('disk', 'qcow2', osd, 'vda'), ('disk', 'raw', dat, 'vdb')]))
open(D + '/ticket.txt', 'w').write(
    'VM: app02 (지금 꺼져 있음)\n작업: 패치 전 외부 스냅샷\n스냅샷 이름: %s\n'
    '새 파일 이름: 원래 디스크와 같은 폴더에 <원래 이름에서 확장자 뺀 것>.%s.qcow2\n'
    '  예) app02-os.qcow2 -> app02-os.%s.qcow2\n원래 디스크 파일은 건드리지 않는다(되돌릴 지점)\n' % (tag, tag, tag))
json.dump({'tag': tag, 'md5': {osd: md5(osd), dat: md5(dat)}}, open('/var/tmp/.lab_s2', 'w'))
'''

C2_HEAD = r'''import json, sys, subprocess, xml.etree.ElementTree as ET
s = json.load(open('/var/tmp/.lab_s2')); tag = s['tag']; D = '/srv/vm/images'
pairs = [(f'{D}/app02-os.qcow2', 'qcow2', f'{D}/app02-os.{tag}.qcow2', 'vda'), (f'{D}/app02-data.raw', 'raw', f'{D}/app02-data.{tag}.qcow2', 'vdb')]
def info(p):
    r = subprocess.run(['qemu-img', 'info', '-U', '--output=json', p], capture_output=True, text=True)
    return json.loads(r.stdout) if r.returncode == 0 else None
'''
C2a = C2_HEAD + r'''
for base, bf, ov, _ in pairs:
    i, j = info(ov), info(base)
    if not i or not j or i['format'] != 'qcow2' or i.get('full-backing-filename') != base \
       or i.get('backing-filename-format') != bf or i['virtual-size'] != j['virtual-size']:
        sys.exit(1)
'''
C2b = C2_HEAD + r'''
try:
    ds = {d.find('target').get('dev'): d for d in ET.parse('/srv/vm/domains/app02.xml').getroot().iter('disk')}
    for base, bf, ov, dev in pairs:
        d = ds[dev]
        if d.find('source').get('file') != ov or d.find('driver').get('type') != 'qcow2':
            sys.exit(1)
except Exception:
    sys.exit(1)
'''
C2c = C2_HEAD + r'''
import hashlib
for p, h in s['md5'].items():
    try:
        if hashlib.md5(open(p, 'rb').read()).hexdigest() != h:
            sys.exit(1)
    except OSError:
        sys.exit(1)
'''

b.nt('꺼진 VM 에 외부 스냅샷을 손으로 걸기',
     f'`{D}/ticket.txt` 대로 VM `app02`(정의 `{D}/domains/app02.xml`)에 패치 전 **외부 스냅샷**을 거세요. 이 실습 장비에는 libvirt 가 없어 '
     '`virsh snapshot-create-as --disk-only` 가 해 주는 일을 손으로 합니다.\n\n'
     '1. 디스크 두 개 각각에 대해, 원래 디스크를 백킹 파일로 쓰는 **qcow2 오버레이**를 티켓의 이름으로 만듭니다(백킹 파일은 절대 경로로).\n'
     '2. 도메인 XML 이 **오버레이를 쓰도록** 고칩니다. 원래 디스크는 이제 바뀌지 않는 되돌릴 지점이 됩니다.\n\n'
     '원래 디스크 파일의 내용은 바꾸지 않습니다.',
     '`qemu-img create -f qcow2 -b 원래파일 -F 원래형식 새파일` 로 만듭니다. 이 qemu-img 는 `-F`(백킹 형식)를 빼면 만들지 않습니다. '
     '두 디스크의 형식이 서로 다르니 `qemu-img info` 로 먼저 확인합니다. XML 에서는 `<source file>` 만이 아니라 `<driver type>` 도 새 파일의 형식에 맞아야 합니다.',
     f"cd {D}; cat ticket.txt; t=$(sed -n 's/^스냅샷 이름: //p' ticket.txt)\n"
     "qemu-img info images/app02-os.qcow2 | grep 'file format'; qemu-img info images/app02-data.raw | grep 'file format'\n"
     f"qemu-img create -f qcow2 -b {D}/images/app02-os.qcow2 -F qcow2 images/app02-os.$t.qcow2\n"
     f"qemu-img create -f qcow2 -b {D}/images/app02-data.raw -F raw images/app02-data.$t.qcow2\n"
     f"sed -i \"s|{D}/images/app02-os.qcow2|{D}/images/app02-os.$t.qcow2|; s|{D}/images/app02-data.raw|{D}/images/app02-data.$t.qcow2|; s|type='raw'|type='qcow2'|\" domains/app02.xml\n"
     "grep -A2 '<disk' domains/app02.xml\nqemu-img info --backing-chain images/app02-data.$t.qcow2 | grep -i 'image\\|format'\n\n"
     "# raw 디스크 위에 얹은 오버레이는 qcow2 다. XML 의 driver type 을 raw 로 두면 오버레이의 qcow2 머리를 디스크 내용으로 읽어 버린다\n"
     "# 되돌리려면 XML 을 원래 파일로 돌리고 오버레이를 버린다. 패치가 잘 되면 나중에 qemu-img commit(또는 virsh blockcommit)으로 합친다\n"
     "# 백킹 파일이 된 원래 디스크를 직접 고치면 그 위 오버레이가 모두 망가진다",
     py(G2),
     [chk('두 오버레이가 원래 디스크를 맞는 형식의 백킹으로 쓴다', py(C2a)),
      chk('도메인 XML 이 오버레이를 qcow2 로 쓴다', py(C2b)),
      chk('원래 디스크의 내용은 그대로다', py(C2c))])

# ---------------------------------------------------------------- 3 UEFI VM 백업 목록
G3 = PRE + r'''
for d in ('images', 'golden', 'data', 'iso', 'domains', 'backup'):
    os.makedirs(f'{D}/{d}')
nv = '/var/lib/libvirt/qemu/nvram'
os.makedirs(nv, exist_ok=True); os.makedirs('/usr/share/OVMF', exist_ok=True)
for f in glob.glob(nv + '/*'):
    os.remove(f)
for f in ('OVMF_CODE_4M.fd', 'OVMF_VARS_4M.fd'):
    open('/usr/share/OVMF/' + f, 'wb').write(b'\0' * 4096)
for f in ('erp01_VARS.fd', 'erp02_VARS.fd'):
    open(f'{nv}/{f}', 'wb').write(os.urandom(4096))
need = []
base = f'{D}/golden/ubuntu-22.04.qcow2'
sh('qemu-img', 'create', '-q', '-f', 'qcow2', base, '256M'); need.append(base)
sh('qemu-img', 'create', '-q', '-f', 'qcow2', f'{D}/golden/ubuntu-20.04.qcow2', '256M')
prev = base
if random.random() < 0.5:
    mid = f'{D}/golden/erp-base.qcow2'
    sh('qemu-img', 'create', '-q', '-f', 'qcow2', '-b', 'ubuntu-22.04.qcow2', '-F', 'qcow2', mid); need.append(mid); prev = mid
img = f'{D}/images/erp01.qcow2'
rel = '../golden/' + os.path.basename(prev)
sh('qemu-img', 'create', '-q', '-f', 'qcow2', '-b', rel if random.random() < 0.7 else prev, '-F', 'qcow2', img); need.append(img)
sh('qemu-img', 'create', '-q', '-f', 'qcow2', '-b', base, '-F', 'qcow2', f'{D}/images/erp01-old.qcow2')
top = img
for k in range(random.choice([0, 1, 2])):
    n = f'{D}/images/erp01.snap{k + 1}.qcow2'
    sh('qemu-img', 'create', '-q', '-f', 'qcow2', '-b', os.path.basename(top), '-F', 'qcow2', n); need.append(n); top = n
dat = f'{D}/data/erp01-data.raw'
sh('qemu-img', 'create', '-q', '-f', 'raw', dat, '128M'); need.append(dat)
open(f'{D}/iso/virtio-win.iso', 'wb').write(b'\0' * 65536)
x = f'{D}/domains/erp01.xml'
osx = ("    <loader readonly='yes' type='pflash'>/usr/share/OVMF/OVMF_CODE_4M.fd</loader>\n"
       f"    <nvram template='/usr/share/OVMF/OVMF_VARS_4M.fd'>{nv}/erp01_VARS.fd</nvram>")
open(x, 'w').write(dom('erp01', 8192, 4, [('disk', 'qcow2', top, 'vda'), ('disk', 'raw', dat, 'vdb'),
                                          ('cdrom', 'raw', f'{D}/iso/virtio-win.iso', 'sda')], osx))
need += [f'{nv}/erp01_VARS.fd', x]
json.dump(sorted(need), open('/var/tmp/.lab_need3', 'w'))
'''
C3_HEAD = r'''import json, os, sys
need = set(json.load(open('/var/tmp/.lab_need3')))
try:
    got = [l.strip() for l in open('/srv/vm/backup/erp01.list') if l.strip()]
except OSError:
    sys.exit(1)
if not got or any(not os.path.isabs(g) for g in got):
    sys.exit(1)
got = {os.path.normpath(g) for g in got}
'''
C3a = C3_HEAD + "sys.exit(0 if need <= got else 1)\n"
C3b = C3_HEAD + "sys.exit(0 if got <= need else 1)\n"

b.nt('UEFI VM 을 다른 호스트에서 되살릴 백업 목록',
     f'VM `erp01`(정의 `{D}/domains/erp01.xml`, UEFI 로 부팅)을 꺼 둔 채 통째로 백업해 다른 KVM 호스트에서 되살리려 합니다. '
     f'되살리는 데 필요한 파일의 **절대 경로를 한 줄에 하나씩** `{D}/backup/erp01.list` 에 적으세요.\n\n'
     '- 넣을 것: VM 정의 XML, 이 VM 의 디스크가 실제로 읽는 **모든 파일**, 이 VM 의 UEFI 변수 저장 파일\n'
     '- 뺄 것: 새 호스트에도 패키지(OVMF)로 깔려 있는 읽기 전용 펌웨어 파일과 템플릿, 설치·드라이버 ISO 같은 미디어, 이 VM 이 쓰지 않는 파일\n\n'
     '순서는 상관없습니다.',
     'XML 의 `<source file>` 만 보면 빠지는 파일이 있습니다. qcow2 디스크는 `qemu-img info --backing-chain` 으로 백킹 체인을 끝까지 따라갑니다. '
     '백킹 파일 이름이 상대 경로로 적혀 있으면 `actual path:` 쪽을 봅니다. UEFI 설정은 `<os>` 안의 `<loader>`·`<nvram>` 에 있고, '
     '`<nvram>` 의 `template` 속성과 요소 안의 경로는 서로 다른 파일입니다.',
     f"cd {D}; grep -n \"source file\\|loader\\|nvram\\|device=\" domains/erp01.xml\n"
     "top=$(grep -A2 \"device='disk'\" domains/erp01.xml | sed -n \"s/.*source file='\\([^']*\\.qcow2\\)'.*/\\1/p\")\n"
     "qemu-img info --backing-chain $top | grep '^image:\\|backing file'\n"
     "{ qemu-img info --backing-chain $top | sed -n 's/^image: //p' | xargs -n1 realpath -m\n"
     "  grep -A2 \"device='disk'\" domains/erp01.xml | sed -n \"s/.*source file='\\([^']*\\.raw\\)'.*/\\1/p\"\n"
     "  sed -n 's|.*<nvram[^>]*>\\(.*\\)</nvram>.*|\\1|p' domains/erp01.xml\n"
     f"  echo {D}/domains/erp01.xml; }} > backup/erp01.list\ncat backup/erp01.list\n\n"
     "# 골든 이미지처럼 여러 VM 이 함께 쓰는 백킹 파일도 이 VM 을 되살리려면 필요하다. 빠지면 새 호스트에서 'Could not open backing file' 로 못 뜬다\n"
     "# NVRAM(VARS) 파일에는 부팅 순서와 Secure Boot 키 같은 UEFI 변수가 들어 있다. 빠뜨리면 템플릿에서 새로 만들어져 부팅 항목을 잃을 수 있다\n"
     "# ISO 는 VM 상태가 아니라 미디어라 백업에서 뺀다. 새 호스트에서는 XML 의 cdrom 항목을 떼거나 그 호스트의 ISO 경로로 바꾼다\n"
     "# OVMF_CODE 는 읽기 전용 펌웨어라 패키지로 다시 깔면 된다. 새 호스트의 경로가 다르면 XML 의 loader·nvram 경로를 고친다\n"
     "# 상대 경로 백킹은 오버레이 파일이 있는 폴더 기준이다. 폴더 구조를 바꿔 옮기면 qemu-img rebase -u 로 다시 잇는다",
     py(G3),
     [chk('되살리는 데 필요한 파일이 모두 들어 있다', py(C3a)),
      chk('필요 없는 파일은 넣지 않았다', py(C3b))])

# ---------------------------------------------------------------- 4 겹치지 않는 NAT 네트워크
G4 = PRE + r'''
import ipaddress
os.makedirs(D + '/networks')
used = [ipaddress.ip_network('192.168.122.0/24')]
nets = [('default', 'virbr0', '192.168.122.1', '255.255.255.0', 'nat')]
big = ipaddress.ip_network('192.168.%d.0/20' % (16 * random.choice([2, 3, 4, 5])))
used.append(big)
def free24():
    while True:
        n = ipaddress.ip_network('192.168.%d.0/24' % random.randrange(1, 255))
        if not any(n.overlaps(u) for u in used):
            used.append(n); return n
b1, b2 = free24(), free24()
br = random.sample(['virbr1', 'virbr2', 'virbr3', 'virbr4'], 3)
nets += [('storage', br[0], str(big[1]), str(big.netmask), None),
         ('backend', br[1], str(b1[1]), '255.255.255.0', 'nat'),
         ('lab', br[2], str(b2[1]), '255.255.255.0', 'route')]
md = {}
for name, bridge, ip, mask, fwd in nets:
    net = ipaddress.ip_network(f'{ip}/{mask}', strict=False)
    lines = ['<network>', f'  <name>{name}</name>', f'  <uuid>{uuid.uuid4()}</uuid>']
    lines += [f"  <forward mode='{fwd}'/>"] if fwd else []
    lines += [f"  <bridge name='{bridge}' stp='on' delay='0'/>", f"  <ip address='{ip}' netmask='{mask}'>", '    <dhcp>',
              f"      <range start='{net[2]}' end='{net[min(200, net.num_addresses - 2)]}'/>", '    </dhcp>', '  </ip>', '</network>', '']
    p = f'{D}/networks/{name}.xml'
    open(p, 'w').write('\n'.join(lines)); md[p] = md5(p)
vpn = free24().supernet(new_prefix=22)
used.append(vpn)
open(D + '/host-routes.txt', 'w').write(
    '# 이 KVM 호스트의 ip -4 route 출력\n'
    'default via 10.20.0.1 dev eno1 proto static\n10.20.0.0/24 dev eno1 proto kernel scope link src 10.20.0.15\n'
    f'{vpn} via 10.20.0.254 dev eno1 proto static\n'
    + ''.join(f'{ipaddress.ip_network(f"{ip}/{mask}", strict=False)} dev {bridge} proto kernel scope link src {ip}\n' for _, bridge, ip, mask, _ in nets))
json.dump({'used': [str(u) for u in used], 'bridges': [n[1] for n in nets], 'names': [n[0] for n in nets], 'md5': md}, open('/var/tmp/.lab_s4', 'w'))
'''
C4_HEAD = r'''import json, sys, ipaddress, xml.etree.ElementTree as ET
s = json.load(open('/var/tmp/.lab_s4'))
try:
    r = ET.parse('/srv/vm/networks/ops.xml').getroot()
    ipe = r.find('ip')
    net = ipaddress.ip_network(ipe.get('address') + '/' + (ipe.get('netmask') or ipe.get('prefix')), strict=False)
    gw = ipaddress.ip_address(ipe.get('address'))
except Exception:
    sys.exit(1)
'''
C4a = C4_HEAD + r'''
f = r.find('forward'); br = r.find('bridge')
ok = r.findtext('name') == 'ops' and f is not None and f.get('mode') == 'nat' and br is not None \
     and br.get('name') and br.get('name') not in s['bridges']
sys.exit(0 if ok else 1)
'''
C4b = C4_HEAD + r'''
ok = net.prefixlen == 24 and net.subnet_of(ipaddress.ip_network('192.168.0.0/16')) and gw == net[1] \
     and not any(net.overlaps(ipaddress.ip_network(u)) for u in s['used'])
sys.exit(0 if ok else 1)
'''
C4c = C4_HEAD + r'''
try:
    rg = ipe.find('dhcp').find('range')
    a, z = ipaddress.ip_address(rg.get('start')), ipaddress.ip_address(rg.get('end'))
except Exception:
    sys.exit(1)
ok = a in net and z in net and a <= z and int(z) - int(a) + 1 >= 100 and not (a <= gw <= z) \
     and a != net.network_address and z != net.broadcast_address
sys.exit(0 if ok else 1)
'''
C4d = r'''import json, sys, hashlib
s = json.load(open('/var/tmp/.lab_s4'))
for p, h in s['md5'].items():
    try:
        if hashlib.md5(open(p, 'rb').read()).hexdigest() != h:
            sys.exit(1)
    except OSError:
        sys.exit(1)
'''

b.nt('기존 망과 겹치지 않는 NAT 네트워크 정의하기',
     f'운영팀 VM 용 libvirt 가상 네트워크 `ops` 를 새로 정의하려 합니다. `{D}/networks/` 에 이 호스트의 기존 네트워크 정의가, '
     f'`{D}/host-routes.txt` 에 호스트의 경로 표가 있습니다. `{D}/networks/ops.xml` 을 만드세요.\n\n'
     '- 이름 `ops`, **NAT** 로 바깥과 통신\n'
     '- 브리지 이름은 기존 네트워크가 쓰지 않는 것\n'
     '- 주소는 `192.168.0.0/16` 안의 **/24 하나**, 게이트웨이(호스트 쪽 주소)는 그 /24 의 첫 주소(.1)\n'
     '- 그 /24 는 기존 가상 네트워크와도, 호스트의 다른 경로(VPN 등)와도 **겹치면 안 됩니다**\n'
     '- DHCP 범위는 그 /24 안에서 게이트웨이를 빼고 **100개 이상**\n\n'
     '기존 네트워크 정의 파일은 고치지 않습니다.',
     '기존 정의의 `<ip address netmask>` 를 모두 서브넷으로 바꿔 봅니다. 마스크가 /24 가 아닌 것도 있으니 세 번째 숫자만 비교하면 놓칩니다. '
     '`python3` 의 `ipaddress.ip_network(...).overlaps(...)` 로 겹침을 확인할 수 있습니다. '
     'XML 꼴은 기존 파일(`backend.xml`)을 본뜨되 `uuid` 줄은 빼면 정의할 때 새로 만들어집니다.',
     f"cd {D}; grep -H \"bridge\\|ip address\\|forward\" networks/*.xml; cat host-routes.txt\n"
     "python3 - <<'EOF'\n"
     "import glob, re, ipaddress\n"
     "used, br = [], set()\n"
     "for p in glob.glob('networks/*.xml'):\n"
     "    t = open(p).read()\n"
     "    a, m = re.search(r\"ip address='([^']*)' netmask='([^']*)'\", t).groups()\n"
     "    used.append(ipaddress.ip_network(a + '/' + m, strict=False)); br.add(re.search(r\"bridge name='([^']*)'\", t).group(1))\n"
     "for l in open('host-routes.txt'):\n"
     "    w = l.split()\n"
     "    if w and w[0][0].isdigit():\n"
     "        used.append(ipaddress.ip_network(w[0]))\n"
     "print('사용 중:', sorted(map(str, used)), sorted(br))\n"
     "n = next(n for n in (ipaddress.ip_network('192.168.%d.0/24' % i) for i in range(1, 255)) if not any(n.overlaps(u) for u in used))\n"
     "b = next('virbr%d' % i for i in range(10) if 'virbr%d' % i not in br)\n"
     "open('networks/ops.xml', 'w').write(f\"\"\"<network>\n"
     "  <name>ops</name>\n  <forward mode='nat'/>\n  <bridge name='{b}' stp='on' delay='0'/>\n"
     "  <ip address='{n[1]}' netmask='255.255.255.0'>\n    <dhcp>\n      <range start='{n[100]}' end='{n[250]}'/>\n    </dhcp>\n  </ip>\n</network>\n\"\"\")\n"
     "EOF\ncat networks/ops.xml\n\n"
     "# 실제 서버에서는 virsh net-define networks/ops.xml; virsh net-start ops; virsh net-autostart ops\n"
     "# libvirt 는 net-start 때 호스트 경로 표와 충돌하는지 확인하고 거절할 수 있다(버전에 따라 검사 범위가 다르다). 네트워크가 먼저 뜬 뒤에 VPN 경로가 생기면 막아 주지 않아 패킷이 엉뚱한 쪽으로 간다\n"
     "# 192.168.122.0/24 는 libvirt 의 default 네트워크가 쓰는 기본값이라, 중첩 가상화로 게스트 안에 libvirt 를 또 깔면 흔히 겹친다",
     py(G4),
     [chk('이름 ops, NAT, 새 브리지 이름이다', py(C4a)),
      chk('192.168 안의 /24 이고 게이트웨이가 .1 이며 기존 망·경로와 겹치지 않는다', py(C4b)),
      chk('DHCP 범위가 그 /24 안에 100개 이상이고 게이트웨이를 빼고 있다', py(C4c)),
      chk('기존 네트워크 정의 파일은 그대로다', py(C4d))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/vm

# 이미지마다 실제 형식을 본다
for i in images/*.img; do echo $i; qemu-img info $i | grep 'file format'; done

# XML 에 적힌 형식과 줄 번호를 본다. 바로 위의 driver 줄이 그 source 파일의 것이다
grep -n -e '<driver' -e 'source file' domains/*.xml

# 실제와 다른 driver 줄만 고친다. 맨 앞의 숫자가 위에서 본 줄 번호이고, 그 줄에서만 바꾼다. vi 로 고쳐도 된다
sed -i '12s/qcow2/raw/' domains/db01.xml
sed -i '17s/raw/qcow2/' domains/db01.xml
sed -i '12s/raw/qcow2/' domains/web01.xml

# qcow2 를 raw 로 적으면 게스트가 qcow2 머리(메타데이터)를 디스크 내용으로 본다. 부팅이 안 되고, 게스트가 쓰면 이미지가 망가진다
# raw 를 qcow2 로 적으면 QEMU 가 'Image is not in qcow2 format' 으로 열지 않는다
# libvirt 가 형식을 짐작하지 않는 것은 보안 때문이다. raw 디스크를 쓰는 게스트가 qcow2 머리를 써 넣어 호스트의 다른 파일을 백킹으로 가리키게 할 수 있다
# 실제 서버에서는 virsh edit VM 으로 고친다''',
    2: EX + '''cd /srv/vm
cat ticket.txt
qemu-img info images/app02-os.qcow2 | grep 'file format'
qemu-img info images/app02-data.raw | grep 'file format'

# -b 는 원래 디스크, -F 는 그 디스크의 형식이다
qemu-img create -f qcow2 -b /srv/vm/images/app02-os.qcow2 -F qcow2 images/app02-os.prepatch-1482.qcow2
qemu-img create -f qcow2 -b /srv/vm/images/app02-data.raw -F raw images/app02-data.prepatch-1482.qcow2

# XML 이 새 파일을 쓰게 한다. 데이터 디스크는 형식도 raw 에서 qcow2 로 바뀐다
```edit /srv/vm/domains/app02.xml
-      <source file='/srv/vm/images/app02-os.qcow2'/>
+      <source file='/srv/vm/images/app02-os.prepatch-1482.qcow2'/>
```

```edit /srv/vm/domains/app02.xml
-      <driver name='qemu' type='raw'/>
-      <source file='/srv/vm/images/app02-data.raw'/>
+      <driver name='qemu' type='qcow2'/>
+      <source file='/srv/vm/images/app02-data.prepatch-1482.qcow2'/>
```

# raw 디스크 위에 얹은 오버레이는 qcow2 다. XML 의 driver type 을 raw 로 두면 오버레이의 qcow2 머리를 디스크 내용으로 읽어 버린다
# 되돌리려면 XML 을 원래 파일로 돌리고 오버레이를 버린다. 패치가 잘 되면 나중에 qemu-img commit(또는 virsh blockcommit)으로 합친다
# 백킹 파일이 된 원래 디스크를 직접 고치면 그 위 오버레이가 모두 망가진다''',
    3: EX + '''cd /srv/vm

# 디스크 파일과 UEFI 파일을 본다. cdrom, loader, template 은 빼는 것이다
grep -e 'source file' -e loader -e nvram -e 'device=' domains/erp01.xml

# qcow2 디스크는 바탕 파일을 끝까지 따라간다
qemu-img info --backing-chain /srv/vm/images/erp01.snap1.qcow2 | grep -e '^image' -e '^backing file:'

cat > backup/erp01.list <<'EOF'
/srv/vm/images/erp01.snap1.qcow2
/srv/vm/images/erp01.qcow2
/srv/vm/golden/erp-base.qcow2
/srv/vm/golden/ubuntu-22.04.qcow2
/srv/vm/data/erp01-data.raw
/var/lib/libvirt/qemu/nvram/erp01_VARS.fd
/srv/vm/domains/erp01.xml
EOF

# 골든 이미지처럼 여러 VM 이 함께 쓰는 백킹 파일도 이 VM 을 되살리려면 필요하다. 빠지면 새 호스트에서 'Could not open backing file' 로 못 뜬다
# NVRAM(VARS) 파일에는 부팅 순서와 Secure Boot 키 같은 UEFI 변수가 들어 있다. 빠뜨리면 템플릿에서 새로 만들어져 부팅 항목을 잃을 수 있다
# ISO 는 VM 상태가 아니라 미디어라 백업에서 뺀다. 새 호스트에서는 XML 의 cdrom 항목을 떼거나 그 호스트의 ISO 경로로 바꾼다
# OVMF_CODE 는 읽기 전용 펌웨어라 패키지로 다시 깔면 된다. 새 호스트의 경로가 다르면 XML 의 loader·nvram 경로를 고친다
# 상대 경로 백킹은 오버레이 파일이 있는 폴더 기준이다. 폴더 구조를 바꿔 옮기면 qemu-img rebase -u 로 다시 잇는다''',
    4: EX + '''cd /srv/vm

# 이미 쓰는 브리지 이름과 대역을 본다. netmask 255.255.240.0 은 /20 이라 세 번째 숫자 16개를 차지한다
grep -e 'bridge name' -e 'ip address' networks/*.xml
grep 192.168 host-routes.txt

# 어디에도 들지 않는 브리지 번호와 /24 를 골라 쓴다
cat > networks/ops.xml <<'EOF'
<network>
  <name>ops</name>
  <forward mode='nat'/>
  <bridge name='virbr3' stp='on' delay='0'/>
  <ip address='192.168.1.1' netmask='255.255.255.0'>
    <dhcp>
      <range start='192.168.1.100' end='192.168.1.250'/>
    </dhcp>
  </ip>
</network>
EOF

# 실제 서버에서는 virsh net-define networks/ops.xml; virsh net-start ops; virsh net-autostart ops
# libvirt 는 net-start 때 호스트 경로 표와 충돌하는지 확인하고 거절할 수 있다(버전에 따라 검사 범위가 다르다). 네트워크가 먼저 뜬 뒤에 VPN 경로가 생기면 막아 주지 않아 패킷이 엉뚱한 쪽으로 간다
# 192.168.122.0/24 는 libvirt 의 default 네트워크가 쓰는 기본값이라, 중첩 가상화로 게스트 안에 libvirt 를 또 깔면 흔히 겹친다''',
})

if __name__ == '__main__':
    preview(b)
