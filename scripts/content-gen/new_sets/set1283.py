import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1283: 스토리지 단원 70(파일시스템과 마운트 도구) 실습 4개(퀴즈 없음). 단원 70 은 실습 33.5%.
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘"(코디네이터 전달).
# 비교한 세트: 단원 70 전체(592·443·1045·450·446·1044·578·447·448·1020·444·1024·1042·445·1005·1022·449·1028·577·1021·442·621·622·1038·1048·1261),
#   같은 때 쓰는 1281(ext4·e2fsprogs 중심이라 tune2fs·dumpe2fs·debugfs·e2fsck 는 쓰지 않는다), 1148·1271(xfs_db freesp), 1141(filefrag), 1263·711(noexec 마운트),
#   818(mountinfo 를 이름만 언급), 퀴즈 448(findmnt 옵션 개념).
# 겹치지 않게: 1020 은 findmnt --verify 로 fstab 을 고치고, 1021 은 truncate·fallocate(미리 잡기·--dig-holes)·cp --sparse 를 다룬다. 여기서는
#   (1) mountinfo 의 FSROOT·MAJ:MIN 으로 bind 마운트의 원래 경로 찾기, (2) mountinfo 선택 필드 shared:N·master:N 으로 마운트 전파 따라가기,
#   (3) findmnt -O 의 "no" 접두어 함정(-O nosuid 는 "suid 가 없는" 이라 전부 걸린다, +nosuid 가 글자 그대로), (4) fallocate --collapse-range 로
#   로그 앞부분을 inode 그대로 블록 단위로 잘라내기. PROPAGATION·FSROOT·findmnt -O·insert/collapse-range·"전파"(마운트 뜻)는
#   new_sets·migrations·02_content_snapshot 어디에도 없었다(2026-12-15 grep. "collapse" 는 알고리즘 세트의 다른 뜻뿐).
# 샌드박스 linux(etude-linux, util-linux 2.37.2). 마운트를 못 하고 chattr 은 권한이 없어(Operation not permitted) 쓰지 않았고, getfacl·setfacl 은 없다.
#   그래서 1~3 은 다른 서버에서 떠 온 모양의 mountinfo 파일을 setup 이 무작위로 만들고 findmnt -F 로 읽는다. 기대값은 /var/tmp/.lab_* (위협 모델 안).
# 확인한 동작(lt-f): findmnt -F 는 mountinfo 형식 파일을 읽어 FSROOT·MAJ:MIN·PROPAGATION 열을 채운다(PROPAGATION 은 shared / private,slave 처럼
#   모양만, 그룹 번호는 안 보인다). -F 와 -T 를 같이 쓰면 아무것도 못 찾고 rc=1. -O nosuid·-O noexec 는 모든 마운트를, -O +nosuid 는 nosuid 가 붙은 것만,
#   -O nonosuid 는 nosuid 가 없는 것만 고른다. overlay(위층 ext4) 위 일반 파일에 fallocate -c 가 되고 inode 가 그대로이며, stat -f -c %S 가 4096.
#   블록 배수가 아닌 길이는 거절된다(Invalid argument).

M = '/srv/mnt'
L = '/srv/log'


def py(code):
    return "python3 - <<'PYEOF'\n" + code + "\nPYEOF"


b = SetBuilder(1283, '마운트 정보 읽기와 파일 공간 손연습: bind 마운트의 원래 경로, 마운트 전파 따라가기, findmnt -O 의 no 함정, 로그 앞부분 잘라내기',
               '/proc/self/mountinfo 에는 df·mount 출력에 없는 정보(마운트된 디렉터리의 원래 위치, 마운트 전파 그룹)가 들어 있습니다. 다른 서버에서 떠 온 mountinfo 를 findmnt 로 읽어 '
               'bind 마운트와 전파를 따라가고, 옵션으로 마운트를 고를 때의 함정을 봅니다. 마지막으로 큰 로그의 앞부분을 복사하지 않고 잘라냅니다.',
               'linux', '스토리지', 70, 0, '🧭',
               [{"title": "proc(5): /proc/pid/mountinfo", "url": "https://man7.org/linux/man-pages/man5/proc.5.html"},
                {"title": "findmnt(8): -F, -O, FSROOT", "url": "https://man7.org/linux/man-pages/man8/findmnt.8.html"},
                {"title": "Shared Subtrees (커널 문서)", "url": "https://docs.kernel.org/filesystems/sharedsubtree.html"},
                {"title": "fallocate(1): --collapse-range", "url": "https://man7.org/linux/man-pages/man1/fallocate.1.html"}], 1283)
