import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_kit import lab
# 세트 1756: 알고리즘 단원 206(트리와 이진 탐색 트리) 코드 편집기 실습 3개. 이론은 1322.
# 겹침: 1180(아래에 매달린 수)·1314(가장 먼 두 장비)·1309(같은 디렉터리)와 달리 BST 에 넣을 때의 깊이, 순회 두 개로 트리 되살리기, 들어간/나온 번호로 상하 관계 답하기.
b = SetBuilder(1756, '트리로 풀기: 넣은 자리의 깊이, 순회 두 개로 되살리기, 조직도 상하 관계',
               '편집기에 파이썬 코드를 써서 트리를 다룹니다. 한 줄로 기울 수 있는 이진 탐색 트리에서 값마다 놓인 깊이를 트리를 따라가지 않고 구하고, 전위·중위 순회 기록만으로 트리를 되살려 후위 순회를 내고, 조직도의 상하 관계 수만 건을 번호 비교로 답합니다. 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 206, 206, '🌳',
               [{"title": "Wikipedia: Binary search tree", "url": "https://en.wikipedia.org/wiki/Binary_search_tree"},
                {"title": "Wikipedia: Tree traversal", "url": "https://en.wikipedia.org/wiki/Tree_traversal"}], 1756)
b.use_case = '깊이가 수만 겹인 폴더·조직도에서도 재귀 한도에 걸리지 않고, 상하 관계 같은 질문을 바로 답하게 만들 수 있어요.'

