import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import SERVER, gsetup, task, pychk, wiki_chunks
from set1576 import EMB_DOCS
# 세트 1577: AI 단원 163 네 번째 세트. 퀴즈 2 + 실습 3: 벡터를 1바이트로 줄이기(양자화), 일부 묶음만 찾아보기(IVF 의 원리), 겹치지 않는 결과 고르기(MMR).
# 벡터 DB 없이 파이썬 표준 라이브러리로 원리만 다룬다. 수치는 이미지 서버와 같은 embed 로 채점이 다시 계산한다.

b = SetBuilder(1577, '임베딩과 벡터 검색 4: 용량 줄이기, 일부만 찾아보기, 결과 다양하게',
               '문서가 수백만 개로 늘 때 쓰는 방법의 원리를 작은 데이터로 확인합니다. 벡터를 1바이트 정수로 줄여 용량과 정확도를 견주고, 가까운 묶음만 찾아보며 속도와 재현율을 바꿔 보고, 비슷한 결과만 나오지 않게 고릅니다. '
               '퀴즈로 저장 용량 어림과 근사 검색의 대가를 짚습니다.',
               'linux-ai', 'AI', 163, 43, '🧭', EMB_DOCS, 1577)
b.use_case = '벡터 DB 를 고르거나 설정할 때 "양자화, nprobe, MMR" 같은 말이 무엇을 얻고 무엇을 잃는 설정인지 숫자로 설명할 수 있어요.'

b.choice('벡터 100만 개의 크기',
         '1,024차원 임베딩 100만 개를 실수 하나에 4바이트(float32)로 저장합니다. 벡터만의 크기는 대략 얼마인가요?',
         '개수 × 차원 × 바이트를 곱하세요. 10억 바이트가 약 1GB 입니다.',
         ['약 4GB', '약 1GB', '약 40GB', '약 400MB'], 0,
         '1,000,000 × 1,024 × 4 = 약 41억 바이트, 곧 약 4GB 입니다. 실수 하나를 1바이트 정수로 줄이면(양자화) 약 1GB 가 됩니다. 검색을 빠르게 하는 색인 구조와 원문은 여기에 더 듭니다. 메모리에 올려 두고 찾는 벡터 DB 가 많아 이 어림이 서버 크기를 정합니다.')
b.choice('근사 검색(ANN)이 내주는 것',
         '벡터 DB 는 흔히 HNSW, IVF 같은 근사 검색을 씁니다. 모든 벡터와 하나씩 비교하는 방식보다 훨씬 빠른 대신 감수하는 것은?',
         '"근사" 라는 말이 무엇을 다 보장하지 않는다는 뜻인지 생각해 보세요.',
         ['가장 가까운 것을 가끔 놓친다', '질문을 두 번씩 임베딩해야 한다', '결과의 유사도가 늘 0 이 된다', '문서를 새로 넣을 수 없게 된다'], 0,
         '근사 검색은 일부만 살펴보므로 진짜 상위 결과를 가끔 빠뜨립니다. 얼마나 찾았는지를 재현율(recall)로 재고, 더 많이 살펴보게 설정하면 재현율은 오르고 속도는 느려집니다. 질문 임베딩은 한 번이면 되고, 문서도 더할 수 있습니다.')

