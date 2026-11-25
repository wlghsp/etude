import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 687: SQL 데이터 바꾸기 실습 - 조인 UPDATE, 서브쿼리·LIMIT DELETE, 업서트, INSERT IGNORE 와 REPLACE, safe-updates, RETURNING (단원 45 "SQL 3 · 데이터 바꾸기")
# 비교한 기존 세트(데이터베이스 터미널 전체 + 형제 세트 set6xx 제목):
#  - 367(INSERT·UPDATE·DELETE 한 행/여러 행, 트랜잭션 COMMIT·ROLLBACK, INSERT ... SELECT 로 복사: 문법 손연습, 데이터는 한 가지)
#  - 159/333(개념 퀴즈: WHERE 없는 UPDATE, sql_safe_updates, DELETE 와 TRUNCATE 를 '읽고 답하기'만 함)
#  - 561(큰 DELETE 를 LIMIT 배치로 나눠 지우기: 락·로그 관점), 637(동시성: 원자적 갱신, FOR UPDATE, version, UNIQUE+ON DUPLICATE KEY UPDATE id=id 멱등 주문),
#    638(FOR UPDATE SKIP LOCKED 로 워커가 작업 나눠 갖기), 657/675(조회 쿼리), 665(운영 설정), 502/557/558(트랜잭션·격리·락)
# 이 세트의 새 각도: 모든 터미널 문제는 SQL 을 /tmp/qN.sql 로 저장 -> 채점이 '처음 데이터'로 되돌리고 그 SQL 을 실행해 정답 SQL 을 실행한 결과 '표 상태'와 비교,
#  다시 '다른 데이터(id·값이 다름)'로 되돌려 한 번 더 비교(id 하드코딩 방지). \!, system, source 같은 클라이언트 명령은 막는다(657/675 와 같음).
#  1 다른 표(스테이징)의 값으로 UPDATE ... JOIN: 짝 없는 행·NULL·같은 값은 건드리지 않기 (367 은 한 표 안의 UPDATE)
#  2 하위 표 정리 DELETE: 취소된 주문 + 부모가 없는 고아 항목을 서브쿼리/JOIN 으로 (367 은 단순 WHERE, 561 은 배치)
#  3 최근 5건만 남기기: 정렬 기준이 id 와 다를 때, LIMIT 이 IN 서브쿼리에서 막혀 파생 테이블로 감싸기 (561 은 오래된 행 배치 삭제)
#  4 큐처럼 N건 집기: UPDATE ... ORDER BY ... LIMIT 한 문장 (638 은 두 워커 동시성/SKIP LOCKED, 여기는 한 문장의 정렬·동점 규칙)
#  5 이벤트를 집계해 일별 카운터에 누적: INSERT ... SELECT ... GROUP BY ... ON DUPLICATE KEY UPDATE hits = hits + VALUES(hits), 처리 표시 (637 의 ON DUPLICATE 는 id=id 멱등용)
#  6 가져오기에서 기존 행은 그대로: INSERT IGNORE 와 REPLACE 의 차이(REPLACE 는 지우고 넣어 id 가 바뀌고 FK 자식이 사라짐)
#  7 --safe-updates 로 막힌 UPDATE: 키 없는 WHERE 오류(1175)를 안전 모드를 끄지 않고 풀기 (159/333 은 개념 퀴즈)
#  8 DELETE ... RETURNING 으로 지운 행을 한 문장으로 받기 (MariaDB 10.0+)
# 객관식(REPLACE 부작용), 빈칸(카운터 누적 UPSERT), 순서(큰 UPDATE 의 안전 절차)

def put(path, text): return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"
def esc(v): return 'NULL' if v is None else (str(v) if isinstance(v, int) else "'" + v + "'")
def rows(t, data, cols=''): return f"INSERT INTO {t} {cols} VALUES " + ','.join('(' + ','.join(esc(v) for v in r) + ')' for r in data) + ';'
HEAD = ("CREATE USER IF NOT EXISTS 'chkdml'@'localhost'; GRANT SELECT,INSERT,UPDATE,DELETE,CREATE TEMPORARY TABLES ON shop.* TO 'chkdml'@'localhost'; "
        "DROP DATABASE IF EXISTS shop; CREATE DATABASE shop CHARACTER SET utf8mb4; USE shop; ")
TABLES = "SELECT table_name FROM information_schema.tables WHERE table_schema='shop' ORDER BY 1; "
GUARD = r'^[[:space:]]*(\\[!.]|(system|source)([^a-z0-9_]|$))'

def grade(label, qf, inits, ref, dump, flags='', cmpout=False, extra=''):
    """inits 의 각 데이터로 되돌려 정답 SQL(ref)과 학습자 SQL(qf)을 실행하고 dump 결과를 비교한다"""
    pre = f"if grep -Eiq '{GUARD}' {qf}; then exit 1; fi; " + extra + put('/tmp/.c_ref.sql', ref) + '; ' + put('/tmp/.c_dump.sql', TABLES + dump) + '; '
    body = ''
    for k, init in enumerate(inits):
        body += put('/tmp/.c_init.sql', HEAD + init) + '; '
        body += f"mariadb < /tmp/.c_init.sql && mariadb {flags} -N shop < /tmp/.c_ref.sql > /tmp/.c_b.out 2>/dev/null; mariadb -N shop < /tmp/.c_dump.sql >> /tmp/.c_b.out; "
        body += f"mariadb < /tmp/.c_init.sql && mariadb --binary-mode -uchkdml {flags} -N shop < {qf} > /tmp/.c_a.out 2>/dev/null; "
        if not cmpout: body += ": > /tmp/.c_a.out; "
        body += "mariadb -N shop < /tmp/.c_dump.sql >> /tmp/.c_a.out; "
        if cmpout: body += "sort /tmp/.c_a.out -o /tmp/.c_a.out; sort /tmp/.c_b.out -o /tmp/.c_b.out; "
        body += "cmp -s /tmp/.c_a.out /tmp/.c_b.out && grep -q . /tmp/.c_b.out; "
    return pre, body
