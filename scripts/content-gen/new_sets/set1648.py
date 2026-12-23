import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import (SETUP, ANALYZED, put, save_ref, same_result, same_swapped, reads_below, no_new_tables,
                      dml_ref, dml_same, dml_reads_below)
# 세트 1648: 튜닝 종합 사례 10 (SQL 튜닝 단원 178, 1647 뒤. 실습 비율 보강 두 번째 바퀴). docs/specs/spec_sql_tuning_category.md
# 화면·배치 넷: 일별 누적 매출, 분기 열을 행으로 펼친 매출 목록, 주문 시점의 가격(선분 이력), 회원 등급 일괄 갱신.
# 겹침 확인: 1631 은 스칼라 서브쿼리 여러 개가 같은 표를 다시 읽는 것, 여기서는 행마다 앞의 모든 행을 다시 더하는 상관 서브쿼리(삼각 조인)를 분석 함수로 바꾼다.
# 1643 의 IP 대역은 상한·하한 없는 범위 조인에 하한을 더하는 것, 여기서는 이력의 최신 쪽부터 한 행만 읽는 것(ORDER BY ... DESC LIMIT 1)이다.
# 1611·1639 의 DML 은 IN 서브쿼리 조인·지우기 순서이고, 여기서는 같은 표를 여러 번 훑는 UPDATE 묶음을 한 번 훑기로 합친다. 열을 행으로 펼치는 복제 표(cross join) 실습은 없다.
# 표 만들기는 shop 데이터베이스만 새로 만들고 주문 표(sqlt_lab.SHOP)는 쓰지 않는다.
# etude-linux-db(MariaDB 10.6.23)에서 잰 값(2026-12-18):
#  1 daily 4000 일, d >= '2026-10-01'(74 행)의 누적을 상관 서브쿼리로 → 296223 / SUM() OVER (ORDER BY d) 를 파생 표 안에서 계산하고 바깥에서 거름 → 36075. 한도 50000.
#    날짜를 '2026-11-15' 로 바꿔 한 번 더 돌린다(앞쪽 합을 숫자로 적어 넣는 길을 막음)
#  2 qsales 10만 매장 × 분기 열 4 개, UNION ALL 네 가지(표를 네 번 읽음) → 410211 / 4행 표와 CROSS JOIN 해 한 번 읽음 → 110213. 한도 200000
#  3 price_hist 1000 품목 × 300 버전(PK item_id, valid_from), 주문 2000 줄의 주문일 가격을 BETWEEN 조인 → 품목마다 지난 버전을 다 훑음 604001
#    / 주문일 이전 버전 중 최신 하나(ORDER BY valid_from DESC LIMIT 1) → 15894. 한도 30000. (item_id, valid_to) 인덱스는 이 조인에서 고르지 않음
#  4 members 20만(points NULL 1만), 등급 UPDATE 세 문장이 표를 세 번 훑음 60만 / CASE 한 문장 → 200001. 한도 300000.
#    ELSE 'BASIC' 으로 쓰면 points 가 NULL 인 1만 명이 NEW 에서 BASIC 으로 바뀌어 결과가 달라진다

HANDLER = "SHOW SESSION STATUS LIKE 'Handler_read%';"
DB = "DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop; "

# 1 누적 매출
DAILY = ("CREATE TABLE daily (d DATE PRIMARY KEY, sales BIGINT NOT NULL) ENGINE=InnoDB STATS_SAMPLE_PAGES=200; "
         "INSERT INTO daily SELECT '2016-01-01' + INTERVAL seq DAY, (seq * 7919) % 100000 FROM seq_0_to_3999; ")
D1, D1B = '2026-10-01', '2026-11-15'
CUM = "SELECT d1.d, d1.sales, (SELECT SUM(d2.sales) FROM daily d2 WHERE d2.d <= d1.d) AS cum FROM daily d1 WHERE d1.d >= '{0}' ORDER BY d1.d"
Q1, Q1B = CUM.format(D1), CUM.format(D1B)
BASE1 = DB + DAILY + ANALYZED('daily')

