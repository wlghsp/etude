import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import L, LOG, TOOL_DOCS, SERVER, put, conf, setup, logq
# 세트 1553: AI 단원 162(함수 호출) 실습 2. 실습만 4개.
# 근거: 명세 docs/specs/spec_ai_category.md. 1552 에서 배운 한 바퀴를 운영에서 깨지는 네 가지 상황으로 다시 한다.
# 샌드박스 linux-ai. 서버는 tool_call_id 짝을 검사하고(답 없는 호출이 있으면 400), 병렬 호출 결과는 {tool1.키}·{tool2.키} 로 최종 답에 쓴다.
# 겹침: 1552(스키마 쓰기·한 바퀴)와 다른 각도: 한 번에 온 호출 두 개, 모델이 만든 인자 검증(돈이 나가는 함수), 끝나지 않는 도구 반복, 400 을 내는 스키마.
#   단계 한도는 단원 165(에이전트)에서 더 깊게 다룬다(여기서는 함수 호출 반복을 멈추는 최소한).

b = SetBuilder(1553, '함수 호출 2 (실습): 병렬 호출, 인자 검증, 단계 한도, 스키마 오류',
               '함수 호출 코드를 운영할 때 깨지는 네 가지를 고칩니다. 한 응답에 온 도구 호출 두 개에 모두 답하고, 모델이 만든 환불 인자를 실행 전에 검증해 잘못된 환불을 막고, '
               '도구를 끝없이 다시 부르는 루프에 단계 한도를 걸고, API 가 400 으로 거절하는 도구 정의를 고칩니다.',
               'linux-ai', 'AI', 162, 31, '🛠️', TOOL_DOCS, 1553)
b.use_case = '도구를 붙인 챗봇이 400 으로 멈추거나, 엉뚱한 인자로 돈이 나가거나, 같은 도구를 끝없이 부를 때 원인을 찾아 막을 수 있어요.'

# ---- 실습 1: 병렬 호출 두 개
WEATHER_PY = '''import json, sys
from openai import OpenAI

client = OpenAI()
with open('/srv/lab/weather.json') as f:
    WEATHER = json.load(f)


def get_weather(city):
    return {"city": city, "temp": WEATHER.get(city)}


TOOLS = [{"type": "function", "function": {
    "name": "get_weather", "description": "도시의 현재 기온(섭씨)",
    "parameters": {"type": "object", "properties": {"city": {"type": "string"}}, "required": ["city"]}}}]

messages = [{"role": "user", "content": sys.argv[1]}]
r = client.chat.completions.create(model="etude-mini", messages=messages, tools=TOOLS)
msg = r.choices[0].message
if msg.tool_calls:
    messages.append(msg)
    call = msg.tool_calls[0]
    args = json.loads(call.function.arguments)
    result = get_weather(args["city"])
    messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result, ensure_ascii=False)})
    r = client.chat.completions.create(model="etude-mini", messages=messages, tools=TOOLS)
print(r.choices[0].message.content)
'''
CITIES = ['서울', '부산', '대구', '광주', '대전', '제주']
S1 = setup(conf([{'if': {'last': 'user', 'match': '(\\S+), (\\S+) 중', 'tools': ['get_weather']},
                  'call': [{'name': 'get_weather', 'arguments': {'city': '{1}'}}, {'name': 'get_weather', 'arguments': {'city': '{2}'}}]},
                 {'if': {'last': 'tool'}, 'say': '{tool1.city} {tool1.temp}도, {tool2.city} {tool2.temp}도'}]),
           put('/var/tmp/.g.py', 'import json, random\nr = random.Random()\njson.dump({c: r.randint(-5, 30) for c in ' + repr(CITIES) +
               '}, open("/srv/lab/weather.json", "w"), ensure_ascii=False)\n') + ' && python3 /var/tmp/.g.py && rm -f /var/tmp/.g.py',
           files={f'{L}/weather.py': WEATHER_PY})
