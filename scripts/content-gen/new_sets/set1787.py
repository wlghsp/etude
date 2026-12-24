import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1787: 알고리즘 단원 207(유니온 파인드와 최소 신장 트리) 대표 유형. 1346 뒤, 1757 앞.
b = SetBuilder(1787, '유니온 파인드 대표 유형: 가장 큰 묶음, 흩어진 계정 합치기, 자리 바꾸기, 점 사이 잇기',
               '같은 묶음인지 묻는 자료구조 하나로 풀리는 문제들입니다. 합칠 때마다 가장 큰 묶음의 크기를 적고, 주소가 겹치는 계정을 한 사람으로 모으고, 바꿀 수 있는 자리끼리 가장 앞선 배열을 만들고, 좌표로 주어진 거점을 가장 싸게 잇습니다.',
               'linux', '알고리즘', 207, 207, '🧷',
               [{"title": "Wikipedia: Disjoint-set data structure", "url": "https://en.wikipedia.org/wiki/Disjoint-set_data_structure"},
                {"title": "Wikipedia: Prim's algorithm", "url": "https://en.wikipedia.org/wiki/Prim%27s_algorithm"}], 1787)
b.use_case = '흩어진 계정·장비·기록에서 "사실은 같은 묶음" 인 것을 모으고, 거점을 가장 적은 비용으로 이을 수 있어요.'

b.choice('묶음은 몇 번이나 합쳐질까',
         '서버 1,000대가 처음에는 모두 따로 있습니다. "둘을 잇는다" 는 명령이 **100만 번** 들어옵니다. 그중 실제로 두 묶음이 하나로 합쳐지는 것은 많아야 몇 번일까요?',
         '합쳐질 때마다 묶음 수가 하나씩 줄어듭니다.',
         ['999번', '100만 번', '50만 번', '10번'], 0,
         '묶음이 1,000개에서 1개가 될 때까지 999번이면 끝이고, 나머지 99만여 번은 이미 같은 묶음입니다. 그래서 유니온 파인드에서 진짜 부담은 합치기가 아니라 **찾기**(대표가 누구인가)이고, 경로 압축이 줄여 주는 것도 찾기입니다. 최소 신장 트리의 회선이 늘 n − 1 개인 것도 같은 이야기입니다.')

jfn(b, 'biggest_group', '이을 때마다 가장 큰 묶음', 'n, links',
    r'''
서버 `0` ~ `n - 1` 이 처음에는 모두 따로 있습니다. `links` 의 `[a, b]` 를 차례로 잇습니다. 이미 같은 묶음이거나 a 와 b 가 같으면 달라지는 것이 없습니다.

하나를 이을 때마다 **가장 큰 묶음의 서버 수**를 적어, 차례로 담은 리스트를 반환하세요.
''', r'''
1 ≤ `n` ≤ 100,000
0 ≤ `links` 의 길이 ≤ 100,000
''',
    [(5, [[0, 1], [2, 3], [1, 0], [3, 1]]),
     (3, [])],
    ['0-1 로 `2`, 2-3 은 크기 2 짜리가 하나 더 생겨 그대로 `2`, 1-0 은 이미 같은 묶음이라 `2`, 3-1 로 넷이 모여 `4` 입니다.',
     '이은 것이 없어 빈 리스트입니다.'],
    '대표마다 묶음의 크기를 적어 둡니다. 합칠 때 작은 쪽을 큰 쪽에 붙이고 큰 쪽의 크기를 고칩니다. 가장 큰 값은 줄어드는 일이 없으니, 방금 만든 묶음의 크기와만 견주면 됩니다.',
    r'''
def solution(n, links):
    parent = list(range(n))
    size = [1] * n

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]   # 가면서 길을 줄인다
            x = parent[x]
        return x

    best = 1
    answer = []
    for a, b in links:
        a, b = find(a), find(b)
        if a != b:
            if size[a] < size[b]:
                a, b = b, a
            parent[b] = a                   # 작은 쪽을 큰 쪽에
            size[a] += size[b]
            best = max(best, size[a])
        answer.append(best)
    return answer
''', r'''
이을 때마다 거의 O(1). 매번 그래프를 훑어 묶음을 세면 서버 수 x 회선 수만큼 걸린다
''',
    r'''
def args(r): return [(1, [[0, 0]]), (2, [[0, 1], [0, 1]])] + [(n, [[r.randrange(n), r.randrange(n)] for _ in range(m)]) for n, m in ((6, 8), (30, 40), (300, 300))]
''', r'''
def slow(n, links):
    g, out = [[] for _ in range(n)], []
    for a, b in links:
        g[a].append(b); g[b].append(a); seen, best = set(), 0
        for s in range(n):
            if s in seen: continue
            st, c = [s], 0; seen.add(s)
            while st:
                c += 1
                for y in g[st.pop()]:
                    if y not in seen: seen.add(y); st.append(y)
            best = max(best, c)
        out.append(best)
    return out
''', r'''
def big_args(r): return (100000, [[r.randrange(100000), r.randrange(100000)] for _ in range(100000)])
''')

