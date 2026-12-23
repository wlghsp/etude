import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1757: 알고리즘 단원 207(유니온 파인드와 최소 신장 트리) 코드 편집기 실습 4개. 이론은 1323.
# 겹침: 1188(추가만 되는 섬 질문)·1163(묶음 목록)·1196(기존 회선을 두고 최소 비용)·1306(차이를 들고 다니는 유니온 파인드)·1314(장비를 하나씩 끌 때)와 달리
#   끊기는 순서를 거꾸로, 다음 빈 번호를 대표로, 같은 편·다른 편 규칙의 첫 모순, 크루스칼을 K 묶음에서 멈추기.
b = SetBuilder(1757, '유니온 파인드로 풀기: 회선이 끊기는 순서, 다음 빈 포트, 편 가르기 모순, 묶음 K 개로 나누기',
               '파이썬 solution 함수를 써서 유니온 파인드를 네 가지로 씁니다. 회선이 하나씩 끊길 때 섬의 수를 거꾸로 이어 가며 구하고, 원하는 번호 이상인 첫 빈 포트를 바로 찾고, 같은 편·다른 편 규칙이 처음 어긋나는 곳을 짚고, 최소 신장 트리를 만들다 멈춰 거점을 K 묶음으로 가장 멀리 떼어 놓습니다.',
               'linux', '알고리즘', 207, 207, '🔗',
               [{"title": "Wikipedia: Disjoint-set data structure", "url": "https://en.wikipedia.org/wiki/Disjoint-set_data_structure"},
                {"title": "Wikipedia: Kruskal's algorithm", "url": "https://en.wikipedia.org/wiki/Kruskal%27s_algorithm"}], 1757)
b.use_case = '연결 상태, 번호 할당, 그룹 나누기처럼 "같은 묶음인가" 로 바꿀 수 있는 문제를 알아보고 거의 상수 시간에 답할 수 있어요.'

