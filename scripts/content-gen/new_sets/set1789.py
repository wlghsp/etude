import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1789: 알고리즘 단원 209(고급 그래프) 대표 유형. 1773 뒤, 1314 앞.
# 겹침: 1759 는 다리(회선)·무방향 순찰 길, 여기는 단절점(장비)·방향이 있고 이름 순서가 정해진 티켓. 1314 는 묶음 자체, 여기는 묶음으로 줄인 뒤 시작점 세기.
b = SetBuilder(1789, '고급 그래프 대표 유형: 돌고 도는 위임, 처음 알릴 사람 수, 표를 모두 쓰는 여행, 멈추면 나뉘는 장비',
               '강한 연결, 오일러 경로, 단절점을 실제 질문으로 바꿔 풉니다. 위임이 가장 길게 도는 고리, 모두에게 소식이 닿게 하려면 몇 명에게 직접 알려야 하는지, 표를 한 장도 남기지 않는 여행 순서, 멈추면 망이 나뉘는 장비를 찾습니다.',
               'linux', '알고리즘', 209, 209, '🕸️',
               [{"title": "Wikipedia: Strongly connected component", "url": "https://en.wikipedia.org/wiki/Strongly_connected_component"},
                {"title": "Wikipedia: Biconnected component", "url": "https://en.wikipedia.org/wiki/Biconnected_component"}], 1789)
b.use_case = '하나만 멈춰도 전체가 나뉘는 장비, 서로 물고 도는 의존을 큰 그래프에서도 바로 짚어낼 수 있어요.'

b.choice('묶음으로 줄이면 무엇이 사라지나',
         '서로 오갈 수 있는 서비스끼리 묶어 묶음 하나를 점 하나로 줄였습니다. 줄인 그래프에 대해 **언제나** 맞는 말은 무엇인가요?',
         '줄인 뒤에도 가 → 나 → 가 로 도는 길이 있다면, 두 묶음의 서비스는 서로 오갈 수 있습니다.',
         ['도는 길이 하나도 없다', '모든 점이 이어져 있다', '점의 수가 원래의 절반이다', '화살표가 하나도 없다'], 0,
         '돌아올 수 있는 길이 남아 있었다면 애초에 한 묶음이었어야 합니다. 그래서 줄인 그래프에는 순환이 없고, **위상 정렬**이나 앞에서부터 채우는 계산을 쓸 수 있습니다. 순환 때문에 손댈 수 없던 문제가 "묶고, 줄이고, 순서대로" 세 단계로 풀립니다.')