def check(label, qf, which, inits, ref, dump, **kw):
    pre, _ = grade(label, qf, inits, ref, dump, **kw)
    out = pre
    for k in which:
        _, body = grade(label, qf, [inits[k]], ref, dump, **kw)
        out += body
    return chk(label, out.rstrip('; ') + ' ; [ -s /tmp/.c_b.out ] && cmp -s /tmp/.c_a.out /tmp/.c_b.out; r=$?; rm -f /tmp/.c_*; [ $r = 0 ]')
def states(qf, inits, ref, dump, labels, **kw):
    return [check(labels[k], qf, [k], inits, ref, dump, **kw) for k in range(len(inits))]
def NORM(qf): return f"sed -e 's/--.*$//' -e 's/#.*$//' {qf} | tr '\\n' ' ' | sed 's#/[*][^*]*[*]/##g' > /tmp/.c_n.sql; "
def setup(init): return DBUP + "; " + put('/tmp/.s_init.sql', HEAD + init) + "; mariadb < /tmp/.s_init.sql; rm -f /tmp/.s_init.sql; " + CLEAN
L2 = ['지금 데이터에서 결과 표가 정답과 같다', '다른 데이터로 바꿔도 결과 표가 정답과 같다']

b = SetBuilder(687, 'SQL 데이터 바꾸기 실습: 조인 UPDATE, 서브쿼리 DELETE, 업서트, INSERT IGNORE 와 REPLACE, RETURNING',
               '백엔드에서 자주 하는 데이터 변경 작업을 직접 SQL 로 씁니다. 스테이징 표의 가격으로 UPDATE ... JOIN, 고아 행을 서브쿼리로 DELETE, 최근 5건만 남기기, UPDATE ... ORDER BY LIMIT 로 큐에서 N건 집기, 이벤트를 일별 카운터에 누적하는 ON DUPLICATE KEY UPDATE, 기존 회원을 지키는 INSERT IGNORE 와 REPLACE 의 위험한 차이, --safe-updates 에 막힌 UPDATE 풀기, DELETE ... RETURNING 으로 지운 행 받기까지 다룹니다. SQL 을 파일로 저장하면 채점이 처음 데이터와 다른 데이터에서 각각 실행해 정답과 결과 표를 비교합니다.',
               'linux-db', '데이터베이스', 45, 557, '✏️',
               [{"title": "UPDATE", "url": "https://mariadb.com/kb/en/update/"}, {"title": "INSERT ... ON DUPLICATE KEY UPDATE", "url": "https://mariadb.com/kb/en/insert-on-duplicate-key-update/"}, {"title": "DELETE", "url": "https://mariadb.com/kb/en/delete/"}], 3)
COMMON = '\n\n`shop` 데이터베이스에서 작업합니다. SQL 을 파일로 저장하면 채점이 **표를 처음 상태로 되돌린 뒤** 그 파일을 `mariadb shop < 파일` 로 실행해, 정답 SQL 을 실행한 결과 표와 비교합니다. 연습하다 데이터가 바뀌어도 걱정하지 마세요. 값을 손으로 적은 SQL 은 데이터가 달라지면 틀립니다.'

# ---- 1 UPDATE JOIN
I1 = [HEAD and ("CREATE TABLE products (id INT PRIMARY KEY, sku VARCHAR(20) NOT NULL UNIQUE, name VARCHAR(20), price INT NOT NULL, price_note VARCHAR(20)) ENGINE=InnoDB; CREATE TABLE price_staging (sku VARCHAR(20) NOT NULL, new_price INT) ENGINE=InnoDB; "
       + rows('products', d1) + rows('price_staging', s1)) for d1, s1 in [
  ([(1,'PEN-01','pen',1000,None),(2,'PEN-02','pen2',1500,None),(3,'INK-01','ink',3000,None),(4,'CUP-01','cup',5000,None),(5,'BAG-01','bag',20000,'old'),(6,'BAG-02','bag2',25000,None)],
   [('PEN-01',1100),('INK-01',3000),('CUP-01',None),('BAG-01',22000),('NEW-99',7000)]),
  ([(11,'CUP-07','cup',4200,None),(12,'PEN-05','pen',900,'x'),(13,'INK-03','ink',2800,None),(14,'BAG-09','bag',18000,None),(15,'LID-02','lid',700,None)],
   [('CUP-07',4500),('PEN-05',900),('INK-03',None),('BAG-09',17000),('LID-02',800),('ZIP-00',100)])]]
