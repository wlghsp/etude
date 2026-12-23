import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1270: 가상화 단원 72(qemu-img·장치 설정·virsh 객체 명령) 실습 — 1260 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘".
# 주제: 도메인 XML 의 장치(devices) 설정 가운데 아직 실습에 없는 넷. 호스트 쪽 사실(sysfs·ip link 출력)을 읽고 XML 을 고친다.
#   1) GPU 한 장을 VM 에 통째로 넘기기: 호스트 sysfs 사본에서 비어 있는 카드를 고르고, 같은 IOMMU 그룹의 끝 장치(브리지 제외)를 모두
#      <hostdev mode='subsystem' type='pci' managed='yes'> 로 넣기(주소는 16진수 0x — bus='65' 는 10진수로 읽힌다)
#   2) 점보 프레임·VXLAN 브리지에 붙은 NIC 에 브리지와 같은 <mtu size> 넣기(virtio 로), 1500 브리지는 넣지 않기, 묵은 mtu 바로잡기
#   3) 데이터 디스크를 virtio-blk 에서 virtio-scsi 로: 템플릿에 남은 lsilogic 컨트롤러를 virtio-scsi 로, <driver queues> = vCPU 수,
#      target 이름이 sata CD-ROM(sda) 과 겹치지 않게, 디스크의 pci 주소 지우기
#   4) 서버 VM 을 화면 없이(headless): graphics·video·usb tablet·sound·audio·spicevmc 채널·redirdev 걷어내고 직렬 콘솔·게스트 에이전트 채널은 남기기
# 비교한 세트: 단원 72 전부 — 퀴즈 459·460(qemu-img)·461(on_*)·462(disk)·463(driver·iotune)·464·465(interface model·target·bandwidth·vlan·link)·473·474·475,
#   실습 1043·1039·1260·1036·1032·1034(MAC·UUID)·1009(on_crash·on_reboot·cache/io/discard·startupPolicy·bandwidth)·1033·1046·1047·1010·583·584·601(vcpu·memory·
#   NIC 모델 e1000→virtio)·604·605(브리지 타입)·609·611·612(NIC 멀티큐 queues·vhost)·613(SR-IOV·IOMMU·vfio 개념 퀴즈, lspci 에서 VF 주소)·624,
#   단원 48 의 1259·1251·1144·1138(직렬 콘솔·graphics 는 배경으로만)·1132·1108·1014, 스토리지 1021(discard 주석에 virtio-scsi), 610(blkdeviotune).
#   겹치지 않게: iotune·bandwidth·NIC queues·vhost·직렬 콘솔 만들기는 다루지 않는다. 613 은 IOMMU 개념과 lspci 에서 VF 주소 고르기까지라
#   여기서는 IOMMU 그룹을 sysfs 에서 읽어 hostdev XML 을 쓰는 일만 한다. 겹침 grep(new_sets·migrations·02 스냅숏, 2026-12-15): <hostdev·iommu_group·<mtu·
#   <controller·virtio-scsi(1021 주석 하나)·queues=(612 의 NIC 뿐)·<graphics·<video(1138 배경 XML)·spicevmc·redirdev·<sound·<audio·tablet·점보 — 실습에는 없다.
# 샌드박스 linux(etude-linux, lt-d 에서 확인): python3 3.10·vi·sed·readlink 있음. virsh·libvirt·xmllint·lspci·PCI 장치 없음. 그래서 호스트 sysfs 는
#   setup 이 /srv/host/sys 에 진짜 sysfs 와 같은 모양(디렉터리·vendor/device/class 파일·iommu_group·driver 심볼릭 링크)으로 만들고, lspci -nnD 출력은 사본 파일로 둔다.
#   XML 은 python3(xml.etree)로 채점한다. libvirt·QEMU·게스트의 동작(정의 거절, 기본 장치 추가 등)은 문서 기준이라 글에서 단정하지 않는다.
#   docker exec 의 umask 가 0 이라 setup 에서 022 로 맞춘다.
# 기대값은 /var/tmp/.lab_* (위협 모델 안). 생성·채점 파이썬은 base64 로 감싸 python3 - 로 돌린다.

D = '/srv/vm'


def py(src):
    return f"echo {base64.b64encode(src.encode()).decode()} | base64 -d | python3 -"


PRE = r'''import os, json, random, shutil, glob, hashlib, uuid
import xml.etree.ElementTree as ET
os.umask(0o022)
D = '/srv/vm'
shutil.rmtree(D, ignore_errors=True); shutil.rmtree('/srv/host', ignore_errors=True)
for f in glob.glob('/var/tmp/.lab_*'):
    os.remove(f)
os.makedirs(D + '/images'); os.makedirs(D + '/domains')
def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()
def mac():
    return '52:54:00:%02x:%02x:%02x' % tuple(random.randrange(256) for _ in range(3))
def head(name, vcpu=None, mem=None):
    vcpu = vcpu or random.choice([2, 4]); mem = mem or random.choice([4, 8, 16])
    return ["<domain type='kvm'>", f"  <name>{name}</name>", f"  <uuid>{uuid.uuid4()}</uuid>",
            f"  <memory unit='KiB'>{mem << 20}</memory>", f"  <currentMemory unit='KiB'>{mem << 20}</currentMemory>",
            f"  <vcpu placement='static'>{vcpu}</vcpu>",
            "  <os>", "    <type arch='x86_64' machine='pc-q35-6.2'>hvm</type>", "    <boot dev='hd'/>", "  </os>",
            "  <features>", "    <acpi/>", "    <apic/>", "  </features>", "  <cpu mode='host-passthrough' check='none'/>",
            "  <clock offset='utc'/>", "  <on_poweroff>destroy</on_poweroff>", "  <on_reboot>restart</on_reboot>", "  <on_crash>destroy</on_crash>",
            "  <devices>", "    <emulator>/usr/bin/qemu-system-x86_64</emulator>"]
def disk(path, tgt, bus='virtio', fmt='qcow2', addr=''):
    return [f"    <disk type='file' device='disk'>", f"      <driver name='qemu' type='{fmt}' cache='none' io='native'/>",
            f"      <source file='{path}'/>", f"      <target dev='{tgt}' bus='{bus}'/>"] + ([addr] if addr else []) + ["    </disk>"]
def pciaddr(bus):
    return f"      <address type='pci' domain='0x0000' bus='0x{bus:02x}' slot='0x00' function='0x0'/>"
def nic(kind, src, model='virtio', extra=()):
    a = 'network' if kind == 'network' else 'bridge'
    return [f"    <interface type='{kind}'>", f"      <mac address='{mac()}'/>", f"      <source {a}='{src}'/>",
            f"      <model type='{model}'/>"] + list(extra) + ["    </interface>"]
SERIAL = ["    <serial type='pty'>", "      <target type='isa-serial' port='0'>", "        <model name='isa-serial'/>", "      </target>", "    </serial>",
          "    <console type='pty'>", "      <target type='serial' port='0'/>", "    </console>"]
QGA = ["    <channel type='unix'>", "      <target type='virtio' name='org.qemu.guest_agent.0'/>", "    </channel>"]
TAIL = ["    <memballoon model='virtio'/>", "  </devices>", "</domain>", ""]
def canon(p, drop=None):
    r = ET.parse(p).getroot()
    for e in r.iter():
        e.text = (e.text or '').strip(); e.tail = ''
    if drop:
        drop(r)
    return ET.tostring(r).decode()
def save(p, lines):
    open(p, 'w').write('\n'.join(lines))
'''

