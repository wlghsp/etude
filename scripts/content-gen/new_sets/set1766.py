import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_kit import lab
# 세트 1766: 알고리즘 단원 216(희소 표·최소 공통 조상·제곱근 분할) 코드 편집기 실습 4개. 이론은 1332.
# 모스 알고리즘은 파이썬에서 단순 풀이(Counter)와 시간 차이가 크지 않아 이론에서만 다룬다.
b = SetBuilder(1766, '미리 적어 두고 건너뛰기: 구간의 출렁임, 조 단위 걸음, 트리의 두 점 사이, 바뀌는 전달 경로',
               '편집기에 파이썬 코드를 써서 질문이 많을 때의 준비법을 네 가지로 씁니다. 희소 표로 구간의 최댓값과 최솟값 차이를 바로 답하고, 걸음을 두 배씩 늘린 표로 10^18 걸음 뒤를 구하고, 최소 공통 조상으로 트리 위 거리를 재고, 제곱근 분할로 바뀌는 전달 경로를 따라갑니다. 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 216, 216, '🪜',
               [{"title": "cp-algorithms: Sparse Table", "url": "https://cp-algorithms.com/data_structures/sparse-table.html"},
                {"title": "Wikipedia: Lowest common ancestor", "url": "https://en.wikipedia.org/wiki/Lowest_common_ancestor"}], 1766)
b.use_case = '기록 하나에 질문이 수만 개 들어오는 조회 기능을, 처음 한 번의 준비로 질문마다 거의 바로 답하게 만들 수 있어요.'
b.advanced = True

