import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1162: 알고리즘 단원 136(그래프) 첫 세트. 객관식 5 + 빈칸 2 + 순서 1 + 실습 2.
# 근거: 2026-12-09 Jiho "진행"(남은 6단원). 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 실습 두 개:
#   1) 서비스 의존 목록에서 어떤 서비스가 죽으면 영향을 받는 서비스 전부(거꾸로 따라가기, BFS/DFS)를 찾는다.
#   2) 호스트 연결 목록에서 bastion 부터 대상 호스트까지 최소 몇 번 건너가야 하는지(BFS)를 구한다.
#   값은 setup 마다 무작위이고 기대값은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다, 1115 와 같음).
# 겹침: 734(리눅스)가 tsort 로 시작 순서를 만든다(셸 도구). 992(네트워크)가 라우팅 프로토콜 개념(링크 상태·거리 벡터)을 다룬다.
#   여기서는 tsort 명령은 묻지 않고 진입 차수로 순서를 만드는 원리(칸 알고리즘)와 방문 집합·BFS 를 다룬다. 같은 단원 1163 은 코드 실습이다.

IMPACT_GEN = r'''import random
r = random.Random()
words = ['auth', 'user', 'order', 'pay', 'cart', 'search', 'mail', 'push', 'cdn', 'log', 'metric', 'queue', 'cache', 'db', 'file', 'img', 'geo', 'promo', 'review', 'stock']
names = []
for w in words:
    for s in ('api', 'svc', 'worker', 'batch'):
        names.append(f'{w}-{s}')
r.shuffle(names)
names = names[:70]
deps = {n: set() for n in names}
for i, n in enumerate(names):
    if i == 0:
        continue
    for d in r.sample(names[:i], min(i, r.randint(0, 3))):
        deps[n].add(d)
# 순환 하나(서로 기대는 두 서비스)를 넣는다: 방문 표시 없이 따라가면 끝나지 않는다
a, b = r.sample(names[20:], 2)
deps[a].add(b); deps[b].add(a)
lines = [f'{n}: ' + ' '.join(sorted(deps[n])) for n in names]
r.shuffle(lines)
open('/root/algo/deps.txt', 'w').write('\n'.join(l.rstrip() for l in lines) + '\n')
rev = {n: [] for n in names}
for n in names:
    for d in deps[n]:
        rev[d].append(n)
def hit(x):
    seen, st = {x}, [x]
    while st:
        for m in rev[st.pop()]:
            if m not in seen:
                seen.add(m); st.append(m)
    seen.discard(x)
    return seen
cand = [n for n in names if 8 <= len(hit(n)) <= 30]
x = r.choice(cand) if cand else max(names, key=lambda n: len(hit(n)))
open('/root/algo/target.txt', 'w').write(x + '\n')
open('/var/tmp/.lab_impact', 'w').write(''.join(f'{m}\n' for m in sorted(hit(x))))
'''
IMPACT_SETUP = (f"rm -f /root/algo/deps.txt /root/algo/target.txt /tmp/impact.txt /var/tmp/.lab_impact && mkdir -p /root/algo && "
                f"echo {base64.b64encode(IMPACT_GEN.encode()).decode()} | base64 -d > /var/tmp/.lab_gen.py && python3 /var/tmp/.lab_gen.py; rc=$?; rm -f /var/tmp/.lab_gen.py; exit $rc")

