import sys, os, hashlib; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put, save_ref, same_result, plan_has, plan_none, reads_below, one_select, body_of
# 세트 1630: 조인 튜닝 실습 3 (SQL 튜닝 단원 173, 1622 뒤. 실습 비율 보강 두 번째 바퀴). docs/specs/spec_sql_tuning_category.md
# 데이터: sqlt_lab.SHOP + payments(주문 id 가 3의 배수가 아닌 주문마다 한 건, order_no 는 VARCHAR). etude-linux-db(MariaDB 10.6.23)에서 잰 값(2026-12-17):
#  1 p.order_no = o.id (문자 열 = 숫자) → p ALL "Range checked for each record", Handler 합 3333374 / CAST(o.id AS CHAR) 로 맞추면 p ref ix_order_no, 27 (결과 6건). 한도 100
#  2 customers region='r3' AND grade='G' → c 를 PK 로 다 훑음, 60792 / (region, grade) 인덱스 ref, 11773. 한도 20000 ((region) 하나만이어도 1만 3천여로 통과)
#  3 GROUP BY c.id ORDER BY c.id LIMIT 20, 먼저 읽는 표는 o (ix_status_cust) → Using temporary; Using filesort, 20022 / o.cust_id 로 묶고 정렬 → 임시 표·정렬 없음, 42. 한도 1000

COLS = ("mariadb -N -e \"SELECT GROUP_CONCAT(CONCAT(table_name, '.', index_name, ':', column_name) ORDER BY table_name, index_name, seq_in_index) "
        "FROM information_schema.statistics WHERE table_schema='shop'\"")


def unchanged(path, query):
    """파일의 쿼리(주석 줄·끝 세미콜론 제외)가 처음 준 것과 글자까지 같은지."""
    return f"[ \"$(printf '%s' \"{body_of(path)}\" | md5sum | cut -c1-32)\" = {hashlib.md5(query.encode()).hexdigest()} ]"


def idx_same(name):
    """setup 이 REF/name 에 적어 둔 인덱스 목록과 지금이 같은지."""
    return f"[ \"$({COLS})\" = \"$(cat /var/lib/etude-tune/{name})\" ]"


# 데이터를 지워 읽는 행을 줄이는 길을 막는다. 행 수는 setup 의 식으로 정해진 값이다(payments 는 50만 가운데 3의 배수 166666 건을 뺀 수)
def rows_same(*tables):
    want = {'orders': 500000, 'customers': 50000, 'payments': 333334}
    sel = ', '.join(f"(SELECT COUNT(*) FROM {t})" for t in tables)
    return f"[ \"$(mariadb -N shop -e \"SELECT CONCAT_WS(':', {sel})\")\" = '{':'.join(str(want[t]) for t in tables)}' ]"


PAY_SAME = ("[ \"$(mariadb -N -e \"SELECT CONCAT(column_type, ':', (SELECT GROUP_CONCAT(column_name) FROM information_schema.statistics "
            "WHERE table_schema='shop' AND table_name='payments' AND index_name='ix_order_no')) FROM information_schema.columns "
            "WHERE table_schema='shop' AND table_name='payments' AND column_name='order_no'\")\" = 'varchar(12):order_no' ]")


PAY = ("CREATE TABLE payments (id INT PRIMARY KEY, order_no VARCHAR(12) NOT NULL, method CHAR(4) NOT NULL, KEY ix_order_no (order_no)) ENGINE=InnoDB STATS_SAMPLE_PAGES=200; "
       "INSERT INTO payments SELECT seq, CAST(seq AS CHAR), ELT(1 + seq % 3, 'card', 'bank', 'cash') FROM seq_1_to_500000 WHERE seq % 3 <> 0; ")
BASE = SHOP + PAY + "CREATE INDEX ix_cust ON orders (cust_id); CREATE INDEX ix_status_cust ON orders (status, cust_id); " + ANALYZED('orders', 'customers', 'payments')
Q1 = "SELECT o.id, o.amount, p.method FROM orders o JOIN payments p ON p.order_no = o.id WHERE o.cust_id = 777 ORDER BY o.id"
Q2 = "SELECT c.id, SUM(o.amount) FROM customers c JOIN orders o ON o.cust_id = c.id WHERE c.region = 'r3' AND c.grade = 'G' GROUP BY c.id ORDER BY c.id"
Q3 = "SELECT c.id, c.name, COUNT(*) FROM customers c JOIN orders o ON o.cust_id = c.id WHERE o.status = 'E' GROUP BY c.id, c.name ORDER BY c.id LIMIT 20"
HANDLER = "SHOW SESSION STATUS LIKE 'Handler_read%';"

