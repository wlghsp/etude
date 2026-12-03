import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 967: 뷰·저장 프로시저·트리거 쉬운 실습 (단원 46 "SQL 4 · 테이블과 인덱스", 371 테이블과 제약 손연습 뒤).
# DB 2차 빈틈 A(docs/research/db_book_backlog_2026-12-03.md "2차"). 사용자(2026-12-03): 새 단원 말고 기존 단원 빈틈 보강.
# 비교한 세트: CREATE VIEW·PROCEDURE·TRIGGER·FUNCTION 은 707(구조만 덤프)·742(복원)·772·800·801 에서 덤프·정의자·복원 문제로만 나오고,
#   기능 자체를 만들어 쓰는 문제는 없다(세트 원본 검색). 164/334 개념 퀴즈는 표·제약까지.
# 새 각도(쉬운 실습):
#  1 집계 뷰: 뷰는 결과를 저장하지 않고 조회할 때마다 계산한다(채점이 주문을 하나 넣어 뷰가 바로 바뀌는지 본다)
#  2 보여 줄 열만 담은 뷰 + 그 뷰에만 SELECT 권한: 보고용 계정이 원본 표의 이메일·전화를 못 본다
#  3 저장 프로시저: 재고 확인·차감·주문 기록을 한 번에, 재고가 모자라면 SIGNAL 로 거절하고 아무것도 안 바뀐다
#  4 트리거: 가격이 바뀔 때만 이력 표에 남기기(재고만 바뀌면 남기지 않음)
# 채점은 바꾼 데이터를 스스로 되돌린다(grade 가 조건보다 먼저 돌기 때문).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"
def sqlrun(sql):
    return put('/srv/.lab_setup.sql', sql) + "; mariadb --default-character-set=utf8mb4 < /srv/.lab_setup.sql; rm -f /srv/.lab_setup.sql"
def val(sql, user=''):
    return f'"$(mariadb {user} -N shop -e "{sql}" 2>/dev/null)"'

CUST = [(1, 'kim', 'mj@example.com', '010-1111-0001', 'gold'), (2, 'lee', 'sy@example.com', '010-1111-0002', 'silver'),
        (3, 'park', 'dy@example.com', '010-1111-0003', 'silver'), (4, 'choi', 'he@example.com', '010-1111-0004', 'bronze'),
        (5, 'jung', 'wj@example.com', '010-1111-0005', 'bronze'), (6, 'kang', 'ja@example.com', '010-1111-0006', 'gold')]
PROD = [(1, 'keyboard', 45000, 30), (2, 'mouse', 25000, 50), (3, 'monitor', 230000, 5), (4, 'stand', 18000, 0)]
# (customer, product, qty, status)
ORD = [(1, 1, 1, 'paid'), (1, 2, 2, 'paid'), (2, 3, 1, 'paid'), (2, 2, 1, 'cancelled'), (3, 1, 2, 'paid'), (3, 4, 1, 'paid'),
       (4, 2, 1, 'cancelled'), (6, 3, 1, 'paid'), (6, 1, 1, 'paid'), (6, 2, 3, 'paid'), (1, 3, 1, 'cancelled')]
PRICE = {p[0]: p[2] for p in PROD}

