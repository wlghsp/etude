import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1796: 알고리즘 단원 216(희소 테이블·두 배씩 뛰기·제곱근 분할) 대표 유형. 1777 뒤, 1766 앞.
b = SetBuilder(1796, '미리 계산 대표 유형: k 대 위의 상사, 길에서 가장 비싼 구간, 나눠지는지 묻기, 건너뛰며 더하기',
               '질문이 오기 전에 조금 적어 두면 질문마다 빨라집니다. 두 배씩 뛰는 표로 조상을 찾고, 뛰면서 최댓값도 챙기고, 겹쳐도 되는 계산을 표로 만들고, 큰 질문과 작은 질문을 나눠 다룹니다.',
               'linux', '알고리즘', 216, 216, '🪜',
               [{"title": "Wikipedia: Range minimum query", "url": "https://en.wikipedia.org/wiki/Range_minimum_query"},
                {"title": "cp-algorithms: Binary Lifting", "url": "https://cp-algorithms.com/graph/lca_binary_lifting.html"}], 1796)
b.use_case = '질문이 수만 번 들어오는 상황에서, 무엇을 얼마나 미리 계산해 둘지 정해 질문마다 걸리는 시간을 줄일 수 있어요.'

b.choice('몇 번 물어야 본전일까',
         '100만 칸의 표를 미리 만드는 데 2,000만 번 계산합니다. 만들고 나면 질문은 1번, 만들지 않으면 질문마다 약 100만 번입니다. 질문이 몇 번을 넘으면 만드는 편이 이득일까요?',
         '표를 만드는 값을 질문마다 아끼는 양으로 나누어 보세요.',
         ['20번쯤', '1,000번쯤', '100만 번쯤', '2,000만 번쯤'], 0,
         '질문 20번이면 만들지 않아도 2,000만 번이라 그때부터는 만드는 편이 낫습니다. **미리 하는 일은 질문 수로 나눠 갚는 빚**입니다. 데이터베이스 색인도, 컨테이너 이미지의 캐시도 똑같습니다. 거꾸로, 한두 번 묻고 버릴 자료라면 그냥 한 번 훑는 것이 가장 빠릅니다. 자료가 자주 바뀌어 표를 다시 만들어야 한다면 셈이 또 달라집니다.')

jfn(b, 'kth_boss', 'k 대 위의 상사', 'boss, queries',
    r'''
`boss[i]` 는 직원 i 의 바로 위 상사입니다. 대표는 -1 입니다. `queries` 의 `[직원, k]` 마다 그 직원의 **k 대 위 상사**를 구하세요. k 가 1 이면 바로 위 상사, 0 이면 자기 자신입니다. 대표보다 위로 올라가면 -1 입니다.

답을 차례로 담아 반환하세요.
''', r'''
1 ≤ `boss` 의 길이 ≤ 50,000, 1 ≤ `queries` 의 길이 ≤ 30,000
0 ≤ k ≤ 1,000,000,000
''',
    [([-1, 0, 1, 1, 3], [[4, 1], [4, 2], [4, 3], [4, 4], [2, 0]]),
     ([-1], [[0, 1]])],
    ['4 → 3 → 1 → 0 순서로 올라가 `3`, `1`, `0`, 그 위는 없어 `-1`, 마지막은 자기 자신 `2` 입니다.',
     '대표 위에는 없어 `-1` 입니다.'],
    '`up[j][i]` 를 "i 의 2의 j 제곱 대 위" 로 두면 `up[j + 1][i] = up[j][up[j][i]]` 입니다. k 를 이진수로 보고 켜진 비트만큼 뛰면 됩니다. 없는 상사 -1 은 번호 하나를 더 만들어(예: n 번) **자기 자신을 가리키게** 하면 따로 검사하지 않아도 됩니다.',
    r'''
def solution(boss, queries):
    n = len(boss)
    up = [[n if b < 0 else b for b in boss] + [n]]      # n 번은 "없음". 거기서는 계속 n
    while len(up) < n.bit_length():
        last = up[-1]
        up.append([last[last[i]] for i in range(n + 1)])

    answer = []
    for person, k in queries:
        if k >= n:                          # 사람 수보다 많이 올라갈 수는 없다
            answer.append(-1)
            continue
        j = 0
        while k:
            if k & 1:
                person = up[j][person]
            k >>= 1
            j += 1
        answer.append(-1 if person == n else person)
    return answer
''', r'''
표 O(n log n), 질문마다 O(log n). 한 칸씩 올라가면 한 줄로 늘어선 조직에서 질문마다 5만 걸음이다
"없음" 을 자기 자신으로 돌아오는 마디로 두면 경계 검사가 사라진다
''',
    r'''
def mk(r, n, m, near):
    b = [-1] + [r.randint(max(0, i - near), i - 1) for i in range(1, n)]; p = list(range(n)); r.shuffle(p)
    out = [0] * n
    for i, x in enumerate(b): out[p[i]] = -1 if x < 0 else p[x]
    return (out, [[r.randrange(n), r.choice([r.randint(0, n), r.randint(0, 5)])] for _ in range(m)])
def args(r): return [([-1], [[0, 0], [0, 1000000000]]), mk(r, 2, 6, 1), mk(r, 5, 20, 2), mk(r, 16, 60, 1), mk(r, 60, 200, 3), mk(r, 200, 300, 200)]
''', r'''
def slow(b, qs):
    out = []
    for x, k in qs:
        while k and x >= 0: x = b[x]; k -= 1
        out.append(x)
    return out
''', r'''
def big_args(r):
    n = 50000; return ([-1] + list(range(n - 1)), [[n - 1 - r.randrange(5000), r.randint(30000, 40000)] for _ in range(30000)])
''')