# 2 분기 열 펼치기
QS = ("CREATE TABLE qsales (shop_id INT PRIMARY KEY, q1 INT NOT NULL, q2 INT NOT NULL, q3 INT NOT NULL, q4 INT NOT NULL) ENGINE=InnoDB STATS_SAMPLE_PAGES=200; "
      "INSERT INTO qsales SELECT seq, seq % 1000, seq % 997, seq % 991, seq % 983 FROM seq_1_to_100000; ")
Q2 = ("SELECT * FROM (SELECT shop_id, 1 AS qtr, q1 AS amount FROM qsales WHERE q1 >= 980 UNION ALL SELECT shop_id, 2, q2 FROM qsales WHERE q2 >= 980 "
      "UNION ALL SELECT shop_id, 3, q3 FROM qsales WHERE q3 >= 980 UNION ALL SELECT shop_id, 4, q4 FROM qsales WHERE q4 >= 980) t ORDER BY shop_id, qtr")
BASE2 = DB + QS + ANALYZED('qsales')

# 3 선분 이력
PRICE = ("CREATE TABLE price_hist (item_id INT NOT NULL, valid_from DATE NOT NULL, valid_to DATE NOT NULL, price INT NOT NULL, PRIMARY KEY (item_id, valid_from)) "
         "ENGINE=InnoDB STATS_SAMPLE_PAGES=200; "
         "INSERT INTO price_hist SELECT i.seq, '2026-01-01' + INTERVAL v.seq DAY, IF(v.seq = 299, '9999-12-31', '2026-01-01' + INTERVAL v.seq DAY), "
         "1000 + (i.seq * 31 + v.seq * 7) % 500 FROM seq_1_to_1000 i, seq_0_to_299 v; "
         "CREATE TABLE order_lines (id INT PRIMARY KEY, item_id INT NOT NULL, ordered_at DATE NOT NULL) ENGINE=InnoDB STATS_SAMPLE_PAGES=200; "
         "INSERT INTO order_lines SELECT seq, 1 + seq * 7 % 1000, '2026-10-01' + INTERVAL (seq % 60) DAY FROM seq_1_to_2000; ")
Q3 = ("SELECT l.id, l.item_id, p.price FROM order_lines l JOIN price_hist p ON p.item_id = l.item_id AND l.ordered_at BETWEEN p.valid_from AND p.valid_to "
      "ORDER BY l.id")
BASE3 = DB + PRICE + ANALYZED('price_hist', 'order_lines')

# 4 등급 일괄 갱신
MEMBERS = ("CREATE TABLE members (id INT PRIMARY KEY, points INT NULL, tier VARCHAR(5) NOT NULL DEFAULT 'NEW') ENGINE=InnoDB STATS_SAMPLE_PAGES=200; "
           "INSERT INTO members (id, points) SELECT seq, IF(seq % 20 = 0, NULL, (seq * 7919) % 10000) FROM seq_1_to_200000; ")
U4 = ("UPDATE members SET tier = 'VIP' WHERE points >= 9000;\n"
      "UPDATE members SET tier = 'GOLD' WHERE points >= 5000 AND points < 9000;\n"
      "UPDATE members SET tier = 'BASIC' WHERE points < 5000;\n")
REF4 = "UPDATE members SET tier = CASE WHEN points >= 9000 THEN 'VIP' WHEN points >= 5000 THEN 'GOLD' WHEN points < 5000 THEN 'BASIC' ELSE tier END"
PROBE4 = 'SELECT tier, COUNT(*), SUM(id) FROM members GROUP BY tier ORDER BY tier'
BASE4 = DB + MEMBERS + ANALYZED('members')

