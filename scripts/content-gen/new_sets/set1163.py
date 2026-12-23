import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1163: 알고리즘 단원 136(그래프) 코드 실습 — 1162(퀴즈) 뒤. 코드 실습 4 + 객관식 1 + 빈칸 1.
# 근거: 2026-12-09 Jiho "진행"(남은 6단원). 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 시작 순서·최소 홉·최소 지연은 매번 전체를 다시 훑는 풀이(O(N²), 질문마다 BFS, 벨만-포드)가 큰 입력에서 떨어지게 했다.
# 네트워크 묶음 수는 큰 입력이 20만 단계로 이어진 사슬이라 재귀 DFS 가 RecursionError 로 떨어진다(1160 의 '깊은 재귀' 와 이어짐).
# 큰 입력 실측(2026-12-09, etude-linux·1 CPU, 한도 3초)은 각 Lab 주석.
# 겹침: 1162 는 파일 하나를 한 번 따라가는 터미널 실습, 734 는 tsort 명령. 여기서는 동률 규칙이 있는 순서, 질문이 많은 입력, 가중치, 깊은 그래프를 프로그램으로 다룬다.

# 실측: 바른 풀이 큰 입력 조건 전체 약 1.4초, 매번 진입 차수 0 인 것을 처음부터 찾는 풀이는 timeout 30


b = SetBuilder(1163, '그래프로 풀기: 의존 순서, 최소 홉, 최소 지연, 네트워크 묶음',
               '파이썬 solution 함수를 써서 그래프 문제를 풉니다. 동률 규칙이 있는 서비스 시작 순서(순환이면 빈 리스트), 한 출발점에서 여러 호스트까지의 최소 홉, '
               '지연이 가장 작은 경로(다익스트라), 서로 이어진 호스트 묶음의 수와 가장 큰 묶음을 구합니다.',
               'linux', '알고리즘', 136, 140, '🧭',
               [{"title": "Python 문서: heapq", "url": "https://docs.python.org/3/library/heapq.html"},
                {"title": "Python 문서: graphlib", "url": "https://docs.python.org/3/library/graphlib.html"}], 1163)
b.use_case = '서비스·호스트가 수만 개여도 시작 순서, 닿는 데 드는 단계와 지연, 끊긴 묶음을 한 번 훑는 시간 안에 계산할 수 있어요.'


