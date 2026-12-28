import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1903: 알고리즘 단원 242(복잡도 판단 2) 2 — 메모리와 재귀. 칸 수에 바이트를 곱해 끝까지 계산하고, 같은 질문을 되풀이하는 재귀와 너무 깊은 재귀를 고친다.
# 겹침: 1339(재귀 첫 실습), 1174(반복으로 바꾼 의존 깊이)와 달리 이미 있는 재귀 코드를 고친다. 상태의 수 세기는 다른 세트에 없다.
b = SetBuilder(1903, '메모리와 재귀도 계산하기: 몇 MB 인가, 몇 겹인가, 기억할 상태는 몇 가지인가',
               '시간만 맞으면 끝이 아닙니다. 칸 수에 바이트를 곱해 메모리를 계산하고, 재귀가 부르는 횟수와 쌓이는 깊이를 구분합니다. 같은 질문을 되풀이해 느린 재귀와 너무 깊어서 멈추는 재귀를 고치고, 답을 적어 둘 때 몇 칸이 필요한지 셉니다.',
               'linux', '알고리즘', 242, 243, '🧠',
               [{"title": "Python 문서: functools.lru_cache", "url": "https://docs.python.org/3/library/functools.html#functools.lru_cache"},
                {"title": "Python 문서: sys.setrecursionlimit", "url": "https://docs.python.org/3/library/sys.html#sys.setrecursionlimit"}], 1903)
b.use_case = '표를 만들기 전에 메모리에 들어가는 크기인지 계산하고, 멈추거나 느려진 재귀 함수의 원인을 가려 고칠 수 있어요.'

b.choice('1억 칸짜리 목록',
         '파이썬의 `table = [0] * 100_000_000` 은 메모리를 얼마나 쓸까요? 64비트 파이썬의 목록은 칸마다 값의 위치를 가리키는 **8바이트**를 씁니다.',
         '8 × 1억을 먼저 구하고, 100만으로 나눠 MB 로 바꾸세요.',
         ['800MB', '100MB', '80MB', '8GB'], 0,
         '8바이트 × 100,000,000 = 800,000,000바이트 = **800MB** 입니다. 1만 × 1만짜리 표가 바로 1억 칸입니다. 메모리 한도가 256MB 나 512MB 인 시험이라면 만들기도 전에 멈춥니다. '
         '켜짐과 꺼짐만 적으면 되면 `bytearray(n)` 으로 칸마다 1바이트, 100MB 로 줄입니다. 바로 앞줄만 필요한 표라면 두 줄만 들고 있으면 2만 칸, 160KB 입니다. **칸 수 × 8바이트**는 표를 만들기 전에 늘 해 볼 계산입니다.')

