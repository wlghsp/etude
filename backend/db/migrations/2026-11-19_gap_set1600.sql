-- 세트 1600. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1600.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1600, '실행계획 읽기 기초: type·key_len·Extra, ANALYZE, Oracle 실행계획과의 대응', '느린 SQL 을 고치는 일은 실행계획을 읽는 데서 시작합니다. EXPLAIN 의 type 이 말하는 접근 방식의 순서, 인덱스를 쓰는데도 느린 "인덱스 풀 스캔", key_len 으로 결합 인덱스를 몇 열까지 썼는지 세는 법, 예상이 아닌 실제 행 수를 보여 주는 ANALYZE, 그리고 Oracle 실행계획(INDEX RANGE SCAN, TABLE ACCESS BY INDEX ROWID, A-Rows)이 MariaDB 에서는 어떻게 보이는지 익힙니다.', 'linux-db', 'SQL 튜닝'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1600);
UPDATE quest_set SET display_order = 10, unit_id = (SELECT id FROM unit WHERE id = 170), icon = '🧭' WHERE id = 1600;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '느린 쿼리를 받았을 때 실행계획을 보고 표 전체를 읽는지, 인덱스를 몇 열까지 쓰는지, 예상과 실제가 얼마나 다른지 판단할 때' WHERE id = 1600;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1600, 1, 'type 값을 읽는 양이 적은 순서로', 'EXPLAIN 의 `type` 열은 표에 어떻게 접근하는지 보여 줍니다. 아래 다섯 값을 **보통 읽는 양이 적은(좋은) 것부터 많은 것** 순서로 놓으세요.', '기본 키 하나로 딱 한 행을 찾는 것이 가장 적고, 표 전체를 읽는 것이 가장 많습니다. 인덱스를 "처음부터 끝까지" 읽는 것은 어디쯤일지 생각해 보세요.', NULL, NULL, '[]', 'order', '["range: 인덱스의 한 구간만 읽는다", "ALL: 표 전체를 읽는다", "const: 기본 키·유일 키로 한 행만 찾는다", "index: 인덱스 전체를 처음부터 끝까지 읽는다", "ref: 유일하지 않은 인덱스에서 같은 값인 행들을 찾는다"]', NULL, '`const`(PK·UNIQUE 등치, 한 행) → `ref`(일반 인덱스 등치, 같은 값인 행들) → `range`(BETWEEN·>·IN 같은 구간) → `index`(인덱스 전체 스캔) → `ALL`(표 전체 스캔) 순입니다. `index` 는 이름 때문에 좋아 보이지만 인덱스 항목을 전부 읽는다는 뜻이라 `ALL` 바로 앞입니다. 조인에서 쓰이는 `eq_ref`(앞 표의 값마다 PK 로 한 행)는 const 와 ref 사이입니다. Oracle 로 치면 대략 const 는 INDEX UNIQUE SCAN, ref·range 는 INDEX RANGE SCAN, index 는 INDEX FULL SCAN, ALL 은 TABLE ACCESS FULL 입니다.', '[2, 4, 0, 3, 1]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1600 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1600, 2, '인덱스를 쓴다는데 50만 행을 읽는다', '`SELECT cust_id FROM orders WHERE status = ''E''` 의 실행계획입니다. 인덱스는 `ix_cust_status_created (cust_id, status, created_at)` 입니다.

```
table   type   key                      key_len  rows    Extra
orders  index  ix_cust_status_created   13       498852  Using where; Using index
```

이 계획을 바르게 읽은 것은?', 'type 이 index 라는 것과 rows 를 함께 보세요. status 는 인덱스의 몇 번째 열인가요?', NULL, NULL, '[]', 'choice', '["status 가 인덱스에 들어 있으므로 status 가 ''E'' 인 구간만 골라 읽고, rows 는 표 전체 행 수를 참고로 보여 줄 뿐이다", "Using index 가 있으므로 인덱스로 표의 행 위치를 찾은 뒤 status 가 ''E'' 인 행만 표에서 다시 읽어 온다", "status 가 인덱스의 둘째 열이라 한 구간으로 찾을 수 없어서, 인덱스 항목 약 50만 개를 처음부터 끝까지 읽는다(표 행은 읽지 않는다)", "type 이 index 이면 인덱스의 키로 값을 바로 찾았다는 뜻이라 const 다음으로 빠른 접근 방식이고, rows 는 크게 신경 쓰지 않아도 된다"]', 2, 'status 는 결합 인덱스의 둘째 열이라 첫 열 cust_id 조건 없이는 "status=''E'' 구간"이 인덱스에 한 덩어리로 모여 있지 않습니다. 옵티마이저는 표보다 작은 인덱스를 통째로 훑는 쪽(`type=index`, 인덱스 풀 스캔)을 골랐고 rows 가 거의 표 전체입니다. `Using index` 는 필요한 열(cust_id, status)이 인덱스에 다 있어 표를 다시 읽지 않는다는 뜻이지 빨리 찾았다는 뜻이 아닙니다. status 로 자주 찾는다면 status 로 시작하는 인덱스가 필요합니다(Oracle 이라면 INDEX SKIP SCAN 을 고를 수도 있는 모양입니다).', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1600 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1600, 3, 'key_len 8 은 인덱스 몇 열까지 썼다는 뜻인가', '`orders` 표의 열은 `cust_id INT`, `status CHAR(1)`, `created_at DATETIME` 이고 문자셋은 utf8mb4, 세 열 모두 NOT NULL 입니다. `WHERE cust_id = 77 AND status = ''B''` 의 계획이 아래와 같습니다.

