import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import jfn
# 세트 1786: 알고리즘 단원 206(트리와 이진 탐색 트리) 대표 유형. 1341 뒤, 1756 앞.
b = SetBuilder(1786, '트리 대표 유형: 균형 확인, 이진 탐색 트리 검사, 가운데 값 지우기, 가장 무거운 길',
               '트리 문제의 대부분은 "자식의 답을 모아 내 답을 만든다" 로 풀립니다. 양쪽 높이로 균형을 확인하고, 허락된 범위를 내려보내 이진 탐색 트리인지 검사하고, 자식이 둘인 값을 지우고, 어디서든 시작하는 가장 무거운 길을 구합니다.',
               'linux', '알고리즘', 206, 206, '🌳',
               [{"title": "Wikipedia: Binary search tree", "url": "https://en.wikipedia.org/wiki/Binary_search_tree"},
                {"title": "Wikipedia: AVL tree", "url": "https://en.wikipedia.org/wiki/AVL_tree"}], 1786)
b.use_case = '색인이나 조직도 같은 트리가 제대로 되어 있는지 확인하고, 아래쪽 결과를 모아 전체 답을 내는 코드를 쓸 수 있어요.'

b.choice('이진 탐색 트리 검사의 함정',
         '마디마다 "왼쪽 자식 < 나 < 오른쪽 자식" 만 확인하면 이진 탐색 트리라고 할 수 있을까요? 뿌리 10, 오른쪽 자식 15, 15 의 왼쪽 자식이 **6** 인 트리로 생각해 보세요.',
         '10 의 오른쪽 아래에 있는 모든 값은 10 보다 커야 합니다.',
         ['안 된다. 6 은 10 의 오른쪽에 있다', '된다. 6 은 15 보다 작아 왼쪽에 있다', '된다. 잎에 있는 값은 상관없다', '안 된다. 15 의 자식이 하나밖에 없다'], 0,
         '바로 아래 자식만 보면 6 < 15 라 통과하지만, 6 을 찾을 때는 뿌리에서 왼쪽으로 가므로 영영 찾지 못합니다. 그래서 위에서 내려온 **범위**(여기서는 10 초과 15 미만)를 함께 들고 내려가거나, 중위 순회한 값이 계속 커지는지 봐야 합니다.')
b.choice('높이를 두 번 재는 코드',
         '`height(x)` 는 x 아래를 모두 훑어 높이를 구합니다. 균형을 확인하려고 **모든 마디에서** `height(왼쪽)` 과 `height(오른쪽)` 을 부르면, 한 줄로 늘어진 마디 1만 개에서 얼마나 걸릴까요?',
         '맨 위에서는 9,999개, 그다음에서는 9,998개를 훑습니다.',
         ['약 5천만 번', '약 1만 번', '약 2만 번', '약 13만 번'], 0,
         '1 + 2 + … + 9,999 ≈ 5천만으로 O(n²) 입니다. 아래에서 올라오며 **높이와 균형 여부를 한 번에** 돌려주면 마디마다 한 번이라 O(n) 입니다. 아래쪽 답을 버리고 위에서 다시 구하고 있지 않은지 보는 것이 트리 코드를 빠르게 하는 첫걸음입니다.')
b.fill('자식이 둘인 값 지우기',
       '이진 탐색 트리에서 자식이 둘인 마디를 지웁니다. 그 자리에 **오른쪽 아래에서 가장 작은 값**을 올립니다. 그 값을 찾는 코드의 빈칸을 채우세요.',
       '작은 값은 늘 왼쪽에 있습니다.',
       'at = right[x]\nwhile {0} in left:\n    at = {1}\n# at 이 x 의 자리로 올라간다',
       ['at', 'left[at]', 'x', 'right[at]', 'left[x]'], [0, 1],
       '오른쪽 아래의 최솟값은 왼쪽 아래의 모든 값보다 크고, 오른쪽의 나머지보다 작아 그 자리에 놓아도 순서가 지켜집니다. 왼쪽 아래의 최댓값을 올려도 됩니다. 이 값은 왼쪽 자식이 없으니 원래 자리에서 빼는 일은 쉽습니다.')

