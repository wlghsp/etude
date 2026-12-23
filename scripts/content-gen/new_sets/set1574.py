import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import SERVER, TOOL_DOCS, gsetup, task, pychk
# 세트 1574: AI 단원 162(함수 호출) 세 번째 세트. 퀴즈 3 + 실습 3: 함수에서 스키마 만들기, 큰 결과 줄이기, 마지막은 도구 없이 답받기.
# 겹침: 1553 실습 3 은 한도에서 그냥 멈춘다. 여기서는 마지막 한 번을 tool_choice none 으로 불러 그때까지의 답을 받는다.

b = SetBuilder(1574, '함수 호출 3: 함수에서 도구 정의 만들기, 큰 결과 줄이기, 마무리 답 받기',
               '파이썬 함수의 이름·설명·인자에서 도구 정의를 자동으로 만들고, 수백 줄짜리 조회 결과를 모델이 읽을 만큼만 돌려주고, 호출 한도에 닿으면 도구를 끄고 그때까지 본 것으로 답을 받습니다. '
               '퀴즈로 tool_choice 와 도구가 너무 많을 때를 짚습니다.',
               'linux-ai', 'AI', 162, 32, '🛠️', TOOL_DOCS, 1574)
b.use_case = '사내 함수 여러 개를 챗봇에 붙일 때 도구 정의를 손으로 베끼지 않고, 큰 조회 결과나 긴 조사 때문에 답을 못 받는 일을 막을 수 있어요.'

b.fill('도구를 쓸지 정하기 (tool_choice)',
       '요청마다 도구 쓰기를 다르게 정합니다. 첫 요청은 도구를 꼭 하나 이상 부르게, 마지막 요청은 부르지 않고 글로만 답하게 합니다. 빈칸을 채우세요.',
       '기본값은 모델이 알아서 고르는 것입니다. 여기서는 그 양쪽 끝의 값이 필요합니다.',
       '# 첫 요청\nclient.chat.completions.create(model=M, messages=msgs, tools=TOOLS, tool_choice="{0}")\n# 마지막 요청\nclient.chat.completions.create(model=M, messages=msgs, tools=TOOLS, tool_choice="{1}")',
       ['required', 'none', 'auto', 'force', 'stop'], [0, 1],
       '`auto`(기본)는 모델이 고르고, `required` 는 도구를 하나 이상 꼭 부르게, `none` 은 부르지 못하게 합니다. 특정 도구 하나를 정하려면 `{"type": "function", "function": {"name": "..."}}` 을 줍니다. `force`, `stop` 이라는 값은 없습니다.')
b.choice('도구가 60개로 늘자 자꾸 틀리게 고른다',
         '사내 챗봇에 붙인 도구가 60개로 늘자, 엉뚱한 도구를 고르는 일이 많아지고 요청마다 입력 토큰도 크게 늘었습니다. 먼저 해 볼 일은?',
         '도구 정의도 매번 함께 보내는 입력입니다.',
         ['질문에 맞는 도구만 추려 보낸다', '도구 이름을 짧은 번호로 바꾼다', 'tool_choice 를 required 로 둔다', '도구 설명을 모두 지워 줄인다'], 0,
         '도구 정의는 요청마다 입력으로 들어가고, 비슷한 도구가 많을수록 고르기 어려워집니다. 질문의 종류나 검색으로 관련 도구 몇 개만 추려 보내면 둘 다 나아집니다. '
         '이름을 번호로 바꾸거나 설명을 지우면 모델이 고를 근거가 사라지고, required 는 "꼭 부르게" 할 뿐 맞게 고르게 하지는 못합니다.')
b.choice('"내일 회의 잡아 줘" 의 날짜',
         '`create_meeting(date)` 도구를 붙였더니 "내일 회의 잡아 줘" 에 모델이 엉뚱한 해의 날짜를 넣습니다. 알맞은 고침은?',
         '모델이 "내일" 을 계산하려면 무엇을 알아야 할까요?',
         ['오늘 날짜를 system 에 적어 준다', '날짜 인자를 도구에서 빼 버린다', '컨텍스트가 더 큰 모델로 바꾼다', '도구 이름에 date 를 덧붙여 준다'], 0,
         '모델은 지금이 언제인지 모릅니다. 앱이 요청할 때마다 오늘 날짜와 시간대를 system 메시지에 적어 주면 "내일" 을 날짜로 바꿀 수 있습니다. 날짜 인자를 빼면 언제 잡을지 알 수 없고, 컨텍스트 크기나 도구 이름은 오늘 날짜를 알려 주지 않습니다.')

