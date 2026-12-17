-- 세트 1608. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1608.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1608, '조인 방식: NL·블록 NL·해시 조인, 조인 버퍼, 외부 조인의 순서, Oracle 힌트와 대응', 'MariaDB 10.6 은 인덱스로 안쪽 표를 찾는 NL 조인을 기본으로 하고, 안쪽 표에 쓸 인덱스가 없으면 앞 표의 행을 조인 버퍼에 모아 안쪽 표를 한꺼번에 훑는 블록 NL(BNL)로 바꿉니다. join_cache_level 을 올리면 같은 버퍼로 해시 조인(BNLH)도 합니다. 소트 머지 조인은 없습니다. 조인 버퍼 크기와 안쪽 표를 읽는 횟수, 외부 조인이 순서를 묶는 방식, Oracle 의 LEADING·USE_NL·USE_HASH 와의 대응을 정리합니다.', 'linux-db', 'SQL 튜닝'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1608);
UPDATE quest_set SET display_order = 10, unit_id = (SELECT id FROM unit WHERE id = 173), icon = '🔗' WHERE id = 1608;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '조인이 느릴 때 계획의 조인 방식(NL·BNL·BNLH)과 순서를 보고 인덱스·버퍼·힌트 가운데 무엇을 바꿀지 정할 때' WHERE id = 1608;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1608, 1, '조인 버퍼를 줄였더니 읽기가 늘었다', '`SELECT c.id, c.name FROM upload u JOIN customers c ON c.phone = u.phone ORDER BY c.id` 로 `upload`(3000행)와 `customers`(5만 행)를 조인합니다. c.phone 에는 인덱스가 없어 계획은 `c  ALL  Using join buffer (flat, BNL join)` 입니다. `join_buffer_size` 를 256KB 로 두면 Handler_read_rnd_next 가 56003, 16KB 로 줄이면 156005 였습니다. 무엇이 달라졌나요?', 'BNL 은 앞 표의 행을 버퍼에 채운 다음 안쪽 표를 처음부터 끝까지 한 번 훑으며 버퍼의 모든 행과 비교합니다. 버퍼가 작아 3000행이 한 번에 안 들어가면?', NULL, NULL, '[]', 'choice', '["버퍼가 작으면 upload 를 여러 번 처음부터 다시 읽어 upload 쪽 읽기만 10만 늘었다", "버퍼가 작으면 BNL 대신 NL 로 바뀌어 upload 한 행마다 c 를 인덱스로 찾았다", "작은 버퍼는 디스크 임시 표로 넘쳐서 그 임시 표를 읽은 횟수가 함께 세어졌다", "버퍼에 3000행이 다 안 들어가 세 번 나눠 채웠고, 채울 때마다 c 5만 행을 다시 훑었다"]', 3, '256KB 에서는 3000행이 버퍼 한 번에 들어가 c 를 한 번(5만) 훑었습니다(3001 + 50001 + 정렬 3001 = 56003). 16KB 에서는 버퍼를 세 번 채웠고 그때마다 c 를 처음부터 다시 훑어 5만 × 3 이 되었습니다(156005). BNL 에서 안쪽 표를 읽는 횟수는 "앞 표 행 수 ÷ 버퍼에 들어가는 행 수"입니다. 버퍼를 키우면 읽는 횟수는 줄지만 비교 횟수(3000 × 5만)는 그대로라 여전히 느립니다. 근본 해결은 안쪽 표의 조인 열 인덱스(NL)나 해시 조인입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1608 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1608, 2, '해시 조인을 쓸 수 없는 조인', 'MariaDB 10.6 에서 `SET STATEMENT join_cache_level=4 FOR ...` 로 실행하면 안쪽 표에 쓸 인덱스가 없는 조인이 `hash_ALL ... (flat, BNLH join)` 으로 바뀌었습니다. 아래 조인 조건 가운데 **해시 조인(BNLH)으로 처리할 수 없는** 것은?', '해시 표는 키 값이 정확히 같은 행을 한 번에 찾아 줍니다. 값의 구간을 찾을 수 있을까요?', NULL, NULL, '[]', 'choice', '["ON c.phone = u.phone", "ON o.cust_id = c.id AND o.status = ''E'' AND o.amount > 100", "ON o.created_at BETWEEN p.start_at AND p.end_at", "ON o.amount = c.id AND c.grade = ''G''"]', 2, '해시 조인은 조인 키를 해시해 같은 값끼리 맞추므로 **등치(=) 조건**이 하나 이상 있어야 합니다. BETWEEN 처럼 구간으로만 이어지는 조인은 해시 키를 만들 수 없어 BNL(또는 인덱스가 있으면 range 를 쓰는 NL)로 처리합니다. 등치 조건에 다른 필터(`o.status = ''E''`, `o.amount > 100`)가 붙어도 되고, 서로 다른 의미의 열끼리 같아도(`o.amount = c.id`) 등치이면 해시 키가 됩니다. Oracle 의 해시 조인도 등치 조인에만 쓰고, 구간 조인에는 소트 머지 조인이나 NL 을 씁니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1608 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1608, 3, 'LEFT JOIN 인데 오른쪽 표가 먼저 나왔다', '두 쿼리의 계획 첫 줄(드라이빙 표)이 다릅니다.

