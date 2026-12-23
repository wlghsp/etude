import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1767: 알고리즘 단원 217(수학과 정수론) 코드 편집기 실습 4개. 이론은 1333.
# 겹침: 1314 cron_pileup(크론이 몰리는 때를 훑어 찾기)과 달리 시작이 어긋난 주기들이 처음 겹치는 때를 계산으로 구한다.
b = SetBuilder(1767, '수학으로 풀기: 주기가 겹치는 때, 구간의 소수, 조합의 수, k번 이동하는 방법',
               '파이썬 solution 함수를 써서 하나씩 해 보면 끝나지 않는 계산 네 가지를 수학으로 줄입니다. 확장 유클리드로 어긋난 주기들이 처음 겹치는 때를, 구간 체로 1조 근처의 소수를, 팩토리얼 표로 조합의 수를, 행렬 거듭제곱으로 정확히 k번 이동하는 방법의 수를 구합니다.',
               'linux', '알고리즘', 217, 217, '🔢',
               [{"title": "Wikipedia: Chinese remainder theorem", "url": "https://en.wikipedia.org/wiki/Chinese_remainder_theorem"},
                {"title": "Wikipedia: Sieve of Eratosthenes", "url": "https://en.wikipedia.org/wiki/Sieve_of_Eratosthenes"}], 1767)
b.use_case = '작업 주기가 언제 겹치는지, 경우의 수가 얼마인지처럼 하나씩 세면 끝나지 않는 계산을 몇 줄로 바꿀 수 있어요.'
b.advanced = True

fn(b, 'sync_time', '어긋난 주기들이 처음 겹치는 때', 'jobs',
    r'''
작업마다 주기 `p` 와 첫 실행 시각 `r` 이 있어 r, r + p, r + 2p, … 에 돕니다. `jobs` 에 `[p, r]` 로 들어 있습니다.

작업이 **모두 동시에 도는 가장 이른 시각**을 반환하세요. 그런 때가 없으면 `-1` 입니다.
''', r'''
1 ≤ `jobs` 의 길이 ≤ 8
0 ≤ r < p ≤ 10,000
답은 10³⁰ 이 넘을 수도 있습니다
''',
    [([[4, 1], [6, 3]],),
     ([[4, 0], [6, 3]],)],
    ['첫 작업은 1, 5, 9, …, 둘째는 3, 9, … 에 돕니다. 처음 겹치는 때는 **9** 입니다.',
     '첫 작업은 늘 짝수, 둘째는 늘 홀수 시각이라 겹치지 않습니다. 답은 **-1** 입니다.'],
    '두 작업을 하나로 합치세요. "t 를 p1 로 나눈 나머지가 r1" 이고 "p2 로 나눈 나머지가 r2" 인 t 는, 있다면 lcm(p1, p2) 마다 하나씩 있습니다. `r1 + p1 × x` 꼴로 놓고 x 를 구합니다. 차이 `r2 - r1` 이 gcd 로 나누어떨어지지 않으면 겹치는 때가 없습니다. x 는 `pow(p1 // g, -1, p2 // g)` 로 구할 수 있습니다.',
    r'''
from math import gcd

def solution(jobs):
    P, R = 1, 0                            # 지금까지 합친 작업: R, R+P, R+2P, …
    for p, r in jobs:
        g = gcd(P, p)
        if (r - R) % g:
            return -1
        m = p // g
        x = (r - R) // g * pow(P // g, -1, m) % m   # R + P*x 가 p 로 나눠 r 이 남는 가장 작은 x
        R += P * x
        P *= m                             # 최소공배수
    return R
''', r'''
중국인의 나머지 정리. 작업마다 O(log p) 이고 답이 아무리 커도 상관없다
주기들이 서로소가 아니면 겹치는 때가 아예 없을 수 있다. 4분마다(0분 시작)와 6분마다(3분 시작)는 짝수와 홀수라 만나지 않는다
''',
    gen=r'''
def grp(r, k, hi, ok):
    t = r.randrange(10**6); o = [str(k)]
    for _ in range(k): p = r.randint(1, hi); o.append(f'{p} {t % p if r.random() < ok else r.randrange(p)}')
    return '\n'.join(o)
def gen(r, T, ks, hi, ok): return f'{T}\n' + '\n'.join(grp(r, r.choice(ks), hi, ok) for _ in range(T)) + '\n'
def cases():
    r = random.Random(1)
    return ['1\n1\n1 0\n', '1\n2\n6 2\n6 2\n', gen(r, 10, [2], 12, .7), gen(r, 20, [2, 3], 20, .8), gen(r, 20, [3, 4], 12, 1), gen(r, 5, [2], 500, 1)]
def big():
    r = random.Random(2); o = []
    for _ in range(3000):
        o.append('8'); o += [f'{p} {r.randrange(p)}' for p in r.sample([9973, 9967, 9949, 9941, 9931, 9929, 9923, 9907, 9901, 8192, 6561], 8)]
    return '3000\n' + '\n'.join(o) + '\n'
def _split(c):
    d, i, out = c.split(), 1, []
    while i < len(d):
        k = int(d[i]); out.append('1\n' + ' '.join(d[i:i + 1 + 2 * k]) + '\n'); i += 1 + 2 * k
    return out
_c, _b = cases, big
def cases(): return [x for c in _c() for x in _split(c)][:40]
def big(): return _split(_b())[0]
''',
    read='([I(t[i:i + 2]) for i in range(2, len(t), 2)],)', show='str(r)',
    brute=r'''
# 큰 입력의 시간도 잰다
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
        import sys
        from math import gcd
        d = list(map(int, sys.stdin.read().split()))
        if d:
            i = 1
            for _ in range(d[0]):
                J = [(d[i + 1 + 2 * j], d[i + 2 + 2 * j]) for j in range(d[i])]; i += 1 + 2 * d[i]; L = 1
                for p, _r in J: L = L * p // gcd(L, p)
                t = 0
                while t < L and any(t % p != r for p, r in J): t += 1
                print(t if t < L else 'never')
    return out.getvalue()
_s = solve
def solve(x): return _s(x).replace('never', '-1')
''')