lab(b, chk, 'swing', '구간에서 값이 출렁인 폭',
    '지표 기록 n 개는 더 바뀌지 않습니다. 구간 `l r` 마다 그 안의 **최댓값 − 최솟값**을 답하세요.\n\n입력 첫 줄은 `n q`, 둘째 줄은 기록 n 개, 다음 q 줄은 `l r`(1부터, l ≤ r)입니다. 질문마다 한 줄씩 출력하세요.'
    '\n\n입력 크기: n ≤ 80,000, q ≤ 60,000',
    '길이 1, 2, 4, 8 … 인 모든 구간의 최댓값과 최솟값을 미리 적습니다. 길이 2^k 의 답은 길이 2^(k-1) 두 개로 만듭니다. 질문의 길이를 넘지 않는 가장 큰 2^k 를 골라 왼쪽 끝과 오른쪽 끝에 하나씩 붙이면, 겹쳐도 답은 그대로입니다.',
    r'''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, q = data[0], data[1]
    high = [data[2:2 + n]]                     # high[k][i] = i번부터 2^k 칸의 최댓값
    low = [data[2:2 + n]]
    half = 1
    while 2 * half <= n:
        h, s = high[-1], low[-1]
        high.append(list(map(max, h, h[half:])))
        low.append(list(map(min, s, s[half:])))
        half *= 2
    out = []
    for k in range(2 + n, 2 + n + 2 * q, 2):
        l, r = data[k] - 1, data[k + 1]        # l 이상 r 미만
        j = (r - l).bit_length() - 1
        end = r - (1 << j)
        h, s = high[j], low[j]
        out.append(max(h[l], h[end]) - min(s[l], s[end]))
    print('\n'.join(map(str, out)))

main()
''',
    '준비 O(n log n), 질문마다 O(1). 값이 바뀌면 쓸 수 없고 그때는 세그먼트 트리(질문마다 O(log n))를 쓴다',
    '8 3\n3 9 4 4 1 7 2 6\n1 4\n3 7\n6 6\n',
    r'''
def gen(r, n, q, hi):
    o = [f'{n} {q}', ' '.join(str(r.randint(-hi, hi)) for _ in range(n))]
    for _ in range(q): a, c = sorted((r.randint(1, n), r.randint(1, n))); o.append(f'{a} {c}')
    return '\n'.join(o) + '\n'
def cases():
    r = random.Random(1)
    return ['1 1\n5\n1 1\n', '2 3\n5 -5\n1 2\n1 1\n2 2\n', gen(r, 7, 20, 9), gen(r, 8, 20, 9), gen(r, 100, 200, 1000), gen(r, 1000, 300, 10**6)]
def big(): return gen(random.Random(2), 80000, 60000, 10**9)
''', r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    n, q = d[:2]; a = d[2:n + 2]
    for k in range(n + 2, n + 2 + 2 * q, 2): s = a[d[k] - 1:d[k + 1]]; print(max(s) - min(s))
''', why='1~4번은 9 − 3 = 6, 3~7번은 7 − 1 = 6 이고, 한 칸이면 0 입니다')

lab(b, chk, 'far_handoff', '조 단위로 건네받은 뒤의 담당',
    '토큰을 가진 서버는 1초마다 **정해진 다음 서버**에게 토큰을 넘깁니다. 서버 i 의 다음은 `next[i]` 이고 자기 자신일 수도 있습니다. `s k` 를 물으면 s번 서버에서 시작해 k초 뒤에 토큰을 가진 서버를 답하세요. k 는 0 이상 10^18 이하입니다.\n\n'
    '입력 첫 줄은 `n q`, 둘째 줄은 next n 개, 다음 q 줄은 `s k` 입니다. 질문마다 한 줄씩 출력하세요.'
    '\n\n입력 크기: n, q ≤ 40,000',
    '2^j 초 뒤의 서버를 적은 표를 만듭니다. 2^j 초 뒤는 2^(j-1) 초 뒤에서 다시 2^(j-1) 초 간 곳입니다. k 를 이진수로 보고 1 인 자리의 표만 차례로 따라가면 됩니다. 10^18 은 60비트면 충분합니다. 표를 60개 다 만들어 두지 말고, 표 하나를 만들 때마다 **모든 질문을 한꺼번에** 한 자리씩 나아가게 하면 메모리도 적게 듭니다.',
    r'''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, q = data[0], data[1]
    jump = [0] + data[2:2 + n]                 # 지금은 1초 뒤
    at = data[2 + n::2]
    left = data[3 + n::2]
    while any(left):
        at = [jump[s] if k & 1 else s for s, k in zip(at, left)]
        left = [k >> 1 for k in left]
        jump = [jump[x] for x in jump]         # 두 배 뒤
    print('\n'.join(map(str, at)))

main()
''',
    '걸음 수가 K 까지면 O((n + q) log K). 다음 갈 곳이 하나로 정해진 것이면 무엇이든 된다\n언젠가 고리를 돌게 되니 고리의 길이로 나눈 나머지를 쓰는 풀이도 있다',
    '5 4\n2 3 4 2 5\n1 1\n1 5\n5 1000\n3 100\n',
    r'''
def gen(r, n, q, K):
    return f'{n} {q}\n' + ' '.join(str(r.randint(1, n)) for _ in range(n)) + '\n' + ''.join(f'{r.randint(1, n)} {r.randint(0, K)}\n' for _ in range(q))
def ring(r, n, q, K):
    p = list(range(2, n + 1)) + [1]
    return f'{n} {q}\n' + ' '.join(map(str, p)) + '\n' + ''.join(f'{r.randint(1, n)} {r.randint(0, K)}\n' for _ in range(q))
def cases():
    r = random.Random(3)
    return ['1 2\n1\n1 0\n1 7\n', gen(r, 5, 10, 12), ring(r, 7, 20, 100), gen(r, 60, 60, 3000), ring(r, 90, 100, 5000), gen(r, 300, 100, 2000)]
def big(): return ring(random.Random(4), 40000, 40000, 10**18)
''', r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    n, q = d[:2]; p = [0] + d[2:n + 2]
    for i in range(n + 2, n + 2 + 2 * q, 2):
        s, k = d[i], d[i + 1]
        while k: s = p[s]; k -= 1
        print(s)
''', why='1 → 2 → 3 → 4 → 2 → 3 이라 5초 뒤는 3 입니다. 5번은 늘 자신입니다. 3번은 3 → 4 → 2 고리를 돌고, 100 을 3 으로 나눈 나머지가 1 이라 4 입니다')