SK1, SOL1 = task('toolgen.py', r'''
import inspect, json, sys
from openai import OpenAI

JSON_TYPE = {str: "string", int: "integer", float: "number", bool: "boolean"}


def schema_of(fn):
    """파이썬 함수 하나를 OpenAI tools 항목으로 바꾼다."""
    props, required = {}, []
    #[
    #? TODO: 인자마다 props[이름] = {"type": JSON 타입} 을 넣고, 기본값이 없는 인자의 이름은 required 에 더한다
    for name, p in inspect.signature(fn).parameters.items():
        props[name] = {"type": JSON_TYPE[p.annotation]}
        if p.default is inspect.Parameter.empty:
            required.append(name)
    #]
    return {"type": "function", "function": {
        "name": fn.__name__, "description": inspect.getdoc(fn),
        "parameters": {"type": "object", "properties": props, "required": required}}}


def find_room(floor: int, people: int, projector: bool = False):
    """층과 인원수로 빈 회의실을 찾는다"""
    return {"room": f"{floor}층 {'A' if people > 6 else 'B'}실", "projector": projector}


if __name__ == "__main__":
    client = OpenAI()
    tool = schema_of(find_room)
    print(json.dumps(tool, ensure_ascii=False, indent=2), file=sys.stderr)
    messages = [{"role": "user", "content": sys.argv[1]}]
    msg = client.chat.completions.create(model="etude-mini", messages=messages, tools=[tool]).choices[0].message
    args = json.loads(msg.tool_calls[0].function.arguments)
    print(find_room(int(args["floor"]), int(args["people"]))["room"])       # 실습 서버는 숫자도 글자로 준다
''', 'python3 /srv/lab/toolgen.py "3층에서 8명 회의할 곳 찾아 줘"',
                 '도구 정의를 함수 옆에 손으로 베껴 두면 함수만 고쳐지고 정의는 낡는다. 함수에서 바로 만들면 늘 같다(많은 에이전트 라이브러리가 이렇게 한다)')
S1 = gsetup(r'''
wconf([{'if': {'last': 'user', 'match': r'(\d+)층에서 (\d+)명', 'tools': ['find_room']}, 'call': [{'name': 'find_room', 'arguments': {'floor': '{1}', 'people': '{2}'}}]}])
''', files={'toolgen.py': SK1})
b.nt('파이썬 함수에서 도구 정의 만들기',
     SERVER + '\n\n도구 정의(JSON 스키마)를 함수마다 손으로 쓰면 함수가 바뀔 때 어긋납니다. `/srv/lab/toolgen.py` 의 `schema_of(함수)` 가 함수에서 바로 정의를 만들게 `TODO` 를 채우세요. 이름과 설명은 이미 채워집니다.\n\n'
     '- 인자마다 `props["floor"] = {"type": "integer"}` 처럼 넣습니다. 파이썬 타입과 JSON 타입의 짝은 `JSON_TYPE` 에 있습니다.\n- 기본값이 **없는** 인자만 `required` 에 더합니다(`projector` 는 기본값이 있어 빠집니다).\n\n'
     '`python3 /srv/lab/toolgen.py "3층에서 8명 회의할 곳 찾아 줘"` 로 돌리면 만든 정의와 답이 나옵니다. 채점은 다른 함수로도 해 봅니다.\n\n'
     '파이썬 도움말: `inspect.signature(fn).parameters.items()` 는 (인자 이름, 인자 정보 p) 를 차례로 줍니다. `p.annotation` 은 적어 둔 타입(`int` 등), `p.default` 는 기본값이고, 기본값이 없으면 `inspect.Parameter.empty` 입니다.',
     '함수의 인자를 한 번 돌면서 두 가지를 채우면 됩니다. 기본값이 False 인 것과 기본값이 없는 것은 다릅니다.',
     SOL1, S1,
     [chk('find_room 의 도구 정의가 맞고 답이 나온다', pychk('c1', r'''
sys.path.insert(0, L); import toolgen
p = toolgen.schema_of(toolgen.find_room)["function"]["parameters"]
assert p == {"type": "object", "properties": {"floor": {"type": "integer"}, "people": {"type": "integer"}, "projector": {"type": "boolean"}}, "required": ["floor", "people"]}
assert out("toolgen.py", "3층에서 8명 회의할 곳 찾아 줘") == "3층 A실"''')),
      chk('다른 함수로도 맞게 만든다', pychk('c2', r'''
sys.path.insert(0, L); import toolgen
def pay(order_id: str, amount: float, memo: str = "", urgent: bool = True, tries: int = 0):
    """결제"""
p = toolgen.schema_of(pay)["function"]
assert p["name"] == "pay" and p["parameters"]["required"] == ["order_id", "amount"]
assert {k: v["type"] for k, v in p["parameters"]["properties"].items()} == {"order_id": "string", "amount": "number", "memo": "string", "urgent": "boolean", "tries": "integer"}'''))])

