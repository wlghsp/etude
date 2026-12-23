import sys, os, json; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from ai_lab import L, LOG, SERVER, TOOL_DOCS, put, conf, setup, logq
# 세트 1560: AI 단원 165(에이전트) 첫 세트. 객관식 4 + 빈칸 1 + 순서 1 + 실습 2.
# 근거: 명세 docs/specs/spec_ai_category.md. 구성원 의견 "Agent 만드는 커리큘럼·실습".
# 샌드박스 linux-ai. 에이전트 = 모델이 관찰(도구 결과)을 보고 다음 도구를 고르는 반복. 도구는 실습 컨테이너의 진짜 파일 시스템을 읽는다.
#   서버 규칙: 질문 → disk_usage, 그 결과 → big_files, 그 결과 → 가장 큰 파일을 말하는 답. 도구 오류({"error"})가 오면 경로를 고쳐 다시 부른다.
# 겹침: 1552~1553(함수 호출 한 번·여러 번, 5번 한도). 1561(실습 2)은 사람 승인, 실행 기록, 같은 호출 반복.

AGENT_DOCS = TOOL_DOCS + [{"title": "OpenAI 문서: Agents (도구를 쓰는 반복)", "url": "https://platform.openai.com/docs/guides/agents"}]
b = SetBuilder(1560, '에이전트 1: 관찰하고 다음 도구 고르기, 도구 오류 돌려주기',
               '모델이 도구 결과를 보고 다음에 무엇을 할지 스스로 고르는 에이전트를 만듭니다. 퀴즈로 함수 호출 한 번과 에이전트의 차이, 반복 한도, 위험한 도구, 도구 오류를 다루는 법을 짚고, '
               '디스크가 왜 찼는지 스스로 조사하는 운영 에이전트의 반복을 완성한 뒤, 도구가 예외를 던질 때 멈추지 않고 오류를 모델에게 돌려줘 스스로 고치게 합니다.',
               'linux-ai', 'AI', 165, 60, '🕵️', AGENT_DOCS, 1560)
b.use_case = '"디스크가 왜 찼지?" 처럼 여러 단계 조사가 필요한 운영 질문을 도구를 쓰는 에이전트로 자동화할 때, 반복·종료·오류 처리를 직접 짜고 고칠 수 있어요.'

b.choice('에이전트와 함수 호출 한 번의 차이',
         '함수 호출 한 번(질문 → 도구 하나 → 답)과 비교해, 흔히 "에이전트" 라고 부르는 것의 핵심 차이는?',
         '누가 "다음에 무엇을 할지" 를 정하는지 보세요.',
         ['결과를 보고 모델이 다음 도구를 또 고른다', '도구를 전혀 쓰지 않고 답만 길게 쓴다', '사람이 정해 둔 순서로 도구를 차례로 부른다', '모델을 바꿔 가며 같은 질문을 여러 번 한다'], 0,
         '에이전트는 "모델이 행동(도구)을 고름 → 코드가 실행 → 결과를 모델에게 보여 줌" 을 반복해, 다음 단계를 모델이 그때그때 정합니다. '
         '사람이 순서를 고정해 둔 것은 워크플로(파이프라인)에 가깝고, 단계가 예측 가능하면 오히려 그쪽이 싸고 안정적입니다.')
b.choice('반복 한도를 두는 까닭',
         '에이전트 반복에 "최대 10단계" 같은 한도를 두는 가장 큰 까닭은?',
         '모델이 "다 됐다" 고 끝내지 않으면 어떻게 될까요?',
         ['끝나지 않는 반복의 비용·시간을 막으려고', '모델이 10단계 넘게 기억하지 못해서', 'API 가 한 대화에 10번까지만 받아서', '도구 결과가 10개를 넘으면 잘려서'], 0,
         '모델이 같은 도구를 되풀이하거나 끝내는 답을 내지 않으면 반복이 끝없이 이어져 요청 비용과 시간이 쌓입니다. 그래서 단계 수·토큰·시간 한도를 두고, 넘으면 멈추고 사람에게 알립니다(1553 실습 3, 1561). '
         'API 자체에 대화 횟수 한도가 있는 것은 아니고, 컨텍스트 한도는 토큰 기준입니다.')
