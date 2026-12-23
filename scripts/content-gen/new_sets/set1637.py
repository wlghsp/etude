import sys, os, hashlib; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put, shq, save_ref, same_result, reads_below, one_select, body_of
# 세트 1637: 계획 밖에서 진단하기 실습 4 (SQL 튜닝 단원 170, 1626 뒤. 실습 비율 보강 두 번째 바퀴). docs/specs/spec_sql_tuning_category.md
# 데이터: sqlt_lab.SHOP. etude-linux-db(MariaDB 10.6.23)에서 잰 값(2026-12-18):
#  1 워크로드 7문장(app.sql) 뒤 INDEX_STATISTICS: ix_cust·ix_created·ix_status_created·ix_phone 만 읽힘. ix_amount(amount + 0)·ix_memo(LIKE '%..')·ix_region(쿼리 없음)은 0
#  2 LEFT JOIN 의 오른쪽 표 조건이 WHERE 에 있어 SHOW WARNINGS 에 join 으로 바뀜. 12/19 이후 주문 1430 건 중 357 건만 나옴. ON 으로 옮기면 1430,
#    (k.used = 0 OR k.id IS NULL) 은 1310 이라 틀림
#  3 SELECT 목록의 저장 함수 coupon_of 가 인덱스 없는 coupons 를 행마다 풀 스캔. EXPLAIN 은 orders 한 줄뿐, Handler 합 4346687 / coupons (cust_id) 인덱스 5279. 한도 20000
#  4 감사 트리거가 (Handler_write 1430) memo 만 바꾸는 UPDATE 에도 행마다 order_audit 에 기록(1430 건). IF NEW.status <> OLD.status 로 0 건. 상태 변경(498575, A→C, paid 1443)과 490027·490050 의 B→D(결제 0·1102)는 그대로 기록돼야 함

USED = ['ix_cust', 'ix_created', 'ix_status_created', 'ix_phone']
IDX = ("mariadb -N -e \"SELECT table_name, GROUP_CONCAT(CONCAT(index_name, ':', column_name) ORDER BY index_name, seq_in_index) "
       "FROM information_schema.statistics WHERE table_schema='shop' AND table_name IN ('orders', 'customers'){} GROUP BY table_name ORDER BY table_name\" | tr '\\t\\n' ':;'")
IDX_ALL = 'customers:ix_phone:phone,PRIMARY:id;orders:ix_created:created_at,ix_cust:cust_id,ix_status_created:status,ix_status_created:created_at,PRIMARY:id;'
IDX_USED = 'customers:ix_phone:phone;orders:ix_created:created_at,ix_cust:cust_id,ix_status_created:status,ix_status_created:created_at;'
APP = ("SELECT id, amount, created_at FROM orders WHERE cust_id = 777 ORDER BY created_at;\n"
       "SELECT COUNT(*) FROM orders WHERE created_at >= '2026-12-20';\n"
       "SELECT id, cust_id FROM orders WHERE status = 'E' AND created_at >= '2026-12-01' ORDER BY id;\n"
       "SELECT id, name FROM customers WHERE phone = '01006153063';\n"
       "SELECT id, amount FROM orders WHERE amount + 0 > 9960 ORDER BY id;\n"
       "SELECT id, memo FROM orders WHERE memo LIKE '%77777' ORDER BY id;\n"
       "SELECT grade, COUNT(*) FROM customers GROUP BY grade;\n")
BASE1 = (SHOP + "CREATE INDEX ix_cust ON orders (cust_id); CREATE INDEX ix_created ON orders (created_at); CREATE INDEX ix_status_created ON orders (status, created_at); "
         "CREATE INDEX ix_amount ON orders (amount); CREATE INDEX ix_memo ON orders (memo); "
         "CREATE INDEX ix_region ON customers (region); CREATE INDEX ix_phone ON customers (phone); " + ANALYZED('orders', 'customers'))


def unchanged(path, query):
    """파일의 쿼리(주석 줄·끝 세미콜론 제외)가 처음 준 것과 글자까지 같은지."""
    return f"[ \"$(printf '%s' \"{body_of(path)}\" | md5sum | cut -c1-32)\" = {hashlib.md5(query.encode()).hexdigest()} ]"


COUPONS = ("CREATE TABLE coupons (id INT PRIMARY KEY, cust_id INT NOT NULL, code VARCHAR(12) NOT NULL, used TINYINT NOT NULL) ENGINE=InnoDB; "
           "INSERT INTO coupons SELECT seq, (seq * 3) % 50000, CONCAT('K', seq), seq % 4 = 0 FROM seq_0_to_19999; ")