lab(b, chk, 'bst_depth', '이진 탐색 트리에서 놓인 깊이',
    '균형을 잡지 않는 이진 탐색 트리에 서로 다른 번호를 차례로 넣습니다. 첫 번호가 뿌리(깊이 0)이고, 다음 번호는 뿌리부터 작으면 왼쪽, 크면 오른쪽으로 내려가 빈자리에 놓입니다.\n\n'
    '입력 첫 줄은 `n`, 둘째 줄은 넣는 순서대로 번호 n 개입니다. 첫 줄에 넣은 순서대로 각 번호가 놓인 깊이를 공백으로 이어 출력하고, 둘째 줄에 `height H`(가장 깊은 깊이)를 출력하세요.'
    '\n\n입력 크기: n ≤ 160,000',
    '커지는 순서로 들어오면 트리가 한 줄이 되어, 진짜로 내려가면 O(n²) 입니다. 새 번호는 **이미 있는 번호 중 바로 아래 크기와 바로 위 크기** 둘 중 하나의 자식이 됩니다. 둘 중 더 깊은 쪽의 자식입니다. 정렬된 목록과 `bisect` 로 이웃을 찾으세요.',
    r'''
import sys
from bisect import bisect_left

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    keys, depth, out = [], {}, []
    for x in data[1:]:
        i = bisect_left(keys, x)
        d = -1                              # 이웃이 없으면 뿌리: 깊이 0
        if i > 0:
            d = depth[keys[i - 1]]
        if i < len(keys):
            d = max(d, depth[keys[i]])
        depth[x] = d + 1
        keys.insert(i, x)
        out.append(d + 1)
    print(*out)
    print('height', max(out))

main()
''',
    '두 이웃은 한쪽이 다른 쪽의 조상이다. 더 깊은 쪽의 비어 있는 자리가 새 번호의 자리\nkeys.insert 는 뒤를 밀지만 메모리 복사라 10만 개 정도는 빠르다. 더 크면 거꾸로 지워 가며 연결 리스트로 이웃을 구한다',
    '7\n50 30 70 40 45 80 20\n',
    r'''
def cases():
    r = random.Random(1)
    f = lambda a: f'{len(a)}\n{" ".join(map(str, a))}\n'
    return [f([5]), f([1, 2, 3]), f([3, 2, 1]), f([5, 1, 4, 2, 3])] + [f(r.sample(range(1, 2 * k + 1), n)) for n, k in ((10, 20), (60, 100), (800, 10 ** 9))] + [f(list(range(200)))]
def big():
    r = random.Random(2); a = list(range(0, 160000))
    for _ in range(1500):
        i = r.randrange(159000); j = i + r.randrange(900); a[i], a[j] = a[j], a[i]
    return f'{len(a)}\n{" ".join(map(str, a))}\n'
''', r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    L, R, root, o = {}, {}, d[1], [0]
    for x in d[2:]:
        u, k = root, 1
        while True:
            t = L if x < u else R
            if u not in t: t[u] = x; break
            u = t[u]; k += 1
        o.append(k)
    print(*o); print('height', max(o))
''', why='45 는 이웃인 40(깊이 2)과 50(깊이 0) 중 더 깊은 40 의 자식이라 깊이 3 입니다')

lab(b, chk, 'rebuild_tree', '순회 기록 두 개로 트리 되살리기',
    '백업에 이진 트리의 **전위 순회**(자신 → 왼쪽 → 오른쪽)와 **중위 순회**(왼쪽 → 자신 → 오른쪽) 기록만 남았습니다. 트리를 되살려 **후위 순회**(왼쪽 → 오른쪽 → 자신)를 출력하세요. 번호는 모두 다릅니다.\n\n'
    '입력 첫 줄은 `n`, 둘째 줄은 전위 순회, 셋째 줄은 중위 순회입니다. 첫 줄에 후위 순회를 공백으로 이어, 둘째 줄에 `leaves L`(자식이 없는 노드 수)을 출력하세요. 트리의 높이는 n 까지 될 수 있습니다.'
    '\n\n입력 크기: n ≤ 100,000',
    '전위의 첫 값이 뿌리이고, 중위에서 그 값의 왼쪽이 왼쪽 트리, 오른쪽이 오른쪽 트리입니다. 자리를 매번 찾거나 목록을 잘라 복사하면 O(n²) 이니, 중위의 자리를 사전에 적고 범위(시작·끝)만 들고 다니세요. 한 줄로 긴 트리에서는 재귀가 한도에 걸리니 스택을 직접 쓰세요. 후위는 "자신 → 오른쪽 → 왼쪽" 으로 훑은 것을 뒤집은 것입니다.',
    r'''
import sys

def main():
    data = sys.stdin.read().split()
    if not data:
        return
    n = int(data[0])
    pre, ino = data[1:1 + n], data[1 + n:]
    where = {x: i for i, x in enumerate(ino)}
    out, leaves = [], 0
    stack = [(0, 0, n)]                      # (전위에서 뿌리 자리, 중위 범위 시작, 크기)
    while stack:
        p, lo, size = stack.pop()
        if size == 0:
            continue
        x = pre[p]
        out.append(x)                        # 자신 → 오른쪽 → 왼쪽 순서로 모은다
        left = where[x] - lo
        if size == 1:
            leaves += 1
            continue
        stack.append((p + 1, lo, left))                              # 나중에 꺼냄: 왼쪽
        stack.append((p + 1 + left, lo + left + 1, size - left - 1))   # 먼저 꺼냄: 오른쪽
    print(*reversed(out))
    print('leaves', leaves)

main()
''',
    '노드마다 사전 찾기 한 번: O(n). 목록을 자르지 않고 범위만 넘긴다\n전위와 후위만으로는 자식이 하나일 때 왼쪽인지 오른쪽인지 알 수 없다. 중위가 꼭 있어야 한다',
    '6\n4 2 1 3 6 5\n1 2 3 4 5 6\n',
    r'''
def gen(r, n, skew):
    ids = r.sample(range(1, 10 * n + 1), n); pre, ino, st, k = [], [], [(n, None)], 0
    while st:
        m, x = st.pop()
        if x is not None: ino.append(x); continue
        if m == 0: continue
        x = ids[k]; k += 1; pre.append(x)
        l = r.choice([0, m - 1]) if r.random() < skew else r.randint(0, m - 1)
        st += [(m - 1 - l, None), (0, x), (l, None)]
    return f'{n}\n{" ".join(map(str, pre))}\n{" ".join(map(str, ino))}\n'
def cases():
    r = random.Random(3)
    return ['1\n7\n7\n', '2\n1 2\n2 1\n', '2\n1 2\n1 2\n'] + [gen(r, n, s) for n, s in ((5, 0), (12, .3), (100, .2), (900, .9), (700, 1))]
def big(): return gen(random.Random(4), 100000, .9995)
''', r'''
import sys
sys.setrecursionlimit(5000)
d = sys.stdin.read().split()
if d:
    n = int(d[0]); lv = 0; pre = d[1:n + 1]; ino = d[n + 1:]
    if n > 3000:
        # 재귀 대신: 후위를 알 때까지 자리를 매번 찾는다
        st, o = [(pre, ino)], []
        while st:
            p, i = st.pop()
            if not p: continue
            k = i.index(p[0]); o.append(p[0]); lv += len(p) == 1
            st += [(p[1:k + 1], i[:k]), (p[k + 1:], i[k + 1:])]
        o.reverse()
    else:
        def go(p, i):
            global lv
            if not p: return []
            k = i.index(p[0]); lv += len(p) == 1
            return go(p[1:k + 1], i[:k]) + go(p[k + 1:], i[k + 1:]) + [p[0]]
        o = go(pre, ino)
    print(*o); print('leaves', lv)
''', why='뿌리 4 의 왼쪽은 {1,2,3}, 오른쪽은 {5,6} 이고 잎은 1, 3, 5 입니다')

lab(b, chk, 'org_chart', '조직도에서 상하 관계 답하기',
    '사원 n 명(1번이 대표)의 조직도입니다. 질문 `A B` 마다 답하세요.\n\n- A 가 B 의 윗사람(바로 위뿐 아니라 그 위로도)이면 `above`\n- B 가 A 의 윗사람이면 `below`\n- 둘 다 아니면 `none`(A 와 B 가 같으면 `same`)\n\n'
    '입력 첫 줄은 `n q`, 둘째 줄은 2번부터 n번까지의 바로 윗사람 번호 n−1 개(n = 1 이면 빈 줄), 다음 q 줄은 질문입니다. 윗사람 번호가 자신보다 작다는 보장은 없습니다.'
    '\n\n입력 크기: n ≤ 100,000, q ≤ 60,000',
    '질문마다 위로 거슬러 올라가면 조직이 깊을 때 느립니다. 대표부터 깊이 우선으로 한 번 훑으며 들어간 번호와 나온 번호를 적으면, "A 가 B 의 윗사람" 은 `in[A] < in[B] ≤ out[A]` 입니다. 재귀 대신 스택을 쓰세요. 들어간 순서의 **반대로** 훑으면 아래에 있는 사람 수를 위로 더해 out 을 구할 수 있습니다.',
    r'''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, q = data[0], data[1]
    boss = [0, 0] + data[2:2 + n - 1]
    team = [[] for _ in range(n + 1)]
    for x in range(2, n + 1):
        team[boss[x]].append(x)
    first, size, order = [0] * (n + 1), [1] * (n + 1), []
    stack = [1]
    while stack:                              # 전위 순서로 번호 주기
        x = stack.pop()
        first[x] = len(order)
        order.append(x)
        stack.extend(team[x])
    for x in reversed(order):                 # 아래에서 위로 인원 더하기
        size[boss[x]] += size[x]
    out, ask = [], data[1 + n:]
    for k in range(0, 2 * q, 2):
        a, c = ask[k], ask[k + 1]
        if a == c:
            out.append('same')
        elif first[a] < first[c] < first[a] + size[a]:
            out.append('above')
        elif first[c] < first[a] < first[c] + size[c]:
            out.append('below')
        else:
            out.append('none')
    if out:
        print('\n'.join(out))

main()
''',
    '한 사람 아래 전체가 번호로 연속한 구간이 된다(오일러 투어). 준비 O(n), 질문 O(1)\n스택으로 훑어도 한 사람의 아래를 모두 꺼낸 뒤에야 옆 사람을 꺼내므로 구간이 끊기지 않는다',
    '6 5\n1 1 2 2 3\n1 5\n4 2\n4 5\n3 3\n2 6\n',
    r'''
def gen(r, n, q, deep):
    ids = list(range(2, n + 1)); r.shuffle(ids); ids = [1] + ids; p = [0] * (n + 1)
    for i in range(1, n): p[ids[i]] = ids[max(0, i - r.randint(1, deep))]
    def ask():
        a = r.randint(1, n); c = a
        if r.random() < .5:
            for _ in range(r.randint(0, 6)): c = p[c] or c
        else: c = r.randint(1, n)
        return (a, c) if r.random() < .5 else (c, a)
    return f'{n} {q}\n{" ".join(map(str, p[2:]))}\n' + ''.join('%d %d\n' % ask() for _ in range(q))
def cases():
    r = random.Random(5)
    return ['1 1\n\n1 1\n', '2 2\n1\n1 2\n2 1\n', gen(r, 5, 12, 5), gen(r, 40, 80, 4), gen(r, 500, 300, 2), gen(r, 800, 300, 800)]
def big(): return gen(random.Random(6), 100000, 60000, 3)
''', r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    n, q = d[:2]; p = [0, 0] + d[2:n + 1]; k = d[n + 1:]
    def up(a, b):
        while b:
            b = p[b]
            if a == b: return True
        return False
    for i in range(q):
        a, b = k[2 * i:2 * i + 2]
        print('same' if a == b else 'above' if up(a, b) else 'below' if up(b, a) else 'none')
''', why='1 아래에 2, 3 이, 2 아래에 4, 5 가, 3 아래에 6 이 있습니다. 4 와 5 는 같은 윗사람을 둔 동료입니다')

if __name__ == '__main__':
    preview(b)
