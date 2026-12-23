import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import SERVER, gsetup, task, pychk
from set1566 import GR_DOCS
# 세트 1587: AI 단원 168 네 번째 세트. 퀴즈 2 + 실습 3: 질문에 맞는 검색 고르기, 조건이 둘인 질문, 답이 그래프에 있는 사실인지 확인하기.
# 겹침: 1566~1567 은 그래프로만 답한다. 여기 실습 1 은 문단 검색과 나눠 쓴다. 실습 3 은 1578(출처 확인)과 달리 사실을 그래프와 견준다.

b = SetBuilder(1587, 'GraphRAG 4: 검색 고르기, 조건이 둘인 질문, 답을 그래프로 확인하기',
               '문단 검색과 그래프 검색을 함께 쓰는 챗봇을 만듭니다. 질문마다 알맞은 검색을 고르고 못 찾으면 다른 쪽으로 넘기고, "이 팀이 맡으면서 이 DB 를 쓰는 서비스" 처럼 조건이 둘인 질문을 풀고, 모델이 답에 쓴 사실이 정말 그래프에 있는지 확인합니다. '
               '퀴즈로 어떤 질문에 무엇이 맞는지와 무엇을 나눠 재야 하는지를 짚습니다.',
               'linux-ai', 'AI', 168, 93, '🧭', GR_DOCS, 1587)
b.use_case = '규정을 묻는 질문과 시스템 관계를 묻는 질문이 섞여 들어오는 사내 챗봇에서, 질문마다 맞는 자료를 찾고 지어낸 관계를 걸러 낼 수 있어요.'

b.choice('문단 검색으로 충분한 질문',
         '사내 문서로 지식 그래프까지 만들었습니다. 다음 가운데 그래프를 쓰지 않고 문단 검색(RAG)만으로도 충분한 질문은?',
         '답이 한 문단에 통째로 적혀 있는 질문을 찾으세요.',
         ['출장비는 어떻게 신청하나', '이 DB 가 멈추면 무엇이 멈추나', '두 서비스는 어떻게 이어지나', '플랫폼팀에 기대는 팀은 어디인가'], 0,
         '절차나 규정은 한 문단에 다 적혀 있어 비슷한 문단을 찾는 것으로 답이 됩니다. 나머지 셋은 여러 사실을 이어야 하므로 그래프가 맞습니다. 그래프는 만들고 고치는 비용이 크니, 이런 관계 질문이 실제로 얼마나 들어오는지 보고 만듭니다.')
b.choice('GraphRAG 의 답이 틀렸다',
         'GraphRAG 챗봇의 답이 자주 틀립니다. 고칠 곳을 찾으려면 무엇을 나눠서 재야 하나요?',
         '답이 나오기까지 어떤 단계를 거치는지 떠올려 보세요.',
         ['그래프, 검색, 답변을 단계마다', '답이 나온 전체 시간만', '사용자의 별점 평균만', '그래프의 노드 수만'], 0,
         '그래프에 사실이 없는지(추출), 있는데 못 꺼냈는지(검색), 꺼냈는데 모델이 잘못 썼는지(답변)에 따라 고칠 곳이 다릅니다. 질문마다 필요한 사실을 적어 두면 단계마다 "여기까지는 있었나" 를 셀 수 있습니다. 별점이나 시간은 어디가 문제인지 알려 주지 않습니다.')