Q2 = ("SELECT o.id, o.cust_id, k.code FROM orders o LEFT JOIN coupons k ON k.cust_id = o.cust_id "
      "WHERE o.created_at >= '2026-12-19' AND k.used = 0 ORDER BY o.id")
REF2 = ("SELECT o.id, o.cust_id, k.code FROM orders o LEFT JOIN coupons k ON k.cust_id = o.cust_id AND k.used = 0 "
        "WHERE o.created_at >= '2026-12-19' ORDER BY o.id")
BASE2 = SHOP + "CREATE INDEX ix_created ON orders (created_at); " + COUPONS + "CREATE INDEX ix_cust ON coupons (cust_id); " + ANALYZED('orders', 'coupons')

FUNC = ("DELIMITER //\nCREATE FUNCTION coupon_of(p INT) RETURNS VARCHAR(12) READS SQL DATA\nBEGIN\n"
        "  RETURN (SELECT code FROM coupons WHERE cust_id = p AND used = 0 LIMIT 1);\nEND//\nDELIMITER ;\n")
Q3 = "SELECT id, cust_id, coupon_of(cust_id) AS coupon FROM orders WHERE status = 'E' AND created_at >= '2026-12-01' ORDER BY id"
BASE3 = SHOP + "CREATE INDEX ix_status ON orders (status); " + COUPONS + ANALYZED('orders', 'coupons') + "\n" + FUNC

TRIG = ("DELIMITER //\nCREATE TRIGGER orders_audit AFTER UPDATE ON orders FOR EACH ROW\nBEGIN\n"
        "  INSERT INTO order_audit (order_id, old_status, new_status, paid)\n"
        "  VALUES (NEW.id, OLD.status, NEW.status, (SELECT COALESCE(SUM(amount), 0) FROM payments WHERE order_id = NEW.id));\nEND//\nDELIMITER ;\n")
FIXED = ("DROP TRIGGER orders_audit;\nDELIMITER //\nCREATE TRIGGER orders_audit AFTER UPDATE ON orders FOR EACH ROW\nBEGIN\n"
         "  IF NEW.status <> OLD.status THEN\n"
         "    INSERT INTO order_audit (order_id, old_status, new_status, paid)\n"
         "    VALUES (NEW.id, OLD.status, NEW.status, (SELECT COALESCE(SUM(amount), 0) FROM payments WHERE order_id = NEW.id));\n"
         "  END IF;\nEND//\nDELIMITER ;\n")
BASE4 = (SHOP + "CREATE INDEX ix_created ON orders (created_at); "
         "CREATE TABLE payments (id INT PRIMARY KEY, order_id INT NOT NULL, amount INT NOT NULL, KEY ix_order (order_id)) ENGINE=InnoDB; "
         "INSERT INTO payments SELECT seq, seq * 25, 1000 + seq % 500 FROM seq_1_to_20000; "
         "CREATE TABLE order_audit (id INT PRIMARY KEY AUTO_INCREMENT, order_id INT NOT NULL, old_status CHAR(1) NOT NULL, new_status CHAR(1) NOT NULL, "
         "paid INT NOT NULL, at DATETIME NOT NULL DEFAULT NOW()) ENGINE=InnoDB; " + ANALYZED('orders', 'payments') + "\n" + TRIG)
U4C = "UPDATE orders SET status = 'C' WHERE id = 498575"
U4D = "UPDATE orders SET status = 'D', memo = CONCAT(memo, '*') WHERE id IN (490027, 490050)"
U4 = "UPDATE orders SET memo = CONCAT(memo, '*') WHERE created_at >= '2026-12-19'"


def audit_after(stmt):
    """stmt 를 트랜잭션 안에서 실행하고 order_audit 에 새로 생긴 행을 old:new:paid 로 늘어놓은 뒤 되돌린다. 실패하면 빈 값."""
    sql = (f"START TRANSACTION; SET @m = (SELECT COALESCE(MAX(id), 0) FROM order_audit); {stmt}; "
           "SELECT CONCAT('n=', COUNT(*), ' ', COALESCE(GROUP_CONCAT(CONCAT(old_status, new_status, paid) ORDER BY order_id), '-')) FROM order_audit WHERE id > @m; ROLLBACK;")
    return f"mariadb -N shop -e {shq(sql)} 2>/dev/null | sed -n 's/^n=//p'"


