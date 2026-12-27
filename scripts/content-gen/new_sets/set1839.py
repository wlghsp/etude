import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1839: 코딩 인터뷰 단원 228. 시간 제한 세트라 풀이는 맞히거나 마친 뒤에 보인다. docs/specs/spec_coding_interview.md
b = SetBuilder(1839, '코딩 테스트 2 (2시간, 4문제)',
               '2시간 동안 네 문제를 힌트 없이 풉니다. 이번에는 어려운 차례대로 놓이지 않았습니다. 먼저 네 문제를 모두 읽고 풀 차례를 스스로 정하세요. 맞히거나 마치면 풀이가 열립니다.',
               'linux', '코딩 인터뷰', 228, 1043, '📝',
               [{"title": "Python 문서: 자료 구조", "url": "https://docs.python.org/ko/3/tutorial/datastructures.html"}], 1839)
b.time_limit = 120 * 60
b.use_case = '겉모습이 낯선 요구에서도 아는 문제를 찾아내고, 한 문제에 붙잡히지 않고 다음으로 넘어갈 때를 정할 수 있어요.'

jfn(b, 'join_islands', '두 섬을 잇는 가장 짧은 다리', 'sea',
    r'''
지도 `sea` 에 섬이 **딱 두 개** 있습니다. `1` 은 땅, `0` 은 바다이고, 상하좌우로 이어진 땅이 한 섬입니다.

바다를 메워 두 섬을 상하좌우로 이으려고 합니다. 메워야 하는 칸은 **가장 적게** 몇 칸인가요?
''', r'''
2 ≤ 세로, 가로 ≤ 300
''',
    [([[1, 1, 0, 0], [0, 0, 0, 0], [0, 0, 0, 1]],),
     ([[1, 0], [0, 1]],)],
    ['`(0, 1)` 에서 `(2, 3)` 까지 가려면 사이의 3 칸을 메워야 합니다.',
     '비스듬히 맞닿은 것은 이어진 것이 아니라서 한 칸을 메웁니다.'],
    '한 섬을 통째로 출발점으로 삼고 한 걸음씩 넓혀 가면 어떨까요?',
    r'''
def solution(sea):
    height, width = len(sea), len(sea[0])

    def around(r, c):
        for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if 0 <= nr < height and 0 <= nc < width:
                yield nr, nc

    start = next((r, c) for r in range(height) for c in range(width) if sea[r][c])
    island, stack = {start}, [start]              # 첫 섬의 모든 칸
    while stack:
        for spot in around(*stack.pop()):
            if sea[spot[0]][spot[1]] and spot not in island:
                island.add(spot)
                stack.append(spot)

    filled = {spot: 0 for spot in island}         # 여기까지 메운 칸 수
    queue = deque(island)
    while queue:
        spot = queue.popleft()
        for near in around(*spot):
            if near in filled:
                continue
            if sea[near[0]][near[1]]:             # 첫 섬이 아닌 땅이니 다른 섬이다
                return filled[spot]
            filled[near] = filled[spot] + 1
            queue.append(near)
''', r'''
시간 O(칸 수), 메모리 O(칸 수)
시험에서라면
- 두 일로 나눈다. 섬 하나를 찾아 모두 표시하기, 그 섬에서 한 걸음씩 넓히기. 둘 다 아는 일이다
- 출발점이 여럿인 너비 우선 탐색은 처음에 큐에 모두 넣으면 끝이다
- 섬의 칸끼리 모두 견주어도 답은 맞지만, 칸이 4만 개씩이면 16억 번이다
- 섬을 재귀로 찾으면 큰 섬에서 파이썬의 재귀 한도에 걸린다
''',
    r'''
def grow(r, h, w, y, x, n, ban):
    s = {(y, x)}
    for _ in range(n * 6):
        if len(s) >= n: break
        a, b = r.choice(sorted(s)); a, b = r.choice([(a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)])
        if 0 <= a < h and 0 <= b < w and (a, b) not in ban: s.add((a, b))
    return s
def mk(r, h, w, n, m):
    p = grow(r, h, w, r.randrange(h), r.randrange(w // 3 + 1), n, set()); ban = p | {(a + i, b + j) for a, b in p for i, j in ((0, 1), (1, 0), (0, -1), (-1, 0))}
    free = [(y, x) for y in range(h) for x in range(w) if (y, x) not in ban]; q = grow(r, h, w, *r.choice(free), m, ban)
    return ([[int((y, x) in p or (y, x) in q) for x in range(w)] for y in range(h)],)
def args(r): return [([[1, 1, 1], [1, 0, 1], [1, 0, 0], [1, 0, 1]],), ([[1, 0, 1], [0, 0, 0]],), ([[0, 1], [0, 0], [0, 0], [1, 0]],)] + [mk(r, *x) for x in ((5, 6, 3, 3), (6, 8, 6, 5), (8, 8, 5, 10), (15, 20, 30, 20), (25, 25, 60, 60), (30, 40, 40, 80))]
''', r'''
def slow(g):
    land = [(y, x) for y, l in enumerate(g) for x, v in enumerate(l) if v]; one = {land[0]}; go = True
    while go:
        new = {(a, b) for y, x in one for a, b in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)) if 0 <= a < len(g) and 0 <= b < len(g[0]) and g[a][b]} - one
        one |= new; go = bool(new)
    two = [p for p in land if p not in one]
    return min(abs(a - c) + abs(b - d) - 1 for a, b in one for c, d in two)
''', r'''
def big_args(r): return ([[int(x < 140 or x >= 160) for x in range(300)] for _ in range(300)],)
''')

