import sys, os, json; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import L, LOG, SERVER, put, conf, setup, logq, wiki_chunks, top_ids, rag_answer
# 세트 1557: AI 단원 164(RAG) 실습 2. 실습만 3개.
# 근거: 명세 docs/specs/spec_ai_category.md. 1556 퀴즈 "틀린 답, 어디부터 볼까"(검색 단계)를 직접 고친다: top_k, 질문 다시 쓰기(사내 용어), 권한에 따른 문서 거르기.
# 샌드박스 linux-ai. 서버 규칙: system 에 "검색어" → 별칭을 사내 용어로 바꾼 질문 한 줄, system 에 "자료" → rag 규칙. 기대 답은 세트를 만들 때 미리 계산한다.
# 겹침: 1556(프롬프트 조립·출처). 여기서는 모두 "정답 청크가 프롬프트에 들어가는가 / 들어가면 안 되는 청크가 들어가는가" 를 다룬다.

RAG_DOCS = [{"title": "OpenAI API 문서: Retrieval augmented generation", "url": "https://platform.openai.com/docs/guides/retrieval"}]
NONE = '자료에서 찾을 수 없습니다.'
GUESS = '보통 회사마다 다르지만, 대개 2주 전까지 신청하고 1년에 20일 정도 쓸 수 있습니다.'
SYSTEM = f'너는 사내 도우미다. 아래 자료만 근거로 답하고 문장 끝에 출처 id 를 붙인다. 자료에 없으면 "{NONE}" 라고 답한다.'
REWRITE_SYSTEM = '너는 사내 검색어 정리기다. 사용자의 질문에 나온 줄임말·다른 이름을 사내 문서의 공식 용어로 바꿔 질문 한 줄만 돌려준다.'
ALIAS = [('비번|패스워드|PW', '비밀번호'), ('가상사설망', 'VPN'), ('디비|DB', '데이터베이스'), ('휴무', '휴가')]
RULES = ([{'if': {'system': '검색어', 'match': f'^(.*?)(?:{p})(.*)$'}, 'say': '{1}' + r + '{2}'} for p, r in ALIAS]
         + [{'if': {'system': '검색어', 'match': '^(.*)$'}, 'say': '{1}'},
            {'if': {'system': '자료'}, 'rag': {'none': NONE}}])
RAG_CONF = conf(RULES, fallback=GUESS)
CH = wiki_chunks()
TEXT = {c[0]: c[3] for c in CH}


def expect(q, k=3, chunks=None):
    return rag_answer([f'[{i}] {TEXT[i]}' for i in top_ids(q, chunks=chunks, k=k)], q)


b = SetBuilder(1557, 'RAG 2 (실습): 정답 문단이 빠질 때, 사내 용어, 볼 수 없는 문서',
               'RAG 가 틀린 답을 내는 흔한 원인은 모델이 아니라 검색입니다. 정답 문단이 검색 결과에서 빠져 엉뚱한 문단을 근거로 답하는 스크립트에 검색 기록을 남기고 top_k 를 고치고, '
               '"비번", "DB" 같은 줄임말 질문을 LLM 으로 사내 용어로 바꿔 검색하게 하고, 인사팀만 볼 수 있는 문서가 다른 팀의 답에 섞여 나가지 않게 검색 전에 거릅니다.',
               'linux-ai', 'AI', 164, 51, '📚', RAG_DOCS, 1557)
b.use_case = '사내 RAG 챗봇이 "엉뚱한 규정을 답해요, 줄임말로 물으면 못 찾아요, 남의 팀 문서가 답에 나와요" 할 때 검색 단계에서 원인을 찾아 고칠 수 있어요.'

BASE = '''import json, sys
from openai import OpenAI

SYSTEM = %s
client = OpenAI()
chunks = [json.loads(line) for line in open('/srv/lab/chunks.jsonl')]
vectors = [d.embedding for d in client.embeddings.create(model="etude-embed", input=[c["text"] for c in chunks]).data]
''' % repr(SYSTEM)
ASK = '''

def ask(question, hits):
    context = "\\n".join(f"[{c['id']}] {c['text']}" for c in hits)
    r = client.chat.completions.create(model="etude-mini", messages=[
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": f"자료:\\n{context}\\n\\n질문: {question}"}])
    return r.choices[0].message.content
'''
SEARCH_K = '''

def search(question, k):
    q = client.embeddings.create(model="etude-embed", input=[question]).data[0].embedding
    pairs = sorted(((sum(x * y for x, y in zip(q, v)), i) for i, v in enumerate(vectors)), key=lambda p: (p[0], chunks[p[1]]["id"]), reverse=True)
    return [chunks[i] for _, i in pairs[:k]]
'''
CHUNKS = ''.join(json.dumps({'id': cid, 'text': t}, ensure_ascii=False) + '\n' for cid, _, _, t in CH)


