import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_kit import lab
# 세트 1759: 알고리즘 단원 209(고급 그래프) 코드 편집기 실습 4개. 이론은 1325. 강한 연결 요소는 1314 가 실습이라 여기서는 다시 다루지 않는다.
# 겹침: 1314 는 "장비를 하나씩 끌 때 섬 수", 여기 weak_links 는 끊기면 나뉘는 "회선"과 나뉘는 크기.
b = SetBuilder(1759, '고급 그래프로 풀기: 이중화 안 된 회선, 모든 구간 한 번씩, 작업 짝짓기, 최대 전송량',
               '편집기에 파이썬 코드를 써서 네트워크의 약한 고리를 찾고 가장 많이 짝짓고 흘려보냅니다. 끊기면 네트워크가 나뉘는 회선(단절선)을 한 번 훑어 찾고, 모든 순찰 구간을 한 번씩 지나는 길(오일러 경로)을 만들고, 작업과 서버를 최대로 짝짓고(이분 매칭), 두 데이터센터 사이 최대 전송량(최대 유량)을 구합니다. 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 209, 209, '🕸️',
               [{"title": "Wikipedia: Bridge (graph theory)", "url": "https://en.wikipedia.org/wiki/Bridge_(graph_theory)"},
                {"title": "Wikipedia: Maximum flow problem", "url": "https://en.wikipedia.org/wiki/Maximum_flow_problem"}], 1759)
b.use_case = '네트워크 도면에서 단일 장애 회선을 골라내고, 배정과 전송량의 한계를 근거 있는 숫자로 말할 수 있어요.'
b.advanced = True

