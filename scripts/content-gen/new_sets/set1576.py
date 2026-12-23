import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import SERVER, gsetup, task, pychk, wiki_chunks
# 세트 1576: AI 단원 163(임베딩과 벡터 검색) 세 번째 세트. 퀴즈 3 + 실습 3: 키워드 검색과 섞기(RRF), 겹치는 청크, 거의 같은 문서 거르기.
# 겹침: 1555 실습 1 은 문단 나누기, 여기는 문장 창을 겹쳐 나누기. 점수가 같을 때의 순서는 문제 글에 id 순으로 못 박는다.

EMB_DOCS = [{"title": "OpenAI API 문서: Embeddings", "url": "https://platform.openai.com/docs/guides/embeddings"}]
b = SetBuilder(1576, '임베딩과 벡터 검색 3: 키워드와 섞기, 겹쳐 나누기, 같은 문서 거르기',
               '오류 코드처럼 글자가 정확히 맞아야 하는 질문을 위해 벡터 검색과 키워드 검색의 순위를 합치고, 문장이 청크 경계에서 끊기지 않게 겹쳐 나누고, 거의 같은 문서를 유사도로 찾아 거릅니다. '
               '퀴즈로 벡터 검색이 약한 질문과 임베딩 모델을 바꾸는 순서를 짚습니다.',
               'linux-ai', 'AI', 163, 42, '🧭', EMB_DOCS, 1576)
b.use_case = '사내 문서 검색이 "오류 코드로 찾으면 엉뚱한 글이 나와요, 같은 문서만 세 개 나와요" 할 때 검색과 색인 양쪽에서 고칠 수 있어요.'

b.choice('벡터 검색이 약한 질문',
         '벡터 검색만 쓰는 사내 검색에서 특히 결과가 나쁘기 쉬워, 키워드 검색을 함께 쓰는 것이 좋은 질문은?',
         '뜻이 비슷한 글이 아니라 바로 그 글자가 든 글을 찾아야 하는 질문을 고르세요.',
         ['"E-4017 이 뭐예요?"', '"집에서 일하는 법"', '"쉬는 날 규정 있어?"', '"화면이 느려졌어요"'], 0,
         '오류 코드·제품 번호·사람 이름은 뜻이 거의 없는 글자라, 임베딩이 "E-4017" 과 "E-4071" 을 비슷하게 볼 수 있습니다. 이런 것은 글자가 정확히 맞는 키워드 검색이 강합니다. '
         '나머지는 문서와 말이 달라도 뜻으로 찾는 질문이라 벡터 검색이 잘하는 쪽입니다.')
b.choice('청크를 겹쳐 나누는 대가',
         '이웃한 청크가 앞뒤 문장을 조금씩 함께 갖도록 겹쳐 나누었습니다. 경계에서 내용이 끊기는 일은 줄었습니다. 대신 늘어나는 것은?',
         '같은 문장이 여러 청크에 들어가면 무엇이 많아질까요?',
         ['색인할 청크 수와 저장 용량', '임베딩 벡터 하나의 차원 수', '질문 하나를 임베딩하는 시간', '문서 원본 파일의 전체 크기'], 0,
         '겹친 만큼 같은 글이 여러 번 들어가 청크 수, 임베딩 비용, 저장 용량이 늘고 검색 결과에 비슷한 청크가 나란히 나오기도 합니다. 벡터의 차원은 모델이 정하고, 질문 임베딩은 질문 길이에만 달려 있으며, 원본은 그대로입니다.')
b.order('임베딩 모델을 바꾸기',
        '검색을 멈추지 않고 임베딩 모델을 새것으로 바꾸려 합니다. 서로 다른 모델의 벡터는 섞어 비교할 수 없습니다. 안전한 순서로 놓으세요.',
        '새 색인이 준비되기 전까지 사용자는 무엇을 쓰고 있어야 할까요?',
        ['평가 질문으로 두 색인의 검색 결과를 견준다',
         '문제가 없는지 지켜본 뒤 옛 색인을 지운다',
         '새 모델로 문서 전체를 임베딩해 새 색인을 만든다',
         '검색이 새 모델과 새 색인을 함께 쓰게 바꾼다'],
        [2, 0, 3, 1],
        '새 색인 만들기 → 두 색인 견주기 → 질문 임베딩과 색인을 한꺼번에 전환 → 옛 색인 지우기입니다. 전환 전까지는 옛 모델과 옛 색인이 그대로 일하고, 옛 색인을 바로 지우지 않아야 문제가 생겼을 때 되돌릴 수 있습니다.')

