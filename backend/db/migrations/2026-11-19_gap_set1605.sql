-- 세트 1605. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1605.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1605, '인덱스 액세스: 범위 조건 뒤의 열, BETWEEN 을 IN 으로, 스킵 스캔, NULL 과 인덱스, Oracle 과 다른 점', '결합 인덱스는 앞 열이 범위 조건이 되는 순간 뒤 열로 구간을 좁히지 못합니다. 그래서 범위를 IN 목록으로 바꾸거나, 선두 열 조건이 없는 쿼리에 선두 열의 모든 값을 IN 으로 붙이는 기법이 쓰입니다. Oracle 의 INDEX SKIP SCAN 이 MariaDB 10.6 에는 없다는 점, NULL 이 인덱스에 들어가는지, 인덱스 전체를 읽는 두 방식, ICP 로 줄어드는 표 읽기, 결합 인덱스 열 순서를 정하는 기준까지 정리합니다.', 'linux-db', 'SQL 튜닝'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1605);
UPDATE quest_set SET display_order = 10, unit_id = (SELECT id FROM unit WHERE id = 172), icon = '🗂️' WHERE id = 1605;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '결합 인덱스가 있는데도 많이 읽는 쿼리를 인덱스를 새로 만들지 않고 조건을 바꿔 고칠 수 있는지 판단할 때' WHERE id = 1605;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1605, 1, 'BETWEEN 을 IN 으로 바꿨더니', '인덱스는 `(status, created_at)` 입니다. 두 쿼리는 같은 결과(4035건)를 냅니다. 세션 Handler_read 합은 (가) 27691, (나) 4038 이었습니다.

```sql
-- (가)
SELECT COUNT(*) FROM orders WHERE status BETWEEN ''C'' AND ''E'' AND created_at >= ''2026-12-01'';
-- (나)
SELECT COUNT(*) FROM orders WHERE status IN (''C'', ''D'', ''E'') AND created_at >= ''2026-12-01'';
```