fn(b, 'start_order', '서비스 시작 순서 (동률은 이름순)', 'services, needs',
    r'''
서비스 이름 목록 `services` 와 의존 목록 `needs` 가 있습니다. `needs` 의 `[a, b]` 는 **a 가 먼저 떠 있어야 b 를 띄울 수 있다**는 뜻이고, 같은 것이 두 번 적혀 있기도 합니다.

모든 서비스를 띄우는 순서를 반환하세요. 지금 띄울 수 있는 서비스가 여럿이면 **이름이 가장 앞서는 것부터** 띄웁니다. 서로 물려 있어 다 띄울 수 없으면 빈 리스트를 반환합니다.
''', r'''
1 ≤ `services` 의 길이 ≤ 60,000
0 ≤ `needs` 의 길이 ≤ 180,000
''',
    [(['api', 'auth', 'cache', 'db', 'web'], [['db', 'api'], ['cache', 'api'], ['api', 'web']]),
     (['a', 'b'], [['a', 'b'], ['b', 'a']])],
    ['- 처음에 띄울 수 있는 것: auth, cache, db → 이름순으로 하나씩 `auth`, `cache`, `db`\n- cache 와 db 가 다 뜨면 `api` 를 띄울 수 있음\n- api 가 뜨면 `web`',
     'a 는 b 를, b 는 a 를 기다립니다. 아무것도 띄울 수 없어 빈 리스트입니다.'],
    '서비스마다 아직 기다리는 수(진입 차수)를 세고, 0 인 서비스를 **힙**(`heapq`)에 넣어 가장 작은 이름부터 꺼내세요. 꺼낸 서비스를 기다리던 쪽의 수를 줄여 0 이 되면 힙에 넣습니다. 다 꺼내지 못하면 서로 물려 있는 것입니다. 매번 전체에서 0 을 찾으면 6만 개에서 느립니다.',
    r'''
import heapq
from collections import defaultdict

def solution(services, needs):
    waiting = {s: 0 for s in services}  # 서비스 -> 아직 기다리는 수
    after = defaultdict(list)
    for a, b in needs:
        waiting[b] += 1
        after[a].append(b)
    ready = [s for s in services if waiting[s] == 0]
    heapq.heapify(ready)
    answer = []
    while ready:
        s = heapq.heappop(ready)        # 띄울 수 있는 것 중 이름이 가장 앞선 것
        answer.append(s)
        for b in after[s]:
            waiting[b] -= 1
            if waiting[b] == 0:
                heapq.heappush(ready, b)
    return answer if len(answer) == len(services) else []
''', r'''
큐 대신 힙을 쓰면 '띄울 수 있는 것 중 이름순'이 된다. O((N + E) log N)
순서가 여러 개 가능한 문제에서 답을 하나로 정하려면 동률 규칙이 필요하다
''',
    gen=r'''
import random, heapq
def gen(r, n, e, cyc=False):
    names = [f's{i:06d}' for i in range(n)]
    pos = names[:]; r.shuffle(pos)
    es = set()
    while len(es) < e:
        i, j = sorted(r.sample(range(n), 2)); es.add((pos[i], pos[j]))
    rows = [f'{a} {b}' for a, b in es] + [names[i] for i in range(0, n, 7)]
    if cyc:
        i, j = sorted(r.sample(range(n), 2)); rows.append(f'{pos[j]} {pos[i]}')
    r.shuffle(rows)
    return '\n'.join(rows) + '\n'
def cases():
    r = random.Random(11631)
    cs = ['web\n', 'db web\n', 'db web\ncache web\nweb db\n', 'b a\nc a\nz\n', 'a b\nb c\nc a\nx y\n', 'm n\nm n\nn o\n']
    cs += [gen(r, 30, 40), gen(r, 300, 900), gen(r, 300, 900, True), gen(r, 2000, 3000)]
    return cs
def big():
    r = random.Random(11632)
    n = 60000
    names = [f's{i:06d}' for i in range(n)]
    rows = [f'{names[i]} {names[i + 1]}' for i in range(n - 1)]
    rows += [f'{names[i]} {names[j]}' for i, j in (sorted(r.sample(range(n), 2)) for _ in range(120000))]
    r.shuffle(rows)
    return '\n'.join(rows) + '\n'
''',
    read='(sorted(set(t)), [x.split() for x in L if len(x.split()) == 2])', show='"\\n".join(r) if r else "CYCLE"',
    brute=r'''
import random, heapq
def solve(inp):
    ls = [x for x in inp.split('\n') if x.strip()]
    indeg = {}; out = {}
    for x in ls:
        p = x.split()
        if len(p) == 1:
            indeg.setdefault(p[0], 0); out.setdefault(p[0], [])
            continue
        a, b = p
        indeg.setdefault(a, 0); out.setdefault(a, []); out.setdefault(b, [])
        indeg[b] = indeg.get(b, 0) + 1
        out[a].append(b)
    h = [n for n, d in indeg.items() if d == 0]
    heapq.heapify(h); res = []
    while h:
        n = heapq.heappop(h); res.append(n)
        for m in out[n]:
            indeg[m] -= 1
            if indeg[m] == 0: heapq.heappush(h, m)
    return '\n'.join(res) if len(res) == len(indeg) else 'CYCLE'
''')