def q(s): return "'" + s + "'"
DATA = ("DROP DATABASE IF EXISTS shop; CREATE DATABASE shop CHARACTER SET utf8mb4; USE shop; "
        "CREATE TABLE customers (id INT PRIMARY KEY, name VARCHAR(20) NOT NULL, email VARCHAR(50) NOT NULL, phone VARCHAR(20) NOT NULL, grade VARCHAR(10) NOT NULL); "
        "CREATE TABLE products (id INT PRIMARY KEY, name VARCHAR(20) NOT NULL, price INT NOT NULL, stock INT NOT NULL); "
        "CREATE TABLE orders (id INT AUTO_INCREMENT PRIMARY KEY, customer_id INT NOT NULL, product_id INT NOT NULL, qty INT NOT NULL, amount INT NOT NULL, "
        "status VARCHAR(10) NOT NULL, ordered_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP); "
        "CREATE TABLE price_history (id INT AUTO_INCREMENT PRIMARY KEY, product_id INT NOT NULL, old_price INT NOT NULL, new_price INT NOT NULL, changed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP); "
        "INSERT INTO customers VALUES " + ','.join(f"({c[0]},{q(c[1])},{q(c[2])},{q(c[3])},{q(c[4])})" for c in CUST) + "; "
        "INSERT INTO products VALUES " + ','.join(f"({p[0]},{q(p[1])},{p[2]},{p[3]})" for p in PROD) + "; "
        "INSERT INTO orders (customer_id, product_id, qty, amount, status) VALUES "
        + ','.join(f"({o[0]},{o[1]},{o[2]},{PRICE[o[1]] * o[2]},{q(o[3])})" for o in ORD) + "; "
        "DROP USER IF EXISTS 'report'@'localhost'; CREATE USER 'report'@'localhost'; ")
SETUP = DBUP + "; " + sqlrun(DATA) + "; " + CLEAN

def sales():
    out = []
    for c in CUST:
        paid = [o for o in ORD if o[0] == c[0] and o[3] == 'paid']
        out.append(f"{c[0]} {c[1]} {len(paid)} {sum(PRICE[o[1]] * o[2] for o in paid)}")
    return out
SALES = sales()

b = SetBuilder(967, '뷰·저장 프로시저·트리거 쉬운 실습: 집계 뷰, 열을 가린 뷰와 권한, 주문 프로시저, 가격 이력 트리거',
               '자주 쓰는 조회는 뷰로 이름을 붙이고, 보고용 계정에는 필요한 열만 담은 뷰를 열어 줍니다. 재고 확인부터 주문 기록까지 여러 문장을 저장 프로시저 하나로 묶고, '
               '가격이 바뀔 때마다 이력을 남기는 일은 트리거에 맡깁니다. 각각 만들어 보고, 뷰가 결과를 저장하지 않는다는 점과 프로시저가 잘못된 요청을 어떻게 거절하는지 확인합니다.',
               'linux-db', '데이터베이스', 46, 116, '🪟',
               [{"title": "CREATE VIEW", "url": "https://mariadb.com/kb/en/create-view/"},
                {"title": "CREATE PROCEDURE", "url": "https://mariadb.com/kb/en/create-procedure/"},
                {"title": "SIGNAL", "url": "https://mariadb.com/kb/en/signal/"},
                {"title": "CREATE TRIGGER", "url": "https://mariadb.com/kb/en/create-trigger/"}], 967)
b.use_case = '보고용 조회를 뷰로 정리하거나 열을 가려 권한을 줄 때, 여러 문장을 묶은 처리를 DB 에 두거나 변경 이력을 자동으로 남길 때'

TABLES = ('`shop` 데이터베이스에 표 네 개가 있습니다.\n'
          '- `customers(id, name, email, phone, grade)` 고객\n- `products(id, name, price, stock)` 상품(가격, 재고)\n'
          '- `orders(id, customer_id, product_id, qty, amount, status, ordered_at)` 주문. `status` 는 `paid`(결제) 또는 `cancelled`(취소), `amount` 는 가격 × 수량\n'
          '- `price_history(id, product_id, old_price, new_price, changed_at)` 가격 이력(지금은 비어 있음)\n\n')

HIST_NEW = "SELECT CONCAT_WS(' ', product_id, old_price, new_price) FROM price_history WHERE id > $h0"
SQ0 = "SELECT table_type FROM information_schema.tables WHERE table_schema='shop' AND table_name='v_customer_sales'"
SQ1 = "SELECT GROUP_CONCAT(column_name ORDER BY ordinal_position) FROM information_schema.columns WHERE table_schema='shop' AND table_name='v_customer_public'"
SQ2 = "SELECT table_type FROM information_schema.tables WHERE table_schema='shop' AND table_name='v_customer_public'"
SQ3 = "SELECT COUNT(*) FROM information_schema.routines WHERE routine_schema='shop' AND routine_name='place_order' AND routine_type='PROCEDURE'"
SQ4 = "SELECT CONCAT_WS(' ', customer_id, product_id, qty, amount, status) FROM orders ORDER BY id DESC LIMIT 1"
SQ5 = "SELECT CONCAT(event_object_table, ' ', event_manipulation) FROM information_schema.triggers WHERE trigger_schema='shop' AND trigger_name='trg_price_history'"

