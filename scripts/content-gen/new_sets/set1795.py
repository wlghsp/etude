import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1795: 알고리즘 단원 215(세그먼트 트리) 대표 유형. 1776 뒤, 1765 앞.
b = SetBuilder(1795, '세그먼트 트리 대표 유형: 구간 안의 괄호 짝, 통째로 바꾸고 합 묻기, 가장 큰 이어진 합, 조금씩만 오르는 가장 긴 줄',
               '마디에 무엇을 적으면 자식 둘을 합칠 수 있을까요? 남은 괄호의 수를 함께 적어 짝을 세고, 구간을 통째로 바꾸는 일을 미뤄 두고, 합칠 수 있도록 값 네 개를 적고, 표를 채우는 일을 돕게 합니다.',
               'linux', '알고리즘', 215, 215, '🪵',
               [{"title": "Wikipedia: Segment tree", "url": "https://en.wikipedia.org/wiki/Segment_tree"},
                {"title": "cp-algorithms: Segment Tree", "url": "https://cp-algorithms.com/data_structures/segment_tree.html"}], 1795)
b.use_case = '구간 단위로 바뀌는 많은 값에서 합, 최댓값, 빈자리 같은 것을 바로 답하는 자료구조를 직접 설계할 수 있어요.'

b.choice('자식 둘만 보고 부모를 알 수 있을까',
         '마디마다 구간의 답을 적어 두려면 **두 자식의 답만으로 부모의 답을 구할 수 있어야** 합니다. 다음 중 그대로는 안 되는 것은 무엇일까요?',
         '왼쪽이 [1, 1, 5], 오른쪽이 [2, 2, 5] 일 때 각각의 답만 듣고 전체의 답을 말할 수 있는지 하나씩 해 보세요.',
         ['가장 많이 나온 값', '가장 큰 값', '모든 값의 합', '모든 값의 최대공약수'], 0,
         '왼쪽은 1, 오른쪽은 2 가 가장 많다고 해도 전체에서는 양쪽에 하나씩 있던 5 가 똑같이 많을 수 있습니다. 두 답에는 **1등이 아니었던 값**의 정보가 없습니다. 합이나 최댓값은 합칠 수 있습니다. 여러 서버가 각자 센 것을 모을 때도 같은 일이 생깁니다. 서버별 합은 더하면 되지만, 서버별 중간값이나 서버별로 많이 나온 상위 10개만으로는 전체의 답을 알 수 없습니다.')

