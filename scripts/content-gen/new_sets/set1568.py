import sys, os, json; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import L, LOG, SERVER, put, conf, setup, logq
# 세트 1568: AI 단원 169(성능 테스트와 평가) 첫 세트. 객관식 4 + 빈칸 1 + 순서 1 + 실습 2.
# 근거: 명세 docs/specs/spec_ai_category.md. 가짜 서버의 모델별 지연(ttft_ms 첫 토큰, tok_ms 토큰당)으로 첫 토큰 시간과 전체 시간을 재고,
# 무작위로 만든 지연 기록에서 p50·p95·p99 를 구한다(평균이 꼬리를 숨긴다). 시간 채점은 넉넉한 범위와 두 모델의 대소만 본다(검증 러너 CPU 1 에서도 흔들리지 않게).
# 겹침: 1551 은 429 재시도(SDK), 1550 은 max_tokens. 1569 는 정답 모음으로 프롬프트 비교, 동시 요청 처리량, 검색 평가(recall@3·MRR).

PERF_DOCS = [{"title": "OpenAI API 문서: Latency optimization", "url": "https://platform.openai.com/docs/guides/latency-optimization"},
             {"title": "OpenAI API 문서: Evals", "url": "https://platform.openai.com/docs/guides/evals"}]

b = SetBuilder(1568, '성능 테스트와 평가 1: 첫 토큰 시간, 꼬리 지연',
               'LLM 기능이 얼마나 빠르고 얼마나 잘 맞는지 재는 법을 다룹니다. 퀴즈로 첫 토큰 시간(TTFT), 꼬리 지연(p95), 정답 모음으로 하는 회귀 평가, LLM 채점자의 치우침을 짚고, '
               '스트리밍으로 두 모델의 첫 토큰 시간과 전체 시간을 재어 비교한 뒤, 지연 기록에서 p50·p95·p99 를 구해 평균이 숨기는 느린 요청을 찾습니다.',
               'linux-ai', 'AI', 169, 100, '⏱️', PERF_DOCS, 1568)
b.use_case = 'LLM 기능을 내놓기 전에 "얼마나 빨리 보이기 시작하나, 느린 요청은 얼마나 느리나" 를 숫자로 재고, 모델·설정을 바꿀 때 근거로 쓸 수 있어요.'

b.choice('스트리밍이 줄이는 것',
         '채팅 화면에 답을 스트리밍(stream)으로 보여 주게 바꿨습니다. 크게 줄어드는 것은?',
         '모델이 답을 다 만드는 데 걸리는 시간 자체는 그대로입니다.',
         ['첫 글자가 보이기까지 기다리는 시간', '모델이 답 전체를 다 만드는 데 걸리는 시간', '요청 하나에 드는 입력과 출력 토큰 수', '같은 시간에 서버가 받을 수 있는 요청 수'], 0,
         '스트리밍은 만든 토큰을 조각으로 바로 보내므로 사용자가 첫 글자를 보는 시간(TTFT, time to first token)이 짧아집니다. '
         '모델이 답 전체를 만드는 시간과 토큰 수(비용)는 그대로입니다. 체감 속도는 TTFT, 일괄 처리 속도는 전체 시간·초당 토큰으로 봅니다.')
b.choice('평균은 괜찮은데 느리다는 불만',
         '응답 시간 평균이 0.8초로 괜찮은데 "가끔 너무 느리다" 는 불만이 계속 옵니다. 먼저 볼 숫자는?',
         '대부분의 요청이 아니라 가장 느린 몇 퍼센트입니다.',
         ['p95·p99 같은 꼬리 지연', '요청 전체의 평균 응답 시간', '가장 빨랐던 요청의 응답 시간', '하루 동안 받은 요청 수 합계'], 0,
         '평균은 많은 빠른 요청에 묻혀 느린 꼬리를 숨깁니다. p95 는 "요청 100개 가운데 95개가 이 시간 안에 끝난다" 는 값이라, p95·p99 가 크면 일부 사용자가 자주 오래 기다린다는 뜻입니다. '
         '응답 시간 목표(SLO)도 보통 p95·p99 로 정합니다.')
b.choice('몇 개 물어보고 배포',
         '프롬프트를 고친 뒤 질문 몇 개를 손으로 넣어 보니 좋아 보여 배포했습니다. 이 방식의 가장 큰 위험은?',
         '고치기 전에 잘 되던 것들은 확인했나요?',
         ['전에 맞던 질문이 틀려진 것을 놓친다', '토큰 비용이 두 배로 늘어나게 된다', '모델이 프롬프트를 외워 버리게 된다', '배포가 늦어져 기다리는 사람이 생긴다'], 0,
         '프롬프트·모델을 바꾸면 고치려던 사례는 좋아져도 다른 사례가 나빠지는 일(회귀)이 흔합니다. 정답이 있는 질문 모음(골든 셋)을 정해 두고 바꾸기 전과 뒤를 같은 모음으로 돌려 '
         '점수와 "새로 틀린 질문" 을 비교해야 합니다. 손으로 몇 개 보는 것은 맞는 사례만 보게 되기 쉽습니다.')
