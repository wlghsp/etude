import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 963: 데이터 모델링 기초 (3) 업무 규칙을 표 구조와 제약으로 옮기기 (단원 46). 책 기반 보강 백로그 6번(docs/research/db_book_backlog_2026-12-03.md).
# 근거(개념만, 문장은 옮기지 않음): Database Design for Mere Mortals 9장(필드 명세: 값의 범위·필수 여부), 10장(관계: 삭제 규칙·참여도·1:1 부분 집합 표), 11장(업무 규칙), 14장(나쁜 설계: 자유 입력 값).
# 비교한 세트: 525(엔티티·1:N·N:M·ERD)·526(이상 현상·1~3NF·쉼표 목록 쪼개기·반정규화), 747(자료형·FK·CHECK 재고 음수), 687·732(UPDATE·DELETE 연습 중 CASCADE 사용), 732:6(코드 값 정리).
# 새 각도(SQL 작성이 아니라 "규칙을 어디에 어떻게 담을지" 판단):
#  1 업무 규칙 다섯 개를 제약으로: 관계마다 삭제 규칙(RESTRICT·CASCADE·SET NULL)을 규칙에 맞게 고르고, 값의 범위·필수 여부는 CHECK·NOT NULL 로
#  2 일부 행에만 해당하는 열 묶음(사업자 고객 정보)을 1:1 부분 집합 표로 떼어 내기(PK 가 곧 FK)
#  3 자유 입력으로 제각각인 상태 값을 참조 표 + 외래 키로 바꾸기
# 채점: 학습자 SQL 은 실행하지 않는다. 1번은 채점기가 규칙을 어기는 변경과 지키는 변경을 트랜잭션 안에서 해 보고 되돌린다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"
def sqlrun(sql):
    return put('/srv/.lab_setup.sql', sql) + "; mariadb --default-character-set=utf8mb4 < /srv/.lab_setup.sql; rm -f /srv/.lab_setup.sql"
def SETUP(sql):
    return DBUP + "; " + sqlrun(sql) + "; " + CLEAN
def val(expr_sql):
    return f'"$(mariadb -N -e "{expr_sql}" 2>/dev/null)"'
def eqv(label, sql, expected):
    return chk(label, f"[ {val(sql)} = '{expected}' ]")
def rejects(label, sql):   # 이 변경이 거절되어야 한다 (거절되지 않았으면 되돌리고 실패)
    return chk(label, f"! mariadb --default-character-set=utf8mb4 mall -e \"START TRANSACTION; {sql}; ROLLBACK;\" >/dev/null 2>&1")
def accepts(label, sql, after):   # 이 변경은 받아들여지고, 같은 트랜잭션 안에서 after 결과가 1 이어야 한다
    return chk(label, f"[ \"$(mariadb --default-character-set=utf8mb4 -N mall -e \"START TRANSACTION; {sql}; {after}; ROLLBACK;\" 2>/dev/null | tail -1)\" = 1 ]")

b = SetBuilder(963, '데이터 모델링 기초 (3) 업무 규칙을 표에 담기: 삭제 규칙, 값의 범위, 1:1 부분 집합 표, 참조 표',
               '앱 코드에만 있던 업무 규칙은 코드가 바뀌거나 누가 DB 에 직접 손대면 금방 깨집니다. 규칙을 표 구조와 제약으로 옮겨 DB 가 지키게 합니다. '
               '관계마다 "부모를 지우면 자식은 어떻게 되나" 를 규칙에 맞게 고르고, 값의 범위와 필수 여부를 제약으로 걸고, 일부 고객에게만 있는 정보를 1:1 표로 떼어 내고, 사람마다 다르게 적던 상태 값을 참조 표로 묶습니다.',
               'linux-db', '데이터베이스', 46, 134, '📐',
               [{"title": "외래 키", "url": "https://mariadb.com/kb/en/foreign-keys/"},
                {"title": "CONSTRAINT (CHECK)", "url": "https://mariadb.com/kb/en/constraint/"},
                {"title": "ALTER TABLE", "url": "https://mariadb.com/kb/en/alter-table/"}], 963)
