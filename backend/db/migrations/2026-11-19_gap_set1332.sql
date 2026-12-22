-- 세트 1332. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1332.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1332, '희소 표, 최소 공통 조상, 제곱근 분할: 미리 적어 두고 건너뛰기', '질문이 아주 많을 때 쓰는 세 가지 준비법을 익힙니다. 길이가 2의 거듭제곱인 구간을 모두 적어 두는 희소 표, 2의 거듭제곱 걸음으로 조상을 찾는 더블링과 최소 공통 조상, √n 칸씩 묶는 제곱근 분할과 질문 순서를 바꾸는 모스 알고리즘을 퀴즈로 봅니다.', 'linux', '알고리즘'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1332);
UPDATE quest_set SET display_order = 216, unit_id = (SELECT id FROM unit WHERE id = 216), icon = '🪜' WHERE id = 1332;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS is_advanced BOOLEAN NOT NULL DEFAULT FALSE;
UPDATE quest_set SET is_advanced = TRUE WHERE id = 1332;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '바뀌지 않는 데이터에 질문이 수십만 개 쏟아질 때, 미리 무엇을 적어 두면 질문마다 바로 답할 수 있는지 고를 수 있어요.' WHERE id = 1332;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1332, 1, '겹쳐도 되는 연산', '희소 표(sparse table)는 구간 하나를 길이가 2의 거듭제곱인 **겹치는 두 조각**으로 덮어 O(1) 에 답합니다. 이 방법으로 바로 답할 수 **없는** 것은 무엇인가요?', '같은 값이 두 번 들어가면 답이 달라지는 것을 찾으세요.', NULL, NULL, '[]', 'choice', '["구간의 최솟값", "구간의 최댓값", "구간 전체의 최대공약수", "구간의 합"]', 3, '최솟값·최댓값·최대공약수는 같은 값을 두 번 넣어도 그대로라 겹쳐도 됩니다. 합은 겹친 부분이 두 번 더해집니다. 합은 값이 안 바뀌면 누적 합, 바뀌면 펜윅 트리로 충분합니다. 희소 표는 값이 **바뀌지 않을 때만** 씁니다. 하나만 바뀌어도 고칠 칸이 많습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1332 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1332, 2, '두 조각 고르기', '3번부터 12번까지(10칸)의 최솟값을 희소 표로 구합니다. 표에는 길이 1, 2, 4, 8, 16 구간의 답이 있습니다. 어느 두 구간을 볼까요?', '10 을 넘지 않는 가장 큰 2의 거듭제곱을 고르고, 하나는 왼쪽 끝에, 하나는 오른쪽 끝에 붙입니다.', NULL, NULL, '[]', 'choice', '["3~10 과 12~19", "3~12 와 5~14", "3~10 과 5~12", "1~8 과 8~15"]', 2, '길이 8 두 개를 양 끝에 붙이면 5~10 이 겹치지만 최솟값이라 괜찮습니다. 겹치지 않게 나누려고 하면(3~10 과 11~12) 조각이 많을 때 log n 개까지 늘어납니다. 3~10 과 12~19 는 11번을 빠뜨리고 구간 밖까지 봅니다. 지수는 `k = (r - l + 1).bit_length() - 1` 로 바로 구하고, 조각 길이는 2^k 입니다. 표는 n log n 칸입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1332 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1332, 3, '2의 거듭제곱 조상 적기', '`up[k][v]` 는 v 에서 **2^k 칸 위**의 조상입니다. `up[0]` 은 부모입니다. 빈칸을 채우세요.', '2^k 칸은 2^(k-1) 칸을 두 번 간 것입니다.', NULL, NULL, '[]', 'fill', '["k - 1", "up[k - 1][v]", "k", "up[0][v]", "v - 1"]', NULL, '이렇게 걸음을 두 배씩 늘려 적는 것을 **더블링**이라고 합니다. 뿌리의 부모는 뿌리 자신으로 두면 밖으로 나갈 걱정이 없습니다. 트리만이 아니라 "다음으로 갈 곳이 하나로 정해진" 모든 것에 쓸 수 있어, 10¹⁸ 걸음 뒤도 60번이면 구합니다.', '[0, 1]', 'for k in range(1, LOG):
    for v in range(1, n + 1):
        up[k][v] = up[{0}][ {1} ]', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1332 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1332, 4, '13칸 위로', '`up` 표로 어떤 점에서 정확히 13칸 위의 조상을 찾습니다. 표를 몇 번 읽어야 하나요?', '13 을 이진수로 써 보세요.', NULL, NULL, '[]', 'choice', '["3번", "4번", "13번", "1번"]', 0, '13 = 8 + 4 + 1 이라 `up[3]`, `up[2]`, `up[0]` 을 차례로 세 번 읽습니다. 어떤 거리든 이진수에서 1 의 개수만큼이라 최대 log₂ n 번입니다. 하나씩 올라가면 깊이만큼 걸려, 한 줄로 긴 트리에서는 n 번이 됩니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1332 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1332, 5, '두 점 사이의 거리', '트리에서 뿌리로부터의 거리 `d` 를 모두 구해 두었습니다. a 와 b 의 **최소 공통 조상**(둘의 공통 조상 중 가장 깊은 점)이 c 일 때, a 와 b 사이의 거리는 무엇인가요?', '뿌리에서 c 까지의 길은 d[a] 에도 d[b] 에도 들어 있습니다.', NULL, NULL, '[]', 'choice', '["d[a] + d[b] − d[c]", "d[a] − d[b] + 2 × d[c]", "|d[a] − d[b]|", "d[a] + d[b] − 2 × d[c]"]', 3, '트리에서 두 점 사이 길은 하나뿐이고 반드시 c 를 지납니다. `(d[a] − d[c]) + (d[b] − d[c])` 입니다. 그래서 거리 질문 수십만 개가 최소 공통 조상 찾기로 바뀝니다. 트리를 도는 순서대로 깊이를 적으면 최소 공통 조상은 **구간의 최솟값** 문제가 되어 희소 표로도 풀립니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1332 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1332, 6, '제곱근 분할의 비용', '배열 10,000칸을 100칸씩 100묶음으로 나눠 묶음마다 합을 적어 둡니다. 임의의 구간 합을 구할 때 최악으로 보는 칸과 묶음의 수는 대략 얼마인가요?', '양 끝의 잘린 묶음은 칸을 하나씩, 가운데는 묶음 합을 봅니다.', NULL, NULL, '[]', 'choice', '["14 안팎", "5,000 안팎", "300 안팎", "10,000 안팎"]', 2, '양 끝에서 100칸 가까이씩, 가운데에서 묶음 100개 가까이입니다. 곧 O(√n) 입니다. 세그먼트 트리의 O(log n) 보다 느리지만, **두 조각의 답을 합치기 어려운 문제**에도 쓸 수 있고 짜기 쉽습니다. 한 칸을 바꾸면 그 묶음만 다시 계산합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1332 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1332, 7, '질문 순서를 바꾸는 모스 알고리즘', '구간마다 "두 번 이상 나온 값의 수" 를 묻는 질문 q 개가 미리 주어졌습니다. 모스(Mo) 알고리즘은 질문을 정렬해 두고 양 끝을 **한 칸씩 움직이며** 답을 고쳐 갑니다. 정렬 기준은 무엇인가요?', '왼쪽 끝은 묶음 안에서만 조금씩 흔들리고, 오른쪽 끝은 한 방향으로만 가게 만들려고 합니다.', NULL, NULL, '[]', 'choice', '["구간의 길이, 길이가 같으면 왼쪽 끝", "왼쪽 끝이 속한 묶음, 같으면 오른쪽 끝", "왼쪽 끝, 같으면 구간의 길이", "질문이 주어진 순서"]', 1, '묶음 하나를 처리하는 동안 오른쪽 끝은 많아야 n 칸, 왼쪽 끝은 질문마다 √n 칸쯤 움직여 모두 O((n + q)√n) 입니다. 왼쪽 끝으로만 정렬하면 오른쪽 끝이 질문마다 크게 오갈 수 있습니다. 질문을 미리 다 받아야 하는 **오프라인** 방법이라, 값이 바뀌거나 바로 답해야 하면 쓰기 어렵습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1332 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1332, 8, '더블링으로 최소 공통 조상 찾기', '`up` 표와 깊이를 구해 둔 뒤, 두 점 a, b 의 최소 공통 조상을 찾는 과정을 순서대로 놓으세요. 둘은 깊이가 다르고, 어느 쪽도 다른 쪽의 조상이 아닙니다.', '같이 올라가려면 먼저 같은 높이에 있어야 합니다. 큰 걸음은 지나칠 수 있으니 "아직 서로 다를 때만" 갑니다.', NULL, NULL, '[]', 'order', '["걸음 1 까지 다 보아 두 점이 공통 조상 바로 아래에 선다", "두 점 중 하나의 부모를 답으로 돌려준다", "큰 걸음부터, 두 점의 조상이 서로 다를 때만 함께 올라간다", "더 깊은 점을 깊이 차이만큼 올려 높이를 맞춘다"]', NULL, '"다를 때만" 올라가므로 공통 조상을 지나치지 않고, 끝나면 둘 다 공통 조상의 바로 아래에 있습니다. 한쪽이 다른 쪽의 조상이라면 높이를 맞춘 순간 같아지므로 그 점이 답입니다. 질문마다 O(log n) 입니다.', '[3, 2, 0, 1]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1332 AND order_index = 8);
