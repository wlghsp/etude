import sys, os, json; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import L, LOG, SERVER, TOOL_DOCS, put, conf, setup, logq
import importlib.util
_spec = importlib.util.spec_from_file_location('set1560', os.path.join(os.path.dirname(__file__), 'set1560.py'))
# 1560 의 도구 코드·파일 만들기를 그대로 쓴다(같은 정보를 두 곳에 두지 않는다)
_m = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_m)
TOOLS_PY, MAKE_FILES, FINAL, AGENT_DOCS = _m.TOOLS_PY, _m.MAKE_FILES, _m.FINAL, _m.AGENT_DOCS
# 세트 1561: AI 단원 165(에이전트) 실습 2. 실습만 3개.
# 근거: 명세 docs/specs/spec_ai_category.md. 1560 퀴즈의 "지우기 같은 도구는 사람 확인", "반복 한도" 와 운영에 필요한 실행 기록을 손으로 다룬다.
# 샌드박스 linux-ai. 도구는 실습 컨테이너의 진짜 파일을 읽고 지운다(/srv/app 아래, 실습용 파일).
# 겹침: 1553 실습 3(단계 수 한도)과 달리 여기서는 "같은 호출이 되풀이됨" 을 알아채 일찍 멈춘다.

b = SetBuilder(1561, '에이전트 2 (실습): 지우기 전 사람 확인, 실행 기록, 같은 호출 반복 멈추기',
               '도구를 쓰는 에이전트를 운영에 붙일 때 꼭 넣는 세 가지를 만듭니다. 파일을 지우는 도구 앞에 사람의 확인을 넣고 거절하면 그 사실을 모델에게 알리고, '
               '단계마다 어떤 도구를 어떤 인자로 불렀고 성공했는지 실행 기록(trace)을 남기고, 끝나지 않는 작업을 계속 확인하는 반복을 알아채 일찍 멈춥니다.',
               'linux-ai', 'AI', 165, 61, '🕵️', AGENT_DOCS, 1561)
b.use_case = '운영 에이전트가 "허락 없이 지웠다, 무엇을 했는지 모른다, 같은 확인만 하며 돈을 썼다" 가 되지 않게 확인·기록·멈춤 장치를 직접 넣을 수 있어요.'

BASE = TOOLS_PY + '''
import sys
from openai import OpenAI

MAX_STEPS = 20
client = OpenAI()
messages = [{"role": "system", "content": "너는 리눅스 운영 도우미다. 도구로 확인한 사실만 말한다."},
            {"role": "user", "content": sys.argv[1]}]
'''
REF_BIG = r'''import os
fs = []
for root, _, names in os.walk('/srv/app/logs'):
    fs += [(os.path.getsize(os.path.join(root, n)), os.path.join(root, n)) for n in names]
print(max(fs)[1])
'''

# ---- 실습 1: 지우기 전 사람 확인
DEL_TOOL = '''
TOOLS.append({"type": "function", "function": {"name": "delete_file", "description": "파일 하나를 지운다",
              "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}})


def delete_file(path):
    os.remove(path)
    return {"deleted": path}


FUNCS["delete_file"] = delete_file
'''
LOOP1 = '''
for step in range(MAX_STEPS):
    msg = client.chat.completions.create(model="etude-mini", messages=messages, tools=TOOLS).choices[0].message
    if not msg.tool_calls:
        print(msg.content)
        break
    messages.append(msg)
    for call in msg.tool_calls:
        name, args = call.function.name, json.loads(call.function.arguments)
        # TODO: name 이 "delete_file" 이면 실행하기 전에 표준 오류로 "<경로> 를 지울까요? [y/N]" 을 묻고 한 줄을 읽는다.
        #       y 가 아니면 지우지 말고 결과를 {"error": "사용자가 거절했다"} 로 돌려준다.
        result = FUNCS[name](**args)
        messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result, ensure_ascii=False)})
else:
    print("단계 한도에 닿아 멈춤")
'''
RULES1 = [{'if': {'last': 'user', 'match': '정리', 'tools': ['big_files']}, 'call': [{'name': 'big_files', 'arguments': {'path': '/srv/app/logs'}}]},
          {'if': {'last': 'tool', 'match': '"files"', 'tools': ['delete_file']}, 'call': [{'name': 'delete_file', 'arguments': {'path': '{tool.files.0.path}'}}]},
          {'if': {'last': 'tool', 'match': '거절'}, 'say': '알겠습니다. 파일을 지우지 않았습니다.'},
          {'if': {'last': 'tool', 'match': '"deleted"'}, 'say': '{tool.deleted} 를 지웠습니다.'}]
