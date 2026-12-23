import sys, os, json; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import L, LOG, SERVER, put, conf, setup, logq
# 세트 1564: AI 단원 167(지식 그래프 만들기) 첫 세트. 객관식 4 + 빈칸 1 + 순서 1 + 실습 2.
# 근거: 명세 docs/specs/spec_ai_category.md. 그래프는 사내 서비스 구조(서비스·DB·팀)를 트리플(주어, 관계, 목적어)로 담은 TSV 파일.
# 실습 1 은 무작위 그래프에서 의존을 끝까지 따라가기(고리 포함), 실습 2 는 LLM(JSON 모드)으로 문서에서 트리플을 뽑고 이름 맞추기·스키마 거르기·중복 빼기.
# 그래프 DB 제품은 쓰지 않는다(파이썬 표준 라이브러리만). 퀴즈의 Cypher 는 읽기만 한다.
# 겹침: 1554~1557 은 겹치는 말로 문단을 찾았다(벡터 검색). 여기서는 개체와 관계를 따라가는 질문을 다룬다. 1565 는 영향 분석·최단 경로·스키마 검사, 168 은 GraphRAG.

KG_DOCS = [{"title": "W3C RDF 1.1 Concepts: 트리플과 그래프", "url": "https://www.w3.org/TR/rdf11-concepts/"},
           {"title": "Neo4j Cypher 문서: Variable-length patterns", "url": "https://neo4j.com/docs/cypher-manual/current/patterns/variable-length-patterns/"}]

b = SetBuilder(1564, '지식 그래프 만들기 1: 트리플, 관계 따라가기, LLM 으로 트리플 뽑기',
               '사내 서비스·DB·팀 사이의 관계를 지식 그래프로 담아 봅니다. 퀴즈로 트리플, 벡터 검색과의 차이, 이름 맞추기(개체 해소), 뽑은 결과를 거르는 이유를 짚고, '
               '그래프 파일에서 "이 서비스가 기대는 모든 서비스" 를 고리가 있어도 끝까지 따라간 뒤, LLM 이 문서에서 뽑은 트리플을 정리해 그래프로 만듭니다.',
               'linux-ai', 'AI', 167, 80, '🕸️', KG_DOCS, 1564)
b.use_case = '"이 DB 가 멈추면 어떤 서비스가 영향을 받나", "이 서비스는 누가 맡나" 처럼 여러 단계 관계를 묻는 질문에 답하는 사내 지식 그래프를 문서에서 만들 수 있어요.'

b.choice('트리플',
         '지식 그래프에서 "주문 서비스는 결제 서비스에 의존한다" 를 담는 기본 단위는?',
         '사실 하나를 세 칸으로 나눕니다.',
         ['(주어, 관계, 목적어) 세 값', '문장 전체를 담은 임베딩 벡터 하나', '문서 id 와 문단 번호, 글자 위치', '서비스 이름을 키로 한 JSON 문서'], 0,
         '지식 그래프는 사실을 트리플 (order-svc, depends_on, payment-svc) 로 담습니다. 주어·목적어는 노드(개체), 관계는 방향 있는 간선입니다. '
         'RDF 는 이 꼴을 표준으로 정했고, 속성 그래프(Neo4j 등)도 노드와 이름 붙은 간선으로 같은 생각을 씁니다.')
b.choice('벡터 검색보다 그래프가 나은 질문',
         '다음 중 벡터 검색(비슷한 문단 찾기)보다 지식 그래프가 더 잘 답하는 질문은?',
         '답이 한 문단에 다 적혀 있지 않고, 여러 사실을 이어야 나오는 질문입니다.',
         ['주문 서비스가 기대는 서비스들의 DB', '휴가 신청은 며칠 전까지 해야 하나', '배포 승인 절차를 한 문단으로 알려 줘', '장애 보고서 양식이 적힌 문서는 어디인가'], 0,
         '"기대는 서비스들 → 그 서비스들이 쓰는 DB" 는 관계를 두 번 따라가야 답이 나옵니다. 문단 검색은 질문과 말이 겹치는 문단 몇 개를 가져올 뿐이라, 여러 문서에 흩어진 사실을 잇지 못하기 쉽습니다. '
         '나머지는 답이 한 문단에 있어 문단 검색(RAG)으로 충분합니다.')
