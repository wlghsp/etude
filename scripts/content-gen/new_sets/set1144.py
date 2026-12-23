import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1144: 가상화 단원 48(가상화 기초) 실습 — 1138 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘". 단원 48 은 여전히 가상화에서 실습 비율이 가장 낮다.
# 주제: 도메인 XML 의 설정 하나가 게스트 안의 상태와 맞아야 하는 경우. 게스트 쪽 사실은 꺼진 디스크를 debugfs·dumpe2fs 로 읽어 정하고 XML 을 고친다.
#   1) 디스크 <serial> 로 게스트 fstab 의 /dev/disk/by-id/virtio-<serial> 이름 되살리기(어느 디스크인지는 dumpe2fs 의 Last mounted on)
#   2) <clock offset> 을 게스트가 하드웨어 시계를 읽는 방식(/etc/adjtime 의 UTC·LOCAL, 없으면 UTC, Windows 는 localtime)에 맞추기
#   3) 게스트 에이전트 채널(org.qemu.guest_agent.0)을 에이전트가 설치된 게스트에만 넣고, 설치 안 된 게스트(dpkg status 의 deinstall 포함) 가려내기
#   4) os/boot dev 대신 장치별 <boot order> 로 새 OS 디스크 먼저, 그다음 복구 ISO
# 비교한 세트: 단원 48 실습 600·602·603(cloud-init·seed ISO)·610·614·1014·1018·1108·1132·1138, 단원 72 의 1009(driver cache·io·discard,
#   startupPolicy, on_crash)·1010·1032·1033·1034·1036·1039·1043·1046(sysprep: machine-id·SSH 호스트 키·MAC 설정)·1047·583·584·601·604·605·609·611·612·613·624,
#   OpenStack 1092(hw_qemu_guest_agent 이미지 속성)·608, 리눅스 994(timedatectl set-local-rtc 개념). 겹치지 않게: qemu-img·디스크 형식·백킹 체인·네트워크·
#   CPU·메모리·sysprep·fstab UUID·SSH 키·직렬 콘솔·cloud-init 은 다루지 않는다. 겹침 grep(new_sets·migrations·02 스냅숏): by-id·Last mounted·<serial>·adjtime·
#   offset='·libosinfo·guest_agent·quiesce·<boot order·boot dev·하드웨어 시계·게스트 에이전트·부팅 순서 — <serial>(디스크)·by-id·Last mounted·adjtime·
#   clock offset·<boot order(실습) 는 없고, guest_agent 는 OpenStack 이미지 속성(1092·608)에만, <boot order 는 퀴즈 465 에만, boot dev 는 XML 배경으로만 나온다.
# 샌드박스 linux(etude-linux, lt-a 에서 확인): 마운트·루프 장치 없음. sfdisk·blkid·debugfs·dumpe2fs·e2fsck·mkfs.ext4(e2fsprogs 1.46.5)·python3 있음,
#   virsh·libvirt·xmllint·mkfs.vfat·genisoimage 없음. mkfs.ext4 -M 으로 적은 "Last mounted on" 을 dumpe2fs -h 가 보여 주고, dumpe2fs·debugfs 는
#   "이미지?offset=바이트" 로 파티션 안을 연다(확인함). libvirt 가 없으니 XML 은 python3(xml.etree)로 채점한다. libvirt 의 동작(오류 문구 등)은 문서 기준이라
#   글에서 단정하지 않는다. docker exec 의 umask 가 0 이라 setup 에서 022 로 맞춘다.
# 기대값은 /var/tmp/.lab_* (위협 모델 안). 생성·채점 파이썬은 base64 로 감싸 python3 - 로 돌린다.

D = '/srv/vm'


def py(src):
    return f"echo {base64.b64encode(src.encode()).decode()} | base64 -d | python3 -"


PRE = r'''import os, json, random, shutil, subprocess, glob, hashlib, uuid, tempfile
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
    src = tempfile.mkdtemp()
    for rel, body in sorted(tree.items()):
        full = src + rel
        if body is None:
            os.makedirs(full, exist_ok=True)
        else:
            os.makedirs(os.path.dirname(full), exist_ok=True); open(full, 'w').write(body)
    return src
def mkdisk(path, label, parts, mib=32):
    # parts: [(MiB 또는 None(나머지), 종류, {경로: 내용 또는 None(디렉터리)} 또는 None)] -> [{'off', 'uuid'}]
    open(path, 'wb').truncate(mib << 20)
    sc = f'label: {label}\n' + ''.join((f'size={s}MiB, ' if s else '') + f'type={t}\n' for s, t, _ in parts)
    sh('sfdisk', '-q', path, inp=sc)
    pt = json.loads(sh('sfdisk', '-J', path))['partitiontable']['partitions']
    out = []
    for (s, t, tree), p in zip(parts, pt):
        off = p['start'] * 512; u = None
        if tree is not None:
            src = tree_dir(tree)
            sh('mkfs.ext4', '-q', '-E', f'offset={off}', '-d', src, path, '%dk' % (p['size'] // 2))
            shutil.rmtree(src)
            u = sh('blkid', '-p', '-O', str(off), '-s', 'UUID', '-o', 'value', path).strip()
        out.append({'off': off, 'uuid': u})
    return out
def osrel(ver):
    return f'NAME="Ubuntu"\nVERSION_ID="{ver}"\nPRETTY_NAME="Ubuntu {ver} LTS"\nID=ubuntu\n'
def rootfs(host, ver, extra=None):
    t = {'/etc/hostname': host + '\n', '/etc/os-release': osrel(ver), '/etc/machine-id': uuid.uuid4().hex + '\n',
         '/home': None, '/var/log': None, '/tmp': None}
    t.update(extra or {})
    return t
OSID = {'20.04': 'http://ubuntu.com/ubuntu/20.04', '22.04': 'http://ubuntu.com/ubuntu/22.04', '24.04': 'http://ubuntu.com/ubuntu/24.04',
        'win': 'http://microsoft.com/win/2k22'}
def dom(name, disks, osid, offset='utc', boots=('hd',), extra=''):
    # disks: [{'path', 'tgt', 'bus', 'dev'('disk'|'cdrom')}]
    out = ["<domain type='kvm'>", f"  <name>{name}</name>", f"  <uuid>{uuid.uuid4()}</uuid>",
           "  <metadata>", "    <libosinfo:libosinfo xmlns:libosinfo='http://libosinfo.org/xmlns/libvirt/domain/1.0'>",
           f"      <libosinfo:os id='{osid}'/>", "    </libosinfo:libosinfo>", "  </metadata>",
           f"  <memory unit='KiB'>{random.choice([2048, 4096, 8192]) * 1024}</memory>", f"  <vcpu placement='static'>{random.choice([2, 4])}</vcpu>",
           "  <os>", "    <type arch='x86_64' machine='pc-q35-6.2'>hvm</type>"] + [f"    <boot dev='{d}'/>" for d in boots] + ["  </os>",
           "  <features>", "    <acpi/>", "    <apic/>", "  </features>",
           f"  <clock offset='{offset}'>", "    <timer name='rtc' tickpolicy='catchup'/>", "    <timer name='pit' tickpolicy='delay'/>",
           "    <timer name='hpet' present='no'/>"] + (["    <timer name='hypervclock' present='yes'/>"] if 'microsoft' in osid else []) + [
           "  </clock>", "  <devices>", "    <emulator>/usr/bin/qemu-system-x86_64</emulator>"]
    for d in disks:
        dv = d.get('dev', 'disk')
        out += [f"    <disk type='file' device='{dv}'>", "      <driver name='qemu' type='raw'/>", f"      <source file='{d['path']}'/>",
                f"      <target dev='{d['tgt']}' bus='{d['bus']}'/>"] + (["      <readonly/>"] if dv == 'cdrom' else []) + ["    </disk>"]
    mac = '52:54:00:%02x:%02x:%02x' % tuple(random.randrange(256) for _ in range(3))
    out += ["    <interface type='network'>", f"      <mac address='{mac}'/>", "      <source network='default'/>",
            "      <model type='virtio'/>", "    </interface>"]
    out += [extra] if extra else []
    out += ["  </devices>", "</domain>", ""]
    return '\n'.join(out)
def canon(p, drop=None):
    r = ET.parse(p).getroot()
    for e in r.iter():
        e.text = (e.text or '').strip(); e.tail = ''
    if drop:
        drop(r)
    return ET.tostring(r).decode()
'''

