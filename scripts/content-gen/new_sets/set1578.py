import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
import json
from ai_lab import SERVER, gsetup, task, pychk, wiki_chunks, top_ids, rag_answer, WIKI
# 세트 1578: AI 단원 164(RAG) 세 번째 세트. 퀴즈 3 + 실습 3: 출처 확인, 토큰 예산 안에 담기, 작은 조각으로 찾고 문서째 주기.
# 겹침: 1556 은 출처를 붙이게 하기, 여기서는 붙은 출처가 진짜 넣은 자료인지 코드로 확인. 1557 은 top_k 고르기.

RAG_DOCS = [{"title": "OpenAI API 문서: Retrieval", "url": "https://platform.openai.com/docs/guides/retrieval"}]
NONE = '자료에서 찾을 수 없습니다.'
CH = wiki_chunks()
TEXT = {c[0]: c[3] for c in CH}
CHUNKS = ''.join(json.dumps({'id': c[0], 'text': c[3]}, ensure_ascii=False) + '\n' for c in CH)
RAG_RULE = {'if': {'system': '자료'}, 'rag': {'none': NONE}}
# 1578·1579 의 스크립트가 함께 쓰는 검색·질문 모듈. 앞 세트(1554~1557)에서 직접 만든 것과 같은 일을 한다
RAG_PY = r'''import json
from openai import OpenAI

client = OpenAI()
CHUNKS = [json.loads(line) for line in open("/srv/lab/chunks.jsonl")]      # {"id": "hr-leave#1", "text": "..."}


def embed(texts):
    return [d.embedding for d in client.embeddings.create(model="etude-embed", input=texts).data]


def search(question, k=3):
    """질문과 가까운 청크 k 개(가까운 순서)."""
    q, *vs = embed([question] + [c["text"] for c in CHUNKS])
    ranked = sorted(zip(CHUNKS, vs), key=lambda p: (sum(a * b for a, b in zip(q, p[1])), p[0]["id"]), reverse=True)
    return [c for c, _ in ranked[:k]]


def llm(system, user, **options):
    """모델에게 한 번 묻고 답 글을 받는다."""
    r = client.chat.completions.create(model="etude-mini", temperature=0, messages=[
        {"role": "system", "content": system}, {"role": "user", "content": user}], **options)
    return r.choices[0].message.content


def ask(question, chunks):
    """청크를 자료로 주고 질문에 답하게 한다."""
    context = "\n".join(f"[{c['id']}] {c['text']}" for c in chunks)
    return llm('아래 자료만 근거로 답하고 문장 끝에 출처 id 를 붙인다. 자료에 없으면 "자료에서 찾을 수 없습니다." 라고 답한다.', f"자료:\n{context}\n\n질문: {question}")
'''


def expect(q, k=3):
    a = rag_answer([f'[{i}] {TEXT[i]}' for i in top_ids(q, k=k)], q)
    assert a != NONE, q
    return a


b = SetBuilder(1578, 'RAG 3: 출처 확인, 토큰 예산, 작은 조각으로 찾고 문서째 주기',
               '모델이 붙인 출처가 정말 우리가 준 자료인지 코드로 확인하고, 정해 둔 토큰 안에 자료를 골라 담고, 문장 단위로 정확히 찾은 뒤 앞뒤가 다 있는 문서를 통째로 줍니다. '
               '퀴즈로 자료를 많이 넣을 때의 문제와 단계의 순서를 짚습니다.',
               'linux-ai', 'AI', 164, 52, '📚', RAG_DOCS, 1578)
b.use_case = '사내 챗봇이 없는 문서를 출처로 대거나, 자료를 너무 많이 넣어 비싸지거나, 앞뒤가 잘린 문단으로 답하는 일을 코드로 막을 수 있어요.'

