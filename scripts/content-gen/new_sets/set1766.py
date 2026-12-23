import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1766: 알고리즘 단원 216(희소 표·최소 공통 조상·제곱근 분할) 코드 편집기 실습 4개. 이론은 1332.
# 모스 알고리즘은 파이썬에서 단순 풀이(Counter)와 시간 차이가 크지 않아 이론에서만 다룬다.
b = SetBuilder(1766, '미리 적어 두고 건너뛰기: 구간의 출렁임, 조 단위 걸음, 트리의 두 점 사이, 바뀌는 전달 경로',
               '파이썬 solution 함수를 써서 질문이 많을 때의 준비법을 네 가지로 씁니다. 희소 표로 구간의 최댓값과 최솟값 차이를 바로 답하고, 걸음을 두 배씩 늘린 표로 10^18 걸음 뒤를 구하고, 최소 공통 조상으로 트리 위 거리를 재고, 제곱근 분할로 바뀌는 전달 경로를 따라갑니다.',
               'linux', '알고리즘', 216, 216, '🪜',
               [{"title": "cp-algorithms: Sparse Table", "url": "https://cp-algorithms.com/data_structures/sparse-table.html"},
                {"title": "Wikipedia: Lowest common ancestor", "url": "https://en.wikipedia.org/wiki/Lowest_common_ancestor"}], 1766)
b.use_case = '기록 하나에 질문이 수만 개 들어오는 조회 기능을, 처음 한 번의 준비로 질문마다 거의 바로 답하게 만들 수 있어요.'
b.advanced = True

