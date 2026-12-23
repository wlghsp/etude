import sys, os, json; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import L, LOG, SERVER, put, conf, setup, logq, wiki_chunks, top_ids, rag_answer
# 세트 1556: AI 단원 164(RAG) 첫 세트. 객관식 4 + 빈칸 1 + 순서 1 + 실습 2.
# 근거: 명세 docs/specs/spec_ai_category.md. 구성원 의견 "RAG 만드는 커리큘럼·실습".
# 샌드박스 linux-ai. 서버 규칙: system 에 "자료" 가 있으면 rag 규칙(메시지 안 "[id] 글" 줄 가운데 질문과 가장 많이 겹치는 문장을 출처와 함께, 없으면 "자료에서 찾을 수 없습니다.").
#   그 밖에는 그럴듯하지만 근거 없는 답(fallback)을 낸다: 자료 없이 물으면 모델이 지어낸다는 것을 보여 준다.
# 기대 답은 세트를 만들 때 서버와 같은 코드(ai_lab.top_ids / rag_answer)로 미리 계산해 둔다.
# 겹침: 1554~1555(검색). 1557(RAG 실습 2)은 top_k·질문 다시 쓰기·권한 거르기.

RAG_DOCS = [{"title": "OpenAI API 문서: Retrieval augmented generation", "url": "https://platform.openai.com/docs/guides/retrieval"}]
NONE = '자료에서 찾을 수 없습니다.'
GUESS = '보통 회사마다 다르지만, 대개 2주 전까지 신청하고 1년에 20일 정도 쓸 수 있습니다.'
SYSTEM = f'너는 사내 도우미다. 아래 자료만 근거로 답하고 문장 끝에 출처 id 를 붙인다. 자료에 없으면 "{NONE}" 라고 답한다.'
RAG_CONF = conf([{'if': {'system': '자료'}, 'rag': {'none': NONE}}], fallback=GUESS)
CH = wiki_chunks()
TEXT = {c[0]: c[3] for c in CH}


def expect(q, k=3):
    return rag_answer([f'[{i}] {TEXT[i]}' for i in top_ids(q, k=k)], q)


b = SetBuilder(1556, 'RAG 1: 찾은 자료로 답하게 하기, 출처 달기',
               '모델이 모르는 사내 문서로 답하게 하는 RAG(검색 증강 생성)를 처음부터 끝까지 만듭니다. 퀴즈로 RAG 가 필요한 까닭, "자료에 없으면 모른다고 답하라" 는 지시, 출처, 틀린 답이 나왔을 때 검색과 생성 중 어디를 볼지를 짚고, '
               'curl 로 검색 결과를 프롬프트에 직접 넣어 보고, 파이썬 RAG 스크립트의 빈 곳을 채워 완성합니다.',
               'linux-ai', 'AI', 164, 50, '📚', RAG_DOCS, 1556)
b.use_case = '사내 규정·운영 문서로 답하는 챗봇을 만들 때, 검색 결과를 프롬프트에 넣고 출처를 달게 하고, 틀린 답의 원인이 검색인지 모델인지 가려낼 수 있어요.'

b.choice('RAG 를 쓰는 까닭',
         '사내 휴가 규정을 묻는 챗봇을 만듭니다. 모델을 다시 학습시키지 않고 질문마다 관련 문서를 찾아 프롬프트에 넣는(RAG) 방식을 흔히 고르는 까닭은?',
         '규정 문서는 자주 바뀌고, 모델은 회사 문서를 본 적이 없습니다.',
         ['문서가 바뀌면 색인만 고치면 되어서', '모델의 컨텍스트 한도가 사라지기 때문에', '어떤 질문에도 답이 늘 맞기 때문에', '임베딩 모델이 답을 직접 만들어 주어서'], 0,
         'RAG 는 답할 때마다 관련 문서를 찾아 넣으므로, 문서가 바뀌면 색인만 다시 만들면 되고 답에 근거(출처)를 붙일 수 있습니다. 모델 재학습보다 싸고 빠릅니다. '
         '그래도 컨텍스트 한도는 그대로이고(넣을 자료 양을 골라야 함), 검색이 틀리면 답도 틀리므로 "늘 맞는다" 는 보장은 없습니다. 임베딩 모델은 검색에만 쓰고 답은 LLM 이 만듭니다.')
