import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put, save_ref, same_result, reads_below, pages_below, one_select, body_of, data_same, handler_reads
# 세트 1646: 튜닝 종합 사례 8 (SQL 튜닝 단원 178, 1645 뒤. 실습 비율 보강 두 번째 바퀴). docs/specs/spec_sql_tuning_category.md
# 화면 넷: 고객 번호 구간의 주문 내역, 다음 쪽(keyset)을 행 생성자로 비교, 선택 필터를 COALESCE 로 쓴 검색, 관리 화면 머리의 "전체 n 건".
# 겹침 확인: 960 은 PK 종류(UUID·자동 증가)와 삽입 위치이고, 여기서는 읽는 순서에 맞춰 PK 를 다시 정해 흩어진 행을 모은다(클러스터링 팩터). 1620·1635 의 커버링 인덱스와는 고치는 곳이 다르다.
# keyset 페이징(506·657·924·926)은 created_at < ? 꼴이고 행 생성자 비교는 없다. 1628 은 열을 감싼 함수(IFNULL·LOWER·SUBSTRING·곱셈), 여기서는 "값이 없으면 열 자신" 꼴의 선택 필터다.
# 1632 의 SQL_CALC_FOUND_ROWS 는 조건에 맞는 건수, 여기서는 표 전체 건수를 통계로 보여 주는 판단이다.
# etude-linux-db(MariaDB 10.6.23)에서 잰 값(2026-12-18):
#  1 cust_id BETWEEN 1000 AND 1999 의 주문 전부(1만 건) → ix_cust 로 찾고 행마다 PK 를 따라감, pages_accessed 30017
#    / PK (cust_id, id) + UNIQUE (id) 로 다시 만들면 PK 범위, 33. 한도 1000 (ALTER 몇 초)
#  2 (created_at, id) < ('2026-01-29 05:46:40', 40000) ORDER BY created_at DESC, id DESC LIMIT 20 → 10.6 은 행 생성자 비교로 범위를 만들지 않아
#    ix_created 를 끝에서부터 거꾸로 걸으며 46만 건을 지남 / created_at < c OR (created_at = c AND id < 40000) → range, 21. 한도 100
#  3 status = COALESCE('E', status) AND created_at >= COALESCE('2026-12-01', created_at) → index 전체(50만) / 쓰는 필터만 쓰거나 ('E' IS NULL OR status = 'E') 꼴 → range 269. 한도 1000
#  4 SELECT COUNT(*) FROM orders → 500001 / information_schema.TABLES.TABLE_ROWS(또는 mysql.innodb_table_stats.n_rows) → 498792, 읽기 2. 한도 100, 값은 실제의 ±10% 이고 지금 서버의 통계 값(TABLE_ROWS·n_rows·cardinality) 중 하나와 같아야 한다

HANDLER = "SHOW SESSION STATUS LIKE 'Handler_read%';"
PAGES = "grep -o '\"pages_accessed\": [0-9]*'"

Q1 = "SELECT * FROM orders WHERE cust_id BETWEEN 1000 AND 1999 ORDER BY cust_id, id"
BASE1 = SHOP + "CREATE INDEX ix_cust ON orders (cust_id); " + ANALYZED('orders')
# id 하나만으로 된 UNIQUE(또는 PK) 인덱스가 남아 있는지: 주문 번호로 찾는 다른 화면과 AUTO_INCREMENT 를 지킨다
ID_UNIQUE = ("[ \"$(mariadb -N -e \"SELECT COUNT(*) FROM (SELECT index_name FROM information_schema.statistics WHERE table_schema='shop' AND table_name='orders' "
             "AND non_unique = 0 GROUP BY index_name HAVING COUNT(*) = 1 AND MAX(column_name) = 'id') t\")\" -ge 1 ]")

