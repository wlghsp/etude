-- 세트 1846. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1846.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1846, '왜 우리 회사인가요: 지원 동기, 연봉, 빈 기간, 쓴소리', '거의 모든 면접에서 나오지만 준비 없이 가면 말문이 막히는 질문들입니다. 무엇을 찾아보고 갈지, 숫자를 물으면 어떻게 답할지, 말하기 어려운 이력을 어떻게 말할지 고릅니다.', 'quiz', '코딩 인터뷰'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1846);
UPDATE quest_set SET display_order = 1026, unit_id = (SELECT id FROM unit WHERE id = 223), icon = '🤝' WHERE id = 1846;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '왜 지원했는지와 바라는 것을 사실에 기대어 말하고, 불편한 질문에도 변명 없이 짧게 답할 수 있어요.' WHERE id = 1846;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1846, 1, '왜 우리 회사인가요', '"많은 회사 가운데 왜 저희에 지원하셨어요?" 네 가지 답입니다. 어느 것이 가장 좋을까요?', '회사 이름을 다른 회사로 바꿔도 말이 되는 답을 지워 보세요.', NULL, NULL, '[]', 'choice', '["\\"빠르게 성장하는 회사에서 함께 성장하고 싶어서 지원했습니다.\\"", "\\"배송 조회가 멈춘 날의 글을 읽었는데, 제가 풀어 본 문제와 닮았습니다.\\"", "\\"개발 문화가 좋다고 들었고 좋은 동료가 많을 것 같았습니다.\\"", "\\"예전부터 앱을 즐겨 써서 언젠가 꼭 일해 보고 싶었습니다.\\""]', 1, '좋은 지원 동기에는 **그 회사만의 것**과 **나**가 함께 있습니다. 회사가 겪는 문제를 하나 알고, 그것이 내가 한 일이나 하고 싶은 일과 어디서 만나는지 말합니다. "성장" 과 "문화" 는 어느 회사에나 할 수 있는 말입니다. 앱을 좋아한다는 말은 시작으로는 좋지만, 거기서 끝나면 손님의 말입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1846 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1846, 2, '30분이 있다면', '내일 면접할 회사를 30분 동안 찾아볼 수 있습니다. 무엇을 보는 것이 가장 도움이 될까요?', '찾은 것을 면접에서 어떻게 쓸지 생각해 보세요. 내 이야기 가운데 무엇을 꺼낼지 정하는 데 도움이 되는 것은 무엇인가요?', NULL, NULL, '[]', 'choice', '["공고의 \\"하는 일\\" 과 팀의 기술 글", "회사가 생긴 해와 지금까지의 투자 금액", "직원들이 남긴 회사 별점과 짧은 뒷이야기", "대표가 최근에 한 인터뷰와 회사의 비전"]', 0, '공고의 "하는 일" 은 **무엇을 물을지** 미리 알려 주는 글입니다. 줄마다 내 이야기 하나를 붙여 보면 준비한 것과 빈 곳이 보입니다. 팀의 기술 글은 물어볼 질문을 줍니다. 나머지도 알면 좋지만 30분뿐이라면 답이 바뀌는 것부터 봅니다. 별점은 들어갈지 정할 때 다시 보세요.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1846 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1846, 3, '희망 연봉을 먼저 물으면', '첫 통화에서 채용 담당자가 묻습니다. "희망 연봉이 어떻게 되세요?" 맡을 일의 크기는 아직 모릅니다. 가장 나은 답은 무엇인가요?', '거짓이 없고, 스스로를 낮은 숫자에 묶지 않고, 대화가 이어지는 답을 찾으세요.', NULL, NULL, '[]', 'choice', '["\\"연봉은 중요하지 않습니다. 회사 규정에 맞춰 주시면 됩니다.\\"", "\\"다른 곳에서 더 받기로 했습니다.\\" 라고 없는 제안을 꺼낸다", "\\"그 이야기는 모든 면접이 끝날 때까지 하지 않겠습니다.\\"", "\\"맡을 일에 따라 다르겠지만, 이 범위를 생각합니다.\\""]', 3, '미리 **비슷한 일의 범위**를 찾아 두고, 바뀔 수 있다고 말합니다. "이 자리의 범위를 알려 주실 수 있나요?" 하고 되묻는 것도 좋습니다. 상관없다고 하면 가장 낮은 숫자에서 시작하기 쉽습니다. 없는 제안은 확인하면 드러납니다. 딱 잘라 미루면, 범위가 아예 다를 때 서로 몇 주를 버립니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1846 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1846, 4, '두 회사의 날짜가 어긋날 때', '가 회사가 합격을 알리며 **금요일까지** 답을 달라고 합니다. 더 가고 싶은 나 회사는 마지막 면접이 다음 주 화요일입니다. 무엇부터 할까요?', '두 회사 모두 내 사정을 모릅니다. 말하지 않으면 도와줄 수도 없습니다.', NULL, NULL, '[]', 'choice', '["가 회사에 우선 간다고 답해 두고 나 회사가 되면 취소한다", "나 회사의 면접을 포기하고 가 회사에 바로 답한다", "두 회사에 사정을 알리고 날짜를 바꿀 수 있나 묻는다", "가 회사에는 답하지 않고 화요일까지 조용히 기다린다"]', 2, '날짜는 생각보다 자주 움직입니다. 나 회사에는 "금요일까지 답해야 하는 제안이 있습니다", 가 회사에는 "며칠만 더 생각할 시간을 주실 수 있나요?" 라고 물으면 됩니다. 받아들였다가 뒤집으면 그 자리를 비워 둔 사람들에게 **피해**가 갑니다. 안 된다고 하면 그때 고르면 됩니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1846 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1846, 5, '이력서의 빈 여덟 달', '지난 회사를 나온 뒤 여덟 달 동안 일하지 않았습니다. 지쳐서 쉬었고, 최근 두 달은 공부했습니다. "이 기간에는 무엇을 하셨나요?" 에 어떻게 답할까요?', '묻는 사람은 숨기는 것이 있는지와 지금 일할 준비가 되었는지가 궁금합니다. 어느 만큼 말해야 그 둘에 답이 될까요?', NULL, NULL, '[]', 'choice', '["\\"개인 사정이 있었습니다.\\" 하고 더 묻지 않기를 바란다", "\\"지쳐서 쉬었고, 최근 두 달은 네트워크를 공부했습니다.\\"", "\\"프리랜서로 일했습니다.\\" 라고 하고 자세한 것은 피한다", "지난 회사에서 얼마나 힘들었는지 처음부터 차근차근 설명한다"]', 1, '사실을 **한 문장**으로 말하고 지금 하는 것으로 넘어갑니다. 쉰 것은 흠이 아니고, 건강이나 집안일이라면 자세히 말하지 않아도 됩니다. "가족을 돌봤고 이제 정리되었습니다" 면 충분합니다. 얼버무리면 궁금증이 커지고, 지어낸 일은 다음 질문에서 무너집니다. 길게 설명하면 그 이야기만 기억에 남습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1846 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1846, 6, '쓴소리를 들은 적', '"동료에게 들은 말 가운데 듣기 힘들었던 것은 무엇인가요?" 어느 답이 가장 좋을까요?', '들은 말이 정말 아픈 것인지, 그 뒤로 무엇이 달라졌는지, 달라진 것을 어떻게 알았는지 보세요.', NULL, NULL, '[]', 'choice', '["\\"리뷰가 차갑다고 해서 까닭도 적었더니, 되묻는 일이 줄었습니다.\\"", "\\"너무 꼼꼼하다는 말을 들었습니다. 그래도 품질은 양보할 수 없었습니다.\\"", "\\"그런 말은 들은 적이 없습니다. 늘 사이좋게 일했습니다.\\"", "\\"설명이 부족하다고 했는데, 알고 보니 그 동료가 문서를 안 읽은 것이었습니다.\\""]', 0, '아픈 말을 **그대로** 옮기고, 바꾼 행동과 달라진 것까지 있습니다. "너무 꼼꼼하다" 는 칭찬을 쓴소리인 척한 것이고, 동료가 문서를 안 읽었다는 답은 상대가 틀렸다는 이야기입니다. 들은 적이 없다고 하면 아무도 말해 주지 못하는 사람으로 들릴 수 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1846 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1846, 7, '어느 이야기를 꺼낼까', '준비한 이야기가 셋 있습니다. 질문마다 **가장 잘 맞는 것**을 고르세요.

