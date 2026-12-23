import sys, os, hashlib; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put, save_ref, same_result, reads_below, pages_below, body_of
# 세트 1642: 옵티마이저와 통계 실습 3 (SQL 튜닝 단원 171, 1621 뒤. 실습 비율 보강 두 번째 바퀴). docs/specs/spec_sql_tuning_category.md
# 1621 은 InnoDB 통계 자체(낡은 n_diff·히스토그램 없음·운영 통계 주입)를 고쳤다. 여기서는 통계는 있는데 옵티마이저가 잘못 어림하는 세 경우다.
# 겹침 확인: 802(eq_range_index_dive_limit), 773:3(optimizer_switch index_merge=off), 815:2(optimizer_use_condition_selectivity) 은 서버 설정이 원인이라
# 이 세트는 서버 설정을 건드리지 않는다. 1629 는 복합 인덱스의 열 순서이고 index_merge intersect 의 오판은 다루지 않는다. 1628 은 인덱스를 쓰게 하는 sargable 이고,
# 3 은 인덱스가 없는 열에서 식이 히스토그램(선택도)을 가리는 경우다.
# etude-linux-db(MariaDB 10.6.23)에서 잰 값(2026-12-18):
#  1 events 60만, tenant_id 0 이 90%, kind 'e'(오류) 3000건은 모두 tenant 0. tenant_id = 0 AND kind = 'e'
#    → index_merge Using intersect(ix_kind,ix_tenant), rows 1500 으로 어림, Handler 합 542828
#    / (tenant_id, kind) 또는 (kind, tenant_id) 복합 인덱스, IGNORE INDEX (ix_tenant) → 3001. 한도 10000
#  2 orders 가 200건일 때 모은 엔진 독립 통계(mysql.table_stats cardinality 200, index_stats avg_frequency 1)가 남아 있고 InnoDB 통계는 새것
#    → orders ALL 먼저, Handler 합 1000001. 그냥 ANALYZE TABLE 로는 그대로(PREFERABLY_FOR_QUERIES 는 PERSISTENT FOR 없으면 EITS 를 다시 모으지 않는다)
#    / ANALYZE TABLE orders PERSISTENT FOR ALL → customers 먼저, 82352. 한도 150000
#  3 히스토그램이 있는 amount 를 식으로 감싼 o.amount * 1.1 < 22 → filtered 100 으로 어림해 customers 먼저, pages_accessed 533711
#    / o.amount < 20 (정수라 같은 조건) → filtered 0.78, orders 먼저, 3502. 한도 20000

COLS = ("mariadb -N -e \"SELECT GROUP_CONCAT(CONCAT(index_name, ':', column_name) ORDER BY index_name, seq_in_index) "
        "FROM information_schema.statistics WHERE table_schema='shop' AND table_name='orders'\"")
GLOBALS = ("[ \"$(mariadb -N -e \"SELECT CONCAT(@@GLOBAL.use_stat_tables, '/', @@GLOBAL.optimizer_use_condition_selectivity)\")\" "
           "= 'PREFERABLY_FOR_QUERIES/4' ]")

MERGE_ON = ("[ \"$(mariadb -N -e \"SELECT @@GLOBAL.optimizer_switch LIKE '%index_merge=on,index_merge_union=on,index_merge_sort_union=on,index_merge_intersection=on%'\")\" = 1 ]")
CUST_COLS = ("mariadb -N -e \"SELECT GROUP_CONCAT(CONCAT(index_name, ':', column_name) ORDER BY index_name, seq_in_index) "
             "FROM information_schema.statistics WHERE table_schema='shop' AND table_name='customers'\"")


def unchanged(path, query):
    return f"[ \"$(printf '%s' \"{body_of(path)}\" | md5sum | cut -c1-32)\" = {hashlib.md5(query.encode()).hexdigest()} ]"


