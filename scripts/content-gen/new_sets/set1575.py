import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import SERVER, TOOL_DOCS, gsetup, task, pychk
# 세트 1575: AI 단원 162 네 번째 세트. 퀴즈 2 + 실습 3: 도구 동시에 돌리기, 같은 요청 두 번 처리 막기, 스트림으로 온 도구 호출 조각 잇기.
# 겹침: 1553 실습 1 은 호출 두 개에 모두 답하기. 여기서는 느린 도구를 동시에 돌린다. 실습 서버는 도구 호출을 조각내지 않으므로 실습 3 은 받아 둔 조각 파일을 읽는다.

b = SetBuilder(1575, '함수 호출 4: 동시에 돌리기, 두 번 처리 막기, 조각으로 온 호출',
               '모델이 한 번에 고른 느린 도구들을 동시에 돌리고, 사용자가 단추를 두 번 눌러도 티켓이 하나만 생기게 하고, 스트리밍으로 조각나 온 도구 호출을 이어 붙입니다. '
               '퀴즈로 동시에 돌려도 되는 도구와 시간 초과 뒤의 재시도를 짚습니다.',
               'linux-ai', 'AI', 162, 33, '🛠️', TOOL_DOCS, 1575)
b.use_case = '도구를 붙인 챗봇의 답을 빠르게 하면서도, 재시도나 두 번 누르기 때문에 티켓·주문이 겹쳐 생기는 사고를 막을 수 있어요.'

b.choice('동시에 돌려도 되는 호출',
         '모델이 한 응답에 도구 호출 두 개를 담아 보냈습니다. 순서를 신경 쓰지 않고 동시에 실행해도 되는 짝은?',
         '하나가 끝난 결과에 다른 하나가 기대는지, 같은 것을 바꾸는지 보세요.',
         ['서울 날씨 조회와 부산 날씨 조회', '계좌에서 출금과 그 계좌 잔액 조회', '폴더 만들기와 그 안에 파일 쓰기', '서비스 중지와 그 서비스 설정 교체'], 0,
         '서로 기대지 않는 읽기 작업은 동시에 돌려도 결과가 같습니다. 나머지는 한쪽이 바꾼 것을 다른 쪽이 쓰기 때문에 순서에 따라 결과가 달라지거나 실패합니다. 확신이 없으면 받은 순서대로 하나씩 실행합니다.')
b.choice('시간 초과 뒤에 다시 부르기',
         '`create_order` 도구가 시간 초과로 끝났습니다. 주문이 만들어졌는지는 모릅니다. 다시 불러도 주문이 하나만 생기게 하는 방법은?',
         '서버가 "아까 그 요청" 임을 알아볼 수 있어야 합니다.',
         ['요청마다 정한 고유 키를 함께 보낸다', '시간 제한을 두 배로 늘려서 보낸다', '모델에게 한 번만 부르라고 적는다', '주문 금액을 조금 바꿔 다시 보낸다'], 0,
         '같은 일에는 같은 키(멱등 키)를 보내면, 서버가 이미 처리한 키인지 보고 두 번째에는 처음 결과를 돌려줍니다. 시간 제한을 늘려도 언젠가 또 끊길 수 있고, 프롬프트의 부탁은 앱의 재시도까지 막지 못하며, 금액을 바꾸면 아예 다른 주문이 됩니다.')

SK1, SOL1 = task('status.py', r'''
import json, sys, time
from concurrent.futures import ThreadPoolExecutor
from openai import OpenAI

client = OpenAI()
STATE = json.load(open("/srv/lab/state.json"))
SLOW = json.load(open("/srv/lab/slow.json"))         # 서버마다 답하는 데 걸리는 시간(초)
TOOLS = [{"type": "function", "function": {"name": "get_status", "description": "서버 상태를 묻는다(1~2초 걸림)",
          "parameters": {"type": "object", "properties": {"host": {"type": "string"}}, "required": ["host"]}}}]


def get_status(host):
    start = time.time()
    time.sleep(SLOW[host])                           # 느린 사내 API 를 흉내 낸다
    with open("/srv/lab/calls.jsonl", "a") as f:
        f.write(json.dumps({"host": host, "start": start, "end": time.time()}) + "\n")
    return {"host": host, "state": STATE[host]}


def run_call(call):
    result = get_status(**json.loads(call.function.arguments))
    return {"role": "tool", "tool_call_id": call.id, "content": json.dumps(result, ensure_ascii=False)}


messages = [{"role": "user", "content": sys.argv[1]}]
for step in range(3):
    msg = client.chat.completions.create(model="etude-mini", messages=messages, tools=TOOLS).choices[0].message
    if not msg.tool_calls:
        print(msg.content)
        break
    messages.append(msg)
    #[
    #? TODO: 호출들을 동시에 돌리고, 결과는 받은 호출의 순서대로 messages 에 더한다
    #= for call in msg.tool_calls:
    #=     messages.append(run_call(call))
    with ThreadPoolExecutor(max_workers=8) as pool:
        messages.extend(pool.map(run_call, msg.tool_calls))
    #]
''', 'rm -f /srv/lab/calls.jsonl\ntime python3 /srv/lab/status.py "서버들 상태 알려 줘"\ncat /srv/lab/calls.jsonl',
                 '기다리는 시간이 대부분인 도구는 동시에 돌리면 가장 느린 하나만큼만 걸린다. pool.map 은 끝난 순서가 아니라 준 순서로 결과를 돌려준다')
