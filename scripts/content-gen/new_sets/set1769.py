import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_kit import lab
# 세트 1769: 알고리즘 단원 219(기하와 게임) 코드 편집기 실습 4개. 이론은 1335.
b = SetBuilder(1769, '기하와 게임 풀기: 감싸는 울타리, 구역 안의 점, 가장 먼 두 거점, 돌 가져가기',
               '편집기에 파이썬 코드를 써서 외적과 XOR 로 네 문제를 풉니다. 흩어진 거점을 감싸는 볼록 껍질을 만들고, 볼록한 구역에 점이 들어 있는지 이진 탐색으로 답하고, 껍질 위를 돌며 가장 먼 두 거점을 찾고, 그런디 수로 돌 가져가기의 승부와 이기는 첫 수를 셉니다. 좌표는 모두 정수라 소수점이 필요 없습니다. 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 219, 219, '📐',
               [{"title": "Wikipedia: Convex hull algorithms", "url": "https://en.wikipedia.org/wiki/Convex_hull_algorithms"},
                {"title": "Wikipedia: Rotating calipers", "url": "https://en.wikipedia.org/wiki/Rotating_calipers"},
                {"title": "Wikipedia: Sprague–Grundy theorem", "url": "https://en.wikipedia.org/wiki/Sprague%E2%80%93Grundy_theorem"}], 1769)
b.use_case = '배달 구역 판정이나 서비스 지역의 바깥 경계 구하기를 외부 라이브러리 없이 정확한 정수 계산으로 할 수 있어요.'
b.advanced = True