fn(b, 'min_hops', '한 출발점에서 여러 호스트까지 최소 홉', 'links, start, targets',
    r'''
호스트 사이의 연결 `links` 에 `[a, b]` 가 들어 있습니다. 연결은 양쪽으로 오갈 수 있습니다.

`start` 에서 `targets` 의 호스트마다 **가장 적게 건너면 연결 몇 개**를 지나는지 구해 차례로 반환하세요. 닿을 수 없거나 목록에 없는 호스트는 `-1`, 자기 자신은 0 입니다.
''', r'''
0 ≤ `links` 의 길이 ≤ 150,000
호스트 수 ≤ 100,000
0 ≤ `targets` 의 길이 ≤ 100,000
''',
    [([['bastion', 'web1'], ['web1', 'app1'], ['app1', 'db1'], ['bastion', 'web2'], ['web2', 'db1'], ['lonely', 'backup']], 'bastion', ['db1', 'app1', 'backup', 'bastion']),
     ([['a', 'b']], 'b', ['a', 'zzz'])],
    ['- db1: bastion → web2 → db1 로 2번 (web1, app1 을 거치면 3번)\n- app1: bastion → web1 → app1 로 2번\n- backup: lonely 하고만 이어져 있어 -1\n- bastion: 자기 자신이라 0',
     '연결은 양쪽으로 갈 수 있으니 b 에서 a 까지 1번입니다. zzz 는 목록에 없어 -1 입니다.'],
    '출발점이 하나뿐이니 BFS 를 **한 번만** 돌려 모든 호스트의 거리를 사전에 담고, 질문마다 꺼내세요. 질문마다 BFS 를 새로 돌리면 질문 10만 개 × 호스트 10만 개입니다.',
    r'''
from collections import defaultdict, deque

def solution(links, start, targets):
    graph = defaultdict(list)
    for a, b in links:
        graph[a].append(b)
        graph[b].append(a)
    dist = {start: 0}
    queue = deque([start])
    while queue:
        u = queue.popleft()
        for v in graph[u]:
            if v not in dist:
                dist[v] = dist[u] + 1
                queue.append(v)
    return [dist.get(t, -1) for t in targets]
''', r'''
BFS 한 번 O(N + M) + 질문마다 O(1). 출발점이 여럿이면 그 수만큼 BFS 를 돌리거나, 모두를 거리 0 으로 한 큐에 넣는다(다중 출발 BFS)
''',
    gen=r'''
import random, collections
def gen(r, n, m, q):
    hs = [f'h{i}' for i in range(n)]
    es = []
    for i in range(1, n):
        if r.random() < 0.97: es.append((hs[i], hs[r.randrange(max(0, i - 50), i)]))
    while len(es) < m:
        es.append(tuple(r.sample(hs, 2)))
    r.shuffle(es)
    qs = [r.choice(hs) for _ in range(q)]
    return f'{n} {len(es)} {q}\n' + ''.join(f'{a} {b}\n' for a, b in es) + 'h0\n' + ''.join(f'{x}\n' for x in qs)
def cases():
    r = random.Random(11633)
    cs = ['1 0 1\nh0\nh0\n', '2 0 2\nh0\nh0\nh1\n', '3 2 3\nh0 h1\nh1 h2\nh0\nh2\nh1\nh0\n', '4 4 2\nh0 h1\nh1 h2\nh2 h0\nh2 h3\nh0\nh3\nh9\n']
    cs += [gen(r, 30, 35, 10), gen(r, 1000, 1300, 300)]
    return cs
def big():
    return gen(random.Random(11634), 100000, 150000, 100000)
''',
    read='([x.split() for x in L[1:1+int(t[1])]], L[1+int(t[1])].strip(), [x.strip() for x in L[2+int(t[1]):] if x.strip()])', show='"\\n".join(map(str, r))',
    brute=r'''
import random, collections
def solve(inp):
    ls = inp.split('\n')
    n, m, q = map(int, ls[0].split())
    g = collections.defaultdict(list)
    for x in ls[1:1 + m]:
        a, b = x.split(); g[a].append(b); g[b].append(a)
    src = ls[1 + m].strip()
    dist = {src: 0}; dq = collections.deque([src])
    while dq:
        u = dq.popleft()
        for v in g[u]:
            if v not in dist:
                dist[v] = dist[u] + 1; dq.append(v)
    return '\n'.join(str(dist.get(x.strip(), -1)) for x in ls[2 + m:2 + m + q])
''')

