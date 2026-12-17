import sys, os, hashlib; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put, save_ref, same_result, plan_has, reads_below, pages_below, explain_rows, body_of
# 세트 1621: 통계와 옵티마이저 실습 2 (SQL 튜닝 단원 171, 1604 뒤. 실습 비율 보강). docs/specs/spec_sql_tuning_category.md
# 데이터: sqlt_lab.SHOP + ix_cust(cust_id). etude-linux-db(MariaDB 10.6.23)에서 잰 값(2026-12-17):
#  1 낡은 통계: ix_cust 의 n_diff_pfx01 을 2 로 두고(STATS_AUTO_RECALC=0) FLUSH → orders ALL 먼저, customers eq_ref, Handler 합 1000001
#    ANALYZE TABLE orders 뒤 → customers ALL 먼저, orders ref ix_cust, 6만여. 한도 100000
#    (setup 은 "데이터가 거의 없을 때 모은 통계가 갱신되지 않은 상태"를 통계 표에 직접 써서 만든다)
#  2 히스토그램(EITS) 없음: amount < 20 의 선택도를 몰라 customers 먼저 → pages_accessed 533667
#    ANALYZE TABLE orders PERSISTENT FOR COLUMNS (amount) INDEXES () 뒤 orders 먼저(filtered 0.78) → 3502. 한도 20000
#    use_stat_tables=PREFERABLY_FOR_QUERIES(10.6 기본)라 PERSISTENT FOR 없는 ANALYZE 는 열 통계를 모으지 않는다
#  3 운영의 나쁜 계획 재현: 개발 서버 통계 표에 운영 값(n_diff_pfx01=2)을 넣고 FLUSH TABLES → 1 의 나쁜 계획이 그대로 나온다

ONLY_CUST = ("[ \"$(mariadb -N -e \"SELECT GROUP_CONCAT(CONCAT(index_name, ':', column_name) ORDER BY index_name, seq_in_index) "
             "FROM information_schema.statistics WHERE table_schema='shop' AND table_name='orders'\")\" = 'ix_cust:cust_id,PRIMARY:id' ]")
GLOBALS_SAME = ("[ \"$(mariadb -N -e \"SELECT CONCAT(@@GLOBAL.optimizer_use_condition_selectivity, '/', @@GLOBAL.use_stat_tables, '/', "
                "@@GLOBAL.optimizer_switch LIKE '%join_cache_hashed=on%')\")\" = '4/PREFERABLY_FOR_QUERIES/1' ]")
DATA_SAME = ("[ \"$(mariadb -N shop -e \"SELECT CONCAT(COUNT(*), '/', SUM(cust_id), '/', SUM(amount)) FROM orders\")\" = '{v}' ]")


def unchanged(path, query):
    return f"[ \"$(printf '%s' \"{body_of(path)}\" | md5sum | cut -c1-32)\" = {hashlib.md5(query.encode()).hexdigest()} ]"


def first_table(path, table):
    """EXPLAIN 의 첫 줄(조인에서 먼저 읽는 표)이 table 인지."""
    return explain_rows(path) + f" | awk -F'\\t' 'NR==1 {{exit !($3==\"{table}\")}}'"


STALE = ("UPDATE mysql.innodb_index_stats SET stat_value = 2 WHERE database_name = 'shop' AND table_name = 'orders' "
         "AND index_name = 'ix_cust' AND stat_name = 'n_diff_pfx01'; FLUSH TABLES orders; ")
BASE = SHOP + "ALTER TABLE orders STATS_AUTO_RECALC=0; CREATE INDEX ix_cust ON orders (cust_id); " + ANALYZED('orders', 'customers') + " "
Q1 = "SELECT COUNT(*), SUM(o.amount) FROM customers c JOIN orders o ON o.cust_id = c.id WHERE c.region = 'r3' AND c.grade = 'G'"
Q2 = "SELECT COUNT(*), SUM(o.amount) FROM orders o JOIN customers c ON c.id = o.cust_id WHERE o.amount < 20 AND c.grade = 'G'"
PAGES = "grep -o '\"pages_accessed\": [0-9]*'"
HANDLER = "SHOW SESSION STATUS LIKE 'Handler_read%';"
PROD_STATS = ("# 운영 서버에서 뽑은 통계 (mysql.innodb_index_stats, shop.orders)\n"
              "# index_name\tstat_name\tstat_value\n"
              "PRIMARY\tn_diff_pfx01\t500000\n"
              "ix_cust\tn_diff_pfx01\t2\n"
              "ix_cust\tn_diff_pfx02\t500000\n")