Q1 = "SELECT COUNT(*) FROM events WHERE tenant_id = 0 AND kind = 'e'"
BASE1 = (SHOP + "CREATE TABLE events (id INT PRIMARY KEY, tenant_id INT NOT NULL, kind CHAR(1) NOT NULL, msg CHAR(50) NOT NULL DEFAULT '', "
         "KEY ix_tenant (tenant_id), KEY ix_kind (kind)) ENGINE=InnoDB STATS_SAMPLE_PAGES=200; "
         "INSERT INTO events SELECT seq, IF(seq % 10 < 9, 0, 1 + (seq DIV 10) % 999), IF(seq % 200 = 7, 'e', ELT(1 + seq % 2, 'i', 'w')), '' FROM seq_1_to_600000; "
         + ANALYZED('events'))
Q2 = "SELECT COUNT(*), SUM(o.amount) FROM orders o JOIN customers c ON c.id = o.cust_id WHERE c.region = 'r3'"
STALE_EITS = ("DELETE FROM mysql.table_stats WHERE db_name = 'shop' AND table_name = 'orders'; "
              "DELETE FROM mysql.index_stats WHERE db_name = 'shop' AND table_name = 'orders'; "
              "INSERT INTO mysql.table_stats VALUES ('shop', 'orders', 200); "
              "INSERT INTO mysql.index_stats VALUES ('shop', 'orders', 'PRIMARY', 1, 1), ('shop', 'orders', 'ix_cust', 1, 1), ('shop', 'orders', 'ix_cust', 2, 1); "
              "FLUSH TABLES;")
BASE2 = SHOP + "CREATE INDEX ix_cust ON orders (cust_id); " + ANALYZED('orders', 'customers') + " " + STALE_EITS
Q3 = "SELECT COUNT(*), SUM(o.amount) FROM orders o JOIN customers c ON c.id = o.cust_id WHERE o.amount * 1.1 < 22 AND c.grade = 'G'"
BASE3 = (SHOP + "CREATE INDEX ix_cust ON orders (cust_id); " + ANALYZED('orders', 'customers')
         + " ANALYZE TABLE orders PERSISTENT FOR COLUMNS (amount) INDEXES ();")
HANDLER = "SHOW SESSION STATUS LIKE 'Handler_read%';"
PAGES = "grep -o '\"pages_accessed\": [0-9]*'"

b = SetBuilder(1642, '통계 실습 3: 겹쳐 읽는 두 인덱스, 지난해의 엔진 독립 통계, 식에 가려진 히스토그램',
               '통계가 있는데도 옵티마이저가 행 수를 잘못 어림하는 경우 셋을 고칩니다. 두 인덱스를 겹쳐 읽는 계획(intersect)이 치우친 값에서 얼마나 읽는지 재고, '
               'ANALYZE TABLE 로도 바뀌지 않는 엔진 독립 통계를 새로 모으고, 히스토그램을 가리는 식을 풀어 씁니다.',
               'linux-db', 'SQL 튜닝', 171, 40, '🧭',
               [{"title": "Index Merge (intersect)", "url": "https://mariadb.com/kb/en/index_merge-sort_intersection/"},
                {"title": "Engine-Independent Table Statistics", "url": "https://mariadb.com/kb/en/engine-independent-table-statistics/"},
                {"title": "Histogram-Based Statistics", "url": "https://mariadb.com/kb/en/histogram-based-statistics/"}], 1642)
b.use_case = 'ANALYZE TABLE 을 했는데도 계획이 그대로이거나, EXPLAIN 의 예상 행 수와 실제가 크게 다를 때'

