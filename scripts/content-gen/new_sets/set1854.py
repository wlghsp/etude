import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from capture_kit import setup, check, same_lines
from algo_fn import steps
# 세트 1854: 가상화 단원 48. 마이그레이션(1018) 뒤. 호스트가 죽었을 때: 쿼럼·펜싱·배치·여유 용량, 그리고 중첩 가상화.
# 까닭: 2026-12-22 점검에서 라이브 마이그레이션(계획된 이동)은 많은데 호스트가 갑자기 죽었을 때의 자동 복구는 한 문제도 없었다. 펜싱·중첩 가상화는 풀이 주석에 낱말로만 나왔다.
# 겹침: 1280:3 은 새 VM 을 어느 호스트에 둘지, 602 는 오버커밋 비율. OpenStack·k8s 의 어피니티 세트와는 도구가 다르다(여기는 개념과 배치표).
# 근거: Pacemaker "Clusters from Scratch"(쿼럼·STONITH), 커널 문서 virt/kvm/x86/running-nested-guests.rst, libvirt formatdomain(cpu mode·feature).
#   host-model 이 vmx·svm 을 게스트에 넘기는지는 libvirt·QEMU 판에 따라 달라 실습에서 뺐다.
b = SetBuilder(1854, '호스트가 갑자기 죽으면: 쿼럼, 펜싱, 떨어뜨려 두기, 남은 여유, 중첩 가상화',
               '계획된 이동은 라이브 마이그레이션으로 하지만, 호스트가 갑자기 죽으면 다른 호스트에서 VM 을 다시 켜야 합니다(HA). 두 곳에서 동시에 켜지면 디스크가 망가지므로 누가 켤지 정하는 쿼럼과, 죽은 줄 안 호스트를 확실히 끄는 펜싱을 배웁니다. 짝이 되는 VM 을 떨어뜨려 두고, 한 대를 잃어도 버틸 여유를 계산하고, VM 안에서 또 VM 을 돌리는 중첩 가상화를 확인합니다.',
               'linux', '가상화', 48, 48, '🚨',
               [{"title": "Pacemaker: Clusters from Scratch", "url": "https://clusterlabs.org/projects/pacemaker/doc/"},
                {"title": "커널 문서: Running nested guests with KVM", "url": "https://docs.kernel.org/virt/kvm/x86/running-nested-guests.html"},
                {"title": "libvirt: Domain XML (CPU model)", "url": "https://libvirt.org/formatdomain.html#cpu-model-and-topology"}], 1854)
b.use_case = '새벽에 호스트 한 대가 죽어도 서비스가 저절로 살아나게 준비하고, 그때 버틸 수 있는지 미리 숫자로 답할 수 있어요.'

b.choice('HA 와 라이브 마이그레이션',
         '호스트의 전원이 갑자기 나갔습니다. HA 기능이 그 위에 있던 VM 을 다른 호스트에서 살렸습니다. 게스트 안에서는 무엇이 보이나요?',
         '전원이 나간 호스트의 메모리는 이미 사라졌습니다.',
         ['갑자기 꺼졌다가 새로 부팅한 것처럼 보인다', '몇 초 멈췄다가 하던 일을 이어서 한다', '아무 일도 없었던 것처럼 접속이 이어진다', '스냅샷을 찍은 때로 되돌아가 이어서 한다'], 0,
         '라이브 마이그레이션은 **양쪽 호스트가 살아 있을 때** 메모리를 옮기는 일입니다. 호스트가 죽으면 옮길 메모리가 없으니, HA 는 공유 스토리지의 디스크로 VM 을 **다시 켭니다**. 파일시스템 점검이나 DB 복구가 돌 수 있고 접속은 끊깁니다. 끊김 없이 버티려면 VM 안의 서비스를 여러 대로 이중화해야 합니다.')
