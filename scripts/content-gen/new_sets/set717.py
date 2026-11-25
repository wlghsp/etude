import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 717: SQL 데이터 바꾸기 실습 2 (단원 45 "SQL 3 · 데이터 바꾸기" 의 세 번째 실습 짝). 앞선 짝은 set367, set561(일부), set687.
# 비교한 세트(데이터베이스 분야 터미널·퀴즈 전체 + 형제 세트 set64x~set707 제목):
#  - 367(INSERT·UPDATE·DELETE 한 행/여러 행, 트랜잭션, INSERT ... SELECT 로 '그대로 복사')
#  - 687(UPDATE ... JOIN 스테이징 가격, 서브쿼리 DELETE, 최근 5건 남기기, UPDATE ... ORDER BY LIMIT 큐, 카운터 누적 ON DUPLICATE KEY UPDATE,
#        INSERT IGNORE 가져오기, --safe-updates, DELETE ... RETURNING / 퀴즈: REPLACE 부작용, 카운터 업서트 빈칸, UPDATE 안전 절차 순서)
#  - 561(오래된 행 배치 삭제, CSV 내보내기·가져오기), 637/638(동시성: 원자적 갱신, FOR UPDATE, UNIQUE 멱등 주문, SKIP LOCKED), 159/333(개념 퀴즈),
#    657/675/706(조회 쿼리: NULL 처리, 집계, 문자열 정렬), 665/707(운영 설정), 502/557/558(트랜잭션·격리·락)
# 이 세트의 새 각도(687 과 겹치지 않게 '문장 안의 평가 규칙'과 '표 모양이 서로 다른 데이터 옮기기'에 초점):
#  1 열 순서·개수가 다른 보관 표로 옮기기: 열 목록을 맞춘 INSERT ... SELECT + 같은 조건의 DELETE (367 은 같은 모양 표로 복사만, 지우기 없음)
#  2 부모 행 + 자식 행 한 묶음 INSERT: LAST_INSERT_ID() 는 다음 INSERT 가 바꾸므로 변수에 담기 (687/637 에 없음)
#  3 두 열의 값을 서로 맞바꾸기: UPDATE 의 SET 은 왼쪽부터 차례로 적용돼 SET a=b, b=a 는 맞바꿈이 아님
#  4 UNIQUE 순번 한 칸씩 밀고 끼워 넣기: UPDATE ... ORDER BY pos DESC 가 필요한 이유 (687 의 ORDER BY LIMIT 은 큐 고르기)
#  5 오래된 이벤트가 늦게 와도 최신 값만 남기는 업서트: ON DUPLICATE KEY UPDATE 의 대입 순서 함정 (687 은 카운터 누적)
#  6 키 없는 표에 '없는 것만' 넣기, 두 번 돌려도 같게: NOT EXISTS, NOT IN 이 NULL 한 행에 무너지는 함정 (687 의 IGNORE 는 UNIQUE 가 있는 표)
#  7 계정 합치기: UPDATE IGNORE 로 PK 충돌 행은 건너뛰고 남은 행 지우기 (687 의 INSERT IGNORE 는 INSERT)
#  8 빠진 날짜 행을 0 으로 채우기: INSERT ... WITH RECURSIVE (재귀 CTE 로 행 만들어 넣기, 706 등 조회 세트에도 없음)
# 객관식(다중 행 INSERT 의 LAST_INSERT_ID), 빈칸(ROW_COUNT), 순서(NOT NULL 열을 기존 표에 안전하게 추가)
# 모든 터미널 문제는 687 과 같은 방식으로 채점: SQL 을 /tmp/qN.sql 로 저장 -> DML 전용 계정(chkdml, --binary-mode)으로 '처음 데이터'와 '다른 데이터'에서 각각 실행해
#  정답 SQL 을 실행한 결과 표 상태와 비교. \! 같은 클라이언트 명령은 막고 정답·임시 파일은 검사 뒤 지운다.

def put(path, text): return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"
def esc(v): return 'NULL' if v is None else (str(v) if isinstance(v, int) else "'" + v + "'")
def rows(t, data, cols=''): return f"INSERT INTO {t} {cols} VALUES " + ','.join('(' + ','.join(esc(v) for v in r) + ')' for r in data) + ';'
HEAD = ("CREATE USER IF NOT EXISTS 'chkdml'@'localhost'; GRANT SELECT,INSERT,UPDATE,DELETE,CREATE TEMPORARY TABLES ON shop.* TO 'chkdml'@'localhost'; "
        "DROP DATABASE IF EXISTS shop; CREATE DATABASE shop CHARACTER SET utf8mb4; USE shop; ")
TABLES = "SELECT table_name FROM information_schema.tables WHERE table_schema='shop' ORDER BY 1; "
GUARD = r'^[[:space:]]*\\[!.]'

def grade(qf, inits, ref, dump, times=1, extra=''):
    """inits 의 각 데이터로 되돌려 정답 SQL(ref)과 학습자 SQL(qf, times 번 실행)을 돌리고 dump 결과를 비교한다"""
    pre = f"if grep -Eiq '{GUARD}' {qf}; then rm -f /tmp/.c_*; exit 1; fi; " + extra + put('/tmp/.c_ref.sql', ref) + '; ' + put('/tmp/.c_dump.sql', TABLES + dump) + '; '
    body = ''
    for init in inits:
        body += put('/tmp/.c_init.sql', HEAD + init) + '; '
        body += "mariadb < /tmp/.c_init.sql && mariadb -N shop < /tmp/.c_dump.sql > /tmp/.c_i.out; mariadb -N shop < /tmp/.c_ref.sql > /tmp/.c_b.out 2>/dev/null; mariadb -N shop < /tmp/.c_dump.sql >> /tmp/.c_b.out; "
        body += "mariadb < /tmp/.c_init.sql; "
        for _ in range(times):
            body += f"timeout 5 mariadb --binary-mode -uchkdml -N shop < {qf} > /dev/null 2>&1; "
        body += ": > /tmp/.c_a.out; mariadb -N shop < /tmp/.c_dump.sql >> /tmp/.c_a.out; "
    return pre, body