jfn(b, 'sit_together', '둥근 식탁에서 모여 앉기', 'table',
    r'''
둥근 식탁의 자리가 `table` 에 있습니다. `1` 은 사람이 앉은 자리, `0` 은 빈자리입니다. 마지막 자리 옆은 첫 자리입니다.

한 사람을 아무 빈자리로 옮기는 것을 한 번으로 칩니다. 모든 사람이 **빈자리 없이 이어 앉게** 하려면 가장 적게 몇 번 옮겨야 하나요?
''', r'''
1 ≤ `table` 의 길이 ≤ 200,000
''',
    [([1, 0, 1, 0, 0, 1],),
     ([0, 1, 1, 0, 1, 0, 1],)],
    ['5 번과 0 번 자리는 옆이라 2 번 자리의 사람만 1 번 자리로 옮기면 됩니다. `1` 번입니다.',
     '1 번부터 4 번까지로 모으면 빈자리가 3 번 하나뿐이라 6 번 사람만 옮깁니다. `1` 번입니다.'],
    '다 모였을 때 사람들이 차지하는 자리는 몇 칸인가요? 그 칸들 안에 이미 앉아 있는 사람은 옮길 필요가 없습니다.',
    r'''
def solution(table):
    n, people = len(table), sum(table)
    seated = sum(table[:people])             # 이어진 people 칸 안에 이미 앉은 사람
    most = seated
    for start in range(1, n):                # 한 칸씩 돌리며 나간 자리를 빼고 들어온 자리를 더한다
        seated += table[(start + people - 1) % n] - table[start - 1]
        most = max(most, seated)
    return people - most
''', r'''
시간 O(n), 메모리는 거의 쓰지 않는다
시험에서라면
- 옮기는 차례를 생각하면 복잡하지만, 끝난 모습을 생각하면 "사람 수만큼 이어진 칸" 을 고르는 문제가 된다
- 둥글다는 것은 나머지 연산 하나면 된다. 목록을 두 번 이어 붙여도 된다
- 아무도 없을 때(0 명)와 모두 앉았을 때도 그대로 맞는지 넣어 본다
''',
    r'''
def args(r):
    return [([0],), ([1],), ([1, 1, 1],), ([0, 0, 0],), ([1, 0, 0, 0, 1],), ([1, 0, 1, 0, 1, 0],)] + [([int(r.random() < p) for _ in range(n)],) for n, p in ((8, .5), (12, .4), (30, .6), (200, .3), (400, .8))]
''', r'''
def slow(a):
    k = sum(a); return min((a + a)[i:i + k].count(0) for i in range(len(a)))
''', r'''
def big_args(r): return ([r.randint(0, 1) for _ in range(200000)],)
''')

