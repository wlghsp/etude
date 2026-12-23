import sys, os, json; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import L, LOG, SERVER, put, conf, setup, logq, MCP_LOG, MCP_RESET, MCP_META, MCP_DOCS, mcp_logq
# 세트 1562: AI 단원 166(MCP 와 도구 권한) 첫 세트. 객관식 4 + 빈칸 1 + 순서 1 + 실습 2.
# 근거: 명세 docs/specs/spec_ai_category.md. MCP 2026-07-28 개정판(상태 없음: 요청마다 _meta, initialize 없음, server/discover, resultType).
# 샌드박스 linux-ai. 실습 MCP 서버는 /srv/lab/ops_mcp.py(이미지의 /opt/etude-ai/mini_mcp.py 를 쓴다, stdio). 서버 기록 /var/log/etude-ai/mcp.jsonl.
# 겹침: 1552~1553·1560~1561 은 도구를 앱 코드 안에 두었다. 여기서는 도구를 별도 서버(MCP)로 빼고 표준 메시지로 부른다. 1563 은 권한(허용 목록, 경로 검사, 도구 정의 고정).

b = SetBuilder(1562, 'MCP 와 도구 권한 1: 프로토콜 직접 보내 보기, LLM 에 MCP 도구 잇기',
               '도구를 앱마다 새로 붙이지 않고 표준 방식으로 꺼내 쓰게 하는 MCP(Model Context Protocol)를 다룹니다. 퀴즈로 MCP 가 맡는 일, stdio 전송, 요청마다 붙는 _meta, 프로토콜 오류와 도구 실행 오류의 차이를 짚고, '
               '셸에서 MCP 서버에 JSON-RPC 메시지를 직접 보내 도구 목록을 받고 도구를 부른 뒤, LLM 에이전트가 MCP 서버의 도구를 쓰게 잇습니다.',
               'linux-ai', 'AI', 166, 70, '🔌', MCP_DOCS, 1562)
b.use_case = '사내 도구(로그 조회, 배포 상태 등)를 MCP 서버로 만들어 여러 AI 앱에서 같이 쓰거나, 남이 만든 MCP 서버를 붙일 때 무엇이 오가는지 읽고 고칠 수 있어요.'

b.choice('MCP 가 표준으로 정하는 것',
         'MCP(Model Context Protocol)가 표준으로 정하는 것은 무엇인가요?',
         '도구를 "누가 어떻게 알려 주고 어떻게 부르는지" 를 생각해 보세요.',
         ['앱이 서버의 도구를 찾고 부르는 형식', 'LLM 이 다음 토큰을 고르는 샘플링 방법', '임베딩 벡터의 차원 수와 유사도 계산식', 'GPU 여러 장에 모델을 나눠 올리는 방법'], 0,
         'MCP 는 AI 앱(클라이언트)과 도구·자료를 내놓는 서버 사이의 메시지 형식(JSON-RPC 2.0)과 메서드(tools/list, tools/call 등)를 정합니다. '
         '도구를 MCP 서버로 한 번 만들면 MCP 를 아는 여러 앱이 같은 방식으로 씁니다. 모델 내부 동작이나 임베딩·GPU 와는 상관없습니다.')
b.choice('stdio 전송',
         'MCP 의 stdio 전송에서 클라이언트와 서버는 어떻게 이어지나요?',
         '로컬 프로그램 하나를 띄워 표준 입출력으로 말을 주고받습니다.',
         ['앱이 서버를 띄워 표준 입출력으로 한 줄씩', '서버가 8080 포트를 열고 앱이 HTTP 로 붙는다', '둘이 같은 파일을 번갈아 읽고 쓰며 주고받는다', '서버가 앱을 자식 프로세스로 띄워 말을 건다'], 0,
         'stdio 에서는 클라이언트(AI 앱)가 서버 프로그램을 자식 프로세스로 띄우고, 표준 입력·출력으로 한 줄에 JSON-RPC 메시지 하나씩 주고받습니다. 서버의 로그는 표준 오류로만 냅니다(표준 출력에 섞이면 메시지가 깨짐). '
         '원격 서버는 HTTP 기반 Streamable HTTP 전송을 씁니다.')