SK1, SOL1 = task('route.py', r'''
import json, sys
from openai import OpenAI

client = OpenAI()
facts = [line.split("\t") for line in open("/srv/lab/graph.tsv").read().splitlines()]      # [주어, 관계, 목적어]
docs = json.load(open("/srv/lab/docs.json"))                                               # 제목 -> 문단
question = sys.argv[1]


def search_graph(q):
    """질문에 나온 이름과 이어진 사실들. 없으면 빈 목록."""
    return [" ".join(f) for f in facts if f[0] in q.split() or f[2] in q.split()]


def search_docs(q):
    """질문에 제목이 나온 문단들. 없으면 빈 목록."""
    return [text for title, text in docs.items() if title in q]


r = client.chat.completions.create(model="etude-mini", temperature=0, response_format={"type": "json_object"}, messages=[
    {"role": "system", "content": "질문 분류: 서비스 사이의 관계를 물으면 {\"route\": \"graph\"}, 규정이나 절차를 물으면 {\"route\": \"docs\"} JSON 으로 답한다."},
    {"role": "user", "content": question}])
route = json.loads(r.choices[0].message.content).get("route")
#[
#? TODO: route 가 "graph" 면 search_graph 를, 그 밖의 값이면 모두 search_docs 를 먼저 쓴다(first).
#?       먼저 쓴 쪽이 빈 목록이면 다른 쪽을 쓴다. used 에는 실제로 쓴 쪽의 이름("graph" 나 "docs"), found 에는 그 결과를 둔다
#= used, found = "docs", search_docs(question)
search = {"graph": search_graph, "docs": search_docs}
first = "graph" if route == "graph" else "docs"
other = "docs" if first == "graph" else "graph"
used, found = first, search[first](question)
if not found:
    used, found = other, search[other](question)
#]
if not found:
    print("찾지 못했습니다")
    sys.exit(0)
print(f"[{used}]")
print("\n".join(found))
''', '''cd /srv/lab
for q in "order 는 무엇에 기대나요" "휴가 규정 알려 주세요" "출장 관계 규정은?" "pay 상태 확인 방법" "점심 메뉴는?"; do echo "== $q"; python3 route.py "$q"; done''',
                 '분류는 틀릴 수 있다. 엉뚱한 값이 오면 기본 길로 보내고, 못 찾으면 다른 길을 한 번 더 보면 분류 하나의 실수로 답이 끊기지 않는다')
S1 = gsetup(r'''
S = ['order', 'pay', 'stock', 'user']; F = [('order', 'depends_on', 'pay'), ('pay', 'uses_db', 'pay-db')] + [(a, 'owned_by', r.choice(['commerce', 'platform'])) for a in S]; r.shuffle(F)
w('graph.tsv', ''.join('\t'.join(f) + '\n' for f in F))
D = {k: f'{k} 규정: {r.randint(2, 30)}일 전에 신청한다.' for k in ('휴가', '출장')}; w('docs.json', json.dumps(D, ensure_ascii=False)); ans('d', D)
J_ = lambda x: json.dumps({'route': x})
wconf([{'if': {'json': True, 'last': 'user', 'match': '관계|기대'}, 'say': J_('graph')}, {'if': {'json': True, 'last': 'user', 'match': '상태'}, 'say': J_('monitoring')}, {'if': {'json': True}, 'say': J_('docs')}])
''', files={'route.py': SK1})
b.nt('질문에 맞는 검색을 고르고, 못 찾으면 넘기기',
     SERVER + '\n\n`/srv/lab/route.py "질문"` 은 LLM 으로 질문을 분류합니다. 관계를 물으면 `graph`, 규정이나 절차를 물으면 `docs` 입니다. 그런데 지금은 분류를 무시하고 언제나 문단만 찾습니다. `TODO` 를 채우세요.\n\n'
     '- `route` 가 `graph` 면 `search_graph`, **그 밖의 모든 값**이면 `search_docs` 를 먼저 씁니다. 모델이 `monitoring` 같은 없는 이름을 답할 때도 있습니다.\n- 먼저 쓴 쪽이 아무것도 못 찾으면(빈 목록) 다른 쪽을 씁니다.\n- `used` 에는 실제로 쓴 쪽의 이름, `found` 에는 그 결과를 둡니다.\n\n'
     '해 볼 질문: `order 는 무엇에 기대나요`(graph), `휴가 규정 알려 주세요`(docs), `출장 관계 규정은?`(graph 로 잘못 분류되지만 docs 에 있음), `pay 상태 확인 방법`(엉뚱한 분류, graph 에 있음), `점심 메뉴는?`(어디에도 없음). `order 팀의 휴가 규정은?` 처럼 양쪽에 다 걸리는 질문은 분류를 따라야 합니다.\n\n'
     '파이썬 도움말: `if not found:` 는 빈 목록이면, `used, found = "graph", search_graph(question)` 은 두 변수에 한꺼번에 넣기.',
     '먼저 쓸 쪽과 다른 쪽을 정해 두면, 못 찾았을 때 다른 쪽을 한 번 더 부르기만 하면 됩니다.',
     SOL1, S1,
     [chk('질문에 맞는 쪽에서 찾는다', pychk('c1', r'''
F = [" ".join(x.split("\t")) for x in open(L + "/graph.tsv").read().splitlines()]; near = lambda n: [f for f in F if n in f.split()]
assert out("route.py", "order 는 무엇에 기대나요") == "\n".join(["[graph]"] + near("order")) and out("route.py", "휴가 규정 알려 주세요") == "[docs]\n" + J("d")["휴가"]
assert out("route.py", "휴가 간 사람의 서비스 order 와 관계 있는 것은?") == "\n".join(["[graph]"] + near("order")) and all(out("route.py", q) == "[docs]\n" + J("d")["휴가"] for q in ("order 팀의 휴가 규정은?", "order 팀의 휴가 상태는?"))''')),
      chk('분류가 틀리거나 엉뚱해도 다른 쪽에서 찾는다', pychk('c2', r'''
F = [" ".join(x.split("\t")) for x in open(L + "/graph.tsv").read().splitlines()]; near = lambda n: [f for f in F if n in f.split()]
assert out("route.py", "출장 관계 규정은?") == "[docs]\n" + J("d")["출장"] and out("route.py", "pay 상태 확인 방법") == "\n".join(["[graph]"] + near("pay")) and out("route.py", "휴가 신청 상태") == "[docs]\n" + J("d")["휴가"]
assert out("route.py", "점심 메뉴는?") == "찾지 못했습니다"'''))])