b.choice('이름 맞추기를 하지 않으면',
         '문서마다 "결제 서비스", "payment-svc" 로 다르게 적혔는데 그대로 노드로 넣었습니다. 무슨 일이 생기나요?',
         '같은 것이 노드 둘이 되면 간선은 어느 쪽에 붙을까요?',
         ['한 서비스가 두 노드가 되어 경로가 끊긴다', '그래프 DB 가 알아서 같은 노드로 합친다', '이름이 길수록 검색 점수가 낮아질 뿐이다', '간선 방향이 반대로 바뀌어 저장된다'], 0,
         '같은 개체가 이름만 다르게 두 노드가 되면, 한쪽에 붙은 간선과 다른 쪽에 붙은 간선이 이어지지 않아 여러 단계 질문이 틀립니다. '
         '그래서 넣기 전에 별칭 표 등으로 이름을 하나로 맞춥니다(개체 해소, entity resolution). 저장소가 알아서 합쳐 주지 않습니다.')
b.choice('LLM 이 뽑은 트리플 거르기',
         'LLM 으로 문서에서 트리플을 뽑았습니다. 그래프에 넣기 전에 관계 이름을 정해 둔 목록(스키마)과 맞춰 거르는 까닭은?',
         'LLM 은 시키지 않은 꼴의 답도 냅니다.',
         ['없는 관계가 섞이면 질의가 틀린다', '트리플 수가 줄어 토큰 비용만 아낀다', '관계 이름이 길면 그래프 DB 가 거부한다', '목록과 맞추면 LLM 이 다음엔 더 빨라진다'], 0,
         'LLM 은 `is_fast`, `uses` 처럼 정하지 않은 관계나 문서에 없는 사실을 지어내기도 합니다. 그대로 넣으면 `depends_on` 으로 묻는 질의에 걸리지 않거나 틀린 간선이 섞입니다. '
         '그래서 허용 관계(스키마)와 이름 맞추기·중복 빼기를 거쳐 넣습니다.')
b.fill('여러 단계 의존 묻기 (Cypher)',
       '그래프 DB(Neo4j)의 질의 언어 Cypher 로 "order-svc 가 1~3 단계로 기대는 서비스" 를 묻습니다. 빈칸을 채우세요.',
       '패턴을 찾는 첫 낱말과, 간선을 몇 번 따라갈지 적는 자리입니다.',
       "{0} (s:Service {name: 'order-svc'})-[:DEPENDS_ON{1}]->(d:Service)\nRETURN DISTINCT d.name",
       ['MATCH', '*1..3', 'SELECT', '{1,3}', 'FIND', '+3'], [0, 1],
       'Cypher 는 `MATCH` 뒤에 그림 같은 패턴 `(노드)-[:관계]->(노드)` 를 적고, `*1..3` 은 그 간선을 1~3 번 이어 따라간다는 뜻입니다. '
       '같은 서비스가 여러 경로로 나올 수 있어 `DISTINCT` 를 붙였습니다. 실습에서는 같은 일을 파이썬으로 직접 합니다.')
b.order('문서에서 지식 그래프 만들기',
        '사내 문서로 지식 그래프를 만드는 순서를 놓으세요.',
        '뽑고, 이름을 맞춘 뒤에야 같은 사실끼리 겹치는지 알 수 있습니다.',
        ['별칭 표로 개체 이름을 하나로 맞춘다',
         '허용 관계만 남기고 중복을 뺀다',
         'LLM 으로 문서마다 트리플을 뽑는다',
         '그래프에 넣고 관계를 따라가며 묻는다'],
        [2, 0, 1, 3],
        '뽑기(LLM) → 이름 맞추기 → 스키마로 거르고 중복 빼기 → 넣고 묻기. 이름을 먼저 맞춰야 "결제 서비스" 와 "payment-svc" 로 뽑힌 같은 사실이 중복으로 드러납니다.')

