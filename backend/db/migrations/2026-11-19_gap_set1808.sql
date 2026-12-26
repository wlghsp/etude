-- 세트 1808. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1808.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1808, '코딩 인터뷰 45분 쓰는 법: 되묻기, 예시, 느린 답부터, 손으로 돌려 보기', '코드를 치기 전과 친 다음에 무엇을 하는지 연습합니다. 되물을 것을 고르고, 틀린 곳이 드러나는 예시를 만들고, 느린 답에서 낭비를 찾아 줄이고, 다 쓴 코드를 손으로 돌려 봅니다.', 'quiz', '코딩 인터뷰'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1808);
UPDATE quest_set SET display_order = 1001, unit_id = (SELECT id FROM unit WHERE id = 221), icon = '🎤' WHERE id = 1808;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '모르는 문제를 받아도 무엇부터 할지 알고, 회의에서 요구 사항을 들을 때도 빠진 조건을 먼저 물을 수 있어요.' WHERE id = 1808;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1808, 1, '문제를 들은 바로 다음', '면접관이 말합니다. "요청 기록이 있어요. **가장 많이 요청한 사용자 두 명**을 돌려주는 함수를 써 보세요." 가장 먼저 할 일은 무엇인가요?', '이 말만으로 답이 하나로 정해지나요? 요청 수가 같은 사용자가 셋이면요?', NULL, NULL, '[]', 'choice', '["함수 이름과 인자부터 적기 시작한다", "떠오른 자료구조와 그 까닭을 바로 말한다", "가장 빠른 방법이 떠오를 때까지 조용히 생각한다", "횟수가 같을 때 누구를 고르는지 묻는다"]', 3, '문제에는 일부러 비워 둔 곳이 있습니다. 횟수가 같으면 누구를 고르는지, 두 명이 안 되면 무엇을 돌려주는지에 따라 코드가 달라집니다. 먼저 쓰기 시작하면 다 쓴 뒤에 고치게 되고, 조용히 있으면 면접관은 무엇을 생각하는지 알 수 없습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1808 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1808, 2, '어떤 질문이 답을 바꾸나', '"정수 목록에서 합이 k 인 두 수를 찾아 주세요." 질문할 시간이 한 번뿐이라면, **방법을 바꿀 수 있는** 질문은 무엇인가요?', '대답이 "네" 일 때와 "아니요" 일 때 쓰는 코드가 달라져야 좋은 질문입니다.', NULL, NULL, '[]', 'choice', '["목록이 어느 서비스에서 온 건가요?", "변수 이름은 어떤 규칙으로 지을까요?", "목록은 정렬되어 있나요?", "주석을 달면서 쓰는 게 좋을까요?"]', 2, '정렬되어 있으면 양 끝에서 좁혀 메모리를 쓰지 않고 풀 수 있고, 아니면 본 값을 집합에 적어 가며 풉니다. 나머지 질문은 대답이 무엇이든 코드가 그대로입니다. 값의 크기, 정렬 여부, 같은 값이 있는지, 비어 있을 수 있는지가 늘 물어볼 만한 것입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1808 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1808, 3, '쓸모 있는 예시', '**이어진 값이 계속 커지는 가장 긴 구간**의 길이를 구하는 문제입니다. 손으로 생각해 보려고 예시를 하나만 적는다면 어느 것이 가장 좋을까요?', '예시가 너무 특별하면 틀린 생각도 맞아 보입니다. 후보가 둘 이상 있고, 답이 맨 앞이 아닌 것을 고르세요.', NULL, NULL, '[]', 'choice', '["[1, 2, 3, 4]", "[3, 5, 2, 4, 6, 8, 1]", "[5]", "[9, 7, 4, 2]"]', 1, '마지막 예시에는 `3, 5` 와 `2, 4, 6, 8` 두 후보가 있고 끊기는 곳도 있습니다. 전부 오르는 예시에서는 "길이를 그대로 돌려준다" 는 틀린 생각도 맞습니다. 값 하나짜리나 전부 내리는 것은 다 쓴 뒤 **경계를 확인할 때** 쓰면 좋습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1808 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1808, 4, '45분의 차례', '코딩 인터뷰 한 문제를 푸는 여섯 가지 일입니다. **시간을 가장 덜 버리는 차례**로 놓으세요.', '코드는 방법에 서로 고개를 끄덕인 뒤에 씁니다. 더 빠른 방법은 느린 방법이 있어야 견줄 수 있습니다.', NULL, NULL, '[]', 'order', '["가장 단순한 방법과 그 비용을 말한다", "예시와 경계 값을 넣어 손으로 돌려 본다", "작은 예시를 적고 답을 손으로 구한다", "말한 대로 코드를 쓴다", "낭비를 찾아 더 나은 방법을 말하고 동의를 얻는다", "빠진 조건을 되묻는다"]', NULL, '조건을 모르면 예시의 답도 정할 수 없고, 예시가 없으면 방법이 맞는지 견줄 것이 없습니다. 방법에 동의를 얻고 쓰면 다 쓴 코드를 버리는 일이 없습니다. 마지막 확인은 시간이 남으면 하는 일이 아니라 5분을 떼어 두고 하는 일입니다.', '[5, 2, 0, 4, 3, 1]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1808 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1808, 5, '느린 답만 떠올랐다면', '모든 쌍을 견주는 O(n²) 방법이 바로 떠올랐습니다. 더 빠른 방법이 있을 것 같은데 아직 모르겠습니다. 어떻게 할까요?', '면접관은 머릿속을 볼 수 없습니다. 아무것도 말하지 않은 5분과, 되는 방법 하나를 말한 5분은 다르게 보입니다.', NULL, NULL, '[]', 'choice', '["느린 방법은 감점이니 떠올랐다는 것을 숨긴다", "일단 O(n²) 코드를 끝까지 쓴 다음에 생각한다", "더 빠른 방법을 모르겠으니 힌트를 달라고 한다", "비용과 함께 말하고 줄일 곳을 찾는다"]', 3, '되는 방법을 비용과 함께 말해 두면 **바닥**이 생깁니다. 더 못 줄여도 그 답이 남고, 어디가 느린지 함께 볼 수 있습니다. 숨기면 아무것도 없는 것과 같고, 묻지 않고 끝까지 쓰면 줄일 시간이 사라집니다. "이건 O(n²) 인데 안쪽에서 같은 것을 되풀이해 찾고 있어요" 까지 말하면 가장 좋습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1808 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1808, 6, '낭비를 짚기', '합이 `k` 인 두 수가 있는지 보는 느린 코드입니다. 이 코드를 빠르게 만들려면 **안쪽 반복이 하는 일**을 한마디로 말할 수 있어야 합니다. 무엇을 하고 있나요?

