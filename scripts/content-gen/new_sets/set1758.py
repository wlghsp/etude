import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_kit import lab
# 세트 1758: 알고리즘 단원 208(최단 경로) 코드 편집기 실습 3개. 이론은 1324.
# 겹침: 1163(다익스트라 경로)·1168(격자 BFS)·1188(피해 가는 홉)·1196(여러 출발점)·1306(경로 수·가장 넓은 경로)·1314(승인 링크 K 번)와 달리
#   음수 비용과 음수 순환(벨만-포드), 모든 쌍과 첫 홉(플로이드), 쿠폰 상태를 넓힌 다익스트라.
b = SetBuilder(1758, '최단 경로로 풀기: 깎아 주는 구간과 끝없이 싸지는 순환, 라우팅 표, 반값 쿠폰 한 장',
               '편집기에 파이썬 코드를 써서 다익스트라 하나로 안 되는 최단 경로를 풉니다. 비용이 음수인 구간이 섞인 경로를 벨만-포드로 구하며 끝없이 싸지는 순환을 찾고, 모든 라우터 쌍의 거리와 첫 홉을 담은 라우팅 표를 만들고, 링크 하나를 반값으로 쓰는 쿠폰을 상태로 넣어 가장 싼 경로를 구합니다. 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 208, 208, '🗺️',
               [{"title": "Wikipedia: Bellman–Ford algorithm", "url": "https://en.wikipedia.org/wiki/Bellman%E2%80%93Ford_algorithm"},
                {"title": "Wikipedia: Floyd–Warshall algorithm", "url": "https://en.wikipedia.org/wiki/Floyd%E2%80%93Warshall_algorithm"}], 1758)
b.use_case = '할인·환급처럼 값이 줄어드는 구간이나 한 번만 쓰는 혜택이 있는 경로 문제도 틀리지 않고 풀 수 있어요.'

