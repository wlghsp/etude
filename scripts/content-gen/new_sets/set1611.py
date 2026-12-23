import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import (SETUP, SHOP, ANALYZED, put, save_ref, same_result, plan_has, reads_below, one_select, REF,
                      one_dml, dml_plan_none, dml_same, dml_ref, dml_reads_below)
# 세트 1611: 서브쿼리 튜닝 실습 (SQL 튜닝 단원 174, 1610 뒤). docs/specs/spec_sql_tuning_category.md
# etude-linux-db(MariaDB 10.6.23), sqlt_lab.SHOP + ix_cust(orders.cust_id), ix_status(orders.status), ix_region_grade(customers), ix_phone(customers.phone)에서 잰 값(2026-12-17):
#  1 c.id IN (서브쿼리) OR c.phone = '...' → 세미조인이 막혀 c index 5만(서브쿼리는 구체화), Handler 합 105202
#    UNION 두 갈래(세미조인 + ix_phone ref) → 5215, 결과 같음(53행, ORDER BY id)
#  2 UPDATE orders ... WHERE cust_id IN (SELECT id FROM customers ...) → orders index 50만 + DEPENDENT SUBQUERY, 합 1000001, 9810행 바뀜
#    UPDATE customers c JOIN orders o ... → c ref 981 → o ref ix_cust, 합 31394
#  채점: 2 는 명세 4 (나)의 UPDATE 문제. 트랜잭션 안에서 실행하고 ROLLBACK 한다. 결과와 "커밋하지 않았다"는 두 표 전체 체크섬(0.3초)으로 본다.
#  max_statement_time 은 UPDATE 에도 걸린다(1초 한도 UPDATE ... WHERE SLEEP(0.01)=0 → ERROR 1969, 데이터 그대로)
# 데이터베이스 분야 687(서브쿼리 DELETE·조인 UPDATE 문법)과 달리, 같은 결과에서 계획과 읽은 행이 어떻게 달라지는지를 다룬다.

PHONE = '01000007919'  # customers id 1 의 번호
Q1 = (f"SELECT c.id, c.name FROM customers c WHERE c.id IN (SELECT o.cust_id FROM orders o WHERE o.status = 'E' AND o.amount < 100) "
      f"OR c.phone = '{PHONE}' ORDER BY c.id")
U = "UPDATE orders SET memo = CONCAT(memo, '*') WHERE cust_id IN (SELECT id FROM customers WHERE region = 'r1' AND grade = 'G')"
# 두 표 전체의 체크섬(바뀐 행·열을 모두 잡는다). printf 형식 문자열 안에 들어가므로 작은따옴표와 % 를 쓰지 않는다
PROBE = ("SELECT SUM(CRC32(CONCAT_WS(CHAR(44), id, cust_id, status, amount, created_at, memo))) FROM orders; "
         "SELECT SUM(CRC32(CONCAT_WS(CHAR(44), id, name, grade, region, phone))) FROM customers")
BASE = (SHOP + "CREATE INDEX ix_cust ON orders (cust_id); CREATE INDEX ix_status ON orders (status); CREATE INDEX ix_region_grade ON customers (region, grade); "
        "CREATE INDEX ix_phone ON customers (phone); " + ANALYZED('orders', 'customers'))

b = SetBuilder(1611, '서브쿼리 튜닝 실습: OR 로 막힌 세미조인을 UNION 으로, UPDATE 의 IN 서브쿼리를 조인으로',
               '옵티마이저가 서브쿼리를 알아서 바꿔 주지 못하는 두 경우를 손으로 고칩니다. IN 서브쿼리가 OR 로 다른 조건과 묶이면 세미조인이 되지 않아 고객 표를 다 읽고, '
               'MariaDB 10.6 의 한 표 UPDATE 는 IN 서브쿼리를 행마다 실행합니다. 결과는 그대로 두고 읽는 행을 수십 분의 일로 줄입니다.',
               'linux-db', 'SQL 튜닝', 174, 20, '🪄',
               [{"title": "세미조인 서브쿼리 최적화", "url": "https://mariadb.com/kb/en/semi-join-subquery-optimizations/"},
                {"title": "UPDATE(여러 표)", "url": "https://mariadb.com/kb/en/update/"},
                {"title": "UNION", "url": "https://mariadb.com/kb/en/union/"}], 1611)
