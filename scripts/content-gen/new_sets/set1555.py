import sys, os, json, random; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import L, LOG, SERVER, put, conf, setup, logq, WIKI, wiki_files, wiki_chunks
# 세트 1555: AI 단원 163(임베딩과 벡터 검색) 실습 2. 실습만 4개.
# 근거: 명세 docs/specs/spec_ai_category.md. 1554 에서 만든 검색을 운영할 때 부딪히는 것: 청크 나누기, 상관없는 질문, 바뀐 문서만 다시 임베딩, 요청 한 번의 입력 수 한도.
# 샌드박스 linux-ai. 채점 기준값은 서버와 같은 함수(/opt/etude-ai/fake_llm.py 의 embed)로 직접 계산해 요청 기록에 섞이지 않게 한다.
# 겹침: 1554(임베딩 받기, top-k). 1556~1557(RAG)은 찾은 청크로 답을 만든다.

EMB_DOCS = [{"title": "OpenAI API 문서: Embeddings", "url": "https://platform.openai.com/docs/api-reference/embeddings/create"}]
b = SetBuilder(1555, '임베딩과 벡터 검색 2 (실습): 청크 나누기, 결과 없음, 바뀐 것만 다시, 나눠 보내기',
               '문서 검색을 실제로 돌릴 때 손대게 되는 네 가지를 고칩니다. 위키 문서를 문단 단위 청크로 나눠 id 를 붙이고, 상관없는 질문에도 억지로 결과를 내는 검색에 유사도 기준을 넣고, '
               '문서 하나만 바뀌어도 전부 다시 임베딩하는 색인 스크립트를 바뀐 청크만 보내게 고치고, 한 요청에 너무 많은 글을 보내 거절당하는 스크립트를 나눠 보내게 만듭니다.',
               'linux-ai', 'AI', 163, 41, '🧭', EMB_DOCS, 1555)
b.use_case = '사내 문서 검색을 붙인 뒤 "엉뚱한 문서가 나와요, 색인이 너무 오래 걸려요, 400 이 나요" 할 때 청크·기준값·증분 색인·배치 크기를 바로 손볼 수 있어요.'

REF_IMPORT = "import sys; sys.path.insert(0, '/opt/etude-ai'); from fake_llm import embed\n"