SK2, SOL2 = task('both.py', r'''
import json, sys
from openai import OpenAI

client = OpenAI()
facts = {tuple(line.split("\t")) for line in open("/srv/lab/graph.tsv").read().splitlines()}      # (주어, 관계, 목적어) 의 set
SYSTEM = "질문의 조건을 모두 {\"conditions\": [[관계, 목적어], ...]} JSON 으로 뽑는다. 관계는 owned_by, uses_db, depends_on 가운데 하나다."
r = client.chat.completions.create(model="etude-mini", temperature=0, response_format={"type": "json_object"},
                                   messages=[{"role": "system", "content": SYSTEM}, {"role": "user", "content": sys.argv[1]}])
conditions = json.loads(r.choices[0].message.content)["conditions"]
print("조건:", conditions)
services = {s for s, p, o in facts}
#[
#? TODO: 조건을 모두 만족하는 주어만 남겨 정렬해 found 에 둔다. 조건이 하나도 없으면 found 는 빈 목록이다
#= found = sorted(s for s, p, o in facts if [p, o] == conditions[0])
found = sorted(s for s in services if conditions and all((s, p, o) in facts for p, o in conditions))
#]
print(", ".join(found) or "없음")
''', '''cd /srv/lab
python3 both.py "commerce 팀이 맡고 order-db 를 쓰는 서비스는?"
python3 both.py "commerce 팀이 맡고 order-db 를 쓰고 pay 에 기대는 서비스는?"
python3 both.py "아무 서비스나 알려 줘"''', '문단 검색은 두 조건이 각각 다른 문서에 있으면 겹치는 답을 고르지 못한다. 그래프는 조건마다 찾은 결과의 교집합이 곧 답이다')
S2 = gsetup(r'''
N = [f'{a}-svc' for a in ('web', 'order', 'stock', 'user', 'mail', 'coupon', 'review', 'ship', 'search')]; r.shuffle(N); F = set()
for i, s in enumerate(N):       # 앞의 넷은 두 조건을 모두, 그 가운데 둘은 셋째 조건까지 만족한다. 뒤는 하나씩만
    c = i < 4 or i in (4, 5); d = i < 4 or i in (6, 7); p = i in (0, 1, 4, 8)
    F |= {(s, 'owned_by', 'commerce' if c else 'platform'), (s, 'uses_db', 'order-db' if d else 'user-db')} | ({(s, 'depends_on', 'pay-svc')} if p else set())
F = sorted(F); r.shuffle(F); w('graph.tsv', ''.join('\t'.join(f) + '\n' for f in F))
C = lambda *c: json.dumps({'conditions': list(c)}); a, d, p = ['owned_by', '{1}'], ['uses_db', '{2}'], ['depends_on', '{3}-svc']
wconf([{'if': {'json': True, 'last': 'user', 'match': r'(\w+) 팀이 맡고 ([\w-]+) 를 쓰고 (\w+) 에 기대는'}, 'say': C(a, d, p)}, {'if': {'json': True, 'last': 'user', 'match': r'(\w+) 팀이 맡고 ([\w-]+) 를 쓰는'}, 'say': C(a, d)}, {'if': {'json': True}, 'say': C()}])
ans('n', [sorted(N[:4]), sorted(N[:2])])
''', files={'both.py': SK2})
b.nt('조건이 둘 이상인 질문 풀기',
     SERVER + '\n\n"commerce 팀이 맡고 order-db 를 쓰는 서비스는?" 은 조건이 두 개입니다. `/srv/lab/both.py` 는 LLM 으로 조건을 `[["owned_by", "commerce"], ["uses_db", "order-db"]]` 처럼 뽑는 데까지 되어 있지만, 첫 조건만 보고 답합니다.\n\n'
     '`TODO` 를 고쳐 **모든** 조건을 만족하는 서비스만 이름 순으로 `found` 에 두세요. 조건이 세 개일 수도 있습니다. 조건이 하나도 없으면 빈 목록이어야 합니다(지금은 예외로 죽습니다).\n\n'
     '`facts` 는 `(주어, 관계, 목적어)` 튜플의 set 이라 `(s, p, o) in facts` 로 사실이 있는지 바로 알 수 있습니다. `services` 는 모든 주어입니다.\n\n'
     '해 볼 질문: `commerce 팀이 맡고 order-db 를 쓰는 서비스는?`, `commerce 팀이 맡고 order-db 를 쓰고 pay 에 기대는 서비스는?`, `아무 서비스나 알려 줘`(조건 없음).\n\n'
     '파이썬 도움말: `all(조건 for p, o in conditions)` 은 모두 참일 때만 참. 빈 목록이면 언제나 참이 되니 조심하세요.',
     '서비스마다 "모든 조건의 사실이 facts 에 있나" 를 묻습니다. 조건이 없을 때를 따로 막으세요.',
     SOL2, S2,
     [chk('두 조건을 모두 만족하는 서비스만 답한다', pychk('c1', 'assert out("both.py", "commerce 팀이 맡고 order-db 를 쓰는 서비스는?").split("\\n")[-1] == ", ".join(J("n")[0])')),
      chk('조건이 셋이어도, 없어도 맞다', pychk('c2', r'''
g = lambda q: out("both.py", q).split("\n")[-1]
assert g("commerce 팀이 맡고 order-db 를 쓰고 pay 에 기대는 서비스는?") == ", ".join(J("n")[1]) and g("growth 팀이 맡고 order-db 를 쓰는 서비스는?") == "없음" and g("아무 서비스나 알려 줘") == "없음"'''))])