b.use_case = '새 기능의 표를 설계하거나, 앱 코드에만 있던 규칙 때문에 데이터가 어긋나는 일을 DB 가 막게 할 때'

# ---------------------------------------------------------------- 1 업무 규칙 → 제약
T1 = ("DROP DATABASE IF EXISTS mall; CREATE DATABASE mall; USE mall; "
      "CREATE TABLE members (id INT PRIMARY KEY, name VARCHAR(20) NOT NULL, referrer_id INT NULL) ENGINE=InnoDB; "
      "CREATE TABLE orders (id INT PRIMARY KEY, member_id INT NOT NULL, discount_pct INT NOT NULL DEFAULT 0, ordered_at DATETIME NULL) ENGINE=InnoDB; "
      "CREATE TABLE order_items (order_id INT NOT NULL, line_no INT NOT NULL, product VARCHAR(30) NOT NULL, qty INT NOT NULL, PRIMARY KEY (order_id, line_no)) ENGINE=InnoDB; "
      "INSERT INTO members VALUES (1,'kim',NULL),(2,'lee',1),(3,'park',1),(4,'choi',NULL); "
      "INSERT INTO orders VALUES (10,1,0,'2026-11-01 10:00'),(11,2,10,'2026-11-02 11:00'),(12,2,0,'2026-11-03 12:00'); "
      "INSERT INTO order_items VALUES (10,1,'pen',2),(10,2,'note',1),(11,1,'cup',1),(12,1,'bag',1),(12,2,'pen',3);")
RULES = ("| 번호 | 업무 규칙 |\n|---|---|\n"
         "| ① | 주문이 하나라도 있는 회원은 지울 수 없다(탈퇴는 주문 정리 뒤에만). |\n"
         "| ② | 주문을 지우면 그 주문의 상품 줄(`order_items`)도 함께 지워진다. |\n"
         "| ③ | 추천인 회원이 지워지면 추천받은 회원은 남고 추천인 칸만 비워진다. |\n"
         "| ④ | 할인율(`discount_pct`)은 0 이상 50 이하다. |\n"
         "| ⑤ | 주문에는 주문 시각이 반드시 있다. 상품 수량(`qty`)은 1 이상이다. |\n")
