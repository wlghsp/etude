import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1775: 알고리즘 단원 214(펜윅 트리) 첫 실습 3개. 이론 1330 과 실습 1764 사이.
b = SetBuilder(1775, '펜윅 트리 첫 실습: 들르는 칸 적기, 더하고 묻기, 앞에 온 작은 값 세기',
               '펜윅 트리는 코드가 열 줄도 안 되지만 처음 보면 왜 되는지 헷갈립니다. 먼저 어떤 칸을 들르는지 손으로 적어 보고, 더하기와 합 구하기를 채우고, 값의 순위를 세는 데 써 봅니다.',
               'linux', '알고리즘', 214, 214, '🌱',
               [{"title": "Wikipedia: Fenwick tree", "url": "https://en.wikipedia.org/wiki/Fenwick_tree"}], 1775)
b.use_case = '값이 계속 바뀌는 중에도 "지금까지 합" 이나 "나보다 작은 값의 수" 를 바로 답하는 코드를 쓸 수 있어요.'

jfn(b, 'fenwick_cells', '어떤 칸을 들르나', 'n, i',
    r'''
칸이 `1` ~ `n` 인 펜윅 트리가 있습니다. `i & -i` 는 i 의 가장 낮은 1 비트입니다. 예를 들어 6 은 이진수로 110 이라 `6 & -6` 은 2 입니다.

다음 두 리스트를 `[합 칸, 더하기 칸]` 으로 반환하세요.

- **합 칸**: 앞에서 i 번째까지의 합을 구할 때 읽는 칸. i 에서 시작해 가장 낮은 1 비트를 **빼며** 0 이 되기 전까지
- **더하기 칸**: i 번째 값에 더할 때 고치는 칸. i 에서 시작해 가장 낮은 1 비트를 **더하며** n 을 넘기 전까지
''', r'''
1 ≤ `i` ≤ `n` ≤ 1,000,000
''',
    [(10, 6),
     (8, 8)],
    ['- 합: `6` 에서 2 를 빼 `4`, 4 를 빼면 0 이라 끝입니다.\n- 더하기: `6` 에 2 를 더해 `8`, 8 을 더하면 16 이라 n 을 넘습니다.',
     '8 은 비트가 하나뿐이라 합도 더하기도 `8` 한 칸입니다.'],
    '두 반복은 모양이 같습니다. 하나는 `at -= at & -at` 을 하며 `at > 0` 인 동안, 다른 하나는 `at += at & -at` 을 하며 `at <= n` 인 동안 돕니다.',
    r'''
def solution(n, i):
    read, write = [], []
    at = i
    #< at 이 0 보다 큰 동안 read 에 담고 가장 낮은 1 비트를 빼기
    while at > 0:
        read.append(at)
        at -= at & -at
    #>
    at = i
    #< at 이 n 이하인 동안 write 에 담고 가장 낮은 1 비트를 더하기
    while at <= n:
        write.append(at)
        at += at & -at
    #>
    return [read, write]
''', r'''
두 쪽 모두 많아야 log n + 1 칸이다. n 이 100만이어도 20칸 남짓이다
칸 j 는 j 에서 끝나고 길이가 j & -j 인 구간의 합을 맡는다
''',
    r'''
def args(r): return [(1, 1), (7, 7), (16, 1), (16, 12), (1000000, 999999), (1000000, 524288), (100, 37)]
''', r'''
def slow(n, i):
    def low(x):
        k = 1
        while x % (k * 2) == 0: k *= 2
        return k
    read = []
    s = bin(i)[2:]
    while '1' in s:
        read.append(int(s, 2)); p = s.rindex('1'); s = s[:p] + '0' + s[p + 1:]
    return [read, [j for j in range(i, n + 1) if j - low(j) < i <= j]]
''')

