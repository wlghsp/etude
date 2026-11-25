import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 675: SQL 조회 실습 2 - 집계 거르기, 피벗, 그룹별 최신 한 건, 날짜·문자열 함수 (단원 30 "SQL 1 · 조회")
# 비교한 기존 세트(데이터베이스 터미널 전체 + 형제 세트 set658~667 제목):
#  - 657(NULL 함정·COALESCE·안정적 페이지·LIKE 이스케이프·반열린 날짜 범위·대소문자 철자·COUNT 세 가지·NULL 정렬): 같은 채점 방식(SQL 을 파일로 저장 -> 정답 쿼리와 비교 -> 새 행 끼워 넣고 재비교)만 가져오고 주제는 겹치지 않게 했다.
#  - 126(구경하기), 366(WHERE·ORDER BY·집계·GROUP BY·HAVING·JOIN 손연습: 단순 문법), 372(HAVING·CASE 로 값 바꿔 보이기·COUNT DISTINCT 한 열),
#    374/523(윈도 함수), 509(함수 소개), 522(서브쿼리·EXISTS), 506(OFFSET 성능), 560(collation)
# 이 세트의 새 각도(모두 SELECT 만으로 풀고, 새 행을 끼워 넣어도 맞아야 통과):
#  1 WHERE(묶기 전 거르기) 와 HAVING(묶은 뒤 거르기)의 차이가 결과를 바꾸는 상황: 결제 2건 이상 회원 (366/372 는 문법 연습, 여기는 어디서 거르느냐의 정확성)
#  2 월별 피벗: SUM(CASE WHEN ...) 조건부 집계, 해당 건이 없는 달은 NULL 이 아니라 0 (372 의 CASE 는 값 바꿔 보이기일 뿐)
#  3 그룹별 가장 최근 한 건을 윈도 함수 없이 (상관 서브쿼리/조인), 시각 동점 포함 (374/523 은 윈도 함수 전용)
#  4 DISTINCT 가 열 한 개가 아니라 조합일 때: 고객-날짜 조합 수 (372 는 열 한 개 COUNT DISTINCT)
#  5 이메일에서 도메인만 뽑아 세기: SUBSTRING_INDEX·LOWER (509 는 REPLACE·IFNULL 소개)
#  6 DATEDIFF 로 연체 일수: 기준일 당일·늦게 낸 건·미납 NULL 을 구분 (509 의 DATE_FORMAT 과 다른 날짜 함수)
#  7 ORDER BY FIELD() 로 업무 순서 정렬, FIELD 가 모르는 값·NULL 에 0 을 줘 맨 앞으로 오는 함정
#  8 LIMIT 3 이 동점을 잘라 버리는 문제: 공동 순위까지 모두 (366 은 단순 LIMIT)
# 객관식(정수 나눗셈 DIV 와 /), 빈칸(TRUNCATE 와 ROUND: 원 미만 버림), 순서(SQL 이 논리적으로 처리되는 순서)

CUST = [
 (1, 'Kim', 'kim1@Example.com', 'Seoul'), (2, 'Lee', 'lee@example.com', 'Seoul'), (3, 'Park', 'park@mail.example.org', 'Busan'),
 (4, 'Choi', 'choi@EXAMPLE.COM', 'Daegu'), (5, 'Jung', 'jung@example.net', 'Seoul'), (6, 'Kang', 'kang@mail.example.org', 'Seoul'),
 (7, 'Yoon', None, 'Busan'), (8, 'Han', 'han@example.com', 'Incheon'), (9, 'Lim', 'lim@example.net', 'Seoul'),
 (10, 'Song', 'song@example.com', 'Daegu'), (11, 'Shin', 'shin@mail.example.org', 'Seoul'), (12, 'Oh', None, 'Busan'),
 (13, 'Bae', 'bae@sample.org', 'Seoul'), (14, 'Kwon', 'kwon@sample.org', 'Busan')]
