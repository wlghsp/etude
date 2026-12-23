import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from capture_kit import setup, check, same_lines
from algo_fn import steps
# 세트 1853: 스토리지 단원 21. 1850(페이지 캐시) 바로 뒤. 블록 계층의 스케줄러·미리 읽기·TRIM.
# 까닭: 2026-12-22 점검에서 I/O 스케줄러와 readahead 는 한 문제도 없고, TRIM 은 mkfs.xfs -K 처럼 옵션 이름으로만 나왔다.
# 겹침: 463·1009·1269 는 VM 디스크의 discard 옵션, 582·1029 는 iostat. 여기는 호스트의 블록 장치 설정.
# 확인: lsblk -D 의 열과 '0B'/'4K' 모양, scheduler 파일의 [대괄호] 모양은 2026-12-22 실제 리눅스(커널 6.18, util-linux 2.39)에서 본 것이다.
b = SetBuilder(1853, '블록 장치 다듬기: I/O 스케줄러, 미리 읽기, TRIM',
               '쓰기와 읽기가 디스크에 가기 직전에 지나는 블록 계층을 봅니다. 디스크 종류마다 어떤 스케줄러가 어울리는지 고르고 재부팅 뒤에도 남게 하고, 미리 읽기가 돕는 일과 방해하는 일을 가리고, SSD 에 "이 자리는 비었다" 고 알려 주는 TRIM 이 어디서 통하는지 확인합니다. 실습에서는 서버의 `/sys` 사본과 명령 출력을 읽습니다.',
               'linux', '스토리지', 21, 21, '🎛️',
               [{"title": "커널 문서: 블록 장치 queue 속성", "url": "https://docs.kernel.org/block/queue-sysfs.html"},
                {"title": "fstrim(8)", "url": "https://man7.org/linux/man-pages/man8/fstrim.8.html"},
                {"title": "udev(7)", "url": "https://man7.org/linux/man-pages/man7/udev.7.html"}], 1853)
b.use_case = '디스크를 바꾸거나 새 서버를 받았을 때, 스케줄러와 TRIM 이 제대로 켜져 있는지 몇 분 만에 점검할 수 있어요.'

steps(b, '쓰기가 지나는 길',
      '프로그램이 쓴 데이터가 디스크에 닿기까지 지나는 곳을 차례로 놓으세요.',
      '스케줄러는 드라이버가 디스크에 보내기 바로 전에 요청을 줄 세웁니다.',
      ['프로그램이 write 로 커널에 넘긴다', '페이지 캐시에 더티 페이지로 쌓인다', '파일시스템이 디스크의 어느 블록에 쓸지 정한다', 'I/O 스케줄러가 요청을 합치고 순서를 정한다', '장치 드라이버가 디스크에 명령을 보낸다'],
      '보통의(버퍼를 거치는) 쓰기가 지나는 길입니다. `O_DIRECT` 로 열면 페이지 캐시를 건너뜁니다. 느릴 때 어디가 막혔는지 이 순서로 좁혀 갑니다. 디스크에 도착한 뒤에도 장치 안의 캐시가 한 겹 더 있습니다.')
b.choice('스케줄러는 왜 있을까',
         '회전하는 HDD 에 여러 프로그램의 요청이 뒤섞여 들어옵니다. `mq-deadline` 같은 I/O 스케줄러가 하는 일은 무엇인가요?',
         'HDD 는 헤드가 움직이는 데 시간이 가장 많이 듭니다.',
         ['가까운 자리끼리 묶되 너무 기다린 것은 먼저 보낸다', '들어온 순서를 지켜 하나씩 끝날 때까지 기다린다', '자주 읽는 블록을 메모리에 올려 요청을 없앤다', '요청을 압축해 디스크로 가는 양을 줄인다'], 0,
         '위치 순으로 묶으면 헤드가 덜 움직여 처리량이 오릅니다. 그러다 먼 자리의 요청이 계속 밀리면 안 되니 기한(deadline)을 둡니다. NVMe SSD 는 헤드가 없고 장치가 여러 요청을 스스로 동시에 처리하므로, 순서를 고민하는 시간이 오히려 손해라 `none` 이 흔합니다. `bfq` 는 프로그램끼리 공평하게 나눠 데스크톱의 반응을 좋게 합니다.')
