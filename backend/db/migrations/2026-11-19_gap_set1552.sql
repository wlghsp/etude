-- 세트 1552. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1552.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1552, '함수 호출 1: 도구 스키마, tool_calls, 결과 돌려주기', '모델에게 "이런 함수가 있다" 고 알려 주고(tools), 모델이 고른 함수 이름과 인자(tool_calls)를 받아 우리 코드가 실행한 뒤, 결과를 tool 메시지로 돌려줘 최종 답을 받는 흐름을 익힙니다. 퀴즈로 누가 함수를 실행하는지, 인자의 모양, 짝을 맞추는 id 를 짚고, curl 로 도구 스키마를 직접 써 보내고 파이썬으로 한 바퀴를 완성합니다.', 'linux-ai', 'AI'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1552);
UPDATE quest_set SET display_order = 30, unit_id = (SELECT id FROM unit WHERE id = 162), icon = '🛠️' WHERE id = 1552;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '챗봇이 주문 조회·티켓 생성 같은 사내 API 를 직접 부르게 만들 때, 도구를 정의하고 호출 결과를 안전하게 되돌려주는 코드를 짤 수 있어요.' WHERE id = 1552;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1552, 1, '함수를 실행하는 쪽', '함수 호출(function calling)로 모델에게 `get_weather(city)` 도구를 알려 주었고, 응답에 `tool_calls` 로 `get_weather({"city": "부산"})` 이 왔습니다. 이 함수를 실제로 실행하는 쪽은?', '모델 서버는 우리 회사 내부 시스템에 접근할 수 없다는 점을 떠올려 보세요.', NULL, NULL, '[]', 'choice', '["LLM 을 돌리는 모델 서버", "도구 정의를 받은 API 게이트웨이", "사용자의 웹 브라우저", "API 를 부른 우리 앱"]', 3, '모델은 "이 함수를 이 인자로 불러 달라" 는 요청만 돌려줍니다. 실행은 API 를 부른 우리 앱이 하고, 결과를 tool 메시지로 다시 보내야 모델이 최종 답을 만듭니다. 그래서 무엇을 실행할지, 권한·검증은 모두 앱의 책임입니다(1553·단원 166 에서 다시 다룬다).', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1552 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1552, 2, 'arguments 값의 모양', '응답의 `tool_calls[0].function.arguments` 값을 코드에서 쓰려고 합니다. 이 값은 무엇인가요?', 'curl 로 받은 응답에서 이 값에 따옴표와 역슬래시가 어떻게 붙어 있는지 보세요.', NULL, NULL, '[]', 'choice', '["이미 객체라 바로 키로 꺼낸다", "키=값을 쉼표로 이은 문자열이다", "JSON 문자열이라 json.loads 로 푼다", "base64 로 감싼 JSON 바이트다"]', 2, '`arguments` 는 `"{\\"city\\": \\"부산\\"}"` 처럼 JSON 을 담은 **문자열**입니다. 파이썬은 `json.loads`, jq 는 `fromjson` 으로 풀어야 키를 꺼낼 수 있습니다. 모델이 만든 글이라 JSON 이 깨졌거나 필수 값이 빠질 수 있으므로 풀 때 오류 처리와 값 검증을 함께 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1552 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1552, 3, '엉뚱한 도구를 자꾸 고를 때', '도구 `search_orders`(주문 찾기)와 `search_products`(상품 찾기)를 함께 주었더니, "지난주 산 운동화 어디 있어?" 에 상품 찾기를 자주 고릅니다. 먼저 손볼 곳은?', '모델이 도구를 고를 때 읽을 수 있는 것은 요청에 들어 있는 글뿐입니다.', NULL, NULL, '[]', 'choice', '["temperature 로 준 값", "두 도구의 description 글", "tools 목록의 순서", "max_tokens 로 준 값"]', 1, '모델은 도구의 name·description·parameters 설명을 읽고 고릅니다. "사용자가 이미 산 주문을 주문 번호·기간으로 찾는다" 처럼 언제 쓰는지 구체적으로 쓰면 고르기가 나아집니다. temperature·max_tokens 는 고르는 기준을 바꾸지 않고, 목록 순서에 기대는 것은 불안정합니다. 그래도 헷갈리면 도구를 합치거나 시스템 메시지에 규칙을 적습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1552 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1552, 4, '결과를 돌려줄 때 짝 맞추기', '모델이 도구 호출을 했고, 우리 코드가 실행 결과를 role `tool` 메시지로 돌려주려 합니다. 이 메시지에 꼭 넣어야 어느 호출의 결과인지 짝이 맞는 값은?', '호출이 한 번에 여러 개 올 수도 있습니다.', NULL, NULL, '[]', 'choice', '["그 호출의 tool_call_id", "응답 전체의 id", "함수 이름", "사용자 메시지 번호"]', 0, '`tool_calls` 의 항목마다 `id` 가 있고, 결과 메시지는 `{"role": "tool", "tool_call_id": 그 id, "content": 결과}` 로 보냅니다. 호출이 여러 개면 id 마다 하나씩 모두 돌려줘야 하고, 빠지면 API 가 400 으로 거절합니다(1553 에서 직접 겪는다). 응답 id(chatcmpl-…)나 함수 이름만으로는 같은 함수를 두 번 부른 경우를 구분할 수 없습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1552 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1552, 5, '도구가 오류를 냈을 때', '`get_order_status("Z-0000")` 를 실행했더니 "없는 주문" 오류가 났습니다. 일반적인 처리는?', '모델은 결과를 받아야 사용자에게 무엇이 잘못됐는지 말할 수 있습니다.', NULL, NULL, '[]', 'choice', '["예외로 프로그램을 바로 끝낸다", "tool 메시지 없이 다음 질문을 보낸다", "성공할 때까지 같은 호출을 반복한다", "오류 내용을 tool 결과로 돌려준다"]', 3, '`{"error": "없는 주문"}` 처럼 오류를 결과로 돌려주면 모델이 사용자에게 번호를 다시 묻거나 다른 인자로 다시 부를 수 있습니다. tool 메시지를 빼면 짝이 안 맞아 400 이 나고, 같은 호출을 끝없이 반복하면 비용만 듭니다(단계 한도는 1553 에서).', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1552 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1552, 6, '함수 호출 한 바퀴', '사용자 질문 하나에 도구를 한 번 써서 답하는 흐름을 순서대로 놓으세요.', '모델 → 앱 → 모델 순서로 공이 오갑니다.', NULL, NULL, '[]', 'order', '["앱이 인자를 풀어 함수를 실행한다", "tools 정의와 질문을 함께 보내 요청한다", "쌓인 messages 로 다시 요청해 최종 답을 받는다", "응답의 tool_calls 에서 함수 이름과 인자를 꺼낸다", "모델의 답(tool_calls)과 실행 결과(tool 메시지)를 messages 에 붙인다"]', NULL, '① tools 와 질문을 보냄 → ② 응답의 tool_calls 확인 → ③ 앱이 실행 → ④ assistant 메시지(tool_calls 포함)와 tool 결과를 붙임 → ⑤ 다시 요청해 최종 답. ④ 에서 assistant 메시지를 빼면 tool 메시지가 무엇에 대한 답인지 몰라 API 가 거절합니다.', '[1, 3, 0, 4, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1552 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1552, 7, '도구 스키마 써서 보내고 인자 꺼내기', '이 터미널에는 실습용 LLM 서버가 떠 있습니다(주소 `$OPENAI_BASE_URL` = `http://127.0.0.1:8080/v1`, 키 `$OPENAI_API_KEY`). 진짜 모델이 아니라 정해진 규칙으로 답하는 서버라 같은 요청에는 같은 답이 옵니다.

주문 상태를 알려 주는 사내 함수 `get_order_status(order_id)` 를 모델에게 알려 주려 합니다.

1. 도구 정의를 `/srv/lab/tools.json` 에 쓰세요. 이름은 `get_order_status`, 문자열 매개변수 `order_id`(필수) 하나, 함수와 매개변수에 설명을 붙입니다. 아래는 다른 도구(get_weather)의 예입니다.
```json
[
  {
    "type": "function",
    "function": {
      "name": "get_weather",
      "description": "도시의 현재 기온을 알려 준다",
      "parameters": {
        "type": "object",
        "properties": {
          "city": {"type": "string", "description": "도시 이름"}
        },
        "required": ["city"]
      }
    }
  }
]
```
2. `/srv/lab/question.txt` 의 질문과 이 도구 목록을 함께 `etude-mini` 에 보내세요. 요청 JSON 에 `tools` 항목으로 목록을 넣습니다(`jq -n --arg q "..." --slurpfile t 파일 ''{..., tools: $t[0]}''` — `--slurpfile` 은 파일의 JSON 을 목록에 담아 넘긴다).
3. 응답에서 모델이 부르려는 함수의 **인자(arguments) 값**을 꺼내 `/srv/lab/args.json` 에 저장하세요. 저장한 파일은 `{"order_id": "..."}` 꼴의 JSON 이어야 합니다.', '도구를 부르는 응답은 finish_reason 이 다르고, message 안에 content 대신 다른 항목이 있습니다. arguments 가 따옴표로 감싸여 있다면 jq -r 이 그 따옴표를 벗겨 줍니다.', 'cat > /srv/lab/tools.json <<''EOF''
[{"type": "function", "function": {"name": "get_order_status", "description": "주문 번호로 지금 배송 상태를 알려 준다",
  "parameters": {"type": "object", "properties": {"order_id": {"type": "string", "description": "주문 번호, 예: A-1234"}}, "required": ["order_id"]}}}]
EOF
jq -n --arg q "$(cat /srv/lab/question.txt)" --slurpfile t /srv/lab/tools.json ''{model: "etude-mini", messages: [{role: "user", content: $q}], tools: $t[0]}'' > /tmp/req.json
curl -s $OPENAI_BASE_URL/chat/completions -H "Authorization: Bearer $OPENAI_API_KEY" -H "Content-Type: application/json" -d @/tmp/req.json > /tmp/res.json
jq ''.choices[0] | {finish_reason, tool_calls: .message.tool_calls}'' /tmp/res.json
jq -r ''.choices[0].message.tool_calls[0].function.arguments'' /tmp/res.json > /srv/lab/args.json
cat /srv/lab/args.json

# finish_reason 이 tool_calls 이고 content 는 null. arguments 는 JSON 을 담은 문자열이라 jq -r 로 벗기면 JSON 파일이 된다', '["sh", "-c", "echo c2V0IC1lCmNkIC8Kcm0gLXJmIC9zcnYvbGFiIC92YXIvdG1wLy5sYWJfKjsgbWtkaXIgLXAgL3Nydi9sYWIKZWNobyBleUpyWlhseklqb2dXeUp6YXkxbGRIVmtaUzFzYjJOaGJDSmRMQ0FpYlc5a1pXeHpJam9nZXlKbGRIVmtaUzF0YVc1cElqb2dleUpqYjI1MFpYaDBJam9nTWpBME9IMHNJQ0psZEhWa1pTMXNZWEpuWlNJNklIc2lZMjl1ZEdWNGRDSTZJRGd4T1RKOWZTd2dJbkoxYkdWeklqb2dXM3NpYVdZaU9pQjdJbXhoYzNRaU9pQWlkWE5sY2lJc0lDSnRZWFJqYUNJNklDSW9XMEV0V2wwdFd6QXRPVjE3TkgwcElpd2dJblJ2YjJ4eklqb2dXeUpuWlhSZmIzSmtaWEpmYzNSaGRIVnpJbDE5TENBaVkyRnNiQ0k2SUZ0N0ltNWhiV1VpT2lBaVoyVjBYMjl5WkdWeVgzTjBZWFIxY3lJc0lDSmhjbWQxYldWdWRITWlPaUI3SW05eVpHVnlYMmxrSWpvZ0luc3hmU0o5ZlYxOVhTd2dJbVpoYkd4aVlXTnJJam9nSXV1UGhPcTFyQ0RzbDRic25iUWc2NHUxN1pXZzZyS003SnFVT2lEc283enJyTGdnN0lPQjdZT2M2NHFVSU8yWmxleWR1TzJWb0NEc2lKZ2c3SmVHN0lxMTY0dUk2NHVrTGlKOSB8IGJhc2U2NCAtZCA+IC9zcnYvbGFiL2xsbS5qc29uCklEPSIkKHNodWYgLW4xIC1lIEEgQiBDIEQpLSQoKCAxMDAwICsgUkFORE9NICUgODk5OSApKSIKZWNobyAi7KO866y4ICRJRCDsp4DquIgg7Ja065SU7K+kIOyZlOuCmOyalD8iID4gL3Nydi9sYWIvcXVlc3Rpb24udHh0CmVjaG8gIiRJRCIgPiAvdmFyL3RtcC8ubGFiX2lkCmxsbS1sYWItc3RhcnQgPi9kZXYvbnVsbAo= | base64 -d > /var/tmp/.s.sh && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc"]', '["sh", "-c", "( jq -e ''type == \\"array\\" and length == 1 and .[0].type == \\"function\\" and .[0].function.name == \\"get_order_status\\"'' /srv/lab/tools.json ) && ( jq -e ''.[0].function.parameters | .type == \\"object\\" and .properties.order_id.type == \\"string\\" and (.required | index(\\"order_id\\"))'' /srv/lab/tools.json ) && ( jq -e ''(.[0].function.description // \\"\\") | length > 0'' /srv/lab/tools.json ) && ( [ -s /var/log/etude-ai/requests.jsonl ] && jq -se ''any(.[]; .status == 200 and .finish_reason == \\"tool_calls\\" and (.tools | index(\\"get_order_status\\")))'' /var/log/etude-ai/requests.jsonl >/dev/null ) && ( jq -e --arg id \\"$(cat /var/tmp/.lab_id)\\" ''.order_id == $id'' /srv/lab/args.json )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "tools.json 이 함수 도구 하나이고 이름이 get_order_status 다", "cmd": ["sh", "-c", "jq -e ''type == \\"array\\" and length == 1 and .[0].type == \\"function\\" and .[0].function.name == \\"get_order_status\\"'' /srv/lab/tools.json"]}, {"label": "order_id 가 필수 문자열 매개변수다", "cmd": ["sh", "-c", "jq -e ''.[0].function.parameters | .type == \\"object\\" and .properties.order_id.type == \\"string\\" and (.required | index(\\"order_id\\"))'' /srv/lab/tools.json"]}, {"label": "함수에 설명이 있다", "cmd": ["sh", "-c", "jq -e ''(.[0].function.description // \\"\\") | length > 0'' /srv/lab/tools.json"]}, {"label": "도구를 실어 보낸 요청을 모델이 도구 호출로 받았다", "cmd": ["sh", "-c", "[ -s /var/log/etude-ai/requests.jsonl ] && jq -se ''any(.[]; .status == 200 and .finish_reason == \\"tool_calls\\" and (.tools | index(\\"get_order_status\\")))'' /var/log/etude-ai/requests.jsonl >/dev/null"]}, {"label": "args.json 의 order_id 가 질문의 주문 번호다", "cmd": ["sh", "-c", "jq -e --arg id \\"$(cat /var/tmp/.lab_id)\\" ''.order_id == $id'' /srv/lab/args.json"]}]', '[{"title": "OpenAI API 문서: Function calling", "url": "https://platform.openai.com/docs/guides/function-calling"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1552 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1552, 8, '파이썬으로 한 바퀴: 실행하고 결과 돌려주기', '이 터미널에는 실습용 LLM 서버가 떠 있습니다(주소 `$OPENAI_BASE_URL` = `http://127.0.0.1:8080/v1`, 키 `$OPENAI_API_KEY`). 진짜 모델이 아니라 정해진 규칙으로 답하는 서버라 같은 요청에는 같은 답이 옵니다.

`/srv/lab/agent.py` 는 OpenAI 파이썬 SDK 로 주문 상태를 묻는 스크립트입니다. 모델이 `get_order_status` 를 부르라고 답하지만, 지금은 그 뒤를 처리하지 않아 최종 답이 비어 있습니다(`None`).

`TODO` 세 곳을 채워 `python3 /srv/lab/agent.py "주문 A-1234 어디쯤 왔어?"` 처럼 실행하면 `/srv/lab/orders.json` 에 있는 그 주문의 실제 상태가 담긴 답이 나오게 하세요. 없는 주문 번호를 물으면 함수가 돌려준 오류도 그대로 결과로 돌려주어 모델이 "찾을 수 없다" 고 답하게 합니다.

파이썬 도움말:
- `messages.append(x)` — 목록 끝에 붙인다. SDK 가 돌려준 `msg` 는 그대로 붙여도 된다.
- `for call in msg.tool_calls:` 아래에 4칸 들여 쓴 줄들이 호출마다 돈다. `call.id`, `call.function.name`, `call.function.arguments` 로 값을 읽는다.
- `json.loads(글)` 은 JSON 글을 사전으로, `json.dumps(사전, ensure_ascii=False)` 는 사전을 JSON 글로 바꾼다. 사전 값은 `args["order_id"]` 로 꺼낸다.
- 들여쓰기(공백 4칸)가 블록을 정한다. `if msg.tool_calls:` 안은 4칸, `for` 안은 8칸.', '결과 메시지의 content 는 문자열이어야 합니다. 다시 요청할 때도 tools 를 함께 보냅니다.', 'python3 - <<''EOF''
p = ''/srv/lab/agent.py''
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
open(p, ''w'').write(s)
EOF
id=$(jq -r ''keys[0]'' /srv/lab/orders.json)
python3 /srv/lab/agent.py "주문 $id 어디쯤 왔어?"
python3 /srv/lab/agent.py "주문 Z-0000 어디쯤 왔어?"

# 모델은 부를 함수와 인자만 정한다. 실행과 결과 전달은 앱이 하고, 결과(오류 포함)를 tool 메시지로 돌려줘야 최종 답이 나온다', '["sh", "-c", "echo c2V0IC1lCmNkIC8Kcm0gLXJmIC9zcnYvbGFiIC92YXIvdG1wLy5sYWJfKjsgbWtkaXIgLXAgL3Nydi9sYWIKZWNobyBhVzF3YjNKMElHcHpiMjRzSUhONWN3cG1jbTl0SUc5d1pXNWhhU0JwYlhCdmNuUWdUM0JsYmtGSkNncGpiR2xsYm5RZ1BTQlBjR1Z1UVVrb0tRb0tJeURzZ3F6cmdyUWc3S084NjZ5NElPeUxuT3lLcE8yRm5DRHJqSURzaTZBZzdKT3c2NHFVSU8yTWpPeWR2Q0FvN0tPODY2eTRJT3V5aU8yWXVDRGlocElnN0lPQjdZT2NLUXAzYVhSb0lHOXdaVzRvSnk5emNuWXZiR0ZpTDI5eVpHVnljeTVxYzI5dUp5a2dZWE1nWmpvS0lDQWdJRTlTUkVWU1V5QTlJR3B6YjI0dWJHOWhaQ2htS1FvS0NtUmxaaUJuWlhSZmIzSmtaWEpmYzNSaGRIVnpLRzl5WkdWeVgybGtLVG9LSUNBZ0lITjBZWFIxY3lBOUlFOVNSRVZTVXk1blpYUW9iM0prWlhKZmFXUXBDaUFnSUNCcFppQnpkR0YwZFhNZ2FYTWdUbTl1WlRvS0lDQWdJQ0FnSUNCeVpYUjFjbTRnZXlKdmNtUmxjbDlwWkNJNklHOXlaR1Z5WDJsa0xDQWlaWEp5YjNJaU9pQWk3SmVHNjRxVUlPeWp2T3VzdUNKOUNpQWdJQ0J5WlhSMWNtNGdleUp2Y21SbGNsOXBaQ0k2SUc5eVpHVnlYMmxrTENBaWMzUmhkSFZ6SWpvZ2MzUmhkSFZ6ZlFvS0NsUlBUMHhUSUQwZ1czc2lkSGx3WlNJNklDSm1kVzVqZEdsdmJpSXNJQ0ptZFc1amRHbHZiaUk2SUhzS0lDQWdJQ0p1WVcxbElqb2dJbWRsZEY5dmNtUmxjbDl6ZEdGMGRYTWlMQW9nSUNBZ0ltUmxjMk55YVhCMGFXOXVJam9nSXV5anZPdXN1Q0Ryc29qdG1ManJvWndnN0tlQTZyaUlJT3V3c095R29TRHNnNEh0ZzV6cnBid2c3SldNNjZDa0lPeWtnT3VMcENJc0NpQWdJQ0FpY0dGeVlXMWxkR1Z5Y3lJNklIc2lkSGx3WlNJNklDSnZZbXBsWTNRaUxDQWljSEp2Y0dWeWRHbGxjeUk2SUhzaWIzSmtaWEpmYVdRaU9pQjdJblI1Y0dVaU9pQWljM1J5YVc1bkluMTlMQ0FpY21WeGRXbHlaV1FpT2lCYkltOXlaR1Z5WDJsa0lsMTlmWDFkQ2dwdFpYTnpZV2RsY3lBOUlGdDdJbkp2YkdVaU9pQWlkWE5sY2lJc0lDSmpiMjUwWlc1MElqb2djM2x6TG1GeVozWmJNVjE5WFFweUlEMGdZMnhwWlc1MExtTm9ZWFF1WTI5dGNHeGxkR2x2Ym5NdVkzSmxZWFJsS0cxdlpHVnNQU0psZEhWa1pTMXRhVzVwSWl3Z2JXVnpjMkZuWlhNOWJXVnpjMkZuWlhNc0lIUnZiMnh6UFZSUFQweFRLUXB0YzJjZ1BTQnlMbU5vYjJsalpYTmJNRjB1YldWemMyRm5aUW9LYVdZZ2JYTm5MblJ2YjJ4ZlkyRnNiSE02Q2lBZ0lDQWpJRlJQUkU4Z01Ub2c2NnFvNjQyNDdKMllJT3VMdFNodGMyY3A3SjJFSUcxbGMzTmhaMlZ6SU91Qm5leVhrQ0RydHBuc25ianJpNlFLSUNBZ0lDTWdWRTlFVHlBeU9pQnRjMmN1ZEc5dmJGOWpZV3hzY3lEc25aZ2c3Wmk0N0xhYzY2ZUk2NHVrSU95ZHVPeWVrT3VsdkNEdGtvRHNsclFnWjJWMFgyOXlaR1Z5WDNOMFlYUjFjeURycGJ3ZzdJdWs3WmFKN1pXWTZyT2dMQW9nSUNBZ0l5QWdJQ0FnSUNBZ0lPcXlzT3F6dk91bHZDQjdJbkp2YkdVaU9pQWlkRzl2YkNJc0lDSjBiMjlzWDJOaGJHeGZhV1FpT2lBdUxpNHNJQ0pqYjI1MFpXNTBJam9nNnJLdzZyTzhJRXBUVDA0ZzY2eTQ3SjZRN0plMGZTRHJvWndnYldWemMyRm5aWE1nN0plUUlPdTJtZXlkdU91THBBb2dJQ0FnSXlCVVQwUlBJRE02SUcxbGMzTmhaMlZ6SU91aG5DRHJpNlRzaTV3ZzdKcVU3TEt0N1pXMElISWc3SmVRSU91d20rdUtsT3VMcEFvZ0lDQWdjR0Z6Y3dvS2NISnBiblFvY2k1amFHOXBZMlZ6V3pCZExtMWxjM05oWjJVdVkyOXVkR1Z1ZENrSyB8IGJhc2U2NCAtZCA+IC9zcnYvbGFiL2FnZW50LnB5CmVjaG8gZXlKclpYbHpJam9nV3lKemF5MWxkSFZrWlMxc2IyTmhiQ0pkTENBaWJXOWtaV3h6SWpvZ2V5SmxkSFZrWlMxdGFXNXBJam9nZXlKamIyNTBaWGgwSWpvZ01qQTBPSDBzSUNKbGRIVmtaUzFzWVhKblpTSTZJSHNpWTI5dWRHVjRkQ0k2SURneE9USjlmU3dnSW5KMWJHVnpJam9nVzNzaWFXWWlPaUI3SW14aGMzUWlPaUFpZFhObGNpSXNJQ0p0WVhSamFDSTZJQ0lvVzBFdFdsMHRXekF0T1YxN05IMHBJaXdnSW5SdmIyeHpJam9nV3lKblpYUmZiM0prWlhKZmMzUmhkSFZ6SWwxOUxDQWlZMkZzYkNJNklGdDdJbTVoYldVaU9pQWlaMlYwWDI5eVpHVnlYM04wWVhSMWN5SXNJQ0poY21kMWJXVnVkSE1pT2lCN0ltOXlaR1Z5WDJsa0lqb2dJbnN4ZlNKOWZWMTlMQ0I3SW1sbUlqb2dleUpzWVhOMElqb2dJblJ2YjJ3aUxDQWliV0YwWTJnaU9pQWlYQ0psY25KdmNsd2lJbjBzSUNKellYa2lPaUFpN0tPODY2eTRJSHQwYjI5c0xtOXlaR1Z5WDJsa2ZTRHJwYndnN0xDKzdKMkVJT3lJbUNEc2w0YnNpclhyaTRqcmk2UXVJT3V5aU8yWXVPdWx2Q0RyaTZUc2k1d2c3Wm1WN0oyNDdaVzBJT3lqdk95RXVPeWFsQzRpZlN3Z2V5SnBaaUk2SUhzaWJHRnpkQ0k2SUNKMGIyOXNJbjBzSUNKellYa2lPaUFpN0tPODY2eTRJSHQwYjI5c0xtOXlaR1Z5WDJsa2ZTRHNuWmdnN0lPQjdZT2NPaUI3ZEc5dmJDNXpkR0YwZFhOOUluMWRMQ0FpWm1Gc2JHSmhZMnNpT2lBaUtPdVBoT3ExckNEcXNyRHFzN3dnN0plRzdKMjBJT3VMdGUyVnFDa2c3S084NjZ5NElPeURnZTJEbk91S2xDRHRtWlhzbmJqdGxhQWc3SWlZSU95WGh1eUt0ZXVMaU91THBDNGlmUT09IHwgYmFzZTY0IC1kID4gL3Nydi9sYWIvbGxtLmpzb24KZWNobyBhVzF3YjNKMElHcHpiMjRzSUhKaGJtUnZiUXB5SUQwZ2NtRnVaRzl0TGxKaGJtUnZiU2dwQ25OMElEMGdXeWZxc3JEc29Kd2c3Sm1FNjZPTUp5d2dKK3lEZ2UyU2lDRHNwSURydVlRZzdLU1JKeXdnSit1d3NPeUdvU0RzcEpFbkxDQW42N0N3N0lhaElPeVpoT3VqakNjc0lDZnJzSmp0a29nZzdLQ1I3SWlZSjEwS2J5QTlJSHQ5Q25kb2FXeGxJR3hsYmlodktTQThJRFk2Q2lBZ0lDQnZXMllpZTNJdVkyaHZhV05sS0NkQlFrTkVKeWw5TFh0eUxuSmhibVJwYm5Rb01UQXdNQ3dnT1RrNU9TbDlJbDBnUFNCeUxtTm9iMmxqWlNoemRDa0thbk52Ymk1a2RXMXdLRzhzSUc5d1pXNG9KeTl6Y25ZdmJHRmlMMjl5WkdWeWN5NXFjMjl1Snl3Z0ozY25LU3dnWlc1emRYSmxYMkZ6WTJscFBVWmhiSE5sTENCcGJtUmxiblE5TVNrSyB8IGJhc2U2NCAtZCA+IC92YXIvdG1wLy5nLnB5ICYmIHB5dGhvbjMgL3Zhci90bXAvLmcucHkgJiYgcm0gLWYgL3Zhci90bXAvLmcucHkKbGxtLWxhYi1zdGFydCA+L2Rldi9udWxsCg== | base64 -d > /var/tmp/.s.sh && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc"]', '["sh", "-c", "( id=$(jq -r \\"keys | .[$(( RANDOM % 6 ))]\\" /srv/lab/orders.json); st=$(jq -r --arg i \\"$id\\" ''.[$i]'' /srv/lab/orders.json); [ \\"$(cd /srv/lab && timeout 10 python3 agent.py \\"주문 $id 어디쯤 왔어?\\" 2>/dev/null)\\" = \\"주문 $id 의 상태: $st\\" ] ) && ( [ \\"$(cd /srv/lab && timeout 10 python3 agent.py \\"주문 Z-0000 상태 알려 줘\\" 2>/dev/null)\\" = \\"주문 Z-0000 를 찾을 수 없습니다. 번호를 다시 확인해 주세요.\\" ] ) && ( [ -s /var/log/etude-ai/requests.jsonl ] && jq -se ''any(.[]; .status == 200 and any(.messages[]; .role == \\"tool\\"))'' /var/log/etude-ai/requests.jsonl >/dev/null )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "있는 주문을 물으면 그 주문의 상태로 답한다", "cmd": ["sh", "-c", "id=$(jq -r \\"keys | .[$(( RANDOM % 6 ))]\\" /srv/lab/orders.json); st=$(jq -r --arg i \\"$id\\" ''.[$i]'' /srv/lab/orders.json); [ \\"$(cd /srv/lab && timeout 10 python3 agent.py \\"주문 $id 어디쯤 왔어?\\" 2>/dev/null)\\" = \\"주문 $id 의 상태: $st\\" ]"]}, {"label": "없는 주문을 물으면 찾을 수 없다고 답한다", "cmd": ["sh", "-c", "[ \\"$(cd /srv/lab && timeout 10 python3 agent.py \\"주문 Z-0000 상태 알려 줘\\" 2>/dev/null)\\" = \\"주문 Z-0000 를 찾을 수 없습니다. 번호를 다시 확인해 주세요.\\" ]"]}, {"label": "tool 결과를 그 호출의 id 로 돌려준 요청이 있다", "cmd": ["sh", "-c", "[ -s /var/log/etude-ai/requests.jsonl ] && jq -se ''any(.[]; .status == 200 and any(.messages[]; .role == \\"tool\\"))'' /var/log/etude-ai/requests.jsonl >/dev/null"]}]', '[{"title": "OpenAI API 문서: Function calling", "url": "https://platform.openai.com/docs/guides/function-calling"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1552 AND order_index = 8);