# ---- 실습 1: 문단 단위 청크 나누기
CHUNK_PY = '''import glob, json, os

out = open('/srv/lab/chunks.jsonl', 'w')
for path in sorted(glob.glob('/srv/lab/wiki/*.md')):
    doc = os.path.basename(path)[:-3]          # hr-leave.md -> hr-leave
    text = open(path).read()
    # TODO: 첫 줄(# 제목)은 빼고, 빈 줄로 나눈 문단마다 한 줄씩 쓴다.
    #       {"id": "문서#번호(1부터)", "doc": 문서, "text": 문단(앞뒤 공백 없이)}
    out.write(json.dumps({"id": doc + "#1", "doc": doc, "text": text}, ensure_ascii=False) + "\\n")
out.close()
'''
GEN1 = r'''import json, random, os
W = %s
r = random.Random()
docs = r.sample(W, 5)
os.makedirs('/srv/lab/wiki', exist_ok=True)
exp = []
for did, team, title, paras in sorted(docs):
    ps = list(paras)
    if r.random() < 0.5:
        ps = ps[:1] + ['(%%s 담당: %%s 팀)' %% (title, team)] + ps[1:]
    open('/srv/lab/wiki/%%s.md' %% did, 'w').write('# ' + title + '\n\n' + '\n\n'.join(ps) + '\n')
    exp += [{"id": "%%s#%%d" %% (did, i + 1), "doc": did, "text": p} for i, p in enumerate(ps)]
open('/var/tmp/.lab_chunks', 'w').write(''.join(json.dumps(e, ensure_ascii=False) + '\n' for e in exp))
''' % repr(WIKI)
S1 = setup(conf([]), put('/var/tmp/.g.py', GEN1) + ' && python3 /var/tmp/.g.py && rm -f /var/tmp/.g.py', files={f'{L}/chunk.py': CHUNK_PY})
b.nt('위키 문서를 문단 청크로 나누기',
     SERVER + '\n\n'
     '`/srv/lab/wiki/` 의 문서(`# 제목` 한 줄, 빈 줄, 그 뒤 빈 줄로 나뉜 문단들)를 검색용 청크로 나누려 합니다. `/srv/lab/chunk.py` 는 지금 문서 전체를 청크 하나로 씁니다(1554 퀴즈에서 본 "문서 = 청크" 문제). '
     '`TODO` 를 채워 문단마다 한 줄씩 `/srv/lab/chunks.jsonl` 에 쓰게 하고 실행하세요.\n\n'
     '- 한 줄 형식: `{"id": "hr-leave#2", "doc": "hr-leave", "text": "휴가 신청은 ..."}` — 번호는 문서 안의 문단 순서(1부터), 제목 줄은 청크가 아닙니다.\n'
     '- 문서 순서는 파일 이름 순서 그대로(스크립트가 이미 정렬), 문단 글은 앞뒤 공백·줄바꿈 없이.\n\n'
     '파이썬 도움말: `text.split("\\n\\n")` 은 빈 줄로 나눈 덩어리 목록, `s.strip()` 은 앞뒤 공백 제거, `s.startswith("#")` 는 제목 줄인지, `enumerate(목록, 1)` 은 1부터 번호를 붙인다.',
     '빈 줄로 나눈 덩어리 가운데 첫 덩어리가 제목입니다. 빈 덩어리(파일 끝 줄바꿈)도 건너뛰세요.',
     r'''python3 - <<'EOF'
p = '/srv/lab/chunk.py'
s = open(p).read()
s = s.replace("""    out.write(json.dumps({"id": doc + "#1", "doc": doc, "text": text}, ensure_ascii=False) + "\\n")""",
"""    paras = [b.strip() for b in text.split("\\n\\n") if b.strip() and not b.strip().startswith("#")]
    for i, p in enumerate(paras, 1):
        out.write(json.dumps({"id": f"{doc}#{i}", "doc": doc, "text": p}, ensure_ascii=False) + "\\n")""")
open(p, 'w').write(s)
EOF
python3 /srv/lab/chunk.py && head -3 /srv/lab/chunks.jsonl

# 청크 id(문서#번호)가 있어야 검색 결과·답의 출처를 사람이 되짚을 수 있다. 문단·제목 단위가 가장 흔한 첫 나누기다''',
     S1,
     [chk('청크 수가 문단 수와 같다', f'[ "$(grep -c . {L}/chunks.jsonl)" = "$(grep -c . /var/tmp/.lab_chunks)" ]'),
      chk('청크마다 id·doc·text 가 맞다', f"jq -s -e --slurpfile e /var/tmp/.lab_chunks '. == $e' {L}/chunks.jsonl")])

# ---- 실습 2: 유사도 기준으로 "결과 없음"
CH = wiki_chunks()
CHUNKS = ''.join(json.dumps({'id': cid, 'text': t}, ensure_ascii=False) + '\n' for cid, _, _, t in CH)
SEARCH = '''import json, sys
from openai import OpenAI

MIN_SCORE = 0.2          # 이보다 낮은 유사도는 관련 없는 청크로 본다
client = OpenAI()
chunks = [json.loads(line) for line in open('/srv/lab/chunks.jsonl')]
vectors = [d.embedding for d in client.embeddings.create(model="etude-embed", input=[c["text"] for c in chunks]).data]


def search(query, k=3):
    q = client.embeddings.create(model="etude-embed", input=[query]).data[0].embedding
    pairs = [(sum(x * y for x, y in zip(q, v)), c["id"]) for v, c in zip(vectors, chunks)]
    pairs.sort(reverse=True)
    # TODO: MIN_SCORE 보다 낮은 청크는 빼고 돌려준다
    return pairs[:k]


hits = search(sys.argv[1])
for score, cid in hits:
    print(f"{cid} {score:.3f}")
# TODO: 남은 청크가 하나도 없으면 "결과 없음" 한 줄을 찍는다
'''
REF2 = REF_IMPORT + r'''import json
ch = [json.loads(l) for l in open('/srv/lab/chunks.jsonl')]
q = embed(sys.argv[1])
s = sorted(((sum(a * b for a, b in zip(q, embed(x["text"]))), x["id"]) for x in ch), reverse=True)[:3]
s = [p for p in s if p[0] >= 0.2]
print("\n".join(f"{i} {v:.3f}" for v, i in s) if s else "결과 없음")
'''
S2 = setup(conf([]), put('/var/tmp/.ref.py', REF2), files={f'{L}/search.py': SEARCH, f'{L}/chunks.jsonl': CHUNKS})
REL = ['휴가 신청은 언제까지 해야 하나요', '비밀번호를 몇 번 틀리면 잠기나요', '백업은 며칠 동안 보관하나요', '배포 뒤 오류율이 높으면 어떻게 하나요']
OFF = ['점심 메뉴 추천해 줘', '오늘 날씨 어때요', '주말에 볼 영화 알려 줘', '회의실 커피 머신 고장']
def same(qs):
    return ('q=$(shuf -n1 -e ' + ' '.join(f'"{x}"' for x in qs) + '); '
            f'[ "$(cd {L} && timeout 10 python3 search.py "$q" 2>/dev/null)" = "$(timeout 10 python3 /var/tmp/.ref.py "$q" 2>/dev/null)" ]')
