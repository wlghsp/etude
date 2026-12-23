import sys, os, hashlib; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put, save_ref, same_result, plan_has, reads_below, one_select, body_of
# 세트 1622: 조인 튜닝 실습 2 (SQL 튜닝 단원 173, 1609 뒤. 실습 비율 보강). docs/specs/spec_sql_tuning_category.md
# 데이터: sqlt_lab.SHOP + ix_cust(cust_id). etude-linux-db(MariaDB 10.6.23)에서 잰 값(2026-12-17):
#  1 ON o.cust_id = c.id AND o.status = 'E' (S 등급): ix_cust ref 뒤 status 거르기, Handler 합 235040 / (cust_id, status) 인덱스 → 70037. 한도 100000
#  2 days 달력 표(354일) JOIN orders ON DATE(o.created_at) = d.day: ix_created 전체(index), 510285
#    / o.created_at >= d.day AND < d.day + INTERVAL 1 DAY → d range 먼저, o "Range checked for each record", 19860. 한도 50000
#  3 LEFT JOIN + WHERE o.created_at >= ... : 주문 없는 고객이 빠져 527행 / 조건을 ON 으로 → 980행(0건 453명), Handler 6만여. 한도 100000

ORDERS_IDX = ("[ \"$(mariadb -N -e \"SELECT GROUP_CONCAT(CONCAT(index_name, ':', column_name) ORDER BY index_name, seq_in_index) "
              "FROM information_schema.statistics WHERE table_schema='shop' AND table_name='orders'\")\" = '{v}' ]")


ROWS_SAME = "[ \"$(mariadb -N shop -e 'SELECT COUNT(*) FROM orders')\" = 500000 ]"


def unchanged(path, query):
    return f"[ \"$(printf '%s' \"{body_of(path)}\" | md5sum | cut -c1-32)\" = {hashlib.md5(query.encode()).hexdigest()} ]"


BASE = SHOP + "CREATE INDEX ix_cust ON orders (cust_id); "
DAYS = ("CREATE TABLE days (day DATE PRIMARY KEY, holiday TINYINT NOT NULL); "
        "INSERT INTO days SELECT '2026-01-01' + INTERVAL seq DAY, seq % 7 IN (2, 3) FROM seq_0_to_353; "
        "CREATE INDEX ix_created ON orders (created_at); ")
Q1 = "SELECT c.region, COUNT(*) FROM customers c JOIN orders o ON o.cust_id = c.id AND o.status = 'E' WHERE c.grade = 'S' GROUP BY c.region"
Q2 = "SELECT d.day, COUNT(*) FROM days d JOIN orders o ON DATE(o.created_at) = d.day WHERE d.day BETWEEN '2026-12-01' AND '2026-12-07' GROUP BY d.day"
Q3 = "SELECT c.id, COUNT(o.id) FROM customers c LEFT JOIN orders o ON o.cust_id = c.id WHERE c.region = 'r5' AND c.grade = 'S' AND o.created_at >= '2026-12-01' GROUP BY c.id"
Q3_RIGHT = "SELECT c.id, COUNT(o.id) FROM customers c LEFT JOIN orders o ON o.cust_id = c.id AND o.created_at >= '2026-12-01' WHERE c.region = 'r5' AND c.grade = 'S' GROUP BY c.id"
HANDLER = "SHOW SESSION STATUS LIKE 'Handler_read%';"

b = SetBuilder(1622, '조인 튜닝 실습 2: 조인 조건 열까지 담은 인덱스, 함수로 감싼 조인 열을 범위로, 사라진 외부 조인 행 되살리기',
               '주문 50만 건과 고객 5만 명을 잇는 조인 세 개를 고칩니다. 안쪽 표에서 조인 열로 찾은 뒤 다시 거르던 조건을 인덱스에 담고, '
               '날짜 함수로 감싸 인덱스를 못 쓰던 달력 조인을 범위 조인으로 바꾸고, WHERE 에 둔 조건 때문에 주문 없는 고객이 사라진 LEFT JOIN 의 결과를 바로잡습니다.',
               'linux-db', 'SQL 튜닝', 173, 30, '🧷',
               [{"title": "JOIN 구문", "url": "https://mariadb.com/kb/en/join-syntax/"},
                {"title": "Range checked for each record", "url": "https://mariadb.com/kb/en/explain/"},
                {"title": "외부 조인 단순화", "url": "https://mariadb.com/kb/en/outer-join-simplification/"}], 1622)