lab(b, chk, 'credit_path', '할인 구간이 있는 가장 싼 전송 경로',
    '리전 1~n번 사이의 전송 구간 m 개가 있습니다. 구간은 **한 방향**이고 비용은 음수(크레딧을 돌려받음)일 수 있습니다. 1번에서 각 리전까지 가장 싼 비용을 구합니다. 같은 구간을 여러 번 지나도 됩니다.\n\n'
    '2번부터 n번까지 리전마다 한 줄씩 출력하세요.\n\n- 갈 수 없으면 `none`\n- 돌수록 싸지는 순환을 거쳐 갈 수 있어 비용이 끝없이 내려가면 `loop`\n- 아니면 가장 싼 비용\n\n입력 첫 줄은 `n m`(n ≥ 2), 다음 m 줄은 `출발 도착 비용` 입니다. 출발과 도착이 같은 줄이나 같은 쌍이 여러 줄 나올 수 있습니다.'
    '\n\n입력 크기: n ≤ 420, m ≤ 4,100',
    '음수가 있으니 다익스트라는 틀릴 수 있습니다. 모든 구간을 보며 비용을 줄이는 일을 n − 1 바퀴 하고(안 줄면 일찍 멈춤), 한 바퀴를 더 돌아 **그때도 줄어드는 도착지**를 찾으세요. 그곳과 거기서 갈 수 있는 모든 리전이 `loop` 입니다. 1번에서 닿지 않는 순환은 상관없습니다.',
    r'''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, m = data[0], data[1]
    edges = list(zip(data[2::3], data[3::3], data[4::3]))
    INF = float('inf')
    dist = [INF] * (n + 1)
    dist[1] = 0
    for _ in range(n - 1):
        changed = False
        for a, b, w in edges:
            d = dist[a] + w
            if d < dist[b]:
                dist[b] = d
                changed = True
        if not changed:
            break
    links = [[] for _ in range(n + 1)]
    for a, b, w in edges:
        links[a].append(b)
    # n번째 바퀴에도 줄어드는 도착지에서 갈 수 있는 곳은 모두 끝없이 싸진다
    stack = [b for a, b, w in edges if dist[a] + w < dist[b]]
    endless = set(stack)
    while stack:
        for v in links[stack.pop()]:
            if v not in endless:
                endless.add(v)
                stack.append(v)
    for v in range(2, n + 1):
        print('loop' if v in endless else 'none' if dist[v] == INF else dist[v])

main()
''',
    '벨만-포드 O(n × m). 최단 경로의 구간은 많아야 n-1 개라 n-1 바퀴면 충분하고, 그 뒤에도 줄면 음수 순환이 있다\nINF 에 비용을 더해도 INF 라 닿지 않는 순환은 저절로 빠진다',
    '7 8\n1 2 5\n2 3 -3\n1 3 4\n4 5 1\n1 5 2\n5 6 -4\n6 5 3\n6 7 1\n',
    r'''
def gen(r, n, m, lo, hi):
    return f'{n} {m}\n' + ''.join(f'{r.randint(1, n)} {r.randint(1, n)} {r.randint(lo, hi)}\n' for _ in range(m))
def cases():
    r = random.Random(1)
    return ['2 0\n', '2 2\n1 2 3\n2 1 -3\n', '2 2\n1 2 3\n2 1 -4\n', '3 2\n2 3 -5\n3 2 1\n', '3 2\n1 2 -7\n2 2 0\n', '2 2\n1 1 -1\n1 2 5\n'] + [
        gen(r, *a) for a in ((5, 7, -2, 9), (8, 14, -1, 9), (8, 14, -3, 9), (12, 18, -5, 20), (20, 45, -1, 30), (25, 50, -2, 40), (6, 12, -4, 9))]
def big():
    r = random.Random(2); n = 420; o = list(range(2, n + 1)); r.shuffle(o); o = [1] + o; pot = {v: r.randint(0, 500) for v in range(1, n + 1)}
    e = [(o[i], o[i + 1], pot[o[i + 1]] - pot[o[i]]) for i in range(n - 1)]
    for _ in range(3600):
        a, c = r.randint(1, n), r.randint(1, n); e.append((a, c, pot[c] - pot[a] + r.randint(400, 9000)))
    r.shuffle(e)
    return f'{n} {len(e)}\n' + ''.join('%d %d %d\n' % x for x in e)
''', r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    n, m = d[:2]; I = float('inf'); W = [[I] * n for _ in range(n)]
    for i in range(n): W[i][i] = 0
    for i in range(m):
        a, b, w = d[2 + 3 * i:5 + 3 * i]; W[a - 1][b - 1] = min(W[a - 1][b - 1], w)
    def mul(A, B): return [[min(A[i][k] + B[k][j] for k in range(n)) for j in range(n)] for i in range(n)]
    k = 1
    while k < 2 * n: W = mul(W, W); k *= 2
    neg = [v for v in range(n) if W[v][v] < 0]
    for v in range(1, n):
        print('loop' if any(W[0][x] < I and W[x][v] < I for x in neg) else 'none' if W[0][v] == I else W[0][v])
''', why='3 은 2 를 거쳐 5 − 3 = 2 가 가장 쌉니다. 4 로 가는 구간은 없습니다. 5 → 6 → 5 는 한 바퀴에 −1 이라 5, 6 과 거기서 가는 7 이 끝없이 싸집니다')

lab(b, chk, 'route_table', '모든 라우터 쌍의 거리와 첫 홉',
    '라우터 1~n번과 링크 m 개(**양방향**, 비용 1 이상)가 있습니다. 질문 `a b` 마다 a 에서 b 까지의 최소 비용과, 그 최소 비용 경로로 갈 때 a 가 패킷을 **가장 먼저 넘길 이웃**을 답합니다.\n\n'
    '- 최소 비용 경로가 여럿이면 첫 이웃의 번호가 가장 작은 것\n- 갈 수 없으면 `none`, a 와 b 가 같으면 `0 self`\n- 아니면 `비용 이웃`\n\n입력 첫 줄은 `n m q`, 다음 m 줄은 링크 `a b 비용`(a ≠ b, 같은 쌍에 링크가 여럿이면 싼 것), 다음 q 줄은 질문입니다. n 은 150 이하, m 은 1,000 이하, q 는 10만 이하입니다.',
    '질문이 많으니 모든 쌍의 거리를 미리 구합니다(플로이드-워셜). 거쳐 가는 라우터 k 를 가장 바깥 반복에 두세요. 안쪽 반복은 한 행을 통째로 새로 만드는 편이 파이썬에서 빠릅니다. 첫 홉은 이웃 v 중 `링크(a,v) + 거리(v,b)` 가 `거리(a,b)` 와 같은 가장 작은 번호입니다. 쌍마다 한 번만 구해 두고 다시 쓰세요.',
    r'''
import sys

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, m, q = data[:3]
    INF = float('inf')
    link = [{} for _ in range(n)]
    dist = [[INF] * n for _ in range(n)]
    for i in range(n):
        dist[i][i] = 0
    p = 3
    for _ in range(m):
        a, b, w = data[p] - 1, data[p + 1] - 1, data[p + 2]
        p += 3
        if w < dist[a][b]:
            dist[a][b] = dist[b][a] = link[a][b] = link[b][a] = w
    for k in range(n):
        via = dist[k]
        for i in range(n):
            d = dist[i][k]
            if d < INF:
                dist[i] = [x if x <= d + y else d + y for x, y in zip(dist[i], via)]
    near = [sorted(x.items()) for x in link]
    memo, out = {}, []
    for _ in range(q):
        a, b = data[p] - 1, data[p + 1] - 1
        p += 2
        if (a, b) not in memo:
            d = dist[a][b]
            if a == b:
                memo[a, b] = '0 self'
            elif d == INF:
                memo[a, b] = 'none'
            else:
                hop = next(v for v, w in near[a] if w + dist[v][b] == d)
                memo[a, b] = f'{d} {hop + 1}'
        out.append(memo[a, b])
    if out:
        print('\n'.join(out))

main()
''',
    '거리표 O(n³) 한 번(행 단위로 계산), 첫 홉은 쌍마다 이웃만 훑고 적어 둔다. 질문은 O(1)\n라우터는 경로 전체가 아니라 "목적지마다 첫 홉" 만 표에 둔다. 다음 라우터가 같은 일을 되풀이해 목적지에 닿는다',
    '5 5 4\n1 2 4\n1 3 1\n3 2 3\n2 4 2\n3 4 9\n1 2\n1 4\n5 1\n3 3\n',
    r'''
def gen(r, n, m, q, w):
    e = [(i, r.randint(1, i - 1)) for i in range(2, n + 1) if r.random() < .93] + [tuple(r.sample(range(1, n + 1), 2)) for _ in range(m)]
    return f'{n} {len(e)} {q}\n' + ''.join(f'{a} {b} {r.randint(1, w)}\n' for a, b in e) + ''.join(f'{r.randint(1, n)} {r.randint(1, n)}\n' for _ in range(q))
def cases():
    r = random.Random(3)
    return ['1 0 1\n1 1\n', '2 2 2\n1 2 5\n2 1 3\n1 2\n2 1\n', '4 4 2\n1 3 1\n3 4 1\n1 2 1\n2 4 1\n1 4\n4 1\n', gen(r, 5, 4, 12, 3), gen(r, 12, 15, 50, 4), gen(r, 30, 40, 100, 9), gen(r, 40, 20, 100, 2)]
def big(): return gen(random.Random(4), 150, 700, 60000, 50)
''', r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    n, m, q = d[:3]; E = [tuple(d[3 + 3 * i:6 + 3 * i]) for i in range(m)]; I = float('inf')
    for i in range(q):
        a, b = d[3 + 3 * m + 2 * i:5 + 3 * m + 2 * i]
        D = [I] * (n + 1); D[b] = 0; ch = True
        while ch:
            ch = False
            for x, y, w in E:
                if D[y] + w < D[x]: D[x] = D[y] + w; ch = True
                if D[x] + w < D[y]: D[y] = D[x] + w; ch = True
        if a == b: print('0 self')
        elif D[a] == I: print('none')
        else: print(D[a], min([y for x, y, w in E if x == a and w + D[y] == D[a]] + [x for x, y, w in E if y == a and w + D[x] == D[a]]))
''', why='1 에서 2 는 바로 가도 4, 3 을 거쳐도 4 라 이웃 번호가 작은 2 를 씁니다. 5 는 어디에도 이어져 있지 않습니다')

