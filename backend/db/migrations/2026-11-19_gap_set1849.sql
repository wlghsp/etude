-- 세트 1849. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1849.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1849, '면접관 자리에 앉아 보기: 기록에 남는 말, 힌트의 값, 갈린 평가', '같은 45분을 건너편에서 봅니다. 면접관은 끝난 뒤 본 일을 적어 다른 면접관과 견줍니다. 어떤 행동이 근거로 남고 어떤 것은 남지 않는지 알면, 연습할 때 무엇을 보여야 할지 분명해집니다. 마지막에는 내 모의 인터뷰를 면접관처럼 적습니다.', 'linux', '코딩 인터뷰'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1849);
UPDATE quest_set SET display_order = 1054, unit_id = (SELECT id FROM unit WHERE id = 229), icon = '🪑' WHERE id = 1849;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '내 모의 인터뷰를 "잘했다, 못했다" 대신 본 일로 적어, 다음에 무엇을 바꿀지 하나로 정할 수 있어요.' WHERE id = 1849;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1849, 1, '기록에 남는 문장', '면접관은 끝난 뒤 다른 면접관에게 보여 줄 기록을 씁니다. 그 자리에 없던 사람이 읽고 **스스로 판단할 수 있는** 문장은 무엇인가요?', '읽는 사람이 "왜 그렇게 생각하셨어요?" 하고 되물어야 하나요?', NULL, NULL, '[]', 'choice', '["\\"빈 목록을 스스로 넣어 보고 0 으로 나누는 줄을 고침\\"", "\\"어려운 문제인데도 해결력이 뛰어나고 기본기가 탄탄했음\\"", "\\"조금 긴장했지만 끝까지 포기하지 않고 풀어냄\\"", "\\"가장 빠른 풀이를 이미 알고 있던 것으로 보임\\""]', 0, '빈 목록을 넣어 본 것은 **본 일**이라 누가 읽어도 같은 장면이 떠오릅니다. 나머지는 느낌이나 짐작이라 그 자리에 없던 사람은 믿을지 말지만 정할 수 있습니다. 거꾸로 말하면, 머릿속에서만 확인하고 넘어간 것은 **기록에 남지 않습니다.** 빈 목록을 생각했다면 "빈 목록이면 여기서 나누기가 0 이 되네요" 라고 소리 내어 말해야 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1849 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1849, 2, '이 기록에서 바꿀 것 하나', '어느 모의 인터뷰의 기록입니다.

```
 0분  문제를 다시 말하고 예시로 확인했다
 4분  방법과 비용을 말했다. 맞는 방향
 9분  면접관: "같은 값이 여러 번 나올 수도 있어요." 지원자: "네." 이어서 씀
21분  예시 하나의 답이 다르다. 출력문을 여섯 군데 넣음
33분  같은 값이 문제임을 알아챔. 자료구조를 바꿔 다시 씀
45분  예시 통과. 가장자리를 볼 시간이 없었다
```

