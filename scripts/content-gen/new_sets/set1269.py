import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1269: 가상화 단원 48(가상화 기초) 실습 — 1259 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘". 단원 48 은 가상화에서 실습 비율이 낮다.
# 주제: 꺼진 VM 의 디스크와 정의를 손으로 다루는, 아직 실습에 없는 일 넷.
#   1) 게스트가 지우고 0 으로 채운 공간을 qcow2 에서 되찾기: 단독 이미지는 convert 로 다시 쓰고, 골든 위 오버레이는 -B 로 백킹을 살려 다시 쓰기
#      (-B 없이 convert 하면 체인이 펴져 백킹이 사라진다)
#   2) qcow2 VM 디스크를 게스트 밖에서 끝까지 늘리기(virt-resize 가 하는 일을 손으로): raw 로 풀기 → qemu-img resize → sfdisk -N ', +' →
#      파티션만 dd 로 떼어 e2fsck -f·resize2fs → dd conv=notrunc 로 되돌려 넣기 → qcow2 로 되돌리기
#      (resize2fs 를 통짜 디스크에 "?offset=" 으로 돌리면 디스크 파일이 잘린다 — 아래 확인한 동작)
#   3) 디스크의 파티션 표(ESP·BIOS boot·MBR)로 VM 마다 펌웨어 정하기: <os firmware='efi'>
#   4) 템플릿에서 온 CPU 토폴로지(<cpu><topology sockets=vCPU 수>) 고치기: Windows 10/11 Pro 는 소켓 2개까지만 쓴다, vcpu 를 올리고 토폴로지는 그대로인 VM
# 비교한 세트: 단원 48 의 실습 600·602·603·610·614·1014(vcpupin·NUMA·hugepages·currentMemory·host-passthrough)·1018·1108(compare·map·qemu-io·bitmap·LUKS·shrink)·
#   1132(driver type·외부 스냅샷·UEFI 백업 목록(NVRAM)·NAT)·1138(sfdisk·debugfs offset)·1144(serial·clock·에이전트 채널·boot order)·1251(blockio·smbios·kernel·
#   watchdog)·1259(preallocation·파티션 떼기·사이징·목록표), 퀴즈 380·381·394·395·406·407·416·417·599·606, 단원 72 의 459·460·1009·1010·1032·1033·1034·
#   1036·1039(씬 합계·measure·resize 늘리기 — 파티션·파일시스템은 퀴즈 설명만)·1043·1046·1047·1260(convert -l·LUKS 키·안전한 rebase·preallocation)·
#   583·584·601·604·605·609·611·612·613·624, 스토리지 1021(raw 의 --dig-holes)·1037(sfdisk 로 마지막 파티션 늘리기, raw 디스크만)·1133(relocate 는 주석만).
#   겹치지 않게: 1 은 qcow2 의 0 클러스터 되찾기와 오버레이의 백킹 유지(raw 구멍 뚫기는 1021), 2 는 qcow2 이미지 안의 ext4 를 오프라인으로 늘리는
#   전체 흐름과 resize2fs 크기 함정(파티션 늘리기 자체는 1037), 3·4 는 XML 요소 자체가 처음이다.
#   겹침 grep(new_sets·migrations·02 스냅숏, 2026-12-15): firmware=·<topology·sockets=·convert -B(1108 주석만)·dig-holes(1021)·resize2fs(스토리지·1039 퀴즈)·
#   Windows(개념 퀴즈만) — firmware·topology 는 없다.
# 샌드박스 linux(etude-linux, lt-a 에서 확인): qemu-img·qemu-io 6.2, sfdisk(util-linux 2.37), resize2fs·e2fsck·debugfs·mkfs.ext4(e2fsprogs 1.46.5), python3 있음.
#   마운트·루프 장치·virsh·libvirt·xmllint·mkfs.vfat 없음. 확인한 동작: qemu-io 로 0 을 쓴 클러스터는 할당된 채 남고 convert -O qcow2 가 다시 쓰면 빠진다
#   (70 MiB → 10 MiB, compare 같음). 오버레이를 convert -B golden -F qcow2 로 다시 쓰면 골든 데이터 위에 쓴 0 도 지켜지고(compare 같음) 크기가 준다,
#   -B 없이 쓰면 펴진 단독 이미지가 된다. sfdisk 는 qcow2 를 못 읽는다. sfdisk -N 으로 늘리면 끝으로 옮겨야 할 백업 GPT 도 함께 옮겨 쓴다.
#   resize2fs 는 대상이 일반 파일이면 파일 길이를 새 파일시스템 크기로 자른다. "디스크?offset=바이트" 로 주면 offset 을 빼지 않고 잘라
#   디스크 끝(파티션 끝 offset 만큼과 백업 GPT)이 사라지고, 크기를 안 주면 파일 끝까지 늘려 파티션 밖으로 나간다(둘 다 확인함).
#   그래서 파티션만 떼어 늘린다. lastcheck 가 mtime 보다 이르면 resize2fs 가 e2fsck -f 를 먼저 하라고 한다. qemu-img dd 로 앞 1 MiB 만 떼면 sfdisk 가 GPT 를 못 읽고 보호 MBR 만 보인다. libvirt·게스트·펌웨어의 동작은
#   문서 기준이라 글에서 단정하지 않는다. docker exec 의 umask 가 0 이라 setup 에서 022 로 맞춘다.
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
    shutil.rmtree(f) if os.path.isdir(f) else os.remove(f)
os.makedirs(D + '/images'); os.makedirs(D + '/domains')
def sh(*a, inp=None):
    return subprocess.run(a, check=True, input=inp, capture_output=True, text=True).stdout
def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()
BIOS = '21686148-6449-6E6F-744E-656564454649'
ESP = 'C12A7328-F81F-11D2-BA4B-00A0C93EC93B'
def mac():
    return '52:54:00:%02x:%02x:%02x' % tuple(random.randrange(256) for _ in range(3))
