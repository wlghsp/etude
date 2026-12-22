-- 세트 1321. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1321.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1321, '완전 탐색과 백트래킹: 모두 해 보되, 안 될 길은 일찍 접기', '모든 경우를 빠짐없이 만드는 법과 그 수를 어림하는 법, 하나 고르고 들어갔다가 되돌리는 백트래킹, 가지치기, 같은 조합을 두 번 만들지 않기, 반씩 나눠 중간에서 만나기를 퀴즈로 익힙니다.', 'linux', '알고리즘'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1321);
UPDATE quest_set SET display_order = 205, unit_id = (SELECT id FROM unit WHERE id = 205), icon = '🧭' WHERE id = 1321;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '제약이 많은 배치·당번·조합 문제에서 경우의 수를 먼저 어림하고, 모두 해 봐도 되는지 가지치기가 필요한지 판단할 수 있어요.' WHERE id = 1321;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1321, 1, '순서가 있는가 없는가', '서버 10대 중 3대를 골라 점검합니다. (가) **어느 3대**인지만 중요한 경우와 (나) **점검하는 순서**까지 중요한 경우의 가짓수는 각각 얼마인가요?', '(나)를 먼저 세어 보세요. (가)는 같은 3대를 다르게 늘어놓은 것을 하나로 봅니다.', NULL, NULL, '[]', 'choice', '["(가) 120, (나) 720", "(가) 720, (나) 120", "(가) 1000, (나) 720", "(가) 30, (나) 120"]', 0, '순서까지 세면 순열 10 × 9 × 8 = 720, 고르기만 하면 조합 720 ÷ 6 = 120 입니다. 순서가 상관없는데 순열로 만들면 같은 답을 6번씩 보게 됩니다. 파이썬에서는 `itertools.permutations` 와 `combinations` 입니다. 1000 은 같은 서버를 또 골라도 될 때(10³)입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1321 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1321, 2, '몇 개까지 모두 해 볼까', '작업 n 개의 **모든 순서**를 만들어 가장 좋은 것을 고르려고 합니다. 파이썬이 1초에 순서 100만 가지를 본다면, 10초 안에 끝나는 가장 큰 n 은 얼마쯤일까요?', '9! = 362,880, 10! = 3,628,800, 11! ≈ 4천만입니다.', NULL, NULL, '[]', 'choice', '["15", "20", "100", "10"]', 3, '10! ≈ 363만이라 4초쯤, 11! 은 40초쯤 걸립니다. 15! 은 약 1.3조라 보름이 걸립니다. 부분집합(2ⁿ)은 20개 안팎, 순열(n!)은 10개 안팎이 모두 해 볼 수 있는 한계라고 기억해 두면 좋습니다. 그보다 크면 가지치기나 비트마스크 동적 계획법을 씁니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1321 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1321, 3, '고르고, 들어가고, 되돌리기', '날마다 당번을 한 명씩 정하는 백트래킹의 뼈대입니다. 빈칸을 채우세요.', '다음 사람을 시험하기 전에 목록이 고르기 전 상태여야 합니다.', NULL, NULL, '[]', 'fill', '["go(day + 1)", "picked.pop()", "go(day)", "picked.clear()", "return"]', NULL, '고른 뒤 다음 날로 들어가고, 돌아오면 방금 고른 것만 빼서 원래대로 되돌립니다. 되돌리지 않으면 다음 후보를 시험할 때 앞의 선택이 남아 있습니다. `clear()` 는 앞날의 선택까지 지웁니다. 답을 저장할 때 `picked[:]` 로 **복사**하는 것도 중요합니다. 그대로 넣으면 나중에 되돌리면서 저장한 답까지 비워집니다.', '[0, 1]', 'def go(day):
    if day == days:
        answers.append(picked[:])
        return
    for p in people:
        if ok(day, p):
            picked.append(p)
            {0}
            {1}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1321 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1321, 4, '가지치기는 언제', '디스크들 중에서 골라 합이 **정확히 500** 이 되는 조합을 찾습니다. 크기는 모두 양수입니다. 지금까지 고른 합이 520 이 됐을 때 할 일은 무엇인가요?', '앞으로 더 고르면 합은 어떻게 변할까요?', NULL, NULL, '[]', 'choice', '["작은 디스크를 더해 본다", "더 들어가지 않고 되돌아간다", "끝까지 고른 뒤 합을 확인한다", "처음부터 정렬을 다시 한다"]', 1, '모두 양수라 더 골라도 합은 커지기만 하니, 그 아래 경우는 전부 볼 필요가 없습니다. 이렇게 **되돌릴 수 없는 어긋남**을 일찍 알아채 아래 가지를 통째로 버리는 것이 가지치기입니다. 음수가 섞이면 이 가지치기는 틀립니다. 큰 것부터 고르면 어긋남이 더 일찍 드러나 가지가 많이 줄어듭니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1321 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1321, 5, '같은 조합이 여러 번 나올 때', '용량이 `[2, 2, 3]` 인 디스크에서 합이 5 인 조합을 찾았더니 `2 + 3` 이 **두 번** 나왔습니다. 정렬해 둔 목록에서 같은 조합을 한 번만 만들려면 어떻게 할까요?', '첫 자리에 앞의 2 를 고른 경우와 뒤의 2 를 고른 경우가 같은 결과를 만듭니다.', NULL, NULL, '[]', 'choice', '["같은 자리에서 바로 앞과 같은 값이면 건너뛴다", "같은 값은 처음에 하나만 남기고 모두 지운다", "찾은 조합의 합이 같으면 뒤의 것을 버린다", "큰 값부터 시험하도록 순서만 뒤집는다"]', 0, '한 자리의 후보를 차례로 시험할 때 `i > start and a[i] == a[i-1]` 이면 건너뜁니다. 같은 **자리**에서만 건너뛰므로 `2 + 2` 처럼 두 개를 함께 쓰는 조합은 살아 있습니다. 값을 하나만 남기면 2 + 2 를 못 만들고, 합으로 거르면 합이 같은 서로 다른 조합까지 버립니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1321 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1321, 6, '중간에서 만나기', '디스크 40개를 고르는 모든 조합은 2⁴⁰ ≈ 1조 가지입니다. 20개씩 둘로 나눠 각각의 합을 모두 만들고 합치면, 만들어야 하는 합은 몇 개로 줄어들까요?', '20개로 만드는 조합은 약 100만 가지입니다. 양쪽을 따로 만듭니다.', NULL, NULL, '[]', 'choice', '["약 1조의 절반", "약 1600개", "약 100만의 제곱", "약 200만 개"]', 3, '한쪽에 2²⁰ ≈ 100만, 두 쪽이면 약 200만 개입니다. 한쪽을 정렬해 두고, 다른 쪽 합마다 "예산에서 남은 만큼" 을 이진 탐색으로 찾아 짝을 맞춥니다. 모든 짝을 다 붙여 보면 다시 1조가 되니 정렬과 탐색이 꼭 필요합니다. 2⁴⁰ 을 2²⁰ 두 번으로 바꾸는 이 방법을 중간에서 만나기(meet in the middle)라고 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1321 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1321, 7, '칸을 채우는 순서', '스도쿠처럼 빈칸마다 들어갈 수 있는 후보가 다른 문제입니다. 다음에 채울 칸을 **어떻게 고르면** 백트래킹이 가장 빨리 끝날 가능성이 클까요?', '갈래가 9개인 칸과 1개인 칸 중 어디서 먼저 갈라지는 것이 나을까요?', NULL, NULL, '[]', 'choice', '["후보가 가장 많은 칸부터", "왼쪽 위에서 오른쪽 아래로", "후보가 가장 적은 칸부터", "아무 칸이나 무작위로"]', 2, '후보가 하나뿐이면 갈라지지 않고 바로 정해지고, 하나도 없으면 지금 길이 틀렸다는 것을 곧바로 압니다. 갈래가 적은 곳부터 풀면 위쪽에서 갈라지는 수가 줄어 전체 탐색이 크게 줄어듭니다. 많은 칸부터 하면 틀린 길을 여러 갈래로 깊이 들어갑니다. 답이 달라지지는 않고 걸리는 시간만 달라집니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1321 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1321, 8, '백트래킹을 짜기 전에', '서버 12대를 랙 12칸에 하나씩 놓는 문제입니다. "이 둘은 이웃하면 안 된다" 는 규칙이 여럿 있습니다. 풀이를 준비하는 순서로 놓으세요.', '먼저 얼마나 큰지 봐야 가지치기가 필요한지 압니다.', NULL, NULL, '[]', 'order', '["어긋나지 않으면 다음 칸으로 들어가고, 돌아오면 놓은 서버를 뺀다", "모든 배치의 수(12! ≈ 4.8억)를 세어 다 만들 수 없다는 것을 확인한다", "작은 예(서버 4대)에서 모든 순열을 만들어 거른 답과 같은지 비교한다", "한 번에 정할 것을 \\"다음 칸에 놓을 서버 하나\\" 로 잘게 나눈다", "하나 놓을 때마다 바로 앞 칸의 서버와 규칙에 어긋나는지 보고, 어긋나면 들어가지 않게 한다"]', NULL, '크기를 보고 → 결정을 나누고 → 나눈 결정마다 어긋남을 확인하고 → 들어갔다 되돌리고 → 느리지만 확실한 완전 탐색과 답을 맞춰 봅니다. 12칸을 다 놓은 뒤 규칙을 확인하면 4.8억 가지를 모두 만들지만, 놓을 때마다 확인하면 앞 두 칸에서 어긋난 배치의 아래 10! 가지를 한꺼번에 버립니다.', '[1, 3, 4, 0, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1321 AND order_index = 8);
