import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1768: 알고리즘 단원 218(확률적 자료구조와 무작위) 코드 편집기 실습 4개. 이론은 1334.
# 채점이 되도록 해시 식과 무작위로 정할 값(층 높이)을 문제에서 정해 준다. 무작위 알고리즘 자체는 이론에서 다룬다.
b = SetBuilder(1768, '확률적 자료구조 만들기: 블룸 필터, 카운트-민 스케치, 하이퍼로그로그, 스킵 리스트',
               '파이썬 solution 함수를 써서 데이터베이스와 캐시 안에 들어 있는 확률적 자료구조 네 가지를 직접 만듭니다. 해시 식을 정해 두어 답이 하나로 나오게 했습니다. 어디서 틀린 답이 생기는지도 함께 봅니다.',
               'linux', '알고리즘', 218, 218, '🎲',
               [{"title": "Wikipedia: Bloom filter", "url": "https://en.wikipedia.org/wiki/Bloom_filter"},
                {"title": "Wikipedia: HyperLogLog", "url": "https://en.wikipedia.org/wiki/HyperLogLog"},
                {"title": "Wikipedia: Skip list", "url": "https://en.wikipedia.org/wiki/Skip_list"}], 1768)
b.use_case = 'Redis 나 저장소 엔진의 확률적 자료구조가 속에서 무엇을 하는지, 언제 얼마나 틀리는지를 직접 만들어 본 사람의 눈으로 볼 수 있어요.'
b.advanced = True

