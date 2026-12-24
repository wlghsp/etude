import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1800: 알고리즘 단원 220(어려운 문제·근사) 대표 유형. 1779 뒤, 1770 앞.
b = SetBuilder(1800, '어려운 문제 대표 유형: 모두 맞는 설정 찾기, 가장 적은 시간대, 서버에 나눠 싣기, 빌릴까 살까',
               '빠른 풀이가 알려지지 않은 문제를 만났을 때 하는 일을 연습합니다. 막힌 길을 일찍 접어 찾고, 작은 크기에서 정확히 풀고, 간단한 규칙으로 가까운 답을 내고, 앞날을 모른 채 손해를 묶어 둡니다.',
               'linux', '알고리즘', 220, 220, '⛰️',
               [{"title": "Wikipedia: NP-hardness", "url": "https://en.wikipedia.org/wiki/NP-hardness"},
                {"title": "Wikipedia: Ski rental problem", "url": "https://en.wikipedia.org/wiki/Ski_rental_problem"}], 1800)
b.use_case = '정확한 답을 빨리 구할 수 없는 배치와 일정 문제에서, 어디까지 정확히 풀고 어디부터 어림할지 정할 수 있어요.'

b.choice('확인은 쉬운데 찾기는 어려운',
         '스도쿠를 다 채운 답을 받으면 **맞는지 확인**하는 데 몇 초면 됩니다. 이 사실에서 알 수 있는 것은 무엇일까요?',
         '확인하는 데 걸리는 시간과 찾는 데 걸리는 시간은 같은 것인가요?',
         ['찾기도 쉬운지는 여전히 알 수 없다', '찾는 것도 몇 초면 할 수 있다', '찾는 방법은 절대로 있을 수 없다', '답이 하나뿐이라는 것을 알 수 있다'], 0,
         '확인이 빠른 문제를 NP 라고 부르고, 그런 문제는 모두 찾기도 빠른지(P = NP)는 **아직 아무도 모릅니다**. NP 는 "못 푸는 문제" 라는 뜻이 아닙니다. 이 차이는 쓸모도 있습니다. 비밀번호 해시나 전자 서명은 확인은 쉽고 찾기는 어렵다는 점에 기대어 있습니다. 어려운 일을 맡기고 결과만 검사할 수 있다는 뜻이기도 합니다.')

jfn(b, 'find_settings', '규칙을 모두 지키는 설정이 있는가', 'n, rules',
    r'''
켜고 끌 수 있는 기능이 1 번부터 `n` 번까지 있습니다. `rules` 의 규칙 하나는 번호의 목록이고, **그중 하나라도 맞으면** 지켜집니다. 양수 3 은 "3 번이 켜져 있다", 음수 -3 은 "3 번이 꺼져 있다" 입니다.

모든 규칙을 지키는 설정이 있으면 `True`, 없으면 `False` 를 반환하세요.
''', r'''
1 ≤ `n` ≤ 40, 0 ≤ `rules` 의 길이 ≤ 200
규칙 하나는 1 ~ 3개의 번호
''',
    [(3, [[1, 2], [-1, 3], [-3]]),
     (2, [[1, 2], [1, -2], [-1]])],
    ['3 은 꺼야 하고, 그러면 1 도 꺼야 하고, 그러면 2 를 켜야 합니다. 그렇게 하면 모두 지켜집니다.',
     '1 은 꺼야 합니다. 그러면 첫 규칙은 2 를 켜라 하고 둘째는 끄라 해서 안 됩니다.'],
    '아무 번호나 정해 보는 대신 **아직 정하지 않은 번호가 하나만 남은 규칙**부터 보세요. 그 규칙은 선택의 여지가 없습니다. 여지가 없는 것을 모두 정하고 나서, 가장 짧은 규칙의 번호 하나를 골라 두 가지로 갈라집니다. 정할 때마다 지켜진 규칙은 지우고, 틀린 번호는 규칙에서 뺍니다. 빈 규칙이 생기면 막힌 것입니다.',
    r'''
def solution(n, rules):
    def choose(rules, x):                   # x 를 맞다고 정한 뒤 남는 규칙. 막히면 None
        rest = []
        for rule in rules:
            if x in rule:
                continue                    # 지켜졌다
            rule = [y for y in rule if y != -x]
            if not rule:
                return None
            rest.append(rule)
        return rest

    def possible(rules):
        if rules is None:
            return False
        if not rules:
            return True
        shortest = min(rules, key=len)
        x = shortest[0]
        if len(shortest) == 1:              # 선택의 여지가 없다
            return possible(choose(rules, x))
        return possible(choose(rules, x)) or possible(choose(rules, -x))

    return possible(rules)
''', r'''
가장 나쁜 경우는 여전히 2^n 이지만, 여지가 없는 것을 먼저 정하면 대부분 훨씬 일찍 끝난다
패키지 관리자가 버전 조건을 맞출 때도 이런 문제(SAT)로 바꿔 푼다
''',
    r'''
def mk(r, n, m): return (n, [[x * r.choice([1, -1]) for x in r.sample(range(1, n + 1), min(n, r.randint(2, 3)))] for _ in range(m)])
def args(r): return [(1, []), (1, [[1], [-1]]), (3, [[1, -1], [-2]])] + [mk(r, n, m) for n, m in ((3, 6), (3, 9), (4, 10), (4, 16), (6, 20), (6, 26), (8, 24), (9, 36), (10, 34))]
''', r'''
def slow(n, rules):
    for m in range(1 << n):
        if all(any((m >> abs(x) - 1 & 1) == (x > 0) for x in rule) for rule in rules): return True
    return False
''', r'''
def big_args(r):
    # 이어진 규칙이라 첫 번호를 정하면 끝까지 정해지고, 마지막에 막힌다
    n = 40; return (n, [[1, 2]] + [[-i, i + 1] for i in range(1, n)] + [[-n, -1], [-n, 1, -2], [-(n - 1), -n]])
''')

