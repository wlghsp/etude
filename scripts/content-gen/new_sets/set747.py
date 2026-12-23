import sys, os, base64, datetime; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 747: MariaDB 표·인덱스 실습 (단원 46 "SQL 4 · 테이블과 인덱스" 의 첫 실습 짝). 단원 퀴즈: 164·334(표 만들기·제약·자료형·외래 키·ALTER 개념), 369·371(인덱스·표 손연습), 505·506(EXPLAIN·튜닝), 525·526(모델링·정규화), 560(문자셋·시간대).
# 비교한 세트(데이터베이스 분야 터미널·퀴즈 전체, 형제 세트 set641~742 제목·퀴즈):
#  - 369(인덱스 만들기·SHOW INDEX·EXPLAIN 전후·UNIQUE·복합·LIKE·DROP INDEX·Extra), 371(CREATE/ALTER/FK 한 줄씩), 525·526(표 쪼개기 모델링)
#  - 505(컬럼에 함수·계산·형 불일치(상수와 비교)·선두 컬럼·Using index·filesort·temporary), 506(슬로우 로그·ANALYZE·복합 인덱스 하나·OR·상관 서브쿼리·키셋)
#  - 513(EXPLAIN 한 번 읽기·인덱스 하나 만들기), 558(ALTER 가 MDL 에 막힘), 561(ALGORITHM/LOCK 지정·COPY·CSV), 665(PK 없는 표 찾기·SMALLINT 넓히기·덤프 일부), 637(UNIQUE 걸기 전 중복 정리)
#  - 657~742(SELECT·DML·윈도·백업 실습), 560(문자셋·collation 퀴즈), 164/334(개념 퀴즈: 외래 키 두 오류·ALTER·자료형)
# 이 세트의 새 각도:
#  1 잘못 잡힌 자료형 고치기: 앞자리 0 이 사라진 INT 우편번호와 문자열 날짜를 DATE 로 (엄격 모드가 막는 달력에 없는 날짜, 원본 보존) (164/334 는 개념, 어느 세트도 기존 열 변환을 하지 않음)
#  2 이미 지저분한 표에 외래 키 걸기: 부호가 다른 열(errno 150)과 가리킬 고객 없는 주문(1452)을 차례로 풀고 문제 행은 지우지 않고 격리 (371 은 깨끗한 표에 FK 한 줄, 637 은 UNIQUE)
#  3 기존 데이터가 어기는 CHECK 제약: 열 하나와 두 열 사이 규칙을 DB 가 막게 한다 (CHECK 는 분야 어디에도 없음)
#  4 겹치는 인덱스 정리: 앞부분이 같은 인덱스·UNIQUE 와 같은 일반 인덱스는 지우고 UNIQUE 제약과 쓰이는 인덱스는 지킨다 (506 은 인덱스를 '만드는' 쪽)
#  5 쓰이지 않는 인덱스 찾기: 사용 통계(userstat/INDEX_STATISTICS)·워크로드 대조, UNIQUE 는 통계에 안 잡혀도 지킨다 (인덱스 정리는 어느 세트에도 없음)
#  6 긴 문자열 열의 접두 인덱스: 전체를 걸면 키가 3000 바이트가 넘는 것을 EXPLAIN 의 key_len 으로 보고 알맞은 길이를 고른다 (369 는 짧은 열만)
#  7 생성 열 + 인덱스: LIKE '%@..' 로는 인덱스를 못 타는 도메인 조회를 자동으로 따라가는 열로 해결 (505 는 쿼리를 고치는 방법, 여기는 표를 고친다)
#  8 JOIN 열의 자료형이 달라 한쪽 표를 다 훑는 문제: 쿼리는 못 고치고 표를 고친다 (505:3 은 상수와의 비교, JOIN 열 형 불일치는 처음)
# 객관식(정렬 방향이 섞인 ORDER BY 와 (a, b DESC) 인덱스: 10.6 은 DESC 를 무시), 빈칸(VARCHAR(50) utf8mb4 NULL 열의 key_len), 순서(쓰이지 않는 인덱스를 안전하게 지우는 순서)
# 채점: 학습자 SQL 파일은 실행하지 않고 결과 상태(information_schema·EXPLAIN·행 값)만 읽는다. 제약을 시험하는 INSERT/DELETE 는 트랜잭션 안에서 해 보고 ROLLBACK 한다. 모든 시험에 timeout 과 lock_wait_timeout 을 건다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def sqlrun(sql):
    """긴 SQL 을 파일로 풀어 한 번에 실행하고 지운다 (셸 따옴표가 겹치지 않게)"""
    return put('/srv/.lab_setup.sql', sql) + "; mariadb < /srv/.lab_setup.sql; rm -f /srv/.lab_setup.sql"
def SETUP(sql, extra=''):
    return DBUP + "; " + sqlrun("SET max_recursive_iterations=1000000; " + sql) + "; " + extra + CLEAN
def sqlv(r): return '(' + ','.join('NULL' if v is None else (str(v) if isinstance(v, int) else "'" + v + "'") for v in r) + ')'
def ins(t, rows, cols=''): return f"INSERT INTO {t} {cols} VALUES " + ','.join(sqlv(r) for r in rows) + ";"
def seq(n): return f"WITH RECURSIVE s(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM s WHERE n<{n}) "
def val(expr_sql):
    return f'"$(mariadb -N -e "{expr_sql}" 2>/dev/null)"'
def eqv(label, sql, expected):
    return chk(label, f"[ {val(sql)} = '{expected}' ]")
PROBE_HEAD = "SET SESSION lock_wait_timeout=3, innodb_lock_wait_timeout=3; START TRANSACTION; "
def probe(sql):
    """트랜잭션 안에서 문장을 실행해 보고 되돌린다. 종료 코드 0 = 문장이 허용됐다."""
    return f'timeout 8 mariadb -e "{PROBE_HEAD}{sql}; ROLLBACK" >/dev/null 2>&1'

b = SetBuilder(747, 'MariaDB 표·인덱스 실습 1: 자료형 바로잡기, 외래 키와 CHECK 걸기, 겹치는·안 쓰는 인덱스 정리, 접두 인덱스, 생성 열, JOIN 열 자료형',
               '표와 인덱스는 처음 만들 때보다, 이미 데이터가 쌓인 뒤에 고칠 때가 어렵습니다. 앞자리 0 이 사라진 우편번호와 문자열 날짜를 바른 자료형으로 옮기고, 지저분한 표에 외래 키와 CHECK 제약을 겁니다. 서로 겹치는 인덱스와 쓰이지 않는 인덱스를 지우되 UNIQUE 제약은 지키고, 긴 문자열에는 접두 인덱스를, 도메인 조회에는 생성 열 인덱스를 씁니다. 마지막으로 JOIN 열의 자료형이 달라 표를 통째로 훑는 문제를 EXPLAIN 으로 찾아 고칩니다.',
               'linux-db', '데이터베이스', 46, 90, '🧱',
               [{"title": "CREATE INDEX (접두 인덱스)", "url": "https://mariadb.com/kb/en/create-index/"}, {"title": "생성 열", "url": "https://mariadb.com/kb/en/generated-columns/"},
                {"title": "CONSTRAINT (CHECK)", "url": "https://mariadb.com/kb/en/constraint/"}, {"title": "외래 키", "url": "https://mariadb.com/kb/en/foreign-keys/"},
                {"title": "무시되는 인덱스", "url": "https://mariadb.com/kb/en/ignored-indexes/"}, {"title": "사용자 통계", "url": "https://mariadb.com/kb/en/user-statistics/"}], 747)