SK1, SOL1 = task('hybrid.py', r'''
import json, re, sys
from openai import OpenAI

client = OpenAI()
docs = [json.loads(line) for line in open("/srv/lab/docs.jsonl")]        # {"id": "d01", "text": "..."}


def vector_rank(q):
    """벡터 유사도가 큰 순서의 id 목록(모든 문서)."""
    vs = [d.embedding for d in client.embeddings.create(model="etude-embed", input=[q] + [d["text"] for d in docs]).data]
    score = {d["id"]: sum(a * b for a, b in zip(vs[0], v)) for d, v in zip(docs, vs[1:])}
    return sorted(score, key=lambda i: (-score[i], i))


def keyword_rank(q):
    """질문 속 코드(E-1234 꼴)가 글자 그대로 든 문서의 id 목록. 코드가 없으면 빈 목록."""
    codes = re.findall(r"[A-Z]+-\d+", q)
    return [d["id"] for d in docs if any(c in d["text"] for c in codes)]


def rrf(rankings):
    """순위 목록 여러 개를 하나로 합친 id 목록."""
    score = {}
    #[
    #? TODO: 순위 목록마다, 그 안의 문서마다 score[id] 에 1 / (60 + 순위) 를 더한다(순위는 1부터)
    #= score = {i: 1 / (60 + n) for n, i in enumerate(rankings[0], 1)}
    for ranking in rankings:
        for n, i in enumerate(ranking, 1):
            score[i] = score.get(i, 0) + 1 / (60 + n)
    #]
    return sorted(score, key=lambda i: (-score[i], i))      # 점수가 큰 순서, 같으면 id 순서


if __name__ == "__main__":
    q = sys.argv[1]
    text = {d["id"]: d["text"] for d in docs}
    for i in rrf([vector_rank(q), keyword_rank(q)])[:3]:
        print(i, text[i])
''', 'cat /srv/lab/question.txt\npython3 /srv/lab/hybrid.py "$(cat /srv/lab/question.txt)"',
                 'RRF(Reciprocal Rank Fusion)는 점수가 아니라 순위만 쓰므로, 재는 방법이 전혀 다른 두 검색도 그대로 합칠 수 있다')