# (id, customer, status, amount, created_at)
ORD = [
 (1, 1, 'paid', 30000, '2026-09-03 10:00:00'), (2, 1, 'paid', 12000, '2026-09-03 15:30:00'), (3, 2, 'canceled', 8000, '2026-09-10 09:00:00'),
 (4, 2, 'paid', 45000, '2026-09-21 14:00:00'), (5, 3, 'pending', 21000, '2026-09-28 11:00:00'), (6, 3, 'canceled', 9900, '2026-10-02 08:00:00'),
 (7, 4, 'paid', 15000, '2026-10-05 12:00:00'), (8, 4, 'paid', 27000, '2026-10-05 12:00:00'), (9, 5, 'paid', 62000, '2026-10-12 18:00:00'),
 (10, 5, 'paid', 52000, '2026-10-12 18:00:00'), (11, 6, 'refunded', 33000, '2026-10-15 10:00:00'), (12, 6, 'paid', 45000, '2026-10-20 10:00:00'),
 (13, None, 'paid', 9000, '2026-10-25 20:00:00'), (14, None, 'paid', 9000, '2026-10-25 21:00:00'), (15, 8, 'pending', 18000, '2026-11-02 09:00:00'),
 (16, 8, 'paid', 27000, '2026-11-03 09:00:00'), (17, 8, 'paid', 41000, '2026-11-04 09:00:00'), (18, 9, 'canceled', 4500, '2026-11-06 13:00:00'),
 (19, 9, None, 7700, '2026-11-08 13:00:00'), (20, 10, 'paid', 52000, '2026-11-10 10:00:00'), (21, 10, 'pending', 39000, '2026-11-12 10:00:00'),
 (22, 11, 'paid', 45000, '2026-11-15 10:00:00'), (23, 1, 'paid', 70000, '2026-11-18 20:00:00'), (24, 2, 'pending', 11000, '2026-11-20 16:45:00'),
 (25, 7, 'canceled', 6000, '2026-11-22 12:30:00'), (26, 4, 'refunded', 13000, '2026-11-24 17:45:00'), (27, 12, 'paid', 9900, '2026-11-24 17:45:00'),
 (28, 7, 'pending', 5000, '2026-08-30 12:00:00')]
# (id, customer, due_date, paid_at)
INV = [(1, 1, '2026-10-31', '2026-10-30'), (2, 2, '2026-11-10', None), (3, 3, '2026-11-20', '2026-11-28'), (4, 4, '2026-12-01', None),
       (5, 5, '2026-11-30', None), (6, 6, '2026-12-15', None), (7, 8, '2026-09-01', None), (8, 9, '2026-11-10', None)]
def sqlv(r): return '(' + ','.join('NULL' if v is None else (str(v) if isinstance(v, int) else "'" + v + "'") for v in r) + ')'
SHOPSQL = ("DROP DATABASE IF EXISTS shop; CREATE DATABASE shop CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci; USE shop; "
 "DROP USER IF EXISTS 'chkro'@'localhost'; CREATE USER 'chkro'@'localhost'; GRANT SELECT ON shop.* TO 'chkro'@'localhost'; "
 "CREATE TABLE customers (id INT PRIMARY KEY, name VARCHAR(20) NOT NULL, email VARCHAR(40), city VARCHAR(20)) ENGINE=InnoDB; "
 "CREATE TABLE orders (id INT PRIMARY KEY, customer_id INT, status VARCHAR(10), amount INT NOT NULL, created_at DATETIME NOT NULL) ENGINE=InnoDB; "
 "CREATE TABLE invoices (id INT PRIMARY KEY, customer_id INT NOT NULL, due_date DATE NOT NULL, paid_at DATE) ENGINE=InnoDB; "
 "INSERT INTO customers VALUES " + ','.join(sqlv(r) for r in CUST) + "; INSERT INTO orders VALUES " + ','.join(sqlv(r) for r in ORD) +
 "; INSERT INTO invoices VALUES " + ','.join(sqlv(r) for r in INV) + ";")
def put(path, text): return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"
SETUP = DBUP + "; " + put('/tmp/.shop_setup.sql', SHOPSQL) + "; mariadb < /tmp/.shop_setup.sql; " + CLEAN
RESET = "DELETE FROM orders WHERE id>=9000; DELETE FROM customers WHERE id>=9000; DELETE FROM invoices WHERE id>=9000;"