b.choice('LLM 에게 두 답을 비교시킬 때',
         'LLM 에게 "답 A 와 답 B 중 어느 쪽이 나은가" 를 채점시킵니다. 흔한 치우침을 줄이는 방법은?',
         'LLM 채점자는 내용과 상관없는 것에도 끌립니다.',
         ['순서를 바꿔 두 번 물어 결과를 맞춰 본다', '점수 범위를 1~100 으로 넓혀 더 세밀하게 받는다', '채점용 모델의 temperature 를 1 로 올린다', '두 답을 하나로 합쳐 한 번에 채점시킨다'], 0,
         'LLM 채점자는 먼저 나온 답(또는 뒤에 나온 답), 더 긴 답, 자기와 비슷한 말투의 답을 고르는 치우침이 있습니다. A·B 순서를 바꿔 두 번 묻고 결과가 엇갈리면 무승부로 보는 식으로 줄입니다. '
         '정답이 분명한 일은 LLM 채점보다 정답 비교(정확히 맞음)가 낫습니다.')
b.fill('첫 토큰 시간 재기',
       '파이썬 SDK 로 첫 토큰 시간(TTFT)을 잽니다. 빈칸을 채우세요.',
       '시간을 재는 함수와, 조각으로 받는 옵션입니다.',
       't0 = time.{0}()\nfor chunk in client.chat.completions.create(model=m, messages=msgs, {1}=True):\n    if chunk.choices and chunk.choices[0].delta.content:\n        ttft = time.perf_counter() - t0\n        break',
       ['perf_counter', 'stream', 'sleep', 'chunked', 'clock', 'async'], [0, 1],
       '`time.perf_counter()` 는 짧은 시간을 재기 좋은 시계이고, `stream=True` 면 답이 조각(chunk)으로 옵니다. 첫 조각은 역할만 담고 내용이 빈 경우가 많으므로, 내용이 있는 첫 조각까지의 시간을 TTFT 로 봅니다.')
b.order('프롬프트를 바꿀 때의 평가',
        '프롬프트를 바꾸기 전후를 비교해 반영할지 정하는 순서를 놓으세요.',
        '비교하려면 같은 질문 모음으로 두 번 돌려야 합니다.',
        ['새 프롬프트로 같은 모음을 돌린다',
         '정답이 있는 질문 모음을 정한다',
         '점수와 새로 틀린 질문을 보고 정한다',
         '지금 프롬프트로 돌려 기준 점수를 남긴다'],
        [1, 3, 0, 2],
        '질문 모음 정하기 → 지금 프롬프트로 기준 점수 → 같은 모음으로 새 프롬프트 → 점수와 새로 틀린 질문(회귀)을 보고 결정. 매번 같은 모음을 쓰고 temperature 를 0 으로 두어야 차이가 프롬프트 때문인지 알 수 있습니다(1569 실습 1).')