# ---------------------------------------------------------------- 1 집계 뷰
NEWAMT = PRICE[2] * 4
SALES_AFTER = [s if not s.startswith('5 ') else f"5 jung 1 {NEWAMT}" for s in SALES]
VQ = "SELECT CONCAT_WS(' ', customer_id, name, paid_orders, paid_amount) FROM v_customer_sales ORDER BY customer_id"
b.nt('고객별 결제 합계를 뷰로 만들기',
     TABLES +
     '고객마다 **결제(`paid`) 주문 수와 결제 금액 합계**를 보는 조회를 매번 쓰지 않도록 뷰 `v_customer_sales` 로 만드세요. 열은 `customer_id`, `name`, `paid_orders`, `paid_amount` 이고, '
     '결제 주문이 없는 고객도 **0 건, 0 원**으로 나와야 합니다(고객 6명 모두 한 줄씩).',
     '`CREATE VIEW 이름 AS SELECT ...` 입니다. 주문이 없는 고객까지 남기려면 고객 표를 기준으로 어떤 JOIN 을 쓸지, 결제 조건을 어디에 둘지 생각해 보세요. 없는 합계는 `COALESCE(..., 0)` 로 0 이 됩니다.',
     "mariadb shop <<'EOF'\nCREATE VIEW v_customer_sales AS\nSELECT c.id AS customer_id, c.name,\n       COUNT(o.id) AS paid_orders,\n       COALESCE(SUM(o.amount), 0) AS paid_amount\n"
     "FROM customers c\nLEFT JOIN orders o ON o.customer_id = c.id AND o.status = 'paid'\nGROUP BY c.id, c.name;\nEOF\n"
     "mariadb shop -e 'SELECT * FROM v_customer_sales'\n\n"
     "# 뷰는 결과를 저장하지 않는다. 이름 붙은 SELECT 라서 조회할 때마다 원본 표에서 다시 계산한다.\n"
     "# 결제 조건을 WHERE 에 두면 LEFT JOIN 으로 살린 '주문 없는 고객' 행이 걸러져 사라진다",
     SETUP,
     [chk('v_customer_sales 가 뷰로 있다', f"[ {val(SQ0)} = VIEW ]"),
      chk('고객 6명의 결제 주문 수와 금액이 맞다(주문 없는 고객은 0)', f"[ {val(VQ)} = '{chr(10).join(SALES)}' ]"),
      chk('새 결제 주문을 넣으면 뷰가 바로 바뀐다',
          f"mariadb shop -e \"INSERT INTO orders (id, customer_id, product_id, qty, amount, status) VALUES (9001, 5, 2, 4, {NEWAMT}, 'paid')\" && "
          f"r=0; [ {val(VQ)} = '{chr(10).join(SALES_AFTER)}' ] || r=1; mariadb shop -e 'DELETE FROM orders WHERE id = 9001'; [ $r = 0 ]")])

