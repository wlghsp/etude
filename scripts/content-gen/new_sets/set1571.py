import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import DOCS, SERVER, gsetup, task, pychk
# 세트 1571: AI 단원 160(LLM API 기초) 네 번째 세트. 퀴즈 2 + 실습 3: 응답 캐시, 시간 제한과 대체 모델, 팀별 토큰 예산.
# 겹침: 1551 실습 1 은 지난 기록으로 비용을 합한다. 여기서는 호출하는 순간 기록하고 한도에서 막는다.

b = SetBuilder(1571, 'LLM API 기초 4: 응답 캐시, 느릴 때 다른 모델로, 팀별 예산',
               'LLM 을 붙인 서비스의 비용과 지연을 코드로 다스립니다. 같은 질문은 저장해 둔 답으로 돌려주고, 큰 모델이 늦으면 작은 모델로 넘기고, 팀마다 쓴 토큰을 적어 한도에서 막습니다. '
               '퀴즈로 프롬프트 캐시와 응답 캐시를 쓰면 안 되는 곳을 짚습니다.',
               'linux-ai', 'AI', 160, 13, '🤖', DOCS, 1571)
b.use_case = '같은 질문에 돈을 두 번 내지 않고, 모델이 느린 날에도 서비스가 멈추지 않고, 한 팀이 예산을 다 써 버리는 일을 막을 수 있어요.'

b.choice('프롬프트 캐시가 잘 맞게 쓰기',
         '여러 회사의 LLM API 는 요청의 "앞부분" 이 전과 똑같으면 그만큼 싸고 빠르게 처리합니다(프롬프트 캐시). 긴 규칙 문서와 사용자 질문을 함께 보낼 때 알맞은 배치는?',
         '앞에서부터 어디까지 똑같은지가 중요합니다.',
         ['긴 규칙을 앞에, 질문을 뒤에 둔다', '질문을 앞에, 긴 규칙을 뒤에 둔다', '규칙 맨 앞에 요청 시각을 적는다', '규칙 문단 순서를 요청마다 섞는다'], 0,
         '프롬프트 캐시는 보통 요청의 앞에서부터 똑같은 부분까지만 다시 씁니다. 바뀌지 않는 긴 규칙을 앞에 두면 그 부분이 매번 맞고, 바뀌는 질문은 뒤에 둡니다. '
         '질문이나 시각을 앞에 두면 첫 글자부터 달라져 뒤의 긴 규칙까지 새로 처리합니다. 문단 순서를 섞어도 마찬가지입니다.')
b.choice('응답 캐시를 쓰면 안 되는 질문',
         '질문 글을 열쇠로 답을 저장해 두고, 같은 질문이 오면 저장한 답을 돌려주는 응답 캐시를 붙였습니다. 그대로 쓰면 사고가 나는 질문은?',
         '글자는 같은데 답이 달라야 하는 질문을 찾으세요.',
         ['"내 남은 휴가 며칠이야?"', '"VPN 은 어디서 받아?"', '"출장비 정산 기한은?"', '"비밀번호 규칙 알려 줘"'], 0,
         '"내 남은 휴가" 는 묻는 사람마다 답이 다릅니다. 질문 글만 열쇠로 쓰면 앞사람의 정보가 뒷사람에게 나갑니다. 이런 질문은 사용자 id 를 열쇠에 넣거나 캐시하지 않습니다. '
         '나머지는 누구에게나 답이 같아 캐시해도 되지만, 규정이 바뀌면 지우도록 보관 기한을 둡니다.')

