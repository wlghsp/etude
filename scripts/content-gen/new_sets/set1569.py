import sys, os, json, math, re; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import L, LOG, SERVER, put, conf, setup, logq, wiki_chunks, top_ids
import importlib.util
_spec = importlib.util.spec_from_file_location('set1568', os.path.join(os.path.dirname(__file__), 'set1568.py'))
_m = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_m)
PERF_DOCS = _m.PERF_DOCS
# 세트 1569: AI 단원 169(성능 테스트와 평가) 실습 세트. 실습 3.
# 실습 1: 정답 모음(골든 셋)으로 프롬프트 v1·v2 비교(정확히 맞은 수, 새로 틀린 질문). 서버 규칙이 질문·프롬프트마다 답을 정해 두어 기대값은 세트 원본에서 계산.
# 실습 2: 동시 요청 수에 따른 처리량(요청/초). 서버는 요청마다 스레드로 처리하고 첫 토큰까지 0.3초가 걸린다. 채점은 기록의 요청 수와 두 처리량의 비율.
# 실습 3: 검색 평가(recall@3, MRR). 순위는 이미지 서버의 임베딩과 같은 계산(ai_lab.top_ids)으로 세트 원본에서 미리 구한다.

b = SetBuilder(1569, '성능 테스트와 평가 2 (실습): 프롬프트 회귀 평가, 동시 요청 처리량, 검색 평가',
               'LLM 기능을 숫자로 평가하는 세 가지를 만듭니다. 정답 모음으로 두 프롬프트를 견주어 점수와 새로 틀린 질문을 찾고, 동시 요청 수를 바꿔 가며 처리량을 재고, '
               'RAG 검색이 정답 문단을 몇 번째에 찾는지 recall@3 와 MRR 로 잽니다.',
               'linux-ai', 'AI', 169, 101, '⏱️', PERF_DOCS, 1569)
b.use_case = '프롬프트·모델·검색 설정을 바꿀 때마다 같은 모음으로 돌려 "나아졌나, 무엇이 망가졌나" 를 확인하고, 동시 사용자가 늘 때 처리량을 미리 잴 수 있어요.'

# ---- 실습 1: 골든 셋으로 프롬프트 v1·v2 비교
GOLD = [('t01', '카드 결제가 두 번 됐어요', '결제'), ('t02', '택배가 일주일째 안 와요', '배송'), ('t03', '비밀번호를 바꾸고 싶어요', '계정'),
        ('t04', '환불은 언제 들어오나요', '결제'), ('t05', '주소를 잘못 적었어요', '배송'), ('t06', '로그인이 안 돼요', '계정'),
        ('t07', '영수증을 다시 받고 싶어요', '결제'), ('t08', '상자가 찢어져서 왔어요', '배송'), ('t09', '이메일 주소를 바꾸려면', '계정'),
        ('t10', '할부로 바꿀 수 있나요', '결제'), ('t11', '배달 기사님 연락처 알려 주세요', '배송'), ('t12', '탈퇴하고 싶어요', '계정')]
# 모델 답(끝 마침표·빈칸이 붙기도 한다). v1 은 t04·t08·t11 을, v2 는 t07·t12 를 틀린다.
V1 = {'t04': '배송', 't08': '결제.', 't11': '계정'}
V2 = {'t07': '계정', 't12': '결제', 't03': ' 계정.', 't05': '배송.'}
ans = lambda v, tid, lab: v.get(tid, lab)
norm = lambda s: s.strip(' .')
rules = []
for ver, v in (('v1', V1), ('v2', V2)):
    for tid, text, lab in GOLD:
        rules.append({'if': {'last': 'user', 'system': f'분류기 {ver}', 'match': '^' + re.escape(text) + '$'}, 'say': ans(v, tid, lab)})
ok = {ver: {tid for tid, text, lab in GOLD if norm(ans(v, tid, lab)) == lab} for ver, v in (('v1', V1), ('v2', V2))}
EXPECT1 = {'v1_correct': len(ok['v1']), 'v2_correct': len(ok['v2']), 'regressions': sorted(ok['v1'] - ok['v2'])}
assert EXPECT1 == {'v1_correct': 9, 'v2_correct': 10, 'regressions': ['t07', 't12']}
PROMPTS = {'v1': '너는 고객 문의 분류기 v1 이다. 결제, 배송, 계정 가운데 하나로만 답하라.',
           'v2': '너는 고객 문의 분류기 v2 이다. 문의를 읽고 결제·배송·계정 가운데 가장 알맞은 하나만 답하라.'}