jfn(b, 'cheapest_climb', '같은 질문을 되풀이하는 재귀 고치기', 'fees, jump',
    r'''
0 번 거점에서 마지막 거점까지 갑니다. 한 번에 1칸부터 `jump` 칸까지 앞으로 건너뛸 수 있고, 거점 `i` 를 밟으면 통행료 `fees[i]` 를 냅니다. 처음과 마지막 거점의 통행료도 냅니다. **가장 적은 통행료의 합**을 반환하는 함수입니다.

편집기의 코드는 답은 맞지만 느립니다. `jump` 가 3이면 거점이 40개만 되어도 끝나지 않습니다. 같은 답을 내면서 빨리 끝나게 고치세요.
''', r'''
1 ≤ `fees` 의 길이 ≤ 200, 0 ≤ 통행료 ≤ 1,000
1 ≤ `jump` ≤ 10
''',
    [([1, 9, 2, 8, 1], 2), ([4, 5, 6], 1)],
    ['0 → 2 → 4 로 가면 1 + 2 + 1 = `4` 입니다.', '한 칸씩만 갈 수 있어 모두 밟습니다. 4 + 5 + 6 = `15` 입니다.'],
    '`go(3)` 은 `go(4)` 와 `go(5)` 를 부르고, `go(4)` 도 `go(5)` 를 부릅니다. 같은 질문이 되풀이됩니다. **서로 다른 질문은 모두 몇 가지**인가요? 한 번 구한 답을 적어 두거나, 뒤에서부터 차례로 구하면 됩니다.',
    r'''
def solution(fees, jump):
    n = len(fees)

    @lru_cache(None)                    # i 마다 한 번만 계산하고 답을 적어 둔다
    def go(i):                          # i 번 거점을 밟은 뒤 끝까지의 가장 적은 합
        if i == n - 1:
            return fees[i]
        return fees[i] + min(go(j) for j in range(i + 1, min(n, i + jump + 1)))

    return go(0)
''', r'''
서로 다른 질문은 거점 수 n 가지, 질문마다 jump 번 보므로 O(n x jump). 고치기 전에는 길의 가짓수만큼 불러 지수로 늘어난다
걸리는 시간 = (서로 다른 질문의 수) x (질문 하나에 하는 일). 재귀에 기억을 더할 때는 이 두 수를 곱해 본다
적어 둬도 깊이는 n 겹 그대로다. n 이 수백을 넘으면 파이썬의 재귀 한도에 걸리니, 뒤에서부터 표를 채우는 반복문이 안전하다
''',
    r'''
def args(r):
    out = [([3], 1), ([3], 10), ([1, 2], 5), ([0, 0, 0], 1)]
    for _ in range(16):
        out.append(([r.randint(0, 20) for _ in range(r.randint(2, 14))], r.randint(1, 4)))
    return out
''', r'''
def slow(fees, jump):
    def go(i):
        if i == len(fees) - 1: return fees[i]
        return fees[i] + min(go(j) for j in range(i + 1, min(len(fees), i + jump + 1)))
    return go(0)
''', r'''
def big_args(r): return ([r.randint(1, 1000) for _ in range(200)], 10)
''', start=r'''
def solution(fees, jump):
    n = len(fees)

    def go(i):                          # i 번 거점을 밟은 뒤 끝까지의 가장 적은 합
        if i == n - 1:
            return fees[i]
        return fees[i] + min(go(j) for j in range(i + 1, min(n, i + jump + 1)))

    return go(0)
''')

b.choice('부르는 횟수와 쌓이는 깊이',
         '피보나치 수를 그대로 재귀로 쓴 `f(n) = f(n-1) + f(n-2)` 로 `f(40)` 을 구하면 함수가 **3억 번 넘게** 불립니다. 그런데 메모리는 거의 쓰지 않습니다. 왜일까요?',
         '`f(n-1)` 이 답을 돌려준 다음에야 `f(n-2)` 를 부릅니다. 어느 순간에 아직 끝나지 않은 함수는 몇 개인가요?',
         ['한순간에 열려 있는 호출은 많아야 40개쯤이다', '같은 값을 다시 부르면 앞에서 구한 답을 다시 쓴다', '함수를 부르는 일은 메모리를 쓰지 않는다', '파이썬이 1,000번마다 메모리를 비운다'], 0,
         '한쪽 갈래를 **끝까지 다녀온 뒤** 다음 갈래로 가므로, 동시에 쌓인 호출은 뿌리에서 지금 자리까지의 길이인 약 40겹입니다. 시간은 **부른 횟수**가, 스택 메모리는 **가장 깊은 곳**이 정합니다. '
         '거꾸로 한 줄로 10만 번 이어 부르는 재귀는 횟수는 적지만 깊이가 10만이라 파이썬의 기본 한도(1,000겹)에 걸립니다. 느린 재귀와 깊은 재귀는 다른 병이고 고치는 법도 다릅니다.')

