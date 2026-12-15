import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1190: 알고리즘 단원 130(복잡도 감각) 실전 심화 — 1174(display 28, 심화) 뒤(display 29). 코드 편집기 실습만 3개(퀴즈 없음), 심화.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가, 4묶음 1190~1199). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 글 형식 docs/specs/spec_code_editor_quests.md,
#   심화 표시 docs/specs/spec_advanced_sets.md.
# 샌드박스 linux(python3 3.10). 학습자는 빈 뼈대에서 처음부터 쓰고, 채점은 algo_lab.Lab 이 숨은 입력·큰 입력(3초)으로 돌린다.
# 실전 심화: 규칙이 3~4개(범위 자르기·잘못된 줄 무시·동점 / 소속 이동·0 아래 금지·한도 해제 / 다시 나온 이름·존 안에서만 같은 랙) 얽힌 실무 입력에서,
#   "같은 일을 되풀이하지 않는" 복잡도 감각이 중심이다.
# 겹침: 1150(복잡도 읽기 퀴즈·cProfile), 1151(중복 제거·대조·세기·대기열·백분위 고치기), 1170(두 번 나온 ID·정렬된 명단 병합·1차원 구간 합 질의·한 대 뺀 합),
#   1174(메모리·상각 퀴즈, 캐시 재귀·경로 앞부분 이진 탐색·2차원 누적 합), 1182(로그 유형 세기·와일드카드 규칙 열쇠·정렬 한 번으로 두 질문·길이 앞붙임 읽기)와 다른 기법:
#   - mem_ranges: 구간에 더하기를 끝점 두 곳에만 적는 차분 배열(1170 range_traffic 은 누적 합으로 구간 합을 "묻는" 쪽, 여기는 구간에 "더하는" 쪽).
#     1173 quorum_lost·1165 min_rooms 의 시각 사건 정렬과 달리 서버 번호 배열 위에서 자르기·무시 규칙과 넘는 구간 최장·최댓값까지 한 번에 훑는다.
#   - team_quota: 점검할 때마다 팀 전체를 다시 세지 않고, 값이 바뀐 팀의 몫만 빼고 더해 "넘은 팀 수·넘은 양" 을 늘 맞춰 둔다(증분 갱신).
#     1187 tx_log 의 값별 개수 유지와 기법은 닮았지만 여기는 소속 이동·한도 변경·해제가 넘음 판정을 바꾸는 것이 핵심이다.
#   - fault_pairs: 쌍을 하나씩 만들지 않고 묶음 크기 c 로 c(c-1)/2 를 더하고 포함·배제로 "둘 중 하나라도 같은" 쌍과 존이 다른 쌍(전체에서 빼기)을 센다.
#     1182 cron_gaps 의 같은 시각 쌍 세기는 부수 규칙이었고, 여기는 묶음 열쇠를 (존, 랙)·(존, 전원)·(존, 랙, 전원) 로 고르는 것이 핵심이다.
# 큰 입력 실측(2026-12-15, etude-linux·docker --cpus=1·python 3.10, 한도 3초, 느린 풀이는 timeout 30)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 0.39초, 요청마다 구간 슬라이스를 새로 만들어 더하는 풀이는 timeout 30(서버 30만·요청 20만, 답 over 89990·longest 234810 276240)
MEM = Lab('mem_ranges', r'''
import random
def solve(inp):
    ls = inp.split('\n')
    head = ls[0].split()
    if len(head) != 3: return ''
    n, base, lim = map(int, head)
    d = [0] * (n + 2)
    for x in ls[1:]:
        f = x.split()
        if len(f) != 3: continue
        l, r, v = map(int, f)
        if l > r: continue
        l, r = max(l, 1), min(r, n)
        if l > r: continue
        d[l] += v; d[r + 1] -= v
    cur, over, run, best, peak, pi = base, 0, 0, (0, 0, 0), None, 0
    for i in range(1, n + 1):
        cur += d[i]
        if cur > lim:
            over += 1; run += 1
            if run > best[0]: best = (run, i - run + 1, i)
        else:
            run = 0
        if peak is None or cur > peak: peak, pi = cur, i
    return f'over {over}\nlongest ' + (f'{best[1]} {best[2]}' if best[0] else 'none') + f'\npeak {peak} {pi}'
def gen(r, n, m, base, spread, q=0.7):
    rows = []
    for _ in range(m):
        l = r.randint(-n // 20, n)
        ln = r.randint(0, n // 3)
        rr = l + ln if r.random() > 0.02 else l - r.randint(1, 50)
        rows.append((l, rr, r.randint(-spread, spread)))
    d = [0] * (n + 2)
    for l, rr, v in rows:
        if l > rr: continue
        a, b2 = max(l, 1), min(rr, n)
        if a <= b2: d[a] += v; d[b2 + 1] -= v
    vals, cur = [], base
    for i in range(1, n + 1):
        cur += d[i]; vals.append(cur)
    lim = sorted(vals)[int(n * q)]
    return f'{n} {base} {lim}\n' + ''.join(f'{l} {rr} {v}\n' for l, rr, v in rows)
def cases():
    r = random.Random(11901)
    cs = ['', '1 100 100\n', '1 100 99\n', '3 500 400\n', '5 100 150\n1 5 50\n', '5 100 150\n1 5 51\n',
          '4 10 10\n0 0 99\n5 9 99\n3 2 99\n2 3 1\n',
          '6 0 0\n1 2 1\n4 5 1\n', '6 0 0\n1 1 1\n3 4 1\n6 6 5\n', '5 0 -1\n2 4 -3\n',
          '8 100 120\n1 8 30\n3 3 -30\n6 6 -30\n\n2 2 5\n', '3 7 5\n-5 100 0\n']
    cs += [gen(r, 30, 20, 1000, 300), gen(r, 200, 50, 0, 40, 0.5), gen(r, 3000, 2000, 5000, 100)]
    return cs
def big():
    return gen(random.Random(11902), 300000, 200000, 4096, 60)
''', '10 1000 1500\n2 5 300\n4 8 400\n9 12 600\n7 3 100\n0 2 250\n6 6 -200\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.41~0.45초, 팀 합계는 그때그때 고치되 check 마다 한도 있는 팀을 다 훑는 풀이는 timeout 30(명령 약 20만·팀 2만·check 약 2만, 마지막 답 over 2735)
QUOTA = Lab('team_quota', r'''
import random
def solve(inp):
    use, team, tsum, quota = {}, {}, {}, {}
    st = [0, 0]
    def excess(t):
        q, s = quota.get(t, 0), tsum.get(t, 0)
        return s - q if q and s > q else 0
    def change(t, ds=0, q=None):
        e = excess(t)
        if e: st[0] -= 1; st[1] -= e
        tsum[t] = tsum.get(t, 0) + ds
        if q is not None: quota[t] = q
        e = excess(t)
        if e: st[0] += 1; st[1] += e
    out = []
    for x in inp.split('\n'):
        f = x.split()
        if not f: continue
        c = f[0]
        if c == 'use' and len(f) == 3:
            u, b = f[1], int(f[2])
            use[u] = use.get(u, 0) + b
            if u in team: change(team[u], b)
        elif c == 'free' and len(f) == 3:
            u = f[1]
            old = use.get(u, 0); new = max(0, old - int(f[2])); use[u] = new
            if u in team: change(team[u], new - old)
        elif c == 'join' and len(f) == 3:
            u, t = f[1], f[2]
            if team.get(u) == t: continue
            b = use.get(u, 0)
            if u in team: change(team[u], -b)
            team[u] = t
            change(t, b)
        elif c == 'quota' and len(f) == 3:
            change(f[1], q=int(f[2]))
        elif c == 'check':
            out.append(f'over {st[0]} {st[1]}')
    return '\n'.join(out)
def gen(r, ops, nu, nt, pc=0.1):
    users = [f'u{r.getrandbits(32):08x}' for _ in range(nu)]
    teams = [f'team-{i:05d}' for i in range(nt)]
    out = []
    for t in teams:
        if r.random() < 0.8: out.append(f'quota {t} {r.randint(5, 40) * 100}')
    for u in users:
        if r.random() < 0.9: out.append(f'join {u} {r.choice(teams)}')
    for _ in range(ops):
        p = r.random()
        if p < 0.42: out.append(f'use {r.choice(users)} {r.randint(1, 900)}')
        elif p < 0.62: out.append(f'free {r.choice(users)} {r.randint(1, 1500)}')
        elif p < 0.75: out.append(f'join {r.choice(users)} {r.choice(teams)}')
        elif p < 1 - pc: out.append(f'quota {r.choice(teams)} {r.choice([0, r.randint(5, 40) * 100])}')
        else: out.append('check')
    out.append('check')
    return '\n'.join(out) + '\n'
def cases():
    r = random.Random(11903)
    cs = ['', 'check\n', 'use kim 500\ncheck\nquota web 100\ncheck\njoin kim web\ncheck\n',
          'quota web 100\njoin kim web\nuse kim 100\ncheck\nuse kim 1\ncheck\n',
          'quota web 100\njoin kim web\nuse kim 300\nfree kim 1000\ncheck\nuse kim 150\ncheck\n',
          'quota a 50\nquota b 50\njoin kim a\nuse kim 80\ncheck\njoin kim b\ncheck\njoin kim b\ncheck\nquota b 0\ncheck\nquota b 70\ncheck\n',
          'quota a 10\njoin x a\njoin y a\nuse x 6\nuse y 6\ncheck\nfree y 1\nfree y 1\ncheck\njoin y c\ncheck\n',
          '\nquota a 5\n\njoin p a\nuse p 9\n\ncheck\n']
    cs += [gen(r, 60, 6, 3, 0.2), gen(r, 400, 30, 8), gen(r, 5000, 500, 120)]
    return cs
def big():
    return gen(random.Random(11904), 160000, 40000, 20000, 0.125)
''', 'quota web 100\njoin kim web\nuse kim 80\nuse lee 50\ncheck\njoin lee web\ncheck\nquota db 30\njoin park db\nuse park 40\nfree kim 50\ncheck\n'
     'use kim 100\ncheck\nquota web 0\ncheck\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.42초, (존, 전원) 묶음 안에서만 쌍을 만들어 비교하는 풀이는 timeout 30(서버 약 19만·존 3·전원 4)
FAULT = Lab('fault_pairs', r'''
import random
from collections import Counter
def solve(inp):
    srv = {}
    for x in inp.split('\n'):
        f = x.split()
        if len(f) == 4: srv[f[0]] = (f[1], f[2], f[3])
    def pairs(key):
        return sum(c * (c - 1) // 2 for c in Counter(map(key, srv.values())).values())
    n = len(srv)
    rack = pairs(lambda v: (v[0], v[1]))
    power = pairs(lambda v: (v[0], v[2]))
    both = pairs(lambda v: v)
    zone = pairs(lambda v: v[0])
    return f'rack {rack}\npower {power}\neither {rack + power - both}\ncross-zone {n * (n - 1) // 2 - zone}'
def gen(r, n, zones, racks, feeds, re_=0.05):
    names = [f'{r.choice(["web", "api", "db", "cache", "mq", "batch"])}-{i:06d}' for i in range(n)]
    out = []
    for i in range(n):
        nm = names[i] if r.random() > re_ or i == 0 else names[r.randrange(i)]
        z = r.randrange(zones)
        out.append(f'{nm} zone-{"abcdefgh"[z]} r{r.randint(1, racks)} p{r.randint(1, feeds)}\n')
    return ''.join(out)
def cases():
    r = random.Random(11905)
    cs = ['', 'a z r p\n', 'a z r p\nb z r p\n', 'a z r p\nb y r p\n', 'a z r1 p1\nb z r2 p2\n', 'a z r1 p1\na y r1 p1\nb y r1 p2\n',
          'a z r1 p1\nb z r1 p2\nc z r2 p1\nd z r2 p2\n', 'a z r p\nb z r p\nc z r p\nd z r p\n',
          'a z r p\nbroken line\nb z r p extra\n\nc z r q\n', 'x z r p\ny z r p\nx y r p\ny y r p\n']
    cs += [gen(r, 30, 2, 3, 2, 0.2), gen(r, 300, 3, 10, 3), gen(r, 4000, 4, 60, 4)]
    return cs
def big():
    return gen(random.Random(11906), 200000, 3, 400, 4)
''', 'web1 a r1 p1\nweb2 a r1 p2\ndb1 a r2 p1\ndb2 b r1 p1\ncache1 b r2 p1\nweb2 a r2 p2\nmq1 a r1 p1\n', big_limit=3)

b = SetBuilder(1190, '복잡도 감각 실전 심화: 구간 변경을 한 번에 적용, 바뀐 팀만 고치는 한도 집계, 묶음 크기로 쌍 세기',
               '편집기에 파이썬 코드를 써서, 규칙이 여럿 얽힌 실무 입력에서도 같은 일을 되풀이하지 않는 프로그램을 씁니다. 서버 번호 구간에 더하고 빼는 메모리 예약 변경 수십만 개를 끝점에만 적어 한 번에 적용하고, '
               '사용량·소속·한도가 계속 바뀌는 중에 점검할 때마다 한도를 넘은 팀 수와 넘은 양을 바로 내고, 랙·전원을 함께 쓰는 서버 쌍을 하나씩 만들지 않고 셉니다. 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 130, 29, '🧮',
               [{"title": "Python 위키: TimeComplexity", "url": "https://wiki.python.org/moin/TimeComplexity"},
                {"title": "Python 문서: collections.Counter", "url": "https://docs.python.org/3/library/collections.html#collections.Counter"}], 1190)
b.use_case = '변경 수십만 건·서버 수십만 대 규모의 집계를 반복 안의 반복 없이 짜서, 점검 스크립트가 데이터가 커져도 몇 초 안에 끝나게 할 수 있어요.'
b.advanced = True


def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


lab(MEM, '구간 변경을 모두 적용한 뒤의 메모리 예약',
    '`mem_ranges.py` 의 입력 첫 줄은 `N 기본값 한도` 입니다. 서버는 1번부터 N번까지 있고 처음 메모리 예약은 모두 기본값(MB)입니다. 다음 줄부터 변경 요청 `l r 증감` 이 오며, l번부터 r번까지 모든 서버의 예약에 증감(음수면 빼기)을 더합니다.\n\n'
    '- 구간의 일부가 1~N 밖이면 안쪽 서버에만 적용합니다. 전부 밖이면 무시합니다.\n'
    '- `l > r` 인 줄은 잘못된 요청이라 무시합니다. 빈 줄도 무시합니다.\n\n'
    '모든 요청을 적용한 뒤 세 줄을 출력하세요.\n\n'
    '- `over 개수`: 예약이 한도를 **넘는**(같으면 아님) 서버 수\n'
    '- `longest a b`: 한도를 넘는 서버가 번호로 연속해 가장 길게 이어진 구간. 길이가 같으면 앞쪽 구간, 없으면 `longest none`\n'
    '- `peak 값 번호`: 가장 큰 예약 값과 그 값을 가진 가장 작은 서버 번호\n\n'
    '입력이 비어 있으면 아무것도 출력하지 않습니다.\n\n'
    '예시 입력의 답은 `over 5`, `longest 4 5`, `peak 1700 4` 입니다(9~12 는 9~10 만, 0~2 는 1~2 만 적용되고 `7 3` 은 무시. 넘는 서버는 2, 4, 5, 9, 10 이고 길이 2 인 4~5 와 9~10 중 앞쪽).',
    '요청마다 l~r 을 하나씩 더하면 요청 20만 개 × 구간 길이 수만 칸입니다. 바뀌는 곳은 "l 부터 증감이 시작되고 r+1 부터 끝난다" 는 두 지점뿐이니, 그 두 칸에만 `+증감`, `-증감` 을 적어 두고 '
    '마지막에 1번부터 한 번 누적하면 각 서버 값이 나옵니다. 그 한 번의 훑기에서 넘는 서버 수·지금 이어진 길이·최댓값을 함께 셉니다. 자르기는 적기 전에 하세요.',
    "cat > /root/algo/mem_ranges.py <<'EOF'\nimport sys\n\nlines = sys.stdin.read().split('\\n')\nhead = lines[0].split()\nif len(head) == 3:\n    n, base, lim = map(int, head)\n    diff = [0] * (n + 2)\n"
    "    for line in lines[1:]:\n        f = line.split()\n        if len(f) != 3:\n            continue\n        l, r, v = map(int, f)\n        l, r = max(l, 1), min(r, n)\n        if l <= r:\n            diff[l] += v\n            diff[r + 1] -= v\n"
    "    cur, over, run = base, 0, 0\n    best_len, best_a, best_b = 0, 0, 0\n    peak, peak_i = None, 0\n    for i in range(1, n + 1):\n        cur += diff[i]\n        if cur > lim:\n            over += 1\n            run += 1\n"
    "            if run > best_len:\n                best_len, best_a, best_b = run, i - run + 1, i\n        else:\n            run = 0\n        if peak is None or cur > peak:\n            peak, peak_i = cur, i\n"
    "    print('over', over)\n    print('longest', f'{best_a} {best_b}' if best_len else 'none')\n    print('peak', peak, peak_i)\nEOF\n"
    "python3 /root/algo/mem_ranges.py < /root/algo/mem_ranges_example.txt\n\n"
    "# 차분 배열: 구간 더하기 하나가 O(1), 마지막 누적 한 번이 O(N). 전체 O(N + 요청 수)\n"
    "# 자른 뒤 l > r 이면 '원래 거꾸로였던 줄' 과 '전부 밖인 줄' 이 함께 걸러진다. 최장 구간은 '더 길 때만' 바꿔서 동점이면 앞쪽이 남는다")

lab(QUOTA, '사용량이 바뀌는 중에 한도를 넘은 팀',
    '`team_quota.py` 의 입력은 저장소 사용량 기록입니다. 줄마다 명령 하나이고, 빈 줄은 무시합니다.\n\n'
    '- `use 사용자 바이트`: 사용자의 사용량이 그만큼 늘어납니다.\n'
    '- `free 사용자 바이트`: 사용량이 그만큼 줄어듭니다. 0 아래로는 내려가지 않습니다.\n'
    '- `join 사용자 팀`: 사용자가 그 팀 소속이 됩니다. 지금까지의 사용량 전체가 이전 팀(있으면)에서 빠지고 새 팀에 더해집니다. 소속이 없는 사용자의 사용량은 어느 팀에도 들어가지 않습니다.\n'
    '- `quota 팀 바이트`: 팀의 한도를 정하거나 바꿉니다. `0` 이면 한도를 없앱니다(한도가 없는 팀은 넘을 수 없음).\n'
    '- `check`: 팀 사용량(소속 사용자 합)이 한도를 **넘는**(같으면 아님) 팀 수와, 그 팀들이 넘은 양의 합을 `over 팀수 넘은합` 으로 출력합니다.\n\n'
    '예시 입력의 답은 `over 0 0`, `over 1 30`, `over 1 10`, `over 2 90`, `over 1 10` 입니다(lee 의 50 은 web 에 들어간 뒤부터 셈. 넷째 점검은 web 180 이 한도 100 을 80, db 40 이 한도 30 을 10 넘음. 마지막엔 web 한도가 없어짐).',
    '점검마다 모든 팀을 다시 훑으면 팀 2만 개 × 점검 2만 번입니다. 명령 하나가 바꾸는 팀은 많아야 둘이니, "넘은 팀 수" 와 "넘은 합" 을 변수로 들고 있다가 '
    '팀 사용량이나 한도를 바꾸기 **전에** 그 팀의 몫(넘었으면 1 과 넘은 양)을 빼고, 바꾼 **뒤에** 다시 더하세요. `free` 는 실제로 줄어든 양만 팀에서 빼야 합니다.',
    "cat > /root/algo/team_quota.py <<'EOF'\nimport sys\n\nusage, team_of, total, limit = {}, {}, {}, {}\nover_cnt = over_sum = 0\n\n"
    "def over_by(t):\n    q, s = limit.get(t, 0), total.get(t, 0)\n    return s - q if q and s > q else 0\n\n"
    "def update(t, delta=0, new_limit=None):\n    global over_cnt, over_sum\n    e = over_by(t)\n    if e:\n        over_cnt -= 1\n        over_sum -= e\n    total[t] = total.get(t, 0) + delta\n"
    "    if new_limit is not None:\n        limit[t] = new_limit\n    e = over_by(t)\n    if e:\n        over_cnt += 1\n        over_sum += e\n\n"
    "out = []\nfor line in sys.stdin:\n    f = line.split()\n    if not f:\n        continue\n    cmd = f[0]\n    if cmd == 'use':\n        u, n = f[1], int(f[2])\n        usage[u] = usage.get(u, 0) + n\n        if u in team_of:\n            update(team_of[u], n)\n"
    "    elif cmd == 'free':\n        u = f[1]\n        old = usage.get(u, 0)\n        usage[u] = max(0, old - int(f[2]))\n        if u in team_of:\n            update(team_of[u], usage[u] - old)\n"
    "    elif cmd == 'join':\n        u, t = f[1], f[2]\n        if team_of.get(u) != t:\n            n = usage.get(u, 0)\n            if u in team_of:\n                update(team_of[u], -n)\n            team_of[u] = t\n            update(t, n)\n"
    "    elif cmd == 'quota':\n        update(f[1], new_limit=int(f[2]))\n    elif cmd == 'check':\n        out.append(f'over {over_cnt} {over_sum}')\nprint('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/team_quota.py < /root/algo/team_quota_example.txt\n\n"
    "# 명령마다 바뀌는 팀이 많아야 둘이라 O(1), 점검도 O(1). 전체 O(명령 수)\n"
    "# '바꾸기 전에 빼고, 바꾼 뒤 더하기' 가 증분 갱신의 기본 꼴이다. 같은 팀으로 다시 join 하면 아무것도 바뀌지 않는다")

lab(FAULT, '장애 영역을 함께 쓰는 서버 쌍',
    '`fault_pairs.py` 의 입력은 줄마다 `서버이름 존 랙 전원` 인 장비 목록입니다. 두 대를 동시에 끄는 실험을 앞두고, 같은 장애 영역을 함께 쓰는 서버 쌍(순서 없는 두 대)을 세려고 합니다.\n\n'
    '- 같은 서버 이름이 다시 나오면 뒤의 줄이 자리를 바꾼 것입니다(앞 줄은 없던 것으로). 칸이 넷이 아닌 줄은 무시합니다.\n'
    '- 랙과 전원 이름은 **존 안에서만** 뜻이 있습니다. 존이 다르면 랙 이름이 같아도 다른 랙입니다.\n\n'
    '네 줄을 출력하세요.\n\n'
    '- `rack 수`: 같은 랙(같은 존)인 쌍\n'
    '- `power 수`: 같은 전원(같은 존)인 쌍\n'
    '- `either 수`: 랙이나 전원 중 하나라도 같은 쌍(둘 다 같아도 한 번)\n'
    '- `cross-zone 수`: 존이 다른 쌍\n\n'
    '예시 입력의 답은 `rack 2`, `power 4`, `either 5`, `cross-zone 8` 입니다(web2 는 a r2 p2 로 옮김. a 의 r1 은 web1·mq1, r2 는 web2·db1. a 의 p1 은 web1·db1·mq1 로 3쌍, b 의 p1 은 1쌍. 랙과 전원이 둘 다 같은 쌍은 web1·mq1 하나라 2 + 4 - 1. 서버 6대의 15쌍 중 같은 존이 6 + 1 쌍).',
    '두 대씩 다 비교하면 20만 대에서 200억 쌍입니다. 같은 묶음에 c 대가 있으면 그 안의 쌍은 c(c-1)/2 개이니, (존, 랙)·(존, 전원)·(존, 랙, 전원)·존을 열쇠로 대수만 세면 됩니다. '
    '"하나라도 같은" 쌍은 랙 쌍 + 전원 쌍 - 둘 다 같은 쌍, 존이 다른 쌍은 전체 쌍에서 같은 존 쌍을 뺍니다. 이름이 다시 나오는 규칙 때문에 사전에 먼저 모아 두고 세세요.',
    "cat > /root/algo/fault_pairs.py <<'EOF'\nimport sys\nfrom collections import Counter\n\nservers = {}\nfor line in sys.stdin:\n    f = line.split()\n    if len(f) == 4:\n        servers[f[0]] = (f[1], f[2], f[3])\n\n"
    "def same_pairs(key):\n    cnt = Counter(key(v) for v in servers.values())\n    return sum(c * (c - 1) // 2 for c in cnt.values())\n\n"
    "n = len(servers)\nrack = same_pairs(lambda v: (v[0], v[1]))\npower = same_pairs(lambda v: (v[0], v[2]))\nboth = same_pairs(lambda v: v)\nzone = same_pairs(lambda v: v[0])\n"
    "print('rack', rack)\nprint('power', power)\nprint('either', rack + power - both)\nprint('cross-zone', n * (n - 1) // 2 - zone)\nEOF\n"
    "python3 /root/algo/fault_pairs.py < /root/algo/fault_pairs_example.txt\n\n"
    "# 묶음 세기 O(N). 쌍을 만들어 비교하면 O(N²), 묶음 안에서만 만들어도 큰 묶음(전원 하나에 수만 대)에서 느리다\n"
    "# 랙 열쇠에 존을 빼면 다른 존의 같은 이름 랙이 한 묶음이 된다. '하나라도' 는 포함·배제(A + B - A∩B), '다른 존' 은 여집합(전체 - 같은 존)")

if __name__ == '__main__':
    preview(b)