CUR = "'2026-01-29 05:46:40'"
Q2 = f"SELECT id, cust_id, created_at FROM orders WHERE (created_at, id) < ({CUR}, 40000) ORDER BY created_at DESC, id DESC LIMIT 20"
BASE2 = SHOP + "CREATE INDEX ix_created ON orders (created_at); " + ANALYZED('orders')

Q3 = ("SELECT id, cust_id, amount FROM orders WHERE status = COALESCE('E', status) AND cust_id = COALESCE(NULL, cust_id) "
      "AND created_at >= COALESCE('2026-12-01', created_at) ORDER BY id")
BASE3 = SHOP + "CREATE INDEX ix_status_created ON orders (status, created_at); CREATE INDEX ix_cust ON orders (cust_id); " + ANALYZED('orders')

Q4 = "SELECT COUNT(*) FROM orders"
BASE4 = SHOP + ANALYZED('orders')
ABOUT = (one_select('/root/tune/q4.sql') + " && v=\"$(printf 'SET STATEMENT max_statement_time=5 FOR %s;' \"" + body_of('/root/tune/q4.sql')
         + "\" | mariadb -N shop 2>/dev/null)\" && [ \"$(printf '%s\\n' \"$v\" | grep -c .)\" = 1 ] && printf '%s' \"$v\" | grep -qE '^[0-9]+$' "
         "&& [ \"$v\" -ge 450000 ] && [ \"$v\" -le 550000 ]")

# 학습자 결과가 지금 서버의 통계 값 셋 중 하나와 정확히 같은지(숫자를 직접 적거나 별칭·주석으로 꾸미는 우회를 막는다)
STATS_NOW = ("mariadb -N -e \"SELECT TABLE_ROWS FROM information_schema.TABLES WHERE TABLE_SCHEMA='shop' AND TABLE_NAME='orders' "
             "UNION ALL SELECT n_rows FROM mysql.innodb_table_stats WHERE database_name='shop' AND table_name='orders' "
             "UNION ALL SELECT cardinality FROM mysql.table_stats WHERE db_name='shop' AND table_name='orders'\"")
STATS_SAME = (one_select('/root/tune/q4.sql') + " && v=\"$(printf 'SET STATEMENT max_statement_time=5 FOR %s;' \"" + body_of('/root/tune/q4.sql')
              + "\" | mariadb -N shop 2>/dev/null)\" && [ -n \"$v\" ] && " + STATS_NOW + " | grep -qxF \"$v\"")

b = SetBuilder(1646, '튜닝 종합 사례 8: 흩어진 고객 주문, 행 생성자로 이어 읽기, COALESCE 선택 필터, 전체 건수 표시',
               '화면 넷의 쿼리가 결과에 비해 많이 읽는 까닭을 찾습니다. 같은 1만 건인데 페이지를 3만 번 읽는 고객 주문 내역, 다음 쪽을 행 생성자로 비교해 범위를 잃는 keyset, '
               '"값이 없으면 열 자신" 으로 쓴 선택 필터, 머리말의 전체 건수를 위해 표를 다 세는 쿼리입니다.',
               'linux-db', 'SQL 튜닝', 178, 80, '🧮',
               [{"title": "인덱스 기초 (Primary Key 와 클러스터 인덱스)", "url": "https://mariadb.com/kb/en/getting-started-with-indexes/"},
                {"title": "행 비교 (Row Comparisons)", "url": "https://mariadb.com/kb/en/row-comparisons/"},
                {"title": "Information Schema TABLES", "url": "https://mariadb.com/kb/en/information-schema-tables-table/"}], 1646)
b.use_case = '목록·검색 화면이 보여 주는 건수에 비해 페이지나 행을 너무 많이 읽을 때'

