import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1806: 알고리즘 단원 136(그래프) 첫 실습 3개. 이론 1162 와 실습 1163 사이.
b = SetBuilder(1806, '그래프 첫 실습: 갈 수 있는 곳 모두 가기, 몇 걸음인지 적기, 표에서 섬 세기',
               '그래프 문제의 뼈대인 탐색을 핵심 줄만 채워 직접 만듭니다. 이웃 목록을 만들어 갈 수 있는 곳을 모두 돌고, 가까운 곳부터 돌며 걸음 수를 적고, 표의 칸을 점으로 보고 덩어리를 셉니다.',
               'linux', '알고리즘', 136, 136, '🌱',
               [{"title": "Wikipedia: Breadth-first search", "url": "https://en.wikipedia.org/wiki/Breadth-first_search"},
                {"title": "Wikipedia: Depth-first search", "url": "https://en.wikipedia.org/wiki/Depth-first_search"}], 1806)
b.use_case = '연결 관계가 있는 것이라면 서비스든 도로든 표의 칸이든 빠짐없이, 두 번 가지 않고 도는 코드를 쓸 수 있어요.'

jfn(b, 'reach_all', '여기서 갈 수 있는 서버', 'n, links, start',
    r'''
서버가 0 번부터 `n - 1` 번까지 있고 `links` 의 `[a, b]` 는 두 서버가 **양쪽으로** 이어졌다는 뜻입니다.

`start` 에서 링크를 따라 갈 수 있는 서버(자신도 포함)의 번호를 작은 것부터 담아 반환하세요.
''', r'''
1 ≤ `n` ≤ 50,000, 0 ≤ `links` 의 길이 ≤ 100,000
0 ≤ `start` < n
''',
    [(5, [[0, 1], [1, 2], [3, 4]], 2),
     (2, [], 1)],
    ['2 → 1 → 0 으로 이어지고 3, 4 는 떨어져 있어 `[0, 1, 2]` 입니다.',
     '링크가 없어 자기 자신뿐입니다.'],
    '가 볼 곳을 스택에 넣고 하나씩 꺼내 이웃을 봅니다. **넣을 때 바로** 방문 표시를 해야 같은 곳이 여러 번 들어가지 않습니다. 표시가 없으면 0 과 1 사이를 끝없이 오갑니다.',
    r'''
def solution(n, links, start):
    near = [[] for _ in range(n)]           # near[i]: i 와 이어진 서버들
    for a, b in links:
        near[a].append(b)
        near[b].append(a)

    seen = [False] * n
    seen[start] = True
    stack = [start]
    while stack:
        now = stack.pop()
        for other in near[now]:
            #< 처음 보는 이웃이면 표시하고 스택에 넣기 | pass
            if not seen[other]:
                seen[other] = True
                stack.append(other)
            #>
    return [i for i in range(n) if seen[i]]
''', r'''
O(서버 수 + 링크 수). 서버는 한 번씩 꺼내고, 링크는 양쪽에서 한 번씩 본다
스택을 큐로 바꿔도 갈 수 있는 곳은 같다. 가는 순서만 다르다
''',
    r'''
def args(r): return [(1, [], 0), (3, [[0, 1], [1, 2], [2, 0]], 1)] + [(n, [r.sample(range(n), 2) for _ in range(m)], r.randrange(n)) for n, m in ((4, 2), (7, 5), (12, 9), (60, 45), (200, 180))]
''', r'''
def slow(n, links, s):
    ok = [i == s for i in range(n)]
    for _ in range(n):
        for a, b in links:
            if ok[a] or ok[b]: ok[a] = ok[b] = True
    return [i for i in range(n) if ok[i]]
''')

jfn(b, 'hop_counts', '서버마다 몇 걸음인가', 'n, links, start',
    r'''
서버가 0 번부터 `n - 1` 번까지 있고 `links` 의 `[a, b]` 는 두 서버가 **양쪽으로** 이어졌다는 뜻입니다.

`start` 에서 서버마다 **가장 적게 몇 번** 건너가면 되는지를 번호 순서로 담아 반환하세요. 갈 수 없으면 -1 입니다.
''', r'''
1 ≤ `n` ≤ 50,000, 0 ≤ `links` 의 길이 ≤ 100,000
0 ≤ `start` < n
''',
    [(5, [[0, 1], [1, 2], [0, 2], [2, 3]], 0),
     (2, [], 0)],
    ['자신은 0, 1 과 2 는 바로 이어져 1, 3 은 2 를 거쳐 2 입니다. 4 는 갈 수 없어 `-1` 입니다.',
     '1 번은 갈 수 없습니다.'],
    '큐는 먼저 넣은 것부터 꺼내니 **0 걸음, 1 걸음, 2 걸음** 순서로 나옵니다. 그래서 어떤 서버를 처음 만났을 때의 걸음 수가 가장 적은 수입니다. 이웃의 걸음 수는 지금 서버의 걸음 수 + 1 이고, -1 이면 아직 안 간 곳입니다.',
    r'''
def solution(n, links, start):
    near = [[] for _ in range(n)]
    for a, b in links:
        near[a].append(b)
        near[b].append(a)

    steps = [-1] * n                        # -1 이면 아직 가지 않은 곳
    steps[start] = 0
    queue = deque([start])
    while queue:
        now = queue.popleft()
        for other in near[now]:
            #< 처음 가는 이웃이면 걸음 수를 적고 큐에 넣기 | pass
            if steps[other] == -1:
                steps[other] = steps[now] + 1
                queue.append(other)
            #>
    return steps
''', r'''
O(서버 수 + 링크 수). popleft 를 pop 으로 바꾸면(스택) 돌아가는 길의 걸음 수가 적힐 수 있다
링크마다 걸리는 시간이 다르면 이 방법은 틀린다. 그때는 다익스트라를 쓴다
''',
    r'''
def args(r): return [(1, [], 0), (4, [[0, 1], [1, 2], [2, 3], [3, 0]], 1)] + [(n, [r.sample(range(n), 2) for _ in range(m)], r.randrange(n)) for n, m in ((5, 5), (8, 9), (15, 20), (60, 80), (200, 260))]
''', r'''
def slow(n, links, s):
    d = [0 if i == s else n for i in range(n)]
    for _ in range(n):
        for a, b in links: d[a] = min(d[a], d[b] + 1); d[b] = min(d[b], d[a] + 1)
    return [x if x < n else -1 for x in d]
''')

