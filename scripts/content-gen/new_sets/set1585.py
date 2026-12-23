import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import gsetup, task, pychk
from set1564 import KG_DOCS
# 세트 1585: AI 단원 167 네 번째 세트. 퀴즈 2 + 실습 3: 서로 물고 도는 의존 찾기, 하나뿐인 부품의 영향 순위, 규칙으로 팀 사이 관계 끌어내기.
# 겹침: 1564 실습 1 은 고리가 있어도 끝나는 탐색, 1565 실습 1 은 DB 하나의 영향 범위(뒤집은 간선 따라가기). 여기는 그 탐색 함수를 주고 그것으로 새 답을 만든다.

b = SetBuilder(1585, '지식 그래프 만들기 4: 순환 의존 찾기, 약한 고리 순위, 규칙으로 새 관계 만들기',
               '만들어 둔 그래프에서 적혀 있지 않은 답을 끌어냅니다. 서로 물고 도는 서비스 묶음을 찾고, 여분 없이 하나뿐인 부품을 멈췄을 때 영향이 큰 순으로 줄 세우고, 서비스 사이의 의존에서 팀 사이의 의존을 근거와 함께 만들어 냅니다. '
               '퀴즈로 이어 가도 되는 관계와 중심이 되는 노드를 짚습니다.',
               'linux-ai', 'AI', 167, 83, '🕸️', KG_DOCS, 1585)
b.use_case = '서비스 구성도를 그래프로 두고 "한꺼번에 배포해야 하는 묶음", "먼저 이중화할 부품", "회의에 불러야 할 팀" 을 눈대중이 아니라 계산으로 뽑을 수 있어요.'

b.choice('이어 가도 되는 관계',
         'A→B, B→C 가 있으면 A→C 도 참이라고 규칙으로 끌어내려 합니다. 그렇게 해도 되는 관계는?',
         '각 관계를 말로 바꿔 두 번 이어 보세요.',
         ['위치가 속한다(방→층→건물)', '친구이다(민수→지우→하나)', '바로 다음이다(1→2→3)', '부모이다(할머니→엄마→나)'], 0,
         '방이 층에 속하고 층이 건물에 속하면 방은 건물에 속합니다(이행 관계). 친구의 친구는 친구가 아닐 수 있고, 1 의 바로 다음은 3 이 아니며, 할머니는 나의 부모가 아닙니다. 관계마다 이어도 되는지를 온톨로지에 적어 두고, 되는 것에만 규칙을 씁니다.')
b.choice('연결이 많은 노드와 길목 노드',
         '이웃은 셋뿐인데, 두 큰 서비스 묶음 사이를 오가는 길이 거의 모두 이 노드를 지납니다. 이런 노드를 찾아 주는 값은?',
         '이웃의 수가 아니라, 지나가는 길의 수를 셉니다.',
         ['매개 중심성(betweenness)', '이웃 수(degree)', '노드 이름의 길이', '문서에 나온 횟수'], 0,
         '매개 중심성은 다른 노드들 사이의 최단 경로가 이 노드를 얼마나 많이 지나는지 봅니다. 이웃 수만 보면 이런 길목은 눈에 띄지 않지만 멈추면 두 묶음이 끊어집니다. 이웃 수는 "많은 서비스가 바로 쓰는 것" 을 찾을 때 알맞습니다.')

