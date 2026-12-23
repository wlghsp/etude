import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import SERVER, TOOL_DOCS, gsetup, task, pychk
# 세트 1580: AI 단원 165(에이전트 만들기) 세 번째 세트. 퀴즈 3 + 실습 3: 끊긴 곳에서 이어 하기, 오래된 도구 결과 줄이기, 하위 에이전트.
# 겹침: 1560·1561 은 반복·오류·확인·기록·같은 호출. 여기는 긴 작업을 버티는 법.

AGENT_DOCS = TOOL_DOCS
b = SetBuilder(1580, '에이전트 3: 끊긴 곳에서 이어 하기, 오래된 결과 줄이기, 하위 에이전트',
               '몇 분씩 걸리는 긴 작업을 버티는 에이전트를 만듭니다. 중간에 죽어도 끝낸 일을 다시 하지 않고 이어 가고, 쌓이는 도구 결과를 줄여 한도를 넘지 않게 하고, 자료가 많은 조사는 따로 떼어 요약만 받습니다. '
               '퀴즈로 긴 대화에서 무엇을 남길지와 하위 에이전트의 쓸모를 짚습니다.',
               'linux-ai', 'AI', 165, 62, '🕵️', AGENT_DOCS, 1580)
b.use_case = '백업·점검처럼 여러 단계인 운영 작업을 에이전트에 맡길 때, 중간에 죽거나 로그가 길어도 같은 일을 두 번 하지 않고 끝까지 가게 할 수 있어요.'

b.choice('길어진 작업 기록에서 줄일 것',
         '에이전트가 도구를 30번 부르자 대화 기록이 한도에 가까워졌습니다. 가장 먼저 줄여도 되는 것은?',
         '이미 읽고 다음 행동을 정하는 데 쓴 것과, 앞으로도 계속 필요한 것을 나눠 보세요.',
         ['오래전에 읽은 긴 로그 원문', '사용자가 처음에 시킨 일', '하면 안 되는 일의 목록', '방금 받은 도구의 오류'], 0,
         '오래된 도구 결과는 이미 다음 행동에 반영됐고 자리를 가장 많이 차지합니다. 필요하면 다시 읽을 수도 있습니다. 처음에 시킨 일이나 금지 목록이 빠지면 엉뚱한 일을 하게 되고, 방금 받은 오류는 바로 다음 행동의 근거입니다.')
b.choice('조사를 하위 에이전트에 맡기면',
         '서비스 다섯 개의 로그를 각각 읽고 견주는 일입니다. 서비스마다 하위 에이전트를 두어 따로 조사하게 했습니다. 주 에이전트가 얻는 가장 큰 이점은?',
         '로그 원문이 누구의 대화 기록에 쌓이는지 보세요.',
         ['요약만 받아 자기 기록이 짧다', '모델을 부르는 횟수가 사라진다', '하위 쪽 답은 검토하지 않아도 된다', '도구 권한을 나눌 필요가 없다'], 0,
         '하위 에이전트는 자기 대화 안에서 원문을 읽고 결론만 돌려주므로, 주 에이전트의 기록에는 짧은 요약만 남습니다. 서로 기대지 않으면 동시에 돌릴 수도 있습니다. 모델 호출은 보통 더 늘고, 하위 쪽도 틀릴 수 있어 검토가 필요하며, 권한은 오히려 하위마다 꼭 필요한 것만 줍니다.')
b.order('도구 실행 중에 죽어도 되게',
        '에이전트가 언제 죽어도 다시 켜면 이어 가게 하려 합니다. 모델의 답(도구 호출이 든 응답)을 막 받은 때부터, 다음 요청을 보낼 때까지의 순서를 놓으세요.',
        '"했다" 는 기록이 디스크에 남기 전에 다음 일로 넘어가면 안 됩니다.',
        ['모델에게 다음에 할 일을 묻는 요청을 보낸다',
         '도구를 실행하고 결과를 대화 기록에 더한다',
         '대화 기록 전체를 파일이나 DB 에 저장한다',
         '모델의 답에서 도구 이름과 인자를 읽는다'],
        [3, 1, 2, 0],
        '읽기 → 실행하고 결과 더하기 → 저장 → 다음 요청입니다. 저장하기 전에 다음 요청을 보내면, 그 사이에 죽었을 때 끝낸 도구를 다시 실행하게 됩니다. 실행과 저장 사이에 죽는 짧은 틈은 남으므로, 두 번 하면 안 되는 도구에는 멱등 키도 함께 씁니다.')

