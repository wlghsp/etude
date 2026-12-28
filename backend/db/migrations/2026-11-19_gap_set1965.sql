-- 세트 1965. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1965.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1965, '설계 한 장 쓰기: 작은 서비스를 골라 숫자, 요청의 길, 버린 방법, 무너질 때까지 적기', '읽고 고르는 것과 빈 종이에 쓰는 것은 다릅니다. 작은 서비스를 하나 골라 **한 장**으로 설계합니다. 채점은 칸과 길이처럼 셀 수 있는 것만 보고, 내용은 풀이의 점검표로 스스로 확인합니다.', 'linux', '시스템 설계'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1965);
UPDATE quest_set SET display_order = 0, unit_id = (SELECT id FROM unit WHERE id = 256), icon = '📝' WHERE id = 1965;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '설계 면접이나 회의에서 빈 화이트보드 앞에 섰을 때, 무엇부터 적을지 망설이지 않고 한 장을 채울 수 있어요.' WHERE id = 1965;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1965, 1, '만들지 않을 것을 적는 까닭', '설계 한 장에 "만들지 않을 것: 결제, 좌석 그림" 이라고 적었습니다. 이 줄이 가장 크게 해 주는 일은 무엇일까요?', '이 줄이 없으면 읽는 사람은 결제에 대해 어떻게 생각할까요?', NULL, NULL, '[]', 'choice', '["잊은 것인지 일부러 뺀 것인지 읽는 사람이 묻지 않아도 되게 한다", "일이 적어 보이게 해서 승인을 쉽게 받는다", "나중에 만들 기능의 순서를 미리 정해 두어 다음 회의에서 다시 이야기하지 않게 한다", "결제를 맡을 다른 팀에게 일을 넘겼다는 기록이 된다"]', 0, '적지 않으면 읽는 사람은 **잊었는지 뺐는지** 알 수 없습니다. 적어 두면 "결제가 정말 필요 없나요?" 라는 이야기를 만들기 전에 할 수 있습니다. 설계 면접에서도 "결제는 빼고 예약까지만 하겠습니다. 괜찮을까요?" 라고 먼저 말하면 시간을 어디에 쓸지 함께 정하게 됩니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1965 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1965, 2, '숫자 한 줄을 만드는 법', '도서관 좌석 예약입니다. 좌석은 200개, 하루에 한 좌석을 10번쯤 예약하고, 예약의 절반이 문을 여는 아침 **30분**에 몰린다고 어림합니다.', '하루 전체를 먼저 구하고, 몰리는 때의 몫을 그 시간의 초로 나눕니다. 30분은 1,800초입니다.', NULL, NULL, '[]', 'fill', '["2,000", "200", "1,000", "0.6", "33", "6"]', NULL, '200 × 10 = **2,000건**, 그 절반은 **1,000건**, 1,000 ÷ 1,800 ≈ **0.6건**입니다. 33 은 1,000을 30(분)으로 나눈 값으로 1분에 들어오는 수입니다.

1초에 0.6건이면 서버 한 대와 DB 하나로 충분합니다. 숫자 한 줄이 **큐도 샤드도 필요 없다**는 결론까지 데려다줍니다.', '[0, 2, 3]', '하루 예약은 {0}건, 아침 30분에는 {1}건이므로 1초에 약 {2}건이다.', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1965 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1965, 3, '설계 한 장', '셋 가운데 하나를 골라 `design.md` 를 채우세요. 떠오르는 다른 작은 서비스도 좋습니다.

- 도서관 좌석 예약
- 동네 빵집의 "남은 빵" 알림
- 아파트 택배 도착 알림

칸마다 이렇게 씁니다.

- `무엇을 만드나`: 누가 무엇을 하는지. **15 ~ 100글자**
- `만들지 않을 것`: **5글자 이상**
- `숫자`: 하루에 몇 건, 바쁠 때 1초에 몇 건, 1년에 얼마나 쌓이는지처럼 **3줄 이상**. 줄마다 숫자가 있어야 합니다. 어림이면 됩니다
- `요청이 지나는 길`: 가장 중요한 요청 하나가 지나는 곳. `1.` `2.` 처럼 번호를 붙여 **3 ~ 8줄**, 줄마다 5글자 이상
- `버린 방법`: 생각했지만 고르지 않은 것과 까닭. **30글자 이상**

