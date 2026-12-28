import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1788: 알고리즘 단원 208(최단 경로) 대표 유형. 1772 뒤, 1758 앞.
# 겹침: 1306 은 홉 수가 가장 적은 길의 개수(BFS), 여기는 지연이 다른 길의 개수. 1180 은 0/1 비용 이론.
b = SetBuilder(1788, '최단 경로 대표 유형: 늦지 않게 퍼지기, 길의 가짓수, 벽을 적게 부수기, 가까운 이웃이 적은 곳',
               '최단 경로를 한 번 구한 뒤 무엇을 더 할 수 있는지 봅니다. 신호가 모두에게 닿는 시각, 가장 빠른 길이 몇 갈래인지, 벽을 가장 적게 부수며 지나는 길, 모든 쌍의 거리로 외딴 거점 찾기를 풉니다.',
               'linux', '알고리즘', 208, 208, '🗺️',
               [{"title": "Wikipedia: Shortest path problem", "url": "https://en.wikipedia.org/wiki/Shortest_path_problem"},
                {"title": "Python docs: heapq", "url": "https://docs.python.org/3/library/heapq.html"}], 1788)
b.use_case = '장애 전파 시각, 우회로가 있는지, 비용이 드는 구간을 적게 지나는 길을 하나의 틀로 계산할 수 있어요.'

b.choice('도착지가 여러 곳이면',
         '지점 1만 곳에서 **본사 한 곳까지**의 가장 빠른 길을 모두 알고 싶습니다. 회선은 한 방향이고 방향마다 지연이 다릅니다. 다익스트라를 몇 번 돌리면 될까요?',
         '본사에서 거꾸로 거슬러 올라간다고 생각해 보세요.',
         ['1번. 화살표를 뒤집어 본사에서 돌린다', '1만 번. 지점마다 한 번씩 돌린다', '2번. 가는 길과 오는 길을 따로 돌린다', '1번. 본사에서 그대로 돌리면 된다'], 0,
         '다익스트라는 **한 출발점에서 모든 곳까지**를 한 번에 줍니다. 화살표를 모두 뒤집으면 "모든 곳에서 본사로" 가 "본사에서 모든 곳으로" 로 바뀝니다. 뒤집지 않고 본사에서 돌리면 본사에서 **나가는** 지연을 재게 됩니다. 문제를 바꾸지 않고 그래프를 바꾸는 요령입니다.')

jfn(b, 'spread_time', '신호가 모두에게 닿는 시각', 'n, links, start',
    r'''
서버 `0` ~ `n - 1` 사이의 한 방향 링크가 `links` 에 `[보내는 곳, 받는 곳, 걸리는 시간]` 으로 있습니다. `start` 에서 시각 0 에 신호를 보내면, 받은 서버는 곧바로 모든 링크로 다시 보냅니다.

**모든 서버가 신호를 받는 가장 이른 시각**을 반환하세요. 끝내 받지 못하는 서버가 있으면 `-1` 입니다.
''', r'''
1 ≤ `n` ≤ 20,000
0 ≤ `links` 의 길이 ≤ 100,000
0 ≤ 걸리는 시간 ≤ 10,000
''',
    [(4, [[1, 0, 1], [1, 2, 1], [2, 3, 1], [0, 3, 5]], 1),
     (2, [[0, 1, 3]], 1)],
    ['0 과 2 가 시각 1, 3 이 1 + 1 = 2 에 받습니다. 마지막이 `2` 입니다.',
     '1 에서 0 으로 가는 링크가 없어 `-1` 입니다.'],
    '서버마다 신호가 처음 닿는 시각이 곧 `start` 에서의 최단 거리입니다. 그중 **가장 큰 값**이 답입니다. 한 곳이라도 닿지 않았는지는 따로 확인하세요.',
    r'''
def solution(n, links, start):
    near = [[] for _ in range(n)]
    for a, b, t in links:
        near[a].append((b, t))
    done = {}                               # 서버 -> 처음 받은 시각
    heap = [(0, start)]
    while heap:
        t, at = heappop(heap)
        if at in done:
            continue
        done[at] = t
        for to, more in near[at]:
            if to not in done:
                heappush(heap, (t + more, to))
    return max(done.values()) if len(done) == n else -1
''', r'''
O(링크 수 x log). 걸리는 시간이 음수가 아니라 먼저 나온 시각이 가장 이르다
''',
    r'''
def args(r):
    out = [(1, [], 0), (3, [[0, 1, 0], [1, 2, 0]], 0)]
    for n, m in ((5, 12), (7, 20), (40, 200), (300, 3000), (60, 90)): out.append((n, [[r.randrange(n), r.randrange(n), r.randint(0, 50)] for _ in range(m)], r.randrange(n)))
    return out
''', r'''
def slow(n, links, s):
    d = [10 ** 12] * n; d[s] = 0
    for _ in range(n):
        go = False
        for a, b, w in links:
            if d[a] + w < d[b]: d[b] = d[a] + w; go = True
        if not go: break
    return -1 if max(d) == 10 ** 12 else max(d)
''', r'''
def big_args(r):
    n = 20000; e = [[i, i + 1, 1] for i in range(n - 1)] + [[a, r.randrange(a, n), 10000] for a in (r.randrange(n) for _ in range(80000))]
    return (n, e[::-1], 0)
''')