fn(b, 'min_latency', '지연이 가장 작은 경로', 'links, start, end',
    r'''
호스트 사이의 연결 `links` 에 `[a, b, 지연(ms)]` 이 들어 있습니다. 연결은 양쪽으로 오갈 수 있고, 같은 두 호스트 사이에 연결이 여러 개일 수도 있습니다.

`start` 에서 `end` 까지 가는 길 중 **지연의 합이 가장 작은 길**의 지연 합을 반환하세요. 닿을 수 없으면 `-1`, 두 호스트가 같으면 0 입니다.
''', r'''
0 ≤ `links` 의 길이 ≤ 150,000
호스트 수 ≤ 50,000
1 ≤ 지연
''',
    [([['bastion', 'web', 10], ['web', 'db', 40], ['bastion', 'cache', 5], ['cache', 'app', 5], ['app', 'db', 20], ['bastion', 'db', 70]], 'bastion', 'db'),
     ([['a', 'b', 3], ['c', 'd', 1]], 'a', 'd')],
    ['db 까지 가는 길은 세 가지입니다.\n\n- bastion → db: 70\n- bastion → web → db: 10 + 40 = 50\n- bastion → cache → app → db: 5 + 5 + 20 = **30**\n\n가장 많이 거쳐 가지만 지연은 가장 작습니다.',
     'a, b 와 c, d 는 이어져 있지 않아 **-1** 입니다.'],
    '힙에 `(지금까지 지연, 호스트)` 를 넣고 가장 작은 것부터 꺼내는 다익스트라를 쓰세요. 꺼낸 값이 이미 아는 최소보다 크면 낡은 항목이니 건너뜁니다. 도착을 꺼낸 순간 답이 확정됩니다. 홉 수가 적은 길(bastion → db 70)이 답이 아닙니다.',
    r'''
import heapq
from collections import defaultdict

def solution(links, start, end):
    graph = defaultdict(list)
    for a, b, w in links:
        graph[a].append((b, w))
        graph[b].append((a, w))
    dist = {start: 0}
    heap = [(0, start)]
    while heap:
        d, u = heapq.heappop(heap)
        if u == end:
            return d
        if d > dist[u]:
            continue                    # 더 짧은 길을 이미 찾은 낡은 항목
        for v, w in graph[u]:
            if v not in dist or d + w < dist[v]:
                dist[v] = d + w
                heapq.heappush(heap, (d + w, v))
    return -1
''', r'''
O((N + M) log N). 'd > dist[u] 면 건너뛰기' 가 없으면 낡은 항목까지 다시 펼쳐 느려진다
지연이 음수인 연결이 있으면 다익스트라가 틀린다(벨만-포드). 모든 지연이 같으면 BFS 로 충분하다
''',
    gen=r'''
import random, heapq, collections
def gen(r, n, m, maxw):
    hs = [f'n{i}' for i in range(n)]
    es = []
    for i in range(1, n):
        es.append((hs[i], hs[r.randrange(max(0, i - 30), i)], r.randint(1, maxw)))
    while len(es) < m:
        a, b = r.sample(hs, 2); es.append((a, b, r.randint(1, maxw)))
    r.shuffle(es)
    return f'{n} {len(es)}\n' + ''.join(f'{a} {b} {w}\n' for a, b, w in es) + f'n0 n{n - 1}\n'
def cases():
    r = random.Random(11635)
    cs = ['1 0\nn0 n0\n', '2 0\nn0 n1\n', '3 3\na b 50\nb c 50\na c 120\na c\n', '4 4\na b 5\nb c 5\nc d 5\na d 100\na d\n',
          '3 2\na b 1\na b 7\na b\n']
    cs += [gen(r, 40, 80, 20), gen(r, 2000, 6000, 1000)]
    return cs
def big():
    # 가장 짧은 길은 지연 1 짜리 5만 단계 사슬이고, 나머지 연결은 지연이 커서 지름길이 못 된다.
    # 사슬을 끝에서부터 적어 두어, 간선을 줄 순서대로 되풀이해 완화하는 풀이는 한 바퀴에 한 칸씩만 나아간다.
    r = random.Random(11636)
    n = 50000
    rows = [f'n{i} n{i + 1} 1' for i in range(n - 2, -1, -1)]
    rows += [f'n{a} n{b} {r.randint(100000, 200000)}' for a, b in (r.sample(range(n), 2) for _ in range(100000))]
    return f'{n} {len(rows)}\n' + '\n'.join(rows) + f'\nn0 n{n - 1}\n'
''',
    read='([[*x.split()[:2], int(x.split()[2])] for x in L[1:1+int(t[1])]], *L[1+int(t[1])].split())', show='str(r)',
    brute=r'''
import random, heapq, collections
def solve(inp):
    ls = inp.split('\n')
    n, m = map(int, ls[0].split())
    g = collections.defaultdict(list)
    for x in ls[1:1 + m]:
        a, b, w = x.split(); w = int(w)
        g[a].append((b, w)); g[b].append((a, w))
    s, t = ls[1 + m].split()
    dist = {s: 0}; pq = [(0, s)]
    while pq:
        d, u = heapq.heappop(pq)
        if u == t: return str(d)
        if d > dist[u]: continue
        for v, w in g[u]:
            nd = d + w
            if nd < dist.get(v, nd + 1):
                dist[v] = nd; heapq.heappush(pq, (nd, v))
    return '-1'
''')

