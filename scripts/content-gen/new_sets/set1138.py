import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1138: 가상화 단원 48(가상화 기초) 실습 — 1132 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘". 단원 48 은 실습 23.6% 로 가상화에서 가장 낮다.
# 주제: 꺼진 VM 의 디스크 이미지(파티션이 있는 통짜 raw 디스크) 안을 마운트 없이 들여다보고 고치기. virt-cat·virt-edit·virt-customize --ssh-inject 가
#   해 주는 일을 sfdisk(파티션 시작 위치)와 debugfs "이미지?offset=바이트" 로 손으로 한다.
#   1) 이름을 잃은 볼륨의 주인을 게스트 안 /etc/hostname 으로 찾아 도메인 XML 을 다시 잇기 2) 디스크 버스를 sata 에서 virtio 로 바꾼 뒤
#   /dev/sdX 로 적힌 게스트 fstab 을 UUID 로 고치기 3) 게스트의 /etc/passwd 에 적힌 uid·gid·홈으로 SSH 키 넣기 4) virsh console 이 비어 있을 때
#   도메인 XML 의 serial·console 장치와 게스트 커널 인자(console=ttyS0)를 함께 고치기.
# 비교한 세트: 단원 48 실습 600·602·603·610·614·1014·1018·1108·1132, 단원 72 의 1009·1010·1032·1033·1034·1036·1039·1046(골든 이미지 sysprep, debugfs)·1047,
#   스토리지의 1022(debugfs 꺼내기·바꿔 넣기·set_inode_field)·1037·1044(blkid -O)·1049·1107·1133(sfdisk·offset). 겹치지 않게: qemu-img 명령과 XML 의
#   driver type·백킹 체인·네트워크·CPU·메모리는 다루지 않는다. debugfs 의 읽기·쓰기 자체는 1022·1046 에 있으니 도구 연습이 아니라
#   "통짜 VM 디스크에서 파티션을 골라 들어가는 법"과 VM 에서만 생기는 문제(볼륨 이름 분실, 버스 변경 뒤 장치 이름, 게스트와 호스트의 uid 차이,
#   직렬 콘솔)를 다룬다. 겹침 grep: sfdisk·debugfs·offset=·blkid·tune2fs·authorized_keys·console=ttyS0·<serial·/dev/vda·os-release·/etc/hostname
#   (console=ttyS0 은 OpenStack 퀴즈 하나에만, <serial 은 없음, /dev/vda 는 993 의 blkid 출력에만).
# 샌드박스 linux(etude-linux): 마운트·루프 장치는 안 된다(losetup: No such device, 확인함). sfdisk·blkid·e2fsck·debugfs·mkfs.ext4(util-linux 2.37,
#   e2fsprogs 1.46.5)·python3·ssh-keygen 은 있고 virsh·libvirt·xmllint 는 없다. debugfs·e2fsck 는 "파일?offset=바이트" 로 파티션 안을 연다(확인함).
#   setup 은 mkfs.ext4 -E offset=… -d 로 게스트 파일시스템을 만든다. docker exec 의 umask 가 0 이라 setup 에서 022 로 맞춘다.
# 기대값은 /var/tmp/.lab_* (위협 모델 안). 생성·채점 파이썬은 base64 로 감싸 python3 - 로 돌린다.

D = '/srv/vm'


def py(src):
    return f"echo {base64.b64encode(src.encode()).decode()} | base64 -d | python3 -"


PRE = r'''import os, json, random, shutil, subprocess, glob, hashlib, uuid, tempfile
os.umask(0o022)
D = '/srv/vm'
shutil.rmtree(D, ignore_errors=True)
for f in glob.glob('/var/tmp/.lab_*'):
    os.remove(f)
def sh(*a, inp=None):
    return subprocess.run(a, check=True, input=inp, capture_output=True, text=True).stdout
def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()
BIOS = '21686148-6449-6E6F-744E-656564454649'
def mkdisk(path, label, parts, mib=64):
    # parts: [(MiB 또는 None(나머지), 종류, {경로: 내용 또는 None(디렉터리)} 또는 None)] -> [{'off', 'uuid'}]
    open(path, 'wb').truncate(mib << 20)
    sc = f'label: {label}\n' + ''.join((f'size={s}MiB, ' if s else '') + f'type={t}\n' for s, t, _ in parts)
    sh('sfdisk', '-q', path, inp=sc)
    pt = json.loads(sh('sfdisk', '-J', path))['partitiontable']['partitions']
    out = []
    for (s, t, tree), p in zip(parts, pt):
        off = p['start'] * 512; u = None
        if tree is not None:
            src = tempfile.mkdtemp()
            for rel, body in sorted(tree.items()):
                full = src + rel
                if body is None:
                    os.makedirs(full, exist_ok=True)
                else:
                    os.makedirs(os.path.dirname(full), exist_ok=True); open(full, 'w').write(body)
            sh('mkfs.ext4', '-q', '-E', f'offset={off}', '-d', src, path, '%dk' % (p['size'] // 2))
            shutil.rmtree(src)
            u = sh('blkid', '-p', '-O', str(off), '-s', 'UUID', '-o', 'value', path).strip()
        out.append({'off': off, 'uuid': u})
    return out
def dfs(img, off, cmd, w=False):
    return subprocess.run(['debugfs'] + (['-w'] if w else []) + ['-R', cmd, f'{img}?offset={off}'], capture_output=True, text=True).stdout
def osrel(name, ver):
    return f'NAME="Ubuntu"\nVERSION_ID="{ver}"\nPRETTY_NAME="Ubuntu {ver} LTS"\nID=ubuntu\n'
def rootfs(host, extra=None):
    t = {'/etc/hostname': host + '\n', '/etc/os-release': osrel(host, random.choice(['20.04', '22.04', '24.04'])),
         '/etc/machine-id': uuid.uuid4().hex + '\n', '/home': None, '/var/log': None, '/tmp': None}
    t.update(extra or {})
    return t
def bootfs(ver):
    return {f'/vmlinuz-{ver}': 'kernel\n', f'/initrd.img-{ver}': 'initrd\n', '/grub': None}
def dom(name, disks, devices_extra=''):
    out = ["<domain type='kvm'>", f"  <name>{name}</name>", f"  <uuid>{uuid.uuid4()}</uuid>",
           f"  <memory unit='KiB'>{random.choice([1024, 2048, 4096]) * 1024}</memory>", f"  <vcpu placement='static'>{random.choice([1, 2, 4])}</vcpu>",
           "  <os>", "    <type arch='x86_64' machine='pc-q35-6.2'>hvm</type>", "    <boot dev='hd'/>", "  </os>", "  <devices>",
           "    <emulator>/usr/bin/qemu-system-x86_64</emulator>"]
    for path, tgt, bus in disks:
        out += ["    <disk type='file' device='disk'>", "      <driver name='qemu' type='raw'/>", f"      <source file='{path}'/>",
                f"      <target dev='{tgt}' bus='{bus}'/>", "    </disk>"]
    mac = '52:54:00:%02x:%02x:%02x' % tuple(random.randrange(256) for _ in range(3))
    out += ["    <interface type='network'>", f"      <mac address='{mac}'/>", "      <source network='default'/>",
            "      <model type='virtio'/>", "    </interface>"]
    out += [devices_extra] if devices_extra else []
    out += ["  </devices>", "</domain>", ""]
    return '\n'.join(out)
'''