jfn(b, 'fastest_ways', '가장 빠른 길은 몇 갈래인가', 'n, links',
    r'''
거점 `0` ~ `n - 1` 사이의 양방향 회선이 `links` 에 `[거점, 거점, 지연]` 으로 있습니다. 두 거점을 바로 잇는 회선은 많아야 하나입니다.

거점 0 에서 `n - 1` 까지 **지연 합이 가장 작은 길이 몇 가지**인지, 10억 7(`1000000007`)로 나눈 나머지를 반환하세요. 갈 수 없으면 `0` 입니다.
''', r'''
1 ≤ `n` ≤ 10,000
0 ≤ `links` 의 길이 ≤ 50,000
1 ≤ 지연 ≤ 1,000
''',
    [(4, [[0, 1, 2], [0, 2, 1], [2, 1, 1], [1, 3, 3], [2, 3, 4]]),
     (3, [[0, 1, 1]])],
    ['가장 작은 합은 5 입니다. 0→1→3, 0→2→3, 0→2→1→3 이 모두 5 라 `3` 입니다.',
     '거점 2 로 갈 수 없어 `0` 입니다.'],
    '거리와 함께 **그 거리로 오는 길의 수**를 적습니다. 더 짧은 길을 찾으면 길의 수를 새로 바꾸고, **같은 거리**면 더합니다. 지연이 1 이상이라 거점이 힙에서 나올 때는 그 거점의 길의 수가 이미 다 모여 있습니다.',
    r'''
def solution(n, links):
    near = [[] for _ in range(n)]
    for a, b, w in links:
        near[a].append((b, w))
        near[b].append((a, w))
    best = [inf] * n
    ways = [0] * n
    best[0], ways[0] = 0, 1
    heap = [(0, 0)]
    while heap:
        d, at = heappop(heap)
        if d > best[at]:
            continue
        for to, w in near[at]:
            if d + w < best[to]:            # 더 짧은 길: 지금까지의 수는 버린다
                best[to] = d + w
                ways[to] = ways[at]
                heappush(heap, (d + w, to))
            elif d + w == best[to]:         # 똑같이 짧은 길: 더한다
                ways[to] = (ways[to] + ways[at]) % 1000000007
    return ways[n - 1]
''', r'''
O(회선 수 x log). 길의 수는 거점 60개만 거쳐도 2^30 을 넘을 수 있어, 길을 하나씩 세면 끝나지 않는다
지연 0 인 회선이 있으면 이 방법은 틀릴 수 있다. 나온 뒤에 같은 거리의 길이 더 들어올 수 있기 때문이다
''',
    r'''
def args(r):
    def f(n, p, h): return (n, [[i, j, r.randint(1, h)] for i in range(n) for j in range(i) if r.random() < p])
    def far(n): return (n, [[i, j, i - j + (r.random() < .2)] for i in range(n) for j in range(max(0, i - 3), i)])   # 어느 길로 가도 거의 같은 거리
    return [(1, []), (2, [[1, 0, 5]]), (3, [[0, 1, 1]]), f(5, .8, 2), f(9, .3, 1), f(9, .4, 2), f(10, .3, 2), f(10, .25, 3), far(6), far(9), far(11)]
''', r'''
def slow(n, links):
    g = [[] for _ in range(n)]
    for a, b, w in links: g[a].append((b, w)); g[b].append((a, w))
    best, c = 10 ** 9, 0
    def go(v, seen, d):
        nonlocal best, c
        if d > best: return
        if v == n - 1:
            if d < best: best, c = d, 0
            c += 1; return
        for u, w in g[v]:
            if not seen >> u & 1: go(u, seen | 1 << u, d + w)
    go(0, 1, 0)
    return c % 1000000007
''', r'''
def big_args(r):
    e, n = [], 9999                       # 0-1,2-3-4,5-6 … 마름모 사슬: 길이 2^3333 가지
    for i in range(0, n - 1, 3): e += [[i, i + 1, 1], [i, i + 2, 1], [i + 1, i + 3, 1], [i + 2, i + 3, 1]]
    return (n + 1, [x for x in e if max(x[:2]) <= n])
''')

