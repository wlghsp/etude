import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1842: 코딩 인터뷰 단원 222. 시간 제한 세트라 풀이는 맞히거나 마친 뒤에 보인다. docs/specs/spec_coding_interview.md
b = SetBuilder(1842, '모의 코딩 인터뷰 10 (45분, 2문제)',
               '45분 동안 두 문제를 힌트 없이 풉니다. 쓰기 전에 조건을 끝까지 읽고 작은 예시를 하나 더 만들어 보세요. 옆에 면접관이 있다고 생각하고, 되물을 것과 방법을 소리 내어 말한 뒤 쓰세요. 맞히거나 마치면 풀이가 열립니다.',
               'linux', '코딩 인터뷰', 222, 1020, '🎪',
               [{"title": "Python 문서: 자료 구조", "url": "https://docs.python.org/ko/3/tutorial/datastructures.html"}], 1842)
b.time_limit = 45 * 60
b.use_case = '시간표나 일감이 얽힌 요구를 받아도 조건을 하나씩 짚고, 느린 답부터 차례로 줄여 갈 수 있어요.'

jfn(b, 'both_open', '두 가게가 함께 여는 시간', 'first, second',
    r'''
두 가게의 여는 시간이 `first` 와 `second` 에 `[여는 시각, 닫는 시각]` 으로 있습니다. 한 가게의 시간대는 **시작이 빠른 순서**이고 서로 겹치거나 맞닿지 않습니다.

두 가게가 **함께 열려 있는** 시간대를 시작이 빠른 순서로 모두 담아 반환하세요. 한쪽이 닫는 순간에 다른 쪽이 열면 함께 여는 시간이 없는 것입니다.
''', r'''
0 ≤ `first`, `second` 의 길이 ≤ 100,000
0 ≤ 여는 시각 < 닫는 시각 ≤ 10^9
''',
    [([[9, 12], [13, 18]], [[10, 14], [17, 20]]),
     ([[1, 5]], [[5, 8]])],
    ['10 ~ 12, 13 ~ 14, 17 ~ 18 에 함께 열려 있습니다.',
     '5 에서 하나가 닫고 하나가 열어 함께 여는 시간은 없습니다. `[]` 입니다.'],
    '두 줄의 맨 앞을 하나씩 견줍니다. 견준 다음 어느 쪽을 버려도 되나요?',
    r'''
def solution(first, second):
    i = j = 0
    answer = []
    while i < len(first) and j < len(second):
        start = max(first[i][0], second[j][0])
        end = min(first[i][1], second[j][1])
        if start < end:
            answer.append([start, end])
        if first[i][1] < second[j][1]:       # 먼저 닫는 쪽은 뒤의 어느 것과도 겹치지 않는다
            i += 1
        else:
            j += 1
    return answer
''', r'''
시간 O(n + m), 답 말고는 메모리를 쓰지 않는다
인터뷰에서라면
- 겹치는 부분은 늘 "늦게 여는 시각 ~ 먼저 닫는 시각" 이다. 이것이 비었는지만 보면 겹치는 모양을 나눠 따질 필요가 없다
- 느린 답: 모든 쌍을 견준다. O(n × m) 이라 100억 번이다
- 먼저 묻기: 닫는 순간과 여는 순간이 같으면 겹친 것인가? 부등호 하나가 달라진다
- 이어질 질문: "가게가 열 곳이면?" 둘씩 차례로 합쳐 가거나, 여는 시각과 닫는 시각을 한 줄로 세워 몇 곳이 열렸는지 센다
''',
    r'''
def mk(r, n, w):
    p = sorted(r.sample(range(w), 2 * n)); return [[p[i], p[i + 1]] for i in range(0, 2 * n, 2)]
def args(r):
    return [([], [[1, 2]]), ([[1, 9]], [[1, 9]]), ([[1, 9]], [[2, 3], [4, 5], [8, 12]]), ([[0, 2], [4, 6]], [[2, 4]])] + [(mk(r, n, w), mk(r, m, w)) for n, m, w in ((2, 3, 12), (4, 4, 20), (10, 6, 60), (50, 80, 400), (150, 20, 2000))]
''', r'''
def slow(a, b): return sorted([max(x[0], y[0]), min(x[1], y[1])] for x in a for y in b if max(x[0], y[0]) < min(x[1], y[1]))
''', r'''
def big_args(r): return (mk(r, 100000, 10 ** 9), mk(r, 100000, 10 ** 9))
''')

