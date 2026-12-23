import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1345: 알고리즘 단원 219(기하와 게임) 첫 실습 4개. 이론 1335 와 실습 1769 사이.
# 겹침: 1769 는 볼록 껍질·점 판정·가장 먼 두 점·님. 여기는 그 부품인 외적 부호, 넓이, 선분 교차, 지는 자리 표.
b = SetBuilder(1345, '기하와 게임 첫 실습: 도는 방향, 넓이, 만나는 선분, 지는 자리',
               '좌표 문제의 부품을 하나씩 만듭니다. 외적 하나로 왼쪽으로 도는지 오른쪽으로 도는지 가리고, 다각형의 넓이를 정수로 구하고, 두 선분이 만나는지 봅니다. 마지막은 게임에서 이기는 자리와 지는 자리를 표로 채우는 문제입니다.',
               'linux', '알고리즘', 219, 219, '📏',
               [{"title": "Wikipedia: Cross product", "url": "https://en.wikipedia.org/wiki/Cross_product"},
                {"title": "Wikipedia: Shoelace formula", "url": "https://en.wikipedia.org/wiki/Shoelace_formula"}], 1345)
b.use_case = '지도 위의 구역과 경로가 겹치는지 같은 문제를 소수점 오차 없이 정수 계산만으로 답할 수 있어요.'

fn(b, 'which_turn', '왼쪽으로 도는가 오른쪽으로 도는가', 'a, b, c',
    r'''
로봇이 점 `a` 에서 `b` 로, `b` 에서 `c` 로 갑니다. 점은 `[x, y]` 이고 x 는 오른쪽, y 는 위쪽으로 커집니다. `b` 에서 **왼쪽**으로 돌면 `"L"`, **오른쪽**으로 돌면 `"R"`, 곧게 가거나 되돌아가면 `"S"` 를 반환하세요.

a 에서 b 로 가는 화살표를 `(x1, y1)`, a 에서 c 로 가는 화살표를 `(x2, y2)` 라 하면 **외적** `x1 × y2 - y1 × x2` 의 부호가 답입니다. 양수면 왼쪽, 음수면 오른쪽, 0 이면 한 직선입니다.
''', r'''
좌표는 절댓값 10⁹ 이하의 정수, `a` 와 `b` 는 다른 점
''',
    [([0, 0], [2, 0], [2, 3]),
     ([0, 0], [0, 5], [1, 9]),
     ([1, 1], [2, 2], [5, 5])],
    ['오른쪽으로 가다 위로 꺾습니다. 외적은 2 × 3 - 0 × 2 = 6 으로 양수라 **L** 입니다.',
     '위로 가다 오른쪽으로 기웁니다. 외적은 0 × 9 - 5 × 1 = -5 로 음수라 **R** 입니다.',
     '세 점이 한 직선 위에 있습니다. 외적은 1 × 4 - 1 × 4 = 0 이라 **S** 입니다.'],
    '화살표는 도착점에서 출발점을 뺀 것입니다. a 에서 b 는 `(b[0] - a[0], b[1] - a[1])` 입니다. 각도나 기울기를 구할 필요가 없고, 나누기가 없어 세로로 곧은 선도 문제없습니다.',
    r'''
def cross(a, b, c):
    """a->b 와 a->c 의 외적"""
    #< 두 화살표를 구해 외적 돌려주기 | return 0
    x1, y1 = b[0] - a[0], b[1] - a[1]
    x2, y2 = c[0] - a[0], c[1] - a[1]
    return x1 * y2 - y1 * x2
    #>

def solution(a, b, c):
    value = cross(a, b, c)
    if value > 0:
        return 'L'
    return 'R' if value < 0 else 'S'
''', r'''
정수만 쓰므로 오차가 없다. 기울기를 나눠 견주면 큰 좌표에서 틀릴 수 있다
외적의 크기는 삼각형 ABC 넓이의 두 배다
''',
    gen=r'''
def cases():
    r = random.Random(1)
    def g(n, m):
        o = []
        while len(o) < n:
            p = [r.randint(-m, m) for _ in range(6)]
            if p[:2] != p[2:4]: o.append(' '.join(map(str, p)))
        return '\n'.join(o) + '\n'
    return ['0 0 1 0 0 0\n', '0 0 1 0 2 0\n', '3 3 1 3 1 0\n', '-1000000000 -1000000000 1000000000 1000000000 999999999 999999998\n0 0 999999999 1000000000 999999998 999999999\n', g(300, 2), g(1000, 10**9)]
_c = cases
def cases(): return [x + "\n" for c in _c() for x in c.split("\n") if x.strip()][:30]
''',
    read='(I(t[0:2]), I(t[2:4]), I(t[4:6]))', show='str(r)', big=False,
    brute=r'''
import sys
from fractions import Fraction as F
for l in sys.stdin.read().splitlines():
    ax, ay, bx, by, cx, cy = map(int, l.split())
    if ax == bx: s = (cx < ax) - (cx > ax); s = s if by > ay else -s
    else:
        y = F(by - ay, bx - ax) * (cx - ax) + ay
        s = (cy > y) - (cy < y); s = s if bx > ax else -s
    print('RSL'[s + 1])
''')

