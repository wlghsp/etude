import sys, os, json; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import L, LOG, SERVER, put, conf, setup, logq
import importlib.util
_spec = importlib.util.spec_from_file_location('set1564', os.path.join(os.path.dirname(__file__), 'set1564.py'))
_m = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_m)
MAKE_GRAPH = _m.MAKE_GRAPH
# 세트 1566: AI 단원 168(GraphRAG) 첫 세트. 객관식 4 + 빈칸 1 + 순서 1 + 실습 2.
# 근거: 명세 docs/specs/spec_ai_category.md. 그래프는 1564 의 무작위 서비스 그래프(graph.tsv, types.tsv). 답은 가짜 서버의 rag 규칙
# (자료 줄 "[출처] 문장" 가운데 질문과 특징이 가장 많이 겹치는 문장을 출처와 함께 답함)으로 낸다. 채점 기준은 /var/tmp/.lab_ref2.py 가
# 이미지의 fake_llm 을 import 해 같은 규칙으로 계산한다(서버를 부르지 않는다).
# 실습 1 은 local search(질문 속 개체 → 이웃 사실 → 출처 단 문장), 실습 2 는 경로를 문장으로 만들어 문단 검색이 못 하는 여러 단계 질문에 답하기.
# 겹침: 1556~1557 은 문단 RAG, 1564~1565 는 그래프 만들기·질의. 1567 은 벡터로 들어가 그래프로 넓히기, 바뀐 사실 고르기, 팀 요약(global).

GR_DOCS = [{"title": "From Local to Global: A Graph RAG Approach (Microsoft Research 논문)", "url": "https://arxiv.org/abs/2404.16130"},
           {"title": "Microsoft Research 블로그: GraphRAG", "url": "https://www.microsoft.com/en-us/research/blog/graphrag-new-tool-for-complex-data-discovery-now-on-github/"}]

b = SetBuilder(1566, 'GraphRAG 1: 그래프에서 자료 찾기, 경로를 근거로 답하기',
               '문단 검색 대신 지식 그래프에서 자료를 찾아 LLM 에 주는 GraphRAG 를 다룹니다. 퀴즈로 local search 흐름, 출처 달기, 커뮤니티 요약(global search), 이웃을 넓힐 때의 문제를 짚고, '
               '질문 속 개체의 이웃 사실을 출처 단 문장으로 바꿔 답을 받은 뒤, 문단 검색으로는 답이 안 나오는 "두 서비스가 어떻게 이어지나" 를 그래프 경로로 답합니다.',
               'linux-ai', 'AI', 168, 90, '🧭', GR_DOCS, 1566)
b.use_case = '"이 서비스는 누가 맡고 무엇에 기대나", "두 서비스는 어떻게 이어지나" 처럼 여러 문서에 흩어진 관계를 묻는 사내 질문에, 출처를 단 근거로 답하는 챗봇을 만들 수 있어요.'

b.choice('local search 흐름',
         'GraphRAG 의 local search 는 질문에 쓸 자료를 어떻게 모으나요?',
         '질문에 나온 "그것" 에서 출발합니다.',
         ['질문 속 개체를 찾아 그 이웃 사실을 모은다', '문서를 같은 길이로 잘라 비슷한 조각만 고른다', '그래프 전체 사실을 빠짐없이 다 프롬프트에 넣는다', '질문을 여러 말로 바꿔 검색을 여러 번 돌린다'], 0,
         'local search 는 질문에 나온 개체(예: payment-svc)를 그래프에서 찾고(이름 일치나 개체 설명과의 임베딩 유사도로), 그 개체와 이어진 사실(간선)과 관련 글을 모아 자료로 줍니다. '
         '문단 조각을 고르는 것은 보통의 벡터 RAG 이고, 그래프 전체를 다 넣으면 컨텍스트 한도를 넘습니다.')
