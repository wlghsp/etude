-- 세트 1322. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1322.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1322, '트리와 이진 탐색 트리: 순회, 찾기, 기울어짐과 균형', '트리를 훑는 네 가지 순서와 쓰임, 이진 탐색 트리의 찾기·넣기·지우기, 정렬된 입력에서 한 줄로 기우는 문제, AVL·레드블랙 트리의 회전, 디스크에서 B 트리를 쓰는 이유, 트리를 배열로 펴는 오일러 투어를 퀴즈로 익힙니다.', 'linux', '알고리즘'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1322);
UPDATE quest_set SET display_order = 206, unit_id = (SELECT id FROM unit WHERE id = 206), icon = '🌳' WHERE id = 1322;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '폴더·조직도 같은 트리를 알맞은 순서로 훑고, 순서가 있는 데이터에 해시 대신 균형 트리를 쓰는 이유를 설명할 수 있어요.' WHERE id = 1322;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1322, 1, '폴더를 지우는 순서', '폴더 트리를 지우려면 안의 것을 **먼저** 지워야 합니다. 자식을 모두 처리한 뒤 자신을 처리하는 순회는 무엇인가요?', '자신을 처리하는 때가 앞이면 전위, 가운데면 중위, 뒤면 후위입니다.', NULL, NULL, '[]', 'choice', '["전위 순회(preorder)", "후위 순회(postorder)", "중위 순회(inorder)", "레벨 순회(level order)"]', 1, '후위 순회는 자식 → 자신 순서라, 폴더 지우기나 하위 크기 합산에 맞습니다. 전위는 자신 → 자식이라 폴더 구조를 새로 **만들** 때, 레벨 순회는 위층부터 넓게 볼 때(큐 사용) 씁니다. 중위는 왼쪽 → 자신 → 오른쪽이라 이진 트리에만 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1322 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1322, 2, '중위 순회의 쓸모', '이진 탐색 트리는 노드마다 **왼쪽 아래는 모두 작고, 오른쪽 아래는 모두 큽니다**. 이 트리를 중위 순회(왼쪽 → 자신 → 오른쪽)하면 값이 어떤 순서로 나올까요?', '맨 처음 나오는 것은 왼쪽으로 끝까지 내려간 값입니다.', NULL, NULL, '[]', 'choice', '["작은 값부터 커지는 순서", "넣은 순서", "큰 값부터 작아지는 순서", "깊이가 얕은 것부터"]', 0, '왼쪽(작은 값들) → 자신 → 오른쪽(큰 값들)이라 정렬된 순서로 나옵니다. 그래서 해시 테이블이 못 하는 "50 이상 70 이하", "다음으로 큰 값" 같은 **범위와 순서 질문**을 답할 수 있습니다. 데이터베이스 인덱스가 해시보다 트리를 주로 쓰는 이유입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1322 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1322, 3, '로그 번호를 차례로 넣으면', '균형을 잡지 않는 이진 탐색 트리에 1, 2, 3, …, 100000 을 **차례로** 넣었습니다. 100000 을 찾을 때 몇 번쯤 비교할까요?', '2 는 1 의 오른쪽, 3 은 2 의 오른쪽에 붙습니다.', NULL, NULL, '[]', 'choice', '["약 17번", "약 1700번", "약 316번", "약 10만 번"]', 3, '늘 오른쪽에만 붙어 한 줄짜리 연결 리스트가 되니 끝까지 다 봅니다. 골고루 섞인 순서로 넣으면 높이가 log₂ n 의 두세 배 안쪽입니다. 실제로는 번호·시각처럼 **커지는 순서로 들어오는 값**이 흔해서, 넣고 지울 때마다 스스로 균형을 잡는 트리를 씁니다. 균형이 잡히면 약 17번입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1322 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1322, 4, '찾기 한 걸음', '이진 탐색 트리에서 `key` 를 찾는 코드입니다. 빈칸을 채우세요.', '찾는 값이 지금 노드보다 작으면 작은 값들이 모여 있는 쪽으로 갑니다.', NULL, NULL, '[]', 'fill', '["node.left", "node.right", "node.parent", "root"]', NULL, '한 걸음마다 한쪽을 통째로 버립니다. 균형이 잡혀 있으면 이진 탐색처럼 O(log n) 걸음입니다. 끝까지 내려가 `node` 가 비면 없는 값이고, 바로 그 자리가 새 값을 넣을 자리이기도 합니다.', '[0, 1]', 'node = root
while node and node.key != key:
    if key < node.key:
        node = {0}
    else:
        node = {1}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1322 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1322, 5, '자식이 둘인 노드 지우기', '이진 탐색 트리에서 **자식이 둘인** 노드를 지웁니다. 규칙(왼쪽은 작고 오른쪽은 큼)을 지키려면 그 자리에 무엇을 옮겨 놓아야 할까요?', '왼쪽 전부보다 크고, 오른쪽의 나머지 전부보다 작은 값이어야 합니다.', NULL, NULL, '[]', 'choice', '["오른쪽 아래에서 가장 큰 값", "오른쪽 아래에서 가장 작은 값", "바로 아래 왼쪽 자식", "트리 전체에서 가장 작은 값"]', 1, '오른쪽 아래의 가장 작은 값(다음으로 큰 값, successor)은 왼쪽 모두보다 크고 나머지 오른쪽보다 작아 그 자리에 딱 맞습니다. 왼쪽 아래의 가장 큰 값을 써도 됩니다. 이 값은 자식이 많아야 하나라 원래 자리에서 쉽게 뗄 수 있습니다. 왼쪽 자식을 그대로 올리면 그 자식의 오른쪽 아래가 갈 곳을 잃습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1322 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1322, 6, '균형을 잡는 방법', 'AVL 트리와 레드블랙 트리는 넣거나 지운 뒤 기울어지면 **회전**으로 바로잡습니다. 회전에 대한 설명으로 맞는 것은 무엇인가요?', '회전 뒤에도 중위 순회 결과는 같아야 찾기가 됩니다.', NULL, NULL, '[]', 'choice', '["연결 몇 개만 바꿔 높이를 줄이고 순서는 지킨다", "값을 모두 꺼내 정렬한 뒤 트리를 새로 만든다", "왼쪽과 오른쪽 자식을 통째로 맞바꾼다", "가장 깊은 노드를 지워 높이를 맞춘다"]', 0, '회전은 부모와 자식의 위아래를 바꾸며 연결 몇 개만 고쳐 O(1) 이고, 중위 순서는 그대로입니다. AVL 은 양쪽 높이 차를 1 이하로 엄격히 지켜 찾기가 조금 빠르고, 레드블랙은 느슨해서 고치기가 적습니다. 리눅스 커널의 epoll, 자바 TreeMap 이 레드블랙 트리를 씁니다. 자식을 통째로 맞바꾸면 크기 규칙이 깨집니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1322 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1322, 7, '디스크에는 왜 B 트리', '행 10억 개의 인덱스를 디스크에 둡니다. 이진 트리는 높이가 약 30, 노드 하나에 열쇠 수백 개를 담는 **B 트리**는 높이가 4 안팎입니다. 디스크에서 B 트리가 유리한 이유는 무엇인가요?', '디스크는 작은 것 하나를 읽어도 블록(예: 16KB)을 통째로 가져옵니다.', NULL, NULL, '[]', 'choice', '["비교하는 횟수 자체가 30에서 4로 준다", "열쇠를 정렬하지 않아도 되어 넣기가 쉽다", "열쇠를 압축해 메모리에 모두 올릴 수 있다", "노드 하나가 읽기 한 번이라 읽는 횟수가 준다"]', 3, '느린 것은 비교가 아니라 디스크를 읽는 횟수입니다. 블록 하나에 열쇠를 가득 담으면 한 번 읽어 수백 갈래로 좁혀 네 번쯤에 찾습니다. 노드 안에서는 이진 탐색을 하므로 **비교 횟수의 합은 비슷**합니다. 데이터베이스는 값(또는 행 위치)을 맨 아래 잎에만 두고 잎끼리 이은 B+ 트리를 써서 범위 읽기도 빠릅니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1322 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1322, 8, '트리를 배열로 펴기', '조직도에서 "A 아래에 B 가 있나" 를 수십만 번 묻습니다. 매번 위로 올라가지 않도록, 깊이 우선으로 훑으며 **들어간 번호와 나온 번호**를 적어 두는 방법(오일러 투어)을 순서대로 놓으세요.', 'A 아래에 있는 사람들은 A 에 들어간 뒤부터 A 에서 나오기 전까지 사이에 모두 방문됩니다.', NULL, NULL, '[]', 'order', '["in[A] ≤ in[B] ≤ out[A] 이면 B 가 A 아래(또는 자신)라고 답한다", "맨 위 사람부터 깊이 우선으로 훑으며, 처음 도착할 때 1 씩 커지는 번호 in 을 준다", "그 사람 아래를 모두 훑고 떠날 때, 지금까지 준 가장 큰 번호를 out 으로 적는다", "질문 (A, B) 가 오면 두 사람의 in, out 을 꺼낸다"]', NULL, 'A 아래 전체가 번호로 **연속한 구간** `[in, out]` 이 됩니다. 그래서 질문이 비교 두 번으로 끝나고, "A 아래의 합" 같은 질문도 배열의 구간 합이 되어 누적 합·펜윅 트리·세그먼트 트리를 쓸 수 있습니다. 트리 문제를 배열 문제로 바꾸는 가장 흔한 방법입니다.', '[1, 2, 3, 0]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1322 AND order_index = 8);