jfn(b, 'chain_total', '너무 깊어서 멈추는 재귀 고치기', 'parent, sizes',
    r'''
폴더 0 번이 맨 위이고, `parent[i]` 는 폴더 i 가 들어 있는 폴더의 번호입니다(`parent[0]` 은 `-1`). `parent[i]` 는 언제나 `i` 보다 작습니다. `sizes[i]` 는 폴더 i 에 **바로** 든 파일의 크기입니다.

폴더마다 **그 안의 모든 폴더까지 합친 크기**를 번호순으로 반환하는 함수입니다. 편집기의 코드는 작은 입력에서는 맞지만, 폴더가 한 줄로 깊게 이어지면 `RecursionError` 로 멈춥니다. 깊어도 되게 고치세요.
''', r'''
1 ≤ 폴더 수 ≤ 200,000
0 ≤ 크기 ≤ 1,000,000
''',
    [([-1, 0, 0, 1], [5, 1, 2, 4]), ([-1], [7])],
    ['폴더 3 은 4, 폴더 2 는 2, 폴더 1 은 1 + 4 = 5, 폴더 0 은 5 + 5 + 2 = 12 라 `[12, 5, 2, 4]` 입니다.', '폴더가 하나라 `[7]` 입니다.'],
    '재귀는 "아래를 먼저 끝내고 위에 더한다" 는 순서를 만들어 줄 뿐입니다. 안에 든 폴더의 번호는 **늘 더 큽니다**. 그러면 어떤 순서로 보면 아래가 먼저 끝나 있을까요?',
    r'''
def solution(parent, sizes):
    total = sizes[:]
    for i in range(len(parent) - 1, 0, -1):     # 큰 번호부터 보면 i 의 아래는 이미 다 더해졌다
        total[parent[i]] += total[i]
    return total
''', r'''
폴더마다 한 번 더하므로 O(n), 깊이와 상관없다
sys.setrecursionlimit 를 크게 올리는 것은 임시방편이다. 겹마다 메모리를 쓰고, 너무 깊으면 파이썬이 통째로 죽을 수 있다
번호에 이런 순서가 없으면 스택으로 한 번 훑어 순서를 적은 뒤, 그 순서를 거꾸로 보며 더한다
''',
    r'''
def args(r):
    out = [([-1, 0], [0, 0]), ([-1, 0, 1, 2], [1, 1, 1, 1]), ([-1, 0, 0, 0], [1, 2, 3, 4])]
    n = 1500
    out.append(([-1] + list(range(n - 1)), [r.randint(0, 9) for _ in range(n)]))
    for _ in range(16):
        n = r.randint(2, 30)
        out.append(([-1] + [r.randint(max(0, i - 4), i - 1) for i in range(1, n)], [r.randint(0, 50) for _ in range(n)]))
    return out
''', r'''
def slow(parent, sizes):
    n = len(parent); out = [0] * n
    for i in range(n):
        j = i
        while j != -1:
            out[j] += sizes[i]; j = parent[j]
    return out
''', r'''
def big_args(r):
    n = 200000
    return ([-1] + list(range(n - 1)), [r.randint(0, 10 ** 6) for _ in range(n)])
''', start=r'''
def solution(parent, sizes):
    n = len(parent)
    children = [[] for _ in range(n)]
    for i in range(1, n):
        children[parent[i]].append(i)
    total = [0] * n

    def add_up(i):
        total[i] = sizes[i]
        for c in children[i]:
            add_up(c)
            total[i] += total[c]

    add_up(0)
    return total
''', buggy=True)

