import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1772: 알고리즘 단원 208(최단 경로) 첫 실습 3개. 이론 1324 와 실습 1758 사이.
# 겹침: 1163(지연이 가장 작은 경로)은 빈 코드에서 경로 하나, 1758 은 음수 순환·다음 홉·반값 쿠폰. 여기는 세 알고리즘의 뼈대.
b = SetBuilder(1772, '최단 경로 첫 실습: 다익스트라, 링크 수를 정한 벨만-포드, 플로이드-워셜',
               '최단 경로의 대표 세 가지를 뼈대부터 채웁니다. 힙에서 가장 가까운 곳을 꺼내는 다익스트라, 한 바퀴에 링크 하나씩 늘리는 벨만-포드, 거쳐 갈 곳을 하나씩 허락하는 플로이드-워셜입니다. 핵심 몇 줄만 채우면 됩니다.',
               'linux', '알고리즘', 208, 208, '🌱',
               [{"title": "Wikipedia: Dijkstra's algorithm", "url": "https://en.wikipedia.org/wiki/Dijkstra%27s_algorithm"},
                {"title": "Wikipedia: Floyd–Warshall algorithm", "url": "https://en.wikipedia.org/wiki/Floyd%E2%80%93Warshall_algorithm"}], 1772)
b.use_case = '지연·비용이 붙은 망에서 가장 싼 길을 찾는 코드를 읽고, 조건에 맞는 알고리즘으로 직접 쓸 수 있어요.'

jfn(b, 'dijkstra_first', '다익스트라: 가까운 곳부터 확정하기', 'n, links, start',
    r'''
서버 `0` ~ `n - 1` 이 양방향 링크로 이어져 있습니다. `links` 의 원소는 `[서버, 서버, 지연(ms)]` 입니다.

`start` 에서 각 서버까지의 **가장 작은 지연 합**을 서버 번호 순서로 담은 리스트를 반환하세요. 갈 수 없는 서버는 `-1` 입니다.
''', r'''
1 ≤ `n` ≤ 1,000
0 ≤ `links` 의 길이 ≤ 3,000
1 ≤ 지연 ≤ 100
''',
    [(5, [[0, 1, 4], [0, 2, 1], [2, 1, 2], [1, 3, 5]], 0),
     (2, [], 1)],
    ['- 서버 1: 바로 가면 4, 2 를 거치면 1 + 2 = `3`\n- 서버 2: `1`\n- 서버 3: 3 + 5 = `8`\n- 서버 4: 링크가 없어 `-1`',
     '자기 자신은 `0`, 링크가 없는 서버 0 은 `-1` 입니다.'],
    '`at` 까지의 거리 `d` 가 확정됐으니, `at` 을 거쳐 `to` 로 가면 `d + ms` 입니다. 이것이 지금까지 적어 둔 `best[to]` 보다 작을 때만 고쳐 적고 `heappush(heap, (새 거리, to))` 로 힙에 넣습니다.',
    r'''
def solution(n, links, start):
    near = [[] for _ in range(n)]
    for a, z, ms in links:
        near[a].append((z, ms))
        near[z].append((a, ms))

    best = [inf] * n                   # 지금까지 찾은 가장 작은 지연
    best[start] = 0
    heap = [(0, start)]                # (지연, 서버). 가장 작은 것부터 나온다
    while heap:
        d, at = heappop(heap)
        if d > best[at]:               # 더 좋은 길을 이미 찾은 낡은 항목
            continue
        for to, ms in near[at]:
            #< at 을 거쳐 가는 길이 더 짧으면 best 를 고치고 힙에 넣기 | pass
            if d + ms < best[to]:
                best[to] = d + ms
                heappush(heap, (best[to], to))
            #>
    return [-1 if x == inf else x for x in best]
''', r'''
링크 E 개에 O(E log E). 힙에서 나온 서버는 거리가 확정된다. 지연이 음수가 아니기 때문이다
''',
    r'''
def args(r):
    out = [(1, [], 0), (3, [[0, 1, 9], [0, 1, 2], [1, 2, 1]], 2)]
    for n, m in ((6, 9), (30, 60), (1000, 3000)):
        out.append((n, [[r.randrange(n), r.randrange(n), r.randint(1, 100)] for _ in range(m)], r.randrange(n)))
    return out
''', r'''
def slow(n, links, s):
    INF = 10 ** 9; d = [INF] * n; d[s] = 0; go = True
    while go:
        go = False
        for a, b, w in links:
            for x, y in ((a, b), (b, a)):
                if d[x] + w < d[y]: d[y] = d[x] + w; go = True
    return [-1 if x == INF else x for x in d]
''')