# 채점 쪽 공통
CK = r'''import json, sys, os, subprocess, hashlib, xml.etree.ElementTree as ET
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
'''

b = SetBuilder(1144, 'VM 설정을 게스트에 맞추기: 디스크 serial 로 by-id 되살리기, 게스트에 맞는 시계, 에이전트가 있는 VM 에만 채널, 장치별 부팅 순서',
               '도메인 XML 의 설정 가운데 게스트 안의 상태와 맞아야 하는 것들을 다룹니다. 꺼진 VM 의 디스크를 dumpe2fs·debugfs 로 읽어 게스트 쪽 사실을 확인하고, '
               '그에 맞게 디스크 serial, 시계(clock offset), 게스트 에이전트 채널, 장치별 부팅 순서를 고칩니다.',
               'linux', '가상화', 48, 0, '🧭',
               [{"title": "libvirt: Domain XML — Hard drives, floppy disks, CDROMs (serial, boot order)", "url": "https://libvirt.org/formatdomain.html#hard-drives-floppy-disks-cdroms"},
                {"title": "libvirt: Domain XML — Time keeping", "url": "https://libvirt.org/formatdomain.html#time-keeping"},
                {"title": "libvirt: Domain XML — Channel (guest agent)", "url": "https://libvirt.org/formatdomain.html#channel"},
                {"title": "libvirt: Domain XML — BIOS bootloader", "url": "https://libvirt.org/formatdomain.html#bios-bootloader"},
                {"title": "hwclock(8) — The Adjtime File", "url": "https://man7.org/linux/man-pages/man8/hwclock.8.html"},
                {"title": "dumpe2fs(8)", "url": "https://man7.org/linux/man-pages/man8/dumpe2fs.8.html"}], 1144)
b.use_case = 'VM 을 새로 정의하거나 옮긴 뒤 디스크가 안 붙고, 시계가 몇 시간 어긋나고, 백업이 에이전트 오류로 멈추고, 엉뚱한 디스크로 부팅될 때 XML 과 게스트를 맞춰 바로잡을 수 있어요.'

# ---------------------------------------------------------------- 1 디스크 serial 로 by-id 되살리기
G1 = PRE + r'''
vm = 'pg%02d' % random.randrange(1, 40)
mps = ['/var/lib/postgresql', '/srv/pgwal', '/srv/pgbackup']
tags = ['pgdata', 'pgwal', 'pgbak']
serials = ['%s-%s' % (t, uuid.uuid4().hex[:6]) for t in tags]
files = {'/var/lib/postgresql': {'/16/main/PG_VERSION': '16\n'}, '/srv/pgwal': {'/000000010000000000000001': 'wal\n'},
         '/srv/pgbackup': {'/base-%d.tar' % random.randrange(100, 999): 'tar\n'}}
order = [0, 1, 2]
while order == [0, 1, 2]:
    random.shuffle(order)
dpaths = []
for i, k in enumerate(order):
    p = f'{D}/images/{vm}-data{i + 1}.img'
    open(p, 'wb').truncate(16 << 20)
    src = tree_dir(files[mps[k]])
    sh('mkfs.ext4', '-q', '-M', mps[k], '-d', src, p); shutil.rmtree(src)
    dpaths.append((p, k))
osd = f'{D}/images/{vm}-os.img'
fst = ['# /etc/fstab: static file system information.', '# 데이터 디스크는 VM 의 디스크 serial 로 찾는다(새 디스크도 같은 규칙)']
fst.append(f'UUID=ROOT\t/\text4\terrors=remount-ro\t0\t1')
for k in range(3):
    fst.append(f'/dev/disk/by-id/virtio-{serials[k]}\t{mps[k]}\text4\tdefaults,nofail,noatime\t0\t2')
fst.append('')
# 루트 UUID 는 파일시스템을 만든 뒤에야 알 수 있어 fstab 을 다시 써 넣는다
tmp = '\n'.join(fst)
pp = mkdisk(osd, 'dos', [(None, 'L', rootfs(vm, '22.04', {'/etc/fstab': tmp, '/var/lib/postgresql': None, '/srv/pgwal': None, '/srv/pgbackup': None}))])
ru = pp[0]['uuid']
fixed = tmp.replace('UUID=ROOT', 'UUID=' + ru)
open('/tmp/.f', 'w').write(fixed)
subprocess.run(['debugfs', '-w', '-R', 'rm /etc/fstab', f"{osd}?offset={pp[0]['off']}"], capture_output=True)
subprocess.run(['debugfs', '-w', '-R', 'write /tmp/.f /etc/fstab', f"{osd}?offset={pp[0]['off']}"], capture_output=True)
os.remove('/tmp/.f')
disks = [{'path': osd, 'tgt': 'vda', 'bus': 'virtio'}] + [{'path': p, 'tgt': 'vd' + 'bcd'[i], 'bus': 'virtio'} for i, (p, k) in enumerate(dpaths)]
x = f'{D}/domains/{vm}.xml'
open(x, 'w').write(dom(vm, disks, OSID['22.04']))
open(D + '/ticket.txt', 'w').write(
    f'VM {vm}: 새 호스트로 옮기면서 XML 을 템플릿으로 다시 만들었다. 부팅은 되지만 DB 데이터 디스크 세 개가 하나도 마운트되지 않음\n'
    '게스트 fstab 은 데이터 디스크를 /dev/disk/by-id/virtio-<serial> 로 찾는다. 예전 XML 은 남아 있지 않음\n'
    '게스트 쪽은 다른 VM 들과 같은 규칙이라 그대로 두고, VM 정의를 맞출 것\n')
want = {p: serials[k] for p, k in dpaths}
json.dump({'x': x, 'want': want, 'osd': osd, 'md5': {p: md5(p) for p in [osd] + [p for p, _ in dpaths]}, 'canon': canon(x)},
          open('/var/tmp/.lab_s1', 'w'))
'''
C1a = CK + r'''
s = json.load(open('/var/tmp/.lab_s1'))
try:
    got = {}
    for d in ET.parse(s['x']).getroot().iter('disk'):
        sr = d.findall('serial')
        got[d.find('source').get('file')] = sr[0].text.strip() if len(sr) == 1 and sr[0].text else None
except Exception:
    sys.exit(1)
sys.exit(0 if all(got.get(p) == v for p, v in s['want'].items()) else 1)
'''
C1b = CK + r'''
s = json.load(open('/var/tmp/.lab_s1'))
def drop(r):
    for d in r.iter('disk'):
        src = d.find('source')
        if src is not None and src.get('file') in s['want']:
            for e in d.findall('serial'):
                d.remove(e)
try:
    ok = canon(s['x'], drop) == s['canon']
except Exception:
    sys.exit(1)
sys.exit(0 if ok and md5ok(s['md5']) else 1)
'''

