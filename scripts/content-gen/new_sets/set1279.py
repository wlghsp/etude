# 세트 1279: 가상화 단원 48(가상화 기초) 실습 — 1269 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘". 단원 48 은 실습 비율이 약 30.8% 로 아직 낮다.
#   같은 단원의 1280 을 다른 에이전트가 같이 쓰므로 이 세트는 qemu-img 중심 주제만 맡는다.
# 주제: 진짜 qemu-img(·qemu-nbd) 로 하는, 아직 실습에 없는 디스크 운영 넷.
#   1) 내부 스냅샷 보존 정책 적용: 디스크 둘에서 auto- 스냅샷을 최근 K 일만 남기고 지우기(qemu-img snapshot -d), 같은 이름이 둘이면 나중 것만,
#      사람이 찍은 스냅샷은 남기기
#   2) 증분 백업 계획: 디스크마다 백업용 dirty bitmap 상태(auto·disabled·in-use·없음)를 읽고, 쓸 수 있는 비트맵은 qemu-nbd -B 로 내보내
#      qemu-img map 의 x-dirty-bitmap 으로 바뀐 바이트를 세어 증분·전체를 정한다
#   3) 그대로 raw 로 남아야 하는 DB 디스크에 qcow2 메타데이터를 붙여(외부 데이터 파일 data_file, data_file_raw=on) 비트맵 달기
#   4) 백업을 기존 LUKS 암호화 볼륨에 되돌리기: 볼륨을 다시 만들지 않고 비밀값으로 resize 한 뒤 convert -n --target-image-opts
# 비교한 세트: 단원 48 의 실습 600·602·603·610·614·1014·1018·1108(compare·map·qemu-io COW·bitmap --add/--remove·LUKS 만들기·--shrink)·1132(driver type·
#   외부 스냅샷 손으로·UEFI 백업 목록·NAT)·1138·1144·1251·1259(preallocation·파티션 떼기·사이징·목록표)·1269(0 클러스터 되찾기·convert -B·파일시스템까지 늘리기·
#   펌웨어·토폴로지), 퀴즈 380·381·394·395·406·407·416·417·599·606, 단원 72 의 459·460(qemu-img 퀴즈)·1032·1033·1036(체인·snapshot -c/-l/-a 되돌리기·rebase -u·
#   commit)·1039(씬 합계·measure·resize·check -r)·1046·1047(amend compat·convert -c)·1260(convert -l 스냅샷 꺼내기·LUKS 키 바꾸기·안전한 rebase·preallocation)·1270.
#   겹치지 않게: 스냅샷은 만들기·되돌리기·꺼내기(1036·1260) 대신 지우기(-d)와 보존 규칙만, 비트맵은 달기·떼기(1108) 대신 상태 읽기와 바뀐 양 세기만,
#   LUKS 는 만들기(1108)·키 바꾸기(1260) 대신 기존 볼륨에 내용 되돌리기만 다룬다. 겹침 grep(new_sets·migrations·02 스냅숏, 2026-12-15):
#   'snapshot -d'·qemu-nbd·x-dirty-bitmap·dirty-bitmap·target-image-opts·data_file_raw·외부 데이터 파일·'bitmap --disable'·inconsistent·스냅샷 보존 — 모두 없다
#   (data_file 은 MariaDB 의 innodb_temp_data_file_path 뿐, 'convert -n' 도 없다).
# 샌드박스 linux(etude-linux, lt-a 에서 확인): qemu-img·qemu-io·qemu-nbd 6.2, python3 있음. KVM·libvirt·virsh·qemu-storage-daemon·nbdinfo·zstd 없음.
#   확인한 동작(qemu-img 6.2):
#   - 내부 스냅샷은 같은 이름으로 또 만들 수 있다. snapshot -d 이름 은 같은 이름 가운데 ID 가 작은 것 하나를 지운다. -d 에 ID 숫자를 주면
#     'snapshot not found' 로 실패했다. 지워도 남은 스냅샷의 ID 는 바뀌지 않는다.
#   - qemu-io 로 쓴 곳은 켜진(auto) 영구 비트맵에 표시된다. qemu-io 를 abort 로 죽이면 비트맵이 in-use 로 남고, qemu-nbd -B 가
#     "Bitmap ... is inconsistent and cannot be used" 로 거절한다. --disable 로 끈 비트맵은 flags 가 비고 qemu-nbd -B 로는 내보내진다.
#   - qemu-nbd -r -B 비트맵 -k 소켓 --fork 뒤 qemu-img map --image-opts driver=nbd,...,x-dirty-bitmap=qemu:dirty-bitmap:이름 에서
#     표시된(바뀐) 곳이 "data": false 로 나온다(64 KiB 단위). -t 없이 띄운 qemu-nbd 는 첫 접속이 끝나면 내려간다.
#   - qemu-img create -o data_file=있는파일 은 그 파일을 비운다(데이터가 사라짐). data_file=임시,data_file_raw=on 으로 만들면 모든 클러스터가
#     같은 위치로 잡히고, amend -o data_file=진짜파일 로 바꾸면 raw 내용이 그대로 보인다(compare 같음, raw 의 md5·inode 그대로).
#     상대 경로 data_file 은 qcow2 가 있는 폴더가 아니라 여는 쪽의 현재 디렉터리 기준으로 풀렸다(다른 곳에서 열면 'Could not open'). 그래서 절대 경로를 요구한다.
#   - LUKS qcow2 는 비밀값 없이 resize 하면 'Parameter encrypt.key-secret is required' 로 거절, --object secret + --image-opts 로는 된다.
#     convert -n 은 대상이 작으면 'output file is smaller than input file' 로 거절하고, 대상의 옛 데이터를 0 으로 덮어 compare 가 같아진다.
#     -n 없이 같은 경로로 convert 하면 암호화되지 않은 qcow2 가 된다.
#   libvirt·백업 도구의 동작은 문서 기준이라 글에서 단정하지 않는다. docker exec 의 umask 가 0 이라 setup 에서 022 로 맞춘다.
# 기대값은 /var/tmp/.lab_* (위협 모델 안). 생성·채점 파이썬은 base64 로 감싸 python3 - 로 돌린다.
import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *

