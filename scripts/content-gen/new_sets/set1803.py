import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1803: 알고리즘 단원 133(이진 탐색) 첫 실습 3개. 이론 1156 과 실습 1157 사이.
b = SetBuilder(1803, '이진 탐색 첫 실습: 값 찾기, 처음으로 크거나 같은 자리, 답을 절반씩 줄이기',
               '이진 탐색의 핵심 줄만 직접 채웁니다. 가운데를 보고 어느 절반을 버릴지 정하고, 경계를 찾는 꼴로 바꾸고, 목록이 없어도 답의 범위를 절반씩 줄입니다.',
               'linux', '알고리즘', 133, 133, '🌱',
               [{"title": "Wikipedia: Binary search", "url": "https://en.wikipedia.org/wiki/Binary_search"},
                {"title": "Python: bisect", "url": "https://docs.python.org/3/library/bisect.html"}], 1803)
b.use_case = '라이브러리에 맡기던 이진 탐색을 직접 쓰고, 정렬된 목록이 없는 문제에도 절반씩 줄이기를 쓸 수 있어요.'

jfn(b, 'find_number', '정렬된 목록에서 값 찾기', 'values, target',
    r'''
작은 것부터 세워진 `values` 에서 `target` 이 있는 자리(0 부터)를 반환하세요. 없으면 -1 입니다. `values` 의 값은 서로 다릅니다.
''', r'''
0 ≤ `values` 의 길이 ≤ 100,000
-10^9 ≤ 값, `target` ≤ 10^9
''',
    [([1, 4, 6, 9, 12], 9),
     ([1, 4, 6, 9, 12], 5)],
    ['가운데 6 보다 크니 오른쪽 절반 9, 12 만 봅니다. 가운데 9 를 찾아 `3` 입니다.',
     '6 의 왼쪽, 1 의 오른쪽, 4 의 오른쪽으로 좁히면 볼 곳이 없어 `-1` 입니다.'],
    '`lo ~ hi` 가 아직 답이 있을 수 있는 구간(양 끝 포함)입니다. 가운데가 target 보다 작으면 가운데와 그 왼쪽은 모두 버립니다. 가운데는 이미 봤으니 **mid + 1**, **mid - 1** 로 옮겨야 합니다. mid 로 옮기면 둘이 남았을 때 줄지 않아 끝나지 않습니다.',
    r'''
def solution(values, target):
    lo, hi = 0, len(values) - 1             # 아직 답이 있을 수 있는 구간(양 끝 포함)
    while lo <= hi:
        mid = (lo + hi) // 2
        if values[mid] == target:
            return mid
        #< 가운데가 작으면 왼쪽 절반을, 크면 오른쪽 절반을 버리기 | return -1
        if values[mid] < target:
            lo = mid + 1
        else:
            hi = mid - 1
        #>
    return -1
''', r'''
O(log n). 10만 개에서 많아야 17번 본다
남은 구간이 비면(lo 가 hi 를 넘으면) 없는 것이다
''',
    r'''
def args(r):
    out = [([], 3), ([3], 3), ([3], 4), ([1, 2], 2), ([1, 2], 1), ([1, 2], 0)]
    for n in (5, 8, 30, 500):
        a = sorted(r.sample(range(-999, 999), n)); out += [(a, r.choice(a)), (a, a[-1]), (a, a[0]), (a, r.choice(a) + 1)]
    return out
''', r'''
def slow(v, t):
    for i, x in enumerate(v):
        if x == t: return i
    return -1
''')

jfn(b, 'first_at_least', '처음으로 x 이상인 자리', 'values, x',
    r'''
작은 것부터 세워진 `values` 에서 **처음으로 `x` 이상인 값의 자리**(0 부터)를 반환하세요. 모두 x 보다 작으면 `values` 의 길이를 반환합니다. 같은 값이 여럿 있을 수 있습니다.

`bisect` 를 쓰지 않고 완성하세요.
''', r'''
0 ≤ `values` 의 길이 ≤ 100,000
-10^9 ≤ 값, `x` ≤ 10^9
''',
    [([2, 5, 5, 5, 8], 5),
     ([2, 5], 9)],
    ['5 가 세 번 나오고 그중 첫 자리 `1` 입니다.',
     '모두 작아 길이 `2` 입니다.'],
    '이번에는 같은 값을 찾아도 멈추지 않습니다. 가운데가 x 이상이면 **그 자리가 답일 수도 있으니** 버리지 말고 `hi = mid`, 작으면 그 자리는 절대 답이 아니니 `lo = mid + 1` 입니다. 구간이 `lo < hi` 인 동안 줄어 한 자리만 남습니다.',
    r'''
def solution(values, x):
    lo, hi = 0, len(values)                 # 답은 lo ~ hi 에 있다. 끝(길이)도 답이 될 수 있다
    while lo < hi:
        mid = (lo + hi) // 2
        #< 가운데가 x 이상이면 답일 수 있으니 남기고, 작으면 가운데까지 버리기 | break
        if values[mid] >= x:
            hi = mid
        else:
            lo = mid + 1
        #>
    return lo
''', r'''
O(log n). bisect_left(values, x) 와 같은 답이다
같은 값의 개수는 (처음으로 x + 1 이상인 자리) - (처음으로 x 이상인 자리) 로 구한다
''',
    r'''
def args(r):
    out = [([], 1), ([1], 1), ([1], 2), ([3, 3, 3], 3), ([3, 3, 3], 4), ([3, 3, 3], 1)]
    for n, h in ((6, 4), (10, 9), (50, 12), (500, 200)):
        a = sorted(r.randint(0, h) for _ in range(n)); out += [(a, r.choice(a)), (a, r.randint(0, h + 1))]
    return out
''', r'''
def slow(v, x):
    for i in range(len(v)):
        if v[i] >= x: return i
    return len(v)
''')

