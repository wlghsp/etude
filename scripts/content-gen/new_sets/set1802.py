import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1802: 알고리즘 단원 132(정렬·Top-K) 첫 실습 3개. 이론 1154 와 실습 1155 사이.
b = SetBuilder(1802, '정렬과 힙 첫 실습: 두 기준으로 세우기, 큰 것 k 개만 남기기, 작은 둘을 합치기',
               '정렬 기준을 튜플로 적는 법과 힙에 넣고 꺼내는 법을 핵심 줄만 채워 익힙니다. 점수표를 세우고, 다 정렬하지 않고 큰 것만 남기고, 가장 작은 둘을 계속 꺼내 합칩니다.',
               'linux', '알고리즘', 132, 132, '🌱',
               [{"title": "Python: Sorting Techniques", "url": "https://docs.python.org/3/howto/sorting.html"},
                {"title": "Python: heapq", "url": "https://docs.python.org/3/library/heapq.html"}], 1802)
b.use_case = '여러 기준으로 줄을 세우고, 필요한 만큼만 골라내는 코드를 짧게 쓸 수 있어요.'

jfn(b, 'score_board', '점수는 높은 순, 이름은 앞선 순', 'names, scores',
    r'''
`names[i]` 의 점수가 `scores[i]` 입니다. **점수가 높은 사람부터**, 점수가 같으면 **이름이 글자 순서로 앞선 사람부터** 이름을 세워 반환하세요.
''', r'''
1 ≤ `names` 의 길이 = `scores` 의 길이 ≤ 50,000
0 ≤ 점수 ≤ 1,000,000, 이름은 영어 소문자이고 서로 다릅니다
''',
    [(['kim', 'lee', 'ahn'], [80, 95, 80]),
     (['b', 'a'], [1, 1])],
    ['lee 가 95 로 처음이고, 80 이 같은 둘은 ahn, kim 순서입니다.',
     '점수가 같아 이름 순서로 a, b 입니다.'],
    '정렬은 튜플의 앞 칸부터 견주고, 같으면 다음 칸을 봅니다. 점수만 거꾸로 세우려면 **부호를 바꿔** `(-점수, 이름)` 을 기준으로 삼으세요. `reverse=True` 를 쓰면 이름까지 거꾸로 됩니다.',
    r'''
def solution(names, scores):
    order = list(range(len(names)))         # 사람 번호를 세운다
    #< 점수는 큰 것부터, 같으면 이름이 앞선 것부터 order 를 정렬하기 | order.sort()
    order.sort(key=lambda i: (-scores[i], names[i]))
    #>
    return [names[i] for i in order]
''', r'''
O(n log n). 이름처럼 부호를 바꿀 수 없는 것이 거꾸로면, 이름으로 먼저 정렬하고 점수로 다시 정렬한다
파이썬의 정렬은 같은 것의 순서를 지켜서 두 번 정렬하는 방법이 통한다
''',
    r'''
def args(r):
    out = [(['x'], [0])]
    for n, h in ((4, 2), (8, 3), (30, 5), (200, 1000)):
        s = set()
        while len(s) < n: s.add(''.join(r.choice('abcde') for _ in range(r.randint(1, 5))))
        out.append((r.sample(sorted(s), n), [r.randint(0, h) for _ in range(n)]))
    return out
''', r'''
def slow(a, s):
    left = list(zip(a, s)); out = []
    while left:
        m = left[0]
        for x in left:
            if x[1] > m[1] or x[1] == m[1] and x[0] < m[0]: m = x
        left.remove(m); out.append(m[0])
    return out
''')

