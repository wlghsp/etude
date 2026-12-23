import sys, os, json; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import L, LOG, SERVER, put, conf, setup, logq, top_ids
import importlib.util
_spec = importlib.util.spec_from_file_location('set1566', os.path.join(os.path.dirname(__file__), 'set1566.py'))
_m = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_m)
MAKE_KG, RAG_CONF, GR_DOCS, WIKI_SVC, TEMPLATE, RUN = _m.MAKE_KG, _m.RAG_CONF, _m.GR_DOCS, _m.WIKI_SVC, _m.TEMPLATE, _m.RUN
# 세트 1567: AI 단원 168(GraphRAG) 실습 세트. 실습 3.
# 1566 의 무작위 출처 그래프(kg.tsv)·위키·채점 기준(/var/tmp/.lab_ref2.py)을 쓰고, 이 세트의 기준은 /var/tmp/.lab_ref3.py.
# 실습: 벡터 검색으로 들어가 그래프로 한 단계 넓히기(질문에 개체 이름이 없을 때), 바뀐 사실(담당 팀 변경)은 최신 것만 자료로, 팀별 요약으로 묶음 질문(global search 흉내).

b = SetBuilder(1567, 'GraphRAG 2 (실습): 벡터로 들어가 그래프로 넓히기, 바뀐 사실 고르기, 팀별 요약',
               'GraphRAG 를 실제로 쓸 때 부딪히는 세 가지를 풉니다. 질문에 개체 이름이 없을 때 벡터 검색으로 문단을 찾고 그 문단의 개체에서 그래프로 넓히고, '
               '담당 팀이 바뀌어 옛 사실과 새 사실이 함께 있을 때 최신 것만 자료로 주고, 팀(묶음)마다 요약을 만들어 묶음 단위 질문에 답합니다.',
               'linux-ai', 'AI', 168, 91, '🧭', GR_DOCS, 1567)
b.use_case = '"결제 처리하는 곳 담당이 누구야?" 처럼 이름 없이 묻는 질문, 조직 개편으로 바뀐 담당, 팀 단위 질문에도 낡은 사실 없이 답하는 사내 GraphRAG 를 만들 수 있어요.'

# ---- 실습 1: 벡터 검색으로 들어가 그래프로 넓히기
HQ1, HQ2 = '결제 승인을 처리하는 서비스의 담당 팀은 어디인가요?', '주문을 만들고 저장하는 서비스의 담당 팀은 어디인가요?'
assert top_ids(HQ1, [(l, l) for l in WIKI_SVC], k=1) == [WIKI_SVC[1]] and top_ids(HQ2, [(l, l) for l in WIKI_SVC], k=1) == [WIKI_SVC[2]]
_body = [l.split('] ', 1)[1] for l in WIKI_SVC]
assert top_ids(HQ1, list(zip(WIKI_SVC, _body)), k=1) == [WIKI_SVC[1]] and top_ids(HQ2, list(zip(WIKI_SVC, _body)), k=1) == [WIKI_SVC[2]]
HYBRID_CONF = conf([{'if': {'last': 'user', 'match': r'(?m)^\[kg\] (\S+) 의 담당 팀은 (\S+) 이다$'}, 'say': '{1} 의 담당 팀은 {2} 입니다.'}],
                   fallback='자료에서 찾을 수 없습니다.')