def same(label, qf, ref, extra=None, srt=None):
    """저장한 SQL(qf)의 결과가 정답 쿼리(ref)의 결과와 같은지. extra 가 있으면 새 행을 끼워 넣고 다시 비교한 뒤 되돌린다."""
    # 정답 쿼리를 먼저 실행하고, 학습자 SQL 은 SELECT 권한만 있는 계정(chkro)으로 실행한다 (데이터를 바꾸는 꼼수 방지)
    pre = put('/tmp/chk_ref.sql', ref) + '; rm -f /tmp/chk_a.out /tmp/chk_b.out; '
    run = f"mariadb -N shop < /tmp/chk_ref.sql > /tmp/chk_b.out; if grep -Eiq '^[[:space:]]*([\\][!.]|(system|source)([^a-z0-9_]|$))' {qf}; then : > /tmp/chk_a.out; else mariadb --binary-mode -uchkro -N shop < {qf} > /tmp/chk_a.out 2>/dev/null; fi; "
    if srt: run += "sort /tmp/chk_a.out -o /tmp/chk_a.out; sort /tmp/chk_b.out -o /tmp/chk_b.out; "
    cmpc = "[ -s /tmp/chk_b.out ] && cmp -s /tmp/chk_a.out /tmp/chk_b.out"
    if extra is None:
        return chk(label, pre + run + cmpc)
    return chk(label, pre + put('/tmp/chk_extra.sql', extra) + "; mariadb shop < /tmp/chk_extra.sql; " + run + cmpc + f"; r=$?; mariadb shop -e '{RESET}'; [ $r = 0 ]")

b = SetBuilder(675, 'SQL 조회 실습 2: 묶기 전후 거르기, 월별 피벗, 그룹별 최신 한 건, 날짜·문자열 함수',
               '쇼핑몰 데이터에서 자주 받는 집계·조회 요청을 직접 SQL 로 작성합니다. WHERE 와 HAVING 의 차이, SUM(CASE WHEN ...) 월별 피벗, 윈도 함수 없이 고객별 가장 최근 주문 찾기, 서로 다른 조합 세기, 이메일 도메인 통계, DATEDIFF 연체 일수, FIELD 로 업무 순서 정렬, LIMIT 이 동점을 자르는 문제를 다룹니다. 정수 나눗셈, 원 미만 버림, SQL 의 처리 순서도 짚습니다.',
               'linux-db', '데이터베이스', 30, 546, '📊',
               [{"title": "GROUP BY", "url": "https://mariadb.com/kb/en/group-by/"}, {"title": "FIELD()", "url": "https://mariadb.com/kb/en/field/"}, {"title": "DATEDIFF()", "url": "https://mariadb.com/kb/en/datediff/"}], 1)
COMMON = '\n\n`shop` 데이터베이스에 `customers`, `orders`, `invoices` 표가 있습니다. (`SHOW TABLES;`, `DESCRIBE orders;` 로 열을 보세요.) SQL 을 파일로 저장하면, 채점이 `mariadb -N shop < 파일` 로 직접 실행해 정답 쿼리의 결과와 비교합니다. 정답 값을 손으로 적은 파일은 데이터가 바뀌면 틀립니다.'
def sol(n, sql, note): return f"cat > /tmp/q{n}.sql <<'EOF'\n{sql}\nEOF\nmariadb -N shop < /tmp/q{n}.sql\n\n# {note}"
def has(n): return chk('SQL 파일이 있다', f'[ -s /tmp/q{n}.sql ]')
def ins(rows): return "INSERT INTO orders VALUES " + ','.join(sqlv(r) for r in rows) + ";"

