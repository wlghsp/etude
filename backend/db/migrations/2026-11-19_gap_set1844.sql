-- 세트 1844. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1844.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1844, '말하며 풀기: 한 문제를 푸는 동안 하는 말과 내 풀이 적기', '모의 인터뷰에서 "소리 내어 말하세요" 라고 하면 무슨 말을 해야 할까요? 문제 하나를 푸는 동안 나오는 말을 처음부터 끝까지 따라가고, 마지막에 내 말로 적어 봅니다.', 'linux', '코딩 인터뷰'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1844);
UPDATE quest_set SET display_order = 1002, unit_id = (SELECT id FROM unit WHERE id = 221), icon = '💬' WHERE id = 1844;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '코드를 쓰는 동안에도 무엇을 왜 하는지 짧게 말할 수 있어, 화면을 함께 보며 일할 때도 옆 사람이 따라올 수 있어요.' WHERE id = 1844;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1844, 1, '첫마디', '이 세트는 문제 하나를 끝까지 따라갑니다. 면접관이 말합니다.

> 카드 결제 기록이 시각 순서대로 있습니다. 하나는 `[시각(분), 카드, 금액]` 입니다. **같은 카드로 같은 금액이 10분 안에 또 나온 결제**를 모두 찾아 주세요.

가장 좋은 첫마디는 무엇인가요?', '잘못 알아들었다면 지금 드러나는 것이 가장 쌉니다. 어느 말을 들으면 면접관이 "아니요, 그게 아니라" 라고 할 수 있을까요?', NULL, NULL, '[]', 'choice', '["\\"네, 알겠습니다. 바로 코드를 써 보겠습니다.\\"", "\\"비슷한 문제를 풀어 본 적이 있어서 금방 할 수 있습니다.\\"", "\\"잠시만요. 가장 빠른 방법부터 조용히 생각해 보겠습니다.\\"", "\\"3분, 8분, 20분에 같은 결제면 8분 것만 찾으면 되나요?\\""]', 3, '**작은 예시로 되묻는 것**은 두 가지를 한꺼번에 합니다. 내가 알아들은 것을 보여 주고, 빈 곳(8분과 20분은 12분 차이라 아님, 첫 번째 것은 넣지 않음)을 확인합니다. "알겠습니다" 만 하면 서로 다르게 알아들은 것을 30분 뒤에 알게 됩니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1844 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1844, 2, '한 문제를 푸는 동안의 말', '앞의 문제를 푸는 동안 지원자가 한 말입니다. **나온 차례**대로 놓으세요.', '느린 방법을 말한 다음에야 무엇을 줄일지 말할 수 있고, 동의를 얻은 다음에 쓰기 시작하고, 다 쓴 다음에야 따라가 볼 수 있습니다.', NULL, NULL, '[]', 'order', '["\\"(쓰면서) 이 줄은 견준 다음에 둡니다. 먼저 바꾸면 늘 0분 차이가 되니까요.\\"", "\\"같은 카드와 금액을 매번 앞에서 찾고 있네요. 마지막 시각만 적어 두면 되겠습니다.\\"", "\\"그러면 한 번만 훑으니 n 에 비례합니다. 이렇게 써도 될까요?\\"", "\\"3분, 13분, 24분으로 따라가 볼게요. 13분만 나오고 24분은 11분 차이라 안 나옵니다.\\"", "\\"딱 10분 차이도 넣을까요? 넣는 것으로 하겠습니다.\\"", "\\"먼저 모든 쌍을 견주면 됩니다. n 개면 n² 이라 10만 개에서는 느립니다.\\""]', NULL, '한 말은 여섯 마디뿐입니다. **되묻기, 느린 답, 낭비, 고른 방법과 동의, 조심할 줄, 따라가기**입니다. 쉬지 않고 말할 필요는 없습니다. 생각이 **바뀌는 곳**마다 한마디면 면접관이 따라올 수 있습니다.', '[4, 5, 1, 2, 0, 3]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1844 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1844, 3, '쓰는 동안 하는 말', '코드를 쓰는 중입니다. 면접관에게 **도움이 되는** 말은 무엇인가요?', '면접관도 화면을 보고 있습니다. 화면에 없는 것은 무엇인가요?', NULL, NULL, '[]', 'choice', '["\\"여기서 for 를 쓰고, 콜론을 찍고, 다음 줄로 갑니다.\\"", "\\"키를 카드와 금액으로 묶습니다. 카드만 쓰면 다른 금액도 걸려서요.\\"", "\\"음, 이게 맞나, 아닌 것 같은데, 일단 이렇게 해 볼게요.\\"", "\\"지금 집중해야 하니 다 쓰고 나서 한 번에 말씀드릴게요.\\""]', 1, '화면에 보이는 것을 읽어 주는 대신 **까닭**을 말합니다. "왜 이것을 키로 하는지", "왜 이 차례인지" 는 코드에 없습니다. 몇 분 집중하고 싶다면 "이 함수만 쓰고 설명할게요" 라고 먼저 말하면 됩니다. 끝까지 조용하면 중간에 도와줄 수도 없습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1844 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1844, 4, '면접관이 한마디 던졌다', '쓰던 중에 면접관이 묻습니다. "키에 **시각도 넣으셨네요.** 왜 넣으셨어요?" 별생각 없이 넣은 것이었습니다. 어떻게 할까요?', '시각까지 키에 넣으면 3분 결제와 8분 결제는 같은 키인가요?', NULL, NULL, '[]', 'choice', '["\\"넣으면 어떻게 되는지 볼게요.\\" 하고 예시로 따라간다", "\\"그편이 더 정확할 것 같아서요.\\" 하고 이어서 쓴다", "\\"지적 감사합니다.\\" 하고 까닭은 몰라도 바로 지운다", "\\"의도한 것입니다.\\" 하고 다 쓴 뒤 결과로 보여 준다"]', 0, '면접관의 질문은 대개 **알려 주는 말**입니다. 예시로 따라가 보면 3분과 8분의 키가 달라 아무것도 찾지 못한다는 것을 스스로 알게 됩니다. 까닭 없이 지우면 고친 것은 맞아도 이해했는지 알 수 없습니다. 일부러 맞는 코드를 두고 묻는 면접관도 있으니, 지우기 전에 확인부터 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1844 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1844, 5, '비용을 끝까지 말하기', '"O(n) 입니다" 에서 멈추면 "n 이 무엇인가요?" 가 돌아옵니다. 앞의 문제를 한 번 훑으며 푼 코드의 비용을 **끝까지** 말해 보세요.', '딕셔너리에는 무엇마다 하나씩 들어가나요? 같은 카드로 같은 금액을 천 번 내면 몇 칸인가요?', NULL, NULL, '[]', 'fill', '["서로 다른 (카드, 금액) 의 수", "O(n²)", "결제의 수", "시각의 최댓값", "O(n)"]', NULL, '**n 이 무엇인지, 왜 그런지, 메모리는 얼마인지**까지 한 문장입니다. 메모리는 가장 나쁠 때 결제 수만큼이지만, "서로 다른 (카드, 금액) 만큼" 이라고 하면 더 정확합니다. 여기까지 말하면 "하루 지난 것은 지울 수 있나요?" 같은 다음 질문도 스스로 꺼낼 수 있습니다.', '[2, 4, 0]', '"n 은 {0} 입니다. 결제마다 딕셔너리를 한 번 찾으니 시간은 {1} 이고, 메모리는 {2} 만큼 듭니다."', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1844 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1844, 6, '내 말로 적어 보기', '> 카드 결제 기록이 시각 순서대로 있습니다. 하나는 `[시각(분), 카드, 금액]` 입니다. **같은 카드로 같은 금액이 10분 안에 또 나온 결제**를 모두 찾아 주세요.