b = SetBuilder(1637, '실행계획 읽기 실습 4: 계획 밖에서 진단하기 — 안 쓰는 인덱스, 내부 조인으로 바뀐 LEFT JOIN, 함수 안의 풀 스캔, 쓸데없이 도는 트리거',
               'EXPLAIN 한 줄만 봐서는 보이지 않는 문제 넷을 다른 도구로 찾아 고칩니다. 인덱스별 사용 통계로 아무도 쓰지 않는 인덱스를 골라 지우고, '
               '옵티마이저가 고쳐 쓴 쿼리를 보고 사라진 행을 되찾고, 계획에 나오지 않는 저장 함수 안의 풀 스캔과 트리거가 하는 일을 카운터로 잡아냅니다.',
               'linux-db', 'SQL 튜닝', 170, 50, '🔦',
               [{"title": "User Statistics (INDEX_STATISTICS)", "url": "https://mariadb.com/kb/en/user-statistics/"},
                {"title": "EXPLAIN EXTENDED 와 SHOW WARNINGS", "url": "https://mariadb.com/kb/en/explain/"},
                {"title": "Outer Join Simplification", "url": "https://mariadb.com/kb/en/outer-joins/"},
                {"title": "CREATE TRIGGER", "url": "https://mariadb.com/kb/en/create-trigger/"}], 1637)
b.use_case = '인덱스가 너무 많아 쓰기가 느리거나, 계획은 멀쩡한데 쿼리가 느리거나 결과가 모자랄 때'

b.nt('아무도 쓰지 않는 인덱스 지우기',
     '`shop.orders` 와 `shop.customers` 에 보조 인덱스가 일곱 개 있어 쓰기가 느려졌습니다. 앱이 실제로 보내는 쿼리는 `~/tune/app.sql` 의 일곱 문장이 전부입니다.\n\n'
     '**app.sql 이 한 번도 쓰지 않는 보조 인덱스를 모두 지우세요.** 쓰는 인덱스는 이름과 열을 그대로 두고, 새 인덱스는 만들지 않습니다.\n\n'
     '이름에 열 이름이 들어 있다고 그 열을 쓰는 쿼리가 인덱스를 쓰는 것은 아닙니다. MariaDB 의 사용자 통계(`userstat`)를 켜면 인덱스마다 읽은 행 수가 '
     '`information_schema.INDEX_STATISTICS` 에 쌓입니다.',
     '`SET GLOBAL userstat = 1` 로 켜고 `FLUSH INDEX_STATISTICS` 로 비운 뒤 app.sql 을 한 번 돌리면, 목록에 없는 인덱스가 안 쓰인 것입니다. '
     '문장마다 EXPLAIN 의 key 를 확인해도 같은 답이 나옵니다. 운영에서는 하루치 이상 쌓아 보고 판단합니다.',
     "cd ~/tune\nmariadb -e \"SET GLOBAL userstat = 1; FLUSH INDEX_STATISTICS\"\nmariadb shop < app.sql > /dev/null\n"
     "mariadb -e \"SELECT table_name, index_name, rows_read FROM information_schema.INDEX_STATISTICS WHERE table_schema = 'shop'\"\n"
     "# 읽힌 것: ix_cust, ix_created, ix_status_created, ix_phone (PRIMARY 는 보조 인덱스가 아님)\n"
     "mariadb shop -e \"SHOW INDEX FROM orders; SHOW INDEX FROM customers\"\n"
     "# amount + 0 은 열에 계산이 걸려, LIKE '%77777' 은 앞이 열려 있어 범위 탐색에 못 쓰고, 옵티마이저도 PK 를 훑는 쪽을 골랐다. region 으로 찾는 쿼리는 없다\n"
     "mariadb shop -e \"DROP INDEX ix_amount ON orders; DROP INDEX ix_memo ON orders; DROP INDEX ix_region ON customers\"\n"
     "mariadb -e \"SET GLOBAL userstat = 0\"",
     SETUP(BASE1) + '; ' + put('/root/tune/app.sql', APP),
     [chk('app.sql 이 쓰는 인덱스는 이름과 열이 그대로다',
          f"[ \"$({IDX.format(' AND index_name IN (' + ', '.join(repr(i) for i in USED) + ')')})\" = '{IDX_USED}' ]"),
      chk('쓰지 않는 보조 인덱스를 모두 지우고 새로 만들지 않았다', f"[ \"$({IDX.format('')})\" = '{IDX_ALL}' ]")])

