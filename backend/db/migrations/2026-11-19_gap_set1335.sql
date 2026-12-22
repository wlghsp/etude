-- 세트 1335. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1335.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1335, '기하와 게임: 외적 하나로 방향을, XOR 하나로 승부를', '평면 위의 점을 다루는 계산 기하와, 번갈아 두는 게임의 이기는 자리를 익힙니다. 외적으로 도는 방향 보기, 선분이 만나는지, 다각형의 넓이, 볼록 껍질, 소수점을 피하는 까닭, 지는 자리 찾기, 님 게임과 그런디 수를 퀴즈로 봅니다.', 'linux', '알고리즘'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1335);
UPDATE quest_set SET display_order = 219, unit_id = (SELECT id FROM unit WHERE id = 219), icon = '📐' WHERE id = 1335;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '지도 위의 구역 판정, 경로가 겹치는지 보기, 규칙이 있는 게임의 필승 판단을 소수점 오차 없이 정확한 정수 계산으로 할 수 있어요.' WHERE id = 1335;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1335, 1, '어느 쪽으로 도는가', 'A(0,0) 에서 B(4,0) 으로 간 뒤 C(2,3) 으로 향합니다. 외적 `(B−A) × (C−A) = 4×3 − 0×2` 의 부호로 알 수 있는 것은 무엇인가요?', '(x1,y1) × (x2,y2) = x1·y2 − y1·x2 입니다. 좌표에 세 점을 그려 보세요.', NULL, NULL, '[]', 'choice', '["오른쪽(시계)으로 돈다", "세 점이 한 줄에 있다", "왼쪽(반시계)으로 돈다", "C 가 A 보다 B 에 가깝다"]', 2, '양수면 왼쪽, 음수면 오른쪽, 0 이면 한 줄입니다(y 가 위로 커지는 좌표에서). 각도나 기울기를 구하지 않으니 나눗셈이 없고, 정수 좌표면 **정확**합니다. 계산 기하의 거의 모든 것이 이 식 하나에서 나옵니다. 화면 좌표처럼 y 가 아래로 커지면 방향이 뒤집힙니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1335 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1335, 2, '소수점을 피하는 까닭', '좌표가 소수일 수도 있는 세 점이 한 줄에 있는지 보려고 기울기 `(y2−y1)/(x2−x1)` 두 개를 `==` 로 비교했습니다. 이 방법의 문제가 **아닌** 것은 무엇인가요?', '세로로 놓인 점, 소수점 반올림, 아주 큰 좌표를 차례로 생각해 보세요.', NULL, NULL, '[]', 'choice', '["세로로 놓인 점에서 0 으로 나눈다", "점의 순서를 바꾸면 늘 답이 달라진다", "같은 기울기가 반올림 때문에 달라 보인다", "다른 기울기가 반올림 때문에 같아 보인다"]', 1, '외적이 0 인지 보면 나머지 세 문제가 모두 사라집니다. 거리도 비교만 한다면 제곱근을 씌우지 말고 제곱한 채로 비교하세요. 꼭 실수를 써야 하면 `==` 대신 아주 작은 차이를 허용하되, 그 값도 좌표 크기에 맞춰야 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1335 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1335, 3, '선분이 만나는가', '선분 AB 와 CD 가 서로를 **가로질러** 만난다는 것은 외적으로 어떻게 확인하나요? 세 점이 한 줄에 놓이는 경우는 없다고 합니다.', 'C 와 D 가 직선 AB 의 양쪽에 있더라도, 선분 AB 의 옆을 지나갈 수 있습니다.', NULL, NULL, '[]', 'choice', '["C·D 가 AB 의, A·B 가 CD 의 양쪽에 있다", "C·D 가 직선 AB 의 양쪽에 있기만 하면 충분하다", "두 선분의 기울기가 서로 다르다", "두 선분을 감싸는 사각형이 겹친다"]', 0, '한쪽만 보면 직선 AB 와는 만나지만 선분 AB 의 바깥을 지나는 경우를 놓칩니다. 그래서 두 번 봅니다. 한 줄에 놓이는 경우는 따로 처리해야 하고, 실제 버그의 대부분이 거기서 나옵니다. 사각형이 겹치는지는 "만날 수 없는 쌍" 을 빨리 버리는 데 좋습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1335 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1335, 4, '다각형의 넓이', '꼭짓점을 차례로 (0,0), (6,0), (2,4) 로 적은 삼각형입니다. 신발끈 공식은 이웃한 두 점의 외적을 모두 더해 절댓값의 절반을 구합니다. 넓이는 얼마인가요?', '0×0 − 0×6, 6×4 − 0×2, 2×0 − 4×0 을 더하세요.', NULL, NULL, '[]', 'choice', '["24", "6", "10", "12"]', 3, '0 + 24 + 0 = 24 의 절반인 12 입니다. 꼭짓점이 몇 개든, 오목해도 됩니다. 선이 서로 엇갈리지만 않으면 됩니다. 정수 좌표라면 넓이의 두 배가 언제나 정수이니 끝까지 두 배로 들고 다니면 소수점이 필요 없습니다. 부호는 반시계로 적었으면 양수입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1335 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1335, 5, '볼록 껍질의 아래쪽', '점을 x 순으로 정렬해 왼쪽에서 오른쪽으로 가며 아래쪽 껍질을 만듭니다. 왼쪽으로 꺾이지 않는 점은 뺍니다. 빈칸을 채우세요. `cross(a, b, p)` 는 a→b→p 가 왼쪽으로 돌면 양수입니다.', '마지막 두 점과 새 점을 봅니다. 한 줄이거나 오른쪽으로 꺾이면 가운데 점은 필요 없습니다.', NULL, NULL, '[]', 'fill', '["2", "<=", ">=", "3", "1"]', NULL, '점마다 한 번 들어가고 많아야 한 번 빠지니 훑기는 O(n), 정렬까지 O(n log n) 입니다. 오른쪽에서 왼쪽으로 한 번 더 하면 위쪽 껍질이 됩니다. "들어오는 것이 앞의 것을 밀어낸다" 는 점에서 단조 스택과 같은 모양입니다.', '[0, 1]', 'hull = []
for p in sorted(points):
    while len(hull) >= {0} and cross(hull[-2], hull[-1], p) {1} 0:
        hull.pop()
    hull.append(p)', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1335 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1335, 6, '돌 가져가기', '돌 21개에서 둘이 번갈아 1~3개씩 가져가고, **마지막 돌을 가져가는 쪽이 이깁니다**. 둘 다 최선을 다할 때 먼저 하는 쪽의 이기는 첫 수는 무엇인가요?', '상대에게 4개를 남기면 상대는 무엇을 해도 집니다. 8개를 남기면 어떨까요?', NULL, NULL, '[]', 'choice', '["2개를 가져간다", "1개를 가져간다", "3개를 가져간다", "이길 방법이 없다"]', 1, '4의 배수를 받은 쪽은 무엇을 해도 상대가 합쳐서 4 를 만들 수 있어 집니다. 그래서 20개를 남기면 됩니다. 규칙이 복잡해도 원리는 같습니다. 끝에서부터 **갈 수 있는 곳이 모두 이기는 자리면 지는 자리, 하나라도 지는 자리로 갈 수 있으면 이기는 자리**로 표를 채웁니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1335 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1335, 7, '돌무더기가 여러 개일 때', '무더기가 3개, 5개, 6개 있습니다. 한 번에 한 무더기에서 원하는 만큼(1개 이상) 가져가고, 마지막 돌을 가져가면 이깁니다. 둘 다 최선을 다하면 누가 이기나요?', '무더기 크기를 모두 XOR 하세요. 3 = 011, 5 = 101, 6 = 110 입니다.', NULL, NULL, '[]', 'choice', '["나중에 하는 쪽", "먼저 하는 쪽", "무승부가 된다", "첫 수에 따라 달라진다"]', 0, '011 XOR 101 XOR 110 = 000 입니다. 0 이면 어떤 수를 두어도 0 이 아니게 되고, 상대는 언제나 다시 0 으로 만들 수 있습니다. 이것이 **님 게임**입니다. 다른 규칙의 게임도 자리마다 "갈 수 있는 곳들의 수에 없는 가장 작은 0 이상의 수" 인 **그런디 수**를 구하면 무더기처럼 XOR 로 합칠 수 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1335 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1335, 8, '볼록 껍질 만들기', '흩어진 점들을 모두 감싸는 가장 작은 볼록 다각형을 구하는 과정(모노톤 체인)을 순서대로 놓으세요. 위쪽 껍질보다 아래쪽 껍질을 먼저 만듭니다.', '한 방향으로 훑으려면 먼저 줄을 세워야 합니다.', NULL, NULL, '[]', 'order', '["두 번 들어간 양 끝 점을 하나씩 빼고 이어 붙인다", "오른쪽에서 왼쪽으로 가며 위쪽 껍질을 만든다", "왼쪽에서 오른쪽으로 가며 아래쪽 껍질을 만든다", "점을 x, 같으면 y 순으로 정렬한다"]', NULL, '결과는 반시계 방향으로 늘어선 꼭짓점입니다. 가장 먼 두 점, 모두를 감싸는 울타리의 길이, 점이 구역 안에 있는지 같은 문제가 껍질의 꼭짓점만 보면 되는 문제로 줄어듭니다.', '[3, 2, 1, 0]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1335 AND order_index = 8);