# ---- 공통: 무작위 서비스 그래프 (1565 도 import). GRAPH_BAD=1 이면 스키마에 어긋난 트리플 2개를 섞고 서비스 하나의 주인을 뺀다.
GEN = r'''import os, random
r = random.Random()
S = ['web-gw', 'order-svc', 'payment-svc', 'stock-svc', 'user-svc', 'notify-svc', 'search-svc', 'coupon-svc']
D = ['order-db', 'user-db', 'stock-db']
T = ['commerce-team', 'platform-team', 'growth-team']
E = {('web-gw', 'depends_on', 'order-svc'), ('order-svc', 'depends_on', 'payment-svc'), ('payment-svc', 'depends_on', 'order-svc'),
     ('order-svc', 'uses_db', 'order-db'), ('user-svc', 'uses_db', 'user-db')}
for a in S:
    for c in S:
        if a != c and c != 'web-gw' and r.random() < 0.2:
            E.add((a, 'depends_on', c))
    if a not in ('order-svc', 'user-svc') and r.random() < 0.5:
        E.add((a, 'uses_db', r.choice(D)))
noowner = r.choice(S[1:]) if os.environ.get('GRAPH_BAD') else None
for a in S:
    if a != noowner:
        E.add((a, 'owned_by', r.choice(T)))
lines = sorted(E)
r.shuffle(lines)
if noowner:
    bad = [('order-db', 'depends_on', 'stock-svc'), ('notify-svc', 'owned_by', 'user-svc'), ('search-svc', 'uses_db', 'growth-team'), ('coupon-svc', 'depends_on', 'platform-team')]
    for t in r.sample(bad, 2):
        lines.insert(r.randint(0, len(lines)), t)
open('/srv/lab/graph.tsv', 'w').write(''.join('\t'.join(t) + '\n' for t in lines))
open('/srv/lab/types.tsv', 'w').write(''.join(f'{n}\t{k}\n' for k, ns in (('service', S), ('db', D), ('team', T)) for n in ns))
'''
# 채점 기준 계산(학습자 파일과 따로, 서버를 부르지 않는다)
REF = r'''import sys
from collections import deque
G = [l.rstrip('\n').split('\t') for l in open('/srv/lab/graph.tsv') if l.strip()]
def out(p):
    m = {}
    for s, q, o in G:
        if q == p:
            m.setdefault(s, []).append(o)
    return m
def reach(m, start):
    seen, todo = set(), [start]
    while todo:
        for n in m.get(todo.pop(), []):
            if n not in seen:
                seen.add(n); todo.append(n)
    seen.discard(start)
    return sorted(seen)
cmd = sys.argv[1]
if cmd == 'deps':
    print('\n'.join(reach(out('depends_on'), sys.argv[2])))
elif cmd == 'impact':
    rev = {}
    for s, q, o in G:
        if q == 'depends_on':
            rev.setdefault(o, []).append(s)
    hit = {s for s, q, o in G if q == 'uses_db' and o == sys.argv[2]}
    allh = set(hit)
    for h in hit:
        allh |= set(reach(rev, h))
    print('\n'.join(sorted(allh)))
elif cmd == 'pathok':
    a, z, got = sys.argv[2], sys.argv[3], sys.argv[4].strip()
    dep = out('depends_on'); dist = {a: 0}; dq = deque([a])
    while dq:
        x = dq.popleft()
        for n in dep.get(x, []):
            if n not in dist:
                dist[n] = dist[x] + 1; dq.append(n)
    if z not in dist:
        sys.exit(0 if got == '경로 없음' else 1)
    p = [x.strip() for x in got.split('->')]
    ok = p[0] == a and p[-1] == z and len(p) - 1 == dist[z] and all(p[i + 1] in dep.get(p[i], []) for i in range(len(p) - 1))
    sys.exit(0 if ok else 1)
elif cmd == 'validate':
    ty = dict(l.rstrip('\n').split('\t') for l in open('/srv/lab/types.tsv') if l.strip())
    rule = {'depends_on': ('service', 'service'), 'owned_by': ('service', 'team'), 'uses_db': ('service', 'db')}
    res = [f'{s} {q} {o}' for s, q, o in G if q not in rule or (ty.get(s), ty.get(o)) != rule[q]]
    owners = {s for s, q, o in G if q == 'owned_by' and (ty.get(s), ty.get(o)) == rule['owned_by']}
    res += [f'주인 없음: {n}' for n in sorted(n for n, k in ty.items() if k == 'service' and n not in owners)]
    print('\n'.join(res))
'''
MAKE_GRAPH = f"python3 - <<'PY'\n{GEN}PY\n" + put('/var/tmp/.lab_ref.py', REF)

