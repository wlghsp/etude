import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1913: 알고리즘 단원 241(섞어 풀기) 4.
# 겹침 확인: 1314(가장 먼 두 장비)·1180(아래에 매달린 수)은 트리를 한 번 훑지만, 여기의 거리 합은 위로 한 번 아래로 한 번 훑는다. 1799(양 끝에서 번갈아)는 두 사람의 게임이라 다르다.
b = SetBuilder(1913, '섞어 풀기 4: 양 끝에서 가져가기, 모든 거점까지의 거리, 주사위의 합',
               '방법을 알려 주지 않는 문제 세 개입니다. 직접 구하려는 것보다 나머지를 구하는 편이 쉬운지, 바로 옆의 답을 조금 고쳐 쓸 수 있는지 살펴보세요.',
               'linux', '알고리즘', 241, 403, '🎲',
               [{"title": "Python wiki: TimeComplexity", "url": "https://wiki.python.org/moin/TimeComplexity"}], 1913)
b.use_case = '구하라는 것을 그대로 구하지 않고 반대쪽이나 이웃한 답에서 끌어내는 눈이 생겨요.'

jfn(b, 'take_from_ends', '양 끝에서만 가져가기', 'boxes, k',
    r'''
상자가 한 줄로 있고 무게가 `boxes` 에 있습니다. 한 번에 **왼쪽 끝이나 오른쪽 끝**의 상자 하나를 가져갑니다. 정확히 `k` 번 가져갈 때, 가져간 상자의 **무게 합의 최댓값**을 반환하세요.
''', r'''
1 ≤ `boxes` 의 길이 ≤ 200,000, 0 ≤ `k` ≤ `boxes` 의 길이
0 ≤ 무게 ≤ 10,000
''',
    [([4, 1, 9, 2, 6, 3], 3), ([1, 100, 1], 1), ([5, 5], 2)],
    ['왼쪽에서 4, 1, 9 를 가져가면 `14` 입니다. 왼쪽 4 와 오른쪽 3, 6 은 13 입니다.', '가운데 100 은 한 번에 가져갈 수 없어 `1` 입니다.', '모두 가져가 `10` 입니다.'],
    '매번 큰 쪽을 가져가면 틀립니다. 그런데 순서를 잊고 **끝났을 때 남은 상자들**을 보세요. 남은 것은 어떤 모양이고 몇 개인가요? 가져간 것이 가장 무거우려면 남은 것은 어떠해야 하나요?',
    r'''
def solution(boxes, k):
    keep = len(boxes) - k                   # 남는 상자는 언제나 이어진 keep 개다
    window = sum(boxes[:keep])
    lightest = window
    for i in range(keep, len(boxes)):
        window += boxes[i] - boxes[i - keep]
        lightest = min(lightest, window)
    return sum(boxes) - lightest
''', r'''
O(n). 가져가는 순서를 모두 시험하면 2^k 가지다
순서는 합을 바꾸지 않으니 왼쪽에서 i 개, 오른쪽에서 k - i 개를 가져가는 k + 1 가지만 보면 된다. 다만 가지마다 k 개를 새로 더하면 O(k²) 다
양 끝에서 떼어 내는 문제는 "가운데에 무엇이 남나" 로 뒤집으면 이어진 구간의 문제가 된다
''',
    r'''
def args(r):
    out = [([7], 0), ([7], 1), ([0, 0, 0], 2), ([9, 1, 1, 9], 2), ([1, 2, 3], 3)]
    for _ in range(15):
        n = r.randint(2, 12)
        out.append(([r.randint(0, 20) for _ in range(n)], r.randint(0, n)))
    return out
''', r'''
def slow(boxes, k):
    n = len(boxes)
    return max(sum(boxes[:left]) + sum(boxes[n - (k - left):]) for left in range(k + 1))
''', r'''
def big_args(r): return ([r.randint(0, 10000) for _ in range(200000)], 100000)
''')