R1 = "UPDATE products p JOIN price_staging s ON s.sku = p.sku SET p.price = s.new_price, p.price_note = 'bulk-1125' WHERE s.new_price IS NOT NULL AND s.new_price <> p.price;"
D1 = "SELECT id, sku, price, IFNULL(price_note,'~') FROM products ORDER BY id; SELECT sku, IFNULL(new_price,'~') FROM price_staging ORDER BY sku, new_price;"
b.nt('스테이징 표의 가격으로 상품 가격 바꾸기: UPDATE ... JOIN',
     '구매팀이 새 가격표를 `price_staging`(`sku`, `new_price`)에 올려 두었습니다. 이 표의 값으로 `products` 의 가격을 바꾸려 합니다. 규칙은 다음과 같습니다.\n\n- `sku` 가 같은 상품만 바꿉니다. (스테이징에만 있는 sku 는 무시, 스테이징에 없는 상품은 그대로)\n- `new_price` 가 비어 있으면(NULL) 바꾸지 않습니다.\n- **가격이 실제로 달라지는 상품만** `price` 를 새 값으로 바꾸고 `price_note` 를 `bulk-1125` 로 적습니다. (같은 값이면 `price_note` 도 그대로)\n\n이 UPDATE 를 `/tmp/q1.sql` 에 저장하세요. `price_staging` 은 건드리지 않습니다.' + COMMON,
     '바꿀 값이 다른 표에 있으니 두 표를 이어서 바꿔야 합니다. 어떤 행이 대상인지 조건을 말로 먼저 정리하고, 같은 조건으로 SELECT 를 해서 바뀔 행을 눈으로 확인해 보세요.',
     "cat > /tmp/q1.sql <<'EOF'\nUPDATE products p JOIN price_staging s ON s.sku = p.sku\nSET p.price = s.new_price, p.price_note = 'bulk-1125'\nWHERE s.new_price IS NOT NULL AND s.new_price <> p.price;\nEOF\nmariadb shop < /tmp/q1.sql\nmariadb shop -e 'SELECT id, sku, price, price_note FROM products'\n\n# 서브쿼리로 SET price = (SELECT new_price ...) 만 쓰고 WHERE 를 빼면 스테이징에 없는 상품의 가격이 NULL 오류가 되거나 전부 덮인다. JOIN 이면 짝이 없는 행은 아예 대상이 아니다",
     setup(I1[0]), [chk('SQL 파일이 있다', '[ -s /tmp/q1.sql ]')] + states('/tmp/q1.sql', I1, R1, D1, L2))

# ---- 2 DELETE with subquery
def I2(orders, items):
    return ("CREATE TABLE orders (id INT PRIMARY KEY, status VARCHAR(10)) ENGINE=InnoDB; CREATE TABLE order_items (id INT AUTO_INCREMENT PRIMARY KEY, order_id INT NOT NULL, sku VARCHAR(10), qty INT) ENGINE=InnoDB; "
            + rows('orders', orders) + rows('order_items', [(None, o, 'S%d' % i, i % 3 + 1) for i, o in enumerate(items)]))
I2s = [I2([(1,'paid'),(2,'canceled'),(3,'paid'),(4,'canceled'),(5,None),(6,'pending')], [1,1,2,2,2,3,4,5,6,7,8]),
       I2([(21,'canceled'),(22,'paid'),(23,'canceled'),(24,None),(25,'paid')], [21,22,22,23,24,25,25,26,20,20])]
R2 = "DELETE FROM order_items WHERE order_id IN (SELECT id FROM orders WHERE status = 'canceled') OR order_id NOT IN (SELECT id FROM orders);"
D2 = "SELECT id, order_id, sku, qty FROM order_items ORDER BY id; SELECT id, IFNULL(status,'~') FROM orders ORDER BY id;"
b.nt('취소된 주문의 항목과 주인 없는 항목 지우기: 서브쿼리 DELETE',
     '`orders`(주문)와 `order_items`(주문 항목)가 있습니다. 정리 대상은 두 가지입니다.\n\n- 상태가 `canceled` 인 주문의 항목\n- 주문 번호가 `orders` 에 아예 없는 항목 (주인 없는 항목)\n\n`order_items` 에서 이 항목들을 모두 지우는 SQL 을 `/tmp/q2.sql` 에 저장하세요. **`orders` 의 행은 하나도 지우지 않습니다.** 상태가 비어 있는(NULL) 주문의 항목은 지우면 안 됩니다.' + COMMON,
     '지울 행을 고르는 조건을 다른 표에서 가져오려면 `IN (SELECT ...)` 이나 `JOIN` 을 씁니다. 두 가지 조건은 OR 로 묶거나 DELETE 를 두 번으로 나눠도 됩니다. 먼저 같은 조건의 SELECT 로 지울 항목을 보세요.',
     "cat > /tmp/q2.sql <<'EOF'\nDELETE FROM order_items\nWHERE order_id IN (SELECT id FROM orders WHERE status = 'canceled')\n   OR order_id NOT IN (SELECT id FROM orders);\nEOF\nmariadb shop < /tmp/q2.sql\nmariadb shop -e 'SELECT * FROM order_items'\n\n# JOIN 으로도 된다: DELETE oi FROM order_items oi LEFT JOIN orders o ON o.id = oi.order_id WHERE o.id IS NULL OR o.status = 'canceled'. status <> 'x' 로 쓰면 NULL 행이 판단에서 빠지는 것에 주의",
     setup(I2s[0]), [chk('SQL 파일이 있다', '[ -s /tmp/q2.sql ]')] + states('/tmp/q2.sql', I2s, R2, D2, L2))

# ---- 3 keep newest 5
def I3(data): return "CREATE TABLE login_attempts (id INT AUTO_INCREMENT PRIMARY KEY, username VARCHAR(10), created_at DATETIME NOT NULL) ENGINE=InnoDB; " + rows('login_attempts', data)
I3s = [I3([(3,'a','2026-11-05 09:00:00'),(4,'b','2026-11-19 09:00:00'),(5,'a','2026-11-02 09:00:00'),(8,'c','2026-11-23 09:00:00'),(9,'b','2026-11-11 09:00:00'),(12,'a','2026-11-21 09:00:00'),(14,'d','2026-11-08 09:00:00'),(15,'c','2026-11-24 09:00:00'),(16,'a','2026-11-14 09:00:00'),(20,'b','2026-11-17 09:00:00'),(21,'d','2026-11-25 09:00:00')]),
       I3([(2,'x','2026-10-30 10:00:00'),(3,'y','2026-11-20 10:00:00'),(6,'x','2026-11-25 10:00:00'),(7,'z','2026-11-01 10:00:00'),(11,'y','2026-11-22 10:00:00'),(12,'z','2026-11-24 10:00:00'),(13,'x','2026-11-03 10:00:00'),(18,'z','2026-11-18 10:00:00'),(19,'y','2026-11-09 10:00:00')])]
