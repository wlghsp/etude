import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1251: 가상화 단원 48(가상화 기초) 실습 — 1144 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘". 단원 48 은 가상화에서 실습 비율이 낮다(약 26.6%).
# 주제: 게스트 디스크 안을 읽어(fdisk·dd·debugfs) 도메인 XML 에 아직 안 다룬 요소를 맞춘다.
#   1) P2V 로 dd 떠 온 4Kn 데이터 디스크: 512 기준으로는 파티션이 안 보임 → 그 디스크에만 <blockio logical_block_size='4096'>
#      (ext4 의 Block size 4096 은 섹터 크기가 아니라는 함정 포함)
#   2) SMBIOS 일련번호에 묶인 라이선스: 게스트 설정이 가리키는 라이선스 파일을 읽어 <sysinfo type='smbios'> + <os><smbios mode='sysinfo'/>
#   3) 직접 커널 부팅(<os><kernel>·<initrd>): 게스트가 커널을 올린 뒤 호스트 쪽 커널이 낡음 → 게스트의 /boot/vmlinuz 링크가 가리키는
#      커널·initrd 를 debugfs dump 로 꺼내 바꾸기(debugfs 는 심볼릭 링크를 따라가지 않아 링크를 dump 하면 빈 파일)
#   4) 게스트가 워치독을 쓰는 VM(sbd 의 SBD_WATCHDOG_DEV, systemd RuntimeWatchdogSec≠0)에만 <watchdog model='i6300esb' action='reset'/>,
#      있던 워치독의 action none·pause 고치기
# 비교한 세트: 단원 48 의 실습 600·602(오버커밋·balloon)·603(cloud-init)·610·614·1014(vcpupin·NUMA·hugepages·currentMemory)·1018·1108·1132·1138·1144,
#   퀴즈 380·381·394·395·406·407·416·417·599·606, 단원 72 의 1009(driver cache·io·discard·bandwidth)·1010·1032·1033·1034(겹친 MAC·UUID)·1036·1039(씬 합계)·
#   1043·1046·1047·583·584·601·604·605·609·611·612(멀티큐)·613(PCI 패스스루)·624, 스토리지 1133(4Kn 으로 GPT 다시 쓰기 — 여기서는 디스크는 그대로 두고
#   VM 이 4K 섹터로 보이게 한다). 겹침 grep(new_sets·migrations·02 스냅숏, 2026-12-15): logical_block·<blockio·smbios·sysinfo·product_uuid·dmidecode·
#   <kernel>·<initrd>·<cmdline>·직접 커널·i6300esb·RuntimeWatchdog·SBD_·<watchdog — 모두 없음. watchdog 은 812 의 로그 한 줄에만, 4Kn·sector-size 는
#   스토리지 1017·1026·1133 에만 나온다.
# 샌드박스 linux(etude-linux, lt-a 에서 확인): 마운트·루프 장치·virsh·libvirt·xmllint 없음. fdisk·sfdisk(util-linux 2.37.2)·debugfs·dumpe2fs·mkfs.ext4
#   (e2fsprogs 1.46.5)·python3 있음. sfdisk 2.37 은 4096 섹터 GPT 를 못 쓰고 fdisk -b 4096 은 쓴다. 4096 섹터 GPT 를 512 기준(sfdisk -d, fdisk -l)으로
#   읽으면 보호 MBR(ee) 하나만 보이고, GPT 머리 'EFI PART' 는 바이트 4096 에 있다(확인함). debugfs 의 dump·cat 은 심볼릭 링크를 따라가지 않고
#   빈 결과를 내며, stat 의 'Fast link dest' 로 대상을 본다(확인함). libvirt 가 없으니 XML 은 python3(xml.etree)로 채점하고, libvirt·QEMU·게스트의
#   동작은 문서 기준이라 글에서 단정하지 않는다. docker exec 의 umask 가 0 이라 setup 에서 022 로 맞춘다.
# 기대값은 /var/tmp/.lab_* (위협 모델 안). 생성·채점 파이썬은 base64 로 감싸 python3 - 로 돌린다.

D = '/srv/vm'


def py(src):
    return f"echo {base64.b64encode(src.encode()).decode()} | base64 -d | python3 -"


