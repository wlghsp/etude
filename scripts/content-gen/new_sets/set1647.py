import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put, save_ref, same_result, same_swapped, reads_below, plan_has
# 세트 1647: 튜닝 종합 사례 9 (SQL 튜닝 단원 178, 1646 뒤. 실습 비율 보강 두 번째 바퀴). docs/specs/spec_sql_tuning_category.md
# 화면 넷: 가까운 매장 5곳, 이 위치의 배달 구역, 재고 이력을 남기는 표의 현재 재고, 보관·운영 표를 합친 뷰로 보는 고객 주문.
# 겹침 확인: 공간 자료는 860(인덱스 종류 보기)·1634(퀴즈 보기)에만 이름이 나오고 실습은 없다. 972 는 시스템 버전 표의 기본(AS OF·이력 보기)이고,
# 여기서는 이력이 쌓여 현재 행 조회가 느려지는 것을 SYSTEM_TIME 파티션으로 나눈다. 1625·1645 의 파티션은 RANGE·HASH 다.
# 1631 은 집계 파생 표, 1640 은 IN(UNION) 이고, 여기서는 UNION ALL 뷰를 조인할 때 조건이 뷰 안으로 들어가지 못하는 경우다.
# 하드코딩 막기: 1·3·4 는 채점이 쿼리 속 좌표·전화번호 글자를 다른 값으로 바꿔 한 번 더 돌리고 그 값의 기준 결과와 대조한다(문제에 밝힘).
# etude-linux-db(MariaDB 10.6.23)에서 잰 값(2026-12-18):
#  1 stores 10만 곳, ORDER BY ST_Distance_Sphere(...) LIMIT 5 → 전체 100001 / (lat, lng) 인덱스 + 위경도 사각형(3 km) → 25. 한도 3000.
#    두 번째 점(128.6014, 35.8714)의 5번째 매장은 1324 m, 첫 점은 1549 m 라 3 km 사각형 안에 든다
#  2 stock 2만 품목, 10번 고쳐 이력 20만 → 현재 재고 집계가 240008 / PARTITION BY SYSTEM_TIME (HISTORY, CURRENT) → 40008. 한도 50000, 이력 22만 그대로
#  3 zones 4만 구역(POLYGON NULL 허용, 인덱스 없음), ST_Contains(...) = 1 → 40001 / NOT NULL + SPATIAL INDEX + "= 1" 뺌 → 2. 한도 100
#    (NULL 허용 열에는 SPATIAL 인덱스를 만들 수 없음 ERROR 1252, "= 1" 이 붙으면 인덱스가 있어도 ALL)
#  4 orders_archive/orders_live(각 25만) UNION ALL 뷰를 customers 와 조인 → 뷰를 통째로 만듦 581862 / 가지마다 조인을 넣은 UNION ALL → 37. 한도 1000.
#    (= (SELECT id FROM customers ...) 로 바꾸면 1098259 로 더 나쁨)

HANDLER = "SHOW SESSION STATUS LIKE 'Handler_read%';"

# 1 가까운 매장
STORES = ("CREATE TABLE stores (id INT PRIMARY KEY, name VARCHAR(30) NOT NULL, lat DOUBLE NOT NULL, lng DOUBLE NOT NULL) ENGINE=InnoDB STATS_SAMPLE_PAGES=200; "
          "INSERT INTO stores SELECT seq, CONCAT('store', seq), 33 + (seq * 7919 % 100000) / 20000, 126 + (seq * 104729 % 100000) / 33333 FROM seq_1_to_100000; ")
P1, P1B = ('126.9780', '37.5665'), ('128.6014', '35.8714')
NEAR = "SELECT id, name, ROUND(ST_Distance_Sphere(POINT(lng, lat), POINT({0}, {1}))) AS dist_m FROM stores ORDER BY dist_m, id LIMIT 5"
Q1, Q1B = NEAR.format(*P1), NEAR.format(*P1B)
BASE1 = SHOP + STORES + ANALYZED('stores')

