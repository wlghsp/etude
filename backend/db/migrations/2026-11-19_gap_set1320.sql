-- 세트 1320. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1320.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1320, '재귀와 분할 정복: 작은 같은 문제로 쪼개고 합치기', '재귀의 두 부품(멈춤 조건과 줄이기), 호출 스택, 반으로 나누는 분할 정복의 비용 어림, 거듭제곱을 반씩 줄이기, 합치는 일이 무거울 때의 비용, 필요한 쪽만 들어가는 퀵 셀렉트, 재귀가 겹칠 때 생기는 낭비를 퀴즈로 익힙니다.', 'linux', '알고리즘'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1320);
UPDATE quest_set SET display_order = 204, unit_id = (SELECT id FROM unit WHERE id = 204), icon = '🪆' WHERE id = 1320;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '큰 문제를 반씩 쪼개 합치는 풀이를 떠올리고, 그 풀이가 몇 번 도는지 점화식으로 미리 어림할 수 있어요.' WHERE id = 1320;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1320, 1, '재귀가 끝나지 않는 이유', '하위 폴더까지 크기를 더하는 함수입니다. `RecursionError` 가 났습니다. 재귀 함수에서 **반드시** 갖춰야 할 두 가지는 무엇인가요?', '언젠가 멈추려면 멈추는 경우가 있고, 그쪽으로 가까워져야 합니다.', NULL, NULL, '[]', 'choice', '["전역 변수와, 호출마다 그 값을 되돌리는 코드", "반복문과, 반복을 빠져나오는 break", "캐시와, 캐시를 비우는 조건", "멈추는 경우와, 더 작은 문제로 줄이는 호출"]', 3, '바로 답할 수 있는 **멈춤 조건**이 있고, 재귀 호출은 그쪽으로 **더 가까운** 문제여야 합니다. 폴더 예에서는 심볼릭 링크가 위 폴더를 가리키면 문제가 줄지 않아 끝나지 않습니다. 방문한 곳을 적어 두면 막을 수 있습니다. 캐시는 빠르게 할 뿐 꼭 필요하지 않습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1320 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1320, 2, '반으로 나누고 한 번 훑기', '크기 n 문제를 절반 크기 **두 개**로 나눠 풀고, 합치는 데 n 번 일합니다. `T(n) = 2T(n/2) + n` 의 전체 비용은 무엇인가요?', '층마다 하는 일의 합을 그려 보세요. 첫 층 n, 둘째 층 n/2 가 두 개입니다. 층은 몇 개일까요?', NULL, NULL, '[]', 'choice', '["O(n)", "O(n² log n)", "O(n log n)", "O(log n)"]', 2, '층마다 합이 늘 n 이고 층이 log₂ n 개라 n log n 입니다. 병합 정렬이 이 모양입니다. 합치는 일이 O(1) 이면(`2T(n/2) + 1`) O(n), 한쪽만 들어가면(`T(n/2) + 1`) 이진 탐색처럼 O(log n) 이 됩니다. `T(n) = aT(n/b) + f(n)` 꼴의 비용을 이렇게 어림하는 규칙을 **마스터 정리**라고 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1320 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1320, 3, '한쪽만 들어가면', '응답 시간 n 개 중 **k 번째로 작은 값**을 찾습니다. 퀵 셀렉트는 피벗으로 나눈 뒤 k 번째가 들어 있는 **한쪽만** 다시 나눕니다. 반씩 잘 나뉜다면 비용은 얼마일까요?', 'n + n/2 + n/4 + … 를 더해 보세요.', NULL, NULL, '[]', 'choice', '["O(n log n)", "O(n)", "O(log n)", "O(k × n)"]', 1, 'n + n/2 + n/4 + … < 2n 이라 O(n) 입니다. 모두 정렬하면 O(n log n) 입니다. 양쪽을 다 들어가면 층마다 n 이지만, 한쪽만 들어가면 층마다 절반으로 줄어드는 차이입니다. 피벗을 나쁘게 고르면 O(n²) 이 될 수 있어 무작위로 고릅니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1320 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1320, 4, '거듭제곱을 반씩 줄이기', '`x` 의 `n` 제곱을 n 번 곱하지 않고 구합니다. 짝수면 절반 제곱을 한 번 구해 두 번 쓰고, 홀수면 하나를 떼어 냅니다. 빈칸을 채우세요.', 'x¹⁰ 은 x⁵ 을 두 번 곱한 것입니다.', NULL, NULL, '[]', 'fill', '["n // 2", "h * h * x", "n - 1", "h * x", "h * h * h"]', NULL, '절반 제곱 h 를 한 번만 구하고 두 번 곱합니다. 홀수면 `n // 2` 가 내림이라 x 하나가 모자라 더 곱합니다. n 이 10억이어도 호출은 약 30번입니다. `power(x, n//2) * power(x, n//2)` 처럼 **두 번 부르면** 같은 일을 두 번 해 다시 O(n) 이 됩니다.', '[0, 1]', 'def power(x, n):
    if n == 0:
        return 1
    h = power(x, {0})
    return h * h if n % 2 == 0 else {1}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1320 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1320, 5, '같은 문제를 다시 풀 때', '피보나치 수를 `f(n) = f(n-1) + f(n-2)` 그대로 재귀로 짜면 `f(40)` 도 오래 걸립니다. 병합 정렬도 자신을 두 번 부르는데 빠릅니다. 차이는 무엇인가요?', 'f(40) 을 구하는 동안 f(38) 은 몇 번 불릴까요?', NULL, NULL, '[]', 'choice', '["피보나치는 덧셈이라 비교보다 느리다", "병합 정렬은 재귀 깊이가 늘 1 이다", "병합 정렬은 결과를 디스크에 적어 둔다", "피보나치는 같은 작은 문제를 되풀이해 푼다"]', 3, '병합 정렬의 두 절반은 **겹치지 않는** 문제입니다. 피보나치의 f(n-1) 안에는 f(n-2) 가 또 들어 있어 같은 문제를 약 1.6ⁿ 번 풉니다. 이렇게 겹치면 답을 적어 두고 다시 쓰는 **동적 계획법**을 씁니다. 겹치지 않으면 분할 정복으로 충분합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1320 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1320, 6, '합치는 일이 더 무거우면', '크기 n 문제를 절반 크기 두 개로 나누지만, 합칠 때 두 쪽의 모든 쌍을 견주느라 n² 번 일합니다. `T(n) = 2T(n/2) + n²` 의 전체 비용은 무엇인가요?', '첫 층은 n², 둘째 층은 (n/2)² 이 두 개입니다. 아래로 갈수록 층의 합이 어떻게 변하나요?', NULL, NULL, '[]', 'choice', '["O(n² log n)", "O(n log n)", "O(n²)", "O(n³)"]', 2, '층의 합이 n², n²/2, n²/4 … 로 절반씩 줄어 모두 더해도 2n² 미만입니다. **맨 위 층이 전부**인 셈이라, 나눠도 얻는 것이 없습니다. 나누기로 빨라지려면 합치는 일을 가볍게 해야 합니다. 가장 가까운 두 점 문제도 경계 근처 몇 점만 견주게 해서 n² 을 n 으로 줄인 것입니다. 층마다 합이 같으면 log n 이 곱해지고, 아래로 갈수록 커지면 잎의 수가 비용입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1320 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1320, 7, '재귀 깊이', '파이썬의 재귀 한도는 보통 1000 겹입니다. 100만 개짜리 목록을 재귀로 처리할 때 한도에 **걸리지 않는** 것은 무엇인가요?', '깊이가 n 에 비례하는지 log n 에 비례하는지 보세요.', NULL, NULL, '[]', 'choice', '["값 하나를 떼고 나머지로 다시 부르는 합계", "매번 정확히 절반으로 나누는 병합 정렬", "늘 맨 앞을 피벗으로 쓰는 퀵 정렬에 정렬된 입력", "노드마다 다음 노드로 다시 부르는 연결 리스트 훑기"]', 1, '절반씩이면 깊이가 log₂ 100만 ≈ 20 입니다. 나머지는 하나씩만 줄어 깊이가 100만이 됩니다. 이럴 때는 반복문이나 직접 만든 스택으로 바꿉니다. `sys.setrecursionlimit` 를 크게 올리면 한도는 넘지만 스택 메모리가 넘쳐 프로그램이 통째로 죽을 수 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1320 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1320, 8, '가장 가까운 두 점', '평면 위 점 n 개에서 가장 가까운 두 점의 거리를 분할 정복으로 구합니다. 모든 쌍을 비교하지 않는 이 방법을 순서대로 놓으세요.', '두 점이 경계선의 양쪽에 나뉘어 있을 수도 있습니다. 양쪽 답을 알아야 경계 근처를 얼마나 볼지 정해집니다.', NULL, NULL, '[]', 'order', '["왼쪽 절반과 오른쪽 절반에서 각각 가장 가까운 거리를 재귀로 구한다", "점을 x 좌표 순으로 정렬하고 가운데 세로선으로 반씩 나눈다", "d 와 방금 잰 거리 중 가장 작은 값을 답한다", "두 거리 중 작은 것을 d 라 하고, 세로선에서 d 안쪽에 있는 점만 추린다", "추린 점을 y 좌표 순으로 놓고, y 차이가 d 보다 작은 이웃하고만 거리를 잰다"]', NULL, '경계 띠 안에서 y 차이가 d 보다 작은 점은 많아야 몇 개뿐입니다(양쪽 각각에서는 이미 d 이상 떨어져 있으므로). 그래서 합치는 단계가 O(n) 안팎이고 전체가 O(n log n) 에 가깝습니다. "양쪽을 풀고, **경계에 걸친 답**을 따로 본다" 가 분할 정복의 흔한 모양입니다.', '[1, 0, 3, 4, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1320 AND order_index = 8);