b.use_case = 'bind 마운트한 파일이 실제로 어디 있는지, 컨테이너에 새 마운트가 왜 안 보이는지 mountinfo 로 따지고, 보안 점검에서 옵션으로 마운트를 바르게 고르고, 큰 로그를 inode 그대로 줄일 수 있어요.'

# ---------------------------------------------------------------- 1 bind 마운트의 원래 경로
G1 = r'''
import random, os
R = random.SystemRandom()
site = R.choice(['shop', 'blog', 'docs', 'wiki', 'cms', 'help'])
app = R.choice(['billing', 'ledger', 'orders', 'queue', 'payroll'])
snap = R.choice(['daily', 'weekly', 'hourly'])
rootd, datad, bakd = R.sample([0, 1, 2, 3, 4, 5, 6], 3)
def fn(ext): return '%s-%d.%s' % (R.choice(['img', 'page', 'note', 'data', 'rep']), R.randint(100, 999), ext)
f1, f2, f3, f4 = fn('html'), fn('css'), fn('db'), fn('tar')
ids = R.sample(range(20, 90), 10)
root, boot, run, data, www, static, state, bak = ids[:8]
rows = [
 (root, 1, '253:%d' % rootd, '/', '/', 'rw,relatime', 'shared:1', 'ext4', '/dev/mapper/vg-root', 'rw'),
 (boot, root, '8:1', '/', '/boot', 'rw,relatime', 'shared:2', 'ext4', '/dev/sda1', 'rw'),
 (run, root, '0:24', '/', '/run', 'rw,nosuid,nodev,noexec,relatime', 'shared:3', 'tmpfs', 'tmpfs', 'rw,size=812000k,mode=755'),
 (data, root, '253:%d' % datad, '/', '/srv/data', 'rw,relatime', 'shared:4', 'xfs', '/dev/mapper/vg-data', 'rw,attr2,inode64,noquota'),
 (www, root, '253:%d' % datad, '/exports/' + site, '/var/www/' + site, 'rw,relatime', 'shared:4', 'xfs', '/dev/mapper/vg-data', 'rw,attr2,inode64,noquota'),
 (static, root, '253:%d' % datad, '/exports/%s/static' % site, '/srv/static', 'ro,relatime', 'shared:4', 'xfs', '/dev/mapper/vg-data', 'rw,attr2,inode64,noquota'),
 (state, root, '253:%d' % rootd, '/var/lib/' + app, '/opt/%s/state' % app, 'rw,relatime', 'shared:1', 'ext4', '/dev/mapper/vg-root', 'rw'),
 (bak, root, '253:%d' % bakd, '/snap/' + snap, '/backup/latest', 'ro,relatime', 'shared:5', 'ext4', '/dev/mapper/vg-backup', 'rw'),
]
head, rest = rows[0], rows[1:]
R.shuffle(rest)
os.makedirs('/srv/mnt', exist_ok=True)
with open('/srv/mnt/app02.mountinfo', 'w') as f:
    for r in [head] + rest:
        f.write('%d %d %s %s %s %s %s - %s %s %s\n' % r)
qs = [('/var/www/%s/%s' % (site, f1), '/srv/data/exports/%s/%s' % (site, f1)),
      ('/srv/static/' + f2, '/srv/data/exports/%s/static/%s' % (site, f2)),
      ('/opt/%s/state/%s' % (app, f3), '/var/lib/%s/%s' % (app, f3)),
      ('/backup/latest/' + f4, '-')]
R.shuffle(qs)
with open('/srv/mnt/paths.txt', 'w') as f:
    for q, a in qs: f.write(q + '\n')
with open('/var/tmp/.lab_m1', 'w') as f:
    for q, a in sorted(qs): f.write('%s %s\n' % (q, a))
'''
S1 = f"rm -rf {M} /var/tmp/.lab_m*; mkdir -p {M}; " + py(G1)