b = SetBuilder(1630, '조인 튜닝 실습 3: 문자 열과 숫자 열의 조인, 먼저 읽는 표의 조건에 인덱스, 묶고 정렬하는 열을 먼저 읽는 표에서',
               '주문 50만 건과 결제 33만 건, 고객 5만 명을 잇는 조인 세 개를 고칩니다. 타입이 다른 열을 잇느라 안쪽 표의 인덱스를 못 쓰는 조인을 고치고, '
               '먼저 읽는 표의 조건을 인덱스로 받쳐 조인할 행 자체를 줄이고, GROUP BY·ORDER BY 를 먼저 읽는 표의 열로 바꿔 임시 표와 정렬을 없앱니다.',
               'linux-db', 'SQL 튜닝', 173, 40, '🔗',
               [{"title": "타입 변환과 비교", "url": "https://mariadb.com/kb/en/type-conversion/"},
                {"title": "GROUP BY 최적화", "url": "https://mariadb.com/kb/en/group-by/"},
                {"title": "EXPLAIN", "url": "https://mariadb.com/kb/en/explain/"}], 1630)
b.use_case = '조인 쿼리가 인덱스를 두고도 안쪽 표를 반복해 훑거나, 몇 건만 보여 주는데 조인 결과 전체를 임시 표에 담아 정렬할 때'

b.nt('문자 열과 숫자 열을 잇는 조인',
     '`shop.payments` 는 결제 기록입니다. 주문 번호를 `order_no VARCHAR(12)` 에 문자로 담고, 인덱스 `ix_order_no` 가 있습니다. `~/tune/q1.sql` 은 고객 777번의 주문과 결제 수단을 보여 줍니다.\n\n'
     f'```sql\n{Q1};\n```\n\n'
     '주문은 10건뿐인데 실제로 읽는 행(Handler_read 합)은 수백만입니다. `~/tune/q1.sql` 을 **같은 결과**를 내면서 payments 를 `ix_order_no` 로 찾고(type `ref`), 읽는 행이 **100 미만**이 되게 고치세요. 표와 인덱스는 바꾸지 않습니다.',
     'EXPLAIN 에서 payments 줄의 type 과 Extra 를 보세요. 문자 열과 숫자를 비교하면 MariaDB 는 둘 다 숫자로 바꿔 비교합니다. 그러면 \'00012\' 도 12 와 같아지니 문자로 정렬된 인덱스에서 구간을 잡을 수 없습니다. 비교를 문자끼리 하게 바꿔 보세요.',
     f"cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q1.sql)\"   # p ALL, Range checked for each record\n"
     "cat > q1.sql <<'EOF'\nSELECT o.id, o.amount, p.method FROM orders o JOIN payments p ON p.order_no = CAST(o.id AS CHAR)\nWHERE o.cust_id = 777 ORDER BY o.id;\nEOF\n"
     f"mariadb shop -e \"EXPLAIN $(cat q1.sql)\"   # p ref ix_order_no\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q1.sql) {HANDLER}\"   # 수십\n"
     "# 표를 바꿀 수 있는 설계 단계라면 order_no 를 주문 id 와 같은 INT 로 두는 것이 근본 해결이다. 이 문제에서는 쿼리만 고친다",
     SETUP(BASE, save_ref('q1', Q1)) + '; ' + put('/root/tune/q1.sql', Q1 + ';\n'),
     [chk('q1.sql 이 SELECT 한 문장이다', one_select('/root/tune/q1.sql')),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q1.sql', 'q1')),
      chk('주문·결제 데이터는 그대로다', rows_same('orders', 'payments')),
      chk('payments 의 order_no 열(VARCHAR)과 ix_order_no 는 그대로다', PAY_SAME),
      chk('payments 를 ix_order_no 로 ref 로 찾는다', plan_has('/root/tune/q1.sql', '$3=="p" && $4=="ref" && $6=="ix_order_no"')),
      chk('실제로 읽은 행이 100 미만이다', reads_below('/root/tune/q1.sql', 100))])

