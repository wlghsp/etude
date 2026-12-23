import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from algo_fn import fn
# 세트 1180: 알고리즘 단원 136(그래프) 심화. 객관식 2 + 빈칸 1 + 순서 1 + 코드 실습 3 (퀴즈 먼저, 실습 뒤).
# 근거: 2026-12-15 Jiho 작업량 늘리기(알고리즘 세트 추가). 명세 docs/specs/spec_algorithm_category.md, 편집기 문제 docs/specs/spec_code_editor_quests.md.
# 샌드박스 linux(python3 3.10). 학습자는 solution 함수만 쓰고, 채점은 algo_fn 이 숨은 테스트·큰 입력으로 돌린다.
# 겹침: 1162 는 영향 범위·최소 홉(터미널), 진입 차수 순서 카드. 1163 은 시작 순서(동률 이름순, 순환이면 CYCLE 한 줄)·최소 홉·다익스트라·묶음 수(유니온 파인드).
#   1168 은 빌드 총시간(가장 긴 경로)·격자 BFS·격자 영역·여러 출발점 BFS.
#   여기서는 순환이 "있나"가 아니라 순환 경로를 이름으로 내기(세 가지 색 DFS, 끝난 정점과 경로 위 정점 구분), 단계별 병렬 배포 묶음과 막힌 서비스 수,
#   트리의 하위 개수(재귀 없이 뒤에서부터 모으기)를 실습하고, 퀴즈는 0-1 BFS(비용 0/1 링크)와 연결이 늘 때 묶음 수 변화(1163 은 대표 붙이기 빈칸만)를 묻는다.
# 큰 입력 실측(2026-12-15, 작성 컨테이너 python 3.13, 한도 3초)은 각 Lab 주석. 운영 이미지(3.10·1 CPU)는 더 느릴 수 있어 바른 풀이를 0.5초 안쪽으로 맞췄다.

# 실측: 바른 풀이 큰 입력 약 0.4초, 시작점마다 방문 기록을 새로 두는 풀이는 timeout 40. 재귀 DFS 는 기본 한도에서 RecursionError(10만 단계 사슬),
#   setrecursionlimit 을 올리면 여기(3.13)서는 0.36초로 통과한다(3.10 은 C 스택을 써서 넘칠 수 있으나 미검증). 큰 입력이 주로 거르는 것은 '끝남' 표시 없이 다시 훑는 풀이다


b = SetBuilder(1180, '그래프 심화: 순환 경로 짚기, 단계별 병렬 배포, 하위 서비스 수, 0과 1 비용',
               '파이썬 solution 함수를 써서 그래프 문제를 한 단계 깊게 풉니다. 순환 의존이 "있다"에서 그치지 않고 순환에 든 서비스를 이름으로 짚기(세 가지 색 DFS), '
               '동시에 배포할 수 있는 단계별 묶음과 순환 때문에 막힌 서비스 수, 트리에서 서비스마다 전체 하위 수를 재귀 없이 구하고, '
               '비용이 0 과 1 뿐인 링크의 최소 비용(0-1 BFS)과 연결이 늘 때 묶음 수가 바뀌는 과정을 퀴즈로 다룹니다.',
               'linux', '알고리즘', 136, 147, '🕸️',
               [{"title": "Python 문서: collections.deque", "url": "https://docs.python.org/3/library/collections.html#collections.deque"},
                {"title": "Python 문서: graphlib", "url": "https://docs.python.org/3/library/graphlib.html"}], 1180)
b.use_case = '순환 의존을 어느 서비스들이 만드는지, 배포를 몇 단계로 나눠 동시에 돌릴 수 있는지, 서비스 아래 몇 개가 매달려 있는지를 수십만 개에서도 바로 짚을 수 있어요.'
b.advanced = True

