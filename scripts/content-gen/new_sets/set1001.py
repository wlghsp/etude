import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1001: 데이터베이스 단원 45(SQL 3 · 데이터 바꾸기) 쉬운 실습 — 운영 데이터를 안전하게 바꾸는 습관. 367(변경 손연습) 뒤에 둔다.
# 근거: 2026-12-04 실습 비중 보강. 단원 45 는 쉬운 실습이 367·972 둘이고 나머지 실습 셋(687·717·732)은 심화다.
#   번호 1000~1019 는 실습 비중 보강 세트용(코디네이터 2026-12-04).
# 비교한 세트: 367(INSERT·UPDATE·DELETE·COMMIT·ROLLBACK·INSERT SELECT 기본), 687·717·732(조인 UPDATE·업서트 등, 심화),
#   972(시스템 버전 표로 되살리기), 513(지워도 디스크가 안 줄어드는 이유), 561(배치 삭제·온라인 DDL).
# 새 각도: 지우기 전에 세어 보기, 클라이언트에 safe-updates 를 켜 두기, 바꾸기 전에 백업 표 만들기, 백업 표로 되돌리기,
#   TRUNCATE 로 비우고 번호 다시 시작, 외래 키에 막힌 삭제를 순서대로 풀기. safe-updates·TRUNCATE·1451 은 기존 실습에 없다.
# 기대값은 setup 이 만든 표에서 채점이 직접 다시 센다. 숫자를 외워 맞히지 못하게 행 수를 실행마다 조금씩 바꾼다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"
def sqlrun(sql):
    return put('/srv/.lab_setup.sql', sql) + "; mariadb --default-character-set=utf8mb4 < /srv/.lab_setup.sql; rm -f /srv/.lab_setup.sql"
def q(sql):
    return f'"$(mariadb -N shop -e "{sql}" 2>/dev/null)"'

BASE = """DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop;
CREATE TABLE customers (id INT PRIMARY KEY, name VARCHAR(20) NOT NULL) ENGINE=InnoDB;
CREATE TABLE orders (id INT AUTO_INCREMENT PRIMARY KEY, customer_id INT NOT NULL, status VARCHAR(10) NOT NULL, amount INT NOT NULL,
  created_at DATETIME NOT NULL, FOREIGN KEY (customer_id) REFERENCES customers(id)) ENGINE=InnoDB;
CREATE TABLE products (id INT PRIMARY KEY, name VARCHAR(20) NOT NULL, category VARCHAR(10) NOT NULL, price INT NOT NULL) ENGINE=InnoDB;
CREATE TABLE import_tmp (id INT AUTO_INCREMENT PRIMARY KEY, line VARCHAR(50)) ENGINE=InnoDB;
INSERT INTO customers SELECT seq, CONCAT('user', seq) FROM seq_1_to_20;
INSERT INTO products SELECT seq, CONCAT('P', seq), ELT(seq % 3 + 1, 'kbd', 'mouse', 'cable'), 1000 + seq * 100 FROM seq_1_to_30;
"""
# 주문: 실행마다 행 수가 조금씩 다르게(무작위 n 을 셸이 넣는다). 오래된 취소 주문, 최근 취소 주문, 정상 주문이 섞인다
ORDERS = """INSERT INTO orders (customer_id, status, amount, created_at)
  SELECT seq % 20 + 1, ELT(seq % 4 + 1, 'paid', 'canceled', 'paid', 'shipped'), seq * 10, CURDATE() - INTERVAL (CASE WHEN seq % 90 BETWEEN 28 AND 32 THEN 40 ELSE seq % 90 END) DAY + INTERVAL 12 HOUR FROM seq_1_to_@N@;"""

def SETUP(extra_sql=''):
    n = "n=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 60 + 120 ))"
    sql = BASE + ORDERS + extra_sql
    return DBUP + "; " + n + "; " + put('/srv/.lab_setup.sql', sql) + "; sed -i \"s/@N@/$n/\" /srv/.lab_setup.sql; mariadb --default-character-set=utf8mb4 < /srv/.lab_setup.sql; rm -f /srv/.lab_setup.sql; rm -f /root/.my.cnf; " + CLEAN