S1 = gsetup(r'''
H = r.sample(['web-1', 'web-2', 'db-1', 'db-2', 'cache-1', 'queue-1'], 4)
st = {h: r.choice(['정상', '느림', '꺼짐', '점검 중']) for h in H}
w('state.json', json.dumps(st, ensure_ascii=False) + '\n'); w('slow.json', json.dumps(dict(zip(H, [1.6, 1.4, 1.2, 1.0]))) + '\n')
wconf([{'if': {'last': 'user', 'match': '상태', 'tools': ['get_status']}, 'call': [{'name': 'get_status', 'arguments': {'host': h}} for h in H]},
       {'if': {'last': 'tool'}, 'say': ', '.join('{tool%d.host} {tool%d.state}' % (i, i) for i in range(1, 5))}])
ans('say', ', '.join(f'{h} {st[h]}' for h in H)); ans('hosts', H)
''', files={'status.py': SK1})
b.nt('느린 도구 네 개를 동시에',
     SERVER + '\n\n`time python3 /srv/lab/status.py "서버들 상태 알려 줘"` 를 돌리면 모델이 한 응답에 `get_status` 를 네 번 부릅니다. 한 번에 1~2초씩 차례로 돌아 5초 넘게 걸립니다. 실행한 시각은 `/srv/lab/calls.jsonl` 에 남습니다.\n\n'
     '`TODO` 를 고쳐 네 호출을 **동시에** 돌리세요. 먼저 부른 것이 늦게 끝날 수도 있지만, 결과는 모델이 부른 순서대로 `messages` 에 더해야 합니다. 호출 하나를 실행해 tool 메시지로 만드는 `run_call(call)` 은 이미 있습니다.\n\n'
     '파이썬 도움말: `with ThreadPoolExecutor(max_workers=8) as pool:` 은 일꾼 8개를 두는 도구이고, `pool.map(함수, 목록)` 은 목록의 항목마다 함수를 동시에 돌려 결과를 **목록 순서대로** 줍니다. `messages.extend(결과들)` 은 여러 개를 한꺼번에 더하기.',
     '차례로 도는 for 문 대신 일꾼들에게 목록째 맡기면 됩니다.',
     SOL1, S1,
     [chk('네 서버의 상태를 맞게 답한다', pychk('c1', 'assert out("status.py", "서버들 상태 알려 줘") == A("say")')),
      chk('네 호출이 겹쳐 돌았고 결과 순서는 그대로다', pychk('c2', r'''
f = L + "/calls.jsonl"; os.path.exists(f) and os.remove(f); clear()
out("status.py", "서버들 상태 알려 줘"); c = jl(f)
assert len(c) == 4 and max(x["start"] for x in c) < min(x["end"] for x in c)
assert [json.loads(m["content"])["host"] for m in chat()[-1]["messages"] if m["role"] == "tool"] == J("hosts")'''))])