b.nt('템플릿으로 다시 만든 VM 에 데이터 디스크가 안 붙는다',
     f'`{D}/ticket.txt` 를 읽으세요. VM 정의는 `{D}/domains/`, 디스크는 `{D}/images/` 에 있습니다(`*-os.img` 는 파티션 하나짜리 운영체제 디스크, '
     '`*-data*.img` 는 파티션 없이 통째로 ext4 인 데이터 디스크). 게스트의 `/etc/fstab` 은 데이터 디스크를 `/dev/disk/by-id/virtio-<serial>` 이름으로 찾는데, '
     '다시 만든 XML 의 디스크에는 serial 이 없어 게스트에 그 이름이 생기지 않습니다.\n\n'
     '각 데이터 디스크의 `<disk>` 에 `<serial>` 을 넣어, 게스트 fstab 의 각 줄이 **원래 그 자리에 마운트되던 디스크**를 찾게 하세요.\n\n'
     '- 게스트 fstab 과 디스크 이미지는 고치지 않습니다\n'
     '- XML 의 다른 부분(디스크 순서, target 이름 포함)은 그대로 둡니다. 이 실습 장비에서는 마운트를 할 수 없습니다',
     'virtio-blk 디스크의 `<serial>값</serial>` 은 게스트에서 보통 udev 가 `/dev/disk/by-id/virtio-값` 링크로 만듭니다(QEMU 의 virtio-blk serial 은 보통 20바이트까지 쓰입니다). '
     '어느 이미지가 어느 자리에 마운트되던 것인지는 ext4 슈퍼블록이 기억합니다. `dumpe2fs -h 이미지` 의 `Last mounted on` 을 보세요. '
     '게스트 fstab 은 `sfdisk -d` 로 파티션 시작 섹터를 보고 `debugfs -R "cat /etc/fstab" "이미지?offset=바이트"` 로 읽습니다.',
     f"cd {D}; cat ticket.txt; x=$(ls domains/*.xml); os=$(ls images/*-os.img); grep -A3 '<disk' $x\n"
     "o=$(($(sfdisk -d $os | sed -n 's/.*1 : start= *\\([0-9]*\\),.*/\\1/p') * 512))\n"
     "debugfs -R 'cat /etc/fstab' \"$os?offset=$o\" 2>/dev/null | grep by-id | tee /tmp/byid.txt\n"
     "for d in images/*-data*.img; do echo \"$PWD/$d $(dumpe2fs -h $d 2>/dev/null | sed -n 's/^Last mounted on: *//p')\"; done | tee /tmp/lm.txt\n"
     "while read dev mp rest; do\n"
     "  s=${dev#/dev/disk/by-id/virtio-}; f=$(awk -v m=\"$mp\" '$2 == m {print $1}' /tmp/lm.txt)\n"
     "  echo \"$f <- $s\"; sed -i \"\\\\|<source file='$f'/>|a\\\\      <serial>$s</serial>\" $x\n"
     "done < /tmp/byid.txt\n"
     "grep -B1 -A2 '<serial' $x\n\n"
     "# 디스크 순서(vdb·vdc·vdd)는 붙이는 순서에 따라 바뀔 수 있어 데이터 디스크를 /dev/vdX 로 적으면 위험하다. 이 게스트는 serial 로 찾게 해 두었는데, XML 을 다시 만들며 serial 이 빠졌다\n"
     "# Last mounted on 은 ext4 가 마운트된 뒤 처음 파일을 열 때 슈퍼블록에 적어 두는 경로다. 디스크 내용(debugfs -R 'ls /' 이미지)으로도 확인할 수 있다\n"
     "# scsi 버스 디스크는 by-id 이름의 모양이 달라지고(scsi-0QEMU_QEMU_HARDDISK_<serial> 처럼), 버스를 바꾸면 fstab 의 by-id 이름도 같이 바꿔야 한다\n"
     "# 실제 서버에서는 virsh edit 로 넣고 VM 을 껐다 켠다. 이미지 이름에 용도를 넣어 두거나 XML 을 백업해 두면 이런 추적이 필요 없다",
     py(G1),
     [chk('데이터 디스크마다 원래 자리에 맞는 serial 이 있다', py(C1a)),
      chk('XML 의 다른 부분과 디스크 이미지는 그대로다', py(C1b))])