이 지원자가 다음 모의에서 **딱 하나**만 바꾼다면 무엇이 가장 많은 시간을 돌려줄까요?', '21분부터의 일은 모두 어디에서 시작되었나요? 그때 이미 알 수 있었던 것이 있나요?', NULL, NULL, '[]', 'choice', '["틀리면 출력문을 넣는 대신 값을 손으로 적어 가며 따라간다", "끝나기 10분 전에는 쓰기를 멈추고 가장자리를 본다", "코드를 다시 쓰는 속도를 높이도록 쓰는 연습을 한다", "조건을 들으면 그 조건의 예시를 만들어 방법에 대 본다"]', 3, '9분에 `[2, 2, 5]` 같은 예시 하나를 방법에 대 봤다면 **24분**이 돌아옵니다. 21분의 헤맴도, 33분의 다시 쓰기도, 45분의 모자란 시간도 같은 뿌리입니다. 손으로 따라가기와 시간 떼어 두기도 좋은 버릇이지만 여기서는 뒤의 일을 조금 덜 아프게 할 뿐입니다. 기록을 볼 때는 가장 아팠던 때가 아니라 **그 일이 시작된 때**를 찾으세요.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1849 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1849, 3, '힌트를 받은 뒤', '지원자가 모든 쌍을 견주는 방법에서 막혔습니다. 면접관이 "**정렬하면** 뭐가 달라질까요?" 라고 했습니다. 네 지원자 모두 결국 맞는 코드를 냈습니다. 힌트를 받고도 **가장 높이** 볼 만한 것은 누구인가요?', '힌트는 한 걸음입니다. 그다음 걸음을 누가 걸었는지, 왜 되는지를 누가 말했는지 보세요.', NULL, NULL, '[]', 'choice', '["\\"아, 정렬이요.\\" 하고 값을 정렬해 놓은 뒤, 다음에는 무엇을 하면 되는지 물었다", "\\"저도 정렬을 생각했는데 느릴까 봐 말하지 않았어요.\\" 하고 정렬을 썼다", "\\"정렬하면 가까운 값끼리 붙으니, 이웃만 보면 되겠네요.\\" 하고 비용까지 말했다", "\\"네.\\" 하고 말없이 정렬을 써서 가장 빨리 맞는 코드를 냈다"]', 2, '힌트의 한 걸음을 받아 **나머지 걸음**(이웃만 보면 된다, 비용은 얼마다)을 스스로 갔습니다. 힌트를 받은 것 자체는 큰 흠이 아닙니다. 함께 일할 때도 한마디를 듣고 나아가는 사람과 일하고 싶으니까요. 말없이 빨리 낸 사람은 이해한 것인지 시킨 대로 한 것인지 알 수 없고, 생각했다는 말은 확인할 수 없습니다. 떠오른 방법은 자신이 없어도 **걱정과 함께** 먼저 꺼내세요. "정렬도 떠오르는데 n log n 이라 괜찮을까요?"', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1849 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1849, 4, '어느 칸에 적을까', '많은 회사가 몇 가지 칸으로 나눠 적습니다. 본 일마다 **가장 잘 보여 주는 칸**을 고르세요.', '무엇을 만들지 분명히 한 것인가요, 어떻게 풀지 정한 것인가요, 다 쓴 것이 맞는지 본 것인가요?', NULL, NULL, '[]', 'fill', '["코드의 모양: 이름과 나누기", "확인: 스스로 틀린 곳 찾기", "문제 이해: 빈 곳 메우기", "방법: 견주고 고르기", "태도: 자신감"]', NULL, '방법 칸은 **버린 것과 까닭**이 있어야 채워집니다. 바로 맞는 방법을 말하면 빠르지만 이 칸은 비기 쉽습니다. 확인 칸은 면접관이 "이 입력이면요?" 라고 묻기 **전에** 스스로 찾아야 채워집니다. 틀린 코드를 쓴 것은 흠이 되지만, 스스로 찾아 고친 것은 다른 칸을 채웁니다. 모의 뒤에 칸마다 한 줄씩 적을 것이 있는지 보면 무엇을 안 보여 줬는지 드러납니다.', '[3, 2, 1]', '"집합은 메모리가 크고, 정렬은 느리지만 자리를 덜 써요. 여기선 메모리가 넉넉하니 집합으로 할게요." → {0}
"며칠이 비어 있으면 0 으로 칠까요, 건너뛸까요?" → {1}
다 쓴 뒤 값이 하나뿐인 목록을 따라가 보고 `<` 를 `<=` 로 고쳤다 → {2}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1849 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1849, 5, '같은 일, 갈린 평가', '두 면접관이 같은 지원자를 이렇게 적었습니다.

- 가: "**느렸음.** 한 문제밖에 못 풀었다."
- 나: "**꼼꼼했음.** 규칙 세 가지를 물었고 스스로 버그 둘을 찾았다."

이 지원자가 다른 회사에서 같은 평가를 다시 받지 않으려면 무엇을 연습하는 것이 좋을까요? 물은 것과 찾은 것은 모두 문제에 꼭 필요한 것이었습니다.', '나가 적은 장점을 버리지 않으면서 가의 말도 나오지 않게 하려면, 시간을 어디서 줄여야 할까요?', NULL, NULL, '[]', 'choice', '["같은 차례를 지키며 아는 방법을 더 빨리 쓰는 연습을 한다", "물어볼 것을 하나로 줄이고 나머지는 짐작해서 쓴다", "확인은 면접관이 물을 때만 해서 두 문제를 시작한다", "한 문제만 풀게 되면 꼼꼼하게 보느라 그랬다고 미리 말해 둔다"]', 0, '묻기와 확인은 합쳐 몇 분이고, 덜어 내면 **틀린 것을 빨리 푸는 사람**이 됩니다. 줄일 수 있는 것은 이진 탐색이나 너비 우선 탐색처럼 이미 아는 것을 옮겨 쓰는 시간입니다. 눈을 감고도 쓸 만큼 익으면 같은 차례로 두 문제를 만납니다. 평가가 갈리면 어느 쪽이 맞나 따지기보다 **두 말이 함께 가리키는 곳**을 찾으세요.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1849 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1849, 6, '이야기의 가장 약한 곳', '행동 인터뷰에서 이런 답을 들었습니다.