jfn(b, 'longest_loop', '가장 길게 도는 위임', 'to',
    r'''
업무를 넘기는 규칙이 `to` 에 있습니다. `to[i]` 는 i 가 업무를 넘기는 사람이고, 넘기지 않으면 `-1` 입니다. 한 사람은 많아야 한 명에게만 넘깁니다.

업무가 돌고 돌아 제자리로 오는 고리 중 **가장 긴 고리의 사람 수**를 반환하세요. 고리가 없으면 `-1` 입니다. 자기에게 넘기는 것은 길이 1 인 고리입니다.
''', r'''
1 ≤ `to` 의 길이 ≤ 100,000
''',
    [([1, 2, 0, 2, 5, 4],),
     ([1, -1],)],
    ['0 → 1 → 2 → 0 은 세 명, 4 → 5 → 4 는 두 명입니다. 3 은 고리로 들어가기만 할 뿐 고리에 없습니다. 답은 `3` 입니다.',
     '1 에서 끝나 도는 곳이 없어 `-1` 입니다.'],
    '아직 안 본 사람에서 출발해 따라가며 **몇 번째 걸음에 왔는지**를 적습니다. 이미 본 사람을 만났을 때, 그 사람이 **이번 출발에서** 본 사람이면 고리입니다. 고리의 길이는 지금 걸음 수에서 그 사람에게 적힌 걸음 수를 뺀 것입니다.',
    r'''
def solution(to):
    step = {}                               # 사람 -> 몇 번째 걸음에 왔나 (출발마다 이어서 센다)
    now = 0
    best = -1
    for start in range(len(to)):
        first = now                         # 이번 출발의 첫 걸음 번호
        at = start
        while at != -1 and at not in step:
            step[at] = now
            now += 1
            at = to[at]
        if at != -1 and step[at] >= first:  # 이번에 밟은 사람을 다시 만났다
            best = max(best, now - step[at])
    return best
''', r'''
사람마다 한 번만 밟으므로 O(n). 걸음 번호를 끝까지 이어서 세면 "이번 출발에서 봤나" 를 비교 하나로 안다
''',
    r'''
def args(r):
    out = [([-1],), ([0],), ([1, 0, 0],), ([1, 2, 3, 1],)]
    for n, lo in ((6, -1), (7, 0), (30, -3), (200, 0), (1000, -1)): out.append(([max(-1, r.randrange(lo, n)) for _ in range(n)],))
    p = list(range(50)); r.shuffle(p); q = [0] * 50
    for a, b in zip(p[:30], p[1:30] + p[:1]): q[a] = b
    for a, b in zip(p[30:], p[31:] + p[30:31]): q[a] = b
    return out + [(q,)]
''', r'''
def slow(to):
    best = -1
    for s in range(len(to)):
        at, c = to[s], 1
        while at not in (-1, s) and c <= len(to): at = to[at]; c += 1
        if at == s: best = max(best, c)
    return best
''', r'''
def big_args(r):
    n = 100000; return ([i + 1 for i in range(n - 1)] + [n // 2],)
''')

jfn(b, 'first_calls', '몇 명에게만 직접 알리면 될까', 'n, tells',
    r'''
사람 `0` ~ `n - 1` 이 있습니다. `tells` 의 `[a, b]` 는 "a 가 소식을 들으면 b 에게 전한다" 입니다. 들은 사람은 자기가 전할 수 있는 모두에게 전합니다.

모두가 소식을 듣게 하려면 **적어도 몇 명**에게 직접 알려야 하는지 반환하세요.
''', r'''
1 ≤ `n` ≤ 20,000
0 ≤ `tells` 의 길이 ≤ 50,000
''',
    [(5, [[0, 1], [1, 0], [1, 2], [3, 2]]),
     (3, [[0, 1], [1, 2], [2, 0]])],
    ['0 과 1 은 서로 전하니 둘 중 한 명, 3 은 전해 주는 사람이 없으니 직접, 4 도 직접 알려야 해서 `3` 명입니다. 2 는 듣게 됩니다.',
     '셋이 돌아가며 전하니 아무나 `1` 명이면 됩니다.'],
    '서로 전할 수 있는 사람들은 한 묶음이라 한 명만 알아도 모두 압니다. 묶음으로 줄인 뒤 **밖에서 들어오는 화살표가 없는 묶음**의 수가 답입니다. 더 짧은 길도 있습니다. 깊이 우선으로 훑어 **늦게 끝난 사람부터** 차례로 알리면, 이미 들은 사람을 건너뛰고 알린 횟수가 바로 답입니다.',
    r'''
def solution(n, tells):
    near = [[] for _ in range(n)]
    for a, b in tells:
        near[a].append(b)

    def visit(start, seen, out):            # start 에서 닿는 곳을 훑어, 끝난 순서대로 out 에 담는다
        seen[start] = True
        stack = [(start, iter(near[start]))]
        while stack:
            at, rest = stack[-1]
            for to in rest:
                if not seen[to]:
                    seen[to] = True
                    stack.append((to, iter(near[to])))
                    break
            else:
                out.append(at)
                stack.pop()

    done = []
    seen = [False] * n
    for i in range(n):
        if not seen[i]:
            visit(i, seen, done)

    count = 0
    seen = [False] * n
    for i in reversed(done):                # 늦게 끝난 사람부터 직접 알린다
        if not seen[i]:
            count += 1
            visit(i, seen, [])
    return count
''', r'''
두 번 훑으므로 O(사람 + 관계)
가장 늦게 끝난 사람은 들어오는 화살표가 없는 묶음에 있다. 다른 묶음에서 닿을 수 있었다면 그 묶음의 누군가가 더 늦게 끝났을 것이다
''',
    r'''
def args(r):
    out = [(1, []), (4, []), (3, [[2, 1], [1, 0]]), (4, [[1, 0], [0, 1], [2, 0], [2, 3]])]
    for n, m in ((6, 6), (8, 9), (9, 8), (40, 45), (300, 330)): out.append((n, [[r.randrange(n), r.randrange(n)] for _ in range(m)]))
    return out
''', r'''
def slow(n, e):
    r = [1 << i for i in range(n)]; go = True
    while go:
        go = False
        for a, b in e:
            x = r[a] | r[b]
            if x != r[a]: r[a] = x; go = True
    # 나에게 닿는 사람이 모두 나와 서로 닿으면 시작 묶음이다. 묶음마다 번호가 가장 작은 사람만 센다
    c = 0
    for v in range(n):
        into = [u for u in range(n) if r[u] >> v & 1]
        if all(r[v] >> u & 1 for u in into) and min(into) == v: c += 1
    return c
''', r'''
def big_args(r):
    n = 20000; return (n, [[i + 1, i] for i in range(n - 1)] + [[r.randrange(n - 1), n - 1] for _ in range(5)] + [[a, r.randrange(a + 1)] for a in (r.randrange(n) for _ in range(29000))])
''')

