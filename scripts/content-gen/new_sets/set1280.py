import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1280: 가상화 단원 48(가상화 기초) 실습 — 1269 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘". 단원 48 은 가상화에서 실습 비율이 낮다(약 30.8%).
# 주제: 한 호스트의 CPU·디스크 I/O·메모리를 VM 끼리 나누는 설정과, 여러 호스트에 VM 을 놓는 계획. 아직 실습에 없는 일 넷.
#   1) <cputune> 의 CPU 상한: quota 는 vCPU 스레드 하나하나에 걸린다(VM 전체는 vCPU 수 × quota/period). VM 전체 상한은 global_period·global_quota
#      또는 quota = 상한 × period / vCPU 수. "2 코어로 묶었다" 며 quota=200000 을 넣은 VM 고치기, shares 는 다른 VM 대비 몇 배인지(상대 가중치)
#   2) 바쁜 데이터 디스크마다 자기 I/O 스레드: <iothreads> 개수, 디스크 <driver iothread='n'>, <cputune><iothreadpin> 을 emulatorpin 과 같은
#      보조 CPU 안에. 한가한 디스크에 잘못 걸린 iothread 걷어내기
#   3) 호스트 목록(CPU·메모리 오버커밋 비율, 호스트 몫 메모리, 점검 중 호스트)과 새 VM 목록(안티 어피니티 그룹)으로 배치표 만들기
#   4) 다른 VM 을 받아들일 메모리를 balloon 으로 비우기: dommemstat 의 available − usable 로 게스트 사용량, model='none' 은 못 줄임,
#      currentMemory 와 virsh setmem --live --config 명령
# 비교한 세트: 단원 48 의 실습 600·602(vCPU 합계·오버커밋 비율·balloon 회수량을 출력에서 계산)·603(cloud-init)·610·614·1014(vcpupin·numatune·
#   hugepages·currentMemory 를 최대보다 작게·host-passthrough)·1018·1108·1132·1138·1144(clock·에이전트 채널·boot order)·1251(blockio·smbios·kernel·
#   watchdog)·1259(지표로 vCPU·메모리 크기, 목록표)·1269(펌웨어·CPU 토폴로지), 퀴즈 380·381·394·395·406(cputune 의 shares·period·quota 개념)·407·416·417·
#   599·606, 단원 72 의 1009(on_crash·driver cache·io·bandwidth)·1010·1032·1033·1034·1036·1039·1043(steal·오버커밋)·1046·1047·1260·1270(hostdev·mtu·
#   virtio-scsi·headless)·583·584·601(vcpu·memory 값 바꾸기)·604·605·609·611·612·613·624, OpenStack 1066·1143(서버 그룹 안티 어피니티 — nova 가 고르는
#   쪽이라 여기서는 사람이 호스트 목록으로 직접 고른다). 같은 단원의 1279(다른 에이전트)는 qemu-img 중심이라 여기서는 qemu-img 를 쓰지 않는다.
#   겹치지 않게: 602 는 정해진 출력의 합계·비율·회수량만 계산하고 XML 을 고치지 않는다. 1014 는 currentMemory 를 정해 준 값으로 나누기만 하고
#   게스트 사용량·호스트 여유로 정하지 않는다. 406 은 cputune 을 퀴즈로만 묻는다.
#   겹침 grep(new_sets·migrations·02 스냅숏, 2026-12-15): <shares·period>·<quota·global_quota·iothread·iothreadpin·blkiotune·dommemstat·usable·setmem·
#   anti-affinity·안티 어피니티·배치표·placement — cputune 은 406 퀴즈와 1014 의 vcpupin 뿐, iothread 는 406 보기 한 줄뿐, 안티 어피니티는 OpenStack·k8s 에만,
#   memballoon 은 1270 의 headless 배경 XML 에만 있다. cloud-init NoCloud 의 network-config 는 샌드박스에 PyYAML 이 없어 채점이 불안해 뺐다.
# 샌드박스 linux(etude-linux, lt-d 에서 확인): python3 3.10(xml.etree 있음, yaml 모듈 없음)·sed·awk 있음. virsh·libvirt·xmllint 없음.
#   그래서 XML 은 python3(xml.etree)로 채점하고, libvirt·QEMU·게스트의 동작(cgroup 반영, balloon 이 돌려주는 양 등)은 문서 기준이라 글에서 단정하지 않는다.
#   docker exec 의 umask 가 0 이라 setup 에서 022 로 맞춘다.
# 기대값은 /var/tmp/.lab_* (위협 모델 안). 생성·채점 파이썬은 base64 로 감싸 python3 - 로 돌린다.
D = '/srv/vm'
P = '/srv/plan'


def py(src):
    return f"echo {base64.b64encode(src.encode()).decode()} | base64 -d | python3 -"


PRE = r'''import os, json, random, shutil, glob, uuid
import xml.etree.ElementTree as ET
os.umask(0o022)
for f in glob.glob('/var/tmp/.lab_*'):
    os.remove(f)
def reset(d):
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
def mac():
    return '52:54:00:%02x:%02x:%02x' % tuple(random.randrange(256) for _ in range(3))
def dom(name, vcpu, mem_kib, cur_kib=None, tune='', disks=None, balloon='virtio'):
    disks = disks or [{'path': f'/var/lib/libvirt/images/{name}.qcow2', 'tgt': 'vda'}]
    L = ["<domain type='kvm'>", f"  <name>{name}</name>", f"  <uuid>{uuid.uuid4()}</uuid>",
         f"  <memory unit='KiB'>{mem_kib}</memory>", f"  <currentMemory unit='KiB'>{cur_kib or mem_kib}</currentMemory>",
         f"  <vcpu placement='static'>{vcpu}</vcpu>"]
    L += [tune] if tune else []
    L += ["  <os>", "    <type arch='x86_64' machine='pc-q35-6.2'>hvm</type>", "    <boot dev='hd'/>", "  </os>",
          "  <features>", "    <acpi/>", "    <apic/>", "  </features>", "  <cpu mode='host-model'/>", "  <clock offset='utc'/>",
          "  <on_poweroff>destroy</on_poweroff>", "  <on_reboot>restart</on_reboot>", "  <on_crash>destroy</on_crash>",
          "  <devices>", "    <emulator>/usr/bin/qemu-system-x86_64</emulator>"]
    for d in disks:
        io = f" iothread='{d['io']}'" if d.get('io') else ''
        L += ["    <disk type='file' device='disk'>", f"      <driver name='qemu' type='qcow2' cache='none' io='native'{io}/>",
              f"      <source file='{d['path']}'/>", f"      <target dev='{d['tgt']}' bus='virtio'/>"]
        L += [f"      <serial>{d['serial']}</serial>"] if d.get('serial') else []
        L += ["    </disk>"]
    L += ["    <interface type='network'>", f"      <mac address='{mac()}'/>", "      <source network='default'/>",
          "      <model type='virtio'/>", "    </interface>",
          "    <serial type='pty'>", "      <target port='0'/>", "    </serial>", "    <console type='pty'/>"]
    if balloon == 'none':
        L += ["    <memballoon model='none'/>"]
    else:
        L += ["    <memballoon model='virtio'>", "      <stats period='10'/>", "    </memballoon>"]
    L += ["  </devices>", "</domain>", ""]
    return '\n'.join(L)
def canon(p, drop=None):
    r = ET.parse(p).getroot()
    if drop:
        drop(r)
    for e in r.iter():
        e.text = (e.text or '').strip(); e.tail = ''
    return ET.tostring(r).decode()
'''