b.choice('비용이 0 과 1 뿐인 링크',
         '같은 데이터센터 안 링크는 비용 0, 데이터센터를 넘는 링크는 비용 1 입니다. 호스트 50만 대, 링크 200만 개에서 bastion 부터 모든 호스트까지 **최소 비용**을 구하려 합니다. 알맞은 방법은 무엇일까요?',
         '비용 0 으로 닿은 호스트는 지금 호스트와 같은 비용입니다. 큐의 어느 쪽에 있어야 할까요?',
         ['덱을 쓰되 비용 0 이웃은 앞, 1 이웃은 뒤에 넣는다', '보통 BFS 로 홉 수를 구해 그 값을 비용으로 쓴다', '비용 0 링크를 지우고 남은 링크로 BFS 한다', '모든 호스트 쌍의 최소 비용 표를 채우는 플로이드-워셜을 쓴다'], 0,
         '0-1 BFS 는 비용 0 으로 닿은 이웃을 덱 **앞**에 넣어 같은 비용끼리 먼저 처리하고, 비용 1 이웃은 뒤에 넣습니다. 덱이 늘 "비용 d 들 다음 d+1 들" 모양을 유지해 다익스트라처럼 맞으면서 힙 없이 O(V + E) 입니다. '
         '홉 수는 비용 0 링크도 1 로 세어 틀리고, 비용 0 링크를 지우면 공짜로 갈 수 있는 길이 끊겨 도달하지 못하는 호스트가 생깁니다(지우지 않고 한 점으로 합치는 것은 맞습니다). '
         '플로이드-워셜은 O(V³) 이라 50만 대에서는 불가능합니다. 힙을 쓰는 다익스트라도 맞지만 O(E log V) 입니다.')

b.choice('한 번 본 서비스를 다시 만나면',
         '방향이 있는 의존 그래프에서 순환을 찾으려고, 방문 집합 하나만 두고 DFS 중 **이미 방문한 서비스를 다시 만나면 순환**이라고 판단했습니다. '
         '의존이 `api → auth`, `api → cache`, `auth → db`, `cache → db` 뿐일 때 어떻게 될까요?',
         'auth 쪽을 다 보고 돌아와 cache 에서 db 를 다시 만날 때, db 는 지금 따라가는 경로 위에 있나요?',
         ['순환이 없는데 있다고 알린다', '순환이 없다고 맞게 답한다', 'db 를 두 번 세지만 판단은 맞다', '같은 곳을 끝없이 돈다'], 0,
         'auth → db 를 끝내고 돌아온 뒤 cache → db 에서 db 를 다시 만납니다. db 는 이미 **끝난** 서비스일 뿐 지금 경로 위에 있지 않으니 순환이 아닌데, 방문 집합 하나로는 둘을 구분하지 못해 순환이라고 잘못 알립니다. '
         '방향 그래프에서는 "방문 전 / 지금 경로 위(회색) / 끝남(검정)" 세 상태를 두고 **회색**을 다시 만날 때만 순환으로 봅니다. '
         '방향이 없는 그래프는 바로 앞 정점(부모)만 빼면 방문 집합 하나로 됩니다. 방문 집합이 있으니 끝없이 돌지는 않습니다.')

b.fill('비용 0 이웃은 어디에',
       '비용이 0 또는 1 인 링크로 0-1 BFS 를 합니다. `g[u]` 는 `(이웃, 비용)` 목록입니다. 비용 0 으로 더 싸게 닿은 이웃을 넣는 빈칸을 고르세요.',
       '같은 비용의 호스트가 다음 비용의 호스트보다 먼저 꺼내져야 합니다.',
       'dq = deque([src])\ndist = {src: 0}\nwhile dq:\n    u = dq.popleft()\n    for v, w in g[u]:\n        if dist[u] + w < dist.get(v, INF):\n            dist[v] = dist[u] + w\n'
       '            if w == 0: dq.{0}(v)\n            else: dq.append(v)',
       ['appendleft', 'append', 'popleft', 'extend'], [0],
       '`appendleft` 로 앞에 넣어야 비용이 같은 이웃이 바로 다음에 꺼내집니다. `append` 로 뒤에 넣으면 비용 d+1 인 호스트들 뒤에 줄을 서서, 그 사이 다른 호스트가 덜 정확한 비용으로 먼저 처리됩니다 '
       '(값은 나중에 다시 줄어 고쳐지지만 같은 호스트를 여러 번 처리해 느려질 수 있습니다). `popleft` 는 꺼내기, `extend` 는 목록을 받는 함수입니다. 꺼낸 순간이 아니라 더 싸게 닿을 때마다 넣으므로 같은 호스트가 덱에 두 번 들어갈 수 있습니다.')