# 1
REF1 = "SELECT customer_id, COUNT(*) FROM orders WHERE status='paid' AND customer_id IS NOT NULL GROUP BY customer_id HAVING COUNT(*) >= 2 ORDER BY customer_id"
b.nt('결제 완료 주문이 2건 이상인 회원: 어디서 거를까',
     '단골 쿠폰을 보낼 회원을 찾습니다. 조건은 **결제 완료(`paid`) 주문이 2건 이상인 회원**입니다. 취소·대기·환불 주문은 세지 않습니다. 비회원 주문은 `customer_id` 가 NULL 인데, 회원이 아니므로 결과에서 빼야 합니다.\n\n회원의 `customer_id` 와 결제 완료 주문 수를 `customer_id` 오름차순으로 뽑는 SQL 을 `/tmp/q1.sql` 에 저장하세요.' + COMMON,
     '조건마다 "행 하나에 대한 조건"인지 "묶음 전체에 대한 조건"인지 나눠 보세요. 먼저 상태 조건 없이 묶어서 건수를 직접 확인해 보세요.',
     sol(1, "SELECT customer_id, COUNT(*) FROM orders WHERE status = 'paid' AND customer_id IS NOT NULL GROUP BY customer_id HAVING COUNT(*) >= 2 ORDER BY customer_id;",
         "WHERE 는 묶기 전 행을 거르고 HAVING 은 묶은 뒤 집계 결과를 거른다. HAVING COUNT(*) >= 2 만 쓰면 취소·대기까지 센 건수가 된다"),
     SETUP, [has(1), same('실행 결과가 정답 쿼리와 같다', '/tmp/q1.sql', REF1),
             same('새 주문이 생겨도 같다', '/tmp/q1.sql', REF1, extra=ins([(9001, 11, 'paid', 1000, '2026-12-01 10:00:00'), (9002, None, 'paid', 1000, '2026-12-01 10:00:00'), (9003, None, 'paid', 1000, '2026-12-01 11:00:00'), (9004, 9, 'canceled', 1000, '2026-12-01 10:00:00'), (9005, 9, 'canceled', 1000, '2026-12-01 11:00:00')]))])
# 2
REF2 = "SELECT DATE_FORMAT(created_at,'%Y-%m'), SUM(status='paid'), SUM(status='canceled'), SUM(CASE WHEN status='paid' THEN amount ELSE 0 END) FROM orders GROUP BY 1 ORDER BY 1"
b.nt('월별 결제·취소 건수 한 장짜리 표 (피벗)',
     '경영 보고용으로 월별 한 줄짜리 표가 필요합니다. 열은 순서대로 (1) 월(`2026-09` 형태의 글자) (2) 그 달의 **결제 완료(`paid`) 건수** (3) **취소(`canceled`) 건수** (4) **결제 완료 금액 합계**(`amount` 합)입니다. 주문이 하나라도 있는 달은 모두 나와야 하고, 해당 건이 없는 달의 숫자는 NULL 이 아니라 **0** 이어야 합니다. 월 오름차순으로 정렬합니다.\n\n이 SQL 을 `/tmp/q2.sql` 에 저장하세요.' + COMMON,
     '월로 묶은 뒤, 상태별 숫자는 조건을 달리한 집계를 열마다 따로 계산합니다. 조건이 맞는 행에만 값을 주는 식을 집계 함수 안에 넣어 보세요. 맞는 행이 하나도 없을 때 결과가 무엇이 되는지도 확인하세요.',
     sol(2, "SELECT DATE_FORMAT(created_at, '%Y-%m') AS m,\n  SUM(CASE WHEN status = 'paid' THEN 1 ELSE 0 END),\n  SUM(CASE WHEN status = 'canceled' THEN 1 ELSE 0 END),\n  SUM(CASE WHEN status = 'paid' THEN amount ELSE 0 END)\nFROM orders GROUP BY m ORDER BY m;",
         "조건부 집계(피벗). ELSE 0 이 없으면 맞는 행이 없는 달의 SUM 이 NULL 이 된다. 건수는 COUNT(CASE WHEN ... THEN 1 END) 로 써도 같다"),
     SETUP, [has(2), same('실행 결과가 정답 쿼리와 같다', '/tmp/q2.sql', REF2),
             same('새 달·새 주문이 생겨도 같다', '/tmp/q2.sql', REF2, extra=ins([(9001, 1, 'paid', 3000, '2026-12-02 10:00:00'), (9002, 2, 'paid', 4000, '2026-12-03 10:00:00'), (9003, 3, 'canceled', 5000, '2026-07-03 10:00:00'), (9004, 1, 'paid', 1000, '2026-11-30 23:59:59')]))])