b.choice('오류 결과에 담을 것',
         '도구가 실패했을 때 그 사실을 tool 결과로 모델에게 돌려주기로 했습니다. 결과에 무엇을 담는 것이 알맞나요?',
         '모델이 다음 행동을 고칠 수 있을 만큼, 그러나 밖으로 새면 곤란한 것은 빼고.',
         ['무엇이 왜 틀렸는지 짧은 오류 글', '스택 트레이스 전체와 환경 변수', '아무것도 담지 않은 빈 결과', '"실패" 라는 한 단어만'], 0,
         '"no such directory: /srv/app/log" 처럼 무엇이 틀렸는지 알려 주면 모델이 인자를 고치거나 다른 도구를 고릅니다(이번 실습 2). '
         '스택 트레이스·환경 변수에는 내부 경로나 키가 섞일 수 있고 토큰만 늘어납니다. 빈 결과나 "실패" 한 단어로는 모델이 무엇을 바꿔야 할지 모릅니다.')
b.choice('지우기 같은 도구',
         '운영 에이전트에 `delete_file(path)` 도구를 주려고 합니다. 가장 알맞은 방법은?',
         '모델이 잘못 고르면 되돌릴 수 없는 일입니다.',
         ['실행 전에 사람이 확인하고 허락하게 한다', '프롬프트에 "조심해서 지워라" 를 적는다', '모델을 더 큰 것으로 바꾸면 안전하다', 'temperature 를 0 으로 두면 안전하다'], 0,
         '되돌릴 수 없는 도구는 실행 전에 사람의 확인을 받거나(1561 실습 1), 지울 수 있는 경로를 코드로 제한하고, 처음에는 "지울 목록만 보여 주기" 로 시작합니다. '
         '프롬프트 지시·큰 모델·temperature 0 은 실수를 줄일 수는 있어도 막지는 못합니다. 프롬프트 주입(1559)으로 지시가 바뀔 수도 있습니다.')
b.fill('에이전트 반복의 끝',
       '에이전트 반복에서 모델이 더 부를 도구가 없을 때(최종 답) 반복을 끝내는 코드입니다. 빈칸을 채우세요.',
       '응답 메시지에 도구 호출이 들어 있는지 보는 속성입니다.',
       'for step in range(MAX_STEPS):\n    msg = client.chat.completions.create(model="etude-mini", messages=messages, tools=TOOLS).choices[0].message\n    if not msg.{0}:\n        print(msg.{1})\n        break\n    messages.append(msg)\n    # ... 도구 실행, tool 결과 붙이기',
       ['tool_calls', 'content', 'function', 'arguments', 'finish', 'tools'], [0, 1],
       '응답에 `tool_calls` 가 없으면 모델이 최종 답을 낸 것이므로 `content` 를 보여 주고 끝냅니다. 있으면 assistant 메시지를 붙이고 도구마다 실행해 tool 결과를 붙인 뒤 다시 묻습니다. '
       '`for … range(MAX_STEPS)` 가 반복 한도입니다(`finish_reason == "tool_calls"` 로 보기도 합니다).')
b.order('에이전트 한 단계',
        '에이전트 반복의 한 단계를 순서대로 놓으세요.',
        '모델이 고른 뒤 먼저 도구 호출이 있는지 확인하고, 코드가 실행하고, 결과를 다시 보여 줍니다.',
        ['도구 결과를 tool 메시지로 붙인다',
         '대화와 도구 목록을 모델에 보낸다',
         '고른 도구를 코드가 실행한다(오류도 결과로 받는다)',
         '응답에 tool_calls 가 있는지 본다(없으면 답을 내고 끝)'],
        [1, 3, 2, 0],
        '보내기 → (도구 호출이 없으면 끝) → 실행(예외는 오류 결과로) → tool 결과 붙이기 → 다음 단계. 이 반복 바깥에 단계·비용 한도가 있습니다.')

