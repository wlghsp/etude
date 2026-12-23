import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from capture_kit import setup, check, same_lines
# 세트 1855: 가상화 단원 72. 장치 설정(1270) 뒤. UEFI 보안 부팅·가상 TPM·QMP·마이크로 VM.
# 까닭: 2026-12-22 점검에서 vTPM·Secure Boot 는 풀이 주석에 낱말로만, QMP 와 microVM 은 전혀 없었다. Windows 11 VM 과 서버리스 이야기에 바로 나오는 주제다.
# 겹침: 1269:3 은 디스크에 맞는 펌웨어(BIOS·UEFI) 고르기, 1132:3 은 NVRAM 백업 목록, 1251:3 은 커널 직접 부팅.
# 확인: 2026-12-22 libvirt 8.0.0·QEMU 6.2.0·swtpm(우분투 22.04)에서 2번의 정답 XML 을 define·start 했고, undefine 오류 문구, --nvram 으로 지울 때 swtpm 상태가 함께 지워지는 것,
#   (KVM 이 없어 type='qemu' 로 바꾸고 디스크·NIC 를 뺀 상태로 start. 고른 펌웨어는 OVMF_CODE_4M.ms.fd + 키가 든 VARS)
#   query-status·query-block 의 JSON 모양을 실제로 봤다. io-error 상태의 값은 QEMU QMP 문서(RunState, io-status) 기준이다.
b = SetBuilder(1855, '보안 부팅과 가상 TPM, QMP, 작은 VM: 요즘 게스트가 요구하는 것들',
               'Windows 11 처럼 UEFI 보안 부팅과 TPM 2.0 이 있어야 하는 게스트의 정의를 만들고, 그런 VM 을 지우거나 옮길 때 함께 챙겨야 하는 파일을 봅니다. libvirt 아래에서 QEMU 와 직접 말하는 QMP 의 JSON 을 읽어 멈춘 VM 의 원인을 찾고, 1초 안에 뜨는 마이크로 VM 이 무엇을 버려서 빨라졌는지 이해합니다.',
               'linux', '가상화', 72, 72, '🔐',
               [{"title": "libvirt: Domain XML (firmware, TPM)", "url": "https://libvirt.org/formatdomain.html#tpm-device"},
                {"title": "QEMU 문서: QMP", "url": "https://www.qemu.org/docs/master/interop/qmp-spec.html"},
                {"title": "QEMU 문서: microvm", "url": "https://www.qemu.org/docs/master/system/i386/microvm.html"},
                {"title": "Firecracker", "url": "https://firecracker-microvm.github.io/"}], 1855)
b.use_case = 'Windows 11 VM 설치가 "이 PC 는 요구 사항을 충족하지 않습니다" 로 막힐 때 무엇을 켜야 하는지 알고, VM 을 옮긴 뒤 디스크 암호가 풀리지 않는 사고를 막을 수 있어요.'

b.choice('가상 TPM 은 어디에 있나',
         'TPM 은 암호 키를 안에 넣어 두고 밖으로 꺼내 주지 않는 작은 보안 칩입니다. KVM 의 VM 에 가상 TPM(`swtpm`)을 달면 그 안의 키는 실제로 어디에 저장되나요?',
         '가상 TPM 은 호스트에서 도는 프로그램입니다.',
         ['호스트의 VM 별 상태 파일', '게스트의 디스크 이미지 안', 'VM 정의 XML 의 한 줄', '호스트의 실제 TPM 칩 안'], 0,
         'libvirt 는 VM 마다 `/var/lib/libvirt/swtpm/<UUID>/` 에 상태를 둡니다. 디스크 이미지에는 들어 있지 않습니다. 그래서 게스트가 BitLocker 나 LUKS 의 키를 TPM 에 맡겼다면, 디스크만 복사해 다른 호스트로 옮겼을 때 **암호가 풀리지 않습니다**. 디스크, NVRAM, TPM 상태 세 가지를 함께 옮겨야 합니다.')
