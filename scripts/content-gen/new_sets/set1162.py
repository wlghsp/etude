import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1162: 알고리즘 단원 136(그래프) 첫 세트. 객관식 5 + 빈칸 2 + 순서 1 + 실습 2.
# 근거: 2026-12-09 Jiho "진행"(남은 6단원). 명세 docs/specs/spec_algorithm_category.md.
# 샌드박스 linux(python3 3.10). 실습 두 개:
#   1) 서비스 의존 목록에서 어떤 서비스가 죽으면 영향을 받는 서비스 전부(거꾸로 따라가기, BFS/DFS)를 찾는다.
#   2) 호스트 연결 목록에서 bastion 부터 대상 호스트까지 최소 몇 번 건너가야 하는지(BFS)를 구한다.
#   값은 setup 마다 무작위이고 기대값은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다, 1115 와 같음).
# 겹침: 734(리눅스)가 tsort 로 시작 순서를 만든다(셸 도구). 992(네트워크)가 라우팅 프로토콜 개념(링크 상태·거리 벡터)을 다룬다.
#   여기서는 tsort 명령은 묻지 않고 진입 차수로 순서를 만드는 원리(칸 알고리즘)와 방문 집합·BFS 를 다룬다. 같은 단원 1163 은 코드 실습이다.