b.nt('두 인덱스를 겹쳐 읽는 계획',
     '`shop.events` (60만 건)에서 내부 테넌트(tenant_id 0)의 오류 이벤트(kind \'e\')를 세는 `~/tune/q1.sql` 이 결과는 3000건인데 50만 행 넘게 읽습니다. '
     'tenant_id 0 이 전체의 90%를 차지하고, 두 열에는 각각 인덱스(`ix_tenant`, `ix_kind`)가 있습니다.\n\n'
     '`EXPLAIN` 의 type·Extra·rows 를 보고 실제로 읽은 행(`FLUSH STATUS` 뒤 `Handler_read%` 합)과 비교하세요.\n\n'
     '**서버 설정은 그대로 두고**, 같은 결과를 내는 SELECT 한 문장으로 고치거나 인덱스를 손봐서, 이 쿼리가 실제로 읽은 행이 **10000 미만**이 되게 하세요.',
     '`Using intersect(ix_kind,ix_tenant)` 는 두 인덱스에서 조건에 맞는 항목을 각각 모두 읽은 뒤 겹치는 행만 고르는 계획입니다. '
     'tenant_id 0 쪽 인덱스에서만 54만 항목을 읽어야 합니다. 두 조건을 한 번에 찾을 수 있는 인덱스가 있거나, 좁은 쪽 인덱스 하나만 쓰면 어떨까요?',
     "cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q1.sql)\"   # index_merge, Using intersect(ix_kind,ix_tenant), rows 1500\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q1.sql) {HANDLER}\" | tail -7   # Handler_read_next 54만여\n"
     "# 방법 1: 두 조건을 담는 복합 인덱스\nmariadb shop -e \"CREATE INDEX ix_tenant_kind ON events (tenant_id, kind)\"\n"
     "# 방법 2: 쿼리에서 넓은 쪽 인덱스를 빼기 (FROM events IGNORE INDEX (ix_tenant) WHERE ...)\n"
     f"mariadb shop -e \"EXPLAIN $(cat q1.sql)\"   # ref ix_tenant_kind, rows 3000 가량\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q1.sql) {HANDLER}\" | tail -7   # 3001\n\n"
     "# intersect 는 두 인덱스의 행 위치(PK) 목록을 겹쳐 맞는 것만 남긴다. 두 조건이 따로따로는 넓고 겹친 부분만 좁을 때 쓸모 있는데,\n"
     "# 한쪽이 표의 90%이면 그 인덱스를 거의 다 훑는다. rows 1500 은 겹친 결과에 대한 어림일 뿐(실제 3000) 두 인덱스에서 읽을 양은 보여 주지 않는다.",
     SETUP(BASE1, save_ref('q1', Q1)) + '; ' + put('/root/tune/q1.sql', Q1 + ';\n'),
     [chk('서버 설정이 기본값 그대로다', MERGE_ON + " && " + GLOBALS),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q1.sql', 'q1')),
      chk('실제로 읽은 행이 10000 미만이다', reads_below('/root/tune/q1.sql', 10000))])

b.nt('ANALYZE TABLE 을 했는데도 그대로인 계획',
     f'지역별 매출 쿼리 `~/tune/q2.sql` 이 주문 50만 건을 모두 읽고 고객마다 다시 찾아갑니다. DBA 가 `ANALYZE TABLE orders` 를 돌렸지만 계획이 바뀌지 않았습니다.\n\n```sql\n{Q2};\n```\n\n'
     '`SHOW INDEX FROM orders` 의 Cardinality 와 `mysql.innodb_table_stats` 의 n_rows 를 비교하고, MariaDB 가 엔진과 따로 모아 두는 통계 표(`mysql.table_stats`, `mysql.index_stats`)도 보세요. '
     '이 표들은 지난해 주문이 200건뿐이던 이관 첫날에 모은 것입니다.\n\n'
     '**q2.sql 과 서버 설정은 그대로 두고** 통계를 바로잡아, 새 세션에서 이 쿼리가 실제로 읽은 행이 **150000 미만**이 되게 하세요. 엔진 독립 통계는 지우지 말고 지금 데이터로 다시 모읍니다.',
     'use_stat_tables 가 기본값(PREFERABLY_FOR_QUERIES)이면 옵티마이저는 엔진 독립 통계가 있을 때 그것을 먼저 씁니다. '
     '그런데 PERSISTENT FOR 를 붙이지 않은 ANALYZE TABLE 은 InnoDB 통계만 새로 모으고 엔진 독립 통계는 다시 모으지 않습니다.',
     "cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q2.sql)\"   # o ALL rows 200 먼저\n"
     "mariadb -e \"SELECT * FROM mysql.table_stats WHERE table_name = 'orders'; SELECT n_rows FROM mysql.innodb_table_stats WHERE table_name = 'orders'\"   # 200 / 50만\n"
     "mariadb shop -e \"ANALYZE TABLE orders PERSISTENT FOR ALL\"   # Engine-independent statistics collected\n"
     f"mariadb shop -e \"EXPLAIN $(cat q2.sql)\"   # c ALL 먼저, o ref ix_cust\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q2.sql) {HANDLER}\" | tail -7   # 8만여\n\n"
     "# 열·인덱스만 골라 모아도 된다: ANALYZE TABLE orders PERSISTENT FOR COLUMNS () INDEXES (ix_cust)",
     SETUP(BASE2, save_ref('q2', Q2)) + '; ' + put('/root/tune/q2.sql', Q2 + ';\n'),
     [chk('q2.sql 의 쿼리를 바꾸지 않았다', unchanged('/root/tune/q2.sql', Q2)),
      chk('서버 설정이 기본값 그대로다', GLOBALS),
      chk('엔진 독립 통계의 orders 행 수가 지금 데이터와 같다',
          "[ \"$(mariadb -N -e \"SELECT cardinality FROM mysql.table_stats WHERE db_name = 'shop' AND table_name = 'orders'\")\" = 500000 ]"),
      chk('새 세션에서 실제로 읽은 행이 150000 미만이다', reads_below('/root/tune/q2.sql', 150000))])