HYBRID = '''import sys
from openai import OpenAI

client = OpenAI()
question = sys.argv[1]
wiki = [line.rstrip('\\n') for line in open('/srv/lab/wiki.txt') if line.strip()]     # "[wiki-N] 글"
names = [line.split('\\t')[0] for line in open('/srv/lab/types.tsv')]
graph = [line.rstrip('\\n').split('\\t') for line in open('/srv/lab/graph.tsv')]      # [주어, 관계, 목적어]


def embed(texts):
    return [d.embedding for d in client.embeddings.create(model="etude-embed", input=texts).data]


# TODO 1: 질문과 wiki 줄들을 임베딩해 내적이 가장 큰 wiki 줄 하나를 best 로 고른다
best = ""

# TODO 2: best 안에 이름이 들어 있는 개체마다 그 개체의 owned_by 사실을
#         "[kg] 주어 의 담당 팀은 목적어 이다" 줄로 만들어 facts 에 둔다
facts = []

user = "자료:\\n" + best + "\\n" + "\\n".join(facts) + "\\n\\n질문: " + question
resp = client.chat.completions.create(model="etude-mini", messages=[{"role": "user", "content": user}])
print(resp.choices[0].message.content)
'''
REF3 = r'''import sys, json
sys.path.insert(0, '/opt/etude-ai')
import fake_llm
TEMPLATE = ''' + repr(TEMPLATE) + r'''
G = [l.rstrip('\n').split('\t') for l in open('/srv/lab/graph.tsv') if l.strip()]
def ground(lines, q):
    br = fake_llm.Brain.__new__(fake_llm.Brain)
    br.conf = {'synonyms': []}
    return br.ground([{'role': 'system', 'content': '\n'.join(lines)}, {'role': 'user', 'content': q}], {'min_overlap': 2})
def last_sys():
    recs = [json.loads(l) for l in open('/var/log/etude-ai/requests.jsonl') if l.strip()]
    recs = [x for x in recs if x.get('path') == '/v1/chat/completions' and x.get('status') == 200]
    return sorted({ln for m in recs[-1]['messages'] if m['role'] == 'system' for ln in m['content'].split('\n') if ln.startswith('[')})
def hist(q):
    names = [l.split('\t')[0] for l in open('/srv/lab/types.tsv') if l.strip()]
    found = [n for n in names if n in q]
    rows = [l.rstrip('\n').split('\t') for l in open('/srv/lab/kg_hist.tsv') if l.strip()]
    newest = {}
    for s, p, o, src, day in rows:
        if p == 'owned_by' and (s not in newest or day > newest[s][4]):
            newest[s] = (s, p, o, src, day)
    keep = [t for t in rows if t[1] != 'owned_by'] + list(newest.values())
    return sorted({'[%s] ' % src + TEMPLATE[p].format(s=s, o=o) for s, p, o, src, day in keep if s in found or o in found})
def teams():
    ty = dict(l.rstrip('\n').split('\t') for l in open('/srv/lab/types.tsv') if l.strip())
    out = []
    for t in sorted(n for n, k in ty.items() if k == 'team'):
        svcs = sorted({s for s, p, o in G if p == 'owned_by' and o == t})
        dbs = sorted({o for s, p, o in G if p == 'uses_db' and s in svcs})
        out.append('[team:%s] %s 이 맡은 서비스는 %s 이고 쓰는 DB 는 %s 이다' % (t, t, ', '.join(svcs) or '없음', ', '.join(dbs) or '없음'))
    return out
cmd = sys.argv[1]
if cmd == 'owner':
    print('%s 의 담당 팀은 %s 입니다.' % (sys.argv[2], [o for s, p, o in G if s == sys.argv[2] and p == 'owned_by'][0]))
elif cmd == 'hist':
    print(ground(hist(sys.argv[2]), sys.argv[2]))
elif cmd == 'histctx':
    sys.exit(0 if last_sys() == hist(sys.argv[2]) else 1)
elif cmd == 'team':
    print(ground(teams(), sys.argv[2]))
elif cmd == 'teamctx':
    sys.exit(0 if last_sys() == sorted(teams()) else 1)
'''
REF3_PUT = put('/var/tmp/.lab_ref3.py', REF3)
S1 = setup(HYBRID_CONF, MAKE_KG + '\n' + REF3_PUT, files={f'{L}/hybrid.py': HYBRID, f'{L}/wiki.txt': '\n'.join(WIKI_SVC) + '\n'})
b.nt('이름 없는 질문: 벡터로 들어가 그래프로 넓히기',
     SERVER + ' 이 문제의 서버는 사용자 메시지에 `[kg] 주어 의 담당 팀은 목적어 이다` 줄이 있으면 그 줄(첫 번째)로 답하고, 없으면 "자료에서 찾을 수 없습니다." 라고 답합니다. 임베딩 모델은 `etude-embed` 입니다(겹치는 말로 가까움을 정하는 흉내).\n\n'
     '"결제 승인을 처리하는 서비스의 담당 팀은?" 에는 개체 이름이 없어 그래프에서 바로 찾을 수 없습니다. 먼저 벡터 검색으로 관련 위키 문단(`/srv/lab/wiki.txt`)을 찾고, 그 문단에 나온 개체에서 그래프(`/srv/lab/graph.tsv`)로 한 단계 넓힙니다.\n\n'
     '`/srv/lab/hybrid.py "질문"` 의 두 `TODO` 를 채우세요.\n'
     '1. 질문과 위키 줄들을 임베딩해(`embed([...])` 는 이미 있음) 내적이 가장 큰 위키 줄 하나를 고릅니다.\n'
     '2. 그 줄에 이름이 들어 있는 개체(`/srv/lab/types.tsv` 첫 칸)마다 `owned_by` 사실을 `[kg] 주어 의 담당 팀은 목적어 이다` 줄로 만듭니다.\n\n'
     '예: `python3 /srv/lab/hybrid.py "' + HQ1 + '"`.',
     '내적: sum(x * y for x, y in zip(a, b)). 질문과 위키를 한 번에 임베딩하면 첫 벡터가 질문입니다: vs = embed([question] + wiki). 가장 큰 것 고르기: max(range(len(wiki)), key=...).',
     r'''python3 - <<'EOF'
p = '/srv/lab/hybrid.py'
s = open(p).read()
s = s.replace("""best = ""
""", """vs = embed([question] + wiki)
dot = lambda a, b: sum(x * y for x, y in zip(a, b))
best = wiki[max(range(len(wiki)), key=lambda i: dot(vs[0], vs[i + 1]))]
""")
s = s.replace("""facts = []
""", """facts = [f"[kg] {a} 의 담당 팀은 {c} 이다" for a, rel, c in graph if rel == "owned_by" and a in [n for n in names if n in best]]
""")
open(p, 'w').write(s)
EOF
python3 /srv/lab/hybrid.py "결제 승인을 처리하는 서비스의 담당 팀은 어디인가요?"

# 질문에 이름이 없으면 벡터 검색으로 들어갈 곳(개체)을 찾고, 그다음 그래프로 넓힌다. 둘을 함께 쓰는 것이 흔한 GraphRAG 꼴이다''',
     S1,
     [chk('결제 승인 질문에 payment-svc 담당 팀으로 답한다', f'[ {RUN("hybrid.py", HQ1)} = "$(python3 /var/tmp/.lab_ref3.py owner payment-svc)" ]'),
      chk('주문 질문에 order-svc 담당 팀으로 답하고 임베딩을 썼다', f'[ {RUN("hybrid.py", HQ2)} = "$(python3 /var/tmp/.lab_ref3.py owner order-svc)" ] && ' + logq('any(.[]; .path == "/v1/embeddings" and .status == 200)'))])