fn(b, 'cable_cuts', '회선이 하나씩 끊길 때 섬의 수', 'n, cables, cuts',
    r'''
장비 `n` 대(1번부터)가 `cables` 의 회선 `[a, b]` 로 이어져 있습니다. 회선의 번호도 1번부터입니다. 이제 `cuts` 에 적힌 번호의 회선이 차례로 끊깁니다.

끊길 때마다 네트워크가 **몇 묶음**으로 나뉘어 있는지 차례로 담아 반환하세요. 서로 이어진 장비끼리 한 묶음입니다.
''', r'''
1 ≤ `n` ≤ 80,000
`cables` 의 길이 ≤ 100,000 (같은 두 장비 사이에 여러 개일 수 있음)
`cuts` 의 번호는 서로 다름
''',
    [(5, [[1, 2], [2, 3], [1, 3], [3, 4], [4, 5]], [1, 4, 3]),
     (2, [[1, 2], [1, 2]], [1, 2])],
    ['- 1번(1 - 2)이 끊겨도 3 을 거쳐 이어져 `1` 묶음\n- 4번(3 - 4)이 끊기면 {1, 2, 3}, {4, 5} 로 `2` 묶음\n- 3번(1 - 3)이 끊기면 1 이 떨어져 `3` 묶음',
     '회선이 두 줄이라 하나가 끊겨도 `1`, 둘 다 끊기면 `2` 입니다.'],
    '유니온 파인드는 떼기를 못 하지만, 끝에서부터 거꾸로 보면 끊기가 **잇기**가 됩니다. 끝까지 남는 회선만 먼저 잇고, 끊긴 회선을 뒤에서부터 "지금 섬 수를 적고 → 잇는다" 순으로 되돌리세요. 적은 답은 마지막에 뒤집습니다.',
    r'''
def solution(n, cables, cuts):
    parent = list(range(n + 1))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def join(e):                              # e번 회선 잇기. 묶음이 합쳐지면 1
        a, b = map(find, cables[e - 1])
        if a == b:
            return 0
        parent[a] = b
        return 1

    groups, cut = n, set(cuts)
    for e in range(1, len(cables) + 1):       # 끝까지 남는 회선만 먼저 잇는다
        if e not in cut:
            groups -= join(e)
    answer = []
    for e in reversed(cuts):                  # 뒤에서부터 되돌리며 잇는다
        answer.append(groups)
        groups -= join(e)
    return answer[::-1]
''', r'''
질문을 모두 받아 두고 거꾸로 처리(오프라인). 회선마다 잇기 한 번이라 거의 O(n + m)
끊길 때마다 다시 훑으면 O(k × (n + m))
''',
    gen=r'''
def gen(r, n, m, k):
    return f'{n} {m} {k}\n' + ''.join(f'{r.randint(1, n)} {r.randint(1, n)}\n' for _ in range(m)) + ' '.join(map(str, r.sample(range(1, m + 1), k))) + '\n'
def cases():
    r = random.Random(1)
    return ['1 1 1\n1 1\n1\n', '2 1 1\n1 2\n1\n', '2 2 2\n1 2\n2 1\n2 1\n', gen(r, 6, 8, 8), gen(r, 30, 40, 25), gen(r, 200, 300, 300), gen(r, 300, 350, 100)]
def big(): return gen(random.Random(2), 80000, 100000, 60000)
''',
    read='(lambda n, m: (n, [I(t[3 + 2 * i:5 + 2 * i]) for i in range(m)], I(t[3 + 2 * m:])))(int(t[0]), int(t[1]))', show='"\\n".join(map(str, r))',
    brute=r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    n, m, k = d[:3]; E = {i + 1: (d[3 + 2 * i], d[4 + 2 * i]) for i in range(m)}
    for c in d[3 + 2 * m:]:
        del E[c]; g = [[] for _ in range(n + 1)]
        for a, b in E.values(): g[a].append(b); g[b].append(a)
        seen, z = set(), 0
        for s in range(1, n + 1):
            if s in seen: continue
            z += 1; seen.add(s); st = [s]
            while st:
                for v in g[st.pop()]:
                    if v not in seen: seen.add(v); st.append(v)
        print(z)
''')

fn(b, 'next_port', '원하는 번호 이상인 첫 빈 포트', 'n, requests',
    r'''
포트 번호 1~`n` 을 나눠 줍니다. `requests` 의 요청 p 가 오면 **p 이상인 빈 번호 중 가장 작은 것**을 줍니다. 없으면 1번부터 다시 찾아 가장 작은 빈 번호를 줍니다. 한 번 준 번호는 돌려받지 않습니다.

요청마다 준 번호를 차례로 담아 반환하세요. 빈 번호가 하나도 없으면 `-1` 을 담습니다.
''', r'''
1 ≤ `n`, `requests` 의 길이 ≤ 150,000
1 ≤ p ≤ `n`
''',
    [(5, [3, 3, 4, 5, 2]),
     (1, [1, 1])],
    ['- 3 → `3`, 3 은 찼으니 다음은 `4`\n- 4 → 4 는 찼으니 `5`\n- 5 → 뒤에 빈 번호가 없어 처음부터 `1`\n- 2 → `2`',
     '`1` 을 주고 나면 남은 번호가 없어 `-1` 입니다.'],
    '다 쓴 번호가 길게 이어지면 한 칸씩 찾는 것은 느립니다. 번호 x 를 주고 나면 x 의 부모를 x + 1 로 두세요. 그러면 `find(p)` 의 대표가 바로 "p 이상인 첫 빈 번호" 가 됩니다. 끝을 알 수 있게 N + 1 번을 하나 더 두고, 경로 압축을 잊지 마세요.',
    r'''
def solution(n, requests):
    nxt = list(range(n + 2))                 # nxt[x] == x 면 빈 번호, n+1 은 "없음"

    def find(x):                             # x 이상인 첫 빈 번호
        while nxt[x] != x:
            nxt[x] = nxt[nxt[x]]
            x = nxt[x]
        return x

    answer = []
    for p in requests:
        x = find(p)
        if x > n:
            x = find(1)
        if x > n:
            answer.append(-1)
        else:
            answer.append(x)
            nxt[x] = x + 1                   # 다 쓴 번호는 다음 번호를 가리킨다
    return answer
''', r'''
이어진 "다 쓴 번호" 묶음의 대표가 그 바로 다음 빈 번호다. 요청마다 거의 상수 시간
돌려받기까지 있으면 이 방법은 안 되고, 빈 번호를 힙이나 세그먼트 트리로 관리한다
''',
    gen=r'''
def gen(r, N, q, hot):
    return f'{N} {q}\n{" ".join(str(r.randint(1, N) if r.random() > hot else r.randint(1, max(1, N // 10))) for _ in range(q))}\n'
def cases():
    r = random.Random(3)
    return ['1 2\n1 1\n', '3 3\n3 3 3\n', gen(r, 5, 8, 0), gen(r, 50, 60, .5), gen(r, 400, 400, .9), gen(r, 1000, 300, .8)]
def big(): return gen(random.Random(4), 150000, 150000, .7)
''',
    read='(int(t[0]), I(t[2:]))', show='"\\n".join(map(str, r))',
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
            N, q = d[:2]; used = [False] * (N + 1)
            for p in d[2:2 + q]:
                for x in list(range(p, N + 1)) + list(range(1, p)):
                    if not used[x]: used[x] = True; print(x); break
                else: print('full')
    return out.getvalue()
_s = solve
def solve(x): return _s(x).replace('full', '-1')
''')

