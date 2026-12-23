import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from capture_kit import setup, check, same_lines
# 세트 1852: 스토리지 단원 21, LVM·RAID 묶음 끝. 씬 풀이 차는 문제, 캐시 LV, CoW 파일시스템(Btrfs·ZFS)의 체크섬과 스냅샷.
# 까닭: 2026-12-22 점검에서 410:5·442 가 씬 풀을 만드는 옵션만 묻고, 넘치게 나눠 준 뒤의 운영·lvmcache·ZFS·Btrfs 는 없었다.
# 겹침: 가상화 1039·1260 은 qcow2 의 씬. 여기는 LVM 씬 풀. 1351·1013 은 보통 LV.
# 확인: btrfs scrub·device stats 출력은 2026-12-22 btrfs-progs 5.16(커널 6.18)에서 RAID1 한쪽을 실제로 망가뜨려 얻은 형식이다.
#   lvs 출력 형식은 lvs(8)·lvmthin(7) 문서 기준이고 씬 풀을 실제로 만들어 보지는 못했다(이 환경 커널에 device-mapper 가 없음).
b = SetBuilder(1852, '씬 풀과 CoW 파일시스템 운영하기: 넘치게 나눠 준 풀, 자동 확장, 캐시 LV, 체크섬과 스냅샷',
               '실제 용량보다 많이 나눠 주는 LVM 씬 풀을 안전하게 굴리는 법과, 덮어쓰지 않고 새 자리에 쓰는(CoW) Btrfs·ZFS 의 특징을 익힙니다. 풀이 넘치면 무슨 일이 생기는지, 언제 알림을 받아야 하는지, 빠른 SSD 를 캐시로 붙일 때 무엇을 고르는지, 체크섬이 조용한 손상을 어떻게 잡는지, 지웠는데 공간이 안 돌아오는 까닭을 봅니다. 명령 출력 사본을 읽고 설정 파일을 고칩니다.',
               'linux', '스토리지', 21, 21, '🧊',
               [{"title": "lvmthin(7)", "url": "https://man7.org/linux/man-pages/man7/lvmthin.7.html"},
                {"title": "lvmcache(7)", "url": "https://man7.org/linux/man-pages/man7/lvmcache.7.html"},
                {"title": "Btrfs 문서: scrub", "url": "https://btrfs.readthedocs.io/en/latest/btrfs-scrub.html"},
                {"title": "OpenZFS 문서", "url": "https://openzfs.github.io/openzfs-docs/"}], 1852)
b.use_case = '씬 풀이 꽉 차 여러 서버가 한꺼번에 멈추는 사고를 미리 막고, 스냅샷이 붙잡은 공간을 찾아 돌려받을 수 있어요.'

b.choice('100GB 풀에서 500GB 나눠 주기',
         'LVM 씬 풀 `pool0` 의 실제 크기는 100GB 인데, 여기서 100GB 짜리 씬 볼륨을 다섯 개 만들었습니다. 오류 없이 만들어졌습니다. 어떻게 된 일인가요?',
         '씬 볼륨은 만들 때 자리를 잡지 않습니다.',
         ['쓴 만큼만 풀에서 가져가므로 만들 수 있다', 'LVM 이 자동으로 풀을 500GB 로 늘렸다', '볼륨마다 실제로는 20GB 로 줄어 있다', '데이터가 5분의 1로 압축되어 저장된다'], 0,
         '볼륨은 100GB 로 보이지만 실제로 쓴 블록만큼만 풀에서 가져갑니다. 대부분의 서버가 디스크를 다 쓰지 않으니 장비를 아낄 수 있습니다. 대신 **모두의 사용량 합이 100GB 에 닿으면** 풀이 꽉 차고, 자기 볼륨은 비어 있다고 믿는 서버들의 쓰기가 함께 실패합니다. 그래서 씬 풀은 감시와 확장 계획이 꼭 필요합니다.')
