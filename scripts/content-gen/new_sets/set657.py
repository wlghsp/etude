import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 657: SQL 1 (조회) 실습 - 쇼핑몰 조회 쿼리의 함정 (단원 30 "SQL 1 · 조회")
# 비교한 기존 세트(데이터베이스 터미널 전체):
#  - 126(구경하기: SHOW·LIMIT·별명·-N), 366(WHERE·ORDER BY·LIMIT·BETWEEN·집계·GROUP BY·HAVING·JOIN 손연습),
#    509(IFNULL·COALESCE 함수 자체 소개·날짜 포맷), 522(NOT EXISTS·NULL 섞인 NOT IN 서브쿼리), 506(OFFSET 페이징을 키셋으로 바꾸기: 성능),
#    560(collation 확인과 BINARY 비교 연습 1문제), 505(함수를 씌우면 인덱스를 못 탄다: EXPLAIN)
# 이 세트의 새 각도: 모두 "쿼리 SQL 을 파일로 저장 -> 채점이 그 SQL 을 직접 실행해 정답 쿼리 결과와 비교, 그리고 새 행을 끼워 넣고 다시 비교(하드코딩 방지)".
#  1 NULL 함정: <> 가 NULL 행을 빼는 것을 '고치는' 쿼리 (366 은 단순 WHERE, 509 는 함수 소개일 뿐 사고 재현 없음)
#  2 정산액 계산에서 NULL 이 값 전체를 NULL 로 만드는 것을 COALESCE 로 막기 (509 는 값 하나를 바꿔 보이기만)
#  3 안정적인 페이지 나누기: ORDER BY 동점 + LIMIT/OFFSET 의 타이브레이커 (506 은 성능, 여기는 정확성)
#  4 LIKE 에서 글자 그대로의 % 찾기 (366·369 는 접두 패턴만)
#  5 날짜 범위: BETWEEN 이 월말 하루를 빼먹는 DATETIME 함정과 반열린 구간
#  6 대소문자만 다른 철자가 몇 가지인지 세기: GROUP BY·COUNT DISTINCT 도 _ci 에서 한 묶음이 되는 것 (560 은 WHERE 한 건 비교)
#  7 COUNT(*) / COUNT(DISTINCT) / COUNT(col) 의 차이를 한 쿼리에서 (366 은 COUNT·SUM 기본)
#  8 NULL 이 정렬에서 맨 앞에 오는 문제: 접속 기록 없는 사람을 뒤로 보내기
DB_CHARSET = "CREATE DATABASE shop CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci"
CUST = [
 (1, 'Kim', 'kim1@example.com', 'Seoul', '2026-11-20 09:00:00'), (2, 'KIM', None, 'Busan', '2026-10-02 10:00:00'),
 (3, 'kim', 'kim3@example.com', 'Seoul', None), (4, 'Lee', 'lee@example.com', 'Seoul', '2026-09-15 08:30:00'),
 (5, 'Park', 'park@example.com', None, '2026-11-01 12:00:00'), (6, 'Choi', None, 'Daegu', None),
 (7, 'Jung', 'jung@example.com', 'Busan', '2026-08-30 18:00:00'), (8, 'Kang', 'kang@example.com', 'Seoul', '2026-11-23 07:45:00'),
 (9, 'Yoon', 'yoon@example.com', 'Incheon', '2026-07-04 22:10:00'), (10, 'Han', None, 'Daegu', None),
 (11, 'Lim', 'lim@example.com', 'Seoul', '2026-10-21 13:00:00'), (12, 'Song', 'song@example.com', None, '2026-11-10 16:20:00'),
 (13, 'Kim', 'kim13@example.com', 'Daegu', None), (14, 'LEE', None, 'Busan', None)]