b.use_case = 'IN 서브쿼리가 들어간 조회·일괄 수정이 표 전체를 읽을 때, 결과를 지키면서 UNION·여러 표 UPDATE 로 바꿔 계획을 고칠 때'

b.nt('OR 로 묶인 IN 서브쿼리',
     f'고객 센터 화면이 "소액 E 상태 주문이 있는 고객 **또는** 이 전화번호의 고객"을 보여 줍니다. 쿼리는 `~/tune/q1.sql` 에 있습니다.\n\n```sql\n{Q1};\n```\n\n'
     '`customers.phone` 에도, `orders` 에도 인덱스가 있는데 고객 표 5만 행을 다 읽습니다. **인덱스는 그대로 두고** 쿼리만 고쳐 실제로 읽는 행(Handler_read 합)을 **2만 미만**으로 줄이세요. 결과(순서 포함)는 같아야 합니다.',
     'EXPLAIN 에서 c 가 어떤 type 으로 읽히는지 보세요. 세미조인 변환은 IN 서브쿼리가 WHERE 의 AND 맨 위에 있을 때만 됩니다. OR 의 두 갈래를 각각 따로 빠르게 만들고 합칠 방법이 있습니다.',
     "cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q1.sql)\"   # c index 5만: OR 때문에 세미조인이 안 되고 행마다 IN 을 확인\n"
     "cat > q1.sql <<'EOF'\n"
     "SELECT c.id, c.name FROM customers c WHERE c.id IN (SELECT o.cust_id FROM orders o WHERE o.status = 'E' AND o.amount < 100)\n"
     f"UNION\nSELECT c.id, c.name FROM customers c WHERE c.phone = '{PHONE}'\nORDER BY id;\nEOF\n"
     "mariadb shop -e \"EXPLAIN $(cat q1.sql)\"   # 첫 갈래 세미조인(<subquery2> → c eq_ref), 둘째 갈래 ix_phone ref\n"
     "# UNION 은 두 갈래에 모두 걸린 고객을 한 번만 남긴다(c.id 가 PK 라 원래 쿼리와 같은 결과). UNION ALL 은 중복이 생길 수 있다",
     SETUP(BASE, save_ref('q1', Q1)) + '; ' + put('/root/tune/q1.sql', Q1 + ';\n'),
     [chk('q1.sql 이 SELECT 한 문장이다', one_select('/root/tune/q1.sql')),
      chk('인덱스를 바꾸지 않았다',
          "[ \"$(mariadb -N shop -e \"SELECT COUNT(DISTINCT TABLE_NAME, INDEX_NAME) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA='shop'\")\" = 6 ]"),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q1.sql', 'q1')),
      chk('customers 를 5만 행 통째로(index·ALL) 읽는 갈래가 없다', one_select('/root/tune/q1.sql') + " && ! { "
          + "printf 'EXPLAIN %s' \"$(grep -v '^[[:space:]]*--' /root/tune/q1.sql | tr '\\n' ' ' | sed 's/[[:space:]]*;[[:space:]]*$//')\" | mariadb -N shop 2>/dev/null"
          + " | awk -F'\\t' '$3==\"c\" && ($4==\"index\" || $4==\"ALL\") {f=1} END {exit !f}'; }"),
      chk('실제로 읽은 행이 2만 미만이다', reads_below('/root/tune/q1.sql', 20000))])

