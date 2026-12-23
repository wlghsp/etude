import sys, os, json; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import L, LOG, SERVER, put, conf, setup, logq
import importlib.util
_spec = importlib.util.spec_from_file_location('set1564', os.path.join(os.path.dirname(__file__), 'set1564.py'))
_m = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_m)
MAKE_GRAPH, KG_DOCS = _m.MAKE_GRAPH, _m.KG_DOCS
# 세트 1565: AI 단원 167(지식 그래프 만들기) 실습 세트. 실습 3.
# 1564 의 무작위 서비스 그래프(graph.tsv, types.tsv)와 채점 기준 스크립트(/var/tmp/.lab_ref.py)를 그대로 쓴다.
# 실습: 거꾸로 따라가는 영향 분석, 가장 짧은 의존 경로(같은 길이 경로가 여럿이면 어느 것이든 맞음), 개체 종류로 트리플 검사.

b = SetBuilder(1565, '지식 그래프 만들기 2 (실습): 영향 분석, 가장 짧은 경로, 그래프 검사',
               '서비스 지식 그래프로 운영에서 실제로 묻는 질문에 답합니다. DB 가 멈추면 영향을 받는 서비스를 간선을 거꾸로 따라가 찾고, 두 서비스 사이의 가장 짧은 의존 경로를 설명하고, '
               '개체 종류에 맞지 않는 트리플과 주인 없는 서비스를 찾아 그래프를 검사합니다.',
               'linux-ai', 'AI', 167, 81, '🕸️', KG_DOCS, 1565)
b.use_case = '장애가 났을 때 영향 범위를 바로 뽑고, "왜 이 서비스까지 영향이 갔나" 를 경로로 설명하고, 자동으로 만든 그래프의 틀린 사실을 걸러낼 수 있어요.'

GRAPH_INTRO = ('`/srv/lab/graph.tsv` 는 사내 서비스 지식 그래프입니다(한 줄에 `주어<TAB>관계<TAB>목적어`, 관계 `depends_on` 서비스→서비스, `uses_db` 서비스→DB, `owned_by` 서비스→팀). '
               '`A depends_on B` 는 A 가 B 를 부른다(기댄다)는 뜻입니다. 그래프는 문제를 열 때마다 새로 만들어집니다.\n\n')

# ---- 실습 1: 영향 분석 (간선 거꾸로 따라가기)
IMPACT = '''import sys

db = sys.argv[1]
users = set()  # db 를 바로 쓰는 서비스
rev = {}       # 서비스 -> [그 서비스에 기대는(부르는) 서비스, ...]
for line in open('/srv/lab/graph.tsv'):
    s, p, o = line.rstrip('\\n').split('\\t')
    # TODO 1: uses_db 이고 목적어가 db 면 users 에 s 를 넣고,
    #         depends_on 이면 거꾸로 rev[o] 목록에 s 를 더한다

hit = set(users)
todo = list(users)
# TODO 2: todo 에서 하나씩 꺼내 rev 로 "그 서비스에 기대는 서비스" 를 찾아,
#         처음 보는 것만 hit 와 todo 에 넣는다

for name in sorted(hit):
    print(name)
'''
S1 = setup(conf([]), MAKE_GRAPH, files={f'{L}/impact.py': IMPACT})
IMP_OK = lambda x: f'[ "$(cd {L} && timeout 5 python3 impact.py {x})" = "$(python3 /var/tmp/.lab_ref.py impact {x})" ]'
b.nt('DB 가 멈추면 영향을 받는 서비스 찾기',
     GRAPH_INTRO +
     '`/srv/lab/impact.py DB이름` 이 그 DB 가 멈출 때 영향을 받는 모든 서비스를 이름 순으로 한 줄에 하나씩 찍게 두 `TODO` 를 채우세요. '
     '영향을 받는 서비스는 그 DB 를 바로 쓰는 서비스(`uses_db`)와, 그런 서비스에 바로 또는 여러 단계를 거쳐 기대는 서비스(`depends_on` 을 거꾸로 따라감)입니다. 고리가 있어도 끝나야 합니다.\n\n'
     '예: `python3 /srv/lab/impact.py order-db`.',
     '"누가 나에게 기대나" 는 depends_on 간선을 뒤집은 목록(rev)으로 찾습니다. rev.setdefault(o, []).append(s). 꺼낸 서비스 x 의 rev.get(x, []) 를 보고 hit 에 없는 것만 넣으세요.',
     r'''python3 - <<'EOF'
p = '/srv/lab/impact.py'
s = open(p).read()
s = s.replace("""    #         depends_on 이면 거꾸로 rev[o] 목록에 s 를 더한다
""", """    #         depends_on 이면 거꾸로 rev[o] 목록에 s 를 더한다
    if p == 'uses_db' and o == db:
        users.add(s)
    elif p == 'depends_on':
        rev.setdefault(o, []).append(s)
""")
s = s.replace("""#         처음 보는 것만 hit 와 todo 에 넣는다
""", """#         처음 보는 것만 hit 와 todo 에 넣는다
while todo:
    x = todo.pop()
    for n in rev.get(x, []):
        if n not in hit:
            hit.add(n)
            todo.append(n)
""")
open(p, 'w').write(s)
EOF
python3 /srv/lab/impact.py order-db

# 영향 범위는 의존 간선을 거꾸로 따라간다. 문단 검색으로는 여러 단계 떨어진 서비스를 빠뜨리기 쉽다''',
     S1,
     [chk('order-db 가 멈출 때 영향 범위가 맞다', IMP_OK('order-db')),
      chk('user-db 가 멈출 때 영향 범위가 맞다', IMP_OK('user-db'))])