# 채점 쪽 공통: debugfs 로 읽기, e2fsck 로 깨끗한지
CK = r'''import json, sys, subprocess, hashlib, xml.etree.ElementTree as ET
def dfs(img, off, cmd):
    return subprocess.run(['debugfs', '-R', cmd, f'{img}?offset={off}'], capture_output=True, text=True).stdout
def clean(img, off):
    return subprocess.run(['e2fsck', '-fn', f'{img}?offset={off}'], capture_output=True).returncode == 0
def fsuuid(img, off):
    return subprocess.run(['blkid', '-p', '-O', str(off), '-s', 'UUID', '-o', 'value', img], capture_output=True, text=True).stdout.strip()
def stat(img, off, path):
    o = dfs(img, off, 'stat ' + path).split()
    try:
        return {'mode': o[o.index('Mode:') + 1], 'uid': o[o.index('User:') + 1], 'gid': o[o.index('Group:') + 1]}
    except ValueError:
        return None
def canon(p, drop):
    r = ET.parse(p).getroot()
    for e in r.iter():
        e.text = (e.text or '').strip(); e.tail = ''
    drop(r)
    return ET.tostring(r).decode()
'''

b = SetBuilder(1138, '꺼진 VM 디스크 안 고치기: 이름 잃은 볼륨의 주인 찾기, virtio 로 바꾼 뒤 fstab, 게스트 사용자에게 SSH 키 넣기, 비어 있는 virsh console',
               '꺼진 VM 의 디스크 이미지를 마운트하지 않고 들여다보고 고칩니다. sfdisk 로 파티션 시작 위치를 읽고 debugfs 로 그 파티션 안의 파일을 읽고 씁니다. '
               'virt-cat·virt-edit·virt-customize 가 대신 해 주는 일을 손으로 해 보며, VM 에서만 생기는 문제(볼륨 이름 분실, 디스크 버스 변경, 게스트와 호스트의 uid 차이, 직렬 콘솔)를 다룹니다.',
               'linux', '가상화', 48, 0, '🩺',
               [{"title": "libguestfs: virt-cat, virt-edit, virt-customize", "url": "https://libguestfs.org/virt-customize.1.html"},
                {"title": "debugfs(8)", "url": "https://man7.org/linux/man-pages/man8/debugfs.8.html"},
                {"title": "sfdisk(8)", "url": "https://man7.org/linux/man-pages/man8/sfdisk.8.html"},
                {"title": "libvirt: Domain XML — serial and console devices", "url": "https://libvirt.org/formatdomain.html#consoles-serial-parallel-channel-devices"},
                {"title": "Linux kernel: Serial console (console=)", "url": "https://docs.kernel.org/admin-guide/serial-console.html"}], 1138)
b.use_case = '부팅이 안 되거나 로그인할 수 없는 VM 을 지우고 새로 만들지 않고, 꺼 둔 채 디스크 안의 설정을 직접 읽고 고쳐 살릴 수 있어요.'

# ---------------------------------------------------------------- 1 이름 잃은 볼륨의 주인
G1 = PRE + r'''
os.makedirs(D + '/pool'); os.makedirs(D + '/domains')
names = random.sample(['web', 'db', 'mon', 'ci', 'mq', 'app', 'log', 'api'], 4)
hosts = ['%s%02d' % (n, random.randrange(1, 40)) for n in names]
vms, extra = hosts[:3], hosts[3]
ver = '5.15.0-%d-generic' % random.randrange(60, 120)
lays = [
    ('dos', lambda h: [(None, 'L', rootfs(h))]),
    ('dos', lambda h: [(24, 'L', bootfs(ver)), (None, 'L', rootfs(h))]),
    ('gpt', lambda h: [(1, BIOS, None), (None, 'L', rootfs(h))]),
    ('gpt', lambda h: [(1, BIOS, None), (20, 'L', bootfs(ver)), (None, 'L', rootfs(h))]),
]
random.shuffle(lays)
exp, md = {}, {}
for h, (lab, fn) in zip(hosts, lays):
    p = f'{D}/pool/vol-{uuid.uuid4().hex[:12]}.img'
    mkdisk(p, lab, fn(h))
    md[p] = md5(p)
    if h in vms:
        exp[h] = p
for h in vms:
    open(f'{D}/domains/{h}.xml', 'w').write(dom(h, [(f'/var/lib/libvirt/images/{h}.img', 'vda', 'virtio')]))
open(D + '/ticket.txt', 'w').write(
    '스토리지 이전 뒤 VM 세 대(%s)가 뜨지 않음: Cannot access storage file\n'
    '새 풀(%s/pool)로 옮기면서 볼륨 이름이 vol-<번호>.img 로 바뀌었고, 어느 것이 누구 것인지 기록이 없음\n'
    '풀에는 이 세 대와 상관없는 볼륨도 섞여 있음. 볼륨 파일 이름은 다른 도구가 쓰고 있어 바꾸지 말 것\n' % (', '.join(vms), D))
json.dump({'exp': exp, 'md5': md}, open('/var/tmp/.lab_s1', 'w'))
'''
C1a = CK + r'''
s = json.load(open('/var/tmp/.lab_s1'))
try:
    for h, p in s['exp'].items():
        src = [d.find('source').get('file') for d in ET.parse(f'/srv/vm/domains/{h}.xml').getroot().iter('disk')]
        if src != [p]:
            sys.exit(1)
except Exception:
    sys.exit(1)
'''
C1b = CK + r'''
import os
s = json.load(open('/var/tmp/.lab_s1'))
for p, h in s['md5'].items():
    try:
        if hashlib.md5(open(p, 'rb').read()).hexdigest() != h:
            sys.exit(1)
    except OSError:
        sys.exit(1)
def drop(r):
    for e in r.iter('source'):
        e.attrib.pop('file', None)
try:
    xs = {h: canon(f'/srv/vm/domains/{h}.xml', drop) for h in s['exp']}
except Exception:
    sys.exit(1)
if not os.path.exists('/var/tmp/.lab_c1'):
    sys.exit(1)
c = json.load(open('/var/tmp/.lab_c1'))
sys.exit(0 if xs == c else 1)
'''
# 정규형 기준값은 setup 끝에서 같이 남긴다
G1 += r'''
import xml.etree.ElementTree as ET
def canon(p):
    r = ET.parse(p).getroot()
    for e in r.iter():
        e.text = (e.text or '').strip(); e.tail = ''
    for e in r.iter('source'):
        e.attrib.pop('file', None)
    return ET.tostring(r).decode()
json.dump({h: canon(f'{D}/domains/{h}.xml') for h in vms}, open('/var/tmp/.lab_c1', 'w'))
'''