S1 = setup(conf(RULES1), MAKE_FILES + put('/var/tmp/.lab_big.py', REF_BIG), files={f'{L}/agent.py': BASE + DEL_TOOL + LOOP1})
ASK = 'f=$(python3 /var/tmp/.lab_big.py); out=$(cd {L} && echo {a} | timeout 30 python3 agent.py "로그 좀 정리해 줘" 2>/dev/null); '
b.nt('지우기 전에 사람에게 묻기',
     SERVER + '\n\n'
     '`python3 /srv/lab/agent.py "로그 좀 정리해 줘"` 는 큰 로그 파일을 찾아 `delete_file` 도구로 **묻지 않고 바로 지웁니다**(실습용 `/srv/app/logs` 의 파일입니다. 지워지면 이 문제를 다시 시작하면 됩니다).\n\n'
     '`TODO` 를 채워, `delete_file` 을 실행하기 **전에** 표준 오류로 `<경로> 를 지울까요? [y/N]` 을 묻고 한 줄을 읽어, `y` 일 때만 지우게 하세요. 거절하면 지우지 말고 `{"error": "사용자가 거절했다"}` 를 tool 결과로 돌려줍니다. '
     '그러면 모델이 지우지 않았다고 답합니다. 채점은 `echo n | python3 agent.py …` 와 `echo y | …` 로 해 봅니다.\n\n'
     '파이썬 도움말: `print("…", file=sys.stderr)` 로 묻고 `sys.stdin.readline().strip()` 으로 한 줄 읽기. `if 조건: … else: …`.',
     '묻는 글을 표준 오류로 내야 답(표준 출력)과 섞이지 않습니다. 거절해도 tool 메시지는 꼭 붙입니다.',
     r'''python3 - <<'EOF'
p = '/srv/lab/agent.py'
s = open(p).read()
s = s.replace("""        result = FUNCS[name](**args)
""", """        if name == "delete_file":
            print(f"{args['path']} 를 지울까요? [y/N]", file=sys.stderr)
            if sys.stdin.readline().strip() != "y":
                result = {"error": "사용자가 거절했다"}
            else:
                result = FUNCS[name](**args)
        else:
            result = FUNCS[name](**args)
""")
open(p, 'w').write(s)
EOF
echo n | python3 /srv/lab/agent.py "로그 좀 정리해 줘"
echo y | python3 /srv/lab/agent.py "로그 좀 정리해 줘"

# 되돌릴 수 없는 도구는 코드가 실행 전에 사람에게 묻는다. 거절도 모델에게 결과로 알려야 다음 답이 맞는다''',
     S1,
     [chk('n 이면 지우지 않고 그렇게 답한다', ASK.format(L=L, a='n') + '[ -f "$f" ] && echo "$out" | grep -qF "지우지 않았습니다"'),
      chk('y 이면 가장 큰 로그를 지우고 그렇게 답한다', 'f=$(python3 /var/tmp/.lab_big.py); sz=$(stat -c %s "$f"); ' + ASK.format(L=L, a='y')
          + 'ok=1; [ ! -e "$f" ] && echo "$out" | grep -qF "$f 를 지웠습니다" && ok=0; truncate -s "$sz" "$f"; exit $ok')])  # 다시 채점해도 같게 지운 파일을 되살린다