# ---- 실습 2: 가장 짧은 의존 경로
PATH = '''import sys
from collections import deque

a, z = sys.argv[1], sys.argv[2]
edges = {}
for line in open('/srv/lab/graph.tsv'):
    s, p, o = line.rstrip('\\n').split('\\t')
    if p == 'depends_on':
        edges.setdefault(s, []).append(o)

prev = {a: None}  # 처음 도착한 노드 -> 어디서 왔는지
q = deque([a])
# TODO 1: 너비 우선 탐색. q 에서 왼쪽부터 꺼내(q.popleft()) 이웃 가운데 prev 에 없는 것만
#         prev[이웃] = 꺼낸 노드 로 적고 q 에 넣는다

# TODO 2: z 가 prev 에 없으면 "경로 없음" 을 찍는다.
#         있으면 prev 를 z 에서 거꾸로 따라가 경로를 만들고 "a -> ... -> z" 꼴로 찍는다
'''
S2 = setup(conf([]), MAKE_GRAPH, files={f'{L}/path.py': PATH})
PATH_OK = lambda a, z: f'python3 /var/tmp/.lab_ref.py pathok {a} {z} "$(cd {L} && timeout 5 python3 path.py {a} {z})"'
b.nt('두 서비스 사이의 가장 짧은 의존 경로',
     GRAPH_INTRO +
     '"web-gw 장애가 왜 payment-svc 까지 번졌나" 처럼 영향을 설명할 때는 경로를 보여 줍니다. `/srv/lab/path.py A B` 가 A 에서 `depends_on` 간선만 따라 B 로 가는 **가장 짧은** 경로를 '
     '`web-gw -> order-svc -> payment-svc` 꼴(화살표 앞뒤 빈칸 하나)로 한 줄 찍게 두 `TODO` 를 채우세요. 가는 길이 없으면 `경로 없음` 을 찍습니다. 같은 길이 경로가 여럿이면 어느 것이든 맞습니다.\n\n'
     '예: `python3 /srv/lab/path.py web-gw payment-svc`, `python3 /srv/lab/path.py payment-svc web-gw`.',
     '너비 우선 탐색(가까운 노드부터 차례로)은 처음 도착한 때가 가장 짧은 경로입니다. deque 는 양쪽 끝에서 넣고 빼는 목록이고 popleft() 가 맨 앞을 뺍니다. '
     '경로 만들기: x = z 에서 시작해 x = prev[x] 로 None 이 될 때까지 모은 뒤 뒤집습니다(목록[::-1]). " -> ".join(경로).',
     r'''python3 - <<'EOF'
p = '/srv/lab/path.py'
s = open(p).read()
s = s.replace("""#         prev[이웃] = 꺼낸 노드 로 적고 q 에 넣는다
""", """#         prev[이웃] = 꺼낸 노드 로 적고 q 에 넣는다
while q:
    x = q.popleft()
    for n in edges.get(x, []):
        if n not in prev:
            prev[n] = x
            q.append(n)
""")
s += """if z not in prev:
    print("경로 없음")
else:
    path, x = [], z
    while x is not None:
        path.append(x)
        x = prev[x]
    print(" -> ".join(path[::-1]))
"""
open(p, 'w').write(s)
EOF
python3 /srv/lab/path.py web-gw payment-svc
python3 /srv/lab/path.py payment-svc web-gw

# 가장 짧은 경로는 너비 우선 탐색으로 찾는다. 그래프 DB 의 shortestPath 도 같은 생각이다''',
     S2,
     [chk('web-gw 에서 payment-svc 로 가는 가장 짧은 경로', PATH_OK('web-gw', 'payment-svc')),
      chk('길이 없으면 "경로 없음"', PATH_OK('payment-svc', 'web-gw')),
      chk('다른 두 서비스 사이도 가장 짧은 경로', PATH_OK('web-gw', 'notify-svc') + ' && ' + PATH_OK('stock-svc', 'order-svc'))])