b.choice('연락이 안 되면 죽은 것일까',
         '호스트 A 와 B 가 스토리지를 함께 씁니다. B 가 보기에 A 가 연락이 안 됩니다. 사실은 둘 사이의 관리망만 끊겼고 A 의 VM 은 멀쩡히 돌고 있습니다. B 가 A 의 VM 을 바로 켜면 무슨 일이 생기나요?',
         '같은 디스크 이미지를 두 VM 이 동시에 씁니다.',
         ['같은 디스크에 두 곳이 써서 파일시스템이 망가진다', '늦게 켜진 쪽이 먼저 켜진 쪽을 저절로 끈다', '두 VM 이 디스크를 반씩 나눠 쓰며 느려진다', '스토리지가 두 VM 의 내용을 자동으로 합친다'], 0,
         '**스플릿 브레인**입니다. 연락이 끊긴 것만으로는 상대가 죽었는지, 길이 끊겼는지 알 수 없습니다. 보통의 파일시스템은 두 곳이 동시에 쓰는 것을 전혀 대비하지 않아 금방 깨집니다. QEMU 의 이미지 잠금이 막아 주는 경우도 있지만 스토리지 종류에 따라 통하지 않으니, 켜기 전에 상대를 **확실히 꺼야** 합니다.')
steps(b, '다른 호스트에서 다시 켜기까지',
      '호스트 A 가 응답하지 않을 때, 남은 호스트들이 A 의 VM 을 안전하게 살리는 순서대로 놓으세요.',
      '켜기 전에 두 가지를 확인합니다. 우리가 결정할 자격이 있는지, 상대가 정말 꺼졌는지.',
      ['A 에서 오던 신호(하트비트)가 정해진 시간 넘게 끊긴다', '남은 호스트들이 과반인지(쿼럼) 확인한다', 'A 의 전원을 관리 포트(IPMI)로 강제로 끈다', '전원이 꺼졌다는 답을 확인한다', 'A 에 있던 VM 을 여유가 있는 호스트에서 켠다'],
      '세 번째 단계가 **펜싱**(STONITH)입니다. 살아 있을지도 모르는 호스트를 끄는 것이 거칠어 보여도, 두 곳에서 켜지는 것보다 훨씬 안전합니다. 전원 끄기가 실패하면 VM 을 켜지 않고 멈춰 기다리는 것이 맞습니다. 그래서 펜싱 장치는 평소에 시험해 둬야 합니다.')
b.nt('어느 쪽이 계속 돌아도 되나',
     '클러스터의 네트워크가 둘로 갈라졌을 때, **전체 표의 과반(절반 초과)** 을 가진 쪽만 VM 을 돌릴 수 있습니다. 호스트는 한 표씩이고, 따로 둔 심판(witness)도 한 표입니다. `/srv/ha/splits.txt` 에 상황이 한 줄에 하나씩 있습니다.\n\n```\n상황이름 전체표 왼쪽표 오른쪽표\n```\n\n왼쪽과 오른쪽을 더한 것이 전체보다 작으면 나머지는 꺼져 있거나 어느 쪽과도 연락이 안 되는 표입니다. 상황마다 `/tmp/quorum.txt` 에 `상황이름 결과` 를 쓰세요. 결과는 `왼쪽`, `오른쪽`, `없음`(양쪽 다 멈춤) 가운데 하나입니다.',
     '과반은 **연락되는 표가 아니라 전체 표**를 기준으로 셉니다. 전체가 4표면 3표가 필요합니다. 정확히 절반은 과반이 아닙니다.',
     "cat /srv/ha/splits.txt\nawk '!/^#/ { r = \"없음\"; if ($3 * 2 > $2) r = \"왼쪽\"; if ($4 * 2 > $2) r = \"오른쪽\"; print $1, r }' /srv/ha/splits.txt > /tmp/quorum.txt\ncat /tmp/quorum.txt\n\n"
     "# 과반은 동시에 두 쪽이 가질 수 없다. 그래서 스플릿 브레인이 생기지 않는다\n# 호스트가 짝수면 반반으로 갈려 둘 다 멈출 수 있다. 두 대짜리 클러스터에 심판 한 표를 더하는 까닭이다\n# 심판은 VM 을 돌리지 않는 작은 서버나 공유 디스크의 작은 영역이면 되고, 두 호스트와 다른 장소에 둔다",
     setup(r'''
         fresh('/srv/ha', '/tmp/quorum.txt')
         S = [(5, 3, 2), (5, 2, 3), (4, 2, 2), (3, 1, 2), (6, 3, 3), (5, 2, 2), (3, 1, 1), (7, 4, 3), (4, 3, 1), (2, 1, 1), (6, 3, 2), (7, 3, 3)]
         must = [(4, 2, 2), r.choice([(5, 2, 2), (3, 1, 1), (6, 3, 2)]), r.choice([(5, 2, 3), (3, 1, 2)]), r.choice([(5, 3, 2), (7, 4, 3), (4, 3, 1)])]
         c = must + r.sample([x for x in S if x not in must], 3); r.shuffle(c)
         n = r.sample(['rack-a', 'rack-b', 'office', 'dc1-dc2', 'lab', 'branch', 'edge', 'seoul-busan'], 7)
         put('/srv/ha/splits.txt', '# 상황 전체표 왼쪽표 오른쪽표\n' + ''.join(f'{a} {t} {x} {y}\n' for a, (t, x, y) in zip(n, c)))
         ans('q', [f"{a} {'왼쪽' if 2 * x > t else '오른쪽' if 2 * y > t else '없음'}" for a, (t, x, y) in zip(n, c)])
     '''),
     [chk('상황마다 돌 수 있는 쪽이 맞는다', same_lines('/tmp/quorum.txt', 'q'))])
