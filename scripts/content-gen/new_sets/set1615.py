import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put, save_ref, same_result, reads_below, one_select, REF
# 세트 1615: 대용량 처리 실습 (SQL 튜닝 단원 176, 1614 뒤). docs/specs/spec_sql_tuning_category.md
# etude-linux-db(MariaDB 10.6.23), sqlt_lab.SHOP 에서 잰 값(2026-12-17):
#  1 월·상태별 집계(DATE_FORMAT(created_at,'%Y-%m'), status) → Handler 합 1000122, 60행 / 요약 표 sales_month(PK ym, status)에서 읽으면 61, 결과 md5 같음
#  2 월별 RANGE COLUMNS 파티션 표 orders_p(12월 p12 는 비어 있음) + 12월 26925행을 담은 적재 표 orders_dec(ix_cust 없음)
#    그대로 EXCHANGE → ERROR 1736 Tables have different definitions / 적재 표에 ix_cust 를 만든 뒤 EXCHANGE → p12 26925행, orders_dec 0행
#    INNODB_SYS_TABLES 의 SPACE 가 맞바뀐다(orders_dec 33 ↔ orders_p#P#p12 18): 복사가 아니라 교환했는지를 이것으로 본다
#    setup(파티션 표 복사 포함) 약 4초
# 데이터베이스 분야 961(파티션 만들기·DROP PARTITION·MAXVALUE 나누기)·1057(한 달만 읽게 조건 바꾸기)과 겹치지 않는다.

Q1 = ("SELECT DATE_FORMAT(created_at, '%Y-%m') AS ym, status, COUNT(*) AS cnt, SUM(amount) AS total "
      "FROM orders GROUP BY ym, status ORDER BY ym, status")
PARTS = ", ".join(f"PARTITION p{m:02d} VALUES LESS THAN ('{2026 + (m == 12)}-{(m % 12) + 1:02d}-01')" for m in range(1, 13)) + ", PARTITION pmax VALUES LESS THAN (MAXVALUE)"
ORDERS_P = ("CREATE TABLE orders_p (id INT NOT NULL, cust_id INT NOT NULL, status CHAR(1) NOT NULL, amount INT NOT NULL, created_at DATETIME NOT NULL, memo VARCHAR(40) NOT NULL, "
            "PRIMARY KEY (id, created_at), KEY ix_cust (cust_id)) ENGINE=InnoDB STATS_SAMPLE_PAGES=200 "
            f"PARTITION BY RANGE COLUMNS (created_at) ({PARTS}); "
            "INSERT INTO orders_p SELECT * FROM orders WHERE created_at < '2026-12-01'; "
            "CREATE TABLE orders_dec (id INT NOT NULL, cust_id INT NOT NULL, status CHAR(1) NOT NULL, amount INT NOT NULL, created_at DATETIME NOT NULL, memo VARCHAR(40) NOT NULL, "
            "PRIMARY KEY (id, created_at)) ENGINE=InnoDB STATS_SAMPLE_PAGES=200; "
            "INSERT INTO orders_dec SELECT * FROM orders WHERE created_at >= '2026-12-01'; DROP TABLE orders; ")
SUM_DEC = "SELECT SUM(CRC32(CONCAT_WS(CHAR(44), id, cust_id, status, amount, created_at, memo))) FROM "
SPACE_OF = "SELECT SPACE FROM information_schema.INNODB_SYS_TABLES WHERE NAME = "