차이가 나는 까닭은?', '인덱스에서 (C, 12월) 항목과 (D, 1월) 항목 사이에는 무엇이 들어 있을까요? IN 은 구간을 몇 개로 나눕니까?', NULL, NULL, '[]', 'choice', '["BETWEEN 은 D 의 1~11월도 지나가고, IN 은 값마다 12월만 읽는다", "IN 은 결과를 캐시해 두고 재사용하지만 BETWEEN 은 매번 표를 다시 읽기 때문이다", "BETWEEN 은 문자열 비교를 할 수 없어서 status 열을 인덱스에서 쓰지 못한다", "IN 목록이 있으면 옵티마이저가 다른 인덱스로 바꾸기 때문에 읽는 양이 줄어든다"]', 0, '결합 인덱스는 status 로 먼저 정렬하고 같은 status 안에서 created_at 으로 정렬합니다. (가)의 구간은 (C, 2026-12-01)부터 E 의 끝까지 한 덩어리라, 그 사이에 있는 D 의 1~11월 항목까지 다 지나가며 created_at 을 검사합니다. (나)는 status 값이 셋으로 정해져 (C, 12월~), (D, 12월~), (E, 12월~) 세 구간만 읽습니다. 앞 열의 범위를 IN 목록으로 바꾸면 뒤 열까지 구간을 좁히는 데 쓸 수 있습니다(SQLP 의 "BETWEEN 을 IN-List 로"). 값 목록이 짧고 정해져 있을 때 씁니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1605 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1605, 2, '선두 열 조건이 없을 때: Oracle 과 MariaDB', '인덱스는 `(status, created_at)` 하나뿐이고, 쿼리는 `WHERE created_at >= ''2026-12-15''` 만 있습니다. status 의 값은 5개입니다. Oracle 과 MariaDB 10.6 에서 이 쿼리가 인덱스를 어떻게 쓸 수 있는지 바르게 말한 것은?', 'Oracle 에는 선두 열 값마다 건너뛰며 찾는 접근 방법이 있습니다. MariaDB 10.6 의 type 값 목록을 떠올려 보세요.', NULL, NULL, '[]', 'choice', '["둘 다 선두 열이 없으면 인덱스를 전혀 쓰지 못하고 표 전체를 읽는다", "둘 다 created_at 이 인덱스에 있으므로 자동으로 그 열부터 찾아 range 로 읽는다", "MariaDB 는 SKIP SCAN 을 하지만 Oracle 은 하지 않으므로 Oracle 에서만 IN 목록을 붙인다", "Oracle 은 SKIP SCAN, MariaDB 10.6 은 status IN (모든 값)으로 흉내"]', 3, 'Oracle 은 선두 열의 NDV 가 작으면 INDEX SKIP SCAN 으로 선두 값마다 하위 구간을 찾아갑니다. MariaDB 10.6 에는 이 방법이 없어서 이 쿼리는 `type=index`(인덱스 전체, Handler 합 500001)가 됩니다. 선두 열의 값이 몇 개로 정해져 있다면 `status IN (''A'',''B'',''C'',''D'',''E'') AND created_at >= ...` 처럼 모든 값을 붙여 스킵 스캔을 손으로 흉내 낼 수 있고, 그러면 `range` 로 7101 만 읽습니다(결과는 같음). 값 목록이 바뀌면 쿼리도 바꿔야 하므로, 자주 쓰는 쿼리라면 created_at 으로 시작하는 인덱스를 따로 두는 것이 보통입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1605 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1605, 3, 'IS NULL 과 인덱스', '`coupon_code` 열은 NULL 을 허용하고 인덱스가 하나(coupon_code 한 열)만 있습니다. `WHERE coupon_code IS NULL` 을 두 DB 에서 실행하면?', 'Oracle 의 B-트리 인덱스는 인덱스 열이 모두 NULL 인 행을 저장하지 않습니다. MariaDB 의 InnoDB 는 어떤가요?', NULL, NULL, '[]', 'choice', '["둘 다 NULL 은 인덱스에 들어가지 않으므로 표 전체를 읽는다", "Oracle 만 NULL 을 인덱스에 넣고, MariaDB 는 NULL 행을 별도 목록으로 관리한다", "MariaDB 는 NULL 도 인덱스에 넣어 찾고, Oracle 은 이 인덱스로 못 찾는다", "둘 다 IS NULL 은 인덱스를 쓰지만 IS NOT NULL 만 표 전체를 읽는다"]', 2, 'InnoDB 는 NULL 도 인덱스 항목으로 저장해 `IS NULL` 을 `ref`(또는 `ref_or_null`)로 찾습니다. Oracle 의 B-트리는 키 열이 전부 NULL 인 행을 인덱스에 넣지 않아, 한 열 인덱스로는 `IS NULL` 을 찾지 못하고 풀 스캔을 합니다. Oracle 에서는 `(coupon_code, 0)` 처럼 NOT NULL 상수·열을 덧붙인 결합 인덱스를 만들어 해결합니다. 옮겨 온 쿼리 튜닝 요령이 DB 마다 반대가 되는 예입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1605 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1605, 4, 'ICP 와 커버링은 무엇이 다른가', '인덱스 `(status, created_at)` 로 `SELECT memo FROM orders WHERE status = ''D'' AND HOUR(created_at) = 3` 을 읽습니다. 계획의 Extra 는 `Using index condition` 입니다. status=''D'' 는 2만 건, 그중 결과는 828 건입니다. 표(클러스터드 인덱스)를 다시 읽는 횟수는?', 'HOUR(created_at) 은 구간을 좁히는 데는 못 쓰지만, created_at 값 자체는 인덱스 항목 안에 있습니다. memo 는 인덱스에 없습니다.', NULL, NULL, '[]', 'choice', '["0번: Using index condition 은 인덱스만 읽고 끝낸다는 뜻이다", "828 번: 인덱스에서 HOUR 조건을 먼저 걸러 맞는 항목만 표를 읽는다", "2만 번: 함수로 감싼 조건은 표를 읽은 뒤에만 검사할 수 있다", "1번: 인덱스로 찾은 항목을 한꺼번에 모아 표를 한 번에 읽는다"]', 1, 'ICP 는 구간(status=''D'')을 읽으며 인덱스 항목에 든 created_at 으로 `HOUR(created_at) = 3` 을 먼저 검사합니다. 2만 항목을 검사(`Handler_icp_attempts` 20000)해 맞는 828 개(`Handler_icp_match`)만 표를 다시 읽습니다. ICP 를 끄면 2만 번 표를 읽은 뒤 거릅니다. 커버링(`Using index`)은 필요한 열이 모두 인덱스에 있어 표를 아예 읽지 않는 것입니다. 여기서는 memo 가 인덱스에 없어 커버링이 아닙니다. 함수로 감싼 열은 구간을 못 잡을 뿐, ICP 검사에는 쓸 수 있습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1605 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1605, 5, '인덱스 전체를 읽는 두 방식', 'Oracle 실행계획에는 인덱스 전체를 읽는 방식이 두 가지 있습니다. 빈칸을 채우세요.', '하나는 리프 블록을 키 순서대로 따라가고, 하나는 순서를 무시하고 여러 블록씩 한꺼번에 읽습니다. MariaDB 의 type=index 는 리프 페이지의 연결 목록을 따라갑니다.', NULL, NULL, '[]', 'fill', '["INDEX FAST FULL SCAN", "INDEX SKIP SCAN", "INDEX RANGE SCAN", "키", "물리 페이지", "삽입"]', NULL, 'Oracle 의 INDEX FAST FULL SCAN 은 인덱스를 작은 표처럼 보고 블록을 물리 순서대로 여러 개씩(multiblock read) 읽어 COUNT(*) 같은 집계에 빠르지만 정렬은 보장하지 않습니다. INDEX FULL SCAN 은 리프를 키 순서로 따라가 ORDER BY 를 대신할 수 있습니다. MariaDB 의 `type=index` 는 InnoDB 리프 페이지의 연결 목록을 따라 키 순서로 읽으므로 INDEX FULL SCAN 쪽에 가깝고, 따로 "빠른 전체 읽기" 방식은 없습니다. 어느 쪽이든 인덱스 항목을 전부 읽는다는 점은 같습니다(단원 1 의 type=index).', '[0, 3]', '-- Oracle {0}: 인덱스 블록을 물리 순서대로 여러 개씩 읽는다. 빠르지만 결과가 키 순서로 정렬되지 않는다
-- Oracle INDEX FULL SCAN: 리프 블록을 키 순서대로 하나씩 읽는다. 정렬이 필요한 쿼리에 쓴다
-- MariaDB type=index: 인덱스 전체를 {1} 순서대로 읽는다', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1605 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1605, 6, '결합 인덱스 열 순서를 정하는 기준', '자주 도는 쿼리 `WHERE cust_id = ? AND status = ? AND created_at BETWEEN ? AND ? ORDER BY created_at` 에 맞는 결합 인덱스 하나를 설계합니다. 열을 앞에서부터 순서대로 놓으세요.', '등치 조건 열들을 먼저 두고, 범위와 정렬에 같이 쓰는 열을 마지막에 둡니다. 등치 열끼리는 다른 쿼리에서도 쓰일 열이 앞입니다.', NULL, NULL, '[]', 'order', '["created_at (범위 조건 + 정렬)", "cust_id (등치, 다른 화면에서도 단독 조건으로 씀)", "status (등치, 이 쿼리에서만 함께 씀)"]', NULL, '`(cust_id, status, created_at)`: 등치 조건 열(cust_id, status)을 앞에 두면 두 값이 정해진 구간 안에서 created_at 이 정렬돼 있어, BETWEEN 으로 구간을 좁히고 ORDER BY 도 정렬 없이 처리합니다. created_at 을 앞에 두면 범위 뒤의 열로 구간을 못 좁힙니다. 등치 열끼리는 "선택도가 좋은 열을 앞에"보다 **다른 쿼리가 단독으로 쓰는 열을 앞에** 두는 것이 인덱스 재사용에 유리합니다(등치끼리는 순서가 읽는 양을 바꾸지 않음).', '[1, 2, 0]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1605 AND order_index = 6);