b.nt('LEFT JOIN 인데 행이 사라졌다',
     f'12월 19일 이후 주문을 모두 보여 주고, 쓰지 않은 쿠폰이 있는 고객이면 쿠폰 코드를 붙이는 보고서 `~/tune/q2.sql` 입니다.\n\n```sql\n{Q2};\n```\n\n'
     '주문은 1430 건인데 보고서에는 357 건만 나옵니다. `EXPLAIN EXTENDED` 뒤에 `SHOW WARNINGS` 를 실행하면 옵티마이저가 고쳐 쓴 쿼리가 보입니다. '
     '무엇이 바뀌었는지 확인하고, `~/tune/q2.sql` 을 **12월 19일 이후 주문이 모두 나오고, 쓰지 않은 쿠폰이 있을 때만 코드가 붙게** 고치세요.',
     'LEFT JOIN 으로 짝이 없는 주문은 k 의 열이 모두 NULL 인 채로 남습니다. 그 행에 WHERE 의 `k.used = 0` 을 대면 어떻게 될까요? 쿠폰을 이미 쓴 고객의 주문도 남아야 합니다.',
     "cd ~/tune\nmariadb shop -e \"EXPLAIN EXTENDED $(cat q2.sql) SHOW WARNINGS\"   # from orders o join coupons k: LEFT 가 사라졌다\n"
     "# 오른쪽 표 조건이 WHERE 에 있으면 NULL 로 채운 행이 모두 걸러지므로, 옵티마이저는 내부 조인으로 바꾼다\n"
     f"cat > q2.sql <<'EOF'\n{REF2};\nEOF\nmariadb shop -N -e \"$(cat q2.sql)\" | wc -l   # 1430",
     SETUP(BASE2, save_ref('q2', REF2)) + '; ' + put('/root/tune/q2.sql', Q2 + ';\n'),
     [chk('q2.sql 이 SELECT 한 문장이다', one_select('/root/tune/q2.sql')),
      chk('12월 19일 이후 주문이 모두 나오고 쓰지 않은 쿠폰 코드만 붙는다', same_result('/root/tune/q2.sql', 'q2'))])

b.nt('계획에 안 보이는 함수 안의 풀 스캔',
     f'`~/tune/q3.sql` 은 12월의 E 상태 주문 269 건에 고객의 쿠폰 코드를 붙입니다.\n\n```sql\n{Q3};\n```\n\n'
     'EXPLAIN 에는 orders 한 줄만 나오고 5천 행을 예상하는데, 실제로 읽은 행(`FLUSH STATUS` 뒤 `Handler_read%` 합)은 4백만이 넘습니다. '
     '`coupon_of` 는 저장 함수이고, EXPLAIN 은 함수 안에서 실행되는 쿼리를 보여 주지 않습니다.\n\n'
     '**q3.sql 은 그대로 두고** 결과는 같게, 실제로 읽은 행이 **20000 미만**이 되게 하세요.',
     '`SHOW CREATE FUNCTION coupon_of` 로 함수 본문을 보고, 그 안의 SELECT 를 따로 EXPLAIN 해 보세요. 함수는 결과 행마다 한 번씩 불립니다.',
     f"cd ~/tune\nmariadb shop -e \"FLUSH STATUS; $(cat q3.sql) SHOW SESSION STATUS LIKE 'Handler_read%'\" | tail -7   # 4백만\n"
     "mariadb shop -e \"SHOW CREATE FUNCTION coupon_of\\G\"\n"
     "mariadb shop -e \"EXPLAIN SELECT code FROM coupons WHERE cust_id = 777 AND used = 0 LIMIT 1\"   # ALL: 2만 행. 269번 불리면 4백만 넘게\n"
     "mariadb shop -e \"CREATE INDEX ix_cust ON coupons (cust_id)\"\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q3.sql) SHOW SESSION STATUS LIKE 'Handler_read%'\" | tail -7   # 5천여",
     SETUP(BASE3, save_ref('q3', Q3)) + '; ' + put('/root/tune/q3.sql', Q3 + ';\n'),
     [chk('q3.sql 의 쿼리를 바꾸지 않았다', unchanged('/root/tune/q3.sql', Q3)),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q3.sql', 'q3')),
      chk('실제로 읽은 행이 20000 미만이다', reads_below('/root/tune/q3.sql', 20000))])