XC = r"""
import xml.etree.ElementTree as ET
try: d = ET.parse('/srv/vm/win11.xml').getroot()
except Exception: ok(False)
o = ET.fromstring(want('win')[0])
def canon(e): return (e.tag, tuple(sorted(e.attrib.items())), (e.text or '').strip(), tuple(canon(c) for c in e))
"""
b.nt('Windows 11 을 받아 줄 VM',
     '`/srv/vm/win11.xml` 로 만든 VM 에 Windows 11 을 설치하니 요구 사항을 채우지 못한다며 막힙니다. 정의를 고쳐 세 가지를 갖추세요. 다른 부분은 그대로 둡니다.\n\n'
     '1. **UEFI**: `<os>` 에 `firmware=\'efi\'` 를 줘서 libvirt 가 알맞은 펌웨어를 고르게 합니다\n2. **보안 부팅**: `<os>` 안에 `<firmware>` 를 두고 그 안에 `<feature>` 두 개로 `secure-boot`(기능)와 `enrolled-keys`(마이크로소프트 키가 미리 등록됨)를 `enabled=\'yes\'` 로 요구합니다. 머신 유형은 `q35` 계열이어야 합니다(지금은 옛 `pc` 계열입니다). `pc-q35-6.2` 로 바꾸세요\n3. **TPM 2.0**: `<devices>` 안에 `<tpm model=\'tpm-crb\'>` 를 넣고, 그 안에 `type=\'emulator\'`, `version=\'2.0\'` 인 `<backend>` 를 둡니다',
     '`<os>` 는 `<os firmware=\'efi\'>` 가 되고, 그 안에 `<type … machine=\'pc-q35-6.2\'>hvm</type>` 과 `<firmware>` 가 있습니다. 기능 한 줄은 `<feature enabled=\'yes\' name=\'secure-boot\'/>` 꼴입니다. TPM 은 `<backend type=\'emulator\' version=\'2.0\'/>` 를 감싼 요소입니다. `xmllint` 가 없으니 `python3 -c "import xml.dom.minidom as m; m.parse(\'/srv/vm/win11.xml\')"` 으로 문법을 확인할 수 있습니다.',
     "cd /srv/vm; cat win11.xml\nsed -i \"s/<os>/<os firmware='efi'>/; s/machine='[^']*'/machine='pc-q35-6.2'/; s#^\\( *\\)<boot dev='hd'/>#\\1<firmware>\\n        <feature enabled='yes' name='enrolled-keys'/>\\n        <feature enabled='yes' name='secure-boot'/>\\n\\1</firmware>\\n&#; s#^  </devices>#    <tpm model='tpm-crb'>\\n      <backend type='emulator' version='2.0'/>\\n    </tpm>\\n&#\" win11.xml\ncat win11.xml\npython3 -c \"import xml.dom.minidom as m; m.parse('/srv/vm/win11.xml')\" && echo ok\n\n"
     "# 옛 pc 계열에 이 기능을 요구하면 맞는 펌웨어가 없어 'Unable to find any firmware to satisfy' 라며 시작하지 못한다\n# <loader secure='yes'/> 는 펌웨어가 보안 부팅을 지원한다고 알리는 표시일 뿐, 켜고 끄는 스위치가 아니다. 키가 등록되지 않은 펌웨어가 골라지면 지원은 해도 꺼져 있다\n# firmware='efi' 를 쓰면 libvirt 가 맞는 OVMF 파일과 NVRAM 경로를 채워 넣는다. 경로를 손으로 적지 않아도 된다\n# 이미 BIOS 로 설치한 게스트를 UEFI 로 바꾸면 부팅하지 못한다. 설치하기 전에 정한다",
     setup(r'''
         fresh('/srv/vm')
         m = r.choice(['pc-i440fx-6.2', 'pc-i440fx-7.2', 'pc-i440fx-jammy']); mac = '52:54:00:%02x:%02x:%02x' % tuple(r.randrange(256) for _ in range(3))
         t = f"""<domain type='kvm'>
           <name>win11</name>
           <memory unit='GiB'>{r.choice([8, 16])}</memory>
           <vcpu placement='static'>{r.choice([4, 6])}</vcpu>
           <os>
             <type arch='x86_64' machine='{m}'>hvm</type>
             <boot dev='hd'/>
           </os>
           <features>
             <acpi/>
             <apic/>
           </features>
           <cpu mode='host-passthrough' check='none' migratable='on'/>
           <devices>
             <emulator>/usr/bin/qemu-system-x86_64</emulator>
             <disk type='file' device='disk'>
               <driver name='qemu' type='qcow2'/>
               <source file='/var/lib/libvirt/images/win11.qcow2'/>
               <target dev='sda' bus='sata'/>
             </disk>
             <interface type='network'>
               <mac address='{mac}'/>
               <source network='default'/>
               <model type='e1000e'/>
             </interface>
             <graphics type='vnc' port='-1' autoport='yes'/>
           </devices>
         </domain>
         """
         t = '\n'.join(x[9:] if x.startswith(' ' * 9) else x for x in t.split('\n'))
         put('/srv/vm/win11.xml', t); ans('win', [t])
     '''),
     [chk('UEFI 와 보안 부팅이 켜져 있고 머신 유형이 맞는다', check(XC + r"""
s = d.find('os'); l = s.find('loader'); t = s.find('type')
f = {x.get('name') for x in s.findall('firmware/feature') if x.get('enabled') == 'yes'}
ok(s.get('firmware') == 'efi' and {'secure-boot', 'enrolled-keys'} <= f and (l is None or l.get('secure') != 'no') and t is not None and t.text == 'hvm' and 'q35' in t.get('machine', ''))
""")),
      chk('TPM 2.0 이 하나 달려 있다', check(XC + r"""
T = d.findall('devices/tpm'); B = T[0].find('backend') if T else None
ok(len(T) == 1 and T[0].get('model') in ('tpm-crb', 'tpm-tis') and B is not None and B.get('type') == 'emulator' and B.get('version') == '2.0')
""")),
      chk('다른 부분은 그대로다', check(XC + r"""
def strip(x):
    s = x.find('os'); s.attrib.pop('firmware', None)
    for c in list(s):
        if c.tag in ('loader', 'firmware', 'nvram'): s.remove(c)
        elif c.tag == 'type': c.attrib.pop('machine', None)
    v = x.find('devices')
    for c in v.findall('tpm'): v.remove(c)
    k = x.find('features/smm')
    if k is not None: x.find('features').remove(k)
    return canon(x)
ok(d.findall('devices/tpm') and strip(d) == strip(o))
"""))])
b.choice('UEFI VM 을 지울 때',
         '`virsh undefine win11` 을 실행하니 이렇게 나옵니다.\n\n```\nerror: Failed to undefine domain \'win11\'\nerror: Requested operation is not valid: cannot undefine domain with nvram\n```\n\nVM 을 **다시 쓸 일이 없을 때** 알맞은 방법은 무엇인가요?',
         'UEFI VM 은 부팅 항목과 보안 부팅 키를 담은 VARS 파일을 따로 가지고 있습니다.',
         ['--nvram 을 붙여 VARS 파일까지 함께 지운다', '--keep-nvram 을 붙여 VARS 파일까지 함께 지운다', 'virsh destroy 를 한 번 더 한 뒤 그대로 다시 실행한다', '디스크 이미지를 먼저 지운 뒤 그대로 다시 실행한다'], 0,
         'libvirt 는 VM 마다 있는 NVRAM 파일(`/var/lib/libvirt/qemu/nvram/`)을 어떻게 할지 정하라고 멈춘 것입니다. `--nvram` 은 함께 지우고, `--keep-nvram` 은 남깁니다. 정의만 고쳐 다시 넣을 생각이라면 남겨야 부팅 항목이 유지됩니다. 가상 TPM 이 달린 VM 은 정의를 지울 때 **TPM 상태도 함께 지워지므로**, 그 안의 키로 잠근 디스크가 있다면 먼저 복구 키를 챙기세요.')
