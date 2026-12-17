import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 706: SQL 조회 실습 3 - 조인 뒤 집계 함정, 문자열·날짜 다루기, 두 표 대조 (단원 30 "SQL 1 · 조회")
# 비교한 기존 세트(데이터베이스 터미널 + 퀴즈 전체, 형제 세트 set641~697 제목):
#  - 657(NULL <> 함정·COALESCE 뺄셈·동점 페이지·LIKE 이스케이프·반열린 날짜 범위·대소문자 철자·COUNT 세 가지·NULL 정렬)
#  - 675(WHERE/HAVING·월별 피벗·그룹별 최신 한 건·열 조합 DISTINCT·이메일 도메인·DATEDIFF 연체·FIELD 정렬·동점 포함 상위 3)
#  - 126(구경하기), 366(단순 WHERE·JOIN·GROUP BY 손연습), 372(LEFT JOIN IS NULL·서브쿼리·CASE·COUNT DISTINCT 한 열),
#    374/523(윈도 함수), 509(IFNULL·COALESCE·REPLACE·ROUND·DATE_FORMAT·CASE 소개), 510(JOIN 종류·UNION), 522(서브쿼리·NOT EXISTS),
#    687(UPDATE/DELETE 쪽), 퀴즈 "JOIN 결과가 이상할 때"·"집계 결과가 이상할 때 점검"·"새 JOIN 쿼리 만드는 순서"(순서 문제)
# 이 세트의 새 각도(모두 SELECT 만으로 풀고, 새 행을 끼워 넣어도 맞아야 통과):
#  1 LEFT JOIN 의 ON 과 WHERE 위치: 조건 위치에 따라 주문 없는 회원이 사라진다 (372 는 IS NULL 로 짝 없는 행 찾기, 여기는 짝 없는 회원을 0 으로 남기는 집계)
#  2 JOIN 후 SUM 이 부풀어 오르는 문제(주문 x 항목 행 증식), SUM(DISTINCT) 꼼수가 같은 금액에서 틀린다 (366/372 의 JOIN 합계는 1:N 한 단계)
#  3 GROUP_CONCAT: 한 칸에 목록 만들기(순서·구분자·DISTINCT) (어느 세트에도 없음)
#  4 중복 가입 찾기: 공백·대소문자를 정리한 값으로 묶기, NULL 은 중복이 아님 (675 는 도메인 통계, 657 은 대소문자 철자 세기)
#  5 분류별 매출 비중(%): 전체 합계를 서브쿼리로 나눠 소수 첫째 자리 반올림 (522 는 평균 비교)
#  6 TIMESTAMPDIFF 로 가입 후 첫 주문까지 완전한 일수: MIN + DATEDIFF 와의 차이 (675 의 DATEDIFF 연체와 다른 함수·다른 의미)
#  7 'A-10' 이 'A-2' 보다 앞서는 문자열 정렬: 번호 부분만 숫자로 (675 FIELD 는 업무 순서, 여기는 자연 정렬)
#  8 이관 전후 두 표 대조: NULL 이 값으로, 값이 NULL 로 바뀐 행까지 찾는 NULL 안전 비교 (657 은 NULL 필터 함정, 여기는 두 표 사이 비교)
# 객관식(숫자와 글자 비교의 암묵 변환), 빈칸(LAST_DAY 와 월 더하기 보정), 순서(이관 후 두 표를 좁혀 가며 대조하는 순서)

# (id, name, email, city, joined_at)
CUST = [
 (1, 'Kim', 'kim@example.com', 'Seoul', '2026-08-01 09:00:00'), (2, 'Lee', 'lee@example.com', 'Busan', '2026-08-10 22:30:00'),
 (3, 'Park', 'park@example.com', 'Seoul', '2026-09-02 12:00:00'), (4, 'Choi', 'choi@example.com', 'Daegu', '2026-09-15 08:00:00'),
 (5, 'Jung', 'jung@example.com', None, '2026-10-01 10:00:00'), (6, 'Han', 'han@example.com', 'Seoul', '2026-10-05 14:00:00'),
 (7, 'Yoon', 'yoon@example.com', 'Busan', '2026-10-20 09:30:00'), (8, 'Lim', None, 'Seoul', '2026-10-25 18:00:00'),
 (9, 'Han2', ' Han@Example.com', 'Incheon', '2026-11-01 11:00:00'), (10, 'Yoon2', 'yoon@example.org', 'Daegu', '2026-11-03 07:00:00'),
 (11, 'Song', None, 'Busan', '2026-11-10 20:00:00'), (12, 'Oh', 'HAN@EXAMPLE.COM ', 'Seoul', '2026-11-12 13:00:00'),
 (13, 'Bae', 'bae@example.com', 'Seoul', '2026-11-20 06:00:00'), (14, 'Kwon', 'kwon@example.com', 'Busan', '2026-11-22 23:00:00')]
# 이관 후 표: 2 도시 철자 변경, 5 NULL->값, 8 NULL->빈 글자, 9 이메일 정리, 13 값->NULL, 14 누락, 99 이관 표에만 있음
MIG = [
 (1, 'Kim', 'kim@example.com', 'Seoul'), (2, 'Lee', 'lee@example.com', 'Pusan'), (3, 'Park', 'park@example.com', 'Seoul'),
 (4, 'Choi', 'choi@example.com', 'Daegu'), (5, 'Jung', 'jung@example.com', 'Seoul'), (6, 'Han', 'han@example.com', 'Seoul'),
 (7, 'Yoon', 'yoon@example.com', 'Busan'), (8, 'Lim', '', 'Seoul'), (9, 'Han2', 'han@example.com', 'Incheon'),
 (10, 'Yoon2', 'yoon@example.org', 'Daegu'), (11, 'Song', None, 'Busan'), (12, 'Oh', 'HAN@EXAMPLE.COM ', 'Seoul'),
 (13, 'Bae', 'bae@example.com', None), (99, 'Extra', 'extra@example.com', 'Seoul')]