lab(b, chk, 'weak_links', '끊기면 네트워크가 나뉘는 회선',
    '장비 1~n번과 회선 1~m번이 있습니다. 하나만 끊겨도 양 끝 장비가 서로 닿지 못하게 되는 회선을 모두 찾으세요. 두 장비 사이에 회선이 둘 이상이면 서로 대신할 수 있습니다. 처음부터 섬이 여럿일 수도 있습니다.\n\n'
    '입력 첫 줄은 `n m`, 다음 m 줄은 `a b`(a ≠ b)입니다. 그런 회선마다 번호가 작은 것부터 `회선번호 작은쪽` 을 출력하세요. `작은쪽` 은 끊겼을 때 나뉘는 두 조각 중 장비가 적은 쪽의 장비 수입니다. 하나도 없으면 `safe` 입니다.'
    '\n\n입력 크기: n ≤ 70,000, m ≤ 84,000',
    '회선을 하나씩 빼 보며 다시 훑으면 O(m²) 입니다. 깊이 우선 탐색 한 번으로 방문 번호와 low(아래쪽에서 되돌아가는 회선으로 닿는 가장 작은 번호)를 구하면, 아래로 내려간 회선 중 `low[아래] > 번호[위]` 인 것이 답입니다. 부모로 돌아가는 것은 장비가 아니라 **회선 번호**로 거르세요. 깊이가 수만 겹이라 재귀 대신 스택을 쓰세요. 조각의 크기는 아래쪽 장비 수와 섬 전체 장비 수로 구합니다.',
    r'''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, m = data[0], data[1]
    links = [[] for _ in range(n + 1)]
    for e in range(1, m + 1):
        a, b = data[2 * e], data[2 * e + 1]
        links[a].append((b, e))
        links[b].append((a, e))
    num, low, size = [0] * (n + 1), [0] * (n + 1), [1] * (n + 1)
    clock, out = 0, []
    for root in range(1, n + 1):
        if num[root]:
            continue
        clock += 1
        num[root] = low[root] = clock
        stack, found = [(root, 0, iter(links[root]))], []
        while stack:
            u, via, it = stack[-1]
            for v, e in it:
                if e == via:                       # 방금 내려온 바로 그 회선
                    continue
                if num[v]:
                    if num[v] < low[u]:
                        low[u] = num[v]
                else:
                    clock += 1
                    num[v] = low[v] = clock
                    stack.append((v, e, iter(links[v])))
                    break
            else:                                  # u 의 이웃을 다 봤다: 부모에게 전한다
                stack.pop()
                if stack:
                    p = stack[-1][0]
                    size[p] += size[u]
                    if low[u] < low[p]:
                        low[p] = low[u]
                    if low[u] > num[p]:
                        found.append((via, size[u]))
        out += [(e, min(s, size[root] - s)) for e, s in found]
    print('\n'.join('%d %d' % x for x in sorted(out)) if out else 'safe')

main()
''',
    '깊이 우선 탐색 한 번: O(n + m). low 가 위로 못 돌아가면 그 회선이 유일한 길이다\n부모를 장비 번호로 거르면 두 줄짜리 회선(이중화)을 끊기면 나뉘는 것으로 잘못 본다',
    '7 8\n1 2\n2 3\n3 1\n3 4\n4 5\n5 4\n5 6\n6 7\n',
    r'''
def gen(r, n, m, near):
    e = [(i, r.randint(max(1, i - near), i - 1)) for i in range(2, n + 1) if r.random() < .97]
    while len(e) < m:
        a = r.randint(1, n); c = max(1, min(n, a + r.randint(-near * 3, near * 3)))
        if a != c: e.append((a, c))
    r.shuffle(e)
    return f'{n} {len(e)}\n' + ''.join('%d %d\n' % x for x in e)
def cases():
    r = random.Random(1)
    return ['1 0\n', '2 1\n2 1\n', '2 2\n1 2\n2 1\n', '4 2\n1 2\n3 4\n', '3 3\n1 2\n2 3\n1 3\n'] + [gen(r, *a) for a in ((6, 6, 3), (10, 11, 3), (40, 45, 5), (150, 160, 2), (200, 260, 200))]
def big(): return gen(random.Random(2), 70000, 84000, 2)
''', r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    n, m = d[:2]; E = [tuple(d[2 + 2 * i:4 + 2 * i]) for i in range(m)]; o = []
    def reach(s, skip):
        g = [[] for _ in range(n + 1)]
        for i, (a, b) in enumerate(E):
            if i != skip: g[a].append(b); g[b].append(a)
        z = {s}; st = [s]
        while st:
            for v in g[st.pop()]:
                if v not in z: z.add(v); st.append(v)
        return z
    for i, (a, b) in enumerate(E):
        A = reach(a, i)
        if b not in A: o.append(f'{i + 1} {min(len(A), len(reach(b, i)))}')
    print('\n'.join(o) or 'safe')
''', why='1–2–3 은 순환이고 4–5 는 두 줄이라 안전합니다. 4번이 끊기면 3대와 4대, 7번은 5대와 2대, 8번은 6대와 1대로 나뉩니다')

lab(b, chk, 'patrol_route', '모든 구간을 한 번씩 지나는 순찰 길',
    '구역 1~n번과 순찰 구간 m 개(1개 이상, 양방향)가 있습니다. **모든 구간을 정확히 한 번씩** 지나는 길을 구합니다. 구역은 여러 번 지나도 됩니다.\n\n'
    '그런 길이 여럿이면 지나는 구역 번호를 차례로 적었을 때 **사전순으로 가장 앞선 것**(첫 구역이 작은 것, 같으면 둘째 구역이 작은 것, …)을 공백으로 이어 출력하세요. 없으면 `none` 입니다.\n\n'
    '입력 첫 줄은 `n m`, 다음 m 줄은 `a b`(a ≠ b, 같은 쌍이 여러 번 나올 수 있음)입니다. 구간이 하나도 없는 구역은 들르지 않아도 됩니다.'
    '\n\n입력 크기: n ≤ 30,000, m ≤ 80,000',
    '구간이 홀수 개인 구역이 0개나 2개여야 합니다. 2개면 그중 작은 번호에서, 0개면 구간이 있는 가장 작은 번호에서 시작합니다. 구역마다 이웃을 정렬해 두고 스택으로 "갈 수 있으면 작은 이웃으로 가며 그 구간을 지우고, 갈 곳이 없으면 스택에서 꺼내 길에 적기" 를 되풀이한 뒤 뒤집으세요. 적힌 구역 수가 m + 1 이 아니면 떨어진 구간이 있는 것입니다.',
    r'''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, m = data[0], data[1]
    links = [[] for _ in range(n + 1)]
    for e in range(m):
        a, b = data[2 + 2 * e], data[3 + 2 * e]
        links[a].append((b, e))
        links[b].append((a, e))
    odd = [x for x in range(1, n + 1) if len(links[x]) % 2]
    if len(odd) not in (0, 2):
        print('none')
        return
    for x in links:
        x.sort(reverse=True)                  # 뒤에서 꺼내면 작은 번호부터
    start = odd[0] if odd else next(x for x in range(1, n + 1) if links[x])
    used, stack, route = [False] * m, [start], []
    while stack:
        near = links[stack[-1]]
        while near and used[near[-1][1]]:     # 반대편에서 이미 지난 구간
            near.pop()
        if near:
            v, e = near.pop()
            used[e] = True
            stack.append(v)
        else:
            route.append(stack.pop())         # 막힌 곳부터 거꾸로 적힌다
    print(*reversed(route)) if len(route) == m + 1 else print('none')

main()
''',
    '히어홀처 방법 O(m log m). 막다른 곳은 길의 끝이거나 돌아온 고리라서, 거꾸로 적으면 고리가 알맞은 곳에 끼워진다\n작은 이웃으로만 가다가 막히면 끝내는 풀이는 남은 고리를 놓친다',
    '5 6\n1 2\n2 3\n3 1\n3 4\n4 5\n5 3\n',
    r'''
def walk(r, n, m, close):
    p = [r.randint(1, n)]
    while len(p) <= m:
        x = r.randint(1, n)
        if x != p[-1]: p.append(x)
    if close and p[0] != p[-1]: p.append(p[0])
    e = [(a, c) if r.random() < .5 else (c, a) for a, c in zip(p, p[1:])]; r.shuffle(e)
    return f'{n} {len(e)}\n' + ''.join('%d %d\n' % x for x in e)
def cases():
    r = random.Random(3)
    return ['2 1\n2 1\n', '3 3\n1 2\n1 2\n1 2\n', '4 2\n1 2\n3 4\n', '4 3\n1 2\n1 3\n1 4\n', '6 6\n1 2\n2 3\n3 1\n4 5\n5 6\n6 4\n', '5 3\n5 4\n4 3\n3 5\n'] + [walk(r, *a) for a in ((4, 6, 1), (4, 7, 0), (5, 9, 0), (6, 11, 0), (3, 8, 0), (8, 10, 1), (5, 10, 1))]
def big(): return walk(random.Random(4), 30000, 80000, 0)
''', r'''
import sys
sys.setrecursionlimit(10000)
d = list(map(int, sys.stdin.read().split()))
if d:
    n, m = d[:2]; E = [tuple(d[2 + 2 * i:4 + 2 * i]) for i in range(m)]
    def go(x, left):
        if not left: return [x]
        for y, i in sorted((b if a == x else a, i) for i in left for a, b in [E[i]] if x in (a, b)):
            t = go(y, left - {i})
            if t: return [x] + t
    for s in range(1, n + 1):
        t = go(s, frozenset(range(m)))
        if t: print(*t); break
    else: print('none')
''', why='1 에서 2, 3 으로 간 뒤 바로 1 로 돌아가면 3–4–5 고리가 남습니다. 3 에서 고리를 먼저 돌아야 합니다')

lab(b, chk, 'job_match', '작업과 서버를 최대로 짝짓기',
    '작업 1~n번과 서버 1~m번이 있습니다. 작업마다 돌 수 있는 서버 목록이 있고, 서버 하나는 작업을 **하나만** 받습니다. 짝을 가장 많이 지었을 때의 수와, 그때 짝을 못 지은 작업 수를 구하세요.\n\n'
    '입력 첫 줄은 `n m`, 다음 n 줄은 작업마다 `k 서버1 … 서버k`(k 는 0 이상)입니다. `matched A`, `waiting B` 를 한 줄씩 출력하세요.'
    '\n\n입력 크기: n, m ≤ 4,000',
    '먼저 온 작업부터 빈 서버에 넣기만 하면 최대가 아닐 수 있습니다. 작업마다 "빈 서버로 가거나, 이미 있던 작업을 다른 서버로 옮길 수 있으면 옮기고 들어가기" 를 시도하세요. 한 번의 시도에서 이미 본 서버는 다시 보지 않습니다. 서버 목록을 볼 때 빈 서버가 있는지 먼저 확인하면 훨씬 빨라집니다. 이어서 옮기는 길이 길 수 있으니 재귀 깊이도 조심하세요.',
    r'''
import sys
from collections import deque

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, m = data[0], data[1]
    can, p = [], 2
    for _ in range(n):
        k = data[p]
        can.append(data[p + 1:p + 1 + k])
        p += 1 + k
    job_of = [-1] * (m + 1)                  # 서버 -> 작업
    server_of = [0] * n                      # 작업 -> 서버
    matched = 0
    for j in range(n):                       # 1) 빈 서버에 먼저 넣어 두기
        for s in can[j]:
            if job_of[s] < 0:
                job_of[s], server_of[j] = j, s
                matched += 1
                break
    for start in range(n):                   # 2) 옮겨서 자리를 만들 수 있나 넓혀 가며 찾기
        if server_of[start]:
            continue
        came, queue, free = {}, deque([start]), 0
        while queue and not free:
            j = queue.popleft()
            for s in can[j]:
                if s not in came:
                    came[s] = j              # 서버 s 를 작업 j 에게 주려고 한다
                    if job_of[s] < 0:
                        free = s
                        break
                    queue.append(job_of[s])
        if free:
            matched += 1
            s = free
            while s:                         # 길을 되짚으며 한 칸씩 옮긴다
                j = came[s]
                job_of[s], server_of[j], s = j, s, server_of[j]
    print('matched', matched)
    print('waiting', n - matched)

main()
''',
    '증가 경로를 못 찾을 때까지 하나씩 늘린다: O(작업 수 × 가능한 쌍). 처음에 쉬운 짝을 지어 두면 찾을 일이 크게 준다\n더 크면 여러 길을 한꺼번에 찾는 호프크로프트-카프(O(E√V))를 쓴다',
    '4 4\n2 1 2\n1 1\n2 2 3\n1 3\n',
    r'''
def gen(r, n, m, k):
    o = []
    for _ in range(n):
        s = r.sample(range(1, m + 1), min(m, r.randint(0, k))); o.append(' '.join(map(str, [len(s)] + s)) + '\n')
    return f'{n} {m}\n' + ''.join(o)
def cases():
    r = random.Random(5)
    return ['1 1\n0\n', '1 1\n1 1\n', '3 1\n1 1\n1 1\n1 1\n', '2 2\n2 1 2\n1 1\n', '3 3\n2 1 2\n2 1 3\n1 1\n'] + [gen(r, *a) for a in ((5, 5, 2), (7, 6, 2), (8, 8, 2), (9, 7, 3), (9, 9, 2), (8, 4, 3))]
def big():
    r = random.Random(6); n = 4000; o = []
    for i in range(1, n + 1): s = r.sample(range(max(1, i - 40), min(n, i + 40) + 1), 3); o.append('3 ' + ' '.join(map(str, s)) + '\n')
    return f'{n} {n}\n' + ''.join(o)
''', r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    n, m = d[:2]; can = []; p = 2
    for _ in range(n): can.append(d[p + 1:p + 1 + d[p]]); p += 1 + d[p]
    def go(i, used):
        if i == n: return 0
        return max([go(i + 1, used)] + [1 + go(i + 1, used | {s}) for s in can[i] if s not in used])
    sys.setrecursionlimit(9000)
    a = go(0, frozenset()); print('matched', a); print('waiting', n - a)
''', why='작업1 을 서버2 로 옮기면 작업2 가 서버1 을 쓰지만, 작업3 과 작업4 는 서버3 하나를 두고 겹쳐 셋이 한계입니다')