jfn(b, 'widest_square', '타일로 만들 수 있는 가장 큰 정사각형', 'tiles',
    r'''
똑같은 정사각형 타일이 `tiles` 장 있습니다. 이어 붙여 **속이 꽉 찬 정사각형**을 만들 때 한 변에 놓을 수 있는 가장 많은 타일의 수를 반환하세요. 남는 타일이 있어도 됩니다.

제곱근 함수를 쓰지 말고, 답의 범위를 절반씩 줄여 구하세요.
''', r'''
0 ≤ `tiles` ≤ 10^18
''',
    [(20,),
     (25,)],
    ['4 × 4 = 16 은 되고 5 × 5 = 25 는 모자라 `4` 입니다.',
     '딱 맞아 `5` 입니다.'],
    '목록이 없어도 됩니다. "한 변이 s 면 타일이 넉넉한가" 는 s 가 작을 때 계속 **되다가** 어느 순간부터 계속 **안 됩니다**. 그 경계를 찾는 것입니다. 되면 s 는 답일 수 있으니 `lo = mid`, 안 되면 `hi = mid - 1` 입니다. 이때는 가운데를 **올림**으로 잡아야 끝이 납니다.',
    r'''
def solution(tiles):
    lo, hi = 0, 10 ** 9                     # 답은 lo ~ hi 에 있다
    while lo < hi:
        mid = (lo + hi + 1) // 2            # 올림. 내림이면 lo = mid 에서 줄지 않을 수 있다
        #< 한 변이 mid 일 때 되면 더 크게, 안 되면 더 작게 범위를 줄이기 | break
        if mid * mid <= tiles:
            lo = mid
        else:
            hi = mid - 1
        #>
    return lo
''', r'''
30번이면 끝난다. 1 부터 하나씩 늘리면 10억 번이다
tiles ** 0.5 는 큰 수에서 1 이 어긋날 수 있다. 정수로만 견주면 정확하다
''',
    r'''
def args(r): return [(n,) for n in (0, 1, 2, 3, 4, 8, 9, 99, 100, 101, 9999)] + [(r.randint(0, 10 ** 6),) for _ in range(5)]
''', r'''
def slow(n):
    s = 0
    while (s + 1) * (s + 1) <= n: s += 1
    return s
''', r'''
def big_args(r): return (10 ** 18 - 1,)
''')

b.choice('생각해 보기: 두꺼운 사전에서 낱말 찾기',
         '사람은 사전에서 "하늘" 을 찾을 때 가운데가 아니라 **거의 끝**을 폅니다. 이 방법이 가운데를 펴는 이진 탐색보다 늘 좋을까요?',
         '낱말이 고르게 퍼져 있지 않고 거의 모두 "가" 로 시작한다면 어떻게 될까요?',
         ['값이 고르게 퍼져 있을 때만 좋다', '언제나 이진 탐색보다 빠르다', '언제나 이진 탐색보다 느리다', '정렬되지 않은 목록에서도 쓸 수 있다'], 0,
         '값을 보고 있을 만한 자리를 어림하는 방법을 **보간 탐색**이라고 합니다. 고르게 퍼져 있으면 100만 개에서도 몇 번 만에 찾지만, 한쪽에 몰려 있으면 하나씩 보는 것만큼 느려질 수 있습니다. 이진 탐색은 자료가 어떻게 생겼든 20번을 넘지 않습니다. **자료에 대한 짐작이 맞을 때 빠른 방법**과 **짐작이 틀려도 안전한 방법** 중 무엇이 필요한지 골라야 합니다.')

if __name__ == '__main__':
    preview(b)
