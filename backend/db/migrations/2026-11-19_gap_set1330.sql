-- 세트 1330. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1330.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1330, '펜윅 트리: 값이 바뀌어도 앞부분 합을 빠르게', '값이 자주 바뀌는 배열에서 앞부분 합을 O(log n) 에 구하는 펜윅 트리(BIT)를 익힙니다. 누적 합으로 안 되는 이유, 칸마다 맡은 구간, 가장 낮은 1 비트로 움직이기, 구간 합과 구간 더하기, k 번째 찾기, 뒤집힌 쌍 세기, 할 수 없는 일까지 퀴즈로 봅니다.', 'linux', '알고리즘'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1330);
UPDATE quest_set SET display_order = 214, unit_id = (SELECT id FROM unit WHERE id = 214), icon = '🌲' WHERE id = 1330;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '실시간으로 바뀌는 카운터의 구간 합, 점수판 순위처럼 고치기와 묻기가 섞인 기능을 짧은 코드로 빠르게 만들 수 있어요.' WHERE id = 1330;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1330, 1, '왜 누적 합으로 안 될까', '분마다 요청 수를 담은 배열(n = 10만)에서 **값 바꾸기 10만 번**과 **구간 합 묻기 10만 번**이 섞여 들어옵니다. 누적 합 배열을 쓰면 무엇이 문제일까요?', '앞쪽 값 하나를 바꾸면 누적 합의 몇 칸을 고쳐야 할까요?', NULL, NULL, '[]', 'choice', '["물을 때마다 구간의 값을 처음부터 모두 더해야 한다", "바꿀 때마다 뒤의 누적 합을 모두 고쳐야 한다", "음수가 섞이면 구간 합을 구할 수 없다", "배열보다 메모리를 n 배로 더 쓴다"]', 1, '묻기는 O(1) 이지만 바꾸기가 O(n) 이라 최악 100억 번입니다. 그냥 배열은 반대로 바꾸기 O(1), 묻기 O(n) 입니다. 펜윅 트리는 **둘 다 O(log n)** 으로 균형을 맞춰 약 340만 번이면 됩니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1330 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1330, 2, '칸마다 맡은 구간', '펜윅 트리(1번부터 셈)의 i 번 칸은 **i 에서 끝나는, 길이가 `i & -i`(가장 낮은 1 비트)인 구간**의 합을 담습니다. 12번 칸은 어디부터 어디까지의 합일까요?', '12 = 1100 이고 가장 낮은 1 비트는 4 입니다.', NULL, NULL, '[]', 'choice', '["9 ~ 12", "1 ~ 12", "12 만", "5 ~ 12"]', 0, '길이 4 이고 12 에서 끝나니 9~12 입니다. 홀수 번 칸은 가장 낮은 비트가 1 이라 자기 하나만, 8번 칸은 1~8, 16번 칸은 1~16 을 맡습니다. 배열 한 개만으로 나무 모양이 저절로 만들어집니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1330 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1330, 3, '합 구하기와 값 더하기', '1~i 번의 합을 구할 때와 i 번에 v 를 더할 때, i 를 움직이는 방향이 반대입니다. 빈칸을 채우세요.', '합은 맡은 구간을 떼어 내며 왼쪽으로, 더하기는 자기를 포함하는 더 큰 구간으로 갑니다.', NULL, NULL, '[]', 'fill', '["-=", "+=", "*=", "//="]', NULL, '13(1101) 까지의 합은 13 → 12 → 8 → 0 으로, 켜진 비트를 하나씩 떼며 세 칸만 더합니다. 5(101) 에 더할 때는 5 → 6 → 8 → 16 … 으로 5 를 품는 칸만 고칩니다. 둘 다 많아야 log₂ n 걸음입니다. **0번을 쓰면** `0 & -0 = 0` 이라 `add(0, v)` 가 끝나지 않으니 번호를 1 부터 매깁니다.', '[0, 1]', 'def total(i):
    s = 0
    while i > 0:
        s += tree[i]; i {0} i & -i
    return s

