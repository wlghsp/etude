import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1346: 알고리즘 단원 207(유니온 파인드·최소 신장 트리) 첫 실습 3개. 이론 1323 과 실습 1757 사이.
# 겹침: 1188:2 는 묶고 섬 크기 묻기, 1196:3 은 기존 회선이 있는 최소 비용. 여기는 대표를 찾는 걸음, 이미 이어진 회선 가리기, 크루스칼 그 자체.
b = SetBuilder(1346, '유니온 파인드 첫 실습: 대표 찾기, 헛회선 찾기, 크루스칼',
               '유니온 파인드를 부품부터 만듭니다. 부모를 따라 대표를 찾으며 길을 줄이고, 이미 이어진 두 곳을 또 잇는 회선을 가려내고, 싼 회선부터 고르는 크루스칼로 모두 잇는 가장 싼 방법을 구합니다. 핵심 몇 줄만 채우면 됩니다.',
               'linux', '알고리즘', 207, 207, '🔗',
               [{"title": "Wikipedia: Disjoint-set data structure", "url": "https://en.wikipedia.org/wiki/Disjoint-set_data_structure"},
                {"title": "Wikipedia: Kruskal's algorithm", "url": "https://en.wikipedia.org/wiki/Kruskal%27s_algorithm"}], 1346)
b.use_case = '회선이 늘어날 때마다 두 장비가 이어져 있는지 바로 답하고, 없어도 되는 회선을 골라낼 수 있어요.'

fn(b, 'find_root', '대표를 찾으며 길 줄이기', 'parent, x',
    r'''
장비마다 부모가 하나씩 있고, `parent[i]` 는 장비 i 의 부모입니다. 부모가 자기 자신이면 그 묶음의 **대표**입니다.

장비 `x` 에서 부모를 따라 올라가 대표를 찾은 뒤 **경로 압축**을 하세요. `x` 에서 대표까지 지나온 장비의 부모를 모두 대표로 바꾸는 것입니다. 다음에 찾을 때 한 걸음이면 됩니다. 압축한 뒤의 `parent` 를 반환하세요.
''', r'''
1 ≤ `parent` 의 길이 ≤ 1,000
0 ≤ `x` < `parent` 의 길이
''',
    [([0, 0, 1, 2, 4], 3),
     ([0, 0, 1], 1)],
    ['3 → 2 → 1 → 0 으로 올라가 대표는 `0` 입니다. 지나온 3, 2, 1번의 부모가 모두 0 이 됩니다. 지나지 않은 4번의 부모는 `4` 그대로입니다.',
     '1번의 부모는 이미 대표 `0` 이라 바뀌는 것이 없습니다. 지나지 않은 2번의 부모도 `1` 그대로입니다.'],
    '대표 `root` 를 찾는 부분은 써 두었습니다. 이제 처음 장비 x 부터 다시 올라가며 부모를 `root` 로 바꿉니다. 부모를 바꾸면 원래 어디로 올라가야 했는지 잊으므로, 바꾸기 **전에** 다음 장비를 변수에 적어 두세요.',
    r'''
def solution(parent, x):
    root = x
    while parent[root] != root:        # 대표까지 올라가기
        root = parent[root]
    #< x 부터 다시 올라가며 지나온 장비의 부모를 root 로 바꾸기
    while x != root:
        up = parent[x]
        parent[x] = root
        x = up
    #>
    return parent
''', r'''
올라가는 길과 바꾸는 길 두 번이라 O(지나온 장비 수)
부모를 바꾸기 전에 다음 장비를 적어 두지 않으면 길을 잃는다
''',
    gen=r'''
def cases():
    r = random.Random(1)
    def g(n, q, w):
        p = [0] + [i if r.random() < .05 else r.randint(max(0, i - w), i - 1) for i in range(1, n)]
        m = list(range(n)); r.shuffle(m)
        o = [0] * n
        for i in range(n): o[m[i]] = m[p[i]]
        return ' '.join(map(str, o)) + '\n' + ' '.join(str(r.randrange(n)) for _ in range(q)) + '\n'
    return ['0\n0\n', '1 1\n0 0\n', '0 1 2\n2 1 0\n', g(6, 10, 2), g(50, 60, 3), g(1000, 1000, 2)]
_c = cases
def cases(): return [c.split('\n')[0] + '\n' + q + '\n' for c in _c() for q in (c.split('\n') + [''])[1].split()[:4]][:40]
''',
    read='(I(L[0].split()), int(L[1]))', show='" ".join(map(str, r))', big=False,
    brute=r'''
def solve(s):
    a, x = s.strip().split('\n')
    p = a.split()
    path = [x]
    while p[int(path[-1])] != path[-1]: path.append(p[int(path[-1])])
    return ' '.join(path[-1] if str(i) in path else v for i, v in enumerate(p))
''')

