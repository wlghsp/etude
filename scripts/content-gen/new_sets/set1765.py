import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1765: 알고리즘 단원 215(세그먼트 트리) 코드 편집기 실습 4개. 이론은 1331.
b = SetBuilder(1765, '세그먼트 트리로 풀기: 바뀌는 구간의 최댓값, 자리 찾기, 겹치는 예약, 사각형이 덮은 넓이',
               '파이썬 solution 함수를 써서 세그먼트 트리를 네 가지로 씁니다. 값이 바뀌는 중에 구간의 최댓값을 답하고, 트리를 타고 내려가 조건에 맞는 첫 서버를 찾고, 구간 전체에 더하며 한도를 넘는 예약을 거르고, 스위프 라인과 함께 겹친 사각형이 덮은 넓이를 구합니다.',
               'linux', '알고리즘', 215, 215, '🌳',
               [{"title": "Wikipedia: Segment tree", "url": "https://en.wikipedia.org/wiki/Segment_tree"},
                {"title": "cp-algorithms: Segment Tree", "url": "https://cp-algorithms.com/data_structures/segment_tree.html"}], 1765)
b.use_case = '실시간 지표의 구간 최댓값, 자리 배정, 예약 한도 검사처럼 고치기와 묻기가 섞인 기능을 빠르게 만들 수 있어요.'
b.advanced = True

fn(b, 'peak_between', '바뀌는 지표의 구간 최댓값', 'nums, commands',
    r'''
서버마다 응답 시간이 `nums` 에 있습니다. `commands` 의 명령을 차례로 처리하세요. 번호는 1번부터입니다.

- `["set", i, v]`: i번 서버의 값을 v 로 바꾸기
- `["peak", l, r]`: l번부터 r번까지에서 가장 큰 값 구하기

`"peak"` 마다 구한 값을 차례로 담아 반환하세요.
''', r'''
1 ≤ `nums` 의 길이 ≤ 200,000
0 ≤ `commands` 의 길이 ≤ 50,000
''',
    [([40, 90, 25, 90, 10, 70], [['peak', 1, 3], ['set', 4, 5], ['peak', 3, 6]]),
     ([3, 8], [['set', 2, 1], ['peak', 1, 2]])],
    ['40, 90, 25 에서 `90` 입니다. 4번을 5 로 바꾸면 3~6번은 25, 5, 10, 70 이라 `70` 입니다.',
     '2번이 1 로 바뀌어 `3` 이 가장 큽니다.'],
    '잎을 배열의 `n` 번 자리부터 놓고, 부모 `i` 에 자식 `2i`, `2i+1` 가운데 큰 것을 적습니다. 값을 바꾸면 그 잎에서 뿌리까지만 다시 적으면 됩니다. 물을 때는 양 끝의 잎에서 시작해 위로 올라가며, 구간에 통째로 드는 마디의 값만 견주세요.',
    r'''
def solution(nums, commands):
    n = len(nums)
    tree = [0] * n + nums                      # 잎은 n번 자리부터, 부모 i 의 자식은 2i, 2i+1
    for i in range(n - 1, 0, -1):
        tree[i] = max(tree[2 * i], tree[2 * i + 1])
    answer = []
    for op, x, y in commands:
        if op == 'set':
            i = x - 1 + n
            tree[i] = y
            while i > 1:                       # 잎에서 뿌리까지 다시 적기
                i //= 2
                tree[i] = max(tree[2 * i], tree[2 * i + 1])
            continue
        l, r, best = x - 1 + n, y + n, float('-inf')
        while l < r:                           # l 이상 r 미만
            if l & 1:
                best = max(best, tree[l])
                l += 1
            if r & 1:
                r -= 1
                best = max(best, tree[r])
            l //= 2
            r //= 2
        answer.append(best)
    return answer
''', r'''
고치기도 묻기도 O(log n). 최댓값처럼 순서가 상관없는 연산이면 n 이 2의 거듭제곱이 아니어도 이 배열 트리가 맞는다
펜윅 트리의 "r 까지 - l 까지" 는 최댓값에 쓸 수 없다
''',
    gen=r'''
def gen(r, n, q, hi):
    o = [f'{n} {q}', ' '.join(str(r.randint(0, hi)) for _ in range(n))]
    for t in range(q):
        if t == q - 1 or r.random() < .5: a, c = sorted((r.randint(1, n), r.randint(1, n))); o.append(f'peak {a} {c}')
        else: o.append(f'set {r.randint(1, n)} {r.randint(0, hi)}')
    return '\n'.join(o) + '\n'
def cases():
    r = random.Random(1)
    return ['1 2\n0\npeak 1 1\nset 1 3\n', '3 2\n0 0 0\npeak 2 3\npeak 1 3\n', gen(r, 5, 20, 5), gen(r, 7, 30, 9), gen(r, 100, 200, 50), gen(r, 1000, 400, 10**6)]
def big(): return gen(random.Random(2), 200000, 50000, 10**6)
''',
    read='(I(L[1].split()), [[p[0]] + I(p[1:]) for p in map(str.split, L[2:]) if p])', show='"\\n".join(map(str, r))',
    brute=r'''
# 큰 입력의 시간도 잰다
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
        import sys
        d = sys.stdin.read().split()
        if d:
            n, q = int(d[0]), int(d[1]); a = [0] + list(map(int, d[2:n + 2]))
            for k in range(n + 2, n + 2 + 3 * q, 3):
                x, y = int(d[k + 1]), int(d[k + 2])
                if d[k] == 'set': a[x] = y; continue
                b = x
                for i in range(x, y + 1):
                    if a[i] > a[b]: b = i
                print(a[b], b)
    return out.getvalue()
_s = solve
def solve(x): return '\n'.join(l.split()[0] for l in _s(x).split('\n') if l)
''')