fn(b, 'net_groups', '서로 이어진 호스트 묶음', 'hosts, links',
    r'''
호스트 목록 `hosts` 와 연결 목록 `links` 가 있습니다. `links` 의 `[a, b]` 는 두 호스트가 이어져 있다는 뜻입니다. 연결을 따라 서로 닿는 호스트끼리 한 묶음입니다.

`[묶음 수, 가장 큰 묶음의 호스트 수]` 를 반환하세요.
''', r'''
1 ≤ `hosts` 의 길이 ≤ 201,000
0 ≤ `links` 의 길이 ≤ 201,000
''',
    [(['web1', 'web2', 'lb', 'app1', 'db1', 'db2', 'backup'], [['web1', 'lb'], ['web2', 'lb'], ['db1', 'db2'], ['app1', 'web1']]),
     (['a', 'b'], [])],
    ['- web1, web2, lb, app1 → 4대\n- db1, db2 → 2대\n- backup → 혼자 1대\n\n묶음은 3개, 가장 큰 묶음은 4대라 `[3, 4]` 입니다.',
     '연결이 없으니 저마다 한 묶음입니다. 묶음 2개, 크기는 1 입니다.'],
    '유니온 파인드(호스트마다 대표를 두고 연결마다 두 대표를 합침)나 반복문 BFS 로 묶으세요. **재귀 DFS 는 20만 단계로 이어진 사슬에서 RecursionError** 로 멈춥니다. `find` 도 반복문으로 쓰고, 지나간 칸을 대표에 바로 붙이면(경로 압축) 빨라집니다.',
    r'''
def solution(hosts, links):
    parent = {h: h for h in hosts}

    def find(x):                        # x 가 든 묶음의 대표
        root = x
        while parent[root] != root:
            root = parent[root]
        while parent[x] != root:        # 지나간 칸을 대표에 바로 붙인다
            parent[x], x = root, parent[x]
        return root

    for a, b in links:
        parent[find(a)] = find(b)
    size = {}
    for h in hosts:
        r = find(h)
        size[r] = size.get(r, 0) + 1
    return [len(size), max(size.values())]
''', r'''
유니온 파인드: 연결을 하나씩 받으며 묶을 수 있어 연결이 계속 들어오는 상황에도 맞다
경로 압축이 없으면 사슬에서 find 가 O(N) 이 되어 느려질 수 있다. 크기순으로 합치면(union by size) 더 안정적이다
''',
    gen=r'''
def gen(r, n, m):
    hs = [f'h{i}' for i in range(n)]
    rows = [' '.join(r.sample(hs, 2)) for _ in range(m)] + [r.choice(hs) for _ in range(n // 10)]
    return '\n'.join(rows) + '\n'
def cases():
    r = random.Random(11637)
    cs = ['', 'a\n', 'a\nb\na\n', 'a b\nb c\nd e\n', 'a b\nc d\nb c\ne\n', 'a a\n']
    cs += [gen(r, 50, 30), gen(r, 3000, 2500), gen(r, 1000, 3000)]
    return cs
def big():
    r = random.Random(11638)
    n = 200000
    rows = [f'h{i} h{i + 1}' for i in range(n - 1)]
    rows += [f'x{i} x{i + 1}' for i in range(0, 1000, 2)]
    return '\n'.join(rows) + '\n'
''',
    read='(sorted(set(t)), [x.split() for x in L if len(x.split()) == 2])', show='" ".join(map(str, r))',
    brute=r'''
def solve(inp):
    ls = [x for x in inp.split('\n') if x.strip()]
    parent = {}
    def find(x):
        root = x
        while parent[root] != root: root = parent[root]
        while parent[x] != root: parent[x], x = root, parent[x]
        return root
    for x in ls:
        p = x.split()
        for h in p: parent.setdefault(h, h)
        if len(p) == 2:
            ra, rb = find(p[0]), find(p[1])
            if ra != rb: parent[ra] = rb
    size = {}
    for h in parent:
        rt = find(h); size[rt] = size.get(rt, 0) + 1
    return f'{len(size)} {max(size.values())}' if size else '0 0'
''')