def dom(name, img, vcpu=2, mem=4096, os_attr='', cpu=None):
    out = ["<domain type='kvm'>", f"  <name>{name}</name>", f"  <uuid>{uuid.uuid4()}</uuid>",
           f"  <memory unit='KiB'>{mem * 1024}</memory>", f"  <vcpu placement='static'>{vcpu}</vcpu>",
           f"  <os{os_attr}>", "    <type arch='x86_64' machine='pc-q35-6.2'>hvm</type>", "    <boot dev='hd'/>", "  </os>",
           "  <features>", "    <acpi/>", "    <apic/>", "  </features>"]
    out += cpu or []
    out += ["  <clock offset='utc'/>", "  <on_poweroff>destroy</on_poweroff>", "  <on_reboot>restart</on_reboot>", "  <on_crash>destroy</on_crash>",
            "  <devices>", "    <emulator>/usr/bin/qemu-system-x86_64</emulator>",
            "    <disk type='file' device='disk'>", "      <driver name='qemu' type='qcow2'/>", f"      <source file='{img}'/>",
            "      <target dev='vda' bus='virtio'/>", "    </disk>",
            "    <interface type='network'>", f"      <mac address='{mac()}'/>", "      <source network='default'/>",
            "      <model type='virtio'/>", "    </interface>", "    <serial type='pty'>", "      <target port='0'/>", "    </serial>",
            "    <console type='pty'/>", "  </devices>", "</domain>", ""]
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
CK = r'''import json, sys, os, hashlib, subprocess, tempfile, shutil, xml.etree.ElementTree as ET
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
def run(*a):
    return subprocess.run(a, capture_output=True, text=True)
def info(p):
    r = run('qemu-img', 'info', '-U', '--output=json', p)
    return json.loads(r.stdout) if r.returncode == 0 else None
def kib(p):
    try:
        return os.stat(p).st_blocks // 2
    except OSError:
        return 1 << 40
'''

b = SetBuilder(1269, 'VM 디스크와 정의를 손으로 다루기: 지운 공간 되찾기, 디스크를 파일시스템까지 늘리기, 펌웨어 고르기, CPU 토폴로지',
               '꺼진 VM 의 qcow2 디스크에서 게스트가 0 으로 채운 공간을 되찾고(오버레이는 백킹을 살려서), 디스크를 파티션·ext4 까지 게스트 밖에서 늘립니다. '
               '디스크의 파티션 표를 읽어 VM 마다 BIOS·UEFI 펌웨어를 정하고, 템플릿에서 온 CPU 토폴로지를 게스트에 맞게 고칩니다. '
               '샌드박스에는 libvirt 가 없어 정의 파일을 직접 고칩니다.',
               'linux', '가상화', 48, 0, '🧩',
               [{"title": "qemu-img(1): convert", "url": "https://www.qemu.org/docs/master/tools/qemu-img.html"},
                {"title": "resize2fs(8)", "url": "https://man7.org/linux/man-pages/man8/resize2fs.8.html"},
                {"title": "sfdisk(8)", "url": "https://man7.org/linux/man-pages/man8/sfdisk.8.html"},
                {"title": "libvirt: Domain XML — BIOS bootloader (firmware)", "url": "https://libvirt.org/formatdomain.html#bios-bootloader"},
                {"title": "libvirt: Domain XML — CPU model and topology", "url": "https://libvirt.org/formatdomain.html#cpu-model-and-topology"}], 1269)
b.use_case = '게스트에서 지운 데이터가 이미지 크기에 남거나, 디스크를 늘렸는데 게스트에 안 보이거나, 옮겨 온 VM 이 부팅 장치를 못 찾거나, Windows VM 이 vCPU 일부만 쓸 때 직접 고칠 수 있어요.'

# ---------------------------------------------------------------- 1 0 으로 채운 공간 되찾기
G1 = PRE + r'''
I = D + '/images'
os.chdir(I)
app, web = 'app%02d' % random.randrange(1, 40), 'web%02d' % random.randrange(40, 80)
# 단독 이미지: 데이터 k MiB 는 남고, z MiB 는 게스트가 지우고 0 으로 채웠다
k, z = random.randint(6, 12), random.randint(40, 70)
sh('qemu-img', 'create', '-q', '-f', 'qcow2', f'{app}.qcow2', '256M')
sh('qemu-io', '-c', f'write -P 0x{random.randrange(0x31, 0x7f):02x} 0 {k}M', '-c', f'write -P 0x5a {k + 8}M {z}M', f'{app}.qcow2')
sh('qemu-io', '-c', f'write -P 0 {k + 8}M {z}M', f'{app}.qcow2')
# 골든 이미지와 오버레이: 오버레이는 골든 데이터 일부를 0 으로 덮었다(이 0 은 지켜야 할 내용), 그리고 새 데이터 m MiB, 0 으로 채운 w MiB
g = random.randint(24, 40)
sh('qemu-img', 'create', '-q', '-f', 'qcow2', 'golden.qcow2', '128M')
sh('qemu-io', '-c', f'write -P 0x47 0 {g}M', 'golden.qcow2')
sh('qemu-img', 'create', '-q', '-f', 'qcow2', '-b', 'golden.qcow2', '-F', 'qcow2', f'{web}.qcow2')
m, w = random.randint(3, 8), random.randint(30, 50)
zg = random.randint(4, g - 8)
sh('qemu-io', '-c', f'write -P 0x{random.randrange(0x61, 0x7a):02x} {g + 4}M {m}M', '-c', f'write -P 0x77 {g + m + 8}M {w}M', f'{web}.qcow2')
sh('qemu-io', '-c', f'write -P 0 {g + m + 8}M {w}M', '-c', f'write -P 0 0 {zg}M', f'{web}.qcow2')
for n in (app, web):
    open(f'{D}/domains/{n}.xml', 'w').write(dom(n, f'{I}/{n}.qcow2'))
open(D + '/ticket.txt', 'w').write(
    f'스토리지 용량 부족으로 정리 중. 두 VM({app}, {web})은 지금 꺼져 있다\n'
    f'- 어젯밤 두 게스트 안에서 큰 덤프·로그를 지우고, 빈 공간을 0 으로 채운 뒤(dd if=/dev/zero 로 채우고 지움) 껐다\n'
    f'- 그런데 호스트에서 보면 이미지 파일 크기가 전혀 줄지 않았다(du -m images/)\n'
    f'- {web} 는 golden.qcow2 위의 오버레이다. 골든 이미지는 다른 VM 들도 쓰니 건드리지 말 것. {web} 는 계속 골든 위의 오버레이여야 한다\n'
    f'- VM 정의(domains/)가 가리키는 경로·형식은 그대로 둘 것. 게스트가 보는 디스크 내용은 한 바이트도 달라지면 안 된다\n')
os.makedirs('/var/tmp/.lab_r1')
sh('qemu-img', 'convert', '-O', 'qcow2', f'{app}.qcow2', f'/var/tmp/.lab_r1/{app}.qcow2')
sh('qemu-img', 'convert', '-O', 'qcow2', '-B', f'{I}/golden.qcow2', '-F', 'qcow2', f'{web}.qcow2', f'/var/tmp/.lab_r1/{web}.qcow2')
xs = {f'{D}/domains/{n}.xml': canon(f'{D}/domains/{n}.xml') for n in (app, web)}
json.dump({'app': f'{I}/{app}.qcow2', 'web': f'{I}/{web}.qcow2', 'gold': f'{I}/golden.qcow2',
           'app_ref': f'/var/tmp/.lab_r1/{app}.qcow2', 'web_ref': f'/var/tmp/.lab_r1/{web}.qcow2',
           'app_max': (k + 4) * 1024, 'web_max': (m + 4) * 1024, 'md5': {f'{I}/golden.qcow2': md5('golden.qcow2')}, 'canon': xs},
          open('/var/tmp/.lab_s1', 'w'))
'''
C1a = CK + r'''
s = json.load(open('/var/tmp/.lab_s1'))
i = info(s['app'])
if not i or i.get('format') != 'qcow2' or i.get('virtual-size') != 256 << 20 or 'backing-filename' in i:
    sys.exit(1)
if run('qemu-img', 'compare', '-U', s['app_ref'], s['app']).returncode != 0:
    sys.exit(1)
sys.exit(0 if kib(s['app']) <= s['app_max'] else 1)
'''
C1b = CK + r'''
s = json.load(open('/var/tmp/.lab_s1'))
i = info(s['web'])
if not i or i.get('format') != 'qcow2' or i.get('virtual-size') != 128 << 20 or i.get('backing-filename-format') != 'qcow2':
    sys.exit(1)
fb = i.get('full-backing-filename') or ''
if not os.path.exists(fb) or os.path.realpath(fb) != os.path.realpath(s['gold']):
    sys.exit(1)
if run('qemu-img', 'compare', '-U', s['web_ref'], s['web']).returncode != 0:
    sys.exit(1)
sys.exit(0 if kib(s['web']) <= s['web_max'] else 1)
'''
C1c = CK + r'''
s = json.load(open('/var/tmp/.lab_s1'))
try:
    ok = all(canon(x) == c for x, c in s['canon'].items())
except Exception:
    sys.exit(1)
sys.exit(0 if ok and md5ok(s['md5']) else 1)
'''

