import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put, shq, save_ref, same_result, reads_below, one_select, body_of
# 세트 1640: 서브쿼리 실습 4 (SQL 튜닝 단원 174, 1631 뒤. 실습 비율 보강 두 번째 바퀴). docs/specs/spec_sql_tuning_category.md
# 데이터: sqlt_lab.SHOP. etude-linux-db(MariaDB 10.6.23)에서 잰 값(2026-12-18):
#  1 cust_id IN (SELECT id FROM vip UNION SELECT id FROM partners) → UNION 이 든 IN 은 세미조인이 안 돼 DEPENDENT SUBQUERY, 주문마다 두 표를 찾음: Handler 합 2000201
#    / UNION 을 파생 표로 두고 조인(UNION 이 중복을 지워 행이 부풀지 않음) 20306. 한도 100000
#  2 고객별 마지막 주문: created_at = (SELECT MAX(created_at) ... WHERE x.cust_id = o.cust_id) → 주문 50만 행마다 서브쿼리, 6000201
#    / (cust_id, MAX(created_at)) 파생 표(루스 인덱스 스캔) 와 조인 400003. 한도 1000000
#  3 IN (SELECT ... ORDER BY ... LIMIT 100) → ERROR 1235 (IN 서브쿼리 안의 LIMIT 미지원) / 파생 표로 한 겹 감싸거나 조인, 502. 한도 2000
#  4 하위 분류 3단계 고정 자기 조인 → 39행(더 깊은 분류가 빠짐) / WITH RECURSIVE 363행. 채점은 트랜잭션 안에서 1094 번(5 → 14 → 41 → 122 → 365 → 1094) 아래로 8단계를 더 붙여
#    기준 쿼리와 비교하므로, 자기 조인 단계를 늘려 지금 깊이에만 맞추면 실패한다. DB 분야 722 의 재귀 CTE(직원 트리)는 문법 연습이고, 여기서는 고정 깊이 조인의 함정을 본다
# 1611(OR 로 묶인 IN 서브쿼리 → UNION)과 반대 방향: 여기서는 IN 안의 UNION 을 밖으로 꺼낸다. 선택 문제의 UNION/UNION ALL 은 1611 선택 문제와 같은 개념을 조인 쪽에서 본다.

Q1 = "SELECT id, cust_id, amount FROM orders WHERE cust_id IN (SELECT id FROM vip UNION SELECT id FROM partners) ORDER BY id"
BASE1 = (SHOP + "CREATE INDEX ix_cust ON orders (cust_id); "
         "CREATE TABLE vip (id INT PRIMARY KEY) ENGINE=InnoDB; INSERT INTO vip SELECT seq * 97 FROM seq_1_to_300; "
         "CREATE TABLE partners (id INT PRIMARY KEY) ENGINE=InnoDB; INSERT INTO partners SELECT seq * 89 FROM seq_1_to_300; "
         + ANALYZED('orders', 'vip', 'partners'))
Q2 = ("SELECT o.id, o.cust_id, o.amount, o.created_at FROM orders o "
      "WHERE o.created_at = (SELECT MAX(x.created_at) FROM orders x WHERE x.cust_id = o.cust_id) ORDER BY o.cust_id")
BASE2 = SHOP + "CREATE INDEX ix_cust_created ON orders (cust_id, created_at); " + ANALYZED('orders')
Q3 = "SELECT id, name, grade FROM customers WHERE id IN (SELECT cust_id FROM orders ORDER BY created_at DESC LIMIT 100) ORDER BY id"
REF3 = ("SELECT id, name, grade FROM customers WHERE id IN (SELECT cust_id FROM (SELECT cust_id FROM orders ORDER BY created_at DESC LIMIT 100) t) "
        "ORDER BY id")
BASE3 = SHOP + "CREATE INDEX ix_created ON orders (created_at); " + ANALYZED('orders', 'customers')
Q4 = ("SELECT c1.id, c1.name FROM categories c1 WHERE c1.parent_id = 5 "
      "UNION ALL SELECT c2.id, c2.name FROM categories c1 JOIN categories c2 ON c2.parent_id = c1.id WHERE c1.parent_id = 5 "
      "UNION ALL SELECT c3.id, c3.name FROM categories c1 JOIN categories c2 ON c2.parent_id = c1.id JOIN categories c3 ON c3.parent_id = c2.id "
      "WHERE c1.parent_id = 5 ORDER BY id")