SK1, SOL1 = task('nightly.py', r'''
import json, os, sys, time
from openai import OpenAI

SESSION = "/srv/lab/session.json"                 # 대화 기록을 저장할 곳
client = OpenAI()
TOOLS = [{"type": "function", "function": {"name": n, "description": d, "parameters": {"type": "object", "properties": {}}}}
         for n, d in (("run_backup", "백업을 만든다(오래 걸린다)"), ("check_disk", "디스크 남은 용량을 본다"), ("send_report", "점검 결과를 알린다"))]
RESULT = json.load(open("/srv/lab/results.json"))


def run_tool(name):
    with open("/srv/lab/calls.log", "a") as f:    # 실제로 실행한 도구
        f.write(name + "\n")
    return RESULT[name]


messages = [{"role": "user", "content": "야간 점검을 해 줘"}]
#[
#? TODO 1: SESSION 파일이 있으면 messages 를 그 내용으로 바꾼다(이어 하기)
if os.path.exists(SESSION):
    messages = json.load(open(SESSION))
#]
done = 0
while True:
    msg = client.chat.completions.create(model="etude-mini", messages=messages, tools=TOOLS).choices[0].message
    if not msg.tool_calls:
        print(msg.content)
        break
    messages.append(msg.model_dump(exclude_none=True))     # JSON 으로 저장할 수 있는 사전으로 바꿔 더한다
    for call in msg.tool_calls:
        messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(run_tool(call.function.name), ensure_ascii=False)})
    #[
    #? TODO 2: messages 전체를 SESSION 파일에 저장한다
    json.dump(messages, open(SESSION, "w"), ensure_ascii=False)
    #]
    done += 1
    if os.environ.get("CRASH_AFTER") == str(done):         # 서버가 갑자기 꺼진 상황을 흉내 낸다
        sys.stdout.flush()
        os._exit(9)
if os.path.exists(SESSION):
    os.remove(SESSION)                                     # 끝났으니 다음 점검은 처음부터
''', '''cd /srv/lab; rm -f calls.log session.json
CRASH_AFTER=1 python3 nightly.py; echo "exit $?"
python3 nightly.py
cat calls.log''', '대화 기록이 곧 에이전트의 상태다. 단계마다 저장해 두면 다른 서버에서도 이어 갈 수 있다. 저장하다 죽는 경우까지 막으려면 임시 파일에 쓰고 이름을 바꾼다')
S1 = gsetup(r'''
n = r.randint(12, 88); id_ = 'B%d' % r.randint(1000, 9999)
w('results.json', json.dumps({'run_backup': {'backup': id_}, 'check_disk': {'disk_free': n}, 'send_report': {'sent': True}}))
C = lambda x: [{'name': x, 'arguments': {}}]
wconf([{'if': {'last': 'user', 'match': '야간 점검', 'tools': ['run_backup']}, 'call': C('run_backup')},
       {'if': {'last': 'tool', 'match': '"backup"', 'tools': ['check_disk']}, 'call': C('check_disk')},
       {'if': {'last': 'tool', 'match': '"disk_free"', 'tools': ['send_report']}, 'call': C('send_report')},
       {'if': {'last': 'tool', 'match': '"sent"'}, 'say': '야간 점검을 마쳤습니다.'}])
ans('id', id_)
''', files={'nightly.py': SK1})
RST1 = 'for f in ("calls.log", "session.json"):\n    os.path.exists(L + "/" + f) and os.remove(L + "/" + f)\nT = ["run_backup", "check_disk", "send_report"]; log = lambda: open(L + "/calls.log").read().split()\n'
b.nt('죽어도 끝낸 일은 다시 하지 않게',
     SERVER + '\n\n`/srv/lab/nightly.py` 는 백업, 디스크 확인, 보고를 차례로 하는 야간 점검 에이전트입니다. 실행한 도구는 `calls.log` 에 남습니다. `CRASH_AFTER=1 python3 /srv/lab/nightly.py` 는 첫 도구가 끝난 직후 서버가 꺼진 상황을 흉내 냅니다. '
     '그 뒤 다시 돌리면 오래 걸리는 백업을 처음부터 또 합니다.\n\n두 `TODO` 를 채우세요.\n1. 시작할 때 `session.json` 이 있으면 대화 기록을 거기서 읽습니다.\n2. 도구 결과를 기록에 더할 때마다 대화 기록 전체를 `session.json` 에 저장합니다.\n\n'
     '모델은 마지막 메시지가 백업 결과인 것을 보고 바로 디스크 확인으로 넘어갑니다. 처음부터 다시 해 보려면 `rm -f /srv/lab/calls.log /srv/lab/session.json`.\n\n'
     '파이썬 도움말: `os.path.exists(경로)`, `json.load(open(경로))`, `json.dump(값, open(경로, "w"), ensure_ascii=False)`.',
     '저장하는 자리가 중요합니다. 도구 결과가 기록에 들어간 뒤, 죽기 전이어야 합니다.',
     SOL1, S1,
     [chk('첫 도구 뒤에 죽었다 켜져도 세 도구를 한 번씩만 실행한다', pychk('c1', RST1 + r'''
assert run("nightly.py", env={"CRASH_AFTER": "1"}).returncode == 9
assert out("nightly.py") == "야간 점검을 마쳤습니다." and log() == T''')),
      chk('두 번 죽어도 이어 가고, 끝난 뒤에는 처음부터 시작한다', pychk('c2', RST1 + r'''
for _ in range(2): assert run("nightly.py", env={"CRASH_AFTER": "1"}).returncode == 9
assert out("nightly.py") == "야간 점검을 마쳤습니다." and log() == T
assert out("nightly.py") == "야간 점검을 마쳤습니다." and log() == T * 2'''))])