EVAL = '''import json
from openai import OpenAI

client = OpenAI()
gold = [json.loads(line) for line in open('/srv/lab/golden.jsonl')]   # {"id": "t01", "text": "...", "label": "결제"}
prompts = {v: open(f'/srv/lab/prompt_{v}.txt').read().strip() for v in ("v1", "v2")}


def classify(system, text):
    r = client.chat.completions.create(model="etude-mini", temperature=0, messages=[
        {"role": "system", "content": system}, {"role": "user", "content": text}])
    return r.choices[0].message.content


# TODO: 두 프롬프트로 골든 셋 전체를 분류해 정답(label)과 비교한다(답 앞뒤의 빈칸과 마침표는 떼고 비교: .strip(" .")).
#       /srv/lab/report.json 에 {"v1_correct": 맞은 수, "v2_correct": 맞은 수, "regressions": [v1 은 맞고 v2 는 틀린 id, 이름 순]} 을 쓴다
'''
files1 = {f'{L}/golden.jsonl': ''.join(json.dumps({'id': t, 'text': x, 'label': y}, ensure_ascii=False) + '\n' for t, x, y in GOLD),
          f'{L}/prompt_v1.txt': PROMPTS['v1'] + '\n', f'{L}/prompt_v2.txt': PROMPTS['v2'] + '\n', f'{L}/eval.py': EVAL}
S1 = setup(conf(rules, fallback='기타'), files=files1)
b.nt('골든 셋으로 두 프롬프트 견주기',
     SERVER + '\n\n'
     '고객 문의 분류 프롬프트를 v1 에서 v2 로 바꾸려 합니다. `/srv/lab/golden.jsonl` 은 정답이 붙은 문의 12개(골든 셋), `/srv/lab/prompt_v1.txt`·`prompt_v2.txt` 는 두 프롬프트입니다. '
     '`/srv/lab/eval.py` 의 `TODO` 를 채워 두 프롬프트로 골든 셋 전체를 분류하고 결과를 `/srv/lab/report.json` 에 쓰세요.\n\n'
     '- 비교: 모델 답의 앞뒤 빈칸과 마침표를 떼고(`.strip(" .")`) 정답과 같으면 맞음.\n'
     '- 꼴: `{"v1_correct": 맞은 수, "v2_correct": 맞은 수, "regressions": [v1 은 맞혔는데 v2 는 틀린 id, 이름 순]}`\n'
     '- 평가 호출은 늘 같은 답이 나오게 `temperature=0` 으로 합니다(`classify` 에 이미 들어 있음).\n\n'
     'v2 가 점수는 높아도 새로 틀린 문의가 있는지가 핵심입니다.',
     '맞은 id 모으기: right = {v: {g["id"] for g in gold if classify(prompts[v], g["text"]).strip(" .") == g["label"]} for v in prompts}. 새로 틀린 것: sorted(right["v1"] - right["v2"]).',
     r'''cat >> /srv/lab/eval.py <<'EOF'
right = {v: {g["id"] for g in gold if classify(prompts[v], g["text"]).strip(" .") == g["label"]} for v in prompts}
report = {"v1_correct": len(right["v1"]), "v2_correct": len(right["v2"]), "regressions": sorted(right["v1"] - right["v2"])}
json.dump(report, open("/srv/lab/report.json", "w"), ensure_ascii=False)
print(report)
EOF
python3 /srv/lab/eval.py

# 점수가 오른 v2 도 전에 맞던 t07·t12 를 틀린다. 반영하려면 그 두 사례를 보고 프롬프트를 다시 고친다''',
     S1,
     [chk('점수와 새로 틀린 문의가 맞다', f"jq -e '. == {json.dumps(EXPECT1, ensure_ascii=False)}' {L}/report.json >/dev/null"),
      chk('두 프롬프트로 12개씩 temperature 0 으로 돌렸다',
          logq('([.[] | select(.path == "/v1/chat/completions" and .status == 200 and .temperature == 0)] | (map(select(.messages[0].content | test("분류기 v1"))) | length) >= 12 and (map(select(.messages[0].content | test("분류기 v2"))) | length) >= 12)'))])