PRE = r'''import os, json, random, shutil, subprocess, glob, hashlib, uuid, tempfile, re
import xml.etree.ElementTree as ET
os.umask(0o022)
D = '/srv/vm'
shutil.rmtree(D, ignore_errors=True)
for f in glob.glob('/var/tmp/.lab_*'):
    os.remove(f)
os.makedirs(D + '/images'); os.makedirs(D + '/domains')
def sh(*a, inp=None):
    return subprocess.run(a, check=True, input=inp, capture_output=True, text=True).stdout
def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()
BIOS = '21686148-6449-6E6F-744E-656564454649'
def tree_dir(tree):
    # {경로: 문자열 | bytes | None(디렉터리) | ('->', 링크 대상)}
    src = tempfile.mkdtemp()
    for rel, body in sorted(tree.items()):
        full = src + rel
        if body is None:
            os.makedirs(full, exist_ok=True); continue
        os.makedirs(os.path.dirname(full), exist_ok=True)
        if isinstance(body, tuple):
            os.symlink(body[1], full)
        elif isinstance(body, bytes):
            open(full, 'wb').write(body)
        else:
            open(full, 'w').write(body)
    return src
def mkfs(path, tree, off=0, kib=None):
    src = tree_dir(tree)
    a = ['mkfs.ext4', '-q', '-b', '4096', '-d', src] + (['-E', f'offset={off}'] if off else []) + [path] + ([f'{kib}k'] if kib else [])
    sh(*a); shutil.rmtree(src)
def disk512(path, tree, mib=32):
    # GPT(512 섹터): 1 MiB BIOS 부팅 + 나머지 리눅스 -> 루트 파티션 바이트 위치
    open(path, 'wb').truncate(mib << 20)
    sh('sfdisk', '-q', path, inp=f'label: gpt\nsize=1MiB, type={BIOS}\ntype=L\n')
    p = json.loads(sh('sfdisk', '-J', path))['partitiontable']['partitions'][1]
    if tree is not None:
        mkfs(path, tree, p['start'] * 512, p['size'] // 2)
    return p['start'] * 512
def disk4k(path, tree, mib=32):
    # GPT(4096 섹터, 4Kn 물리 디스크를 dd 로 뜬 것과 같은 모양): 리눅스 파티션 하나
    open(path, 'wb').truncate(mib << 20)
    subprocess.run(['fdisk', '-b', '4096', path], input='g\nn\n1\n\n\nw\n', capture_output=True, text=True)
    out = sh('fdisk', '-l', '-b', '4096', path)
    m = re.search(r'^' + re.escape(path) + r'1\s+(\d+)\s+(\d+)\s+(\d+)', out, re.M)
    st, n = int(m.group(1)), int(m.group(3))
    mkfs(path, tree, st * 4096, n * 4)
    return st * 4096
def osrel(ver):
    return f'NAME="Ubuntu"\nVERSION_ID="{ver}"\nPRETTY_NAME="Ubuntu {ver} LTS"\nID=ubuntu\n'
def rootfs(host, ver='22.04', extra=None):
    t = {'/etc/hostname': host + '\n', '/etc/os-release': osrel(ver), '/etc/machine-id': uuid.uuid4().hex + '\n',
         '/home': None, '/var/log': None, '/tmp': None}
    t.update(extra or {})
    return t
def mac():
    return '52:54:00:%02x:%02x:%02x' % tuple(random.randrange(256) for _ in range(3))
def dom(name, disks, os_extra=(), extra='', boot=True):
    # disks: [{'path', 'tgt'}] (모두 virtio raw)
    out = ["<domain type='kvm'>", f"  <name>{name}</name>", f"  <uuid>{uuid.uuid4()}</uuid>",
           f"  <memory unit='KiB'>{random.choice([2048, 4096, 8192]) * 1024}</memory>", f"  <vcpu placement='static'>{random.choice([2, 4])}</vcpu>",
           "  <os>", "    <type arch='x86_64' machine='pc-q35-6.2'>hvm</type>"] + list(os_extra) + (["    <boot dev='hd'/>"] if boot else []) + ["  </os>",
           "  <features>", "    <acpi/>", "    <apic/>", "  </features>", "  <clock offset='utc'/>",
           "  <on_poweroff>destroy</on_poweroff>", "  <on_reboot>restart</on_reboot>", "  <on_crash>destroy</on_crash>",
           "  <devices>", "    <emulator>/usr/bin/qemu-system-x86_64</emulator>"]
    for d in disks:
        out += ["    <disk type='file' device='disk'>", "      <driver name='qemu' type='raw'/>", f"      <source file='{d['path']}'/>",
                f"      <target dev='{d['tgt']}' bus='virtio'/>", "    </disk>"]
    out += ["    <interface type='network'>", f"      <mac address='{mac()}'/>", "      <source network='default'/>",
            "      <model type='virtio'/>", "    </interface>",
            "    <serial type='pty'>", "      <target port='0'/>", "    </serial>", "    <console type='pty'/>"]
    out += [extra] if extra else []
    out += ["  </devices>", "</domain>", ""]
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
CK = r'''import json, sys, os, hashlib, xml.etree.ElementTree as ET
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
def md5ok(m):
    return all(md5f(p) == h for p, h in m.items())
'''

b = SetBuilder(1251, 'VM 정의를 게스트 디스크에 맞추기: 4Kn 디스크의 섹터 크기, 라이선스가 묶인 SMBIOS 일련번호, 직접 커널 부팅의 커널 바꾸기, 워치독',
               '꺼진 VM 의 디스크 안을 fdisk·dd·debugfs 로 읽어 게스트 쪽 사실을 확인하고, 그에 맞게 도메인 XML 의 blockio(논리 섹터 크기), '
               'sysinfo(SMBIOS 일련번호), os 의 kernel·initrd(직접 커널 부팅), watchdog 장치를 고칩니다. 샌드박스에는 libvirt 가 없어 정의 파일을 직접 고칩니다.',
               'linux', '가상화', 48, 0, '🧩',
               [{"title": "libvirt: Domain XML — Hard drives (blockio)", "url": "https://libvirt.org/formatdomain.html#hard-drives-floppy-disks-cdroms"},
                {"title": "libvirt: Domain XML — SMBIOS System Information", "url": "https://libvirt.org/formatdomain.html#smbios-system-information"},
                {"title": "libvirt: Domain XML — Direct kernel boot", "url": "https://libvirt.org/formatdomain.html#direct-kernel-boot"},
                {"title": "libvirt: Domain XML — Watchdog devices", "url": "https://libvirt.org/formatdomain.html#watchdog-devices"},
                {"title": "debugfs(8)", "url": "https://man7.org/linux/man-pages/man8/debugfs.8.html"},
                {"title": "fdisk(8): -b sector-size", "url": "https://man7.org/linux/man-pages/man8/fdisk.8.html"}], 1251)
b.use_case = 'P2V 로 옮긴 디스크의 파티션이 안 보이거나, VM 을 다시 정의했더니 라이선스가 풀리거나, 커널을 올린 뒤 모듈이 안 맞거나, 멈춘 노드가 재시작되지 않을 때 XML 을 게스트에 맞춰 고칠 수 있어요.'

# ---------------------------------------------------------------- 1 4Kn 디스크에 blockio
G1 = PRE + r'''
vms = ['fs%02d' % random.randrange(1, 40), 'bk%02d' % random.randrange(40, 80)]
kinds = ['4k', '4k', '512', '512', 'whole']
random.shuffle(kinds)
split = [kinds[:3], kinds[3:]]
want, md, can = [], {}, {}
for vm, ks in zip(vms, split):
    osd = f'{D}/images/{vm}-os.img'
    disk512(osd, rootfs(vm))
    disks = [{'path': osd, 'tgt': 'vda'}]
    for i, k in enumerate(ks):
        p = f'{D}/images/{vm}-data{i + 1}.img'
        tree = {'/share/README': f'{vm} data{i + 1}\n', '/share/projects': None}
        if k == '4k':
            disk4k(p, tree); want.append(p)
        elif k == '512':
            disk512(p, tree)
        else:
            open(p, 'wb').truncate(32 << 20); mkfs(p, tree)
        disks.append({'path': p, 'tgt': 'vd' + 'bcd'[i]})
        md[p] = md5(p)
    md[osd] = md5(osd)
    x = f'{D}/domains/{vm}.xml'
    open(x, 'w').write(dom(vm, disks))
open(D + '/ticket.txt', 'w').write(
    '옛 파일 서버 두 대를 P2V 로 옮김: 물리 디스크를 dd 로 통째로 떠서 데이터 디스크로 붙였다. OS 디스크는 새로 설치한 것\n'
    '몇몇 데이터 디스크에서 게스트가 파티션을 하나도 못 찾는다(보호 MBR 만 보인다고 함). 옛 서버 디스크 일부는 4Kn(논리 섹터 4096바이트)이었다는데 어느 것인지 기록 없음\n'
    '디스크 이미지는 그대로 두고 VM 정의로 해결할 것. 지금 잘 보이는 디스크는 건드리지 말 것\n')
def mk_drop(paths):
    def drop(r):
        for d in r.iter('disk'):
            if d.find('source').get('file') in paths:
                for e in d.findall('blockio'):
                    d.remove(e)
    return drop