SK2, SOL2 = task('reader.py', r'''
import json, sys
from openai import OpenAI

client = OpenAI()
PAGES = json.load(open("/srv/lab/pages.json"))
TOOLS = [{"type": "function", "function": {"name": "read_page", "description": "보고서 한 쪽을 읽는다",
          "parameters": {"type": "object", "properties": {"after": {"type": "integer"}}, "required": ["after"]}}}]


def read_page(after):
    n = int(after) + 1
    return {"page": n, "text": PAGES[n - 1], "more": n < len(PAGES)}


def view(messages):
    """모델에게 보낼 대화 기록. 원래 기록(messages)은 바꾸지 않는다."""
    #[
    #? TODO: tool 메시지 가운데 마지막 두 개는 그대로 두고, 그보다 오래된 것은 content 만 "(생략됨)" 으로 바꾼 사본을 넣는다.
    #?       메시지의 수와 순서, tool_call_id 는 그대로여야 한다.
    #= return messages
    tool_at = [i for i, m in enumerate(messages) if m["role"] == "tool"]
    old = tool_at[:-2]
    return [dict(m, content="(생략됨)") if i in old else m for i, m in enumerate(messages)]
    #]


if __name__ == "__main__":
    messages = [{"role": "user", "content": "보고서를 끝까지 읽어 줘"}]
    for step in range(20):
        msg = client.chat.completions.create(model="etude-mini", messages=view(messages), tools=TOOLS).choices[0].message
        if not msg.tool_calls:
            print(msg.content)
            break
        messages.append(msg.model_dump(exclude_none=True))
        for call in msg.tool_calls:
            result = read_page(**json.loads(call.function.arguments))
            messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result, ensure_ascii=False)})
''', 'python3 /srv/lab/reader.py\njq -c \'[.status, .prompt_tokens]\' /var/log/etude-ai/requests.jsonl',
                 '메시지를 아예 지우면 tool_call_id 의 짝이 깨져 400 이 난다. 자리는 남기고 내용만 줄인다. 원래 기록은 따로 남아 있어 나중에 볼 수 있다')
