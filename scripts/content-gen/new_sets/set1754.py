import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1754: 알고리즘 단원 204(재귀와 분할 정복) 코드 편집기 실습 3개. 이론은 1320.
# 겹침: 1159 near_pairs 는 1차원 값 쌍 세기, 여기 closest_pair 는 평면의 가장 가까운 두 점. 1308(재배치를 K 번)은 배로 뛰기라 여기서 거듭제곱은 다루지 않는다.
b = SetBuilder(1754, '분할 정복으로 풀기: 순서가 뒤집힌 쌍, 네 칸으로 쪼개는 번호, 가장 가까운 두 곳',
               '파이썬 solution 함수를 써서 문제를 쪼개고 합칩니다. 도착 순서가 뒤집힌 로그 쌍을 병합하며 세고, 지도 타일에 네 칸씩 쪼개 붙인 번호를 좌표에서 구하고, 평면 위 수만 곳에서 가장 가까운 두 곳을 찾습니다.',
               'linux', '알고리즘', 204, 204, '🪆',
               [{"title": "Wikipedia: Divide-and-conquer algorithm", "url": "https://en.wikipedia.org/wiki/Divide-and-conquer_algorithm"},
                {"title": "Wikipedia: Z-order curve", "url": "https://en.wikipedia.org/wiki/Z-order_curve"}], 1754)
b.use_case = '모든 쌍을 비교하면 끝나지 않는 일을 반으로 나눠 합치는 방식으로 바꿔, 큰 데이터에서도 시간 안에 끝낼 수 있어요.'

fn(b, 'swapped_logs', '순서가 뒤집혀 도착한 로그 쌍', 'logs',
    r'''
서버가 보낸 로그에는 보낸 순서대로 번호가 붙어 있습니다. 그런데 네트워크 사정으로 뒤바뀌어 도착하기도 합니다. `logs` 는 **도착한 순서대로** 적은 번호 목록입니다.

먼저 도착한 로그의 번호가 나중에 도착한 로그보다 **크면** 그 둘은 "뒤집힌 쌍" 입니다. 번호가 같으면 뒤집힌 것이 아닙니다.

뒤집힌 쌍이 모두 몇 개인지 반환하세요.
''', r'''
1 ≤ `logs` 의 길이 ≤ 80,000
1 ≤ 번호 ≤ 1,000,000,000
''',
    [([3, 1, 4, 1, 5, 2],),
     ([2, 2, 1],)],
    ['로그마다 **자기보다 먼저 도착한 더 큰 번호**를 세어 봅니다.\n\n- `3`: 앞에 아무것도 없음 → 0개\n- `1`: 앞의 3 → 1개\n- `4`: 앞의 3, 1 은 모두 작음 → 0개\n- `1`: 앞의 3, 4 → 2개\n- `5`: 앞에 더 큰 번호 없음 → 0개\n- `2`: 앞의 3, 4, 5 → 3개\n\n모두 더하면 0 + 1 + 0 + 2 + 0 + 3 = **6** 입니다.',
     '마지막 `1` 보다 먼저 온 `2` 가 두 개라 뒤집힌 쌍은 (2, 1), (2, 1) 로 **2** 개입니다. `2` 와 `2` 는 번호가 같으니 세지 않습니다.'],
    '모든 쌍을 비교하면 8만 개에서 32억 번입니다. 병합 정렬을 떠올려 보세요. 정렬된 왼쪽 절반과 오른쪽 절반을 합칠 때 오른쪽 값을 꺼내는 순간, 왼쪽에 **아직 남은 값**은 모두 그보다 크고 먼저 도착한 것입니다. 남은 개수를 더해 가면 됩니다.',
    r'''
def solution(logs):
    count = 0

    def sort(a):                        # a 를 정렬해 돌려주면서 뒤집힌 쌍을 센다
        nonlocal count
        if len(a) <= 1:
            return a
        mid = len(a) // 2
        left, right = sort(a[:mid]), sort(a[mid:])
        merged, i = [], 0
        for v in right:
            while i < len(left) and left[i] <= v:
                merged.append(left[i])
                i += 1
            count += len(left) - i      # 왼쪽에 남은 것은 모두 v 보다 크다
            merged.append(v)
        return merged + left[i:]

    sort(logs)
    return count
''', r'''
층마다 O(n), 층이 log2 n 개: O(n log n). 재귀 깊이도 log2 n 이라 한도에 걸리지 않는다
같은 문제를 펜윅 트리로도 푼다(값 순위 자리에 1 을 적으며 "나보다 큰 것" 을 센다)
''',
    gen=r'''
def cases():
    r = random.Random(1)
    f = lambda a: f'{len(a)}\n{" ".join(map(str, a))}\n'
    return [f([1]), f([1, 1]), f([2, 1]), f([1, 2, 3]), f([5, 4, 3, 2, 1]), f([2, 2, 1, 1])] + [f([r.randint(1, k) for _ in range(n)]) for n, k in ((9, 4), (33, 100), (500, 20), (1500, 10 ** 9))]
def big():
    r = random.Random(2)
    return f'80000\n{" ".join(str(r.randint(1, 10 ** 9)) for _ in range(80000))}\n'
''',
    read='(I(t[1:]),)', show='str(r)',
    brute=r'''
import sys
a = [int(x) for x in sys.stdin.read().split()[1:]]
print(sum(1 for i in range(len(a)) for j in range(i) if a[j] > a[i]))
''')