SK1, SOL1 = task('quantize.py', r'''
import json, os
from array import array
from openai import OpenAI

client = OpenAI()
docs = [json.loads(line)["text"] for line in open("/srv/lab/docs.jsonl")]
questions = [line.strip() for line in open("/srv/lab/questions.txt") if line.strip()]


def embed(texts):
    return [d.embedding for d in client.embeddings.create(model="etude-embed", input=texts).data]


def to_int8(vec):
    #[
    #? TODO: -1 ~ 1 사이의 실수마다 127 을 곱해 반올림한 정수로 바꾼 목록을 돌려준다
    #= return [0 for x in vec]
    return [round(x * 127) for x in vec]
    #]


def top1(q, vecs):
    return max(range(len(vecs)), key=lambda i: sum(a * b for a, b in zip(q, vecs[i])))


if __name__ == "__main__":
    dv, qv = embed(docs), embed(questions)
    with open("/srv/lab/index.f32", "wb") as f:
        for v in dv:
            array("f", v).tofile(f)              # 실수 하나에 4바이트
    with open("/srv/lab/index.i8", "wb") as f:
        for v in dv:
            array("b", to_int8(v)).tofile(f)     # 정수 하나에 1바이트(-128 ~ 127)
    small = [to_int8(v) for v in dv]
    same = 0
    #[
    #? TODO: 질문마다 원래 벡터로 찾은 1위와 줄인 벡터로 찾은 1위가 같으면 same 을 1 늘린다(질문 벡터도 줄여서 견준다)
    for q in qv:
        if top1(q, dv) == top1(to_int8(q), small):
            same += 1
    #]
    report = {"f32_bytes": os.path.getsize("/srv/lab/index.f32"), "i8_bytes": os.path.getsize("/srv/lab/index.i8"),
              "questions": len(questions), "same_top1": same}
    json.dump(report, open("/srv/lab/report.json", "w"))
    print(report)
''', 'python3 /srv/lab/quantize.py\nls -l /srv/lab/index.*',
                 '용량은 4분의 1이 되고 1위는 거의 그대로다. 실제 벡터 DB 는 줄인 벡터로 후보를 넉넉히 찾고 원래 벡터로 다시 점수를 매기기도 한다')
S1 = gsetup("W = %r\n" % [c[3] for c in wiki_chunks()] + r'''
d = r.sample(W, 14); w('docs.jsonl', jl([{'text': t} for t in d]))
V = [embed(t) for t in d]; i8 = lambda v: [round(x * 127) for x in v]; S = [i8(v) for v in V]; words = [x.strip('.,') for t in d for x in t.split()]
top = lambda q, vs: max(range(len(vs)), key=lambda i: dot(q, vs[i]))
same, diff, k = [], [], r.randint(2, 4)
for _ in range(20000):          # 줄이면 1위가 바뀌는 질문 k개와 그대로인 질문 10-k개를 고른다
    t = ' '.join(r.sample(words, r.randint(2, 4))); e = embed(t); f = sorted((dot(e, v) for v in V), reverse=True)
    if len(same) >= 8 and f[0] - f[1] > 0.004: continue
    (same if top(e, V) == top(i8(e), S) else diff).append(t)
    if len(diff) >= k and len(same) >= 8: break
q = same[:10 - k] + diff[:k]; r.shuffle(q); w('questions.txt', '\n'.join(q) + '\n')
''', files={'quantize.py': SK1})
b.nt('벡터를 4분의 1 크기로 줄이기',
     SERVER + ' 임베딩 모델은 `etude-embed`(128차원)입니다.\n\n벡터의 실수(4바이트)를 1바이트 정수로 바꾸는 것을 **양자화**라고 합니다. `/srv/lab/quantize.py` 의 두 `TODO` 를 채워 용량이 얼마나 줄고 검색 결과가 얼마나 같은지 재 보세요.\n\n'
     '1. `to_int8(vec)`: 실수마다 127 을 곱해 반올림한 정수 목록. 예: `[0.5, -1.0]` → `[64, -127]` (0.5 × 127 = 63.5 를 반올림)\n'
     '2. 질문마다 원래 벡터로 찾은 1위 문서와 줄인 벡터로 찾은 1위 문서가 같은 횟수를 `same` 에 셉니다. `top1(질문 벡터, 문서 벡터들)` 은 1위의 번호를 돌려줍니다.\n\n'
     '`python3 /srv/lab/quantize.py` 를 돌리면 `/srv/lab/report.json` 에 결과가 남습니다. 파이썬 도움말: `[round(x) for x in vec]` 는 항목마다 반올림한 목록, `same += 1` 은 1 늘리기.',
     '질문 벡터도 문서 벡터와 같은 방법으로 줄여야 같은 자로 잰 것이 됩니다. 문서를 줄인 목록은 small 에 있습니다.',
     SOL1, S1,
     [chk('줄인 색인이 원래의 4분의 1 이고 값이 맞다', pychk('c1', r'''
from array import array
from fake_llm import embed
d = [x["text"] for x in jl(L + "/docs.jsonl")]
a = array("b"); a.frombytes(open(L + "/index.i8", "rb").read())
assert list(a) == [round(x * 127) for t in d for x in embed(t)] and os.path.getsize(L + "/index.f32") == 4 * len(a)''')),
      chk('1위가 같은 질문 수를 맞게 셌다', pychk('c2', r'''
from fake_llm import embed
dv = [embed(x["text"]) for x in jl(L + "/docs.jsonl")]; qv = [embed(x.strip()) for x in open(L + "/questions.txt") if x.strip()]
i8 = lambda v: [round(x * 127) for x in v]
top = lambda q, vs: max(range(len(vs)), key=lambda i: sum(a * b for a, b in zip(q, vs[i])))
s = [i8(v) for v in dv]; n = sum(top(q, dv) == top(i8(q), s) for q in qv)
r = json.load(open(L + "/report.json")); assert r["same_top1"] == n and r["questions"] == len(qv) and r["f32_bytes"] == 4 * r["i8_bytes"]'''))])