PROD_PLAN = ("# 운영 서버의 EXPLAIN (q3.sql)\n"
             "id  select_type  table  type    key      rows    Extra\n"
             "1   SIMPLE       o      ALL     NULL     500000\n"
             "1   SIMPLE       c      eq_ref  PRIMARY  1       Using where\n")

b = SetBuilder(1621, '통계 실습 2: 낡은 통계 다시 모으기, 히스토그램으로 조인 순서 바로잡기, 운영 통계로 나쁜 계획 재현하기',
               '옵티마이저가 보는 숫자는 데이터가 아니라 통계입니다. 갱신되지 않은 인덱스 통계 때문에 조인 순서가 뒤집힌 쿼리를 ANALYZE 로 바로잡고, '
               '인덱스 없는 열의 선택도를 몰라 표를 잘못 고르는 조인을 열 통계(히스토그램)로 고칩니다. 마지막으로 운영 서버의 통계 값을 개발 서버에 넣어 운영에서만 나던 나쁜 계획을 그대로 재현합니다.',
               'linux-db', 'SQL 튜닝', 171, 30, '📊',
               [{"title": "InnoDB 영구 통계", "url": "https://mariadb.com/kb/en/innodb-persistent-statistics/"},
                {"title": "엔진 독립 통계(EITS)", "url": "https://mariadb.com/kb/en/engine-independent-table-statistics/"},
                {"title": "히스토그램 기반 통계", "url": "https://mariadb.com/kb/en/histogram-based-statistics/"}], 1621)
b.use_case = '대량 적재 뒤 갑자기 느려진 조인이나, 운영에서만 나쁜 계획이 나오는 쿼리를 통계 쪽에서 원인을 찾고 고칠 때'

b.nt('대량 적재 뒤 뒤집힌 조인 순서',
     '`shop.orders` 는 데이터가 거의 없을 때 통계를 모은 뒤 50만 건을 적재했고, 통계 자동 갱신(`STATS_AUTO_RECALC`)은 꺼져 있습니다. 인덱스 `ix_cust (cust_id)` 가 있습니다.\n\n'
     f'`~/tune/q1.sql`:\n\n```sql\n{Q1};\n```\n\n'
     '고객 쪽 조건이 좁은데도 주문 50만 건을 먼저 다 읽습니다. **쿼리와 인덱스는 그대로 두고**, 이 쿼리가 customers 를 먼저 읽고 orders 를 `ix_cust` 로 찾아가게(ref) 하세요. 실제로 읽는 행(Handler_read 합)이 **10만 미만**이어야 합니다.',
     '`SHOW INDEX FROM orders` 의 Cardinality 를 보세요. cust_id 가 몇 가지뿐이라고 믿으면, 고객 한 명마다 주문을 수십만 건씩 찾아야 한다고 어림합니다. 통계는 `mysql.innodb_index_stats` 에 있고, 다시 모으는 명령이 있습니다.',
     "cd ~/tune\nmariadb shop -e \"SHOW INDEX FROM orders\" | awk '{print $3, $5, $7}'   # ix_cust Cardinality 가 몇 안 된다\n"
     "mariadb -e \"SELECT index_name, stat_name, stat_value, last_update FROM mysql.innodb_index_stats WHERE table_name = 'orders'\"\n"
     f"mariadb shop -e \"EXPLAIN $(cat q1.sql)\"   # o ALL 먼저\n"
     "mariadb shop -e \"ANALYZE TABLE orders\"\n"
     f"mariadb shop -e \"EXPLAIN $(cat q1.sql)\"   # c ALL 먼저, o ref ix_cust rows 10 남짓\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q1.sql) {HANDLER}\"   # 6만여",
     SETUP(BASE + STALE, save_ref('q1', Q1)) + '; ' + put('/root/tune/q1.sql', Q1 + ';\n'),
     [chk('q1.sql 의 쿼리를 바꾸지 않았다', unchanged('/root/tune/q1.sql', Q1)),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q1.sql', 'q1')),
      chk('인덱스는 ix_cust (cust_id) 하나 그대로다', ONLY_CUST),
      chk('서버 전체의 통계·옵티마이저 설정은 그대로다', GLOBALS_SAME),
      chk('customers 를 먼저 읽는다', first_table('/root/tune/q1.sql', 'c')),
      chk('orders 를 ix_cust 로 찾아간다(ref)', plan_has('/root/tune/q1.sql', '$3=="o" && $4=="ref" && $6=="ix_cust"')),
      chk('실제로 읽은 행이 10만 미만이다', reads_below('/root/tune/q1.sql', 100000))])