PRODS = [('A-1', '키보드', '주변기기', 30000), ('A-2', '마우스', '주변기기', 12000), ('A-9', '모니터암', '주변기기', 45000),
         ('A-10', '웹캠', '주변기기', 27000), ('A-11', '헤드셋', '주변기기', 62000), ('B-3', 'HDMI 케이블', '케이블', 9000),
         ('B-12', 'USB-C 케이블', '케이블', 15000), ('B-20', '랜선', '케이블', 4500), ('B-100', '전원 멀티탭', '케이블', 11000),
         ('C-7', 'SSD', '저장장치', 52000), ('C-15', '외장하드', '저장장치', 70000)]
PRICE = {p[0]: p[3] for p in PRODS}
# (order id, customer, status, created_at, [(상품코드, 수량)])
ORD0 = [
 (1, 1, 'paid', '2026-08-02 08:00:00', [('A-1', 1), ('B-3', 2)]), (2, 1, 'paid', '2026-09-10 10:00:00', [('A-2', 1)]),
 (3, 1, 'canceled', '2026-09-11 10:00:00', [('B-20', 2)]), (4, 2, 'paid', '2026-08-14 12:00:00', [('A-9', 1)]),
 (5, 2, 'pending', '2026-09-01 09:00:00', [('B-12', 1), ('B-3', 1)]), (6, 3, 'canceled', '2026-09-05 10:00:00', [('B-100', 1)]),
 (7, 3, 'canceled', '2026-09-06 10:00:00', [('B-12', 1)]), (8, 4, 'paid', '2026-09-15 20:00:00', [('A-11', 1)]),
 (9, 4, 'paid', '2026-10-01 10:00:00', [('C-7', 1), ('A-2', 2)]), (10, 5, 'pending', '2026-10-02 10:00:00', [('A-10', 1)]),
 (11, 6, 'paid', '2026-10-06 14:00:00', [('A-10', 1)]), (12, 7, 'paid', '2026-10-21 08:00:00', [('A-10', 1)]),
 (13, 7, 'paid', '2026-11-05 10:00:00', [('A-10', 1)]), (14, 9, 'paid', '2026-11-02 10:00:00', [('A-1', 1), ('B-3', 1)]),
 (15, 9, 'canceled', '2026-11-03 10:00:00', [('B-20', 1)]), (16, 10, 'paid', '2026-11-13 12:00:00', [('C-15', 1)]),
 (17, 12, 'paid', '2026-11-15 13:00:00', [('B-3', 1)]), (18, None, 'paid', '2026-11-16 09:00:00', [('B-3', 1), ('B-20', 1)])]
def sqlv(r): return '(' + ','.join('NULL' if v is None else (str(v) if isinstance(v, int) else "'" + v + "'") for v in r) + ')'
ORDERS = [(o[0], o[1], o[2], sum(PRICE[c] * q for c, q in o[4]), o[3]) for o in ORD0]
ITEMS, _n = [], 0
for o in ORD0:
    for c, q in o[4]:
        _n += 1; ITEMS.append((_n, o[0], c, q, PRICE[c]))
SHOPSQL = ("DROP DATABASE IF EXISTS shop; CREATE DATABASE shop CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci; USE shop; "
 "DROP USER IF EXISTS 'chkro'@'localhost'; CREATE USER 'chkro'@'localhost'; GRANT SELECT ON shop.* TO 'chkro'@'localhost'; "
 "CREATE TABLE customers (id INT PRIMARY KEY, name VARCHAR(20) NOT NULL, email VARCHAR(40), city VARCHAR(20), joined_at DATETIME NOT NULL) ENGINE=InnoDB; "
 "CREATE TABLE customers_migrated (id INT PRIMARY KEY, name VARCHAR(20) NOT NULL, email VARCHAR(40), city VARCHAR(20)) ENGINE=InnoDB; "
 "CREATE TABLE products (code VARCHAR(10) PRIMARY KEY, name VARCHAR(30) NOT NULL, category VARCHAR(20) NOT NULL, price INT NOT NULL) ENGINE=InnoDB; "
 "CREATE TABLE orders (id INT PRIMARY KEY, customer_id INT, status VARCHAR(10) NOT NULL, amount INT NOT NULL, created_at DATETIME NOT NULL) ENGINE=InnoDB; "
 "CREATE TABLE order_items (id INT PRIMARY KEY, order_id INT NOT NULL, product_code VARCHAR(10) NOT NULL, qty INT NOT NULL, unit_price INT NOT NULL) ENGINE=InnoDB; "
 "INSERT INTO customers VALUES " + ','.join(sqlv(r) for r in CUST) + "; INSERT INTO customers_migrated VALUES " + ','.join(sqlv(r) for r in MIG) +
 "; INSERT INTO products VALUES " + ','.join(sqlv(r) for r in PRODS) + "; INSERT INTO orders VALUES " + ','.join(sqlv(r) for r in ORDERS) +
 "; INSERT INTO order_items VALUES " + ','.join(sqlv(r) for r in ITEMS) + ";")