b.nt('앱에만 있던 업무 규칙 다섯 개를 DB 가 지키게 하기',
     '`mall` 데이터베이스(회원 `members`, 주문 `orders`, 주문 상품 줄 `order_items`)에는 기본 키 말고 제약이 하나도 없습니다. 지금까지는 앱 코드가 아래 규칙을 지켜 왔는데, 관리 도구로 DB 를 직접 고치다 규칙이 깨진 적이 있습니다.\n\n'
     + RULES +
     '\n이 다섯 규칙을 **외래 키·CHECK·NOT NULL 같은 제약**으로 표에 담아, 규칙을 어기는 변경은 DB 가 거절하고 규칙대로의 변경은 그대로 되게 하세요. 지금 들어 있는 데이터는 모두 규칙을 지키고 있으며 그대로여야 합니다.',
     '관계는 세 개입니다(주문 → 회원, 주문 상품 줄 → 주문, 회원 → 추천인 회원). 외래 키마다 부모 행이 지워질 때의 동작(`ON DELETE ...`)을 규칙에 맞게 고르세요. 추천인은 같은 표를 가리킵니다. 값의 범위는 `CHECK`, 반드시 있어야 하는 값은 `NOT NULL` 로 담습니다.',
     "mariadb mall -e \"ALTER TABLE orders ADD CONSTRAINT fk_order_member FOREIGN KEY (member_id) REFERENCES members (id) ON DELETE RESTRICT, "
     "ADD CONSTRAINT ck_discount CHECK (discount_pct BETWEEN 0 AND 50), MODIFY ordered_at DATETIME NOT NULL\"\n"
     "mariadb mall -e \"ALTER TABLE order_items ADD CONSTRAINT fk_item_order FOREIGN KEY (order_id) REFERENCES orders (id) ON DELETE CASCADE, ADD CONSTRAINT ck_qty CHECK (qty >= 1)\"\n"
     "mariadb mall -e \"ALTER TABLE members ADD CONSTRAINT fk_referrer FOREIGN KEY (referrer_id) REFERENCES members (id) ON DELETE SET NULL\"\n\n"
     "# ① 은 RESTRICT(또는 기본값 NO ACTION): 주문이 남은 회원을 지우면 거절된다. ② 는 CASCADE: 주문을 지우면 상품 줄이 따라 지워진다.\n"
     "# ③ 은 SET NULL: 추천인이 지워지면 referrer_id 만 NULL 이 된다(그래서 이 열은 NULL 을 허용해야 한다). ④·⑤ 는 값의 규칙이라 CHECK 와 NOT NULL.\n"
     "# 관계마다 '부모가 사라질 때 자식은?' 을 업무 규칙에서 읽어 내는 것이 핵심이다. 모두 CASCADE 로 걸면 ①이 깨져 회원 하나를 지울 때 주문 기록이 통째로 사라진다",
     SETUP(T1),
     [rejects('① 주문이 있는 회원은 지울 수 없다', "DELETE FROM members WHERE id = 2"),
      accepts('① 주문이 없는 회원은 지울 수 있다', "DELETE FROM members WHERE id = 4", "SELECT COUNT(*) = 0 FROM members WHERE id = 4"),
      accepts('② 주문을 지우면 상품 줄도 함께 지워진다', "DELETE FROM orders WHERE id = 12", "SELECT COUNT(*) = 0 FROM order_items WHERE order_id = 12"),
      rejects('② 없는 주문에 상품 줄을 넣을 수 없다', "INSERT INTO order_items VALUES (99, 1, 'pen', 1)"),
      accepts('③ 추천인이 지워지면 추천받은 회원은 남고 추천인만 비워진다',
              "DELETE FROM order_items WHERE order_id IN (SELECT id FROM orders WHERE member_id = 1); DELETE FROM orders WHERE member_id = 1; DELETE FROM members WHERE id = 1",
              "SELECT COUNT(*) = 2 AND SUM(referrer_id IS NULL) = 2 FROM members WHERE id IN (2, 3)"),
      rejects('④ 할인율 60 은 거절된다', "UPDATE orders SET discount_pct = 60 WHERE id = 11"),
      rejects('④ 할인율 -5 는 거절된다', "UPDATE orders SET discount_pct = -5 WHERE id = 11"),
      rejects('④ 할인율 51 은 거절된다', "UPDATE orders SET discount_pct = 51 WHERE id = 11"),
      accepts('④ 할인율 0 은 받아들여진다', "UPDATE orders SET discount_pct = 0 WHERE id = 11", "SELECT discount_pct = 0 FROM orders WHERE id = 11"),
      accepts('④ 할인율 50 은 받아들여진다', "UPDATE orders SET discount_pct = 50 WHERE id = 11", "SELECT discount_pct = 50 FROM orders WHERE id = 11"),
      rejects('⑤ 주문 시각이 없는 주문은 거절된다', "INSERT INTO orders (id, member_id, discount_pct, ordered_at) VALUES (20, 3, 0, NULL)"),
      rejects('⑤ 수량 0 은 거절된다', "INSERT INTO order_items VALUES (11, 2, 'cup', 0)"),
      rejects('⑤ 수량 -1 은 거절된다', "INSERT INTO order_items VALUES (11, 2, 'cup', -1)"),
      eqv('지금 데이터가 그대로다', "SELECT CONCAT((SELECT COUNT(*) FROM mall.members),':',(SELECT COUNT(*) FROM mall.orders),':',(SELECT SUM(qty) FROM mall.order_items),':',(SELECT SUM(referrer_id) FROM mall.members))", '4:3:8:2')])