b.nt('게스트에서 지운 공간을 qcow2 이미지에서 되찾기',
     f'`{D}/ticket.txt` 를 읽으세요. 이미지는 `{D}/images/`, VM 정의는 `{D}/domains/` 에 있습니다. '
     '게스트가 0 을 써서 채운 곳은 qcow2 안에서 **0 이 담긴 채 할당된 클러스터**로 남습니다. `qemu-img convert` 는 0 으로만 된 영역을 새 이미지에 쓰지 않으므로 '
     '이미지를 새로 써서 공간을 되찾을 수 있습니다.\n\n'
     '두 VM 의 디스크를 **같은 경로·같은 형식(qcow2)** 그대로 두고 크기를 줄이세요.\n\n'
     '- 게스트가 보는 디스크 내용(가상 크기 포함)은 그대로여야 합니다\n'
     '- 오버레이는 계속 `golden.qcow2` 를 백킹으로 쓰는 qcow2 여야 합니다\n'
     '- `golden.qcow2` 와 VM 정의 파일은 그대로 둡니다',
     '`qemu-img info --backing-chain` 으로 어느 것이 오버레이인지 보고, `qemu-img map` 이나 `du -m` 으로 크기를 확인하세요. '
     '오버레이를 그냥 `convert` 하면 백킹까지 합친 단독 이미지가 됩니다. `convert` 의 `-B 백킹 -F 형식` 을 쓰면 결과가 그 백킹 위의 오버레이가 됩니다. '
     '새 파일로 쓴 뒤 `qemu-img compare` 로 원래 이미지와 내용이 같은지 보고 나서 바꿔 넣으세요.',
     f"cd {D}/images; cat ../ticket.txt; du -m *.qcow2\n"
     "for f in *.qcow2; do qemu-img info $f | grep -E '^(image|disk size|backing file)'; done\n"
     "app=$(for f in *.qcow2; do [ $f = golden.qcow2 ] && continue; qemu-img info $f | grep -q '^backing file' || echo $f; done)\n"
     "web=$(for f in *.qcow2; do qemu-img info $f | grep -q '^backing file: golden.qcow2' && echo $f; done)\n"
     "qemu-img convert -O qcow2 $app $app.new && qemu-img compare $app $app.new && mv $app.new $app\n"
     "qemu-img convert -O qcow2 -B golden.qcow2 -F qcow2 $web $web.new && qemu-img compare $web $web.new && mv $web.new $web\n"
     "du -m *.qcow2; qemu-img info $web | grep '^backing'\n\n"
     "# -B 의 백킹 경로는 새 이미지 기준으로 풀린다. 같은 폴더에서 golden.qcow2 로 주면 원래처럼 상대 경로가 남는다\n"
     "# 오버레이에서 골든 데이터를 0 으로 덮은 곳은 '0 이라는 내용'이라 지워지면 골든 데이터가 다시 보인다. -B 로 쓰면 이런 곳은 0 클러스터로 표시되어 지켜진다(compare 로 확인)\n"
     "# 백킹 없이 convert 하면 내용은 같지만 골든과 공유하던 부분까지 복사한 단독 이미지가 된다\n"
     "# 실제로는 VM 이 꺼진 동안 한다. 게스트에서 fstrim 이 되고 XML 의 disk driver 에 discard='unmap' 이 있으면 지운 공간이 그때그때 돌아오기도 한다",
     py(G1),
     [chk('단독 이미지가 같은 내용 그대로 작아졌다', py(C1a)),
      chk('오버레이가 golden.qcow2 를 백킹으로 둔 채 같은 내용 그대로 작아졌다', py(C1b)),
      chk('golden.qcow2 와 VM 정의는 그대로다', py(C1c))])