b.nt('같은 1만 건인데 페이지는 3만',
     '고객 번호 1000~1999 의 주문을 모두 보여 주는 정산 화면 `~/tune/q1.sql` 입니다. 결과는 1만 건인데 페이지를 3만 번 읽습니다.\n\n'
     f'```sql\n{Q1};\n```\n\n'
     '`ANALYZE FORMAT=JSON` 의 `pages_accessed` 를 보고, 주문이 표(PK 순서 = 주문 번호 순서) 안에서 어떻게 흩어져 있는지 생각해 보세요. '
     '같은 결과를 내도록(표 구조를 바꿔도 됨) 읽은 페이지 합을 **1000 미만**으로 줄이세요. 주문 번호(id)로 찾는 다른 화면이 있으니 **id 로 된 유일 인덱스(또는 PK)는 남겨야** 합니다.',
     'InnoDB 표는 PK 순서로 저장됩니다. 주문 번호 순으로 저장된 표에서 한 고객의 주문 열 건은 서로 멀리 떨어진 페이지에 있어서, ix_cust 로 찾은 1만 건마다 다른 페이지를 읽습니다. '
     '이 화면처럼 고객 단위로 모아 읽는 일이 많다면, 저장 순서 자체를 고객 순서로 바꿀 수 있습니다.',
     f"cd ~/tune\nmariadb shop -e \"ANALYZE FORMAT=JSON $(cat q1.sql)\" | {PAGES}   # 3만\n"
     "mariadb shop -e \"ALTER TABLE orders DROP PRIMARY KEY, ADD PRIMARY KEY (cust_id, id), ADD UNIQUE KEY ux_id (id)\"\n"
     f"mariadb shop -e \"EXPLAIN $(cat q1.sql)\"   # range PRIMARY\n"
     f"mariadb shop -e \"ANALYZE FORMAT=JSON $(cat q1.sql)\" | {PAGES}   # 수십\n\n"
     "# 인덱스 순서와 표의 저장 순서가 얼마나 닮았는지를 Oracle 은 클러스터링 팩터라고 부른다. ix_created 는 주문 번호와 함께 늘어서 낮고, ix_cust 는 높다.\n"
     "# PK 를 바꾸면 다른 보조 인덱스도 모두 (cust_id, id) 를 달고 다녀 커지고, 주문 번호 순으로 늘어나던 삽입이 표 중간에 들어간다. 읽는 쪽 이득이 클 때만 고른다.",
     SETUP(BASE1, save_ref('q1', Q1)) + '; ' + put('/root/tune/q1.sql', Q1 + ';\n'),
     [chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q1.sql', 'q1')),
      chk('id 하나로 된 유일 인덱스가 있다', ID_UNIQUE),
      chk('읽은 페이지 합이 1000 미만이다', pages_below('/root/tune/q1.sql', 1000))])

b.nt('다음 쪽을 행 생성자로 비교했더니',
     '최신순 주문 목록의 "다음 쪽" 은 앞 쪽의 마지막 행(created_at, id)보다 오래된 20 건을 읽습니다(keyset). 같은 시각 주문이 있을 수 있어 id 까지 함께 비교합니다. '
     '그런데 오래된 쪽으로 갈수록 느려집니다.\n\n'
     f'```sql\n{Q2};\n```\n\n'
     '`ix_created (created_at)` 가 있습니다. 같은 결과를 내는 SELECT 한 문장으로 고쳐 실제로 읽은 행(`FLUSH STATUS` 뒤 `Handler_read%` 합)이 **100 미만**이 되게 하세요.',
     'EXPLAIN 의 type 과 key_len 을 보세요. MariaDB 10.6 은 `(a, b) < (x, y)` 같은 행 생성자 비교로 인덱스 범위를 만들지 못하고, 정렬 순서대로 걸으며 조건을 하나씩 확인합니다. '
     '같은 뜻을 열마다 풀어 쓰면 어떨까요? "a 가 x 보다 작거나, a 가 x 와 같고 b 가 y 보다 작다" 입니다.',
     "cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q2.sql)\"   # index ix_created, Using where (범위 없음)\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q2.sql) {HANDLER}\" | tail -7   # 46만\n"
     "cat > q2.sql <<'EOF'\nSELECT id, cust_id, created_at FROM orders\n"
     f"WHERE created_at < {CUR}\n   OR (created_at = {CUR} AND id < 40000)\nORDER BY created_at DESC, id DESC\nLIMIT 20;\nEOF\n"
     f"mariadb shop -e \"EXPLAIN $(cat q2.sql)\"   # range ix_created\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q2.sql) {HANDLER}\" | tail -7   # 21\n\n"
     "# ix_created 끝에는 PK(id)가 붙어 있어 (created_at, id) 순서로 정렬되어 있다. 풀어 쓴 OR 은 range 하나로 합쳐져 그 자리부터 거꾸로 20 건만 읽는다.",
     SETUP(BASE2, save_ref('q2', Q2)) + '; ' + put('/root/tune/q2.sql', Q2 + ';\n'),
     [chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q2.sql', 'q2')),
      chk('실제로 읽은 행이 100 미만이다', reads_below('/root/tune/q2.sql', 100))])