# ---------------------------------------------------------------- 2 1:1 부분 집합 표
CUSTS = [(n, f'c{n}', (f'{n % 900 + 100:03d}-81-{n * 37 % 100000:05d}', f'대표{n}', 'B' if n % 3 else 'A') if n % 10 == 0 else None) for n in range(1, 2001)]
BIZ = [(n, *biz) for n, _, biz in CUSTS if biz]
T2 = ("DROP DATABASE IF EXISTS mall; CREATE DATABASE mall; USE mall; "
      "CREATE TABLE customers (id INT PRIMARY KEY, name VARCHAR(30) NOT NULL, biz_reg_no CHAR(12) NULL, biz_ceo VARCHAR(20) NULL, biz_tax_type CHAR(1) NULL) ENGINE=InnoDB; "
      "CREATE TABLE orders (id INT PRIMARY KEY, customer_id INT NOT NULL, amount INT NOT NULL, CONSTRAINT fk_ord_cust FOREIGN KEY (customer_id) REFERENCES customers (id)) ENGINE=InnoDB; "
      "INSERT INTO customers VALUES " + ','.join(f"({n},'{nm}'," + (f"'{biz[0]}','{biz[1]}','{biz[2]}')" if biz else "NULL,NULL,NULL)") for n, nm, biz in CUSTS) + "; "
      "INSERT INTO orders SELECT id, id, id * 10 FROM customers;")