# 2 이력 표
STOCK = ("CREATE TABLE stock (sku INT PRIMARY KEY, wh CHAR(3) NOT NULL, qty INT NOT NULL) ENGINE=InnoDB STATS_SAMPLE_PAGES=200 WITH SYSTEM VERSIONING; "
         "INSERT INTO stock SELECT seq, ELT(1 + seq % 3, 'ICN', 'PUS', 'GMP'), 100 + seq % 50 FROM seq_1_to_20000; "
         + "UPDATE stock SET qty = qty - 1; " * 10)
Q2 = "SELECT wh, COUNT(*) AS skus, SUM(qty) AS total FROM stock GROUP BY wh ORDER BY wh"
BASE2 = SHOP + STOCK + ANALYZED('stock')
HISTORY_KEPT = "[ \"$(mariadb -N shop -e 'SELECT COUNT(*) FROM stock FOR SYSTEM_TIME ALL' 2>/dev/null)\" = 220000 ]"

# 3 배달 구역
ZONES = ("CREATE TABLE zones (id INT PRIMARY KEY, name VARCHAR(20) NOT NULL, area POLYGON NULL) ENGINE=InnoDB STATS_SAMPLE_PAGES=200; "
         "INSERT INTO zones SELECT seq, CONCAT('z', seq), ST_GeomFromText(CONCAT('POLYGON((', lo, ' ', la, ',', lo + 0.02, ' ', la, ',', lo + 0.02, ' ', la + 0.02, ',', "
         "lo, ' ', la + 0.02, ',', lo, ' ', la, '))')) FROM (SELECT seq, 126 + (seq % 200) * 0.02 AS lo, 33 + FLOOR(seq / 200) * 0.02 AS la FROM seq_0_to_39999) s; ")
P3, P3B = ('127.0123', '35.0057'), ('128.3321', '36.1234')
ZONE = "SELECT id, name FROM zones WHERE ST_Contains(area, POINT({0}, {1})) = 1"
Q3, Q3B = ZONE.format(*P3), ZONE.format(*P3B)
BASE3 = SHOP + ZONES + ANALYZED('zones')

# 4 UNION ALL 뷰
PH, PHB = '01006153063', '01097760055'
SPLIT = ("CREATE INDEX ix_cust ON orders (cust_id); CREATE INDEX ix_phone ON customers (phone); "
         "CREATE TABLE orders_archive LIKE orders; INSERT INTO orders_archive SELECT * FROM orders WHERE id <= 250000; "
         "CREATE TABLE orders_live LIKE orders; INSERT INTO orders_live SELECT * FROM orders WHERE id > 250000; DROP TABLE orders; "
         "CREATE VIEW v_orders_all AS SELECT * FROM orders_archive UNION ALL SELECT * FROM orders_live; ")
VJOIN = "SELECT v.id, v.status, v.amount FROM customers c JOIN v_orders_all v ON v.cust_id = c.id WHERE c.phone = '{0}' ORDER BY v.id"
Q4, Q4B = VJOIN.format(PH), VJOIN.format(PHB)
BASE4 = SHOP + SPLIT + ANALYZED('customers', 'orders_archive', 'orders_live')

b = SetBuilder(1647, '튜닝 종합 사례 9: 가까운 매장, 배달 구역, 이력이 쌓인 재고, UNION ALL 뷰 조인',
               '화면 넷의 쿼리가 결과에 비해 많이 읽는 까닭을 찾습니다. 거리로 정렬해 가까운 매장을 고르는 쿼리, 위치가 든 배달 구역을 찾는 쿼리, '
               '바뀐 이력을 모두 남기는 재고 표의 현재 집계, 보관 표와 운영 표를 합친 뷰를 고객 표와 조인하는 쿼리입니다.',
               'linux-db', 'SQL 튜닝', 178, 90, '🧭',
               [{"title": "ST_Distance_Sphere", "url": "https://mariadb.com/kb/en/st_distance_sphere/"},
                {"title": "SPATIAL INDEX", "url": "https://mariadb.com/kb/en/spatial-index/"},
                {"title": "System-Versioned Tables (Storing the History Separately)", "url": "https://mariadb.com/kb/en/system-versioned-tables/"},
                {"title": "Condition Pushdown into Derived Tables", "url": "https://mariadb.com/kb/en/condition-pushdown-into-derived-tables/"}], 1647)