def put(path, text): return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"
SETUP = DBUP + "; " + put('/tmp/.shop_setup.sql', SHOPSQL) + "; mariadb < /tmp/.shop_setup.sql; " + CLEAN
RESET = ("DELETE FROM order_items WHERE id>=9000; DELETE FROM orders WHERE id>=9000; DELETE FROM customers WHERE id>=9000; "
         "DELETE FROM customers_migrated WHERE id>=9000; DELETE FROM products WHERE name LIKE '임시%';")

def same(label, qf, ref, extra=None, srt=None):
    """저장한 SQL(qf)의 결과가 정답 쿼리(ref)의 결과와 같은지. extra 가 있으면 새 행을 끼워 넣고 다시 비교한 뒤 되돌린다."""
    # 정답 쿼리를 학습자 SQL 보다 먼저 실행하고, 학습자 SQL 은 SELECT 권한만 있는 계정(chkro)으로 실행한다 (데이터를 바꾸는 꼼수 방지)
    pre = put('/tmp/chk_ref.sql', ref) + '; rm -f /tmp/chk_a.out /tmp/chk_b.out; '
    run = f"mariadb -N shop < /tmp/chk_ref.sql > /tmp/chk_b.out; if grep -Eiq '[\\\\][!.]|^[[:space:]]*(system|source)([^a-z0-9_]|$)' {qf}; then : > /tmp/chk_a.out; else mariadb --binary-mode -uchkro -N shop < {qf} > /tmp/chk_a.out 2>/dev/null; fi; "
    if srt: run += "sort /tmp/chk_a.out -o /tmp/chk_a.out; sort /tmp/chk_b.out -o /tmp/chk_b.out; "
    cmpc = "[ -s /tmp/chk_b.out ] && cmp -s /tmp/chk_a.out /tmp/chk_b.out"
    if extra is None:
        return chk(label, pre + run + cmpc + "; r=$?; rm -f /tmp/chk_*; [ $r = 0 ]")
    return chk(label, pre + put('/tmp/chk_extra.sql', extra) + "; mariadb shop < /tmp/chk_extra.sql; " + run + cmpc + f"; r=$?; mariadb shop -e \"{RESET}\"; rm -f /tmp/chk_*; [ $r = 0 ]")

b = SetBuilder(706, 'SQL 조회 실습 3: 조인 뒤 집계, 한 칸 목록, 중복 찾기, 첫 주문까지, 두 표 대조',
               '쇼핑몰 데이터에서 JOIN 이 끼면 생기는 함정과 보고서용 조회를 직접 SQL 로 작성합니다. LEFT JOIN 의 ON 과 WHERE 위치, 주문 x 항목 JOIN 뒤 합계가 부풀어 오르는 문제, GROUP_CONCAT 으로 한 칸 목록 만들기, 공백·대소문자가 다른 중복 가입 찾기, 분류별 매출 비중, 가입 후 첫 주문까지 걸린 일수, A-10 이 A-2 보다 앞서는 정렬, 이관 전후 두 표의 NULL 안전 대조를 다룹니다. 글자와 숫자 비교, LAST_DAY, 대조 순서도 짚습니다.',
               'linux-db', '데이터베이스', 30, 90, '🧮',
               [{"title": "GROUP_CONCAT", "url": "https://mariadb.com/kb/en/group_concat/"}, {"title": "TIMESTAMPDIFF", "url": "https://mariadb.com/kb/en/timestampdiff/"}, {"title": "NULL-safe equal (<=>)", "url": "https://mariadb.com/kb/en/null-safe-equal/"}], 706)
COMMON = '\n\n`shop` 데이터베이스에 `customers`, `customers_migrated`, `products`, `orders`, `order_items` 표가 있습니다. (`SHOW TABLES;`, `DESCRIBE orders;` 로 열을 보세요.) 모든 주문에는 항목이 하나 이상 있고, `orders.amount` 는 그 주문 항목들의 `qty * unit_price` 합입니다. SQL 을 파일로 저장하면, 채점이 `mariadb -N shop < 파일` 로 직접 실행해 정답 쿼리의 결과와 비교합니다. 정답 값을 손으로 적은 파일은 데이터가 바뀌면 틀립니다.'
def sol(n, sql, note): return f"cat > /tmp/q{n}.sql <<'EOF'\n{sql}\nEOF\nmariadb -N shop < /tmp/q{n}.sql\n\n# {note}"
def has(n): return chk('SQL 파일이 있다', f'[ -s /tmp/q{n}.sql ]')
def ins_o(rows):
    """rows: (id, customer, status, created_at, [(상품코드, 수량, 단가)]) -> orders + order_items INSERT (항목 id 는 주문 id*10+순번)"""
    os_, is_ = [], []
    for oid, cu, st, ts, its in rows:
        os_.append(sqlv((oid, cu, st, sum(q * p for _, q, p in its), ts)))
        for k, (c, q, p) in enumerate(its): is_.append(sqlv((oid * 10 + k, oid, c, q, p)))
    return "INSERT INTO orders VALUES " + ','.join(os_) + "; INSERT INTO order_items VALUES " + ','.join(is_) + ";"
def ins_c(rows): return "INSERT INTO customers VALUES " + ','.join(sqlv(r) for r in rows) + ";"