def check(label, qf, k, inits, ref, dump, **kw):
    pre, body = grade(qf, [inits[k]], ref, dump, **kw)
    restore = put('/tmp/.c_init.sql', HEAD + inits[0]) + '; mariadb < /tmp/.c_init.sql; '
    return chk(label, pre + body + '[ -s /tmp/.c_b.out ] && ! cmp -s /tmp/.c_i.out /tmp/.c_b.out && cmp -s /tmp/.c_a.out /tmp/.c_b.out; r=$?; ' + restore + 'rm -f /tmp/.c_*; [ $r = 0 ]')
def states(qf, inits, ref, dump, labels, **kw):
    return [check(labels[k], qf, k, inits, ref, dump, **kw) for k in range(len(inits))]
def setup(init): return DBUP + "; " + put('/tmp/.s_init.sql', HEAD + init) + "; mariadb < /tmp/.s_init.sql; rm -f /tmp/.s_init.sql; " + CLEAN
L2 = ['지금 데이터에서 결과 표가 정답과 같다', '다른 데이터로 바꿔도 결과 표가 정답과 같다']
def present(n): return chk('SQL 파일이 있다', f'[ -s /tmp/q{n}.sql ]')

b = SetBuilder(717, 'SQL 데이터 바꾸기 실습 2: 표 사이 옮기기, LAST_INSERT_ID, 값 맞바꾸기, 순번 밀기, 최신값만 남기는 업서트, 재귀 CTE 로 채우기',
               '데이터를 바꾸는 SQL 에서 자주 막히는 지점을 직접 풉니다. 열 모양이 다른 보관 표로 옮기며 지우기, 새 주문 번호를 받아 주문 항목 붙이기, 두 열의 값 맞바꾸기, UNIQUE 순번을 밀고 끼워 넣기, 늦게 도착한 옛 이벤트가 최신 값을 덮지 않는 업서트, NULL 이 낀 키 없는 표에 없는 것만 두 번 돌려도 안전하게 넣기, UPDATE IGNORE 로 계정 합치기, 빠진 날짜 행을 재귀 CTE 로 채우기까지 다룹니다. SQL 을 파일로 저장하면 채점이 처음 데이터와 다른 데이터에서 각각 실행해 정답과 결과 표를 비교합니다.',
               'linux-db', '데이터베이스', 45, 90, '🧩',
               [{"title": "INSERT ... SELECT", "url": "https://mariadb.com/kb/en/insert-select/"}, {"title": "LAST_INSERT_ID", "url": "https://mariadb.com/kb/en/last_insert_id/"}, {"title": "UPDATE", "url": "https://mariadb.com/kb/en/update/"}, {"title": "WITH (재귀 CTE)", "url": "https://mariadb.com/kb/en/with/"}], 717)
COMMON = '\n\n`shop` 데이터베이스에서 작업합니다. SQL 을 파일로 저장하면 채점이 **표를 처음 상태로 되돌린 뒤** 그 파일을 변경 권한만 가진 계정으로 실행해, 정답 SQL 을 실행한 결과 표와 비교합니다. 연습하다 데이터가 바뀌어도 걱정하지 마세요. 값을 손으로 적은 SQL 은 데이터가 달라지면 틀립니다.'

# ---- 1 archive move
def I1(tk, ar):
    return ("CREATE TABLE tickets (id INT PRIMARY KEY, subject VARCHAR(30), status VARCHAR(10) NOT NULL, closed_at DATETIME, assignee VARCHAR(10)) ENGINE=InnoDB; "
            "CREATE TABLE tickets_archive (ticket_id INT PRIMARY KEY, closed_at DATETIME, subject VARCHAR(30), status VARCHAR(10), archive_tag VARCHAR(10) NOT NULL DEFAULT 'a1125') ENGINE=InnoDB; "
            + rows('tickets', tk) + rows('tickets_archive', ar, '(ticket_id, closed_at, subject, status, archive_tag)'))
I1s = [I1([(1,'login error','closed','2026-09-30 23:59:59','kim'),(2,'slow page','open',None,'lee'),(3,'typo','closed','2026-10-01 00:00:00','kim'),(4,'billing','closed','2026-08-15 10:00:00',None),
           (5,'crash','closed','2026-07-01 09:30:00','park'),(6,'refund','open','2026-06-01 00:00:00','lee'),(7,'export','closed',None,'kim'),(8,'sso','closed','2026-09-01 12:00:00','lee')],
          [(101,'2026-05-01 00:00:00','old one','closed','a1001')]),
       I1([(31,'cache','closed','2026-02-02 02:02:02','han'),(32,'upload','open','2026-09-09 09:09:09','han'),(33,'dns','closed','2026-09-29 18:00:00',None),(34,'ssl','closed','2026-10-20 08:00:00','seo'),(35,'mail','closed','2026-01-15 13:00:00','seo')],
          [(7,'2026-03-03 00:00:00','legacy','closed','a1001'),(8,'2026-04-04 00:00:00','legacy2','closed','a1001')])]
R1 = ("INSERT INTO tickets_archive (ticket_id, closed_at, subject, status) SELECT id, closed_at, subject, status FROM tickets WHERE status = 'closed' AND closed_at < '2026-10-01 00:00:00'; "
      "DELETE FROM tickets WHERE status = 'closed' AND closed_at < '2026-10-01 00:00:00';")