b.choice('자료를 30개씩 넣었더니',
         '빠뜨리지 않으려고 검색 결과를 30개씩 프롬프트에 넣었습니다. 정답 문단은 늘 들어 있는데 답은 오히려 나빠졌습니다. 까닭으로 가장 알맞은 것은?',
         '정답 문단 하나가 나머지 29개 사이에 있을 때를 떠올려 보세요.',
         ['관련 없는 글이 정답을 가린다', '임베딩이 자료 수만큼 짧아진다', '30개부터는 출처를 못 붙인다', '검색이 정답 문단을 놓치게 된다'], 0,
         '모델은 받은 글을 모두 고르게 보지 못합니다. 관련 없는 글이 많으면 비슷해 보이는 틀린 문단에 끌리고, 특히 긴 입력의 가운데 있는 내용을 놓치기 쉽다고 알려져 있습니다. 비용과 지연도 늡니다. '
         '넉넉히 찾은 뒤 다시 순위를 매겨 몇 개만 넣는 것이 보통입니다. 이 문제에서는 정답이 이미 들어 있으니 검색이 놓친 것은 아닙니다.')
b.choice('문장으로 찾고 문서로 답하기',
         '문장 하나하나를 색인해 찾고, 모델에게는 그 문장이 든 문서를 통째로 주기로 했습니다. 이 방법이 노리는 것은?',
         '찾을 때 좋은 크기와 읽을 때 좋은 크기가 다릅니다.',
         ['찾기는 정확하게, 문맥은 넉넉하게', '색인에 드는 용량을 가장 작게', '질문을 임베딩하는 과정을 없애기', '모델이 출처를 달 필요가 없게'], 0,
         '작은 조각은 한 가지 내용만 담아 질문과 정확히 맞고, 큰 문서는 조건·예외처럼 앞뒤 내용이 함께 있어 답하기 좋습니다. 그래서 색인은 작게, 넣는 글은 크게 합니다(부모 문서 검색). 문장마다 벡터가 생겨 색인 용량은 오히려 늘고, 질문 임베딩과 출처는 여전히 필요합니다.')
b.order('넉넉히 찾아 좁혀서 답하기',
        '검색 결과를 두 단계로 고르는 RAG 의 순서를 놓으세요. 정밀한 채점은 느려서 후보에만 합니다.',
        '값싼 방법으로 넓게, 비싼 방법으로 좁게 갑니다.',
        ['남은 청크를 토큰 예산만큼 프롬프트에 담는다',
         '후보마다 질문과의 관련도를 정밀하게 채점해 다시 줄 세운다',
         '벡터 검색으로 후보 30개를 빠르게 찾는다',
         '답에 붙은 출처가 담은 청크인지 확인한다'],
        [2, 1, 0, 3],
        '빠른 벡터 검색으로 넓게 → 정밀한 채점(재정렬)으로 좁게 → 예산만큼 담아 묻기 → 출처 확인입니다. 정밀한 채점을 문서 전체에 하면 너무 느리고, 출처는 답이 나온 뒤에야 확인할 수 있습니다.')

# ---- 실습 1: 출처 확인
SK1, SOL1 = task('checked.py', r'''
import re, sys
from rag import ask, search

question = sys.argv[1]
hits = search(question, k=3)
answer = ask(question, hits)
#[
#? TODO: 답에 붙은 출처 id([hr-leave#2] 꼴)를 모두 뽑아, 하나도 없거나 hits 에 없는 id 가 섞여 있으면
#?       "출처 확인 실패" 를 찍고 종료 코드 2 로 끝낸다. "자료에서 찾을 수 없습니다." 라는 답은 출처가 없어도 그대로 찍는다.
if answer != "자료에서 찾을 수 없습니다.":
    cited = re.findall(r"\[([a-z-]+#\d+)\]", answer)
    given = [h["id"] for h in hits]
    if not cited or any(c not in given for c in cited):
        print("출처 확인 실패")
        sys.exit(2)
#]
print(answer)
''', '''cd /srv/lab
while read -r q; do echo "== $q"; python3 checked.py "$q"; done < questions.txt''',
                 '출처가 진짜라고 답까지 맞는 것은 아니다. 하지만 준 적 없는 자료를 댄 답은 지어낸 것이 분명하니 보여 주기 전에 막을 수 있다')
