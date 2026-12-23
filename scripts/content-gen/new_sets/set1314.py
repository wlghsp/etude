import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1314: 알고리즘 단원 136(그래프) 코드 실습 4 — 1196(display 148, 심화)·1306 과 같은 display 148, id 순으로 그 뒤. 코드 편집기 실습만 4개(퀴즈 없음), 쉬움→보통. 심화 아님.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가, 6묶음 1308~1315). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 글 형식 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 겹침 대조(단원 136 기존 기법과 다른 기법만 골랐다):
#   1162(최소 홉 BFS·영향 범위), 1163(start_order 위상 정렬·min_hops BFS·min_latency 다익스트라·net_groups 유니온 파인드),
#   1168(build_time DAG 최장 경로·rack_maze 격자 BFS·dead_zones 칸 묶음 세기·within_k K 홉), 1180(cycle_path 순환 하나 짚기·deploy_waves 단계 위상·subtree_count·0-1 BFS),
#   1188(perm_check 도달·link_check 온라인 유니온 파인드·cname_resolve 사슬 따라가기·hop_route 막힌 장비 피한 경로), 1196(zone_split 이분 그래프·nearest_cache 여러 출발점·link_plan 크루스칼),
#   1306(ecmp_paths 최소 홉 경로 수·replica_gap 상대 값 매기기·wide_route 병목 경로).
#   - cable_far: 트리의 가장 먼 두 점(지름)을 "아무 곳에서 가장 먼 곳 → 거기서 가장 먼 곳" 두 번 훑기로. 장비마다 다 훑는 O(N²) 을 피하는 것이 요점. 길게 이어진 사슬로 재귀 깊이 함정도 둔다.
#   - approval_hop: (장비, 지금까지 쓴 승인 수) 를 한 상태로 보는 상태 공간 BFS. 1188 hop_route 는 장비를 빼고 BFS, 1180 0-1 BFS 는 비용 0/1 의 최소 비용이고,
#     여기는 홉을 줄이면서 "승인 K 번 이하" 라는 자원 제약을 상태로 들고 간다(장비마다 방문 한 번이면 틀림).
#   - rack_poweroff: 장비를 하나씩 끌 때마다의 섬 수를 거꾸로(마지막 상태에서 하나씩 켜며) 유니온 파인드로 세는 시간 뒤집기. 1180 순서 문제는 연결이 늘 때 묶음 수를 적는 것이고,
#     여기는 줄어드는 변경을 늘어나는 변경으로 바꾸는 것이 새 기법이다. 1188 link_check 는 작업 중 같은 섬 질의(온라인).
#   - mutual_deps: 서로 오가는 서비스 묶음(강하게 이어진 묶음, 코사라주 두 번 훑기). 1180 cycle_path 는 순환 하나를 짚고, 여기는 모든 묶음을 빠짐없이 나눈다.
#   같은 묶음(1300~1307, 같은 시각에 쓰는 1308·1310·1312, 쓸 때 본 것)과도 겹치지 않게 했다: 트리 지름·상태 BFS·시간 뒤집기·강한 연결 묶음은 그 세트들에 없다.
#   1308 slot_shuffle 은 순열을 사이클로 나누는 것이라(나가는 화살표가 하나씩) 여기 mutual_deps 의 일반 방향 그래프 묶음 나누기와 다르다. Lab 이름 중복은 grep 으로 확인.
# 큰 입력 실측(2026-12-15, etude-linux·docker --cpus=1·python 3.10, 한도 3초, 느린 풀이는 timeout 30)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 0.41~0.49초, 장비마다 거리를 다 구하는 풀이는 timeout 30 (장비 6만 대, 2만 대 사슬 포함)