D1 = "SELECT id, subject, status, IFNULL(closed_at,'~'), IFNULL(assignee,'~') FROM tickets ORDER BY id; SELECT ticket_id, IFNULL(closed_at,'~'), subject, status, archive_tag FROM tickets_archive ORDER BY ticket_id;"
b.nt('보관 표로 옮기기: 열 모양이 다른 표에 넣고 원본에서 지우기',
     '`tickets`(문의)에서 **`status` 가 `closed` 이고 `closed_at` 이 2026-10-01 00:00:00 보다 이전**인 문의를 `tickets_archive`(보관) 로 **옮기려** 합니다. 옮긴다는 것은 보관 표에 넣고 `tickets` 에서는 지운다는 뜻입니다. (열린 문의와 종료 시각이 비어 있는 문의는 그대로 둡니다.)\n\n두 표는 열 순서와 개수가 다릅니다. 보관 표의 `ticket_id` 는 원본의 `id`, 그리고 `closed_at`, `subject`, `status` 는 같은 값을 넣고, `archive_tag` 는 적지 않고 **기본값 그대로** 둡니다. (담당자 `assignee` 는 옮기지 않습니다.) 보관 표에 이미 있는 행은 건드리지 않습니다. 이 일을 하는 SQL 을 `/tmp/q1.sql` 에 저장하세요.' + COMMON,
     '두 표의 `DESCRIBE` 결과를 나란히 놓고 열이 어떻게 대응되는지 먼저 정리하세요. 값을 넣는 쪽과 지우는 쪽이 같은 대상을 가리켜야 하고, 순서가 뒤바뀌면 옮길 행을 잃습니다.',
     "cat > /tmp/q1.sql <<'EOF'\nINSERT INTO tickets_archive (ticket_id, closed_at, subject, status)\nSELECT id, closed_at, subject, status FROM tickets\nWHERE status = 'closed' AND closed_at < '2026-10-01 00:00:00';\nDELETE FROM tickets\nWHERE status = 'closed' AND closed_at < '2026-10-01 00:00:00';\nEOF\nmariadb shop < /tmp/q1.sql\nmariadb shop -e 'SELECT * FROM tickets; SELECT * FROM tickets_archive'\n\n# 열 목록 없이 SELECT * 로 넣으면 개수가 안 맞거나 열이 엇갈린다. 열 목록을 명시하면 archive_tag 는 기본값이 들어간다. 지우기를 먼저 하면 옮길 행이 사라진다(트랜잭션 안에서 두 문장을 묶으면 더 안전하다)",
     setup(I1s[0]), [present(1)] + states('/tmp/q1.sql', I1s, R1, D1, L2))

# ---- 2 LAST_INSERT_ID
def I2(orders, items, cart):
    return ("CREATE TABLE products (sku VARCHAR(10) PRIMARY KEY, price INT NOT NULL) ENGINE=InnoDB; "
            "CREATE TABLE orders (id INT AUTO_INCREMENT PRIMARY KEY, customer_id INT NOT NULL, ordered_at DATETIME NOT NULL, total INT NOT NULL DEFAULT 0) ENGINE=InnoDB; "
            "CREATE TABLE order_items (id INT AUTO_INCREMENT PRIMARY KEY, order_id INT NOT NULL, sku VARCHAR(10) NOT NULL, qty INT NOT NULL, unit_price INT NOT NULL, CONSTRAINT fk_oi FOREIGN KEY (order_id) REFERENCES orders(id)) ENGINE=InnoDB; "
            "CREATE TABLE cart (id INT AUTO_INCREMENT PRIMARY KEY, customer_id INT NOT NULL, sku VARCHAR(10) NOT NULL, qty INT NOT NULL) ENGINE=InnoDB; "
            + rows('products', [('PEN',1000),('INK',3000),('BAG',20000),('CUP',5000)]) + rows('orders', orders, '(id, customer_id, ordered_at, total)')
            + rows('order_items', items, '(id, order_id, sku, qty, unit_price)') + rows('cart', cart, '(customer_id, sku, qty)'))
I2s = [I2([(1,40,'2026-11-01 09:00:00',3000),(2,41,'2026-11-10 09:00:00',4000),(3,40,'2026-11-20 09:00:00',1000)], [(1,1,'INK',1,3000),(2,2,'CUP',1,5000),(3,2,'PEN',1,1000),(4,3,'PEN',1,1000)],
          [(42,'PEN',2),(7,'INK',1),(42,'BAG',1),(42,'CUP',3),(41,'PEN',9)]),
       I2([(10,45,'2026-10-05 09:00:00',6000),(11,46,'2026-10-06 09:00:00',3000)], [(7,10,'INK',2,3000),(9,11,'INK',1,3000)],
          [(46,'BAG',1),(42,'CUP',1),(42,'INK',4),(43,'PEN',5)])]
R2 = ("INSERT INTO orders (customer_id, ordered_at) VALUES (42, '2026-11-25 10:00:00'); SET @oid = LAST_INSERT_ID(); "
      "INSERT INTO order_items (order_id, sku, qty, unit_price) SELECT @oid, c.sku, c.qty, p.price FROM cart c JOIN products p ON p.sku = c.sku WHERE c.customer_id = 42; "
      "UPDATE orders SET total = (SELECT SUM(qty * unit_price) FROM order_items WHERE order_id = @oid) WHERE id = @oid; DELETE FROM cart WHERE customer_id = 42;")
D2 = ("SELECT id, customer_id, ordered_at, total FROM orders ORDER BY id; SELECT order_id, sku, qty, unit_price FROM order_items ORDER BY order_id, sku; "
      "SELECT customer_id, sku, qty FROM cart ORDER BY customer_id, sku;")
