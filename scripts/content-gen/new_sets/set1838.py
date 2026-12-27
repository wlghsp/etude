import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1838: 코딩 인터뷰 단원 228. 시간 제한 세트라 풀이는 맞히거나 마친 뒤에 보인다. docs/specs/spec_coding_interview.md
b = SetBuilder(1838, '코딩 테스트 1 (2시간, 4문제)',
               '2시간 동안 네 문제를 힌트 없이 풉니다. 뒤로 갈수록 대체로 어렵지만, 나에게 쉬운 것은 다를 수 있습니다. 먼저 네 문제를 모두 읽고 풀 차례를 스스로 정하세요. 맞히거나 마치면 풀이가 열립니다.',
               'linux', '코딩 인터뷰', 228, 1042, '🖥️',
               [{"title": "Python 문서: 자료 구조", "url": "https://docs.python.org/ko/3/tutorial/datastructures.html"}], 1838)
b.time_limit = 120 * 60
b.use_case = '여러 일을 한꺼번에 받았을 때 모두 훑어보고, 확실한 것부터 끝내며 시간을 나눠 쓸 수 있어요.'

jfn(b, 'free_name', '이미 있는 이름이면 숫자를 붙여서', 'wanted',
    r'''
사람들이 차례로 별명을 등록합니다. 원하는 별명이 `wanted` 에 순서대로 있습니다.

- 아직 아무도 쓰지 않으면 그대로 씁니다.
- 이미 있으면 뒤에 `1`, `2`, `3` … 을 차례로 붙여 보고, **처음으로 비어 있는 것**을 씁니다.

숫자를 붙여 만든 별명도 쓰고 있는 별명입니다. 등록된 별명을 차례대로 담아 반환하세요.
''', r'''
1 ≤ `wanted` 의 길이 ≤ 100,000
별명은 영어 소문자와 숫자로 된 1 ~ 15 글자
''',
    [(['kim', 'lee', 'kim', 'kim'],),
     (['kim', 'kim1', 'kim', 'kim1'],)],
    ['세 번째는 kim1, 네 번째는 kim1 도 있어 kim2 입니다.',
     '세 번째는 kim1 이 이미 있어 kim2 입니다. 네 번째는 kim1 뒤에 1 을 붙인 kim11 이 비어 있습니다.'],
    '같은 별명을 십만 명이 원하면 매번 1 부터 붙여 볼까요? 지난번에 어디까지 봤는지 적어 둘 수 있습니다.',
    r'''
def solution(wanted):
    used = set()
    next_number = {}                       # 별명 -> 다음에 붙여 볼 숫자
    answer = []
    for name in wanted:
        pick = name
        if name in used:
            number = next_number.get(name, 1)
            while name + str(number) in used:
                number += 1
            pick = name + str(number)
            next_number[name] = number + 1 # 그 앞의 숫자는 모두 쓰였으니 다시 보지 않는다
        used.add(pick)
        answer.append(pick)
    return answer
''', r'''
시간은 거의 O(n). 별명은 사라지지 않으니 지나간 숫자는 다시 비지 않는다
시험에서라면
- 두 번째 예시처럼 숫자가 붙은 별명을 처음부터 원하는 사람이 함정이다. 개수만 세어 붙이면 겹친다
- 매번 1 부터 붙여 보면 같은 별명 10만 개에서 50억 번이다. 제약의 길이를 보고 미리 알아챈다
''',
    r'''
def args(r):
    out = [(['a'],), (['a1', 'a', 'a', 'a'],), (['a', 'a', 'a1', 'a1', 'a11', 'a'],)]
    for n, k in ((8, 2), (20, 3), (60, 4), (300, 8)): out.append(([r.choice('abcdefgh'[:k]) + r.choice(['', '', '', '1', '2', '11']) for _ in range(n)],))
    return out
''', r'''
def slow(w):
    out = []
    for x in w:
        y = x; k = 0
        while y in out: k += 1; y = x + str(k)
        out.append(y)
    return out
''', r'''
def big_args(r): return (['kim'] * 100000,)
''')

