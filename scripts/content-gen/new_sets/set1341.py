import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1341: 알고리즘 단원 206(트리 순회·이진 탐색 트리) 첫 실습 3개. 이론 1322 와 실습 1756 사이.
# 겹침: 1756 은 순회 기록으로 되살리기·들어가고 나온 시각, 여기는 순회와 넣기·찾기 자체.
b = SetBuilder(1341, '트리 첫 실습: 세 가지 순회, 층마다 보기, 이진 탐색 트리',
               '트리를 훑는 코드를 직접 써 봅니다. 같은 트리를 전위·중위·후위로 훑어 차이를 눈으로 보고, 조직도를 층마다 나눠 모으고, 이진 탐색 트리에 값을 넣고 찾으며 지나간 길을 적습니다. 핵심 몇 줄만 채우면 됩니다.',
               'linux', '알고리즘', 206, 206, '🌱',
               [{"title": "Wikipedia: Tree traversal", "url": "https://en.wikipedia.org/wiki/Tree_traversal"},
                {"title": "Wikipedia: Binary search tree", "url": "https://en.wikipedia.org/wiki/Binary_search_tree"}], 1341)
b.use_case = '폴더, 조직도, 데이터베이스 색인처럼 트리로 된 것을 어떤 순서로 훑어야 하는지 스스로 고를 수 있어요.'

fn(b, 'three_walks', '전위·중위·후위로 훑기', 'nodes',
    r'''
이진 트리가 `nodes` 에 `[이름, 왼쪽 자식, 오른쪽 자식]` 으로 들어 있습니다. 자식이 없으면 `"-"` 이고, 첫 원소가 뿌리입니다.

세 가지 순서로 훑은 이름을 `[전위, 중위, 후위]` 로 반환하세요.

- 전위: 나, 왼쪽, 오른쪽
- 중위: 왼쪽, 나, 오른쪽
- 후위: 왼쪽, 오른쪽, 나
''', r'''
1 ≤ `nodes` 의 길이 ≤ 500, 깊이 ≤ 200
''',
    [([['A', 'B', 'C'], ['B', 'D', '-'], ['C', '-', '-'], ['D', '-', '-']],),
     ([['A', '-', 'B'], ['B', '-', '-']],)],
    ['뿌리 A 의 왼쪽에 B(그 왼쪽에 D), 오른쪽에 C 가 있습니다.\n\n- 전위: `A`, `B`, `D`, `C`\n- 중위: D, B, A, C\n- 후위: D, B, C, A',
     '왼쪽이 비어 있어 전위와 중위는 `A`, `B` 로 같고, 후위만 B, A 입니다.'],
    '세 가지 모두 왼쪽에 들어가고 오른쪽에 들어가는 것은 같습니다. **나를 담는 때**만 다릅니다. 왼쪽에 들어가기 전에 `pre`, 왼쪽과 오른쪽 사이에 `mid`, 오른쪽에서 나온 뒤에 `post` 에 담으면 됩니다.',
    r'''
def solution(nodes):
    left, right = {}, {}
    for name, l, r in nodes:
        left[name], right[name] = l, r
    pre, mid, post = [], [], []

    def walk(name):
        if name == '-':                # 자식이 없는 자리
            return
        #< 왼쪽과 오른쪽에 들어가면서 pre, mid, post 에 알맞은 때 담기
        pre.append(name)
        walk(left[name])
        mid.append(name)
        walk(right[name])
        post.append(name)
        #>

    walk(nodes[0][0])
    return [pre, mid, post]
''', r'''
노드마다 한 번 들어가므로 O(n)
전위는 목차 찍기, 중위는 이진 탐색 트리에서 작은 값부터, 후위는 폴더 크기처럼 자식 결과가 먼저 필요한 일에 쓴다
''',
    gen=r'''
def cases():
    r = random.Random(1)
    def g(n):
        ch = {0: ['-', '-']}; order = [0]
        for i in range(1, n):
            while True:
                p = r.choice(order); s = r.randint(0, 1)
                if ch[p][s] == '-': break
            ch[p][s] = 'n%d' % i; ch[i] = ['-', '-']; order.append(i)
        o = order[1:]; r.shuffle(o)
        return ''.join('n%d %s %s\n' % (i, *ch[i]) for i in [0] + o)
    line = ''.join('c%d c%d -\n' % (i, i + 1) for i in range(150)) + 'c150 - -\n'
    return ['a - -\n', 'a - b\nb - -\n', line, g(3), g(20), g(500)]
''',
    read='([x.split() for x in L],)', show='"\\n".join(" ".join(map(str, x)) for x in r)', big=False,
    brute=r'''
import sys
L = [x.split() for x in sys.stdin.read().splitlines()]
if L:
    t = {a: (b, c) for a, b, c in L}
    for k in range(3):
        st, out = [L[0][0]], []
        seen = set()
        while st:
            x = st.pop()
            if x == '-': continue
            if x in seen: out.append(x); continue
            seen.add(x); a, b = t[x]; o = [a, b]; o.insert(k, x)
            st += o[::-1]
        print(*out)
''')