# ---- 공통: 진짜 파일 시스템을 읽는 도구
TOOLS_PY = '''import json, os

TOOLS = [
    {"type": "function", "function": {"name": "disk_usage", "description": "폴더 아래 파일 크기의 합(MB)",
     "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}},
    {"type": "function", "function": {"name": "big_files", "description": "폴더 아래 큰 파일 3개(MB, 큰 순서)",
     "parameters": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}}},
]


def _files(path):
    if not os.path.isdir(path):
        raise FileNotFoundError(f"no such directory: {path}")
    for root, _, names in os.walk(path):
        for n in names:
            p = os.path.join(root, n)
            yield p, os.path.getsize(p)


def disk_usage(path):
    return {"path": path, "used_mb": sum(s for _, s in _files(path)) // 2**20}


def big_files(path):
    top = sorted(_files(path), key=lambda f: -f[1])[:3]
    return {"files": [{"path": p, "mb": s // 2**20} for p, s in top]}


FUNCS = {"disk_usage": disk_usage, "big_files": big_files}
'''
MAKE_FILES = r'''set -e
rm -rf /srv/app
mkdir -p /srv/app/logs/old /srv/app/data
for f in app.log access.log worker.log old/app-2026-11.log old/app-2026-10.log; do truncate -s $(( (RANDOM % 300 + 20) * 1048576 )) /srv/app/logs/$f; done
truncate -s $(( (RANDOM % 200 + 900) * 1048576 )) /srv/app/logs/$(shuf -n1 -e debug-dump.log old/trace-2026-12.log access.log.1)
truncate -s 5242880 /srv/app/data/users.db
'''
FINAL = '가장 큰 파일은 {tool.files.0.path} ({tool.files.0.mb}MB) 입니다. 로그 정리나 로테이션을 확인해 보세요.'
EXPECT = r'''import os, sys
fs = []
for root, _, names in os.walk('/srv/app/logs'):
    fs += [(os.path.getsize(os.path.join(root, n)), os.path.join(root, n)) for n in names]
s, p = max(fs)
print('가장 큰 파일은 %s (%dMB) 입니다. 로그 정리나 로테이션을 확인해 보세요.' % (p, s // 2**20))
'''

# ---- 실습 1: 반복 완성
RULES1 = [{'if': {'last': 'user', 'match': '디스크', 'tools': ['disk_usage']}, 'call': [{'name': 'disk_usage', 'arguments': {'path': '/srv/app'}}]},
          {'if': {'last': 'tool', 'match': '"used_mb"', 'tools': ['big_files']}, 'call': [{'name': 'big_files', 'arguments': {'path': '/srv/app/logs'}}]},
          {'if': {'last': 'tool', 'match': '"files"'}, 'say': FINAL}]