fn(b, 'first_fit', '들어갈 자리가 있는 첫 서버', 'free, commands',
    r'''
서버마다 빈 메모리가 `free` 에 있습니다. `commands` 의 명령을 차례로 처리하세요. 번호는 1번부터입니다.

- `["run", m]`: 빈 메모리가 m 이상인 서버 중 **번호가 가장 작은** 서버에 작업을 넣습니다. 그 서버의 빈 메모리가 m 줄어듭니다. 없으면 아무것도 바꾸지 않습니다.
- `["end", k]`: 지금까지 나온 `"run"` 가운데 k번째의 작업을 끝내 메모리를 돌려줍니다. 실제로 들어가 있는 작업만 나옵니다.

`"run"` 마다 작업을 넣은 서버의 번호를 차례로 담아 반환하세요. 넣지 못했으면 `-1` 입니다.
''', r'''
1 ≤ `free`, `commands` 의 길이 ≤ 60,000
''',
    [([4, 16, 8], [['run', 8], ['run', 8], ['run', 6], ['run', 9], ['end', 1], ['run', 5]]),
     ([3], [['run', 5], ['run', 3]])],
    ['- 8 은 두 번 다 `2` 번 서버에 들어가 2번이 참\n- 6 은 `3` 번\n- 9 는 자리가 없어 `-1`\n- 첫 작업이 끝나 2번에 8 이 생기니 5 는 다시 2번',
     '5 는 못 들어가 `-1`, 3 은 딱 맞아 `1` 번입니다.'],
    '마디마다 그 구간에서 **가장 큰 빈 메모리**를 적으세요. 뿌리가 m 보다 작으면 자리가 없습니다. 아니면 뿌리에서 내려가며, 왼쪽 자식이 m 이상이면 왼쪽으로, 아니면 오른쪽으로 갑니다. 도착한 잎이 답입니다. 번호 순서를 지키려면 잎의 수를 2의 거듭제곱으로 맞추세요.',
    r'''
def solution(free, commands):
    n = len(free)
    size = 1
    while size < n:
        size *= 2
    tree = [-1] * (2 * size)                   # 구간에서 가장 큰 빈 메모리. 남는 잎은 -1 이라 고르지 않는다
    tree[size:size + n] = free
    for i in range(size - 1, 0, -1):
        tree[i] = max(tree[2 * i], tree[2 * i + 1])

    def change(leaf, v):
        tree[leaf] += v
        while leaf > 1:
            leaf //= 2
            tree[leaf] = max(tree[2 * leaf], tree[2 * leaf + 1])

    jobs, answer = [], []
    for op, x in commands:
        if op == 'end':
            leaf, m = jobs[x - 1]
            change(leaf, m)
        elif tree[1] < x:                      # 뿌리가 모자라면 자리가 없다
            jobs.append(None)
            answer.append(-1)
        else:
            i = 1
            while i < size:
                i *= 2                         # 왼쪽 자식부터
                if tree[i] < x:
                    i += 1
            jobs.append((i, x))
            change(i, -x)
            answer.append(i - size + 1)
    return answer
''', r'''
찾기와 고치기 모두 O(log n). "조건에 맞는 첫 자리" 를 이진 탐색 + 구간 질문으로 풀면 O(log² n) 인데, 트리를 타고 내려가면 한 번에 된다
''',
    gen=r'''
def gen(r, n, q, mem, ask, dele):
    a = [r.choice(mem) for _ in range(n)]; o = [f'{n} {q}', ' '.join(map(str, a))]; live, c = [], 0
    for t in range(q):
        if live and t < q - 1 and r.random() < dele: i = r.randrange(len(live)); live[i], live[-1] = live[-1], live[i]; k, j, m = live.pop(); a[j] += m; o.append(f'end {k}'); continue
        m = r.choice(ask); c += 1; o.append(f'run {m}')
        for j in range(n):
            if a[j] >= m: a[j] -= m; live.append((c, j, m)); break
    return '\n'.join(o) + '\n'
def cases():
    r = random.Random(3)
    return ['1 3\n4\nrun 5\nrun 4\nrun 1\n', gen(r, 3, 15, [4, 8], [1, 2, 3, 5], .3), gen(r, 5, 25, [8, 16, 0], [1, 4, 9], .35), gen(r, 100, 300, [8, 16, 32], [2, 4, 8, 20], .3), gen(r, 500, 500, [8, 16], [7, 9, 16], .2)]
def big():
    r = random.Random(4); n, q = 60000, 60000
    a = [r.randint(1, 9) for _ in range(n)]; a[-1000:] = [10**6] * 1000; o = [f'{n} {q}', ' '.join(map(str, a))]
    c, live = 0, []
    for t in range(q):
        if live and r.random() < .3: o.append(f'end {live.pop(r.randrange(len(live)))}')
        else: c += 1; live.append(c); o.append(f'run {r.randint(10, 60)}')
    return '\n'.join(o) + '\n'
''',
    read='(I(L[1].split()), [[p[0]] + I(p[1:]) for p in map(str.split, L[2:]) if p])', show='"\\n".join(map(str, r))',
    brute=r'''
# 큰 입력의 시간도 잰다
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
        import sys
        d = sys.stdin.read().split()
        if d:
            n, q = int(d[0]), int(d[1]); a = list(map(int, d[2:n + 2])); J = []
            for k in range(n + 2, n + 2 + 2 * q, 2):
                x = int(d[k + 1])
                if d[k] == 'end': i, m = J[x - 1]; a[i] += m; continue
                for i in range(n):
                    if a[i] >= x: a[i] -= x; J.append((i, x)); print(i + 1); break
                else: J.append(None); print('wait')
    return out.getvalue()
_s = solve
def solve(x): return _s(x).replace('wait', '-1')
''')

