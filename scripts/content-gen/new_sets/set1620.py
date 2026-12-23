import sys, os, hashlib; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put, save_ref, same_result, plan_has, reads_below, pages_below, one_select, body_of
# 세트 1620: 인덱스 액세스 실습 2 (SQL 튜닝 단원 172, 1607 뒤. 실습 비율 보강). docs/specs/spec_sql_tuning_category.md
# 데이터: sqlt_lab.SHOP. etude-linux-db(MariaDB 10.6.23)에서 잰 값(2026-12-17):
#  1 DATE_FORMAT(created_at,'%Y-%m')='2026-11' AND status='C' → ALL, Handler 합 500001 / 범위로 바꾸면 ix_status_created range, 4261 (결과 4260건). 한도 10000
#  2 FORCE INDEX (ix_status_created) WHERE status='B' → Handler 합 125015, pages_accessed 375132 / 힌트를 빼면 ALL, Handler 500001, pages 1492. 한도 5000 페이지
#  3 SUM(amount) WHERE status='B' AND created_at>='2026-11-01' → ix_status_created, pages 52087 / (status, created_at, amount) 를 더하면 Using index, 24. 한도 1000 페이지
#  4 cust_id=7 OR amount=77, ix_cust 만 → ALL 500001 / ix_amount 를 더하면 index_merge union, 122. 한도 1000

ONLY_SC = ("[ \"$(mariadb -N -e \"SELECT GROUP_CONCAT(CONCAT(index_name, ':', column_name) ORDER BY index_name, seq_in_index) "
           "FROM information_schema.statistics WHERE table_schema='shop' AND table_name='orders'\")\" = 'ix_status_created:status,ix_status_created:created_at,PRIMARY:id' ]")


def unchanged(path, query):
    """파일의 쿼리(주석 줄·끝 세미콜론 제외)가 처음 준 것과 글자까지 같은지."""
    return f"[ \"$(printf '%s' \"{body_of(path)}\" | md5sum | cut -c1-32)\" = {hashlib.md5(query.encode()).hexdigest()} ]"


BASE_SC = SHOP + "CREATE INDEX ix_status_created ON orders (status, created_at); " + ANALYZED('orders', 'customers')
BASE_CU = SHOP + "CREATE INDEX ix_cust ON orders (cust_id); " + ANALYZED('orders', 'customers')
Q1 = "SELECT COUNT(*), SUM(amount) FROM orders WHERE DATE_FORMAT(created_at, '%Y-%m') = '2026-11' AND status = 'C'"
Q2 = "SELECT SUM(amount) FROM orders FORCE INDEX (ix_status_created) WHERE status = 'B'"
Q3 = "SELECT SUM(amount) FROM orders WHERE status = 'B' AND created_at >= '2026-11-01'"
Q4 = "SELECT id, amount FROM orders WHERE cust_id = 7 OR amount = 77 ORDER BY id"
HANDLER = "SHOW SESSION STATUS LIKE 'Handler_read%';"
PAGES = "grep -o '\"pages_accessed\": [0-9]*'"

b = SetBuilder(1620, '인덱스 액세스 실습 2: 가공한 열 풀기, 강제한 인덱스 빼기, 커버링 인덱스, OR 와 인덱스 병합',
               '주문 50만 건 표에서 인덱스를 못 쓰거나 잘못 쓰는 쿼리 네 개를 고칩니다. 인덱스 열을 함수로 감싼 조건을 범위로 풀고, '
               '"인덱스를 써야 빠르다"며 붙인 FORCE INDEX 가 실제로 페이지를 몇 배 더 읽는지 재고, 표를 다시 읽지 않게 커버링 인덱스를 만들고, OR 로 묶인 두 열을 인덱스 병합으로 읽게 합니다.',
               'linux-db', 'SQL 튜닝', 172, 40, '🎯',
               [{"title": "Index Merge 최적화", "url": "https://mariadb.com/kb/en/index_merge-sort_union-algorithm/"},
                {"title": "인덱스 힌트 (FORCE INDEX)", "url": "https://mariadb.com/kb/en/force-index/"},
                {"title": "ANALYZE FORMAT=JSON", "url": "https://mariadb.com/kb/en/analyze-format-json/"}], 1620)
b.use_case = '운영 쿼리가 인덱스를 두고도 표를 다 읽거나, 인덱스를 억지로 타며 더 많이 읽을 때 원인을 재고 고칠 때'