S1 = gsetup(r'''
M = ['결제 승인 시간이 넘었다. 카드사에 다시 요청한다', '재고 수량이 모자라다. 창고 담당에게 알린다', '파일 크기가 한도를 넘었다. 나눠 올린다', '권한이 없다. 팀장 승인을 받는다', '인증서가 만료됐다. 새로 발급한다', '주소 형식이 틀렸다. 우편번호를 확인한다']
G = ['오류가 났는데 어떻게 해야 하나요 물으면 먼저 화면을 캡처한다', '오류가 났는데 어떻게 해야 하는지 모르면 도움말을 본다', '오류가 났을 때 어떻게 해야 하나 정리한 안내 첫 장', '오류가 자주 났는데 어떻게 하나요 하는 문의 모음', '오류가 났는데 혼자 어떻게 해야 하나 싶으면 헬프데스크로']
while True:
    codes = ['E-%d' % c for c in r.sample(range(1000, 9999), 6)]
    T = [f'{c}: {m}' for c, m in zip(codes, r.sample(M, 6))] + G; r.shuffle(T)
    docs = [{'id': 'd%02d' % (i + 1), 'text': t} for i, t in enumerate(T)]
    c = r.choice(codes); q = f'{c} 오류가 났는데 어떻게 해야 하나요?'
    s = {d['id']: dot(embed(q), embed(d['text'])) for d in docs}
    t = [d['id'] for d in docs if c in d['text']][0]
    if sorted(s, key=lambda i: (-s[i], i)).index(t) >= 3: break
w('docs.jsonl', jl(docs)); w('question.txt', q + '\n'); ans('codes', codes)
''', files={'hybrid.py': SK1})
REF1 = r'''
from fake_llm import embed
docs = jl(L + "/docs.jsonl")
def ref(q):
    s = {d["id"]: sum(a * b for a, b in zip(embed(q), embed(d["text"]))) for d in docs}
    c = {}
    for rk in (sorted(s, key=lambda i: (-s[i], i)), [d["id"] for d in docs if any(k in d["text"] for k in re.findall(r"[A-Z]+-\d+", q))]):
        for n, i in enumerate(rk, 1): c[i] = c.get(i, 0) + 1 / (60 + n)
    return sorted(c, key=lambda i: (-c[i], i))[:3]
def got(q): return [l.split()[0] for l in out("hybrid.py", q).split("\n")]
'''
b.nt('벡터 순위와 키워드 순위 합치기',
     SERVER + ' 임베딩 모델은 `etude-embed` 입니다.\n\n`/srv/lab/docs.jsonl` 에는 오류 코드 설명과 일반 안내가 섞여 있습니다. `question.txt` 의 질문("E-… 오류가 났는데 어떻게 해야 하나요?")으로 `hybrid.py` 를 돌리면, 말투가 비슷한 일반 안내만 나오고 정작 그 코드의 설명은 3위 안에 없습니다.\n\n'
     '`rrf(순위 목록들)` 의 `TODO` 를 채워 벡터 검색 순위와 키워드 검색 순위를 합치세요. 문서마다 목록에서 `순위` 번째에 있으면 `1 / (60 + 순위)` 점을 얻고, 두 목록에서 얻은 점수를 더합니다(순위는 1부터, 목록에 없으면 0점). 60 은 흔히 쓰는 값입니다.\n\n'
     '`python3 /srv/lab/hybrid.py "$(cat /srv/lab/question.txt)"` 의 첫 줄에 코드 설명이 나와야 합니다. 코드가 없는 질문은 키워드 목록이 비어 벡터 순위 그대로입니다.\n\n'
     '파이썬 도움말: `for n, i in enumerate(목록, 1):` 은 1부터 번호를 붙여 돌기, `score.get(i, 0)` 은 없으면 0.',
     '지금 코드는 첫 번째 목록의 점수만 씁니다. 목록을 하나씩 돌면서 같은 문서의 점수에 더해야 합니다.',
     SOL1, S1,
     [chk('오류 코드 질문의 첫 결과가 그 코드의 설명이다', pychk('c1', REF1 + 'for c in J("codes"):\n    q = f"{c} 오류가 났는데 어떻게 해야 하나요?"; g = got(q); assert g == ref(q) and c in {d["id"]: d["text"] for d in docs}[g[0]]')),
      chk('목록 여러 개의 점수를 더한다', pychk('c2', r'''
sys.path.insert(0, L); import hybrid
assert hybrid.rrf([["a", "b", "c"], ["c", "b"], ["b", "d"]]) == ["b", "c", "a", "d"]
assert hybrid.rrf([["x", "y"], []]) == ["x", "y"] and hybrid.rrf([["x", "p", "r", "b"], ["y", "q", "s", "b"]])[0] == "b"'''))])

