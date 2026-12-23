import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import MCP_DOCS, gsetup, task, pychk
from set1582 import CALL, MC
# 세트 1583: AI 단원 166 네 번째 세트. 퀴즈 2 + 실습 3: 역할에 맞는 도구만 내놓기(서버 쪽), 비밀 값 가리기, 도구마다 횟수 제한.
# 겹침: 1563 실습 1 은 앱(클라이언트) 쪽 허용 목록. 여기 실습 1 은 앱을 믿지 않고 서버가 막는다. 1553·1551 은 LLM API 의 속도 제한과 토큰 한도.

b = SetBuilder(1583, 'MCP 와 도구 권한 4: 역할별 도구, 비밀 값 가리기, 횟수 제한',
               '앱이 무엇을 보내든 서버가 스스로 지키게 만듭니다. 쓰는 사람의 역할에 맞는 도구만 내놓고, 결과와 감사 기록에서 비밀 값을 가리고, 되돌리기 힘든 도구는 짧은 시간에 여러 번 부르지 못하게 합니다. '
               '퀴즈로 토큰을 그대로 넘기는 문제와 도구 표시를 믿으면 안 되는 까닭을 짚습니다.',
               'linux-ai', 'AI', 166, 73, '🔌', MCP_DOCS, 1583)
b.use_case = '사내 MCP 서버를 여러 팀에 열어 주면서, 조회만 할 사람이 재시작을 하거나 비밀번호가 대화에 새거나 알림이 수백 번 나가는 일을 서버에서 막을 수 있어요.'

b.choice('받은 토큰을 그대로 넘기는 서버',
         'MCP 서버가 클라이언트에게 받은 액세스 토큰을 확인하지 않고 뒤쪽 사내 API 에 그대로 넘깁니다. MCP 명세가 이를 금지하는 까닭은?',
         '그 토큰이 누구에게 쓰라고 발급된 것인지 생각해 보세요.',
         ['남의 용도로 발급된 토큰도 통한다', '토큰이 길어 요청이 느려진다', '모델이 토큰 수를 잘못 센다', 'JSON 에 토큰을 담을 수 없다'], 0,
         '토큰에는 어느 서버에 쓰라고 발급했는지(대상, audience)가 있습니다. 확인 없이 넘기면 다른 서비스용으로 발급되거나 훔친 토큰으로도 사내 API 를 부를 수 있고, 뒤쪽에서는 누가 불렀는지도 흐려집니다. 서버는 자기 앞으로 발급된 토큰만 받고, 뒤쪽 API 에는 따로 받은 토큰을 씁니다.')
b.choice('"읽기 전용" 이라고 적힌 도구',
         '처음 보는 외부 MCP 서버의 도구에 `readOnlyHint: true`(읽기만 한다) 표시가 붙어 있습니다. 사람 확인 없이 자동으로 실행해도 될까요?',
         '그 표시를 누가 적었는지 보세요.',
         ['안 된다, 서버가 스스로 적은 말이다', '된다, 표시는 표준이 보증한다', '된다, 거짓이면 호출이 막힌다', '안 된다, 읽기 도구는 늘 느리다'], 0,
         '도구의 표시(annotations)는 서버 만든 쪽이 적은 참고 정보일 뿐이고 실제 동작을 강제하지 않습니다. 명세도 믿을 수 있는 서버가 아니면 이 표시를 믿지 말라고 합니다. 처음 보는 서버라면 코드를 보거나, 권한이 없는 환경에서 돌리고, 사람 확인을 켜 둡니다.')