CK = r'''import json, sys, os, hashlib, xml.etree.ElementTree as ET
def canon(p, drop=None):
    r = ET.parse(p).getroot()
    for e in r.iter():
        e.text = (e.text or '').strip(); e.tail = ''
    if drop:
        drop(r)
    return ET.tostring(r).decode()
def md5ok(m):
    for p, h in m.items():
        try:
            if hashlib.md5(open(p, 'rb').read()).hexdigest() != h:
                return False
        except OSError:
            return False
    return True
def num(v):
    return int(v, 0)
'''

b = SetBuilder(1270, 'VM 장치 설정 고치기: GPU 를 IOMMU 그룹째 넘기기, 브리지에 맞는 NIC MTU, virtio-scsi 로 옮기기, 화면 없는 서버 VM',
               '도메인 XML 의 장치(devices) 설정을 호스트 쪽 사실에 맞춰 고칩니다. 호스트 sysfs 에서 IOMMU 그룹을 읽어 GPU 를 hostdev 로 넘기고, '
               '브리지의 MTU 를 읽어 NIC 에 mtu 를 주고, 데이터 디스크를 큐가 여럿인 virtio-scsi 컨트롤러로 옮기고, 서버 VM 에서 화면·소리·USB 리다이렉션 장치를 걷어냅니다.',
               'linux', '가상화', 72, 0, '🔌',
               [{"title": "libvirt: Domain XML — Host device assignment (hostdev)", "url": "https://libvirt.org/formatdomain.html#host-device-assignment"},
                {"title": "Linux kernel: VFIO — IOMMU groups", "url": "https://docs.kernel.org/driver-api/vfio.html"},
                {"title": "libvirt: Domain XML — Network interfaces (MTU configuration)", "url": "https://libvirt.org/formatdomain.html#mtu-configuration"},
                {"title": "libvirt: Domain XML — Controllers", "url": "https://libvirt.org/formatdomain.html#controllers"},
                {"title": "libvirt: Domain XML — Graphical framebuffers·Video devices", "url": "https://libvirt.org/formatdomain.html#graphical-framebuffers"}], 1270)
b.use_case = 'GPU 를 VM 에 넘기거나, 점보 프레임 네트워크에서 VM 만 느리거나, 디스크를 많이 붙일 VM 을 준비하거나, 서버 VM 의 그래픽 콘솔을 닫을 때 도메인 XML 을 바로 고칠 수 있어요.'

INTRO = f'샌드박스에는 libvirt 가 없어 VM 정의는 `{D}/domains/*.xml` 파일로만 고칩니다(실제 서버라면 `virsh edit`). 파일은 `vi` 나 `sed`, `python3` 로 고쳐도 됩니다.\n\n'

# ---------------------------------------------------------------- 1 GPU 를 IOMMU 그룹째 넘기기
G1 = PRE + r'''
H = '/srv/host/sys'
P = H + '/bus/pci/devices'
os.makedirs(P); os.makedirs(H + '/kernel/iommu_groups')
NAMES = {'0600': 'Host bridge', '0604': 'PCI bridge', '0300': 'VGA compatible controller', '0403': 'Audio device', '0c03': 'USB controller',
         '0c80': 'Serial bus controller', '0200': 'Ethernet controller', '0108': 'Non-Volatile memory controller', '0106': 'SATA controller'}
VEN = {'8086': 'Intel Corporation', '10de': 'NVIDIA Corporation', '144d': 'Samsung Electronics Co Ltd'}
devs = []  # (주소, 클래스, vendor, device, 드라이버, 그룹)
gs = random.sample(range(1, 60), 12)
devs.append(('0000:00:00.0', '0600', '8086', '09a2', None, gs[0]))
devs.append(('0000:00:17.0', '0106', '8086', 'a182', 'ahci', gs[1]))
nvb = random.choice([0x02, 0x03]); devs.append((f'0000:{nvb:02x}:00.0', '0108', '144d', 'a80a', 'nvme', gs[2]))
nicb = random.choice([0x31, 0x4a]); devs.append((f'0000:{nicb:02x}:00.0', '0200', '8086', '1521', 'igb', gs[3])); devs.append((f'0000:{nicb:02x}:00.1', '0200', '8086', '1521', 'igb', gs[4]))
b1, b2 = sorted(random.sample([0x17, 0x3b, 0x65, 0x81, 0xb3, 0xca], 2))
rp1, rp2 = random.sample([1, 3, 5, 7], 2)
free = random.choice([0, 1])
want = []
for i, (bus, rp, g) in enumerate([(b1, rp1, gs[5]), (b2, rp2, gs[6])]):
    used = i != free
    fn = [('0300', '2204', 'nvidia'), ('0403', '1aef', 'snd_hda_intel')]
    if not used or random.random() < 0.5:
        fn += [('0c03', '1ad6', 'xhci_hcd'), ('0c80', '1ad7', 'nvidia-gpu')]
    devs.append((f'0000:00:{rp:02x}.0', '0604', '8086', '347a', 'pcieport', g))
    for f, (cl, dv, drv) in enumerate(fn):
        a = f'0000:{bus:02x}:00.{f}'
        devs.append((a, cl, '10de', dv, 'vfio-pci' if used else drv, g))
        if not used:
            want.append([0, bus, 0, f])
    if used:
        used_fn = [(bus, f) for f in range(len(fn))]
for a, cl, ven, dv, drv, g in devs:
    d = f'{P}/{a}'; os.makedirs(d)
    open(d + '/vendor', 'w').write(f'0x{ven}\n'); open(d + '/device', 'w').write(f'0x{dv}\n'); open(d + '/class', 'w').write(f'0x{cl}00\n')
    gd = f'{H}/kernel/iommu_groups/{g}/devices'; os.makedirs(gd, exist_ok=True)
    os.symlink(f'../../../../kernel/iommu_groups/{g}', d + '/iommu_group')
    os.symlink(f'../../../../bus/pci/devices/{a}', f'{gd}/{a}')
    if drv:
        os.makedirs(f'{H}/bus/pci/drivers/{drv}', exist_ok=True)
        os.symlink(f'../../drivers/{drv}', d + '/driver')
with open('/srv/host/lspci-nnD.txt', 'w') as f:
    for a, cl, ven, dv, drv, g in sorted(devs):
        f.write(f'{a} {NAMES[cl]} [{cl}]: {VEN[ven]} Device [{ven}:{dv}] (rev a1)\n')
# render01: 이미 쓰는 카드, ml02: 넘겨받을 VM
L = head('render01', 8, 32) + disk(D + '/images/render01.qcow2', 'vda', addr=pciaddr(4)) + nic('network', 'default')
for bus, f in used_fn:
    L += ["    <hostdev mode='subsystem' type='pci' managed='yes'>", "      <source>",
          f"        <address domain='0x0000' bus='0x{bus:02x}' slot='0x00' function='0x{f}'/>", "      </source>", "    </hostdev>"]
save(D + '/domains/render01.xml', L + SERIAL + TAIL)
save(D + '/domains/ml02.xml', head('ml02', 8, 32) + disk(D + '/images/ml02.qcow2', 'vda', addr=pciaddr(4)) + nic('network', 'default') + SERIAL + QGA + TAIL)
for v in ('render01', 'ml02'):
    open(f'{D}/images/{v}.qcow2', 'wb').close()
open(D + '/ticket.txt', 'w').write(
    '요청: ml02(학습용 VM)에 GPU(10de:2204) 한 장을 통째로 넘겨 주세요. 이 호스트에는 같은 카드가 두 장 있고, 한 장은 render01 이 이미 쓰고 있습니다(켜져 있음)\n'
    '- 호스트의 lspci -nnD 출력: /srv/host/lspci-nnD.txt, 호스트 sysfs 사본: /srv/host/sys (진짜 /sys 와 같은 모양)\n'
    '- VFIO 는 IOMMU 그룹 단위로 장치를 넘긴다. 그룹 안의 다른 끝 장치(endpoint)도 같은 VM 에 줘야 한다. PCI 브리지(루트 포트)는 넘기지 않는다\n'
    '- libvirt 가 호스트 드라이버를 떼고 붙이게(managed) 할 것\n')
can = canon(D + '/domains/ml02.xml')
json.dump({'want': sorted(want), 'canon': can, 'md5': {D + '/domains/render01.xml': md5(D + '/domains/render01.xml')}}, open('/var/tmp/.lab_s1', 'w'))
'''
C1a = CK + r'''
s = json.load(open('/var/tmp/.lab_s1'))
try:
    r = ET.parse('/srv/vm/domains/ml02.xml').getroot()
    got = []
    for h in r.find('devices').findall('hostdev'):
        if (h.get('mode'), h.get('type'), h.get('managed')) != ('subsystem', 'pci', 'yes'):
            sys.exit(1)
        a = h.find('source/address')
        got.append([num(a.get('domain', '0')), num(a.get('bus')), num(a.get('slot')), num(a.get('function'))])
except Exception:
    sys.exit(1)
sys.exit(0 if sorted(got) == s['want'] else 1)
'''
C1b = CK + r'''
s = json.load(open('/var/tmp/.lab_s1'))
def drop(r):
    dv = r.find('devices')
    for h in dv.findall('hostdev'):
        dv.remove(h)
try:
    ok = canon('/srv/vm/domains/ml02.xml', drop) == s['canon']
except Exception:
    sys.exit(1)
sys.exit(0 if ok and md5ok(s['md5']) else 1)
'''