jfn(b, 'fewest_windows', '겹치지 않게 나누는 가장 적은 시간대', 'n, conflicts',
    r'''
점검 `n` 개가 있고, `conflicts` 의 `[a, b]` 는 같은 시간대에 할 수 없는 두 점검입니다. 점검마다 시간대를 하나씩 정합니다.

필요한 시간대의 **가장 적은 수**를 반환하세요. 번호는 0 부터입니다.
''', r'''
1 ≤ `n` ≤ 13
0 ≤ `conflicts` 의 길이 ≤ 78
''',
    [(5, [[0, 1], [1, 2], [2, 3], [3, 4], [4, 0]]),
     (3, [])],
    ['다섯이 고리로 이어져 둘로 번갈아 나눌 수 없습니다. 하나를 따로 빼 `3` 입니다.',
     '부딪히는 것이 없어 `1` 이면 됩니다.'],
    '점검을 비트마스크로 적고, 묶음 `mask` 에 필요한 가장 적은 수를 `best[mask]` 로 두세요. mask 에서 **서로 부딪히지 않는 묶음** sub 하나를 같은 시간대로 떼어 내면 `best[mask ^ sub] + 1` 입니다. 부분 묶음은 `sub = (sub - 1) & mask` 로 차례로 볼 수 있습니다.',
    r'''
def solution(n, conflicts):
    near = [0] * n
    for a, b in conflicts:
        near[a] |= 1 << b
        near[b] |= 1 << a

    free = [True] * (1 << n)                # free[mask]: 서로 부딪히지 않는가
    for mask in range(1, 1 << n):
        i = mask.bit_length() - 1
        rest = mask ^ (1 << i)
        free[mask] = free[rest] and not near[i] & rest

    best = [0] + [n] * ((1 << n) - 1)
    for mask in range(1, 1 << n):
        first = mask & -mask                # 가장 낮은 점검은 어느 묶음에든 들어가야 한다
        rest = mask ^ first
        sub = rest
        while True:
            if free[sub | first]:
                best[mask] = min(best[mask], best[rest ^ sub] + 1)
            if sub == 0:
                break
            sub = (sub - 1) & rest
    return best[-1]
''', r'''
묶음마다 부분 묶음을 보면 모두 3^n 이고, 가장 낮은 것을 고정해 더 줄였다. n = 13 이면 약 80만 번이다
n 이 크면 정확한 답을 포기하고, 부딪히는 것이 많은 점검부터 가능한 가장 빠른 시간대에 넣는 방법을 쓴다
''',
    r'''
def args(r): return [(1, []), (2, [[0, 1]]), (4, [[a, b] for a in range(4) for b in range(a)])] + [(n, [[a, b] for a in range(n) for b in range(a) if r.random() < q]) for n, q in ((5, .5), (6, .3), (7, .6), (8, .4), (8, .8), (9, .5), (9, .2))]
''', r'''
def slow(n, cs):
    def go(i, color, used):
        if i == n: return used
        return min(go(i + 1, color + [c], max(used, c + 1)) for c in range(used + 1) if all(not (a == i and b < i and color[b] == c or b == i and a < i and color[a] == c) for a, b in cs))
    return go(0, [], 0)
''')

