import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1804: 알고리즘 단원 134(두 포인터·윈도) 첫 실습 3개. 이론 1158 과 실습 1159 사이.
b = SetBuilder(1804, '두 포인터와 윈도 첫 실습: 한 칸 밀기, 양 끝에서 좁히기, 읽는 손과 쓰는 손',
               '안쪽 반복 없이 두 자리만 옮겨 푸는 세 가지 꼴을 핵심 줄만 채워 익힙니다. 길이가 같은 구간을 한 칸씩 밀고, 양 끝에서 가운데로 좁히고, 한 손은 읽고 한 손은 쓰며 같은 배열을 고칩니다.',
               'linux', '알고리즘', 134, 134, '🌱',
               [{"title": "Wikipedia: Sliding window protocol", "url": "https://en.wikipedia.org/wiki/Sliding_window_protocol"},
                {"title": "Wikipedia: Two-pointer technique", "url": "https://en.wikipedia.org/wiki/Two-pointer_technique"}], 1804)
b.use_case = '구간이나 짝을 찾는 문제에서 겹친 반복문을 없애고 한 번만 훑어 답을 구할 수 있어요.'

jfn(b, 'slide_sum', '이어진 k 칸의 가장 큰 합', 'values, k',
    r'''
분마다의 요청 수가 `values` 에 있습니다. **이어진 `k` 분**의 요청 수를 더한 값 중 가장 큰 것을 반환하세요.
''', r'''
1 ≤ `k` ≤ `values` 의 길이 ≤ 100,000
0 ≤ 요청 수 ≤ 10,000
''',
    [([2, 1, 5, 1, 3], 3),
     ([4, 7], 1)],
    ['2+1+5 = 8, 1+5+1 = 7, 5+1+3 = 9 중 `9` 입니다.',
     '한 칸씩 보면 큰 쪽이 `7` 입니다.'],
    '한 칸 밀면 **새로 들어온 칸 하나를 더하고 나간 칸 하나를 빼면** 됩니다. 가운데는 그대로입니다. 지금 끝이 i 면 나간 칸은 `i - k` 입니다.',
    r'''
def solution(values, k):
    total = sum(values[:k])                 # 첫 구간의 합
    best = total
    for i in range(k, len(values)):         # i 번 칸이 새로 들어온다
        #< 들어온 칸을 더하고 나간 칸을 빼기 | pass
        total += values[i] - values[i - k]
        #>
        best = max(best, total)
    return best
''', r'''
O(n). 구간마다 새로 더하면 O(n x k) 다
''',
    r'''
def args(r): return [([5], 1), ([0, 0, 0], 2), ([1, 2, 3], 3)] + [([r.randint(0, h) for _ in range(n)], k) for n, h, k in ((6, 9, 2), (10, 9, 4), (40, 99, 7), (300, 1000, 50))]
''', r'''
def slow(v, k):
    best = 0
    for i in range(len(v) - k + 1):
        s = 0
        for j in range(i, i + k): s += v[j]
        best = max(best, s)
    return best
''', r'''
def big_args(r): return ([r.randint(0, 10000) for _ in range(100000)], 50000)
''')

jfn(b, 'close_in', '양 끝에서 좁혀 짝 찾기', 'values, target',
    r'''
작은 것부터 세워진 `values` 에서 **서로 다른 두 자리**의 값을 더해 `target` 이 되는 짝을 찾아 `[왼쪽 자리, 오른쪽 자리]` 를 반환하세요. 자리는 0 부터이고, 없으면 `[-1, -1]` 입니다.

짝이 여럿이면 **왼쪽 자리가 가장 작은 것**입니다. 값은 서로 다릅니다.
''', r'''
1 ≤ `values` 의 길이 ≤ 100,000
-10^9 ≤ 값 ≤ 10^9
''',
    [([1, 3, 4, 6, 9], 10),
     ([1, 2], 9)],
    ['1 + 9 = 10 이라 `[0, 4]` 입니다. 4 + 6 도 10 이지만 왼쪽 자리가 더 큽니다.',
     '가장 큰 합도 3 이라 `[-1, -1]` 입니다.'],
    '합이 target 보다 작으면 왼쪽 값은 **지금 남은 가장 큰 값과 더해도 모자란** 것이라 버려도 됩니다. 크면 오른쪽 값이 가장 작은 값과 더해도 넘치니 버립니다. 한 번에 하나씩 확실히 버리므로 n 번이면 끝납니다.',
    r'''
def solution(values, target):
    left, right = 0, len(values) - 1
    while left < right:
        total = values[left] + values[right]
        if total == target:
            return [left, right]
        #< 합이 작으면 왼쪽을 오른쪽으로, 크면 오른쪽을 왼쪽으로 한 칸 옮기기 | break
        if total < target:
            left += 1
        else:
            right -= 1
        #>
    return [-1, -1]
''', r'''
O(n). 모든 짝을 보면 O(n^2) 이다. 정렬되어 있어서 되는 방법이다
정렬되지 않았고 원래 자리가 필요하면 딕셔너리로 "짝이 될 값을 봤는가" 를 묻는 편이 낫다
''',
    r'''
def args(r):
    out = [([1], 2), ([1, 2], 3), ([-3, 0, 3], 0), ([2, 4], 4)]
    for n in (5, 9, 40, 300):
        a = sorted(r.sample(range(-n * 3, n * 3), n)); out += [(a, r.choice(a) + r.choice(a)), (a, a[0] + a[1]), (a, a[-1] + a[-2]), (a, 99999)]
    return out
''', r'''
def slow(v, t):
    for i in range(len(v)):
        for j in range(i + 1, len(v)):
            if v[i] + v[j] == t: return [i, j]
    return [-1, -1]
''', r'''
def big_args(r): return ([i * 2 for i in range(100000)], 100001)
''')