b.choice('다익스트라의 낡은 항목',
         '다익스트라에서 같은 호스트가 힙에 여러 번 들어갈 수 있습니다. 꺼냈을 때 `d > dist[u]` 이면 건너뛰는 이유로 알맞은 것은 무엇일까요?',
         '그 호스트의 거리가 이미 더 작게 정해진 뒤에 남아 있던 항목입니다.',
         ['이미 처리된 호스트의 낡은 항목이라서', '그 호스트가 도착지라 더 볼 필요가 없어서', '지연이 음수인 연결이 섞여 있어서', '힙이 늘 정렬돼 있지는 않아서'], 0,
         '거리가 줄 때마다 새 항목을 넣고 옛 항목은 지우지 않으니(지연 삭제), 옛 항목을 꺼내면 건너뛰어야 같은 일을 되풀이하지 않습니다. 힙은 늘 가장 작은 것을 꺼내 주고, '
         '도착지는 꺼낸 순간 끝내면 되며, 음수 지연은 다익스트라가 다루지 못하는 별개의 문제입니다.')

b.fill('대표끼리 합치기',
       '유니온 파인드에서 연결 `a b` 를 받으면 두 호스트의 **대표**를 찾아, 다르면 한쪽 대표를 다른 쪽 아래에 붙입니다. 빈칸을 고르세요.',
       '호스트 자신이 아니라 대표를 붙여야 합니다.',
       'ra, rb = find(a), find(b)\nif ra != rb:\n    parent[{0}] = rb',
       ['ra', 'a', 'b', 'rb'], [0],
       '`parent[ra] = rb` 로 a 묶음의 대표를 b 묶음의 대표 아래에 붙여야 a 묶음 전체가 합쳐집니다. `parent[a] = rb` 는 a 하나만 옮겨 a 묶음의 나머지가 떨어져 남고, `parent[b]` 나 `parent[rb] = rb` 는 아무것도 합치지 않습니다.')

if __name__ == '__main__':
    preview(b)