REF4 = ("WITH RECURSIVE sub AS (SELECT id FROM categories WHERE parent_id = 5 UNION ALL SELECT c.id FROM categories c JOIN sub ON c.parent_id = sub.id) "
        "SELECT c.id, c.name FROM categories c JOIN sub ON sub.id = c.id ORDER BY c.id")
BASE4 = (SHOP + "CREATE TABLE categories (id INT PRIMARY KEY, parent_id INT NULL, name VARCHAR(30) NOT NULL, KEY ix_parent (parent_id)) ENGINE=InnoDB; "
         "INSERT INTO categories SELECT seq, IF(seq = 1, NULL, (seq + 1) DIV 3), CONCAT('분류', seq) FROM seq_1_to_3000; " + ANALYZED('categories'))
HANDLER = "SHOW SESSION STATUS LIKE 'Handler_read%';"
DEEP = "INSERT INTO categories VALUES " + ", ".join(f"({3000 + i}, {1094 if i == 1 else 2999 + i}, '깊은분류{i}')" for i in range(1, 9))


def deep_same(path):
    """트랜잭션 안에서 1094 번(5번 아래 5단계, 잎) 아래로 8단계를 더 붙인 뒤, 학습자 쿼리와 기준 쿼리(채점 명령 안)의 결과가 같은지. 되돌린다."""
    run = "printf 'START TRANSACTION; %s; SET STATEMENT max_statement_time=5 FOR %s; ROLLBACK;' {} {} | mariadb -N --default-character-set=utf8mb4 shop 2>/dev/null | md5sum"
    mine = run.format(shq(DEEP), f"\"{body_of(path)}\"")
    ref = run.format(shq(DEEP), shq(REF4))
    return one_select(path) + f" && a=\"$({mine})\" && b=\"$({ref})\" && [ \"$a\" = \"$b\" ] && [ \"$b\" != \"$(printf '' | md5sum)\" ]"



b = SetBuilder(1640, '서브쿼리 실습 4: IN 안의 UNION, 행마다 도는 최댓값, LIMIT 을 못 쓰는 IN, 깊이를 모르는 분류 트리',
               '서브쿼리를 파생 표와 재귀 CTE 로 바꾸는 문제 넷입니다. 세미조인이 안 돼 주문마다 도는 IN (UNION), 주문 50만 행마다 고객의 최댓값을 다시 구하는 비교, '
               'MariaDB 가 받아 주지 않는 IN 안의 LIMIT, 3단계까지만 따라가다 깊은 분류를 놓치는 자기 조인을 같은 결과로 고칩니다.',
               'linux-db', 'SQL 튜닝', 174, 50, '🪆',
               [{"title": "Semi-join Subquery Optimizations", "url": "https://mariadb.com/kb/en/semi-join-subquery-optimizations/"},
                {"title": "Subquery Limitations (LIMIT in IN)", "url": "https://mariadb.com/kb/en/subquery-limitations/"},
                {"title": "Recursive Common Table Expressions", "url": "https://mariadb.com/kb/en/recursive-common-table-expressions-overview/"}], 1640)
b.use_case = 'EXPLAIN 에 DEPENDENT SUBQUERY 가 보이거나, 서브쿼리 문법이 막히거나, 트리 깊이가 바뀔 때마다 쿼리를 고칠 때'

