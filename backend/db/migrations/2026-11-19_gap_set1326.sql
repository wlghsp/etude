-- 세트 1326. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1326.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1326, '동적 계획법 기초: 작은 답을 적어 두고 큰 답을 만들기', '같은 작은 문제를 되풀이해 풀지 않는 동적 계획법을 처음부터 익힙니다. 상태 정하기, 점화식 세우기, 채우는 순서, 위에서 아래로(메모)와 아래에서 위로(표), 배낭 문제의 반복 방향, 고른 것을 되짚기, 탐욕이 틀리는 때를 퀴즈로 봅니다.', 'linux', '알고리즘'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1326);
UPDATE quest_set SET display_order = 210, unit_id = (SELECT id FROM unit WHERE id = 210), icon = '🧩' WHERE id = 1326;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '예산 안에서 고르기, 쉬는 간격 지키기처럼 선택이 다음 선택에 영향을 주는 문제를 표 하나로 정확하게 풀 수 있어요.' WHERE id = 1326;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1326, 1, '언제 쓰는가', '동적 계획법은 문제에 두 가지 성질이 있을 때 씁니다. 하나는 큰 문제의 가장 좋은 답이 **작은 문제의 가장 좋은 답**으로 만들어지는 것입니다. 다른 하나는 무엇인가요?', '적어 두는 것이 이득이 되려면 그 답을 다시 쓸 일이 있어야 합니다.', NULL, NULL, '[]', 'choice', '["작은 문제들이 서로 전혀 겹치지 않는다", "같은 작은 문제가 여러 번 나온다", "입력이 미리 정렬되어 있다", "모든 값이 양수이고 서로 다르다"]', 1, '겹치는 부분 문제와 최적 부분 구조, 두 가지입니다. 겹치지 않으면 적어 둘 필요가 없어 분할 정복으로 충분합니다. 정렬이나 양수는 특정 문제에서만 필요합니다. 이름은 어렵지만 핵심은 **"한 번 푼 것은 적어 두고 다시 쓴다"** 입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1326 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1326, 2, '계단을 오르는 방법', '작업을 한 번에 1개나 2개씩 처리합니다. 작업 n 개를 끝내는 방법의 수를 `f(n)` 이라 할 때, **마지막에** 1개를 처리했는지 2개를 처리했는지로 나누면 점화식은 무엇인가요?', '마지막에 1개를 처리했다면 그 앞은 n − 1 개를 끝내는 방법입니다.', NULL, NULL, '[]', 'choice', '["f(n) = f(n-1) + f(n-2)", "f(n) = f(n-1) × f(n-2)", "f(n) = f(n-1) + 2", "f(n) = 2 × f(n-1)"]', 0, '마지막 한 번으로 나누면 두 경우가 겹치지 않고 빠짐도 없으니 더합니다. f(1)=1, f(2)=2, f(3)=3, f(4)=5 입니다. 점화식을 세울 때는 이렇게 **마지막 선택이 무엇이었나**로 나누는 것이 좋은 출발점입니다. 곱하기는 서로 독립인 두 선택을 이어서 할 때 씁니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1326 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1326, 3, '위에서 아래로: 적어 두기', '재귀에 메모를 더해 한 번 구한 값은 다시 구하지 않게 합니다. 빈칸을 채우세요.', '이미 적어 둔 값이 있으면 바로 돌려주고, 새로 구한 값은 돌려주기 전에 적습니다.', NULL, NULL, '[]', 'fill', '["n in memo", "f(n - 1) + f(n - 2)", "n not in memo", "memo[n - 1]", "f(n)"]', NULL, 'n 마다 한 번만 계산하니 O(n) 이 됩니다. 메모가 없으면 약 1.6ⁿ 번입니다. 파이썬에서는 함수 위에 `@functools.cache` 를 붙이면 같은 일을 해 줍니다. n 이 크면 재귀 한도에 걸리므로, 작은 것부터 반복문으로 표를 채우는 **아래에서 위로** 방식을 씁니다. `memo[n - 1]` 만으로는 아직 적히지 않은 값을 꺼내 오류가 납니다.', '[0, 1]', 'memo = {}
def f(n):
    if n <= 1:
        return 1
    if {0}:
        return memo[n]
    memo[n] = {1}
    return memo[n]', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1326 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1326, 4, '탐욕이 틀리는 동전', '1, 5, 8 크기 조각으로 **정확히 10** 을 만드는데 조각 수를 가장 적게 쓰려고 합니다. 큰 것부터 쓰는 탐욕의 답과 진짜 답은 각각 몇 개인가요?', '탐욕은 8 을 먼저 고릅니다. 남은 2 는 무엇으로 채울까요?', NULL, NULL, '[]', 'choice', '["탐욕 2개, 진짜 2개", "탐욕 3개, 진짜 3개", "탐욕 3개, 진짜 2개", "탐욕 10개, 진짜 2개"]', 2, '탐욕은 8 + 1 + 1 로 3개, 진짜는 5 + 5 로 2개입니다. 동적 계획법은 `d[v] = min(d[v-1], d[v-5], d[v-8]) + 1` 로 **마지막 조각을 모두 비교**해 정확합니다. 1·5·10·50 처럼 큰 것이 작은 것의 배수인 화폐에서는 탐욕도 맞지만, 일반적으로는 틀릴 수 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1326 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1326, 5, '배낭의 반복 방향', '물건을 **하나씩만** 담는 배낭입니다. 용량별 최대 가치 `d` 를 한 줄로 두고 물건(크기 w, 가치 v)마다 고칩니다.