QV = ['휴가 신청은 언제까지 해야 하나요', '비밀번호를 몇 번 틀리면 잠기나요', '백업은 며칠 동안 보관하나요']
FAKE = [('연봉은 언제 올려 주나요', '연봉은 매년 3월에 정합니다. [hr-salary#7]'), ('주차 자리는 어디인가요', '주차는 지하 2층에 합니다. [ops-deploy#1]'),
        ('구내 식당은 몇 층인가요', '구내 식당은 1층입니다.'), ('명함은 어디서 신청하나요', f'{TEXT[top_ids("명함은 어디서 신청하나요")[0]]} [{top_ids("명함은 어디서 신청하나요")[0]}] 그리고 총무팀에 말하세요. [hr-card#1]')]
assert 'ops-deploy#1' not in top_ids(FAKE[1][0])
RULES1 = [{'if': {'last': 'user', 'match': '질문: ' + q}, 'say': a} for q, a in FAKE] + [{'if': {'last': 'user', 'match': '질문: 커피'}, 'say': NONE}, RAG_RULE]
S1 = gsetup(f'wconf({RULES1!r})\nans("ok", {({q: expect(q) for q in QV} | {"커피 머신은 누가 고치나요": NONE})!r})\nans("bad", {[q for q, _ in FAKE]!r})\n',
            files={'checked.py': SK1, 'rag.py': RAG_PY, 'chunks.jsonl': CHUNKS, 'questions.txt': '\n'.join(QV + [q for q, _ in FAKE] + ['커피 머신은 누가 고치나요']) + '\n'})
b.nt('붙은 출처가 진짜인지 확인하기',
     SERVER + '\n\n출처를 붙이라고 시키면 모델은 가끔 **준 적 없는 자료**를 출처로 답니다. `/srv/lab/questions.txt` 의 질문들을 `python3 /srv/lab/checked.py "질문"` 으로 돌려 보세요. `[hr-salary#7]` 처럼 없는 청크, 있지만 이번에 주지 않은 청크, 출처가 아예 없는 답이 섞여 있습니다. '
     '검색(`search`)과 질문(`ask`)은 `rag.py` 에 이미 있습니다.\n\n`TODO` 를 채우세요.\n'
     '- 답에서 `[hr-leave#2]` 꼴의 출처 id 를 모두 뽑습니다.\n- 하나도 없거나, 이번에 준 청크(`hits`)에 없는 id 가 하나라도 있으면 `출처 확인 실패` 를 찍고 종료 코드 2 로 끝냅니다.\n'
     '- 답이 정확히 `자료에서 찾을 수 없습니다.` 이면 출처가 없는 것이 맞으므로 그대로 찍습니다.\n\n'
     '파이썬 도움말: `re.findall(r"\\[([a-z-]+#\\d+)\\]", 글)` 은 대괄호 안의 id 를 목록으로 뽑고, `any(조건 for c in 목록)` 은 하나라도 맞으면 참, `[h["id"] for h in hits]` 는 준 청크의 id 목록.',
     '출처가 둘인 답도 있습니다. 하나가 진짜여도 다른 하나가 가짜면 막아야 합니다.',
     SOL1, S1,
     [chk('진짜 출처가 붙은 답과 "없다" 는 답은 그대로 찍는다', pychk('c1', 'for q, a in J("ok").items(): assert out("checked.py", q) == a')),
      chk('지어낸 출처나 출처 없는 답은 막는다', pychk('c2', 'for q in J("bad"):\n    p = run("checked.py", q); assert p.returncode == 2 and p.stdout.strip() == "출처 확인 실패", q'))])