# ---------------------------------------------------------------- 1 자료형 바로잡기
MEM = [(1, 'kim', 1234, '20240131'), (2, 'lee', 12345, '20231231'), (3, 'park', 501, '00000000'), (4, 'choi', 6236, '20240230'), (5, 'han', 48058, '20250715'), (6, 'yoon', 7, '20250931'),
       (7, 'seo', 3011, '20241301'), (8, 'bae', 99999, '20240229'), (9, 'ahn', 100, '20230229'), (10, 'nam', 20000, '20240101'), (11, 'oh', 45, '20251231'), (12, 'jeon', 60100, '20260104')]
def ok_date(s):
    try: return datetime.datetime.strptime(s, '%Y%m%d').strftime('%Y-%m-%d')
    except ValueError: return 'NULL'
T1_EXPECT = ';'.join(f"{i}:{z:05d}:{ok_date(j)}:{j}" for i, _, z, j in MEM)
T1_SETUP = SETUP("DROP DATABASE IF EXISTS crm; CREATE DATABASE crm; USE crm; CREATE TABLE members (id INT PRIMARY KEY, name VARCHAR(20) NOT NULL, zip INT NOT NULL, joined VARCHAR(8) NOT NULL) ENGINE=InnoDB; " + ins('members', MEM))
b.nt('앞자리 0 이 사라진 우편번호와 문자열로 저장된 날짜: 자료형 바로잡기',
     '`crm.members` 표는 급하게 만들어져 자료형이 잘못 잡혀 있습니다. `zip` 은 **INT** 라서 `01234` 가 `1234` 로 저장되고, `joined`(가입일)는 `20240131` 같은 **VARCHAR(8)** 글자입니다. 다음처럼 바로잡으세요.\n\n'
     '- `zip` : 항상 **5자리 글자**(앞자리 0 을 채워서, `1234` → `01234`)로. CHAR(5) 든 VARCHAR(5) 든 좋습니다.\n'
     '- `joined` : **DATE** 로. 달력에 없는 날짜(`00000000`, 2월 30일, 13월 같은 값)는 **NULL** 로 두고, 원래 글자는 새 열 **`joined_raw`**(VARCHAR(8))에 **모든 행** 그대로 남깁니다.\n'
     '- 표의 다른 열과 12개 행은 그대로여야 합니다.',
     '변환하려는 값 중에 새 자료형이 받아 주지 않는 값이 있으면 ALTER 가 오류로 멈춥니다. 어떤 행이 그런지 먼저 SELECT 로 찾아 보세요. STR_TO_DATE 가 달력에 없는 날짜를 모두 NULL 로 돌려주는지도 직접 확인해 보세요. 열을 바꾸기 전에 원본을 어디에 남겨 둘지도 생각해 보세요. 엄격 모드를 풀면 그 값이 어떻게 저장되는지도 확인해 보세요.',
     'mariadb crm -e "ALTER TABLE members ADD joined_raw VARCHAR(8) NULL; UPDATE members SET joined_raw=joined; ALTER TABLE members MODIFY joined VARCHAR(8) NULL;\n'
     '  UPDATE IGNORE members SET joined=NULL WHERE joined=\'00000000\' OR DATE_ADD(STR_TO_DATE(joined,\'%Y%m%d\'), INTERVAL 0 DAY) IS NULL; ALTER TABLE members MODIFY joined DATE NULL;\n'
     '  ALTER TABLE members MODIFY zip CHAR(5) NOT NULL; UPDATE members SET zip=LPAD(zip,5,\'0\');"\n\n'
     "# 달력에 없는 날짜가 있으면 MODIFY joined DATE 는 오류로 멈추므로(엄격 모드), 먼저 원본을 joined_raw 에 복사하고 잘못된 날짜를 NULL 로 만든 뒤 바꾼다. STR_TO_DATE 는 2월 30일 같은 날짜를 NULL 로 돌려주지 않아서(13월만 NULL) DATE_ADD(..., INTERVAL 0 DAY) 로 한 번 더 걸러야 하고, 이 값을 UPDATE 로 비교하면 엄격 모드에서는 오류가 나므로 UPDATE IGNORE 를 쓴다(또는 SELECT 로 id 를 찾아 지정). 엄격 모드를 풀고 바로 MODIFY 하면 NULL 이 아니라 0000-00-00 이 들어간다. zip 은 INT 일 때 이미 잃은 앞자리 0 을 LPAD 로 채운다 (INT 를 CHAR 로 바꾸기만 하면 '1234' 가 된다)",
     T1_SETUP,
     [eqv('가입일 열이 날짜 형식이다', "SELECT DATA_TYPE FROM information_schema.columns WHERE table_schema='crm' AND table_name='members' AND column_name='joined'", 'date'),
      chk('우편번호 열이 5자리 글자 형식이다', "z=" + val("SELECT CONCAT(DATA_TYPE,CHARACTER_MAXIMUM_LENGTH) FROM information_schema.columns WHERE table_schema='crm' AND table_name='members' AND column_name='zip'") + '; [ "$z" = char5 ] || [ "$z" = varchar5 ]'),
      eqv('우편번호·가입일·원본 글자가 모든 행에서 맞다', "SELECT GROUP_CONCAT(CONCAT_WS(':',id,zip,IFNULL(joined,'NULL'),IFNULL(joined_raw,'NULL')) ORDER BY id SEPARATOR ';') FROM crm.members", T1_EXPECT),
      eqv('이름과 행 수는 그대로다', "SELECT CONCAT(COUNT(*),':',GROUP_CONCAT(name ORDER BY id)) FROM crm.members", '12:' + ','.join(m[1] for m in MEM))])

# ---------------------------------------------------------------- 2 FK 걸기 (부호 불일치 + 고아 행)
CUS = [(i, f'cust{i}') for i in range(1, 21)]
ORD = [(1, 1, 1200), (2, 4, 800), (3, 9, 450), (4, 2, 3000), (5, 17, 90), (6, 3, 560), (7, 31, 700), (8, 12, 1500), (9, 8, 220), (10, 20, 640), (11, 5, 75), (12, 14, 980), (13, 6, 310),
       (14, 1, 2100), (15, 10, 55), (16, 11, 1800), (17, 19, 420), (18, 7, 260), (19, 45, 999), (20, 13, 130), (21, 15, 770), (22, 18, 340), (23, 4, 610), (24, 16, 85), (25, 9, 1900),
       (26, 2, 505), (27, 12, 95), (28, 31, 250), (29, 3, 1350), (30, 20, 440)]