- **가**: 배포 전 확인 목록을 혼자 만들어 쓰다가 옆 팀 둘까지 쓰게 되었다
- **나**: "빠르게 해 달라" 는 말뿐이라, 1초 안에 열리는 것으로 정하자고 먼저 제안했다
- **다**: 맡은 일이 늦어질 것을 두 주 전에 알리고 범위를 줄였다', '질문의 낱말이 아니라 묻는 것을 보세요. 직책이 없어도 남을 움직인 것, 흐릿한 것을 분명하게 만든 것, 나쁜 소식을 일찍 전한 것이 있습니다.', NULL, NULL, '[]', 'fill', '["나", "다", "가", "셋 다 아니다"]', NULL, '이끈다는 것은 직책이 아니라 **다른 사람이 따라 쓰게 된 것**입니다. 흐릿한 요구에는 재어 볼 수 있는 말로 바꿔 되물은 이야기가, 약속에는 일찍 알린 이야기가 맞습니다. 이야기 하나가 두세 질문에 맞기도 하니, 이야기마다 답할 수 있는 질문을 적어 두세요. 다음 세트에서 직접 써 봅니다.', '[2, 0, 1]', '"팀장이 아닌데 팀을 이끈 적이 있나요?" → {0}
"요구가 분명하지 않을 때는 어떻게 하세요?" → {1}
"약속을 지키지 못할 것 같을 때는요?" → {2}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1846 AND order_index = 7);