b.use_case = '위치 검색·이력 표·여러 표를 합친 뷰를 쓰는 화면이 결과에 비해 많이 읽을 때'

b.nt('가까운 매장 5곳',
     '지도 앱의 "가까운 매장" 은 지금 위치(경도 126.9780, 위도 37.5665)에서 가까운 매장 5곳을 보여 줍니다. 매장은 10만 곳이고 `~/tune/q1.sql` 은 모든 매장의 거리를 계산합니다.\n\n'
     f'```sql\n{Q1};\n```\n\n'
     '기획에서 "어느 위치든 **3 km 안에 매장이 5곳 넘게** 있다" 고 확인했습니다. 같은 결과를 내도록 고쳐(인덱스를 만들어도 됨) 실제로 읽은 행이 **3000 미만**이 되게 하세요. '
     '앱이 위치를 넣어 쓰는 문장이니 **좌표 숫자 `126.9780`, `37.5665` 는 쿼리에 그대로** 두세요. 채점은 이 숫자를 다른 위치로 바꿔서도 한 번 더 돌려 봅니다.',
     '거리 식은 열을 감싼 계산이라 어떤 B-tree 인덱스로도 범위를 만들 수 없습니다. 먼저 인덱스로 거를 수 있는 조건을 더해 후보를 줄이세요. '
     '위도 1도는 약 111 km, 이 위도에서 경도 1도는 약 88 km 입니다. 3 km 사각형에 드는 매장만 거리를 계산하면 결과는 같습니다.',
     "cd ~/tune\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q1.sql) {HANDLER}\" | tail -7   # 10만\n"
     "mariadb shop -e \"CREATE INDEX ix_lat_lng ON stores (lat, lng)\"\n"
     "cat > q1.sql <<'EOF'\nSELECT id, name, ROUND(ST_Distance_Sphere(POINT(lng, lat), POINT(126.9780, 37.5665))) AS dist_m\nFROM stores\n"
     "WHERE lat BETWEEN 37.5665 - 0.027 AND 37.5665 + 0.027\n  AND lng BETWEEN 126.9780 - 0.034 AND 126.9780 + 0.034\n"
     "ORDER BY dist_m, id\nLIMIT 5;\nEOF\n# 0.027 = 3 km / 111 km(위도 1도), 0.034 = 3 km / 88 km(이 위도의 경도 1도)\n"
     f"mariadb shop -e \"EXPLAIN $(cat q1.sql)\"   # range ix_lat_lng, Using index condition\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q1.sql) {HANDLER}\" | tail -7   # 수십\n\n"
     "# 사각형은 3 km 원을 다 담으니 원 안의 5곳을 놓치지 않는다. 5곳이 안 나오면 앱이 사각형을 넓혀 다시 묻는다.\n"
     "# (lat, lng) 인덱스는 위도로 범위를 잡고, 경도 조건은 인덱스 단계(ICP)에서 걸러 표를 덜 찾아간다.",
     SETUP(BASE1, save_ref('q1', Q1) + '; ' + save_ref('q1b', Q1B)) + '; ' + put('/root/tune/q1.sql', Q1 + ';\n'),
     [chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q1.sql', 'q1')),
      chk('좌표를 다른 위치로 바꿔도 그 위치의 가까운 5곳이 나온다', same_swapped('/root/tune/q1.sql', 'q1b', list(zip(P1, P1B)))),
      chk('실제로 읽은 행이 3000 미만이다', reads_below('/root/tune/q1.sql', 3000))])