글자 수는 빈칸을 빼고 셉니다. 내용이 좋은지는 채점하지 않습니다.

이 글은 **다음 문제로 넘어가면 사라집니다.** 채점이 끝나면 내 메모에 복사해 두세요.', '숫자를 먼저 채우세요. 숫자가 작으면 요청의 길이 짧아집니다. 모르는 숫자는 "좌석 200개라고 치면" 처럼 가정을 적고 시작합니다.', '# 아래는 도서관 좌석 예약의 예시다. 그대로 넣어도 채점은 통과하지만, 내 말로 쓰는 것이 이 문제의 전부다
# 누가 무엇을 하는지, 그리고 일부러 빼는 것
```edit /root/interview/design.md
 ## 무엇을 만드나
+도서관에 가는 사람이 휴대폰으로 빈 좌석을 보고 한 자리를 예약한다.
```
```edit /root/interview/design.md
 ## 만들지 않을 것
+결제, 좌석 배치도 그리기
```
# 하루 -> 바쁠 때 1초 -> 1년에 쌓이는 양의 차례로 셈한다. 가정을 함께 적는다
```edit /root/interview/design.md
 ## 숫자
+하루 예약: 좌석 200개 x 10번 = 2,000건
+바쁠 때: 아침 30분에 절반, 1,000 / 1,800초 = 1초에 0.6건
+쌓이는 양: 한 건 200바이트, 1년에 약 150MB
```
# 가장 중요한 요청 하나만 따라간다. 두 사람이 같은 자리를 누르는 일이 2번에서 막힌다
```edit /root/interview/design.md
-1.
-2.
-3.
+1. 휴대폰이 좌석 번호와 시간을 서버에 보낸다
+2. 서버가 예약 표에 한 줄을 넣는다. 좌석과 시간의 짝은 하나만 들어간다
+3. 이미 있으면 "방금 나갔어요" 와 빈 좌석 목록을 답한다
+4. 들어갔으면 예약 번호를 답한다
```
# 버린 까닭에 위에서 셈한 숫자를 가져다 쓴다
```edit /root/interview/design.md
 ## 버린 방법
+Redis 로 좌석을 잠그는 방법. 1초에 0.6건이라 DB 의 유일 조건으로 충분하고, 잠금이 풀리지 않는 일을 걱정하지 않아도 된다.
```
python3 /root/interview/count.py /root/interview/design.md

