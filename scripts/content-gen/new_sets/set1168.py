import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1168: 알고리즘 단원 136(그래프) 코드 실습 2 — 1163 뒤. 코드 실습만 4개.
# 근거: 2026-12-13 Jiho "진행"(알고리즘 실습 비율 38.9% → 45% 이상, 코드 실습 세트 4개 1166~1169). 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 실습만 있는 세트라 emit 은 --rewrite 로 만든다.
# 겹침: 1163 은 시작 순서(동률 이름순)·한 출발점 최소 홉·다익스트라·묶음 수(유니온 파인드), 1162 는 영향 범위·최소 홉 터미널 실습.
#   여기서는 의존 그래프의 가장 긴 경로(빌드 총시간), 격자 BFS(랙 통로), 격자 영역 세기, 여러 출발점 동시 BFS(K 홉 안 전파)를 다룬다.
# 큰 입력 실측(2026-12-13, etude-linux·1 CPU, 한도 3초)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 조건 전체 약 1.3초, 재귀로 끝나는 시각을 구하는 풀이는 RecursionError, 되풀이 완화는 timeout 30


b = SetBuilder(1168, '그래프로 풀기 2: 빌드 총시간, 랙 통로 최단 거리, 신호 없는 구역, K 홉 안 전파',
               '파이썬 solution 함수를 써서 그래프 문제를 더 풉니다. 의존이 있는 빌드 단계를 동시에 돌릴 때의 총시간(가장 긴 경로), 격자로 그린 데이터센터 통로의 최단 거리(격자 BFS), '
               '신호가 없는 구역의 수와 가장 큰 구역(재귀 없는 영역 채우기), 여러 감염 호스트에서 K 홉 안에 닿는 호스트 수(여러 출발점 BFS)를 구합니다.',
               'linux', '알고리즘', 136, 145, '🗺️',
               [{"title": "Python 문서: collections.deque", "url": "https://docs.python.org/3/library/collections.html#collections.deque"}], 1168)
b.use_case = '파이프라인이 최소 몇 분 걸리는지, 지도에서 몇 칸 걸리는지, 끊긴 구역이 몇 개인지, 장애가 몇 단계 안에 어디까지 번지는지를 크기와 상관없이 계산할 수 있어요.'


