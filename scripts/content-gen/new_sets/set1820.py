import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1820: 코딩 인터뷰 단원 222(모의 코딩 인터뷰) 8번. 시간 제한 세트라 풀이는 맞히거나 마친 뒤에 보인다. 제목과 글에 유형 이름을 적지 않는다. docs/specs/spec_coding_interview.md
b = SetBuilder(1820, '모의 코딩 인터뷰 8 (45분, 2문제)',
               '45분 동안 두 문제를 힌트 없이 풉니다. 가장 어려운 회차입니다. 두 문제를 다 풀지 못해도 느린 답과 그 비용을 말할 수 있으면 좋은 연습입니다. 옆에 면접관이 있다고 생각하고, 되물을 것과 방법을 소리 내어 말한 뒤 쓰세요. 맞히거나 마치면 풀이가 열립니다.',
               'linux', '코딩 인터뷰', 222, 1018, '🏁',
               [{"title": "Python 문서: 자료 구조", "url": "https://docs.python.org/ko/3/tutorial/datastructures.html"}], 1820)
b.time_limit = 45 * 60
b.use_case = '어려운 문제에서도 되는 답을 먼저 말하고, 한 걸음씩 줄여 가는 모습을 보여 줄 수 있어요.'

jfn(b, 'nested_boxes', '상자 속의 상자', 'boxes',
    r'''
선물 상자의 `[가로, 세로]` 가 `boxes` 에 있습니다. 상자 안에 다른 상자를 넣으려면 **가로와 세로가 모두 더 작아야** 합니다. 같으면 들어가지 않습니다. 상자는 돌려 넣을 수 없습니다.

하나 안에 하나씩 겹쳐 넣을 때, **가장 많이** 몇 개를 겹칠 수 있나요?
''', r'''
1 ≤ `boxes` 의 길이 ≤ 50,000
1 ≤ 가로, 세로 ≤ 10^9
''',
    [([[5, 4], [6, 4], [6, 7], [2, 3]],),
     ([[3, 3], [3, 5], [3, 4]],)],
    ['`[2, 3]` 을 `[5, 4]` 에, 그것을 `[6, 7]` 에 넣어 `3` 개입니다.',
     '가로가 모두 같아 서로 들어가지 않으니 `1` 개입니다.'],
    '가로로 정렬하면 세로만 보면 됩니다. 단, 가로가 같은 상자끼리는 이어지면 안 됩니다. 정렬의 두 번째 기준을 어떻게 두면 될까요?',
    r'''
def solution(boxes):
    # 가로는 작은 것부터. 가로가 같으면 세로가 큰 것부터 두어, 같은 가로끼리 이어지지 못하게 한다
    boxes = sorted(boxes, key=lambda box: (box[0], -box[1]))
    tails = []                           # tails[i]: i + 1 개를 겹쳤을 때 맨 바깥 세로의 가장 작은 값
    for _, height in boxes:
        i = bisect_left(tails, height)
        if i == len(tails):
            tails.append(height)
        else:
            tails[i] = height
    return len(tails)
''', r'''
시간 O(n log n), 메모리 O(n)
인터뷰에서라면
- 한 기준을 정렬로 없애면 "세로가 계속 커지는 가장 긴 줄" 만 남는다. 아는 문제로 바꾸는 것이 핵심이다
- 가로가 같을 때 세로를 거꾸로 두는 까닭을 꼭 말한다. 그대로 두면 [3, 3], [3, 4], [3, 5] 를 셋으로 센다
- 먼저 O(n²) 표로 풀겠다고 말하고, 5만 개면 12억 번이라 줄여야 한다고 이어 가면 된다
- 이어질 질문: "돌려 넣을 수 있다면?" 넣기 전에 짧은 쪽을 가로로 통일한다
''',
    r'''
def args(r): return [([[1, 1]],), ([[2, 2], [2, 2]],), ([[1, 9], [2, 8], [3, 7]],), ([[3, 1], [2, 1], [1, 1]],)] + [([[r.randint(1, w), r.randint(1, w)] for _ in range(n)],) for n, w in ((6, 6), (10, 5), (30, 12), (200, 20), (300, 10 ** 9))]
''', r'''
def slow(b):
    b = sorted(b); d = []
    for i, x in enumerate(b): d.append(1 + max((d[j] for j in range(i) if b[j][0] < x[0] and b[j][1] < x[1]), default=0))
    return max(d)
''', r'''
def big_args(r): return ([[r.randint(1, 10 ** 9), r.randint(1, 10 ** 9)] for _ in range(50000)],)
''')