b.fill('씬 볼륨 만들기',
       '이미 있는 씬 풀 `vg0/pool0` 에서, 서버에는 200GB 로 보이는 씬 볼륨 `vm1` 을 만듭니다. 빈칸을 채우세요.',
       '실제로 차지하는 크기가 아니라 **겉보기** 크기를 주는 옵션입니다.',
       'lvcreate {0} thin {1} 200G -n vm1 --thinpool pool0 vg0',
       ['--type', '-V', '-L', '--size', '-l'], [0, 1],
       '`-V`(`--virtualsize`)는 겉보기 크기입니다. `-L` 은 실제로 자리를 잡는 크기라 풀을 만들 때 씁니다.')
b.nt('어느 풀이 먼저 위험한가',
     '`/srv/lvm/lvs.txt` 는 서버의 `lvs` 출력입니다. `Attr` 이 `t` 로 시작하는 줄이 씬 풀, `V` 로 시작하는 줄이 그 풀(`Pool` 열)에서 만든 씬 볼륨입니다.\n\n풀마다 한 줄씩 `/tmp/pools.txt` 에 `풀이름 배수 상태` 를 쓰세요.\n\n'
     '- 배수: 그 풀에서 나눠 준 씬 볼륨 크기(`LSize`)의 합 ÷ 풀 크기. 소수 첫째 자리까지(`2.5`)\n- 상태: `Data%` 나 `Meta%` 가운데 **하나라도** 80 이상이면 `위험`, 아니면 `정상`',
     '크기는 모두 `g`(GiB) 로 끝나니 떼고 더하면 됩니다. 씬 볼륨에는 `Pool` 열이 있고 풀에는 없어 열 번호가 달라집니다. 풀은 `이름 VG Attr 크기 Data% Meta%`, 씬 볼륨은 `이름 VG Attr 크기 Pool Data%` 순서입니다. `Meta%` 도 꼭 보세요.',
     "cd /srv/lvm; cat lvs.txt\nawk '$3 ~ /^t/ { size[$1] = $4 + 0; bad[$1] = ($5 >= 80 || $6 >= 80) }\n     $3 ~ /^V/ { sum[$5] += $4 + 0 }\n     END { for (p in size) printf \"%s %.1f %s\\n\", p, sum[p] / size[p], bad[p] ? \"위험\" : \"정상\" }' lvs.txt > /tmp/pools.txt\ncat /tmp/pools.txt\n\n"
     "# awk 에서 \"200.00g\" + 0 은 200 이다\n# 배수가 크다고 바로 위험한 것은 아니고, 실제 사용률과 늘어나는 속도가 중요하다\n# 메타데이터(어느 블록이 누구 것인지 적은 표)가 차면 데이터 공간이 남아도 쓰기가 멈추고 복구가 더 까다롭다. 스냅샷을 많이 만들수록 빨리 찬다",
     setup(r'''
         fresh('/srv/lvm', '/tmp/pools.txt')
         L, out = [], []
         names = r.sample(['pool0', 'fast', 'dbpool', 'vmpool', 'archive'], 4)
         kinds = [(r.uniform(82, 97), r.uniform(10, 50)), (r.uniform(20, 60), r.uniform(82, 96)), (r.uniform(20, 78), r.uniform(5, 60)), (r.uniform(20, 78), r.uniform(5, 78))]
         r.shuffle(kinds); k = 0
         for p, (d, m) in zip(names, kinds):
             size = r.choice([200, 400, 500]); L.append((p, f"  {p:<10} vg0 twi-aotz-- {size:>7}.00g         {d:6.2f} {m:6.2f}")); used = d / 100 * size
             while True:  # 볼륨마다 쓴 양을 더하면 풀의 Data% 와 맞게
                 V = [r.choice([100, 150, 200, 300, 400]) for _ in range(r.randint(3, 5))]; J = [r.uniform(.6, 1.4) for _ in V]; tot = sum(V); c = used / sum(v * j for v, j in zip(V, J))
                 if tot > size and c * max(J) < .97: break
             for v, j in zip(V, J):
                 k += 1; nm = 'vm%02d' % k; L.append((nm, f"  {nm:<10} vg0 Vwi-aotz-- {v:>7}.00g {p:<7} {c * j * 100:6.2f}"))
             out.append(f"{p} {tot / size:.1f} {'위험' if max(d, m) >= 80 else '정상'}")
         L.append(('root', "  root       vg0 -wi-ao----   50.00g"))
         put('/srv/lvm/lvs.txt', "  LV         VG  Attr         LSize   Pool    Data%  Meta%\n" + '\n'.join(x for _, x in sorted(L)) + '\n')
         ans('pools', out)
     '''),
     [chk('풀마다 배수와 상태가 맞는다', check(r"""
          w = {x.split()[0]: x.split()[1:] for x in want('pools')}; g = {x.split()[0]: x.split()[1:] for x in lines('/tmp/pools.txt')}
          try: ok(set(w) == set(g) and len(lines('/tmp/pools.txt')) == len(w) and all(len(g[k]) == 2 and abs(float(g[k][0]) - float(w[k][0])) < 0.11 and g[k][1] == w[k][1] for k in w))
          except ValueError: ok(False)
      """))])