jfn(b, 'paired_in_range', '구간 안에서 짝이 맞는 괄호', 'text, queries',
    r'''
`(` 와 `)` 로 된 글자열 `text` 가 있습니다. `queries` 의 `[l, r]` 마다 l ~ r 번 글자만 잘라 봤을 때 **짝을 맞출 수 있는 괄호가 많아야 몇 쌍**인지 구해 차례로 담아 반환하세요. 짝이 없는 괄호는 건너뜁니다. 번호는 0 부터이고 양 끝을 포함합니다.
''', r'''
1 ≤ `text` 의 길이 ≤ 100,000, 1 ≤ `queries` 의 길이 ≤ 10,000
''',
    [('())(()', [[0, 5], [0, 2], [3, 5], [2, 3]]),
     ('((', [[0, 1]])],
    ['- 전체: 앞의 `()` 와 끝의 `()` 로 `2` 쌍\n- `())`: `1` 쌍\n- `(()`: `1` 쌍\n- `)(`: 순서가 거꾸로라 `0` 쌍',
     '닫는 괄호가 없어 `0` 입니다.'],
    '마디마다 세 가지를 적으세요: 맞춘 쌍의 수, **남은 여는 괄호**의 수, **남은 닫는 괄호**의 수. 두 조각을 붙이면 왼쪽에 남은 여는 괄호와 오른쪽에 남은 닫는 괄호가 새로 짝이 됩니다. 붙이는 순서가 중요하니, 물을 때 왼쪽에서 모은 것과 오른쪽에서 모은 것을 따로 두었다가 마지막에 합치세요.',
    r'''
def solution(text, queries):
    def join(a, b):                         # (맞춘 쌍, 남은 여는 괄호, 남은 닫는 괄호)
        new = min(a[1], b[2])
        return (a[0] + b[0] + new, a[1] + b[1] - new, a[2] + b[2] - new)

    size = 1
    while size < len(text):
        size *= 2
    tree = [(0, 0, 0)] * (2 * size)
    for i, c in enumerate(text):
        tree[size + i] = (0, 1, 0) if c == '(' else (0, 0, 1)
    for i in range(size - 1, 0, -1):
        tree[i] = join(tree[2 * i], tree[2 * i + 1])

    answer = []
    for l, r in queries:
        left = right = (0, 0, 0)
        l += size
        r += size + 1
        while l < r:
            if l & 1:
                left = join(left, tree[l])
                l += 1
            if r & 1:
                r -= 1
                right = join(tree[r], right)    # 오른쪽 조각은 앞에 붙인다
            l //= 2
            r //= 2
        answer.append(join(left, right)[0])
    return answer
''', r'''
질문마다 O(log n). 구간마다 처음부터 세면 구간의 길이만큼 걸린다
답(맞춘 쌍)만 적으면 합칠 수 없다. 합치는 데 필요한 것을 함께 적으면 된다
''',
    r'''
def args(r):
    out = [('(', [[0, 0]]), ('()', [[0, 0], [1, 1], [0, 1]])]
    for n, m in ((5, 15), (9, 30), (33, 60), (100, 200)):
        out.append((''.join(r.choice('()') for _ in range(n)), [sorted(r.randrange(n) for _ in 'ab') for _ in range(m)]))
    return out
''', r'''
def slow(t, qs):
    out = []
    for l, r in qs:
        stack = []; c = 0
        for i in range(l, r + 1):
            if t[i] == '(': stack.append(i)
            elif stack: stack.pop(); c += 1
        out.append(c)
    return out
''', r'''
def big_args(r): return (''.join(r.choice('()') for _ in range(100000)), [[r.randrange(20000), 99999 - r.randrange(20000)] for _ in range(10000)])
''')