b = SetBuilder(1648, '튜닝 종합 사례 10: 누적 매출, 열을 행으로, 주문 시점 가격, 등급 일괄 갱신',
               '화면과 배치 넷이 같은 행을 몇 번이고 다시 읽는 까닭을 찾습니다. 날마다 앞의 모든 날을 다시 더하는 누적 매출, 같은 표를 네 번 읽어 분기 열을 행으로 펼치는 목록, '
               '가격 이력을 처음부터 훑는 주문 시점 가격 조회, 표를 세 번 훑는 등급 갱신 배치입니다.',
               'linux-db', 'SQL 튜닝', 178, 100, '📈',
               [{"title": "Window Functions", "url": "https://mariadb.com/kb/en/window-functions/"},
                {"title": "SUM (window function)", "url": "https://mariadb.com/kb/en/sum/"},
                {"title": "CASE OPERATOR", "url": "https://mariadb.com/kb/en/case-operator/"},
                {"title": "Sequence Storage Engine", "url": "https://mariadb.com/kb/en/sequence-storage-engine/"}], 1648)
b.use_case = '누적·펼치기·이력 조회·일괄 갱신처럼 같은 행을 여러 번 다시 읽는 쿼리와 배치를 고칠 때'

b.nt('날마다 처음부터 다시 더하는 누적 매출',
     '매출 대시보드는 10월 1일부터 날짜별 매출과 "지금까지 누적" 을 보여 줍니다. 일별 표 `daily` 에는 2016년부터 4000일치가 있습니다. `~/tune/q1.sql` 은 결과가 74 줄인데 30만 행 가까이 읽습니다.\n\n'
     f'```sql\n{Q1};\n```\n\n'
     '같은 결과를 내는 SELECT 한 문장으로 고쳐 실제로 읽은 행이 **5만 미만**이 되게 하세요. 시작 날짜는 화면에서 고르니 **`\'2026-10-01\'` 글자는 쿼리에 그대로** 두세요. '
     '채점은 이 날짜를 다른 날로 바꿔서도 한 번 더 돌려 봅니다. 새 표는 만들지 않습니다.',
     '74 줄마다 서브쿼리가 2016년부터 그날까지를 다시 더합니다(삼각형 모양으로 늘어나는 읽기). 앞 행의 누적에 오늘 값만 더하면 되는 계산은 분석 함수가 한 번 훑으며 해 줍니다. '
     '그런데 누적은 2016년부터여야 합니다. 거르는 조건을 어디에 둘지 생각해 보세요.',
     "cd ~/tune\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q1.sql) {HANDLER}\" | tail -7   # 30만 가까이\n"
     "cat > q1.sql <<'EOF'\nSELECT d, sales, cum FROM (\n  SELECT d, sales, SUM(sales) OVER (ORDER BY d) AS cum FROM daily\n) t\n"
     f"WHERE d >= '{D1}'\nORDER BY d;\nEOF\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q1.sql) {HANDLER}\" | tail -7   # 3만 6천 남짓\n\n"
     "# 거르는 조건을 파생 표 안(SUM OVER 와 같은 층)에 두면 10월 1일부터 다시 더해 누적이 틀린다. 분석 함수는 WHERE 뒤에 계산되기 때문이다.\n"
     "# 바깥 조건은 PARTITION BY 열이 아니라서 안으로 밀려 들어가지 않는다. 그래서 4000 행을 한 번 훑고 74 행만 남긴다.\n"
     "# 날짜 범위가 아주 길면 (앞쪽 합을 구하는 SUM 한 번) + (범위 안의 SUM OVER) 로 나눌 수도 있다.",
     SETUP(BASE1, save_ref('q1', Q1) + '; ' + save_ref('q1b', Q1B)) + '; ' + put('/root/tune/q1.sql', Q1 + ';\n'),
     [chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q1.sql', 'q1')),
      chk('시작 날짜를 바꿔도 그날부터의 누적이 맞게 나온다', same_swapped('/root/tune/q1.sql', 'q1b', [(D1, D1B)])),
      chk('새 표를 만들지 않았다', no_new_tables()),
      chk('실제로 읽은 행이 5만 미만이다', reads_below('/root/tune/q1.sql', 50000))])

