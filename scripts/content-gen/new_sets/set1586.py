import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import SERVER, gsetup, task, pychk
from set1566 import GR_DOCS
# 세트 1586: AI 단원 168(GraphRAG) 세 번째 세트. 퀴즈 3 + 실습 3: 이웃이 너무 많은 노드, 질문을 그래프 질의로 바꾸기, 연결된 묶음마다 요약 만들기.
# 겹침: 1566 실습 1 은 이웃 사실을 모두 넣는다(여기 실습 1 은 그 방법이 한도를 넘을 때). 1567 실습 3 의 묶음은 팀(정해진 값)이고, 여기 실습 3 은 그래프에서 묶음을 찾는다.

b = SetBuilder(1586, 'GraphRAG 3: 이웃이 너무 많을 때, 질문을 질의로 바꾸기, 묶음 요약',
               '그래프가 커졌을 때의 GraphRAG 를 다룹니다. 수십 개와 이어진 노드에서 질문과 상관있는 관계만 골라 자료로 주고, 질문을 LLM 으로 정해진 꼴의 질의로 바꿔 검사한 뒤 돌리고, 이어진 것끼리 묶어 묶음마다 요약을 만듭니다. '
               '퀴즈로 묶음(커뮤니티)의 크기를 고르는 기준, 요약을 언제 다시 만들지, 모델이 쓴 질의의 위험을 짚습니다.',
               'linux-ai', 'AI', 168, 92, '🧭', GR_DOCS, 1586)
b.use_case = '사내 지식 그래프에 질문을 붙였더니 자료가 너무 길어 실패하거나 엉뚱한 질의가 돌 때, 필요한 사실만 안전하게 꺼내 답하게 할 수 있어요.'

b.choice('큰 묶음 요약과 작은 묶음 요약',
         'GraphRAG 는 그래프를 촘촘히 이어진 묶음(커뮤니티)으로 나눠 묶음마다 요약을 만듭니다. 크게 나눈 5개의 요약과 잘게 나눈 200개의 요약이 모두 있습니다. "이 문서들의 큰 흐름은?" 에 200개 쪽을 쓰면 5개를 쓸 때와 견줘 어떻게 되나요?',
         '질문 하나에 모델이 읽어야 하는 글의 양을 생각해 보세요.',
         ['더 자세하지만 비용이 더 든다', '더 짧아지고 비용도 덜 든다', '내용은 같고 순서만 달라진다', '개체 이름을 전혀 못 쓰게 된다'], 0,
         '전체를 묻는 질문에는 고른 단계의 묶음 요약을 모두 읽혀 답을 모읍니다. 잘게 나눈 쪽은 세부가 살아 있지만 읽을 글이 훨씬 많아 토큰과 시간이 더 듭니다. 그래서 큰 묶음으로 시작하고, 답이 너무 뭉뚱그려질 때 한 단계 잘게 내려갑니다.')
b.choice('그래프가 바뀌면 요약은',
         '문서 몇 개가 바뀌어 서비스 두 개의 관계가 달라졌습니다. 묶음 요약 200개는 어떻게 하는 것이 알맞나요?',
         '요약 하나를 만들 때마다 LLM 을 부릅니다.',
         ['바뀐 사실이 든 묶음만 다시 만든다', '200개를 모두 다시 만든다', '요약은 한 번 만들면 그대로 둔다', '요약을 모두 지우고 쓰지 않는다'], 0,
         '요약마다 어떤 사실로 만들었는지 적어 두면, 바뀐 사실이 든 묶음만 골라 다시 만들 수 있습니다. 전부 다시 만들면 비용이 크고, 그대로 두면 낡은 요약으로 틀린 답을 합니다. 변화가 쌓여 묶음 자체가 달라졌다면 그때 전체를 다시 나눕니다.')
