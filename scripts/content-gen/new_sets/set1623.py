import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put, save_ref, same_result, plan_has, reads_below, one_select
# 세트 1623: 서브쿼리 실습 2 (SQL 튜닝 단원 174, 1611 뒤. 실습 비율 보강). docs/specs/spec_sql_tuning_category.md
# 데이터: sqlt_lab.SHOP + ix_cust(cust_id) + returns(4만 행, cust_id = (seq*13)%20000 → 고객 0~19999 가 2건씩, 50번째마다 NULL, ix_rcust). etude-linux-db(MariaDB 10.6.23)에서 잰 값(2026-12-17):
#  1 IN (SELECT cust_id ... GROUP BY HAVING SUM > 57000): 고객 5만 명 몫 그룹을 모두 만들어 Handler 합 550982
#    / 상관 서브쿼리 (SELECT SUM ... WHERE o.cust_id = c.id) > 57000 → 60981 (결과 61행). 한도 100000
#  2 NOT IN (SELECT cust_id FROM returns): returns.cust_id 에 NULL 이 있어 0 행 / NOT EXISTS 로 쓰면 고객마다 바르게 나온다
#  2' EXPLAIN: NOT IN·NOT EXISTS 모두 MATERIALIZED r (ix_rcust)
#  3 orders JOIN + returns LEFT JOIN 뒤 GROUP BY: 반품 2건인 고객은 SUM 이 2배, COUNT 가 반품 수 x 주문 수(10)로 부풀려진다
#    / 고객마다 스칼라 서브쿼리 → 바른 값. 전체를 GROUP BY 한 파생 표 두 개를 붙이면 값은 맞지만 Handler 1272531 (한도 100000 초과)

RETURNS = ("CREATE TABLE returns (id INT PRIMARY KEY, cust_id INT NULL, reason VARCHAR(20) NOT NULL); "
           "INSERT INTO returns SELECT seq, IF(seq % 50 = 0, NULL, (seq * 13) % 20000), ELT(1 + seq % 3, 'size', 'broken', 'late') FROM seq_1_to_40000; "
           "CREATE INDEX ix_rcust ON returns (cust_id); ")
BASE = SHOP + "CREATE INDEX ix_cust ON orders (cust_id); " + RETURNS + ANALYZED('orders', 'customers', 'returns')
RET_SAME = "[ \"$(mariadb -N shop -e 'SELECT CONCAT(COUNT(*), CHAR(47), COUNT(cust_id), CHAR(47), SUM(cust_id)) FROM returns')\" = '{v}' ]"
ORD_SAME = "[ \"$(mariadb -N shop -e 'SELECT COUNT(*) FROM orders')\" = 500000 ]"

Q1 = ("SELECT c.id, c.name FROM customers c WHERE c.region = 'r5' AND c.grade = 'S' "
      "AND c.id IN (SELECT o.cust_id FROM orders o GROUP BY o.cust_id HAVING SUM(o.amount) > 57000) ORDER BY c.id")
Q2 = "SELECT c.id, c.name FROM customers c WHERE c.region = 'r5' AND c.grade = 'S' AND c.id NOT IN (SELECT r.cust_id FROM returns r) ORDER BY c.id"
Q2_RIGHT = ("SELECT c.id, c.name FROM customers c WHERE c.region = 'r5' AND c.grade = 'S' "
            "AND NOT EXISTS (SELECT 1 FROM returns r WHERE r.cust_id = c.id) ORDER BY c.id")
Q3 = ("SELECT c.id, SUM(o.amount), COUNT(r.id) FROM customers c JOIN orders o ON o.cust_id = c.id "
      "LEFT JOIN returns r ON r.cust_id = c.id WHERE c.region = 'r5' AND c.grade = 'S' GROUP BY c.id ORDER BY c.id")
