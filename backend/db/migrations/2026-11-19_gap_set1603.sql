-- 세트 1603. 여러 번 실행해도 안전하다 (NOT EXISTS 가드). 원본: scripts/content-gen 의 세트 정의(502~504 는 gen_pilot_sets.py, 그 밖은 new_sets/set1603.py). 새 설치는 02_content_snapshot.sql. docs/specs/spec_pilot_gap_sets.md
INSERT INTO quest_set (id, title, description, sandbox_type, category)
SELECT 1603, '통계와 옵티마이저: 선택도, 인덱스 손익분기, 비용 비교, 바인드 값에 따라 바뀌는 계획', '비용 기반 옵티마이저는 통계로 "몇 행이 나올지"를 어림하고, 접근 방법마다 비용을 매겨 가장 싼 계획을 고릅니다. 선택도와 예상 행 수 계산, 인덱스보다 풀 스캔이 싸지는 손익분기, optimizer_trace 에 남는 비용 비교, 바인드 변수 값에 따라 계획이 바뀌는 방식(Oracle 의 바인드 피킹과 MariaDB 의 차이), 그리고 Oracle 통계 용어가 MariaDB 에서 무엇인지 익힙니다.', 'linux-db', 'SQL 튜닝'
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest_set WHERE id = 1603);
UPDATE quest_set SET display_order = 10, unit_id = (SELECT id FROM unit WHERE id = 171), icon = '⚖️' WHERE id = 1603;
ALTER TABLE quest_set ADD COLUMN IF NOT EXISTS use_case VARCHAR(255) NULL;
UPDATE quest_set SET use_case = '인덱스가 있는데 옵티마이저가 풀 스캔을 고른 이유를 설명하거나, 값에 따라 빠르고 느린 같은 쿼리를 분석할 때' WHERE id = 1603;

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1603, 1, '선택도와 예상 행 수', '`orders` 는 50만 행이고 `status` 의 서로 다른 값은 5개입니다. 값이 고르게 퍼져 있다고 가정할 때(히스토그램 없이 통계만 있을 때 옵티마이저가 하는 가정), `WHERE status = ?` 의 선택도와 예상 행 수를 완성하세요.', '선택도는 "조건을 만족하는 비율"이고, 서로 다른 값 수(NDV)만 알 때는 1/NDV 로 어림합니다.', NULL, NULL, '[]', 'fill', '["1/5", "1/50", "1/500000", "10만", "5만", "2.5"]', NULL, '등치 조건의 선택도는 1/NDV = 1/5 = 0.2, 예상 행 수는 50만 × 0.2 = 10만입니다. 실제 분포는 A 60%·B 25%·C 10%·D 4%·E 1% 로 쏠려 있어서, 이 가정이면 `status=''E''`(실제 5천)를 10만으로, `''A''`(실제 30만)를 10만으로 잘못 어림합니다. 이렇게 쏠린 열에서 값마다 다른 비율을 알려 주는 것이 히스토그램입니다(Oracle 의 FREQUENCY 히스토그램, MariaDB 의 mysql.column_stats). 인덱스가 있는 열의 등치·범위 조건은 MariaDB 가 인덱스를 직접 내려가 보며 어림하기도 합니다(다음 문제).', '[0, 3]', '선택도 = 1 / NDV = {0}
예상 행 수(카디널리티) = 전체 행 × 선택도 = {1}', NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1603 AND order_index = 1);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1603, 2, 'EXPLAIN 은 4만, 실제는 2만', '`ix_status (status)` 가 있는 표에서 `WHERE status = ''D''` 의 EXPLAIN 은 `type=ref, rows=41046` 인데, 실제 D 인 행은 2만 건입니다. 통계는 방금 ANALYZE TABLE 로 모았습니다. 차이가 나는 이유로 가장 맞는 것은?', '인덱스가 있는 열의 상수 조건이면 MariaDB 는 NDV 대신 다른 방법으로 행 수를 어림합니다. 그 방법은 행을 하나하나 세지 않습니다.', NULL, NULL, '[]', 'choice', '["ANALYZE TABLE 은 히스토그램을 만들지 않으니 1/NDV 로 어림해 정확히 10만이 나와야 하고, 4만은 버그다", "인덱스 트리를 구간 양 끝까지 내려가 보고 그 사이 페이지 수로 어림해서, 구간이 크면 두 배쯤 틀릴 수 있다", "통계를 모은 뒤 다른 세션이 행을 지워서 실제 수가 줄었고, 다시 ANALYZE TABLE 하면 2만으로 맞는다", "rows 는 표 전체 행 수에 filtered 를 곱하기 전의 값이라 원래 실제의 두 배로 나오도록 되어 있다"]', 1, 'InnoDB 는 인덱스 구간의 행 수를 물으면 B-트리를 구간의 시작과 끝까지 내려가 보고(index dive), 두 경로 사이의 페이지 수와 페이지당 항목 수로 어림합니다. 구간이 작으면 거의 정확하지만 큰 구간에서는 이 예처럼 두 배쯤 틀리기도 합니다. 통계를 다시 모아도 같은 방식이라 그대로입니다. 그래도 어림이 맞는 자릿수라면 계획 선택에는 충분합니다. Oracle 은 이런 경우 통계(NUM_DISTINCT·히스토그램)로 계산하고, 동적 샘플링으로 보정합니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1603 AND order_index = 2);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1603, 3, '같은 인덱스인데 C 는 풀 스캔, E 는 인덱스', '`ix_status` 가 있는데 `status = ''E''`(1%)는 인덱스로, `status = ''C''`(10%)는 표 전체를 읽습니다. 옵티마이저가 C 에서 인덱스를 버린 까닭은?', '인덱스로 찾으면 항목마다 무엇을 한 번 더 해야 하는지 떠올려 보세요. 표 전체 읽기는 순서대로 읽습니다.', NULL, NULL, '[]', 'choice', '["항목마다 기본 키로 표를 다시 찾는 비용이 쌓여, 많이 읽으면 순서대로 다 읽는 게 싸진다", "인덱스로 읽는 행이 일정 비율을 넘으면 MariaDB 는 규칙상 무조건 풀 스캔을 고르도록 정해져 있다", "C 는 값이 흔해서 인덱스에 C 항목이 저장되지 않고, 흔하지 않은 값만 인덱스에 남는다", "풀 스캔은 여러 CPU 로 나눠 읽으니 행이 많을 때는 언제나 인덱스보다 빠르다"]', 0, '보조 인덱스로 한 행을 읽으면 인덱스 항목을 읽고, 그 기본 키로 표(클러스터드 인덱스)를 한 번 더 찾아갑니다(랜덤 액세스). 읽을 행이 많아지면 이 비용이 쌓여 표를 처음부터 순서대로 읽는 비용을 넘습니다. 이 경계를 **손익분기점**이라 하고 보통 전체의 몇 %~20% 사이입니다. 고정 규칙이 아니라 비용 비교의 결과라 표 크기·행 길이·통계에 따라 달라집니다. 커버링 인덱스면 표를 다시 찾지 않으니 손익분기가 훨씬 뒤로 갑니다. MariaDB 10.6 은 쿼리 하나를 여러 CPU 로 나눠 읽지 않습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1603 AND order_index = 3);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1603, 4, 'optimizer_trace 의 비용 비교 읽기', '`status = ''C''` 쿼리의 optimizer_trace 일부입니다.