SK2, SOL2 = task('window.py', r'''
import json, sys

SIZE, STEP = 3, 2           # 청크 하나에 문장 3개, 다음 청크는 문장 2개 뒤에서 시작(1개가 겹친다)


def windows(sentences):
    chunks = []
    #[
    #? TODO: 0, STEP, 2*STEP … 번째 문장에서 시작해 SIZE 개씩 공백으로 이어 chunks 에 더한다.
    #?       마지막 문장까지 담았으면 멈춘다(앞 청크에 다 들어 있는 꼬리 청크를 만들지 않는다).
    start = 0
    while start < len(sentences):
        chunks.append(" ".join(sentences[start:start + SIZE]))
        if start + SIZE >= len(sentences):
            break
        start += STEP
    #]
    return chunks


if __name__ == "__main__":
    sentences = [line.strip() for line in open("/srv/lab/doc.txt") if line.strip()]
    with open("/srv/lab/chunks.jsonl", "w") as f:
        for n, text in enumerate(windows(sentences), 1):
            f.write(json.dumps({"id": f"doc#{n}", "text": text}, ensure_ascii=False) + "\n")
''', 'python3 /srv/lab/window.py && cat /srv/lab/chunks.jsonl',
                 '겹침이 있으면 "그래서 이렇게 한다" 같은 문장이 앞 문장과 함께 들어가 혼자 떨어지지 않는다. 겹침은 보통 청크 크기의 10~20% 에서 시작해 검색 평가로 정한다')
S2 = gsetup(r'''
P = ['점검은 밤에 한다.', '먼저 알림을 보낸다.', '트래픽을 옆 서버로 옮긴다.', '그다음 서비스를 멈춘다.', '백업이 끝났는지 본다.', '패키지를 올린다.', '서버를 다시 켠다.', '상태 화면을 확인한다.', '트래픽을 되돌린다.', '끝났다고 알린다.', '기록을 남긴다.']
s = ['%d. %s' % (i + 1, x) for i, x in enumerate(r.sample(P, r.randint(7, 10)))]
w('doc.txt', '\n'.join(s) + '\n')
''', files={'window.py': SK2})
b.nt('문장을 겹쳐서 나누기',
     '`/srv/lab/doc.txt` 는 한 줄에 문장이 하나씩 있는 점검 절차입니다. 문장 3개씩 딱 잘라 나누면 "그다음 서비스를 멈춘다" 처럼 앞 문장이 있어야 뜻이 통하는 문장이 청크 맨 앞에 혼자 남습니다.\n\n'
     '`/srv/lab/window.py` 의 `TODO` 를 채워 문장 3개짜리 청크를 2문장씩 밀며 만드세요. 이웃한 청크는 문장 하나를 함께 갖습니다.\n\n'
     '```\n문장 7개 → [1 2 3] [3 4 5] [5 6 7]\n문장 8개 → [1 2 3] [3 4 5] [5 6 7] [7 8]\n```\n\n'
     '마지막 문장이 들어갔으면 거기서 멈춥니다(7개일 때 `[7]` 만 든 청크를 만들지 않음). 문장이 하나도 없으면 빈 목록입니다. 다 쓰면 `python3 /srv/lab/window.py` 를 돌려 `/srv/lab/chunks.jsonl` 을 만드세요.\n\n'
     '파이썬 도움말: `목록[a:b]` 는 a 번째부터 b 번째 앞까지(목록 끝을 넘어도 오류가 없음), `" ".join(목록)` 은 공백으로 잇기, `while 조건:`, `break`.',
     '시작 위치를 하나 두고 STEP 씩 늘리세요. 청크를 넣은 바로 뒤에 "끝에 닿았는가" 를 물으면 꼬리가 생기지 않습니다.',
     SOL2, S2,
     [chk('chunks.jsonl 의 청크가 맞다', pychk('c1', r'''
s = [x.strip() for x in open(L + "/doc.txt") if x.strip()]; e = []; i = 0
while True:
    e.append(" ".join(s[i:i + 3]))
    if i + 3 >= len(s): break
    i += 2
assert [x["text"] for x in jl(L + "/chunks.jsonl")] == e and jl(L + "/chunks.jsonl")[0]["id"] == "doc#1"''')),
      chk('문장 수가 달라도 꼬리 없이 끝난다', pychk('c2', r'''
sys.path.insert(0, L); import window
w = lambda n: [c.split() for c in window.windows([str(i) for i in range(1, n + 1)])]
assert w(1) == [["1"]] and w(3) == [["1", "2", "3"]] and w(4) == [["1", "2", "3"], ["3", "4"]]
assert w(7) == [["1", "2", "3"], ["3", "4", "5"], ["5", "6", "7"]] and w(0) == []'''))])