fn(b, 'extra_links', '없어도 되는 회선 찾기', 'n, links',
    r'''
장비 `n` 대(0번부터)에 회선을 하나씩 설치한 기록 `links` 가 있습니다. 설치할 때 두 장비가 **이미 (여러 장비를 거쳐서라도) 이어져 있었다면** 그 회선은 없어도 되는 회선입니다. 그런 회선을 나온 순서대로 담아 반환하세요.

두 장비의 대표가 같으면 이미 이어진 것이고, 다르면 한쪽 대표의 부모를 다른 대표로 바꿔 두 묶음을 합칩니다.
''', r'''
1 ≤ `n` ≤ 1,000
0 ≤ `links` 의 길이 ≤ 2,000
''',
    [(5, [[0, 1], [1, 2], [2, 0], [3, 4], [4, 3]]),
     (3, [[0, 1], [1, 2]])],
    ['- [`2`, `0`]: 0 - 1 - 2 로 이미 이어져 있음\n- [`4`, `3`]: 바로 앞의 [3, 4] 로 이미 이어져 있음',
     '설치할 때마다 떨어져 있던 장비가 새로 이어지니 빈 리스트입니다.'],
    '`ra, rb = find(a), find(b)` 를 견주세요. 합칠 때는 장비가 아니라 **대표의** 부모를 바꿔야 합니다. `parent[a] = b` 로 쓰면 a 가 있던 묶음의 나머지가 떨어져 나갑니다.',
    r'''
def solution(n, links):
    parent = list(range(n))            # 처음에는 모두 자기 자신이 대표

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]   # 한 칸씩 건너뛰며 줄이기
            x = parent[x]
        return x

    answer = []
    for a, b in links:
        #< 대표가 같으면 회선을 answer 에 담고, 다르면 두 묶음 합치기 | pass
        ra, rb = find(a), find(b)
        if ra == rb:
            answer.append([a, b])
        else:
            parent[ra] = rb
        #>
    return answer
''', r'''
회선마다 거의 O(1). 그때마다 너비 우선 탐색으로 확인하면 O(n x m)
합친 회선은 늘 n - 묶음 수 개다. 회선 하나로 합칠 때마다 묶음이 하나씩 줄기 때문이다
없어도 되는 회선은 쓸모없는 회선이 아니다. 하나가 끊겨도 버티게 해 주는 예비 회선이다
''',
    gen=r'''
def cases():
    r = random.Random(2)
    def g(n, m): return '%d %d\n' % (n, m) + ''.join('%d %d\n' % (r.randrange(n), r.randrange(n)) for _ in range(m))
    return ['1 0\n', '3 0\n', '2 1\n0 0\n', '6 5\n0 1\n2 3\n4 5\n1 3\n0 2\n', g(8, 8), g(100, 90), g(1000, 2000)]
''',
    read='(int(t[0]), [I(t[i:i + 2]) for i in range(2, len(t), 2)])', show='"\\n".join(" ".join(map(str, x)) for x in r)', big=False,
    brute=r'''
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
        import sys
        d = list(map(int, sys.stdin.read().split()))
        if d:
            lab = list(range(d[0]))
            for a, b in zip(d[2::2], d[3::2]):
                x, y = lab[a], lab[b]
                if x == y: print(a, b)
                lab = [y if v == x else v for v in lab]
            print(len(set(lab)))
    return out.getvalue()
_s = solve
def solve(x): return '\n'.join(_s(x).strip().split('\n')[:-1])
''')

