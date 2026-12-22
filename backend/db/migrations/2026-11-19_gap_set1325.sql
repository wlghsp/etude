-- 세트 1325. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1325.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1325, '고급 그래프: 강한 연결, 끊기면 나뉘는 회선, 한붓그리기, 매칭과 최대 유량', '서로 오갈 수 있는 묶음(강한 연결 요소), 하나만 끊겨도 나뉘는 회선(단절선), 모든 회선을 한 번씩 지나는 길(오일러 경로), 최대 짝짓기(이분 매칭), 최대 유량과 최소 컷을 뜻과 원리부터 퀴즈로 익힙니다.', 'linux', '알고리즘'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1325);
UPDATE quest_set SET display_order = 209, unit_id = (SELECT id FROM unit WHERE id = 209), icon = '🕸️' WHERE id = 1325;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '네트워크의 단일 장애 회선, 서로 물린 서비스 묶음, 작업 배정과 최대 전송량 같은 문제에 어떤 그래프 도구가 맞는지 알아볼 수 있어요.' WHERE id = 1325;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1325, 1, '강한 연결 요소', '서비스 호출이 A→B, B→C, C→A, C→D, D→E 입니다. **서로 오갈 수 있는**(가는 길과 오는 길이 모두 있는) 가장 큰 묶음들로 나누면 몇 묶음인가요?', 'D 에서 C 로 돌아올 수 있나요?', NULL, NULL, '[]', 'choice', '["3묶음", "1묶음", "2묶음", "5묶음"]', 0, '{A, B, C} 는 돌아가며 서로 닿고, D 와 E 는 돌아오는 길이 없어 혼자입니다. 묶음 하나를 점 하나로 줄이면 **순환이 없는 그래프**가 되어 위상 정렬을 할 수 있습니다. 순환 의존이 있는 서비스의 배포 순서를 이렇게 정합니다(묶음은 함께, 묶음끼리는 순서대로). 타잔이나 코사라주 방법으로 O(V + E) 에 찾습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1325 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1325, 2, '끊기면 나뉘는 회선', '회선 하나가 끊겼을 때 네트워크가 둘로 나뉘면 그 회선을 **단절선**(bridge)이라고 합니다. 회선이 단절선이 **아닌** 것과 같은 뜻은 무엇인가요?', '그 회선이 없어도 양 끝이 이어져 있으려면 무엇이 있어야 할까요?', NULL, NULL, '[]', 'choice', '["그 회선의 대역폭이 충분히 크다", "양 끝 장비에 회선이 셋 이상 있다", "양 끝 장비의 거리가 가깝다", "그 회선을 지나는 순환이 있다"]', 3, '돌아가는 다른 길이 있으면 그 길과 이 회선이 순환을 이룹니다. 양 끝에 회선이 여럿이어도 그것들이 서로 반대편으로 이어지지 않으면 여전히 단절선입니다. 단절선이 곧 **이중화가 안 된 회선**입니다. 비슷하게 하나만 꺼져도 네트워크가 나뉘는 장비를 단절점이라고 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1325 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1325, 3, 'low 값의 뜻', '깊이 우선 탐색으로 장비마다 방문 번호 `num` 을 주고, `low[v]` 에는 v 자신의 번호와, v 나 그 아래에서 **나무에 없는 회선을 한 번** 써서 닿는 번호 중 가장 작은 값을 적습니다. 부모 u 에서 v 로 내려간 회선이 단절선인 조건은 무엇인가요?', 'v 아래쪽이 u 나 그 위로 돌아갈 다른 길이 없어야 합니다.', NULL, NULL, '[]', 'choice', '["low[v] < num[u]", "low[v] == num[u]", "low[v] > num[u]", "num[v] > num[u]"]', 2, '`low[v] > num[u]` 면 v 아래 전체가 u 에도, 그 위에도 다른 길로 닿지 못하니 이 회선이 유일한 길입니다. `low[v] == num[u]` 면 u 로 돌아오는 다른 길이 있어 단절선이 아닙니다(단절**점** 조건은 `≥`). `num[v] > num[u]` 는 내려간 회선이면 늘 참입니다. 같은 두 장비 사이에 회선이 둘이면 서로 대신하니, 부모로 돌아가는 회선은 장비가 아니라 **회선 번호**로 걸러야 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1325 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1325, 4, '모든 회선을 한 번씩', '이어진 네트워크의 모든 회선을 **정확히 한 번씩** 지나며 점검하려고 합니다(출발과 도착은 달라도 됨). 가능한지는 무엇을 보면 알 수 있을까요?', '중간에 지나가는 장비는 들어온 만큼 나갑니다.', NULL, NULL, '[]', 'choice', '["회선 전체의 수가 짝수인지", "회선 수가 홀수인 장비가 0개나 2개인지", "모든 장비에 꽂힌 회선의 수가 서로 같은지", "회선이 하나인 장비가 없는지"]', 1, '지나가는 장비는 들어오고 나가며 회선을 둘씩 씁니다. 홀수인 장비는 출발이거나 도착일 수밖에 없어 0개(제자리로 돌아옴)나 2개만 됩니다. 이것이 오일러 경로이고 O(E) 에 구합니다. 모든 **장비**를 한 번씩 지나는 해밀턴 경로는 비슷해 보여도 빠른 방법이 알려지지 않은 어려운 문제입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1325 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1325, 5, '짝을 더 만드는 길', '작업과 서버를 짝짓습니다(서로 하나씩만). 작업1–서버A 로 짝지었는데, 작업2 는 **서버A 만** 쓸 수 있고 작업1 은 서버B 도 쓸 수 있습니다. 짝을 2개로 늘리는 방법은 무엇인가요?', '작업1 을 옮기면 서버A 가 빕니다.', NULL, NULL, '[]', 'choice', '["작업1 을 B 로 옮기고 작업2 를 A 에 짝짓는다", "작업2 를 포기하고 작업1 과 서버A 의 짝을 그대로 둔다", "처음부터 작업2 와 작업1 을 모두 지운다", "작업1 과 작업2 를 함께 A 에 짝짓는다"]', 0, '이미 있는 짝을 옮겨 새 짝을 하나 더 만드는 길을 **증가 경로**라고 합니다. 작업마다 이런 길이 있는지 찾아 더 이상 없으면 그때가 최대입니다(이분 매칭). 탐욕으로 먼저 온 것부터 짝지으면 최대가 아닐 수 있습니다. 작업 V 개, 가능한 쌍 E 개면 이 방법은 O(V × E) 입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1325 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1325, 6, '최대 유량과 최소 컷', '두 데이터센터 사이로 보낼 수 있는 최대 전송량을 구합니다. 빈칸을 채워 정리를 완성하세요.', '두 편을 완전히 가르려면 잘라야 하는 회선들의 용량을 생각하세요. 가장 좁은 목이 전체를 정합니다.', NULL, NULL, '[]', 'fill', '["최솟값", "반대 방향", "최댓값", "같은 방향", "평균"]', NULL, '어떻게 갈라도 그 사이 용량보다 많이 보낼 수 없고, 가장 작은 가르기만큼은 실제로 보낼 수 있습니다(최대 유량 최소 컷 정리). 흘려보낸 만큼 **반대 방향 여유**를 두는 것은 앞에서 잘못 흘린 것을 되돌리기 위해서입니다. 이것이 없으면 처음 고른 길 때문에 최대가 되지 못할 수 있습니다. 이분 매칭도 용량이 모두 1 인 유량 문제입니다.', '[0, 1]', '최대 유량 = 출발과 도착을 가르는 회선 묶음 중 용량 합의 {0}
더 보낼 수 있는지 볼 때는 흘린 회선에 {1} 의 여유를 둔다', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1325 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1325, 7, '둘 중 하나 고르기의 모순', '서비스마다 새 버전(참)이나 옛 버전(거짓) 중 하나로 띄웁니다. "A 가 새 버전이면 B 도 새 버전", "B 가 새 버전이면 C 는 옛 버전" 같은 규칙이 수만 개일 때, 모두 지키는 방법이 있는지 빠르게 아는 법은 무엇인가요?', '규칙은 "이러면 저러하다" 는 화살표입니다. "A 참" 에서 "A 거짓" 으로, 또 그 반대로도 갈 수 있다면 어떨까요?', NULL, NULL, '[]', 'choice', '["모든 조합을 하나씩 만들어 시험한다", "서비스를 이름순으로 하나씩 정해 나간다", "상태마다 점을 두고 강한 연결 요소를 본다", "규칙이 가장 많은 서비스부터 참으로 둔다"]', 2, '서비스마다 "참" 과 "거짓" 점 둘을 두고 규칙을 화살표(와 그 대우)로 그립니다. 한 서비스의 참과 거짓이 **같은 강한 연결 요소**에 있으면 참이면 거짓, 거짓이면 참이 되어 모순입니다. 없으면 반드시 방법이 있습니다. 이것이 2-SAT 이고 O(V + E) 입니다. 규칙 하나에 조건이 셋 이상 얽히면(3-SAT) 빠른 방법이 알려져 있지 않습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1325 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1325, 8, '강한 연결 요소를 두 번 훑어 찾기', '코사라주 방법은 깊이 우선 탐색을 두 번 합니다. 순서대로 놓으세요.', '화살표를 뒤집어도 서로 오갈 수 있는 묶음은 그대로입니다. 나중에 끝난 것부터 보면 묶음이 새지 않습니다.', NULL, NULL, '[]', 'order', '["첫 탐색이 모두 끝나면 가장 늦게 끝난 점을 고른다", "화살표를 뒤집은 그래프에서 고른 점으로부터 닿는, 묶음이 없는 점을 모두 새 묶음 하나로 한다", "묶음이 없는 점 중 가장 늦게 끝난 점으로 옮겨, 모든 점이 묶음을 가질 때까지 되풀이한다", "원래 화살표로 깊이 우선 탐색을 하며, 탐색이 끝나는 순서대로 점을 적는다"]', NULL, '가장 늦게 끝난 점은 화살표가 나가는 쪽 맨 앞 묶음에 있습니다. 화살표를 뒤집으면 그 묶음 밖으로 나갈 수 없어, 닿는 점이 정확히 한 묶음이 됩니다. 두 번 훑으니 O(V + E) 입니다. 타잔 방법은 low 값과 스택으로 한 번에 찾습니다.', '[3, 0, 1, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1325 AND order_index = 8);