b.choice('깊이 우선에서 늦게 끝난다는 것',
         '깊이 우선 탐색으로 순환이 없는 작업 그래프를 훑고 **끝난 순서를 거꾸로** 적었습니다. 화살표 `가 → 나` 가 있을 때 이 순서에서 둘의 위치는 어떻게 될까요?',
         '가 를 끝내기 전에 화살표를 따라 나 에 들어갔다가 나와야 합니다.',
         ['늘 가 가 나 보다 앞에 온다', '늘 나 가 가 보다 앞에 온다', '먼저 들어간 쪽이 앞에 온다', '번호가 작은 쪽이 앞에 온다'], 0,
         '나 가 먼저 끝나야 가 가 끝나므로, 거꾸로 적으면 가 가 앞입니다. 어디서 출발했는지는 상관없습니다. 이 순서가 바로 **위상 정렬**입니다. 진입 차수를 세지 않고도 재귀 함수 끝에 한 줄만 더해 얻을 수 있습니다. 강한 연결 요소를 두 번 훑어 찾는 방법도 이 성질에 기댑니다.')

jfn(b, 'use_all_tickets', '표를 한 장도 남기지 않는 여행', 'tickets',
    r'''
출장 표가 `tickets` 에 `[출발, 도착]` 으로 있습니다. `ICN` 에서 출발해 **모든 표를 한 번씩** 써야 합니다. 같은 구간의 표가 여러 장일 수 있습니다.

들르는 공항을 차례로 담아 반환하세요. 방법이 여럿이면 리스트끼리 견주어 **가장 앞서는 것**(앞 공항의 이름부터 글자 순서로)입니다. 모두 쓰는 방법은 늘 있습니다.
''', r'''
1 ≤ `tickets` 의 길이 ≤ 20,000
''',
    [([['ICN', 'NRT'], ['NRT', 'ICN'], ['ICN', 'BKK']],),
     ([['ICN', 'AAA'], ['ICN', 'BBB'], ['BBB', 'ICN']],)],
    ['BKK 로 먼저 가면 돌아올 표가 없습니다. `ICN`, `NRT`, `ICN`, `BKK` 입니다.',
     'AAA 가 글자 순서로 앞서지만 거기서 막힙니다. `ICN`, `BBB`, `ICN`, `AAA` 입니다.'],
    '공항마다 갈 곳을 글자 순서로 두고, 앞선 곳부터 표를 쓰며 갈 수 있을 때까지 갑니다. 더 갈 곳이 없는 공항은 **여행의 맨 끝**이니 답의 뒤에서부터 적습니다. 한 걸음 돌아와 남은 표가 있으면 다시 갑니다. 다 적은 뒤 뒤집으면 됩니다.',
    r'''
def solution(tickets):
    near = defaultdict(list)
    for a, b in sorted(tickets, reverse=True):
        near[a].append(b)                   # 맨 뒤에서 빼면 글자 순서로 가장 앞선 곳
    stack = ['ICN']
    answer = []
    while stack:
        at = stack[-1]
        if near[at]:
            stack.append(near[at].pop())    # 표 한 장을 쓰고 간다
        else:
            answer.append(stack.pop())      # 더 갈 곳이 없다: 뒤에서부터 확정
    return answer[::-1]
''', r'''
정렬이 O(n log n), 훑기는 표마다 한 번(히어홀처 방법)
막힌 길을 만나도 되돌리지 않고 "그 길은 맨 끝에 온다" 로 적는 것이 백트래킹과 다른 점이다
''',
    r'''
def walk(r, n, m):
    c = ['ICN'] + ['A%c%c' % (65 + i // 26, 65 + i % 26) if i % 2 else 'Z%c%c' % (65 + i // 26, 65 + i % 26) for i in range(n - 1)]
    at, out = 'ICN', []
    for _ in range(m): to = r.choice([x for x in c if x != at] or c); out.append([at, to]); at = to
    r.shuffle(out); return (out,)
def args(r): return [([['ICN', 'ICN']],), ([['ICN', 'B'], ['B', 'ICN'], ['ICN', 'B'], ['B', 'A']],)] + [walk(r, n, m) for n, m in ((3, 5), (4, 7), (4, 9), (5, 10), (6, 11), (2, 8))]
''', r'''
def slow(t):
    t = sorted(t)
    def go(at, left):
        if not left: return [at]
        for i, (a, b) in enumerate(left):
            if a == at:
                x = go(b, left[:i] + left[i + 1:])
                if x: return [at] + x
    return go('ICN', t)
''', r'''
def big_args(r):
    # 글자 순서로 앞선 막다른 길(ICN→A→끝)이 있고 나머지는 큰 고리들. 되돌아가며 찾으면 끝나지 않는다
    n = 9000; e = [['ICN', 'AAA']] + [['AAA', 'AAB'], ['AAB', 'AAA']] * 20
    for i in range(n // 3): e += [['ICN', 'M%d' % i], ['M%d' % i, 'N%d' % i], ['N%d' % i, 'ICN']]
    r.shuffle(e); return (e,)
''')