ANS1 = f'{M}/where.txt'
b.nt('bind 마운트한 파일이 원래 있는 곳 찾기',
     f'`{M}/app02.mountinfo` 는 app02 서버의 `/proc/self/mountinfo` 를 떠 온 것입니다. 이 서버는 한 볼륨의 하위 디렉터리를 다른 곳에 bind 마운트해 씁니다. '
     f'`{M}/paths.txt` 의 각 경로에 대해, **같은 파일이 그 장치의 루트(마운트 안의 경로가 `/`)가 마운트된 곳 아래에서는 어떤 경로로 보이는지** 찾으세요. '
     '그런 마운트가 이 목록에 없으면 `-` 라고 씁니다.\n\n'
     f'`{ANS1}` 에 한 줄에 하나씩 `질문경로 답경로` 로 적습니다(순서는 상관없음). 예: `/a/b/x.txt /srv/data/sub/b/x.txt`',
     '`findmnt -F 파일` 은 지금 시스템 대신 그 파일을 읽습니다. `-o TARGET,MAJ:MIN,FSROOT` 를 보세요. FSROOT 는 그 마운트가 장치 안의 어느 디렉터리를 보여 주는지입니다. '
     '같은 MAJ:MIN 이면 같은 파일시스템입니다. 질문 경로를 가장 길게 덮는 TARGET 을 고르고, 같은 장치에서 FSROOT 가 `/` 인 마운트를 찾아 경로를 이어 붙입니다. '
     '루트 장치라면 FSROOT `/` 가 마운트된 곳이 `/` 입니다.',
     f"cd {M}; findmnt -F app02.mountinfo -o TARGET,MAJ:MIN,FSROOT,SOURCE\n"
     "# 질문 경로마다: 가장 길게 덮는 TARGET -> 그 장치(MAJ:MIN)에서 FSROOT 가 / 인 TARGET 을 찾아 FSROOT 와 나머지를 붙인다\n"
     "findmnt -F app02.mountinfo -l -n -o TARGET,MAJ:MIN,FSROOT > /tmp/m1.tab\n"
     "while read p; do\n"
     "  awk -v p=\"$p\" '{t[NR]=$1; d[NR]=$2; r[NR]=$3}\n"
     "    END {best=0; for (i=1; i<=NR; i++) { if (t[i]==\"/\" || p==t[i] || index(p, t[i] \"/\")==1) if (length(t[i]) > length(t[best])) best=i }\n"
     "      rest=substr(p, (t[best]==\"/\" ? 1 : length(t[best])+1)); rel=(r[best]==\"/\" ? \"\" : r[best]) rest\n"
     "      for (i=1; i<=NR; i++) if (d[i]==d[best] && r[i]==\"/\") { print p, (t[i]==\"/\" ? \"\" : t[i]) rel; exit }\n"
     "      print p, \"-\" }' /tmp/m1.tab\n"
     f"done < paths.txt > where.txt\ncat where.txt\n\n"
     "# 두 번 겹친 bind(하위 디렉터리를 bind 한 곳의 하위를 또 bind)도 FSROOT 는 늘 장치 루트 기준이라 한 번에 풀린다\n"
     "# 장치의 루트가 어디에도 마운트돼 있지 않으면(백업 스냅숏 디렉터리만 붙인 경우) 이 서버에서는 다른 경로로 그 파일에 닿을 수 없다\n"
     "# 살아 있는 시스템이라면 findmnt -o TARGET,SOURCE,FSROOT /etc/hosts 처럼 컨테이너의 bind 파일도 같은 방법으로 본다",
     S1,
     [chk('경로마다 답이 맞다(답이 없는 것은 -)',
          f'[ -s {ANS1} ] && [ "$(awk \'NF\' {ANS1} | awk \'{{print $1, $2}}\' | LC_ALL=C sort)" = "$(cat /var/tmp/.lab_m1)" ]'),
      chk('mountinfo 와 질문 파일은 그대로다',
          f'[ "$(grep -c . {M}/app02.mountinfo)" = 8 ] && [ "$(grep -c . {M}/paths.txt)" = 4 ] && '
          f'[ "$(LC_ALL=C sort {M}/paths.txt)" = "$(cut -d" " -f1 /var/tmp/.lab_m1)" ]')])

