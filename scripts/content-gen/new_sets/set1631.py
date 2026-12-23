import sys, os, hashlib; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put, save_ref, same_result, plan_has, reads_below, one_select, body_of
# 세트 1631: 서브쿼리 실습 3 (SQL 튜닝 단원 174, 1623 뒤. 실습 비율 보강 두 번째 바퀴). docs/specs/spec_sql_tuning_category.md
# 데이터: sqlt_lab.SHOP. etude-linux-db(MariaDB 10.6.23)에서 잰 값(2026-12-17), orders 에 ix_cust (cust_id):
#  1 고객 전체를 GROUP BY 한 파생 표 + r3·G 고객 → DERIVED orders ALL, Handler 합 1151965 / customers (region, grade) 를 더하면 LATERAL DERIVED, 13735 (결과 981행). 한도 20000
#  2 (SELECT COUNT(*) ... amount > 1000) > 0, customers ix_region → DEPENDENT SUBQUERY, 35493 / EXISTS 로 → FirstMatch(c), 6179 (결과 2941행). 한도 10000
#  3 같은 고객의 주문을 스칼라 서브쿼리 셋이 따로 읽음 → 33955 / 조인 한 번 + GROUP BY → 23546 (결과 981행). 한도 26000

COLS = ("mariadb -N -e \"SELECT GROUP_CONCAT(CONCAT(table_name, '.', index_name, ':', column_name) ORDER BY table_name, index_name, seq_in_index) "
        "FROM information_schema.statistics WHERE table_schema='shop'\"")


def unchanged(path, query):
    """파일의 쿼리(주석 줄·끝 세미콜론 제외)가 처음 준 것과 글자까지 같은지."""
    return f"[ \"$(printf '%s' \"{body_of(path)}\" | md5sum | cut -c1-32)\" = {hashlib.md5(query.encode()).hexdigest()} ]"


def idx_same(name):
    return f"[ \"$({COLS})\" = \"$(cat /var/lib/etude-tune/{name})\" ]"


BASE1 = SHOP + "CREATE INDEX ix_cust ON orders (cust_id); " + ANALYZED('orders', 'customers')
BASE2 = SHOP + "CREATE INDEX ix_cust ON orders (cust_id); CREATE INDEX ix_region ON customers (region); " + ANALYZED('orders', 'customers')
BASE3 = SHOP + "CREATE INDEX ix_cust ON orders (cust_id); CREATE INDEX ix_region_grade ON customers (region, grade); " + ANALYZED('orders', 'customers')
Q1 = ("SELECT c.id, t.total FROM customers c JOIN (SELECT cust_id, SUM(amount) total FROM orders GROUP BY cust_id) t ON t.cust_id = c.id "
      "WHERE c.region = 'r3' AND c.grade = 'G' ORDER BY c.id")
Q2 = ("SELECT c.id, c.name FROM customers c WHERE c.region = 'r3' "
      "AND (SELECT COUNT(*) FROM orders o WHERE o.cust_id = c.id AND o.amount > 1000) > 0 ORDER BY c.id")
Q3 = ("SELECT c.id, c.name, (SELECT COUNT(*) FROM orders o WHERE o.cust_id = c.id) cnt, (SELECT SUM(amount) FROM orders o WHERE o.cust_id = c.id) total, "
      "(SELECT MAX(created_at) FROM orders o WHERE o.cust_id = c.id) last_at FROM customers c WHERE c.region = 'r3' AND c.grade = 'G' ORDER BY c.id")
HANDLER = "SHOW SESSION STATUS LIKE 'Handler_read%';"

