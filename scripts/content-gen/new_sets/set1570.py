import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import DOCS, SERVER, gsetup, task, pychk
# 세트 1570: AI 단원 160(LLM API 기초) 세 번째 세트. 퀴즈 3 + 실습 3.
# 근거: 명세 docs/specs/spec_ai_category.md, 단원마다 4세트로 보강(2026-12-22 Jiho "계속 하자").
# 겹침: 1551 실습 3 은 SDK 의 자동 재시도를 켠다. 여기서는 재시도할 오류와 하지 않을 오류를 코드로 가른다. 1568 의 스트림은 시간 재기, 여기는 조각 이어 붙이기.

b = SetBuilder(1570, 'LLM API 기초 3: 스트림 조각, 재시도할 오류, 글 길이에 맞는 모델',
               '답을 조각으로 받는 스트리밍 응답을 손으로 이어 붙이고, 다시 보내면 되는 오류와 고쳐야 하는 오류를 코드로 가르고, '
               '보내기 전에 토큰을 세어 글이 들어가는 모델을 고릅니다. 퀴즈로 오류 종류와 스트림에서 사용량 받는 법을 먼저 짚습니다.',
               'linux-ai', 'AI', 160, 12, '🤖', DOCS, 1570)
b.use_case = 'LLM 호출이 가끔 실패하는 서비스에서 "다시 보낼 것과 바로 고칠 것" 을 가르고, 긴 글 때문에 나는 400 을 보내기 전에 막을 수 있어요.'

b.choice('그대로 다시 보내면 풀릴 수 있는 오류',
         'LLM API 호출이 실패했습니다. 요청을 고치지 않고 잠시 뒤 그대로 다시 보내면 풀릴 수 있는 오류는?',
         '원인이 요청 안에 있는지, 서버의 지금 상태에 있는지 나눠 보세요.',
         ['503 overloaded', '401 invalid_api_key', '404 model_not_found', '400 context_length_exceeded'], 0,
         '503 은 서버가 지금 바쁘다는 뜻이라 잠시 뒤 풀릴 수 있습니다(429 요청 한도도 같다). 401 은 키, 404 는 모델 이름, 400 은 요청 내용이 원인이라 같은 요청은 몇 번을 보내도 같은 답이 옵니다. '
         '이런 오류까지 재시도하면 고장을 늦게 알아채고 요청만 늘어납니다.')
b.choice('스트리밍으로 바꾸자 사용량이 비었다',
         '채팅 화면을 stream 으로 바꾼 뒤, 토큰 사용량을 적던 기록이 비었습니다. OpenAI 형식 API 에서 스트림으로도 usage 를 받으려면?',
         '스트림 요청에 덧붙이는 옵션 하나가 있습니다.',
         ['include_usage 옵션을 함께 보낸다', 'max_tokens 를 지워 끝까지 받는다', '첫 조각의 usage 값을 읽어 둔다', 'temperature 를 0 으로 내려 보낸다'], 0,
         '`stream_options: {"include_usage": true}` 를 주면 마지막에 choices 가 빈 조각이 하나 더 오고, 거기에 usage 가 들어 있습니다. 첫 조각에는 사용량이 없고(아직 답을 다 쓰지 않았으므로), '
         'max_tokens 와 temperature 는 사용량을 보내는 것과 상관없습니다.')
b.fill('스트림 받아 찍기',
       '파이썬 SDK 로 답을 조각으로 받아 오는 대로 찍는 코드입니다. 빈칸을 채우세요.',
       '조각에는 답 전체가 아니라 새로 늘어난 부분만 들어 있습니다.',
       'chunks = client.chat.completions.create(model="etude-mini", messages=messages, {0}=True)\nfor chunk in chunks:\n    if chunk.choices and chunk.choices[0].{1}.content:\n        print(chunk.choices[0].{1}.content, end="", flush=True)',
       ['stream', 'delta', 'message', 'chunked', 'text'], [0, 1],
       '`stream=True` 면 응답이 조각들의 반복으로 옵니다. 한 번에 받는 응답은 `choices[0].message`, 스트림 조각은 `choices[0].delta` 에 새 글이 들어 있습니다. '
       '사용량만 담은 마지막 조각은 choices 가 비어 있어 `if chunk.choices` 로 거릅니다.')