for x in glob.glob(D + '/domains/*.xml'):
    can[x] = canon(x, mk_drop(want))
json.dump({'want': want, 'md5': md, 'canon': can}, open('/var/tmp/.lab_s1', 'w'))
'''
C1a = CK + r'''
s = json.load(open('/var/tmp/.lab_s1'))
try:
    seen = {}
    for x in s['canon']:
        for d in ET.parse(x).getroot().iter('disk'):
            seen[d.find('source').get('file')] = d.findall('blockio')
except Exception:
    sys.exit(1)
for p in s['want']:
    bl = seen.get(p) or []
    if len(bl) != 1 or bl[0].get('logical_block_size') != '4096' or bl[0].get('physical_block_size') not in (None, '4096'):
        sys.exit(1)
'''
C1b = CK + r'''
s = json.load(open('/var/tmp/.lab_s1'))
w = set(s['want'])
def drop(r):
    for d in r.iter('disk'):
        if d.find('source').get('file') in w:
            for e in d.findall('blockio'):
                d.remove(e)
try:
    ok = all(canon(x, drop) == c for x, c in s['canon'].items())
except Exception:
    sys.exit(1)
sys.exit(0 if ok and md5ok(s['md5']) else 1)
'''

b.nt('P2V 로 떠 온 4Kn 디스크의 파티션이 안 보인다',
     f'`{D}/ticket.txt` 를 읽으세요. VM 정의는 `{D}/domains/`, 디스크는 `{D}/images/` 에 있습니다. GPT 는 위치를 모두 **섹터 번호**로 적기 때문에, '
     '논리 섹터가 4096바이트인 디스크(4Kn)에서 만든 파티션 표는 512바이트 섹터로 보이는 디스크에서 읽으면 제자리에 있지 않습니다. '
     'VM 이 디스크를 4096바이트 섹터로 보이게 하려면 그 `<disk>` 안에 `<blockio logical_block_size=\'4096\' physical_block_size=\'4096\'/>` 를 넣습니다.\n\n'
     '파티션 표가 **4096바이트 섹터 기준인 데이터 디스크에만** `<blockio>` 를 넣으세요.\n\n'
     '- 다른 디스크(OS 디스크, 512바이트 섹터 기준 디스크, 파티션 없이 통째로 ext4 인 디스크)에는 넣지 않습니다\n'
     '- XML 의 다른 부분과 디스크 이미지는 그대로 둡니다',
     'GPT 머리(헤더)는 LBA 1, 곧 두 번째 섹터에 있고 `EFI PART` 로 시작합니다. 512 섹터 디스크라면 바이트 512 에, 4Kn 디스크라면 바이트 4096 에 있습니다: '
     '`dd if=이미지 bs=4096 skip=1 count=1 2>/dev/null | head -c 8`. `fdisk -l -b 4096 이미지` 로 4096 섹터라고 치고 읽어 볼 수도 있습니다. '
     '`dumpe2fs` 의 `Block size: 4096` 은 파일시스템 블록 크기라 섹터 크기와 상관없습니다.',
     f"cd {D}; cat ticket.txt\n"
     "for v in images/*-data*.img; do\n"
     "  s512=$(dd if=$v bs=512 skip=1 count=1 2>/dev/null | head -c 8); s4k=$(dd if=$v bs=4096 skip=1 count=1 2>/dev/null | head -c 8)\n"
     "  echo \"$v 512:[$s512] 4096:[$s4k]\"\n"
     "  if [ \"$s4k\" = 'EFI PART' ]; then\n"
     "    fdisk -l -b 4096 $v | tail -2\n"
     "    f=$PWD/$v; x=$(grep -l \"<source file='$f'/>\" domains/*.xml)\n"
     "    sed -i \"\\\\|<source file='$f'/>|a\\\\      <blockio logical_block_size='4096' physical_block_size='4096'/>\" $x\n"
     "  fi\n"
     "done\n"
     "grep -B3 '<blockio' domains/*.xml\n\n"
     "# 512 기준으로 읽으면(sfdisk -d, fdisk -l) 4Kn GPT 디스크에는 디스크 전체를 덮는 보호 MBR(종류 ee) 하나만 보인다. 게스트 커널이 보는 것도 보통 이와 같다\n"
     "# 통째로 ext4 인 디스크는 파티션 표가 없어 섹터 크기와 상관없이 읽히므로 그대로 둔다. ext4 블록(4096)이 섹터 크기를 뜻하지는 않는다\n"
     "# 다른 방법은 파티션 표를 512 섹터 기준으로 다시 쓰는 것(스토리지 실습 1133)인데, 원본 디스크를 바꾸므로 P2V 직후에는 VM 쪽을 맞추는 편이 안전하다\n"
     "# 실제 서버에서는 virsh edit 로 넣고 VM 을 껐다 켠다. 게스트에서 cat /sys/block/vdb/queue/logical_block_size 로 4096 이 보이는지 확인한다",
     py(G1),
     [chk('4Kn 데이터 디스크마다 logical_block_size 4096 이 있다', py(C1a)),
      chk('다른 디스크에는 blockio 가 없고 XML 의 다른 부분과 이미지는 그대로다', py(C1b))])

# ---------------------------------------------------------------- 2 SMBIOS 일련번호
G2 = PRE + r'''
vm = 'mes%02d' % random.randrange(1, 40)
def ser():
    return 'MX%s-%04d' % (''.join(random.choice('ABCDEFGHJKLMNPQRSTUVWXYZ') for _ in range(3)), random.randrange(10000))
s_new, s_old = ser(), ser()
prod = random.choice(['MES-Line-Controller', 'MES-Cell-Server', 'MES-Edge-Node'])
y = random.choice([2025, 2026])
lic_new = f'/opt/mesd/lic/site-{y}.lic'
lic_old = f'/opt/mesd/lic/site-{y - 2}.lic'
def lic(s, p, exp):
    return (f'# mesd license (do not edit)\nlicensee=Plant {random.randrange(1, 9)}\nbind.system.product={p}\nbind.system.serial={s}\n'
            f'expires={exp}\nsignature={uuid.uuid4().hex}{uuid.uuid4().hex}\n')
tree = rootfs(vm, '22.04', {
    '/etc/mesd/mesd.conf': f'# mesd agent\nlisten = 0.0.0.0:7400\nlicense_file = {lic_new}\nlog_dir = /var/log/mesd\n',
    lic_new: lic(s_new, prod, f'{y + 2}-06-30'),
    lic_old: lic(s_old, 'MES-Line-Controller-Legacy', f'{y - 1}-06-30'),
    '/var/log/mesd/mesd.log': (f'2026-12-14T02:10:07Z mesd[812]: loading license {lic_new}\n'
                               "2026-12-14T02:10:07Z mesd[812]: license check failed: system serial 'Not Specified' does not match license\n"
                               '2026-12-14T02:10:07Z mesd[812]: running in demo mode (2 stations max)\n')})