b.use_case = '조인 쿼리가 안쪽 표를 많이 읽거나, 외부 조인 결과에서 행이 빠졌다는 보고를 받았을 때'

b.nt('조인 열로 찾고 또 거르는 안쪽 표',
     '`shop.orders` 에는 `ix_cust (cust_id)` 가 있습니다. `~/tune/q1.sql` 은 S 등급 고객의 E 상태 주문을 지역별로 셉니다.\n\n'
     f'```sql\n{Q1};\n```\n\n'
     '고객마다 주문 10건을 `ix_cust` 로 찾아 표에서 status 를 확인한 뒤 대부분 버립니다. **쿼리는 그대로 두고** 인덱스를 더해서, 실제로 읽는 행(Handler_read 합)이 **10만 미만**이 되게 하세요.',
     '안쪽 표를 찾아갈 때 쓰는 조건은 조인 열(cust_id)만이 아닙니다. ON 에 함께 적힌 등치 조건도 인덱스 열에 들어 있으면 찾는 단계에서 바로 좁힐 수 있습니다.',
     f"cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q1.sql)\"   # o ref ix_cust rows 10, Using where\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q1.sql) {HANDLER}\"   # 23만여\n"
     "mariadb shop -e \"CREATE INDEX ix_cust_status ON orders (cust_id, status)\"\n"
     f"mariadb shop -e \"EXPLAIN $(cat q1.sql)\"   # ix_cust_status key_len 8, Using index\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q1.sql) {HANDLER}\"   # 7만여",
     SETUP(BASE + ANALYZED('orders', 'customers'), save_ref('q1', Q1)) + '; ' + put('/root/tune/q1.sql', Q1 + ';\n'),
     [chk('q1.sql 의 쿼리를 바꾸지 않았다', unchanged('/root/tune/q1.sql', Q1)),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q1.sql', 'q1')),
      chk('orders 를 인덱스로 찾아간다(ref)', plan_has('/root/tune/q1.sql', '$3=="o" && $4=="ref"')),
      chk('주문 데이터는 50만 건 그대로다', ROWS_SAME),
      chk('실제로 읽은 행이 10만 미만이다', reads_below('/root/tune/q1.sql', 100000))])

b.nt('DATE() 로 감싼 조인 열',
     '`shop.days` 는 2026년 날짜마다 한 행인 달력 표(`day DATE PRIMARY KEY`)이고, `orders` 에는 `ix_created (created_at)` 가 있습니다. `~/tune/q2.sql` 은 12월 첫 주의 날짜별 주문 수를 셉니다.\n\n'
     f'```sql\n{Q2};\n```\n\n'
     '7일치만 보는데 주문 인덱스 전체를 읽습니다. `~/tune/q2.sql` 을 **같은 결과**를 내면서 실제로 읽는 행이 **5만 미만**이 되게 고치세요. 인덱스와 표는 바꾸지 않습니다.',
     '`DATE(o.created_at)` 은 인덱스에 정렬된 값이 아니라서, 날짜 하나가 정해져도 orders 에서 구간을 잡을 수 없습니다. 날짜 d 하나에 맞는 created_at 의 범위를 부등호 두 개로 적어 보세요.',
     f"cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q2.sql)\"   # o index ix_created 50만\n"
     "cat > q2.sql <<'EOF'\nSELECT d.day, COUNT(*) FROM days d\nJOIN orders o ON o.created_at >= d.day AND o.created_at < d.day + INTERVAL 1 DAY\n"
     "WHERE d.day BETWEEN '2026-12-01' AND '2026-12-07' GROUP BY d.day;\nEOF\n"
     f"mariadb shop -e \"EXPLAIN $(cat q2.sql)\"   # d range 먼저, o Range checked for each record\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q2.sql) {HANDLER}\"   # 2만 남짓",
     SETUP(BASE + DAYS + ANALYZED('orders', 'customers', 'days'), save_ref('q2', Q2)) + '; ' + put('/root/tune/q2.sql', Q2 + ';\n'),
     [chk('q2.sql 이 SELECT 한 문장이다', one_select('/root/tune/q2.sql')),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q2.sql', 'q2')),
      chk('orders 인덱스는 그대로다', ORDERS_IDX.format(v='ix_created:created_at,ix_cust:cust_id,PRIMARY:id')),
      chk('days 와 orders 를 모두 실제로 읽는다', plan_has('/root/tune/q2.sql', '$3=="d"') + ' && ' + plan_has('/root/tune/q2.sql', '$3=="o"')),
      chk('주문 데이터는 50만 건 그대로다', ROWS_SAME),
      chk('실제로 읽은 행이 5만 미만이다', reads_below('/root/tune/q2.sql', 50000))])