b.nt('GPU 한 장을 IOMMU 그룹째 VM 에 넘기기',
     INTRO + f'`{D}/ticket.txt` 를 읽으세요. 이 장비에는 진짜 PCI 장치가 없어서, 호스트의 `lspci -nnD` 출력과 sysfs 를 `/srv/host/` 에 사본으로 두었습니다.\n\n'
     '`ml02` 의 정의(`ml02.xml`)에 **비어 있는 GPU 카드와, 그 카드와 같은 IOMMU 그룹에 있는 끝 장치 전부**를 PCI 호스트 장치로 넣으세요.\n\n'
     '- 각 장치는 `<hostdev mode=\'subsystem\' type=\'pci\' managed=\'yes\'>` 안의 `<source><address domain=… bus=… slot=… function=…/></source>` 로 적습니다\n'
     '- PCI 브리지는 넣지 않습니다. `render01.xml` 과 `ml02.xml` 의 다른 부분은 그대로 둡니다',
     '같은 카드 두 장 가운데 어느 쪽이 쓰이고 있는지는 `render01.xml` 의 hostdev 주소나 sysfs 의 `driver` 링크(`vfio-pci` 에 묶여 있음)로 압니다. '
     '장치의 그룹은 `readlink /srv/host/sys/bus/pci/devices/<주소>/iommu_group`, 그룹의 구성원은 `ls /srv/host/sys/kernel/iommu_groups/<번호>/devices` 로 봅니다. '
     '클래스 `[0604]` 가 PCI 브리지입니다. 주소 `0000:65:00.1` 은 domain 0000, bus 65, slot 00, function 1 이고 모두 16진수라 XML 에는 `bus=\'0x65\'` 처럼 `0x` 를 붙입니다.',
     r'''cd /srv/vm; cat ticket.txt; grep 10de:2204 /srv/host/lspci-nnD.txt
grep -A1 '<address' domains/render01.xml
S=/srv/host/sys
for a in $(grep 10de:2204 /srv/host/lspci-nnD.txt | cut -d' ' -f1); do echo "$a driver=$(basename $(readlink $S/bus/pci/devices/$a/driver)) group=$(basename $(readlink $S/bus/pci/devices/$a/iommu_group))"; done
a=$(for a in $(grep 10de:2204 /srv/host/lspci-nnD.txt | cut -d' ' -f1); do [ "$(basename $(readlink $S/bus/pci/devices/$a/driver))" != vfio-pci ] && echo $a; done)
g=$(basename $(readlink $S/bus/pci/devices/$a/iommu_group)); echo "free=$a group=$g"; ls $S/kernel/iommu_groups/$g/devices
for d in $(ls $S/kernel/iommu_groups/$g/devices); do grep "^$d " /srv/host/lspci-nnD.txt; done
for d in $(ls $S/kernel/iommu_groups/$g/devices); do
  [ "$(cat $S/bus/pci/devices/$d/class)" = 0x060400 ] && continue
  b=$(echo $d | cut -d: -f2); sl=$(echo $d | cut -d: -f3 | cut -d. -f1); f=${d##*.}
  printf "    <hostdev mode='subsystem' type='pci' managed='yes'>\n      <source>\n        <address domain='0x0000' bus='0x%s' slot='0x%s' function='0x%s'/>\n      </source>\n    </hostdev>\n" $b $sl $f
done > /tmp/hostdev.xml
cat /tmp/hostdev.xml
sed -i '/<memballoon/e cat /tmp/hostdev.xml' domains/ml02.xml
grep -B1 -A4 '<hostdev' domains/ml02.xml

# 그룹의 장치 하나만 넘기면 VFIO 가 그룹을 쓸 수 없다(같은 그룹의 다른 장치가 호스트 드라이버에 남아 있으면 격리가 안 된다). 그래서 GPU 의 오디오·USB 기능도 함께 준다
# 루트 포트 같은 브리지는 넘기는 대상이 아니다. 루트 포트가 ACS 를 지원하지 않으면 그 아래 장치들이 브리지와 한 그룹으로 묶인다
# 주소를 bus='65' 처럼 0x 없이 쓰면 10진수 65(=0x41)로 읽혀 엉뚱한 장치를 가리킨다
# managed='yes' 면 libvirt 가 VM 을 켤 때 호스트 드라이버(nvidia·snd_hda_intel)에서 떼어 vfio-pci 에 묶고, 끄면 되돌린다
# 실제 서버에서는 virsh nodedev-list --cap pci, virsh nodedev-dumpxml pci_0000_65_00_0 의 <iommuGroup> 으로도 같은 것을 볼 수 있다''',
     py(G1),
     [chk('ml02 에 비어 있는 카드의 그룹 끝 장치가 모두 managed hostdev 로 들어 있다(브리지 제외)', py(C1a)),
      chk('render01.xml 과 ml02.xml 의 다른 부분은 그대로다', py(C1b))])