jfn(b, 'worst_on_path', '두 지점 사이에서 가장 비싼 구간', 'parent, cost, queries',
    r'''
지점들이 트리 모양으로 이어져 있습니다. 뿌리는 0 번이고 `parent[i]` 는 i 의 부모(`parent[0]` 은 -1), `cost[i]` 는 i 와 부모를 잇는 링크의 지연(`cost[0]` 은 0)입니다. **부모의 번호는 언제나 자기보다 작습니다.**

`queries` 의 `[u, v]` 마다 u 에서 v 로 가는 길의 링크 중 **가장 큰 지연**을 담아 반환하세요. u 와 v 가 같으면 0 입니다.
''', r'''
1 ≤ 지점의 수 ≤ 30,000, 1 ≤ `queries` 의 길이 ≤ 10,000
1 ≤ 링크의 지연 ≤ 1,000,000
''',
    [([-1, 0, 0, 1, 1], [0, 4, 7, 2, 9], [[3, 4], [3, 2], [1, 0], [2, 2]]),
     ([-1], [0], [[0, 0]])],
    ['- 3 → 1 → 4: 2 와 9 중 `9`\n- 3 → 1 → 0 → 2: 2, 4, 7 중 `7`\n- 1 → 0: `4`\n- 같은 곳: `0`',
     '움직이지 않아 `0` 입니다.'],
    '두 배씩 뛰는 표를 만들 때 **뛰는 동안 지난 최댓값**도 함께 적으세요: `top[j+1][i] = max(top[j][i], top[j][up[j][i]])`. 두 지점의 깊이를 맞추고, 만나기 바로 전까지 함께 뛰어오르며 지난 최댓값을 모읍니다.',
    r'''
def solution(parent, cost, queries):
    n = len(parent)
    depth = [0] * n
    for i in range(1, n):
        depth[i] = depth[parent[i]] + 1     # 부모의 번호가 더 작아 먼저 정해져 있다
    up = [[0] + parent[1:]]
    top = [cost[:]]
    while len(up) < max(1, n.bit_length()):
        u, t = up[-1], top[-1]
        up.append([u[u[i]] for i in range(n)])
        top.append([max(t[i], t[u[i]]) for i in range(n)])

    def worst(a, b):
        best = 0
        if depth[a] < depth[b]:
            a, b = b, a
        gap = depth[a] - depth[b]
        for j in range(len(up)):            # 깊은 쪽을 같은 깊이까지 올린다
            if gap >> j & 1:
                best = max(best, top[j][a])
                a = up[j][a]
        if a == b:
            return best
        for j in range(len(up) - 1, -1, -1):
            if up[j][a] != up[j][b]:        # 아직 만나지 않는 만큼만 뛴다
                best = max(best, top[j][a], top[j][b])
                a, b = up[j][a], up[j][b]
        return max(best, top[0][a], top[0][b])

    return [worst(a, b) for a, b in queries]
''', r'''
질문마다 O(log n). 뛰어오르는 표에는 합, 최댓값, 최솟값처럼 이어 붙일 수 있는 것을 함께 실을 수 있다
최소 신장 트리에서 이 값을 구하면, 두 지점을 잇는 모든 길 가운데 가장 비싼 구간이 가장 싼 길의 답이 된다
''',
    r'''
def mk(r, n, m, near):
    return ([-1] + [r.randint(max(0, i - near), i - 1) for i in range(1, n)], [0] + [r.randint(1, 99) for _ in range(n - 1)], [[r.randrange(n), r.randrange(n)] for _ in range(m)])
def args(r): return [mk(r, 2, 4, 1), mk(r, 5, 20, 2), mk(r, 9, 40, 9), mk(r, 17, 60, 1), mk(r, 60, 200, 4), mk(r, 200, 300, 200)]
''', r'''
def slow(p, c, qs):
    out = []
    for a, b in qs:
        x = {}; m = 0
        while a >= 0: x[a] = m; m = max(m, c[a]); a = p[a]
        m = 0
        while b not in x: m = max(m, c[b]); b = p[b]
        out.append(max(m, x[b]))
    return out
''', r'''
def big_args(r):
    n = 30000; return ([-1] + [max(0, i - 2) for i in range(1, n)], [0] + [r.randint(1, 10 ** 6) for _ in range(n - 1)], [[n - 1 - r.randrange(3000), n - 1 - r.randrange(3000)] for _ in range(10000)])
''')