# ---- 실습 2: 동시 요청 수와 처리량
BENCH = '''import json, sys, time
from concurrent.futures import ThreadPoolExecutor
from openai import OpenAI

client = OpenAI()
n, c = int(sys.argv[1]), int(sys.argv[2])   # 요청 수, 동시에 보낼 수


def one(i):
    client.chat.completions.create(model="etude-mini", messages=[{"role": "user", "content": f"상태 확인 {i}"}])


t0 = time.perf_counter()
# TODO: one(0) … one(n-1) 을 동시에 c 개씩 돌린다(ThreadPoolExecutor(max_workers=c) 와 map). 모두 끝날 때까지 기다린다
elapsed = time.perf_counter() - t0
print(json.dumps({"requests": n, "concurrency": c, "elapsed_s": round(elapsed, 3), "rps": round(n / elapsed, 2)}))
'''
S2 = setup(conf([{'if': {'last': 'user'}, 'say': '정상'}], models={'etude-mini': {'context': 2048, 'ttft_ms': 300}}), files={f'{L}/bench.py': BENCH})
B1, B6 = f'{L}/b1.json', f'{L}/b6.json'
b.nt('동시 요청 수에 따른 처리량 재기',
     SERVER + ' 이 문제의 `etude-mini` 는 요청마다 답이 나오기까지 약 0.3초가 걸리고, 서버는 여러 요청을 동시에 처리합니다.\n\n'
     '`/srv/lab/bench.py 요청수 동시수` 는 요청을 보내고 걸린 시간과 처리량(요청/초)을 JSON 한 줄로 찍습니다. 지금은 아무것도 보내지 않습니다. '
     '`TODO` 를 채워 요청 `n` 개를 동시에 `c` 개씩 보내고 모두 끝날 때까지 기다리게 하세요.\n\n'
     '- `ThreadPoolExecutor(max_workers=c)` 는 함수를 최대 c 개 스레드로 동시에 돌리는 도구입니다. `with ThreadPoolExecutor(max_workers=c) as ex: list(ex.map(one, range(n)))` 처럼 쓰면 끝날 때까지 기다립니다.\n\n'
     '그다음 `python3 /srv/lab/bench.py 6 1 > /srv/lab/b1.json` 과 `python3 /srv/lab/bench.py 6 6 > /srv/lab/b6.json` 을 돌려 처리량을 견주세요.',
     'list(...) 로 감싸야 map 의 결과를 다 받을 때까지(모든 요청이 끝날 때까지) 기다립니다. 동시 1 이면 약 6 × 0.3초, 동시 6 이면 약 0.3초가 걸립니다.',
     r'''python3 - <<'EOF'
p = '/srv/lab/bench.py'
s = open(p).read()
s = s.replace("""elapsed = time.perf_counter() - t0
""", """with ThreadPoolExecutor(max_workers=c) as ex:
    list(ex.map(one, range(n)))
elapsed = time.perf_counter() - t0
""")
open(p, 'w').write(s)
EOF
cd /srv/lab
python3 bench.py 6 1 > b1.json
python3 bench.py 6 6 > b6.json
cat b1.json b6.json

# 응답을 기다리는 시간이 대부분인 LLM 호출은 동시에 보내면 처리량이 크게 는다. 다만 서비스의 요청 한도(429)와 비용 한도 안에서 정한다''',
     S2,
     [chk('b1.json·b6.json 이 6개 요청의 측정 결과다',
          f'jq -e \'.requests == 6 and .concurrency == 1\' {B1} >/dev/null && jq -e \'.requests == 6 and .concurrency == 6\' {B6} >/dev/null'),
      chk('지금 다시 재도 동시 6 의 처리량이 동시 1 의 3배를 넘고 요청이 실제로 갔다',
          f': > {LOG}; cd {L} && o1=$(timeout 30 python3 bench.py 6 1) && o6=$(timeout 30 python3 bench.py 6 6) && '
          f'[ "$(echo "$o1" | jq .rps)" != null ] && python3 -c "import json,sys; a,b=json.loads(sys.argv[1]),json.loads(sys.argv[2]); sys.exit(0 if b[\'rps\'] > 3 * a[\'rps\'] and a[\'elapsed_s\'] >= 1.5 else 1)" "$o1" "$o6" && '
          + logq('[.[] | select(.path == "/v1/chat/completions" and .status == 200)] | length == 12'))])

# ---- 실습 3: 검색 평가 recall@3, MRR
CH = [(c[0], c[3]) for c in wiki_chunks()]
QS = [('연차는 다음 해로 며칠까지 넘길 수 있나요?', 'hr-leave#1'), ('휴가 신청은 언제까지 승인받아야 하나요?', 'hr-leave#2'),
      ('출장 영수증은 언제까지 정산 신청하나요?', 'hr-trip#2'), ('비밀번호를 여러 번 틀려서 잠겼어요', 'it-password#2'),
      ('집에서 일할 때 사내 시스템 접속 방법', 'it-vpn#1'), ('VPN 이 계속 끊겨요', 'it-vpn#2'),
      ('배포 후 오류가 늘면 어떻게 하나요?', 'ops-deploy#2'), ('아파서 쉬면 서류가 필요한가요?', 'hr-leave#3')]