fn(b, 'zone_rules', '편 가르기 규칙이 처음 어긋나는 곳', 'n, rules',
    r'''
서버 `n` 대(1번부터)를 A존과 B존 **두 곳**에만 나눠 둡니다. 규칙 `rules` 가 차례로 들어옵니다.

- `["same", x, y]`: x 와 y 는 같은 존
- `["diff", x, y]`: x 와 y 는 다른 존

앞에서 받아들인 규칙들과 함께 지킬 수 **없는** 규칙이 오면 그 규칙은 버립니다. 버린 규칙이 몇 번째인지(1부터) 모두 담아 반환하세요.
''', r'''
1 ≤ `n` ≤ 50,000
0 ≤ `rules` 의 길이 ≤ 100,000 (x 와 y 가 같을 수도 있음)
''',
    [(4, [['diff', 1, 2], ['diff', 2, 3], ['same', 1, 3], ['diff', 1, 3], ['same', 3, 4]]),
     (2, [['same', 1, 2], ['diff', 2, 1]])],
    ['- 1 과 2 가 다르고 2 와 3 이 다르면, 존이 둘뿐이라 1 과 3 은 같은 존\n- 3번째 규칙은 이와 맞음\n- `4` 번째 규칙은 어긋나서 버림',
     '같은 존이라고 했는데 다른 존이라고 하니 `2` 번째를 버립니다.'],
    '서버마다 "부모" 와 함께 **부모와 같은 존인지 다른 존인지**(0 또는 1)를 적습니다. 대표까지 올라가며 XOR 하면 대표와의 관계가 나옵니다. 대표가 같으면 두 값의 XOR 이 이미 정해진 관계이고, 대표가 다르면 관계가 맞도록 값을 정해 합칩니다. 길이 길어지지 않게 작은 묶음을 큰 묶음에 붙이세요.',
    r'''
def solution(n, rules):
    parent, side, size = list(range(n + 1)), [0] * (n + 1), [1] * (n + 1)

    def find(x):                               # (대표, 대표와 다른 존이면 1)
        s = 0
        while parent[x] != x:
            s ^= side[x]
            x = parent[x]
        return x, s

    answer = []
    for k, (kind, x, y) in enumerate(rules, 1):
        want = 1 if kind == 'diff' else 0
        (a, sa), (b, sb) = find(x), find(y)
        if a == b:
            if sa ^ sb != want:                # 이미 정해진 관계와 어긋난다
                answer.append(k)
            continue
        if size[a] > size[b]:
            a, b = b, a
        parent[a] = b
        side[a] = sa ^ sb ^ want               # x 와 y 의 관계가 want 가 되도록
        size[b] += size[a]
    return answer
''', r'''
작은 쪽을 큰 쪽에 붙이면 높이가 log2 n 이하라 경로 압축 없이도 규칙마다 O(log n)
"다른 존의 다른 존은 같은 존" 이 XOR 로 저절로 계산된다. 서버마다 A 점·B 점 둘을 두고 합치는 방법(점 2n 개)으로도 풀린다
''',
    gen=r'''
def gen(r, n, m, bad, near=None):
    z = [r.randrange(2) for _ in range(n + 1)]; o = []
    for _ in range(m):
        a = r.randint(1, n); c = r.randint(1, n) if near is None else max(1, min(n, a + r.randint(-near, near)))
        o.append(('same' if (z[a] == z[c]) ^ (r.random() < bad) else 'diff') + f' {a} {c}\n')
    return f'{n} {m}\n' + ''.join(o)
def cases():
    r = random.Random(5)
    return ['1 2\nsame 1 1\ndiff 1 1\n', '3 3\ndiff 1 2\ndiff 2 3\ndiff 3 1\n', gen(r, 5, 12, .3), gen(r, 30, 60, .1), gen(r, 200, 400, .1), gen(r, 300, 300, 0)]
def big():
    r = random.Random(6); n = 50000; z = [r.randrange(2) for _ in range(n + 1)]
    ps = [(i, i + 1) if i % 2 else (i + 1, i) for i in range(1, n)] + [(r.randint(1, n), r.randint(1, n)) for _ in range(50000)]
    return f'{n} {len(ps)}\n' + ''.join(('same' if (z[a] == z[c]) ^ (i > n and r.random() < .1) else 'diff') + f' {a} {c}\n' for i, (a, c) in enumerate(ps))
''',
    read='(int(t[0]), [[p[0], int(p[1]), int(p[2])] for p in map(str.split, L[1:]) if p])', show='" ".join(map(str, r))',
    brute=r'''
# 큰 입력의 시간도 잰다
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
        import sys
        d = sys.stdin.read().split()
        if d:
            n = int(d[0]); g = [[] for _ in range(n + 1)]
            for k in range(2, len(d), 3):
                w = int(d[k] == 'diff'); x, y = int(d[k + 1]), int(d[k + 2]); c = {x: 0}; st = [x]
                while st:
                    u = st.pop()
                    for v, t in g[u]:
                        if v not in c: c[v] = c[u] ^ t; st.append(v)
                if y in c: print('known' if c[y] == w else 'conflict')
                else: g[x].append((y, w)); g[y].append((x, w)); print('new')
    return out.getvalue()
_s = solve
def solve(x): return ' '.join(str(i) for i, y in enumerate(_s(x).split(), 1) if y == 'conflict')
''')