b.nt('이력이 쌓인 재고 표',
     '재고 표 `stock` 은 감사 때문에 바뀐 이력을 모두 남기는 시스템 버전 표입니다. 품목은 2만 개인데 그동안 10번 고쳐서 이력이 20만 줄 쌓였습니다. '
     '창고별 현재 재고 `~/tune/q2.sql` 이 이력까지 다 읽습니다.\n\n'
     f'```sql\n{Q2};\n```\n\n'
     '같은 결과를 내도록 표를 고쳐 실제로 읽은 행이 **5만 미만**이 되게 하세요. 감사용으로 **`FOR SYSTEM_TIME ALL` 로 세는 22만 줄(현재 행 + 이력)은 그대로** 남아야 하고, 쿼리는 `stock` 을 읽어야 합니다.',
     '`SHOW CREATE TABLE stock` 를 보세요. 시스템 버전 표는 현재 행과 지난 행을 한 표에 두고, 숨은 `row_end` 열로 현재 행을 골라냅니다. '
     '현재 행과 이력을 저장 위치부터 나눌 수 있다면, 현재 행만 묻는 쿼리는 이력 쪽을 열지 않아도 됩니다.',
     "cd ~/tune\n"
     "mariadb shop -e \"SHOW CREATE TABLE stock\\G\"   # WITH SYSTEM VERSIONING\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q2.sql) {HANDLER}\" | tail -7   # 24만\n"
     "mariadb shop -e \"ALTER TABLE stock PARTITION BY SYSTEM_TIME (PARTITION p_hist HISTORY, PARTITION p_cur CURRENT)\"\n"
     f"mariadb shop -e \"EXPLAIN PARTITIONS $(cat q2.sql)\"   # partitions: p_cur\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q2.sql) {HANDLER}\" | tail -7   # 4만\n"
     "mariadb shop -e \"SELECT COUNT(*) FROM stock FOR SYSTEM_TIME ALL\"   # 220000 그대로\n\n"
     "# 현재 행만 묻는 쿼리는 CURRENT 파티션만 읽는다(파티션 가지치기). 이력이 많이 쌓이면 HISTORY 를 INTERVAL 이나 LIMIT 로 더 잘게 나눠 오래된 것을 떼어 낼 수 있다.",
     SETUP(BASE2, save_ref('q2', Q2)) + '; ' + put('/root/tune/q2.sql', Q2 + ';\n'),
     [chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q2.sql', 'q2')),
      chk('현재 행과 이력을 합친 22만 줄이 그대로 있다', HISTORY_KEPT),
      chk('쿼리가 stock 을 읽는다', plan_has('/root/tune/q2.sql', '$3 == "stock"')),
      chk('실제로 읽은 행이 5만 미만이다', reads_below('/root/tune/q2.sql', 50000))])