b.nt('날짜 열을 함수로 감싼 조건',
     '`shop.orders` 에는 인덱스 `ix_status_created (status, created_at)` 가 있습니다. `~/tune/q1.sql` 은 11월의 C 상태 주문 수와 금액 합을 구합니다.\n\n'
     f'```sql\n{Q1};\n```\n\n'
     'status 조건이 있는데도 표를 통째로 읽습니다. `~/tune/q1.sql` 을 **같은 결과**를 내면서 `ix_status_created` 를 **range** 로 읽고, 실제로 읽는 행(Handler_read 합)이 **1만 미만**이 되게 고치세요. 인덱스는 바꾸지 않습니다.',
     '인덱스에는 created_at 원래 값이 정렬돼 있습니다. `DATE_FORMAT(...)` 의 결과로는 구간을 잡을 수 없습니다. 함수를 벗기고 created_at 자체에 대한 범위로 같은 뜻을 적어 보세요. 11월의 마지막 날 23시 59분대 주문도 빠지면 안 됩니다.',
     "cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q1.sql)\"   # type=ALL\n"
     "cat > q1.sql <<'EOF'\nSELECT COUNT(*), SUM(amount) FROM orders\nWHERE created_at >= '2026-11-01' AND created_at < '2026-12-01' AND status = 'C';\nEOF\n"
     f"mariadb shop -e \"EXPLAIN $(cat q1.sql)\"   # range, key_len 9: status 와 created_at 둘 다 구간에\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q1.sql) {HANDLER}\"   # 4천여",
     SETUP(BASE_SC, save_ref('q1', Q1)) + '; ' + put('/root/tune/q1.sql', Q1 + ';\n'),
     [chk('q1.sql 이 SELECT 한 문장이다', one_select('/root/tune/q1.sql')),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q1.sql', 'q1')),
      chk('인덱스는 ix_status_created (status, created_at) 하나 그대로다', ONLY_SC),
      chk('ix_status_created 를 range 로 읽는다', plan_has('/root/tune/q1.sql', '$3=="orders" && $4=="range" && $6=="ix_status_created"')),
      chk('실제로 읽은 행이 1만 미만이다', reads_below('/root/tune/q1.sql', 10000))])

b.nt('인덱스를 강제했더니',
     f'누군가 "인덱스를 타야 빠르다"며 `~/tune/q2.sql` 에 힌트를 붙였습니다.\n\n```sql\n{Q2};\n```\n\n'
     'B 상태는 전체 주문의 약 25%입니다. Handler_read 합만 보면 힌트를 붙인 쪽이 풀 스캔보다 적게 읽습니다. 그런데 InnoDB 가 실제로 들여다본 페이지 수(`ANALYZE FORMAT=JSON` 의 `r_engine_stats.pages_accessed`)는 어떨까요?\n\n'
     '`~/tune/q2.sql` 을 **같은 결과**를 내면서 읽은 페이지 합이 **5천 미만**이 되게 고치세요. 인덱스는 바꾸지 않습니다.',
     '힌트를 붙인 채로, 그리고 뺀 채로 `ANALYZE FORMAT=JSON` 을 실행해 pages_accessed 를 비교해 보세요. 보조 인덱스로 찾은 항목마다 표(클러스터드 인덱스)를 루트부터 다시 찾아갑니다.',
     f"cd ~/tune\nmariadb shop -e \"ANALYZE FORMAT=JSON $(cat q2.sql)\" | {PAGES}   # 37만여 페이지\n"
     f"mariadb shop -e \"ANALYZE FORMAT=JSON SELECT SUM(amount) FROM orders WHERE status = 'B'\" | {PAGES}   # 1천여 페이지 (풀 스캔)\n"
     "cat > q2.sql <<'EOF'\nSELECT SUM(amount) FROM orders WHERE status = 'B';\nEOF\n"
     "# 행의 4분의 1을 인덱스로 찾으면 12만 번 표를 찾아간다(번마다 몇 페이지). 풀 스캔은 표의 페이지를 한 번씩만 읽는다",
     SETUP(BASE_SC, save_ref('q2', Q2)) + '; ' + put('/root/tune/q2.sql', Q2 + ';\n'),
     [chk('q2.sql 이 SELECT 한 문장이다', one_select('/root/tune/q2.sql')),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q2.sql', 'q2')),
      chk('인덱스는 ix_status_created (status, created_at) 하나 그대로다', ONLY_SC),
      chk('읽은 페이지 합이 5천 미만이다', pages_below('/root/tune/q2.sql', 5000))])