# 채점 쪽 공통
CK = r'''import json, sys, os, re, xml.etree.ElementTree as ET
def canon(p, drop=None):
    r = ET.parse(p).getroot()
    if drop:
        drop(r)
    for e in r.iter():
        e.text = (e.text or '').strip(); e.tail = ''
    return ET.tostring(r).decode()
def root(p):
    try:
        return ET.parse(p).getroot()
    except Exception:
        sys.exit(1)
def num(e):
    try:
        return int((e.text or '').strip())
    except (AttributeError, ValueError):
        return None
'''

b = SetBuilder(1280, 'VM 끼리 호스트 자원 나누기: VM 전체 CPU 상한과 가중치, 디스크마다 I/O 스레드, 호스트에 VM 배치하기, balloon 으로 메모리 비우기',
               '한 호스트의 자원을 VM 끼리 나누는 도메인 XML 설정을 직접 고칩니다. cputune 의 quota·period(vCPU 하나에 걸리는 상한)와 global_quota·shares, '
               '디스크별 iothread 와 iothreadpin, dommemstat 로 게스트 사용량을 보고 currentMemory 를 줄이는 balloon 계획, 그리고 오버커밋 비율·안티 어피니티를 '
               '지키는 여러 호스트 배치표를 만듭니다. 샌드박스에는 libvirt 가 없어 정의 파일과 목록 파일을 직접 다룹니다.',
               'linux', '가상화', 48, 0, '⚖️',
               [{"title": "libvirt: Domain XML — CPU Tuning (cputune)", "url": "https://libvirt.org/formatdomain.html#cpu-tuning"},
                {"title": "libvirt: Domain XML — IOThreads Allocation", "url": "https://libvirt.org/formatdomain.html#iothreads-allocation"},
                {"title": "libvirt: Domain XML — Memory Allocation (currentMemory)", "url": "https://libvirt.org/formatdomain.html#memory-allocation"},
                {"title": "libvirt: Domain XML — Memory balloon device", "url": "https://libvirt.org/formatdomain.html#memory-balloon-device"},
                {"title": "virsh(1): setmem, dommemstat, schedinfo", "url": "https://libvirt.org/manpages/virsh.html"}], 1280)
b.use_case = '배치 VM 이 호스트 CPU 를 다 먹거나, DB VM 디스크가 한 스레드에 몰리거나, 새 VM 을 어느 호스트에 둘지 정하거나, 옮겨 올 VM 의 메모리를 비워야 할 때 숫자로 계획해 XML 에 넣을 수 있어요.'

# ---------------------------------------------------------------- 1 CPU 상한(quota·global_quota)과 가중치(shares)
G1 = PRE + r'''
D = '/srv/vm'; reset(D); os.makedirs(D + '/domains')
n = random.sample(range(10, 90), 4)
A, B, C, E = f'batch{n[0]}', f'report{n[1]}', f'web{n[2]}', f'dns{n[3]}'
S = random.choice([512, 1024, 2048]); k = random.choice([2, 3, 4])
nA = random.choice([4, 6, 8]); cA = random.choice([1.5, 2, 2.5, 3])
nB = random.choice([4, 8]); cB = random.choice([1, 2, 3])
nC = random.choice([2, 4])
G = 1 << 20
sh = f"  <cputune>\n    <shares>{S}</shares>\n  </cputune>"
x = {A: dom(A, nA, random.choice([4, 8]) * G, tune=sh),
     B: dom(B, nB, random.choice([4, 8]) * G, tune=f"  <cputune>\n    <shares>{S}</shares>\n    <period>100000</period>\n    <quota>{cB * 100000}</quota>\n  </cputune>"),
     C: dom(C, nC, 4 * G, tune=sh),
     E: dom(E, 2, 2 * G, tune="  <cputune>\n    <vcpupin vcpu='0' cpuset='2'/>\n    <vcpupin vcpu='1' cpuset='3'/>\n    <emulatorpin cpuset='0-1'/>\n  </cputune>")}
for v, t in x.items():
    open(f'{D}/domains/{v}.xml', 'w').write(t)
def fmt(c):
    return str(c).rstrip('0').rstrip('.') if isinstance(c, float) else str(c)
open(D + '/ticket.txt', 'w').write(
    'CPU 사용 정리 요청 (호스트 kvm03)\n'
    f'- {A}: 야간 배치. 몇 시간씩 모든 vCPU 를 100% 로 돌려 같은 호스트의 VM 이 느려진다 → VM 전체 {fmt(cA)} 코어까지\n'
    f'- {B}: 지난주에 "{cB} 코어로 묶었다" 고 했는데 지금도 {cB} 코어보다 훨씬 많이 쓴다 → VM 전체 {cB} 코어까지\n'
    f'- {C}: 손님 응답용. CPU 가 모자라 다툴 때 {A}·{B} 각각보다 {k} 배의 CPU 시간을 받게 → shares 를 {A}·{B} 의 {k} 배로. 상한은 걸지 않는다\n'
    f'- {A}·{B} 의 shares 와 {E} 는 손대지 말 것\n')
def drop(r):
    for e in r.findall('cputune'):
        r.remove(e)
can = {v: canon(f'{D}/domains/{v}.xml', drop) for v in (A, B, C)}
can[E] = canon(f'{D}/domains/{E}.xml')
json.dump({'A': A, 'B': B, 'C': C, 'E': E, 'S': S, 'k': k, 'cap': {A: cA, B: cB}, 'canon': can}, open('/var/tmp/.lab_s1', 'w'))
'''
CAP = r'''
def cap(r):
    # VM 전체가 쓸 수 있는 CPU(코어 분량). 상한이 없으면 None, 값이 잘못됐으면 -1
    n = num(r.find('vcpu'))
    ct = r.find('cputune')
    if ct is None or not n:
        return None
    caps = []
    for pt, qt, mul in (('period', 'quota', n), ('global_period', 'global_quota', 1)):
        if len(ct.findall(qt)) > 1 or len(ct.findall(pt)) > 1:
            return -1
        q = ct.find(qt)
        if q is None:
            continue
        qv = num(q)
        if qv is None:
            return -1
        if qv < 0:
            continue
        pv = num(ct.find(pt))
        if pv is None or not (1000 <= pv <= 1000000) or qv < 1000:
            return -1
        caps.append(mul * qv / pv)
    return min(caps) if caps else None
'''
C1a = CK + CAP + r'''
s = json.load(open('/var/tmp/.lab_s1'))
for v, want in s['cap'].items():
    c = cap(root(f'/srv/vm/domains/{v}.xml'))
    if c is None or c < 0 or not (want * 0.99 <= c <= want + 1e-9):
        sys.exit(1)
'''
C1b = CK + CAP + r'''
s = json.load(open('/var/tmp/.lab_s1'))
def shares(v):
    ct = root(f'/srv/vm/domains/{v}.xml').find('cputune')
    e = [] if ct is None else ct.findall('shares')
    return num(e[0]) if len(e) == 1 else None
if shares(s['A']) != s['S'] or shares(s['B']) != s['S'] or shares(s['C']) != s['S'] * s['k']:
    sys.exit(1)
sys.exit(0 if cap(root(f"/srv/vm/domains/{s['C']}.xml")) is None else 1)
'''
C1c = CK + r'''
s = json.load(open('/var/tmp/.lab_s1'))
def drop(r):
    for e in r.findall('cputune'):
        r.remove(e)
try:
    ok = all(canon(f'/srv/vm/domains/{v}.xml', None if v == s['E'] else drop) == c for v, c in s['canon'].items())
except Exception:
    sys.exit(1)
sys.exit(0 if ok and len(os.listdir('/srv/vm/domains')) == 4 else 1)
'''