b = SetBuilder(1615, '대용량 처리 실습: 매번 다시 세는 집계를 요약 표로, 한 달치를 파티션 교환으로 넣기',
               '수십만 행을 1분마다 다시 집계하는 대시보드는 집계 결과를 저장한 요약 표를 읽게 바꾸면 읽는 행이 수만 분의 일로 줄어듭니다. '
               '월별 파티션 표에 한 달치를 넣을 때는 큰 INSERT 대신 따로 적재한 표를 EXCHANGE PARTITION 으로 맞바꿉니다. 이때 두 표의 정의가 조금이라도 다르면 거절되므로 맞춰 줘야 합니다.',
               'linux-db', 'SQL 튜닝', 176, 20, '🚚',
               [{"title": "EXCHANGE PARTITION", "url": "https://mariadb.com/kb/en/alter-table/#exchange-partition"},
                {"title": "INSERT ... SELECT", "url": "https://mariadb.com/kb/en/insert-select/"},
                {"title": "INNODB_SYS_TABLES", "url": "https://mariadb.com/kb/en/information-schema-innodb_sys_tables-table/"}], 1615)
b.use_case = '반복되는 큰 집계와 큰 표 적재가 서비스에 부담을 줄 때 요약 표와 파티션 교환으로 바꿀 때'

b.nt('대시보드 집계를 요약 표에서 읽기',
     f'대시보드가 1분마다 아래 집계를 돌립니다. `~/tune/q1.sql` 에 있습니다.\n\n```sql\n{Q1};\n```\n\n'
     '`shop` 에 집계 결과를 담는 **표를 만들어 채우고**, `~/tune/q1.sql` 을 그 표를 읽는 SELECT 한 문장으로 바꿔 실제로 읽는 행(Handler_read 합)을 **1000 미만**으로 줄이세요. 결과(열·순서 포함)는 지금과 같아야 합니다. `orders` 는 그대로 둡니다.',
     '지금 쿼리는 50만 행을 모두 읽어 60개 그룹을 만듭니다. 그 60행을 미리 저장해 두면 됩니다. 뷰(VIEW)는 결과를 저장하지 않고 읽을 때마다 원래 쿼리를 다시 실행합니다.',
     "cd ~/tune\nmariadb shop -e \"CREATE TABLE sales_month (ym CHAR(7) NOT NULL, status CHAR(1) NOT NULL, cnt INT NOT NULL, total BIGINT NOT NULL, PRIMARY KEY (ym, status))\"\n"
     "mariadb shop -e \"INSERT INTO sales_month $(cat q1.sql)\"\n"
     "cat > q1.sql <<'EOF'\nSELECT ym, status, cnt, total FROM sales_month ORDER BY ym, status;\nEOF\n"
     "mariadb shop -e \"FLUSH STATUS; $(cat q1.sql) SHOW SESSION STATUS LIKE 'Handler_read%';\" | tail -8   # 합 약 60\n"
     "# 이후 새 주문은 밤마다 어제 몫만 집계해 INSERT ... ON DUPLICATE KEY UPDATE cnt = cnt + VALUES(cnt), total = total + VALUES(total) 로 더한다",
     SETUP(SHOP + ANALYZED('orders', 'customers'), save_ref('q1', Q1)) + '; ' + put('/root/tune/q1.sql', Q1 + ';\n'),
     [chk('q1.sql 이 SELECT 한 문장이다', one_select('/root/tune/q1.sql')),
      chk('orders 는 그대로 50만 행이다', "[ \"$(mariadb -N shop -e 'SELECT COUNT(*) FROM orders')\" = 500000 ]"),
      chk('결과가 원래 집계와 같다', same_result('/root/tune/q1.sql', 'q1')),
      chk('실제로 읽은 행이 1000 미만이다', reads_below('/root/tune/q1.sql', 1000))])