ORPH = [o for o in ORD if o[1] > 20]; KEEP = [o for o in ORD if o[1] <= 20]
T2_SETUP = SETUP("DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop; CREATE TABLE customers (id INT PRIMARY KEY, name VARCHAR(20) NOT NULL) ENGINE=InnoDB; "
                 "CREATE TABLE orders (id INT PRIMARY KEY, customer_id INT UNSIGNED NOT NULL, amount INT NOT NULL) ENGINE=InnoDB; " + ins('customers', CUS) + ins('orders', ORD))
def rows_s(rows): return ';'.join(f"{a}:{b}:{c}" for a, b, c in rows)
b.nt('주문에 외래 키를 걸었더니 거절된다: 자료형과 고아 주문',
     '`shop.orders` 의 `customer_id` 가 `shop.customers` 의 `id` 를 가리키도록 **외래 키**를 걸려는데, `ALTER TABLE` 이 계속 거절됩니다. 다음 조건으로 외래 키를 거세요.\n\n'
     '- 가리킬 고객이 **없는 주문은 지우지 마세요.** `orders` 와 같은 열(`id`, `customer_id`, `amount`)을 가진 **`orders_orphans`** 표를 만들어 그 행들을 **옮기고**, `orders` 에는 정상 주문만 남깁니다.\n'
     '- 외래 키를 건 뒤에는 **주문이 있는 고객을 지우려 하면 거절**되어야 합니다. 가리키는 방식은 따로 지정하지 마세요(기본 동작).\n'
     '- `customers` 의 20개 행은 그대로여야 합니다.',
     '오류가 나오면 메시지를 끝까지 읽고 원인 하나를 풀 때마다 다시 시도해 보세요. 오류는 한 가지가 아닐 수 있습니다. 두 열의 정의가 어디까지 같아야 하는지도 `SHOW CREATE TABLE` 로 견주어 보세요. 문제 행을 찾으려면 LEFT JOIN 이 도움이 됩니다.',
     "mariadb shop -e \"CREATE TABLE orders_orphans LIKE orders; INSERT INTO orders_orphans SELECT o.* FROM orders o LEFT JOIN customers c ON c.id=o.customer_id WHERE c.id IS NULL;\n"
     "  DELETE o FROM orders o LEFT JOIN customers c ON c.id=o.customer_id WHERE c.id IS NULL;\n"
     "  ALTER TABLE orders MODIFY customer_id INT NOT NULL;\n"
     "  ALTER TABLE orders ADD CONSTRAINT fk_orders_customer FOREIGN KEY (customer_id) REFERENCES customers(id);\"\n\n"
     "# 처음 거절은 errno 150 (customer_id 가 UNSIGNED 라 부모의 INT 와 정의가 다르다). 맞춘 뒤에는 ERROR 1452 (가리킬 고객이 없는 주문 3건). 문제 행을 격리한 다음 FK 를 건다. 부모 쪽 id 를 UNSIGNED 로 바꿔서 맞춰도 같다",
     T2_SETUP,
     [chk('orders.customer_id 가 customers.id 를 가리키는 외래 키가 있다',
          "[ " + val("SELECT COUNT(*) FROM information_schema.KEY_COLUMN_USAGE k JOIN information_schema.REFERENTIAL_CONSTRAINTS r ON r.constraint_schema=k.table_schema AND r.constraint_name=k.constraint_name AND r.table_name=k.table_name WHERE k.table_schema='shop' AND k.table_name='orders' AND k.column_name='customer_id' AND k.referenced_table_name='customers' AND k.referenced_column_name='id' AND r.delete_rule IN ('RESTRICT','NO ACTION')") + " = 1 ]"),
      eqv('orders 에는 정상 주문만 남았다', "SELECT GROUP_CONCAT(CONCAT(id,':',customer_id,':',amount) ORDER BY id SEPARATOR ';') FROM shop.orders", rows_s(KEEP)),
      eqv('가리킬 고객 없던 주문이 orders_orphans 에 그대로 있다', "SELECT GROUP_CONCAT(CONCAT(id,':',customer_id,':',amount) ORDER BY id SEPARATOR ';') FROM shop.orders_orphans", rows_s(ORPH)),
      chk('없는 고객의 주문은 넣을 수 없고, 주문이 있는 고객은 지울 수 없고, 고객 20명은 그대로다',
          "! " + probe("INSERT INTO shop.orders(id,customer_id,amount) VALUES (9001,99999,1)") + " && ! " + probe("DELETE FROM shop.customers WHERE id=1") + " && [ " + val("SELECT COUNT(*) FROM shop.customers") + " = 20 ]")])

# ---------------------------------------------------------------- 3 CHECK
INV = [('A100', 10, 3), ('A101', 0, 0), ('A102', -3, 2), ('A103', 5, 8), ('A104', 7, 7), ('A105', -1, 0), ('A106', 20, -2), ('A107', 4, 1), ('A108', 0, 2), ('A109', 12, 5)]
def fixed(r):
    q = max(r[1], 0); rv = min(max(r[2], 0), q); return (r[0], q, rv)
T3_EXPECT = ';'.join(f"{s}:{q}:{r}" for s, q, r in map(fixed, INV))
T3_SETUP = SETUP("DROP DATABASE IF EXISTS store; CREATE DATABASE store; USE store; CREATE TABLE inventory (sku VARCHAR(10) PRIMARY KEY, qty INT NOT NULL, reserved INT NOT NULL) ENGINE=InnoDB; " + ins('inventory', INV))
b.nt('재고가 음수로 내려갔다: 앱이 아니라 DB 가 막게 하기',
     '`store.inventory` 에는 상품별 재고 `qty` 와 예약된 수량 `reserved` 가 있습니다. 버그 때문에 재고가 음수가 되거나 예약 수량이 재고보다 많아진 행이 생겼고, 앞으로는 **어떤 앱이 어떻게 쓰든 DB 가 이런 값을 거절**하도록 **CHECK 제약**(값이 규칙을 지키는지 DB 가 검사하는 제약)을 걸려 합니다.\n\n'
     '지켜야 할 규칙은 `qty` 는 **0 이상**, `reserved` 는 **0 이상이면서 `qty` 이하**입니다. 이미 규칙을 어긴 행은 먼저 이렇게 고치세요. 재고가 음수면 **0** 으로, 예약이 음수면 **0** 으로, (바뀐) 재고보다 예약이 많으면 **재고 수량**으로 고칩니다. 규칙에 맞는 행은 건드리지 않습니다.',
     '데이터가 이미 규칙을 어기고 있으면 제약을 거는 ALTER 가 어떻게 되는지 먼저 시도해 보세요. 두 열을 함께 보는 규칙도 한 제약으로 쓸 수 있는지 확인해 보세요. 걸고 나서는 일부러 어기는 INSERT 와 UPDATE 를 직접 해 보세요.',
     "mariadb store -e \"UPDATE inventory SET qty=0 WHERE qty<0; UPDATE inventory SET reserved=0 WHERE reserved<0; UPDATE inventory SET reserved=qty WHERE reserved>qty;\n"
     "  ALTER TABLE inventory ADD CONSTRAINT ck_qty CHECK (qty >= 0), ADD CONSTRAINT ck_reserved CHECK (reserved >= 0 AND reserved <= qty);\"\n\n"
     "# 규칙을 어기는 행이 남아 있으면 ERROR 4025 (CONSTRAINT ... failed) 로 ALTER 가 거절되므로 데이터를 먼저 고친다. 제약을 건 뒤에는 INSERT 뿐 아니라 UPDATE 도 같은 오류로 막힌다. 트리거로 막는 방법도 있지만 CHECK 가 간단하다",
     T3_SETUP,
     [eqv('규칙을 어기던 행이 정해진 값으로 고쳐졌고 나머지는 그대로다', "SELECT GROUP_CONCAT(CONCAT(sku,':',qty,':',reserved) ORDER BY sku SEPARATOR ';') FROM store.inventory", T3_EXPECT),
      chk('음수 재고, 재고보다 많은 예약, 음수 예약을 넣으려 하면 거절된다',
          "! " + probe("INSERT INTO store.inventory VALUES ('Z1',-1,0)") + " && ! " + probe("INSERT INTO store.inventory VALUES ('Z2',5,6)") + " && ! " + probe("INSERT INTO store.inventory VALUES ('Z3',5,-1)")),
      chk('기존 행을 규칙에 어기게 고치는 UPDATE 도 거절되고, 규칙에 맞는 INSERT 는 된다',
          "! " + probe("UPDATE store.inventory SET qty=-5 WHERE sku='A100'") + " && ! " + probe("UPDATE store.inventory SET qty=1 WHERE sku='A100'") + " && " + probe("INSERT INTO store.inventory VALUES ('Z4',5,5)"))])

