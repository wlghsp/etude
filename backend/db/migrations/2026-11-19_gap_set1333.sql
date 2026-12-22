-- 세트 1333. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1333.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1333, '수학과 정수론: 나머지, 소수, 조합, 행렬로 아주 큰 수 다루기', '알고리즘에 자주 나오는 수학을 필요한 만큼 익힙니다. 유클리드 호제법, 에라토스테네스의 체, 빠른 거듭제곱, 나머지 세계의 나눗셈인 역원, 소인수분해, 조합의 수, 행렬 거듭제곱을 퀴즈로 봅니다. 암호와 해시, 주기 계산의 바탕이기도 합니다.', 'linux', '알고리즘'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1333);
UPDATE quest_set SET display_order = 217, unit_id = (SELECT id FROM unit WHERE id = 217), icon = '🔢' WHERE id = 1333;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '주기가 다른 작업이 언제 겹치는지, 큰 수의 나머지를 어떻게 빨리 구하는지처럼 수학이 필요한 계산을 두려움 없이 짤 수 있어요.' WHERE id = 1333;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1333, 1, '유클리드 호제법', '최대공약수는 `gcd(a, b) = gcd(b, a % b)` 를 b 가 0 이 될 때까지 되풀이해 구합니다. `gcd(252, 198)` 은 얼마인가요?', '252 를 198 로 나눈 나머지는 54, 198 을 54 로 나눈 나머지는 36 입니다.', NULL, NULL, '[]', 'choice', '["18", "9", "54", "6"]', 0, '(252, 198) → (198, 54) → (54, 36) → (36, 18) → (18, 0) 이라 18 입니다. 두 걸음마다 수가 절반 아래로 줄어 O(log) 이고, 100자리 수도 금방입니다. 최소공배수는 `a // gcd(a, b) * b` 입니다. 주기가 12분, 18분인 작업은 lcm 인 36분마다 겹칩니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1333 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1333, 2, '체는 어디서부터 지울까', '에라토스테네스의 체에서 소수 p 의 배수를 지울 때 2p 가 아니라 **p × p 부터** 지워도 됩니다. 까닭은 무엇인가요?', 'p = 7 일 때 14, 21, 28, 35, 42 는 누가 이미 지웠을까요?', NULL, NULL, '[]', 'choice', '["p × p 보다 작은 수는 모두 소수이다", "p × p 보다 작은 배수는 홀수뿐이다", "p 는 홀수라 짝수 배수를 볼 필요가 없다", "더 작은 배수는 더 작은 소수가 이미 지웠다"]', 3, 'p × k (k < p) 는 k 의 소인수가 p 보다 작으므로 그 소수가 이미 지웠습니다. 그래서 p 도 √n 까지만 보면 됩니다. 전체 O(n log log n) 으로 거의 n 에 비례합니다. 큰 수 근처의 좁은 구간만 필요하면 √ 까지의 소수로 그 구간만 지우는 **구간 체**를 씁니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1333 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1333, 3, '빠른 거듭제곱', '`a^e` 를 m 으로 나눈 나머지를 구합니다. e 를 이진수로 보고 필요한 것만 곱합니다. 빈칸을 채우세요.', 'e 의 맨 아래 비트가 1 이면 지금의 a 를 곱하고, a 는 매번 제곱합니다.', NULL, NULL, '[]', 'fill', '["e % 2 == 1", "a * a % m", "a * 2 % m", "e % 2 == 0", "a * result % m"]', NULL, 'e 가 10¹⁸ 이어도 60번이면 됩니다. 파이썬에는 `pow(a, e, m)` 이 있습니다. `a ** e % m` 은 나머지를 내기 전에 어마어마하게 큰 수를 만들어 메모리가 터집니다. 곱셈 대신 행렬 곱이나 함수 두 번 적용하기로 바꿔도 똑같이 통합니다.', '[0, 1]', 'result = 1
while e:
    if {0}:
        result = result * a % m
    a = {1}
    e //= 2', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1333 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1333, 4, '나머지 세계의 나눗셈', '소수 p 에 대해 `(a / b) % p` 를 구하려고 합니다. a 와 b 는 이미 p 로 나눈 나머지만 알고 있습니다(b 의 나머지는 0 이 아닙니다). 어떻게 해야 하나요?', '나머지끼리는 더하기·빼기·곱하기만 그대로 됩니다. 나누기는 "곱해서 1 이 되는 수" 를 곱하는 것으로 바꿉니다.', NULL, NULL, '[]', 'choice', '["a // b % p", "a × b^(p−2) % p", "a % p − b % p", "(a + p) // b % p"]', 1, '페르마의 작은 정리로 `b^(p−1) ≡ 1` 이라 `b^(p−2)` 가 b 의 **역원**입니다. 파이썬은 `pow(b, -1, p)` 로도 구합니다. `a // b` 는 a 가 이미 나머지로 바뀐 뒤라 엉뚱한 값입니다. p 가 소수가 아니면 확장 유클리드로 구하고, b 와 p 의 최대공약수가 1 이어야만 역원이 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1333 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1333, 5, '소인수분해는 어디까지', 'n 을 2부터 차례로 나눠 보며 소인수를 찾습니다. n 이 약 10¹² 일 때, 빠뜨리지 않으려면 나누는 수를 **적어도** 어디까지 시도해야 하나요?', 'n = a × b 라면 둘 중 작은 쪽은 얼마 이하일까요?', NULL, NULL, '[]', 'choice', '["100만", "1만", "5000억", "1조"]', 0, '√(10¹²) = 10⁶ 까지입니다. 거기까지 나누고도 1 보다 큰 수가 남으면 그것은 소수 하나입니다. 자릿수가 두 배가 되면 시간이 제곱이 되어 200자리 수는 이 방법으로 불가능합니다. **소수인지 보기는 쉽고 쪼개기는 어렵다**는 차이 위에 RSA 암호가 서 있습니다. 소수인지는 밀러-라빈 검사로 빠르게 봅니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1333 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1333, 6, '10만 개 중 고르는 방법', '`C(n, r) = n! / (r! (n−r)!)` 를 큰 소수로 나눈 나머지를 10만 번 물어봅니다. n 은 10만 이하입니다. 무엇을 미리 준비하는 것이 좋은가요?', '질문마다 곱셈 두세 번으로 끝나려면 무엇이 표로 있어야 할까요?', NULL, NULL, '[]', 'choice', '["n × r 크기의 파스칼 삼각형", "10만 이하의 소수 목록", "자주 묻는 n 과 r 의 답", "팩토리얼과 그 역원의 표"]', 3, '두 표가 있으면 `fact[n] * inv[r] * inv[n-r]` 로 O(1) 입니다. 파스칼 삼각형 `C(n,r) = C(n-1,r-1) + C(n-1,r)` 은 나눗셈이 없어 간단하지만 10만 × 10만 칸이라 너무 큽니다. n 이 몇천 이하일 때는 좋습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1333 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1333, 7, '행렬 거듭제곱', '하루의 상태가 `f(n) = f(n−1) + f(n−2) + f(n−3)` 으로 정해집니다. n 이 10¹⁸ 일 때 나머지를 구하는 가장 알맞은 방법은 무엇인가요?', '"세 값 묶음 → 다음 세 값 묶음" 은 늘 같은 3×3 행렬을 곱하는 일입니다.', NULL, NULL, '[]', 'choice', '["배열에 앞에서부터 채운다", "메모를 붙인 재귀로 구한다", "3×3 행렬을 거듭제곱한다", "세 값만 들고 반복문을 돈다"]', 2, '행렬을 제곱해 가면 60번 안팎, 한 번에 곱셈 27번이라 순식간입니다. 나머지 방법은 모두 10¹⁸ 걸음이 필요합니다. 지도에서 정확히 k 번 이동하는 방법의 수도 인접 행렬의 k 제곱입니다. 상태가 s 개면 O(s³ log n) 이라 s 는 100 안팎까지가 알맞습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1333 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1333, 8, '조합의 수 표 준비하기', '소수 p 로 나눈 `C(n, r)` 을 빠르게 답하려고 팩토리얼 표 `fact` 와 역원 표 `inv` 를 만듭니다. 역원 구하기(느린 거듭제곱)는 **한 번만** 하려고 합니다. 순서대로 놓으세요.', '`1/(i-1)! = 1/i! × i` 입니다. 그래서 역원은 큰 쪽에서 작은 쪽으로 만들 수 있습니다.', NULL, NULL, '[]', 'order', '["fact[n] × inv[r] × inv[n-r] 로 질문에 답한다", "inv[i-1] = inv[i] × i 로 N 에서 0 까지 내려가며 채운다", "fact[0] 부터 fact[N] 까지 곱해 가며 채운다", "pow 로 fact[N] 의 역원 inv[N] 을 구한다"]', NULL, '거듭제곱 한 번과 곱셈 2N 번이면 준비가 끝납니다. 나머지가 서로 다른 여러 주기를 한꺼번에 맞추는 문제는 **중국인의 나머지 정리**로 두 조건씩 합쳐 풉니다.', '[2, 3, 1, 0]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1333 AND order_index = 8);