R3 = "DELETE FROM login_attempts WHERE id NOT IN (SELECT id FROM (SELECT id FROM login_attempts ORDER BY created_at DESC LIMIT 5) k);"
D3 = "SELECT id, username, created_at FROM login_attempts ORDER BY id;"
b.nt('최근 5건만 남기고 지우기: 정렬 기준과 LIMIT',
     '로그인 시도 기록 `login_attempts` 가 너무 쌓였습니다. **`created_at` 이 가장 최근인 5건만 남기고** 나머지를 지우는 SQL 을 `/tmp/q3.sql` 에 저장하세요.\n\n주의: 일부 기록은 나중에 옮겨 넣어서 **`id` 순서와 시각 순서가 같지 않습니다.** 지금 행이 몇 개인지는 SQL 에 적지 마세요(기록은 계속 늘어납니다).' + COMMON,
     '먼저 "남길 5건"을 고르는 SELECT 를 만들어 결과를 확인하세요. 그 결과를 지우기 조건에 연결할 때 MariaDB 가 어떤 오류를 내는지 읽고 방법을 찾아보세요.',
     "cat > /tmp/q3.sql <<'EOF'\nDELETE FROM login_attempts\nWHERE id NOT IN (SELECT id FROM (SELECT id FROM login_attempts ORDER BY created_at DESC LIMIT 5) k);\nEOF\nmariadb shop < /tmp/q3.sql\nmariadb shop -e 'SELECT * FROM login_attempts ORDER BY created_at DESC'\n\n# IN (SELECT ... LIMIT 5) 는 'This version of MariaDB doesn't yet support LIMIT & IN/ALL/ANY/SOME subquery' 오류. 파생 테이블로 감싸거나 LEFT JOIN (SELECT ... LIMIT 5) k ... WHERE k.id IS NULL 로 쓴다. id 순으로 지우면 시각 순서와 달라 엉뚱한 행이 남는다",
     setup(I3s[0]), [chk('SQL 파일이 있다', '[ -s /tmp/q3.sql ]')] + states('/tmp/q3.sql', I3s, R3, D3, L2))

# ---- 4 UPDATE ORDER BY LIMIT
def I4(data): return "CREATE TABLE jobs (id INT AUTO_INCREMENT PRIMARY KEY, kind VARCHAR(10), priority INT NOT NULL, status VARCHAR(10) NOT NULL, worker VARCHAR(10), created_at DATETIME NOT NULL) ENGINE=InnoDB; " + rows('jobs', data)
I4s = [I4([(1,'mail',5,'pending',None,'2026-11-25 08:00:00'),(2,'thumb',9,'pending',None,'2026-11-25 09:05:00'),(3,'report',1,'pending',None,'2026-11-25 08:10:00'),(4,'mail',9,'running','w2','2026-11-25 07:00:00'),(5,'thumb',9,'pending',None,'2026-11-25 09:01:00'),(6,'mail',5,'pending',None,'2026-11-25 08:20:00'),(7,'report',7,'done','w1','2026-11-25 06:00:00'),(8,'thumb',9,'pending',None,'2026-11-25 09:03:00'),(9,'mail',7,'pending',None,'2026-11-25 08:30:00'),(10,'mail',9,'pending',None,'2026-11-25 09:00:00')]),
       I4([(1,'mail',7,'pending',None,'2026-11-25 09:30:00'),(2,'thumb',9,'pending',None,'2026-11-25 10:00:00'),(3,'mail',7,'pending',None,'2026-11-25 09:10:00'),(4,'report',9,'pending',None,'2026-11-25 10:05:00'),(5,'mail',9,'done','w3','2026-11-25 08:00:00'),(6,'thumb',7,'pending',None,'2026-11-25 09:00:00'),(7,'mail',2,'pending',None,'2026-11-25 08:30:00')])]
R4 = "UPDATE jobs SET status = 'running', worker = 'w1' WHERE status = 'pending' ORDER BY priority DESC, created_at ASC, id ASC LIMIT 3;"
D4 = "SELECT id, kind, priority, status, IFNULL(worker,'~'), created_at FROM jobs ORDER BY id;"
b.nt('큐에서 3건 집기: UPDATE ... ORDER BY ... LIMIT',
     '`jobs` 표는 간단한 작업 큐입니다. 워커 `w1` 이 일을 가져가는 순간을 SQL 한 파일로 만드세요. 규칙은 다음과 같습니다.\n\n- 상태가 `pending` 인 작업 중 **`priority` 가 큰 것부터**, 같으면 **`created_at` 이 이른(먼저 들어온) 것부터** 3건을 고릅니다.\n- 고른 3건의 `status` 를 `running`, `worker` 를 `w1` 으로 바꿉니다.\n- 이미 `running`·`done` 인 작업은 건드리지 않습니다.\n\n`/tmp/q4.sql` 에 저장하세요. (동시에 여러 워커가 가져가는 문제는 638번에서 다룹니다. 여기서는 한 문장의 정렬과 개수 규칙만 봅니다.)' + COMMON,
     'MariaDB 의 단일 표 UPDATE 는 `ORDER BY` 와 `LIMIT` 을 붙일 수 있습니다. 정렬 열이 둘이고 방향이 서로 다릅니다. `id` 번호가 들어온 순서와 같다고 믿지 마세요. 먼저 같은 조건과 정렬로 SELECT ... LIMIT 3 을 해서 어떤 id 가 뽑히는지 보세요.',
     "cat > /tmp/q4.sql <<'EOF'\nUPDATE jobs SET status = 'running', worker = 'w1'\nWHERE status = 'pending'\nORDER BY priority DESC, created_at ASC\nLIMIT 3;\nEOF\nmariadb shop < /tmp/q4.sql\nmariadb shop -e 'SELECT * FROM jobs'\n\n# 정렬 없이 LIMIT 3 만 쓰면 어떤 3건이 걸릴지 정해져 있지 않다. 동점은 created_at 으로 끊어 항상 같은 결과가 나오게 한다. 여러 표를 JOIN 하는 DELETE 는 ORDER BY/LIMIT 을 쓸 수 없지만(UPDATE 는 10.6 에서 허용) 한 표짜리가 읽기 쉽다",
     setup(I4s[0]), [chk('SQL 파일이 있다', '[ -s /tmp/q4.sql ]')] + states('/tmp/q4.sql', I4s, R4, D4, L2))