b.choice('모델이 쓴 질의를 그대로 돌리기',
         'LLM 이 질문을 보고 Cypher 를 쓰면 그대로 그래프 DB 에서 돌립니다. "모두 지워" 라는 질문에도 데이터가 안전하려면 가장 먼저 할 일은?',
         '질의 글을 아무리 잘 걸러도 놓치는 것이 있다고 생각하세요.',
         ['읽기 전용 계정으로 연결한다', '프롬프트에 지우지 말라고 적는다', '질의가 짧은지 확인한다', 'temperature 를 0 으로 둔다'], 0,
         '읽기 전용 계정이면 어떤 질의가 와도 DB 가 거절합니다. 프롬프트의 부탁은 어길 수 있고, 길이나 temperature 는 상관이 없습니다. 읽기 질의도 그래프 전체를 훑어 느려질 수 있으니 시간 한도와 결과 수 한도도 함께 둡니다.')

SK1, SOL1 = task('hub.py', r'''
import sys
from openai import OpenAI

client = OpenAI()
ENTITY, question = "auth-svc", sys.argv[1]
facts = [line.split("\t") for line in open("/srv/lab/kg.tsv").read().splitlines()]          # [주어, 관계, 목적어, 출처]
TEMPLATE = {"depends_on": "{s} 는 {o} 에 기댄다", "uses_db": "{s} 는 {o} 를 쓴다", "owned_by": "{s} 의 담당 팀은 {o} 이다"}
WORDS = {"depends_on": ["기대", "의존"], "uses_db": ["DB", "저장"], "owned_by": ["담당", "팀"]}   # 관계 -> 질문에 나올 만한 말
LIMIT = 10

near = [f for f in facts if ENTITY in (f[0], f[2])]        # auth-svc 와 이어진 모든 사실
#[
#? TODO: 1) question 에 WORDS 의 말이 하나라도 나오는 관계를 모아, near 를 그 관계의 사실만으로 줄인다(모인 관계가 없으면 near 그대로)
#?       2) 그래도 LIMIT 개보다 많으면 앞의 LIMIT 개만 남긴다. extra 에는 뺀 수를 둔다
#= extra = 0
wanted = [rel for rel, words in WORDS.items() if any(w in question for w in words)]
if wanted:
    near = [f for f in near if f[1] in wanted]
extra = max(0, len(near) - LIMIT)
near = near[:LIMIT]
#]
lines = [f"[{src}] " + TEMPLATE[rel].format(s=s, o=o) for s, rel, o, src in near]
r = client.chat.completions.create(model="etude-mini", temperature=0, messages=[
    {"role": "system", "content": "아래 자료만 근거로 답하라.\n" + "\n".join(lines)}, {"role": "user", "content": question}])
print(r.choices[0].message.content)
print(f"자료 {len(lines)}건, 뺀 것 {extra}건")
''', '''cd /srv/lab
python3 hub.py "auth-svc 의 담당 팀은 어디인가요?"
python3 hub.py "auth-svc 에 기대는 서비스는 무엇인가요?"''',
                 '수십 개와 이어진 노드(허브)는 이웃을 다 넣으면 한도도 넘고 필요한 사실이 묻힌다. 관계로 거르고 수를 묶되, 뺀 것이 있다는 사실은 숨기지 않는다')