jfn(b, 'assign_sum', '구간을 통째로 바꾸고 합 묻기', 'values, commands',
    r'''
서버마다 요청 수 제한이 `values` 에 있습니다.

- `["set", l, r, x]`: l ~ r 번 서버의 제한을 **모두 x 로** 바꾼다 (양 끝 포함)
- `["sum", l, r]`: l ~ r 번 서버의 제한의 합을 묻는다

번호는 0 부터입니다. `sum` 의 답을 차례로 담아 반환하세요.
''', r'''
1 ≤ `values` 의 길이 ≤ 100,000, 1 ≤ `commands` 의 길이 ≤ 10,000
0 ≤ l ≤ r < 서버의 수, 0 ≤ 값 ≤ 10,000
''',
    [([1, 2, 3, 4], [['sum', 0, 3], ['set', 1, 2, 10], ['sum', 0, 1], ['set', 0, 3, 0], ['set', 3, 3, 7], ['sum', 2, 3]]),
     ([5], [['sum', 0, 0]])],
    ['처음은 `10`, [1, 10, 10, 4] 에서 앞의 둘은 `11`, 모두 0 이 되었다가 마지막만 7 이라 `7` 입니다.',
     '한 대뿐이라 `5` 입니다.'],
    '구간이 마디에 통째로 들어가면 그 마디의 합만 `x × 길이` 로 고치고 "아래는 모두 x" 라는 쪽지를 남깁니다. 나중에 그 아래로 내려갈 일이 생길 때 쪽지를 **자식에게 넘기고 지웁니다**. 0 으로 바꾸라는 쪽지도 있으니 "쪽지 없음" 은 0 이 아니라 `None` 으로 두세요.',
    r'''
def solution(values, commands):
    size = 1
    while size < len(values):
        size *= 2
    tree = [0] * size + values + [0] * (size - len(values))
    note = [None] * (2 * size)              # 아래를 모두 이 값으로 바꾸라는 쪽지
    for i in range(size - 1, 0, -1):
        tree[i] = tree[2 * i] + tree[2 * i + 1]

    def put(i, count, x):
        tree[i] = x * count
        note[i] = x

    def push(i, count):
        if note[i] is not None:
            put(2 * i, count // 2, note[i])
            put(2 * i + 1, count // 2, note[i])
            note[i] = None

    def assign(i, lo, hi, l, r, x):         # 마디 i 는 lo ~ hi - 1 을 맡는다
        if r <= lo or hi <= l:
            return
        if l <= lo and hi <= r:
            put(i, hi - lo, x)
            return
        push(i, hi - lo)
        mid = (lo + hi) // 2
        assign(2 * i, lo, mid, l, r, x)
        assign(2 * i + 1, mid, hi, l, r, x)
        tree[i] = tree[2 * i] + tree[2 * i + 1]

    def total(i, lo, hi, l, r):
        if r <= lo or hi <= l:
            return 0
        if l <= lo and hi <= r:
            return tree[i]
        push(i, hi - lo)
        mid = (lo + hi) // 2
        return total(2 * i, lo, mid, l, r) + total(2 * i + 1, mid, hi, l, r)

    answer = []
    for command in commands:
        if command[0] == 'set':
            _, l, r, x = command
            assign(1, 0, size, l, r + 1, x)
        else:
            _, l, r = command
            answer.append(total(1, 0, size, l, r + 1))
    return answer
''', r'''
명령마다 O(log n). 더하기 쪽지는 쌓이지만 바꾸기 쪽지는 새것이 옛것을 덮는다
더하기와 바꾸기를 함께 받으면 바꾸기가 올 때 밀린 더하기를 지워야 한다. 순서가 뜻을 갖기 때문이다
''',
    r'''
def mk(r, n, m):
    out = []
    for _ in range(m):
        a, b = sorted(r.randrange(n) for _ in 'ab')
        out.append(['set', a, b, r.randint(0, 9) * r.randint(0, 1)] if r.random() < .5 else ['sum', a, b])
    return ([r.randint(0, 9) for _ in range(n)], out)
def args(r): return [mk(r, n, m) for n, m in ((1, 6), (2, 20), (5, 40), (16, 100), (60, 300), (100, 600))]
''', r'''
def slow(v, cs):
    v = v[:]; out = []
    for c in cs:
        s = 0
        for i in range(c[1], c[2] + 1):
            if c[0] == 'set': v[i] = c[3]
            else: s += v[i]
        if c[0] == 'sum': out.append(s)
    return out
''', r'''
def big_args(r):
    n = 100000; out = []
    for _ in range(5000):
        out.append(['set', r.randrange(n // 5), n - 1 - r.randrange(n // 5), r.randint(0, 10000)])
        out.append(['sum', r.randrange(n // 5), n - 1 - r.randrange(n // 5)])
    return ([r.randint(0, 10000) for _ in range(n)], out)
''')

b.choice('미뤄 둔 일을 영영 안 하면',
         '게으른 전파에서 구간 전체를 100번 바꾸고 **한 번도 묻지 않았습니다**. 100만 칸의 잎 가운데 실제로 고쳐진 칸은 몇 개일까요?',
         '전체를 바꾸는 명령은 뿌리에 쪽지를 남기고 끝납니다. 쪽지는 언제 아래로 내려가나요?',
         ['하나도 고쳐지지 않는다', '100만 칸이 모두 고쳐진다', '100번 바꿨으니 100칸이 고쳐진다', '깊이만큼 20칸이 고쳐진다'], 0,
         '쪽지 한 장이 100번 덮여 쓰였을 뿐입니다. **아무도 보지 않은 중간 결과는 만들지 않아도 된다**는 것이 게으른 전파의 이득입니다. 운영체제가 메모리를 달라는 요청에 바로 채우지 않고 처음 쓸 때 주는 것, 파일 쓰기를 모아 두었다가 디스크에 한 번에 쓰는 것도 같은 생각입니다. 대신 미룬 일이 있다는 것을 잊지 않게 누군가는 쪽지를 봐야 합니다.')