# ---------------------------------------------------------------- 2 열을 가린 뷰 + 권한
b.nt('보고용 계정에는 연락처를 가린 뷰만 열어 주기',
     TABLES +
     '보고서를 만드는 계정 `report`@`localhost` 가 이미 있지만 아무 권한이 없습니다. 이 계정이 고객의 **id, 이름, 등급만** 볼 수 있게 하세요.\n'
     '- 뷰 `v_customer_public` 을 만들어 `id`, `name`, `grade` 세 열만 담습니다.\n'
     '- `report` 계정에는 **그 뷰의 SELECT 권한만** 줍니다. `customers` 표나 다른 표는 읽을 수 없어야 합니다.',
     '표 권한은 `GRANT SELECT ON 데이터베이스.표 TO 계정` 인데, 표 자리에 뷰 이름을 쓸 수 있습니다. `shop.*` 처럼 데이터베이스 전체를 주면 원본 표까지 열립니다.',
     "mariadb shop <<'EOF'\nCREATE VIEW v_customer_public AS SELECT id, name, grade FROM customers;\nGRANT SELECT ON shop.v_customer_public TO 'report'@'localhost';\nEOF\n"
     "mariadb -ureport -e 'SELECT * FROM shop.v_customer_public'\nmariadb -ureport -e 'SELECT email FROM shop.customers'   # 거절된다\n\n"
     "# 뷰는 권한의 단위가 될 수 있다. 원본 표 권한 없이도 뷰를 읽을 수 있는 것은, 뷰가 기본으로 만든 사람(DEFINER)의 권한으로 원본을 읽기 때문이다(SQL SECURITY DEFINER)",
     SETUP,
     [chk('v_customer_public 뷰의 열이 id, name, grade 셋뿐이다',
          f"[ {val(SQ1)} = 'id,name,grade' ] "
          f"&& [ {val(SQ2)} = VIEW ]"),
      chk('report 계정이 뷰로 고객 6명을 읽는다', f"[ {val('SELECT COUNT(*) FROM v_customer_public', '-ureport')} = 6 ]"),
      chk('report 계정은 customers 등 shop 의 표를 직접 읽지 못한다',
          "! mariadb -ureport -N shop -e 'SELECT email FROM customers LIMIT 1' >/dev/null 2>&1 && ! mariadb -ureport -N shop -e 'SELECT id FROM orders LIMIT 1' >/dev/null 2>&1"),
      chk('report 계정의 권한은 그 뷰의 SELECT 하나뿐이다',
          "g=$(mariadb -N -e \"SHOW GRANTS FOR 'report'@'localhost'\" 2>/dev/null); echo \"$g\" | grep -q 'SELECT ON `shop`.`v_customer_public`' && [ \"$(echo \"$g\" | grep -v '^GRANT USAGE' | grep -vc 'SELECT ON `shop`.`v_customer_public`')\" = 0 ]")])