jfn(b, 'fenwick_first', '더하면서 합 묻기', 'n, commands',
    r'''
지점 `1` ~ `n` 의 판매 수가 처음에는 모두 0 입니다. 명령이 차례로 들어옵니다.

- `["add", i, x]`: 지점 i 의 판매 수에 x 를 더한다
- `["sum", i]`: 지점 1 부터 i 까지의 합을 묻는다

`sum` 명령의 답을 차례로 담은 리스트를 반환하세요.
''', r'''
1 ≤ `n` ≤ 1,000
1 ≤ `commands` 의 길이 ≤ 2,000
0 ≤ `i` ≤ `n` (`add` 에서는 1 이상), -100 ≤ `x` ≤ 100
''',
    [(5, [['add', 2, 10], ['add', 5, 3], ['sum', 4], ['sum', 5], ['add', 2, -4], ['sum', 2]]),
     (3, [['sum', 3], ['sum', 0]])],
    ['- 1~4: 지점 2 의 `10`\n- 1~5: 10 + 3 = `13`\n- 4 를 뺀 뒤 1~2: 10 − 4 = `6`',
     '아직 판 것이 없어 `0`, 지점이 하나도 없는 구간도 `0` 입니다.'],
    '앞 문제에서 적은 두 길을 그대로 씁니다. `add` 는 가장 낮은 1 비트를 더해 가며 들르는 칸마다 x 를 더하고, `total` 은 빼 가며 들르는 칸을 모두 더합니다.',
    r'''
def solution(n, commands):
    tree = [0] * (n + 1)               # tree[j]: j 에서 끝나고 길이가 j & -j 인 구간의 합

    def add(i, x):
        #< i 를 품은 칸을 따라 올라가며 x 를 더하기 | pass
        while i <= n:
            tree[i] += x
            i += i & -i
        #>

    def total(i):
        s = 0
        #< 구간을 이어 붙이며 1 부터 i 까지의 합을 s 에 모으기
        while i > 0:
            s += tree[i]
            i -= i & -i
        #>
        return s

    answer = []
    for c in commands:
        if c[0] == 'add':
            add(c[1], c[2])
        else:
            answer.append(total(c[1]))
    return answer
''', r'''
두 명령 모두 O(log n). a 부터 b 까지의 합은 total(b) - total(a - 1) 이다
''',
    r'''
def args(r):
    out = [(1, [['add', 1, 5], ['sum', 1]])]
    for n, m in ((4, 10), (17, 60), (1000, 2000)):
        out.append((n, [['add', r.randint(1, n), r.randint(-100, 100)] if r.random() < .6 else ['sum', r.randint(0, n)] for _ in range(m)] + [['sum', n]]))
    return out
''', r'''
def slow(n, cs):
    v, out = [0] * (n + 1), []
    for c in cs:
        if c[0] == 'add': v[c[1]] += c[2]
        else: out.append(sum(v[:c[1] + 1]))
    return out
''')

jfn(b, 'smaller_before', '나보다 먼저 온 작은 값 세기', 'scores',
    r'''
응답 시간이 도착한 순서대로 `scores` 에 있습니다. 값마다 **자기보다 앞에 온 것 중 더 작은 값의 개수**를 세어 리스트로 반환하세요. 같은 값은 세지 않습니다.
''', r'''
1 ≤ `scores` 의 길이 ≤ 50,000
1 ≤ 값 ≤ 100,000
''',
    [([30, 10, 20, 40, 20],),
     ([5, 5],)],
    ['- 30: 앞에 아무것도 없어 `0`\n- 10: `0`\n- 20: 10 하나라 `1`\n- 40: 30, 10, 20 으로 `3`\n- 마지막 20: 10 하나라 `1` (같은 20 은 빼고)',
     '같은 값은 세지 않아 둘 다 `0` 입니다.'],
    '펜윅 트리의 칸 번호를 **값**으로 씁니다. 값 x 가 오면 x 칸에 1 을 더해 두니, `total(x - 1)` 이 "지금까지 온 것 중 x 보다 작은 것의 수" 입니다. 묻기를 먼저 하고 넣기를 나중에 하세요.',
    r'''
def solution(scores):
    top = max(scores)
    tree = [0] * (top + 1)

    def add(i):                        # 값 i 가 하나 왔다
        while i <= top:
            tree[i] += 1
            i += i & -i

    def total(i):                      # 지금까지 온 i 이하 값의 수
        s = 0
        while i > 0:
            s += tree[i]
            i -= i & -i
        return s

    answer = []
    for x in scores:
        #< x 보다 작은 값의 수를 담고, x 가 왔다고 적기 | pass
        answer.append(total(x - 1))
        add(x)
        #>
    return answer
''', r'''
O(n log 최댓값). 앞을 모두 훑으면 O(n^2)
값이 10억까지라면 정렬해서 1, 2, 3 … 으로 번호를 바꾼 뒤(좌표 압축) 쓴다
''',
    r'''
def args(r):
    return [([7],), ([1, 2, 3, 4],), ([4, 3, 2, 1],)] + [([r.randint(1, h) for _ in range(n)],) for n, h in ((8, 5), (60, 30), (1500, 100000))]
''', r'''
def slow(a): return [sum(1 for y in a[:i] if y < x) for i, x in enumerate(a)]
''', r'''
def big_args(r): return ([r.randint(1, 100000) for _ in range(50000)],)
''')

b.choice('하나 덜 더하는데 더 오래 걸린다',
         '칸이 1,048,576개(2의 20제곱)인 펜윅 트리에서 합을 두 번 묻습니다. 앞에서 **1,048,576개**의 합과 앞에서 **1,048,575개**의 합입니다. 각각 칸을 몇 개 읽을까요?',
         '합을 구할 때는 가장 낮은 1 비트를 하나씩 지웁니다. 두 수를 이진수로 쓰면 1 이 몇 개인가요?',
         ['1칸과 20칸', '20칸과 20칸', '20칸과 1칸', '1칸과 1칸'], 0,
         '1,048,576 은 이진수로 1 하나 뒤에 0 이 20개라 칸 하나로 끝납니다. 1,048,575 는 1 이 20개라 스무 칸을 읽습니다. 읽는 칸 수는 개수의 크기가 아니라 **이진수로 썼을 때 켜진 비트의 수**입니다. 그래도 가장 나쁜 경우가 20칸이니 100만 번 더하는 것과는 견줄 수 없습니다.')

if __name__ == '__main__':
    preview(b)