fn(b, 'kruskal', '모든 거점을 가장 싸게 잇기', 'n, links',
    r'''
거점 `n` 곳(0번부터)을 회선으로 모두 이으려 합니다. 놓을 수 있는 회선이 `links` 에 `[거점, 거점, 비용]` 으로 들어 있습니다. 모두 이어지게 하는 **가장 작은 비용 합**을 반환하세요. 모두 이을 수 없으면 `-1` 입니다.

크루스칼 방법을 씁니다. 회선을 **싼 것부터** 보며, 두 거점이 아직 이어져 있지 않을 때만 고릅니다. n - 1 개를 골랐으면 모두 이어진 것입니다.
''', r'''
1 ≤ `n` ≤ 500
0 ≤ `links` 의 길이 ≤ 2,000, 1 ≤ 비용 ≤ 10,000
''',
    [(4, [[0, 1, 4], [1, 2, 1], [0, 2, 3], [2, 3, 7], [1, 3, 9]]),
     (3, [[0, 1, 5]])],
    ['- 비용 1 (1 - 2), 비용 3 (0 - 2) 을 고름\n- 비용 4 (0 - 1): 이미 이어져 있어 버림\n- 비용 7 (2 - 3) 을 고르면 모두 이어짐\n\n1 + 3 + 7 = **11** 입니다.',
     '2번 거점에 닿는 회선이 없어 **-1** 입니다.'],
    '비용 순으로 정렬해 두었습니다. 앞 문제와 똑같이 두 거점의 대표를 견줘, 다르면 합치면서 비용을 `total` 에 더하고 `chosen` 을 하나 늘립니다. 같으면 그냥 넘어갑니다.',
    r'''
def solution(n, links):
    links = sorted(links, key=lambda x: x[2])    # 싼 것부터
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    total = chosen = 0
    for a, b, cost in links:
        #< 아직 이어지지 않은 두 거점이면 합치고 total 과 chosen 고치기 | pass
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
            total += cost
            chosen += 1
        #>
    return total if chosen == n - 1 else -1
''', r'''
정렬이 가장 무거워 O(m log m)
고른 회선에는 고리가 없다. 이렇게 모두를 잇고 고리가 없는 것을 신장 트리라 하고, 비용이 가장 작은 것이 최소 신장 트리다
''',
    gen=r'''
def cases():
    r = random.Random(3)
    def g(n, m, w): return '%d %d\n' % (n, m) + ''.join('%d %d %d\n' % (r.randrange(n), r.randrange(n), r.randint(1, w)) for _ in range(m))
    return ['1 0\n', '2 0\n', '2 2\n0 1 5\n1 0 3\n', '3 2\n0 1 1\n0 0 1\n', g(6, 12, 5), g(20, 80, 10), g(500, 2000, 10000), g(200, 2000, 10000)]
''',
    read='(int(t[0]), [I(t[i:i + 3]) for i in range(2, len(t), 3)])', show='str(r)', big=False,
    brute=r'''
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
        import sys
        d = list(map(int, sys.stdin.read().split()))
        if d:
            n = d[0]; e = [d[i:i + 3] for i in range(2, len(d), 3)]
            seen, tot = {0}, 0  # 프림을 단순하게
            while len(seen) < n:
                c = [w for a, b, w in e if (a in seen) != (b in seen)]
                if not c: print('impossible'); break
                w = min(c); tot += w
                for a, b, x in e:
                    if x == w and (a in seen) != (b in seen): seen |= {a, b}; break
            else: print(tot)
    return out.getvalue()
_s = solve
def solve(x): return _s(x).strip().replace('impossible', '-1')
''')

if __name__ == '__main__':
    preview(b)
