import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1777: 알고리즘 단원 216(희소 표·최소 공통 조상·제곱근 분할) 첫 실습 3개. 이론 1332 와 실습 1766 사이.
b = SetBuilder(1777, '미리 적어 두고 건너뛰기 첫 실습: 두 배씩 건너뛰기, 최솟값 표, 공통 윗사람',
               '한 칸씩 가는 대신 두 배로 건너뛰는 표를 직접 만듭니다. 한 걸음 표를 두 걸음, 네 걸음 표로 불리고, 길이가 2의 거듭제곱인 구간의 최솟값을 적어 두고, 깊이를 맞춰 두 사람의 가장 가까운 공통 윗사람을 찾습니다.',
               'linux', '알고리즘', 216, 216, '🌱',
               [{"title": "Wikipedia: Range minimum query", "url": "https://en.wikipedia.org/wiki/Range_minimum_query"},
                {"title": "Wikipedia: Lowest common ancestor", "url": "https://en.wikipedia.org/wiki/Lowest_common_ancestor"}], 1777)
b.use_case = '아주 먼 단계나 큰 구간을 묻는 질문에, 미리 적어 둔 표를 몇 번만 읽고 답하는 방법을 쓸 수 있어요.'

jfn(b, 'double_steps', '걸음을 두 배로 불리기', 'next_of, k',
    r'''
당번이 넘어가는 규칙이 `next_of` 에 있습니다. `next_of[i]` 는 i 번 다음 당번입니다. 자기 자신일 수도 있습니다.

번호마다 **2의 k 제곱 번** 넘어간 뒤의 당번을 담은 리스트를 반환하세요.
''', r'''
1 ≤ `next_of` 의 길이 ≤ 1,000
0 ≤ `k` ≤ 60
''',
    [([1, 2, 3, 0], 1),
     ([0, 0], 5)],
    ['2번 넘어갑니다. 0 → 1 → `2`, 1 → 2 → `3`, 2 → 3 → `0`, 3 → 0 → `1` 입니다.',
     '한 번만 넘어가도 모두 0 이고, 0 은 자기 자신이라 32번 뒤에도 `0`, `0` 입니다.'],
    '`jump[i]` 가 "지금 걸음 수만큼 간 곳" 이라면, 거기서 같은 걸음 수만큼 한 번 더 간 곳은 `jump[jump[i]]` 입니다. 이렇게 한 번 고칠 때마다 걸음 수가 두 배가 됩니다. 고치는 도중에 값이 섞이지 않게 새 리스트를 만드세요.',
    r'''
def solution(next_of, k):
    jump = next_of[:]                  # 지금은 한 걸음(2^0) 뒤
    for _ in range(k):
        #< 걸음 수를 두 배로 늘린 새 표로 바꾸기 | pass
        jump = [jump[jump[i]] for i in range(len(jump))]
        #>
    return jump
''', r'''
O(n x k). 2^60 걸음도 60번 고치면 끝난다
걸음 수가 2의 거듭제곱이 아니면, 단계마다의 표를 남겨 두고 켜진 비트의 표만 골라 이어 간다
''',
    r'''
def args(r):
    f = lambda n: [r.randrange(n) for _ in range(n)]
    p = list(range(1000)); r.shuffle(p)
    return [([0], 60), ([1, 0], 0), ([1, 0], 1), (f(7), 3), (f(50), 5), ([(i + 1) % 1000 for i in range(1000)], 60), (p, 45)]
''', r'''
def slow(nx, k):
    out = []
    for s in range(len(nx)):
        seen, path, at = {}, [], s
        while at not in seen: seen[at] = len(path); path.append(at); at = nx[at]
        a, c, t = seen[at], len(path) - seen[at], 2 ** k
        out.append(path[t] if t < a else path[a + (t - a) % c])
    return out
''')

jfn(b, 'sparse_min', '희소 표로 구간 최솟값', 'values, queries',
    r'''
하루 동안의 여유 디스크 용량이 `values` 에 있고 바뀌지 않습니다. 질문 `[from, to]` 마다 from 부터 to 까지(둘 다 포함)의 최솟값을 담은 리스트를 반환하세요.

`table[k][i]` 는 "i 에서 시작하는 길이 2^k 구간의 최솟값" 입니다. 표를 만드는 줄과 묻는 줄을 채우세요.
''', r'''
1 ≤ `values` 의 길이 ≤ 2,000
0 ≤ from ≤ to < `values` 의 길이
''',
    [([5, 2, 6, 1, 7, 3], [[0, 2], [1, 5]]),
     ([4, 4], [[1, 1]])],
    ['- 0~2: 길이 2 구간 둘(0~1 의 2, 1~2 의 2)로 덮어 `2`\n- 1~5: 길이 4 구간 둘(1~4 의 1, 2~5 의 1)로 덮어 `1`',
     '한 칸이라 `4` 입니다.'],
    '길이 2^k 구간은 길이 2^(k-1) 구간 둘을 이어 붙인 것입니다. 뒤쪽 구간은 `i + half` 에서 시작합니다. 물을 때는 앞에서 맞춘 구간(a 에서 시작)과 뒤에서 맞춘 구간(`z - 2 ** k + 1` 에서 시작)이 **겹쳐도** 최솟값은 그대로입니다.',
    r'''
def solution(values, queries):
    n = len(values)
    table = [values[:]]
    half = 1
    while half * 2 <= n:
        low = table[-1]                # 길이 half 구간의 최솟값
        #< 길이 half * 2 구간의 최솟값을 시작 자리마다 구해 table 에 붙이기 | table.append(low[:n - 2 * half + 1])
        table.append([min(low[i], low[i + half]) for i in range(n - 2 * half + 1)])
        #>
        half *= 2

    answer = []
    for a, z in queries:
        k = (z - a + 1).bit_length() - 1    # 2^k 가 구간 길이를 넘지 않는 가장 큰 k
        #< 앞에서 맞춘 구간과 뒤에서 맞춘 구간 중 작은 값을 담기 | pass
        answer.append(min(table[k][a], table[k][z - 2 ** k + 1]))
        #>
    return answer
''', r'''
표를 만드는 데 O(n log n), 질문마다 두 칸만 읽어 O(1)
값이 바뀌면 표를 다시 만들어야 한다. 바뀌는 값에는 세그먼트 트리를 쓴다
''',
    r'''
def args(r):
    out = [([3], [[0, 0]]), ([3, 1, 2], [[0, 1], [0, 2], [1, 2]])]
    for n in (9, 40, 2000):
        out.append(([r.randint(0, 10 ** 6) for _ in range(n)], [sorted((r.randrange(n), r.randrange(n))) for _ in range(300)]))
    return out
''', r'''
def slow(v, q): return [min(v[a:z + 1]) for a, z in q]
''')