b.nt('디스크에 안 맞는 스케줄러 찾기',
     '서버 한 대의 `/sys/block` 사본이 `/srv/host/sys/block/` 에 있습니다. 장치마다 `queue/rotational`(회전하면 1)과 `queue/scheduler` 를 봅니다. `scheduler` 파일은 고를 수 있는 것을 늘어놓고 **지금 쓰는 것을 대괄호**로 표시합니다.\n\n```\nnone [mq-deadline] kyber bfq\n```\n\n'
     '이 팀의 기준은 회전 디스크는 `mq-deadline`, 회전하지 않는 디스크는 `none` 입니다. 기준에 어긋난 장치마다 `/tmp/sched.txt` 에 한 줄씩 `장치 지금값 바꿀값` 을 쓰세요.',
     '대괄호 안의 값만 뽑으려면 `sed "s/.*\\[\\(.*\\)\\].*/\\1/"` 를 쓸 수 있습니다. 고를 수 있는 목록에 있다고 지금 쓰는 것은 아닙니다. 장치 이름이 `sd` 로 시작해도 SSD 일 수 있으니 `rotational` 로 판단하세요.',
     "cd /srv/host/sys/block; grep . */queue/rotational */queue/scheduler\nfor d in *; do\n  cur=$(sed 's/.*\\[\\(.*\\)\\].*/\\1/' $d/queue/scheduler)\n  [ \"$(cat $d/queue/rotational)\" = 1 ] && want=mq-deadline || want=none\n  [ \"$cur\" = \"$want\" ] || echo \"$d $cur $want\"\ndone > /tmp/sched.txt\ncat /tmp/sched.txt\n\n"
     "# 실제 서버에서는 echo mq-deadline > /sys/block/sda/queue/scheduler 로 바로 바뀐다. 재부팅하면 돌아가므로 다음 문제처럼 규칙으로 남긴다\n# RAID 카드 뒤의 디스크는 SSD 인데 rotational 이 1 로 나오기도 한다. 이상하면 실제 장비를 확인한다",
     setup(r'''
         fresh('/srv/host', '/tmp/sched.txt'); out = []
         devs = ['sda', 'sdb', 'sdc', 'sdd', 'sde', 'nvme0n1', 'nvme1n1']; rot = dict(zip(devs, r.sample([1, 1, 1, 0, 0], 5) + [0, 0]))
         bad = set(r.sample([d for d in devs if rot[d]], r.randint(1, 2)) + r.sample([d for d in devs if not rot[d]], 2))
         for d in devs:
             good = 'mq-deadline' if rot[d] else 'none'; av = ['none', 'mq-deadline', 'kyber', 'bfq']
             cur = r.choice([x for x in av if x != good]) if d in bad else good
             put(f'/srv/host/sys/block/{d}/queue/rotational', f'{rot[d]}\n'); put(f'/srv/host/sys/block/{d}/queue/read_ahead_kb', '128\n')
             put(f'/srv/host/sys/block/{d}/queue/scheduler', ' '.join(f'[{x}]' if x == cur else x for x in av) + '\n')
             if d in bad: out.append(f'{d} {cur} {good}')
         ans('sched', out)
     '''),
     [chk('기준에 어긋난 장치와 바꿀 값이 맞는다', same_lines('/tmp/sched.txt', 'sched'))])