b.nt('"2 코어로 묶었다" 는 VM 이 여전히 CPU 를 다 쓴다: quota 와 shares',
     f'`{D}/ticket.txt` 를 읽고 `{D}/domains/` 의 VM 정의를 고치세요.\n\n'
     '`<cputune>` 의 `period`·`quota` 는 마이크로초 단위로, "period 마다 quota 만큼만 CPU 를 쓴다" 는 상한입니다. '
     'libvirt 문서에 따르면 `quota` 는 **vCPU 스레드 하나하나**에 걸립니다. 그래서 VM 전체가 쓸 수 있는 양은 '
     '`vCPU 수 × quota ÷ period` 코어입니다. VM 전체에 한 번에 거는 상한은 `global_period`·`global_quota` 입니다. '
     '`shares` 는 단위 없는 상대 가중치로, CPU 가 모자라 다툴 때만 비율대로 나눕니다.\n\n'
     '- 티켓의 상한은 **VM 전체** 기준입니다. 정확히 그 값이거나 아주 조금(1% 안) 아래면 됩니다\n'
     '- `period`·`quota`(`global_period`·`global_quota` 도)는 짝으로 적습니다. period 는 1000~1000000, quota 는 1000 이상입니다\n'
     '- 상한을 걸지 말라는 VM 에는 양수 quota·global_quota 를 두지 않습니다\n'
     '- 티켓에서 손대지 말라는 것, `<cputune>` 밖의 설정은 그대로 둡니다',
     '`vcpu` 를 먼저 보세요. 4 vCPU VM 에 `period=100000`, `quota=200000` 이면 vCPU 하나가 2 코어까지(실제로는 1 코어가 끝)라 VM 전체로는 4 코어를 다 씁니다. '
     'VM 전체 2 코어는 `global_period=100000`, `global_quota=200000` 이거나 `quota = 2 × period ÷ 4`(=50000) 입니다. '
     'quota 가 나누어떨어지지 않으면 global 쪽이 깔끔합니다.',
     f"cd {D}; cat ticket.txt\n"
     "grep -H -e '<vcpu' -e 'period' -e 'quota' -e 'shares' domains/*.xml\n"
     "python3 - <<'EOF'\n"
     "import re, xml.etree.ElementTree as ET\n"
     "t = open('/srv/vm/ticket.txt').read()\n"
     "def tune(vm):\n"
     "    p = f'/srv/vm/domains/{vm}.xml'; tr = ET.parse(p)\n"
     "    return p, tr, tr.getroot().find('cputune')\n"
     "# VM 전체 N 코어: 잘못 넣은 vCPU 단위 period·quota 를 지우고 global_period·global_quota 로\n"
     "for vm, c in re.findall(r'^- (\\S+): .*→ VM 전체 ([0-9.]+) 코어까지', t, re.M):\n"
     "    p, tr, ct = tune(vm)\n"
     "    for tag in ('period', 'quota', 'global_period', 'global_quota'):\n"
     "        for e in ct.findall(tag):\n"
     "            ct.remove(e)\n"
     "    ET.SubElement(ct, 'global_period').text = '100000'\n"
     "    ET.SubElement(ct, 'global_quota').text = str(round(float(c) * 100000))\n"
     "    tr.write(p)\n"
     "# shares 를 다른 VM 의 k 배로\n"
     "for vm, a, k in re.findall(r'^- (\\S+): .*→ shares 를 (\\S+?)·\\S+ 의 ([0-9]+) 배로', t, re.M):\n"
     "    base = int(tune(a)[2].find('shares').text)\n"
     "    p, tr, ct = tune(vm)\n"
     "    ct.find('shares').text = str(base * int(k))\n"
     "    tr.write(p)\n"
     "EOF\n"
     "grep -H -A5 '<cputune' domains/*.xml\n\n"
     "# 실제 서버에서는 virsh schedinfo VM --set global_quota=200000 --live --config 처럼 바로 바꿀 수도 있다(virsh schedinfo VM 으로 지금 값 확인)\n"
     "# quota 만 쓰고 싶으면 quota = 코어 × period ÷ vCPU 수. 이때는 vCPU 하나도 그만큼밖에 못 써서 스레드 하나짜리 일은 더 느려진다\n"
     "# shares 는 CPU 가 남을 때는 아무 제한이 없다. 상한이 필요하면 quota 쪽이다",
     py(G1),
     [chk('VM 전체 CPU 상한이 티켓의 코어 수다', py(C1a)),
      chk('shares 가 티켓대로이고 상한 없는 VM 에 상한이 없다', py(C1b)),
      chk('cputune 밖과 손대지 말라는 VM 은 그대로다', py(C1c))])