img = f'{D}/images/{vm}.img'
disk512(img, tree)
x = f'{D}/domains/{vm}.xml'
open(x, 'w').write(dom(vm, [{'path': img, 'tgt': 'vda'}]))
open(D + '/ticket.txt', 'w').write(
    f'VM {vm}: 새 호스트로 옮기면서 XML 을 템플릿으로 다시 만들었더니 생산 관리 에이전트(mesd)가 데모 모드로 떨어짐. 공급사는 라이선스가 VM 의 SMBIOS(DMI) 값에 묶여 있다고 함\n'
    '예전 XML 은 남아 있지 않음. 게스트 디스크는 그대로 두고 VM 정의로 해결할 것\n')
def drop(r):
    for e in r.findall('sysinfo'):
        r.remove(e)
    o = r.find('os')
    for e in o.findall('smbios'):
        o.remove(e)
json.dump({'x': x, 'serial': s_new, 'product': prod, 'uuid': ET.parse(x).getroot().find('uuid').text,
           'md5': {img: md5(img)}, 'canon': canon(x, drop)}, open('/var/tmp/.lab_s2', 'w'))
'''
C2a = CK + r'''
s = json.load(open('/var/tmp/.lab_s2'))
try:
    r = ET.parse(s['x']).getroot()
    si = [e for e in r.findall('sysinfo') if e.get('type') == 'smbios']
    sm = r.find('os').findall('smbios')
except Exception:
    sys.exit(1)
if len(si) != 1 or len(sm) != 1 or sm[0].get('mode') != 'sysinfo':
    sys.exit(1)
sysm = si[0].findall('system')
if len(sysm) != 1:
    sys.exit(1)
ent = {}
for e in sysm[0].findall('entry'):
    ent.setdefault(e.get('name'), []).append((e.text or '').strip())
if ent.get('serial') != [s['serial']] or ent.get('product') != [s['product']]:
    sys.exit(1)
sys.exit(0 if ent.get('uuid') in (None, [s['uuid']]) else 1)
'''
C2b = CK + r'''
s = json.load(open('/var/tmp/.lab_s2'))
def drop(r):
    for e in r.findall('sysinfo'):
        r.remove(e)
    o = r.find('os')
    for e in o.findall('smbios'):
        o.remove(e)
try:
    ok = canon(s['x'], drop) == s['canon']
except Exception:
    sys.exit(1)
sys.exit(0 if ok and md5ok(s['md5']) else 1)
'''

b.nt('VM 을 다시 정의했더니 라이선스가 풀렸다',
     f'`{D}/ticket.txt` 를 읽으세요. VM 정의는 `{D}/domains/`, 디스크는 `{D}/images/` 에 있습니다(GPT 의 첫 파티션은 파일시스템 없는 BIOS 부팅용, 두 번째가 루트). '
     '게스트가 `dmidecode` 나 `/sys/class/dmi/id/` 로 읽는 SMBIOS 시스템 정보는 libvirt 의 `<sysinfo type=\'smbios\'>` 로 정해 줄 수 있고, '
     '`<os>` 안에 `<smbios mode=\'sysinfo\'/>` 가 있어야 그 값이 VM 에 쓰입니다.\n\n'
     '게스트의 에이전트가 **지금 쓰는** 라이선스 파일이 묶인 시스템 product 와 serial 이 VM 에 보이게 하세요.\n\n'
     '- `<sysinfo>` 의 `<system>` 안에 `<entry name=\'product\'>`, `<entry name=\'serial\'>` 을 넣습니다(다른 entry 는 넣지 않아도 됩니다)\n'
     '- XML 의 다른 부분(`<uuid>` 포함)과 게스트 디스크는 그대로 둡니다',
     '에이전트가 어느 라이선스 파일을 쓰는지는 게스트의 `/etc/mesd/mesd.conf` 에 있습니다. `/opt/mesd/lic/` 에는 지난 파일도 남아 있습니다. '
     '`sfdisk -d` 로 루트 파티션의 시작 섹터를 보고 `debugfs -R "cat 경로" "이미지?offset=바이트"` 로 읽습니다. '
     '`<sysinfo>` 는 `<domain>` 바로 아래에 둡니다. `mode=\'host\'` 는 호스트의 값을 복사하므로 여기 맞지 않습니다.',
     f"cd {D}; cat ticket.txt; x=$(ls domains/*.xml); v=$(ls images/*.img)\n"
     "o=$(($(sfdisk -d $v | sed -n 's/.*2 : start= *\\([0-9]*\\),.*/\\1/p') * 512)); R() { debugfs -R \"$1\" \"$v?offset=$o\" 2>/dev/null; }\n"
     "R 'cat /var/log/mesd/mesd.log'; R 'ls -l /opt/mesd/lic'\n"
     "lf=$(R 'cat /etc/mesd/mesd.conf' | sed -n 's/^license_file *= *//p'); echo \"license: $lf\"; R \"cat $lf\" | tee /tmp/lic.txt\n"
     "p=$(sed -n 's/^bind.system.product=//p' /tmp/lic.txt); s=$(sed -n 's/^bind.system.serial=//p' /tmp/lic.txt)\n"
     "sed -i \"s|^    <type arch=.*|&\\n    <smbios mode='sysinfo'/>|\" $x\n"
     "sed -i \"s|^  </os>|&\\n  <sysinfo type='smbios'>\\n    <system>\\n      <entry name='product'>$p</entry>\\n      <entry name='serial'>$s</entry>\\n    </system>\\n  </sysinfo>|\" $x\n"
     "sed -n '/<os>/,/<\\/sysinfo>/p' $x\n\n"
     "# 라이선스 파일이 둘이면 이름이 최신처럼 보이는 것보다 프로그램 설정이 가리키는 쪽을 본다. 지난 파일은 만료일도 지났다\n"
     "# libvirt 문서: sysinfo 의 system uuid 를 적으려면 domain 의 <uuid> 와 같아야 한다. SMBIOS 의 시스템 UUID 는 보통 domain <uuid> 가 그대로 쓰인다\n"
     "# 그래서 <uuid> 를 새로 만든 VM 에서도 UUID 에 묶인 라이선스가 풀릴 수 있다. VM 을 옮길 때는 virsh dumpxml 로 XML 을 통째로 가져가는 편이 안전하다\n"
     "# 실제 서버에서는 virsh edit 로 넣고 VM 을 껐다 켠 뒤, 게스트에서 sudo dmidecode -s system-serial-number 로 확인한다",
     py(G2),
     [chk('sysinfo 의 product·serial 이 지금 쓰는 라이선스와 같고 smbios mode 가 sysinfo 다', py(C2a)),
      chk('XML 의 다른 부분과 게스트 디스크는 그대로다', py(C2b))])

# ---------------------------------------------------------------- 3 직접 커널 부팅
G3 = PRE + r'''
vm = 'edge%02d' % random.randrange(1, 40)
a, bb, c = sorted(random.sample(range(60, 130), 3))
K = lambda n: f'5.15.0-{n}-generic'
def blob(kind, n):
    head = (f'Linux version {K(n)} (buildd@lcy02-amd64) #{n}-Ubuntu SMP\n' if kind == 'k' else f'initramfs for {K(n)}\n').encode()
    return head + os.urandom(48 * 1024)