SK2, SOL2 = task('ivf.py', r'''
import json
from openai import OpenAI

client = OpenAI()


def embed(texts):
    return [d.embedding for d in client.embeddings.create(model="etude-embed", input=texts).data]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


docs = [json.loads(line) for line in open("/srv/lab/docs.jsonl")]            # {"id", "text"}
centers = embed([line.strip() for line in open("/srv/lab/centers.txt")])     # 묶음마다의 가운데 벡터
questions = [line.strip() for line in open("/srv/lab/questions.txt")]
vec = dict(zip([d["id"] for d in docs], embed([d["text"] for d in docs])))
buckets = {c: [] for c in range(len(centers))}                               # 묶음 번호 -> 문서 id 목록
for i, v in vec.items():
    buckets[max(buckets, key=lambda c: dot(v, centers[c]))].append(i)        # 가장 가까운 묶음에 넣는다


def search(q, nprobe, k=5):
    """가까운 묶음 nprobe 개 안에서만 찾는다. (상위 k 개 id 목록, 비교한 문서 수) 를 돌려준다."""
    #[
    #? TODO: 묶음을 질문과 가까운 순서로 늘어놓아 앞의 nprobe 개를 고르고, 그 안의 문서만 후보로 삼는다
    #= candidates = list(vec)
    near = sorted(buckets, key=lambda c: (-dot(q, centers[c]), c))[:nprobe]
    candidates = [i for c in near for i in buckets[c]]
    #]
    ranked = sorted(candidates, key=lambda i: (-dot(q, vec[i]), i))
    return ranked[:k], len(candidates)


rows = []
for nprobe in (1, 2, len(centers)):
    hit = seen = 0
    for q in embed(questions):
        exact, _ = search(q, len(centers))
        found, n = search(q, nprobe)
        hit += len(set(exact) & set(found))
        seen += n
    rows.append({"nprobe": nprobe, "recall": round(hit / (5 * len(questions)), 3), "compared": round(seen / len(questions), 1)})
    print(rows[-1])
json.dump(rows, open("/srv/lab/ivf.json", "w"))
''', 'python3 /srv/lab/ivf.py',
                 'nprobe 는 "몇 묶음을 열어 볼까" 다. 늘리면 재현율과 비교 횟수가 함께 는다. 벡터 DB 의 IVF 색인이 이렇게 하고 묶음 가운데는 k-평균으로 정한다')