AGENT1 = TOOLS_PY + '''
import sys
from openai import OpenAI

MAX_STEPS = 6
client = OpenAI()
messages = [{"role": "system", "content": "너는 리눅스 운영 도우미다. 도구로 확인한 사실만 말한다."},
            {"role": "user", "content": sys.argv[1]}]
for step in range(MAX_STEPS):
    msg = client.chat.completions.create(model="etude-mini", messages=messages, tools=TOOLS).choices[0].message
    if not msg.tool_calls:
        print(msg.content)
        break
    messages.append(msg)
    # TODO: msg.tool_calls 의 호출마다
    #   1) 이름(call.function.name)으로 FUNCS 에서 함수를 찾고, 인자(call.function.arguments, JSON 글)를 읽어 실행한다
    #   2) 결과를 {"role": "tool", "tool_call_id": call.id, "content": json.dumps(결과, ensure_ascii=False)} 로 messages 에 붙인다
else:
    print("단계 한도에 닿아 멈춤")
'''
S1 = setup(conf(RULES1), MAKE_FILES + put('/var/tmp/.lab_ref.py', EXPECT), files={f'{L}/agent.py': AGENT1})
RUN = f'[ "$(cd {L} && timeout 30 python3 agent.py "디스크가 왜 이렇게 찼어?" 2>/dev/null)" = "$(python3 /var/tmp/.lab_ref.py)" ]'
b.nt('디스크를 스스로 조사하는 에이전트',
     SERVER + ' 이번에는 서버가 도구 결과를 보고 다음 도구를 고르는 모델 역할을 합니다.\n\n'
     '`python3 /srv/lab/agent.py "디스크가 왜 이렇게 찼어?"` 는 운영 에이전트입니다. 도구는 두 개이고 이 컨테이너의 **진짜 파일**을 읽습니다: `disk_usage(path)`(폴더 크기 합), `big_files(path)`(큰 파일 3개). '
     '모델은 먼저 `/srv/app` 크기를 보고, 그 결과를 보면 `/srv/app/logs` 의 큰 파일을 찾고, 그 결과로 답합니다.\n\n'
     '반복(보내기 → tool_calls 없으면 끝)은 되어 있지만 도구를 실행해 결과를 붙이는 `TODO` 가 비어 있어, 지금은 두 번째 요청이 400(tool_call_id 에 대한 tool 답 없음)으로 거절됩니다. 채워서 가장 큰 로그 파일을 답하게 하세요.\n\n'
     '파이썬 도움말: `for call in msg.tool_calls:`, `FUNCS[call.function.name](**json.loads(call.function.arguments))` 는 이름으로 함수를 골라 인자를 풀어 넣어 부른다(`f(**{"path": "/x"})` 는 `f(path="/x")` 와 같다). 확인: `ls -laS /srv/app/logs`.',
     '1552 에이전트의 도구 결과 붙이기와 같습니다. 다른 점은 도구가 여러 번, 모델이 고른 순서대로 불린다는 것뿐입니다.',
     r'''python3 - <<'EOF'
p = '/srv/lab/agent.py'
s = open(p).read()
s = s.replace("""    #   2) 결과를 {"role": "tool", "tool_call_id": call.id, "content": json.dumps(결과, ensure_ascii=False)} 로 messages 에 붙인다
""", """    #   2) 결과를 {"role": "tool", "tool_call_id": call.id, "content": json.dumps(결과, ensure_ascii=False)} 로 messages 에 붙인다
    for call in msg.tool_calls:
        result = FUNCS[call.function.name](**json.loads(call.function.arguments))
        messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result, ensure_ascii=False)})
""")
open(p, 'w').write(s)
EOF
python3 /srv/lab/agent.py "디스크가 왜 이렇게 찼어?"

# 모델은 disk_usage → big_files 를 스스로 이어 불렀다. 코드는 "고른 도구 실행 + 결과 돌려주기" 만 한다''',
     S1,
     [chk('가장 큰 로그 파일을 답한다', RUN),
      chk('도구 두 개를 차례로 실행해 결과를 돌려줬다', f': > {LOG} && ' + RUN + ' && ' + logq('(map(select(.path == "/v1/chat/completions" and .status == 200)) | length) == 3 and any(.[]; [.messages[]? | select(.role == "tool") | .content] | join(" ") | contains("used_mb") and contains("\\"files\\""))'))])

# ---- 실습 2: 도구 오류를 돌려주기
RULES2 = [{'if': {'last': 'user', 'match': '로그', 'tools': ['big_files']}, 'call': [{'name': 'big_files', 'arguments': {'path': '/srv/app/log'}}]},
          {'if': {'last': 'tool', 'match': '"error"', 'tools': ['big_files']}, 'call': [{'name': 'big_files', 'arguments': {'path': '/srv/app/logs'}}]},
          {'if': {'last': 'tool', 'match': '"files"'}, 'say': FINAL}]
