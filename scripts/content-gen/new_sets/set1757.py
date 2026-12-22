import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_kit import lab
# 세트 1757: 알고리즘 단원 207(유니온 파인드와 최소 신장 트리) 코드 편집기 실습 4개. 이론은 1323.
# 겹침: 1188(추가만 되는 섬 질문)·1163(묶음 목록)·1196(기존 회선을 두고 최소 비용)·1306(차이를 들고 다니는 유니온 파인드)·1314(장비를 하나씩 끌 때)와 달리
#   끊기는 순서를 거꾸로, 다음 빈 번호를 대표로, 같은 편·다른 편 규칙의 첫 모순, 크루스칼을 K 묶음에서 멈추기.
b = SetBuilder(1757, '유니온 파인드로 풀기: 회선이 끊기는 순서, 다음 빈 포트, 편 가르기 모순, 묶음 K 개로 나누기',
               '편집기에 파이썬 코드를 써서 유니온 파인드를 네 가지로 씁니다. 회선이 하나씩 끊길 때 섬의 수를 거꾸로 이어 가며 구하고, 원하는 번호 이상인 첫 빈 포트를 바로 찾고, 같은 편·다른 편 규칙이 처음 어긋나는 곳을 짚고, 최소 신장 트리를 만들다 멈춰 거점을 K 묶음으로 가장 멀리 떼어 놓습니다. 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 207, 207, '🔗',
               [{"title": "Wikipedia: Disjoint-set data structure", "url": "https://en.wikipedia.org/wiki/Disjoint-set_data_structure"},
                {"title": "Wikipedia: Kruskal's algorithm", "url": "https://en.wikipedia.org/wiki/Kruskal%27s_algorithm"}], 1757)
b.use_case = '연결 상태, 번호 할당, 그룹 나누기처럼 "같은 묶음인가" 로 바꿀 수 있는 문제를 알아보고 거의 상수 시간에 답할 수 있어요.'

lab(b, chk, 'cable_cuts', '회선이 하나씩 끊길 때 섬의 수',
    '장비 n 대(1~n번)와 회선 m 개(1~m번)가 있습니다. 회선이 주어진 순서로 하나씩 끊깁니다. 끊길 때마다 그 직후 네트워크가 몇 개의 섬(서로 이어진 묶음)인지 출력하세요. 두 장비 사이에 회선이 여러 개일 수 있습니다.\n\n'
    '입력 첫 줄은 `n m k`, 다음 m 줄은 회선의 양 끝 `a b`, 마지막 줄은 끊기는 회선 번호 k 개(k ≥ 1, 번호는 서로 다름)입니다. 양 끝이 같은 번호인 회선도 있을 수 있습니다.'
    '\n\n입력 크기: n ≤ 80,000, m ≤ 100,000',
    '유니온 파인드는 떼기를 못 하지만, 끝에서부터 거꾸로 보면 끊기가 **잇기**가 됩니다. 끝까지 남는 회선만 먼저 잇고, 끊긴 회선을 뒤에서부터 "지금 섬 수를 적고 → 잇는다" 순으로 되돌리세요. 적은 답은 마지막에 뒤집습니다.',
    r'''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, m, k = data[:3]
    ends = data[3:3 + 2 * m]
    cuts = data[3 + 2 * m:]
    parent = list(range(n + 1))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    islands = n

    def join(e):                              # e번 회선 잇기. 합쳐지면 1
        a, b = find(ends[2 * e - 2]), find(ends[2 * e - 1])
        if a == b:
            return 0
        parent[a] = b
        return 1

    cut = set(cuts)
    for e in range(1, m + 1):
        if e not in cut:
            islands -= join(e)
    out = []
    for e in reversed(cuts):
        out.append(islands)                   # 이 회선이 끊긴 직후
        islands -= join(e)
    print('\n'.join(map(str, reversed(out))))

main()
''',
    '질문을 모두 받아 두고 거꾸로 처리(오프라인). 회선마다 잇기 한 번이라 거의 O(n + m)\n끊길 때마다 다시 훑으면 O(k × (n + m))',
    '5 5 3\n1 2\n2 3\n1 3\n3 4\n4 5\n1 4 3\n',
    r'''
def gen(r, n, m, k):
    return f'{n} {m} {k}\n' + ''.join(f'{r.randint(1, n)} {r.randint(1, n)}\n' for _ in range(m)) + ' '.join(map(str, r.sample(range(1, m + 1), k))) + '\n'
def cases():
    r = random.Random(1)
    return ['1 1 1\n1 1\n1\n', '2 1 1\n1 2\n1\n', '2 2 2\n1 2\n2 1\n2 1\n', gen(r, 6, 8, 8), gen(r, 30, 40, 25), gen(r, 200, 300, 300), gen(r, 300, 350, 100)]
def big(): return gen(random.Random(2), 80000, 100000, 60000)
''', r'''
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
''', why='1번을 끊어도 1–3, 2–3 으로 이어져 섬은 1개입니다. 3–4 가 끊기면 2개, 1–3 이 끊기면 1 이 떨어져 3개입니다')