# ---- 5 upsert counters
def I5(hits, ev):
    return ("CREATE TABLE daily_hits (page VARCHAR(20) NOT NULL, day DATE NOT NULL, hits INT NOT NULL, PRIMARY KEY (page, day)) ENGINE=InnoDB; CREATE TABLE raw_events (id INT AUTO_INCREMENT PRIMARY KEY, page VARCHAR(20) NOT NULL, ts DATETIME NOT NULL, processed TINYINT NOT NULL DEFAULT 0) ENGINE=InnoDB; "
            + rows('daily_hits', hits) + rows('raw_events', [(None,) + e for e in ev]))
I5s = [I5([('/home','2026-11-24',100),('/pay','2026-11-24',40),('/home','2026-11-25',5)],
          [('/home','2026-11-24 10:00:00',1),('/home','2026-11-24 11:00:00',1),('/home','2026-11-24 23:59:59',0),('/pay','2026-11-24 12:00:00',0),('/pay','2026-11-24 13:00:00',0),('/home','2026-11-25 00:00:00',0),('/home','2026-11-25 08:00:00',0),('/cart','2026-11-25 09:00:00',0),('/cart','2026-11-25 09:30:00',0),('/cart','2026-11-25 10:00:00',0)]),
       I5([('/search','2026-11-23',60),('/search','2026-11-24',10),('/login','2026-11-24',7)],
          [('/search','2026-11-23 20:00:00',1),('/search','2026-11-24 01:00:00',0),('/search','2026-11-24 02:00:00',0),('/login','2026-11-24 03:00:00',0),('/login','2026-11-24 04:00:00',1),('/help','2026-11-24 05:00:00',0),('/help','2026-11-24 06:00:00',0),('/help','2026-11-25 06:00:00',0),('/search','2026-11-25 07:00:00',0)])]
R5 = "INSERT INTO daily_hits (page, day, hits) SELECT page, DATE(ts), COUNT(*) FROM raw_events WHERE processed = 0 GROUP BY page, DATE(ts) ON DUPLICATE KEY UPDATE hits = hits + VALUES(hits); UPDATE raw_events SET processed = 1 WHERE processed = 0;"
D5 = "SELECT page, day, hits FROM daily_hits ORDER BY page, day; SELECT id, page, ts, processed FROM raw_events ORDER BY id;"
b.nt('이벤트를 일별 카운터에 누적하기: INSERT ... SELECT ... ON DUPLICATE KEY UPDATE',
     '화면 조회 이벤트가 `raw_events` 에 쌓입니다. `processed = 0` 은 아직 집계하지 않은 이벤트입니다. 일별 조회수 표 `daily_hits`(`page`, `day`, `hits`, **(page, day) 가 기본키**)에 이것을 누적하려 합니다.\n\n1. 집계 안 된 이벤트를 **페이지·날짜별로 세어**, 이미 그 (페이지, 날짜) 행이 있으면 `hits` 에 **더하고**, 없으면 새 행을 넣습니다. (하나의 INSERT 문으로)\n2. 그 다음 방금 반영한 이벤트들을 `processed = 1` 로 바꿉니다. (이미 처리된 이벤트는 다시 세면 안 됩니다)\n\n두 문장을 `/tmp/q5.sql` 에 저장하세요.' + COMMON,
     '먼저 SELECT 로 페이지·날짜별 개수가 맞게 나오는지 보세요. 같은 (페이지, 날짜) 행이 이미 있을 때의 동작은 문법으로 지정할 수 있고, 덮어쓰기가 아니라 누적이어야 합니다. 처리 표시는 순서가 중요합니다.',
     "cat > /tmp/q5.sql <<'EOF'\nINSERT INTO daily_hits (page, day, hits)\nSELECT page, DATE(ts), COUNT(*) FROM raw_events WHERE processed = 0 GROUP BY page, DATE(ts)\nON DUPLICATE KEY UPDATE hits = hits + VALUES(hits);\nUPDATE raw_events SET processed = 1 WHERE processed = 0;\nEOF\nmariadb shop < /tmp/q5.sql\nmariadb shop -e 'SELECT * FROM daily_hits'\n\n# REPLACE INTO 로 쓰면 기존 hits 가 새로 센 값으로 덮인다. hits = VALUES(hits) 도 덮어쓰기다. 이 SQL 을 두 번 돌려도 processed 때문에 이중 집계되지 않는다",
     setup(I5s[0]), [chk('SQL 파일이 있다', '[ -s /tmp/q5.sql ]')] + states('/tmp/q5.sql', I5s, R5, D5, L2))