# ---------------------------------------------------------------- 2 디스크마다 I/O 스레드
G2 = PRE + r'''
D = '/srv/vm'; reset(D); os.makedirs(D + '/domains')
vm = 'pgdb%02d' % random.randrange(10, 90)
nv = random.choice([4, 6]); base = random.choice([4, 8])
emu = random.choice(['2-3', '14-15', '2,14', '0-1'])
data = ['pgdata', 'pgwal', 'pgindex']
busy = random.sample(data, random.choice([2, 3]))
idle = [d for d in data if d not in busy] + ['archive']
order = data + ['archive']; random.shuffle(order)
first = busy[0]; wrong = 'archive'
disks = [{'path': f'/var/lib/libvirt/images/{vm}-os.qcow2', 'tgt': 'vda', 'serial': 'os'}]
for i, sname in enumerate(order):
    disks.append({'path': f'/var/lib/libvirt/images/{vm}-{sname}.qcow2', 'tgt': 'vd' + 'bcde'[i], 'serial': sname,
                  'io': 1 if sname in (first, wrong) else None})
pins = ''.join(f"    <vcpupin vcpu='{i}' cpuset='{base + i}'/>\n" for i in range(nv))
tune = f"  <iothreads>1</iothreads>\n  <cputune>\n{pins}    <emulatorpin cpuset='{emu}'/>\n  </cputune>"
open(f'{D}/domains/{vm}.xml', 'w').write(dom(vm, nv, 16 << 20, tune=tune, disks=disks))
open(D + '/ticket.txt', 'w').write(
    f'{vm} 디스크 I/O 정리 (DBA 요청)\n'
    f'- 쓰기가 몰리는 디스크(serial): {", ".join(sorted(busy))} → 디스크마다 자기 I/O 스레드를 하나씩. 두 디스크가 한 스레드를 같이 쓰지 않게\n'
    f'- 나머지 디스크({", ".join(["os"] + sorted(idle))})는 I/O 스레드를 쓰지 않는다(지금 걸려 있으면 뺀다)\n'
    f'- 쓰지 않는 I/O 스레드는 만들어 두지 않는다\n'
    f'- I/O 스레드는 vCPU 와 같은 호스트 CPU 에서 돌면 안 된다. 보조 스레드용 CPU 는 지금 emulatorpin 에 적힌 것. I/O 스레드도 모두 그 안에 고정\n'
    f'- vCPU 고정(vcpupin)·emulatorpin 과 다른 설정은 그대로\n')
def drop(r):
    for e in r.findall('iothreads'):
        r.remove(e)
    ct = r.find('cputune')
    for e in ct.findall('iothreadpin'):
        ct.remove(e)
    for d in r.iter('disk'):
        d.find('driver').attrib.pop('iothread', None)
json.dump({'vm': vm, 'busy': busy, 'emu': emu, 'canon': canon(f'{D}/domains/{vm}.xml', drop)}, open('/var/tmp/.lab_s2', 'w'))
'''
CPUSET = r'''
def cpuset(s):
    out = set()
    for part in (s or '').split(','):
        part = part.strip()
        if not part or part.startswith('^'):
            return None
        a, _, b = part.partition('-')
        if not a.isdigit() or (b and not b.isdigit()):
            return None
        out |= set(range(int(a), int(b or a) + 1))
    return out or None
'''
C2a = CK + r'''
s = json.load(open('/var/tmp/.lab_s2'))
r = root(f"/srv/vm/domains/{s['vm']}.xml")
io = r.findall('iothreads')
n = num(io[0]) if len(io) == 1 else None
if n != len(s['busy']):
    sys.exit(1)
got = {}
for d in r.iter('disk'):
    got[d.findtext('serial')] = d.find('driver').get('iothread')
ids = [got.get(b) for b in s['busy']]
if None in ids or len(set(ids)) != len(ids) or sorted(int(i) if i.isdigit() else 0 for i in ids) != list(range(1, n + 1)):
    sys.exit(1)
sys.exit(0 if all(v is None for k, v in got.items() if k not in s['busy']) else 1)
'''
C2b = CK + CPUSET + r'''
s = json.load(open('/var/tmp/.lab_s2'))
r = root(f"/srv/vm/domains/{s['vm']}.xml")
ct = r.find('cputune')
emu = cpuset(s['emu'])
pins = {}
for p in ([] if ct is None else ct.findall('iothreadpin')):
    t = p.get('iothread')
    if t in pins:
        sys.exit(1)
    pins[t] = cpuset(p.get('cpuset'))
want = {str(i) for i in range(1, len(s['busy']) + 1)}
sys.exit(0 if set(pins) == want and all(c and c <= emu for c in pins.values()) else 1)
'''
C2c = CK + r'''
s = json.load(open('/var/tmp/.lab_s2'))
def drop(r):
    for e in r.findall('iothreads'):
        r.remove(e)
    ct = r.find('cputune')
    for e in ct.findall('iothreadpin'):
        ct.remove(e)
    for d in r.iter('disk'):
        d.find('driver').attrib.pop('iothread', None)
try:
    ok = canon(f"/srv/vm/domains/{s['vm']}.xml", drop) == s['canon']
except Exception:
    sys.exit(1)
sys.exit(0 if ok and len(os.listdir('/srv/vm/domains')) == 1 else 1)
'''

b.nt('DB VM 의 바쁜 디스크마다 I/O 스레드 주기',
     f'`{D}/ticket.txt` 를 읽고 `{D}/domains/` 의 VM 정의를 고치세요.\n\n'
     'I/O 스레드(IOThread)는 virtio 디스크의 입출력을 QEMU 의 기본 처리 루프 밖, 따로 돌리는 스레드입니다. '
     '도메인 XML 에서 `<iothreads>N</iothreads>` 로 스레드 N 개(번호 1~N)를 만들고, 디스크의 `<driver ... iothread=\'번호\'/>` 로 어느 스레드를 쓸지 정합니다. '
     '스레드를 호스트 CPU 에 고정하는 것은 `<cputune>` 안의 `<iothreadpin iothread=\'번호\' cpuset=\'CPU 목록\'/>` 입니다.\n\n'
     '디스크는 `<serial>` 로 구별합니다. 티켓의 조건을 모두 맞추고, 티켓이 그대로 두라는 것은 그대로 둡니다.',
     '바쁜 디스크가 셋이면 `<iothreads>3</iothreads>` 를 두고 디스크마다 1·2·3 을 하나씩 겁니다. '
     'iothreadpin 의 cpuset 은 emulatorpin 의 cpuset 과 같은 값을 그대로 써도 됩니다. '
     '`grep -n -e iothread -e serial -e pin domains/*.xml` 로 지금 상태를 먼저 보세요.',
     f"cd {D}; cat ticket.txt\n"
     "grep -n -e iothread -e '<serial>' -e pin domains/*.xml\n"
     "python3 - <<'EOF'\n"
     "import re, glob, xml.etree.ElementTree as ET\n"
     "t = open('/srv/vm/ticket.txt').read()\n"
     "busy = re.search(r'몰리는 디스크\\(serial\\): (.*) →', t).group(1).split(', ')\n"
     "p = glob.glob('/srv/vm/domains/*.xml')[0]\n"
     "tr = ET.parse(p); r = tr.getroot()\n"
     "r.find('iothreads').text = str(len(busy))\n"
     "for d in r.iter('disk'):\n"
     "    drv = d.find('driver'); drv.attrib.pop('iothread', None)\n"
     "    if d.findtext('serial') in busy:\n"
     "        drv.set('iothread', str(busy.index(d.findtext('serial')) + 1))\n"
     "ct = r.find('cputune'); emu = ct.find('emulatorpin').get('cpuset')\n"
     "for e in ct.findall('iothreadpin'):\n"
     "    ct.remove(e)\n"
     "for i in range(1, len(busy) + 1):\n"
     "    ET.SubElement(ct, 'iothreadpin', iothread=str(i), cpuset=emu)\n"
     "tr.write(p)\n"
     "EOF\n"
     "grep -n -e iothread -e '<serial>' -e pin domains/*.xml\n\n"
     "# 실제 서버에서는 virsh edit 로 고치고 VM 을 껐다 켠다. 켜진 VM 은 virsh iothreadinfo VM 으로 스레드와 CPU 고정을 보고,\n"
     "# virsh iothreadpin VM 번호 CPU목록 --live --config 로 고정만 바꿀 수 있다\n"
     "# iothread 속성은 virtio 디스크(virtio-blk)나 virtio-scsi 컨트롤러에서 쓴다. sata·ide 디스크에는 걸 수 없다",
     py(G2),
     [chk('바쁜 디스크마다 다른 I/O 스레드를 쓰고 나머지는 안 쓴다', py(C2a)),
      chk('I/O 스레드가 모두 보조 CPU 안에 고정됐다', py(C2b)),
      chk('vcpupin·emulatorpin 과 다른 설정은 그대로다', py(C2c))])