SK3, SOL3 = task('verify.py', r'''
import json, sys
from openai import OpenAI

client = OpenAI()
facts = {tuple(line.split("\t")) for line in open("/srv/lab/graph.tsv").read().splitlines()}      # (주어, 관계, 목적어) 의 set
context = "\n".join(" ".join(f) for f in sorted(facts))
SYSTEM = "자료의 사실만으로 답한다. {\"sentences\": [{\"text\": 문장, \"facts\": [[주어, 관계, 목적어], ...]}, ...]} JSON 으로, 문장마다 근거로 쓴 사실을 적는다.\n자료:\n"
r = client.chat.completions.create(model="etude-mini", temperature=0, response_format={"type": "json_object"},
                                   messages=[{"role": "system", "content": SYSTEM + context}, {"role": "user", "content": sys.argv[1]}])
sentences = json.loads(r.choices[0].message.content)["sentences"]
good, bad = [], []
for x in sentences:
    #[
    #? TODO: 문장의 근거가 하나 이상 있고 모두 facts 에 있으면 good 에, 아니면 bad 에 x["text"] 를 더한다
    #= good.append(x["text"])
    ok = len(x["facts"]) > 0 and all(tuple(f) in facts for f in x["facts"])
    (good if ok else bad).append(x["text"])
    #]
print(" ".join(good) if good else "그래프에서 확인된 답이 없습니다.")
for t in bad:
    print("뺀 문장:", t, file=sys.stderr)
''', '''cd /srv/lab
python3 verify.py "order 를 설명해 줘"
python3 verify.py "pay 를 설명해 줘"''', '모델이 "근거" 라고 적은 것도 지어낼 수 있다. 근거를 그래프와 견주는 일은 코드가 한다. 다만 근거가 맞아도 문장이 그 근거를 잘못 풀어 쓸 수 있어, 사람이 보는 표본 검사도 필요하다')
S3 = gsetup(r'''
t, t2 = r.sample(['commerce', 'platform', 'growth'], 2); d, d2 = r.sample(['order-db', 'user-db', 'log-db'], 2); b_, b2 = r.sample(['pay', 'stock', 'mail'], 2)
F = [('order', 'owned_by', t), ('order', 'uses_db', d), ('order', 'depends_on', b_), ('pay', 'owned_by', t2)]; r.shuffle(F); w('graph.tsv', ''.join('\t'.join(f) + '\n' for f in F))
X = [(f'order 는 {t} 팀이 맡는다.', [['order', 'owned_by', t]]), (f'order 는 {d} 를 쓰고 {b_} 에 기댄다.', [['order', 'uses_db', d], ['order', 'depends_on', b_]]),
     (f'order 는 {b2} 에도 기댄다.', [['order', 'depends_on', b2]]), (f'{d} 는 order 에 기댄다.', [[d, 'uses_db', 'order']]), (f'{t} 팀은 {d2} 도 쓴다.', [['order', 'owned_by', t], ['order', 'uses_db', d2]]), ('order 는 가장 중요한 서비스다.', [])]
r.shuffle(X); Y = [('pay 는 아주 빠르다.', []), (f'pay 는 {t} 팀이 맡는다.', [['pay', 'owned_by', t]])]
J_ = lambda X: json.dumps({'sentences': [{'text': a, 'facts': f} for a, f in X]}, ensure_ascii=False); S_ = {tuple(f) for f in F}
wconf([{'if': {'json': True, 'last': 'user', 'match': '^order'}, 'say': J_(X)}, {'if': {'json': True, 'last': 'user', 'match': '^pay'}, 'say': J_(Y)}])
ans('g', ' '.join(a for a, f in X if f and all(tuple(z) in S_ for z in f)))
''', files={'verify.py': SK3})
b.nt('답에 쓴 사실이 그래프에 있는지 확인하기',
     SERVER + '\n\n`/srv/lab/verify.py "order 를 설명해 줘"` 는 그래프의 사실을 자료로 주고, 문장마다 근거로 쓴 사실을 함께 적게 합니다. 그런데 이 모델은 자료에 없는 관계를 지어내거나, 방향을 뒤집거나, 근거 없이 말하기도 합니다. 지금은 모든 문장이 그대로 나갑니다.\n\n'
     '`TODO` 를 채워 **근거가 하나 이상 있고, 그 근거가 모두 그래프(`facts`)에 있는** 문장만 `good` 에 넣으세요. 나머지는 `bad` 에 넣습니다(표준 오류로 찍힘). 남은 문장이 없으면 `그래프에서 확인된 답이 없습니다.` 가 나옵니다("pay 를 설명해 줘" 로 해 보세요).\n\n'
     '문장 하나는 `{"text": "…", "facts": [["order", "owned_by", "commerce"]]}` 꼴의 사전입니다.\n\n'
     '파이썬 도움말: JSON 에서 온 사실은 목록이라 `tuple(f)` 로 바꿔야 `facts` 에서 찾을 수 있습니다. `all(조건 for f in 목록)` 은 모두 참일 때만 참이고, 목록이 비어도 참입니다.',
     '근거가 두 개인데 하나만 맞는 문장, 근거가 빈 문장을 놓치지 마세요.',
     SOL3, S3,
     [chk('근거가 그래프에 있는 문장만 나온다', pychk('c1', 'assert out("verify.py", "order 를 설명해 줘") == A("g")')),
      chk('확인된 문장이 없으면 그렇게 말한다', pychk('c2', 'p = run("verify.py", "pay 를 설명해 줘"); assert p.stdout.strip() == "그래프에서 확인된 답이 없습니다." and p.stderr.count("뺀 문장:") == 2'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    3: '''# 고른 쪽을 먼저 쓰고, 빈 결과일 때만 다른 쪽을 쓴다
```edit /srv/lab/route.py
 route = json.loads(r.choices[0].message.content).get("route")
-# TODO: route 가 "graph" 면 search_graph 를, 그 밖의 값이면 모두 search_docs 를 먼저 쓴다(first).
-#       먼저 쓴 쪽이 빈 목록이면 다른 쪽을 쓴다. used 에는 실제로 쓴 쪽의 이름("graph" 나 "docs"), found 에는 그 결과를 둔다
-used, found = "docs", search_docs(question)
+search = {"graph": search_graph, "docs": search_docs}
+first = "graph" if route == "graph" else "docs"
+other = "docs" if first == "graph" else "graph"
+used, found = first, search[first](question)
+if not found:
+    used, found = other, search[other](question)
 if not found:
```

cd /srv/lab
for q in "order 는 무엇에 기대나요" "휴가 규정 알려 주세요" "출장 관계 규정은?" "pay 상태 확인 방법" "점심 메뉴는?"; do echo "== $q"; python3 route.py "$q"; done

# 분류는 틀릴 수 있다. 엉뚱한 값이 오면 기본 길로 보내고, 못 찾으면 다른 길을 한 번 더 보면 분류 하나의 실수로 답이 끊기지 않는다''',
    4: '''# 주어마다 모든 조건이 사실에 있는지 본다. all 은 빈 목록에도 참이라 조건이 있는지 먼저 확인한다
```edit /srv/lab/both.py
 services = {s for s, p, o in facts}
-# TODO: 조건을 모두 만족하는 주어만 남겨 정렬해 found 에 둔다. 조건이 하나도 없으면 found 는 빈 목록이다
-found = sorted(s for s, p, o in facts if [p, o] == conditions[0])
+found = sorted(s for s in services if conditions and all((s, p, o) in facts for p, o in conditions))
 print(", ".join(found) or "없음")
```

cd /srv/lab
python3 both.py "commerce 팀이 맡고 order-db 를 쓰는 서비스는?"
python3 both.py "commerce 팀이 맡고 order-db 를 쓰고 pay 에 기대는 서비스는?"
python3 both.py "아무 서비스나 알려 줘"

# 문단 검색은 두 조건이 각각 다른 문서에 있으면 겹치는 답을 고르지 못한다. 그래프는 조건마다 찾은 결과의 교집합이 곧 답이다''',
    5: '''# 근거가 하나도 없는 문장도 걸러야 한다. all 만 쓰면 빈 근거가 통과한다
```edit /srv/lab/verify.py
 for x in sentences:
-    # TODO: 문장의 근거가 하나 이상 있고 모두 facts 에 있으면 good 에, 아니면 bad 에 x["text"] 를 더한다
-    good.append(x["text"])
+    ok = len(x["facts"]) > 0 and all(tuple(f) in facts for f in x["facts"])
+    (good if ok else bad).append(x["text"])
 print(" ".join(good) if good else "그래프에서 확인된 답이 없습니다.")
```

cd /srv/lab
python3 verify.py "order 를 설명해 줘"
python3 verify.py "pay 를 설명해 줘"

# 모델이 "근거" 라고 적은 것도 지어낼 수 있다. 근거를 그래프와 견주는 일은 코드가 한다. 다만 근거가 맞아도 문장이 그 근거를 잘못 풀어 쓸 수 있어, 사람이 보는 표본 검사도 필요하다''',
})

if __name__ == '__main__':
    preview(b)