# 1
REF1 = "SELECT c.id, COUNT(o.id), COALESCE(SUM(o.amount),0) FROM customers c LEFT JOIN orders o ON o.customer_id=c.id AND o.status='paid' GROUP BY c.id ORDER BY c.id"
b.nt('모든 회원의 결제 완료 건수와 금액: 주문 없는 회원도 0 으로',
     '월간 리포트에 **모든 회원**을 한 줄씩 넣어야 합니다. 열은 순서대로 (1) 회원 `id` (2) **결제 완료(`paid`) 주문 건수** (3) **결제 완료 주문의 `amount` 합계**이고, `id` 오름차순으로 정렬합니다. 결제 완료 주문이 하나도 없는 회원(주문이 아예 없거나 취소·대기뿐인 회원)도 빠지지 않고 건수 0, 금액 0 으로 나와야 합니다.\n\n이 SQL 을 `/tmp/q1.sql` 에 저장하세요.' + COMMON,
     '회원 표를 기준으로 주문을 붙이되, 상태 조건을 어디에 쓰느냐에 따라 주문 없는 회원이 사라질 수 있습니다. 조건을 한 번은 WHERE 에, 한 번은 다른 곳에 써서 행 수를 비교해 보세요. 합계가 비어 있을 때의 값도 확인하세요.',
     sol(1, "SELECT c.id, COUNT(o.id), COALESCE(SUM(o.amount), 0)\nFROM customers c LEFT JOIN orders o ON o.customer_id = c.id AND o.status = 'paid'\nGROUP BY c.id ORDER BY c.id;",
         "상태 조건을 ON 에 쓰면 조건이 안 맞는 주문은 붙지 않을 뿐 회원은 남는다. WHERE o.status='paid' 로 쓰면 NULL 로 채워진 행이 걸러져 LEFT JOIN 이 INNER JOIN 처럼 동작한다. COUNT(o.id) 는 NULL 을 세지 않아 0, SUM 은 NULL 이라 COALESCE 가 필요하다"),
     SETUP, [has(1), same('실행 결과가 정답 쿼리와 같다', '/tmp/q1.sql', REF1),
             same('새 회원·새 주문이 생겨도 같다', '/tmp/q1.sql', REF1,
                  extra=ins_c([(9001, 'N1', None, None, '2026-12-01 10:00:00'), (9002, 'N2', None, None, '2026-12-01 10:00:00'), (9003, 'N3', None, None, '2026-12-01 10:00:00')]) +
                        ins_o([(9001, 9002, 'canceled', '2026-12-02 10:00:00', [('A-1', 1, 30000)]), (9002, 9003, 'paid', '2026-12-02 10:00:00', [('A-2', 1, 12000)]), (9003, 9003, 'pending', '2026-12-02 11:00:00', [('A-2', 1, 12000)])]))])
# 2
REF2 = "SELECT o.customer_id, COUNT(*), SUM(o.amount), SUM(t.q) FROM orders o JOIN (SELECT order_id, SUM(qty) q FROM order_items GROUP BY order_id) t ON t.order_id=o.id WHERE o.status='paid' AND o.customer_id IS NOT NULL GROUP BY o.customer_id ORDER BY o.customer_id"
b.nt('회원별 주문 금액과 팔린 수량: JOIN 하면 금액이 부풀어 오른다',
     '결제 완료(`paid`) 주문만 놓고 회원별 숫자 세 개가 필요합니다. 열은 순서대로 (1) `customer_id` (2) 주문 건수 (3) 주문 금액(`orders.amount`) 합계 (4) 팔린 **수량(`order_items.qty`) 합계**이고, `customer_id` 오름차순입니다. 회원이 아닌 주문(`customer_id` 가 NULL)은 뺍니다.\n\n`orders` 와 `order_items` 를 그냥 JOIN 해서 합계를 내면 항목이 여러 개인 주문의 금액이 항목 수만큼 중복으로 더해집니다. 같은 금액의 주문이 여럿이어도 맞게 나오는 SQL 을 `/tmp/q2.sql` 에 저장하세요.' + COMMON,
     '주문 한 줄에 항목이 여러 줄 붙으면 주문의 열도 그만큼 반복됩니다. 합치기 전에 항목을 주문 한 줄 단위로 먼저 줄이는 방법이 있습니다. 중복을 없애는 키워드로 금액을 합쳐 보면 왜 믿을 수 없는지도 확인해 보세요.',
     sol(2, "SELECT o.customer_id, COUNT(*), SUM(o.amount), SUM(t.q)\nFROM orders o JOIN (SELECT order_id, SUM(qty) AS q FROM order_items GROUP BY order_id) t ON t.order_id = o.id\nWHERE o.status = 'paid' AND o.customer_id IS NOT NULL\nGROUP BY o.customer_id ORDER BY o.customer_id;",
         "항목을 주문 단위로 먼저 합친 뒤 JOIN 하면 주문 한 줄이 한 번만 나온다. 상관 서브쿼리로 수량만 따로 구해도 같다. SUM(DISTINCT o.amount) 는 금액이 같은 두 주문을 하나로 세어 틀리고, JOIN 뒤 COUNT(*) 도 항목 수만큼 부풀어 틀린다"),
     SETUP, [has(2), same('실행 결과가 정답 쿼리와 같다', '/tmp/q2.sql', REF2),
             same('금액이 같은 새 주문이 생겨도 같다', '/tmp/q2.sql', REF2,
                  extra=ins_c([(9001, 'N1', None, None, '2026-12-01 10:00:00')]) +
                        ins_o([(9001, 9001, 'paid', '2026-12-02 10:00:00', [('A-1', 1, 30000), ('B-3', 3, 9000)]), (9002, 9001, 'paid', '2026-12-03 10:00:00', [('A-1', 1, 30000), ('B-3', 3, 9000)]),
                               (9003, 9001, 'canceled', '2026-12-04 10:00:00', [('C-7', 5, 52000)]), (9004, 4, 'paid', '2026-12-04 10:00:00', [('B-20', 4, 4500)])]))])