# ---------------------------------------------------------------- 3 호스트에 VM 배치표
G3 = PRE + r'''
P = '/srv/plan'
while True:
    hosts = [f'kvm{i:02d}' for i in range(1, 6)]
    maint = random.choice(hosts)
    act = [h for h in hosts if h != maint]
    ratio = random.choice([2, 3, 4]); res = random.choice([8, 16])
    vms = []
    for i in range(3):
        vms.append({'vm': f'web{i + 1:02d}', 'vcpus': random.choice([4, 8]), 'mem': random.choice([8, 16]), 'group': 'web'})
    for i in range(2):
        vms.append({'vm': f'db{i + 1:02d}', 'vcpus': random.choice([8, 16]), 'mem': random.choice([32, 64]), 'group': 'db'})
    for i, nm in enumerate(['cache01', 'mon01']):
        vms.append({'vm': nm, 'vcpus': random.choice([2, 4]), 'mem': random.choice([8, 16, 32]), 'group': '-'})
    # 한 가지 정답을 먼저 놓고, 거기에 맞춰 호스트의 이미 쓴 양을 정한다(여유는 조금만)
    plant = {}
    for g in ('web', 'db'):
        hs = random.sample(act, sum(v['group'] == g for v in vms))
        for v, h in zip([v for v in vms if v['group'] == g], hs):
            plant[v['vm']] = h
    for v in vms:
        if v['group'] == '-':
            plant[v['vm']] = random.choice(act)
    rows, okk = [], True
    for h in hosts:
        cpus = random.choice([32, 48, 64]); mem = random.choice([192, 256, 384])
        pv = sum(v['vcpus'] for v in vms if plant[v['vm']] == h); pm = sum(v['mem'] for v in vms if plant[v['vm']] == h)
        if h == maint:
            av, am = random.randrange(0, cpus), random.randrange(0, mem // 3)
        else:
            av = cpus * ratio - pv - random.randrange(0, 4); am = mem - res - pm - random.randrange(0, 8)
        if av < 0 or am < 0:
            okk = False
        rows.append(f'{h},{"maintenance" if h == maint else "active"},{cpus},{mem},{av},{am}')
    if okk:
        break
reset(P)
open(P + '/hosts.csv', 'w').write('host,state,cpus,mem_gib,alloc_vcpus,alloc_mem_gib\n' + '\n'.join(rows) + '\n')
random.shuffle(vms)
open(P + '/new_vms.csv', 'w').write('vm,vcpus,mem_gib,group\n' + ''.join(f"{v['vm']},{v['vcpus']},{v['mem']},{v['group']}\n" for v in vms))
open(P + '/policy.txt', 'w').write(
    '# 호스트 배치 규칙 (가상화팀)\n'
    f'cpu_overcommit_ratio = {ratio}      # 호스트의 vCPU 합계(이미 쓴 것 + 새 VM) ≤ cpus × 이 값\n'
    'mem_overcommit_ratio = 1.0    # 메모리는 오버커밋하지 않는다\n'
    f'host_reserved_mem_gib = {res}    # 호스트 OS 몫. 메모리 합계(이미 쓴 것 + 새 VM) ≤ mem_gib − 이 값\n'
    '# state 가 active 가 아닌 호스트에는 놓지 않는다\n'
    '# group 이 같은 VM(- 는 그룹 없음)은 서로 다른 호스트에 놓는다(안티 어피니티)\n')
'''
C3a = r'''import sys, csv
def rd(p):
    return list(csv.DictReader(open(p)))
H = {h['host']: h for h in rd('/srv/plan/hosts.csv')}
V = {v['vm']: v for v in rd('/srv/plan/new_vms.csv')}
pol = {}
for l in open('/srv/plan/policy.txt'):
    l = l.split('#')[0]
    if '=' in l:
        k, v = l.split('='); pol[k.strip()] = float(v)
try:
    lines = [l.strip() for l in open('/srv/plan/placement.csv') if l.strip()]
except OSError:
    sys.exit(1)
if lines and lines[0].replace(' ', '').lower() == 'vm,host':
    lines = lines[1:]
pl = {}
for l in lines:
    f = [x.strip() for x in l.split(',')]
    if len(f) != 2 or f[0] in pl or f[0] not in V or f[1] not in H:
        sys.exit(1)
    pl[f[0]] = f[1]
if set(pl) != set(V):
    sys.exit(1)
'''
C3cap = C3a + r'''
for h, x in H.items():
    mine = [V[v] for v in pl if pl[v] == h]
    if not mine:
        continue
    if x['state'] != 'active':
        sys.exit(1)
    cpu = int(x['alloc_vcpus']) + sum(int(v['vcpus']) for v in mine)
    mem = int(x['alloc_mem_gib']) + sum(int(v['mem_gib']) for v in mine)
    if cpu > int(x['cpus']) * pol['cpu_overcommit_ratio'] or mem > (int(x['mem_gib']) - pol['host_reserved_mem_gib']) * pol['mem_overcommit_ratio']:
        sys.exit(1)
'''
C3aff = C3a + r'''
seen = set()
for v, h in pl.items():
    g = V[v]['group']
    if g != '-':
        if (g, h) in seen:
            sys.exit(1)
        seen.add((g, h))
'''