jfn(b, 'evict_rare', '가장 덜 쓴 것을 버리는 캐시', 'capacity, requests',
    r'''
캐시에 자료를 `capacity` 개까지 둡니다. `requests` 는 요청이 온 자료 번호를 차례대로 담은 것입니다.

- 캐시에 있으면 그 자료의 **쓴 횟수**가 하나 늘어납니다.
- 없으면 새로 넣고 쓴 횟수는 1 입니다. 이때 자리가 없으면 먼저 **쓴 횟수가 가장 적은** 자료를 버립니다. 횟수가 같으면 그 가운데 **마지막으로 쓴 지 가장 오래된** 것을 버립니다.
- 버린 자료가 다시 오면 처음 온 것과 같습니다.

버린 자료의 번호를 버린 차례대로 담아 반환하세요.
''', r'''
1 ≤ `capacity` ≤ 50,000
1 ≤ `requests` 의 길이 ≤ 100,000
''',
    [(2, [1, 1, 2, 3, 2]),
     (2, [7, 8, 7, 8, 9])],
    ['1 은 두 번, 2 는 한 번 쓰였으니 3 이 올 때 `2` 를 버립니다. 다시 2 가 오면 한 번 쓴 `3` 을 버립니다.',
     '7 과 8 이 두 번씩 쓰였고 7 이 더 오래되어 `7` 을 버립니다.'],
    '쓴 횟수가 같은 것끼리 모아 두면 어떨까요? 가장 적은 횟수는 언제, 얼마나 바뀌나요?',
    r'''
def solution(capacity, requests):
    uses = {}                                    # 자료 -> 쓴 횟수
    groups = defaultdict(OrderedDict)            # 쓴 횟수 -> 그만큼 쓴 자료들 (오래된 것이 앞)
    least = 0                                    # 지금 가장 적은 쓴 횟수
    evicted = []
    for item in requests:
        if item in uses:
            count = uses[item]
            del groups[count][item]              # 한 칸 위 묶음으로 옮긴다
            if count == least and not groups[count]:
                least += 1
            uses[item] = count + 1
        else:
            if len(uses) == capacity:
                old, _ = groups[least].popitem(last=False)
                del uses[old]
                evicted.append(old)
            uses[item] = 1
            least = 1                            # 새 자료는 한 번 쓴 것이다
        groups[uses[item]][item] = True
    return evicted
''', r'''
요청 하나에 O(1). 전체 O(n)
인터뷰에서라면
- 느린 답: 버릴 때마다 모두 훑어 가장 적은 것을 찾는다. 요청 × 용량이라 50억 번이다
- 힙에 (횟수, 시각, 번호) 를 넣고 낡은 것을 버리는 방법도 O(n log n) 으로 충분히 좋은 답이다. 이것부터 말해도 된다
- O(1) 로 줄이는 열쇠: 가장 적은 횟수는 새것이 오면 1 이 되고, 비면 딱 하나만 커진다. 찾아 헤맬 일이 없다
- 자료구조 두 개가 늘 맞아야 한다. 하나를 바꾸면 다른 하나도 바꾸는 자리를 짚어 가며 확인한다
''',
    r'''
def args(r): return [(1, [5]), (1, [1, 2, 1, 1, 3]), (3, [1, 2, 3, 1, 2, 4, 3, 4, 4, 5])] + [(c, [r.randrange(k) for _ in range(n)]) for c, k, n in ((2, 4, 12), (3, 6, 30), (4, 12, 60), (10, 25, 300), (50, 60, 500), (9, 5, 40))]
''', r'''
def slow(cap, req):
    c = {}; out = []
    for t, x in enumerate(req):
        if x not in c and len(c) == cap: y = min(c, key=lambda z: c[z]); del c[y]; out.append(y)
        c[x] = [c.get(x, [0])[0] + 1, t]
    return out
''', r'''
def big_args(r): return (20000, [r.randrange(200000) for _ in range(100000)])
''')

if __name__ == '__main__':
    preview(b)