# ---------------------------------------------------------------- 2 게스트에 맞는 시계
G2 = PRE + r'''
names = random.sample(['erp', 'ad', 'file', 'hr', 'mail', 'build', 'scan', 'print'], 4)
kinds = ['win', 'utc', 'local', 'none']
random.shuffle(kinds)
want = {'win': 'localtime', 'utc': 'utc', 'local': 'localtime', 'none': 'utc'}
while True:
    cur = {k: random.choice(['utc', 'localtime']) for k in kinds}
    wrong = sum(cur[k] != want[k] for k in kinds)
    if 2 <= wrong <= 3:
        break
exp, md, can = {}, {}, {}
for n0, k in zip(names, kinds):
    vm = '%s%02d' % (n0, random.randrange(1, 40))
    img = f'{D}/images/{vm}.img'
    if k == 'win':
        mkdisk(img, 'dos', [(None, '7', None)])
        osid = OSID['win']
    else:
        ver = random.choice(['20.04', '22.04', '24.04'])
        extra = {}
        if k != 'none':
            extra['/etc/adjtime'] = '0.000000 %d 0.000000\n%d\n%s\n' % (random.randrange(1600000000, 1750000000), random.randrange(1600000000, 1750000000),
                                                                       'UTC' if k == 'utc' else 'LOCAL')
        mkdisk(img, 'gpt', [(1, BIOS, None), (None, 'L', rootfs(vm, ver, extra))])
        osid = OSID[ver]
    x = f'{D}/domains/{vm}.xml'
    open(x, 'w').write(dom(vm, [{'path': img, 'tgt': 'vda' if k != 'win' else 'sda', 'bus': 'virtio' if k != 'win' else 'sata'}], osid, cur[k]))
    exp[x] = want[k]; md[img] = md5(img)
    def drop(r):
        r.find('clock').attrib.pop('offset', None)
    can[x] = canon(x, drop)
open(D + '/ticket.txt', 'w').write(
    '부팅 직후 시각이 몇 시간씩 어긋난 VM 들이 있다. NTP 가 맞춰 주기 전까지 로그 시각이 틀리고, 인증서 검사가 실패한 적도 있음\n'
    'VM 마다 <clock offset> 이 게스트가 하드웨어 시계를 읽는 방식과 맞는지 보고 맞출 것. 게스트 안은 건드리지 말 것\n')
json.dump({'exp': exp, 'md5': md, 'canon': can}, open('/var/tmp/.lab_s2', 'w'))
'''
C2a = CK + r'''
s = json.load(open('/var/tmp/.lab_s2'))
try:
    ok = all(ET.parse(x).getroot().find('clock').get('offset') == w for x, w in s['exp'].items())
except Exception:
    sys.exit(1)
sys.exit(0 if ok else 1)
'''
C2b = CK + r'''
s = json.load(open('/var/tmp/.lab_s2'))
def drop(r):
    r.find('clock').attrib.pop('offset', None)
try:
    ok = all(canon(x, drop) == c for x, c in s['canon'].items())
except Exception:
    sys.exit(1)
sys.exit(0 if ok and md5ok(s['md5']) else 1)
'''

b.nt('VM 마다 시계를 게스트에 맞추기',
     f'`{D}/ticket.txt` 를 읽으세요. VM 정의는 `{D}/domains/`, 디스크는 `{D}/images/` 에 있습니다. 하이퍼바이저는 `<clock offset>` 에 따라 '
     'VM 의 하드웨어 시계(RTC)를 UTC 로(`utc`) 또는 호스트의 현지 시각으로(`localtime`) 맞춰 줍니다. 게스트가 RTC 를 읽는 방식과 다르면 부팅 직후 시각이 '
     '시간대만큼 어긋납니다.\n\n'
     '각 VM 의 `<clock offset>` 을 **그 게스트가 RTC 를 읽는 방식**에 맞추세요.\n\n'
     '- `<clock>` 안의 `<timer>` 들과 XML 의 다른 부분은 그대로 둡니다\n'
     '- 게스트 디스크는 고치지 않습니다',
     '게스트 OS 가 무엇인지는 XML 의 `<metadata>` 에 있는 libosinfo 의 os id 로 알 수 있습니다. Windows 는 기본으로 RTC 를 현지 시각으로 읽습니다. '
     '리눅스는 `/etc/adjtime` 의 세 번째 줄(`UTC` 또는 `LOCAL`)대로 읽고, 이 파일이 없으면 UTC 로 봅니다. '
     '리눅스 게스트의 디스크는 GPT 의 첫 파티션이 파일시스템 없는 BIOS 부팅용이니, `sfdisk -d` 로 루트 파티션의 시작 섹터를 보고 '
     '`debugfs -R "cat /etc/adjtime" "이미지?offset=바이트"` 로 읽습니다.',
     f"cd {D}; cat ticket.txt\n"
     "for x in domains/*.xml; do\n"
     "  n=$(basename $x .xml); v=$(sed -n \"s/.*<source file='\\([^']*\\)'.*/\\1/p\" $x)\n"
     "  echo \"== $n $(grep -o \"os id='[^']*'\" $x) $(grep -o \"clock offset='[a-z]*'\" $x)\"\n"
     "  if grep -q 'microsoft.com/win' $x; then want=localtime\n"
     "  else\n"
     "    want=utc\n"
     "    for s in $(sfdisk -d $v | sed -n 's/.*start= *\\([0-9]*\\),.*/\\1/p'); do\n"
     "      t=$(debugfs -R 'cat /etc/adjtime' \"$v?offset=$((s * 512))\" 2>/dev/null | sed -n 3p)\n"
     "      [ -n \"$t\" ] && echo \"   adjtime: $t\"; [ \"$t\" = LOCAL ] && want=localtime\n"
     "    done\n"
     "  fi\n"
     "  echo \"   -> $want\"; sed -i \"s/<clock offset='[a-z]*'/<clock offset='$want'/\" $x\n"
     "done\n"
     "grep -H '<clock' domains/*.xml\n\n"
     "# /etc/adjtime 이 LOCAL 인 리눅스는 보통 Windows 와 같이 쓰던 PC 를 VM 으로 옮긴(P2V) 경우다. timedatectl 의 'RTC in local TZ' 도 이 값을 보여 준다\n"
     "# 게스트를 UTC 로 바꾸는 방법(timedatectl set-local-rtc 0, Windows 의 RealTimeIsUniversal 레지스트리)도 있지만 여기서는 게스트를 그대로 두고 VM 쪽을 맞춘다\n"
     "# 호스트 시간대가 UTC 라면 utc 와 localtime 의 차이가 드러나지 않는다. 시간대가 다른 호스트로 옮긴 뒤에야 어긋나기 시작할 수 있다\n"
     "# 실제 서버에서는 virsh edit 로 고치고 VM 을 껐다 켠다. 부팅 뒤에는 NTP(chrony)나 게스트 에이전트(virsh domtime --sync)가 시계를 맞춘다",
     py(G2),
     [chk('VM 마다 clock offset 이 게스트에 맞다', py(C2a)),
      chk('timer 와 XML 의 다른 부분, 디스크는 그대로다', py(C2b))])

