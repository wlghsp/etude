import sys, os, json; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import L, LOG, SERVER, put, conf, setup, logq, WIKI, wiki_chunks
# 세트 1554: AI 단원 163(임베딩과 벡터 검색) 첫 세트. 객관식 4 + 빈칸 1 + 순서 1 + 실습 2.
# 근거: 명세 docs/specs/spec_ai_category.md. 구성원 의견 "RAG 만드는 커리큘럼·실습" 의 첫 단계(검색).
# 샌드박스 linux-ai. 임베딩은 가짜 서버의 /v1/embeddings(etude-embed, 128차원, 길이 1, 겹치는 말 기반). 진짜 임베딩처럼 뜻을 이해하지 않는다는 점을 문제에 밝힌다.
#   길이 1 벡터라 코사인 유사도 = 내적. 사내 위키(ai_lab.WIKI) 문단이 청크다.
# 겹침: 1555(같은 단원 실습 2)는 청크 나누기·임계값·바뀐 청크만 다시 임베딩. 1556~1557(RAG)은 검색 결과로 답을 만든다.

EMB_DOCS = [{"title": "OpenAI API 문서: Embeddings", "url": "https://platform.openai.com/docs/api-reference/embeddings/create"}]
b = SetBuilder(1554, '임베딩과 벡터 검색 1: 임베딩 받기, 코사인 유사도, top-k',
               '글을 숫자 벡터(임베딩)로 바꿔 "비슷한 글" 을 찾는 벡터 검색의 기초를 익힙니다. 임베딩 API 를 curl 로 불러 질문과 후보 문장의 유사도를 직접 비교하고, '
               '파이썬으로 사내 위키 문단 전체를 한 번에 임베딩해 질문과 가장 가까운 문단 3개를 찾는 검색기를 완성합니다. 퀴즈로 코사인 유사도·청크 크기·같은 모델 쓰기를 먼저 짚습니다.',
               'linux-ai', 'AI', 163, 40, '🧭', EMB_DOCS, 1554)
b.use_case = '사내 문서 검색·챗봇을 만들 때, 문서를 임베딩해 질문과 가까운 조각을 찾는 검색 단계를 직접 짜고 결과가 이상할 때 어디를 볼지 알 수 있어요.'

b.choice('임베딩이란',
         'RAG 나 문서 검색에서 말하는 "임베딩" 은 무엇인가요?',
         '검색에서 "가깝다" 를 계산하려면 글을 무엇으로 바꿔야 할지 생각해 보세요.',
         ['뜻이 비슷할수록 가까운 숫자 벡터', '글을 짧게 줄여 저장한 압축 파일', '글을 토큰 번호로 바꿔 놓은 목록', '글을 키로 잠가 둔 암호화 값'], 0,
         '임베딩 모델은 글 하나를 수백~수천 개 숫자(벡터)로 바꿉니다. 뜻이 비슷한 글일수록 벡터 방향이 가까워서, 질문 벡터와 문서 벡터의 유사도로 관련 문서를 찾습니다. '
         '토큰 번호 목록은 모델 입력의 앞 단계일 뿐 비교에 쓰는 벡터가 아니고, 압축·암호화와도 다릅니다.')
b.choice('길이 1 벡터의 코사인 유사도',
         '임베딩 API 가 길이(노름)를 1 로 맞춘 벡터를 돌려줍니다. 두 벡터의 코사인 유사도를 가장 간단히 구하는 방법은?',
         '코사인 유사도 = 내적 ÷ (두 길이의 곱) 입니다.',
         ['같은 칸끼리 곱해 모두 더한다', '같은 칸끼리 빼서 절댓값을 더한다', '칸마다 두 값 가운데 큰 값을 고른다', '두 벡터 모두 0 보다 큰 칸 수를 센다'], 0,
         '코사인 유사도는 a·b / (|a||b|) 인데 두 길이가 1 이면 분모가 1 이라 내적 a·b 와 같습니다. 1 에 가까울수록 비슷하고 0 근처면 관련이 없습니다. '
         '칸마다 뺀 절댓값의 합은 맨해튼 거리(작을수록 비슷)라 방향이 반대인 다른 척도입니다.')