```
type  key                      key_len  ref          rows
ref   ix_cust_status_created   8        const,const  1
```

인덱스 `(cust_id, status, created_at)` 의 몇 번째 열까지 찾는 데 썼나요?', 'INT 는 4바이트, utf8mb4 CHAR(1) 은 글자당 최대 4바이트로 잡힙니다. DATETIME 은 5바이트입니다.', NULL, NULL, '[]', 'choice', '["첫 열 cust_id 하나만 썼고, 나머지 4바이트는 기본 키 id 가 붙은 몫이다", "앞 두 열 cust_id·status 까지 썼다(4 + 4 = 8)", "세 열을 모두 썼고, DATETIME 은 조건이 없어 0바이트로 센다", "key_len 은 인덱스 전체 길이라서 몇 열을 썼는지는 알 수 없다"]', 1, 'key_len 은 **찾는 데 실제로 쓴 인덱스 앞부분의 바이트 수**입니다. INT 4 + utf8mb4 CHAR(1) 4 = 8 이므로 앞 두 열을 썼고, ref 열의 `const,const` 도 상수 두 개로 찾았다는 뜻입니다. 세 열을 다 쓰면 4 + 4 + 5 = 13 이 됩니다(NULL 을 허용하는 열은 1바이트, 가변 길이 열은 2바이트가 더 붙습니다). 결합 인덱스가 기대만큼 쓰이는지 볼 때 가장 먼저 key_len 을 셉니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1600 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1600, 4, '예상이 아니라 실제를 보는 명령', 'EXPLAIN 의 rows 는 통계로 어림한 **예상** 값입니다. 쿼리를 실제로 돌려서 실제 읽은 행 수를 함께 보려면 어떻게 하는지 완성하세요.', '이 명령은 쿼리를 정말로 실행합니다. 결과 열 이름은 rows 앞에 "실제(real)"의 앞 글자가 붙습니다.', NULL, NULL, '[]', 'fill', '["ANALYZE", "EXPLAIN", "DESCRIBE", "r_rows", "filtered", "key_len"]', NULL, '`ANALYZE SELECT ...`(MariaDB 10.1+)는 쿼리를 실제로 실행하고 계획에 `r_rows`(표마다 실제 읽은 행 수), `r_filtered`(조건을 통과한 실제 비율)를 붙여 보여 줍니다. `ANALYZE FORMAT=JSON` 은 단계별 시간(r_total_time_ms)까지 줍니다. 실제로 실행하므로 UPDATE·DELETE 에 쓰면 데이터가 바뀝니다. `EXPLAIN`·`DESCRIBE` 는 실행하지 않고 예상만 보여 줍니다. Oracle 의 `DBMS_XPLAN.DISPLAY_CURSOR(format => ''ALLSTATS LAST'')` 에서 E-Rows 와 A-Rows 를 비교하는 것과 같은 목적입니다.', '[0, 3]', '{0} SELECT * FROM orders WHERE cust_id = 77 AND amount < 100;
-- 결과의 rows(예상) 옆에 {1}(실제 읽은 행)와 r_filtered(실제 남은 비율)가 나온다', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1600 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1600, 5, 'rows 10, r_rows 10, r_filtered 0', '`ANALYZE SELECT * FROM orders WHERE cust_id = 77 AND amount < 100` 의 결과입니다.

```
type  key      rows  r_rows  filtered  r_filtered  Extra
ref   ix_cust  10    10.00   100.00    0.00        Using where
```