b.choice('요청마다 붙는 _meta',
         'MCP 2026-07-28 개정판에서 tools/list 요청을 `_meta` 없이 보냈습니다. 어떻게 되나요?',
         '이 개정판은 연결에 상태를 두지 않습니다(initialize 핸드셰이크가 없어졌습니다).',
         ['-32602 오류로 거절된다', '처음 한 번만 넣으면 뒤로는 연결이 기억한다', '서버가 최신 버전으로 알아서 맞춰 답한다', '도구 목록이 빈 배열로 와서 오류는 없다'], 0,
         '2026-07-28 개정판은 상태 없는 프로토콜이라, 요청마다 `_meta` 에 `io.modelcontextprotocol/protocolVersion` 과 `io.modelcontextprotocol/clientCapabilities` 를 넣어야 하고, 빠지면 서버는 -32602(Invalid params)로 거절합니다. '
         '그 전 개정판(2025-11-25 까지)은 처음에 initialize 로 버전을 맞추고 연결이 그것을 기억했습니다. 서버가 그 버전을 지원하지 않으면 -32022 와 지원 목록을 돌려줍니다.')
b.choice('도구 실행 오류와 프로토콜 오류',
         'tools/call 로 read_log 를 불렀는데 파일이 없었습니다. MCP 서버가 돌려주는 알맞은 꼴은?',
         '모델이 보고 고칠 수 있어야 하는 오류와, 요청 자체가 잘못된 오류를 나눕니다.',
         ['result 에 isError true 와 설명', 'JSON-RPC error 코드 -32601 로 거절', '빈 content 와 isError false 로 성공 처리', '연결을 끊고 서버를 다시 띄우게 한다'], 0,
         '도구가 돌다가 난 오류(파일 없음, 값 범위 등)는 `result` 에 `isError: true` 와 설명을 담아 돌려줘, 클라이언트가 모델에게 보여 주고 모델이 고치게 합니다(1560 실습 2 와 같은 생각). '
         '없는 도구 이름·잘못된 요청 모양은 JSON-RPC `error`(-32602 등)이고, -32601 은 없는 메서드입니다.')
b.fill('도구 부르기 요청',
       'MCP 서버의 read_log 도구를 부르는 JSON-RPC 요청입니다(2026-07-28 개정판). 빈칸을 채우세요.',
       '메서드 이름과, 도구 인자를 담는 키입니다.',
       '{"jsonrpc": "2.0", "id": 2, "method": "{0}",\n "params": {"name": "read_log", "{1}": {"name": "app.log", "lines": 3},\n            "_meta": {"io.modelcontextprotocol/protocolVersion": "2026-07-28",\n                      "io.modelcontextprotocol/clientCapabilities": {}}}}',
       ['tools/call', 'arguments', 'tools/run', 'args', 'call_tool', 'input'], [0, 1],
       '도구 목록은 `tools/list`, 실행은 `tools/call` 이고 인자는 `params.arguments` 에 객체로 넣습니다(OpenAI 함수 호출의 arguments 는 JSON 글이었던 것과 다릅니다). '
       '`id` 는 응답과 짝을 맞추는 번호이고, `_meta` 는 이 개정판에서 요청마다 필요합니다.')
b.order('LLM 앱이 MCP 도구를 쓰기까지',
        'LLM 앱이 MCP 서버의 도구로 질문에 답하기까지의 순서를 놓으세요.',
        '앱이 먼저 서버에게 무엇이 있는지 묻고, 그 목록을 모델에게 알려 줍니다.',
        ['모델이 고른 도구를 tools/call 로 서버에 부른다',
         'tools/list 로 서버의 도구 목록을 받는다',
         '결과를 tool 메시지로 모델에게 돌려줘 답을 받는다',
         '목록을 LLM API 의 tools 꼴로 바꿔 질문과 보낸다'],
        [1, 3, 0, 2],
        'tools/list → LLM 의 tools 꼴로 바꿔 질문과 보냄 → 모델이 고른 도구를 tools/call → 결과를 모델에게 돌려줌 → 답. 앱(MCP 클라이언트)이 모델과 서버 사이를 잇고, '
        '어떤 도구를 모델에게 보여 줄지·실행 전에 사람에게 물을지는 앱이 정합니다(1563).')

