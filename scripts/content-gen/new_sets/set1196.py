import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1196: 알고리즘 단원 136(그래프) 실전 심화 실습 — 1180(심화, display 147) 뒤(display 148). 코드 편집기 실습만 3개(퀴즈 없음), 심화.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 /root/algo/<이름>.py 를 처음부터 쓰고(뼈대만), 채점은 algo_lab.Lab 이 숨은 입력·큰 입력으로 돌린다.
# 겹침: 1162 는 영향 범위·최소 홉(터미널), 1163 은 시작 순서·최소 홉·다익스트라(한 출발점)·묶음 수, 1168 은 빌드 총시간·격자 BFS·격자 영역·여러 출발점 BFS(K 홉),
#   1180 은 순환 경로·단계별 배포·하위 수(퀴즈 0-1 BFS), 1188 은 그룹 권한 상속·작업 중 같은 섬(온라인 유니온 파인드)·CNAME·최소 홉 경로 출력.
#   여기서는
#   - zone_split: 같이 두면 안 되는 서버 쌍(반-친화 규칙)으로 두 존 나누기 — BFS 두 색 칠하기, 묶음마다 이름 첫 서버를 A 로, 나눌 수 없는 묶음은 CONFLICT
#   - nearest_cache: 캐시 여러 곳에서 동시에 시작하는 다익스트라(가중치 있음, 1168 within_k 는 가중치 없는 BFS), 거리와 캐시 이름을 함께 비교
#   - link_plan: 기존 회선은 공짜, 제안 회선 중 가장 싸게 모든 거점을 잇기(최소 신장 트리, 크루스칼 + 유니온 파인드), 못 이으면 남는 묶음 수
# 큰 입력 실측(2026-12-15, etude-linux·python 3.10·--cpus=1, 한도 3초)은 각 Lab 주석.

# 실측(etude-linux, python 3.10, --cpus=1): 바른 풀이 0.33초. 색이 정해질 때까지 규칙 목록 전체를 되풀이해 훑는 풀이는 timeout 30,
#   재귀 DFS 는 기본 한도에서 RecursionError(6만 단계 사슬), setrecursionlimit(10**6) 으로 올리면 Segmentation fault(0.2초, 종료 코드 139)
ZONE = Lab('zone_split', r'''
import random
def solve(inp):
    g = {}
    for x in inp.split('\n'):
        p = x.split()
        if not p: continue
        g.setdefault(p[0], [])
        if len(p) == 2:
            g.setdefault(p[1], [])
            g[p[0]].append(p[1]); g[p[1]].append(p[0])
    zone, out = {}, {}
    for s in sorted(g):
        if s in zone: continue
        zone[s] = 0; q = [s]; ok = True
        for u in q:
            for v in g[u]:
                if v not in zone:
                    zone[v] = 1 - zone[u]; q.append(v)
                elif zone[v] == zone[u]:
                    ok = False
        for u in q:
            out[u] = 'AB'[zone[u]] if ok else 'CONFLICT'
    return '\n'.join(f'{n} {out[n]}' for n in sorted(g))
def gen(r, n, m, odd):
    names = [f'{r.choice(["db", "cache", "mq", "es"])}-{i:03d}' for i in range(n)]
    side = [r.randrange(2) for _ in range(n)]
    ls = []
    for _ in range(m):
        a, b = r.sample(range(n), 2)
        if side[a] != side[b] or r.random() < odd:
            ls.append(f'{names[a]} {names[b]}')
    ls += [x for x in names if r.random() < 0.15]
    r.shuffle(ls)
    return '\n'.join(ls) + '\n'
def cases():
    r = random.Random(11961)
    cs = ['', 'db-1\n', 'db-1 db-2\n', 'db-1 db-1\n', 'b a\nc a\n', 'a b\nb c\nc a\n', 'a b\nb c\nc d\nd a\n',
          'z y\nx\na b\nb c\nc a\nd e\n', 'b a\na b\nc d\n', 'm n\nn o\no p\np m\nq m\nq o\n', 'a b\na c\nb c\nc d\nd e\ne f\n']
    cs += [gen(r, 10, 10, 0.0), gen(r, 12, 14, 0.1), gen(r, 400, 300, 0.0), gen(r, 400, 300, 0.01), gen(r, 3000, 2500, 0.001)]
    return cs
def big():
    # 이름 첫 서버가 한쪽 끝인 6만 단계 사슬 + 작은 묶음 8천 개(일부는 홀수 순환이라 CONFLICT)
    r = random.Random(11962)
    L = 60000
    ls = [f'n{i:06d} n{i + 1:06d}' for i in range(L - 1)]
    for c in range(8000):
        k = r.choice([2, 3, 4, 5])
        ns = [f'g{c:05d}-{j}' for j in range(k)]
        ls += [f'{ns[j]} {ns[(j + 1) % k]}' for j in range(k if k > 2 else 1)]
    ls += [f'solo{i:05d}' for i in range(1000)]
    r.shuffle(ls)
    return '\n'.join(ls) + '\n'
''', 'db-1 db-2\ndb-2 db-3\ncache-1 cache-2\ncache-2 cache-3\ncache-3 cache-1\nmq-1\nes-2 es-1\nes-3 es-1\n', big_limit=3)

