import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1758: 알고리즘 단원 208(최단 경로) 코드 편집기 실습 3개. 이론은 1324.
# 겹침: 1163(다익스트라 경로)·1168(격자 BFS)·1188(피해 가는 홉)·1196(여러 출발점)·1306(경로 수·가장 넓은 경로)·1314(승인 링크 K 번)와 달리
#   음수 비용과 음수 순환(벨만-포드), 모든 쌍과 첫 홉(플로이드), 쿠폰 상태를 넓힌 다익스트라.
b = SetBuilder(1758, '최단 경로로 풀기: 깎아 주는 구간과 끝없이 싸지는 순환, 라우팅 표, 반값 쿠폰 한 장',
               '파이썬 solution 함수를 써서 다익스트라 하나로 안 되는 최단 경로를 풉니다. 비용이 음수인 구간이 섞인 경로를 벨만-포드로 구하며 끝없이 싸지는 순환을 찾고, 모든 라우터 쌍의 거리와 첫 홉을 담은 라우팅 표를 만들고, 링크 하나를 반값으로 쓰는 쿠폰을 상태로 넣어 가장 싼 경로를 구합니다.',
               'linux', '알고리즘', 208, 208, '🗺️',
               [{"title": "Wikipedia: Bellman–Ford algorithm", "url": "https://en.wikipedia.org/wiki/Bellman%E2%80%93Ford_algorithm"},
                {"title": "Wikipedia: Floyd–Warshall algorithm", "url": "https://en.wikipedia.org/wiki/Floyd%E2%80%93Warshall_algorithm"}], 1758)
b.use_case = '할인·환급처럼 값이 줄어드는 구간이나 한 번만 쓰는 혜택이 있는 경로 문제도 틀리지 않고 풀 수 있어요.'

fn(b, 'credit_path', '할인 구간이 있는 가장 싼 전송 경로', 'n, links',
    r'''
리전 1~`n` 번 사이의 전송 구간이 `links` 에 `[출발, 도착, 비용]` 으로 있습니다. 구간은 **한 방향**이고, 비용은 음수(크레딧을 돌려받음)일 수 있습니다.

1번에서 2번, 3번, … `n` 번 리전까지 가는 가장 싼 비용을 차례로 담아 반환하세요. 같은 구간을 여러 번 지나도 됩니다.

- 갈 수 없는 리전은 `"none"`
- 돌수록 싸지는 순환을 거쳐 갈 수 있어 비용이 끝없이 내려가는 리전은 `"loop"`
''', r'''
2 ≤ `n` ≤ 420
0 ≤ `links` 의 길이 ≤ 4,100
''',
    [(4, [[1, 2, 5], [2, 3, -3], [1, 3, 4]]),
     (4, [[1, 2, 2], [2, 3, -4], [3, 2, 3], [3, 4, 1]])],
    ['- 2번까지 `5`\n- 3번은 바로 가면 4, 2번을 거치면 5 - 3 = `2`\n- 4번으로 가는 구간은 없어 `none`',
     '2 → 3 → 2 는 한 바퀴 돌 때마다 -4 + 3 = -1 입니다. 돌수록 싸지니 2, 3 과 거기서 갈 수 있는 4 가 모두 `loop` 입니다.'],
    '음수가 있으니 다익스트라는 틀릴 수 있습니다. 모든 구간을 보며 비용을 줄이는 일을 n − 1 바퀴 하고(안 줄면 일찍 멈춤), 한 바퀴를 더 돌아 **그때도 줄어드는 도착지**를 찾으세요. 그곳과 거기서 갈 수 있는 모든 리전이 `loop` 입니다. 1번에서 닿지 않는 순환은 상관없습니다.',
    r'''
def solution(n, links):
    INF = float('inf')
    dist = [INF] * (n + 1)
    dist[1] = 0
    for _ in range(n - 1):
        changed = False
        for a, b, w in links:
            if dist[a] + w < dist[b]:
                dist[b] = dist[a] + w
                changed = True
        if not changed:
            break
    after = [[] for _ in range(n + 1)]
    for a, b, w in links:
        after[a].append(b)
    # n번째 바퀴에도 줄어드는 도착지에서 갈 수 있는 곳은 모두 끝없이 싸진다
    stack = [b for a, b, w in links if dist[a] + w < dist[b]]
    endless = set(stack)
    while stack:
        for v in after[stack.pop()]:
            if v not in endless:
                endless.add(v)
                stack.append(v)
    return ['loop' if v in endless else 'none' if dist[v] == INF else dist[v] for v in range(2, n + 1)]
''', r'''
벨만-포드 O(n × m). 최단 경로의 구간은 많아야 n-1 개라 n-1 바퀴면 충분하고, 그 뒤에도 줄면 음수 순환이 있다
INF 에 비용을 더해도 INF 라 닿지 않는 순환은 저절로 빠진다
''',
    gen=r'''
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
''',
    read='(int(t[0]), [I(t[i:i + 3]) for i in range(2, len(t), 3)])', show='"\\n".join(map(str, r))',
    brute=r'''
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
''')