b.nt('이 위치는 어느 배달 구역인가',
     '주문이 들어오면 배송지(경도 127.0123, 위도 35.0057)가 든 배달 구역을 찾습니다. 구역은 4만 개의 다각형(`zones.area`)이고 `~/tune/q3.sql` 은 구역을 모두 확인합니다.\n\n'
     f'```sql\n{Q3};\n```\n\n'
     '같은 결과를 내도록 고쳐(표와 인덱스를 바꿔도 됨) 실제로 읽은 행이 **100 미만**이 되게 하세요. **좌표 숫자 `127.0123`, `35.0057` 은 쿼리에 그대로** 두세요. 채점은 다른 위치로도 돌려 봅니다.',
     '다각형 안에 점이 드는지는 B-tree 로 찾을 수 없습니다. 도형을 감싼 사각형을 나무 모양으로 묶는 공간 인덱스(SPATIAL, R-tree)가 필요합니다. '
     '만들다가 오류가 나면 메시지를 읽어 보세요. 인덱스를 만든 뒤에도 EXPLAIN 이 ALL 이면 조건의 모양을 보세요.',
     "cd ~/tune\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q3.sql) {HANDLER}\" | tail -7   # 4만\n"
     "mariadb shop -e \"ALTER TABLE zones ADD SPATIAL INDEX sx_area (area)\"   # ERROR 1252: SPATIAL 인덱스 열은 NOT NULL 이어야 한다\n"
     "mariadb shop -e \"SELECT COUNT(*) FROM zones WHERE area IS NULL\"   # 0 이니 바꿔도 된다\n"
     "mariadb shop -e \"ALTER TABLE zones MODIFY area POLYGON NOT NULL, ADD SPATIAL INDEX sx_area (area)\"\n"
     f"mariadb shop -e \"EXPLAIN $(cat q3.sql)\"   # 아직 ALL: 함수 결과를 1 과 비교하는 식은 공간 조건으로 보지 않는다\n"
     "cat > q3.sql <<'EOF'\nSELECT id, name FROM zones\nWHERE ST_Contains(area, POINT(127.0123, 35.0057));\nEOF\n"
     f"mariadb shop -e \"EXPLAIN $(cat q3.sql)\"   # range sx_area\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q3.sql) {HANDLER}\" | tail -7   # 한 자리\n\n"
     "# R-tree 는 점을 감싼 사각형과 겹치는 구역만 후보로 내고, ST_Contains 가 실제 다각형으로 다시 확인한다.\n"
     "# ORM 이 불리언 함수를 \"= 1\" 이나 \"= TRUE\" 로 만들어 내는 경우가 있다. 1628 의 열을 감싼 함수처럼 인덱스를 못 쓰게 된다.",
     SETUP(BASE3, save_ref('q3', Q3) + '; ' + save_ref('q3b', Q3B)) + '; ' + put('/root/tune/q3.sql', Q3 + ';\n'),
     [chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q3.sql', 'q3')),
      chk('좌표를 다른 위치로 바꿔도 그 위치의 구역이 나온다', same_swapped('/root/tune/q3.sql', 'q3b', list(zip(P3, P3B)))),
      chk('실제로 읽은 행이 100 미만이다', reads_below('/root/tune/q3.sql', 100))])

b.nt('합친 뷰를 고객 표와 조인하면',
     '주문은 오래된 것을 `orders_archive`, 최근 것을 `orders_live` 로 나눠 두고, 화면은 둘을 합친 뷰 `v_orders_all` 을 씁니다. '
     '전화번호로 고객의 주문을 보는 `~/tune/q4.sql` 은 결과가 10 건인데 50만 건 넘게 읽습니다.\n\n'
     f'```sql\n{Q4};\n```\n\n'
     '두 표 모두 `ix_cust (cust_id)`, 고객 표에는 `ix_phone` 이 있습니다. 같은 결과를 내는 SELECT 한 문장으로 고쳐 실제로 읽은 행이 **1000 미만**이 되게 하세요. '
     '**전화번호 `' + PH + '` 는 쿼리에 그대로** 두세요. 채점은 다른 번호로도 돌려 봅니다.',
     'EXPLAIN 에서 `<derived2>` 가 어떻게 만들어지는지 보세요. UNION 이 든 뷰는 합치기(merge)가 안 돼 임시 표로 만들어집니다. '
     '`WHERE cust_id = 상수` 같은 조건은 뷰 안 가지로 밀어 넣어 주지만, 다른 표의 열과 잇는 조인 조건은 밀어 넣지 못합니다. 조인을 가지마다 넣으면 어떨까요?',
     "cd ~/tune\n"
     f"mariadb shop -e \"EXPLAIN $(cat q4.sql)\"   # <derived2> ALL, 가지마다 ALL 25만\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q4.sql) {HANDLER}\" | tail -7   # 58만\n"
     "cat > q4.sql <<'EOF'\n"
     f"SELECT o.id, o.status, o.amount FROM customers c JOIN orders_archive o ON o.cust_id = c.id WHERE c.phone = '{PH}'\nUNION ALL\n"
     f"SELECT o.id, o.status, o.amount FROM customers c JOIN orders_live o ON o.cust_id = c.id WHERE c.phone = '{PH}'\nORDER BY id;\nEOF\n"
     f"mariadb shop -e \"EXPLAIN $(cat q4.sql)\"   # 가지마다 ref ix_phone → ref ix_cust\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q4.sql) {HANDLER}\" | tail -7   # 수십\n\n"
     "# v.cust_id = (SELECT id FROM customers WHERE phone = ...) 처럼 서브쿼리로 바꾸면 이 버전에서는 오히려 더 많이 읽는다(110만). EXPLAIN 으로 확인한다.\n"
     "# 고객 번호를 먼저 따로 조회해 상수로 넘기면 뷰 안으로 밀려 들어간다. 앱에서 두 번 묻는 것도 방법이다.",
     SETUP(BASE4, save_ref('q4', Q4) + '; ' + save_ref('q4b', Q4B)) + '; ' + put('/root/tune/q4.sql', Q4 + ';\n'),
     [chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q4.sql', 'q4')),
      chk('전화번호를 바꿔도 그 고객의 주문이 나온다', same_swapped('/root/tune/q4.sql', 'q4b', [(PH, PHB)])),
      chk('실제로 읽은 행이 1000 미만이다', reads_below('/root/tune/q4.sql', 1000))])

