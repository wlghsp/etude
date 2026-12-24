import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1776: 알고리즘 단원 215(세그먼트 트리) 첫 실습 3개. 이론 1331 과 실습 1765 사이.
b = SetBuilder(1776, '세그먼트 트리 첫 실습: 아래에서부터 쌓기, 값 하나 고치기, 구간 최솟값 묻기',
               '배열 하나로 만드는 세그먼트 트리를 세 조각으로 나눠 채웁니다. 아래에서부터 쌓아 올리고, 값 하나를 고친 뒤 위로 올라가며 다시 적고, 양 끝에서 좁혀 올라가며 구간의 최솟값을 구합니다.',
               'linux', '알고리즘', 215, 215, '🌱',
               [{"title": "Wikipedia: Segment tree", "url": "https://en.wikipedia.org/wiki/Segment_tree"}], 1776)
b.use_case = '값이 바뀌는 중에 "이 구간에서 가장 작은 값" 을 바로 답하는 자료구조를 직접 만들 수 있어요.'

jfn(b, 'seg_build', '아래에서부터 쌓기', 'values',
    r'''
값 n 개로 **최댓값** 세그먼트 트리를 배열 하나에 만듭니다. 칸은 `2n` 개입니다.

- 칸 `n` ~ `2n - 1`: `values` 를 그대로
- 칸 `i` (1 이상 n 미만): 두 자식 `2i` 와 `2i + 1` 중 큰 값
- 칸 `0`: 쓰지 않으므로 `0`

완성한 배열을 반환하세요.
''', r'''
1 ≤ n ≤ 1,024 (n 은 2 의 거듭제곱)
0 ≤ 값 ≤ 10,000
''',
    [([3, 8, 5, 1],),
     ([7],)],
    ['칸 4~7 은 `3`, `8`, `5`, `1` 입니다. 칸 3 은 5 와 1 중 `5`, 칸 2 는 3 과 8 중 `8`, 칸 1 은 8 과 5 중 `8` 입니다.',
     '값이 하나라 칸 1 이 곧 `7` 이고, 칸 0 은 `0` 입니다.'],
    '부모는 두 자식이 정해진 뒤에야 구할 수 있습니다. 자식 번호가 부모보다 늘 크니, `n - 1` 부터 `1` 까지 **거꾸로** 돌면 됩니다.',
    r'''
def solution(values):
    n = len(values)
    tree = [0] * n + values            # 뒤쪽 n 칸이 잎
    #< 칸 n - 1 부터 1 까지 두 자식 중 큰 값을 적기
    for i in range(n - 1, 0, -1):
        tree[i] = max(tree[2 * i], tree[2 * i + 1])
    #>
    return tree
''', r'''
칸마다 한 번이니 O(n). 칸 1 이 전체의 최댓값이다
''',
    r'''
def args(r): return [([1, 2],), ([2, 1],)] + [([r.randint(0, 10000) for _ in range(n)],) for n in (8, 64, 1024)]
''', r'''
def slow(v):
    n = len(v); rows = [v]
    while len(rows[-1]) > 1: rows.append([max(rows[-1][i:i + 2]) for i in range(0, len(rows[-1]), 2)])
    return [0] + [x for row in rows[::-1] for x in row]
''')

jfn(b, 'seg_update', '값 하나를 고치고 위로 올라가기', 'values, updates',
    r'''
서버마다의 부하가 `values` 에 있습니다. `updates` 의 `[i, x]` 는 서버 i 의 부하가 **x 로 바뀌었다**는 뜻입니다.

바뀔 때마다 **전체에서 가장 큰 부하**를 담은 리스트를 반환하세요.
''', r'''
1 ≤ `values` 의 길이 ≤ 1,000
0 ≤ `updates` 의 길이 ≤ 2,000
0 ≤ 부하 ≤ 10,000
''',
    [([3, 8, 5, 1], [[1, 2], [3, 9]]),
     ([4], [[0, 1]])],
    ['- 서버 1 이 8 에서 2 로: 남은 값은 3, 2, 5, 1 이라 `5`\n- 서버 3 이 9 로: `9`',
     '서버가 하나라 바뀐 값 `1` 이 가장 큽니다.'],
    '잎의 칸 번호는 `i + n` 입니다. 잎을 고친 뒤 `at //= 2` 로 부모로 올라가며 두 자식 중 큰 값을 다시 적습니다. 칸 1 까지 고치면 끝입니다. 줄어드는 때도 있으니 새 값만 견주지 말고 **두 자식을 다시 비교**하세요.',
    r'''
def solution(values, updates):
    n = len(values)
    tree = [0] * n + values
    for i in range(n - 1, 0, -1):
        tree[i] = max(tree[2 * i], tree[2 * i + 1])

    answer = []
    for i, x in updates:
        at = i + n
        tree[at] = x
        #< 부모로 올라가며 칸 1 까지 다시 적기
        while at > 1:
            at //= 2
            tree[at] = max(tree[2 * at], tree[2 * at + 1])
        #>
        answer.append(tree[1])
    return answer
''', r'''
바뀔 때마다 O(log n). 1,000대면 열 칸쯤만 고친다. 매번 max(values) 를 부르면 1,000칸을 다 본다
n 이 2 의 거듭제곱이 아니어도 칸 1 은 전체의 최댓값이다
''',
    r'''
def args(r):
    out = [([1, 2, 3], []), ([5, 5], [[0, 1], [1, 1]])]
    for n, m in ((3, 8), (7, 30), (1000, 1000)):
        out.append(([r.randint(0, 10000) for _ in range(n)], [[r.randrange(n), r.randint(0, 10000 if r.random() < .5 else 9)] for _ in range(m)]))
    v = [0] * 100; v[40] = 9000
    out.append((v, [[40, 1], [41, 5], [41, 0], [40, 0]]))
    return out
''', r'''
def slow(v, u):
    out = []
    for i, x in u: v[i] = x; out.append(max(v))
    return out
''')