b.choice('색인과 질문에 다른 모델',
         '문서는 임베딩 모델 A 로 색인해 두었는데, 새 서비스가 질문을 모델 B 로 임베딩해 그 색인을 검색합니다. 두 모델 모두 1024차원입니다. 어떻게 되나요?',
         '두 모델이 같은 칸에 같은 뜻을 담는다는 보장이 있는지 생각해 보세요.',
         ['결과가 엉뚱해 문서를 다시 색인한다', '차원이 같으니 검색 품질은 그대로 유지된다', '질문 쪽만 조금 덜 정확할 뿐 쓸 만하다', '검색 API 가 바로 오류를 내 막아 준다'], 0,
         '벡터의 각 칸이 무엇을 뜻하는지는 모델마다 다릅니다. 차원 수가 같아도 다른 모델의 벡터끼리 비교한 유사도는 의미가 없고, API 도 막아 주지 않습니다. '
         '임베딩 모델을 바꾸면 문서 전체를 새 모델로 다시 색인해야 하므로, 색인에 모델 이름을 함께 적어 둡니다.')
b.choice('문서 전체를 청크 하나로',
         '문서를 나누지 않고 긴 문서 하나를 통째로 임베딩해 색인했습니다(청크 = 문서). 흔히 생기는 문제는?',
         '질문은 보통 문서의 한 부분에 대한 것입니다.',
         ['여러 주제가 섞여 유사도가 흐려진다', '검색이 늘 더 정확해지고 비용도 줄어든다', '임베딩 API 가 긴 글은 아예 받지 못한다', '질문과 관련된 문서가 늘 1 위로 나온다'], 0,
         '긴 글 하나의 벡터에는 여러 주제가 섞여, 질문과 관련된 한 문단의 신호가 묻힙니다. 찾은 뒤 프롬프트에 문서 전체를 넣으면 토큰도 많이 듭니다. '
         '그래서 문단·제목 단위나 일정 길이로 나눠(청크) 색인하고, 너무 잘게 나누면 문맥이 끊기므로 적당한 크기와 약간의 겹침을 둡니다. 모델마다 입력 길이 한도가 있지만 "아예 못 받는" 것은 한도를 넘을 때뿐입니다.')
b.fill('파이썬으로 코사인 유사도',
       '두 임베딩 `a`, `b`(길이 1 로 맞춘 숫자 목록)의 코사인 유사도를 구하는 한 줄입니다. 빈칸을 채우세요.',
       '`zip(a, b)` 는 두 목록의 같은 자리 값을 짝지어 (x, y) 로 줍니다.',
       'score = sum({0} for x, y in zip(a, b))',
       ['x * y', 'x + y', 'abs(x - y)', 'max(x, y)'], [0],
       '길이 1 벡터의 코사인 유사도는 내적이므로 같은 자리끼리 곱해 더합니다(`sum(x * y for x, y in zip(a, b))`). '
       '`abs(x - y)` 를 더하면 거리라서 작을수록 비슷한 반대 척도가 되고, `x + y` 나 `max` 는 유사도가 아닙니다.')
b.order('벡터 검색 만들기',
        '사내 문서로 벡터 검색을 만들고 질문 하나를 검색하기까지의 순서를 놓으세요.',
        '질문이 오기 전에 미리 해 두는 일과, 질문이 온 뒤 하는 일로 나눠 보세요.',
        ['청크마다 임베딩을 받는다',
         '질문이 들어오면 같은 모델로 임베딩한다',
         '문서를 문단 같은 청크로 나눈다',
         '유사도가 큰 순서로 k 개의 청크를 고른다',
         '벡터를 청크 id·원문과 함께 저장한다'],
        [2, 0, 4, 1, 3],
        '미리: 청크 나누기 → 청크 임베딩 → 벡터와 id·원문 저장(색인). 질문이 오면: 같은 모델로 질문 임베딩 → 유사도 큰 순 top-k. '
        '찾은 청크의 원문을 프롬프트에 넣어 답을 만드는 것이 RAG 입니다(단원 164).')