CONF = '''# LVM 설정 (/etc/lvm/lvm.conf 사본)
devices {
	issue_discards = 0
}
activation {
	# 옛 방식(COW) 스냅샷의 자동 확장
	snapshot_autoextend_threshold = 100
	snapshot_autoextend_percent = 20

	# 씬 풀의 자동 확장. 문턱값이 100 이면 끔
	# thin_pool_autoextend_threshold = 80
	thin_pool_autoextend_threshold = 100
	thin_pool_autoextend_percent = %d

	monitoring = 1
}
'''
b.nt('풀이 저절로 커지게 하기',
     'LVM 은 씬 풀이 일정 비율까지 차면 VG 의 빈 공간으로 풀을 저절로 늘려 줄 수 있습니다. 그런데 이 서버의 `/srv/lvm/lvm.conf` 에서는 꺼져 있습니다. 풀이 **70% 차면 20% 씩** 늘어나도록 두 설정을 고치세요. 다른 설정은 건드리지 않습니다.',
     '`activation` 부분의 `thin_pool_autoextend_threshold` 와 `thin_pool_autoextend_percent` 입니다. 문턱값이 `100` 이면 자동 확장을 끈 것입니다. `snapshot_autoextend_…` 은 옛 방식 스냅샷용이라 다른 설정입니다.',
     "cd /srv/lvm; grep -n autoextend lvm.conf\nsed -i -E 's/^([[:space:]]*thin_pool_autoextend_threshold *= *).*/\\170/; s/^([[:space:]]*thin_pool_autoextend_percent *= *).*/\\120/' lvm.conf\ngrep -n thin_pool_autoextend lvm.conf\n\n"
     "# dmeventd 가 풀을 지켜보다가 늘린다. 실제 서버에서는 lvs -o+seg_monitor 로 monitored 인지 확인한다\n# VG 에 빈 공간이 없으면 늘릴 수 없다. 자동 확장은 VG 여유 공간 감시와 함께 써야 한다",
     setup(r'''
         fresh('/srv/lvm')
         t = @CONF@ % r.choice([5, 10])
         put('/srv/lvm/lvm.conf', t); ans('conf', [t])
     '''.replace('@CONF@', repr(CONF))),
     [chk('70% 에서 20% 씩 늘어나고 다른 설정은 그대로다', check(r"""
          def P(t):
              return [(k, v.split('#')[0].strip()) for k, v in (x.split('=', 1) for x in t.split('\n') if '=' in x and not x.strip().startswith('#')) for k in [k.strip()]]
          try: g = P(open('/srv/lvm/lvm.conf').read())
          except OSError: ok(False)
          w = dict(P(want('conf')[0])); w.update(thin_pool_autoextend_threshold='70', thin_pool_autoextend_percent='20')
          ok(dict(g) == w and len(g) == len(w))
      """))])
b.choice('SSD 를 캐시로 붙일 때',
         'HDD 로 만든 LV 앞에 SSD 하나를 `lvmcache` 로 붙이려 합니다. 캐시 방식에는 `writethrough` 와 `writeback` 이 있습니다. SSD 가 갑자기 고장 났을 때의 차이는 무엇인가요?',
         '쓰기가 끝났다고 답하는 때에 데이터가 HDD 에 있는지 생각해 보세요.',
         ['writeback 은 HDD 에 못 내린 데이터를 잃는다', 'writethrough 는 HDD 에 못 내린 데이터를 잃는다', '둘 다 HDD 에 모두 있어 잃는 것이 없다', '둘 다 SSD 에만 쓰므로 전체를 잃는다'], 0,
         '`writethrough` 는 HDD 까지 쓴 뒤에 끝났다고 하므로 SSD 가 죽어도 데이터가 온전합니다. 대신 쓰기는 빨라지지 않습니다. `writeback` 은 SSD 에만 쓰고 끝났다고 해서 빠르지만, 아직 내리지 못한 블록은 SSD 와 함께 사라집니다. writeback 을 쓰려면 SSD 두 개를 RAID 1 로 묶어 붙입니다. 기본은 writethrough 입니다.')
