import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_kit import lab
# 세트 1767: 알고리즘 단원 217(수학과 정수론) 코드 편집기 실습 4개. 이론은 1333.
# 겹침: 1314 cron_pileup(크론이 몰리는 때를 훑어 찾기)과 달리 시작이 어긋난 주기들이 처음 겹치는 때를 계산으로 구한다.
b = SetBuilder(1767, '수학으로 풀기: 주기가 겹치는 때, 구간의 소수, 조합의 수, k번 이동하는 방법',
               '편집기에 파이썬 코드를 써서 하나씩 해 보면 끝나지 않는 계산 네 가지를 수학으로 줄입니다. 확장 유클리드로 어긋난 주기들이 처음 겹치는 때를, 구간 체로 1조 근처의 소수를, 팩토리얼 표로 조합의 수를, 행렬 거듭제곱으로 정확히 k번 이동하는 방법의 수를 구합니다. 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 217, 217, '🔢',
               [{"title": "Wikipedia: Chinese remainder theorem", "url": "https://en.wikipedia.org/wiki/Chinese_remainder_theorem"},
                {"title": "Wikipedia: Sieve of Eratosthenes", "url": "https://en.wikipedia.org/wiki/Sieve_of_Eratosthenes"}], 1767)
b.use_case = '작업 주기가 언제 겹치는지, 경우의 수가 얼마인지처럼 하나씩 세면 끝나지 않는 계산을 몇 줄로 바꿀 수 있어요.'
b.advanced = True

lab(b, chk, 'sync_time', '어긋난 주기들이 처음 겹치는 때',
    '작업마다 주기 `p` 와 첫 실행 시각 `r`(0 ≤ r < p)이 있어 r, r + p, r + 2p, … 에 돕니다. 한 묶음의 작업이 **모두 동시에 도는 가장 이른 시각**을 구하세요. 그런 때가 없으면 `never` 입니다.\n\n'
    '입력 첫 줄은 묶음 수 T 입니다. 묶음마다 첫 줄은 작업 수 k, 다음 k 줄은 `p r` 입니다. 묶음마다 한 줄씩 출력하세요. 답은 10^30 이 넘을 수도 있습니다.'
    '\n\n입력 크기: T ≤ 3,000, k ≤ 8, p ≤ 10,000',
    '두 작업을 하나로 합치세요. "t 를 p1 로 나눈 나머지가 r1" 이고 "p2 로 나눈 나머지가 r2" 인 t 는, 있다면 lcm(p1, p2) 마다 하나씩 있습니다. `r1 + p1 × x` 꼴로 놓고 x 를 구합니다. 차이 `r2 - r1` 이 gcd 로 나누어떨어지지 않으면 겹치는 때가 없습니다. x 는 `pow(p1 // g, -1, p2 // g)` 로 구할 수 있습니다.',
    r'''
import sys
from math import gcd

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    pos, out = 1, []
    for _ in range(data[0]):
        k = data[pos]
        P, R = 1, 0                            # 지금까지 합친 작업: R, R+P, R+2P, ...
        ok = True
        for i in range(pos + 1, pos + 1 + 2 * k, 2):
            p, r = data[i], data[i + 1]
            g = gcd(P, p)
            if (r - R) % g:
                ok = False
                break
            m = p // g
            x = (r - R) // g * pow(P // g, -1, m) % m   # R + P*x 가 p 로 나눠 r 이 남는 가장 작은 x
            R += P * x
            P *= m                             # 최소공배수
        pos += 1 + 2 * k
        out.append(str(R) if ok else 'never')
    print('\n'.join(out))

main()
''',
    '중국인의 나머지 정리. 작업마다 O(log p) 이고 답이 아무리 커도 상관없다\n주기들이 서로소가 아니면 겹치는 때가 아예 없을 수 있다. 4분마다(0분 시작)와 6분마다(3분 시작)는 짝수와 홀수라 만나지 않는다',
    '3\n2\n4 1\n6 3\n2\n4 0\n6 3\n3\n5 2\n7 3\n9 4\n',
    r'''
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
''', r'''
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
''', why='첫 묶음은 1, 5, 9 … 와 3, 9 … 라 9 입니다. 둘째는 짝수와 홀수라 만나지 않습니다. 셋째는 157 을 5, 7, 9 로 나눈 나머지가 2, 3, 4 입니다')