b.nt('상관없는 질문에는 "결과 없음"',
     SERVER + ' 임베딩 모델은 `etude-embed` 입니다.\n\n'
     '`python3 /srv/lab/search.py "질문"` 은 위키 청크에서 유사도 큰 3개를 `id 점수` 로 찍습니다. 그런데 "점심 메뉴 추천해 줘" 처럼 위키와 상관없는 질문에도 늘 3개를 내놓아, 뒤에 붙을 챗봇이 엉뚱한 문단을 근거로 답하게 됩니다. '
     '`TODO` 두 곳을 채워 유사도가 `MIN_SCORE`(0.2) 보다 낮은 청크는 빼고, 하나도 남지 않으면 `결과 없음` 한 줄만 찍게 하세요.\n\n'
     '먼저 관련 있는 질문과 없는 질문을 돌려 점수가 어느 정도인지 보고 시작하세요. 이 서버의 임베딩은 겹치는 말로 가까움을 정하므로 관련 없는 질문의 최고 점수가 대개 0.1~0.17 이고, 관련 있는 질문의 1위는 0.3 을 넘습니다(진짜 모델은 기준값이 모델마다 달라 직접 재 봐야 합니다).',
     '리스트에서 조건에 맞는 것만 남기기: `[p for p in pairs[:k] if p[0] >= MIN_SCORE]`. 빈 리스트는 `if not hits:` 로 알 수 있습니다.',
     r'''python3 - <<'EOF'
p = '/srv/lab/search.py'
s = open(p).read()
s = s.replace("    return pairs[:k]", "    return [p for p in pairs[:k] if p[0] >= MIN_SCORE]")
s = s.replace('# TODO: 남은 청크가 하나도 없으면 "결과 없음" 한 줄을 찍는다', 'if not hits:\n    print("결과 없음")')
open(p, 'w').write(s)
EOF
python3 /srv/lab/search.py "점심 메뉴 추천해 줘"
python3 /srv/lab/search.py "비밀번호를 몇 번 틀리면 잠기나요"

# 기준값이 없으면 검색은 늘 "가장 덜 먼" 것을 돌려준다. RAG 에서는 이 빈 결과를 "자료에 없다" 는 답으로 이어 간다''',
     S2,
     [chk('상관없는 질문에는 결과 없음', same(OFF)),
      chk('관련 있는 질문에는 기준을 넘는 청크를 찍는다', same(REL))])