# (id, customer, status, coupon, amount, discount, created_at, memo)
ORD = [
 (1, 1, 'paid', 'WELCOME', 30000, 3000, '2026-10-31 23:59:59', '10% 할인 쿠폰 적용'), (2, 2, 'paid', None, 12000, None, '2026-11-01 00:00:00', None),
 (3, 3, 'canceled', None, 8000, None, '2026-11-02 10:00:00', '단순 변심'), (4, 4, 'paid', 'WELCOME', 45000, 5000, '2026-11-03 09:30:00', 'SKU_A1 재입고분'),
 (5, 4, 'pending', None, 21000, None, '2026-11-05 14:00:00', '100개 묶음'), (6, 5, None, None, 9900, None, '2026-11-08 11:11:11', '결제 상태 미확인'),
 (7, 6, 'paid', None, 15000, 1500, '2026-11-10 08:00:00', None), (8, 7, 'canceled', 'VIP10', 50000, 5000, '2026-11-12 19:00:00', '50% 이벤트 오류'),
 (9, 8, 'paid', None, 27000, None, '2026-11-15 12:00:00', '선물 포장'), (10, 8, 'paid', 'VIP10', 62000, 6200, '2026-11-18 12:00:00', None),
 (11, 9, None, None, 7700, None, '2026-11-20 15:30:00', None), (12, 11, 'pending', None, 18000, None, '2026-11-22 09:00:00', 'SKU_B2'),
 (13, 1, 'paid', None, 33000, None, '2026-11-25 10:10:10', None), (14, 12, 'canceled', None, 4500, None, '2026-11-25 10:10:10', '재고 부족'),
 (15, 2, 'paid', 'WELCOME', 25000, 2500, '2026-11-25 10:10:10', None), (16, 5, 'paid', None, 11000, None, '2026-11-26 16:45:00', None),
 (17, 7, 'pending', None, 39000, None, '2026-11-27 13:20:00', '10 개 이상'), (18, 11, 'paid', None, 52000, None, '2026-11-28 18:05:00', None),
 (19, 3, 'paid', 'VIP10', 70000, 7000, '2026-11-29 20:00:00', '20% 할인'), (20, 10, None, None, 6000, None, '2026-11-30 12:30:00', None),
 (21, 1, 'paid', None, 41000, None, '2026-11-30 17:45:00', None), (22, None, 'paid', None, 9000, None, '2026-11-30 23:59:59', '비회원 주문'),
 (23, 6, 'paid', None, 13000, None, '2026-12-01 00:00:00', None), (24, 8, 'pending', None, 28000, None, '2026-12-02 09:00:00', 'SKU_C3'),
 (25, 4, 'paid', 'WELCOME', 19000, 1900, '2026-12-03 11:00:00', None), (26, 9, 'canceled', None, 36000, None, '2026-11-22 09:00:00', None)]
def sqlv(r): return '(' + ','.join('NULL' if v is None else (str(v) if isinstance(v, int) else "'" + v + "'") for v in r) + ')'
SHOPSQL = ("DROP DATABASE IF EXISTS shop; " + DB_CHARSET + "; USE shop; "
 "DROP USER IF EXISTS 'chkro'@'localhost'; CREATE USER 'chkro'@'localhost'; GRANT SELECT ON shop.* TO 'chkro'@'localhost'; "
 "CREATE TABLE customers (id INT PRIMARY KEY, name VARCHAR(20) NOT NULL, email VARCHAR(40), city VARCHAR(20), last_login DATETIME) ENGINE=InnoDB; "
 "CREATE TABLE orders (id INT PRIMARY KEY, customer_id INT, status VARCHAR(10), coupon VARCHAR(20), amount INT NOT NULL, discount INT, created_at DATETIME NOT NULL, memo VARCHAR(60)) ENGINE=InnoDB; "
 "INSERT INTO customers VALUES " + ','.join(sqlv(r) for r in CUST) + "; INSERT INTO orders VALUES " + ','.join(sqlv(r) for r in ORD) + ";")
def put(path, text): return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"
SETUP = DBUP + "; " + put('/tmp/.shop_setup.sql', SHOPSQL) + "; mariadb < /tmp/.shop_setup.sql; " + CLEAN
RESET = "DELETE FROM orders WHERE id>=9000; DELETE FROM customers WHERE id>=9000;"