# ---- 실습 1: curl 로 질문과 후보 세 문장의 유사도
CH = wiki_chunks()
PICK = r'''import json, random
r = random.Random()
CH = %s
Q = %s
q, target = r.choice(Q)
others = r.sample([c for c in CH if c[0] != target], 2)
cands = others + [next(c for c in CH if c[0] == target)]
r.shuffle(cands)
open('/srv/lab/query.txt', 'w').write(q + '\n')
open('/srv/lab/candidates.txt', 'w').write(''.join(c[3] + '\n' for c in cands))
open('/var/tmp/.lab_best', 'w').write(str([c[0] for c in cands].index(target) + 1))
''' % (repr(CH), repr([('휴가 신청은 언제까지 해야 하나요', 'hr-leave#2'), ('비밀번호를 몇 번 틀리면 계정이 잠기나요', 'it-password#2'),
                        ('출장 숙박비는 얼마까지 정산되나요', 'hr-trip#1'), ('배포 뒤 오류율이 높으면 어떻게 하나요', 'ops-deploy#2'),
                        ('디스크가 가득 차면 무엇부터 하나요', 'ops-disk#2')]))
S1 = setup(conf([]), put('/var/tmp/.g.py', PICK) + ' && python3 /var/tmp/.g.py && rm -f /var/tmp/.g.py')
JQDOT = "jq '[.data[0].embedding, .data[1].embedding] | transpose | map(.[0] * .[1]) | add' 응답.json"
b.nt('질문과 가장 비슷한 문장 고르기',
     SERVER + ' 임베딩 모델은 `etude-embed` 입니다(128차원, 길이 1 로 맞춘 벡터). 이 서버의 임베딩은 뜻이 아니라 **겹치는 말(한글 두 글자씩·영어 낱말·숫자)** 로 가까움을 정하는 단순한 흉내입니다.\n\n'
     '`/srv/lab/query.txt` 의 질문과 가장 비슷한 문장을 `/srv/lab/candidates.txt` 의 세 줄 가운데서 임베딩 유사도로 고르고, 그 **줄 번호(1~3)** 를 `/srv/lab/best.txt` 에 저장하세요.\n\n'
     '도움말:\n'
     '- 임베딩 API: `POST $OPENAI_BASE_URL/embeddings` 에 `{"model": "etude-embed", "input": ["글1", "글2", ...]}` 를 보내면 `data[i].embedding` 에 i 번째 글의 벡터가 옵니다(채팅 API 와 같은 머리글).\n'
     '- 파일의 줄들을 JSON 목록으로: `jq -R . 파일 | jq -s .` (`-R` 은 줄마다 글로, `-s` 는 모아 목록으로). 두 목록 잇기: `jq -s \'.[0] + .[1]\' a.json b.json`.\n'
     f'- 두 벡터의 내적(= 코사인 유사도): `{JQDOT}` — 0번과 1번 글의 유사도. 숫자를 바꿔 다른 짝을 계산합니다.\n'
     '- `번호 점수` 줄들을 점수 큰 순서로: `sort -k2 -gr` (`-k2` 둘째 칸 기준, `-g` 소수점 숫자로 비교, `-r` 큰 것부터).',
     '질문과 후보 세 줄을 한 요청에 넣으면 data[0] 이 질문, data[1]~[3] 이 후보입니다.',
     "{ jq -R . /srv/lab/query.txt; jq -R . /srv/lab/candidates.txt; } | jq -s '{model: \"etude-embed\", input: .}' > /tmp/emb_req.json\n"
     'curl -s $OPENAI_BASE_URL/embeddings -H "Authorization: Bearer $OPENAI_API_KEY" -H "Content-Type: application/json" -d @/tmp/emb_req.json > /tmp/emb.json\n'
     "for i in 1 2 3; do echo \"$i $(jq --argjson i $i '[.data[0].embedding, .data[$i].embedding] | transpose | map(.[0] * .[1]) | add' /tmp/emb.json)\"; done | sort -k2 -gr | tee /tmp/scores.txt\n"
     'head -n1 /tmp/scores.txt | cut -d" " -f1 > /srv/lab/best.txt\n\n'
     '# 질문과 겹치는 말이 많은 문장이 유사도가 크다. 진짜 임베딩은 말이 달라도 뜻이 같으면 가깝게 놓는 점이 다르다',
     S1,
     [chk('best.txt 의 번호가 맞다', f'[ "$(tr -d "[:space:]" < {L}/best.txt)" = "$(cat /var/tmp/.lab_best)" ]'),
      chk('질문과 후보를 임베딩 API 로 보냈다', logq('(map(select(.path == "/v1/embeddings" and .status == 200) | .inputs) | add // 0) >= 4'))])