b.nt('메모 한 줄 고쳤는데 감사 기록이 쌓인다',
     f'`orders` 의 트리거 `orders_audit` 는 **주문 상태가 바뀔 때** 바뀌기 전후 상태와 결제 합을 `order_audit` 에 남기려고 만든 것입니다. '
     f'그런데 메모만 고치는 이 UPDATE 를 실행하면 EXPLAIN 은 orders 의 범위 하나만 보여 주는데도 `order_audit` 에 1430 행이 쌓입니다.\n\n```sql\n{U4};\n```\n\n'
     '**트리거를 고쳐서** 상태가 바뀌지 않는 UPDATE 는 기록을 남기지 않고, 상태가 바뀌면 지금처럼 바뀌기 전후 상태와 결제 합을 한 행 남기게 하세요. '
     '트리거를 없애면 안 됩니다. 채점은 UPDATE 를 트랜잭션 안에서 실행하고 되돌립니다.',
     '`SHOW TRIGGERS` 나 `SHOW CREATE TRIGGER orders_audit` 로 본문을 보세요. 트리거는 UPDATE 가 건드린 행마다 돌고, `Handler_write` 카운터에 그 흔적이 남습니다. '
     '트리거는 고칠 수 없어서 DROP 하고 다시 만듭니다. 본문에 세미콜론이 있으니 파일에 `DELIMITER` 를 바꿔 쓰고 `mariadb shop < 파일` 로 넣으세요.',
     "mariadb shop -e \"FLUSH STATUS; START TRANSACTION; UPDATE orders SET memo = CONCAT(memo, '*') WHERE created_at >= '2026-12-19'; "
     "SHOW SESSION STATUS LIKE 'Handler_write'; ROLLBACK\"   # 1430: 바꾼 행마다 감사 행을 쓴다\n"
     "mariadb shop -e \"SHOW CREATE TRIGGER orders_audit\\G\"\n"
     f"cat > ~/tune/trigger.sql <<'EOF'\n{FIXED}EOF\nmariadb shop < ~/tune/trigger.sql",
     SETUP(BASE4),
     [chk('메모만 바꾸는 UPDATE 는 감사 기록을 남기지 않는다', f"[ \"$({audit_after(U4)})\" = '0 -' ]"),
      chk('상태를 바꾸면 바뀌기 전후 상태와 결제 합을 한 행 남긴다',
          f"[ \"$({audit_after(U4C)})\" = '1 AC1443' ]"),
      chk('상태와 메모를 함께 바꾼 여러 행도 행마다 기록한다', f"[ \"$({audit_after(U4D)})\" = '2 BD0,BD1102' ]")])

b.choice('WHERE 에 오른쪽 표 조건을 쓰면',
         '`a LEFT JOIN b ON b.a_id = a.id WHERE b.flag = 1` 을 옵티마이저가 `a JOIN b` 로 바꿔 실행했습니다. 바꿔도 되는 까닭으로 맞는 것은?',
         '짝이 없는 a 행에서 b 의 열은 어떤 값인가요? 그 값에 `= 1` 을 대 보세요.',
         ['짝이 없어 b 열이 NULL 인 행은 b.flag = 1 이 참이 아니라 어차피 걸러지므로 내부 조인과 결과가 같다',
          'b 에 a_id 인덱스가 있으면 옵티마이저는 LEFT JOIN 을 더 빠른 내부 조인으로 바꾸도록 정해져 있다',
          'LEFT JOIN 은 b 를 먼저 읽을 수 없어서, 실행 순서를 자유롭게 고르려고 결과를 조금 바꾸는 것을 허용한다',
          'b.flag 가 NOT NULL 열이라 NULL 이 생길 수 없으므로 짝이 없는 a 행도 내부 조인으로 찾을 수 있다'],
         0,
         'LEFT JOIN 이 짝 없는 a 행을 남기면 b 의 열은 모두 NULL 이고, `NULL = 1` 은 참이 아니라 WHERE 에서 걸러집니다. 결국 짝이 있는 행만 남으니 내부 조인과 결과가 같고, '
         '옵티마이저는 조인 순서를 자유롭게 고르려고 내부 조인으로 바꿉니다(outer join simplification). 결과를 바꾸지 않는 변환일 뿐이고, 인덱스 유무와는 관계없습니다. '
         '열이 NOT NULL 이어도 짝이 없을 때 채우는 값은 NULL 입니다. 짝 없는 행을 남기려면 조건을 ON 으로 옮기고, 그 고쳐 쓴 모습은 `EXPLAIN EXTENDED` 뒤 `SHOW WARNINGS` 에서 확인합니다.')