```
for i in range(len(xs)):
    for j in range(i):
        if xs[j] == k - xs[i]:
            return True
return False
```', '`xs[i]` 는 이미 정해져 있습니다. 안쪽 반복은 앞쪽 값들 속에서 한 가지 값만 찾고 있습니다.', NULL, NULL, '[]', 'choice', '["두 수의 합을 빠짐없이 모두 적어 둔다", "앞쪽 값에서 가장 큰 두 수를 골라 둔다", "앞에 나온 값들 속에서 한 값을 찾는다", "앞쪽 값들을 크기순으로 세운다"]', 2, '"앞에 이 값이 있었나" 를 매번 처음부터 찾고 있습니다. 하는 일을 이렇게 말로 바꾸면 고칠 방법이 따라 나옵니다. **있었는지 찾기**는 집합이 한 번에 해 줍니다. 안쪽 반복을 `if k - x in seen` 한 줄로 바꾸면 O(n) 입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1808 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1808, 7, '더 줄일 수 있는지 아는 법', '방법을 하나 찾았는데 더 줄이려 애쓸 가치가 있는지 가늠합니다. 빈칸을 채우세요.', '정렬되지 않은 목록에서 값 하나를 보지 않고 최댓값을 말할 수 있을까요?', NULL, NULL, '[]', 'fill', '["한 번씩", "메모리", "O(n)", "O(log n)", "두 번씩", "시간"]', NULL, '보지 않은 값이 가장 클 수도 있으니 모두 한 번은 봐야 합니다. 이런 **바닥**을 먼저 알면 없는 방법을 찾느라 시간을 쓰지 않습니다. 시간이 이미 바닥이면 메모리를 줄이거나 코드를 짧게 하는 쪽을 봅니다.', '[0, 2, 1]', '정렬되지 않은 목록의 최댓값을 구하려면 모든 값을 적어도 {0} 봐야 한다.
그러니 어떤 방법도 {1} 보다 빠를 수 없다.
지금 방법이 이미 O(n) 이라면, 다음에 줄일 것은 {2} 이다.', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1808 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1808, 8, '막혔을 때', '방법이 떠오르지 않은 채 2분이 지났습니다. 다음 중 가장 나은 행동은 무엇인가요?', '손을 움직이면 규칙이 보일 때가 많습니다. 그리고 하고 있는 일을 말하면 면접관이 도울 수 있습니다.', NULL, NULL, '[]', 'choice', '["작은 예시를 손으로 풀며 소리 내어 말한다", "비슷한 문제를 외운 것이 있는지 계속 떠올린다", "다른 문제로 바꿔 달라고 부탁한다", "확신이 없어도 코드를 쓰기 시작한다"]', 0, '사람은 작은 예시의 답을 대개 쉽게 찾습니다. 그때 내 눈이 한 일(가장 작은 것부터 봤다, 앞에서 본 것을 기억했다)이 곧 방법입니다. 소리 내어 하면 면접관이 어디서 막혔는지 알고 한마디 건넬 수 있습니다. 힌트를 받아들여 나아가는 모습도 평가에 들어갑니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1808 AND order_index = 8);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1808, 9, '손으로 돌려 볼 입력', '이어진 값이 계속 커지는 가장 긴 구간의 길이를 구한다고 쓴 코드입니다. 틀린 곳이 하나 있습니다. **어떤 입력을 넣어야 드러날까요?**

```
best, run = 0, 1
for i in range(1, len(xs)):
    if xs[i] > xs[i - 1]:
        run += 1
        best = max(best, run)
    else:
        run = 1
return best
```', '`best` 는 언제 바뀌나요? 한 번도 바뀌지 않는 입력을 찾아보세요.', NULL, NULL, '[]', 'choice', '["[1, 2, 3]", "[3, 1, 2]", "[1, 2, 1, 2, 3]", "[5, 3, 1]"]', 3, '오르는 곳이 한 번도 없으면 `best` 가 0 인 채로 끝나지만, 값 하나도 길이 1 인 구간이니 답은 1 입니다. 나머지 셋은 맞는 답이 나와 "다 됐다" 고 착각하게 합니다. 다 쓴 뒤에는 잘되는 예시보다 **조건문이 한 번도 참이 되지 않는 입력**, 빈 입력, 값 하나를 먼저 넣어 보세요.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1808 AND order_index = 9);