lab(b, chk, 'next_port', '원하는 번호 이상인 첫 빈 포트',
    '포트 번호 1~N 을 나눠 줍니다. 요청 `p` 가 오면 **p 이상인 빈 번호 중 가장 작은 것**을 줍니다. 없으면 1번부터 다시 찾아 가장 작은 빈 번호를 주고, 하나도 안 남았으면 `full` 입니다. 한 번 준 번호는 돌려받지 않습니다.\n\n'
    '입력 첫 줄은 `N q`, 둘째 줄은 요청 q 개(1 이상 N 이하)입니다. 요청마다 준 번호를 한 줄씩 출력하세요.'
    '\n\n입력 크기: N, q ≤ 150,000',
    '다 쓴 번호가 길게 이어지면 한 칸씩 찾는 것은 느립니다. 번호 x 를 주고 나면 x 의 부모를 x + 1 로 두세요. 그러면 `find(p)` 의 대표가 바로 "p 이상인 첫 빈 번호" 가 됩니다. 끝을 알 수 있게 N + 1 번을 하나 더 두고, 경로 압축을 잊지 마세요.',
    r'''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    N, q = data[0], data[1]
    nxt = list(range(N + 2))                 # nxt[x] == x 면 빈 번호, N+1 은 "없음"

    def find(x):
        while nxt[x] != x:
            nxt[x] = nxt[nxt[x]]
            x = nxt[x]
        return x

    out = []
    for p in data[2:2 + q]:
        x = find(p)
        if x > N:
            x = find(1)
        if x > N:
            out.append('full')
        else:
            out.append(str(x))
            nxt[x] = x + 1                   # 다 쓴 번호는 다음 번호를 가리킨다
    print('\n'.join(out))

main()
''',
    '이어진 "다 쓴 번호" 묶음의 대표가 그 바로 다음 빈 번호다. 요청마다 거의 상수 시간\n돌려받기까지 있으면 이 방법은 안 되고, 빈 번호를 힙이나 세그먼트 트리로 관리한다',
    '5 7\n3 3 3 3 2 1 4\n',
    r'''
def gen(r, N, q, hot):
    return f'{N} {q}\n{" ".join(str(r.randint(1, N) if r.random() > hot else r.randint(1, max(1, N // 10))) for _ in range(q))}\n'
def cases():
    r = random.Random(3)
    return ['1 2\n1 1\n', '3 3\n3 3 3\n', gen(r, 5, 8, 0), gen(r, 50, 60, .5), gen(r, 400, 400, .9), gen(r, 1000, 300, .8)]
def big(): return gen(random.Random(4), 150000, 150000, .7)
''', r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    N, q = d[:2]; used = [False] * (N + 1)
    for p in d[2:2 + q]:
        for x in list(range(p, N + 1)) + list(range(1, p)):
            if not used[x]: used[x] = True; print(x); break
        else: print('full')
''', why='3, 4, 5 를 차례로 주고, 네 번째 요청은 뒤에 빈 번호가 없어 1 로 돌아갑니다. 2 까지 주면 모두 찹니다')

lab(b, chk, 'zone_rules', '편 가르기 규칙이 처음 어긋나는 곳',
    '서버를 A존과 B존 **두 곳**에만 나눠 둡니다. 규칙이 차례로 들어옵니다.\n\n- `same x y`: x 와 y 는 같은 존\n- `diff x y`: x 와 y 는 다른 존\n\n'
    '앞의 규칙들과 함께 지킬 수 **없는** 규칙이 오면 그 규칙은 버리고 다음으로 갑니다. 서버는 1~n번입니다.\n\n입력 첫 줄은 `n m`, 다음 m 줄은 규칙입니다. 규칙마다 `new`(두 서버의 관계가 이 규칙으로 처음 정해짐), `known`(앞의 규칙들로 이미 정해져 있던 내용), `conflict`(어긋나서 버림) 중 하나를 한 줄씩 출력하세요. x 와 y 가 같을 수도 있습니다.'
    '\n\n입력 크기: n ≤ 50,000, m ≤ 100,000',
    '서버마다 "부모" 와 함께 **부모와 같은 존인지 다른 존인지**(0 또는 1)를 적습니다. 대표까지 올라가며 XOR 하면 대표와의 관계가 나옵니다. 대표가 같으면 두 값의 XOR 이 이미 정해진 관계이고, 대표가 다르면 관계가 맞도록 값을 정해 합칩니다. 길이 길어지지 않게 작은 묶음을 큰 묶음에 붙이세요.',
    r'''
import sys

def main():
    data = sys.stdin.read().split()
    if not data:
        return
    n = int(data[0])
    parent, side, size = list(range(n + 1)), [0] * (n + 1), [1] * (n + 1)

    def find(x):                               # (대표, 대표와 다른 존이면 1)
        s = 0
        while parent[x] != x:
            s ^= side[x]
            x = parent[x]
        return x, s

    out = []
    for k in range(2, len(data), 3):
        want = 1 if data[k] == 'diff' else 0
        (a, sa), (b, sb) = find(int(data[k + 1])), find(int(data[k + 2]))
        if a == b:
            out.append('known' if sa ^ sb == want else 'conflict')
            continue
        if size[a] > size[b]:
            a, b = b, a
        parent[a] = b
        side[a] = sa ^ sb ^ want               # x 와 y 의 관계가 want 가 되도록
        size[b] += size[a]
        out.append('new')
    print('\n'.join(out))

main()
''',
    '작은 쪽을 큰 쪽에 붙이면 높이가 log2 n 이하라 경로 압축 없이도 규칙마다 O(log n)\n"다른 존의 다른 존은 같은 존" 이 XOR 로 저절로 계산된다. 서버마다 A 점·B 점 둘을 두고 합치는 방법(점 2n 개)으로도 풀린다',
    '5 7\ndiff 1 2\ndiff 2 3\nsame 1 3\ndiff 1 3\nsame 4 5\ndiff 5 1\nsame 4 2\n',
    r'''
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
''', r'''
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
''', why='1≠2, 2≠3 이면 1 과 3 은 이미 같은 존입니다. 5≠1, 1≠2 이고 4 와 5 는 같으니 4 와 2 도 이미 같은 존입니다')

lab(b, chk, 'k_groups', '거점을 K 묶음으로 가장 멀리 떼어 놓기',
    '거점 n 곳 사이의 거리 자료 m 줄이 있습니다. 거점들을 **정확히 K 묶음**(빈 묶음 없음)으로 나눌 때, 서로 다른 묶음에 있는 두 거점 사이 거리의 최솟값을 **틈**이라고 합니다. 틈을 가장 크게 만들었을 때의 틈과, 그 틈을 만드는 가장 큰 묶음의 거점 수를 구하세요.\n\n'
    '입력 첫 줄은 `n m K`(2 ≤ K ≤ n), 다음 m 줄은 `a b 거리` 입니다. 거리는 모두 다르고, 같은 두 거점의 자료가 여러 줄일 수 있습니다. 자료만으로 모든 거점이 이어져 있으며, 자료에 없는 쌍은 틈을 정하는 데 쓰지 않습니다. `gap 틈`, `largest 거점수` 를 한 줄씩 출력하세요.'
    '\n\n입력 크기: n ≤ 50,000, m ≤ 90,000',
    '틈을 크게 하려면 가까운 거점끼리는 같은 묶음에 있어야 합니다. 거리가 짧은 것부터 이어 가는 크루스칼을 그대로 하다가, 묶음이 정확히 K 개가 되면 멈추세요. 그 뒤 **서로 다른 묶음**을 잇는 첫 거리가 틈입니다. 묶음 크기는 합칠 때 더해 둡니다.',
    r'''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, m, K = data[:3]
    edges = sorted(zip(data[5::3], data[3::3], data[4::3]))
    parent, size = list(range(n + 1)), [1] * (n + 1)

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    groups = n
    for w, a, b in edges:
        a, b = find(a), find(b)
        if a == b:
            continue
        if groups == K:                       # 이제 처음으로 두 묶음을 잇는 거리
            print('gap', w)
            break
        if size[a] > size[b]:
            a, b = b, a
        parent[a] = b
        size[b] += size[a]
        groups -= 1
    print('largest', max(size[x] for x in range(1, n + 1) if parent[x] == x))

main()
''',
    '최소 신장 트리에서 가장 긴 K-1 개를 뺀 것과 같다. 거리 정렬이 전부라 O(m log m)\n가까운 것끼리 차례로 합치는 단일 연결 군집화(single-linkage clustering)가 바로 이 방법이다',
    '6 7 3\n1 2 4\n2 3 9\n1 3 7\n3 4 20\n4 5 3\n5 6 15\n2 6 30\n',
    r'''
def gen(r, n, m, K):
    e = [(i, r.randint(max(1, i - 5), i - 1)) for i in range(2, n + 1)] + [tuple(r.sample(range(1, n + 1), 2)) for _ in range(m - n + 1)]
    w = r.sample(range(1, 20 * m), m); r.shuffle(e)
    return f'{n} {m} {K}\n' + ''.join(f'{a} {b} {c}\n' for (a, b), c in zip(e, w))
def cases():
    r = random.Random(7)
    return ['2 1 2\n1 2 5\n', '3 2 2\n1 2 5\n2 3 4\n', '3 3 3\n1 2 5\n2 3 4\n1 3 1\n', gen(r, 5, 7, 2), gen(r, 7, 12, 3), gen(r, 40, 80, 6), gen(r, 200, 500, 20)]
def big(): return gen(random.Random(8), 50000, 90000, 500)
''', r'''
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
''', why='3, 4, 7 을 이으면 {1,2,3}, {4,5}, {6} 세 묶음이 됩니다. 9 는 같은 묶음 안이고, 처음으로 묶음 사이를 잇는 15 가 틈입니다')

if __name__ == '__main__':
    preview(b)