D = '/srv/vm'


def py(src):
    return f"echo {base64.b64encode(src.encode()).decode()} | base64 -d | python3 -"


PRE = r'''import os, json, random, shutil, subprocess, glob, hashlib, tempfile, datetime, secrets
os.umask(0o022)
D = '/srv/vm'
I = D + '/images'
for p in (D, '/srv/backup'):
    shutil.rmtree(p, ignore_errors=True)
for f in glob.glob('/var/tmp/.lab_*'):
    shutil.rmtree(f) if os.path.isdir(f) else os.remove(f)
os.makedirs(I)
os.chdir(I)
def sh(*a, inp=None):
    return subprocess.run(a, check=True, input=inp, capture_output=True, text=True).stdout
def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()
def info(p):
    return json.loads(sh('qemu-img', 'info', '--output=json', p))
def pat():
    return '0x%02x' % random.randrange(0x21, 0x7f)
'''

CK = r'''import json, sys, os, hashlib, subprocess, tempfile, shutil
def md5f(p):
    try:
        return hashlib.md5(open(p, 'rb').read()).hexdigest()
    except OSError:
        return None
def run(*a, cwd='/'):
    return subprocess.run(a, capture_output=True, text=True, cwd=cwd)
def info(p):
    r = run('qemu-img', 'info', '-U', '--output=json', p)
    return json.loads(r.stdout) if r.returncode == 0 else None
'''

b = SetBuilder(1279, 'qemu-img 로 디스크 운영하기: 스냅샷 보존 정책, 비트맵으로 증분 백업 계획, raw 디스크에 비트맵 달기, 암호화 볼륨에 백업 되돌리기',
               '진짜 qemu-img·qemu-nbd 로 VM 디스크를 운영합니다. 쌓인 내부 스냅샷을 보존 규칙대로 지우고, dirty bitmap 의 상태와 바뀐 양을 읽어 증분·전체 백업을 정합니다. '
               'raw 로 남아야 하는 디스크에는 외부 데이터 파일로 qcow2 메타데이터를 붙여 비트맵을 달고, 백업을 기존 LUKS 볼륨에 다시 만들지 않고 되돌립니다.',
               'linux', '가상화', 48, 0, '🧩',
               [{"title": "qemu-img(1)", "url": "https://www.qemu.org/docs/master/tools/qemu-img.html"},
                {"title": "qemu-nbd(8)", "url": "https://www.qemu.org/docs/master/tools/qemu-nbd.html"},
                {"title": "Dirty Bitmaps and Incremental Backup", "url": "https://www.qemu.org/docs/master/interop/bitmaps.html"},
                {"title": "QEMU block drivers: qcow2 (data_file)", "url": "https://www.qemu.org/docs/master/system/qemu-block-drivers.html"}], 1279)
b.use_case = '스냅샷이 쌓여 디스크가 커질 때, 오늘 밤 백업을 증분으로 할지 정할 때, raw 디스크에도 증분 백업을 붙일 때, 암호화 볼륨을 백업에서 살릴 때 qemu-img 로 직접 처리할 수 있어요.'

# ---------------------------------------------------------------- 1 스냅샷 보존 정책
G1 = PRE + r'''
vm = random.choice(['erp', 'crm', 'pay', 'wiki', 'git', 'hr', 'mail']) + '%02d' % random.randrange(1, 30)
K = random.randint(2, 4)
N = random.randint(K + 3, K + 5)
end = datetime.date(2026, 12, random.randint(8, 14))
dates = [(end - datetime.timedelta(days=N - 1 - i)).isoformat() for i in range(N)]
os_d, data_d = f'{vm}-os.qcow2', f'{vm}-data.qcow2'
for d in (os_d, data_d):
    sh('qemu-img', 'create', '-q', '-f', 'qcow2', d, '32M')
def wr(d):
    sh('qemu-io', '-c', f'write -P {pat()} {random.randrange(0, 31)}M 512k', d)
man_os = 'before-kernel-5.15.0-%d' % random.randrange(100, 130)
man_data = 'pre-migration'
day_os, day_data = random.randrange(0, N - K), random.randrange(0, N - K)
dup = random.randrange(N - K, N)  # 남길 날짜 하나에 두 번 찍혔다(첫 번째 실패 뒤 다시 돌림)
for i, day in enumerate(dates):
    for d in (os_d, data_d):
        wr(d)
        sh('qemu-img', 'snapshot', '-c', f'auto-{day}', d)
    if i == dup:
        wr(data_d); sh('qemu-img', 'snapshot', '-c', f'auto-{day}', data_d)
    if i == day_os:
        wr(os_d); sh('qemu-img', 'snapshot', '-c', man_os, os_d)
    if i == day_data:
        wr(data_d); sh('qemu-img', 'snapshot', '-c', man_data, data_d)
for d in (os_d, data_d):
    wr(d)
keepd = set(dates[-K:])
exp, md = {}, {}
t = tempfile.mkdtemp(dir='/var/tmp')
for d in (os_d, data_d):
    sn = info(d)['snapshots']
    keep = [s for s in sn if not s['name'].startswith('auto-')]
    for day in keepd:
        same = [s for s in sn if s['name'] == f'auto-{day}']
        keep.append(max(same, key=lambda s: int(s['id'])))
    exp[f'{I}/{d}'] = sorted([s['id'], s['name']] for s in keep)
    for s in keep:
        sh('qemu-img', 'convert', '-O', 'raw', '-l', f'snapshot.id={s["id"]}', d, t + '/x')
        md[f'{I}/{d}#{s["id"]}'] = md5(t + '/x')
    sh('qemu-img', 'convert', '-O', 'raw', d, t + '/x')
    md[f'{I}/{d}#now'] = md5(t + '/x')
shutil.rmtree(t)
open(D + '/ticket.txt', 'w').write(
    f'VM {vm} 의 디스크({os_d}, {data_d})에 밤마다 내부 스냅샷이 쌓여 이미지가 계속 커진다. VM 은 정비 중이라 꺼져 있다\n'
    f'보존 규칙(두 디스크 모두):\n'
    f'- 자동 스냅샷(이름 auto-YYYY-MM-DD)은 가장 최근 날짜 {K}개만 남기고 나머지는 지운다\n'
    f'- 같은 날짜가 두 번 찍혀 이름이 같은 스냅샷이 둘이면, 나중에 찍힌 것(ID 가 큰 것) 하나만 남긴다\n'
    f'- auto- 로 시작하지 않는 스냅샷은 사람이 찍은 것이라 날짜와 상관없이 모두 남긴다\n'
    f'- 지금 디스크 내용과 남기는 스냅샷의 내용은 바뀌면 안 된다(되돌리기 -a 금지)\n')
json.dump({'exp': exp, 'md5': md}, open('/var/tmp/.lab_s1', 'w'))
'''
C1 = CK + r'''
s = json.load(open('/var/tmp/.lab_s1'))
p = [x for x in s['exp'] if x.endswith(sys.argv[1])][0]
i = info(p)
if not i:
    sys.exit(1)
got = sorted([x['id'], x['name']] for x in i.get('snapshots', []))
sys.exit(0 if got == s['exp'][p] else 1)
'''
C1c = CK + r'''
s = json.load(open('/var/tmp/.lab_s1'))
t = tempfile.mkdtemp(dir='/var/tmp')
ok = True
for k, h in s['md5'].items():
    p, sid = k.split('#')
    a = ['qemu-img', 'convert', '-U', '-O', 'raw'] + ([] if sid == 'now' else ['-l', f'snapshot.id={sid}']) + [p, t + '/x']
    if run(*a).returncode != 0 or md5f(t + '/x') != h:
        ok = False
        break
shutil.rmtree(t, ignore_errors=True)
sys.exit(0 if ok else 1)
'''