Q3_RIGHT = ("SELECT c.id, (SELECT SUM(o.amount) FROM orders o WHERE o.cust_id = c.id), "
            "(SELECT COUNT(*) FROM returns r WHERE r.cust_id = c.id) FROM customers c WHERE c.region = 'r5' AND c.grade = 'S' ORDER BY c.id")
HANDLER = "SHOW SESSION STATUS LIKE 'Handler_read%';"

b = SetBuilder(1623, '서브쿼리 실습 2: 그룹을 전부 만드는 IN 을 고객마다 계산으로, NOT IN 과 NULL, 조인 뒤 집계가 부풀린 합계',
               '서브쿼리를 언제 펼치고 언제 따로 두는지 직접 고칩니다. 고객 5만 명 몫의 그룹을 모두 만들던 IN 서브쿼리를 조건에 맞는 고객만 계산하는 상관 서브쿼리로 바꾸고, '
               'NULL 하나 때문에 결과가 텅 빈 NOT IN 을 바로잡고, 두 표를 한꺼번에 조인한 뒤 집계해 부풀려진 합계와 건수를 표마다 따로 집계해 고칩니다.',
               'linux-db', 'SQL 튜닝', 174, 30, '🪆',
               [{"title": "서브쿼리 최적화", "url": "https://mariadb.com/kb/en/subquery-optimizations/"},
                {"title": "NOT IN 과 NULL", "url": "https://mariadb.com/kb/en/not-in/"},
                {"title": "EXISTS 서브쿼리", "url": "https://mariadb.com/kb/en/exists/"}], 1623)
b.use_case = '보고서 쿼리가 예상보다 많이 읽거나, 결과가 비거나 합계가 부풀었다는 문의를 받아 서브쿼리 모양을 고칠 때'

b.nt('그룹을 모두 만드는 IN 서브쿼리',
     '`shop.orders` 에는 `ix_cust (cust_id)` 가 있습니다. `~/tune/q1.sql` 은 r5 지역 S 등급 고객 중 주문 합계가 57000 을 넘는 고객을 찾습니다.\n\n'
     f'```sql\n{Q1};\n```\n\n'
     '대상 고객은 980명뿐인데 주문 50만 건을 모두 읽습니다. `~/tune/q1.sql` 을 **같은 결과**를 내면서 실제로 읽는 행(Handler_read 합)이 **10만 미만**이 되게 고치세요. 인덱스는 바꾸지 않습니다.',
     'IN 안의 GROUP BY ... HAVING 은 바깥 조건을 모른 채 고객 5만 명 몫의 합계를 다 만들어야 끝납니다(MATERIALIZED). 바깥에서 고른 고객마다 그 고객의 주문만 ix_cust 로 더하게 하면 어떨까요?',
     f"cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q1.sql)\"   # MATERIALIZED o index 50만\n"
     "cat > q1.sql <<'EOF'\nSELECT c.id, c.name FROM customers c\nWHERE c.region = 'r5' AND c.grade = 'S'\n"
     "  AND (SELECT SUM(o.amount) FROM orders o WHERE o.cust_id = c.id) > 57000\nORDER BY c.id;\nEOF\n"
     f"mariadb shop -e \"EXPLAIN $(cat q1.sql)\"   # DEPENDENT SUBQUERY o ref ix_cust\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q1.sql) {HANDLER}\"   # 6만여",
     SETUP(BASE, save_ref('q1', Q1)) + '; ' + put('/root/tune/q1.sql', Q1 + ';\n'),
     [chk('q1.sql 이 SELECT 한 문장이다', one_select('/root/tune/q1.sql')),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q1.sql', 'q1')),
      chk('orders 인덱스는 그대로다', "[ \"$(mariadb -N -e \"SELECT GROUP_CONCAT(CONCAT(index_name, ':', column_name) ORDER BY index_name) FROM information_schema.statistics WHERE table_schema='shop' AND table_name='orders'\")\" = 'ix_cust:cust_id,PRIMARY:id' ]"),
      chk('주문 데이터는 50만 건 그대로다', ORD_SAME),
      chk('orders 를 ix_cust 로 찾아간다', plan_has('/root/tune/q1.sql', '$3=="o" && $6=="ix_cust" && $4=="ref"')),
      chk('실제로 읽은 행이 10만 미만이다', reads_below('/root/tune/q1.sql', 100000))])