# ---- 실습 2: 파이썬 top-3 검색기
SEARCH = '''import json, sys
from openai import OpenAI

client = OpenAI()
with open('/srv/lab/chunks.jsonl') as f:
    chunks = [json.loads(line) for line in f]      # {"id": "hr-leave#1", "text": "..."}


def embed_all(texts):
    """글 목록을 한 번의 요청으로 임베딩해, 같은 순서의 벡터 목록을 돌려준다."""
    r = client.embeddings.create(model="etude-embed", input=texts)
    return [d.embedding for d in r.data]


def cosine(a, b):
    # TODO 1: 길이 1 벡터 a, b 의 코사인 유사도
    return 0.0


vectors = embed_all([c["text"] for c in chunks])   # 청크 순서와 같다


def search(query, k=3):
    # TODO 2: 질문을 임베딩하고, 청크마다 cosine 을 구해 큰 순서로 k 개 청크의 id 목록을 돌려준다
    return []


for cid in search(sys.argv[1]):
    print(cid)
'''
REF = r'''import json, sys
sys.path.insert(0, '/opt/etude-ai')
from fake_llm import embed   # 채점용 기준: 서버와 같은 함수로 직접 계산(요청 기록에 남지 않게)
ch = [json.loads(l) for l in open('/srv/lab/chunks.jsonl')]
q = embed(sys.argv[1])
s = sorted(((sum(a * b for a, b in zip(q, embed(x["text"]))), x["id"]) for x in ch), reverse=True)
print("\n".join(i for _, i in s[:3]))
'''
CHUNKS = ''.join(json.dumps({'id': cid, 'text': t}, ensure_ascii=False) + '\n' for cid, _, _, t in CH)
S2 = setup(conf([]), put('/var/tmp/.ref.py', REF), files={f'{L}/search.py': SEARCH, f'{L}/chunks.jsonl': CHUNKS})
QS = ['연차 휴가는 매년 며칠 생기나요', '비밀번호는 며칠마다 바꿔야 하나요', 'VPN 접속이 자꾸 끊겨요', '백업은 며칠 동안 보관하나요', '운영 배포는 무슨 요일에 하나요', '출장 정산은 언제까지 신청하나요']
SAME = ('q=$(shuf -n1 -e ' + ' '.join(f'"{x}"' for x in QS) + '); '
        f'[ "$(cd {L} && timeout 10 python3 search.py "$q" 2>/dev/null)" = "$(timeout 10 python3 /var/tmp/.ref.py "$q" 2>/dev/null)" ]')