"배포 전날 제가 부하 시험을 하자고 했습니다. 팀장은 일정 때문에 반대했지만 제가 설득해 하루를 미뤘습니다. 덕분에 큰 장애를 막았습니다."

면접관이 하나만 더 묻는다면, 이 이야기가 **정말 그런 이야기인지**를 가를 질문은 무엇인가요?', '이 답에서 사실로 보이는 말과 믿어 달라고 하는 말을 갈라 보세요.', NULL, NULL, '[]', 'choice', '["\\"부하 시험에는 어떤 도구를 쓰셨어요?\\"", "\\"팀장님은 그 뒤로 뭐라고 하셨어요?\\"", "\\"그때 팀은 몇 명이었고 얼마나 함께 일했나요?\\"", "\\"장애가 났을 거라는 건 무엇을 보고 아셨어요?\\""]', 3, '"덕분에 큰 장애를 막았다" 가 이야기의 **값**인데 근거가 없습니다. 시험에서 초마다 200건에 멈췄고 다음 날 300건이 왔다는 말이 나오면 이야기가 살아나고, 나오지 않으면 고집으로 일정을 미룬 이야기가 됩니다. 준비한 이야기마다 "덕분에", "크게", "모두" 를 찾아 밑줄을 긋고, 그 자리에 **본 것**을 미리 넣어 두세요. 일어나지 않은 일을 막았다는 이야기는 특히 그렇습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1849 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1849, 7, '내 모의를 면접관처럼 적기', '모의 인터뷰 하나를 떠올려 `score.md` 를 채우세요. 아직 해 보지 않았다면 요즘 푼 문제 하나로 적어도 됩니다. **느낌 대신 본 일**만 적습니다.

- `문제 이해`, `방법`, `확인`: 저마다 **20글자 이상**. 그 칸을 보여 주는 말이나 행동을 적습니다. 없었다면 "빈 입력을 넣어 보지 않았다" 처럼 **하지 않은 일**을 적습니다
- `시작된 곳`: 시간이 가장 많이 샌 일이 **시작된 때**. **20글자 이상**이고 숫자(몇 분)가 하나 이상 있습니다
- `다음에 바꿀 하나`: **15 ~ 60글자**. 두 가지를 적고 싶어도 하나만 적습니다
- 어디에도 `잘했`, `못했`, `부족`, `완벽`, `아쉬`, `훌륭`, `꼼꼼` 이 들어가는 말을 쓰지 않습니다. 그 말이 하고 싶으면 그렇게 느낀 장면을 적으세요

글자 수는 빈칸을 빼고 세고, `실행` 을 누르면 칸마다 세어 줍니다. 내용이 맞는지는 채점하지 않습니다.

