import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_kit import first
# 세트 1345: 알고리즘 단원 219(기하와 게임) 첫 실습 4개. 이론 1335 와 실습 1769 사이.
# 겹침: 1769 는 볼록 껍질·점 판정·가장 먼 두 점·님. 여기는 그 부품인 외적 부호, 넓이, 선분 교차, 지는 자리 표.
b = SetBuilder(1345, '기하와 게임 첫 실습: 도는 방향, 넓이, 만나는 선분, 지는 자리',
               '좌표 문제의 부품을 하나씩 만듭니다. 외적 하나로 왼쪽으로 도는지 오른쪽으로 도는지 가리고, 다각형의 넓이를 정수로 구하고, 두 선분이 만나는지 봅니다. 마지막은 게임에서 이기는 자리와 지는 자리를 표로 채우는 문제입니다.',
               'linux', '알고리즘', 219, 219, '📏',
               [{"title": "Wikipedia: Cross product", "url": "https://en.wikipedia.org/wiki/Cross_product"},
                {"title": "Wikipedia: Shoelace formula", "url": "https://en.wikipedia.org/wiki/Shoelace_formula"}], 1345)
b.use_case = '지도 위의 구역과 경로가 겹치는지 같은 문제를 소수점 오차 없이 정수 계산만으로 답할 수 있어요.'

first(b, chk, 'which_turn', '왼쪽으로 도는가 오른쪽으로 도는가',
      '로봇이 점 A 에서 B 로, B 에서 C 로 갑니다. B 에서 **왼쪽**으로 돌면 `L`, **오른쪽**으로 돌면 `R`, 곧게 가거나 되돌아가면 `S` 를 출력하세요. x 는 오른쪽, y 는 위쪽으로 커집니다.\n\nA 에서 B 로 가는 화살표를 `(x1, y1)`, A 에서 C 로 가는 화살표를 `(x2, y2)` 라 하면 **외적** `x1 × y2 - y1 × x2` 의 부호가 답입니다. 양수면 왼쪽, 음수면 오른쪽, 0 이면 한 직선입니다.\n\n입력은 줄마다 `ax ay bx by cx cy` 입니다.\n\n입력 크기: 1,000줄 이하, 좌표는 절댓값 10⁹ 이하의 정수, A 와 B 는 다른 점',
      '화살표는 도착점에서 출발점을 뺀 것입니다. A 에서 B 는 `(bx - ax, by - ay)` 입니다. 각도나 기울기를 구할 필요가 없고, 나누기가 없어 세로로 곧은 선도 문제없습니다.',
      '''
import sys

def cross(ax, ay, bx, by, cx, cy):
    """A->B 와 A->C 의 외적"""
    #< 두 화살표를 구해 외적 돌려주기 | return 0
    x1, y1 = bx - ax, by - ay
    x2, y2 = cx - ax, cy - ay
    return x1 * y2 - y1 * x2
    #>

def main():
    for line in sys.stdin.read().splitlines():
        value = cross(*map(int, line.split()))
        print('L' if value > 0 else 'R' if value < 0 else 'S')

main()
''',
      '정수만 쓰므로 오차가 없다. 기울기를 나눠 견주면 큰 좌표에서 틀릴 수 있다\n외적의 크기는 삼각형 ABC 넓이의 두 배다',
      '0 0 2 0 2 3\n0 0 0 5 1 9\n1 1 2 2 5 5\n',
      '''
def cases():
    r = random.Random(1)
    def g(n, m):
        o = []
        while len(o) < n:
            p = [r.randint(-m, m) for _ in range(6)]
            if p[:2] != p[2:4]: o.append(' '.join(map(str, p)))
        return '\\n'.join(o) + '\\n'
    return ['0 0 1 0 0 0\\n', '0 0 1 0 2 0\\n', '3 3 1 3 1 0\\n', '-1000000000 -1000000000 1000000000 1000000000 999999999 999999998\\n0 0 999999999 1000000000 999999998 999999999\\n', g(300, 2), g(1000, 10**9)]
''',
      '''
import sys
from fractions import Fraction as F
for l in sys.stdin.read().splitlines():
    ax, ay, bx, by, cx, cy = map(int, l.split())
    if ax == bx: s = (cx < ax) - (cx > ax); s = s if by > ay else -s
    else:
        y = F(by - ay, bx - ax) * (cx - ax) + ay
        s = (cy > y) - (cy < y); s = s if bx > ax else -s
    print('RSL'[s + 1])
''', why='오른쪽으로 가다 위로 꺾으면 왼쪽(L), 위로 가다 오른쪽으로 기울면 오른쪽(R), 셋째는 한 직선입니다')