# ---------------------------------------------------------------- 2 디스크를 파일시스템까지 늘리기
G2 = PRE + r'''
I = D + '/images'
vm = 'files%02d' % random.randrange(1, 60)
raw = tempfile.mktemp(suffix='.raw', dir='/var/tmp')
open(raw, 'wb').truncate(64 << 20)
sh('sfdisk', '-q', raw, inp=f'label: gpt\nsize=1MiB, type={BIOS}\ntype=L\n')
pt = json.loads(sh('sfdisk', '-J', raw))['partitiontable']['partitions']
st, n = pt[1]['start'], pt[1]['size']
src = tempfile.mkdtemp()
files = {}
for i in range(random.randint(3, 5)):
    p = f'share/proj{random.randrange(100, 999)}-{i}.dat'
    files['/' + p] = os.urandom(random.randint(64, 512) * 1024)
    os.makedirs(os.path.dirname(f'{src}/{p}'), exist_ok=True)
    open(f'{src}/{p}', 'wb').write(files['/' + p])
off = st * 512
sh('mkfs.ext4', '-q', '-b', '4096', '-L', 'data', '-d', src, '-E', f'offset={off}', raw, f'{n // 2}k')
shutil.rmtree(src)
# 게스트에서 쓰던 디스크처럼: 마지막 점검보다 마운트가 뒤
sh('debugfs', '-w', '-R', 'ssv lastcheck 20261101000000', f'{raw}?offset={off}')
sh('debugfs', '-w', '-R', 'ssv mtime 20261214031000', f'{raw}?offset={off}')
sh('debugfs', '-w', '-R', 'ssv mnt_count 7', f'{raw}?offset={off}')
img = f'{I}/{vm}.qcow2'
sh('qemu-img', 'convert', '-f', 'raw', '-O', 'qcow2', raw, img)
dump = sh('sfdisk', '-d', raw)
os.remove(raw)
new = random.choice([96, 112, 128, 144, 160])
open(f'{D}/domains/{vm}.xml', 'w').write(dom(vm, img))
open(D + '/ticket.txt', 'w').write(
    f'VM {vm}: 데이터 디스크가 가득 참. 디스크를 {new} MiB 로 늘려 줄 것(VM 은 꺼 둠)\n'
    '- 게스트 안에서는 마지막 파티션(ext4, 레이블 data)이 /srv/share 로 마운트된다\n'
    '- 지난번에 디스크만 늘렸더니 게스트에서 df 가 그대로였다. 이번에는 파티션과 파일시스템까지 늘려서 켜기만 하면 되게 해 달라\n'
    '- 이 호스트에는 virt-resize·guestfish 가 없다. VM 정의(디스크 경로·형식 qcow2)는 바꾸지 말 것. 첫 파티션(BIOS 부팅용)은 건드리지 말 것\n')
lines = [l for l in dump.splitlines() if ' : start=' in l]
json.dump({'img': img, 'new': new, 'st': st, 'old_n': n, 'p1': lines[0].split(' : ', 1)[1], 'p2uuid': pt[1]['uuid'],
           'files': {p: hashlib.md5(b).hexdigest() for p, b in files.items()},
           'canon': {f'{D}/domains/{vm}.xml': canon(f'{D}/domains/{vm}.xml')}}, open('/var/tmp/.lab_s2', 'w'))
'''
# 채점: qcow2 를 임시 raw 로 풀어 sfdisk·dumpe2fs·e2fsck·debugfs 로 본다
CK2 = CK + r'''
s = json.load(open('/var/tmp/.lab_s2'))
i = info(s['img'])
if not i or i.get('format') != 'qcow2':
    sys.exit(1)
t = tempfile.mkdtemp(dir='/var/tmp')
raw = t + '/d.raw'
def bye(rc):
    shutil.rmtree(t, ignore_errors=True); sys.exit(rc)
if run('qemu-img', 'convert', '-U', '-O', 'raw', s['img'], raw).returncode != 0:
    bye(1)
r = run('sfdisk', '-J', raw)
try:
    pt = json.loads(r.stdout)['partitiontable']
    ps = pt['partitions']
except Exception:
    bye(1)
'''
C2a = CK2 + r'''
if i.get('virtual-size') != s['new'] << 20 or len(ps) != 2:
    bye(1)
p2 = ps[1]
if p2['start'] != s['st'] or p2['uuid'] != s['p2uuid'] or p2['start'] + p2['size'] - 1 != pt['lastlba']:
    bye(1)
d = run('sfdisk', '-d', raw).stdout
p1 = [l.split(' : ', 1)[1] for l in d.splitlines() if ' : start=' in l][0]
bye(0 if p1 == s['p1'] else 1)
'''
C2b = CK2 + r'''
if len(ps) != 2 or ps[1]['start'] != s['st']:
    bye(1)
dev = f"{raw}?offset={ps[1]['start'] * 512}"
h = run('dumpe2fs', '-h', dev).stdout
v = {}
for l in h.splitlines():
    if ':' in l:
        a, b2 = l.split(':', 1); v[a.strip()] = b2.strip()
try:
    fsb = int(v['Block count']) * int(v['Block size'])
except Exception:
    bye(1)
pb = ps[1]['size'] * 512
# 파티션 안에 들어가고, 파티션을 거의 다 쓴다(옛 크기보다 확실히 크다)
if not (pb - (4 << 20) <= fsb <= pb) or fsb <= s['old_n'] * 512:
    bye(1)
bye(0 if run('e2fsck', '-fn', dev).returncode == 0 else 1)
'''
C2c = CK2 + r'''
if len(ps) != 2:
    bye(1)
dev = f"{raw}?offset={ps[1]['start'] * 512}"
for p, h in s['files'].items():
    out = t + '/f'
    run('debugfs', '-R', f'dump {p} {out}', dev)
    if md5f(out) != h:
        bye(1)
    os.remove(out)
try:
    ok = all(canon(x) == c for x, c in s['canon'].items())
except Exception:
    bye(1)
bye(0 if ok else 1)
'''