# ---- 실습 1: 의존을 끝까지 따라가기
DEPS = '''import sys

start = sys.argv[1]
edges = {}  # 서비스 -> [그 서비스가 기대는 서비스, ...]
for line in open('/srv/lab/graph.tsv'):
    s, p, o = line.rstrip('\\n').split('\\t')
    # TODO 1: 관계 p 가 depends_on 인 줄만 edges[s] 목록에 o 를 더한다

seen = set()
todo = [start]
# TODO 2: todo 가 빌 때까지 하나씩 꺼내 그 이웃(edges.get(..., []))을 보고,
#         처음 보는 이웃만 seen 에 넣고 todo 에도 넣는다. 고리(A -> B -> A)가 있어도 끝나야 한다.

seen.discard(start)
for name in sorted(seen):
    print(name)
'''
S1 = setup(conf([]), MAKE_GRAPH, files={f'{L}/deps.py': DEPS})
DEPS_OK = lambda x: f'[ "$(cd {L} && timeout 5 python3 deps.py {x})" = "$(python3 /var/tmp/.lab_ref.py deps {x})" ]'
b.nt('서비스가 기대는 모든 서비스 찾기',
     '`/srv/lab/graph.tsv` 는 사내 서비스 구조를 담은 지식 그래프입니다. 한 줄이 트리플 하나이고 탭으로 나뉩니다(`주어<TAB>관계<TAB>목적어`). 관계는 `depends_on`(서비스→서비스), `uses_db`(서비스→DB), `owned_by`(서비스→팀) 세 가지입니다. 그래프는 문제를 열 때마다 새로 만들어집니다.\n\n'
     '`/srv/lab/deps.py 서비스` 가 그 서비스가 바로 또는 여러 단계를 거쳐 기대는 모든 서비스를 이름 순으로 한 줄에 하나씩 찍게 두 `TODO` 를 채우세요. 자기 자신은 빼고, 고리(`order-svc → payment-svc → order-svc`)가 있어도 끝나야 합니다.\n\n'
     '예: `python3 /srv/lab/deps.py web-gw`. 먼저 `grep depends_on /srv/lab/graph.tsv` 로 간선을 눈으로 보세요.',
     '목록 꺼내기는 todo.pop(), 이웃은 edges.get(x, []). 이미 seen 에 있는 이웃을 다시 넣지 않으면 고리가 있어도 끝납니다. 목록에 더하기: edges.setdefault(s, []).append(o).',
     r'''python3 - <<'EOF'
p = '/srv/lab/deps.py'
s = open(p).read()
s = s.replace("""    # TODO 1: 관계 p 가 depends_on 인 줄만 edges[s] 목록에 o 를 더한다
""", """    if p == 'depends_on':
        edges.setdefault(s, []).append(o)
""")
s = s.replace("""#         처음 보는 이웃만 seen 에 넣고 todo 에도 넣는다. 고리(A -> B -> A)가 있어도 끝나야 한다.
""", """#         처음 보는 이웃만 seen 에 넣고 todo 에도 넣는다. 고리(A -> B -> A)가 있어도 끝나야 한다.
while todo:
    x = todo.pop()
    for n in edges.get(x, []):
        if n not in seen:
            seen.add(n)
            todo.append(n)
""")
open(p, 'w').write(s)
EOF
python3 /srv/lab/deps.py web-gw

# 여러 단계 관계는 "간선 따라가기 + 이미 본 노드 기억하기" 다. 그래프 DB 의 *1..n 패턴도 같은 일을 한다''',
     S1,
     [chk('web-gw 가 기대는 서비스를 끝까지 찾는다', DEPS_OK('web-gw')),
      chk('고리가 있어도 끝나고 자기 자신은 뺀다', DEPS_OK('order-svc') + ' && ' + DEPS_OK('payment-svc'))])