# ---------------------------------------------------------------- 2 마운트 전파
G2 = r'''
import random, os
R = random.SystemRandom()
names = R.sample(['api', 'web', 'csi-node', 'logship', 'monitor', 'cache', 'proxy', 'backup', 'gpu-dev', 'agent'], 7)
peer, sl1, sl2, mid, mid2, sub, priv = names
K, S, Mg = R.sample(range(6, 60), 3)
ids = R.sample(range(100, 400), 12)
KR = '/var/lib/kubelet'
base = [
 (ids[0], 1, '253:0', '/', '/', 'rw,relatime', 'shared:1', 'ext4', '/dev/mapper/vg-root', 'rw'),
 (ids[1], ids[0], '0:24', '/', '/run', 'rw,nosuid,nodev,noexec,relatime', 'shared:%d' % Mg, 'tmpfs', 'tmpfs', 'rw,mode=755'),
 (ids[2], ids[0], '253:0', KR, KR, 'rw,relatime', 'shared:%d' % K, 'ext4', '/dev/mapper/vg-root', 'rw'),
]
def c(i, n, tag):
    return (ids[i], ids[1], '253:0', KR, '/run/ctr/%s/kubelet' % n, 'rw,relatime', tag, 'ext4', '/dev/mapper/vg-root', 'rw')
ctr = [c(3, peer, 'shared:%d' % K), c(4, sl1, 'master:%d' % K), c(5, sl2, 'master:%d' % K),
       c(6, mid, 'shared:%d master:%d' % (S, K)), c(7, mid2, 'shared:%d master:%d' % (S, K)),
       c(8, sub, 'master:%d' % S), c(9, priv, '')]
other = R.choice(['metrics', 'tracer', 'sidecar'])
ctr.append((ids[10], ids[1], '0:24', '/' + other, '/run/ctr/%s/kubelet' % other, 'rw,nosuid,nodev,relatime', 'master:%d' % Mg, 'tmpfs', 'tmpfs', 'rw,mode=755'))
R.shuffle(ctr)
os.makedirs('/srv/mnt', exist_ok=True)
with open('/srv/mnt/node7.mountinfo', 'w') as f:
    for r in base + ctr:
        line = '%d %d %s %s %s %s %s - %s %s %s' % r
        f.write(line.replace('  -', ' -') + '\n')
t = lambda n: '/run/ctr/%s/kubelet' % n
open('/var/tmp/.lab_m2a', 'w').write(''.join(x + '\n' for x in sorted(t(n) for n in (peer, sl1, sl2, mid, mid2, sub))))
open('/var/tmp/.lab_m2b', 'w').write(t(peer) + '\n')
'''
S2 = f"rm -rf {M} /var/tmp/.lab_m*; mkdir -p {M}; " + py(G2)
A2, B2 = f'{M}/receive.txt', f'{M}/back.txt'
b.nt('새 마운트가 어느 컨테이너에 보일지 전파로 따지기',
     f'`{M}/node7.mountinfo` 는 쿠버네티스 노드에서 떠 온 mountinfo 입니다. 호스트의 `/var/lib/kubelet` 을 여러 컨테이너가 `/run/ctr/이름/kubelet` 으로 bind 해 쓰고, '
     '컨테이너마다 전파 설정이 다릅니다. 볼륨 플러그인이 호스트의 `/var/lib/kubelet/pods/...` 아래에 새 볼륨을 마운트했는데 어떤 컨테이너에서는 보이고 어떤 데서는 안 보인다는 문의가 왔습니다.\n\n'
     f'1. 호스트의 `/var/lib/kubelet` 아래에 새로 마운트하면 그 마운트가 함께 나타나는 `/run/ctr/*/kubelet` 을 모두 `{A2}` 에 한 줄에 하나씩 적으세요.\n'
     f'2. 반대로, 컨테이너 쪽 `kubelet` 아래에서 마운트하면 호스트의 `/var/lib/kubelet` 에도 나타나는 것을 모두 `{B2}` 에 적으세요.',
     'mountinfo 의 7번째 칸부터 ` - ` 앞까지가 선택 필드입니다. `shared:N` 은 전파 그룹 N 의 동료(peer)로, 동료끼리는 서로의 마운트를 주고받습니다. '
     '`master:N` 은 그룹 N 의 종(slave)으로 받기만 하고 돌려주지 않습니다. 아무 표시가 없으면 private 입니다. 받은 쪽이 `shared:M master:N` 처럼 다른 그룹의 동료이기도 하면, '
     '받은 마운트를 다시 그 그룹 M 의 동료와 종에게 넘깁니다. `findmnt -o PROPAGATION` 은 모양만 보여 주고 그룹 번호는 안 보이니 원본 줄을 읽으세요.',
     f"cd {M}; findmnt -F node7.mountinfo -o TARGET,FSROOT,PROPAGATION\n"
     "awk '{o=\"\"; for (i=7; $i!=\"-\"; i++) o=o\" \"$i; print $5\":\"o}' node7.mountinfo\n"
     "# /var/lib/kubelet 의 그룹 K 를 찾고: shared:K(동료) + master:K(종) -> 그 종이 shared:S 이기도 하면 shared:S 동료와 master:S 종까지\n"
     "K=$(awk '$5==\"/var/lib/kubelet\" {for (i=7; $i!=\"-\"; i++) if ($i ~ /^shared:/) {sub(/shared:/, \"\", $i); print $i}}' node7.mountinfo)\n"
     "awk -v k=$K '{sh=\"\"; ms=\"\"; for (i=7; $i!=\"-\"; i++) { if ($i ~ /^shared:/) sh=substr($i, 8); if ($i ~ /^master:/) ms=substr($i, 8) }\n"
     "  t[NR]=$5; s[NR]=sh; m[NR]=ms }\n"
     "  END { g[k]=1; do { ch=0; for (i=1; i<=NR; i++) if ((s[i] in g) || (m[i] in g)) if (s[i] != \"\" && !(s[i] in g)) { g[s[i]]=1; ch=1 } } while (ch)\n"
     "    for (i=1; i<=NR; i++) if (t[i] ~ /^\\/run\\/ctr\\// && ((s[i] in g) || (m[i] in g))) print t[i] }' node7.mountinfo > receive.txt\n"
     "awk -v k=$K '$5 ~ /^\\/run\\/ctr\\// {for (i=7; $i!=\"-\"; i++) if ($i == \"shared:\" k) print $5}' node7.mountinfo > back.txt\n"
     "cat receive.txt back.txt\n\n"
     "# 쿠버네티스 mountPropagation: None = private(아무것도 안 받음), HostToContainer = rslave(master:K, 받기만), Bidirectional = rshared(shared:K, 주고받음)\n"
     "# shared:S master:K 인 마운트는 K 에서 받은 것을 S 의 동료·종에게 넘기지만, 자기 아래 마운트를 K(호스트)로 돌려보내지는 않는다\n"
     "# 다른 그룹의 종(master:다른 번호)이나 private 은 받지 못한다. 컨테이너가 이미 떠 있다면 전파 설정을 바꿔 다시 띄워야 한다",
     S2,
     [chk('받는 쪽 목록이 맞다', f'[ -s {A2} ] && [ "$(awk \'NF {{print $1}}\' {A2} | LC_ALL=C sort -u)" = "$(cat /var/tmp/.lab_m2a)" ]'),
      chk('호스트로 돌려주는 쪽 목록이 맞다', f'[ -s {B2} ] && [ "$(awk \'NF {{print $1}}\' {B2} | LC_ALL=C sort -u)" = "$(cat /var/tmp/.lab_m2b)" ]')])