b.choice('찾을 때 길을 줄이지 않으면',
         '유니온 파인드에서 크기를 견주지도, 길을 줄이지도 않고 늘 `parent[find(a)] = b` 로 붙였습니다. 서버 10만 대를 `[0,1]`, `[1,2]`, `[2,3]` … 순서로 이은 뒤 0 번의 대표를 찾으면 몇 걸음일까요?',
         '첫 명령 뒤 0 의 부모는 1, 두 번째 뒤 1 의 부모는 2 입니다.',
         ['약 10만 걸음', '1걸음', '약 17걸음', '약 300걸음'], 0,
         '모두 한 줄로 늘어서서 0 에서 끝까지 걸어야 합니다. 작은 쪽을 큰 쪽에 붙이면 한 걸음 올라갈 때마다 묶음이 두 배 이상이라 **많아야 16걸음**(2의 17제곱은 벌써 약 13만)입니다. 코드 한두 줄이 10만과 16 을 가릅니다. 무작위 입력으로만 시험하면 이 차이가 잘 안 보이니, 한 줄로 이어지는 입력도 꼭 넣어 보세요.')

jfn(b, 'merge_accounts', '흩어진 계정을 한 사람으로', 'accounts',
    r'''
여러 시스템에서 모은 계정이 `accounts` 에 있습니다. 원소마다 `[이름, 메일, 메일, …]` 이고 메일은 하나 이상입니다. **메일이 하나라도 겹치면** 같은 사람입니다. 겹침은 이어집니다(가와 나, 나와 다가 겹치면 셋이 한 사람). 이름이 같아도 메일이 겹치지 않으면 다른 사람이고, 같은 사람의 이름은 늘 같습니다.

사람마다 `[이름, 메일들…]` 로 합치되 메일은 겹치지 않게 글자 순서로 놓고, 결과 전체도 정렬해(`sorted`) 반환하세요.
''', r'''
1 ≤ `accounts` 의 길이 ≤ 1,000
1 ≤ 계정마다 메일 수 ≤ 10
''',
    [([['kim', 'a@x', 'b@x'], ['kim', 'c@x'], ['kim', 'b@x', 'd@x']],),
     ([['lee', 'z@x', 'y@x', 'z@x']],)],
    ['첫 번째와 세 번째가 `b@x` 를 함께 가져 a, b, d 를 가진 한 사람이고, `c@x` 의 kim 은 다른 사람입니다.',
     '한 계정 안에서 겹친 메일은 하나로 적고 순서대로 `y@x`, `z@x` 입니다.'],
    '계정 번호를 유니온 파인드의 원소로 씁니다. 메일마다 **그 메일을 처음 본 계정 번호**를 딕셔너리에 적어 두고, 같은 메일을 또 만나면 그 계정과 지금 계정을 합칩니다. 다 합친 뒤 대표별로 메일을 모으세요.',
    r'''
def solution(accounts):
    parent = list(range(len(accounts)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    owner = {}                              # 메일 -> 처음 본 계정 번호
    for i, account in enumerate(accounts):
        for mail in account[1:]:
            if mail in owner:
                parent[find(i)] = find(owner[mail])
            else:
                owner[mail] = i

    mails = defaultdict(list)               # 대표 계정 -> 메일들
    for mail, i in owner.items():
        mails[find(i)].append(mail)
    return sorted([accounts[i][0]] + sorted(ms) for i, ms in mails.items())
''', r'''
메일 수를 m 이라 하면 정렬까지 O(m log m)
계정끼리 모두 견주면 계정 수의 제곱이다. "겹치는 값" 을 열쇠로 한 딕셔너리가 견줄 상대를 바로 찾아 준다
''',
    r'''
def args(r):
    def f(n, k, who):
        out = []
        for _ in range(n):
            w = r.randrange(who); out.append(['p%d' % (w // 2)] + ['m%d.%d' % (w, r.randrange(k)) for _ in range(r.randint(1, 3))])
        return (out,)
    return [([['a', 'x']],), ([['a', '1', '2'], ['a', '3', '4'], ['a', '2', '3']],), f(6, 4, 2), f(20, 9, 4), f(100, 30, 8), f(1000, 40, 60)]
''', r'''
def slow(acc):
    g = [(a[0], set(a[1:])) for a in acc]; out = []
    while g:
        n, s = g.pop(); go = True
        while go:
            go = False
            for x in g:
                if x[1] & s: s = s | x[1]; g.remove(x); go = True; break
        out.append([n] + sorted(s))
    return sorted(out)
''')