def same(label, qf, ref, extra=None, srt=None):
    """저장한 SQL(qf)의 결과가 정답 쿼리(ref)의 결과와 같은지. extra 가 있으면 새 행을 끼워 넣고 다시 비교한 뒤 되돌린다."""
    # 정답 쿼리를 학습자 SQL 보다 먼저 실행하고, 학습자 SQL 은 SELECT 권한만 있는 계정(chkro)으로 실행한다 (데이터를 바꾸는 꼼수 방지)
    pre = put('/tmp/chk_ref.sql', ref) + '; rm -f /tmp/chk_a.out /tmp/chk_b.out; '
    run = f"mariadb -N shop < /tmp/chk_ref.sql > /tmp/chk_b.out; if grep -Eiq '^[[:space:]]*([\\][!.]|(system|source)([^a-z0-9_]|$))' {qf}; then : > /tmp/chk_a.out; else mariadb --binary-mode -uchkro -N shop < {qf} > /tmp/chk_a.out 2>/dev/null; fi; "
    if srt: run += "sort /tmp/chk_a.out -o /tmp/chk_a.out; sort /tmp/chk_b.out -o /tmp/chk_b.out; "
    cmpc = "[ -s /tmp/chk_b.out ] && cmp -s /tmp/chk_a.out /tmp/chk_b.out"
    if extra is None:
        return chk(label, pre + run + cmpc)
    return chk(label, pre + put('/tmp/chk_extra.sql', extra) + "; mariadb shop < /tmp/chk_extra.sql; " + run + cmpc + f"; r=$?; mariadb shop -e '{RESET}'; [ $r = 0 ]")

b = SetBuilder(657, 'SQL 조회 실습: NULL 함정, 안정적인 페이지 나누기, LIKE·날짜 범위·대소문자',
               '쇼핑몰 주문 데이터에서 백엔드 개발자가 실제로 쓰는 조회 쿼리를 직접 작성합니다. <> 가 NULL 행을 빼먹는 문제와 COALESCE, ORDER BY 동점과 LIMIT/OFFSET 페이지 나누기, 글자 그대로의 % 찾기, BETWEEN 이 월말을 놓치는 DATETIME 함정, 대소문자를 무시하는 기본 collation, COUNT 세 가지의 차이, 정렬에서 NULL 을 뒤로 보내기까지 다룹니다. 쿼리는 파일로 저장하고, 채점은 그 쿼리를 직접 실행해 정답과 비교합니다. 데이터가 바뀌어도 맞는 쿼리인지도 확인합니다.',
               'linux-db', '데이터베이스', 30, 545, '🔍',
               [{"title": "NULL 값", "url": "https://mariadb.com/kb/en/null-values/"}, {"title": "LIKE", "url": "https://mariadb.com/kb/en/like/"}, {"title": "LIMIT", "url": "https://mariadb.com/kb/en/limit/"}], 1)
COMMON = '\n\n`shop` 데이터베이스에 `customers`, `orders` 표가 있습니다. (`DESCRIBE orders;` 로 열을 보세요.) SQL 을 파일로 저장하면, 채점이 `mariadb -N shop < 파일` 로 직접 실행해 정답 쿼리의 결과와 비교합니다. 정답 숫자를 손으로 적은 파일은 데이터가 바뀌면 틀립니다.'
# 1
b.nt('취소가 아닌 주문 목록: NULL 이 사라진다',
     '운영팀이 "취소되지 않은 주문"의 id 를 뽑아 달라고 했습니다. `status <> \'canceled\'` 로 쓰면 어딘가 이상합니다. `status` 가 비어 있는(NULL, 결제 상태 미확인) 주문이 결과에서 빠지기 때문입니다. 운영팀은 상태 미확인 주문도 **취소가 아니므로 포함**하길 원합니다.\n\n취소가 아닌 모든 주문의 `id` 만 뽑는 SQL 을 `/tmp/q1.sql` 에 저장하세요. (한 줄에 id 하나, 순서는 상관없음)' + COMMON,
     'NULL 과 하는 비교(`=`, `<>`)는 참도 거짓도 아닌 "모름"이 되어 WHERE 가 걸러냅니다. NULL 인지는 따로 물어야 합니다. 먼저 `SELECT status, COUNT(*) FROM orders GROUP BY status` 로 어떤 값이 있는지 보세요.',
     "cat > /tmp/q1.sql <<'EOF'\nSELECT id FROM orders WHERE status <> 'canceled' OR status IS NULL;\nEOF\nmariadb -N shop < /tmp/q1.sql\n\n# NOT (status <=> 'canceled') 도 같은 결과(<=> 는 NULL 도 비교하는 같음 연산자). NULL <> 'canceled' 는 참이 아니라 NULL 이라 행이 빠진다",
     SETUP, [chk('SQL 파일이 있다', '[ -s /tmp/q1.sql ]'),
             same('실행 결과가 정답 쿼리와 같다', '/tmp/q1.sql', "SELECT id FROM orders WHERE NOT (status <=> 'canceled')", srt=True),
             same('새 주문(상태 NULL)이 생겨도 같다', '/tmp/q1.sql', "SELECT id FROM orders WHERE NOT (status <=> 'canceled')",
                  extra="INSERT INTO orders VALUES (9001,1,NULL,NULL,5000,NULL,'2026-12-10 10:00:00',NULL),(9002,1,'canceled',NULL,5000,NULL,'2026-12-10 10:00:00',NULL),(9003,1,'pending',NULL,5000,NULL,'2026-12-10 10:00:00',NULL);", srt=True)])
