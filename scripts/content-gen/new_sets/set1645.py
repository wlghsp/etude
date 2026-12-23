import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put, save_ref, same_result, reads_below, one_select, body_of
# 세트 1645: 튜닝 종합 사례 7 (SQL 튜닝 단원 178, 1643 뒤. 실습 비율 보강 두 번째 바퀴). docs/specs/spec_sql_tuning_category.md
# 운영 화면·보고서 넷: 기간 표와 조인한 월 보고서, 긴 URL 찾기, 묶는 열을 늘린 고객 목록, 잠그며 읽는 보고서.
# 겹침 확인: 1625(읽을 파티션 세기·HASH→RANGE)·1057(함수로 감싼 조건을 범위로 바꿔 가지치기)은 조건 자체가 리터럴이다. 여기서는 경계가 조인한 행에서 와서 가지치기가 안 된다.
# 747(접두 인덱스 만들기)은 길이 제한이고, 여기서는 접두가 모두 같아 접두 인덱스가 쓸모없는 경우다. 1630:3 은 묶는 열이 먼저 읽는 표에 없을 때이고,
# 여기서는 같은 표의 열을 GROUP BY 에 더 넣어 PK 순서를 잃는 경우다. 1617·1633 은 UPDATE·INSERT..SELECT 의 잠금이고, 여기서는 보고서 SELECT 의 LOCK IN SHARE MODE 다.
# etude-linux-db(MariaDB 10.6.23)에서 잰 값(2026-12-18):
#  1 orders_m(월별 RANGE COLUMNS 13개) JOIN periods ON 기간 WHERE p.name='2026-12' → p 는 const 인데도 13개 파티션 모두 ALL, Handler 합 500014
#    / 같은 경계를 리터럴로 쓰면 p12 하나, 26926. 한도 50000 + EXPLAIN PARTITIONS 가 p12 하나
#  2 pages 20만, URL 최대 131자 중 앞 124자가 모두 같고(url(124) 이하 접두는 모두 한 값) 인덱스는 url(100) → 옵티마이저가 ALL, 200001
#    / 접두를 늘리거나(url(150)) CRC32 생성 열 인덱스 → 1~2. 한도 100
#  3 GROUP BY c.id, c.name, c.region ORDER BY c.id LIMIT 20 → c ALL + 임시 표 + 정렬, 1150022 / GROUP BY c.id → PK 순서로 20 그룹에서 멈춤, 242. 한도 2000
#  4 12월 상태별 보고서에 LOCK IN SHARE MODE → 원본 행을 잠근다(REPEATABLE READ 트랜잭션의 trx_rows_locked 50만 넘게) / 빼면 0. 결과는 같다

HANDLER = "SHOW SESSION STATUS LIKE 'Handler_read%';"
PARTS = ", ".join(f"PARTITION p{m:02d} VALUES LESS THAN ('{2026 + (m == 12)}-{(m % 12) + 1:02d}-01')" for m in range(1, 13)) + ", PARTITION pmax VALUES LESS THAN (MAXVALUE)"

Q1 = ("SELECT COUNT(*), SUM(o.amount) FROM orders_m o JOIN periods p ON o.created_at >= p.start_at AND o.created_at < p.end_at "
      "WHERE p.name = '2026-12'")
BASE1 = (SHOP + "CREATE TABLE orders_m (id INT NOT NULL, cust_id INT NOT NULL, status CHAR(1) NOT NULL, amount INT NOT NULL, created_at DATETIME NOT NULL, "
         f"memo VARCHAR(40) NOT NULL, PRIMARY KEY (id, created_at)) ENGINE=InnoDB PARTITION BY RANGE COLUMNS (created_at) ({PARTS}); "
         "INSERT INTO orders_m SELECT * FROM orders; "
         "CREATE TABLE periods (name CHAR(7) PRIMARY KEY, start_at DATETIME NOT NULL, end_at DATETIME NOT NULL) ENGINE=InnoDB; "
         "INSERT INTO periods SELECT DATE_FORMAT('2026-01-01' + INTERVAL seq MONTH, '%Y-%m'), '2026-01-01' + INTERVAL seq MONTH, '2026-01-01' + INTERVAL seq + 1 MONTH FROM seq_0_to_11; "
         + ANALYZED('orders_m', 'periods'))