SK2, SOL2 = task('orders.py', r'''
import json, sys
from openai import OpenAI

client = OpenAI()
ORDERS = [json.loads(line) for line in open("/srv/lab/orders.jsonl")]     # 주문 수백 건, 항목마다 열이 여러 개
TOOLS = [{"type": "function", "function": {"name": "search_orders", "description": "상태로 주문을 찾는다",
          "parameters": {"type": "object", "properties": {"status": {"type": "string"}}, "required": ["status"]}}}]


def search_orders(status):
    rows = [o for o in ORDERS if o["status"] == status]
    #[
    #? TODO: rows 를 통째로 돌려주지 말고 {"total": 전체 건수, "rows": 금액(amount)이 큰 5건} 을 돌려준다.
    #?       rows 의 항목에는 id 와 amount 만 남긴다.
    #= return rows
    top = sorted(rows, key=lambda o: o["amount"], reverse=True)[:5]
    return {"total": len(rows), "rows": [{"id": o["id"], "amount": o["amount"]} for o in top]}
    #]


messages = [{"role": "user", "content": sys.argv[1]}]
for step in range(3):
    msg = client.chat.completions.create(model="etude-mini", messages=messages, tools=TOOLS).choices[0].message
    if not msg.tool_calls:
        print(msg.content)
        break
    messages.append(msg)
    for call in msg.tool_calls:
        result = search_orders(**json.loads(call.function.arguments))
        messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result, ensure_ascii=False)})
''', 'python3 /srv/lab/orders.py "배송이 멈춘 주문 알려 줘"\njq -c \'[.prompt_tokens, .status]\' /var/log/etude-ai/requests.jsonl',
                 '도구 결과도 입력 토큰이다. 전체 건수와 앞의 몇 건, 필요한 열만 주면 모델이 "몇 건인지" 와 "무엇부터 볼지" 를 답할 수 있다')
S2 = gsetup(r'''
S = ['stuck', 'done', 'paid']
am = r.sample(range(1000, 99999), 300)
rows = [{'id': 'O-%04d' % (i + 1), 'status': r.choice(S), 'amount': am[i], 'customer': 'C-%d' % r.randint(1000, 9999), 'address': '서울시 어딘가 %d번지' % r.randint(1, 900), 'memo': r.choice(['문 앞에 놓아 주세요', '경비실에 맡겨 주세요', '전화 주세요'])} for i in range(300)]
w('orders.jsonl', jl(rows))
st = sorted((o for o in rows if o['status'] == 'stuck'), key=lambda o: -o['amount'])
wconf([{'if': {'last': 'user', 'match': '멈춘', 'tools': ['search_orders']}, 'call': [{'name': 'search_orders', 'arguments': {'status': 'stuck'}}]},
       {'if': {'last': 'user', 'match': '끝난', 'tools': ['search_orders']}, 'call': [{'name': 'search_orders', 'arguments': {'status': 'done'}}]},
       {'if': {'last': 'tool', 'match': '"total"'}, 'say': '모두 {tool.total}건이고 가장 큰 주문은 {tool.rows.0.id}({tool.rows.0.amount}원)입니다.'}])
E = {}
for q, s in (('배송이 멈춘 주문 알려 줘', 'stuck'), ('배송이 끝난 주문 알려 줘', 'done')):
    x = sorted((o for o in rows if o['status'] == s), key=lambda o: -o['amount'])
    E[q] = {'say': f"모두 {len(x)}건이고 가장 큰 주문은 {x[0]['id']}({x[0]['amount']}원)입니다.", 'res': {'total': len(x), 'rows': [{'id': o['id'], 'amount': o['amount']} for o in x[:5]]}}
ans('e', E)
''', files={'orders.py': SK2})
b.nt('수백 줄 결과를 읽을 만큼만 돌려주기',
     SERVER + '\n\n`python3 /srv/lab/orders.py "배송이 멈춘 주문 알려 줘"` 는 도구가 찾은 주문을 **전부, 모든 열까지** 모델에게 돌려줘서 `context_length_exceeded` 로 죽습니다. '
     '모델이 답하는 데 필요한 것은 "모두 몇 건인지" 와 "큰 주문 몇 건" 입니다.\n\n'
     '`TODO` 를 채워 `search_orders` 가 다음 꼴을 돌려주게 하세요.\n\n```\n{"total": 104, "rows": [{"id": "O-0012", "amount": 98000}, … 금액이 큰 순서로 5건]}\n```\n\n'
     '파이썬 도움말: `sorted(목록, key=lambda o: o["amount"], reverse=True)` 는 금액이 큰 순서로 정렬, `목록[:5]` 는 앞의 5개, `len(목록)` 은 개수.',
     'total 은 5건으로 자르기 전의 수입니다. 정렬한 뒤에 자르세요.',
     SOL2, S2,
     [chk('전체 건수와 가장 큰 주문을 답한다', pychk('c1', 'for q, e in J("e").items(): assert out("orders.py", q) == e["say"]')),
      chk('도구 결과에 큰 주문 5건의 id 와 금액만 담았다', pychk('c2', r'''
for q, e in J("e").items():
    clear(); out("orders.py", q)
    t = [m for m in chat()[-1]["messages"] if m["role"] == "tool"]
    assert len(t) == 1 and json.loads(t[0]["content"]) == e["res"]'''))])