b.order('연결이 늘 때 묶음 수 기록하기',
        '호스트 N 대에 연결이 하나씩 추가됩니다. 연결이 들어올 때마다 **서로 닿는 호스트 무리(묶음)가 몇 개 남았는지** 기록하려고 유니온 파인드를 씁니다. 순서대로 놓으세요.',
        '처음 묶음 수는 몇 개인지, 언제 묶음 수가 줄어드는지 생각해 보세요.',
        ['두 대표가 다르면 한쪽 대표를 다른 쪽 대표 아래에 붙이고 묶음 수를 1 줄인다(같으면 그대로 둔다)',
         '호스트마다 자기 자신을 대표로 두고, 묶음 수를 N 으로 둔다',
         '지금 묶음 수를 기록하고 다음 연결로 넘어간다',
         '연결 `a b` 가 들어오면 두 호스트의 대표를 각각 찾는다'],
        [1, 3, 0, 2],
        '처음에는 모두 따로라 묶음 N 개 → 연결마다 두 대표를 찾고 → 다르면 합치며 1 줄이고 → 기록합니다. 대표가 같으면 이미 이어진 두 호스트라 묶음 수가 그대로입니다(그 연결은 예비 경로). '
        '예: 4 대에 `a b`, `c d`, `a c`, `b d` 가 차례로 오면 3, 2, 1, 1 입니다. 연결마다 BFS 로 묶음을 다시 세면 연결 수 × (N + E) 라 느립니다. '
        '반대로 연결이 **끊기는** 경우는 유니온 파인드로 되돌리기 어려워, 끊김을 거꾸로(마지막 상태에서 붙여 가며) 처리하는 방법을 씁니다.')