fn(b, 'booking_limit', '한도를 넘지 않는 예약만 받기', 'n, limit, bookings',
    r'''
1번부터 `n` 번까지 시간 칸이 있고, 칸마다 동시에 쓸 수 있는 GPU 는 `limit` 장입니다. 예약 `bookings` 의 `[l, r, g]` 는 l번부터 r번 칸까지 g 장을 쓰겠다는 뜻이고 차례로 들어옵니다.

받았을 때 **어느 칸도 `limit` 를 넘지 않으면** 받고, 넘는 칸이 있으면 거절합니다. 거절한 예약은 자리를 차지하지 않습니다. 예약마다 받으면 `True`, 거절하면 `False` 를 차례로 담아 반환하세요.
''', r'''
1 ≤ `n` ≤ 100,000
1 ≤ `bookings` 의 길이 ≤ 18,000
''',
    [(6, 8, [[1, 4, 5], [3, 6, 4], [2, 3, 3]]),
     (2, 1, [[1, 1, 1], [1, 2, 1], [2, 2, 1]])],
    ['- 첫 예약은 비어 있어 `True`\n- 둘째는 3번과 4번 칸이 5 + 4 = 9 가 되어 `False`\n- 셋째는 2번과 3번 칸이 5 + 3 = 8 로 딱 맞아 True',
     '1번 칸이 찼으니 [1, 2] 는 `False` 이고, 거절했으니 2번 칸은 비어 있어 [2, 2] 는 `True` 입니다.'],
    '"구간의 최댓값 묻기" 와 "구간 전체에 더하기" 가 함께 필요합니다. 마디가 통째로 덮이면 아래로 내려가지 말고 **그 마디의 값과 표시에만** 더하세요. 표시를 내려보내는 대신, 마디 값 = `두 자식 중 큰 값 + 자기 표시` 로 정하면 코드가 짧아집니다. 묻는 길에서 지나온 마디의 표시를 더해 주면 됩니다.',
    r'''
def solution(n, limit, bookings):
    size = 1
    while size < n:
        size *= 2
    top = [0] * (2 * size)                     # 이 구간의 최댓값(위쪽 마디의 표시는 빼고)
    plus = [0] * (2 * size)                    # 이 구간 전체에 더해 둔 값

    def query(i, lo, hi, l, r):                # 마디 i 는 lo 이상 hi 미만을 맡는다
        if l <= lo and hi <= r:
            return top[i]
        mid = (lo + hi) // 2
        if r <= mid:
            return plus[i] + query(2 * i, lo, mid, l, r)
        if l >= mid:
            return plus[i] + query(2 * i + 1, mid, hi, l, r)
        return plus[i] + max(query(2 * i, lo, mid, l, r), query(2 * i + 1, mid, hi, l, r))

    def add(i, lo, hi, l, r, v):
        if l <= lo and hi <= r:                # 통째로 덮이면 여기에만 적는다
            top[i] += v
            plus[i] += v
            return
        mid = (lo + hi) // 2
        if l < mid:
            add(2 * i, lo, mid, l, r, v)
        if r > mid:
            add(2 * i + 1, mid, hi, l, r, v)
        top[i] = max(top[2 * i], top[2 * i + 1]) + plus[i]

    answer = []
    for l, r, g in bookings:
        ok = query(1, 0, size, l - 1, r) + g <= limit
        if ok:
            add(1, 0, size, l - 1, r, g)
        answer.append(ok)
    return answer
''', r'''
예약마다 O(log n). 표시를 자식에게 내려보내지 않고 남겨 두는 방식(표시 영구화)이다
"모두 v 로 바꾸기" 처럼 순서가 중요한 고치기가 섞이면 표시를 내려보내는 방식을 쓴다
''',
    gen=r'''
def gen(r, n, q, C, w, g):
    o = [f'{n} {q} {C}']
    for _ in range(q): l = r.randint(1, n); o.append(f'{l} {min(n, l + r.randint(0, w))} {r.randint(1, g)}')
    return '\n'.join(o) + '\n'
def cases():
    r = random.Random(5)
    return ['1 2 3\n1 1 3\n1 1 1\n', '2 1 1\n1 2 5\n', gen(r, 5, 10, 6, 3, 4), gen(r, 7, 15, 10, 6, 5), gen(r, 100, 200, 30, 40, 9), gen(r, 1000, 400, 100, 500, 12)]
def big(): return gen(random.Random(6), 100000, 18000, 30000, 90000, 9)
''',
    read='(int(t[0]), int(t[2]), [I(t[i:i + 3]) for i in range(3, len(t), 3)])', show='"\\n".join("ok" if x else "no" for x in r)',
    brute=r'''
# 큰 입력의 시간도 잰다
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
        import sys
        d = list(map(int, sys.stdin.read().split()))
        if d:
            n, q, C = d[:3]; a = [0] * (n + 1)
            for k in range(3, 3 + 3 * q, 3):
                l, r, g = d[k:k + 3]
                if any(a[i] + g > C for i in range(l, r + 1)): print('no'); continue
                for i in range(l, r + 1): a[i] += g
                print('ok')
            print('peak', max(a))
    return out.getvalue()
_s = solve
def solve(x): return '\n'.join(_s(x).strip().split('\n')[:-1])
''')