b.nt('분기 열을 행으로 펼치는 목록',
     '매장 분기 매출 표 `qsales` 는 한 행에 `q1`~`q4` 네 열을 둡니다. 화면은 "분기 매출 980 이상" 인 (매장, 분기)를 한 줄씩 보여 줍니다. '
     '`~/tune/q2.sql` 은 분기마다 표를 한 번씩, 모두 네 번 읽습니다.\n\n'
     f'```sql\n{Q2};\n```\n\n'
     '같은 결과를 내는 SELECT 한 문장으로 고쳐 실제로 읽은 행이 **20만 미만**이 되게 하세요. 새 표는 만들지 않습니다.',
     '네 열을 네 행으로 바꾸려고 표를 네 번 읽을 필요는 없습니다. 한 행을 네 번 복사해 각 복사본에서 다른 열을 꺼내면 됩니다. '
     '1~4 네 행만 든 작은 표와 조건 없이 조인(CROSS JOIN)하면 행이 네 배가 됩니다. MariaDB 에는 `seq_1_to_4` 같은 수열 표가 기본으로 있습니다.',
     "cd ~/tune\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q2.sql) {HANDLER}\" | tail -7   # 41만\n"
     "mariadb shop -e \"SELECT * FROM seq_1_to_4\"   # 1 2 3 4\n"
     "cat > q2.sql <<'EOF'\nSELECT * FROM (\n  SELECT s.shop_id, n.seq AS qtr, ELT(n.seq, s.q1, s.q2, s.q3, s.q4) AS amount\n"
     "  FROM qsales s CROSS JOIN seq_1_to_4 n\n) t\nWHERE amount >= 980\nORDER BY shop_id, qtr;\nEOF\n"
     f"mariadb shop -e \"EXPLAIN $(cat q2.sql)\"   # qsales 는 한 번 ALL, n 은 조인 버퍼\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q2.sql) {HANDLER}\" | tail -7   # 11만\n\n"
     "# 이렇게 작은 표와 조인해 행을 불리는 방법을 복제 표(copy table) 기법이라 한다. ELT(n, ...) 대신 CASE n.seq WHEN 1 THEN q1 ... 도 된다.\n"
     "# 수열 표 대신 (SELECT 1 AS n UNION ALL SELECT 2 ...) 파생 표를 써도 같다.",
     SETUP(BASE2, save_ref('q2', Q2)) + '; ' + put('/root/tune/q2.sql', Q2 + ';\n'),
     [chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q2.sql', 'q2')),
      chk('새 표를 만들지 않았다', no_new_tables()),
      chk('실제로 읽은 행이 20만 미만이다', reads_below('/root/tune/q2.sql', 200000))])

