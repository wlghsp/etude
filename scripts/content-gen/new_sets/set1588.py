import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import SERVER, gsetup, task, pychk
from set1568 import PERF_DOCS
# 세트 1588: AI 단원 169(성능 테스트와 평가) 세 번째 세트. 퀴즈 3 + 실습 3: 토큰 사이 시간(TPOT), 목표를 지키는 최대 동시 요청, 순서를 바꿔 두 번 채점하기.
# 겹침: 1568 은 첫 토큰 시간과 백분위수, 1569 실습 2 는 동시 요청의 처리량. 여기 실습 2 는 "목표를 지킨 요청" 만 센다. 채점 순서 치우침은 1568 퀴즈의 내용을 실습으로 옮긴 것.

b = SetBuilder(1588, '성능 테스트와 평가 3: 토큰 사이 시간, 감당할 수 있는 동시 요청, 공정한 비교 채점',
               '사용자가 느끼는 속도와 서버가 감당하는 양을 숫자로 잡습니다. 답이 이어지는 속도(TPOT)를 재고, 부하 시험 기록에서 목표를 지키는 최대 동시 요청 수를 찾고, LLM 에게 두 답을 비교시킬 때 순서를 바꿔 두 번 물어 치우침을 걸러 냅니다. '
               '퀴즈로 목표를 지킨 처리량, 부하를 거는 두 방법, 채점 모델의 버릇을 짚습니다.',
               'linux-ai', 'AI', 169, 102, '⏱️', PERF_DOCS, 1588)
b.use_case = '사내 LLM 서비스를 열기 전에 "몇 명까지 동시에 써도 괜찮나" 와 "바꾼 프롬프트가 정말 나아졌나" 에 숫자로 답할 수 있어요.'

b.choice('처리량은 늘었는데 불만도 늘었다',
         '동시 요청을 32에서 64로 늘리자 초당 처리한 요청은 20 에서 24 로 늘었습니다. 그런데 첫 토큰까지 2초라는 목표를 지킨 요청은 초당 19 에서 6 으로 줄었습니다. 서비스 용량으로 삼을 숫자는?',
         '사용자가 만족한 요청만 세어 보세요.',
         ['목표를 지킨 요청의 처리량', '전체 요청의 처리량', '서버가 받은 요청의 수', '가장 빨랐던 요청의 속도'], 0,
         '목표(SLO)를 지킨 요청만 센 처리량을 goodput 이라고 합니다. 64에서는 전체 처리량이 조금 늘었지만 대부분이 너무 늦어 쓸모가 없었습니다. 용량은 goodput 이 꺾이기 전인 32 쪽으로 잡고, 더 필요하면 서버를 늘립니다.')
b.choice('느려질수록 부하도 줄어드는 시험',
         '가상 사용자 10명이 "답을 받으면 다음 질문을 보내는" 방식으로 부하 시험을 했더니 문제가 없었습니다. 실제로는 아침 9시에 요청이 밀려들어 크게 느려졌습니다. 시험이 놓친 것은?',
         '서버가 느려지면 이 시험의 가상 사용자는 요청을 더 보낼까요, 덜 보낼까요?',
         ['답과 상관없이 계속 도착하는 요청', '질문마다 답의 길이가 다른 것', '시험용 컴퓨터의 화면 크기', '사용자마다 이름이 다른 것'], 0,
         '답을 받아야 다음을 보내는 방식(닫힌 부하)은 서버가 느려지면 요청도 함께 줄어 줄이 길게 쌓이지 않습니다. 실제 사용자는 서버 사정과 상관없이 도착하므로, 1초에 몇 건씩 정해진 속도로 보내는 방식(열린 부하)으로도 시험해야 밀리는 상황이 보입니다.')