b.choice('자료에 없을 때의 지시',
         'RAG 시스템 프롬프트에 "자료에 없으면 모른다고 답하라" 를 넣는 가장 큰 까닭은?',
         '자료가 질문과 상관없을 때 모델이 무엇을 하기 쉬운지 생각해 보세요.',
         ['근거 없는 답을 지어내지 않게', '응답 토큰 수를 줄여 비용을 아끼려고', '벡터 검색을 더 빠르게 끝내려고', '모델이 자료를 오래 외우게 하려고'], 0,
         '모델은 근거가 없어도 그럴듯한 문장을 만들어 냅니다(환각). 자료에 없으면 모른다고 하라는 지시와 검색의 유사도 기준(1555)이 함께 있어야 "규정에 없는 규정" 을 지어내지 않습니다. '
         '이 지시는 검색 속도나 비용과는 상관이 없습니다.')
b.choice('출처 id 를 붙이게 하는 까닭',
         '자료를 `[hr-leave#2] 휴가 신청은 ...` 처럼 청크 id 와 함께 넣고, 답 끝에 출처 id 를 붙이게 했습니다. 이것이 주는 이점은?',
         '답을 받은 사람이나 운영자가 무엇을 할 수 있게 되는지 생각해 보세요.',
         ['근거 문단을 사람이 바로 확인한다', '출처를 붙이면 답이 늘 맞게 된다', '검색할 때 id 가 유사도를 높여 준다', '토큰이 줄어 컨텍스트 한도를 넘지 않는다'], 0,
         '출처 id 가 있으면 사용자는 원문을 열어 확인하고, 운영자는 틀린 답이 어느 청크에서 왔는지 바로 찾습니다. 모델이 엉뚱한 id 를 붙일 수도 있으므로 출처가 정답을 보장하지는 않으며, '
         '답에 붙은 id 가 실제로 넣은 청크인지 코드로 확인하기도 합니다. id 는 검색 유사도와 상관없고 토큰은 오히려 조금 늘어납니다.')
b.choice('틀린 답, 어디부터 볼까',
         '"출장 정산은 언제까지?" 에 챗봇이 숙박비 한도를 답했습니다. 요청 기록을 보니 프롬프트에 넣은 청크는 `hr-trip#1`(숙박비) 하나뿐이었고, 정산 기한이 적힌 `hr-trip#2` 는 없었습니다. 먼저 손볼 곳은?',
         '모델은 받은 자료 안에서 골랐습니다. 정답 문단은 모델에게 가지도 않았습니다.',
         ['검색 단계(top_k 등)', '더 큰 모델로 바꾸기', 'temperature 를 0 으로 낮추기', '시스템 프롬프트를 더 길게 쓰기'], 0,
         '정답 청크가 프롬프트에 없었다면 어떤 모델도 맞게 답할 수 없습니다. 이럴 때는 검색 쪽(top_k 를 늘리기, 청크 나누기, 질문 다시 쓰기, 임베딩 모델)을 먼저 봅니다. '
         '반대로 정답 청크가 들어갔는데도 틀리면 그때 프롬프트·모델을 봅니다. RAG 를 고칠 때는 "검색 결과" 와 "답" 을 나눠 기록하고 확인하는 것이 출발점입니다.')
b.fill('자료를 프롬프트에 넣기',
       '검색으로 찾은 청크 목록 `hits`(각각 `{"id", "text"}`)를 출처 id 가 붙은 줄로 만들어 질문과 함께 user 메시지에 넣는 파이썬 코드입니다. 빈칸을 채우세요.',
       'f-string 안에서 대괄호는 글자 그대로 나옵니다.',
       'context = "\\n".join(f"[{c[\'{0}\']}] {c[\'{1}\']}" for c in hits)\nmessages = [{"role": "system", "content": SYSTEM},\n            {"role": "user", "content": f"자료:\\n{context}\\n\\n질문: {question}"}]',
       ['id', 'text', 'score', 'embedding'], [0, 1],
       '청크마다 `[id] 글` 한 줄을 만들어 이어 붙입니다. 이렇게 하면 모델(여기서는 실습 서버)이 답 끝에 붙일 출처 id 를 자료에서 바로 가져올 수 있습니다. '
       '점수나 벡터는 사람이 읽을 글이 아니라 프롬프트에 넣지 않습니다(토큰만 늘어남).')