SK1, SOL1 = task('cached.py', r'''
import hashlib, json, os, sys
from openai import OpenAI

client = OpenAI()
CACHE = "/srv/lab/cache"
os.makedirs(CACHE, exist_ok=True)


def ask(model, question):
    messages = [{"role": "user", "content": question}]
    #[
    #? TODO: 모델과 messages 로 열쇠를 만들어 CACHE/<열쇠>.json 이 있으면 요청하지 않고 거기 적힌 답을 돌려주고,
    #?       없으면 요청한 뒤 {"answer": 답} 을 그 파일에 적고 돌려준다.
    #= return client.chat.completions.create(model=model, temperature=0, messages=messages).choices[0].message.content
    key = hashlib.sha256(json.dumps([model, messages], ensure_ascii=False).encode()).hexdigest()
    path = f"{CACHE}/{key}.json"
    if os.path.exists(path):
        return json.load(open(path))["answer"]
    answer = client.chat.completions.create(model=model, temperature=0, messages=messages).choices[0].message.content
    json.dump({"answer": answer}, open(path, "w"), ensure_ascii=False)
    return answer
    #]


print(ask(sys.argv[1], sys.argv[2]))
''', '''cd /srv/lab
python3 cached.py etude-mini "주문 A-1 처리 규칙"
python3 cached.py etude-mini "주문 A-1 처리 규칙"      # 요청이 늘지 않는다
wc -l /var/log/etude-ai/requests.jsonl''', '열쇠에는 답을 바꾸는 것을 모두 넣는다: 모델, 메시지, (쓴다면) temperature 와 도구. 하나라도 빠지면 남의 답이 나온다')
S1 = gsetup(r'''
k = r.randint(100, 999)
wconf([{'if': {'last': 'user', 'match': r'주문 (\S+)'}, 'say': '주문 {1} 은 창고 %d 에서 처리합니다.' % k}])
ans('k', k)
''', files={'cached.py': SK1})
b.nt('같은 질문은 저장한 답으로',
     SERVER + '\n\n`python3 /srv/lab/cached.py 모델 "질문"` 은 같은 질문에도 매번 요청을 보냅니다. `TODO` 를 채워 한 번 받은 답을 `/srv/lab/cache/` 에 저장하고, 다음부터는 요청 없이 돌려주게 하세요.\n\n'
     '- 열쇠(파일 이름)는 **모델과 messages 를 함께** JSON 글로 만든 뒤 sha256 으로 구합니다. 질문만 쓰면 다른 모델의 답이 섞입니다.\n'
     '- 요청 수는 `wc -l /var/log/etude-ai/requests.jsonl` 로 봅니다.\n\n'
     '파이썬 도움말: `hashlib.sha256(글.encode()).hexdigest()` 는 글의 지문(64글자), `json.dumps([a, b], ensure_ascii=False)` 는 JSON 글로 바꾸기, `os.path.exists(경로)`, `json.load(open(경로))`, `json.dump(값, open(경로, "w"))`.',
     '파일이 있는지 먼저 보고, 있으면 거기서 돌려주세요. 저장은 요청이 성공한 뒤에 합니다.',
     SOL1, S1,
     [chk('같은 질문을 두 번 해도 요청은 한 번이고 답이 같다', pychk('c1', r'''
import random
q = f"주문 Z-{random.randint(10**6, 10**7)} 규칙"; clear()
a = [out("cached.py", "etude-mini", q) for _ in range(2)]
assert a[0] == a[1] == f"주문 {q.split()[1]} 은 창고 {A('k')} 에서 처리합니다." and len(chat()) == 1''')),
      chk('모델이나 질문이 다르면 따로 요청한다', pychk('c2', r'''
import random
n = random.randint(10**6, 10**7); clear()
for m, q in (("etude-mini", f"주문 Y-{n} 규칙"), ("etude-large", f"주문 Y-{n} 규칙"), ("etude-mini", f"주문 X-{n} 규칙")):
    assert q.split()[1] in out("cached.py", m, q)
assert [x["model"] for x in chat()] == ["etude-mini", "etude-large", "etude-mini"]'''))])