b.choice('길게 쓴 답이 늘 이긴다',
         'LLM 에게 두 답 중 나은 것을 고르게 했더니, 내용은 같은데 길게 풀어 쓴 쪽이 거의 늘 이깁니다. 바로잡기에 알맞은 방법은?',
         '채점하는 쪽이 무엇을 보고 고르는지 기준을 좁혀 보세요.',
         ['항목별 기준으로 맞고 틀림을 묻는다', '모든 답을 더 길게 쓰게 한다', '이긴 횟수만 더 많이 센다', '채점 모델의 max_tokens 를 늘린다'], 0,
         '채점 모델은 긴 답, 자신 있는 말투를 좋아하는 버릇이 있습니다. "환불 기한이 맞게 적혔나" 처럼 항목마다 맞고 틀림을 묻고, 길이는 점수에 넣지 말라고 적고, 사람이 매긴 표본과 견줍니다. 횟수를 늘려도 치우침은 그대로입니다.')

SK1, SOL1 = task('tpot.py', r'''
import time
from openai import OpenAI

client = OpenAI()
for question in ("짧게 알려 줘", "자세히 알려 줘", "한 낱말로 알려 줘"):
    t0 = time.perf_counter()
    first = last = None                 # 내용이 있는 첫 조각과 마지막 조각이 온 시각
    tokens = 0                          # 답의 토큰 수
    stream = client.chat.completions.create(model="etude-mini", messages=[{"role": "user", "content": question}],
                                            stream=True, stream_options={"include_usage": True})
    for chunk in stream:
        if chunk.usage:                 # 맨 끝에 오는 사용량 조각
            tokens = chunk.usage.completion_tokens
        if chunk.choices and chunk.choices[0].delta.content:
            #[
            #? TODO 1: 지금 시각(time.perf_counter())을 last 에 적고, 첫 조각이면 first 에도 적는다
            #= pass
            last = time.perf_counter()
            if first is None:
                first = last
            #]
    #[
    #? TODO 2: ttft(첫 토큰까지)와 tpot(첫 토큰 뒤로 토큰 하나마다 걸린 시간)을 밀리초로 구한다. 토큰이 하나뿐이면 tpot 은 0 이다
    #= ttft, tpot = 0, 0
    ttft = (first - t0) * 1000
    tpot = (last - first) * 1000 / (tokens - 1) if tokens > 1 else 0
    #]
    print(f"{question}: tokens={tokens} ttft={ttft:.0f} tpot={tpot:.0f}")
''', 'python3 /srv/lab/tpot.py', '전체 시간 ≒ TTFT + TPOT × (토큰 수 - 1). 답이 길면 전체 시간은 늘지만 TPOT 은 그대로다. 사람이 읽는 속도보다 빠르면 더 줄여도 느낌은 비슷하다')
S1 = gsetup(r'''
t = r.randint(25, 35); wconf([{'if': {'last': 'user', 'match': '^짧게'}, 'say': '나눠서 배포'}, {'if': {'last': 'user', 'match': '^자세히'}, 'say': '먼저 바뀐 내용을 검토하고 시험을 모두 돌립니다. 다음으로 한 대에만 내보내고 오류율을 본 뒤 나머지로 넓힙니다.'}, {'if': {'last': 'user'}, 'say': '네'}],
      models={'etude-mini': {'context': 2048, 'ttft_ms': 500, 'tok_ms': t}}); ans('t', t)
''', files={'tpot.py': SK1})
b.nt('답이 이어지는 속도(TPOT) 재기',
     SERVER + '\n\n첫 토큰까지의 시간(TTFT)이 짧아도 그 뒤가 느리면 답이 뚝뚝 끊겨 보입니다. 첫 토큰 뒤로 토큰 하나마다 걸리는 평균 시간을 TPOT 이라고 합니다.\n\n```\nTPOT = (마지막 토큰 시각 - 첫 토큰 시각) / (토큰 수 - 1)\n```\n\n'
     '`/srv/lab/tpot.py` 는 짧은 답, 긴 답, 한 낱말 답을 스트리밍으로 받습니다. 두 `TODO` 를 채우세요.\n1. 내용이 있는 조각이 올 때마다 시각을 `last` 에, 첫 조각이면 `first` 에도 적습니다.\n'
     '2. `ttft` 와 `tpot` 을 밀리초로 구합니다. 토큰이 하나뿐이면 나눌 수 없으니 `tpot` 은 0 입니다.\n\n돌려 보고 짧은 답과 긴 답의 `tpot` 이 비슷한지 확인하세요.\n\n'
     '파이썬 도움말: `time.perf_counter()` 는 초 단위 시각이라 밀리초는 1000 을 곱합니다. `값 if 조건 else 0` 은 조건에 따라 고르기.',
     '첫 토큰까지의 시간을 나눗셈에 넣으면 TPOT 이 부풀려집니다. 토큰 수에서 1 을 빼는 까닭은 간격의 수가 하나 적기 때문입니다.',
     SOL1, S1,
     [chk('첫 토큰 시간과 토큰 사이 시간이 맞다', pychk('c1', r'''
g = {m[0]: [int(x) for x in m[1:]] for m in re.findall(r"(?m)^(\S+) .*: tokens=(\d+) ttft=(\d+) tpot=(\d+)$", out("tpot.py"))}; t = J("t")
assert all(t - 2 <= g[k][2] <= t + 14 and 490 <= g[k][1] <= 900 for k in ("짧게", "자세히"))''')),
      chk('토큰이 하나뿐인 답은 tpot 이 0 이다', pychk('c2', 'assert re.search(r"(?m)^한 낱말로 .*: tokens=1 ttft=[4-8]\\d\\d tpot=0$", out("tpot.py"))'))])