SK3, SOL3 = task('investigate.py', r'''
import json, sys
from openai import OpenAI

MAX_STEPS = 4                      # 모델을 부르는 횟수의 한도
client = OpenAI()
PAGES = json.load(open("/srv/lab/pages.json"))     # 로그 쪽마다의 오류 수
TOOLS = [{"type": "function", "function": {"name": "read_page", "description": "로그 한 쪽을 읽는다",
          "parameters": {"type": "object", "properties": {"after": {"type": "integer"}}, "required": ["after"]}}}]


def read_page(after):
    page = int(after) + 1
    return {"page": page, "errors_so_far": sum(PAGES[:page]), "more": page < len(PAGES)}


messages = [{"role": "user", "content": sys.argv[1]}]
for step in range(1, MAX_STEPS + 1):
    #[
    #? TODO: 마지막 번째(step 이 MAX_STEPS)에는 tool_choice 를 "none" 으로, 그 전에는 "auto" 로 보낸다
    #= choice = "auto"
    choice = "none" if step == MAX_STEPS else "auto"
    #]
    msg = client.chat.completions.create(model="etude-mini", messages=messages, tools=TOOLS, tool_choice=choice).choices[0].message
    if not msg.tool_calls:
        print(msg.content)
        sys.exit(0)
    messages.append(msg)
    for call in msg.tool_calls:
        result = read_page(**json.loads(call.function.arguments))
        messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result, ensure_ascii=False)})
print("한도에 닿아 답을 받지 못함")
sys.exit(1)
''', 'python3 /srv/lab/investigate.py "로그에서 오류 수를 조사해 줘"',
                 '도구를 끄고 한 번 더 부르면 그때까지의 결과로 답이 나온다. 조사를 다 못 했다는 사실도 답에 담게 하는 것이 정직하다')