이렇게 풀기로 했습니다.

```python
def doubled(payments):
    last = {}                          # (카드, 금액) -> 마지막 시각
    found = []
    for time, card, amount in payments:
        key = (card, amount)
        if key in last and time - last[key] <= 10:
            found.append([time, card, amount])
        last[key] = time
    return found
```

면접관에게 할 말을 `talk.md` 에 **말하듯이** 적으세요. 앞의 문제에 나온 말을 그대로 옮기지 말고 내 말로 바꿔 보세요.

- `되물을 것`: 한 줄에 하나씩 **두 줄 이상**. 줄마다 물음표(`?`)로 끝납니다
- `느린 답`: **20글자 이상**. `O(` 로 시작하는 비용이 들어갑니다
- `고른 방법`: 왜 빨라지는지까지 **40글자 이상**
- `비용`: `시간` 과 `메모리` 라는 낱말이 모두 들어갑니다
- `따라가 볼 입력`: 한 줄에 하나씩 **두 줄 이상**. 줄마다 숫자(0 ~ 9)가 있습니다

글자 수는 빈칸을 빼고 세고, `실행` 을 누르면 부분마다 세어 줍니다. 말이 맞는지는 채점하지 않습니다. 이 글은 다른 문제로 넘어가면 **사라지니** 남기고 싶으면 내 메모에 복사해 두세요.', '되물을 것은 "답이 달라지는 것" 을 고르세요. 딱 10분이면? 기록이 비어 있으면? 세 번 이어지면 몇 개를 찾나요? 따라가 볼 입력은 그 물음의 답을 확인하는 것이면 좋습니다.', '# 아래는 예시다. 그대로 넣어도 채점은 통과하지만, 내 말로 적는 것이 이 문제의 전부다
# 답에 따라 코드가 달라지는 것만 묻는다
```edit /root/interview/talk.md
 ## 되물을 것
+딱 10분 차이도 넣나요?
+세 번 이어지면 뒤의 두 개를 모두 찾나요?
```
# 느린 답과 그 비용, 그리고 무엇이 낭비인지
```edit /root/interview/talk.md
 ## 느린 답
+결제마다 앞의 결제를 모두 훑어 같은 것을 찾으면 됩니다. O(n²) 이라 10만 개면 느립니다.
 
 ## 고른 방법
+앞에서 찾는 것은 같은 카드와 금액의 마지막 시각 하나뿐입니다. 그것만 딕셔너리에 적어 두면 다시 훑지 않아도 됩니다.
```
# n 이 무엇인지부터 말한다. 입력은 되물은 것을 확인하는 것으로 고른다
```edit /root/interview/talk.md
 ## 비용
+n 이 결제 수일 때 시간은 O(n) 이고, 메모리는 서로 다른 카드와 금액의 수만큼 듭니다.
 
 ## 따라가 볼 입력
+3분, 13분, 24분에 같은 결제: 13분만 나온다
+3분에 카드는 같고 금액이 다른 둘: 아무것도 안 나온다
```
python3 /root/interview/count.py /root/interview/talk.md
# 이제 화면을 가리고 소리 내어 말해 본다. 휴대폰으로 녹음해 들으면 말이 끊기는 곳이 드러난다. 모의 인터뷰에서도 이 다섯 가지를 차례로 말한다', '["sh", "-c", "echo aW1wb3J0IGpzb24sIG9zLCByYW5kb20sIHNodXRpbCwgc3lzLCBnbG9iCm9zLnVtYXNrKDBvMDIyKQpyID0gcmFuZG9tLlJhbmRvbSgpCmZvciBwIGluIGdsb2IuZ2xvYignL3Zhci90bXAvLmxhYl8qJyk6IG9zLnJlbW92ZShwKQpkZWYgcHV0KHBhdGgsIHRleHQsIG1vZGU9MG82NDQpOgogICAgb3MubWFrZWRpcnMob3MucGF0aC5kaXJuYW1lKHBhdGgpLCBleGlzdF9vaz1UcnVlKQogICAgb3BlbihwYXRoLCAndycpLndyaXRlKHRleHQpOyBvcy5jaG1vZChwYXRoLCBtb2RlKQpkZWYgYW5zKG5hbWUsIHYpOiBwdXQoJy92YXIvdG1wLy5sYWJfJyArIG5hbWUsIHYgaWYgaXNpbnN0YW5jZSh2LCBzdHIpIGVsc2UganNvbi5kdW1wcyh2LCBlbnN1cmVfYXNjaWk9RmFsc2UpKQpkZWYgZnJlc2goKnBzKToKICAgIGZvciBwIGluIHBzOgogICAgICAgIHNodXRpbC5ybXRyZWUocCkgaWYgb3MucGF0aC5pc2RpcihwKSBlbHNlIG9zLnBhdGguZXhpc3RzKHApIGFuZCBvcy5yZW1vdmUocCkKZnJlc2goIi9yb290L2ludGVydmlldyIpCnB1dCgiL3Jvb3QvaW50ZXJ2aWV3L2NvdW50LnB5IiwgJ2ltcG9ydCByZSwgc3lzXG5kZWYgYm9keShwKTpcbiAgICByZXR1cm4gcmUuc3ViKHJcJzwhLS0uKj8tLT5cJywgXCdcJywgb3BlbihwLCBlbmNvZGluZz1cJ3V0Zi04XCcpLnJlYWQoKSwgZmxhZ3M9cmUuUylcbmRlZiBzaXplKHQpOiByZXR1cm4gbGVuKHJlLnN1YihyXCdcXHNcJywgXCdcJywgdCkpXG5kZWYgcGFydHModCk6XG4gICAgIyBcJyMjIOygnOuqqVwnIOyVhOuemOydmCDquIBcbiAgICB4ID0gcmUuc3BsaXQoclwnKD9tKV4jI1sgXFx0XSsoLis/KVsgXFx0XSokXCcsIHQpXG4gICAgcmV0dXJuIGxpc3QoemlwKHhbMTo6Ml0sIFt2LnN0cmlwKCkgZm9yIHYgaW4geFsyOjoyXV0pKVxuXG50ID0gYm9keShzeXMuYXJndlsxXSlcbmZvciBuYW1lLCB0ZXh0IGluIHBhcnRzKHQpIG9yIFsoXCfquIAg7KCE7LK0XCcsIHQpXTpcbiAgICBwcmludChmXCd7bmFtZX06IHtzaXplKHRleHQpfeq4gOyekCwg7Iir7J6QIHtsZW4ocmUuZmluZGFsbCgiWzAtOV0rIiwgdGV4dCkpfeqwnCwgIuyggOuKlC/soJzqsIAiIHtsZW4ocmUuZmluZGFsbCgiKD88IVvqsIAt7Z6jXSkoPzrsoIDripR87KCc6rCAKSIsIHRleHQpKX3rsohcJylcbnByaW50KGZcJ+uqqOuRkCB7c2l6ZSgiIi5qb2luKHggZm9yIF8sIHggaW4gcGFydHModCkpIG9yIHQpfeq4gOyekCAo67mI7Lm47J2AIOyEuOyngCDslYrsnYwpXCcpXG4nKQpwdXQoIi9yb290L2ludGVydmlldy90YWxrLm1kIiwgJyMg6rKw7KCcIOusuOygnOulvCDtkbjripQg64+Z7JWIIO2VoCDrp5BcblxuIyMg65CY66y87J2EIOqyg1xuXG4jIyDripDrprAg64u1XG5cbiMjIOqzoOuluCDrsKnrspVcblxuIyMg67mE7JqpXG5cbiMjIOuUsOudvOqwgCDrs7wg7J6F66ClXG4nKQ== | base64 -d | python3 -"]', '["sh", "-c", "( python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/talk.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nx = [l.strip() for l in p.get(\\"되물을 것\\", \\"\\").splitlines() if l.strip()]\\nsys.exit(not (len(x) >= 2 and all(l.endswith(\\"?\\") and size(l) > 1 for l in x)))\\nPY\\n ) && ( python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/talk.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nx = p.get(\\"느린 답\\", \\"\\")\\nsys.exit(not (size(x) >= 20 and \\"O(\\" in x))\\nPY\\n ) && ( python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/talk.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nsys.exit(size(p.get(\\"고른 방법\\", \\"\\")) < 40)\\nPY\\n ) && ( python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/talk.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nx = p.get(\\"비용\\", \\"\\")\\nsys.exit(not (\\"시간\\" in x and \\"메모리\\" in x))\\nPY\\n ) && ( python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/talk.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nx = [l for l in p.get(\\"따라가 볼 입력\\", \\"\\").splitlines() if l.strip()]\\nsys.exit(not (len(x) >= 2 and all(re.search(\\"[0-9]\\", l) for l in x)))\\nPY\\n )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "되물을 것이 두 줄 이상이고 줄마다 물음표로 끝난다", "cmd": ["sh", "-c", "python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/talk.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nx = [l.strip() for l in p.get(\\"되물을 것\\", \\"\\").splitlines() if l.strip()]\\nsys.exit(not (len(x) >= 2 and all(l.endswith(\\"?\\") and size(l) > 1 for l in x)))\\nPY\\n"]}, {"label": "느린 답이 20글자 이상이고 O( 가 있다", "cmd": ["sh", "-c", "python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/talk.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nx = p.get(\\"느린 답\\", \\"\\")\\nsys.exit(not (size(x) >= 20 and \\"O(\\" in x))\\nPY\\n"]}, {"label": "고른 방법이 40글자 이상이다", "cmd": ["sh", "-c", "python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/talk.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nsys.exit(size(p.get(\\"고른 방법\\", \\"\\")) < 40)\\nPY\\n"]}, {"label": "비용에 시간과 메모리가 모두 있다", "cmd": ["sh", "-c", "python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/talk.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nx = p.get(\\"비용\\", \\"\\")\\nsys.exit(not (\\"시간\\" in x and \\"메모리\\" in x))\\nPY\\n"]}, {"label": "따라가 볼 입력이 두 줄 이상이고 줄마다 숫자가 있다", "cmd": ["sh", "-c", "python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/talk.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nx = [l for l in p.get(\\"따라가 볼 입력\\", \\"\\").splitlines() if l.strip()]\\nsys.exit(not (len(x) >= 2 and all(re.search(\\"[0-9]\\", l) for l in x)))\\nPY\\n"]}]', '[{"title": "Tech Interview Handbook: Coding interview techniques", "url": "https://www.techinterviewhandbook.org/coding-interview-techniques/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1844 AND order_index = 6);

ALTER TABLE quest ADD COLUMN IF NOT EXISTS code_editor JSON NULL;
UPDATE quest SET code_editor = '{"kind": "file", "files": ["/root/interview/talk.md"], "runs": ["python3 /root/interview/count.py /root/interview/talk.md"]}' WHERE quest_set_id = 1844 AND order_index = 6;