# ---------------------------------------------------------------- 3 findmnt -O 의 no 함정
G3 = r'''
import random, os
R = random.SystemRandom()
tg = [('/', '253:0', 'ext4', '/dev/mapper/vg-root', 'rw'), ('/boot', '8:1', 'ext4', '/dev/sda1', 'rw'),
      ('/home', '253:3', 'ext4', '/dev/mapper/vg-home', 'rw'), ('/tmp', '0:41', 'tmpfs', 'tmpfs', 'rw,size=2097152k'),
      ('/var/tmp', '253:4', 'xfs', '/dev/mapper/vg-vartmp', 'rw,attr2,inode64,noquota'), ('/dev/shm', '0:23', 'tmpfs', 'tmpfs', 'rw'),
      ('/var/log', '253:5', 'xfs', '/dev/mapper/vg-log', 'rw,attr2,inode64,noquota'), ('/srv/upload', '253:6', 'xfs', '/dev/mapper/vg-upload', 'rw,attr2,inode64,noquota'),
      ('/var/lib/mysql', '253:7', 'xfs', '/dev/mapper/vg-db', 'rw,attr2,inode64,noquota'), ('/run', '0:24', 'tmpfs', 'tmpfs', 'rw,mode=755')]
while True:
    fl = [(R.random() < 0.5, R.random() < 0.5, R.random() < 0.4) for _ in tg]  # nosuid, nodev, noexec
    ns = sum(a for a, _, _ in fl); ne = sum(c for _, _, c in fl)
    if 2 <= ns <= len(tg) - 3 and 2 <= ne <= len(tg) - 3: break
ids = R.sample(range(20, 90), len(tg))
os.makedirs('/srv/mnt', exist_ok=True)
lines, miss, exe = [], [], []
for i, ((t, dv, ty, src, so), (a, d, e)) in enumerate(zip(tg, fl)):
    o = ['rw'] + (['nosuid'] if a else []) + (['nodev'] if d else []) + (['noexec'] if e else []) + ['relatime']
    lines.append('%d %d %s / %s %s shared:%d - %s %s %s' % (ids[i], ids[0] if i else 1, dv, t, ','.join(o), i + 1, ty, src, so))
    if not a: miss.append(t)
    if e: exe.append(t)
with open('/srv/mnt/web01.mountinfo', 'w') as f: f.write('\n'.join(lines) + '\n')
open('/var/tmp/.lab_m3a', 'w').write(''.join(x + '\n' for x in sorted(miss)))
open('/var/tmp/.lab_m3b', 'w').write(''.join(x + '\n' for x in sorted(exe)))
'''
S3 = f"rm -rf {M} /var/tmp/.lab_m*; mkdir -p {M}; " + py(G3)
A3, B3 = f'{M}/missing_nosuid.txt', f'{M}/has_noexec.txt'
b.nt('findmnt -O 로 마운트 고르기: no 가 붙은 옵션의 함정',
     f'보안 점검 스크립트가 `{M}/web01.mountinfo`(web01 의 mountinfo 사본)를 `findmnt -F` 로 읽어 옵션별로 마운트를 고릅니다. '
     '그런데 `findmnt -F web01.mountinfo -O nosuid` 를 돌리자 모든 마운트가 나와 "전부 nosuid 가 있다"고 보고했습니다.\n\n'
     f'1. **nosuid 가 없는** 마운트 지점을 `{A3}` 에,\n2. **noexec 가 붙은** 마운트 지점을 `{B3}` 에 한 줄에 하나씩 적으세요.\n\n'
     '가능하면 `findmnt -O` 로 바르게 고르는 방법을 찾아 보세요.',
     '`findmnt -O` 는 libmount 의 옵션 비교를 씁니다. 옵션 이름 앞의 `no` 는 "이 옵션이 없다"는 뜻으로 풀이됩니다. 그래서 `-O nosuid` 는 "suid 가 없는" 마운트를 고릅니다. '
     '`+` 를 앞에 붙이면 `no` 를 풀이하지 않고 글자 그대로 찾습니다. 결과는 `-o OPTIONS` 열과 대조해 보세요.',
     f"cd {M}; findmnt -F web01.mountinfo -l -o TARGET,OPTIONS\n"
     "findmnt -F web01.mountinfo -l -n -o TARGET -O nosuid | wc -l   # 전부. 'suid 가 없다' 로 읽힌다\n"
     "findmnt -F web01.mountinfo -l -n -o TARGET -O +nosuid           # nosuid 가 글자 그대로 있는 것\n"
     "findmnt -F web01.mountinfo -l -n -o TARGET -O nonosuid > missing_nosuid.txt   # no + nosuid = nosuid 가 없는 것\n"
     "findmnt -F web01.mountinfo -l -n -o TARGET -O +noexec > has_noexec.txt\n"
     "cat missing_nosuid.txt has_noexec.txt\n\n"
     "# mountinfo 에는 기본값(suid·dev·exec)이 적히지 않는다. 그래서 -O nosuid·-O noexec 는 늘 모든 마운트에 맞는다\n"
     "# 여러 개는 쉼표로 모두 만족: -O +nodev,nonosuid. 스크립트에서는 OPTIONS 열을 쉼표로 나눠 직접 비교해도 된다",
     S3,
     [chk('nosuid 가 없는 마운트 목록이 맞다', f'[ -s {A3} ] && [ "$(awk \'NF {{print $1}}\' {A3} | LC_ALL=C sort -u)" = "$(cat /var/tmp/.lab_m3a)" ]'),
      chk('noexec 가 붙은 마운트 목록이 맞다', f'[ -s {B3} ] && [ "$(awk \'NF {{print $1}}\' {B3} | LC_ALL=C sort -u)" = "$(cat /var/tmp/.lab_m3b)" ]')])