# EXPLAIN PARTITIONS 의 partitions 열(4번째)이 채워진 행이 모두 p12 하나뿐인지
ONLY_P12 = (one_select('/root/tune/q1.sql') + " && printf 'EXPLAIN PARTITIONS %s' \"" + body_of('/root/tune/q1.sql')
            + "\" | mariadb -N shop 2>/dev/null | awk -F'\\t' '$4 != \"NULL\" && $4 != \"\" {n++; if ($4 != \"p12\") bad=1} END {exit !(n > 0 && !bad)}'")

PREFIX = 'https://shop.example.com/catalog/products/detail/view?campaign=winter-sale-2026&utm_source=newsletter&utm_medium=email&item='
Q2 = f"SELECT id, hits FROM pages WHERE url = '{PREFIX}42'"
BASE2 = (SHOP + "CREATE TABLE pages (id INT PRIMARY KEY, url VARCHAR(1000) NOT NULL, hits INT NOT NULL, KEY ix_url (url(100))) "
         "ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci; "
         f"INSERT INTO pages SELECT seq, CONCAT('{PREFIX}', seq * 7919 % 1000003), seq % 100 FROM seq_1_to_200000; " + ANALYZED('pages'))

Q3 = ("SELECT c.id, c.name, c.region, COUNT(*), SUM(o.amount) FROM customers c JOIN orders o ON o.cust_id = c.id "
      "GROUP BY c.id, c.name, c.region ORDER BY c.id LIMIT 20")
BASE3 = SHOP + "CREATE INDEX ix_cust ON orders (cust_id); " + ANALYZED('orders', 'customers')

Q4 = "SELECT status, COUNT(*), SUM(amount) FROM orders WHERE created_at >= '2026-12-01' GROUP BY status LOCK IN SHARE MODE"
BASE4 = SHOP + ANALYZED('orders')
# 학습자 쿼리를 REPEATABLE READ 트랜잭션에서 실행한 뒤 그 트랜잭션이 잠근 행 수. 읽기만 한 트랜잭션도 INNODB_TRX 에 나온다
LOCKED0 = (one_select('/root/tune/q4.sql') + " && n=\"$(printf 'SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ; START TRANSACTION; "
           "SET STATEMENT max_statement_time=5 FOR %s; DO SLEEP(0.3); SELECT CONCAT(\"locked=\", trx_rows_locked) FROM information_schema.INNODB_TRX "
           "WHERE trx_mysql_thread_id = CONNECTION_ID(); ROLLBACK;' \"" + body_of('/root/tune/q4.sql') + "\" | mariadb -N shop 2>/dev/null | sed -n 's/^locked=//p')\" "
           "&& [ \"$n\" = 0 ]")

b = SetBuilder(1645, '튜닝 종합 사례 7: 기간 표와 조인한 월 보고서, 앞부분이 같은 긴 URL, 묶는 열을 늘린 목록, 잠그며 읽는 보고서',
               '운영 화면과 보고서 넷에서 결과는 맞는데 낭비가 큰 곳을 찾습니다. 파티션을 하나만 읽어야 할 보고서가 모든 파티션을 읽고, 접두 인덱스가 있는데도 표 전체를 읽고, '
               '20 명만 보여 줄 목록이 고객 전체를 묶고, 읽기만 하는 보고서가 주문을 잠급니다.',
               'linux-db', 'SQL 튜닝', 178, 70, '🗂️',
               [{"title": "Partition Pruning and Selection", "url": "https://mariadb.com/kb/en/partition-pruning-and-selection/"},
                {"title": "CREATE INDEX (접두 길이)", "url": "https://mariadb.com/kb/en/create-index/"},
                {"title": "LOCK IN SHARE MODE", "url": "https://mariadb.com/kb/en/lock-in-share-mode/"}], 1645)
b.use_case = '보고서·목록 쿼리의 결과는 맞는데 읽는 양이나 잠그는 행이 결과에 비해 너무 많을 때'