# ---------------------------------------------------------------- 3 에이전트가 있는 VM 에만 채널
G3 = PRE + r'''
BASE = [('openssh-server', 'install ok installed', '1:8.9p1-3ubuntu0.10'), ('cron', 'install ok installed', '3.0pl1-137ubuntu3'),
        ('spice-vdagent', 'install ok installed', '0.22.1-1')]
def status(entries):
    out = []
    for p, st, v in entries:
        out += [f'Package: {p}', f'Status: {st}', 'Priority: optional', 'Architecture: amd64', f'Version: {v}', 'Description: package', '']
    return '\n'.join(out)
CH = "    <channel type='unix'>\n      <target type='virtio' name='org.qemu.guest_agent.0'/>\n    </channel>"
SP = "    <channel type='spicevmc'>\n      <target type='virtio' name='com.redhat.spice.0'/>\n    </channel>"
# 종류: (에이전트 상태, 지금 XML 에 에이전트 채널이 있나)
kinds = [('installed', False), ('installed', False), ('installed', True), ('removed', True), ('absent', False)]
random.shuffle(kinds)
names = random.sample(['web', 'db', 'cache', 'queue', 'auth', 'search', 'git', 'ldap'], 5)
exp_ch, need, md, can, xs = [], [], {}, {}, {}
for n0, (ag, has) in zip(names, kinds):
    vm = '%s%02d' % (n0, random.randrange(1, 40))
    ent = list(BASE)
    if ag == 'installed':
        ent.append(('qemu-guest-agent', 'install ok installed', '1:6.2+dfsg-2ubuntu6.%d' % random.randrange(10, 30)))
    elif ag == 'removed':
        ent.append(('qemu-guest-agent', 'deinstall ok config-files', '1:6.2+dfsg-2ubuntu6.%d' % random.randrange(10, 30)))
    random.shuffle(ent)
    img = f'{D}/images/{vm}.img'
    mkdisk(img, 'gpt', [(1, BIOS, None), (None, 'L', rootfs(vm, '22.04', {'/var/lib/dpkg/status': status(ent)}))])
    extra = SP + ('\n' + CH if has else '')
    x = f'{D}/domains/{vm}.xml'
    open(x, 'w').write(dom(vm, [{'path': img, 'tgt': 'vda', 'bus': 'virtio'}], OSID['22.04'], extra=extra))
    md[img] = md5(img); xs[x] = vm
    if ag == 'installed':
        exp_ch.append(x)
        def drop(r):
            dv = r.find('devices')
            for e in list(dv):
                t = e.find('target')
                if e.tag == 'channel' and t is not None and t.get('name') == 'org.qemu.guest_agent.0':
                    dv.remove(e)
        can[x] = canon(x, drop)
    else:
        need.append(vm); can[x] = canon(x)
open(D + '/ticket.txt', 'w').write(
    '야간 백업이 몇 VM 에서 실패: 디스크 스냅숏 전에 게스트 파일시스템을 얼리려고(--quiesce) 게스트 에이전트를 부르는데 응답이 없다고 함\n'
    'VM 쪽 정의를 맞출 수 있는 것은 맞추고, 게스트 안에 에이전트를 설치해야 하는 VM 은 목록으로 넘겨 줄 것(이름만, 한 줄에 하나)\n')
json.dump({'ch': exp_ch, 'need': sorted(need), 'md5': md, 'canon': can}, open('/var/tmp/.lab_s3', 'w'))
'''
C3a = CK + r'''
s = json.load(open('/var/tmp/.lab_s3'))
try:
    for x in s['ch']:
        n = 0
        for e in ET.parse(x).getroot().find('devices').findall('channel'):
            t = e.find('target')
            if t is not None and t.get('name') == 'org.qemu.guest_agent.0':
                if e.get('type') != 'unix' or t.get('type') != 'virtio':
                    sys.exit(1)
                n += 1
        if n != 1:
            sys.exit(1)
except Exception:
    sys.exit(1)
'''
C3b = CK + r'''
s = json.load(open('/var/tmp/.lab_s3'))
try:
    got = sorted(l.strip() for l in open('/srv/vm/need-agent.txt') if l.strip())
except OSError:
    sys.exit(1)
sys.exit(0 if got == s['need'] else 1)
'''
C3c = CK + r'''
s = json.load(open('/var/tmp/.lab_s3'))
def drop(r):
    dv = r.find('devices')
    for e in list(dv):
        t = e.find('target')
        if e.tag == 'channel' and t is not None and t.get('name') == 'org.qemu.guest_agent.0':
            dv.remove(e)
try:
    ok = all(canon(x, drop if x in s['ch'] else None) == c for x, c in s['canon'].items())
except Exception:
    sys.exit(1)
sys.exit(0 if ok and md5ok(s['md5']) else 1)
'''