TREE = 'def tree(r, n, w, vals=None):\n    v = vals or [r.randint(1, 99) for _ in range(n)]\n    out = [[x, -1, -1] for x in v]; free = [(0, 1), (0, 2)]\n    for i in range(1, n):\n        p, s = free.pop(r.randrange(max(0, len(free) - w), len(free))); out[p][s] = i; free += [(i, 1), (i, 2)]\n    return out\n'

jfn(b, 'height_ok', '양쪽 높이가 비슷한 트리인가', 'nodes',
    r'''
이진 트리가 `nodes` 에 있습니다. `nodes[i]` 는 `[값, 왼쪽 자식 번호, 오른쪽 자식 번호]` 이고, 자식이 없으면 `-1` 입니다. 0 번이 뿌리입니다.

**모든 마디에서** 왼쪽 높이와 오른쪽 높이의 차이가 1 이하면 `True`, 아니면 `False` 를 반환하세요. 자식이 없는 쪽의 높이는 0 입니다.
''', r'''
1 ≤ `nodes` 의 길이 ≤ 2,000, 깊이 ≤ 500
''',
    [([[3, 1, 2], [9, -1, -1], [20, 3, 4], [15, -1, -1], [7, -1, -1]],),
     ([[1, 1, -1], [2, 2, -1], [3, -1, -1]],)],
    ['뿌리의 왼쪽 높이는 1, 오른쪽 높이는 2 라 차이가 1 이고, 나머지 마디도 차이가 0 이라 `True` 입니다.',
     '뿌리의 왼쪽 높이는 2, 오른쪽은 0 이라 차이가 2 입니다. `False` 입니다.'],
    '아래에서 위로 높이를 돌려주는 함수를 만드세요. 양쪽 높이를 받아 차이가 1 을 넘으면 "이미 깨졌다" 는 표시(예: `-1`)를 돌려주고, 위에서는 그 표시를 받으면 그대로 위로 넘깁니다.',
    r'''
def solution(nodes):
    def height(i):                       # 높이. 아래 어딘가가 깨졌으면 -1
        if i == -1:
            return 0
        a = height(nodes[i][1])
        b = height(nodes[i][2])
        if a == -1 or b == -1 or abs(a - b) > 1:
            return -1
        return max(a, b) + 1

    return height(0) != -1
''', r'''
마디마다 한 번씩 O(n)
이 조건을 넣고 지울 때마다 지키는 것이 AVL 트리다. 그러면 높이가 늘 log n 에 가깝다
''',
    TREE + r'''
def args(r):
    full = lambda n: [[i, 2 * i + 1 if 2 * i + 1 < n else -1, 2 * i + 2 if 2 * i + 2 < n else -1] for i in range(n)]
    bad = full(15); bad[7][1] = 15; bad += [[5, 16, -1], [6, -1, -1]]
    return [([[1, -1, -1]],), (full(2),), (full(2000),), (bad,), ([[0, 1, 2], [1, 3, -1], [2, -1, 4], [3, 5, -1], [4, -1, 6], [5, -1, -1], [6, -1, -1]],), ([[i, i + 1 if i < 400 else -1, -1] for i in range(401)],)] + [(tree(r, n, 99),) for n in (4, 5, 5, 6, 6, 7, 40)]
''', r'''
def slow(t):
    def h(i): return 0 if i < 0 else 1 + max(h(t[i][1]), h(t[i][2]))
    return all(abs(h(a) - h(b)) < 2 for _, a, b in t)
''')