SK3, SOL3 = task('dedup.py', r'''
import json
from openai import OpenAI

THRESHOLD = 0.9
client = OpenAI()
docs = [json.loads(line) for line in open("/srv/lab/docs.jsonl")]          # id 순서로 정렬되어 있다
vecs = [d.embedding for d in client.embeddings.create(model="etude-embed", input=[d["text"] for d in docs]).data]
vec = {d["id"]: v for d, v in zip(docs, vecs)}


def sim(a, b):
    return sum(x * y for x, y in zip(vec[a], vec[b]))


kept, dups = [], {}         # 남길 id 목록, {거를 id: 그와 거의 같은 남긴 id}
#[
#? TODO: 앞에서부터 보며, 이미 남긴 문서 가운데 유사도가 THRESHOLD 이상인 것이 있으면
#?       dups[지금 id] = 그 가운데 가장 비슷한 id 로 적고, 없으면 kept 에 더한다
#= kept = [d["id"] for d in docs]
for d in docs:
    near = [k for k in kept if sim(d["id"], k) >= THRESHOLD]
    if near:
        dups[d["id"]] = max(near, key=lambda k: sim(d["id"], k))
    else:
        kept.append(d["id"])
#]
json.dump({"kept": kept, "dups": dups}, open("/srv/lab/dedup.json", "w"), ensure_ascii=False)
print("남김", len(kept), "거름", dups)
''', 'python3 /srv/lab/dedup.py',
                 '색인하기 전에 거르면 검색 결과 자리를 같은 글이 차지하지 않는다. 문서가 많으면 모든 짝을 비교하는 대신 벡터 검색으로 가까운 것만 견준다')
