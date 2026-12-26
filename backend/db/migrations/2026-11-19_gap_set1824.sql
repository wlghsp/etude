-- 세트 1824. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1824.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1824, '모르는 것을 물었을 때, 거꾸로 물어볼 것, 마무리', '모르는 기술을 물었을 때 정직하면서도 아는 것을 보여 주는 말, 이 팀에서 일하고 싶은지 알아낼 수 있는 질문, 끝난 뒤에 할 일을 연습합니다.', 'quiz', '코딩 인터뷰'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1824);
UPDATE quest_set SET display_order = 1024, unit_id = (SELECT id FROM unit WHERE id = 223), icon = '🤝' WHERE id = 1824;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '모르는 것 앞에서 얼버무리지 않고 아는 데까지 말할 수 있고, "질문 있으세요?" 를 팀을 알아보는 시간으로 쓸 수 있어요.' WHERE id = 1824;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1824, 1, '들어 본 적만 있는 기술', '"Kafka 의 컨슈머 그룹을 설명해 주세요." 이름만 들어 봤고 RabbitMQ 는 써 봤습니다. 가장 좋은 대답은 무엇인가요?', '모른다는 말과 할 말이 없다는 말은 다릅니다. 아는 것에서 어디까지 짐작할 수 있나요?', NULL, NULL, '[]', 'choice', '["써 본 것처럼 자신 있게 말하고, 자세히 물으면 오래되어 잊었다고 한다", "정말로 모르는 것이니 짧게 모른다고만 말하고 면접관이 다음 질문을 꺼내기를 기다린다", "모르는 것은 넘기고 RabbitMQ 의 기능을 처음부터 자세히 설명한다", "써 본 적은 없다고 밝히고, RabbitMQ 로 미루어 짐작한 것이라며 말한다"]', 3, '**사실과 짐작을 갈라 말하면** 틀려도 괜찮습니다. "여럿이 나눠 가져간다는 점은 비슷할 것 같습니다" 까지 가면 배우는 모습도 보입니다. 아는 척은 다음 질문 하나에 드러나고, 그때부터는 앞에서 한 맞는 말도 의심받습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1824 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1824, 2, '모르는 질문의 차례', '처음 듣는 장애 상황을 주고 "원인이 뭘까요?" 라고 묻습니다. 대답을 **차례**로 놓으세요.', '무엇을 묻는지 알아야 아는 것을 말할 수 있고, 아는 것이 있어야 짐작할 수 있습니다. 확인하는 방법은 무엇을 확인할 때 쓰나요?', NULL, NULL, '[]', 'order', '["\\"일부라면 그 요청들이 무엇이 같은지로 좁힐 수 있습니다\\" 하고 확실한 것을 말한다", "\\"느린 쿼리 기록을 보면 맞는지 알 수 있습니다\\" 하고 확인법을 말한다", "\\"느려진 것이 모든 요청인가요, 일부인가요?\\" 하고 묻는다", "\\"여기부터는 짐작인데, 특정 쿼리가 의심됩니다\\" 하고 짐작을 밝힌다"]', NULL, '**되묻기 → 확실한 것 → 짐작 → 확인하는 법**입니다. 마지막이 가장 중요합니다. 정답을 못 맞혀도 스스로 알아낼 수 있다는 것을 보여 주기 때문입니다. 실제로 장애를 다룰 때와 같은 차례입니다.', '[2, 0, 3, 1]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1824 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1824, 3, '질문 있으세요?', '마지막에 "궁금한 것이 있으신가요?" 라고 묻습니다. 이 팀이 **실제로 어떻게 일하는지** 가장 잘 드러낼 질문은 무엇인가요?', '"네, 좋아요" 로 끝낼 수 없고, 있었던 일을 말해야만 답할 수 있는 질문을 고르세요.', NULL, NULL, '[]', 'choice', '["팀 분위기는 좋은 편인가요?", "최근 장애 뒤에 무엇이 바뀌었나요?", "회사가 만드는 서비스는 무엇인가요?", "새로운 기술도 많이 쓰시나요?"]', 1, '지난 일을 물으면 꾸미기 어렵습니다. 면접관이 나에게 쓰는 방법을 **거꾸로** 쓰는 것입니다. 바뀐 것이 있다면 배우는 팀이고, 사람 이름이 먼저 나오면 탓하는 팀일 수 있습니다. 분위기를 물으면 누구나 좋다고 합니다. 서비스가 무엇인지는 찾아보고 와야 할 것이라 준비가 없었다고 들립니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1824 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1824, 4, '누구에게 무엇을', '하루에 세 사람을 만납니다. 그 사람이 **가장 잘 아는 것**을 물으세요.', '채용 담당자는 코드를 보지 않고, 함께 일할 동료는 채용 일정을 모릅니다.', NULL, NULL, '[]', 'fill', '["\\"들어온 뒤 석 달 동안 무엇을 해내면 잘했다고 보시나요?\\"", "\\"어제 하신 일을 아침부터 들려주실 수 있나요?\\"", "\\"다음 단계는 무엇이고 언제쯤 알 수 있나요?\\"", "\\"저 합격인가요?\\"", "\\"회사는 언제 생겼나요?\\""]', NULL, '동료에게는 하루가, 팀을 이끄는 사람에게는 기대하는 것이, 채용 담당자에게는 절차가 있습니다. 질문을 사람마다 두 개씩 적어 가면 앞사람이 이미 답한 것이 있어도 남습니다.', '[1, 0, 2]', '함께 일할 동료에게 → {0}
팀을 이끄는 사람에게 → {1}
채용 담당자에게 → {2}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1824 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1824, 5, '답이 길어질 때', '답한 지 2분이 지났습니다. 할 말은 아직 많은데 면접관이 시계를 봅니다. 어떻게 할까요?', '무엇이 더 궁금한지는 듣는 사람이 가장 잘 압니다.', NULL, NULL, '[]', 'choice', '["준비한 것을 다 전하도록 말을 더 빨리 한다", "중요한 이야기이니 조금만 더 들어 달라고 하고 끝까지 마저 한다", "말을 멈추고 면접관이 말할 때까지 기다린다", "결과를 한 문장으로 맺고 더 궁금한 것이 있는지 묻는다"]', 3, '"결국 석 달 동안 멈춤이 없었습니다. 어느 부분을 더 말씀드릴까요?" 라고 하면 남은 시간을 면접관이 궁금한 곳에 쓸 수 있습니다. 준비한 것을 다 말하는 것이 목표가 아닙니다. 결과 없이 끊기면 가장 중요한 것이 빠집니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1824 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1824, 6, '준비한 이야기가 겹치면', '첫 면접관에게 한 장애 이야기가 두 번째 면접관의 질문에도 가장 잘 맞습니다. 어떻게 할까요?', '면접관들은 끝난 뒤에 모여 서로 들은 것을 견줍니다.', NULL, NULL, '[]', 'choice', '["같은 이야기를 처음 하는 것처럼 다시 한번 그대로 들려준다", "이름과 숫자를 조금 바꿔 다른 일인 것처럼 새로 들려준다", "다른 일을 먼저 떠올려 보고, 없으면 앞에서도 했다고 밝힌다", "이미 말했으니 앞의 면접관에게 물어보시라고 짧게 답한다"]', 2, '모여서 견주면 네 사람이 같은 이야기 하나만 들은 셈이 됩니다. 그래서 이야기를 **서너 개** 준비합니다. 정말 하나뿐이라면 밝히고 다른 면을 말하면 됩니다. "앞에서는 원인 찾기를 말씀드렸는데, 여기서는 팀을 설득한 쪽을 말씀드릴게요." 이름과 숫자를 바꿔 다른 일인 척하는 것은 거짓말입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1824 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1824, 7, '끝난 바로 다음', '면접이 막 끝났습니다. 다음 면접에 가장 도움이 되는 일은 무엇인가요?', '하루가 지나면 무엇이 사라질까요?', NULL, NULL, '[]', 'choice', '["맞혔는지 알 수 없으니 결과를 기다린다", "받은 질문과 막힌 곳을 바로 적는다", "새 문제를 되도록 많이 풀어 둔다", "틀린 답을 고친 메일을 길게 보낸다"]', 1, '질문은 하루만 지나도 흐려집니다. 막힌 곳은 내가 무엇을 모르는지 남이 짚어 준 것이니, 새 문제 열 개보다 값집니다. 떨어지더라도 적은 것은 남습니다. 다른 사람에게 문제를 퍼뜨리지 않기로 약속했다면 혼자 볼 곳에만 적으세요.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1824 AND order_index = 7);