b.nt('qcow2 디스크를 게스트 밖에서 파일시스템까지 늘리기',
     f'`{D}/ticket.txt` 를 읽으세요. 디스크는 `{D}/images/` 의 qcow2 하나입니다. `qemu-img resize` 는 VM 에게 보이는 디스크만 키우고, '
     '그 안의 파티션과 파일시스템은 그대로 둡니다. `sfdisk`·`resize2fs` 는 qcow2 를 직접 읽지 못하므로 raw 로 풀어서 작업하고 다시 qcow2 로 돌려놓아야 합니다.\n\n'
     '디스크를 티켓의 크기로 늘리고, **마지막 파티션을 디스크 끝까지**, 그 안의 **ext4 를 파티션 끝까지** 늘리세요.\n\n'
     '- 결과는 같은 경로의 qcow2 여야 하고, 파일시스템은 `e2fsck -fn` 에서 깨끗해야 합니다\n'
     '- 마지막 파티션의 시작 위치·UUID 와 안의 파일, 첫 파티션, VM 정의는 그대로 둡니다',
     '`qemu-img convert -O raw` 로 풀고 `qemu-img resize -f raw` 로 늘립니다. 파티션은 `echo \', +\' | sfdisk -N 번호 파일` 로 시작은 그대로 두고 끝까지 늘립니다. '
     'resize2fs 는 대상이 일반 파일이면 **파일 길이를 새 파일시스템 크기로 잘라** 버리므로 통짜 디스크에 `?offset=` 으로 돌리면 디스크 끝이 잘립니다. '
     '파티션만 `dd ... skip=시작 count=크기`(512바이트 섹터, `sfdisk -d` 의 start·size)로 떼어 `e2fsck -f`·`resize2fs` 를 돌리고 '
     '`dd ... seek=시작 conv=notrunc` 로 되돌려 넣으세요.',
     f"cd {D}/images; cat ../ticket.txt; v=$(ls *.qcow2); N=$(sed -n 's/.*디스크를 \\([0-9]*\\) MiB.*/\\1/p' ../ticket.txt)\n"
     "qemu-img convert -O raw $v /var/tmp/grow.raw\n"
     "qemu-img resize -f raw /var/tmp/grow.raw ${N}M\n"
     "echo ', +' | sfdisk -N 2 /var/tmp/grow.raw\n"
     "set -- $(sfdisk -d /var/tmp/grow.raw | sed -n 's/.*2 : start= *\\([0-9]*\\), size= *\\([0-9]*\\),.*/\\1 \\2/p'); o=$(($1 * 512))\n"
     "dd if=/var/tmp/grow.raw of=/var/tmp/part.img bs=512 skip=$1 count=$2 status=none\n"
     "e2fsck -fy /var/tmp/part.img\n"
     "resize2fs /var/tmp/part.img\n"
     "dd if=/var/tmp/part.img of=/var/tmp/grow.raw bs=512 seek=$1 conv=notrunc status=none\n"
     "e2fsck -fn \"/var/tmp/grow.raw?offset=$o\"\n"
     "qemu-img convert -f raw -O qcow2 /var/tmp/grow.raw $v.new && mv $v.new $v && rm /var/tmp/grow.raw /var/tmp/part.img\n"
     "qemu-img info $v | grep 'virtual size'\n\n"
     "# 떼어 낸 파일은 길이가 곧 파티션 크기라 resize2fs 가 크기 없이도 파티션 끝까지 늘린다\n"
     "# resize2fs \"grow.raw?offset=$o\" 로 바로 돌리면 디스크 파일이 '새 파일시스템 크기' 길이로 잘려 끝의 offset 만큼과 백업 GPT 가 사라진다(크기를 안 주면 파일 끝까지 늘려 파티션 밖으로 나간다)\n"
     "# sfdisk 는 디스크를 늘린 뒤 옛 끝에 남은 백업 GPT 도 이번 쓰기에서 끝으로 옮겨 쓴다(경고로 알려 준다)\n"
     "# 게스트 안에서 늘리는 방법도 있다: qemu-img resize 뒤 VM 을 켜고 growpart /dev/vda 2 와 resize2fs /dev/vda2. virt-resize 가 있으면 새 이미지로 한 번에 한다\n"
     "# 실제 VM 디스크라면 먼저 사본을 떠 두고 한다",
     py(G2),
     [chk('디스크가 티켓 크기이고 마지막 파티션이 시작·UUID 그대로 끝까지 간다', py(C2a)),
      chk('ext4 가 파티션을 거의 다 쓰되 밖으로 나가지 않고, e2fsck 에서 깨끗하다', py(C2b)),
      chk('파티션 안의 파일과 VM 정의는 그대로다', py(C2c))])

# ---------------------------------------------------------------- 3 파티션 표로 펌웨어 고르기
G3 = PRE + r'''
I = D + '/images'
kinds = ['esp', 'esp', 'biosgpt', 'mbr'] + [random.choice(['esp', 'biosgpt', 'mbr'])]
random.shuffle(kinds)
names = random.sample(['erp', 'crm', 'hr', 'pay', 'wiki', 'git', 'ci', 'mon', 'log', 'vpn', 'dns', 'ldap'], 5)
vms, want, md = [], [], {}
for nm, k in zip(names, kinds):
    vm = f'{nm}{random.randrange(1, 20):02d}'
    raw = tempfile.mktemp(suffix='.raw', dir='/var/tmp')
    open(raw, 'wb').truncate(64 << 20)
    if k == 'esp':
        es = random.choice([32, 48])
        lay = f'label: gpt\nsize={es}MiB, type={ESP}, name="EFI System"\ntype=L\n'
        want.append(vm)
    elif k == 'biosgpt':
        lay = f'label: gpt\nsize=1MiB, type={BIOS}\ntype=L\n'
    else:
        lay = 'label: dos\ntype=83, bootable\n'
    sh('sfdisk', '-q', raw, inp=lay)
    img = f'{I}/{vm}.qcow2'
    sh('qemu-img', 'convert', '-f', 'raw', '-O', 'qcow2', raw, img)
    os.remove(raw)
    # 가져온 도구가 펌웨어를 제멋대로 적었다: 아무렇게나 efi 가 붙어 있거나 없다
    efi = random.random() < 0.5
    open(f'{D}/domains/{vm}.xml', 'w').write(dom(vm, img, os_attr=" firmware='efi'" if efi else ''))
    md[img] = md5(img)
    vms.append(vm)
# 적어도 하나는 지금 틀렸게
x0 = f'{D}/domains/{vms[0]}.xml'
t = open(x0).read()
if vms[0] in want:
    t = t.replace("<os firmware='efi'>", '<os>')
else:
    t = t.replace('<os>', "<os firmware='efi'>")
open(x0, 'w').write(t)
open(D + '/ticket.txt', 'w').write(
    '다른 가상화 플랫폼에서 VM 다섯 대를 옮겨 왔다. 변환 도구가 펌웨어 설정을 제대로 옮기지 못해 몇 대는 켜자마자 부팅 장치가 없다고 멈춘다\n'
    '옛 플랫폼의 설정은 남아 있지 않다. 디스크는 변환이 끝난 그대로이고 건드리지 말 것\n'
    '규칙: 디스크가 GPT 이고 EFI System 파티션(ESP)이 있으면 UEFI 로 설치된 것 -> <os firmware=\'efi\'>\n'
    '      GPT 에 BIOS boot 파티션이 있거나 MBR(dos) 디스크면 BIOS 로 설치된 것 -> firmware 속성 없음\n')
def drop(r):
    r.find('os').attrib.pop('firmware', None)
json.dump({'want': want, 'vms': vms, 'md5': md, 'canon': {f'{D}/domains/{v}.xml': canon(f'{D}/domains/{v}.xml', drop) for v in vms}},
          open('/var/tmp/.lab_s3', 'w'))
'''
C3a = CK + r'''
s = json.load(open('/var/tmp/.lab_s3'))
try:
    fw = {v: ET.parse(f'/srv/vm/domains/{v}.xml').getroot().find('os').get('firmware') for v in s['vms']}
except Exception:
    sys.exit(1)
sys.exit(0 if all(fw[v] == 'efi' for v in s['want']) else 1)
'''
C3b = CK + r'''
s = json.load(open('/var/tmp/.lab_s3'))
try:
    fw = {v: ET.parse(f'/srv/vm/domains/{v}.xml').getroot().find('os').get('firmware') for v in s['vms']}
except Exception:
    sys.exit(1)
sys.exit(0 if all(fw[v] in (None, 'bios') for v in s['vms'] if v not in s['want']) else 1)
'''
C3c = CK + r'''
s = json.load(open('/var/tmp/.lab_s3'))
def drop(r):
    r.find('os').attrib.pop('firmware', None)
try:
    ok = all(canon(x, drop) == c for x, c in s['canon'].items())
except Exception:
    sys.exit(1)
sys.exit(0 if ok and md5ok(s['md5']) else 1)
'''