b.choice('덮어쓰지 않는 파일시스템',
         'Btrfs 와 ZFS 는 파일의 가운데를 고칠 때 옛 블록을 그 자리에서 덮어쓰지 않고 **새 자리에 쓴 뒤 가리키는 곳만 바꿉니다**(CoW). 이 덕분에 쉬워지는 일은 무엇인가요?',
         '옛 블록이 그대로 남아 있다는 점을 쓰면 됩니다.',
         ['스냅샷을 복사 없이 바로 만든다', '파일을 압축 없이 절반 크기로 줄인다', '디스크가 고장 나도 백업이 필요 없다', '데이터베이스의 무작위 쓰기가 빨라진다'], 0,
         '스냅샷은 "지금 가리키는 블록들을 지우지 마라" 고 적어 두는 것뿐이라 크기와 상관없이 금방 끝나고 처음에는 공간도 거의 들지 않습니다. 쓰는 도중 전원이 나가도 옛 상태가 온전합니다. 반대로 무작위로 고치는 큰 파일(DB, VM 디스크)은 블록이 흩어져 느려질 수 있습니다. 같은 디스크 안의 스냅샷은 디스크가 고장 나면 함께 잃으니 백업이 아닙니다.')
b.nt('조용히 상한 디스크 찾기',
     'Btrfs 는 블록마다 체크섬을 적어 두고, `scrub` 은 모든 블록을 읽어 체크섬과 맞춰 봅니다. 디스크 두 개를 묶은 파일시스템이 셋 있습니다. 데이터를 두 벌 두는(RAID 1) 것도, 한 벌만 두는 것도 있습니다. 결과가 `/srv/btrfs/` 에 있습니다. `<이름>.scrub` 은 `btrfs scrub status`, `<이름>.stats` 는 `btrfs device stats` 의 출력입니다.\n\n'
     '파일시스템마다 한 줄씩 `/tmp/scrub.txt` 에 쓰세요.\n\n- 틀린 블록이 없으면: `이름 정상`\n- 틀린 블록을 모두 고쳤으면: `이름 고침 장치`(체크섬이 틀린 장치 경로)\n- 고치지 못한 블록이 있으면: `이름 손실 장치`',
     '`Error summary` 가 `no errors found` 면 정상입니다. 아니면 `Uncorrectable` 이 0 인지 보세요. 장치는 `.stats` 에서 `corruption_errs` 가 0 이 아닌 줄의 대괄호 안입니다. 다른 종류의 오류 숫자와 헷갈리지 마세요.',
     "cd /srv/btrfs; head -20 *.scrub; grep -H corruption_errs *.stats\nfor f in *.scrub; do n=${f%.scrub}\n  dev=$(sed -n 's/^\\[\\(.*\\)\\]\\.corruption_errs  *[1-9][0-9]*$/\\1/p' $n.stats)\n  if grep -q 'no errors found' $f; then echo \"$n 정상\"\n  elif grep -qE 'Uncorrectable: +0$' $f; then echo \"$n 고침 $dev\"\n  else echo \"$n 손실 $dev\"; fi\ndone > /tmp/scrub.txt\ncat /tmp/scrub.txt\n\n"
     "# 보통 RAID 1 은 두 디스크의 내용이 다르면 어느 쪽이 맞는지 모른다. 체크섬이 있으면 맞는 쪽을 알아 틀린 쪽을 고쳐 쓴다\n# 고쳤더라도 같은 장치에서 되풀이되면 디스크나 케이블, 메모리를 의심한다. 손실이면 백업에서 그 파일을 되살린다\n# 데이터를 한 벌만 두면 틀린 것을 알아채기만 하고 고치지는 못한다. 손실이 난 파일시스템이 그 경우다(두 벌 두는 메타데이터만 고쳐졌다). scrub 은 한 달에 한 번쯤 돌린다",
     setup(r'''
         fresh('/srv/btrfs', '/tmp/scrub.txt')
         names = r.sample(['photos', 'backup', 'home', 'media', 'archive'], 3); kinds = ['ok', 'fix', 'lost']; r.shuffle(kinds); out = []; letters = 'bcdefghi'
         for i, (n, k) in enumerate(zip(names, kinds)):
             devs = [f'/dev/sd{letters[2 * i]}', f'/dev/sd{letters[2 * i + 1]}']; bad = r.choice(devs); e = 0 if k == 'ok' else r.randint(12, 900); u = r.randint(e * 2 // 3, e - 1) if k == 'lost' else 0
             h = f"UUID:             {r.getrandbits(32):08x}-{r.getrandbits(16):04x}-4{r.getrandbits(12):03x}-a{r.getrandbits(12):03x}-{r.getrandbits(48):012x}\nScrub started:    Sun Dec 20 03:00:0{i} 2026\nStatus:           finished\nDuration:         0:{r.randint(20, 59)}:{r.randint(10, 59)}\nTotal to scrub:   {r.uniform(300, 900):.2f}GiB\nRate:             {r.uniform(120, 260):.2f}MiB/s\n"
             h += "Error summary:    no errors found\n" if k == 'ok' else f"Error summary:    csum={e}\n  Corrected:      {e - u}\n  Uncorrectable:  {u}\n  Unverified:     0\n"
             put(f'/srv/btrfs/{n}.scrub', h)
             other = r.choice(devs)
             put(f'/srv/btrfs/{n}.stats', ''.join(f"[{d}].{c:<16} {(e if c == 'corruption_errs' and d == bad else r.randint(1, 3) if c == 'flush_io_errs' and d == other and k != 'fix' else 0)}\n" for d in devs for c in ('write_io_errs', 'read_io_errs', 'flush_io_errs', 'corruption_errs', 'generation_errs')))
             out.append(f"{n} 정상" if k == 'ok' else f"{n} {'고침' if k == 'fix' else '손실'} {bad}")
         ans('scrub', out)
     '''),
     [chk('파일시스템마다 결과와 장치가 맞는다', same_lines('/tmp/scrub.txt', 'scrub'))])