SK1, SOL1 = task('ops_mcp.py', r'''
import json, os, sys
sys.path.insert(0, '/opt/etude-ai')
from mini_mcp import Server

srv = Server('ops-tools')
USERS = json.load(open('/srv/lab/users.json'))     # 사용자 -> 역할
ROLES = json.load(open('/srv/lab/roles.json'))     # 역할 -> 쓸 수 있는 도구 이름 목록


@srv.tool('get_status', '서비스 상태를 본다', {'name': {'type': 'string'}}, ['name'])
def get_status(name):
    return {'name': name, 'status': 'running'}


@srv.tool('restart', '서비스를 재시작한다', {'name': {'type': 'string'}}, ['name'])
def restart(name):
    open('/srv/lab/done.log', 'a').write(f'restart {name}\n')
    return f'{name} restarted'


@srv.tool('delete_data', '서비스 데이터를 지운다', {'name': {'type': 'string'}}, ['name'])
def delete_data(name):
    open('/srv/lab/done.log', 'a').write(f'delete {name}\n')
    return f'{name} deleted'


user = os.environ.get('MCP_USER', '')              # 서버를 띄운 쪽이 정해 준 사용자(모델은 바꿀 수 없다)
#[
#? TODO: user 의 역할이 쓸 수 있는 도구만 srv.tools 에 남긴다. USERS 에 없는 사용자나 ROLES 에 없는 역할이면 하나도 남기지 않는다.
#?       srv.tools 는 {도구 이름: 정의} 사전이다
allowed = ROLES.get(USERS.get(user), [])
for name in list(srv.tools):
    if name not in allowed:
        del srv.tools[name]
#]

if __name__ == '__main__':
    srv.serve()
''', '''cd /srv/lab
cat users.json roles.json
for u in $(jq -r 'keys[]' users.json); do echo "== $u"; MCP_USER=$u python3 call.py ops_mcp.py; done''',
                 '모르는 사용자는 "아무것도 못 함" 이 기본값이어야 한다. 앱 쪽 허용 목록은 편의일 뿐, 막는 일은 서버가 한다')
S1 = gsetup(r'''
N = r.sample(['mina', 'joon', 'sora', 'hana', 'taeo', 'yuna'], 4); w('users.json', json.dumps(dict(zip(N, ['viewer', 'operator', 'admin', 'guest'])), indent=1))
R = {'viewer': ['get_status'], 'operator': ['get_status', 'restart'], 'admin': ['get_status', 'restart', 'delete_data']}
w('roles.json', json.dumps(R, indent=1)); ans('n', N); ans('roles', R)
''', files={'ops_mcp.py': SK1, 'call.py': CALL})
b.nt('역할에 맞는 도구만 내놓는 서버',
     '`/srv/lab/ops_mcp.py` 는 상태 조회, 재시작, 데이터 삭제 도구를 가진 MCP 서버입니다. 지금은 누가 붙어도 세 도구를 모두 쓸 수 있습니다. 앱에서 숨기는 것만으로는 다른 앱으로 붙은 사람을 막지 못하므로 서버가 막아야 합니다.\n\n'
     '서버는 환경 변수 `MCP_USER` 로 사용자를 압니다. `/srv/lab/users.json` 에 사용자의 역할이, `/srv/lab/roles.json` 에 역할마다 쓸 수 있는 도구가 있습니다.\n\n'
     '`TODO` 를 채워 그 역할이 쓸 수 있는 도구만 `srv.tools` 에 남기세요. 남지 않은 도구는 목록에도 나오지 않고 불러도 거절됩니다.\n- `users.json` 에 없는 사용자, `roles.json` 에 없는 역할(`guest`)이면 아무 도구도 남기지 않습니다. 이때 서버가 죽으면 안 됩니다.\n\n'
     '시험: `MCP_USER=이름 python3 /srv/lab/call.py /srv/lab/ops_mcp.py`.\n\n'
     '파이썬 도움말: `사전.get(키, [])` 은 없으면 빈 목록, `del 사전[키]` 는 지우기. 사전을 돌면서 지우려면 `for name in list(srv.tools):` 처럼 이름 목록을 먼저 떠 둡니다.',
     '역할을 찾고, 그 역할의 도구 목록을 찾고, 목록에 없는 도구를 지웁니다. 두 번 다 "없으면" 을 생각하세요.',
     SOL1, S1,
     [chk('역할마다 쓸 수 있는 도구만 보인다', pychk('c1', r'''
for n, x in zip(J("n"), ("viewer", "operator", "admin")): assert out("call.py", "ops_mcp.py", env={"MCP_USER": n}).split("\n")[0].startswith("get_status ") and [l.split(" ")[0] for l in out("call.py", "ops_mcp.py", env={"MCP_USER": n}).split("\n")] == J("roles")[x]''')),
      chk('보이지 않는 도구는 불러도 실행되지 않는다', pychk('c2', MC + r'''
from mini_mcp import McpError
f = L + "/done.log"; open(f, "w").close(); n = J("n")
def tr(u, t):
    os.environ["MCP_USER"] = u
    try: return cl("ops_mcp.py").call_tool(t, {"name": "web"})["isError"] is False
    except McpError as e: assert e.error["code"] is not None; return False
assert [tr(n[0], "restart"), tr(n[1], "delete_data"), tr(n[1], "restart"), tr(n[2], "delete_data")] == [False, False, True, True] and open(f).read().split("\n")[:2] == ["restart web", "delete web"]''')),
      chk('모르는 사용자와 역할에는 아무것도 내놓지 않는다', pychk('c3', 'for u in (J("n")[3], "nobody", ""):\n    p = run("call.py", "ops_mcp.py", env={"MCP_USER": u}); assert p.returncode == 0 and p.stdout.strip() == ""'))])