b.order('질문 하나에 RAG 로 답하기',
        'RAG 챗봇이 질문 하나를 받아 답하기까지의 순서를 놓으세요. (문서 색인은 이미 되어 있습니다.)',
        '찾기 → 넣기 → 묻기 → 보여 주기 입니다.',
        ['찾은 청크를 [id] 글 줄로 프롬프트에 넣는다',
         '질문을 임베딩해 유사도 큰 청크 k 개를 찾는다',
         '답과 출처 id 를 사용자에게 보여 준다',
         '자료만 근거로 답하라는 지시와 함께 LLM 에 보낸다'],
        [1, 0, 3, 2],
        '질문 임베딩·검색 → 찾은 청크를 출처와 함께 프롬프트에 넣기 → "자료만 근거로" 지시와 함께 LLM 호출 → 답과 출처 표시. '
        '검색 결과가 비면(유사도 기준 미달) LLM 을 부르지 않고 바로 "찾을 수 없다" 고 답하기도 합니다.')

# ---- 공통 파일
CHUNKS = ''.join(json.dumps({'id': cid, 'text': t}, ensure_ascii=False) + '\n' for cid, _, _, t in CH)
SEARCH = '''import json, sys
from openai import OpenAI

# 1554 에서 만든 검색기: 질문과 가까운 청크 3개의 id 를 한 줄씩 찍는다
client = OpenAI()
chunks = [json.loads(line) for line in open('/srv/lab/chunks.jsonl')]
vectors = [d.embedding for d in client.embeddings.create(model="etude-embed", input=[c["text"] for c in chunks]).data]
q = client.embeddings.create(model="etude-embed", input=[sys.argv[1]]).data[0].embedding
pairs = sorted(((sum(x * y for x, y in zip(q, v)), c["id"]) for v, c in zip(vectors, chunks)), reverse=True)
for _, cid in pairs[:3]:
    print(cid)
'''

# ---- 실습 1: curl 로 자료를 넣어 묻기
Q1 = ['휴가 신청은 언제까지 해야 하나요', '비밀번호를 몇 번 틀리면 잠기나요', '백업은 며칠 동안 보관하나요', '운영 배포는 무슨 요일에 하나요', '디스크가 가득 차면 무엇부터 하나요']
EXP1 = {q: expect(q) for q in Q1}
ORDER = [c[0] for c in CH]
for q, a in EXP1.items():
    assert a != NONE and a.endswith(']'), (q, a)
    # 실습 1 은 청크를 chunks.jsonl 순서로 넣는다. 서버는 같은 겹침이면 먼저 나온 줄을 고르므로 순서가 달라도 답이 같아야 한다
    in_file = sorted(top_ids(q), key=ORDER.index)
    assert rag_answer([f'[{i}] {TEXT[i]}' for i in in_file], q) == a, q
PICK1 = r'''import json, random
E = %s
q = random.choice(sorted(E))
open('/srv/lab/question.txt', 'w').write(q + '\n')
open('/var/tmp/.lab_answer', 'w').write(E[q] + '\n')
open('/var/tmp/.lab_src', 'w').write(E[q].rsplit('[', 1)[1].rstrip(']'))
''' % repr(EXP1)
S1 = setup(RAG_CONF, put('/var/tmp/.g.py', PICK1) + ' && python3 /var/tmp/.g.py && rm -f /var/tmp/.g.py',
           files={f'{L}/chunks.jsonl': CHUNKS, f'{L}/search.py': SEARCH, f'{L}/system.txt': SYSTEM + '\n'})