# ---------------------------------------------------------------- 4 로그 앞부분 잘라내기
G4 = r'''
import random, os, hashlib, datetime
R = random.SystemRandom()
os.makedirs('/srv/log', exist_ok=True)
start = datetime.datetime(2026, 2, 1)
cut = datetime.date(2026, 2, 1) + datetime.timedelta(days=R.randint(18, 40))
lv = ['INFO', 'INFO', 'INFO', 'WARN', 'ERROR', 'DEBUG']
out, off, t = [], None, start
size = 0
while size < 20 * 1024 * 1024:
    t += datetime.timedelta(seconds=R.randint(1, 60))
    if off is None and t.date() >= cut: off = size
    s = '%s %s req=%08x took=%dms %s\n' % (t.strftime('%Y-%m-%d %H:%M:%S'), R.choice(lv), R.getrandbits(32), R.randint(1, 900), 'x' * R.randint(10, 160))
    out.append(s); size += len(s)
data = ''.join(out).encode()
open('/srv/log/app.log', 'wb').write(data)
bs = os.statvfs('/srv/log').f_bsize
cl = off - off % bs
open('/var/tmp/.lab_l4', 'w').write('%s %d %d %d %s\n' % (cut.isoformat(), len(data), cl, os.stat('/srv/log/app.log').st_ino, hashlib.sha256(data[cl:]).hexdigest()))
open('/srv/log/README', 'w').write('app.log 는 app 프로세스가 열어 둔 채 계속 덧붙여 쓴다(파일을 새로 만들어 바꾸면 프로세스는 옛 파일에 계속 쓴다).\n'
    '%s 이전 기록은 지워도 된다. %s 부터의 기록은 한 바이트도 잃으면 안 된다.\n' % (cut.isoformat(), cut.isoformat()))
'''
S4 = f"rm -rf {L} /var/tmp/.lab_l4; mkdir -p {L}; " + py(G4)
CK4 = 'set -- $(cat /var/tmp/.lab_l4); f=' + L + '/app.log; '
b.nt('열린 로그의 앞부분을 복사 없이 잘라내기',
     f'`{L}/app.log` 는 앱이 열어 둔 채 계속 덧붙여 쓰는 큰 로그입니다. `{L}/README` 에 적힌 날짜 **이전 기록을 할 수 있는 만큼 지우되**, '
     '그 날짜부터의 기록은 한 바이트도 잃지 말고, **파일은 같은 inode 그대로** 두세요(새 파일로 바꿔치면 앱은 지운 옛 파일에 계속 씁니다).\n\n'
     '복사본을 만들 공간도 없다고 가정합니다. 파일 앞부분을 제자리에서 떼어 내는 방법은 블록 단위로만 됩니다. 블록 단위로 뗄 수 있는 **가장 큰 만큼** 떼어 내세요.',
     '`fallocate` 에는 파일 가운데 구간을 없애고 뒤를 당기는 모드(`--collapse-range`)가 있습니다. 구멍만 뚫는 `--punch-hole` 과 달리 파일 길이가 줄어듭니다. '
     '오프셋과 길이는 파일시스템 블록 크기(`stat -f -c %S 디렉터리`)의 배수여야 합니다. 첫 남길 줄의 바이트 위치는 `grep -b -m1` 로 찾습니다.',
     f"cd {L}; cat README; d=$(sed -n '2s/ .*//p' README)\n"
     "off=$(grep -b -m1 \"^$d\" app.log | cut -d: -f1); bs=$(stat -f -c %S .)\n"
     "len=$((off / bs * bs)); echo \"첫 남길 줄 $off 바이트, 블록 $bs, 뗄 길이 $len\"\n"
     "ls -li app.log\nfallocate --collapse-range --offset 0 --length $len app.log\n"
     "ls -li app.log; head -c 300 app.log; echo; grep -m1 -n \"^$d\" app.log\n\n"
     "# 남은 맨 앞에는 날짜 이전 줄의 끝 조각과 몇 줄이 블록 크기만큼 덜 지워져 남는다(블록 단위의 한계)\n"
     "# tail -c +N > 새파일 && mv 는 inode 가 바뀌어, 열어 둔 앱은 지워진 옛 파일에 계속 쓰고 공간도 돌아오지 않는다\n"
     "# fallocate(2) 문서상 collapse-range 는 ext4·XFS 등에서 되고 파일시스템마다 지원이 다르다(이 실습 장비는 overlay 위층 ext4 에서 확인). 덧붙여 쓰는 중이라면 짧게라도 쓰기를 멈추고 하는 편이 안전하다",
     S4,
     [chk('같은 inode 다', CK4 + '[ "$(stat -c %i $f)" = "$4" ]'),
      chk('남길 날짜부터의 기록이 그대로이고, 블록 단위로 뗄 수 있는 만큼 뗐다',
          CK4 + '[ "$(stat -c %s $f)" = "$(($2 - $3))" ] && [ "$(sha256sum < $f | cut -d" " -f1)" = "$5" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/mnt
cat paths.txt

# 마운트마다 장치 번호(MAJ:MIN)와 장치 안의 위치(FSROOT)를 본다
findmnt -F app02.mountinfo -o TARGET,MAJ:MIN,FSROOT

# 경로마다 (1) 가장 길게 겹치는 TARGET 의 MAJ:MIN 과 FSROOT 를 보고 (2) MAJ:MIN 이 같고 FSROOT 가 / 인 줄을 찾는다
# 그 줄의 TARGET + (1)의 FSROOT + 나머지 경로가 답이다. 그런 줄이 없으면 - 를 쓴다
cat > where.txt <<'EOF'
/var/www/help/img-165.html /srv/data/exports/help/img-165.html
/backup/latest/data-463.tar -
/opt/billing/state/note-837.db /var/lib/billing/note-837.db
/srv/static/note-301.css /srv/data/exports/help/static/note-301.css
EOF

# 두 번 겹친 bind(하위 디렉터리를 bind 한 곳의 하위를 또 bind)도 FSROOT 는 늘 장치 루트 기준이라 한 번에 풀린다
# 장치의 루트가 어디에도 마운트돼 있지 않으면(백업 스냅숏 디렉터리만 붙인 경우) 이 서버에서는 다른 경로로 그 파일에 닿을 수 없다
# 살아 있는 시스템이라면 findmnt -o TARGET,SOURCE,FSROOT /etc/hosts 처럼 컨테이너의 bind 파일도 같은 방법으로 본다''',
    2: EX + '''cd /srv/mnt

# 위치와 전파 표시만 본다. /var/lib/kubelet 의 shared 번호가 호스트의 그룹이다
grep kubelet node7.mountinfo | cut -d' ' -f5,7-8

# 받는 곳: 호스트 그룹 번호가 shared 나 master 로 붙은 것. 그중 다른 번호의 shared 도 붙은 것이 있으면, 그 번호가 붙은 것도 넘겨받는다
# /metrics 처럼 다른 파일시스템을 붙인 것은 번호가 다르다
cat > receive.txt <<'EOF'
/run/ctr/proxy/kubelet
/run/ctr/agent/kubelet
/run/ctr/web/kubelet
/run/ctr/cache/kubelet
/run/ctr/monitor/kubelet
/run/ctr/csi-node/kubelet
EOF

# 돌려주는 곳: 호스트 그룹 번호가 shared 로 붙은 것
printf '%s\\n' /run/ctr/csi-node/kubelet > back.txt

# 쿠버네티스 mountPropagation: None = private(아무것도 안 받음), HostToContainer = rslave(master:K, 받기만), Bidirectional = rshared(shared:K, 주고받음)
# shared:S master:K 인 마운트는 K 에서 받은 것을 S 의 동료·종에게 넘기지만, 자기 아래 마운트를 K(호스트)로 돌려보내지는 않는다
# 다른 그룹의 종(master:다른 번호)이나 private 은 받지 못한다. 컨테이너가 이미 떠 있다면 전파 설정을 바꿔 다시 띄워야 한다''',
    4: EX + '''cd /srv/log
cat README

# 남길 첫 줄이 몇 바이트째인지 찾는다. 맨 앞 숫자가 위치다
grep -b -m1 '^2026-02-19' app.log | cut -c1-60
stat -f -c %S .

# 위치를 블록 크기 4096 으로 나눈 몫만큼(나머지는 버림) 블록 단위로 떼어 낸다
fallocate --collapse-range --offset 0 --length $((6902466 / 4096 * 4096)) app.log

# 번호(inode)는 그대로고 크기만 줄었다
ls -li app.log

# 남은 맨 앞에는 날짜 이전 줄의 끝 조각과 몇 줄이 블록 크기만큼 덜 지워져 남는다(블록 단위의 한계)
# tail -c +N > 새파일 && mv 는 inode 가 바뀌어, 열어 둔 앱은 지워진 옛 파일에 계속 쓰고 공간도 돌아오지 않는다
# fallocate(2) 문서상 collapse-range 는 ext4·XFS 등에서 되고 파일시스템마다 지원이 다르다(이 실습 장비는 overlay 위층 ext4 에서 확인). 덧붙여 쓰는 중이라면 짧게라도 쓰기를 멈추고 하는 편이 안전하다''',
})

if __name__ == '__main__':
    preview(b)
