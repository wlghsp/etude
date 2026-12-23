import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import L, LOG, TOOL_DOCS, SERVER, put, conf, setup, logq
# 세트 1552: AI 단원 162(함수 호출) 첫 세트. 객관식 5 + 순서 1 + 실습 2.
# 근거: 2026-12-17 구성원 의견 "펑셔널 콜링" → 제안 "진행". 명세 docs/specs/spec_ai_category.md.
# 샌드박스 linux-ai. 서버 규칙은 요청에 그 이름의 도구가 있을 때만 도구를 부른다(도구 이름을 틀리면 일반 답이 온다).
#   서버는 진짜 API 처럼 tool 메시지의 tool_call_id 짝을 검사해 400 을 낸다.
# 실습 1 은 curl 로 도구 스키마를 직접 써 보내고, 실습 2 는 파이썬 SDK 로 "호출 → 실행 → 결과 돌려주기 → 최종 답" 한 바퀴를 채운다.
#   파이썬 문법(append, json.loads/dumps, for)은 문제 설명에서 한 줄씩 소개한다.
# 겹침: 1553(같은 단원 실습 2)은 병렬 호출, 인자 검증, 단계 한도, 스키마 오류를 다룬다.

b = SetBuilder(1552, '함수 호출 1: 도구 스키마, tool_calls, 결과 돌려주기',
               '모델에게 "이런 함수가 있다" 고 알려 주고(tools), 모델이 고른 함수 이름과 인자(tool_calls)를 받아 우리 코드가 실행한 뒤, '
               '결과를 tool 메시지로 돌려줘 최종 답을 받는 흐름을 익힙니다. 퀴즈로 누가 함수를 실행하는지, 인자의 모양, 짝을 맞추는 id 를 짚고, '
               'curl 로 도구 스키마를 직접 써 보내고 파이썬으로 한 바퀴를 완성합니다.',
               'linux-ai', 'AI', 162, 30, '🛠️', TOOL_DOCS, 1552)
b.use_case = '챗봇이 주문 조회·티켓 생성 같은 사내 API 를 직접 부르게 만들 때, 도구를 정의하고 호출 결과를 안전하게 되돌려주는 코드를 짤 수 있어요.'

b.choice('함수를 실행하는 쪽',
         '함수 호출(function calling)로 모델에게 `get_weather(city)` 도구를 알려 주었고, 응답에 `tool_calls` 로 `get_weather({"city": "부산"})` 이 왔습니다. 이 함수를 실제로 실행하는 쪽은?',
         '모델 서버는 우리 회사 내부 시스템에 접근할 수 없다는 점을 떠올려 보세요.',
         ['API 를 부른 우리 앱', 'LLM 을 돌리는 모델 서버', '도구 정의를 받은 API 게이트웨이', '사용자의 웹 브라우저'], 0,
         '모델은 "이 함수를 이 인자로 불러 달라" 는 요청만 돌려줍니다. 실행은 API 를 부른 우리 앱이 하고, 결과를 tool 메시지로 다시 보내야 모델이 최종 답을 만듭니다. '
         '그래서 무엇을 실행할지, 권한·검증은 모두 앱의 책임입니다(1553·단원 166 에서 다시 다룬다).')
b.choice('arguments 값의 모양',
         '응답의 `tool_calls[0].function.arguments` 값을 코드에서 쓰려고 합니다. 이 값은 무엇인가요?',
         'curl 로 받은 응답에서 이 값에 따옴표와 역슬래시가 어떻게 붙어 있는지 보세요.',
         ['JSON 문자열이라 json.loads 로 푼다', '이미 객체라 바로 키로 꺼낸다', '키=값을 쉼표로 이은 문자열이다', 'base64 로 감싼 JSON 바이트다'], 0,
         '`arguments` 는 `"{\\"city\\": \\"부산\\"}"` 처럼 JSON 을 담은 **문자열**입니다. 파이썬은 `json.loads`, jq 는 `fromjson` 으로 풀어야 키를 꺼낼 수 있습니다. '
         '모델이 만든 글이라 JSON 이 깨졌거나 필수 값이 빠질 수 있으므로 풀 때 오류 처리와 값 검증을 함께 합니다.')