# ---- 실습 1: 스트림 조각 이어 붙이기
S1 = gsetup(r'''
code = 'M-%d' % r.randint(1000, 9999)
text = f'점검 번호는 {code} 입니다. {r.choice(["오늘", "내일", "모레"])} 밤 {r.randint(9, 11)}시에 시작해 {r.randint(20, 90)}분 걸립니다.'
wconf([{'if': {'last': 'user', 'match': '점검'}, 'say': text}])
ans('text', text)
ans('meta', {'finish_reason': 'stop', 'completion_tokens': count_tokens(text)})
''')
b.nt('조각으로 온 답을 이어 붙이기',
     SERVER + '\n\n모델 `etude-mini` 에 `점검 일정 알려 주세요` 를 **스트리밍**으로 보내세요. 요청 JSON 에 `stream: true` 와 `stream_options: {include_usage: true}` 를 넣습니다. '
     '`curl -sN` 의 `-N` 은 온 조각을 모으지 않고 바로 보여 주는 옵션입니다.\n\n'
     '응답은 `data: {JSON}` 줄이 이어지고 `data: [DONE]` 으로 끝납니다(SSE, 서버가 조각을 흘려보내는 형식).\n\n'
     '1. 조각의 `choices[0].delta.content` 를 순서대로 이어 붙인 답 글을 `/srv/lab/answer.txt` 에 저장하세요.\n'
     '2. `/srv/lab/meta.json` 에 `{"finish_reason": "...", "completion_tokens": 숫자}` 를 저장하세요. 끝난 이유는 마지막 글 조각 다음에, 토큰 수는 그 뒤의 usage 조각에 있습니다.\n\n'
     '도움말: `sed -n \'s/^data: {/{/p\' 파일` 은 JSON 조각만 남깁니다(`[DONE]` 줄은 빠짐). `jq -n --arg 이름 글 --argjson 이름 숫자 \'{…}\'` 는 셸 값을 넣어 JSON 을 만듭니다(`--argjson` 은 숫자 그대로). `jq -j` 는 줄바꿈 없이 이어 찍고, `jq \'.a // empty\'` 는 값이 없으면 아무것도 찍지 않습니다.',
     '먼저 받은 것을 파일에 저장해 눈으로 보세요. 끝난 이유는 null 이 아닌 값 하나, usage 도 한 조각에만 있습니다.',
     r'''cd /srv/lab
jq -n '{model: "etude-mini", stream: true, stream_options: {include_usage: true}, messages: [{role: "user", content: "점검 일정 알려 주세요"}]}' > /tmp/req.json
curl -sN $OPENAI_BASE_URL/chat/completions -H "Authorization: Bearer $OPENAI_API_KEY" -H "Content-Type: application/json" -d @/tmp/req.json > /tmp/stream.txt
head -5 /tmp/stream.txt
sed -n 's/^data: {/{/p' /tmp/stream.txt > /tmp/chunks.jsonl
jq -j '.choices[0].delta.content // empty' /tmp/chunks.jsonl > answer.txt
reason=$(jq -r '.choices[0].finish_reason // empty' /tmp/chunks.jsonl)
tokens=$(jq -r '.usage.completion_tokens // empty' /tmp/chunks.jsonl)
jq -n --arg r "$reason" --argjson t "$tokens" '{finish_reason: $r, completion_tokens: $t}' > meta.json
cat answer.txt meta.json

# 스트림은 같은 답을 조각으로 나눠 보낼 뿐이다. 다 이어 붙이면 한 번에 받은 답과 같다''',
     S1,
     [chk('이어 붙인 답이 빠짐없이 맞다', pychk('c1', 'assert open(L + "/answer.txt").read().strip() == A("text")')),
      chk('끝난 이유와 토큰 수가 맞다', pychk('c2', 'assert json.load(open(L + "/meta.json")) == J("meta")')),
      chk('스트리밍으로 요청했다', pychk('c3', 'assert any(x.get("stream") is True and x["status"] == 200 for x in chat())'))])