jfn(b, 'live_best_run', '바뀌는 값에서 가장 큰 이어진 합', 'values, updates',
    r'''
날마다의 손익이 `values` 에 있고, 정정이 `updates` 에 `[자리, 새 값]` 으로 차례로 옵니다.

정정을 하나씩 반영할 때마다 **이어진 구간의 합 중 가장 큰 값**을 구해 모두 담아 반환하세요. 구간은 비울 수 없습니다. 적어도 하루는 골라야 합니다.
''', r'''
1 ≤ `values` 의 길이 ≤ 50,000, 1 ≤ `updates` 의 길이 ≤ 10,000
-10,000 ≤ 값 ≤ 10,000
''',
    [([2, -5, 3], [[1, -1], [2, -4], [0, -2]]),
     ([1], [[0, -7]])],
    ['- [2, -1, 3]: 모두 더한 `4`\n- [2, -1, -4]: 첫날만 `2`\n- [-2, -1, -4]: 가장 덜 나쁜 `-1`',
     '하루는 골라야 해서 `-7` 입니다.'],
    '가장 큰 합만 적으면 두 자식을 합칠 수 없습니다. 답이 **가운데를 걸칠** 수 있으니까요. 마디마다 (합, 왼쪽 끝에서 시작하는 최대, 오른쪽 끝에서 끝나는 최대, 답) 넷을 적으세요. 걸치는 답은 왼쪽의 "오른쪽 끝 최대" + 오른쪽의 "왼쪽 끝 최대" 입니다.',
    r'''
def solution(values, updates):
    size = 1
    while size < len(values):
        size *= 2
    empty = (0, -inf, -inf, -inf)
    tree = [empty] * (2 * size)

    def join(a, b):                         # (합, 왼쪽 끝부터, 오른쪽 끝까지, 가장 큰 것)
        return (a[0] + b[0],
                max(a[1], a[0] + b[1]),
                max(b[2], b[0] + a[2]),
                max(a[3], b[3], a[2] + b[1]))

    for i, v in enumerate(values):
        tree[size + i] = (v, v, v, v)
    for i in range(size - 1, 0, -1):
        tree[i] = join(tree[2 * i], tree[2 * i + 1])

    answer = []
    for i, v in updates:
        i += size
        tree[i] = (v, v, v, v)
        i //= 2
        while i:
            tree[i] = join(tree[2 * i], tree[2 * i + 1])
            i //= 2
        answer.append(tree[1][3])
    return answer
''', r'''
정정마다 O(log n). 매번 카데인으로 처음부터 구하면 O(n) 이라 5억 번이 된다
답 하나로 합쳐지지 않으면, 합치는 데 필요한 것을 마디에 더 적는다. 분할 정복에서 하던 일과 같다
''',
    r'''
def args(r): return [([-3], [[0, -1], [0, 5]]), ([-1, -2, -3], [[1, -9]])] + [([r.randint(-h, h) for _ in range(n)], [[r.randrange(n), r.randint(-h, h)] for _ in range(m)]) for n, m, h in ((3, 9, 5), (5, 20, 9), (16, 40, 9), (33, 60, 100))]
''', r'''
def slow(v, us):
    v = v[:]; out = []
    for i, x in us:
        v[i] = x; best = None
        for a in range(len(v)):
            s = 0
            for b in range(a, len(v)):
                s += v[b]
                if best is None or s > best: best = s
        out.append(best)
    return out
''', r'''
def big_args(r): return ([r.randint(-10000, 10000) for _ in range(50000)], [[r.randrange(50000), r.randint(-10000, 10000)] for _ in range(10000)])
''')