# 실측(etude-linux, python 3.10, --cpus=1): 바른 풀이 0.40초. 캐시마다 다익스트라를 한 번씩 도는 풀이는 timeout 30(캐시 250곳),
#   호스트마다 가장 가까운 캐시를 찾을 때까지 다익스트라를 도는 풀이도 timeout 30(캐시에서 먼 2만 단계 사슬)
NEAR = Lab('nearest_cache', r'''
import random, heapq
def solve(inp):
    ls = inp.split('\n')
    caches = set(ls[0].split()) if ls else set()
    g, names = {}, set(caches)
    for x in ls[1:]:
        p = x.split()
        if not p: continue
        a, b, w = p[0], p[1], int(p[2])
        names.add(a); names.add(b)
        g.setdefault(a, []).append((b, w)); g.setdefault(b, []).append((a, w))
    best = {}
    h = [(0, c, c) for c in caches]
    heapq.heapify(h)
    while h:
        d, c, u = heapq.heappop(h)
        if u in best: continue
        best[u] = (d, c)
        for v, w in g.get(u, ()):
            if v not in best: heapq.heappush(h, (d + w, c, v))
    out = []
    for n in sorted(names - caches):
        out.append(f'{n} {best[n][1]} {best[n][0]}' if n in best else f'{n} NONE')
    return '\n'.join(out)
def gen(r, n, m, k, W):
    names = [f'h{i:04d}' for i in range(n)]
    cs = r.sample(names, k)
    ls = [' '.join(cs)]
    for _ in range(m):
        a, b = r.sample(names, 2)
        ls.append(f'{a} {b} {r.randint(1, W)}')
    return '\n'.join(ls) + '\n'
def cases():
    r = random.Random(11963)
    cs = ['', 'c1\n', 'c1\nweb c1 5\n', '\nweb api 3\n', 'c2 c1\nweb c1 5\nweb c2 5\n', 'cb ca\nx ca 4\nx cb 2\ny x 1\ny ca 2\n',
          'c1\nweb c1 7\nweb c1 3\nweb api 1\nlone1 lone2 4\n', 'c1 c2\nc1 c2 1\na c1 2\na c2 2\nb a 1\n', 'c9 c1\na b 1\nb c9 1\na c1 2\n']
    cs += [gen(r, 10, 12, 2, 5), gen(r, 15, 14, 3, 3), gen(r, 400, 700, 8, 20), gen(r, 3000, 5000, 30, 50)]
    return cs
def big():
    # 본 그물 2만 대(캐시 250곳, 링크 6만) + 그물 한 점에 매달린 2만 단계 사슬 + 캐시가 없는 섬
    r = random.Random(11964)
    M = 20000
    names = [f'h{i:05d}' for i in range(M)]
    cs = r.sample(names, 250)
    ls = []
    for i in range(1, M):
        ls.append(f'{names[i]} {names[r.randrange(i)]} {r.randint(1, 100)}')
    for _ in range(40000):
        a, b = r.sample(names, 2)
        ls.append(f'{a} {b} {r.randint(1, 100)}')
    prev = names[r.randrange(M)]
    for i in range(20000):
        ls.append(f'{prev} t{i:05d} {r.randint(1, 3)}'); prev = f't{i:05d}'
    ls += [f'iso{i:04d} iso{i + 1:04d} 5' for i in range(2000)]
    r.shuffle(ls)
    return ' '.join(cs) + '\n' + '\n'.join(ls) + '\n'
''', 'cache-b cache-a\nweb-1 cache-a 4\nweb-1 cache-b 9\nweb-2 web-1 2\nweb-2 cache-b 6\napi-1 web-2 1\napi-1 cache-b 7\ndb-1 db-2 3\n', big_limit=3)