# ---------------------------------------------------------------- 4 겹치는 인덱스 정리
T4_SQL = ("DROP DATABASE IF EXISTS support; CREATE DATABASE support; USE support; "
          "CREATE TABLE tickets (id INT AUTO_INCREMENT PRIMARY KEY, customer_id INT NOT NULL, status VARCHAR(10) NOT NULL, created_at DATETIME NOT NULL, ref_no VARCHAR(20) NOT NULL, email VARCHAR(60) NOT NULL, "
          "KEY k_cust (customer_id), KEY k_cust_status (customer_id, status), KEY k_cust_status_created (customer_id, status, created_at), UNIQUE KEY u_email (email), KEY k_email (email), "
          "UNIQUE KEY u_cust_ref (customer_id, ref_no), KEY k_created (created_at)) ENGINE=InnoDB; "
          "INSERT INTO tickets (customer_id, status, created_at, ref_no, email) " + seq(20000) +
          "SELECT n%200, ELT(1+n%4,'open','pending','resolved','closed'), DATE_ADD('2026-01-01', INTERVAL n*20 MINUTE), CONCAT('R',n), CONCAT('u',n,'@example.com') FROM s; ANALYZE TABLE tickets;")
T4_SETUP = SETUP(T4_SQL)
IDX = ("SELECT index_name, GROUP_CONCAT(column_name ORDER BY seq_in_index) cols, MIN(non_unique) nu FROM information_schema.STATISTICS WHERE table_schema='support' AND table_name='tickets' GROUP BY index_name")
def explain_col(db, sql, col):
    return f"mariadb -N {db} -e \"EXPLAIN {sql}\" 2>/dev/null | head -1 | cut -f{col}"
b.nt('같은 일을 하는 인덱스가 일곱 개: 겹치는 것만 정리하기',
     '`support.tickets` 에는 인덱스가 `PRIMARY` 를 빼고 **일곱 개**나 붙어 있어 쓰기가 느립니다. 이 표를 쓰는 조회는 네 가지입니다. 모두 지금처럼 **인덱스를 타야** 합니다.\n\n'
     '1. `WHERE customer_id = 7 AND status = \'open\' AND created_at >= \'2026-06-01\'` (**세 조건을 모두** 인덱스 조건으로 씁니다)\n'
     '2. `WHERE customer_id = 7`\n'
     '3. `WHERE email = \'u77@example.com\'`\n'
     '4. `WHERE created_at >= \'2026-09-28\'` (최근 며칠)\n\n'
     '다른 인덱스의 **앞부분과 같아서 필요 없는 일반 인덱스**를 지우세요. 다만 `email` 과 `(customer_id, ref_no)` 의 **UNIQUE 제약은 그대로** 지켜야 하고, 새 인덱스를 더하는 것은 안 됩니다.',
     '`SHOW INDEX FROM tickets` 로 인덱스마다 열을 적어 놓고, 어떤 인덱스가 다른 인덱스의 맨 앞쪽 열들과 똑같은지 비교해 보세요. UNIQUE 인지 아닌지도 함께 적어야 합니다. 지운 뒤에는 네 조회를 EXPLAIN 해서 key 와 key_len 이 그대로인지 확인하세요.',
     "mariadb support -e \"SHOW INDEX FROM tickets\"   # 인덱스별 열 순서와 Non_unique 를 본다\n"
     "mariadb support -e \"ALTER TABLE tickets DROP INDEX k_cust, DROP INDEX k_cust_status, DROP INDEX k_email;\"\n\n"
     "# k_cust 와 k_cust_status 는 k_cust_status_created 의 앞부분이라 따로 필요 없다 (k_cust 는 u_cust_ref 의 앞부분이기도 하다). k_email 은 UNIQUE u_email 과 열이 같아서 쓸모가 없다. 반대로 UNIQUE 인 u_email·u_cust_ref 는 제약이라 지우면 안 되고, k_created 는 어떤 인덱스의 앞부분도 아니라서 4번 조회에 필요하다",
     T4_SETUP,
     [chk('다른 인덱스의 앞부분(또는 UNIQUE 와 같은 열)인 일반 인덱스가 남아 있지 않다',
          "[ " + val("SELECT COUNT(*) FROM (" + IDX + ") x JOIN (" + IDX + ") y ON x.index_name<>y.index_name AND x.nu=1 AND (y.cols=x.cols OR LEFT(y.cols,LENGTH(x.cols)+1)=CONCAT(x.cols,','))") + " = 0 ]"),
      eqv('UNIQUE 제약(email, customer_id+ref_no)이 그대로다', "SELECT GROUP_CONCAT(cols ORDER BY cols SEPARATOR '|') FROM (" + IDX + ") x WHERE nu=0", 'customer_id,ref_no|email|id'),
      chk('네 조회가 모두 인덱스로 좁혀 읽고, 첫 조회는 세 조건을 모두 쓴다',
          "e1=$(" + explain_col('support', "SELECT id FROM tickets WHERE customer_id=7 AND status='open' AND created_at>='2026-06-01'", '7') + "); "
          "mariadb -N support -e \"EXPLAIN SELECT id FROM tickets WHERE customer_id=7\" > /tmp/.c_e2.txt 2>/dev/null; mariadb -N support -e \"EXPLAIN SELECT id FROM tickets WHERE email='u77@example.com'\" > /tmp/.c_e3.txt 2>/dev/null; "
          "mariadb -N support -e \"EXPLAIN SELECT id FROM tickets WHERE created_at>='2026-09-28'\" > /tmp/.c_e4.txt 2>/dev/null; "
          "t2=$(head -1 /tmp/.c_e2.txt | cut -f4); r2=$(head -1 /tmp/.c_e2.txt | cut -f9); t3=$(head -1 /tmp/.c_e3.txt | cut -f4); r3=$(head -1 /tmp/.c_e3.txt | cut -f9); t4=$(head -1 /tmp/.c_e4.txt | cut -f4); r4=$(head -1 /tmp/.c_e4.txt | cut -f9); rm -f /tmp/.c_e[234].txt; "
          "[ \"${e1:-0}\" -ge 51 ] 2>/dev/null && [ \"$t2\" = ref ] && [ \"${r2:-99999}\" -le 500 ] && { [ \"$t3\" = const ] || [ \"$t3\" = ref ]; } && [ \"$t4\" = range ] && [ \"${r4:-99999}\" -le 1000 ]")])