b.nt('검색 결과를 넣어 curl 로 묻기',
     SERVER + ' 이 서버는 사내 위키를 모릅니다. 먼저 자료 없이 물어보세요: 그럴듯하지만 근거 없는 답이 옵니다.\n\n'
     '`/srv/lab/question.txt` 의 질문에 위키를 근거로 답하게 하려 합니다. 파일:\n'
     '- `/srv/lab/search.py "질문"` — 가까운 청크 id 3개를 찍는 검색기(1554 에서 만든 것), `/srv/lab/chunks.jsonl` — 청크(`{"id", "text"}`)\n'
     '- `/srv/lab/system.txt` — 시스템 프롬프트("아래 자료만 근거로 ...")\n\n'
     '할 일: 검색한 청크 3개를 `[id] 글` 줄로 만들어 질문과 함께 user 메시지에 넣고, system.txt 를 system 메시지로 해서 `etude-mini` 에 보내, 답(`choices[0].message.content`)을 `/srv/lab/answer.txt` 에 저장하세요.\n\n'
     'jq 도움말:\n'
     '- 찾은 id 의 청크만 `[id] 글` 로: `jq -r --rawfile ids /tmp/ids.txt \'select(.id as $i | $ids | split("\\n") | index($i)) | "[\\(.id)] \\(.text)"\' /srv/lab/chunks.jsonl`\n'
     '- 셸 변수와 파일로 요청 본문 만들기: `jq -n --rawfile sys 파일 --arg ctx "$ctx" --arg q "$q" \'{model: "etude-mini", messages: [{role: "system", content: $sys}, {role: "user", content: "자료:\\n\\($ctx)\\n\\n질문: \\($q)"}]}\'`',
     '자료 없이 물을 때와 자료를 넣었을 때의 답을 비교해 보세요. 답 끝의 [id] 가 search.py 가 찾은 청크 가운데 하나여야 합니다.',
     r'''cd /srv/lab
q=$(cat question.txt)
curl -s $OPENAI_BASE_URL/chat/completions -H "Authorization: Bearer $OPENAI_API_KEY" -H "Content-Type: application/json" \
  -d "$(jq -n --arg q "$q" '{model: "etude-mini", messages: [{role: "user", content: $q}]}')" | jq -r '.choices[0].message.content'   # 지어낸 답
python3 search.py "$q" > /tmp/ids.txt
ctx=$(jq -r --rawfile ids /tmp/ids.txt 'select(.id as $i | $ids | split("\n") | index($i)) | "[\(.id)] \(.text)"' chunks.jsonl)
jq -n --rawfile sys system.txt --arg ctx "$ctx" --arg q "$q" \
  '{model: "etude-mini", messages: [{role: "system", content: $sys}, {role: "user", content: "자료:\n\($ctx)\n\n질문: \($q)"}]}' > /tmp/req.json
curl -s $OPENAI_BASE_URL/chat/completions -H "Authorization: Bearer $OPENAI_API_KEY" -H "Content-Type: application/json" -d @/tmp/req.json \
  | jq -r '.choices[0].message.content' > answer.txt
cat answer.txt

# 모델은 받은 자료 안에서 답하고 출처를 붙인다. 자료 없이 물으면 같은 모델이 그럴듯한 답을 지어낸다''',
     S1,
     [chk('answer.txt 가 자료를 근거로 한 답(출처 포함)이다', f'[ "$(cat {L}/answer.txt)" = "$(cat /var/tmp/.lab_answer)" ]'),
      chk('정답 청크를 [id] 글 줄로 넣어 물었다', logq('any(.[]; .path == "/v1/chat/completions" and .status == 200 and ([.messages[]? | .content | strings] | join("\\n") | contains("[" + $src + "] ")))').replace("jq -se", "jq -se --rawfile src /var/tmp/.lab_src"))])

# ---- 실습 2: rag.py 완성
RAG_PY = '''import json, sys
from openai import OpenAI

SYSTEM = %s
client = OpenAI()
chunks = [json.loads(line) for line in open('/srv/lab/chunks.jsonl')]
vectors = [d.embedding for d in client.embeddings.create(model="etude-embed", input=[c["text"] for c in chunks]).data]


def search(question, k=3):
    q = client.embeddings.create(model="etude-embed", input=[question]).data[0].embedding
    pairs = sorted(((sum(x * y for x, y in zip(q, v)), i) for i, v in enumerate(vectors)), key=lambda p: (p[0], chunks[p[1]]["id"]), reverse=True)
    return [chunks[i] for _, i in pairs[:k]]


def build_messages(question, hits):
    # TODO: SYSTEM 을 system 메시지로, hits 를 "[id] 글" 줄로 이은 자료와 질문을 user 메시지로 넣는다
    return [{"role": "user", "content": question}]


def answer(question):
    hits = search(question)
    r = client.chat.completions.create(model="etude-mini", messages=build_messages(question, hits))
    return r.choices[0].message.content


print(answer(sys.argv[1]))
''' % repr(SYSTEM)
Q2 = ['연차 휴가는 매년 며칠 생기나요', '비밀번호는 며칠마다 바꿔야 하나요', 'VPN 접속이 자꾸 끊겨요', '출장 정산은 언제까지 신청하나요', '배포 뒤 오류율이 높으면 어떻게 하나요', '병가를 이틀 넘게 쓰면 무엇을 내나요']
EXP2 = {q: expect(q) for q in Q2}
for q, a in EXP2.items():
    assert a != NONE and a.endswith(']'), (q, a)