# ---- 실습 2: 재시도할 오류 가르기
SK2, SOL2 = task('ask.py', r'''
import sys, time
from openai import OpenAI, APIStatusError

client = OpenAI(max_retries=0)      # SDK 의 자동 재시도는 끄고 직접 만든다


def ask(question):
    delay = 0.3
    for attempt in range(5):
        try:
            r = client.chat.completions.create(model="etude-mini", messages=[{"role": "user", "content": question}])
            return r.choices[0].message.content
        except APIStatusError as e:
            #[
            #? TODO: e.status_code 가 429 이거나 500 이상이면 delay 초 쉬고, delay 를 두 배로 늘린 뒤 다시 한다(continue).
            #?       그 밖의 오류는 "요청 오류 <상태 코드>" 를 표준 오류로 찍고 종료 코드 2 로 바로 끝낸다.
            #= raise
            if e.status_code == 429 or e.status_code >= 500:
                time.sleep(delay)
                delay *= 2
                continue
            print(f"요청 오류 {e.status_code}", file=sys.stderr)
            sys.exit(2)
            #]
    sys.exit("재시도 한도에 닿음")


print(ask(sys.argv[1]))
''', '''python3 /srv/lab/ask.py "상태 알려 줘"
OPENAI_API_KEY=wrong python3 /srv/lab/ask.py "상태 알려 줘"; echo "exit $?"''',
                 '쉬는 시간을 두 배씩 늘리면(지수 백오프) 바쁜 서버에 요청이 몰리지 않는다. 고쳐야 풀리는 오류는 한 번에 멈춰 바로 알린다')
S2 = gsetup(r'''
n = r.choice([2, 3])
text = '정상입니다. 확인 번호 %d' % r.randint(10000, 99999)
wconf([{'if': {'last': 'user', 'match': '상태'}, 'say': text}], fail_first=n)
ans('n', n); ans('text', text)
''', files={'ask.py': SK2})
b.nt('다시 보낼 오류와 멈출 오류',
     SERVER + ' 이 문제의 서버는 막 켜져서 **처음 몇 번은 503(바쁨)** 으로 답합니다. 서버를 처음 상태로 되돌리려면 `llm-lab-start` 를 실행하세요(요청 기록도 비워집니다).\n\n'
     '`python3 /srv/lab/ask.py "상태 알려 줘"` 는 첫 503 에서 바로 죽습니다. `TODO` 를 채워 오류를 둘로 나누세요.\n\n'
     '- 429 이거나 500 이상: `delay` 초 쉬고 다시 보냅니다. 쉴 때마다 `delay` 를 두 배로 늘립니다.\n'
     '- 그 밖(400·401·404): 다시 보내지 않고 `요청 오류 401` 처럼 표준 오류로 찍고 종료 코드 2 로 끝냅니다.\n\n'
     '틀린 키로 해 보기: `OPENAI_API_KEY=wrong python3 /srv/lab/ask.py "상태 알려 줘"; echo $?`\n\n'
     '파이썬 도움말: `time.sleep(초)` 는 쉬기, `continue` 는 반복의 다음 바퀴로, `print(글, file=sys.stderr)` 는 표준 오류로 찍기, `sys.exit(2)` 는 종료 코드 2 로 끝내기.',
     '상태 코드로 if 를 하나 만들고, 다시 할 쪽에서만 쉬었다가 다음 바퀴로 넘어가세요.',
     SOL2, S2,
     [chk('503 뒤에 다시 보내 답을 받는다', pychk('c1', r'''
subprocess.run(["llm-lab-start"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
assert out("ask.py", "상태 알려 줘") == A("text")
st = [x["status"] for x in chat()]
assert st == [503] * J("n") + [200], st''')),
      chk('쉬는 시간이 점점 길어진다', pychk('c2', r'''
subprocess.run(["llm-lab-start"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
out("ask.py", "상태 알려 줘")
t = [x["t"] for x in chat()]
assert len(t) >= 3 and t[2] - t[1] > (t[1] - t[0]) * 1.3 and t[1] - t[0] >= 0.2''')),
      chk('틀린 키와 너무 긴 질문은 한 번만 보내고 종료 코드 2', pychk('c3', r'''
clear()
p = run("ask.py", "상태 알려 줘", env={"OPENAI_API_KEY": "wrong"})
assert p.returncode == 2 and "요청 오류 401" in p.stderr
assert [x["status"] for x in chat()] == [401]
clear(); p = run("ask.py", "상태 " * 3000); assert p.returncode == 2 and "요청 오류 400" in p.stderr and [x["status"] for x in chat()] == [400]'''))])

