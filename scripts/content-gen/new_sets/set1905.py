import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1905: 알고리즘 단원 242(복잡도 판단 2) 4 — 답은 맞는 세제곱·제곱 풀이에서 시작해 한 단계씩 낮춘다. 처음 코드가 세제곱이고, 제약이 어디까지 낮춰야 하는지를 정한다.
b = SetBuilder(1905, '한 단계씩 낮추기: 맞지만 느린 풀이에서 시간 안에 드는 풀이로',
               '처음 떠오른 풀이가 느린 것은 흔한 일입니다. 답은 맞는 느린 코드에서 시작해, 얼마나 낮춰야 하는지 먼저 계산하고, 되풀이되는 일을 찾아 한 단계씩 줄입니다. 세 문제의 제약이 서로 달라 낮춰야 하는 정도도 다릅니다.',
               'linux', '알고리즘', 242, 245, '🪜',
               [{"title": "Python wiki: TimeComplexity", "url": "https://wiki.python.org/moin/TimeComplexity"}], 1905)
b.use_case = '일단 맞게 만든 느린 풀이에서 출발해, 어디까지 줄여야 충분한지 계산하고 단계마다 무엇을 아끼는지 설명하며 고칠 수 있어요.'

b.choice('어디까지 낮추면 될까',
         '파이썬이 1초에 간단한 일을 1,000만 번 하고 시간 한도가 3초라고 합시다. n 이 **2,000** 일 때, 지금의 O(n³) 풀이를 어디까지 낮추면 **충분**할까요?',
         'n³ 은 80억, n² 은 400만입니다. 3초에 할 수 있는 일은 몇 번인가요?',
         ['O(n²) 까지', 'O(n) 까지', 'O(log n) 까지', '이미 충분해서 낮출 필요가 없다'], 0,
         '3초에 3,000만 번입니다. n² = 400만은 여유 있게 들어옵니다. n² log n 도 약 4,400만이라 조금 넘칠 뿐이고, n 까지 낮추는 것은 필요 없는 고생입니다. '
         '**목표를 먼저 정하면** 어떤 생각을 버릴지도 정해집니다. n 이 20만이면 n² 이 400억이라, 처음부터 두 겹 반복을 붙들고 다듬을 까닭이 없습니다.')

jfn(b, 'triples', '합이 맞는 세 대 고르기', 'loads, target',
    r'''
서버마다 부하가 `loads` 에 있습니다. 부하는 **모두 다릅니다**. 서로 다른 세 대를 골라 부하의 합이 정확히 `target` 이 되게 하는 방법이 몇 가지인지 반환하는 함수입니다. 고르는 순서가 다른 것은 같은 방법입니다.

편집기의 코드는 답은 맞지만 느립니다. 서버가 2,000대면 약 13억 번을 돕니다. 같은 답을 내면서 빨리 끝나게 고치세요.
''', r'''
3 ≤ `loads` 의 길이 ≤ 2,000
-1,000,000 ≤ 부하 ≤ 1,000,000 (음수는 여유를 뜻함), -3,000,000 ≤ `target` ≤ 3,000,000
''',
    [([1, 2, 3, 4, 5], 9), ([5, -2, 7], 1)],
    ['1 + 3 + 5 와 2 + 3 + 4 로 `2` 가지입니다.', '세 대의 합은 10 뿐이라 `0` 가지입니다.'],
    '두 대를 정하면 마지막 한 대의 부하는 **이미 정해져 있습니다**. 그것을 찾으려고 또 한 번 돌 필요가 있을까요? 정렬한 뒤 가장 작은 한 대를 정하고, 나머지 둘은 양 끝에서 좁혀 찾으면 두 겹 반복으로 끝납니다.',
    r'''
def solution(loads, target):
    loads = sorted(loads)
    n = len(loads)
    count = 0
    for i in range(n - 2):              # 셋 중 가장 작은 것
        lo, hi = i + 1, n - 1
        need = target - loads[i]
        while lo < hi:
            s = loads[lo] + loads[hi]
            if s < need:
                lo += 1
            elif s > need:
                hi -= 1
            else:                       # 값이 모두 달라서 이 lo 와 hi 의 짝은 하나뿐이다
                count += 1
                lo += 1
                hi -= 1
    return count
''', r'''
O(n²). 2,000대면 200만 번쯤이다. 두 대를 정하고 남은 값을 사전에서 찾아도 O(n²) 이다
n³ 에서 n² 으로 낮춘 것은 "정해진 것을 찾으려고 도는 일" 을 없앤 덕이다
''',
    r'''
def args(r):
    out = [([1, 2, 3], 6), ([1, 2, 3], 7), ([-1, 0, 1], 0), (list(range(-10, 11)), 0)]
    for _ in range(16):
        out.append((r.sample(range(-15, 16), r.randint(3, 22)), r.randint(-12, 12)))
    return out
''', r'''
def slow(loads, target):
    n = len(loads)
    return sum(loads[i] + loads[j] + loads[k] == target for i in range(n) for j in range(i) for k in range(j))
''', r'''
def big_args(r): return (r.sample(range(-10 ** 6, 10 ** 6), 2000), 1234)
''', start=r'''
def solution(loads, target):
    n = len(loads)
    count = 0
    for i in range(n):
        for j in range(i + 1, n):
            for k in range(j + 1, n):
                if loads[i] + loads[j] + loads[k] == target:
                    count += 1
    return count
''')