b.nt('12월 주문이 없는 고객이 사라졌다',
     '`~/tune/q3.sql` 은 r5 지역 S 등급 고객 **모두**에 대해 12월 주문 수를 내야 합니다. 12월 주문이 없는 고객은 0 으로 나와야 합니다.\n\n'
     f'```sql\n{Q3};\n```\n\n'
     '그런데 결과에 0 인 고객이 하나도 없고, 행 수도 r5 지역 S 등급 고객 수보다 적습니다. `~/tune/q3.sql` 을 고쳐 **고객마다 한 행**(12월 주문이 없으면 0)이 나오게 하세요. 실제로 읽는 행은 **10만 미만**이어야 합니다.',
     'LEFT JOIN 으로 짝이 없는 고객은 o 의 열이 모두 NULL 인 행으로 남습니다. 그 뒤에 WHERE 에서 `o.created_at >= ...` 를 검사하면 NULL 은 참이 아닙니다. EXPLAIN 에서 orders 가 먼저 나오는 것도 단서입니다.',
     "cd ~/tune\nmariadb shop -e \"SELECT COUNT(*) FROM customers WHERE region = 'r5' AND grade = 'S'\"   # 980\n"
     "mariadb -N shop -e \"$(cat q3.sql)\" | wc -l   # 527\n"
     "cat > q3.sql <<'EOF'\nSELECT c.id, COUNT(o.id) FROM customers c\nLEFT JOIN orders o ON o.cust_id = c.id AND o.created_at >= '2026-12-01'\n"
     "WHERE c.region = 'r5' AND c.grade = 'S' GROUP BY c.id;\nEOF\n"
     "mariadb -N shop -e \"$(cat q3.sql)\" | awk '$2 == 0' | wc -l   # 0 인 고객 453명\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q3.sql) {HANDLER}\"   # 6만여",
     SETUP(BASE + "CREATE INDEX ix_created ON orders (created_at); " + ANALYZED('orders', 'customers'), save_ref('q3', Q3_RIGHT)) + '; ' + put('/root/tune/q3.sql', Q3 + ';\n'),
     [chk('q3.sql 이 SELECT 한 문장이다', one_select('/root/tune/q3.sql')),
      chk('고객마다 한 행, 12월 주문이 없으면 0 으로 나온다', same_result('/root/tune/q3.sql', 'q3')),
      chk('customers 와 orders 를 모두 실제로 읽는다', plan_has('/root/tune/q3.sql', '$3=="c"') + ' && ' + plan_has('/root/tune/q3.sql', '$3=="o"')),
      chk('주문 데이터는 50만 건 그대로다', ROWS_SAME),
      chk('실제로 읽은 행이 10만 미만이다', reads_below('/root/tune/q3.sql', 100000))])

b.choice('Range checked for each record',
         '문제 2 를 고친 뒤 EXPLAIN 의 orders 줄에 type=ALL 과 함께 `Range checked for each record (index map: 0x4)` 가 보였습니다. 그런데도 2만 행 남짓만 읽은 까닭은?',
         '조인 조건의 범위 끝값이 앞 표의 행마다 달라집니다. 실행 전에는 그 값을 모릅니다.',
         ['앞 표의 날짜 한 행마다 범위를 정해, 그때마다 인덱스와 풀 스캔 중 나은 쪽을 다시 고른다',
          'type=ALL 은 표시일 뿐이고, 옵티마이저는 언제나 처음 고른 ix_created 로만 읽는다',
          '날짜 7개를 모아 한 번에 하나의 큰 범위로 합친 뒤 orders 를 한 번만 읽는다',
          '0x4 는 조인 버퍼 4개를 써서 해시 조인으로 처리했다는 뜻이라 조금만 읽었다'],
         0,
         '범위의 끝값(d.day)이 앞 표의 행마다 바뀌므로 실행 전에 구간을 정할 수 없습니다. 그래서 MariaDB 는 앞 표의 행 하나를 읽을 때마다 그 값으로 범위를 만들고, index map 에 적힌 인덱스(0x4 는 세 번째 인덱스인 ix_created)로 읽을지 풀 스캔할지 다시 고릅니다. '
         '여기서는 날짜마다 하루치(약 1400건)만 ix_created 로 읽었습니다. type=ALL 은 "최악이면 풀 스캔" 이라는 뜻이라 Handler 수로 실제를 확인해야 합니다. Oracle 에서는 같은 범위 조인이 NL 조인의 안쪽 INDEX RANGE SCAN 으로 보입니다.')