fn(b, 'cycle_path', '순환 의존에 든 서비스 짚기', 'services, needs',
    r'''
서비스 이름 목록 `services` 와 의존 목록 `needs` 가 있습니다. `needs` 의 `[a, b]` 는 a 가 b 에 기댄다는 뜻입니다. 같은 것이 두 번 나오거나 `[a, a]` 처럼 자기 자신에 기대기도 합니다.

서비스를 **이름순**으로 보며, 아직 안 본 서비스에서 출발해 기대는 쪽으로 깊이 따라갑니다. 기대는 서비스가 여럿이면 그것도 이름순입니다. 따라가다 **지금 지나온 길 위의 서비스**를 다시 만나면 순환입니다.

처음 찾은 순환을 `[x, y, z, x]` 처럼 다시 만난 서비스에서 시작해 그 서비스로 끝나게 반환하세요. 순환이 없으면 빈 리스트입니다.
''', r'''
1 ≤ `services` 의 길이 ≤ 110,000
0 ≤ `needs` 의 길이 ≤ 110,000
길이가 10만인 사슬도 있습니다
''',
    [(['api', 'auth', 'cache', 'config', 'db', 'vault'], [['api', 'auth'], ['auth', 'db'], ['cache', 'config'], ['config', 'vault'], ['vault', 'cache'], ['db', 'config']]),
     (['a', 'b', 'c'], [['a', 'b'], ['a', 'c'], ['b', 'c']])],
    ['이름순으로 api 부터 따라갑니다.\n\napi → auth → db → config → vault → cache 까지 간 뒤, cache 가 기대는 config 를 길 위에서 다시 만났습니다. config 부터 잘라 `config, vault, cache, config` 입니다.',
     'c 에 두 갈래로 닿지만 돌아오는 길은 없습니다. 순환이 아니라 빈 리스트입니다.'],
    '서비스마다 "안 봄 / 지금 길 위 / 다 봄" 세 상태를 두세요. 이미 **다 본** 서비스를 다시 만나는 것은 순환이 아닙니다. 지나온 길은 리스트로 들고 다니고, 재귀 대신 스택으로 따라가세요. 10만 단계로 이어진 사슬에서는 재귀가 한도를 넘습니다.',
    r'''
def solution(services, needs):
    graph = {s: set() for s in services}
    for a, b in needs:
        graph[a].add(b)
    state = {}                          # 1: 지금 지나온 길 위, 2: 다 본 서비스
    for s in sorted(services):
        if s in state:
            continue
        state[s] = 1
        path, todo = [s], [iter(sorted(graph[s]))]
        while path:
            v = next(todo[-1], None)    # 지금 서비스가 기대는 다음 서비스
            if v is None:
                state[path.pop()] = 2
                todo.pop()
            elif v not in state:
                state[v] = 1
                path.append(v)
                todo.append(iter(sorted(graph[v])))
            elif state[v] == 1:
                return path[path.index(v):] + [v]
    return []
''', r'''
세 가지 색 DFS: 경로 위(회색)를 다시 만나면 순환, 끝난 곳(검정)을 만나면 그냥 지나간다. 서비스마다 한 번씩만 들어가 O(N + E)
경로 리스트가 곧 재귀의 호출 스택이라, 순환을 만나면 그 자리에서 순환에 든 서비스를 바로 잘라 낼 수 있다
''',
    gen=r'''
def gen(r, n, m, cyc):
    names = [f'{r.choice(["api", "svc", "job", "db", "mq"])}{i:03d}' for i in range(n)]
    order = names[:]; r.shuffle(order)
    e = set()
    for _ in range(m):
        a, b = r.sample(range(n), 2)
        if a > b: a, b = b, a
        e.add((order[a], order[b]))
    if cyc:
        i, j, k = sorted(r.sample(range(n), 3))
        e.update({(order[i], order[j]), (order[j], order[k]), (order[k], order[i])})
    ls = [f'{a} {b}' for a, b in e] + [x for x in names if r.random() < 0.1]
    r.shuffle(ls)
    return '\n'.join(ls) + '\n'
def cases():
    r = random.Random(11801)
    cs = ['', 'api\n', 'api api\n', 'a b\nb a\n', 'a b\na c\nb d\nc d\n', 'x y\ny z\nz y\nw x\n',
          'b c\nc b\na b\na c\n', 'a b\nb c\nc a\nd e\ne d\n', 'm n\nn o\no m\nm o\n']
    cs += [gen(r, 12, 15, False), gen(r, 12, 15, True), gen(r, 300, 600, True), gen(r, 300, 600, False)]
    return cs
def big():
    # 이름이 앞서는 시작점 2천 개가 모두 10만 단계 사슬의 머리로 이어지고, 순환은 이름이 가장 뒤인 곳에만 있다
    r = random.Random(11802)
    ls = [f'a{i:05d} m{0:06d}' for i in range(2000)]
    ls += [f'm{i:06d} m{i + 1:06d}' for i in range(99999)]
    k = 37
    ls += [f'z{i:03d} z{(i + 1) % k:03d}' for i in range(k)]
    ls += [f'y{i:04d} z{r.randrange(k):03d}' for i in range(500)]
    r.shuffle(ls)
    return '\n'.join(ls) + '\n'
''',
    read='(sorted(set(t)), [x.split() for x in L if len(x.split()) == 2])', show='" -> ".join(r) or "OK"',
    brute=r'''
def solve(inp):
    g = {}
    for x in inp.split('\n'):
        p = x.split()
        if not p: continue
        g.setdefault(p[0], set())
        if len(p) == 2:
            g[p[0]].add(p[1]); g.setdefault(p[1], set())
    g = {k: sorted(v) for k, v in g.items()}
    color = {}
    for s in sorted(g):
        if s in color: continue
        color[s] = 1; path = [s]; it = [0]
        while path:
            u = path[-1]
            if it[-1] < len(g[u]):
                v = g[u][it[-1]]; it[-1] += 1
                c = color.get(v, 0)
                if c == 0:
                    color[v] = 1; path.append(v); it.append(0)
                elif c == 1:
                    return ' -> '.join(path[path.index(v):] + [v])
            else:
                color[u] = 2; path.pop(); it.pop()
    return 'OK'
''')