OLD = "status = 'canceled' AND created_at < CURDATE() - INTERVAL 30 DAY"

b = SetBuilder(1001, '데이터 안전하게 바꾸기 손연습: 지우기 전에 세기, safe-updates, 백업 표 먼저, 백업으로 되돌리기, TRUNCATE, 외래 키 순서',
               '운영 DB 에서 데이터를 바꾸거나 지울 때 사고를 막는 습관을 손으로 익힙니다. 지우기 전에 같은 조건으로 먼저 세고, 실수 방지 모드(safe-updates)를 켜 두고, 바꾸기 전에 백업 표를 만들고, 잘못 바꾼 값을 백업 표로 되돌리고, 임시 표를 TRUNCATE 로 비우고, 외래 키에 막힌 삭제를 순서대로 풉니다.',
               'linux-db', '데이터베이스', 45, 0, '🛟',
               [{"title": "DELETE", "url": "https://mariadb.com/kb/en/delete/"}, {"title": "mariadb 클라이언트 옵션(--safe-updates)", "url": "https://mariadb.com/kb/en/mariadb-command-line-client/"}, {"title": "TRUNCATE TABLE", "url": "https://mariadb.com/kb/en/truncate-table/"}, {"title": "외래 키", "url": "https://mariadb.com/kb/en/foreign-keys/"}], 1001)
b.use_case = '운영 DB 에서 데이터를 고치거나 지워야 할 때, 실수해도 되돌릴 수 있게 미리 세고 백업하고 막아 두는 데 써요.'

# 1
b.nt('지우기 전에 같은 조건으로 세기',
     '`shop` DB 의 `orders` 에서 **30일보다 오래된 취소 주문**(`status = \'canceled\'` 이고 `created_at` 이 30일보다 이전)을 지우려고 합니다. 지우기 전에 같은 조건으로 몇 건인지 세어 그 숫자를 `/tmp/count.txt` 에 적고, 그다음 그 주문들을 지우세요. 다른 주문은 남아 있어야 합니다.',
     '먼저 `SELECT COUNT(*) FROM orders WHERE 조건` 으로 세고, 숫자가 예상과 맞으면 **같은 WHERE** 로 `DELETE` 합니다. `-N` 을 주면 숫자만 나옵니다.',
     "mariadb -N shop -e \"SELECT COUNT(*) FROM orders WHERE " + OLD + "\" > /tmp/count.txt\ncat /tmp/count.txt\nmariadb shop -e \"DELETE FROM orders WHERE " + OLD + "\"\n\n# 세어 본 숫자와 DELETE 가 알려 주는 'N rows affected' 가 같아야 한다. 다르면 조건을 잘못 옮긴 것이다",
     SETUP("CREATE TABLE _before AS SELECT COUNT(*) c FROM orders WHERE " + OLD + "; CREATE TABLE _total AS SELECT COUNT(*) c FROM orders;"),
     [chk('센 숫자가 맞다', '[ "$(tr -d "[:space:]" < /tmp/count.txt 2>/dev/null)" = ' + q('SELECT c FROM _before') + ' ]'),
      chk('오래된 취소 주문이 없다', '[ ' + q("SELECT COUNT(*) FROM orders WHERE " + OLD.replace("'", "'")) + ' = 0 ]'),
      chk('다른 주문은 남아 있다', '[ ' + q('SELECT COUNT(*) FROM orders') + ' = ' + q('SELECT t.c - b.c FROM _total t, _before b') + ' ]')])