b.fill('외부 조인에서 조건 두는 자리',
       '고객은 모두 남기고, 12월 주문만 세려고 합니다. 빈칸을 채우세요.',
       '안쪽 표(orders)를 거르는 조건은 조인할 때, 바깥 표(customers)를 거르는 조건은 조인한 뒤에 둡니다.',
       "SELECT c.id, COUNT(o.id) FROM customers c\nLEFT JOIN orders o ON o.cust_id = c.id {0} o.created_at >= '2026-12-01'\n{1} c.region = 'r5' AND c.grade = 'S'\nGROUP BY c.id;",
       ['AND', 'WHERE', 'OR', 'HAVING', 'ON', 'USING'], [0, 1],
       'ON 의 조건은 "어떤 주문을 짝으로 붙일지" 를 정하므로, 맞는 주문이 없어도 고객 행은 NULL 짝과 함께 남습니다. WHERE 의 조건은 조인 결과에서 행을 거르므로, 안쪽 표 열에 대한 조건을 WHERE 에 두면 NULL 인 행이 빠져 내부 조인과 같아집니다(옵티마이저도 내부 조인으로 바꿔 orders 를 먼저 읽기도 합니다). '
       'COUNT(*) 가 아니라 COUNT(o.id) 로 세야 짝 없는 고객이 1 이 아니라 0 으로 나옵니다. Oracle 의 (+) 표기에서는 안쪽 표 조건에 `o.created_at(+) >= ...` 처럼 (+) 를 붙여야 같은 뜻이 됩니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    2: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q2.sql)"   # o index ix_created 50만

# 조인 조건의 DATE() 를 벗기고 그날 0시부터 다음 날 0시 전까지로 적는다
```edit /root/tune/q2.sql
-SELECT d.day, COUNT(*) FROM days d JOIN orders o ON DATE(o.created_at) = d.day WHERE d.day BETWEEN '2026-12-01' AND '2026-12-07' GROUP BY d.day;
+SELECT d.day, COUNT(*) FROM days d
+JOIN orders o ON o.created_at >= d.day AND o.created_at < d.day + INTERVAL 1 DAY
+WHERE d.day BETWEEN '2026-12-01' AND '2026-12-07' GROUP BY d.day;
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q2.sql)"   # d range 먼저, o Range checked for each record
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q2.sql) SHOW SESSION STATUS LIKE 'Handler_read%';"   # 2만 남짓''',
    3: '''mariadb shop -e "SELECT COUNT(*) FROM customers WHERE region = 'r5' AND grade = 'S'"   # 980
mariadb -N shop -e "$(cat ~/tune/q3.sql)" | wc -l   # 527

# 주문 날짜 조건을 WHERE 에서 ON 으로 옮긴다. WHERE 에 있으면 주문이 없어 NULL 인 고객이 걸러진다
```edit /root/tune/q3.sql
-SELECT c.id, COUNT(o.id) FROM customers c LEFT JOIN orders o ON o.cust_id = c.id WHERE c.region = 'r5' AND c.grade = 'S' AND o.created_at >= '2026-12-01' GROUP BY c.id;
+SELECT c.id, COUNT(o.id) FROM customers c
+LEFT JOIN orders o ON o.cust_id = c.id AND o.created_at >= '2026-12-01'
+WHERE c.region = 'r5' AND c.grade = 'S' GROUP BY c.id;
```

mariadb -N shop -e "$(cat ~/tune/q3.sql)" | awk '$2 == 0' | wc -l   # 0 인 고객 453명
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q3.sql) SHOW SESSION STATUS LIKE 'Handler_read%';"   # 6만여''',
})

if __name__ == '__main__':
    preview(b)