def add(i, v):
    while i <= n:
        tree[i] += v; i {1} i & -i', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1330 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1330, 4, '구간 합', '펜윅 트리로 l 번부터 r 번까지(양 끝 포함)의 합을 구하는 식은 무엇인가요?', '1~r 의 합에서 필요 없는 앞부분을 뺍니다.', NULL, NULL, '[]', 'choice', '["total(r) - total(l)", "total(r + 1) - total(l)", "total(r) - total(l - 1)", "total(r - l + 1)"]', 2, '1~r 에서 1~(l−1) 을 빼면 l~r 이 남습니다. `total(l)` 을 빼면 l 번이 빠집니다. 이렇게 **뺄셈으로 앞부분을 지울 수 있는 연산**이어야 합니다. 최댓값은 1~r 의 최댓값에서 1~(l−1) 의 최댓값을 뺀다고 구해지지 않으므로, 임의 구간의 최댓값은 세그먼트 트리를 씁니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1330 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1330, 5, '값 바꾸기', '7번 서버의 연결 수가 30 에서 45 로 **바뀌었습니다**. 펜윅 트리에는 어떻게 반영해야 할까요?', '펜윅 트리의 고치기는 "더하기" 입니다.', NULL, NULL, '[]', 'choice', '["add(7, 45)", "add(7, 15)", "tree[7] = 45", "add(7, 30)"]', 1, '새 값과 옛값의 **차이**를 더합니다. 그래서 지금 값을 담은 배열을 따로 둡니다. `add(7, 45)` 는 75 가 됩니다. `tree[7]` 은 우연히 7번 하나만 맡지만 8번, 16번 칸 등 7 을 품은 칸이 고쳐지지 않아 합이 틀립니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1330 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1330, 6, '구간에 더하고 한 칸 묻기', '이번에는 "l~r 번에 모두 v 를 더하기" 와 "i 번의 지금 값" 이 섞여 옵니다. 펜윅 트리를 그대로 쓰려면 무엇을 담으면 될까요?', '구간 더하기를 두 칸 고치기로 바꾸는 방법을 떠올리세요. 한 칸의 값은 그 배열의 앞부분 합입니다.', NULL, NULL, '[]', 'choice', '["차분 배열", "누적 합 배열", "구간마다의 최댓값", "정렬한 값의 순위"]', 0, '`add(l, v)`, `add(r + 1, -v)` 두 번으로 구간 더하기를 하고, i 번의 값은 `total(i)` 입니다. 차분 배열은 다 더한 뒤 한 번만 볼 수 있었지만, 펜윅 트리에 담으면 **중간에 언제든** 볼 수 있습니다. 구간 더하기와 구간 합을 둘 다 하려면 펜윅 트리 두 개를 쓰거나 느린 갱신 세그먼트 트리를 씁니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1330 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1330, 7, '뒤집힌 쌍을 세는 법', '배열을 앞에서부터 읽으며 "나보다 앞에 있고 나보다 **큰** 값의 수" 를 모두 더하려고 합니다. 값 v(1~n)를 읽을 때마다 할 일은 무엇인가요?', '펜윅 트리의 v 번 칸에 "값 v 가 몇 번 나왔나" 를 담습니다.', NULL, NULL, '[]', 'choice', '["total(v) 를 더하고, add(v, 1)", "앞서 읽은 개수 − total(v − 1) 을 더하고, add(v, 1)", "add(v, 1) 을 하고, total(n) 을 더한다", "앞서 읽은 개수 − total(v) 를 더하고, add(v, 1)"]', 3, '`total(v)` 는 지금까지 나온 v 이하의 수이니, 전체에서 빼면 더 큰 것의 수입니다. `total(v − 1)` 을 빼면 같은 값까지 셉니다. O(n log n) 으로 병합 정렬과 같습니다. 값이 10⁹ 처럼 크면 정렬해 순위로 바꾸는 **좌표 압축**을 먼저 합니다. 이렇게 "값을 자리로, 개수를 내용으로" 두면 순위 문제를 풀 수 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1330 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1330, 8, 'k 번째로 작은 값 찾기', '값마다 개수를 담은 펜윅 트리에서 **k 번째로 작은 값**을 이진 탐색 없이 한 번 내려가며 찾습니다. 순서대로 놓으세요.', '큰 걸음부터 시도하고, k 개를 채우지 않는 동안만 나아갑니다.', NULL, NULL, '[]', 'order', '["pos + step 이 n 이하이고, 그 칸에 담긴 개수가 남은 k 보다 작은지 본다", "자리 pos 를 0 으로, 걸음 step 을 n 이하의 가장 큰 2의 거듭제곱으로 둔다", "step 을 절반으로 줄이고, 1 까지 비교를 되풀이한다", "step 이 0 이 되면 pos + 1 을 답한다", "그렇다면 그 개수를 k 에서 빼고 pos 를 step 만큼 옮긴다"]', NULL, 'pos + step 칸은 마침 `pos+1 ~ pos+step` 구간을 맡고 있어, 한 칸만 보면 그만큼 건너뛸지 알 수 있습니다. log₂ n 걸음입니다. 이진 탐색마다 `total()` 을 부르면 log 가 두 번 붙습니다. "작으면" 이라서 pos 는 개수의 합이 k 보다 작은 마지막 자리가 되고, 그다음 자리가 답입니다. 점수판에서 "지금 k 등의 점수" 를 이렇게 구합니다.', '[1, 0, 4, 2, 3]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1330 AND order_index = 8);