b.nt('옮겨 온 VM 마다 디스크를 보고 BIOS·UEFI 펌웨어 정하기',
     f'`{D}/ticket.txt` 를 읽으세요. 디스크는 `{D}/images/`(qcow2), VM 정의는 `{D}/domains/` 에 있습니다. '
     'UEFI 로 설치된 디스크는 부트로더가 ESP 에 있어 BIOS 로 켜면 찾지 못하고, BIOS 로 설치된 디스크는 보통 그 반대가 됩니다. '
     'libvirt 에서는 `<os firmware=\'efi\'>` 로 UEFI 펌웨어를 고르게 하고, 속성이 없으면 BIOS 로 켭니다.\n\n'
     '티켓의 규칙대로 **디스크에 ESP 가 있는 VM 에만** `firmware=\'efi\'` 를 두고, 나머지에서는 없애세요.\n\n'
     '- `<os>` 의 firmware 속성만 바꿉니다(`<loader>`·`<nvram>` 을 따로 넣지 않습니다)\n'
     '- XML 의 다른 부분과 디스크 이미지는 그대로 둡니다',
     '`sfdisk` 는 qcow2 를 읽지 못합니다. `qemu-img convert -O raw 이미지 /var/tmp/x.raw` 로 풀어서 `sfdisk -d` 로 보세요(작은 sparse 파일입니다). '
     '`label: gpt` 인지 `dos` 인지, 그리고 `type=` 이 ESP(`C12A7328-F81F-11D2-BA4B-00A0C93EC93B`)인지 BIOS boot(`21686148-…`)인지 봅니다. '
     '앞부분만 `qemu-img dd` 로 떼면 GPT 백업 머리가 없어 sfdisk 가 보호 MBR 만 보여 줍니다.',
     f"cd {D}\n"
     "for x in domains/*.xml; do\n"
     "  img=$(sed -n \"s/.*<source file='\\(.*\\)'\\/>.*/\\1/p\" $x)\n"
     "  qemu-img convert -O raw $img /var/tmp/fw.raw; t=$(sfdisk -d /var/tmp/fw.raw); rm -f /var/tmp/fw.raw\n"
     "  if echo \"$t\" | grep -q '^label: gpt' && echo \"$t\" | grep -qi 'type=C12A7328-F81F-11D2-BA4B-00A0C93EC93B'; then fw=efi; else fw=bios; fi\n"
     "  echo \"$x: $(echo \"$t\" | sed -n 's/^label: //p') -> $fw\"\n"
     "  sed -i \"s|<os firmware='efi'>|<os>|\" $x\n"
     "  [ $fw = efi ] && sed -i \"s|<os>|<os firmware='efi'>|\" $x\n"
     "done\n"
     "grep -H '<os' domains/*.xml\n\n"
     "# firmware='efi' 를 주면 libvirt 가 설치된 펌웨어 설명 파일에서 OVMF 와 NVRAM 템플릿을 골라 준다(libvirt 5.2 이후, 문서 기준)\n"
     "# GPT 디스크라도 BIOS boot 파티션이 있으면 GRUB 이 BIOS 방식으로 설치된 것이다. 클라우드 이미지처럼 ESP 와 BIOS boot 가 다 있는 디스크는 둘 다로 켜질 수 있다\n"
     "# 실제 서버에서는 virsh edit 로 고치고, 게스트에서 /sys/firmware/efi 가 있으면 UEFI 로 켜진 것이다",
     py(G3),
     [chk('ESP 가 있는 디스크의 VM 은 firmware 가 efi 다', py(C3a)),
      chk('ESP 가 없는 디스크의 VM 에는 efi 가 없다', py(C3b)),
      chk('firmware 말고는 XML 과 디스크가 그대로다', py(C3c))])