def c1(suffix):
    return f"{py(C1).replace(' | python3 -', '')} | python3 - {suffix}"


b.nt('쌓인 내부 스냅샷을 보존 규칙대로 지우기',
     f'`{D}/ticket.txt` 를 읽으세요. 디스크는 `{D}/images/` 에 있습니다. qcow2 의 **내부 스냅샷**은 이미지 파일 안에 들어 있어 '
     '지우지 않으면 옛 데이터가 계속 공간을 붙잡습니다.\n\n'
     '두 디스크에 티켓의 보존 규칙을 적용하세요.\n\n'
     '- 남길 스냅샷: 디스크마다 최근 날짜의 `auto-` 스냅샷(같은 이름이 둘이면 ID 가 큰 것 하나), 그리고 `auto-` 가 아닌 스냅샷 전부\n'
     '- 지금 디스크 내용과 남기는 스냅샷의 내용은 그대로여야 합니다',
     '`qemu-img snapshot -l 이미지` 로 ID·이름(TAG)을 보고, `qemu-img snapshot -d 이름 이미지` 로 지웁니다. '
     '이 버전의 `-d` 는 이름으로 찾습니다. 같은 이름이 둘일 때 어느 쪽이 지워지는지는 한 번 지운 뒤 `-l` 로 ID 를 보고 확인하세요.',
     f"cd {D}/images; cat ../ticket.txt\n"
     "K=$(sed -n 's/.*가장 최근 날짜 \\([0-9]*\\)개.*/\\1/p' ../ticket.txt)\n"
     "for f in *.qcow2; do\n"
     "  qemu-img snapshot -l $f\n"
     "  keep=$(qemu-img snapshot -l $f | awk '$2 ~ /^auto-/ {print $2}' | sort -u | tail -n $K)\n"
     "  # 남길 날짜가 아닌 auto- 는 모두 지운다(같은 이름이 두 줄이면 두 번 지운다)\n"
     "  for n in $(qemu-img snapshot -l $f | awk '$2 ~ /^auto-/ {print $2}'); do\n"
     "    echo \"$keep\" | grep -qx \"$n\" || qemu-img snapshot -d $n $f\n"
     "  done\n"
     "  # 남길 날짜인데 이름이 둘이면 한 번 더 지운다: -d 는 같은 이름 중 ID 가 작은(먼저 찍힌) 것을 지운다\n"
     "  for n in $(qemu-img snapshot -l $f | awk '$2 ~ /^auto-/ {print $2}' | sort | uniq -d); do qemu-img snapshot -d $n $f; done\n"
     "  qemu-img snapshot -l $f\n"
     "done\n\n"
     "# 지운다고 이미지 파일이 바로 작아지지는 않는다. 풀린 클러스터는 이미지 안에서 다시 쓰인다\n"
     "# convert 로 새로 쓰면 파일은 줄지만 내부 스냅샷이 모두 빠진다(남길 스냅샷이 있으면 쓰지 않는다)\n"
     "# 켜진 VM 이라면 qemu-img 대신 virsh snapshot-delete 로 지운다(실행 중인 이미지를 qemu-img 로 바꾸면 깨질 수 있다)",
     py(G1),
     [chk('OS 디스크에 남은 스냅샷이 규칙과 같다', c1('-os.qcow2')),
      chk('데이터 디스크에 남은 스냅샷이 규칙과 같다(같은 이름은 나중 것)', c1('-data.qcow2')),
      chk('지금 디스크 내용과 남긴 스냅샷의 내용이 그대로다', py(C1c))])