# ---------------------------------------------------------------- 3 저장 프로시저
OK_CALL = "CALL place_order(4, 1, 2)"
BAD_CALL = "CALL place_order(2, 3, 9)"
ST = lambda p: f"SELECT stock FROM products WHERE id = {p}"
CNT = "SELECT COUNT(*) FROM orders"
b.nt('재고 확인부터 주문 기록까지 프로시저 하나로',
     TABLES +
     '주문 한 건을 받을 때마다 앱이 재고 확인, 재고 차감, 주문 기록을 따로 보내고 있습니다. 이것을 저장 프로시저 `place_order(p_customer INT, p_product INT, p_qty INT)` 하나로 묶으세요.\n'
     '- 재고가 충분하면: 그 상품의 재고를 `p_qty` 만큼 줄이고, `orders` 에 결제(`paid`) 주문 한 행을 넣습니다. `amount` 는 지금 가격 × 수량입니다.\n'
     '- 재고가 모자라면: **오류로 거절**하고(SQLSTATE `45000`) 재고와 주문은 하나도 바뀌지 않아야 합니다.',
     '프로시저 안에는 문장이 여러 개라 세미콜론이 끝을 뜻하지 않도록 `DELIMITER` 로 구분자를 잠시 바꿉니다. 조건은 `IF ... THEN ... END IF;`, 일부러 오류를 내는 문장은 `SIGNAL SQLSTATE \'45000\' SET MESSAGE_TEXT = \'...\';` 입니다. '
     '재고를 읽을 때 `FOR UPDATE` 로 잠그면 동시에 들어온 주문이 같은 재고를 두 번 쓰지 않습니다.',
     "mariadb shop <<'EOF'\nDELIMITER //\nCREATE PROCEDURE place_order(p_customer INT, p_product INT, p_qty INT)\nBEGIN\n  DECLARE v_stock INT;\n  DECLARE v_price INT;\n"
     "  START TRANSACTION;\n  SELECT stock, price INTO v_stock, v_price FROM products WHERE id = p_product FOR UPDATE;\n"
     "  IF v_stock < p_qty THEN\n    ROLLBACK;\n    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'out of stock';\n  END IF;\n"
     "  UPDATE products SET stock = stock - p_qty WHERE id = p_product;\n"
     "  INSERT INTO orders (customer_id, product_id, qty, amount, status) VALUES (p_customer, p_product, p_qty, v_price * p_qty, 'paid');\n"
     "  COMMIT;\nEND //\nDELIMITER ;\nEOF\n"
     "mariadb shop -e 'CALL place_order(4, 1, 2); SELECT stock FROM products WHERE id = 1'\nmariadb shop -e 'CALL place_order(2, 3, 9)'   # ERROR 1644 (45000): out of stock\n\n"
     "# 여러 문장을 DB 안 한곳에 두면 앱마다 같은 순서를 다시 짜지 않아도 되고, 왕복이 한 번으로 준다.\n"
     "# SIGNAL 은 오류를 내며 프로시저를 멈춘다. 그 전에 ROLLBACK 해 두면 앞에서 바꾼 것이 남지 않는다",
     SETUP,
     [chk('place_order 프로시저가 있다', f"[ {val(SQ3)} = 1 ]"),
      chk('재고가 충분하면 재고가 줄고 결제 주문이 한 행 생긴다(금액 = 가격 × 수량)',
          f"s0={val(ST(1))}; n0={val(CNT)}; m0={val('SELECT MAX(id) FROM orders')}; mariadb shop -e '{OK_CALL}' >/dev/null 2>&1; s1={val(ST(1))}; n1={val(CNT)}; "
          f"last={val(SQ4)}; "
          f"mariadb shop -e \"DELETE FROM orders WHERE id > $m0; UPDATE products SET stock = $s0 WHERE id = 1\"; "
          f"[ $((s0 - s1)) = 2 ] && [ $((n1 - n0)) = 1 ] && [ \"$last\" = '4 1 2 {PRICE[1] * 2} paid' ]"),
      chk('재고가 모자라면 오류로 거절하고 재고·주문이 그대로다',
          f"s0={val(ST(3))}; n0={val(CNT)}; m0={val('SELECT MAX(id) FROM orders')}; e=$(mariadb shop -e '{BAD_CALL}' 2>&1 >/dev/null); rc=$?; s1={val(ST(3))}; n1={val(CNT)}; "
          f"mariadb shop -e \"DELETE FROM orders WHERE id > $m0; UPDATE products SET stock = $s0 WHERE id = 3\"; "
          "[ $rc != 0 ] && echo \"$e\" | grep -q 45000 && [ \"$s0\" = \"$s1\" ] && [ \"$n0\" = \"$n1\" ]")])