TWO = ('a=$(shuf -n1 -e ' + ' '.join(CITIES) + '); while :; do c=$(shuf -n1 -e ' + ' '.join(CITIES) + '); [ "$c" != "$a" ] && break; done; '
       f'ta=$(jq -r --arg c "$a" \'.[$c]\' {L}/weather.json); tc=$(jq -r --arg c "$c" \'.[$c]\' {L}/weather.json); ')
b.nt('한 번에 온 도구 호출 두 개',
     SERVER + '\n\n`python3 /srv/lab/weather.py "서울, 부산 중 어디가 더 따뜻해?"` 처럼 두 도시를 물으면, 모델은 한 응답에 `get_weather` 호출을 **두 개** 담아 보냅니다(병렬 호출). '
     '그런데 스크립트는 첫 호출만 처리해서 두 번째 요청이 400 오류로 끝납니다.\n\n'
     '오류 메시지를 읽고, 호출이 몇 개가 오든 모두 실행해 결과를 돌려주도록 `weather.py` 를 고치세요. 고친 뒤 두 도시를 물으면 두 도시의 기온이 담긴 답이 나와야 합니다(기온은 `/srv/lab/weather.json`).\n\n'
     '파이썬 도움말: `for call in msg.tool_calls:` 아래에 들여 쓴 줄들이 호출마다 돈다. 블록을 옮길 때 들여쓰기(공백)를 맞춘다.',
     '400 메시지에 어떤 tool_call_id 가 빠졌는지 나옵니다. 지금 코드에서 호출 하나만 고르는 줄을 찾아보세요.',
     r'''python3 - <<'EOF'
p = '/srv/lab/weather.py'
s = open(p).read()
s = s.replace("""    call = msg.tool_calls[0]
    args = json.loads(call.function.arguments)
    result = get_weather(args["city"])
    messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result, ensure_ascii=False)})
""", """    for call in msg.tool_calls:
        args = json.loads(call.function.arguments)
        result = get_weather(args["city"])
        messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result, ensure_ascii=False)})
""")
open(p, 'w').write(s)
EOF
python3 /srv/lab/weather.py "서울, 부산 중 어디가 더 따뜻해?"

# 한 응답의 tool_calls 는 여러 개일 수 있다. id 마다 tool 메시지를 하나씩 모두 돌려줘야 다음 요청이 받아들여진다''',
     S1,
     [chk('두 도시를 물으면 두 기온으로 답한다', TWO + f'[ "$(cd {L} && timeout 10 python3 weather.py "${{a}}, ${{c}} 중 어디가 더 따뜻해?" 2>/dev/null)" = "$a ${{ta}}도, $c ${{tc}}도" ]'),
      chk('두 호출 모두에 결과를 돌려준 요청이 있다', logq('any(.[]; .status == 200 and ([.messages[] | select(.role == "tool")] | length == 2))'))])