files = {n: (blob('k', n), blob('i', n)) for n in (a, bb, c)}
tree = rootfs(vm, '22.04', {
    f'/boot/vmlinuz-{K(bb)}': files[bb][0], f'/boot/initrd.img-{K(bb)}': files[bb][1],
    f'/boot/vmlinuz-{K(c)}': files[c][0], f'/boot/initrd.img-{K(c)}': files[c][1],
    '/boot/vmlinuz': ('->', f'vmlinuz-{K(c)}'), '/boot/initrd.img': ('->', f'initrd.img-{K(c)}'),
    '/boot/vmlinuz.old': ('->', f'vmlinuz-{K(bb)}'), '/boot/initrd.img.old': ('->', f'initrd.img-{K(bb)}'),
    f'/lib/modules/{K(bb)}/modules.dep': 'kernel/drivers/net/virtio_net.ko: kernel/drivers/net/net_failover.ko\n',
    f'/lib/modules/{K(c)}/modules.dep': 'kernel/drivers/net/virtio_net.ko: kernel/drivers/net/net_failover.ko\n',
    '/var/log/apt/history.log': (f'Start-Date: 2026-12-12  03:10:41\nCommandline: apt-get -y full-upgrade\n'
                                 f'Install: linux-image-{K(c)}:amd64 (5.15.0-{c}.{c + 3}, automatic)\nEnd-Date: 2026-12-12  03:12:05\n\n'
                                 f'Start-Date: 2026-12-12  03:12:20\nCommandline: apt-get -y autoremove\n'
                                 f'Remove: linux-image-{K(a)}:amd64 (5.15.0-{a}.{a + 3}), linux-modules-{K(a)}:amd64 (5.15.0-{a}.{a + 3})\nEnd-Date: 2026-12-12  03:12:31\n')})
img = f'{D}/images/{vm}.img'
open(img, 'wb').truncate(48 << 20); mkfs(img, tree)
bd = f'{D}/boot/{vm}'
os.makedirs(bd)
open(f'{bd}/vmlinuz-{K(a)}', 'wb').write(files[a][0]); open(f'{bd}/initrd.img-{K(a)}', 'wb').write(files[a][1])
osx = [f'    <kernel>{bd}/vmlinuz-{K(a)}</kernel>', f'    <initrd>{bd}/initrd.img-{K(a)}</initrd>',
       '    <cmdline>root=/dev/vda ro console=ttyS0,115200n8 net.ifnames=0</cmdline>']
x = f'{D}/domains/{vm}.xml'
open(x, 'w').write(dom(vm, [{'path': img, 'tgt': 'vda'}], osx, boot=False))
open(D + '/ticket.txt', 'w').write(
    f'VM {vm}: 게스트 안에서 커널 업데이트와 autoremove 를 한 뒤 다시 켰더니 네트워크가 안 올라온다. 콘솔에서 uname -r 은 {K(a)}\n'
    '이 VM 은 디스크에 부트로더가 없고 호스트에 둔 커널로 바로 부팅한다(직접 커널 부팅)\n'
    '게스트가 기본으로 쓰도록 되어 있는 커널로 부팅하게 할 것. 게스트 디스크와 부팅 옵션(cmdline)은 그대로\n')
def drop(r):
    o = r.find('os')
    for t in ('kernel', 'initrd'):
        for e in o.findall(t):
            e.text = ''
json.dump({'x': x, 'bd': bd, 'k': hashlib.md5(files[c][0]).hexdigest(), 'i': hashlib.md5(files[c][1]).hexdigest(),
           'md5': {img: md5(img)}, 'canon': canon(x, drop)}, open('/var/tmp/.lab_s3', 'w'))
'''
C3a = CK + r'''
s = json.load(open('/var/tmp/.lab_s3'))
try:
    o = ET.parse(s['x']).getroot().find('os')
    ks, rs = o.findall('kernel'), o.findall('initrd')
except Exception:
    sys.exit(1)
if len(ks) != 1 or len(rs) != 1:
    sys.exit(1)
kp, ip = (ks[0].text or '').strip(), (rs[0].text or '').strip()
if not (kp.startswith(s['bd'] + '/') and ip.startswith(s['bd'] + '/')):
    sys.exit(1)
sys.exit(0 if md5f(kp) == s['k'] and md5f(ip) == s['i'] else 1)
'''
C3b = CK + r'''
s = json.load(open('/var/tmp/.lab_s3'))
def drop(r):
    o = r.find('os')
    for t in ('kernel', 'initrd'):
        for e in o.findall(t):
            e.text = ''
try:
    ok = canon(s['x'], drop) == s['canon']
except Exception:
    sys.exit(1)
