import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1794: 알고리즘 단원 214(펜윅 트리) 대표 유형. 1775(214 첫 실습) 뒤, 1764 앞.
b = SetBuilder(1794, '펜윅 트리 대표 유형: 표에서 더하기, 돌아가며 뽑기, 구간에 더하고 구간 묻기, 기준 이하 세기',
               '펜윅 트리 하나로 할 수 있는 일을 넓혀 갑니다. 줄이 아니라 표에서 합을 묻고, 남은 것 중 몇 번째를 바로 찾고, 구간에 더하면서 구간의 합을 묻고, 질문의 순서를 바꿔 구간에서 기준 이하인 값을 셉니다.',
               'linux', '알고리즘', 214, 214, '🎋',
               [{"title": "Wikipedia: Fenwick tree", "url": "https://en.wikipedia.org/wiki/Fenwick_tree"},
                {"title": "cp-algorithms: Fenwick Tree", "url": "https://cp-algorithms.com/data_structures/fenwick.html"}], 1794)
b.use_case = '값이 계속 바뀌는 대시보드에서 합계와 순위, 기준 이하의 수를 매번 다시 계산하지 않고 바로 답하게 만들 수 있어요.'

b.choice('묻는 일이 거의 없다면',
         '값을 하루에 100만 번 고치고, 앞부분의 합은 하루에 **한 번**만 묻습니다. 100만 칸짜리 자료에서 무엇이 가장 알맞을까요?',
         '펜윅 트리는 고칠 때마다 많아야 20칸, 평균 10칸쯤 고칩니다. 그냥 배열이면 몇 칸인가요?',
         ['그냥 배열에 적고 물을 때 다 더한다', '펜윅 트리로 고치기와 묻기를 나눈다', '누적합 배열을 고칠 때마다 다시 만든다', '세그먼트 트리로 모든 구간을 적어 둔다'], 0,
         '배열이면 고치기 100만 번에 한 번 더하는 100만 번, 모두 200만 번입니다. 펜윅 트리는 고치는 데만 약 1,000만 번입니다. 펜윅 트리가 빛나는 것은 **고치기와 묻기가 둘 다 많을 때**입니다. 한쪽이 드물면 그쪽을 비싸게 두고 자주 하는 쪽을 싸게 만드는 편이 낫습니다. 저장소가 쓰기에 맞춘 것과 읽기에 맞춘 것으로 나뉘는 까닭도 같습니다.')

jfn(b, 'grid_updates', '표의 칸을 고치며 네모의 합 묻기', 'n, commands',
    r'''
`n` × `n` 칸의 표가 있고 처음에는 모두 0 입니다.

- `["add", r, c, x]`: r 줄 c 칸에 x 를 더한다
- `["sum", r1, c1, r2, c2]`: 왼쪽 위 (r1, c1) 부터 오른쪽 아래 (r2, c2) 까지 네모 안의 합을 묻는다 (양 끝 포함)

줄과 칸의 번호는 0 부터입니다. `sum` 의 답을 차례로 담아 반환하세요.
''', r'''
1 ≤ `n` ≤ 500, 1 ≤ `commands` 의 길이 ≤ 10,000
0 ≤ r1 ≤ r2 < n, 0 ≤ c1 ≤ c2 < n, -1,000 ≤ x ≤ 1,000
''',
    [(3, [['add', 0, 0, 5], ['add', 1, 2, 2], ['sum', 0, 0, 1, 1], ['sum', 0, 0, 2, 2], ['add', 1, 1, 4], ['sum', 1, 1, 1, 2]]),
     (1, [['sum', 0, 0, 0, 0]])],
    ['`5`, 5 + 2 = `7`, 그리고 (1, 1) 의 4 와 (1, 2) 의 2 를 더해 `6` 입니다.',
     '아무것도 더하지 않아 `0` 입니다.'],
    '한 줄짜리 펜윅 트리의 반복을 **두 겹**으로 쓰면 됩니다. 줄 번호를 i 로 `i & -i` 씩 옮기고, 그때마다 칸 번호 j 도 똑같이 옮깁니다. 네모의 합은 왼쪽 위에서 시작하는 네모 넷을 더하고 빼서 구합니다.',
    r'''
def solution(n, commands):
    tree = [[0] * (n + 1) for _ in range(n + 1)]

    def add(r, c, x):
        i = r + 1
        while i <= n:
            j = c + 1
            while j <= n:
                tree[i][j] += x
                j += j & -j
            i += i & -i

    def corner(r, c):                       # 0 ~ r - 1 줄, 0 ~ c - 1 칸의 합
        total = 0
        while r > 0:
            j = c
            while j > 0:
                total += tree[r][j]
                j -= j & -j
            r -= r & -r
        return total

    answer = []
    for command in commands:
        if command[0] == 'add':
            add(*command[1:])
        else:
            _, r1, c1, r2, c2 = command
            answer.append(corner(r2 + 1, c2 + 1) - corner(r1, c2 + 1) - corner(r2 + 1, c1) + corner(r1, c1))
    return answer
''', r'''
명령마다 O(log^2 n). n = 500 이면 고치기는 많아야 81칸, 네모의 합은 귀퉁이 넷을 더해 많아야 256칸이다. 그대로 더하면 25만 칸이다
고치는 일이 없으면 2차원 누적합이 더 간단하고 빠르다
''',
    r'''
def mk(r, n, m):
    out = []
    for _ in range(m):
        if r.random() < .5: out.append(['add', r.randrange(n), r.randrange(n), r.randint(-9, 9)])
        else:
            a, b = sorted(r.randrange(n) for _ in 'ab'); c, d = sorted(r.randrange(n) for _ in 'ab'); out.append(['sum', a, c, b, d])
    return (n, out)
def args(r): return [mk(r, n, m) for n, m in ((1, 6), (2, 20), (3, 30), (7, 100), (16, 300), (20, 500))]
''', r'''
def slow(n, cs):
    g = [[0] * n for _ in range(n)]; out = []
    for c in cs:
        if c[0] == 'add': g[c[1]][c[2]] += c[3]
        else:
            s = 0
            for i in range(c[1], c[3] + 1):
                for j in range(c[2], c[4] + 1): s += g[i][j]
            out.append(s)
    return out
''', r'''
def big_args(r):
    n = 500; out = []
    for _ in range(5000):
        out.append(['add', r.randrange(n), r.randrange(n), r.randint(-1000, 1000)])
        out.append(['sum', r.randrange(30), r.randrange(30), n - 1 - r.randrange(30), n - 1 - r.randrange(30)])
    return (n, out)
''')