# ---- 실습 2: 토큰 예산 안에 담기
SK2, SOL2 = task('budget.py', r'''
import json, sys, urllib.request
from rag import ask, search

BUDGET = 100          # 자료에 쓸 토큰 한도


def tokens(text):
    req = urllib.request.Request("http://127.0.0.1:8080/tokenize", json.dumps({"text": text}).encode())
    return json.load(urllib.request.urlopen(req))["count"]


def pack(chunks, budget):
    """가까운 순서의 청크에서 예산 안에 들어가는 것만 골라 돌려준다."""
    #[
    #? TODO: 앞에서부터 보며 "[id] 글" 줄의 토큰 수가 남은 예산 안이면 담고 그만큼 뺀다.
    #?       들어가지 않는 청크는 건너뛰고 다음 것을 본다(뒤의 짧은 청크가 들어갈 수 있다).
    #= return chunks
    picked, left = [], budget
    for c in chunks:
        n = tokens(f"[{c['id']}] {c['text']}")
        if n <= left:
            picked.append(c)
            left -= n
    return picked
    #]


if __name__ == "__main__":
    question = sys.argv[1]
    chosen = pack(search(question, k=8), BUDGET)
    print("담은 청크:", ", ".join(c["id"] for c in chosen), file=sys.stderr)
    print(ask(question, chosen))
''', 'python3 /srv/lab/budget.py "휴가 신청은 언제까지 해야 하나요"',
                 '개수(top_k)로만 자르면 긴 청크가 걸린 날 한도를 넘는다. 토큰으로 세면 비용이 일정하고, 질문과 답이 들어갈 자리도 늘 남는다')
S2 = gsetup(f'wconf([{RAG_RULE!r}], models={{"etude-mini": {{"context": 300}}}})\nans("ok", {({q: expect(q) for q in QV})!r})\n', files={'budget.py': SK2, 'rag.py': RAG_PY, 'chunks.jsonl': CHUNKS})
b.nt('토큰 예산 안에 자료 담기',
     SERVER + ' 이 문제의 `etude-mini` 는 컨텍스트 한도가 300 토큰입니다.\n\n`python3 /srv/lab/budget.py "휴가 신청은 언제까지 해야 하나요"` 는 검색한 청크 8개를 다 넣어 `context_length_exceeded` 로 멈춥니다. '
     '`pack(청크들, 예산)` 의 `TODO` 를 채워 자료를 100 토큰(`BUDGET`) 안에서 고르세요.\n\n'
     '- 청크는 질문과 가까운 순서로 옵니다. 앞에서부터 보며, 프롬프트에 들어갈 줄 `[id] 글` 의 토큰 수가 남은 예산 **안이면**(같아도 됨) 담고 그만큼 뺍니다.\n- 안 들어가는 청크는 건너뛰고 계속 봅니다.\n\n'
     '토큰 수는 `tokens(글)` 로 셉니다. 파이썬 도움말: `f"[{c[\'id\']}] {c[\'text\']}"` 는 줄 만들기, `목록.append(값)` 은 더하기, `left -= n` 은 빼기.',
     '큰 것이 안 들어간다고 거기서 멈추면 뒤의 작은 것을 놓칩니다. 줄에 붙는 [id] 도 토큰입니다.',
     SOL2, S2,
     [chk('예산 안에서 답이 나온다', pychk('c1', 'for q, a in J("ok").items(): assert out("budget.py", q) == a')),
      chk('앞에서부터 들어가는 청크를 빠짐없이 담는다', pychk('c2', r'''
sys.path.insert(0, L); import random, budget
from fake_llm import count_tokens
for _ in range(6):
    cs = random.sample(budget.search("휴가", k=17), 9); B = random.randint(60, 160); e, left = [], B
    for c in cs:
        n = count_tokens(f"[{c['id']}] {c['text']}")
        if n <= left: e.append(c["id"]); left -= n
    assert [c["id"] for c in budget.pack(cs, B)] == e
c = cs[0]; assert len(budget.pack([c], count_tokens(f"[{c['id']}] {c['text']}"))) == 1'''))])