# ---------------------------------------------------------------- 5 쓰이지 않는 인덱스
T5_SQL = ("DROP DATABASE IF EXISTS metrics; CREATE DATABASE metrics; USE metrics; "
          "CREATE TABLE events (id INT AUTO_INCREMENT PRIMARY KEY, user_id INT NOT NULL, type VARCHAR(12) NOT NULL, country CHAR(2) NOT NULL, session_id VARCHAR(20) NOT NULL, is_bot TINYINT NOT NULL, "
          "ts DATETIME NOT NULL, event_key VARCHAR(30) NOT NULL, ref VARCHAR(20) NOT NULL, agent VARCHAR(40) NOT NULL, "
          "KEY ix_user (user_id), KEY ix_type_ts (type, ts), KEY ix_country (country), KEY ix_session (session_id), KEY ix_bot (is_bot), KEY ix_ref (ref), KEY ix_agent (agent), UNIQUE KEY uq_event_key (event_key)) ENGINE=InnoDB; "
          "INSERT INTO events (user_id, type, country, session_id, is_bot, ts, event_key, ref, agent) " + seq(30000) +
          "SELECT n%5000, ELT(1+n%4,'click','view','purchase','login'), IF(n%500=0,'NZ',IF(n%250=1,'IS','KR')), CONCAT('s',n%9000), IF(n%10=0,1,0), DATE_ADD('2026-11-01', INTERVAL n MINUTE), CONCAT('e',n), CONCAT('r',n%7000), CONCAT('agent-',n%300) FROM s; "
          "ANALYZE TABLE events; DROP USER IF EXISTS 'app'@'localhost'; CREATE USER 'app'@'localhost'; GRANT SELECT ON metrics.* TO 'app'@'localhost'; SET GLOBAL userstat=0; FLUSH USER_STATISTICS;")
W = ["SELECT COUNT(*) FROM events WHERE user_id = 4242", "SELECT COUNT(*) FROM events WHERE type = 'login' AND ts >= '2026-11-20 00:00:00' AND ts < '2026-11-20 06:00:00'",
     "SELECT COUNT(*) FROM events WHERE country = 'NZ'", "SELECT COUNT(*) FROM events WHERE ref = 'r77'", "SELECT * FROM events WHERE id = 12345"]
WL = "#!/bin/sh\n# 지난주 서비스가 metrics.events 에 보내던 조회를 흉내 낸 스크립트 (읽기 전용 app 계정)\nfor i in 1 2 3; do\n" + ''.join(f'  mariadb -uapp metrics -N -e "{q}" >/dev/null\n' for q in W) + "done\n"
T5_SETUP = SETUP(T5_SQL, "mkdir -p /srv/lab; " + put('/srv/lab/workload.sh', WL) + "; ")
def keyof(q, col='6'): return f"k=$(" + explain_col('metrics', q.replace('"', ''), col) + "); [ -n \"$k\" ] && [ \"$k\" != NULL ]"
b.nt('인덱스가 일곱 개인데 실제로 쓰이는 것은 몇 개일까: 쓰이지 않는 인덱스 지우기',
     '`metrics.events` 표에는 `PRIMARY` 와 `uq_event_key`(UNIQUE) 외에 일반 인덱스가 **일곱 개** 있고, 새 이벤트가 들어올 때마다 모두 갱신되어 쓰기가 느립니다. 서비스가 이 표에 보내는 조회는 `/srv/lab/workload.sh` 에 있는 것이 전부입니다(읽기 전용 `app` 계정으로 실행합니다).\n\n'
     '이 조회들이 **실제로 쓰지 않는 일반 인덱스만 삭제**하세요. 쓰이는 인덱스와 `PRIMARY`, UNIQUE 제약은 그대로 둡니다. 삭제한 뒤에도 workload 의 조회가 인덱스를 타야 합니다. (이름만 보고 짐작하지 마세요. 인덱스를 `ALTER ... IGNORED` 로 무시시키는 것은 삭제가 아니므로 완료로 치지 않습니다.)',
     '서버에는 인덱스별로 얼마나 읽혔는지 세어 주는 사용 통계(userstat)가 있는데 기본으로는 꺼져 있습니다. 켠 뒤에 workload 를 돌리고 통계 표를 읽어 보세요. 스크립트의 조회를 하나씩 EXPLAIN 해서 key 를 읽는 방법도 있습니다. 통계에 없다고 해서 모두 지워도 되는지는 인덱스의 종류를 따져 보세요.',
     "mariadb -e \"SET GLOBAL userstat=1\"\nsh /srv/lab/workload.sh\nmariadb -e \"SELECT index_name, rows_read FROM information_schema.INDEX_STATISTICS WHERE table_schema='metrics'\"   # 읽힌 인덱스만 나온다\n"
     "mariadb metrics -e \"ALTER TABLE events DROP INDEX ix_session, DROP INDEX ix_bot, DROP INDEX ix_agent\"\n\n"
     "# 통계에 나온 ix_user, ix_type_ts, ix_country, ix_ref 는 쓰이는 인덱스고, ix_session·ix_bot·ix_agent 는 한 번도 읽히지 않았다. uq_event_key 도 통계에는 안 나오지만 중복 INSERT 를 막는 제약이라 지우면 안 된다. 통계를 켜기 전에는 INDEX_STATISTICS 가 비어 있다",
     T5_SETUP,
     [eqv('쓰이는 인덱스·PRIMARY·UNIQUE 는 남고 쓰이지 않는 인덱스는 삭제됐다', "SELECT GROUP_CONCAT(DISTINCT index_name ORDER BY BINARY index_name) FROM information_schema.STATISTICS WHERE table_schema='metrics' AND table_name='events'", 'PRIMARY,ix_country,ix_ref,ix_type_ts,ix_user,uq_event_key'),
      chk('workload 의 다섯 조회가 모두 인덱스를 탄다 (id 조회 포함)', ' && '.join(keyof(q) for q in W)),
      chk('UNIQUE 제약이 여전히 중복을 막는다', "! " + probe("INSERT INTO metrics.events (user_id,type,country,session_id,is_bot,ts,event_key,ref,agent) VALUES (1,'x','KR','s',0,NOW(),'e77','r','a')"))])