b.nt('값이 없으면 열 자신: COALESCE 선택 필터',
     '주문 검색 화면은 상태·고객·시작일 필터를 고를 수도, 비워 둘 수도 있습니다. 앱은 비운 필터에 NULL 을 넣고 `열 = COALESCE(값, 열)` 꼴로 한 문장을 만듭니다. '
     '지금 화면은 상태 E, 고객 비움, 12월 1일부터를 골랐고 결과는 269 건인데 50만 건을 훑습니다.\n\n'
     f'```sql\n{Q3};\n```\n\n'
     '`ix_status_created (status, created_at)` 와 `ix_cust` 가 있습니다. 같은 결과를 내는 SELECT 한 문장으로 고쳐 실제로 읽은 행이 **1000 미만**이 되게 하세요.',
     '`status = COALESCE(\'E\', status)` 는 오른쪽에 열이 들어 있는 식이라, 옵티마이저는 이것을 "status 가 상수와 같다" 로 보지 못합니다. '
     '비운 필터는 조건에서 빼거나, `(값 IS NULL OR 열 = 값)` 꼴로 쓰면 상수 값이 들어올 때 앞부분이 미리 계산되어 사라집니다.',
     "cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q3.sql)\"   # index (전체), rows 50만\n"
     "cat > q3.sql <<'EOF'\nSELECT id, cust_id, amount FROM orders\n"
     "WHERE ('E' IS NULL OR status = 'E')\n  AND (NULL IS NULL OR cust_id = NULL)\n  AND ('2026-12-01' IS NULL OR created_at >= '2026-12-01')\nORDER BY id;\nEOF\n"
     f"mariadb shop -e \"EXPLAIN $(cat q3.sql)\"   # range ix_status_created, rows 269\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q3.sql) {HANDLER}\" | tail -7   # 270 남짓\n\n"
     "# 앱이 문장을 만들 때 비운 필터를 아예 빼는 것이 가장 낫다. 한 문장을 재사용해야 하면 (? IS NULL OR 열 = ?) 꼴로 쓰고 EXPLAIN 으로 범위가 되는지 확인한다.",
     SETUP(BASE3, save_ref('q3', Q3)) + '; ' + put('/root/tune/q3.sql', Q3 + ';\n'),
     [chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q3.sql', 'q3')),
      chk('실제로 읽은 행이 1000 미만이다', reads_below('/root/tune/q3.sql', 1000))])