b.choice('엉뚱한 도구를 자꾸 고를 때',
         '도구 `search_orders`(주문 찾기)와 `search_products`(상품 찾기)를 함께 주었더니, "지난주 산 운동화 어디 있어?" 에 상품 찾기를 자주 고릅니다. 먼저 손볼 곳은?',
         '모델이 도구를 고를 때 읽을 수 있는 것은 요청에 들어 있는 글뿐입니다.',
         ['두 도구의 description 글', 'temperature 로 준 값', 'tools 목록의 순서', 'max_tokens 로 준 값'], 0,
         '모델은 도구의 name·description·parameters 설명을 읽고 고릅니다. "사용자가 이미 산 주문을 주문 번호·기간으로 찾는다" 처럼 언제 쓰는지 구체적으로 쓰면 고르기가 나아집니다. '
         'temperature·max_tokens 는 고르는 기준을 바꾸지 않고, 목록 순서에 기대는 것은 불안정합니다. 그래도 헷갈리면 도구를 합치거나 시스템 메시지에 규칙을 적습니다.')
b.choice('결과를 돌려줄 때 짝 맞추기',
         '모델이 도구 호출을 했고, 우리 코드가 실행 결과를 role `tool` 메시지로 돌려주려 합니다. 이 메시지에 꼭 넣어야 어느 호출의 결과인지 짝이 맞는 값은?',
         '호출이 한 번에 여러 개 올 수도 있습니다.',
         ['그 호출의 tool_call_id', '응답 전체의 id', '함수 이름', '사용자 메시지 번호'], 0,
         '`tool_calls` 의 항목마다 `id` 가 있고, 결과 메시지는 `{"role": "tool", "tool_call_id": 그 id, "content": 결과}` 로 보냅니다. '
         '호출이 여러 개면 id 마다 하나씩 모두 돌려줘야 하고, 빠지면 API 가 400 으로 거절합니다(1553 에서 직접 겪는다). 응답 id(chatcmpl-…)나 함수 이름만으로는 같은 함수를 두 번 부른 경우를 구분할 수 없습니다.')
b.choice('도구가 오류를 냈을 때',
         '`get_order_status("Z-0000")` 를 실행했더니 "없는 주문" 오류가 났습니다. 일반적인 처리는?',
         '모델은 결과를 받아야 사용자에게 무엇이 잘못됐는지 말할 수 있습니다.',
         ['오류 내용을 tool 결과로 돌려준다', '예외로 프로그램을 바로 끝낸다', 'tool 메시지 없이 다음 질문을 보낸다', '성공할 때까지 같은 호출을 반복한다'], 0,
         '`{"error": "없는 주문"}` 처럼 오류를 결과로 돌려주면 모델이 사용자에게 번호를 다시 묻거나 다른 인자로 다시 부를 수 있습니다. '
         'tool 메시지를 빼면 짝이 안 맞아 400 이 나고, 같은 호출을 끝없이 반복하면 비용만 듭니다(단계 한도는 1553 에서).')
b.order('함수 호출 한 바퀴',
        '사용자 질문 하나에 도구를 한 번 써서 답하는 흐름을 순서대로 놓으세요.',
        '모델 → 앱 → 모델 순서로 공이 오갑니다.',
        ['앱이 인자를 풀어 함수를 실행한다',
         'tools 정의와 질문을 함께 보내 요청한다',
         '쌓인 messages 로 다시 요청해 최종 답을 받는다',
         '응답의 tool_calls 에서 함수 이름과 인자를 꺼낸다',
         '모델의 답(tool_calls)과 실행 결과(tool 메시지)를 messages 에 붙인다'],
        [1, 3, 0, 4, 2],
        '① tools 와 질문을 보냄 → ② 응답의 tool_calls 확인 → ③ 앱이 실행 → ④ assistant 메시지(tool_calls 포함)와 tool 결과를 붙임 → ⑤ 다시 요청해 최종 답. '
        '④ 에서 assistant 메시지를 빼면 tool 메시지가 무엇에 대한 답인지 몰라 API 가 거절합니다.')