b = SetBuilder(1631, '서브쿼리 실습 3: 파생 표를 고객마다 나눠 계산하게, COUNT(*) > 0 을 EXISTS 로, 같은 행을 읽는 스칼라 서브쿼리 묶기',
               '고객 5만 명·주문 50만 건에서 서브쿼리 세 개를 고칩니다. 전체 고객을 집계한 파생 표가 1천여 명 몫만 쓰이는 쿼리를 고객마다 나눠 계산(LATERAL DERIVED)하게 만들고, '
               '"하나라도 있는지"를 다 세서 확인하는 쿼리를 첫 행에서 멈추게 하고, 같은 고객의 주문을 세 번 따로 읽는 스칼라 서브쿼리를 한 번의 조인으로 묶습니다.',
               'linux-db', 'SQL 튜닝', 174, 40, '🪆',
               [{"title": "Split Materialized (LATERAL DERIVED)", "url": "https://mariadb.com/kb/en/lateral-derived-optimization/"},
                {"title": "Semi-join 최적화 (FirstMatch)", "url": "https://mariadb.com/kb/en/firstmatch-strategy/"},
                {"title": "EXPLAIN", "url": "https://mariadb.com/kb/en/explain/"}], 1631)
b.use_case = '보고서·화면 쿼리의 서브쿼리가 필요한 몇 명 몫이 아니라 전체를 계산하거나, 같은 표를 여러 번 읽을 때'

b.nt('전체를 집계하는 파생 표',
     '`~/tune/q1.sql` 은 r3 지역 G 등급 고객 1천여 명의 주문 금액 합을 구합니다. 집계는 파생 표(FROM 안의 서브쿼리)에서 합니다.\n\n'
     f'```sql\n{Q1};\n```\n\n'
     '`orders` 에는 `ix_cust (cust_id)` 가 있지만, 파생 표가 고객 5만 명 몫을 모두 집계한 뒤에야 1천여 명을 골라냅니다.\n\n'
     '**쿼리는 그대로 두고** 인덱스를 만들어, 파생 표를 고른 고객마다 나눠 계산하고(EXPLAIN 의 select_type `LATERAL DERIVED`) 실제로 읽는 행(Handler_read 합)이 **2만 미만**이 되게 하세요.',
     'MariaDB 는 바깥에서 고른 고객이 적다고 판단하면 파생 표를 "그 고객 것만" 계산하는 계획을 고를 수 있습니다. 그 판단은 바깥 표(customers)를 조건으로 얼마나 좁힐 수 있는지에 달려 있습니다. 지금 customers 를 어떻게 읽는지 EXPLAIN 으로 보세요.',
     f"cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q1.sql)\"   # c 를 5만 행 훑음, DERIVED orders ALL\n"
     "mariadb shop -e \"CREATE INDEX ix_region_grade ON customers (region, grade)\"\n"
     f"mariadb shop -e \"EXPLAIN $(cat q1.sql)\"   # c ref ix_region_grade 1천여 행, LATERAL DERIVED orders ref ix_cust\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q1.sql) {HANDLER}\"   # 1만 3천여",
     SETUP(BASE1, save_ref('q1', Q1)) + '; ' + put('/root/tune/q1.sql', Q1 + ';\n'),
     [chk('q1.sql 의 쿼리를 바꾸지 않았다', unchanged('/root/tune/q1.sql', Q1)),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q1.sql', 'q1')),
      chk('파생 표를 고객마다 나눠 계산한다(LATERAL DERIVED)', plan_has('/root/tune/q1.sql', '$2=="LATERAL DERIVED"')),
      chk('실제로 읽은 행이 2만 미만이다', reads_below('/root/tune/q1.sql', 20000))])

b.nt('하나라도 있는지를 다 세서 확인',
     f'`~/tune/q2.sql` 은 r3 지역에서 1000원이 넘는 주문이 **하나라도 있는** 고객을 찾습니다.\n\n```sql\n{Q2};\n```\n\n'
     '`customers` 에는 `ix_region`, `orders` 에는 `ix_cust` 가 있습니다.\n\n'
     '`~/tune/q2.sql` 을 **같은 결과**를 내면서 실제로 읽는 행이 **1만 미만**이 되게 고치세요. 인덱스는 바꾸지 않습니다.',
     '고객마다 조건에 맞는 주문을 끝까지 다 세야 0 보다 큰지 알 수 있을까요? "있는지"만 물으면 첫 행을 찾는 순간 답이 나옵니다.',
     f"cd ~/tune\nmariadb shop -e \"FLUSH STATUS; $(cat q2.sql) {HANDLER}\"   # 3만 5천여: 고객마다 주문 10건을 모두 센다\n"
     "cat > q2.sql <<'EOF'\nSELECT c.id, c.name FROM customers c WHERE c.region = 'r3'\n"
     "AND EXISTS (SELECT 1 FROM orders o WHERE o.cust_id = c.id AND o.amount > 1000) ORDER BY c.id;\nEOF\n"
     f"mariadb shop -e \"EXPLAIN $(cat q2.sql)\"   # o ... FirstMatch(c): 첫 행에서 다음 고객으로\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q2.sql) {HANDLER}\"   # 6천여",
     SETUP(BASE2, save_ref('q2', Q2) + f"; {COLS} > /var/lib/etude-tune/idx") + '; ' + put('/root/tune/q2.sql', Q2 + ';\n'),
     [chk('q2.sql 이 SELECT 한 문장이다', one_select('/root/tune/q2.sql')),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q2.sql', 'q2')),
      chk('인덱스를 바꾸지 않았다', idx_same('idx')),
      chk('실제로 읽은 행이 1만 미만이다', reads_below('/root/tune/q2.sql', 10000))])