BIZ_SUM = f"{len(BIZ)}:{sum(n for n, *_ in BIZ)}"
b.nt('고객 2000명 중 200명에게만 있는 사업자 정보: 1:1 표로 떼어 내기',
     '`mall.customers` 에는 사업자 고객에게만 해당하는 열 세 개(`biz_reg_no` 사업자 번호, `biz_ceo` 대표자, `biz_tax_type` 과세 유형)가 있습니다. 고객 2000명 중 200명만 값이 있고 나머지는 모두 NULL 이라, "사업자 고객이면 세 값이 모두 있어야 한다" 는 규칙을 걸 수 없습니다.\n\n'
     '이 세 정보를 새 표 **`business_profiles`** 로 떼어 내세요.\n\n'
     '- 사업자 고객 한 명당 한 행이고, 한 고객에게 두 행이 생길 수 없어야 합니다.\n'
     '- 각 행은 반드시 있는 고객을 가리켜야 하고, 세 값은 모두 비어 있을 수 없습니다.\n'
     '- 옮긴 뒤 `customers` 에서는 세 열을 지웁니다. 고객 2000명과 주문은 그대로입니다.\n'
     '- 열 이름은 `customer_id`, `biz_reg_no`, `biz_ceo`, `biz_tax_type` 로 합니다.',
     '"한 고객에 최대 한 행" 과 "있는 고객만 가리킨다" 를 함께 지키는 방법을 생각해 보세요. 고객 번호 열 하나로 두 가지를 모두 지킬 수도 있습니다. 데이터는 `INSERT ... SELECT ... WHERE biz_reg_no IS NOT NULL` 로 옮깁니다.',
     "mariadb mall -e \"CREATE TABLE business_profiles (customer_id INT PRIMARY KEY, biz_reg_no CHAR(12) NOT NULL, biz_ceo VARCHAR(20) NOT NULL, biz_tax_type CHAR(1) NOT NULL, "
     "CONSTRAINT fk_bp_cust FOREIGN KEY (customer_id) REFERENCES customers (id)) ENGINE=InnoDB\"\n"
     "mariadb mall -e \"INSERT INTO business_profiles SELECT id, biz_reg_no, biz_ceo, biz_tax_type FROM customers WHERE biz_reg_no IS NOT NULL\"\n"
     "mariadb mall -e \"SELECT COUNT(*) FROM business_profiles\"   # 200 을 확인한 뒤에 지운다\n"
     "mariadb mall -e \"ALTER TABLE customers DROP COLUMN biz_reg_no, DROP COLUMN biz_ceo, DROP COLUMN biz_tax_type\"\n\n"
     "# 일부 행에만 해당하는 열 묶음은 '부분 집합 표' 로 떼어 낸다. 새 표의 기본 키가 곧 고객을 가리키는 외래 키라서 1:1 이 DB 수준에서 보장된다.\n"
     "# 이제 세 값에 NOT NULL 을 걸 수 있어 '사업자면 세 값이 모두 있다' 는 규칙을 DB 가 지킨다. 사업자 고객만 필요한 조회는 이 작은 표만 읽는다.\n"
     "# 지우기 전에 옮긴 행 수를 확인한다. 열을 먼저 지우면 되돌릴 수 없다",
     SETUP(T2),
     [chk('customer_id 하나만으로 기본 키나 UNIQUE 가 걸려 한 고객에 한 행뿐이고, 그 열이 customers 를 가리킨다',
          "[ " + val("SELECT COUNT(*) FROM (SELECT index_name FROM information_schema.STATISTICS WHERE table_schema='mall' AND table_name='business_profiles' AND non_unique=0 GROUP BY index_name HAVING COUNT(*)=1 AND MAX(column_name)='customer_id') x") + " -ge 1 ] && "
          "[ " + val("SELECT COUNT(*) FROM information_schema.COLUMNS WHERE table_schema='mall' AND table_name='business_profiles' AND column_name='customer_id' AND is_nullable='NO'") + " = 1 ] && "
          "[ " + val("SELECT COUNT(*) FROM information_schema.KEY_COLUMN_USAGE WHERE table_schema='mall' AND table_name='business_profiles' AND column_name='customer_id' AND referenced_table_name='customers' AND referenced_column_name='id'") + " = 1 ]"),
      chk('세 사업자 열이 모두 NOT NULL 이다',
          "[ " + val("SELECT COUNT(*) FROM information_schema.COLUMNS WHERE table_schema='mall' AND table_name='business_profiles' AND column_name IN ('biz_reg_no','biz_ceo','biz_tax_type') AND is_nullable='NO'") + " = 3 ]"),
      eqv('사업자 고객 200명의 정보가 그대로 옮겨졌다',
          "SELECT CONCAT(COUNT(*),':',SUM(customer_id)) FROM mall.business_profiles", BIZ_SUM),
      eqv('옮긴 값이 원래 값과 같다', "SELECT SUM(CRC32(CONCAT(customer_id,biz_reg_no,biz_ceo,biz_tax_type))) FROM mall.business_profiles",
          str(sum(__import__('zlib').crc32(f'{n}{r}{c}{t}'.encode()) for n, r, c, t in BIZ))),
      chk('customers 에 사업자 열이 남아 있지 않고 고객 2000명·주문이 그대로다',
          "[ " + val("SELECT COUNT(*) FROM information_schema.COLUMNS WHERE table_schema='mall' AND table_name='customers' AND column_name LIKE 'biz%'") + " = 0 ] && "
          "[ " + val("SELECT CONCAT((SELECT COUNT(*) FROM mall.customers),':',(SELECT SUM(amount) FROM mall.orders))") + f" = '2000:{sum(n * 10 for n in range(1, 2001))}' ]")])

# ---------------------------------------------------------------- 3 참조 표
STAT_RAW = ['결제완료', '결제 완료', 'PAID', '배송중', '배송 중', 'shipping', '배송완료', '배송 완료', '취소', 'cancel']
CANON = {'결제완료': 'paid', '결제 완료': 'paid', 'PAID': 'paid', '배송중': 'shipping', '배송 중': 'shipping', 'shipping': 'shipping',
         '배송완료': 'delivered', '배송 완료': 'delivered', '취소': 'canceled', 'cancel': 'canceled'}