b.nt('인덱스 없는 열의 선택도: 히스토그램',
     f'`~/tune/q2.sql` 은 금액이 20 미만인 G 등급 고객의 주문을 셉니다.\n\n```sql\n{Q2};\n```\n\n'
     'amount 에는 인덱스가 없고, 0~9972 사이에 고르게 퍼져 있습니다. 옵티마이저는 `amount < 20` 이 얼마나 좁은지 몰라 고객 5만 명을 먼저 읽고 고객마다 주문을 찾아갑니다.\n\n'
     '**쿼리와 인덱스, 서버 전체 설정은 그대로 두고**, 이 쿼리가 orders 를 먼저 읽게 하세요. InnoDB 가 읽은 페이지 합(`ANALYZE FORMAT=JSON` 의 pages_accessed)이 **2만 미만**이어야 합니다.',
     '`EXPLAIN EXTENDED` 의 filtered 가 100 이면 조건의 선택도를 모른다는 뜻입니다. MariaDB 는 인덱스가 없는 열의 값 분포(최솟값·최댓값·히스토그램)를 `mysql.column_stats` 에 따로 둡니다. 10.6 기본 설정에서는 평범한 `ANALYZE TABLE` 이 이 표를 채우지 않습니다.',
     f"cd ~/tune\nmariadb shop -e \"EXPLAIN EXTENDED $(cat q2.sql)\"   # c 먼저, o 의 filtered 100\n"
     f"mariadb shop -e \"ANALYZE FORMAT=JSON $(cat q2.sql)\" | {PAGES}   # 50만 페이지 넘게\n"
     "mariadb shop -e \"ANALYZE TABLE orders PERSISTENT FOR COLUMNS (amount) INDEXES ()\"\n"
     "mariadb -e \"SELECT column_name, min_value, max_value, hist_size FROM mysql.column_stats\"\n"
     f"mariadb shop -e \"EXPLAIN EXTENDED $(cat q2.sql)\"   # o 먼저, filtered 1 미만\n"
     f"mariadb shop -e \"ANALYZE FORMAT=JSON $(cat q2.sql)\" | {PAGES}   # 수천",
     SETUP(BASE, save_ref('q2', Q2)) + '; ' + put('/root/tune/q2.sql', Q2 + ';\n'),
     [chk('q2.sql 의 쿼리를 바꾸지 않았다', unchanged('/root/tune/q2.sql', Q2)),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q2.sql', 'q2')),
      chk('인덱스는 ix_cust (cust_id) 하나 그대로다', ONLY_CUST),
      chk('서버 전체의 통계·옵티마이저 설정은 그대로다', GLOBALS_SAME),
      chk('orders 를 먼저 읽는다', first_table('/root/tune/q2.sql', 'o')),
      chk('읽은 페이지 합이 2만 미만이다', pages_below('/root/tune/q2.sql', 20000))])

b.nt('운영에서만 나는 나쁜 계획 재현하기',
     '운영 서버에서 `~/tune/q3.sql` 이 느리다는 보고가 왔습니다. 개발 서버(지금 이 서버)는 데이터가 같은데도 좋은 계획이 나옵니다. 운영 DBA 가 운영의 실행계획과 통계를 보내 왔습니다.\n\n'
     '- `~/tune/prod_plan.txt`: 운영의 EXPLAIN\n- `~/tune/prod_index_stats.tsv`: 운영의 `mysql.innodb_index_stats` 중 orders 부분\n\n'
     '**데이터와 인덱스, 쿼리는 건드리지 말고**, 개발 서버의 통계를 운영 값으로 맞춰서 `q3.sql` 의 EXPLAIN 이 운영과 같은 계획(orders 를 ALL 로 먼저, customers 를 eq_ref)이 되게 하세요. 원인을 확인하는 실습이라, 이번에는 통계를 다시 모으지 않습니다.',
     'InnoDB 영구 통계는 평범한 표 `mysql.innodb_index_stats` 에 있어서 UPDATE 로 바꿀 수 있습니다. 바꾼 값은 표 정의를 다시 읽어야 옵티마이저에 반영됩니다. 자동 갱신이 켜져 있으면 나중에 덮어써질 수 있습니다.',
     "cd ~/tune\ncat prod_plan.txt prod_index_stats.tsv\n"
     "mariadb -e \"SELECT index_name, stat_name, stat_value FROM mysql.innodb_index_stats WHERE table_name = 'orders'\"   # 개발: ix_cust n_diff_pfx01 5만 가까이\n"
     "mariadb -e \"UPDATE mysql.innodb_index_stats SET stat_value = 2 WHERE database_name = 'shop' AND table_name = 'orders' AND index_name = 'ix_cust' AND stat_name = 'n_diff_pfx01'\"\n"
     "mariadb shop -e \"FLUSH TABLES orders\"\n"
     f"mariadb shop -e \"EXPLAIN $(cat q3.sql)\"   # o ALL 먼저, c eq_ref: 운영과 같다\n"
     "# 원인은 운영의 낡은 통계. 운영에서는 ANALYZE TABLE orders 로 고치고, 자동 갱신을 켤지 정한다",
     SETUP(BASE) + '; ' + put('/root/tune/q3.sql', Q1 + ';\n') + '; '
     + put('/root/tune/prod_plan.txt', PROD_PLAN) + '; ' + put('/root/tune/prod_index_stats.tsv', PROD_STATS),
     [chk('q3.sql 의 쿼리를 바꾸지 않았다', unchanged('/root/tune/q3.sql', Q1)),
      chk('인덱스는 ix_cust (cust_id) 하나 그대로다', ONLY_CUST),
      chk('서버 전체의 통계·옵티마이저 설정은 그대로다', GLOBALS_SAME),
      chk('주문 데이터는 그대로다', DATA_SAME.format(v='500000/12499750000/2492309666')),
      chk('orders 를 ALL 로 먼저 읽는다', first_table('/root/tune/q3.sql', 'o') + ' && ' + plan_has('/root/tune/q3.sql', '$3=="o" && $4=="ALL"')),
      chk('customers 를 eq_ref 로 찾아간다', plan_has('/root/tune/q3.sql', '$3=="c" && $4=="eq_ref"'))])