b.nt('먼저 읽는 표의 조건에 인덱스',
     f'`~/tune/q2.sql` 은 r3 지역 G 등급 고객마다 주문 금액 합을 구합니다.\n\n```sql\n{Q2};\n```\n\n'
     'orders 쪽은 `ix_cust` 로 잘 찾아가지만, 실제로 읽는 행은 6만이 넘습니다. EXPLAIN 에서 customers 를 어떻게 읽는지 보세요.\n\n'
     '**쿼리는 그대로 두고** 인덱스를 만들어, 실제로 읽는 행이 **2만 미만**이 되게 하세요.',
     '조인은 먼저 읽는 표에서 고른 행마다 안쪽 표를 찾아갑니다. 안쪽 표의 인덱스가 좋아도, 먼저 읽는 표를 조건에 맞는 행만 골라 읽지 못하면 5만 명을 다 훑습니다.',
     f"cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q2.sql)\"   # c 를 PRIMARY 로 5만 행 다 훑으며 region·grade 를 거른다\n"
     "mariadb shop -e \"CREATE INDEX ix_region_grade ON customers (region, grade)\"\n"
     f"mariadb shop -e \"EXPLAIN $(cat q2.sql)\"   # c ref ix_region_grade, 1천여 명\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q2.sql) {HANDLER}\"   # 1만 2천여: 고객 1천여 명 + 고객마다 주문 10건",
     SETUP(BASE, save_ref('q2', Q2)) + '; ' + put('/root/tune/q2.sql', Q2 + ';\n'),
     [chk('q2.sql 의 쿼리를 바꾸지 않았다', unchanged('/root/tune/q2.sql', Q2)),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q2.sql', 'q2')),
      chk('고객·주문 데이터는 그대로다', rows_same('customers', 'orders')),
      chk('실제로 읽은 행이 2만 미만이다', reads_below('/root/tune/q2.sql', 20000))])

b.nt('묶고 정렬하는 열을 먼저 읽는 표에서',
     f'`~/tune/q3.sql` 은 E 상태 주문이 있는 고객을 번호 순으로 20명만 보여 줍니다.\n\n```sql\n{Q3};\n```\n\n'
     'orders 를 `ix_status_cust (status, cust_id)` 로 먼저 읽고 고객을 PK 로 찾습니다. 그런데 20명을 보여 주려고 E 주문 5천 건을 모두 조인해 임시 표에 담고 정렬합니다(Extra 의 `Using temporary; Using filesort`).\n\n'
     '`~/tune/q3.sql` 을 **같은 결과**를 내면서 임시 표와 정렬이 **없고**, 읽는 행이 **1천 미만**이 되게 고치세요. 인덱스는 바꾸지 않습니다.',
     'ix_status_cust 를 status = \'E\' 로 읽으면 항목이 이미 cust_id 순서로 나옵니다. 그런데 GROUP BY·ORDER BY 는 c.id 를 가리킵니다. 조인 조건으로 c.id 와 o.cust_id 는 같은 값입니다. 어느 표의 열로 묶고 정렬해야 옵티마이저가 인덱스 순서를 그대로 쓸 수 있을까요?',
     f"cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q3.sql)\"   # o: Using temporary; Using filesort\n"
     "cat > q3.sql <<'EOF'\nSELECT c.id, c.name, COUNT(*) FROM customers c JOIN orders o ON o.cust_id = c.id\nWHERE o.status = 'E' GROUP BY o.cust_id, c.name ORDER BY o.cust_id LIMIT 20;\nEOF\n"
     f"mariadb shop -e \"EXPLAIN $(cat q3.sql)\"   # 임시 표·정렬 없음\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q3.sql) {HANDLER}\"   # 수십: 20번째 고객까지만 읽고 멈춘다",
     SETUP(BASE, save_ref('q3', Q3) + f"; {COLS} > /var/lib/etude-tune/idx") + '; ' + put('/root/tune/q3.sql', Q3 + ';\n'),
     [chk('q3.sql 이 SELECT 한 문장이다', one_select('/root/tune/q3.sql')),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q3.sql', 'q3')),
      chk('인덱스를 바꾸지 않았다', idx_same('idx')),
      chk('고객·주문 데이터는 그대로다', rows_same('customers', 'orders')),
      chk('임시 표와 정렬이 없다', plan_none('/root/tune/q3.sql', '$10 ~ /temporary|filesort/')),
      chk('실제로 읽은 행이 1천 미만이다', reads_below('/root/tune/q3.sql', 1000))])