```
"table_scan": {"rows": 498732, "cost": 101255.4},
"range_scan_alternatives": [{
  "index": "ix_status",
  "ranges": ["(C) <= (status) <= (C)"],
  "index_only": false,
  "rows": 101800,
  "cost": 122235.0858,
  "chosen": false,
  "cause": "cost"
}]
```

바르게 읽은 것은?', 'cost 는 작을수록 쌉니다. chosen 과 cause 가 함께 무엇을 말하는지 보세요.', NULL, NULL, '[]', 'choice', '["ix_status 가 읽을 행(101800)이 표 전체(498732)보다 적으므로 옵티마이저는 결국 인덱스를 고른다", "cause 가 cost 인 것은 비용을 계산하지 못했다는 뜻이라 통계를 다시 모아야 한다", "cost 의 단위는 밀리초라서 이 쿼리는 표 전체를 읽어도 약 101초가 걸린다", "ix_status 범위 읽기 비용이 표 전체 읽기보다 커서 고르지 않았다"]', 3, '옵티마이저는 표 전체 읽기(cost 101255)와 ix_status 범위 읽기(cost 122235)를 비교해 더 싼 표 전체 읽기를 골랐습니다. `"chosen": false, "cause": "cost"` 가 "비용 때문에 안 골랐다"는 뜻입니다. `index_only: false` 라서 인덱스 항목마다 표를 다시 찾는 비용이 더해졌습니다. cost 는 시간 단위가 아니라 옵티마이저 내부의 상대 단위입니다. trace 는 `SET optimizer_trace=''enabled=on''` 뒤 쿼리(또는 EXPLAIN)를 실행하고 `information_schema.OPTIMIZER_TRACE` 에서 읽습니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1603 AND order_index = 4);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1603, 5, '바인드 값이 바뀌면 계획도 바뀌나', '`PREPARE s FROM ''SELECT COUNT(memo) FROM orders WHERE status = ?''` 를 한 번 준비하고, 같은 세션에서 `EXECUTE s USING` 으로 ''C'' 와 ''E'' 를 번갈아 넣었습니다. 세션 Handler_read 합이 ''C'' 는 500001, ''E'' 는 5001 이었습니다. 이 결과와 Oracle 의 차이를 바르게 말한 것은?', 'Handler_read 합 500001 은 표 전체 읽기, 5001 은 인덱스로 5천 건입니다. MariaDB 가 준비된 문장의 계획을 재사용했다면 두 값이 어떻게 나왔을까요?', NULL, NULL, '[]', 'choice', '["MariaDB 는 처음 EXECUTE 한 값으로 만든 계획을 계속 재사용하고, Oracle 은 값마다 새로 만든다", "두 DB 모두 PREPARE 할 때 계획을 정하므로 값과 상관없이 같은 계획을 쓴다", "MariaDB 는 EXECUTE 마다 다시 최적화하고, Oracle 은 첫 값의 계획을 공유한다", "MariaDB 는 바인드 변수가 있으면 인덱스를 쓰지 않으므로 두 값 모두 표 전체를 읽는다"]', 2, '같은 준비된 문장인데 ''C'' 는 풀 스캔, ''E'' 는 인덱스로 읽었습니다. MariaDB 는 준비된 문장의 실행 계획을 공유 캐시에 두지 않고 EXECUTE 때마다 실제 값으로 다시 최적화합니다. Oracle 은 첫 하드 파싱 때 바인드 값을 엿보고(bind peeking) 만든 계획을 커서로 공유해서, 처음 값이 흔하지 않은 값이면 흔한 값에도 인덱스 계획을 쓰는 문제가 생깁니다. 이를 줄이려고 적응형 커서 공유(Adaptive Cursor Sharing)가 값의 범위마다 계획을 따로 둡니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1603 AND order_index = 5);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1603, 6, '옵티마이저가 계획을 고르는 순서', '비용 기반 옵티마이저가 쿼리 하나의 실행계획을 정하는 순서로 놓으세요.', '모양을 먼저 다듬고, 표 하나씩 접근 방법을 따진 다음, 표들을 어떤 순서로 이을지 정합니다.', NULL, NULL, '[]', 'order', '["조인 순서마다 누적 비용을 계산해 가장 싼 순서를 고른다", "쿼리를 같은 뜻의 더 다루기 쉬운 모양으로 바꾼다(서브쿼리 풀기, 뷰 합치기, 조건 밀어 넣기)", "고른 계획대로 실행한다", "표마다 쓸 수 있는 접근 방법(풀 스캔, 인덱스별 범위·ref)의 예상 행 수와 비용을 구한다"]', NULL, '쿼리 변환(서브쿼리 → 세미조인, 파생 테이블 합치기, 조건 밀어 넣기) → 표마다 접근 방법별 행 수·비용 어림(optimizer_trace 의 `rows_estimation`, `range_analysis`) → 조인 순서별 비용 비교(`considered_execution_plans`) → 실행. Oracle 도 Query Transformer → Estimator(선택도·카디널리티·비용) → Plan Generator 의 같은 흐름입니다. 변환 단계는 단원 "서브쿼리와 쿼리 변환"에서 다룹니다.', '[1, 3, 0, 2]', NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1603 AND order_index = 6);

