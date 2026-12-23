import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1190: 알고리즘 단원 130(복잡도 감각) 실전 심화 — 1174(display 28, 심화) 뒤(display 29). 코드 편집기 실습만 3개(퀴즈 없음), 심화.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가, 4묶음 1190~1199). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 글 형식 docs/specs/spec_code_editor_quests.md,
#   심화 표시 docs/specs/spec_advanced_sets.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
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


b = SetBuilder(1190, '복잡도 감각 실전 심화: 구간 변경을 한 번에 적용, 바뀐 팀만 고치는 한도 집계, 묶음 크기로 쌍 세기',
               '파이썬 solution 함수를 써서, 규칙이 여럿 얽힌 실무 입력에서도 같은 일을 되풀이하지 않는 함수를 씁니다. 서버 번호 구간에 더하고 빼는 메모리 예약 변경 수십만 개를 끝점에만 적어 한 번에 적용하고, '
               '사용량·소속·한도가 계속 바뀌는 중에 점검할 때마다 한도를 넘은 팀 수와 넘은 양을 바로 내고, 랙·전원을 함께 쓰는 서버 쌍을 하나씩 만들지 않고 셉니다.',
               'linux', '알고리즘', 130, 29, '🧮',
               [{"title": "Python 위키: TimeComplexity", "url": "https://wiki.python.org/moin/TimeComplexity"},
                {"title": "Python 문서: collections.Counter", "url": "https://docs.python.org/3/library/collections.html#collections.Counter"}], 1190)
b.use_case = '변경 수십만 건·서버 수십만 대 규모의 집계를 반복 안의 반복 없이 짜서, 점검 스크립트가 데이터가 커져도 몇 초 안에 끝나게 할 수 있어요.'
b.advanced = True


fn(b, 'mem_ranges', '구간 변경을 모두 적용한 뒤의 메모리 예약', 'n, base, limit, changes',
    r'''
1번부터 `n` 번까지 서버의 메모리 예약이 모두 `base` MB 입니다. `changes` 의 `[l, r, v]` 는 **l번부터 r번까지 모든 서버**의 예약에 v 를 더하라는 요청입니다(v 가 음수면 줄임).

모든 요청을 적용한 뒤 `[예약이 limit 를 넘는 서버 수, 가장 큰 예약 값, 그 값을 가진 서버 번호]` 를 반환하세요. 가장 큰 서버가 여럿이면 번호가 가장 작은 것입니다.
''', r'''
1 ≤ `n` ≤ 300,000
0 ≤ `changes` 의 길이 ≤ 200,000
1 ≤ l ≤ r ≤ `n`
''',
    [(10, 1000, 1500, [[2, 5, 300], [4, 8, 400], [9, 10, 600], [1, 2, 250], [6, 6, -200]]),
     (3, 500, 500, [])],
    ['적용한 뒤 서버 1~10번의 예약은 1250, 1550, 1300, 1700, 1700, 1200, 1400, 1400, 1600, 1600 입니다.\n\n- 1500 을 넘는 서버는 2, 4, 5, 9, 10번으로 5대\n- 가장 큰 값은 1700 이고 4번과 5번 중 앞은 4번',
     '모두 500 이라 넘는 서버는 0대, 가장 큰 값은 500, 번호는 1 입니다.'],
    '요청마다 l~r 을 하나씩 더하면 20만 × 수만 번입니다. 바뀌는 곳은 "l 부터 시작되고 r+1 부터 끝난다"는 두 지점뿐이니, 그 두 칸에만 `+v`, `-v` 를 적어 두고 마지막에 1번부터 한 번 누적하면 각 서버의 값이 나옵니다.',
    r'''
def solution(n, base, limit, changes):
    diff = [0] * (n + 2)                # 이 번호부터 값이 얼마나 바뀌는가
    for l, r, v in changes:
        diff[l] += v
        diff[r + 1] -= v
    now, over = base, 0
    top, who = None, 0
    for i in range(1, n + 1):
        now += diff[i]                  # i번 서버의 예약
        if now > limit:
            over += 1
        if top is None or now > top:
            top, who = now, i
    return [over, top, who]
''', r'''
차분 배열: 구간 더하기 하나가 O(1), 마지막 누적 한 번이 O(N). 전체 O(N + 요청 수)
끝점 표에서 빼는 자리는 r 이 아니라 r + 1 이다. r 번 서버까지는 더한 값이 남아 있어야 한다
''',
    gen=r'''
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
''',
    read='(*I(t[:3]), [[max(l, 1), min(r, int(t[0])), v] for l, r, v in (I(x.split()) for x in L[1:] if len(x.split()) == 3) if l <= r and max(l, 1) <= min(r, int(t[0]))]) if len(t) > 2 else None', show='f"over {r[0]}\\npeak {r[1]} {r[2]}"',
    brute=r'''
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
_s = solve
def solve(x): return '\n'.join(y for y in _s(x).split('\n') if not y.startswith('longest'))
''')