jfn(b, 'swap_sort', '바꿀 수 있는 자리끼리 가장 앞서게', 'text, pairs',
    r'''
배치 순서가 글자열 `text` 로 있습니다. `pairs` 의 `[i, j]` 는 "자리 i 와 j 의 글자를 서로 바꿔도 된다" 는 뜻이고, 몇 번이든 어떤 순서로든 쓸 수 있습니다.

만들 수 있는 글자열 중 **사전에서 가장 앞에 오는 것**을 반환하세요.
''', r'''
1 ≤ `text` 의 길이 ≤ 50,000 (영어 소문자)
0 ≤ `pairs` 의 길이 ≤ 50,000
''',
    [('dcab', [[0, 3], [1, 2]]),
     ('dcab', [[0, 3], [1, 2], [0, 2]])],
    ['자리 0 과 3 의 d, b 는 b, d 로, 자리 1 과 2 의 c, a 는 a, c 로 놓아 `bacd` 입니다.',
     '네 자리가 모두 이어져 마음대로 놓을 수 있으니 `abcd` 입니다.'],
    '바꿀 수 있는 자리가 이어져 있으면, 여러 번 바꿔서 그 안의 글자를 **어떤 순서로든** 놓을 수 있습니다. 그래서 자리를 묶은 뒤, 묶음마다 자리 번호는 작은 것부터, 글자도 작은 것부터 놓으면 됩니다.',
    r'''
def solution(text, pairs):
    parent = list(range(len(text)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for i, j in pairs:
        parent[find(i)] = find(j)

    groups = defaultdict(list)              # 대표 -> 자리들 (작은 번호부터)
    for i in range(len(text)):
        groups[find(i)].append(i)
    answer = list(text)
    for spots in groups.values():
        for i, c in zip(spots, sorted(text[i] for i in spots)):
            answer[i] = c
    return ''.join(answer)
''', r'''
묶기는 거의 O(n), 정렬까지 O(n log n)
실제로 어떻게 바꿔 가는지는 몰라도 된다. "이어져 있으면 무엇이든 된다" 를 알아채는 것이 문제의 전부다
''',
    r'''
def args(r):
    f = lambda n, m, abc='abcdef': (''.join(r.choice(abc) for _ in range(n)), [[r.randrange(n), r.randrange(n)] for _ in range(m)])
    return [('z', []), ('ba', []), ('ba', [[1, 0]]), f(5, 2), f(6, 3), f(7, 4), f(7, 3), f(6, 5)]
''', r'''
def slow(t, pairs):
    seen, st = {t}, [t]
    while st:
        x = st.pop()
        for i, j in pairs:
            y = list(x); y[i], y[j] = y[j], y[i]; y = ''.join(y)
            if y not in seen: seen.add(y); st.append(y)
    return min(seen)
''', r'''
def big_args(r):
    n = 50000; p = [[i, i + 1] for i in range(n - 2)]; r.shuffle(p)
    return (''.join(r.choice('abcdefghijklmnopqrstuvwxyz') for _ in range(n)), p)
''')