# ---- 실습 3: 개체 종류로 그래프 검사
VALIDATE = '''types = {}  # 이름 -> service | db | team
for line in open('/srv/lab/types.tsv'):
    name, kind = line.rstrip('\\n').split('\\t')
    types[name] = kind
RULE = {'depends_on': ('service', 'service'), 'owned_by': ('service', 'team'), 'uses_db': ('service', 'db')}

problems = []
owners = set()  # 올바른 owned_by 트리플이 있는 서비스
for line in open('/srv/lab/graph.tsv'):
    s, p, o = line.rstrip('\\n').split('\\t')
    # TODO 1: 관계가 RULE 에 없거나 (types 의 주어 종류, 목적어 종류) 가 RULE[p] 와 다르면
    #         problems 에 "s p o" 를 더한다. 올바른 owned_by 면 owners 에 s 를 넣는다

# TODO 2: types 에서 종류가 service 인데 owners 에 없는 서비스를 이름 순으로 "주인 없음: 이름" 으로 problems 에 더한다

print("\\n".join(problems))
'''
S3 = setup(conf([]), MAKE_GRAPH.replace("python3 - <<'PY'", "GRAPH_BAD=1 python3 - <<'PY'", 1), files={f'{L}/validate.py': VALIDATE})
VAL = f'[ "$(cd {L} && timeout 5 python3 validate.py)" = "$(python3 /var/tmp/.lab_ref.py validate)" ]'
b.nt('개체 종류로 그래프의 틀린 사실 찾기',
     GRAPH_INTRO +
     '이번 그래프는 문서에서 자동으로 뽑은 것이라 틀린 사실이 섞여 있습니다(예: DB 가 서비스에 기댄다, 서비스의 주인이 다른 서비스다). `/srv/lab/types.tsv` 에는 이름마다 종류(`service`, `db`, `team`)가 있습니다.\n\n'
     '`/srv/lab/validate.py` 의 두 `TODO` 를 채워 다음을 찍게 하세요.\n'
     '1. 관계마다 주어·목적어 종류가 맞지 않는 트리플: `depends_on` 은 service→service, `owned_by` 는 service→team, `uses_db` 는 service→db 여야 합니다. 어긋난 줄을 graph.tsv 에 나온 순서대로 `주어 관계 목적어`(빈칸 하나로 띄움)로 찍습니다.\n'
     '2. 그다음, 올바른 `owned_by` 가 하나도 없는 서비스를 이름 순으로 `주인 없음: 이름` 으로 찍습니다.',
     '종류 쌍 비교: (types.get(s), types.get(o)) != RULE[p]. 관계가 RULE 에 없는 경우를 먼저 보세요(p not in RULE). 글 만들기: f"{s} {p} {o}".',
     r'''python3 - <<'EOF'
p = '/srv/lab/validate.py'
s = open(p).read()
s = s.replace("""    #         problems 에 "s p o" 를 더한다. 올바른 owned_by 면 owners 에 s 를 넣는다
""", """    #         problems 에 "s p o" 를 더한다. 올바른 owned_by 면 owners 에 s 를 넣는다
    if p not in RULE or (types.get(s), types.get(o)) != RULE[p]:
        problems.append(f"{s} {p} {o}")
    elif p == 'owned_by':
        owners.add(s)
""")
s = s.replace("""print("\\n".join(problems))
""", """problems += [f"주인 없음: {n}" for n in sorted(types) if types[n] == 'service' and n not in owners]
print("\\n".join(problems))
""")
open(p, 'w').write(s)
EOF
python3 /srv/lab/validate.py

# 자동으로 만든 그래프는 스키마(개체 종류와 관계의 짝)로 검사해야 믿을 수 있다. 주인 없는 서비스 같은 빠진 사실도 함께 본다''',
     S3,
     [chk('어긋난 트리플과 주인 없는 서비스를 찾는다', VAL)])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 영향은 의존의 반대 방향으로 퍼진다. 그래서 거꾸로 된 목록(rev)을 만든다