b.nt('같은 호스트에 모인 짝 찾기',
     '이중화한 VM 이 같은 호스트에 있으면 그 호스트가 죽을 때 함께 죽습니다. `/srv/ha/placement.csv` 에 VM 이름, 역할, 호스트, 그 호스트가 있는 랙이 있습니다.\n\n역할마다 VM 이 두 대 이상입니다. `/tmp/together.txt` 에 문제가 있는 역할만 한 줄씩 쓰세요.\n\n- 그 역할의 VM **전부**가 호스트 하나에 있으면, 역할 이름 뒤에 `호스트` 라는 낱말\n- 호스트는 다르지만 **전부**가 랙 하나에 있으면, 역할 이름 뒤에 `랙` 이라는 낱말\n\n호스트나 랙의 이름은 적지 않습니다. 예를 들어 역할 `ntp` 가 앞의 경우라면 이렇게 씁니다.\n\n```\nntp 호스트\n```',
     '역할마다 서로 다른 호스트의 수와 서로 다른 랙의 수를 세면 됩니다. 호스트가 하나뿐이면 랙도 하나뿐이니 `호스트` 로만 적습니다. 세 대 중 두 대가 모인 것은 전부가 아니므로 이 문제에서는 뺍니다.',
     "cat /srv/ha/placement.csv\npython3 - <<'EOF' > /tmp/together.txt\nimport csv\nhosts, racks = {}, {}\nfor r in csv.DictReader(open('/srv/ha/placement.csv')):\n    hosts.setdefault(r['role'], set()).add(r['host'])\n    racks.setdefault(r['role'], set()).add(r['rack'])\nfor role in sorted(hosts):\n    if len(hosts[role]) == 1: print(role, '호스트')\n    elif len(racks[role]) == 1: print(role, '랙')\nEOF\ncat /tmp/together.txt\n\n"
     "# '떨어뜨려 두기' 규칙을 안티 어피니티라 한다. 처음 배치뿐 아니라 HA 로 다시 켜질 때와 점검으로 옮길 때도 지켜져야 한다\n# 규칙이 '반드시' 면 남은 호스트가 모자랄 때 VM 이 켜지지 않는다. '되도록' 으로 두면 켜지되 모일 수 있어 나중에 다시 나눠야 한다",
     setup(r'''
         fresh('/srv/ha', '/tmp/together.txt')
         H = {'kvm%02d' % i: 'rack%d' % ((i + 1) // 2) for i in range(1, 7)}; hs = list(H)
         roles = r.sample(['web', 'db', 'cache', 'mq', 'dns', 'auth', 'lb'], 6); rows = []; out = []
         by = {}
         for h, k in H.items(): by.setdefault(k, []).append(h)
         kinds = ['host', 'host', 'rack', 'ok', 'two', 'ok']; r.shuffle(kinds)
         for x, k in zip(roles, kinds):
             if k == 'host': p = [r.choice(hs)] * r.choice([2, 3]); out.append(x + ' 호스트')
             elif k == 'rack': p = list(by[r.choice(list(by))]); out.append(x + ' 랙')
             elif k == 'two': a = r.choice(hs); p = [a, a, r.choice([h for h in hs if H[h] != H[a]])]
             else: p = [r.choice(by[c]) for c in r.sample(sorted(by), 2)]
             rows += [(f'{x}{i:02d}', x, h, H[h]) for i, h in enumerate(p, 1)]
         r.shuffle(rows); put('/srv/ha/placement.csv', 'vm,role,host,rack\n' + ''.join(','.join(x) + '\n' for x in rows))
         ans('tog', out)
     '''),
     [chk('함께 죽는 역할과 까닭이 맞는다', same_lines('/tmp/together.txt', 'tog'))])