# ---------------------------------------------------------------- 2 비트맵으로 증분 백업 계획
G2 = PRE + r'''
T = random.choice([25, 30, 40])
BM = random.choice(['since-full', 'backup-base', 'last-full'])
G = 65536
cases = ['inc', 'inc', 'big', 'inuse', 'disabled', 'missing']
random.shuffle(cases)
names = random.sample(['erp', 'crm', 'hr', 'pay', 'wiki', 'git', 'ci', 'mon', 'log', 'vpn', 'dns', 'ldap'], 6)
exp, md = {}, {}
for nm, c in zip(names, cases):
    f = f'{nm}{random.randrange(1, 40):02d}.qcow2'
    size = random.choice([64, 96, 128]) << 20
    sh('qemu-img', 'create', '-q', '-f', 'qcow2', f, str(size))
    sh('qemu-io', '-c', f'write -P {pat()} 0 8M', f)
    sh('qemu-img', 'bitmap', '--add', f, 'weekly-2026-11' if c == 'missing' else BM)
    dirty = set()
    def wr(n, hi=900):
        a = []
        for _ in range(n):
            ln = random.randrange(8, hi) * 1024 + random.choice([0, 512, 3584])
            off = random.randrange(0, size - ln, 512)
            a += ['-c', f'write -P {pat()} {off} {ln}']
            dirty.update(range(off // G, (off + ln - 1) // G + 1))
        return a
    if c == 'inc':
        while True:
            dirty.clear(); a = wr(random.randint(4, 9))
            if len(dirty) * G * 100 <= (T - 8) * size:
                break
        sh('qemu-io', *a, f)
    elif c == 'big':
        a = []
        while len(dirty) * G * 100 < (T + 8) * size:
            a += wr(1, 4096)
        sh('qemu-io', *a, f)
    elif c == 'disabled':
        sh('qemu-io', *wr(3), f)
        sh('qemu-img', 'bitmap', '--disable', f, BM)
        sh('qemu-io', *wr(3), f)
    elif c == 'inuse':
        subprocess.run(['qemu-io', *wr(3), '-c', 'abort', f], capture_output=True)
    else:
        sh('qemu-io', *wr(4), f)
    exp[f] = ['inc', len(dirty) * G] if c == 'inc' else ['full', size]
    md[f'{I}/{f}'] = md5(f)
open(D + '/backup.conf', 'w').write(f'# 밤 백업 설정\nbitmap = {BM}\nfull_if_changed_pct = {T}\nplan = {D}/backup-plan.txt\n')
open(D + '/ticket.txt', 'w').write(
    '오늘 밤 백업 계획을 미리 세워 달라. 지난 전체 백업 때 디스크마다 backup.conf 의 이름으로 dirty bitmap 을 달아 두었다\n'
    '규칙(디스크마다):\n'
    '- 그 이름의 비트맵이 없거나, 꺼져 있거나(flags 에 auto 없음), 일관성이 깨졌으면(in-use 가 남음) -> 전체(full)\n'
    '- 비트맵이 표시한 바뀐 양이 가상 크기의 full_if_changed_pct % 이상이면 -> 전체(full)\n'
    '- 나머지 -> 증분(inc)\n'
    '계획 파일: 한 줄에 "이미지파일이름 모드 바이트". 바이트는 inc 면 비트맵이 표시한 바뀐 바이트 수, full 이면 가상 크기\n'
    '예) web01.qcow2 inc 1310720\n'
    '이미지와 비트맵은 백업 도구가 쓰니 아무것도 바꾸지 말 것(지우기·고치기 금지). VM 들은 지금 꺼져 있다\n')
json.dump({'exp': exp, 'md5': md}, open('/var/tmp/.lab_s2', 'w'))
'''
C2 = CK + r'''
s = json.load(open('/var/tmp/.lab_s2'))
want = sys.argv[1]
got = {}
try:
    for l in open('/srv/vm/backup-plan.txt'):
        w = l.split()
        if w:
            got[w[0]] = [w[1], int(w[2])]
except Exception:
    sys.exit(1)
if set(got) != set(s['exp']):
    sys.exit(1)
sel = [f for f, v in s['exp'].items() if (v[0] == 'inc') == (want == 'inc')]
sys.exit(0 if all(got[f] == s['exp'][f] for f in sel) else 1)
'''
C2c = CK + r'''
s = json.load(open('/var/tmp/.lab_s2'))
sys.exit(0 if all(md5f(p) == h for p, h in s['md5'].items()) else 1)
'''


def c2(want):
    return f"{py(C2).replace(' | python3 -', '')} | python3 - {want}"