jfn(b, 'bar_drop', '가로 막대 쌓기 게임', 'width, bars',
    r'''
가로가 `width` 칸인 통에 높이가 1 인 가로 막대가 위에서 하나씩 떨어집니다. `bars` 의 하나는 `[왼쪽 칸, 길이]` 이고 칸은 0 부터 셉니다.

막대는 곧게 내려오다가 **막대의 어느 칸이든** 바로 아래에 바닥이나 다른 막대가 있으면 멈춥니다. 멈춘 줄이 빈칸 없이 꽉 차면 그 줄이 사라지고, 위의 줄이 모두 한 줄씩 그대로 내려옵니다. 내려온 뒤에 막대가 더 떨어지지는 않습니다.

모두 떨어진 뒤의 모습을 **위에서부터** 한 줄씩 `#`(찬 칸)과 `.`(빈칸)으로 적어 반환하세요. 완전히 빈 줄은 적지 않습니다.
''', r'''
1 ≤ `width` ≤ 20
0 ≤ `bars` 의 길이 ≤ 1,000
막대는 통을 벗어나지 않음
''',
    [(4, [[0, 2], [1, 2], [3, 1]]),
     (4, [[0, 3], [0, 1], [3, 1]])],
    ['두 번째 막대는 첫 막대의 오른쪽 칸에 걸려 둘째 줄에 멈춥니다. 세 번째 막대는 오른쪽 끝으로 바닥까지 내려갑니다.',
     '세 번째 막대가 바닥 줄을 채워 그 줄이 사라지고, 위에 있던 한 칸짜리가 내려와 `#...` 입니다.'],
    '줄을 바닥부터 목록에 담아 두면 줄 하나를 지울 때 위의 줄이 저절로 내려옵니다. 막대는 위에서 내려온다는 것을 잊지 마세요.',
    r'''
def solution(width, bars):
    rows = []                                      # 바닥부터 위로
    for left, size in bars:
        cells = range(left, left + size)
        at = len(rows)                             # 맨 위에서 시작해 막힐 때까지 내려간다
        while at > 0 and not any(rows[at - 1][c] for c in cells):
            at -= 1
        if at == len(rows):
            rows.append([False] * width)
        for c in cells:
            rows[at][c] = True
        if all(rows[at]):
            del rows[at]
    return [''.join('#' if cell else '.' for cell in row) for row in reversed(rows)]
''', r'''
시간 O(막대 수 × 줄 수 × 폭). 1,000 × 1,000 × 20 이 가장 많지만 대개 몇 줄 안에 멈춘다
시험에서라면
- 어려운 방법이 필요 없는 구현 문제다. 제약이 작은 것(폭 20, 막대 1,000)이 그 신호다
- 함정: 아래에서부터 빈 줄을 찾으면 막대가 위를 뚫고 들어간다. 위에서 내려오며 막히는 곳을 찾는다
- 꽉 찰 수 있는 줄은 방금 막대가 놓인 줄 하나뿐이다
''',
    r'''
def args(r):
    out = [(3, []), (1, [[0, 1]]), (3, [[0, 3]]), (3, [[0, 2], [0, 2], [2, 1], [2, 1]]), (4, [[0, 1], [0, 2], [1, 1], [2, 2]])]
    for w, n, m in ((3, 8, 2), (4, 12, 2), (5, 30, 3), (8, 80, 5), (10, 300, 6), (20, 300, 14)):
        b = []
        for _ in range(n): s = r.randint(1, m); b.append([r.randint(0, w - s), s])
        out.append((w, b))
    return out
''', r'''
def slow(w, bars):
    full = set()
    for l, s in bars:
        y = max([b for a, b in full if l <= a < l + s], default=-1) + 1
        full |= {(a, y) for a in range(l, l + s)}
        if sum(b == y for a, b in full) == w: full = {(a, b - (b > y)) for a, b in full if b != y}
    return [''.join('#' if (a, y) in full else '.' for a in range(w)) for y in range(max([b for a, b in full], default=-1), -1, -1)]
''')