S2 = gsetup(r'''
C = ['휴가 신청 승인 연차', '서버 배포 되돌리기 점검', '결제 환불 영수증 카드', '비밀번호 계정 잠금 로그인', '백업 복구 보관 저장소', '회의실 예약 층 프로젝터']
V = ['팀장', '포털', '오전', '금요일', '문의', '담당', '규정', '기한', '화면', '기록', '확인', '변경', '안내', '요청', '목록']
def doc(k):
    a = C[k].split(); o = C[r.randrange(6)].split()
    x = r.sample(a, 2) + r.sample(V, 3) + r.sample(o, 1); r.shuffle(x); return ' '.join(x)
w('centers.txt', '\n'.join(C) + '\n')
w('docs.jsonl', jl([{'id': 'n%03d' % i, 'text': doc(r.randrange(6))} for i in range(120)]))
w('questions.txt', '\n'.join(doc(k) for k in range(6)) + '\n')
''', files={'ivf.py': SK2})
b.nt('가까운 묶음만 열어 보기',
     SERVER + ' 임베딩 모델은 `etude-embed` 입니다.\n\n문서가 많으면 질문마다 모든 문서와 비교하기 어렵습니다. 그래서 문서를 미리 가까운 것끼리 묶어 두고, 질문과 가까운 묶음 몇 개만 열어 봅니다(IVF 라는 색인의 원리). 열어 볼 묶음 수를 `nprobe` 라고 합니다.\n\n'
     '`/srv/lab/ivf.py` 는 문서 120개를 묶음 6개로 나누는 데까지 되어 있지만 `search` 가 늘 모든 문서를 봅니다. `TODO` 를 채워 질문과 가까운 묶음 `nprobe` 개 안의 문서만 후보로 삼으세요.\n\n'
     '돌리면 nprobe 1, 2, 6 의 재현율(모두 비교했을 때의 상위 5개 가운데 찾은 비율)과 비교한 문서 수가 나오고 `/srv/lab/ivf.json` 에 저장됩니다. 비교 횟수를 얼마나 줄이면 재현율이 얼마나 떨어지는지 보세요.\n\n'
     '도움말: 묶음 번호는 `buckets` 의 열쇠, 묶음의 가운데는 `centers[번호]`, 가까움은 `dot(a, b)`(클수록 가까움). `sorted(목록, key=lambda c: -점수)` 는 점수가 큰 순서, `[i for c in 묶음들 for i in buckets[c]]` 는 묶음 여러 개의 문서를 한 목록으로.',
     '두 단계입니다. 먼저 묶음을 고르고, 고른 묶음의 문서를 모으세요. 문서의 순위를 매기는 줄은 이미 있습니다.',
     SOL2, S2,
     [chk('nprobe 마다의 재현율과 비교 횟수가 맞다', pychk('c1', r'''
from fake_llm import embed
dot = lambda a, b: sum(x * y for x, y in zip(a, b))
rd = lambda f: [x.strip() for x in open(L + "/" + f)]
C = [embed(x) for x in rd("centers.txt")]; Q = [embed(x) for x in rd("questions.txt")]; D = {x["id"]: embed(x["text"]) for x in jl(L + "/docs.jsonl")}
B = {c: [] for c in range(6)}
for i, v in D.items(): B[max(B, key=lambda c: dot(v, C[c]))].append(i)
def se(q, n):
    cs = [i for c in sorted(B, key=lambda c: (-dot(q, C[c]), c))[:n] for i in B[c]]
    return set(sorted(cs, key=lambda i: (-dot(q, D[i]), i))[:5]), len(cs)
e = []
for n in (1, 2, 6):
    x = [(len(se(q, 6)[0] & se(q, n)[0]), se(q, n)[1]) for q in Q]
    e.append({"nprobe": n, "recall": round(sum(a for a, _ in x) / 30, 3), "compared": round(sum(b for _, b in x) / 6, 1)})
f = L + "/ivf.json"; assert json.load(open(f)) == e
os.remove(f); out("ivf.py"); assert json.load(open(f)) == e'''))])

SK3, SOL3 = task('mmr.py', r'''
import json, sys
from openai import OpenAI

client = OpenAI()
docs = [json.loads(line) for line in open("/srv/lab/docs.jsonl")]          # id 순서
q, *vecs = [d.embedding for d in client.embeddings.create(model="etude-embed", input=[sys.argv[1]] + [d["text"] for d in docs]).data]
vec = {d["id"]: v for d, v in zip(docs, vecs)}


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


picked = []
while len(picked) < 3:
    rest = [i for i in vec if i not in picked]
    #[
    #? TODO: 남은 문서마다 점수 = 0.6 * (질문과의 유사도) - 0.4 * (이미 고른 문서들과의 유사도 가운데 가장 큰 값) 을 구해
    #?       점수가 가장 큰 문서를 best 에 둔다(같으면 id 가 앞선 것). 아직 고른 것이 없으면 뒤쪽 값은 0 이다.
    #= best = max(rest, key=lambda i: dot(q, vec[i]))
    def score(i):
        return 0.6 * dot(q, vec[i]) - 0.4 * max([dot(vec[i], vec[p]) for p in picked], default=0)

    best = max(rest, key=score)
    #]
    picked.append(best)
for d in docs:
    if d["id"] in picked:
        print(d["id"], d["text"])
''', 'python3 /srv/lab/mmr.py "$(cat /srv/lab/question.txt)"',
                 'MMR(Maximal Marginal Relevance)은 "질문에 가까움" 에서 "이미 고른 것과 닮음" 을 뺀다. 앞의 0.6 을 1 에 가깝게 하면 보통 검색에 가까워진다')