lab(b, chk, 'prime_window', '1조 근처의 소수 세기',
    'L 이상 R 이하의 소수가 몇 개인지와, 이웃한 두 소수 사이가 가장 넓은 곳의 **간격**을 구하세요. L 은 1 이상, R 은 10^12 이하이고 R − L 은 30만 이하입니다.\n\n'
    '입력은 `L R` 한 줄입니다. `count 개수` 와 `gap 간격` 을 한 줄씩 출력하세요. 소수가 둘보다 적으면 간격은 0 입니다.',
    'R 까지 모두 지우는 것은 불가능하지만, R 이하의 합성수는 **√R 이하의 소수로 반드시 나누어떨어집니다**. √R(많아야 100만)까지의 소수를 먼저 구하고, 그 배수만 [L, R] 칸에서 지우세요. 시작하는 배수는 `max(p × p, L 이상인 첫 배수)` 입니다. 1 은 소수가 아닙니다. `bytearray` 에 건너뛰는 조각으로 한꺼번에 지우면 빠릅니다.',
    r'''
import sys
from math import isqrt

def main():
    data = sys.stdin.read().split()
    if not data:
        return
    L, R = int(data[0]), int(data[1])
    top = isqrt(R)
    small = bytearray([1]) * (top + 1)
    window = bytearray([1]) * (R - L + 1)      # window[i] 는 L + i
    for p in range(2, top + 1):
        if not small[p]:
            continue
        for sieve, size, start in ((small, top + 1, p * p), (window, R - L + 1, max(p * p, (L + p - 1) // p * p) - L)):
            if start < size:
                sieve[start::p] = bytes(len(range(start, size, p)))
    if L == 1:
        window[0] = 0
    count = gap = 0
    before = None
    for i, alive in enumerate(window):
        if alive:
            count += 1
            if before is not None:
                gap = max(gap, i - before)
            before = i
    print('count', count)
    print('gap', gap)

main()
''',
    '구간 체. √R 까지의 체와 구간 길이만큼만 메모리를 쓴다\n수마다 √R 까지 나눠 보면 소수 하나에 나눗셈 수만 번이 든다',
    '90 130\n',
    r'''
def cases():
    r = random.Random(3); o = ['1 1\n', '1 2\n', '1 10\n', '2 3\n', '24 28\n', '4 4\n', '49 49\n', '1 1000\n', '10000 10400\n']
    for _ in range(4): a = r.randint(1, 10**6); o.append(f'{a} {a + r.randint(0, 300)}\n')
    return o
def big(): return '999999700000 1000000000000\n'
''', r'''
import sys
d = sys.stdin.read().split()
if d:
    L, R = map(int, d); P = []
    for v in range(max(L, 2), R + 1):
        p = 2
        while p * p <= v and v % p: p += 1
        if p * p > v: P.append(v)
    print('count', len(P)); print('gap', max([b - a for a, b in zip(P, P[1:])] or [0]))
''', why='97, 101, 103, 107, 109, 113, 127 의 7개이고 113 과 127 사이가 14 로 가장 넓습니다')

lab(b, chk, 'pick_ways', '점검 순서를 정하는 방법의 수',
    '구역마다 서버가 있고, 구역 안에서 점검할 서버를 정해진 수만큼 고릅니다. 고른 서버들을 하루에 한 대씩 **모두 한 줄로** 세워 점검 순서까지 정합니다. 서로 다른 계획의 수를 1,000,000,007 로 나눈 나머지를 구하세요.\n\n'
    '입력 첫 줄은 질문 수 q 입니다. 질문마다 한 줄에 `k n1 r1 n2 r2 … nk rk`(구역 i 의 서버 n_i 대에서 r_i 대, 0 ≤ r_i ≤ n_i)입니다. 한 질문의 n 을 모두 더하면 30만 이하입니다. 질문마다 한 줄씩 출력하세요.'
    '\n\n입력 크기: q ≤ 30,000',
    '답은 `C(n1, r1) × C(n2, r2) × … × (r1 + r2 + …)!` 입니다. `n! / (r! (n-r)!)` 의 나눗셈은 나머지 세계에서 **역원을 곱하는 것**으로 바꿉니다. 팩토리얼 표를 한 번 만들고, 마지막 팩토리얼의 역원만 `pow(x, -1, P)` 로 구한 뒤 거꾸로 내려가며 나머지 역원을 채우세요.',
    r'''
import sys

P = 1_000_000_007

def main():
    lines = sys.stdin.read().split('\n')
    if not lines[0].strip():
        return
    asks = [list(map(int, line.split())) for line in lines[1:1 + int(lines[0])]]
    N = max(sum(a[1::2]) for a in asks)
    fact = [1] * (N + 1)
    for i in range(1, N + 1):
        fact[i] = fact[i - 1] * i % P
    inv = [1] * (N + 1)                        # inv[i] = 1 / i!
    inv[N] = pow(fact[N], -1, P)
    for i in range(N, 0, -1):
        inv[i - 1] = inv[i] * i % P
    out = []
    for a in asks:
        ways = fact[sum(a[2::2])]
        for n, r in zip(a[1::2], a[2::2]):
            ways = ways * fact[n] % P * inv[r] % P * inv[n - r] % P
        out.append(ways)
    print('\n'.join(map(str, out)))

main()
''',
    '준비 O(N), 구역마다 곱셈 세 번\n질문마다 곱셈을 처음부터 하면 O(q × N). math.comb 로 진짜 값을 구하면 수만 자리 수가 되어 더 느리다',
    '4\n1 5 2\n2 3 1 4 2\n1 6 0\n2 2 2 1 1\n',
    r'''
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
''', r'''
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
''', why='첫 줄은 C(5,2) × 2! = 20, 둘째 줄은 3 × 6 × 3! = 108 입니다. 아무도 고르지 않는 계획은 1가지, 넷째 줄은 1 × 1 × 3! = 6 입니다')