# ---- 공통: 실습 MCP 서버와 로그 파일
OPS_MCP = '''import os, sys
sys.path.insert(0, '/opt/etude-ai')
from mini_mcp import Server, ToolError

LOG_DIR = '/srv/app/logs'
srv = Server('ops-tools', instructions='운영 로그를 읽는 도구')


@srv.tool('read_log', '로그 파일의 마지막 몇 줄을 읽는다', {'name': {'type': 'string'}, 'lines': {'type': 'integer'}}, ['name'])
def read_log(name, lines=20):
    path = os.path.join(LOG_DIR, name)
    if not os.path.isfile(path):
        raise ToolError(f'no such log: {name}')
    return ''.join(open(path).readlines()[-int(lines):])


@srv.tool('disk_usage', '로그 폴더 크기(MB)')
def disk_usage():
    return {'path': LOG_DIR, 'used_mb': sum(os.path.getsize(os.path.join(LOG_DIR, n)) for n in os.listdir(LOG_DIR)) // 2**20}


if __name__ == '__main__':
    srv.serve()
'''
MAKE_LOGS = r'''rm -rf /srv/app; mkdir -p /srv/app/logs
python3 - <<'PY'
import random
r = random.Random()
lines = []
for i in range(30):
    lvl = r.choice(['INFO'] * 5 + ['WARN', 'ERROR'])
    msg = {'INFO': 'request ok', 'WARN': 'slow query %d ms' % r.randint(500, 3000), 'ERROR': r.choice(['db timeout', 'upstream 502', 'disk write failed', 'token expired'])}[lvl]
    lines.append('2026-12-17T10:%02d:%02d %s %s id=%d' % (i, r.randint(0, 59), lvl, msg, r.randint(1000, 9999)))
if not any(' ERROR ' in l for l in lines):
    k = r.randint(20, 27)
    lines[k] = lines[k].split(' ', 1)[0] + ' ERROR db timeout id=%d' % r.randint(1000, 9999)
open('/srv/app/logs/app.log', 'w').write('\n'.join(lines) + '\n')
open('/srv/app/logs/access.log', 'w').write('GET /health 200\n' * 50)
PY
''' + MCP_RESET

# ---- 실습 1: 셸에서 MCP 메시지 직접 보내기
S1 = setup(conf([]), MAKE_LOGS, files={f'{L}/ops_mcp.py': OPS_MCP})
LIST_NO_META = '{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}'
b.nt('MCP 서버에 메시지를 직접 보내 보기',
     '`/srv/lab/ops_mcp.py` 는 운영 로그를 읽는 MCP 서버입니다(stdio, MCP 2026-07-28 개정판의 일부). 표준 입력으로 한 줄에 JSON-RPC 메시지 하나를 받고, 표준 출력에 한 줄씩 답합니다.\n\n'
     '1. `_meta` 없이 도구 목록을 달라고 해 보세요: `echo \'' + LIST_NO_META + '\' | python3 /srv/lab/ops_mcp.py` → `-32602` 오류.\n'
     '2. `params._meta` 에 `' + MCP_META + '` 를 넣어 다시 보내 도구 목록(`result.tools`)을 보세요.\n'
     '3. `tools/call` 로 `read_log` 를 `{"name": "app.log", "lines": 3}` 로 불러, 결과의 첫 글(`result.content[0].text`)을 그대로 `/srv/lab/answer.txt` 에 저장하세요.\n\n'
     '도움말: 메시지 여러 줄을 한 번에 보내도 됩니다(`printf \'%s\\n\' "$m1" "$m2" | python3 …`). 응답에서 값 꺼내기: `jq -r \'select(.id == 2) | .result.content[0].text\'`. '
     'jq 로 메시지 만들기: `jq -nc --argjson meta \'' + MCP_META + '\' \'{jsonrpc: "2.0", id: 1, method: "tools/list", params: {_meta: $meta}}\'`.',
     '세 줄짜리 글에는 줄바꿈이 들어 있습니다. jq -r 로 꺼내면 줄바꿈이 그대로 나옵니다. 끝 줄바꿈 하나는 상관없습니다.',
     r'''cd /srv/lab
echo '{"jsonrpc": "2.0", "id": 1, "method": "tools/list"}' | python3 ops_mcp.py        # -32602 missing required _meta
META='{"io.modelcontextprotocol/protocolVersion": "2026-07-28", "io.modelcontextprotocol/clientCapabilities": {}}'
m1=$(jq -nc --argjson meta "$META" '{jsonrpc: "2.0", id: 1, method: "tools/list", params: {_meta: $meta}}')
m2=$(jq -nc --argjson meta "$META" '{jsonrpc: "2.0", id: 2, method: "tools/call", params: {name: "read_log", arguments: {name: "app.log", lines: 3}, _meta: $meta}}')
printf '%s\n' "$m1" "$m2" | python3 ops_mcp.py > /tmp/out.jsonl
jq -c 'select(.id == 1) | [.result.tools[].name]' /tmp/out.jsonl
jq -r 'select(.id == 2) | .result.content[0].text' /tmp/out.jsonl > answer.txt
cat answer.txt

# MCP 는 결국 JSON-RPC 줄 주고받기다. 2026-07-28 개정판은 연결에 상태가 없어 요청마다 _meta(버전·능력)를 싣는다''',
     S1,
     [chk('answer.txt 가 app.log 의 마지막 3줄이다', f'[ "$(cat {L}/answer.txt)" = "$(tail -n 3 /srv/app/logs/app.log)" ]'),
      chk('_meta 를 붙여 tools/list 와 tools/call 을 보냈다', mcp_logq('any(.[]; .method == "tools/list" and .ok == true) and any(.[]; .method == "tools/call" and .tool == "read_log" and .args.lines == 3 and .ok == true)'))])