jfn(b, 'keep_largest', '큰 것 k 개만 들고 가기', 'stream, k',
    r'''
응답 시간이 `stream` 에 차례로 들어옵니다. 지금까지 온 것 가운데 **큰 것 k 개만** 기억하면서 끝까지 받고, 기억한 k 개를 큰 것부터 담아 반환하세요. `stream` 이 k 개보다 적으면 모두 담습니다.

크기가 k 를 넘지 않는 **최소 힙**을 쓰는 코드를 완성하세요.
''', r'''
1 ≤ `k` ≤ 1,000
1 ≤ `stream` 의 길이 ≤ 100,000, 0 ≤ 값 ≤ 1,000,000
''',
    [([5, 1, 9, 3, 7], 2),
     ([4], 3)],
    ['5, 1 을 담고, 9 가 오면 1 을 버리고, 3 은 5 보다 작아 버리고, 7 이 오면 5 를 버려 `[9, 7]` 입니다.',
     '하나뿐이라 `[4]` 입니다.'],
    '"큰 것" 을 남기는데 왜 **최소** 힙일까요? 새 값이 왔을 때 견줄 상대는 남긴 것 중 **가장 작은 것**, 곧 버릴 후보이기 때문입니다. `heappush` 로 넣고 k 개를 넘으면 `heappop` 으로 가장 작은 것을 버리세요.',
    r'''
def solution(stream, k):
    heap = []                               # 지금까지 큰 것 k 개. heap[0] 이 그중 가장 작다
    for x in stream:
        #< x 를 넣고, k 개를 넘으면 가장 작은 것을 버리기 | pass
        heappush(heap, x)
        if len(heap) > k:
            heappop(heap)
        #>
    return sorted(heap, reverse=True)
''', r'''
O(n log k). 메모리는 k 칸이면 되어 끝없이 들어오는 자료에도 쓸 수 있다
모두 모아 정렬해도 되는 크기면 sorted(stream)[-k:] 가 더 간단하다. heapq.nlargest 도 있다
''',
    r'''
def args(r): return [([1, 1, 1], 2), ([1, 2, 3], 3)] + [([r.randint(0, h) for _ in range(n)], k) for n, h, k in ((5, 9, 1), (10, 9, 4), (30, 20, 7), (500, 10 ** 6, 50))]
''', r'''
def slow(s, k):
    s = s[:]; out = []
    while s and len(out) < k: m = max(s); s.remove(m); out.append(m)
    return out
''')

jfn(b, 'join_files', '가장 작은 둘을 계속 합치기', 'sizes',
    r'''
파일의 크기가 `sizes` 에 있습니다. 두 파일을 합치면 **두 크기의 합만큼** 시간이 들고, 합친 파일이 새로 생깁니다. 하나가 될 때까지 합칩니다.

드는 시간의 합을 **가장 작게** 해서 반환하세요. 파일이 하나면 0 입니다.
''', r'''
1 ≤ `sizes` 의 길이 ≤ 50,000
1 ≤ 크기 ≤ 1,000,000
''',
    [([4, 3, 2, 6],),
     ([9],)],
    ['2 + 3 = 5, 4 + 5 = 9, 6 + 9 = 15 를 더해 `29` 입니다.',
     '합칠 것이 없어 `0` 입니다.'],
    '먼저 합친 파일은 뒤에서 합칠 때마다 다시 더해집니다. 그러니 **작은 것부터** 합쳐야 합니다. 합친 결과도 다시 후보가 되므로 한 번 정렬해 두는 것으로는 모자라고, 힙에서 둘을 꺼내 합을 다시 넣어야 합니다.',
    r'''
def solution(sizes):
    heap = sizes[:]
    heapify(heap)
    total = 0
    for _ in range(len(sizes) - 1):         # 한 번 합칠 때마다 하나씩 준다
        #< 가장 작은 둘을 꺼내 합치고, 든 시간을 더하고, 합친 것을 다시 넣기 | pass
        both = heappop(heap) + heappop(heap)
        total += both
        heappush(heap, both)
        #>
    return total
''', r'''
O(n log n). 매번 정렬하면 O(n^2 log n) 이다
자주 나오는 글자에 짧은 부호를 주는 허프만 부호도 똑같이 가장 드문 둘을 합쳐 만든다
''',
    r'''
def args(r): return [([1, 1],), ([1, 1, 1, 1, 1],), ([1, 2, 3],)] + [([r.randint(1, h) for _ in range(n)],) for n, h in ((5, 9), (9, 5), (30, 100), (200, 1000))]
''', r'''
def slow(s):
    s = s[:]; t = 0
    while len(s) > 1:
        a = min(s); s.remove(a); b = min(s); s.remove(b); t += a + b; s.append(a + b)
    return t
''')

b.choice('생각해 보기: 힙에서 두 번째로 작은 값은 어디에',
         '최소 힙의 맨 앞 `heap[0]` 이 가장 작습니다. 그럼 **두 번째로 작은 값**은 항상 `heap[1]` 일까요?',
         '힙은 부모가 자식보다 작다는 것만 지킵니다. 형제끼리는 어떤가요?',
         ['heap[1] 이나 heap[2] 에 있다', '항상 heap[1] 에 있다', '맨 끝에 있다', '어디든 있을 수 있다'], 0,
         '두 번째로 작은 값의 부모는 그보다 작은 것뿐이라 반드시 맨 앞의 **바로 아래**에 있습니다. 그 자리는 둘입니다. 형제의 순서는 정해져 있지 않습니다. 힙은 전부 정렬해 두지 않고 **필요한 만큼만** 순서를 지켜서 넣기와 빼기가 빠릅니다. 그래서 힙을 `for` 로 훑으면 크기 순서로 나오지 않습니다. 세 번째로 작은 값은 어디에 있을 수 있는지도 그려 보세요.')

if __name__ == '__main__':
    preview(b)