SK2, SOL2 = task('ticket.py', r'''
import json, os, sys
from openai import OpenAI

client = OpenAI()
TICKETS = "/srv/lab/tickets.jsonl"       # 만들어진 티켓
DONE = "/srv/lab/done.json"              # 처리한 키 -> 그때의 결과
request_id, question = sys.argv[1], sys.argv[2]
TOOLS = [{"type": "function", "function": {"name": "create_ticket", "description": "티켓을 만든다",
          "parameters": {"type": "object", "properties": {"title": {"type": "string"}}, "required": ["title"]}}}]


def create_ticket(title):
    n = sum(1 for _ in open(TICKETS)) + 1 if os.path.exists(TICKETS) else 1
    with open(TICKETS, "a") as f:
        f.write(json.dumps({"id": n, "title": title}, ensure_ascii=False) + "\n")
    return {"id": n, "title": title}


def run_once(name, args_text):
    done = json.load(open(DONE)) if os.path.exists(DONE) else {}
    #[
    #? TODO: request_id, 도구 이름, 인자 글을 합친 키를 만들어, done 에 있으면 만들지 않고 그 결과를 돌려준다.
    #?       없으면 create_ticket 을 실행하고 결과를 done 에 넣어 DONE 파일에 쓴 뒤 돌려준다.
    #= return create_ticket(**json.loads(args_text))
    key = "|".join([request_id, name, args_text])
    if key in done:
        return done[key]
    done[key] = create_ticket(**json.loads(args_text))
    json.dump(done, open(DONE, "w"), ensure_ascii=False)
    return done[key]
    #]


messages = [{"role": "user", "content": question}]
for step in range(3):
    msg = client.chat.completions.create(model="etude-mini", messages=messages, tools=TOOLS).choices[0].message
    if not msg.tool_calls:
        print(msg.content)
        break
    messages.append(msg)
    for call in msg.tool_calls:
        result = run_once(call.function.name, call.function.arguments)
        messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result, ensure_ascii=False)})
''', '''cd /srv/lab
python3 ticket.py req-1 "프린터 고장 접수해 줘"
python3 ticket.py req-1 "프린터 고장 접수해 줘"     # 같은 요청이 다시 왔다
python3 ticket.py req-2 "프린터 고장 접수해 줘"     # 다른 사람이 낸 같은 내용
cat tickets.jsonl''', '무언가를 만드는 도구에는 "이미 한 일인가" 를 묻는 단계가 있어야 재시도가 안전하다. 실제로는 done 을 DB 의 고유 키로 두어 동시에 와도 하나만 통과시킨다. 진짜 모델은 다시 부를 때 인자 글을 조금 다르게 쓸 수 있으니, 값을 풀어 꼭 필요한 칸만 키에 넣는 편이 안전하다')
S2 = gsetup(r'''
wconf([{'if': {'last': 'user', 'match': r'^(.+) 접수해 줘', 'tools': ['create_ticket']}, 'call': [{'name': 'create_ticket', 'arguments': {'title': '{1}'}}]},
       {'if': {'last': 'tool'}, 'say': '티켓 {tool.id}번으로 접수했습니다: {tool.title}'}])
''', files={'ticket.py': SK2})
RST = 'import random\nfor f in ("tickets.jsonl", "done.json"):\n    os.path.exists(L + "/" + f) and os.remove(L + "/" + f)\nt = f"모니터 {random.randint(100, 999)} 고장"; q = t + " 접수해 줘"\n'
b.nt('두 번 눌러도 티켓은 하나',
     SERVER + '\n\n`python3 /srv/lab/ticket.py 요청번호 "프린터 고장 접수해 줘"` 는 티켓을 만들어 `/srv/lab/tickets.jsonl` 에 적습니다. 요청번호는 신청 화면을 열 때 하나 정해집니다. 그래서 단추를 두 번 누르거나 네트워크가 끊겨 앱이 다시 보내면 **같은 번호**로 옵니다. '
     '지금은 같은 번호로 두 번 돌려도 티켓이 두 개 생깁니다.\n\n'
     '`TODO` 를 채워 `요청번호 + 도구 이름 + 인자 글` 을 합친 키가 처음일 때만 만들고, 이미 처리한 키면 처음 결과를 돌려주세요. 처리한 결과는 `done.json` 에 남깁니다. 내용이 같아도 요청번호가 다르면 새 티켓입니다.\n\n'
     '파이썬 도움말: `"|".join([a, b, c])` 는 셋을 `|` 로 잇기, `key in done` 은 사전에 있는지, `done[key] = 결과` 는 넣기, `json.dump(done, open(DONE, "w"), ensure_ascii=False)` 는 파일에 쓰기. 처음부터 다시 해 보려면 `rm /srv/lab/tickets.jsonl /srv/lab/done.json`.',
     '있는지 확인, 실행, 기록의 순서입니다. 기록하지 않으면 다음번에 알아볼 수 없습니다.',
     SOL2, S2,
     [chk('같은 요청번호로 두 번 와도 티켓은 하나고 답이 같다', pychk('c1', RST + r'''
a = [out("ticket.py", "req-7", q) for _ in range(2)]
assert a == [f"티켓 1번으로 접수했습니다: {t}"] * 2 and [x["title"] for x in jl(L + "/tickets.jsonl")] == [t]''')),
      chk('요청번호나 내용이 다르면 새로 만든다', pychk('c2', RST + r'''
out("ticket.py", "req-7", q); out("ticket.py", "req-8", q); assert out("ticket.py", "req-7", "의자 접수해 줘") == "티켓 3번으로 접수했습니다: 의자"
out("ticket.py", "req-8", q); assert [x["title"] for x in jl(L + "/tickets.jsonl")] == [t, t, "의자"]'''))])