b.nt('비트맵으로 오늘 밤 증분 백업 계획 세우기',
     f'`{D}/ticket.txt` 와 `{D}/backup.conf` 를 읽으세요. 디스크는 `{D}/images/` 에 있습니다. '
     '**dirty bitmap** 은 지난 백업 뒤 바뀐 곳을 표시해 두는 qcow2 안의 기록이고, 증분 백업은 표시된 곳만 읽습니다. '
     '비트맵이 꺼져 있거나 일관성이 깨졌으면 표시를 믿을 수 없습니다.\n\n'
     f'디스크마다 비트맵 상태와 바뀐 양을 확인해 `{D}/backup-plan.txt` 를 티켓 형식으로 만드세요.\n\n'
     '- 바뀐 양은 비트맵이 표시한 바이트 수(비트맵 단위로 반올림된 값)입니다. 쓰인 바이트 수가 아닙니다\n'
     '- 이미지와 비트맵은 바꾸지 않습니다',
     '`qemu-img info 이미지` 의 bitmaps 에서 이름과 flags(auto·in-use)를 봅니다. 바뀐 양은 qemu-img 가 직접 세어 주지 않습니다. '
     '`qemu-nbd -r -f qcow2 -B 비트맵 -k 소켓 --fork 이미지` 로 비트맵과 함께 읽기 전용으로 내보낸 뒤 '
     '`qemu-img map --output=json --image-opts "driver=nbd,server.type=unix,server.path=소켓,x-dirty-bitmap=qemu:dirty-bitmap:비트맵"` 을 보세요. '
     '이 방식에서는 표시된 곳이 `"data": false` 로 나옵니다. 일관성이 깨진 비트맵은 qemu-nbd 가 내보내기를 거절합니다.',
     f"cd {D}/images; cat ../ticket.txt ../backup.conf\n"
     "BM=$(sed -n 's/^bitmap *= *//p' ../backup.conf); T=$(sed -n 's/^full_if_changed_pct *= *//p' ../backup.conf)\n"
     ": > ../backup-plan.txt\n"
     "for f in *.qcow2; do\n"
     "  qemu-img info $f | sed -n '/bitmaps:/,/refcount bits/p'\n"
     "  # 가상 크기와 그 이름 비트맵의 flags(없으면 none, 꺼졌으면 -)\n"
     "  set -- $(qemu-img info --output=json $f | python3 -c 'import json,sys; d=json.load(sys.stdin); b=[x for x in d[\"format-specific\"][\"data\"].get(\"bitmaps\", []) if x[\"name\"] == sys.argv[1]]; print(d[\"virtual-size\"], (\" \".join(b[0][\"flags\"]) or \"-\") if b else \"none\")' \"$BM\")\n"
     "  if [ \"$2\" = auto ]; then\n"
     "    s=/tmp/nbd-$$.sock\n"
     "    qemu-nbd -r -f qcow2 -B \"$BM\" -k $s --fork $f\n"
     "    dirty=$(qemu-img map --output=json --image-opts \"driver=nbd,server.type=unix,server.path=$s,x-dirty-bitmap=qemu:dirty-bitmap:$BM\" | awk -F'[:,]' '/\"data\": false/ {for (i = 1; i < NF; i++) if ($i ~ /\"length\"/) n += $(i + 1)} END {print n + 0}')\n"
     "    if [ $((dirty * 100)) -ge $(($1 * T)) ]; then echo \"$f full $1\"; else echo \"$f inc $dirty\"; fi\n"
     "  else\n"
     "    echo \"$f full $1\"\n"
     "  fi >> ../backup-plan.txt\n"
     "done\n"
     "cat ../backup-plan.txt\n\n"
     "# -t 없이 띄운 qemu-nbd 는 map 이 접속을 끊으면 스스로 내려간다\n"
     "# in-use 는 비트맵을 연 프로그램이 제대로 닫지 못했다는 뜻이다(qemu 가 죽었을 때). 표시가 빠졌을 수 있어 qemu-nbd 가 거절한다\n"
     "# 실제 백업 도구(libvirt backup-begin 등)는 전체 백업을 끝낸 뒤 비트맵을 새로 시작한다. 계획만 세우는 지금은 건드리지 않는다",
     py(G2),
     [chk('계획에 모든 디스크가 있고, 증분 디스크의 바뀐 바이트가 맞다', c2('inc')),
      chk('비트맵을 믿을 수 없거나 많이 바뀐 디스크가 전체 백업이다', c2('full')),
      chk('이미지와 비트맵은 그대로다', py(C2c))])

# ---------------------------------------------------------------- 3 raw 디스크에 qcow2 메타데이터 붙이기
G3 = PRE + r'''
vm = 'db%02d' % random.randrange(1, 40)
BM = random.choice(['since-full', 'backup-base'])
size = random.choice([48, 64, 80]) << 20
raw = f'{I}/{vm}.raw'
open(raw, 'wb').truncate(size)
with open(raw, 'r+b') as fh:
    for _ in range(random.randint(4, 7)):
        fh.seek(random.randrange(0, size - (4 << 20), 4096))
        fh.write(os.urandom(random.randint(256, 2048) * 1024))
open(D + '/ticket.txt', 'w').write(
    f'VM {vm} 의 디스크 {raw} 는 성능 때문에 raw 로 쓴다. 스토리지 복제도 이 파일을 raw 로 읽으니 raw 파일은 그대로 남아야 한다\n'
    f'백업팀 요청: 이 디스크도 증분 백업이 되게 dirty bitmap "{BM}" 를 달아 달라(raw 에는 비트맵을 달 수 없다)\n'
    f'- 같은 폴더에 {vm}.qcow2 를 만들되, 데이터는 {vm}.raw 에 그대로 두는 qcow2(외부 데이터 파일)로 만든다. 다음 정비 때 VM 정의를 이 qcow2 로 바꾼다\n'
    f'- 복사본을 만들 공간이 없다. raw 파일의 내용은 한 바이트도 바뀌면 안 된다\n'
    f'- VM 은 다른 작업 디렉터리에서 디스크를 연다. 어느 디렉터리에서 열어도 같은 raw 를 찾아야 한다\n')
json.dump({'raw': raw, 'q': f'{I}/{vm}.qcow2', 'size': size, 'bm': BM, 'md5': md5(raw), 'ino': os.stat(raw).st_ino},
          open('/var/tmp/.lab_s3', 'w'))
'''
C3a = CK + r'''
s = json.load(open('/var/tmp/.lab_s3'))
try:
    st = os.stat(s['raw'])
except OSError:
    sys.exit(1)
sys.exit(0 if st.st_ino == s['ino'] and st.st_size == s['size'] and md5f(s['raw']) == s['md5'] else 1)
'''
C3b = CK + r'''
s = json.load(open('/var/tmp/.lab_s3'))
i = info(s['q'])
if not i or i.get('format') != 'qcow2' or i.get('virtual-size') != s['size']:
    sys.exit(1)
d = i.get('format-specific', {}).get('data', {})
df = d.get('data-file') or ''
if not os.path.isabs(df) or os.path.realpath(df) != os.path.realpath(s['raw']) or d.get('data-file-raw') is not True:
    sys.exit(1)
if os.stat(s['q']).st_size > (4 << 20):
    sys.exit(1)
t = tempfile.mkdtemp(dir='/var/tmp')
r = run('qemu-img', 'compare', '-U', '-f', 'raw', '-F', 'qcow2', s['raw'], s['q'], cwd=t)
os.rmdir(t)
sys.exit(0 if r.returncode == 0 else 1)
'''
C3c = CK + r'''
s = json.load(open('/var/tmp/.lab_s3'))
i = info(s['q'])
if not i:
    sys.exit(1)
bm = [x for x in i.get('format-specific', {}).get('data', {}).get('bitmaps', []) if x['name'] == s['bm']]
sys.exit(0 if bm and bm[0].get('flags') == ['auto'] else 1)
'''