RULE = r"""
import fnmatch, shlex
def parse(t):
    out = []
    for x in t.replace('\\\n', ' ').split('\n'):
        x = x.strip()
        if x and not x.startswith('#'): out.append(re.findall(r'([A-Z]+(?:\{[^}]*\})?)\s*(==|!=|\+=|:=|=)\s*"([^"]*)"', x))
    return out
def run(rules, ev):
    res = {}
    for ru in rules:
        hit = True; todo = {}
        for k, op, v in ru:
            if op in ('==', '!='):
                m = any(fnmatch.fnmatchcase(ev.get(k, ''), p) for p in v.split('|'))
                hit = hit and (m == (op == '=='))
            else: todo[k] = v
        if hit: res.update(todo)
    return res
try: R = parse(open('/srv/host/60-iosched.rules').read())
except OSError: ok(False)
E = lambda k, rot, a='add', dt='disk': {'ACTION': a, 'SUBSYSTEM': 'block', 'KERNEL': k, 'ATTR{queue/rotational}': rot, 'ENV{DEVTYPE}': dt}
S = 'ATTR{queue/scheduler}'
"""
b.nt('재부팅해도 남는 규칙',
     '`/sys` 에 쓴 값은 재부팅하면 사라집니다. 장치가 나타날 때마다 정해 주는 udev 규칙을 `/srv/host/60-iosched.rules` 에 쓰세요(실제 서버라면 `/etc/udev/rules.d/` 아래).\n\n- `sda`, `sdb` 처럼 `sd` 로 시작하는 디스크 가운데 **회전하는 것**: `mq-deadline`\n- `sd` 로 시작하는 디스크 가운데 **회전하지 않는 것**: `none`\n- 장치가 추가될 때(`add`)와 바뀔 때(`change`) 모두\n\nudev 규칙 한 줄은 조건과 할 일을 쉼표로 잇습니다. 조건은 `==`, 할 일은 `=` 입니다.\n\n```\nACTION=="add", KERNEL=="nvme*", ATTR{queue/read_ahead_kb}="256"\n```',
     '두 값 가운데 하나는 `"add|change"` 처럼 세로줄로 적습니다. 디스크 전체만 고르려면 `KERNEL=="sd[a-z]"` 입니다(`sda1` 같은 파티션에는 queue 가 없습니다). 회전 여부는 `ATTR{queue/rotational}=="1"` 로 봅니다. 할 일에 `==` 를 쓰면 비교가 되어 아무것도 바뀌지 않습니다.',
     "cat > /srv/host/60-iosched.rules <<'EOF'\nACTION==\"add|change\", KERNEL==\"sd[a-z]\", ATTR{queue/rotational}==\"1\", ATTR{queue/scheduler}=\"mq-deadline\"\nACTION==\"add|change\", KERNEL==\"sd[a-z]\", ATTR{queue/rotational}==\"0\", ATTR{queue/scheduler}=\"none\"\nEOF\ncat /srv/host/60-iosched.rules\n\n"
     "# 실제 서버에서는 udevadm control --reload 뒤 udevadm trigger --subsystem-match=block --action=change 로 바로 적용한다\n# 디스크가 26개를 넘으면 sdaa 부터 이어진다. 그런 서버는 KERNEL==\"sd[a-z]|sd[a-z][a-z]\" 로 적는다",
     setup("fresh('/srv/host/60-iosched.rules'); os.makedirs('/srv/host', exist_ok=True)"),
     [chk('회전 디스크와 SSD 에 맞는 스케줄러가 들어간다', check(RULE + "ok(all(run(R, E(k, x, a)).get(S) == v for k in ('sda', 'sdc', 'sdz') for a in ('add', 'change') for x, v in (('1', 'mq-deadline'), ('0', 'none'))))")),
      chk('다른 장치와 장치가 빠질 때는 건드리지 않는다', check(RULE + "ok(R and all(run(R, E(k, x)).get(S) is None for k in ('nvme0n1', 'sr0', 'loop0') for x in '01') and all(run(R, E('sda', x, 'remove')).get(S) is None for x in '01'))"))])