# ---------------------------------------------------------------- 6 접두 인덱스
T6_SQL = ("DROP DATABASE IF EXISTS web; CREATE DATABASE web; USE web; CREATE TABLE pages (id INT AUTO_INCREMENT PRIMARY KEY, url VARCHAR(1000) NOT NULL, hits INT NOT NULL) ENGINE=InnoDB; "
          "INSERT INTO pages (url, hits) " + seq(5000) + "SELECT CONCAT('https://example.com/catalog/items/', LPAD(n,6,'0'), IF(n%100=0, REPEAT('x',700), '')), n%13 FROM s; ANALYZE TABLE pages;")
T6_SETUP = SETUP(T6_SQL)
import zlib
T6_URLS = [f'https://example.com/catalog/items/{n:06d}' + ('x' * 700 if n % 100 == 0 else '') for n in range(1, 5001)]
T6_CHK = f'varchar(1000)|5000|{sum(zlib.crc32(u.encode()) for u in T6_URLS)}'
U = lambda n: f"https://example.com/catalog/items/{n:06d}"
T6_LONG = "https://example.com/catalog/items/000500" + 'x' * 700
b.nt('URL 열에 인덱스를 걸되 키가 너무 커지지 않게',
     '`web.pages` 의 `url`(VARCHAR(1000), utf8mb4)로 한 행을 찾는 조회(`WHERE url = \'https://example.com/catalog/items/000777\'`)가 5천 행을 모두 훑습니다. `url` 로 찾는 조회가 인덱스를 타게 하세요. 다만 열 전체를 그대로 인덱스에 넣으면 **키 하나가 3천 바이트**를 넘어 인덱스가 데이터만큼 커지므로, EXPLAIN 의 **`key_len`**(인덱스에서 실제로 쓰는 키 하나의 바이트 길이를 보여 주는 열)이 **200 이하**여야 합니다.\n\n'
     '또 인덱스를 탄다고 해서 끝이 아닙니다. 위와 같은 조회 몇 개의 EXPLAIN 이 예상하는 **`rows` 가 3 이하**여야 합니다. `url` 열의 정의와 데이터는 바꾸지 않습니다. (URL 은 대부분 앞부분이 같고, 뒤쪽에 아주 긴 값도 섞여 있습니다.)',
     '열의 앞부분 몇 글자만 인덱스에 넣는 방법이 있습니다. 몇 글자면 충분한지는 앞쪽이 같은 값이 얼마나 많은지 직접 세어 보며 정하고, 만든 뒤에는 EXPLAIN 의 key_len 과 rows 로 확인하세요.',
     "mariadb web -e \"SELECT COUNT(*), COUNT(DISTINCT LEFT(url,20)), COUNT(DISTINCT LEFT(url,38)), COUNT(DISTINCT LEFT(url,40)) FROM pages\"   # 40글자부터 행 수와 같아진다\n"
     "mariadb web -e \"ALTER TABLE pages ADD INDEX idx_url (url(45)); EXPLAIN SELECT * FROM pages WHERE url='https://example.com/catalog/items/000777'\"\n\n"
     "# 앞 34글자는 모두 같고 그 뒤 6자리 번호가 달라서 40글자 이상이면 행마다 다른 키가 된다. 45글자는 key_len 182 (45*4+2). 20글자나 38글자는 같은 앞부분이 수십~수천 행이라 rows 가 크다. 열 전체를 걸면 알림(Specified key was too long)과 함께 key_len 3074 짜리 인덱스가 생긴다",
     T6_SETUP,
     [chk('url 로 찾는 조회가 인덱스를 타고 key_len 이 200 이하이다',
          "mariadb -N web -e \"ANALYZE TABLE pages\" >/dev/null 2>&1; " + "k=$(" + explain_col('web', f"SELECT * FROM pages WHERE url='{U(777)}'", '6') + "); l=$(" + explain_col('web', f"SELECT * FROM pages WHERE url='{U(777)}'", '7') + "); "
          "[ -n \"$k\" ] && [ \"$k\" != NULL ] && [ \"${l:-9999}\" != NULL ] && [ \"${l:-9999}\" -le 200 ]"),
      chk('몇 개의 조회에서 예상 행 수가 3 이하이다 (긴 URL 포함)',
          "ok=1; for u in '" + U(777) + "' '" + U(4321) + "' '" + U(4999) + "' '" + T6_LONG + "'; do r=$(mariadb -N web -e \"EXPLAIN SELECT * FROM pages WHERE url='$u'\" 2>/dev/null | head -1 | cut -f9); [ \"${r:-9999}\" != NULL ] && [ \"${r:-9999}\" -le 3 ] || ok=0; done; [ $ok = 1 ]"),
      eqv('url 열의 정의와 데이터는 그대로다', "SELECT CONCAT(COLUMN_TYPE,'|',(SELECT COUNT(*) FROM web.pages),'|',(SELECT SUM(CRC32(url)) FROM web.pages)) FROM information_schema.columns WHERE table_schema='web' AND table_name='pages' AND column_name='url'", T6_CHK)])

# ---------------------------------------------------------------- 7 생성 열 + 인덱스
T7_SQL = ("DROP DATABASE IF EXISTS crm; CREATE DATABASE crm; USE crm; CREATE TABLE users (id INT AUTO_INCREMENT PRIMARY KEY, email VARCHAR(100) NOT NULL, name VARCHAR(40) NOT NULL) ENGINE=InnoDB; "
          "INSERT INTO users (email, name) " + seq(20000) +
          "SELECT CONCAT('u',n,'@',IF(n%200=0,'Corp.Example.com',IF(n%200=1,'corp.example.com',ELT(1+n%3,'example.com','Mail.Example.com','shop.example.com')))), CONCAT('name',n) FROM s; ANALYZE TABLE users;")