b.nt('새 VM 일곱 대를 규칙대로 호스트에 놓기',
     f'새 VM 들을 어느 호스트에 놓을지 정하세요. `{P}/hosts.csv` 는 호스트별 논리 CPU 수·메모리와 이미 VM 에 내준 vCPU·메모리(GiB), '
     f'`{P}/new_vms.csv` 는 새 VM 목록, `{P}/policy.txt` 는 지켜야 할 규칙입니다.\n\n'
     f'결과를 `{P}/placement.csv` 에 `VM이름,호스트` 로 한 줄에 하나씩 적으세요(첫 줄에 `vm,host` 머리말은 있어도 되고 없어도 됩니다). '
     '모든 새 VM 이 정확히 한 번씩 나와야 하고, 배치한 뒤 **모든 호스트**가 policy 의 CPU·메모리 규칙, 점검 중 호스트 제외, 같은 그룹은 다른 호스트(안티 어피니티)를 지켜야 합니다. '
     '답은 여러 가지일 수 있고 규칙만 지키면 됩니다. 호스트 여유가 빠듯해서 눈대중으로 놓으면 어딘가 넘칠 수 있습니다.',
     '호스트마다 남은 vCPU = `cpus × 비율 − alloc_vcpus`, 남은 메모리 = `mem_gib − 예약 − alloc_mem_gib` 를 먼저 표로 만드세요. '
     '큰 VM(db)부터 놓고, 막히면 앞의 선택을 바꿔 보는 작은 python 스크립트(되돌아가며 찾기)가 편합니다.',
     f"cd {P}; cat policy.txt; cat hosts.csv new_vms.csv\n"
     "python3 - <<'EOF'\n"
     "import csv\n"
     "pol = {}\n"
     "for l in open('/srv/plan/policy.txt'):\n"
     "    l = l.split('#')[0]\n"
     "    if '=' in l:\n"
     "        k, v = l.split('='); pol[k.strip()] = float(v)\n"
     "free = {}\n"
     "for h in csv.DictReader(open('/srv/plan/hosts.csv')):\n"
     "    if h['state'] == 'active':\n"
     "        free[h['host']] = [int(h['cpus']) * pol['cpu_overcommit_ratio'] - int(h['alloc_vcpus']),\n"
     "                           (int(h['mem_gib']) - pol['host_reserved_mem_gib']) * pol['mem_overcommit_ratio'] - int(h['alloc_mem_gib'])]\n"
     "vms = sorted(csv.DictReader(open('/srv/plan/new_vms.csv')), key=lambda v: -int(v['mem_gib']))\n"
     "pl = {}\n"
     "def place(i):\n"
     "    if i == len(vms):\n"
     "        return True\n"
     "    v = vms[i]; c, m = int(v['vcpus']), int(v['mem_gib'])\n"
     "    for h, f in free.items():\n"
     "        same = v['group'] != '-' and any(pl[o['vm']] == h and o['group'] == v['group'] for o in vms[:i])\n"
     "        if f[0] >= c and f[1] >= m and not same:\n"
     "            f[0] -= c; f[1] -= m; pl[v['vm']] = h\n"
     "            if place(i + 1):\n"
     "                return True\n"
     "            f[0] += c; f[1] += m; del pl[v['vm']]\n"
     "    return False\n"
     "assert place(0), '규칙을 지키는 배치가 없다'\n"
     "with open('/srv/plan/placement.csv', 'w') as o:\n"
     "    o.write('vm,host\\n' + ''.join(f'{v},{h}\\n' for v, h in sorted(pl.items())))\n"
     "EOF\n"
     "cat placement.csv\n\n"
     "# 먼저 맞는 호스트에 차례로 넣기만 하면(되돌아가지 않으면) 뒤의 큰 VM 이 들어갈 곳이 없어질 수 있다\n"
     "# 실제로는 배치 뒤 virsh -c qemu+ssh://호스트/system nodeinfo·list 로 호스트를 다시 보고, 하나씩 만들며 남은 양을 확인한다",
     py(G3),
     [chk('새 VM 이 모두 한 번씩 놓였고 모든 호스트의 CPU·메모리 규칙과 점검 중 제외를 지킨다', py(C3cap)),
      chk('같은 그룹 VM 이 같은 호스트에 없다', py(C3aff))])