이 결과가 말하는 것은?', 'r_rows 는 인덱스로 찾아 읽은 행, r_filtered 는 그중 WHERE 의 나머지 조건을 통과한 비율입니다.', NULL, NULL, '[]', 'choice', '["예상 10행 중 실제로는 한 행도 읽지 않았으므로 인덱스가 아주 잘 맞은 경우다", "r_filtered 가 0 이면 통계가 없다는 뜻이라 ANALYZE TABLE 을 먼저 해야 계획을 믿을 수 있다", "filtered 100 은 표의 모든 행을 읽었다는 뜻이고 r_filtered 0 은 그중 0% 만 인덱스를 썼다는 뜻이다", "cust_id 인덱스로 10행을 읽었지만 amount < 100 에서 모두 걸러져 결과는 0행이다"]', 3, 'ix_cust 로 cust_id=77 인 10행을 찾아 읽고(r_rows 10), 표에서 읽은 행마다 `amount < 100` 을 검사(Using where)했더니 통과한 비율이 0% 였습니다. 결과는 0행입니다. filtered(예상 100%)와 r_filtered(실제 0%)의 차이는 옵티마이저가 amount 조건의 선택도를 몰랐다는 뜻입니다. 지금은 10행뿐이라 문제가 없지만, 읽고 버리는 행이 많다면 버리는 조건(amount)을 인덱스에 넣을지 검토합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1600 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1600, 6, 'Oracle 의 TABLE ACCESS BY INDEX ROWID 가 없는 계획', '두 쿼리의 계획입니다. 인덱스는 `ix_cust (cust_id)` 와 `ix_cust_status_created (cust_id, status, created_at)` 입니다.

```
-- (가) SELECT * FROM orders WHERE cust_id = 77
type  key                      rows  Extra
ref   ix_cust                  10

-- (나) SELECT cust_id, status FROM orders WHERE cust_id = 77
type  key                      rows  Extra
ref   ix_cust_status_created   10    Using index
```

Oracle 계획이라면 "INDEX RANGE SCAN 뒤 TABLE ACCESS BY INDEX ROWID" 가 붙는 쪽과 붙지 않는 쪽을 바르게 고른 것은?', 'Using index 는 "인덱스만 읽고 끝냈다(커버링)"는 뜻입니다. InnoDB 는 보조 인덱스에서 찾은 기본 키로 표(클러스터드 인덱스)를 다시 찾아갑니다.', NULL, NULL, '[]', 'choice', '["(가)는 인덱스만 읽고 끝나고, (나)는 Using index 가 붙어 표를 한 번 더 읽는다", "둘 다 rows 가 10 으로 같으므로 표를 읽는 횟수도 같고 차이는 인덱스 이름뿐이다", "(가)는 인덱스 뒤에 표를 다시 읽고, (나)는 인덱스만 읽고 끝난다", "둘 다 표를 다시 읽지만 (나)는 결합 인덱스라 그 횟수가 열 개수만큼 줄어든다"]', 2, '(가)는 `SELECT *` 라 인덱스에 없는 열(amount, memo …)을 가져오려고 찾은 10건마다 기본 키로 표를 다시 찾습니다. Oracle 의 TABLE ACCESS BY INDEX ROWID 에 해당하는 이 "랜덤 액세스"가 튜닝의 주 대상입니다. (나)는 필요한 열이 결합 인덱스에 다 있어(`Using index`, 커버링 인덱스) 표를 읽지 않습니다. MariaDB 의 실행계획에는 표를 다시 읽는 단계가 따로 줄로 나오지 않으니 Extra 의 `Using index` 유무로 구분합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1600 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1600, 7, 'ICP: Using index condition', '`WHERE cust_id BETWEEN 10 AND 20 AND status = ''D''` 를 `ix_cust_status_created (cust_id, status, created_at)` 로 읽는 계획의 Extra 에 `Using index condition` 이 보입니다. 뜻으로 맞는 것은?', 'cust_id 가 범위 조건이라 그 뒤 열 status 로는 구간을 좁히지 못합니다. 그래도 status 값은 인덱스 항목 안에 있습니다.', NULL, NULL, '[]', 'choice', '["status 조건으로 인덱스 구간을 cust_id 마다 따로 잘라 읽으므로 다른 status 항목은 아예 읽지 않는다", "인덱스 범위를 읽으며 항목에 든 status 조건을 먼저 검사해, 맞지 않는 항목은 표를 다시 읽지 않고 버린다", "인덱스만으로 결과를 다 만들어 표를 읽지 않는다는 뜻으로, Using index 와 같은 뜻이다", "인덱스 조건이 맞지 않아 옵티마이저가 인덱스를 포기하고 표 전체를 읽는다는 경고다"]', 1, 'Index Condition Pushdown(ICP)입니다. 범위 조건(cust_id BETWEEN) 뒤의 열은 구간을 좁히지 못하지만, 인덱스 항목에 status 값이 있으니 표를 읽기 **전에** 검사해 맞지 않는 항목을 버립니다. 표 랜덤 액세스가 줄어듭니다. 이 계획의 key_len 은 8 로 나오는데, 구간의 시작·끝 값을 (10,''D'')~(20,''D'') 로 잡았다는 뜻일 뿐 그 사이의 다른 status 항목도 모두 지나갑니다. 그 항목들을 걸러 내는 것이 ICP 입니다. 표를 아예 안 읽는 커버링(`Using index`)과는 다릅니다. Oracle 계획에서 인덱스 단계에 붙는 "filter" 술어와 비슷합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1600 AND order_index = 7);