# 2
b.nt('실제 결제액 계산: NULL 이 값을 통째로 지운다',
     '정산팀은 결제 완료(`paid`) 주문마다 **실제 결제액 = `amount` - `discount`** 를 보고 싶어 합니다. `discount` 는 쿠폰을 쓰지 않은 주문이면 NULL 입니다. 그냥 빼면 쿠폰 없는 주문의 결제액이 통째로 NULL 로 나옵니다.\n\n쿠폰이 없는 주문은 할인 0원으로 보고, 결제 완료 주문의 **`id` 와 실제 결제액**을 `id` 오름차순으로 뽑는 SQL 을 `/tmp/q2.sql` 에 저장하세요. (열 두 개)' + COMMON,
     'NULL 이 끼면 계산 결과도 NULL 입니다. NULL 을 다른 값으로 바꿔 주는 함수로 `discount` 를 감싸 보세요. 먼저 `SELECT id, amount - discount FROM orders` 를 실행해 NULL 이 나오는 것부터 확인해 보세요.',
     "cat > /tmp/q2.sql <<'EOF'\nSELECT id, amount - COALESCE(discount, 0) AS net FROM orders WHERE status = 'paid' ORDER BY id;\nEOF\nmariadb -N shop < /tmp/q2.sql\n\n# IFNULL(discount, 0) 도 같다. 합계 SUM 은 NULL 을 건너뛰지만, 행 안의 뺄셈·덧셈은 NULL 이 하나만 끼어도 NULL 이다",
     SETUP, [chk('SQL 파일이 있다', '[ -s /tmp/q2.sql ]'),
             same('실행 결과가 정답 쿼리와 같다', '/tmp/q2.sql', "SELECT id, amount - IFNULL(discount,0) FROM orders WHERE status='paid' ORDER BY id"),
             same('새 주문(할인 NULL)이 생겨도 같다', '/tmp/q2.sql', "SELECT id, amount - IFNULL(discount,0) FROM orders WHERE status='paid' ORDER BY id",
                  extra="INSERT INTO orders VALUES (9001,1,'paid',NULL,8800,NULL,'2026-12-10 10:00:00',NULL),(9002,1,'paid','VIP10',9900,900,'2026-12-10 10:00:00',NULL),(9003,1,'pending',NULL,1000,NULL,'2026-12-10 10:00:00',NULL);")])
# 3
b.nt('주문 목록 3페이지: 동점일 때 순서가 흔들린다',
     '관리자 화면은 주문을 **최신순**(`created_at` 내림차순)으로 한 페이지에 5건씩 보여 줍니다. 그런데 `created_at` 이 같은 주문이 여러 건 있습니다. 동점끼리는 DB 가 아무 순서로 줄 수 있어서, 페이지를 넘길 때 같은 주문이 두 페이지에 나오거나 어떤 주문이 빠질 수 있습니다.\n\n동점이면 **`id` 가 큰 주문이 먼저** 오게 순서를 완전히 고정해, **3페이지**(11~15번째)의 주문 `id` 만 순서대로 뽑는 SQL 을 `/tmp/q3.sql` 에 저장하세요.' + COMMON,
     '정렬 기준을 하나 더 붙여 동점을 깨세요(기준은 쉼표로 이어 씁니다). 3페이지는 앞의 10건을 건너뛴 5건입니다. `OFFSET` 이나 `LIMIT 건너뛸수, 개수` 를 씁니다.',
     "cat > /tmp/q3.sql <<'EOF'\nSELECT id FROM orders ORDER BY created_at DESC, id DESC LIMIT 5 OFFSET 10;\nEOF\nmariadb -N shop < /tmp/q3.sql\n\n# LIMIT 10, 5 와 같다. 정렬 키가 유일하지 않으면 동점 행의 순서는 보장되지 않으므로, 마지막에 기본키 같은 유일한 열을 붙여 순서를 고정한다",
     SETUP, [chk('SQL 파일이 있다', '[ -s /tmp/q3.sql ]'),
             same('실행 결과(순서까지)가 정답과 같다', '/tmp/q3.sql', "SELECT id FROM orders ORDER BY created_at DESC, id DESC LIMIT 5 OFFSET 10"),
             same('새 주문이 들어와 목록이 밀려도 같다', '/tmp/q3.sql', "SELECT id FROM orders ORDER BY created_at DESC, id DESC LIMIT 5 OFFSET 10",
                  extra="INSERT INTO orders VALUES (9001,1,'paid',NULL,1000,NULL,'2026-12-03 11:00:00',NULL),(9002,1,'paid',NULL,1000,NULL,'2026-12-20 00:00:00',NULL),(9003,1,'paid',NULL,1000,NULL,'2026-01-01 00:00:00',NULL);")])