# ---------------------------------------------------------------- 4 트리거
b.nt('가격이 바뀔 때만 이력 남기기',
     TABLES +
     '가격을 누가 언제 얼마에서 얼마로 바꿨는지 묻는 일이 잦습니다. `products` 에 트리거 `trg_price_history` 를 걸어, **가격(`price`)이 바뀐 UPDATE 일 때만** `price_history` 에 '
     '`product_id`, `old_price`(바꾸기 전), `new_price`(바꾼 뒤) 한 행을 남기세요. 재고만 바뀌는 UPDATE 는 남기지 않습니다.',
     '트리거 안에서 바꾸기 전 값은 `OLD.열`, 바꾼 뒤 값은 `NEW.열` 입니다. 변경이 끝난 뒤 기록하므로 `AFTER UPDATE ... FOR EACH ROW` 를 쓰고, 안에서 `IF OLD.price <> NEW.price THEN ... END IF;` 로 거르세요. 문장이 여러 개라 `DELIMITER` 가 필요합니다.',
     "mariadb shop <<'EOF'\nDELIMITER //\nCREATE TRIGGER trg_price_history AFTER UPDATE ON products\nFOR EACH ROW\nBEGIN\n  IF OLD.price <> NEW.price THEN\n"
     "    INSERT INTO price_history (product_id, old_price, new_price) VALUES (OLD.id, OLD.price, NEW.price);\n  END IF;\nEND //\nDELIMITER ;\nEOF\n"
     "mariadb shop -e 'UPDATE products SET price = 47000 WHERE id = 1; UPDATE products SET stock = stock + 10 WHERE id = 2; SELECT * FROM price_history'\n\n"
     "# 트리거는 표가 바뀔 때 DB 가 알아서 실행하므로 어느 앱이 바꿔도 이력이 빠지지 않는다.\n"
     "# 대신 표만 보고는 숨은 동작이 보이지 않으니 SHOW TRIGGERS 로 확인하는 습관을 들인다",
     SETUP,
     [chk('products 에 UPDATE 트리거 trg_price_history 가 있다',
          f"[ {val(SQ5)} = 'products UPDATE' ]"),
      chk('가격을 바꾸면 바꾸기 전·뒤 가격이 이력에 남는다',
          f"h0={val('SELECT COALESCE(MAX(id), 0) FROM price_history')}; mariadb shop -e 'UPDATE products SET price = price + 1000 WHERE id = 3'; "
          f"r={val(HIST_NEW)}; "
          f"mariadb shop -e \"UPDATE products SET price = price - 1000 WHERE id = 3; DELETE FROM price_history WHERE id > $h0\"; "
          f"[ \"$r\" = '3 {PRICE[3]} {PRICE[3] + 1000}' ]"),
      chk('재고만 바꾸면 이력이 남지 않는다',
          f"h0={val('SELECT COUNT(*) FROM price_history')}; mariadb shop -e 'UPDATE products SET stock = stock + 5 WHERE id = 2'; h1={val('SELECT COUNT(*) FROM price_history')}; "
          "mariadb shop -e 'UPDATE products SET stock = stock - 5 WHERE id = 2'; [ \"$h0\" = \"$h1\" ]")])

# ---------------------------------------------------------------- 객관식·빈칸·순서
b.choice('뷰에 대한 바른 설명',
         '`v_customer_sales` 같은 집계 뷰에 대해 맞는 설명은?',
         '1번 과제에서 주문을 하나 넣었을 때 뷰가 어떻게 됐는지 떠올려 보세요.',
         ['뷰는 SELECT 문을 이름으로 저장한 것이라, 조회할 때마다 원본 표에서 다시 계산한다',
          '뷰는 만든 순간의 결과를 따로 저장하므로, 원본이 바뀌면 뷰를 다시 만들어야 반영된다',
          '뷰를 거쳐 조회하면 원본 표를 직접 조회할 때보다 언제나 빠르다. 결과가 미리 계산돼 있다',
          '뷰를 만들면 원본 표의 인덱스와 별도로 뷰 전용 인덱스가 자동으로 생겨 조회를 돕는다'], 0,
         'MariaDB 의 뷰는 SELECT 문에 이름을 붙여 저장한 것이고 결과를 따로 저장하지 않습니다. 조회할 때마다 원본 표에서 다시 계산하므로 원본이 바뀌면 바로 반영되고, 속도는 그 SELECT 를 직접 실행하는 것과 같습니다(원본 표의 인덱스를 씀). '
         '결과를 미리 저장해 두는 "구체화된 뷰(materialized view)" 는 MariaDB 에 없어서, 필요하면 요약 표를 따로 만들고 주기적으로 채웁니다.')