jfn(b, 'seg_range_min', '구간의 최솟값 묻기', 'values, queries',
    r'''
시각마다의 남은 메모리가 `values` 에 있습니다. 질문 `[from, to]` 마다 from 부터 to 까지(둘 다 포함)의 **최솟값**을 담은 리스트를 반환하세요.

최솟값 세그먼트 트리는 만들어 두었습니다. 묻는 부분을 채우세요.
''', r'''
1 ≤ `values` 의 길이 ≤ 1,000
0 ≤ from ≤ to < `values` 의 길이
''',
    [([5, 2, 6, 1, 7, 3], [[0, 2], [4, 5], [2, 4]]),
     ([9], [[0, 0]])],
    ['- 0~2: 5, 2, 6 중 `2`\n- 4~5: 7, 3 중 `3`\n- 2~4: 6, 1, 7 중 `1`',
     '값이 하나라 `9` 입니다.'],
    '`lo` 는 구간의 첫 칸, `hi` 는 끝 **다음** 칸입니다. `lo` 가 홀수면 오른쪽 자식이라 부모가 구간 밖까지 덮으니, 그 칸만 쓰고 `lo += 1` 합니다. `hi` 가 홀수면 먼저 `hi -= 1` 하고 그 칸을 씁니다. 그 뒤 둘 다 2로 나눠 위층으로 올라갑니다.',
    r'''
def solution(values, queries):
    n = len(values)
    tree = [0] * n + values
    for i in range(n - 1, 0, -1):
        tree[i] = min(tree[2 * i], tree[2 * i + 1])

    answer = []
    for a, z in queries:
        lo, hi = a + n, z + n + 1      # hi 는 구간 끝의 다음 칸
        best = inf
        while lo < hi:
            #< lo 나 hi 가 홀수면 그 칸을 best 에 넣고 안쪽으로 옮기기
            if lo % 2 == 1:
                best = min(best, tree[lo])
                lo += 1
            if hi % 2 == 1:
                hi -= 1
                best = min(best, tree[hi])
            #>
            lo //= 2
            hi //= 2
        answer.append(best)
    return answer
''', r'''
층마다 많아야 두 칸을 보므로 질문 하나에 O(log n)
min 을 max 나 더하기로 바꾸면 최댓값과 합 트리가 된다
''',
    r'''
def args(r):
    out = [([1, 2, 3], [[0, 2], [1, 2], [2, 2]])]
    for n in (5, 13, 64, 1000):
        out.append(([r.randint(0, 10000) for _ in range(n)], [sorted((r.randrange(n), r.randrange(n))) for _ in range(min(500, n * 3))]))
    return out
''', r'''
def slow(v, q): return [min(v[a:z + 1]) for a, z in q]
''')

b.choice('자료가 두 배로 늘어나면',
         '값 100만 개짜리 세그먼트 트리가 있습니다. 값이 **200만 개로 두 배**가 되면, 값 하나를 고칠 때 다시 적는 칸은 몇 개나 늘어날까요?',
         '고칠 때는 잎에서 맨 위까지 한 층에 한 칸씩 올라갑니다. 두 배가 되면 층이 몇 개 늘까요?',
         ['1칸쯤', '두 배', '100만 칸', '20칸쯤'], 0,
         '층마다 칸 수가 반으로 줄어드니, 값이 두 배면 층이 **하나** 늘 뿐입니다. 20칸쯤 고치던 것이 21칸쯤이 됩니다. log n 이 붙은 방법의 힘은 "빠르다" 보다 "**커져도 거의 느려지지 않는다**" 에 있습니다. 10억 개가 되어도 30칸쯤입니다. 대신 메모리는 값의 수에 비례해 두 배가 됩니다.')

if __name__ == '__main__':
    preview(b)