b.nt('같은 주문을 세 번 읽는 스칼라 서브쿼리',
     f'`~/tune/q3.sql` 은 r3 지역 G 등급 고객마다 주문 수·금액 합·마지막 주문 시각을 보여 줍니다.\n\n```sql\n{Q3};\n```\n\n'
     'SELECT 목록의 서브쿼리 셋이 같은 고객의 주문을 저마다 따로 찾아 읽습니다.\n\n'
     '`~/tune/q3.sql` 을 **같은 결과**를 내면서 실제로 읽는 행이 **2만 6천 미만**이 되게 고치세요. 인덱스는 바꾸지 않습니다.',
     '고객마다 주문을 한 번만 읽고 세 값을 함께 구할 수 있습니다. 모든 고객에게 주문이 있으니 조인해도 빠지는 고객은 없습니다(주문이 없는 고객이 있다면 LEFT JOIN 으로 써야 합니다).',
     f"cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q3.sql)\"   # DEPENDENT SUBQUERY 셋\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q3.sql) {HANDLER}\"   # 3만 4천여\n"
     "cat > q3.sql <<'EOF'\nSELECT c.id, c.name, COUNT(*) cnt, SUM(o.amount) total, MAX(o.created_at) last_at\n"
     "FROM customers c JOIN orders o ON o.cust_id = c.id\nWHERE c.region = 'r3' AND c.grade = 'G' GROUP BY c.id, c.name ORDER BY c.id;\nEOF\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q3.sql) {HANDLER}\"   # 2만 3천여",
     SETUP(BASE3, save_ref('q3', Q3) + f"; {COLS} > /var/lib/etude-tune/idx") + '; ' + put('/root/tune/q3.sql', Q3 + ';\n'),
     [chk('q3.sql 이 SELECT 한 문장이다', one_select('/root/tune/q3.sql')),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q3.sql', 'q3')),
      chk('인덱스를 바꾸지 않았다', idx_same('idx')),
      chk('실제로 읽은 행이 2만 6천 미만이다', reads_below('/root/tune/q3.sql', 26000))])

b.choice('LATERAL DERIVED 가 고르는 때',
         '문제 1 에서 customers 에 (region, grade) 인덱스를 만들자, 쿼리는 그대로인데 파생 표가 LATERAL DERIVED 로 바뀌었습니다. 까닭으로 맞는 것은?',
         '파생 표를 고객마다 나눠 계산하는 비용은 바깥에서 몇 명을 고르느냐에 따라 달라집니다.',
         ['바깥에서 고를 고객이 1천여 명으로 줄어든다고 보고, 그 고객 몫만 계산하는 쪽을 골랐다',
          '인덱스를 만들면 서버 설정이 바뀌어, 파생 표를 늘 고객마다 나눠 계산하게 된다',
          'region 과 grade 가 파생 표 안으로 그대로 옮겨져 orders 에서 직접 걸러졌다',
          '새 인덱스 덕분에 파생 표의 GROUP BY 가 customers 의 인덱스 순서를 따르게 됐다'],
         0,
         'LATERAL DERIVED(split materialization)는 바깥 표에서 고른 행마다 파생 표를 그 키(cust_id) 몫만 계산하는 방식입니다. 바깥 행이 많으면 전체를 한 번 집계하는 편이 싸므로, 옵티마이저는 바깥에서 고를 행 수를 보고 정합니다. '
         '인덱스가 없을 때는 customers 5만 행을 다 훑어야 했으니 고객마다 계산할 이득이 없었고, (region, grade) 로 1천여 명만 고를 수 있게 되자 바뀌었습니다. 설정이 바뀐 것이 아니고, region·grade 는 orders 에 없는 열이라 파생 표 안으로 옮길 수 없습니다. '
         '고객마다 계산하려면 orders 쪽에도 cust_id 인덱스가 있어야 합니다. Oracle 에서는 같은 생각이 조인 조건 밀어 넣기(JPPD, PUSH_PRED)로 나타납니다.')