# 실측(etude-linux, python 3.10, --cpus=1): 바른 풀이 0.42초. 제안마다 BFS 로 이미 이어졌는지 확인하는 크루스칼, 거점마다 남은 거점 전체를 훑는 프림 둘 다 timeout 30
#   (거점 2만 5천, 기존 회선 6천, 제안 8만 4천, 비용 1~1000 이라 같은 비용이 많다)
LINK = Lab('link_plan', r'''
import random
def solve(inp):
    par, offers, sites = {}, [], set()
    def find(x):
        while par[x] != x:
            par[x] = par[par[x]]; x = par[x]
        return x
    groups = 0
    def add(x):
        nonlocal groups
        if x not in par: par[x] = x; groups += 1
    def union(a, b):
        nonlocal groups
        ra, rb = find(a), find(b)
        if ra == rb: return False
        par[ra] = rb; groups -= 1
        return True
    rows = [x.split() for x in inp.split('\n') if x.strip()]
    for p in rows:
        for x in p[1:3]: add(x)
    for p in rows:
        if p[0] == 'have': union(p[1], p[2])
    for i, p in enumerate(rows):
        if p[0] == 'offer': offers.append((int(p[3]), i, p[1], p[2]))
    offers.sort()
    chosen, total = [], 0
    for c, i, a, b in offers:
        if union(a, b): chosen.append(i); total += c
    if groups > 1: return f'IMPOSSIBLE {groups}'
    chosen.sort()
    return '\n'.join([f'TOTAL {total}'] + [' '.join(rows[i][1:]) for i in chosen])
def gen(r, n, h, o, C, extra_site):
    names = [f'{r.choice(["seoul", "busan", "daegu", "idc"])}{i:03d}' for i in range(n)]
    ls = []
    for _ in range(h):
        a, b = r.sample(names, 2); ls.append(f'have {a} {b}')
    for _ in range(o):
        a, b = r.sample(names, 2); ls.append(f'offer {a} {b} {r.randint(1, C)}')
    ls += [f'site {x}' for x in names if r.random() < 0.2]
    if extra_site: ls.append('site island99')
    r.shuffle(ls)
    return '\n'.join(ls) + '\n'
def cases():
    r = random.Random(11965)
    cs = ['', 'site hq\n', 'have hq dc\n', 'offer hq dc 5\n', 'site hq\nsite dc\n', 'offer a b 3\noffer b a 3\n',
          'offer a b 5\noffer b c 5\noffer a c 5\n', 'have a b\noffer a b 9\noffer b c 4\noffer a c 4\n',
          'offer a a 1\noffer a b 7\nsite c\n', 'offer a b 2\noffer c d 2\nhave b c\noffer a d 1\noffer b d 3\n']
    cs += [gen(r, 8, 2, 12, 5, False), gen(r, 10, 3, 9, 3, False), gen(r, 300, 100, 1200, 50, False),
           gen(r, 300, 50, 900, 20, True), gen(r, 3000, 800, 9000, 100, False)]
    return cs
def big():
    # 거점 2만 5천, 기존 회선 6천, 제안 8만 4천(비용 1~1000). 앞쪽 거점 6천 남짓이 기존 회선으로 크게 묶여 있다
    r = random.Random(11966)
    n = 25000
    names = [f'site{i:05d}' for i in range(n)]
    ls = [f'have {names[i]} {names[i + 1]}' for i in range(0, 6000)]
    for i in range(6001, n):
        ls.append(f'offer {names[i]} {names[r.randrange(i)]} {r.randint(1, 1000)}')
    while len(ls) < 90000:
        a, b = r.sample(names, 2); ls.append(f'offer {a} {b} {r.randint(1, 1000)}')
    r.shuffle(ls)
    return '\n'.join(ls) + '\n'
''', 'have seoul-a seoul-b\noffer seoul-b busan 30\noffer seoul-a busan 20\noffer busan daegu 20\noffer seoul-a daegu 50\noffer daegu jeju 70\noffer seoul-b jeju 70\nsite idc\noffer idc daegu 15\n', big_limit=3)