# ---- 실습 3: 토큰을 세어 모델 고르기
SK3, SOL3 = task('summarize.py', r'''
import json, sys, urllib.request
from openai import OpenAI

client = OpenAI()
MAX_OUT = 100                                                         # 답에 남겨 둘 자리
context = {m.id: m.context_window for m in client.models.list().data}   # 모델마다의 컨텍스트 한도


def count(text):
    req = urllib.request.Request("http://127.0.0.1:8080/tokenize", json.dumps({"text": text}).encode())
    return json.load(urllib.request.urlopen(req))["count"]


text = open(sys.argv[1]).read().strip()
need = count(text) + 6 + MAX_OUT                                      # 6: 메시지 하나와 답 시작에 붙는 토큰(이 서버의 규칙)
#[
#? TODO: need 가 etude-mini 의 한도 안이면 etude-mini, 아니고 etude-large 의 한도 안이면 etude-large 를 model 에 둔다.
#?       둘 다 넘으면 "너무 긴 글: <need> 토큰" 을 찍고 종료 코드 2 로 끝낸다(요청을 보내지 않는다).
#= model = "etude-mini"
if need <= context["etude-mini"]:
    model = "etude-mini"
elif need <= context["etude-large"]:
    model = "etude-large"
else:
    print(f"너무 긴 글: {need} 토큰")
    sys.exit(2)
#]
r = client.chat.completions.create(model=model, max_tokens=MAX_OUT, messages=[{"role": "user", "content": text}])
print(f"{r.model}: {r.choices[0].message.content}")
''', '''cd /srv/lab
for f in short long huge; do python3 summarize.py $f.txt; done''',
                 '작은 모델이 보통 싸다. 들어가는 글은 작은 모델로, 넘치는 글만 큰 모델로 보내면 400 도 비용도 줄어든다')