jfn(b, 'pass_cost', '이용권을 가장 싸게 사는 법', 'days, passes',
    r'''
체육관에 갈 날이 `days` 에 오름차순으로 있습니다. 이용권 `passes` 의 하나는 `[날수, 값]` 입니다. 이용권은 산 날부터 **이어진 날수 동안** 매일 쓸 수 있고, 같은 것을 여러 번 사도 됩니다.

갈 날을 모두 채우는 데 드는 **가장 적은 돈**을 반환하세요.
''', r'''
1 ≤ `days` 의 길이 ≤ 50,000 (서로 다른 수, 1 이상 10^9 이하)
1 ≤ `passes` 의 길이 ≤ 5
1 ≤ 날수 ≤ 10^9, 1 ≤ 값 ≤ 10^6
''',
    [([1, 2, 3, 10, 11, 30], [[1, 4], [3, 9], [14, 20]]),
     ([1, 5, 9], [[1, 3], [10, 8]])],
    ['1 일에 3일권(9), 10 일과 11 일에 1일권(4 + 4), 30 일에 1일권(4)으로 `21` 입니다.',
     '1일권 세 장은 9, 10일권 한 장은 8 이라 `8` 입니다.'],
    '앞에서부터 i 번째 갈 날까지 채우는 가장 적은 돈을 알고 있다면, 마지막으로 산 이용권이 무엇인지만 고르면 됩니다.',
    r'''
def solution(days, passes):
    n = len(days)
    cost = [0] * (n + 1)                   # cost[i]: 앞의 i 번을 채우는 가장 적은 돈
    first = [0] * len(passes)              # 이용권마다, 오늘까지 덮을 때 함께 덮이는 가장 앞 자리
    for i in range(n):
        best = inf
        for p, (length, price) in enumerate(passes):
            while days[first[p]] <= days[i] - length:
                first[p] += 1
            best = min(best, cost[first[p]] + price)
        cost[i + 1] = best
    return cost[n]
''', r'''
시간 O(갈 날 × 이용권 종류), 메모리 O(갈 날)
시험에서라면
- "가장 싼 하루 값" 으로 고르면 틀린다. 오래 쉬는 사이에 걸치면 긴 이용권이 아깝다. 두 번째 예시와 첫 번째 예시를 견주면 보인다
- 날짜가 10^9 까지라 날짜마다 표를 만들 수 없다. 갈 날만 칸으로 삼는다
- first 를 앞으로만 옮기는 대신 날마다 bisect 로 찾아도 통과한다. 시험에서는 먼저 떠오르고 틀릴 곳이 적은 쪽을 쓴다
''',
    r'''
def args(r):
    out = [([5], [[1, 7]]), ([5], [[30, 2], [1, 7]]), ([1, 2], [[1, 5], [2, 11]])]
    for n, w, k in ((5, 9, 2), (8, 20, 3), (9, 15, 3), (10, 40, 3), (11, 60, 4), (12, 24, 2)): out.append((sorted(r.sample(range(1, w + 1), n)), [[r.randint(1, max(2, w // 2)), r.randint(1, 30)] for _ in range(k)]))
    for n, w in ((300, 1000), (400, 10 ** 9)): out.append((sorted(r.sample(range(1, w + 1), n)), [[1, 50], [w // 100, 300], [w // 20, 1100]]))
    return out
''', r'''
def slow(days, passes):
    f = [0]
    for i, d in enumerate(days):
        best = None
        for l, p in passes:
            j = i
            while j and days[j - 1] > d - l: j -= 1
            if best is None or f[j] + p < best: best = f[j] + p
        f.append(best)
    return f[-1]
''', r'''
def big_args(r): return (sorted(r.sample(range(1, 10 ** 9), 50000)), [[1, 20], [10 ** 5, 90], [10 ** 7, 5000], [10 ** 8, 40000], [6 * 10 ** 8, 250000]])
''')