RANKS = [top_ids(q, CH, k=len(CH)).index(g) + 1 for q, g in QS]
EXPECT3 = {'recall_at_3': round(sum(r <= 3 for r in RANKS) / len(QS), 3), 'mrr': round(sum(1 / r for r in RANKS) / len(QS), 3),
           'missed': sorted(g for (q, g), r in zip(QS, RANKS) if r > 3)}
assert EXPECT3['recall_at_3'] == 0.75 and EXPECT3['missed'] == ['hr-leave#3', 'it-vpn#2'], (RANKS, EXPECT3)
RETR = '''import json
from openai import OpenAI

client = OpenAI()
chunks = [json.loads(line) for line in open('/srv/lab/chunks.jsonl')]     # {"id": "hr-leave#1", "text": "..."}
evalset = [json.loads(line) for line in open('/srv/lab/evalset.jsonl')]   # {"question": "...", "relevant": "hr-leave#1"}

vecs = [d.embedding for d in client.embeddings.create(model="etude-embed", input=[c["text"] for c in chunks]).data]


def rank(question):
    """질문과 가까운 순서로 정렬한 청크 id 목록(점수가 같으면 id 역순)."""
    q = client.embeddings.create(model="etude-embed", input=question).data[0].embedding
    scored = sorted(((sum(a * b for a, b in zip(q, v)), c["id"]) for c, v in zip(chunks, vecs)), reverse=True)
    return [cid for s, cid in scored]


# TODO: 질문마다 정답 청크(relevant)가 rank 결과에서 몇 번째(1부터)인지 구해
#   recall_at_3 = 정답이 3위 안에 든 질문 비율, mrr = (1/순위)의 평균 (둘 다 round(…, 3)),
#   missed = 3위 안에 못 든 질문의 정답 id(이름 순) 을 /srv/lab/metrics.json 에 쓴다
'''
files3 = {f'{L}/chunks.jsonl': ''.join(json.dumps({'id': i, 'text': t}, ensure_ascii=False) + '\n' for i, t in CH),
          f'{L}/evalset.jsonl': ''.join(json.dumps({'question': q, 'relevant': g}, ensure_ascii=False) + '\n' for q, g in QS),
          f'{L}/retrieval_eval.py': RETR}