# ---- 실습 1: 두 모델의 첫 토큰 시간과 전체 시간
ANSWER = '배포 전에 바뀐 내용을 검토하고, 테스트를 모두 통과한 뒤, 사용자가 적은 시간에 조금씩 나눠 내보내세요.'
MODELS = {'etude-a': {'context': 4096, 'ttft_ms': 700, 'tok_ms': 5}, 'etude-b': {'context': 4096, 'ttft_ms': 60, 'tok_ms': 45}}
BENCH = '''import json, time
from openai import OpenAI

client = OpenAI()
result = {}
for model in ["etude-a", "etude-b"]:
    t0 = time.perf_counter()
    first = None
    stream = client.chat.completions.create(
        model=model, messages=[{"role": "user", "content": "배포 요령을 알려 줘"}], stream=True)
    for chunk in stream:
        # TODO 1: 내용이 있는 첫 조각(chunk.choices 가 있고 chunk.choices[0].delta.content 가 빈 글이 아님)이
        #         온 시각(time.perf_counter())을 first 에 한 번만 적는다
        pass
    end = time.perf_counter()
    # TODO 2: result[model] = {"ttft_ms": 첫 토큰까지, "total_ms": 끝까지} (밀리초, round 로 정수)

json.dump(result, open("/srv/lab/result.json", "w"), indent=1)
print(result)
'''
S1 = setup(conf([{'if': {'last': 'user'}, 'say': ANSWER}], models=MODELS), files={f'{L}/bench.py': BENCH})
R = f'{L}/result.json'
b.nt('두 모델의 첫 토큰 시간과 전체 시간 재기',
     SERVER + ' 이 서버의 모델 `etude-a`, `etude-b` 는 진짜처럼 첫 토큰까지의 시간과 토큰마다 걸리는 시간이 정해져 있습니다(값은 재 보고 알아내세요).\n\n'
     '`/srv/lab/bench.py` 는 두 모델에 같은 질문을 스트리밍으로 보냅니다. 두 `TODO` 를 채워 모델마다 첫 토큰 시간(`ttft_ms`)과 전체 시간(`total_ms`)을 밀리초 정수로 `/srv/lab/result.json` 에 남기세요. '
     '첫 조각은 역할만 담고 내용이 빈 글이라, 내용이 있는 첫 조각까지를 재야 합니다.\n\n'
     '`python3 /srv/lab/bench.py` 로 돌려 보고, 어느 모델이 먼저 보이기 시작하고 어느 모델이 먼저 끝나는지 비교해 보세요.',
     '첫 번째로만 적기: if first is None and chunk.choices and chunk.choices[0].delta.content: first = time.perf_counter(). 밀리초: round((first - t0) * 1000).',
     r'''python3 - <<'EOF'
p = '/srv/lab/bench.py'
s = open(p).read()
s = s.replace("""        pass
""", """        if first is None and chunk.choices and chunk.choices[0].delta.content:
            first = time.perf_counter()
""")
s = s.replace("""    # TODO 2: result[model] = {"ttft_ms": 첫 토큰까지, "total_ms": 끝까지} (밀리초, round 로 정수)
""", """    result[model] = {"ttft_ms": round((first - t0) * 1000), "total_ms": round((end - t0) * 1000)}
""")
open(p, 'w').write(s)
EOF
python3 /srv/lab/bench.py
# etude-a: 첫 토큰은 늦지만(약 0.7초) 빨리 끝난다. etude-b: 바로 보이기 시작하지만 끝까지는 더 오래 걸린다

# 채팅처럼 사람이 보는 화면은 첫 토큰 시간, 일괄 처리는 전체 시간을 기준으로 모델을 고른다''',
     S1,
     [chk('스트리밍 요청을 두 모델에 보냈다', logq('any(.[]; .model == "etude-a" and .stream == true and .status == 200) and any(.[]; .model == "etude-b" and .stream == true and .status == 200)')),
      chk('첫 토큰 시간: etude-a 는 늦고(0.5초 넘게) etude-b 는 빠르다(0.4초 아래)',
          f'jq -e \'(.["etude-a"].ttft_ms | type == "number" and . >= 500) and (.["etude-b"].ttft_ms | type == "number" and . < 400)\' {R} >/dev/null'),
      chk('전체 시간: etude-a 가 etude-b 보다 먼저 끝난다',
          f'jq -e \'.["etude-a"].total_ms < .["etude-b"].total_ms and .["etude-a"].total_ms >= .["etude-a"].ttft_ms and .["etude-b"].total_ms >= 1500\' {R} >/dev/null')])