fn(b, 'swing', '구간에서 값이 출렁인 폭', 'nums, ranges',
    r'''
지표 기록이 `nums` 에 있고 더 바뀌지 않습니다. `ranges` 의 `[l, r]` 마다 l번째부터 r번째까지(1부터 셈)의 **최댓값 - 최솟값**을 구해 차례로 담아 반환하세요.
''', r'''
1 ≤ `nums` 의 길이 ≤ 80,000
1 ≤ `ranges` 의 길이 ≤ 60,000
''',
    [([3, 9, 4, 4, 1, 7], [[1, 4], [3, 5], [6, 6]]),
     ([5, 2], [[1, 2]])],
    ['- 3, 9, 4, 4: 9 - 3 = `6`\n- 4, 4, 1: 4 - 1 = `3`\n- 한 칸이면 `0`',
     '5 - 2 = `3` 입니다.'],
    '길이 1, 2, 4, 8 … 인 모든 구간의 최댓값과 최솟값을 미리 적습니다. 길이 2^k 의 답은 길이 2^(k-1) 두 개로 만듭니다. 질문의 길이를 넘지 않는 가장 큰 2^k 를 골라 왼쪽 끝과 오른쪽 끝에 하나씩 붙이면, 겹쳐도 답은 그대로입니다.',
    r'''
def solution(nums, ranges):
    n = len(nums)
    high, low = [nums], [nums]                 # high[k][i] = i번부터 2^k 칸의 최댓값
    half = 1
    while 2 * half <= n:
        h, s = high[-1], low[-1]
        high.append(list(map(max, h, h[half:])))
        low.append(list(map(min, s, s[half:])))
        half *= 2
    answer = []
    for l, r in ranges:
        l -= 1                                 # l 이상 r 미만
        j = (r - l).bit_length() - 1
        end = r - (1 << j)                     # 오른쪽 끝에 붙인 구간의 시작
        h, s = high[j], low[j]
        answer.append(max(h[l], h[end]) - min(s[l], s[end]))
    return answer
''', r'''
준비 O(n log n), 질문마다 O(1). 값이 바뀌면 쓸 수 없고 그때는 세그먼트 트리(질문마다 O(log n))를 쓴다
''',
    gen=r'''
def gen(r, n, q, hi):
    o = [f'{n} {q}', ' '.join(str(r.randint(-hi, hi)) for _ in range(n))]
    for _ in range(q): a, c = sorted((r.randint(1, n), r.randint(1, n))); o.append(f'{a} {c}')
    return '\n'.join(o) + '\n'
def cases():
    r = random.Random(1)
    return ['1 1\n5\n1 1\n', '2 3\n5 -5\n1 2\n1 1\n2 2\n', gen(r, 7, 20, 9), gen(r, 8, 20, 9), gen(r, 100, 200, 1000), gen(r, 1000, 300, 10**6)]
def big(): return gen(random.Random(2), 80000, 60000, 10**9)
''',
    read='(lambda n: (I(t[2:2 + n]), [I(t[i:i + 2]) for i in range(2 + n, len(t), 2)]))(int(t[0]))', show='"\\n".join(map(str, r))',
    brute=r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    n, q = d[:2]; a = d[2:n + 2]
    for k in range(n + 2, n + 2 + 2 * q, 2): s = a[d[k] - 1:d[k + 1]]; print(max(s) - min(s))
''')

fn(b, 'far_handoff', '조 단위로 건네받은 뒤의 담당', 'route, s, k',
    r'''
토큰을 가진 서버는 1초마다 **정해진 다음 서버**에게 토큰을 넘깁니다. 1번 서버부터 차례로 다음 서버의 번호가 `route` 에 있습니다. 자기 자신일 수도 있습니다.

`s` 번 서버가 토큰을 가지고 시작할 때, `k` 초 뒤에 토큰을 가진 서버의 번호를 반환하세요.
''', r'''
1 ≤ `route` 의 길이 ≤ 40,000
0 ≤ `k` ≤ 10¹⁸
''',
    [([2, 3, 4, 2, 5], 1, 5),
     ([2, 3, 4, 2, 5], 5, 1000)],
    ['1 → 2 → 3 → 4 → 2 → 3 이라 5초 뒤는 **3** 번입니다.',
     '5번은 늘 자기 자신에게 넘기니 몇 초가 지나도 **5** 번입니다.'],
    '2^j 초 뒤의 서버를 적은 표를 만듭니다. 2^j 초 뒤는 2^(j-1) 초 뒤에서 다시 2^(j-1) 초 간 곳입니다. `k` 를 이진수로 보고 1 인 자리의 표만 차례로 따라가면 됩니다. 10¹⁸ 은 60비트면 충분하니 표를 60번 두 배로 늘리면 끝납니다.',
    r'''
def solution(route, s, k):
    jump = [0] + route                     # 지금은 1초 뒤
    while k:
        if k & 1:                          # k 의 이 자리가 1 이면 그만큼 간다
            s = jump[s]
        jump = [jump[x] for x in jump]     # 두 배 뒤
        k >>= 1
    return s
''', r'''
표 두 배로 늘리기 60번: O(n log k). 다음 갈 곳이 하나로 정해진 것이면 무엇이든 된다
언젠가 고리를 돌게 되니 고리의 길이로 나눈 나머지를 쓰는 풀이도 있다
''',
    gen=r'''
def gen(r, n, q, K):
    return f'{n} {q}\n' + ' '.join(str(r.randint(1, n)) for _ in range(n)) + '\n' + ''.join(f'{r.randint(1, n)} {r.randint(0, K)}\n' for _ in range(q))
def ring(r, n, q, K):
    p = list(range(2, n + 1)) + [1]
    return f'{n} {q}\n' + ' '.join(map(str, p)) + '\n' + ''.join(f'{r.randint(1, n)} {r.randint(0, K)}\n' for _ in range(q))
def cases():
    r = random.Random(3)
    return ['1 2\n1\n1 0\n1 7\n', gen(r, 5, 10, 12), ring(r, 7, 20, 100), gen(r, 60, 60, 3000), ring(r, 90, 100, 5000), gen(r, 300, 100, 2000)]
def big(): return ring(random.Random(4), 40000, 40000, 10**18)
_c, _b = cases, big
def cases():
    out = []
    for c in _c():
        ls = c.strip().split('\n')
        out += [f'{ls[0].split()[0]} 1\n{ls[1]}\n{x}\n' for x in ls[2:6]]
    return out[:40]
def big():
    ls = _b().split('\n')
    a = max((x.split() for x in ls[2:200] if x.strip()), key=lambda p: int(p[1]))
    return f'{ls[0].split()[0]} 1\n{ls[1]}\n{" ".join(a)}\n' 
''',
    read='(I(L[1].split()), *I(L[2].split()))', show='str(r)',
    brute=r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    n, q = d[:2]; p = [0] + d[2:n + 2]
    for i in range(n + 2, n + 2 + 2 * q, 2):
        s, k = d[i], d[i + 1]
        while k: s = p[s]; k -= 1
        print(s)
''')