b.nt('장바구니를 주문으로: 새로 생긴 주문 번호를 받아 항목에 붙이기',
     '고객 **42번**이 결제했습니다. `cart` 에 담긴 그 고객의 상품을 새 주문으로 만드세요. 한 파일에 다음 일을 순서대로 합니다.\n\n1. `orders` 에 새 행을 넣습니다. `customer_id` 는 42, `ordered_at` 은 `2026-11-25 10:00:00` 입니다. (`id` 는 자동으로 붙는 번호이고 `total` 은 기본값 0 으로 둡니다.)\n2. 42번 고객의 장바구니 항목마다 `order_items` 에 행을 넣습니다. 방금 만든 주문의 번호, `sku`, `qty` 와 `products` 표의 현재 가격을 `unit_price` 로 적습니다.\n3. 그 주문의 `total` 을 항목의 `qty * unit_price` 합계로 채웁니다.\n4. 42번 고객의 장바구니 행을 지웁니다. (다른 고객 것은 그대로)\n\n주문 번호가 몇 번이 될지는 SQL 에 적을 수 없습니다. `/tmp/q2.sql` 에 저장하세요.' + COMMON,
     '방금 만든 행의 자동 번호를 알려 주는 함수가 있습니다. 그런데 그 값은 **마지막으로 번호를 만든 INSERT** 를 따라갑니다. 3번 단계에서 어떤 번호가 나오는지 직접 SELECT 로 찍어 보세요.',
     "cat > /tmp/q2.sql <<'EOF'\nINSERT INTO orders (customer_id, ordered_at) VALUES (42, '2026-11-25 10:00:00');\nSET @oid = LAST_INSERT_ID();\nINSERT INTO order_items (order_id, sku, qty, unit_price)\nSELECT @oid, c.sku, c.qty, p.price FROM cart c JOIN products p ON p.sku = c.sku WHERE c.customer_id = 42;\nUPDATE orders SET total = (SELECT SUM(qty * unit_price) FROM order_items WHERE order_id = @oid) WHERE id = @oid;\nDELETE FROM cart WHERE customer_id = 42;\nEOF\nmariadb shop < /tmp/q2.sql\nmariadb shop -e 'SELECT * FROM orders; SELECT * FROM order_items; SELECT * FROM cart'\n\n# order_items 를 넣고 나면 LAST_INSERT_ID() 는 항목의 첫 번호로 바뀐다. 그 뒤에 WHERE id = LAST_INSERT_ID() 를 쓰면 엉뚱한 주문을 고치거나 아무것도 못 고친다. 사용자 변수에 담아 두는 습관이 필요하다",
     setup(I2s[0]), [present(2)] + states('/tmp/q2.sql', I2s, R2, D2, L2))

# ---- 3 swap
def I3(data): return "CREATE TABLE contacts (id INT PRIMARY KEY, family_name VARCHAR(12), given_name VARCHAR(12), origin VARCHAR(10) NOT NULL, checked TINYINT NOT NULL DEFAULT 0) ENGINE=InnoDB; " + rows('contacts', data)
I3s = [I3([(1,'Kim','Minsu','crm',0),(2,'Jiyeon','Lee','csv-b',0),(3,'Seoyeon','Park','csv-b',0),(4,'Choi','Hana','csv-b',1),(5,'Dohyun',None,'csv-b',0),(6,'Han','Joon','web',0),(7,'Yuna','Shin','csv-b',0)]),
       I3([(11,'Taeho','Oh','csv-b',0),(12,'Song','Mina','csv-a',0),(13,'Gyeol','Yoon','csv-b',0),(14,'Baek','Sora','csv-b',1),(15,'Eunji','Jang','csv-b',0),(16,None,'Nam','csv-b',0)])]
R3 = "UPDATE contacts c JOIN (SELECT id, family_name f, given_name g FROM contacts) o ON o.id = c.id SET c.family_name = o.g, c.given_name = o.f, c.checked = 1 WHERE c.origin = 'csv-b' AND c.checked = 0;"
D3 = "SELECT id, IFNULL(family_name,'~'), IFNULL(given_name,'~'), origin, checked FROM contacts ORDER BY id;"
b.nt('성과 이름이 뒤바뀐 행: 두 열의 값을 서로 맞바꾸기',
     '`csv-b` 출처 파일에서 가져온 연락처는 `family_name`(성)과 `given_name`(이름)이 **서로 뒤바뀌어** 들어왔습니다. 아직 손보지 않은 행(`origin` 가 `csv-b` 이고 `checked` 가 0)만 두 열의 값을 맞바꾸고, 맞바꾼 행은 `checked` 를 1 로 표시하세요. 이름이 비어 있는(NULL) 행도 같은 규칙으로 맞바꿉니다. 이미 `checked = 1` 인 행과 다른 출처의 행은 그대로입니다.\n\n먼저 `UPDATE contacts SET family_name = given_name, given_name = family_name WHERE id = 2` 를 **연습용으로** 실행해 결과를 읽어 보세요. 그런 다음 올바른 SQL 을 `/tmp/q3.sql` 에 저장하세요. (연습 결과는 채점 때 처음 상태로 되돌아갑니다.)' + COMMON,
     'SET 에 적은 대입이 어떤 순서로, 어떤 값을 보고 실행되는지 연습 결과에서 읽어 내세요. 바꾸기 전의 값을 어딘가에 따로 들고 있어야 합니다. 같은 표를 한 번 더 가져와 쓰는 방법이 있습니다.',
     "cat > /tmp/q3.sql <<'EOF'\nUPDATE contacts c\nJOIN (SELECT id, family_name f, given_name g FROM contacts) o ON o.id = c.id\nSET c.family_name = o.g, c.given_name = o.f, c.checked = 1\nWHERE c.origin = 'csv-b' AND c.checked = 0;\nEOF\nmariadb shop < /tmp/q3.sql\nmariadb shop -e 'SELECT * FROM contacts'\n\n# MariaDB(MySQL) 의 단일 표 UPDATE 는 SET 을 왼쪽부터 차례로 적용하므로 family_name = given_name 뒤에는 given_name = family_name 이 이미 바뀐 값을 읽는다(둘 다 같은 값이 된다). 파생 표로 옛 값을 붙잡아 두거나 임시 표를 쓴다",
     setup(I3s[0]), [present(3)] + states('/tmp/q3.sql', I3s, R3, D3, L2))