fn(b, 'deploy_waves', '동시에 배포할 수 있는 단계 나누기', 'services, needs',
    r'''
서비스 이름 목록 `services` 와 의존 목록 `needs` 가 있습니다. `needs` 의 `[a, b]` 는 **a 를 b 가 배포된 뒤에 배포**해야 한다는 뜻이고, 같은 것이 두 번 나오기도 합니다.

배포를 여러 단계로 나눕니다. 1단계는 기다릴 것이 없는 서비스 모두, 다음 단계는 기다리던 서비스가 **모두 앞 단계에서 끝난** 서비스 모두입니다. 단계마다 이름순으로 정렬한 리스트를 만들어 차례로 반환하세요. 서로 물려 있어 끝내 배포할 수 없는 서비스는 담지 않습니다.
''', r'''
1 ≤ `services` 의 길이 ≤ 60,000
0 ≤ `needs` 의 길이 ≤ 100,000
''',
    [(['api', 'cache', 'cdn', 'db', 'web', 'worker'], [['web', 'api'], ['web', 'cdn'], ['api', 'db'], ['api', 'cache'], ['worker', 'db']]),
     (['a', 'b', 'c'], [['a', 'b'], ['b', 'a']])],
    ['- 1단계: 기다릴 것이 없는 cache, cdn, db\n- 2단계: db 와 cache 가 끝난 api, db 가 끝난 worker\n- 3단계: api 와 cdn 이 끝난 web',
     'a 와 b 는 서로를 기다려 배포할 수 없습니다. c 하나만 1단계입니다.'],
    '서비스마다 "아직 안 끝난 기다리는 대상 수"를 세고, 0 인 것을 이번 단계로 모으세요. 이번 단계의 서비스마다 그것을 기다리던 서비스의 수를 1 줄이고 0 이 된 것을 **다음 단계 목록**에 담습니다. 같은 줄이 두 번이면 한 번만 세야 합니다. 단계마다 남은 서비스 전부의 의존을 다시 확인하면 큰 입력(2만 단계, 서비스 약 5만 6천 개)에서 단계 수만큼 전체를 다시 훑습니다.',
    r'''
from collections import defaultdict

def solution(services, needs):
    waiting = {s: 0 for s in services}  # 아직 기다리는 서비스 수
    after = defaultdict(list)
    for a, b in {tuple(x) for x in needs}:
        waiting[a] += 1
        after[b].append(a)
    wave = sorted(s for s in services if waiting[s] == 0)
    answer = []
    while wave:
        answer.append(wave)
        ready = []
        for s in wave:
            for a in after[s]:
                waiting[a] -= 1
                if waiting[a] == 0:
                    ready.append(a)
        wave = sorted(ready)
    return answer
''', r'''
칸 알고리즘을 한 개씩이 아니라 '지금 0 인 것 전부'를 한 묶음으로 꺼내면 단계(레벨)가 된다. 단계 수 = 의존 사슬의 가장 긴 길이
순환에 든 서비스와 그것을 (건너서라도) 기다리는 서비스는 끝까지 0 이 되지 않아 답에 들어가지 않는다
''',
    gen=r'''
import random, collections
def gen(r, n, m, cyc):
    names = [f's{i:04d}' for i in range(n)]
    order = names[:]; r.shuffle(order)
    ls = []
    for _ in range(m):
        a, b = r.sample(range(n), 2)
        if a < b: a, b = b, a
        ls.append(f'{order[a]} {order[b]}')
    if cyc:
        i, j, k = sorted(r.sample(range(n), 3))
        ls += [f'{order[i]} {order[j]}', f'{order[j]} {order[k]}', f'{order[k]} {order[i]}']
    ls += [x for x in names if r.random() < 0.3]
    r.shuffle(ls)
    return '\n'.join(ls) + '\n'
def cases():
    r = random.Random(11803)
    cs = ['', 'web\n', 'web api\n', 'web api\nweb api\n', 'a a\nb\n', 'a b\nb a\nc\n', 'c a\nc b\nb a\nd c\n',
          'x y\ny x\nz x\nw\nv w\n', 'web api\napi web\napi db\n']
    cs += [gen(r, 15, 20, False), gen(r, 15, 20, True), gen(r, 500, 1200, False), gen(r, 500, 1200, True)]
    return cs
def big():
    # 2만 단계 사슬(단계 수가 많다) + 사슬 여기저기에 기대는 서비스 3만 5천 개 + 막힌 순환 묶음
    r = random.Random(11804)
    L = 20000
    ls = [f'c{i + 1:05d} c{i:05d}' for i in range(L - 1)]
    for i in range(35000):
        for _ in range(r.randint(1, 3)):
            ls.append(f'w{i:06d} c{r.randrange(L):05d}')
    ls += [f'x{i:03d} x{(i + 1) % 50:03d}' for i in range(50)]
    ls += [f'v{i:04d} x{r.randrange(50):03d}' for i in range(700)]
    r.shuffle(ls)
    return '\n'.join(ls) + '\n'
''',
    read='(sorted(set(t)), [x.split() for x in L if len(x.split()) == 2])', show='"\\n".join(f"{i}: " + " ".join(x) for i, x in enumerate(r, 1))',
    brute=r'''
import random, collections
def solve(inp):
    deps = collections.defaultdict(set); rdep = collections.defaultdict(list); names = set()
    for x in inp.split('\n'):
        p = x.split()
        if not p: continue
        names.update(p)
        if len(p) == 2 and p[1] not in deps[p[0]]:
            deps[p[0]].add(p[1]); rdep[p[1]].append(p[0])
    left = {n: len(deps[n]) for n in names}
    cur = sorted(n for n in names if left[n] == 0)
    out, k, done = [], 0, 0
    while cur:
        k += 1; out.append(f'{k}: ' + ' '.join(cur)); done += len(cur)
        nxt = []
        for u in cur:
            for v in rdep[u]:
                left[v] -= 1
                if left[v] == 0: nxt.append(v)
        cur = sorted(nxt)
    if done < len(names): out.append(f'BLOCKED {len(names) - done}')
    return '\n'.join(out)
_s = solve
def solve(x): return '\n'.join(y for y in _s(x).split('\n') if not y.startswith('BLOCKED'))
''')

