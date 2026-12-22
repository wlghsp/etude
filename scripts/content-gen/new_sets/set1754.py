import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_kit import lab
# 세트 1754: 알고리즘 단원 204(재귀와 분할 정복) 코드 편집기 실습 3개. 이론은 1320.
# 겹침: 1159 near_pairs 는 1차원 값 쌍 세기, 여기 closest_pair 는 평면의 가장 가까운 두 점. 1308(재배치를 K 번)은 배로 뛰기라 여기서 거듭제곱은 다루지 않는다.
b = SetBuilder(1754, '분할 정복으로 풀기: 순서가 뒤집힌 쌍, 네 칸으로 쪼개는 번호, 가장 가까운 두 곳',
               '편집기에 파이썬 코드를 써서 문제를 쪼개고 합칩니다. 도착 순서가 뒤집힌 로그 쌍을 병합하며 세고, 지도 타일에 네 칸씩 쪼개 붙인 번호를 좌표와 서로 바꾸고, 평면 위 수만 곳에서 가장 가까운 두 곳을 찾습니다. 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 204, 204, '🪆',
               [{"title": "Wikipedia: Divide-and-conquer algorithm", "url": "https://en.wikipedia.org/wiki/Divide-and-conquer_algorithm"},
                {"title": "Wikipedia: Z-order curve", "url": "https://en.wikipedia.org/wiki/Z-order_curve"}], 1754)
b.use_case = '모든 쌍을 비교하면 끝나지 않는 일을 반으로 나눠 합치는 방식으로 바꿔, 큰 데이터에서도 시간 안에 끝낼 수 있어요.'