ORD3 = [(n, STAT_RAW[(n * 7) % 10]) for n in range(1, 3001)]
T3 = ("DROP DATABASE IF EXISTS mall; CREATE DATABASE mall; USE mall; "
      "CREATE TABLE orders (id INT PRIMARY KEY, status VARCHAR(20) NOT NULL, amount INT NOT NULL) ENGINE=InnoDB; "
      "INSERT INTO orders VALUES " + ','.join(f"({n},'{s}',{n % 500})" for n, s in ORD3) + "; "
      "CREATE TABLE status_map (raw VARCHAR(20) PRIMARY KEY, code VARCHAR(20) NOT NULL) ENGINE=InnoDB; "
      "INSERT INTO status_map VALUES " + ','.join(f"('{r}','{c}')" for r, c in CANON.items()) + ";")
CNT3 = {c: sum(1 for _, s in ORD3 if CANON[s] == c) for c in ('canceled', 'delivered', 'paid', 'shipping')}
b.nt('같은 "배송 중" 이 세 가지로 적혀 있다: 상태 값을 참조 표로 묶기',
     '`mall.orders.status` 는 관리자가 손으로 적던 자유 입력 칸이라, 같은 상태가 `배송중`·`배송 중`·`shipping` 처럼 제각각입니다. 그래서 "배송 중인 주문 수" 가 매번 틀립니다. 담당자가 원래 값을 표준 코드로 옮기는 표 `status_map(raw, code)` 를 만들어 두었습니다.\n\n'
     '상태를 **참조 표**로 관리하도록 바꾸세요.\n\n'
     '- 새 표 **`order_statuses`** 에 표준 코드 네 개(`paid`, `shipping`, `delivered`, `canceled`)를 `code` 열(기본 키)로 담습니다. 화면에 보일 이름 열 `label` 을 두어도 됩니다.\n'
     '- 주문 3000건의 `status` 를 `status_map` 대로 표준 코드로 바꾸고, `orders.status` 가 `order_statuses` 에 있는 코드만 가질 수 있게 하세요.\n'
     '- 주문 금액과 건수는 그대로입니다.',
     '먼저 참조 표를 만들고 코드를 넣은 뒤, `status_map` 과 JOIN 하는 UPDATE 로 값을 바꿉니다. 값이 모두 표준 코드로 바뀐 다음에 외래 키를 걸어야 거절되지 않습니다.',
     "mariadb mall -e \"CREATE TABLE order_statuses (code VARCHAR(20) PRIMARY KEY, label VARCHAR(20) NOT NULL) ENGINE=InnoDB; "
     "INSERT INTO order_statuses VALUES ('paid','결제 완료'),('shipping','배송 중'),('delivered','배송 완료'),('canceled','취소')\"\n"
     "mariadb mall -e \"UPDATE orders o JOIN status_map m ON m.raw = o.status SET o.status = m.code\"\n"
     "mariadb mall -e \"SELECT status, COUNT(*) FROM orders GROUP BY status\"   # 네 코드만 남았는지 확인\n"
     "mariadb mall -e \"ALTER TABLE orders ADD CONSTRAINT fk_order_status FOREIGN KEY (status) REFERENCES order_statuses (code)\"\n\n"
     "# 사람이 적는 자유 입력 값은 표기가 갈라진다. 허용 값을 참조 표에 한 번만 두고 외래 키로 묶으면 다른 표기는 DB 가 거절한다.\n"
     "# 값을 고치기 전에 외래 키를 걸면 '배송 중' 같은 기존 값 때문에 거절된다. 화면 이름(label)은 참조 표에만 있으니 이름을 바꿔도 주문 표는 건드리지 않는다.\n"
     "# ENUM 도 값을 제한하지만, 상태를 하나 더하려면 표 구조를 바꿔야 하고 다른 표와 이름·순서 같은 정보를 함께 둘 수 없다",
     SETUP(T3),
     [eqv('order_statuses 에 네 코드가 기본 키로 들어 있다',
          "SELECT CONCAT((SELECT GROUP_CONCAT(code ORDER BY code) FROM mall.order_statuses),':',(SELECT GROUP_CONCAT(column_name) FROM information_schema.STATISTICS WHERE table_schema='mall' AND table_name='order_statuses' AND index_name='PRIMARY'))",
          'canceled,delivered,paid,shipping:code'),
      eqv('주문 상태가 모두 표준 코드로 바뀌었고 상태별 건수가 맞다', "SELECT GROUP_CONCAT(CONCAT(status,'=',c) ORDER BY status) FROM (SELECT status, COUNT(*) c FROM mall.orders GROUP BY status) x",
          ','.join(f'{k}={v}' for k, v in sorted(CNT3.items()))),
      chk('orders.status 가 order_statuses 를 가리키는 외래 키로 묶여 있다',
          "[ " + val("SELECT COUNT(*) FROM information_schema.KEY_COLUMN_USAGE WHERE table_schema='mall' AND table_name='orders' AND column_name='status' AND referenced_table_name='order_statuses' AND referenced_column_name='code'") + " = 1 ]"),
      chk('표에 없는 상태는 거절된다', "! mariadb --default-character-set=utf8mb4 mall -e \"START TRANSACTION; UPDATE orders SET status='배송 중' WHERE id=1; ROLLBACK;\" >/dev/null 2>&1"),
      eqv('주문 3000건과 금액이 그대로다', "SELECT CONCAT(COUNT(*),':',SUM(amount)) FROM mall.orders", f"3000:{sum(n % 500 for n in range(1, 3001))}")])