# 3
REF3 = "SELECT customer_id, id FROM (SELECT customer_id, id, ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY created_at DESC, id DESC) rn FROM orders WHERE customer_id IS NOT NULL) t WHERE rn = 1 ORDER BY customer_id"
b.nt('고객별 가장 최근 주문 한 건 (윈도 함수 없이)',
     'CS 팀이 회원마다 **가장 최근 주문 한 건**의 `id` 를 보고 싶어 합니다. 회원의 `customer_id` 와 그 주문의 `id` 를 `customer_id` 오름차순으로 뽑으세요. 비회원(`customer_id` 가 NULL) 주문은 뺍니다. 같은 시각(`created_at`)에 들어온 주문이 있으면 **`id` 가 큰 쪽**이 최근입니다.\n\n이번에는 구버전 서버에서도 돌아가야 해서 **윈도 함수(`OVER`)는 쓰지 않습니다.** SQL 을 `/tmp/q3.sql` 에 저장하세요.' + COMMON,
     '고객마다 가장 큰 시각을 구한 뒤 그 주문을 찾는 방법, 각 주문에 대해 "나보다 더 최근인 주문이 있는가"를 물어보는 방법이 있습니다. 시각이 같은 동점을 어떻게 깰지 생각해 보세요.',
     sol(3, "SELECT o.customer_id, o.id FROM orders o\nWHERE o.customer_id IS NOT NULL\n  AND NOT EXISTS (SELECT 1 FROM orders n WHERE n.customer_id = o.customer_id\n                  AND (n.created_at > o.created_at OR (n.created_at = o.created_at AND n.id > o.id)))\nORDER BY o.customer_id;",
         "나보다 더 최근인 주문이 없는 행이 그 고객의 최근 주문이다. MAX(created_at) 만 쓰면 같은 시각 주문이 둘 나오므로 id 로 동점을 깬다"),
     SETUP, [has(3), chk('윈도 함수(OVER)를 쓰지 않았다', "! sed 's/--.*//' /tmp/q3.sql | tr '\\n' ' ' | grep -Eiq '(^|[^a-z_])over([^a-z_]|$)'"),
             same('실행 결과가 정답 쿼리와 같다', '/tmp/q3.sql', REF3),
             same('새 주문(시각 동점 포함)이 생겨도 같다', '/tmp/q3.sql', REF3, extra=ins([(9001, 3, 'paid', 1000, '2026-12-05 10:00:00'), (9002, 3, 'paid', 1000, '2026-12-05 10:00:00'), (9003, 6, 'paid', 1000, '2026-01-05 10:00:00')]))])
# 4
REF4 = "SELECT COUNT(*) FROM (SELECT DISTINCT customer_id, DATE(created_at) FROM orders WHERE customer_id IS NOT NULL) t"
b.nt('주문한 회원-날짜 조합은 모두 몇 개인가',
     '"하루에 몇 명이 주문했는가"를 날마다 모두 합친 값, 즉 **(회원, 주문한 날짜)가 서로 다른 조합의 수**가 필요합니다. 같은 회원이 같은 날 여러 번 주문해도 한 번으로 세고, 다른 날이면 따로 셉니다. 비회원 주문(`customer_id` 가 NULL)은 뺍니다.\n\n숫자 하나만 나오는 SQL 을 `/tmp/q4.sql` 에 저장하세요.' + COMMON,
     '고객 수만 세거나 날짜 수만 세면 답이 다릅니다. 열 하나가 아니라 두 값의 짝이 서로 다른지 본다는 점이 핵심입니다. `created_at` 에는 시각도 들어 있습니다.',
     sol(4, "SELECT COUNT(DISTINCT customer_id, DATE(created_at)) FROM orders WHERE customer_id IS NOT NULL;",
         "COUNT(DISTINCT a, b) 는 (a, b) 짝이 서로 다른 개수. SELECT COUNT(*) FROM (SELECT DISTINCT customer_id, DATE(created_at) FROM orders ...) t 로 써도 같다. DATE() 로 시각을 잘라야 같은 날이 한 번으로 센다"),
     SETUP, [has(4), same('실행 결과가 정답 쿼리와 같다', '/tmp/q4.sql', REF4),
             same('새 주문이 생겨도 같다', '/tmp/q4.sql', REF4, extra=ins([(9001, 1, 'paid', 1000, '2026-09-03 23:59:59'), (9002, 1, 'paid', 1000, '2026-09-04 00:00:00'), (9003, 14, 'paid', 1000, '2026-12-01 10:00:00'), (9004, 14, 'paid', 1000, '2026-12-01 11:00:00'), (9005, None, 'paid', 1000, '2026-12-01 11:00:00')]))])