SK2, SOL2 = task('capacity.py', r'''
import json

rows = [json.loads(line) for line in open("/srv/lab/runs.jsonl")]      # {"concurrency": 8, "status": 200, "ttft_ms": 412, "tpot_ms": 31}
SLO = json.load(open("/srv/lab/slo.json"))                             # {"ttft_ms": 800, "tpot_ms": 50, "ratio": 0.95}


def good(row):
    """이 요청이 목표를 지켰는가."""
    #[
    #? TODO 1: status 가 200 이고, ttft_ms 와 tpot_ms 가 모두 SLO 의 값 이하면 참
    #= return True
    return row["status"] == 200 and row["ttft_ms"] <= SLO["ttft_ms"] and row["tpot_ms"] <= SLO["tpot_ms"]
    #]


capacity = 0
for c in sorted({x["concurrency"] for x in rows}):
    group = [x for x in rows if x["concurrency"] == c]
    ratio = sum(good(x) for x in group) / len(group)
    print(f"동시 {c}: 목표 지킴 {ratio:.1%}")
    #[
    #? TODO 2: ratio 가 SLO["ratio"] 이상이면 capacity 를 c 로 바꾼다. 아니면 거기서 멈춘다(더 큰 값은 보지 않는다)
    #= capacity = c
    if ratio < SLO["ratio"]:
        break
    capacity = c
    #]
print("감당할 수 있는 동시 요청:", capacity)
''', 'python3 /srv/lab/capacity.py', '실패한 요청은 대개 빨리 끝나서, 성공한 요청만 골라 지연을 재지 않으면 숫자가 좋아 보인다. 용량은 목표를 어긴 첫 단계 바로 아래로 잡고 여유를 둔다')
S2 = gsetup(r'''
C = [1, 2, 4, 8, 16, 32, 64]; k = r.randint(3, 5); R = []; why = r.sample(['ttft', 'tpot', 'status'], 3)
def row(c, bad=None):
    x = {'concurrency': c, 'status': 200, 'ttft_ms': r.randint(150, 800), 'tpot_ms': r.randint(20, 50)}
    if bad == 'ttft': x['ttft_ms'] = r.randint(801, 4000)
    if bad == 'tpot': x['tpot_ms'] = r.randint(51, 140)
    if bad == 'status': x.update(status=r.choice([429, 500]), ttft_ms=r.randint(5, 30), tpot_ms=0)
    return x
for i, c in enumerate(C):          # k 단계 전까지는 95 퍼센트 이상, k 단계에서 처음 어긴다. 그 뒤 한 단계는 우연히 지킨다
    m = r.randint(0, 5) if i < k else r.randint(8, 30) if i == k else 2 if i == k + 1 else r.randint(40, 70)
    if i == k - 1: m = 5
    R += [row(c, r.choice(why) if i != k else why[0] if j % 3 else why[1]) for j in range(m)] + [row(c) for _ in range(100 - m)]
r.shuffle(R); w('runs.jsonl', jl(R)); w('slo.json', json.dumps({'ttft_ms': 800, 'tpot_ms': 50, 'ratio': 0.95})); ans('c', str(C[k - 1]))
''', files={'capacity.py': SK2})
b.nt('목표를 지키면서 감당할 수 있는 동시 요청 찾기',
     '`/srv/lab/runs.jsonl` 은 동시 요청 수를 1, 2, 4 … 64 로 늘려 가며 잰 부하 시험 기록입니다(단계마다 100건). 목표는 `/srv/lab/slo.json` 에 있습니다: 요청의 95% 이상이 첫 토큰 800ms 이하, 토큰 사이 50ms 이하여야 합니다.\n\n'
     '`/srv/lab/capacity.py` 의 두 `TODO` 를 채우세요.\n1. `good(row)`: `status` 가 200 이고 두 시간이 모두 목표 이하면 참입니다. 실패한 요청은 시간이 짧아도 지킨 것이 아닙니다.\n'
     '2. 지킨 비율이 목표 이상이면 `capacity` 를 그 단계로 올리고, 아니면 **거기서 멈춥니다**. 더 큰 단계 하나가 우연히 좋게 나온 것은 믿지 않습니다.\n\n'
     '파이썬 도움말: `a and b and c` 는 모두 참일 때만 참, `break` 는 반복에서 빠져나오기.',
     '이하이므로 딱 800 과 딱 50 도 지킨 것입니다. 비율도 딱 95% 면 통과입니다.',
     SOL2, S2,
     [chk('감당할 수 있는 동시 요청 수가 맞다', pychk('c1', 'assert out("capacity.py").split("\\n")[-1] == "감당할 수 있는 동시 요청: " + A("c")')),
      chk('첫 단계부터 못 지키면 0 이고, 경계값은 지킨 것이다', pychk('c2', r'''
f = L + "/runs.jsonl"; o = open(f).read(); X = lambda c, s, a, z: json.dumps({"concurrency": c, "status": s, "ttft_ms": a, "tpot_ms": z}) + "\n"
try:
    open(f, "w").write(X(1, 500, 5, 0) + X(2, 200, 100, 20)); a = out("capacity.py").split("\n")[-1]
    open(f, "w").write(X(1, 200, 800, 50) + X(2, 200, 800, 50) * 19 + X(2, 200, 801, 50) + X(4, 200, 800, 51)); z = out("capacity.py").split("\n")[-1]
finally: open(f, "w").write(o)
assert a.endswith(": 0") and z.endswith(": 2")'''))])