# ---- 실습 2: 바뀐 사실은 최신 것만
ADD_HIST = r'''python3 - <<'PY'
import random
r = random.Random()
T = ['commerce-team', 'platform-team', 'growth-team']
rows = [l.rstrip('\n').split('\t') for l in open('/srv/lab/graph.tsv') if l.strip()]
svcs = sorted({s for s, p, o in rows if p == 'owned_by'})
moved = ['stock-svc'] + r.sample([x for x in svcs if x != 'stock-svc'], 2)
out = [t + ['wiki-%d' % r.randint(10, 99), '2026-%02d-%02d' % (r.randint(1, 11), r.randint(1, 28))] for t in rows]
for s in moved:
    cur = [t for t in rows if t[0] == s and t[1] == 'owned_by'][0][2]
    out.append([s, 'owned_by', r.choice([x for x in T if x != cur]), 'wiki-%d' % r.randint(10, 99), '2025-%02d-%02d' % (r.randint(1, 12), r.randint(1, 28))])
r.shuffle(out)
open('/srv/lab/kg_hist.tsv', 'w').write(''.join('\t'.join(t) + '\n' for t in out))
open('/var/tmp/.lab_moved', 'w').write(' '.join(moved[1:]))
PY
'''
LATEST = '''import sys
from openai import OpenAI

client = OpenAI()
question = sys.argv[1]
names = [line.split('\\t')[0] for line in open('/srv/lab/types.tsv')]
rows = [line.rstrip('\\n').split('\\t') for line in open('/srv/lab/kg_hist.tsv')]   # [주어, 관계, 목적어, 출처, 날짜]
TEMPLATE = {'depends_on': '{s} 는 {o} 에 기댄다', 'uses_db': '{s} 는 {o} 를 쓴다', 'owned_by': '{s} 의 담당 팀은 {o} 이다'}
found = [n for n in names if n in question]

# TODO: 서비스마다 owned_by 는 날짜가 가장 늦은 줄 하나만 남기고(다른 관계는 모두 남긴다),
#       found 의 개체가 주어나 목적어인 사실을 "[출처] 문장" 줄로 바꿔 정렬해 lines 에 둔다(같은 줄은 한 번만)
lines = sorted({"[%s] %s" % (src, TEMPLATE[p].format(s=s, o=o)) for s, p, o, src, day in rows if s in found or o in found})

system = "아래 자료만 근거로 답하라.\\n" + "\\n".join(lines)
resp = client.chat.completions.create(model="etude-mini", messages=[
    {"role": "system", "content": system}, {"role": "user", "content": question}])
print(resp.choices[0].message.content)
'''
S2 = setup(RAG_CONF, MAKE_KG + '\n' + ADD_HIST + REF3_PUT, files={f'{L}/latest.py': LATEST})
HQ = lambda s: f'{s} 의 담당 팀은 어디인가요?'
HIST_OK = lambda s: (f'[ {RUN("latest.py", HQ(s))} = "$(python3 /var/tmp/.lab_ref3.py hist "{HQ(s)}")" ] && '
                     f'python3 /var/tmp/.lab_ref3.py histctx "{HQ(s)}"')