```edit /srv/lab/impact.py
     #         depends_on 이면 거꾸로 rev[o] 목록에 s 를 더한다
+    if p == 'uses_db' and o == db:
+        users.add(s)
+    elif p == 'depends_on':
+        rev.setdefault(o, []).append(s)
 
```

# DB 를 바로 쓰는 서비스에서 시작해 거꾸로 따라간다
```edit /srv/lab/impact.py
 #         처음 보는 것만 hit 와 todo 에 넣는다
+while todo:
+    x = todo.pop()
+    for n in rev.get(x, []):
+        if n not in hit:
+            hit.add(n)
+            todo.append(n)
 
```

python3 /srv/lab/impact.py order-db

# 영향 범위는 의존 간선을 거꾸로 따라간다. 문단 검색으로는 여러 단계 떨어진 서비스를 빠뜨리기 쉽다''',
    2: '''# 먼저 넣은 것부터 꺼내면(popleft) 가까운 순서로 퍼져, 처음 닿은 길이 가장 짧다
```edit /srv/lab/path.py
 #         prev[이웃] = 꺼낸 노드 로 적고 q 에 넣는다
+while q:
+    x = q.popleft()
+    for n in edges.get(x, []):
+        if n not in prev:
+            prev[n] = x
+            q.append(n)
 
```

# 도착점에서 prev 를 거슬러 올라가 모은 뒤 뒤집는다
```edit /srv/lab/path.py
 #         있으면 prev 를 z 에서 거꾸로 따라가 경로를 만들고 "a -> ... -> z" 꼴로 찍는다
+if z not in prev:
+    print("경로 없음")
+else:
+    path, x = [], z
+    while x is not None:
+        path.append(x)
+        x = prev[x]
+    print(" -> ".join(path[::-1]))
```

python3 /srv/lab/path.py web-gw payment-svc
python3 /srv/lab/path.py payment-svc web-gw

# 가장 짧은 경로는 너비 우선 탐색으로 찾는다. 그래프 DB 의 shortestPath 도 같은 생각이다''',
    3: '''# 관계마다 정해진 (주어 종류, 목적어 종류) 와 견준다
```edit /srv/lab/validate.py
     #         problems 에 "s p o" 를 더한다. 올바른 owned_by 면 owners 에 s 를 넣는다
+    if p not in RULE or (types.get(s), types.get(o)) != RULE[p]:
+        problems.append(f"{s} {p} {o}")
+    elif p == 'owned_by':
+        owners.add(s)
 
```

# 서비스인데 owners 에 없는 것을 뒤에 더한다
```edit /srv/lab/validate.py
 
+problems += [f"주인 없음: {n}" for n in sorted(types) if types[n] == 'service' and n not in owners]
 print("\\n".join(problems))
```

python3 /srv/lab/validate.py

# 자동으로 만든 그래프는 스키마(개체 종류와 관계의 짝)로 검사해야 믿을 수 있다. 주인 없는 서비스 같은 빠진 사실도 함께 본다''',
})