fn(b, 'levels', '조직도를 층마다 모으기', 'people',
    r'''
회사 조직도가 `people` 에 `[이름, 윗사람]` 으로 들어 있습니다. 대표는 윗사람이 `"-"` 이고 한 명입니다.

대표부터 시작해 **같은 층의 사람을 한 리스트에** 담아, 층마다의 리스트를 차례로 반환하세요. 한 층 안에서는 윗층에 놓인 순서대로 윗사람을 보며 그 직속을 놓고, 같은 윗사람의 직속끼리는 `people` 에 나온 순서대로 놓습니다.
''', r'''
1 ≤ `people` 의 길이 ≤ 1,000 (순서는 뒤섞여 있을 수 있음)
''',
    [([['han', 'kim'], ['kim', '-'], ['lee', 'kim'], ['choi', 'lee'], ['park', 'han']],),
     ([['kim', '-']],)],
    ['- 대표 `kim`\n- kim 의 직속 `han`, `lee`\n- han 의 직속 `park`, 이어서 lee 의 직속 `choi`',
     '대표 `kim` 한 명뿐인 한 층입니다.'],
    '`under.get(name, [])` 은 그 사람의 직속 목록이고, 직속이 없으면 빈 목록입니다. 지금 층 사람들을 차례로 보며 `below.extend(…)` 로 이어 붙이면 다음 층이 됩니다. 다음 층이 비면 반복이 끝납니다.',
    r'''
def solution(people):
    under = {}                         # 윗사람 -> 직속 목록
    for name, boss in people:
        under.setdefault(boss, []).append(name)
    level = under['-']                 # 맨 위 층
    answer = []
    while level:
        answer.append(level)
        below = []
        #< level 의 사람마다 직속을 below 에 잇기
        for name in level:
            below.extend(under.get(name, []))
        #>
        level = below
    return answer
''', r'''
사람마다 한 번씩 보므로 O(n). 너비 우선 탐색을 층으로 끊은 것이다
재귀로 깊이를 들고 다니며 층별 목록에 넣어도 같은 결과가 나온다
''',
    gen=r'''
def cases():
    r = random.Random(2)
    def g(n, w):
        o = ['p0 -'] + ['p%d p%d' % (i, r.randint(max(0, i - w), i - 1)) for i in range(1, n)]
        r.shuffle(o); return '\n'.join(o) + '\n'
    return ['a -\n', 'b a\nc b\na -\n', g(6, 9), g(30, 5), g(200, 1), g(1000, 100)]
''',
    read='([x.split() for x in L],)', show='"\\n".join(" ".join(map(str, x)) for x in r)', big=False,
    brute=r'''
import sys
L = [x.split() for x in sys.stdin.read().splitlines()]
rows = []
def go(p, d):
    for a, b in L:
        if b == p:
            if len(rows) == d: rows.append([])
            rows[d].append(a); go(a, d + 1)
sys.setrecursionlimit(5000)
go('-', 0)
for x in rows: print(*x)
''')