S1 = gsetup(r'''
n = r.randint(45, 60); N = r.sample(range(100, 999), n); t = r.choice(['platform-team', 'commerce-team', 'growth-team']); db = r.choice(['user-db', 'token-db'])
F = [(f'svc-{i}', 'depends_on', 'auth-svc') for i in N] + [('auth-svc', 'owned_by', t), ('auth-svc', 'uses_db', db)] + [(f'svc-{i}', 'owned_by', 'growth-team') for i in N[:5]]
r.shuffle(F); F = [f + (f'wiki-{i}',) for i, f in enumerate(F, 1)]
w('kg.tsv', ''.join('\t'.join(f) + '\n' for f in F))
s = {f[1]: f[3] for f in F if f[0] == 'auth-svc'}
ans('own', f'auth-svc 의 담당 팀은 {t} 이다 [{s["owned_by"]}]\n자료 1건, 뺀 것 0건'); ans('db', f'auth-svc 는 {db} 를 쓴다 [{s["uses_db"]}]\n자료 1건, 뺀 것 0건')
ans('first', [f[3] for f in F if f[2] == 'auth-svc'][:10]); ans('all', [f[3] for f in F if 'auth-svc' in (f[0], f[2])][:10]); ans('n', n)
wconf([{'if': {'last': 'user'}, 'rag': {'min_overlap': 1}}], models={'etude-mini': {'context': 600}})
''', files={'hub.py': SK1})
CTX = r'''
def ctx(q):
    clear(); o = out("hub.py", q); c = chat(); assert len(c) == 1 and c[0]["status"] == 200
    return o, re.findall(r"(?m)^\[(wiki-\d+)\]", c[0]["messages"][0]["content"])
'''
b.nt('이웃이 너무 많은 노드에서 필요한 사실만 고르기',
     SERVER + ' 이 문제의 `etude-mini` 는 컨텍스트 한도가 600 토큰입니다.\n\n`auth-svc` 는 거의 모든 서비스가 기대는 로그인 서비스라 이어진 사실이 수십 건입니다. `python3 /srv/lab/hub.py "auth-svc 의 담당 팀은 어디인가요?"` 는 그것을 모두 자료로 넣어 한도를 넘고 죽습니다.\n\n'
     '`TODO` 를 채우세요.\n1. 질문에 `WORDS` 의 말이 하나라도 나오는 관계를 모읍니다. "담당 팀" 이 나오면 `owned_by` 입니다. `near` 를 그 관계의 사실만 남깁니다. 맞는 관계가 하나도 없으면 줄이지 않습니다.\n'
     '2. 그래도 `LIMIT`(10)개보다 많으면 앞의 10개만 남기고, 뺀 수를 `extra` 에 둡니다. 빼지 않았으면 0 입니다.\n\n'
     '파이썬 도움말: `any(w in question for w in words)` 는 하나라도 나오면 참, `f[1]` 은 사실의 관계, `near[:LIMIT]` 은 앞에서부터, `max(0, 수)` 는 0 보다 작지 않게.',
     '뺀 수는 자르기 전에 세어야 합니다.',
     SOL1, S1,
     [chk('담당 팀과 DB 질문에 필요한 사실만으로 답한다', pychk('c1', CTX + 'assert ctx("auth-svc 의 담당 팀은 어디인가요?")[0] == A("own") and ctx("auth-svc 가 쓰는 DB 는 무엇인가요?")[0] == A("db")')),
      chk('많으면 앞의 10건만 넣고 뺀 수를 알린다', pychk('c2', CTX + r'''
o, s = ctx("auth-svc 에 기대는 서비스는 무엇인가요?"); assert s == J("first") and o.split("\n")[-1] == f"자료 10건, 뺀 것 {J('n') - 10}건"
o, s = ctx("auth-svc 를 설명해 줘"); assert s == J("all") and o.split("\n")[-1] == f"자료 10건, 뺀 것 {J('n') + 2 - 10}건"'''))])