b.nt('기간 표와 조인한 월 보고서',
     '주문 표 `orders_m` 은 `created_at` 으로 달마다 파티션이 나뉘어 있습니다(p01~p12, pmax). 월 보고서 `~/tune/q1.sql` 은 달의 시작·끝을 기간 표 `periods` 에서 가져옵니다.\n\n'
     f'```sql\n{Q1};\n```\n\n'
     '`EXPLAIN PARTITIONS` 로 o 가 몇 개의 파티션을 읽는지 보세요. 같은 결과를 내는 SELECT 한 문장으로 고쳐 **12월 파티션(p12) 하나만** 읽고 '
     '실제로 읽은 행(`FLUSH STATUS` 뒤 `Handler_read%` 합)이 **50000 미만**이 되게 하세요. 표와 인덱스는 바꾸지 않습니다.',
     '파티션 가지치기는 계획을 세울 때 WHERE·ON 의 상수만 보고 읽을 파티션을 정합니다. periods 의 행은 하나(const)로 정해져도 그 값으로 다시 가지치기를 하지는 않습니다. '
     '기간 표의 값을 먼저 확인해 조건에 직접 쓰면 어떨까요?',
     "cd ~/tune\nmariadb shop -e \"EXPLAIN PARTITIONS $(cat q1.sql)\"   # o: p01,...,p12,pmax ALL\n"
     "mariadb shop -e \"SELECT * FROM periods WHERE name = '2026-12'\"   # 2026-12-01 ~ 2027-01-01\n"
     "cat > q1.sql <<'EOF'\nSELECT COUNT(*), SUM(o.amount) FROM orders_m o\nWHERE o.created_at >= '2026-12-01' AND o.created_at < '2027-01-01';\nEOF\n"
     f"mariadb shop -e \"EXPLAIN PARTITIONS $(cat q1.sql)\"   # p12\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q1.sql) {HANDLER}\" | tail -7   # 2만 7천\n\n"
     "# 앱에서는 기간 표를 먼저 읽고(한 행) 그 값을 바인드 값으로 넘기면 된다. 프리페어드 문장도 실행할 때 값으로 가지치기를 한다.",
     SETUP(BASE1, save_ref('q1', Q1)) + '; ' + put('/root/tune/q1.sql', Q1 + ';\n'),
     [chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q1.sql', 'q1')),
      chk('EXPLAIN PARTITIONS 에서 p12 하나만 읽는다', ONLY_P12),
      chk('실제로 읽은 행이 50000 미만이다', reads_below('/root/tune/q1.sql', 50000))])

b.nt('앞부분이 모두 같은 긴 URL',
     '페이지 조회수 표 `pages` (20만 건)에서 URL 하나의 행을 찾는 `~/tune/q2.sql` 이 표 전체를 읽습니다. `url` 에는 앞 100 글자 접두 인덱스 `ix_url (url(100))` 가 있습니다.\n\n'
     '```sql\nSELECT id, hits FROM pages WHERE url = \'https://shop.example.com/catalog/.../utm_medium=email&item=42\';\n```\n\n'
     '`SELECT url FROM pages LIMIT 3` 으로 값의 모양을 보고, 같은 결과를 내도록(필요하면 열·인덱스 추가) 이 조회가 실제로 읽은 행이 **100 미만**이 되게 하세요.',
     '접두 인덱스는 앞 N 글자만 담습니다. 모든 URL 의 앞 100 글자가 같다면 그 인덱스로는 값 하나를 가려낼 수 없고, 옵티마이저도 그 사실을 통계로 압니다. '
     '값이 갈리는 부분까지 담거나, URL 전체를 짧은 해시 값으로 바꿔 인덱스에 두는 방법이 있습니다.',
     "cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q2.sql)\"   # ALL, possible_keys ix_url\n"
     "mariadb shop -e \"SELECT LENGTH(url), COUNT(DISTINCT LEFT(url, 100)), COUNT(DISTINCT LEFT(url, 150)) FROM pages\"   # 앞 100 글자는 한 가지\n"
     "# 방법 1: 해시 열(짧고 고정 길이). 충돌할 수 있으니 url 비교도 함께 둔다\n"
     "mariadb shop -e \"ALTER TABLE pages ADD COLUMN url_crc INT UNSIGNED AS (CRC32(url)) VIRTUAL, ADD INDEX ix_url_crc (url_crc)\"\n"
     "sed -i \"s/WHERE url = \\(.*\\);/WHERE url_crc = CRC32(\\1) AND url = \\1;/\" q2.sql && cat q2.sql\n"
     "# 방법 2: 값이 갈리는 곳까지 접두를 늘린다: ALTER TABLE pages DROP INDEX ix_url, ADD INDEX ix_url (url(150))\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q2.sql) {HANDLER}\" | tail -7   # 1~2\n\n"
     "# 접두 길이는 SELECT COUNT(DISTINCT LEFT(url, N)) / COUNT(*) 가 1 에 가까워지는 N 으로 고른다. URL 처럼 앞이 같은 값은 해시 열이 더 짧고 안정적이다.",
     SETUP(BASE2, save_ref('q2', Q2)) + '; ' + put('/root/tune/q2.sql', Q2 + ';\n'),
     [chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q2.sql', 'q2')),
      chk('실제로 읽은 행이 100 미만이다', reads_below('/root/tune/q2.sql', 100))])