# ---------------------------------------------------------------- 객관식·빈칸·순서
b.choice('주문 합계를 열로 저장할까',
         '`orders` 에 `total_amount` 열을 두고 주문 상품 줄(`order_items`)의 수량 × 단가 합계를 저장하자는 의견이 나왔습니다. 주문 목록 화면이 합계를 매번 계산하느라 느리다는 이유입니다. 설계 관점에서 가장 맞는 판단은?',
         '계산해서 얻을 수 있는 값을 따로 저장하면, 원래 값이 바뀔 때 무엇이 함께 바뀌어야 할지 생각해 보세요.',
         ["계산값은 기본적으로 저장하지 않고, 저장한다면 측정 뒤 상품 줄과 같은 트랜잭션에서 함께 고친다", "합계는 자주 쓰이므로 처음부터 열로 저장하는 것이 정규화 규칙에 맞고, 갱신은 나중에 배치로 맞추면 된다", "합계 열을 저장하면 상품 줄의 내용은 합계에 이미 담기므로 order_items 표는 지워서 중복을 없앤다", "저장한 합계가 상품 줄과 달라져도 화면에 보이는 값일 뿐이므로 따로 맞추는 작업 없이 그대로 둔다"], 0,
         '다른 열에서 계산할 수 있는 값을 저장하면 원래 값(상품 줄)이 바뀔 때마다 함께 고쳐야 하고, 한 곳이라도 빠지면 두 값이 어긋납니다. 그래서 설계 단계에서는 계산값을 저장하지 않는 것이 기본이고, 실제로 느리다는 측정이 있을 때만 의도적으로 저장(반정규화)합니다. 그때는 갱신 방법(같은 트랜잭션, 트리거 등)과 주기적인 대조를 함께 정해야 합니다. 합계를 저장해도 상품 줄의 내용은 따로 필요하며, 화면의 숫자가 틀리면 고객 문의와 정산 오류로 이어집니다.')