SK2, SOL2 = task('ask.py', r'''
import json, sys
from openai import OpenAI

client = OpenAI()
facts = [line.split("\t") for line in open("/srv/lab/graph.tsv").read().splitlines()]      # [주어, 관계, 목적어]
NAMES = {f[0] for f in facts} | {f[2] for f in facts}
RELATIONS = {"depends_on", "uses_db", "owned_by"}
SYSTEM = """질문을 그래프 질의 JSON 으로 바꿔라: {"entity": 이름, "relation": depends_on|uses_db|owned_by, "direction": "out"|"in"}
out 은 entity 가 주어인 사실에서 목적어를, in 은 entity 가 목적어인 사실에서 주어를 찾는다."""
r = client.chat.completions.create(model="etude-mini", temperature=0, response_format={"type": "json_object"},
                                   messages=[{"role": "system", "content": SYSTEM}, {"role": "user", "content": sys.argv[1]}])
q = json.loads(r.choices[0].message.content)
print("질의:", json.dumps(q, ensure_ascii=False))
#[
#? TODO 1: entity 가 NAMES 에, relation 이 RELATIONS 에, direction 이 "out" 이나 "in" 에 없으면
#?         "잘못된 질의" 를 찍고 종료 코드 2 로 끝낸다. 칸이 아예 빠져 있어도 같다
if q.get("entity") not in NAMES or q.get("relation") not in RELATIONS or q.get("direction") not in ("out", "in"):
    print("잘못된 질의")
    sys.exit(2)
#]
#[
#? TODO 2: facts 에서 질의에 맞는 이름을 모아 정렬해 found 에 둔다
#= found = []
if q["direction"] == "out":
    found = sorted(o for s, p, o in facts if s == q["entity"] and p == q["relation"])
else:
    found = sorted(s for s, p, o in facts if o == q["entity"] and p == q["relation"])
#]
print(", ".join(found) or "없음")
''', '''cd /srv/lab
for q in "order 는 무엇에 기대?" "order 에 기대는 것은?" "order-db 를 쓰는 것은?" "order 의 사장은 누구야?" "billing 의 담당 팀은?"; do python3 ask.py "$q"; done''',
                 '모델에게 질의 언어를 통째로 맡기지 않고 고를 칸만 채우게 하면, 코드가 하나하나 검사할 수 있고 읽기 말고는 할 수 없다')
S2 = gsetup(r'''
S = ['web', 'order', 'pay', 'stock', 'user']; D = ['order-db', 'user-db']
F = {('web', 'depends_on', 'order'), ('order', 'depends_on', 'pay'), ('order', 'uses_db', 'order-db')} | {(a, 'depends_on', b_) for a in S for b_ in S if a != b_ and r.random() < .35} | {(a, 'uses_db', r.choice(D)) for a in S[1:]} | {(a, 'owned_by', r.choice(['commerce', 'platform'])) for a in S}
F = sorted(F); r.shuffle(F); w('graph.tsv', ''.join('\t'.join(f) + '\n' for f in F))
Q = lambda e, p, d: json.dumps({'entity': e, 'relation': p, 'direction': d})
R = [('는 무엇에 기대', Q('{1}', 'depends_on', 'out')), (' 에 기대는 것', Q('{1}', 'depends_on', 'in')), (' 를 쓰는 것', Q('{1}', 'uses_db', 'in')), (' 의 담당 팀', Q('{1}', 'owned_by', 'out')),
     (' 의 사장', Q('{1}', 'boss_of', 'in')), (' 의 이웃', Q('{1}', 'depends_on', 'both')), (' 요약', json.dumps({'entity': '{1}'}))]
wconf([{'if': {'json': True, 'last': 'user', 'match': r'^([\w-]+) ?' + k}, 'say': v} for k, v in R])
''', files={'ask.py': SK2})
REF2 = r'''
F = [x.split("\t") for x in open(L + "/graph.tsv").read().splitlines()]
def g(q): p = run("ask.py", q); return p.returncode, p.stdout.strip().split("\n")[-1]
'''
b.nt('질문을 정해진 꼴의 질의로 바꿔 검사하고 돌리기',
     SERVER + '\n\n`/srv/lab/ask.py "질문"` 은 LLM 에게 Cypher 를 쓰게 하는 대신, 세 칸짜리 JSON 질의만 채우게 합니다. 질의까지는 받아 찍지만 아직 돌리지 않습니다.\n\n```json\n{"entity": "order", "relation": "depends_on", "direction": "out"}\n```\n\n'
     '`out` 은 "order 가 기대는 것"(목적어), `in` 은 "order 에 기대는 것"(주어)을 찾습니다. 두 `TODO` 를 채우세요.\n'
     '1. 검사: `entity` 가 그래프에 있는 이름(`NAMES`)인지, `relation` 이 `RELATIONS` 에 있는지, `direction` 이 `out` 이나 `in` 인지 봅니다. 하나라도 아니거나 칸이 빠졌으면 `잘못된 질의` 를 찍고 종료 코드 2.\n'
     '2. `/srv/lab/graph.tsv` 의 사실(`facts`)에서 맞는 이름을 모아 정렬해 `found` 에 둡니다.\n\n'
     '해 볼 질문: `order 는 무엇에 기대?`, `order 에 기대는 것은?`, `order-db 를 쓰는 것은?`, `web 의 담당 팀은?`, 잘못된 질의가 나오는 `order 의 사장은 누구야?`, `order 의 이웃은?`, `order 요약해 줘`.\n\n'
     '파이썬 도움말: `q.get("칸")` 은 없으면 None, `[o for s, p, o in facts if 조건]` 은 맞는 사실의 목적어만, `sys.exit(2)`.',
     'out 이면 주어를 견주고 목적어를 모읍니다. in 은 반대입니다.',
     SOL2, S2,
     [chk('네 가지 질문에 그래프대로 답한다', pychk('c1', REF2 + r'''
for q, e, p, d in (("order 는 무엇에 기대?", "order", "depends_on", 0), ("pay 에 기대는 것은?", "pay", "depends_on", 1), ("order-db 를 쓰는 것은?", "order-db", "uses_db", 1), ("web 의 담당 팀은?", "web", "owned_by", 0)):
    assert g(q) == (0, ", ".join(sorted(f[0] if d else f[2] for f in F if f[1] == p and f[2 if d else 0] == e)))''')),
      chk('이름·관계·방향이 잘못된 질의는 돌리지 않는다', pychk('c2', REF2 + 'for q in ("billing 의 담당 팀은?", "order 의 사장은 누구야?", "order 의 이웃은?", "order 요약해 줘"): assert g(q) == (2, "잘못된 질의")'))])