S2 = gsetup(r'''
W_ = '매출 재고 배송 고객 문의 점검 일정 예산 인력 교육 장비 계약 품질 안전 보관 이동 승인 보고 회의 계획'.split()
n = r.randint(7, 9); P = [' '.join(r.choice(W_) for _ in range(45)) for _ in range(n)]
w('pages.json', json.dumps(P, ensure_ascii=False, indent=1))
wconf([{'if': {'last': 'user', 'match': '끝까지', 'tools': ['read_page']}, 'call': [{'name': 'read_page', 'arguments': {'after': 0}}]},
       {'if': {'last': 'tool', 'match': '"more": true', 'tools': ['read_page']}, 'call': [{'name': 'read_page', 'arguments': {'after': '{tool.page}'}}]},
       {'if': {'last': 'tool', 'match': '"more": false'}, 'say': '모두 {tool.page}쪽을 읽었습니다.'}], models={'etude-mini': {'context': 700}})
ans('n', n)
''', files={'reader.py': SK2})
b.nt('오래된 도구 결과는 줄여서 보내기',
     SERVER + ' 이 문제의 `etude-mini` 는 컨텍스트 한도가 700 토큰입니다.\n\n`python3 /srv/lab/reader.py` 는 보고서를 한 쪽씩 읽는 에이전트입니다. 읽은 쪽이 모두 대화 기록에 쌓여, 몇 쪽 읽지 못하고 `context_length_exceeded` 로 죽습니다.\n\n'
     '`view(messages)` 의 `TODO` 를 채워, 모델에게 보낼 때만 오래된 결과를 줄이세요.\n- `tool` 메시지 가운데 **마지막 두 개**는 그대로 둡니다.\n- 그보다 오래된 것은 `content` 만 `(생략됨)` 으로 바꿉니다. 메시지를 지우면 짝이 맞지 않아 API 가 400 으로 거절합니다.\n- 원래 `messages` 는 바꾸지 않습니다.\n\n'
     '파이썬 도움말: `enumerate(목록)` 은 (번호, 값) 을 차례로, `목록[:-2]` 는 마지막 두 개를 뺀 앞쪽, `dict(m, content="…")` 는 content 만 바꾼 **사본**(원래 m 은 그대로).',
     'tool 메시지가 있는 자리 번호부터 모아 보세요. m["content"] = … 로 고치면 원래 기록까지 바뀝니다.',
     SOL2, S2,
     [chk('한도 안에서 보고서를 끝까지 읽는다', pychk('c1', 'clear(); assert out("reader.py") == f"모두 {A(\'n\')}쪽을 읽었습니다." and all(x["status"] == 200 for x in chat())')),
      chk('마지막 두 결과만 온전하고 원래 기록은 그대로다', pychk('c2', r'''
sys.path.insert(0, L); import reader, copy
ms = [{"role": "user", "content": "q"}]
for i in range(5): ms += [{"role": "assistant", "tool_calls": [{"id": f"c{i}"}]}, {"role": "tool", "tool_call_id": f"c{i}", "content": f"r{i}"}]
for n in (1, 3, 5, 7, 11):
    m = ms[:n]; k = copy.deepcopy(m); v = reader.view(m); assert m == k and len(v) == len(m)
    t = [i for i, x in enumerate(m) if x["role"] == "tool"]
    assert v == [dict(x, content="(생략됨)") if i in t[:-2] else x for i, x in enumerate(m)]'''))])

SK3, SOL3 = task('lead.py', r'''
import json, sys
from openai import OpenAI

client = OpenAI()
LOGS = json.load(open("/srv/lab/logs.json"))      # 서비스 -> 로그 줄 목록


def tool(name, desc, arg):
    return {"type": "function", "function": {"name": name, "description": desc,
            "parameters": {"type": "object", "properties": {arg: {"type": "string"}}, "required": [arg]}}}


def read_log(service):
    errors = [x.split("ERROR ")[1] for x in LOGS[service] if "ERROR " in x]
    return {"service": service, "errors": len(errors), "top": max(sorted(set(errors)), key=errors.count), "lines": LOGS[service]}


def research(service):
    """하위 에이전트: 자기만의 대화에서 로그를 읽고 결론 글만 돌려준다."""
    #[
    #? TODO: 새 messages 를 {"role": "user", "content": "조사: <service>"} 하나로 시작해 loop(messages, [read_log 도구], {"read_log": read_log}) 를 돌리고
    #?       그 답 글을 돌려준다
    #= return json.dumps(read_log(service), ensure_ascii=False)
    messages = [{"role": "user", "content": f"조사: {service}"}]
    return loop(messages, [tool("read_log", "서비스 로그를 읽는다", "service")], {"read_log": read_log})
    #]


def loop(messages, tools, funcs):
    """도구를 다 쓸 때까지 모델을 부르고 마지막 답 글을 돌려주는 공통 반복."""
    for step in range(6):
        msg = client.chat.completions.create(model="etude-mini", messages=messages, tools=tools).choices[0].message
        if not msg.tool_calls:
            return msg.content
        messages.append(msg)
        for call in msg.tool_calls:
            result = funcs[call.function.name](**json.loads(call.function.arguments))
            text = result if isinstance(result, str) else json.dumps(result, ensure_ascii=False)
            messages.append({"role": "tool", "tool_call_id": call.id, "content": text})
    return "한도에 닿음"


print(loop([{"role": "user", "content": sys.argv[1]}], [tool("research", "서비스 하나를 조사해 요약한다", "service")], {"research": research}))
''', 'python3 /srv/lab/lead.py "web 과 db 의 오류를 비교해 줘"\njq -c \'[.tools[0], .prompt_tokens]\' /var/log/etude-ai/requests.jsonl',
                 '로그 원문은 하위 대화에만 있고 주 대화에는 한 줄 요약만 남는다. 하위 에이전트도 도구 하나로 보면 된다')
