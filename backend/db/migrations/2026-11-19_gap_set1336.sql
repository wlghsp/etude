-- 세트 1336. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1336.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1336, '어려운 문제와 알고리즘 설계: P와 NP, 하한, 근사, 증명', '알고리즘 공부의 마지막 질문들을 다룹니다. 어떤 문제는 왜 빠른 풀이가 알려져 있지 않은지, 그런 문제를 만나면 무엇을 하는지, 더 빨라질 수 없다는 것은 어떻게 아는지, 근사 보장과 상각 분석, 내 풀이가 맞다는 것을 보이는 법을 퀴즈로 봅니다.', 'linux', '알고리즘'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1336);
UPDATE quest_set SET display_order = 220, unit_id = (SELECT id FROM unit WHERE id = 220), icon = '🏔️' WHERE id = 1336;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS is_advanced BOOLEAN NOT NULL DEFAULT FALSE;
UPDATE quest_set SET is_advanced = TRUE WHERE id = 1336;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '풀리지 않는 최적화 문제를 붙잡고 시간을 버리는 대신, 어려운 문제임을 알아보고 근사나 작은 입력용 완전 탐색으로 방향을 바꿀 수 있어요.' WHERE id = 1336;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1336, 1, 'NP 의 뜻', '"어떤 문제가 NP 에 속한다" 는 말의 뜻으로 맞는 것은 무엇인가요?', 'NP 는 "못 푼다" 의 줄임말이 아닙니다. 스도쿠는 풀기는 어려워도 채워진 답이 맞는지 보는 것은 쉽습니다.', NULL, NULL, '[]', 'choice', '["다항 시간 안에 풀 수 없음이 증명되었다", "답을 구하는 데 반드시 2ⁿ 시간이 걸린다", "컴퓨터로는 원리적으로 풀 수 없다", "답이 주어지면 맞는지 빠르게 확인할 수 있다"]', 3, '빠르게란 입력 크기의 다항식 시간이란 뜻입니다. 빠르게 **풀 수 있는** 문제의 모음이 P 이고, P 의 문제는 모두 NP 이기도 합니다. NP 의 모든 문제를 빠르게 풀 수 있는가(P = NP)는 아직 아무도 모릅니다. 원리적으로 못 푸는 문제(멈춤 문제 등)는 또 다른 이야기입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1336 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1336, 2, '어려운 문제를 만났을 때', '가상 머신을 서버에 담아 서버 수를 최소로 하는 문제(빈 패킹)가 NP-난해임을 알았습니다. 매일 가상 머신 3,000대를 배치해야 합니다. 가장 현실적인 대응은 무엇인가요?', '꼭 가장 적은 수가 아니라, 가장 적은 수에 가까우면 되는지 생각해 보세요.', NULL, NULL, '[]', 'choice', '["모든 배치를 다 견주는 풀이를 밤새 돌린다", "서버를 더 사서 완전 탐색을 빠르게 만든다", "좋은 근사 풀이를 쓰고 차이를 재 본다", "풀 수 없으니 손으로 배치한다"]', 2, '큰 것부터 처음 들어가는 서버에 넣기만 해도 최적의 약 11/9 배 안에 듭니다. NP-난해는 "모든 입력에서 빠르고 정확한 풀이를 기대하지 말라" 는 신호일 뿐입니다. 입력이 작으면 비트마스크나 가지치기로 정확히 풀고, 숫자가 작으면 동적 계획법을, 크면 근사나 정수 계획 풀이기를 씁니다. 3,000대면 완전 탐색은 서버를 아무리 늘려도 끝나지 않습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1336 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1336, 3, '환원의 방향', '내 문제 X 가 어렵다는 것을 보이려고 합니다. 이미 어렵다고 알려진 문제 H 와 X 사이에서 무엇을 보여야 하나요?', 'X 를 빠르게 푸는 상자가 있다면 H 도 빠르게 풀린다는 것을 보이려는 것입니다.', NULL, NULL, '[]', 'choice', '["X 를 빠르게 H 로 바꿔 풀 수 있다", "H 를 빠르게 X 로 바꿔 풀 수 있다", "X 와 H 의 입력 크기가 같다", "X 의 빠른 풀이를 못 찾았다"]', 1, 'H 를 X 로 바꿀 수 있으면 X 가 쉬울 때 H 도 쉬워집니다. H 가 어렵다고 믿으니 X 도 어렵습니다. 거꾸로 X 를 H 로 바꾸는 것은 "X 는 H 보다 어렵지 않다" 는 뜻이라 어려움의 근거가 못 됩니다. 대신 이 방향은 **풀이를 얻는 데** 쓰입니다. 짝짓기를 최대 유량으로 바꿔 푸는 것이 그 예입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1336 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1336, 4, '더 빨라질 수 없다는 것', '두 값을 비교하는 것만으로 정렬하면 O(n log n) 보다 빨라질 수 없습니다. 근거는 무엇인가요?', '비교 한 번의 결과는 둘 중 하나입니다. 구별해야 할 순서는 모두 몇 가지일까요?', NULL, NULL, '[]', 'choice', '["n! 가지 순서를 예/아니오로 가려야 한다", "지금까지 더 빠른 방법을 찾지 못했다", "메모리를 n log n 만큼 써야 한다", "값을 모두 한 번씩은 읽어야 한다"]', 0, '비교 k 번으로 가릴 수 있는 것은 2^k 가지뿐이라 `2^k ≥ n!`, 곧 k 는 약 n log₂ n 이상입니다. 이것을 **하한**이라고 합니다. 못 찾은 것과 있을 수 없음을 보인 것은 다릅니다. 값을 모두 읽어야 한다는 것만으로는 O(n) 이라는 약한 하한밖에 안 나옵니다. 계수 정렬이 더 빠른 것은 비교를 쓰지 않아서입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1336 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1336, 5, '두 배를 넘지 않는 근사', '모든 회선의 **적어도 한쪽 끝** 장비에 감시 프로그램을 깔려고 합니다. 최소 대수를 구하는 것은 NP-난해이지만, 아래 풀이는 최소의 2배를 넘지 않습니다. 빈칸을 채우세요.', '아직 덮이지 않은 회선을 만나면 어느 쪽이 나은지 고민하지 말고 둘 다 넣습니다.', NULL, NULL, '[]', 'fill', '["a not in cover and b not in cover", "(a, b)", "a in cover or b in cover", "(a,)", "a not in cover"]', NULL, '이때 고른 회선들은 서로 끝점을 나눠 갖지 않습니다. 그래서 최적의 답도 고른 회선마다 적어도 하나는 넣어야 하고, 우리는 둘씩 넣었으니 최대 2배입니다. **최적을 몰라도 최적과의 차이를 보장**할 수 있다는 것이 근사 알고리즘의 핵심입니다. 한쪽만 넣으면 이 보장이 깨집니다.', '[0, 1]', 'cover = set()
for a, b in edges:
    if {0}:
        cover.update({1})', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1336 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1336, 6, '상각 분석', '이진수 카운터를 0 부터 1 씩 올립니다. 0111 → 1000 처럼 한 번에 비트가 여러 개 뒤집힐 때도 있습니다. 아주 많이 올릴 때, 한 번 올릴 때마다 뒤집히는 비트는 **평균** 몇 개에 가까워지나요?', '맨 아래 비트는 매번, 그 위는 두 번에 한 번, 그 위는 네 번에 한 번 뒤집힙니다.', NULL, NULL, '[]', 'choice', '["1개", "자릿수의 절반", "2개", "자릿수만큼"]', 2, '1 + 1/2 + 1/4 + … 라 2 를 넘지 않습니다. 한 번에 자릿수만큼 뒤집히는 최악이 있어도 **여러 번을 합쳐 나누면** 상수입니다. 이것이 상각 분석이고, 운에 기대는 평균이 아니라 언제나 성립하는 보장입니다. 비싼 일은 그 전에 싼 일이 충분히 쌓여야만 일어나기 때문입니다. 두 배로 늘리는 배열, 유니온 파인드, 단조 스택도 이렇게 분석합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1336 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1336, 7, '미래를 모르고 고르기', '캐시에서 무엇을 버릴지 정하는 LRU 처럼, 앞으로 올 것을 모른 채 그때그때 결정하는 알고리즘을 **온라인** 알고리즘이라고 합니다. 이런 알고리즘이 얼마나 좋은지는 보통 무엇과 견주어 말하나요?', '나중에 전체 기록을 다 보고 나서야 알 수 있는 것과 견줍니다.', NULL, NULL, '[]', 'choice', '["아무것도 하지 않을 때", "미래를 다 알 때의 최선", "무작위로 고를 때의 평균", "가장 많이 쓰이는 제품의 성능"]', 1, '최선의 몇 배 안에 드는지를 **경쟁비**라고 합니다. 캐시라면 "가장 나중에 다시 쓸 것을 버리기"(벨라디)가 미래를 알 때의 최선입니다. 실제로 쓸 수는 없지만, 기록으로 계산해 보면 지금 정책을 고쳐서 얻을 수 있는 이득의 **천장**을 알 수 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1336 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1336, 8, '탐욕이 맞다는 것을 보이기', '"가장 일찍 끝나는 작업부터 고른다" 같은 탐욕이 최적임을 보이는 **교환 논증**을 순서대로 놓으세요.', '최적의 답을 조금씩 탐욕의 답으로 바꿔 가도 손해가 없음을 보이는 방법입니다.', NULL, NULL, '[]', 'order', '["같은 일을 되풀이하면 탐욕의 답이 되므로 탐욕도 최적이라고 맺는다", "그 자리를 탐욕의 선택으로 바꿔도 나빠지지 않음을 보인다", "아무 최적의 답이나 하나 가져온다", "그 답이 탐욕의 선택과 처음 달라지는 곳을 찾는다"]', NULL, '반대로 탐욕이 틀렸다는 것은 **반례 하나**면 충분합니다. 증명이 어려우면 작은 입력을 무작위로 만들어 완전 탐색과 견주어 보세요. 반례가 있다면 대개 금방 나옵니다. 이 분야 실습의 숨은 입력도 그렇게 확인해 두었습니다.', '[2, 3, 1, 0]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1336 AND order_index = 8);