# 5
REF5 = "SELECT LOWER(SUBSTRING_INDEX(email,'@',-1)) d, COUNT(*) c FROM customers WHERE email IS NOT NULL GROUP BY d ORDER BY c DESC, d"
b.nt('가입자 이메일 도메인별 인원수',
     '마케팅팀이 가입자의 이메일 도메인(`@` 뒤쪽) 분포를 알고 싶어 합니다. 이메일이 없는(NULL) 가입자는 뺍니다. 도메인은 **소문자로 통일**해서 (`Example.com` 과 `EXAMPLE.COM` 은 같은 도메인) 세고, 열은 순서대로 (1) 소문자 도메인 (2) 인원수입니다. **인원수가 많은 순**, 같으면 **도메인 글자 순**으로 정렬합니다.\n\n이 SQL 을 `/tmp/q5.sql` 에 저장하세요.' + COMMON,
     '문자열을 구분자 기준으로 잘라 앞쪽이나 뒤쪽 조각을 돌려주는 함수가 있습니다. 구분자 개수에 음수를 주면 뒤에서부터 셉니다. 자른 값을 기준으로 묶는 것도 가능합니다.',
     sol(5, "SELECT LOWER(SUBSTRING_INDEX(email, '@', -1)) AS domain, COUNT(*) AS n FROM customers WHERE email IS NOT NULL GROUP BY domain ORDER BY n DESC, domain;",
         "SUBSTRING_INDEX(email, '@', -1) 은 마지막 @ 뒤쪽 전부. SUBSTR(email, INSTR(email,'@')+1) 로도 같은 결과를 얻는다. 열 별명으로 GROUP BY·ORDER BY 할 수 있다"),
     SETUP, [has(5), same('실행 결과(순서까지)가 정답과 같다', '/tmp/q5.sql', REF5),
             same('새 가입자가 생겨도 같다', '/tmp/q5.sql', REF5, extra="INSERT INTO customers VALUES (9001,'A','a@Sample.ORG','Seoul'),(9002,'B','b@sample.org','Seoul'),(9003,'C','c@new.example.com','Seoul'),(9004,'D',NULL,'Seoul'),(9005,'E','e@EXAMPLE.net','Seoul');")])
# 6
REF6 = "SELECT id, DATEDIFF('2026-12-01', due_date) FROM invoices WHERE paid_at IS NULL AND due_date < '2026-12-01' ORDER BY 2 DESC, id"
b.nt('연체 청구서와 연체 일수 (기준일 2026-12-01)',
     '정산팀이 **2026년 12월 1일 기준** 연체 청구서 목록을 요청했습니다. 연체란 **아직 납부하지 않았고(`paid_at` 이 NULL)** 납기일(`due_date`)이 기준일보다 **이전**인 청구서입니다. 납기일이 기준일 당일이면 아직 연체가 아닙니다. 납기 뒤에 늦게라도 낸 청구서는 지금은 연체가 아닙니다.\n\n열은 순서대로 (1) 청구서 `id` (2) 연체 일수(기준일 - 납기일)이고, **연체 일수가 큰 순**, 같으면 `id` 오름차순으로 정렬합니다. 기준일은 `CURDATE()` 가 아니라 날짜를 그대로 적습니다. SQL 을 `/tmp/q6.sql` 에 저장하세요.' + COMMON,
     '두 날짜의 차이를 일 수로 돌려주는 함수가 있습니다. 미납은 NULL 인지로, 당일 제외는 부등호의 방향과 등호 여부로 가려내세요.',
     sol(6, "SELECT id, DATEDIFF('2026-12-01', due_date) AS days FROM invoices WHERE paid_at IS NULL AND due_date < '2026-12-01' ORDER BY days DESC, id;",
         "DATEDIFF(큰날짜, 작은날짜) 는 일 수. 미납은 paid_at IS NULL(= NULL 과의 비교는 안 됨). due_date <= 로 쓰면 당일(연체 0일) 청구서가 들어온다"),
     SETUP, [has(6), same('실행 결과(순서까지)가 정답과 같다', '/tmp/q6.sql', REF6),
             same('새 청구서가 생겨도 같다', '/tmp/q6.sql', REF6, extra="INSERT INTO invoices VALUES (9001,1,'2026-11-01',NULL),(9002,1,'2026-12-02',NULL),(9003,1,'2026-10-01','2026-12-01'),(9004,2,'2026-11-30',NULL),(9005,2,'2026-12-01',NULL);")])