```python
for c in ???:
    d[c] = max(d[c], d[c - w] + v)
```

용량 c 를 어느 방향으로 돌아야 할까요?', '`d[c - w]` 가 이 물건을 넣기 **전**의 값이어야 합니다. 작은 쪽부터 고치면 이미 넣은 값이 됩니다.', NULL, NULL, '[]', 'choice', '["작은 용량에서 큰 용량으로", "큰 용량에서 작은 용량으로", "어느 방향이든 결과가 같다", "홀수 용량을 먼저, 짝수를 나중에"]', 1, '큰 쪽부터 고치면 `d[c-w]` 가 아직 옛값이라 물건이 한 번만 쓰입니다. 작은 쪽부터 고치면 방금 이 물건을 넣은 값에 또 넣게 되어 **여러 번 써도 되는** 배낭의 답이 됩니다. 물건을 무제한으로 쓰는 문제라면 오히려 작은 쪽부터가 맞습니다. O(물건 수 × 용량) 입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1326 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1326, 6, '용량이 10¹² 라면', '배낭 문제에서 물건이 30개, 용량이 10¹² 입니다. 용량마다 칸을 두는 `O(물건 수 × 용량)` 풀이에 대해 맞는 것은 무엇인가요?', '칸이 10¹² 개 필요합니다. 물건 수는 아주 적습니다.', NULL, NULL, '[]', 'choice', '["쓸 수 없고, 반씩 나눠 푸는 방법이 낫다", "물건이 적으니 그대로 써도 1초 안에 끝난다", "용량을 1000으로 나눠 쓰면 정확한 답이 나온다", "어떤 방법으로도 정확히 풀 수 없다"]', 0, '칸이 1조 개라 메모리도 시간도 안 됩니다. 물건이 30개면 15개씩 나눠 2¹⁵ 가지 두 묶음을 합치는 중간에서 만나기로 정확히 풉니다. 용량을 나누면 반올림 때문에 근삿값이 됩니다. O(n × 용량) 은 용량이라는 **수의 크기**에 비례해, 겉보기와 달리 다항 시간이 아닙니다(의사 다항 시간).', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1326 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1326, 7, '무엇을 골랐는지 되짚기', '최대 가치뿐 아니라 **어떤 물건을 골랐는지**도 필요합니다. 표를 다 채운 뒤 되짚는 방법으로 맞는 것은 무엇인가요?', '물건 i 까지 봤을 때와 i − 1 까지 봤을 때의 값을 비교하면 무엇을 알 수 있을까요?', NULL, NULL, '[]', 'choice', '["앞 물건부터, 가치가 큰 것을 용량만큼 담는다", "가치를 크기로 나눈 값이 큰 것부터 담는다", "표에서 가장 큰 값이 있는 줄의 물건만 고른다", "뒤 물건부터, 값이 달라졌으면 고른 것으로 본다"]', 3, '물건 × 용량 표에서 마지막 줄부터 거슬러 올라갑니다. `d[i][c] != d[i-1][c]` 면 물건 i 를 넣은 것이니 적고 c 에서 그 크기를 뺍니다. 같으면 안 넣어도 되는 것입니다. 한 줄로 줄인 표에서는 이 비교를 할 수 없어, 어디서 왔는지를 따로 적어야 합니다. 비율이 큰 것부터 담는 것은 쪼갤 수 있는 물건에서만 맞습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1326 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1326, 8, '점화식을 세우는 순서', '"이틀 연속 점검은 안 되고, 점검한 날의 점수 합을 가장 크게" 라는 문제를 동적 계획법으로 풉니다. 생각하는 순서로 놓으세요.', '무엇을 적을지 정해야 식을 쓸 수 있고, 식을 알아야 어디부터 채울지 정해집니다.', NULL, NULL, '[]', 'order', '["i 일에 점검하는 경우와 안 하는 경우로 나눠 식을 쓴다: max(d[i-1], d[i-2] + 점수)", "d[i] 를 \\"1일부터 i 일까지만 있을 때의 최대 점수\\" 라고 말로 정한다", "식이 앞 값만 보므로 2일부터 앞에서 뒤로 표를 채운다", "작은 예를 손으로 푼 답과 d 의 마지막 값이 같은지 확인한다", "식이 쓰는 앞의 두 값 d[0] 과 d[1] 을 직접 정한다"]', NULL, '상태의 뜻 → 점화식 → 시작값 → 채우는 순서 → 확인입니다. 가장 중요한 것은 첫 단계로, 상태의 뜻을 문장으로 분명히 적지 못하면 식이 흔들립니다. 막히면 상태에 정보를 하나 더 넣어 보세요(예: 마지막에 점검했는지). 비용은 **상태 수 × 상태마다 하는 일**입니다.', '[1, 0, 4, 2, 3]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1326 AND order_index = 8);