jfn(b, 'valid_search_tree', '진짜 이진 탐색 트리인가', 'nodes',
    r'''
색인이 이진 트리로 `nodes` 에 있습니다. `nodes[i]` 는 `[값, 왼쪽 자식 번호, 오른쪽 자식 번호]` 이고, 자식이 없으면 `-1`, 0 번이 뿌리입니다.

모든 마디에서 **왼쪽 아래의 모든 값은 자기보다 작고, 오른쪽 아래의 모든 값은 자기보다 크면** `True`, 아니면 `False` 를 반환하세요. 같은 값이 있으면 `False` 입니다.
''', r'''
1 ≤ `nodes` 의 길이 ≤ 2,000, 깊이 ≤ 500
''',
    [([[5, 1, 2], [2, -1, -1], [8, 3, 4], [6, -1, -1], [9, -1, -1]],),
     ([[10, 1, 2], [5, -1, -1], [15, 3, -1], [6, -1, -1]],)],
    ['왼쪽의 2 는 5 보다 작고, 오른쪽의 8, 6, 9 는 모두 5 보다 큽니다. 8 의 양쪽도 맞아 `True` 입니다.',
     '6 은 15 보다 작지만 뿌리 10 의 오른쪽 아래에 있어 `False` 입니다.'],
    '`check(i, low, high)` 를 "마디 i 아래가 모두 low 초과 high 미만인가" 로 만드세요. 왼쪽으로 내려갈 때는 위쪽 한계가 내 값이 되고, 오른쪽으로 내려갈 때는 아래쪽 한계가 내 값이 됩니다. 처음 한계는 `-inf` 와 `inf` 입니다.',
    r'''
def solution(nodes):
    def check(i, low, high):             # i 아래의 값이 모두 low 와 high 사이인가
        if i == -1:
            return True
        x, left, right = nodes[i]
        if not low < x < high:
            return False
        return check(left, low, x) and check(right, x, high)

    return check(0, -inf, inf)
''', r'''
O(n). 중위 순회한 값이 앞보다 늘 큰지 보아도 된다
''',
    TREE + r'''
def order(t):
    out, st, i = [], [], 0
    while st or i >= 0:
        while i >= 0: st.append(i); i = t[i][1]
        i = st.pop(); out.append(i); i = t[i][2]
    return out
def args(r):
    out = [([[1, -1, -1]],), ([[1, 1, -1], [1, -1, -1]],), ([[2, 1, -1], [3, -1, -1]],), ([[2, 1, -1], [1, -1, 2], [3, -1, -1]],)]
    for n, k in ((5, 0), (7, 1), (9, 0), (20, 1), (50, 1), (300, 0), (2000, 0), (2000, 1)):
        t = tree(r, n, 99); o = order(t)
        for v, i in enumerate(o): t[i][0] = v * 3
        if k: a = r.randrange(n - 2); t[o[a]][0], t[o[a + 2]][0] = t[o[a + 2]][0], t[o[a]][0]
        out.append((t,))
    return out
''', r'''
def slow(t):
    def under(i): return [] if i < 0 else [t[i][0]] + under(t[i][1]) + under(t[i][2])
    return all(all(x < v for x in under(a)) and all(x > v for x in under(b)) for v, a, b in t)
''')

b.choice('무엇을 먼저 넣느냐',
         '1 부터 7 까지를 빈 이진 탐색 트리에 넣어 **세 층짜리 꽉 찬 트리**를 만들려고 합니다. 균형은 자동으로 잡히지 않습니다. 가장 먼저 넣어야 하는 값은 무엇인가요?',
         '맨 처음 넣은 값은 뿌리가 되어 움직이지 않습니다. 양쪽에 몇 개씩 있어야 할까요?',
         ['4', '1', '7', '아무 값이나 괜찮다'], 0,
         '뿌리의 왼쪽에 세 개, 오른쪽에 세 개가 있어야 하니 가운데 값 4 입니다. 그다음은 2 와 6 입니다. 1 부터 차례로 넣으면 일곱 층짜리 한 줄이 됩니다. 같은 값을 넣어도 **순서가 모양을 정하고**, 모양이 속도를 정합니다. 실제 색인은 어떤 순서로 넣어도 낮게 유지되도록 스스로 균형을 잡습니다.')