b.nt('12월 주문을 파티션 교환으로 넣기',
     '월별 파티션 표 `shop.orders_p` 의 12월 파티션 `p12` 가 비어 있고, 12월 주문 26925행은 따로 적재해 검증을 마친 표 `shop.orders_dec` 에 있습니다. '
     '서비스가 `orders_p` 를 계속 쓰므로 큰 INSERT ... SELECT 대신 **`EXCHANGE PARTITION` 으로 `orders_dec` 를 `p12` 와 맞바꾸세요**. `orders_p` 의 인덱스는 바꾸지 않습니다.',
     '`ALTER TABLE orders_p EXCHANGE PARTITION p12 WITH TABLE orders_dec` 를 실행하고 거절되면 메시지를 읽으세요. 두 표의 `SHOW CREATE TABLE` 을 나란히 보면 무엇이 다른지 보입니다(파티션 정의는 빼고 비교).',
     "mariadb shop -e \"ALTER TABLE orders_p EXCHANGE PARTITION p12 WITH TABLE orders_dec\"   # ERROR 1736 Tables have different definitions\n"
     "mariadb shop -e \"SHOW CREATE TABLE orders_p\\G SHOW CREATE TABLE orders_dec\\G\"   # orders_dec 에는 ix_cust 가 없다\n"
     "mariadb shop -e \"ALTER TABLE orders_dec ADD INDEX ix_cust (cust_id)\"\n"
     "mariadb shop -e \"ALTER TABLE orders_p EXCHANGE PARTITION p12 WITH TABLE orders_dec\"\n"
     "mariadb shop -e \"SELECT COUNT(*) FROM orders_p PARTITION (p12); SELECT COUNT(*) FROM orders_dec\"   # 26925 / 0\n"
     "# 데이터를 복사하지 않고 두 표의 테이블스페이스를 맞바꾼다: INNODB_SYS_TABLES 의 SPACE 번호가 서로 바뀐다",
     SETUP(SHOP + ORDERS_P + ANALYZED('orders_p', 'orders_dec', 'customers'),
           f"mariadb -N shop -e \"{SUM_DEC}orders_dec\" > {REF}/dec_sum; "
           f"mariadb -N shop -e \"{SPACE_OF}'shop/orders_dec'\" > {REF}/dec_space"),
     [chk('p12 에 12월 주문 26925행이 있다', "[ \"$(mariadb -N shop -e 'SELECT COUNT(*) FROM orders_p PARTITION (p12)' 2>/dev/null)\" = 26925 ]"),
      chk('들어간 12월 주문의 내용이 적재 표와 같다',
          f"[ -s {REF}/dec_sum ] && [ \"$(mariadb -N shop -e \"{SUM_DEC}orders_p PARTITION (p12)\" 2>/dev/null)\" = \"$(cat {REF}/dec_sum)\" ]"),
      chk('다른 달은 그대로다(전체 50만 행)', "[ \"$(mariadb -N shop -e 'SELECT COUNT(*) FROM orders_p' 2>/dev/null)\" = 500000 ]"),
      chk('복사가 아니라 교환했다(p12 가 적재 표의 테이블스페이스를 쓴다)',
          f"[ -s {REF}/dec_space ] && [ \"$(mariadb -N shop -e \"{SPACE_OF}'shop/orders_p#P#p12'\" 2>/dev/null)\" = \"$(cat {REF}/dec_space)\" ]"),
      chk('orders_p 의 ix_cust 인덱스가 그대로다',
          "[ \"$(mariadb -N shop -e \"SELECT GROUP_CONCAT(CONCAT(INDEX_NAME, '.', SEQ_IN_INDEX, '.', COLUMN_NAME) ORDER BY INDEX_NAME, SEQ_IN_INDEX) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA='shop' AND TABLE_NAME='orders_p'\")\" = 'ix_cust.1.cust_id,PRIMARY.1.id,PRIMARY.2.created_at' ]")])