fn(b, 'route_table', '라우터마다 다음 홉 정하기', 'n, links, asks',
    r'''
라우터 1~`n` 번이 `links` 의 `[a, b, 비용]` 으로 이어져 있습니다. 링크는 **양방향**이고, 같은 두 라우터 사이에 여럿이면 싼 것을 씁니다.

`asks` 의 `[a, b]` 마다, a 에서 b 까지 가장 싼 경로로 보낼 때 a 가 패킷을 **가장 먼저 넘길 이웃의 번호**를 차례로 담아 반환하세요. 가장 싼 경로가 여럿이면 번호가 작은 이웃, 갈 수 없으면 `-1` 입니다.
''', r'''
1 ≤ `n` ≤ 150, `links` 의 길이 ≤ 1,000, 1 ≤ 비용
`asks` 의 길이 ≤ 100,000, a ≠ b
''',
    [(5, [[1, 2, 4], [1, 3, 1], [3, 2, 2], [2, 4, 2]], [[1, 2], [4, 1], [5, 1]]),
     (3, [[1, 2, 4], [1, 3, 1], [3, 2, 3]], [[1, 2]])],
    ['- 1 에서 2: 바로 가면 4, 3 을 거치면 1 + 2 = 3 이라 `3`\n- 4 에서 1: 이웃이 2 뿐이라 `2`\n- 5 는 어디에도 이어져 있지 않아 `-1`',
     '바로 가도 4, 3 을 거쳐도 1 + 3 = 4 로 같습니다. 이웃 2 와 3 중 번호가 작은 `2` 입니다.'],
    '질문이 많으니 모든 쌍의 거리를 미리 구합니다(플로이드-워셜). 거쳐 가는 라우터 k 를 가장 바깥 반복에 두세요. 안쪽 반복은 한 행을 통째로 새로 만드는 편이 파이썬에서 빠릅니다. 첫 홉은 이웃 v 중 `링크(a,v) + 거리(v,b)` 가 `거리(a,b)` 와 같은 가장 작은 번호입니다. 쌍마다 한 번만 구해 두고 다시 쓰세요.',
    r'''
def solution(n, links, asks):
    INF = float('inf')
    link = [{} for _ in range(n + 1)]
    dist = [[INF] * (n + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        dist[i][i] = 0
    for a, b, w in links:
        if w < dist[a][b]:
            dist[a][b] = dist[b][a] = link[a][b] = link[b][a] = w
    for k in range(1, n + 1):               # k 를 거쳐 가면 더 싼가
        via = dist[k]
        for i in range(1, n + 1):
            d = dist[i][k]
            if d < INF:
                dist[i] = [x if x <= d + y else d + y for x, y in zip(dist[i], via)]
    memo, answer = {}, []
    for a, b in asks:
        if (a, b) not in memo:              # 쌍마다 한 번만 구한다
            d = dist[a][b]
            memo[a, b] = -1 if d == INF else min(v for v, w in link[a].items() if w + dist[v][b] == d)
        answer.append(memo[a, b])
    return answer
''', r'''
거리표 O(n³) 한 번(행 단위로 계산), 첫 홉은 쌍마다 이웃만 훑고 적어 둔다. 질문은 O(1)
라우터는 경로 전체가 아니라 "목적지마다 첫 홉" 만 표에 둔다. 다음 라우터가 같은 일을 되풀이해 목적지에 닿는다
''',
    gen=r'''
def gen(r, n, m, q, w):
    e = [(i, r.randint(1, i - 1)) for i in range(2, n + 1) if r.random() < .93] + [tuple(r.sample(range(1, n + 1), 2)) for _ in range(m)]
    return f'{n} {len(e)} {q}\n' + ''.join(f'{a} {b} {r.randint(1, w)}\n' for a, b in e) + ''.join(f'{r.randint(1, n)} {r.randint(1, n)}\n' for _ in range(q))
def cases():
    r = random.Random(3)
    return ['1 0 1\n1 1\n', '2 2 2\n1 2 5\n2 1 3\n1 2\n2 1\n', '4 4 2\n1 3 1\n3 4 1\n1 2 1\n2 4 1\n1 4\n4 1\n', gen(r, 5, 4, 12, 3), gen(r, 12, 15, 50, 4), gen(r, 30, 40, 100, 9), gen(r, 40, 20, 100, 2)]
def big(): return gen(random.Random(4), 150, 700, 60000, 50)
''',
    read='(lambda n, m: (n, [I(t[3 + 3 * i:6 + 3 * i]) for i in range(m)], [x for x in (I(t[i:i + 2]) for i in range(3 + 3 * m, len(t), 2)) if x[0] != x[1]]))(int(t[0]), int(t[1]))', show='"\\n".join(map(str, r))',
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
    return out.getvalue()
_s = solve
def solve(x): return '\n'.join('-1' if y == 'none' else y.split()[1] for y in _s(x).strip().split('\n') if y and 'self' not in y)
''')

fn(b, 'half_coupon', '링크 하나를 반값으로 쓰는 가장 싼 경로', 'n, links',
    r'''
거점 1~`n` 번이 `links` 의 `[a, b, 비용]` 으로 이어져 있습니다. 링크는 **양방향**입니다. 1번에서 `n` 번까지 가는데, 지나는 링크 중 **많아야 하나**의 비용을 절반(소수점 아래는 버림)으로 낼 수 있습니다.

**가장 싼 비용**을 반환하세요. 갈 수 없으면 `-1` 입니다.
''', r'''
2 ≤ `n` ≤ 30,000
0 ≤ `links` 의 길이 ≤ 70,000, 0 ≤ 비용
''',
    [(4, [[1, 2, 6], [2, 4, 6], [1, 3, 2], [3, 4, 12]]),
     (3, [[1, 2, 5]])],
    ['- 쿠폰이 없으면 1 → 2 → 4 가 12 로 가장 쌈\n- 쿠폰을 쓰면 1 → 2 → 4 는 6 + 3 = 9\n- 1 → 3 → 4 는 2 + 6 = 8\n\n답은 **8** 입니다. 쿠폰이 있으면 다른 길이 더 쌀 수 있습니다.',
     '3번에 닿는 링크가 없어 **-1** 입니다.'],
    '가장 싼 경로를 먼저 구하고 그 안의 비싼 링크를 깎으면 틀립니다. 쿠폰이 있을 때는 다른 길이 더 쌀 수 있습니다. 거점마다 "쿠폰을 아직 안 씀" 과 "씀" 두 상태를 두고, 안 쓴 상태에서는 링크마다 그냥 가기와 쿠폰 쓰고 가기 두 갈래로 뻗는 다익스트라를 한 번 돌리세요.',
    r'''
from heapq import heappush, heappop

def solution(n, links):
    near = [[] for _ in range(n + 1)]
    for a, b, w in links:
        near[a].append((b, w))
        near[b].append((a, w))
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
        for v, w in near[s >> 1]:
            t = 2 * v + used
            if d + w < dist[t]:                         # 그냥 지나가기
                dist[t] = d + w
                heappush(heap, (d + w, t))
            if not used and d + w // 2 < dist[t + 1]:   # 여기서 쿠폰 쓰기
                dist[t + 1] = d + w // 2
                heappush(heap, (d + w // 2, t + 1))
    best = min(dist[2 * n], dist[2 * n + 1])
    return -1 if best == INF else best
''', r'''
상태가 2n 개, 갈래가 링크마다 3개(그냥 두 번, 쿠폰 한 번)인 보통 다익스트라: O(m log n)
1번에서의 거리와 n번에서의 거리를 따로 구해 링크마다 "앞 + 반값 + 뒤" 를 보는 방법도 있다. 쿠폰이 K 장이면 상태를 K+1 개로 늘린다
''',
    gen=r'''
def gen(r, n, m, w, tree=.9):
    e = [(i, max(1, i - r.randint(1, 4))) for i in range(2, n + 1) if r.random() < tree] + [(r.randint(1, n), r.randint(1, n)) for _ in range(m)]
    r.shuffle(e)
    return f'{n} {len(e)}\n' + ''.join(f'{a} {b} {r.randint(0, w)}\n' for a, b in e)
def cases():
    r = random.Random(5)
    return ['2 0\n', '2 1\n1 2 1\n', '2 2\n1 2 7\n2 1 8\n', '3 1\n1 2 4\n', '2 1\n1 2 0\n'] + [gen(r, *a) for a in ((5, 5, 20, 1), (7, 7, 30, 1), (15, 15, 50, 1), (30, 30, 1000, 1), (60, 60, 100, 1), (12, 3, 9, .8), (100, 90, 10 ** 6, 1))]
def big(): return gen(random.Random(6), 30000, 40000, 10 ** 6, 1)
''',
    read='(int(t[0]), [I(t[i:i + 3]) for i in range(2, len(t), 3)])', show='str(r)',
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
    return out.getvalue()
_s = solve
def solve(x): return _s(x).strip().split('\n')[0].split()[-1].replace('none', '-1')
''')

if __name__ == '__main__':
    preview(b)