b.choice('목적지를 꺼냈을 때 멈춰도 될까',
         '링크는 A→B 가 10, A→C 가 3, C→B 가 3 입니다. 다익스트라로 A 에서 B 까지만 알고 싶습니다. B 를 힙에 **넣을 때** 멈추는 것과 힙에서 **꺼낼 때** 멈추는 것 중 맞는 것은 무엇인가요?',
         'A 를 꺼내 이웃을 넣는 순간 B 는 얼마로 힙에 들어가나요? 진짜 답은 얼마인가요?',
         ['꺼낼 때만 맞다', '넣을 때만 맞다', '둘 다 맞다', '둘 다 틀려서 끝까지 돌아야 한다'], 0,
         'A 를 꺼내자마자 B 가 10 으로 들어가지만 진짜 답은 C 를 거친 3 + 3 = 6 입니다. 힙에서 나왔다는 것은 **남은 모든 길이 이보다 짧지 않다**는 뜻이라 그때는 확정입니다. 너비 우선 탐색(모든 비용이 1)에서는 넣을 때 이미 확정이라, 그 버릇대로 다익스트라를 쓰면 틀립니다.')

jfn(b, 'fewest_walls', '벽을 가장 적게 부수고 지나기', 'grid',
    r'''
창고 평면도가 `grid` 에 있습니다. `.` 은 빈 칸, `#` 은 벽입니다. 왼쪽 위 칸에서 오른쪽 아래 칸까지 위아래·양옆으로 한 칸씩 옮겨 가며 케이블을 놓습니다. 벽 칸을 지나려면 그 벽을 부숴야 합니다.

**부수는 벽 수의 최솟값**을 반환하세요. 시작 칸과 끝 칸은 비어 있습니다.
''', r'''
1 ≤ 줄 수, 칸 수 ≤ 300
''',
    [(['.#.', '##.', '...'],),
     (['..', '#.'],)],
    ['오른쪽 위로 가려면 (0, 1) 의 벽 하나만 부수고 끝줄로 내려오면 됩니다. 아래로 가도 벽 하나라 `1` 입니다.',
     '빈 칸만 지나갈 수 있어 `0` 입니다.'],
    '빈 칸으로 가는 비용은 0, 벽 칸으로 가는 비용은 1 입니다. 비용이 0 과 1 뿐이면 힙 대신 **덱**이면 됩니다. 비용 0 인 이웃은 덱의 **앞**에, 1 인 이웃은 **뒤**에 넣으면 덱 속이 늘 비용 순서로 놓입니다.',
    r'''
def solution(grid):
    rows, cols = len(grid), len(grid[0])
    best = [[inf] * cols for _ in range(rows)]
    best[0][0] = 0
    todo = deque([(0, 0)])
    while todo:
        r, c = todo.popleft()
        for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
            if 0 <= nr < rows and 0 <= nc < cols:
                wall = grid[nr][nc] == '#'
                if best[r][c] + wall < best[nr][nc]:
                    best[nr][nc] = best[r][c] + wall
                    if wall:
                        todo.append((nr, nc))
                    else:
                        todo.appendleft((nr, nc))
    return best[-1][-1]
''', r'''
O(칸 수). 다익스트라로 풀어도 맞고, 덱을 쓰면 log 가 빠진다
"공짜 이동과 돈 드는 이동" 이 섞인 문제에 두루 쓴다. 예를 들면 방향을 바꿀 때만 비용이 드는 길 찾기
''',
    r'''
def mk(r, n, m, p):
    g = [['#' if r.random() < p else '.' for _ in range(m)] for _ in range(n)]; g[0][0] = g[-1][-1] = '.'
    return ([''.join(x) for x in g],)
def args(r): return [(['.'],), (['.###.'],), mk(r, 3, 4, .6), mk(r, 5, 5, .6), mk(r, 6, 9, .7), mk(r, 12, 12, .5), mk(r, 30, 30, .6), mk(r, 60, 50, .45)]
''', r'''
def slow(g):
    n, m = len(g), len(g[0]); d = [[10 ** 9] * m for _ in range(n)]; d[0][0] = 0; go = True
    while go:
        go = False
        for r in range(n - 1, -1, -1):
            for c in range(m - 1, -1, -1):
                for a, b in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
                    if 0 <= a < n and 0 <= b < m and d[a][b] + (g[r][c] == '#') < d[r][c]: d[r][c] = d[a][b] + (g[r][c] == '#'); go = True
    return d[-1][-1]
''', r'''
def big_args(r): return mk(r, 300, 300, .5)
''')

