import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import SERVER, MCP_DOCS, gsetup, task, pychk
# 세트 1582: AI 단원 166(MCP 와 도구 권한) 세 번째 세트. 퀴즈 3 + 실습 3: MCP 서버 만들기, 서버 두 개를 한 앱에 붙이기(이름 겹침), 표준 출력이 섞여 깨진 서버 고치기.
# 겹침: 1562 는 있는 서버에 메시지를 보내고 잇기, 1563 은 앱 쪽 권한. 여기는 서버를 만드는 쪽.
# 근거: MCP 2026-07-28 명세. 서버 라이브러리는 이미지의 /opt/etude-ai/mini_mcp.py(일부만 구현).

b = SetBuilder(1582, 'MCP 와 도구 권한 3: 서버 직접 만들기, 여러 서버 붙이기, 깨진 출력 고치기',
               '사내 티켓 도구를 MCP 서버로 직접 만들고, 이름이 같은 도구를 가진 서버 두 개를 한 앱에 붙여 섞이지 않게 하고, 디버그 출력 때문에 통신이 깨진 서버를 고칩니다. '
               '퀴즈로 전송 방식, 리소스와 도구의 차이, 도구 설명 쓰는 법을 짚습니다.',
               'linux-ai', 'AI', 166, 72, '🔌', MCP_DOCS, 1582)
b.use_case = '사내 시스템을 MCP 서버로 내놓아 여러 AI 앱에서 쓰게 하고, 여러 서버를 함께 붙였을 때 생기는 이름 겹침과 통신 오류를 스스로 고칠 수 있어요.'

b.choice('전사 직원이 같이 쓰는 MCP 서버',
         '재고 조회 MCP 서버를 만들어 전사 직원의 AI 앱에서 같이 쓰게 하려 합니다. 직원 PC 에 프로그램을 깔지 않으려면 어떤 전송이 알맞나요?',
         'stdio 는 앱이 서버 프로그램을 자기 PC 에서 띄우는 방식입니다.',
         ['서버 한 곳에 띄우는 HTTP 전송', '앱마다 띄우는 stdio 전송', 'DB 포트를 직접 여는 방법', '공유 폴더로 주고받는 방법'], 0,
         'Streamable HTTP 전송이면 서버를 한 곳에 띄우고 주소만 알려 주면 됩니다. 대신 누가 부르는지 확인하는 인증이 꼭 필요합니다. stdio 는 앱과 같은 PC 에서 도는 로컬 도구(내 파일, 내 git)에 알맞고, 쓰는 사람마다 프로그램을 깔아야 합니다.')
b.choice('리소스와 도구',
         'MCP 서버는 도구(tools) 말고 리소스(resources)도 내놓을 수 있습니다. 리소스로 내놓기에 알맞은 것은?',
         '하나는 "하는 일", 다른 하나는 "읽을거리" 입니다.',
         ['배포 절차 문서', '서버 재시작', '티켓 새로 만들기', '메일 보내기'], 0,
         '리소스는 주소(URI)로 가리키는 읽을거리이고, 어떤 것을 대화에 넣을지 보통 앱이나 사용자가 고릅니다. 도구는 모델이 골라 부르는 기능입니다. 재시작, 티켓 만들기, 메일 보내기는 무언가를 바꾸는 일이라 도구가 맞습니다.')
b.choice('모델이 엉뚱한 도구를 부른다',
         '`search` 와 `find` 라는 도구가 있고 설명은 둘 다 "검색한다" 입니다. 모델이 자꾸 엉뚱한 쪽을 부릅니다. 가장 먼저 고칠 것은?',
         '모델은 도구의 코드를 볼 수 없습니다. 무엇을 보고 고를까요?',
         ['도구 이름과 설명', '서버의 메모리 크기', '모델의 max_tokens', '도구 코드의 속도'], 0,
         '모델이 도구를 고르는 근거는 이름, 설명, 인자 정의뿐입니다. `search_tickets`(티켓을 제목으로 찾는다. 문서는 찾지 않는다)처럼 무엇을 언제 쓰는지, 언제 쓰지 않는지 적으면 잘못 고르는 일이 크게 줄어듭니다.')

