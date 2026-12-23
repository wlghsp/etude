import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1770: 알고리즘 단원 220(어려운 문제와 알고리즘 설계) 코드 편집기 실습 3개. 이론은 1336.
# 겹침: 1181 cover_ops(구간 덮기, 탐욕이 최적)·vm_pack(빈 패킹 규칙 흉내)과 달리 best_miss 의 LRU 절반은 1169 lru_sim 과 겹치지만 핵심은 벨라디다. 최적을 구하기 어려운 문제를 정확히/근사로 푸는 두 길과, 미래를 알 때의 최선을 다룬다.
b = SetBuilder(1770, '어려운 문제 다루기: 가지치기로 정확히, 탐욕으로 근사하기, 미래를 알 때의 최선',
               '파이썬 solution 함수를 써서 빠른 풀이가 알려져 있지 않은 문제를 다루는 세 가지 길을 걸어 봅니다. 갈래를 잘 골라 감시 장비의 최소 대수를 정확히 구하고, 규칙 고르기를 탐욕으로 근사하고, 미래를 다 안다면 캐시가 몇 번 놓치는지 구합니다.',
               'linux', '알고리즘', 220, 220, '🏔️',
               [{"title": "Wikipedia: Vertex cover", "url": "https://en.wikipedia.org/wiki/Vertex_cover"},
                {"title": "Wikipedia: Set cover problem", "url": "https://en.wikipedia.org/wiki/Set_cover_problem"},
                {"title": "Wikipedia: Cache replacement policies", "url": "https://en.wikipedia.org/wiki/Cache_replacement_policies"}], 1770)
b.use_case = '최적의 답을 구하기 어려운 문제에서, 작으면 정확히 풀고 크면 근사하고, 지금 방법이 최선과 얼마나 먼지 재 볼 수 있어요.'
b.advanced = True

fn(b, 'watch_min', '모든 회선을 지켜보는 최소 장비 수', 'n, links',
    r'''
장비 `n` 대(1번부터)가 `links` 의 회선 `[a, b]` 로 이어져 있습니다. 감시 프로그램을 깐 장비는 자기에게 이어진 회선을 모두 지켜봅니다. 모든 회선의 **적어도 한쪽 끝**에 감시 프로그램이 있으려면 최소 몇 대에 깔아야 하는지 반환하세요.

이 문제(꼭짓점 덮개)는 모든 입력에서 빠른 풀이가 알려져 있지 않습니다. 장비가 적고 회선이 장비마다 몇 개뿐일 때를 노립니다.
''', r'''
1 ≤ `n` ≤ 60
0 ≤ `links` 의 길이 ≤ 100 (같은 회선이 또 나올 수 있음)
''',
    [(7, [[1, 2], [1, 3], [1, 4], [4, 5], [5, 6], [6, 7], [7, 4]]),
     (3, [[1, 2], [2, 3], [3, 1]])],
    ['1번이 세 회선을 맡고, 남은 4 - 5 - 6 - 7 네모는 마주 보는 두 대가 맡아 모두 **3** 대입니다.',
     '한 대만으로는 맞은편 회선이 남습니다. 어느 두 대든 깔면 되니 **2** 대입니다.'],
    '이웃이 **가장 많은** 장비 v 를 고르면 길은 둘뿐입니다. v 에 깔거나, 안 깔면 v 의 이웃 **모두**에 깔아야 합니다. 둘째 길은 한 번에 여러 대가 정해져 금방 끝납니다. 모든 장비의 이웃이 하나 이하가 되면 남은 회선 수가 곧 답입니다. 지금까지 찾은 가장 좋은 답 이상이 되면 그 길은 버리세요. 이웃을 비트로 적으면 빠릅니다.',
    r'''
def solution(n, links):
    near = [0] * n                             # 이웃을 비트로
    for a, b in links:
        near[a - 1] |= 1 << b - 1
        near[b - 1] |= 1 << a - 1
    best = n

    def go(alive, used):                       # alive: 아직 정하지 않은 장비
        nonlocal best
        top, pick, total = 0, -1, 0
        for v in range(n):
            if alive >> v & 1:
                d = bin(near[v] & alive).count('1')
                total += d
                if d > top:
                    top, pick = d, v
        edges = total // 2
        if top <= 1:                           # 서로 떨어진 회선만 남았다
            best = min(best, used + edges)
            return
        if used + (edges + top - 1) // top >= best:   # 한 대가 많아야 회선 top 개를 맡는다
            return
        go(alive & ~(1 << pick), used + 1)     # pick 에 깔기
        hood = near[pick] & alive              # 안 깔면 이웃 모두에 깔기
        go(alive & ~hood & ~(1 << pick), used + bin(hood).count('1'))

    go((1 << n) - 1, 0)
    return best
''', r'''
갈래마다 "이웃 많은 것" 을 고르고 가망 없는 길을 자르면, 2^60 가지가 실제로는 수천 갈래로 준다. 입력을 잘못 만나면 여전히 지수 시간이다
크기가 크면 이론에서 본 "만난 회선의 두 끝을 다 넣기" 로 최소의 2배 안에서 멈춘다
''',
    gen=r'''
def gen(r, n, m): return f'{n} {m}\n' + ''.join('{} {}\n'.format(*r.sample(range(1, n + 1), 2)) for _ in range(m))
def cases():
    r = random.Random(1)
    return ['3 0\n', '2 2\n1 2\n2 1\n', '5 5\n1 2\n2 3\n3 4\n4 5\n5 1\n', gen(r, 8, 10), gen(r, 10, 20), gen(r, 12, 14), gen(r, 14, 30), gen(r, 15, 60)]
def big(): return gen(random.Random(2), 56, 95)
''',
    read='(int(t[0]), [I(t[i:i + 2]) for i in range(2, len(t), 2)])', show='str(r)',
    brute=r'''
import sys
from itertools import combinations
d = list(map(int, sys.stdin.read().split()))
if d:
    n = d[0]; E = set(zip(d[2::2], d[3::2]))
    for k in range(n + 1):
        if any(all(a in c or b in c for a, b in E) for c in map(set, combinations(range(1, n + 1), k))): print(k); break
''')