b.choice('사실에 출처 달기',
         '그래프 사실을 자료로 줄 때 "[wiki-12] payment-svc 의 담당 팀은 commerce-team 이다" 처럼 출처를 함께 붙이는 까닭은?',
         '답을 받은 사람이 무엇을 확인하고 싶을까요?',
         ['답의 근거 문서를 보여 주고 확인하게 하려고', '출처가 있으면 모델이 토큰을 덜 쓰게 되어서', '그래프 DB 가 출처 없는 사실은 못 읽어서', '출처를 붙여야 간선 방향이 정해져서'], 0,
         '그래프 사실은 문서에서 뽑은 것이라 틀리거나 낡았을 수 있습니다. 사실마다 뽑은 문서를 남겨 두면 답에 출처를 달아 사람이 원문을 확인할 수 있고, 틀린 사실을 어느 문서가 만들었는지도 찾을 수 있습니다.')
b.choice('global search 가 맞는 질문',
         'GraphRAG 의 global search(커뮤니티 요약을 모아 답하기)가 특히 맞는 질문은?',
         '특정 개체 하나가 아니라 자료 전체를 내려다봐야 하는 질문입니다.',
         ['사내 시스템 전체의 주요 위험이 무엇인가', 'payment-svc 의 담당 팀은 어디인가', 'order-db 를 바로 쓰는 서비스는 무엇인가', 'web-gw 는 어떤 서비스를 부르는가'], 0,
         'global search 는 그래프를 묶음(커뮤니티)으로 나눠 묶음마다 미리 요약을 만들어 두고, 전체를 묻는 질문에 그 요약들을 모아 답합니다(논문 "From Local to Global"). '
         '특정 개체에 대한 질문은 그 개체의 이웃만 보면 되는 local search 가 맞습니다.')
b.choice('이웃을 넓힐 때 생기는 문제',
         '자료를 더 모으려고 이웃을 1단계에서 3단계로 넓혔습니다. 흔히 생기는 문제는?',
         '단계마다 이웃 수가 곱으로 늘어납니다.',
         ['사실이 크게 늘어 상관없는 것이 섞인다', '간선 방향이 바뀌어 답이 반대로 나온다', '출처가 지워져 인용을 할 수 없게 된다', '그래프에 고리가 생겨 저장이 안 된다'], 0,
         '한 단계 넓힐 때마다 사실 수가 곱으로 늘어 컨텍스트 한도를 넘거나, 질문과 상관없는 사실이 섞여 모델이 엉뚱한 것을 근거로 답하기 쉽습니다. '
         '그래서 관계 종류로 거르거나, 질문과의 관련도로 순위를 매겨 일부만 넣습니다.')
b.fill('개체의 이웃 사실 꺼내기 (Cypher)',
       'Cypher 로 payment-svc 와 이어진 모든 사실(방향 상관없이)을 관계 이름과 함께 꺼냅니다. 빈칸을 채우세요.',
       '방향 화살표가 없는 간선 패턴과, 관계 종류 이름을 돌려주는 함수입니다.',
       "MATCH (s {name: 'payment-svc'}){0}(n)\nRETURN s.name, {1}, n.name",
       ['-[r]-', 'type(r)', '-[r]->', 'label(r)', '=[r]=', 'kind(r)'], [0, 1],
       '`-[r]-` 는 방향을 따지지 않고 이어진 간선을 모두 찾습니다(`-[r]->` 는 나가는 쪽만). `type(r)` 은 관계 종류 이름(예: DEPENDS_ON)을 돌려줍니다. '
       'local search 는 이렇게 꺼낸 사실을 문장으로 바꿔 자료로 줍니다.')
b.order('GraphRAG local search 로 답하기',
        'GraphRAG local search 로 질문에 답하는 순서를 놓으세요.',
        '찾을 개체부터 정해야 그래프 어디를 볼지 압니다.',
        ['개체와 이어진 사실을 그래프에서 모은다',
         '질문에 나온 개체를 그래프에서 찾는다',
         '자료와 질문을 함께 LLM 에 보내 답을 받는다',
         '사실을 출처 단 문장으로 바꿔 자료로 만든다'],
        [1, 0, 3, 2],
        '개체 찾기 → 이웃 사실 모으기 → 출처 단 문장으로 바꾸기 → LLM 에 자료와 질문을 보내기. 모델은 그래프를 직접 읽지 못하므로 사실을 글로 바꿔 줍니다.')