lab(b, chk, 'tree_delay', '사무실 두 곳 사이의 지연',
    '사무실 n 곳이 회선 n − 1 개로 **모두 이어져** 있습니다(트리). 두 사무실 사이에 길은 하나뿐입니다. `a b` 를 물으면 두 사무실 사이의 지연 합과, 1번 본사에서 뻗어 나온 길이 **갈라지는 사무실**(둘의 최소 공통 조상, 1번이 뿌리)을 답하세요.\n\n'
    '입력 첫 줄은 `n q`, 다음 n − 1 줄은 `a b 지연`, 다음 q 줄은 `a b` 입니다. 질문마다 `지연합 갈라지는곳` 을 한 줄씩 출력하세요.'
    '\n\n입력 크기: n ≤ 50,000, q ≤ 40,000',
    '1번에서 너비 우선으로 훑어 부모, 깊이, 본사까지의 지연 `d` 를 구합니다. 갈라지는 곳 c 를 알면 지연은 `d[a] + d[b] - 2 * d[c]` 입니다. c 는 `up[k][v]`(v 의 2^k 칸 위) 표로 찾습니다. 깊이를 맞춘 뒤, 큰 걸음부터 둘의 조상이 **다를 때만** 함께 올라가세요. 한 줄로 긴 트리도 있습니다.',
    r'''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, q = data[0], data[1]
    near = [[] for _ in range(n + 1)]
    end = 2 + 3 * (n - 1)
    for k in range(2, end, 3):
        a, b, w = data[k:k + 3]
        near[a].append((b, w))
        near[b].append((a, w))
    parent, depth, d = [0] * (n + 1), [0] * (n + 1), [0] * (n + 1)
    parent[1] = 1                              # 뿌리의 부모는 자신
    order = [1]
    for v in order:
        for u, w in near[v]:
            if u != parent[v]:
                parent[u], depth[u], d[u] = v, depth[v] + 1, d[v] + w
                order.append(u)
    up = [parent]
    while 1 << len(up) <= max(depth):
        last = up[-1]
        up.append([last[x] for x in last])

    out = []
    for k in range(end, end + 2 * q, 2):
        a, b = data[k], data[k + 1]
        base = d[a] + d[b]
        if depth[a] < depth[b]:
            a, b = b, a
        gap, j = depth[a] - depth[b], 0
        while gap:
            if gap & 1:
                a = up[j][a]
            gap >>= 1
            j += 1
        if a != b:
            for row in reversed(up):
                if row[a] != row[b]:
                    a, b = row[a], row[b]
            a = parent[a]
        out.append(f'{base - 2 * d[a]} {a}')
    print('\n'.join(out))

main()
''',
    '준비 O(n log n), 질문마다 O(log n). 한 칸씩 올라가면 한 줄로 긴 트리에서 질문마다 O(n)\n질문을 미리 다 받으면 유니온 파인드로 한 번에 푸는 타잔의 방법도 있다',
    '7 4\n1 2 5\n1 3 2\n2 4 1\n2 5 7\n3 6 4\n5 7 1\n4 7\n4 6\n2 7\n3 3\n',
    r'''
def gen(r, n, q, near):
    p = list(range(1, n + 1)); t = p[1:]; r.shuffle(t); p = [1] + t
    e = [(p[i], p[r.randint(max(0, i - near), i - 1)]) for i in range(1, n)]; r.shuffle(e)
    return f'{n} {q}\n' + ''.join(f'{a} {b} {r.randint(1, 100)}\n' for a, b in e) + ''.join(f'{r.randint(1, n)} {r.randint(1, n)}\n' for _ in range(q))
def cases():
    r = random.Random(5)
    return ['1 1\n1 1\n', '2 2\n2 1 4\n1 2\n2 2\n', gen(r, 6, 15, 6), gen(r, 9, 20, 1), gen(r, 100, 200, 100), gen(r, 500, 200, 3)]
def big(): return gen(random.Random(6), 50000, 40000, 2)
''', r'''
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
''', why='4 와 7 은 2번에서 갈라져 1 + 7 + 1 = 9, 4 와 6 은 본사를 지나 1 + 5 + 2 + 4 = 12 입니다. 2 는 7 의 조상이라 갈라지는 곳이 2 자신입니다')

