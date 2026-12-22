-- 세트 1319. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1319.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1319, '비트 연산과 비트마스크: 정수 하나로 집합 다루기', 'AND·OR·XOR·시프트로 켜고 끄고 뒤집고 확인하는 법부터, 가장 낮은 1 비트 떼기, 부분집합 훑기, XOR 로 짝 없는 값 찾기, 큰 정수를 비트 집합으로 쓰는 법까지 퀴즈로 익힙니다. 권한·기능 플래그처럼 실무에서 만나는 모양으로 묻습니다.', 'linux', '알고리즘'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1319);
UPDATE quest_set SET display_order = 203, unit_id = (SELECT id FROM unit WHERE id = 203), icon = '🔢' WHERE id = 1319;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '권한이나 기능 플래그를 정수 하나로 묶어 저장하고, 조건에 맞는 대상을 AND 한 번으로 골라낼 수 있어요.' WHERE id = 1319;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1319, 1, '권한 하나만 끄기', '파일 권한처럼 읽기 = 4(100), 쓰기 = 2(010), 실행 = 1(001) 로 정했습니다. 변수 `p` 에서 다른 권한은 그대로 두고 **쓰기만 끄는** 식은 무엇인가요?', '이미 쓰기가 꺼져 있던 파일에 적용해도 그대로여야 합니다. p = 5 와 p = 7 을 넣어 보세요.', NULL, NULL, '[]', 'choice', '["p | ~2", "p ^ 2", "p & ~2", "p - 2"]', 2, '`~2` 는 쓰기 자리만 0 이고 나머지가 모두 1 이라, AND 하면 그 자리만 꺼집니다. `p ^ 2` 는 뒤집기라 이미 꺼져 있으면 켜 버리고, `p - 2` 도 꺼져 있을 때 엉뚱한 값이 됩니다. 정리하면 켜기 `p | m`, 끄기 `p & ~m`, 뒤집기 `p ^ m`, 확인 `p & m` 입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1319 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1319, 2, '필요한 권한을 모두 가졌나', '요청에 필요한 권한이 `need`(여러 비트일 수 있음), 사용자의 권한이 `have` 입니다. 필요한 권한을 **빠짐없이** 가졌는지 확인하는 식은 무엇인가요?', 'need 가 두 비트인데 have 에 하나만 있을 때를 넣어 보세요. 예: need = 6, have = 4.', NULL, NULL, '[]', 'choice', '["(have & need) != 0", "(have & need) == need", "(have | need) == need", "have >= need"]', 1, '`have & need` 는 필요한 것 중 가진 것만 남깁니다. 그것이 `need` 와 같아야 모두 가진 것입니다. need=6, have=4 면 `4 & 6 = 4` 라 0 은 아니지만 하나가 빠졌습니다. `(have | need) == need` 는 반대로 "필요한 것 말고는 없다" 이고, 크기 비교는 비트와 상관이 없습니다(have=8, need=6).', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1319 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1319, 3, '가장 낮은 1 비트', '`x = 12`(1100) 에서 켜진 비트 중 **가장 낮은 것만** 남긴 값(100, 곧 4)과, 그 비트를 **지운** 값(1000, 곧 8)을 구하는 식을 고르세요.', '음수는 비트를 모두 뒤집고 1 을 더한 것입니다. x - 1 은 가장 낮은 1 을 0 으로, 그 아래 0 들을 1 로 바꿉니다.', NULL, NULL, '[]', 'fill', '["-x", "(x - 1)", "~x", "(x + 1)", "x"]', NULL, '`x & -x` 는 가장 낮은 1 비트만 남깁니다. `x & (x - 1)` 은 그 비트를 지웁니다. 지우기를 0 이 될 때까지 되풀이한 횟수가 켜진 비트 수입니다. `x & ~x` 는 늘 0 입니다. `x & (x - 1) == 0` 이면 2의 거듭제곱인지 확인할 때도 씁니다(x = 0 은 따로 뺍니다). 파이썬은 `&` 가 `==` 보다 먼저라 그대로 맞지만, C·Java·JavaScript 는 `==` 가 먼저라 `(x & (x - 1)) == 0` 처럼 괄호가 필요합니다. 펜윅 트리가 `x & -x` 로 움직입니다.', '[0, 1]', 'lowest = x & {0}
removed = x & {1}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1319 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1319, 4, '짝 없는 값 찾기', '입장 기록과 퇴장 기록을 합친 목록에 직원 번호가 **두 번씩** 나오고, 한 명만 한 번 나옵니다. 모든 번호를 XOR 한 결과는 무엇일까요?', 'a ^ a = 0, a ^ 0 = a 이고 순서를 바꿔도 결과가 같습니다.', NULL, NULL, '[]', 'choice', '["가장 큰 번호", "0", "두 번 나온 번호들의 합", "한 번만 나온 번호"]', 3, '같은 값끼리는 서로 지워져 0 이 되고, 짝 없는 값 하나만 남습니다. 메모리는 변수 하나면 됩니다. 짝 없는 값이 **둘**이면 두 값의 XOR 이 남는데, 거기서 켜진 비트 하나를 골라 그 비트가 있는 번호와 없는 번호로 나눠 다시 XOR 하면 둘을 가를 수 있습니다. RAID 5 의 패리티도 XOR 이라 디스크 하나를 잃어도 되살립니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1319 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1319, 5, '부분집합은 몇 개', '기능 플래그 20개를 켜고 끄는 **모든 조합**을 시험하려고 합니다. 조합을 정수 `0` 부터 `2²⁰ - 1` 까지로 나타내면 몇 개이고, 플래그가 40개로 늘면 어떻게 될까요?', '2¹⁰ 은 약 천입니다.', NULL, NULL, '[]', 'choice', '["약 100만 개, 40개면 약 200만 개", "400개, 40개면 1600개", "약 100만 개, 40개면 약 1조 개", "약 2천 개, 40개면 약 100만 개"]', 2, '2²⁰ ≈ 100만, 2⁴⁰ ≈ 1조입니다. 하나 늘 때마다 두 배라, 비트마스크로 전부 훑는 방법은 20개 안팎까지가 한계입니다. 40개쯤이면 반씩 나눠 20개짜리 둘을 만들고 합치는 방법(중간에서 만나기)을 씁니다. 400 은 제곱으로 잘못 센 값입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1319 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1319, 6, '마스크의 부분집합만 훑기', '`mask` 에 켜진 비트들만으로 만들 수 있는 부분집합을 모두 훑는 코드입니다.