# ---- 실습 3: 문장으로 찾고 문서째 주기
SENTS = [(f'{did}/{i + 1}', did, p) for did, _, _, ps in WIKI for i, p in enumerate(ps)]
PARENTS = {did: f'{title}: ' + ' '.join(ps) for did, _, title, ps in WIKI}
SK3, SOL3 = task('parent.py', r'''
import json, sys
import rag

rag.CHUNKS = [json.loads(line) for line in open("/srv/lab/sentences.jsonl")]     # {"id": "hr-leave/1", "parent": "hr-leave", "text": 문장}
parents = json.load(open("/srv/lab/parents.json"))                              # 문서 id -> 문서 전체 글


def parent_chunks(question):
    hits = rag.search(question, k=4)
    #[
    #? TODO: hits 의 문장이 든 문서를 가까운 순서로, 같은 문서는 한 번만, 앞의 두 개까지 골라
    #?       [{"id": 문서 id, "text": 문서 전체 글}, ...] 로 돌려준다
    #= return hits
    order = []
    for h in hits:
        if h["parent"] not in order:
            order.append(h["parent"])
    return [{"id": p, "text": parents[p]} for p in order[:2]]
    #]


if __name__ == "__main__":
    print(rag.ask(sys.argv[1], parent_chunks(sys.argv[1])))
''', 'python3 /srv/lab/parent.py "비밀번호를 몇 번 틀리면 잠기나요"',
                 '찾는 단위와 읽는 단위를 나누면 "30분 동안 잠긴다" 옆의 "급하면 헬프데스크" 까지 함께 들어간다. 문서가 아주 길면 문서 대신 앞뒤 문단까지만 넓힌다')
S3 = gsetup(f'wconf([{RAG_RULE!r}])\n', files={'parent.py': SK3, 'rag.py': RAG_PY, 'chunks.jsonl': CHUNKS,
            'sentences.jsonl': ''.join(json.dumps({'id': i, 'parent': p, 'text': t}, ensure_ascii=False) + '\n' for i, p, t in SENTS), 'parents.json': json.dumps(PARENTS, ensure_ascii=False, indent=1) + '\n'})