b.nt('묶는 열을 늘렸더니 고객 전체를 묶는다',
     '고객 목록 첫 쪽(20 명)에 주문 수와 금액 합을 보여 주는 `~/tune/q3.sql` 이 고객 5만 명 모두를 묶고 정렬한 뒤 20 명만 씁니다. '
     '이름과 지역도 보여 주려고 GROUP BY 에 넣었습니다.\n\n'
     f'```sql\n{Q3};\n```\n\n'
     '`orders` 에는 `ix_cust (cust_id)` 가 있습니다. 같은 결과를 내는 SELECT 한 문장으로 고쳐 실제로 읽은 행이 **2000 미만**이 되게 하세요.',
     'c.id 는 customers 의 PK 라서 name·region 은 id 가 정해지면 하나로 정해집니다. 그런데 GROUP BY 에 열이 여럿이면 옵티마이저는 PK 순서로 묶을 수 있다는 것을 모르고 '
     '임시 표에 모두 모읍니다. GROUP BY 를 PK 하나로 줄이면 PK 순서대로 묶다가 20 그룹에서 멈출 수 있습니다.',
     "cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q3.sql)\"   # c ALL, Using temporary; Using filesort\n"
     "sed -i 's/GROUP BY c.id, c.name, c.region/GROUP BY c.id/' q3.sql\n"
     f"mariadb shop -e \"EXPLAIN $(cat q3.sql)\"   # c index PRIMARY rows 2, 임시 표 없음\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q3.sql) {HANDLER}\" | tail -7   # 242\n\n"
     "# MariaDB 기본 sql_mode 에는 ONLY_FULL_GROUP_BY 가 없어 묶지 않은 c.name 을 그대로 SELECT 할 수 있다(c.id 가 PK 라 값이 하나뿐이라 안전하다).\n"
     "# ONLY_FULL_GROUP_BY 를 켠 서버라면 MIN(c.name), MIN(c.region) 처럼 써도 묶는 열은 c.id 하나로 남는다.",
     SETUP(BASE3, save_ref('q3', Q3)) + '; ' + put('/root/tune/q3.sql', Q3 + ';\n'),
     [chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q3.sql', 'q3')),
      chk('실제로 읽은 행이 2000 미만이다', reads_below('/root/tune/q3.sql', 2000))])

b.nt('읽기만 하는 보고서가 주문을 잠근다',
     '12월 상태별 보고서가 도는 동안 주문 상태 변경이 줄줄이 기다린다는 신고가 들어왔습니다. 보고서 쿼리 `~/tune/q4.sql` 입니다.\n\n'
     f'```sql\n{Q4};\n```\n\n'
     '보고서를 만든 사람은 "읽는 동안 숫자가 바뀌지 않게" 하려고 `LOCK IN SHARE MODE` 를 붙였다고 합니다. REPEATABLE READ 트랜잭션 안에서 이 쿼리를 실행하고 '
     '`information_schema.INNODB_TRX` 의 `trx_rows_locked` 를 확인하세요. 같은 결과를 내는 SELECT 한 문장으로 고쳐, 이 쿼리가 **행을 하나도 잠그지 않게** 하세요.',
     'InnoDB 의 평범한 SELECT 는 잠그지 않고 트랜잭션이 시작된 시점의 스냅샷(MVCC)을 읽습니다. 그 스냅샷은 다른 트랜잭션이 바꿔도 이 트랜잭션 안에서 그대로입니다. '
     '잠그는 읽기(LOCK IN SHARE MODE, FOR UPDATE)는 읽은 값을 바탕으로 곧 쓸 때만 필요합니다.',
     "cd ~/tune\n"
     "mariadb shop -e \"START TRANSACTION; $(cat q4.sql) SELECT trx_rows_locked FROM information_schema.INNODB_TRX WHERE trx_mysql_thread_id = CONNECTION_ID(); ROLLBACK;\"   # 50만 넘게\n"
     "sed -i 's/ LOCK IN SHARE MODE//' q4.sql\n"
     "mariadb shop -e \"START TRANSACTION; $(cat q4.sql) SELECT trx_rows_locked FROM information_schema.INNODB_TRX WHERE trx_mysql_thread_id = CONNECTION_ID(); ROLLBACK;\"   # 0\n\n"
     "# created_at 에 인덱스가 없어 표 전체를 읽으므로, 잠그는 읽기는 50만 행 모두에 공유 락(과 그 사이 틈)을 걸었다. 그동안 UPDATE 는 기다린다.\n"
     "# 여러 쿼리를 같은 시점의 숫자로 맞추려면 START TRANSACTION WITH CONSISTENT SNAPSHOT 으로 묶으면 된다. 잠글 필요가 없다.",
     SETUP(BASE4, save_ref('q4', Q4)) + '; ' + put('/root/tune/q4.sql', Q4 + ';\n'),
     [chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q4.sql', 'q4')),
      chk('REPEATABLE READ 트랜잭션에서 잠그는 행이 0 이다', LOCKED0)])