jfn(b, 'k_links_cost', '벨만-포드: 링크를 k 개까지만 쓰기', 'n, links, start, k',
    r'''
한 방향 링크가 `links` 에 `[보내는 곳, 받는 곳, 비용]` 으로 있습니다. 비용은 할인 때문에 **음수**일 수도 있습니다.

`start` 에서 링크를 **많아야 `k` 개** 써서 각 지점에 가는 가장 작은 비용을 지점 번호 순서로 담아 반환하세요. 그 안에 갈 수 없으면 `None` 입니다.
''', r'''
1 ≤ `n` ≤ 100 (지점은 0 ~ n − 1)
0 ≤ `links` 의 길이 ≤ 500
0 ≤ `k` ≤ 50
''',
    [(4, [[0, 1, 5], [1, 2, -3], [0, 2, 4], [2, 3, 1]], 0, 2),
     (3, [[0, 1, 1], [1, 2, 1]], 0, 1)],
    ['- 지점 1: `5`\n- 지점 2: 5 − 3 = `2` (바로 가면 4)\n- 지점 3: 링크 2개로는 0→2→3 의 4 + 1 = `5` 뿐입니다. 0→1→2→3 은 3이지만 링크가 3개입니다.',
     '지점 2 는 링크가 2개 필요해 `None` 입니다.'],
    '한 바퀴에 링크를 하나씩 더 쓰는 셈입니다. 이번 바퀴의 `new` 를 고칠 때 **지난 바퀴의** `cost[a]` 를 읽어야 한 바퀴에 두 칸 나아가는 일이 없습니다. `cost[a]` 가 `inf` 면 더해도 `inf` 라 저절로 고쳐지지 않습니다.',
    r'''
def solution(n, links, start, k):
    cost = [inf] * n
    cost[start] = 0
    for _ in range(k):                 # 한 바퀴에 링크 하나씩 더 쓴다
        new = cost[:]
        for a, z, w in links:
            #< a 까지의 지난 바퀴 비용에 w 를 더한 것이 더 싸면 new[z] 를 고치기 | pass
            if cost[a] + w < new[z]:
                new[z] = cost[a] + w
            #>
        cost = new
    return [None if x == inf else x for x in cost]
''', r'''
O(k x 링크 수). 음수 순환이 없다면 k 를 n - 1 로 두었을 때가 보통의 최단 경로다
다익스트라는 음수 비용에서 틀릴 수 있지만, 이 방법은 음수도 다룬다
''',
    r'''
def args(r):
    out = [(1, [], 0, 3), (2, [[0, 1, -5], [1, 0, 2]], 0, 5), (2, [[0, 1, 3]], 0, 0)]
    for n, m, k in ((4, 7, 3), (6, 12, 4), (100, 500, 50), (100, 150, 9)):
        out.append((n, [[r.randrange(n), r.randrange(n), r.randint(-3, 20)] for _ in range(m)], 0, k))
    return out
''', r'''
def slow(n, links, s, k):
    into = [[] for _ in range(n)]
    for a, b, w in links: into[b].append((a, w))
    memo = {}
    def f(v, j):
        if (v, j) in memo: return memo[v, j]
        c = [0] if v == s else []
        if j:
            for a, w in into[v]:
                x = f(a, j - 1)
                if x is not None: c.append(x + w)
        memo[v, j] = min(c) if c else None
        return memo[v, j]
    return [f(v, k) for v in range(n)]
''')