fn(b, 'build_time', '빌드 단계를 동시에 돌릴 때 총시간', 'steps',
    r'''
빌드 단계 `steps` 에 `[이름, 걸리는 시간, 먼저 끝나야 하는 단계들]` 이 순서 없이 들어 있습니다. 단계는 앞 단계가 **모두 끝나는 순간** 시작하고, 동시에 몇 개든 돌 수 있습니다.

0에 시작할 때 모든 단계가 끝나는 시각을 반환하세요.
''', r'''
1 ≤ `steps` 의 길이 ≤ 120,000
서로 물려 있는 단계는 없습니다
''',
    [([['lint', 2, []], ['test', 5, ['lint']], ['image', 4, ['lint']], ['scan', 3, ['image']], ['deploy', 1, ['test', 'scan']], ['docs', 6, []]],),
     ([['a', 3, []], ['b', 5, []]],)],
    ['- lint: 0 ~ 2, docs: 0 ~ 6\n- test: 2 ~ 7, image: 2 ~ 6\n- scan: 6 ~ 9\n- deploy: test(7)와 scan(9)이 모두 끝나는 9 ~ 10\n\n가장 늦게 끝나는 시각은 **10** 입니다.',
     '둘은 서로 기다리지 않아 동시에 돕니다. 더 오래 걸리는 쪽이 끝나는 **5** 입니다.'],
    '단계마다 아직 끝나지 않은 앞 단계 수를 세고, 0 인 단계부터 큐에 넣어 차례로 처리하세요. 단계의 시작은 앞 단계들이 끝나는 시각의 최댓값입니다. 재귀로 구하면 12만 단계가 한 줄로 이어진 경우 RecursionError 입니다.',
    r'''
from collections import defaultdict, deque

def solution(steps):
    took = {name: t for name, t, _ in steps}
    waiting = {name: len(before) for name, _, before in steps}
    after = defaultdict(list)
    for name, _, before in steps:
        for b in before:
            after[b].append(name)
    start = {name: 0 for name in took}
    queue = deque(name for name in took if waiting[name] == 0)
    answer = 0
    while queue:
        name = queue.popleft()
        end = start[name] + took[name]
        answer = max(answer, end)
        for n in after[name]:
            start[n] = max(start[n], end)       # 앞 단계 가운데 가장 늦게 끝나는 시각
            waiting[n] -= 1
            if waiting[n] == 0:
                queue.append(n)
    return answer
''', r'''
의존 그래프에서 시간 합이 가장 긴 경로(임계 경로)가 총시간이다. 이 경로의 단계를 줄여야 전체가 빨라진다
위상 순서로 한 번 훑어 O(N + E). 일손이 제한되면(작업자 K 명) 1167 의 대기열 시뮬레이션이 필요하다
''',
    gen=r'''
import random, collections
def gen(r, n, maxdep, maxd):
    names = [f't{i:05d}' for i in range(n)]
    rows = []
    for i, nm in enumerate(names):
        deps = r.sample(names[max(0, i - 40):i], min(i, r.randint(0, maxdep)))
        rows.append(' '.join([nm, str(r.randint(0, maxd))] + deps))
    r.shuffle(rows)
    return '\n'.join(rows) + '\n'
def cases():
    r = random.Random(11681)
    cs = ['', 'a 5\n', 'a 5\nb 3 a\n', 'b 3 a\na 5\nc 4\n', 'a 2\nb 3 a\nc 10 a\nd 1 b c\n', 'a 0\nb 0 a\n', 'x 4\ny 4 x\nz 1 x\nw 2 y z\n']
    cs += [gen(r, 30, 3, 9), gen(r, 3000, 4, 100)]
    return cs
def big():
    r = random.Random(11682)
    n = 120000
    names = [f't{i:06d}' for i in range(n)]
    rows = [f'{names[0]} 3']
    for i in range(1, n):
        deps = [names[i - 1]] + r.sample(names[max(0, i - 30):i], min(i, r.randint(0, 2)))
        rows.append(' '.join([names[i], str(r.randint(0, 9))] + sorted(set(deps))))
    rows.reverse()
    return '\n'.join(rows) + '\n'
''',
    read='([[x.split()[0], int(x.split()[1]), x.split()[2:]] for x in L if x.strip()],)', show='str(r)',
    brute=r'''
import random, collections
def solve(inp):
    rows = [x.split() for x in inp.split('\n') if x.strip()]
    dur = {r[0]: int(r[1]) for r in rows}
    indeg = {n: 0 for n in dur}; out = collections.defaultdict(list)
    for r in rows:
        for d in r[2:]:
            indeg[r[0]] += 1; out[d].append(r[0])
    start = {n: 0 for n in dur}
    q = collections.deque(n for n, k in indeg.items() if k == 0)
    best = 0
    while q:
        n = q.popleft(); f = start[n] + dur[n]; best = max(best, f)
        for m in out[n]:
            start[m] = max(start[m], f); indeg[m] -= 1
            if indeg[m] == 0: q.append(m)
    return str(best)
''')