b = SetBuilder(1162, '그래프: 의존 관계와 네트워크를 따라가기, 영향 범위와 최소 홉',
               '서비스 의존, 호스트 연결처럼 "무엇이 무엇과 이어져 있나"를 그래프로 보고 따라가는 법을 익힙니다. 인접 리스트, 방문 집합, 너비 우선 탐색(BFS)으로 최소 단계 구하기, '
               '진입 차수로 시작 순서 정하기와 순환 찾기, 가중치가 있을 때의 차이를 다루고, 실습에서 어떤 서비스가 죽을 때 영향을 받는 서비스 전부와 bastion 에서 가장 먼 호스트를 구합니다.',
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

fn(b, 'impact', '죽은 서비스의 영향 범위', 'deps, target',
    r'''
서비스가 **기대는** 서비스들이 `deps` 에 있습니다. 예를 들어 `"order": ["auth", "db"]` 는 order 가 auth 와 db 에 기댄다는 뜻입니다. 서로 기대는 순환도 있을 수 있습니다.

`target` 이 죽었을 때 직접이든 건너서든 **영향을 받는 서비스**를 이름순으로 반환하세요. `target` 자신은 뺍니다.
''', r'''
1 ≤ 서비스 수 ≤ 20,000, 기대는 관계 ≤ 60,000
모든 서비스가 `deps` 의 키로 있음
''',
    [({'db': [], 'auth': ['db'], 'order': ['auth'], 'web': ['order', 'cdn'], 'cdn': []}, 'auth'),
     ({'a': ['b'], 'b': ['a'], 'c': []}, 'a')],
    ['- auth 에 기대는 것: order\n- order 에 기대는 것: web\n\ndb 는 auth 가 기대는 쪽이라 괜찮습니다. 답은 order, web 입니다.',
     'b 가 a 에 기댑니다. a 도 b 에 기대지만 자신은 뺍니다. 답은 b 하나입니다.'],
    '`deps` 는 "내가 기대는 것" 방향이니, 먼저 "나에게 기대는 것" 으로 뒤집은 딕셔너리를 만드세요. `target` 에서 시작해 스택이나 큐로 따라가고, 이미 본 서비스는 다시 넣지 않아야 순환에서 멈춥니다.',
    r'''
def solution(deps, target):
    users = {name: [] for name in deps}        # 거꾸로: 나에게 기대는 서비스
    for name, needs in deps.items():
        for x in needs:
            users[x].append(name)
    seen, stack = {target}, [target]
    while stack:
        for name in users[stack.pop()]:
            if name not in seen:               # 방문 표시가 순환을 막는다
                seen.add(name)
                stack.append(name)
    return sorted(seen - {target})
''', r'''
서비스와 관계를 한 번씩만 본다: O(V + E)
스택(DFS)이든 큐(BFS)든 "전부 찾기" 의 답은 같다
''',
    gen=r'''
def make(r, n, m):
    d = {f's{i}': [] for i in r.sample(range(n), n)}
    k = list(d)
    for _ in range(m):
        a, b = r.choice(k), r.choice(k)
        if a != b and b not in d[a]: d[a].append(b)
    return json.dumps([d, r.choice(k)])
def cases():
    r = random.Random(1)
    return ['[{"a": []}, "a"]'] + [make(r, n, int(n * r.choice([.7, 1, 1.5]))) for n in [r.randint(2, 40) for _ in range(12)]]
def big(): return make(random.Random(2), 20000, 40000)
''',
    read='json.loads(s)', show='json.dumps(r)',
    brute=r'''
import json
def solve(x):
    d, t = json.loads(x); hit = {t}; more = True
    while more:
        new = {n for n, v in d.items() if n not in hit and any(y in hit for y in v)}
        hit |= new; more = bool(new)
    hit.discard(t)
    return json.dumps(sorted(hit))
''')

fn(b, 'far_hosts', 'bastion 에서 가장 먼 호스트', 'links',
    r'''
호스트 사이의 연결이 `links` 에 `[a, b]` 로 있고 **양쪽으로** 갈 수 있습니다. 관리자는 늘 `"bastion"` 에서 출발합니다.

호스트마다 bastion 에서 가장 적게 건너가는 연결 수를 잴 때, 그 수가 **가장 큰 호스트들**을 이름순으로 반환하세요. bastion 에서 갈 수 없는 호스트는 뺍니다.
''', r'''
1 ≤ `links` 의 길이 ≤ 100,000
bastion 에 이어진 연결이 하나 이상 있음
''',
    [([['bastion', 'a'], ['a', 'b'], ['bastion', 'c'], ['b', 'd'], ['c', 'd'], ['c', 'e']],),
     ([['a', 'bastion'], ['x', 'y']],)],
    ['- 1번 건너기: a, c\n- 2번 건너기: b, d, e (d 는 c 를 거쳐 2번)\n\n가장 먼 것은 b, d, e 입니다.',
     'x 와 y 에는 갈 수 없으니 남는 것은 a 뿐입니다.'],
    'bastion 에서 한 번 건너 닿는 호스트들, 거기서 한 번 더 건너 **처음** 닿는 호스트들… 이렇게 겹겹이 넓혀 가면(너비 우선 탐색) 마지막 겹이 가장 먼 호스트입니다. 이미 본 호스트를 다시 넣지 않도록 집합에 적어 두세요.',
    r'''
from collections import defaultdict

def solution(links):
    near = defaultdict(list)
    for a, b in links:
        near[a].append(b)
        near[b].append(a)
    seen, now = {'bastion'}, ['bastion']
    while True:
        after = []                             # 한 번 더 건너서 처음 닿는 호스트
        for x in now:
            for y in near[x]:
                if y not in seen:
                    seen.add(y)
                    after.append(y)
        if not after:
            return sorted(now)
        now = after
''', r'''
호스트와 연결을 한 번씩 본다: O(V + E)
스택(DFS)으로 처음 찾은 길이는 가장 짧다는 보장이 없다
''',
    gen=r'''
def make(r, n, m):
    h = ['bastion'] + [f'h{i}' for i in range(n)]
    e = [r.sample([h[r.randint(max(0, i - 6), i - 1)], h[i]], 2) for i in range(1, n) if r.random() < .97 or i == 1] + [r.sample(h, 2) for _ in range(m)]
    r.shuffle(e)
    return json.dumps(e)
def cases():
    r = random.Random(1)
    return ['[["bastion", "a"]]'] + [make(r, r.randint(2, 60), r.randint(0, 6)) for _ in range(12)]
def big(): return make(random.Random(3), 50000, 40000)
''',
    read='[json.loads(s)]', show='json.dumps(r)',
    brute=r'''
import json
def solve(x):
    E = json.loads(x); d = {'bastion': 0}; go = True
    while go:
        go = False
        for a, b in E + [[b, a] for a, b in E]:
            if a in d and d.get(b, 10**9) > d[a] + 1: d[b] = d[a] + 1; go = True
    m = max(d.values())
    return json.dumps(sorted(k for k, v in d.items() if v == m))
''')

if __name__ == '__main__':
    preview(b)