b.nt('한 대를 잃어도 버틸 수 있나',
     '`/srv/ha/hosts.csv` 에 호스트마다 VM 에 쓸 수 있는 메모리(`mem_gib`)와 이미 쓰는 메모리(`used_gib`)가 있습니다. 어떤 호스트가 죽으면 그 호스트의 VM(`used_gib` 만큼)이 **나머지 호스트들의 빈 메모리 합**에 들어가야 합니다.\n\n죽었을 때 VM 을 다 받아 줄 수 **없는** 호스트마다 `/tmp/nplus1.txt` 에 `호스트 모자라는GiB` 를 한 줄씩 쓰세요.',
     '호스트 h 가 죽을 때 남는 빈 메모리는 "전체 빈 메모리 - h 의 빈 메모리" 입니다. h 의 빈 메모리까지 세면 안 됩니다. 죽은 호스트의 빈자리는 쓸 수 없습니다.',
     "cat /srv/ha/hosts.csv\nawk -F, 'NR > 1 { h[$1] = $3; free[$1] = $2 - $3; all += $2 - $3 }\n  END { for (x in h) { gap = h[x] - (all - free[x]); if (gap > 0) print x, gap } }' /srv/ha/hosts.csv > /tmp/nplus1.txt\ncat /tmp/nplus1.txt\n\n"
     "# 한 대를 잃어도 버티는 것을 N+1 이라 한다. 가장 많이 쓰는 호스트가 죽는 경우가 기준이다\n# 합으로는 들어가도 큰 VM 하나가 어느 호스트에도 안 들어갈 수 있다. 실제로는 VM 크기까지 놓고 따진다\n# 모자라면 호스트를 늘리거나, 덜 중요한 VM 은 살리지 않기로 순서(재시작 우선순위)를 정해 둔다",
     setup(r'''
         fresh('/srv/ha', '/tmp/nplus1.txt')
         while True:
             n = r.randint(4, 5); R = [('kvm%02d' % (i + 1), m := r.choice([256, 384, 512]), int(m * r.uniform(.45, .92))) for i in range(n)]
             fr = sum(m - u for _, m, u in R); out = [f'{h} {u - (fr - (m - u))}' for h, m, u in R if u > fr - (m - u)]
             if 1 <= len(out) <= n - 2 and any(u > fr - (m - u) and u <= fr for _, m, u in R): break
         put('/srv/ha/hosts.csv', 'host,mem_gib,used_gib\n' + ''.join(f'{h},{m},{u}\n' for h, m, u in R)); ans('n1', out)
     '''),
     [chk('받아 줄 수 없는 호스트와 모자라는 양이 맞는다', same_lines('/tmp/nplus1.txt', 'n1'))])
b.choice('VM 안의 VM',
         '교육용 VM 안에서 수강생이 KVM 으로 또 VM 을 만들게 하려 합니다. 호스트에서 중첩 가상화를 켜지 않으면 수강생의 VM 안에서 무엇이 보이나요?',
         'KVM 은 CPU 의 가상화 기능(VT-x, AMD-V)이 있어야 합니다.',
         ['/dev/kvm 이 없어 QEMU 의 느린 에뮬레이션만 된다', '안쪽 VM 이 바깥 VM 과 똑같은 속도로 돈다', '안쪽 VM 을 만드는 순간 호스트가 다시 켜진다', '안쪽 VM 이 호스트에서 바깥 VM 옆에 만들어진다'], 0,
         '게스트의 CPU 에 `vmx`(Intel)나 `svm`(AMD) 플래그가 보여야 게스트 안의 KVM 이 돕니다. **중첩 가상화**(nested)는 이 기능을 게스트에도 보여 주는 설정입니다. 교육, 설치 시험, CI 에 편리합니다. 하지만 느려지고, 안쪽에 VM 이 도는 채로 라이브 마이그레이션하는 데 제약이 있어 운영 서비스에는 잘 쓰지 않습니다.')