lab(b, chk, 'k_moves', '정확히 k번 이동하는 방법의 수',
    '화면 n 개와 한 화면에서 다른 화면으로 가는 링크들이 있습니다. a번 화면에서 시작해 링크를 **정확히 k번** 눌러 b번 화면에 있게 되는 방법의 수를 1,000,000,007 로 나눈 나머지로 답하세요. 같은 화면을 여러 번 지나도 되고, 두 화면 사이에 링크가 여러 개면 서로 다른 방법으로 칩니다.\n\n'
    '입력 첫 줄은 `n m q`(n ≤ 12), 다음 m 줄은 링크 `u v`(u 에서 v 로), 다음 q 줄은 `a b k`(0 ≤ k ≤ 10^18)입니다. 질문마다 한 줄씩 출력하세요.'
    '\n\n입력 크기: m ≤ 100, q ≤ 200',
    'u 에서 v 로 가는 링크 수를 적은 표 A 를 행렬로 보세요. A 를 두 번 곱한 표의 (a, b) 칸이 정확히 두 번 이동하는 방법의 수입니다. 그래서 A 의 k 제곱이 답입니다. A 의 1, 2, 4, 8 … 제곱을 한 번만 구해 두고, 질문마다 **a번 줄 하나**에만 곱해 가면 훨씬 빠릅니다.',
    r'''
import sys

P = 1_000_000_007

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, m, q = data[:3]
    A = [[0] * n for _ in range(n)]
    for k in range(3, 3 + 2 * m, 2):
        A[data[k] - 1][data[k + 1] - 1] += 1
    asks = data[3 + 2 * m:]

    def times(row, columns):                   # 줄 하나 × 행렬(열로 뒤집어 둔 것)
        return [sum(map(int.__mul__, row, c)) % P for c in columns]

    powers = []                                # A 의 1, 2, 4, ... 제곱을 열로 뒤집어 둔다
    for _ in range(max(asks[2::3]).bit_length()):
        columns = list(zip(*A))
        powers.append(columns)
        A = [times(row, columns) for row in A]
    out = []
    for i in range(0, 3 * q, 3):
        a, b, k = asks[i:i + 3]
        row = [0] * n
        row[a - 1] = 1                         # 0번 이동: 제자리에 있는 방법 하나
        for columns in powers:
            if k & 1:
                row = times(row, columns)
            k >>= 1
        out.append(row[b - 1])
    print('\n'.join(map(str, out)))

main()
''',
    '제곱 표 O(n³ log k), 질문마다 O(n² log k). 한 걸음씩 세면 O(m × k) 라 k 가 10^18 이면 끝나지 않는다\n피보나치처럼 앞의 몇 값으로 정해지는 수열도 같은 방법으로 멀리 뛴다',
    '3 4 4\n1 2\n2 1\n2 3\n3 1\n1 1 2\n1 1 5\n2 3 0\n1 3 30\n',
    r'''
def gen(r, n, m, q, K):
    return f'{n} {m} {q}\n' + ''.join(f'{r.randint(1, n)} {r.randint(1, n)}\n' for _ in range(m)) + ''.join(f'{r.randint(1, n)} {r.randint(1, n)} {r.randint(0, K)}\n' for _ in range(q))
def cases():
    r = random.Random(7)
    return ['1 0 2\n1 1 0\n1 1 3\n', '1 2 2\n1 1\n1 1\n1 1 10\n1 1 40\n', gen(r, 3, 5, 10, 6), gen(r, 5, 12, 20, 50), gen(r, 12, 40, 30, 500), gen(r, 8, 10, 30, 300)]
def big():
    s = gen(random.Random(8), 12, 50, 200, 10**18).split('\n')
    return '\n'.join(['12 62 200'] + [f'{i + 1} {(i + 1) % 12 + 1}' for i in range(12)] + s[1:])
''', r'''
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
''', why='1 → 2 → 1 한 가지, 5번은 1-2-1-2-3-1 과 1-2-3-1-2-1 두 가지입니다. 0번이면 다른 화면에 있을 수 없어 0 입니다')

if __name__ == '__main__':
    preview(b)