lab(b, chk, 'fence', '모든 거점을 감싸는 울타리',
    '거점 n 곳을 모두 감싸는 가장 작은 **볼록 다각형**(볼록 껍질)을 구하세요. 껍질의 꼭짓점 수와 넓이의 **두 배**를 출력합니다. 변 위에 놓였을 뿐 꺾이지 않는 점은 꼭짓점이 아닙니다.\n\n'
    '입력 첫 줄은 n, 다음 n 줄은 `x y`(정수, 같은 점이 여러 번 나올 수 있음)입니다. `corners 꼭짓점수`, `area2 넓이의두배` 를 한 줄씩 출력하세요. 서로 다른 점이 하나면 꼭짓점 1개, 모두 한 줄에 있으면 양 끝 2개이고 넓이는 0 입니다.'
    '\n\n입력 크기: n ≤ 80,000',
    '같은 점을 지우고 (x, y) 순으로 정렬한 뒤, 왼쪽에서 오른쪽으로 가며 아래쪽 껍질을, 반대로 가며 위쪽 껍질을 만드세요. 마지막 두 점과 새 점의 외적이 0 이하이면 가운데 점을 뺍니다. 넓이의 두 배는 이웃한 꼭짓점의 `x1*y2 - x2*y1` 을 모두 더한 것입니다.',
    r'''
import sys

def half(points):                              # 한쪽 껍질. 마지막 점은 반대쪽이 다시 넣으므로 뺀다
    hull = []
    for x, y in points:
        while len(hull) >= 2:
            (ax, ay), (bx, by) = hull[-2], hull[-1]
            if (bx - ax) * (y - ay) - (by - ay) * (x - ax) > 0:
                break                          # 왼쪽으로 꺾이면 그대로 둔다
            hull.pop()
        hull.append((x, y))
    return hull[:-1]

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    points = sorted(set(zip(data[1::2], data[2::2])))
    hull = half(points) + half(points[::-1]) if len(points) > 1 else points
    area2 = 0
    for (ax, ay), (bx, by) in zip(hull, hull[1:] + hull[:1]):
        area2 += ax * by - bx * ay
    print('corners', len(hull))
    print('area2', area2)

main()
''',
    '정렬 O(n log n), 훑기는 점마다 한 번 들어가고 한 번 빠져 O(n)\n점 둘을 잇는 직선마다 나머지가 한쪽에 있는지 보면 O(n³) 이다',
    '8\n0 0\n4 0\n2 0\n4 3\n1 1\n0 3\n2 5\n0 0\n',
    r'''
def gen(r, n, hi): return f'{n}\n' + ''.join(f'{r.randint(-hi, hi)} {r.randint(-hi, hi)}\n' for _ in range(n))
def cases():
    r = random.Random(1)
    return ['1\n5 5\n', '3\n2 2\n2 2\n2 2\n', '2\n0 0\n3 4\n', '4\n0 0\n1 1\n3 3\n2 2\n', '3\n5 1\n5 9\n5 4\n', gen(r, 6, 3), gen(r, 20, 5), gen(r, 60, 6), gen(r, 60, 1000), gen(r, 90, 10**9)]
def big(): return gen(random.Random(2), 80000, 10**9)
''', r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    S = sorted(set(zip(d[1::2], d[2::2]))); E = []
    c = lambda a, b, p: (b[0] - a[0]) * (p[1] - a[1]) - (b[1] - a[1]) * (p[0] - a[0])
    D = lambda a, b: (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2
    if len(S) < 3 or not any(c(S[0], S[1], p) for p in S): print('corners', min(2, len(S))); print('area2', 0)
    else:
        for a in S:
            for b in S:
                if a != b and all(c(a, b, p) > 0 or (c(a, b, p) == 0 and D(a, p) + D(p, b) <= D(a, b)) for p in S): E.append((a, b))
        print('corners', len(E)); print('area2', sum(a[0] * b[1] - b[0] * a[1] for a, b in E))
''', why='꼭짓점은 (0,0), (4,0), (4,3), (2,5), (0,3) 이고 (2,0) 은 변 위에 있을 뿐입니다. 4 × 3 의 12 와 위쪽 삼각형 4 를 더한 16 의 두 배입니다')

lab(b, chk, 'zone_check', '구역 안의 점인지 바로 답하기',
    '볼록한 배달 구역의 꼭짓점 n 개가 **반시계 방향**으로 주어집니다(세 꼭짓점이 한 줄에 있는 일은 없음). 점마다 구역 안이면 `in`, 변이나 꼭짓점 위면 `edge`, 밖이면 `out` 을 출력하세요.\n\n입력 첫 줄은 `n q`(n ≥ 3), 다음 n 줄은 꼭짓점 `x y`, 다음 q 줄은 물어볼 점 `x y` 입니다.'
    '\n\n입력 크기: n, q ≤ 30,000',
    '변마다 확인하면 점 하나에 O(n) 입니다. 0번 꼭짓점에서 나머지로 선을 그으면 구역이 부채꼴 모양의 삼각형들로 나뉩니다. 점이 어느 부채꼴에 드는지 **외적의 부호로 이진 탐색**하고, 그 삼각형의 바깥 변과만 견주세요. 0번에서 뻗은 첫 변과 마지막 변 위의 점을 조심하세요.',
    r'''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, q = data[0], data[1]
    xs, ys = data[2:2 + 2 * n:2], data[3:3 + 2 * n:2]
    ox, oy = xs[0], ys[0]

    def cross(ax, ay, bx, by, px, py):         # a→b→p 가 왼쪽으로 돌면 양수
        return (bx - ax) * (py - ay) - (by - ay) * (px - ax)

    out = []
    for k in range(2 + 2 * n, 2 + 2 * n + 2 * q, 2):
        px, py = data[k], data[k + 1]
        first = cross(ox, oy, xs[1], ys[1], px, py)
        last = cross(ox, oy, xs[-1], ys[-1], px, py)
        if first < 0 or last > 0:              # 부채꼴 전체의 밖
            out.append('out')
            continue
        lo, hi = 1, n - 1                      # 점은 0→lo 의 왼쪽(또는 위), 0→hi 의 오른쪽(또는 위)
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if cross(ox, oy, xs[mid], ys[mid], px, py) >= 0:
                lo = mid
            else:
                hi = mid
        side = cross(xs[lo], ys[lo], xs[hi], ys[hi], px, py)
        if side < 0:
            out.append('out')
        elif side == 0 or first == 0 or last == 0:
            out.append('edge')
        else:
            out.append('in')
    print('\n'.join(out))

main()
''',
    '점마다 O(log n). 볼록하기 때문에 가능하다\n오목한 구역이면 점에서 한쪽으로 뻗은 선이 변을 홀수 번 지나는지 센다. 점마다 O(n)',
    '5 6\n0 0\n4 0\n6 3\n3 6\n0 4\n2 2\n4 0\n5 1\n0 5\n0 2\n6 5\n',
    r'''
import math
def poly(R, n, r):
    a = sorted(r.sample(range(3600000), n)); return [(round(R * math.cos(t * math.pi / 1800000)), round(R * math.sin(t * math.pi / 1800000))) for t in a]
def gen(r, P, q, hi):
    o = [f'{len(P)} {q}'] + [f'{x} {y}' for x, y in P]; n = len(P)
    for _ in range(q):
        t = r.random(); i = r.randrange(n)
        if t < .15: x, y = P[i]
        elif t < .3: x, y = [(u + v) // 2 for u, v in zip(P[i], P[i - 1])]
        else: x, y = r.randint(-hi, hi), r.randint(-hi, hi)
        o.append(f'{x} {y}')
    return '\n'.join(o) + '\n'
def cases():
    r = random.Random(3)
    return ['3 5\n0 0\n2 0\n0 2\n1 1\n0 1\n1 0\n3 0\n0 -1\n', gen(r, [(0, 0), (4, 0), (6, 2), (6, 6), (2, 8), (-2, 6), (-2, 2)], 60, 9), gen(r, [(5, 5), (-5, 5), (-5, -5), (5, -5)], 40, 7),
            gen(r, poly(1000000, 40, r), 200, 1000000), gen(r, poly(10**9, 200, r), 300, 10**9)]
def big(): r = random.Random(4); return gen(r, poly(10**13, 30000, r), 30000, 8 * 10**12)
''', r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    n, q = d[:2]; P = [(d[2 + 2 * i], d[3 + 2 * i]) for i in range(n)]
    for k in range(2 + 2 * n, len(d), 2):
        x, y = d[k:k + 2]
        m = min((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0]) for a, b in zip(P, P[1:] + P[:1]))
        print('in' if m > 0 else 'edge' if m == 0 else 'out')
''', why='(4,0) 은 꼭짓점, (0,2) 는 왼쪽 변 위입니다. (5,1) 은 (4,0)–(6,3) 변의 바깥이고 (0,5) 는 왼쪽 변을 늘인 곳에 있을 뿐 밖입니다')

lab(b, chk, 'far_pair', '가장 멀리 떨어진 두 거점',
    '거점 n 곳 중 가장 멀리 떨어진 두 곳의 거리의 **제곱**을 구하세요.\n\n입력 첫 줄은 n(2 이상), 다음 n 줄은 `x y`(정수, 같은 점이 있을 수 있음)입니다.'
    '\n\n입력 크기: n ≤ 50,000',
    '가장 먼 두 점은 반드시 볼록 껍질의 꼭짓점입니다. 껍질의 꼭짓점도 많을 수 있으니 모두 짝짓지 말고, 변 하나를 돌려 가며 **그 변에서 가장 먼 꼭짓점**을 함께 한 방향으로만 옮기세요(회전하는 캘리퍼스). 변에서 먼 정도는 외적의 크기로 견줍니다. 점이 모두 한 줄에 있는 경우도 확인하세요.',
    r'''
import sys

def half(points):
    hull = []
    for x, y in points:
        while len(hull) >= 2:
            (ax, ay), (bx, by) = hull[-2], hull[-1]
            if (bx - ax) * (y - ay) - (by - ay) * (x - ax) > 0:
                break
            hull.pop()
        hull.append((x, y))
    return hull[:-1]

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    points = sorted(set(zip(data[1::2], data[2::2])))
    hull = half(points) + half(points[::-1]) if len(points) > 1 else points
    n = len(hull)
    best = 0
    j = 1 % n
    for i in range(n):
        ax, ay = hull[i]
        bx, by = hull[(i + 1) % n]
        dx, dy = bx - ax, by - ay
        while True:                            # 변 i 에서 더 멀어지는 동안 맞은편 점을 옮긴다
            cx, cy = hull[j]
            nx, ny = hull[(j + 1) % n]
            if dx * (ny - cy) - dy * (nx - cx) <= 0:
                break
            j = (j + 1) % n
        best = max(best, (ax - cx) ** 2 + (ay - cy) ** 2, (bx - cx) ** 2 + (by - cy) ** 2)
    print(best)

main()
''',
    '껍질 O(n log n) + 캘리퍼스 O(껍질 크기). 맞은편 점은 한 바퀴만 돈다\n모든 쌍을 견주면 O(n²). 껍질만 구해 모두 짝지어도 점들이 둥글게 놓이면 여전히 O(n²) 이다',
    '6\n0 0\n5 1\n3 3\n6 5\n-1 4\n2 2\n',
    r'''
import math
def gen(r, n, hi): return f'{n}\n' + ''.join(f'{r.randint(-hi, hi)} {r.randint(-hi, hi)}\n' for _ in range(n))
def ring(r, n, R):
    o = [str(n)]
    for _ in range(n): t = r.random() * 2 * math.pi; o.append(f'{round(R * math.cos(t))} {round(R * math.sin(t))}')
    return '\n'.join(o) + '\n'
def cases():
    r = random.Random(5)
    return ['2\n1 1\n1 1\n', '2\n0 0\n3 4\n', '4\n0 0\n2 2\n5 5\n1 1\n', '4\n0 0\n4 0\n4 4\n0 4\n', gen(r, 5, 4), gen(r, 8, 6), gen(r, 30, 8), gen(r, 300, 1000), ring(r, 200, 10**6), ring(r, 500, 10**9)] + [ring(r, r.randint(3, 9), 50) for _ in range(6)]
def big(): return ring(random.Random(6), 50000, 10**13)
''', r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    P = list(zip(d[1::2], d[2::2])); m = 0
    for x, y in P:
        for u, v in P:
            if (x - u) ** 2 + (y - v) ** 2 > m: m = (x - u) ** 2 + (y - v) ** 2
    print(m)
''', why='(0,0) 과 (6,5) 가 36 + 25 = 61 로 가장 멉니다')

lab(b, chk, 'stone_game', '이기는 첫 수는 몇 가지일까',
    '돌무더기가 여러 개 있습니다. 둘이 번갈아 **무더기 하나를 골라** 정해진 개수 가운데 하나만큼 가져갑니다. 더 가져갈 수 없는 쪽이 집니다. 둘 다 최선을 다할 때 먼저 하는 쪽이 이기면 이기는 **첫 수의 가짓수**(어느 무더기에서 몇 개)를, 지면 `0` 을 출력하세요. 크기가 같은 무더기라도 서로 다른 무더기로 칩니다.\n\n'
    '입력 첫 줄은 `s n T`, 둘째 줄은 가져갈 수 있는 개수 s 개(서로 다름), 다음 T 줄은 한 판의 무더기 n 개의 돌 수(0 이상 10만 이하)입니다. 판마다 한 줄씩 출력하세요.'
    '\n\n입력 크기: s, n ≤ 6, T ≤ 4,000',
    '무더기 하나짜리 게임에서 돌 x 개의 **그런디 수**는 "한 번에 갈 수 있는 곳들의 그런디 수에 없는 가장 작은 0 이상의 수" 입니다. 여러 무더기는 그런디 수를 모두 XOR 한 값이 0 이면 지는 자리입니다. 이기는 첫 수는 무더기 하나를 옮겨 **전체 XOR 을 0 으로** 만드는 수입니다. 무더기마다 몇 가지인지 세면 됩니다.',
    r'''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    s, n, T = data[:3]
    takes = sorted(data[3:3 + s])
    piles = data[3 + s:]
    N = max(piles)
    grundy = [0] * (N + 1)
    for x in range(1, N + 1):
        seen = {grundy[x - t] for t in takes if t <= x}
        g = 0
        while g in seen:
            g += 1
        grundy[x] = g
    out = []
    for k in range(0, n * T, n):
        game = piles[k:k + n]
        total = 0
        for x in game:
            total ^= grundy[x]
        ways = 0
        if total:
            for x in game:
                want = total ^ grundy[x]       # 이 무더기가 이 값이 되면 전체가 0
                for t in takes:
                    if t <= x and grundy[x - t] == want:
                        ways += 1
        out.append(ways)
    print('\n'.join(map(str, out)))

main()
''',
    '표 O(가장 큰 무더기 × s), 판마다 O(n × s)\n무더기를 묶어 한꺼번에 상태로 보면 상태가 (크기)^n 개로 터진다. 서로 상관없는 게임들은 XOR 로 합칠 수 있다는 것이 스프라그-그런디 정리다',
    '3 3 4\n1 3 4\n1 2 5\n2 2 7\n3 5 8\n0 7 9\n',
    r'''
def gen(r, s, n, T, hi, tk):
    return f'{s} {n} {T}\n' + ' '.join(map(str, r.sample(range(1, tk + 1), s))) + '\n' + ''.join(' '.join(str(r.randint(0, hi)) for _ in range(n)) + '\n' for _ in range(T))
def cases():
    r = random.Random(7)
    return ['1 1 3\n2\n0\n1\n2\n', gen(r, 2, 2, 20, 12, 5), gen(r, 3, 3, 30, 9, 6), gen(r, 1, 3, 20, 8, 3), gen(r, 4, 3, 30, 11, 7), gen(r, 4, 1, 40, 60, 12)]
def big(): return gen(random.Random(8), 6, 5, 4000, 100000, 40)
''', r'''
import sys
sys.setrecursionlimit(10**6)
d = list(map(int, sys.stdin.read().split()))
if d:
    s, n, T = d[:3]; S = d[3:3 + s]; M = {}
    if max(d[3 + s:]) > 1000:
        for k in range(3 + s, len(d), n):  # 크기의 조합 전체는 메모리에도 담기지 않으니, 판마다 그런디 표를 다시 만드는 풀이의 시간을 잰다
            p = d[k:k + n]; g = []
            for x in range(max(p) + 1): e = {g[x - t] for t in S if t <= x}; g.append(next(v for v in range(9) if v not in e))
        sys.exit()
    def win(p):
        p = tuple(sorted(p))
        if p not in M: M[p] = any(not win(p[:i] + (x - t,) + p[i + 1:]) for i, x in enumerate(p) for t in S if t <= x)
        return M[p]
    for k in range(3 + s, len(d), n):
        p = tuple(d[k:k + n]); print(sum(not win(p[:i] + (x - t,) + p[i + 1:]) for i, x in enumerate(p) for t in S if t <= x))
''', why='1, 3, 4개를 가져갈 때 돌 0~9개의 그런디 수는 0 1 0 1 2 3 2 0 1 0 입니다. 첫 판은 1 XOR 0 XOR 3 = 2 라, 5개에서 4개를 가져가 1개로 만드는 한 가지뿐입니다')

if __name__ == '__main__':
    preview(b)