jfn(b, 'grow_business', '가게를 가장 크게 키우기', 'cash, projects, limit',
    r'''
지금 가진 돈이 `cash` 입니다. 벌일 수 있는 일이 `projects` 에 `[필요한 돈, 남는 돈]` 으로 있습니다. 가진 돈이 **필요한 돈 이상**이면 그 일을 할 수 있고, 끝나면 쓴 돈은 그대로 돌아오고 **남는 돈만큼 늘어납니다.**

한 번에 하나씩, 같은 일은 한 번만, 모두 합쳐 `limit` 번까지 할 수 있습니다. 마지막에 가질 수 있는 **가장 많은 돈**을 반환하세요.
''', r'''
0 ≤ `cash` ≤ 10^9
1 ≤ `projects` 의 길이 ≤ 100,000
0 ≤ 필요한 돈 ≤ 10^9, 0 ≤ 남는 돈 ≤ 10^4
0 ≤ `limit` ≤ 100,000
''',
    [(1, [[0, 2], [1, 3], [3, 5], [9, 9]], 2),
     (0, [[1, 100], [0, 1]], 1)],
    ['1 로 두 번째 일을 해 4 가 되고, 이제 할 수 있는 세 번째 일로 9 가 됩니다.',
     '한 번뿐이라 첫 번째 일은 필요한 돈이 모자랍니다. 두 번째 일을 해 `1` 입니다.'],
    '지금 할 수 있는 일 가운데 무엇을 고르면 손해가 없을까요? 돈이 늘면 할 수 있는 일은 줄지 않습니다.',
    r'''
def solution(cash, projects, limit):
    waiting = sorted(projects, reverse=True)      # 필요한 돈이 적은 것이 맨 뒤
    able = []                                     # 지금 할 수 있는 일의 남는 돈 (큰 것부터 꺼내려고 음수로)
    for _ in range(limit):
        while waiting and waiting[-1][0] <= cash:
            heappush(able, -waiting.pop()[1])
        if not able:
            break
        cash -= heappop(able)                     # 음수로 넣었으니 빼면 더해진다
    return cash
''', r'''
시간 O(n log n), 메모리 O(n)
시험에서라면
- 할 수 있는 일은 늘기만 하니, 매번 가장 많이 남는 일을 골라도 나중에 못 하게 되는 일이 없다
- 느린 답: 매번 모든 일을 훑어 고른다. O(n × limit) 이라 100억 번이다
- 정렬 하나로 끝내려 하면 틀린다. 필요한 돈의 차례로 넣고, 남는 돈의 차례로 꺼내야 해서 두 가지 차례가 필요하다
''',
    r'''
def args(r):
    out = [(5, [[6, 1]], 3), (5, [[5, 0]], 1), (3, [[0, 1]], 0), (0, [[0, 1], [1, 1], [2, 1]], 9)]
    for n, w, p, k in ((5, 8, 4, 3), (6, 10, 5, 4), (7, 12, 5, 3), (7, 9, 4, 5), (40, 100, 20, 15), (300, 2000, 30, 120)): out.append((r.randint(0, 4), [[r.randint(0, w), r.randint(0, p)] for _ in range(n)], k))
    return out
''', r'''
from itertools import permutations
def slow(cash, ps, k):
    if len(ps) < 8:
        best = cash
        for q in permutations(ps, min(k, len(ps))):
            c = cash
            for a, b in q:
                if a > c: break
                c += b
            best = max(best, c)
        return best
    ps = list(ps)
    for _ in range(k):
        i = max((i for i in range(len(ps)) if ps[i][0] <= cash), key=lambda i: ps[i][1], default=None)
        if i is None: break
        cash += ps[i][1]; del ps[i]
    return cash
''', r'''
def big_args(r): return (10 ** 6, [[r.randint(0, 10 ** 8), r.randint(0, 10 ** 4)] for _ in range(70000)] + [[10 ** 9, 10 ** 4]] * 30000, 60000)
''')