# 4
b.nt('메모에 % 가 들어간 주문: LIKE 의 와일드카드',
     '메모(`memo`)에 **글자 % 가 실제로 들어 있는** 주문(예: 할인율을 적은 메모)을 찾아 `id` 를 뽑으려 합니다. 그런데 `LIKE \'%%%\'` 처럼 쓰면 % 가 와일드카드로 해석되어 메모가 있는 주문이 전부 나옵니다.\n\n메모에 글자 % 가 들어 있는 주문의 `id` 를 뽑는 SQL 을 `/tmp/q4.sql` 에 저장하세요. (순서는 상관없음)' + COMMON,
     'LIKE 에서 %·_ 는 특별한 글자입니다. 앞에 이스케이프 문자를 붙여 "그냥 글자"로 만들거나, LIKE 를 쓰지 않고 문자열 안에서 위치를 찾는 함수를 써도 됩니다.',
     "cat > /tmp/q4.sql <<'EOF'\nSELECT id FROM orders WHERE memo LIKE '%\\%%';\nEOF\nmariadb -N shop < /tmp/q4.sql\n\n# '\\%' 는 글자 % 자체. INSTR(memo, '%') > 0 도 같은 결과다. 비슷하게 _ 는 한 글자 와일드카드라 글자 _ 는 '\\_' 로 쓴다",
     SETUP, [chk('SQL 파일이 있다', '[ -s /tmp/q4.sql ]'),
             same('실행 결과가 정답 쿼리와 같다', '/tmp/q4.sql', "SELECT id FROM orders WHERE INSTR(memo,'%')>0", srt=True),
             same('새 메모가 생겨도 같다', '/tmp/q4.sql', "SELECT id FROM orders WHERE INSTR(memo,'%')>0",
                  extra="INSERT INTO orders VALUES (9001,1,'paid',NULL,1000,NULL,'2026-12-10 10:00:00','5% 적립'),(9002,1,'paid',NULL,1000,NULL,'2026-12-10 10:00:00','5개 입고'),(9003,1,'paid',NULL,1000,NULL,'2026-12-10 10:00:00','100%');", srt=True)])