SK3, SOL3 = task('judge.py', r'''
import json
from openai import OpenAI

client = OpenAI()
pairs = [json.loads(line) for line in open("/srv/lab/pairs.jsonl")]      # {"question": ..., "old": 옛 프롬프트의 답, "new": 새 프롬프트의 답}


def judge(question, first, second):
    """첫째로 보여 준 답이 나으면 1, 둘째가 나으면 2."""
    r = client.chat.completions.create(model="etude-mini", temperature=0, response_format={"type": "json_object"}, messages=[
        {"role": "system", "content": "두 답 가운데 나은 쪽을 {\"winner\": 1 또는 2} JSON 으로 고른다."},
        {"role": "user", "content": f"질문: {question}\n답 1: {first}\n답 2: {second}"}])
    return json.loads(r.choices[0].message.content)["winner"]


score = {"new": 0, "old": 0, "tie": 0}
for p in pairs:
    #[
    #? TODO: 새 답을 첫째로 한 번, 옛 답을 첫째로 한 번 물어 두 번 모두 같은 답이 이겼을 때만 그쪽("new" 나 "old")을,
    #?       갈리면 "tie" 를 result 에 둔다
    #= result = "new" if judge(p["question"], p["new"], p["old"]) == 1 else "old"
    a = "new" if judge(p["question"], p["new"], p["old"]) == 1 else "old"
    z = "old" if judge(p["question"], p["old"], p["new"]) == 1 else "new"
    result = a if a == z else "tie"
    #]
    score[result] += 1
print(f"새 {score['new']}승, 옛 {score['old']}승, 비김 {score['tie']}")
''', 'python3 /srv/lab/judge.py', '순서를 바꿨을 때 결과가 뒤집히면 채점 모델은 내용이 아니라 자리를 본 것이다. 비김이 너무 많으면 채점 기준을 더 뚜렷이 적거나 정답 비교로 바꾼다')
S3 = gsetup(r'''
import re
Q = ['환불 기한', '배송 기간', '포인트 유효 기간', '교환 절차', '영수증 발급', '회원 탈퇴', '쿠폰 사용', '주소 변경', '결제 수단', '문의 시간']; r.shuffle(Q)
n1, n2 = r.randint(1, 3), r.randint(2, 3); kind = ['new'] * n1 + ['old'] * n2 + ['first'] * (10 - n1 - n2); r.shuffle(kind); P, R = [], []
for q, k in zip(Q, kind):
    a, z = f'{q}은(는) {r.randint(1, 9)}번 메뉴에서 봅니다.', f'{q} 안내는 {r.randint(10, 99)}쪽에 있습니다.'; P.append({'question': q, 'old': a, 'new': z})
    for x, y, who in ((z, a, 'new'), (a, z, 'old')):
        R.append({'if': {'json': True, 'match': '^질문: ' + re.escape(q) + r'\n답 1: ' + re.escape(x) + r'\n답 2: ' + re.escape(y) + '$'}, 'say': json.dumps({'winner': 1 if k in (who, 'first') else 2})})
w('pairs.jsonl', jl(P)); wconf(R); ans('s', f'새 {n1}승, 옛 {n2}승, 비김 {10 - n1 - n2}')
''', files={'judge.py': SK3})
b.nt('순서를 바꿔 두 번 채점하기',
     SERVER + '\n\n`/srv/lab/judge.py` 는 옛 프롬프트의 답과 새 프롬프트의 답 10쌍을 LLM 에게 비교시킵니다. 돌려 보면 새 프롬프트가 크게 이깁니다. 그런데 이 채점 모델은 확신이 없으면 **먼저 보여 준 답**을 고르는 버릇이 있고, 지금 코드는 늘 새 답을 먼저 보여 줍니다.\n\n'
     '`TODO` 를 고쳐 쌍마다 두 번 물으세요.\n1. 새 답을 첫째, 옛 답을 둘째로 물어 이긴 쪽을 구합니다.\n2. 옛 답을 첫째, 새 답을 둘째로 물어 이긴 쪽을 구합니다.\n3. 두 번 모두 같은 쪽이 이기면 그쪽(`"new"` 나 `"old"`), 갈리면 `"tie"` 입니다.\n\n'
     '`judge(질문, 첫째 답, 둘째 답)` 은 1 이나 2 를 돌려줍니다. 순서를 바꾸면 1 이 뜻하는 쪽도 바뀝니다.\n\n파이썬 도움말: `"new" if 조건 else "old"`.',
     '번호를 그대로 견주지 말고, 두 번 모두 "new" 나 "old" 로 바꾼 뒤에 견주세요.',
     SOL3, S3,
     [chk('두 순서에서 모두 이긴 것만 승으로 센다', pychk('c1', 'assert out("judge.py") == A("s")')),
      chk('쌍마다 순서를 바꿔 두 번 물었다', pychk('c2', r'''
clear(); out("judge.py"); m = [x["messages"][-1]["content"] for x in chat()]
assert sorted(m) == sorted(f"질문: {p['question']}\n답 1: {a}\n답 2: {z}" for p in jl(L + "/pairs.jsonl") for a, z in ((p["new"], p["old"]), (p["old"], p["new"])))'''))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    4: '''# 조각이 올 때마다 마지막 시각을 고친다. 첫 토큰 뒤의 토큰은 tokens - 1 개다
```edit /srv/lab/tpot.py
         if chunk.choices and chunk.choices[0].delta.content:
-            # TODO 1: 지금 시각(time.perf_counter())을 last 에 적고, 첫 조각이면 first 에도 적는다
-            pass
-    # TODO 2: ttft(첫 토큰까지)와 tpot(첫 토큰 뒤로 토큰 하나마다 걸린 시간)을 밀리초로 구한다. 토큰이 하나뿐이면 tpot 은 0 이다
-    ttft, tpot = 0, 0
+            last = time.perf_counter()
+            if first is None:
+                first = last
+    ttft = (first - t0) * 1000
+    tpot = (last - first) * 1000 / (tokens - 1) if tokens > 1 else 0
     print(f"{question}: tokens={tokens} ttft={ttft:.0f} tpot={tpot:.0f}")
```

python3 /srv/lab/tpot.py

# 전체 시간 ≒ TTFT + TPOT × (토큰 수 - 1). 답이 길면 전체 시간은 늘지만 TPOT 은 그대로다. 사람이 읽는 속도보다 빠르면 더 줄여도 느낌은 비슷하다''',
    5: '''# 세 조건을 모두 지킨 요청만 센다
```edit /srv/lab/capacity.py
     ""\"이 요청이 목표를 지켰는가.""\"
-    # TODO 1: status 가 200 이고, ttft_ms 와 tpot_ms 가 모두 SLO 의 값 이하면 참
-    return True
+    return row["status"] == 200 and row["ttft_ms"] <= SLO["ttft_ms"] and row["tpot_ms"] <= SLO["tpot_ms"]
 
```

# 목표를 못 지킨 첫 값에서 멈춘다. 그 앞의 값이 답이다
```edit /srv/lab/capacity.py
     print(f"동시 {c}: 목표 지킴 {ratio:.1%}")
-    # TODO 2: ratio 가 SLO["ratio"] 이상이면 capacity 를 c 로 바꾼다. 아니면 거기서 멈춘다(더 큰 값은 보지 않는다)
+    if ratio < SLO["ratio"]:
+        break
     capacity = c
```

python3 /srv/lab/capacity.py

# 실패한 요청은 대개 빨리 끝나서, 성공한 요청만 골라 지연을 재지 않으면 숫자가 좋아 보인다. 용량은 목표를 어긴 첫 단계 바로 아래로 잡고 여유를 둔다''',
    6: '''# 두 번째에는 자리를 바꿔 묻는다. 1 이 나오면 옛 답이 이긴 것이다
```edit /srv/lab/judge.py
 for p in pairs:
-    # TODO: 새 답을 첫째로 한 번, 옛 답을 첫째로 한 번 물어 두 번 모두 같은 답이 이겼을 때만 그쪽("new" 나 "old")을,
-    #       갈리면 "tie" 를 result 에 둔다
-    result = "new" if judge(p["question"], p["new"], p["old"]) == 1 else "old"
+    a = "new" if judge(p["question"], p["new"], p["old"]) == 1 else "old"
+    z = "old" if judge(p["question"], p["old"], p["new"]) == 1 else "new"
+    result = a if a == z else "tie"
     score[result] += 1
```

python3 /srv/lab/judge.py

# 순서를 바꿨을 때 결과가 뒤집히면 채점 모델은 내용이 아니라 자리를 본 것이다. 비김이 너무 많으면 채점 기준을 더 뚜렷이 적거나 정답 비교로 바꾼다''',
})

if __name__ == '__main__':
    preview(b)