# ---- 공통: 출처 달린 그래프, 사내 위키 몇 줄, 채점 기준
TEMPLATE = {'depends_on': '{s} 는 {o} 에 기댄다', 'uses_db': '{s} 는 {o} 를 쓴다', 'owned_by': '{s} 의 담당 팀은 {o} 이다'}
WIKI_SVC = ['[wiki-1] web-gw 는 외부 요청을 받아 내부 서비스로 보낸다.',
            '[wiki-2] payment-svc 는 결제 승인을 처리한다.',
            '[wiki-3] order-svc 는 주문을 만들고 order-db 에 저장한다.',
            '[wiki-4] 서비스 사이 호출은 사내 망 안에서만 이어진다.']
ADD_SRC = r'''python3 - <<'PY'
import random
r = random.Random()
rows = [l.rstrip('\n').split('\t') for l in open('/srv/lab/graph.tsv') if l.strip()]
open('/srv/lab/kg.tsv', 'w').write(''.join('\t'.join(t + ['wiki-%d' % r.randint(10, 99)]) + '\n' for t in rows))
PY
'''
REF2 = r'''import sys, json
from collections import deque
sys.path.insert(0, '/opt/etude-ai')
import fake_llm
TEMPLATE = ''' + repr(TEMPLATE) + r'''
names = [l.split('\t')[0] for l in open('/srv/lab/types.tsv') if l.strip()]
def ground(lines, q):
    br = fake_llm.Brain.__new__(fake_llm.Brain)
    br.conf = {'synonyms': []}
    return br.ground([{'role': 'system', 'content': '\n'.join(lines)}, {'role': 'user', 'content': q}], {'min_overlap': 2})
def local(q):
    found = [n for n in names if n in q]
    kg = [l.rstrip('\n').split('\t') for l in open('/srv/lab/kg.tsv') if l.strip()]
    return sorted({'[%s] ' % src + TEMPLATE[p].format(s=s, o=o) for s, p, o, src in kg if s in found or o in found})
def last_ctx():
    recs = [json.loads(l) for l in open('/var/log/etude-ai/requests.jsonl') if l.strip()]
    recs = [x for x in recs if x.get('path') == '/v1/chat/completions' and x.get('status') == 200]
    return sorted({ln for m in recs[-1]['messages'] if m['role'] == 'system' for ln in m['content'].split('\n') if ln.startswith('[')})
def dist_from(a):
    dep = {}
    for l in open('/srv/lab/graph.tsv'):
        s, p, o = l.rstrip('\n').split('\t')
        if p == 'depends_on':
            dep.setdefault(s, []).append(o)
    d, q = {a: 0}, deque([a])
    while q:
        x = q.popleft()
        for n in dep.get(x, []):
            if n not in d:
                d[n] = d[x] + 1; q.append(n)
    return dep, d
cmd = sys.argv[1]
if cmd == 'local':
    print(ground(local(sys.argv[2]), sys.argv[2]))
elif cmd == 'localctx':
    sys.exit(0 if last_ctx() == local(sys.argv[2]) else 1)
elif cmd == 'pathans':
    a, z, got = sys.argv[2], sys.argv[3], sys.argv[4].strip()
    dep, d = dist_from(a)
    if z not in d:
        sys.exit(0 if got == '%s 에서 %s 로 이어지는 의존 경로는 없다 [graph]' % (a, z) else 1)
    tail = ' 경로로 이어진다 [graph]'
    if not got.endswith(tail):
        sys.exit(1)
    p = [x.strip() for x in got[:-len(tail)].split('->')]
    ok = p[0] == a and p[-1] == z and len(p) - 1 == d[z] and all(p[i + 1] in dep.get(p[i], []) for i in range(len(p) - 1))
    sys.exit(0 if ok else 1)
'''
MAKE_KG = MAKE_GRAPH + '\n' + ADD_SRC + put('/var/tmp/.lab_ref2.py', REF2)
RAG_CONF = conf([{'if': {'last': 'user'}, 'rag': {'min_overlap': 2}}])