AGENT2 = AGENT1.replace('''    # TODO: msg.tool_calls 의 호출마다
    #   1) 이름(call.function.name)으로 FUNCS 에서 함수를 찾고, 인자(call.function.arguments, JSON 글)를 읽어 실행한다
    #   2) 결과를 {"role": "tool", "tool_call_id": call.id, "content": json.dumps(결과, ensure_ascii=False)} 로 messages 에 붙인다
''', '''    for call in msg.tool_calls:
        # TODO: 도구가 예외를 던지면 스크립트가 멈춘다. 예외를 잡아 {"error": "예외 글"} 을 결과로 돌려주게 한다
        result = FUNCS[call.function.name](**json.loads(call.function.arguments))
        messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result, ensure_ascii=False)})
''')
assert AGENT2 != AGENT1
S2 = setup(conf(RULES2), MAKE_FILES + put('/var/tmp/.lab_ref.py', EXPECT), files={f'{L}/agent.py': AGENT2})
RUN2 = f'[ "$(cd {L} && timeout 30 python3 agent.py "로그가 너무 큰 것 같아" 2>/dev/null)" = "$(python3 /var/tmp/.lab_ref.py)" ]'
b.nt('도구가 예외를 던질 때: 오류를 돌려줘 스스로 고치게',
     SERVER + '\n\n'
     '`python3 /srv/lab/agent.py "로그가 너무 큰 것 같아"` 를 돌리면 `FileNotFoundError: no such directory: /srv/app/log` 로 멈춥니다. 모델이 경로를 `/srv/app/logs` 가 아니라 `/srv/app/log` 로 잘못 골랐기 때문입니다(진짜 모델도 흔히 이럽니다).\n\n'
     '`TODO` 대로 도구 실행을 `try`/`except` 로 감싸, 예외가 나면 `{"error": "예외 글"}` 을 tool 결과로 돌려주세요. 모델이 오류를 보고 경로를 고쳐 다시 부르고, 가장 큰 로그 파일을 답해야 합니다.\n\n'
     '파이썬 도움말: `try:` 아래에 실행, `except Exception as e:` 아래에 `result = {"error": str(e)}`.',
     '예외를 잡은 뒤에도 tool 메시지는 꼭 붙여야 합니다. tool_call_id 에 답이 없으면 다음 요청이 400 이 됩니다(1552).',
     r'''python3 - <<'EOF'
p = '/srv/lab/agent.py'
s = open(p).read()
s = s.replace("""        result = FUNCS[call.function.name](**json.loads(call.function.arguments))
""", """        try:
            result = FUNCS[call.function.name](**json.loads(call.function.arguments))
        except Exception as e:
            result = {"error": str(e)}
""")
open(p, 'w').write(s)
EOF
python3 /srv/lab/agent.py "로그가 너무 큰 것 같아"

# 오류도 관찰이다. 모델에게 돌려주면 다음 행동을 고칠 수 있다. 같은 오류가 되풀이되면 반복 한도가 멈춘다''',
     S2,
     [chk('경로 오류 뒤 스스로 고쳐 가장 큰 로그 파일을 답한다', RUN2),
      chk('오류를 tool 결과로 돌려줬다', f': > {LOG} && ' + RUN2 + ' && ' + logq('any(.[]; [.messages[]? | select(.role == "tool") | .content] | join(" ") | contains("\\"error\\""))'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    7: '''# 모델이 고른 이름으로 함수를 찾아 실행하고, 결과를 대화에 붙여 다음 판단에 쓰게 한다
```edit /srv/lab/agent.py
     #   2) 결과를 {"role": "tool", "tool_call_id": call.id, "content": json.dumps(결과, ensure_ascii=False)} 로 messages 에 붙인다
+    for call in msg.tool_calls:
+        result = FUNCS[call.function.name](**json.loads(call.function.arguments))
+        messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result, ensure_ascii=False)})
 else:
```

python3 /srv/lab/agent.py "디스크가 왜 이렇게 찼어?"

# 모델은 disk_usage → big_files 를 스스로 이어 불렀다. 코드는 "고른 도구 실행 + 결과 돌려주기" 만 한다''',
    8: '''# 예외를 잡아 오류 글을 결과로 준다. 모델이 읽고 인자를 고쳐 다시 부른다
```edit /srv/lab/agent.py
         # TODO: 도구가 예외를 던지면 스크립트가 멈춘다. 예외를 잡아 {"error": "예외 글"} 을 결과로 돌려주게 한다
-        result = FUNCS[call.function.name](**json.loads(call.function.arguments))
+        try:
+            result = FUNCS[call.function.name](**json.loads(call.function.arguments))
+        except Exception as e:
+            result = {"error": str(e)}
         messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result, ensure_ascii=False)})
```

python3 /srv/lab/agent.py "로그가 너무 큰 것 같아"

# 오류도 관찰이다. 모델에게 돌려주면 다음 행동을 고칠 수 있다. 같은 오류가 되풀이되면 반복 한도가 멈춘다''',
})