```sql
-- (가) 첫 표 c (index 5만), 다음 o (ref)
SELECT c.id, o.id FROM customers c LEFT JOIN orders o ON o.cust_id = c.id AND o.status = ''E'';
-- (나) 첫 표 o (ref ix_status_created, 5000), 다음 c (eq_ref)
SELECT c.id, o.id FROM customers c LEFT JOIN orders o ON o.cust_id = c.id WHERE o.status = ''E'';
```

(나)에서 o 가 먼저 읽힐 수 있는 까닭은?', 'LEFT JOIN 은 짝이 없는 c 행에 o 열을 NULL 로 채워 내보냅니다. WHERE o.status = ''E'' 는 그 NULL 행을 어떻게 할까요?', NULL, NULL, '[]', 'choice', '["LEFT JOIN 은 원래 순서를 정하지 않아서 옵티마이저가 항상 작은 표를 먼저 읽는다", "WHERE 가 NULL 채운 행을 모두 버려 안쪽 조인과 같아졌고, 옵티마이저가 순서를 바꿨다", "ON 에 있던 status 조건이 사라져서 LEFT JOIN 이 RIGHT JOIN 으로 바뀐 것이다", "o 에 인덱스가 있으면 LEFT JOIN 에서도 오른쪽 표를 먼저 읽는 것이 정해진 규칙이다"]', 1, '외부 조인에서는 짝이 없는 행도 남겨야 하므로 바깥쪽 표(c)를 먼저 읽어야 합니다. 그래서 (가)는 c 5만 행을 모두 읽고 각 행마다 o 를 찾습니다. (나)의 `WHERE o.status = ''E''` 는 o 열이 NULL 인 행(짝 없는 c)을 모두 버리므로 결과가 안쪽 조인과 같습니다. MariaDB 는 이를 알아채 안쪽 조인으로 바꾸고(외부 조인 단순화) 5000행인 o 부터 읽습니다. 반대로 "짝 없는 고객도 보여야 한다"는 뜻이었다면 (나)는 결과가 틀린 쿼리입니다. 조건을 ON 에 둘지 WHERE 에 둘지가 결과와 순서를 함께 바꿉니다. Oracle 도 같은 변환을 합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1608 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1608, 4, '해시 조인에서 해시 표를 만드는 쪽', 'MariaDB 계획이 `u  ALL  3000` 다음 줄에 `c  hash_ALL  #hash#$hj  50000  Using join buffer (flat, BNLH join)` 입니다. 해시 표는 어느 쪽 행으로 만들고, 다른 쪽은 무엇을 하나요?', 'MariaDB 의 조인 버퍼에는 앞에서 읽은 표의 행이 담깁니다. BNLH 는 그 버퍼 위에 해시 표를 만듭니다. Oracle 해시 조인의 build·probe 와 비교해 보세요.', NULL, NULL, '[]', 'choice', '["u 3000행으로 해시 표를 만들고, c 를 한 번 훑으며 행마다 해시 표에 찾는다", "c 5만 행으로 해시 표를 만들고, u 3000행을 하나씩 해시 표에 찾는다", "두 표를 모두 해시해 같은 버킷끼리 짝지은 뒤 버킷마다 정렬해 합친다", "해시 표는 c.phone 열에 임시 인덱스로 만들어지고 u 는 그 인덱스로 c 를 찾는다"]', 0, 'BNLH 는 앞 표(u)의 행을 조인 버퍼에 모으고 그 위에 조인 키(phone)의 해시 표를 만듭니다(Oracle 의 build input). 그런 다음 안쪽 표(c)를 한 번 훑으며 행마다 해시 표에서 같은 키를 찾습니다(probe). 그래서 계획에서 **앞에 오는 작은 표**가 해시 표가 되고, 비교 횟수가 3000 × 5만에서 c 행 수 정도로 줄어듭니다. 버퍼가 모자라면 BNL 처럼 나눠 채우고 그때마다 c 를 다시 훑습니다(이 예에서 버퍼 256KB 는 해시 표 공간까지 필요해 c 를 두 번, 1MB 는 한 번 읽었습니다). Oracle 도 보통 작은 쪽을 build input 으로 두며, `SWAP_JOIN_INPUTS` 힌트로 바꿀 수 있습니다. `#hash#$hj` 는 인덱스가 아니라 실행 중에 만드는 해시 키 이름입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1608 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1608, 5, 'Oracle 힌트를 MariaDB 로', 'Oracle 에서 쓰던 조인 힌트를 MariaDB 10.6 문장으로 옮깁니다. 빈칸을 채우세요.', 'MariaDB 10.6 에는 표마다 조인 방식을 정하는 힌트가 없습니다. FROM 에 쓴 순서대로 조인하게 하는 키워드와, 해시 조인을 허락하는 세션 변수를 쓰세요.', NULL, NULL, '[]', 'fill', '["STRAIGHT_JOIN", "FORCE ORDER", "LEADING", "join_cache_level", "join_buffer_size", "optimizer_hash_join"]', NULL, '`SELECT STRAIGHT_JOIN` 은 FROM 에 쓴 순서(c → o)대로 조인하게 합니다(Oracle 의 LEADING·ORDERED 에 해당). 조인 방식은 정하지 않으므로, o.cust_id 에 인덱스가 있으면 NL 이 됩니다. 해시 조인은 `join_cache_level` 을 3 이상(기본 2)으로 올려야 쓸 수 있습니다. 서버 전체에 올리면 다른 쿼리의 계획도 바뀌므로 `SET STATEMENT ... FOR` 로 문장 하나에만 적용합니다. `join_buffer_size` 는 버퍼 크기일 뿐 방식을 바꾸지 않고, `FORCE ORDER` 는 SQL Server 의 힌트입니다. MariaDB 10.6 에는 소트 머지 조인이 없어 USE_MERGE 에 대응하는 것도 없습니다.', '[0, 3]', '-- Oracle: SELECT /*+ LEADING(c) USE_NL(o) */ ... FROM customers c, orders o WHERE ...
SELECT {0} c.id, o.amount FROM customers c JOIN orders o ON o.cust_id = c.id WHERE c.region = ''r1'';