b.nt('지웠는데 공간이 안 돌아온다',
     'ZFS 풀 `tank` 가 거의 찼습니다. 담당자가 큰 파일을 지웠지만 여유 공간이 늘지 않았습니다. `/srv/zfs/space.txt` 는 `zfs list -o space -r tank` 의 출력입니다. 열의 뜻은 이렇습니다.\n\n'
     '- `USED`: 그 데이터셋이 차지하는 전체\n- `USEDSNAP`: **스냅샷만** 붙잡고 있는 양. 스냅샷을 모두 지우면 돌아올 공간\n- `USEDDS`: 지금 보이는 파일들이 쓰는 양\n- `USEDCHILD`: 아래 데이터셋들이 쓰는 양\n\n'
     '스냅샷이 가장 많은 공간을 붙잡고 있는 데이터셋을 찾아, `/tmp/zfs.txt` 에 `데이터셋 USEDSNAP값` 을 한 줄로(출력에 보이는 그대로) 쓰세요.',
     '단위가 `K`, `M`, `G`, `T` 로 섞여 있어 숫자만 비교하면 틀립니다. `sort -h` 는 이런 값을 크기대로 정렬합니다. `USED` 가 가장 큰 데이터셋과 답이 다를 수 있습니다.',
     "cat /srv/zfs/space.txt\nawk 'NR > 1 { print $1, $4 }' /srv/zfs/space.txt | sort -k2,2h | tail -1 > /tmp/zfs.txt\ncat /tmp/zfs.txt\n\n"
     "# 지운 파일의 블록을 스냅샷이 아직 가리키고 있어서 돌려받지 못한 것이다. Btrfs 스냅샷도 같다\n# zfs list -t snapshot -o name,used 데이터셋 으로 스냅샷마다 보고, 보존 기간이 지난 것을 zfs destroy 로 지운다\n# 스냅샷 하나의 used 는 그것 혼자만 붙잡은 양이다. 여러 스냅샷이 함께 붙잡은 블록은 그 스냅샷들을 모두 지워야 돌아온다",
     setup(r'''
         fresh('/srv/zfs', '/tmp/zfs.txt')
         def h(g):
             for u, m in (('T', 1024), ('G', 1), ('M', 1 / 1024)):
                 if g >= m: v = g / m; return (f'{v:.2f}' if v < 10 else f'{v:.1f}' if v < 100 else f'{v:.0f}') + u
         names = r.sample(['tank/home', 'tank/db', 'tank/vm', 'tank/media', 'tank/logs', 'tank/build'], 5)
         snaps = [r.uniform(1.1, 2.4) * 1024, r.uniform(300, 900), r.uniform(40, 90), r.uniform(400, 990) / 1024, r.uniform(2, 9)]
         ds = [r.uniform(100, 400), r.uniform(3.5, 6) * 1024, r.uniform(20, 90), r.uniform(500, 900), r.uniform(5, 30)]
         rows = sorted((n, s, d) for n, s, d in zip(names, snaps, ds)); tot = sum(s + d for _, s, d in rows); av = r.uniform(20, 60)
         f = lambda *c: '%-12s %6s %6s %9s %7s %13s %10s\n' % c
         t = f('NAME', 'AVAIL', 'USED', 'USEDSNAP', 'USEDDS', 'USEDREFRESERV', 'USEDCHILD') + f('tank', h(av), h(tot), '0B', '96K', '0B', h(tot))
         for n, s, d in rows: t += f(n, h(av), h(s + d), h(s), h(d), '0B', '0B')
         put('/srv/zfs/space.txt', t); ans('zfs', [f"{names[0]} {h(snaps[0])}"])
     '''),
     [chk('스냅샷이 가장 많이 붙잡은 데이터셋이다', same_lines('/tmp/zfs.txt', 'zfs'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    3: EX + '''cat /srv/lvm/lvs.txt

# 풀마다 Pool 칸에 그 이름이 적힌 씬 볼륨의 크기를 더해 풀 크기로 나눈다. fast 를 예로 들면
awk 'BEGIN {print (150 + 150 + 200 + 300 + 150) / 200}'

# Data% 나 Meta% 중 하나라도 80 이상이면 위험이다
cat > /tmp/pools.txt <<'EOF'
archive 3.5 위험
pool0 3.5 위험
vmpool 1.8 정상
fast 4.8 정상
EOF

# 배수가 크다고 바로 위험한 것은 아니고, 실제 사용률과 늘어나는 속도가 중요하다
# 메타데이터(어느 블록이 누구 것인지 적은 표)가 차면 데이터 공간이 남아도 쓰기가 멈추고 복구가 더 까다롭다. 스냅샷을 많이 만들수록 빨리 찬다''',
    7: EX + '''cd /srv/btrfs

# no errors found 면 정상, Uncorrectable 이 0 이면 고침, 0 이 아니면 손실이다
grep -E 'Error summary|Uncorrectable' *.scrub

# 체크섬이 틀린 장치는 corruption_errs 가 0 이 아닌 줄의 대괄호 안이다
grep corruption_errs *.stats

cat > /tmp/scrub.txt <<'EOF'
archive 손실 /dev/sdb
media 고침 /dev/sde
photos 정상
EOF

# 보통 RAID 1 은 두 디스크의 내용이 다르면 어느 쪽이 맞는지 모른다. 체크섬이 있으면 맞는 쪽을 알아 틀린 쪽을 고쳐 쓴다
# 고쳤더라도 같은 장치에서 되풀이되면 디스크나 케이블, 메모리를 의심한다. 손실이면 백업에서 그 파일을 되살린다
# 데이터를 한 벌만 두면 틀린 것을 알아채기만 하고 고치지는 못한다. 손실이 난 파일시스템이 그 경우다(두 벌 두는 메타데이터만 고쳐졌다). scrub 은 한 달에 한 번쯤 돌린다''',
})

if __name__ == '__main__':
    preview(b)