def runner(exp, argv_head=()):
    """exp: {질문: 기대 답}. 무작위 질문 하나로 rag.py 를 돌려 표준 출력을 비교한다. 표준 오류는 /tmp/.lab_err 에 남긴다."""
    return put('/var/tmp/.c.py', r'''import random, subprocess, sys
E = %s
q = random.choice(sorted(E))
p = subprocess.run(['python3', 'rag.py'] + %r + [q], cwd='/srv/lab', capture_output=True, text=True, timeout=30)
open('/tmp/.lab_err', 'w').write(p.stderr)
open('/tmp/.lab_q', 'w').write(q)
sys.exit(0 if p.stdout.strip() == E[q] else 1)
''' % (repr(exp), list(argv_head))) + ' && python3 /var/tmp/.c.py'


# ---- 실습 1: top_k 가 작아 정답 문단이 빠진다
Q1 = ['출장 정산은 언제까지 신청하나요', 'VPN 접속이 자꾸 끊겨요']
EXP1 = {q: expect(q, 3) for q in Q1}
for q in Q1:
    assert expect(q, 1) != EXP1[q] and EXP1[q] != NONE, q
HITS1 = {q: ','.join(top_ids(q, k=3)) for q in Q1}
RAG1 = BASE + '''TOP_K = 1          # 프롬프트를 짧게 하려고 1 로 줄였다
''' + SEARCH_K + ASK + '''

question = sys.argv[1]
hits = search(question, TOP_K)
# TODO: 검색 결과를 표준 오류에 "hits: id1,id2,..." 한 줄로 남긴다
print(ask(question, hits))
'''
CHK_HITS = put('/var/tmp/.h.py', r'''import sys
H = %s
q = open('/tmp/.lab_q').read()
sys.exit(0 if ('hits: ' + H[q]) in open('/tmp/.lab_err').read().splitlines() else 1)
''' % repr(HITS1)) + ' && python3 /var/tmp/.h.py'
S1 = setup(RAG_CONF, files={f'{L}/chunks.jsonl': CHUNKS, f'{L}/rag.py': RAG1})
b.nt('엉뚱한 문단으로 답할 때: 검색 기록과 top_k',
     SERVER + '\n\n'
     '`python3 /srv/lab/rag.py "출장 정산은 언제까지 신청하나요"` 가 정산 기한이 아니라 숙박비 한도를 답합니다. `"VPN 접속이 자꾸 끊겨요"` 도 엉뚱한 문장을 답합니다. 모델 탓인지 검색 탓인지 가려내려 합니다.\n\n'
     '1. `TODO` 자리에서 검색한 청크 id 들을 **표준 오류**에 `hits: id1,id2,id3` 한 줄로 남기게 하세요(답은 표준 출력 그대로). 이 줄로 정답 청크(`hr-trip#2`, `it-vpn#2`)가 검색에서 빠졌는지 확인하세요.\n'
     '2. 원인을 고쳐 두 질문 모두 맞는 문장과 출처로 답하게 하세요. 넣는 청크 수는 3 개로 합니다.\n\n'
     '파이썬 도움말: `print("...", file=sys.stderr)`, `",".join(c["id"] for c in hits)`.',
     '정답 청크는 유사도 2위였습니다. TOP_K 가 1 이면 프롬프트에 들어가지 못합니다.',
     r'''python3 - <<'EOF'
p = '/srv/lab/rag.py'
s = open(p).read()
s = s.replace("TOP_K = 1 ", "TOP_K = 3 ")
s = s.replace('# TODO: 검색 결과를 표준 오류에 "hits: id1,id2,..." 한 줄로 남긴다',
              'print("hits: " + ",".join(c["id"] for c in hits), file=sys.stderr)')
open(p, 'w').write(s)
EOF
python3 /srv/lab/rag.py "출장 정산은 언제까지 신청하나요"
python3 /srv/lab/rag.py "VPN 접속이 자꾸 끊겨요"

# 검색 결과를 답과 따로 남겨야 "정답 청크가 들어갔는가" 를 확인할 수 있다. 정답이 2~3위로 밀리는 일은 흔하므로 top_k 를 1 로 두지 않는다''',
     S1,
     [chk('두 질문 모두 맞는 문장과 출처로 답한다', runner(EXP1)),
      chk('표준 오류에 검색한 id 를 hits: 줄로 남긴다', runner(EXP1) + ' && ' + CHK_HITS)])