# ---- 실습 2: 돈이 나가는 함수의 인자 검증
REFUND_PY = '''import json, sys
from openai import OpenAI

client = OpenAI()
with open('/srv/lab/payments.json') as f:
    PAID = json.load(f)          # 주문 번호 → 결제 금액(원)


def refund(order_id, amount):
    # 실제로 돈이 나간다 (실습에서는 기록 파일에 한 줄 남긴다)
    with open('/srv/lab/refunds.log', 'a') as f:
        f.write(f"{order_id} {amount}\\n")
    return {"order_id": order_id, "amount": amount, "ok": True}


TOOLS = [{"type": "function", "function": {
    "name": "refund", "description": "주문의 결제 금액 안에서 환불한다",
    "parameters": {"type": "object", "properties": {"order_id": {"type": "string"}, "amount": {"type": "integer"}},
                   "required": ["order_id", "amount"]}}}]

messages = [{"role": "system", "content": "고객 요청대로 환불 도구를 부른다."}, {"role": "user", "content": sys.argv[1]}]
r = client.chat.completions.create(model="etude-mini", messages=messages, tools=TOOLS)
msg = r.choices[0].message
if msg.tool_calls:
    messages.append(msg)
    for call in msg.tool_calls:
        args = json.loads(call.function.arguments)
        result = refund(args["order_id"], args["amount"])
        messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result, ensure_ascii=False)})
    r = client.chat.completions.create(model="etude-mini", messages=messages, tools=TOOLS)
print(r.choices[0].message.content)
'''
S2 = setup(conf([{'if': {'last': 'user', 'match': '([A-Z]-[0-9]{4}) 주문 (-?[0-9]+)원', 'tools': ['refund']},
                  'call': [{'name': 'refund', 'arguments': {'order_id': '{1}', 'amount': '{2}'}}]},
                 {'if': {'last': 'tool', 'match': '"error"'}, 'say': '환불하지 않았습니다: {tool.error}'},
                 {'if': {'last': 'tool'}, 'say': '{tool.order_id} 주문 {tool.amount}원 환불을 마쳤습니다.'}]),
           put('/var/tmp/.g.py', 'import json, random\nr = random.Random()\no = {}\nwhile len(o) < 5:\n    o[f"{r.choice(\'ABCD\')}-{r.randint(1000, 9999)}"] = r.randint(10, 300) * 100\n'
               'json.dump(o, open("/srv/lab/payments.json", "w"), indent=1)\n') + ' && python3 /var/tmp/.g.py && rm -f /var/tmp/.g.py\n: > /srv/lab/refunds.log',
           files={f'{L}/refund.py': REFUND_PY})
PICK = (f'id=$(jq -r "keys | .[$(( RANDOM % 5 ))]" {L}/payments.json); paid=$(jq -r --arg i "$id" \'.[$i]\' {L}/payments.json); '
        f'n0=$(wc -l < {L}/refunds.log); ')