b.nt('담당이 바뀐 사실은 최신 것만 자료로',
     SERVER + ' 서버는 자료 줄(`[출처] 문장`) 가운데 질문과 말이 가장 많이 겹치는 문장을 출처와 함께 답합니다. 겹침이 같으면 앞 줄을 고릅니다.\n\n'
     '`/srv/lab/kg_hist.tsv` 는 사실마다 출처와 뽑은 날짜가 붙은 그래프입니다(`주어<TAB>관계<TAB>목적어<TAB>출처<TAB>날짜`, 날짜는 `YYYY-MM-DD`). 조직 개편으로 몇몇 서비스는 담당 팀이 바뀌어, 옛 문서에서 뽑은 `owned_by` 와 새 문서의 `owned_by` 가 함께 있습니다. '
     '`python3 /srv/lab/latest.py "stock-svc 의 담당 팀은 어디인가요?"` 를 돌려 보면 두 담당이 모두 자료로 들어가 옛 답이 나올 수 있습니다.\n\n'
     '`TODO` 를 채워, 서비스마다 `owned_by` 는 날짜가 가장 늦은 한 줄만 남기고(한 서비스의 담당은 하나) 다른 관계는 모두 남긴 뒤, 앞 문제처럼 질문 속 개체의 이웃 사실을 `[출처] 문장` 줄로 정렬해 자료로 주세요.',
     '날짜가 YYYY-MM-DD 꼴이면 글자 비교(>)가 날짜 비교와 같습니다. 서비스별 최신: newest = {} 에 담아 두고 day > newest[s][4] 일 때만 바꿉니다. 그다음 owned_by 가 아닌 줄 + newest.values() 로 다시 모읍니다.',
     r'''python3 - <<'EOF'
p = '/srv/lab/latest.py'
s = open(p).read()
s = s.replace("""lines = sorted({"[%s] %s" % (src, TEMPLATE[p].format(s=s, o=o)) for s, p, o, src, day in rows if s in found or o in found})
""", """newest = {}
for r in rows:
    if r[1] == 'owned_by' and (r[0] not in newest or r[4] > newest[r[0]][4]):
        newest[r[0]] = r
rows = [r for r in rows if r[1] != 'owned_by'] + list(newest.values())
lines = sorted({"[%s] %s" % (src, TEMPLATE[p].format(s=s, o=o)) for s, p, o, src, day in rows if s in found or o in found})
""")
open(p, 'w').write(s)
EOF
python3 /srv/lab/latest.py "stock-svc 의 담당 팀은 어디인가요?"

# 그래프 사실도 낡는다. 하나만 참일 수 있는 관계(담당)는 날짜·버전으로 최신만 남겨야 옛 답을 근거로 쓰지 않는다''',
     S2,
     [chk('stock-svc 의 새 담당으로 답하고 옛 담당은 자료에서 뺐다', HIST_OK('stock-svc')),
      chk('담당이 바뀐 다른 서비스도 최신만', f'for x in $(cat /var/tmp/.lab_moved); do {HIST_OK("$x")} || exit 1; done')])