b.choice('조인한 행의 값으로는 가지치기를 못 한다',
         '월별 파티션 표 o 를 `JOIN periods p ON o.created_at >= p.start_at AND o.created_at < p.end_at WHERE p.name = \'2026-12\'` 로 읽을 때 '
         'p 는 PK 로 한 행(const)인데도 o 의 13개 파티션을 모두 읽었습니다. 까닭으로 맞는 것은?',
         '가지치기는 언제, 무엇을 보고 하는지 떠올려 보세요.',
         ['가지치기는 계획 때 조건의 상수로만 하고, 조인한 행의 값은 쓰지 않는다',
          'RANGE COLUMNS 파티션은 DATETIME 범위 조건으로 가지치기를 못 한다',
          'p.name 이 CHAR 라서 비교가 문자열로 바뀌어 가지치기가 꺼졌다',
          '조인이 있는 쿼리는 파티션 표를 언제나 처음부터 끝까지 읽는다'],
         0,
         'MariaDB 는 계획을 세울 때 WHERE·ON 에 있는 상수(와 바인드 값)를 보고 읽을 파티션을 고릅니다. p 가 const 로 한 행이어도, 그 행의 start_at·end_at 으로 '
         'o 의 파티션을 다시 고르지는 않습니다. 같은 범위를 리터럴로 쓰면 RANGE COLUMNS 표도 p12 하나로 줄어듭니다. 조인이 있어도 o 쪽 조건이 상수이면 가지치기가 됩니다.')

b.fill('접두 길이 고르기',
       '`url` 의 접두 인덱스 길이를 정하려고, 앞 N 글자가 값을 얼마나 잘 가르는지 비율로 재는 쿼리를 완성하세요. 1 에 가까울수록 좋습니다.',
       '앞 N 글자를 자르는 함수와, 서로 다른 값의 수를 세는 말입니다.',
       "SELECT COUNT({1} {0}(url, 150)) / COUNT(*) FROM pages;",
       ['LEFT', 'DISTINCT', 'RIGHT', 'ALL'], [0, 1],
       '`COUNT(DISTINCT LEFT(url, N)) / COUNT(*)` 는 앞 N 글자로 갈리는 값의 비율(선택도)입니다. 이 표는 N=100 이면 1/200000, N=150 이면 1 입니다. '
       'RIGHT 는 뒤에서 자르므로 접두 인덱스와 맞지 않고, ALL 은 중복을 그대로 세어 언제나 1 이 됩니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''mariadb shop -e "EXPLAIN PARTITIONS $(cat ~/tune/q1.sql)"   # o: p01,...,p12,pmax ALL
mariadb shop -e "SELECT * FROM periods WHERE name = '2026-12'"   # 2026-12-01 ~ 2027-01-01

# 기간 표에서 본 날짜를 그대로 적는다. 날짜가 적혀 있어야 읽을 파티션을 미리 고를 수 있다
```edit /root/tune/q1.sql
-SELECT COUNT(*), SUM(o.amount) FROM orders_m o JOIN periods p ON o.created_at >= p.start_at AND o.created_at < p.end_at WHERE p.name = '2026-12';
+SELECT COUNT(*), SUM(o.amount) FROM orders_m o
+WHERE o.created_at >= '2026-12-01' AND o.created_at < '2027-01-01';
```

mariadb shop -e "EXPLAIN PARTITIONS $(cat ~/tune/q1.sql)"   # p12
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q1.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 2만 7천

# 앱에서는 기간 표를 먼저 읽고(한 행) 그 값을 바인드 값으로 넘기면 된다. 프리페어드 문장도 실행할 때 값으로 가지치기를 한다.''',
    2: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q2.sql)"   # ALL, possible_keys ix_url
