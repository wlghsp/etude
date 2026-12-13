import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab
# 세트 1168: 알고리즘 단원 136(그래프) 코드 실습 2 — 1163 뒤. 코드 실습만 4개.
# 근거: 2026-12-13 Jiho "진행"(알고리즘 실습 비율 38.9% → 45% 이상, 코드 실습 세트 4개 1166~1169). 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 학습자는 /root/algo/<이름>.py 를 처음부터 쓰고(뼈대만), 채점은 algo_lab.Lab 이 숨은 입력·큰 입력으로 돌린다.
# 실습만 있는 세트라 emit 은 --rewrite 로 만든다.
# 겹침: 1163 은 시작 순서(동률 이름순)·한 출발점 최소 홉·다익스트라·묶음 수(유니온 파인드), 1162 는 영향 범위·최소 홉 터미널 실습.
#   여기서는 의존 그래프의 가장 긴 경로(빌드 총시간), 격자 BFS(랙 통로), 격자 영역 세기, 여러 출발점 동시 BFS(K 홉 안 전파)를 다룬다.
# 큰 입력 실측(2026-12-13, etude-linux·1 CPU, 한도 3초)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 조건 전체 약 1.3초, 재귀로 끝나는 시각을 구하는 풀이는 RecursionError, 되풀이 완화는 timeout 30
BUILD = Lab('build_time', r'''
import random, collections
def solve(inp):
    rows = [x.split() for x in inp.split('\n') if x.strip()]
    dur = {r[0]: int(r[1]) for r in rows}
    indeg = {n: 0 for n in dur}; out = collections.defaultdict(list)
    for r in rows:
        for d in r[2:]:
            indeg[r[0]] += 1; out[d].append(r[0])
    start = {n: 0 for n in dur}
    q = collections.deque(n for n, k in indeg.items() if k == 0)
    best = 0
    while q:
        n = q.popleft(); f = start[n] + dur[n]; best = max(best, f)
        for m in out[n]:
            start[m] = max(start[m], f); indeg[m] -= 1
            if indeg[m] == 0: q.append(m)
    return str(best)
def gen(r, n, maxdep, maxd):
    names = [f't{i:05d}' for i in range(n)]
    rows = []
    for i, nm in enumerate(names):
        deps = r.sample(names[max(0, i - 40):i], min(i, r.randint(0, maxdep)))
        rows.append(' '.join([nm, str(r.randint(0, maxd))] + deps))
    r.shuffle(rows)
    return '\n'.join(rows) + '\n'
def cases():
    r = random.Random(11681)
    cs = ['', 'a 5\n', 'a 5\nb 3 a\n', 'b 3 a\na 5\nc 4\n', 'a 2\nb 3 a\nc 10 a\nd 1 b c\n', 'a 0\nb 0 a\n', 'x 4\ny 4 x\nz 1 x\nw 2 y z\n']
    cs += [gen(r, 30, 3, 9), gen(r, 3000, 4, 100)]
    return cs
def big():
    r = random.Random(11682)
    n = 120000
    names = [f't{i:06d}' for i in range(n)]
    rows = [f'{names[0]} 3']
    for i in range(1, n):
        deps = [names[i - 1]] + r.sample(names[max(0, i - 30):i], min(i, r.randint(0, 2)))
        rows.append(' '.join([names[i], str(r.randint(0, 9))] + sorted(set(deps))))
    rows.reverse()
    return '\n'.join(rows) + '\n'
''', 'lint 2\ntest 5 lint\nimage 4 lint\nscan 3 image\ndeploy 1 test scan\ndocs 6\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 조건 전체 약 0.6초, 재귀로 길을 훑는 풀이는 RecursionError
MAZE = Lab('rack_maze', r'''
import random, collections
def solve(inp):
    g = [x for x in inp.split('\n') if x.strip()]
    h, w = len(g), len(g[0])
    for i in range(h):
        for j in range(w):
            if g[i][j] == 'S': s = (i, j)
            elif g[i][j] == 'E': e = (i, j)
    dist = {s: 0}; q = collections.deque([s])
    while q:
        i, j = q.popleft()
        if (i, j) == e: return str(dist[e])
        for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if 0 <= a < h and 0 <= b < w and g[a][b] != '#' and (a, b) not in dist:
                dist[(a, b)] = dist[(i, j)] + 1; q.append((a, b))
    return '-1'
def gen(r, h, w, p):
    g = [['#' if r.random() < p else '.' for _ in range(w)] for _ in range(h)]
    g[0][0] = 'S'; g[h - 1][w - 1] = 'E'
    return '\n'.join(''.join(x) for x in g) + '\n'
def cases():
    r = random.Random(11683)
    cs = ['SE\n', 'S#E\n', 'S.E\n', 'S#\n.E\n', 'S#.\n##.\n..E\n', 'S...\n###.\nE...\n', 'E..\n.#.\n..S\n']
    cs += [gen(r, 8, 8, 0.25), gen(r, 60, 80, 0.3), gen(r, 200, 200, 0.35)]
    return cs
def big():
    r = random.Random(11684)
    h = w = 601
    g = [['#'] * w for _ in range(h)]
    for i in range(0, h, 2):
        for j in range(w): g[i][j] = '.'
    for i in range(1, h, 2):
        g[i][w - 1 if (i // 2) % 2 == 0 else 0] = '.'
        for _ in range(3):
            g[i][r.randrange(1, w - 1)] = '.'
    g[0][0] = 'S'; g[h - 1][w - 1] = 'E'
    return '\n'.join(''.join(x) for x in g) + '\n'
''', 'S..#....\n.#.#.##.\n.#...#..\n.####.#.\n......#E\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 조건 전체 약 0.6초, 재귀 DFS 는 RecursionError
ZONE = Lab('dead_zones', r'''
import random
def solve(inp):
    g = [x for x in inp.split('\n') if x.strip()]
    if not g: return '0 0'
    h, w = len(g), len(g[0])
    seen = [[False] * w for _ in range(h)]
    cnt = big = 0
    for i in range(h):
        for j in range(w):
            if g[i][j] == '0' and not seen[i][j]:
                cnt += 1; size = 0; st = [(i, j)]; seen[i][j] = True
                while st:
                    a, b = st.pop(); size += 1
                    for c, d in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                        if 0 <= c < h and 0 <= d < w and g[c][d] == '0' and not seen[c][d]:
                            seen[c][d] = True; st.append((c, d))
                big = max(big, size)
    return f'{cnt} {big}'
def gen(r, h, w, p):
    return '\n'.join(''.join('0' if r.random() < p else '1' for _ in range(w)) for _ in range(h)) + '\n'
def cases():
    r = random.Random(11685)
    cs = ['', '1\n', '0\n', '010\n', '00\n00\n', '101\n010\n101\n', '0110\n0110\n1001\n', '000\n010\n000\n']
    cs += [gen(r, 10, 10, 0.5), gen(r, 100, 120, 0.45)]
    return cs
def big():
    h = w = 801
    g = [['1'] * w for _ in range(h)]
    for i in range(0, h, 2):
        for j in range(w): g[i][j] = '0'
    for i in range(1, h, 2):
        g[i][w - 1 if (i // 2) % 2 == 0 else 0] = '0'
    for j in range(0, w, 3): g[h - 1][j] = '1'
    return '\n'.join(''.join(x) for x in g) + '\n'
''', '0011100\n0110001\n1111011\n0001111\n0101000\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 조건 전체 약 0.6초, 출발점마다 BFS 하는 풀이는 timeout 30
SPREAD = Lab('within_k', r'''
import random, collections
def solve(inp):
    ls = inp.split('\n')
    n, m, k = map(int, ls[0].split())
    g = collections.defaultdict(list)
    for x in ls[1:1 + m]:
        a, b = x.split(); g[a].append(b); g[b].append(a)
    src = ls[1 + m].split()
    dist = {s: 0 for s in src}; q = collections.deque(src)
    while q:
        u = q.popleft()
        if dist[u] == k: continue
        for v in g[u]:
            if v not in dist:
                dist[v] = dist[u] + 1; q.append(v)
    return str(len(dist))
def gen(r, n, m, s, k):
    hs = [f'h{i}' for i in range(n)]
    es = []
    for i in range(1, n):
        es.append((hs[i], hs[r.randrange(max(0, i - 20), i)]))
    while len(es) < m:
        es.append(tuple(r.sample(hs, 2)))
    r.shuffle(es)
    src = r.sample(hs, s)
    return f'{n} {len(es)} {k}\n' + ''.join(f'{a} {b}\n' for a, b in es) + ' '.join(src) + '\n'
def cases():
    r = random.Random(11687)
    cs = ['1 0 0\nh0\n', '3 2 0\nh0 h1\nh1 h2\nh1\n', '3 2 1\nh0 h1\nh1 h2\nh0\n', '4 2 5\nh0 h1\nh2 h3\nh0\n', '5 4 1\nh0 h1\nh1 h2\nh2 h3\nh3 h4\nh0 h4\n',
          '3 1 2\nh0 h1\nh0 h0 h1\n', '2 0 3\nh0 h1\n']
    cs += [gen(r, 40, 50, 3, 2), gen(r, 3000, 4000, 20, 3)]
    return cs
def big():
    # 긴 사슬(가까운 호스트끼리 짧은 연결)의 가운데 3만 개 구간에 장애 2만 개, K=1500.
    # 출발점마다 BFS 하면 2만 번 × 수천 호스트를 다시 보고, 답은 전체(10만)보다 훨씬 작다.
    r = random.Random(11688)
    n = 100000
    es = [(i, i + 1) for i in range(n - 1)] + [(i, i + r.randint(2, 3)) for i in r.sample(range(n - 3), 50000)]
    r.shuffle(es)
    src = r.sample(range(30000, 60000), 20000)
    return f'{n} {len(es)} 1500\n' + ''.join(f'h{a} h{b}\n' for a, b in es) + ' '.join(f'h{x}' for x in src) + '\n'
''', '9 8 2\nweb1 lb\nlb web2\nweb2 app1\napp1 db1\ndb1 backup\ncache app1\njump bastion\nweb1 jump\nweb1\n', big_limit=3)

b = SetBuilder(1168, '그래프로 풀기 2: 빌드 총시간, 랙 통로 최단 거리, 신호 없는 구역, K 홉 안 전파',
               '빈 python3 파일에서 시작해 그래프 프로그램을 더 씁니다. 의존이 있는 빌드 단계를 동시에 돌릴 때의 총시간(가장 긴 경로), 격자로 그린 데이터센터 통로의 최단 거리(격자 BFS), '
               '신호가 없는 구역의 수와 가장 큰 구역(재귀 없는 영역 채우기), 여러 감염 호스트에서 K 홉 안에 닿는 호스트 수(여러 출발점 BFS)를 구하고, 숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 136, 145, '🗺️',
               [{"title": "Python 문서: collections.deque", "url": "https://docs.python.org/3/library/collections.html#collections.deque"}], 1168)
b.use_case = '파이프라인이 최소 몇 분 걸리는지, 지도에서 몇 칸 걸리는지, 끊긴 구역이 몇 개인지, 장애가 몇 단계 안에 어디까지 번지는지를 크기와 상관없이 계산할 수 있어요.'

INTRO = ('\n\n파일 `{p}` 에 입력을 읽는 뼈대만 있습니다. 예시 입력은 `{e}`, 실행은 `python3 {p} < {e}` 입니다. '
         '채점은 예시 입력, 숨은 입력 여러 개(빈 입력·경계 포함), **큰 입력(3초 한도)** 으로 돌립니다.')


def lab(L, title, desc, hint, sol):
    b.nt(title, desc + INTRO.format(p=L.path, e=L.ex_path), hint, sol, L.setup(), L.checks(chk))


lab(BUILD, '빌드 단계를 동시에 돌릴 때 총시간',
    '`build_time.py` 의 입력은 줄마다 `단계 걸리는시간 앞단계1 앞단계2 ...` 입니다(앞단계가 없으면 이름과 시간만, 순환 없음, 줄 순서는 뒤섞임). '
    '단계는 앞단계가 **모두 끝나는 순간** 시작하고, 일손은 얼마든지 있어 동시에 몇 개든 돌 수 있습니다. 모든 단계가 끝나는 시각(처음 시작은 0)을 출력하세요. 입력이 비었으면 `0` 입니다.\n\n'
    '예시 입력의 답은 `10` 입니다(lint 2 → image 4 → scan 3 → deploy 1).',
    '진입 차수로 순서를 만들면서(1162 의 칸 알고리즘) 단계마다 `시작 = 앞단계 끝 시각들의 최댓값` 을 넘겨 주세요. 끝 시각의 최댓값이 답입니다. '
    '재귀로 "이 단계가 끝나는 시각"을 구하면 12만 단계가 한 줄로 이어진 큰 입력에서 RecursionError 입니다.',
    "cat > /root/algo/build_time.py <<'EOF'\nimport sys\nfrom collections import defaultdict, deque\n\nrows = [x.split() for x in sys.stdin.read().split('\\n') if x.strip()]\ndur = {r[0]: int(r[1]) for r in rows}\nindeg = {n: 0 for n in dur}\nout = defaultdict(list)\n"
    "for r in rows:\n    for d in r[2:]:\n        indeg[r[0]] += 1\n        out[d].append(r[0])\nstart = {n: 0 for n in dur}\nq = deque(n for n, k in indeg.items() if k == 0)\nbest = 0\n"
    "while q:\n    n = q.popleft()\n    f = start[n] + dur[n]\n    best = max(best, f)\n    for m in out[n]:\n        start[m] = max(start[m], f)\n        indeg[m] -= 1\n        if indeg[m] == 0:\n            q.append(m)\nprint(best)\nEOF\n"
    "python3 /root/algo/build_time.py < /root/algo/build_time_example.txt\n\n"
    "# 의존 그래프에서 시간 합이 가장 긴 경로(임계 경로)가 총시간이다. 이 경로의 단계를 줄여야 전체가 빨라진다\n"
    "# 위상 순서로 한 번 훑어 O(N + E). 일손이 제한되면(작업자 K 명) 1167 의 대기열 시뮬레이션이 필요하다")

lab(MAZE, '데이터센터 통로의 최단 거리',
    '`rack_maze.py` 의 입력은 데이터센터 평면도 격자입니다. `.` 은 통로, `#` 은 랙(못 지나감), `S` 는 입구, `E` 는 목적지이고 줄 길이는 모두 같습니다. '
    '상하좌우로 한 칸씩 움직일 때 S 에서 E 까지 **가장 적은 걸음 수**를, 갈 수 없으면 `-1` 을 출력하세요.\n\n'
    '예시 입력의 답은 `15` 입니다.',
    '칸 `(행, 열)` 을 정점으로 보고 BFS 하세요. 큐에서 꺼낸 칸의 상하좌우 중 격자 안이고 `#` 이 아니며 아직 안 간 칸만 거리 +1 로 넣습니다. '
    '모든 길을 깊이 우선으로 훑으며 최소를 고르면 길의 수가 폭발하고, 큰 입력(601×601 지그재그 통로)은 최단 길이가 수천 걸음을 넘어 재귀도 한계를 넘습니다.',
    "cat > /root/algo/rack_maze.py <<'EOF'\nimport sys\nfrom collections import deque\n\ng = [x for x in sys.stdin.read().split('\\n') if x.strip()]\nh, w = len(g), len(g[0])\nfor i in range(h):\n    for j in range(w):\n        if g[i][j] == 'S':\n            s = (i, j)\n        elif g[i][j] == 'E':\n            e = (i, j)\n"
    "dist = {s: 0}\nq = deque([s])\nans = -1\nwhile q:\n    i, j = q.popleft()\n    if (i, j) == e:\n        ans = dist[e]\n        break\n    for a, b in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):\n"
    "        if 0 <= a < h and 0 <= b < w and g[a][b] != '#' and (a, b) not in dist:\n            dist[(a, b)] = dist[(i, j)] + 1\n            q.append((a, b))\nprint(ans)\nEOF\n"
    "python3 /root/algo/rack_maze.py < /root/algo/rack_maze_example.txt\n\n"
    "# 격자도 그래프다: 칸이 정점, 이웃 칸이 간선. 인접 리스트를 따로 만들지 않고 그때그때 네 방향을 본다\n"
    "# 경계 검사(0 <= a < h)를 빼면 파이썬의 음수 인덱스 g[-1] 이 반대쪽 끝을 읽어 벽을 뚫고 지나간다")

lab(ZONE, '신호가 없는 구역 세기',
    '`dead_zones.py` 의 입력은 층 평면의 무선 신호 지도 격자입니다. `1` 은 신호 있음, `0` 은 신호 없음이고 줄 길이는 모두 같습니다. 상하좌우로 이어진 `0` 칸들이 한 구역입니다. '
    '`구역 수 가장 큰 구역의 칸 수` 를 출력하세요. 입력이 비었거나 `0` 이 없으면 `0 0` 입니다.\n\n'
    '예시 입력의 답은 `4 6` 입니다.',
    '격자를 훑다가 아직 안 본 `0` 을 만나면 구역 수를 늘리고, 그 칸에서 **리스트 스택**으로 이어진 `0` 을 모두 채우며(넣을 때 바로 본 것으로 표시) 칸 수를 세세요. '
    '재귀로 채우면 큰 입력(30만 칸 남짓이 뱀처럼 이어진 구역)에서 RecursionError 입니다.',
    "cat > /root/algo/dead_zones.py <<'EOF'\nimport sys\n\ng = [x for x in sys.stdin.read().split('\\n') if x.strip()]\nh = len(g)\nw = len(g[0]) if g else 0\nseen = [[False] * w for _ in range(h)]\ncnt = big = 0\n"
    "for i in range(h):\n    for j in range(w):\n        if g[i][j] == '0' and not seen[i][j]:\n            cnt += 1\n            size = 0\n            stack = [(i, j)]\n            seen[i][j] = True\n"
    "            while stack:\n                a, b = stack.pop()\n                size += 1\n                for c, d in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):\n                    if 0 <= c < h and 0 <= d < w and g[c][d] == '0' and not seen[c][d]:\n                        seen[c][d] = True\n                        stack.append((c, d))\n"
    "            big = max(big, size)\nprint(cnt, big)\nEOF\n"
    "python3 /root/algo/dead_zones.py < /root/algo/dead_zones_example.txt\n\n"
    "# 영역 채우기(flood fill). 꺼낼 때가 아니라 넣을 때 표시해야 같은 칸이 스택에 여러 번 들어가지 않는다\n"
    "# 칸마다 한 번씩만 보아 O(행 × 열)")

lab(SPREAD, 'K 홉 안에 장애가 닿는 호스트',
    '`within_k.py` 의 입력 첫 줄은 `N M K`, 다음 M 줄은 양방향 연결 `a b`, 마지막 줄은 공백으로 나눈 **장애가 난 호스트들**(같은 이름이 여러 번 나올 수 있음)입니다. '
    '장애는 한 홉씩 번집니다. 장애 호스트 중 **어느 하나에서든 K 홉 이내**인 호스트 수(장애 호스트 자신 포함)를 출력하세요. 연결 목록에 없는 호스트도 장애 목록에 있으면 셉니다.\n\n'
    '예시 입력(K=2, 장애: web1)의 답은 `5` 입니다(web1, lb, jump, web2, bastion).',
    '장애 호스트를 **모두 거리 0 으로 한 큐에 넣고** BFS 를 한 번만 돌리세요(여러 출발점 BFS). 거리가 K 인 호스트에서는 더 펼치지 않습니다. '
    '장애 호스트마다 BFS 를 따로 돌리면 2만 번을 돌려 같은 호스트를 수없이 다시 봅니다.',
    "cat > /root/algo/within_k.py <<'EOF'\nimport sys\nfrom collections import defaultdict, deque\n\nlines = sys.stdin.read().split('\\n')\nn, m, k = map(int, lines[0].split())\ng = defaultdict(list)\nfor x in lines[1:1 + m]:\n    a, b = x.split()\n    g[a].append(b)\n    g[b].append(a)\n"
    "src = lines[1 + m].split()\ndist = {s: 0 for s in src}\nq = deque(dist)\nwhile q:\n    u = q.popleft()\n    if dist[u] == k:\n        continue\n    for v in g[u]:\n        if v not in dist:\n            dist[v] = dist[u] + 1\n            q.append(v)\nprint(len(dist))\nEOF\n"
    "python3 /root/algo/within_k.py < /root/algo/within_k_example.txt\n\n"
    "# 출발점을 모두 거리 0 으로 넣으면 '가장 가까운 출발점까지의 거리'가 한 번에 나온다. O(N + M)\n"
    "# 같은 출발점이 두 번 나와도 사전 키라 한 번만 들어간다")

if __name__ == '__main__':
    preview(b)