HOPS_GEN = r'''import random, collections
r = random.Random()
hosts = ['bastion'] + [f'host-{i:03d}' for i in range(1, 200)]
edges = set()
for i in range(1, len(hosts)):
    j = r.randrange(max(0, i - 6), i)
    edges.add(tuple(sorted((hosts[i], hosts[j]))))
for _ in range(40):
    a, b = r.sample(hosts, 2)
    edges.add(tuple(sorted((a, b))))
el = [f'{a} {b}' if r.random() < 0.5 else f'{b} {a}' for a, b in edges]
r.shuffle(el)
open('/root/algo/links.txt', 'w').write('\n'.join(el) + '\n')
g = collections.defaultdict(list)
for a, b in edges:
    g[a].append(b); g[b].append(a)
dist = {'bastion': 0}
q = collections.deque(['bastion'])
while q:
    u = q.popleft()
    for v in g[u]:
        if v not in dist:
            dist[v] = dist[u] + 1; q.append(v)
far = max(dist.values())
t = r.choice([h for h, d in dist.items() if d >= max(4, far - 3)])
open('/root/algo/hops_target.txt', 'w').write(t + '\n')
open('/var/tmp/.lab_hops', 'w').write(f'{dist[t]}\n')
'''
HOPS_SETUP = (f"rm -f /root/algo/links.txt /root/algo/hops_target.txt /tmp/hops.txt /var/tmp/.lab_hops && mkdir -p /root/algo && "
              f"echo {base64.b64encode(HOPS_GEN.encode()).decode()} | base64 -d > /var/tmp/.lab_gen.py && python3 /var/tmp/.lab_gen.py; rc=$?; rm -f /var/tmp/.lab_gen.py; exit $rc")


def same(f, h):
    """빈 줄과 줄 끝 공백을 빼고 기대값과 같은지"""
    return f'[ -s {h} ] && [ "$(sed "s/[ \\t]*$//" {f} 2>/dev/null | grep .)" = "$(grep . {h})" ]'


b = SetBuilder(1162, '그래프: 의존 관계와 네트워크를 따라가기, 영향 범위와 최소 홉',
               '서비스 의존, 호스트 연결처럼 "무엇이 무엇과 이어져 있나"를 그래프로 보고 따라가는 법을 익힙니다. 인접 리스트, 방문 집합, 너비 우선 탐색(BFS)으로 최소 단계 구하기, '
               '진입 차수로 시작 순서 정하기와 순환 찾기, 가중치가 있을 때의 차이를 다루고, 터미널에서 어떤 서비스가 죽을 때 영향을 받는 서비스 전부와 bastion 에서 대상 호스트까지의 최소 홉을 구합니다.',
               'linux', '알고리즘', 136, 130, '🕸️',
               [{"title": "Python 문서: collections.deque", "url": "https://docs.python.org/3/library/collections.html#collections.deque"},
                {"title": "Python 문서: graphlib", "url": "https://docs.python.org/3/library/graphlib.html"}], 1162)
b.use_case = '장애가 어디까지 번지는지, 어떤 순서로 띄워야 하는지, 몇 번 건너야 닿는지를 의존 목록과 연결 목록만으로 정확히 계산할 수 있어요.'

b.choice('최소 몇 번 건너가나',
         '호스트 연결 목록(모든 연결의 비용이 같음)에서 bastion 부터 db 서버까지 **가장 적은 홉 수**를 구하려 합니다. 알맞은 방법은 무엇일까요?',
         '가까운 것부터 차례로 퍼져 나가면 처음 닿은 순간이 곧 최소입니다.',
         ['큐로 너비 우선 탐색(BFS)', '스택으로 깊이 우선 탐색(DFS)', '이름순으로 정렬해 훑기', '아무 경로나 찾아 그 길이 쓰기'], 0,
         'BFS 는 거리 1 인 곳을 모두 본 다음 거리 2 로 넘어가므로 처음 닿은 때의 단계 수가 최소입니다. DFS 는 한 방향으로 깊이 먼저 들어가 처음 찾은 길이 최소라는 보장이 없고, '
         '이름 정렬은 연결과 상관없으며, 아무 경로는 돌아가는 길일 수 있습니다. 연결마다 비용(지연)이 다르면 BFS 대신 다익스트라를 씁니다.')