b.nt('주문한 날의 가격: 이력을 처음부터 훑는 조인',
     '가격 이력 `price_hist` 는 품목마다 바뀐 날(valid_from)부터 다음 변경 전날(valid_to)까지 한 행씩, 품목당 300 버전이 있습니다. 지금 가격의 valid_to 는 9999-12-31 입니다. '
     '최근 주문 2000 줄의 주문일 가격을 찾는 `~/tune/q3.sql` 이 60만 행을 읽습니다.\n\n'
     f'```sql\n{Q3};\n```\n\n'
     '기간은 품목마다 빈틈 없이 이어져 있습니다. 같은 결과를 내는 SELECT 한 문장으로 고쳐(인덱스를 만들어도 됨) 실제로 읽은 행이 **3만 미만**이 되게 하세요. 새 표는 만들지 않습니다.',
     'PK 는 (item_id, valid_from) 입니다. `valid_from <= 주문일` 은 그 품목의 첫 버전부터 주문일까지 범위라서, 최근 주문이면 거의 모든 버전을 지납니다. '
     '기간이 빈틈 없이 이어져 있다면 "주문일 이전에 시작한 버전 가운데 가장 늦은 것 하나" 가 답입니다. 인덱스를 거꾸로 읽으면 첫 행이 그것입니다.',
     "cd ~/tune\n"
     f"mariadb shop -e \"EXPLAIN $(cat q3.sql)\"   # p: ref PRIMARY, rows 151, Using where\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q3.sql) {HANDLER}\" | tail -7   # 60만\n"
     "cat > q3.sql <<'EOF'\nSELECT l.id, l.item_id,\n"
     "       (SELECT p.price FROM price_hist p\n         WHERE p.item_id = l.item_id AND p.valid_from <= l.ordered_at\n"
     "         ORDER BY p.valid_from DESC LIMIT 1) AS price\nFROM order_lines l\nORDER BY l.id;\nEOF\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q3.sql) {HANDLER}\" | tail -7   # 1만 6천 남짓\n\n"
     "# 선분 이력은 최근 시점을 묻는 일이 많다. 최근 쪽에서 한 행만 읽으면 버전이 아무리 쌓여도 읽기가 늘지 않는다.\n"
     "# 기간에 빈틈이 있을 수 있다면 고른 행의 valid_to >= 주문일 도 확인해야 한다. (item_id, valid_to) 인덱스는 이 버전의 옵티마이저가 조인에서 고르지 않았다. EXPLAIN 으로 확인한다.",
     SETUP(BASE3, save_ref('q3', Q3)) + '; ' + put('/root/tune/q3.sql', Q3 + ';\n'),
     [chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q3.sql', 'q3')),
      chk('새 표를 만들지 않았다', no_new_tables()),
      chk('실제로 읽은 행이 3만 미만이다', reads_below('/root/tune/q3.sql', 30000))])

b.nt('표를 세 번 훑는 등급 갱신 배치',
     '밤 배치 `~/tune/q4.sql` 이 회원 20만 명의 등급을 포인트로 다시 매깁니다. 문장 셋이 각각 표 전체를 훑습니다. 포인트가 아직 없는(NULL) 신규 회원은 등급이 `NEW` 로 남아야 합니다.\n\n'
     f'```sql\n{U4}```\n\n'
     '같은 결과(등급별 회원)를 내는 **UPDATE 한 문장**으로 바꿔 실제로 읽은 행이 **30만 미만**이 되게 하세요. 채점은 문장을 트랜잭션 안에서 실행해 보고 되돌립니다.',
     '세 문장은 바꾸는 행이 서로 겹치지 않습니다. 한 번 훑으며 행마다 어느 등급인지 고르는 식이 있으면 됩니다. 어느 조건에도 맞지 않는 행이 어떻게 되는지 확인하세요.',
     "cd ~/tune\n"
     "cat > q4.sql <<'EOF'\nUPDATE members SET tier = CASE\n    WHEN points >= 9000 THEN 'VIP'\n    WHEN points >= 5000 THEN 'GOLD'\n"
     "    WHEN points < 5000 THEN 'BASIC'\n    ELSE tier\n  END;\nEOF\n"
     f"mariadb shop -e \"FLUSH STATUS; START TRANSACTION; $(cat q4.sql) {HANDLER} ROLLBACK;\" | tail -7   # 20만\n\n"
     "# ELSE 'BASIC' 으로 쓰면 points 가 NULL 인 회원(NULL 과의 비교는 참도 거짓도 아님)이 BASIC 으로 바뀐다. ELSE tier 로 그대로 두거나 WHERE points IS NOT NULL 을 붙인다.\n"
     "# 한 번 훑기로 합치는 것은 배치 튜닝의 기본이다. 다만 한 문장이 바꾸는 행이 많으면 잠금과 되돌림 기록도 커지니, 아주 큰 표는 PK 구간으로 나눠 같은 문장을 돌린다.",
     SETUP(BASE4, dml_ref(REF4, PROBE4, 'q4')) + '; ' + put('/root/tune/q4.sql', U4),
     [chk('같은 회원이 같은 등급이 된다', dml_same('/root/tune/q4.sql', PROBE4, 'q4')),
      chk('실제로 읽은 행이 30만 미만이다', dml_reads_below('/root/tune/q4.sql', 300000))])