이 글은 **다음 문제로 넘어가면 사라집니다.** 채점이 끝나면 내 메모에 복사해 두세요.', '"설명이 부족했다" 는 "10분 동안 아무 말도 하지 않았다" 로, "꼼꼼했다" 는 "값이 하나일 때를 따라가 봤다" 로 바뀝니다. 시작된 곳은 가장 힘들었던 때보다 앞에 있기 쉽습니다.', '# 아래는 예시다. 그대로 넣어도 채점은 통과하지만, 내 모의를 적는 것이 이 문제의 전부다
# 한 일과 하지 않은 일을 적는다. 그 자리에 없던 사람이 읽어도 장면이 떠올라야 한다
```edit /root/interview/score.md
 ## 문제 이해
+시각이 정렬되어 있는지 물었다. 같은 시각이 둘일 때는 묻지 않았다.
```
```edit /root/interview/score.md
 ## 방법
+모든 쌍을 보는 방법과 비용을 말한 뒤, 딕셔너리로 바꾸는 까닭을 말했다.
```
```edit /root/interview/score.md
 ## 확인
+예시만 돌려 보고 냈다. 빈 목록과 값이 하나인 목록은 넣어 보지 않았다.
```
# 가장 힘들었던 25분이 아니라, 그 일이 시작된 7분을 적는다
```edit /root/interview/score.md
 ## 시작된 곳
+7분에 같은 시각이 둘일 때를 떠올렸지만 말하지 않고 넘어갔고, 25분에 거기서 틀렸다.
```
```edit /root/interview/score.md
 ## 다음에 바꿀 하나
+떠오른 걱정은 풀지 못해도 바로 소리 내어 말한다.
```
python3 /root/interview/count.py /root/interview/score.md
# 다음 모의를 시작하기 전에 마지막 한 줄만 다시 읽는다', '["sh", "-c", "echo aW1wb3J0IGpzb24sIG9zLCByYW5kb20sIHNodXRpbCwgc3lzLCBnbG9iCm9zLnVtYXNrKDBvMDIyKQpyID0gcmFuZG9tLlJhbmRvbSgpCmZvciBwIGluIGdsb2IuZ2xvYignL3Zhci90bXAvLmxhYl8qJyk6IG9zLnJlbW92ZShwKQpkZWYgcHV0KHBhdGgsIHRleHQsIG1vZGU9MG82NDQpOgogICAgb3MubWFrZWRpcnMob3MucGF0aC5kaXJuYW1lKHBhdGgpLCBleGlzdF9vaz1UcnVlKQogICAgb3BlbihwYXRoLCAndycpLndyaXRlKHRleHQpOyBvcy5jaG1vZChwYXRoLCBtb2RlKQpkZWYgYW5zKG5hbWUsIHYpOiBwdXQoJy92YXIvdG1wLy5sYWJfJyArIG5hbWUsIHYgaWYgaXNpbnN0YW5jZSh2LCBzdHIpIGVsc2UganNvbi5kdW1wcyh2LCBlbnN1cmVfYXNjaWk9RmFsc2UpKQpkZWYgZnJlc2goKnBzKToKICAgIGZvciBwIGluIHBzOgogICAgICAgIHNodXRpbC5ybXRyZWUocCkgaWYgb3MucGF0aC5pc2RpcihwKSBlbHNlIG9zLnBhdGguZXhpc3RzKHApIGFuZCBvcy5yZW1vdmUocCkKZnJlc2goIi9yb290L2ludGVydmlldyIpCnB1dCgiL3Jvb3QvaW50ZXJ2aWV3L2NvdW50LnB5IiwgJ2ltcG9ydCByZSwgc3lzXG5kZWYgYm9keShwKTpcbiAgICByZXR1cm4gcmUuc3ViKHJcJzwhLS0uKj8tLT5cJywgXCdcJywgb3BlbihwLCBlbmNvZGluZz1cJ3V0Zi04XCcpLnJlYWQoKSwgZmxhZ3M9cmUuUylcbmRlZiBzaXplKHQpOiByZXR1cm4gbGVuKHJlLnN1YihyXCdcXHNcJywgXCdcJywgdCkpXG5kZWYgcGFydHModCk6XG4gICAgIyBcJyMjIOygnOuqqVwnIOyVhOuemOydmCDquIBcbiAgICB4ID0gcmUuc3BsaXQoclwnKD9tKV4jI1sgXFx0XSsoLis/KVsgXFx0XSokXCcsIHQpXG4gICAgcmV0dXJuIGxpc3QoemlwKHhbMTo6Ml0sIFt2LnN0cmlwKCkgZm9yIHYgaW4geFsyOjoyXV0pKVxuXG50ID0gYm9keShzeXMuYXJndlsxXSlcbmZvciBuYW1lLCB0ZXh0IGluIHBhcnRzKHQpIG9yIFsoXCfquIAg7KCE7LK0XCcsIHQpXTpcbiAgICBwcmludChmXCd7bmFtZX06IHtzaXplKHRleHQpfeq4gOyekCwg7Iir7J6QIHtsZW4ocmUuZmluZGFsbCgiWzAtOV0rIiwgdGV4dCkpfeqwnCwgIuyggOuKlC/soJzqsIAiIHtsZW4ocmUuZmluZGFsbCgiKD88IVvqsIAt7Z6jXSkoPzrsoIDripR87KCc6rCAKSIsIHRleHQpKX3rsohcJylcbnByaW50KGZcJ+uqqOuRkCB7c2l6ZSgiIi5qb2luKHggZm9yIF8sIHggaW4gcGFydHModCkpIG9yIHQpfeq4gOyekCAo67mI7Lm47J2AIOyEuOyngCDslYrsnYwpXCcpXG4nKQpwdXQoIi9yb290L2ludGVydmlldy9zY29yZS5tZCIsICc8IS0tIOydtCDrtoTslbzsnZgg66qo7J2YIOyduO2EsOu3sOuCmCDsmpTsppgg7ZG8IOusuOygnCDtlZjrgpjrpbwg65ag7Jis66CkLCDqsbTrhIjtjrjsl5DshJwg67O4IOyCrOuejOyymOufvCDsoIHripTri6QgLS0+XG5cbiMjIOusuOygnCDsnbTtlbRcblxuIyMg67Cp67KVXG5cbiMjIO2ZleyduFxuXG4jIyDsi5zsnpHrkJwg6rOzXG5cbiMjIOuLpOydjOyXkCDrsJTqv4Ag7ZWY64KYXG4nKQ== | base64 -d | python3 -"]', '["sh", "-c", "( python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/score.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nsys.exit(not all(size(p.get(k, \\"\\")) >= 20 for k in [\\"문제 이해\\", \\"방법\\", \\"확인\\"]))\\nPY\\n ) && ( python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/score.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nx = p.get(\\"시작된 곳\\", \\"\\")\\nsys.exit(not (size(x) >= 20 and re.search(\\"[0-9]\\", x)))\\nPY\\n ) && ( python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/score.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nsys.exit(not 15 <= size(p.get(\\"다음에 바꿀 하나\\", \\"\\")) <= 60)\\nPY\\n ) && ( python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/score.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nBAD = [''잘했'', ''잘 했'', ''못했'', ''못 했'', ''부족'', ''완벽'', ''아쉬'', ''훌륭'', ''꼼꼼'']\\nsys.exit(not \\"\\".join(p.values()) or any(w in t for w in BAD))\\nPY\\n )"]', 'terminal', NULL, NULL, NULL, NULL, NULL, '[{"label": "문제 이해, 방법, 확인이 저마다 20글자 이상이다", "cmd": ["sh", "-c", "python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/score.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nsys.exit(not all(size(p.get(k, \\"\\")) >= 20 for k in [\\"문제 이해\\", \\"방법\\", \\"확인\\"]))\\nPY\\n"]}, {"label": "시작된 곳이 20글자 이상이고 숫자가 있다", "cmd": ["sh", "-c", "python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/score.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nx = p.get(\\"시작된 곳\\", \\"\\")\\nsys.exit(not (size(x) >= 20 and re.search(\\"[0-9]\\", x)))\\nPY\\n"]}, {"label": "다음에 바꿀 하나가 15 ~ 60글자다", "cmd": ["sh", "-c", "python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/score.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nsys.exit(not 15 <= size(p.get(\\"다음에 바꿀 하나\\", \\"\\")) <= 60)\\nPY\\n"]}, {"label": "느낌을 적는 말이 없다", "cmd": ["sh", "-c", "python3 -B - <<''PY''\\n\\nimport re, sys\\ndef body(p):\\n    return re.sub(r''<!--.*?-->'', '''', open(p, encoding=''utf-8'').read(), flags=re.S)\\ndef size(t): return len(re.sub(r''\\\\s'', '''', t))\\ndef parts(t):\\n    # ''## 제목'' 아래의 글\\n    x = re.split(r''(?m)^##[ \\\\t]+(.+?)[ \\\\t]*$'', t)\\n    return list(zip(x[1::2], [v.strip() for v in x[2::2]]))\\n\\ntry: t = body(''/root/interview/score.md'')\\nexcept Exception: sys.exit(1)\\np = dict(parts(t))\\nBAD = [''잘했'', ''잘 했'', ''못했'', ''못 했'', ''부족'', ''완벽'', ''아쉬'', ''훌륭'', ''꼼꼼'']\\nsys.exit(not \\"\\".join(p.values()) or any(w in t for w in BAD))\\nPY\\n"]}]', '[{"title": "Tech Interview Handbook: Coding interview rubrics", "url": "https://www.techinterviewhandbook.org/coding-interview-rubrics/"}]'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1849 AND order_index = 7);

ALTER TABLE quest ADD COLUMN IF NOT EXISTS code_editor JSON NULL;
UPDATE quest SET code_editor = '{"kind": "file", "files": ["/root/interview/score.md"], "runs": ["python3 /root/interview/count.py /root/interview/score.md"]}' WHERE quest_set_id = 1849 AND order_index = 7;