lab(b, chk, 'swapped_logs', '순서가 뒤집혀 도착한 로그 쌍',
    '로그가 도착한 순서대로 적힌 번호표(보낸 순서)가 있습니다. 먼저 도착한 쪽의 번호가 **더 크면** 뒤집힌 쌍입니다. 같은 번호끼리는 뒤집힌 것이 아닙니다.\n\n'
    '입력 첫 줄은 `n`, 둘째 줄은 번호 n 개입니다. 두 줄을 출력하세요.\n\n- `pairs P`: 뒤집힌 쌍의 수\n- `most V`: 자기보다 **먼저 도착한 더 큰 번호**가 가장 많은 로그의 번호. 같으면 먼저 도착한 로그, 뒤집힌 쌍이 없으면 `none`'
    '\n\n입력 크기: n ≤ 80,000',
    '병합 정렬로 정렬된 두 줄을 합치는 순간을 이용합니다. 오른쪽 값을 꺼낼 때 왼쪽에 남은 값은 모두 그보다 크고 먼저 도착했으니, 남은 개수를 그 로그의 몫에 더합니다. 로그마다 몫을 적으려면 값 대신 자리 번호를 정렬하세요. 번호가 같으면 왼쪽을 먼저 꺼내야 합니다.',
    r'''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    a = data[1:]
    n = len(a)
    late = [0] * n                      # 자리마다: 먼저 도착한 더 큰 번호의 수

    def sort(lo, hi):                   # a[lo:hi] 의 자리 번호를 값 순서로
        if hi - lo == 1:
            return [lo]
        mid = (lo + hi) // 2
        left, right = sort(lo, mid), sort(mid, hi)
        out, i, size = [], 0, len(left)
        for j in right:
            v = a[j]
            while i < size and a[left[i]] <= v:
                out.append(left[i])
                i += 1
            late[j] += size - i         # 왼쪽에 남은 것은 모두 v 보다 크다
            out.append(j)
        out.extend(left[i:])
        return out

    sort(0, n)
    top = max(late)
    print('pairs', sum(late))
    print('most', a[late.index(top)] if top else 'none')

main()
''',
    '층마다 O(n), 층이 log2 n 개: O(n log n). 재귀 깊이도 log2 n 이라 한도에 걸리지 않는다\n같은 문제를 펜윅 트리로도 푼다(값 순위 자리에 1 을 적으며 "나보다 큰 것" 을 센다)',
    '6\n3 1 4 1 5 2\n',
    r'''
def cases():
    r = random.Random(1)
    f = lambda a: f'{len(a)}\n{" ".join(map(str, a))}\n'
    return [f([1]), f([1, 1]), f([2, 1]), f([1, 2, 3]), f([5, 4, 3, 2, 1]), f([2, 2, 1, 1])] + [f([r.randint(1, k) for _ in range(n)]) for n, k in ((9, 4), (33, 100), (500, 20), (1500, 10 ** 9))]
def big():
    r = random.Random(2)
    return f'80000\n{" ".join(str(r.randint(1, 10 ** 9)) for _ in range(80000))}\n'
''', r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    a = d[1:]; c = [sum(1 for x in a[:i] if x > a[i]) for i in range(len(a))]
    print('pairs', sum(c)); print('most', a[c.index(max(c))] if max(c) else 'none')
''', why='먼저 온 더 큰 번호의 수가 차례로 0, 1, 0, 2, 0, 3 이라 합이 6, 가장 많은 것은 마지막 2 입니다')

lab(b, chk, 'quad_index', '네 칸으로 쪼개 붙인 타일 번호',
    '한 변이 2ᵏ 인 지도를 네 칸(왼쪽 위, 오른쪽 위, 왼쪽 아래, 오른쪽 아래 순서)으로 나누고, 칸마다 다시 네 칸으로 나누기를 되풀이해 0번부터 번호를 붙입니다. 한 칸을 **모두 붙인 뒤** 다음 칸으로 갑니다. k = 2 면 이렇습니다.\n\n'
    '```\n 0  1  4  5\n 2  3  6  7\n 8  9 12 13\n10 11 14 15\n```\n\n'
    '입력 첫 줄은 `k`(0~30), 다음 줄부터 질문입니다. 행과 열은 0부터 셉니다.\n\n- `num 행 열`: 그 타일의 번호를 출력합니다.\n- `pos 번호`: 그 번호의 타일을 `행 열` 로 출력합니다.'
    '\n\n입력 크기: 질문은 25,000줄까지',
    '한 변이 절반(h)인 네 칸 중 어디인지 정하고, 그 앞 칸들의 타일 수(h × h 의 0~3배)를 더한 뒤, 칸 안에서의 위치로 같은 문제를 다시 풉니다. 반대 방향은 번호를 h × h 로 나눈 몫이 칸, 나머지가 칸 안의 번호입니다. 번호를 전부 붙여 보면 k = 30 에서 끝나지 않습니다.',
    r'''
import sys

def number(k, r, c):
    if k == 0:
        return 0
    h = 1 << (k - 1)
    part = (r >= h) * 2 + (c >= h)          # 0 왼쪽 위, 1 오른쪽 위, 2 왼쪽 아래, 3 오른쪽 아래
    return part * h * h + number(k - 1, r % h, c % h)

def position(k, x):
    if k == 0:
        return 0, 0
    h = 1 << (k - 1)
    part, rest = divmod(x, h * h)
    r, c = position(k - 1, rest)
    return r + (part // 2) * h, c + (part % 2) * h

def main():
    lines = sys.stdin.read().split('\n')
    if not lines[0].strip():
        return
    k, out = int(lines[0]), []
    for line in lines[1:]:
        f = line.split()
        if not f:
            continue
        if f[0] == 'num':
            out.append(str(number(k, int(f[1]), int(f[2]))))
        else:
            out.append('%d %d' % position(k, int(f[1])))
    if out:
        print('\n'.join(out))

main()
''',
    '한 번에 변이 절반이 되어 질문마다 O(k). 재귀 깊이는 많아야 30\n이 번호는 행과 열의 비트를 번갈아 끼운 값(Z 순서, 모튼 부호)과 같다. 가까운 타일의 번호가 가까워 지도·공간 인덱스에서 쓴다',
    '2\nnum 2 3\npos 6\nnum 0 0\npos 15\n',
    r'''
def gen(r, k, q):
    s = 1 << k
    return f'{k}\n' + ''.join(f'num {r.randrange(s)} {r.randrange(s)}\n' if r.random() < .5 else f'pos {r.randrange(s * s)}\n' for _ in range(q))
def cases():
    r = random.Random(3)
    return ['0\nnum 0 0\npos 0\n', '1\nnum 0 1\nnum 1 0\npos 3\npos 2\n'] + [gen(r, k, 40) for k in (2, 3, 5, 6)]
def big(): return gen(random.Random(4), 30, 25000)
''', r'''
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
''', starter="import sys\n\nlines = sys.stdin.read().split('\\n')\n# 여기에 풀이를 쓰세요\n")

lab(b, chk, 'closest_pair', '가장 가까운 두 거점',
    '평면 위 거점 n 곳(n ≥ 2)의 정수 좌표가 있습니다. 가장 가까운 두 거점 사이 **거리의 제곱**(가로 차이² + 세로 차이²)을 출력하세요. 같은 좌표의 거점이 둘 이상이면 0 입니다.\n\n입력 첫 줄은 `n`, 다음 n 줄은 `x y`(절댓값 10⁹ 이하)입니다. 제곱근은 구하지 않습니다.'
    '\n\n입력 크기: n ≤ 30,000',
    'x 로 정렬해 반으로 나누고 양쪽의 가장 작은 값 d 를 구합니다. 경계선에서 가로 차이의 제곱이 d 보다 작은 점만 추려 y 순으로 놓고, 세로 차이의 제곱이 d 보다 작은 동안만 다음 점과 비교하세요. 점이 서너 개 이하로 줄면 모든 쌍을 비교해 멈춥니다.',
    r'''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    pts = sorted(zip(data[1::2], data[2::2]))

    def solve(lo, hi):
        if hi - lo <= 3:
            return min(((pts[i][0] - pts[j][0]) ** 2 + (pts[i][1] - pts[j][1]) ** 2
                        for i in range(lo, hi) for j in range(lo, i)), default=float('inf'))
        mid = (lo + hi) // 2
        line = pts[mid][0]
        d = min(solve(lo, mid), solve(mid, hi))
        strip = sorted((y, x) for x, y in pts[lo:hi] if (x - line) ** 2 < d)
        for i, (y, x) in enumerate(strip):
            for j in range(i + 1, len(strip)):
                dy = strip[j][0] - y
                if dy * dy >= d:
                    break
                d = min(d, dy * dy + (strip[j][1] - x) ** 2)
        return d

    print(solve(0, len(pts)))

main()
''',
    '반으로 나누기 + 경계 띠 정렬: O(n log² n). 띠 안에서 세로 차이가 d 보다 작은 점은 몇 개뿐이라 안쪽 반복이 짧다\n모든 쌍을 비교하면 O(n²). 거리 대신 제곱을 쓰면 정수로만 계산해 오차가 없다',
    '5\n0 0\n7 3\n4 4\n9 1\n-3 2\n',
    r'''
def gen(r, n, hi):
    return f'{n}\n' + ''.join(f'{r.randint(-hi, hi)} {r.randint(-hi, hi)}\n' for _ in range(n))
def cases():
    r = random.Random(5)
    return ['2\n0 0\n1000000000 -1000000000\n', '3\n1 1\n5 5\n1 1\n', '4\n0 0\n0 10\n0 3\n0 7\n', '4\n0 5\n10 5\n4 5\n7 5\n'] + [gen(r, n, h) for n, h in ((5, 10), (30, 100), (200, 10 ** 4), (900, 10 ** 9), (500, 30))] + ['60\n' + ''.join(f'{i % 2} {i * 3}\n' for i in range(60))]
def big(): return gen(random.Random(6), 30000, 10 ** 9)
''', r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    p = list(zip(d[1::2], d[2::2]))
    print(min((a - x) ** 2 + (b - y) ** 2 for i, (a, b) in enumerate(p) for x, y in p[:i]))
''', why='(7,3) 과 (9,1) 이 2² + 2² = 8 로 가장 가깝습니다')

if __name__ == '__main__':
    preview(b)
