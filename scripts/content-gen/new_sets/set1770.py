import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_kit import lab
# 세트 1770: 알고리즘 단원 220(어려운 문제와 알고리즘 설계) 코드 편집기 실습 3개. 이론은 1336.
# 겹침: 1181 cover_ops(구간 덮기, 탐욕이 최적)·vm_pack(빈 패킹 규칙 흉내)과 달리 best_miss 의 LRU 절반은 1169 lru_sim 과 겹치지만 핵심은 벨라디다. 최적을 구하기 어려운 문제를 정확히/근사로 푸는 두 길과, 미래를 알 때의 최선을 다룬다.
b = SetBuilder(1770, '어려운 문제 다루기: 가지치기로 정확히, 탐욕으로 근사하기, 미래를 알 때의 최선',
               '편집기에 파이썬 코드를 써서 빠른 풀이가 알려져 있지 않은 문제를 다루는 세 가지 길을 걸어 봅니다. 갈래를 잘 골라 감시 장비의 최소 대수를 정확히 구하고, 규칙 고르기를 탐욕으로 근사하고, 캐시 정책을 미래를 다 알 때의 최선과 견줍니다. 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 220, 220, '🏔️',
               [{"title": "Wikipedia: Vertex cover", "url": "https://en.wikipedia.org/wiki/Vertex_cover"},
                {"title": "Wikipedia: Set cover problem", "url": "https://en.wikipedia.org/wiki/Set_cover_problem"},
                {"title": "Wikipedia: Cache replacement policies", "url": "https://en.wikipedia.org/wiki/Cache_replacement_policies"}], 1770)
b.use_case = '최적의 답을 구하기 어려운 문제에서, 작으면 정확히 풀고 크면 근사하고, 지금 방법이 최선과 얼마나 먼지 재 볼 수 있어요.'
b.advanced = True

lab(b, chk, 'watch_min', '모든 회선을 지켜보는 최소 장비 수',
    '장비 n 대(n ≤ 60)와 회선 m 개가 있습니다. 감시 프로그램을 깐 장비는 자기에게 이어진 회선을 모두 지켜봅니다. 모든 회선의 **적어도 한쪽 끝**에 감시 프로그램이 있도록 할 때, 깔아야 하는 최소 장비 수를 구하세요.\n\n'
    '이 문제(꼭짓점 덮개)는 NP-난해라 모든 입력에서 빠른 풀이는 알려져 있지 않습니다. 장비가 적고 회선이 장비마다 몇 개뿐일 때를 노립니다. 입력 첫 줄은 `n m`, 다음 m 줄은 `a b`(a ≠ b, 같은 회선이 또 나올 수 있음)입니다. 최소 대수를 출력하세요.'
    '\n\n입력 크기: m ≤ 100',
    '이웃이 **가장 많은** 장비 v 를 고르면 길은 둘뿐입니다. v 에 깔거나, 안 깔면 v 의 이웃 **모두**에 깔아야 합니다. 둘째 길은 한 번에 여러 대가 정해져 금방 끝납니다. 모든 장비의 이웃이 하나 이하가 되면 남은 회선 수가 곧 답입니다. 지금까지 찾은 가장 좋은 답 이상이 되면 그 길은 버리세요. 이웃을 비트로 적으면 빠릅니다.',
    r'''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, m = data[0], data[1]
    near = [0] * n                             # 이웃을 비트로
    for k in range(2, 2 + 2 * m, 2):
        a, b = data[k] - 1, data[k + 1] - 1
        near[a] |= 1 << b
        near[b] |= 1 << a
    best = n

    def go(alive, used):                       # alive: 아직 정하지 않은 장비
        nonlocal best
        top, pick, total = 0, -1, 0
        rest = alive
        while rest:
            low = rest & -rest
            v = low.bit_length() - 1
            rest ^= low
            d = bin(near[v] & alive).count('1')
            total += d
            if d == 1 and top <= 1:
                top, pick = 1, v
            elif d > top:
                top, pick = d, v
        edges = total // 2
        if top <= 1:                           # 서로 떨어진 회선만 남았다
            best = min(best, used + edges)
            return
        if used + (edges + top - 1) // top >= best:   # 한 대가 많아야 회선 top 개를 맡는다
            return
        go(alive & ~(1 << pick), used + 1)
        hood = near[pick] & alive
        go(alive & ~hood & ~(1 << pick), used + bin(hood).count('1'))

    go((1 << n) - 1, 0)
    print(best)

main()
''',
    '갈래마다 "이웃 많은 것" 을 고르고 가망 없는 길을 자르면, 2^60 가지가 실제로는 수천 갈래로 준다. 입력을 잘못 만나면 여전히 지수 시간이다\n크기가 크면 이론에서 본 "만난 회선의 두 끝을 다 넣기" 로 최소의 2배 안에서 멈춘다',
    '7 7\n1 2\n1 3\n1 4\n4 5\n5 6\n6 7\n7 4\n',
    r'''
def gen(r, n, m): return f'{n} {m}\n' + ''.join('{} {}\n'.format(*r.sample(range(1, n + 1), 2)) for _ in range(m))
def cases():
    r = random.Random(1)
    return ['3 0\n', '2 2\n1 2\n2 1\n', '5 5\n1 2\n2 3\n3 4\n4 5\n5 1\n', gen(r, 8, 10), gen(r, 10, 20), gen(r, 12, 14), gen(r, 14, 30), gen(r, 15, 60)]
def big(): return gen(random.Random(2), 56, 95)
''', r'''
import sys
from itertools import combinations
d = list(map(int, sys.stdin.read().split()))
if d:
    n = d[0]; E = set(zip(d[2::2], d[3::2]))
    for k in range(n + 1):
        if any(all(a in c or b in c for a, b in E) for c in map(set, combinations(range(1, n + 1), k))): print(k); break
''', why='1번이 세 회선을, 남은 4-5-6-7 네모는 마주 보는 두 대가 맡아 모두 3대입니다')