# 7
REF7 = "SELECT id FROM orders ORDER BY FIELD(status,'pending','paid','canceled') = 0, FIELD(status,'pending','paid','canceled'), id"
b.nt('처리 순서대로 주문 보기: 대기, 결제, 취소 순',
     '운영 담당자가 작업 화면에서 주문을 **대기(`pending`) -> 결제 완료(`paid`) -> 취소(`canceled`)** 순서로 보고 싶어 합니다. 같은 상태끼리는 `id` 오름차순입니다. 그런데 `refunded` 같은 다른 상태나 상태가 NULL 인 주문도 있습니다. 이런 **그 밖의 주문은 맨 뒤**에 `id` 오름차순으로 붙입니다.\n\n모든 주문의 `id` 만 이 순서로 뽑는 SQL 을 `/tmp/q7.sql` 에 저장하세요.' + COMMON,
     '문자열 열을 사용자가 정한 순서대로 정렬하는 함수가 있습니다. 목록에 없는 값이나 NULL 이 입력되면 어떤 숫자를 돌려주는지 먼저 실험해 보세요. 그 숫자는 정렬에서 어디에 놓일까요?',
     sol(7, "SELECT id FROM orders\nORDER BY FIELD(status, 'pending', 'paid', 'canceled') = 0, FIELD(status, 'pending', 'paid', 'canceled'), id;",
         "FIELD(값, a, b, c) 는 몇 번째인지(1부터)를 돌려주고 목록에 없거나 NULL 이면 0 이라 그냥 정렬하면 맨 앞으로 온다. 그래서 '= 0' 을 먼저 정렬해 뒤로 보낸다. CASE status WHEN 'pending' THEN 1 ... ELSE 4 END 도 같다"),
     SETUP, [has(7), same('실행 결과(순서까지)가 정답과 같다', '/tmp/q7.sql', REF7),
             same('새 주문이 생겨도 같다', '/tmp/q7.sql', REF7, extra=ins([(9001, 1, None, 1000, '2026-12-01 10:00:00'), (9002, 1, 'pending', 1000, '2026-12-01 10:00:00'), (9003, 1, 'shipped', 1000, '2026-12-01 10:00:00'), (9004, 1, 'canceled', 1000, '2026-12-01 10:00:00')]))])
# 8
REF8 = "SELECT id, amount FROM orders WHERE amount >= (SELECT amount FROM orders ORDER BY amount DESC LIMIT 1 OFFSET 2) ORDER BY amount DESC, id"
b.nt('금액 상위 3건: 3등과 같은 금액이 또 있다면',
     '이벤트 담당자가 **주문 금액(`amount`)이 큰 순서로 상위 3건**을 뽑아 사은품을 보내려 합니다. 그런데 3등과 **금액이 같은 주문이 더 있으면 모두 포함**해야 공평합니다(예: 금액이 1등 100, 2등 90, 3등 80, 80 이면 4건). 취소 여부는 따지지 않고 모든 주문을 대상으로 합니다.\n\n열은 순서대로 `id`, `amount` 이고 금액 내림차순, 같으면 `id` 오름차순으로 정렬합니다. SQL 을 `/tmp/q8.sql` 에 저장하세요.' + COMMON,
     '`LIMIT 3` 은 동점을 가리지 않고 딱 3건에서 자릅니다. "3번째로 큰 금액"을 먼저 구한 뒤, 그 금액 이상인 주문을 고르는 식으로 풀 수 있습니다.',
     sol(8, "SELECT id, amount FROM orders\nWHERE amount >= (SELECT amount FROM orders ORDER BY amount DESC LIMIT 1 OFFSET 2)\nORDER BY amount DESC, id;",
         "3번째로 큰 금액을 서브쿼리로 구해 그 이상을 모두 고른다. LIMIT 3 만 쓰면 3등 동점이 잘려 나간다. 순위 함수 RANK() <= 3 도 같은 결과(공동 순위를 건너뛰므로 RANK 와 같다)"),
     SETUP, [has(8), same('실행 결과(순서까지)가 정답과 같다', '/tmp/q8.sql', REF8),
             same('새 주문이 생겨도 같다', '/tmp/q8.sql', REF8, extra=ins([(9001, 1, 'paid', 80000, '2026-12-01 10:00:00'), (9002, 1, 'paid', 70000, '2026-12-01 10:00:00'), (9003, 1, 'paid', 70000, '2026-12-01 11:00:00')]))])