b.choice('거리 정렬에 인덱스가 안 듣는 까닭',
         '`ORDER BY ST_Distance_Sphere(POINT(lng, lat), POINT(?, ?)) LIMIT 5` 는 (lat, lng) 인덱스가 있어도 매장을 모두 읽습니다. 맞는 설명은?',
         '인덱스는 열 값의 순서로 정렬되어 있습니다. 정렬 기준이 무엇인지 보세요.',
         ['거리는 위치마다 달라지는 계산값이라 미리 정렬해 둘 수 없다',
          'DOUBLE 열에는 B-tree 인덱스를 만들 수 없다',
          'LIMIT 5 가 있으면 옵티마이저가 인덱스를 쓰지 않는다',
          'ST_Distance_Sphere 는 SPATIAL 인덱스만 쓰도록 정해져 있다'],
         0,
         '거리는 묻는 위치에 따라 매번 달라지는 계산값이라 어떤 인덱스에도 그 순서로 저장되어 있지 않습니다. 그래서 먼저 인덱스로 거를 수 있는 조건(위경도 사각형)으로 후보를 줄이고, '
         '후보만 거리를 계산해 정렬합니다. DOUBLE 열도 B-tree 인덱스를 만들 수 있고, LIMIT 은 인덱스 사용을 막지 않습니다. ST_Distance_Sphere 자체는 어떤 인덱스로도 범위를 만들지 못합니다.')