b.choice('기억하면 얼마나 빨라질까',
         '물건 100개를 하나씩 "담는다 / 안 담는다" 로 고르는 재귀 `best(i, left)` 가 있습니다. `i` 는 몇 번째 물건인지, `left` 는 남은 자리(0 ~ 5,000의 정수)입니다. 답을 적어 두면 **많아야 몇 가지** 질문만 풀면 될까요?',
         'i 는 0 부터 100 까지, left 는 0 부터 5,000 까지입니다.',
         ['약 50만 가지', '약 5,100 가지', '약 2,500만 가지', '2^100 가지'], 0,
         '101 × 5,001 = 505,101, 약 **50만 가지**입니다. 질문마다 두 갈래만 보니 100만 번쯤이면 끝납니다. 고르는 방법은 2^100 가지지만 **남은 일에 영향을 주는 것은 (i, left) 뿐**이라 같은 질문이 엄청나게 되풀이됩니다. '
         'left 가 10^12 까지의 큰 수라면 가짓수가 너무 많아 이 방법이 맞지 않습니다. 적어 두기 전에 **인자가 가질 수 있는 값의 수를 곱해** 보세요.')

jfn(b, 'memo_entries', '적어 둘 답은 모두 몇 칸인가', 'sizes, space',
    r'''
아래 함수를 `best(0, space)` 로 부르면 답을 `memo` 에 적어 가며 계산합니다. 끝난 뒤 **`memo` 에 몇 칸이 들어 있는지** 반환하세요.

```python
memo = {}
def best(i, left):
    if (i, left) in memo:
        return memo[i, left]
    if i == len(sizes):
        result = 0
    else:
        result = best(i + 1, left)
        if sizes[i] <= left:
            result = max(result, sizes[i] + best(i + 1, left - sizes[i]))
    memo[i, left] = result
    return result
```
''', r'''
0 ≤ `sizes` 의 길이 ≤ 200, 1 ≤ 크기 ≤ 5,000
0 ≤ `space` ≤ 5,000
''',
    [([2, 3], 4), ([1, 1, 1], 5)],
    ['i 마다 나올 수 있는 left 를 적습니다.\n\n- i = 0: 4\n- i = 1: 4, 2 (2 를 담음)\n- i = 2: 4, 2, 1 (3 을 담으면 4 - 3 = 1, 남은 자리 2 에는 못 담음)\n\n1 + 2 + 3 = `6` 칸입니다.',
     'left 는 i = 0 에서 5, i = 1 에서 5·4, i = 2 에서 5·4·3, i = 3 에서 5·4·3·2 입니다. 1 + 2 + 3 + 4 = `10` 칸입니다.'],
    '함수를 그대로 돌려 `len(memo)` 를 봐도 되지만, 재귀 없이 셀 수 있습니다. i 번째에 나올 수 있는 left 들을 **집합**으로 들고, 다음 물건을 담거나 안 담은 집합을 만들어 가세요. 층마다 집합의 크기를 더합니다.',
    r'''
def solution(sizes, space):
    lefts = {space}                     # 이 층에서 나올 수 있는 남은 자리들
    count = 1
    for size in sizes:
        lefts |= {left - size for left in lefts if size <= left}
        count += len(lefts)
    return count
''', r'''
층마다 left 는 많아야 space + 1 가지라 O(물건 수 x space)
실제로 나오는 칸은 보통 이 최댓값보다 적다. 그래서 표를 통째로 만드는 것보다 필요한 것만 적는 재귀가 유리할 때도 있다
크기가 모두 1,000 의 배수면 left 는 몇 가지뿐이다. 값의 범위가 아니라 "나올 수 있는 값의 수" 가 일의 양을 정한다
''',
    r'''
def args(r):
    out = [([], 0), ([], 7), ([5], 4), ([5], 5), ([1000, 2000, 1000], 5000)]
    for _ in range(15):
        out.append(([r.randint(1, 12) for _ in range(r.randint(1, 12))], r.randint(0, 40)))
    return out
''', r'''
def slow(sizes, space):
    seen = set()
    def go(i, left):
        seen.add((i, left))
        if i < len(sizes):
            go(i + 1, left)
            if sizes[i] <= left: go(i + 1, left - sizes[i])
    go(0, space)
    return len(seen)
''', r'''
def big_args(r): return ([r.randint(1, 60) for _ in range(200)], 5000)
''')

if __name__ == '__main__':
    preview(b)
