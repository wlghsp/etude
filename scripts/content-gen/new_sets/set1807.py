import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1807: 알고리즘 단원 137(구간·탐욕) 첫 실습 3개. 이론 1164 와 실습 1165 사이.
b = SetBuilder(1807, '구간과 탐욕 첫 실습: 시간대 끼워 넣기, 모두 갈 수 있나, 어디까지 닿나',
               '한 번만 훑으며 그 자리에서 정하는 꼴을 핵심 줄만 채워 익힙니다. 닿는 시간대를 늘려 하나로 만들고, 시작 순서로 세워 이웃끼리만 견주고, 지금까지 닿는 가장 먼 곳만 기억합니다.',
               'linux', '알고리즘', 137, 137, '🌱',
               [{"title": "Wikipedia: Greedy algorithm", "url": "https://en.wikipedia.org/wiki/Greedy_algorithm"},
                {"title": "Wikipedia: Interval scheduling", "url": "https://en.wikipedia.org/wiki/Interval_scheduling"}], 1807)
b.use_case = '시간대가 겹치는 일정을 정리하고, 지금 고른 것이 나중에 후회할 선택이 아닌지 따져 볼 수 있어요.'

jfn(b, 'add_span', '새 시간대 하나 끼워 넣기', 'spans, new',
    r'''
점검 시간대가 `spans` 에 `[시작, 끝]` 으로 있습니다. 이른 것부터 세워져 있고 서로 떨어져 있습니다. 여기에 새 시간대 `new` 를 넣으려 합니다.

새것과 **겹치거나 맞닿은 것은 모두 하나로 합쳐**, 이른 것부터 담아 반환하세요.
''', r'''
0 ≤ `spans` 의 길이 ≤ 50,000
0 ≤ 시작 < 끝 ≤ 10^9
''',
    [([[1, 3], [5, 7], [9, 12]], [6, 9]),
     ([[1, 2], [8, 9]], [4, 5])],
    ['6~9 는 5~7 과 겹치고 9~12 와 맞닿아 `[5, 12]` 하나가 됩니다.',
     '아무것과도 닿지 않아 사이에 그대로 들어갑니다.'],
    '있던 시간대는 셋 중 하나입니다. 새것보다 **먼저 끝나거나**, 새것보다 **나중에 시작하거나**, 아니면 닿습니다. 닿는 것이면 새것을 늘립니다. 시작은 둘 중 이른 쪽, 끝은 둘 중 늦은 쪽입니다.',
    r'''
def solution(spans, new):
    start, end = new
    before, after = [], []
    for s, e in spans:
        if e < start:                       # 새것보다 먼저 끝난다
            before.append([s, e])
        elif s > end:                       # 새것보다 나중에 시작한다
            after.append([s, e])
        else:
            #< 닿는 것이면 새 시간대의 start 와 end 를 늘리기 | pass
            start = min(start, s)
            end = max(end, e)
            #>
    return before + [[start, end]] + after
''', r'''
O(n). 이미 세워져 있으니 다시 정렬하지 않아도 된다
여러 개가 한꺼번에 섞여 오면, 먼저 시작 순서로 정렬하고 앞에서부터 합친다. 바로 다음 실습에서 해 본다
''',
    r'''
def args(r):
    out = [([], [1, 2]), ([[3, 4]], [1, 9]), ([[1, 9]], [3, 4]), ([[1, 2]], [2, 3]), ([[5, 6]], [1, 2])]
    for n in (3, 6, 10, 60):
        for _ in range(2):
            p = sorted(r.sample(range(n * 4), 2 * n)); s = [[p[2 * i], p[2 * i + 1]] for i in range(n)]; out.append((s, sorted(r.sample(range(n * 4), 2))))
    return out
''', r'''
def slow(spans, new):
    # 절반 칸까지 칠해 보고 이어진 곳을 읽는다
    top = 2 * max(e for _, e in spans + [new]) + 2; on = [False] * (top + 1)
    for s, e in spans + [new]:
        for i in range(2 * s, 2 * e + 1): on[i] = True
    out = []
    for i in range(top + 1):
        if on[i] and (i == 0 or not on[i - 1]): out.append([i // 2, None])
        if on[i] and not on[i + 1]: out[-1][1] = i // 2
    return out
''')