INSERT INTO quest (quest_set_id, order_index, title, description, hint, solution, setup_cmd, grade_cmd, kind, choices, answer_index, explanation, answer_spec, template, checks, docs)
SELECT 1603, 7, 'Oracle 통계 용어의 MariaDB 짝', 'Oracle 의 `DBA_TAB_COL_STATISTICS.NUM_DISTINCT`(열의 서로 다른 값 수)에 해당하는, InnoDB 가 인덱스마다 모아 두는 값은 어디에 있나요?', 'InnoDB 영구 통계는 mysql 데이터베이스의 표 두 개에 들어 있습니다. 하나는 표 단위, 하나는 인덱스 단위입니다.', NULL, NULL, '[]', 'choice', '["mysql.innodb_index_stats 의 n_diff_pfx01", "mysql.innodb_table_stats 의 n_rows", "information_schema.TABLES 의 DATA_LENGTH", "SHOW TABLE STATUS 의 Auto_increment 값"]', 0, '`mysql.innodb_index_stats` 에는 인덱스마다 `n_diff_pfxNN`(앞 NN 개 열 조합의 서로 다른 값 수), `n_leaf_pages`, `size` 가 있습니다. 인덱스 첫 열의 NDV 가 `n_diff_pfx01` 이고, `SHOW INDEX` 의 Cardinality 도 이 통계에서 나옵니다. `innodb_table_stats.n_rows` 는 Oracle 의 NUM_ROWS 에 해당합니다. 인덱스가 없는 열의 NDV·히스토그램은 엔진 독립 통계(`mysql.column_stats`)에 `ANALYZE TABLE ... PERSISTENT FOR` 로 모읍니다. Oracle 의 `DBMS_STATS.GATHER_TABLE_STATS` 가 대략 `ANALYZE TABLE` 입니다.', NULL, NULL, NULL, NULL
FROM DUAL WHERE NOT EXISTS (SELECT 1 FROM quest WHERE quest_set_id = 1603 AND order_index = 7);