fn(b, 'polygon_area', '다각형의 넓이', 'points',
    r'''
구역의 꼭짓점 `[x, y]` 가 둘레를 따라 차례로 `points` 에 들어 있습니다(시계 방향일 수도, 반대일 수도 있음). 구역의 **넓이**를 반환하세요.

신발끈 공식을 씁니다. 이웃한 두 꼭짓점마다 `x1 × y2 - x2 × y1` 을 모두 더하고, 절댓값을 2 로 나눕니다. **마지막 꼭짓점과 첫 꼭짓점**도 이웃입니다.
''', r'''
3 ≤ `points` 의 길이 ≤ 1,000
좌표는 절댓값 10⁹ 이하의 정수
''',
    [([[0, 0], [4, 0], [4, 3], [0, 3]],),
     ([[0, 0], [1, 0], [0, 1]],)],
    ['- (0,0)과 (4,0): 0, (4,0)과 (4,3): 12, (4,3)과 (0,3): 12, (0,3)과 (0,0): 0\n- 합 24 를 2 로 나누면 **12.0**\n\n가로 4, 세로 3 인 직사각형의 넓이와 같습니다.',
     '0 + 1 + 0 = 1 을 2 로 나눠 **0.5** 입니다.'],
    '다음 꼭짓점의 번호를 `(i + 1) % n` 으로 하면 마지막 다음이 0번이 됩니다. `points[i]` 와 `points[(i + 1) % n]` 의 외적을 `twice` 에 모으세요. 절댓값과 나누기는 마지막에 한 번만 합니다.',
    r'''
def solution(points):
    n = len(points)
    twice = 0                          # 넓이의 두 배(부호 있음)
    #< 이웃한 두 꼭짓점마다 외적을 더하기
    for i in range(n):
        x1, y1 = points[i]
        x2, y2 = points[(i + 1) % n]
        twice += x1 * y2 - x2 * y1
    #>
    return abs(twice) / 2
''', r'''
꼭짓점을 한 번 도니 O(n)
방향이 반대면 합의 부호만 바뀌므로 절댓값을 쓴다
''',
    gen=r'''
def cases():
    r = random.Random(2)
    def g(n, m):  # x 가 늘어나는 아래쪽·위쪽 경계로 만든 단순 다각형
        k = n // 2; xs = sorted(r.sample(range(-m, m), k))
        lo = [(x, r.randint(-m, -1)) for x in xs]; hi = [(x, r.randint(1, m)) for x in xs][::-1]
        p = lo + hi
        if r.random() < .5: p = p[::-1]
        return '%d\n' % len(p) + ''.join('%d %d\n' % q for q in p)
    return ['3\n0 0\n1 0\n0 1\n', '3\n0 0\n0 1\n1 0\n', '4\n-1000000000 -1000000000\n1000000000 -1000000000\n1000000000 1000000000\n-1000000000 999999999\n', g(6, 10), g(10, 10), g(100, 1000), g(1000, 10**9)]
''',
    read='([I(t[i:i + 2]) for i in range(1, len(t), 2)],)', show='str(r)', big=False,
    brute=r'''
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
        import sys
        from fractions import Fraction as F
        d = list(map(int, sys.stdin.read().split()))
        if d:
            p = list(zip(d[1::2], d[2::2]))
            s = abs(sum(F(b[0] - a[0]) * (a[1] + b[1]) / 2 for a, b in zip(p, p[1:] + p[:1])))  # 사다리꼴
            print('%d.%d' % (s // 1, s % 1 * 10))
    return out.getvalue()
_s = solve
def solve(x): return str(float(_s(x)))
''')