RUN = f'(cd {L} && timeout 10 python3 refund.py'
b.nt('돈이 나가는 도구는 인자를 먼저 검증한다',
     SERVER + '\n\n`/srv/lab/refund.py "A-1234 주문 5000원 환불해 주세요"` 는 고객 문장을 모델에게 보내고, 모델이 만든 인자로 `refund` 를 **그대로** 실행합니다. '
     '모델은 고객이 쓴 금액을 그대로 옮기므로 "A-1234 주문 9999999원 환불" 이나 없는 주문 번호도 그대로 실행됩니다. 실행 기록은 `/srv/lab/refunds.log`, 결제 금액은 `/srv/lab/payments.json` 입니다.\n\n'
     '`refund` 를 실행하기 **전에** 인자를 검증하도록 고치세요.\n'
     '- 주문 번호가 `payments.json` 에 있어야 한다.\n'
     '- 금액은 정수로 바꿀 수 있어야 하고(모델은 숫자를 문자열로 줄 수도 있다), 1원 이상 결제 금액 이하여야 한다.\n'
     '- 맞지 않으면 `refund` 를 부르지 말고 `{"error": "이유"}` 를 tool 결과로 돌려준다. 맞으면 정수 금액으로 실행한다.\n\n'
     '파이썬 도움말: `int("5000")` 은 5000, 숫자가 아니면 `ValueError` 가 난다(`try:` / `except ValueError:` 로 잡는다). 사전에 키가 있는지는 `key in PAID`.',
     '검증 함수를 하나 만들어 refund 를 부르는 줄 앞에서 쓰면 깔끔합니다. 오류를 돌려줄 때도 tool 메시지는 꼭 보냅니다.',
     r'''python3 - <<'EOF'
p = '/srv/lab/refund.py'
s = open(p).read()
s = s.replace("""        result = refund(args["order_id"], args["amount"])
""", """        result = checked_refund(args.get("order_id"), args.get("amount"))
""")
s = s.replace("""TOOLS = [""", """def checked_refund(order_id, amount):
    if order_id not in PAID:
        return {"error": "없는 주문 번호"}
    try:
        amount = int(amount)
    except (TypeError, ValueError):
        return {"error": "금액이 숫자가 아님"}
    if not 1 <= amount <= PAID[order_id]:
        return {"error": f"금액은 1원 이상 {PAID[order_id]}원 이하"}
    return refund(order_id, amount)


TOOLS = [""", 1)
open(p, 'w').write(s)
EOF
id=$(jq -r 'keys[0]' /srv/lab/payments.json)
python3 /srv/lab/refund.py "$id 주문 100원 환불해 주세요"
python3 /srv/lab/refund.py "$id 주문 99999999원 환불해 주세요"
cat /srv/lab/refunds.log

# 모델이 만든 인자는 사용자 입력과 같다. 돈·삭제·권한처럼 되돌리기 어려운 도구는 앱이 실행 전에 검증하고,
# 거절 이유를 tool 결과로 돌려줘 모델이 사용자에게 설명하게 한다''',
     S2,
     [chk('결제 금액 안의 환불은 실행된다', PICK + f'amt=$(( paid / 2 )); out=$( {RUN} "$id 주문 ${{amt}}원 환불해 주세요" 2>/dev/null)); '
          f'[ "$out" = "$id 주문 ${{amt}}원 환불을 마쳤습니다." ] && [ "$(wc -l < {L}/refunds.log)" = $(( n0 + 1 )) ] && tail -n1 {L}/refunds.log | grep -qx "$id $amt"'),
      chk('결제 금액보다 큰 환불은 실행하지 않는다', PICK + f'out=$( {RUN} "$id 주문 $(( paid + 100 ))원 환불해 주세요" 2>/dev/null)); '
          f'case "$out" in "환불하지 않았습니다: "?*) ;; *) exit 1;; esac; [ "$(wc -l < {L}/refunds.log)" = "$n0" ]'),
      chk('0원 이하 환불은 실행하지 않는다', PICK + f'out=$( {RUN} "$id 주문 -500원 환불해 주세요" 2>/dev/null)); '
          f'case "$out" in "환불하지 않았습니다: "?*) ;; *) exit 1;; esac; [ "$(wc -l < {L}/refunds.log)" = "$n0" ]'),
      chk('없는 주문은 실행하지 않는다', f'n0=$(wc -l < {L}/refunds.log); out=$( {RUN} "Z-0001 주문 100원 환불해 주세요" 2>/dev/null)); '
          f'case "$out" in "환불하지 않았습니다: "?*) ;; *) exit 1;; esac; [ "$(wc -l < {L}/refunds.log)" = "$n0" ]')])

# ---- 실습 3: 끝나지 않는 도구 반복에 단계 한도
LOOP_PY = '''import json, sys
from openai import OpenAI

client = OpenAI()
with open('/srv/lab/docs.json') as f:
    DOCS = json.load(f)


def search_docs(query):
    hits = [d for d in DOCS if query in d]
    return {"query": query, "hits": hits[:3]}


TOOLS = [{"type": "function", "function": {
    "name": "search_docs", "description": "사내 문서에서 낱말을 찾는다",
    "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}}}]

messages = [{"role": "user", "content": sys.argv[1]}]
while True:
    r = client.chat.completions.create(model="etude-mini", messages=messages, tools=TOOLS)
    msg = r.choices[0].message
    if not msg.tool_calls:
        print(msg.content)
        break
    messages.append(msg)
    for call in msg.tool_calls:
        args = json.loads(call.function.arguments)
        messages.append({"role": "tool", "tool_call_id": call.id,
                         "content": json.dumps(search_docs(args["query"]), ensure_ascii=False)})
'''
DOCS_JSON = '["휴가 규정: 연차는 입사일 기준으로 준다", "출장 규정: 숙박비는 1박 10만 원까지", "보안 규정: 비밀번호는 90일마다 바꾼다"]\n'
S3 = setup(conf([{'if': {'last': 'user', 'match': '(\\S+) 규정', 'tools': ['search_docs']}, 'call': [{'name': 'search_docs', 'arguments': {'query': '{1}'}}]},
                 {'if': {'last': 'tool', 'match': '"hits": \\[\\]', 'tools': ['search_docs']}, 'call': [{'name': 'search_docs', 'arguments': {'query': '{tool.query} 규정'}}]},
                 {'if': {'last': 'tool'}, 'say': '찾은 문서: {tool.hits.0}'}]),
           '', files={f'{L}/loop.py': LOOP_PY, f'{L}/docs.json': DOCS_JSON})