OFF = ['점심 메뉴 추천해 줘', '주말에 볼 영화 알려 줘']
for q in OFF:
    assert expect(q) == NONE, q
CHK2 = put('/var/tmp/.c2.py', r'''import random, subprocess, sys
E = %s
qs = sys.argv[1:] or sorted(E)
q = random.choice(qs)
out = subprocess.run(['python3', 'rag.py', q], cwd='/srv/lab', capture_output=True, text=True, timeout=20).stdout.strip()
sys.exit(0 if out == E.get(q, %r) else 1)
''' % (repr(EXP2), NONE))
S2 = setup(RAG_CONF, files={f'{L}/chunks.jsonl': CHUNKS, f'{L}/rag.py': RAG_PY})
b.nt('RAG 스크립트 완성하기',
     SERVER + '\n\n'
     '`python3 /srv/lab/rag.py "질문"` 은 위키 청크(`/srv/lab/chunks.jsonl`)에서 가까운 3개를 찾아 답하는 RAG 스크립트입니다. 검색과 LLM 호출은 되어 있지만 `build_messages` 가 질문만 보내고 있어, 위키와 상관없는 지어낸 답이 나옵니다. '
     '`TODO` 를 채워 SYSTEM 을 system 메시지로, 찾은 청크를 `[id] 글` 줄로 이은 자료와 질문을 user 메시지로 보내게 하세요.\n\n'
     '고친 뒤 `python3 /srv/lab/rag.py "VPN 접속이 자꾸 끊겨요"` 는 위키 문장과 출처 id 로, `python3 /srv/lab/rag.py "점심 메뉴 추천해 줘"` 는 "자료에서 찾을 수 없습니다." 로 답해야 합니다.',
     '빈칸 채우기 문제의 코드와 같은 모양입니다: context = "\\n".join(...), user 내용은 f"자료:\\n{context}\\n\\n질문: {question}".',
     r'''python3 - <<'EOF'
p = '/srv/lab/rag.py'
s = open(p).read()
s = s.replace("""    return [{"role": "user", "content": question}]""", """    context = "\\n".join(f"[{c['id']}] {c['text']}" for c in hits)
    return [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"자료:\\n{context}\\n\\n질문: {question}"}]""")
open(p, 'w').write(s)
EOF
python3 /srv/lab/rag.py "VPN 접속이 자꾸 끊겨요"
python3 /srv/lab/rag.py "점심 메뉴 추천해 줘"

# 검색(찾기)과 생성(답하기)을 잇는 부분이 프롬프트 조립이다. 위키에 없는 질문은 자료 없음으로 답한다''',
     S2,
     [chk('위키에 있는 질문에 자료 근거 답을 한다(1)', CHK2 + ' && python3 /var/tmp/.c2.py'),
      chk('위키에 있는 질문에 자료 근거 답을 한다(2)', CHK2 + ' && python3 /var/tmp/.c2.py'),
      chk('위키에 없는 질문에는 자료에서 찾을 수 없다고 한다', CHK2 + ' && python3 /var/tmp/.c2.py ' + ' '.join(f'"{q}"' for q in OFF))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    8: '''# 자료 줄마다 id 를 붙여야 답에 출처를 달 수 있다
```edit /srv/lab/rag.py
     # TODO: SYSTEM 을 system 메시지로, hits 를 "[id] 글" 줄로 이은 자료와 질문을 user 메시지로 넣는다
-    return [{"role": "user", "content": question}]
+    context = "\\n".join(f"[{c['id']}] {c['text']}" for c in hits)
+    return [{"role": "system", "content": SYSTEM},
+            {"role": "user", "content": f"자료:\\n{context}\\n\\n질문: {question}"}]
 
```

python3 /srv/lab/rag.py "VPN 접속이 자꾸 끊겨요"
python3 /srv/lab/rag.py "점심 메뉴 추천해 줘"

# 검색(찾기)과 생성(답하기)을 잇는 부분이 프롬프트 조립이다. 위키에 없는 질문은 자료 없음으로 답한다''',
})