b.nt('IN 안의 UNION',
     f'VIP 고객이나 제휴 고객의 주문을 모으는 `~/tune/q1.sql` 입니다. 두 명단은 300명씩이고 겹치는 고객도 있습니다.\n\n```sql\n{Q1};\n```\n\n'
     'EXPLAIN 을 보면 orders 를 처음부터 읽으며 행마다 서브쿼리를 실행합니다(`DEPENDENT SUBQUERY`, `DEPENDENT UNION`). '
     '`~/tune/q1.sql` 을 같은 결과를 내면서 실제로 읽은 행(`FLUSH STATUS` 뒤 `Handler_read%` 합)이 **100000 미만**이 되게 고치세요.',
     'MariaDB 는 UNION 이 든 IN 서브쿼리를 세미조인(조인처럼 풀기)으로 바꾸지 못합니다. 명단 둘을 합친 결과를 먼저 만들어 두고 orders 를 ix_cust 로 찾아가게 하면 됩니다. 겹치는 고객 때문에 주문이 두 번 나오지 않게 하세요.',
     f"cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q1.sql)\"   # orders ALL + DEPENDENT SUBQUERY\n"
     "cat > q1.sql <<'EOF'\nSELECT o.id, o.cust_id, o.amount\nFROM (SELECT id FROM vip UNION SELECT id FROM partners) t\nJOIN orders o ON o.cust_id = t.id\nORDER BY o.id;\nEOF\n"
     "# UNION(중복 제거)이라 고객이 한 번씩만 남아 주문이 부풀지 않는다\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q1.sql) {HANDLER}\" | tail -7   # 2만여",
     SETUP(BASE1, save_ref('q1', Q1)) + '; ' + put('/root/tune/q1.sql', Q1 + ';\n'),
     [chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q1.sql', 'q1')),
      chk('실제로 읽은 행이 100000 미만이다', reads_below('/root/tune/q1.sql', 100000))])

b.nt('행마다 다시 구하는 최댓값',
     f'고객마다 가장 최근 주문 한 건을 보여 주는 `~/tune/q2.sql` 입니다. `shop.orders` 에는 `(cust_id, created_at)` 인덱스가 있습니다.\n\n```sql\n{Q2};\n```\n\n'
     '주문 50만 행마다 서브쿼리가 그 고객의 최댓값을 다시 찾습니다. `~/tune/q2.sql` 을 같은 결과를 내면서 실제로 읽은 행이 **1000000 미만**이 되게 고치세요.',
     '고객은 5만 명입니다. 고객별 최댓값을 한 번에 구해 두고 그 값과 같은 주문만 찾아오면 됩니다. 고객별 최댓값은 (cust_id, created_at) 인덱스에서 고객마다 끝 한 칸만 읽어 구할 수 있습니다.',
     f"cd ~/tune\nmariadb shop -e \"FLUSH STATUS; $(cat q2.sql) {HANDLER}\" | tail -7   # 6백만\n"
     "cat > q2.sql <<'EOF'\nSELECT o.id, o.cust_id, o.amount, o.created_at\n"
     "FROM (SELECT cust_id, MAX(created_at) AS m FROM orders GROUP BY cust_id) t\n"
     "JOIN orders o ON o.cust_id = t.cust_id AND o.created_at = t.m\nORDER BY o.cust_id;\nEOF\n"
     f"mariadb shop -e \"EXPLAIN $(cat q2.sql)\"   # DERIVED: Using index for group-by\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q2.sql) {HANDLER}\" | tail -7   # 40만",
     SETUP(BASE2, save_ref('q2', Q2)) + '; ' + put('/root/tune/q2.sql', Q2 + ';\n'),
     [chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q2.sql', 'q2')),
      chk('실제로 읽은 행이 1000000 미만이다', reads_below('/root/tune/q2.sql', 1000000))])

b.nt('IN 안의 LIMIT',
     f'가장 최근 주문 100건을 낸 고객의 목록을 보려고 쓴 `~/tune/q3.sql` 이 실행되지 않습니다.\n\n```sql\n{Q3};\n```\n\n'
     '오류 메시지를 확인하고, `~/tune/q3.sql` 을 **최근 주문 100건의 고객을 한 번씩, id 순으로** 내는 SELECT 한 문장으로 고치세요. 실제로 읽은 행은 **2000 미만**이어야 합니다.',
     'MariaDB 는 IN·ALL·ANY·SOME 서브쿼리 안의 LIMIT 을 받지 않습니다. 같은 서브쿼리를 FROM 의 파생 표로 한 겹 감싸면 LIMIT 을 쓸 수 있습니다. 최근 100건은 created_at 인덱스를 거꾸로 읽어 고릅니다.',
     f"cd ~/tune\nmariadb shop -e \"$(cat q3.sql)\"   # ERROR 1235 ... 'LIMIT & IN/ALL/ANY/SOME subquery'\n"
     f"cat > q3.sql <<'EOF'\n{REF3};\nEOF\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q3.sql) {HANDLER}\" | tail -7   # 5백여",
     SETUP(BASE3, save_ref('q3', REF3)) + '; ' + put('/root/tune/q3.sql', Q3 + ';\n'),
     [chk('최근 주문 100건의 고객을 한 번씩 id 순으로 낸다', same_result('/root/tune/q3.sql', 'q3')),
      chk('실제로 읽은 행이 2000 미만이다', reads_below('/root/tune/q3.sql', 2000))])