b = SetBuilder(1314, '그래프로 풀기 4: 가장 먼 두 장비, 승인 링크는 K 번까지, 끌 때마다 섬 수, 서로 의존하는 서비스 묶음',
               '파이썬 solution 함수를 써서 그래프 문제를 더 풉니다. 트리 모양 관리망에서 케이블 거리가 가장 먼 두 장비, 방화벽 승인 링크를 K 번까지만 쓰는 최소 홉, '
               '장비를 하나씩 끌 때마다 남은 장비가 몇 개의 섬으로 갈라지는지, 서로를 거쳐 다시 돌아오는 서비스 묶음을 구합니다.',
               'linux', '알고리즘', 136, 148, '🕸️',
               [{"title": "Python 문서: collections.deque", "url": "https://docs.python.org/3/library/collections.html#collections.deque"},
                {"title": "Python 문서: 자료 구조(리스트를 스택으로)", "url": "https://docs.python.org/3/tutorial/datastructures.html"}], 1314)
b.use_case = '관리망의 최대 케이블 거리, 승인 횟수를 지키는 접속 경로, 장비 정리 계획의 단계별 분리 위험, 함께 배포해야 하는 순환 의존 묶음을 큰 목록에서도 바로 낼 수 있어요.'
b.advanced = False


fn(b, 'cable_far', '관리망에서 케이블 거리가 가장 먼 두 장비', 'cables',
    r'''
관리망 케이블이 `[장비, 장비, 길이(m)]` 로 `cables` 에 들어 있습니다. 관리망은 **트리**입니다. 모든 장비가 이어져 있고 고리가 없어서, 두 장비 사이의 경로는 하나뿐입니다.

두 장비 사이의 거리는 그 경로에 있는 케이블 길이의 합입니다. 가장 먼 두 장비 사이의 **거리**를 반환하세요. 케이블이 없으면 0 입니다.
''', r'''
장비는 최대 60,000대
1 ≤ 길이 ≤ 1,000
한 줄로 2만 대 넘게 이어진 구간이 있을 수 있습니다
''',
    [([['core', 'agg1', 30], ['core', 'agg2', 25], ['agg1', 'tor1', 10], ['agg1', 'tor2', 40], ['agg2', 'tor3', 15]],),
     ([['sw1', 'sw2', 7]],)],
    ['가장 먼 두 장비는 tor2 와 tor3 입니다. tor2 → agg1 → core → agg2 → tor3 으로 40 + 30 + 25 + 15 = **110** 입니다.',
     '장비가 둘뿐이라 그 사이의 **7** 입니다.'],
    '아무 장비에서 출발해 가장 먼 장비 A 를 찾고, 다시 A 에서 가장 먼 장비까지의 거리가 답입니다(트리에서는 가장 먼 곳이 늘 가장 긴 경로의 한쪽 끝). 장비마다 거리를 다 구하면 6만 × 6만 번입니다. 한 줄로 길게 이어진 구간이 있으니 재귀 대신 스택으로 훑으세요.',
    r'''
from collections import defaultdict

def solution(cables):
    graph = defaultdict(list)
    for a, b, w in cables:
        graph[a].append((b, w))
        graph[b].append((a, w))

    def farthest(start):        # start 에서 가장 먼 장비와 그 거리
        dist = {start: 0}
        stack = [start]
        while stack:
            u = stack.pop()
            for v, w in graph[u]:
                if v not in dist:
                    dist[v] = dist[u] + w
                    stack.append(v)
        end = max(dist, key=dist.get)
        return end, dist[end]

    if not cables:
        return 0
    a, _ = farthest(cables[0][0])
    return farthest(a)[1]
''', r'''
트리에서는 어디서 출발하든 가장 먼 장비가 가장 긴 경로의 한쪽 끝이다. 두 번 훑어 O(N)
트리라 경로가 하나뿐이므로 처음 닿을 때의 거리가 곧 그 장비까지의 거리다(최단 경로 계산이 필요 없다)
''',
    gen=r'''
def tree(r, n, chain, wmax):
    es = []
    for i in range(1, n):
        p = i - 1 if i < chain else r.randrange(0, i)
        es.append((p, i, r.randint(1, wmax)))
    perm = list(range(n)); r.shuffle(perm)
    r.shuffle(es)
    out = []
    for a, b, w in es:
        a, b = f'sw{perm[a]:06d}', f'sw{perm[b]:06d}'
        out.append(f'{a} {b} {w}\n' if r.random() < 0.5 else f'{b} {a} {w}\n')
    return ''.join(out)
def cases():
    r = random.Random(13141)
    cs = ['', 'a b 7\n', 'hub a 5\nhub b 5\nhub c 5\n',
          'm a 10\nm b 9\nm c 8\n',                                  # 첫 장비(m)에서 가장 먼 거리 10 ≠ 답 19
          'x y 1\ny z 1\nz w 1000\n',
          'c1 c2 3\nc2 c3 3\nc3 c4 3\nc2 l1 2\nl1 l2 2\nl2 l3 2\nl3 l4 2\n']
    cs += [tree(r, 3000, 3000, 5),                                   # 3000 대가 한 줄 — 재귀로 훑으면 깊이 한계
           tree(r, 8, 1, 20), tree(r, 50, 10, 100), tree(r, 2000, 300, 1000)]
    for c in cs:
        es = [x.split() for x in c.split('\n') if x]
        assert all(len(f) == 3 and f[0] != f[1] and 1 <= int(f[2]) <= 1000 for f in es)
        names = {f[0] for f in es} | {f[1] for f in es}
        assert not es or len(es) == len(names) - 1
        par = {x: x for x in names}
        def find(x):
            while par[x] != x: x = par[x]
            return x
        for f in es:
            a, b = find(f[0]), find(f[1]); assert a != b; par[a] = b
    return cs
def big():
    return tree(random.Random(13142), 60000, 20000, 1000)
''',
    read='([[p[0], p[1], int(p[2])] for p in (x.split() for x in L) if len(p) == 3],)', show='str(r)',
    brute=r'''
def solve(inp):
    g = {}
    for x in inp.split('\n'):
        f = x.split()
        if len(f) != 3: continue
        w = int(f[2])
        g.setdefault(f[0], []).append((f[1], w)); g.setdefault(f[1], []).append((f[0], w))
    if not g: return '0'
    def far(s):
        d = {s: 0}; st = [s]
        while st:
            u = st.pop()
            for v, w in g[u]:
                if v not in d:
                    d[v] = d[u] + w; st.append(v)
        best = max(d, key=d.get)
        return best, d[best]
    a, _ = far(next(iter(g)))
    _, m = far(a)
    return str(m)
''')