jfn(b, 'circle_order', '둥글게 앉아 k 번째씩 뽑기', 'n, k',
    r'''
0 번부터 `n - 1` 번까지 둥글게 앉아 있습니다. 0 번부터 세어 **k 번째** 사람을 뽑고, 뽑힌 사람 **바로 다음 사람부터** 다시 세어 k 번째를 뽑습니다. 이미 뽑힌 사람은 세지 않습니다.

모두 뽑힐 때까지의 순서를 번호로 담아 반환하세요.
''', r'''
1 ≤ `n` ≤ 100,000
1 ≤ `k` ≤ 1,000,000,000
''',
    [(7, 3),
     (3, 1)],
    ['0, 1, 2 를 세어 2 를 뽑고, 3, 4, 5 를 세어 5 를 뽑습니다. 이어서 6, 0, 1 을 세어 1 을 뽑습니다. 마지막에 3 이 남습니다.',
     '차례로 한 명씩 뽑습니다.'],
    '사람을 하나씩 세는 대신 **"남은 사람 중 몇 번째인가"** 로 자리를 계산하세요. 지금 자리가 p 번째고 m 명 남았으면 다음은 `(p + k - 1) % m` 번째입니다. "남은 사람 중 p 번째의 번호" 는 앉아 있으면 1, 뽑혔으면 0 인 펜윅 트리에서 큰 칸부터 건너뛰며 찾습니다.',
    r'''
def solution(n, k):
    tree = [0] * (n + 1)
    for i in range(1, n + 1):               # 모두 1 인 펜윅 트리
        tree[i] = i & -i
    top = 1 << (n.bit_length() - 1)

    answer = []
    p = 0                                   # 남은 사람 중 0 부터 센 자리
    for left in range(n, 0, -1):
        p = (p + k - 1) % left
        i, need, step = 0, p, top           # 앞에 앉은 사람이 p 명인 자리를 찾는다
        while step:
            if i + step <= n and tree[i + step] <= need:
                i += step
                need -= tree[i]
            step >>= 1
        answer.append(i)
        j = i + 1
        while j <= n:
            tree[j] -= 1
            j += j & -j
    return answer
''', r'''
O(n log n). 리스트에서 pop 하는 방법도 이 크기에서는 메모리 복사가 빨라 통과하지만 O(n^2) 이다
한 명씩 세는 방법은 k 가 크면 끝나지 않는다. 자리를 나머지로 계산하는 것이 먼저다
''',
    r'''
def args(r): return [(1, 5), (2, 2), (5, 2), (6, 10), (8, 8), (13, 4), (40, 7), (100, 333), (64, 1)]
''', r'''
def slow(n, k):
    alive = [True] * n; out = []; i = -1
    while len(out) < n:
        c = 0
        while c < k:
            i = (i + 1) % n
            if alive[i]: c += 1
        alive[i] = False; out.append(i)
    return out
''', r'''
def big_args(r): return (100000, 123456789)
''')