jfn(b, 'remove_key', '이진 탐색 트리에서 값 지우기', 'keys, gone',
    r'''
빈 이진 탐색 트리에 `keys` 를 차례로 넣습니다(작으면 왼쪽, 크면 오른쪽, 균형은 잡지 않음). 그다음 `gone` 의 값을 차례로 지웁니다. 트리에 없는 값이면 넘어갑니다.

- 자식이 없으면 그냥 없앱니다.
- 자식이 하나면 그 자식을 자기 자리로 올립니다.
- 자식이 둘이면 **오른쪽 아래에서 가장 작은 값**을 자기 자리에 놓고, 그 값을 원래 자리에서 지웁니다.

남은 트리를 **전위 순회**(나, 왼쪽, 오른쪽)한 값을 담아 반환하세요.
''', r'''
0 ≤ `keys` 의 길이 ≤ 1,000 (서로 다른 정수), 트리의 깊이 ≤ 200
0 ≤ `gone` 의 길이 ≤ 1,000
''',
    [([50, 30, 70, 60, 80, 65], [50]),
     ([2, 1], [2, 9])],
    ['50 의 오른쪽 아래(70, 60, 80, 65)에서 가장 작은 60 이 올라갑니다. 60 이 있던 자리에는 그 자식 65 가 올라갑니다. 전위로 `60`, `30`, `70`, `65`, `80` 입니다.',
     '2 는 자식이 왼쪽 하나라 `1` 이 올라옵니다. 9 는 없어 넘어갑니다.'],
    '마디를 `[값, 왼쪽, 오른쪽]` 리스트로 두고, 지우는 함수가 **"지운 뒤의 이 부분 트리"를 돌려주게** 하면 깔끔합니다. `node[1] = remove(node[1], x)` 처럼 돌려받은 것을 그 자리에 다시 답니다. 자식이 하나뿐인 경우는 다른 쪽 자식을 돌려주기만 하면 됩니다.',
    r'''
def solution(keys, gone):
    def insert(node, x):
        if node is None:
            return [x, None, None]       # [값, 왼쪽, 오른쪽]
        side = 1 if x < node[0] else 2
        node[side] = insert(node[side], x)
        return node

    def remove(node, x):                 # x 를 지운 뒤의 부분 트리
        if node is None:
            return None
        if x < node[0]:
            node[1] = remove(node[1], x)
        elif x > node[0]:
            node[2] = remove(node[2], x)
        elif node[1] is None:
            return node[2]
        elif node[2] is None:
            return node[1]
        else:
            low = node[2]
            while low[1] is not None:
                low = low[1]
            node[0] = low[0]             # 오른쪽의 최솟값을 이 자리에
            node[2] = remove(node[2], low[0])
        return node

    def walk(node):
        return [] if node is None else [node[0]] + walk(node[1]) + walk(node[2])

    root = None
    for x in keys:
        root = insert(root, x)
    for x in gone:
        root = remove(root, x)
    return walk(root)
''', r'''
넣기와 지우기 모두 트리의 높이만큼 걸린다
왼쪽이 없을 때 오른쪽을 돌려주는 한 줄이 "자식이 없음" 과 "오른쪽만 있음" 을 함께 처리한다
''',
    r'''
def args(r):
    out = [([], [1]), ([1], [1]), ([2, 1, 3], [2, 3, 1]), ([5, 2, 8, 9], [5]), ([5, 2, 9, 7, 6], [5, 6])]
    for n, m in ((7, 2), (12, 4), (30, 12), (300, 150), (1000, 900)):
        k = r.sample(range(3 * n), n); out.append((k, r.sample(k, m) + [r.randrange(3 * n) for _ in range(2)]))
    return out
''', r'''
def slow(keys, gone):
    L, R, P, root = {}, {}, {}, None
    for x in keys:
        if root is None: root = x; continue
        at = root
        while True:
            s = L if x < at else R
            if at not in s: s[at] = x; P[x] = at; break
            at = s[at]
    def put(old, new):                  # old 자리에 new(없으면 None)를 단다
        nonlocal root
        p = P.pop(old, None)
        if p is None: root = new
        else:
            s = L if L.get(p) == old else R
            if new is None: del s[p]
            else: s[p] = new
        if new is not None:
            if p is None: P.pop(new, None)
            else: P[new] = p
    here = set(keys)
    for x in gone:
        if x not in here: continue
        here.discard(x)
        if x in L and x in R:
            m = R[x]
            while m in L: m = L[m]
            put(m, R.pop(m, None))
            put(x, m)
            for s in (L, R):
                if x in s: s[m] = s.pop(x); P[s[m]] = m
        else:
            put(x, L.get(x, R.get(x))); L.pop(x, None); R.pop(x, None)
    out, st = [], [root]
    while st:
        x = st.pop()
        if x is None: continue
        out.append(x); st += [R.get(x), L.get(x)]
    return out
''')