b.nt('표를 다시 읽지 않게: 커버링 인덱스',
     f'`~/tune/q3.sql` 은 11월 이후 B 상태 주문의 금액 합을 구합니다.\n\n```sql\n{Q3};\n```\n\n'
     '인덱스 `ix_status_created (status, created_at)` 로 범위는 잘 잡지만, amount 가 인덱스에 없어 찾은 항목마다 표를 다시 읽습니다.\n\n'
     '**쿼리는 그대로 두고** 인덱스를 하나 더 만들어, 이 쿼리가 **인덱스만 읽고**(Extra 에 `Using index`) 읽은 페이지 합이 **1천 미만**이 되게 하세요.',
     '쿼리가 쓰는 열이 모두 인덱스에 있으면 표를 찾아가지 않습니다. 열 순서는 등치 조건 열, 범위 조건 열, 그다음 고르기만 하는 열입니다.',
     f"cd ~/tune\nmariadb shop -e \"ANALYZE FORMAT=JSON $(cat q3.sql)\" | {PAGES}   # 5만여\n"
     "mariadb shop -e \"CREATE INDEX ix_status_created_amount ON orders (status, created_at, amount)\"\n"
     f"mariadb shop -e \"EXPLAIN $(cat q3.sql)\"   # Using index\n"
     f"mariadb shop -e \"ANALYZE FORMAT=JSON $(cat q3.sql)\" | {PAGES}   # 수십\n"
     "# 새 인덱스가 ix_status_created 의 앞 열을 모두 품으므로, 다른 쿼리를 확인한 뒤 옛 인덱스를 지워도 된다",
     SETUP(BASE_SC, save_ref('q3', Q3)) + '; ' + put('/root/tune/q3.sql', Q3 + ';\n'),
     [chk('q3.sql 의 쿼리를 바꾸지 않았다', unchanged('/root/tune/q3.sql', Q3)),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q3.sql', 'q3')),
      chk('orders 를 인덱스만으로 읽는다(Using index)',
          plan_has('/root/tune/q3.sql', '$3=="orders" && $10 ~ /Using index/ && $10 !~ /Using index condition/')),
      chk('읽은 페이지 합이 1천 미만이다', pages_below('/root/tune/q3.sql', 1000))])

b.nt('OR 로 묶인 두 열',
     f'`~/tune/q4.sql` 은 고객 7번의 주문이거나 금액이 77인 주문을 찾습니다.\n\n```sql\n{Q4};\n```\n\n'
     '`orders` 에는 `ix_cust (cust_id)` 가 있는데도 표를 통째로 읽습니다.\n\n'
     '**쿼리는 그대로 두고** 인덱스를 더해서, 이 쿼리가 **인덱스 병합**(type=`index_merge`)으로 읽고 실제로 읽는 행이 **1천 미만**이 되게 하세요. `ix_cust` 는 지우지 마세요.',
     'OR 의 한쪽 조건만 인덱스로 찾을 수 있으면, 다른 쪽 조건에 맞는 행은 어디 있는지 몰라 결국 다 읽어야 합니다. 양쪽 모두 인덱스로 찾을 수 있으면 두 결과를 합칠 수 있습니다.',
     f"cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q4.sql)\"   # ALL, possible_keys 에 ix_cust 만\n"
     "mariadb shop -e \"CREATE INDEX ix_amount ON orders (amount)\"\n"
     f"mariadb shop -e \"EXPLAIN $(cat q4.sql)\"   # index_merge, Using union(ix_cust,ix_amount)\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q4.sql) {HANDLER}\"   # 100여",
     SETUP(BASE_CU, save_ref('q4', Q4)) + '; ' + put('/root/tune/q4.sql', Q4 + ';\n'),
     [chk('q4.sql 의 쿼리를 바꾸지 않았다', unchanged('/root/tune/q4.sql', Q4)),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q4.sql', 'q4')),
      chk('ix_cust 가 그대로 있다', "mariadb -N -e \"SELECT GROUP_CONCAT(column_name) FROM information_schema.statistics WHERE table_schema='shop' AND table_name='orders' AND index_name='ix_cust'\" | grep -qx cust_id"),
      chk('orders 를 index_merge 로 읽는다', plan_has('/root/tune/q4.sql', '$3=="orders" && $4=="index_merge"')),
      chk('실제로 읽은 행이 1천 미만이다', reads_below('/root/tune/q4.sql', 1000))])