b.nt('UPDATE 의 IN 서브쿼리를 조인으로',
     f'매월 말 특정 지역·등급 고객의 주문 메모 끝에 `*` 를 붙이는 일괄 작업이 있습니다. 지금 문장은 아래와 같고 `~/tune/q2.sql` 에 있습니다.\n\n```sql\n{U};\n```\n\n'
     '같은 행을 같은 값으로 바꾸면서, 실제로 읽는 행이 **5만 미만**이 되도록 `~/tune/q2.sql` 을 **UPDATE 한 문장**으로 고치세요. 계획에 DEPENDENT SUBQUERY 가 없어야 합니다. '
     '**문장을 실행해 커밋하지는 마세요.** 시험 삼아 실행하려면 `START TRANSACTION; ... ROLLBACK;` 안에서 하세요(채점도 그렇게 실행하고 되돌립니다).',
     '`EXPLAIN UPDATE ...` 는 실행하지 않고 계획만 보여 줍니다. MariaDB 10.6 에서 한 표 UPDATE 의 IN 서브쿼리는 세미조인이 안 되지만, 여러 표 UPDATE(`UPDATE a JOIN b ON ... SET ... WHERE ...`)는 SELECT 처럼 조인 순서를 고릅니다.',
     "cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q2.sql)\"   # orders index 50만 + DEPENDENT SUBQUERY customers\n"
     "cat > q2.sql <<'EOF'\nUPDATE customers c JOIN orders o ON o.cust_id = c.id\nSET o.memo = CONCAT(o.memo, '*')\nWHERE c.region = 'r1' AND c.grade = 'G';\nEOF\n"
     "mariadb shop -e \"EXPLAIN $(cat q2.sql)\"   # c ref ix_region_grade 981 → o ref ix_cust\n"
     "mariadb shop -e \"START TRANSACTION; $(cat q2.sql); SELECT ROW_COUNT(); ROLLBACK;\"   # 9810 행, 되돌림",
     SETUP(BASE, dml_ref(U, PROBE, 'q2') + f"; base=\"$(mariadb -N shop -e {chr(34)}{PROBE}{chr(34)})\"; [ -n \"$base\" ] && printf '%s\\n' \"$base\" | md5sum > {REF}/q2_base") + '; ' + put('/root/tune/q2.sql', U + ';\n'),
     [chk('q2.sql 이 UPDATE 한 문장이다', one_dml('/root/tune/q2.sql')),
      chk('데이터가 setup 때 그대로다(커밋하지 않았다)', f"[ -s {REF}/q2_base ] && out=\"$(mariadb -N shop -e {chr(34)}{PROBE}{chr(34)} 2>/dev/null)\" && [ -n \"$out\" ] && printf '%s\\n' \"$out\" | md5sum | cmp -s - {REF}/q2_base"),
      chk('계획에 DEPENDENT SUBQUERY 가 없다', dml_plan_none('/root/tune/q2.sql', '$2 ~ /DEPENDENT/')),
      chk('같은 행이 같은 값으로 바뀐다', dml_same('/root/tune/q2.sql', PROBE, 'q2')),
      chk('실제로 읽은 행이 5만 미만이다', dml_reads_below('/root/tune/q2.sql', 50000))])

b.choice('UNION 과 UNION ALL',
         '문제 1 의 데이터에서는 두 갈래(소액 E 주문 고객, 그 번호의 고객)가 겹치지 않아 `UNION ALL` 로 써도 결과가 같습니다. 그래도 원래 OR 쿼리를 바꿀 때 UNION 을 쓴 이유로 맞는 것은?',
         'OR 은 두 조건을 모두 만족하는 고객도 한 번만 냅니다. 두 갈래로 나누면 그런 고객은 어느 갈래에 나올까요?',
         ['UNION ALL 은 ORDER BY 를 붙일 수 없어서 순서를 맞출 수 없기 때문이다',
          '두 조건을 다 만족하는 고객이 두 갈래에 모두 나오므로, 중복을 없애야 OR 과 같다',
          'UNION 이 UNION ALL 보다 항상 빠르기 때문이다',
          'UNION ALL 은 두 번째 갈래에서 인덱스를 쓰지 못하기 때문이다'],
         1,
         'OR 은 고객을 한 번만 내지만, 갈래로 나누면 두 조건을 모두 만족하는 고객이 양쪽에 나옵니다. UNION 은 중복을 없애(임시 표 + 정렬·해시) OR 과 같은 결과를 냅니다. '
         '이 데이터에서는 그 번호의 고객(id 1)이 소액 E 주문 고객이 아니어서 겹치지 않았을 뿐입니다. 중복 제거 비용을 피하려면 둘째 갈래에 `AND NOT (첫 갈래 조건)` 을 붙이고 UNION ALL 을 씁니다(NULL 이 있으면 `LNNVL`·`IS NULL` 처리 필요). Oracle 은 이런 OR 분리를 옵티마이저가 OR-Expansion(`USE_CONCAT`)으로 자동으로 하기도 합니다.')