b.choice('0 번 자리를 고치면 멈추지 않는다',
         '펜윅 트리의 자리를 **0 번부터** 쓰려고 `add(0, x)` 를 불렀더니 프로그램이 멈추지 않습니다. 왜일까요?',
         '`i += i & -i` 에서 i 가 0 이면 얼마가 더해지나요?',
         ['0 & -0 이 0 이라 제자리에 머문다', '배열의 맨 끝으로 돌아가 다시 돈다', '음수가 되어 계속 작아지기만 한다', '0 번 칸이 다른 모든 칸을 맡고 있다'], 0,
         '`i & -i` 는 가장 낮은 켜진 비트인데 0 에는 켜진 비트가 없습니다. 0 은 "아무 칸도 맡지 않는 자리" 라 트리는 1 번부터 씁니다. 묻기가 `while i > 0` 에서 끝나는 것도 0 이 끝을 뜻하기 때문입니다. 오류도 없이 **멈추지 않는** 버그라 제한 시간이 넘었을 때 느린 것으로 착각하기 쉽습니다. 자리를 하나 밀어 부르는 함수를 두는 편이 안전합니다.')

jfn(b, 'range_add_sum', '구간에 더하고 구간의 합 묻기', 'n, commands',
    r'''
요금 칸 `n` 개가 있고 처음에는 모두 0 입니다.

- `["add", l, r, x]`: l ~ r 칸에 모두 x 를 더한다 (양 끝 포함)
- `["sum", l, r]`: l ~ r 칸의 합을 묻는다

번호는 0 부터입니다. `sum` 의 답을 차례로 담아 반환하세요.
''', r'''
1 ≤ `n` ≤ 200,000, 1 ≤ `commands` 의 길이 ≤ 20,000
0 ≤ l ≤ r < n, -1,000 ≤ x ≤ 1,000
''',
    [(5, [['add', 0, 3, 2], ['sum', 2, 4], ['add', 3, 4, 1], ['sum', 0, 4], ['sum', 3, 3]]),
     (2, [['sum', 0, 1]])],
    ['처음은 [2, 2, 2, 2, 0] 이라 `4`, 다음은 [2, 2, 2, 3, 1] 이라 `10`, 3 번 칸은 `3` 입니다.',
     '모두 0 이라 `0` 입니다.'],
    '차이 배열 d 를 생각하세요. l 에 x, r + 1 에 -x 를 적으면 칸 하나의 값은 d 의 앞부분 합입니다. 칸 0 ~ i 의 합은 각 `d[j]` 가 **(i - j + 1) 번** 더해진 것이라 `(i + 1) × Σd[j] - Σ(d[j] × j)` 입니다. 그러니 `d[j]` 와 `d[j] × j` 를 적는 펜윅 트리 두 개면 됩니다.',
    r'''
def solution(n, commands):
    plain = [0] * (n + 2)                   # d[j]
    times = [0] * (n + 2)                   # d[j] x j

    def change(j, x):
        i = j + 1
        while i <= n + 1:
            plain[i] += x
            times[i] += x * j
            i += i & -i

    def first(count):                       # 앞 count 칸의 합
        a = b = 0
        i = count
        while i > 0:
            a += plain[i]
            b += times[i]
            i -= i & -i
        return a * count - b

    answer = []
    for command in commands:
        if command[0] == 'add':
            _, l, r, x = command
            change(l, x)
            change(r + 1, -x)
        else:
            _, l, r = command
            answer.append(first(r + 1) - first(l))
    return answer
''', r'''
명령마다 O(log n). 게으른 전파가 있는 세그먼트 트리와 같은 일을 훨씬 짧은 코드로 한다
더하기에서만 되는 요령이다. 구간의 최댓값을 묻는다면 게으른 전파가 필요하다
''',
    r'''
def mk(r, n, m):
    out = []
    for _ in range(m):
        a, b = sorted(r.randrange(n) for _ in 'ab')
        out.append(['add', a, b, r.randint(-9, 9)] if r.random() < .5 else ['sum', a, b])
    return (n, out)
def args(r): return [mk(r, n, m) for n, m in ((1, 6), (2, 20), (5, 30), (16, 100), (60, 300), (100, 600))]
''', r'''
def slow(n, cs):
    a = [0] * n; out = []
    for c in cs:
        s = 0
        for i in range(c[1], c[2] + 1):
            if c[0] == 'add': a[i] += c[3]
            else: s += a[i]
        if c[0] == 'sum': out.append(s)
    return out
''', r'''
def big_args(r):
    n = 200000; out = []
    for _ in range(10000):
        out.append(['add', r.randrange(n // 3), n - 1 - r.randrange(n // 3), r.randint(-1000, 1000)])
        out.append(['sum', r.randrange(n // 3), n - 1 - r.randrange(n // 3)])
    return (n, out)
''')