GRAPH_HEAD = r'''
edges = {}                                             # 서비스 -> 그 서비스가 바로 기대는 것들
users = {}                                             # 뒤집은 것: 부품 -> 그것에 바로 기대는 것들
owner = {}                                             # 서비스 -> 담당 팀
for line in open("/srv/lab/graph.tsv").read().splitlines():
    s, p, o = line.split("\t")
    if p == "depends_on":
        edges.setdefault(s, set()).add(o)
        users.setdefault(o, set()).add(s)
    elif p == "owned_by":
        owner[s] = o


def reach(graph, start):
    """start 에서 간선을 따라 갈 수 있는 모든 노드(set). 자기에게 되돌아오는 길이 있으면 start 도 들어간다."""
    seen, todo = set(), [start]
    while todo:
        for n in graph.get(todo.pop(), set()):
            if n not in seen:
                seen.add(n)
                todo.append(n)
    return seen
'''
# 무작위 그래프: 앞 번호가 뒤 번호에 기대는 고리 없는 그래프에, 필요하면 고리를 더한다
GEN = r'''
N = ['web', 'order', 'pay', 'stock', 'user', 'mail', 'search', 'coupon', 'review', 'ship']; r.shuffle(N); DB = ['order-db', 'user-db', 'log-db']
E = {(N[i], N[j]) for i in range(10) for j in range(i + 1, 10) if r.random() < 0.13} | {(N[i], r.choice(N[i + 1:])) for i in range(6)} | {(s, r.choice(DB)) for s in r.sample(N, 6)}
def rc(g, x):
    seen, todo = set(), [x]
    while todo:
        for n in g.get(todo.pop(), ()):
            if n not in seen: seen.add(n); todo.append(n)
    return seen
def save(E, own={}):
    R = [(a, 'depends_on', b_) for a, b_ in E] + [(s, 'owned_by', t) for s, t in own.items()]; r.shuffle(R); w('graph.tsv', ''.join('\t'.join(x) + '\n' for x in R))
'''
INTRO = '`/srv/lab/graph.tsv` 는 사내 구성을 담은 그래프입니다(`주어<TAB>관계<TAB>목적어`). `A depends_on B` 는 B 가 멈추면 A 도 멈춘다는 뜻입니다. 그래프는 문제를 열 때마다 새로 만들어집니다.\n\n'

SK1, SOL1 = task('cycles.py', GRAPH_HEAD + r'''

groups = set()
for s in edges:
    #[
    #? TODO: s 에서 갈 수 있고(reach) 거기서 다시 s 로 돌아올 수도 있는 노드를 모은다. 하나라도 있으면(고리 위에 있으면)
    #?       s 까지 넣어 이름 순으로 정렬한 튜플을 groups 에 넣는다
    #= pass
    members = {n for n in reach(edges, s) if s in reach(edges, n)}
    if members:
        groups.add(tuple(sorted(members | {s})))
    #]
for g in sorted(groups):
    print(" ".join(g))
if not groups:
    print("순환 없음")
''', 'python3 /srv/lab/cycles.py', '서로 갈 수 있는 노드의 묶음을 강한 연결 요소라고 한다. 이 묶음은 하나씩 따로 배포하거나 켤 수 없으니, 순환을 끊을 곳을 찾아야 한다')
S1 = gsetup(GEN + r'''
E |= {(N[1], N[0]), (N[0], N[1])} if r.random() < .5 else {(N[0], N[1]), (N[1], N[2]), (N[2], N[0])}
E |= {(N[7], N[8]), (N[8], N[9]), (N[9], N[7])}
save(E); g = {}
for a, b_ in E: g.setdefault(a, set()).add(b_)
ans('c', '\n'.join(sorted({' '.join(sorted(y for y in g if y in rc(g, x) and x in rc(g, y))) for x in g if x in rc(g, x)})))
''', files={'cycles.py': SK1})
b.nt('서로 물고 도는 서비스 묶음 찾기',
     INTRO + 'A 가 B 에, B 가 C 에, C 가 다시 A 에 기대면 셋은 어느 것도 먼저 켤 수 없습니다. `/srv/lab/cycles.py` 가 이런 묶음을 찾아 한 줄에 하나씩, 이름을 빈칸으로 띄워 찍게 `TODO` 를 채우세요.\n\n'
     '- 두 서비스가 같은 묶음이라는 것은 **서로에게 갈 수 있다**는 뜻입니다. `reach(edges, s)` 는 s 에서 갈 수 있는 모든 노드를 set 으로 돌려줍니다(이미 있음).\n- 묶음마다 이름 순으로 정렬한 튜플을 `groups` 에 넣습니다. set 이라 같은 묶음은 한 번만 남습니다.\n- 고리 위에 있지 않은 서비스는 넣지 않습니다. s 가 고리에 기대기만 하는 경우도 아닙니다.\n\n'
     '파이썬 도움말: `{n for n in 모음 if 조건}` 은 조건에 맞는 것만 set 으로, `tuple(sorted(모음))` 은 정렬한 튜플, `if members:` 는 비어 있지 않으면.',
     '조건은 "n 이 reach(edges, s) 안에 있고, s 가 reach(edges, n) 안에 있다" 입니다.',
     SOL1, S1,
     [chk('순환 묶음을 빠짐없이 찾는다', pychk('c1', 'assert out("cycles.py") == A("c")')),
      chk('순환이 없으면 없다고 한다', pychk('c2', r'''
f = L + "/graph.tsv"; o = open(f).read()
try: open(f, "w").write("a\tdepends_on\tb\nb\tdepends_on\tc\na\tdepends_on\tc\n"); x = out("cycles.py"); open(f, "w").write("a\tdepends_on\tb\nb\tdepends_on\tc\nc\tdepends_on\tb\n"); y = out("cycles.py")
finally: open(f, "w").write(o)
assert x == "순환 없음" and y == "b c"'''))])