fn(b, 'subtree_count', '서비스마다 아래에 매달린 수', 'names, links',
    r'''
조직도처럼 이어진 서비스가 있습니다. `names` 는 이름 목록이고, `links` 의 `[아래, 위]` 는 아래 서비스가 위 서비스에 속한다는 뜻입니다. 바로 위는 많아야 하나이고 순환은 없습니다.

`names` 의 서비스마다 **직접이든 건너서든 아래에 있는 서비스 수**를 구해 차례로 반환하세요.
''', r'''
1 ≤ `names` 의 길이 ≤ 75,000
60,000 단계로 이어지기도 합니다
''',
    [(['platform', 'backend', 'api', 'worker', 'data', 'db', 'web'], [['backend', 'platform'], ['data', 'platform'], ['api', 'backend'], ['worker', 'backend'], ['db', 'data']]),
     (['a', 'b', 'c'], [['b', 'a'], ['c', 'b']])],
    ['- platform: backend, data, api, worker, db → 5\n- backend: api, worker → 2\n- data: db → 1\n- api, worker, db, web: 아래에 없음 → 0',
     'a 아래에는 b 와 c 로 2, b 아래에는 c 로 1, c 는 0 입니다.'],
    '맨 위 서비스들에서 스택으로 내려가며 **꺼낸 순서**를 적으세요. 그 순서를 **거꾸로** 보면 늘 아래가 위보다 먼저 나오므로 `개수[위] += 개수[아래] + 1` 로 한 번에 모입니다. 서비스마다 위로 올라가며 1 씩 더하면 6만 단계 사슬에서 단계 수의 제곱이고, 재귀는 깊이 한도를 넘습니다.',
    r'''
from collections import defaultdict

def solution(names, links):
    parent = dict(links)
    children = defaultdict(list)
    for child, up in links:
        children[up].append(child)
    order = []
    stack = [x for x in names if x not in parent]
    while stack:                        # 위에서 아래로 훑은 순서
        x = stack.pop()
        order.append(x)
        stack.extend(children[x])
    count = dict.fromkeys(names, 0)
    for x in reversed(order):           # 거꾸로 보면 늘 아래가 먼저 나온다
        if x in parent:
            count[parent[x]] += count[x] + 1
    return [count[x] for x in names]
''', r'''
스택 순서(전위)를 뒤집으면 자식이 부모보다 앞에 오는 순서가 된다. 재귀의 '돌아오면서 더하기'를 이 뒤집기로 대신한다
노드마다 한 번씩만 더해 O(N). 디렉터리 크기 합(du), 조직도 인원 수도 같은 방식이다
''',
    gen=r'''
import random, collections
def gen(r, n, deep):
    names = [f'{r.choice(["team", "svc", "grp"])}{i:04d}' for i in range(n)]
    r.shuffle(names)
    ls = []
    for i in range(1, n):
        if r.random() < 0.1: continue
        j = r.randrange(max(0, i - 3), i) if deep else r.randrange(i)
        ls.append(f'{names[i]} {names[j]}')
    ls += [x for x in names if r.random() < 0.2]
    r.shuffle(ls)
    return '\n'.join(ls) + '\n'
def cases():
    r = random.Random(11805)
    cs = ['', 'root\n', 'a root\n', 'a root\nb root\nc a\n', 'b a\nc b\nd c\na\n', 'x\ny\nz x\n']
    cs += [gen(r, 20, False), gen(r, 20, True), gen(r, 2000, False), gen(r, 2000, True)]
    return cs
def big():
    # 6만 단계로 이어진 사슬 + 사슬 아무 데나 매달린 잎 1만 5천 개
    r = random.Random(11806)
    L = 60000
    ls = [f'n{i + 1:06d} n{i:06d}' for i in range(L - 1)]
    ls += [f'leaf{i:05d} n{r.randrange(L):06d}' for i in range(15000)]
    r.shuffle(ls)
    return '\n'.join(ls) + '\n'
''',
    read='(sorted(set(t)), [x.split() for x in L if len(x.split()) == 2])', show='"\\n".join(f"{n} {c}" for n, c in zip(a[0], r))',
    brute=r'''
import random, collections
def solve(inp):
    parent, names = {}, set()
    for x in inp.split('\n'):
        p = x.split()
        if not p: continue
        names.update(p)
        if len(p) == 2: parent[p[0]] = p[1]
    kids = collections.defaultdict(list)
    for c, p in parent.items(): kids[p].append(c)
    order = []
    stack = [n for n in names if n not in parent]
    while stack:
        u = stack.pop(); order.append(u); stack.extend(kids[u])
    cnt = {n: 0 for n in names}
    for u in reversed(order):
        if u in parent: cnt[parent[u]] += cnt[u] + 1
    return '\n'.join(f'{n} {cnt[n]}' for n in sorted(names))
''')

if __name__ == '__main__':
    preview(b)