b.nt('안에서 KVM 을 쓸 수 있는 VM',
     '호스트 두 대의 자료가 `/srv/nested/<호스트>/` 에 있습니다. `nested` 는 `/sys/module/kvm_intel/parameters/nested` 의 사본이고, `*.xml` 은 그 호스트에서 도는 VM 의 정의입니다. 둘 다 Intel CPU 입니다.\n\nVM **안에서** KVM 을 쓸 수 있는 VM 의 이름을 한 줄에 하나씩 `/tmp/nested.txt` 에 쓰세요. 조건은 둘 다 채워야 합니다.\n\n- 호스트의 `nested` 가 `Y` 또는 `1`\n- VM 의 CPU 에 `vmx` 가 보임. `mode=\'host-passthrough\'` 이거나, `mode=\'custom\'` 에 `<feature policy=\'require\' name=\'vmx\'/>` 가 있음. 단 `policy=\'disable\'` 로 끈 것은 안 보입니다',
     '`host-passthrough` 여도 그 안에 `<feature policy=\'disable\' name=\'vmx\'/>` 가 있으면 꺼진 것입니다. 호스트가 `N` 이면 그 호스트의 VM 은 모두 빠집니다. `grep -L` 은 패턴이 **없는** 파일 이름을 보여 줍니다.',
     "cd /srv/nested; grep . */nested; grep -H \"cpu mode\\|vmx\" */*.xml\nfor d in *; do\n  grep -qE '^(Y|1)$' $d/nested || continue\n  for f in $d/*.xml; do\n    grep -q \"policy='disable' name='vmx'\" $f && continue\n    grep -qE \"mode='host-passthrough'|policy='require' name='vmx'\" $f && basename $f .xml\n  done\ndone > /tmp/nested.txt\ncat /tmp/nested.txt\n\n"
     "# 켜려면 호스트의 /etc/modprobe.d/ 에 options kvm_intel nested=1 을 적고, VM 을 모두 끈 뒤 모듈을 다시 올린다. AMD 는 kvm_amd 다. 요즘 커널은 기본으로 켜져 있다\n# 게스트 안에서는 grep -c vmx /proc/cpuinfo 와 ls /dev/kvm 으로 확인한다",
     setup(r'''
         fresh('/srv/nested', '/tmp/nested.txt'); out = []
         kinds = ['pass', 'pass', 'passoff', 'custom', 'custom', 'customvmx', 'customvmx']
         names = r.sample(['lab', 'ci', 'web', 'db', 'train', 'build', 'demo', 'test', 'edu', 'dev', 'mail', 'wiki', 'git', 'cache', 'mon'], 14); hs = r.sample(['kvm11', 'kvm12', 'kvm13'], 2)
         for i, h in enumerate(hs):
             on = i == 0; put(f'/srv/nested/{h}/nested', (r.choice(['Y', '1']) if on else r.choice(['N', '0'])) + '\n')
             ks = kinds[:]; r.shuffle(ks)
             for n, k in zip(names[i * 7:], ks):
                 n += '01'
                 if k.startswith('pass'): c = "  <cpu mode='host-passthrough' check='none' migratable='on'" + (">\n    <feature policy='disable' name='vmx'/>\n  </cpu>\n" if k == 'passoff' else '/>\n')
                 else: c = "  <cpu mode='custom' match='exact' check='partial'>\n    <model fallback='forbid'>Cascadelake-Server-noTSX</model>\n    <feature policy='require' name='ssbd'/>\n" + ("    <feature policy='require' name='vmx'/>\n" if k == 'customvmx' else '') + "  </cpu>\n"
                 put(f'/srv/nested/{h}/{n}.xml', f"<domain type='kvm'>\n  <name>{n}</name>\n  <memory unit='GiB'>{r.choice([2, 4, 8])}</memory>\n  <vcpu placement='static'>{r.choice([2, 4])}</vcpu>\n  <os>\n    <type arch='x86_64' machine='pc-q35-6.2'>hvm</type>\n  </os>\n{c}  <devices>\n    <emulator>/usr/bin/qemu-system-x86_64</emulator>\n  </devices>\n</domain>\n")
                 if on and k in ('pass', 'customvmx'): out.append(n)
         ans('nest', out)
     '''),
     [chk('안에서 KVM 을 쓸 수 있는 VM 만 적었다', same_lines('/tmp/nested.txt', 'nest'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    4: EX + '''cat /srv/ha/splits.txt

# 한쪽 표 × 2 가 전체 표보다 커야 과반이다. 전체가 5표면 3표, 4표도 3표가 필요하다
cat > /tmp/quorum.txt <<'EOF'
rack-a 없음
branch 없음
lab 왼쪽
rack-b 오른쪽
dc1-dc2 없음
seoul-busan 오른쪽
edge 없음
EOF

# 과반은 동시에 두 쪽이 가질 수 없다. 그래서 스플릿 브레인이 생기지 않는다
# 호스트가 짝수면 반반으로 갈려 둘 다 멈출 수 있다. 두 대짜리 클러스터에 심판 한 표를 더하는 까닭이다
# 심판은 VM 을 돌리지 않는 작은 서버나 공유 디스크의 작은 영역이면 되고, 두 호스트와 다른 장소에 둔다''',
    5: EX + '''# 역할끼리 모아 본다. 같은 역할의 host 칸, rack 칸이 모두 같은지 본다
sort -t, -k2,2 -k3,3 /srv/ha/placement.csv

cat > /tmp/together.txt <<'EOF'
dns 호스트
lb 호스트
web 랙
EOF

# '떨어뜨려 두기' 규칙을 안티 어피니티라 한다. 처음 배치뿐 아니라 HA 로 다시 켜질 때와 점검으로 옮길 때도 지켜져야 한다
# 규칙이 '반드시' 면 남은 호스트가 모자랄 때 VM 이 켜지지 않는다. '되도록' 으로 두면 켜지되 모일 수 있어 나중에 다시 나눠야 한다''',
    6: EX + '''cat /srv/ha/hosts.csv

# 호스트마다 빈 메모리(mem - used)를 구한다. 모두 더하면 368 이다
awk -F, 'NR > 1 {print $1, $2 - $3; s += $2 - $3} END {print "합", s}' /srv/ha/hosts.csv

# 죽은 호스트가 쓰던 양에서 나머지 호스트의 빈 메모리(합 - 자기 빈 메모리)를 뺀다
echo kvm01 $((352 - (368 - 32)))
echo kvm02 $((209 - (368 - 47)))
echo kvm03 $((208 - (368 - 176)))
echo kvm04 $((143 - (368 - 113)))

# 0 보다 크면 그만큼 모자란다
cat > /tmp/nplus1.txt <<'EOF'
kvm03 16
kvm01 16
EOF

# 한 대를 잃어도 버티는 것을 N+1 이라 한다. 가장 많이 쓰는 호스트가 죽는 경우가 기준이다
# 합으로는 들어가도 큰 VM 하나가 어느 호스트에도 안 들어갈 수 있다. 실제로는 VM 크기까지 놓고 따진다
# 모자라면 호스트를 늘리거나, 덜 중요한 VM 은 살리지 않기로 순서(재시작 우선순위)를 정해 둔다''',
    8: EX + '''cd /srv/nested

# Y 나 1 인 호스트는 kvm11 하나다
grep . */nested

# 그 호스트에서 host-passthrough 이거나 vmx 를 require 한 VM 을 적는다. vmx 를 disable 한 것은 뺀다
grep -e 'cpu mode' -e vmx kvm11/*.xml

cat > /tmp/nested.txt <<'EOF'
build01
ci01
demo01
git01
EOF

# 켜려면 호스트의 /etc/modprobe.d/ 에 options kvm_intel nested=1 을 적고, VM 을 모두 끈 뒤 모듈을 다시 올린다. AMD 는 kvm_amd 다. 요즘 커널은 기본으로 켜져 있다
# 게스트 안에서는 grep -c vmx /proc/cpuinfo 와 ls /dev/kvm 으로 확인한다''',
})

if __name__ == '__main__':
    preview(b)