SK3, SOL3 = task('groups.py', r'''
import json
from openai import OpenAI

client = OpenAI()
near = {}                                      # 노드 -> 이어진 노드들. 방향은 따지지 않는다
for line in open("/srv/lab/graph.tsv").read().splitlines():
    s, p, o = line.split("\t")
    near.setdefault(s, set()).add(o)
    near.setdefault(o, set()).add(s)

groups, seen = [], set()
for start in sorted(near):
    if start in seen:
        continue
    #[
    #? TODO 1: start 에서 near 를 따라 닿는 모든 노드를 group(set)에 모으고, seen 에도 넣는다(start 도 넣는다)
    #= group = {start}
    group, todo = {start}, [start]
    while todo:
        for n in near[todo.pop()]:
            if n not in group:
                group.add(n)
                todo.append(n)
    seen |= group
    #]
    groups.append(sorted(group))

groups.sort(key=lambda g: (-len(g), g))        # 큰 묶음부터
result = []
for g in groups:
    #[
    #? TODO 2: 묶음마다 LLM 을 한 번 불러 요약을 받는다. system 은 "묶음을 한 문장으로 요약하라.", user 는 이름을 ", " 로 이은 글
    #= summary = ""
    r = client.chat.completions.create(model="etude-mini", temperature=0, messages=[
        {"role": "system", "content": "묶음을 한 문장으로 요약하라."}, {"role": "user", "content": ", ".join(g)}])
    summary = r.choices[0].message.content
    #]
    result.append({"members": g, "summary": summary})
    print(len(g), summary)
json.dump(result, open("/srv/lab/groups.json", "w"), ensure_ascii=False, indent=1)
''', 'python3 /srv/lab/groups.py', '실제 GraphRAG 는 모두 이어진 큰 그래프에서도 촘촘한 곳끼리 나누려고 Leiden 같은 방법을 쓴다. 여기서는 끊어진 덩어리(연결 요소)로 같은 흐름을 만들었다')
S3 = gsetup(r'''
P = ['commerce', 'mail', 'search', 'billing', 'hr']; r.shuffle(P); sz = r.sample([2, 3, 4, 5, 6], 3) ; G = []
F = []
for p, k in zip(P, sz):
    m = [f'{p}-{x}' for x in r.sample(['api', 'web', 'db', 'batch', 'cache', 'queue', 'admin'], k)]; G.append(sorted(m))
    for i in range(1, k): e = [m[i], m[r.randrange(i)]]; r.shuffle(e); F.append((e[0], r.choice(['calls', 'uses']), e[1]))
    if k > 2: F.append((m[0], 'uses', m[-1]))
r.shuffle(F); w('graph.tsv', ''.join('\t'.join(f) + '\n' for f in F)); G.sort(key=lambda g: (-len(g), g))
code = {p: str(r.randint(100, 999)) for p in P}
wconf([{'if': {'system': '^묶음을 한 문장으로', 'last': 'user', 'match': f'^{p}-[^ ]+(, {p}-[^ ]+)*$'}, 'say': f'{p} 업무 묶음(코드 {code[p]})'} for p in P])
ans('g', [{'members': g, 'summary': f'{g[0].split("-")[0]} 업무 묶음(코드 {code[g[0].split("-")[0]]})'} for g in G])
''', files={'groups.py': SK3})
b.nt('이어진 것끼리 묶어 묶음마다 요약 만들기',
     SERVER + '\n\n`/srv/lab/graph.tsv` 의 그래프는 서로 이어지지 않은 몇 덩어리로 나뉘어 있습니다. 전체를 묻는 질문에 쓰려고 덩어리마다 요약을 미리 만들어 둡니다. `/srv/lab/groups.py` 의 두 `TODO` 를 채우세요.\n\n'
     '1. `start` 에서 간선을 따라 닿는 모든 노드를 `group` 에 모으고 `seen` 에도 넣습니다. 이미 본 노드에서는 다시 시작하지 않으므로 덩어리마다 한 번만 묶입니다. `near` 는 방향을 따지지 않게 만들어 두었습니다.\n'
     '2. 묶음마다 LLM 을 한 번 부릅니다. system 메시지는 `묶음을 한 문장으로 요약하라.`, user 메시지는 이름을 `, ` 로 이은 글입니다. 답 글을 `summary` 에 둡니다.\n\n'
     '결과는 `/srv/lab/groups.json` 에 큰 묶음부터 저장됩니다(이미 되어 있음).\n\n파이썬 도움말: `todo.pop()` 은 목록에서 하나 꺼내기, `near[이름]` 은 이웃 set, `seen |= group` 은 합쳐 넣기, `", ".join(g)`.',
     '꺼낸 노드의 이웃 가운데 group 에 없는 것만 group 과 todo 에 넣는 일을 todo 가 빌 때까지 되풀이합니다.',
     SOL3, S3,
     [chk('이어진 것끼리 묶고 요약을 저장한다', pychk('c1', 'g = L + "/groups.json"; os.path.exists(g) and os.remove(g); out("groups.py"); assert json.load(open(g)) == J("g")')),
      chk('묶음마다 LLM 을 한 번만 부른다', pychk('c2', 'clear(); out("groups.py"); assert [x["messages"][-1]["content"] for x in chat()] == [", ".join(g["members"]) for g in J("g")]'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    4: '''# 질문에 나온 말로 관계를 먼저 좁히고, 그래도 많으면 앞의 LIMIT 개만 남긴다
```edit /srv/lab/hub.py
 near = [f for f in facts if ENTITY in (f[0], f[2])]        # auth-svc 와 이어진 모든 사실
-# TODO: 1) question 에 WORDS 의 말이 하나라도 나오는 관계를 모아, near 를 그 관계의 사실만으로 줄인다(모인 관계가 없으면 near 그대로)
-#       2) 그래도 LIMIT 개보다 많으면 앞의 LIMIT 개만 남긴다. extra 에는 뺀 수를 둔다
-extra = 0
+wanted = [rel for rel, words in WORDS.items() if any(w in question for w in words)]
+if wanted:
+    near = [f for f in near if f[1] in wanted]
+extra = max(0, len(near) - LIMIT)
+near = near[:LIMIT]
 lines = [f"[{src}] " + TEMPLATE[rel].format(s=s, o=o) for s, rel, o, src in near]
```

cd /srv/lab
python3 hub.py "auth-svc 의 담당 팀은 어디인가요?"
python3 hub.py "auth-svc 에 기대는 서비스는 무엇인가요?"

# 수십 개와 이어진 노드(허브)는 이웃을 다 넣으면 한도도 넘고 필요한 사실이 묻힌다. 관계로 거르고 수를 묶되, 뺀 것이 있다는 사실은 숨기지 않는다''',
    5: '''# 모델이 준 질의를 돌리기 전에 세 칸을 모두 검사한다. out 은 주어에서 목적어로, in 은 거꾸로 찾는다
```edit /srv/lab/ask.py
 print("질의:", json.dumps(q, ensure_ascii=False))
-# TODO 1: entity 가 NAMES 에, relation 이 RELATIONS 에, direction 이 "out" 이나 "in" 에 없으면
-#         "잘못된 질의" 를 찍고 종료 코드 2 로 끝낸다. 칸이 아예 빠져 있어도 같다
-# TODO 2: facts 에서 질의에 맞는 이름을 모아 정렬해 found 에 둔다
-found = []
+if q.get("entity") not in NAMES or q.get("relation") not in RELATIONS or q.get("direction") not in ("out", "in"):
+    print("잘못된 질의")
+    sys.exit(2)
+if q["direction"] == "out":
+    found = sorted(o for s, p, o in facts if s == q["entity"] and p == q["relation"])
+else:
+    found = sorted(s for s, p, o in facts if o == q["entity"] and p == q["relation"])
 print(", ".join(found) or "없음")
```

cd /srv/lab
for q in "order 는 무엇에 기대?" "order 에 기대는 것은?" "order-db 를 쓰는 것은?" "order 의 사장은 누구야?" "billing 의 담당 팀은?"; do python3 ask.py "$q"; done

# 모델에게 질의 언어를 통째로 맡기지 않고 고를 칸만 채우게 하면, 코드가 하나하나 검사할 수 있고 읽기 말고는 할 수 없다''',
    6: '''# start 에서 닿는 것을 모두 모은다. 본 것은 seen 에 넣어 다음에 또 묶지 않는다
```edit /srv/lab/groups.py
         continue
-    # TODO 1: start 에서 near 를 따라 닿는 모든 노드를 group(set)에 모으고, seen 에도 넣는다(start 도 넣는다)
-    group = {start}
+    group, todo = {start}, [start]
+    while todo:
+        for n in near[todo.pop()]:
+            if n not in group:
+                group.add(n)
+                todo.append(n)
+    seen |= group
     groups.append(sorted(group))
```

# 묶음마다 이름을 이어 한 번씩 요약을 받는다
```edit /srv/lab/groups.py
 for g in groups:
-    # TODO 2: 묶음마다 LLM 을 한 번 불러 요약을 받는다. system 은 "묶음을 한 문장으로 요약하라.", user 는 이름을 ", " 로 이은 글
-    summary = ""
+    r = client.chat.completions.create(model="etude-mini", temperature=0, messages=[
+        {"role": "system", "content": "묶음을 한 문장으로 요약하라."}, {"role": "user", "content": ", ".join(g)}])
+    summary = r.choices[0].message.content
     result.append({"members": g, "summary": summary})
```

python3 /srv/lab/groups.py

# 실제 GraphRAG 는 모두 이어진 큰 그래프에서도 촘촘한 곳끼리 나누려고 Leiden 같은 방법을 쓴다. 여기서는 끊어진 덩어리(연결 요소)로 같은 흐름을 만들었다''',
})

if __name__ == '__main__':
    preview(b)