b.choice('값을 다 알아도 모양은 모른다',
         '이진 탐색 트리를 중위 순회(왼쪽, 나, 오른쪽)했더니 `1, 2, 3` 이 나왔습니다. 이런 트리의 모양은 몇 가지일까요?',
         '뿌리가 1 일 때, 2 일 때, 3 일 때로 나눠 그려 보세요.',
         ['5가지', '1가지', '3가지', '6가지'], 0,
         '뿌리가 1 이면 2가지, 2 면 1가지, 3 이면 2가지로 모두 5가지입니다. 이진 탐색 트리의 중위 순회는 **늘 정렬된 값**이라 모양을 전혀 알려 주지 않습니다. 반대로 전위 순회(나 먼저)만 저장해 두면, 그 순서대로 다시 넣어 원래 모양을 그대로 되살릴 수 있습니다. 백업할 때 어떤 순서로 적느냐가 중요한 까닭입니다.')

jfn(b, 'heaviest_path', '어디서든 시작하는 가장 무거운 길', 'nodes',
    r'''
거점이 이진 트리로 이어져 있고, 거점마다 이익(음수면 손해)이 있습니다. `nodes[i]` 는 `[이익, 왼쪽 자식 번호, 오른쪽 자식 번호]` 이고 자식이 없으면 `-1`, 0 번이 뿌리입니다.

이어진 거점들을 **한 번씩만 지나는 길**의 이익 합 중 가장 큰 값을 반환하세요. 길은 어디서 시작하고 끝나도 되고, 뿌리를 지나지 않아도 됩니다. 거점을 적어도 하나는 지나야 합니다.
''', r'''
1 ≤ `nodes` 의 길이 ≤ 2,000, 깊이 ≤ 500
-1,000 ≤ 이익 ≤ 1,000
''',
    [([[-10, 1, 2], [9, -1, -1], [20, 3, 4], [15, -1, -1], [7, -1, -1]],),
     ([[-3, -1, -1]],)],
    ['15 → 20 → 7 로 `42` 입니다. 뿌리 −10 을 지나면 오히려 줄어듭니다.',
     '하나는 지나야 하니 `-3` 입니다.'],
    '마디마다 두 가지 값이 필요합니다. 위로 돌려줄 값은 "나에서 시작해 **한쪽으로만** 내려가는 가장 무거운 길" 입니다. 그리고 답의 후보는 "왼쪽 + 나 + 오른쪽" 입니다. 아래쪽 길이 음수면 안 가는 것이 나으니 0 으로 봅니다.',
    r'''
def solution(nodes):
    best = -inf

    def down(i):                         # i 에서 한쪽으로 내려가는 가장 무거운 길
        nonlocal best
        if i == -1:
            return 0
        x, left, right = nodes[i]
        a = max(0, down(left))           # 손해면 가지 않는다
        b = max(0, down(right))
        best = max(best, a + x + b)      # i 에서 꺾이는 길
        return x + max(a, b)

    down(0)
    return best
''', r'''
O(n). 길마다 가장 높은 거점이 하나뿐이니, 거점마다 "여기서 꺾이는 길" 만 보면 모든 길을 본 것이다
이익을 모두 1 로 두면 트리의 지름(가장 긴 길)이 된다
''',
    TREE + r'''
def args(r):
    out = [([[5, 1, -1], [-9, 2, -1], [6, -1, -1]],), ([[-2, 1, -1], [-1, -1, -1]],), ([[1, 1, 2], [2, -1, -1], [3, -1, -1]],)]
    for n, w, lo in ((5, 9, -9), (9, 9, -9), (30, 3, -20), (120, 99, -30), (120, 2, -5)): out.append((tree(r, n, w, [r.randint(lo, 10) for _ in range(n)]),))
    return out + [([[r.randint(-1000, 1000), i + 1 if i < 480 else -1, -1] for i in range(481)],)]
''', r'''
def slow(t):
    g = [[] for _ in t]
    for i, (_, a, b) in enumerate(t):
        for c in (a, b):
            if c >= 0: g[i].append(c); g[c].append(i)
    best = -10 ** 9
    for s in range(len(t)):
        st = [(s, -1, t[s][0])]
        while st:
            v, p, w = st.pop(); best = max(best, w)
            st += [(u, v, w + t[u][0]) for u in g[v] if u != p]
    return best
''')

if __name__ == '__main__':
    preview(b)
