import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_kit import lab
# 세트 1765: 알고리즘 단원 215(세그먼트 트리) 코드 편집기 실습 4개. 이론은 1331.
b = SetBuilder(1765, '세그먼트 트리로 풀기: 바뀌는 구간의 최댓값, 자리 찾기, 겹치는 예약, 사각형이 덮은 넓이',
               '편집기에 파이썬 코드를 써서 세그먼트 트리를 네 가지로 씁니다. 값이 바뀌는 중에 구간의 최댓값과 위치를 답하고, 트리를 타고 내려가 조건에 맞는 첫 서버를 찾고, 구간 전체에 더하며 한도를 넘는 예약을 거르고, 스위프 라인과 함께 겹친 사각형이 덮은 넓이를 구합니다. 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 215, 215, '🌳',
               [{"title": "Wikipedia: Segment tree", "url": "https://en.wikipedia.org/wiki/Segment_tree"},
                {"title": "cp-algorithms: Segment Tree", "url": "https://cp-algorithms.com/data_structures/segment_tree.html"}], 1765)
b.use_case = '실시간 지표의 구간 최댓값, 자리 배정, 예약 한도 검사처럼 고치기와 묻기가 섞인 기능을 빠르게 만들 수 있어요.'
b.advanced = True

lab(b, chk, 'peak_between', '바뀌는 지표의 구간 최댓값',
    '서버 n 대의 응답 시간이 있습니다. 명령이 차례로 들어옵니다.\n\n- `set i v`: i번 서버의 값을 v 로 바꾸기\n- `peak l r`: l번부터 r번까지에서 가장 큰 값과 그 서버 번호 출력. 같은 값이면 번호가 작은 서버\n\n'
    '입력 첫 줄은 `n q`, 둘째 줄은 처음 값 n 개, 다음 q 줄은 명령입니다. `peak` 마다 `값 번호` 를 한 줄씩 출력하세요.'
    '\n\n입력 크기: n ≤ 200,000, q ≤ 50,000',
    '잎을 `size`번 자리부터 놓고 부모 `i` 에 자식 `2i`, `2i+1` 가운데 큰 것을 적습니다. 위치까지 함께 다루려면 (값, −번호) 를 견주면 됩니다. 두 수를 하나로 합쳐 `값 × 큰수 − 번호` 로 적으면 비교 한 번으로 끝나 더 빠릅니다.',
    r'''
import sys

def main():
    data = sys.stdin.read().split()
    if not data:
        return
    n, q = int(data[0]), int(data[1])
    M = n + 1                                  # 값 * M - 번호: 값이 먼저, 같으면 작은 번호가 크다
    tree = [0] * n + [int(v) * M - i for i, v in enumerate(data[2:2 + n], 1)]
    for i in range(n - 1, 0, -1):
        tree[i] = max(tree[2 * i], tree[2 * i + 1])
    out = []
    for k in range(2 + n, 2 + n + 3 * q, 3):
        x, y = int(data[k + 1]), int(data[k + 2])
        if data[k] == 'set':
            i = x - 1 + n
            tree[i] = y * M - x
            while i > 1:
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
        value = -(-best // M)                  # 올림: 번호가 1..n 이라 정확히 값이 된다
        out.append(f'{value} {value * M - best}')
    print('\n'.join(out))

main()
''',
    '고치기도 묻기도 O(log n). 최댓값처럼 순서가 상관없는 연산이면 n 이 2의 거듭제곱이 아니어도 이 배열 트리가 맞는다\n펜윅 트리의 "r 까지 - l 까지" 는 최댓값에 쓸 수 없다',
    '6 5\n40 90 25 90 10 70\npeak 1 6\npeak 3 6\nset 4 5\npeak 3 6\npeak 5 5\n',
    r'''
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
''', r'''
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
''', why='90 이 2번과 4번에 있어 앞의 2번을 고릅니다. 4번이 5 로 바뀌면 3~6번에서는 6번의 70 이 가장 큽니다')