b = SetBuilder(1196, '그래프 실전 심화: 반-친화 규칙으로 존 나누기, 가장 가까운 캐시, 가장 싼 회선 계획',
               '편집기에 파이썬 코드를 써서 실무 규칙이 얹힌 그래프 프로그램을 처음부터 씁니다. 같이 두면 안 되는 서버 쌍으로 두 존 나누기와 나눌 수 없는 묶음 찾기, '
               '캐시 여러 곳에서 동시에 시작해 호스트마다 지연이 가장 작은 캐시 고르기, 기존 회선은 그대로 두고 제안 회선 중 가장 싸게 모든 거점 잇기를 구하고, '
               '숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 136, 148, '🕸️',
               [{"title": "Python 문서: heapq", "url": "https://docs.python.org/3/library/heapq.html"},
                {"title": "Python 문서: collections.deque", "url": "https://docs.python.org/3/library/collections.html#collections.deque"}], 1196)
b.use_case = '이중화 배치 규칙 점검, CDN·캐시 배정, 회선 증설 견적처럼 서버와 링크가 수만 개인 운영 질문을 한 번 훑기로 바로 답할 수 있어요.'
b.advanced = True


def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


lab(ZONE, '같이 두면 안 되는 서버로 존 나누기',
    '`zone_split.py` 의 입력은 줄마다 `a b`(같은 샤드의 복제본이라 a 와 b 를 **다른 존**에 둬야 함) 또는 서버 이름 하나(규칙 없이 목록에만 있음)입니다. 같은 줄이 두 번 나오거나 `a b`·`b a` 가 함께 나올 수 있고, `a a` 처럼 잘못 적힌 규칙도 있습니다.\n\n'
    '존은 A 와 B 두 곳입니다. 규칙으로 (건너서라도) 이어진 서버들을 한 묶음으로 보고 묶음마다 이렇게 정합니다.\n\n'
    '- 묶음에서 **이름이 가장 앞서는** 서버를 A 에 두고, 나머지는 규칙을 따라 정해지는 존에 둡니다.\n'
    '- 규칙을 모두 지키도록 나눌 수 없는 묶음(`a a` 가 든 묶음 포함)은 묶음 전체를 `CONFLICT` 로 둡니다.\n\n'
    '모든 서버를 이름순으로 `서버 A`, `서버 B`, `서버 CONFLICT` 중 하나로 한 줄씩 출력하세요. 입력이 비었으면 아무것도 출력하지 않습니다.\n\n'
    '예시 입력의 답은 `cache-1 CONFLICT`, `cache-2 CONFLICT`, `cache-3 CONFLICT`, `db-1 A`, `db-2 B`, `db-3 A`, `es-1 A`, `es-2 B`, `es-3 B`, `mq-1 A` 입니다(cache 셋은 서로 달라야 해서 두 존으로 나눌 수 없고, es 묶음은 이름 첫 서버 es-1 이 A).',
    '서버를 이름순으로 보며 아직 존이 없는 서버에서 BFS 를 시작하세요(그 서버가 곧 묶음의 이름 첫 서버라 A). 이웃에 존이 없으면 반대 존을 주고, 이미 **같은 존**이면 그 묶음은 나눌 수 없습니다. '
    '충돌을 발견해도 BFS 를 끝까지 돌아 묶음 전체를 모은 뒤 한꺼번에 CONFLICT 로 적어야 합니다. 큰 입력은 6만 단계 사슬이라 재귀는 깊이 한도를 넘고, 색이 정해질 때까지 규칙 목록을 되풀이해 훑으면 사슬 길이만큼 다시 훑습니다.',
    "cat > /root/algo/zone_split.py <<'EOF'\nimport sys\n\ng = {}\nfor line in sys.stdin.read().split('\\n'):\n    p = line.split()\n    if not p:\n        continue\n    g.setdefault(p[0], [])\n    if len(p) == 2:\n        g.setdefault(p[1], [])\n        g[p[0]].append(p[1])\n        g[p[1]].append(p[0])\n\n"
    "zone = {}\nresult = {}\nfor s in sorted(g):\n    if s in zone:\n        continue\n    zone[s] = 'A'\n    group = [s]\n    ok = True\n    i = 0\n    while i < len(group):\n        u = group[i]\n        i += 1\n        other = 'B' if zone[u] == 'A' else 'A'\n"
    "        for v in g[u]:\n            if v not in zone:\n                zone[v] = other\n                group.append(v)\n            elif zone[v] == zone[u]:\n                ok = False\n    for u in group:\n        result[u] = zone[u] if ok else 'CONFLICT'\n\n"
    "print('\\n'.join(f'{n} {result[n]}' for n in sorted(g)))\nEOF\n"
    "python3 /root/algo/zone_split.py < /root/algo/zone_split_example.txt\n\n"
    "# 두 색 칠하기(이분 그래프 판정): 이어진 묶음의 색은 첫 서버 색 하나로 모두 정해진다. 같은 색 이웃을 만나면 홀수 길이 순환이 있다는 뜻이다\n"
    "# 서버와 규칙을 한 번씩만 보므로 O(N + E). 리스트를 큐처럼 앞에서부터 읽으면 묶음 목록이 그대로 남아 한꺼번에 CONFLICT 로 바꾸기 쉽다")