# 5
b.nt('11월 매출: BETWEEN 이 월말을 놓친다',
     '2026년 11월 주문(취소 포함 전부)의 **건수와 `amount` 합계**를 뽑으려 합니다. 누군가 `created_at BETWEEN \'2026-11-01\' AND \'2026-11-30\'` 으로 썼더니 11월 30일 오후 주문이 빠졌습니다. (날짜만 쓰면 시각은 00:00:00 으로 해석됩니다)\n\n11월 1일 0시 0분 0초부터 11월 30일 23시 59분 59초까지 **모든 주문**의 건수와 합계를 한 줄(열 두 개)로 뽑는 SQL 을 `/tmp/q5.sql` 에 저장하세요. 12월 1일 0시 정각 주문은 11월이 아닙니다.' + COMMON,
     '"시작 이상, 다음 달 1일 미만"으로 구간을 잡으면 마지막 순간이 어떻게 기록돼 있든 안전합니다. 끝을 `<=` 로 잡으면 12월 1일 0시 행이 들어갑니다.',
     "cat > /tmp/q5.sql <<'EOF'\nSELECT COUNT(*), SUM(amount) FROM orders WHERE created_at >= '2026-11-01' AND created_at < '2026-12-01';\nEOF\nmariadb -N shop < /tmp/q5.sql\n\n# 반열린 구간 [시작, 다음 시작). 끝을 '11-30 23:59:59' 로 잡으면 23:59:59.5 같은 시각이 빠지고, BETWEEN 은 양 끝을 모두 포함해 다음 달 0시 정각을 잘못 넣기 쉽다",
     SETUP, [chk('SQL 파일이 있다', '[ -s /tmp/q5.sql ]'),
             same('실행 결과가 정답 쿼리와 같다', '/tmp/q5.sql', "SELECT COUNT(*), SUM(amount) FROM orders WHERE created_at >= '2026-11-01' AND created_at < '2026-12-01'"),
             same('경계의 새 주문이 생겨도 같다', '/tmp/q5.sql', "SELECT COUNT(*), SUM(amount) FROM orders WHERE created_at >= '2026-11-01' AND created_at < '2026-12-01'",
                  extra="INSERT INTO orders VALUES (9001,1,'paid',NULL,777,NULL,'2026-11-30 23:59:59',NULL),(9002,1,'paid',NULL,888,NULL,'2026-12-01 00:00:00',NULL),(9003,1,'paid',NULL,555,NULL,'2026-11-01 00:00:00',NULL),(9004,1,'paid',NULL,444,NULL,'2026-10-31 23:59:59',NULL),(9005,1,'paid',NULL,333,NULL,'2025-11-15 10:00:00',NULL);")])
# 6
REF6 = "SELECT LOWER(name), COUNT(DISTINCT name COLLATE utf8mb4_bin) FROM customers GROUP BY LOWER(name) HAVING COUNT(DISTINCT name COLLATE utf8mb4_bin) > 1 ORDER BY 1"
b.nt('대소문자만 다른 이름: 철자가 몇 가지일까',
     '`customers` 에는 `Kim`, `KIM`, `kim` 처럼 대소문자만 다른 이름이 섞여 있습니다. 이 데이터베이스의 기본 collation(`utf8mb4_general_ci`)은 대소문자를 구분하지 않아서, `GROUP BY name` 이나 `COUNT(DISTINCT name)` 도 이 이름들을 **하나로** 봅니다. 가입 데이터 정리를 위해 철자가 둘 이상인 이름을 찾으려 합니다.\n\n소문자로 바꾼 이름(`LOWER(name)`) 기준으로 묶어서, **대소문자까지 구분해 서로 다른 철자가 둘 이상**인 이름만 뽑으세요. 한 줄에 (소문자 이름, 서로 다른 철자 수) 두 열이고 이름 순서로 정렬합니다. 행 수가 아니라 **철자 수**입니다. (같은 `Kim` 이 두 행이어도 철자는 하나)\n\nSQL 을 `/tmp/q6.sql` 에 저장하세요.' + COMMON,
     '`_ci` 는 case insensitive 입니다. 세는 열에만 이진(binary) 비교를 지정하면 이 집계에서만 대소문자를 구분합니다.',
     "cat > /tmp/q6.sql <<'EOF'\nSELECT LOWER(name), COUNT(DISTINCT BINARY name) FROM customers GROUP BY LOWER(name) HAVING COUNT(DISTINCT BINARY name) > 1 ORDER BY 1;\nEOF\nmariadb -N shop < /tmp/q6.sql\n\n# kim 3, lee 2. COUNT(*) 로 세면 행 수(Kim 이 둘이면 4)가 되고, 이진 비교 없이 COUNT(DISTINCT name) 은 _ci 에서 1 이다",
     SETUP, [chk('SQL 파일이 있다', '[ -s /tmp/q6.sql ]'),
             same('실행 결과가 정답 쿼리와 같다', '/tmp/q6.sql', REF6),
             same('새 고객이 생겨도 같다', '/tmp/q6.sql', REF6,
                  extra="INSERT INTO customers VALUES (9001,'Lee',NULL,NULL,NULL),(9002,'PARK',NULL,NULL,NULL),(9003,'Han',NULL,NULL,NULL),(9004,'HAN',NULL,NULL,NULL),(9005,'han',NULL,NULL,NULL);")])