b.nt('--quiesce 백업이 실패하는 VM 가려내기',
     f'`{D}/ticket.txt` 를 읽으세요. VM 정의는 `{D}/domains/`, 디스크는 `{D}/images/` 에 있습니다(모두 우분투, GPT 의 첫 파티션은 파일시스템 없는 BIOS 부팅용). '
     '게스트 에이전트가 응답하려면 **VM 에 에이전트용 virtio 채널**이 있고 **게스트 안에 qemu-guest-agent 가 설치**되어 있어야 합니다.\n\n'
     '1. 게스트에 qemu-guest-agent 가 **설치되어 있는** VM 에는 에이전트 채널이 꼭 하나 있게 하세요: '
     '`<channel type=\'unix\'>` 안에 `<target type=\'virtio\' name=\'org.qemu.guest_agent.0\'/>`. 이미 있으면 그대로 둡니다.\n'
     f'2. 게스트에 에이전트가 **설치되어 있지 않은** VM 의 이름을 `{D}/need-agent.txt` 에 한 줄에 하나씩 적으세요. 이 VM 들의 XML 은 건드리지 않습니다.\n\n'
     '다른 장치(spice 채널 포함)와 디스크는 그대로 둡니다.',
     '설치 여부는 게스트의 `/var/lib/dpkg/status` 에서 `Package: qemu-guest-agent` 항목의 `Status:` 줄로 봅니다. `install ok installed` 만 설치된 상태입니다. '
     '`deinstall ok config-files` 는 패키지를 지우고(remove) 설정 파일만 남은 상태라 실행 파일이 없습니다. '
     '`debugfs -R "cat /var/lib/dpkg/status" "이미지?offset=바이트"` 로 꺼내 읽습니다. `com.redhat.spice.0` 채널은 SPICE 용(spice-vdagent)이라 이 일과 상관없습니다.',
     f"cd {D}; cat ticket.txt; : > need-agent.txt\n"
     "for x in domains/*.xml; do\n"
     "  n=$(basename $x .xml); v=$(sed -n \"s/.*<source file='\\([^']*\\)'.*/\\1/p\" $x); st=''\n"
     "  for s in $(sfdisk -d $v | sed -n 's/.*start= *\\([0-9]*\\),.*/\\1/p'); do\n"
     "    st=\"$st$(debugfs -R 'cat /var/lib/dpkg/status' \"$v?offset=$((s * 512))\" 2>/dev/null |\n"
     "      awk '/^Package: /{p = $2} /^Status: / && p == \"qemu-guest-agent\" {print $2, $3, $4}')\"\n"
     "  done\n"
     "  echo \"$n: agent=[$st] channel=$(grep -c 'org.qemu.guest_agent.0' $x)\"\n"
     "  if [ \"$st\" = 'install ok installed' ]; then\n"
     "    grep -q 'org.qemu.guest_agent.0' $x || sed -i \"s|^  </devices>|    <channel type='unix'>\\n      <target type='virtio' name='org.qemu.guest_agent.0'/>\\n    </channel>\\n  </devices>|\" $x\n"
     "  else\n"
     "    echo $n >> need-agent.txt\n"
     "  fi\n"
     "done\n"
     "cat need-agent.txt; grep -c 'org.qemu.guest_agent.0' domains/*.xml\n\n"
     "# 채널에 <source path> 를 적지 않으면 libvirt 가 VM 마다 소켓 경로를 정해 준다. 버전에 따라 다르지만 보통 VM 을 껐다 켜야 장치가 생긴다\n"
     "# 채널만 있고 게스트에 에이전트가 없으면(지웠거나 설치하지 않음) virsh qemu-agent-command·domfsfreeze·--quiesce 가 응답 없음으로 실패한다\n"
     "# 게스트에 설치한 뒤에는 systemctl status qemu-guest-agent 로 돌고 있는지 본다. 이 서비스는 보통 virtio 채널 장치가 나타나야 시작된다\n"
     "# 백업 쪽에서는 virsh qemu-agent-command VM '{\"execute\":\"guest-ping\"}' 로 먼저 에이전트가 응답하는지 확인하고 --quiesce 를 쓰면 실패 원인이 분명해진다",
     py(G3),
     [chk('에이전트가 설치된 VM 마다 에이전트 채널이 하나 있다', py(C3a)),
      chk('need-agent.txt 에 에이전트가 없는 VM 이 모두, 그것만 있다', py(C3b)),
      chk('다른 장치와 에이전트 없는 VM 의 XML, 디스크는 그대로다', py(C3c))])

# ---------------------------------------------------------------- 4 장치별 부팅 순서
G4 = PRE + r'''
vm = 'web%02d' % random.randrange(1, 40)
old_ver = random.choice(['18.04', '20.04', '22.04'])
OSID['18.04'] = 'http://ubuntu.com/ubuntu/18.04'
vols = ['vol-' + uuid.uuid4().hex[:10] for _ in range(2)]
old, new = [f'{D}/images/{v}.img' for v in vols]
mkdisk(old, 'gpt', [(1, BIOS, None), (None, 'L', rootfs(vm, old_ver, {'/srv/www/index.html': 'old\n'}))])
mkdisk(new, 'gpt', [(1, BIOS, None), (None, 'L', rootfs(vm, '24.04', {'/srv/www': None}))])
os.makedirs(D + '/iso')
iso = f'{D}/iso/ubuntu-24.04-live-server-amd64.iso'
open(iso, 'wb').truncate(4 << 20)
# 어느 target 이 새 디스크인지는 섞는다(이름·위치로 짐작하지 못하게)
hd = [old, new]; random.shuffle(hd)
disks = [{'path': hd[0], 'tgt': 'vda', 'bus': 'virtio'}, {'path': hd[1], 'tgt': 'vdb', 'bus': 'virtio'},
         {'path': iso, 'tgt': 'sda', 'bus': 'sata', 'dev': 'cdrom'}]
x = f'{D}/domains/{vm}.xml'
open(x, 'w').write(dom(vm, disks, OSID['24.04'], boots=('hd', 'cdrom')))
open(D + '/ticket.txt', 'w').write(
    f'VM {vm}: 운영체제를 새 디스크에 24.04 로 새로 설치했다. 옛 디스크({old_ver})는 데이터를 옮기려고 그대로 붙여 둠(target 이름은 바꾸지 말 것, 게스트 스크립트가 씀)\n'
    '그런데 켜면 늘 옛 디스크의 시스템으로 뜬다. 새 디스크로 뜨게 하고, 새 디스크가 안 뜨는 날에는 붙여 둔 설치 ISO(복구 모드)로 뜨게 할 것\n'
    '옛 디스크로는 부팅하지 않게 할 것\n')
def drop(r):
    o = r.find('os')
    for e in o.findall('boot'):
        o.remove(e)
    for d in r.iter('disk'):
        for e in d.findall('boot'):
            d.remove(e)
json.dump({'x': x, 'old': old, 'new': new, 'iso': iso, 'md5': {p: md5(p) for p in (old, new, iso)}, 'canon': canon(x, drop)},
          open('/var/tmp/.lab_s4', 'w'))
'''
C4_HEAD = CK + r'''
s = json.load(open('/var/tmp/.lab_s4'))
def orders(r):
    out = {}
    for d in r.iter('disk'):
        bs = d.findall('boot')
        out[d.find('source').get('file')] = [b.get('order') for b in bs]
    return out
'''
C4a = C4_HEAD + r'''
try:
    r = ET.parse(s['x']).getroot()
    o = orders(r)
    ok = o.get(s['new']) == ['1'] and o.get(s['iso']) == ['2'] and o.get(s['old']) == [] and not r.find('os').findall('boot')
    ok = ok and not [e for e in r.iter('boot') if e not in [b for d in r.iter('disk') for b in d.findall('boot')]]
except Exception:
    sys.exit(1)
sys.exit(0 if ok else 1)
'''
C4b = C4_HEAD + r'''
def drop(r):
    o = r.find('os')
    for e in o.findall('boot'):
        o.remove(e)
    for d in r.iter('disk'):
        for e in d.findall('boot'):
            d.remove(e)
try:
    ok = canon(s['x'], drop) == s['canon']
except Exception:
    sys.exit(1)
sys.exit(0 if ok and md5ok(s['md5']) else 1)
'''