# ---- 실습 1: 도구 스키마를 직접 쓰고 보내기 (curl)
S1 = setup(conf([{'if': {'last': 'user', 'match': '([A-Z]-[0-9]{4})', 'tools': ['get_order_status']},
                  'call': [{'name': 'get_order_status', 'arguments': {'order_id': '{1}'}}]}],
                fallback='도구 없이 답할게요: 주문 상태는 확인할 수 없습니다.'),
           r'''ID="$(shuf -n1 -e A B C D)-$(( 1000 + RANDOM % 8999 ))"
echo "주문 $ID 지금 어디쯤 왔나요?" > /srv/lab/question.txt
echo "$ID" > /var/tmp/.lab_id''')
EX = ('[\n  {\n    "type": "function",\n    "function": {\n      "name": "get_weather",\n      "description": "도시의 현재 기온을 알려 준다",\n'
      '      "parameters": {\n        "type": "object",\n        "properties": {\n          "city": {"type": "string", "description": "도시 이름"}\n        },\n'
      '        "required": ["city"]\n      }\n    }\n  }\n]')
b.nt('도구 스키마 써서 보내고 인자 꺼내기',
     SERVER + '\n\n주문 상태를 알려 주는 사내 함수 `get_order_status(order_id)` 를 모델에게 알려 주려 합니다.\n\n'
     '1. 도구 정의를 `/srv/lab/tools.json` 에 쓰세요. 이름은 `get_order_status`, 문자열 매개변수 `order_id`(필수) 하나, 함수와 매개변수에 설명을 붙입니다. 아래는 다른 도구(get_weather)의 예입니다.\n'
     f'```json\n{EX}\n```\n'
     '2. `/srv/lab/question.txt` 의 질문과 이 도구 목록을 함께 `etude-mini` 에 보내세요. 요청 JSON 에 `tools` 항목으로 목록을 넣습니다(`jq -n --arg q "..." --slurpfile t 파일 \'{..., tools: $t[0]}\'` — `--slurpfile` 은 파일의 JSON 을 목록에 담아 넘긴다).\n'
     '3. 응답에서 모델이 부르려는 함수의 **인자(arguments) 값**을 꺼내 `/srv/lab/args.json` 에 저장하세요. 저장한 파일은 `{"order_id": "..."}` 꼴의 JSON 이어야 합니다.',
     '도구를 부르는 응답은 finish_reason 이 다르고, message 안에 content 대신 다른 항목이 있습니다. arguments 가 따옴표로 감싸여 있다면 jq -r 이 그 따옴표를 벗겨 줍니다.',
     "cat > /srv/lab/tools.json <<'EOF'\n"
     '[{"type": "function", "function": {"name": "get_order_status", "description": "주문 번호로 지금 배송 상태를 알려 준다",\n'
     '  "parameters": {"type": "object", "properties": {"order_id": {"type": "string", "description": "주문 번호, 예: A-1234"}}, "required": ["order_id"]}}}]\nEOF\n'
     'jq -n --arg q "$(cat /srv/lab/question.txt)" --slurpfile t /srv/lab/tools.json \'{model: "etude-mini", messages: [{role: "user", content: $q}], tools: $t[0]}\' > /tmp/req.json\n'
     'curl -s $OPENAI_BASE_URL/chat/completions -H "Authorization: Bearer $OPENAI_API_KEY" -H "Content-Type: application/json" -d @/tmp/req.json > /tmp/res.json\n'
     "jq '.choices[0] | {finish_reason, tool_calls: .message.tool_calls}' /tmp/res.json\n"
     "jq -r '.choices[0].message.tool_calls[0].function.arguments' /tmp/res.json > /srv/lab/args.json\ncat /srv/lab/args.json\n\n"
     '# finish_reason 이 tool_calls 이고 content 는 null. arguments 는 JSON 을 담은 문자열이라 jq -r 로 벗기면 JSON 파일이 된다',
     S1,
     [chk('tools.json 이 함수 도구 하나이고 이름이 get_order_status 다', f'jq -e \'type == "array" and length == 1 and .[0].type == "function" and .[0].function.name == "get_order_status"\' {L}/tools.json'),
      chk('order_id 가 필수 문자열 매개변수다', f'jq -e \'.[0].function.parameters | .type == "object" and .properties.order_id.type == "string" and (.required | index("order_id"))\' {L}/tools.json'),
      chk('함수에 설명이 있다', f'jq -e \'(.[0].function.description // "") | length > 0\' {L}/tools.json'),
      chk('도구를 실어 보낸 요청을 모델이 도구 호출로 받았다', logq('any(.[]; .status == 200 and .finish_reason == "tool_calls" and (.tools | index("get_order_status")))')),
      chk('args.json 의 order_id 가 질문의 주문 번호다', f'jq -e --arg id "$(cat /var/tmp/.lab_id)" \'.order_id == $id\' {L}/args.json')])