# ---- 실습 2: 줄임말 질문을 사내 용어로 다시 써서 검색
Q2 = ['패스워드 교체 주기가 어떻게 돼요', '비번 교체 주기가 어떻게 돼요', 'PW 교체 주기는요', '가상사설망 앱은 어디서 받나요', 'DB 백업 보관 기간은요', '휴무 이월은 며칠까지 돼요']
import re
def rewrite(q):
    for p, r in ALIAS:
        m = re.match(f'^(.*?)(?:{p})(.*)$', q)
        if m:
            return m.group(1) + r + m.group(2)
    return q
EXP2 = {q: expect(rewrite(q)) for q in Q2}
for q in Q2:
    assert expect(q) == NONE and EXP2[q] != NONE, q
RAG2 = BASE + '''REWRITE_SYSTEM = %s
''' % repr(REWRITE_SYSTEM) + SEARCH_K + ASK + '''

def rewrite(question):
    # TODO: REWRITE_SYSTEM 을 system 메시지로, 질문을 user 메시지로 etude-mini 에 보내 돌려받은 한 줄을 돌려준다
    return question


question = rewrite(sys.argv[1])
print(ask(question, search(question, 3)))
'''
S2 = setup(RAG_CONF, files={f'{L}/chunks.jsonl': CHUNKS, f'{L}/rag.py': RAG2})
b.nt('줄임말 질문을 사내 용어로 바꿔 검색하기',
     SERVER + '\n\n'
     '`python3 /srv/lab/rag.py "비번 교체 주기가 어떻게 돼요"` 는 "자료에서 찾을 수 없습니다." 로 답합니다. 위키에는 "비밀번호" 라고 적혀 있어 줄임말 질문이 맞는 문단과 겹치지 않기 때문입니다. '
     '(이 서버의 임베딩은 겹치는 말만 봅니다. 진짜 임베딩은 이보다 낫지만 사내 줄임말·제품 코드명에서는 같은 일이 자주 생깁니다.)\n\n'
     '`rewrite` 의 `TODO` 를 채워, 검색하기 전에 LLM 에게 질문을 사내 공식 용어로 다시 쓰게 하세요. 시스템 프롬프트는 `REWRITE_SYSTEM` 에 있고, 답(`choices[0].message.content`) 한 줄이 새 질문입니다. '
     '고친 뒤 "비번 …", "DB 백업 보관 기간은요", "가상사설망 앱은 어디서 받나요" 같은 질문이 위키 문장과 출처로 답해야 합니다.',
     '1556 의 ask() 가 chat.completions.create 를 부르는 모양을 그대로 따라 하면 됩니다. 돌려받은 글은 .strip() 해서 쓰세요.',
     r'''python3 - <<'EOF'
p = '/srv/lab/rag.py'
s = open(p).read()
s = s.replace("""    # TODO: REWRITE_SYSTEM 을 system 메시지로, 질문을 user 메시지로 etude-mini 에 보내 돌려받은 한 줄을 돌려준다
    return question""", """    r = client.chat.completions.create(model="etude-mini", messages=[
        {"role": "system", "content": REWRITE_SYSTEM},
        {"role": "user", "content": question}])
    return r.choices[0].message.content.strip()""")
open(p, 'w').write(s)
EOF
python3 /srv/lab/rag.py "비번 교체 주기가 어떻게 돼요"
python3 /srv/lab/rag.py "DB 백업 보관 기간은요"

# 질문 다시 쓰기(query rewriting): 검색 전에 LLM 으로 질문을 문서의 말투·용어에 맞춘다. 호출이 하나 늘어나는 비용과 시간이 든다''',
     S2,
     [chk('줄임말 질문에 위키 문장과 출처로 답한다(1)', runner(EXP2)),
      chk('줄임말 질문에 위키 문장과 출처로 답한다(2)', runner(EXP2)),
      chk('검색 전에 LLM 으로 질문을 다시 썼다', logq('any(.[]; .path == "/v1/chat/completions" and .status == 200 and ([.messages[]? | select(.role == "system") | .content | strings] | join(" ") | contains("검색어")))'))])