b.nt('식에 가려진 히스토그램',
     f'부가세를 붙인 금액이 22원 미만인 G 등급 주문을 세는 `~/tune/q3.sql` 이 고객 표부터 읽어 페이지를 50만 넘게 읽습니다. '
     f'`amount` 에는 인덱스가 없지만 히스토그램은 모아 두었습니다(`mysql.column_stats`).\n\n```sql\n{Q3};\n```\n\n'
     '`EXPLAIN FORMAT=JSON` 에서 orders 의 `filtered` 를 보세요. **인덱스와 통계, 서버 설정은 그대로 두고** q3.sql 을 같은 결과를 내는 SELECT 한 문장으로 고쳐, '
     '읽은 페이지 합(`ANALYZE FORMAT=JSON` 의 `pages_accessed`)이 **20000 미만**이 되게 하세요.',
     '히스토그램은 "열 값이 얼마 미만인 비율" 을 알려 줍니다. 조건이 열에 식을 씌운 꼴이면 옵티마이저는 그 비율을 구하지 못하고 거의 다 맞는다고 봅니다. '
     'amount 는 정수입니다. 같은 조건을 열 그대로 쓰면 어떻게 될까요?',
     f"cd ~/tune\nmariadb shop -e \"EXPLAIN FORMAT=JSON $(cat q3.sql)\" | grep -E '\"table_name\"|\"filtered\"'   # orders filtered 100\n"
     "# amount 는 정수: 19 * 1.1 = 20.9 < 22, 20 * 1.1 = 22 (아님) → amount < 20 과 같다\n"
     "sed -i 's/o.amount \\* 1.1 < 22/o.amount < 20/' q3.sql\n"
     f"mariadb shop -e \"EXPLAIN FORMAT=JSON $(cat q3.sql)\" | grep -E '\"table_name\"|\"filtered\"'   # orders 먼저, filtered 0.78\n"
     f"mariadb shop -e \"ANALYZE FORMAT=JSON $(cat q3.sql)\" | {PAGES}   # 3천여",
     SETUP(BASE3, save_ref('q3', Q3)) + '; ' + put('/root/tune/q3.sql', Q3 + ';\n'),
     [chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q3.sql', 'q3')),
      chk('두 표의 인덱스와 서버 설정이 그대로다', f"[ \"$({COLS})\" = 'ix_cust:cust_id,PRIMARY:id' ] && [ \"$({CUST_COLS})\" = 'PRIMARY:id' ] && " + GLOBALS),
      chk('amount 의 히스토그램이 그대로 있다',
          "[ \"$(mariadb -N -e \"SELECT COUNT(*) FROM mysql.column_stats WHERE db_name='shop' AND table_name='orders' AND column_name='amount' AND histogram IS NOT NULL\")\" = 1 ]"),
      chk('읽은 페이지 합이 20000 미만이다', pages_below('/root/tune/q3.sql', 20000))])