b.nt('반품한 적 없는 고객이 0명?',
     '`shop.returns` 는 반품 기록입니다. 매장에서 받은 반품은 고객을 알 수 없어 `cust_id` 가 NULL 입니다. `~/tune/q2.sql` 은 r5 지역 S 등급 고객 중 반품한 적이 없는 고객을 찾습니다.\n\n'
     f'```sql\n{Q2};\n```\n\n'
     '결과가 한 행도 나오지 않습니다. 반품하지 않은 고객이 분명히 있는데도요. `~/tune/q2.sql` 을 고쳐 **반품 기록이 없는 고객을 모두** 내게 하세요. `returns` 의 데이터는 지우거나 바꾸지 않습니다.',
     '`x NOT IN (1, 2, NULL)` 은 `x <> 1 AND x <> 2 AND x <> NULL` 입니다. `x <> NULL` 은 참도 거짓도 아닌 UNKNOWN 이라 전체가 참이 될 수 없습니다. "짝이 없는가" 를 묻는 다른 모양으로 써 보세요.',
     "cd ~/tune\nmariadb shop -e \"SELECT COUNT(*), COUNT(cust_id) FROM returns\"   # 4만 건 중 NULL 800건\n"
     "cat > q2.sql <<'EOF'\nSELECT c.id, c.name FROM customers c\nWHERE c.region = 'r5' AND c.grade = 'S'\n"
     "  AND NOT EXISTS (SELECT 1 FROM returns r WHERE r.cust_id = c.id)\nORDER BY c.id;\nEOF\n"
     "mariadb -N shop -e \"$(cat q2.sql)\" | wc -l\n"
     "# NOT IN 을 그대로 쓰려면 서브쿼리에 WHERE r.cust_id IS NOT NULL 을 붙여도 된다",
     SETUP(BASE, save_ref('q2', Q2_RIGHT)) + '; ' + put('/root/tune/q2.sql', Q2 + ';\n'),
     [chk('q2.sql 이 SELECT 한 문장이다', one_select('/root/tune/q2.sql')),
      chk('반품 기록이 없는 고객이 모두 나온다', same_result('/root/tune/q2.sql', 'q2')),
      chk('returns 데이터는 그대로다', RET_SAME.format(v='40000/39200/392000000'))])

b.nt('조인 뒤 집계가 부풀린 합계',
     '`~/tune/q3.sql` 은 r5 지역 S 등급 고객마다 **주문 금액 합계**와 **반품 건수**를 냅니다.\n\n'
     f'```sql\n{Q3};\n```\n\n'
     '반품이 있는 고객의 숫자가 이상합니다. 반품 2건인 고객은 주문 합계가 두 배로, 반품 건수는 20으로 나옵니다. `~/tune/q3.sql` 을 고쳐 고객마다 **바른 주문 합계와 반품 건수**(반품 없으면 0)를 내게 하세요. 열 순서(id, 합계, 건수)와 id 순 정렬은 그대로 둡니다. 실제로 읽는 행은 **10만 미만**이어야 합니다.',
     '고객 한 명에 주문 10행과 반품 2행을 한꺼번에 붙이면 10 x 2 = 20 행이 생기고, 그 위에서 SUM 과 COUNT 를 합니다. 주문은 주문끼리, 반품은 반품끼리 고객마다 따로 세세요. 표 전체를 먼저 집계하면 고객 5만 명 몫을 다 계산하게 되니, 고른 고객마다 계산하는 모양이 적게 읽습니다.',
     "cd ~/tune\nmariadb -N shop -e \"$(cat q3.sql)\" | head -3   # 22  101094  20 처럼 부풀었다\n"
     "cat > q3.sql <<'EOF'\nSELECT c.id,\n       (SELECT SUM(o.amount) FROM orders o WHERE o.cust_id = c.id),\n"
     "       (SELECT COUNT(*) FROM returns r WHERE r.cust_id = c.id)\nFROM customers c\nWHERE c.region = 'r5' AND c.grade = 'S'\nORDER BY c.id;\nEOF\n"
     "mariadb -N shop -e \"$(cat q3.sql)\" | head -3   # 22  50547  2\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q3.sql) {HANDLER}\"\n"
     "# 주문·반품 전체를 GROUP BY 한 파생 표 두 개를 붙여도 값은 맞지만 고객 5만 명 몫을 다 집계해 127만여 행을 읽는다(한도 초과)",
     SETUP(BASE, save_ref('q3', Q3_RIGHT)) + '; ' + put('/root/tune/q3.sql', Q3 + ';\n'),
     [chk('q3.sql 이 SELECT 한 문장이다', one_select('/root/tune/q3.sql')),
      chk('고객마다 주문 합계와 반품 건수가 바르다', same_result('/root/tune/q3.sql', 'q3')),
      chk('returns·orders 데이터는 그대로다', RET_SAME.format(v='40000/39200/392000000') + ' && ' + ORD_SAME),
      chk('실제로 읽은 행이 10만 미만이다', reads_below('/root/tune/q3.sql', 100000))])