S3 = gsetup(r'''
mini, large = r.randrange(300, 420, 10), r.randrange(800, 1000, 10)
S = ['창고 점검을 마쳤다', '배송이 하루 늦어졌다', '결제 오류를 고쳤다', '새 직원이 들어왔다', '서버를 두 대 늘렸다']
def doc(n):
    t = ''
    while count_tokens(t) < n:
        t += r.choice(S) + '. '
    return t.strip()
w('short.txt', doc(80) + '\n'); w('long.txt', doc(mini + 50) + '\n'); w('huge.txt', doc(large + 50) + '\n')
wconf([{'if': {'last': 'user'}, 'say': '요약을 마쳤습니다.'}], models={'etude-mini': {'context': mini}, 'etude-large': {'context': large}})
ans('lim', [mini, large])
''', files={'summarize.py': SK3})
b.nt('보내기 전에 세어 보고 모델 고르기',
     SERVER + '\n\n`/srv/lab/summarize.py 파일` 은 글을 요약하는 스크립트입니다. 늘 `etude-mini` 로 보내서, 긴 글(`long.txt`)에서는 `context_length_exceeded` 로 멈춥니다. '
     '두 모델의 컨텍스트 한도는 스크립트가 `/v1/models` 에서 받아 `context` 에 두고, 이 글에 필요한 토큰 수(입력 + 답 자리)는 `need` 에 세어 둡니다.\n\n'
     '`TODO` 를 채워 모델을 고르세요.\n'
     '- `etude-mini` 한도 안이면(딱 맞아도 됨) `etude-mini`\n'
     '- 아니고 `etude-large` 한도 안이면 `etude-large`\n'
     '- 둘 다 넘으면 요청을 보내지 말고 `너무 긴 글: 1234 토큰` 처럼 찍고 종료 코드 2\n\n'
     '`short.txt`, `long.txt`, `huge.txt` 로 해 보세요. 파이썬 도움말: `if … elif … else`, `context["etude-mini"]` 는 그 모델의 한도.',
     '한도와 딱 같을 때도 들어갑니다. 부등호의 방향과 등호를 확인하세요.',
     SOL3, S3,
     [chk('짧은 글은 작은 모델, 긴 글은 큰 모델로 보낸다', pychk('c1', r'''
clear()
assert out("summarize.py", "short.txt") == "etude-mini: 요약을 마쳤습니다."
assert out("summarize.py", "long.txt") == "etude-large: 요약을 마쳤습니다."
assert [x["status"] for x in chat()] == [200, 200]''')),
      chk('한도에 딱 맞는 글과 한 토큰 넘는 글을 가른다', pychk('c2', r'''
mini, large = J("lim")
for n, m in ((mini - 106, "etude-mini"), (mini - 105, "etude-large"), (large - 106, "etude-large")):
    open("/tmp/.edge.txt", "w").write("가" * n)
    assert out("summarize.py", "/tmp/.edge.txt").startswith(m + ":"), n''')),
      chk('너무 긴 글은 보내지 않고 알린다', pychk('c3', r'''
from fake_llm import count_tokens
clear()
p = run("summarize.py", "huge.txt")
need = count_tokens(open(L + "/huge.txt").read()) + 106
assert p.returncode == 2 and p.stdout.strip() == f"너무 긴 글: {need} 토큰" and not chat()'''))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    5: '''# 429 와 500 이상은 잠시 뒤에 풀릴 수 있어 쉬었다가 다시 보낸다. 나머지 4xx 는 요청이 잘못된 것이라 다시 보내도 같다
```edit /srv/lab/ask.py
         except APIStatusError as e:
-            # TODO: e.status_code 가 429 이거나 500 이상이면 delay 초 쉬고, delay 를 두 배로 늘린 뒤 다시 한다(continue).
-            #       그 밖의 오류는 "요청 오류 <상태 코드>" 를 표준 오류로 찍고 종료 코드 2 로 바로 끝낸다.
-            raise
+            if e.status_code == 429 or e.status_code >= 500:
+                time.sleep(delay)
+                delay *= 2
+                continue
+            print(f"요청 오류 {e.status_code}", file=sys.stderr)
+            sys.exit(2)
     sys.exit("재시도 한도에 닿음")
```

python3 /srv/lab/ask.py "상태 알려 줘"
OPENAI_API_KEY=wrong python3 /srv/lab/ask.py "상태 알려 줘"; echo "exit $?"

# 쉬는 시간을 두 배씩 늘리면(지수 백오프) 바쁜 서버에 요청이 몰리지 않는다. 고쳐야 풀리는 오류는 한 번에 멈춰 바로 알린다''',
    6: '''# 작은 모델부터 견준다. 둘 다 넘으면 보내기 전에 끝낸다
```edit /srv/lab/summarize.py
 need = count(text) + 6 + MAX_OUT                                      # 6: 메시지 하나와 답 시작에 붙는 토큰(이 서버의 규칙)
-# TODO: need 가 etude-mini 의 한도 안이면 etude-mini, 아니고 etude-large 의 한도 안이면 etude-large 를 model 에 둔다.
-#       둘 다 넘으면 "너무 긴 글: <need> 토큰" 을 찍고 종료 코드 2 로 끝낸다(요청을 보내지 않는다).
-model = "etude-mini"
+if need <= context["etude-mini"]:
+    model = "etude-mini"
+elif need <= context["etude-large"]:
+    model = "etude-large"
+else:
+    print(f"너무 긴 글: {need} 토큰")
+    sys.exit(2)
 r = client.chat.completions.create(model=model, max_tokens=MAX_OUT, messages=[{"role": "user", "content": text}])
```

cd /srv/lab
for f in short long huge; do python3 summarize.py $f.txt; done

# 작은 모델이 보통 싸다. 들어가는 글은 작은 모델로, 넘치는 글만 큰 모델로 보내면 400 도 비용도 줄어든다''',
})

if __name__ == '__main__':
    preview(b)