# ---- 4 shift positions
def I4(data): return "CREATE TABLE menu_items (id INT PRIMARY KEY AUTO_INCREMENT, label VARCHAR(12) NOT NULL, pos INT NOT NULL, UNIQUE KEY uq_pos (pos)) ENGINE=InnoDB; " + rows('menu_items', data, '(id, label, pos)')
I4s = [I4([(10,'Users',3),(11,'Home',1),(12,'Help',5),(13,'Orders',2),(14,'Settings',4)]),
       I4([(3,'Home',1),(5,'Settings',2),(8,'Help',3),(9,'Billing',4)])]
R4 = ("SET @p = (SELECT pos FROM menu_items WHERE label = 'Settings'); UPDATE menu_items SET pos = pos + 1 WHERE pos >= @p ORDER BY pos DESC; "
      "INSERT INTO menu_items (label, pos) VALUES ('Reports', @p);")
D4 = "SELECT IF(label = 'Reports', 'new', id), label, pos FROM menu_items ORDER BY pos;"
b.nt('메뉴 중간에 끼워 넣기: UNIQUE 순번을 한 칸씩 밀기',
     '`menu_items` 의 `pos` 는 화면에 보이는 순서이고 **UNIQUE** 입니다(같은 번호가 둘이 될 수 없습니다). `label` 이 `Settings` 인 메뉴 **바로 앞**에 새 메뉴 `Reports` 를 끼워 넣으려 합니다. `Settings` 와 그 뒤의 메뉴는 모두 순번이 1씩 커져야 하고, `Reports` 가 `Settings` 의 원래 순번을 차지합니다. 앞쪽 메뉴는 그대로입니다.\n\n`Settings` 가 몇 번째인지는 SQL 에 적지 마세요. 순번을 미는 일과 끼워 넣는 일을 합친 SQL 을 `/tmp/q4.sql` 에 저장하세요.' + COMMON,
     '밀기만 먼저 따로 해 보고 어떤 오류가 나는지 읽으세요. 한 문장 안에서 행이 어떤 순서로 바뀌는지가 중요합니다. `Settings` 의 순번은 밀기 전에 알아 두어야 합니다.',
     "cat > /tmp/q4.sql <<'EOF'\nSET @p = (SELECT pos FROM menu_items WHERE label = 'Settings');\nUPDATE menu_items SET pos = pos + 1 WHERE pos >= @p ORDER BY pos DESC;\nINSERT INTO menu_items (label, pos) VALUES ('Reports', @p);\nEOF\nmariadb shop < /tmp/q4.sql\nmariadb shop -e 'SELECT * FROM menu_items ORDER BY pos'\n\n# UPDATE 는 행을 하나씩 바꾸고 UNIQUE 를 그때그때 검사한다. 작은 번호부터 +1 하면 다음 행의 번호와 부딪쳐 1062 가 난다. ORDER BY pos DESC 로 큰 번호부터 옮기면 빈자리로만 움직인다. 순번을 먼저 읽어 두지 않고 밀고 나면 Settings 의 위치를 잃는다",
     setup(I4s[0]), [present(4)] + states('/tmp/q4.sql', I4s, R4, D4, L2))

# ---- 5 last-write-wins upsert
def I5(st, ev):
    return ("CREATE TABLE device_status (device_id VARCHAR(10) PRIMARY KEY, state VARCHAR(10) NOT NULL, reported_at DATETIME NOT NULL, battery INT NOT NULL) ENGINE=InnoDB; "
            "CREATE TABLE status_events (id INT AUTO_INCREMENT PRIMARY KEY, device_id VARCHAR(10) NOT NULL, state VARCHAR(10) NOT NULL, reported_at DATETIME NOT NULL, battery INT NOT NULL) ENGINE=InnoDB; "
            + rows('device_status', st) + rows('status_events', ev, '(device_id, state, reported_at, battery)'))
I5s = [I5([('d1','ok','2026-11-25 08:00:00',90),('d2','ok','2026-11-25 09:00:00',70),('d3','low','2026-11-24 23:00:00',15)],
          [('d1','low','2026-11-25 10:00:00',60),('d1','ok','2026-11-25 09:30:00',65),('d1','warn','2026-11-25 07:00:00',95),('d2','ok','2026-11-25 08:59:59',71),('d4','warn','2026-11-25 06:30:00',99),('d4','ok','2026-11-25 06:00:00',100),('d3','ok','2026-11-24 05:00:00',100)]),
       I5([('a1','ok','2026-11-20 00:00:00',50),('a2','warn','2026-11-24 12:00:00',20)],
          [('a2','low','2026-11-24 11:00:00',25),('a1','warn','2026-11-22 00:00:00',45),('a1','low','2026-11-21 00:00:00',48),('a3','ok','2026-11-23 10:00:00',80),('a3','low','2026-11-25 01:00:00',77),('a3','warn','2026-11-24 01:00:00',78),('a2','ok','2026-11-24 11:30:00',19)])]
R5 = ("INSERT INTO device_status (device_id, state, reported_at, battery) SELECT device_id, state, reported_at, battery FROM status_events ORDER BY id "
      "ON DUPLICATE KEY UPDATE state = IF(VALUES(reported_at) > device_status.reported_at, VALUES(state), device_status.state), battery = IF(VALUES(reported_at) > device_status.reported_at, VALUES(battery), device_status.battery), reported_at = GREATEST(device_status.reported_at, VALUES(reported_at));")