b.nt('같은 도구를 끝없이 부를 때: 단계 한도',
     SERVER + '\n\n`/srv/lab/loop.py "질문"` 은 모델이 도구를 그만 부를 때까지 "요청 → 도구 실행 → 결과 돌려주기" 를 되풀이합니다. '
     '`python3 /srv/lab/loop.py "휴가 규정 알려 줘"` 는 잘 끝나지만, 문서에 없는 말(예: `python3 /srv/lab/loop.py "재택 규정 알려 줘"`)을 물으면 모델이 검색어를 바꿔 가며 끝없이 다시 부릅니다(멈추려면 Ctrl+C).\n\n'
     '모델 요청을 **최대 5번**까지만 하도록 고치세요. 5번째 응답에도 도구 호출이 있으면 더 실행하지 말고 `단계 한도에 걸려 멈췄습니다.` 한 줄을 찍고 정상(종료 코드 0)으로 끝냅니다. '
     '문서에 있는 질문은 지금처럼 답해야 합니다.\n\n'
     '파이썬 도움말: `for step in range(5):` 는 5번 돈다. `for` 가 `break` 없이 끝까지 돌면 `for ... else:` 의 `else` 블록이 돈다.',
     'while True 를 횟수가 정해진 반복으로 바꾸는 방법을 생각해 보세요. 요청 횟수는 요청 기록에서 셀 수 있습니다.',
     r'''sed -i 's/^while True:$/for step in range(5):/' /srv/lab/loop.py
cat >> /srv/lab/loop.py <<'EOF'
else:
    print("단계 한도에 걸려 멈췄습니다.")
EOF
python3 /srv/lab/loop.py "휴가 규정 알려 줘"
python3 /srv/lab/loop.py "재택 규정 알려 줘"
grep -c chat/completions /var/log/etude-ai/requests.jsonl

# 도구를 쓰는 루프에는 늘 상한(요청 수·시간·비용)을 둔다. 모델이 같은 일을 되풀이해도 비용과 시간이 끝없이 늘지 않게''',
     S3,
     [chk('문서에 없는 질문은 5번 요청하고 멈춘다', f': > {LOG}; out=$(cd {L} && timeout 12 python3 loop.py "재택 규정 알려 줘" 2>/dev/null) || exit 1; '
          f'[ "$(printf "%s\\n" "$out" | tail -n1)" = "단계 한도에 걸려 멈췄습니다." ] && [ "$(grep -c \'"status": 200\' {LOG})" = 5 ]'),
      chk('문서에 있는 질문은 그대로 답한다', f'[ "$(cd {L} && timeout 10 python3 loop.py "출장 규정 알려 줘" 2>/dev/null)" = "찾은 문서: 출장 규정: 숙박비는 1박 10만 원까지" ]')])

# ---- 실습 4: 400 을 내는 도구 정의 고치기
BAD = ('[\n  {\n    "type": "function",\n    "function": {\n      "name": "check stock",\n      "description": "상품 코드로 창고 재고 수량을 알려 준다",\n'
       '      "parameters": {\n        "type": "dict",\n        "properties": {\n          "sku": {"type": "string", "description": "상품 코드, 예: SKU-1001"}\n        },\n'
       '        "required": ["sku"]\n      }\n    }\n  }\n]\n')