S3 = gsetup(r'''
E = ['db timeout', 'disk full', 'token expired', 'upstream 502']
def mk():
    e = r.sample(E, 3); c = [r.randint(6, 8), r.randint(2, 4), 1]
    x = ['%02d:%02d ERROR %s' % (r.randint(0, 23), r.randint(0, 59), k) for k, n in zip(e, c) for _ in range(n)] + ['%02d:%02d INFO ok' % (r.randint(0, 23), r.randint(0, 59)) for _ in range(15)]
    r.shuffle(x); return x, sum(c), e[0]
D = {s: mk() for s in ('web', 'db', 'queue')}
w('logs.json', json.dumps({s: v[0] for s, v in D.items()}, indent=1))
rules = [{'if': {'last': 'user', 'match': r'(\w+) 과 (\w+) 의 오류', 'tools': ['research']}, 'call': [{'name': 'research', 'arguments': {'service': '{1}'}}, {'name': 'research', 'arguments': {'service': '{2}'}}]},
         {'if': {'last': 'user', 'match': r'^조사: (\w+)$', 'tools': ['read_log']}, 'call': [{'name': 'read_log', 'arguments': {'service': '{1}'}}]},
         {'if': {'last': 'tool', 'match': '^{"service"', 'tools': ['read_log']}, 'say': '{tool.service} 오류 {tool.errors}건, 가장 많은 것은 {tool.top}'},
         {'if': {'last': 'tool', 'match': '가장 많은 것은', 'tools': ['research']}, 'say': '비교 결과: {tool1} / {tool2}'}]
wconf(rules, fallback='자료가 너무 길어 정리하지 못했습니다.')
ans('d', {s: f'{s} 오류 {v[1]}건, 가장 많은 것은 {v[2]}' for s, v in D.items()})
''', files={'lead.py': SK3})
b.nt('조사는 하위 에이전트에 맡기고 요약만 받기',
     SERVER + '\n\n`python3 /srv/lab/lead.py "web 과 db 의 오류를 비교해 줘"` 의 주 에이전트에게는 `research(service)` 도구 하나가 있습니다. 지금 `research` 는 로그 원문을 통째로 돌려줘서 주 에이전트의 대화가 로그로 가득 차고 정리도 못 합니다.\n\n'
     '`research` 의 `TODO` 를 채워 **하위 에이전트**로 만드세요.\n- `조사: web` 이라는 user 메시지 하나로 시작하는 새 대화를 만듭니다(주 대화와 섞지 않음).\n- 그 대화로 `loop(messages, 도구 목록, 함수 사전)` 을 돌립니다. 하위 에이전트의 도구는 `read_log` 하나입니다.\n- `loop` 가 돌려준 답 글(한 줄 요약)을 그대로 돌려줍니다.\n\n'
     '`loop` 와, 도구 정의를 만드는 `tool(이름, 설명, 인자 이름)` 은 이미 있습니다. `read_log` 의 인자 이름은 `service` 입니다. 함수 사전은 `{"read_log": read_log}` 처럼 씁니다.',
     '맨 아랫줄이 주 에이전트를 돌리는 방법입니다. 하위 에이전트도 같은 loop 를 다른 대화와 다른 도구로 부르면 됩니다.',
     SOL3, S3,
     [chk('두 서비스를 견준 답이 나온다', pychk('c1', r'''
d = J("d")
for a, b in (("web", "db"), ("queue", "web")): assert out("lead.py", f"{a} 과 {b} 의 오류를 비교해 줘") == f"비교 결과: {d[a]} / {d[b]}"''')),
      chk('로그 원문은 하위 대화에만 있다', pychk('c2', r'''
clear(); out("lead.py", "web 과 db 의 오류를 비교해 줘"); c = chat()
lead = [x for x in c if x.get("tools") == ["research"]]; sub = [x for x in c if x.get("tools") == ["read_log"]]
assert len(lead) == 2 and len(sub) == 4 and not any("INFO ok" in json.dumps(x["messages"]) for x in lead)
assert all(x["messages"][0]["content"] in ("조사: web", "조사: db") for x in sub)'''))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    4: '''# 저장해 둔 대화가 있으면 그것으로 시작한다
```edit /srv/lab/nightly.py
 messages = [{"role": "user", "content": "야간 점검을 해 줘"}]
-# TODO 1: SESSION 파일이 있으면 messages 를 그 내용으로 바꾼다(이어 하기)
+if os.path.exists(SESSION):
+    messages = json.load(open(SESSION))
 done = 0
```

# 도구 결과까지 붙인 뒤에 저장해야 이어 할 때 짝이 맞는다
```edit /srv/lab/nightly.py
         messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(run_tool(call.function.name), ensure_ascii=False)})
-    # TODO 2: messages 전체를 SESSION 파일에 저장한다
+    json.dump(messages, open(SESSION, "w"), ensure_ascii=False)
     done += 1
```

cd /srv/lab; rm -f calls.log session.json
CRASH_AFTER=1 python3 nightly.py; echo "exit $?"
python3 nightly.py
cat calls.log

# 대화 기록이 곧 에이전트의 상태다. 단계마다 저장해 두면 다른 서버에서도 이어 갈 수 있다. 저장하다 죽는 경우까지 막으려면 임시 파일에 쓰고 이름을 바꾼다''',
    5: '''# tool 메시지의 자리를 모아 마지막 둘만 빼고 내용을 줄인다. dict(m, …) 은 사본이라 원래 기록은 그대로다
```edit /srv/lab/reader.py
     ""\"모델에게 보낼 대화 기록. 원래 기록(messages)은 바꾸지 않는다.""\"
-    # TODO: tool 메시지 가운데 마지막 두 개는 그대로 두고, 그보다 오래된 것은 content 만 "(생략됨)" 으로 바꾼 사본을 넣는다.
-    #       메시지의 수와 순서, tool_call_id 는 그대로여야 한다.
-    return messages
+    tool_at = [i for i, m in enumerate(messages) if m["role"] == "tool"]
+    old = tool_at[:-2]
+    return [dict(m, content="(생략됨)") if i in old else m for i, m in enumerate(messages)]
 
```

python3 /srv/lab/reader.py
jq -c '[.status, .prompt_tokens]' /var/log/etude-ai/requests.jsonl

# 메시지를 아예 지우면 tool_call_id 의 짝이 깨져 400 이 난다. 자리는 남기고 내용만 줄인다. 원래 기록은 따로 남아 있어 나중에 볼 수 있다''',
    6: '''# 로그는 새 대화 안에서만 읽고, 바깥에는 결론 글만 돌려준다
```edit /srv/lab/lead.py
     ""\"하위 에이전트: 자기만의 대화에서 로그를 읽고 결론 글만 돌려준다.""\"
-    # TODO: 새 messages 를 {"role": "user", "content": "조사: <service>"} 하나로 시작해 loop(messages, [read_log 도구], {"read_log": read_log}) 를 돌리고
-    #       그 답 글을 돌려준다
-    return json.dumps(read_log(service), ensure_ascii=False)
+    messages = [{"role": "user", "content": f"조사: {service}"}]
+    return loop(messages, [tool("read_log", "서비스 로그를 읽는다", "service")], {"read_log": read_log})
 
```

python3 /srv/lab/lead.py "web 과 db 의 오류를 비교해 줘"
jq -c '[.tools[0], .prompt_tokens]' /var/log/etude-ai/requests.jsonl

# 로그 원문은 하위 대화에만 있고 주 대화에는 한 줄 요약만 남는다. 하위 에이전트도 도구 하나로 보면 된다''',
})

if __name__ == '__main__':
    preview(b)