# ---- 실습 1: local search
LOCAL = '''import sys
from openai import OpenAI

client = OpenAI()
question = sys.argv[1]
names = [line.split('\\t')[0] for line in open('/srv/lab/types.tsv')]      # 그래프의 모든 개체 이름
kg = [line.rstrip('\\n').split('\\t') for line in open('/srv/lab/kg.tsv')]   # [주어, 관계, 목적어, 출처]
TEMPLATE = {'depends_on': '{s} 는 {o} 에 기댄다', 'uses_db': '{s} 는 {o} 를 쓴다', 'owned_by': '{s} 의 담당 팀은 {o} 이다'}

# TODO 1: names 가운데 question 안에 그대로 들어 있는 이름을 모두 found 에 모은다
found = []

# TODO 2: found 의 개체가 주어나 목적어인 사실마다 "[출처] 문장" 줄을 만든다.
#         문장은 TEMPLATE[관계].format(s=주어, o=목적어). 같은 줄은 한 번만, 정렬해서 lines 에 둔다
lines = []

system = "아래 자료만 근거로 답하라. 자료에 없으면 모른다고 답하라.\\n" + "\\n".join(lines)
resp = client.chat.completions.create(model="etude-mini", messages=[
    {"role": "system", "content": system}, {"role": "user", "content": question}])
print(resp.choices[0].message.content)
'''
S1 = setup(RAG_CONF, MAKE_KG, files={f'{L}/local.py': LOCAL})
Q1, Q1B = 'payment-svc 의 담당 팀은 어디인가요?', 'billing-svc 의 담당 팀은 어디인가요?'
RUN = lambda f, q: f'"$(cd {L} && timeout 20 python3 {f} "{q}" 2>/dev/null)"'
b.nt('질문 속 개체의 이웃 사실로 답하기 (local search)',
     SERVER + ' 이 문제의 서버는 자료 줄(`[출처] 문장`) 가운데 질문과 말이 가장 많이 겹치는 문장을 출처와 함께 답하고, 자료가 없거나 겹침이 적으면 "자료에서 찾을 수 없습니다." 라고 답합니다.\n\n'
     '`/srv/lab/kg.tsv` 는 사내 서비스 지식 그래프입니다(한 줄에 `주어<TAB>관계<TAB>목적어<TAB>출처`, 출처는 사실을 뽑은 위키 문서). 개체 이름 목록은 `/srv/lab/types.tsv` 의 첫 칸입니다. 그래프는 문제를 열 때마다 새로 만들어집니다.\n\n'
     '`/srv/lab/local.py "질문"` 이 local search 로 답하게 두 `TODO` 를 채우세요.\n'
     '1. 질문에 그대로 들어 있는 개체 이름을 모두 찾습니다.\n'
     '2. 그 개체가 주어나 목적어인 사실을 `[출처] 문장` 줄로 바꿉니다(문장은 코드의 `TEMPLATE`). 같은 줄은 한 번만, 정렬합니다. 이 줄들이 system 메시지의 자료가 됩니다(이미 되어 있음).\n\n'
     '예: `python3 /srv/lab/local.py "' + Q1 + '"`. 그래프에 없는 개체를 물으면(`billing-svc`) 자료가 비어 "자료에서 찾을 수 없습니다." 가 나와야 합니다.',
     '이름 찾기: [n for n in names if n in question]. 줄 만들기: "[%s] %s" % (출처, TEMPLATE[p].format(s=s, o=o)). 중복 빼고 정렬: sorted(set(목록)).',
     r'''python3 - <<'EOF'
p = '/srv/lab/local.py'
s = open(p).read()
s = s.replace("""found = []
""", """found = [n for n in names if n in question]
""")
s = s.replace("""lines = []
""", """lines = sorted({"[%s] %s" % (src, TEMPLATE[rel].format(s=a, o=c)) for a, rel, c, src in kg if a in found or c in found})
""")
open(p, 'w').write(s)
EOF
python3 /srv/lab/local.py "payment-svc 의 담당 팀은 어디인가요?"
python3 /srv/lab/local.py "billing-svc 의 담당 팀은 어디인가요?"

# GraphRAG local search: 질문 속 개체 → 이웃 사실 → 출처 단 문장 → LLM. 출처가 있으니 답의 근거를 확인할 수 있다''',
     S1,
     [chk('payment-svc 담당 팀을 출처와 함께 답한다', f'[ {RUN("local.py", Q1)} = "$(python3 /var/tmp/.lab_ref2.py local "{Q1}")" ]'),
      chk('자료로 그 개체의 이웃 사실만 정확히 보냈다', f'{RUN("local.py", Q1)} >/dev/null; python3 /var/tmp/.lab_ref2.py localctx "{Q1}"'),
      chk('그래프에 없는 개체는 지어내지 않는다', f'[ {RUN("local.py", Q1B)} = "자료에서 찾을 수 없습니다." ] && ' + logq('any(.[]; .path == "/v1/chat/completions" and .status == 200)'))])