# ---- 실습 2: 지연 기록에서 p50·p95·p99
GEN_LAT = r'''python3 - <<'PY'
import json, random
r = random.Random()
out = []
for route, base, slow in (('/chat', 700, 0.06), ('/search', 120, 0.03)):
    for _ in range(r.randint(400, 600)):
        ms = int(r.lognormvariate(0, 0.25) * base)
        if r.random() < slow:
            ms = int(ms * r.uniform(5, 12))
        out.append({'route': route, 'ms': ms})
r.shuffle(out)
open('/srv/lab/latency.jsonl', 'w').write(''.join(json.dumps(x) + '\n' for x in out))
PY
'''
PCT_REF = r'''import json, math
rows = [json.loads(l) for l in open('/srv/lab/latency.jsonl') if l.strip()]
def pct(v, p):
    return v[math.ceil(p / 100 * len(v)) - 1]
for route in sorted({x['route'] for x in rows}):
    v = sorted(x['ms'] for x in rows if x['route'] == route)
    print(f'{route} avg={round(sum(v) / len(v))} p50={pct(v, 50)} p95={pct(v, 95)} p99={pct(v, 99)}')
'''
PCT = '''import json, math

rows = [json.loads(line) for line in open('/srv/lab/latency.jsonl')]   # {"route": "/chat", "ms": 812}


def pct(values, p):
    """정렬된 values 의 p 백분위수(nearest-rank): 앞에서 ceil(p/100 × 개수) 번째 값."""
    # TODO 1
    return 0


for route in sorted({x["route"] for x in rows}):
    v = sorted(x["ms"] for x in rows if x["route"] == route)
    # TODO 2: 한 줄에 "경로 avg=평균 p50=… p95=… p99=…" 를 찍는다(평균은 round 로 정수)
'''
S2 = setup(conf([]), GEN_LAT + put('/var/tmp/.lab_ref.py', PCT_REF), files={f'{L}/pct.py': PCT})
b.nt('지연 기록에서 꼬리 지연(p95·p99) 구하기',
     '`/srv/lab/latency.jsonl` 은 LLM 기능의 하루치 응답 시간 기록입니다(한 줄에 `{"route": "/chat", "ms": 812}`). 기록은 문제를 열 때마다 새로 만들어집니다.\n\n'
     '`/srv/lab/pct.py` 의 두 `TODO` 를 채워 경로마다(이름 순) 한 줄씩 다음 꼴로 찍게 하세요.\n'
     '`/chat avg=731 p50=702 p95=1180 p99=6420`\n\n'
     '- 백분위수는 nearest-rank 방식: 정렬된 값에서 앞에서 `ceil(p/100 × 개수)` 번째 값(파이썬 목록 번호로는 그 수 빼기 1). `math.ceil` 은 올림입니다.\n'
     '- 평균은 `round` 로 정수.\n\n'
     '평균과 p99 를 견주어 보세요. 평균만 보면 느린 요청이 보이지 않습니다.',
     'pct: return values[math.ceil(p / 100 * len(values)) - 1]. 찍기: print(f"{route} avg={round(sum(v) / len(v))} p50={pct(v, 50)} p95={pct(v, 95)} p99={pct(v, 99)}").',
     r'''python3 - <<'EOF'
p = '/srv/lab/pct.py'
s = open(p).read()
s = s.replace("""    # TODO 1
    return 0
""", """    return values[math.ceil(p / 100 * len(values)) - 1]
""")
s = s.replace("""    # TODO 2: 한 줄에 "경로 avg=평균 p50=… p95=… p99=…" 를 찍는다(평균은 round 로 정수)
""", """    print(f"{route} avg={round(sum(v) / len(v))} p50={pct(v, 50)} p95={pct(v, 95)} p99={pct(v, 99)}")
""")
open(p, 'w').write(s)
EOF
python3 /srv/lab/pct.py

# 평균은 대부분의 빠른 요청에 묻혀 느린 꼬리를 숨긴다. 목표(SLO)와 알림은 p95·p99 로 잡는다''',
     S2,
     [chk('경로마다 평균과 p50·p95·p99 가 맞다', f'[ "$(cd {L} && timeout 10 python3 pct.py)" = "$(python3 /var/tmp/.lab_ref.py)" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    7: '''# 글이 든 첫 조각이 온 시각만 적는다. 시각의 차이는 초라서 1000 을 곱한다
```edit /srv/lab/bench.py
         #         온 시각(time.perf_counter())을 first 에 한 번만 적는다
-        pass
+        if first is None and chunk.choices and chunk.choices[0].delta.content:
+            first = time.perf_counter()
     end = time.perf_counter()
-    # TODO 2: result[model] = {"ttft_ms": 첫 토큰까지, "total_ms": 끝까지} (밀리초, round 로 정수)
+    result[model] = {"ttft_ms": round((first - t0) * 1000), "total_ms": round((end - t0) * 1000)}
 
```

python3 /srv/lab/bench.py
# etude-a: 첫 토큰은 늦지만(약 0.7초) 빨리 끝난다. etude-b: 바로 보이기 시작하지만 끝까지는 더 오래 걸린다

# 채팅처럼 사람이 보는 화면은 첫 토큰 시간, 일괄 처리는 전체 시간을 기준으로 모델을 고른다''',
    8: '''# 목록 번호는 0부터라 1 을 뺀다
```edit /srv/lab/pct.py
     ""\"정렬된 values 의 p 백분위수(nearest-rank): 앞에서 ceil(p/100 × 개수) 번째 값.""\"
-    # TODO 1
-    return 0
+    return values[math.ceil(p / 100 * len(values)) - 1]
 
```

# 평균과 백분위수를 나란히 찍어 견준다
```edit /srv/lab/pct.py
     v = sorted(x["ms"] for x in rows if x["route"] == route)
-    # TODO 2: 한 줄에 "경로 avg=평균 p50=… p95=… p99=…" 를 찍는다(평균은 round 로 정수)
+    print(f"{route} avg={round(sum(v) / len(v))} p50={pct(v, 50)} p95={pct(v, 95)} p99={pct(v, 99)}")
```

python3 /srv/lab/pct.py

# 평균은 대부분의 빠른 요청에 묻혀 느린 꼬리를 숨긴다. 목표(SLO)와 알림은 p95·p99 로 잡는다''',
})