# ---- 실습 2: LLM 으로 문서에서 트리플 뽑아 정리하기
DOC_TEXT = [
    ('1.txt', '주문 서비스는 주문을 받으면 결제 서비스와 stock-svc 를 부른다. 주문 정보는 order-db 에 쓴다. 주문 서비스는 커머스팀이 맡는다.'),
    ('2.txt', '결제 서비스는 커머스팀이 운영하며 결제 기록을 order-db 에 남긴다. 응답이 매우 빠르다.'),
    ('3.txt', '재고 서비스는 stock-db 를 쓰고, 재고가 바뀌면 알림 서비스를 부른다. stock-svc 의 담당은 commerce-team 이다.'),
    ('4.txt', '웹 게이트웨이는 들어온 요청을 주문 서비스와 user-svc 로 보낸다. web-gw 는 플랫폼팀 담당이다.'),
]
EXTRACT = {  # LLM 이 돌려주는 트리플(별칭·스키마 밖 관계·중복이 섞여 있다)
    '1.txt': [['주문 서비스', 'depends_on', '결제 서비스'], ['주문 서비스', 'depends_on', 'stock-svc'], ['order-svc', 'uses_db', 'order-db'], ['주문 서비스', 'owned_by', '커머스팀']],
    '2.txt': [['결제 서비스', 'owned_by', '커머스팀'], ['결제 서비스', 'uses_db', 'order-db'], ['결제 서비스', 'is_fast', 'true']],
    '3.txt': [['재고 서비스', 'uses_db', 'stock-db'], ['재고 서비스', 'depends_on', '알림 서비스'], ['stock-svc', 'owned_by', 'commerce-team'], ['재고 서비스', 'triggers', '알림 서비스']],
    '4.txt': [['웹 게이트웨이', 'depends_on', '주문 서비스'], ['web-gw', 'depends_on', 'user-svc'], ['web-gw', 'owned_by', '플랫폼팀'], ['web-gw', 'depends_on', 'order-svc']],
}
ALIASES = {'주문 서비스': 'order-svc', '결제 서비스': 'payment-svc', '재고 서비스': 'stock-svc', '알림 서비스': 'notify-svc',
           '웹 게이트웨이': 'web-gw', '커머스팀': 'commerce-team', '플랫폼팀': 'platform-team'}
SCHEMA = ['depends_on', 'owned_by', 'uses_db']
EXPECT2 = sorted({'\t'.join(ALIASES.get(x, x) for x in t) for ts in EXTRACT.values() for t in ts if t[1] in SCHEMA})
RULES2 = [{'if': {'json': True, 'system': '트리플', 'match': '^' + text.split(' ')[0] + ' ' + text.split(' ')[1]},
           'say': json.dumps({'triples': EXTRACT[f]}, ensure_ascii=False)} for f, text in DOC_TEXT]