first(b, chk, 'polygon_area', '다각형의 넓이',
      '구역의 꼭짓점이 둘레를 따라 차례로 주어집니다. 구역의 넓이를 출력하세요. 소수점 아래는 0 이거나 0.5 뿐이니 **항상 소수 첫째 자리까지**(`12.0`, `3.5`) 적습니다.\n\n신발끈 공식: 이웃한 두 꼭짓점마다 `x1 × y2 - x2 × y1` 을 모두 더하고, 절댓값을 2 로 나눕니다. **마지막 꼭짓점과 첫 꼭짓점**도 이웃입니다.\n\n입력 첫 줄은 꼭짓점 수 n, 다음 n 줄은 `x y` 입니다. 시계 방향일 수도, 반대일 수도 있습니다.\n\n입력 크기: 3 ≤ n ≤ 1,000, 좌표는 절댓값 10⁹ 이하의 정수',
      '다음 꼭짓점의 번호를 `(i + 1) % n` 으로 하면 마지막 다음이 0번이 됩니다. 합을 `twice` 에 모으세요. 출력은 써 두었는데, 실수로 나누면 큰 수에서 끝자리가 틀리므로 몫과 나머지로 적습니다.',
      '''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n = data[0]
    pts = [(data[1 + 2 * i], data[2 + 2 * i]) for i in range(n)]
    twice = 0                          # 넓이의 두 배(부호 있음)
    #< 이웃한 두 꼭짓점마다 외적을 더하기
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        twice += x1 * y2 - x2 * y1
    #>
    twice = abs(twice)
    print(f"{twice // 2}.{'5' if twice % 2 else '0'}")

main()
''',
      'O(n). 오목한 모양에서도 맞는다. 변끼리 엇갈리는 모양에서는 쓸 수 없다\n부호가 양수면 꼭짓점이 시계 반대 방향으로 주어진 것이다',
      '4\n0 0\n4 0\n4 3\n0 3\n',
      '''
def cases():
    r = random.Random(2)
    def g(n, m):  # x 가 늘어나는 아래쪽·위쪽 경계로 만든 단순 다각형
        k = n // 2; xs = sorted(r.sample(range(-m, m), k))
        lo = [(x, r.randint(-m, -1)) for x in xs]; hi = [(x, r.randint(1, m)) for x in xs][::-1]
        p = lo + hi
        if r.random() < .5: p = p[::-1]
        return '%d\\n' % len(p) + ''.join('%d %d\\n' % q for q in p)
    return ['3\\n0 0\\n1 0\\n0 1\\n', '3\\n0 0\\n0 1\\n1 0\\n', '4\\n-1000000000 -1000000000\\n1000000000 -1000000000\\n1000000000 1000000000\\n-1000000000 999999999\\n', g(6, 10), g(10, 10), g(100, 1000), g(1000, 10**9)]
''',
      '''
import sys
from fractions import Fraction as F
d = list(map(int, sys.stdin.read().split()))
if d:
    p = list(zip(d[1::2], d[2::2]))
    s = abs(sum(F(b[0] - a[0]) * (a[1] + b[1]) / 2 for a, b in zip(p, p[1:] + p[:1])))  # 사다리꼴
    print('%d.%d' % (s // 1, s % 1 * 10))
''', why='가로 4, 세로 3 인 직사각형입니다')