fn(b, 'approval_hop', '방화벽 승인 링크를 K 번까지만 쓰는 최소 홉', 'start, goal, k, links',
    r'''
`start` 장비에서 `goal` 장비로 접속하려고 합니다. `links` 의 각 원소는 `[장비, 장비, 종류]` 이고 양쪽으로 갈 수 있습니다.

종류가 `"open"` 인 링크는 그냥 지나가고, `"fw"` 인 링크는 지날 때마다 방화벽 승인이 한 번 필요합니다. 승인은 **모두 합쳐 `k` 번까지만** 받을 수 있습니다.

지나는 링크 수가 가장 적은 경로의 **링크 수**를 반환하세요. 갈 수 없으면 `-1`, 출발과 도착이 같으면 0 입니다.
''', r'''
0 ≤ `k` ≤ 5
장비는 최대 20,000대, `links` 의 길이 ≤ 80,000
''',
    [('bastion', 'db', 1, [['bastion', 'web', 'open'], ['web', 'app', 'open'], ['app', 'db', 'fw'], ['bastion', 'gw', 'fw'], ['gw', 'db', 'fw']]),
     ('a', 'c', 0, [['a', 'b', 'open'], ['b', 'c', 'fw']])],
    ['- bastion → gw → db: 링크 2개지만 승인이 두 번 필요해서 안 됨\n- bastion → web → app → db: 승인 한 번으로 링크 3개\n\n답은 **3** 입니다.',
     '승인을 받을 수 없어 b 에서 c 로 가지 못합니다. 답은 **-1** 입니다.'],
    '장비만으로는 상태가 모자랍니다. 같은 장비라도 승인을 몇 번 썼는지에 따라 앞으로 갈 수 있는 길이 다르니, `(장비, 쓴 승인 수)` 를 한 칸으로 보고 BFS 하세요. 방문 표시도 이 짝마다 합니다. 장비마다 한 번만 방문하면 승인을 일찍 쓴 짧은 길이 나중의 승인 없는 길을 막습니다.',
    r'''
from collections import defaultdict, deque

def solution(start, goal, k, links):
    graph = defaultdict(list)
    for a, b, kind in links:
        cost = 1 if kind == 'fw' else 0
        graph[a].append((b, cost))
        graph[b].append((a, cost))

    hops = {(start, 0): 0}          # (장비, 쓴 승인 수) 마다 따로 센다
    queue = deque([(start, 0)])
    while queue:
        u, used = queue.popleft()
        if u == goal:
            return hops[(u, used)]
        for v, cost in graph[u]:
            nxt = (v, used + cost)
            if nxt[1] <= k and nxt not in hops:
                hops[nxt] = hops[(u, used)] + 1
                queue.append(nxt)
    return -1
''', r'''
상태는 장비 × (K+1) 가지. 상태마다 한 번씩만 큐에 들어가므로 O((장비 + 링크) × (K+1))
도착 장비의 상태 중 (홉, 승인) 이 가장 작은 것을 고르면 홉이 같을 때 승인이 적은 쪽이 된다
''',
    gen=r'''
def gen(r, n, m, nfw, k, local):
    hs = [f'h{i:05d}' for i in range(n)]
    perm = list(range(n)); r.shuffle(perm)
    es = []
    for i in range(1, n):
        es.append((i - 1, i, 'open'))
    while len(es) < m - nfw:
        i = r.randrange(n); j = min(n - 1, i + r.randint(2, local))
        if i != j: es.append((i, j, 'open'))
    for _ in range(nfw):
        i, j = r.sample(range(n), 2); es.append((i, j, 'fw'))
    r.shuffle(es)
    out = [f'h{perm[0]:05d} h{perm[n - 1]:05d} {k}\n']
    for a, b, c in es:
        a, b = f'h{perm[a]:05d}', f'h{perm[b]:05d}'
        out.append(f'{a} {b} {c}\n' if r.random() < 0.5 else f'{b} {a} {c}\n')
    return ''.join(out)
def cases():
    r = random.Random(13143)
    cs = ['a b 0\n', 'a a 0\n', 'a a 2\na b fw\n', 'a b 0\na b fw\n', 'a b 1\na b fw\n',
          'a t 1\na m fw\na x open\nx y open\ny m open\nm t fw\n',          # 장비마다 방문 한 번이면 -1 이 나온다(답 4 1)
          'a t 2\na t fw\na b open\nb c open\nc t open\n',                   # 1홉 승인 1번이 3홉 승인 0번보다 먼저
          'a t 1\na b fw\nb t open\na c open\nc t fw\n',                     # 같은 2홉 둘 다 승인 1번
          'a t 2\na b fw\nb t fw\na c open\nc d open\nd t fw\n',             # 2홉 승인 2번
          'a t 1\na b fw\nb t open\na c open\nc t open\n',               # 승인 1번 2홉이 먼저 큐에 들어가도 답은 승인 0번 2홉(2 0)
          'a t 2\na b fw\nb t open\na c open\nc t open\na d fw\nd t fw\n',
          'a t 3\na b open\nc t open\n',
          'a t 0\na b open\nb t fw\na c open\nc d open\nd e open\ne t open\nb c fw\n']
    cs += [gen(r, 10, 16, 4, 1, 3), gen(r, 60, 120, 15, 2, 4), gen(r, 400, 900, 60, 0, 5), gen(r, 3000, 7000, 500, 3, 6)]
    for c in cs:
        ls = [x.split() for x in c.split('\n') if x]
        assert len(ls[0]) == 3 and 0 <= int(ls[0][2]) <= 5
        assert all(len(f) == 3 and f[0] != f[1] and f[2] in ('open', 'fw') for f in ls[1:])
    return cs
def big():
    return gen(random.Random(13144), 18000, 54000, 6000, 3, 4)
''',
    read='(t[0], t[1], int(t[2]), [x.split() for x in L[1:] if x.strip()]) if t else None', show='str(r)',
    brute=r'''
from collections import deque
def solve(inp):
    ls = [l.split() for l in inp.split('\n') if l.strip()]
    if not ls: return ''
    s, t, k = ls[0][0], ls[0][1], int(ls[0][2])
    g = {}
    for a, b, c in ls[1:]:
        w = 1 if c == 'fw' else 0
        g.setdefault(a, []).append((b, w)); g.setdefault(b, []).append((a, w))
    dist = {(s, 0): 0}; q = deque([(s, 0)])
    while q:
        u, used = q.popleft()
        d = dist[(u, used)]
        for v, w in g.get(u, ()):
            nu = used + w
            if nu <= k and (v, nu) not in dist:
                dist[(v, nu)] = d + 1; q.append((v, nu))
    best = [(dist[(t, j)], j) for j in range(k + 1) if (t, j) in dist]
    if not best: return '-1'
    d, j = min(best)
    return f'{d} {j}'
_s = solve
def solve(x): return _s(x).split()[0]
''')