fn(b, 'rack_maze', '데이터센터 통로의 최단 거리', 'floor',
    r'''
데이터센터 평면도 `floor` 가 문자열 리스트로 주어집니다. `.` 은 통로, `#` 은 지나갈 수 없는 랙, `S` 는 입구, `E` 는 목적지입니다.

상하좌우로 한 칸씩 움직일 때 S 에서 E 까지 **가장 적은 걸음 수**를 반환하세요. 갈 수 없으면 `-1` 입니다.
''', r'''
1 ≤ 가로, 세로 ≤ 601
S 와 E 는 하나씩 있습니다
''',
    [(['S..', '.#.', '.#E'],),
     (['S#E'],)],
    ['오른쪽으로 두 칸, 아래로 두 칸 가면 **4** 걸음에 닿습니다. 아래로 먼저 가면 맨 아랫줄에서 `#` 에 막힙니다.',
     '사이가 랙으로 막혀 있어 **-1** 입니다.'],
    '칸 `(행, 열)` 을 정점으로 보고 BFS 하세요. 큐에서 꺼낸 칸의 상하좌우 중 격자 안이고 `#` 이 아니며 아직 안 간 칸만 거리 +1 로 넣습니다. 모든 길을 깊이 우선으로 훑으며 최소를 고르면 길의 수가 폭발하고, 큰 입력(601×601 지그재그 통로)은 최단 길이가 수천 걸음을 넘어 재귀도 한계를 넘습니다.',
    r'''
from collections import deque

def solution(floor):
    h, w = len(floor), len(floor[0])
    for i in range(h):
        for j in range(w):
            if floor[i][j] == 'S':
                start = (i, j)
    dist = {start: 0}
    queue = deque([start])
    while queue:
        i, j = queue.popleft()
        if floor[i][j] == 'E':
            return dist[(i, j)]
        for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if 0 <= a < h and 0 <= b < w and floor[a][b] != '#' and (a, b) not in dist:
                dist[(a, b)] = dist[(i, j)] + 1
                queue.append((a, b))
    return -1
''', r'''
격자도 그래프다: 칸이 정점, 이웃 칸이 간선. 인접 리스트를 따로 만들지 않고 그때그때 네 방향을 본다
경계 검사(0 <= a < h)를 빼면 파이썬의 음수 인덱스 g[-1] 이 반대쪽 끝을 읽어 벽을 뚫고 지나간다
''',
    gen=r'''
import random, collections
def gen(r, h, w, p):
    g = [['#' if r.random() < p else '.' for _ in range(w)] for _ in range(h)]
    g[0][0] = 'S'; g[h - 1][w - 1] = 'E'
    return '\n'.join(''.join(x) for x in g) + '\n'
def cases():
    r = random.Random(11683)
    cs = ['SE\n', 'S#E\n', 'S.E\n', 'S#\n.E\n', 'S#.\n##.\n..E\n', 'S...\n###.\nE...\n', 'E..\n.#.\n..S\n']
    cs += [gen(r, 8, 8, 0.25), gen(r, 60, 80, 0.3), gen(r, 200, 200, 0.35)]
    return cs
def big():
    r = random.Random(11684)
    h = w = 601
    g = [['#'] * w for _ in range(h)]
    for i in range(0, h, 2):
        for j in range(w): g[i][j] = '.'
    for i in range(1, h, 2):
        g[i][w - 1 if (i // 2) % 2 == 0 else 0] = '.'
        for _ in range(3):
            g[i][r.randrange(1, w - 1)] = '.'
    g[0][0] = 'S'; g[h - 1][w - 1] = 'E'
    return '\n'.join(''.join(x) for x in g) + '\n'
''',
    read='([x.strip() for x in L if x.strip()],)', show='str(r)',
    brute=r'''
import random, collections
def solve(inp):
    g = [x for x in inp.split('\n') if x.strip()]
    h, w = len(g), len(g[0])
    for i in range(h):
        for j in range(w):
            if g[i][j] == 'S': s = (i, j)
            elif g[i][j] == 'E': e = (i, j)
    dist = {s: 0}; q = collections.deque([s])
    while q:
        i, j = q.popleft()
        if (i, j) == e: return str(dist[e])
        for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if 0 <= a < h and 0 <= b < w and g[a][b] != '#' and (a, b) not in dist:
                dist[(a, b)] = dist[(i, j)] + 1; q.append((a, b))
    return '-1'
''')