jfn(b, 'under_limit', '구간에서 기준 이하인 값의 수', 'values, queries',
    r'''
서버마다의 응답 시간이 `values` 에 있고 바뀌지 않습니다. `queries` 의 `[l, r, x]` 마다 **l ~ r 번 서버 가운데 응답 시간이 x 이하인 서버의 수**를 구해 차례로 담아 반환하세요. 번호는 0 부터이고 양 끝을 포함합니다.
''', r'''
1 ≤ `values` 의 길이 ≤ 100,000, 1 ≤ `queries` 의 길이 ≤ 30,000
0 ≤ 응답 시간, x ≤ 10^9
''',
    [([4, 1, 7, 3], [[0, 2, 4], [1, 3, 1], [2, 2, 6]]),
     ([5], [[0, 0, 5]])],
    ['4, 1, 7 에서 4 이하는 `2` 대, 1, 7, 3 에서 1 이하는 `1` 대, 7 은 6 보다 커서 `0` 대입니다.',
     '딱 5 도 5 이하라 `1` 입니다.'],
    '질문을 온 순서대로 답할 필요는 없습니다. 질문을 **x 가 작은 것부터** 보면서, 값이 x 이하인 서버의 자리에 1 을 켜 나가세요. 한 번 켠 것은 다시 끌 일이 없습니다. 그러면 답은 l ~ r 에 켜진 1 의 수, 곧 펜윅 트리의 구간 합입니다. 답은 원래 순서의 자리에 적습니다.',
    r'''
def solution(values, queries):
    n = len(values)
    tree = [0] * (n + 1)

    def first(i):                           # 앞 i 칸에서 켜진 수
        total = 0
        while i > 0:
            total += tree[i]
            i -= i & -i
        return total

    by_value = sorted(range(n), key=lambda i: values[i])
    answer = [0] * len(queries)
    k = 0
    for q in sorted(range(len(queries)), key=lambda q: queries[q][2]):
        l, r, x = queries[q]
        while k < n and values[by_value[k]] <= x:   # x 이하인 서버를 켠다
            i = by_value[k] + 1
            while i <= n:
                tree[i] += 1
                i += i & -i
            k += 1
        answer[q] = first(r + 1) - first(l)
    return answer
''', r'''
O((n + 질문 수) log n). 질문을 모두 받아 놓고 편한 순서로 답하는 것을 오프라인 처리라 한다
값의 크기는 정렬에만 쓰이므로 10억이어도 트리는 서버 수만큼이면 된다
''',
    r'''
def args(r):
    out = []
    for n, m, h in ((1, 4, 2), (5, 15, 4), (12, 40, 9), (64, 100, 20), (200, 200, 10 ** 9)):
        q = []
        for _ in range(m): i, j = sorted(r.randrange(n) for _ in 'ab'); q.append([i, j, r.randint(0, h)])
        out.append(([r.randint(0, h) for _ in range(n)], q))
    return out
''', r'''
def slow(v, qs):
    out = []
    for l, r, x in qs:
        c = 0
        for i in range(l, r + 1): c += v[i] <= x
        out.append(c)
    return out
''', r'''
def big_args(r): return ([r.randint(0, 10 ** 9) for _ in range(100000)], [[r.randrange(20000), 99999 - r.randrange(20000), r.randint(0, 10 ** 9)] for _ in range(30000)])
''')

b.choice('평균이 아니라 중간값을 보는 까닭',
         '요청 100개 가운데 99개는 10ms, 하나는 10초가 걸렸습니다. 평균은 약 110ms 입니다. 이 수를 보고 "보통 요청은 110ms 쯤 걸린다" 고 말하면 무엇이 문제일까요?',
         '110ms 쯤 걸린 요청이 실제로 몇 개나 있나요?',
         ['그만큼 걸린 요청은 하나도 없다', '실제 평균보다 너무 작게 나온 값이다', '요청이 100개뿐이라 평균을 낼 수 없다', '중간값도 110ms 라 아무 문제가 없다'], 0,
         '하나의 튀는 값이 평균을 끌고 가 **아무도 겪지 않은 수**가 나왔습니다. 중간값은 10ms, 가장 느린 1% 는 10초입니다. 그래서 응답 시간은 중간값(p50)과 p95, p99 를 함께 봅니다. 그런데 평균은 합과 개수만 있으면 되지만 중간값은 **값들을 순서대로** 알아야 해서, 값을 자리로 삼은 펜윅 트리나 힙 두 개 같은 자료구조가 필요합니다.')

if __name__ == '__main__':
    preview(b)