b.choice('방문 표시를 빼먹으면',
         '서비스 의존을 따라가는 코드에서 **방문한 서비스를 기록하지 않았습니다**. `a` 는 `b` 에, `b` 는 `a` 에 기대는 의존이 하나 있을 때 무슨 일이 생길까요?',
         '`a` 에서 `b` 로, `b` 에서 다시 `a` 로 가면?',
         ['둘 사이를 끝없이 오가며 멈추지 않는다', '두 서비스를 건너뛰고 끝난다', '순환이 있으면 파이썬이 알아서 멈춘다', '결과가 이름순으로 바뀐다'], 0,
         '그래프에는 순환이 있을 수 있어 방문 집합이 없으면 같은 곳을 계속 돕니다(스택·큐가 끝없이 커지거나 재귀가 RecursionError). `visited` 에 넣고, 넣을 때(또는 꺼낼 때) 이미 본 것은 건너뜁니다. '
         '트리와 달리 그래프에서는 방문 표시가 필수입니다.')

b.choice('시작 순서를 정할 수 없다',
         '"먼저 떠야 하는 서비스 → 나중 서비스" 의존으로 시작 순서를 정합니다. 진입 차수(나를 기다리게 하는 의존 수)가 0 인 것부터 하나씩 빼 나갔는데, **모든 서비스를 빼기 전에** 진입 차수 0 인 것이 없어졌습니다. 무엇을 뜻할까요?',
         '남은 서비스들은 서로를 기다리고 있습니다.',
         ['남은 서비스들 사이에 순환 의존이 있다', '남은 서비스는 아무 순서로 띄워도 된다', '진입 차수를 잘못 셌을 뿐 순서는 이미 완성됐다', '서비스 이름이 겹친다'], 0,
         '남은 서비스가 모두 진입 차수 1 이상이면 서로가 서로를 기다리는 순환이 있다는 뜻입니다. 이 방법(칸 알고리즘)은 순서를 만들면서 순환도 함께 찾아냅니다. '
         '`graphlib.TopologicalSorter` 는 이때 `CycleError` 를 냅니다. 남은 것을 아무 순서로 띄우면 의존이 깨집니다.')

b.choice('인접 리스트와 인접 행렬',
         '호스트 10만 대, 연결 30만 개인 네트워크를 메모리에 담습니다. 인접 행렬(호스트×호스트 표) 대신 인접 리스트(호스트마다 이웃 목록)를 쓰는 이유로 알맞은 것은 무엇일까요?',
         '표의 칸 수와 실제 연결 수를 비교해 보세요.',
         ['행렬은 연결이 적어도 100억 칸이 든다', '리스트가 "두 호스트가 이어졌나?"를 항상 더 빨리 답한다', '행렬로는 BFS 를 할 수 없다', '리스트는 방향이 있는 연결을 담지 못한다'], 0,
         '행렬은 연결이 적어도 N² 칸(10만² = 100억)을 차지합니다. 리스트는 O(N + E) 라 연결이 드문 실제 네트워크에 맞습니다. 대신 "이어졌나?" 질문은 행렬이 O(1) 이라 빠르고(리스트도 이웃을 집합으로 두면 O(1)), '
         '행렬로도 BFS 는 되며, 리스트는 한쪽 방향만 넣으면 방향 그래프가 됩니다.')

b.choice('지연이 다른 연결',
         '연결마다 지연(ms)이 다릅니다. bastion 에서 db 까지 **지연 합이 가장 작은** 경로를 찾으려고 BFS 로 홉 수가 가장 적은 경로를 골랐습니다. 무엇이 문제일까요?',
         '홉 2개짜리 길과 홉 3개짜리 길의 지연을 생각해 보세요.',
         ['홉이 적어도 지연 합은 더 클 수 있다', '문제없다, 홉이 적으면 지연도 늘 작다', 'BFS 는 지연이 있으면 끝나지 않는다', 'DFS 로 바꾸면 지연이 가장 작은 길이 나온다'], 0,
         '홉 2개가 각 50ms 면 100ms, 홉 3개가 각 5ms 면 15ms 입니다. 가중치가 있으면 지금까지 합이 가장 작은 곳부터 꺼내는 다익스트라(힙 사용)를 씁니다. BFS 는 가중치가 모두 같을 때만 최소를 보장합니다. '
         'DFS 는 최소를 보장하지 않습니다. 지연이 음수인 연결은 없다는 것이 다익스트라의 전제입니다.')