b.choice('트리거를 쓸 때 조심할 점',
         '가격 이력 트리거처럼 트리거를 쓸 때 조심할 점으로 가장 알맞은 것은?',
         '트리거가 언제, 누구의 눈에 보이지 않게 실행되는지 생각해 보세요.',
         ['표를 바꾸는 문장 안에서 몰래 실행되므로 표만 봐서는 안 보이고, 그만큼 문장이 느려진다',
          '트리거는 다른 세션에서 따로 실행되므로, 원래 문장이 ROLLBACK 돼도 이력은 남는다',
          '트리거는 앱이 바꾼 행에만 걸리고, 관리자가 콘솔에서 바꾼 행에는 실행되지 않는다',
          '트리거 안에서 다른 표를 바꾸면 오류가 나므로, 이력은 같은 표의 다른 열에만 남길 수 있다'], 0,
         '트리거는 표를 바꾸는 문장의 일부로 같은 트랜잭션 안에서 실행됩니다. 그래서 원래 문장이 ROLLBACK 되면 트리거가 남긴 이력도 함께 사라지고, 누가 바꾸든(앱이든 콘솔이든) 똑같이 실행되며, 다른 표에 쓰는 것도 됩니다. '
         '조심할 점은 표 정의만 봐서는 숨은 동작이 보이지 않고(`SHOW TRIGGERS` 로 확인), 행마다 실행되어 대량 UPDATE 가 그만큼 느려진다는 것입니다.')
b.fill('프로시저 안의 세미콜론과 구분자',
       '프로시저 본문에는 세미콜론으로 끝나는 문장이 여러 개 있습니다. mariadb 클라이언트가 첫 세미콜론에서 CREATE 문을 끊어 보내지 않도록 하는 줄을 완성하세요.',
       '클라이언트가 문장의 끝으로 보는 기호를 바꾸는 명령입니다.',
       '{0} //\nCREATE PROCEDURE p()\nBEGIN\n  UPDATE t SET a = 1;\n  UPDATE t SET b = 2;\nEND //\n{0} ;',
       ['DELIMITER', 'SEPARATOR', 'TERMINATOR', 'BEGIN', 'END'], [0],
       '`DELIMITER //` 는 mariadb 클라이언트가 문장 끝으로 보는 기호를 `//` 로 잠시 바꿉니다. 그래야 본문 안의 `;` 에서 끊지 않고 `END //` 까지를 한 문장으로 서버에 보냅니다. 다 만든 뒤 `DELIMITER ;` 로 되돌립니다. '
       '이것은 서버의 SQL 이 아니라 클라이언트 명령이라, 앱 코드에서 CREATE PROCEDURE 를 보낼 때는 필요 없습니다. `SEPARATOR` 는 GROUP_CONCAT 의 구분자 지정에 쓰는 말입니다.')
b.order('재고가 모자랄 때 아무것도 남기지 않는 프로시저의 흐름',
        '3번 과제의 프로시저 본문에 적는 순서로 놓으세요(재고가 충분하면 마지막 단계까지 실행됩니다).',
        '잠금은 트랜잭션 안에서만 유지됩니다. 재고를 확인하기 전에 잠가야 하고, 확인한 뒤에야 바꿀 수 있습니다.',
        ['재고를 줄이고 주문 행을 넣는다',
         'START TRANSACTION 으로 트랜잭션을 연다',
         'COMMIT 으로 바꾼 것을 확정한다',
         '상품 행을 FOR UPDATE 로 읽어 잠그고 재고·가격을 변수에 담는다',
         'IF 로 재고가 요청 수량보다 적은지 확인하고, 적으면 ROLLBACK 과 SIGNAL 로 거절한다'], [1, 3, 4, 0, 2],
        '트랜잭션을 먼저 열고(트랜잭션 밖의 `FOR UPDATE` 잠금은 문장이 끝나면 바로 풀림), 상품 행을 `FOR UPDATE` 로 읽어 잠근 다음 재고를 확인합니다. 모자라면 여기서 ROLLBACK 과 SIGNAL 로 끝내므로 아무것도 바뀌지 않습니다. 충분하면 재고를 줄이고 주문을 넣은 뒤 COMMIT 합니다. '
        '잠그지 않고 확인하면 동시에 들어온 두 주문이 같은 재고를 보고 둘 다 통과해 재고가 음수가 될 수 있습니다.')

if __name__ == '__main__':
    preview(b)