fn(b, 'team_quota', '사용량이 바뀌는 중에 한도를 넘은 팀', 'commands',
    r'''
팀별 저장소 사용량을 지켜봅니다. `commands` 의 명령을 차례로 처리하세요.

- `["use", 사용자, n]`: 사용자의 사용량이 n 늘어납니다.
- `["free", 사용자, n]`: n 줄어듭니다. 0 아래로는 내려가지 않습니다.
- `["join", 사용자, 팀]`: 사용자가 그 팀으로 옮깁니다. 지금까지의 사용량도 함께 옮겨집니다. 팀이 없는 사용자의 사용량은 어느 팀에도 들어가지 않습니다.
- `["quota", 팀, n]`: 팀의 한도를 n 으로 정합니다. `0` 이면 한도를 없앱니다.
- `["check"]`: 사용량이 한도를 **넘는** 팀을 찾아 `[그런 팀의 수, 넘은 양의 합]` 을 답합니다.

`check` 의 답을 차례로 담아 반환하세요.
''', r'''
1 ≤ `commands` 의 길이 ≤ 160,000
''',
    [([['quota', 'web', 100], ['join', 'kim', 'web'], ['use', 'kim', 80], ['use', 'lee', 50], ['check'], ['join', 'lee', 'web'], ['check'], ['free', 'kim', 50], ['check'], ['quota', 'web', 60], ['check']],),
     ([['use', 'a', 9], ['join', 'a', 't'], ['check']],)],
    ['- 첫 점검: lee 는 아직 팀이 없어 web 은 80 → 넘지 않아 0, 0\n- lee 가 50 을 들고 들어와 130 → 1팀이 30 넘음\n- kim 이 50 을 지워 80 → 0, 0\n- 한도가 60 으로 줄어 80 은 20 넘음 → 1, 20',
     '팀 t 에는 한도가 없어 넘을 수 없습니다. 0, 0 입니다.'],
    '점검마다 모든 팀을 다시 훑으면 팀 2만 개 × 점검 2만 번입니다. 명령 하나가 바꾸는 팀은 많아야 둘이니, "넘은 팀 수" 와 "넘은 합" 을 변수로 들고 있다가 팀 사용량이나 한도를 바꾸기 **전에** 그 팀의 몫(넘었으면 1 과 넘은 양)을 빼고, 바꾼 **뒤에** 다시 더하세요. `free` 는 실제로 줄어든 양만 팀에서 빼야 합니다.',
    r'''
def solution(commands):
    usage, team_of = {}, {}             # 사용자 -> 사용량, 소속 팀
    total, limit = {}, {}               # 팀 -> 사용량, 한도
    over = [0, 0]                       # 넘은 팀 수, 넘은 합

    def count(team, sign):              # 이 팀의 몫을 over 에 더하거나 뺀다
        extra = total.get(team, 0) - limit.get(team, 0)
        if limit.get(team, 0) and extra > 0:
            over[0] += sign
            over[1] += sign * extra

    def add(team, n):
        if team is not None:
            count(team, -1)
            total[team] = total.get(team, 0) + n
            count(team, +1)

    answer = []
    for op, *arg in commands:
        if op == 'check':
            answer.append(over[:])
        elif op == 'quota':
            count(arg[0], -1)
            limit[arg[0]] = arg[1]
            count(arg[0], +1)
        elif op == 'join':
            user, team = arg
            add(team_of.get(user), -usage.get(user, 0))
            team_of[user] = team
            add(team, usage.get(user, 0))
        else:
            user, n = arg
            old = usage.get(user, 0)
            usage[user] = old + n if op == 'use' else max(0, old - n)
            add(team_of.get(user), usage[user] - old)
    return answer
''', r'''
명령마다 바뀌는 팀이 많아야 둘이라 O(1), 점검도 O(1). 전체 O(명령 수)
'바꾸기 전에 빼고, 바꾼 뒤 더하기' 가 증분 갱신의 기본 꼴이다. 같은 팀으로 다시 join 하면 아무것도 바뀌지 않는다
''',
    gen=r'''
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
''',
    read='([[int(y) if i == 2 and x.split()[0] != "join" else y for i, y in enumerate(x.split())] for x in L if x.strip()],)', show='"\\n".join("over %d %d" % tuple(x) for x in r)',
    brute=r'''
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
''')