# 9
b.choice('나누기 / 와 정수 나누기 DIV', '`SELECT 9 DIV 4, 9 / 4, 9 % 4;` 를 MariaDB 에서 실행하면 세 값이 차례로 어떻게 나올까요?', 'DIV 라는 연산자가 따로 있는 이유를 생각해 보고, 정수끼리 나눈 결과를 직접 실행해 보세요.',
         ['2, 2.2500, 1', '2.25, 2.25, 1', '2, 2, 1', '3, 2.2500, 1'], 0,
         '`DIV` 는 소수 부분을 버린 정수 몫(2), `/` 는 소수점까지 계산한 값(2.2500), `%` 는 나머지(1)입니다. 다른 DB 에서는 정수끼리 `/` 하면 정수 몫이 나오기도 해서, 페이지 수(올림)나 평균을 구할 때 DB 마다 결과가 달라지는 사고가 납니다. MariaDB 에서 올림 몫이 필요하면 `CEIL(9 / 4)` 처럼 씁니다.')
# 10
b.fill('수수료는 원 미만을 버립니다', '결제 완료 주문마다 수수료 3.5% 를 계산하는데, 정산 규칙은 **원 미만 버림**입니다. 수수료가 **큰 순**, 같으면 `id` 순으로 보여 줍니다. 빈칸을 채우세요.', '반올림과 버림은 다른 함수입니다. 큰 순서가 오름차순인지 내림차순인지 생각해 보세요.',
       "SELECT id, {0}(amount * 0.035, 0) AS fee FROM orders WHERE status = 'paid' ORDER BY fee {1}, id;", ['TRUNCATE', 'ROUND', 'CEILING', 'DESC', 'ASC', 'LIMIT'], [0, 3],
       '`TRUNCATE(값, 자릿수)` 는 지정한 자리 아래를 버립니다(`TRUNCATE(1050.7, 0)` 은 1050). `ROUND` 는 반올림이라 1051 이 되어 정산 금액이 부풀려집니다. `CEILING` 은 인자가 하나이고 올림입니다. 큰 순서는 `DESC` 입니다. 돈 계산은 반올림·버림·올림 중 무엇인지 규칙을 확인해 함수를 고르세요.')
# 11
b.order('SQL 이 논리적으로 처리되는 순서', '아래는 `SELECT ... FROM ... WHERE ... GROUP BY ... HAVING ... ORDER BY ... LIMIT` 쿼리를 DB 가 **논리적으로 처리하는** 단계입니다(우리가 적는 순서와 다릅니다). 처음 처리하는 단계부터 마지막까지 순서대로 놓으세요.',
        '적는 순서가 아니라 데이터가 흘러가는 순서를 생각해 보세요. 열 별명은 어느 단계 뒤에 쓸 수 있는지가 단서입니다.',
        ['SELECT 로 열과 식을 계산해 고른다', 'ORDER BY 로 결과를 정렬한다', 'FROM 으로 표(와 JOIN)를 읽는다', 'HAVING 으로 묶음을 거른다', 'LIMIT 으로 개수를 자른다', 'WHERE 로 행을 거른다', 'GROUP BY 로 행을 묶는다'], [2, 5, 6, 3, 0, 1, 4],
        '표를 읽고(FROM) -> 행을 거르고(WHERE) -> 묶고(GROUP BY) -> 묶음을 거른(HAVING) 다음 -> 열을 계산해 고르고(SELECT) -> 정렬하고(ORDER BY) -> 자릅니다(LIMIT). 표준 SQL 의 논리 순서이고 MariaDB 는 확장으로 GROUP BY·HAVING 에서 별명을 허용합니다. 그래서 WHERE 에서는 집계 함수를 못 쓰고, SELECT 에서 만든 별명은 ORDER BY 에서는 쓸 수 있지만 WHERE 에서는 쓸 수 없습니다(MariaDB 는 GROUP BY·HAVING 에서는 별명을 허용합니다).')

if __name__ == '__main__':
    preview(b)