b.fill('실행하지 않고 DML 계획 보기',
       '운영 DB 에서 일괄 DELETE 의 계획을 데이터를 건드리지 않고 확인합니다. 빈칸을 채우세요.',
       'SELECT 와 같은 키워드로 UPDATE·DELETE 의 계획도 볼 수 있습니다. 실제로 실행해 보는 쪽은 되돌릴 수 있게 감쌉니다.',
       "{0} DELETE o FROM customers c JOIN orders o ON o.cust_id = c.id WHERE c.region = 'r1';\n"
       "-- 실제로 지워지는 행 수까지 보려면\nSTART TRANSACTION;\nDELETE o FROM customers c JOIN orders o ON o.cust_id = c.id WHERE c.region = 'r1';\nSELECT ROW_COUNT();\n{1};",
       ['EXPLAIN', 'ANALYZE', 'DESCRIBE TABLE', 'ROLLBACK', 'COMMIT', 'SAVEPOINT'], [0, 3],
       '`EXPLAIN DELETE/UPDATE` 는 실행하지 않고 계획만 보여 줍니다. `ANALYZE DELETE` 는 **실제로 지우면서** r_rows 를 재므로, 운영에서는 트랜잭션 안에서 쓰고 `ROLLBACK` 해야 합니다(큰 표에서는 되돌리기에도 시간이 들고 그동안 잠금이 남습니다). '
       '여러 표 DELETE 는 `DELETE o FROM ... JOIN ...` 처럼 지울 표를 앞에 적습니다. MariaDB 10.6 에서는 한 표 DELETE 의 IN 서브쿼리도 UPDATE 와 같이 행마다 실행되므로, 이렇게 조인으로 바꿉니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q1.sql)"   # c index 5만: OR 때문에 세미조인이 안 되고 행마다 IN 을 확인

# OR 의 두 조건을 SELECT 둘로 나누고 UNION 으로 합친다. 그러면 갈래마다 제 인덱스를 쓴다
```edit /root/tune/q1.sql
-SELECT c.id, c.name FROM customers c WHERE c.id IN (SELECT o.cust_id FROM orders o WHERE o.status = 'E' AND o.amount < 100) OR c.phone = '01000007919' ORDER BY c.id;
+SELECT c.id, c.name FROM customers c WHERE c.id IN (SELECT o.cust_id FROM orders o WHERE o.status = 'E' AND o.amount < 100)
+UNION
+SELECT c.id, c.name FROM customers c WHERE c.phone = '01000007919'
+ORDER BY id;
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q1.sql)"   # 첫 갈래 세미조인(<subquery2> → c eq_ref), 둘째 갈래 ix_phone ref

# UNION 은 두 갈래에 모두 걸린 고객을 한 번만 남긴다(c.id 가 PK 라 원래 쿼리와 같은 결과). UNION ALL 은 중복이 생길 수 있다''',
    2: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q2.sql)"   # orders index 50만 + DEPENDENT SUBQUERY customers

# IN 서브쿼리를 조인으로 바꾼다. UPDATE 뒤에 표 둘을 JOIN 하고 바꿀 열을 SET 에 적는다
```edit /root/tune/q2.sql
-UPDATE orders SET memo = CONCAT(memo, '*') WHERE cust_id IN (SELECT id FROM customers WHERE region = 'r1' AND grade = 'G');
+UPDATE customers c JOIN orders o ON o.cust_id = c.id
+SET o.memo = CONCAT(o.memo, '*')
+WHERE c.region = 'r1' AND c.grade = 'G';
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q2.sql)"   # c ref ix_region_grade 981 → o ref ix_cust
mariadb shop -e "START TRANSACTION; $(cat ~/tune/q2.sql) SELECT ROW_COUNT(); ROLLBACK;"   # 9810 행, 되돌림''',
})

if __name__ == '__main__':
    preview(b)