D5 = "SELECT device_id, state, reported_at, battery FROM device_status ORDER BY device_id; SELECT COUNT(*) FROM status_events;"
b.nt('늦게 도착한 옛 보고가 최신 상태를 덮지 않게: 최신값만 남기는 업서트',
     '기기가 보낸 상태 보고가 `status_events` 에 쌓입니다. 네트워크 때문에 **옛 보고가 늦게 도착하는 일**이 있어 `id`(도착 순서)와 `reported_at`(보고 시각)의 순서가 같지 않습니다. 기기별 현재 상태 표 `device_status`(`device_id` 가 기본키)에 반영하세요.\n\n- 상태 표에 없는 기기는 새로 넣습니다.\n- 있는 기기는 **보고 시각이 저장된 `reported_at` 보다 더 늦은 보고**일 때만 `state`, `battery`, `reported_at` 을 그 보고의 값으로 바꿉니다. (세 열이 항상 같은 보고에서 와야 합니다.)\n- 한 기기의 보고가 여러 개면 그중 가장 늦은 것이 남아야 합니다. 같은 시각의 보고는 없습니다.\n\n`status_events` 는 지우거나 고치지 않습니다. `/tmp/q5.sql` 에 저장하세요.' + COMMON,
     '충돌하면 어떻게 할지를 문법으로 지정하는 INSERT 가 있습니다. 같은 문장 안에서 대입이 어떤 순서로 평가되는지, 앞에서 바꾼 열을 뒤의 식이 보게 되는지 작은 연습으로 확인해 보세요. 열 이름이 어느 표의 것인지 모호하다는 오류가 나면 메시지를 읽고 고치세요.',
     "cat > /tmp/q5.sql <<'EOF'\nINSERT INTO device_status (device_id, state, reported_at, battery)\nSELECT device_id, state, reported_at, battery FROM status_events ORDER BY id\nON DUPLICATE KEY UPDATE\n  state = IF(VALUES(reported_at) > device_status.reported_at, VALUES(state), device_status.state),\n  battery = IF(VALUES(reported_at) > device_status.reported_at, VALUES(battery), device_status.battery),\n  reported_at = GREATEST(device_status.reported_at, VALUES(reported_at));\nEOF\nmariadb shop < /tmp/q5.sql\nmariadb shop -e 'SELECT * FROM device_status'\n\n# INSERT ... SELECT 에서는 열 이름만 쓰면 1052(ambiguous)가 나므로 device_status.reported_at 처럼 표 이름을 붙인다. 대입은 왼쪽부터 평가되어 reported_at 을 먼저 바꾸면 뒤의 IF(...) 가 항상 거짓이 된다. 그래서 reported_at 대입을 맨 뒤에 둔다. 먼저 기기별 최신 보고만 골라 넣어도 된다",
     setup(I5s[0]), [present(5)] + states('/tmp/q5.sql', I5s, R5, D5, L2))

# ---- 6 insert missing, twice-safe
def I6(users, tags):
    return ("CREATE TABLE users (id INT PRIMARY KEY, name VARCHAR(10), plan VARCHAR(10) NOT NULL) ENGINE=InnoDB; CREATE TABLE user_tags (user_id INT NULL, tag VARCHAR(10) NOT NULL) ENGINE=InnoDB; "
            + rows('users', users) + rows('user_tags', tags))
I6s = [I6([(1,'a','pro'),(2,'b','free'),(3,'c','pro'),(4,'d','pro'),(5,'e','free'),(6,'f','pro')], [(1,'beta'),(2,'beta'),(3,'alpha'),(None,'alpha'),(4,'beta'),(6,'alpha'),(None,'beta')]),
       I6([(21,'p','pro'),(22,'q','pro'),(23,'r','free'),(24,'s','pro')], [(None,'beta'),(21,'beta'),(23,'alpha'),(24,'gamma')])]
R6 = "INSERT INTO user_tags (user_id, tag) SELECT u.id, 'beta' FROM users u WHERE u.plan = 'pro' AND NOT EXISTS (SELECT 1 FROM user_tags t WHERE t.user_id = u.id AND t.tag = 'beta');"
D6 = "SELECT IFNULL(user_id,'~'), tag FROM user_tags ORDER BY IFNULL(user_id,0), tag;"
b.nt('베타 태그 붙이기: 키 없는 표에 없는 것만, 두 번 돌려도 안전하게',
     '`users` 의 **`plan` 이 `pro` 인 회원 모두**에게 `user_tags` 표에 `beta` 태그를 붙이려 합니다. 이 표는 오래된 표라 **키도 UNIQUE 도 없고** `user_id` 가 비어 있는(NULL) 옛 행도 섞여 있습니다. 표의 구조는 바꿀 수 없습니다.\n\n- 이미 `beta` 가 있는 회원에게는 또 붙이지 않습니다. (다른 태그만 있는 회원에게는 붙입니다.)\n- 같은 SQL 파일을 **두 번 실행해도** 결과가 한 번 실행한 것과 같아야 합니다. 채점은 파일을 두 번 실행합니다.\n- 기존 행은 건드리지 않고 `pro` 가 아닌 회원에게는 붙이지 않습니다.\n\n`/tmp/q6.sql` 에 저장하세요.' + COMMON,
     '"없는 것만"을 고르는 방법이 몇 가지 있습니다. 비어 있는 행이 섞여 있다는 말을 흘려듣지 말고, 만든 SQL 로 먼저 몇 명이 뽑히는지 SELECT 로 세어 보세요. 두 번째 실행에서 새로 붙는 행이 없어야 합니다.',
     "cat > /tmp/q6.sql <<'EOF'\nINSERT INTO user_tags (user_id, tag)\nSELECT u.id, 'beta' FROM users u\nWHERE u.plan = 'pro'\n  AND NOT EXISTS (SELECT 1 FROM user_tags t WHERE t.user_id = u.id AND t.tag = 'beta');\nEOF\nmariadb shop < /tmp/q6.sql\nmariadb shop < /tmp/q6.sql\nmariadb shop -e 'SELECT * FROM user_tags ORDER BY user_id'\n\n# NOT IN (SELECT user_id ...) 는 서브쿼리 결과에 NULL 이 하나라도 있으면 모든 비교가 UNKNOWN 이 되어 한 건도 안 들어간다. NOT EXISTS 나 LEFT JOIN ... IS NULL 은 NULL 에 안전하다. UNIQUE 키가 있다면 INSERT IGNORE 로도 되지만 이 표에는 키가 없다",
     setup(I6s[0]), [present(6)] + [check(L2[0] + ' (두 번 실행)', '/tmp/q6.sql', 0, I6s, R6, D6, times=2), check(L2[1] + ' (두 번 실행)', '/tmp/q6.sql', 1, I6s, R6, D6, times=2)])