# ---- 실습 2: LLM 에이전트에 MCP 도구 잇기
RULES2 = [{'if': {'last': 'user', 'match': '에러|오류', 'tools': ['read_log']}, 'call': [{'name': 'read_log', 'arguments': {'name': 'app.log', 'lines': 30}}]},
          {'if': {'last': 'tool', 'match': r'(?s).*(\d{4}-\d\d-\d\dT[\d:]+ ERROR [^\n]*)'}, 'say': '가장 최근 오류는 "{1}" 입니다.'},
          {'if': {'last': 'tool'}, 'say': '도구 결과에서 오류를 찾지 못했습니다.'}]
AGENT = '''import json, sys
sys.path.insert(0, '/opt/etude-ai')
from mini_mcp import StdioClient
from openai import OpenAI

mcp = StdioClient(["python3", "/srv/lab/ops_mcp.py"])
client = OpenAI()


def to_openai(tool):
    """MCP 도구 정의(name, description, inputSchema)를 OpenAI tools 항목으로 바꾼다."""
    # TODO 1: {"type": "function", "function": {"name": ..., "description": ..., "parameters": inputSchema}} 를 돌려준다
    return None


tools = [to_openai(t) for t in mcp.list_tools()]
messages = [{"role": "user", "content": sys.argv[1]}]
for step in range(5):
    msg = client.chat.completions.create(model="etude-mini", messages=messages, tools=tools).choices[0].message
    if not msg.tool_calls:
        print(msg.content)
        break
    messages.append(msg)
    for call in msg.tool_calls:
        # TODO 2: mcp.call_tool(이름, 인자 객체) 로 MCP 서버에서 실행하고,
        #         결과 content 의 text 들을 이어 붙인 글을 tool 메시지로 붙인다(isError 면 앞에 "ERROR: " 를 붙인다)
        text = ""
        messages.append({"role": "tool", "tool_call_id": call.id, "content": text})
mcp.close()
'''
EXPECT2 = r'''import re
lines = open('/srv/app/logs/app.log').read().splitlines()[-30:]
err = [l for l in lines if ' ERROR ' in l]
print('가장 최근 오류는 "%s" 입니다.' % err[-1] if err else '도구 결과에서 오류를 찾지 못했습니다.')
'''
S2 = setup(conf(RULES2), MAKE_LOGS + '\n' + put('/var/tmp/.lab_ref.py', EXPECT2), files={f'{L}/ops_mcp.py': OPS_MCP, f'{L}/agent.py': AGENT})
RUN2 = f'[ "$(cd {L} && timeout 30 python3 agent.py "최근 에러 알려 줘" 2>/dev/null)" = "$(python3 /var/tmp/.lab_ref.py)" ]'
b.nt('LLM 에이전트가 MCP 서버의 도구를 쓰게 잇기',
     SERVER + '\n\n'
     '`/srv/lab/agent.py` 는 MCP 클라이언트이자 LLM 앱입니다. `ops_mcp.py` 를 띄워 도구 목록을 받고(`mcp.list_tools()`), 모델이 고른 도구를 MCP 로 부릅니다(`mcp.call_tool(이름, 인자)`). 두 `TODO` 를 채우세요.\n\n'
     '1. `to_openai(tool)`: MCP 도구 정의를 OpenAI `tools` 항목 꼴로 바꿉니다. MCP 의 `inputSchema` 가 OpenAI 의 `parameters` 자리에 그대로 들어갑니다.\n'
     '2. 모델의 호출마다 `mcp.call_tool(call.function.name, json.loads(call.function.arguments))` 로 실행하고, 결과의 `content` 가운데 `type` 이 `text` 인 것들의 `text` 를 이어 붙여 tool 메시지로 돌려줍니다. 결과의 `isError` 가 참이면 글 앞에 `ERROR: ` 를 붙입니다.\n\n'
     '고친 뒤 `python3 /srv/lab/agent.py "최근 에러 알려 줘"` 가 app.log 의 가장 최근 ERROR 줄을 답해야 합니다.',
     'MCP 결과 꼴: {"content": [{"type": "text", "text": "..."}], "isError": false}. "".join(c["text"] for c in r["content"] if c["type"] == "text").',
     r'''python3 - <<'EOF'
p = '/srv/lab/agent.py'
s = open(p).read()
s = s.replace("""    return None
""", """    return {"type": "function", "function": {"name": tool["name"], "description": tool.get("description", ""), "parameters": tool["inputSchema"]}}
""")
s = s.replace("""        text = ""
""", """        r = mcp.call_tool(call.function.name, json.loads(call.function.arguments))
        text = "".join(c["text"] for c in r["content"] if c["type"] == "text")
        if r.get("isError"):
            text = "ERROR: " + text
""")
open(p, 'w').write(s)
EOF
python3 /srv/lab/agent.py "최근 에러 알려 줘"

# 앱은 MCP 서버와 LLM 사이의 다리다: 도구 목록 꼴 바꾸기, 호출 넘기기, 결과 돌려주기. 도구 코드는 서버에만 있다''',
     S2,
     [chk('가장 최근 ERROR 줄을 답한다', RUN2),
      chk('도구를 MCP 서버로 불렀다', f'{MCP_RESET} && ' + RUN2 + ' && ' + mcp_logq('any(.[]; .method == "tools/call" and .tool == "read_log" and .ok == true and .client == "etude-lab-client")'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    8: '''# MCP 의 inputSchema 가 LLM 쪽에서는 parameters 다
```edit /srv/lab/agent.py
     # TODO 1: {"type": "function", "function": {"name": ..., "description": ..., "parameters": inputSchema}} 를 돌려준다
-    return None
+    return {"type": "function", "function": {"name": tool["name"], "description": tool.get("description", ""), "parameters": tool["inputSchema"]}}
 
```

# 서버에 도구를 부르고, 받은 content 가운데 글만 이어 붙인다
```edit /srv/lab/agent.py
         #         결과 content 의 text 들을 이어 붙인 글을 tool 메시지로 붙인다(isError 면 앞에 "ERROR: " 를 붙인다)
-        text = ""
+        r = mcp.call_tool(call.function.name, json.loads(call.function.arguments))
+        text = "".join(c["text"] for c in r["content"] if c["type"] == "text")
+        if r.get("isError"):
+            text = "ERROR: " + text
         messages.append({"role": "tool", "tool_call_id": call.id, "content": text})
```

python3 /srv/lab/agent.py "최근 에러 알려 줘"

# 앱은 MCP 서버와 LLM 사이의 다리다: 도구 목록 꼴 바꾸기, 호출 넘기기, 결과 돌려주기. 도구 코드는 서버에만 있다''',
})