b.choice('세제곱에서 제곱으로',
         '이어진 구간마다 최솟값을 구해 모두 더합니다. 구간마다 `min(values[i:j + 1])` 을 부르면 O(n³) 입니다. 시작 `i` 를 정하고 끝 `j` 를 **하나씩 늘려 갈 때**, 새 구간의 최솟값을 구하는 데 필요한 비교는 몇 번인가요?',
         '바로 앞 구간의 최솟값을 이미 알고 있습니다. 달라진 것은 값 하나가 늘었다는 것뿐입니다.',
         ['1번', '구간의 길이만큼', 'log n 번', 'n 번'], 0,
         '`low = min(low, values[j])` **한 번**이면 됩니다. 안쪽의 `min` 이 사라져 O(n²) 이 됩니다. 구간의 합, 최댓값, 서로 다른 수의 개수도 하나 늘 때는 바로 고칠 수 있습니다. '
         '구간을 다루는 세제곱 풀이는 거의 언제나 이렇게 한 단계 내려갑니다. n 이 3,000쯤이면 여기서 멈춰도 됩니다.')

jfn(b, 'sum_of_minimums', '모든 구간의 최솟값 더하기', 'values',
    r'''
날마다의 여유 용량이 `values` 에 있습니다. 하루 이상 이어진 **모든 구간**에 대해 그 구간의 **최솟값**을 구하고, 그것을 모두 더한 값을 반환하는 함수입니다. 값이 같아도 자리가 다르면 다른 구간입니다.

편집기의 코드는 답은 맞지만 O(n²) 입니다. 20만 일이면 200억 번이라 끝나지 않습니다. 같은 답을 내면서 빨리 끝나게 고치세요.
''', r'''
1 ≤ `values` 의 길이 ≤ 200,000
0 ≤ 용량 ≤ 1,000,000
''',
    [([3, 1, 2],), ([2, 2],)],
    ['하루짜리 3 + 1 + 2, 이틀짜리 [3, 1] → 1, [1, 2] → 1, 사흘짜리 → 1 입니다. 6 + 2 + 1 = `9` 입니다.', '2 + 2 + 2 = `6` 입니다.'],
    '구간을 하나씩 보지 말고 **값 하나가 몇 개의 구간에서 최솟값이 되는지** 세어 보세요. 왼쪽으로는 자기보다 작은 값을 만나기 전까지, 오른쪽으로도 그렇게 뻗습니다. 왼쪽으로 a 칸, 오른쪽으로 b 칸이면 a × b 개입니다. 양쪽의 첫 작은 값은 스택으로 한 번에 구합니다. 같은 값이 두 번 세어지지 않게 한쪽만 "같아도 멈추기" 로 하세요.',
    r'''
def solution(values):
    n = len(values)
    total = 0
    stack = []                              # 아직 오른쪽 끝을 못 만난 자리들. 값은 아래에서 위로 커진다
    for i in range(n + 1):
        x = values[i] if i < n else -1      # 끝에서 모두 꺼내려고 가장 작은 값을 하나 둔다
        while stack and values[stack[-1]] >= x:
            mid = stack.pop()
            left = stack[-1] if stack else -1
            total += values[mid] * (mid - left) * (i - mid)     # mid 가 최솟값인 구간의 수를 곱한다
        stack.append(i)
    return total
''', r'''
자리마다 한 번 넣고 한 번 꺼내 O(n)
구간마다 답을 구해 더하는 대신, 값마다 자기가 몇 번 답이 되는지 세어 더했다. 더하는 순서를 바꾼 것뿐인데 200억 번이 40만 번이 되었다
같은 값이 여럿이면 가장 오른쪽 것이 맡는다. 양쪽 모두 "같아도 뻗기" 로 하면 [2, 2] 의 이틀짜리 구간을 두 번 센다
''',
    r'''
def args(r):
    out = [([5],), ([0, 0, 0],), ([1, 2, 3, 4],), ([4, 3, 2, 1],), ([1, 1, 1, 1, 1],)]
    for _ in range(15):
        out.append(([r.randint(0, 9) for _ in range(r.randint(2, 30))],))
    return out
''', r'''
def slow(values):
    return sum(min(values[i:j + 1]) for i in range(len(values)) for j in range(i, len(values)))
''', r'''
def big_args(r): return ([r.randint(0, 10 ** 6) for _ in range(200000)],)
''', start=r'''
def solution(values):
    n = len(values)
    total = 0
    for i in range(n):
        low = values[i]
        for j in range(i, n):
            low = min(low, values[j])
            total += low
    return total
''')