b.fill('있는지만 묻는 조건',
       '`orders` 에 금액이 1000 을 넘는 주문이 하나라도 있는 고객만 고르는 조건입니다. 첫 행을 찾으면 멈출 수 있게 빈칸을 채우세요.',
       '개수를 세지 않고 "있는지"만 묻는 키워드입니다.',
       'WHERE {0} (SELECT 1 FROM orders o WHERE o.cust_id = c.id AND o.amount > 1000)',
       ['EXISTS', 'COUNT', 'ANY', 'ALL', 'IN', 'SOME'], [0],
       '`EXISTS (서브쿼리)` 는 서브쿼리가 행을 하나라도 돌려주면 참이라, 옵티마이저가 첫 행에서 멈출 수 있습니다(세미조인의 FirstMatch). `COUNT(*) > 0` 은 뜻은 같아도 모든 행을 세야 결과가 나옵니다. '
       'ANY·SOME·ALL 은 값과 비교할 때 쓰는 말이고, IN 은 `c.id IN (SELECT o.cust_id ...)` 처럼 비교할 열을 함께 적어야 합니다. Oracle 에서도 같은 이유로 존재 확인은 EXISTS 나 ROWNUM = 1 로 씁니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    2: '''mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q2.sql) SHOW SESSION STATUS LIKE 'Handler_read%';"   # 3만 5천여: 고객마다 주문 10건을 모두 센다

# COUNT(*) > 0 을 EXISTS 로 바꾼다. 맞는 주문을 하나 찾으면 바로 멈춘다
```edit /root/tune/q2.sql
-SELECT c.id, c.name FROM customers c WHERE c.region = 'r3' AND (SELECT COUNT(*) FROM orders o WHERE o.cust_id = c.id AND o.amount > 1000) > 0 ORDER BY c.id;
+SELECT c.id, c.name FROM customers c WHERE c.region = 'r3'
+AND EXISTS (SELECT 1 FROM orders o WHERE o.cust_id = c.id AND o.amount > 1000) ORDER BY c.id;
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q2.sql)"   # o ... FirstMatch(c): 첫 행에서 다음 고객으로
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q2.sql) SHOW SESSION STATUS LIKE 'Handler_read%';"   # 6천여''',
    3: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q3.sql)"   # DEPENDENT SUBQUERY 셋
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q3.sql) SHOW SESSION STATUS LIKE 'Handler_read%';"   # 3만 4천여

# 서브쿼리 셋을 조인 한 번과 GROUP BY 로 합친다
```edit /root/tune/q3.sql
-SELECT c.id, c.name, (SELECT COUNT(*) FROM orders o WHERE o.cust_id = c.id) cnt, (SELECT SUM(amount) FROM orders o WHERE o.cust_id = c.id) total, (SELECT MAX(created_at) FROM orders o WHERE o.cust_id = c.id) last_at FROM customers c WHERE c.region = 'r3' AND c.grade = 'G' ORDER BY c.id;
+SELECT c.id, c.name, COUNT(*) cnt, SUM(o.amount) total, MAX(o.created_at) last_at
+FROM customers c JOIN orders o ON o.cust_id = c.id
+WHERE c.region = 'r3' AND c.grade = 'G' GROUP BY c.id, c.name ORDER BY c.id;
```

mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q3.sql) SHOW SESSION STATUS LIKE 'Handler_read%';"   # 2만 3천여''',
})

if __name__ == '__main__':
    preview(b)