REF3 = 'S = jl(L + "/sentences.jsonl"); P = json.load(open(L + "/parents.json"))\nfrom fake_llm import embed\ndef ref(q):\n    v = embed(q); s = sorted(S, key=lambda x: (sum(a * b for a, b in zip(v, embed(x["text"]))), x["id"]), reverse=True)[:4]\n    return list(dict.fromkeys(x["parent"] for x in s))[:2]\n'
b.nt('문장으로 찾고 문서째 주기',
     SERVER + '\n\n`/srv/lab/sentences.jsonl` 은 사내 위키를 문장 단위로 나눈 색인이고, 각 문장이 든 문서 id 가 `parent` 에 있습니다. `parents.json` 에는 문서 전체 글이 있습니다. '
     '`python3 /srv/lab/parent.py "비밀번호를 몇 번 틀리면 잠기나요"` 는 지금 문장만 자료로 주어, 같은 문서의 앞뒤 내용이 빠집니다.\n\n'
     '`TODO` 를 채워, 찾은 문장 대신 그 문장이 든 **문서 전체**를 자료로 주세요.\n- 찾은 문장의 순서대로 문서를 고르고, 같은 문서는 한 번만 넣습니다.\n- 문서는 두 개까지만 씁니다.\n- 돌려주는 꼴은 `[{"id": "it-password", "text": 문서 글}, …]` 입니다.\n\n'
     '보낸 자료는 `tail -1 /var/log/etude-ai/requests.jsonl | jq -r \'.messages[1].content\'` 로 볼 수 있습니다. 파이썬 도움말: `if 값 not in 목록:` 은 아직 없을 때만, `목록[:2]` 는 앞의 두 개.',
     '문서 id 만 순서대로 모으는 목록을 먼저 만들고, 그다음 글을 붙이세요.',
     SOL3, S3,
     [chk('찾은 문장의 문서를 순서대로 한 번씩, 두 개까지 고른다', pychk('c1', REF3 + r'''
sys.path.insert(0, L); import parent
for q in ("비밀번호를 몇 번 틀리면 잠기나요", "휴가 신청은 언제까지 해야 하나요", "배포는 무슨 요일에 하나요", "디스크가 가득 차면"):
    assert parent.parent_chunks(q) == [{"id": p, "text": P[p]} for p in ref(q)], q''')),
      chk('모델에게 문서 전체를 자료로 보냈다', pychk('c2', REF3 + r'''
q = "비밀번호를 몇 번 틀리면 잠기나요"; clear(); a = out("parent.py", q); u = chat()[-1]["messages"][-1]["content"]
assert "[it-password]" in a and all(u.count(f"[{p}] {P[p]}") == 1 for p in ref(q))'''))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    4: '''# 답에서 [문서#번호] 를 모두 뽑아 넘겨준 자료의 id 인지 견준다
```edit /srv/lab/checked.py
 answer = ask(question, hits)
-# TODO: 답에 붙은 출처 id([hr-leave#2] 꼴)를 모두 뽑아, 하나도 없거나 hits 에 없는 id 가 섞여 있으면
-#       "출처 확인 실패" 를 찍고 종료 코드 2 로 끝낸다. "자료에서 찾을 수 없습니다." 라는 답은 출처가 없어도 그대로 찍는다.
+if answer != "자료에서 찾을 수 없습니다.":
+    cited = re.findall(r"\\[([a-z-]+#\\d+)\\]", answer)
+    given = [h["id"] for h in hits]
+    if not cited or any(c not in given for c in cited):
+        print("출처 확인 실패")
+        sys.exit(2)
 print(answer)
```

cd /srv/lab
while read -r q; do echo "== $q"; python3 checked.py "$q"; done < questions.txt

# 출처가 진짜라고 답까지 맞는 것은 아니다. 하지만 준 적 없는 자료를 댄 답은 지어낸 것이 분명하니 보여 주기 전에 막을 수 있다''',
    5: '''# 앞에서부터 담되, 넘치는 청크는 건너뛰고 다음 것을 본다
```edit /srv/lab/budget.py
     ""\"가까운 순서의 청크에서 예산 안에 들어가는 것만 골라 돌려준다.""\"
-    # TODO: 앞에서부터 보며 "[id] 글" 줄의 토큰 수가 남은 예산 안이면 담고 그만큼 뺀다.
-    #       들어가지 않는 청크는 건너뛰고 다음 것을 본다(뒤의 짧은 청크가 들어갈 수 있다).
-    return chunks
+    picked, left = [], budget
+    for c in chunks:
+        n = tokens(f"[{c['id']}] {c['text']}")
+        if n <= left:
+            picked.append(c)
+            left -= n
+    return picked
 
```

python3 /srv/lab/budget.py "휴가 신청은 언제까지 해야 하나요"

# 개수(top_k)로만 자르면 긴 청크가 걸린 날 한도를 넘는다. 토큰으로 세면 비용이 일정하고, 질문과 답이 들어갈 자리도 늘 남는다''',
    6: '''# 가까운 순서를 지키며 같은 문서는 한 번만 적고, 앞의 두 문서를 통째로 준다
```edit /srv/lab/parent.py
     hits = rag.search(question, k=4)
-    # TODO: hits 의 문장이 든 문서를 가까운 순서로, 같은 문서는 한 번만, 앞의 두 개까지 골라
-    #       [{"id": 문서 id, "text": 문서 전체 글}, ...] 로 돌려준다
-    return hits
+    order = []
+    for h in hits:
+        if h["parent"] not in order:
+            order.append(h["parent"])
+    return [{"id": p, "text": parents[p]} for p in order[:2]]
 
```

python3 /srv/lab/parent.py "비밀번호를 몇 번 틀리면 잠기나요"

# 찾는 단위와 읽는 단위를 나누면 "30분 동안 잠긴다" 옆의 "급하면 헬프데스크" 까지 함께 들어간다. 문서가 아주 길면 문서 대신 앞뒤 문단까지만 넓힌다''',
})

if __name__ == '__main__':
    preview(b)