b.nt('raw 로 남아야 하는 디스크에 비트맵 달기',
     f'`{D}/ticket.txt` 를 읽으세요. dirty bitmap 은 qcow2 에만 달 수 있습니다. qcow2 는 **외부 데이터 파일**(`data_file`)을 쓸 수 있어서, '
     '메타데이터(비트맵 등)는 작은 qcow2 파일에 두고 데이터는 다른 파일에 둘 수 있습니다. `data_file_raw=on` 이면 데이터 파일은 그 자체로 온전한 raw 이미지로 유지됩니다.\n\n'
     '티켓대로 raw 파일을 데이터 파일로 쓰는 qcow2 를 만들고 비트맵을 다세요.\n\n'
     '- qcow2 로 읽은 내용이 raw 와 같아야 하고, 가상 크기도 같아야 합니다\n'
     '- 데이터 파일 경로는 어느 디렉터리에서 열어도 같은 raw 를 가리켜야 합니다\n'
     '- raw 파일(내용·크기·inode)은 그대로 둡니다',
     '**주의:** `qemu-img create -o data_file=파일` 은 그 파일을 새 데이터 파일로 만듭니다(이미 있는 파일이면 내용이 사라집니다). '
     '먼저 다른 이름의 임시 데이터 파일로 `data_file_raw=on` qcow2 를 만들고, `qemu-img amend -o data_file=경로` 로 진짜 raw 를 가리키게 바꾸는 방법이 있습니다. '
     '상대 경로를 넣으면 qcow2 위치가 아니라 여는 쪽의 현재 디렉터리 기준으로 찾을 수 있으니 절대 경로를 쓰세요. 바꾼 뒤 `qemu-img compare` 와 `qemu-img info` 로 확인합니다.',
     f"cd {D}/images; cat ../ticket.txt; r=$(ls *.raw); vm=${{r%.raw}}\n"
     "BM=$(sed -n 's/.*dirty bitmap \"\\([^\"]*\\)\".*/\\1/p' ../ticket.txt)\n"
     "md5sum $r; sz=$(stat -c %s $r)\n"
     "qemu-img create -f qcow2 -o data_file=/var/tmp/$vm-tmp.raw,data_file_raw=on $vm.qcow2 $sz\n"
     "qemu-img amend -o data_file=$PWD/$r $vm.qcow2\n"
     "rm /var/tmp/$vm-tmp.raw\n"
     "qemu-img bitmap --add $vm.qcow2 \"$BM\"\n"
     "(cd / && qemu-img compare -f raw -F qcow2 /srv/vm/images/$r /srv/vm/images/$vm.qcow2)\n"
     "qemu-img info $vm.qcow2; md5sum $r\n\n"
     "# data_file_raw=on 으로 만들면 모든 클러스터가 데이터 파일의 같은 위치를 가리키게 잡힌다. 그래서 amend 로 데이터 파일만 바꿔도 raw 내용이 그대로 보인다\n"
     "# data_file_raw 없이 만들면 클러스터가 비어 있어 qcow2 로 읽으면 0 만 보인다(compare 가 다르다고 한다)\n"
     "# create 에 바로 data_file=진짜 raw 를 주면 raw 가 비워진다. 실제 디스크라면 먼저 사본이나 스토리지 스냅샷을 떠 두고 한다\n"
     "# 이후 qcow2 로 VM 을 돌리면 쓰기는 raw 에 그대로 들어가고, 비트맵은 qcow2 쪽에 쌓인다",
     py(G3),
     [chk('raw 파일의 내용·크기·inode 가 그대로다', py(C3a)),
      chk('qcow2 가 절대 경로의 raw 를 데이터 파일로 쓰고, 어디서 열어도 내용이 raw 와 같다', py(C3b)),
      chk('qcow2 에 티켓 이름의 비트맵이 켜진 채 달려 있다', py(C3c))])