CALL = '''"""MCP 서버를 시험하는 도구. 쓰는 법: python3 call.py 서버.py [도구이름 '인자 JSON']"""
import json, sys
sys.path.insert(0, '/opt/etude-ai')
from mini_mcp import StdioClient

mcp = StdioClient(["python3", sys.argv[1]])
if len(sys.argv) < 3:
    for t in mcp.list_tools():
        print(t["name"], "-", t["description"], json.dumps(t["inputSchema"], ensure_ascii=False))
else:
    r = mcp.call_tool(sys.argv[2], json.loads(sys.argv[3]))
    print("isError:", r["isError"])
    print(r["content"][0]["text"])
mcp.close()
'''
MC = '''from mini_mcp import StdioClient
def cl(f): return StdioClient(["python3", L + "/" + f])
def tx(x): return x["content"][0]["text"]
'''
TICKETS = r'''
W1 = ['로그인 화면', '결제 버튼', '알림 메일', '검색 결과', '사진 올리기', '배송 조회']; W2 = ['오류', '느림', '글자 깨짐', '멈춤']
ids = r.sample(range(100, 999), 8)
T = {f'T-{i}': {'title': f'{r.choice(W1)} {r.choice(W2)}', 'status': r.choice(['open', 'closed']), 'owner': r.choice(['web', 'app', 'infra'])} for i in ids}
k = [f'T-{i}' for i in ids]; T[k[0]]['status'] = 'open'; T[k[1]]['status'] = 'closed'; T[k[0]]['owner'] = T[k[1]]['owner'] = 'web'
'''
SK1, SOL1 = task('ticket_mcp.py', r'''
import json, sys
sys.path.insert(0, '/opt/etude-ai')
from mini_mcp import Server, ToolError

TICKETS = json.load(open('/srv/lab/tickets.json'))     # {"T-123": {"title": ..., "status": "open", "owner": "web"}, ...}
srv = Server('ticket-tools')


# 보기: 도구 하나를 다는 방법 (이름, 설명, 인자 정의, 꼭 필요한 인자 목록)
@srv.tool('count_tickets', '전체 티켓 수를 센다')
def count_tickets():
    return {'count': len(TICKETS)}


#[
#? TODO 1: 도구 get_ticket. 인자는 id(string, 꼭 필요). 그 티켓 사전을 돌려준다. 없으면 raise ToolError("no such ticket: <id>")
@srv.tool('get_ticket', '티켓 번호로 티켓 하나를 본다', {'id': {'type': 'string', 'description': '예: T-123'}}, ['id'])
def get_ticket(id):
    if id not in TICKETS:
        raise ToolError(f'no such ticket: {id}')
    return TICKETS[id]
#]


#[
#? TODO 2: 도구 list_open. 인자는 owner(string, 꼭 필요). status 가 open 이고 그 담당인 티켓 번호를 정렬해 {"ids": [...]} 로 돌려준다
@srv.tool('list_open', '담당 팀의 열린 티켓 번호를 모두 본다', {'owner': {'type': 'string', 'description': 'web, app, infra 가운데 하나'}}, ['owner'])
def list_open(owner):
    return {'ids': sorted(k for k, t in TICKETS.items() if t['status'] == 'open' and t['owner'] == owner)}
#]


if __name__ == '__main__':
    srv.serve()
''', '''cd /srv/lab
python3 call.py ticket_mcp.py
python3 call.py ticket_mcp.py list_open '{"owner": "web"}'
python3 call.py ticket_mcp.py get_ticket '{"id": "T-0"}' ''', '도구 하나 = 함수 하나 + 이름·설명·인자 정의. 찾지 못한 것은 예외로 죽지 말고 isError 로 알려야 모델이 고쳐 부른다')
S1 = gsetup(TICKETS + "w('tickets.json', json.dumps(T, ensure_ascii=False, indent=1)); ans('t', T)\n", files={'ticket_mcp.py': SK1, 'call.py': CALL})
b.nt('티켓 도구를 MCP 서버로 만들기',
     '`/srv/lab/ticket_mcp.py` 는 사내 티켓(`/srv/lab/tickets.json`)을 보여 주는 MCP 서버입니다. 보기로 `count_tickets` 하나만 달려 있습니다. 두 `TODO` 를 채워 도구 두 개를 더 다세요.\n\n'
     '1. `get_ticket`: 인자 `id`(string, 꼭 필요). 그 티켓의 사전을 돌려줍니다. 없는 번호면 `raise ToolError(f"no such ticket: {id}")`.\n2. `list_open`: 인자 `owner`(string, 꼭 필요). 담당이 `owner` 이고 `status` 가 `open` 인 티켓 번호를 정렬해 `{"ids": [...]}` 로 돌려줍니다.\n\n'
     '도구를 다는 꼴은 `@srv.tool(이름, 설명, {인자 이름: {"type": "string"}}, [꼭 필요한 인자])` 를 함수 바로 위에 적는 것입니다. 함수가 사전을 돌려주면 라이브러리가 MCP 결과 꼴로 바꿔 줍니다.\n\n'
     '시험: `python3 /srv/lab/call.py /srv/lab/ticket_mcp.py`(도구 목록), `python3 /srv/lab/call.py /srv/lab/ticket_mcp.py get_ticket \'{"id": "T-123"}\'`.',
     '티켓을 차례로 보기: for k, t in TICKETS.items(). 조건에 맞는 번호만 모아 sorted( ) 로 정렬합니다.',
     SOL1, S1,
     [chk('도구 목록에 두 도구와 필요한 인자가 보인다', pychk('c1', MC + r'''
c = cl("ticket_mcp.py"); t = {x["name"]: x for x in c.list_tools()}
assert {"count_tickets", "get_ticket", "list_open"} == set(t) and all(t[n]["description"] and t[n]["inputSchema"]["required"] == [a] and t[n]["inputSchema"]["properties"][a]["type"] == "string" for n, a in (("get_ticket", "id"), ("list_open", "owner")))''')),
      chk('두 도구가 맞는 값을 돌려준다', pychk('c2', MC + r'''
c = cl("ticket_mcp.py"); T = J("t")
for k, v in T.items(): assert json.loads(tx(c.call_tool("get_ticket", {"id": k}))) == v
for o in ("web", "app", "infra", "none"): assert json.loads(tx(c.call_tool("list_open", {"owner": o}))) == {"ids": sorted(k for k, v in T.items() if v["status"] == "open" and v["owner"] == o)}''')),
      chk('없는 티켓은 isError 로 알린다', pychk('c3', MC + 'x = cl("ticket_mcp.py").call_tool("get_ticket", {"id": "T-0"}); assert x["isError"] is True and tx(x) == "no such ticket: T-0"'))])