b.choice('모두 맞는 답과 충분히 좋은 답',
         '차량 100대의 배송 순서를 정합니다. 정확히 가장 짧은 길은 며칠이 걸려도 못 구할 수 있고, 1초 만에 구한 길은 가장 짧은 길보다 **5% 쯤** 깁니다. 실제로 지도의 거리와 교통 상황에는 10% 넘는 오차가 있습니다. 어떻게 하는 것이 좋을까요?',
         '입력이 10% 틀린데 그 입력의 완벽한 답을 구하면 무엇을 얻나요?',
         ['1초 만에 구한 길을 쓴다', '며칠이 걸려도 정확한 길을 구한다', '배송 차량의 수를 먼저 줄인다', '두 길을 하루씩 번갈아 쓴다'], 0,
         '입력의 오차보다 작은 차이를 줄이는 것은 뜻이 없습니다. 오히려 교통이 바뀔 때마다 **다시 1초 만에** 구하는 편이 훨씬 낫습니다. 어려운 문제를 만났을 때 먼저 물을 것은 "얼마나 정확해야 하나, 얼마나 자주 다시 구해야 하나" 입니다. 다만 얼마나 나쁠 수 있는지는 알고 써야 합니다. 그래서 근사 알고리즘은 "아무리 나빠도 두 배 이하" 같은 보장을 함께 밝힙니다.')

jfn(b, 'load_servers', '큰 것부터 한가한 서버에', 'jobs, servers',
    r'''
작업 시간이 `jobs` 에 있고 서버 `servers` 대에 나눠 맡깁니다. 가장 늦게 끝나는 서버의 시간을 줄이는 것은 어려운 문제라, 이런 규칙을 씁니다.

- **시간이 긴 작업부터** 하나씩, 지금까지 맡은 시간이 **가장 적은 서버**에 준다

`[이 규칙으로 가장 늦게 끝나는 시간, 아무리 잘해도 이보다 빠를 수 없는 시간]` 을 반환하세요. 두 번째 값은 "가장 긴 작업 하나" 와 "모든 시간을 서버 수로 고르게 나눈 값(올림)" 중 큰 것입니다.
''', r'''
1 ≤ `jobs` 의 길이 ≤ 100,000, 1 ≤ `servers` ≤ 10,000
1 ≤ 작업 시간 ≤ 1,000,000
''',
    [([3, 3, 2, 2, 2], 2),
     ([9, 1], 3)],
    ['3, 3 을 나눠 주고 2, 2 를 더해 5, 5, 마지막 2 를 얹어 7 입니다. 고르게 나누면 12 / 2 = 6 이라 `[7, 6]` 입니다. 실제로 3 + 3, 2 + 2 + 2 로 6 이 됩니다.',
     '가장 긴 9 가 그대로 답이고 그보다 빠를 수 없어 `[9, 9]` 입니다.'],
    '작업을 큰 것부터 정렬하고, 서버의 맡은 시간을 최소 힙에 두세요. 가장 적은 것을 꺼내 더하고 다시 넣습니다. 두 번째 값이 있으면 정답을 몰라도 **내 답이 얼마나 나쁜지의 한계**를 알 수 있습니다.',
    r'''
def solution(jobs, servers):
    loads = [0] * servers
    for t in sorted(jobs, reverse=True):
        heapreplace(loads, loads[0] + t)    # 가장 한가한 서버에 준다
    least = max(max(jobs), (sum(jobs) + servers - 1) // servers)
    return [max(loads), least]
''', r'''
O(n log n). 이 규칙의 답은 가장 좋은 답의 4/3 배를 넘지 않는다는 것이 증명되어 있다
첫 값과 둘째 값이 같으면, 가장 좋은 답을 찾은 것이 확실하다
''',
    r'''
def args(r): return [([5], 1), ([1, 1, 1], 2), ([7, 6, 5, 4, 3, 3], 3)] + [([r.randint(1, h) for _ in range(n)], k) for n, k, h in ((6, 2, 9), (9, 3, 20), (30, 4, 9), (100, 7, 100), (5, 9, 9))]
''', r'''
def slow(j, k):
    load = [0] * k; longest = max(j); j = j[:]
    while j:
        m = 0
        for i in range(len(j)):
            if j[i] > j[m]: m = i
        t = j.pop(m); s = 0
        for i in range(k):
            if load[i] < load[s]: s = i
        load[s] += t
    a = max(load); b = 0
    while b * k < sum(load): b += 1
    return [a, max(b, longest)]
''', r'''
def big_args(r): return ([r.randint(1, 1000000) for _ in range(100000)], 10000)
''')