b.choice('IN 서브쿼리가 50만 행을 읽은 까닭',
         '문제 1 의 원래 쿼리는 대상 고객이 980명인데 주문 50만 건을 모두 읽었습니다. 까닭으로 맞는 것은?',
         'GROUP BY 와 HAVING 이 있는 서브쿼리는 세미조인으로 펼칠 수 없습니다. 그러면 남는 방법은 무엇일까요?',
         ['HAVING 이 있는 IN 이라 모든 고객의 합계를 먼저 다 만들었다',
          'IN 서브쿼리는 바깥 행마다 다시 실행되므로 980번 x 500건을 읽었다',
          'ix_cust 의 통계가 낡아서 옵티마이저가 인덱스 대신 풀 스캔을 골랐다',
          'ORDER BY c.id 때문에 고객을 PK 순으로 모두 읽느라 주문도 다 읽었다'],
         0,
         '세미조인 변환은 GROUP BY·HAVING·집계가 있는 서브쿼리에는 쓰지 못합니다. 그래서 서브쿼리를 한 번 실행해 결과를 임시 표로 만드는(MATERIALIZED) 방법을 썼고, 그 결과를 만들려면 고객 5만 명 몫의 합계를 모두 계산해야 했습니다(ix_cust 를 처음부터 끝까지 읽고 표를 찾아감). '
         '바깥 조건이 고객을 많이 줄일 때는 고객마다 그 고객의 주문만 더하는 상관 서브쿼리가 적게 읽고, 바깥이 거의 다라면 반대로 한 번에 집계하는 편이 낫습니다. Oracle 에서도 같은 판단을 하며, 옵티마이저가 GROUP BY 뷰를 바깥 조건으로 줄이는 변환(조인 술어 밀어 넣기)을 할 때가 있습니다.')