b.choice('값 하나가 바뀌면 몇 칸을 고칠까',
         '값 1,024개로 희소 표를 만들었습니다. `table[k][i]` 는 i 에서 시작하는 길이 2^k 구간의 최솟값입니다. **한가운데 값 하나**가 바뀌면 이 표에서 다시 구해야 하는 칸은 몇 칸쯤일까요?',
         '길이 1 인 구간 중 그 값을 품는 것은 1개, 길이 2 는 2개, 길이 4 는 4개입니다. 길이 512 까지 가면 몇 개일까요?',
         ['약 1,000칸', '약 10칸', '약 100칸', '약 100만 칸'], 0,
         '그 값을 품는 구간은 길이 1, 2, 4, …, 256, 512 마다 1, 2, 4, …, 256, 512개이고 길이 1,024 는 1개입니다. 모두 더하면 1,023 + 1 = 1,024칸입니다. 같은 일을 세그먼트 트리는 잎에서 뿌리까지 11칸만 고치면 됩니다. '
         '희소 표가 묻기 한 번을 두 칸으로 끝내는 것은 **겹치는 구간을 아주 많이 적어 둔 덕**이고, 그 대가를 고칠 때 치릅니다. 자료구조를 고를 때는 "묻기가 빠른가" 와 "고치기가 얼마나 비싼가" 를 함께 봅니다.')

jfn(b, 'range_divides', '구간의 모든 수를 나누는가', 'sizes, queries',
    r'''
디스크 크기가 `sizes` 에 있습니다. `queries` 의 `[l, r, d]` 마다 l ~ r 번 디스크의 크기가 **모두 d 로 나누어떨어지면** `True`, 아니면 `False` 를 담아 반환하세요. 번호는 0 부터이고 양 끝을 포함합니다.
''', r'''
1 ≤ `sizes` 의 길이 ≤ 50,000, 1 ≤ `queries` 의 길이 ≤ 30,000
1 ≤ 크기 ≤ 1,000,000,000, 1 ≤ d ≤ 1,000,000,000
''',
    [([12, 18, 30, 7], [[0, 2, 6], [0, 2, 4], [2, 3, 1], [3, 3, 7]]),
     ([5], [[0, 0, 10]])],
    ['12, 18, 30 은 모두 6 으로 나눠져 `True`, 18 은 4 로 안 나눠져 `False`, 1 로는 언제나 `True`, 7 은 7 로 나눠져 `True` 입니다.',
     '5 는 10 으로 나눠지지 않아 `False` 입니다.'],
    '모든 수가 d 로 나누어떨어진다는 것은 **최대공약수가 d 로 나누어떨어진다**는 것과 같습니다. 최대공약수는 같은 칸이 겹쳐도 답이 그대로라, 구간 최솟값과 똑같은 희소 테이블로 답할 수 있습니다. `gcd` 는 import 없이 쓸 수 있습니다.',
    r'''
def solution(sizes, queries):
    table = [sizes[:]]                      # table[j][i]: i 부터 2의 j 제곱 개의 최대공약수
    step = 1
    while 2 * step <= len(sizes):
        last = table[-1]
        table.append([gcd(last[i], last[i + step]) for i in range(len(last) - step)])
        step *= 2

    answer = []
    for l, r, d in queries:
        j = (r - l + 1).bit_length() - 1
        g = gcd(table[j][l], table[j][r - (1 << j) + 1])
        answer.append(g % d == 0)
    return answer
''', r'''
표 O(n log n), 질문마다 표를 두 번 읽는다. 하나씩 나눠 보면 질문마다 구간의 길이만큼 걸린다
"모두 ~ 인가" 를 구간에서 바로 답할 수 있는 값 하나로 바꾸는 것이 핵심이다
''',
    r'''
def mk(r, n, m):
    k = r.choice([2, 6, 12]); a = [k * r.randint(1, 30) if r.random() < .85 else r.randint(1, 99) for _ in range(n)]; q = []
    for _ in range(m): i, j = sorted((r.randrange(n), min(n - 1, r.randrange(n)))); q.append([i, min(j, i + r.randint(0, 9)), r.choice([1, 2, 3, 6, k, 5])])
    return (a, q)
def args(r): return [([1], [[0, 0, 1], [0, 0, 2]]), mk(r, 3, 10), mk(r, 8, 40), mk(r, 17, 60), mk(r, 100, 300), mk(r, 64, 200)]
''', r'''
def slow(a, qs):
    out = []
    for l, r, d in qs:
        ok = True
        for i in range(l, r + 1):
            if a[i] % d: ok = False; break
        out.append(ok)
    return out
''', r'''
def big_args(r): return ([720720 * r.randint(1, 1000) for _ in range(50000)], [[r.randrange(10000), 49999 - r.randrange(10000), r.choice([720720, 1001, 5040, 16])] for _ in range(30000)])
''')