# ---- 실습 2: 실행 기록 남기기
RULES2 = [{'if': {'last': 'user', 'match': '로그', 'tools': ['big_files']}, 'call': [{'name': 'big_files', 'arguments': {'path': '/srv/app/log'}}]},
          {'if': {'last': 'tool', 'match': '"error"', 'tools': ['disk_usage']}, 'call': [{'name': 'disk_usage', 'arguments': {'path': '/srv/app'}}]},
          {'if': {'last': 'tool', 'match': '"used_mb"', 'tools': ['big_files']}, 'call': [{'name': 'big_files', 'arguments': {'path': '/srv/app/logs'}}]},
          {'if': {'last': 'tool', 'match': '"files"'}, 'say': FINAL}]
LOOP2 = '''
TRACE = '/srv/lab/trace.jsonl'
open(TRACE, 'w').close()
for step in range(1, MAX_STEPS + 1):
    msg = client.chat.completions.create(model="etude-mini", messages=messages, tools=TOOLS).choices[0].message
    if not msg.tool_calls:
        print(msg.content)
        break
    messages.append(msg)
    for call in msg.tool_calls:
        name, args = call.function.name, json.loads(call.function.arguments)
        try:
            result = FUNCS[name](**args)
        except Exception as e:
            result = {"error": str(e)}
        # TODO: TRACE 에 한 줄 더한다: {"step": step, "tool": name, "args": args, "ok": 오류가 없었으면 true}
        messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result, ensure_ascii=False)})
else:
    print("단계 한도에 닿아 멈춤")
'''
EXP_TRACE = [{'step': 1, 'tool': 'big_files', 'args': {'path': '/srv/app/log'}, 'ok': False},
             {'step': 2, 'tool': 'disk_usage', 'args': {'path': '/srv/app'}, 'ok': True},
             {'step': 3, 'tool': 'big_files', 'args': {'path': '/srv/app/logs'}, 'ok': True}]
S2 = setup(conf(RULES2), MAKE_FILES + put('/var/tmp/.lab_trace', json.dumps(EXP_TRACE)), files={f'{L}/agent.py': BASE + LOOP2})
b.nt('에이전트가 한 일을 실행 기록으로 남기기',
     SERVER + '\n\n'
     '`python3 /srv/lab/agent.py "로그가 너무 큰 것 같아"` 는 답은 잘 내지만, 그 사이에 어떤 도구를 몇 번째에, 어떤 인자로 불렀고 실패했는지는 어디에도 남지 않습니다. 장애가 나면 "에이전트가 무엇을 했는지" 부터 알아야 합니다.\n\n'
     '`TODO` 를 채워 도구를 부를 때마다 `/srv/lab/trace.jsonl` 에 한 줄씩 남기세요: `{"step": 단계 번호(1부터), "tool": 도구 이름, "args": 인자 객체, "ok": 오류 없이 끝났으면 true}`. '
     '돌린 뒤 `jq -c . /srv/lab/trace.jsonl` 로 보면 모델이 경로를 틀렸다가(ok false) 위 폴더 크기를 보고 고쳐 간 과정이 보여야 합니다.\n\n'
     '파이썬 도움말: `with open(TRACE, "a") as f: f.write(json.dumps({...}, ensure_ascii=False) + "\\n")`, `"error" not in result` 은 오류가 없는지.',
     'args 는 JSON 글이 아니라 json.loads 로 읽은 객체(사전)를 그대로 넣습니다. ok 는 결과에 error 키가 없는지로 정합니다.',
     r'''python3 - <<'EOF'
p = '/srv/lab/agent.py'
s = open(p).read()
s = s.replace("""        # TODO: TRACE 에 한 줄 더한다: {"step": step, "tool": name, "args": args, "ok": 오류가 없었으면 true}
""", """        # TODO: TRACE 에 한 줄 더한다: {"step": step, "tool": name, "args": args, "ok": 오류가 없었으면 true}
        with open(TRACE, "a") as f:
            f.write(json.dumps({"step": step, "tool": name, "args": args, "ok": "error" not in result}, ensure_ascii=False) + "\\n")
""")
open(p, 'w').write(s)
EOF
python3 /srv/lab/agent.py "로그가 너무 큰 것 같아"
jq -c . /srv/lab/trace.jsonl

# 실행 기록(trace)은 에이전트 디버깅·감사의 출발점이다. 실제로는 걸린 시간·토큰 수도 함께 남긴다''',
     S2,
     [chk('실행 기록이 단계·도구·인자·성공 여부를 순서대로 담는다',
          f'rm -f {L}/trace.jsonl && (cd {L} && timeout 30 python3 agent.py "로그가 너무 큰 것 같아" >/dev/null 2>&1); jq -se --slurpfile e /var/tmp/.lab_trace \'. == $e[0]\' {L}/trace.jsonl >/dev/null')])