SK2, SOL2 = task('weak.py', GRAPH_HEAD + r'''

copies = dict(line.split("\t") for line in open("/srv/lab/copies.tsv").read().splitlines())    # 부품 -> 몇 벌 떠 있는지(글자)
#[
#? TODO: 한 벌뿐인 부품마다 (영향 받는 수, 이름) 을 모아, 많은 순(같으면 이름 순)으로 앞의 3개를 top 에 둔다.
#?       영향 받는 수는 users 를 따라 갈 수 있는 모든 노드의 수다(reach 를 쓴다)
#= top = []
single = [(len(reach(users, name)), name) for name, n in copies.items() if n == "1"]
top = sorted(single, key=lambda x: (-x[0], x[1]))[:3]
#]
for n, name in top:
    print(name, n)
''', 'python3 /srv/lab/weak.py', '멈추면 많은 것이 함께 멈추고 여분도 없는 부품을 단일 장애점이라고 한다. 바로 쓰는 수만 세면 여러 단계 아래의 DB 를 놓친다')
S2 = gsetup(GEN + r'''
save(E); u = {}
for a, b_ in E: u.setdefault(b_, set()).add(a)
I = {x: len(rc(u, x)) for x in N + DB}
top = sorted(I, key=lambda x: (-I[x], x)); C = {x: r.choice(['1', '1', '2']) for x in I}; C[top[0]] = '3'; C[top[1]] = C[top[3]] = C[top[4]] = '1'
P = list(C.items()); r.shuffle(P); w('copies.tsv', ''.join('\t'.join(x) + '\n' for x in P))
ans('t', '\n'.join(f'{x} {I[x]}' for x in [x for x in top if C[x] == '1'][:3]))
''', files={'weak.py': SK2})
b.nt('먼저 이중화할 부품 세 개 고르기',
     INTRO + '`/srv/lab/copies.tsv` 에는 부품마다 몇 벌이 떠 있는지 있습니다(`이름<TAB>수`). 한 벌뿐인 부품이 멈추면 그것에 바로 또는 여러 단계를 거쳐 기대는 서비스가 모두 멈춥니다.\n\n'
     '`/srv/lab/weak.py` 가 **한 벌뿐인 부품** 가운데 영향이 큰 3개를 `이름 수` 로 찍게 `TODO` 를 채우세요.\n- 영향 받는 수: 그 부품에 기대는 모든 노드의 수. 거꾸로 이은 간선 `users` 와 `reach(users, 이름)` 을 씁니다(이미 있음).\n- 많은 순으로, 같으면 이름 순으로 줄 세웁니다.\n\n'
     '파이썬 도움말: `for name, n in copies.items()` 는 이름과 수(글자 `"1"`)를 차례로, `len(set)` 은 개수, `sorted(목록, key=lambda x: (-x[0], x[1]))` 은 첫 값이 큰 순·둘째 값은 이름 순, `목록[:3]` 은 앞 3개.',
     '두 벌 이상인 것은 먼저 빼세요. 수는 글자이니 "1" 과 견줍니다.',
     SOL2, S2,
     [chk('한 벌뿐인 부품을 영향이 큰 순으로 3개 찍는다', pychk('c1', 'assert out("weak.py") == A("t")')),
      chk('같은 수면 이름 순이고 여러 단계를 센다', pychk('c2', r'''
f, h = L + "/graph.tsv", L + "/copies.tsv"; o, q = open(f).read(), open(h).read()
try: open(f, "w").write("".join(f"{a}\tdepends_on\t{b}\n" for a, b in ("ab", "bc", "cd", "ez", "gy", "hx", "ix"))); open(h, "w").write("z\t1\ny\t1\nd\t2\nc\t1\nx\t1\nb\t2\na\t1\n"); g = out("weak.py")
finally: open(f, "w").write(o); open(h, "w").write(q)
assert g == "c 2\nx 2\ny 1"'''))])