lab(NEAR, '호스트마다 가장 가까운 캐시',
    '`nearest_cache.py` 의 입력 첫 줄은 캐시 서버 이름들(공백으로 구분, 비어 있을 수 있음)이고, 다음 줄부터 링크 `a b 지연`(양방향, 지연은 1 이상의 정수 ms)입니다. 같은 두 서버 사이에 링크가 여러 개일 수 있습니다.\n\n'
    '캐시가 아닌 서버마다 링크를 따라 **지연 합이 가장 작은** 캐시를 고릅니다. 지연 합이 같은 캐시가 여럿이면 **캐시 이름이 앞서는** 쪽입니다. '
    '캐시가 아닌 서버(링크에 나온 서버)를 이름순으로 `서버 캐시 지연합` 으로 출력하고, 어느 캐시에도 닿지 않으면 `서버 NONE` 으로 출력하세요. 캐시 서버 자신은 출력하지 않습니다.\n\n'
    '예시 입력의 답은 `api-1 cache-a 7`, `db-1 NONE`, `db-2 NONE`, `web-1 cache-a 4`, `web-2 cache-a 6` 입니다(web-2 는 web-1 을 거쳐 cache-a 까지 2+4=6, cache-b 까지도 6 이라 이름이 앞서는 cache-a. api-1 도 cache-a 까지 1+6=7, cache-b 까지 7 이라 cache-a. db 둘은 캐시와 이어지지 않음).',
    '캐시마다 따로 다익스트라를 돌지 말고, **모든 캐시를 지연 0 으로 힙에 한꺼번에 넣고** 한 번만 도세요. 힙 항목을 `(지연합, 캐시 이름, 서버)` 로 두면 지연이 같을 때 이름이 앞서는 캐시가 먼저 꺼내집니다. '
    '서버는 처음 꺼낼 때 확정하고, 이미 확정된 서버를 다시 꺼내면 건너뜁니다. 큰 입력은 캐시 250곳에 캐시에서 먼 2만 단계 사슬이 있어, 캐시마다 또는 서버마다 따로 찾으면 시간이 모자랍니다.',
    "cat > /root/algo/nearest_cache.py <<'EOF'\nimport sys, heapq\n\nlines = sys.stdin.read().split('\\n')\ncaches = set(lines[0].split())\ng = {}\nnames = set(caches)\nfor line in lines[1:]:\n    p = line.split()\n    if not p:\n        continue\n    a, b, w = p[0], p[1], int(p[2])\n    names.update((a, b))\n"
    "    g.setdefault(a, []).append((b, w))\n    g.setdefault(b, []).append((a, w))\n\nbest = {}\nheap = [(0, c, c) for c in caches]\nheapq.heapify(heap)\nwhile heap:\n    d, c, u = heapq.heappop(heap)\n    if u in best:\n        continue\n    best[u] = (d, c)\n"
    "    for v, w in g.get(u, []):\n        if v not in best:\n            heapq.heappush(heap, (d + w, c, v))\n\nout = []\nfor n in sorted(names - caches):\n    if n in best:\n        out.append(f'{n} {best[n][1]} {best[n][0]}')\n    else:\n        out.append(f'{n} NONE')\nprint('\\n'.join(out))\nEOF\n"
    "python3 /root/algo/nearest_cache.py < /root/algo/nearest_cache_example.txt\n\n"
    "# 여러 출발점 다익스트라: 가상의 출발점 하나가 모든 캐시에 지연 0 링크로 이어졌다고 보면 보통 다익스트라 한 번이다\n"
    "# (지연합, 캐시 이름) 쌍을 거리로 쓰면 링크를 따라가도 순서가 유지되어 동점 규칙까지 한 번에 맞는다. O((N + E) log E)")