fn(b, 'k_groups', '거점을 K 묶음으로 가장 멀리 떼어 놓기', 'n, k, links',
    r'''
거점 `n` 곳(1번부터) 사이의 거리가 `links` 에 `[a, b, 거리]` 로 있습니다. 거점들을 정확히 `k` 묶음으로 나눌 때, 서로 다른 묶음에 있는 두 거점 사이 거리의 최솟값을 **틈**이라고 합니다.

묶음을 잘 나눴을 때 **틈의 최댓값**을 반환하세요.
''', r'''
2 ≤ `k` ≤ `n` ≤ 50,000
`links` 의 길이 ≤ 90,000, 거리는 모두 다름
`links` 만으로 모든 거점이 이어져 있고, `links` 에 없는 쌍은 생각하지 않습니다
''',
    [(4, 2, [[1, 2, 4], [2, 3, 9], [1, 3, 7], [3, 4, 20]]),
     (3, 3, [[1, 2, 5], [2, 3, 8]])],
    ['- 가까운 4 (1 - 2) 를 묶고, 7 (1 - 3) 을 묶으면 {1, 2, 3}, {4} 로 두 묶음\n- 9 (2 - 3) 는 같은 묶음 안이라 상관없음\n- 묶음 사이의 거리는 3 - 4 의 20\n\n답은 **20** 입니다.',
     '세 곳을 모두 따로 두면 묶음 사이의 가장 짧은 거리는 **5** 입니다.'],
    '틈을 크게 하려면 가까운 거점끼리는 같은 묶음에 있어야 합니다. 거리가 짧은 것부터 이어 가는 크루스칼을 그대로 하다가, 묶음이 정확히 `k` 개가 되면 멈추세요. 그 뒤 **서로 다른 묶음**을 잇는 첫 거리가 틈입니다.',
    r'''
def solution(n, k, links):
    parent = list(range(n + 1))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    groups = n
    for a, b, w in sorted(links, key=lambda x: x[2]):    # 가까운 것부터
        a, b = find(a), find(b)
        if a == b:
            continue
        if groups == k:                       # 이제 처음으로 두 묶음을 잇는 거리
            return w
        parent[a] = b
        groups -= 1
''', r'''
최소 신장 트리에서 가장 긴 K-1 개를 뺀 것과 같다. 거리 정렬이 전부라 O(m log m)
가까운 것끼리 차례로 합치는 단일 연결 군집화(single-linkage clustering)가 바로 이 방법이다
''',
    gen=r'''
def gen(r, n, m, K):
    e = [(i, r.randint(max(1, i - 5), i - 1)) for i in range(2, n + 1)] + [tuple(r.sample(range(1, n + 1), 2)) for _ in range(m - n + 1)]
    w = r.sample(range(1, 20 * m), m); r.shuffle(e)
    return f'{n} {m} {K}\n' + ''.join(f'{a} {b} {c}\n' for (a, b), c in zip(e, w))
def cases():
    r = random.Random(7)
    return ['2 1 2\n1 2 5\n', '3 2 2\n1 2 5\n2 3 4\n', '3 3 3\n1 2 5\n2 3 4\n1 3 1\n', gen(r, 5, 7, 2), gen(r, 7, 12, 3), gen(r, 40, 80, 6), gen(r, 200, 500, 20)]
def big(): return gen(random.Random(8), 50000, 90000, 500)
''',
    read='(int(t[0]), int(t[2]), [I(t[i:i + 3]) for i in range(3, len(t), 3)])', show='str(r)',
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
            n, m, K = d[:3]; E = [tuple(d[3 + 3 * i:6 + 3 * i]) for i in range(m)]
            # 답 후보 거리마다 그보다 짧은 것만 이었을 때 묶음 수가 K 가 되는지 처음부터 다시 훑는다
            for g in sorted((w for _, _, w in E), reverse=True):
                lab = list(range(n + 1))
                ch = True
                while ch:
                    ch = False
                    for a, b, w in E:
                        if w < g and lab[a] != lab[b]: lab[a] = lab[b] = min(lab[a], lab[b]); ch = True
                s = lab[1:]
                if len(set(s)) == K and any(w == g and lab[a] != lab[b] for a, b, w in E):
                    print('gap', g); print('largest', max(s.count(x) for x in set(s))); break
    return out.getvalue()
_s = solve
def solve(x): return _s(x).strip().split('\n')[0].split()[-1]
''')

if __name__ == '__main__':
    preview(b)