jfn(b, 'jump_sums', 'step 칸씩 건너뛰며 더하기', 'values, queries',
    r'''
`queries` 의 `[start, step]` 마다 `values[start] + values[start + step] + values[start + 2 × step] + …` 를 배열 끝까지 더한 값을 구해 차례로 담아 반환하세요.
''', r'''
1 ≤ `values` 의 길이 ≤ 60,000, 1 ≤ `queries` 의 길이 ≤ 60,000
0 ≤ start < `values` 의 길이, 1 ≤ step ≤ `values` 의 길이
0 ≤ 값 ≤ 1,000
''',
    [([1, 2, 3, 4, 5], [[0, 2], [1, 3], [4, 1]]),
     ([7], [[0, 1]])],
    ['1 + 3 + 5 = `9`, 2 + 5 = `7`, 마지막 하나 `5` 입니다.',
     '하나뿐이라 `7` 입니다.'],
    'step 이 크면 몇 번만 뛰면 끝나니 **그냥 더해도** 빠릅니다. step 이 작으면 오래 걸리지만, 작은 step 은 **몇 가지뿐**입니다. 작은 step 마다 뒤에서부터 `s[i] = values[i] + s[i + step]` 표를 만들어 두세요. 질문에 실제로 나온 step 만 만들면 더 좋습니다.',
    r'''
def solution(values, queries):
    n = len(values)
    limit = int(n ** 0.5) // 2 + 1          # 이보다 작은 step 은 표를 만든다
    by_step = defaultdict(list)
    answer = [0] * len(queries)
    for q, (start, step) in enumerate(queries):
        if step >= limit:
            answer[q] = sum(values[start::step])
        else:
            by_step[step].append((q, start))
    for step, asks in by_step.items():      # 표는 step 하나씩 만들고 버린다
        s = values + [0] * step
        for i in range(n - 1, -1, -1):
            s[i] += s[i + step]
        for q, start in asks:
            answer[q] = s[start]
    return answer
''', r'''
O((n + 질문 수) x √n). 표를 step 마다 만들고 버려서 메모리는 n 칸이면 된다
큰 것과 작은 것을 다른 방법으로 다루면 둘 다 느린 경우가 없다. 질문을 모아 순서를 바꿔 답하는 것은 오프라인 처리다
''',
    r'''
def args(r): return [([3, 4], [[0, 1], [1, 1], [0, 2]])] + [([r.randint(0, 9) for _ in range(n)], [[r.randrange(n), r.choice([r.randint(1, n), r.randint(1, min(4, n))])] for _ in range(m)]) for n, m in ((4, 12), (9, 40), (50, 100), (300, 300))]
''', r'''
def slow(v, qs):
    out = []
    for i, k in qs:
        s = 0
        while i < len(v): s += v[i]; i += k
        out.append(s)
    return out
''', r'''
def big_args(r): return ([r.randint(0, 1000) for _ in range(60000)], [[r.randrange(20000), r.randint(1, 9)] for _ in range(60000)])
''')

b.choice('질문을 모두 받고 나서 답해도 된다면',
         '방금 문제는 질문을 **step 별로 모아** 답했습니다. 채팅창처럼 질문 하나에 답해야 다음 질문이 오는 곳에서는 왜 이 방법을 그대로 쓸 수 없을까요?',
         '모아 놓고 순서를 바꾸려면 무엇을 먼저 알아야 하나요?',
         ['뒤의 질문을 미리 볼 수 없기 때문이다', '질문의 수가 너무 많아지기 때문이다', '답을 저장할 곳이 없기 때문이다', '질문마다 배열이 바뀌기 때문이다'], 0,
         '그때는 작은 step 의 표를 모두 만들어 두어야 해서 메모리가 √n 배 듭니다. **미리 다 알 수 있는가**(오프라인)와 **올 때마다 답해야 하는가**(온라인)는 같은 문제를 전혀 다르게 만듭니다. 밤에 돌리는 정산은 순서를 마음대로 바꿀 수 있지만 결제는 그럴 수 없습니다. 문제를 읽을 때 "정말 하나씩 바로 답해야 하나" 를 먼저 물어보세요.')

if __name__ == '__main__':
    preview(b)