b.nt('이름을 잃은 볼륨의 주인 찾기',
     f'`{D}/ticket.txt` 를 읽으세요. VM 세 대의 정의(`{D}/domains/*.xml`)가 예전 경로의 디스크를 가리키고 있어 뜨지 않습니다. '
     f'디스크는 `{D}/pool/` 에 `vol-<번호>.img` 라는 이름으로 옮겨져 있고, 어느 볼륨이 어느 VM 것인지 적어 둔 곳이 없습니다.\n\n'
     '각 볼륨 **안의 게스트 파일시스템**을 들여다보고 주인을 찾아, 세 VM 의 XML 이 **자기 볼륨을 가리키도록** `<source file>` 을 고치세요. '
     '볼륨 파일은 이름을 바꾸거나 옮기지 말고, XML 의 다른 부분도 그대로 둡니다. 이 실습 장비에서는 마운트를 할 수 없습니다.',
     '볼륨은 파티션 표가 있는 통짜 디스크(raw)입니다. `sfdisk -d 볼륨` 으로 파티션마다 시작 섹터(start)를 보고, 바이트 위치(섹터 × 512)를 구합니다. '
     'debugfs 는 `debugfs -R "cat /etc/hostname" "볼륨?offset=바이트"` 처럼 이미지 파일 안의 그 바이트 위치에서 시작하는 파일시스템을 엽니다. '
     '파티션 구성은 볼륨마다 다릅니다. 첫 파티션이 /boot 이거나 파일시스템이 없는 BIOS 부팅용 파티션일 수도 있습니다.',
     f"cd {D}; cat ticket.txt\n"
     "for v in pool/*.img; do\n"
     "  sfdisk -d $v | sed -n 's/.*start= *\\([0-9]*\\),.*/\\1/p' | while read s; do\n"
     "    h=$(debugfs -R 'cat /etc/hostname' \"$v?offset=$((s * 512))\" 2>/dev/null)\n"
     "    [ -n \"$h\" ] && echo \"$h $PWD/$v\"\n"
     "  done\n"
     "done | tee /tmp/owners.txt\n"
     "while read h v; do [ -f domains/$h.xml ] && sed -i \"s|<source file='[^']*'/>|<source file='$v'/>|\" domains/$h.xml; done < /tmp/owners.txt\n"
     "grep -H 'source file' domains/*.xml\n\n"
     "# 파일시스템이 없는 파티션(BIOS 부팅용)이나 /boot 파티션을 열면 debugfs 가 아무것도 내놓지 않는다. 그래서 파티션마다 다 시도한다\n"
     "# libguestfs 가 있는 서버라면 virt-cat -a 볼륨 /etc/hostname 이나 virt-inspector 가 같은 일을 한다. 둘 다 디스크를 읽기 전용으로 연다\n"
     "# 실제 서버에서는 virsh edit VM 으로 고치고, 볼륨 이름에 VM 이름을 넣어 두면(예: web01-os.img) 이런 일이 없다",
     py(G1),
     [chk('세 VM 의 XML 이 자기 볼륨을 가리킨다', py(C1a)),
      chk('볼륨 파일과 XML 의 다른 부분은 그대로다', py(C1b))])

# ---------------------------------------------------------------- 2 virtio 로 바꾼 뒤 fstab
G2 = PRE + r'''
os.makedirs(D + '/images'); os.makedirs(D + '/domains')
vm = 'app%02d' % random.randrange(1, 40)
ver = '5.15.0-%d-generic' % random.randrange(60, 120)
osd, dat = f'{D}/images/{vm}-os.img', f'{D}/images/{vm}-data.img'
fst = ['# /etc/fstab: static file system information.',
       '/dev/sda2\t/\text4\terrors=remount-ro\t0\t1',
       '/dev/sda1\t/boot\text4\tdefaults\t0\t2',
       '/dev/sdb\t/srv/data\text4\tdefaults,nofail\t0\t2',
       'tmpfs\t/tmp\ttmpfs\tdefaults,size=%dm\t0\t0' % random.choice([256, 512, 1024]), '']
pp = mkdisk(osd, 'dos', [(24, 'L', bootfs(ver)), (None, 'L', rootfs(vm, {'/etc/fstab': '\n'.join(fst)}))])
open(dat, 'wb').truncate(48 << 20)
src = tempfile.mkdtemp(); os.makedirs(src + '/app'); open(src + '/app/README', 'w').write('data\n')
sh('mkfs.ext4', '-q', '-d', src, dat)
du = sh('blkid', '-p', '-s', 'UUID', '-o', 'value', dat).strip()
# /boot 의 grub.cfg 는 이미 root=UUID 로 루트를 찾는다
cfg = ('set default="0"\nset timeout=5\nmenuentry \'Ubuntu\' --class ubuntu {\n\tinsmod ext2\n'
       f"\tsearch --no-floppy --fs-uuid --set=root {pp[0]['uuid']}\n\tlinux\t/vmlinuz-{ver} root=UUID={pp[1]['uuid']} ro quiet splash\n"
       f'\tinitrd\t/initrd.img-{ver}\n}}\n')
open('/tmp/.g', 'w').write(cfg)
dfs(osd, pp[0]['off'], 'write /tmp/.g /grub/grub.cfg', w=True); os.remove('/tmp/.g')
open(f'{D}/domains/{vm}.xml', 'w').write(dom(vm, [(osd, 'vda', 'virtio'), (dat, 'vdb', 'virtio')]))
open(D + '/ticket.txt', 'w').write(
    f'VM {vm}: 디스크 성능 때문에 두 디스크의 버스를 sata 에서 virtio 로 바꿨다(XML 은 이미 바뀜, 이대로 간다)\n'
    '그 뒤로 부팅하면 emergency mode 로 떨어짐. 콘솔에는 fstab 의 /dev/sd* 장치를 기다리다 시간이 다 됐다는 메시지\n')
json.dump({'osd': osd, 'dat': dat, 'off': [p['off'] for p in pp], 'uuid': [pp[1]['uuid'], pp[0]['uuid'], du], 'fstab': fst, 'vm': vm},
          open('/var/tmp/.lab_s2', 'w'))
'''
C2_HEAD = CK + r'''
s = json.load(open('/var/tmp/.lab_s2'))
boot_off, root_off = s['off']
def rows(text):
    out = {}
    for l in text.splitlines():
        w = l.split()
        if w and not w[0].startswith('#') and len(w) >= 2:
            out[w[1]] = w
    return out
'''
C2a = C2_HEAD + r'''
got, orig = rows(dfs(s['osd'], root_off, 'cat /etc/fstab')), rows('\n'.join(s['fstab']))
want = dict(zip(['/', '/boot', '/srv/data'], s['uuid']))
if set(got) != set(orig):
    sys.exit(1)
for mp, w in got.items():
    if mp in want:
        if w[0].replace('"', '') != 'UUID=' + want[mp] or w[2:] != orig[mp][2:]:
            sys.exit(1)
    elif w != orig[mp]:
        sys.exit(1)
'''
C2b = C2_HEAD + r'''
if [fsuuid(s['osd'], root_off), fsuuid(s['osd'], boot_off), fsuuid(s['dat'], 0)] != s['uuid']:
    sys.exit(1)
if not (clean(s['osd'], root_off) and clean(s['osd'], boot_off)):
    sys.exit(1)
try:
    buses = [d.find('target').get('bus') for d in ET.parse(f"/srv/vm/domains/{s['vm']}.xml").getroot().iter('disk')]
except Exception:
    sys.exit(1)
sys.exit(0 if buses == ['virtio', 'virtio'] else 1)
'''

