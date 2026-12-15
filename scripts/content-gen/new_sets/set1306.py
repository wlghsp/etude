import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_lab import Lab, quest
# 세트 1306: 알고리즘 단원 136(그래프) 응용. 객관식 2 + 빈칸 1 + 순서 1 + 코드 편집기 실습 3 (퀴즈 먼저, 실습 뒤). 심화 아님.
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 실습은 algo_lab.Lab 이 숨은 입력·큰 입력으로 채점한다.
# 겹침: 1162(최소 홉 BFS·영향 범위·칸 알고리즘 순서·인접 리스트·다익스트라 heappop), 1163(start_order·min_hops·min_latency·net_groups, 낡은 항목·대표끼리 합치기),
#   1168(build_time·rack_maze·dead_zones·within_k), 1180(cycle_path·deploy_waves·subtree_count, 0-1 BFS·묶음 수 기록 순서),
#   1188(perm_check·link_check·cname_resolve·hop_route), 1196(zone_split·nearest_cache·link_plan).
#   여기서는 아직 없던 기법을 다룬다: BFS 로 최소 홉 경로의 **개수** 세기(ECMP, 다중 링크 포함), 복제본 쌍의 위치 차이 측정으로 이은 그래프의 **상대 값(전위)** 매기기와
#   묶음이 다르면 모름, 합 대신 **병목(최솟값)을 최대로** 하는 경로(다익스트라 변형). 퀴즈는 방문 표시 시점(넣을 때·꺼낼 때), 경로 압축 없는 유니온 파인드의 사슬,
#   병목 경로의 갱신식, 다익스트라 전체 순서(1163 은 낡은 항목 하나만 물음).
#   같은 묶음 1300~1305 와도 다르다: 1300 clock_skew 는 쌍별 |차이| 합(정렬 기여도)이라 소재를 시계가 아닌 복제 위치로 잡았다. 그래프 기법을 쓰는 세트는 이 묶음에 없다.
# 큰 입력 실측(2026-12-15, etude-linux python 3.10·--cpus=1, 한도 3초)은 각 Lab 주석.