SK3, SOL3 = task('teams.py', GRAPH_HEAD + r'''

evidence = {}                                          # (팀, 기대는 팀) -> 근거가 된 "서비스->서비스" 목록
for s in edges:
    for o in edges[s]:
        #[
        #? TODO: 규칙: s 가 o 에 바로 기대고 두 서비스의 담당 팀이 다르면, s 의 팀은 o 의 팀에 기댄다.
        #?       evidence[(s 의 팀, o 의 팀)] 목록에 "s->o" 를 더한다. 담당 팀이 적혀 있지 않은 것은 건너뛴다
        #= pass
        a, z = owner.get(s), owner.get(o)
        if a and z and a != z:
            evidence.setdefault((a, z), []).append(f"{s}->{o}")
        #]
for (a, z), why in sorted(evidence.items()):
    print(f"{a} relies_on {z} ({len(why)}건: {', '.join(sorted(why))})")
''', 'python3 /srv/lab/teams.py', '규칙으로 만든 사실은 원래 사실이 바뀌면 함께 바뀌어야 한다. 근거를 같이 남겨 두면 왜 생겼는지 보이고 다시 계산하기도 쉽다')
S3 = gsetup(GEN + r'''
T = ['commerce', 'platform', 'growth']; own = {s: r.choice(T) for s in N}
s0, o0 = r.choice(sorted(e for e in E if e[1] in N)); own[s0], own[o0] = r.sample(T, 2)
miss = r.choice([x for x in N if x not in (s0, o0)]); del own[miss]
save(E, own); ev = {}
for a, b_ in E:
    if own.get(a) and own.get(b_) and own[a] != own[b_]: ev.setdefault((own[a], own[b_]), []).append(f'{a}->{b_}')
ans('t', '\n'.join(f"{a} relies_on {z} ({len(v)}건: {', '.join(sorted(v))})" for (a, z), v in sorted(ev.items())))
''', files={'teams.py': SK3})
b.nt('서비스 사이의 의존에서 팀 사이의 의존 끌어내기',
     INTRO + '`A owned_by T` 는 A 의 담당 팀이 T 라는 뜻입니다. "우리 팀은 어느 팀에 기대나" 는 그래프에 적혀 있지 않지만 규칙으로 끌어낼 수 있습니다.\n\n'
     '> 서비스 s 가 o 에 **바로** 기대고, 두 서비스의 담당 팀이 다르면, s 의 팀은 o 의 팀에 기댄다(`relies_on`).\n\n'
     '`/srv/lab/teams.py` 의 `TODO` 를 채워 `evidence[(s 의 팀, o 의 팀)]` 목록에 근거 `"s->o"` 를 모으세요. 담당 팀이 없는 것(DB, 아직 정해지지 않은 서비스)은 건너뜁니다. 찍는 부분은 이미 있습니다.\n\n'
     '예: `commerce relies_on platform (2건: order->user, pay->user)`\n\n파이썬 도움말: `owner.get(s)` 는 없으면 None(거짓으로 침), `사전.setdefault(키, []).append(값)` 은 없으면 빈 목록을 만들고 더하기, `f"{s}->{o}"` 는 글 만들기.',
     '두 팀을 먼저 꺼내고, 둘 다 있고 서로 다를 때만 더하세요.',
     SOL3, S3,
     [chk('팀 사이의 의존을 근거와 함께 찍는다', pychk('c1', 'assert out("teams.py") == A("t")')),
      chk('같은 팀 안의 의존과 담당 없는 것은 넣지 않는다', pychk('c2', r'''
f = L + "/graph.tsv"; o = open(f).read()
try: open(f, "w").write("".join("\t".join(x.split()) + "\n" for x in ("a depends_on b", "b depends_on c", "a depends_on d", "c depends_on a", "a owned_by X", "b owned_by X", "c owned_by Y"))); g = out("teams.py")
finally: open(f, "w").write(o)
assert g == "X relies_on Y (1건: b->c)\nY relies_on X (1건: c->a)"'''))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    3: '''# s 에서 갈 수 있고 거기서 s 로 돌아올 수도 있으면 같은 고리에 있다
```edit /srv/lab/cycles.py
 for s in edges:
-    # TODO: s 에서 갈 수 있고(reach) 거기서 다시 s 로 돌아올 수도 있는 노드를 모은다. 하나라도 있으면(고리 위에 있으면)
-    #       s 까지 넣어 이름 순으로 정렬한 튜플을 groups 에 넣는다
-    pass
+    members = {n for n in reach(edges, s) if s in reach(edges, n)}
+    if members:
+        groups.add(tuple(sorted(members | {s})))
 for g in sorted(groups):
```

python3 /srv/lab/cycles.py

# 서로 갈 수 있는 노드의 묶음을 강한 연결 요소라고 한다. 이 묶음은 하나씩 따로 배포하거나 켤 수 없으니, 순환을 끊을 곳을 찾아야 한다''',
    4: '''# 한 벌뿐인 부품마다 영향 받는 수를 세고, 수는 큰 순서(-x[0]), 이름은 앞선 순서로 정렬한다
```edit /srv/lab/weak.py
 copies = dict(line.split("\\t") for line in open("/srv/lab/copies.tsv").read().splitlines())    # 부품 -> 몇 벌 떠 있는지(글자)
-# TODO: 한 벌뿐인 부품마다 (영향 받는 수, 이름) 을 모아, 많은 순(같으면 이름 순)으로 앞의 3개를 top 에 둔다.
-#       영향 받는 수는 users 를 따라 갈 수 있는 모든 노드의 수다(reach 를 쓴다)
-top = []
+single = [(len(reach(users, name)), name) for name, n in copies.items() if n == "1"]
+top = sorted(single, key=lambda x: (-x[0], x[1]))[:3]
 for n, name in top:
```

python3 /srv/lab/weak.py

# 멈추면 많은 것이 함께 멈추고 여분도 없는 부품을 단일 장애점이라고 한다. 바로 쓰는 수만 세면 여러 단계 아래의 DB 를 놓친다''',
    5: '''# 두 서비스의 담당 팀을 찾아, 둘 다 있고 서로 다를 때만 근거를 더한다
```edit /srv/lab/teams.py
     for o in edges[s]:
-        # TODO: 규칙: s 가 o 에 바로 기대고 두 서비스의 담당 팀이 다르면, s 의 팀은 o 의 팀에 기댄다.
-        #       evidence[(s 의 팀, o 의 팀)] 목록에 "s->o" 를 더한다. 담당 팀이 적혀 있지 않은 것은 건너뛴다
-        pass
+        a, z = owner.get(s), owner.get(o)
+        if a and z and a != z:
+            evidence.setdefault((a, z), []).append(f"{s}->{o}")
 for (a, z), why in sorted(evidence.items()):
```

python3 /srv/lab/teams.py

# 규칙으로 만든 사실은 원래 사실이 바뀌면 함께 바뀌어야 한다. 근거를 같이 남겨 두면 왜 생겼는지 보이고 다시 계산하기도 쉽다''',
})

if __name__ == '__main__':
    preview(b)