first(b, chk, 'segments_meet', '두 케이블이 만나는가',
      '케이블 두 개가 곧은 선분으로 놓여 있습니다. 두 선분이 **한 점이라도** 함께 가지면 `yes`, 아니면 `no` 를 출력하세요. 끝점이 닿기만 해도, 한 직선 위에서 겹쳐도 만나는 것입니다.\n\n선분 AB 와 CD 에서 C 와 D 가 직선 AB 의 **서로 다른 쪽**에 있고, A 와 B 도 직선 CD 의 서로 다른 쪽에 있으면 엇갈립니다. 외적의 부호를 돌려주는 `side` 는 써 두었습니다.\n\n입력은 줄마다 `ax ay bx by cx cy dx dy` 입니다.\n\n입력 크기: 1,000줄 이하, 좌표는 절댓값 10⁹ 이하의 정수, 길이가 0 인 선분은 없음',
      '`side` 네 개를 구합니다: AB 에서 본 C 와 D, CD 에서 본 A 와 B. 앞의 둘이 다르고 뒤의 둘도 다르면 `True` 입니다. 그 밖에는 어떤 점의 `side` 가 0(직선 위)이면서 상대 선분의 가로·세로 범위 안에 있을 때만 만납니다. 범위 확인은 `inside` 를 쓰세요.',
      '''
import sys

def side(p, q, r):
    """직선 pq 에서 r 이 왼쪽이면 1, 오른쪽이면 -1, 위에 있으면 0"""
    v = (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return (v > 0) - (v < 0)

def inside(p, q, r):
    """r 이 p 와 q 를 마주 보는 꼭짓점으로 하는 사각형 안(테두리 포함)에 있는가"""
    return (min(p[0], q[0]) <= r[0] <= max(p[0], q[0]) and
            min(p[1], q[1]) <= r[1] <= max(p[1], q[1]))

def meet(a, b, c, d):
    #< side 네 개로 엇갈림을 보고, 0 인 점은 inside 로 확인하기 | return False
    c1, d1 = side(a, b, c), side(a, b, d)
    a1, b1 = side(c, d, a), side(c, d, b)
    if c1 != d1 and a1 != b1:
        return True
    return ((c1 == 0 and inside(a, b, c)) or (d1 == 0 and inside(a, b, d)) or
            (a1 == 0 and inside(c, d, a)) or (b1 == 0 and inside(c, d, b)))
    #>

def main():
    for line in sys.stdin.read().splitlines():
        v = list(map(int, line.split()))
        a, b, c, d = zip(v[::2], v[1::2])
        print('yes' if meet(a, b, c, d) else 'no')

main()
''',
      '교점의 좌표를 구하지 않으니 나누기도 오차도 없다\n한 직선 위에 떨어져 놓인 두 선분은 side 가 모두 0 이라 엇갈림 조건만으로는 가릴 수 없다. inside 가 필요한 까닭이다',
      '0 0 4 4 0 4 4 0\n0 0 2 0 3 0 5 0\n0 0 2 0 2 0 2 5\n0 0 1 1 5 0 5 9\n',
      '''
def cases():
    r = random.Random(3)
    def g(n, m):
        o = []
        while len(o) < n:
            p = [r.randint(-m, m) for _ in range(8)]
            if p[:2] != p[2:4] and p[4:6] != p[6:]: o.append(' '.join(map(str, p)))
        return '\\n'.join(o) + '\\n'
    return ['0 0 4 0 1 0 2 0\\n', '0 0 4 0 2 0 2 3\\n', '0 0 0 3 0 4 0 9\\n', '0 0 4 0 5 1 5 -1\\n', g(500, 2), g(500, 4), g(1000, 10**9)]
''',
      '''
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
''', why='첫 줄은 X 자로 엇갈리고, 둘째 줄은 한 직선 위에 떨어져 있고, 셋째 줄은 (2, 0) 에서 닿습니다')

first(b, chk, 'losing_spots', '지는 자리를 표로 채우기',
      '돌 n 개를 두 사람이 번갈아 가져갑니다. 한 번에 가져갈 수 있는 개수가 정해져 있고, **가져갈 수 없는 사람이 집니다**. 둘 다 가장 잘 둘 때, 돌이 1개일 때부터 n 개일 때까지 먼저 두는 사람이 이기면 `W`, 지면 `L` 을 한 줄로 이어서 출력하세요.\n\n표 `win[i]` 의 뜻은 "돌이 i 개 남았을 때 지금 둘 사람이 이기는가" 입니다. 돌이 0개면 가져갈 것이 없어 집니다.\n\n입력 첫 줄은 n, 둘째 줄은 한 번에 가져갈 수 있는 개수들입니다.\n\n입력 크기: 1 ≤ n ≤ 1,000, 둘째 줄의 수는 서로 다르고 10가지 이하, 각각 1 이상 29 이하',
      '상대를 **지는 자리**에 놓을 수 있으면 이기는 자리입니다. 가져갈 개수 m 마다 `i - m` 이 0 이상이고 `win[i - m]` 이 `False` 인 것이 하나라도 있는지 보세요. 모두 `True` 거나 가져갈 수 없으면 지는 자리입니다.',
      '''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, moves = data[0], data[1:]
    win = [False] * (n + 1)            # 0개면 진다
    for i in range(1, n + 1):
        #< 상대를 지는 자리에 놓을 수 있으면 win[i] 를 True 로 | pass
        for m in moves:
            if i >= m and not win[i - m]:
                win[i] = True
                break
        #>
    print(''.join('W' if w else 'L' for w in win[1:]))

main()
''',
      'O(n x 가져가는 방법 수). 게임을 동적 계획법으로 푸는 것이다\n1, 2, 3개를 가져갈 수 있으면 L 이 4개마다 나온다. 표를 찍어 규칙을 찾는 것이 게임 문제의 좋은 출발점이다',
      '10\n1 3 4\n',
      '''
def cases():
    r = random.Random(4)
    def g(n): return '%d\\n%s\\n' % (n, ' '.join(map(str, r.sample(range(1, 30), r.randint(1, 10)))))
    return ['1\\n1\\n', '1\\n2\\n', '12\\n1 2 3\\n', '9\\n2\\n', '15\\n5 3\\n', g(50), g(200), g(1000), g(1000)]
''',
      '''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    g = [0]
    for i in range(1, d[0] + 1):  # 스프라그-그런디 수
        s = {g[i - m] for m in d[1:] if m <= i}; k = 0
        while k in s: k += 1
        g.append(k)
    print(''.join('W' if x else 'L' for x in g[1:]))
''', why='2개일 때는 1개만 가져갈 수 있고, 남은 1개를 상대가 가져가 집니다')

if __name__ == '__main__':
    preview(b)