b.fill('인덱스마다 읽은 행 세기',
       '안 쓰는 인덱스를 찾으려고 사용자 통계를 켜고, 인덱스별 읽은 행 수를 보는 명령을 완성하세요.',
       '설정 이름과 information_schema 표 이름입니다.',
       "SET GLOBAL {0} = 1;\n-- 앱이 한동안 돈 뒤\nSELECT table_name, index_name, rows_read FROM information_schema.{1} WHERE table_schema = 'shop';",
       ['userstat', 'INDEX_STATISTICS', 'performance_schema', 'TABLE_STATISTICS'], [0, 1],
       '`userstat` 을 켜면 MariaDB 가 표·인덱스·사용자별 통계를 모읍니다. `INDEX_STATISTICS` 는 인덱스마다 읽은 행 수, `TABLE_STATISTICS` 는 표마다 읽고 바꾼 행 수입니다. '
       '`performance_schema` 는 서버를 다시 시작해야 켜지는 별도 기능입니다. 통계는 켠 뒤부터만 쌓이므로 한 달에 한 번 도는 배치가 쓰는 인덱스까지 보려면 그만큼 오래 모아야 합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    2: '''mariadb shop -e "EXPLAIN EXTENDED $(cat ~/tune/q2.sql) SHOW WARNINGS"   # from orders o join coupons k: LEFT 가 사라졌다
# 오른쪽 표 조건이 WHERE 에 있으면 NULL 로 채운 행이 모두 걸러지므로, 옵티마이저는 내부 조인으로 바꾼다

# k.used = 0 을 WHERE 에서 ON 으로 옮긴다. ON 에 두면 쿠폰이 없는 주문도 남고 코드만 비어 나온다
```edit /root/tune/q2.sql
-SELECT o.id, o.cust_id, k.code FROM orders o LEFT JOIN coupons k ON k.cust_id = o.cust_id WHERE o.created_at >= '2026-12-19' AND k.used = 0 ORDER BY o.id;
+SELECT o.id, o.cust_id, k.code FROM orders o LEFT JOIN coupons k ON k.cust_id = o.cust_id AND k.used = 0 WHERE o.created_at >= '2026-12-19' ORDER BY o.id;
```

mariadb shop -N -e "$(cat ~/tune/q2.sql)" | wc -l   # 1430''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    4: dict(file='/root/tune/trigger.sql', runs=['mariadb shop < ~/tune/trigger.sql'], mark='--', desc=[('채점은 UPDATE 를 트랜잭션', '고친 파일을 `mariadb shop < ~/tune/trigger.sql` 로 넣으면 트리거가 새로 만들어집니다. 채점은 UPDATE 를 트랜잭션')], hint='`SHOW CREATE TRIGGER orders_audit\\G` 로 지금 본문을 볼 수 있습니다. 트리거는 UPDATE 가 건드린 행마다 돌고, 그 안에서는 `OLD.열` 이 바뀌기 전 값, `NEW.열` 이 바뀐 뒤 값입니다. 조건은 `IF 조건 THEN ... END IF;` 로 적습니다.', end='바꾼 행마다 도는 트리거는 EXPLAIN 에 나오지 않는다. UPDATE 가 까닭 없이 느리면 SHOW TRIGGERS 를 본다', code=r'''
DROP TRIGGER IF EXISTS orders_audit;
DELIMITER //
CREATE TRIGGER orders_audit AFTER UPDATE ON orders FOR EACH ROW
BEGIN
  #[ 상태가 바뀌었을 때만 아래 INSERT 를 하게 IF 로 시작한다. 바뀌기 전 값은 OLD.열, 바뀐 뒤 값은 NEW.열 이다
  #> 메모만 바뀐 행은 두 값이 같으니 아래를 건너뛴다
  IF NEW.status <> OLD.status THEN
  #]
    INSERT INTO order_audit (order_id, old_status, new_status, paid)
    VALUES (NEW.id, OLD.status, NEW.status, (SELECT COALESCE(SUM(amount), 0) FROM payments WHERE order_id = NEW.id));
  #[ IF 를 닫는다
  #> IF 는 END IF; 로 끝난다
  END IF;
  #]
END//
DELIMITER ;
'''),
})

if __name__ == '__main__':
    preview(b)