fn(b, 'segments_meet', '두 케이블이 만나는가', 'a, b, c, d',
    r'''
케이블 두 개가 곧은 선분으로 놓여 있습니다. 하나는 점 `a` 에서 `b` 까지, 다른 하나는 `c` 에서 `d` 까지입니다(점은 `[x, y]`). 두 선분이 **한 점이라도** 함께 가지면 `True`, 아니면 `False` 를 반환하세요. 끝점이 닿기만 해도, 한 직선 위에서 겹쳐도 만나는 것입니다.

c 와 d 가 직선 ab 의 **서로 다른 쪽**에 있고, a 와 b 도 직선 cd 의 서로 다른 쪽에 있으면 엇갈립니다. 어느 쪽인지 알려 주는 `side` 와 범위를 확인하는 `inside` 는 써 두었습니다.
''', r'''
좌표는 절댓값 10⁹ 이하의 정수, 길이가 0 인 선분은 없음
''',
    [([0, 0], [4, 4], [0, 4], [4, 0]),
     ([0, 0], [2, 0], [3, 0], [5, 0]),
     ([0, 0], [2, 0], [2, 0], [2, 5])],
    ['X 자로 엇갈립니다. 답은 **True** 입니다.',
     '한 직선 위에 있지만 2 와 3 사이가 떨어져 있습니다. 답은 **False** 입니다.',
     '(2, 0) 에서 끝점끼리 닿습니다. 답은 **True** 입니다.'],
    '`side` 네 개를 구합니다. ab 에서 본 c 와 d, cd 에서 본 a 와 b 입니다. 앞의 둘이 다르고 뒤의 둘도 다르면 `True` 입니다. 그 밖에는 어떤 점의 `side` 가 0(직선 위)이면서 상대 선분의 가로·세로 범위 안에 있을 때만 만납니다. 범위 확인은 `inside` 를 쓰세요.',
    r'''
def side(p, q, r):
    """직선 pq 에서 r 이 왼쪽이면 1, 오른쪽이면 -1, 위에 있으면 0"""
    v = (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return (v > 0) - (v < 0)

def inside(p, q, r):
    """r 이 p 와 q 를 마주 보는 꼭짓점으로 하는 사각형 안(테두리 포함)에 있는가"""
    return (min(p[0], q[0]) <= r[0] <= max(p[0], q[0]) and
            min(p[1], q[1]) <= r[1] <= max(p[1], q[1]))

def solution(a, b, c, d):
    #< side 네 개로 엇갈림을 보고, 0 인 점은 inside 로 확인하기 | return False
    c1, d1 = side(a, b, c), side(a, b, d)
    a1, b1 = side(c, d, a), side(c, d, b)
    if c1 != d1 and a1 != b1:
        return True
    return ((c1 == 0 and inside(a, b, c)) or (d1 == 0 and inside(a, b, d)) or
            (a1 == 0 and inside(c, d, a)) or (b1 == 0 and inside(c, d, b)))
    #>
''', r'''
교점의 좌표를 구하지 않으니 나누기도 오차도 없다
한 직선 위에 떨어져 놓인 두 선분은 side 가 모두 0 이라 엇갈림 조건만으로는 가릴 수 없다. inside 가 필요한 까닭이다
''',
    gen=r'''
def cases():
    r = random.Random(3)
    def g(n, m):
        o = []
        while len(o) < n:
            p = [r.randint(-m, m) for _ in range(8)]
            if p[:2] != p[2:4] and p[4:6] != p[6:]: o.append(' '.join(map(str, p)))
        return '\n'.join(o) + '\n'
    return ['0 0 4 0 1 0 2 0\n', '0 0 4 0 2 0 2 3\n', '0 0 0 3 0 4 0 9\n', '0 0 4 0 5 1 5 -1\n', g(500, 2), g(500, 4), g(1000, 10**9)]
_c = cases
def cases(): return [x + "\n" for c in _c() for x in c.split("\n") if x.strip()][:30]
''',
    read='(I(t[0:2]), I(t[2:4]), I(t[4:6]), I(t[6:8]))', show="'yes' if r else 'no'", big=False,
    brute=r'''
import sys
from fractions import Fraction as F
for l in sys.stdin.read().splitlines():
    x1, y1, x2, y2, x3, y3, x4, y4 = map(int, l.split())
    dx, dy, ex, ey, fx, fy = x2 - x1, y2 - y1, x4 - x3, y4 - y3, x3 - x1, y3 - y1
    det = dx * ey - dy * ex
    if det:
        t, u = F(fx * ey - fy * ex, det), F(fx * dy - fy * dx, det)
        ok = 0 <= t <= 1 and 0 <= u <= 1
    elif fx * dy != fy * dx: ok = False
    else:
        a, b = sorted([(x1, y1), (x2, y2)]); c, d = sorted([(x3, y3), (x4, y4)])
        ok = max(a, c) <= min(b, d)
    print('yes' if ok else 'no')
''')