fn(b, 'rack_poweroff', '장비를 하나씩 끌 때마다 남은 장비의 섬 수', 'links, offs',
    r'''
장비들이 `links` 의 `[장비, 장비]` 로 이어져 있습니다. 이제 `offs` 에 적힌 순서대로 장비의 전원을 하나씩 끕니다. 꺼진 장비를 지나서는 갈 수 없습니다.

하나 끌 때마다 **켜져 있는 장비가 몇 묶음으로 나뉘는지** 차례로 담아 반환하세요. 서로 이어진 장비끼리 한 묶음이고, 혼자 떨어진 장비도 한 묶음입니다.
''', r'''
장비는 최대 50,000대, `links` 의 길이 ≤ 130,000 (같은 링크가 두 번 나올 수 있음)
`offs` 의 장비는 모두 `links` 에 나오고 서로 다릅니다
''',
    [([['sw1', 'sw2'], ['sw2', 'sw3'], ['sw3', 'sw4'], ['sw4', 'sw1'], ['sw3', 'sw5']], ['sw3', 'sw1']),
     ([['a', 'b']], ['a', 'b'])],
    ['- sw3 을 끄면 {sw1, sw2, sw4}, {sw5} 로 `2` 묶음\n- sw1 까지 끄면 {sw2}, {sw4}, {sw5} 로 `3` 묶음',
     'a 를 끄면 b 혼자 남아 `1`, b 까지 끄면 켜진 장비가 없어 `0` 입니다.'],
    '끄는 쪽으로는 묶음이 쪼개지는데, 쪼개기를 빠르게 하는 방법은 마땅치 않습니다. 순서를 **거꾸로** 보면 장비를 하나씩 켜며 묶음을 합치는 일이 되고, 합치기는 대표를 잇는 유니온 파인드로 빠릅니다. 끝까지 켜진 장비로 시작해, 끈 순서의 반대로 켜며 섬 수를 적고 마지막에 뒤집으세요. 끌 때마다 다시 훑으면 2만 5천 번 × 12만 칸입니다.',
    r'''
from collections import defaultdict

def solution(links, offs):
    graph = defaultdict(list)
    for a, b in links:
        graph[a].append(b)
        graph[b].append(a)

    parent = {d: d for d in graph}

    def find(x):                    # 묶음의 대표
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    powered = set()
    groups = 0

    def power_on(u):                # 장비를 켜며 이웃 묶음과 합친다
        nonlocal groups
        powered.add(u)
        groups += 1
        for v in graph[u]:
            if v in powered:
                a, b = find(u), find(v)
                if a != b:
                    parent[a] = b
                    groups -= 1

    for d in set(graph) - set(offs):    # 끝까지 켜져 있는 장비
        power_on(d)
    answer = []
    for d in reversed(offs):            # 끈 순서의 반대로 켠다
        answer.append(groups)
        power_on(d)
    return answer[::-1]
''', r'''
i 번째 끄기 직후의 상태 = 끝 상태에서 i+1 번째부터 마지막까지를 다시 켠 상태. 그래서 거꾸로 켜며 '켜기 전' 섬 수를 적는다
켤 때마다 섬 하나가 생기고, 켜진 이웃과 대표가 다르면 합쳐 하나씩 줄어든다. 전체 O((장비 + 링크) α)
''',
    gen=r'''
def gen(r, n, m, q):
    es = set()
    for i in range(1, n):
        es.add((r.randrange(max(0, i - 3), i), i))
    while len(es) < m:
        a, b = r.sample(range(n), 2); es.add((min(a, b), max(a, b)))
    es = list(es); r.shuffle(es)
    perm = list(range(n)); r.shuffle(perm)
    nm = lambda i: f'sw{perm[i]:05d}'
    offs = r.sample(range(n), q)
    return ('--- links\n' + ''.join(f'{nm(a)} {nm(b)}\n' if r.random() < 0.5 else f'{nm(b)} {nm(a)}\n' for a, b in es)
            + '--- off\n' + ''.join(nm(i) + '\n' for i in offs))
def cases():
    r = random.Random(13145)
    cs = ['', '--- links\n--- off\n', '--- links\na b\n--- off\n', '--- links\na b\n--- off\na\nb\n',
          '--- links\na b\nb c\n--- off\nb\na\n',                            # 가운데를 끄면 둘로 갈라진다
          '--- links\na b\na b\nb c\nc a\n--- off\nc\n',                     # 같은 링크가 두 줄
          '--- links\nh a\nh b\nh c\nh d\na b\n--- off\nh\na\nb\nc\nd\n']
    cs += [gen(r, 8, 9, 5), gen(r, 40, 50, 40), gen(r, 500, 600, 300), gen(r, 4000, 6000, 3000)]
    for c in cs:
        sec, devs, seen = None, set(), set()
        for x in c.split('\n'):
            if x.startswith('---'): sec = x; continue
            if not x: continue
            if sec == '--- links':
                f = x.split(); assert len(f) == 2 and f[0] != f[1]; devs |= set(f)
            else:
                assert x in devs and x not in seen; seen.add(x)
    return cs
def big():
    return gen(random.Random(13146), 50000, 75000, 25000)
''',
    read='(lambda A, B: ([x.split() for x in A.split("\\n")[1:] if x.strip()], B.split()))(*(s + "--- off" * ("--- off" not in s)).split("--- off", 1)) if t else None', show='"\\n".join(map(str, r))',
    brute=r'''
def solve(inp):
    links, offs, sec = [], [], None
    for x in inp.split('\n'):
        x = x.strip()
        if x == '--- links': sec = 'l'; continue
        if x == '--- off': sec = 'o'; continue
        if not x or sec is None: continue
        if sec == 'l': links.append(x.split())
        else: offs.append(x)
    devs = {}
    for a, b in links:
        devs.setdefault(a, len(devs)); devs.setdefault(b, len(devs))
    n = len(devs)
    adj = [[] for _ in range(n)]
    for a, b in links:
        adj[devs[a]].append(devs[b]); adj[devs[b]].append(devs[a])
    par = list(range(n))
    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    on = [True] * n
    for o in offs: on[devs[o]] = False
    groups = 0
    def turn_on(u):
        nonlocal groups
        on[u] = True; groups += 1
        for v in adj[u]:
            if on[v]:
                a, b = find(u), find(v)
                if a != b: par[a] = b; groups -= 1
    for u in range(n):
        if on[u]:
            on[u] = False; turn_on(u)
    ans = []
    for o in reversed(offs):
        ans.append(groups); turn_on(devs[o])
    return '\n'.join(str(x) for x in reversed(ans))
''')