# ---------------------------------------------------------------- 2 브리지에 맞는 MTU
G2 = PRE + r'''
vl = random.sample(range(10, 400), 4)
mtus = [9000, 9000, 1450, 1500]
random.shuffle(mtus)
while mtus.count(1500) != 1 or 1450 not in mtus:
    random.shuffle(mtus)
br = {f'br-v{v}': m for v, m in zip(vl, mtus)}
big = [b for b, m in br.items() if m != 1500]; one = [b for b, m in br.items() if m == 1500][0]
with open('/srv/host_ip_link.txt', 'w') as f:
    f.write('$ ip link show type bridge\n')
    for i, (b, m) in enumerate(sorted(br.items()), 5):
        f.write(f'{i}: {b}: <BROADCAST,MULTICAST,UP,LOWER_UP> mtu {m} qdisc noqueue state UP mode DEFAULT group default qlen 1000\n'
                f'    link/ether {mac().replace("52:54:00", "3c:ec:ef")} brd ff:ff:ff:ff:ff:ff\n')
vms = random.sample(['app', 'db', 'cache', 'mq', 'search', 'etl'], 3)
vms = ['%s%02d' % (v, random.randrange(1, 30)) for v in vms]
# 각 NIC: (vm, 브리지, 모델, 있던 mtu)
plan = {vms[0]: [(big[0], 'virtio', None), (one, 'e1000', None)],
        vms[1]: [(big[1], 'e1000', None), (big[2], 'virtio', 1500)],
        vms[2]: [(one, 'virtio', 9000), (big[0], 'virtio', None), (big[2], 'virtio', None)]}
exp, can = {}, {}
for v in vms:
    L = head(v) + disk(f'{D}/images/{v}.qcow2', 'vda') + nic('network', 'default', extra=["      <mtu size='1500'/>"] if v == vms[0] else [])
    for b, model, old in plan[v]:
        L += nic('bridge', b, model, [f"      <mtu size='{old}'/>"] if old else [])
    x = f'{D}/domains/{v}.xml'
    save(x, L + SERIAL + TAIL)
    open(f'{D}/images/{v}.qcow2', 'wb').close()
    def drop(r):
        for i in r.find('devices').findall('interface'):
            if i.get('type') != 'bridge':
                continue
            for m in i.findall('mtu'):
                i.remove(m)
            if br[i.find('source').get('bridge')] != 1500:
                i.remove(i.find('model'))
    can[x] = canon(x, drop)
open(D + '/ticket.txt', 'w').write(
    '증상: 스토리지·오버레이 브리지에 붙은 VM 들의 큰 패킷 전송이 느리거나 끊긴다(작은 ping 은 됨)\n'
    '- 호스트 브리지 상태: /srv/host_ip_link.txt (ip link 출력)\n'
    '- 결정: 브리지에 붙은(type=bridge) NIC 는 게스트 MTU 를 그 브리지의 MTU 와 같게 한다. 1500 이 아닌 브리지만 <mtu> 를 준다\n'
    '- MTU 는 virtio NIC 로 게스트에 알려 주므로, <mtu> 를 줄 NIC 가 e1000 이면 virtio 로 바꾼다(게스트들은 virtio 드라이버가 있음)\n'
    '- libvirt 가상 네트워크(type=network) NIC 는 이번 일과 관계없음\n')
json.dump({'br': br, 'canon': can}, open('/var/tmp/.lab_s2', 'w'))
'''
C2a = CK + r'''
s = json.load(open('/var/tmp/.lab_s2'))
try:
    for x in s['canon']:
        for i in ET.parse(x).getroot().find('devices').findall('interface'):
            if i.get('type') != 'bridge':
                continue
            m = s['br'][i.find('source').get('bridge')]
            got = [int(e.get('size')) for e in i.findall('mtu')]
            if m != 1500:
                if got != [m] or i.find('model').get('type') != 'virtio':
                    sys.exit(1)
            elif got not in ([], [1500]):
                sys.exit(1)
except Exception:
    sys.exit(1)
'''
C2b = CK + r'''
s = json.load(open('/var/tmp/.lab_s2'))
br = s['br']
def drop(r):
    for i in r.find('devices').findall('interface'):
        if i.get('type') != 'bridge':
            continue
        for m in i.findall('mtu'):
            i.remove(m)
        if br[i.find('source').get('bridge')] != 1500:
            i.remove(i.find('model'))
try:
    ok = all(canon(x, drop) == c for x, c in s['canon'].items())
except Exception:
    sys.exit(1)
sys.exit(0 if ok else 1)
'''

b.nt('점보 프레임 브리지에 붙은 VM 만 느리다: NIC MTU 맞추기',
     INTRO + f'`{D}/ticket.txt` 를 읽으세요. 호스트의 브리지 MTU 는 `/srv/host_ip_link.txt` 에 있습니다.\n\n'
     '세 VM 의 정의에서 **브리지에 붙은 NIC 마다** 게스트 MTU 를 그 브리지에 맞추세요.\n\n'
     '- MTU 가 1500 이 아닌 브리지의 NIC: `<interface>` 안에 `<mtu size=\'브리지 MTU\'/>` 를 두고, 모델이 `e1000` 이면 `virtio` 로 바꿉니다\n'
     '- 1500 브리지의 NIC: `<mtu>` 를 두지 않거나 1500 으로 둡니다(브리지와 다른 값이 남아 있으면 고칩니다). 모델은 그대로 둡니다\n'
     '- `type=\'network\'` NIC 와 XML 의 다른 부분(MAC 포함)은 그대로 둡니다',
     '`ip link` 출력의 `mtu 9000` 처럼 브리지 이름 뒤의 숫자가 MTU 입니다. NIC 가 어느 브리지에 붙었는지는 `<source bridge=\'…\'/>` 입니다. '
     '이미 `<mtu>` 가 들어 있는 NIC 도 있으니 값이 맞는지 보세요. 손으로 고쳐도 되고, `python3` 의 `xml.etree.ElementTree` 로 고쳐도 됩니다.',
     r'''cd /srv/vm; cat ticket.txt; cat /srv/host_ip_link.txt
grep -n -A4 "<interface type='bridge'" domains/*.xml
python3 - <<'EOF'
import re, glob, xml.etree.ElementTree as ET
br = dict(re.findall(r'^\d+: (\S+): .* mtu (\d+) ', open('/srv/host_ip_link.txt').read(), re.M))
for x in sorted(glob.glob('/srv/vm/domains/*.xml')):
    t = ET.parse(x)
    for i in t.getroot().iter('interface'):
        if i.get('type') != 'bridge':
            continue
        m = int(br[i.find('source').get('bridge')])
        for e in i.findall('mtu'):
            i.remove(e)
        if m != 1500:
            i.find('model').set('type', 'virtio')
            ET.SubElement(i, 'mtu', size=str(m))
        print(x, i.find('source').get('bridge'), m, i.find('model').get('type'))
    t.write(x)
EOF
grep -n -A5 '<interface type=.bridge' domains/*.xml

# 게스트 MTU 가 브리지보다 작으면 큰 프레임의 이점을 못 쓰고, 크면 브리지를 못 지나는 큰 패킷이 버려진다. 작은 ping 은 되는데 큰 전송만 멈추는 증상이 흔하다
# VXLAN 같은 오버레이는 바깥 머리(50바이트 정도)만큼 MTU 가 작다(1450). 이것을 게스트가 모르면 1500 으로 보내다 끊긴다
# <mtu> 는 QEMU 에서 virtio-net 의 host_mtu 로 게스트에 전해진다. 게스트 드라이버가 그 값을 받아 인터페이스 MTU 를 맞추는 것이 보통이다
# 실제 서버에서는 virsh edit 로 고치고 VM 을 껐다 켠 뒤, 게스트에서 ip link 로 MTU 를, ping -M do -s 8972 같은 명령으로 큰 패킷이 지나가는지 확인한다''',
     py(G2),
     [chk('MTU 가 1500 이 아닌 브리지의 NIC 는 같은 mtu·virtio, 1500 브리지의 NIC 는 mtu 없음 또는 1500', py(C2a)),
      chk('network NIC·1500 브리지 NIC 모델·XML 의 다른 부분은 그대로다', py(C2b))])