jfn(b, 'rent_or_buy', '앞날을 모르고 빌릴까 살까', 'price, seasons',
    r'''
장비를 하루 1만 원에 빌리거나 `price` 만 원에 살 수 있습니다. 사고 나면 더 내지 않습니다. 며칠 쓸지는 **미리 알 수 없습니다**. 그래서 이런 규칙을 씁니다.

- `price - 1` 일까지는 빌리고, 그날을 넘겨 더 쓰게 되면 `price` 일째 아침에 산다

`seasons` 에는 나중에 알게 된 실제 사용 날수들이 있습니다. 장비는 철마다 새로 정합니다. `[이 규칙으로 낸 돈의 합, 날수를 미리 알았다면 낼 가장 적은 돈의 합]` 을 만 원 단위로 반환하세요.
''', r'''
1 ≤ `price` ≤ 1,000,000
0 ≤ `seasons` 의 길이 ≤ 100,000, 0 ≤ 날수 ≤ 10^9
''',
    [(5, [3, 4, 5, 100]),
     (1, [0, 9])],
    ['- 3일: 3 과 3\n- 4일: 4 와 4\n- 5일: 4일 빌리고 사서 9, 알았다면 5\n- 100일: 9, 알았다면 5\n\n합은 `[25, 17]` 입니다.',
     '0일이면 0, 9일이면 첫날 바로 사서 1 이라 `[1, 1]` 입니다.'],
    '날수 d 가 price 보다 작으면 빌린 값 d 만 냅니다. price 이상이면 `(price - 1) + price` 를 냅니다. 미리 알았다면 `min(d, price)` 입니다. 하루씩 세지 않아도 됩니다. 두 합의 비가 얼마까지 커질 수 있는지도 생각해 보세요.',
    r'''
def solution(price, seasons):
    paid = sum(d if d < price else 2 * price - 1 for d in seasons)
    known = sum(min(d, price) for d in seasons)
    return [paid, known]
''', r'''
앞날을 아는 사람보다 두 배 넘게 내는 일은 절대 없다. 빌린 돈이 살 돈만큼 쌓였을 때 사기 때문이다
연결을 얼마나 기다렸다 끊을지, 데이터를 언제 다른 곳에 옮길지 정하는 데도 같은 생각을 쓴다
''',
    r'''
def args(r): return [(1, []), (3, [0, 1, 2, 3, 4]), (10, [9]), (10, [10])] + [(r.randint(1, 30), [r.randint(0, 60) for _ in range(20)]) for _ in range(5)]
''', r'''
def slow(p, s):
    a = b = 0
    for d in s:
        own = False
        for day in range(1, d + 1):
            if own: continue
            if day >= p: a += p; own = True
            else: a += 1
        b += d if d < p else p
    return [a, b]
''', r'''
def big_args(r): return (1000000, [r.randint(900000, 10 ** 9) for _ in range(100000)])
''')

b.choice('그 규칙에서 사는 날을 늦추면',
         '빌릴까 살까 문제에서 살 값이 10만 원일 때, 규칙을 바꿔 **30일까지 빌리고** 31일째에 산다고 합시다. 가장 운이 나쁘면 앞날을 아는 사람의 몇 배를 낼까요?',
         '운이 가장 나쁜 것은 사자마자 더 쓸 일이 없어지는 경우입니다.',
         ['4배', '2배', '3배', '10배'], 0,
         '30일 빌린 30만 원에 사는 10만 원을 더해 40만 원을 내는데, 알았다면 첫날 사서 10만 원입니다. 반대로 첫날 바로 사면 하루만 쓰고 끝났을 때 10배를 냅니다. 너무 일찍도 늦지도 않은, **빌린 값이 살 값과 같아지는 때**가 최악을 가장 작게 만듭니다. 앞날을 모를 때 평균이 아니라 최악을 묶어 두는 이런 방법을 온라인 알고리즘이라고 합니다.')

if __name__ == '__main__':
    preview(b)