b.choice('미리 읽기를 크게 하면',
         '미리 읽기(readahead)는 파일을 차례로 읽는 것 같으면 커널이 다음 부분까지 페이지 캐시에 먼저 올려 두는 기능입니다. `read_ahead_kb` 를 128 에서 4096 으로 키웠을 때 도움이 되는 일은 무엇인가요?',
         '다음에 읽을 곳을 맞힐 수 있어야 이득입니다.',
         ['큰 백업 파일을 처음부터 끝까지 읽기', '색인으로 여기저기 한 줄씩 찾는 DB 조회', '작은 설정 파일 하나를 되풀이해 읽기', '로그 파일 끝에 한 줄씩 덧붙여 쓰기'], 0,
         '차례로 읽는 큰 파일은 다음 부분이 이미 메모리에 있어 기다림이 줄어듭니다. HDD 나 네트워크 스토리지에서 효과가 큽니다. 여기저기 읽는 DB 는 미리 올린 것이 쓰이지 않아, 크게 잡으면 디스크 대역폭과 메모리만 낭비할 수 있습니다. 장치별 값은 `blockdev --getra`(512바이트 단위)로도 봅니다.')
b.choice('TRIM 이 필요한 까닭',
         '파일을 지우면 파일시스템은 그 블록을 "비었다" 고 적습니다. 그런데 SSD 는 이 사실을 모릅니다. TRIM(discard)을 보내지 않으면 SSD 에 생기는 일은 무엇인가요?',
         'SSD 는 이미 쓰인 셀을 바로 덮어쓰지 못하고, 큰 단위로 지운 뒤에야 다시 씁니다.',
         ['지운 데이터까지 옮겨 다니느라 느려지고 더 닳는다', '지운 파일의 내용이 다른 파일에 섞여 나타난다', '빈 공간이 있어도 새 파일을 만들 수 없게 된다', '다음 부팅 때 파일시스템 점검이 강제로 돈다'], 0,
         'SSD 는 지울 단위를 비우려고 살아 있는 데이터를 다른 곳에 옮깁니다. 비었다는 것을 모르면 **쓸모없는 데이터까지 옮겨** 쓰기가 늘고, 빈 셀이 모자라 쓰기가 느려집니다. TRIM 은 "이 자리는 이제 필요 없다" 고 알려 주는 명령입니다. 씬 풀이나 VM 의 씬 디스크에서는 TRIM 이 공간을 돌려주는 역할도 합니다.')