jfn(b, 'ladder_result', '사다리 타기의 결과', 'lines, rungs',
    r'''
세로줄이 `lines` 개 있고 왼쪽부터 0 번입니다. 가로대 `rungs` 의 하나는 `[위에서 잰 거리, 왼쪽 줄 번호]` 이고, 그 줄과 바로 오른쪽 줄을 잇습니다. 차례는 섞여 있습니다.

위에서 출발해 내려오다가 가로대를 만나면 **반드시** 건너갑니다. 아래에 닿았을 때 왼쪽 줄부터 **누가(몇 번 줄에서 출발한 사람이)** 와 있는지 차례대로 담아 반환하세요.
''', r'''
1 ≤ `lines` ≤ 10,000
0 ≤ `rungs` 의 길이 ≤ 100,000
같은 거리에 있는 가로대는 서로 닿지 않음
''',
    [(3, [[20, 1], [10, 0]]),
     (4, [[5, 0], [5, 2], [8, 1]])],
    ['거리 10 에서 0 번과 1 번이 자리를 바꾸고, 거리 20 에서 가운데로 온 0 번이 2 번과 바꿉니다. `[1, 2, 0]` 입니다.',
     '거리 5 에서 양쪽이 바뀌어 1, 0, 3, 2 가 되고, 거리 8 에서 가운데 둘이 바뀝니다.'],
    '한 사람씩 따라 내려가지 말고, 가로대 하나가 하는 일을 생각해 보세요.',
    r'''
def solution(lines, rungs):
    people = list(range(lines))
    for _, left in sorted(rungs):            # 위에 있는 가로대부터
        people[left], people[left + 1] = people[left + 1], people[left]
    return people
''', r'''
시간 O(가로대 log 가로대 + 줄 수)
시험에서라면
- 마지막에 놓였지만 네 문제 가운데 가장 짧다. 먼저 모두 읽은 사람만 일찍 가져간다
- 한 사람씩 따라가면 사람 × 가로대라 10억 번이다. 가로대 하나는 두 줄의 사람을 맞바꿀 뿐이다
- 같은 거리의 가로대는 서로 닿지 않으니 어느 것을 먼저 해도 같다
''',
    r'''
def mk(r, n, k, h):
    s = set()
    for _ in range(k):
        y, x = r.randint(1, h), r.randrange(n - 1)
        if not {(y, x - 1), (y, x), (y, x + 1)} & s: s.add((y, x))
    s = [list(t) for t in sorted(s)]; r.shuffle(s); return (n, s)
def args(r): return [(1, []), (4, []), (2, [[3, 0]]), (2, [[9, 0], [1, 0]])] + [mk(r, *x) for x in ((3, 5, 6), (5, 12, 8), (8, 40, 20), (30, 200, 50), (60, 500, 100))]
''', r'''
def slow(n, rungs):
    out = [0] * n; rungs = sorted(rungs)
    for p in range(n):
        at = p
        for _, x in rungs:
            if x == at: at += 1
            elif x + 1 == at: at -= 1
        out[at] = p
    return out
''', r'''
def big_args(r): 
    a = [[i, r.randrange(9999)] for i in range(100000)]; r.shuffle(a); return (10000, a)
''')

if __name__ == '__main__':
    preview(b)