fn(b, 'rule_pick', '많이 잡는 규칙부터 고르기', 'rules',
    r'''
탐지 규칙마다 잡아내는 공격 번호 목록이 `rules` 에 있습니다. 모든 공격을 잡는 가장 적은 규칙 묶음을 정확히 찾기는 너무 어려워서, 이렇게 고릅니다.

- 아직 못 잡는 공격을 **가장 많이 새로 잡는** 규칙을 고릅니다. 같으면 번호가 작은 규칙입니다.
- 새로 잡을 것이 있는 규칙이 없을 때까지 되풀이합니다.

고른 규칙의 번호(1번부터)를 고른 순서대로 담아 반환하세요.
''', r'''
1 ≤ `rules` 의 길이 ≤ 20,000
0 ≤ 규칙 하나의 공격 수 ≤ 14
''',
    [([[1, 2, 3, 4], [1, 2, 5], [3, 4, 6], [7], [5, 6, 7]],),
     ([[1], [1, 2]],)],
    ['`1` 번이 4개로 가장 많습니다. 남은 5, 6, 7 을 `5` 번이 모두 새로 잡아 두 개로 끝납니다.',
     '`2` 번이 둘 다 잡으니 하나로 끝납니다.'],
    '고를 때마다 모든 규칙을 다시 세면 느립니다. 규칙이 새로 잡는 수는 시간이 갈수록 **줄기만** 합니다. 그래서 힙에 예전 값을 넣어 두고, 꺼낸 규칙만 지금 값으로 다시 셉니다. 값이 그대로면 진짜 1등이니 고르고, 줄었으면 새 값으로 다시 넣으세요.',
    r'''
import heapq

def solution(rules):
    rules = [set(rule) for rule in rules]
    heap = [(-len(rule), i) for i, rule in enumerate(rules)]
    heapq.heapify(heap)
    caught = set()
    answer = []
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
        answer.append(i + 1)
    return answer
''', r'''
느긋한 탐욕(lazy greedy). 줄기만 하는 값이라 힙의 맨 위가 지금 값과 같으면 나머지는 볼 필요가 없다
이 탐욕은 최소의 약 ln(공격 수) 배를 넘지 않고, 그보다 크게 나은 보장은 P = NP 가 아닌 한 불가능하다고 알려져 있다
''',
    gen=r'''
def gen(r, n, A, k):
    o = [str(n)]
    for _ in range(n): c = r.randint(0, k); o.append(' '.join(map(str, [c] + r.sample(range(1, A + 1), c))))
    return '\n'.join(o) + '\n'
def cases():
    r = random.Random(3)
    return ['1\n0\n', '2\n1 5\n1 5\n', gen(r, 6, 8, 4), gen(r, 20, 20, 6), gen(r, 100, 80, 10), gen(r, 300, 500, 12)]
def big(): return gen(random.Random(4), 20000, 60000, 14)
''',
    read='([I(x.split()[1:]) for x in L[1:]],)', show='" ".join(map(str, r))',
    brute=r'''
# 큰 입력의 시간도 잰다
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
        import sys
        L = sys.stdin.read().split('\n')
        if L[0]:
            n = int(L[0]); R = [set(x.split()[1:]) for x in L[1:n + 1]]; c = set(); k = 0
            while True:
                g = [len(s - c) for s in R]; m = max(g)
                if m == 0: break
                i = g.index(m); c |= R[i]; k += 1; print(i + 1, m)
            print('rules', k)
    return out.getvalue()
_s = solve
def solve(x): return ' '.join(l.split()[0] for l in _s(x).strip().split('\n')[:-1])
''')