S3 = gsetup(r'''
A = '비밀번호를 5번 틀리면 계정이 30분 동안 잠긴다'
X = ['비밀번호를 5번 틀리면 계정이 30분 동안 잠깁니다', '비밀번호를 5번 틀리면 계정이 30분 동안 잠긴다고 안내한다', '비밀번호를 5번 넘게 틀리면 계정이 30분 동안 잠긴다']
Y = ['잠긴 계정은 헬프데스크에 전화해 바로 풀 수 있다', '비밀번호는 90일마다 바꾸고 열 글자 이상으로 만든다', '계정 잠금 해제 요청은 사내 포털 문의 화면에서 한다', '퇴사자 계정은 그날 저녁에 잠근다', '점심 식당은 오후 2시까지 연다', '회의실 예약은 포털에서 한다']
while True:
    T = [A] + X + Y[:3] + r.sample(Y[3:], 2); r.shuffle(T); ids = ['k%02d' % (i + 1) for i in range(len(T))]
    q = r.choice(['비밀번호를 틀려서 계정이 잠겼어요', '비밀번호를 틀리면 계정이 잠기나요', '계정이 비밀번호 때문에 잠긴 것 같아요']); V = {i: embed(t) for i, t in zip(ids, T)}; e = embed(q)
    top = sorted(ids, key=lambda i: -dot(e, V[i]))[:3]
    P = []
    while len(P) < 3:
        P.append(max([i for i in ids if i not in P], key=lambda i: 0.6 * dot(e, V[i]) - 0.4 * max([dot(V[i], V[p]) for p in P], default=0)))
    G = [T[ids.index(i)] for i in P]
    if all(T[ids.index(i)] in [A] + X for i in top) and sum(t in [A] + X for t in G) == 1 and all(t in [A] + X + Y[:3] for t in G): break
w('docs.jsonl', jl([{'id': i, 'text': t} for i, t in zip(ids, T)])); w('question.txt', q + '\n')
''', files={'mmr.py': SK3})
b.nt('비슷한 결과만 나오지 않게 고르기',
     SERVER + ' 임베딩 모델은 `etude-embed` 입니다.\n\n`python3 /srv/lab/mmr.py "$(cat /srv/lab/question.txt)"` 를 돌리면 결과 3개가 거의 같은 문장입니다. 잠금을 어떻게 푸는지 같은 다른 정보는 밀려났습니다.\n\n'
     '`TODO` 를 고쳐 하나씩 고를 때마다 이미 고른 것과 닮은 문서의 점수를 깎으세요(이 방법을 MMR 이라고 합니다).\n\n'
     '```\n점수 = 0.6 × (질문과의 유사도) − 0.4 × (이미 고른 문서들과의 유사도 중 가장 큰 값)\n```\n\n'
     '아직 고른 것이 없으면 뺄 값은 0 입니다. 점수가 가장 큰 문서를 `best` 에 둡니다(같으면 id 가 앞선 것). 유사도는 `dot(a, b)`, 문서 벡터는 `vec[id]`, 질문 벡터는 `q` 입니다.\n\n'
     '파이썬 도움말: `max(목록, default=0)` 은 가장 큰 값(빈 목록이면 0), `max(rest, key=함수)` 는 함수 값이 가장 큰 항목. 함수는 `def score(i): return …` 으로 만듭니다.',
     'score(i) 라는 함수로 위 식을 그대로 옮긴 뒤, max 의 key 에 넣으면 됩니다.',
     SOL3, S3,
     [chk('고른 문서 세 개가 맞다', pychk('c1', r'''
from fake_llm import embed
dot = lambda a, b: sum(x * y for x, y in zip(a, b))
D = {x["id"]: embed(x["text"]) for x in jl(L + "/docs.jsonl")}
for s in (open(L + "/question.txt").read().strip(), "계정 잠금은 어떻게 푸나요"):
    q = embed(s); P = []
    while len(P) < 3:
        P.append(max([i for i in D if i not in P], key=lambda i: 0.6 * dot(q, D[i]) - 0.4 * max([dot(D[i], D[p]) for p in P], default=0)))
    assert [l.split()[0] for l in out("mmr.py", s).split("\n")] == sorted(P)'''))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    3: '''# 실수 하나 4바이트를 정수 하나 1바이트로 바꾼다
```edit /srv/lab/quantize.py
 def to_int8(vec):
-    # TODO: -1 ~ 1 사이의 실수마다 127 을 곱해 반올림한 정수로 바꾼 목록을 돌려준다
-    return [0 for x in vec]
+    return [round(x * 127) for x in vec]
 
```

# 질문마다 원래 벡터와 줄인 벡터로 찾은 1위가 같은지 센다
```edit /srv/lab/quantize.py
     same = 0
-    # TODO: 질문마다 원래 벡터로 찾은 1위와 줄인 벡터로 찾은 1위가 같으면 same 을 1 늘린다(질문 벡터도 줄여서 견준다)
+    for q in qv:
+        if top1(q, dv) == top1(to_int8(q), small):
+            same += 1
     report = {"f32_bytes": os.path.getsize("/srv/lab/index.f32"), "i8_bytes": os.path.getsize("/srv/lab/index.i8"),
```

python3 /srv/lab/quantize.py
ls -l /srv/lab/index.*

# 용량은 4분의 1이 되고 1위는 거의 그대로다. 실제 벡터 DB 는 줄인 벡터로 후보를 넉넉히 찾고 원래 벡터로 다시 점수를 매기기도 한다''',
    4: '''# 묶음의 가운데(centers)와 질문을 먼저 견줘 앞의 몇 묶음만 연다
```edit /srv/lab/ivf.py
     ""\"가까운 묶음 nprobe 개 안에서만 찾는다. (상위 k 개 id 목록, 비교한 문서 수) 를 돌려준다.""\"
-    # TODO: 묶음을 질문과 가까운 순서로 늘어놓아 앞의 nprobe 개를 고르고, 그 안의 문서만 후보로 삼는다
-    candidates = list(vec)
+    near = sorted(buckets, key=lambda c: (-dot(q, centers[c]), c))[:nprobe]
+    candidates = [i for c in near for i in buckets[c]]
     ranked = sorted(candidates, key=lambda i: (-dot(q, vec[i]), i))
```

python3 /srv/lab/ivf.py

# nprobe 는 "몇 묶음을 열어 볼까" 다. 늘리면 재현율과 비교 횟수가 함께 는다. 벡터 DB 의 IVF 색인이 이렇게 하고 묶음 가운데는 k-평균으로 정한다''',
    5: '''# 질문과 비슷할수록 올리고, 이미 고른 것과 비슷할수록 내린다. default=0 은 아직 고른 것이 없을 때의 값이다
```edit /srv/lab/mmr.py
     rest = [i for i in vec if i not in picked]
-    # TODO: 남은 문서마다 점수 = 0.6 * (질문과의 유사도) - 0.4 * (이미 고른 문서들과의 유사도 가운데 가장 큰 값) 을 구해
-    #       점수가 가장 큰 문서를 best 에 둔다(같으면 id 가 앞선 것). 아직 고른 것이 없으면 뒤쪽 값은 0 이다.
-    best = max(rest, key=lambda i: dot(q, vec[i]))
+    def score(i):
+        return 0.6 * dot(q, vec[i]) - 0.4 * max([dot(vec[i], vec[p]) for p in picked], default=0)
+
+    best = max(rest, key=score)
     picked.append(best)
```

python3 /srv/lab/mmr.py "$(cat /srv/lab/question.txt)"

# MMR(Maximal Marginal Relevance)은 "질문에 가까움" 에서 "이미 고른 것과 닮음" 을 뺀다. 앞의 0.6 을 1 에 가깝게 하면 보통 검색에 가까워진다''',
})

if __name__ == '__main__':
    preview(b)