b.choice('관계마다 다른 삭제 규칙',
         '1번 과제의 세 외래 키에 모두 `ON DELETE CASCADE` 를 걸면 어떤 일이 생길까요?',
         '규칙 ① 을 다시 읽어 보세요. CASCADE 는 연결된 자식이 또 자식을 가질 때 어디까지 번질까요?',
         ['회원 하나를 지우면 그 회원의 주문·상품 줄·추천받은 회원까지 연쇄로 지워진다',
          '회원을 지우려 하면 자식 행이 있다는 오류가 나고 아무것도 지워지지 않는다',
          '회원의 주문만 지워지고 주문 상품 줄은 남아서 부모 없는 고아 행이 된다',
          '추천받은 회원의 추천인 칸만 NULL 이 되고 그 회원의 주문은 그대로 남는다'], 0,
         '모두 CASCADE 이면 주문이 있는 회원은 지울 수 없다는 규칙 ① 이 깨집니다. CASCADE 는 부모를 지울 때 자식을 함께 지우고, 그 자식의 자식에도 CASCADE 가 있으면 계속 번집니다. 회원 → 주문 → 주문 상품 줄, 회원 → 추천받은 회원(→ 그 회원의 주문 …)까지 한 번의 DELETE 로 사라질 수 있습니다. 그래서 관계마다 업무 규칙을 읽고 RESTRICT(거절), CASCADE(함께 삭제), SET NULL(연결만 끊기)을 따로 골라야 합니다. 주문처럼 기록으로 남아야 하는 자식에는 CASCADE 를 걸지 않습니다.')
b.fill('부모가 지워지면 연결만 끊기',
       '추천인 회원이 지워지면 추천받은 회원은 남기고 `referrer_id` 만 비우는 외래 키입니다. 빈칸을 채우세요.',
       '1번 과제의 규칙 ③ 입니다. 이 동작을 쓰려면 자식 열이 NULL 을 허용해야 합니다.',
       'ALTER TABLE members ADD CONSTRAINT fk_referrer FOREIGN KEY (referrer_id) REFERENCES members (id) ON DELETE {0};',
       ['SET NULL', 'CASCADE', 'RESTRICT', 'SET DEFAULT', 'NO ACTION'], [0],
       '`SET NULL` 은 부모 행이 지워질 때 자식의 외래 키 열을 NULL 로 바꿔 연결만 끊습니다(열이 NOT NULL 이면 외래 키를 만들 때 거절됩니다). `CASCADE` 는 자식도 지우고, `RESTRICT`·`NO ACTION` 은 자식이 있으면 부모 삭제를 거절합니다. `SET DEFAULT` 는 InnoDB 가 지원하지 않습니다.')
b.order('표를 설계하는 순서',
        '새 기능의 표를 설계합니다. 업무를 파악하는 것부터 제약을 거는 것까지 순서대로 놓으세요.',
        '무엇을 담을지가 정해져야 키를 정할 수 있고, 키가 있어야 관계를 이을 수 있습니다.',
        ['표 사이의 관계(1:1·1:N·N:M)를 정하고 외래 키와 삭제 규칙을 고른다',
         '담을 대상(엔티티)과 그 속성을 정해 표의 틀을 잡는다',
         '업무 규칙(값의 범위·필수 여부 등)을 CHECK·NOT NULL·참조 표로 옮기고, 규칙을 어기는 데이터로 시험한다',
         '업무 담당자와 지금 쓰는 자료(엑셀·화면·옛 DB)를 보고 무엇을 기록해야 하는지 파악한다',
         '표마다 행 하나를 가려낼 기본 키를 정한다'], [3, 1, 4, 0, 2],
        '먼저 업무와 지금 쓰는 자료를 보고 무엇을 기록할지 파악하고, 엔티티와 속성으로 표의 틀을 잡은 뒤, 표마다 기본 키를 정합니다. 기본 키가 있어야 다른 표가 그것을 가리키는 관계(외래 키)를 걸 수 있고, 마지막으로 업무 규칙을 제약으로 옮겨 규칙을 어기는 데이터로 시험합니다.')

if __name__ == '__main__':
    preview(b)
