-- 세트 1822. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1822.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1822, '더 나은 답 고르기: 갈등, 실패, 우선순위, 약점', '자주 나오는 질문에 그럴듯한 답 네 개를 놓고 견줍니다. 왜 어떤 답은 겸손해 보여도 나쁘고, 어떤 답은 실패를 말해도 좋은지 까닭을 찾습니다.', 'quiz', '코딩 인터뷰'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1822);
UPDATE quest_set SET display_order = 1022, unit_id = (SELECT id FROM unit WHERE id = 223), icon = '⚖️' WHERE id = 1822;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '껄끄러운 질문에도 남을 탓하거나 나를 깎지 않고 사실대로 말할 수 있어요. 회의에서 의견이 갈리거나 일이 겹칠 때도 그대로 쓸 수 있어요.' WHERE id = 1822;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1822, 1, '실패한 경험', '"실패한 경험을 들려주세요." 네 사람이 이렇게 시작합니다. 누구의 이야기를 더 듣고 싶어질까요?', '정말 실패인가요? 내 몫이 있나요? 두 가지를 모두 채우는 것을 찾으세요.', NULL, NULL, '[]', 'choice', '["\\"너무 완벽하게 하려다 보니 늘 남보다 늦게 끝내는 편입니다.\\"", "\\"백업을 확인하지 않고 표를 지워 반나절 치 자료를 잃었습니다.\\"", "\\"다른 팀이 규격을 갑자기 바꾸는 바람에 출시가 미뤄졌습니다.\\"", "\\"곰곰이 생각해 봐도 딱히 실패라고 할 만한 일은 아직 떠오르지 않습니다.\\""]', 1, '첫 사람만 **내가 한 일**이 **정말 잘못된** 이야기를 합니다. 이제 "그래서 무엇을 바꾸셨어요?" 로 이어 갈 수 있습니다. 완벽함을 실패라고 하면 질문을 피한 것으로 들리고, 남의 잘못만 있으면 배운 것이 나올 수 없습니다. 큰 실패일 필요는 없지만 **그 뒤에 바꾼 것**은 꼭 있어야 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1822 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1822, 2, '탓하는 말을 사실로', '갈등 이야기에서는 사람을 평가하는 말이 사실을 가립니다. 왼쪽의 말을 **누가 들어도 고개를 끄덕일 사실**로 바꾸세요.', '그 동료가 이 자리에 앉아 듣고 있어도 "그건 맞아요" 라고 할 만한 문장을 고르세요.', NULL, NULL, '[]', 'fill', '["두 주 동안 세 번 이야기했지만 결정이 나지 않았습니다", "테스트 없이 올린 변경이 한 달에 두 번 장애로 이어졌습니다", "이틀로 잡힌 일이 실제로는 두 주가 걸리는 일이었습니다", "제 말을 들었어야 했는데 끝까지 듣지 않았습니다", "그쪽은 원래 책임감이 없는 편이었습니다"]', NULL, '면접관은 그 동료를 모릅니다. 평가하는 말을 들으면 동료가 아니라 **말하는 사람**을 그렇게 기억합니다. 있었던 일과 횟수, 기간을 말하면 어려움이 더 잘 전해집니다.', '[1, 0, 2]', '"그 사람은 일을 대충 했어요" → {0}
"그 사람은 고집이 셌어요" → {1}
"기획팀은 개발을 몰라요" → {2}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1822 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1822, 3, '의견이 갈렸을 때', '동료는 새 메시지 큐를 들이자고 하고, 나는 지금 있는 DB 로 충분하다고 생각합니다. 이 일을 풀어 간 이야기입니다. **차례**로 놓으세요.', '기준은 상대가 무엇을 걱정하는지 안 다음에 정할 수 있고, 시험은 기준이 있어야 끝을 낼 수 있습니다.', NULL, NULL, '[]', 'order', '["초당 500건을 1분 동안 버티면 DB 로 간다는 기준을 함께 정했습니다", "왜 큐가 필요하다고 보는지 물어 걱정하는 것이 순간 폭주임을 알았습니다", "버티지 못해 큐를 들이기로 하고, 까닭을 문서에 남겼습니다", "그 기준대로 반나절 동안 부하를 걸어 보았습니다"]', NULL, '내 생각이 진 이야기인데도 좋은 답입니다. 상대가 지키려는 것을 먼저 듣고, **결과를 보기 전에** 기준을 정했기 때문에 누가 이기고 지는 일이 되지 않았습니다. 시험부터 하고 기준을 나중에 정하면 서로 자기에게 좋게 읽습니다.', '[1, 0, 3, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1822 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1822, 4, '결정이 내 뜻과 달랐을 때', '"반대했는데 팀이 다른 쪽으로 정한 적이 있나요?" 가장 좋은 답은 무엇인가요?', '정하기 전에는 충분히 말하고, 정한 뒤에는 어떻게 하는 사람과 일하고 싶은가요?', NULL, NULL, '[]', 'choice', '["팀이 정한 것이니 반대했다는 말은 굳이 꺼내지 않고 따라갔다", "따르면서도 문제가 생길 때마다 내가 처음에 한 말을 떠올려 줬다", "걱정을 적어 전하고, 정해진 뒤에는 그 방법이 잘되게 도왔다", "옳다고 믿었기 때문에 맡은 부분은 내 방식으로 조용히 만들었다"]', 2, '할 말은 정하기 **전에** 다 하고, 정한 **뒤에는** 그 길이 잘되게 힘을 보탭니다. 말하지 않고 따라가면 팀은 위험을 모른 채 가고, 몰래 다르게 만들면 아무도 전체를 알 수 없게 됩니다. "무엇이 보이면 다시 이야기하자" 는 조건까지 함께 정했다면 더 좋습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1822 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1822, 5, '두 가지 급한 일', '"급한 일이 겹치면 어떻게 하시나요?" 라는 질문에 지난 일로 답하려 합니다. 어느 답이 가장 좋을까요?', '무엇을 보고 먼저 할 일을 골랐는지, 밀린 쪽에는 어떻게 했는지 둘 다 들어 있나요?', NULL, NULL, '[]', 'choice', '["\\"둘 다 중요한 일이었기 때문에 주말까지 나와서 어떻게든 모두 끝냈습니다.\\"", "\\"결제가 막힌 쪽을 먼저 하고, 다른 쪽에 하루 늦는다고 바로 알렸습니다.\\"", "\\"먼저 부탁받은 순서대로 하는 것이 가장 공평하다고 생각했습니다.\\"", "\\"팀장님께 여쭤보고 하라고 하시는 것부터 차례대로 처리했습니다.\\""]', 1, '첫 답에는 **고른 기준**(돈을 못 받는 쪽이 더 급함)과 **밀린 쪽에 알린 것**이 함께 있습니다. 늘 밤새워 다 하는 방법은 일이 셋이 되면 무너집니다. 묻는 것이 나쁜 것은 아니지만, "저는 이쪽이 먼저라고 보는데 괜찮을까요?" 처럼 내 판단을 가지고 물어야 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1822 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1822, 6, '약점을 묻는다면', '"본인의 약점은 무엇인가요?" 어느 답이 가장 좋을까요?', '정말 약점이고, 일을 맡기지 못할 만큼은 아니고, 이미 손을 쓰고 있는 것을 고르세요.', NULL, NULL, '[]', 'choice', '["\\"일을 작게 어림잡습니다. 그래서 요즘은 어림과 실제를 적어 견줍니다.\\"", "\\"약점이라면 일을 너무 좋아해서 쉬는 법을 잘 모른다는 것입니다.\\"", "\\"아침에 잘 못 일어나는데, 그래도 중요한 회의가 있는 날에는 어떻게든 옵니다.\\"", "\\"부족한 점이 많지만 뽑아 주시면 무엇이든 열심히 배우겠습니다.\\""]', 0, '첫 답은 **진짜 약점**과 **지금 쓰고 있는 방법**을 함께 말합니다. 장점을 약점인 척 말하는 답은 누구나 알아챕니다. "부족한 점이 많다" 는 무엇이 부족한지 말하지 않아 도울 수도 판단할 수도 없습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1822 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1822, 7, '다시 한다면', '이야기를 잘 마쳤는데 면접관이 묻습니다. "지금 그 일을 다시 한다면 무엇을 다르게 하시겠어요?" 어떻게 답할까요?', '이 질문은 틀렸다고 나무라는 것이 아닙니다. 그 뒤로 생각이 자랐는지를 봅니다.', NULL, NULL, '[]', 'choice', '["그때 결과가 좋았으니 똑같이 하겠다고 말한다", "아쉬웠던 것을 모두 떠올려 하나씩 사과한다", "그때는 시간도 사람도 없어 어쩔 수 없었다고 말한다", "지금이라면 다르게 할 일 하나를 까닭과 함께 말한다"]', 3, '예를 들면 "인덱스를 더하기 전에 느린 쿼리 알림부터 켰을 거예요. 문의가 오기 전에 알았을 테니까요." 입니다. 잘된 일에도 더 낫게 할 곳은 있습니다. 준비한 이야기마다 이 대답을 **하나씩** 적어 두세요. 거의 늘 나옵니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1822 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1822, 8, '왜 옮기려 하나요', '지금 회사는 급한 일만 이어져 배울 틈이 없습니다. "왜 옮기려 하시나요?" 에 어떻게 답할까요?', '사실을 숨길 필요는 없습니다. 다만 떠나는 까닭과 **여기로 오려는** 까닭 가운데 어느 쪽에 말을 더 써야 할까요?', NULL, NULL, '[]', 'choice', '["지금 회사의 문제를 하나씩 들어 떠날 수밖에 없는 처지라는 것을 충분히 알린다", "특별한 까닭은 없고 좋은 기회가 있을까 해서 지원했다고 말한다", "여기서 해 보고 싶은 일을 말하고, 지금은 그럴 기회가 적다고 덧붙인다", "지금 회사에는 아무 불만도 없고 모든 것이 다 좋았다고 말한다"]', 2, '"운영을 자동화하는 일을 더 깊이 하고 싶은데, 지금은 급한 일이 먼저라 기회가 적습니다" 처럼 **가려는 곳**을 앞에 둡니다. 불만을 늘어놓으면 이 회사도 언젠가 그렇게 이야기하겠다고 듣습니다. 불만이 없다고 하면 옮길 까닭도 없으니 말이 맞지 않습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1822 AND order_index = 8);