# ---- 실습 3: 같은 호출 반복을 알아채 멈추기
JOB_TOOL = '''
TOOLS.append({"type": "function", "function": {"name": "check_job", "description": "배치 작업 상태",
              "parameters": {"type": "object", "properties": {"job_id": {"type": "string"}}, "required": ["job_id"]}}})


def check_job(job_id):
    return {"job_id": job_id, "status": "pending"}     # 이 작업은 멈춰 있어 끝나지 않는다


FUNCS["check_job"] = check_job
'''
LOOP3 = '''
seen = []          # 지금까지 부른 (이름, 인자 글) 목록
for step in range(MAX_STEPS):
    msg = client.chat.completions.create(model="etude-mini", messages=messages, tools=TOOLS).choices[0].message
    if not msg.tool_calls:
        print(msg.content)
        break
    messages.append(msg)
    for call in msg.tool_calls:
        name, args = call.function.name, json.loads(call.function.arguments)
        # TODO: 같은 이름·같은 인자의 호출이 이번으로 세 번째이면 실행하지 말고
        #       "같은 호출이 3번 반복되어 멈춤: <이름>" 을 찍고 sys.exit(2) 로 끝낸다
        result = FUNCS[name](**args)
        messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result, ensure_ascii=False)})
else:
    print("단계 한도에 닿아 멈춤")
'''
RULES3 = [{'if': {'last': 'user', 'match': '배치', 'tools': ['check_job']}, 'call': [{'name': 'check_job', 'arguments': {'job_id': 'nightly-42'}}]},
          {'if': {'last': 'tool', 'match': '"pending"', 'tools': ['check_job']}, 'call': [{'name': 'check_job', 'arguments': {'job_id': '{tool.job_id}'}}]}]