b.fill('이웃 목록 만들기',
       '`a b` 꼴 연결 줄로 인접 리스트를 만듭니다. 처음 보는 호스트도 바로 `append` 할 수 있게 빈칸을 고르세요.',
       '없는 키를 꺼내면 빈 리스트를 만들어 주는 사전입니다.',
       'from collections import defaultdict\ngraph = defaultdict({0})\nfor a, b in links:\n    graph[a].append(b)\n    graph[b].append(a)',
       ['list', 'set()', 'dict', '[]'], [0],
       '`defaultdict(list)` 는 없는 키를 처음 꺼낼 때 `list()` 를 불러 빈 리스트를 넣어 줍니다. 인자는 **부를 수 있는 것**(함수·클래스)이어야 해서 `[]` 나 `set()` 처럼 이미 만든 값을 주면 TypeError 입니다. '
       '`dict` 는 빈 사전이 생겨 `append` 가 없습니다. 연결이 양방향이면 양쪽에 다 넣습니다.')

b.fill('지연이 가장 작은 곳부터',
       '다익스트라에서 지금까지 지연 합이 가장 작은 호스트를 꺼냅니다. 빈칸을 고르세요.',
       '힙에서 가장 작은 원소를 꺼내는 함수입니다.',
       'import heapq\nd, host = heapq.{0}(pq)',
       ['heappop', 'heappush', 'nsmallest', 'heapify'], [0],
       '`heappop` 은 힙에서 가장 작은 `(지연, 호스트)` 를 꺼냅니다(O(log N)). `heappush` 는 넣기, `nsmallest` 는 꺼내지 않고 목록을 만들며, `heapify` 는 리스트를 힙으로 바꾸기만 합니다. '
       '같은 호스트가 더 큰 지연으로 다시 꺼내지면 이미 확정된 것이니 건너뜁니다.')

b.order('진입 차수로 시작 순서 만들기',
        '"먼저 → 나중" 의존 목록으로 서비스 시작 순서를 만드는 칸 알고리즘입니다. 순서대로 놓으세요.',
        '세고, 시작점을 모으고, 하나씩 빼며 이웃을 풀어 주고, 마지막에 다 뺐는지 봅니다.',
        ['큐에서 하나 꺼내 순서에 붙이고, 그것을 기다리던 서비스의 진입 차수를 1 줄여 0 이 되면 큐에 넣는다', '서비스마다 진입 차수(기다리는 의존 수)를 센다', '순서에 든 서비스가 전체보다 적으면 순환이 있다고 알린다', '진입 차수가 0 인 서비스를 모두 큐에 넣는다', '위 과정을 큐가 빌 때까지 되풀이한다'],
        [1, 3, 0, 4, 2],
        '진입 차수를 세고 → 0 인 것을 큐에 넣고 → 하나 꺼내 순서에 붙이며 기다리던 쪽을 풀어 주고 → 큐가 빌 때까지 되풀이한 뒤 → 다 못 뺐으면 순환입니다. 전체 O(N + E) 입니다. '
        '`tsort` 명령과 `graphlib.TopologicalSorter` 가 하는 일이 이것입니다.')