jfn(b, 'total_distances', '거점마다 모두까지의 거리', 'n, links',
    r'''
거점 `0` ~ `n - 1` 이 링크 n - 1 개로 **모두 이어져** 있습니다. `links` 의 `[a, b]` 는 두 거점을 잇는 링크이고, 두 거점 사이의 거리는 지나는 링크의 수입니다. 두 거점 사이의 길은 하나뿐입니다.

거점마다 **나머지 모든 거점까지의 거리를 더한 값**을 구해 번호순으로 반환하세요.
''', r'''
1 ≤ `n` ≤ 60,000
링크가 한 줄로 길게 이어질 수 있습니다
''',
    [(4, [[0, 1], [1, 2], [1, 3]]), (1, [])],
    ['- 거점 0: 1 + 2 + 2 = 5\n- 거점 1: 1 + 1 + 1 = 3\n- 거점 2: 2 + 1 + 2 = 5\n- 거점 3: 2 + 1 + 2 = 5\n\n`[5, 3, 5, 5]` 입니다.', '혼자라 `[0]` 입니다.'],
    '거점마다 처음부터 훑으면 O(n²) 입니다. 거점 a 의 답을 알 때 바로 옆 거점 b 로 **한 칸 옮기면** 답이 어떻게 달라지는지 적어 보세요. b 쪽에 있는 거점들은 한 칸씩 가까워지고, 나머지는 한 칸씩 멀어집니다. b 쪽에 몇 개가 있는지만 알면 됩니다.',
    r'''
def solution(n, links):
    near = [[] for _ in range(n)]
    for a, b in links:
        near[a].append(b)
        near[b].append(a)
    parent, order = [-1] * n, [0]
    for u in order:                         # 0 번을 뿌리로 훑으며 순서를 적는다
        for v in near[u]:
            if v != parent[u]:
                parent[v] = u
                order.append(v)
    size, total = [1] * n, [0] * n
    for v in reversed(order[1:]):           # 아래에서 위로: 매달린 수와, 뿌리에서의 거리 합
        size[parent[v]] += size[v]
        total[0] += size[v]                 # v 위의 링크는 v 아래의 모두가 한 번씩 지난다
    for v in order[1:]:                     # 위에서 아래로: 한 칸 옮기며 고친다
        total[v] = total[parent[v]] - size[v] + (n - size[v])
    return total
''', r'''
두 번 훑어 O(n). 거점마다 따로 훑으면 60,000 x 60,000 = 36억이다
뿌리의 답만 제대로 구하면 나머지는 옆 거점의 답을 고쳐 얻는다. 기준을 옮겨 가며 답을 고치는 이 방법을 리루팅이라 한다
링크가 한 줄로 길 수 있어 재귀 대신 순서를 적은 리스트를 앞뒤로 훑었다
''',
    r'''
def args(r):
    out = [(2, [[1, 0]]), (3, [[0, 1], [1, 2]]), (5, [[4, 0], [4, 1], [4, 2], [4, 3]])]
    out.append((1300, [[i, i + 1] for i in range(1299)]))
    for _ in range(16):
        n = r.randint(2, 20); p = list(range(n)); r.shuffle(p)
        es = [[p[i], p[r.randint(max(0, i - r.choice([1, 3, 20])), i - 1)]] for i in range(1, n)]
        r.shuffle(es); out.append((n, es))
    return out
''', r'''
def slow(n, links):
    near = [[] for _ in range(n)]
    for a, b in links: near[a].append(b); near[b].append(a)
    out = []
    for s in range(n):
        d = [-1] * n; d[s] = 0; q = [s]
        for u in q:
            for v in near[u]:
                if d[v] < 0: d[v] = d[u] + 1; q.append(v)
        out.append(sum(d))
    return out
''', r'''
def big_args(r):
    n = 60000; p = list(range(n)); r.shuffle(p)
    return (n, [[p[i], p[i - r.randint(1, min(i, 3))]] for i in range(1, n)])
''')