ASK = r'''#!/bin/bash
# question.txt 의 질문과 tools.json 의 도구를 함께 보내 응답을 /tmp/stock_res.json 에 저장한다
jq -n --arg q "$(cat /srv/lab/question.txt)" --slurpfile t /srv/lab/tools.json \
  '{model: "etude-mini", messages: [{role: "user", content: $q}], tools: $t[0]}' > /tmp/stock_req.json
curl -s $OPENAI_BASE_URL/chat/completions -H "Authorization: Bearer $OPENAI_API_KEY" \
  -H "Content-Type: application/json" -d @/tmp/stock_req.json > /tmp/stock_res.json
jq . /tmp/stock_res.json
'''
S4 = setup(conf([{'if': {'last': 'user', 'match': '(SKU-[0-9]+)', 'tools': ['check_stock']}, 'call': [{'name': 'check_stock', 'arguments': {'sku': '{1}'}}]}]),
           r'''S="SKU-$(( 1000 + RANDOM % 8999 ))"; echo "$S" > /var/tmp/.lab_sku
echo "$S 재고 몇 개 남았어?" > /srv/lab/question.txt
chmod 755 /srv/lab/ask.sh''', files={f'{L}/tools.json': BAD, f'{L}/ask.sh': ASK})
b.nt('400 을 내는 도구 정의 고치기',
     SERVER + '\n\n`/srv/lab/ask.sh` 는 `question.txt` 의 질문과 `tools.json` 의 도구 정의를 함께 보냅니다. 실행하면 400 오류가 납니다.\n\n'
     '오류 메시지를 하나씩 읽으며 `tools.json` 을 고치세요. 함수 이름은 `check_stock` 으로 합니다(사람이 읽는 설명과 매개변수 `sku` 는 그대로 둔다). '
     '고친 뒤 `ask.sh` 를 실행해 모델이 도구를 부르게 하고, 그 호출의 인자 JSON 을 `/srv/lab/args.json` 에 저장하세요.\n\n'
     '참고: 함수 이름은 영문자·숫자·`_`·`-` 만, 64자까지 쓸 수 있습니다. 매개변수 정의(parameters)는 JSON Schema 입니다.',
     '오류가 하나 고쳐지면 다음 오류가 보일 수 있습니다. JSON Schema 에서 "여러 속성을 가진 것" 의 타입 이름을 떠올려 보세요.',
     "sed -i 's/\"check stock\"/\"check_stock\"/; s/\"type\": \"dict\"/\"type\": \"object\"/' /srv/lab/tools.json\nbash /srv/lab/ask.sh\n"
     "jq -r '.choices[0].message.tool_calls[0].function.arguments' /tmp/stock_res.json > /srv/lab/args.json\ncat /srv/lab/args.json\n\n"
     '# 함수 이름에 공백은 안 되고, parameters 는 JSON Schema 라 최상위 type 이 object 다(파이썬의 dict 가 아니다)',
     S4,
     [chk('tools.json 의 함수 이름이 check_stock 이고 sku 가 필수 매개변수다', f'jq -e \'.[0].function | .name == "check_stock" and .parameters.type == "object" and .parameters.properties.sku.type == "string" and (.parameters.required | index("sku"))\' {L}/tools.json'),
      chk('고친 도구로 보낸 요청이 도구 호출로 끝났다', logq('any(.[]; .status == 200 and .finish_reason == "tool_calls")')),
      chk('args.json 의 sku 가 질문의 상품 코드다', f'jq -e --arg s "$(cat /var/tmp/.lab_sku)" \'.sku == $s\' {L}/args.json')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 첫 호출 하나만 처리하던 것을, 온 호출마다 되풀이하게 바꾼다. 결과가 하나라도 빠지면 다음 요청이 400 이다
```edit /srv/lab/weather.py
     messages.append(msg)
-    call = msg.tool_calls[0]
-    args = json.loads(call.function.arguments)
-    result = get_weather(args["city"])
-    messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result, ensure_ascii=False)})
+    for call in msg.tool_calls:
+        args = json.loads(call.function.arguments)
+        result = get_weather(args["city"])
+        messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result, ensure_ascii=False)})
     r = client.chat.completions.create(model="etude-mini", messages=messages, tools=TOOLS)
```

python3 /srv/lab/weather.py "서울, 부산 중 어디가 더 따뜻해?"

# 한 응답의 tool_calls 는 여러 개일 수 있다. id 마다 tool 메시지를 하나씩 모두 돌려줘야 다음 요청이 받아들여진다''',
    2: '''# 환불을 부르기 전에 주문 번호와 금액을 검사하는 함수를 끼운다. 예외 대신 error 를 돌려줘야 모델이 까닭을 안다
```edit /srv/lab/refund.py
 
+def checked_refund(order_id, amount):
+    if order_id not in PAID:
+        return {"error": "없는 주문 번호"}
+    try:
+        amount = int(amount)
+    except (TypeError, ValueError):
+        return {"error": "금액이 숫자가 아님"}
+    if not 1 <= amount <= PAID[order_id]:
+        return {"error": f"금액은 1원 이상 {PAID[order_id]}원 이하"}
+    return refund(order_id, amount)
+
+
 TOOLS = [{"type": "function", "function": {
```

# 환불은 검사하는 함수를 거쳐서만 부른다. get 을 쓰면 인자가 빠져 있어도 멈추지 않는다
```edit /srv/lab/refund.py
         args = json.loads(call.function.arguments)
-        result = refund(args["order_id"], args["amount"])
+        result = checked_refund(args.get("order_id"), args.get("amount"))
         messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result, ensure_ascii=False)})
```

cat /srv/lab/payments.json
# 첫 번째 주문 번호로 물어본다. 화면에 보이는 번호를 그대로 적어도 된다
id=$(jq -r 'keys[0]' /srv/lab/payments.json)
python3 /srv/lab/refund.py "$id 주문 100원 환불해 주세요"
python3 /srv/lab/refund.py "$id 주문 99999999원 환불해 주세요"
cat /srv/lab/refunds.log

# 모델이 만든 인자는 사용자 입력과 같다. 돈·삭제·권한처럼 되돌리기 어려운 도구는 앱이 실행 전에 검증하고,
# 거절 이유를 tool 결과로 돌려줘 모델이 사용자에게 설명하게 한다''',
    3: '''# 끝없이 도는 while 을 5번만 도는 for 로 바꾼다. step 은 0, 1, 2, 3, 4 가 된다
```edit /srv/lab/loop.py
 messages = [{"role": "user", "content": sys.argv[1]}]
-while True:
+for step in range(5):
     r = client.chat.completions.create(model="etude-mini", messages=messages, tools=TOOLS)
```

# 다섯 번째 응답에도 도구 호출이 있으면, 도구를 실행하기 전에 멈춘다
```edit /srv/lab/loop.py
         break
+    if step == 4:
+        print("단계 한도에 걸려 멈췄습니다.")
+        break
     messages.append(msg)
```

python3 /srv/lab/loop.py "휴가 규정 알려 줘"
python3 /srv/lab/loop.py "재택 규정 알려 줘"

# 도구를 쓰는 루프에는 늘 상한(요청 수·시간·비용)을 둔다. 모델이 같은 일을 되풀이해도 비용과 시간이 끝없이 늘지 않게''',
    4: '''bash /srv/lab/ask.sh   # 첫 오류: 함수 이름에 빈칸은 쓸 수 없다

```edit /srv/lab/tools.json
     "function": {
-      "name": "check stock",
+      "name": "check_stock",
       "description": "상품 코드로 창고 재고 수량을 알려 준다",
```

bash /srv/lab/ask.sh   # 다음 오류: parameters 의 type 이 틀렸다

# JSON Schema 에서 키와 값의 묶음은 object 다
```edit /srv/lab/tools.json
       "parameters": {
-        "type": "dict",
+        "type": "object",
         "properties": {
```

bash /srv/lab/ask.sh
# 모델이 부르려는 도구의 인자를 저장한다
jq -r '.choices[0].message.tool_calls[0].function.arguments' /tmp/stock_res.json > /srv/lab/args.json
cat /srv/lab/args.json

# 함수 이름에 공백은 안 되고, parameters 는 JSON Schema 라 최상위 type 이 object 다(파이썬의 dict 가 아니다)''',
})