jfn(b, 'key_maze', '열쇠와 문이 있는 미로', 'maze',
    r'''
미로 `maze` 의 `S` 에서 출발해 `E` 까지 상하좌우로 한 칸씩 갑니다.

- `#` 은 벽, `.` 은 빈칸입니다.
- 영어 소문자는 열쇠입니다. 그 칸에 서면 열쇠를 얻고 계속 가지고 있습니다.
- 영어 대문자(`A` ~ `D`)는 문입니다. **같은 글자의 열쇠**가 있어야 지나갈 수 있습니다. 문은 여러 번 지나갈 수 있습니다.

`E` 에 닿는 **가장 적은 걸음 수**를 반환하세요. 닿을 수 없으면 `-1` 입니다.
''', r'''
1 ≤ 세로, 가로 ≤ 40
열쇠는 `a` ~ `d`, 문은 `A` ~ `D`. 같은 열쇠나 문이 여러 개일 수 있음
`S` 와 `E` 는 하나씩
''',
    [(['S.a', '##.', 'E.A'],),
     (['aSAE'],),
     (['SAE', '###', 'a..'],)],
    ['오른쪽 위의 a 를 줍고 아래로 내려가 문 A 를 지나 6 걸음입니다.',
     '왼쪽으로 가 a 를 줍고 되돌아와 문을 지납니다. `4` 걸음입니다.',
     '열쇠까지 갈 길이 없어 `-1` 입니다.'],
    '두 번째 예시에서는 S 를 두 번 지납니다. 같은 칸이라도 두 번째에 왔을 때는 무엇이 달라졌나요?',
    r'''
def solution(maze):
    height, width = len(maze), len(maze[0])
    for r in range(height):
        for c in range(width):
            if maze[r][c] == 'S':
                start = (r, c, 0)                 # 줄, 칸, 가진 열쇠(비트마다 하나)
    steps = {start: 0}
    queue = deque([start])
    while queue:
        r, c, keys = queue.popleft()
        if maze[r][c] == 'E':
            return steps[(r, c, keys)]
        for nr, nc in ((r + 1, c), (r - 1, c), (r, c + 1), (r, c - 1)):
            if not (0 <= nr < height and 0 <= nc < width) or maze[nr][nc] == '#':
                continue
            cell, got = maze[nr][nc], keys
            if cell in 'abcd':
                got |= 1 << 'abcd'.index(cell)
            if cell in 'ABCD' and not keys >> 'ABCD'.index(cell) & 1:
                continue
            state = (nr, nc, got)
            if state not in steps:                # 같은 칸이라도 가진 열쇠가 다르면 다른 상태다
                steps[state] = steps[(r, c, keys)] + 1
                queue.append(state)
    return -1
''', r'''
시간 O(칸 수 × 2^열쇠 종류). 1,600 × 16 이라 넉넉하다
시험에서라면
- 이미 간 칸을 다시 막으면 되돌아가는 길을 잃는다. "무엇이 같으면 같은 상황인가" 를 먼저 적는다
- 열쇠가 네 종류뿐인 것이 신호다. 가진 열쇠의 경우가 16가지라 칸마다 16개를 두어도 된다
- 여기까지 못 오더라도 문이 없는 미로를 먼저 풀어 두면, 부분 점수가 있는 시험에서 얻는 것이 있다
''',
    r'''
def mk(r, h, w, p, k, d):
    g = [['#' if r.random() < p else '.' for _ in range(w)] for _ in range(h)]; cs = r.sample([(y, x) for y in range(h) for x in range(w)], 2 + k + d)
    for i, (y, x) in enumerate(cs): g[y][x] = 'SE'[i] if i < 2 else 'abcd'[(i - 2) % 4] if i < 2 + k else 'ABCD'[(i - 2 - k) % 4]
    return ([''.join(x) for x in g],)
def args(r):
    out = [(['SE'],), (['S#E'],), (['b.S.BaAE'],), (['aS.BE', '#.###', '#b.A.'],), (['E.B#a', '###.S', 'b.A..'],)]
    return out + [mk(r, *x) for x in ((4, 5, .3, 2, 2), (4, 6, .3, 2, 3), (5, 6, .35, 3, 4), (5, 7, .35, 4, 6), (6, 8, .35, 4, 8), (6, 8, .4, 4, 9), (12, 12, .35, 4, 20), (20, 20, .3, 4, 50), (25, 25, .38, 4, 40))]
''', r'''
def slow(m):
    h, w = len(m), len(m[0]); now = {(y, x, frozenset()) for y in range(h) for x in range(w) if m[y][x] == 'S'}; old = set(); t = 0
    while now:
        if any(m[y][x] == 'E' for y, x, _ in now): return t
        old |= now; new = set()
        for y, x, k in now:
            for a, b in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= a < h and 0 <= b < w and m[a][b] != '#':
                    q = m[a][b]
                    if q in 'ABCD' and q.lower() not in k: continue
                    new.add((a, b, k | {q} if q in 'abcd' else k))
        now = new - old; t += 1
    return -1
''')

if __name__ == '__main__':
    preview(b)