# ---- 7 merge accounts
def I7(data): return "CREATE TABLE favorites (customer_id INT NOT NULL, product_id INT NOT NULL, added_at DATE NOT NULL, PRIMARY KEY (customer_id, product_id)) ENGINE=InnoDB; " + rows('favorites', data)
I7s = [I7([(3,101,'2026-01-01'),(3,102,'2026-01-02'),(7,102,'2026-05-05'),(7,103,'2026-05-06'),(7,104,'2026-05-07'),(8,103,'2026-06-01'),(8,101,'2026-06-02')]),
       I7([(3,201,'2026-02-01'),(5,201,'2026-02-02'),(7,201,'2026-08-08'),(7,202,'2026-08-09'),(7,203,'2026-08-10'),(7,204,'2026-08-11'),(9,202,'2026-09-01')])]
R7 = "UPDATE IGNORE favorites SET customer_id = 3 WHERE customer_id = 7; DELETE FROM favorites WHERE customer_id = 7;"
D7 = "SELECT customer_id, product_id, added_at FROM favorites ORDER BY 1, 2;"
b.nt('중복 가입 계정 합치기: 찜 목록을 7번에서 3번으로',
     '같은 사람이 계정을 두 개 만들었습니다. **7번 고객의 찜 목록(`favorites`)을 3번 고객에게 합치고 7번의 찜은 모두 없애려** 합니다. `favorites` 는 (`customer_id`, `product_id`) 가 기본키라 한 고객이 같은 상품을 두 번 찜할 수 없습니다.\n\n- 7번이 찜한 상품 중 3번에게 없는 것은 3번의 찜이 됩니다. (`added_at` 은 7번의 값 그대로)\n- 3번이 이미 찜한 상품은 3번의 기존 행을 그대로 둡니다. (7번 쪽 행은 버립니다)\n- 끝나면 `customer_id = 7` 인 행이 하나도 남지 않아야 합니다. 다른 고객의 행은 그대로입니다.\n\n먼저 `UPDATE favorites SET customer_id = 3 WHERE customer_id = 7` 를 연습용으로 실행해 오류를 읽어 보세요. `/tmp/q7.sql` 에 저장하세요.' + COMMON,
     '충돌 오류를 건너뛰고 나머지 행만 바꾸는 방법이 UPDATE 와 INSERT 모두에 있습니다. 합친 뒤에 7번 쪽에 남은 행이 무엇인지 생각하고 정리까지 하세요.',
     "cat > /tmp/q7.sql <<'EOF'\nUPDATE IGNORE favorites SET customer_id = 3 WHERE customer_id = 7;\nDELETE FROM favorites WHERE customer_id = 7;\nEOF\nmariadb shop < /tmp/q7.sql\nmariadb shop -e 'SELECT * FROM favorites ORDER BY 1, 2'\n\n# 그냥 UPDATE 는 3번이 이미 가진 상품에서 1062 가 나고 문장 전체가 취소된다. UPDATE IGNORE 는 충돌하는 행만 건너뛴다(그 행은 7번에 남으므로 DELETE 로 정리). INSERT IGNORE INTO favorites SELECT 3, product_id, added_at FROM favorites WHERE customer_id = 7 뒤에 DELETE 해도 같다",
     setup(I7s[0]), [present(7)] + states('/tmp/q7.sql', I7s, R7, D7, L2))

# ---- 8 fill missing days
def I8(data): return "CREATE TABLE daily_sales (day DATE PRIMARY KEY, orders INT NOT NULL, revenue INT NOT NULL) ENGINE=InnoDB; " + rows('daily_sales', data)
I8s = [I8([('2026-11-01',3,30000),('2026-11-04',5,52000),('2026-11-05',1,9000),('2026-11-09',2,15500)]),
       I8([('2026-10-29',4,41000),('2026-11-02',6,60000),('2026-11-03',2,18000)])]
R8 = ("INSERT INTO daily_sales (day, orders, revenue) WITH RECURSIVE d (day) AS (SELECT MIN(day) FROM daily_sales UNION ALL SELECT day + INTERVAL 1 DAY FROM d WHERE day < (SELECT MAX(day) FROM daily_sales)) "
      "SELECT d.day, 0, 0 FROM d WHERE NOT EXISTS (SELECT 1 FROM daily_sales s WHERE s.day = d.day);")
