-- 세트 1317. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1317.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1317, '정렬 알고리즘과 힙의 원리: 삽입·병합·퀵·힙·계수 정렬은 어떻게 다른가', '`sorted()` 안에서 일어나는 일을 봅니다. 삽입 정렬이 빠른 때, 병합 정렬의 합치기, 퀵 정렬의 최악, 배열로 만든 힙, 비교하지 않는 계수·기수 정렬, 비교 정렬이 n log n 보다 빨라질 수 없는 이유, 파이썬의 팀 정렬을 퀴즈로 익힙니다.', 'linux', '알고리즘'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1317);
UPDATE quest_set SET display_order = 201, unit_id = (SELECT id FROM unit WHERE id = 201), icon = '🗃️' WHERE id = 1317;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '데이터가 거의 정렬돼 있는지, 값의 범위가 좁은지, 메모리가 모자란지에 따라 어떤 정렬이 맞는지 설명하고 고를 수 있어요.' WHERE id = 1317;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1317, 1, '거의 정렬된 데이터', '삽입 정렬은 앞쪽을 정렬된 상태로 두고, 다음 값을 **뒤에서부터 비교하며** 제자리에 밀어 넣습니다. 100만 줄 로그에서 줄마다 제자리와 **많아야 3칸** 어긋나 있다면 삽입 정렬은 얼마나 걸릴까요?', '값 하나를 넣을 때 몇 칸이나 밀까요?', NULL, NULL, '[]', 'choice', '["O(n) 에 가깝다", "늘 O(n²) 이다", "O(n log n) 보다 느리다", "O(log n) 이면 된다"]', 0, '값마다 몇 칸만 밀면 되니 전체가 O(n) 에 가깝습니다. 뒤죽박죽이면 값마다 평균 n/4 칸을 밀어 O(n²) 입니다. 그래서 파이썬의 `sorted` 가 쓰는 **팀 정렬**(Timsort)은 이미 정렬된 구간을 찾아 병합하고, 짧은 조각은 삽입 정렬로 처리합니다. 이웃끼리 바꾸는 버블 정렬도 거의 정렬된 입력에서는 빨리 끝나지만, 작은 값이 뒤에 있으면 한 바퀴에 한 칸씩만 앞으로 옵니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1317 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1317, 2, '병합 정렬이 더 쓰는 것', '병합 정렬은 반으로 나눠 각각 정렬한 뒤, 정렬된 두 줄의 **앞쪽끼리 비교하며** 하나로 합칩니다. 어떤 입력에서도 O(n log n) 이고 안정 정렬입니다. 대신 배열에서는 무엇이 더 들까요?', '두 줄을 합친 결과는 어디에 적을까요?', NULL, NULL, '[]', 'choice', '["값의 최댓값에 비례하는 메모리", "정렬된 입력에서 n² 번 비교", "값을 미리 섞어 두는 준비 작업", "n 에 비례하는 추가 메모리"]', 3, '합친 결과를 적을 자리가 필요해 O(n) 메모리를 더 씁니다. 앞에서부터 차례로만 읽으므로 메모리에 다 안 들어가는 파일을 정렬할 때도 씁니다(조각마다 정렬해 디스크에 두고 병합하는 외부 정렬, `sort` 명령이 이렇게 합니다). 최댓값에 비례하는 메모리는 계수 정렬 이야기입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1317 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1317, 3, '퀵 정렬이 느려지는 입력', '퀵 정렬은 기준값(피벗)을 하나 골라 작은 쪽과 큰 쪽으로 나눈 뒤 각각 되풀이합니다. **늘 맨 앞 값을 피벗**으로 쓸 때, 가장 느려지는 입력은 무엇인가요?', '한쪽으로 0개, 다른 쪽으로 나머지 전부가 가는 경우를 찾아보세요.', NULL, NULL, '[]', 'choice', '["골고루 섞인 데이터", "절반만 뒤섞인 짧은 데이터", "이미 정렬된 데이터", "값의 범위가 아주 넓은 데이터"]', 2, '정렬된 데이터에서 맨 앞은 가장 작은 값이라 매번 0개와 n-1개로 나뉘어 O(n²) 이 되고, 재귀도 n 겹이 됩니다. 피벗을 **무작위로** 고르거나 앞·가운데·뒤의 중간값을 쓰면 피할 수 있습니다. 같은 값이 많을 때도 느려지므로 "작다·같다·크다" 세 묶음으로 나눕니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1317 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1317, 4, '배열로 만든 힙', '힙은 "부모가 자식보다 작거나 같다" 를 지키는 이진 트리입니다. 트리지만 배열 하나에 위에서 아래로, 왼쪽에서 오른쪽으로 채워 둡니다. **0번부터** 셀 때 i 번의 부모와 왼쪽 자식의 번호를 고르세요.', '0번의 자식은 1번과 2번, 1번의 자식은 3번과 4번입니다.', NULL, NULL, '[]', 'fill', '["(i - 1) // 2", "2 * i + 1", "i // 2", "2 * i", "i - 1"]', NULL, '0번부터 세면 부모는 `(i - 1) // 2`, 자식은 `2i + 1`, `2i + 2` 입니다. 3번에 넣어 보면 부모 1, 왼쪽 자식 7 입니다. `i // 2` 와 `2 * i` 는 1번부터 셀 때의 식입니다. 연결을 적지 않고도 계산으로 오르내리니 메모리가 적게 들고, 높이가 log₂ n 이라 넣기와 꺼내기가 O(log n) 입니다.', '[0, 1]', 'parent = {0}
left = {1}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1317 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1317, 5, '힙은 정렬된 배열인가', '최소 힙 배열이 `[2, 5, 3, 9, 6, 8]` 입니다. 이 배열에서 **정렬하거나 훑지 않고 바로** 알 수 있는 것은 무엇인가요?', '힙이 약속하는 것은 부모와 자식 사이의 크기뿐입니다. 형제 사이는 약속하지 않습니다.', NULL, NULL, '[]', 'choice', '["가장 작은 값", "두 번째로 큰 값", "가운데 순위의 값", "값 6 의 순위"]', 0, '맨 앞(0번)이 가장 작다는 것만 보장합니다. 5 와 3 처럼 형제끼리는 순서가 없으니 배열을 그대로 읽어도 정렬된 순서가 아닙니다. 정렬된 순서가 필요하면 하나씩 꺼내야 하고, n 번 꺼내면 O(n log n) 인 힙 정렬이 됩니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1317 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1317, 6, '비교하지 않는 정렬', '요청 1억 건을 **HTTP 상태 코드(100~599)** 순서로 정렬합니다. 계수 정렬은 코드마다 몇 건인지 세어 그 수만큼 차례로 놓습니다. 시간은 얼마일까요? (n 은 건수, k 는 값의 종류 수)', '세는 데 한 번, 코드 순서로 놓는 데 한 번 훑습니다.', NULL, NULL, '[]', 'choice', '["O(n log n)", "O(n × k)", "O(k log n)", "O(n + k)"]', 3, '세기 O(n), 놓기 O(n + k) 입니다. k 가 500 이라 사실상 O(n) 으로, 비교 정렬보다 빠릅니다. 값의 범위가 좁은 정수일 때만 쓸 수 있고, 64비트 ID 처럼 범위가 넓으면 k 가 너무 커집니다. 그럴 때는 자릿수마다 계수 정렬을 되풀이하는 **기수 정렬**을 씁니다. 이때 자릿수마다의 정렬은 안정 정렬이어야 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1317 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1317, 7, 'n log n 의 벽', '두 값을 비교하는 것만으로 정렬하는 알고리즘은 아무리 잘 만들어도 최악의 경우 **n log n 번쯤은 비교**해야 합니다. 이유로 맞는 것은 무엇인가요?', '비교 한 번의 답은 "예" 와 "아니오" 두 가지뿐입니다. 구별해야 할 순서는 몇 가지일까요?', NULL, NULL, '[]', 'choice', '["값마다 다른 모든 값과 한 번은 비교해야 한다", "컴퓨터 메모리를 읽는 데 log n 이 걸린다", "가능한 순서 n! 가지를 예·아니오로 가려야 한다", "재귀로 짠 정렬은 log n 겹까지만 부를 수 있다"]', 2, '비교 h 번으로 가릴 수 있는 경우는 많아야 2ʰ 가지입니다. 순서는 n! 가지이니 2ʰ ≥ n!, 곧 h ≥ log₂(n!) ≈ n log₂ n 입니다. 모든 쌍을 비교할 필요는 없습니다(a<b, b<c 면 a<c). 계수 정렬이 이 벽을 넘는 것은 비교하지 않고 값을 칸 번호로 쓰기 때문입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1317 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1317, 8, '힙에서 가장 작은 값 꺼내기', '배열로 만든 최소 힙에서 가장 작은 값을 꺼내는 과정을 순서대로 놓으세요.', '빈자리가 맨 끝에 생겨야 배열에 구멍이 나지 않습니다.', NULL, NULL, '[]', 'order', '["배열의 맨 끝 값을 떼어 0번 자리에 놓는다", "자식이 더 작으면 서로 바꿔 한 층 내려간다", "자식이 없거나 둘 다 크거나 같아질 때까지 비교와 바꾸기를 되풀이한다", "맨 앞(0번) 값을 답으로 따로 적어 둔다", "0번에 놓은 값과 두 자식 중 작은 쪽을 비교한다"]', NULL, '끝 값을 맨 위로 올린 뒤 제자리까지 내려보냅니다(sift down). 한 층에 비교 두 번, 층은 log₂ n 개라 O(log n) 입니다. 두 자식 중 **작은 쪽**과 바꿔야 올라온 값이 다른 자식보다도 작아 규칙이 지켜집니다.', '[3, 0, 4, 1, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1317 AND order_index = 8);