fn(b, 'bst_path', '이진 탐색 트리에 넣고 찾기', 'values, target',
    r'''
빈 이진 탐색 트리에 `values` 를 차례로 넣습니다. 작은 값은 왼쪽, 큰 값은 오른쪽으로 내려가 빈 자리에 달고, 이미 있는 값은 넣지 않습니다. 균형은 잡지 않습니다.

이 트리에서 `target` 을 찾을 때 **지나가는 값**을 뿌리부터 차례로 담아 반환하세요. 찾으면 그 값까지 담고, 없으면 더 내려갈 곳이 없을 때까지 담습니다.
''', r'''
0 ≤ `values` 의 길이 ≤ 1,000
''',
    [([50, 30, 70, 40], 40),
     ([50, 30, 70, 40], 60)],
    ['40 은 `50` 보다 작아 왼쪽 `30`, 30 보다 커서 오른쪽 `40` 입니다.',
     '60 은 `50` 보다 커서 오른쪽 `70`, 70 보다 작아 왼쪽인데 비어 있어 멈춥니다.'],
    '지금 값 `at` 을 `path` 에 담고, 찾는 값이면 멈춥니다. 찾는 값이 작으면 `left.get(at)`, 크면 `right.get(at)` 으로 내려갑니다. 자식이 없으면 `get` 이 `None` 을 주니 반복이 끝납니다. 위의 넣기도 똑같이 내려가니 참고하세요.',
    r'''
def solution(values, target):
    left, right = {}, {}               # 값 -> 왼쪽·오른쪽 자식 값
    root = values[0] if values else None
    for x in values:                   # 넣기: 빈 자리를 만날 때까지 내려간다
        at = root
        while at != x:
            side = left if x < at else right
            if at not in side:
                side[at] = x
            at = side[at]

    path = []
    at = root
    #< at 이 None 이 되거나 target 을 만날 때까지 내려가며 path 에 담기
    while at is not None:
        path.append(at)
        if at == target:
            break
        at = left.get(at) if target < at else right.get(at)
    #>
    return path
''', r'''
걸음 수는 트리의 높이다. 고르게 넣으면 log n 쯤이지만, 정렬된 값을 차례로 넣으면 한 줄이 되어 n 걸음이다
숨은 테스트에도 정렬된 값이 들어 있다. 실제 색인은 그래서 균형 트리나 B 트리를 쓴다
''',
    gen=r'''
def cases():
    r = random.Random(3)
    def g(n, m): return ''.join('%s %d\n' % (r.choice(['add', 'add', 'find']), r.randint(-m, m)) for _ in range(n))
    return ['find 3\n', 'add 0\nfind 0\nfind 1\n', 'add 5\nadd 5\nfind 5\n', ''.join('add %d\n' % i for i in range(60)) + 'find 59\nfind 99\n', g(20, 8), g(300, 50), g(1000, 5000)]
_c = cases
def cases():
    out = []
    for c in _c():
        ls = [x for x in c.split('\n') if x.strip()]
        out += ['\n'.join([y for y in ls[:i] if y[0] == 'a'] + [x]) + '\n' for i, x in enumerate(ls) if x[0] == 'f'][-4:]
    return out[-40:]
''',
    read='(I([p.split()[1] for p in L[:-1]]), int(L[-1].split()[1]))', show='" ".join(map(str, r))', big=False,
    brute=r'''
import sys, io, contextlib
def solve(x):
    import sys
    sys.stdin, out = io.StringIO(x), io.StringIO()
    with contextlib.redirect_stdout(out):
        import sys
        seq = []
        for l in sys.stdin.read().splitlines():
            c, x = l.split(); x = int(x)
            if c == 'add':
                if x not in seq: seq.append(x)
            else:  # 지나는 값: 넣은 순서로 보며, 지금까지의 구간을 더 좁히는 값만
                lo, hi, p = float('-inf'), float('inf'), []
                for v in seq:
                    if lo < v < hi:
                        p.append(v)
                        if v == x: break
                        if v < x: lo = v
                        else: hi = v
                print(*p, 'ok' if x in seq else 'none')
    return out.getvalue()
_s = solve
def solve(x): return ' '.join(_s(x).split()[:-1])
''')

if __name__ == '__main__':
    preview(b)