# ---- 실습 3: 팀별 요약 (global search 흉내)
TEAMS = '''import sys
from openai import OpenAI

client = OpenAI()
question = sys.argv[1]
types = dict(line.rstrip('\\n').split('\\t') for line in open('/srv/lab/types.tsv'))   # 이름 -> service | db | team
graph = [line.rstrip('\\n').split('\\t') for line in open('/srv/lab/graph.tsv')]

# TODO: 팀마다(이름 순) 요약 한 줄을 만든다:
#   "[team:팀] 팀 이 맡은 서비스는 서비스들 이고 쓰는 DB 는 DB들 이다"
#   서비스들 = 그 팀이 맡은(owned_by) 서비스, DB들 = 그 서비스들이 쓰는(uses_db) DB. 둘 다 이름 순, ", " 로 잇고 없으면 "없음"
summaries = []

system = "아래 팀별 요약만 근거로 답하라.\\n" + "\\n".join(summaries)
resp = client.chat.completions.create(model="etude-mini", messages=[
    {"role": "system", "content": system}, {"role": "user", "content": question}])
print(resp.choices[0].message.content)
'''
S3 = setup(RAG_CONF, MAKE_KG + '\n' + REF3_PUT, files={f'{L}/teams.py': TEAMS})
TQ = lambda t: f'{t} 이 맡은 서비스들이 쓰는 DB 는?'
TEAM_OK = lambda t: f'[ {RUN("teams.py", TQ(t))} = "$(python3 /var/tmp/.lab_ref3.py team "{TQ(t)}")" ] && python3 /var/tmp/.lab_ref3.py teamctx'
b.nt('팀별 요약을 만들어 묶음 질문에 답하기',
     SERVER + ' 서버는 자료 줄 가운데 질문과 말이 가장 많이 겹치는 문장을 출처와 함께 답합니다.\n\n'
     '"commerce-team 이 맡은 서비스들이 쓰는 DB 는?" 은 팀 → 서비스 여러 개 → DB 로 묶어 봐야 하는 질문입니다. GraphRAG 의 global search 는 그래프를 묶음(커뮤니티)으로 나눠 묶음마다 요약을 미리 만들어 두고 그 요약으로 답합니다. '
     '진짜 GraphRAG 는 묶음을 군집 알고리즘으로 찾고 요약을 LLM 이 쓰지만, 여기서는 팀을 묶음으로 삼고 요약을 정해진 꼴로 만듭니다.\n\n'
     '`/srv/lab/teams.py "질문"` 의 `TODO` 를 채워 팀마다(이름 순) 요약 한 줄을 만드세요. 꼴은 정확히:\n'
     '`[team:commerce-team] commerce-team 이 맡은 서비스는 order-svc, payment-svc 이고 쓰는 DB 는 order-db 이다`\n'
     '- 서비스: 그 팀이 맡은(`owned_by`) 서비스, DB: 그 서비스들이 쓰는(`uses_db`) DB. 둘 다 이름 순으로 `, ` 로 잇고, 하나도 없으면 `없음`.\n'
     '- 그래프 `/srv/lab/graph.tsv`, 종류 `/srv/lab/types.tsv`(팀은 종류가 `team`).',
     '팀 목록: sorted(n for n, k in types.items() if k == "team"). 맡은 서비스: sorted({s for s, p, o in graph if p == "owned_by" and o == 팀}). ", ".join(목록) or "없음" 은 빈 목록일 때 "없음" 이 됩니다.',
     r'''python3 - <<'EOF'
p = '/srv/lab/teams.py'
s = open(p).read()
s = s.replace("""summaries = []
""", """summaries = []
for t in sorted(n for n, k in types.items() if k == "team"):
    svcs = sorted({a for a, rel, c in graph if rel == "owned_by" and c == t})
    dbs = sorted({c for a, rel, c in graph if rel == "uses_db" and a in svcs})
    summaries.append(f"[team:{t}] {t} 이 맡은 서비스는 {', '.join(svcs) or '없음'} 이고 쓰는 DB 는 {', '.join(dbs) or '없음'} 이다")
""")
open(p, 'w').write(s)
EOF
python3 /srv/lab/teams.py "commerce-team 이 맡은 서비스들이 쓰는 DB 는?"

# 묶음 단위 질문은 개체 하나의 이웃으로 답하기 어렵다. 묶음마다 요약을 미리 만들어 두면(global search) 한 번에 근거를 줄 수 있다''',
     S3,
     [chk('commerce-team 질문에 그 팀 요약으로 답한다', TEAM_OK('commerce-team')),
      chk('다른 팀 질문도 맞고 팀 요약 세 줄을 모두 보냈다', TEAM_OK('growth-team') + ' && ' + TEAM_OK('platform-team'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 질문과 가장 가까운 문장 하나를 벡터로 고른다. vs[0] 이 질문이고 그 뒤가 문장들이다
```edit /srv/lab/hybrid.py
 # TODO 1: 질문과 wiki 줄들을 임베딩해 내적이 가장 큰 wiki 줄 하나를 best 로 고른다
-best = ""
+vs = embed([question] + wiki)
+dot = lambda a, b: sum(x * y for x, y in zip(a, b))
+best = wiki[max(range(len(wiki)), key=lambda i: dot(vs[0], vs[i + 1]))]
 
```

# 그 문장에 나온 서비스의 담당 팀을 그래프에서 찾아 자료로 만든다
```edit /srv/lab/hybrid.py
 #         "[kg] 주어 의 담당 팀은 목적어 이다" 줄로 만들어 facts 에 둔다
-facts = []
+facts = [f"[kg] {a} 의 담당 팀은 {c} 이다" for a, rel, c in graph if rel == "owned_by" and a in [n for n in names if n in best]]
 
```

python3 /srv/lab/hybrid.py "결제 승인을 처리하는 서비스의 담당 팀은 어디인가요?"

# 질문에 이름이 없으면 벡터 검색으로 들어갈 곳(개체)을 찾고, 그다음 그래프로 넓힌다. 둘을 함께 쓰는 것이 흔한 GraphRAG 꼴이다''',
    2: '''# 서비스마다 날짜(r[4])가 가장 늦은 담당 사실만 남긴다. 다른 관계는 그대로 둔다
```edit /srv/lab/latest.py
 #       found 의 개체가 주어나 목적어인 사실을 "[출처] 문장" 줄로 바꿔 정렬해 lines 에 둔다(같은 줄은 한 번만)
+newest = {}
+for r in rows:
+    if r[1] == 'owned_by' and (r[0] not in newest or r[4] > newest[r[0]][4]):
+        newest[r[0]] = r
+rows = [r for r in rows if r[1] != 'owned_by'] + list(newest.values())
 lines = sorted({"[%s] %s" % (src, TEMPLATE[p].format(s=s, o=o)) for s, p, o, src, day in rows if s in found or o in found})
```

python3 /srv/lab/latest.py "stock-svc 의 담당 팀은 어디인가요?"

# 그래프 사실도 낡는다. 하나만 참일 수 있는 관계(담당)는 날짜·버전으로 최신만 남겨야 옛 답을 근거로 쓰지 않는다''',
    3: '''# 팀마다 맡은 서비스를 모으고, 그 서비스들이 쓰는 DB 를 모아 한 줄로 만든다
```edit /srv/lab/teams.py
 summaries = []
+for t in sorted(n for n, k in types.items() if k == "team"):
+    svcs = sorted({a for a, rel, c in graph if rel == "owned_by" and c == t})
+    dbs = sorted({c for a, rel, c in graph if rel == "uses_db" and a in svcs})
+    summaries.append(f"[team:{t}] {t} 이 맡은 서비스는 {', '.join(svcs) or '없음'} 이고 쓰는 DB 는 {', '.join(dbs) or '없음'} 이다")
 
```

python3 /srv/lab/teams.py "commerce-team 이 맡은 서비스들이 쓰는 DB 는?"

# 묶음 단위 질문은 개체 하나의 이웃으로 답하기 어렵다. 묶음마다 요약을 미리 만들어 두면(global search) 한 번에 근거를 줄 수 있다''',
})