lab(b, chk, 'max_transfer', '두 데이터센터 사이 최대 전송량',
    '장비 1~n번과 **한 방향** 회선 m 개가 있고, 회선마다 초당 보낼 수 있는 용량(1 이상)이 있습니다. 1번에서 n번으로 여러 길에 나눠 보낼 때 초당 최대 전송량을 구하세요. 중간 장비는 받은 만큼만 내보냅니다.\n\n'
    '입력 첫 줄은 `n m`(n ≥ 2), 다음 m 줄은 `a b 용량`(a ≠ b)입니다. 첫 줄에 `flow F` 를 출력하고, 둘째 줄에 `side S` 를 출력하세요. S 는 최대로 보낸 상태에서 1번부터, 용량이 남은 회선은 원래 방향으로, 이미 무언가를 보낸 회선은 **거꾸로도** 따라갈 수 있다고 할 때 닿는 장비의 수(1번 포함)입니다. 이 장비들에서 밖으로 나가는 회선들이 전체를 막는 **좁은 목**입니다.'
    '\n\n입력 크기: n ≤ 400, m ≤ 5,000',
    '1번에서 n번까지 여유가 있는 길을 찾아 그 길의 가장 좁은 만큼 보내기를 되풀이합니다. 보낼 때마다 **반대 방향 여유**를 같은 만큼 늘려야 앞에서 잘못 보낸 것을 되돌릴 수 있습니다. 길은 BFS 로 가장 짧은 것부터 찾으세요. 더 못 찾으면 끝이고, 그때 마지막 BFS 가 닿은 장비 수가 S 입니다. BFS 로 층을 매긴 뒤 한 번에 여러 길을 보내면(디닉) 더 빠릅니다.',
    r'''
import sys
from collections import deque

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, m = data[0], data[1]
    to, cap, links = [], [], [[] for _ in range(n + 1)]
    for k in range(2, 2 + 3 * m, 3):
        a, b, c = data[k:k + 3]
        links[a].append(len(to)); to.append(b); cap.append(c)     # 짝수 번호: 원래 방향
        links[b].append(len(to)); to.append(a); cap.append(0)     # 홀수 번호: 되돌리기용
    flow = 0
    while True:
        level = [-1] * (n + 1)                   # BFS 로 층 매기기
        level[1] = 0
        queue = deque([1])
        while queue:
            u = queue.popleft()
            for e in links[u]:
                if cap[e] and level[to[e]] < 0:
                    level[to[e]] = level[u] + 1
                    queue.append(to[e])
        if level[n] < 0:
            break
        ptr, path, u = [0] * (n + 1), [], 1      # 층을 하나씩 내려가는 길만 따라 보내기
        while True:
            if u == n:
                f = min(cap[e] for e in path)
                flow += f
                for e in path:
                    cap[e] -= f
                    cap[e ^ 1] += f
                k = next(i for i, e in enumerate(path) if cap[e] == 0)
                u = to[path[k] ^ 1]              # 처음 막힌 회선의 앞 장비로 돌아간다
                del path[k:]
            elif ptr[u] < len(links[u]):
                e = links[u][ptr[u]]
                if cap[e] and level[to[e]] == level[u] + 1:
                    path.append(e)
                    u = to[e]
                else:
                    ptr[u] += 1
            elif path:                           # 막다른 곳: 한 칸 물러난다
                u = to[path.pop() ^ 1]
                ptr[u] += 1
            else:
                break
    print('flow', flow)
    print('side', sum(1 for x in level[1:] if x >= 0))

main()
''',
    '디닉: 층을 매기고 그 안에서 더 못 보낼 때까지 보낸다. 에드먼즈-카프(BFS 로 길 하나씩)도 맞지만 더 여러 번 훑는다\n끝났을 때 1번 쪽에서 닿는 장비와 나머지를 가르는 회선들의 용량 합이 정확히 F 다(최대 유량 = 최소 컷)',
    '5 6\n1 2 10\n1 3 4\n2 3 3\n2 4 5\n3 5 8\n4 5 6\n',
    r'''
def gen(r, n, m, c, near):
    o = []
    for _ in range(m):
        a = r.randint(1, n); d = a + r.randint(-1, near)
        if a == d or not 1 <= d <= n: d = a % n + 1
        o.append(f'{a} {d} {r.randint(1, c)}\n')
    return f'{n} {len(o)}\n' + ''.join(o)
def cases():
    r = random.Random(7)
    return ['2 0\n', '2 2\n1 2 3\n1 2 4\n', '3 1\n1 2 5\n', '4 5\n1 2 1\n1 3 1\n2 3 1\n2 4 1\n3 4 1\n'] + [gen(r, *a) for a in ((5, 9, 9, 2), (6, 14, 9, 3), (8, 20, 20, 3), (9, 30, 5, 4), (10, 30, 100, 4), (10, 25, 1, 5))]
def big(): return gen(random.Random(8), 400, 5000, 1000, 40)
''', r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    n, m = d[:2]; E = [tuple(d[2 + 3 * i:5 + 3 * i]) for i in range(m)]; best = None
    # 최대 유량 = 최소 컷: 1번 편을 고르는 모든 방법을 본다. 용량이 같으면 가장 작은 편이 답
    for s in range(1 << (n - 2)):
        S = {1} | {i + 2 for i in range(n - 2) if s >> i & 1}
        c = (sum(w for a, b, w in E if a in S and b not in S), len(S))
        if best is None or c < best: best = c
    print('flow', best[0]); print('side', best[1])
''', why='1–2–4–5 로 5, 1–3–5 로 4, 1–2–3–5 로 3 을 보내 12 입니다. 1 에서 여유가 남아 닿는 장비는 1 과 2 뿐입니다')

if __name__ == '__main__':
    preview(b)