S3 = gsetup("W = %r\n" % [c[3] for c in wiki_chunks()] + r'''
TAIL = [' (사본)', ' 끝.', ' 이상.', ' (최종)', ' 확인함.']
while True:
    base = r.sample([x for x in W if len(x) > 35], 7); T = [(i, t) for i, t in enumerate(base)]
    a, b_ = r.sample(range(7), 2)
    T += [(a, base[a] + t) for t in r.sample(TAIL, 2)] + [(b_, base[b_] + r.choice(TAIL))]
    r.shuffle(T)
    V = [embed(t) for _, t in T]
    S = [(T[i][0] == T[j][0], dot(V[i], V[j])) for i in range(10) for j in range(i)]
    if all(s > 0.92 if same else s < 0.8 for same, s in S): break
docs = [{'id': 'p%02d' % (i + 1), 'text': t} for i, (g, t) in enumerate(T)]
w('docs.jsonl', jl(docs)); kept, dups = [], {}
for i, (g, t) in enumerate(T):
    near = [k for k in kept if T[k][0] == g]
    if near: dups[docs[i]['id']] = docs[near[0]]['id']
    else: kept.append(i)
ans('d', {'kept': [docs[k]['id'] for k in kept], 'dups': dups})
''', files={'dedup.py': SK3})
b.nt('거의 같은 문서 거르기',
     SERVER + ' 임베딩 모델은 `etude-embed`(길이 1 벡터)입니다.\n\n`/srv/lab/docs.jsonl` 에는 같은 규정이 "(사본)", "(최종)" 처럼 끝만 조금 달라진 채 여러 번 들어 있습니다. 그대로 색인하면 검색 결과 3개가 모두 같은 글이 되기도 합니다.\n\n'
     '`/srv/lab/dedup.py` 의 `TODO` 를 채워 앞에서부터 문서를 하나씩 보세요.\n- 이미 남긴(`kept`) 문서 가운데 유사도가 0.9 **이상**인 것이 있으면 `dups[지금 id] = 그 문서 id` 로 적습니다(여럿이면 가장 비슷한 것).\n- 없으면 `kept` 에 더합니다.\n\n'
     '스크립트가 결과를 `/srv/lab/dedup.json` 에 씁니다. 두 문서의 유사도는 `sim(id1, id2)` 로 구합니다. 파이썬 도움말: `[k for k in kept if 조건]` 은 조건에 맞는 것만 모으기, 빈 목록은 `if` 에서 거짓.',
     '걸러진 문서끼리가 아니라 남긴 문서와만 견줍니다. 첫 문서는 늘 남습니다.',
     SOL3, S3,
     [chk('남긴 문서와 거른 문서가 맞다', pychk('c1', 'f = L + "/dedup.json"; assert json.load(open(f)) == J("d")')),
      chk('스크립트를 다시 돌려도 같은 결과다', pychk('c2', 'f = L + "/dedup.json"; os.remove(f); clear(); out("dedup.py"); assert json.load(open(f)) == J("d") and any(x["path"] == "/v1/embeddings" for x in jl(LOG))'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    4: '''# 두 순위 목록을 모두 돌며 같은 문서의 점수를 더한다. 두 쪽 모두에서 앞선 문서가 위로 온다
```edit /srv/lab/hybrid.py
     score = {}
-    # TODO: 순위 목록마다, 그 안의 문서마다 score[id] 에 1 / (60 + 순위) 를 더한다(순위는 1부터)
-    score = {i: 1 / (60 + n) for n, i in enumerate(rankings[0], 1)}
+    for ranking in rankings:
+        for n, i in enumerate(ranking, 1):
+            score[i] = score.get(i, 0) + 1 / (60 + n)
     return sorted(score, key=lambda i: (-score[i], i))      # 점수가 큰 순서, 같으면 id 순서
```

cat /srv/lab/question.txt
python3 /srv/lab/hybrid.py "$(cat /srv/lab/question.txt)"

# RRF(Reciprocal Rank Fusion)는 점수가 아니라 순위만 쓰므로, 재는 방법이 전혀 다른 두 검색도 그대로 합칠 수 있다''',
    5: '''# STEP 만큼 옮겨 가며 SIZE 개씩 담는다. STEP 이 SIZE 보다 작아 앞뒤가 겹친다
```edit /srv/lab/window.py
     chunks = []
-    # TODO: 0, STEP, 2*STEP … 번째 문장에서 시작해 SIZE 개씩 공백으로 이어 chunks 에 더한다.
-    #       마지막 문장까지 담았으면 멈춘다(앞 청크에 다 들어 있는 꼬리 청크를 만들지 않는다).
+    start = 0
+    while start < len(sentences):
+        chunks.append(" ".join(sentences[start:start + SIZE]))
+        if start + SIZE >= len(sentences):
+            break
+        start += STEP
     return chunks
```

python3 /srv/lab/window.py && cat /srv/lab/chunks.jsonl

# 겹침이 있으면 "그래서 이렇게 한다" 같은 문장이 앞 문장과 함께 들어가 혼자 떨어지지 않는다. 겹침은 보통 청크 크기의 10~20% 에서 시작해 검색 평가로 정한다''',
    6: '''# 이미 남긴 문서 가운데 비슷한 것이 있으면 거르고, 없으면 남긴다
```edit /srv/lab/dedup.py
 kept, dups = [], {}         # 남길 id 목록, {거를 id: 그와 거의 같은 남긴 id}
-# TODO: 앞에서부터 보며, 이미 남긴 문서 가운데 유사도가 THRESHOLD 이상인 것이 있으면
-#       dups[지금 id] = 그 가운데 가장 비슷한 id 로 적고, 없으면 kept 에 더한다
-kept = [d["id"] for d in docs]
+for d in docs:
+    near = [k for k in kept if sim(d["id"], k) >= THRESHOLD]
+    if near:
+        dups[d["id"]] = max(near, key=lambda k: sim(d["id"], k))
+    else:
+        kept.append(d["id"])
 json.dump({"kept": kept, "dups": dups}, open("/srv/lab/dedup.json", "w"), ensure_ascii=False)
```

python3 /srv/lab/dedup.py

# 색인하기 전에 거르면 검색 결과 자리를 같은 글이 차지하지 않는다. 문서가 많으면 모든 짝을 비교하는 대신 벡터 검색으로 가까운 것만 견준다''',
})

if __name__ == '__main__':
    preview(b)