lab(b, chk, 'rule_pick', '많이 잡는 규칙부터 고르기',
    '탐지 규칙마다 잡아내는 공격 번호 목록이 있습니다. 모든 공격을 잡는 **가장 적은** 규칙 묶음을 찾는 것(집합 덮개)은 NP-난해라, 이렇게 근사합니다.\n\n- 아직 못 잡는 공격을 **가장 많이 새로 잡는** 규칙을 고릅니다. 같으면 번호가 작은 규칙입니다.\n- 새로 잡을 것이 있는 규칙이 없을 때까지 되풀이합니다.\n\n'
    '입력 첫 줄은 규칙 수 n, 다음 n 줄은 `개수 공격번호…`(한 줄 안에서 서로 다름)입니다. 고른 순서대로 `규칙번호 새로잡은수` 를 한 줄씩 출력하고, 마지막에 `rules 고른규칙수` 를 출력하세요.'
    '\n\n입력 크기: n ≤ 20,000, 규칙마다 공격 14개까지',
    '고를 때마다 모든 규칙을 다시 세면 느립니다. 규칙이 새로 잡는 수는 시간이 갈수록 **줄기만** 합니다. 그래서 힙에 예전 값을 넣어 두고, 꺼낸 규칙만 지금 값으로 다시 셉니다. 값이 그대로면 진짜 1등이니 고르고, 줄었으면 새 값으로 다시 넣으세요.',
    r'''
import heapq
import sys

def main():
    lines = sys.stdin.read().split('\n')
    if not lines[0].strip():
        return
    n = int(lines[0])
    rules = [set(line.split()[1:]) for line in lines[1:1 + n]]
    heap = [(-len(rule), i) for i, rule in enumerate(rules)]
    heapq.heapify(heap)
    caught = set()
    out = []
    while heap:
        old, i = heapq.heappop(heap)
        rules[i] -= caught                     # 이미 잡은 것은 다시 볼 필요가 없다
        now = -len(rules[i])
        if now == 0:
            continue
        if now != old:                         # 줄었으면 새 값으로 줄을 다시 선다
            heapq.heappush(heap, (now, i))
            continue
        caught |= rules[i]
        out.append(f'{i + 1} {-now}')
    print('\n'.join(out + [f'rules {len(out)}']))

main()
''',
    '느긋한 탐욕(lazy greedy). 줄기만 하는 값이라 힙의 맨 위가 지금 값과 같으면 나머지는 볼 필요가 없다\n이 탐욕은 최소의 약 ln(공격 수) 배를 넘지 않고, 그보다 크게 나은 보장은 P = NP 가 아닌 한 불가능하다고 알려져 있다',
    '5\n4 1 2 3 4\n3 1 2 5\n3 3 4 6\n1 7\n3 5 6 7\n',
    r'''
def gen(r, n, A, k):
    o = [str(n)]
    for _ in range(n): c = r.randint(0, k); o.append(' '.join(map(str, [c] + r.sample(range(1, A + 1), c))))
    return '\n'.join(o) + '\n'
def cases():
    r = random.Random(3)
    return ['1\n0\n', '2\n1 5\n1 5\n', gen(r, 6, 8, 4), gen(r, 20, 20, 6), gen(r, 100, 80, 10), gen(r, 300, 500, 12)]
def big(): return gen(random.Random(4), 20000, 60000, 14)
''', r'''
import sys
L = sys.stdin.read().split('\n')
if L[0]:
    n = int(L[0]); R = [set(x.split()[1:]) for x in L[1:n + 1]]; c = set(); k = 0
    while True:
        g = [len(s - c) for s in R]; m = max(g)
        if m == 0: break
        i = g.index(m); c |= R[i]; k += 1; print(i + 1, m)
    print('rules', k)
''', why='1번이 4개로 가장 많고, 그 뒤로 5번이 5, 6, 7 을 모두 새로 잡아 두 개로 끝납니다')