S3 = gsetup(r'''
n = r.randint(8, 12); P = [r.randint(1, 9) for _ in range(n)]
w('pages.json', json.dumps(P))
wconf([{'if': {'last': 'user', 'match': '조사', 'tools': ['read_page']}, 'call': [{'name': 'read_page', 'arguments': {'after': 0}}]},
       {'if': {'last': 'tool', 'match': '"more": true', 'tools': ['read_page']}, 'call': [{'name': 'read_page', 'arguments': {'after': '{tool.page}'}}]},
       {'if': {'last': 'tool', 'match': '"more": true'}, 'say': '아직 다 보지 못했습니다. {tool.page}쪽까지 오류는 {tool.errors_so_far}건입니다.'},
       {'if': {'last': 'tool'}, 'say': '끝까지 봤습니다. 오류는 모두 {tool.errors_so_far}건입니다.'}])
ans('mid', f'아직 다 보지 못했습니다. 3쪽까지 오류는 {sum(P[:3])}건입니다.')
''', files={'investigate.py': SK3})
b.nt('한도에 닿으면 도구를 끄고 답받기',
     SERVER + '\n\n`python3 /srv/lab/investigate.py "로그에서 오류 수를 조사해 줘"` 는 모델이 로그를 한 쪽씩 읽게 합니다. 쪽이 많아 네 번 부르고 나면 `한도에 닿아 답을 받지 못함` 으로 끝나, 그때까지 읽은 것이 버려집니다.\n\n'
     '`TODO` 를 고쳐 **마지막 번째 요청에서만** `tool_choice` 를 `"none"` 으로 보내세요. 그러면 모델이 도구를 더 부르지 못하고, 지금까지 읽은 쪽으로 답합니다. 한도(`MAX_STEPS`)는 그대로 둡니다.\n\n'
     '로그가 짧을 때는(`/srv/lab/pages.json` 의 숫자가 두 개뿐일 때) 전처럼 끝까지 읽고 답해야 합니다. 파이썬 도움말: `값1 if 조건 else 값2` 는 조건이 참이면 값1, 아니면 값2 입니다.',
     'step 은 1부터 MAX_STEPS 까지 셉니다. 처음부터 none 을 주면 아무것도 읽지 못합니다.',
     SOL3, S3,
     [chk('한도 안에서 그때까지 본 것으로 답한다', pychk('c1', 'clear(); p = run("investigate.py", "로그에서 오류 수를 조사해 줘")\nassert p.returncode == 0 and p.stdout.strip() == A("mid") and len(chat()) == 4')),
      chk('짧은 로그는 끝까지 읽고 답한다', pychk('c2', r'''
f = L + "/pages.json"; old = open(f).read(); open(f, "w").write("[4, 7]"); clear()
try: assert out("investigate.py", "로그에서 오류 수를 조사해 줘") == "끝까지 봤습니다. 오류는 모두 11건입니다." and len(chat()) == 3
finally: open(f, "w").write(old)'''))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    4: '''# inspect.signature 가 함수의 인자 목록을 준다. 기본값이 없는 인자만 꼭 필요한 것이다
```edit /srv/lab/toolgen.py
     props, required = {}, []
-    # TODO: 인자마다 props[이름] = {"type": JSON 타입} 을 넣고, 기본값이 없는 인자의 이름은 required 에 더한다
+    for name, p in inspect.signature(fn).parameters.items():
+        props[name] = {"type": JSON_TYPE[p.annotation]}
+        if p.default is inspect.Parameter.empty:
+            required.append(name)
     return {"type": "function", "function": {
```

python3 /srv/lab/toolgen.py "3층에서 8명 회의할 곳 찾아 줘"

# 도구 정의를 함수 옆에 손으로 베껴 두면 함수만 고쳐지고 정의는 낡는다. 함수에서 바로 만들면 늘 같다(많은 에이전트 라이브러리가 이렇게 한다)''',
    5: '''# 금액이 큰 순서로 5건만 고르고 두 칸만 남긴다. 전체 건수는 따로 알려 준다
```edit /srv/lab/orders.py
     rows = [o for o in ORDERS if o["status"] == status]
-    # TODO: rows 를 통째로 돌려주지 말고 {"total": 전체 건수, "rows": 금액(amount)이 큰 5건} 을 돌려준다.
-    #       rows 의 항목에는 id 와 amount 만 남긴다.
-    return rows
+    top = sorted(rows, key=lambda o: o["amount"], reverse=True)[:5]
+    return {"total": len(rows), "rows": [{"id": o["id"], "amount": o["amount"]} for o in top]}
 
```

python3 /srv/lab/orders.py "배송이 멈춘 주문 알려 줘"
jq -c '[.prompt_tokens, .status]' /var/log/etude-ai/requests.jsonl

# 도구 결과도 입력 토큰이다. 전체 건수와 앞의 몇 건, 필요한 열만 주면 모델이 "몇 건인지" 와 "무엇부터 볼지" 를 답할 수 있다''',
    6: '''# 마지막 번째에만 도구를 못 쓰게 하면, 모델이 모은 것으로 답할 수밖에 없다
```edit /srv/lab/investigate.py
 for step in range(1, MAX_STEPS + 1):
-    # TODO: 마지막 번째(step 이 MAX_STEPS)에는 tool_choice 를 "none" 으로, 그 전에는 "auto" 로 보낸다
-    choice = "auto"
+    choice = "none" if step == MAX_STEPS else "auto"
     msg = client.chat.completions.create(model="etude-mini", messages=messages, tools=TOOLS, tool_choice=choice).choices[0].message
```

python3 /srv/lab/investigate.py "로그에서 오류 수를 조사해 줘"

# 도구를 끄고 한 번 더 부르면 그때까지의 결과로 답이 나온다. 조사를 다 못 했다는 사실도 답에 담게 하는 것이 정직하다''',
})

if __name__ == '__main__':
    preview(b)