b.fill('배달 구역에 공간 인덱스',
       '`zones.area` 는 `POLYGON NULL` 로 만들어져 있습니다. 공간 인덱스를 만들고, 인덱스를 쓰는 꼴로 조회하는 문장을 완성하세요.',
       'SPATIAL 인덱스 열의 조건과, 조건 식의 모양을 생각해 보세요.',
       "ALTER TABLE zones MODIFY area POLYGON {0},\n  ADD {1} INDEX sx_area (area);\nSELECT id FROM zones WHERE ST_Contains(area, POINT(127.0123, 35.0057));",
       ['NOT NULL', 'SPATIAL', 'NULL', 'FULLTEXT'], [0, 1],
       'SPATIAL 인덱스는 NOT NULL 열에만 만들 수 있습니다(ERROR 1252). R-tree 는 도형을 감싼 사각형으로 후보를 고르고, ST_Contains 가 실제 다각형으로 확인합니다. '
       '조건을 `ST_Contains(...) = 1` 로 쓰면 비교식이 되어 인덱스를 쓰지 않으니 함수만 씁니다. FULLTEXT 는 단어 검색용입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q1.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 10만
mariadb shop -e "CREATE INDEX ix_lat_lng ON stores (lat, lng)"

# 위도와 경도가 3 km 안쪽인 사각형으로 먼저 좁힌다. 0.027 = 3 km / 111 km(위도 1도), 0.034 = 3 km / 88 km(이 위도의 경도 1도)
```edit /root/tune/q1.sql
-SELECT id, name, ROUND(ST_Distance_Sphere(POINT(lng, lat), POINT(126.9780, 37.5665))) AS dist_m FROM stores ORDER BY dist_m, id LIMIT 5;
+SELECT id, name, ROUND(ST_Distance_Sphere(POINT(lng, lat), POINT(126.9780, 37.5665))) AS dist_m
+FROM stores
+WHERE lat BETWEEN 37.5665 - 0.027 AND 37.5665 + 0.027
+  AND lng BETWEEN 126.9780 - 0.034 AND 126.9780 + 0.034
+ORDER BY dist_m, id
+LIMIT 5;
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q1.sql)"   # range ix_lat_lng, Using index condition
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q1.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 수십

# 사각형은 3 km 원을 다 담으니 원 안의 5곳을 놓치지 않는다. 5곳이 안 나오면 앱이 사각형을 넓혀 다시 묻는다.
# (lat, lng) 인덱스는 위도로 범위를 잡고, 경도 조건은 인덱스 단계(ICP)에서 걸러 표를 덜 찾아간다.''',
    3: '''mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q3.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 4만
mariadb shop -e "ALTER TABLE zones ADD SPATIAL INDEX sx_area (area)"   # ERROR 1252: SPATIAL 인덱스 열은 NOT NULL 이어야 한다
mariadb shop -e "SELECT COUNT(*) FROM zones WHERE area IS NULL"   # 0 이니 바꿔도 된다
mariadb shop -e "ALTER TABLE zones MODIFY area POLYGON NOT NULL, ADD SPATIAL INDEX sx_area (area)"
mariadb shop -e "EXPLAIN $(cat ~/tune/q3.sql)"   # 아직 ALL: 함수 결과를 1 과 비교하는 식은 공간 조건으로 보지 않는다

# = 1 을 지우고 함수만 남긴다. 그래야 공간 인덱스로 찾는 조건이 된다
```edit /root/tune/q3.sql
-SELECT id, name FROM zones WHERE ST_Contains(area, POINT(127.0123, 35.0057)) = 1;
+SELECT id, name FROM zones
+WHERE ST_Contains(area, POINT(127.0123, 35.0057));
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q3.sql)"   # range sx_area
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q3.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 한 자리

# R-tree 는 점을 감싼 사각형과 겹치는 구역만 후보로 내고, ST_Contains 가 실제 다각형으로 다시 확인한다.
# ORM 이 불리언 함수를 "= 1" 이나 "= TRUE" 로 만들어 내는 경우가 있다. 1628 의 열을 감싼 함수처럼 인덱스를 못 쓰게 된다.''',
    4: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q4.sql)"   # <derived2> ALL, 가지마다 ALL 25만
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q4.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 58만

# 뷰를 풀어 두 표를 저마다 고객 표와 조인하고 UNION ALL 로 합친다
```edit /root/tune/q4.sql
-SELECT v.id, v.status, v.amount FROM customers c JOIN v_orders_all v ON v.cust_id = c.id WHERE c.phone = '01006153063' ORDER BY v.id;
+SELECT o.id, o.status, o.amount FROM customers c JOIN orders_archive o ON o.cust_id = c.id WHERE c.phone = '01006153063'
+UNION ALL
+SELECT o.id, o.status, o.amount FROM customers c JOIN orders_live o ON o.cust_id = c.id WHERE c.phone = '01006153063'
+ORDER BY id;
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q4.sql)"   # 가지마다 ref ix_phone → ref ix_cust
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q4.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 수십

# v.cust_id = (SELECT id FROM customers WHERE phone = ...) 처럼 서브쿼리로 바꾸면 이 버전에서는 오히려 더 많이 읽는다(110만). EXPLAIN 으로 확인한다.
# 고객 번호를 먼저 따로 조회해 상수로 넘기면 뷰 안으로 밀려 들어간다. 앱에서 두 번 묻는 것도 방법이다.''',
})

if __name__ == '__main__':
    preview(b)