jfn(b, 'gentle_climb', '조금씩만 오르는 가장 긴 줄', 'values, gap',
    r'''
트래픽 기록 `values` 에서 몇 개를 골라(순서는 그대로) **점점 커지되 바로 앞에 고른 것보다 많아야 `gap` 만큼만** 커지게 하려 합니다.

고를 수 있는 가장 많은 개수를 반환하세요.
''', r'''
1 ≤ `values` 의 길이 ≤ 50,000
1 ≤ 값 ≤ 100,000, 1 ≤ `gap` ≤ 100,000
''',
    [([4, 2, 1, 4, 3, 4, 5, 8, 15], 3),
     ([1, 5], 3)],
    ['1, 3, 4, 5, 8 로 `5` 개입니다. 15 는 8 보다 7 이나 커서 붙일 수 없습니다.',
     '4 나 커져 이을 수 없으니 `1` 입니다.'],
    '값 v 로 끝나는 가장 긴 개수를 `best[v]` 에 적으면, 새 값 v 의 답은 **`best[v - gap] ~ best[v - 1]` 의 최댓값 + 1** 입니다. 이 구간 최댓값을 묻고 한 칸을 고치는 일을 세그먼트 트리에 맡기세요. 자리는 원래 자리가 아니라 값입니다.',
    r'''
def solution(values, gap):
    size = 1 << 17                          # 100,000 보다 큰 2의 거듭제곱
    tree = [0] * (2 * size)
    for v in values:
        l = max(0, v - gap) + size
        r = v + size                        # v 는 넣지 않는다
        best = 0
        while l < r:
            if l & 1:
                best = max(best, tree[l])
                l += 1
            if r & 1:
                r -= 1
                best = max(best, tree[r])
            l //= 2
            r //= 2
        i = v + size
        while i and tree[i] < best + 1:     # 더 길 때만 고친다
            tree[i] = best + 1
            i //= 2
    return tree[1]
''', r'''
O(n log 값의 범위). 앞의 값을 모두 돌아보면 O(n^2) 이다
gap 이 없으면 이분 탐색으로 더 간단히 풀린다. 조건이 붙어 "가장 작은 끝만 남기기" 가 안 될 때 트리를 쓴다
''',
    r'''
def args(r): return [([7], 1), ([3, 3, 3], 5), ([3, 2, 1], 2), ([1, 100000], 100000)] + [([r.randint(1, h) for _ in range(n)], g) for n, h, g in ((8, 9, 2), (15, 20, 4), (40, 30, 3), (200, 100, 9), (300, 100000, 5000))]
''', r'''
def slow(v, g):
    best = []
    for i, x in enumerate(v): best.append(1 + max([best[j] for j in range(i) if v[j] < x <= v[j] + g], default=0))
    return max(best)
''', r'''
def big_args(r): return ([r.randint(1, 100000) for _ in range(50000)], 5000)
''')

b.choice('트리를 다시 짜야 할까',
         '서버 100만 대 가운데 "**지금 꺼진 서버가 하나라도 있는 구간인지**" 를 자주 묻습니다. 합을 묻는 세그먼트 트리만 있다면 어떻게 할까요?',
         '켜진 서버를 1, 꺼진 서버를 0 으로 적으면 구간의 합은 무엇을 뜻하나요?',
         ['합이 구간의 길이와 같은지 본다', '최솟값 트리를 반드시 새로 만든다', '구간의 서버를 하나씩 다시 확인한다', '합이 0 보다 큰지만 확인한다'], 0,
         '합이 길이와 같으면 모두 켜져 있습니다. 새 자료구조를 만드는 대신 **무엇을 1 로 적을지**를 바꾼 것입니다. "꺼진 것이 몇 대인지", "k 번째로 켜진 서버는 어디인지" 도 같은 트리로 됩니다. 새 문제를 만나면 새 도구부터 찾기 전에, 가진 도구가 답할 수 있는 모양으로 바꿀 수 있는지 먼저 보세요.')

if __name__ == '__main__':
    preview(b)