b.nt('QMP 로 멈춘 VM 의 원인 찾기',
     'QMP 는 QEMU 프로세스와 JSON 으로 주고받는 통로입니다. libvirt 도 이 통로로 QEMU 를 부립니다. VM 마다 두 가지를 물은 답이 `/srv/qmp/` 에 있습니다.\n\n- `<VM>.status.json`: `virsh qemu-monitor-command <VM> --pretty \'{"execute":"query-status"}\'`\n- `<VM>.block.json`: 같은 방법으로 `query-block`\n\n'
     '상태가 `io-error` 라서 멈춘 VM 마다 `/tmp/ioerr.txt` 에 `VM 이유 파일` 을 한 줄씩 쓰세요. 이유는 문제가 난 디스크(`io-status` 가 `ok` 가 아닌 것)의 `io-status` 값이고, 파일은 그 디스크의 `inserted.file` 입니다. 사람이 일부러 멈춘 VM 은 뺍니다.',
     '`return` 안에 답이 들어 있고, `query-block` 의 답은 디스크 목록입니다. 빈 CD-ROM 에는 `inserted` 가 없고 `io-status` 가 없는 장치도 있습니다. python3 에서 `.get(\'io-status\', \'ok\')` 로 받으면 안전합니다.',
     "cd /srv/qmp; grep -H '\"status\"' *.status.json\npython3 - <<'EOF' > /tmp/ioerr.txt\nimport glob, json\nfor f in sorted(glob.glob('*.status.json')):\n    vm = f.split('.')[0]\n    if json.load(open(f))['return']['status'] != 'io-error':\n        continue\n    for d in json.load(open(vm + '.block.json'))['return']:\n        if d.get('io-status', 'ok') != 'ok':\n            print(vm, d['io-status'], d['inserted']['file'])\nEOF\ncat /tmp/ioerr.txt\n\n"
     "# nospace 는 호스트의 디스크가 찬 것이다. 공간을 비운 뒤 virsh resume 하면 멈춘 쓰기부터 이어 간다. failed 는 그 밖의 읽기·쓰기 실패라 스토리지부터 살핀다\n# virsh domstate --reason 은 이것을 paused (I/O error) 로 짧게 보여 준다. 어느 디스크인지는 virsh domblkerror 로도 본다\n# QMP 로 상태를 바꾸는 명령을 직접 보내면 libvirt 가 아는 것과 어긋날 수 있다. 읽는 용도로만 쓴다",
     setup(r'''
         fresh('/srv/qmp', '/tmp/ioerr.txt'); out = []
         names = r.sample(['web01', 'db01', 'mq01', 'ci01', 'mail01', 'git01', 'log01'], 6); kinds = ['nospace', 'failed', 'paused', 'running', 'running', 'pausedreads']; r.shuffle(kinds)
         for n, k in zip(names, kinds):
             st = 'io-error' if k in ('nospace', 'failed') else 'running' if k == 'running' else 'paused'
             put(f'/srv/qmp/{n}.status.json', json.dumps({'return': {'status': st, 'singlestep': False, 'running': st == 'running'}, 'id': 'libvirt-%d' % r.randint(300, 900)}, indent=2) + '\n')
             D = []; cnt = r.randint(2, 3); bad = r.randrange(cnt)
             for i in range(cnt):
                 fn = '/var/lib/libvirt/images/%s%s.qcow2' % (n, ['', '-data', '-log'][i]); s = 'ok'
                 if k in ('nospace', 'failed') and i == bad: s = k; out.append(f'{n} {k} {fn}')
                 if k == 'pausedreads' and i == bad: s = 'failed'
                 D.append({'io-status': s, 'device': '', 'locked': False, 'removable': False, 'inserted': {'ro': False, 'drv': 'qcow2', 'node-name': 'libvirt-%d-format' % (cnt - i + 1), 'backing_file_depth': 0, 'iops': 0, 'bps': 0, 'encrypted': False,
                           'image': {'filename': fn, 'format': 'qcow2', 'virtual-size': r.choice([20, 50, 100]) << 30, 'actual-size': r.randint(1 << 30, 15 << 30), 'cluster-size': 65536, 'dirty-flag': False},
                           'cache': {'no-flush': False, 'direct': True, 'writeback': True}, 'file': fn}, 'qdev': '/machine/peripheral/virtio-disk%d/virtio-backend' % i, 'type': 'unknown'})
             D.append({'io-status': 'ok', 'device': '', 'locked': False, 'removable': True, 'qdev': 'sata0-0-0', 'tray_open': False, 'type': 'unknown'})
             put(f'/srv/qmp/{n}.block.json', json.dumps({'return': D, 'id': 'libvirt-%d' % r.randint(300, 900)}, indent=2) + '\n')
         ans('io', out)
     '''),
     [chk('입출력 오류로 멈춘 VM 과 디스크가 맞는다', same_lines('/tmp/ioerr.txt', 'io'))])