b.nt('디스크를 virtio 로 바꿨더니 부팅이 안 된다',
     f'`{D}/ticket.txt` 의 VM 은 디스크 버스를 sata 에서 virtio 로 바꾼 뒤 부팅하다 emergency mode 로 떨어집니다. '
     f'디스크는 `{D}/images/` 의 두 이미지입니다(운영체제 디스크는 파티션 두 개, 데이터 디스크는 파티션 없이 통째로 ext4).\n\n'
     'VM 을 sata 로 되돌리지 말고, **게스트의 `/etc/fstab` 을 고쳐** 어떤 버스로 붙여도 맞는 파일시스템을 찾게 하세요.\n\n'
     '- 장치 이름으로 적힌 줄은 모두 `UUID=<그 파일시스템의 UUID>` 로 바꿉니다\n'
     '- 마운트 위치·종류·옵션·마지막 두 숫자, 그리고 다른 줄은 그대로 둡니다\n'
     '- 파일시스템의 UUID 를 바꾸지 말고, 파일시스템을 망가뜨리지 않습니다',
     'virtio 디스크는 게스트에서 `/dev/vda`·`/dev/vdb` 처럼 다른 이름으로 보입니다. 루트 파일시스템이 어느 파티션인지는 `sfdisk -d` 의 시작 섹터와 '
     '`debugfs -R "ls /" "이미지?offset=바이트"` 로 가립니다. 파일시스템의 UUID 는 `blkid -p -O 바이트 이미지` 가 보여 줍니다. '
     'fstab 을 꺼내 고친 뒤 넣을 때는 `debugfs -w` 로 기존 파일을 `rm` 하고 `write` 합니다.',
     f"cd {D}; cat ticket.txt; grep -A3 '<disk' domains/*.xml\n"
     "v=$(ls images/*-os.img); d=$(ls images/*-data.img)\n"
     "sfdisk -d $v\n"
     "b=$(($(sfdisk -d $v | sed -n 's/.*1 : start= *\\([0-9]*\\),.*/\\1/p') * 512))\n"
     "r=$(($(sfdisk -d $v | sed -n 's/.*2 : start= *\\([0-9]*\\),.*/\\1/p') * 512))\n"
     "debugfs -R 'ls /' \"$v?offset=$r\"; debugfs -R 'cat /etc/fstab' \"$v?offset=$r\" > /tmp/fstab; cat /tmp/fstab\n"
     "ru=$(blkid -p -O $r -s UUID -o value $v); bu=$(blkid -p -O $b -s UUID -o value $v); du=$(blkid -p -s UUID -o value $d)\n"
     "sed -i \"s|^/dev/sda2\\s|UUID=$ru\\t|; s|^/dev/sda1\\s|UUID=$bu\\t|; s|^/dev/sdb\\s|UUID=$du\\t|\" /tmp/fstab; cat /tmp/fstab\n"
     "debugfs -w -R 'rm /etc/fstab' \"$v?offset=$r\"; debugfs -w -R 'write /tmp/fstab /etc/fstab' \"$v?offset=$r\"\n"
     "debugfs -R 'cat /etc/fstab' \"$v?offset=$r\"; e2fsck -fn \"$v?offset=$r\"\n\n"
     "# 게스트의 장치 이름은 버스와 붙인 순서로 정해진다. sata·scsi 는 sdX, virtio-blk 는 vdX 다. 디스크를 하나 더 붙여도 순서가 바뀔 수 있다\n"
     "# 루트는 grub.cfg 의 root=UUID= 로 이미 찾으므로 커널은 뜬다. 그 뒤 fstab 의 /dev/sd* 장치(nofail 이 없는 /boot 등)가 나타나지 않아 기다리다 emergency mode 로 떨어진다\n"
     "# /dev/vda2 로 고쳐도 지금은 뜨지만, 다음에 버스나 디스크 순서가 바뀌면 또 깨진다. UUID 나 LABEL 이 안전하다\n"
     "# libguestfs 가 있으면 virt-edit -a 이미지 /etc/fstab 으로 바로 고친다. 실제 서버에서는 VM 이 꺼져 있을 때만 이렇게 쓴다",
     py(G2),
     [chk('fstab 의 장치 이름 줄이 맞는 UUID 로 바뀌고 나머지는 그대로다', py(C2a)),
      chk('파일시스템 UUID·상태와 virtio 버스는 그대로다', py(C2b))])