b.choice('cust_id 가 두 가지뿐이라고 믿으면',
         '문제 1 에서 통계가 `ix_cust` 의 서로 다른 값을 2개로 알고 있을 때, 옵티마이저가 customers 를 먼저 읽지 않은 까닭은?',
         'ref 로 찾아갈 때 한 번에 몇 행이 나올지는 "전체 행 수 ÷ 서로 다른 값의 수" 로 어림합니다.',
         ['고객마다 주문을 25만 건씩 찾는다고 어림해 주문 전체 읽기가 싸 보였다',
          '통계가 낡으면 옵티마이저는 보조 인덱스를 아예 쓰지 않도록 규칙이 정해져 있다',
          'customers 의 통계도 같이 낡아서 고객 수를 5만 명보다 훨씬 많게 어림했다',
          'Cardinality 가 작은 인덱스는 해시 조인으로만 쓸 수 있어 조인 버퍼가 모자랐다'],
         0,
         '50만 ÷ 2 = 25만이라, customers 를 먼저 읽으면 조건에 맞는 고객마다 주문 25만 건을 ref 로 찾아간다고 어림합니다. 그보다 orders 를 한 번 다 읽고 고객을 PK(eq_ref)로 찾는 편이 싸 보입니다. '
         '실제로는 고객마다 주문이 10건이라, 통계를 다시 모으면 계획이 뒤집힙니다. 낡은 통계라고 인덱스를 금지하는 규칙은 없고, customers 의 통계는 정상이었습니다. '
         'Oracle 에서도 대량 적재 뒤 DBMS_STATS 로 통계를 모으지 않으면(또는 통계를 LOCK 해 두면) 같은 일이 생깁니다.')

b.fill('운영 통계를 넣고 반영하기',
       '개발 서버에서 ix_cust 의 서로 다른 값 수를 운영 값으로 바꾸고, 옵티마이저가 바뀐 값을 읽게 합니다. 빈칸을 채우세요.',
       '인덱스 통계가 있는 표와, 표 정의를 캐시에서 내려 다시 읽게 하는 명령입니다.',
       "UPDATE mysql.{0} SET stat_value = 2\n WHERE database_name = 'shop' AND table_name = 'orders'\n   AND index_name = 'ix_cust' AND stat_name = 'n_diff_pfx01';\n{1} TABLES orders;",
       ['innodb_index_stats', 'innodb_table_stats', 'column_stats', 'FLUSH', 'ANALYZE', 'OPTIMIZE'], [0, 3],
       '인덱스별 서로 다른 값 수(n_diff_pfxNN)는 `mysql.innodb_index_stats`, 표의 행 수는 `mysql.innodb_table_stats`, 인덱스 없는 열의 분포(EITS)는 `mysql.column_stats` 에 있습니다. '
       '통계 표를 고친 뒤 `FLUSH TABLES 표` 로 표 정의를 다시 읽게 해야 반영됩니다. `ANALYZE` 를 하면 고친 값이 실제 데이터로 다시 덮어써집니다. '
       'Oracle 의 DBMS_STATS.EXPORT_TABLE_STATS / IMPORT_TABLE_STATS(또는 SET_INDEX_STATS)가 운영 통계를 옮겨 계획을 재현하는 같은 목적의 도구입니다.')

if __name__ == '__main__':
    preview(b)