b.nt('깊이를 모르는 분류 트리',
     f'상품 분류 3천 개가 `shop.categories (id, parent_id, name)` 로 트리를 이룹니다. 5번 분류 아래의 모든 하위 분류를 보여 주는 `~/tune/q4.sql` 은 자식·손자·증손까지 세 단계를 자기 조인으로 이었습니다.\n\n```sql\n{Q4};\n```\n\n'
     '분류가 더 깊어져서 아래 분류가 빠집니다. `~/tune/q4.sql` 을 **깊이와 관계없이 5번 분류 아래 모든 분류**의 id, name 을 id 순으로 내는 SELECT 한 문장으로 고치세요.',
     '자기 자신을 다시 부르는 CTE 는 "시작 행" 과 "앞 단계 결과에 붙일 행" 을 UNION ALL 로 잇고, 더 붙일 행이 없으면 멈춥니다. ix_parent 로 자식을 찾습니다.',
     f"cd ~/tune\nmariadb shop -N -e \"$(cat q4.sql)\" | wc -l   # 39\n"
     "cat > q4.sql <<'EOF'\nWITH RECURSIVE sub AS (\n  SELECT id FROM categories WHERE parent_id = 5\n  UNION ALL\n"
     "  SELECT c.id FROM categories c JOIN sub ON c.parent_id = sub.id\n)\nSELECT c.id, c.name FROM categories c JOIN sub ON sub.id = c.id ORDER BY c.id;\nEOF\n"
     "mariadb shop -N -e \"$(cat q4.sql)\" | wc -l   # 363",
     SETUP(BASE4, save_ref('q4', REF4)) + '; ' + put('/root/tune/q4.sql', Q4 + ';\n'),
     [chk('q4.sql 이 SELECT 한 문장이다', one_select('/root/tune/q4.sql')),
      chk('5번 분류 아래 모든 분류가 나온다', same_result('/root/tune/q4.sql', 'q4')),
      chk('분류가 더 깊어져도 모두 나온다(채점이 깊은 분류를 잠시 붙여 본다)', deep_same('/root/tune/q4.sql'))])

b.choice('IN 안의 UNION 을 밖으로 꺼낼 때',
         '문제 1 에서 `IN (SELECT id FROM vip UNION SELECT id FROM partners)` 를 파생 표와의 조인으로 바꿨습니다. 파생 표 안을 `UNION ALL` 로 쓰면 어떻게 되나요?',
         'IN 은 같은 고객이 명단에 두 번 있어도 주문을 한 번만 냅니다. 조인은 어떨까요?',
         ['두 명단에 모두 있는 고객의 주문이 두 번씩 나와 결과가 달라진다',
          '결과는 같고 중복 제거를 하지 않아 읽는 양이 조금 줄어든다',
          'UNION ALL 은 파생 표 안에서 쓸 수 없어 문법 오류가 난다',
          '옵티마이저가 다시 DEPENDENT SUBQUERY 로 되돌려 실행한다'],
         0,
         'IN 은 "있는가" 만 보므로 명단의 중복과 관계없이 주문을 한 번 냅니다. 조인은 짝마다 행을 만들므로, 두 명단에 모두 있는 고객의 주문은 UNION ALL 이면 두 번 나옵니다. '
         '그래서 파생 표 안은 UNION(중복 제거)이어야 IN 과 결과가 같습니다. UNION ALL 도 파생 표 안에서 쓸 수 있고, 파생 표가 된 뒤에는 DEPENDENT 로 돌아가지 않습니다. '
         '중복이 정말 없음을 아는 경우에만 UNION ALL 을 씁니다.')