lab(b, chk, 'relay_hops', '바뀌는 전달 경로를 끝까지 따라가기',
    '중계기 n 대가 한 줄로 있습니다. i번 중계기는 신호를 `i + p[i]` 번으로 넘기고, n 을 넘으면 신호가 밖으로 나갑니다. 명령이 차례로 들어옵니다.\n\n- `set i v`: p[i] 를 v(1 이상)로 바꾸기\n- `go i`: i번에서 출발한 신호가 밖으로 나갈 때까지 **넘긴 횟수**와, 밖으로 내보낸 **마지막 중계기 번호** 출력\n\n'
    '입력 첫 줄은 `n q`, 둘째 줄은 p n 개, 다음 q 줄은 명령입니다. `go` 마다 `횟수 번호` 를 한 줄씩 출력하세요.'
    '\n\n입력 크기: n ≤ 50,000, q ≤ 14,000',
    '√n 칸쯤을 한 묶음으로 묶으세요. 중계기마다 "이 묶음을 벗어날 때까지 넘긴 횟수" 와 "벗어나 처음 닿는 곳", "묶음 안에서 마지막으로 있던 곳" 을 적습니다. 그러면 `go` 는 묶음 단위로 건너뛰고, `set` 은 그 묶음에서 i 와 그 앞쪽만 뒤에서부터 다시 계산하면 됩니다.',
    r'''
import sys

def main():
    data = sys.stdin.read().split()
    if not data:
        return
    n, q = int(data[0]), int(data[1])
    p = list(map(int, data[2:2 + n]))          # 0번부터
    B = int(n ** 0.5) + 1
    hops, exit_, last = [0] * n, [0] * n, [0] * n

    def fill(i, first, end):                   # i 부터 first 까지 거꾸로 다시 계산. end 는 묶음의 끝
        for j in range(i, first - 1, -1):
            t = j + p[j]
            if t >= end:
                hops[j], exit_[j], last[j] = 1, t, j
            else:
                hops[j], exit_[j], last[j] = hops[t] + 1, exit_[t], last[t]

    for first in range(0, n, B):
        end = min(first + B, n)
        fill(end - 1, first, end)
    out = []
    k = 2 + n
    for _ in range(q):
        i = int(data[k + 1]) - 1
        if data[k] == 'set':
            p[i] = int(data[k + 2])
            first = i // B * B
            fill(i, first, min(first + B, n))
            k += 3
            continue
        count = 0
        while i < n:
            count += hops[i]
            at = last[i]
            i = exit_[i]
        out.append(f'{count} {at + 1}')
        k += 2
    print('\n'.join(out))

main()
''',
    '제곱근 분할. 고치기도 따라가기도 O(√n)\n그대로 따라가면 O(n), 모든 답을 적어 두면 고칠 때 O(n) 이다. 둘의 가운데를 고른 셈이다',
    '6 5\n1 1 2 1 1 3\ngo 1\ngo 3\nset 3 1\ngo 1\ngo 6\n',
    r'''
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
''', r'''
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
''', why='1 → 2 → 3 → 5 → 6 → 밖으로 5번이고 6번이 내보냅니다. p[3] 을 1 로 바꾸면 4번도 들러 6번이 됩니다')

if __name__ == '__main__':
    preview(b)