# 2
b.nt('실수 방지 모드 켜 두기',
     '이 서버에서 `mariadb` 클라이언트를 열 때마다 실수 방지 모드(safe-updates)가 켜지게 하세요. 이 모드에서는 키를 쓰는 WHERE 나 LIMIT 없이 UPDATE·DELETE 를 하면 거부됩니다. 설정은 root 의 클라이언트 설정 파일 `~/.my.cnf` 에 넣습니다.',
     '클라이언트 설정 파일은 `[mysql]` 같은 묶음 아래에 옵션 이름을 적습니다. 옵션 이름은 `mariadb --help | grep -i safe` 로 찾아보고, 넣은 뒤 `mariadb --print-defaults` 로 확인하세요. 경고가 보이면 그대로 읽어 보세요.',
     "printf '[mysql]\\nsafe-updates\\n' >> ~/.my.cnf\nchmod 600 ~/.my.cnf\nmariadb --print-defaults\nmariadb shop -e 'DELETE FROM import_tmp'\n\n# 남이 쓸 수 있는 설정 파일(World-writable)은 무시되므로 chmod 600 으로 막는다. 마지막 줄은 ERROR 1175 (You are using safe update mode ...) 로 거부된다. 꼭 필요할 때는 그 세션에서만 SET sql_safe_updates = 0 으로 끈다",
     SETUP(),
     [chk('클라이언트 기본 옵션에 safe-updates 가 있다', 'mariadb --print-defaults 2>/dev/null | grep -Eq -- "--(safe[-_]updates|i[-_]am[-_]a[-_]dummy)"'),
      chk('WHERE 없는 DELETE 가 거부된다', 'mariadb shop -e "DELETE FROM products" 2>&1 | grep -q 1175 && [ ' + q('SELECT COUNT(*) FROM products') + ' = 30 ]')])

# 3
b.nt('바꾸기 전에 백업 표 만들기',
     '`products` 에서 `kbd` 분류 상품의 가격을 10% 올리려고 합니다. 바꾸기 전에 지금 `kbd` 상품 행 전체를 새 표 `products_bak_kbd` 에 복사해 두고, 그다음 `kbd` 상품의 `price` 를 1.1배(정수)로 올리세요.',
     '`CREATE TABLE 새표 AS SELECT * FROM 원래표 WHERE 조건` 으로 백업하고, 같은 조건으로 `UPDATE ... SET price = ROUND(price * 1.1)` 하세요.',
     "mariadb shop -e \"CREATE TABLE products_bak_kbd AS SELECT * FROM products WHERE category = 'kbd'\"\nmariadb shop -e \"UPDATE products SET price = ROUND(price * 1.1) WHERE category = 'kbd'\"\nmariadb shop -e 'SELECT p.id, b.price AS old, p.price AS new FROM products p JOIN products_bak_kbd b USING (id)'\n\n# 백업 표는 일이 끝나고 확인이 끝난 뒤 지운다. 이름에 날짜나 작업명을 넣어 두면 나중에 무엇인지 안다",
     SETUP(),
     [chk('백업 표에 바꾸기 전 kbd 행이 모두 있다', '[ ' + q("SELECT COUNT(*) FROM products_bak_kbd WHERE category = 'kbd' AND price = 1000 + id * 100") + ' = 10 ] && [ ' + q('SELECT COUNT(*) FROM products_bak_kbd') + ' = 10 ]'),
      chk('kbd 가격이 1.1배로 올랐다', '[ ' + q("SELECT COUNT(*) FROM products WHERE category = 'kbd' AND price = ROUND((1000 + id * 100) * 1.1)") + ' = 10 ]'),
      chk('다른 분류는 그대로다', '[ ' + q("SELECT COUNT(*) FROM products WHERE category <> 'kbd' AND price = 1000 + id * 100") + ' = 20 ]')])