jfn(b, 'zeros_last', '0 을 뒤로 모으기', 'values',
    r'''
목록 `values` 에서 0 이 아닌 값을 **순서 그대로 앞으로** 모으고 0 은 모두 뒤로 보낸 목록을 반환하세요. 새 목록을 만들지 말고 `values` 안에서 옮기는 코드를 완성하세요.
''', r'''
1 ≤ `values` 의 길이 ≤ 100,000
''',
    [([0, 3, 0, 1, 2],),
     ([0, 0],)],
    ['3, 1, 2 가 순서대로 앞에 오고 0 두 개가 뒤에 옵니다.',
     '모두 0 이라 그대로입니다.'],
    '`read` 는 모든 칸을 읽고, `write` 는 **다음에 0 이 아닌 값을 놓을 자리**를 가리킵니다. 0 이 아닌 값을 읽으면 write 자리와 맞바꾸고 write 를 한 칸 옮기세요. write 는 read 보다 앞서지 않으니 아직 안 읽은 값을 덮어쓸 일이 없습니다.',
    r'''
def solution(values):
    write = 0                               # 0 이 아닌 값을 놓을 다음 자리
    for read in range(len(values)):
        #< 읽은 값이 0 이 아니면 write 자리와 맞바꾸고 write 를 옮기기 | pass
        if values[read] != 0:
            values[write], values[read] = values[read], values[write]
            write += 1
        #>
    return values
''', r'''
O(n), 더 쓰는 메모리는 자리 두 개뿐이다
앞에서 지우고 뒤에 붙이는 방법은 지울 때마다 뒤를 모두 당겨 O(n^2) 이다. 겹친 값 없애기도 같은 꼴로 푼다
''',
    r'''
def args(r): return [([1],), ([1, 2],), ([0, 1],), ([1, 0],)] + [([r.randint(-h, h) for _ in range(n)],) for n, h in ((6, 1), (12, 2), (50, 3), (300, 1))]
''', r'''
def slow(v):
    out = []
    for x in v:
        if x: out.append(x)
    return out + [0] * (len(v) - len(out))
''')

b.choice('생각해 보기: 줄여도 되는 까닭',
         '합이 100 이하인 가장 긴 구간을 윈도로 찾습니다. 합이 넘으면 왼쪽을 줄입니다. 그런데 자료에 **음수**가 섞이면 이 방법이 틀립니다. 왜일까요?',
         '왼쪽 칸이 -50 이면, 그 칸을 뺄 때 합은 어떻게 되나요?',
         ['줄였는데 합이 오히려 커질 수 있다', '음수가 있으면 합을 구할 수 없다', '구간의 길이가 음수가 될 수 있다', '왼쪽 끝이 오른쪽 끝을 넘어간다'], 0,
         '윈도는 "늘리면 커지고 줄이면 작아진다" 는 약속 위에서만 됩니다. 음수가 있으면 지금 넘쳤어도 **더 늘리면 다시 100 이하**가 될 수 있는데, 우리는 이미 왼쪽을 버린 뒤입니다. 이럴 때는 누적합과 다른 자료구조를 씁니다. 빠른 방법에는 언제나 그것을 가능하게 하는 약속이 있습니다. 코드를 외우기보다 **무엇이 바뀌면 틀리는지**를 알면 언제 써도 되는지 압니다.')

if __name__ == '__main__':
    preview(b)