b.choice('마이크로 VM 은 무엇을 버렸나',
         'Firecracker 나 QEMU 의 `microvm` 머신은 부팅이 1초도 안 걸리고 메모리도 적게 씁니다. 무엇을 줄여서 그렇게 됐나요?',
         '보통의 VM 이 켜질 때 펌웨어가 찾아다니는 가상 하드웨어를 떠올려 보세요.',
         ['옛 장치와 긴 펌웨어 과정을 줄이고 커널을 바로 띄운다', '게스트 커널을 빼고 호스트 커널을 함께 쓴다', '메모리를 디스크에 두고 필요할 때만 읽는다', '하드웨어 가상화를 쓰지 않고 소프트웨어로만 돈다'], 0,
         '그래픽, USB, PCI 버스, 펌웨어 화면이 없고 virtio 디스크와 NIC 정도만 둔 채 커널을 바로 띄웁니다. Firecracker 는 펌웨어가 아예 없고, QEMU 의 microvm 은 아주 작은 펌웨어만 거칩니다. 게스트 **자기 커널은 그대로 있어** 격리는 VM 수준입니다. 서버리스 함수나 컨테이너를 고객마다 따로 가두는 데 씁니다. 대신 장치를 켜진 채 꽂거나, Windows 를 돌리거나, GPU 를 넘기는 일은 어렵습니다. 호스트 커널을 함께 쓰는 것은 컨테이너입니다.')