fn(b, 'quad_index', '네 칸으로 쪼개 붙인 타일 번호', 'k, queries',
    r'''
한 변이 2ᵏ 칸인 지도에 타일 번호를 붙입니다. 지도를 네 칸(왼쪽 위 → 오른쪽 위 → 왼쪽 아래 → 오른쪽 아래)으로 나누고, 한 칸 안의 번호를 **모두 붙인 뒤** 다음 칸으로 갑니다. 칸 안에서도 같은 순서로 다시 넷으로 나눕니다. 번호는 0부터입니다. k = 2 면 이렇습니다.

```
 0  1  4  5
 2  3  6  7
 8  9 12 13
10 11 14 15
```

`queries` 의 각 질문은 `[행, 열]` 입니다(0부터). 질문마다 그 타일의 번호를 구해 순서대로 리스트로 반환하세요.
''', r'''
0 ≤ `k` ≤ 30
1 ≤ `queries` 의 길이 ≤ 25,000
0 ≤ 행, 열 < 2ᵏ
''',
    [(2, [[2, 3], [0, 0], [3, 3]]),
     (3, [[5, 2]])],
    ['`[2, 3]` 을 따라가 봅니다. 위 그림에서 2행 3열은 13 입니다.\n\n- 4×4 지도에서 2행 3열은 **오른쪽 아래** 칸입니다. 그 앞의 세 칸에 타일이 4개씩 있으니 12 부터 시작합니다.\n- 그 2×2 칸 안에서는 0행 1열, 곧 오른쪽 위라 앞에 1개가 있습니다. 12 + 1 = **13**\n\n`[0, 0]` 은 맨 처음이라 **0**, `[3, 3]` 은 맨 끝이라 **15** 입니다.',
     '8×8 지도의 5행 2열입니다.\n\n- **왼쪽 아래** 4×4 칸 → 앞의 두 칸에 16개씩 32개\n- 그 안에서는 1행 2열, **오른쪽 위** 2×2 칸 → 앞에 4개\n- 그 안에서는 1행 0열, **왼쪽 아래** → 앞에 2개\n\n32 + 4 + 2 = **38**'],
    '한 변이 절반(h)인 네 칸 중 어디인지 정하고, 그 앞 칸들의 타일 수(h × h 의 0~3배)를 더한 뒤, 칸 안에서의 위치로 같은 문제를 다시 풉니다. 번호를 전부 붙여 보면 k = 30 에서 끝나지 않습니다.',
    r'''
def number(k, r, c):
    if k == 0:
        return 0
    h = 1 << (k - 1)                    # 네 칸으로 나눈 한 칸의 변
    part = (r >= h) * 2 + (c >= h)      # 0 왼쪽 위, 1 오른쪽 위, 2 왼쪽 아래, 3 오른쪽 아래
    return part * h * h + number(k - 1, r % h, c % h)

def solution(k, queries):
    return [number(k, r, c) for r, c in queries]
''', r'''
한 번에 변이 절반이 되어 질문마다 O(k). 재귀 깊이는 많아야 30
이 번호는 행과 열의 비트를 번갈아 끼운 값(Z 순서, 모튼 부호)과 같다. 가까운 타일의 번호가 가까워 지도·공간 인덱스에서 쓴다
''',
    gen=r'''
def gen(r, k, q):
    s = 1 << k
    return f'{k}\n' + ''.join(f'num {r.randrange(s)} {r.randrange(s)}\n' for _ in range(q))
def cases():
    r = random.Random(3)
    return ['0\nnum 0 0\n', '1\nnum 0 1\nnum 1 0\n'] + [gen(r, k, 40) for k in (2, 3, 5, 6)]
def big(): return gen(random.Random(4), 30, 25000)
''',
    read='(int(t[0]), [I(x.split()[1:]) for x in L[1:] if x.startswith("num")] )', show='"\\n".join(map(str, r))',
    brute=r'''
import sys
t = sys.stdin.read().split('\n')
if t[0].strip():
    k = int(t[0]); num = {}
    def fill(r, c, s):
        if s == 1: num[r, c] = len(num); return
        h = s // 2
        for a, b in ((0, 0), (0, h), (h, 0), (h, h)): fill(r + a, c + b, h)
    fill(0, 0, 1 << k)
    pos = {v: p for p, v in num.items()}
    for x in t[1:]:
        f = x.split()
        if f: print(num[int(f[1]), int(f[2])] if f[0] == 'num' else '%d %d' % pos[int(f[1])])
''')