lab(b, chk, 'first_fit', '들어갈 자리가 있는 첫 서버',
    '서버 n 대에 빈 메모리가 있습니다. 명령이 차례로 들어옵니다.\n\n- `run m`: 빈 메모리가 m 이상인 서버 중 **번호가 가장 작은** 서버에 작업을 넣고(빈 메모리가 m 줄어듦) 그 번호를 출력. 없으면 `wait` 를 출력하고 아무것도 바꾸지 않음\n- `end k`: 지금까지 나온 `run` 명령 가운데 k번째(`wait` 가 나온 것도 번호를 셈)의 작업을 끝내 메모리를 돌려줌(실제로 들어가 있고 아직 끝나지 않은 것만 나옴)\n\n'
    '입력 첫 줄은 `n q`, 둘째 줄은 빈 메모리 n 개, 다음 q 줄은 명령입니다.'
    '\n\n입력 크기: n, q ≤ 60,000',
    '마디마다 그 구간에서 **가장 큰 빈 메모리**를 적으세요. 뿌리가 m 보다 작으면 자리가 없습니다. 아니면 뿌리에서 내려가며, 왼쪽 자식이 m 이상이면 왼쪽으로, 아니면 오른쪽으로 갑니다. 도착한 잎이 답입니다. 번호 순서를 지키려면 잎의 수를 2의 거듭제곱으로 맞추세요.',
    r'''
import sys

def main():
    data = sys.stdin.read().split()
    if not data:
        return
    n, q = int(data[0]), int(data[1])
    size = 1
    while size < n:
        size *= 2
    tree = [-1] * (2 * size)                   # 남는 잎은 -1 이라 고르지 않는다
    tree[size:size + n] = map(int, data[2:2 + n])
    for i in range(size - 1, 0, -1):
        tree[i] = max(tree[2 * i], tree[2 * i + 1])

    def change(leaf, v):
        tree[leaf] += v
        while leaf > 1:
            leaf //= 2
            tree[leaf] = max(tree[2 * leaf], tree[2 * leaf + 1])

    jobs, out = [], []
    for k in range(2 + n, 2 + n + 2 * q, 2):
        x = int(data[k + 1])
        if data[k] == 'end':
            leaf, m = jobs[x - 1]
            change(leaf, m)
            continue
        if tree[1] < x:
            jobs.append(None)
            out.append('wait')
            continue
        i = 1
        while i < size:
            i *= 2                             # 왼쪽 자식
            if tree[i] < x:
                i += 1
        jobs.append((i, x))
        change(i, -x)
        out.append(str(i - size + 1))
    print('\n'.join(out))

main()
''',
    '찾기와 고치기 모두 O(log n). "조건에 맞는 첫 자리" 를 이진 탐색 + 구간 질문으로 풀면 O(log² n) 인데, 트리를 타고 내려가면 한 번에 된다',
    '4 7\n4 16 8 16\nrun 8\nrun 8\nrun 10\nrun 6\nrun 9\nend 1\nrun 5\n',
    r'''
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
''', r'''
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
''', why='8 은 2번에 두 번 들어가 2번이 찹니다. 10 은 4번에 가서 6 이 남고, 6 은 3번에 들어갑니다. 9 는 자리가 없고, 첫 작업이 끝나 2번에 8 이 생기니 5 는 2번입니다')

lab(b, chk, 'booking_limit', '한도를 넘지 않는 예약만 받기',
    '1번부터 n번까지 시간 칸이 있고, 칸마다 동시에 쓸 수 있는 GPU 는 C 장입니다. 예약 `l r g`(l번부터 r번 칸까지 g 장)이 차례로 들어옵니다. 받았을 때 **어느 칸도 C 를 넘지 않으면** 받고 `ok`, 넘는 칸이 있으면 거절하고 `no` 를 출력하세요. 거절한 예약은 자리를 차지하지 않습니다.\n\n'
    '입력 첫 줄은 `n q C`, 다음 q 줄은 예약입니다. 예약마다 한 줄씩 출력하고, 마지막 줄에 `peak 가장 붐비는 칸의 장수` 를 출력하세요.'
    '\n\n입력 크기: n ≤ 100,000, q ≤ 18,000',
    '"구간의 최댓값 묻기" 와 "구간 전체에 더하기" 가 함께 필요합니다. 마디가 통째로 덮이면 아래로 내려가지 말고 **그 마디의 값과 표시에만** 더하세요. 표시를 내려보내는 대신, 마디 값 = `두 자식 중 큰 값 + 자기 표시` 로 정하면 코드가 짧아집니다. 묻는 길에서 지나온 마디의 표시를 더해 주면 됩니다.',
    r'''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, q, C = data[:3]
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
        if l <= lo and hi <= r:
            top[i] += v
            plus[i] += v
            return
        mid = (lo + hi) // 2
        if l < mid:
            add(2 * i, lo, mid, l, r, v)
        if r > mid:
            add(2 * i + 1, mid, hi, l, r, v)
        top[i] = max(top[2 * i], top[2 * i + 1]) + plus[i]

    out = []
    for k in range(3, 3 + 3 * q, 3):
        l, r, g = data[k] - 1, data[k + 1], data[k + 2]
        if query(1, 0, size, l, r) + g <= C:
            add(1, 0, size, l, r, g)
            out.append('ok')
        else:
            out.append('no')
    print('\n'.join(out))
    print('peak', top[1])

main()
''',
    '예약마다 O(log n). 표시를 자식에게 내려보내지 않고 남겨 두는 방식(표시 영구화)이다\n"모두 v 로 바꾸기" 처럼 순서가 중요한 고치기가 섞이면 표시를 내려보내는 방식을 쓴다',
    '6 5 8\n1 4 5\n3 6 4\n5 6 8\n2 3 3\n4 5 1\n',
    r'''
def gen(r, n, q, C, w, g):
    o = [f'{n} {q} {C}']
    for _ in range(q): l = r.randint(1, n); o.append(f'{l} {min(n, l + r.randint(0, w))} {r.randint(1, g)}')
    return '\n'.join(o) + '\n'
def cases():
    r = random.Random(5)
    return ['1 2 3\n1 1 3\n1 1 1\n', '2 1 1\n1 2 5\n', gen(r, 5, 10, 6, 3, 4), gen(r, 7, 15, 10, 6, 5), gen(r, 100, 200, 30, 40, 9), gen(r, 1000, 400, 100, 500, 12)]
def big(): return gen(random.Random(6), 100000, 18000, 30000, 90000, 9)
''', r'''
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
''', why='둘째 예약은 3~4번에서 5 + 4 = 9 라 거절합니다. 5~6번은 비어 있어 8 장을 받고, 2~3번은 5 + 3 = 8 로 딱 맞습니다. 마지막은 5번이 이미 8 이라 거절합니다')