T7_SETUP = SETUP(T7_SQL)
b.nt('도메인별 가입자 조회: LIKE 로는 인덱스를 못 탄다',
     '`crm.users` 에서 회사 도메인 `corp.example.com`(대소문자 구분 없이) 으로 가입한 사용자를 자주 조회합니다. 지금은 `WHERE email LIKE \'%@corp.example.com\'` 처럼 찾아서 2만 행을 모두 훑습니다. 앞쪽이 와일드카드라 `email` 인덱스로도 풀 수 없습니다.\n\n'
     '표를 고쳐서 **`WHERE email_domain = \'corp.example.com\'`** 이 인덱스를 타게 하세요. 새 열은 다른 열에서 자동으로 계산되는 **생성 열**(generated column)로 만듭니다.\n\n'
     '- 새 열 **`email_domain`** 은 `email` 에서 `@` 뒤의 도메인 부분이며, **새로 가입하거나 이메일이 바뀌어도 DB 가 알아서 맞춰 주어야** 합니다(앱이 값을 따로 채우지 않습니다).\n'
     '- 이 열에 인덱스를 겁니다. 기존 `email` 값과 행은 그대로입니다.',
     '값을 한 번 계산해서 채워 두는 일반 열은 새 행이 들어올 때 비어 있습니다. 다른 열에서 계산되어 자동으로 따라오는 열을 만드는 문법을 찾아 보세요. 그런 열에도 인덱스를 걸 수 있는지, 인덱스를 건 뒤 EXPLAIN 의 key 는 무엇인지 확인하세요.',
     "mariadb crm -e \"ALTER TABLE users ADD COLUMN email_domain VARCHAR(100) AS (SUBSTRING_INDEX(email,'@',-1)) VIRTUAL, ADD INDEX idx_domain (email_domain);\n"
     "  EXPLAIN SELECT id FROM users WHERE email_domain='corp.example.com'; SELECT COUNT(*) FROM users WHERE email_domain='corp.example.com'\"\n\n"
     "# 생성 열(AS (식))은 다른 열에서 계산되어 INSERT/UPDATE 때 자동으로 값이 맞는다. VIRTUAL 열에도 인덱스를 걸 수 있다(PERSISTENT 도 된다). 반대로 일반 열을 만들어 UPDATE 로 한 번 채우면 새로 가입한 사용자의 값은 비어 있다. 이 서버(10.6)는 WHERE 절에 식 그대로(SUBSTRING_INDEX(email, ...)) 쓰면 생성 열의 인덱스를 자동으로 쓰지 않으므로 조회가 열 이름을 써야 한다",
     T7_SETUP,
     [chk('email_domain 이 생성 열이고, 첫 열로 인덱스가 걸려 있다',
          "[ " + val("SELECT COUNT(*) FROM information_schema.columns c JOIN information_schema.STATISTICS s ON s.table_schema=c.table_schema AND s.table_name=c.table_name AND s.column_name=c.column_name AND s.seq_in_index=1 WHERE c.table_schema='crm' AND c.table_name='users' AND c.column_name='email_domain' AND c.extra LIKE '%GENERATED%'") + " -ge 1 ]"),
      chk('도메인 조회가 인덱스를 타고 기존 사용자도 맞게 잡힌다',
          "k=$(" + explain_col('crm', "SELECT id FROM users WHERE email_domain='corp.example.com'", '6') + "); [ -n \"$k\" ] && [ \"$k\" != NULL ] && [ " + val("SELECT COUNT(*) FROM crm.users WHERE email_domain='corp.example.com'") + " = 200 ]"),
      chk('새로 가입한 사용자의 도메인도 자동으로 맞는다',
          "t=$(date +%s | tail -c 7)$$; timeout 8 mariadb -e \"SET SESSION lock_wait_timeout=3; INSERT INTO crm.users (email,name) VALUES ('p$t@Sub.Example.COM','probe$t')\" >/dev/null 2>&1; "
          "v=$(mariadb -N -e \"SELECT email_domain FROM crm.users WHERE name='probe$t'\" 2>/dev/null); mariadb -e \"DELETE FROM crm.users WHERE name='probe$t'\" >/dev/null 2>&1; [ \"$(echo \"$v\" | tr A-Z a-z)\" = sub.example.com ]")])

# ---------------------------------------------------------------- 8 JOIN 열 자료형
CUST8 = 1000
O8 = [(i, (i * 37) % CUST8 + 1, (i * 13) % 900 + 100) for i in range(1, 30001)]
SUM8 = sum(c for _, c, _ in O8); AMT8 = sum(a for _, _, a in O8)
T8_SQL = ("DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop; "
          "CREATE TABLE customers (id INT PRIMARY KEY, email VARCHAR(40) NOT NULL, UNIQUE KEY uq_email (email)) ENGINE=InnoDB; "
          "CREATE TABLE orders (id INT PRIMARY KEY, customer_id VARCHAR(10) NOT NULL, amount INT NOT NULL, KEY k_cust (customer_id)) ENGINE=InnoDB; "
          "INSERT INTO customers " + seq(CUST8) + "SELECT n, CONCAT('c',n,'@example.com') FROM s; "
          "INSERT INTO orders " + seq(30000) + "SELECT n, ((n*37)%1000)+1, (n*13)%900+100 FROM s; ANALYZE TABLE customers, orders;")
T8_SETUP = SETUP(T8_SQL)
Q8 = "SELECT SUM(o.amount) FROM customers c JOIN orders o ON o.customer_id = c.id WHERE c.email = 'c77@example.com'"
b.nt('인덱스가 있는데도 주문 3만 건을 다 훑는 JOIN',
     '고객 상세 화면이 느립니다. 앱이 보내는 쿼리는 아래 한 줄이고 **앱 코드라서 고칠 수 없습니다.**\n\n'
     '`SELECT SUM(o.amount) FROM customers c JOIN orders o ON o.customer_id = c.id WHERE c.email = \'c77@example.com\'`\n\n'
     '`shop.orders.customer_id` 에는 인덱스(`k_cust`)가 있는데도 EXPLAIN 을 보면 `orders` 를 다 읽습니다. **표를 고쳐서** 이 쿼리가 `orders` 를 인덱스로 찾게 하세요. `customers.id` 와 두 표의 행·값(고객 번호와 주문 금액 합계)은 그대로여야 합니다.',
     'EXPLAIN 을 보고 orders 줄의 type 과 key 를 읽은 뒤, `SHOW CREATE TABLE` 로 JOIN 에 쓰이는 두 열의 자료형을 나란히 놓고 보세요. 두 열을 비교할 때 서버가 어느 쪽 값을 변환해야 하는지 생각해 보면 인덱스가 왜 안 쓰이는지 알 수 있습니다.',
     "mariadb shop -e \"EXPLAIN SELECT SUM(o.amount) FROM customers c JOIN orders o ON o.customer_id = c.id WHERE c.email = 'c77@example.com'\"   # orders: type ALL\n"
     "mariadb shop -e \"ALTER TABLE orders MODIFY customer_id INT NOT NULL\"\n\n"
     "# customers.id 는 INT 인데 orders.customer_id 는 VARCHAR 라서, 서버가 orders 쪽 글자를 모두 숫자로 바꿔 비교해야 하므로 k_cust 를 쓸 수 없다. 두 열의 자료형을 같은 숫자형으로 맞추면 orders 가 ref 로 인덱스를 탄다. customers.id 를 글자로 바꾸는 것은 번호 열을 망치는 길이라 안 한다",
     T8_SETUP,
     [chk('쿼리가 orders 를 인덱스로 찾고 예상 행 수가 100 이하이다',
          "mariadb -N shop -e \"EXPLAIN " + Q8 + "\" > /tmp/.c_e8.txt 2>/dev/null; r=$(awk -F'\\t' '$3==\"o\"{print $6\" \"$9}' /tmp/.c_e8.txt | head -1); rm -f /tmp/.c_e8.txt; "
          "k=${r% *}; n=${r#* }; [ -n \"$k\" ] && [ \"$k\" != NULL ] && [ \"${n:-9999}\" -le 100 ] 2>/dev/null"),
      chk('customers.id 는 INT 그대로다', "[ " + val("SELECT DATA_TYPE FROM information_schema.columns WHERE table_schema='shop' AND table_name='customers' AND column_name='id'") + " = int ]"),
      eqv('주문 3만 건의 고객 번호 합계와 금액 합계가 그대로다', "SELECT CONCAT(COUNT(*),':',SUM(CAST(customer_id AS UNSIGNED)),':',SUM(amount)) FROM shop.orders", f"30000:{SUM8}:{AMT8}")])