b.choice('문자 열 = 숫자 의 비교',
         '문제 1 에서 `p.order_no = o.id` (VARCHAR = INT) 일 때 `ix_order_no` 로 구간을 잡지 못한 까닭으로 맞는 것은?',
         '\'12\', \'012\', \'12.0\' 은 문자로는 서로 다르지만 숫자로 바꾸면 어떻게 될까요?',
         ['비교할 때 order_no 를 숫자로 바꾸는데, 같은 숫자가 되는 문자열이 인덱스 곳곳에 흩어져 있다',
          'VARCHAR 열의 인덱스는 문자 집합이 달라 INT 열과의 조인에는 아예 쓸 수 없게 막혀 있다',
          'payments 표의 통계가 없어 옵티마이저가 ix_order_no 의 선택도를 모르고 풀 스캔을 골랐다',
          '조인 조건은 안쪽 표의 PK 에만 인덱스를 쓸 수 있어 보조 인덱스인 ix_order_no 는 쓰지 못한다'],
         0,
         '문자와 숫자를 비교하면 MariaDB 는 둘 다 숫자(실수)로 바꿔 비교합니다. \'12\', \'012\', \' 12\' 가 모두 12 와 같아지는데, 문자 순서로 정렬된 인덱스에서는 이 값들이 서로 떨어져 있어 하나의 구간으로 찾을 수 없습니다. '
         '그래서 행마다 범위를 다시 따져 보다가(Range checked for each record) 결국 표를 훑습니다. 반대로 `p.order_no = CAST(o.id AS CHAR)` 는 문자끼리 비교라 인덱스에서 바로 찾습니다. '
         '조인 열의 문자 집합이 서로 다른 경우와는 다른 원인이고, 보조 인덱스도 조인에 쓸 수 있습니다(문제 2 의 ix_cust). Oracle 에서도 문자 열을 숫자와 비교하면 열 쪽에 TO_NUMBER 가 씌워져 같은 일이 생깁니다.')

b.fill('먼저 읽는 표의 열로 묶기',
       '`orders o` 를 먼저 읽고 `customers c` 를 PK 로 찾는 조인입니다. `o` 를 인덱스 `(status, cust_id)` 로 읽을 때 임시 표 없이 고객별로 묶으려면 빈칸에 무엇이 들어가야 할까요?',
       '인덱스에서 나오는 순서가 곧 묶는 순서가 되어야 합니다.',
       "WHERE o.status = 'E' GROUP BY {0} ORDER BY {1} LIMIT 20",
       ['o.cust_id', 'c.id', 'c.name', 'o.id'], [0, 0],
       'o 를 (status, cust_id) 로 status = \'E\' 구간만 읽으면 항목이 cust_id 순서로 나옵니다. GROUP BY·ORDER BY 가 같은 표의 같은 열(o.cust_id)을 가리키면 옵티마이저가 그 순서를 그대로 써서, 묶음이 20개 차는 순간 멈출 수 있습니다. '
       'c.id 로 적으면 값은 같아도 나중에 읽는 표의 열이라, 조인 결과를 모두 임시 표에 담은 뒤 정렬합니다. 결과는 같으니 고쳐도 화면은 그대로입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q1.sql)"   # p ALL, Range checked for each record

# 문자 열을 숫자와 비교하면 인덱스를 쓰지 못한다. 숫자인 o.id 쪽을 문자로 바꾼다
```edit /root/tune/q1.sql
-SELECT o.id, o.amount, p.method FROM orders o JOIN payments p ON p.order_no = o.id WHERE o.cust_id = 777 ORDER BY o.id;
+SELECT o.id, o.amount, p.method FROM orders o JOIN payments p ON p.order_no = CAST(o.id AS CHAR)
+WHERE o.cust_id = 777 ORDER BY o.id;
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q1.sql)"   # p ref ix_order_no
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q1.sql) SHOW SESSION STATUS LIKE 'Handler_read%';"   # 수십

# 표를 바꿀 수 있는 설계 단계라면 order_no 를 주문 id 와 같은 INT 로 두는 것이 근본 해결이다. 이 문제에서는 쿼리만 고친다''',
    3: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q3.sql)"   # o: Using temporary; Using filesort

# 먼저 읽는 orders 의 열(o.cust_id)로 묶고 정렬한다. c.id 와 값이 같고 인덱스 순서와도 같다
```edit /root/tune/q3.sql
-SELECT c.id, c.name, COUNT(*) FROM customers c JOIN orders o ON o.cust_id = c.id WHERE o.status = 'E' GROUP BY c.id, c.name ORDER BY c.id LIMIT 20;
+SELECT c.id, c.name, COUNT(*) FROM customers c JOIN orders o ON o.cust_id = c.id
+WHERE o.status = 'E' GROUP BY o.cust_id, c.name ORDER BY o.cust_id LIMIT 20;
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q3.sql)"   # 임시 표·정렬 없음
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q3.sql) SHOW SESSION STATUS LIKE 'Handler_read%';"   # 수십: 20번째 고객까지만 읽고 멈춘다''',
})

if __name__ == '__main__':
    preview(b)