# ---------------------------------------------------------------- 4 balloon 으로 메모리 비우기
G4 = PRE + r'''
D = '/srv/vm'; reset(D)
for sub in ('domains', 'stats', 'host'):
    os.makedirs(f'{D}/{sub}')
G = 1 << 20
names = random.sample(['app', 'api', 'ci', 'log', 'wiki', 'mail'], 4)
names = [f'{x}{random.randrange(10, 90)}' for x in names]
nb = 'sap%02d' % random.randrange(10, 90)
info, red = {}, 0
for v in names:
    mem = random.choice([8, 12, 16]) * G
    avail = mem - random.randrange(100, 300) * 1024
    used = int(avail * random.uniform(0.25, 0.6))
    usable = avail - used
    floor = used + G
    info[v] = {'cur': mem, 'floor': floor}
    red += mem - floor
    open(f'{D}/domains/{v}.xml', 'w').write(dom(v, random.choice([2, 4]), mem))
    open(f'{D}/stats/{v}.txt', 'w').write(
        f'actual {mem}\nswap_in 0\nswap_out 0\nmajor_fault {random.randrange(100, 9000)}\nminor_fault {random.randrange(10**6, 10**8)}\n'
        f'unused {int(usable * random.uniform(0.2, 0.5))}\navailable {avail}\nusable {usable}\nlast_update {1765800000 + random.randrange(1000)}\n'
        f'disk_caches {int(usable * random.uniform(0.3, 0.6))}\nhugetlb_pgalloc 0\nhugetlb_pgfail 0\nrss {mem + random.randrange(50, 200) * 1024}\n')
nbm = random.choice([32, 48]) * G
open(f'{D}/domains/{nb}.xml', 'w').write(dom(nb, 8, nbm, balloon='none'))
open(f'{D}/stats/{nb}.txt', 'w').write(f'actual {nbm}\nrss {nbm // 3}\n')
need = int(red * random.uniform(0.45, 0.75))
M = need // G + random.randrange(2, 5); R = 2
mavail = (M + R) * G - need
total = random.choice([128, 192]) * G
open(f'{D}/host/meminfo', 'w').write(
    f'MemTotal:       {total} kB\nMemFree:        {mavail - random.randrange(1, 3) * G} kB\nMemAvailable:   {mavail} kB\n'
    f'Buffers:        {random.randrange(100, 900) * 1024} kB\nCached:         {random.randrange(2, 6) * G} kB\nSwapTotal:      0 kB\nSwapFree:       0 kB\n')
inc = 'erp%02d' % random.randrange(10, 90)
open(D + '/ticket.txt', 'w').write(
    f'다른 호스트 점검으로 {inc}(메모리 {M} GiB)를 오늘 밤 이 호스트로 옮겨 와야 한다. 옮겨 온 뒤에도 호스트 MemAvailable 이 {R} GiB 이상 남아야 한다\n'
    f'- 호스트의 지금 /proc/meminfo: {D}/host/meminfo\n'
    f'- 이 호스트 VM 의 virsh dommemstat 결과: {D}/stats/VM.txt (값은 KiB)\n'
    '- 모자라는 만큼 이 호스트 VM 들의 메모리를 balloon 으로 줄인다. 계산은 단순하게, 줄인 양만큼 MemAvailable 이 는다고 본다\n'
    '- VM 마다 게스트가 지금 쓰는 양(available − usable)에 1 GiB 를 더한 만큼은 남길 것\n'
    "- balloon 장치가 없는(memballoon model='none') VM 은 줄일 수 없다. 그 VM 정의는 손대지 말 것\n"
    '- 최대 메모리(<memory>)는 그대로. 줄인 값은 정의의 <currentMemory> 에 적고(--config 에 해당),\n'
    f'  켜진 VM 에 바로 줄일 명령을 {D}/setmem.sh 에 virsh setmem VM 크기 --live --config 로 줄인 VM 마다 한 줄씩 적는다(실행은 내가 한다)\n')
def drop(r):
    for e in r.findall('currentMemory'):
        r.remove(e)
can = {v: canon(f'{D}/domains/{v}.xml', drop) for v in names}
can[nb] = canon(f'{D}/domains/{nb}.xml')
json.dump({'info': info, 'need': need, 'nb': nb, 'canon': can}, open('/var/tmp/.lab_s4', 'w'))
'''
KIB = r'''
U = {'b': 1 / 1024, 'bytes': 1 / 1024, 'k': 1, 'kib': 1, 'kb': 1000 / 1024, 'm': 1024, 'mib': 1024, 'mb': 1e6 / 1024,
     'g': 1024 ** 2, 'gib': 1024 ** 2, 'gb': 1e9 / 1024}
def cur(v):
    e = root(f'/srv/vm/domains/{v}.xml').findall('currentMemory')
    if len(e) != 1 or num(e[0]) is None:
        return None
    u = (e[0].get('unit') or 'KiB').lower()
    return num(e[0]) * U[u] if u in U else None
'''
C4a = CK + KIB + r'''
s = json.load(open('/var/tmp/.lab_s4'))
tot = 0
for v, i in s['info'].items():
    c = cur(v)
    if c is None or not (i['floor'] <= c <= i['cur']):
        sys.exit(1)
    tot += i['cur'] - c
sys.exit(0 if tot >= s['need'] else 1)
'''
C4b = CK + KIB + r'''
s = json.load(open('/var/tmp/.lab_s4'))
try:
    lines = [l.split('#')[0].split() for l in open('/srv/vm/setmem.sh')]
except OSError:
    sys.exit(1)
lines = [l for l in lines if l]
want = {v: cur(v) for v, i in s['info'].items() if cur(v) is not None and cur(v) != i['cur']}
got = {}
for l in lines:
    if l[:2] != ['virsh', 'setmem'] or len(l) != 6 or {'--live', '--config'} != set(l[4:]):
        sys.exit(1)
    m = re.fullmatch(r'([0-9]+)([A-Za-z]*)', l[3])
    if not m or m.group(2).lower() not in U and m.group(2) != '' or l[2] in got:
        sys.exit(1)
    got[l[2]] = int(m.group(1)) * U[m.group(2).lower() or 'k']
sys.exit(0 if want and got == want else 1)
'''
C4c = CK + r'''
s = json.load(open('/var/tmp/.lab_s4'))
def drop(r):
    for e in r.findall('currentMemory'):
        r.remove(e)
try:
    ok = all(canon(f'/srv/vm/domains/{v}.xml', None if v == s['nb'] else drop) == c for v, c in s['canon'].items())
except Exception:
    sys.exit(1)
sys.exit(0 if ok and len(os.listdir('/srv/vm/domains')) == len(s['canon']) else 1)
'''