```python
sub = mask
while sub:
    use(sub)
    sub = (sub - 1) & mask
```

`mask = 0b101` 일 때 `use` 에 들어오는 값의 순서는 무엇인가요?', '5 에서 1 을 빼면 4(100), 4 에서 1 을 빼면 3(011) 입니다. 매번 101 과 AND 하세요.', NULL, NULL, '[]', 'choice', '["5, 4, 3, 2, 1", "5, 4, 1", "1, 4, 5", "5, 1"]', 1, '5 → (4 & 5) = 4 → (3 & 5) = 1 → (0 & 5) = 0 에서 끝납니다. `mask` 에 없는 비트는 AND 로 걸러져 부분집합만 큰 값부터 한 번씩 나옵니다. 공집합 0 이 필요하면 따로 처리합니다. 켜진 비트가 k 개면 2ᵏ 번 돕니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1319 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1319, 7, '큰 정수를 비트 집합으로', '파이썬 정수는 크기 제한이 없습니다. 디스크 크기들을 더해 만들 수 있는 합을 정수 `s` 의 비트로 적습니다(합 v 를 만들 수 있으면 v 번 비트가 1, 처음엔 `s = 1`). 크기가 w 인 디스크를 **하나 더 쓸 수 있게** 됐을 때 고치는 식은 무엇인가요?', '만들 수 있던 합마다 w 를 더한 합도 새로 만들 수 있고, 안 쓰는 경우도 그대로 남습니다.', NULL, NULL, '[]', 'choice', '["s |= s << w", "s = s << w", "s += w", "s |= 1 << w"]', 0, '`s << w` 는 만들 수 있던 모든 합에 w 를 한꺼번에 더한 것이고, OR 로 안 쓰는 경우도 남깁니다. 파이썬 안쪽의 C 코드가 30비트 묶음씩 한꺼번에 처리해서, 칸마다 반복문을 도는 것보다 훨씬 빠릅니다. `s = s << w` 는 꼭 써야 하는 경우만 남고, `1 << w` 는 w 하나만 추가합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1319 AND order_index = 7);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1319, 8, '짝 없는 번호 둘 찾기', '모든 번호가 두 번씩 나오고 **서로 다른 두 번호 a, b 만** 한 번씩 나옵니다. 메모리를 거의 쓰지 않고 a 와 b 를 찾는 과정을 순서대로 놓으세요.', '두 번 나온 번호는 XOR 로 지워집니다. a 와 b 를 서로 다른 묶음으로 가를 방법을 생각해 보세요.', NULL, NULL, '[]', 'order', '["x 에서 켜진 비트 하나를 d = x & -x 로 고른다", "목록 전체를 XOR 해서 x = a ^ b 를 얻는다", "찾은 a 와 처음의 x 를 XOR 해서 b 를 얻는다", "목록을 다시 훑어 d 비트가 켜진 번호만 XOR 해서 a 를 얻는다"]', NULL, 'd 비트는 a 와 b 가 서로 다른 자리라, 이 비트로 나누면 a 와 b 가 다른 묶음에 들어갑니다. 두 번 나온 번호는 둘이 같은 묶음에 들어가 지워집니다. 마지막은 `x ^ a = (a ^ b) ^ a = b` 입니다. 목록을 두 번 훑으니 O(n) 이고 변수 몇 개면 됩니다.', '[1, 0, 3, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1319 AND order_index = 8);