# 3
REF3 = "SELECT customer_id, GROUP_CONCAT(id ORDER BY id DESC SEPARATOR '/'), GROUP_CONCAT(DISTINCT status ORDER BY status SEPARATOR ',') FROM orders WHERE customer_id IS NOT NULL GROUP BY customer_id ORDER BY customer_id"
b.nt('회원별 주문 번호 목록을 한 칸에 모으기',
     'CS 화면에 회원마다 **한 줄**로 주문 이력을 보여 주려 합니다. 주문이 있는 회원(`customer_id` 가 NULL 인 주문은 제외)마다 열은 순서대로 (1) `customer_id` (2) **주문 `id` 를 큰 번호부터 슬래시(`/`)로 이어 한 칸에** (예: `9/5/2` 처럼) (3) 그 회원 주문에 나타난 **서로 다른 상태를 알파벳 순서로 쉼표(`,`)로 이어 한 칸에** 이고, `customer_id` 오름차순으로 정렬합니다. 취소·대기 주문도 모두 포함합니다.\n\n이 SQL 을 `/tmp/q3.sql` 에 저장하세요.' + COMMON,
     '묶음 안의 여러 값을 하나의 글자로 이어 주는 집계 함수가 있습니다. 그 함수의 괄호 안에서 정렬 방식과 구분자를 지정할 수 있고, 같은 값을 한 번만 쓰는 것도 가능합니다. 기본 구분자가 무엇인지부터 실험해 보세요.',
     sol(3, "SELECT customer_id,\n  GROUP_CONCAT(id ORDER BY id DESC SEPARATOR '/'),\n  GROUP_CONCAT(DISTINCT status ORDER BY status SEPARATOR ',')\nFROM orders WHERE customer_id IS NOT NULL GROUP BY customer_id ORDER BY customer_id;",
         "GROUP_CONCAT 의 기본 구분자는 쉼표이고 ORDER BY·SEPARATOR·DISTINCT 를 함수 안에 쓴다. 이어 붙인 결과 길이는 group_concat_max_len(기본 1MB)을 넘으면 조용히 잘린다"),
     SETUP, [has(3), same('실행 결과가 정답 쿼리와 같다', '/tmp/q3.sql', REF3),
             same('새 주문이 생겨도 같다', '/tmp/q3.sql', REF3,
                  extra=ins_c([(9001, 'N1', None, None, '2026-12-01 10:00:00')]) +
                        ins_o([(9001, 9001, 'paid', '2026-12-02 10:00:00', [('A-1', 1, 30000)]), (9002, 9001, 'canceled', '2026-12-03 10:00:00', [('A-1', 1, 30000)]), (9003, 9001, 'paid', '2026-12-04 10:00:00', [('A-1', 1, 30000)]), (9004, 4, 'pending', '2026-12-05 10:00:00', [('A-2', 1, 12000)]), (9005, None, 'paid', '2026-12-05 10:00:00', [('A-2', 1, 12000)])]))])
# 4
REF4 = "SELECT TRIM(LOWER(email)) e, COUNT(*) FROM customers WHERE email IS NOT NULL GROUP BY e HAVING COUNT(*) > 1 ORDER BY e"
b.nt('같은 이메일로 여러 번 가입한 사람 찾기',
     '가입 데이터를 정리하려고 **같은 이메일로 여러 번 가입한 경우**를 찾으려 합니다. 이메일은 입력할 때 앞뒤 공백이나 대소문자가 섞여 들어와 글자가 조금씩 달라도 같은 주소로 봐야 합니다. 이메일이 비어 있는(NULL) 가입자는 "주소를 모르는 것"일 뿐 서로 같은 주소가 아니므로 대상이 아닙니다.\n\n정리한 주소(앞뒤 공백을 없애고 **소문자로** 바꾼 값)와 그 주소로 가입한 **횟수**를 뽑되, **2회 이상**인 주소만 주소 글자 순으로 정렬해 보여 주는 SQL 을 `/tmp/q4.sql` 에 저장하세요.' + COMMON,
     '눈으로는 같아 보여도 값이 같은지는 다릅니다. `SELECT CONCAT("[", email, "]"), email FROM customers` 처럼 감싸 보면 공백이 보입니다. 먼저 값을 정리한 뒤 그 값으로 묶고, NULL 이 한 묶음으로 세어지지 않는지도 확인하세요.',
     sol(4, "SELECT TRIM(LOWER(email)) AS e, COUNT(*) FROM customers\nWHERE email IS NOT NULL GROUP BY e HAVING COUNT(*) > 1 ORDER BY e;",
         "TRIM 과 LOWER 를 씌운 값으로 GROUP BY 한다. NULL 끼리는 GROUP BY 에서 한 묶음이 되므로 WHERE email IS NOT NULL 로 빼야 NULL 이 '중복 가입'으로 나오지 않는다"),
     SETUP, [has(4), same('실행 결과가 정답 쿼리와 같다', '/tmp/q4.sql', REF4),
             same('새 가입자가 생겨도 같다', '/tmp/q4.sql', REF4,
                  extra=ins_c([(9001, 'N1', 'bae@example.com', 'Seoul', '2026-12-01 10:00:00'), (9002, 'N2', '  BAE@Example.com', 'Seoul', '2026-12-01 10:00:00'), (9003, 'N3', None, 'Seoul', '2026-12-01 10:00:00'),
                               (9004, 'N4', 'new@example.com', 'Seoul', '2026-12-01 10:00:00'), (9005, 'N5', 'NEW@example.com', 'Seoul', '2026-12-01 10:00:00'), (9006, 'N6', 'solo@example.com', 'Seoul', '2026-12-01 10:00:00')]))])