fn(b, 'bloom', '블룸 필터 만들기', 'm, hashes, commands',
    r'''
칸 `m` 개가 모두 꺼진 채로 시작하는 **블룸 필터**를 만듭니다. `hashes` 의 `[a, b]` 하나가 해시 함수 하나이고, 열쇠 x 의 칸은 `(a × x + b) % m` 입니다.

- `["add", x]`: x 의 칸을 모두 켜기
- `["ask", x]`: x 의 칸이 **모두** 켜져 있는지 보기

`"ask"` 마다 모두 켜져 있으면 `True`, 하나라도 꺼져 있으면 `False` 를 차례로 담아 반환하세요.
''', r'''
1 ≤ `m` ≤ 300,000
1 ≤ `hashes` 의 길이 ≤ 5
1 ≤ `commands` 의 길이 ≤ 80,000
''',
    [(10, [[3, 1], [7, 4]], [['add', 2], ['ask', 2], ['ask', 5], ['ask', 12]]),
     (4, [[1, 0]], [['ask', 3], ['add', 3], ['ask', 3]])],
    ['- 2 를 넣으면 7번(3 × 2 + 1)과 8번(7 × 2 + 4 = 18) 칸이 켜져 `True`\n- 5 의 칸은 6번과 9번이라 `False`. 넣은 적이 없는 것이 확실함\n- 12 는 넣은 적이 없지만 칸이 7번과 8번이라 True. 이런 헛걸음을 거짓 양성이라 함',
     '처음에는 꺼져 있어 `False`, 넣은 뒤에는 `True` 입니다.'],
    '칸은 `bytearray(m)` 이면 충분합니다. 넣은 열쇠를 따로 저장할 필요가 없습니다. 해시마다 칸 번호를 구해, 넣을 때는 켜고 물을 때는 모두 켜져 있는지(`all`) 봅니다.',
    r'''
def solution(m, hashes, commands):
    bits = bytearray(m)
    answer = []
    for op, x in commands:
        if op == 'add':
            for a, b in hashes:
                bits[(a * x + b) % m] = 1
        else:
            answer.append(all(bits[(a * x + b) % m] for a, b in hashes))
    return answer
''', r'''
명령마다 해시 k 번. 열쇠가 몇 개든 필터의 크기는 그대로다
넣은 열쇠 n 개에 M = 10n, k = 7 쯤이면 거짓 양성이 1% 안팎이다. no 는 절대 틀리지 않는다
''',
    gen=r'''
def gen(r, M, k, q, hi, p):
    o = [f'{M} {k} {q}'] + [f'{r.randint(1, 10**9)} {r.randint(0, 10**9)}' for _ in range(k)]
    return '\n'.join(o + [f'{"add" if t < q - 1 and r.random() < p else "ask"} {r.randint(1, hi)}' for t in range(q)]) + '\n'
def cases():
    r = random.Random(1)
    return ['1 1 3\n1 0\nask 7\nadd 1\nask 7\n', gen(r, 10, 2, 20, 12, .3), gen(r, 60, 3, 60, 100, .4), gen(r, 1000, 4, 500, 2000, .4), gen(r, 700, 2, 600, 10**9, .5)]
def big(): return gen(random.Random(2), 300000, 5, 80000, 10**9, .5)
''',
    read='(lambda k: (int(t[0]), [I(t[3 + 2 * i:5 + 2 * i]) for i in range(k)], [[p[0]] + I(p[1:]) for p in map(str.split, L[1 + k:]) if p]))(int(t[1]))', show='"\\n".join("maybe" if x else "no" for x in r)',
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
            M, k, q = map(int, d[:3]); H = [(int(d[3 + 2 * i]), int(d[4 + 2 * i])) for i in range(k)]; K = []; f = 0
            for i in range(3 + 2 * k, len(d), 2):
                x = int(d[i + 1])
                if d[i] == 'add': K.append(x); continue
                if all(any((c * y + e) % M == (a * x + b) % M for y in K for c, e in H) for a, b in H): print('maybe'); f += x not in K
                else: print('no')
            print('false', f)
    return out.getvalue()
_s = solve
def solve(x): return '\n'.join(_s(x).strip().split('\n')[:-1])
''')

fn(b, 'count_min', '몇 줄짜리 표로 횟수 어림하기', 'w, hashes, commands',
    r'''
요청 IP 의 횟수를 작은 표로 어림하는 **카운트-민 스케치**를 만듭니다. 표는 `hashes` 의 수만큼 줄이 있고 줄마다 칸이 `w` 개입니다. `hashes` 의 `[a, b]` 가 한 줄의 해시이고, IP(정수) x 의 칸은 `(a × x + b) % 1000003 % w` 입니다.

- `["hit", x, c]`: x 가 c 번 왔음. 줄마다 x 의 칸에 c 더하기
- `["est", x]`: 줄마다 x 의 칸을 읽어 **가장 작은 값** 구하기

`"est"` 마다 구한 값을 차례로 담아 반환하세요.
''', r'''
1 ≤ `w` ≤ 2,000
1 ≤ `hashes` 의 길이 ≤ 4
1 ≤ `commands` 의 길이 ≤ 70,000
''',
    [(4, [[5, 1], [3, 2]], [['hit', 10, 100], ['hit', 7, 3], ['hit', 6, 20], ['est', 10], ['est', 7]]),
     (2, [[1, 0]], [['est', 5], ['hit', 5, 2], ['est', 5]])],
    ['- 10 과 6 은 두 줄 모두에서 같은 칸에 들어가 100 + 20 = `120` 으로 보임. 실제보다 커질 수 있지만 작아지지는 않음\n- 7 은 다른 칸이라 정확히 `3`',
     '아직 안 왔으니 `0`, 두 번 온 뒤에는 `2` 입니다.'],
    '줄마다 길이 `w` 인 리스트 하나를 두고 칸 번호를 구해 더하거나 읽으면 됩니다. 같은 칸에 다른 IP 가 섞이면 값이 커지기만 하니, 여러 줄 가운데 **가장 덜 섞인** 최솟값이 실제에 가장 가깝습니다.',
    r'''
def solution(w, hashes, commands):
    rows = [(a, b, [0] * w) for a, b in hashes]
    answer = []
    for op, x, *c in commands:
        if op == 'hit':
            for a, b, row in rows:
                row[(a * x + b) % 1000003 % w] += c[0]
        else:
            answer.append(min(row[(a * x + b) % 1000003 % w] for a, b, row in rows))
    return answer
''', r'''
명령마다 줄 수만큼. 메모리는 d × w 로 정해져 있고 IP 가 몇 개든 늘지 않는다
칸을 늘리면 어긋나는 크기가, 줄을 늘리면 크게 어긋날 확률이 준다
''',
    gen=r'''
def gen(r, d, w, q, hi):
    o = [f'{d} {w} {q}'] + [f'{r.randint(1, 10**6)} {r.randint(0, 10**6)}' for _ in range(d)]
    for t in range(q):
        x = r.randint(1, hi) if r.random() < .6 else r.randint(1, max(1, hi // 20))
        o.append(f'hit {x} {r.randint(1, 50)}' if t < q - 1 and r.random() < .5 else f'est {x}')
    return '\n'.join(o) + '\n'
def cases():
    r = random.Random(3)
    return ['1 1 2\n1 0\nest 5\nest 6\n', '1 1 3\n1 0\nhit 5 2\nhit 6 1\nest 6\n', gen(r, 2, 5, 30, 10), gen(r, 3, 20, 200, 100), gen(r, 4, 100, 500, 2000), gen(r, 1, 50, 300, 10**9)]
def big(): return gen(random.Random(4), 4, 2000, 70000, 10**9)
''',
    read='(lambda d: (int(t[1]), [I(t[3 + 2 * i:5 + 2 * i]) for i in range(d)], [[p[0]] + I(p[1:]) for p in map(str.split, L[1 + d:]) if p]))(int(t[0]))', show='"\\n".join(map(str, r))',
    brute=r'''
# 큰 입력의 시간도 잰다
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
        import sys
        L = sys.stdin.read().split('\n')
        if L[0]:
            d, w, q = map(int, L[0].split()); R = [tuple(map(int, x.split())) for x in L[1:d + 1]]; H = []; off = 0
            f = lambda i, x: (R[i][0] * x + R[i][1]) % 1000003 % w
            for l in L[d + 1:d + 1 + q]:
                l = l.split(); x = int(l[1])
                if l[0] == 'hit': H.append((x, int(l[2]))); continue
                g = min(sum(c for y, c in H if f(i, y) == f(i, x)) for i in range(d)); print(g); off += g - sum(c for y, c in H if y == x)
            print('off', off)
    return out.getvalue()
_s = solve
def solve(x): return '\n'.join(_s(x).strip().split('\n')[:-1])
''')

fn(b, 'hll', '서로 다른 방문자 수를 칸 몇 개로 어림하기', 'p, hashes',
    r'''
방문자마다 32비트 해시값이 `hashes` 에 있습니다. 칸 m = 2^`p` 개(처음엔 모두 0)만 써서 **서로 다른 방문자 수**를 어림합니다.

1. 해시값의 **맨 위 `p` 비트**가 칸 번호입니다.
2. 나머지 32 - p 비트에서 **앞에 이어진 0 의 개수 + 1** 을 구해, 칸의 값보다 크면 바꿉니다. 나머지가 모두 0 이면 32 - p + 1 입니다.
3. 모두 처리한 뒤 칸의 값마다 `2^(33 - 값)` 을 구해 모두 더한 것을 S 라 합니다. 답은 `7 × m × m × 2^33 // (10 × S)` 입니다.

어림한 방문자 수를 반환하세요.
''', r'''
4 ≤ `p` ≤ 14
0 ≤ `hashes` 의 길이 ≤ 100,000, 0 ≤ 해시값 < 2³²
''',
    [(4, [305419896, 4026531840, 305419896]),
     (4, [])],
    ['- 305419896 은 16진수로 12345678. 맨 위 4비트는 1, 나머지 2345678 은 0 두 개로 시작해 1번 칸에 3\n- 4026531840 은 F0000000. 나머지가 모두 0 이라 15번 칸에 29\n- 같은 값이 다시 와도 칸은 그대로\n\n식에 넣으면 **12** 입니다.',
     '칸이 모두 0 이면 S = 16 × 2^33 이라 7 × 16 ÷ 10 의 몫 **11** 입니다. 방문자가 아주 적을 때는 이렇게 크게 어긋나서, 실제 구현은 빈 칸의 수로 따로 계산합니다.'],
    '맨 위 p 비트는 `h >> (32 - p)`, 나머지는 `h & ((1 << (32 - p)) - 1)` 입니다. 앞의 0 개수는 `32 - p - 나머지.bit_length()` 입니다. 정수로만 계산하니 소수점 걱정은 없습니다.',
    r'''
def solution(p, hashes):
    m, width = 1 << p, 32 - p
    mask = (1 << width) - 1
    cell = [0] * m
    for h in hashes:
        j = h >> width                                  # 맨 위 p 비트
        rank = width - (h & mask).bit_length() + 1      # 앞에 이어진 0 의 개수 + 1
        cell[j] = max(cell[j], rank)
    S = sum(1 << 33 - x for x in cell)
    return (7 * m * m << 33) // (10 * S)
''', r'''
방문자마다 O(1), 메모리는 칸 m 개뿐이다. 같은 방문자가 다시 와도 해시가 같아 아무것도 바뀌지 않는다
실제 구현은 칸 수에 맞춘 상수(m 이 크면 0.7213 쯤)를 쓴다
''',
    gen=r'''
def gen(r, p, q, ask, pool):
    P = [r.randrange(1 << 32) for _ in range(pool)]
    return f'{p} {q}\n' + ''.join('count\n' if t == q - 1 or r.random() < ask else f'see {r.choice(P)}\n' for t in range(q))
def cases():
    r = random.Random(5)
    return ['4 3\nsee 0\nsee 4294967295\ncount\n', gen(r, 4, 20, .3, 10), gen(r, 4, 300, .1, 1000), gen(r, 6, 900, .1, 2000), gen(r, 10, 500, .1, 300), gen(r, 14, 300, .02, 300)]
def big(): return gen(random.Random(6), 13, 100000, .4, 10**5)
_c = cases
def cases():
    out = []
    for c in _c() + [gen(random.Random(6), 13, 100000, .4, 10**5)]:
        ls = c.strip().split('\n')
        see = [x for x in ls[1:] if x[0] == 's']
        out.append(f'{ls[0].split()[0]} {len(see) + 1}\n' + '\n'.join(see + ['count']) + '\n')
    return out
''',
    read='(int(t[0]), [int(x.split()[1]) for x in L[1:] if x.startswith("see")])', show='str(r)', big=False,
    brute=r'''
import sys
d = sys.stdin.read().split('\n')
if d[0]:
    p, q = map(int, d[0].split()); m = 2 ** p; seen = []
    for l in d[1:q + 1]:
        if l != 'count': seen.append(format(int(l[4:]), '032b')); continue
        c = {}
        for b in seen:
            j, rest = b[:p], b[p:]; z = len(rest) - len(rest.lstrip('0')) + 1; c[j] = max(c.get(j, 0), z)
        S = sum(2 ** (33 - v) for v in c.values()) + (m - len(c)) * 2 ** 33
        print(7 * m * m * 2 ** 33 // (10 * S))
''')

fn(b, 'skip_steps', '급행 층을 타고 찾아가는 걸음 수', 'keys, heights, targets',
    r'''
스킵 리스트에 열쇠 `keys` 가 작은 것부터 있고, `heights` 는 열쇠마다의 층 높이입니다. 높이가 h 인 열쇠는 1층부터 h층까지 놓입니다. 맨 앞에는 모든 층에 있는 출발점이 있습니다. x 는 이렇게 찾습니다.

1. 가장 높은 층의 출발점에서 시작합니다.
2. 같은 층의 다음 열쇠가 x **이하**이면 그리로 한 걸음 갑니다.
3. 다음 열쇠가 없거나 x 보다 크면 한 층 내려갑니다. 1층에서 더 내려갈 수 없으면 끝입니다.

`targets` 의 값마다 **옆으로 간 걸음 수**를 구해 차례로 담아 반환하세요.
''', r'''
1 ≤ `keys` 의 길이 = `heights` 의 길이 ≤ 60,000, 높이 ≤ 18
1 ≤ `targets` 의 길이 ≤ 50,000
''',
    [([10, 20, 30, 40, 50], [1, 3, 1, 2, 1], [50, 5, 25]),
     ([1, 2], [1, 1], [2])],
    ['- 50: 3층에서 20, 2층에서 40, 1층에서 50 으로 `3` 걸음\n- 5: 첫 열쇠보다 작아 `0` 걸음\n- 25: 3층에서 20 으로 가고, 아래층의 다음 열쇠는 모두 25 보다 커서 `1` 걸음',
     '모두 1층뿐이라 하나씩 `2` 걸음입니다.'],
    '층마다 "다음 열쇠의 번호" 를 적은 표를 먼저 만드세요. 뒤에서부터 열쇠를 보며 층별로 "가장 최근에 본 열쇠" 를 기억하면, 열쇠 i 의 1~h층 다음 열쇠가 바로 나옵니다. 모든 열쇠가 모든 층의 칸을 가질 필요는 없습니다. 높이만큼만 두면 됩니다.',
    r'''
def solution(keys, heights, targets):
    n, top = len(keys), max(heights)
    keys = [None] + keys + [float('inf')]      # 0번은 출발점, n+1번은 끝
    ahead = [n + 1] * top                      # 층별로 바로 뒤에 있는 열쇠 번호
    nxt = [None] * (n + 1)
    for i in range(n, 0, -1):                  # 뒤에서부터 보며 층마다 다음 열쇠를 적는다
        h = heights[i - 1]
        nxt[i] = ahead[:h]
        ahead[:h] = [i] * h
    nxt[0] = ahead
    answer = []
    for x in targets:
        at = steps = 0
        for level in range(top - 1, -1, -1):
            while keys[nxt[at][level]] <= x:
                at = nxt[at][level]
                steps += 1
        answer.append(steps)
    return answer
''', r'''
동전 던지기로 높이를 정하면 층마다 기대 걸음이 상수라 모두 O(log n)
높이가 모두 1 이면 그냥 연결 리스트라 O(n) 이다. 높이를 섞는 것이 전부인 자료구조다
''',
    gen=r'''
def h(r):
    k = 1
    while r.random() < .5 and k < 18: k += 1
    return k
def gen(r, n, q, hi, f):
    K = sorted(r.sample(range(1, hi), n))
    return f'{n} {q}\n' + ''.join(f'{k} {f(r)}\n' for k in K) + ' '.join(str(r.randint(0, hi)) for _ in range(q)) + '\n'
def cases():
    r = random.Random(7)
    return ['1 3\n5 2\n4 5 6\n', gen(r, 6, 10, 20, h), gen(r, 20, 30, 60, lambda r: 1), gen(r, 100, 100, 1000, h), gen(r, 1000, 200, 10**6, h), gen(r, 60, 60, 200, lambda r: r.randint(1, 4))]
def big(): return gen(random.Random(8), 60000, 50000, 10**9, h)
''',
    read='(lambda n: (I(t[2:2 + 2 * n:2]), I(t[3:3 + 2 * n:2]), I(t[2 + 2 * n:])))(int(t[0]))', show='"\\n".join(map(str, r))',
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
            n, q = d[:2]; K = [(d[2 + 2 * i], d[3 + 2 * i]) for i in range(n)]
            for x in d[2 + 2 * n:]:
                at, s = 0, 0
                for lv in range(max(h for _, h in K), 0, -1):
                    for k, h in K:
                        if h >= lv and at < k <= x: at = k; s += 1
                print(at or '-', s)
    return out.getvalue()
_s = solve
def solve(x): return '\n'.join(l.split()[-1] for l in _s(x).split('\n') if l)
''')

if __name__ == '__main__':
    preview(b)