# ---------------------------------------------------------------- 3 게스트 사용자에게 SSH 키 넣기
G3 = PRE + r'''
os.makedirs(D + '/images'); os.makedirs(D + '/keys')
vm = 'bastion%02d' % random.randrange(1, 40)
uid = random.randrange(1001, 1990); gid = random.choice([g for g in range(1001, 1990) if g != uid])
home = random.choice(['/home/deploy', '/srv/deploy', '/opt/deploy'])
pw = ('root:x:0:0:root:/root:/bin/bash\ndaemon:x:1:1:daemon:/usr/sbin:/usr/sbin/nologin\n'
      'sshd:x:110:65534::/run/sshd:/usr/sbin/nologin\nubuntu:x:1000:1000:Ubuntu:/home/ubuntu:/bin/bash\n'
      f'deploy:x:{uid}:{gid}:deploy bot:{home}:/bin/bash\n')
gr = f'root:x:0:\nubuntu:x:1000:\nops:x:{gid}:deploy\n'
tree = rootfs(vm, {'/etc/passwd': pw, '/etc/group': gr, '/home/ubuntu': None, home: None, home + '/.profile': '# profile\n',
                   '/etc/ssh/sshd_config': 'PermitRootLogin no\nPasswordAuthentication no\nPubkeyAuthentication yes\n'})
img = f'{D}/images/{vm}.img'
pp = mkdisk(img, 'gpt', [(1, BIOS, None), (None, 'L', tree)])
off = pp[1]['off']
for c in [f'sif {home} uid {uid}', f'sif {home} gid {gid}', f'sif {home} mode 040750', f'sif {home}/.profile uid {uid}', f'sif {home}/.profile gid {gid}',
          'sif /home/ubuntu uid 1000', 'sif /home/ubuntu gid 1000']:
    dfs(img, off, c, w=True)
sh('ssh-keygen', '-q', '-t', 'ed25519', '-N', '', '-C', 'deploy@ci-%04d' % random.randrange(10000), '-f', D + '/keys/deploy')
os.remove(D + '/keys/deploy')
open(D + '/ticket.txt', 'w').write(
    f'VM {vm} (지금 꺼져 있음): 비밀번호 로그인은 막혀 있고, deploy 계정에 등록된 키가 하나도 없다\n'
    f'{D}/keys/deploy.pub 를 deploy 계정이 SSH 로 로그인할 수 있게 넣어 줄 것\n')
key = open(D + '/keys/deploy.pub').read().strip()
json.dump({'img': img, 'off': off, 'uid': uid, 'gid': gid, 'home': home, 'key': key,
           'pw': hashlib.md5(pw.encode()).hexdigest()}, open('/var/tmp/.lab_s3', 'w'))
'''
C3_HEAD = CK + r'''
s = json.load(open('/var/tmp/.lab_s3'))
img, off, h = s['img'], s['off'], s['home']
'''
C3a = C3_HEAD + r'''
t = dfs(img, off, f'cat {h}/.ssh/authorized_keys')
sys.exit(0 if s['key'] in [l.strip() for l in t.splitlines()] else 1)
'''
C3b = C3_HEAD + r'''
d, f = stat(img, off, h + '/.ssh'), stat(img, off, h + '/.ssh/authorized_keys')
u, g = str(s['uid']), str(s['gid'])
ok = d and f and d['mode'] == '0700' and f['mode'] == '0600' and d['uid'] == u and f['uid'] == u and d['gid'] == g and f['gid'] == g
sys.exit(0 if ok else 1)
'''
C3c = C3_HEAD + r'''
hm = stat(img, off, h)
ok = hm == {'mode': '0750', 'uid': str(s['uid']), 'gid': str(s['gid'])} \
     and hashlib.md5(dfs(img, off, 'cat /etc/passwd').encode()).hexdigest() == s['pw'] and clean(img, off)
sys.exit(0 if ok else 1)
'''

b.nt('로그인할 수 없는 VM 의 게스트 사용자에게 SSH 키 넣기',
     f'`{D}/ticket.txt` 의 VM 은 꺼져 있고, 비밀번호 로그인이 막혀 있는데 `deploy` 계정에 등록된 키가 없어 아무도 들어갈 수 없습니다. '
     f'디스크는 `{D}/images/` 에 있습니다.\n\n'
     f'`{D}/keys/deploy.pub` 를 게스트의 `deploy` 계정 홈 아래 `.ssh/authorized_keys` 에 넣으세요. sshd 가 받아들이도록:\n\n'
     '- `.ssh` 디렉터리는 권한 `0700`, `authorized_keys` 는 `0600`\n'
     '- 둘 다 **게스트 안의** `deploy` 사용자와 그 기본 그룹이 주인\n'
     '- 홈 디렉터리와 `/etc/passwd` 는 그대로 두고, 파일시스템을 망가뜨리지 않습니다',
     '`deploy` 의 홈 경로, uid, gid 는 호스트가 아니라 **게스트의** `/etc/passwd` 에 적힌 값입니다(호스트에는 그런 사용자가 없거나 번호가 다를 수 있습니다). '
     '`debugfs -w` 로 만든 디렉터리와 파일은 주인이 0(root)이고 권한도 원하는 값이 아닐 수 있으니, `sif 경로 uid 번호`·`sif 경로 gid 번호`·'
     '`sif 경로 mode 0100600` 처럼 inode 필드를 직접 맞춥니다. mode 에는 파일 종류 비트(디렉터리 040000, 일반 파일 0100000)까지 함께 씁니다. '
     '`debugfs -w -f 명령파일` 로 여러 명령을 한 번에 줄 수 있습니다.',
     f"cd {D}; cat ticket.txt; v=$(ls images/*.img); sfdisk -d $v\n"
     "o=$(($(sfdisk -d $v | sed -n 's/.*2 : start= *\\([0-9]*\\),.*/\\1/p') * 512))\n"
     "debugfs -R 'cat /etc/passwd' \"$v?offset=$o\" | grep '^deploy:'\n"
     "IFS=: read n x u g c h sh <<EOF\n$(debugfs -R 'cat /etc/passwd' \"$v?offset=$o\" 2>/dev/null | grep '^deploy:')\nEOF\n"
     "echo \"uid=$u gid=$g home=$h\"\n"
     "cat > /tmp/inject.txt <<EOF\nmkdir $h/.ssh\nwrite $PWD/keys/deploy.pub $h/.ssh/authorized_keys\n"
     "sif $h/.ssh mode 040700\nsif $h/.ssh uid $u\nsif $h/.ssh gid $g\n"
     "sif $h/.ssh/authorized_keys mode 0100600\nsif $h/.ssh/authorized_keys uid $u\nsif $h/.ssh/authorized_keys gid $g\nEOF\n"
     "debugfs -w -f /tmp/inject.txt \"$v?offset=$o\"\n"
     "debugfs -R \"ls -l $h/.ssh\" \"$v?offset=$o\"; e2fsck -fn \"$v?offset=$o\"\n\n"
     "# 호스트에서 chown deploy 를 하면 호스트의 deploy(또는 그 이름이 없다는 오류)를 쓴다. 게스트 안의 이름은 게스트의 /etc/passwd 로 번호를 찾아 쓴다\n"
     "# sshd 의 StrictModes(기본 yes)는 홈·.ssh·authorized_keys 를 그 사용자 말고 다른 사람이 쓸 수 있으면 키를 무시한다\n"
     "# libguestfs 가 있으면 virt-customize -a 이미지 --ssh-inject deploy:file:keys/deploy.pub 가 이 일을 한다. SELinux 를 쓰는 게스트라면 그 뒤 --selinux-relabel 도 필요하다\n"
     "# 클라우드 이미지라면 cloud-init 의 ssh_authorized_keys 로 첫 부팅에 넣는 편이 보통이다",
     py(G3),
     [chk('authorized_keys 에 키가 들어 있다', py(C3a)),
      chk('.ssh 0700, authorized_keys 0600, 게스트 deploy 의 uid·gid 가 주인이다', py(C3b)),
      chk('홈 디렉터리·/etc/passwd 는 그대로이고 파일시스템이 깨끗하다', py(C3c))])