jfn(b, 'bake_time', '빵을 다 구우려면', 'ovens, count',
    r'''
오븐이 여러 대 있습니다. `ovens[i]` 는 그 오븐이 빵 **하나**를 굽는 데 걸리는 분입니다. 오븐은 한 번에 하나만 굽고, 다 구우면 쉬지 않고 바로 다음 빵을 굽습니다. 모든 오븐이 동시에 시작합니다.

빵을 `count` 개 이상 다 굽게 되는 **가장 이른 때**는 시작한 지 몇 분 뒤인가요?
''', r'''
1 ≤ `ovens` 의 길이 ≤ 50,000
1 ≤ `ovens[i]` ≤ 10^9
1 ≤ `count` ≤ 10^9
''',
    [([3, 5], 4),
     ([7], 3),
     ([2, 2, 2], 1)],
    ['3분 오븐은 3, 6, 9분에, 5분 오븐은 5분에 하나씩 꺼냅니다. 네 번째 빵이 나오는 `9` 분입니다.',
     '하나로 세 번 구워 `21` 분입니다.',
     '2분에 셋이 한꺼번에 나옵니다. 하나면 되지만 그보다 일찍은 안 됩니다.'],
    '반대로 물어보세요. "t 분이 지나면 모두 몇 개가 나와 있나?" 는 바로 셀 수 있나요? t 가 커지면 그 수는 어떻게 되나요?',
    r'''
def solution(ovens, count):
    def baked(minutes):                      # 그때까지 다 구운 빵의 수
        return sum(minutes // oven for oven in ovens)

    low, high = 1, min(ovens) * count        # 가장 빠른 오븐 하나로만 구워도 high 면 된다
    while low < high:
        middle = (low + high) // 2
        if baked(middle) >= count:
            high = middle                    # 된다. 더 이른 때도 되는지 본다
        else:
            low = middle + 1
    return low
''', r'''
시간 O(오븐 수 × log(가장 늦은 때)). 가장 늦은 때가 10^18 이라 60번이면 된다
인터뷰에서라면
- 느린 답: 가장 먼저 끝나는 오븐을 힙에서 꺼내며 하나씩 굽는다. 맞지만 빵이 10억 개면 10억 번이다
- 거꾸로 묻기: 때를 정하면 빵의 수는 나눗셈 한 번씩으로 나온다. 때가 늦을수록 빵은 늘기만 하니 절반씩 좁혀도 된다
- 평균으로 어림해 나누면 틀린다. 다 굽지 못한 빵은 세지 않기 때문이다
- 끝을 정하는 법도 말한다. 넉넉하기만 하면 되니, 가장 빠른 오븐 하나로 다 굽는 때로 잡는다
''',
    r'''
def args(r):
    out = [([1], 1), ([10 ** 6], 1), ([5, 5], 3), ([1, 100], 7)]
    for n, w, c in ((2, 6, 5), (3, 9, 8), (4, 20, 13), (6, 50, 30), (10, 99, 200), (40, 300, 900)): out.append(([r.randint(1, w) for _ in range(n)], c))
    return out
''', r'''
def slow(o, c):
    h = [(x, x) for x in o]; heapify(h)
    for _ in range(c):
        t, x = heappop(h); heappush(h, (t + x, x))
    return t
from heapq import heapify, heappop, heappush
''', r'''
def big_args(r): return ([r.randint(1, 10 ** 9) for _ in range(50000)], 10 ** 9)
''')

if __name__ == '__main__':
    preview(b)