RULES2.append({'if': {'json': False}, 'say': '문서를 읽어 보니 주문 서비스가 결제 서비스를 부르는 관계가 보입니다.'})
EXTRACT_PY = '''import json, os
from openai import OpenAI

client = OpenAI()
SYSTEM = "문서에서 서비스·DB·팀 사이의 관계를 트리플로 뽑아 {\\"triples\\": [[주어, 관계, 목적어], ...]} JSON 으로만 답하라."
aliases = json.load(open('/srv/lab/aliases.json'))
SCHEMA = {'depends_on', 'owned_by', 'uses_db'}

rows = []
for name in sorted(os.listdir('/srv/lab/docs')):
    text = open(f'/srv/lab/docs/{name}').read().strip()
    resp = client.chat.completions.create(
        model="etude-mini",
        messages=[{"role": "system", "content": SYSTEM}, {"role": "user", "content": text}],
        response_format={"type": "json_object"})
    triples = json.loads(resp.choices[0].message.content)["triples"]
    print(name, triples)
    # TODO: triples 를 정리해 rows 에 더한다
    #   1) 주어·목적어를 aliases 로 바꾼다(표에 없는 이름은 그대로)
    #   2) 관계가 SCHEMA 에 없는 트리플은 버린다

# TODO: 같은 줄은 한 번만, 이름 순으로 정렬해 "주어<TAB>관계<TAB>목적어" 줄로 /srv/lab/graph.tsv 에 쓴다
'''
files2 = {f'{L}/docs/{f}': t + '\n' for f, t in DOC_TEXT}
files2[f'{L}/aliases.json'] = json.dumps(ALIASES, ensure_ascii=False, indent=1) + '\n'
files2[f'{L}/extract.py'] = EXTRACT_PY
S2 = setup(conf(RULES2, fallback='{"triples": []}'), put('/var/tmp/.lab_expect.tsv', ''.join(l + '\n' for l in EXPECT2)), files=files2)
b.nt('LLM 이 뽑은 트리플을 정리해 그래프 만들기',
     SERVER + '\n\n'
     '`/srv/lab/docs/` 의 문서 4개에서 관계를 뽑아 지식 그래프 `/srv/lab/graph.tsv` 를 만듭니다. `/srv/lab/extract.py` 는 문서마다 LLM 에 JSON 모드로 트리플을 받아 오는 데까지 되어 있습니다. '
     '먼저 그대로 돌려(`python3 /srv/lab/extract.py`) 받은 트리플을 보세요. 같은 서비스가 "주문 서비스" 와 "order-svc" 로 섞여 있고, 정하지 않은 관계(`is_fast` 등)와 겹치는 사실도 있습니다.\n\n'
     '두 `TODO` 를 채워 다음처럼 정리해 쓰세요.\n'
     '1. 주어·목적어를 `/srv/lab/aliases.json`(별칭 → 이름) 으로 바꿉니다. 표에 없는 이름은 그대로 둡니다.\n'
     '2. 관계가 `depends_on`, `owned_by`, `uses_db` 가 아닌 트리플은 버립니다.\n'
     '3. 같은 줄은 한 번만 남기고 이름 순으로 정렬해, 한 줄에 `주어<TAB>관계<TAB>목적어` 로 씁니다.\n\n'
     'LLM 은 문서마다 한 번씩, JSON 모드로 부릅니다(지금 코드 그대로).',
     '사전에 없으면 그대로: aliases.get(x, x). 중복 빼고 정렬: sorted(set(rows)). 줄 만들기: "\\t".join([s, p, o]) + "\\n".',
     r'''python3 - <<'EOF'
p = '/srv/lab/extract.py'
s = open(p).read()
s = s.replace("""    #   2) 관계가 SCHEMA 에 없는 트리플은 버린다
""", """    #   2) 관계가 SCHEMA 에 없는 트리플은 버린다
    for a, rel, c in triples:
        if rel in SCHEMA:
            rows.append("\\t".join([aliases.get(a, a), rel, aliases.get(c, c)]))
""")
s += """with open('/srv/lab/graph.tsv', 'w') as f:
    f.write("".join(r + "\\n" for r in sorted(set(rows))))
"""
open(p, 'w').write(s)
EOF
python3 /srv/lab/extract.py && cat /srv/lab/graph.tsv

# LLM 추출은 시작일 뿐이다. 이름 맞추기·스키마로 거르기·중복 빼기를 거쳐야 같은 개체가 한 노드가 되고 질의가 맞는다''',
     S2,
     [chk('정리된 그래프가 맞다(이름 맞춤, 스키마 거름, 중복 없음, 정렬)', f'[ -s {L}/graph.tsv ] && cmp -s {L}/graph.tsv /var/tmp/.lab_expect.tsv'),
      chk('문서마다 JSON 모드로 LLM 을 불렀다', logq('[.[] | select(.path == "/v1/chat/completions" and .status == 200 and .response_format == "json_object")] | length >= 4'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    7: '''# 의존 관계만 골라 "서비스 → 기대는 것" 목록을 만든다
```edit /srv/lab/deps.py
     s, p, o = line.rstrip('\\n').split('\\t')
-    # TODO 1: 관계 p 가 depends_on 인 줄만 edges[s] 목록에 o 를 더한다
+    if p == 'depends_on':
+        edges.setdefault(s, []).append(o)
 
```

# 하나씩 꺼내 이웃을 넣는다. 이미 본 것은 다시 넣지 않아 고리가 있어도 끝난다
```edit /srv/lab/deps.py
 #         처음 보는 이웃만 seen 에 넣고 todo 에도 넣는다. 고리(A -> B -> A)가 있어도 끝나야 한다.
+while todo:
+    x = todo.pop()
+    for n in edges.get(x, []):
+        if n not in seen:
+            seen.add(n)
+            todo.append(n)
 
```

python3 /srv/lab/deps.py web-gw

# 여러 단계 관계는 "간선 따라가기 + 이미 본 노드 기억하기" 다. 그래프 DB 의 *1..n 패턴도 같은 일을 한다''',
    8: '''# 정해 둔 관계만 남기고 별명은 정식 이름으로 바꾼다. set 이 같은 줄을 하나로 만든다
```edit /srv/lab/extract.py
     #   2) 관계가 SCHEMA 에 없는 트리플은 버린다
+    for a, rel, c in triples:
+        if rel in SCHEMA:
+            rows.append("\\t".join([aliases.get(a, a), rel, aliases.get(c, c)]))
 
 # TODO: 같은 줄은 한 번만, 이름 순으로 정렬해 "주어<TAB>관계<TAB>목적어" 줄로 /srv/lab/graph.tsv 에 쓴다
+with open('/srv/lab/graph.tsv', 'w') as f:
+    f.write("".join(r + "\\n" for r in sorted(set(rows))))
```

python3 /srv/lab/extract.py && cat /srv/lab/graph.tsv

# LLM 추출은 시작일 뿐이다. 이름 맞추기·스키마로 거르기·중복 빼기를 거쳐야 같은 개체가 한 노드가 되고 질의가 맞는다''',
})