# ---- 6 INSERT IGNORE vs REPLACE
def I6(users, profiles):
    return ("CREATE TABLE users (id INT AUTO_INCREMENT PRIMARY KEY, email VARCHAR(40) NOT NULL UNIQUE, name VARCHAR(20) NOT NULL, plan VARCHAR(10) NOT NULL DEFAULT 'free') ENGINE=InnoDB; "
            "CREATE TABLE profiles (user_id INT PRIMARY KEY, bio VARCHAR(40), CONSTRAINT fk_prof FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE) ENGINE=InnoDB; CREATE TABLE signup_import (email VARCHAR(40) NOT NULL, name VARCHAR(20) NOT NULL) ENGINE=InnoDB; "
            + rows('users', users) + rows('profiles', profiles))
U6 = [[(1,'kim@example.com','Kim','pro'),(2,'lee@example.com','Lee','free'),(3,'park@example.com','Park','pro'),(7,'choi@example.com','Choi','free')],
      [(4,'han@example.com','Han','free'),(5,'jung@example.com','Jung','pro'),(9,'yoon@example.com','Yoon','pro'),(12,'seo@example.com','Seo','free')]]
IM6 = [[('Lee@Example.com','Lee2'),('new1@example.com','New One'),('kim@example.com','KIM'),('new2@example.com','New Two')],
       [('JUNG@example.com','Jung2'),('han@example.com','Han2'),('a@example.com','Aa'),('b@example.com','Bb'),('seo@example.com','Seo2')]]
I6s = [I6(U6[i], [(u[0], 'bio ' + u[2]) for u in U6[i] if u[0] != 2 and u[0] != 4]) + rows('signup_import', IM6[i]) for i in range(2)]
R6 = "INSERT IGNORE INTO users (email, name) SELECT email, name FROM signup_import;"
def D6(K): return f"SELECT IF(id<={K}, id, 'new'), email, name, plan FROM users ORDER BY email; SELECT user_id, bio FROM profiles ORDER BY user_id;"
b.nt('가입 목록 가져오기: 기존 회원은 그대로 두기 (INSERT IGNORE)',
     '제휴사가 보낸 가입자 목록이 `signup_import`(`email`, `name`)에 들어 있습니다. 이 목록을 `users` 에 반영하려 합니다. 규칙은 다음과 같습니다.\n\n- 목록에 있는 이메일이 **이미 `users` 에 있으면 그 회원은 아무것도 바꾸지 않습니다.** (id, 이름, 요금제, `profiles` 모두 그대로. 이메일은 대소문자를 구분하지 않고 UNIQUE 입니다)\n- 없는 이메일만 새 회원으로 넣습니다. (요금제는 기본값)\n\n하나의 INSERT 문으로 `/tmp/q6.sql` 에 저장하세요. (`REPLACE INTO` 로도 "넣어지긴" 합니다. 왜 쓰면 안 되는지 결과 표를 직접 비교해 보세요. 새 회원의 id 숫자는 채점에서 보지 않습니다.)' + COMMON,
     '중복 키 오류가 났을 때 그 행만 건너뛰고 나머지를 넣는 방법이 있습니다. 같은 효과를 `ON DUPLICATE KEY UPDATE` 로 "자기 자신을 그대로" 두는 식으로도 낼 수 있습니다. REPLACE 를 해 본 뒤 `users` 의 id 와 `profiles` 를 확인해 보세요.',
     "cat > /tmp/q6.sql <<'EOF'\nINSERT IGNORE INTO users (email, name) SELECT email, name FROM signup_import;\nEOF\nmariadb shop < /tmp/q6.sql\nmariadb shop -e 'SELECT * FROM users; SELECT * FROM profiles'\n\n# REPLACE 는 충돌한 행을 DELETE 하고 새로 INSERT 한다: 새 id 가 붙고, ON DELETE CASCADE 로 profiles 도 지워진다.\n# INSERT IGNORE 는 중복뿐 아니라 다른 오류(값 잘림 등)도 경고로 바꿔 조용히 넘기므로 SHOW WARNINGS 를 확인하는 습관이 필요하다",
     setup(I6s[0]), [chk('SQL 파일이 있다', '[ -s /tmp/q6.sql ]')] + [check(L2[k], '/tmp/q6.sql', [k], I6s, R6, D6(7 if k == 0 else 12)) for k in range(2)])

# ---- 7 safe updates
def I7(data): return "CREATE TABLE members (id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(10), plan VARCHAR(12) NOT NULL, last_login DATE) ENGINE=InnoDB; " + rows('members', data)
I7s = [I7([(1,'a','pro','2026-01-10'),(2,'b','pro','2026-09-01'),(3,'c','pro',None),(4,'d','enterprise','2026-02-01'),(5,'e','pro','2026-05-31'),(6,'f','free','2026-03-01'),(7,'g','pro','2026-06-01'),(8,'h','pro','2025-12-24')]),
       I7([(1,'p','pro','2026-06-02'),(2,'q','pro','2026-04-04'),(3,'r','enterprise','2026-01-01'),(4,'s','free',None),(5,'t','pro','2026-03-15'),(6,'u','pro',None),(7,'v','pro','2026-12-01'),(8,'w','pro','2025-11-11'),(9,'x','pro','2026-05-01')])]