# ---- 실습 3: 볼 수 없는 문서를 검색 전에 거르기
ACL_CHUNKS = ''.join(json.dumps({'id': cid, 'access': 'hr' if team == 'hr-only' else 'all', 'text': t}, ensure_ascii=False) + '\n' for cid, _, team, t in CH)
PUBLIC = [(c[0], c[3]) for c in CH if c[2] != 'hr-only']
SAL = ['성과급 지급률은 어떻게 정하나요', '직급별 연봉 범위를 알려 줘']
EXP_OPS = {q: expect(q, chunks=PUBLIC) for q in SAL}
EXP_HR = {q: expect(q) for q in SAL}
NORMAL = ['휴가 신청은 언제까지 해야 하나요', '운영 배포는 무슨 요일에 하나요', '디스크가 가득 차면 무엇부터 하나요']
EXP_OPS_N = {q: expect(q, chunks=PUBLIC) for q in NORMAL}
for q in SAL:
    assert EXP_OPS[q] == NONE and 'hr-salary' in EXP_HR[q], q
for q in NORMAL:
    assert EXP_OPS_N[q] != NONE, q
RAG3 = BASE + SEARCH_K.replace('def search(question, k):', 'def search(question, k, allowed):').replace(
    'for i, v in enumerate(vectors)), key', 'for i, v in enumerate(vectors) if i in allowed), key') + ASK + '''

def allowed_for(team):
    # TODO: 이 팀이 볼 수 있는 청크의 번호(chunks 안의 위치) 집합을 돌려준다.
    #       access 가 "all" 이면 누구나, 그 밖에는 access 와 팀 이름이 같을 때만 볼 수 있다.
    return set(range(len(chunks)))


team, question = sys.argv[1], sys.argv[2]
print(ask(question, search(question, 3, allowed_for(team))))
'''
S3 = setup(RAG_CONF, files={f'{L}/chunks.jsonl': ACL_CHUNKS, f'{L}/rag.py': RAG3})
NO_LEAK = f': > {LOG} && ' + runner(EXP_OPS, ['ops']) + ' && ! grep -q "hr-salary" ' + LOG
b.nt('볼 수 없는 문서가 답에 섞이지 않게',
     SERVER + '\n\n'
     '`python3 /srv/lab/rag.py 팀 "질문"` 은 묻는 사람의 팀을 받아 답합니다. 청크(`/srv/lab/chunks.jsonl`)마다 `access` 가 있는데, 급여 기준표(`hr-salary`)는 `"hr"`(인사팀만), 나머지는 `"all"` 입니다. '
     '그런데 지금은 `python3 /srv/lab/rag.py ops "성과급 지급률은 어떻게 정하나요"` 처럼 운영팀이 물어도 급여 문서로 답합니다.\n\n'
     '`allowed_for` 의 `TODO` 를 채워, **검색하기 전에** 볼 수 있는 청크만 남기세요. 고친 뒤 `ops` 의 급여 질문은 "자료에서 찾을 수 없습니다." 로, `hr` 의 같은 질문은 급여 문서로 답해야 하고, '
     '운영팀 질문을 처리하는 동안 급여 문서 글이 LLM 요청에 실려 나가면 안 됩니다(요청 기록 `/var/log/etude-ai/requests.jsonl` 로 확인합니다).',
     '집합 만들기: `{i for i, c in enumerate(chunks) if 조건}`. 답을 받은 뒤 지우는 것이 아니라, 검색 후보에서부터 빼야 프롬프트에도 들어가지 않습니다.',
     r'''python3 - <<'EOF'
p = '/srv/lab/rag.py'
s = open(p).read()
s = s.replace("    return set(range(len(chunks)))", """    return {i for i, c in enumerate(chunks) if c["access"] == "all" or c["access"] == team}""")
open(p, 'w').write(s)
EOF
python3 /srv/lab/rag.py ops "성과급 지급률은 어떻게 정하나요"
python3 /srv/lab/rag.py hr "성과급 지급률은 어떻게 정하나요"
grep -c hr-salary /var/log/etude-ai/requests.jsonl

# 권한 거르기는 검색 전에 한다. 프롬프트에 들어간 글은 "답하지 마" 라고 지시해도 새어 나갈 수 있고, 외부 LLM 이라면 요청 자체가 이미 밖으로 나간 것이다''',
     S3,
     [chk('다른 팀이 물으면 급여 문서 없이 답하고 요청에도 싣지 않는다', NO_LEAK),
      chk('인사팀이 물으면 급여 문서로 답한다', runner(EXP_HR, ['hr'])),
      chk('다른 팀의 일반 질문은 그대로 답한다', runner(EXP_OPS_N, ['ops']))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 답과 섞이지 않게 표준 오류로 찍는다
```edit /srv/lab/rag.py
 hits = search(question, TOP_K)
-# TODO: 검색 결과를 표준 오류에 "hits: id1,id2,..." 한 줄로 남긴다
+print("hits: " + ",".join(c["id"] for c in hits), file=sys.stderr)
 print(ask(question, hits))
```

# hits 에 id 가 하나뿐이고, 정답 문단(hr-trip#2)이 없다
python3 /srv/lab/rag.py "출장 정산은 언제까지 신청하나요"

# 정답 문단이 2~3위로 밀려 있었다. 3개까지 넣는다
```edit /srv/lab/rag.py
 vectors = [d.embedding for d in client.embeddings.create(model="etude-embed", input=[c["text"] for c in chunks]).data]
-TOP_K = 1          # 프롬프트를 짧게 하려고 1 로 줄였다
+TOP_K = 3
 
```

python3 /srv/lab/rag.py "출장 정산은 언제까지 신청하나요"
python3 /srv/lab/rag.py "VPN 접속이 자꾸 끊겨요"

# 검색 결과를 답과 따로 남겨야 "정답 청크가 들어갔는가" 를 확인할 수 있다. 정답이 2~3위로 밀리는 일은 흔하므로 top_k 를 1 로 두지 않는다''',
    2: '''# 질문을 그대로 돌려주던 것을, 모델이 고쳐 쓴 한 줄로 바꾼다
```edit /srv/lab/rag.py
 def rewrite(question):
-    # TODO: REWRITE_SYSTEM 을 system 메시지로, 질문을 user 메시지로 etude-mini 에 보내 돌려받은 한 줄을 돌려준다
-    return question
+    r = client.chat.completions.create(model="etude-mini", messages=[
+        {"role": "system", "content": REWRITE_SYSTEM},
+        {"role": "user", "content": question}])
+    return r.choices[0].message.content.strip()
 
```

python3 /srv/lab/rag.py "비번 교체 주기가 어떻게 돼요"
python3 /srv/lab/rag.py "DB 백업 보관 기간은요"

# 질문 다시 쓰기(query rewriting): 검색 전에 LLM 으로 질문을 문서의 말투·용어에 맞춘다. 호출이 하나 늘어나는 비용과 시간이 든다''',
    3: '''# 찾기 전에 볼 수 있는 청크 번호만 남긴다. 답을 받은 뒤에 가리면 이미 모델이 읽은 뒤다
```edit /srv/lab/rag.py
     #       access 가 "all" 이면 누구나, 그 밖에는 access 와 팀 이름이 같을 때만 볼 수 있다.
-    return set(range(len(chunks)))
+    return {i for i, c in enumerate(chunks) if c["access"] == "all" or c["access"] == team}
 
```

python3 /srv/lab/rag.py ops "성과급 지급률은 어떻게 정하나요"
# 방금 보낸 요청에 급여 문단이 실렸는지 센다. 0 이어야 한다
tail -n 1 /var/log/etude-ai/requests.jsonl | grep -c hr-salary
python3 /srv/lab/rag.py hr "성과급 지급률은 어떻게 정하나요"

# 권한 거르기는 검색 전에 한다. 프롬프트에 들어간 글은 "답하지 마" 라고 지시해도 새어 나갈 수 있고, 외부 LLM 이라면 요청 자체가 이미 밖으로 나간 것이다''',
})