SK2, SOL2 = task('ask.py', r'''
import sys
from openai import OpenAI, APITimeoutError

client = OpenAI(max_retries=0)


def call(model, question, timeout):
    return client.with_options(timeout=timeout).chat.completions.create(
        model=model, messages=[{"role": "user", "content": question}])


question = sys.argv[1]
#[
#? TODO: etude-large 를 1초 시간 제한으로 부르고, APITimeoutError 가 나면 etude-mini 를 5초 제한으로 부른다
#= r = call("etude-large", question, 60)
try:
    r = call("etude-large", question, 1)
except APITimeoutError:
    r = call("etude-mini", question, 5)
#]
print(f"{r.model}: {r.choices[0].message.content}")
''', 'time python3 /srv/lab/ask.py "환불 규정 알려 줘"', '시간 제한이 없으면 느린 모델 하나가 화면 전체를 멈춘다. 대신 답한 모델 이름을 남겨 두면 얼마나 자주 넘어갔는지 볼 수 있다')
S2 = gsetup(r'''
text = '환불은 %d일 안에 신청하면 됩니다.' % r.randint(5, 30)
wconf([{'if': {'last': 'user', 'match': '환불'}, 'say': text}],
      models={'etude-mini': {'context': 2048}, 'etude-large': {'context': 8192, 'ttft_ms': 6000}})
ans('text', text)
''', files={'ask.py': SK2})
SPEED = r'''
def speed(ms):
    c = json.load(open(L + "/llm.json")); c["models"]["etude-large"]["ttft_ms"] = ms
    json.dump(c, open(L + "/llm.json", "w"), ensure_ascii=False)
    subprocess.run(["llm-lab-start"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
'''
b.nt('큰 모델이 늦으면 작은 모델로',
     SERVER + ' 오늘은 `etude-large` 가 몹시 느려 답이 나오기까지 6초가 걸립니다.\n\n`time python3 /srv/lab/ask.py "환불 규정 알려 줘"` 로 걸리는 시간을 재 보세요. `TODO` 를 고쳐 다음처럼 하세요.\n\n'
     '- `etude-large` 를 **1초** 시간 제한으로 부릅니다.\n- 시간 안에 답이 없으면(`APITimeoutError`) `etude-mini` 를 5초 제한으로 부릅니다.\n- `etude-large` 가 제때 답하면 그 답을 씁니다(작은 모델은 부르지 않음).\n\n'
     '파이썬 도움말: `try:` 아래가 실패하면 `except 오류이름:` 아래가 돕니다. `call(모델, 질문, 초)` 는 이미 만들어져 있습니다.',
     '오류가 났을 때만 두 번째 호출을 하게 두 호출의 자리를 나누세요.',
     SOL2, S2,
     [chk('큰 모델이 느리면 4초 안에 작은 모델의 답이 온다', pychk('c1', SPEED + r'''
import time
speed(6000); t = time.time()
assert out("ask.py", "환불 규정 알려 줘") == "etude-mini: " + A("text") and time.time() - t < 4''')),
      chk('큰 모델이 빠르면 큰 모델만 부른다', pychk('c2', SPEED + r'''
speed(0)
try:
    assert out("ask.py", "환불 규정 알려 줘") == "etude-large: " + A("text") and [x["model"] for x in chat()] == ["etude-large"]
finally:
    speed(6000)'''))])