b.nt('파이썬으로 top-3 문단 검색기',
     SERVER + ' 임베딩 모델은 `etude-embed`(길이 1 벡터)입니다.\n\n'
     '`/srv/lab/search.py "질문"` 은 사내 위키 문단(`/srv/lab/chunks.jsonl`, 한 줄에 `{"id", "text"}`)에서 질문과 가장 가까운 문단 3개의 id 를 한 줄씩 찍는 검색기입니다. '
     '청크를 한 번에 임베딩하는 부분은 되어 있고, `TODO` 두 곳이 비어 있습니다. 채워서 `python3 /srv/lab/search.py "비밀번호는 며칠마다 바꿔야 하나요"` 가 유사도 큰 순서로 id 3개를 찍게 하세요.\n\n'
     '파이썬 도움말:\n'
     '- `zip(a, b)` 는 같은 자리 값을 짝지어 주고, `sum(식 for x, y in zip(a, b))` 는 그 식의 합이다.\n'
     '- `pairs = [(점수, id), ...]` 를 만들고 `pairs.sort(reverse=True)` 하면 점수 큰 순서다. `pairs[:k]` 는 앞의 k 개.\n'
     '- `embed_all([query])[0]` 은 질문 하나의 벡터다.',
     '질문 벡터는 청크와 같은 모델로 만들어야 합니다. 청크 벡터는 이미 vectors 에 청크와 같은 순서로 있습니다.',
     r'''python3 - <<'EOF'
p = '/srv/lab/search.py'
s = open(p).read()
s = s.replace("""    # TODO 1: 길이 1 벡터 a, b 의 코사인 유사도
    return 0.0""", """    # TODO 1: 길이 1 벡터 a, b 의 코사인 유사도
    return sum(x * y for x, y in zip(a, b))""")
s = s.replace("""    # TODO 2: 질문을 임베딩하고, 청크마다 cosine 을 구해 큰 순서로 k 개 청크의 id 목록을 돌려준다
    return []""", """    # TODO 2: 질문을 임베딩하고, 청크마다 cosine 을 구해 큰 순서로 k 개 청크의 id 목록을 돌려준다
    q = embed_all([query])[0]
    pairs = [(cosine(q, v), c["id"]) for v, c in zip(vectors, chunks)]
    pairs.sort(reverse=True)
    return [cid for _, cid in pairs[:k]]""")
open(p, 'w').write(s)
EOF
python3 /srv/lab/search.py "비밀번호는 며칠마다 바꿔야 하나요"

# 색인(청크 벡터)은 한 번에 묶어 받는다(요청 수·시간을 줄인다). 질문은 같은 모델로 임베딩해 내적 큰 순서로 k 개를 고른다''',
     S2,
     [chk('질문마다 유사도 큰 순서의 id 3개를 찍는다(1)', SAME),
      chk('질문마다 유사도 큰 순서의 id 3개를 찍는다(2)', SAME),
      chk('청크를 한 번의 요청으로 묶어 임베딩했다', f': > {LOG} && (cd {L} && timeout 10 python3 search.py "백업은 며칠 동안 보관하나요" >/dev/null 2>&1) && ' + logq(f'any(.[]; .path == "/v1/embeddings" and .status == 200 and .inputs == {len(CH)})'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    7: EX + '''cd /srv/lab
# 질문을 맨 앞(0번), 후보 셋을 그 뒤(1~3번)에 놓은 글 목록을 만든다
cat query.txt candidates.txt | jq -R . | jq -s '{model: "etude-embed", input: .}' > /tmp/emb_req.json
jq . /tmp/emb_req.json
curl -s $OPENAI_BASE_URL/embeddings -H "Authorization: Bearer $OPENAI_API_KEY" -H "Content-Type: application/json" -d @/tmp/emb_req.json > /tmp/emb.json

# 0번(질문)과 1, 2, 3번의 유사도를 차례로 본다
jq '[.data[0].embedding, .data[1].embedding] | transpose | map(.[0] * .[1]) | add' /tmp/emb.json
jq '[.data[0].embedding, .data[2].embedding] | transpose | map(.[0] * .[1]) | add' /tmp/emb.json
jq '[.data[0].embedding, .data[3].embedding] | transpose | map(.[0] * .[1]) | add' /tmp/emb.json
# 가장 큰 숫자가 나온 번호를 적는다
echo 2 > best.txt

# 질문과 겹치는 말이 많은 문장이 유사도가 크다. 진짜 임베딩은 말이 달라도 뜻이 같으면 가깝게 놓는 점이 다르다''',
    8: '''# 길이가 1 인 벡터라 내적이 곧 코사인 유사도다
```edit /srv/lab/search.py
     # TODO 1: 길이 1 벡터 a, b 의 코사인 유사도
-    return 0.0
+    return sum(x * y for x, y in zip(a, b))
 
```

# 질문도 같은 모델로 벡터로 바꾸고, 점수와 id 를 짝지어 큰 순서로 정렬한다
```edit /srv/lab/search.py
     # TODO 2: 질문을 임베딩하고, 청크마다 cosine 을 구해 큰 순서로 k 개 청크의 id 목록을 돌려준다
-    return []
+    q = embed_all([query])[0]
+    pairs = [(cosine(q, v), c["id"]) for v, c in zip(vectors, chunks)]
+    pairs.sort(reverse=True)
+    return [cid for _, cid in pairs[:k]]
 
```

python3 /srv/lab/search.py "비밀번호는 며칠마다 바꿔야 하나요"

# 색인(청크 벡터)은 한 번에 묶어 받는다(요청 수·시간을 줄인다). 질문은 같은 모델로 임베딩해 내적 큰 순서로 k 개를 고른다''',
})