b.choice('교환이 거절된 까닭',
         '문제 2 에서 처음 `EXCHANGE PARTITION` 을 실행하자 `ERROR 1736 Tables have different definitions` 가 났습니다. 이 검사가 있는 까닭으로 맞는 것은?',
         '교환은 데이터를 옮기지 않고 저장 공간 자체를 맞바꿉니다. 맞바꾼 뒤 그 파티션의 인덱스는 어디에서 올까요?',
         ['교환 뒤 적재 표가 파티션 표가 되므로, 파티션 정의까지 똑같아야 하기 때문이다',
          '테이블스페이스를 통째로 바꾸므로, 인덱스까지 같아야 바꾼 뒤 파티션의 인덱스가 맞는다',
          '행 수가 많은 표는 교환할 수 없고, 인덱스가 다르면 행 수를 다시 세야 하기 때문이다',
          '적재 표에 인덱스가 적으면 교환 중 잠금이 길어져 서버가 막는 것이다'],
         1,
         'EXCHANGE PARTITION 은 파티션의 테이블스페이스와 적재 표의 테이블스페이스를 맞바꿉니다. 인덱스도 그 안에 들어 있으므로 열·인덱스·엔진 같은 정의가 같아야 바꾼 뒤에도 파티션 표의 모든 파티션이 같은 구조가 됩니다. 적재 표는 파티션이 없는 일반 표여야 합니다. '
         '적재 표의 행이 그 파티션 범위에 맞는지도 검사해, 범위 밖 행(예: 11월 주문)이 하나라도 있으면 거절합니다.')

b.fill('요약 표를 매일 더하기',
       '요약 표 sales_month 에 어제 주문만 집계해 더합니다. 이미 있는 (ym, status) 는 값을 더하고, 없으면 새로 넣습니다. 빈칸을 채우세요.',
       '기본 키가 겹칠 때 오류 대신 갱신하는 INSERT 구문과, 넣으려던 값을 가리키는 함수입니다.',
       "INSERT INTO sales_month (ym, status, cnt, total)\nSELECT DATE_FORMAT(created_at, '%Y-%m'), status, COUNT(*), SUM(amount)\nFROM orders WHERE created_at >= CURDATE() - INTERVAL 1 DAY AND created_at < CURDATE()\nGROUP BY 1, 2\n"
       "ON DUPLICATE KEY {0} cnt = cnt + {1}(cnt), total = total + {1}(total);",
       ['UPDATE', 'REPLACE', 'IGNORE', 'VALUES', 'NEW', 'OLD'], [0, 3],
       '`INSERT ... ON DUPLICATE KEY UPDATE` 는 기본 키(ym, status)가 겹치면 그 행을 갱신합니다. `VALUES(cnt)` 는 이번에 넣으려던 값(어제 건수)을 가리킵니다. `REPLACE` 는 기존 행을 지우고 새로 넣어 누적값이 사라지고, `IGNORE` 는 겹치는 행을 버립니다. '
       '어제 몫만 읽으므로 created_at 인덱스가 있으면 하루치만 읽습니다. 같은 날을 두 번 돌리면 두 번 더해지므로, 배치는 "어느 날까지 반영했는지"를 따로 기록해 두고 돕니다. Oracle 에서는 MERGE 문으로 같은 일을 합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''mariadb shop -e "CREATE TABLE sales_month (ym CHAR(7) NOT NULL, status CHAR(1) NOT NULL, cnt INT NOT NULL, total BIGINT NOT NULL, PRIMARY KEY (ym, status))"
mariadb shop -e "INSERT INTO sales_month $(cat ~/tune/q1.sql)"

# 집계해 둔 표를 읽게 바꾼다
```edit /root/tune/q1.sql
-SELECT DATE_FORMAT(created_at, '%Y-%m') AS ym, status, COUNT(*) AS cnt, SUM(amount) AS total FROM orders GROUP BY ym, status ORDER BY ym, status;
+SELECT ym, status, cnt, total FROM sales_month ORDER BY ym, status;
```

mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q1.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -8   # 합 약 60

# 이후 새 주문은 밤마다 어제 몫만 집계해 INSERT ... ON DUPLICATE KEY UPDATE cnt = cnt + VALUES(cnt), total = total + VALUES(total) 로 더한다''',
})

if __name__ == '__main__':
    preview(b)