# ---------------------------------------------------------------- 4 비어 있는 virsh console
G4 = PRE + r'''
os.makedirs(D + '/images'); os.makedirs(D + '/domains')
vm = 'k8s-node%02d' % random.randrange(1, 40)
ver = '5.15.0-%d-generic' % random.randrange(60, 120)
dg = ['GRUB_DEFAULT=0', 'GRUB_TIMEOUT_STYLE=hidden', 'GRUB_TIMEOUT=0',
      'GRUB_DISTRIBUTOR=`lsb_release -i -s 2> /dev/null || echo Debian`',
      'GRUB_CMDLINE_LINUX_DEFAULT="quiet splash"', 'GRUB_CMDLINE_LINUX="%s"' % random.choice(['', 'net.ifnames=0', 'apparmor=1 security=apparmor']), '']
img = f'{D}/images/{vm}.img'
pp = mkdisk(img, 'dos', [(24, 'L', bootfs(ver)), (None, 'L', rootfs(vm, {'/etc/default/grub': '\n'.join(dg)}))])
bu, ru = pp[0]['uuid'], pp[1]['uuid']
cl = dg[5].split('"')[1]
def ent(title, args, ind):
    return (f"{ind}menuentry '{title}' --class ubuntu {{\n{ind}\tinsmod ext2\n{ind}\tsearch --no-floppy --fs-uuid --set=root {bu}\n"
            f"{ind}\tlinux\t/vmlinuz-{ver} root=UUID={ru} ro {args}\n{ind}\tinitrd\t/initrd.img-{ver}\n{ind}}}\n")
cfg = ('### generated by grub-mkconfig from /etc/default/grub ###\nset default="0"\nset timeout=0\n'
       + ent('Ubuntu', (cl + ' quiet splash').strip(), '')
       + "submenu 'Advanced options for Ubuntu' {\n" + ent(f'Ubuntu, with Linux {ver}', (cl + ' quiet splash').strip(), '\t')
       + ent(f'Ubuntu, with Linux {ver} (recovery mode)', (cl + ' recovery nomodeset').strip(), '\t') + '}\n')
open('/tmp/.g', 'w').write(cfg)
dfs(img, pp[0]['off'], 'write /tmp/.g /grub/grub.cfg', w=True); os.remove('/tmp/.g')
gfx = "    <graphics type='vnc' port='-1' autoport='yes' listen='127.0.0.1'/>\n    <video>\n      <model type='virtio'/>\n    </video>"
x = f'{D}/domains/{vm}.xml'
open(x, 'w').write(dom(vm, [(img, 'vda', 'virtio')], gfx))
open(D + '/ticket.txt', 'w').write(
    f'VM {vm}: 원격지라 VNC 는 못 쓰고 virsh console 로만 붙을 수 있어야 함\n'
    '지금은 virsh console 을 하면 아무것도 안 나옴(장치도 없다고 함). 부팅 메시지와 로그인 프롬프트가 콘솔에 나오게 할 것\n'
    '다음 커널 업데이트(update-grub) 뒤에도 그대로 나와야 함. VM 은 지금 꺼져 있음\n')
import xml.etree.ElementTree as ET
r = ET.parse(x).getroot()
for e in r.iter():
    e.text = (e.text or '').strip(); e.tail = ''
json.dump({'img': img, 'off': [p['off'] for p in pp], 'x': x, 'dg': dg, 'cfg': cfg, 'canon': ET.tostring(r).decode()}, open('/var/tmp/.lab_s4', 'w'))
'''
C4_HEAD = CK + r'''
s = json.load(open('/var/tmp/.lab_s4'))
boff, roff = s['off']
import re
def has_ttyS0(args):
    return any(re.fullmatch(r'console=ttyS0(,[0-9]+n?8?)?', a) for a in args)
'''
C4a = C4_HEAD + r'''
def drop(r):
    dv = r.find('devices')
    for e in list(dv):
        if e.tag in ('serial', 'console'):
            dv.remove(e)
try:
    r = ET.parse(s['x']).getroot()
    ser = [e for e in r.find('devices') if e.tag == 'serial']
    con = [e for e in r.find('devices') if e.tag == 'console']
    p0 = lambda e: e.find('target') is not None and e.find('target').get('port', '0') == '0'
    ok = any(e.get('type') == 'pty' and p0(e) for e in ser) and any(e.get('type') == 'pty' and p0(e)
                                                          and e.find('target').get('type') == 'serial' for e in con)
    ok = ok and canon(s['x'], drop) == s['canon']
except Exception:
    sys.exit(1)
sys.exit(0 if ok else 1)
'''
C4b = C4_HEAD + r'''
got = dfs(s['img'], boff, 'cat /grub/grub.cfg').splitlines(); orig = s['cfg'].splitlines()
if len(got) != len(orig):
    sys.exit(1)
for g, o in zip(got, orig):
    if o.strip().startswith('linux'):
        gw, ow = g.split(), o.split()
        if not has_ttyS0(gw) or [w for w in gw if not w.startswith('console=')] != ow:
            sys.exit(1)
    elif g != o:
        sys.exit(1)
'''
C4c = C4_HEAD + r'''
got = dfs(s['img'], roff, 'cat /etc/default/grub').splitlines(); orig = [l for l in s['dg'] if l]
got = [l for l in got if l.strip()]
if len(got) != len(orig):
    sys.exit(1)
for g, o in zip(got, orig):
    if o.startswith('GRUB_CMDLINE_LINUX='):
        m = re.fullmatch(r'GRUB_CMDLINE_LINUX="([^"]*)"', g)
        if not m or not has_ttyS0(m.group(1).split()) or \
           [w for w in m.group(1).split() if not w.startswith('console=')] != o.split('"')[1].split():
            sys.exit(1)
    elif g != o:
        sys.exit(1)
sys.exit(0 if clean(s['img'], roff) and clean(s['img'], boff) else 1)
'''