mariadb shop -e "SELECT LENGTH(url), COUNT(DISTINCT LEFT(url, 100)), COUNT(DISTINCT LEFT(url, 150)) FROM pages"   # 앞 100 글자는 한 가지

# url 의 해시 값(짧은 숫자)을 담는 열을 만들고 거기에 인덱스를 건다
mariadb shop -e "ALTER TABLE pages ADD COLUMN url_crc INT UNSIGNED AS (CRC32(url)) VIRTUAL, ADD INDEX ix_url_crc (url_crc)"

# 해시 값으로 먼저 찾고 url 도 함께 비교한다. 해시는 드물게 겹칠 수 있다
```edit /root/tune/q2.sql
-SELECT id, hits FROM pages WHERE url = 'https://shop.example.com/catalog/products/detail/view?campaign=winter-sale-2026&utm_source=newsletter&utm_medium=email&item=42';
+SELECT id, hits FROM pages WHERE url_crc = CRC32('https://shop.example.com/catalog/products/detail/view?campaign=winter-sale-2026&utm_source=newsletter&utm_medium=email&item=42') AND url = 'https://shop.example.com/catalog/products/detail/view?campaign=winter-sale-2026&utm_source=newsletter&utm_medium=email&item=42';
```

mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q2.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 1~2

# 접두 길이는 SELECT COUNT(DISTINCT LEFT(url, N)) / COUNT(*) 가 1 에 가까워지는 N 으로 고른다. URL 처럼 앞이 같은 값은 해시 열이 더 짧고 안정적이다.
# 접두 인덱스를 값이 갈리는 곳까지 늘려도 된다: ALTER TABLE pages DROP INDEX ix_url, ADD INDEX ix_url (url(150))''',
    3: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q3.sql)"   # c ALL, Using temporary; Using filesort

# id 하나로만 묶는다. id 가 정해지면 이름과 지역도 하나로 정해진다
```edit /root/tune/q3.sql
-SELECT c.id, c.name, c.region, COUNT(*), SUM(o.amount) FROM customers c JOIN orders o ON o.cust_id = c.id GROUP BY c.id, c.name, c.region ORDER BY c.id LIMIT 20;
+SELECT c.id, c.name, c.region, COUNT(*), SUM(o.amount) FROM customers c JOIN orders o ON o.cust_id = c.id GROUP BY c.id ORDER BY c.id LIMIT 20;
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q3.sql)"   # c index PRIMARY rows 2, 임시 표 없음
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q3.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 242

# MariaDB 기본 sql_mode 에는 ONLY_FULL_GROUP_BY 가 없어 묶지 않은 c.name 을 그대로 SELECT 할 수 있다(c.id 가 PK 라 값이 하나뿐이라 안전하다).
# ONLY_FULL_GROUP_BY 를 켠 서버라면 MIN(c.name), MIN(c.region) 처럼 써도 묶는 열은 c.id 하나로 남는다.''',
    4: '''mariadb shop -e "START TRANSACTION; $(cat ~/tune/q4.sql) SELECT trx_rows_locked FROM information_schema.INNODB_TRX WHERE trx_mysql_thread_id = CONNECTION_ID(); ROLLBACK;"   # 50만 넘게

# LOCK IN SHARE MODE 를 지운다. 보통 SELECT 는 행을 잠그지 않고, 한 쿼리 안에서는 숫자가 바뀌지 않는다
```edit /root/tune/q4.sql
-SELECT status, COUNT(*), SUM(amount) FROM orders WHERE created_at >= '2026-12-01' GROUP BY status LOCK IN SHARE MODE;
+SELECT status, COUNT(*), SUM(amount) FROM orders WHERE created_at >= '2026-12-01' GROUP BY status;
```

mariadb shop -e "START TRANSACTION; $(cat ~/tune/q4.sql) SELECT trx_rows_locked FROM information_schema.INNODB_TRX WHERE trx_mysql_thread_id = CONNECTION_ID(); ROLLBACK;"   # 0

# created_at 에 인덱스가 없어 표 전체를 읽으므로, 잠그는 읽기는 50만 행 모두에 공유 락(과 그 사이 틈)을 걸었다. 그동안 UPDATE 는 기다린다.
# 여러 쿼리를 같은 시점의 숫자로 맞추려면 START TRANSACTION WITH CONSISTENT SNAPSHOT 으로 묶으면 된다. 잠글 필요가 없다.''',
})

if __name__ == '__main__':
    preview(b)