fn(b, 'cover_area', '겹친 사각형들이 덮은 넓이', 'rects',
    r'''
무선 장비마다 신호가 닿는 사각형이 `rects` 에 `[x1, y1, x2, y2]` 로 있습니다. 변은 모두 가로축·세로축과 나란합니다.

사각형들이 **한 번이라도 덮은 넓이**를 반환하세요. 겹친 곳은 한 번만 셉니다.
''', r'''
1 ≤ `rects` 의 길이 ≤ 12,000
0 ≤ x1 < x2 ≤ 10⁹, 0 ≤ y1 < y2 ≤ 10⁹
''',
    [([[0, 0, 4, 3], [2, 1, 6, 5]],),
     ([[0, 0, 2, 2], [5, 5, 6, 6]],)],
    ['4 × 3 = 12 와 4 × 4 = 16 이 2 × 2 만큼 겹쳐 12 + 16 - 4 = **24** 입니다.',
     '겹치지 않으니 4 + 1 = **5** 입니다.'],
    '세로선을 왼쪽에서 오른쪽으로 쓸고 갑니다. 사각형의 왼쪽 변에서 y 구간을 덮고, 오른쪽 변에서 그 덮개를 걷습니다. 다음 변까지의 넓이는 `지금 덮인 y 길이 × x 차이` 입니다. "덮인 길이" 는 y 를 좌표 압축한 세그먼트 트리의 뿌리에서 읽습니다. 마디마다 **통째로 덮은 겹 수**를 적고, 0 보다 크면 길이 전체, 아니면 두 자식의 합입니다.',
    r'''
def solution(rects):
    events, ys = [], set()
    for x1, y1, x2, y2 in rects:
        events.append((x1, 1, y1, y2))         # 왼쪽 변: 덮기 시작
        events.append((x2, -1, y1, y2))        # 오른쪽 변: 걷기
        ys.update((y1, y2))
    events.sort()
    ys = sorted(ys)
    index = {y: i for i, y in enumerate(ys)}
    size = 1
    while size < len(ys):
        size *= 2
    ys += [ys[-1]] * (size + 1 - len(ys))      # 남는 칸은 길이 0
    layers = [0] * (2 * size)                  # 이 마디를 통째로 덮은 겹 수
    length = [0] * (4 * size)                  # 이 마디에서 덮인 길이

    def change(i, lo, hi, l, r, v):
        if l <= lo and hi <= r:
            layers[i] += v
        else:
            mid = (lo + hi) // 2
            if l < mid:
                change(2 * i, lo, mid, l, r, v)
            if r > mid:
                change(2 * i + 1, mid, hi, l, r, v)
        if layers[i]:
            length[i] = ys[hi] - ys[lo]
        else:
            length[i] = length[2 * i] + length[2 * i + 1]   # 잎의 자식 자리는 늘 0

    area = before = 0
    for x, v, y1, y2 in events:                # 왼쪽에서 오른쪽으로 쓸고 가기
        area += length[1] * (x - before)
        before = x
        change(1, 0, size, index[y1], index[y2], v)
    return area
''', r'''
변 2n 개마다 O(log n). 걷는 구간은 언제나 전에 덮은 구간과 똑같아서 겹 수를 자식에게 내려보낼 필요가 없다
스위프 라인 + 세그먼트 트리는 2차원 문제를 한 차원 줄이는 대표적인 짝이다
''',
    gen=r'''
def gen(r, n, hi, w):
    o = [str(n)]
    for _ in range(n): x, y = r.randint(0, hi - 1), r.randint(0, hi - 1); o.append(f'{x} {y} {min(hi, x + r.randint(1, w))} {min(hi, y + r.randint(1, w))}')
    return '\n'.join(o) + '\n'
def cases():
    r = random.Random(7)
    return ['1\n0 0 1000000000 1000000000\n', '2\n0 0 2 2\n0 0 2 2\n', '2\n0 0 5 5\n1 1 2 2\n', '2\n0 0 2 2\n2 0 4 2\n', gen(r, 5, 8, 4), gen(r, 12, 20, 9), gen(r, 40, 60, 30), gen(r, 60, 10**9, 4 * 10**8)]
def big(): return gen(random.Random(8), 12000, 10**9, 3 * 10**8)
''',
    read='([I(t[i:i + 4]) for i in range(1, len(t), 4)],)', show='str(r)',
    brute=r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    R = [d[k:k + 4] for k in range(1, len(d), 4)]; X = sorted({v for a in R for v in (a[0], a[2])}); s = 0
    for p, q in zip(X, X[1:]):
        e = 0
        for y1, y2 in sorted((a[1], a[3]) for a in R if a[0] <= p and q <= a[2]):
            s += max(0, y2 - max(e, y1)) * (q - p); e = max(e, y2)
    print(s)
''')

if __name__ == '__main__':
    preview(b)
