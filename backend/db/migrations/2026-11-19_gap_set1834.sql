-- 세트 1834. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1834.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1834, '캐시와 큐, 배포: 왜 그걸 쓰셨어요', '"왜 그걸 쓰셨어요?" 에 답하는 연습입니다. 도구의 이름보다 쓰면 생기는 문제와 쓰지 않아도 되는 때를 말합니다.', 'quiz', '코딩 인터뷰'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1834);
UPDATE quest_set SET display_order = 1036, unit_id = (SELECT id FROM unit WHERE id = 226), icon = '🧰' WHERE id = 1834;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '새 도구를 들이자는 자리에서 얻는 것과 새로 생기는 일을 함께 말하고, 멈추지 않고 바꾸는 차례를 세울 수 있어요.' WHERE id = 1834;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1834, 1, '왜 캐시를 쓰셨어요', '이력서에 캐시를 붙였다고 적었더니 면접관이 까닭을 묻습니다. 가장 나은 답은 무엇인가요?', '까닭을 들은 사람이 "그럼 우리도 쓸까, 말까" 를 정할 수 있어야 합니다. 어느 답에 그럴 재료가 있나요?', NULL, NULL, '[]', 'choice', '["메모리에서 읽으니 디스크를 읽는 DB 보다 훨씬 빠르기 때문입니다", "하루에 한 번 바뀌는 상품을 초마다 2천 번 읽고 있었습니다", "많은 회사가 쓰고 있어 자료가 많고 배우기 쉽기 때문입니다", "사용자가 늘어날 것을 대비해 처음부터 넣어 두었습니다"]', 1, '**어떤 상황이었는지**가 까닭입니다. 자주 읽고 드물게 바뀐다는 말만 들어도 캐시가 맞는지 가늠할 수 있습니다. "메모리라 빠르다" 는 캐시의 설명이지 내가 고른 까닭이 아닙니다. 도구마다 "그때 무엇이 문제였나" 를 한 문장으로 준비하세요.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1834 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1834, 2, '지우고 나서 고치면', '상품 가격을 바꿀 때 **캐시를 먼저 지우고, 그다음 DB 를 고칩니다.** 조회는 캐시에 없으면 DB 에서 읽어 캐시에 담습니다. 어떤 일이 생길 수 있나요?', '지운 뒤, 고치기 전에 누가 조회하면 무엇을 읽어 어디에 담을까요?', NULL, NULL, '[]', 'choice', '["그 사이에 읽은 사람이 옛 가격을 캐시에 다시 담는다", "캐시가 비어 있는 동안의 조회는 모두 오류를 받는다", "DB 를 고치는 일이 캐시를 기다리느라 실패한다", "두 번 지워져서 다른 상품의 가격까지 사라진다"]', 0, '옛 가격이 다시 담기면 **다음에 지울 때까지** 그대로 남습니다. DB 를 먼저 고치고 캐시를 지우면 이 틈은 훨씬 좁아집니다. 그래도 아주 없어지지는 않아서, 캐시에 수명을 함께 걸어 두어 잘못되어도 언젠가 낫게 합니다. "캐시를 지웠는데 왜 옛 값이 나오죠?" 는 실제로도 자주 묻습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1834 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1834, 3, '90%와 99%', '초마다 1만 번 조회가 옵니다. 캐시에서 바로 답하는 비율을 90%에서 **99%** 로 올렸습니다. DB 가 받는 조회는 어떻게 달라지나요?', '비율이 아니라 캐시에 **없어서** DB 로 가는 수를 세어 보세요.', NULL, NULL, '[]', 'choice', '["9% 줄어든다", "절반으로 줄어든다", "거의 그대로다", "10분의 1로 줄어든다"]', 3, 'DB 로 가는 것은 1,000번에서 **100번**이 됩니다. 9%포인트 차이로 보이지만 DB 에게는 10배입니다. 거꾸로 99%가 90%로 떨어지면 DB 는 갑자기 10배를 받습니다. 캐시를 다시 켠 날 DB 가 쓰러지는 까닭입니다. 이런 숫자는 "실패하는 쪽" 을 세면 잘 보입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1834 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1834, 4, '큐에 맡기면 안 되는 일', '"오래 걸리는 일은 큐에 넣고 바로 답합니다" 라고 했더니 면접관이 묻습니다. "그럼 이 가운데 큐에 넣으면 **안 되는** 것은요?"', '사용자가 결과를 보아야 다음으로 갈 수 있는 일은 무엇인가요?', NULL, NULL, '[]', 'choice', '["가입을 축하하는 이메일을 보내는 일", "올린 사진을 여러 크기로 줄여 두는 일", "로그인할 때 비밀번호가 맞는지 보는 일", "어제의 매출을 모아 보고서를 만드는 일"]', 2, '큐에 넣는다는 것은 "받았습니다, **나중에** 할게요" 라는 답입니다. 로그인은 맞는지 틀리는지가 지금 필요합니다. 나머지는 몇 초 늦어도 됩니다. 오래 걸리는지가 아니라 **답을 기다리는 사람이 있는지**로 가르면 헷갈리지 않습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1834 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1834, 5, '큐를 쓰면 따라오는 일', '큐를 쓰기로 하면 새로운 질문이 셋 따라옵니다. 저마다 맞는 준비를 고르세요.', '큐는 보통 "적어도 한 번" 은 전해 줍니다. 그 말은 두 번 올 수도 있다는 뜻입니다.', NULL, NULL, '[]', 'fill', '["몇 번 실패하면 따로 빼 두고 알린다", "메시지마다 더 긴 이름을 붙인다", "처리하는 쪽을 늘리고 밀린 수에 경보를 건다", "끝낸 메시지의 번호를 적어 두고 건너뛴다", "큐를 하나 더 만들어 똑같이 넣는다"]', NULL, '큐를 말하면서 이 셋을 함께 말하면 **써 본 사람**으로 들립니다. 특히 밀린 수를 보지 않으면 몇 시간 뒤에야 "이메일이 안 와요" 로 알게 됩니다. 처리하는 쪽을 늘려도 DB 가 막혀 있다면 그대로이니, 무엇이 느린지 보는 것은 여기서도 먼저입니다.', '[3, 0, 2]', '같은 메시지가 두 번 오면? → {0}
늘 실패하는 메시지가 앞을 막으면? → {1}
쌓이는 속도가 처리보다 빠르면? → {2}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1834 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1834, 6, '다섯 명의 팀', '개발자 다섯 명이 한 서비스를 만들고 한 달에 두 번 배포합니다. 면접관이 묻습니다. "기능마다 서비스를 나누는 게 좋을까요?" 가장 나은 답은 무엇인가요?', '나누면 함수 부르기가 네트워크 부르기로 바뀝니다. 그 값을 치르고 얻는 것이 지금 이 팀에 필요한가요?', NULL, NULL, '[]', 'choice', '["지금은 하나로 두고, 나눌 때의 신호를 정하겠습니다", "처음부터 나눠 두어야 나중에 고생하지 않으니 나누겠습니다", "서비스를 나누면 언제나 더 느려지니 끝까지 하나로 두겠습니다", "사람 수와 같게 다섯 개로 나눠 한 명이 하나씩 맡겠습니다"]', 0, '서비스를 나누는 가장 큰 이득은 **여러 팀이 서로 기다리지 않고** 배포하는 것입니다. 다섯 명이 한 달에 두 번이면 기다림이 없습니다. "배포하려고 다른 팀을 기다리는 날이 잦아지면" 같은 신호를 함께 말하면, 안 나누는 것도 생각한 끝의 답이 됩니다. 코드 안에서 기능끼리 선을 그어 두면 나중에 떼기 쉽습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1834 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1834, 7, '멈추지 않고 칸 이름 바꾸기', '표의 `name` 칸을 `full_name` 으로 바꾸려 합니다. 서버 두 대를 하나씩 새 코드로 바꾸는 동안 **옛 코드와 새 코드가 함께** 돕니다. 어느 순간에도 오류가 없도록 차례를 놓으세요.', '이름을 단번에 바꾸면 옛 코드가 그 순간 멈춥니다. 두 칸이 함께 있는 동안이 필요합니다.', NULL, NULL, '[]', 'order', '["두 칸에 모두 쓰는 코드를 배포한다. 읽기는 옛 칸에서 한다", "새 칸에서 읽는 코드를 배포한다. 쓰기는 두 칸에 한다", "아무도 쓰지 않는 옛 칸을 지운다", "예전부터 있던 줄의 값을 새 칸으로 옮긴다", "`full_name` 칸을 새로 더한다. 옛 칸은 그대로 둔다", "새 칸에만 쓰는 코드를 배포한다"]', NULL, '**더하고, 옮기고, 지우기**입니다. 옮기기 전에 두 칸에 쓰기 시작해야 옮기는 동안 들어온 줄이 빠지지 않습니다. 읽기를 바꾼 뒤에도 잠시 두 칸에 쓰는 것은 되돌릴 길을 남겨 두려는 것입니다. 번거로워 보이지만 단계마다 멈추고 돌아갈 수 있습니다.', '[4, 0, 3, 1, 5, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1834 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1834, 8, '배포 뒤에 오류가 두 배', '배포하고 5분 뒤 오류가 평소의 두 배가 되었습니다. 까닭은 아직 모릅니다. DB 는 바꾸지 않았습니다. 무엇부터 할까요?', '까닭을 찾는 동안에도 사용자는 오류를 보고 있습니다. 까닭을 몰라도 할 수 있는 일은 무엇인가요?', NULL, NULL, '[]', 'choice', '["로그를 모두 읽어 까닭을 정확히 찾은 다음에 움직인다", "의심스러운 곳을 고친 새 버전을 서둘러 다시 배포한다", "이전 버전으로 되돌린 뒤 남겨 둔 기록으로 까닭을 찾는다", "잠깐 튄 것일 수 있으니 한 시간쯤 더 지켜본다"]', 2, '방금 바뀐 것이 배포라면 **되돌리는 것이 가장 빠른 치료**입니다. 까닭은 그 뒤에 찾아도 됩니다. 서둘러 만든 고침은 시험을 덜 거쳐 두 번째 사고가 되기 쉽습니다. DB 를 함께 바꿨다면 되돌려도 되는지부터 봐야 하니, 문제에 적힌 조건을 짚고 답하면 더 좋습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1834 AND order_index = 8);