jfn(b, 'all_pairs_first', '플로이드-워셜: 거쳐 갈 곳을 하나씩 허락하기', 'n, links',
    r'''
사무실 `0` ~ `n - 1` 사이의 양방향 회선이 `links` 에 `[사무실, 사무실, 지연]` 으로 있습니다. 같은 두 곳을 잇는 회선은 많아야 하나입니다.

모든 두 사무실 사이의 가장 작은 지연을 표로 반환하세요. `표[i][j]` 가 i 에서 j 까지의 지연이고, 자기 자신은 `0`, 갈 수 없으면 `-1` 입니다.
''', r'''
1 ≤ `n` ≤ 60
1 ≤ 지연 ≤ 100
''',
    [(3, [[0, 1, 2], [1, 2, 3], [0, 2, 9]]),
     (2, [])],
    ['0 에서 2 로 바로 가면 9 지만, 1 을 거치면 2 + 3 = `5` 입니다. 나머지는 바로 가는 `2` 와 `3` 입니다.',
     '회선이 없어 자기 자신만 `0`, 나머지는 `-1` 입니다.'],
    '바깥 반복의 `k` 는 "이제 k 를 거쳐 가도 된다" 는 뜻입니다. 모든 `i`, `j` 에 대해 지금 값 `d[i][j]` 와 k 를 거치는 값 `d[i][k] + d[k][j]` 중 작은 것을 남기세요.',
    r'''
def solution(n, links):
    d = [[inf] * n for _ in range(n)]
    for i in range(n):
        d[i][i] = 0
    for a, z, ms in links:
        d[a][z] = d[z][a] = ms

    for k in range(n):                 # k 를 거쳐 가도 되게 한다
        #< 모든 i, j 에 대해 k 를 거치는 길이 더 짧으면 d[i][j] 를 고치기 | pass
        for i in range(n):
            for j in range(n):
                if d[i][k] + d[k][j] < d[i][j]:
                    d[i][j] = d[i][k] + d[k][j]
        #>
    return [[-1 if x == inf else x for x in row] for row in d]
''', r'''
O(n^3). k 가 반드시 가장 바깥 반복이어야 한다. 안쪽에 두면 아직 덜 줄어든 값을 쓰게 된다
모든 쌍이 필요하고 n 이 수백 이하일 때 짧고 확실하다
''',
    r'''
def args(r):
    out = [(1, []), (4, [[0, 1, 1], [2, 3, 1]])]
    for n, p in ((5, .5), (12, .25), (30, .08), (60, .1)):
        out.append((n, [[i, j, r.randint(1, 100)] for i in range(n) for j in range(i) if r.random() < p]))
    return out
''', r'''
import heapq
def slow(n, links):
    g = [[] for _ in range(n)]
    for a, b, w in links: g[a].append((b, w)); g[b].append((a, w))
    out = []
    for s in range(n):
        d, h = {}, [(0, s)]
        while h:
            x, v = heapq.heappop(h)
            if v in d: continue
            d[v] = x
            for u, w in g[v]: heapq.heappush(h, (x + w, u))
        out.append([d.get(v, -1) for v in range(n)])
    return out
''')

b.choice('모든 링크가 똑같이 느려지면',
         '점검 때문에 **모든 링크의 지연이 10ms 씩** 늘었습니다. 어제 찾은 가장 빠른 길은 오늘도 가장 빠를까요?',
         '링크 하나짜리 길과 다섯 개짜리 길은 각각 얼마나 늘어날까요?',
         ['바뀔 수 있다. 링크가 많은 길이 더 손해다', '그대로다. 모두 똑같이 늘었다', '그대로다. 합만 10ms 늘어난다', '바뀔 수 있다. 링크가 적은 길이 더 손해다'], 0,
         '링크 1개에 30ms 인 길과 5개에 25ms 인 길이 있었다면 어제는 뒤쪽이 이겼지만, 오늘은 40ms 대 75ms 로 뒤집힙니다. 반면 모든 지연이 **두 배**가 되면 길마다 합도 똑같이 두 배라 순서가 그대로입니다. 음수 비용을 없애려고 모든 링크에 같은 수를 더한 뒤 다익스트라를 쓰면 틀리는 까닭도 이것입니다.')

if __name__ == '__main__':
    preview(b)