fn(b, 'losing_spots', '지는 자리를 표로 채우기', 'n, moves',
    r'''
돌 `n` 개를 두 사람이 번갈아 가져갑니다. 한 번에 가져갈 수 있는 개수가 `moves` 에 정해져 있고, **가져갈 수 없는 사람이 집니다**. 둘 다 가장 잘 둘 때 먼저 두는 사람이 이기면 `True`, 지면 `False` 를 반환하세요.

표 `win[i]` 는 "돌이 i 개 남았을 때 지금 둘 사람이 이기는가" 입니다. 돌이 0개면 가져갈 것이 없어 집니다.
''', r'''
1 ≤ `n` ≤ 1,000
1 ≤ `moves` 의 길이 ≤ 10, 각각 1 이상 29 이하
''',
    [(2, [1, 3, 4]),
     (5, [1, 3, 4])],
    ['2개일 때는 1개만 가져갈 수 있습니다. 남은 1개를 상대가 가져가 버리니 답은 **False** 입니다.',
     '3개를 가져가면 상대에게 2개가 남습니다. 2개는 지는 자리이니 답은 **True** 입니다.'],
    '상대를 **지는 자리**에 놓을 수 있으면 이기는 자리입니다. 가져갈 개수 m 마다 `i - m` 이 0 이상이고 `win[i - m]` 이 `False` 인 것이 하나라도 있는지 보세요. 모두 `True` 거나 가져갈 수 없으면 지는 자리입니다.',
    r'''
def solution(n, moves):
    win = [False] * (n + 1)            # 0개면 진다
    for i in range(1, n + 1):
        #< 상대를 지는 자리에 놓을 수 있으면 win[i] 를 True 로 | pass
        for m in moves:
            if i >= m and not win[i - m]:
                win[i] = True
                break
        #>
    return win[n]
''', r'''
O(n x 가져가는 방법 수). 게임을 동적 계획법으로 푸는 것이다
1, 2, 3개를 가져갈 수 있으면 지는 자리가 4개마다 나온다. 표를 찍어 규칙을 찾는 것이 게임 문제의 좋은 출발점이다
''',
    gen=r'''
def cases():
    r = random.Random(4)
    def g(n): return '%d\n%s\n' % (n, ' '.join(map(str, r.sample(range(1, 30), r.randint(1, 10)))))
    return ['1\n1\n', '1\n2\n', '12\n1 2 3\n', '9\n2\n', '15\n5 3\n', g(50), g(200), g(1000), g(1000)]
_c = cases
def cases(): return [f'{n} ' + ' '.join(c.split()[1:]) + '\n' for c in _c() for n in range(max(1, int(c.split()[0]) - 4), int(c.split()[0]) + 1)][-40:]
''',
    read='(int(t[0]), I(t[1:]))', show="'W' if r else 'L'", big=False,
    brute=r'''
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
        import sys
        d = list(map(int, sys.stdin.read().split()))
        if d:
            g = [0]
            for i in range(1, d[0] + 1):  # 스프라그-그런디 수
                s = {g[i - m] for m in d[1:] if m <= i}; k = 0
                while k in s: k += 1
                g.append(k)
            print(''.join('W' if x else 'L' for x in g[1:]))
    return out.getvalue()
_s = solve
def solve(x): return _s(x).strip()[-1]
''')

if __name__ == '__main__':
    preview(b)