# 4
b.nt('잘못 바꾼 값을 백업 표로 되돌리기',
     '누군가 `mouse` 분류만 올려야 할 가격 인상을 WHERE 를 빠뜨려 **모든 상품**에 적용했습니다. 다행히 작업 전에 만든 백업 표 `products_bak` 이 있습니다. `mouse` 가 아닌 상품의 가격만 백업 표의 값으로 되돌리세요. `mouse` 상품은 올린 값 그대로 둡니다.',
     '`UPDATE products p JOIN products_bak b ON p.id = b.id SET p.price = b.price WHERE 조건` 처럼 두 표를 id 로 이어서 바꿉니다.',
     "mariadb shop -e \"UPDATE products p JOIN products_bak b ON p.id = b.id SET p.price = b.price WHERE p.category <> 'mouse'\"\nmariadb shop -e 'SELECT p.category, p.price, b.price FROM products p JOIN products_bak b USING (id) LIMIT 6'\n\n# 되돌리기 전에도 SELECT 로 같은 JOIN·WHERE 를 먼저 보고 몇 행인지 확인하는 것이 안전하다",
     SETUP("CREATE TABLE products_bak AS SELECT * FROM products; UPDATE products SET price = ROUND(price * 1.2);"),
     [chk('mouse 가 아닌 상품은 원래 값이다', '[ ' + q("SELECT COUNT(*) FROM products WHERE category <> 'mouse' AND price = 1000 + id * 100") + ' = 20 ]'),
      chk('mouse 상품은 올린 값 그대로다', '[ ' + q("SELECT COUNT(*) FROM products WHERE category = 'mouse' AND price = ROUND((1000 + id * 100) * 1.2)") + ' = 10 ]')])

# 5
b.nt('임시 표를 비우고 번호 다시 시작',
     '파일을 들여올 때 쓰는 임시 표 `import_tmp` 를 비우려고 합니다. 행을 모두 없애고, 다음에 넣는 행의 `id` 가 다시 1부터 시작하게 하세요. 표 자체는 남아 있어야 합니다.',
     '`DELETE FROM 표` 는 행만 지우고 번호(AUTO_INCREMENT)는 이어집니다. 표를 통째로 비우고 번호까지 처음으로 돌리는 명령이 따로 있습니다.',
     "mariadb shop -e 'TRUNCATE TABLE import_tmp'\nmariadb shop -e \"INSERT INTO import_tmp (line) VALUES ('test'); SELECT * FROM import_tmp; TRUNCATE TABLE import_tmp\"\n\n# TRUNCATE 는 표를 새로 만들듯 비워서 빠르고 번호도 처음으로 돌린다. 대신 되돌릴 수 없고(ROLLBACK 불가) WHERE 를 쓸 수 없다",
     SETUP("INSERT INTO import_tmp (line) SELECT CONCAT('row', seq) FROM seq_1_to_500; DELETE FROM import_tmp WHERE id > 450;"),
     [chk('표가 남아 있다', 'mariadb shop -e "SELECT 1 FROM import_tmp LIMIT 1" >/dev/null 2>&1'),
      chk('행이 없다', '[ ' + q('SELECT COUNT(*) FROM import_tmp') + ' = 0 ]'),
      chk('번호가 1부터 다시 시작한다', '[ ' + q("SELECT AUTO_INCREMENT FROM information_schema.tables WHERE table_schema = 'shop' AND table_name = 'import_tmp'") + ' = 1 ]')])