# ---------------------------------------------------------------- 3 virtio-scsi 로 옮기기
G3 = PRE + r'''
vcpu = random.choice([4, 6, 8, 12])
vm = 'file%02d' % random.randrange(1, 40)
n = random.randint(3, 5)
names = random.sample(['home', 'share', 'scan', 'archive', 'proj', 'media', 'backup'], n)
L = head(vm, vcpu, 16) + disk(f'{D}/images/{vm}-os.qcow2', 'vda', addr=pciaddr(4))
data = []
for k, nm in enumerate(names):
    p = f'{D}/images/{vm}-{nm}.qcow2'; data.append(p)
    L += disk(p, 'vd' + 'bcdefg'[k], addr=pciaddr(5 + k))
    open(p, 'wb').close()
open(f'{D}/images/{vm}-os.qcow2', 'wb').close()
L += ["    <disk type='file' device='cdrom'>", "      <driver name='qemu' type='raw'/>", f"      <source file='{D}/images/tools.iso'/>",
      "      <target dev='sda' bus='sata'/>", "      <readonly/>", "      <address type='drive' controller='0' bus='0' target='0' unit='0'/>", "    </disk>"]
open(f'{D}/images/tools.iso', 'wb').close()
L += ["    <controller type='usb' index='0' model='qemu-xhci'/>", "    <controller type='sata' index='0'/>",
      "    <controller type='scsi' index='0' model='lsilogic'/>", "    <controller type='pci' index='0' model='pcie-root'/>"]
for k in range(1, 6 + n):
    L += [f"    <controller type='pci' index='{k}' model='pcie-root-port'/>"]
L += nic('network', 'default') + SERIAL + QGA + TAIL
x = f'{D}/domains/{vm}.xml'
save(x, L)
def drop(r):
    dv = r.find('devices')
    for c in dv.findall('controller'):
        if c.get('type') == 'scsi':
            dv.remove(c)
    for d in dv.findall('disk'):
        if d.find('source').get('file') in data:
            for e in d.findall('target') + d.findall('address'):
                d.remove(e)
can = canon(x, drop)
open(D + '/ticket.txt', 'w').write(
    f'{vm}(파일 서버)에 앞으로 데이터 디스크를 수십 개 더 붙일 예정. virtio-blk 는 디스크마다 PCI 장치(슬롯)를 하나씩 쓰니,\n'
    '데이터 디스크를 virtio-scsi 컨트롤러 하나 아래로 옮긴다(SCSI 컨트롤러 하나에 디스크를 많이 붙일 수 있음)\n'
    '- 운영체제 디스크(vda)와 CD-ROM 은 지금 그대로\n'
    '- 컨트롤러는 큐를 vCPU 수만큼 쓰게 할 것(문서 권장)\n'
    '- 게스트의 fstab 은 UUID 로 마운트하므로 디스크 이름(vdX→sdX)이 바뀌어도 된다\n')
json.dump({'x': x, 'data': data, 'vcpu': vcpu, 'canon': can}, open('/var/tmp/.lab_s3', 'w'))
'''
C3a = CK + r'''
s = json.load(open('/var/tmp/.lab_s3'))
try:
    dv = ET.parse(s['x']).getroot().find('devices')
    sc = [c for c in dv.findall('controller') if c.get('type') == 'scsi']
    ok = len(sc) == 1 and sc[0].get('model') == 'virtio-scsi' and sc[0].get('index', '0') == '0' and \
        len(sc[0].findall('driver')) == 1 and int(sc[0].find('driver').get('queues', '0')) == s['vcpu']
except Exception:
    sys.exit(1)
sys.exit(0 if ok else 1)
'''
C3b = CK + r'''
s = json.load(open('/var/tmp/.lab_s3'))
try:
    dv = ET.parse(s['x']).getroot().find('devices')
    tg, ad = [], []
    for d in dv.findall('disk'):
        tg.append(d.find('target').get('dev'))
        if d.find('source').get('file') not in s['data']:
            continue
        t = d.find('target')
        if t.get('bus') != 'scsi' or not t.get('dev', '').startswith('sd'):
            sys.exit(1)
        for a in d.findall('address'):
            if a.get('type') != 'drive' or a.get('controller', '0') != '0':
                sys.exit(1)
            ad.append((a.get('bus', '0'), a.get('target', '0'), a.get('unit', '0')))
    ok = len(tg) == len(set(tg)) and len(ad) == len(set(ad))
except Exception:
    sys.exit(1)
sys.exit(0 if ok else 1)
'''
C3c = CK + r'''
s = json.load(open('/var/tmp/.lab_s3'))
def drop(r):
    dv = r.find('devices')
    for c in dv.findall('controller'):
        if c.get('type') == 'scsi':
            dv.remove(c)
    for d in dv.findall('disk'):
        if d.find('source').get('file') in s['data']:
            for e in d.findall('target') + d.findall('address'):
                d.remove(e)
try:
    ok = canon(s['x'], drop) == s['canon']
except Exception:
    sys.exit(1)
sys.exit(0 if ok else 1)
'''