S3 = setup(conf(RULES3), files={f'{L}/agent.py': BASE + JOB_TOOL + LOOP3})
b.nt('같은 호출만 되풀이할 때 일찍 멈추기',
     SERVER + '\n\n'
     '`python3 /srv/lab/agent.py "어젯밤 배치 끝났어?"` 를 돌리면 모델이 멈춰 있는 작업의 상태(`pending`)를 보고 또 `check_job` 을 부르기를 20단계 한도까지 되풀이합니다. 요청 기록(`/var/log/etude-ai/requests.jsonl`)을 보면 요청 수만큼 토큰이 쌓입니다. '
     '단계 한도는 마지막 안전장치일 뿐, 같은 일을 되풀이하는 것은 더 일찍 알아챌 수 있습니다.\n\n'
     '`TODO` 를 채워, **같은 이름·같은 인자**의 호출이 세 번째로 나오면 실행하지 않고 `같은 호출이 3번 반복되어 멈춤: check_job` 을 찍은 뒤 종료 코드 2 로 끝내게 하세요(요청은 3번이면 충분합니다).\n\n'
     '파이썬 도움말: `key = (name, call.function.arguments)`, `seen.append(key)`, `seen.count(key)` 는 목록에 그 값이 몇 번 있는지.',
     '실행하기 전에 seen 에 더하고 개수를 세면 세 번째에서 멈출 수 있습니다.',
     r'''python3 - <<'EOF'
p = '/srv/lab/agent.py'
s = open(p).read()
s = s.replace("""        result = FUNCS[name](**args)
""", """        key = (name, call.function.arguments)
        seen.append(key)
        if seen.count(key) >= 3:
            print(f"같은 호출이 3번 반복되어 멈춤: {name}")
            sys.exit(2)
        result = FUNCS[name](**args)
""")
open(p, 'w').write(s)
EOF
python3 /srv/lab/agent.py "어젯밤 배치 끝났어?"; echo "exit $?"

# 같은 호출 반복은 에이전트가 막혔다는 신호다. 일찍 멈추고 사람에게 넘기면 비용을 아낀다(실제로는 기다렸다 다시 보기 같은 도구를 주기도 한다)''',
     S3,
     [chk('세 번째 같은 호출에서 멈추고 종료 코드 2', f': > {LOG}; out=$(cd {L} && timeout 30 python3 agent.py "어젯밤 배치 끝났어?" 2>/dev/null); rc=$?; [ $rc -eq 2 ] && [ "$out" = "같은 호출이 3번 반복되어 멈춤: check_job" ]'),
      chk('요청은 3번에서 그친다', f': > {LOG}; (cd {L} && timeout 30 python3 agent.py "어젯밤 배치 끝났어?" >/dev/null 2>&1); ' + logq('(map(select(.path == "/v1/chat/completions")) | length) == 3'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 되돌릴 수 없는 delete_file 만 묻는다. y 가 아닌 답은 모두 거절이다
```edit /srv/lab/agent.py
         #       y 가 아니면 지우지 말고 결과를 {"error": "사용자가 거절했다"} 로 돌려준다.
-        result = FUNCS[name](**args)
+        if name == "delete_file":
+            print(f"{args['path']} 를 지울까요? [y/N]", file=sys.stderr)
+            if sys.stdin.readline().strip() != "y":
+                result = {"error": "사용자가 거절했다"}
+            else:
+                result = FUNCS[name](**args)
+        else:
+            result = FUNCS[name](**args)
         messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result, ensure_ascii=False)})
```

echo n | python3 /srv/lab/agent.py "로그 좀 정리해 줘"
echo y | python3 /srv/lab/agent.py "로그 좀 정리해 줘"

# 되돌릴 수 없는 도구는 코드가 실행 전에 사람에게 묻는다. 거절도 모델에게 결과로 알려야 다음 답이 맞는다''',
    2: '''# 도구를 부를 때마다 한 줄씩 덧붙인다. 파일을 "a" 로 열어야 앞의 기록이 남는다
```edit /srv/lab/agent.py
         # TODO: TRACE 에 한 줄 더한다: {"step": step, "tool": name, "args": args, "ok": 오류가 없었으면 true}
+        with open(TRACE, "a") as f:
+            f.write(json.dumps({"step": step, "tool": name, "args": args, "ok": "error" not in result}, ensure_ascii=False) + "\\n")
         messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result, ensure_ascii=False)})
```

python3 /srv/lab/agent.py "로그가 너무 큰 것 같아"
jq -c . /srv/lab/trace.jsonl

# 실행 기록(trace)은 에이전트 디버깅·감사의 출발점이다. 실제로는 걸린 시간·토큰 수도 함께 남긴다''',
    3: '''# 이름과 인자가 모두 같아야 같은 호출이다. 세 번째면 실행하기 전에 멈춘다
```edit /srv/lab/agent.py
         #       "같은 호출이 3번 반복되어 멈춤: <이름>" 을 찍고 sys.exit(2) 로 끝낸다
+        key = (name, call.function.arguments)
+        seen.append(key)
+        if seen.count(key) >= 3:
+            print(f"같은 호출이 3번 반복되어 멈춤: {name}")
+            sys.exit(2)
         result = FUNCS[name](**args)
```

python3 /srv/lab/agent.py "어젯밤 배치 끝났어?"; echo "exit $?"

# 같은 호출 반복은 에이전트가 막혔다는 신호다. 일찍 멈추고 사람에게 넘기면 비용을 아낀다(실제로는 기다렸다 다시 보기 같은 도구를 주기도 한다)''',
})