fn(b, 'tree_delay', '사무실 두 곳 사이의 지연', 'n, links, asks',
    r'''
사무실 `n` 곳(1번부터)이 회선 n - 1 개로 **모두 이어져** 있어, 두 사무실 사이에 길은 하나뿐입니다. 회선은 `links` 에 `[a, b, 지연]` 으로 있습니다.

`asks` 의 `[a, b]` 마다 두 사무실 사이의 **지연 합**을 구해 차례로 담아 반환하세요.
''', r'''
1 ≤ `n` ≤ 50,000 (한 줄로 길게 이어질 수 있음)
1 ≤ `asks` 의 길이 ≤ 40,000
''',
    [(5, [[1, 2, 5], [1, 3, 2], [2, 4, 1], [2, 5, 7]], [[4, 5], [4, 3], [3, 3]]),
     (2, [[1, 2, 9]], [[2, 1]])],
    ['- 4 → 2 → 5: 1 + 7 = `8`\n- 4 → 2 → 1 → 3: 1 + 5 + 2 = 8\n- 같은 곳이면 `0`',
     '회선 하나를 지나 `9` 입니다.'],
    '1번을 뿌리로 보고 부모, 깊이, 1번까지의 지연 `d` 를 구합니다. 두 길이 갈라지는 곳(최소 공통 조상) c 를 알면 답은 `d[a] + d[b] - 2 * d[c]` 입니다. c 는 `up[j][v]`(v 의 2^j 칸 위) 표로 찾습니다. 깊이를 맞춘 뒤, 큰 걸음부터 둘의 조상이 **다를 때만** 함께 올라가세요.',
    r'''
def solution(n, links, asks):
    near = [[] for _ in range(n + 1)]
    for a, b, w in links:
        near[a].append((b, w))
        near[b].append((a, w))
    parent, depth, d = [0] * (n + 1), [0] * (n + 1), [0] * (n + 1)   # d: 1번까지의 지연
    parent[1] = 1                              # 뿌리의 부모는 자신
    order = [1]
    for v in order:
        for u, w in near[v]:
            if u != parent[v]:
                parent[u], depth[u], d[u] = v, depth[v] + 1, d[v] + w
                order.append(u)
    up = [parent]                              # up[j][v]: v 의 2^j 칸 위
    while 1 << len(up) <= max(depth):
        last = up[-1]
        up.append([last[x] for x in last])

    answer = []
    for a, b in asks:
        both = d[a] + d[b]
        if depth[a] < depth[b]:
            a, b = b, a
        gap, j = depth[a] - depth[b], 0
        while gap:                             # 깊이 맞추기
            if gap & 1:
                a = up[j][a]
            gap >>= 1
            j += 1
        if a != b:
            for row in reversed(up):           # 조상이 다를 때만 함께 올라간다
                if row[a] != row[b]:
                    a, b = row[a], row[b]
            a = parent[a]
        answer.append(both - 2 * d[a])         # a 는 두 길이 갈라지는 곳
    return answer
''', r'''
준비 O(n log n), 질문마다 O(log n). 한 칸씩 올라가면 한 줄로 긴 트리에서 질문마다 O(n)
질문을 미리 다 받으면 유니온 파인드로 한 번에 푸는 타잔의 방법도 있다
''',
    gen=r'''
def gen(r, n, q, near):
    p = list(range(1, n + 1)); t = p[1:]; r.shuffle(t); p = [1] + t
    e = [(p[i], p[r.randint(max(0, i - near), i - 1)]) for i in range(1, n)]; r.shuffle(e)
    return f'{n} {q}\n' + ''.join(f'{a} {b} {r.randint(1, 100)}\n' for a, b in e) + ''.join(f'{r.randint(1, n)} {r.randint(1, n)}\n' for _ in range(q))
def cases():
    r = random.Random(5)
    return ['1 1\n1 1\n', '2 2\n2 1 4\n1 2\n2 2\n', gen(r, 6, 15, 6), gen(r, 9, 20, 1), gen(r, 100, 200, 100), gen(r, 500, 200, 3)]
def big(): return gen(random.Random(6), 50000, 40000, 2)
''',
    read='(lambda n: (n, [I(t[2 + 3 * i:5 + 3 * i]) for i in range(n - 1)], [I(t[i:i + 2]) for i in range(3 * n - 1, len(t), 2)]))(int(t[0]))', show='"\\n".join(map(str, r))',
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
            n, q = d[:2]; g = [[] for _ in range(n + 1)]; e = 2 + 3 * (n - 1)
            for k in range(2, e, 3): a, b, w = d[k:k + 3]; g[a].append((b, w)); g[b].append((a, w))
            P = {1: (0, 0, 0)}; st = [1]
            while st:
                v = st.pop()
                for u, w in g[v]:
                    if u not in P: P[u] = (v, P[v][1] + 1, w); st.append(u)
            for k in range(e, e + 2 * q, 2):
                a, b = d[k:k + 2]; s = 0
                while a != b:
                    if P[a][1] < P[b][1]: a, b = b, a
                    s += P[a][2]; a = P[a][0]
                print(s, a)
    return out.getvalue()
_s = solve
def solve(x): return '\n'.join(l.split()[0] for l in _s(x).split('\n') if l)
''')

fn(b, 'relay_hops', '바뀌는 전달 경로를 끝까지 따라가기', 'jumps, commands',
    r'''
중계기가 한 줄로 있습니다. i번 중계기(1번부터)는 신호를 `i + jumps 의 i번째 값` 번으로 넘기고, 마지막 번호를 넘으면 신호가 밖으로 나갑니다. `commands` 의 명령을 차례로 처리하세요.

- `["set", i, v]`: i번의 값을 v 로 바꾸기
- `["go", i]`: i번에서 출발한 신호가 밖으로 나갈 때까지 **넘긴 횟수** 구하기

`"go"` 마다 구한 횟수를 차례로 담아 반환하세요.
''', r'''
1 ≤ `jumps` 의 길이 ≤ 50,000, 1 ≤ 각 값
1 ≤ `commands` 의 길이 ≤ 14,000
''',
    [([1, 1, 2, 1, 1], [['go', 1], ['set', 3, 1], ['go', 1]]),
     ([3, 1], [['go', 1], ['go', 2]])],
    ['- 1 → 2 → 3 → 5 → 밖: `4` 번\n- 3번을 1 로 바꾸면 4번도 들러 1 → 2 → 3 → 4 → 5 → 밖: `5` 번',
     '둘 다 바로 밖으로 나가 `1` 번입니다.'],
    '√n 칸쯤을 한 묶음으로 묶으세요. 중계기마다 "이 묶음을 벗어날 때까지 넘긴 횟수" 와 "벗어나 처음 닿는 곳" 을 적습니다. 그러면 `"go"` 는 묶음 단위로 건너뛰고, `"set"` 은 그 묶음에서 i 와 그 앞쪽만 뒤에서부터 다시 계산하면 됩니다.',
    r'''
def solution(jumps, commands):
    n = len(jumps)
    p = jumps[:]                               # 0번부터
    B = int(n ** 0.5) + 1                      # 한 묶음의 크기
    hops, out = [0] * n, [0] * n               # 묶음을 벗어날 때까지의 횟수와 닿는 곳

    def fill(i, first, end):                   # i 부터 first 까지 거꾸로 다시 계산. end 는 묶음의 끝
        for j in range(i, first - 1, -1):
            t = j + p[j]
            if t >= end:
                hops[j], out[j] = 1, t
            else:
                hops[j], out[j] = hops[t] + 1, out[t]

    for first in range(0, n, B):
        end = min(first + B, n)
        fill(end - 1, first, end)
    answer = []
    for op, i, *v in commands:
        i -= 1
        if op == 'set':
            p[i] = v[0]
            first = i // B * B
            fill(i, first, min(first + B, n))  # 이 묶음의 앞쪽만 고치면 된다
            continue
        count = 0
        while i < n:                           # 묶음 단위로 건너뛴다
            count += hops[i]
            i = out[i]
        answer.append(count)
    return answer
''', r'''
제곱근 분할. 고치기도 따라가기도 O(√n)
그대로 따라가면 O(n), 모든 답을 적어 두면 고칠 때 O(n) 이다. 둘의 가운데를 고른 셈이다
''',
    gen=r'''
def gen(r, n, q, hi):
    o = [f'{n} {q}', ' '.join(str(r.randint(1, hi)) for _ in range(n))]
    for t in range(q):
        i = r.randint(1, n)
        o.append(f'set {i} {r.randint(1, hi)}' if t < q - 1 and r.random() < .5 else f'go {i}')
    return '\n'.join(o) + '\n'
def cases():
    r = random.Random(7)
    return ['1 1\n9\ngo 1\n', '3 2\n1 1 1\ngo 1\ngo 3\n', gen(r, 6, 20, 3), gen(r, 10, 30, 4), gen(r, 100, 200, 2), gen(r, 700, 300, 5)]
def big():
    r = random.Random(8); n, q = 50000, 14000
    o = [f'{n} {q}', ' '.join(['1'] * n)]
    for t in range(q): o.append(f'set {r.randint(1, n)} {r.randint(1, 2)}' if t % 2 else f'go {r.randint(1, n // 3)}')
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
        d = sys.stdin.read().split('\n')
        if d[0]:
            n, q = map(int, d[0].split()); p = [0] + list(map(int, d[1].split()))
            for x in d[2:q + 2]:
                x = x.split(); i = int(x[1])
                if x[0] == 'set': p[i] = int(x[2]); continue
                c = 0
                while i <= n: l = i; i += p[i]; c += 1
                print(c, l)
    return out.getvalue()
_s = solve
def solve(x): return '\n'.join(l.split()[0] for l in _s(x).split('\n') if l)
''')

if __name__ == '__main__':
    preview(b)