b.choice('ix_cust 가 있는데 풀 스캔',
         '문제 4 에서 `ix_amount` 를 만들기 전에는 `cust_id = 7 OR amount = 77` 이 `ix_cust` 를 쓰지 않고 표를 통째로 읽었습니다. 까닭으로 맞는 것은?',
         'cust_id 가 7 이 아닌 행 중에도 결과에 들어갈 행이 있습니다. 그 행들은 어떻게 찾아야 할까요?',
         ['amount = 77 인 행은 어디에나 있어, 그 행을 찾으려면 표를 다 읽어야 한다',
          'OR 조건에는 인덱스를 쓸 수 없다는 규칙이 있어, 열마다 인덱스가 있어도 늘 풀 스캔한다',
          'ix_cust 의 통계가 낡아서 옵티마이저가 cust_id = 7 인 행을 너무 많게 어림했다',
          'ORDER BY id 때문에 PK 순서로 읽어야 해서 보조 인덱스를 아예 쓸 수 없었다'],
         0,
         'OR 은 "둘 중 하나라도 맞으면" 이므로, cust_id 로 10건을 찾아도 amount = 77 인 나머지 행을 찾을 길이 없으면 표 전체를 읽어야 합니다. 그래서 한쪽 인덱스만으로는 쓸모가 없습니다. '
         '양쪽 열에 모두 인덱스가 있으면 각 인덱스에서 id 목록을 얻어 합친 뒤(Using union) 그 행만 읽는 인덱스 병합이 가능합니다. OR 에도 인덱스를 쓸 수 있고(문제 4), ORDER BY id 는 병합 뒤에 정렬하면 되므로 막는 이유가 아닙니다. '
         '인덱스를 더할 수 없으면 서브쿼리 실습에서처럼 UNION 으로 나눠 쓰는 방법도 있습니다. Oracle 에서는 같은 동작이 OR-expansion(CONCATENATION)이나 BITMAP OR 로 나타납니다.')

b.fill('함수 없이 한 달 범위 적기',
       '`DATE_FORMAT(created_at, \'%Y-%m\') = \'2026-11\'` 을 인덱스를 쓸 수 있는 같은 뜻의 조건으로 바꿉니다. created_at 은 DATETIME 입니다. 빈칸을 채우세요.',
       '11월 30일 23:59:30 같은 값도 들어가야 합니다. 끝은 "다음 달 1일 0시 전" 으로 잡는 것이 안전합니다.',
       "WHERE created_at {0} '2026-11-01' AND created_at {1} '2026-12-01'",
       ['>=', '<', '<=', '>', '=', 'LIKE'], [0, 1],
       '`>= 이달 1일 AND < 다음 달 1일` 은 시각이 붙은 값까지 정확히 한 달을 담습니다. `BETWEEN \'2026-11-01\' AND \'2026-11-30\'` 이라 쓰면 끝이 11월 30일 0시 0분이라 30일의 나머지 시간이 빠집니다. '
       '열을 함수로 감싸지 않으니 인덱스에 정렬된 created_at 값으로 바로 구간을 잡습니다. Oracle 에서 `TRUNC(created_at, \'MM\') = DATE \'2026-11-01\'` 이나 `TO_CHAR(...)` 로 비교할 때도 같은 이유로 인덱스를 못 쓰고, 같은 방법으로 고칩니다(함수 기반 인덱스를 따로 만들지 않는다면).')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q1.sql)"   # type=ALL

# 열은 그대로 두고 11월의 시작과 끝을 비교 값으로 적는다. 열을 함수로 감싸면 인덱스를 쓰지 못한다
```edit /root/tune/q1.sql
-SELECT COUNT(*), SUM(amount) FROM orders WHERE DATE_FORMAT(created_at, '%Y-%m') = '2026-11' AND status = 'C';
+SELECT COUNT(*), SUM(amount) FROM orders
+WHERE created_at >= '2026-11-01' AND created_at < '2026-12-01' AND status = 'C';
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q1.sql)"   # range, key_len 9: status 와 created_at 둘 다 구간에
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q1.sql) SHOW SESSION STATUS LIKE 'Handler_read%';"   # 4천여''',
    2: '''mariadb shop -e "ANALYZE FORMAT=JSON $(cat ~/tune/q2.sql)" | grep -o '"pages_accessed": [0-9]*'   # 37만여 페이지
mariadb shop -e "ANALYZE FORMAT=JSON SELECT SUM(amount) FROM orders WHERE status = 'B'" | grep -o '"pages_accessed": [0-9]*'   # 1천여 페이지 (풀 스캔)

# FORCE INDEX 힌트를 지운다
```edit /root/tune/q2.sql
-SELECT SUM(amount) FROM orders FORCE INDEX (ix_status_created) WHERE status = 'B';
+SELECT SUM(amount) FROM orders WHERE status = 'B';
```

mariadb shop -e "ANALYZE FORMAT=JSON $(cat ~/tune/q2.sql)" | grep -o '"pages_accessed": [0-9]*'   # 1천여

# 행의 4분의 1을 인덱스로 찾으면 12만 번 표를 찾아간다(번마다 몇 페이지). 풀 스캔은 표의 페이지를 한 번씩만 읽는다''',
})

if __name__ == '__main__':
    preview(b)