b.nt('머리말의 "전체 n 건"',
     '관리 화면 머리말은 "주문 약 50만 건" 처럼 표 전체 건수를 보여 줍니다. 화면을 열 때마다 `~/tune/q4.sql` (`SELECT COUNT(*) FROM orders`)이 50만 건을 셉니다. '
     '기획에서 "대략이면 된다(10% 안쪽)" 고 확인했습니다.\n\n'
     '표를 세지 않고 서버가 이미 가진 값으로 건수를 돌려주는 SELECT 한 문장으로 고치세요. 결과는 **숫자 하나**이고 실제 건수의 **±10% 안**이어야 하며, '
     '실제로 읽은 행이 **100 미만**이어야 합니다.',
     'InnoDB 는 표의 정확한 행 수를 따로 들고 있지 않아 COUNT(*) 는 인덱스 하나를 끝까지 셉니다. 대신 통계를 모을 때 어림한 행 수가 있습니다. '
     '`information_schema.TABLES` 나 `mysql.innodb_table_stats` 에서 찾아보세요.',
     "cd ~/tune\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q4.sql) {HANDLER}\" | tail -7   # 50만\n"
     "cat > q4.sql <<'EOF'\nSELECT TABLE_ROWS FROM information_schema.TABLES\nWHERE TABLE_SCHEMA = 'shop' AND TABLE_NAME = 'orders';\nEOF\n"
     "mariadb -N shop < q4.sql   # 49만 8천여 (통계 값)\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q4.sql) {HANDLER}\" | tail -7   # 한 자리\n\n"
     "# 이 값은 ANALYZE 때(또는 자동 재계산 때) 어림한 것이라 수 % 어긋날 수 있다. 정확한 수가 필요한 곳(정산)에는 쓰지 않는다.\n"
     "# 조건이 있는 건수의 어림은 EXPLAIN 의 rows 를 쓰는 방법도 있지만 더 크게 빗나갈 수 있다.",
     SETUP(BASE4) + '; ' + put('/root/tune/q4.sql', Q4 + ';\n'),
     [chk('돌려준 값이 서버가 가진 통계 값(TABLE_ROWS·n_rows·cardinality) 가운데 하나와 같다', STATS_SAME),
      chk('숫자 하나를 돌려주고 실제 건수의 ±10% 안이다', ABOUT),
      chk('실제로 읽은 행이 100 미만이다', reads_below('/root/tune/q4.sql', 100))])

b.choice('같은 1만 건, 다른 페이지 수',
         '주문 표(PK 는 주문 번호 id, 주문 번호는 시간 순으로 늘어남)에서 `created_at` 구간 1만 건과 `cust_id` 구간 1만 건을 각각 보조 인덱스로 찾아 `SELECT *` 했더니 '
         '읽은 페이지가 몇백과 3만으로 달랐습니다. 까닭으로 맞는 것은?',
         '보조 인덱스로 찾은 뒤 행을 가지러 표(PK 순서)로 갈 때, 이웃한 항목이 같은 페이지에 있을 가능성을 생각해 보세요.',
         ['created_at 은 저장 순서와 함께 늘어 이웃 행이 같은 페이지에 모여 있다',
          'ix_cust 는 통계가 낡아 옵티마이저가 페이지를 더 읽는 계획을 골랐다',
          'cust_id 가 INT 라서 DATETIME 보다 인덱스 페이지가 세 배 크다',
          'created_at 구간은 버퍼 풀에 남아 있어 pages_accessed 에서 빠졌다'],
         0,
         '주문 번호(PK)가 시간 순으로 늘어나니 created_at 이 이웃한 주문은 표에서도 이웃한 페이지에 있습니다. 1만 건을 가지러 가도 같은 페이지를 연달아 읽습니다. '
         'cust_id 이웃은 주문 번호가 멀리 떨어져 있어서 1만 건마다 다른 페이지를 읽습니다. 이 닮음 정도를 클러스터링 팩터라고 합니다. '
         'pages_accessed 는 버퍼 풀에 있어도 페이지에 접근할 때마다 셉니다.')