b.choice('가장 싼 연결망과 가장 빠른 길',
         '모든 거점을 **가장 싼 총비용**으로 이은 연결망(최소 신장 트리)이 있습니다. 이 연결망 위에서 본사와 지점 사이의 길은 원래 회선들로 만들 수 있는 **가장 짧은 길**일까요?',
         '세 거점이 서로 비용 5, 5, 6 으로 이어져 있다면 최소 신장 트리는 어느 회선을 버리나요? 버린 회선의 양 끝 사이는?',
         ['아닐 수 있다', '언제나 그렇다', '본사에서 출발할 때만 그렇다', '비용이 모두 다를 때만 그렇다'], 0,
         '5, 5, 6 인 삼각형에서 6 을 버리면 전체 비용은 가장 싸지만, 그 두 거점 사이는 6 에서 10 으로 멀어집니다. **총비용을 줄이는 것과 각자의 거리를 줄이는 것은 다른 목표**입니다. 신장 트리는 회선 하나만 끊겨도 둘로 나뉘니, 실제 망에서는 여분의 회선을 더합니다.')

jfn(b, 'connect_points', '좌표로 주어진 거점을 가장 싸게 잇기', 'points',
    r'''
거점의 좌표가 `points` 에 `[x, y]` 로 있습니다. 두 거점을 잇는 케이블 길이는 `|x1 - x2| + |y1 - y2|` 입니다.

모든 거점이 서로 이어지게 하는 케이블 길이 합의 **최솟값**을 반환하세요.
''', r'''
1 ≤ `points` 의 길이 ≤ 800
-1,000,000 ≤ 좌표 ≤ 1,000,000
''',
    [([[0, 0], [2, 2], [3, 10], [5, 2], [7, 0]],),
     ([[4, 4]],)],
    ['0-1 의 4, 1-3 의 3, 3-4 의 4, 1-2 의 9 를 더해 `20` 입니다.',
     '거점이 하나라 케이블이 필요 없어 `0` 입니다.'],
    '모든 두 거점이 이어질 수 있어 회선 후보가 32만 개쯤 됩니다. 이렇게 빽빽할 때는 프림이 편합니다. 거점마다 "지금까지 이어진 묶음까지의 가장 짧은 거리" 를 적어 두고, 가장 가까운 거점을 하나씩 붙이며 그 거점 때문에 가까워진 곳만 고치세요.',
    r'''
def solution(points):
    left = {i: inf for i in range(len(points))}   # 아직 안 이은 거점 -> 묶음까지의 거리
    at, total = 0, 0                              # 0 번 거점부터 시작한다
    del left[0]
    while left:
        x, y = points[at]
        for i in left:
            d = abs(x - points[i][0]) + abs(y - points[i][1])
            if d < left[i]:
                left[i] = d
        at = min(left, key=left.get)              # 가장 가까운 거점을 붙인다
        total += left.pop(at)
    return total
''', r'''
O(n^2), 메모리 O(n). 크루스칼은 회선 32만 개를 모두 만들어 정렬해야 한다
회선이 적은 그래프에서는 크루스칼이나 힙을 쓰는 프림이 낫다
''',
    r'''
def args(r): return [([[0, 0], [0, 0]],), ([[0, 0], [3, 4]],)] + [([[r.randint(-h, h), r.randint(-h, h)] for _ in range(n)],) for n, h in ((5, 6), (9, 10), (40, 100), (150, 10 ** 6))]
''', r'''
def slow(p):
    e = sorted((abs(a[0] - b[0]) + abs(a[1] - b[1]), i, j) for i, a in enumerate(p) for j, b in enumerate(p[:i]))
    c, t = list(range(len(p))), 0
    for w, i, j in e:
        if c[i] != c[j]: t += w; o, n = c[i], c[j]; c = [n if x == o else x for x in c]
    return t
''')

if __name__ == '__main__':
    preview(b)