b.nt('새 OS 디스크로 부팅하게 장치별 부팅 순서 정하기',
     f'`{D}/ticket.txt` 를 읽으세요. VM 정의는 `{D}/domains/`, 디스크는 `{D}/images/`, 설치 ISO 는 `{D}/iso/` 에 있습니다. '
     '지금 XML 은 `<os>` 안의 `<boot dev=\'hd\'/>` 로 "하드 디스크 먼저"만 정해 두어, 디스크가 둘일 때 어느 디스크로 뜰지는 펌웨어에 맡겨집니다.\n\n'
     '장치마다 부팅 순서를 정하세요.\n\n'
     '- 새로 설치한 OS 디스크가 1번, 설치 ISO(CD-ROM)가 2번\n'
     '- 옛 디스크에는 부팅 순서를 주지 않습니다(부팅 장치에서 빠짐)\n'
     '- `<os>` 의 `<boot dev>` 는 장치별 순서와 함께 쓸 수 없다고 libvirt 문서가 설명하니 지웁니다\n'
     '- target 이름(vda·vdb·sda)과 XML 의 다른 부분, 디스크·ISO 파일은 그대로 둡니다',
     '장치별 순서는 해당 `<disk>` 안에 `<boot order=\'1\'/>` 처럼 넣습니다. 어느 볼륨이 새로 설치한 디스크인지는 이름으로 알 수 없으니 게스트 안을 봅니다. '
     '두 디스크 모두 GPT 의 첫 파티션이 BIOS 부팅용이고 두 번째가 루트입니다. `sfdisk -d` 로 시작 섹터를 보고 '
     '`debugfs -R "cat /etc/os-release" "이미지?offset=바이트"` 로 버전을 읽습니다.',
     f"cd {D}; cat ticket.txt; x=$(ls domains/*.xml); grep -n -A3 '<boot\\|<disk' $x\n"
     "for v in $(sed -n \"s/.*<source file='\\([^']*\\.img\\)'.*/\\1/p\" $x); do\n"
     "  o=$(($(sfdisk -d $v | sed -n 's/.*2 : start= *\\([0-9]*\\),.*/\\1/p') * 512))\n"
     "  echo \"$v $(debugfs -R 'cat /etc/os-release' \"$v?offset=$o\" 2>/dev/null | sed -n 's/^VERSION_ID=//p')\"\n"
     "done | tee /tmp/vers.txt\n"
     "new=$(awk '$2 == \"\\\"24.04\\\"\" {print $1}' /tmp/vers.txt); iso=$(sed -n \"s/.*<source file='\\([^']*\\.iso\\)'.*/\\1/p\" $x); echo \"new=$new iso=$iso\"\n"
     "sed -i '/<boot dev=/d' $x\n"
     "sed -i \"\\\\|<source file='$new'/>|a\\\\      <boot order='1'/>\" $x\n"
     "sed -i \"\\\\|<source file='$iso'/>|a\\\\      <boot order='2'/>\" $x\n"
     "grep -n -B3 '<boot' $x; grep -A4 '<os>' $x\n\n"
     "# libvirt 문서: 장치별 boot 요소는 os 의 boot 요소와 함께 쓸 수 없다. 둘 다 있으면 정의할 때 거절될 수 있다\n"
     "# 장치별 순서를 쓰면 order 가 없는 장치는 보통 부팅 대상에서 빠진다. 옛 디스크에도 부트로더가 그대로 있어서, 순서를 맡기면 그쪽으로 뜰 수 있다\n"
     "# 네트워크 부팅(PXE)도 <interface> 안에 <boot order='3'/> 처럼 같은 방식으로 넣는다\n"
     "# 실제 서버에서는 virsh edit 로 고치고, virsh dumpxml VM | grep -B3 '<boot' 로 확인한 뒤 껐다 켠다. 한 번만 ISO 로 뜨고 싶을 때는 부팅 메뉴(<bootmenu enable='yes'/>)를 쓰기도 한다",
     py(G4),
     [chk('새 디스크 1번, ISO 2번, 옛 디스크는 순서 없음, os 의 boot dev 없음', py(C4a)),
      chk('target·XML 의 다른 부분과 디스크·ISO 파일은 그대로다', py(C4b))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/vm
cat ticket.txt

# 게스트 fstab 에서 serial 과 마운트 위치의 짝을 본다. virtio- 뒤가 serial 이다
sfdisk -d images/pg25-os.img | grep start
debugfs -R 'cat /etc/fstab' 'images/pg25-os.img?offset='$((2048 * 512)) | grep by-id

# 데이터 디스크마다 마지막으로 마운트되던 위치를 본다
for d in images/*-data*.img; do echo $d; dumpe2fs -h $d 2>/dev/null | grep 'Last mounted'; done

# vi 로 정의를 열어, 위치가 같은 줄의 serial 을 그 디스크에 넣는다
```edit /srv/vm/domains/pg25.xml
       <source file='/srv/vm/images/pg25-data1.img'/>
+      <serial>pgbak-224846</serial>
```

```edit /srv/vm/domains/pg25.xml
       <source file='/srv/vm/images/pg25-data2.img'/>
+      <serial>pgdata-c7b350</serial>
```

```edit /srv/vm/domains/pg25.xml
       <source file='/srv/vm/images/pg25-data3.img'/>
+      <serial>pgwal-75f97c</serial>
```

# 디스크 순서(vdb·vdc·vdd)는 붙이는 순서에 따라 바뀔 수 있어 데이터 디스크를 /dev/vdX 로 적으면 위험하다. 이 게스트는 serial 로 찾게 해 두었는데, XML 을 다시 만들며 serial 이 빠졌다
# Last mounted on 은 ext4 가 마운트된 뒤 처음 파일을 열 때 슈퍼블록에 적어 두는 경로다. 디스크 내용(debugfs -R 'ls /' 이미지)으로도 확인할 수 있다
# scsi 버스 디스크는 by-id 이름의 모양이 달라지고(scsi-0QEMU_QEMU_HARDDISK_<serial> 처럼), 버스를 바꾸면 fstab 의 by-id 이름도 같이 바꿔야 한다
# 실제 서버에서는 virsh edit 로 넣고 VM 을 껐다 켠다. 이미지 이름에 용도를 넣어 두거나 XML 을 백업해 두면 이런 추적이 필요 없다''',
    2: EX + '''cd /srv/vm

# 게스트 OS 와 지금 시계 설정을 본다. Windows 는 localtime 이어야 한다
grep -e 'os id' -e '<clock' domains/*.xml

# 리눅스는 루트(파티션 2)의 adjtime 셋째 줄을 본다. LOCAL 이면 localtime, UTC 이거나 파일이 없으면 utc 다
for v in images/*.img; do sfdisk -d $v | grep '2 : start'; done
debugfs -R 'cat /etc/adjtime' 'images/build29.img?offset='$((4096 * 512))
debugfs -R 'cat /etc/adjtime' 'images/erp07.img?offset='$((4096 * 512))
debugfs -R 'cat /etc/adjtime' 'images/file10.img?offset='$((4096 * 512))

# 어긋난 VM 만 고친다. 편집기로 고쳐도 된다
sed -i "s/offset='utc'/offset='localtime'/" domains/build29.xml
sed -i "s/offset='localtime'/offset='utc'/" domains/file10.xml
sed -i "s/offset='utc'/offset='localtime'/" domains/mail20.xml

# /etc/adjtime 이 LOCAL 인 리눅스는 보통 Windows 와 같이 쓰던 PC 를 VM 으로 옮긴(P2V) 경우다. timedatectl 의 'RTC in local TZ' 도 이 값을 보여 준다
# 게스트를 UTC 로 바꾸는 방법(timedatectl set-local-rtc 0, Windows 의 RealTimeIsUniversal 레지스트리)도 있지만 여기서는 게스트를 그대로 두고 VM 쪽을 맞춘다
# 호스트 시간대가 UTC 라면 utc 와 localtime 의 차이가 드러나지 않는다. 시간대가 다른 호스트로 옮긴 뒤에야 어긋나기 시작할 수 있다
# 실제 서버에서는 virsh edit 로 고치고 VM 을 껐다 켠다. 부팅 뒤에는 NTP(chrony)나 게스트 에이전트(virsh domtime --sync)가 시계를 맞춘다''',
    3: EX + '''cd /srv/vm
cat ticket.txt

# 에이전트 채널이 이미 있는 VM 을 본다
grep -c guest_agent domains/*.xml

# 게스트마다 루트(파티션 2)를 열어 패키지 상태를 본다. install ok installed 만 설치된 것이다
for v in images/*.img; do sfdisk -d $v | grep '2 : start'; done
debugfs -R 'cat /var/lib/dpkg/status' 'images/auth17.img?offset='$((4096 * 512)) | grep -A1 'Package: qemu-guest-agent'
debugfs -R 'cat /var/lib/dpkg/status' 'images/cache04.img?offset='$((4096 * 512)) | grep -A1 'Package: qemu-guest-agent'
debugfs -R 'cat /var/lib/dpkg/status' 'images/db28.img?offset='$((4096 * 512)) | grep -A1 'Package: qemu-guest-agent'
debugfs -R 'cat /var/lib/dpkg/status' 'images/ldap38.img?offset='$((4096 * 512)) | grep -A1 'Package: qemu-guest-agent'
debugfs -R 'cat /var/lib/dpkg/status' 'images/queue03.img?offset='$((4096 * 512)) | grep -A1 'Package: qemu-guest-agent'

# 설치되지 않은 VM 의 이름을 적는다
cat > need-agent.txt <<'EOF'
cache04
ldap38
EOF

# 넣을 채널을 파일로 쓰고, 설치는 됐는데 채널이 없는 VM 의 NIC 바로 아래에 끼워 넣는다
cat > /tmp/channel.xml <<'EOF'
    <channel type='unix'>
      <target type='virtio' name='org.qemu.guest_agent.0'/>
    </channel>
EOF
sed -i '/<\\/interface>/r /tmp/channel.xml' domains/db28.xml
sed -i '/<\\/interface>/r /tmp/channel.xml' domains/queue03.xml

# 채널에 <source path> 를 적지 않으면 libvirt 가 VM 마다 소켓 경로를 정해 준다. 버전에 따라 다르지만 보통 VM 을 껐다 켜야 장치가 생긴다
# 채널만 있고 게스트에 에이전트가 없으면(지웠거나 설치하지 않음) virsh qemu-agent-command·domfsfreeze·--quiesce 가 응답 없음으로 실패한다
# 게스트에 설치한 뒤에는 systemctl status qemu-guest-agent 로 돌고 있는지 본다. 이 서비스는 보통 virtio 채널 장치가 나타나야 시작된다
# 백업 쪽에서는 virsh qemu-agent-command VM '{"execute":"guest-ping"}' 로 먼저 에이전트가 응답하는지 확인하고 --quiesce 를 쓰면 실패 원인이 분명해진다''',
    4: EX + '''cd /srv/vm
cat ticket.txt

# 두 디스크의 루트(파티션 2)를 열어 버전을 본다. 24.04 가 새 디스크다
for v in images/*.img; do sfdisk -d $v | grep '2 : start'; done
debugfs -R 'cat /etc/os-release' 'images/vol-e1b30e7e68.img?offset='$((4096 * 512)) | grep VERSION_ID
debugfs -R 'cat /etc/os-release' 'images/vol-a93a1d03ee.img?offset='$((4096 * 512)) | grep VERSION_ID

# <os> 안의 boot 줄을 지운다
sed -i '/<boot dev=/d' domains/web03.xml

# vi 로 정의를 열어 새 디스크에 1번, 설치 ISO 에 2번을 준다
```edit /srv/vm/domains/web03.xml
       <source file='/srv/vm/images/vol-e1b30e7e68.img'/>
+      <boot order='1'/>
```

```edit /srv/vm/domains/web03.xml
       <source file='/srv/vm/iso/ubuntu-24.04-live-server-amd64.iso'/>
+      <boot order='2'/>
```

# libvirt 문서: 장치별 boot 요소는 os 의 boot 요소와 함께 쓸 수 없다. 둘 다 있으면 정의할 때 거절될 수 있다
# 장치별 순서를 쓰면 order 가 없는 장치는 보통 부팅 대상에서 빠진다. 옛 디스크에도 부트로더가 그대로 있어서, 순서를 맡기면 그쪽으로 뜰 수 있다
# 네트워크 부팅(PXE)도 <interface> 안에 <boot order='3'/> 처럼 같은 방식으로 넣는다
# 실제 서버에서는 virsh edit 로 고치고, virsh dumpxml VM | grep -B3 '<boot' 로 확인한 뒤 껐다 켠다. 한 번만 ISO 로 뜨고 싶을 때는 부팅 메뉴(<bootmenu enable='yes'/>)를 쓰기도 한다''',
}, vi=[1, 4])

if __name__ == '__main__':
    preview(b)