SRV = lambda name, desc, file: f'''import json, sys
sys.path.insert(0, '/opt/etude-ai')
from mini_mcp import Server

DATA = json.load(open('/srv/lab/{file}'))
srv = Server('{name}')


@srv.tool('search', '{desc}', {{'word': {{'type': 'string'}}}}, ['word'])
def search(word):
    return next((v for k, v in DATA.items() if word in k), '없음')


if __name__ == '__main__':
    srv.serve()
'''
SK2, SOL2 = task('agent.py', r'''
import json, sys
sys.path.insert(0, '/opt/etude-ai')
from mini_mcp import StdioClient
from openai import OpenAI

client = OpenAI()
SERVERS = {"people": StdioClient(["python3", "/srv/lab/people_mcp.py"]), "docs": StdioClient(["python3", "/srv/lab/docs_mcp.py"])}
tools = []      # 모델에게 보여 줄 도구
ROUTE = {}      # 모델에게 보여 준 이름 -> (서버, 서버 안에서의 이름)

for server_name, mcp in SERVERS.items():
    for t in mcp.list_tools():
        #[
        #? TODO 1: 보여 줄 이름을 "<서버 이름>__<도구 이름>" 으로 정하고(밑줄 두 개), ROUTE 에 (mcp, 원래 이름) 을 적는다
        #= shown = t["name"]
        shown = f'{server_name}__{t["name"]}'
        ROUTE[shown] = (mcp, t["name"])
        #]
        tools.append({"type": "function", "function": {"name": shown, "description": t["description"], "parameters": t["inputSchema"]}})


def run_tool(shown, args):
    #[
    #? TODO 2: ROUTE 에서 서버와 원래 이름을 찾아 그 서버에 원래 이름으로 부른다
    #= r = SERVERS["people"].call_tool(shown, args)
    mcp, name = ROUTE[shown]
    r = mcp.call_tool(name, args)
    #]
    return r["content"][0]["text"]


messages = [{"role": "user", "content": sys.argv[1]}]
for step in range(5):
    msg = client.chat.completions.create(model="etude-mini", messages=messages, tools=tools).choices[0].message
    if not msg.tool_calls:
        print(msg.content)
        break
    messages.append(msg)
    for call in msg.tool_calls:
        messages.append({"role": "tool", "tool_call_id": call.id, "content": run_tool(call.function.name, json.loads(call.function.arguments))})
for mcp in SERVERS.values():
    mcp.close()
''', '''cd /srv/lab
python3 agent.py "배포 문서는 어디 있어?"
python3 agent.py "배포 담당은 누구야?"''', '모델에게 보여 줄 이름은 앱이 정한다. 서버 이름을 앞에 붙이면 겹치지 않고, 어느 서버의 도구인지 모델도 안다')
S2 = gsetup(r'''
P = {k: f'{k} 담당은 내선 {r.randint(1000, 9999)}' for k in ('배포', '보안')}; D = {k: f'{k} 문서는 /wiki/{r.randint(100, 999)}' for k in ('배포', '보안')}
w('people.json', json.dumps(P, ensure_ascii=False)); w('docs.json', json.dumps(D, ensure_ascii=False)); ans('p', P); ans('d', D)
C = lambda n: [{'name': n, 'arguments': {'word': '{1}'}}]
wconf([{'if': {'last': 'user', 'match': r'(\S+) 담당', 'tools': ['people__search']}, 'call': C('people__search')},
       {'if': {'last': 'user', 'match': r'(\S+) 문서', 'tools': ['docs__search']}, 'call': C('docs__search')},
       {'if': {'last': 'user', 'match': r'(\S+) (?:담당|문서)', 'tools': ['search']}, 'call': C('search')},
       {'if': {'last': 'tool', 'match': '(.+)'}, 'say': '{1} 입니다.'}])
''', files={'agent.py': SK2, 'people_mcp.py': SRV('people-tools', '업무 담당자의 내선 번호를 찾는다', 'people.json'), 'docs_mcp.py': SRV('docs-tools', '사내 문서의 위치를 찾는다', 'docs.json')})
b.nt('도구 이름이 겹치는 MCP 서버 두 개 붙이기',
     SERVER + '\n\n`/srv/lab/agent.py` 는 담당자를 찾는 `people_mcp.py` 와 문서를 찾는 `docs_mcp.py` 두 MCP 서버를 함께 씁니다. 그런데 두 서버의 도구 이름이 똑같이 `search` 라서 `python3 /srv/lab/agent.py "배포 문서는 어디 있어?"` 에 담당자 내선이 나옵니다.\n\n두 `TODO` 를 채우세요.\n'
     '1. 모델에게 보여 줄 이름(`shown`)을 `people__search`, `docs__search` 처럼 `서버이름__도구이름` 으로 정하고, `ROUTE[shown] = (mcp, 원래 이름)` 을 적어 둡니다.\n2. `run_tool` 에서 `ROUTE` 를 보고 맞는 서버에 **원래 이름**으로 부릅니다. 서버는 `docs__search` 라는 이름을 모릅니다.\n\n'
     '파이썬 도움말: `mcp, name = ROUTE[shown]` 은 짝을 두 변수로 풀어 받기, `mcp.call_tool(name, args)` 는 도구 부르기.',
     '이름을 바꾸는 것은 모델에게 보여 줄 때뿐입니다. 서버에 보낼 때는 되돌려야 합니다.',
     SOL2, S2,
     [chk('문서 질문과 담당자 질문에 각각 맞게 답한다', pychk('c1', 'p, d = J("p"), J("d")\nfor k in p: assert out("agent.py", f"{k} 문서는 어디 있어?") == d[k] + " 입니다." and out("agent.py", f"{k} 담당은 누구야?") == p[k] + " 입니다."')),
      chk('모델에게 겹치지 않는 이름 두 개를 보여 준다', pychk('c2', 'clear(); out("agent.py", "배포 문서는 어디 있어?"); c = chat(); assert c and all(sorted(x["tools"]) == ["docs__search", "people__search"] for x in c)'))])