-- Oracle: SELECT /*+ LEADING(u) USE_HASH(c) */ ... FROM upload u, customers c WHERE c.phone = u.phone
SET STATEMENT {1}=4 FOR
SELECT c.id FROM upload u JOIN customers c ON c.phone = u.phone;', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1608 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1608, 6, 'NL 조인 한 번의 흐름', '`SELECT o.amount FROM customers c JOIN orders o ON o.cust_id = c.id WHERE c.region = ''r1'' AND c.grade = ''G''` 가 c(인덱스 ix_region_grade) → o(인덱스 ix_cust) 순서의 NL 조인으로 실행됩니다. 처리 순서대로 놓으세요.', '드라이빙 표에서 행 하나를 얻을 때마다 안쪽 표를 찾으러 갑니다. 안쪽 표는 보조 인덱스로 찾고 나서 행을 읽습니다.', NULL, NULL, '[]', 'order', '["ix_cust 에서 o.cust_id = c.id 인 항목들을 찾는다", "ix_region_grade 에서 region=''r1'', grade=''G'' 구간의 다음 항목(c.id)을 읽는다", "o 의 PK 로 표 행을 읽어 amount 를 결과로 보낸다", "c 의 다음 항목으로 돌아가 구간이 끝날 때까지 되풀이한다"]', NULL, 'NL 조인은 드라이빙 표(c)의 구간에서 행을 하나 얻고, 그 c.id 로 안쪽 표의 인덱스(ix_cust)를 찾고, 찾은 항목의 PK 로 o 의 행을 읽어 결과를 낸 뒤, 다시 c 의 다음 항목으로 돌아갑니다. 안쪽 표를 찾는 횟수 = 드라이빙 표에서 조건을 통과한 행 수(여기서 약 981). 그래서 NL 에서는 **걸러진 결과가 작은 쪽을 먼저**, **안쪽 표는 조인 열 인덱스로** 찾게 하는 것이 기본입니다. Oracle 실행계획의 NESTED LOOPS 도 같은 흐름입니다.', '[1, 0, 2, 3]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1608 AND order_index = 6);