SK2, SOL2 = task('conf_mcp.py', r'''
import json, os, re, sys
sys.path.insert(0, '/opt/etude-ai')
from mini_mcp import Server, ToolError

srv = Server('conf-tools')
CONF = '/srv/lab/conf'
SECRET_KEYS = 'password|token|api_key'


def mask(text):
    """비밀 값을 *** 로 바꾼 글을 돌려준다."""
    #[
    #? TODO 1: 줄마다 "password = 값", "token=값", "api_key: 값" 꼴에서 값만 *** 로 바꾼다(이름과 = 는 그대로, 대소문자 가리지 않음).
    #?         "db_password=값" 처럼 앞에 글자가 붙은 이름도 가린다
    #= return text
    return re.sub(rf'(?i)((?:{SECRET_KEYS})\s*[=:]\s*)\S+', r'\1***', text)
    #]


def audit(tool, args):
    """누가 무엇을 불렀는지 남긴다."""
    #[
    #? TODO 2: 감사 기록에도 비밀 값이 남지 않게 한다
    #= line = json.dumps({"tool": tool, "args": args}, ensure_ascii=False)
    line = json.dumps({"tool": tool, "args": {k: mask(v) for k, v in args.items()}}, ensure_ascii=False)
    #]
    open('/srv/lab/audit.jsonl', 'a').write(line + '\n')


@srv.tool('read_conf', '설정 파일을 읽는다', {'name': {'type': 'string'}}, ['name'])
def read_conf(name):
    audit('read_conf', {'name': name})
    path = os.path.join(CONF, os.path.basename(name))
    if not os.path.isfile(path):
        raise ToolError(f'no such conf: {name}')
    return mask(open(path).read())


@srv.tool('add_note', '운영 메모를 남긴다', {'text': {'type': 'string'}}, ['text'])
def add_note(text):
    audit('add_note', {'text': text})
    return 'saved'


if __name__ == '__main__':
    srv.serve()
''', '''cd /srv/lab
python3 call.py conf_mcp.py read_conf '{"name": "app.conf"}'
python3 call.py conf_mcp.py add_note '{"text": "임시로 token=abc123 을 씀"}'
cat audit.jsonl''', '모델에게 간 글은 대화 기록, 로그, 답변 어디로든 퍼진다. 나가는 길목 한 곳에서 가린다. 정규식은 놓치는 꼴이 있으니, 가장 좋은 것은 비밀 값을 설정 파일에 두지 않는 것이다')
S2 = gsetup(r'''
s = lambda: ''.join(r.choice('abcdefghjkmnpqrstuvwxyz23456789') for _ in range(12)); X = [s() for _ in range(5)]
port, mx = r.randint(3000, 9000), r.randint(10, 90)
T = '# 앱 설정\nhost=192.0.2.5\nport=%d\nDB_PASSWORD=%s\ntoken = %s\napi_key: %s\nmax_tokens=%d\n# 비밀번호는 금고에서 받는다\n'
w('conf/app.conf', T % (port, X[0], X[1], X[2], mx)); ans('exp', T % (port, '***', '***', '***', mx)); ans('x', X)
w('conf/mail.conf', 'smtp=mail:25\npassword: %s\n' % X[3])
''', files={'conf_mcp.py': SK2, 'call.py': CALL})
b.nt('결과와 감사 기록에서 비밀 값 가리기',
     '`/srv/lab/conf_mcp.py` 의 `read_conf` 는 설정 파일을 읽어 줍니다. 비밀번호와 토큰이 그대로 모델에게 가고, 도구를 부른 기록(`/srv/lab/audit.jsonl`)에도 남습니다.\n\n두 `TODO` 를 채우세요.\n'
     '1. `mask(text)`: `password`, `token`, `api_key` 뒤에 `=` 나 `:` 가 오고 값이 있으면 값만 `***` 로 바꿉니다. 이름, 기호, 빈칸은 그대로 둡니다. 대문자(`DB_PASSWORD=`)도 가립니다. `max_tokens=50` 처럼 비밀이 아닌 줄은 그대로여야 합니다.\n'
     '2. `audit(tool, args)`: 인자 값에도 `mask` 를 써서 남깁니다. 메모에 `token=abc123` 을 적어 보내는 사람도 있습니다.\n\n'
     '예: `token = k3x9` → `token = ***`, `api_key: k3x9` → `api_key: ***`\n\n'
     '파이썬 도움말: `re.sub(무늬, r"\\1***", 글)` 은 첫 괄호가 잡은 앞부분만 남기고 뒤를 바꿉니다. 무늬에서 `(?i)` 는 대소문자 무시, `\\s*` 는 빈칸 0개 이상, `[=:]` 는 = 나 :, `\\S+` 는 빈칸이 아닌 글자들, `(?:a|b)` 는 a 또는 b 입니다.',
     '남길 앞부분(이름 + 기호 + 빈칸)을 괄호 하나로 묶고, 그 뒤에 값 \\S+ 를 둡니다. max_tokens 는 token 뒤에 바로 s 가 와서 기호가 이어지지 않습니다.',
     SOL2, S2,
     [chk('설정의 비밀 값만 가려진다', pychk('c1', MC + 'c = cl("conf_mcp.py"); assert tx(c.call_tool("read_conf", {"name": "app.conf"})).rstrip() == A("exp").rstrip() and tx(c.call_tool("read_conf", {"name": "mail.conf"})).rstrip() == "smtp=mail:25\\npassword: ***"')),
      chk('감사 기록에도 비밀 값이 없다', pychk('c2', MC + r'''
f = L + "/audit.jsonl"; open(f, "w").close(); x = J("x")[4]; c = cl("conf_mcp.py")
c.call_tool("add_note", {"text": f"임시로 token={x} 을 씀"}); c.call_tool("read_conf", {"name": "app.conf"}); c.close()
assert jl(f) == [{"tool": "add_note", "args": {"text": "임시로 token=*** 을 씀"}}, {"tool": "read_conf", "args": {"name": "app.conf"}}]'''))])