lab(LINK, '기존 회선은 두고 가장 싸게 모든 거점 잇기',
    '`link_plan.py` 의 입력은 줄마다 다음 셋 중 하나입니다.\n\n'
    '- `have a b`: 이미 깔린 회선(비용 없음)\n'
    '- `offer a b 비용`: 통신사가 제안한 새 회선(양방향, 비용은 1 이상의 정수)\n'
    '- `site a`: 아직 회선이 없는 거점\n\n'
    '줄에 나온 모든 거점이 (건너서라도) 서로 닿도록 제안 회선을 골라 계약하려고 합니다. 총비용이 가장 작아야 하고, 비용이 같은 제안끼리는 **입력에서 먼저 나온 제안**을 먼저 고려합니다(이미 이어진 두 거점을 잇는 제안은 계약하지 않음). '
    '모두 이을 수 있으면 첫 줄에 `TOTAL 총비용`, 다음 줄부터 계약할 제안을 입력 순서대로 `a b 비용` 으로 출력하세요. 제안을 모두 계약해도 이을 수 없으면 그때 남는 묶음 수를 `IMPOSSIBLE 묶음수` 로 출력합니다. 거점이 없거나 하나면 `TOTAL 0` 입니다.\n\n'
    '예시 입력의 답은 `TOTAL 125` 와 제안 네 줄입니다(seoul-a·seoul-b 는 이미 이어져 있음. 비용 순으로 idc-daegu 15, seoul-a-busan 20(같은 20 중 먼저 나옴), busan-daegu 20, daegu-jeju 70 을 고르고, seoul-b-busan 30 과 seoul-a-daegu 50 은 이미 이어진 거점이라 건너뜀).',
    '거점마다 대표를 두는 묶음 구조(유니온 파인드)를 만들어 기존 회선부터 합쳐 두세요. 그다음 제안을 `(비용, 입력 위치)` 순으로 정렬해 차례로 보며, 두 끝의 대표가 **다를 때만** 계약하고 합칩니다. '
    '묶음 수를 거점 수에서 시작해 합칠 때마다 1 줄이면 마지막에 이을 수 있는지 바로 압니다. 제안마다 BFS 로 이어졌는지 보거나, 거점마다 남은 거점 전체를 훑어 가장 싼 연결을 찾으면 큰 입력에서 끝나지 않습니다.',
    "cat > /root/algo/link_plan.py <<'EOF'\nimport sys\n\nrows = [line.split() for line in sys.stdin.read().split('\\n') if line.strip()]\nparent = {}\nfor p in rows:\n    for x in p[1:3]:\n        parent[x] = x\ngroups = len(parent)\n\n"
    "def find(x):\n    while parent[x] != x:\n        parent[x] = parent[parent[x]]\n        x = parent[x]\n    return x\n\ndef union(a, b):\n    global groups\n    ra, rb = find(a), find(b)\n    if ra == rb:\n        return False\n    parent[ra] = rb\n    groups -= 1\n    return True\n\n"
    "for p in rows:\n    if p[0] == 'have':\n        union(p[1], p[2])\noffers = sorted((int(p[3]), i) for i, p in enumerate(rows) if p[0] == 'offer')\nchosen = []\ntotal = 0\nfor cost, i in offers:\n    if union(rows[i][1], rows[i][2]):\n        chosen.append(i)\n        total += cost\n\n"
    "if groups > 1:\n    print('IMPOSSIBLE', groups)\nelse:\n    print('TOTAL', total)\n    for i in sorted(chosen):\n        print(' '.join(rows[i][1:]))\nEOF\n"
    "python3 /root/algo/link_plan.py < /root/algo/link_plan_example.txt\n\n"
    "# 크루스칼 최소 신장 트리: 싼 회선부터 보며 서로 다른 묶음을 잇는 것만 고르면 총비용이 가장 작다. 기존 회선은 비용 0 으로 먼저 합쳐 둔 것과 같다\n"
    "# 정렬 O(E log E) + 유니온 파인드(경로 줄이기) 거의 O(E). (비용, 입력 위치)로 순서를 완전히 정해 두면 어떤 올바른 풀이든 같은 회선을 고른다")

if __name__ == '__main__':
    preview(b)