# 스스로 점검하기
# - 숫자가 설계를 바꾸었나? 숫자를 지워도 똑같은 설계라면 숫자를 다시 본다
# - 같은 요청이 두 번 오면, 두 사람이 동시에 누르면 어떻게 되는지 길에서 보이나?
# - 상자마다 "이것이 없으면 무엇이 안 되나" 에 답할 수 있나?', '["sh", "-c", "echo aW1wb3J0IGpzb24sIG9zLCByYW5kb20sIHNodXRpbCwgc3lzLCBnbG9iCm9zLnVtYXNrKDBvMDIyKQpyID0gcmFuZG9tLlJhbmRvbSgpCmZvciBwIGluIGdsb2IuZ2xvYignL3Zhci90bXAvLmxhYl8qJyk6IG9zLnJlbW92ZShwKQpkZWYgcHV0KHBhdGgsIHRleHQsIG1vZGU9MG82NDQpOgogICAgb3MubWFrZWRpcnMob3MucGF0aC5kaXJuYW1lKHBhdGgpLCBleGlzdF9vaz1UcnVlKQogICAgb3BlbihwYXRoLCAndycpLndyaXRlKHRleHQpOyBvcy5jaG1vZChwYXRoLCBtb2RlKQpkZWYgYW5zKG5hbWUsIHYpOiBwdXQoJy92YXIvdG1wLy5sYWJfJyArIG5hbWUsIHYgaWYgaXNpbnN0YW5jZSh2LCBzdHIpIGVsc2UganNvbi5kdW1wcyh2LCBlbnN1cmVfYXNjaWk9RmFsc2UpKQpkZWYgZnJlc2goKnBzKToKICAgIGZvciBwIGluIHBzOgogICAgICAgIHNodXRpbC5ybXRyZWUocCkgaWYgb3MucGF0aC5pc2RpcihwKSBlbHNlIG9zLnBhdGguZXhpc3RzKHApIGFuZCBvcy5yZW1vdmUocCkKZnJlc2goIi9yb290L2ludGVydmlldyIpCnB1dCgiL3Jvb3QvaW50ZXJ2aWV3L2NvdW50LnB5IiwgJ2ltcG9ydCByZSwgc3lzXG5kZWYgYm9keShwKTpcbiAgICByZXR1cm4gcmUuc3ViKHJcJzwhLS0uKj8tLT5cJywgXCdcJywgb3BlbihwLCBlbmNvZGluZz1cJ3V0Zi04XCcpLnJlYWQoKSwgZmxhZ3M9cmUuUylcbmRlZiBzaXplKHQpOiByZXR1cm4gbGVuKHJlLnN1YihyXCdcXHNcJywgXCdcJywgdCkpXG5kZWYgcGFydHModCk6XG4gICAgIyBcJyMjIOygnOuqqVwnIOyVhOuemOydmCDquIBcbiAgICB4ID0gcmUuc3BsaXQoclwnKD9tKV4jI1sgXFx0XSsoLis/KVsgXFx0XSokXCcsIHQpXG4gICAgcmV0dXJuIGxpc3QoemlwKHhbMTo6Ml0sIFt2LnN0cmlwKCkgZm9yIHYgaW4geFsyOjoyXV0pKVxuXG50ID0gYm9keShzeXMuYXJndlsxXSlcbmZvciBuYW1lLCB0ZXh0IGluIHBhcnRzKHQpIG9yIFsoXCfquIAg7KCE7LK0XCcsIHQpXTpcbiAgICBwcmludChmXCd7bmFtZX06IHtzaXplKHRleHQpfeq4gOyekCwg7Iir7J6QIHtsZW4ocmUuZmluZGFsbCgiWzAtOV0rIiwgdGV4dCkpfeqwnCwgIuyggOuKlC/soJzqsIAiIHtsZW4ocmUuZmluZGFsbCgiKD88IVvqsIAt7Z6jXSkoPzrsoIDripR87KCc6rCAKSIsIHRleHQpKX3rsohcJylcbnByaW50KGZcJ+uqqOuRkCB7c2l6ZSgiIi5qb2luKHggZm9yIF8sIHggaW4gcGFydHModCkpIG9yIHQpfeq4gOyekCAo67mI7Lm47J2AIOyEuOyngCDslYrsnYwpXCcpXG4nKQpwdXQoIi9yb290L2ludGVydmlldy9kZXNpZ24ubWQiLCAnIyDshKTqs4Qg7ZWcIOyepVxuXG4jIyDrrLTsl4fsnYQg66eM65Oc64KYXG5cbiMjIOunjOuTpOyngCDslYrsnYQg6rKDXG5cbiMjIOyIq+yekFxuXG4jIyDsmpTssq3snbQg7KeA64KY64qUIOq4uFxuMS5cbjIuXG4zLlxuXG4jIyDrsoTrprAg67Cp67KVXG4nKQ== | base64 -d | python3 -"]', '["sh", "-c", "( python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/design.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nsys.exit(not 15 <= size(p.get(\\"무엇을 만드나\\", \\"\\")) <= 100)\\nPY\\n ) && ( python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/design.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nsys.exit(size(p.get(\\"만들지 않을 것\\", \\"\\")) < 5)\\nPY\\n ) && ( python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/design.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nx = [l for l in p.get(\\"숫자\\", \\"\\").splitlines() if l.strip()]\\nsys.exit(not (len(x) >= 3 and all(re.search(\\"[0-9]\\", re.sub(r\\"^\\\\s*[0-9]+[.)]\\\\s\\", \\"\\", l)) for l in x)))\\nPY\\n ) && ( python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/design.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nx = [l for l in p.get(\\"요청이 지나는 길\\", \\"\\").splitlines() if l.strip()]\\nm = [re.match(r\\"\\\\s*[0-9]+[.)](.*)\\", l) for l in x]\\nsys.exit(not (3 <= len(x) <= 8 and all(a and size(a.group(1)) >= 5 for a in m)))\\nPY\\n ) && ( python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/design.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nsys.exit(size(p.get(\\"버린 방법\\", \\"\\")) < 30)\\nPY\\n )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "무엇을 만드나가 15 ~ 100글자다", "cmd": ["sh", "-c", "python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/design.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nsys.exit(not 15 <= size(p.get(\\"무엇을 만드나\\", \\"\\")) <= 100)\\nPY\\n"]}, {"label": "만들지 않을 것을 5글자 이상 썼다", "cmd": ["sh", "-c", "python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/design.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nsys.exit(size(p.get(\\"만들지 않을 것\\", \\"\\")) < 5)\\nPY\\n"]}, {"label": "숫자가 3줄 이상이고 줄마다 숫자가 있다", "cmd": ["sh", "-c", "python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/design.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nx = [l for l in p.get(\\"숫자\\", \\"\\").splitlines() if l.strip()]\\nsys.exit(not (len(x) >= 3 and all(re.search(\\"[0-9]\\", re.sub(r\\"^\\\\s*[0-9]+[.)]\\\\s\\", \\"\\", l)) for l in x)))\\nPY\\n"]}, {"label": "요청이 지나는 길이 3 ~ 8줄이고 줄마다 5글자 이상이다", "cmd": ["sh", "-c", "python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/design.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nx = [l for l in p.get(\\"요청이 지나는 길\\", \\"\\").splitlines() if l.strip()]\\nm = [re.match(r\\"\\\\s*[0-9]+[.)](.*)\\", l) for l in x]\\nsys.exit(not (3 <= len(x) <= 8 and all(a and size(a.group(1)) >= 5 for a in m)))\\nPY\\n"]}, {"label": "버린 방법을 30글자 이상 썼다", "cmd": ["sh", "-c", "python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/design.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nsys.exit(size(p.get(\\"버린 방법\\", \\"\\")) < 30)\\nPY\\n"]}]', '[{"title": "Design Docs at Google", "url": "https://www.industrialempathy.com/posts/design-docs-at-google/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1965 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1965, 4, '무너지면, 열 배가 되면, 아직 모르는 것', '앞에서 고른 서비스의 뒷장입니다. `after.md` 를 채우세요.