# 5
REF5 = "SELECT p.category, SUM(i.qty*i.unit_price) r, ROUND(100*SUM(i.qty*i.unit_price)/(SELECT SUM(i2.qty*i2.unit_price) FROM order_items i2 JOIN orders o2 ON o2.id=i2.order_id WHERE o2.status='paid'),1) FROM order_items i JOIN orders o ON o.id=i.order_id JOIN products p ON p.code=i.product_code WHERE o.status='paid' GROUP BY p.category ORDER BY r DESC, p.category"
b.nt('분류별 매출과 전체에서 차지하는 비중(%)',
     '경영 보고에 **분류(`products.category`)별 매출과 비중**이 필요합니다. 매출은 **결제 완료(`paid`) 주문**의 항목에서 `qty * unit_price` 를 더한 값입니다. 취소·대기 주문은 뺍니다. 열은 순서대로 (1) 분류 (2) 매출 합계 (3) 전체 결제 완료 매출에서 차지하는 비중(%)을 **소수 첫째 자리까지 반올림**한 값(예: `43.2`)이고, **매출이 큰 순**, 같으면 분류 글자 순으로 정렬합니다.\n\n이 SQL 을 `/tmp/q5.sql` 에 저장하세요. 전체 매출 숫자를 직접 적지 않아야 합니다.' + COMMON,
     '비중은 분류별 합계를 전체 합계로 나눈 값입니다. 전체 합계는 같은 조건으로 한 번 더 구하는 서브쿼리로 쓸 수 있습니다. 분류 이름은 상품 표에 있으니 항목에서 상품 코드로 이어야 합니다.',
     sol(5, "SELECT p.category, SUM(i.qty * i.unit_price) AS rev,\n  ROUND(100 * SUM(i.qty * i.unit_price) / (SELECT SUM(i2.qty * i2.unit_price) FROM order_items i2 JOIN orders o2 ON o2.id = i2.order_id WHERE o2.status = 'paid'), 1) AS pct\nFROM order_items i JOIN orders o ON o.id = i.order_id JOIN products p ON p.code = i.product_code\nWHERE o.status = 'paid' GROUP BY p.category ORDER BY rev DESC, p.category;",
         "전체 합계를 스칼라 서브쿼리로 구해 나눈다. 같은 조건을 분모에도 똑같이 줘야 비중의 합이 100 에 가깝다. 윈도 함수 SUM(SUM(...)) OVER () 로도 같은 값을 얻는다"),
     SETUP, [has(5), same('실행 결과(순서까지)가 정답과 같다', '/tmp/q5.sql', REF5),
             same('새 분류·새 주문이 생겨도 같다', '/tmp/q5.sql', REF5,
                  extra="INSERT INTO products VALUES ('Z-1','임시 노트','문구',2500),('Z-2','임시 펜','문구',1500); " +
                        ins_o([(9001, 1, 'paid', '2026-12-02 10:00:00', [('Z-1', 8, 2500), ('Z-2', 4, 1500), ('B-3', 1, 9000)]), (9002, 2, 'canceled', '2026-12-02 10:00:00', [('C-15', 9, 70000)]), (9003, 4, 'paid', '2026-12-03 10:00:00', [('C-7', 1, 52000)])]))])
# 6
REF6 = "SELECT c.id, TIMESTAMPDIFF(DAY, c.joined_at, MIN(o.created_at)) FROM customers c JOIN orders o ON o.customer_id=c.id GROUP BY c.id, c.joined_at ORDER BY c.id"
b.nt('가입하고 첫 주문까지 며칠 걸렸나',
     '신규 회원이 얼마나 빨리 첫 구매를 하는지 보려 합니다. 주문이 하나라도 있는 회원마다 열은 순서대로 (1) 회원 `id` (2) **가입 시각(`joined_at`)부터 가장 이른 주문 시각(`created_at`)까지 지난 완전한 일수**입니다. 24시간이 다 차야 하루로 세고 소수점 아래는 버립니다(가입 23시간 뒤 주문이면 0일). 주문 상태는 따지지 않고 가장 이른 주문을 쓰며, 주문이 없는 회원은 뺍니다. `id` 오름차순으로 정렬합니다.\n\n이 SQL 을 `/tmp/q6.sql` 에 저장하세요.' + COMMON,
     '날짜 부분만 비교하는 함수와 시각까지 보고 단위 수를 세는 함수는 결과가 다릅니다. 회원마다 가장 이른 주문 시각을 구해서 가입 시각과 비교해 보세요. 경계 가까운 몇 건(23시간, 정확히 24시간)을 직접 계산해 확인하면 좋습니다.',
     sol(6, "SELECT c.id, TIMESTAMPDIFF(DAY, c.joined_at, MIN(o.created_at))\nFROM customers c JOIN orders o ON o.customer_id = c.id\nGROUP BY c.id, c.joined_at ORDER BY c.id;",
         "TIMESTAMPDIFF(DAY, 시작, 끝) 은 시각까지 보고 완전히 채운 일수만 센다. DATEDIFF 는 날짜 부분만 빼서 가입 다음 날 새벽 주문도 1일이 된다. MIN(created_at) 으로 회원별 첫 주문 시각을 구한다"),
     SETUP, [has(6), same('실행 결과가 정답 쿼리와 같다', '/tmp/q6.sql', REF6),
             same('경계 시각의 새 회원이 생겨도 같다', '/tmp/q6.sql', REF6,
                  extra=ins_c([(9001, 'N1', None, None, '2026-12-01 10:00:00'), (9002, 'N2', None, None, '2026-12-01 10:00:00'), (9003, 'N3', None, None, '2026-12-01 10:00:00'), (9004, 'N4', None, None, '2026-12-01 10:00:00')]) +
                        ins_o([(9001, 9001, 'paid', '2026-12-02 10:00:00', [('A-1', 1, 30000)]), (9002, 9002, 'paid', '2026-12-02 09:59:59', [('A-1', 1, 30000)]), (9003, 9002, 'paid', '2026-12-09 10:00:00', [('A-1', 1, 30000)]),
                               (9004, 9003, 'canceled', '2026-12-31 23:00:00', [('A-1', 1, 30000)]), (9005, 9003, 'paid', '2027-01-15 10:00:00', [('A-1', 1, 30000)])]))])