fn(b, 'dead_zones', '신호가 없는 구역 세기', 'grid',
    r'''
한 층의 무선 신호 지도 `grid` 가 문자열 리스트로 주어집니다. `1` 은 신호가 있는 칸, `0` 은 없는 칸입니다. 상하좌우로 이어진 `0` 칸들을 한 구역으로 봅니다.

`[구역 수, 가장 큰 구역의 칸 수]` 를 반환하세요. `0` 이 하나도 없으면 `[0, 0]` 입니다.
''', r'''
1 ≤ 가로, 세로 ≤ 801
''',
    [(['00111', '01100', '11101'],),
     (['11'],)],
    ['- 왼쪽 위: 1행의 0 두 개와 2행의 0 한 개 → 3칸\n- 오른쪽: 2행의 0 두 개와 3행의 0 한 개 → 3칸\n\n두 구역은 대각선으로도 닿지 않습니다. 구역 2개, 가장 큰 것은 3칸입니다.',
     '0 이 없어 0, 0 입니다.'],
    '격자를 훑다가 아직 안 본 `0` 을 만나면 구역 수를 늘리고, 그 칸에서 **리스트 스택**으로 이어진 `0` 을 모두 채우며(넣을 때 바로 본 것으로 표시) 칸 수를 세세요. 재귀로 채우면 큰 입력(30만 칸 남짓이 뱀처럼 이어진 구역)에서 RecursionError 입니다.',
    r'''
def solution(grid):
    h, w = len(grid), len(grid[0])
    seen = [[False] * w for _ in range(h)]
    count = biggest = 0
    for i in range(h):
        for j in range(w):
            if grid[i][j] == '1' or seen[i][j]:
                continue
            count += 1                  # 새 구역. 이어진 0 을 모두 센다
            size = 0
            stack = [(i, j)]
            seen[i][j] = True
            while stack:
                a, b = stack.pop()
                size += 1
                for c, d in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                    if 0 <= c < h and 0 <= d < w and grid[c][d] == '0' and not seen[c][d]:
                        seen[c][d] = True
                        stack.append((c, d))
            biggest = max(biggest, size)
    return [count, biggest]
''', r'''
영역 채우기(flood fill). 꺼낼 때가 아니라 넣을 때 표시해야 같은 칸이 스택에 여러 번 들어가지 않는다
칸마다 한 번씩만 보아 O(행 × 열)
''',
    gen=r'''
def gen(r, h, w, p):
    return '\n'.join(''.join('0' if r.random() < p else '1' for _ in range(w)) for _ in range(h)) + '\n'
def cases():
    r = random.Random(11685)
    cs = ['', '1\n', '0\n', '010\n', '00\n00\n', '101\n010\n101\n', '0110\n0110\n1001\n', '000\n010\n000\n']
    cs += [gen(r, 10, 10, 0.5), gen(r, 100, 120, 0.45)]
    return cs
def big():
    h = w = 801
    g = [['1'] * w for _ in range(h)]
    for i in range(0, h, 2):
        for j in range(w): g[i][j] = '0'
    for i in range(1, h, 2):
        g[i][w - 1 if (i // 2) % 2 == 0 else 0] = '0'
    for j in range(0, w, 3): g[h - 1][j] = '1'
    return '\n'.join(''.join(x) for x in g) + '\n'
''',
    read='([x.strip() for x in L if x.strip()],)', show='" ".join(map(str, r))',
    brute=r'''
def solve(inp):
    g = [x for x in inp.split('\n') if x.strip()]
    if not g: return '0 0'
    h, w = len(g), len(g[0])
    seen = [[False] * w for _ in range(h)]
    cnt = big = 0
    for i in range(h):
        for j in range(w):
            if g[i][j] == '0' and not seen[i][j]:
                cnt += 1; size = 0; st = [(i, j)]; seen[i][j] = True
                while st:
                    a, b = st.pop(); size += 1
                    for c, d in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                        if 0 <= c < h and 0 <= d < w and g[c][d] == '0' and not seen[c][d]:
                            seen[c][d] = True; st.append((c, d))
                big = max(big, size)
    return f'{cnt} {big}'
def big():
    h = w = 801
    g = [['1'] * w for _ in range(h)]
    for i in range(0, h, 2):
        for j in range(w): g[i][j] = '0'
    for i in range(1, h, 2):
        g[i][w - 1 if (i // 2) % 2 == 0 else 0] = '0'
    for j in range(0, w, 3): g[h - 1][j] = '1'
    return '\n'.join(''.join(x) for x in g) + '\n'
''')