b.fill('NULL 이 있어도 안전한 "없음" 조건',
       '반품 기록이 없는 고객을 찾습니다. returns.cust_id 에는 NULL 이 있습니다. 빈칸을 채우세요.',
       '"짝이 하나라도 있는가" 를 묻는 연산자 앞에 부정을 붙입니다. 서브쿼리 안에서 바깥 고객과 잇습니다.',
       "SELECT c.id FROM customers c\nWHERE {0} (SELECT 1 FROM returns r WHERE r.cust_id = {1});",
       ['NOT EXISTS', 'NOT IN', 'NOT ANY', 'c.id', 'r.id', 'NULL'], [0, 3],
       '`NOT EXISTS` 는 서브쿼리가 행을 하나라도 내는지만 보므로 NULL 이 섞여도 참·거짓이 분명합니다. `NOT IN` 은 목록에 NULL 이 하나라도 있으면 어떤 값도 참이 되지 못해 결과가 비게 됩니다. '
       '이 데이터에서 MariaDB 10.6 은 두 모양 모두 서브쿼리 결과를 임시 표로 만들어(MATERIALIZED) 대조하는 계획을 골랐습니다. 차이는 속도가 아니라 결과의 정확성입니다. Oracle 도 NULL 의미는 같고, 열이 NOT NULL 로 정의돼 있지 않으면 NOT IN 을 null-aware anti join 으로 처리합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q1.sql)"   # MATERIALIZED o index 50만

# 고객을 먼저 고르고, 고른 고객마다 그 고객의 합계만 구한다
```edit /root/tune/q1.sql
-SELECT c.id, c.name FROM customers c WHERE c.region = 'r5' AND c.grade = 'S' AND c.id IN (SELECT o.cust_id FROM orders o GROUP BY o.cust_id HAVING SUM(o.amount) > 57000) ORDER BY c.id;
+SELECT c.id, c.name FROM customers c
+WHERE c.region = 'r5' AND c.grade = 'S'
+  AND (SELECT SUM(o.amount) FROM orders o WHERE o.cust_id = c.id) > 57000
+ORDER BY c.id;
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q1.sql)"   # DEPENDENT SUBQUERY o ref ix_cust
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q1.sql) SHOW SESSION STATUS LIKE 'Handler_read%';"   # 6만여''',
    2: '''mariadb shop -e "SELECT COUNT(*), COUNT(cust_id) FROM returns"   # 4만 건 중 NULL 800건

# NOT IN 목록에 NULL 이 하나라도 있으면 결과가 비어 버린다. NOT EXISTS 는 NULL 에 영향받지 않는다
```edit /root/tune/q2.sql
-SELECT c.id, c.name FROM customers c WHERE c.region = 'r5' AND c.grade = 'S' AND c.id NOT IN (SELECT r.cust_id FROM returns r) ORDER BY c.id;
+SELECT c.id, c.name FROM customers c
+WHERE c.region = 'r5' AND c.grade = 'S'
+  AND NOT EXISTS (SELECT 1 FROM returns r WHERE r.cust_id = c.id)
+ORDER BY c.id;
```

mariadb -N shop -e "$(cat ~/tune/q2.sql)" | wc -l

# NOT IN 을 그대로 쓰려면 서브쿼리에 WHERE r.cust_id IS NOT NULL 을 붙여도 된다''',
    3: '''mariadb -N shop -e "$(cat ~/tune/q3.sql)" | head -3   # 22  101094  20 처럼 부풀었다

# 주문과 반품을 함께 조인하면 주문 수 × 반품 수로 늘어난다. 고객마다 따로 세도록 서브쿼리 둘로 나눈다
```edit /root/tune/q3.sql
-SELECT c.id, SUM(o.amount), COUNT(r.id) FROM customers c JOIN orders o ON o.cust_id = c.id LEFT JOIN returns r ON r.cust_id = c.id WHERE c.region = 'r5' AND c.grade = 'S' GROUP BY c.id ORDER BY c.id;
+SELECT c.id,
+       (SELECT SUM(o.amount) FROM orders o WHERE o.cust_id = c.id),
+       (SELECT COUNT(*) FROM returns r WHERE r.cust_id = c.id)
+FROM customers c
+WHERE c.region = 'r5' AND c.grade = 'S'
+ORDER BY c.id;
```

mariadb -N shop -e "$(cat ~/tune/q3.sql)" | head -3   # 22  50547  2
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q3.sql) SHOW SESSION STATUS LIKE 'Handler_read%';"

# 주문·반품 전체를 GROUP BY 한 파생 표 두 개를 붙여도 값은 맞지만 고객 5만 명 몫을 다 집계해 127만여 행을 읽는다(한도 초과)''',
})

if __name__ == '__main__':
    preview(b)