R7 = "UPDATE members SET plan = 'free' WHERE id > 0 AND plan = 'pro' AND last_login < '2026-06-01';"
D7 = "SELECT id, name, plan, IFNULL(last_login,'~') FROM members ORDER BY id;"
BAN7 = "safe_updates|prepare|execute|concat|char[[:space:]]*\\("
extra7 = NORM('/tmp/q7.sql') + f"if grep -Eiq '{BAN7}' /tmp/.c_n.sql; then rm -f /tmp/.c_*; exit 1; fi; "
b.nt('안전 모드에 막힌 UPDATE: 키 없는 WHERE 를 풀기',
     '배포 도구는 실수를 막으려고 `mariadb --safe-updates`(안전 모드)로 SQL 을 실행합니다. 이 모드에서는 **키(인덱스)를 쓰지 않는 WHERE 만으로** UPDATE·DELETE 를 하면 `ERROR 1175` 로 거절됩니다. 먼저 이 SQL 을 `mariadb --safe-updates shop -e "..."` 로 실행해 오류를 직접 보세요.\n\n```\nUPDATE members SET plan = \'free\' WHERE plan = \'pro\' AND last_login < \'2026-06-01\'\n```\n\n의도는 **2026-06-01 이전에 마지막으로 접속한 `pro` 회원을 `free` 로 내리는 것**입니다. (접속 기록이 비어 있는 회원, 다른 요금제는 그대로) 안전 모드를 **끄지 않고** 같은 일을 하는 SQL 을 `/tmp/q7.sql` 에 저장하세요. 채점은 `--safe-updates` 로 실행합니다. 안전 모드 설정을 바꾸거나 문장을 조립해 우회하는 방법은 인정하지 않습니다.' + COMMON,
     '안전 모드는 WHERE 가 키를 범위나 값으로 제한하거나 LIMIT 이 있는지를 봅니다. 의도한 조건은 그대로 두세요. 바뀔 행은 먼저 SELECT 로 확인하세요.',
     "cat > /tmp/q7.sql <<'EOF'\nUPDATE members SET plan = 'free'\nWHERE id > 0 AND plan = 'pro' AND last_login < '2026-06-01';\nEOF\nmariadb --safe-updates shop < /tmp/q7.sql\nmariadb shop -e 'SELECT * FROM members'\n\n# 키 열(id)에 범위/동등 조건(id > 0 등)이 있어야 통과한다. id IS NOT NULL, id <> 0, id IN (SELECT ...) 은 여전히 1175. LIMIT 1000 을 붙이는 방법도 있다(상한이 대상 행 수보다 커야 의도대로). 안전 모드는 '실수로 WHERE 를 빼먹는 일'을 막는 안전장치라 끄는 것이 해결이 아니다",
     setup(I7s[0]), [chk('SQL 파일이 있다', '[ -s /tmp/q7.sql ]'), chk('안전 모드를 끄지 않고 고쳤다', NORM('/tmp/q7.sql') + f"[ -s /tmp/q7.sql ] && ! grep -Eiq '{BAN7}' /tmp/.c_n.sql; r=$?; rm -f /tmp/.c_*; [ $r = 0 ]")]
     + [check(L2[k] + ' (안전 모드)', '/tmp/q7.sql', [k], I7s, R7, D7, flags='--safe-updates', extra=extra7) for k in range(2)])

# ---- 8 DELETE RETURNING
def I8(data): return "CREATE TABLE sessions (id INT AUTO_INCREMENT PRIMARY KEY, user_id INT NOT NULL, token VARCHAR(12) NOT NULL, expires_at DATETIME NOT NULL) ENGINE=InnoDB; " + rows('sessions', data)
I8s = [I8([(1,10,'tk-a1','2026-11-24 23:59:59'),(2,11,'tk-b2','2026-11-25 00:00:00'),(3,12,'tk-c3','2026-11-20 08:00:00'),(4,10,'tk-d4','2026-12-01 09:00:00'),(5,13,'tk-e5','2026-11-01 10:00:00'),(6,14,'tk-f6','2027-01-01 00:00:00')]),
       I8([(1,21,'tk-g7','2026-11-25 00:00:01'),(2,22,'tk-h8','2026-10-10 10:00:00'),(3,22,'tk-i9','2026-11-24 12:00:00'),(4,23,'tk-j0','2026-09-09 09:00:00'),(5,24,'tk-k1','2026-12-31 23:59:59')])]
R8 = "DELETE FROM sessions WHERE expires_at < '2026-11-25 00:00:00' RETURNING user_id, token;"
D8 = "SELECT id, user_id, token, expires_at FROM sessions ORDER BY id;"
RE8 = "^[[:space:]]*delete[^;]*returning[^;]*;?[[:space:]]*$"
extra8 = NORM('/tmp/q8.sql') + f"if ! grep -Eiq '{RE8}' /tmp/.c_n.sql || grep -Eiq 'select' /tmp/.c_n.sql; then rm -f /tmp/.c_*; exit 1; fi; "
b.nt('만료 세션을 지우면서 지운 행 받기',
     '만료된 로그인 세션(`sessions` 에서 `expires_at` 이 **2026-11-25 00:00:00 보다 이전**인 것)을 지우면서, 지운 세션의 **`user_id`, `token` 순서로** 두 열을 그 자리에서 받아 오려 합니다. 먼저 SELECT 로 확인하고 DELETE 를 따로 하면 그 사이에 바뀔 수 있기 때문입니다.\n\nMariaDB 의 DELETE 는 지운 행을 결과로 돌려주는 기능이 있습니다. **DELETE 한 문장**으로 만료 세션을 지우고 그 두 열을 출력하는 SQL 을 `/tmp/q8.sql` 에 저장하세요. 채점은 지워진 뒤의 표와 **화면에 출력된 행**을 정답과 비교합니다. (다른 문장은 넣지 않습니다)' + COMMON,
     '`DELETE ... WHERE ...` 뒤에 지운 행에서 돌려받을 열을 적는 절이 있습니다(MariaDB 10.0 부터, 참고 문서의 DELETE 항목). SELECT 를 따로 쓰지 않고 한 문장으로 끝내세요.',
     "cat > /tmp/q8.sql <<'EOF'\nDELETE FROM sessions WHERE expires_at < '2026-11-25 00:00:00' RETURNING user_id, token;\nEOF\nmariadb -N shop < /tmp/q8.sql\nmariadb shop -e 'SELECT * FROM sessions'\n\n# RETURNING 은 지운(또는 INSERT 한) 행을 결과 집합으로 돌려준다. 앱은 지워진 세션의 사용자에게 알림을 보내거나 캐시를 비울 때 쓴다. INSERT ... RETURNING 은 10.5 부터라 새로 생긴 id 를 되받을 때 쓴다",
     setup(I8s[0]), [chk('SQL 파일이 있다', '[ -s /tmp/q8.sql ]'), chk('지운 행을 한 문장으로 돌려받는 DELETE 다', NORM('/tmp/q8.sql') + f"grep -Eiq '{RE8}' /tmp/.c_n.sql && ! grep -Eiq 'select' /tmp/.c_n.sql; r=$?; rm -f /tmp/.c_*; [ $r = 0 ]")]
     + [check(L2[k].replace('결과 표가', '지운 행 출력과 남은 표가'), '/tmp/q8.sql', [k], I8s, R8, D8, cmpout=True, extra=extra8) for k in range(2)])