fn(b, 'closest_pair', '가장 가까운 두 거점', 'points',
    r'''
지도 위 거점들의 좌표 `points` 가 `[x, y]` 목록으로 주어집니다. 가장 가까운 두 거점 사이 **거리의 제곱**, 곧 (가로 차이)² + (세로 차이)² 을 반환하세요. 제곱근은 구하지 않습니다.
''', r'''
2 ≤ `points` 의 길이 ≤ 30,000
좌표는 정수이고 절댓값은 1,000,000,000 이하
같은 좌표에 거점이 둘 이상 있을 수 있습니다
''',
    [([[0, 0], [7, 3], [4, 4], [9, 1], [-3, 2]],),
     ([[1, 1], [5, 5], [1, 1]],)],
    ['가까워 보이는 쌍을 재어 봅니다.\n\n- (7, 3) 과 (9, 1): 가로 2, 세로 2 → 4 + 4 = **8**\n- (7, 3) 과 (4, 4): 가로 3, 세로 1 → 9 + 1 = 10\n- (0, 0) 과 (-3, 2): 가로 3, 세로 2 → 9 + 4 = 13\n\n나머지 쌍은 더 멉니다. 가장 작은 값은 **8** 입니다.',
     '첫째와 셋째 거점의 좌표가 같아 거리가 **0** 입니다.'],
    'x 로 정렬해 반으로 나누고 양쪽의 가장 작은 값 d 를 구합니다. 경계선에서 가로 차이의 제곱이 d 보다 작은 점만 추려 y 순으로 놓고, 세로 차이의 제곱이 d 보다 작은 동안만 다음 점과 비교하세요. 점이 서너 개 이하로 줄면 모든 쌍을 비교해 멈춥니다.',
    r'''
def solution(points):
    pts = sorted(points)

    def closest(lo, hi):                # pts[lo:hi] 에서 가장 작은 거리의 제곱
        if hi - lo <= 3:
            return min(((pts[i][0] - pts[j][0]) ** 2 + (pts[i][1] - pts[j][1]) ** 2
                        for i in range(lo, hi) for j in range(lo, i)), default=float('inf'))
        mid = (lo + hi) // 2
        line = pts[mid][0]
        d = min(closest(lo, mid), closest(mid, hi))
        # 경계선에 가까운 점만 y 순으로 놓고, 세로 차이가 d 보다 작은 동안만 비교한다
        strip = sorted((y, x) for x, y in pts[lo:hi] if (x - line) ** 2 < d)
        for i, (y, x) in enumerate(strip):
            for j in range(i + 1, len(strip)):
                dy = strip[j][0] - y
                if dy * dy >= d:
                    break
                d = min(d, dy * dy + (strip[j][1] - x) ** 2)
        return d

    return closest(0, len(pts))
''', r'''
반으로 나누기 + 경계 띠 정렬: O(n log² n). 띠 안에서 세로 차이가 d 보다 작은 점은 몇 개뿐이라 안쪽 반복이 짧다
모든 쌍을 비교하면 O(n²). 거리 대신 제곱을 쓰면 정수로만 계산해 오차가 없다
''',
    gen=r'''
def gen(r, n, hi):
    return f'{n}\n' + ''.join(f'{r.randint(-hi, hi)} {r.randint(-hi, hi)}\n' for _ in range(n))
def cases():
    r = random.Random(5)
    return ['2\n0 0\n1000000000 -1000000000\n', '3\n1 1\n5 5\n1 1\n', '4\n0 0\n0 10\n0 3\n0 7\n', '4\n0 5\n10 5\n4 5\n7 5\n'] + [gen(r, n, h) for n, h in ((5, 10), (30, 100), (200, 10 ** 4), (900, 10 ** 9), (500, 30))] + ['60\n' + ''.join(f'{i % 2} {i * 3}\n' for i in range(60))]
def big(): return gen(random.Random(6), 30000, 10 ** 9)
''',
    read='([I(x.split()) for x in L[1:]],)', show='str(r)',
    brute=r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    p = list(zip(d[1::2], d[2::2]))
    print(min((a - x) ** 2 + (b - y) ** 2 for i, (a, b) in enumerate(p) for x, y in p[:i]))
''')

if __name__ == '__main__':
    preview(b)