b.nt('fstrim 이 통하는 마운트 지점',
     '`/srv/host/lsblk-D.txt` 는 `lsblk -D` 의 출력이고, `/srv/host/mounts.txt` 는 장치와 마운트 지점의 짝입니다. `DISC-GRAN`(한 번에 버릴 수 있는 단위)과 `DISC-MAX`(한 번에 버릴 수 있는 최대)가 **둘 다 0 이 아니면** 그 장치에 TRIM 을 보낼 수 있습니다.\n\n`fstrim` 이 통할 마운트 지점을 한 줄에 하나씩 `/tmp/trim.txt` 에 쓰세요.',
     '중간 계층도 봐야 합니다. LUKS(`crypt`)나 RAID 가 끼어 있으면 아래 SSD 는 TRIM 을 받는데 위의 장치에서 막히기도 합니다. 마운트된 **그 장치**의 줄을 보세요. 이름 앞의 `├─` 같은 그림 글자를 떼려면 `sed "s/[^A-Za-z0-9]*//"` 를 쓸 수 있습니다.',
     "cd /srv/host; cat lsblk-D.txt mounts.txt\nsed '1d; s/^[^A-Za-z0-9]*//' lsblk-D.txt | awk '$3 != \"0B\" && $4 != \"0B\" {print $1}' | sort > /tmp/ok.txt\nawk 'NR == FNR { ok[$1]; next } $1 in ok { print $2 }' /tmp/ok.txt mounts.txt > /tmp/trim.txt\ncat /tmp/trim.txt\n\n"
     "# LUKS 는 기본으로 TRIM 을 막는다. 어느 자리가 비었는지 드러나기 때문이다. 괜찮다면 crypttab 에 discard 를 적는다\n# 마운트 옵션 discard 는 지울 때마다 보내고, fstrim.timer 는 일주일에 한 번 모아서 보낸다. 보통 타이머로 충분하다\n# 확인은 fstrim -v 마운트지점",
     setup(r'''
         fresh('/srv/host', '/tmp/trim.txt', '/tmp/ok.txt')
         f = lambda n, g, m: '%-13s %8s %9s %8s %9s\n' % (n, '0', g, m, '0')
         luks = r.random() < .5
         hdd = r.choice(['sdb', 'sdc']); ssd = 'sdc' if hdd == 'sdb' else 'sdb'
         t = '%-13s %8s %9s %8s %9s\n' % ('NAME', 'DISC-ALN', 'DISC-GRAN', 'DISC-MAX', 'DISC-ZERO')
         t += f('nvme0n1', '512B', '2T') + f('├─nvme0n1p1', '512B', '2T') + f('└─nvme0n1p2', '512B', '2T') + f('  └─cryptdata', *(('512B', '2T') if luks else ('0B', '0B')))
         parts = {hdd: f(hdd, '0B', '0B') + f(f'└─{hdd}1', '0B', '0B'), ssd: f(ssd, '4K', '2G') + f(f'└─{ssd}1', '4K', '2G')}
         t += parts['sdb'] + parts['sdc'] + f('vda', '512B', '0B') + f('└─vda1', '512B', '0B')
         put('/srv/host/lsblk-D.txt', t)
         a, b_, c, d = r.sample(['/srv/data', '/srv/www', '/srv/archive', '/srv/cache', '/srv/db'], 4)
         M = [('nvme0n1p1', '/boot'), ('cryptdata', a), (hdd + '1', b_), (ssd + '1', c), ('vda1', d)]
         put('/srv/host/mounts.txt', ''.join('%s %s\n' % x for x in M))
         ans('trim', ['/boot', c] + ([a] if luks else []))
     '''),
     [chk('TRIM 을 보낼 수 있는 마운트 지점만 적었다', same_lines('/tmp/trim.txt', 'trim'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    3: EX + '''cd /srv/host/sys/block
grep . */queue/rotational
grep . */queue/scheduler

# rotational 이 1 이면 mq-deadline, 0 이면 none 이 맞다. 대괄호 안(지금 쓰는 것)이 그와 다른 장치만 "장치 지금값 바꿀값" 으로 적는다
cat > /tmp/sched.txt <<'EOF'
nvme0n1 bfq none
sda bfq none
sdd bfq mq-deadline
EOF

# 실제 서버에서는 echo mq-deadline > /sys/block/sda/queue/scheduler 로 바로 바뀐다. 재부팅하면 돌아가므로 다음 문제처럼 규칙으로 남긴다
# RAID 카드 뒤의 디스크는 SSD 인데 rotational 이 1 로 나오기도 한다. 이상하면 실제 장비를 확인한다''',
    7: EX + '''cd /srv/host
cat lsblk-D.txt mounts.txt

# mounts.txt 의 장치마다 lsblk 표에서 그 장치의 줄을 찾아, DISC-GRAN 과 DISC-MAX 가 둘 다 0B 가 아닌지 본다
# 아래 디스크가 아니라 마운트된 그 장치의 줄을 본다. 통과한 장치의 마운트 지점을 적는다
printf '%s\\n' /boot /srv/data /srv/www > /tmp/trim.txt

# LUKS 는 기본으로 TRIM 을 막는다. 어느 자리가 비었는지 드러나기 때문이다. 괜찮다면 crypttab 에 discard 를 적는다
# 마운트 옵션 discard 는 지울 때마다 보내고, fstrim.timer 는 일주일에 한 번 모아서 보낸다. 보통 타이머로 충분하다
# 확인은 fstrim -v 마운트지점''',
})

if __name__ == '__main__':
    preview(b)