b.fill('저장 순서를 고객 순서로',
       '고객 단위로 모아 읽는 화면을 위해 주문 표의 저장 순서를 고객 순서로 바꾸고, 주문 번호로 찾는 화면을 위한 인덱스를 남기는 문장을 완성하세요.',
       'InnoDB 는 PK 순서로 저장합니다. 주문 번호는 여전히 겹치면 안 됩니다.',
       "ALTER TABLE orders\n  DROP PRIMARY KEY,\n  ADD PRIMARY KEY ({0}, id),\n  ADD {1} KEY ux_id (id);",
       ['cust_id', 'UNIQUE', 'created_at', 'FULLTEXT'], [0, 1],
       'PK 를 (cust_id, id) 로 바꾸면 한 고객의 주문이 이웃한 페이지에 모입니다. id 를 뒤에 두어 PK 가 유일해지고, `UNIQUE KEY ux_id (id)` 가 주문 번호의 유일성과 '
       'AUTO_INCREMENT(그 열로 시작하는 인덱스가 필요함), 주문 번호 조회를 지킵니다. created_at 으로 두면 날짜 순 저장이라 지금과 같고, FULLTEXT 는 단어 검색용입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    2: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q2.sql)"   # index ix_created, Using where (범위 없음)
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q2.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 46만

# 시각이 더 이르거나, 시각이 같고 id 가 더 작은 것으로 풀어 쓴다. 이렇게 써야 인덱스의 범위로 읽는다
```edit /root/tune/q2.sql
-SELECT id, cust_id, created_at FROM orders WHERE (created_at, id) < ('2026-01-29 05:46:40', 40000) ORDER BY created_at DESC, id DESC LIMIT 20;
+SELECT id, cust_id, created_at FROM orders
+WHERE created_at < '2026-01-29 05:46:40'
+   OR (created_at = '2026-01-29 05:46:40' AND id < 40000)
+ORDER BY created_at DESC, id DESC
+LIMIT 20;
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q2.sql)"   # range ix_created
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q2.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 21

# ix_created 끝에는 PK(id)가 붙어 있어 (created_at, id) 순서로 정렬되어 있다. 풀어 쓴 OR 은 range 하나로 합쳐져 그 자리부터 거꾸로 20 건만 읽는다.''',
    3: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q3.sql)"   # index (전체), rows 50만

# (값 IS NULL OR 열 = 값) 꼴로 바꾼다. 값이 있으면 앞쪽이 거짓이라 열 = 값 만 남는다
```edit /root/tune/q3.sql
-SELECT id, cust_id, amount FROM orders WHERE status = COALESCE('E', status) AND cust_id = COALESCE(NULL, cust_id) AND created_at >= COALESCE('2026-12-01', created_at) ORDER BY id;
+SELECT id, cust_id, amount FROM orders
+WHERE ('E' IS NULL OR status = 'E')
+  AND (NULL IS NULL OR cust_id = NULL)
+  AND ('2026-12-01' IS NULL OR created_at >= '2026-12-01')
+ORDER BY id;
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q3.sql)"   # range ix_status_created, rows 269
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q3.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 270 남짓

# 앱이 문장을 만들 때 비운 필터를 아예 빼는 것이 가장 낫다. 한 문장을 재사용해야 하면 (? IS NULL OR 열 = ?) 꼴로 쓰고 EXPLAIN 으로 범위가 되는지 확인한다.''',
    4: '''mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q4.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 50만

# 세지 않고 서버가 통계로 가진 어림 건수를 읽는다
```edit /root/tune/q4.sql
-SELECT COUNT(*) FROM orders;
+SELECT TABLE_ROWS FROM information_schema.TABLES
+WHERE TABLE_SCHEMA = 'shop' AND TABLE_NAME = 'orders';
```

mariadb -N shop < ~/tune/q4.sql   # 49만 8천여 (통계 값)
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q4.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 한 자리

# 이 값은 ANALYZE 때(또는 자동 재계산 때) 어림한 것이라 수 % 어긋날 수 있다. 정확한 수가 필요한 곳(정산)에는 쓰지 않는다.
# 조건이 있는 건수의 어림은 EXPLAIN 의 rows 를 쓰는 방법도 있지만 더 크게 빗나갈 수 있다.''',
})

if __name__ == '__main__':
    preview(b)