- `무너지면`: 요청이 지나는 길의 부품이 멈췄을 때를 **3줄 이상**. 줄마다 `무엇이 멈추면 | 손님에게 보이는 것 | 그때 할 일` 처럼 `|` 로 세 칸을 나누고, 칸마다 **4글자 이상** 씁니다
- `열 배가 되면`: 숫자가 열 배일 때 가장 먼저 막히는 곳 하나와 고칠 방법. **30글자 이상**이고 숫자가 하나 이상
- `아직 모르는 것`: 만들기 전에 누군가에게 물어야 할 질문을 **2줄 이상**. 줄마다 물음표(`?`)로 끝납니다

이 글은 **다음 문제로 넘어가면 사라집니다.** 채점이 끝나면 내 메모에 복사해 두세요.', '"손님에게 보이는 것" 이 이 표의 핵심입니다. 요청의 길을 한 줄씩 짚으며 "여기가 멈추면 화면에 무엇이 뜨지?" 를 물어보세요.', '# 아래는 예시다. 내가 고른 서비스로 바꿔 쓴다
# 길의 부품을 하나씩 멈춰 본다. 가운데 칸은 "오류가 난다" 가 아니라 손님이 보는 화면이다
```edit /root/interview/after.md
 ## 무너지면
+DB 가 멈추면 | 예약도 조회도 안 되고 안내 글만 보인다 | 예비 DB 로 바꾸고 입구에 종이 명단을 둔다
+서버가 멈추면 | 화면이 열리지 않는다 | 두 대를 두고 한 대를 자동으로 뺀다
+알림 회사가 멈추면 | 예약은 되고 알림만 늦게 온다 | 표에 쌓아 두고 다시 보낸다
```
# 앞에서 셈한 숫자에 10을 곱한다. 모두 고치려 하지 말고 가장 먼저 막히는 곳 하나만
```edit /root/interview/after.md
 ## 열 배가 되면
+1초에 6건이라 예약은 그대로 버틴다. 먼저 막히는 것은 빈 좌석을 새로 고치는 조회다.
+1초에 수백 번이 되면 3초 동안 캐시에 둔다.
```
# 답에 따라 설계가 달라지는 질문이 좋은 질문이다
```edit /root/interview/after.md
 ## 아직 모르는 것
+한 사람이 하루에 몇 번까지 예약할 수 있나요?
+오지 않은 사람의 자리는 몇 분 뒤에 풀어야 하나요?
```
python3 /root/interview/count.py /root/interview/after.md

