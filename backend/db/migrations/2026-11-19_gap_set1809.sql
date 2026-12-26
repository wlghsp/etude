-- 세트 1809. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1809.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1809, '문제만 보고 방법 고르기 1: 어떤 말이 어떤 방법을 가리키나', '알고리즘 단원에서는 단원 이름이 답을 알려 줍니다. 인터뷰에서는 아무도 알려 주지 않습니다. 짧은 문제를 읽고 어떤 방법으로 풀지, 어떤 말을 보고 그렇게 정했는지 고릅니다.', 'quiz', '코딩 인터뷰'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1809);
UPDATE quest_set SET display_order = 1002, unit_id = (SELECT id FROM unit WHERE id = 221), icon = '🧭' WHERE id = 1809;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '처음 보는 문제에서 단서가 되는 말을 찾아내고, 왜 그 방법인지 한 문장으로 설명할 수 있어요.' WHERE id = 1809;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1809, 1, '촬영장 예약', '촬영장 하나에 예약 요청 5만 개가 `[시작, 끝]` 으로 들어왔습니다. 겹치지 않게 받아 **가장 많은 건수**를 받으려 합니다. 무엇부터 하나요?', '한 건을 받은 뒤 남은 시간이 가장 많으려면 어떤 예약을 먼저 받아야 할까요?', NULL, NULL, '[]', 'choice', '["일찍 끝나는 예약부터 겹치지 않으면 받는다", "짧은 예약부터 겹치지 않으면 받는다", "일찍 시작하는 예약부터 겹치지 않으면 받는다", "받는 경우와 안 받는 경우를 모두 해 본다"]', 0, '일찍 끝나는 것을 받으면 뒤에 남는 시간이 가장 많습니다. 짧은 것부터 고르면 두 예약 사이에 걸친 짧은 하나가 둘을 막고, 일찍 시작하는 것부터 고르면 하루 종일 쓰는 예약 하나가 모두 막습니다. 단서는 **"건수가 가장 많게"** 입니다. 금액이 가장 크게였다면 이 방법은 틀립니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1809 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1809, 2, '어느 날부터 느려졌나', '하루 한 번 배포했고, 어느 배포부터 계속 느립니다. 배포는 2,000번이고 한 번 재는 데 10분이 걸립니다. **처음 느려진 배포**를 찾는 방법은 무엇인가요?', '가운데 배포를 재서 느리면, 그 뒤는 볼 필요가 없습니다.', NULL, NULL, '[]', 'choice', '["최근 배포부터 하나씩 거꾸로 잰다", "배포를 느린 순서로 정렬한다", "100번마다 하나씩 모두 잰다", "가운데를 재며 절반씩 버린다"]', 3, '"빠름, 빠름, 느림, 느림" 처럼 **한 번 바뀌면 되돌아오지 않는** 줄에서 바뀌는 자리를 찾는 문제입니다. 절반씩 버리면 11번, 두 시간이면 됩니다. 값이 정렬되어 있지 않아도, 질문의 대답이 이렇게 한 번만 바뀌면 이진 탐색을 쓸 수 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1809 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1809, 3, '합이 딱 k 인 구간', '날마다의 손익이 10만 개 있습니다. **손해(음수)인 날도 있습니다.** 이어진 며칠의 합이 정확히 `k` 인 구간이 몇 개인지 세려 합니다. 어떤 방법인가요?', '창을 밀어 가는 방법은 "넓히면 합이 커진다" 를 믿습니다. 음수가 있으면 그 믿음이 깨집니다.', NULL, NULL, '[]', 'choice', '["창을 넓히고 좁히며 합이 k 일 때 센다", "정렬한 뒤 양 끝에서 좁힌다", "앞에서부터의 합을 적어 두고 견준다", "가장 큰 값부터 더해 간다"]', 2, '구간의 합은 앞에서부터의 합 두 개의 차이입니다. 딕셔너리에 나온 횟수를 적어 두고, 지금 합이 s 라면 앞에서 `s - k` 가 나온 횟수만큼 구간이 생깁니다. 창을 미는 방법은 값이 모두 0 이상일 때만 맞습니다. **"음수도 있습니다"** 가 단서입니다. 조건을 되물어야 하는 까닭이기도 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1809 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1809, 4, '비밀번호 네 자리', '자물쇠의 숫자는 네 자리이고, 한 번에 한 자리를 위나 아래로 한 칸 돌립니다. **닿으면 안 되는 번호** 목록이 있습니다. `0000` 에서 목표 번호까지 **가장 적게 돌리는 횟수**는 어떻게 구하나요?', '번호 하나를 점, 한 칸 돌리기를 선으로 그려 보세요.', NULL, NULL, '[]', 'choice', '["자리마다 가까운 쪽으로 돌린 횟수를 더한다", "번호를 점으로 보고 너비 우선 탐색을 한다", "갈 수 있는 길을 모두 만들어 가장 짧은 것을 고른다", "번호를 작은 것부터 정렬해 따라간다"]', 1, '표나 지도가 나오지 않아도 **상태에서 상태로 한 걸음씩** 가는 가장 짧은 길이면 너비 우선 탐색입니다. 점은 만 개뿐입니다. 자리마다 따로 더하는 것은 막힌 번호가 없을 때만 맞습니다. 모든 길을 만들면 끝나지 않습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1809 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1809, 5, '숫자가 알려 주는 것', '"부품이 `n` 개 있습니다. 어떤 부품을 고르든 되고, 함께 쓸 수 없는 쌍이 있습니다. 성능의 합이 가장 큰 고르기를 구하세요. **1 ≤ n ≤ 18**" 이 문제에서 n 이 18 뿐인 것은 무엇을 뜻할까요?', '2 를 18 번 곱하면 얼마인가요?', NULL, NULL, '[]', 'choice', '["고르는 경우를 모두 해 봐도 된다는 뜻이다", "정렬을 하면 안 된다는 뜻이다", "아무 뜻이 없고 예시를 짧게 하려는 것이다", "메모리를 거의 쓸 수 없다는 뜻이다"]', 0, '고르는 경우는 2^18, 약 26만 가지라 모두 해 볼 수 있습니다. 이 문제는 n 이 커지면 빠른 방법이 알려져 있지 않습니다. n 이 20 안팎이면 모든 고르기, 수백이면 세 겹 반복, 수천이면 두 겹, 10만을 넘으면 정렬이나 한 번 훑기를 먼저 떠올리세요. 인터뷰에서 크기를 되묻는 까닭입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1809 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1809, 6, '끝없이 들어오는 점수', '게임 점수가 하루에 1억 개 들어옵니다. **지금까지의 상위 100개**를 언제든 보여 줘야 하고, 메모리는 넉넉하지 않습니다. 무엇을 들고 있으면 되나요?', '새 점수가 왔을 때 견줄 상대는 지금 100등 하나뿐입니다.', NULL, NULL, '[]', 'choice', '["지금까지의 모든 점수를 정렬한 목록", "크기 100 짜리 힙, 맨 위에 가장 큰 값", "점수마다 나온 횟수를 적은 딕셔너리", "크기 100 짜리 힙, 맨 위에 가장 작은 값"]', 3, '새 점수는 100개 가운데 **가장 작은 값**하고만 견주면 됩니다. 그래서 맨 위에 가장 작은 값이 오는 힙입니다. 큰 것을 모으는데 작은 것이 위로 오는 힙을 쓰는 것이 헷갈리기 쉬운 곳입니다. "버릴 후보가 맨 위에 있어야 한다" 고 말하면 분명합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1809 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1809, 7, '창고 로봇의 속도', '로봇이 상자 더미 `n` 개를 `h` 시간 안에 옮겨야 합니다. 한 시간에는 한 더미만 다루고, 속도 `v` 면 한 시간에 상자 v 개를 옮깁니다. **제시간에 끝나는 가장 느린 속도**를 구하세요. 어떤 방법인가요?', '속도를 하나 정하면 걸리는 시간은 바로 계산됩니다. 속도를 올리면 걸리는 시간이 늘어날 수 있나요?', NULL, NULL, '[]', 'choice', '["가장 큰 더미부터 차례로 옮긴다", "상자 수의 합을 h 로 나눈다", "속도를 정해 놓고 되는지 보며 절반씩 좁힌다", "더미마다 다른 속도를 정해 합이 가장 작게 한다"]', 2, '답을 바로 구하기는 어려워도 **답을 하나 정해 놓고 되는지 보기**는 쉽고, 빠르면 되고 느리면 안 되는 자리가 한 번만 바뀝니다. "~할 수 있는 가장 작은", "~를 넘지 않는 가장 큰" 이 단서입니다. 합을 h 로 나누면 한 시간에 한 더미만 다룬다는 조건을 놓칩니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1809 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1809, 8, '말과 방법 잇기', '문제에 나온 말을 보고 가장 먼저 떠올릴 방법을 고르세요.', '방법의 "수" 만 물으면 하나하나 만들 필요가 없습니다. 목록을 모두 달라고 하면 만들 수밖에 없습니다.', NULL, NULL, '[]', 'fill', '["집합", "너비 우선 탐색", "백트래킹", "동적 계획법", "정렬", "이진 탐색"]', NULL, '모두 담아 달라고 하면 하나씩 만드는 백트래킹입니다. 수만 세면 되면 작은 답을 더해 가는 동적 계획법으로 훨씬 빨라집니다. 가장 적은 걸음은 너비 우선 탐색, 있었는지는 집합입니다. 단서일 뿐 법칙은 아니니, 정한 뒤에는 작은 예시로 맞는지 봅니다.', '[2, 3, 1, 0]', '가능한 조합을 모두 담아 반환하세요 → {0}
목표를 만드는 방법은 몇 가지인가요 → {1}
가장 적은 걸음 수로 도착하세요 → {2}
이 이름이 앞에 나온 적이 있나요 → {3}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1809 AND order_index = 8);