# 7
REF7 = "SELECT code, name FROM products ORDER BY SUBSTRING_INDEX(code,'-',1), CAST(SUBSTRING_INDEX(code,'-',-1) AS UNSIGNED)"
b.nt('상품 코드를 번호 순서대로: A-10 이 A-2 보다 앞서는 문제',
     '상품 코드는 `A-2`, `B-100` 처럼 **알파벳 한 글자, 하이픈, 번호**로 되어 있습니다. 상품 목록을 코드 순으로 정렬하려고 `ORDER BY code` 를 썼더니 `A-10` 이 `A-2` 보다 앞에 나옵니다. 글자로 비교하기 때문입니다.\n\n**알파벳 순서대로, 같은 알파벳 안에서는 번호의 숫자 크기 순서**로 정렬해서 열 `code`, `name` 을 보여 주는 SQL 을 `/tmp/q7.sql` 에 저장하세요. (모든 상품을 대상으로 합니다.)' + COMMON,
     '코드를 알파벳 부분과 번호 부분으로 나눠 두 번 정렬하는 식으로 풀 수 있습니다. 글자를 숫자로 바꾸는 함수와 구분자로 자르는 함수를 찾아보세요. 정렬 기준은 SELECT 에 나오지 않아도 됩니다.',
     sol(7, "SELECT code, name FROM products\nORDER BY SUBSTRING_INDEX(code, '-', 1), CAST(SUBSTRING_INDEX(code, '-', -1) AS UNSIGNED);",
         "번호 부분을 숫자로 바꿔 정렬한다. 같은 접두에서는 ORDER BY LEFT(code,1), LENGTH(code), code 처럼 길이로 먼저 정렬해도 번호 자릿수가 같은 것끼리 글자 순이 숫자 순과 같아져 결과가 같다"),
     SETUP, [has(7), same('실행 결과(순서까지)가 정답과 같다', '/tmp/q7.sql', REF7),
             same('새 상품이 생겨도 같다', '/tmp/q7.sql', REF7,
                  extra="INSERT INTO products VALUES ('A-100','임시 a',  '주변기기',1),('A-3','임시 b','주변기기',1),('C-2','임시 c','저장장치',1),('B-4','임시 d','케이블',1),('B-1000','임시 e','케이블',1),('A-20','임시 f','주변기기',1);")])
# 8
REF8 = "SELECT c.id FROM customers c JOIN customers_migrated m ON m.id=c.id WHERE NOT (c.name<=>m.name AND c.email<=>m.email AND c.city<=>m.city) ORDER BY c.id"
b.nt('이관 뒤 값이 달라진 회원 찾기: NULL 이 바뀐 것까지',
     '회원 표를 새 서버로 옮겼습니다(`customers` 가 원본, `customers_migrated` 가 이관 결과). 이관이 제대로 됐는지 **두 표에 모두 있는 `id` 중 `name`, `email`, `city` 중 하나라도 값이 달라진 회원**의 `id` 를 `id` 오름차순으로 찾으려 합니다. NULL 이 값으로 바뀌었거나, 값이 NULL 로 바뀌었거나, NULL 이 빈 글자(`\'\'`)로 바뀐 경우도 **달라진 것**입니다. 한쪽 표에만 있는 `id` 는 이번 대상이 아닙니다.\n\n`id` 만 한 열로 뽑는 SQL 을 `/tmp/q8.sql` 에 저장하세요.' + COMMON,
     '`<>` 로 비교한 값은 한쪽이 NULL 이면 참도 거짓도 아닌 "모름"이 되어 걸러집니다. NULL 까지 같은지 다른지 판정해 주는 비교 연산자가 있습니다. 먼저 `<>` 로 찾은 목록과 직접 눈으로 본 차이를 비교해 보세요.',
     sol(8, "SELECT c.id FROM customers c JOIN customers_migrated m ON m.id = c.id\nWHERE NOT (c.name <=> m.name AND c.email <=> m.email AND c.city <=> m.city)\nORDER BY c.id;",
         "<=> 는 NULL 도 비교하는 같음 연산자(NULL <=> NULL 은 1). a <> b 로 쓰면 한쪽이 NULL 인 행이 빠진다. COALESCE(a,'') <> COALESCE(b,'') 로 때우면 NULL 과 빈 글자의 차이를 놓친다"),
     SETUP, [has(8), same('실행 결과가 정답 쿼리와 같다', '/tmp/q8.sql', REF8),
             same('새로 어긋난 행이 생겨도 같다', '/tmp/q8.sql', REF8,
                  extra=ins_c([(9001, 'A', 'a@example.com', None, '2026-12-01 10:00:00'), (9002, 'B', None, 'Seoul', '2026-12-01 10:00:00'), (9003, 'C', 'c@example.com', 'Seoul', '2026-12-01 10:00:00'), (9004, 'D', None, None, '2026-12-01 10:00:00'), (9005, 'E', 'e@example.com', 'Seoul', '2026-12-01 10:00:00')]) +
                        "INSERT INTO customers_migrated VALUES (9001,'A','a@example.com','Seoul'),(9002,'B',NULL,NULL),(9003,'C','c@example.com','Seoul'),(9004,'D',NULL,NULL),(9005,'E',NULL,'Seoul');")])