SK3, SOL3 = task('team_ask.py', r'''
import json, os, sys
from openai import OpenAI

client = OpenAI()
USAGE = "/srv/lab/usage.jsonl"                       # 오늘 쓴 기록. 한 줄에 {"team", "model", "total_tokens"}
limits = json.load(open("/srv/lab/limits.json"))     # 팀 -> 하루 토큰 한도
team, question = sys.argv[1], sys.argv[2]
rows = [json.loads(line) for line in open(USAGE)]
#[
#? TODO 1: 이 팀이 오늘 쓴 total_tokens 의 합을 구해, 한도 이상이면 요청하지 않고
#?         "예산 초과: <쓴 토큰>/<한도>" 를 찍고 종료 코드 3 으로 끝낸다
used = sum(x["total_tokens"] for x in rows if x["team"] == team)
if used >= limits[team]:
    print(f"예산 초과: {used}/{limits[team]}")
    sys.exit(3)
#]

r = client.chat.completions.create(model="etude-mini", messages=[{"role": "user", "content": question}])
#[
#? TODO 2: USAGE 끝에 {"team": 팀, "model": 모델, "total_tokens": r.usage.total_tokens} 한 줄을 더한다
with open(USAGE, "a") as f:
    f.write(json.dumps({"team": team, "model": r.model, "total_tokens": r.usage.total_tokens}) + "\n")
#]
print(r.choices[0].message.content)
''', '''cd /srv/lab
for t in search billing support; do python3 team_ask.py $t "안내문 만들어 줘"; echo "exit $?"; done
tail -2 usage.jsonl''', '보내기 전에 막는 한도와 보낸 뒤 적는 기록이 한 쌍이다. 서버가 여러 대면 기록을 파일 대신 DB·Redis 에 모은다')
S3 = gsetup(r'''
T = ['search', 'billing', 'support']; r.shuffle(T)
over, under, edge = T
rows = [{'team': t, 'model': r.choice(['etude-mini', 'etude-large']), 'total_tokens': r.randint(50, 900)} for t in T for _ in range(r.randint(4, 8))]
r.shuffle(rows)
used = {t: sum(x['total_tokens'] for x in rows if x['team'] == t) for t in T}
w('usage.jsonl', jl(rows))
lim = {over: used[over] - r.randint(10, 200), under: used[under] + 5000, edge: used[edge]}
w('limits.json', json.dumps({t: lim[t] for t in sorted(lim)}) + '\n')
wconf([{'if': {'last': 'user'}, 'say': '안내문을 만들었습니다. 문서 번호 %d' % r.randint(100, 999)}])
ans('t', {'over': over, 'under': under, 'edge': edge, 'used': used, 'lim': lim}); ans('usage', jl(rows))
''', files={'team_ask.py': SK3})
b.nt('팀별 하루 토큰 한도에서 막기',
     SERVER + '\n\n`python3 /srv/lab/team_ask.py 팀 "질문"` 은 팀 이름을 받지만 얼마나 썼는지 적지도, 한도를 지키지도 않습니다. 팀은 `search`, `billing`, `support` 이고 한도는 `limits.json`, 오늘 쓴 기록은 `usage.jsonl` 에 있습니다.\n\n'
     '1. 요청하기 전에 그 팀의 `total_tokens` 합이 한도 **이상**이면 `예산 초과: 5230/5000` 처럼 찍고 종료 코드 3 으로 끝냅니다. 요청은 보내지 않습니다.\n'
     '2. 요청한 뒤에는 `usage.jsonl` 끝에 `{"team", "model", "total_tokens"}` 한 줄을 더합니다. 값은 응답의 `r.usage.total_tokens` 입니다.\n\n'
     '파이썬 도움말: `sum(x["total_tokens"] for x in rows if x["team"] == team)` 은 조건에 맞는 값의 합, `open(경로, "a")` 는 끝에 덧붙이기, `json.dumps(사전) + "\\n"` 은 JSON 한 줄.',
     '한도와 딱 같을 때도 막아야 합니다. 기록은 응답을 받은 뒤에만 더하세요.',
     SOL3, S3,
     [chk('한도를 넘거나 딱 찬 팀은 요청 없이 막는다', pychk('c1', r'''
t = J("t"); open(L + "/usage.jsonl", "w").write(A("usage")); clear()
for k in ("over", "edge"):
    p = run("team_ask.py", t[k], "안내문")
    assert p.returncode == 3 and p.stdout.strip() == f"예산 초과: {t['used'][t[k]]}/{t['lim'][t[k]]}"
assert not chat()''')),
      chk('남은 팀은 답을 받고 쓴 토큰이 기록된다', pychk('c2', r'''
t = J("t"); open(L + "/usage.jsonl", "w").write(A("usage")); clear()
assert "문서 번호" in out("team_ask.py", t["under"], "안내문")
x = chat(); assert len(x) == 1
rows = jl(L + "/usage.jsonl"); assert open(L + "/usage.jsonl").read().startswith(A("usage"))
assert rows[-1] == {"team": t["under"], "model": "etude-mini", "total_tokens": x[0]["prompt_tokens"] + x[0]["completion_tokens"]}
assert len(rows) == len([l for l in A("usage").split("\n") if l]) + 1'''))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    3: '''# 모델과 메시지가 같으면 열쇠도 같다. 저장한 답이 있으면 요청하지 않고 돌려준다
```edit /srv/lab/cached.py
     messages = [{"role": "user", "content": question}]
-    # TODO: 모델과 messages 로 열쇠를 만들어 CACHE/<열쇠>.json 이 있으면 요청하지 않고 거기 적힌 답을 돌려주고,
-    #       없으면 요청한 뒤 {"answer": 답} 을 그 파일에 적고 돌려준다.
-    return client.chat.completions.create(model=model, temperature=0, messages=messages).choices[0].message.content
+    key = hashlib.sha256(json.dumps([model, messages], ensure_ascii=False).encode()).hexdigest()
+    path = f"{CACHE}/{key}.json"
+    if os.path.exists(path):
+        return json.load(open(path))["answer"]
+    answer = client.chat.completions.create(model=model, temperature=0, messages=messages).choices[0].message.content
+    json.dump({"answer": answer}, open(path, "w"), ensure_ascii=False)
+    return answer
 
```

cd /srv/lab
python3 cached.py etude-mini "주문 A-1 처리 규칙"
python3 cached.py etude-mini "주문 A-1 처리 규칙"      # 요청이 늘지 않는다
wc -l /var/log/etude-ai/requests.jsonl

# 열쇠에는 답을 바꾸는 것을 모두 넣는다: 모델, 메시지, (쓴다면) temperature 와 도구. 하나라도 빠지면 남의 답이 나온다''',
    4: '''# 1초 안에 답이 없으면 APITimeoutError 가 난다. 그때만 작은 모델을 부른다
```edit /srv/lab/ask.py
 question = sys.argv[1]
-# TODO: etude-large 를 1초 시간 제한으로 부르고, APITimeoutError 가 나면 etude-mini 를 5초 제한으로 부른다
-r = call("etude-large", question, 60)
+try:
+    r = call("etude-large", question, 1)
+except APITimeoutError:
+    r = call("etude-mini", question, 5)
 print(f"{r.model}: {r.choices[0].message.content}")
```

time python3 /srv/lab/ask.py "환불 규정 알려 줘"

# 시간 제한이 없으면 느린 모델 하나가 화면 전체를 멈춘다. 대신 답한 모델 이름을 남겨 두면 얼마나 자주 넘어갔는지 볼 수 있다''',
    5: '''# 오늘 쓴 양을 먼저 더해 한도와 견주고, 답을 받은 뒤에는 이번에 쓴 양을 한 줄 더한다
```edit /srv/lab/team_ask.py
 rows = [json.loads(line) for line in open(USAGE)]
-# TODO 1: 이 팀이 오늘 쓴 total_tokens 의 합을 구해, 한도 이상이면 요청하지 않고
-#         "예산 초과: <쓴 토큰>/<한도>" 를 찍고 종료 코드 3 으로 끝낸다
+used = sum(x["total_tokens"] for x in rows if x["team"] == team)
+if used >= limits[team]:
+    print(f"예산 초과: {used}/{limits[team]}")
+    sys.exit(3)
 
 r = client.chat.completions.create(model="etude-mini", messages=[{"role": "user", "content": question}])
-# TODO 2: USAGE 끝에 {"team": 팀, "model": 모델, "total_tokens": r.usage.total_tokens} 한 줄을 더한다
+with open(USAGE, "a") as f:
+    f.write(json.dumps({"team": team, "model": r.model, "total_tokens": r.usage.total_tokens}) + "\\n")
 print(r.choices[0].message.content)
```

cd /srv/lab
for t in search billing support; do python3 team_ask.py $t "안내문 만들어 줘"; echo "exit $?"; done
tail -2 usage.jsonl

# 보내기 전에 막는 한도와 보낸 뒤 적는 기록이 한 쌍이다. 서버가 여러 대면 기록을 파일 대신 DB·Redis 에 모은다''',
})

if __name__ == '__main__':
    preview(b)