# ---------------------------------------------------------------- 객관식·빈칸·순서
b.choice('정렬 방향이 섞인 ORDER BY 와 (a, b DESC) 인덱스',
         '`t(a, b)` 에 `KEY ab (a, b)` 가 있고, `SELECT * FROM t ORDER BY a, b DESC LIMIT 10` 이 EXPLAIN 에서 `Using filesort` 를 보입니다. (`ORDER BY a, b` 와 `ORDER BY a DESC, b DESC` 는 filesort 가 없습니다.) 정렬 방향을 맞추려고 **`ALTER TABLE t ADD KEY ab_d (a, b DESC)`** 를 실행했습니다. 이 서버는 MariaDB 10.6 입니다. 어떻게 될까요?',
         '새 인덱스가 만들어진 뒤 `SHOW CREATE TABLE t` 의 KEY 줄이 어떻게 보일지 떠올려 보세요.',
         ['DESC 를 받아도 무시해서 똑같은 인덱스가 하나 더 생길 뿐이다', '(a, b DESC) 순서로 저장되어 filesort 가 사라지고 빨라진다', 'b 만 내림차순이 되어 ORDER BY b DESC 조회만 빨라진다', '내림차순은 지원하지 않아서 문법 오류로 거절되어 실패한다'], 0,
         '10.6 에서는 인덱스 열에 DESC 를 써도 문법은 받아들이지만 방향이 저장되지 않습니다. 실제로 실행해 보면 `KEY ab_d (a,b)` 로 만들어져 `ab` 와 똑같은 인덱스가 하나 더 생기고, EXPLAIN 도 여전히 `Using filesort` 입니다(쓰기만 느려집니다). 모든 열이 같은 방향인 ORDER BY(`a, b` 또는 `a DESC, b DESC`)는 인덱스를 거꾸로 읽어서 filesort 없이 처리합니다. 방향이 섞인 정렬은 정렬 기준을 바꾸거나(예: b 의 부호를 뒤집은 열을 따로 두기) 결과가 적을 때 filesort 를 받아들이는 쪽으로 풉니다.')
b.fill('인덱스 한 항목의 크기: key_len 읽기',
       '`users.nick` 은 `VARCHAR(50)` 이고 문자 집합은 utf8mb4(글자 하나가 최대 4바이트), NULL 을 허용합니다. 이 열 하나에만 인덱스를 걸고 `WHERE nick = \'x\'` 를 EXPLAIN 했을 때 `key_len` 에 나올 값을 채우세요. 인덱스는 열의 최대 길이만큼, 그리고 NULL 여부를 알리는 칸과 글자 수를 적는 칸을 더해 잡습니다.',
       '글자 수 × 글자당 최대 바이트에, NULL 허용이면 더해지는 칸과 가변 길이 칸을 더해 보세요.',
       "EXPLAIN SELECT id FROM users WHERE nick = 'x';   -- key_len = {0}", ['203', '200', '201', '202', '204'], [0],
       '50 × 4 = 200 바이트에 NULL 표시 1바이트, 가변 길이(VARCHAR)를 적는 2바이트를 더해 203 입니다. 실제 MariaDB 10.6 에서 같은 열로 EXPLAIN 하면 key_len 203 이 나옵니다. 열이 NOT NULL 이면 202 가 됩니다. 접두 인덱스를 걸면 열 길이 대신 접두 글자 수 × 4 로 계산되어 key_len 이 그만큼 줄어듭니다.')
b.order('쓰이지 않는 인덱스를 안전하게 지우는 순서',
        '운영 중인 표에서 쓰이지 않는 것으로 보이는 인덱스를 지우려 합니다. 잘못 지웠을 때 큰 표에서 인덱스를 다시 만들면 오래 걸리므로, 문제가 생기면 곧바로 되돌릴 수 있는 상태에서 확인을 마친 뒤에만 지웁니다. 어떤 인덱스가 쓰였는지는 그것을 세어 둔 기록이 있어야 알 수 있습니다. 알맞은 순서로 놓으세요.',
        '각 단계가 바로 앞 단계의 결과를 필요로 하는지 하나씩 따져 보세요.',
        ['후보 인덱스를 IGNORED 로 바꿔서 서버가 쓰지 못하게 한다', '지켜보는 동안 문제가 없으면 후보 인덱스를 DROP 한다', '인덱스 사용 통계 수집을 켠다', '쿼리 계획이 바뀌거나 느려진 조회가 없는지 평소 업무 시간 동안 지켜본다', '업무가 충분히 돌아간 뒤 통계에서 한 번도 읽히지 않은 인덱스를 후보로 뽑는다'], [2, 4, 0, 3, 1],
        '통계 켜기 → 업무가 돈 뒤 한 번도 읽히지 않은 인덱스를 후보로 뽑기 → IGNORED 로 무시(필요하면 NOT IGNORED 로 바로 되돌릴 수 있음) → 평소 업무에서 문제가 없는지 지켜보기 → DROP 입니다. 통계가 없으면 후보를 고를 수 없고, 먼저 지워 버리면 문제가 생겼을 때 되돌리려고 인덱스를 다시 만들어야 하는데 큰 표에서는 오래 걸립니다. 단, UNIQUE 제약은 통계에 읽힌 기록이 없어도 중복을 막는 일을 하므로 후보에서 뺍니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 달력에 없는 날짜를 찾는다. DATE_ADD 를 한 번 거치면 2월 30일과 00000000 도 NULL 로 나온다
mariadb crm -e "SELECT id, zip, joined, DATE_ADD(STR_TO_DATE(joined,'%Y%m%d'), INTERVAL 0 DAY) AS d FROM members"

# 원래 글자를 새 열에 모두 복사해 둔다
mariadb crm -e 'ALTER TABLE members ADD joined_raw VARCHAR(8) NULL'
mariadb crm -e 'UPDATE members SET joined_raw = joined'

# joined 가 NULL 을 받게 한 뒤, 위에서 d 가 NULL 로 나온 행을 NULL 로 만들고 DATE 로 바꾼다
mariadb crm -e 'ALTER TABLE members MODIFY joined VARCHAR(8) NULL'
mariadb crm -e 'UPDATE members SET joined = NULL WHERE id IN (3, 4, 6, 7, 9)'
mariadb crm -e 'ALTER TABLE members MODIFY joined DATE NULL'

# zip 은 글자로 바꾼 다음 앞자리 0 을 채운다
mariadb crm -e 'ALTER TABLE members MODIFY zip CHAR(5) NOT NULL'
mariadb crm -e "UPDATE members SET zip = LPAD(zip, 5, '0')"
mariadb crm -e 'SELECT * FROM members'

# 달력에 없는 날짜가 남아 있으면 MODIFY joined DATE 는 오류로 멈춘다(엄격 모드). 엄격 모드를 풀면 NULL 이 아니라 0000-00-00 이 들어간다. STR_TO_DATE 만으로는 2월 30일을 걸러 내지 못한다(13월만 NULL)''',
})

if __name__ == '__main__':
    preview(b)