b.nt('데이터 디스크를 virtio-scsi 컨트롤러 아래로 옮기기',
     INTRO + f'`{D}/ticket.txt` 를 읽으세요. VM 정의는 `{D}/domains/` 에 하나 있습니다.\n\n'
     '데이터 디스크(`vda` 와 CD-ROM 을 뺀 디스크)를 모두 **virtio-scsi 컨트롤러** 아래로 옮기세요.\n\n'
     '- SCSI 컨트롤러는 `index=\'0\'` 하나만 두고, 모델은 `virtio-scsi`, `<driver queues=\'…\'/>` 의 큐 수는 이 VM 의 vCPU 수로 합니다\n'
     '- 데이터 디스크의 `<target>` 은 `bus=\'scsi\'` 에 `sd` 로 시작하는 이름이고, 모든 디스크의 target 이름은 서로 달라야 합니다. 데이터 디스크에 남은 PCI 주소(`<address type=\'pci\'>`)는 지웁니다(주소를 직접 쓴다면 `type=\'drive\'` 로, 서로 겹치지 않게)\n'
     '- `vda`·CD-ROM·디스크의 `source`·`driver` 와 XML 의 다른 부분은 그대로 둡니다',
     'SCSI 컨트롤러가 이미 하나 있는지 먼저 보세요. 컨트롤러 요소는 `<controller type=\'scsi\' index=\'0\' model=\'…\'>` 안에 `<driver queues=\'N\'/>` 를 둡니다. '
     'CD-ROM 이 이미 `sda` 라는 이름을 쓰고 있습니다. virtio-blk 디스크의 PCI 주소를 그대로 두면 SCSI 디스크에는 맞지 않는 주소가 됩니다.',
     r'''cd /srv/vm; cat ticket.txt; x=$(ls domains/*.xml); grep -n "<vcpu\|<target dev\|<controller type='scsi'" $x
python3 - "$x" <<'EOF'
import sys, xml.etree.ElementTree as ET
x = sys.argv[1]; t = ET.parse(x); r = t.getroot(); dv = r.find('devices')
vcpu = r.find('vcpu').text.strip()
c = [c for c in dv.findall('controller') if c.get('type') == 'scsi'][0]
c.set('model', 'virtio-scsi')
ET.SubElement(c, 'driver', queues=vcpu)
used = {d.find('target').get('dev') for d in dv.findall('disk')}
names = iter(n for n in ('sd' + ch for ch in 'abcdefghij') if n not in used)
for d in dv.findall('disk'):
    tg = d.find('target')
    if d.get('device') != 'disk' or tg.get('dev') == 'vda':
        continue
    tg.set('dev', next(names)); tg.set('bus', 'scsi')
    for a in d.findall('address'):
        d.remove(a)
    print(d.find('source').get('file'), tg.get('dev'))
t.write(x)
EOF
grep -n "<target dev\|<address\|scsi\|queues" $x

# 템플릿에 남아 있던 lsilogic 은 게스트가 에뮬레이션 LSI 드라이버로 다루는 컨트롤러다. 새 컨트롤러를 index 0 으로 하나 더 넣지 말고 그 모델을 바꾼다
# queues 를 vCPU 수만큼 주면 입출력 요청이 여러 큐로 나뉘어 한 CPU 에 몰리지 않는다(libvirt 문서 권장)
# CD-ROM 이 sata 의 sda 다. 데이터 디스크도 sda 부터 이름을 붙이면 target 이름이 겹친다. target 이름은 libvirt 가 순서를 정하는 데 쓰는 힌트일 뿐,
#   게스트 안의 /dev/sdX 이름과 꼭 같지는 않다 — 그래서 게스트 fstab 은 UUID 로 적어 두는 것이 안전하다
# PCI 주소를 지우면 libvirt 가 정의할 때 보통 SCSI 주소(drive: controller·bus·target·unit)를 채워 준다
# 실제 서버에서는 virsh edit 로 고치고 VM 을 껐다 켠 뒤, 게스트에서 lsblk -S 로 디스크가 SCSI 로 보이는지 확인한다''',
     py(G3),
     [chk('SCSI 컨트롤러는 index 0 의 virtio-scsi 하나이고 queues 가 vCPU 수다', py(C3a)),
      chk('데이터 디스크는 scsi 버스의 sd 이름이고 target·주소가 겹치지 않는다(PCI 주소 없음)', py(C3b)),
      chk('vda·CD-ROM·디스크 source·driver 와 XML 의 다른 부분은 그대로다', py(C3c))])

# ---------------------------------------------------------------- 4 화면 없는 서버 VM
G4 = PRE + r'''
srv = ['%s%02d' % (v, random.randrange(1, 30)) for v in random.sample(['api', 'db', 'kafka', 'redis', 'batch', 'gw'], random.choice([2, 3]))]
desk = ['desk%02d' % random.randrange(1, 30)]
SPICE = ["    <graphics type='spice' autoport='yes'>", "      <listen type='address' address='0.0.0.0'/>", "      <image compression='off'/>", "    </graphics>",
         "    <sound model='ich9'/>", "    <audio id='1' type='spice'/>",
         "    <video>", "      <model type='qxl' ram='65536' vram='65536' vgamem='16384' heads='1' primary='yes'/>", "    </video>",
         "    <channel type='spicevmc'>", "      <target type='virtio' name='com.redhat.spice.0'/>", "    </channel>",
         "    <redirdev bus='usb' type='spicevmc'/>", "    <redirdev bus='usb' type='spicevmc'/>"]
VNC = ["    <graphics type='vnc' port='-1' autoport='yes' listen='0.0.0.0'/>", "    <video>", "      <model type='vga' vram='16384' heads='1' primary='yes'/>", "    </video>"]
INP = ["    <input type='tablet' bus='usb'/>", "    <input type='mouse' bus='ps2'/>", "    <input type='keyboard' bus='ps2'/>"]
vnc_vm = random.choice(srv)
can, md = {}, {}
for v in srv + desk:
    L = head(v) + disk(f'{D}/images/{v}.qcow2', 'vda', addr=pciaddr(4)) + ["    <controller type='usb' index='0' model='qemu-xhci'/>"] + nic('network', 'default') + SERIAL + QGA + INP
    L += VNC if v == vnc_vm else SPICE
    x = f'{D}/domains/{v}.xml'
    save(x, L + TAIL)
    open(f'{D}/images/{v}.qcow2', 'wb').close()
    if v in desk:
        md[x] = md5(x)
DROP = r"""
def drop(r):
    dv = r.find('devices')
    for e in list(dv):
        if e.tag in ('graphics', 'video', 'sound', 'audio', 'redirdev', 'input') or (e.tag == 'channel' and e.get('type') == 'spicevmc'):
            dv.remove(e)
"""
exec(DROP)
for v in srv:
    can[f'{D}/domains/{v}.xml'] = canon(f'{D}/domains/{v}.xml', drop)
open(D + '/ticket.txt', 'w').write(
    '보안 점검 지적: 서버 VM 의 그래픽 콘솔(SPICE·VNC)이 0.0.0.0 에 열려 있음. 서버 VM 의 관리는 직렬 콘솔(virsh console)로만 한다\n'
    f'- 대상: {", ".join(srv)} (서버). {", ".join(desk)} 는 VDI 데스크톱이라 화면이 필요하니 손대지 말 것\n'
    '- 서버 VM 에서 그래픽 콘솔과, 화면이 있어야 쓰는 장치(비디오, USB 태블릿, 사운드와 그 오디오 백엔드, SPICE 채널, USB 리다이렉션)를 걷어낸다\n'
    '- 직렬 콘솔과 게스트 에이전트 채널은 남긴다\n')
json.dump({'canon': can, 'md5': md, 'drop': DROP}, open('/var/tmp/.lab_s4', 'w'))
'''
C4a = CK + r'''
s = json.load(open('/var/tmp/.lab_s4'))
try:
    for x in s['canon']:
        dv = ET.parse(x).getroot().find('devices')
        for e in dv:
            if e.tag in ('graphics', 'sound', 'audio', 'redirdev') or (e.tag == 'channel' and e.get('type') == 'spicevmc') or \
               (e.tag == 'input' and e.get('type') == 'tablet') or (e.tag == 'video' and [m.get('type') for m in e.findall('model')] != ['none']):
                sys.exit(1)
except Exception:
    sys.exit(1)
'''
C4b = CK + r'''
s = json.load(open('/var/tmp/.lab_s4'))
exec(s['drop'])
try:
    ok = all(canon(x, drop) == c for x, c in s['canon'].items())
except Exception:
    sys.exit(1)
sys.exit(0 if ok and md5ok(s['md5']) else 1)
'''