fn(b, 'fault_pairs', '장애 영역을 함께 쓰는 서버 쌍', 'servers',
    r'''
서버 두 대를 동시에 끄는 실험을 하려고 합니다. `servers` 에는 서버마다 `[존, 랙, 전원]` 이 들어 있습니다. 랙과 전원의 이름은 **존 안에서만** 뜻이 있어서, 존이 다르면 이름이 같아도 다른 랙, 다른 전원입니다.

**랙이나 전원 중 하나라도 함께 쓰는** 서버 쌍이 몇 쌍인지 반환하세요. 둘 다 같아도 한 쌍으로 셉니다.
''', r'''
0 ≤ `servers` 의 길이 ≤ 200,000
''',
    [([['a', 'r1', 'p1'], ['a', 'r2', 'p2'], ['a', 'r2', 'p1'], ['a', 'r1', 'p1'], ['b', 'r1', 'p1'], ['b', 'r2', 'p1']],),
     ([['a', 'r1', 'p1'], ['b', 'r1', 'p1']],)],
    ['서버를 1~6번이라고 부릅니다.\n\n- 같은 랙: 1-4, 2-3 → 2쌍\n- 같은 전원: 존 a 의 p1 은 1, 3, 4번이라 3쌍, 존 b 의 p1 은 5, 6번이라 1쌍 → 4쌍\n- 둘 다 같은 1-4 를 두 번 셌으니 1 을 뺌\n\n2 + 4 - 1 = **5** 입니다.',
     '이름은 같지만 존이 다릅니다. 답은 **0** 입니다.'],
    '두 대씩 다 비교하면 20만 대에서 200억 쌍입니다. 같은 묶음에 c 대가 있으면 그 안의 쌍은 c(c-1)/2 개이니, (존, 랙), (존, 전원)마다 대수만 세면 됩니다. "하나라도 같은" 쌍은 랙 쌍 + 전원 쌍 - 둘 다 같은 쌍입니다.',
    r'''
from collections import Counter

def pairs(keys):                        # 같은 것끼리 만들 수 있는 쌍의 수
    return sum(c * (c - 1) // 2 for c in Counter(keys).values())

def solution(servers):
    rack = pairs((z, r) for z, r, p in servers)
    power = pairs((z, p) for z, r, p in servers)
    both = pairs((z, r, p) for z, r, p in servers)
    return rack + power - both          # 둘 다 같은 쌍은 두 번 셌다
''', r'''
묶음 세기 O(N). 쌍을 만들어 비교하면 O(N²), 묶음 안에서만 만들어도 큰 묶음(전원 하나에 수만 대)에서 느리다
랙 열쇠에 존을 빼면 다른 존의 같은 이름 랙이 한 묶음이 된다. '하나라도' 는 포함·배제(A + B - A∩B), '다른 존' 은 여집합(전체 - 같은 존)
''',
    gen=r'''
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
''',
    read='(list({x.split()[0]: x.split()[1:] for x in L if len(x.split()) == 4}.values()),)', show='str(r)',
    brute=r'''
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
_s = solve
def solve(x): return next(y.split()[1] for y in _s(x).split('\n') if y.startswith('either'))
''')

if __name__ == '__main__':
    preview(b)