jfn(b, 'quiet_site', '가까운 이웃이 가장 적은 거점', 'n, links, limit',
    r'''
거점 `0` ~ `n - 1` 사이의 양방향 도로가 `links` 에 `[거점, 거점, 거리]` 로 있습니다. 백업 센터는 **가는 거리 합이 `limit` 이하인 다른 거점이 가장 적은 곳**에 두려 합니다.

그런 거점의 번호를 반환하세요. 여럿이면 **번호가 가장 큰 것**입니다.
''', r'''
1 ≤ `n` ≤ 80
1 ≤ 거리 ≤ 10,000, 0 ≤ `limit` ≤ 10,000
''',
    [(4, [[0, 1, 3], [1, 2, 1], [1, 3, 4], [2, 3, 1]], 4),
     (2, [], 5)],
    ['0 에서 4 이하는 1, 2 로 둘, 1 에서는 0, 2, 3 으로 셋, 2 에서도 셋, 3 에서는 1(2 를 거쳐 2)과 2 로 둘입니다. 둘인 0 과 3 중 큰 `3` 입니다.',
     '둘 다 0곳이라 번호가 큰 `1` 입니다.'],
    '모든 두 거점의 거리가 필요합니다. 거점이 80개뿐이니 세 겹 반복인 플로이드-워셜이 가장 짧습니다. 그다음 거점마다 limit 이하인 상대의 수를 세고, 번호 순서로 보며 "지금까지의 최소 **이하**" 면 바꾸면 동점 규칙도 맞습니다.',
    r'''
def solution(n, links, limit):
    d = [[inf] * n for _ in range(n)]
    for i in range(n):
        d[i][i] = 0
    for a, b, w in links:
        d[a][b] = d[b][a] = min(d[a][b], w)
    for k in range(n):
        for i in range(n):
            for j in range(n):
                if d[i][k] + d[k][j] < d[i][j]:
                    d[i][j] = d[i][k] + d[k][j]
    fewest, answer = inf, -1
    for i in range(n):
        count = sum(x <= limit for x in d[i]) - 1      # 자기 자신은 뺀다
        if count <= fewest:                            # 같으면 큰 번호
            fewest, answer = count, i
    return answer
''', r'''
O(n^3). 80이면 51만 번쯤이라 넉넉하다. 거점이 수천이면 거점마다 다익스트라를 돌린다
''',
    r'''
def args(r):
    out = [(1, [], 0), (3, [[0, 1, 2], [0, 1, 1], [1, 2, 9]], 1)]
    for n, p, t in ((5, .5, 9), (8, .4, 12), (20, .15, 25), (80, .05, 40), (80, .3, 15)):
        out.append((n, [[i, j, r.randint(1, 20)] for i in range(n) for j in range(i) if r.random() < p], t))
    return out
''', r'''
import heapq
def slow(n, links, t):
    g = [[] for _ in range(n)]
    for a, b, w in links: g[a].append((b, w)); g[b].append((a, w))
    c = []
    for s in range(n):
        d, h = {}, [(0, s)]
        while h:
            x, v = heapq.heappop(h)
            if v in d or x > t: continue
            d[v] = x
            for u, w in g[v]: heapq.heappush(h, (x + w, u))
        c.append((len(d), -s))
    return -min(c)[1]
''')

b.choice('길이 끊겨도 괜찮은지',
         '본사에서 데이터센터까지 가장 빠른 길이 **3가지**라고 나왔습니다. 그럼 어느 회선 하나가 끊겨도 똑같이 빠른 길이 남는다고 말할 수 있을까요?',
         '세 길이 마지막에 모두 같은 회선을 지난다면 어떨까요?',
         ['말할 수 없다. 함께 지나는 회선이 있을 수 있다', '말할 수 있다. 두 가지가 늘 남아 있다', '말할 수 있다. 길마다 회선이 모두 다르다', '말할 수 없다. 지연이 바뀌면 길이 모두 없어진다'], 0,
         '길의 **가짓수**와 **겹치지 않는 길의 수**는 다릅니다. 세 길이 데이터센터 앞의 회선 하나를 함께 쓰면 그것이 끊기는 순간 셋 다 사라집니다. 정말 여유가 있는지 보려면 서로 회선을 나누지 않는 길이 몇 개인지(최대 유량)나 끊기면 나뉘는 회선(다리)을 봐야 합니다. 이중화를 했다고 믿은 망이 한 번에 멈추는 흔한 까닭입니다.')

if __name__ == '__main__':
    preview(b)