# ---- 실습 2: 경로를 근거로 여러 단계 질문에 답하기
PATHRAG = '''import sys
from collections import deque
from openai import OpenAI

client = OpenAI()
question = sys.argv[1]
names = [line.split('\\t')[0] for line in open('/srv/lab/types.tsv')]
wiki = [line.rstrip('\\n') for line in open('/srv/lab/wiki.txt') if line.strip()]   # 문단 검색으로 찾은 위키 줄(이미 되어 있다고 치자)
edges = {}
for line in open('/srv/lab/graph.tsv'):
    s, p, o = line.rstrip('\\n').split('\\t')
    if p == 'depends_on':
        edges.setdefault(s, []).append(o)


def shortest(a, z):
    """a 에서 depends_on 만 따라 z 로 가는 가장 짧은 경로(이름 목록). 없으면 None."""
    prev, q = {a: None}, deque([a])
    while q:
        x = q.popleft()
        for n in edges.get(x, []):
            if n not in prev:
                prev[n] = x
                q.append(n)
    if z not in prev:
        return None
    path = [z]
    while prev[path[-1]] is not None:
        path.append(prev[path[-1]])
    return path[::-1]


lines = list(wiki)
# TODO: 질문에 나온 개체 이름 두 개를 질문에 나온 순서대로 a, z 로 정하고(question.find(이름) 이 작은 쪽이 a),
#       경로가 있으면 "[graph] a -> ... -> z 경로로 이어진다",
#       없으면 "[graph] a 에서 z 로 이어지는 의존 경로는 없다" 줄을 lines 에 더한다

system = "아래 자료만 근거로 답하라.\\n" + "\\n".join(lines)
resp = client.chat.completions.create(model="etude-mini", messages=[
    {"role": "system", "content": system}, {"role": "user", "content": question}])
print(resp.choices[0].message.content)
'''
S2 = setup(RAG_CONF, MAKE_KG, files={f'{L}/pathrag.py': PATHRAG, f'{L}/wiki.txt': '\n'.join(WIKI_SVC) + '\n'})
Q2 = lambda a, z: f'{a} 와 {z} 는 어떻게 이어지나요?'
PATH_OK = lambda a, z: f'python3 /var/tmp/.lab_ref2.py pathans {a} {z} {RUN("pathrag.py", Q2(a, z))}'
b.nt('문단 검색이 못 하는 질문을 그래프 경로로 답하기',
     SERVER + ' 서버는 앞 문제처럼 자료 줄 가운데 질문과 말이 가장 많이 겹치는 문장을 답합니다.\n\n'
     '`/srv/lab/pathrag.py "질문"` 은 위키 문단(`/srv/lab/wiki.txt`)만 자료로 줍니다. 먼저 `python3 /srv/lab/pathrag.py "' + Q2('web-gw', 'payment-svc') + '"` 를 돌려 보세요. '
     '두 서비스의 관계는 한 문단에 적혀 있지 않아, 말만 겹치는 엉뚱한 문단이 답으로 나옵니다.\n\n'
     '`TODO` 를 채워 그래프 경로를 자료 한 줄로 더하세요(`/srv/lab/graph.tsv`, 경로 찾기 `shortest(a, z)` 는 이미 있습니다).\n'
     '- 질문에 나온 개체 이름 두 개를 질문에 나온 순서대로 `a`, `z` 로 정합니다.\n'
     '- 경로가 있으면 `[graph] web-gw -> order-svc -> payment-svc 경로로 이어진다` 꼴(화살표 앞뒤 빈칸 하나), 없으면 `[graph] a 에서 z 로 이어지는 의존 경로는 없다` 줄을 자료에 더합니다.',
     '이름을 질문 속 위치 순으로: sorted([n for n in names if n in question], key=question.find). 경로 글: " -> ".join(path).',
     r'''python3 - <<'EOF'
p = '/srv/lab/pathrag.py'
s = open(p).read()
s = s.replace("""#       없으면 "[graph] a 에서 z 로 이어지는 의존 경로는 없다" 줄을 lines 에 더한다
""", """#       없으면 "[graph] a 에서 z 로 이어지는 의존 경로는 없다" 줄을 lines 에 더한다
a, z = sorted([n for n in names if n in question], key=question.find)[:2]
path = shortest(a, z)
if path:
    lines.append("[graph] " + " -> ".join(path) + " 경로로 이어진다")
else:
    lines.append(f"[graph] {a} 에서 {z} 로 이어지는 의존 경로는 없다")
""")
open(p, 'w').write(s)
EOF
python3 /srv/lab/pathrag.py "web-gw 와 payment-svc 는 어떻게 이어지나요?"
python3 /srv/lab/pathrag.py "payment-svc 와 web-gw 는 어떻게 이어지나요?"

# 여러 단계 관계는 문단 어디에도 한 번에 적혀 있지 않다. 그래프로 경로를 찾아 한 문장으로 주면 모델이 근거로 쓸 수 있다''',
     S2,
     [chk('web-gw 와 payment-svc 를 그래프 경로로 답한다', PATH_OK('web-gw', 'payment-svc')),
      chk('경로가 없으면 없다고 답한다', PATH_OK('payment-svc', 'web-gw')),
      chk('다른 두 서비스도 경로로 답한다', PATH_OK('web-gw', 'notify-svc') + ' && ' + PATH_OK('stock-svc', 'order-svc'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    7: '''# 질문 글에 이름이 그대로 들어 있는지 본다
```edit /srv/lab/local.py
 # TODO 1: names 가운데 question 안에 그대로 들어 있는 이름을 모두 found 에 모은다
-found = []
+found = [n for n in names if n in question]
 
```

# 그 이름이 주어나 목적어인 사실을 문장으로 바꾼다. 중괄호 { } 가 같은 줄을 하나로 만든다
```edit /srv/lab/local.py
 #         문장은 TEMPLATE[관계].format(s=주어, o=목적어). 같은 줄은 한 번만, 정렬해서 lines 에 둔다
-lines = []
+lines = sorted({"[%s] %s" % (src, TEMPLATE[rel].format(s=a, o=c)) for a, rel, c, src in kg if a in found or c in found})
 
```

python3 /srv/lab/local.py "payment-svc 의 담당 팀은 어디인가요?"
python3 /srv/lab/local.py "billing-svc 의 담당 팀은 어디인가요?"

# GraphRAG local search: 질문 속 개체 → 이웃 사실 → 출처 단 문장 → LLM. 출처가 있으니 답의 근거를 확인할 수 있다''',
    8: '''# 질문에 먼저 나온 이름이 출발, 다음이 도착이다. 길이 없다는 것도 자료로 넣어야 지어내지 않는다
```edit /srv/lab/pathrag.py
 #       없으면 "[graph] a 에서 z 로 이어지는 의존 경로는 없다" 줄을 lines 에 더한다
+a, z = sorted([n for n in names if n in question], key=question.find)[:2]
+path = shortest(a, z)
+if path:
+    lines.append("[graph] " + " -> ".join(path) + " 경로로 이어진다")
+else:
+    lines.append(f"[graph] {a} 에서 {z} 로 이어지는 의존 경로는 없다")
 
```

python3 /srv/lab/pathrag.py "web-gw 와 payment-svc 는 어떻게 이어지나요?"
python3 /srv/lab/pathrag.py "payment-svc 와 web-gw 는 어떻게 이어지나요?"

# 여러 단계 관계는 문단 어디에도 한 번에 적혀 있지 않다. 그래프로 경로를 찾아 한 문장으로 주면 모델이 근거로 쓸 수 있다''',
})