# ---------------------------------------------------------------- 4 CPU 토폴로지
G4 = PRE + r'''
I = D + '/images'
def topo(so, co, th):
    return ["  <cpu mode='host-model' check='partial'>", f"    <topology sockets='{so}' dies='1' cores='{co}' threads='{th}'/>", "  </cpu>"]
plan = [('vdi', 'Windows 11 Pro', 'winc'), ('cad', 'Windows 10 Pro', 'winc'), ('ad', 'Windows Server 2022 Standard', 'ok'),
        ('build', 'Ubuntu 22.04', 'bad'), ('db', 'Rocky Linux 9', 'ok')]
if random.random() < 0.5:
    plan.append(('sql', 'Windows Server 2019 Standard', 'ok'))
random.shuffle(plan)
rows, winc, bad, vc, md = [], [], [], {}, {}
for nm, osn, k in plan:
    vm = f'{nm}{random.randrange(1, 30):02d}'
    n = random.choice([4, 6, 8]) if k != 'ok' else random.choice([2, 4, 8])
    img = f'{I}/{vm}.qcow2'
    sh('qemu-img', 'create', '-q', '-f', 'qcow2', img, '20G')
    if k == 'bad':
        old = n // 2
        cpu = topo(old, 1, 1)          # vCPU 를 늘리면서 토폴로지는 옛 값 그대로
        bad.append(vm)
    else:
        cpu = topo(n, 1, 1)            # 템플릿: vCPU 수만큼 소켓
        if k == 'winc':
            winc.append(vm)
    open(f'{D}/domains/{vm}.xml', 'w').write(dom(vm, img, vcpu=n, mem=random.choice([4096, 8192]), cpu=cpu))
    vc[vm] = n
    md[img] = md5(img)
    rows.append(f'{vm},{osn},{n}')
open(D + '/inventory.csv', 'w').write('vm,guest_os,vcpu\n' + '\n'.join(rows) + '\n')
w0 = winc[0]
open(D + '/ticket.txt', 'w').write(
    'VM 정의는 모두 같은 템플릿(vCPU 수만큼 소켓, 소켓당 코어 1)에서 만들었다\n'
    f'- {w0}(Windows Pro): 작업 관리자에 소켓 {vc[w0]}, 가상 프로세서 2. vCPU {vc[w0]} 개 중 2 개만 쓴다. Windows 10/11 Pro 는 물리 프로세서(소켓) 2개까지만 쓴다\n'
    '  -> 같은 템플릿의 Windows Pro VM 모두 소켓을 2개 이하로, vCPU 수는 그대로(코어로 옮길 것)\n'
    '- 지난주 vCPU 를 늘린 VM 하나가 다시 정의되지 않는다(토폴로지의 소켓×다이×코어×스레드가 vCPU 수와 달라서)\n'
    '- Windows Server·리눅스 VM 중 멀쩡한 것은 건드리지 말 것. 어느 VM 이든 vCPU 수는 바꾸지 말 것\n')
def drop(r):
    c = r.find('cpu')
    for t in c.findall('topology'):
        c.remove(t)
json.dump({'winc': winc, 'bad': bad, 'vc': vc, 'md5': md,
           'keep': {v: canon(f'{D}/domains/{v}.xml') for v in vc if v not in winc and v not in bad},
           'canon': {v: canon(f'{D}/domains/{v}.xml', drop) for v in vc}}, open('/var/tmp/.lab_s4', 'w'))
'''
CK4 = CK + r'''
s = json.load(open('/var/tmp/.lab_s4'))
def topo(v):
    r = ET.parse(f'/srv/vm/domains/{v}.xml').getroot()
    ts = r.find('cpu').findall('topology')
    if len(ts) != 1:
        return None
    t = ts[0]
    return [int(t.get(a, '1')) for a in ('sockets', 'dies', 'cores', 'threads')], int(r.find('vcpu').text)
'''
C4a = CK4 + r'''
try:
    for v in s['winc']:
        (so, di, co, th), n = topo(v)
        if n != s['vc'][v] or so > 2 or so * di * co * th != n:
            sys.exit(1)
except Exception:
    sys.exit(1)
'''
C4b = CK4 + r'''
try:
    for v in s['bad']:
        (so, di, co, th), n = topo(v)
        if n != s['vc'][v] or so * di * co * th != n:
            sys.exit(1)
except Exception:
    sys.exit(1)
'''
C4c = CK4 + r'''
def drop(r):
    c = r.find('cpu')
    for t in c.findall('topology'):
        c.remove(t)
try:
    ok = all(canon(f'/srv/vm/domains/{v}.xml', drop) == c for v, c in s['canon'].items())
    ok = ok and all(canon(f'/srv/vm/domains/{v}.xml') == c for v, c in s['keep'].items())
except Exception:
    sys.exit(1)
sys.exit(0 if ok and md5ok(s['md5']) else 1)
'''