D8 = "SELECT day, orders, revenue FROM daily_sales ORDER BY day;"
b.nt('빠진 날짜 행을 0 으로 채우기: 행을 만들어 INSERT',
     '`daily_sales`(`day`, `orders`, `revenue`)에는 주문이 있던 날만 행이 있습니다. 그래프에 빈 날이 생기지 않게 **가장 이른 날부터 가장 늦은 날까지 빠진 날짜마다** `orders` 0, `revenue` 0 인 행을 넣으려 합니다. 이미 있는 날의 값은 바꾸지 않고, 처음 날짜 이전과 마지막 날짜 이후에는 넣지 않습니다.\n\n날짜 범위는 표에 들어 있는 값에서 정해지며 SQL 에 날짜를 적으면 안 됩니다. `/tmp/q8.sql` 에 저장하세요.' + COMMON,
     '표에 없는 날짜의 "행"을 SQL 이 스스로 만들어 내야 합니다. 번호나 날짜를 줄줄이 만들어 내는 방법이 MariaDB 에 있습니다(WITH 절, 시퀀스 엔진 등). 먼저 SELECT 로 만들 날짜 목록이 맞는지 보고, 그 결과를 INSERT 에 연결하세요.',
     "cat > /tmp/q8.sql <<'EOF'\nINSERT INTO daily_sales (day, orders, revenue)\nWITH RECURSIVE d (day) AS (\n  SELECT MIN(day) FROM daily_sales\n  UNION ALL\n  SELECT day + INTERVAL 1 DAY FROM d WHERE day < (SELECT MAX(day) FROM daily_sales)\n)\nSELECT d.day, 0, 0 FROM d WHERE NOT EXISTS (SELECT 1 FROM daily_sales s WHERE s.day = d.day);\nEOF\nmariadb shop < /tmp/q8.sql\nmariadb shop -e 'SELECT * FROM daily_sales ORDER BY day'\n\n# 재귀 CTE(WITH RECURSIVE)나 시퀀스 엔진(seq_0_to_N)으로 날짜를 만들 수 있다. 시작과 끝을 표에서 구해야 데이터가 바뀌어도 맞다. 이미 있는 날은 NOT EXISTS 로 빼야 기본키 충돌이 나지 않는다",
     setup(I8s[0]), [present(8)] + states('/tmp/q8.sql', I8s, R8, D8, L2))

# ---- choice / fill / order
b.choice('세 행을 한 문장으로 넣은 뒤 LAST_INSERT_ID() 는 무엇일까', "`tags` 표는 `id` 가 AUTO_INCREMENT 이고 다음 번호는 11 입니다. `INSERT INTO tags (name) VALUES ('a'), ('b'), ('c')` 로 세 행을 한 문장에 넣어 id 11, 12, 13 이 붙었습니다. 같은 연결에서 바로 `SELECT LAST_INSERT_ID()` 를 실행하면 가장 알맞은 결과는?", '여러 행을 한 번에 넣었을 때 "방금 만든 번호"가 어느 행을 가리키는지 정한 규칙이 있습니다.',
         ['11: 이 문장이 처음 만든 번호', '13: 마지막에 들어간 행의 번호', '3: 이 문장이 넣은 행의 수', '표에서 가장 큰 id: 다른 연결이 넣은 행도 반영'], 0,
         '`LAST_INSERT_ID()` 는 **이 연결에서 마지막 INSERT 문이 처음 만든 자동 번호**를 돌려줍니다. 한 문장에 세 행을 넣었으면 11 입니다. 나머지 행의 번호는 연속이므로 `11 + 행 수 - 1` 로 짐작하는 것은 되지만 보장하는 것은 아닙니다(`innodb_autoinc_lock_mode` 설정에 따라 간격이 생길 수 있음). 값은 연결마다 따로 기억하므로 다른 연결의 INSERT 에 영향받지 않습니다. 표의 `MAX(id)` 를 읽는 방식은 동시에 다른 INSERT 가 있으면 틀립니다.')
b.fill('방금 UPDATE 가 실제로 바꾼 행 수 읽기', '회원 4명(id 1~4)을 `UPDATE members SET plan = \'pro\' WHERE id IN (1, 2, 3, 4)` 로 바꿨습니다. 그중 id 1, 2 는 이미 `pro` 였습니다. 바로 이어서, **실제로 값이 바뀐 행 수(2)** 를 돌려주는 함수를 호출해 완성하세요.', '매칭된 행 수가 아니라 값이 바뀐 행 수를 기억하는 함수입니다.',
       "UPDATE members SET plan = 'pro' WHERE id IN (1, 2, 3, 4); SELECT {0};", ['ROW_COUNT()', 'LAST_INSERT_ID()', 'COUNT(*)', 'FOUND_ROWS(2)', 'AFFECTED()'], [0],
       '`ROW_COUNT()` 는 직전 UPDATE·DELETE·INSERT 가 **실제로 바꾼(삽입·삭제한) 행 수**를 돌려줍니다. 4행이 매칭됐어도 이미 같은 값이던 2행은 세지 않아 2 입니다(클라이언트가 CLIENT_FOUND_ROWS 로 접속하면 매칭된 수 4). `LAST_INSERT_ID()` 는 자동 번호이고 `COUNT(*)` 는 FROM 없이 쓰면 1 이 나옵니다. `FOUND_ROWS()` 는 SELECT 의 행 수를 위한 함수라 UPDATE 가 바꾼 행 수를 알려 주지 않습니다. 나머지 칩은 올바른 형태가 아닙니다.')
b.order('기존 표에 NOT NULL 열을 안전하게 더하는 순서', '이미 수만 행이 들어 있는 `members` 표에 NOT NULL 인 `grade` 열을 더하려 합니다. 올바른 순서로 놓으세요.', '채워 넣기 전에는 조이지 못하고, 조이기 전에는 빈 곳이 없는지 확인합니다.',
        ['NULL 인 행이 0건인지 SELECT COUNT(*) 로 확인한다', '열을 NOT NULL 로 조인다 (ALTER TABLE ... MODIFY ...)', '새 열을 NULL 허용으로 추가한다 (ALTER TABLE ... ADD COLUMN ...)', '기존 행의 값을 UPDATE 로 채운다'], [2, 3, 0, 1],
        '처음부터 `NOT NULL` 로 추가하면 기존 행에 넣을 값을 기본값에 의존하게 됩니다. 안전한 순서는 ① NULL 을 허용하는 열을 추가하고 ② 기존 행의 값을 UPDATE 로 채우고(대량이면 나눠서) ③ NULL 이 남은 행이 0건인지 확인한 뒤 ④ NOT NULL 로 바꾸는 것입니다. 그 사이에 새 행이 들어올 수 있으므로 앱이 먼저 새 열에 값을 쓰도록 배포해 두어야 ③ 이후에 NULL 이 생기지 않습니다.')

if __name__ == '__main__':
    preview(b)