SK3, SOL3 = task('join_calls.py', r'''
import json, sys

calls = {}          # 호출 번호(index) -> {"id", "name", "arguments"(글)}
for line in open(sys.argv[1]):
    chunk = json.loads(line)
    if not chunk["choices"]:
        continue
    for part in chunk["choices"][0]["delta"].get("tool_calls") or []:
        fn = part.get("function") or {}
        #[
        #? TODO: part["index"] 번째 호출을 calls 에서 찾아(없으면 새로 만들고)
        #?       id 와 name 은 온 값을 넣고, arguments 는 온 글을 뒤에 이어 붙인다
        c = calls.setdefault(part["index"], {"id": "", "name": "", "arguments": ""})
        if part.get("id"):
            c["id"] = part["id"]
        if fn.get("name"):
            c["name"] = fn["name"]
        c["arguments"] += fn.get("arguments") or ""
        #]

result = [dict(calls[i], arguments=json.loads(calls[i]["arguments"])) for i in sorted(calls)]
print(json.dumps(result, ensure_ascii=False))
''', '''cd /srv/lab
head -4 stream.jsonl
python3 join_calls.py stream.jsonl | tee calls.json''',
                 '인자는 JSON 글의 토막으로 오므로 다 모은 뒤에 한 번만 json.loads 한다. SDK 의 스트림 도우미도 안에서 같은 일을 한다')