b.choice('더하는 순서를 바꾸면',
         '수 n 개에서 모든 짝의 차이 `|a - b|` 를 더하려고 합니다. 정렬해 두면 k 번째(0 부터) 수는 자기보다 앞선 k 개와의 차이에서 **더해지고**, 뒤에 오는 n - 1 - k 개와의 차이에서 **빼집니다**. n = 5 일 때 정렬한 [1, 3, 4, 8, 9] 의 답은 얼마인가요?',
         '수마다 곱할 값은 k - (n - 1 - k) 입니다. n = 5 면 차례로 -4, -2, 0, 2, 4 입니다.',
         ['42', '21', '25', '84'], 0,
         '1 × (-4) + 3 × (-2) + 4 × 0 + 8 × 2 + 9 × 4 = -4 - 6 + 0 + 16 + 36 = **42** 입니다. 짝 10개를 직접 더해도 2 + 3 + 7 + 8 + 1 + 5 + 6 + 4 + 5 + 1 = 42 입니다. '
         '짝마다 더하면 n(n - 1)/2 번이고, 수마다 "몇 번 더해지고 몇 번 빼지나" 를 세면 정렬 뒤 n 번입니다. 앞 문제에서 구간 대신 값마다 센 것과 같은 생각입니다. **모두 더하라는 문제에서는 항마다 몇 번 나오는지** 세어 보세요.')

jfn(b, 'earliest_free', '번호표를 빨리 나눠 주기', 'taken, count',
    r'''
이미 쓰고 있는 번호가 `taken` 에 순서 없이 있고, 같은 번호가 여러 번 적혀 있기도 합니다. 새로 온 `count` 명에게 **1 이상이면서 아직 아무도 쓰지 않는 가장 작은 번호**를 차례로 나눠 줍니다. 나눠 준 번호는 쓰는 번호가 됩니다. 나눠 준 번호를 차례로 담아 반환하는 함수입니다.

편집기의 코드는 답은 맞지만 느립니다. **느린 까닭이 두 가지**입니다. 하나만 고치면 여전히 끝나지 않습니다.
''', r'''
0 ≤ `taken` 의 길이 ≤ 100,000, 1 ≤ 번호 ≤ 1,000,000,000
1 ≤ `count` ≤ 100,000
''',
    [([2, 5, 1, 2], 3), ([], 2)],
    ['1 과 2 는 쓰는 중이라 3, 4 를 주고, 5 를 건너 6 을 줍니다. `[3, 4, 6]` 입니다.', '`[1, 2]` 입니다.'],
    '첫째, `number in used` 가 한 번에 몇 개를 보는지 세어 보세요. 둘째, 사람이 바뀔 때마다 왜 1 부터 다시 시작하나요? 방금 나눠 준 번호보다 작은 빈 번호가 새로 생길 수 있는지 생각해 보세요.',
    r'''
def solution(taken, count):
    used = set(taken)               # 1. 있는지 확인을 한 번에
    answer = []
    number = 1                      # 2. 앞사람이 멈춘 곳에서 이어 간다
    while len(answer) < count:
        if number not in used:
            answer.append(number)
        number += 1
    return answer
''', r'''
number 는 많아야 count + len(taken) 까지만 커진다. O(taken 의 길이 + count)
집합만 쓰고 늘 1 부터 다시 보면 10만 명 x 10만 번 = 100억 번이다. 이어 가기만 하고 목록에서 찾으면 그것도 100억 번이다
느린 곳이 둘이면 하나를 고쳐도 빨라진 느낌이 없다. 고친 뒤에도 일의 양을 다시 계산해 본다
''',
    r'''
def args(r):
    out = [([], 1), ([1], 1), ([10 ** 9], 3), ([3, 3, 3], 4), ([5, 4, 3, 2, 1], 2)]
    for _ in range(15):
        out.append(([r.randint(1, 30) for _ in range(r.randint(1, 25))], r.randint(1, 20)))
    return out
''', r'''
def slow(taken, count):
    used = list(taken); out = []
    for _ in range(count):
        x = 1
        while x in used: x += 1
        used.append(x); out.append(x)
    return out
''', r'''
def big_args(r):
    t = list(range(1, 100001)); r.shuffle(t)
    return (t, 100000)
''', start=r'''
def solution(taken, count):
    used = list(taken)
    answer = []
    for _ in range(count):
        number = 1
        while number in used:
            number += 1
        used.append(number)
        answer.append(number)
    return answer
''')

if __name__ == '__main__':
    preview(b)