# 7
b.nt('주문 수, 주문한 고객 수, 쿠폰 쓴 주문 수',
     '결제 완료(`paid`) 주문만 놓고 대시보드 숫자 세 개가 필요합니다. 한 고객이 여러 번 주문할 수 있고, 쿠폰을 안 쓴 주문은 `coupon` 이 NULL 입니다. 비회원 주문은 `customer_id` 가 NULL 입니다.\n\n한 줄에 순서대로 (1) 주문 건수 (2) **서로 다른** 고객 수 (3) 쿠폰을 쓴 주문 수를 뽑는 SQL 을 `/tmp/q7.sql` 에 저장하세요. (열 세 개, 비회원은 고객 수에 세지 않음)' + COMMON,
     '`COUNT(*)`, `COUNT(열)`, `COUNT(DISTINCT 열)` 은 서로 다른 것을 셉니다. NULL 을 세는지 세지 않는지, 중복을 세는지를 생각해 보세요.',
     "cat > /tmp/q7.sql <<'EOF'\nSELECT COUNT(*), COUNT(DISTINCT customer_id), COUNT(coupon) FROM orders WHERE status = 'paid';\nEOF\nmariadb -N shop < /tmp/q7.sql\n\n# COUNT(*) 는 행 수, COUNT(열) 은 NULL 이 아닌 값의 수, COUNT(DISTINCT 열) 은 NULL 을 빼고 서로 다른 값의 수",
     SETUP, [chk('SQL 파일이 있다', '[ -s /tmp/q7.sql ]'),
             same('실행 결과가 정답 쿼리와 같다', '/tmp/q7.sql', "SELECT COUNT(*), COUNT(DISTINCT customer_id), SUM(coupon IS NOT NULL) FROM orders WHERE status='paid'"),
             same('새 주문이 생겨도 같다', '/tmp/q7.sql', "SELECT COUNT(*), COUNT(DISTINCT customer_id), SUM(coupon IS NOT NULL) FROM orders WHERE status='paid'",
                  extra="INSERT INTO orders VALUES (9001,9001,'paid','NEW5',1000,NULL,'2026-12-10 10:00:00',NULL),(9002,1,'paid',NULL,1000,NULL,'2026-12-10 10:00:00',NULL),(9003,NULL,'paid','X',1000,NULL,'2026-12-10 10:00:00',NULL),(9004,2,'pending','Y',1000,NULL,'2026-12-10 10:00:00',NULL);")])
# 8
b.nt('오래 접속 안 한 고객 3명: NULL 이 맨 앞에 온다',
     '휴면 안내 메일을 보낼 고객을 뽑으려 합니다. 마지막 접속 시각(`last_login`)이 **가장 오래된** 고객 3명이 필요합니다. 한 번도 접속하지 않은 고객은 `last_login` 이 NULL 인데, 오름차순 정렬에서는 NULL 이 맨 앞에 와서 이런 고객들만 뽑힙니다. **접속한 적 있는 고객만** 대상으로, 마지막 접속이 가장 오래된 순서대로 `id` 3개를 뽑는 SQL 을 `/tmp/q8.sql` 에 저장하세요. (한 줄에 하나, 순서까지 맞아야 함)' + COMMON,
     'ASC 정렬에서 NULL 은 가장 작은 값처럼 맨 앞에 옵니다. NULL 인 행을 조건으로 제외하거나, 정렬에서 뒤로 보내는 방법이 있습니다.',
     "cat > /tmp/q8.sql <<'EOF'\nSELECT id FROM customers WHERE last_login IS NOT NULL ORDER BY last_login ASC, id LIMIT 3;\nEOF\nmariadb -N shop < /tmp/q8.sql\n\n# 정렬에서 뒤로 보내려면 ORDER BY last_login IS NULL, last_login 도 된다(IS NULL 은 0 또는 1 이라 NULL 행이 뒤로 간다)",
     SETUP, [chk('SQL 파일이 있다', '[ -s /tmp/q8.sql ]'),
             same('실행 결과(순서까지)가 정답과 같다', '/tmp/q8.sql', "SELECT id FROM customers WHERE last_login IS NOT NULL ORDER BY last_login, id LIMIT 3"),
             same('새 고객이 생겨도 같다', '/tmp/q8.sql', "SELECT id FROM customers WHERE last_login IS NOT NULL ORDER BY last_login, id LIMIT 3",
                  extra="INSERT INTO customers VALUES (9001,'New1',NULL,NULL,NULL),(9002,'New2',NULL,NULL,'2026-01-01 00:00:00'),(9003,'New3',NULL,NULL,NULL);")])
