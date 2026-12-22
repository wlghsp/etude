-- 세트 1327. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1327.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1327, '동적 계획법 심화: 두 글 비교, 구간, 트리, 비트마스크, 자릿수', '상태를 다르게 잡는 다섯 가지 모양을 익힙니다. 두 문자열의 최장 공통 부분열과 편집 거리, 이웃끼리 합치는 구간 동적 계획법, 부하 직원과 상사를 함께 못 고르는 트리 동적 계획법, 방문한 곳을 비트로 적는 순회, 큰 수까지 세는 자릿수 동적 계획법을 퀴즈로 봅니다.', 'linux', '알고리즘'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1327);
UPDATE quest_set SET display_order = 211, unit_id = (SELECT id FROM unit WHERE id = 211), icon = '🧠' WHERE id = 1327;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = 'diff 가 줄을 짝짓는 원리를 이해하고, 순서·구간·트리·방문 여부가 얽힌 최적화 문제에서 상태를 무엇으로 둘지 정할 수 있어요.' WHERE id = 1327;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1327, 1, 'diff 가 하는 일', '두 설정 파일에서 순서를 지키며 **가장 많이 겹치는 줄들**을 찾으면 나머지가 지운 줄과 더한 줄이 됩니다. 앞 파일의 i 줄, 뒤 파일의 j 줄까지 봤을 때의 최장 공통 부분열 길이를 `L[i][j]` 라 할 때, i 번째 줄과 j 번째 줄이 **같으면** 식은 무엇인가요?', '같은 줄끼리 짝지었다면 그 앞은 i − 1 줄과 j − 1 줄까지의 문제입니다.', NULL, NULL, '[]', 'choice', '["max(L[i-1][j], L[i][j-1])", "L[i-1][j] + 1", "L[i-1][j-1] + 1", "L[i][j-1] + L[i-1][j]"]', 2, '같으면 둘을 짝지어 `L[i-1][j-1] + 1`, 다르면 둘 중 하나를 버려 `max(L[i-1][j], L[i][j-1])` 입니다. `L[i-1][j] + 1` 은 뒤 파일의 같은 줄을 두 번 짝지을 수 있어 틀립니다. 표가 n × m 이라 큰 파일에서는 느려, 실제 diff 는 다른 곳이 적을수록 빠른 마이어스 알고리즘을 씁니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1327 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1327, 2, '편집 거리의 세 갈래', '`kubelet` 을 `kublet` 으로 고치는 데 필요한 최소 편집 횟수를 구합니다(한 글자 넣기·지우기·바꾸기가 각각 1). 두 글자가 **다를 때** `D[i][j]` 는 세 값 중 최솟값에 1 을 더합니다. 세 값에 **들어가지 않는** 것은 무엇인가요?', '지우기는 앞 글에서 하나, 넣기는 뒤 글에서 하나, 바꾸기는 둘 다 하나씩 줄어듭니다.', NULL, NULL, '[]', 'choice', '["D[i-1][j]", "D[i-2][j-2]", "D[i][j-1]", "D[i-1][j-1]"]', 1, '지우기 `D[i-1][j]`, 넣기 `D[i][j-1]`, 바꾸기 `D[i-1][j-1]` 셋입니다. 답은 e 하나를 지우는 1 입니다. 한쪽이 비어 있으면 남은 글자 수만큼 넣거나 지워야 하니 `D[i][0] = i`, `D[0][j] = j` 로 시작합니다. 오타 난 명령어에 "혹시 이것인가요" 를 보여 주는 기능이 이 거리를 씁니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1327 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1327, 3, '이웃끼리만 합칠 때', '순서가 정해진 로그 조각들을 **이웃끼리만** 합칩니다. 합칠 때마다 합친 크기만큼 비용이 듭니다. i~j 조각을 하나로 만드는 최소 비용 `C[i][j]` 를 구하려면 무엇을 모두 비교해야 할까요?', '마지막에 합쳐지기 직전에는 왼쪽 덩어리와 오른쪽 덩어리 둘만 남아 있습니다.', NULL, NULL, '[]', 'choice', '["마지막에 갈라진 자리 k 의 모든 후보", "i~j 에서 가장 작은 조각의 모든 위치", "i~j 조각을 늘어놓는 모든 순서", "맨 앞 조각을 합치는 경우와 맨 뒤 조각을 합치는 경우"]', 0, '`C[i][j] = min(C[i][k] + C[k+1][j]) + 합(i..j)` 입니다. 마지막 합치기의 경계 k 로 나누는 **구간 동적 계획법**입니다. 짧은 구간부터 채워야 하고 O(n³) 입니다. 이웃이 아니어도 되면 가장 작은 둘을 계속 합치는 탐욕(허프만)이 맞지만, 이웃만 되면 그 탐욕은 틀릴 수 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1327 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1327, 4, '조직도에서 고르기', '행사에 부를 사람을 고릅니다. **바로 위 상사와 부하는 함께 부를 수 없고**, 사람마다 점수가 있어 합을 가장 크게 합니다. 사람마다 적어 두어야 할 값은 무엇인가요?', '윗사람이 나를 어떻게 쓸지 정하려면 내가 불렸을 때와 안 불렸을 때를 모두 알아야 합니다.', NULL, NULL, '[]', 'choice', '["자신의 점수와 바로 아래 부하들의 점수를 더한 합", "아래쪽에서 점수가 가장 큰 사람 한 명", "맨 위에서 자신까지 내려온 길의 점수 합", "자신을 부를 때와 안 부를 때의 아래쪽 최대 합"]', 3, '부르면 `점수 + 부하들의 "안 부를 때" 합`, 안 부르면 `부하마다 둘 중 큰 값의 합` 입니다. 잎에서 위로 채우면 O(n) 입니다. 층을 하나 걸러 고르는 방법은 틀릴 수 있습니다. 점수가 큰 두 사람이 세 층 떨어져 있을 수도 있기 때문입니다. 나무 모양이면 이렇게 **아래쪽 답을 모아** 위의 답을 만듭니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1327 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1327, 5, '방문한 곳을 비트로', '창고 15곳을 모두 한 번씩 들르고 돌아오는 가장 짧은 길을 구합니다. 상태를 `(들른 곳들의 비트마스크, 지금 있는 곳)` 으로 둡니다. 순서를 모두 해 보는 것(15!)보다 얼마나 줄어들까요?', '상태는 2¹⁵ × 15 개이고, 상태마다 다음 갈 곳 15군데를 봅니다.', NULL, NULL, '[]', 'choice', '["약 100억 번", "약 225번", "약 700만 번", "약 3만 번"]', 2, '2¹⁵ × 15 × 15 ≈ 737만 번입니다. 15! 은 약 1.3조입니다. 앞으로의 길에는 **어디를 들렀는지**만 중요하고 어떤 순서로 들렀는지는 중요하지 않아, 순서가 다른 많은 경우를 한 상태로 합칠 수 있습니다. 그래도 지수라 20곳쯤이 한계입니다. 이것이 외판원 문제의 헬드-카프 방법입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1327 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1327, 6, '자릿수로 세기', '1 부터 N(10¹⁸ 까지)까지 수 중 **숫자 4 가 없는** 수를 셉니다. 앞자리부터 한 자리씩 정하며, 지금까지가 N 의 앞부분과 **똑같은지**(tight)를 상태에 넣습니다. 다음 자리에 놓을 수 있는 가장 큰 숫자를 정하는 빈칸을 채우세요.', '앞자리가 이미 N 보다 작아졌다면 뒤는 무엇이 와도 N 보다 작습니다.', NULL, NULL, '[]', 'fill', '["int(N[i])", "9", "4", "i", "int(N[0])"]', NULL, 'N 의 앞부분과 똑같이 왔을 때만 그 자리 숫자까지로 제한되고, 한 번 작아지면 0~9 가 자유입니다. 자유로워진 뒤의 답은 **남은 자리 수에만** 달려 있어 적어 두고 다시 쓰면 됩니다. 10¹⁸ 개를 세는 일이 자릿수 19 × 상태 몇 개로 줄어듭니다. a 부터 b 까지는 `f(b) - f(a-1)` 입니다.', '[0, 1]', 'limit = {0} if tight else {1}
for d in range(limit + 1):
    if d != 4:
        go(i + 1, tight and d == limit)', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1327 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1327, 7, '메모리를 줄이기', '두 파일이 각각 5만 줄이면 편집 거리 표는 25억 칸입니다. **거리 값만** 필요할 때 메모리를 줄이는 방법은 무엇인가요?', '`D[i][j]` 를 구할 때 쓰는 칸은 어느 줄에 있을까요?', NULL, NULL, '[]', 'choice', '["바로 윗줄과 지금 줄만 남긴다", "대각선에서 먼 칸은 0 으로 채운다", "짝수 줄만 계산하고 홀수 줄은 건너뛴다", "표를 디스크에 두고 필요할 때 읽는다"]', 0, '식이 윗줄과 왼쪽 칸만 쓰므로 두 줄이면 됩니다(5만 칸 × 2). 시간은 여전히 25억이라 파이썬으로는 느리고, 다른 곳이 적다는 것을 알면 대각선 근처만 계산해 시간도 줄입니다. 먼 칸은 0 이 아니라 **아주 큰 값**으로 봐야 합니다. 어떤 줄을 고쳤는지까지 되짚으려면 두 줄만으로는 부족하고, 반씩 나눠 되짚는 허쉬버그 방법을 씁니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1327 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1327, 8, '구간 동적 계획법 채우기', '조각 n 개를 이웃끼리 합치는 최소 비용 표 `C[i][j]` 를 채우는 순서로 놓으세요.', '긴 구간의 답은 그보다 짧은 구간들의 답으로 만들어집니다.', NULL, NULL, '[]', 'order', '["구간 길이를 2 부터 n 까지 하나씩 늘린다", "그 길이의 구간 i~j 마다 갈라지는 자리 k 를 모두 시험해 가장 작은 값을 적는다", "길이 n 까지 끝나면 C[0][n-1] 을 답한다", "누적 합을 만들고, 조각 하나짜리 구간 C[i][i] 를 모두 0 으로 둔다"]', NULL, '바깥 반복이 시작점이 아니라 **길이**인 것이 핵심입니다. 시작점을 앞에서부터 돌면 `C[k+1][j]` 가 아직 비어 있습니다(시작점을 뒤에서부터 도는 것은 됩니다). 비용은 구간 n²/2 개 × 자리 n 개로 O(n³) 입니다.', '[3, 0, 1, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1327 AND order_index = 8);