b.choice('누적 합의 거르는 조건 위치',
         '`SELECT d, SUM(sales) OVER (ORDER BY d) AS cum FROM daily WHERE d >= \'2026-10-01\'` 로 10월부터의 누적을 구했더니 값이 작았습니다. 까닭은?',
         'WHERE 와 분석 함수 중 무엇이 먼저 계산되는지 생각해 보세요.',
         ['WHERE 로 거른 행만 더해 9월이 빠졌다',
          'ORDER BY d 가 없으면 SUM OVER 가 날짜 순으로 더하지 않는다',
          'BIGINT 합이 넘쳐 작은 값으로 돌아갔다',
          'SUM OVER 는 기본으로 앞뒤 한 행씩만 더하는 창을 쓴다'],
         0,
         '분석 함수는 WHERE 로 거른 뒤의 행에 계산됩니다. 그래서 10월 1일부터 다시 더해 9월까지의 매출이 빠집니다. 전체에 대해 SUM OVER 를 구하는 파생 표를 만들고 바깥에서 거릅니다. '
         'ORDER BY 가 있는 SUM OVER 의 기본 창은 처음부터 지금 행까지이고, BIGINT 는 이 정도 합으로 넘치지 않습니다.')

b.fill('열을 행으로: 복제 표',
       '한 행에 `q1`~`q4` 가 있는 `qsales` 를 표를 한 번만 읽어 (매장, 분기, 금액) 행으로 펼치는 쿼리를 완성하세요.',
       '1~4 수열 표와 조건 없이 조인하고, 번호로 열을 고릅니다.',
       "SELECT s.shop_id, n.seq AS qtr,\n       {0}(n.seq, s.q1, s.q2, s.q3, s.q4) AS amount\nFROM qsales s {1} seq_1_to_4 n;",
       ['ELT', 'CROSS JOIN', 'FIELD', 'LEFT JOIN'], [0, 1],
       '`CROSS JOIN seq_1_to_4` 는 매장 한 행을 네 행으로 복제하고, `ELT(n, a, b, c, d)` 는 n 번째 값을 돌려줍니다. 그래서 표를 한 번만 읽고 네 분기를 행으로 펼칩니다. '
       '`FIELD` 는 반대로 값이 목록의 몇 번째인지 돌려줍니다. `LEFT JOIN` 은 ON(또는 USING) 조건이 있어야 해서 이 문장은 문법 오류가 납니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q1.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 30만 가까이

# SUM() OVER (ORDER BY d) 는 한 번 훑으며 누적을 만든다. 날짜 조건은 누적을 다 만든 뒤 바깥에서 건다
```edit /root/tune/q1.sql
-SELECT d1.d, d1.sales, (SELECT SUM(d2.sales) FROM daily d2 WHERE d2.d <= d1.d) AS cum FROM daily d1 WHERE d1.d >= '2026-10-01' ORDER BY d1.d;
+SELECT d, sales, cum FROM (
+  SELECT d, sales, SUM(sales) OVER (ORDER BY d) AS cum FROM daily
+) t
+WHERE d >= '2026-10-01'
+ORDER BY d;
```

mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q1.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 3만 6천 남짓

# 거르는 조건을 파생 표 안(SUM OVER 와 같은 층)에 두면 10월 1일부터 다시 더해 누적이 틀린다. 분석 함수는 WHERE 뒤에 계산되기 때문이다.
# 바깥 조건은 PARTITION BY 열이 아니라서 안으로 밀려 들어가지 않는다. 그래서 4000 행을 한 번 훑고 74 행만 남긴다.
# 날짜 범위가 아주 길면 (앞쪽 합을 구하는 SUM 한 번) + (범위 안의 SUM OVER) 로 나눌 수도 있다.''',
    2: '''mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q2.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 41만
mariadb shop -e "SELECT * FROM seq_1_to_4"   # 1 2 3 4

# 1~4 숫자 표와 조인해 한 행을 네 행으로 늘리고, ELT 로 분기 번호에 맞는 열을 고른다
```edit /root/tune/q2.sql
-SELECT * FROM (SELECT shop_id, 1 AS qtr, q1 AS amount FROM qsales WHERE q1 >= 980 UNION ALL SELECT shop_id, 2, q2 FROM qsales WHERE q2 >= 980 UNION ALL SELECT shop_id, 3, q3 FROM qsales WHERE q3 >= 980 UNION ALL SELECT shop_id, 4, q4 FROM qsales WHERE q4 >= 980) t ORDER BY shop_id, qtr;
+SELECT * FROM (
+  SELECT s.shop_id, n.seq AS qtr, ELT(n.seq, s.q1, s.q2, s.q3, s.q4) AS amount
+  FROM qsales s CROSS JOIN seq_1_to_4 n
+) t
+WHERE amount >= 980
+ORDER BY shop_id, qtr;
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q2.sql)"   # qsales 는 한 번 ALL, n 은 조인 버퍼
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q2.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 11만

# 이렇게 작은 표와 조인해 행을 불리는 방법을 복제 표(copy table) 기법이라 한다. ELT(n, ...) 대신 CASE n.seq WHEN 1 THEN q1 ... 도 된다.
# 수열 표 대신 (SELECT 1 AS n UNION ALL SELECT 2 ...) 파생 표를 써도 같다.''',
    3: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q3.sql)"   # p: ref PRIMARY, rows 151, Using where
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q3.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 60만