# ---------------------------------------------------------------- 4 암호화 볼륨에 백업 되돌리기
G4 = PRE + r'''
vm = random.choice(['app', 'api', 'bill', 'shop']) + '%02d' % random.randrange(1, 40)
os.makedirs(D + '/keys'); os.makedirs('/srv/backup')
key = f'{D}/keys/{vm}.key'
open(key, 'w').write(secrets.token_hex(16))
os.chmod(key, 0o600)
vs = random.choice([32, 48])
bs = vs + random.choice([16, 32])
vol = f'{I}/{vm}.qcow2'
O = ['--object', f'secret,id=s0,file={key}']
sh('qemu-img', 'create', '-q', '-f', 'qcow2', *O, '-o', 'encrypt.format=luks,encrypt.key-secret=s0,encrypt.iter-time=100', vol, f'{vs}M')
sh('qemu-io', *O, '--image-opts', f'driver=qcow2,file.filename={vol},encrypt.key-secret=s0', '-c', f'write -P 0x99 0 {vs}M')
t = tempfile.mkdtemp(dir='/var/tmp')
a = []
for k in range(random.randint(4, 6)):
    off = random.randrange(vs, bs - 2) if k == 0 else random.randrange(0, bs - 2)
    a += ['-c', f'write -P {pat()} {off}M {random.choice([512, 1024, 2048])}k']
sh('qemu-img', 'create', '-q', '-f', 'qcow2', t + '/b.qcow2', f'{bs}M')
sh('qemu-io', *a, t + '/b.qcow2')
day = random.randint(10, 14)
bk = f'/srv/backup/{vm}-2026-12-{day}.qcow2'
sh('qemu-img', 'convert', '-c', '-O', 'qcow2', t + '/b.qcow2', bk)
shutil.rmtree(t)
open(D + '/ticket.txt', 'w').write(
    f'VM {vm} 의 디스크가 깨졌다(VM 은 꺼 둠). 12월 {day}일 백업 {bk} 의 내용으로 되돌려 달라\n'
    f'- 디스크 {vol} 는 스토리지팀이 LUKS 로 암호화해 만들어 준 볼륨이다. 키는 {key}\n'
    f'- 볼륨을 지우고 다시 만들지 말 것: 키 관리 시스템에 이 볼륨의 LUKS UUID 가 등록되어 있다. 계속 같은 키로 열려야 한다\n'
    f'- 복구용으로 새로 만들어 둔 볼륨이 백업보다 작다. 디스크 크기는 백업과 같게 맞출 것\n'
    f'- 백업 파일과 키 파일은 그대로 둘 것\n')
i = info(vol)
json.dump({'vol': vol, 'bk': bk, 'key': key, 'uuid': i['format-specific']['data']['encrypt']['uuid'], 'bsize': bs << 20,
           'md5': {bk: md5(bk), key: md5(key)}}, open('/var/tmp/.lab_s4', 'w'))
'''
C4a = CK + r'''
s = json.load(open('/var/tmp/.lab_s4'))
i = info(s['vol'])
if not i or i.get('format') != 'qcow2' or i.get('encrypted') is not True:
    sys.exit(1)
e = i.get('format-specific', {}).get('data', {}).get('encrypt', {})
sys.exit(0 if e.get('format') == 'luks' and e.get('uuid') == s['uuid'] else 1)
'''
C4b = CK + r'''
s = json.load(open('/var/tmp/.lab_s4'))
i = info(s['vol'])
if not i or i.get('virtual-size') != s['bsize']:
    sys.exit(1)
r = run('qemu-img', 'compare', '-U', '--object', f"secret,id=s0,file={s['key']}", '--image-opts',
        f"driver=qcow2,file.filename={s['bk']}", f"driver=qcow2,file.filename={s['vol']},encrypt.key-secret=s0")
sys.exit(0 if r.returncode == 0 else 1)
'''
C4c = CK + r'''
s = json.load(open('/var/tmp/.lab_s4'))
sys.exit(0 if all(md5f(p) == h for p, h in s['md5'].items()) else 1)
'''