b.fill('IN 안에서 LIMIT 쓰기',
       '최근 주문 100건의 고객을 고르는 IN 서브쿼리를 MariaDB 가 받아 주는 모양으로 완성하세요.',
       'LIMIT 이 든 SELECT 를 한 겹 더 감쌉니다.',
       "SELECT id, name FROM customers\nWHERE id IN (SELECT cust_id FROM ({0} cust_id FROM orders ORDER BY created_at {1} LIMIT 100) t);",
       ['SELECT', 'DESC', 'WITH', 'ASC'], [0, 1],
       'IN 서브쿼리 바로 안에 LIMIT 이 있으면 ERROR 1235 가 나지만, FROM 의 파생 표 안의 LIMIT 은 괜찮습니다. 바깥 IN 서브쿼리는 그 파생 표에서 고르기만 합니다. '
       '최근 100건이므로 created_at 을 내림차순(DESC)으로 정렬합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q1.sql)"   # orders ALL + DEPENDENT SUBQUERY

# IN 안에 있던 UNION 을 FROM 으로 옮겨 고객 명단을 먼저 만들고 주문과 조인한다
```edit /root/tune/q1.sql
-SELECT id, cust_id, amount FROM orders WHERE cust_id IN (SELECT id FROM vip UNION SELECT id FROM partners) ORDER BY id;
+SELECT o.id, o.cust_id, o.amount
+FROM (SELECT id FROM vip UNION SELECT id FROM partners) t
+JOIN orders o ON o.cust_id = t.id
+ORDER BY o.id;
```

# UNION(중복 제거)이라 고객이 한 번씩만 남아 주문이 부풀지 않는다
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q1.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 2만여''',
    2: '''mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q2.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 6백만

# 고객마다 가장 최근 시각을 먼저 한 번에 구해 두고(t) 그 시각의 주문을 찾는다
```edit /root/tune/q2.sql
-SELECT o.id, o.cust_id, o.amount, o.created_at FROM orders o WHERE o.created_at = (SELECT MAX(x.created_at) FROM orders x WHERE x.cust_id = o.cust_id) ORDER BY o.cust_id;
+SELECT o.id, o.cust_id, o.amount, o.created_at
+FROM (SELECT cust_id, MAX(created_at) AS m FROM orders GROUP BY cust_id) t
+JOIN orders o ON o.cust_id = t.cust_id AND o.created_at = t.m
+ORDER BY o.cust_id;
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q2.sql)"   # DERIVED: Using index for group-by
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q2.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 40만''',
    3: '''mariadb shop -e "$(cat ~/tune/q3.sql)"   # ERROR 1235 ... 'LIMIT & IN/ALL/ANY/SOME subquery'

# IN 바로 안에는 LIMIT 을 쓸 수 없다. LIMIT 이 든 SELECT 를 괄호로 한 겹 더 감싸면 된다
```edit /root/tune/q3.sql
-SELECT id, name, grade FROM customers WHERE id IN (SELECT cust_id FROM orders ORDER BY created_at DESC LIMIT 100) ORDER BY id;
+SELECT id, name, grade FROM customers WHERE id IN (SELECT cust_id FROM (SELECT cust_id FROM orders ORDER BY created_at DESC LIMIT 100) t) ORDER BY id;
```

mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q3.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 5백여''',
    4: '''mariadb shop -N -e "$(cat ~/tune/q4.sql)" | wc -l   # 39

# 재귀 CTE 로 쓴다. 첫 SELECT 가 바로 아래 분류를 찾고, 둘째 SELECT 가 찾은 것의 아래를 되풀이해서 찾는다
```edit /root/tune/q4.sql
-SELECT c1.id, c1.name FROM categories c1 WHERE c1.parent_id = 5 UNION ALL SELECT c2.id, c2.name FROM categories c1 JOIN categories c2 ON c2.parent_id = c1.id WHERE c1.parent_id = 5 UNION ALL SELECT c3.id, c3.name FROM categories c1 JOIN categories c2 ON c2.parent_id = c1.id JOIN categories c3 ON c3.parent_id = c2.id WHERE c1.parent_id = 5 ORDER BY id;
+WITH RECURSIVE sub AS (
+  SELECT id FROM categories WHERE parent_id = 5
+  UNION ALL
+  SELECT c.id FROM categories c JOIN sub ON c.parent_id = sub.id
+)
+SELECT c.id, c.name FROM categories c JOIN sub ON sub.id = c.id ORDER BY c.id;
```

mariadb shop -N -e "$(cat ~/tune/q4.sql)" | wc -l   # 363''',
})

if __name__ == '__main__':
    preview(b)