# ---- 실습 3: 바뀐 청크만 다시 임베딩
BUILD = '''import hashlib, json, os
from openai import OpenAI

client = OpenAI()
INDEX = '/srv/lab/index.json'      # {"chunk id": {"sha": 글의 sha256, "text": 글, "vec": 벡터}}
chunks = [json.loads(line) for line in open('/srv/lab/chunks.jsonl')]
index = json.load(open(INDEX)) if os.path.exists(INDEX) else {}


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


# TODO: 지금은 모든 청크를 다시 임베딩한다. 새로 생겼거나 글이 바뀐(sha 가 다른) 청크만 보내고,
#       chunks.jsonl 에서 사라진 청크는 index 에서 지운다. 보낼 청크가 없으면 요청하지 않는다(빈 input 은 400).
todo = chunks
if todo:
    vecs = [d.embedding for d in client.embeddings.create(model="etude-embed", input=[c["text"] for c in todo]).data]
    for c, v in zip(todo, vecs):
        index[c["id"]] = {"sha": sha(c["text"]), "text": c["text"], "vec": v}
json.dump(index, open(INDEX, 'w'), ensure_ascii=False)
print(f"embedded {len(todo)}, total {len(index)}")
'''
GEN3 = REF_IMPORT + r'''import json, random, hashlib
CH = %s
r = random.Random()
old = [{"id": c[0], "text": c[3]} for c in CH]
sha = lambda t: hashlib.sha256(t.encode()).hexdigest()
idx = {c["id"]: {"sha": sha(c["text"]), "text": c["text"], "vec": embed(c["text"])} for c in old}
new = [dict(c) for c in old]
k = r.randrange(len(new))
new[k]["text"] = new[k]["text"].rstrip('.') + ' (2026년 개정)'
gone = r.choice([c for i, c in enumerate(new) if i != k])
new.remove(gone)
new.append({"id": "ops-oncall#1", "text": "야간 장애 호출은 당번이 15분 안에 응답하고, 응답이 없으면 팀장에게 넘어간다."})
open('/srv/lab/chunks.jsonl', 'w').write(''.join(json.dumps(c, ensure_ascii=False) + '\n' for c in new))
json.dump(idx, open('/var/tmp/.lab_idx0', 'w'), ensure_ascii=False)
json.dump(idx, open('/srv/lab/index.json', 'w'), ensure_ascii=False)
''' % repr(CH)
S3 = setup(conf([]), put('/var/tmp/.g.py', GEN3) + ' && python3 /var/tmp/.g.py && rm -f /var/tmp/.g.py', files={f'{L}/build_index.py': BUILD})
CHECK_IDX = put('/var/tmp/.ci.py', REF_IMPORT + r'''import json
ch = [json.loads(l) for l in open('/srv/lab/chunks.jsonl')]
idx = json.load(open('/srv/lab/index.json'))
assert sorted(idx) == sorted(c["id"] for c in ch), 'ids'
for c in ch:
    e = idx[c["id"]]
    assert e["text"] == c["text"] and max(abs(a - b) for a, b in zip(e["vec"], embed(c["text"]))) < 1e-6, c["id"]
''') + ' && python3 /var/tmp/.ci.py'
RUN3 = f'cp /var/tmp/.lab_idx0 {L}/index.json && : > {LOG} && (cd {L} && timeout 20 python3 build_index.py >/dev/null 2>&1)'
b.nt('바뀐 청크만 다시 임베딩하기',
     SERVER + ' 임베딩 모델은 `etude-embed` 입니다.\n\n'
     '`/srv/lab/build_index.py` 는 `chunks.jsonl` 의 청크를 임베딩해 `/srv/lab/index.json` 에 저장하는 색인 스크립트입니다. 위키가 조금만 바뀌어도 모든 청크를 다시 보내서, 문서가 많아지면 시간과 비용이 그대로 늘어납니다. '
     '지금 `index.json` 은 어제 만든 색인이고, 그 뒤 `chunks.jsonl` 에서 청크 하나의 글이 바뀌고, 하나가 사라지고, 하나가 새로 생겼습니다.\n\n'
     '`TODO` 를 고쳐 **새로 생겼거나 글이 바뀐 청크만** 임베딩하고, 사라진 청크는 색인에서 지우게 하세요. 보낼 청크가 없으면 요청하지 않습니다(임베딩 API 는 빈 `input` 을 400 으로 거절). '
     '채점은 어제 색인으로 되돌린 뒤 스크립트를 한 번 돌려, 보낸 글 수와 색인 내용을 봅니다.\n\n'
     '파이썬 도움말: `index.get(id)` 는 없으면 `None`, `[c for c in chunks if 조건]` 으로 고르기, `ids = {c["id"] for c in chunks}` 와 `for k in list(index): if k not in ids: del index[k]`.',
     '바뀌었는지는 글을 직접 비교하지 않고 index 에 저장된 sha 와 지금 글의 sha 를 비교합니다. 사라진 청크 지우기는 임베딩과 따로 합니다.',
     r'''python3 - <<'EOF'
p = '/srv/lab/build_index.py'
s = open(p).read()
s = s.replace("todo = chunks\n", """todo = [c for c in chunks if c["id"] not in index or index[c["id"]]["sha"] != sha(c["text"])]
ids = {c["id"] for c in chunks}
for k in list(index):
    if k not in ids:
        del index[k]
""")
open(p, 'w').write(s)
EOF
python3 /srv/lab/build_index.py     # embedded 2, total N
python3 /srv/lab/build_index.py     # embedded 0 (요청 없음)

# 증분 색인: 글의 해시를 함께 저장해 두면 바뀐 것만 다시 임베딩할 수 있다. 지운 문서를 색인에 남기면 없어진 규정이 검색에 계속 나온다''',
     S3,
     [chk('바뀐 청크와 새 청크, 2개만 임베딩한다', RUN3 + ' && ' + logq('(map(select(.path == "/v1/embeddings")) | length) >= 1 and (map(select(.path == "/v1/embeddings" and .status == 200) | .inputs) | add) == 2')),
      chk('색인이 지금 청크와 같다(사라진 청크 없음, 벡터 맞음)', RUN3 + ' && ' + CHECK_IDX),
      chk('바뀐 것이 없으면 요청하지 않는다', RUN3 + f' && : > {LOG} && (cd {L} && timeout 20 python3 build_index.py >/dev/null 2>&1) && [ ! -s {LOG} ]')])