# ---- 실습 2: 파이썬 SDK 로 한 바퀴
AGENT = '''import json, sys
from openai import OpenAI

client = OpenAI()

# 사내 주문 시스템 대신 쓰는 파일 (주문 번호 → 상태)
with open('/srv/lab/orders.json') as f:
    ORDERS = json.load(f)


def get_order_status(order_id):
    status = ORDERS.get(order_id)
    if status is None:
        return {"order_id": order_id, "error": "없는 주문"}
    return {"order_id": order_id, "status": status}


TOOLS = [{"type": "function", "function": {
    "name": "get_order_status",
    "description": "주문 번호로 지금 배송 상태를 알려 준다",
    "parameters": {"type": "object", "properties": {"order_id": {"type": "string"}}, "required": ["order_id"]}}}]

messages = [{"role": "user", "content": sys.argv[1]}]
r = client.chat.completions.create(model="etude-mini", messages=messages, tools=TOOLS)
msg = r.choices[0].message

if msg.tool_calls:
    # TODO 1: 모델의 답(msg)을 messages 끝에 붙인다
    # TODO 2: msg.tool_calls 의 호출마다 인자를 풀어 get_order_status 를 실행하고,
    #         결과를 {"role": "tool", "tool_call_id": ..., "content": 결과 JSON 문자열} 로 messages 에 붙인다
    # TODO 3: messages 로 다시 요청해 r 에 받는다
    pass

print(r.choices[0].message.content)
'''
GEN = r'''import json, random
r = random.Random()
st = ['결제 완료', '상품 준비 중', '배송 중', '배송 완료', '반품 접수']
o = {}
while len(o) < 6:
    o[f"{r.choice('ABCD')}-{r.randint(1000, 9999)}"] = r.choice(st)
json.dump(o, open('/srv/lab/orders.json', 'w'), ensure_ascii=False, indent=1)
'''
S2 = setup(conf([{'if': {'last': 'user', 'match': '([A-Z]-[0-9]{4})', 'tools': ['get_order_status']},
                  'call': [{'name': 'get_order_status', 'arguments': {'order_id': '{1}'}}]},
                 {'if': {'last': 'tool', 'match': '"error"'}, 'say': '주문 {tool.order_id} 를 찾을 수 없습니다. 번호를 다시 확인해 주세요.'},
                 {'if': {'last': 'tool'}, 'say': '주문 {tool.order_id} 의 상태: {tool.status}'}],
                fallback='(도구 결과 없이 답함) 주문 상태는 확인할 수 없습니다.'),
           put('/var/tmp/.g.py', GEN) + ' && python3 /var/tmp/.g.py && rm -f /var/tmp/.g.py', files={f'{L}/agent.py': AGENT})