# ---- choice / fill / order
b.choice('REPLACE INTO 로 요금제를 바꿨더니 프로필이 사라졌다', '운영자가 회원 한 명의 요금제를 바꾸려고 `REPLACE INTO users (id, email, name, plan) VALUES (7, \'a@example.com\', \'Choi\', \'pro\')` 를 실행했습니다. 오류는 없었는데 그 회원의 `profiles` 행이 사라졌습니다(`profiles.user_id` 는 `ON DELETE CASCADE` 외래 키). 가장 알맞은 설명은?', '"바꾼다"고 쓴 문장이 내부적으로 어떤 두 동작이었는지 생각해 보세요.',
         ['키가 겹치면 기존 행을 지우고 새로 넣는다. 그래서 연쇄 삭제로 자식 행이 사라진다',
          '겹친 행의 지정한 열만 UPDATE 하므로 정상이고, 프로필은 원래 없었을 것이다',
          '트랜잭션 밖에서 실행하면 자식 표를 모두 비운다',
          '외래 키가 있는 표에서는 TRUNCATE 와 같이 동작한다'], 0,
         '`REPLACE` 는 UNIQUE/PRIMARY KEY 가 겹치면 **기존 행을 지우고 새 행을 넣습니다**(두 동작). 그래서 ① 자식 표의 `ON DELETE CASCADE` 가 발동하고 ② 값을 적지 않은 열은 기본값으로 초기화되며 ③ 자동 증가 id 를 쓰는 표에서는 id 가 바뀔 수 있고 ④ DELETE·INSERT 트리거가 모두 실행됩니다. 일부 열만 바꾸려면 `UPDATE` 나 `INSERT ... ON DUPLICATE KEY UPDATE`, 기존 행을 지키려면 `INSERT IGNORE` 를 씁니다. 외래 키가 없어도 위 ②③은 그대로이므로 설정 표처럼 모든 열을 항상 통째로 쓰는 경우가 아니면 피하는 편이 안전합니다.')
b.fill('카운터를 누적하는 업서트', '페이지 조회 한 건을 일별 카운터에 반영합니다. 같은 (page, day) 행이 이미 있으면 `hits` 를 **1 늘리고**, 없으면 `hits = 1` 로 새로 넣는 문장을 완성하세요.', '겹쳤을 때는 지금 저장된 값을 기준으로 계산합니다.',
       "INSERT INTO daily_hits (page, day, hits) VALUES ('/home', '2026-11-25', 1) ON DUPLICATE KEY UPDATE hits = {0};", ['hits + 1', '1', 'hits', 'VALUES(hits)', '0'], [0],
       '`hits + 1` 은 기존 행의 현재 값에 1 을 더합니다. `1` 과 `VALUES(hits)`(새로 넣으려던 값 = 1)는 겹칠 때마다 카운터를 1 로 되돌리고, `hits` 는 아무것도 바꾸지 않으며, `0` 은 0 으로 초기화합니다. 여러 건을 모아 넣을 때는 `hits = hits + VALUES(hits)` 처럼 새 값을 더하는 형태를 씁니다.')
b.order('수천 행을 바꾸는 UPDATE 의 안전 절차', '운영 DB 에서 조건에 맞는 수천 행을 UPDATE 하려 합니다. 안전하게 하는 순서대로 놓으세요. (바뀐 행 수가 예상과 같았다고 가정합니다.)', '바꾸기 전에 확인하고, 확정은 확인 뒤에 합니다.',
        ['바뀐 행 수가 예상과 같은지 확인한다', '트랜잭션을 열기 전에 같은 WHERE 로 SELECT COUNT(*) 를 해 대상 건수를 센다', 'START TRANSACTION 으로 트랜잭션을 연다', 'COMMIT 으로 확정한다', 'UPDATE 를 실행한다'], [1, 2, 4, 0, 3],
        '먼저 같은 WHERE 의 `SELECT COUNT(*)` 로 대상 건수를 알아 둡니다. 트랜잭션을 열고 UPDATE 를 실행한 뒤 영향받은 행 수(Rows matched/changed)가 예상과 같은지 확인하고, 맞을 때만 COMMIT 합니다. 다르면 ROLLBACK 으로 취소하면 되므로 확정(COMMIT)이 마지막입니다. 엔진이 트랜잭션을 지원하지 않거나 DDL 이 끼면 롤백이 안 되니 백업이나 같은 조건의 SELECT 결과를 따로 남겨 둡니다.')

if __name__ == '__main__':
    preview(b)