# ---- 실습 4: 입력 수 한도 — 나눠 보내기
FAQ_GEN = r'''import random, json
r = random.Random()
topics = ['휴가', '출장', '비밀번호', 'VPN', '디스크', '배포', '백업', '메일', '회의실', '노트북', '복지', '교육']
n = r.randint(300, 340)
lines = ['%s 질문 %d: %s 관련 자주 묻는 질문 %d 번의 답을 정리한 글' % (topics[i % 12], i + 1, topics[i % 12], i + 1) for i in range(n)]
open('/srv/lab/faq.txt', 'w').write('\n'.join(lines) + '\n')
'''
EMBED_FAQ = '''import json
from openai import OpenAI

BATCH = 100                     # 한 요청에 보낼 글 수 (서버 한도 256)
client = OpenAI()
lines = [l.rstrip("\\n") for l in open('/srv/lab/faq.txt') if l.strip()]

# TODO: lines 를 BATCH 개씩 나눠 보내고, 받은 벡터를 순서대로 모은다
vecs = [d.embedding for d in client.embeddings.create(model="etude-embed", input=lines).data]

with open('/srv/lab/faq_vectors.jsonl', 'w') as f:
    for i, (t, v) in enumerate(zip(lines, vecs), 1):
        f.write(json.dumps({"n": i, "text": t, "vec": v}, ensure_ascii=False) + "\\n")
print(len(vecs))
'''
CHECK_FAQ = put('/var/tmp/.cf.py', REF_IMPORT + r'''import json
lines = [l.rstrip("\n") for l in open('/srv/lab/faq.txt') if l.strip()]
out = [json.loads(l) for l in open('/srv/lab/faq_vectors.jsonl')]
assert [o["n"] for o in out] == list(range(1, len(lines) + 1)) and [o["text"] for o in out] == lines, 'order'
for o in out[::37] + out[-1:]:
    assert max(abs(a - b) for a, b in zip(o["vec"], embed(o["text"]))) < 1e-6, o["n"]
''') + ' && python3 /var/tmp/.cf.py'
S4 = setup(conf([]), put('/var/tmp/.g.py', FAQ_GEN) + ' && python3 /var/tmp/.g.py && rm -f /var/tmp/.g.py', files={f'{L}/embed_faq.py': EMBED_FAQ})
b.nt('한 번에 너무 많이 보내 400: 나눠 보내기',
     SERVER + ' 임베딩 모델은 `etude-embed` 입니다.\n\n'
     '`python3 /srv/lab/embed_faq.py` 는 `/srv/lab/faq.txt` 의 FAQ 300여 줄을 임베딩해 `/srv/lab/faq_vectors.jsonl` 에 쓰는데, 지금은 `400` 오류로 멈춥니다. 먼저 실행해 오류 메시지를 읽어 보세요. '
     '(실제 서비스도 요청 한 번에 넣을 수 있는 글 수와 토큰 수에 한도가 있습니다.)\n\n'
     '`TODO` 를 고쳐 `BATCH`(100) 개씩 나눠 보내고, 받은 벡터를 **줄 순서 그대로** 모아 파일을 만드세요.\n\n'
     '파이썬 도움말: `for i in range(0, len(lines), BATCH):` 와 `lines[i:i + BATCH]` 로 조각을 고르고, `vecs += [...]` 로 이어 붙인다.',
     '응답의 data 는 보낸 순서와 같습니다. 조각마다 받은 목록을 차례로 이어 붙이면 줄 번호와 맞습니다.',
     r'''python3 /srv/lab/embed_faq.py     # 400 ... 'input' can hold at most 256 items
python3 - <<'EOF'
p = '/srv/lab/embed_faq.py'
s = open(p).read()
s = s.replace('vecs = [d.embedding for d in client.embeddings.create(model="etude-embed", input=lines).data]',
"""vecs = []
for i in range(0, len(lines), BATCH):
    part = lines[i:i + BATCH]
    vecs += [d.embedding for d in client.embeddings.create(model="etude-embed", input=part).data]""")
open(p, 'w').write(s)
EOF
python3 /srv/lab/embed_faq.py

# 한도는 글 수와 토큰 수 둘 다 있다. 나눠 보낼 때 순서를 지키고, 큰 색인은 중간에 실패해도 이어서 할 수 있게 조각마다 저장하기도 한다''',
     S4,
     [chk('모든 줄의 벡터가 순서대로 맞다', CHECK_FAQ),
      chk('256 개 이하로 나눠 보냈다', logq('(map(select(.path == "/v1/embeddings" and .status == 200)) | length) >= 2 and all(.[] | select(.path == "/v1/embeddings" and .status == 200); .inputs <= 256)'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 빈 줄로 나누고, 빈 조각과 # 으로 시작하는 제목은 뺀다. 번호는 1부터 붙인다
```edit /srv/lab/chunk.py
     #       {"id": "문서#번호(1부터)", "doc": 문서, "text": 문단(앞뒤 공백 없이)}
-    out.write(json.dumps({"id": doc + "#1", "doc": doc, "text": text}, ensure_ascii=False) + "\\n")
+    paras = [b.strip() for b in text.split("\\n\\n") if b.strip() and not b.strip().startswith("#")]
+    for i, p in enumerate(paras, 1):
+        out.write(json.dumps({"id": f"{doc}#{i}", "doc": doc, "text": p}, ensure_ascii=False) + "\\n")
 out.close()
```

python3 /srv/lab/chunk.py && head -3 /srv/lab/chunks.jsonl

# 청크 id(문서#번호)가 있어야 검색 결과·답의 출처를 사람이 되짚을 수 있다. 문단·제목 단위가 가장 흔한 첫 나누기다''',
    2: '''# 점수가 낮은 것은 순위에 들어도 뺀다
```edit /srv/lab/search.py
     # TODO: MIN_SCORE 보다 낮은 청크는 빼고 돌려준다
-    return pairs[:k]
+    return [p for p in pairs[:k] if p[0] >= MIN_SCORE]
 
```

# 아무것도 남지 않았으면 그렇다고 알린다
```edit /srv/lab/search.py
     print(f"{cid} {score:.3f}")
-# TODO: 남은 청크가 하나도 없으면 "결과 없음" 한 줄을 찍는다
+if not hits:
+    print("결과 없음")
```

python3 /srv/lab/search.py "점심 메뉴 추천해 줘"
python3 /srv/lab/search.py "비밀번호를 몇 번 틀리면 잠기나요"

# 기준값이 없으면 검색은 늘 "가장 덜 먼" 것을 돌려준다. RAG 에서는 이 빈 결과를 "자료에 없다" 는 답으로 이어 간다''',
    3: '''# 없던 청크와 내용의 sha 가 달라진 청크만 보낸다. 사라진 청크는 색인에서도 지운다
```edit /srv/lab/build_index.py
 #       chunks.jsonl 에서 사라진 청크는 index 에서 지운다. 보낼 청크가 없으면 요청하지 않는다(빈 input 은 400).
-todo = chunks
+todo = [c for c in chunks if c["id"] not in index or index[c["id"]]["sha"] != sha(c["text"])]
+ids = {c["id"] for c in chunks}
+for k in list(index):
+    if k not in ids:
+        del index[k]
 if todo:
```

python3 /srv/lab/build_index.py     # embedded 2, total N
python3 /srv/lab/build_index.py     # embedded 0 (요청 없음)

# 증분 색인: 글의 해시를 함께 저장해 두면 바뀐 것만 다시 임베딩할 수 있다. 지운 문서를 색인에 남기면 없어진 규정이 검색에 계속 나온다''',
    4: '''python3 /srv/lab/embed_faq.py     # 400 ... 'input' can hold at most 256 items

# BATCH 개씩 잘라 차례로 보내고 벡터를 이어 붙인다
```edit /srv/lab/embed_faq.py
 # TODO: lines 를 BATCH 개씩 나눠 보내고, 받은 벡터를 순서대로 모은다
-vecs = [d.embedding for d in client.embeddings.create(model="etude-embed", input=lines).data]
+vecs = []
+for i in range(0, len(lines), BATCH):
+    part = lines[i:i + BATCH]
+    vecs += [d.embedding for d in client.embeddings.create(model="etude-embed", input=part).data]
 
```

python3 /srv/lab/embed_faq.py

# 한도는 글 수와 토큰 수 둘 다 있다. 나눠 보낼 때 순서를 지키고, 큰 색인은 중간에 실패해도 이어서 할 수 있게 조각마다 저장하기도 한다''',
})