jfn(b, 'attend_all', '모든 회의에 갈 수 있을까', 'meetings',
    r'''
오늘 초대받은 회의가 `meetings` 에 `[시작, 끝]` 으로 섞여 있습니다. 한 번에 하나만 갈 수 있고, 한 회의가 끝난 시각에 바로 다음 회의가 시작하는 것은 괜찮습니다.

**모두 갈 수 있으면** `True`, 겹치는 회의가 있으면 `False` 를 반환하세요.
''', r'''
0 ≤ `meetings` 의 길이 ≤ 50,000
0 ≤ 시작 < 끝 ≤ 10^9
''',
    [([[9, 10], [13, 15], [10, 12]],),
     ([[1, 5], [8, 9], [4, 6]],)],
    ['9~10, 10~12, 13~15 로 이어져 `True` 입니다.',
     '1~5 가 끝나기 전에 4~6 이 시작해 `False` 입니다.'],
    '모든 두 회의를 견줄 필요가 없습니다. 시작 순서로 세우면, 겹치는 회의가 하나라도 있으면 **바로 이웃한 두 회의** 가운데에도 겹치는 것이 있습니다. 그러니 앞 회의의 끝과 다음 회의의 시작만 보면 됩니다.',
    r'''
def solution(meetings):
    order = sorted(meetings)                # 시작이 이른 것부터
    for i in range(1, len(order)):
        #< 앞 회의가 끝나기 전에 시작하면 False 를 반환하기 | pass
        if order[i][0] < order[i - 1][1]:
            return False
        #>
    return True
''', r'''
정렬이 O(n log n), 견주기는 O(n). 모든 쌍을 보면 12억 쌍이다
정렬은 "볼 필요 없는 쌍" 을 없애 준다. 구간 문제의 대부분이 정렬 한 줄로 시작하는 까닭이다
''',
    r'''
def args(r):
    out = [([],), ([[1, 2]],), ([[2, 3], [1, 2]],), ([[1, 9], [2, 3]],), ([[1, 2], [1, 2]],)]
    for n in (4, 8, 30, 200):
        p = sorted(r.sample(range(n * 9), 2 * n)); s = [[p[2 * i], p[2 * i + 1]] for i in range(n)]; r.shuffle(s)
        bad = [x[:] for x in s]; i = r.randrange(n); bad[i][1] += n; out += [(s,), (bad,)]
    return out
''', r'''
def slow(m):
    for i in range(len(m)):
        for j in range(i):
            if m[i][0] < m[j][1] and m[j][0] < m[i][1]: return False
    return True
''')

jfn(b, 'relay_reach', '중계기를 이어 끝까지 닿을까', 'power',
    r'''
중계기가 한 줄로 서 있습니다. 신호를 받은 중계기 i 는 오른쪽으로 많아야 `power[i]` 칸 떨어진 중계기까지 신호를 보냅니다. 처음에는 0 번만 신호를 갖고 있습니다.

신호가 닿는 **가장 먼 중계기의 번호**를 반환하세요.
''', r'''
1 ≤ `power` 의 길이 ≤ 100,000
0 ≤ `power[i]` ≤ 100,000
''',
    [([2, 0, 1, 0, 3],),
     ([2, 3, 1, 1, 4],)],
    ['0 이 2 까지, 2 가 3 까지 보내고 3 은 보내지 못해 `3` 에서 멈춥니다.',
     '0 이 1 로, 1 이 4 로 보내 마지막 `4` 까지 닿습니다.'],
    '어떤 길로 왔는지는 중요하지 않습니다. **지금까지 닿는 가장 먼 자리** `far` 하나만 기억하세요. i 가 far 안에 있으면 신호를 받은 것이니 far 를 `i + power[i]` 로 늘려 봅니다. i 가 far 를 넘으면 거기까지는 신호가 오지 않습니다.',
    r'''
def solution(power):
    far = 0                                 # 지금까지 신호가 닿는 가장 먼 자리
    for i, p in enumerate(power):
        if i > far:                         # 여기까지는 신호가 오지 않는다
            break
        #< i 에서 닿는 곳까지 far 를 늘리기 | pass
        far = max(far, i + p)
        #>
    return min(far, len(power) - 1)
''', r'''
O(n). 갈 수 있는 모든 길을 따라가면 지수로 늘어난다
닿는 자리는 늘 0 ~ far 로 이어져 있어 수 하나로 충분하다. 상태를 줄일 수 있는 까닭을 찾는 것이 탐욕의 핵심이다
''',
    r'''
def args(r): return [([0],), ([0, 5],), ([1, 1, 0, 9],), ([9, 0, 0],)] + [([r.randint(0, h) for _ in range(n)],) for n, h in ((6, 2), (10, 2), (15, 3), (60, 3), (200, 5), (30, 9))]
''', r'''
def slow(p):
    ok = [i == 0 for i in range(len(p))]
    for i in range(len(p)):
        if ok[i]:
            for j in range(i + 1, min(len(p), i + p[i] + 1)): ok[j] = True
    return max(i for i in range(len(p)) if ok[i])
''', r'''
def big_args(r): return ([50000] * 50000 + [49999 - i for i in range(50000)],)
''')

b.choice('생각해 보기: 우리나라 동전에서는 되는데',
         '거스름돈은 큰 동전부터 내면 동전 수가 가장 적습니다. 500, 100, 50, 10원에서는 늘 맞습니다. 여기에 **400원 동전**이 새로 나오면 800원을 거슬러 줄 때 어떻게 될까요?',
         '큰 것부터 내면 500 + 100 + 100 + 100 입니다. 더 적게 낼 수 있나요?',
         ['4개를 내지만 2개면 된다', '여전히 가장 적은 4개다', '3개를 내지만 2개면 된다', '큰 것부터 내면 거스르지 못한다'], 0,
         '400원 둘이면 됩니다. 원래는 큰 동전이 늘 작은 동전의 **배수**라, 작은 것 여럿은 큰 것 하나로 바꾸는 편이 언제나 나았습니다. 400원이 그 약속을 깼습니다. 코드는 한 글자도 바꾸지 않았는데 **자료가 바뀌어** 틀리게 된 것입니다. 탐욕으로 짠 코드에는 무엇을 믿고 있는지 적어 두세요. 이 동전으로는 동적 계획법을 써야 합니다.')

if __name__ == '__main__':
    preview(b)