GEN3 = r'''
def make():
    F = [('search_orders', {'status': r.choice(['멈춤', '취소']), 'limit': r.randint(3, 50)}), ('get_weather', {'city': r.choice(['서울', '부산', '대구'])}), ('send_mail', {'to': 'team%d' % r.randint(1, 99), 'title': '점검 "%d" 안내' % r.randint(1, 99)})]
    cs = [{'id': 'call_%06d' % r.randint(0, 999999), 'name': n, 'arguments': a} for n, a in r.sample(F, r.choice([2, 3]))]
    q = []
    for i, c in enumerate(cs):
        t = json.dumps(c['arguments'], ensure_ascii=False); ps = []
        while t: k = r.randint(1, 6); ps.append(t[:k]); t = t[k:]
        q.append([{'index': i, 'id': c['id'], 'type': 'function', 'function': {'name': c['name'], 'arguments': ''}}] + [{'index': i, 'function': {'arguments': p}} for p in ps])
    out = [{'choices': [{'index': 0, 'delta': {'role': 'assistant', 'content': None}, 'finish_reason': None}]}]
    while any(q):
        k = r.choice([x for x in q if x]); out.append({'choices': [{'index': 0, 'delta': {'tool_calls': [k.pop(0)]}, 'finish_reason': None}]})
    out += [{'choices': [{'index': 0, 'delta': {}, 'finish_reason': 'tool_calls'}]}, {'choices': [], 'usage': {'total_tokens': 99}}]
    return cs, jl(out)
'''
S3 = gsetup(GEN3 + "c, t = make(); w('stream.jsonl', t); ans('a', c)\nc, t = make(); ans('s2', t); ans('b', c)\n", files={'join_calls.py': SK3})
b.nt('조각으로 온 도구 호출 이어 붙이기',
     '도구 호출도 스트리밍으로 받으면 조각나서 옵니다. `/srv/lab/stream.jsonl` 은 받아 둔 조각들입니다(한 줄에 조각 하나). 호출이 두세 개 섞여 있고, 조각마다 `index` 로 몇 번째 호출의 것인지 알 수 있습니다.\n\n'
     '- 호출의 첫 조각: `{"index": 0, "id": "call_…", "function": {"name": "get_weather", "arguments": ""}}`\n- 이어지는 조각: `{"index": 0, "function": {"arguments": "{\\"ci"}}` — id 와 name 은 다시 오지 않고, 인자는 JSON **글의 토막**입니다.\n\n'
     '`/srv/lab/join_calls.py` 의 `TODO` 를 채워 조각을 `calls` 에 모으세요. 그 뒤 `python3 /srv/lab/join_calls.py /srv/lab/stream.jsonl > /srv/lab/calls.json` 으로 저장합니다. 결과는 `[{"id", "name", "arguments": {…}}, …]` 입니다.\n\n'
     '파이썬 도움말: `calls.setdefault(번호, 처음값)` 은 있으면 그것을, 없으면 처음값을 넣고 돌려줍니다. `part.get("id")` 는 없으면 None, `글 += 토막` 은 뒤에 붙이기.',
     'id·name 은 넣기, arguments 는 덧붙이기입니다. 뒤 조각에 없는 id 때문에 앞에서 넣은 값이 지워지지 않게 하세요.',
     SOL3, S3,
     [chk('저장한 호출 목록이 맞다', pychk('c1', 'assert json.load(open(L + "/calls.json")) == J("a")')),
      chk('다른 조각 파일도 맞게 잇는다', pychk('c2', 'assert json.loads(out("join_calls.py", "/var/tmp/.lab_s2")) == J("b")'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    3: '''# pool.map 은 동시에 돌리면서도 결과는 넣은 순서대로 준다
```edit /srv/lab/status.py
     messages.append(msg)
-    # TODO: 호출들을 동시에 돌리고, 결과는 받은 호출의 순서대로 messages 에 더한다
-    for call in msg.tool_calls:
-        messages.append(run_call(call))
+    with ThreadPoolExecutor(max_workers=8) as pool:
+        messages.extend(pool.map(run_call, msg.tool_calls))
```

rm -f /srv/lab/calls.jsonl
time python3 /srv/lab/status.py "서버들 상태 알려 줘"
cat /srv/lab/calls.jsonl

# 기다리는 시간이 대부분인 도구는 동시에 돌리면 가장 느린 하나만큼만 걸린다. pool.map 은 끝난 순서가 아니라 준 순서로 결과를 돌려준다''',
    4: '''# 같은 요청이면 키가 같다. 이미 한 일이면 적어 둔 결과를 돌려준다
```edit /srv/lab/ticket.py
     done = json.load(open(DONE)) if os.path.exists(DONE) else {}
-    # TODO: request_id, 도구 이름, 인자 글을 합친 키를 만들어, done 에 있으면 만들지 않고 그 결과를 돌려준다.
-    #       없으면 create_ticket 을 실행하고 결과를 done 에 넣어 DONE 파일에 쓴 뒤 돌려준다.
-    return create_ticket(**json.loads(args_text))
+    key = "|".join([request_id, name, args_text])
+    if key in done:
+        return done[key]
+    done[key] = create_ticket(**json.loads(args_text))
+    json.dump(done, open(DONE, "w"), ensure_ascii=False)
+    return done[key]
 
```

cd /srv/lab
python3 ticket.py req-1 "프린터 고장 접수해 줘"
python3 ticket.py req-1 "프린터 고장 접수해 줘"     # 같은 요청이 다시 왔다
python3 ticket.py req-2 "프린터 고장 접수해 줘"     # 다른 사람이 낸 같은 내용
cat tickets.jsonl

# 무언가를 만드는 도구에는 "이미 한 일인가" 를 묻는 단계가 있어야 재시도가 안전하다. 실제로는 done 을 DB 의 고유 키로 두어 동시에 와도 하나만 통과시킨다. 진짜 모델은 다시 부를 때 인자 글을 조금 다르게 쓸 수 있으니, 값을 풀어 꼭 필요한 칸만 키에 넣는 편이 안전하다''',
    5: '''# id 와 이름은 첫 조각에만 오고, arguments 는 여러 조각으로 나뉘어 온다. 그래서 하나는 넣고 하나는 이어 붙인다
```edit /srv/lab/join_calls.py
         fn = part.get("function") or {}
-        # TODO: part["index"] 번째 호출을 calls 에서 찾아(없으면 새로 만들고)
-        #       id 와 name 은 온 값을 넣고, arguments 는 온 글을 뒤에 이어 붙인다
+        c = calls.setdefault(part["index"], {"id": "", "name": "", "arguments": ""})
+        if part.get("id"):
+            c["id"] = part["id"]
+        if fn.get("name"):
+            c["name"] = fn["name"]
+        c["arguments"] += fn.get("arguments") or ""
 
```

cd /srv/lab
head -4 stream.jsonl
python3 join_calls.py stream.jsonl | tee calls.json

# 인자는 JSON 글의 토막으로 오므로 다 모은 뒤에 한 번만 json.loads 한다. SDK 의 스트림 도우미도 안에서 같은 일을 한다''',
})

if __name__ == '__main__':
    preview(b)