b.nt('옮겨 올 VM 자리를 balloon 으로 비우기',
     f'`{D}/ticket.txt` 를 읽고 그대로 하세요. VM 정의는 `{D}/domains/` 에 있습니다.\n\n'
     '`<memory>` 는 VM 의 최대 메모리, `<currentMemory>` 는 지금 게스트에 준 양입니다. 그 차이만큼을 게스트 안의 balloon 드라이버가 붙잡아 호스트에 돌려줍니다. '
     '`virsh dommemstat` 의 `actual` 은 지금 balloon 크기(게스트에 준 양), `available` 은 게스트가 보는 전체 메모리, '
     '`usable` 은 게스트가 스왑 없이 더 쓸 수 있는 양입니다(값은 KiB).\n\n'
     '- 얼마를 줄여야 하는지는 티켓과 `meminfo` 의 `MemAvailable` 로 계산합니다\n'
     '- VM 마다 남길 최소량을 지키면 어느 VM 에서 얼마씩 줄이든 됩니다\n'
     '- 티켓이 손대지 말라는 것과 `<currentMemory>` 밖은 그대로 둡니다',
     '줄여야 할 양 = (옮겨 올 VM 메모리 + 남길 MemAvailable) − 지금 MemAvailable, 모두 KiB 로 바꿔 계산합니다(1 GiB = 1048576 KiB). '
     'VM 마다 줄일 수 있는 양 = actual − (available − usable + 1048576). '
     '`virsh setmem` 의 크기는 단위를 안 쓰면 KiB 입니다.',
     f"cd {D}; cat ticket.txt; grep MemAvailable host/meminfo; grep -H memballoon domains/*.xml\n"
     "python3 - <<'EOF'\n"
     "import re, glob, os, xml.etree.ElementTree as ET\n"
     "G = 1048576\n"
     "t = open('/srv/vm/ticket.txt').read()\n"
     "M, R = map(int, re.search(r'메모리 ([0-9]+) GiB.*MemAvailable 이 ([0-9]+) GiB', t).groups())\n"
     "avail = int(re.search(r'MemAvailable:\\s+([0-9]+)', open('/srv/vm/host/meminfo').read()).group(1))\n"
     "need = (M + R) * G - avail\n"
     "print('줄일 양 KiB', need)\n"
     "cmds = []\n"
     "for p in sorted(glob.glob('/srv/vm/domains/*.xml')):\n"
     "    tr = ET.parse(p); r = tr.getroot(); vm = r.findtext('name')\n"
     "    if r.find('devices/memballoon').get('model') == 'none' or need <= 0:\n"
     "        continue\n"
     "    st = dict(l.split() for l in open(f'/srv/vm/stats/{vm}.txt'))\n"
     "    floor = int(st['available']) - int(st['usable']) + G\n"
     "    cut = min(int(st['actual']) - floor, need)\n"
     "    new = int(st['actual']) - cut; need -= cut\n"
     "    cm = r.find('currentMemory'); cm.set('unit', 'KiB'); cm.text = str(new)\n"
     "    tr.write(p)\n"
     "    cmds.append(f'virsh setmem {vm} {new} --live --config')\n"
     "assert need <= 0, '줄일 수 있는 양이 모자란다'\n"
     "open('/srv/vm/setmem.sh', 'w').write('\\n'.join(cmds) + '\\n')\n"
     "EOF\n"
     "cat setmem.sh; grep -H currentMemory domains/*.xml\n\n"
     "# 실제 서버에서는 setmem 뒤 virsh dommemstat VM 의 actual 이 새 값까지 내려왔는지 본다. 게스트 드라이버가 없거나 게스트가 그만큼 내놓지 못하면 덜 줄 수 있다\n"
     "# balloon 장치가 없는 VM(hugepages·패스스루 VM 에서는 끄기도 한다)은 setmem 으로 줄일 수 없어 계획에서 뺀다",
     py(G4),
     [chk('VM 마다 최소량을 지키며 모자라는 만큼 줄였다', py(C4a)),
      chk('setmem.sh 가 줄인 VM 마다 XML 과 같은 크기로 --live --config 한 줄이다', py(C4b)),
      chk('balloon 없는 VM, <memory> 와 다른 설정은 그대로다', py(C4c))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/vm
cat ticket.txt
grep -e '<vcpu' -e shares -e period -e quota domains/*.xml

# vi 로 열어 고친다. VM 전체 3 코어 = global_quota 가 global_period 의 3 배
```edit /srv/vm/domains/batch83.xml
     <shares>1024</shares>
+    <global_period>100000</global_period>
+    <global_quota>300000</global_quota>
   </cputune>
```

# 이 VM 의 quota 는 vCPU 하나하나에 걸려 있었다. vCPU 가 8개라 상한이 8배로 풀린다. 전체 상한으로 바꾼다
```edit /srv/vm/domains/report84.xml
     <shares>1024</shares>
-    <period>100000</period>
-    <quota>200000</quota>
+    <global_period>100000</global_period>
+    <global_quota>200000</global_quota>
   </cputune>
```

# batch 의 shares 1024 의 2 배
```edit /srv/vm/domains/web37.xml
-    <shares>1024</shares>
+    <shares>2048</shares>
```

# 실제 서버에서는 virsh schedinfo VM --set global_quota=200000 --live --config 처럼 바로 바꿀 수도 있다(virsh schedinfo VM 으로 지금 값 확인)
# quota 만 쓰고 싶으면 quota = 코어 × period ÷ vCPU 수. 이때는 vCPU 하나도 그만큼밖에 못 써서 스레드 하나짜리 일은 더 느려진다
# shares 는 CPU 가 남을 때는 아무 제한이 없다. 상한이 필요하면 quota 쪽이다''',
    2: EX + '''cd /srv/vm/domains
cat ../ticket.txt

# 지금 걸려 있는 iothread 를 모두 떼고, 스레드 수를 바쁜 디스크 수로 맞춘다
sed -i "s| iothread='1'||" pgdb33.xml
sed -i 's|<iothreads>1<|<iothreads>3<|' pgdb33.xml

# 바쁜 디스크의 driver 줄 번호를 본다. serial 바로 위에 나온 driver 가 그 디스크 것이다
grep -n -e '<driver' -e '<serial>' pgdb33.xml

# 그 줄에만 번호를 하나씩 건다. 편집기로 고쳐도 된다
# pgdata
sed -i "39s|io='native'|io='native' iothread='1'|" pgdb33.xml
# pgindex
sed -i "51s|io='native'|io='native' iothread='2'|" pgdb33.xml
# pgwal
sed -i "57s|io='native'|io='native' iothread='3'|" pgdb33.xml

# vi 로 열어 emulatorpin 과 같은 CPU 에 고정한다
```edit /srv/vm/domains/pgdb33.xml
     <emulatorpin cpuset='2-3'/>
+    <iothreadpin iothread='1' cpuset='2-3'/>
+    <iothreadpin iothread='2' cpuset='2-3'/>
+    <iothreadpin iothread='3' cpuset='2-3'/>
```

grep -n -e iothread -e '<serial>' pgdb33.xml

# 실제 서버에서는 virsh edit 로 고치고 VM 을 껐다 켠다. 켜진 VM 은 virsh iothreadinfo VM 으로 스레드와 CPU 고정을 보고,
# virsh iothreadpin VM 번호 CPU목록 --live --config 로 고정만 바꿀 수 있다
# iothread 속성은 virtio 디스크(virtio-blk)나 virtio-scsi 컨트롤러에서 쓴다. sata·ide 디스크에는 걸 수 없다''',
    3: EX + '''cd /srv/plan
cat policy.txt hosts.csv

# 놓을 수 있는 호스트마다 남은 vCPU 와 남은 메모리를 구한다. 비율(4)과 예약 16 GiB 는 policy.txt 값이다
awk -F, '$2 == "active" {print $1, "vCPU", $3 * 4 - $5, "메모리", $4 - 16 - $6}' hosts.csv

# 새 VM 을 메모리가 큰 것부터 본다
sort -t, -k3 -nr new_vms.csv

# 큰 VM 부터 남은 양에서 빼며 놓는다. 같은 그룹은 다른 호스트에 둔다. 막히면 앞에서 놓은 것을 옮겨 본다
cat > placement.csv <<'EOF'
vm,host
cache01,kvm02
db01,kvm03
db02,kvm05
mon01,kvm03
web01,kvm03
web02,kvm01
web03,kvm02
EOF

# 먼저 맞는 호스트에 차례로 넣기만 하면(되돌아가지 않으면) 뒤의 큰 VM 이 들어갈 곳이 없어질 수 있다
# 실제로는 배치 뒤 virsh -c qemu+ssh://호스트/system nodeinfo·list 로 호스트를 다시 보고, 하나씩 만들며 남은 양을 확인한다''',
    4: EX + '''cd /srv/vm
cat ticket.txt
grep MemAvailable host/meminfo
grep memballoon domains/*.xml

# 모자라는 양(KiB) = (옮겨 올 16 GiB + 남길 2 GiB) - 지금 MemAvailable
echo $(((16 + 2) * 1048576 - 6021331))

# VM 마다 지금 양과 줄일 수 있는 양을 본다. balloon 이 없는 VM(sap60)은 뺀다
for f in stats/*.txt; do
  awk '{v[$1] = $2} END {print FILENAME, v["actual"], v["actual"] - (v["available"] - v["usable"] + 1048576)}' $f
done

# 합이 12853037 이 될 때까지 앞에서부터 줄인다. 새 값은 지금 양에서 줄일 양을 뺀 것이다
sed -i '/<currentMemory/s/16777216/10459739/' domains/api64.xml
sed -i '/<currentMemory/s/16777216/10241656/' domains/ci67.xml

cat > setmem.sh <<'EOF'
virsh setmem api64 10459739 --live --config
virsh setmem ci67 10241656 --live --config
EOF

# 실제 서버에서는 setmem 뒤 virsh dommemstat VM 의 actual 이 새 값까지 내려왔는지 본다. 게스트 드라이버가 없거나 게스트가 그만큼 내놓지 못하면 덜 줄 수 있다
# balloon 장치가 없는 VM(hugepages·패스스루 VM 에서는 끄기도 한다)은 setmem 으로 줄일 수 없어 계획에서 뺀다''',
}, vi=[1, 2])

if __name__ == '__main__':
    preview(b)