b.nt('virsh console 에 아무것도 나오지 않는 VM',
     f'`{D}/ticket.txt` 의 VM 은 `virsh console` 로만 관리해야 하는데, 지금은 붙어도 아무것도 나오지 않습니다. VM 은 꺼져 있고 '
     f'정의는 `{D}/domains/`, 디스크는 `{D}/images/`(파티션 1 이 /boot, 2 가 루트)에 있습니다. 두 군데를 고치세요.\n\n'
     '1. **도메인 XML**: 첫 번째 직렬 포트를 `pty` 로 두고, 그 직렬 포트를 콘솔로 쓰는 `console` 장치를 둡니다. 다른 장치는 그대로 둡니다.\n'
     '2. **게스트 커널 인자**: 커널이 첫 번째 직렬 포트(`ttyS0`)로도 출력하도록 `console=ttyS0`(속도를 붙여 `console=ttyS0,115200` 도 됨)를 넣습니다. '
     '**지금 부팅**에 쓰이는 GRUB 설정의 모든 커널 줄과, 다음 `update-grub` 때도 남도록 그 원본 설정 둘 다에 넣습니다. 다른 인자와 줄은 그대로 둡니다.',
     '`<devices>` 안에 `<serial type=\'pty\'><target port=\'0\'/></serial>` 와 `<console type=\'pty\'><target type=\'serial\' port=\'0\'/></console>` 를 둡니다. '
     '지금 부팅에 쓰이는 설정은 /boot 파티션 안의 `grub/grub.cfg` 입니다(/boot 가 따로 있으니 그 파티션 안에서는 /grub/grub.cfg). '
     'update-grub 은 루트 파티션의 `/etc/default/grub` 에 있는 `GRUB_CMDLINE_LINUX` 를 모든 항목(복구 모드 포함)에 붙여 grub.cfg 를 다시 만듭니다.',
     f"cd {D}; cat ticket.txt; x=$(ls domains/*.xml); v=$(ls images/*.img); sfdisk -d $v\n"
     "sed -i \"s|^  </devices>|    <serial type='pty'>\\n      <target port='0'/>\\n    </serial>\\n    <console type='pty'>\\n      <target type='serial' port='0'/>\\n    </console>\\n  </devices>|\" $x\n"
     "grep -A6 '<serial' $x\n"
     "b=$(($(sfdisk -d $v | sed -n 's/.*1 : start= *\\([0-9]*\\),.*/\\1/p') * 512))\n"
     "r=$(($(sfdisk -d $v | sed -n 's/.*2 : start= *\\([0-9]*\\),.*/\\1/p') * 512))\n"
     "debugfs -R 'cat /grub/grub.cfg' \"$v?offset=$b\" > /tmp/grub.cfg\n"
     "sed -i 's|^\\(\\s*linux\\s.*\\)$|\\1 console=tty0 console=ttyS0,115200|' /tmp/grub.cfg; grep 'linux\\s' /tmp/grub.cfg\n"
     "debugfs -w -R 'rm /grub/grub.cfg' \"$v?offset=$b\"; debugfs -w -R 'write /tmp/grub.cfg /grub/grub.cfg' \"$v?offset=$b\"\n"
     "debugfs -R 'cat /etc/default/grub' \"$v?offset=$r\" > /tmp/grub.def\n"
     "sed -i 's|^GRUB_CMDLINE_LINUX=\"\\(.*\\)\"|GRUB_CMDLINE_LINUX=\"\\1 console=tty0 console=ttyS0,115200\"|; s|=\" |=\"|' /tmp/grub.def; grep CMDLINE /tmp/grub.def\n"
     "debugfs -w -R 'rm /etc/default/grub' \"$v?offset=$r\"; debugfs -w -R 'write /tmp/grub.def /etc/default/grub' \"$v?offset=$r\"\n"
     "e2fsck -fn \"$v?offset=$b\" && e2fsck -fn \"$v?offset=$r\"\n\n"
     "# console= 를 여러 번 주면 커널 메시지는 모두로 나가고, /dev/console(init 의 출력)은 마지막 것이 된다. tty0 를 앞에 두면 VNC 화면에도 계속 나온다\n"
     "# 게스트가 systemd 이고 ttyS0 장치가 있으면, 커널 인자의 console=ttyS0 을 보고 보통 그 포트에 로그인 프롬프트(serial-getty@ttyS0)를 띄운다\n"
     "# grub.cfg 만 고치면 다음 커널 업데이트 때 update-grub 이 /etc/default/grub 으로 다시 만들어 사라진다. GRUB 메뉴까지 직렬로 보려면 GRUB_TERMINAL=\"serial console\" 과 GRUB_SERIAL_COMMAND=\"serial --speed=115200\" 도 넣는다\n"
     "# XML 에 serial 이 없으면 virsh console 은 붙을 장치가 없다고 한다. 실제 서버에서는 virsh edit 로 넣고 VM 을 껐다 켜야 장치가 생긴다",
     py(G4),
     [chk('XML 에 pty 직렬 포트와 그것을 쓰는 콘솔이 있고 다른 장치는 그대로다', py(C4a)),
      chk('grub.cfg 의 모든 커널 줄에 console=ttyS0 이 있고 나머지는 그대로다', py(C4b)),
      chk('/etc/default/grub 의 GRUB_CMDLINE_LINUX 에도 들어 있고 파일시스템이 깨끗하다', py(C4c))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/vm
cat ticket.txt

# 볼륨마다 파티션이 시작하는 섹터를 본다
for v in pool/*.img; do sfdisk -d $v | grep start; done

# 파티션을 하나씩 열어 호스트 이름을 읽는다. 읽히지 않으면 같은 볼륨의 다른 파티션으로 해 본다
debugfs -R 'cat /etc/hostname' 'pool/vol-7ef630b74678.img?offset='$((45056 * 512))
debugfs -R 'cat /etc/hostname' 'pool/vol-7f04d8f9418d.img?offset='$((51200 * 512))
debugfs -R 'cat /etc/hostname' 'pool/vol-bbcb32b962cf.img?offset='$((4096 * 512))
debugfs -R 'cat /etc/hostname' 'pool/vol-c15733528b0d.img?offset='$((2048 * 512))

# 나온 이름의 VM 정의에 그 볼륨 경로를 적는다. 정의가 없는 VM 의 볼륨은 그냥 둔다
sed -i "s|source file='.*'|source file='/srv/vm/pool/vol-7f04d8f9418d.img'|" domains/log15.xml
sed -i "s|source file='.*'|source file='/srv/vm/pool/vol-bbcb32b962cf.img'|" domains/api38.xml
sed -i "s|source file='.*'|source file='/srv/vm/pool/vol-c15733528b0d.img'|" domains/app07.xml

# 파일시스템이 없는 파티션(BIOS 부팅용)이나 /boot 파티션을 열면 debugfs 가 아무것도 내놓지 않는다. 그래서 파티션마다 다 시도한다
# libguestfs 가 있는 서버라면 virt-cat -a 볼륨 /etc/hostname 이나 virt-inspector 가 같은 일을 한다. 둘 다 디스크를 읽기 전용으로 연다
# 실제 서버에서는 virsh edit VM 으로 고치고, 볼륨 이름에 VM 이름을 넣어 두면(예: web01-os.img) 이런 일이 없다''',
    2: EX + '''cd /srv/vm
cat ticket.txt

# 파티션 2 를 열어 보니 루트다. fstab 을 꺼낸다
sfdisk -d images/app15-os.img | grep start
debugfs -R 'ls /' 'images/app15-os.img?offset='$((51200 * 512))
debugfs -R 'cat /etc/fstab' 'images/app15-os.img?offset='$((51200 * 512)) > /tmp/fstab
cat /tmp/fstab

# /boot 파티션, 루트 파티션, 데이터 디스크의 UUID 를 차례로 본다
blkid -p -O $((2048 * 512)) images/app15-os.img
blkid -p -O $((51200 * 512)) images/app15-os.img
blkid -p images/app15-data.img

# 장치 이름을 그 UUID 로 바꾼다. 편집기로 고쳐도 된다
sed -i 's|^/dev/sda1|UUID=5e871887-f8ed-4a3d-9bfa-f3ef7dc71a4e|' /tmp/fstab
sed -i 's|^/dev/sda2|UUID=57d57ca5-a524-4273-a134-159e3e1b8093|' /tmp/fstab
sed -i 's|^/dev/sdb|UUID=649f1ee0-1925-42c7-ae14-a90ec6c64aa6|' /tmp/fstab
cat /tmp/fstab

# 옛 파일을 지우고 고친 파일을 넣은 뒤 파일시스템을 검사한다
debugfs -w -R 'rm /etc/fstab' 'images/app15-os.img?offset='$((51200 * 512))
debugfs -w -R 'write /tmp/fstab /etc/fstab' 'images/app15-os.img?offset='$((51200 * 512))
e2fsck -fn 'images/app15-os.img?offset='$((51200 * 512))

# 게스트의 장치 이름은 버스와 붙인 순서로 정해진다. sata·scsi 는 sdX, virtio-blk 는 vdX 다. 디스크를 하나 더 붙여도 순서가 바뀔 수 있다
# 루트는 grub.cfg 의 root=UUID= 로 이미 찾으므로 커널은 뜬다. 그 뒤 fstab 의 /dev/sd* 장치(nofail 이 없는 /boot 등)가 나타나지 않아 기다리다 emergency mode 로 떨어진다
# /dev/vda2 로 고쳐도 지금은 뜨지만, 다음에 버스나 디스크 순서가 바뀌면 또 깨진다. UUID 나 LABEL 이 안전하다
# libguestfs 가 있으면 virt-edit -a 이미지 /etc/fstab 으로 바로 고친다. 실제 서버에서는 VM 이 꺼져 있을 때만 이렇게 쓴다''',
    3: EX + '''cd /srv/vm
cat ticket.txt

# 두 번째 파티션이 루트다. 게스트의 passwd 에서 deploy 의 uid, gid, 홈을 본다
sfdisk -d images/bastion08.img | grep start
debugfs -R 'cat /etc/passwd' 'images/bastion08.img?offset='$((4096 * 512)) | grep ^deploy

# uid 1449, gid 1026, 홈 /srv/deploy 로 명령 파일을 쓴다
cat > /tmp/inject.txt <<'EOF'
mkdir /srv/deploy/.ssh
write /srv/vm/keys/deploy.pub /srv/deploy/.ssh/authorized_keys
sif /srv/deploy/.ssh mode 040700
sif /srv/deploy/.ssh uid 1449
sif /srv/deploy/.ssh gid 1026
sif /srv/deploy/.ssh/authorized_keys mode 0100600
sif /srv/deploy/.ssh/authorized_keys uid 1449
sif /srv/deploy/.ssh/authorized_keys gid 1026
EOF

debugfs -w -f /tmp/inject.txt 'images/bastion08.img?offset='$((4096 * 512))
debugfs -R 'ls -l /srv/deploy/.ssh' 'images/bastion08.img?offset='$((4096 * 512))
e2fsck -fn 'images/bastion08.img?offset='$((4096 * 512))

# 호스트에서 chown deploy 를 하면 호스트의 deploy(또는 그 이름이 없다는 오류)를 쓴다. 게스트 안의 이름은 게스트의 /etc/passwd 로 번호를 찾아 쓴다
# sshd 의 StrictModes(기본 yes)는 홈·.ssh·authorized_keys 를 그 사용자 말고 다른 사람이 쓸 수 있으면 키를 무시한다
# libguestfs 가 있으면 virt-customize -a 이미지 --ssh-inject deploy:file:keys/deploy.pub 가 이 일을 한다. SELinux 를 쓰는 게스트라면 그 뒤 --selinux-relabel 도 필요하다
# 클라우드 이미지라면 cloud-init 의 ssh_authorized_keys 로 첫 부팅에 넣는 편이 보통이다''',
    4: EX + '''cd /srv/vm
cat ticket.txt

# vi 로 정의를 열어 직렬 포트와 콘솔을 넣는다
```edit /srv/vm/domains/k8s-node31.xml
+    <serial type='pty'>
+      <target port='0'/>
+    </serial>
+    <console type='pty'>
+      <target type='serial' port='0'/>
+    </console>
   </devices>
```

# 파티션 1(/boot)의 grub.cfg 를 꺼내 linux 줄 끝마다 콘솔 인자를 붙이고 다시 넣는다
sfdisk -d images/k8s-node31.img | grep start
debugfs -R 'cat /grub/grub.cfg' 'images/k8s-node31.img?offset='$((2048 * 512)) > /tmp/grub.cfg
sed -i '/^\\s*linux\\s/s/$/ console=tty0 console=ttyS0,115200/' /tmp/grub.cfg
grep 'linux\\s' /tmp/grub.cfg
debugfs -w -R 'rm /grub/grub.cfg' 'images/k8s-node31.img?offset='$((2048 * 512))
debugfs -w -R 'write /tmp/grub.cfg /grub/grub.cfg' 'images/k8s-node31.img?offset='$((2048 * 512))

# 파티션 2(루트)의 /etc/default/grub 도 꺼내 vi 로 고친다. 따옴표 안에 있던 값은 그대로 두고 뒤에 console 두 개만 붙인다
debugfs -R 'cat /etc/default/grub' 'images/k8s-node31.img?offset='$((51200 * 512)) > /tmp/grub.def
```edit /tmp/grub.def
-GRUB_CMDLINE_LINUX="apparmor=1 security=apparmor"
+GRUB_CMDLINE_LINUX="apparmor=1 security=apparmor console=tty0 console=ttyS0,115200"
```

debugfs -w -R 'rm /etc/default/grub' 'images/k8s-node31.img?offset='$((51200 * 512))
debugfs -w -R 'write /tmp/grub.def /etc/default/grub' 'images/k8s-node31.img?offset='$((51200 * 512))

# 두 파티션 모두 깨진 곳이 없는지 본다
e2fsck -fn 'images/k8s-node31.img?offset='$((2048 * 512))
e2fsck -fn 'images/k8s-node31.img?offset='$((51200 * 512))

# console= 를 여러 번 주면 커널 메시지는 모두로 나가고, /dev/console(init 의 출력)은 마지막 것이 된다. tty0 를 앞에 두면 VNC 화면에도 계속 나온다
# 게스트가 systemd 이고 ttyS0 장치가 있으면, 커널 인자의 console=ttyS0 을 보고 보통 그 포트에 로그인 프롬프트(serial-getty@ttyS0)를 띄운다
# grub.cfg 만 고치면 다음 커널 업데이트 때 update-grub 이 /etc/default/grub 으로 다시 만들어 사라진다. GRUB 메뉴까지 직렬로 보려면 GRUB_TERMINAL="serial console" 과 GRUB_SERIAL_COMMAND="serial --speed=115200" 도 넣는다
# XML 에 serial 이 없으면 virsh console 은 붙을 장치가 없다고 한다. 실제 서버에서는 virsh edit 로 넣고 VM 을 껐다 켜야 장치가 생긴다''',
}, vi=[4])

if __name__ == '__main__':
    preview(b)