SOL2 = r'''python3 - <<'EOF'
p = '/srv/lab/agent.py'
s = open(p).read()
s = s.replace("""    # TODO 3: messages 로 다시 요청해 r 에 받는다
    pass
""", """    # TODO 3: messages 로 다시 요청해 r 에 받는다
    messages.append(msg)
    for call in msg.tool_calls:
        args = json.loads(call.function.arguments)
        result = get_order_status(args["order_id"])
        messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result, ensure_ascii=False)})
    r = client.chat.completions.create(model="etude-mini", messages=messages, tools=TOOLS)
""")
open(p, 'w').write(s)
EOF
id=$(jq -r 'keys[0]' /srv/lab/orders.json)
python3 /srv/lab/agent.py "주문 $id 어디쯤 왔어?"
python3 /srv/lab/agent.py "주문 Z-0000 어디쯤 왔어?"

# 모델은 부를 함수와 인자만 정한다. 실행과 결과 전달은 앱이 하고, 결과(오류 포함)를 tool 메시지로 돌려줘야 최종 답이 나온다'''
CK_ID = 'id=$(jq -r "keys | .[$(( RANDOM % 6 ))]" ' + L + '/orders.json); st=$(jq -r --arg i "$id" \'.[$i]\' ' + L + '/orders.json); '
b.nt('파이썬으로 한 바퀴: 실행하고 결과 돌려주기',
     SERVER + '\n\n`/srv/lab/agent.py` 는 OpenAI 파이썬 SDK 로 주문 상태를 묻는 스크립트입니다. 모델이 `get_order_status` 를 부르라고 답하지만, 지금은 그 뒤를 처리하지 않아 최종 답이 비어 있습니다(`None`).\n\n'
     '`TODO` 세 곳을 채워 `python3 /srv/lab/agent.py "주문 A-1234 어디쯤 왔어?"` 처럼 실행하면 `/srv/lab/orders.json` 에 있는 그 주문의 실제 상태가 담긴 답이 나오게 하세요. '
     '없는 주문 번호를 물으면 함수가 돌려준 오류도 그대로 결과로 돌려주어 모델이 "찾을 수 없다" 고 답하게 합니다.\n\n'
     '파이썬 도움말:\n'
     '- `messages.append(x)` — 목록 끝에 붙인다. SDK 가 돌려준 `msg` 는 그대로 붙여도 된다.\n'
     '- `for call in msg.tool_calls:` 아래에 4칸 들여 쓴 줄들이 호출마다 돈다. `call.id`, `call.function.name`, `call.function.arguments` 로 값을 읽는다.\n'
     '- `json.loads(글)` 은 JSON 글을 사전으로, `json.dumps(사전, ensure_ascii=False)` 는 사전을 JSON 글로 바꾼다. 사전 값은 `args["order_id"]` 로 꺼낸다.\n'
     '- 들여쓰기(공백 4칸)가 블록을 정한다. `if msg.tool_calls:` 안은 4칸, `for` 안은 8칸.',
     '결과 메시지의 content 는 문자열이어야 합니다. 다시 요청할 때도 tools 를 함께 보냅니다.',
     SOL2,
     S2,
     [chk('있는 주문을 물으면 그 주문의 상태로 답한다', CK_ID + f'[ "$(cd {L} && timeout 10 python3 agent.py "주문 $id 어디쯤 왔어?" 2>/dev/null)" = "주문 $id 의 상태: $st" ]'),
      chk('없는 주문을 물으면 찾을 수 없다고 답한다', f'[ "$(cd {L} && timeout 10 python3 agent.py "주문 Z-0000 상태 알려 줘" 2>/dev/null)" = "주문 Z-0000 를 찾을 수 없습니다. 번호를 다시 확인해 주세요." ]'),
      chk('tool 결과를 그 호출의 id 로 돌려준 요청이 있다', logq('any(.[]; .status == 200 and any(.messages[]; .role == "tool"))'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    8: '''# 모델이 준 메시지, 도구 결과, 다시 요청하는 순서다. tool_call_id 가 있어야 어느 호출의 결과인지 안다
```edit /srv/lab/agent.py
     # TODO 3: messages 로 다시 요청해 r 에 받는다
-    pass
+    messages.append(msg)
+    for call in msg.tool_calls:
+        args = json.loads(call.function.arguments)
+        result = get_order_status(args["order_id"])
+        messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result, ensure_ascii=False)})
+    r = client.chat.completions.create(model="etude-mini", messages=messages, tools=TOOLS)
 
```

cat /srv/lab/orders.json
# 첫 번째 주문 번호로 물어본다. 화면에 보이는 번호를 그대로 적어도 된다
id=$(jq -r 'keys[0]' /srv/lab/orders.json)
python3 /srv/lab/agent.py "주문 $id 어디쯤 왔어?"
python3 /srv/lab/agent.py "주문 Z-0000 어디쯤 왔어?"

# 모델은 부를 함수와 인자만 정한다. 실행과 결과 전달은 앱이 하고, 결과(오류 포함)를 tool 메시지로 돌려줘야 최종 답이 나온다''',
})