b.choice('rows 1500, 실제 54만',
         '문제 1 의 EXPLAIN 은 `index_merge ... Using intersect(ix_kind,ix_tenant)`, rows 1500 이었는데 실제로는 인덱스 항목을 54만 개 넘게 읽었습니다. 이 차이를 가장 잘 설명하는 것은?',
         'rows 는 계획이 내놓을 행의 어림이고, intersect 가 무엇을 읽어야 그 행을 내놓을 수 있는지 떠올려 보세요.',
         ['rows 는 겹친 결과 어림이고 넓은 쪽 범위는 다 읽는다',
          'ix_tenant 의 통계가 낡아 tenant 0 이 1500건뿐이라고 믿었다',
          'intersect 는 좁은 인덱스만 읽고 넓은 쪽은 표에서 확인한다',
          'Using index 가 붙어서 표 대신 인덱스 전체를 처음부터 읽었다'],
         0,
         'intersect 계획의 rows 는 두 조건을 모두 만족할 행 수의 어림입니다(실제 3000). '
         '그 결과를 얻으려면 두 인덱스에서 각자의 조건에 맞는 항목을 모두 읽어 행 위치를 겹쳐 봐야 하므로, tenant 0 의 54만 항목을 다 읽습니다. '
         'tenant 0 의 행 수 자체는 index dive 로 정확히 알았습니다(통계 문제가 아님). 좁은 쪽(ix_kind)만 읽고 표에서 확인하는 것은 ref 계획이며, '
         'Using index 는 표를 찾아가지 않는다는 뜻이지 인덱스 전체를 읽는다는 뜻이 아닙니다.')

b.fill('엔진 독립 통계 다시 모으기',
       'InnoDB 통계와 따로 저장되는 엔진 독립 통계를 지금 데이터로 다시 모으고, 표 행 수가 맞는지 확인하는 명령을 완성하세요.',
       'ANALYZE TABLE 뒤에 붙이는 말과, 엔진 독립 통계 가운데 표 단위 행 수가 들어 있는 표 이름입니다.',
       "ANALYZE TABLE orders {0} FOR ALL;\nSELECT cardinality FROM mysql.{1}\n WHERE db_name = 'shop' AND table_name = 'orders';",
       ['PERSISTENT', 'table_stats', 'ESTIMATE', 'innodb_table_stats'], [0, 1],
       '`PERSISTENT FOR ALL` 은 모든 열의 통계(히스토그램 포함)와 인덱스 통계를 엔진 독립 통계 표(`mysql.table_stats`, `mysql.column_stats`, `mysql.index_stats`)에 다시 씁니다. '
       '표를 끝까지 읽으므로 큰 표에서는 `PERSISTENT FOR COLUMNS (...) INDEXES (...)` 로 필요한 것만 고릅니다. '
       '`mysql.innodb_table_stats` 의 n_rows 는 InnoDB 통계로, PERSISTENT FOR 없는 ANALYZE TABLE 이 고치는 쪽입니다. ESTIMATE 는 Oracle 옛 ANALYZE 문법입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    3: '''mariadb shop -e "EXPLAIN FORMAT=JSON $(cat ~/tune/q3.sql)" | grep -E '"table_name"|"filtered"'   # orders filtered 100
# 열에 걸린 곱셈을 없앤다. amount 는 정수이고 19 × 1.1 = 20.9, 20 × 1.1 = 22 이니 amount < 20 과 같다
```edit /root/tune/q3.sql
-SELECT COUNT(*), SUM(o.amount) FROM orders o JOIN customers c ON c.id = o.cust_id WHERE o.amount * 1.1 < 22 AND c.grade = 'G';
+SELECT COUNT(*), SUM(o.amount) FROM orders o JOIN customers c ON c.id = o.cust_id WHERE o.amount < 20 AND c.grade = 'G';
```

mariadb shop -e "EXPLAIN FORMAT=JSON $(cat ~/tune/q3.sql)" | grep -E '"table_name"|"filtered"'   # orders 먼저, filtered 0.78
mariadb shop -e "ANALYZE FORMAT=JSON $(cat ~/tune/q3.sql)" | grep -o '"pages_accessed": [0-9]*'   # 3천여''',
})

if __name__ == '__main__':
    preview(b)