fn(b, 'best_miss', '미래를 다 알 때 캐시 미스는 몇 번', 'size, requests',
    r'''
캐시에 항목 `size` 개를 담습니다. 요청 `requests` 가 차례로 오고, 캐시에 없으면(미스) 가져와 담되 꽉 찼으면 하나를 버립니다.

앞으로 올 요청을 다 안다면 **가장 늦게 다시 쓸 것**(다시 안 쓸 것이 있으면 그것부터)을 버리는 것이 최선입니다. 이렇게 했을 때의 **미스 횟수**를 반환하세요. 실제로 쓰는 LRU 같은 정책이 최선에 얼마나 가까운지 잴 때 기준이 되는 값입니다.
''', r'''
1 ≤ `size` ≤ 8,000
1 ≤ `requests` 의 길이 ≤ 120,000
''',
    [(3, [1, 2, 3, 4, 1, 2, 5, 1, 2]),
     (1, [1, 1, 2, 1])],
    ['- 1, 2, 3 은 처음이라 미스 3번\n- 4 도 미스. 다시 안 쓸 3 을 버림\n- 1, 2 는 있음\n- 5 는 미스. 다시 안 쓸 4 를 버림\n- 1, 2 는 있음\n\n모두 **5** 번입니다.',
     '1 은 미스, 다음 1 은 있음, 2 와 마지막 1 은 미스라 **3** 번입니다.'],
    '뒤에서부터 훑어 요청마다 "같은 항목이 다음에 나오는 자리" 를 미리 적습니다. 그 자리가 가장 먼 것을 힙에서 꺼내 버립니다. 항목을 다시 쓰면 다음 자리가 바뀌므로 힙에 새로 넣고, 꺼낼 때 **지금 값과 다른 옛 기록**은 건너뛰세요.',
    r'''
import heapq

def solution(size, requests):
    n = len(requests)
    nxt, seen = [0] * n, {}                    # nxt[i]: 같은 항목이 다음에 나오는 자리
    for i in range(n - 1, -1, -1):
        nxt[i] = seen.get(requests[i], n + i)  # 다시 안 나오면 n 이상
        seen[requests[i]] = i
    miss, inside, heap = 0, {}, []             # inside[항목] = 다음에 쓰는 자리
    for i, x in enumerate(requests):
        if x not in inside:
            miss += 1
            if len(inside) == size:
                while True:
                    far, y = heapq.heappop(heap)
                    if inside.get(y) == -far:  # 옛 기록이 아니면 이 항목을 뺀다
                        del inside[y]
                        break
        inside[x] = nxt[i]
        heapq.heappush(heap, (-nxt[i], x))
    return miss
''', r'''
벨라디의 방법. 요청마다 O(log n)
LRU 의 미스가 이 값보다 훨씬 많으면 정책을 바꿔 얻을 것이 있고, 비슷하면 캐시를 키우는 수밖에 없다
''',
    gen=r'''
def gen(r, C, n, hi, loop):
    a = [(i % (C + 2)) + 1 if r.random() < loop else r.randint(1, hi) for i in range(n)]
    return f'{C} {n}\n{" ".join(map(str, a))}\n'
def cases():
    r = random.Random(5)
    return ['1 1\n7\n', '1 5\n1 1 2 2 1\n', '5 4\n1 2 1 3\n', gen(r, 3, 30, 6, 0), gen(r, 4, 60, 9, .5), gen(r, 20, 500, 60, .3), gen(r, 40, 900, 100, .9)]
def big(): return gen(random.Random(6), 8000, 120000, 20000, .6)
''',
    read='(int(t[0]), I(t[2:]))', show='str(r)',
    brute=r'''
# 큰 입력의 시간도 잰다
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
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
    return out.getvalue()
_s = solve
def solve(x): return _s(x).split()[-1]
''')

if __name__ == '__main__':
    preview(b)