# 6
b.nt('외래 키에 막힌 삭제 풀기',
     '탈퇴한 고객 `7` 번을 `customers` 에서 지우려 하면 오류가 납니다. 먼저 `DELETE FROM customers WHERE id = 7` 을 실행해 보고 오류 번호(숫자 네 자리)를 `/tmp/errno.txt` 에 적으세요. 그다음 이 고객의 주문을 먼저 지우고 고객을 지우세요. 다른 고객과 주문은 그대로 둡니다.',
     '오류 메시지 `ERROR 숫자 (23000): Cannot delete or update a parent row` 의 숫자가 오류 번호입니다. 주문(`orders`)이 고객을 가리키고 있어서, 가리키는 쪽을 먼저 지워야 합니다.',
     "mariadb shop -e 'DELETE FROM customers WHERE id = 7'\necho 1451 > /tmp/errno.txt\nmariadb shop -e 'DELETE FROM orders WHERE customer_id = 7; DELETE FROM customers WHERE id = 7'\n\n# 1451 은 자식 행이 부모 행을 가리키고 있어서 부모를 지울 수 없다는 오류다. 지우는 대신 탈퇴 표시 열을 두는 설계도 흔하다",
     SETUP("CREATE TABLE _orders_total AS SELECT COUNT(*) c FROM orders; CREATE TABLE _orders_7 AS SELECT COUNT(*) c FROM orders WHERE customer_id = 7;"),
     [chk('오류 번호를 맞게 적었다', '[ "$(tr -d "[:space:]" < /tmp/errno.txt 2>/dev/null)" = 1451 ]'),
      chk('고객 7 과 그 주문이 없다', '[ ' + q('SELECT COUNT(*) FROM customers WHERE id = 7') + ' = 0 ] && [ ' + q('SELECT COUNT(*) FROM orders WHERE customer_id = 7') + ' = 0 ]'),
      chk('다른 고객과 주문은 그대로다', '[ ' + q('SELECT COUNT(*) FROM customers') + ' = 19 ] && [ ' + q('SELECT COUNT(*) FROM orders') + ' = ' + q('SELECT t.c - s.c FROM _orders_total t, _orders_7 s') + ' ]')])

b.choice('DELETE 와 TRUNCATE',
         '행 50만 개가 든 로그 표를 모두 비우려고 합니다. `TRUNCATE TABLE` 에 대한 설명으로 맞는 것은 무엇일까요?',
         'TRUNCATE 는 행을 하나씩 지우지 않습니다.',
         ["빠르고 AUTO_INCREMENT 도 처음으로 돌리지만, ROLLBACK 으로 되돌릴 수 없다", "WHERE 조건을 붙여 오래된 로그 행만 골라 비울 수 있고, 남은 행의 AUTO_INCREMENT 는 그대로 유지된다", "DELETE 와 똑같이 행마다 지우고 기록을 남기므로 속도 차이가 없지만, ROLLBACK 으로 되돌릴 수 있다", "다른 표의 외래 키가 가리키는 표도 참조 검사 없이 언제나 비울 수 있고, 번호도 처음으로 돌린다"], 0,
         'TRUNCATE 는 표를 다시 만들듯 비워 빠르고 번호도 처음으로 돌립니다. 대신 트랜잭션으로 되돌릴 수 없고 WHERE 를 쓸 수 없으며, 다른 표의 외래 키가 가리키는 표는 비울 수 없습니다.')

b.fill('지우기 전에 세기',
       '30일 지난 취소 주문을 지우기 전에, 같은 조건으로 몇 건인지 먼저 셉니다. 빈칸에 들어갈 것을 고르세요.',
       '행 수를 세는 함수입니다.',
       "SELECT {0} FROM orders WHERE status = 'canceled' AND created_at < CURDATE() - INTERVAL 30 DAY",
       ['COUNT(*)', 'SUM(*)', 'ROWS()', 'LENGTH(*)'], [0],
       '`COUNT(*)` 가 조건에 맞는 행 수를 셉니다. 이 숫자를 DELETE 가 알려 주는 affected rows 와 비교하면 조건을 잘못 옮기지 않았는지 확인할 수 있습니다.')

b.order('운영 데이터를 고치는 순서',
        '운영 표의 값을 고칩니다. 조건이 맞는지 미리 알고, 실수해도 되돌릴 길을 만든 뒤에 고치고, 고친 것을 확인하려고 합니다. 안전한 순서로 카드를 놓으세요.',
        '되돌릴 길은 고치기 전에 있어야 합니다.',
        ['UPDATE 로 값을 고친다', '고친 결과를 SELECT 로 확인한다', 'SELECT COUNT(*) 로 같은 조건의 행 수를 센다', 'CREATE TABLE ... AS SELECT 로 백업 표를 만든다'], [2, 3, 0, 1],
        '세어 보기로 조건이 맞는지 확인하고, 백업 표로 되돌릴 길을 만든 뒤 고치고, 결과를 확인합니다. 확인에서 이상하면 백업 표로 되돌립니다.')

if __name__ == '__main__':
    preview(b)