# 실측: 바른 풀이 큰 입력 0.21초. 거리를 구한 뒤 도착에서 거꾸로 메모 없이 경로를 세는 풀이는 timeout 30(경로가 약 2×10^17 개)
ECMP = Lab('ecmp_paths', r'''
import random
from collections import defaultdict, deque
def solve(inp):
    ls = [l for l in inp.split('\n') if l.strip()]
    if not ls: return ''
    s, t = ls[0].split()
    g = defaultdict(list)
    for l in ls[1:]:
        a, b = l.split()
        g[a].append(b); g[b].append(a)
    dist, cnt, q = {s: 0}, {s: 1}, deque([s])
    while q:
        u = q.popleft()
        for v in g[u]:
            if v not in dist:
                dist[v] = dist[u] + 1; cnt[v] = cnt[u]; q.append(v)
            elif dist[v] == dist[u] + 1:
                cnt[v] += cnt[u]
    return f'{dist[t]} {cnt[t]}' if t in dist else '-1 0'
def gen(r, n, m, multi):
    hs = [f'sw{i:03d}' for i in range(n)]
    es = []
    for i in range(1, n):
        es.append((hs[i], hs[r.randrange(max(0, i - 4), i)]))
    while len(es) < m:
        a, b = r.sample(hs, 2); es.append((a, b))
    for _ in range(multi):
        es.append(r.choice(es))
    r.shuffle(es)
    s, t = r.sample(hs, 2)
    return f'{s} {t}\n' + ''.join(f'{a} {b}\n' if r.random() < 0.5 else f'{b} {a}\n' for a, b in es)
def cases():
    r = random.Random(13061)
    cs = ['core edge\n', 'core core\n', 'core core\ncore a\na core\n', 'a c\na b\nb c\n', 'a c\na b\na b\nb c\n',
          'a d\na b\na c\nb d\nc d\nb c\n', 'a z\na b\nx z\n', 'a c\na c\na b\nb c\n',
          'a e\na b\na c\nb d\nc d\nd e\nb c\na x\nx y\ny e\n']
    cs += [gen(r, 8, 12, 2), gen(r, 30, 60, 5), gen(r, 300, 900, 30), gen(r, 3000, 12000, 200)]
    for c in cs:
        for l in c.split('\n')[1:]:
            if l: a, b = l.split(); assert a != b
    return cs
def big():
    r = random.Random(13062)
    es, nid = [], [0]
    def new():
        nid[0] += 1
        return f'n{nid[0]:06d}'
    s = new(); x = s; stage = [s]; nodes = [s]
    for i in range(40):
        y = new()
        for _ in range(r.choice([2, 3])):
            m = new(); es.append((x, m)); es.append((m, y)); nodes.append(m)
        if r.random() < 0.3:
            es.append((x, m))
        x = y; stage.append(y); nodes.append(y)
    t = x
    for _ in range(300):
        i = r.randrange(0, 40); j = min(40, i + r.randint(1, 3))
        prev = stage[i]
        for _ in range(2 * (j - i) + r.randint(0, 2)):
            v = new(); es.append((prev, v)); prev = v; nodes.append(v)
        es.append((prev, stage[j]))
    for _ in range(60000):
        v = new(); es.append((r.choice(nodes), v)); nodes.append(v)
    r.shuffle(es)
    return f'{s} {t}\n' + ''.join(f'{a} {b}\n' if r.random() < 0.5 else f'{b} {a}\n' for a, b in es)
''', 'leaf1 db1\nleaf1 spine1\nleaf1 spine2\nspine1 leaf2\nspine2 leaf2\nspine1 leaf3\nleaf2 db1\nleaf2 db1\nleaf3 db1\nleaf1 fw1\nfw1 fw2\nfw2 mgmt1\nmgmt1 db1\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.35초. 질의마다 측정값 그래프를 BFS 하는(닿으면 멈춤) 풀이는 timeout 40
GAP = Lab('replica_gap', r'''
import random
from collections import defaultdict
def solve(inp):
    ls = inp.split('\n')
    g = defaultdict(list)
    i = 0
    while i < len(ls) and ls[i].strip() != '---':
        if ls[i].strip():
            a, b, d = ls[i].split(); d = int(d)
            g[a].append((b, d)); g[b].append((a, -d))
        i += 1
    pot, comp = {}, {}
    for s in list(g):
        if s in pot: continue
        pot[s] = 0; comp[s] = s; st = [s]
        while st:
            u = st.pop()
            for v, d in g[u]:
                if v not in pot:
                    pot[v] = pot[u] + d; comp[v] = s; st.append(v)
    out = []
    for l in ls[i + 1:]:
        if not l.strip(): continue
        x, y = l.split()
        out.append(str(pot[y] - pot[x]) if comp[x] == comp[y] else '?')
    return '\n'.join(out)
def gen(r, n, groups, extra, q):
    hs = [f'db-{i:05d}' for i in range(n)]
    pos = {h: r.randint(-5000, 5000) for h in hs}
    r.shuffle(hs)
    cut = sorted(r.sample(range(1, n), groups - 1)) if groups > 1 else []
    parts = [hs[a:b] for a, b in zip([0] + cut, cut + [n])]
    es = []
    for p in parts:
        for i in range(1, len(p)):
            es.append((p[r.randrange(max(0, i - 50), i)], p[i]))
        for _ in range(int(len(p) * extra)):
            if len(p) > 1: es.append(tuple(r.sample(p, 2)))
    r.shuffle(es)
    meas = []
    for a, b in es:
        if r.random() < 0.5: a, b = b, a
        meas.append(f'{a} {b} {pos[b] - pos[a]}\n')
    qs = []
    for _ in range(q):
        if r.random() < 0.6:
            p = r.choice(parts); x, y = r.choice(p), r.choice(p)
        else:
            x, y = r.choice(hs), r.choice(hs)
        qs.append(f'{x} {y}\n')
    return ''.join(meas) + '---\n' + ''.join(qs)
def cases():
    r = random.Random(13063)
    cs = ['---\n', 'a b 5\n---\n', 'a b 5\n---\na b\nb a\na a\n', 'a b 5\nb c -3\n---\na c\nc a\n', 'a b 5\nc d 1\n---\na d\nd c\nb a\n',
          'a b 5\nb a -5\na b 5\n---\nb a\n', 'a b 2\nb c 3\nc a -5\n---\nc b\na c\n', 'x y 0\ny z -7\n---\nz x\nx z\n']
    cs += [gen(r, 6, 2, 0.5, 8), gen(r, 40, 3, 0.3, 40), gen(r, 500, 5, 0.2, 500), gen(r, 5000, 8, 0.2, 3000)]
    for c in cs:
        top, _, bot = c.partition('---\n')
        names = {w for l in top.split('\n') if l for w in l.split()[:2]}
        for l in bot.split('\n'):
            if l: assert set(l.split()) <= names
    return cs
def big():
    return gen(random.Random(13064), 40000, 4, 0.3, 40000)
''', 'db1 db2 12\ndb2 db3 -30\nsrc db1 5\nlog1 log2 7\ndb3 db1 18\n---\nsrc db3\ndb3 src\ndb2 db2\ndb1 log1\nlog2 log1\n', big_limit=3)

# 실측: 바른 풀이 큰 입력 0.39초. 값이 좋아진 장비를 큐에 다시 넣는 풀이(SPFA)는 25초, 링크 목록을 바뀌는 것이 없을 때까지 되풀이해 고치는 풀이는 timeout 40.
#   큰 입력은 긴 백본 사슬(넓음) + 사슬 장비마다 좁은 링크로 이어진 지점 50곳이라, 사슬이 한 칸 나아갈 때마다 지점 50곳이 모두 다시 좋아진다
WIDE = Lab('wide_route', r'''
import random, heapq
from collections import defaultdict
def solve(inp):
    ls = [l for l in inp.split('\n') if l.strip()]
    if not ls: return ''
    hub = ls[0].strip()
    g = defaultdict(list)
    for l in ls[1:]:
        a, b, w = l.split(); w = int(w)
        g[a].append((b, w)); g[b].append((a, w))
    INF = 10 ** 18
    best = {hub: INF}; pq = [(-INF, hub)]
    while pq:
        nb, u = heapq.heappop(pq)
        if -nb < best[u]: continue
        for v, w in g[u]:
            c = min(-nb, w)
            if c > best.get(v, 0):
                best[v] = c; heapq.heappush(pq, (-c, v))
    return '\n'.join(f'{h} {best[h]}' if h in best else f'{h} -' for h in sorted(g) if h != hub)
def gen(r, n, m, hi):
    hs = ['hq'] + [f'br-{i:03d}' for i in range(1, n)]
    es = []
    for i in range(1, n):
        es.append((hs[i], hs[r.randrange(max(0, i - 5), i)], r.randint(1, hi)))
    while len(es) < m:
        a, b = r.sample(hs, 2); es.append((a, b, r.randint(1, hi)))
    r.shuffle(es)
    return 'hq\n' + ''.join(f'{a} {b} {w}\n' if r.random() < 0.5 else f'{b} {a} {w}\n' for a, b, w in es)
def cases():
    r = random.Random(13065)
    cs = ['hq\n', 'hq\na b 10\n', 'hq\nhq a 100\na b 50\nhq b 20\n', 'hq\nhq a 10\nhq a 40\n', 'hq\nhq a 5\na b 100\nhq c 100\nc b 90\n',
          'hq\nhq a 30\na b 30\nb c 30\nhq c 10\nc d 50\nx y 70\n', 'hq\nb hq 7\nb a 9\na c 9\nc b 1000\n']
    cs += [gen(r, 6, 8, 20), gen(r, 30, 70, 100), gen(r, 400, 1500, 1000), gen(r, 4000, 15000, 10000)]
    return cs
def big():
    r = random.Random(13066)
    L, K = 1500, 50
    names = [f'br-{i:05d}' for i in range(1, 10000)]
    r.shuffle(names)
    chain = ['hq'] + names[:L]
    tg = names[L:L + K]
    rest = names[L + K:]
    es = []
    for i in range(L, 0, -1):
        es.append((chain[i - 1], chain[i], 9000 - 4000 * i // L + r.randint(0, 300)))
    for i in range(L, 0, -1):
        for j, t in enumerate(tg):
            if r.random() < 0.9:
                es.append((chain[i], t, 3 * i + j + 1))
    old = chain + tg
    for h in rest:
        es.append((r.choice(old), h, r.randint(1, 400))); old.append(h)
    for _ in range(10000):
        a, b = r.sample(old, 2); es.insert(r.randrange(len(es)), (a, b, r.randint(1, 300)))
    return 'hq\n' + ''.join(f'{a} {b} {w}\n' if r.random() < 0.5 else f'{b} {a} {w}\n' for a, b, w in es)
''', 'hq\nhq seoul 1000\nseoul busan 200\nhq daegu 400\ndaegu busan 300\nbusan jeju 500\nhq jeju 100\ngwangju mokpo 800\n', big_limit=3)

b = SetBuilder(1306, '그래프 응용: 최소 홉 경로의 개수, 비교 측정으로 맞춘 복제 위치 차이, 대역폭이 가장 넓은 경로',
               '그래프를 한 단계 응용합니다. 방문 표시를 넣는 시점, 경로 압축이 없는 유니온 파인드가 느려지는 까닭, 병목이 가장 넓은 경로의 갱신식, 다익스트라의 전체 순서를 퀴즈로 익히고, '
               '편집기에 파이썬 코드를 써서 두 장비 사이 최소 홉 경로가 몇 개인지(ECMP), 복제본 두 대씩 비교한 적용 위치 차이로 아무 두 복제본의 차이를, 본사에서 지점마다 가장 넓은 대역폭을 구해 '
               '숨은 입력과 큰 입력(3초 한도)으로 채점합니다.',
               'linux', '알고리즘', 136, 148, '🕸️',
               [{"title": "Python 문서: collections.deque", "url": "https://docs.python.org/3/library/collections.html#collections.deque"},
                {"title": "Python 문서: heapq", "url": "https://docs.python.org/3/library/heapq.html"}], 1306)
b.use_case = '경로가 몇 갈래로 나뉘는지, 직접 비교하지 않은 두 복제본의 적용 위치 차이, 어느 지점까지 얼마의 대역폭을 보장할 수 있는지를 연결 목록만으로 빠르게 계산할 수 있어요.'

b.choice('같은 호스트가 큐에 여러 번',
         '호스트 **1만 대**, 링크 **50만 개**인 네트워크에서 BFS 로 최소 홉을 구합니다. 방문 표시를 **큐에 넣을 때가 아니라 꺼낼 때** 하도록 썼습니다(꺼낸 호스트가 이미 방문했으면 건너뜀). 어떻게 될까요?',
         '꺼내기 전까지는 아직 방문이 아니므로, 그 사이 다른 이웃이 같은 호스트를 또 넣을 수 있습니다.',
         ['답은 맞지만 같은 호스트가 큐에 여러 번 들어간다', '먼저 넣은 쪽이 늦게 꺼내져 최소 홉이 틀린다', '순환에서 빠져나오지 못해 끝나지 않는다', '홉 수도 맞고 큐에도 호스트마다 한 번씩만 들어간다'], 0,
         '큐는 먼저 넣은 것을 먼저 꺼내므로 홉 수가 작은 것부터 꺼내지고, 어떤 호스트가 처음 꺼내질 때의 홉 수가 최소라 답은 맞습니다. 순환이 있어도 이미 꺼낸 호스트는 건너뛰므로 끝납니다. '
         '하지만 꺼내기 전까지는 표시가 없어 그 호스트를 이웃으로 둔 호스트마다 한 번씩 넣을 수 있어, 큐에 최대 링크 수(양방향 100만 번)만큼 쌓입니다. 1만 대짜리 일에 100만 칸을 쓰는 셈입니다. '
         '넣을 때 표시하면 호스트마다 한 번만 들어갑니다. 가중치가 있는 다익스트라는 반대로 꺼낼 때 확정해야 맞습니다.')

b.choice('대표를 찾는 데 오래 걸린다',
         '장비 **10만 대**를 `union(i, i + 1)` 로 0번부터 차례로 이었습니다. `find(x)` 는 `while parent[x] != x: x = parent[x]` 로 대표까지 올라가고, `union(a, b)` 는 `parent[find(a)] = find(b)` 입니다. '
         '그 뒤 장비마다 `find` 를 한 번씩 부르면 어떻게 될까요?',
         '`union(0, 1)`, `union(1, 2)` 뒤에 0 의 부모, 1 의 부모를 적어 보세요.',
         ['부모를 따라가는 횟수가 모두 합쳐 약 50억 번이다', '장비마다 부모를 한 번만 따라가면 대표에 닿는다', '재귀가 아니라서 사슬이 길어도 금방 끝난다', '`union` 을 하는 동안 이미 오래 걸려 `find` 는 빠르다'], 0,
         '`union(i, i + 1)` 을 부를 때 i 는 아직 대표라 `parent[i] = i + 1` 이 되고, 결국 0 → 1 → 2 → … → 99999 인 한 줄 사슬이 됩니다(이을 때는 매번 한 번에 끝나 빠름). '
         '장비 x 의 `find` 는 99999 - x 번 올라가므로 모두 합쳐 약 10만²/2 = 50억 번입니다. 재귀가 아니어도 횟수 자체가 많습니다. '
         '올라가며 부모를 대표 쪽으로 당겨 두는 경로 압축(`parent[x] = parent[parent[x]]`)이나, 작은 묶음을 큰 묶음 아래에 붙이는 크기 기준 합치기를 쓰면 거의 상수 번으로 줄어듭니다.')

b.fill('병목이 가장 넓은 경로',
       '링크마다 대역폭이 있고, 경로의 대역폭은 그 경로에서 **가장 좁은 링크**의 대역폭입니다. 본사에서 각 지점까지 경로 대역폭이 가장 큰 값을 다익스트라처럼 구합니다. '
       '`best[u]` 는 지금까지 찾은 u 까지의 가장 큰 경로 대역폭이고, 힙에는 `(-대역폭, 장비)` 를 넣어 큰 것부터 꺼냅니다. u 를 거쳐 v 로 갈 때의 경로 대역폭을 구하는 빈칸을 고르세요.',
       '경로에 링크 하나가 더 붙으면 경로의 대역폭은 늘 수 없습니다.',
       'while pq:\n    nb, u = heapq.heappop(pq)\n    if -nb < best[u]:\n        continue\n    for v, w in g[u]:\n        c = {0}(-nb, w)\n        if c > best.get(v, 0):\n            best[v] = c\n            heapq.heappush(pq, (-c, v))',
       ['min', 'max', 'pow', 'abs'], [0],
       'u 까지의 경로 대역폭이 `-nb` 이고 링크 u–v 가 `w` 이면, 이어 붙인 경로에서 가장 좁은 곳은 `min(-nb, w)` 입니다. `max` 를 쓰면 좁은 링크를 무시해 실제로 못 내는 대역폭이 나옵니다. '
       '합 대신 최솟값을 쓰고, 작은 것 대신 큰 것부터 꺼낸다는 점만 다익스트라와 다릅니다. 경로를 늘려도 값이 커지지 않으므로 처음 꺼낼 때의 값이 최종 값입니다.')

b.order('지연 합이 가장 작은 경로 구하기',
        '링크마다 지연(0 이상)이 있는 네트워크에서 출발 장비부터 모든 장비까지 지연 합이 가장 작은 값을 다익스트라로 구합니다. 처음부터 끝까지 순서대로 놓으세요.',
        '시작값을 정하고, 가장 가까운 것을 꺼내고, 낡은 항목을 거르고, 이웃을 고치는 일을 되풀이합니다.',
        ['힙에서 지연이 가장 작은 `(d, u)` 를 꺼낸다',
         '이웃 v 마다 `d + 링크 지연` 이 기록보다 작으면 기록을 고치고 힙에 넣는다',
         '출발 장비의 지연을 0 으로 기록하고 `(0, 출발 장비)` 를 힙에 넣는다',
         '위 과정을 힙이 빌 때까지 되풀이한다',
         '꺼낸 d 가 u 에 기록된 지연보다 크면 낡은 항목이니 건너뛴다'],
        [2, 0, 4, 1, 3],
        '시작을 0 으로 넣고 → 가장 작은 것을 꺼내고 → 기록보다 크면 같은 장비가 더 작은 값으로 이미 처리된 낡은 항목이라 건너뛰고 → 이웃을 고쳐 넣고 → 힙이 빌 때까지 되풀이합니다. '
        '힙에 넣고 꺼내는 일이 링크마다 많아야 한 번이라 O(E log E) 입니다. 지연이 음수인 링크가 있으면 먼저 꺼낸 값이 최소라는 전제가 깨져 쓸 수 없습니다.')


def lab(L, title, desc, hint, sol):
    quest(b, chk, L, title, desc, hint, sol)


lab(ECMP, '두 장비 사이 최소 홉 경로가 몇 갈래인가',
    '`ecmp_paths.py` 의 입력 첫 줄은 `출발 도착` 장비 이름, 다음 줄부터 링크 `a b` 입니다(양방향, a 와 b 는 서로 다른 장비). 같은 두 장비 사이에 링크가 여러 개면 **서로 다른 경로**로 셉니다. '
    '라우터는 홉 수가 가장 적은 경로들에 트래픽을 나눠 보냅니다(ECMP).\n\n'
    '`최소 홉 수 경로 개수` 를 한 줄로 출력하세요. 닿지 않으면 `-1 0`, 출발과 도착이 같으면 `0 1` 입니다. 경로 개수는 아주 클 수 있으니 그대로(정확한 정수로) 출력합니다.\n\n'
    '예시 입력의 답은 `3 5` 입니다(spine1·spine2 를 지나 leaf2 로 가는 2갈래 × leaf2–db1 링크 2개 = 4, spine1 → leaf3 → db1 이 1, fw1 을 지나는 길은 4홉이라 세지 않음).',
    'BFS 로 거리를 정하면서 장비마다 "거기까지 최소 홉 경로 수"도 함께 셉니다. 처음 닿을 때는 앞 장비의 수를 물려받고, 이미 같은 거리로 닿은 장비에 또 닿으면 더합니다. '
    '거리가 같은 층 안의 링크는 세지 않습니다. 경로를 하나하나 따라가며 세면 큰 입력에서 경로가 10^16 개가 넘습니다.',
    "cat > /root/algo/ecmp_paths.py <<'EOF'\nimport sys\nfrom collections import defaultdict, deque\n\n"
    "lines = [l for l in sys.stdin.read().split('\\n') if l.strip()]\nsrc, dst = lines[0].split()\ngraph = defaultdict(list)\nfor line in lines[1:]:\n    a, b = line.split()\n    graph[a].append(b)\n    graph[b].append(a)\n\n"
    "hops = {src: 0}\nways = {src: 1}\nqueue = deque([src])\nwhile queue:\n    u = queue.popleft()\n    for v in graph[u]:\n        if v not in hops:\n            hops[v] = hops[u] + 1\n            ways[v] = ways[u]\n            queue.append(v)\n"
    "        elif hops[v] == hops[u] + 1:\n            ways[v] += ways[u]\n\nif dst in hops:\n    print(hops[dst], ways[dst])\nelse:\n    print(-1, 0)\nEOF\n"
    "python3 /root/algo/ecmp_paths.py < /root/algo/ecmp_paths_example.txt\n\n"
    "# 장비 u 를 꺼낼 때는 u 보다 한 홉 가까운 장비가 모두 먼저 꺼내졌으므로 ways[u] 가 이미 다 더해져 있다\n"
    "# 같은 링크가 두 줄이면 이웃 목록에 두 번 들어가 자연히 두 번 더해진다. 전체 O(장비 + 링크)")

lab(GAP, '비교 측정으로 두 복제본의 적용 위치 차이 구하기',
    '`replica_gap.py` 의 입력은 `---` 줄 위가 측정값, 아래가 질의입니다. 모니터링이 DB 복제본을 두 대씩 비교해, 측정값 `A B d` 는 **B 가 적용한 로그 위치가 A 보다 d 트랜잭션 앞선다**(B − A = d, 뒤처지면 음수)는 뜻입니다. 같은 순간에 잰 값이라 측정값끼리는 서로 어긋나지 않습니다. '
    '질의 `X Y` 마다 **Y 가 X 보다 몇 트랜잭션 앞서는지**(Y − X, 뒤처지면 음수)를 한 줄에 하나씩 출력하세요. 측정값을 이어서도 두 복제본을 잇지 못하면 `?` 입니다. 질의의 복제본은 모두 측정값에 나오는 복제본입니다.\n\n'
    '예시 입력의 답은 `-13`, `13`, `0`, `?`, `-7` 입니다(src → db1 → db2 → db3 은 5 + 12 − 30 = 17 − 30 = −13 이고, db 쪽 묶음과 log 쪽 묶음은 이어지지 않음).',
    '측정값마다 A → B 에 d, B → A 에 −d 를 단 양방향 그래프를 만들고, 묶음마다 아무 복제본을 0 으로 두고 따라가며 `값[v] = 값[u] + d` 로 모든 복제본의 값을 매기세요(묶음 번호도 함께). '
    '그러면 질의는 같은 묶음일 때 `값[Y] − 값[X]` 한 번입니다. 질의마다 그래프를 새로 따라가면 질의 4만 개가 저마다 복제본 수천~수만 대를 다시 훑습니다.',
    "cat > /root/algo/replica_gap.py <<'EOF'\nimport sys\nfrom collections import defaultdict\n\n"
    "top, _, bottom = sys.stdin.read().partition('---')\ngraph = defaultdict(list)\nfor line in top.split('\\n'):\n    if line.strip():\n        a, b, d = line.split()\n        graph[a].append((b, int(d)))\n        graph[b].append((a, -int(d)))\n\n"
    "value, group = {}, {}\nfor root in list(graph):\n    if root in value:\n        continue\n    value[root] = 0\n    group[root] = root\n    stack = [root]\n    while stack:\n        u = stack.pop()\n        for v, d in graph[u]:\n            if v not in value:\n                value[v] = value[u] + d\n                group[v] = root\n                stack.append(v)\n\n"
    "for line in bottom.split('\\n'):\n    if line.strip():\n        x, y = line.split()\n        print(value[y] - value[x] if group[x] == group[y] else '?')\nEOF\n"
    "python3 /root/algo/replica_gap.py < /root/algo/replica_gap_example.txt\n\n"
    "# 묶음마다 기준 복제본을 0 으로 둔 '상대 위치'를 매기면, 같은 묶음 안 두 복제본의 차이는 어느 경로로 가도 같다(측정이 어긋나지 않으므로)\n"
    "# 측정이 들어오는 대로 답해야 하면 대표까지의 차이를 함께 저장하는 유니온 파인드로도 같은 일을 한다. 전체 O(복제본 + 측정 + 질의)")

lab(WIDE, '본사에서 지점마다 가장 넓은 대역폭 경로',
    '`wide_route.py` 의 입력 첫 줄은 본사 장비 이름, 다음 줄부터 링크 `a b 대역폭` 입니다(양방향, 대역폭은 1 이상의 정수 Mbps, 같은 두 장비 사이 링크가 여러 개일 수 있음). '
    '경로의 대역폭은 그 경로에서 **가장 좁은 링크**의 대역폭입니다.\n\n'
    '입력에 나온 장비 중 본사를 뺀 모두를 이름순(문자열 순)으로 `장비 대역폭` 꼴로 출력하세요. 대역폭은 본사에서 그 장비까지 경로 대역폭의 **최댓값**이고, 닿지 않으면 `장비 -` 입니다.\n\n'
    '예시 입력의 답에서 busan 은 `300` 입니다(hq → seoul → busan 은 200, hq → daegu → busan 은 300).',
    '다익스트라와 같은 틀에 "합" 대신 "최솟값"을, "작은 것부터" 대신 "큰 것부터"를 넣으세요. 힙에 `(-대역폭, 장비)` 로 넣으면 큰 것부터 꺼내지고, 처음 꺼낼 때의 값이 최종 값입니다. '
    '링크 목록을 바뀌는 것이 없을 때까지 되풀이해 고치면 큰 입력에서 수만 바퀴를 돕니다.',
    "cat > /root/algo/wide_route.py <<'EOF'\nimport sys, heapq\nfrom collections import defaultdict\n\n"
    "lines = [l for l in sys.stdin.read().split('\\n') if l.strip()]\nhub = lines[0].strip()\ngraph = defaultdict(list)\nfor line in lines[1:]:\n    a, b, w = line.split()\n    graph[a].append((b, int(w)))\n    graph[b].append((a, int(w)))\n\n"
    "best = {hub: float('inf')}\nheap = [(-best[hub], hub)]\nwhile heap:\n    nb, u = heapq.heappop(heap)\n    if -nb < best[u]:\n        continue\n    for v, w in graph[u]:\n        c = min(-nb, w)\n        if c > best.get(v, 0):\n            best[v] = c\n            heapq.heappush(heap, (-c, v))\n\n"
    "for h in sorted(graph):\n    if h != hub:\n        print(h, best[h] if h in best else '-')\nEOF\n"
    "python3 /root/algo/wide_route.py < /root/algo/wide_route_example.txt\n\n"
    "# 경로에 링크를 더 붙이면 병목은 줄거나 그대로라, 가장 넓은 것부터 확정하는 다익스트라가 그대로 맞는다. O(E log E)\n"
    "# 링크를 넓은 것부터 하나씩 이어 가며(유니온 파인드) 본사 묶음에 처음 들어올 때의 링크 대역폭을 적어도 같은 답이 나온다")

if __name__ == '__main__':
    preview(b)