# 9
b.choice('NOT IN 목록에 NULL 이 섞이면', '`SELECT id FROM customers WHERE id NOT IN (1, 2, NULL)` 을 실행하면 어떻게 될까요?', '`x NOT IN (1, 2, NULL)` 은 `x <> 1 AND x <> 2 AND x <> NULL` 과 같습니다.',
         ["한 행도 나오지 않는다. NULL 과의 `<>` 비교가 \"모름\"이라 어떤 행도 조건을 통과하지 못한다", "1번과 2번을 뺀 모든 고객이 나온다. NULL 은 비교할 수 없는 값이라 목록에서 자동으로 빠지고 나머지 값만 비교하기 때문이다", "문법 오류가 난다. IN 목록에는 상수만 올 수 있고 NULL 은 값이 아니라서 파서가 쿼리를 거부한다", "1번과 2번만 나온다. 목록에 NULL 이 섞이면 NOT 이 무시되어 목록의 값과 같은 행을 그대로 고르기 때문이다"], 0,
         '`id <> NULL` 은 참이 아니라 NULL(모름)이고, AND 로 이어진 조건 중 하나라도 "모름"이면 전체가 참이 될 수 없습니다. 그래서 서브쿼리 결과에 NULL 이 하나라도 있으면(`NOT IN (SELECT customer_id ...)` 에서 비회원 주문의 NULL 처럼) 빈 결과가 나오는 사고가 납니다. NOT EXISTS, 또는 서브쿼리에 `WHERE customer_id IS NOT NULL` 을 붙여 피합니다. IN 은 `x = 1 OR x = 2 OR x = NULL` 이라 NULL 이 있어도 나머지가 참이면 정상 동작합니다.')
# 10
b.fill('하루가 새지 않는 날짜 범위', '2026년 12월 한 달의 주문을 `id` 오름차순으로 뽑습니다. 12월 31일의 모든 시각이 들어가고 내년 1월 1일 0시 정각은 빠지도록, 마지막 줄의 빈칸을 완성하세요.', '위쪽 끝에서 어떤 행이 들어오고 빠져야 하는지, 정렬 열 값이 겹칠 수 있는지 생각해 보세요.',
       "SELECT id FROM orders WHERE created_at >= '2026-12-01' AND created_at {0} '2027-01-01' ORDER BY {1};", ['<', '<=', 'BETWEEN', 'id', 'memo', 'amount'], [0, 3],
       '시작은 `>=`, 끝은 다음 기간의 시작을 `<` 로 잡는 반열린 구간이 DATETIME 에 안전합니다. `<=` 면 1월 1일 0시 정각 주문까지 들어가고, `BETWEEN` 은 양 끝을 모두 포함합니다. 정렬 열은 값이 겹치지 않는 `id` 여야 순서가 고정됩니다. `memo` 나 `amount` 는 같은 값이 여러 행에 있을 수 있습니다.')
# 11
b.order('결과가 이상할 때 NULL 을 의심하는 순서', '`WHERE status <> \'canceled\'` 의 결과 건수가 전체에서 취소를 뺀 건수보다 적습니다. 원인을 찾아 고칩니다. 먼저 건수 차이를 확인하고, 데이터에 NULL 행이 있는지 세고, 연산 결과를 직접 실행해 확인한 다음, 조건을 고치고, 마지막으로 다시 셉니다. 이 순서대로 놓으세요.', '고치기 전에 원인을 데이터로 확인해야 합니다.',
        ['조건을 `status <> \'canceled\' OR status IS NULL` 로 고친다', '전체 건수와 조건에 맞는 건수가 차이 나는 것을 확인한다', 'status 열에 NULL 이 있는지 `WHERE status IS NULL` 로 센다',
         '`SELECT NULL <> \'canceled\'` 를 실행해 결과가 참이 아니라 NULL 인 것을 확인한다', '고친 쿼리의 건수가 기대와 맞는지 다시 센다'], [1, 2, 3, 0, 4],
        '차이 확인 → NULL 행이 실제로 있는지 확인 → `<>` 가 NULL 과 비교하면 "모름"이라 WHERE 가 거른다는 것을 실행으로 확인 → 조건 수정 → 재확인 순서입니다. 짐작으로 고치지 않고 데이터로 원인을 먼저 확인하면, 같은 함정(`NOT IN`, 계산식의 NULL)도 빨리 알아봅니다.')

if __name__ == '__main__':
    preview(b)