# 스스로 점검하기
# - 멈춰도 되는 부품과 안 되는 부품이 다르게 다뤄졌나?
# - 누군가에게 5분 동안 소리 내어 설명해 본다. 막힌 곳이 다음에 공부할 곳이다', '["sh", "-c", "echo aW1wb3J0IGpzb24sIG9zLCByYW5kb20sIHNodXRpbCwgc3lzLCBnbG9iCm9zLnVtYXNrKDBvMDIyKQpyID0gcmFuZG9tLlJhbmRvbSgpCmZvciBwIGluIGdsb2IuZ2xvYignL3Zhci90bXAvLmxhYl8qJyk6IG9zLnJlbW92ZShwKQpkZWYgcHV0KHBhdGgsIHRleHQsIG1vZGU9MG82NDQpOgogICAgb3MubWFrZWRpcnMob3MucGF0aC5kaXJuYW1lKHBhdGgpLCBleGlzdF9vaz1UcnVlKQogICAgb3BlbihwYXRoLCAndycpLndyaXRlKHRleHQpOyBvcy5jaG1vZChwYXRoLCBtb2RlKQpkZWYgYW5zKG5hbWUsIHYpOiBwdXQoJy92YXIvdG1wLy5sYWJfJyArIG5hbWUsIHYgaWYgaXNpbnN0YW5jZSh2LCBzdHIpIGVsc2UganNvbi5kdW1wcyh2LCBlbnN1cmVfYXNjaWk9RmFsc2UpKQpkZWYgZnJlc2goKnBzKToKICAgIGZvciBwIGluIHBzOgogICAgICAgIHNodXRpbC5ybXRyZWUocCkgaWYgb3MucGF0aC5pc2RpcihwKSBlbHNlIG9zLnBhdGguZXhpc3RzKHApIGFuZCBvcy5yZW1vdmUocCkKZnJlc2goIi9yb290L2ludGVydmlldyIpCnB1dCgiL3Jvb3QvaW50ZXJ2aWV3L2NvdW50LnB5IiwgJ2ltcG9ydCByZSwgc3lzXG5kZWYgYm9keShwKTpcbiAgICByZXR1cm4gcmUuc3ViKHJcJzwhLS0uKj8tLT5cJywgXCdcJywgb3BlbihwLCBlbmNvZGluZz1cJ3V0Zi04XCcpLnJlYWQoKSwgZmxhZ3M9cmUuUylcbmRlZiBzaXplKHQpOiByZXR1cm4gbGVuKHJlLnN1YihyXCdcXHNcJywgXCdcJywgdCkpXG5kZWYgcGFydHModCk6XG4gICAgIyBcJyMjIOygnOuqqVwnIOyVhOuemOydmCDquIBcbiAgICB4ID0gcmUuc3BsaXQoclwnKD9tKV4jI1sgXFx0XSsoLis/KVsgXFx0XSokXCcsIHQpXG4gICAgcmV0dXJuIGxpc3QoemlwKHhbMTo6Ml0sIFt2LnN0cmlwKCkgZm9yIHYgaW4geFsyOjoyXV0pKVxuXG50ID0gYm9keShzeXMuYXJndlsxXSlcbmZvciBuYW1lLCB0ZXh0IGluIHBhcnRzKHQpIG9yIFsoXCfquIAg7KCE7LK0XCcsIHQpXTpcbiAgICBwcmludChmXCd7bmFtZX06IHtzaXplKHRleHQpfeq4gOyekCwg7Iir7J6QIHtsZW4ocmUuZmluZGFsbCgiWzAtOV0rIiwgdGV4dCkpfeqwnCwgIuyggOuKlC/soJzqsIAiIHtsZW4ocmUuZmluZGFsbCgiKD88IVvqsIAt7Z6jXSkoPzrsoIDripR87KCc6rCAKSIsIHRleHQpKX3rsohcJylcbnByaW50KGZcJ+uqqOuRkCB7c2l6ZSgiIi5qb2luKHggZm9yIF8sIHggaW4gcGFydHModCkpIG9yIHQpfeq4gOyekCAo67mI7Lm47J2AIOyEuOyngCDslYrsnYwpXCcpXG4nKQpwdXQoIi9yb290L2ludGVydmlldy9hZnRlci5tZCIsICc8IS0tIO2VnCDspITsl5Ag7ZWY64KY7JSpOiDrrLTsl4fsnbQg66mI7LaU66m0IHwg7IaQ64uY7JeQ6rKMIOuztOydtOuKlCDqsoMgfCDqt7jrlYwg7ZWgIOydvCAtLT5cblxuIyMg66y064SI7KeA66m0XG5cbiMjIOyXtCDrsLDqsIAg65CY66m0XG5cbiMjIOyVhOyngSDrqqjrpbTripQg6rKDXG4nKQ== | base64 -d | python3 -"]', '["sh", "-c", "( python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/after.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nx = [l.strip().strip(\\"|\\").split(\\"|\\") for l in p.get(\\"무너지면\\", \\"\\").splitlines() if l.strip()]\\nsys.exit(not (len(x) >= 3 and all(len(c) == 3 and all(size(v) >= 4 for v in c) for c in x)))\\nPY\\n ) && ( python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/after.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nt = p.get(\\"열 배가 되면\\", \\"\\")\\nsys.exit(not (size(t) >= 30 and re.search(\\"[0-9]\\", t)))\\nPY\\n ) && ( python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/after.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nx = [l.strip() for l in p.get(\\"아직 모르는 것\\", \\"\\").splitlines() if l.strip()]\\nsys.exit(not (len(x) >= 2 and all(l.endswith(\\"?\\") and size(l) >= 6 for l in x)))\\nPY\\n )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "무너지면이 3줄 이상이고 줄마다 세 칸이 찼다", "cmd": ["sh", "-c", "python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/after.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nx = [l.strip().strip(\\"|\\").split(\\"|\\") for l in p.get(\\"무너지면\\", \\"\\").splitlines() if l.strip()]\\nsys.exit(not (len(x) >= 3 and all(len(c) == 3 and all(size(v) >= 4 for v in c) for c in x)))\\nPY\\n"]}, {"label": "열 배가 되면이 30글자 이상이고 숫자가 있다", "cmd": ["sh", "-c", "python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/after.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nt = p.get(\\"열 배가 되면\\", \\"\\")\\nsys.exit(not (size(t) >= 30 and re.search(\\"[0-9]\\", t)))\\nPY\\n"]}, {"label": "아직 모르는 것이 2줄 이상이고 물음표로 끝난다", "cmd": ["sh", "-c", "python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/after.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nx = [l.strip() for l in p.get(\\"아직 모르는 것\\", \\"\\").splitlines() if l.strip()]\\nsys.exit(not (len(x) >= 2 and all(l.endswith(\\"?\\") and size(l) >= 6 for l in x)))\\nPY\\n"]}]', '[{"title": "Design Docs at Google", "url": "https://www.industrialempathy.com/posts/design-docs-at-google/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1965 AND order_index = 4);

ALTER TABLE quest ADD COLUMN IF NOT EXISTS code_editor JSON NULL;
UPDATE quest SET code_editor = '{"kind": "file", "files": ["/root/interview/design.md"], "runs": ["python3 /root/interview/count.py /root/interview/design.md"]}' WHERE quest_set_id = 1965 AND order_index = 3;
UPDATE quest SET code_editor = '{"kind": "file", "files": ["/root/interview/after.md"], "runs": ["python3 /root/interview/count.py /root/interview/after.md"]}' WHERE quest_set_id = 1965 AND order_index = 4;