b.fill('QEMU 를 마이크로 VM 으로',
       '부트로더와 부팅 메뉴 없이 커널 파일을 바로 띄우는 마이크로 VM 의 QEMU 명령입니다. 빈칸을 채우세요.',
       '첫 빈칸은 머신 유형, 둘째 빈칸은 커널 파일을 주는 옵션입니다.',
       'qemu-system-x86_64 -M {0} -enable-kvm -m 256m -nodefaults -no-user-config -nographic \\\n  {1} vmlinux -append "console=ttyS0 root=/dev/vda" -serial stdio \\\n  -drive id=d0,file=root.img,format=raw,if=none -device virtio-blk-device,drive=d0',
       ['microvm', '-kernel', 'q35', '-bios', '-cdrom'], [0, 1],
       '`microvm` 머신에는 기본으로 PCI 가 없어서 디스크도 `virtio-blk-pci` 가 아니라 `virtio-blk-device`(virtio-mmio)로 답니다. 커널에 virtio-mmio 드라이버가 들어 있어야 합니다. `q35` 는 PCI 가 있는 보통의 머신이고, `-bios` 는 펌웨어 파일을 정하는 옵션입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''cat /srv/vm/win11.xml

# UEFI, 머신 유형, 보안 부팅은 <os> 안을 고친다
```edit /srv/vm/win11.xml
-  <os>
-    <type arch='x86_64' machine='pc-i440fx-jammy'>hvm</type>
+  <os firmware='efi'>
+    <type arch='x86_64' machine='pc-q35-6.2'>hvm</type>
+    <firmware>
+      <feature enabled='yes' name='secure-boot'/>
+      <feature enabled='yes' name='enrolled-keys'/>
+    </firmware>
```

# TPM 은 <devices> 안에 넣는다
```edit /srv/vm/win11.xml
+    <tpm model='tpm-crb'>
+      <backend type='emulator' version='2.0'/>
+    </tpm>
   </devices>
```

# 문법을 확인한다. 아무것도 안 나오면 정상이다
python3 -c "import xml.dom.minidom as m; m.parse('/srv/vm/win11.xml')"

# 옛 pc 계열에 이 기능을 요구하면 맞는 펌웨어가 없어 'Unable to find any firmware to satisfy' 라며 시작하지 못한다
# <loader secure='yes'/> 는 펌웨어가 보안 부팅을 지원한다고 알리는 표시일 뿐, 켜고 끄는 스위치가 아니다. 키가 등록되지 않은 펌웨어가 골라지면 지원은 해도 꺼져 있다
# firmware='efi' 를 쓰면 libvirt 가 맞는 OVMF 파일과 NVRAM 경로를 채워 넣는다. 경로를 손으로 적지 않아도 된다
# 이미 BIOS 로 설치한 게스트를 UEFI 로 바꾸면 부팅하지 못한다. 설치하기 전에 정한다''',
    4: EX + '''cd /srv/qmp

# 상태가 io-error 인 VM 을 찾는다. paused 는 사람이 멈춘 것이다
grep '"status"' *.status.json

# 그 VM 의 디스크마다 io-status 와 파일을 본다. ok 가 아닌 디스크를 적는다
grep -e '"device"' -e io-status -e '"file"' log01.block.json web01.block.json

cat > /tmp/ioerr.txt <<'EOF'
log01 nospace /var/lib/libvirt/images/log01.qcow2
web01 failed /var/lib/libvirt/images/web01.qcow2
EOF

# nospace 는 호스트의 디스크가 찬 것이다. 공간을 비운 뒤 virsh resume 하면 멈춘 쓰기부터 이어 간다. failed 는 그 밖의 읽기·쓰기 실패라 스토리지부터 살핀다
# virsh domstate --reason 은 이것을 paused (I/O error) 로 짧게 보여 준다. 어느 디스크인지는 virsh domblkerror 로도 본다
# QMP 로 상태를 바꾸는 명령을 직접 보내면 libvirt 가 아는 것과 어긋날 수 있다. 읽는 용도로만 쓴다''',
})

if __name__ == '__main__':
    preview(b)
