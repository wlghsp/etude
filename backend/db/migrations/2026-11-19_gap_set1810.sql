-- 세트 1810. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1810.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1810, '문제만 보고 방법 고르기 2: 조건 하나로 갈리는 문제', '비슷해 보이는데 조건 하나 때문에 다른 방법을 써야 하는 문제들입니다. 늘 쓰던 방법이 왜 여기서는 안 되는지 찾고, 틀렸다는 것을 보여 줄 작은 예시도 골라 봅니다.', 'quiz', '코딩 인터뷰'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1810);
UPDATE quest_set SET display_order = 1003, unit_id = (SELECT id FROM unit WHERE id = 221), icon = '🔀' WHERE id = 1810;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '외운 방법을 그대로 대지 않고, 그 방법이 기대는 조건이 지금도 맞는지 따져 볼 수 있어요.' WHERE id = 1810;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1810, 1, '가장 싼 길', '도시 사이 길마다 통행료가 0원에서 9,000원까지 다릅니다. **통행료 합이 가장 적은 길**을 찾는데 너비 우선 탐색을 쓰려고 합니다. 무엇이 문제인가요?', '너비 우선 탐색이 먼저 도착한 길은 무엇이 가장 적은 길인가요?', NULL, NULL, '[]', 'choice', '["도시가 많아지면 메모리가 모자라 멈춘다", "지나는 길의 수가 적은 것을 찾는다", "통행료가 0원인 길이 있으면 끝나지 않는다", "아무 문제가 없다"]', 1, '너비 우선 탐색은 **걸음 수**가 적은 길을 찾습니다. 비싼 길 하나보다 싼 길 세 개가 나을 수 있으니 여기서는 지금까지의 비용이 가장 적은 곳부터 넓히는 다익스트라를 씁니다. 모든 길의 값이 같을 때만 둘의 답이 같습니다. 이미 간 도시를 적어 두니 0원인 길이 있어도 끝납니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1810 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1810, 2, '회선이 늘어나는 동안', '사무실 10만 곳에 회선이 하나씩 놓입니다. 그 사이사이 "**지금** 이 두 곳은 이어져 있나요?" 라는 질문이 10만 번 옵니다. 회선은 늘기만 하고 끊기지 않습니다. 무엇을 쓰나요?', '질문마다 처음부터 따라가면 10만 × 10만 입니다. 이어진 곳끼리 같은 대표를 갖게 하면 어떨까요?', NULL, NULL, '[]', 'choice', '["유니온 파인드로 대표를 견준다", "질문이 올 때마다 깊이 우선 탐색을 한다", "모든 쌍의 답을 표에 적어 둔다", "회선을 짧은 것부터 정렬한다"]', 0, '묶음을 합치고 대표가 같은지 보는 일은 거의 한 번에 끝납니다. 한 번만 묻는다면 깊이 우선 탐색으로 충분합니다. **사이사이 묻는다**와 **늘기만 한다**가 단서입니다. 끊기기도 한다면 유니온 파인드를 그대로 쓸 수 없습니다. 끊기기만 하고 질문을 미리 모두 안다면, 뒤에서부터 보아 "늘기만 하는" 문제로 바꿀 수 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1810 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1810, 3, '다음으로 더 비싼 날', '날마다의 가격 20만 개가 있습니다. 날마다 "이날보다 비싼 날이 **며칠 뒤에 처음** 오나" 를 모두 구하려 합니다. 날마다 뒤를 훑으면 느립니다. 무엇을 들고 가면 한 번에 끝나나요?', '아직 답을 못 찾은 날들만 들고 있다고 해 보세요. 오늘 가격이 높으면 그 가운데 누구의 답이 정해지나요?', NULL, NULL, '[]', 'choice', '["지금까지의 가장 비싼 가격 하나", "최근 일주일 가격을 담은 큐", "가격을 키로 한 딕셔너리", "답을 아직 못 찾은 날들을 쌓은 스택"]', 3, '답을 못 찾은 날들을 쌓아 두면 위로 갈수록 가격이 낮거나 같습니다. 오늘 가격보다 낮은 날들을 위에서부터 꺼내면 모두 오늘이 답입니다. 날마다 한 번 넣고 한 번 꺼내니 O(n) 입니다. **"나보다 큰 것이 처음 나오는 곳"** 이라는 말이 나오면 스택을 떠올리세요.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1810 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1810, 4, '메모리를 쓰지 말라는 조건', '**오름차순으로 정렬된** 가격표 100만 개에서 합이 상품권 금액과 같은 두 개를 찾습니다. 면접관이 "**1초 안에, 추가 메모리는 거의 쓰지 않고** 해 보세요" 라고 합니다. 어떤 방법인가요?', '가장 싼 것과 가장 비싼 것을 더했더니 모자랐습니다. 가장 싼 것은 누구와 짝이 될 수 있나요?', NULL, NULL, '[]', 'choice', '["본 가격을 집합에 넣으며 남은 금액을 찾는다", "모든 두 개의 합을 구해 정렬한다", "양 끝에서 시작해 합을 보고 한쪽을 좁힌다", "가격마다 남은 금액을 처음부터 찾는다"]', 2, '합이 모자라면 작은 쪽은 누구와도 짝이 될 수 없어 버리고, 넘치면 큰 쪽을 버립니다. 한 번에 하나씩 버리니 O(n) 이고 자리 두 개만 기억합니다. 집합도 O(n) 이지만 메모리를 씁니다. 면접관이 **정렬되어 있다**고 말했으면 그 말을 쓰는 방법이 있다는 뜻입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1810 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1810, 5, '틀렸다는 것을 보이기', '용량 10 인 가방에 **무게당 값이 높은 것부터** 담자고 했습니다(쪼갤 수 없음). 면접관이 "늘 가장 비싸게 담기나요?" 라고 묻습니다. **안 된다는 것을 보여 주는** 물건들은 어느 것인가요? (무게, 값)', '하나를 먼저 담았더니 애매하게 자리가 남아, 다른 둘을 담는 것보다 못한 경우를 찾으세요.', NULL, NULL, '[]', 'choice', '["(5, 30), (5, 20), (5, 10)", "(6, 30), (5, 24), (5, 24)", "(10, 50), (5, 20)", "(2, 10), (3, 12), (5, 15)"]', 1, '무게당 값은 6짜리가 5, 5짜리가 4.8 입니다. 높은 것부터 담으면 6짜리 하나로 30 이고 남은 4 에는 아무것도 못 담습니다. 5짜리 둘이면 48 입니다. 탐욕으로 풀자고 말하기 전에 **작은 반례를 30초만** 찾아보세요. 찾았으면 동적 계획법으로 넘어가고, 그 과정을 말하면 그것도 점수가 됩니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1810 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1810, 6, '서로 기다리는 작업', '작업마다 먼저 끝나야 하는 작업이 적혀 있습니다. "모두 끝낼 수 있는 순서를 하나 주고, **안 되면 안 된다고** 하세요." 안 되는 경우는 언제이고 어떻게 알아내나요?', '먼저 끝낼 것이 하나도 없는 작업부터 지워 가 보세요. 지울 것이 없는데 작업이 남았다면요?', NULL, NULL, '[]', 'choice', '["서로 돌고 돌 때. 지우다 남은 작업이 있나 본다", "작업이 너무 많을 때. 작업 수를 센다", "기다리는 작업이 둘 이상일 때. 화살표 수를 센다", "서로 이어지지 않은 작업이 있을 때. 묶음 수를 센다"]', 0, '기다릴 것이 없는 작업을 하나씩 지우면 그 차례가 답입니다(위상 정렬). 돌고 도는 기다림이 있으면 그 작업들은 끝까지 지워지지 않으니 **지운 수가 전체보다 적은지**만 보면 됩니다. 이어지지 않은 작업은 아무 때나 하면 되니 문제가 아닙니다. "안 되면" 이라는 말을 흘려듣지 마세요.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1810 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1810, 7, '무엇을 자주 하느냐로 고르기', '자료구조는 **가장 자주 하는 일**이 싸지도록 고릅니다. 빈칸을 채우세요.', '앞부분이 같은 것끼리 모여 있는 구조, 맨 위만 바로 아는 구조, 양 끝을 바로 빼는 구조를 떠올려 보세요.', NULL, NULL, '[]', 'fill', '["트라이", "정렬을 유지하는 트리", "힙", "덱", "집합", "스택"]', NULL, '힙은 맨 위 하나만 바로 압니다. "x 바로 위" 처럼 순서를 묻는 일은 힙도 집합도 못 하고 정렬을 유지하는 트리가 합니다(파이썬에는 없어 `bisect` 로 끼워 넣거나 라이브러리를 씁니다). 오래된 것부터 버리는 일은 덱이 양 끝에서 한 번에 합니다.', '[2, 0, 3, 1]', '넣고 빼는 사이사이 가장 작은 값을 꺼낸다 → {0}
입력한 앞글자로 시작하는 이름을 찾는다 → {1}
최근 5분 것만 남기고 오래된 것부터 버린다 → {2}
값을 넣으며 "x 바로 위의 값" 을 자주 묻는다 → {3}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1810 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1810, 8, '방법을 의심하는 차례', '"이 문제는 투 포인터예요" 라고 말하기 전에 1분만 확인하려 합니다. 차례대로 놓으세요.', '무엇에 기대는지 알아야, 그것이 지금 문제에서 맞는지 볼 수 있습니다.', NULL, NULL, '[]', 'order', '["깨지면 방법을 바꾸고, 안 깨지면 쓰기 시작한다", "조건이 깨지는 작은 예시를 하나 만들어 본다", "그 방법이 기대는 조건을 말한다 (정렬, 0 이상 등)", "지금 문제가 그 조건을 지키는지 제약에서 찾는다"]', NULL, '방법마다 기대는 것이 있습니다. 이진 탐색은 한 번만 바뀌는 줄, 창 밀기는 넓히면 커지는 값, 탐욕은 지금의 최선이 나중을 망치지 않는 것입니다. 조건을 먼저 **말로** 꺼내면, 지켜지는지 확인하기도 쉽고 면접관도 무엇을 확인하는지 압니다.', '[2, 3, 1, 0]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1810 AND order_index = 8);