jfn(b, 'dice_ways', '주사위 여러 개의 합', 'count, faces, target',
    r'''
면이 `faces` 개인 주사위(1 부터 `faces` 까지 적힘)를 `count` 개 던집니다. 주사위는 서로 구분합니다. 나온 수의 합이 **정확히 `target`** 이 되는 경우가 몇 가지인지 1,000,000,007 로 나눈 나머지로 반환하세요.
''', r'''
1 ≤ `count` ≤ 100
1 ≤ `faces` ≤ 1,000
0 ≤ `target` ≤ 5,000
''',
    [(2, 6, 9), (3, 2, 7), (1, 6, 6)],
    ['(3, 6), (4, 5), (5, 4), (6, 3) 으로 `4` 가지입니다.', '세 개의 합은 많아야 6 이라 `0` 입니다.', '6 하나로 `1` 가지입니다.'],
    '"주사위 i 개로 합 s 를 만드는 가짓수" 의 표를 채우면 됩니다. 칸마다 마지막 주사위의 수 1 ~ `faces` 를 모두 더하면 100 × 5,000 × 1,000 = 5억 번입니다. s 의 칸과 s + 1 의 칸이 더하는 것들을 나란히 적어 보면 **거의 같습니다**. 무엇이 하나 들어오고 무엇이 하나 나가나요?',
    r'''
def solution(count, faces, target):
    MOD = 1_000_000_007
    ways = [1] + [0] * target               # 주사위 0개: 합 0 이 한 가지
    for _ in range(count):
        after = [0] * (target + 1)
        window = 0                          # ways[s - faces] ~ ways[s - 1] 의 합
        for s in range(1, target + 1):
            window += ways[s - 1]
            if s - faces - 1 >= 0:
                window -= ways[s - faces - 1]
            after[s] = window % MOD
        ways = after
    return ways[target]
''', r'''
O(count x target). 면의 수가 사라졌다. 칸마다 다 더하면 O(count x target x faces) 다
이웃한 칸이 거의 같은 것을 더하고 있으면 앞 칸의 답을 고쳐 쓴다. 누적합으로 구해도 같다
모든 경우의 수 faces^count 로 나누면 그 합이 나올 확률이 된다
''',
    r'''
def args(r):
    out = [(1, 1, 1), (1, 1, 0), (2, 1, 2), (1, 5, 6), (4, 3, 0), (5, 1000, 5), (90, 2, 135)]
    for _ in range(13):
        c, f = r.randint(1, 5), r.randint(1, 7)
        out.append((c, f, r.randint(max(0, c - 1), c * f + 1)))
    return out
''', r'''
def slow(count, faces, target):
    if count == 90:
        from math import comb
        return comb(90, 45) % (10 ** 9 + 7)
    from itertools import product
    return sum(sum(p) == target for p in product(range(1, min(faces, target) + 1), repeat=count)) % (10 ** 9 + 7)
''', r'''
def big_args(r): return (100, 997, 5000)
''')

b.choice('매번 큰 쪽을 가져가면',
         '양 끝에서 2번 가져가는 문제를 "두 끝 중 **더 무거운 쪽**을 가져간다" 로 풀었습니다. 다음 중 이 방법이 **틀리는** 입력은 무엇인가요?',
         '두 끝은 비슷한데 한쪽 끝 바로 안에 아주 무거운 상자가 숨어 있는 경우를 찾아보세요.',
         ['[2, 9, 1, 1, 3]', '[3, 9, 1, 1, 2]', '[9, 1, 1, 1, 9]', '[5, 4, 3, 2, 1]'], 0,
         '[2, 9, 1, 1, 3] 에서는 처음에 3, 다음에는 2 와 1 중 2 를 가져가 5 입니다. 왼쪽에서 둘을 가져가면 2 + 9 = **11** 입니다. [3, 9, 1, 1, 2] 는 3 을 가져가면 9 가 드러나 12 로 맞습니다. '
         '눈앞의 것만 보는 규칙은 **지금의 선택이 다음에 무엇을 드러내는지** 모릅니다. 반례를 찾을 때는 좋은 것을 나쁜 것 바로 뒤에 숨겨 보세요.')

b.choice('한 칸 옮기면 얼마나 달라질까',
         '거점이 모두 10곳인 나무 모양의 망이 있습니다. 거점 a 에서 모두까지의 거리 합은 25 입니다. a 바로 옆의 거점 b 로 옮기면, **b 쪽에는 b 를 포함해 7곳**이 있습니다. b 에서의 거리 합은 얼마인가요?',
         '7곳은 한 칸씩 가까워지고, 나머지 3곳은 한 칸씩 멀어집니다.',
         ['21', '18', '28', '29'], 0,
         '25 - 7 + 3 = **21** 입니다. 거리를 하나도 다시 재지 않았습니다. 거꾸로 b 쪽이 5곳보다 적으면 옮길수록 나빠집니다. 그래서 거리 합이 가장 작은 거점은 **어느 쪽으로 옮겨도 절반을 넘지 않는 곳**입니다. 서버를 어디에 둘지 정하는 문제의 답이기도 합니다. '
         '"모든 자리에서의 답" 을 묻는 문제를 만나면, 한 자리의 답에서 옆 자리의 답으로 가는 식이 있는지 먼저 찾아보세요.')

if __name__ == '__main__':
    preview(b)