fn(b, 'prime_window', '1조 근처의 소수 세기', 'l, r',
    r'''
`l` 이상 `r` 이하의 소수가 몇 개인지 반환하세요. 수는 1조까지 커질 수 있지만, 구간의 길이는 30만 이하입니다.
''', r'''
1 ≤ `l` ≤ `r` ≤ 10¹²
`r` - `l` ≤ 300,000
''',
    [(90, 130),
     (1, 10)],
    ['97, 101, 103, 107, 109, 113, 127 로 **7** 개입니다.',
     '2, 3, 5, 7 로 **4** 개입니다. 1 은 소수가 아닙니다.'],
    '`r` 까지 모두 지우는 것은 불가능하지만, `r` 이하의 합성수는 **√r 이하의 소수로 반드시 나누어떨어집니다**. √r(많아야 100만)까지의 소수를 먼저 구하고, 그 배수만 `l` ~ `r` 칸에서 지우세요. 시작하는 배수는 `p × p` 와 "`l` 이상인 첫 배수" 중 큰 쪽입니다. `bytearray` 에 건너뛰는 조각으로 한꺼번에 지우면 빠릅니다.',
    r'''
from math import isqrt

def solution(l, r):
    top = isqrt(r)
    small = bytearray([1]) * (top + 1)         # √r 이하의 수
    window = bytearray([1]) * (r - l + 1)      # window[i] 는 l + i
    for p in range(2, top + 1):
        if not small[p]:
            continue
        for sieve, start in ((small, p * p), (window, max(p * p, (l + p - 1) // p * p) - l)):
            if start < len(sieve):             # p 의 배수를 한꺼번에 지운다
                sieve[start::p] = bytes(len(range(start, len(sieve), p)))
    return sum(window) - (l == 1)
''', r'''
구간 체. √R 까지의 체와 구간 길이만큼만 메모리를 쓴다
수마다 √R 까지 나눠 보면 소수 하나에 나눗셈 수만 번이 든다
''',
    gen=r'''
def cases():
    r = random.Random(3); o = ['1 1\n', '1 2\n', '1 10\n', '2 3\n', '24 28\n', '4 4\n', '49 49\n', '1 1000\n', '10000 10400\n']
    for _ in range(4): a = r.randint(1, 10**6); o.append(f'{a} {a + r.randint(0, 300)}\n')
    return o
def big(): return '999999700000 1000000000000\n'
''',
    read='tuple(I(t))', show='str(r)',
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
            L, R = map(int, d); P = []
            for v in range(max(L, 2), R + 1):
                p = 2
                while p * p <= v and v % p: p += 1
                if p * p > v: P.append(v)
            print('count', len(P)); print('gap', max([b - a for a, b in zip(P, P[1:])] or [0]))
    return out.getvalue()
_s = solve
def solve(x): return _s(x).strip().split('\n')[0].split()[-1]
''')

fn(b, 'pick_ways', '점검 순서를 정하는 방법의 수', 'zones',
    r'''
구역마다 `[서버 수, 고를 수]` 가 `zones` 에 있습니다. 구역마다 정해진 수만큼 서버를 고르고, 고른 서버를 **모두 한 줄로** 세워 점검 순서까지 정합니다.

서로 다른 계획이 몇 가지인지 1,000,000,007 로 나눈 나머지를 반환하세요.
''', r'''
1 ≤ `zones` 의 길이
0 ≤ 고를 수 ≤ 서버 수, 서버 수의 합 ≤ 300,000
''',
    [([[3, 1], [4, 2]],),
     ([[6, 0]],)],
    ['- 첫 구역에서 3대 중 1대: 3가지\n- 둘째 구역에서 4대 중 2대: 6가지\n- 고른 3대를 줄 세우기: 3 × 2 × 1 = 6가지\n\n3 × 6 × 6 = **108** 입니다.',
     '아무도 고르지 않는 계획 하나뿐이라 **1** 입니다.'],
    '답은 `C(n1, r1) × C(n2, r2) × … × (r1 + r2 + …)!` 입니다. `C(n, r) = n! / (r! (n-r)!)` 의 나눗셈은 나머지를 다룰 때 **역원을 곱하는 것**으로 바꿉니다. 파이썬에서는 `pow(x, -1, P)` 가 x 의 역원입니다.',
    r'''
P = 1_000_000_007

def solution(zones):
    N = sum(n for n, r in zones)
    fact = [1] * (N + 1)
    for i in range(1, N + 1):
        fact[i] = fact[i - 1] * i % P
    ways = fact[sum(r for n, r in zones)]      # 고른 서버를 줄 세우기
    for n, r in zones:                         # n! / (r! (n-r)!) 의 나눗셈은 역원 곱하기
        ways = ways * fact[n] * pow(fact[r] * fact[n - r], -1, P) % P
    return ways
''', r'''
팩토리얼 표 O(N), 구역마다 역원 한 번
math.comb 로 진짜 값을 구하면 수만 자리 수가 되어 훨씬 느리다
''',
    gen=r'''
def gen(r, q, k, hi):
    o = [str(q)]
    for _ in range(q):
        l = [str(r.randint(1, k))]
        for _ in range(int(l[0])): n = r.randint(1, hi); l += [str(n), str(r.randint(0, n))]
        o.append(' '.join(l))
    return '\n'.join(o) + '\n'
def cases():
    r = random.Random(5)
    return ['1\n1 1 0\n', '2\n1 1 1\n1 4 4\n', gen(r, 10, 3, 6), gen(r, 30, 4, 30), gen(r, 30, 3, 800)]
def big(): return gen(random.Random(6), 30000, 3, 99000)
_c, _b = cases, big
def cases():
    out = ['1\n' + l + '\n' for c in _c() for l in c.split('\n')[1:] if l.strip()][:30]
    return out + ['1\n2 6000 2500 4000 1999\n']
''',
    read='([I(t[i:i + 2]) for i in range(2, len(t), 2)],)', show='str(r)', big=False,
    brute=r'''
import sys
L = sys.stdin.read().split('\n')
if L[0]:
    P = 10**9 + 7
    for x in L[1:1 + int(L[0])]:
        x = list(map(int, x.split())); w = 1; t = 0
        for n, r in zip(x[1::2], x[2::2]):
            a = c = 1
            for i in range(1, r + 1): a = a * (n - r + i) % P; c = c * i % P
            w = w * a * pow(c, P - 2, P) % P; t += r
        for i in range(1, t + 1): w = w * i % P
        print(w)
''')

fn(b, 'k_moves', '정확히 k번 이동하는 방법의 수', 'n, links, a, b, k',
    r'''
화면 `n` 개(1번부터)가 있고, `links` 의 `[u, v]` 는 u번 화면에서 v번 화면으로 가는 링크입니다.

`a` 번 화면에서 시작해 링크를 **정확히 `k` 번** 눌러 `b` 번 화면에 있게 되는 방법의 수를 1,000,000,007 로 나눈 나머지로 반환하세요. 같은 화면을 여러 번 지나도 되고, 두 화면 사이에 링크가 여러 개면 서로 다른 방법으로 칩니다.
''', r'''
1 ≤ `n` ≤ 12, `links` 의 길이 ≤ 100
0 ≤ `k` ≤ 10¹⁸
''',
    [(3, [[1, 2], [2, 1], [2, 3], [3, 1]], 1, 1, 5),
     (2, [[1, 2]], 1, 2, 0)],
    ['1-2-1-2-3-1 과 1-2-3-1-2-1, 두 가지라 **2** 입니다.',
     '한 번도 누르지 않으면 1번 화면에 그대로 있으니 **0** 입니다.'],
    'u 에서 v 로 가는 링크 수를 적은 표 A 를 행렬로 보세요. A 를 두 번 곱한 표의 (a, b) 칸이 정확히 두 번 이동하는 방법의 수입니다. 그래서 A 의 k 제곱이 답입니다. A 를 1, 2, 4, 8 … 제곱으로 키워 가며 `k` 의 이진수에서 1 인 자리만 곱하고, **a번 줄 하나**에만 곱해 가면 더 빠릅니다.',
    r'''
P = 1_000_000_007

def solution(n, links, a, b, k):
    A = [[0] * n for _ in range(n)]            # A[u][v]: u 에서 v 로 가는 링크 수
    for u, v in links:
        A[u - 1][v - 1] += 1

    def times(row, columns):                   # 줄 하나 × 행렬(열로 뒤집어 둔 것)
        return [sum(map(int.__mul__, row, c)) % P for c in columns]

    row = [0] * n
    row[a - 1] = 1                             # 0번 이동: 제자리에 있는 방법 하나
    while k:
        columns = list(zip(*A))
        if k & 1:
            row = times(row, columns)
        A = [times(x, columns) for x in A]     # 1, 2, 4, 8 … 번 이동하는 방법의 수
        k >>= 1
    return row[b - 1]
''', r'''
제곱 60번: O(n³ log k). 한 걸음씩 세면 k 가 10^18 이라 끝나지 않는다
피보나치처럼 앞의 몇 값으로 정해지는 수열도 같은 방법으로 멀리 뛴다
''',
    gen=r'''
def gen(r, n, m, q, K):
    return f'{n} {m} {q}\n' + ''.join(f'{r.randint(1, n)} {r.randint(1, n)}\n' for _ in range(m)) + ''.join(f'{r.randint(1, n)} {r.randint(1, n)} {r.randint(0, K)}\n' for _ in range(q))
def cases():
    r = random.Random(7)
    return ['1 0 2\n1 1 0\n1 1 3\n', '1 2 2\n1 1\n1 1\n1 1 10\n1 1 40\n', gen(r, 3, 5, 10, 6), gen(r, 5, 12, 20, 50), gen(r, 12, 40, 30, 500), gen(r, 8, 10, 30, 300)]
def big():
    s = gen(random.Random(8), 12, 50, 200, 10**18).split('\n')
    return '\n'.join(['12 62 200'] + [f'{i + 1} {(i + 1) % 12 + 1}' for i in range(12)] + s[1:])
def _one(c):
    ls = c.strip().split('\n'); n, m, q = map(int, ls[0].split())
    return [f'{n} {m} 1\n' + ''.join(x + '\n' for x in ls[1:1 + m] + [a]) for a in ls[1 + m:]]
_c, _b = cases, big
def cases(): return [x for c in _c() for x in _one(c)[:6]][:40]
def big(): return max(_one(_b()), key=lambda x: int(x.split()[-1]))
''',
    read='(lambda n, m: (n, [I(t[3 + 2 * i:5 + 2 * i]) for i in range(m)], *I(t[3 + 2 * m:6 + 2 * m])))(int(t[0]), int(t[1]))', show='str(r)',
    brute=r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    n, m, q = d[:3]; E = [(d[3 + 2 * i], d[4 + 2 * i]) for i in range(m)]
    for i in range(3 + 2 * m, len(d), 3):
        a, b, k = d[i:i + 3]; w = [0] * (n + 1); w[a] = 1
        while k:
            z = [0] * (n + 1)
            for u, v in E: z[v] = (z[v] + w[u]) % (10**9 + 7)
            w = z; k -= 1
        print(w[b])
''')

if __name__ == '__main__':
    preview(b)