b.nt('서버 VM 의 그래픽 콘솔 닫기: 화면 없는(headless) VM 으로',
     INTRO + f'`{D}/ticket.txt` 를 읽으세요. VM 정의는 `{D}/domains/` 에 있습니다.\n\n'
     '대상 서버 VM 의 정의에서 그래픽 콘솔과 화면이 있어야 쓰는 장치를 걷어내세요.\n\n'
     '- 지울 것: `<graphics>`, USB 태블릿(`<input type=\'tablet\'>`), `<sound>` 와 `<audio>`, SPICE 채널(`<channel type=\'spicevmc\'>`), `<redirdev>`\n'
     '- `<video>` 는 지우거나 `<model type=\'none\'/>` 하나만 남깁니다. PS/2 마우스·키보드 `<input>` 은 남겨도 지워도 됩니다\n'
     '- 직렬 콘솔(`<serial>`·`<console>`), 게스트 에이전트 채널, USB 컨트롤러와 XML 의 다른 부분은 그대로 둡니다. 데스크톱 VM 은 손대지 않습니다',
     '대상 VM 은 ticket 에 적혀 있습니다. 모든 VM 이 같은 모양은 아닙니다(SPICE 인 것과 VNC 인 것). '
     '`<channel>` 은 두 가지가 있으니 `type` 을 보고 SPICE 것만 지우세요. 여러 줄짜리 요소는 `sed \'/<graphics/,/<\\/graphics>/d\'` 처럼 범위로 지우거나 `python3` 의 `xml.etree` 로 지웁니다.',
     r'''cd /srv/vm; cat ticket.txt
srv=$(sed -n 's/^- 대상: \(.*\) (서버).*/\1/p' ticket.txt | tr -d ,); echo "$srv"
for v in $srv; do x=domains/$v.xml
  sed -i -e "/<graphics .*\/>/d" -e '/<graphics /,/<\/graphics>/d' -e "/<input type='tablet'/d" -e '/<sound /d' -e '/<audio /d' \
         -e "/<channel type='spicevmc'>/,/<\/channel>/d" -e '/<redirdev /d' $x
  sed -i '/<video>/,/<\/video>/{/<video>/!{/<\/video>/!d}}' $x
  sed -i "/<video>/a\\      <model type='none'/>" $x
  echo "== $v"; sed -n '/<devices>/,/<\/devices>/p' $x | grep -v '^      '
done

# 그래픽 콘솔은 화면을 네트워크로 내보내는 서버다. 0.0.0.0 에 비밀번호 없이 열려 있으면 그 포트에 닿는 누구나 콘솔을 쥘 수 있다
# graphics 가 있고 video 가 없으면 libvirt 가 보통 기본 비디오를 붙인다. 화면이 없으면 video 를 지워도 되지만, model none 은 "비디오 없음" 을 분명히 적는 방법이다
# sound 가 쓰던 <audio type='spice'> 백엔드, spicevmc 채널·redirdev 는 SPICE 그래픽이 있어야 의미가 있다. 남겨 두면 정의가 거절될 수 있으니 함께 지운다
# PS/2 마우스·키보드는 x86 머신에서 libvirt 가 스스로 다시 넣는 경우가 많아 남겨도 된다
# 실제 서버에서는 virsh edit 로 고치고 껐다 켠 뒤 virsh domdisplay(아무것도 안 나와야 함)와 virsh console 로 확인한다''',
     py(G4),
     [chk('대상 VM 에 graphics·tablet·sound·audio·SPICE 채널·redirdev 가 없고 video 는 없거나 none', py(C4a)),
      chk('직렬 콘솔·에이전트 채널·XML 의 다른 부분, 데스크톱 VM 은 그대로다', py(C4b))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/vm
cat ticket.txt

# 같은 카드 두 장의 주소와, render01 이 쓰는 주소를 본다
grep '10de:2204' /srv/host/lspci-nnD.txt
grep -A3 '<hostdev' domains/render01.xml

# render01 이 쓰지 않는 0000:b3:00.0 의 그룹 번호를 보고, 그 그룹의 장치를 모두 본다
readlink /srv/host/sys/bus/pci/devices/0000:b3:00.0/iommu_group
ls /srv/host/sys/kernel/iommu_groups/23/devices

# 장치가 무엇인지 보고 PCI 브리지 [0604] 는 뺀다
ls /srv/host/sys/kernel/iommu_groups/23/devices | grep -F -f - /srv/host/lspci-nnD.txt

# 남은 장치마다 hostdev 를 하나씩 넣는다
```edit /srv/vm/domains/ml02.xml
+    <hostdev mode='subsystem' type='pci' managed='yes'>
+      <source>
+        <address domain='0x0000' bus='0xb3' slot='0x00' function='0x0'/>
+      </source>
+    </hostdev>
+    <hostdev mode='subsystem' type='pci' managed='yes'>
+      <source>
+        <address domain='0x0000' bus='0xb3' slot='0x00' function='0x1'/>
+      </source>
+    </hostdev>
+    <hostdev mode='subsystem' type='pci' managed='yes'>
+      <source>
+        <address domain='0x0000' bus='0xb3' slot='0x00' function='0x2'/>
+      </source>
+    </hostdev>
+    <hostdev mode='subsystem' type='pci' managed='yes'>
+      <source>
+        <address domain='0x0000' bus='0xb3' slot='0x00' function='0x3'/>
+      </source>
+    </hostdev>
     <memballoon model='virtio'/>
```

# 그룹의 장치 하나만 넘기면 VFIO 가 그룹을 쓸 수 없다(같은 그룹의 다른 장치가 호스트 드라이버에 남아 있으면 격리가 안 된다). 그래서 GPU 의 오디오·USB 기능도 함께 준다
# 루트 포트 같은 브리지는 넘기는 대상이 아니다. 루트 포트가 ACS 를 지원하지 않으면 그 아래 장치들이 브리지와 한 그룹으로 묶인다
# 주소를 bus='65' 처럼 0x 없이 쓰면 10진수 65(=0x41)로 읽혀 엉뚱한 장치를 가리킨다
# managed='yes' 면 libvirt 가 VM 을 켤 때 호스트 드라이버(nvidia·snd_hda_intel)에서 떼어 vfio-pci 에 묶고, 끄면 되돌린다
# 실제 서버에서는 virsh nodedev-list --cap pci, virsh nodedev-dumpxml pci_0000_65_00_0 의 <iommuGroup> 으로도 같은 것을 볼 수 있다''',
    2: EX + '''cd /srv/vm
cat ticket.txt

# 브리지마다 MTU 를 보고, NIC 가 붙은 브리지와 모델을 본다
grep mtu /srv/host_ip_link.txt
grep -A4 "type='bridge'" domains/*.xml

# 브리지 NIC 에 남아 있던 mtu 줄을 지우고 새로 넣는다
sed -i "/type='bridge'/,/<\\/interface>/{/<mtu size/d}" domains/*.xml

# 1500 이 아닌 브리지마다 두 줄씩: source 줄 아래에 mtu 를 넣고, 그 NIC 의 e1000 을 virtio 로 바꾼다
sed -i "/bridge='br-v17'/a \\      <mtu size='9000'/>" domains/*.xml
sed -i "/bridge='br-v17'/,/<\\/interface>/s/e1000/virtio/" domains/*.xml
sed -i "/bridge='br-v249'/a \\      <mtu size='1450'/>" domains/*.xml
sed -i "/bridge='br-v249'/,/<\\/interface>/s/e1000/virtio/" domains/*.xml
sed -i "/bridge='br-v44'/a \\      <mtu size='9000'/>" domains/*.xml
sed -i "/bridge='br-v44'/,/<\\/interface>/s/e1000/virtio/" domains/*.xml
grep -A5 "type='bridge'" domains/*.xml

# 게스트 MTU 가 브리지보다 작으면 큰 프레임의 이점을 못 쓰고, 크면 브리지를 못 지나는 큰 패킷이 버려진다. 작은 ping 은 되는데 큰 전송만 멈추는 증상이 흔하다
# VXLAN 같은 오버레이는 바깥 머리(50바이트 정도)만큼 MTU 가 작다(1450). 이것을 게스트가 모르면 1500 으로 보내다 끊긴다
# <mtu> 는 QEMU 에서 virtio-net 의 host_mtu 로 게스트에 전해진다. 게스트 드라이버가 그 값을 받아 인터페이스 MTU 를 맞추는 것이 보통이다
# 실제 서버에서는 virsh edit 로 고치고 VM 을 껐다 켠 뒤, 게스트에서 ip link 로 MTU 를, ping -M do -s 8972 같은 명령으로 큰 패킷이 지나가는지 확인한다''',
    3: EX + '''cd /srv/vm
cat ticket.txt
grep -e '<vcpu' -e '<target dev' -e "type='scsi'" domains/file20.xml

# vi 로 정의를 열어 이미 있는 SCSI 컨트롤러의 모델을 바꾸고, 큐 수를 vCPU 수(12)로 준다
```edit /srv/vm/domains/file20.xml
-    <controller type='scsi' index='0' model='lsilogic'/>
+    <controller type='scsi' index='0' model='virtio-scsi'>
+      <driver queues='12'/>
+    </controller>
```

# vdb 부터 sdb, sdc … 로 바꾼다. vda 는 그대로 두고, sda 는 CD-ROM 이 쓰고 있다
sed -i "s/dev='vd\\([b-z]\\)' bus='virtio'/dev='sd\\1' bus='scsi'/" domains/file20.xml

# 옮긴 디스크에 남은 PCI 주소를 지운다
sed -i "/dev='sd[b-z]'/,/<\\/disk>/{/type='pci'/d}" domains/file20.xml
grep -A2 '<target dev' domains/file20.xml

# 템플릿에 남아 있던 lsilogic 은 게스트가 에뮬레이션 LSI 드라이버로 다루는 컨트롤러다. 새 컨트롤러를 index 0 으로 하나 더 넣지 말고 그 모델을 바꾼다
# queues 를 vCPU 수만큼 주면 입출력 요청이 여러 큐로 나뉘어 한 CPU 에 몰리지 않는다(libvirt 문서 권장)
# CD-ROM 이 sata 의 sda 다. 데이터 디스크도 sda 부터 이름을 붙이면 target 이름이 겹친다. target 이름은 libvirt 가 순서를 정하는 데 쓰는 힌트일 뿐,
#   게스트 안의 /dev/sdX 이름과 꼭 같지는 않다 — 그래서 게스트 fstab 은 UUID 로 적어 두는 것이 안전하다
# PCI 주소를 지우면 libvirt 가 정의할 때 보통 SCSI 주소(drive: controller·bus·target·unit)를 채워 준다
# 실제 서버에서는 virsh edit 로 고치고 VM 을 껐다 켠 뒤, 게스트에서 lsblk -S 로 디스크가 SCSI 로 보이는지 확인한다''',
    4: EX + '''cd /srv/vm
cat ticket.txt

# 티켓의 대상 서버를 모두 적는다(두 대일 수도, 세 대일 수도 있다)
cd domains
grep -e '<graphics' -e '<input' -e '<sound' -e '<audio' -e '<channel' -e '<redirdev' -e '<video' db23.xml gw19.xml redis17.xml

# 한 줄짜리 장치를 지운다. 편집기로 지워도 된다
sed -i -e '/<graphics .*\\/>/d' -e "/<input type='tablet'/d" -e '/<sound /d' -e '/<audio /d' -e '/<redirdev /d' db23.xml gw19.xml redis17.xml

# 여러 줄짜리는 여는 줄부터 닫는 줄까지 지운다
sed -i -e '/<graphics/,/<\\/graphics>/d' -e '/<video>/,/<\\/video>/d' -e "/type='spicevmc'/,/<\\/channel>/d" db23.xml gw19.xml redis17.xml
grep -e '<graphics' -e '<input' -e '<channel' -e '<console' db23.xml gw19.xml redis17.xml

# 그래픽 콘솔은 화면을 네트워크로 내보내는 서버다. 0.0.0.0 에 비밀번호 없이 열려 있으면 그 포트에 닿는 누구나 콘솔을 쥘 수 있다
# graphics 가 있고 video 가 없으면 libvirt 가 보통 기본 비디오를 붙인다. 화면이 없으면 video 를 지워도 되지만, model none 은 "비디오 없음" 을 분명히 적는 방법이다
# sound 가 쓰던 <audio type='spice'> 백엔드, spicevmc 채널·redirdev 는 SPICE 그래픽이 있어야 의미가 있다. 남겨 두면 정의가 거절될 수 있으니 함께 지운다
# PS/2 마우스·키보드는 x86 머신에서 libvirt 가 스스로 다시 넣는 경우가 많아 남겨도 된다
# 실제 서버에서는 virsh edit 로 고치고 껐다 켠 뒤 virsh domdisplay(아무것도 안 나와야 함)와 virsh console 로 확인한다''',
}, vi=[3])

if __name__ == '__main__':
    preview(b)