jfn(b, 'cut_devices', '멈추면 망이 나뉘는 장비', 'n, links',
    r'''
장비 `0` ~ `n - 1` 이 `links` 의 양방향 회선으로 **모두 이어져** 있습니다.

장비 하나가 멈추면 그 장비의 회선도 함께 끊깁니다. 멈췄을 때 **남은 장비들이 둘 이상으로 나뉘는** 장비의 번호를 작은 것부터 담아 반환하세요.
''', r'''
2 ≤ `n` ≤ 10,000
`links` 의 길이 ≤ 30,000 (같은 두 장비를 잇는 회선은 많아야 하나)
''',
    [(5, [[0, 1], [1, 2], [2, 0], [2, 3], [3, 4]]),
     (3, [[0, 1], [1, 2], [2, 0]])],
    ['2 가 멈추면 0-1 과 3-4 로 나뉘고, 3 이 멈추면 4 가 떨어집니다. `2`, `3` 입니다. 끝에 있는 4 는 멈춰도 나머지가 이어져 있습니다.',
     '삼각형은 어느 하나가 멈춰도 나머지 둘이 이어져 있어 빈 리스트입니다.'],
    '깊이 우선으로 들어간 순서 `order` 와, 자기 아래에서 되돌아 닿는 가장 이른 순서 `low` 를 구합니다. 자식 c 가 `low[c] >= order[v]` 면 c 쪽은 **v 를 거치지 않고는 위로 갈 수 없으니** v 가 답입니다. 출발점만은 다릅니다. 자식이 둘 이상일 때만 답입니다.',
    r'''
def solution(n, links):
    near = [[] for _ in range(n)]
    for a, b in links:
        near[a].append(b)
        near[b].append(a)
    order = [-1] * n                        # 들어간 순서
    low = [0] * n                           # 나와 내 아래에서 닿는 가장 이른 순서
    cut = set()
    order[0] = 0
    count = 1
    first_children = 0                      # 출발점 0 의 자식 수
    stack = [(0, -1, iter(near[0]))]
    while stack:
        v, parent, rest = stack[-1]
        for u in rest:
            if order[u] == -1:              # 처음 가는 곳: 들어간다
                order[u] = low[u] = count
                count += 1
                stack.append((u, v, iter(near[u])))
                break
            if u != parent:                 # 이미 본 곳으로 되돌아가는 회선
                low[v] = min(low[v], order[u])
        else:                               # v 를 다 봤다: 부모에게 알린다
            stack.pop()
            if parent != -1:
                low[parent] = min(low[parent], low[v])
                if parent == 0:
                    first_children += 1
                elif low[v] >= order[parent]:
                    cut.add(parent)
    if first_children > 1:
        cut.add(0)
    return sorted(cut)
''', r'''
한 번 훑어 O(장비 + 회선). 장비마다 빼 보고 다시 훑으면 장비 수를 곱한 만큼 걸린다
재귀로 쓰면 더 짧지만, 한 줄로 이어진 장비 1만 대에서 파이썬의 재귀 한도에 걸린다
회선이 끊길 때를 묻는 다리 찾기는 부등호만 다르다(low[c] > order[v])
''',
    r'''
def mk(r, n, m):
    e = {(r.randrange(i), i) for i in range(1, n)}
    for _ in range(m): a, b = sorted(r.sample(range(n), 2)); e.add((a, b))
    p = list(range(n)); r.shuffle(p); e = [[p[a], p[b]] for a, b in sorted(e)]; r.shuffle(e)
    return (n, e)
def args(r): return [(2, [[0, 1]]), (3, [[0, 1], [0, 2]]), mk(r, 5, 1), mk(r, 6, 2), mk(r, 8, 3), mk(r, 9, 4), mk(r, 30, 12), mk(r, 200, 100)]
''', r'''
def slow(n, links):
    g = [[] for _ in range(n)]
    for a, b in links: g[a].append(b); g[b].append(a)
    out = []
    for x in range(n):
        s = 1 if x == 0 else 0; seen, st = {s}, [s]
        while st:
            for u in g[st.pop()]:
                if u != x and u not in seen: seen.add(u); st.append(u)
        if len(seen) < n - 1: out.append(x)
    return out
''', r'''
def big_args(r):
    n, e = mk(r, 10000, 0); s = {tuple(sorted(x)) for x in e}
    while len(s) < 25000: s.add(tuple(sorted(r.sample(range(n), 2))))
    return (n, [list(x) for x in sorted(s)])
''')

b.choice('회선은 튼튼한데 장비는 약하다',
         '삼각형 두 개가 **장비 하나를 함께 쓰며** 붙어 있는 망(나비 모양, 장비 5대에 회선 6개)이 있습니다. 끊기면 망이 나뉘는 회선과, 멈추면 망이 나뉘는 장비는 각각 몇 개일까요?',
         '삼각형에서 회선 하나를 끊어도 반대쪽으로 돌아갈 수 있습니다. 가운데 장비가 멈추면요?',
         ['회선 0개, 장비 1대', '회선 1개, 장비 1대', '회선 6개, 장비 1대', '회선 0개, 장비 0대'], 0,
         '회선은 어느 것이 끊겨도 돌아갈 길이 있지만, 가운데 장비가 멈추면 두 삼각형이 갈라집니다. 회선을 이중으로 깔아도 **모두 스위치 한 대로 모이면** 그 스위치가 약점입니다. "이중화했다" 고 할 때 무엇이 고장 나는 경우까지 견디는지(회선인지, 장비인지)를 나눠 물어야 하는 까닭입니다.')

if __name__ == '__main__':
    preview(b)