# 주문일까지(당일 포함) 시작한 가격 가운데 가장 늦은 것 하나만 찾는다
```edit /root/tune/q3.sql
-SELECT l.id, l.item_id, p.price FROM order_lines l JOIN price_hist p ON p.item_id = l.item_id AND l.ordered_at BETWEEN p.valid_from AND p.valid_to ORDER BY l.id;
+SELECT l.id, l.item_id,
+       (SELECT p.price FROM price_hist p
+         WHERE p.item_id = l.item_id AND p.valid_from <= l.ordered_at
+         ORDER BY p.valid_from DESC LIMIT 1) AS price
+FROM order_lines l
+ORDER BY l.id;
```

mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q3.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 1만 6천 남짓

# 선분 이력은 최근 시점을 묻는 일이 많다. 최근 쪽에서 한 행만 읽으면 버전이 아무리 쌓여도 읽기가 늘지 않는다.
# 기간에 빈틈이 있을 수 있다면 고른 행의 valid_to >= 주문일 도 확인해야 한다. (item_id, valid_to) 인덱스는 이 버전의 옵티마이저가 조인에서 고르지 않았다. EXPLAIN 으로 확인한다.''',
    4: '''# 문장 셋을 CASE 로 합친다. 위에서부터 맞는 줄 하나만 쓰인다
```edit /root/tune/q4.sql
-UPDATE members SET tier = 'VIP' WHERE points >= 9000;
-UPDATE members SET tier = 'GOLD' WHERE points >= 5000 AND points < 9000;
-UPDATE members SET tier = 'BASIC' WHERE points < 5000;
+UPDATE members SET tier = CASE
+    WHEN points >= 9000 THEN 'VIP'
+    WHEN points >= 5000 THEN 'GOLD'
+    WHEN points < 5000 THEN 'BASIC'
+    ELSE tier
+  END;
```

mariadb shop -e "FLUSH STATUS; START TRANSACTION; $(cat ~/tune/q4.sql) SHOW SESSION STATUS LIKE 'Handler_read%'; ROLLBACK;" | tail -7   # 20만

# ELSE 'BASIC' 으로 쓰면 points 가 NULL 인 회원(NULL 과의 비교는 참도 거짓도 아님)이 BASIC 으로 바뀐다. ELSE tier 로 그대로 두거나 WHERE points IS NOT NULL 을 붙인다.
# 한 번 훑기로 합치는 것은 배치 튜닝의 기본이다. 다만 한 문장이 바꾸는 행이 많으면 잠금과 되돌림 기록도 커지니, 아주 큰 표는 PK 구간으로 나눠 같은 문장을 돌린다.''',
})

if __name__ == '__main__':
    preview(b)