b.nt('죽은 서비스의 영향 범위',
     '`/root/algo/deps.txt` 의 줄 모양은 `order-api: auth-svc cache-svc` 이고, 콜론 앞 서비스가 뒤의 서비스들에 **기댄다**는 뜻입니다(기대는 것이 없으면 콜론 뒤가 비어 있음). 서로 기대는 순환도 있을 수 있습니다.\n\n'
     '`/root/algo/target.txt` 의 서비스가 죽었을 때 **직접이든 건너서든 영향을 받는 서비스 전부**(죽은 서비스 자신은 빼고)를 이름순으로 한 줄에 하나씩 `/tmp/impact.txt` 에 적으세요.',
     '"누가 X 에 기대나"를 알아야 하니 화살표를 거꾸로 한 사전(`의존 대상 → 기대는 서비스 목록`)을 만들고, X 에서 시작해 스택이나 큐로 따라가세요. 방문 집합이 없으면 순환에서 멈추지 않습니다. '
     '`grep -w X` 한 번으로는 직접 기대는 서비스만 나옵니다.',
     "python3 - <<'EOF' > /tmp/impact.txt\nfrom collections import defaultdict\nrev = defaultdict(list)\nfor line in open('/root/algo/deps.txt'):\n    svc, _, rest = line.partition(':')\n    for d in rest.split():\n        rev[d].append(svc.strip())\n"
     "x = open('/root/algo/target.txt').read().strip()\nseen, stack = {x}, [x]\nwhile stack:\n    for m in rev[stack.pop()]:\n        if m not in seen:\n            seen.add(m)\n            stack.append(m)\nseen.discard(x)\nprint('\\n'.join(sorted(seen)))\nEOF\ncat /tmp/impact.txt\n\n"
     "# 의존 목록은 '내가 기대는 것' 방향이라, 영향 범위는 화살표를 뒤집어 따라간다\n"
     "# 스택이면 DFS, 큐면 BFS 이고 '전부 찾기'에는 어느 쪽이든 같다. 방문 집합이 순환을 막는다",
     IMPACT_SETUP,
     [chk('영향을 받는 서비스 목록이 맞다', same('/tmp/impact.txt', '/var/tmp/.lab_impact'))])

b.nt('bastion 에서 최소 몇 홉',
     '`/root/algo/links.txt` 는 호스트 사이 연결 목록입니다. 줄 모양은 `host-012 host-047` 이고 **양방향**입니다. 대상 호스트 이름은 `/root/algo/hops_target.txt` 에 있습니다.\n\n'
     '`bastion` 에서 대상까지 **가장 적게 건너는 연결 수**를 `/tmp/hops.txt` 에 적으세요(숫자만).',
     '양쪽 방향으로 인접 리스트를 만들고, `bastion` 을 거리 0 으로 큐에 넣어 BFS 하세요. 처음 방문할 때 `거리[이웃] = 거리[지금] + 1` 로 정하고, 이미 거리가 있는 곳은 다시 넣지 않습니다. '
     '스택(DFS)으로 처음 찾은 길이는 최소가 아닐 수 있습니다.',
     "python3 - <<'EOF' > /tmp/hops.txt\nfrom collections import defaultdict, deque\ng = defaultdict(list)\nfor line in open('/root/algo/links.txt'):\n    a, b = line.split()\n    g[a].append(b)\n    g[b].append(a)\n"
     "t = open('/root/algo/hops_target.txt').read().strip()\ndist = {'bastion': 0}\nq = deque(['bastion'])\nwhile q:\n    u = q.popleft()\n    for v in g[u]:\n        if v not in dist:\n            dist[v] = dist[u] + 1\n            q.append(v)\nprint(dist[t])\nEOF\ncat /tmp/hops.txt\n\n"
     "# 큐에서 꺼내는 순서가 거리 순서라, 처음 정한 거리가 최소다. 전체 O(호스트 + 연결)\n"
     "# 대상에 닿은 순간 멈춰도 된다. traceroute 가 보여 주는 실제 경로는 라우팅 정책이 정하므로 이 최소와 다를 수 있다",
     HOPS_SETUP,
     [chk('최소 홉 수가 맞다', same('/tmp/hops.txt', '/var/tmp/.lab_hops'))])

if __name__ == '__main__':
    preview(b)
