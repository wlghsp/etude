-- 세트 1323. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1323.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1323, '유니온 파인드와 최소 신장 트리: 같은 묶음인지 바로 알고, 가장 싸게 모두 잇기', '묶음을 합치고 같은 묶음인지 묻는 유니온 파인드를 대표·경로 압축·크기로 합치기부터 익힙니다. 이를 써서 가장 싼 비용으로 모두 잇는 크루스칼, 한 점에서 넓혀 가는 프림, 왜 가장 싼 것부터 골라도 되는지, 끊기는 순서를 거꾸로 푸는 법까지 퀴즈로 봅니다.', 'linux', '알고리즘'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1323);
UPDATE quest_set SET display_order = 207, unit_id = (SELECT id FROM unit WHERE id = 207), icon = '🔗' WHERE id = 1323;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '장비·계정·장애가 계속 이어질 때 지금 몇 묶음인지 바로 답하고, 모든 거점을 가장 싸게 잇는 회선을 고를 수 있어요.' WHERE id = 1323;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1323, 1, '무엇을 묻는 자료구조인가', '유니온 파인드(서로소 집합)는 두 가지 일만 합니다. "두 묶음 합치기" 와 "x 가 속한 묶음의 **대표** 찾기" 입니다. 다음 중 이것으로 바로 답할 수 있는 질문은 무엇인가요?', '두 장비의 대표가 같은지만 비교할 수 있습니다.', NULL, NULL, '[]', 'choice', '["두 장비 사이의 가장 짧은 길은 무엇인가", "케이블 하나를 빼면 네트워크가 끊어지나", "두 장비가 다른 장비를 거쳐서라도 닿나", "한 장비에 꽂힌 케이블은 몇 개인가"]', 2, '대표가 같으면 이어진 묶음입니다. 케이블이 하나씩 **늘어나는** 동안 언제든 거의 O(1) 에 답합니다. 가장 짧은 길은 BFS, 끊어지는 케이블은 단절선 찾기가 필요합니다. 유니온 파인드는 합치기만 되고 떼기는 못 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1323 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1323, 2, '대표 찾기와 경로 압축', '`parent[x]` 를 따라 올라가면 대표가 나옵니다(대표는 `parent[x] == x`). 올라가며 만난 노드를 위로 당겨 붙여 다음 찾기를 빠르게 하는 한 줄을 채우세요.', '한 칸 위 대신 두 칸 위를 가리키게 합니다.', NULL, NULL, '[]', 'fill', '["parent[parent[x]]", "parent[x]", "x", "find(x)"]', NULL, '할아버지를 가리키게 하며 올라가면 지나간 길이가 절반으로 줄어듭니다(경로 반씩 줄이기). 재귀로 `parent[x] = find(parent[x])` 라고 쓰면 모두 대표에 바로 붙지만, 길이가 긴 줄에서는 파이썬 재귀 한도에 걸릴 수 있습니다. `find(x)` 는 자기를 끝없이 부릅니다.', '[0]', 'def find(x):
    while parent[x] != x:
        parent[x] = {0}
        x = parent[x]
    return x', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1323 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1323, 3, '작은 쪽을 큰 쪽에', '두 묶음을 합칠 때 **크기가 작은 쪽의 대표를 큰 쪽 대표 아래에** 붙입니다. 이렇게 하면 어떤 장비도 대표까지의 거리가 log₂ n 을 넘지 않습니다. 이유는 무엇인가요?', '어떤 장비의 거리가 1 늘어날 때 그 장비가 속한 묶음의 크기는 어떻게 변할까요?', NULL, NULL, '[]', 'choice', '["거리가 1 늘 때마다 묶음이 두 배 이상 커지므로", "합칠 때마다 묶음의 수가 하나씩 줄어들므로", "큰 묶음의 대표가 처음부터 끝까지 바뀌지 않으므로", "작은 묶음은 합친 뒤 다시 나눠지므로"]', 0, '내 거리가 늘어나는 것은 내가 작은 쪽일 때뿐이고, 그때 묶음은 두 배 이상이 됩니다. 크기는 n 을 넘을 수 없으니 많아야 log₂ n 번입니다. 거꾸로 붙이면 한 줄로 길어져 O(n) 이 될 수 있습니다. 경로 압축과 함께 쓰면 한 번의 평균이 거의 상수입니다(아커만 함수의 역함수, 실제 크기에서는 4 이하).', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1323 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1323, 4, '모두 잇는 데 드는 회선 수', '거점 8곳을 회선으로 모두 이으려고 합니다. 가장 적은 회선으로 잇는다면 회선은 몇 개이고, 거기에 회선을 하나 더 놓으면 무엇이 생길까요?', '회선 하나를 놓을 때마다 묶음이 많아야 하나 줄어듭니다.', NULL, NULL, '[]', 'choice', '["8개, 순환이 생긴다", "7개, 끊긴 곳이 생긴다", "28개, 아무 일도 없다", "7개, 순환이 생긴다"]', 3, '묶음 8개가 1개가 되려면 7번 합쳐야 합니다. 순환 없이 모두 이어진 이 모양이 신장 트리이고, 비용 합이 가장 작은 것이 **최소 신장 트리**입니다. 하나 더 놓으면 이미 이어진 두 곳을 또 이으니 순환이 하나 생깁니다. 28 은 모든 쌍(8 × 7 ÷ 2)입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1323 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1323, 5, '크루스칼이 회선을 버리는 때', '크루스칼은 회선을 **싼 것부터** 보며 고를지 버릴지 정합니다. 버려야 하는 회선은 어떤 것인가요?', '골라도 새로 이어지는 곳이 없는 회선입니다.', NULL, NULL, '[]', 'choice', '["이미 고른 회선과 끝점이 하나 겹치는 회선", "평균보다 비싼 회선", "양 끝의 대표가 이미 같은 회선", "가장 많이 이어진 거점에 닿은 회선"]', 2, '양 끝이 이미 같은 묶음이면 순환만 만들 뿐이라 버립니다. 끝점 하나가 겹치는 것은 이어 붙이는 데 당연히 필요합니다. 정렬에 O(E log E), 회선마다 대표 찾기 두 번이라 전체가 정렬 비용입니다. n − 1 개를 고르면 바로 끝내도 됩니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1323 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1323, 6, '싼 것부터 골라도 되는 이유', '거점을 두 편으로 어떻게 나누든, 두 편을 잇는 회선 중 **가장 싼 것**은 최소 신장 트리에 넣어도 됩니다. 이유를 바르게 설명한 것은 무엇인가요?', '그 회선을 안 쓴 답이 있다고 하고, 거기에 그 회선을 넣어 보세요.', NULL, NULL, '[]', 'choice', '["가장 싼 회선은 언제나 가장 짧은 길에 들어 있다", "다른 답에서 이 회선으로 바꿔 끼워도 안 비싸진다", "두 편 사이의 회선은 늘 하나뿐이라 고를 여지가 없다", "비싼 회선은 어떤 최소 신장 트리에도 들어갈 수 없다"]', 1, '답에 그 회선을 더하면 순환이 생기고, 그 순환에는 두 편을 잇는 다른 회선이 꼭 있습니다. 그것을 빼면 여전히 모두 이어져 있고 비용은 같거나 줄어듭니다. 이런 **바꿔치기** 논증이 탐욕이 맞다는 것을 보이는 대표 방법입니다. 최소 신장 트리는 최단 경로와 다른 문제이고, 비싸도 그것밖에 길이 없으면 씁니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1323 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1323, 7, '프림과 크루스칼', '프림은 한 거점에서 시작해 **지금 묶음에서 밖으로 나가는 가장 싼 회선**을 하나씩 더합니다. 거점이 2천 곳이고 모든 쌍에 회선 후보(약 200만 개)가 있어 좌표로 거리를 계산할 수 있을 때, 프림이 나은 점은 무엇인가요?', '크루스칼은 회선 목록을 만들어 정렬해야 합니다.', NULL, NULL, '[]', 'choice', '["회선 200만 개를 정렬하지 않아도 된다", "크루스칼보다 비용 합이 더 작은 답이 나온다", "거점이 서로 끊겨 있어도 답을 낼 수 있다", "음수 비용이 섞여 있을 때만 쓸 수 있다"]', 0, '프림은 거점마다 "묶음까지 가장 싼 비용" 만 들고 있으면 되어 O(n²) 시간, O(n) 메모리로 끝납니다. 회선이 적은 그래프면 크루스칼이 간단합니다. 두 방법의 비용 합은 늘 같습니다. 거점이 끊겨 있으면 둘 다 하나로 못 잇고, 음수 비용이 있어도 둘 다 됩니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1323 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1323, 8, '끊기는 순서를 거꾸로', '회선 목록과 **끊기는 순서**가 주어지고, 끊길 때마다 네트워크가 몇 조각인지 답해야 합니다. 유니온 파인드는 떼기를 못 하니 거꾸로 풉니다. 순서대로 놓으세요.', '필름을 거꾸로 돌리면 끊기는 일이 잇는 일이 됩니다. 되돌린 회선을 잇기 전의 조각 수가 "그 회선이 끊긴 직후" 입니다.', NULL, NULL, '[]', 'order', '["지금 조각 수를 그 회선이 끊긴 직후의 답으로 적는다", "그 회선을 이어 합쳐지면 조각 수를 1 줄이고, 앞 회선으로 가서 되풀이한다", "적어 둔 답을 뒤집어 끊긴 순서대로 출력한다", "끊긴 순서의 맨 뒤 회선부터 거꾸로 본다", "마지막까지 남는 회선만 이어 조각 수를 센다"]', NULL, '질문을 모두 받아 두고 편한 순서로 처리하는 것을 **오프라인** 처리라고 합니다. 삭제를 거꾸로 보면 추가가 되어 유니온 파인드로 풀립니다. 끊길 때마다 다시 훑으면 O(끊긴 수 × 전체)입니다. 답을 적는 것이 잇는 것보다 먼저라는 점이 자주 틀리는 곳입니다.', '[4, 3, 0, 1, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1323 AND order_index = 8);