lab(b, chk, 'cover_area', '겹친 사각형들이 덮은 넓이',
    '무선 장비마다 신호가 닿는 사각형이 있습니다. 사각형들이 **한 번이라도 덮은 넓이**를 구하세요. 겹친 곳은 한 번만 셉니다. 사각형의 변은 모두 축과 나란합니다.\n\n'
    '입력 첫 줄은 n, 다음 n 줄은 `x1 y1 x2 y2`(x1 < x2, y1 < y2, 0 이상 10억 이하)입니다. 넓이를 출력하세요.'
    '\n\n입력 크기: n ≤ 12,000',
    '세로선을 왼쪽에서 오른쪽으로 쓸고 갑니다. 사각형의 왼쪽 변에서 y 구간을 덮고, 오른쪽 변에서 그 덮개를 걷습니다. 다음 변까지의 넓이는 `지금 덮인 y 길이 × x 차이` 입니다. "덮인 길이" 는 y 를 좌표 압축한 세그먼트 트리의 뿌리에서 읽습니다. 마디마다 **통째로 덮은 겹 수**를 적고, 0 보다 크면 길이 전체, 아니면 두 자식의 합입니다.',
    r'''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n = data[0]
    events, ys = [], set()
    for k in range(1, 1 + 4 * n, 4):
        x1, y1, x2, y2 = data[k:k + 4]
        events.append((x1, 1, y1, y2))
        events.append((x2, -1, y1, y2))
        ys.add(y1)
        ys.add(y2)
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
    for x, v, y1, y2 in events:
        area += length[1] * (x - before)
        before = x
        change(1, 0, size, index[y1], index[y2], v)
    print(area)

main()
''',
    '변 2n 개마다 O(log n). 걷는 구간은 언제나 전에 덮은 구간과 똑같아서 겹 수를 자식에게 내려보낼 필요가 없다\n스위프 라인 + 세그먼트 트리는 2차원 문제를 한 차원 줄이는 대표적인 짝이다',
    '3\n0 0 4 3\n2 1 6 5\n7 0 8 1\n',
    r'''
def gen(r, n, hi, w):
    o = [str(n)]
    for _ in range(n): x, y = r.randint(0, hi - 1), r.randint(0, hi - 1); o.append(f'{x} {y} {min(hi, x + r.randint(1, w))} {min(hi, y + r.randint(1, w))}')
    return '\n'.join(o) + '\n'
def cases():
    r = random.Random(7)
    return ['1\n0 0 1000000000 1000000000\n', '2\n0 0 2 2\n0 0 2 2\n', '2\n0 0 5 5\n1 1 2 2\n', '2\n0 0 2 2\n2 0 4 2\n', gen(r, 5, 8, 4), gen(r, 12, 20, 9), gen(r, 40, 60, 30), gen(r, 60, 10**9, 4 * 10**8)]
def big(): return gen(random.Random(8), 12000, 10**9, 3 * 10**8)
''', r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    R = [d[k:k + 4] for k in range(1, len(d), 4)]; X = sorted({v for a in R for v in (a[0], a[2])}); s = 0
    for p, q in zip(X, X[1:]):
        e = 0
        for y1, y2 in sorted((a[1], a[3]) for a in R if a[0] <= p and q <= a[2]):
            s += max(0, y2 - max(e, y1)) * (q - p); e = max(e, y2)
    print(s)
''', why='12 와 16 이 2 × 2 만큼 겹쳐 24 이고, 떨어진 1 을 더해 25 입니다')

if __name__ == '__main__':
    preview(b)