sys.exit(0 if ok and md5ok(s['md5']) else 1)
'''

b.nt('직접 커널 부팅 VM 의 커널을 게스트에 맞추기',
     f'`{D}/ticket.txt` 를 읽으세요. VM 정의는 `{D}/domains/`, 디스크는 `{D}/images/`(파티션 없이 통째로 ext4), 호스트에 둔 커널은 `{D}/boot/<VM>/` 에 있습니다. '
     '`<os>` 안의 `<kernel>`·`<initrd>` 는 호스트의 파일을 가리키며, 게스트 안의 `/boot` 는 부팅에 쓰이지 않습니다. 그래서 게스트가 커널을 올려도 VM 은 옛 커널로 뜨고, '
     '그 커널의 모듈(`/lib/modules/<버전>`)이 게스트에서 지워졌다면 모듈로 된 드라이버가 올라오지 않습니다.\n\n'
     f'게스트의 **기본 커널**(게스트 `/boot/vmlinuz` 링크가 가리키는 것)과 그 initrd 를 디스크에서 꺼내 `{D}/boot/<VM>/` 에 두고, '
     '`<kernel>`·`<initrd>` 가 그 파일을 가리키게 하세요.\n\n'
     '- `<cmdline>` 과 XML 의 다른 부분, 게스트 디스크는 그대로 둡니다. 옛 커널 파일은 지우지 않아도 됩니다',
     '`debugfs -R "ls -l /boot" 이미지` 로 파일을 보고, 링크가 가리키는 대상은 `debugfs -R "stat /boot/vmlinuz" 이미지` 의 `Fast link dest` 로 봅니다. '
     'debugfs 는 심볼릭 링크를 따라가지 않아서 링크 이름을 그대로 `dump` 하면 빈 파일이 나오니, 대상 파일 이름으로 '
     '`debugfs -R "dump /boot/파일 호스트경로" 이미지` 합니다. 꺼낸 뒤 `head -c 60` 으로 버전 줄을 확인해 보세요.',
     f"cd {D}; cat ticket.txt; x=$(ls domains/*.xml); v=$(ls images/*.img); bd=$PWD/boot/$(basename $x .xml)\n"
     "grep -A6 '<os>' $x; debugfs -R 'ls -l /boot' $v 2>/dev/null; debugfs -R 'ls /lib/modules' $v 2>/dev/null\n"
     "k=$(debugfs -R 'stat /boot/vmlinuz' $v 2>/dev/null | sed -n 's/.*Fast link dest: \"\\(.*\\)\"/\\1/p')\n"
     "i=$(debugfs -R 'stat /boot/initrd.img' $v 2>/dev/null | sed -n 's/.*Fast link dest: \"\\(.*\\)\"/\\1/p'); echo \"default: $k $i\"\n"
     "debugfs -R \"dump /boot/$k $bd/$k\" $v; debugfs -R \"dump /boot/$i $bd/$i\" $v; chmod 644 $bd/*\n"
     "head -c 60 $bd/$k; echo; ls -l $bd\n"
     "sed -i -e \"s|<kernel>.*</kernel>|<kernel>$bd/$k</kernel>|\" -e \"s|<initrd>.*</initrd>|<initrd>$bd/$i</initrd>|\" $x\n"
     "grep -A6 '<os>' $x\n\n"
     "# vmlinuz.old 는 바로 전 커널이고, XML 에 있던 커널은 autoremove 로 게스트의 모듈까지 지워진 더 옛 버전이다(/var/log/apt/history.log)\n"
     "# 커널과 initrd 는 같은 버전 짝으로 바꾼다. initrd 안의 모듈도 그 커널 버전용이다\n"
     "# 직접 커널 부팅 VM 은 게스트에서 커널을 올릴 때마다 호스트 쪽도 바꿔야 한다. 이 수고를 없애려면 디스크에 부트로더를 두고 <kernel> 을 빼는 방법도 있다\n"
     "# 실제 서버에서는 virt-copy-out(libguestfs)으로 꺼내기도 한다. 고친 뒤 VM 을 껐다 켜고 게스트에서 uname -r 로 확인한다",
     py(G3),
     [chk('kernel·initrd 가 게스트 기본 커널과 같은 파일을 가리킨다', py(C3a)),
      chk('cmdline·XML 의 다른 부분과 게스트 디스크는 그대로다', py(C3b))])

# ---------------------------------------------------------------- 4 워치독
G4 = PRE + r'''
kinds = ['sbd', 'sbd', 'systemd', 'off', 'none']
random.shuffle(kinds)
states = ['missing', 'none', 'pause']
random.shuffle(states)
names = random.sample(['pcs', 'ha', 'nfs', 'db', 'lb', 'web', 'app', 'mq'], 5)
users, md, can, si = [], {}, {}, iter(states)
for n0, k in zip(names, kinds):
    vm = '%s%02d' % (n0, random.randrange(1, 40))
    ex = {}
    if k == 'sbd':
        ex['/etc/default/sbd'] = ('# /etc/default/sbd\nSBD_DEVICE="/dev/disk/by-id/scsi-sbd-%s"\nSBD_PACEMAKER=yes\nSBD_STARTMODE=always\n'
                                  'SBD_DELAY_START=no\nSBD_WATCHDOG_DEV=/dev/watchdog\nSBD_WATCHDOG_TIMEOUT=5\n') % uuid.uuid4().hex[:8]
    elif k == 'systemd':
        ex['/etc/systemd/system.conf.d/10-watchdog.conf'] = '[Manager]\nRuntimeWatchdogSec=%ds\nRebootWatchdogSec=10min\n' % random.choice([20, 30, 60])
    elif k == 'off':
        ex['/etc/systemd/system.conf.d/10-watchdog.conf'] = ('# 워치독 시험 끝. 하이퍼바이저 쪽 장치가 없어 끔\n[Manager]\nRuntimeWatchdogSec=0\n'
                                                             '#RuntimeWatchdogSec=30s\n')
    img = f'{D}/images/{vm}.img'
    disk512(img, rootfs(vm, '22.04', ex))
    st = next(si) if k in ('sbd', 'systemd') else 'missing'
    extra = '' if st == 'missing' else f"    <watchdog model='i6300esb' action='{st}'/>"
    x = f'{D}/domains/{vm}.xml'
    open(x, 'w').write(dom(vm, [{'path': img, 'tgt': 'vda'}], extra=extra))
    md[img] = md5(img)
    if k in ('sbd', 'systemd'):
        users.append(x)
        def drop(r):
            dv = r.find('devices')
            for e in dv.findall('watchdog'):
                dv.remove(e)
        can[x] = canon(x, drop)
    else:
        can[x] = canon(x)
open(D + '/ticket.txt', 'w').write(
    '지난주 장애: 게스트 커널이 멈춘 클러스터 노드가 몇 분 동안 재시작되지 않아 서비스가 넘어가지 않았다. 워치독이 동작하지 않은 것으로 보임\n'
    '게스트 안에서 워치독을 쓰도록 설정한 VM 은 하이퍼바이저 워치독이 멈춘 VM 을 재시작하게 할 것. 워치독을 안 쓰는 VM 은 손대지 말 것\n')
json.dump({'users': users, 'md5': md, 'canon': can}, open('/var/tmp/.lab_s4', 'w'))
'''
C4a = CK + r'''
s = json.load(open('/var/tmp/.lab_s4'))
try:
    for x in s['users']:
        w = ET.parse(x).getroot().find('devices').findall('watchdog')
        if len(w) != 1 or w[0].get('model') != 'i6300esb' or w[0].get('action') != 'reset':
            sys.exit(1)
except Exception:
    sys.exit(1)
'''
C4b = CK + r'''
s = json.load(open('/var/tmp/.lab_s4'))
def drop(r):
    dv = r.find('devices')
    for e in dv.findall('watchdog'):
        dv.remove(e)
try:
    ok = all(canon(x, drop if x in s['users'] else None) == c for x, c in s['canon'].items())
except Exception:
    sys.exit(1)