jfn(b, 'count_islands', '표에서 이어진 덩어리 세기', 'grid',
    r'''
서버실 도면 `grid` 에서 `1` 은 장비가 있는 칸, `0` 은 빈 칸입니다. **위, 아래, 왼쪽, 오른쪽**으로 붙은 장비 칸은 한 덩어리입니다.

덩어리의 수를 반환하세요. 대각선으로만 닿은 것은 다른 덩어리입니다.
''', r'''
1 ≤ 줄 수, 칸 수 ≤ 300
''',
    [([[1, 1, 0], [0, 0, 1], [1, 0, 1]],),
     ([[0]],)],
    ['왼쪽 위 둘, 오른쪽의 세로 둘, 왼쪽 아래 하나로 `3` 입니다.',
     '장비가 없어 `0` 입니다.'],
    '표를 훑다가 **아직 표시하지 않은 장비 칸**을 만나면 새 덩어리입니다. 하나 세고, 거기서 이어진 칸을 모두 돌며 표시해 다시 세지 않게 합니다. 표시는 칸을 0 으로 지우는 것으로 해도 됩니다. 표 밖으로 나가지 않는지 먼저 확인하세요.',
    r'''
def solution(grid):
    h, w = len(grid), len(grid[0])
    count = 0
    for r in range(h):
        for c in range(w):
            if grid[r][c] == 0:
                continue
            count += 1                      # 새 덩어리. 이어진 칸을 모두 지운다
            grid[r][c] = 0
            stack = [(r, c)]
            while stack:
                y, x = stack.pop()
                for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                    #< 표 안에 있는 장비 칸이면 0 으로 지우고 스택에 넣기 | pass
                    if 0 <= ny < h and 0 <= nx < w and grid[ny][nx] == 1:
                        grid[ny][nx] = 0
                        stack.append((ny, nx))
                    #>
    return count
''', r'''
O(칸의 수). 칸이 점이고 붙어 있는 것이 링크인 그래프라, 이웃 목록을 따로 만들 필요가 없다
파이썬에서 0 <= ny 를 빼면 -1 번 칸, 곧 반대쪽 끝을 읽어 조용히 틀린다
''',
    r'''
def args(r): return [([[1]],), ([[1, 0, 1]],), ([[1], [1]],), ([[1, 0], [0, 1]],), ([[1, 1, 1], [1, 0, 1], [1, 1, 1]],)] + [([[int(r.random() < q) for _ in range(w)] for _ in range(h)],) for h, w, q in ((4, 5, .5), (6, 6, .6), (10, 12, .45), (20, 20, .6))]
''', r'''
def slow(g):
    h, w = len(g), len(g[0]); name = [[(i, j) if g[i][j] else None for j in range(w)] for i in range(h)]; moved = True
    while moved:
        moved = False
        for i in range(h):
            for j in range(w):
                for a, b in ((i + 1, j), (i, j + 1)):
                    if a < h and b < w and g[i][j] and g[a][b] and name[i][j] != name[a][b]: name[i][j] = name[a][b] = min(name[i][j], name[a][b]); moved = True
    return len({x for row in name for x in row if x})
''')

b.choice('생각해 보기: 여섯 다리만 건너면',
         '사람마다 친구가 100명이고 친구끼리 겹치지 않는다고 합시다. 친구의 친구를 따라가면 **몇 다리** 만에 80억 명을 넘을까요?',
         '1다리에 100명, 2다리에 1만 명입니다.',
         ['5다리', '50다리', '500다리', '8,000만 다리'], 0,
         '100 의 5제곱은 100억입니다. 한 걸음마다 100배씩 늘어나니 몇 걸음이면 모두에게 닿습니다. 반대로 말하면 너비 우선 탐색은 **몇 걸음만 가도 큐가 폭발**합니다. 6다리 떨어진 두 사람을 잇는 길을 찾을 때 한쪽에서만 가면 1조 명을 보지만, 양쪽에서 3다리씩 가면 200만 명이면 만납니다. 지수로 늘어나는 것은 깊이를 반으로 나누는 것만으로도 엄청나게 줄어듭니다. 실제로는 친구가 많이 겹쳐 이보다 느리게 늘어납니다.')

if __name__ == '__main__':
    preview(b)