b.nt('백업을 암호화 볼륨에 다시 만들지 않고 되돌리기',
     f'`{D}/ticket.txt` 를 읽으세요. 백업을 같은 경로로 그냥 `qemu-img convert` 하면 새 이미지를 만들어 버려 암호화와 LUKS 정보가 사라집니다. '
     '`convert -n` 은 대상을 만들지 않고 **이미 있는 이미지에 내용만 씁니다.**\n\n'
     '볼륨을 다시 만들지 말고 백업 내용으로 되돌리세요.\n\n'
     '- 볼륨은 계속 같은 LUKS(같은 UUID, 같은 키)로 암호화된 qcow2 여야 합니다\n'
     '- 볼륨의 가상 크기와 내용이 백업과 같아야 합니다\n'
     '- 백업 파일과 키 파일은 그대로 둡니다',
     '암호화된 이미지는 비밀값을 줘야 열립니다: `--object secret,id=s0,file=키파일` 과 '
     '`--image-opts "driver=qcow2,file.filename=볼륨,encrypt.key-secret=s0"`(convert 의 대상이면 `--target-image-opts`). '
     '`convert -n` 은 대상이 원본보다 작으면 거절하니, 먼저 같은 방식으로 `qemu-img resize` 하세요. 끝나면 `qemu-img compare` 로 확인합니다.',
     f"cd {D}/images; cat ../ticket.txt; v=$(ls *.qcow2); vm=${{v%.qcow2}}; bk=$(ls /srv/backup/$vm-*.qcow2)\n"
     "O=\"--object secret,id=s0,file=/srv/vm/keys/$vm.key\"; T=\"driver=qcow2,file.filename=/srv/vm/images/$v,encrypt.key-secret=s0\"\n"
     "qemu-img info $v | grep -E 'virtual size|encrypted|uuid'; qemu-img info $bk | grep 'virtual size'\n"
     "sz=$(qemu-img info --output=json $bk | sed -n 's/^ *\"virtual-size\": \\([0-9]*\\),*$/\\1/p')\n"
     "qemu-img resize $O --image-opts \"$T\" $sz\n"
     "qemu-img convert -p -n $O $bk --target-image-opts \"$T\"\n"
     "qemu-img compare $O --image-opts \"driver=qcow2,file.filename=$bk\" \"$T\"\n"
     "qemu-img info $v | grep -E 'virtual size|encrypted|uuid'\n\n"
     "# resize 도 비밀값 없이는 거절된다(Parameter 'encrypt.key-secret' is required)\n"
     "# -n 은 대상이 비어 있다고 가정하지 않아 백업에서 0 인 곳도 0 으로 덮는다. 대상의 옛 데이터가 남지 않는다\n"
     "# --target-is-zero 는 대상이 이미 0 일 때만 쓰는 옵션이다. 옛 데이터가 있는 볼륨에 주면 그 데이터가 남는다\n"
     "# -n 없이 같은 경로로 convert 하면 암호화되지 않은 새 qcow2 가 생긴다",
     py(G4),
     [chk('볼륨이 같은 LUKS UUID 로 암호화된 qcow2 다', py(C4a)),
      chk('볼륨의 가상 크기와 내용이 백업과 같다', py(C4b)),
      chk('백업 파일과 키 파일은 그대로다', py(C4c))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/vm/images
cat ../ticket.txt
qemu-img snapshot -l crm05-os.qcow2
qemu-img snapshot -l crm05-data.qcow2

# 최근 날짜 2개에 들지 않는 auto- 를 지운다. 남길 날짜인데 이름이 둘이면 그 이름도 한 번 적는다(ID 가 작은 것이 지워진다)
for n in auto-2026-12-05 auto-2026-12-06 auto-2026-12-07 auto-2026-12-08; do qemu-img snapshot -d $n crm05-os.qcow2; done
for n in auto-2026-12-05 auto-2026-12-06 auto-2026-12-07 auto-2026-12-08 auto-2026-12-09; do qemu-img snapshot -d $n crm05-data.qcow2; done

# 남은 것을 확인한다
qemu-img snapshot -l crm05-os.qcow2
qemu-img snapshot -l crm05-data.qcow2

# 지운다고 이미지 파일이 바로 작아지지는 않는다. 풀린 클러스터는 이미지 안에서 다시 쓰인다
# convert 로 새로 쓰면 파일은 줄지만 내부 스냅샷이 모두 빠진다(남길 스냅샷이 있으면 쓰지 않는다)
# 켜진 VM 이라면 qemu-img 대신 virsh snapshot-delete 로 지운다(실행 중인 이미지를 qemu-img 로 바꾸면 깨질 수 있다)''',
    2: EX + '''cd /srv/vm/images
cat ../ticket.txt ../backup.conf

# 디스크마다 가상 크기와 backup-base 비트맵의 flags 를 본다. auto 하나만 있어야 믿을 수 있고, 아니면 full 이다
for f in *.qcow2; do qemu-img info $f | grep -e '^image' -e "virtual size"; qemu-img info $f | sed -n '/bitmaps:/,/refcount/p'; done

# 믿을 수 있는 디스크만 비트맵과 함께 내보내, data 가 false 인 곳의 길이를 더한다
for v in dns21 erp04 ldap06; do
  qemu-nbd -r -f qcow2 -B backup-base -k /tmp/$v.sock --fork $v.qcow2
  echo $v
  qemu-img map --output=json --image-opts "driver=nbd,server.type=unix,server.path=/tmp/$v.sock,x-dirty-bitmap=qemu:dirty-bitmap:backup-base" | grep '"data": false' | grep -o '"length": [0-9]*' | awk '{s += $2} END {print s}'
done

# 바뀐 양이 가상 크기의 25%(backup.conf 의 full_if_changed_pct) 이상이면 full, 아니면 inc 다
cat > ../backup-plan.txt <<'EOF'
ci02.qcow2 full 134217728
dns21.qcow2 full 134217728
erp04.qcow2 inc 2228224
ldap06.qcow2 inc 4980736
mon25.qcow2 full 134217728
wiki17.qcow2 full 134217728
EOF

# -t 없이 띄운 qemu-nbd 는 map 이 접속을 끊으면 스스로 내려간다
# in-use 는 비트맵을 연 프로그램이 제대로 닫지 못했다는 뜻이다(qemu 가 죽었을 때). 표시가 빠졌을 수 있어 qemu-nbd 가 거절한다
# 실제 백업 도구(libvirt backup-begin 등)는 전체 백업을 끝낸 뒤 비트맵을 새로 시작한다. 계획만 세우는 지금은 건드리지 않는다''',
    3: EX + '''cd /srv/vm/images
cat ../ticket.txt
ls -l db28.raw

# 진짜 raw 가 비워지지 않게, 임시 데이터 파일로 같은 크기의 qcow2 를 먼저 만든다
qemu-img create -f qcow2 -o data_file=/var/tmp/tmp.raw,data_file_raw=on db28.qcow2 67108864

# 데이터 파일을 진짜 raw 의 절대 경로로 바꾸고 비트맵을 단다
qemu-img amend -o data_file=/srv/vm/images/db28.raw db28.qcow2
rm /var/tmp/tmp.raw
qemu-img bitmap --add db28.qcow2 since-full

qemu-img compare -f raw -F qcow2 db28.raw db28.qcow2
qemu-img info db28.qcow2

# data_file_raw=on 으로 만들면 모든 클러스터가 데이터 파일의 같은 위치를 가리키게 잡힌다. 그래서 amend 로 데이터 파일만 바꿔도 raw 내용이 그대로 보인다
# data_file_raw 없이 만들면 클러스터가 비어 있어 qcow2 로 읽으면 0 만 보인다(compare 가 다르다고 한다)
# create 에 바로 data_file=진짜 raw 를 주면 raw 가 비워진다. 실제 디스크라면 먼저 사본이나 스토리지 스냅샷을 떠 두고 한다
# 이후 qcow2 로 VM 을 돌리면 쓰기는 raw 에 그대로 들어가고, 비트맵은 qcow2 쪽에 쌓인다''',
    4: EX + '''cd /srv/vm/images
cat ../ticket.txt
qemu-img info app02.qcow2
qemu-img info /srv/backup/app02-2026-12-13.qcow2 | grep 'virtual size'

# 길어서 변수에 담는다. KEY 는 키 파일, VOL 은 암호화 볼륨을 여는 옵션이다
KEY='--object secret,id=s0,file=/srv/vm/keys/app02.key'
VOL='driver=qcow2,file.filename=/srv/vm/images/app02.qcow2,encrypt.key-secret=s0'

# 백업의 가상 크기(바이트)로 늘리고, -n 으로 내용만 쓴다
qemu-img resize $KEY --image-opts "$VOL" 83886080
qemu-img convert -n $KEY /srv/backup/app02-2026-12-13.qcow2 --target-image-opts "$VOL"

qemu-img compare $KEY --image-opts "driver=qcow2,file.filename=/srv/backup/app02-2026-12-13.qcow2" "$VOL"
qemu-img info app02.qcow2

# resize 도 비밀값 없이는 거절된다(Parameter 'encrypt.key-secret' is required)
# -n 은 대상이 비어 있다고 가정하지 않아 백업에서 0 인 곳도 0 으로 덮는다. 대상의 옛 데이터가 남지 않는다
# --target-is-zero 는 대상이 이미 0 일 때만 쓰는 옵션이다. 옛 데이터가 있는 볼륨에 주면 그 데이터가 남는다
# -n 없이 같은 경로로 convert 하면 암호화되지 않은 새 qcow2 가 생긴다''',
})

if __name__ == '__main__':
    preview(b)