lab(b, chk, 'half_coupon', '링크 하나를 반값으로 쓰는 가장 싼 경로',
    '거점 1~n번과 **양방향** 링크 m 개(비용은 0 이상)가 있습니다. 1번에서 n번까지 가는데, 지나는 링크 중 **많아야 하나**의 비용을 절반(소수점 아래는 버림)으로 낼 수 있습니다. 가장 싼 비용을 구하세요.\n\n'
    '입력 첫 줄은 `n m`(n ≥ 2), 다음 m 줄은 `a b 비용` 입니다. 양 끝이 같은 줄이나 같은 쌍이 여러 줄 나올 수 있습니다. `cost C` 를 출력하고, 갈 수 없으면 `none` 을 출력하세요. 이어서 둘째 줄에 쿠폰 없이 갈 때와의 차이를 `saved S` 로 출력합니다(갈 수 없으면 둘째 줄은 없음).'
    '\n\n입력 크기: n ≤ 30,000, m ≤ 70,000',
    '가장 싼 경로를 먼저 구하고 그 안의 비싼 링크를 깎으면 틀립니다. 쿠폰이 있을 때는 다른 길이 더 쌀 수 있습니다. 거점마다 "쿠폰을 아직 안 씀" 과 "씀" 두 상태를 두고, 안 쓴 상태에서는 링크마다 그냥 가기와 쿠폰 쓰고 가기 두 갈래로 뻗는 다익스트라를 한 번 돌리세요.',
    r'''
import sys
from heapq import heappush, heappop

def main():
    data = list(map(int, sys.stdin.read().split()))
    if not data:
        return
    n, m = data[0], data[1]
    links = [[] for _ in range(n + 1)]
    for k in range(2, 2 + 3 * m, 3):
        a, b, w = data[k:k + 3]
        links[a].append((b, w))
        links[b].append((a, w))
    INF = float('inf')
    # 상태 번호: 거점 x 에서 쿠폰 안 씀 = 2x, 씀 = 2x + 1
    dist = [INF] * (2 * n + 2)
    dist[2] = 0
    heap = [(0, 2)]
    while heap:
        d, s = heappop(heap)
        if d > dist[s]:
            continue
        used = s & 1
        for v, w in links[s >> 1]:
            t = 2 * v + used
            if d + w < dist[t]:
                dist[t] = d + w
                heappush(heap, (d + w, t))
            if not used and d + w // 2 < dist[t + 1]:
                dist[t + 1] = d + w // 2
                heappush(heap, (d + w // 2, t + 1))
    plain, best = dist[2 * n], min(dist[2 * n], dist[2 * n + 1])
    if best == INF:
        print('none')
    else:
        print('cost', best)
        print('saved', plain - best)

main()
''',
    '상태가 2n 개, 갈래가 링크마다 3개(그냥 두 번, 쿠폰 한 번)인 보통 다익스트라: O(m log n)\n1번에서의 거리와 n번에서의 거리를 따로 구해 링크마다 "앞 + 반값 + 뒤" 를 보는 방법도 있다. 쿠폰이 K 장이면 상태를 K+1 개로 늘린다',
    '4 5\n1 2 6\n2 4 6\n1 3 2\n3 4 14\n2 3 9\n',
    r'''
def gen(r, n, m, w, tree=.9):
    e = [(i, max(1, i - r.randint(1, 4))) for i in range(2, n + 1) if r.random() < tree] + [(r.randint(1, n), r.randint(1, n)) for _ in range(m)]
    r.shuffle(e)
    return f'{n} {len(e)}\n' + ''.join(f'{a} {b} {r.randint(0, w)}\n' for a, b in e)
def cases():
    r = random.Random(5)
    return ['2 0\n', '2 1\n1 2 1\n', '2 2\n1 2 7\n2 1 8\n', '3 1\n1 2 4\n', '2 1\n1 2 0\n'] + [gen(r, *a) for a in ((5, 5, 20, 1), (7, 7, 30, 1), (15, 15, 50, 1), (30, 30, 1000, 1), (60, 60, 100, 1), (12, 3, 9, .8), (100, 90, 10 ** 6, 1))]
def big(): return gen(random.Random(6), 30000, 40000, 10 ** 6, 1)
''', r'''
import sys
d = list(map(int, sys.stdin.read().split()))
if d:
    n, m = d[:2]; E = [tuple(d[2 + 3 * i:5 + 3 * i]) for i in range(m)]; I = float('inf')
    def go(h):  # h 번 링크만 반값
        D = [I] * (n + 1); D[1] = 0; ch = True
        while ch:
            ch = False
            for i, (a, b, w) in enumerate(E):
                if i == h: w //= 2
                if D[a] + w < D[b]: D[b] = D[a] + w; ch = True
                if D[b] + w < D[a]: D[a] = D[b] + w; ch = True
        return D[n]
    p = go(-1); b = min([p] + [go(i) for i in range(m)])
    if b == I: print('none')
    else: print('cost', b); print('saved', p - b)
''', why='쿠폰이 없으면 1–2–4 가 12 로 가장 쌉니다. 쿠폰을 쓰면 1–2–4 는 6 + 3 = 9, 1–3–4 는 2 + 7 = 9 라 9 가 가장 쌉니다')

if __name__ == '__main__':
    preview(b)