NOISY = '''import os, subprocess, sys
sys.path.insert(0, '/opt/etude-ai')
from mini_mcp import Server, ToolError

DATA = '/srv/lab/data'
srv = Server('file-tools')
print('file-tools 시작')


@srv.tool('count_lines', '파일의 줄 수를 센다', {'name': {'type': 'string'}}, ['name'])
def count_lines(name):
    print('count_lines 호출:', name)
    path = os.path.join(DATA, os.path.basename(name))
    if not os.path.isfile(path):
        raise ToolError(f'no such file: {name}')
    return {'name': name, 'lines': len(open(path).readlines())}


@srv.tool('checksum', '파일의 SHA-256 앞 8자리를 구한다', {'name': {'type': 'string'}}, ['name'])
def checksum(name):
    path = os.path.join(DATA, os.path.basename(name))
    if not os.path.isfile(path):
        raise ToolError(f'no such file: {name}')
    subprocess.run(['ls', '-l', path])                       # 어떤 파일을 읽는지 남기는 디버그 출력
    out = subprocess.run(['sha256sum', path], stdout=subprocess.PIPE, text=True).stdout
    return {'name': name, 'sha256': out[:8]}


if __name__ == '__main__':
    srv.serve()
'''
S3 = gsetup(r'''
import hashlib
R = {}
for n in ('a.txt', 'b.txt'):
    t = ''.join(f'{r.randint(1, 999)}\n' for _ in range(r.randint(5, 40))); w('data/' + n, t); R[n] = [t.count('\n'), hashlib.sha256(t.encode()).hexdigest()[:8]]
ans('r', R)
''', files={'file_mcp.py': NOISY, 'call.py': CALL})
b.nt('디버그 출력 때문에 깨진 MCP 서버 고치기',
     '`/srv/lab/file_mcp.py` 는 파일의 줄 수와 체크섬을 알려 주는 MCP 서버입니다. 도구 코드는 맞는데 `python3 /srv/lab/call.py /srv/lab/file_mcp.py` 로 붙으면 클라이언트가 `JSONDecodeError` 로 죽습니다.\n\n'
     'stdio 전송에서 **표준 출력에는 JSON-RPC 메시지만** 나가야 합니다. 서버가 찍는 디버그 글이 메시지 사이에 섞인 것이 원인입니다.\n\n'
     '`file_mcp.py` 를 고쳐 디버그 글이 모두 **표준 오류**로 나가게 하세요. 디버그 글을 지우면 안 됩니다. `print` 말고도 표준 출력에 섞이는 것이 하나 더 있습니다. 두 도구를 모두 불러 보세요.\n\n'
     '- 시험: `python3 /srv/lab/call.py /srv/lab/file_mcp.py count_lines \'{"name": "a.txt"}\'`, 같은 꼴로 `checksum`.\n- 표준 출력만 보기: 명령 끝에 `2>/dev/null`.\n- 파이썬 도움말: `print(글, file=sys.stderr)`, `subprocess.run(명령, stdout=sys.stderr)`.',
     'subprocess.run 으로 띄운 프로그램은 출력 자리를 따로 정하지 않으면 서버의 표준 출력을 그대로 물려받습니다.',
     r'''cd /srv/lab
python3 call.py file_mcp.py                       # JSONDecodeError: 첫 줄이 "file-tools 시작"
sed -i "s/^print('file-tools 시작')/print('file-tools 시작', file=sys.stderr)/; s/print('count_lines 호출:', name)/print('count_lines 호출:', name, file=sys.stderr)/" file_mcp.py
sed -i "s/subprocess.run(\['ls', '-l', path\])/subprocess.run(['ls', '-l', path], stdout=sys.stderr)/" file_mcp.py
python3 call.py file_mcp.py count_lines '{"name": "a.txt"}'
python3 call.py file_mcp.py checksum '{"name": "a.txt"}'

# stdio 서버의 표준 출력은 통신선이다. 로그는 표준 오류로, 자식 프로그램의 출력도 반드시 따로 돌린다''',
     S3,
     [chk('두 도구가 맞는 값을 돌려준다', pychk('c1', MC + r'''
c = cl("file_mcp.py"); c.list_tools()
for n, (k, h) in J("r").items(): assert json.loads(tx(c.call_tool("count_lines", {"name": n}))) == {"name": n, "lines": k} and json.loads(tx(c.call_tool("checksum", {"name": n}))) == {"name": n, "sha256": h}''')),
      chk('표준 출력에는 메시지만, 디버그 글은 표준 오류에 있다', pychk('c2', r'''
from mini_mcp import META_VERSION, META_CAPS, PROTOCOL
m = lambda i, t: json.dumps({"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {"name": t, "arguments": {"name": "a.txt"}, "_meta": {META_VERSION: PROTOCOL, META_CAPS: {}}}}) + "\n"
p = run("file_mcp.py", input=m(1, "count_lines") + m(2, "checksum"))
assert [json.loads(x)["id"] for x in p.stdout.splitlines()] == [1, 2]
assert "file-tools 시작" in p.stderr and "count_lines 호출: a.txt" in p.stderr and "rw" in p.stderr and "/srv/lab/data/a.txt" in p.stderr'''))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    4: '''# @srv.tool 에 이름, 설명, 인자, 꼭 필요한 인자를 차례로 적고 바로 아래에 할 일을 쓴다. 같은 파일의 다른 도구와 모양이 같다
```edit /srv/lab/ticket_mcp.py
 
-# TODO 1: 도구 get_ticket. 인자는 id(string, 꼭 필요). 그 티켓 사전을 돌려준다. 없으면 raise ToolError("no such ticket: <id>")
+@srv.tool('get_ticket', '티켓 번호로 티켓 하나를 본다', {'id': {'type': 'string', 'description': '예: T-123'}}, ['id'])
+def get_ticket(id):
+    if id not in TICKETS:
+        raise ToolError(f'no such ticket: {id}')
+    return TICKETS[id]
 
 
-# TODO 2: 도구 list_open. 인자는 owner(string, 꼭 필요). status 가 open 이고 그 담당인 티켓 번호를 정렬해 {"ids": [...]} 로 돌려준다
+@srv.tool('list_open', '담당 팀의 열린 티켓 번호를 모두 본다', {'owner': {'type': 'string', 'description': 'web, app, infra 가운데 하나'}}, ['owner'])
+def list_open(owner):
+    return {'ids': sorted(k for k, t in TICKETS.items() if t['status'] == 'open' and t['owner'] == owner)}
 
```

cd /srv/lab
python3 call.py ticket_mcp.py
python3 call.py ticket_mcp.py list_open '{"owner": "web"}'
python3 call.py ticket_mcp.py get_ticket '{"id": "T-0"}' 

# 도구 하나 = 함수 하나 + 이름·설명·인자 정의. 찾지 못한 것은 예외로 죽지 말고 isError 로 알려야 모델이 고쳐 부른다''',
    5: '''# 서버 이름을 앞에 붙여 겹치지 않게 하고, 어느 서버의 무슨 도구인지 적어 둔다
```edit /srv/lab/agent.py
     for t in mcp.list_tools():
-        # TODO 1: 보여 줄 이름을 "<서버 이름>__<도구 이름>" 으로 정하고(밑줄 두 개), ROUTE 에 (mcp, 원래 이름) 을 적는다
-        shown = t["name"]
+        shown = f'{server_name}__{t["name"]}'
+        ROUTE[shown] = (mcp, t["name"])
         tools.append({"type": "function", "function": {"name": shown, "description": t["description"], "parameters": t["inputSchema"]}})
```

# 적어 둔 것을 찾아 그 서버에는 원래 이름으로 부른다
```edit /srv/lab/agent.py
 def run_tool(shown, args):
-    # TODO 2: ROUTE 에서 서버와 원래 이름을 찾아 그 서버에 원래 이름으로 부른다
-    r = SERVERS["people"].call_tool(shown, args)
+    mcp, name = ROUTE[shown]
+    r = mcp.call_tool(name, args)
     return r["content"][0]["text"]
```

cd /srv/lab
python3 agent.py "배포 문서는 어디 있어?"
python3 agent.py "배포 담당은 누구야?"

# 모델에게 보여 줄 이름은 앱이 정한다. 서버 이름을 앞에 붙이면 겹치지 않고, 어느 서버의 도구인지 모델도 안다''',
    6: '''cd /srv/lab
python3 call.py file_mcp.py   # JSONDecodeError: 첫 줄에 메시지가 아닌 글이 섞였다

# 디버그 글을 표준 오류로 보낸다
```edit /srv/lab/file_mcp.py
 srv = Server('file-tools')
-print('file-tools 시작')
+print('file-tools 시작', file=sys.stderr)
```

```edit /srv/lab/file_mcp.py
 def count_lines(name):
-    print('count_lines 호출:', name)
+    print('count_lines 호출:', name, file=sys.stderr)
```

# 자식 프로그램(ls)의 출력도 표준 출력에 섞인다
```edit /srv/lab/file_mcp.py
-    subprocess.run(['ls', '-l', path])                       # 어떤 파일을 읽는지 남기는 디버그 출력
+    subprocess.run(['ls', '-l', path], stdout=sys.stderr)    # 어떤 파일을 읽는지 남기는 디버그 출력
     out = subprocess.run(['sha256sum', path], stdout=subprocess.PIPE, text=True).stdout
```

cd /srv/lab
python3 call.py file_mcp.py count_lines '{"name": "a.txt"}'
python3 call.py file_mcp.py checksum '{"name": "a.txt"}'

# stdio 서버의 표준 출력은 통신선이다. 로그는 표준 오류로, 자식 프로그램의 출력도 반드시 따로 돌린다''',
})

if __name__ == '__main__':
    preview(b)