S3 = setup(conf([]), files=files3)
b.nt('RAG 검색 평가: recall@3 와 MRR',
     SERVER + ' 임베딩 모델은 `etude-embed` 입니다(겹치는 말로 가까움을 정하는 흉내).\n\n'
     'RAG 의 답이 틀리는 큰 원인은 검색이 정답 문단을 못 가져오는 것입니다. `/srv/lab/evalset.jsonl` 은 질문마다 정답 청크 id 를 붙인 평가 모음 8개, `/srv/lab/chunks.jsonl` 은 사내 위키 청크입니다. '
     '`/srv/lab/retrieval_eval.py` 의 `rank(질문)` 은 가까운 순서의 청크 id 목록을 돌려줍니다(이미 되어 있음).\n\n'
     '`TODO` 를 채워 `/srv/lab/metrics.json` 에 다음을 쓰세요.\n'
     '- `recall_at_3`: 정답 청크가 3위 안에 든 질문의 비율\n'
     '- `mrr`: 질문마다 1/(정답 순위) 의 평균(Mean Reciprocal Rank, 1위면 1, 2위면 0.5)\n'
     '- 둘 다 `round(값, 3)`. `missed`: 3위 안에 못 든 질문의 정답 id 목록(이름 순)\n\n'
     '어떤 질문을 놓쳤는지 보고 그 까닭(질문과 문단의 말이 겹치지 않음)을 생각해 보세요.',
     '순위: rank(q).index(정답) + 1. 비율: sum(r <= 3 for r in ranks) / len(ranks). mrr: sum(1 / r for r in ranks) / len(ranks).',
     r'''cat >> /srv/lab/retrieval_eval.py <<'EOF'
ranks = [rank(e["question"]).index(e["relevant"]) + 1 for e in evalset]
metrics = {"recall_at_3": round(sum(r <= 3 for r in ranks) / len(ranks), 3),
           "mrr": round(sum(1 / r for r in ranks) / len(ranks), 3),
           "missed": sorted(e["relevant"] for e, r in zip(evalset, ranks) if r > 3)}
json.dump(metrics, open("/srv/lab/metrics.json", "w"), ensure_ascii=False)
print(ranks, metrics)
EOF
python3 /srv/lab/retrieval_eval.py

# "VPN 이 계속 끊겨요"(끊겨요/끊기면), "아파서 쉬면 서류"(쉬면/병가)는 겹치는 말이 적어 점수가 잡음 수준이라 놓친다. 이 실습의 임베딩은 겹치는 말 흉내라 그렇고, 진짜 임베딩은 뜻으로 가깝게 본다. 질문 바꿔 쓰기·동의어(1557)나 모델 교체로 고칠 곳이 숫자로 드러난다''',
     S3,
     [chk('recall@3 와 MRR, 놓친 질문이 맞다', f"jq -e '. == {json.dumps(EXPECT3, ensure_ascii=False)}' {L}/metrics.json >/dev/null"),
      chk('임베딩으로 실제로 검색했다', logq('[.[] | select(.path == "/v1/embeddings" and .status == 200)] | length >= 9'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 프롬프트마다 맞힌 문의의 id 를 모으고, v1 에만 있는 id 를 골라낸다
```edit /srv/lab/eval.py
 #       /srv/lab/report.json 에 {"v1_correct": 맞은 수, "v2_correct": 맞은 수, "regressions": [v1 은 맞고 v2 는 틀린 id, 이름 순]} 을 쓴다
+right = {"v1": [], "v2": []}
+for v in ("v1", "v2"):
+    for g in gold:
+        answer = classify(prompts[v], g["text"]).strip(" .")
+        if answer == g["label"]:
+            right[v].append(g["id"])
+
+report = {
+    "v1_correct": len(right["v1"]),
+    "v2_correct": len(right["v2"]),
+    "regressions": sorted(i for i in right["v1"] if i not in right["v2"]),
+}
+with open("/srv/lab/report.json", "w") as f:
+    json.dump(report, f)
+print(report)
```

python3 /srv/lab/eval.py

# 점수가 오른 v2 도 전에 맞던 t07·t12 를 틀린다. 반영하려면 그 두 사례를 보고 프롬프트를 다시 고친다''',
    2: '''# max_workers 가 동시에 도는 수다. list 로 감싸야 모두 끝날 때까지 기다린다
```edit /srv/lab/bench.py
 # TODO: one(0) … one(n-1) 을 동시에 c 개씩 돌린다(ThreadPoolExecutor(max_workers=c) 와 map). 모두 끝날 때까지 기다린다
+with ThreadPoolExecutor(max_workers=c) as ex:
+    list(ex.map(one, range(n)))
 elapsed = time.perf_counter() - t0
```

cd /srv/lab
python3 bench.py 6 1 > b1.json
python3 bench.py 6 6 > b6.json
cat b1.json b6.json

# 응답을 기다리는 시간이 대부분인 LLM 호출은 동시에 보내면 처리량이 크게 는다. 다만 서비스의 요청 한도(429)와 비용 한도 안에서 정한다''',
    3: '''# 질문마다 정답이 몇 위인지 모은 뒤, 3위 안의 비율과 1/순위 의 평균을 낸다. index 는 0부터 세므로 1을 더한다
```edit /srv/lab/retrieval_eval.py
 #   missed = 3위 안에 못 든 질문의 정답 id(이름 순) 을 /srv/lab/metrics.json 에 쓴다
+ranks = []
+missed = []
+for e in evalset:
+    r = rank(e["question"]).index(e["relevant"]) + 1
+    ranks.append(r)
+    if r > 3:
+        missed.append(e["relevant"])
+
+n = len(ranks)
+metrics = {
+    "recall_at_3": round((n - len(missed)) / n, 3),
+    "mrr": round(sum(1 / r for r in ranks) / n, 3),
+    "missed": sorted(missed),
+}
+with open("/srv/lab/metrics.json", "w") as f:
+    json.dump(metrics, f)
+print(ranks, metrics)
```

python3 /srv/lab/retrieval_eval.py

# "VPN 이 계속 끊겨요"(끊겨요/끊기면), "아파서 쉬면 서류"(쉬면/병가)는 겹치는 말이 적어 점수가 잡음 수준이라 놓친다. 이 실습의 임베딩은 겹치는 말 흉내라 그렇고, 진짜 임베딩은 뜻으로 가깝게 본다. 질문 바꿔 쓰기·동의어(1557)나 모델 교체로 고칠 곳이 숫자로 드러난다''',
})