jfn(b, 'common_boss', '가장 가까운 공통 윗사람', 'boss, pairs',
    r'''
`boss[i]` 는 직원 i 의 바로 윗사람입니다. 대표는 0 번이고 `boss[0]` 은 `-1` 입니다. 윗사람의 번호는 늘 자기보다 작습니다.

`pairs` 의 두 직원마다 **가장 가까운 공통 윗사람**을 담은 리스트를 반환하세요. 한쪽이 다른 쪽의 윗사람이면 그 사람이 답이고, 둘이 같으면 자기 자신입니다.
''', r'''
1 ≤ 직원 수 ≤ 1,000
1 ≤ `pairs` 의 길이 ≤ 1,000
''',
    [([-1, 0, 0, 1, 1, 3], [[5, 4], [5, 2], [3, 5]]),
     ([-1], [[0, 0]])],
    ['- 5 의 윗사람은 3, 1, 0 이고 4 의 윗사람은 1, 0 이라 `1`\n- 5 와 2 는 대표 `0` 에서 만납니다.\n- 3 은 5 의 윗사람이라 `3`',
     '같은 사람이라 `0` 입니다.'],
    '먼저 더 깊은 쪽만 위로 올려 **깊이를 맞춥니다**. 깊이가 같아지면 둘이 만날 때까지 함께 한 칸씩 올라갑니다. 올라가는 것은 `a = boss[a]` 입니다.',
    r'''
def solution(boss, pairs):
    depth = [0] * len(boss)
    for i in range(1, len(boss)):      # 윗사람 번호가 더 작으니 앞에서부터 채워진다
        depth[i] = depth[boss[i]] + 1

    answer = []
    for a, z in pairs:
        #< 깊이가 같아질 때까지 더 깊은 쪽을 올리기
        while depth[a] > depth[z]:
            a = boss[a]
        while depth[z] > depth[a]:
            z = boss[z]
        #>
        #< 둘이 같아질 때까지 함께 올리기
        while a != z:
            a, z = boss[a], boss[z]
        #>
        answer.append(a)
    return answer
''', r'''
질문마다 트리의 높이만큼 걸린다. 한 줄로 긴 트리에서는 느려서, 위 문제들의 두 배 건너뛰기 표를 함께 쓴다
''',
    r'''
def args(r):
    out = [([-1, 0, 1], [[2, 0], [0, 2], [1, 1]])]
    for n, w in ((6, 9), (30, 4), (1000, 1000), (1000, 5)):
        out.append(([-1] + [r.randrange(max(0, i - w), i) for i in range(1, n)], [[r.randrange(n), r.randrange(n)] for _ in range(300)]))
    return out
''', r'''
def slow(boss, pairs):
    def up(x):
        p = []
        while x != -1: p.append(x); x = boss[x]
        return p
    out = []
    for a, b in pairs:
        s = set(up(b)); out.append(next(x for x in up(a) if x in s))
    return out
''')

b.choice('100명이 10억 번 넘기면',
         '당번을 넘기는 규칙이 `next_of` 로 정해져 있고 사람은 **100명**입니다. 10억 번 넘긴 뒤의 당번을 구하려고 한 번씩 따라가 보고 있습니다. 많아야 몇 번 넘기면 **이미 나왔던 사람**이 다시 나올까요?',
         '서로 다른 사람이 끝없이 나올 수 있을까요?',
         ['100번', '10억 번', '1만 번', '30번'], 0,
         '사람이 100명뿐이니 처음 사람까지 101명을 세우면 반드시 누군가 두 번 나옵니다. 한 번 겹치면 다음 사람도 정해져 있어 그 뒤는 **똑같은 순환의 되풀이**입니다. 그래서 순환의 길이로 나눈 나머지만 따라가도 답이 나옵니다. 두 배씩 건너뛰는 표는 30장(2의 30제곱이 약 10억)이 필요합니다. 질문이 많거나 순환이 길면 표가, 사람이 적으면 순환을 찾는 쪽이 편합니다.')

if __name__ == '__main__':
    preview(b)