b.nt('vCPU 일부만 쓰는 Windows VM 과 정의되지 않는 VM: CPU 토폴로지',
     f'`{D}/ticket.txt` 와 `{D}/inventory.csv` 를 읽으세요. VM 정의는 `{D}/domains/` 에 있습니다. '
     '`<cpu>` 안의 `<topology sockets dies cores threads>` 는 게스트에게 vCPU 를 몇 개의 소켓·코어·스레드로 보여 줄지 정하고, 네 값의 곱은 `<vcpu>` 수와 같아야 합니다. '
     '게스트 OS 나 소프트웨어가 소켓 수로 제한을 두면 같은 vCPU 수라도 토폴로지에 따라 쓸 수 있는 CPU 가 달라집니다.\n\n'
     '티켓대로 고치세요.\n\n'
     '- Windows 10/11 Pro VM: 소켓 2개 이하, 네 값의 곱이 vCPU 수와 같게\n'
     '- vCPU 수와 토폴로지가 어긋난 VM: 곱이 vCPU 수와 같게\n'
     '- 모든 VM 의 `<vcpu>` 수와 topology 밖의 XML, 멀쩡한 Windows Server·리눅스 VM, 디스크 이미지는 그대로 둡니다',
     '어느 VM 이 Windows Pro 인지는 `inventory.csv` 에 있습니다. 각 XML 에서 `<vcpu>` 와 `<topology>` 를 나란히 보세요: '
     '`grep -H -e "<vcpu" -e "<topology" domains/*.xml`. 소켓 1개에 코어를 vCPU 수만큼 두는 것이 가장 단순합니다.',
     f"cd {D}; cat ticket.txt inventory.csv\n"
     "grep -H -e '<vcpu' -e '<topology' domains/*.xml\n"
     "for x in domains/*.xml; do\n"
     "  v=$(basename $x .xml); n=$(sed -n 's/.*<vcpu[^>]*>\\([0-9]*\\)<.*/\\1/p' $x)\n"
     "  set -- $(sed -n \"s/.*sockets='\\([0-9]*\\)' dies='\\([0-9]*\\)' cores='\\([0-9]*\\)' threads='\\([0-9]*\\)'.*/\\1 \\2 \\3 \\4/p\" $x)\n"
     "  os=$(grep \"^$v,\" inventory.csv | cut -d, -f2)\n"
     "  case \"$os\" in\n"
     "    'Windows 10 Pro'|'Windows 11 Pro') sed -i \"s|<topology .*/>|<topology sockets='1' dies='1' cores='$n' threads='1'/>|\" $x ;;\n"
     "    *) [ $(($1 * $2 * $3 * $4)) -ne $n ] && sed -i \"s|<topology .*/>|<topology sockets='$n' dies='1' cores='1' threads='1'/>|\" $x ;;\n"
     "  esac\n"
     "done\n"
     "grep -H -e '<vcpu' -e '<topology' domains/*.xml\n\n"
     "# 어긋난 VM 은 vCPU 를 늘리면서 토폴로지를 옛 값으로 둔 것이다. libvirt 는 이런 정의를 거절한다(문서 기준)\n"
     "# Windows Server Standard 는 소켓 제한이 넉넉해 그대로 둔다. 소켓·코어 단위로 라이선스를 매기는 소프트웨어가 있으면 그 조건도 같이 본다\n"
     "# 실제 서버에서는 virsh edit 로 고치고 VM 을 껐다 켠다. 게스트에서 lscpu 나 작업 관리자로 소켓·코어 수를 확인한다",
     py(G4),
     [chk('Windows 10/11 Pro VM 은 소켓 2개 이하이고 곱이 vCPU 수와 같다', py(C4a)),
      chk('vCPU 와 어긋났던 VM 의 토폴로지 곱이 vCPU 수와 같다', py(C4b)),
      chk('vCPU 수, topology 밖의 XML, 멀쩡한 VM, 디스크는 그대로다', py(C4c))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/vm/images
cat ../ticket.txt
du -m *.qcow2

# backing file 이 나오는 web79 가 오버레이다
qemu-img info app15.qcow2
qemu-img info web79.qcow2

# 새 파일로 쓰고, 내용이 같으면 바꿔 넣는다
qemu-img convert -O qcow2 app15.qcow2 app15.new
qemu-img compare app15.qcow2 app15.new && mv app15.new app15.qcow2

# 오버레이는 -B 로 골든 위에 다시 쓴다
qemu-img convert -O qcow2 -B golden.qcow2 -F qcow2 web79.qcow2 web79.new
qemu-img compare web79.qcow2 web79.new && mv web79.new web79.qcow2
du -m *.qcow2

# -B 의 백킹 경로는 새 이미지 기준으로 풀린다. 같은 폴더에서 golden.qcow2 로 주면 원래처럼 상대 경로가 남는다
# 오버레이에서 골든 데이터를 0 으로 덮은 곳은 '0 이라는 내용'이라 지워지면 골든 데이터가 다시 보인다. -B 로 쓰면 이런 곳은 0 클러스터로 표시되어 지켜진다(compare 로 확인)
# 백킹 없이 convert 하면 내용은 같지만 골든과 공유하던 부분까지 복사한 단독 이미지가 된다
# 실제로는 VM 이 꺼진 동안 한다. 게스트에서 fstrim 이 되고 XML 의 disk driver 에 discard='unmap' 이 있으면 지운 공간이 그때그때 돌아오기도 한다''',
    2: EX + '''cd /srv/vm/images
cat ../ticket.txt

# raw 로 풀어 티켓의 크기로 늘리고, 2번 파티션을 디스크 끝까지 늘린다
qemu-img convert -O raw files12.qcow2 /var/tmp/grow.raw
qemu-img resize -f raw /var/tmp/grow.raw 112M
echo ', +' | sfdisk -N 2 /var/tmp/grow.raw

# 2번 파티션의 start 와 size 를 보고 그만큼만 떼어 낸다
sfdisk -d /var/tmp/grow.raw
dd if=/var/tmp/grow.raw of=/var/tmp/part.img bs=512 skip=4096 count=225247

# 떼어 낸 파일시스템을 끝까지 늘리고 제자리에 다시 넣는다
e2fsck -fy /var/tmp/part.img
resize2fs /var/tmp/part.img
dd if=/var/tmp/part.img of=/var/tmp/grow.raw bs=512 seek=4096 conv=notrunc
e2fsck -fn '/var/tmp/grow.raw?offset='$((4096 * 512))

# qcow2 로 돌려놓고 임시 파일을 지운다
qemu-img convert -f raw -O qcow2 /var/tmp/grow.raw files12.qcow2
rm /var/tmp/grow.raw /var/tmp/part.img
qemu-img info files12.qcow2 | grep 'virtual size'

# 떼어 낸 파일은 길이가 곧 파티션 크기라 resize2fs 가 크기 없이도 파티션 끝까지 늘린다
# resize2fs "grow.raw?offset=$o" 로 바로 돌리면 디스크 파일이 '새 파일시스템 크기' 길이로 잘려 끝의 offset 만큼과 백업 GPT 가 사라진다(크기를 안 주면 파일 끝까지 늘려 파티션 밖으로 나간다)
# sfdisk 는 디스크를 늘린 뒤 옛 끝에 남은 백업 GPT 도 이번 쓰기에서 끝으로 옮겨 쓴다(경고로 알려 준다)
# 게스트 안에서 늘리는 방법도 있다: qemu-img resize 뒤 VM 을 켜고 growpart /dev/vda 2 와 resize2fs /dev/vda2. virt-resize 가 있으면 새 이미지로 한 번에 한다
# 실제 VM 디스크라면 먼저 사본을 떠 두고 한다''',
    3: EX + '''cd /srv/vm
cat ticket.txt
grep '<os' domains/*.xml

# 이미지를 raw 로 풀어 파티션 표를 본다. type=C12A7328 로 시작하는 파티션이 ESP 다
for v in dns02 hr05 mon10 vpn12 wiki09; do
  echo $v
  qemu-img convert -O raw images/$v.qcow2 /var/tmp/$v.raw
  sfdisk -d /var/tmp/$v.raw | grep -e label: -e type=
  rm /var/tmp/$v.raw
done

# ESP 가 있는데 속성이 없으면 넣고, ESP 가 없는데 있으면 뺀다
sed -i "s/<os firmware='efi'>/<os>/" domains/dns02.xml
sed -i "s/<os firmware='efi'>/<os>/" domains/hr05.xml
sed -i "s/<os>/<os firmware='efi'>/" domains/vpn12.xml
grep '<os' domains/*.xml

# firmware='efi' 를 주면 libvirt 가 설치된 펌웨어 설명 파일에서 OVMF 와 NVRAM 템플릿을 골라 준다(libvirt 5.2 이후, 문서 기준)
# GPT 디스크라도 BIOS boot 파티션이 있으면 GRUB 이 BIOS 방식으로 설치된 것이다. 클라우드 이미지처럼 ESP 와 BIOS boot 가 다 있는 디스크는 둘 다로 켜질 수 있다
# 실제 서버에서는 virsh edit 로 고치고, 게스트에서 /sys/firmware/efi 가 있으면 UEFI 로 켜진 것이다''',
    4: EX + '''cd /srv/vm
cat ticket.txt inventory.csv
grep -e '<vcpu' -e '<topology' domains/*.xml

# Windows Pro 이거나 네 값의 곱이 vCPU 수와 다른 VM 만 소켓 1개, 코어 = vCPU 수로 바꾼다
sed -i "s|<topology.*|<topology sockets='1' dies='1' cores='6' threads='1'/>|" domains/build09.xml
sed -i "s|<topology.*|<topology sockets='1' dies='1' cores='8' threads='1'/>|" domains/cad17.xml
sed -i "s|<topology.*|<topology sockets='1' dies='1' cores='8' threads='1'/>|" domains/vdi21.xml
grep -e '<vcpu' -e '<topology' domains/*.xml

# 어긋난 VM 은 vCPU 를 늘리면서 토폴로지를 옛 값으로 둔 것이다. libvirt 는 이런 정의를 거절한다(문서 기준)
# Windows Server Standard 는 소켓 제한이 넉넉해 그대로 둔다. 소켓·코어 단위로 라이선스를 매기는 소프트웨어가 있으면 그 조건도 같이 본다
# 실제 서버에서는 virsh edit 로 고치고 VM 을 껐다 켠다. 게스트에서 lscpu 나 작업 관리자로 소켓·코어 수를 확인한다''',
})

if __name__ == '__main__':
    preview(b)