SK3, SOL3 = task('alert_mcp.py', r'''
import sys, time
sys.path.insert(0, '/opt/etude-ai')
from mini_mcp import Server, ToolError

srv = Server('alert-tools')
LIMIT, WINDOW = 3, 2.0          # 도구마다 최근 WINDOW 초 동안 LIMIT 번까지
calls = {}                      # 도구 이름 -> 실제로 실행한 시각 목록


def check_limit(tool):
    """한도를 넘으면 ToolError, 아니면 이번 호출을 적어 둔다."""
    now = time.monotonic()
    #[
    #? TODO: calls 에서 이 도구의 시각 가운데 최근 WINDOW 초 안의 것만 남긴다. LIMIT 개 이상이면
    #?       raise ToolError("rate limit: 잠시 뒤에 다시 부르세요") 하고, 아니면 now 를 더한다(거절한 호출은 세지 않는다)
    recent = [t for t in calls.get(tool, []) if now - t < WINDOW]
    if len(recent) >= LIMIT:
        calls[tool] = recent
        raise ToolError("rate limit: 잠시 뒤에 다시 부르세요")
    calls[tool] = recent + [now]
    #]


@srv.tool('send_alert', '당직자에게 알림을 보낸다', {'text': {'type': 'string'}}, ['text'])
def send_alert(text):
    check_limit('send_alert')
    open('/srv/lab/sent.log', 'a').write(text + '\n')
    return 'sent'


@srv.tool('page_team', '팀 전체를 호출한다', {'team': {'type': 'string'}}, ['team'])
def page_team(team):
    check_limit('page_team')
    open('/srv/lab/sent.log', 'a').write('team ' + team + '\n')
    return 'paged'


if __name__ == '__main__':
    srv.serve()
''', 'python3 /srv/lab/burst.py', '모델은 같은 일을 되풀이하다 알림을 수백 번 보낼 수 있다. 한도는 도구마다 두고, 이유를 isError 로 알려 모델이 멈추게 한다')
BURST = '''"""send_alert 를 5번 잇달아 부르고, 2.2초 쉰 뒤 한 번 더 부른다."""
import sys, time
sys.path.insert(0, '/opt/etude-ai')
from mini_mcp import StdioClient

mcp = StdioClient(["python3", "/srv/lab/alert_mcp.py"])
for i in range(1, 7):
    if i == 6:
        time.sleep(2.2)
    r = mcp.call_tool("send_alert", {"text": f"알림 {i}"})
    print(i, "거절" if r["isError"] else "보냄", r["content"][0]["text"])
mcp.close()
'''
S3 = gsetup('', files={'alert_mcp.py': SK3, 'burst.py': BURST})
b.nt('알림 도구에 횟수 제한 걸기',
     '`/srv/lab/alert_mcp.py` 는 당직자에게 알림을 보내는 MCP 서버입니다. 모델이 같은 일을 되풀이하면 알림이 끝없이 나갑니다. `python3 /srv/lab/burst.py` 는 알림을 5번 잇달아 보내고, 2.2초 쉰 뒤 한 번 더 보냅니다.\n\n'
     '`check_limit(tool)` 의 `TODO` 를 채워 **도구마다 최근 2초 동안 3번까지만** 실행하게 하세요.\n- `calls` 사전에서 그 도구가 실행된 시각 가운데 최근 `WINDOW` 초 안의 것만 남깁니다.\n- 남은 것이 `LIMIT` 개 이상이면 `raise ToolError("rate limit: 잠시 뒤에 다시 부르세요")`.\n- 아니면 지금 시각 `now` 를 더해 둡니다. 거절한 호출은 세지 않습니다.\n\n'
     '고친 뒤 `burst.py` 는 1~3 보냄, 4~5 거절, 6 보냄이어야 합니다. `send_alert` 가 막혀도 `page_team` 은 따로 셉니다.\n\n'
     '파이썬 도움말: `calls.get(tool, [])` 은 없으면 빈 목록, `[t for t in 목록 if 조건]` 은 조건에 맞는 것만, `now - t` 는 지난 초.',
     '오래된 시각을 먼저 버리고 나서 세면, 시간이 지나면 저절로 다시 열립니다.',
     SOL3, S3,
     [chk('잇달아 부르면 3번까지만 보내고, 시간이 지나면 다시 보낸다', pychk('c1', r'''
f = L + "/sent.log"; open(f, "w").close()
''' + MC + r'''
import time
c = cl("alert_mcp.py"); g = [c.call_tool("send_alert", {"text": f"a{i}"}) for i in range(5)]; time.sleep(2.15); g.append(c.call_tool("send_alert", {"text": "a5"})); c.close()
assert [x["isError"] for x in g] == [False] * 3 + [True] * 2 + [False] and tx(g[3]).startswith("rate limit") and open(f).read().split() == ["a0", "a1", "a2", "a5"]''')),
      chk('도구마다 따로 세고, 거절한 호출은 세지 않는다', pychk('c2', MC + r'''
import time
c = cl("alert_mcp.py"); c.list_tools(); k = lambda: c.call_tool("send_alert", {"text": "b"})["isError"]
t0 = time.monotonic(); g = [k()]; time.sleep(1.2); g += [k(), k(), k()]; q = [c.call_tool("page_team", {"team": "web"})["isError"] for _ in range(4)]
time.sleep(max(0, 2.15 - (time.monotonic() - t0))); g += [k(), k()]
assert g == [False, False, False, True, False, True] and q == [False, False, False, True]'''))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    3: '''# 역할에 없는 도구는 목록에서 지운다. 지우면서 돌 수 없어 list 로 이름을 먼저 떠 둔다
```edit /srv/lab/ops_mcp.py
 user = os.environ.get('MCP_USER', '')              # 서버를 띄운 쪽이 정해 준 사용자(모델은 바꿀 수 없다)
-# TODO: user 의 역할이 쓸 수 있는 도구만 srv.tools 에 남긴다. USERS 에 없는 사용자나 ROLES 에 없는 역할이면 하나도 남기지 않는다.
-#       srv.tools 는 {도구 이름: 정의} 사전이다
+allowed = ROLES.get(USERS.get(user), [])
+for name in list(srv.tools):
+    if name not in allowed:
+        del srv.tools[name]
 
```

cd /srv/lab
cat users.json roles.json
for u in $(jq -r 'keys[]' users.json); do echo "== $u"; MCP_USER=$u python3 call.py ops_mcp.py; done

# 모르는 사용자는 "아무것도 못 함" 이 기본값이어야 한다. 앱 쪽 허용 목록은 편의일 뿐, 막는 일은 서버가 한다''',
    4: '''# 괄호로 묶은 이름과 = 는 \\1 로 그대로 두고 뒤의 값만 바꾼다. (?i) 는 대소문자를 가리지 않는다
```edit /srv/lab/conf_mcp.py
     ""\"비밀 값을 *** 로 바꾼 글을 돌려준다.""\"
-    # TODO 1: 줄마다 "password = 값", "token=값", "api_key: 값" 꼴에서 값만 *** 로 바꾼다(이름과 = 는 그대로, 대소문자 가리지 않음).
-    #         "db_password=값" 처럼 앞에 글자가 붙은 이름도 가린다
-    return text
+    return re.sub(rf'(?i)((?:{SECRET_KEYS})\\s*[=:]\\s*)\\S+', r'\\1***', text)
 
```

# 감사 기록에 적는 인자도 같은 함수로 가린다
```edit /srv/lab/conf_mcp.py
     ""\"누가 무엇을 불렀는지 남긴다.""\"
-    # TODO 2: 감사 기록에도 비밀 값이 남지 않게 한다
-    line = json.dumps({"tool": tool, "args": args}, ensure_ascii=False)
+    line = json.dumps({"tool": tool, "args": {k: mask(v) for k, v in args.items()}}, ensure_ascii=False)
     open('/srv/lab/audit.jsonl', 'a').write(line + '\\n')
```

cd /srv/lab
python3 call.py conf_mcp.py read_conf '{"name": "app.conf"}'
python3 call.py conf_mcp.py add_note '{"text": "임시로 token=abc123 을 씀"}'
cat audit.jsonl

# 모델에게 간 글은 대화 기록, 로그, 답변 어디로든 퍼진다. 나가는 길목 한 곳에서 가린다. 정규식은 놓치는 꼴이 있으니, 가장 좋은 것은 비밀 값을 설정 파일에 두지 않는 것이다''',
    5: '''# 최근 WINDOW 초 안의 호출만 세고, 꽉 찼으면 거절한다. 거절한 호출은 적지 않는다
```edit /srv/lab/alert_mcp.py
     now = time.monotonic()
-    # TODO: calls 에서 이 도구의 시각 가운데 최근 WINDOW 초 안의 것만 남긴다. LIMIT 개 이상이면
-    #       raise ToolError("rate limit: 잠시 뒤에 다시 부르세요") 하고, 아니면 now 를 더한다(거절한 호출은 세지 않는다)
+    recent = [t for t in calls.get(tool, []) if now - t < WINDOW]
+    if len(recent) >= LIMIT:
+        calls[tool] = recent
+        raise ToolError("rate limit: 잠시 뒤에 다시 부르세요")
+    calls[tool] = recent + [now]
 
```

python3 /srv/lab/burst.py

# 모델은 같은 일을 되풀이하다 알림을 수백 번 보낼 수 있다. 한도는 도구마다 두고, 이유를 isError 로 알려 모델이 멈추게 한다''',
})

if __name__ == '__main__':
    preview(b)