# 9
b.choice('숫자와 글자를 비교할 때', '`products.code` 는 글자 열이고 값은 `A-1`, `B-3` 처럼 숫자로 시작하지 않습니다. `SELECT code FROM products WHERE code = 0;` 을 실행하면 어떻게 될까요?', '글자와 숫자를 비교하면 MariaDB 는 한쪽을 다른 쪽 형태로 바꿔서 비교합니다. 어느 쪽이 어느 쪽으로 바뀌는지, 숫자로 읽을 수 없는 글자는 무엇이 되는지 직접 실행해 보세요.',
         ["모든 행이 나온다. 숫자로 읽을 수 없는 글자는 0 으로 바뀌어 0 과 같아진다", "한 행도 나오지 않는다. 글자와 숫자는 종류가 달라 비교 결과가 항상 거짓이다", "자료형이 맞지 않는다는 오류가 나며 쿼리가 실행되지 않고 바로 멈춘다", "코드가 정확히 `0` 인 행만 나온다. 그런 행이 없으면 빈 결과가 나온다"], 0,
         '글자 열을 숫자와 비교하면 글자가 숫자로 바뀌고, `A-1` 처럼 숫자로 시작하지 않는 글자는 0 이 되어 `0 = 0` 이 참이 됩니다(경고만 나옵니다). `\'12abc\' = 12` 도 참입니다. 이 때문에 `WHERE code = 0` 같은 조건이 뜻하지 않게 전부 맞거나, 글자 열을 숫자로 조회하면 인덱스를 못 타는 문제가 생깁니다. 글자 열은 항상 따옴표로 쓴 글자와 비교하세요.')
# 10
b.fill('월말 날짜와 한 달 뒤', '2월 10일이 속한 달의 **마지막 날짜**와, 1월 31일의 **한 달 뒤 날짜**를 함께 구합니다. 한 달 뒤에 해당하는 31일이 없는 달이면 MariaDB 가 그 달의 마지막 날로 맞춰 줍니다. 빈칸을 채우세요.', '첫 번째는 날짜를 받아 날짜를 돌려주는 함수, 두 번째는 INTERVAL 뒤에 오는 단위 이름입니다.',
       "SELECT {0}('2026-02-10') AS 월말, DATE_ADD('2026-01-31', INTERVAL 1 {1}) AS 한달뒤;", ['LAST_DAY', 'DAYOFMONTH', 'MONTH', 'DAY', 'WEEK', 'YEAR'], [0, 2],
       '`LAST_DAY(날짜)` 는 그 달의 마지막 날짜(2026-02-28)를 돌려줍니다. `DAYOFMONTH` 는 날짜가 아니라 일(10)이라는 숫자만 돌려줍니다. `DATE_ADD(\'2026-01-31\', INTERVAL 1 MONTH)` 는 2월에 31일이 없어 2026-02-28 이 됩니다. `INTERVAL 1 DAY` 면 하루 뒤, `WEEK` 면 일주일 뒤라서 "한 달 뒤"가 아닙니다. 월 단위 계산을 일 수(30)로 흉내 내면 월마다 어긋납니다.')
# 11
b.order('이관 뒤 두 표를 좁혀 가며 대조하는 순서', '회원 표를 새 서버로 옮긴 뒤, 원본과 이관본이 같은지 읽기 전용 쿼리로 확인하려 합니다. 의심되는 차이가 있을 때 안전하고 효율적으로 원인을 찾아 고치는 순서로 놓으세요.',
        '큰 단위에서 작은 단위로 좁혀 가는 순서를 생각해 보세요. 고친 뒤에 무엇을 다시 확인해야 하는지도 단서입니다.',
        ['양쪽 표에서 달라진 행의 원본과 이관본 값을 나란히 놓고 눈으로 확인한다', '이관 표의 행 수와 원본의 행 수를 `COUNT(*)` 로 비교한다', '원인(변환 규칙)을 고치고 해당 행을 다시 이관한다', '고친 뒤 처음의 대조 쿼리를 다시 실행해 차이가 0건인 것을 확인한다', '한쪽 표에만 있는 `id` 를 `LEFT JOIN ... IS NULL` 로 찾는다', '양쪽에 있는 `id` 중 `<=>` 로 비교해 값이 다른 행을 찾는다'], [1, 4, 5, 0, 2, 3],
        '행 수 -> 한쪽에만 있는 행 -> 값이 다른 행 -> 눈으로 확인 -> 원인 수정 -> 재확인 순서입니다. 숫자 하나로 크게 맞는지 먼저 보면 어디를 더 볼지 정해지고, 값 비교에는 NULL 도 비교하는 `<=>` 를 써야 NULL 이 바뀐 행을 놓치지 않습니다. 고친 뒤에는 같은 쿼리를 다시 돌려 0건을 확인해야 고쳤다고 말할 수 있습니다.')

if __name__ == '__main__':
    preview(b)