lab(b, chk, 'best_miss', '미래를 다 알 때의 캐시와 견주기',
    '캐시에 항목 C 개를 담습니다. 요청이 차례로 오고, 캐시에 없으면(미스) 가져와 담되 꽉 찼으면 하나를 버립니다. 두 방법의 미스 횟수를 구하세요.\n\n- **LRU**: 쓴 지 가장 오래된 것을 버리기\n- **최선**: 앞으로 **가장 늦게 다시 쓸 것**을 버리기(다시 안 쓸 것이 있으면 그것부터). 미래를 알아야 해서 실제로는 못 쓰지만, 이보다 적은 미스는 불가능합니다\n\n'
    '입력 첫 줄은 `C n`, 둘째 줄은 요청한 항목 번호 n 개입니다. `lru 미스수`, `best 미스수` 를 한 줄씩 출력하세요.'
    '\n\n입력 크기: C ≤ 8,000, n ≤ 120,000',
    '뒤에서부터 훑어 요청마다 "같은 항목이 다음에 나오는 자리" 를 미리 적습니다. 최선은 그 자리가 가장 먼 것을 힙에서 꺼내 버립니다. 항목을 다시 쓰면 다음 자리가 바뀌므로 힙에 새로 넣고, 꺼낼 때 **지금 값과 다른 옛 기록**은 건너뛰세요. LRU 는 `OrderedDict` 로 됩니다.',
    r'''
import heapq
import sys
from collections import OrderedDict

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    C, n = data[0], data[1]
    asks = data[2:2 + n]

    lru, cache = 0, OrderedDict()
    for x in asks:
        if x in cache:
            cache.move_to_end(x)
            continue
        lru += 1
        if len(cache) == C:
            cache.popitem(last=False)
        cache[x] = True

    nxt, seen = [0] * n, {}
    for i in range(n - 1, -1, -1):
        nxt[i] = seen.get(asks[i], n + i)      # 다시 안 나오면 n 이상
        seen[asks[i]] = i
    best, inside, heap = 0, {}, []             # inside[항목] = 다음에 쓰는 자리
    for i, x in enumerate(asks):
        if x not in inside:
            best += 1
            if len(inside) == C:
                while True:
                    far, y = heapq.heappop(heap)
                    if inside.get(y) == -far:  # 옛 기록이 아니면 이 항목을 뺀다
                        del inside[y]
                        break
        inside[x] = nxt[i]
        heapq.heappush(heap, (-nxt[i], x))
    print('lru', lru)
    print('best', best)

main()
''',
    '벨라디의 방법. 요청마다 O(log n)\nLRU 의 미스가 최선보다 훨씬 많으면 정책을 바꿔 얻을 것이 있고, 비슷하면 캐시를 키우는 수밖에 없다',
    '3 12\n1 2 3 4 1 2 5 1 2 3 4 5\n',
    r'''
def gen(r, C, n, hi, loop):
    a = [(i % (C + 2)) + 1 if r.random() < loop else r.randint(1, hi) for i in range(n)]
    return f'{C} {n}\n{" ".join(map(str, a))}\n'
def cases():
    r = random.Random(5)
    return ['1 1\n7\n', '1 5\n1 1 2 2 1\n', '5 4\n1 2 1 3\n', gen(r, 3, 30, 6, 0), gen(r, 4, 60, 9, .5), gen(r, 20, 500, 60, .3), gen(r, 40, 900, 100, .9)]
def big(): return gen(random.Random(6), 8000, 120000, 20000, .6)
''', r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    C, n = d[:2]; a = d[2:]; q = []; m = 0
    for x in a:
        if x in q: q.remove(x)
        else:
            m += 1
            if len(q) == C: q.pop(0)
        q.append(x)
    print('lru', m); q = set(); m = 0
    for i, x in enumerate(a):
        if x in q: continue
        m += 1
        if len(q) == C: q.remove(max(q, key=lambda y: a.index(y, i) if y in a[i:] else n))
        q.add(x)
    print('best', m)
''', why='LRU 는 8·9번째 요청(1, 2)만 맞히고 10번 놓칩니다. 최선은 4 를 담을 때 가장 늦게 쓸 3 을, 5 를 담을 때 4 를 버려 7번입니다')

if __name__ == '__main__':
    preview(b)
