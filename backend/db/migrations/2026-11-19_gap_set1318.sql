-- 세트 1318. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1318.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1318, '누적 합·차분 배열·스위프 라인: 구간을 한 칸씩 돌지 않는 세 가지 방법', '구간을 다루는 세 기법을 개념부터 익힙니다. 누적 합으로 구간 합을 뺄셈 한 번에, 차분 배열로 구간 더하기를 두 칸에, 스위프 라인으로 겹침을 사건 순서대로 셉니다. 2차원으로 넓히기, 좌표 압축, 경계에서 자주 틀리는 곳도 퀴즈로 봅니다.', 'linux', '알고리즘'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1318);
UPDATE quest_set SET display_order = 202, unit_id = (SELECT id FROM unit WHERE id = 202), icon = '📏' WHERE id = 1318;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '시간대별 부하 합계, 기간마다 더해지는 예약량, 동시 접속 최대치를 구간 길이와 상관없이 빠르게 구할 수 있어요.' WHERE id = 1318;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1318, 1, '누적 합으로 구간 합', '하루 1440분의 요청 수로 누적 합 `P` 를 만들었습니다. `P[0] = 0`, `P[i]` 는 **앞에서 i 개**의 합입니다. 0번부터 셀 때 3번 분부터 7번 분까지(양 끝 포함)의 합은 무엇인가요?', '`P[i]` 가 몇 번 분까지를 담는지부터 확인하세요. `P[1]` 에는 0번 하나만 들어 있습니다.', NULL, NULL, '[]', 'choice', '["P[7] - P[3]", "P[8] - P[3]", "P[7] - P[2]", "P[8] - P[2]"]', 1, '`P[8]` 은 0~7번 합, `P[3]` 은 0~2번 합이라 빼면 3~7번이 남습니다. 앞에 0 을 하나 두면 `[l, r)` 구간의 합이 늘 `P[r] - P[l]` 이라 경계 실수가 줄어듭니다. 만들기 O(n), 물을 때마다 O(1) 입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1318 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1318, 2, '차분 배열에 구간 적기', '"l 번부터 r 번까지 v 를 더하라" 는 요청이 수십만 개입니다. 차분 배열 `D` 에는 **값이 바뀌는 곳** 두 군데만 적고, 마지막에 한 번 누적합니다. 빈칸을 채우세요(r 번도 포함).', 'r 번까지는 더해져 있어야 하고, 그다음 칸부터 원래대로 돌아와야 합니다.', NULL, NULL, '[]', 'fill', '["l", "r + 1", "r", "l - 1", "l + 1"]', NULL, '누적하면 l 번부터 v 가 얹히고 r + 1 번에서 다시 빠집니다. `D[r] -= v` 로 적으면 r 번이 빠집니다. r 이 마지막 번호일 때를 위해 `D` 를 한 칸 길게 잡습니다. 요청마다 두 칸이니 전체 O(n + 요청 수) 입니다.', '[0, 1]', 'D[{0}] += v
D[{1}] -= v', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1318 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1318, 3, '둘의 관계', '차분 배열과 누적 합은 서로 **반대 방향**의 연산입니다. 다음 중 차분 배열이 맞는 일은 무엇인가요?', '누적 합은 값이 그대로일 때 "묻는" 일이 많은 경우, 차분은 "바꾸는" 일이 많은 경우입니다.', NULL, NULL, '[]', 'choice', '["값은 그대로 두고 구간 합만 수십만 번 묻는다", "더하기와 구간 합 질문이 번갈아 온다", "값이 하나 바뀔 때마다 전체 최댓값을 묻는다", "구간 더하기를 모두 받은 뒤 최종 값을 한 번 본다"]', 3, '차분은 **바꾸기를 모아 두었다가 마지막에 한 번** 볼 때 좋습니다. 값이 그대로이고 묻기만 많으면 누적 합입니다. 둘이 번갈아 오면 누적을 매번 다시 해야 해서 둘 다 느리고, 펜윅 트리나 세그먼트 트리를 씁니다(뒤 단원).', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1318 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1318, 4, '사각형 하나에 네 칸', '서버 × 시간 표에서 사각형 구간에 v 를 더하는 2차원 차분입니다. 왼쪽 위 (r1, c1), 오른쪽 아래 (r2, c2)를 포함할 때 `D[r1][c1] += v`, `D[r2+1][c1] -= v`, `D[r1][c2+1] -= v` 다음에 **하나 더** 해야 할 일은 무엇인가요?', '오른쪽 아래 바깥은 두 번 빠졌습니다.', NULL, NULL, '[]', 'choice', '["D[r2+1][c2+1] -= v", "D[r2][c2] += v", "D[r2+1][c2+1] += v", "D[r2][c2] -= v"]', 2, '아래 바깥과 오른쪽 바깥을 각각 빼면 둘이 겹치는 오른쪽 아래 바깥은 두 번 빠지니 한 번 돌려줍니다. 다 적은 뒤 가로로 한 번, 세로로 한 번 누적하면 최종 표가 됩니다. 사각형 크기와 상관없이 네 칸만 고칩니다. 반대로 사각형 **합**을 여러 번 물을 때는 2차원 누적 합 `P` 로 `P[r2+1][c2+1] - P[r1][c2+1] - P[r2+1][c1] + P[r1][c1]` 네 칸만 봅니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1318 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1318, 5, '끝 시각까지 포함하는 구간', '점검 기록 `[1, 10]` 과 `[10, 20]` 은 끝 시각까지 **포함**합니다(시각은 정수). `(시작, +1)`, `(끝, -1)` 사건을 그대로 정렬해 훑었더니 10시의 동시 점검 수가 1 로 나왔습니다. 2 가 나오게 하려면 무엇을 바꿔야 할까요?', '파이썬에서 `(10, -1)` 은 `(10, +1)` 보다 앞에 옵니다. 첫 점검은 실제로 언제부터 없는 것일까요?', NULL, NULL, '[]', 'choice', '["시작 사건을 (시작 + 1, +1) 로 만든다", "끝 사건을 (끝 + 1, -1) 로 만든다", "끝 사건을 (끝 - 1, -1) 로 만든다", "사건을 시각이 큰 것부터 훑는다"]', 1, '포함하는 구간 `[1, 10]` 은 `[1, 11)` 과 같으니 11시에 빠지게 하면 됩니다. 구간을 모두 "끝은 빼고" 로 바꿔 놓으면 경계 규칙이 하나로 줄어 실수가 없습니다. 시각이 정수가 아니면 +1 을 쓸 수 없으니 같은 시각에서 시작을 먼저 처리하도록 정렬 기준을 바꿉니다. 시작을 늦추면 10시에 겹치지 않는 것으로 나옵니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1318 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1318, 6, '시각이 10¹⁸ 까지라면', '접속 구간 10만 개의 시각이 나노초라 10¹⁸ 까지 갑니다. 시각마다 칸을 둔 차분 배열은 만들 수 없습니다. 알맞은 방법은 무엇인가요?', '값이 바뀌는 시각은 모두 몇 개뿐일까요?', NULL, NULL, '[]', 'choice', '["나오는 시각만 정렬해 차례대로 번호를 붙인다", "시각을 100만으로 나눈 나머지를 칸 번호로 쓴다", "배열을 10¹⁸ 칸으로 잡고 안 쓰는 칸은 비워 둔다", "시각의 앞 여섯 자리만 남기고 잘라 쓴다"]', 0, '구간이 10만 개면 값이 바뀌는 시각은 많아야 20만 개입니다. 나온 시각만 정렬해 0, 1, 2… 번호로 바꾸는 것이 **좌표 압축**입니다. 순서가 그대로라 겹침을 바르게 셉니다. 나머지로 쓰거나 잘라 쓰면 다른 시각이 같은 칸이 되어 틀립니다. 겹친 **시간의 길이**가 필요하면 번호 차이가 아니라 원래 시각의 차이를 써야 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1318 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1318, 7, '동시에 도는 작업의 최댓값', '작업 구간 n 개에서 동시에 도는 작업 수의 **최댓값**을 구합니다. 다음 풀이 중 n 이 10만일 때 1초 안에 끝나고 답도 맞는 것은 무엇인가요?', '정렬은 n log n, 모든 쌍 비교는 n² 입니다.', NULL, NULL, '[]', 'choice', '["작업마다 겹치는 다른 작업을 세어 가장 큰 수를 쓴다", "가장 긴 작업 하나와 겹치는 작업만 센다", "전체 작업 시간의 합을 하루 길이로 나눈다", "사건을 정렬해 +1, -1 을 더하며 최댓값을 적는다"]', 3, '사건 20만 개를 정렬해 한 번 훑으면 O(n log n) 입니다. 작업마다 겹치는 수를 세면 O(n²) 이고 답도 틀릴 수 있습니다. A 와 겹치는 B, C 가 서로는 안 겹치면 A 는 둘과 겹치지만 동시에는 2개뿐입니다. 합을 나누면 최댓값이 아니라 평균입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1318 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1318, 8, '사각형들이 덮은 넓이를 훑어 구하기', '스위프 라인은 2차원에도 씁니다. 겹칠 수 있는 직사각형들이 **덮은 전체 넓이**를, 세로선을 왼쪽에서 오른쪽으로 밀며 구하는 과정을 순서대로 놓으세요.', '세로선이 멈추는 곳은 직사각형의 왼쪽 변과 오른쪽 변뿐입니다. 넓이는 두 멈춤 사이에서 생깁니다.', NULL, NULL, '[]', 'order', '["옮겨 온 그 사건의 세로 구간을 더하거나 빼서 덮인 세로 길이를 고친다", "다음 사건의 x 까지 세로선을 옮기며, 지금 덮인 세로 길이 × 옮긴 거리를 넓이에 더한다", "남은 사건이 없을 때까지 옮기기와 고치기를 되풀이하고 넓이를 답한다", "만든 사건을 모두 x 좌표 순으로 정렬한다", "직사각형마다 왼쪽 변은 \\"더하기\\", 오른쪽 변은 \\"빼기\\" 사건으로 만든다"]', NULL, '두 사건 사이에서는 덮인 세로 길이가 변하지 않으므로 직사각형 하나로 계산됩니다. 넓이를 **먼저 더하고** 나서 사건을 반영해야 합니다. 덮인 세로 길이를 빠르게 고치려면 세그먼트 트리를 쓰고, 그러면 전체가 O(n log n) 입니다(세그먼트 트리 단원에서 직접 짭니다).', '[4, 3, 1, 0, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1318 AND order_index = 8);