fn(b, 'mutual_deps', '서로를 거쳐 다시 돌아오는 서비스 묶음', 'deps',
    r'''
`deps` 의 각 원소 `[a, b]` 는 서비스 a 가 서비스 b 를 부른다는 뜻입니다. A 에서 B 로도, B 에서 A 로도 호출을 따라 닿을 수 있으면 둘은 **함께 배포해야 하는 한 묶음**입니다.

서비스가 **두 개 이상**인 묶음을 모두 찾아 반환하세요. 묶음 안의 이름은 사전순으로, 묶음끼리는 첫 이름의 사전순으로 놓습니다. 없으면 빈 리스트입니다.
''', r'''
서비스는 최대 35,000개, `deps` 의 길이 ≤ 150,000 (같은 원소가 여러 번 나올 수 있음)
수만 개가 한 바퀴를 이루는 긴 순환도 있을 수 있습니다
''',
    [([['api', 'auth'], ['auth', 'user'], ['user', 'api'], ['api', 'cache'], ['cache', 'redis'], ['redis', 'cache']],),
     ([['a', 'b'], ['b', 'c']],)],
    ['- api → auth → user → api 로 돌아오니 `api`, `auth`, `user` 가 한 묶음\n- `cache` 와 `redis` 는 서로를 불러 한 묶음\n- api 는 cache 를 부르지만 cache 에서 api 로 돌아오지 못해 다른 묶음',
     '한쪽으로만 이어져 돌아올 수 없습니다. 빈 리스트입니다.'],
    '두 번 훑습니다. 먼저 의존 방향으로 깊이 우선 탐색을 하며 **다 끝난 순서**를 적고, 다음에는 화살표를 모두 뒤집은 그래프에서 끝난 순서의 역순으로 아직 묶음이 없는 서비스부터 훑습니다. 두 번째 훑기에서 한 번에 닿는 서비스들이 한 묶음입니다. 서비스마다 닿는 곳을 따로 구하면 3만 5천 × 14만 칸이고, 긴 순환이 있으니 재귀 대신 스택으로 쓰세요.',
    r'''
from collections import defaultdict

def solution(deps):
    graph, rev, names = defaultdict(list), defaultdict(list), {}
    for a, b in deps:
        graph[a].append(b)
        rev[b].append(a)
        names[a] = names[b] = True

    done, finished = set(), []          # 다 살펴본 순서
    for s in names:
        if s in done:
            continue
        done.add(s)
        stack = [(s, iter(graph[s]))]
        while stack:
            u, it = stack[-1]
            v = next(it, None)
            if v is None:
                finished.append(u)
                stack.pop()
            elif v not in done:
                done.add(v)
                stack.append((v, iter(graph[v])))

    seen, groups = set(), []
    for s in reversed(finished):        # 화살표를 뒤집어 끝난 순서의 역순으로
        if s in seen:
            continue
        seen.add(s)
        members, stack = [s], [s]
        while stack:
            for v in rev[stack.pop()]:
                if v not in seen:
                    seen.add(v)
                    members.append(v)
                    stack.append(v)
        if len(members) > 1:
            groups.append(sorted(members))
    return sorted(groups)
''', r'''
첫 훑기에서 가장 늦게 끝난 서비스는 '아무도 자기를 부르지 않는 쪽' 묶음에 있다. 뒤집은 그래프에서 거기서 출발하면 자기 묶음 밖으로는 못 나간다
그다음 늦게 끝난 것으로 넘어가며 같은 일을 하면 묶음이 하나씩 떨어져 나온다(코사라주). 두 번 훑기라 O(서비스 + 의존)
''',
    gen=r'''
def gen(r, n, m, back):
    perm = list(range(n)); r.shuffle(perm)
    nm = lambda i: f'svc{perm[i]:05d}'
    es, i, blocks = [], 0, []
    while i < n:
        k = min(n - i, r.choice([1, 1, 1, 2, 3, 4, 6]))
        blocks.append((i, i + k))
        for j in range(i, i + k - 1): es.append((j, j + 1))
        if k > 1: es.append((i + k - 1, i))
        i += k
    while len(es) < m - back:
        a, b = r.sample(range(n), 2)
        es.append((max(a, b), min(a, b)))       # 번호가 큰 쪽이 작은 쪽에 의존: 순환을 만들지 않는다
    for _ in range(back):
        a = r.randrange(n - 1); es.append((a, min(n - 1, a + r.randint(1, 8))))   # 가까운 묶음끼리만 가끔 되돌아가 합친다
    r.shuffle(es)
    return ''.join(f'{nm(a)} {nm(b)}\n' for a, b in es)
def cases():
    r = random.Random(13147)
    big_ring = ''.join(f'svc{i:04d} svc{(i + 1) % 3000:04d}\n' for i in range(3000))
    cs = ['', 'a b\n', 'a b\nb a\n', 'a b\nb c\nc a\nc d\n', 'a b\nb a\na b\nc d\nd c\n',
          'x y\ny z\nz y\nb a\na b\n',                                       # 묶음 정렬: 첫 이름 a 가 먼저
          'a b\nb c\nc d\nd b\nd e\ne a\n',                                  # 겹친 두 순환은 한 묶음
          'p q\nq r\nr s\n',
          big_ring]                                                          # 3000 개가 한 바퀴 — 재귀로 훑으면 깊이 한계
    cs += [gen(r, 10, 14, 2), gen(r, 80, 160, 10), gen(r, 1500, 4000, 150), gen(r, 5000, 15000, 600)]
    for c in cs:
        assert all(len(x.split()) == 2 and x.split()[0] != x.split()[1] for x in c.split('\n') if x)
    return cs
def big():
    return gen(random.Random(13148), 35000, 105000, 3500)
''',
    read='([p for p in (x.split() for x in L) if len(p) == 2],)', show='"\\n".join(" ".join(map(str, x)) for x in r)',
    brute=r'''
def solve(inp):
    g, rg, ids, names = [], [], {}, []
    def nid(x):
        if x not in ids:
            ids[x] = len(names); names.append(x); g.append([]); rg.append([])
        return ids[x]
    for x in inp.split('\n'):
        f = x.split()
        if len(f) != 2: continue
        a, b = nid(f[0]), nid(f[1])
        g[a].append(b); rg[b].append(a)
    n = len(names)
    seen, order = [False] * n, []
    for s in range(n):
        if seen[s]: continue
        seen[s] = True; st = [(s, 0)]
        while st:
            u, i = st[-1]
            if i < len(g[u]):
                st[-1] = (u, i + 1); v = g[u][i]
                if not seen[v]: seen[v] = True; st.append((v, 0))
            else:
                order.append(u); st.pop()
    comp = [-1] * n; groups = []
    for s in reversed(order):
        if comp[s] != -1: continue
        comp[s] = len(groups); cur = [s]; st = [s]
        while st:
            u = st.pop()
            for v in rg[u]:
                if comp[v] == -1: comp[v] = comp[s]; cur.append(v); st.append(v)
        groups.append(cur)
    out = sorted(sorted(names[i] for i in c) for c in groups if len(c) > 1)
    return '\n'.join(' '.join(c) for c in out) if out else 'none'
_s = solve
def solve(x): return _s(x).replace('none', '')
''')

if __name__ == '__main__':
    preview(b)