sys.exit(0 if ok and md5ok(s['md5']) else 1)
'''

b.nt('멈춘 노드가 재시작되지 않는다: 워치독 장치와 동작',
     f'`{D}/ticket.txt` 를 읽으세요. VM 정의는 `{D}/domains/`, 디스크는 `{D}/images/` 에 있습니다(GPT 의 첫 파티션은 파일시스템 없는 BIOS 부팅용, 두 번째가 루트). '
     '게스트가 `/dev/watchdog` 을 주기적으로 건드리지 못하면 하이퍼바이저의 가상 워치독이 `<watchdog>` 의 `action` 대로 VM 을 처리합니다. '
     'libvirt 문서에 따르면 `reset` 은 VM 을 재시작하고, `none` 은 아무것도 하지 않고, `pause` 는 VM 을 일시 정지합니다.\n\n'
     '게스트 안에서 **워치독을 쓰도록 설정된** VM 마다 워치독이 꼭 하나 있고 `model=\'i6300esb\' action=\'reset\'` 이게 하세요. '
     '이미 워치독이 있으면 그것을 고칩니다.\n\n'
     '- 워치독을 쓰지 않는 VM 의 XML 은 건드리지 않습니다\n'
     '- 다른 장치와 게스트 디스크는 그대로 둡니다',
     '게스트가 워치독을 쓰는지는 설정으로 봅니다. 클러스터 펜싱용 sbd 는 `/etc/default/sbd` 의 `SBD_WATCHDOG_DEV`, '
     'systemd 는 `/etc/systemd/system.conf.d/*.conf` 의 `RuntimeWatchdogSec`(0 이면 꺼짐)입니다. '
     '`sfdisk -d` 로 루트 파티션의 시작 섹터를 보고 `debugfs -R "cat 경로" "이미지?offset=바이트"`, 디렉터리는 `debugfs -R "ls 경로"` 로 봅니다.',
     f"cd {D}; cat ticket.txt\n"
     "for x in domains/*.xml; do\n"
     "  n=$(basename $x .xml); v=$(sed -n \"s/.*<source file='\\([^']*\\)'.*/\\1/p\" $x)\n"
     "  o=$(($(sfdisk -d $v | sed -n 's/.*2 : start= *\\([0-9]*\\),.*/\\1/p') * 512))\n"
     "  sbd=$(debugfs -R 'cat /etc/default/sbd' \"$v?offset=$o\" 2>/dev/null | grep '^SBD_WATCHDOG_DEV=')\n"
     "  rw=$(debugfs -R 'cat /etc/systemd/system.conf.d/10-watchdog.conf' \"$v?offset=$o\" 2>/dev/null | sed -n 's/^RuntimeWatchdogSec=//p')\n"
     "  echo \"== $n sbd=[$sbd] runtime=[$rw] xml=[$(grep '<watchdog' $x | tr -s ' ')]\"\n"
     "  if [ -n \"$sbd\" ] || { [ -n \"$rw\" ] && [ \"$rw\" != 0 ]; }; then\n"
     "    if grep -q '<watchdog' $x; then sed -i \"s/\\(<watchdog [^>]*action='\\)[a-z-]*'/\\1reset'/\" $x\n"
     "    else sed -i \"s|^  </devices>|    <watchdog model='i6300esb' action='reset'/>\\n&|\" $x; fi\n"
     "  fi\n"
     "done\n"
     "grep -H '<watchdog' domains/*.xml\n\n"
     "# 이 게스트들에서 systemd 워치독 설정은 10-watchdog.conf 하나뿐이다. 실제로는 debugfs -R 'ls /etc/systemd/system.conf.d' 로 다른 파일과 /etc/systemd/system.conf 도 본다\n"
     "# action='none' 이면 워치독이 터져도 아무 일이 없고, 'pause' 면 VM 이 멈춘 채 남는다. 펜싱(sbd)은 노드가 실제로 재시작되어야 다른 노드가 안전하게 넘겨받는다\n"
     "# 장치가 없으면 게스트에 /dev/watchdog 이 생기지 않아, 설정에 따라 sbd 가 시작을 거부할 수 있다. i6300esb 는 PCI 장치라 게스트에 같은 이름의 드라이버가 필요하다\n"
     "# 실제 서버에서는 virsh edit 로 고치고 VM 을 껐다 켠다. 게스트에서 ls -l /dev/watchdog* 와 wdctl 로 장치를 확인한다",
     py(G4),
     [chk('워치독을 쓰는 VM 마다 i6300esb·reset 워치독이 하나 있다', py(C4a)),
      chk('워치독을 안 쓰는 VM 의 XML, 다른 장치, 디스크는 그대로다', py(C4b))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/vm
cat ticket.txt

# 섹터를 4096바이트로 보고 파티션 표를 읽는다. gpt 로 나오는 디스크가 4Kn 에서 만든 것이다
# dos 로 나오면 512 기준 디스크이고, 아무것도 안 나오면 파티션이 없는 디스크다
for v in images/*.img; do echo $v; fdisk -l -b 4096 $v | grep Disklabel; done

# 그 디스크의 source 줄 아래에 blockio 를 넣는다. vi 로 넣어도 된다
sed -i "/bk62-data2.img/a \\\\      <blockio logical_block_size='4096' physical_block_size='4096'/>" domains/bk62.xml
sed -i "/fs18-data1.img/a \\\\      <blockio logical_block_size='4096' physical_block_size='4096'/>" domains/fs18.xml
grep -B3 '<blockio' domains/*.xml

# 512 기준으로 읽으면(sfdisk -d, fdisk -l) 4Kn GPT 디스크에는 디스크 전체를 덮는 보호 MBR(종류 ee) 하나만 보인다. 게스트 커널이 보는 것도 보통 이와 같다
# 통째로 ext4 인 디스크는 파티션 표가 없어 섹터 크기와 상관없이 읽히므로 그대로 둔다. ext4 블록(4096)이 섹터 크기를 뜻하지는 않는다
# 다른 방법은 파티션 표를 512 섹터 기준으로 다시 쓰는 것(스토리지 실습 1133)인데, 원본 디스크를 바꾸므로 P2V 직후에는 VM 쪽을 맞추는 편이 안전하다
# 실제 서버에서는 virsh edit 로 넣고 VM 을 껐다 켠다. 게스트에서 cat /sys/block/vdb/queue/logical_block_size 로 4096 이 보이는지 확인한다''',
    2: EX + '''cd /srv/vm
cat ticket.txt

# 두 번째 파티션이 루트다. 에이전트 설정에서 지금 쓰는 라이선스 파일을 찾아 읽는다
sfdisk -d images/mes27.img | grep start
debugfs -R 'cat /etc/mesd/mesd.conf' 'images/mes27.img?offset='$((4096 * 512))
debugfs -R 'cat /opt/mesd/lic/site-2025.lic' 'images/mes27.img?offset='$((4096 * 512))

# vi 로 정의를 열어 bind.system 의 product 와 serial 을 적는다
```edit /srv/vm/domains/mes27.xml
     <type arch='x86_64' machine='pc-q35-6.2'>hvm</type>
+    <smbios mode='sysinfo'/>
```

```edit /srv/vm/domains/mes27.xml
+  <sysinfo type='smbios'>
+    <system>
+      <entry name='product'>MES-Edge-Node</entry>
+      <entry name='serial'>MXHGH-6796</entry>
+    </system>
+  </sysinfo>
   <features>
```

# 라이선스 파일이 둘이면 이름이 최신처럼 보이는 것보다 프로그램 설정이 가리키는 쪽을 본다. 지난 파일은 만료일도 지났다
# libvirt 문서: sysinfo 의 system uuid 를 적으려면 domain 의 <uuid> 와 같아야 한다. SMBIOS 의 시스템 UUID 는 보통 domain <uuid> 가 그대로 쓰인다
# 그래서 <uuid> 를 새로 만든 VM 에서도 UUID 에 묶인 라이선스가 풀릴 수 있다. VM 을 옮길 때는 virsh dumpxml 로 XML 을 통째로 가져가는 편이 안전하다
# 실제 서버에서는 virsh edit 로 넣고 VM 을 껐다 켠 뒤, 게스트에서 sudo dmidecode -s system-serial-number 로 확인한다''',
    3: EX + '''cd /srv/vm
cat ticket.txt

# 기본 커널 링크가 가리키는 파일을 본다
debugfs -R 'stat /boot/vmlinuz' images/edge06.img | grep link
debugfs -R 'stat /boot/initrd.img' images/edge06.img | grep link

# 그 두 파일을 호스트로 꺼낸다
debugfs -R 'dump /boot/vmlinuz-5.15.0-114-generic boot/edge06/vmlinuz-5.15.0-114-generic' images/edge06.img
debugfs -R 'dump /boot/initrd.img-5.15.0-114-generic boot/edge06/initrd.img-5.15.0-114-generic' images/edge06.img
head -c 60 boot/edge06/vmlinuz-5.15.0-114-generic

# vi 로 정의를 열어 kernel 과 initrd 를 꺼낸 파일로 바꾼다
```edit /srv/vm/domains/edge06.xml
-    <kernel>/srv/vm/boot/edge06/vmlinuz-5.15.0-74-generic</kernel>
-    <initrd>/srv/vm/boot/edge06/initrd.img-5.15.0-74-generic</initrd>
+    <kernel>/srv/vm/boot/edge06/vmlinuz-5.15.0-114-generic</kernel>
+    <initrd>/srv/vm/boot/edge06/initrd.img-5.15.0-114-generic</initrd>
```

# vmlinuz.old 는 바로 전 커널이고, XML 에 있던 커널은 autoremove 로 게스트의 모듈까지 지워진 더 옛 버전이다(/var/log/apt/history.log)
# 커널과 initrd 는 같은 버전 짝으로 바꾼다. initrd 안의 모듈도 그 커널 버전용이다
# 직접 커널 부팅 VM 은 게스트에서 커널을 올릴 때마다 호스트 쪽도 바꿔야 한다. 이 수고를 없애려면 디스크에 부트로더를 두고 <kernel> 을 빼는 방법도 있다
# 실제 서버에서는 virt-copy-out(libguestfs)으로 꺼내기도 한다. 고친 뒤 VM 을 껐다 켜고 게스트에서 uname -r 로 확인한다''',
    4: EX + '''cd /srv/vm
cat ticket.txt
grep '<watchdog' domains/*.xml

# 게스트마다 루트(파티션 2)를 열어 sbd 와 systemd 의 워치독 설정을 본다. 둘 다 없거나 RuntimeWatchdogSec 이 0 이면 안 쓰는 VM 이다
for v in images/*.img; do sfdisk -d $v | grep '2 : start'; done
debugfs -R 'cat /etc/default/sbd' 'images/app30.img?offset='$((4096 * 512))
debugfs -R 'cat /etc/systemd/system.conf.d/10-watchdog.conf' 'images/app30.img?offset='$((4096 * 512))
debugfs -R 'cat /etc/default/sbd' 'images/ha29.img?offset='$((4096 * 512))
debugfs -R 'cat /etc/systemd/system.conf.d/10-watchdog.conf' 'images/ha29.img?offset='$((4096 * 512))
debugfs -R 'cat /etc/default/sbd' 'images/mq12.img?offset='$((4096 * 512))
debugfs -R 'cat /etc/systemd/system.conf.d/10-watchdog.conf' 'images/mq12.img?offset='$((4096 * 512))
debugfs -R 'cat /etc/default/sbd' 'images/pcs05.img?offset='$((4096 * 512))
debugfs -R 'cat /etc/systemd/system.conf.d/10-watchdog.conf' 'images/pcs05.img?offset='$((4096 * 512))
debugfs -R 'cat /etc/default/sbd' 'images/web35.img?offset='$((4096 * 512))
debugfs -R 'cat /etc/systemd/system.conf.d/10-watchdog.conf' 'images/web35.img?offset='$((4096 * 512))

# 쓰는 VM 만 고친다. 워치독이 있으면 action 을 바꾸고, 없으면 NIC 아래에 한 줄 넣는다
sed -i "s/action='pause'/action='reset'/" domains/ha29.xml
sed -i "/<\\/interface>/a \\    <watchdog model='i6300esb' action='reset'/>" domains/mq12.xml
sed -i "s/action='none'/action='reset'/" domains/pcs05.xml
grep '<watchdog' domains/*.xml

# 이 게스트들에서 systemd 워치독 설정은 10-watchdog.conf 하나뿐이다. 실제로는 debugfs -R 'ls /etc/systemd/system.conf.d' 로 다른 파일과 /etc/systemd/system.conf 도 본다
# action='none' 이면 워치독이 터져도 아무 일이 없고, 'pause' 면 VM 이 멈춘 채 남는다. 펜싱(sbd)은 노드가 실제로 재시작되어야 다른 노드가 안전하게 넘겨받는다
# 장치가 없으면 게스트에 /dev/watchdog 이 생기지 않아, 설정에 따라 sbd 가 시작을 거부할 수 있다. i6300esb 는 PCI 장치라 게스트에 같은 이름의 드라이버가 필요하다
# 실제 서버에서는 virsh edit 로 고치고 VM 을 껐다 켠다. 게스트에서 ls -l /dev/watchdog* 와 wdctl 로 장치를 확인한다''',
}, vi=[2, 3])

if __name__ == '__main__':
    preview(b)