fn(b, 'within_k', 'K 홉 안에 장애가 닿는 호스트', 'links, failed, k',
    r'''
호스트 사이의 연결 `links` 에 `[a, b]` 가 들어 있고 양쪽으로 오갈 수 있습니다. `failed` 는 장애가 난 호스트 목록입니다(같은 이름이 여러 번 나올 수 있음). 장애는 연결을 따라 한 번에 한 칸씩 번집니다.

장애 호스트 가운데 **어느 하나에서든 연결 `k` 개 이내**로 닿는 호스트가 몇 대인지 반환하세요. 장애 호스트 자신도 셉니다.
''', r'''
0 ≤ `links` 의 길이 ≤ 150,000
호스트 수 ≤ 100,000
0 ≤ `failed` 의 길이 ≤ 20,000
0 ≤ `k`
''',
    [([['web1', 'lb'], ['lb', 'web2'], ['web2', 'app1'], ['app1', 'db1'], ['web1', 'jump']], ['web1'], 2),
     ([['a', 'b'], ['b', 'c'], ['x', 'y']], ['a', 'x'], 1)],
    ['web1 에서 번지는 범위입니다.\n\n- 0칸: web1\n- 1칸: lb, jump\n- 2칸: web2\n\napp1 은 3칸이라 빠집니다. 모두 **4** 대입니다.',
     'a 에서 b 까지, x 에서 y 까지 닿습니다. a, b, x, y 로 **4** 대이고 c 는 두 칸이라 빠집니다.'],
    '장애 호스트를 **모두 거리 0 으로 한 큐에 넣고** BFS 를 한 번만 돌리세요(여러 출발점 BFS). 거리가 K 인 호스트에서는 더 펼치지 않습니다. 장애 호스트마다 BFS 를 따로 돌리면 2만 번을 돌려 같은 호스트를 수없이 다시 봅니다.',
    r'''
from collections import defaultdict, deque

def solution(links, failed, k):
    graph = defaultdict(list)
    for a, b in links:
        graph[a].append(b)
        graph[b].append(a)
    dist = {h: 0 for h in failed}       # 장애 호스트를 모두 거리 0 으로 함께 시작한다
    queue = deque(dist)
    while queue:
        u = queue.popleft()
        if dist[u] == k:
            continue
        for v in graph[u]:
            if v not in dist:
                dist[v] = dist[u] + 1
                queue.append(v)
    return len(dist)
''', r'''
출발점을 모두 거리 0 으로 넣으면 '가장 가까운 출발점까지의 거리'가 한 번에 나온다. O(N + M)
같은 출발점이 두 번 나와도 사전 키라 한 번만 들어간다
''',
    gen=r'''
import random, collections
def gen(r, n, m, s, k):
    hs = [f'h{i}' for i in range(n)]
    es = []
    for i in range(1, n):
        es.append((hs[i], hs[r.randrange(max(0, i - 20), i)]))
    while len(es) < m:
        es.append(tuple(r.sample(hs, 2)))
    r.shuffle(es)
    src = r.sample(hs, s)
    return f'{n} {len(es)} {k}\n' + ''.join(f'{a} {b}\n' for a, b in es) + ' '.join(src) + '\n'
def cases():
    r = random.Random(11687)
    cs = ['1 0 0\nh0\n', '3 2 0\nh0 h1\nh1 h2\nh1\n', '3 2 1\nh0 h1\nh1 h2\nh0\n', '4 2 5\nh0 h1\nh2 h3\nh0\n', '5 4 1\nh0 h1\nh1 h2\nh2 h3\nh3 h4\nh0 h4\n',
          '3 1 2\nh0 h1\nh0 h0 h1\n', '2 0 3\nh0 h1\n']
    cs += [gen(r, 40, 50, 3, 2), gen(r, 3000, 4000, 20, 3)]
    return cs
def big():
    # 긴 사슬(가까운 호스트끼리 짧은 연결)의 가운데 3만 개 구간에 장애 2만 개, K=1500.
    # 출발점마다 BFS 하면 2만 번 × 수천 호스트를 다시 보고, 답은 전체(10만)보다 훨씬 작다.
    r = random.Random(11688)
    n = 100000
    es = [(i, i + 1) for i in range(n - 1)] + [(i, i + r.randint(2, 3)) for i in r.sample(range(n - 3), 50000)]
    r.shuffle(es)
    src = r.sample(range(30000, 60000), 20000)
    return f'{n} {len(es)} 1500\n' + ''.join(f'h{a} h{b}\n' for a, b in es) + ' '.join(f'h{x}' for x in src) + '\n'
''',
    read='([x.split() for x in L[1:1+int(t[1])]], (L+[""])[1+int(t[1])].split(), int(t[2]))', show='str(r)',
    brute=r'''
import random, collections
def solve(inp):
    ls = inp.split('\n')
    n, m, k = map(int, ls[0].split())
    g = collections.defaultdict(list)
    for x in ls[1:1 + m]:
        a, b = x.split(); g[a].append(b); g[b].append(a)
    src = ls[1 + m].split()
    dist = {s: 0 for s in src}; q = collections.deque(src)
    while q:
        u = q.popleft()
        if dist[u] == k: continue
        for v in g[u]:
            if v not in dist:
                dist[v] = dist[u] + 1; q.append(v)
    return str(len(dist))
''')

if __name__ == '__main__':
    preview(b)
