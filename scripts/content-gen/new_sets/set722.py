import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 722: SQL 조회 실습 4 - 구간 겹침·번호 빈틈·둘 다 만족·연속 일수·조직도·형식 검사·JSON·소계 (단원 44 "SQL 2 · JOIN·서브쿼리·윈도" 의 실습 짝: 윈도 함수·LAG/LEAD·파생 표·NOT EXISTS·WITH 를 배우는 단원이라 이곳에 둔다. 조회 실습 706/675/657 은 단원 30)
# 비교한 기존 세트(데이터베이스 터미널 + 퀴즈 전체, 형제 세트 set641~721 제목과 퀴즈):
#  - 657(NULL 함정·COALESCE·동점 페이지·LIKE 이스케이프·반열린 날짜 범위·대소문자 철자·COUNT 세 가지·NULL 정렬)
#  - 675(WHERE/HAVING·월별 피벗·그룹별 최신 한 건·열 조합 DISTINCT·이메일 도메인·DATEDIFF 연체·FIELD 정렬·동점 포함 상위 3·DIV)
#  - 706(LEFT JOIN ON/WHERE·JOIN 뒤 합계 증식·GROUP_CONCAT·공백/대소문자 중복·분류별 비중·TIMESTAMPDIFF·자연 정렬·이관 전후 <=>)
#  - 126/366/372/374/509/510/522/523(기초 WHERE·JOIN·GROUP BY·윈도 함수 소개·서브쿼리·UNION·SELF JOIN 한 단계), 141/164(JOIN·DECIMAL 퀴즈)
#  - 717(재귀 CTE 는 '빠진 날짜 행을 만들어 INSERT' 에만 사용), 707(JSON_VALUE 는 mysql.global_priv 계정 정보 읽기에만 사용), 687/637/638(데이터 바꾸기·동시성)
#  - REGEXP·ROLLUP·JSON 열 집계·재귀 조직도·구간 겹침·번호 빈틈·연속 일수 는 데이터베이스 분야 전체에서 터미널·퀴즈 모두 처음이다
# 이 세트의 새 각도(모두 SELECT 만으로 풀고, 새 행을 끼워 넣어도 맞아야 통과):
#  1 구간 겹침: 같은 방의 예약 시간이 겹치는 쌍 (맞닿기만 한 것은 제외, 한쪽이 다른 쪽을 품는 경우 포함) (어느 세트에도 없음)
#  2 번호 빈틈: 연속이어야 할 송장 번호에서 빠진 번호의 '구간'(시작-끝) 찾기 (522 의 NOT EXISTS 는 짝 없는 회원 찾기)
#  3 두 가지를 모두 산 고객과 세트 완성일: 같은 상품 중복 구매에 COUNT(*) 가 속는 문제, 상품별 첫 구매의 늦은 쪽 (372 COUNT DISTINCT 는 한 열 세기)
#  4 연속 접속 일수: 같은 날 여러 번 접속·월말·연말 경계를 넘는 최장 연속 구간 (윈도 함수 소개 374/523 와 달리 '연속 묶기' 문제)
#  5 조직도 재귀 CTE: 한 사람 아래 모든 하위 직원과 깊이 (510 SELF JOIN 은 한 단계 상사 이름 붙이기)
#  6 형식 검사 정규식: 전화번호 형식이 틀린 행과 숫자만 남긴 값 (657 의 LIKE 는 와일드카드 이스케이프, LIKE 로는 자릿수의 '숫자'를 못 거른다)
#  7 JSON 열 읽기: 중첩 경로·null·없는 키가 섞인 로그를 요금제별로 집계 (JSON_EXTRACT 는 글자에 따옴표가 붙는 차이)
#  8 소계·총합계: 지역·분류 합계에 소계/합계 줄을 한 번에, 진짜 NULL 과 소계 NULL 구분 (706/675 의 집계는 단일 수준)
# 객관식(정규식 비교와 대소문자 구분 규칙), 빈칸(REGEXP_SUBSTR 로 번호 뽑아 다음 번호), 순서(재귀 CTE 조직도 쿼리 만드는 순서)
# 채점: SQL 을 파일로 저장 -> 읽기 전용 계정(chkro, --binary-mode)이 '현재 데이터'와 '다른 데이터'에서 각각 실행 -> 정답 쿼리 결과와 비교. \! \. 클라이언트 명령은 막는다.
#  정답 쿼리는 학습자 SQL 보다 먼저 실행하고, 정답·임시 파일은 모든 경로에서 지운다.

def sqlv(r): return '(' + ','.join('NULL' if v is None else (str(v) if isinstance(v, int) else "'" + v + "'") for v in r) + ')'
def ins(t, rows, cols=''): return f"INSERT INTO {t} {cols} VALUES " + ','.join(sqlv(r) for r in rows) + ";"
D = '2026-12-01 '
BOOK = [(1, 'R1', 'kim', D + '09:00:00', D + '10:00:00'), (2, 'R1', 'lee', D + '10:00:00', D + '11:00:00'), (3, 'R1', 'park', D + '10:30:00', D + '12:00:00'),
        (4, 'R1', 'choi', D + '12:00:00', D + '12:30:00'), (5, 'R2', 'han', D + '08:00:00', D + '18:00:00'), (6, 'R2', 'yoon', D + '13:00:00', D + '14:00:00'),
        (7, 'R2', 'lim', D + '14:00:00', D + '15:00:00'), (8, 'R2', 'oh', D + '17:30:00', D + '19:00:00'), (9, 'R3', 'kim', D + '09:00:00', D + '10:00:00'),
        (10, 'R3', 'bae', D + '09:00:00', D + '10:00:00')]
INV = [(n, '2026-11-%02d' % (1 + i), 1000 * (i + 1)) for i, n in enumerate([1001, 1002, 1003, 1004, 1005, 1008, 1009, 1013, 1014, 1015, 1020])]
PUR = [('alice', 'keyboard', '2026-11-01'), ('alice', 'mouse', '2026-11-05'), ('alice', 'keyboard', '2026-11-20'), ('bob', 'keyboard', '2026-11-02'), ('bob', 'keyboard', '2026-11-03'),
       ('bob', 'monitor', '2026-11-04'), ('carol', 'mouse', '2026-11-10'), ('carol', 'keyboard', '2026-11-08'), ('carol', 'mouse', '2026-11-09'), ('dave', 'mouse', '2026-11-12'),
       ('dave', 'monitor', '2026-11-13'), ('erin', 'keyboard', '2026-11-15'), ('erin', 'mouse', '2026-11-30'), ('erin', 'monitor', '2026-11-16'), ('frank', 'keyboard', '2026-12-01')]
LOGIN = [('kim', '2026-11-27 09:00:00'), ('kim', '2026-11-27 18:00:00'), ('kim', '2026-11-28 09:00:00'), ('kim', '2026-11-29 09:00:00'), ('kim', '2026-11-30 23:50:00'), ('kim', '2026-12-01 00:10:00'),
         ('kim', '2026-12-05 09:00:00'), ('lee', '2026-11-01 09:00:00'), ('lee', '2026-11-02 09:00:00'), ('lee', '2026-11-04 09:00:00'), ('lee', '2026-11-05 09:00:00'), ('lee', '2026-11-05 21:00:00'),
         ('lee', '2026-11-06 09:00:00'), ('lee', '2026-11-30 09:00:00'), ('park', '2025-12-30 09:00:00'), ('park', '2025-12-31 09:00:00'), ('park', '2026-01-01 09:00:00'),
         ('choi', '2026-11-10 09:00:00'), ('choi', '2026-11-12 09:00:00'), ('choi', '2026-11-14 09:00:00'), ('han', '2026-11-20 09:00:00'), ('han', '2026-11-21 09:00:00'),
         ('yoon', '2026-11-01 09:00:00'), ('yoon', '2026-11-02 09:00:00'), ('yoon', '2026-11-03 09:00:00'), ('yoon', '2026-11-04 09:00:00'), ('yoon', '2026-11-10 09:00:00'),
         ('yoon', '2026-11-11 09:00:00'), ('yoon', '2026-11-12 09:00:00'), ('yoon', '2026-11-13 09:00:00'), ('seo', '2026-02-27 09:00:00'), ('seo', '2026-02-28 09:00:00'), ('seo', '2026-03-01 09:00:00')]
STAFF = [(1, 'Ann', None), (2, 'Bob', 1), (3, 'Cat', 1), (4, 'Dan', 2), (5, 'Eve', 2), (6, 'Fay', 4), (7, 'Gus', 4), (8, 'Hal', 6), (9, 'Ian', 3), (10, 'Jun', 9)]
MEM = [(1, 'm1', '010-1234-5678'), (2, 'm2', '01012345678'), (3, 'm3', '010-123-4567'), (4, 'm4', '010-1234-5678 '), (5, 'm5', 'tel 010-1234-5678'), (6, 'm6', '010-ABCD-5678'),
       (7, 'm7', None), (8, 'm8', '011-1234-5678'), (9, 'm9', '010-9876-5432'), (10, 'm10', '010-1234-56789'), (11, 'm11', '010.1234.5678'), (12, 'm12', '')]
EV = [(1, '{"user":"kim","plan":"pro","billing":{"amount":9900,"currency":"KRW"}}'), (2, '{"user":"lee","plan":"pro","billing":{"amount":9900,"currency":"KRW"}}'),
      (3, '{"user":"park","plan":"basic","billing":{"amount":"4900","currency":"KRW"}}'), (4, '{"user":"choi","plan":"basic"}'),
      (5, '{"user":"han","plan":null,"billing":{"amount":0}}'), (6, '{"user":"yoon","billing":{"amount":2900,"currency":"KRW"}}'),
      (7, '{"user":"lim","plan":"team","billing":{"amount":29000,"currency":"KRW"},"tags":["a"]}'), (8, '{"user":"oh","plan":"pro","billing":{"amount":null}}')]
SALES = [(1, 'East', 'A', 10), (2, 'East', 'A', 5), (3, 'East', 'B', 7), (4, 'West', 'A', 3), (5, 'West', 'B', 4), (6, 'West', 'B', 6), (7, None, 'A', 2), (8, None, 'B', 1), (9, 'East', 'C', 1)]
LABSQL = ("DROP DATABASE IF EXISTS lab; CREATE DATABASE lab CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci; USE lab; "
 "DROP USER IF EXISTS 'chkro'@'localhost'; CREATE USER 'chkro'@'localhost'; GRANT SELECT ON lab.* TO 'chkro'@'localhost'; GRANT USAGE ON *.* TO 'chkro'@'localhost' WITH MAX_STATEMENT_TIME 5; "
 "CREATE TABLE bookings (id INT PRIMARY KEY, room VARCHAR(10) NOT NULL, who VARCHAR(20) NOT NULL, start_at DATETIME NOT NULL, end_at DATETIME NOT NULL) ENGINE=InnoDB; "
 "CREATE TABLE invoices (no INT PRIMARY KEY, issued_on DATE NOT NULL, amount INT NOT NULL) ENGINE=InnoDB; "
 "CREATE TABLE purchases (id INT AUTO_INCREMENT PRIMARY KEY, customer VARCHAR(20) NOT NULL, item VARCHAR(20) NOT NULL, bought_on DATE NOT NULL) ENGINE=InnoDB; "
 "CREATE TABLE logins (id INT AUTO_INCREMENT PRIMARY KEY, user_name VARCHAR(20) NOT NULL, login_at DATETIME NOT NULL) ENGINE=InnoDB; "
 "CREATE TABLE staff (id INT PRIMARY KEY, name VARCHAR(20) NOT NULL, boss_id INT) ENGINE=InnoDB; "
 "CREATE TABLE members (id INT PRIMARY KEY, name VARCHAR(20) NOT NULL, phone VARCHAR(30)) ENGINE=InnoDB; "
 "CREATE TABLE events (id INT PRIMARY KEY, payload JSON NOT NULL) ENGINE=InnoDB; "
 "CREATE TABLE sales (id INT PRIMARY KEY, region VARCHAR(10), category VARCHAR(10) NOT NULL, qty INT NOT NULL) ENGINE=InnoDB; "
 + ins('bookings', BOOK) + ins('invoices', INV) + ins('purchases', PUR, '(customer,item,bought_on)') + ins('logins', LOGIN, '(user_name,login_at)') + ins('staff', STAFF)
 + ins('members', MEM) + ins('events', EV) + ins('sales', SALES))
def put(path, text): return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"
SETUP = DBUP + "; " + put('/tmp/.lab_setup.sql', LABSQL) + "; mariadb < /tmp/.lab_setup.sql; rm -f /tmp/.lab_setup.sql; " + CLEAN
GUARD = r"'[\\][!.]'"

KILL = "mariadb -N -e \"SELECT CONCAT('KILL ',id,';') FROM information_schema.processlist WHERE user='chkro'\" > /tmp/.c_k.sql 2>/dev/null; mariadb < /tmp/.c_k.sql >/dev/null 2>&1; "
def same(label, qf, ref, extra=None, srt=False):
    """저장한 SQL(qf)의 결과가 정답 쿼리(ref)의 결과와 같은지. extra 가 있으면 새 행을 끼워 넣고 다시 비교한 뒤 처음 상태로 되돌린다."""
    pre = put('/tmp/.c_ref.sql', ref) + '; rm -f /tmp/.c_a.out /tmp/.c_b.out; '
    run = (f"mariadb -N lab < /tmp/.c_ref.sql > /tmp/.c_b.out; if grep -Eq {GUARD} {qf}; then : > /tmp/.c_a.out; "
           f"else timeout 8 mariadb --binary-mode -uchkro -N lab < {qf} > /tmp/.c_a.out 2>/dev/null; fi; ")
    if srt: run += "sort /tmp/.c_a.out -o /tmp/.c_a.out; sort /tmp/.c_b.out -o /tmp/.c_b.out; "
    cmpc = "[ -s /tmp/.c_b.out ] && cmp -s /tmp/.c_a.out /tmp/.c_b.out; r=$?; " + KILL
    if extra is None: return chk(label, pre + run + cmpc + "rm -f /tmp/.c_*; [ $r = 0 ]")
    return chk(label, pre + put('/tmp/.c_extra.sql', extra) + "; " + put('/tmp/.c_full.sql', LABSQL) + "; mariadb lab < /tmp/.c_extra.sql; " + run + cmpc + "mariadb < /tmp/.c_full.sql; rm -f /tmp/.c_*; [ $r = 0 ]")

b = SetBuilder(722, 'SQL 조회 실습 4: 겹치는 예약, 빠진 번호, 둘 다 산 고객, 연속 접속, 조직도, 전화번호 형식, JSON 로그, 소계',
               '운영 데이터에서 자주 나오는 조회 문제를 직접 SQL 로 작성합니다. 같은 방에 겹쳐 잡힌 예약 찾기, 송장 번호에서 빠진 구간 찾기, 두 상품을 모두 산 고객과 세트 완성일, 가장 길게 이어진 접속 일수, 본부장 아래 모든 직원, 형식이 틀린 전화번호, JSON 열로 쌓인 로그의 요금제별 집계, 지역·분류별 합계에 소계와 총합계 넣기를 다룹니다. 정규식 비교, 번호 뽑기, 재귀 조회 순서도 짚습니다.',
               'linux-db', '데이터베이스', 44, 90, '🔎',
               [{"title": "WITH (recursive CTE)", "url": "https://mariadb.com/kb/en/with/"}, {"title": "JSON_VALUE", "url": "https://mariadb.com/kb/en/json_value/"}, {"title": "REGEXP_REPLACE", "url": "https://mariadb.com/kb/en/regexp_replace/"}, {"title": "SELECT ... WITH ROLLUP", "url": "https://mariadb.com/kb/en/select-with-rollup/"}], 722)
COMMON = '\n\n`lab` 데이터베이스에 `bookings`, `invoices`, `purchases`, `logins`, `staff`, `members`, `events`, `sales` 표가 있습니다. (`SHOW TABLES;`, `DESCRIBE bookings;` 로 열을 보세요.) SQL 을 파일로 저장하면, 채점이 읽기 전용 계정으로 `mariadb -N lab < 파일` 처럼 직접 실행해 정답 쿼리의 결과와 비교합니다. 정답 값을 손으로 적은 파일은 데이터가 바뀌면 틀립니다. 채점은 `lab` 데이터베이스를 처음 상태로 다시 만들기 때문에, 연습 중 직접 만든 뷰·임시 표 같은 것은 채점 뒤 사라집니다.'
def sol(n, sql, note): return f"cat > /tmp/q{n}.sql <<'EOF'\n{sql}\nEOF\nmariadb -N lab < /tmp/q{n}.sql\n\n# {note}"
def has(n): return chk('SQL 파일이 있다', f'[ -s /tmp/q{n}.sql ]')

# 1
REF1 = "SELECT a.id, b.id FROM bookings a JOIN bookings b ON a.room=b.room AND a.id<b.id AND a.start_at<b.end_at AND b.start_at<a.end_at ORDER BY a.id, b.id"
b.nt('같은 방을 겹쳐 잡은 예약 쌍 찾기',
     '회의실 예약(`bookings`)에 같은 방(`room`)을 겹치는 시간으로 잡은 예약이 있는지 점검하려 합니다. 한 예약이 **10:00 에 끝나고** 다른 예약이 **10:00 에 시작하는 것은 겹친 것이 아닙니다.** 한 예약이 다른 예약의 시간을 통째로 품고 있는 경우와 시작·끝 시각이 똑같은 경우는 겹친 것입니다.\n\n겹치는 **예약 쌍**마다 한 줄씩, 열은 순서대로 (1) 작은 쪽 예약 `id` (2) 큰 쪽 예약 `id` 로 뽑고(같은 쌍이 두 번 나오면 안 됩니다) `(1)`, `(2)` 오름차순으로 정렬하는 SQL 을 `/tmp/q1.sql` 에 저장하세요.' + COMMON,
     '같은 표를 두 번 불러 짝을 짓고, 같은 방이면서 서로 다른 예약인 쌍만 남깁니다. 두 구간이 겹치지 않는 경우를 먼저 생각하면 겹치는 조건이 더 쉽게 나옵니다. 맞닿기만 한 쌍과 한쪽이 다른 쪽 안에 들어가는 쌍을 직접 만들어 보세요.',
     sol(1, "SELECT a.id, b.id\nFROM bookings a JOIN bookings b\n  ON a.room = b.room AND a.id < b.id\n AND a.start_at < b.end_at AND b.start_at < a.end_at\nORDER BY a.id, b.id;",
         "두 구간이 겹치지 않는 경우는 '한쪽이 끝난 뒤에 다른 쪽이 시작'뿐이다. 그 반대인 a.start < b.end 이고 b.start < a.end 가 겹침이며, 등호를 넣지 않아 맞닿은 것은 제외되고 포함 관계와 똑같은 구간은 잡힌다. a.id < b.id 로 같은 쌍이 두 번 나오는 것을 막는다"),
     SETUP, [has(1), same('실행 결과(순서까지)가 정답 쿼리와 같다', '/tmp/q1.sql', REF1),
             same('새 예약이 생겨도 같다', '/tmp/q1.sql', REF1,
                  extra=ins('bookings', [(9001, 'R4', 'x', '2026-12-02 10:00:00', '2026-12-02 12:00:00'), (9002, 'R4', 'y', '2026-12-02 11:00:00', '2026-12-02 12:30:00'), (9003, 'R4', 'z', '2026-12-02 12:30:00', '2026-12-02 13:00:00'),
                                         (9004, 'R5', 'x', '2026-12-02 13:00:00', '2026-12-02 14:00:00'), (9005, 'R5', 'y', '2026-12-02 12:00:00', '2026-12-02 15:00:00'), (9006, 'R5', 'z', '2026-12-02 15:00:00', '2026-12-02 15:30:00'),
                                         (9007, 'R1', 'w', D + '08:00:00', D + '09:00:00'), (9008, 'R1', 'w', D + '11:59:59', D + '12:00:01')]))])
# 2
REF2 = "SELECT no+1, nxt-1 FROM (SELECT no, LEAD(no) OVER (ORDER BY no) AS nxt FROM invoices) t WHERE nxt-no>1 ORDER BY 1"
b.nt('빠진 송장 번호 구간 찾기',
     '송장 번호(`invoices.no`)는 발행할 때마다 1 씩 커지며 빠짐이 없어야 하는데, 중간에 번호가 사라진 곳이 있다는 제보가 들어왔습니다. **가장 작은 번호와 가장 큰 번호 사이에서 빠진 번호를 연속된 구간 단위로** 알려 주세요. 예를 들어 번호가 `1, 2, 6, 7, 9` 로 있으면 빠진 구간은 `3~5`, `8~8` 두 줄입니다.\n\n열은 순서대로 (1) 구간의 **첫 번호** (2) 구간의 **끝 번호**, 구간이 하나뿐인 번호면 두 값이 같습니다. 첫 번호 오름차순으로 정렬하는 SQL 을 `/tmp/q2.sql` 에 저장하세요.' + COMMON,
     '번호 한 줄을 그 앞뒤 줄과 나란히 놓고 볼 수 있는 방법을 찾아보세요. 예를 들어 `1, 2, 6` 에서 빠진 번호가 어디서 시작하고 끝나는지 손으로 적어 보면 방법이 보입니다.',
     sol(2, "SELECT no + 1, nxt - 1\nFROM (SELECT no, LEAD(no) OVER (ORDER BY no) AS nxt FROM invoices) t\nWHERE nxt - no > 1\nORDER BY 1;",
         "각 번호 뒤에 이어지는 다음 번호(LEAD)를 옆에 붙여 차이가 1 보다 큰 줄만 남기면, 현재+1 이 빈 구간의 시작이고 다음-1 이 끝이다. 마지막 번호는 다음이 NULL 이라 비교가 거짓이 되어 자동으로 빠진다. LEAD 없이 NOT EXISTS 로 '다음 번호가 없는 번호'를 시작점으로 잡고 그 뒤의 가장 작은 번호를 서브쿼리로 구해도 같다"),
     SETUP, [has(2), same('실행 결과(순서까지)가 정답 쿼리와 같다', '/tmp/q2.sql', REF2),
             same('번호가 채워지거나 늘어도 같다', '/tmp/q2.sql', REF2,
                  extra=ins('invoices', [(1007, '2026-11-20', 500), (1011, '2026-11-21', 500), (1022, '2026-11-22', 500), (1023, '2026-11-23', 500), (1030, '2026-11-24', 500)]))])
# 3
REF3 = "SELECT customer, MAX(d) FROM (SELECT customer, item, MIN(bought_on) d FROM purchases WHERE item IN ('keyboard','mouse') GROUP BY customer, item) t GROUP BY customer HAVING COUNT(*)=2 ORDER BY customer"
b.nt('키보드와 마우스를 둘 다 산 고객: 세트 완성일',
     '"키보드와 마우스를 **둘 다** 사 본 고객"에게 쿠폰을 보내려 합니다(`purchases` 표, `item` 값은 `keyboard`, `mouse`, `monitor` 등). 같은 상품을 여러 번 샀어도 그 상품은 한 번 산 것으로 봅니다. 한쪽만 산 고객과 모니터만 산 고객은 대상이 아닙니다.\n\n열은 순서대로 (1) 고객 이름 (2) **세트 완성일**: 키보드를 **처음** 산 날과 마우스를 **처음** 산 날 중 **더 늦은 날** 입니다. 고객 이름 순으로 정렬하는 SQL 을 `/tmp/q3.sql` 에 저장하세요.' + COMMON,
     '같은 상품을 두 번 산 고객이 있다는 점을 먼저 주목하세요. 줄 수로 세면 어떤 고객에게 속는지 직접 실행해 확인해 보세요. 세트 완성일이 무엇의 최소·최대인지도 따져 보세요.',
     sol(3, "SELECT customer, MAX(d)\nFROM (SELECT customer, item, MIN(bought_on) AS d\n      FROM purchases WHERE item IN ('keyboard', 'mouse')\n      GROUP BY customer, item) t\nGROUP BY customer HAVING COUNT(*) = 2\nORDER BY customer;",
         "먼저 (고객, 상품) 별로 첫 구매일을 한 줄로 만든 뒤 고객별로 다시 묶어, 줄이 2개인 고객이 둘 다 산 고객이다. 처음부터 HAVING COUNT(*) = 2 로 세면 키보드를 두 번 산 고객이 통과하고, 첫 구매일의 늦은 쪽이 세트 완성일이라 MAX 를 쓴다. COUNT(DISTINCT item) = 2 로 한 번에 세고 완성일은 별도 조인으로 구해도 같다"),
     SETUP, [has(3), same('실행 결과(순서까지)가 정답 쿼리와 같다', '/tmp/q3.sql', REF3),
             same('새 구매가 생겨도 같다', '/tmp/q3.sql', REF3,
                  extra=ins('purchases', [('gina', 'keyboard', '2026-12-02'), ('gina', 'mouse', '2026-12-02'), ('hank', 'mouse', '2026-12-03'), ('hank', 'mouse', '2026-12-04'), ('ivan', 'keyboard', '2026-12-01'), ('ivan', 'mouse', '2026-11-01'),
                                          ('ivan', 'monitor', '2026-12-05'), ('frank', 'mouse', '2026-12-06')], '(customer,item,bought_on)'))])
# 4
REF4 = ("SELECT user_name, MAX(c) FROM (SELECT user_name, COUNT(*) c FROM (SELECT user_name, d, DATE_SUB(d, INTERVAL ROW_NUMBER() OVER (PARTITION BY user_name ORDER BY d) DAY) g "
        "FROM (SELECT DISTINCT user_name, DATE(login_at) d FROM logins) x) y GROUP BY user_name, g) z GROUP BY user_name HAVING MAX(c)>=3 ORDER BY MAX(c) DESC, user_name")
b.nt('연속으로 접속한 날짜: 가장 길게 이어진 출석 일수',
     '출석 이벤트로 **3일 이상 연속으로 접속한 사용자**를 찾으려 합니다(`logins` 표, 한 사용자가 하루에 여러 번 접속할 수 있습니다). **날짜가 하루도 빠지지 않고 이어진 것**만 연속으로 봅니다. 사용자별로 가장 길게 이어진 일수가 3 이상인 사용자만 보여 주세요.\n\n열은 순서대로 (1) `user_name` (2) 가장 길게 이어진 **연속 일수**이고, 일수가 큰 순서, 같으면 `user_name` 글자 순으로 정렬합니다. 월말·연말·2월 말을 넘어가는 연속도 맞아야 합니다. SQL 을 `/tmp/q4.sql` 에 저장하세요.' + COMMON,
     '같은 날 여러 번 접속한 기록이 결과를 어떻게 흔드는지 먼저 생각해 보세요. 날짜가 하루씩 이어진다는 것과 순번이 하나씩 늘어난다는 것을 함께 쓸 수 있는 방법이 있습니다.',
     sol(4, "SELECT user_name, MAX(c)\nFROM (SELECT user_name, COUNT(*) AS c\n      FROM (SELECT user_name, d,\n                   DATE_SUB(d, INTERVAL ROW_NUMBER() OVER (PARTITION BY user_name ORDER BY d) DAY) AS g\n            FROM (SELECT DISTINCT user_name, DATE(login_at) AS d FROM logins) x) y\n      GROUP BY user_name, g) z\nGROUP BY user_name HAVING MAX(c) >= 3\nORDER BY MAX(c) DESC, user_name;",
         "날짜에서 '그 사용자의 날짜 순번'만큼 일수를 빼면 연속인 날짜끼리 같은 값(g)이 되어, (사용자, g) 로 묶은 개수가 한 번의 연속 일수다. 같은 날 접속은 DISTINCT 로 하루로 먼저 줄이지 않으면 순번이 어긋나 연속이 끊긴다. 날짜 계산을 DATE_SUB 로 하므로 월말·연말·2월 말도 저절로 맞는다"),
     SETUP, [has(4), same('실행 결과(순서까지)가 정답 쿼리와 같다', '/tmp/q4.sql', REF4),
             same('새 접속 기록이 생겨도 같다', '/tmp/q4.sql', REF4,
                  extra=ins('logins', [('lee', '2026-11-03 09:00:00'), ('lee', '2026-11-03 09:05:00'), ('han', '2026-11-22 09:00:00'), ('ann', '2028-02-28 09:00:00'), ('ann', '2028-02-29 23:59:00'), ('ann', '2028-03-01 00:00:00'),
                                       ('ann', '2028-03-03 09:00:00'), ('ann', '2028-03-04 09:00:00'), ('bo', '2026-12-31 09:00:00'), ('bo', '2027-01-01 09:00:00'), ('bo', '2027-01-02 09:00:00'), ('bo', '2027-01-03 09:00:00'), ('bo', '2027-01-04 09:00:00')], '(user_name,login_at)'))])
# 5
REF5 = ("WITH RECURSIVE t(id, name, depth) AS (SELECT id, name, 1 FROM staff WHERE boss_id=2 UNION ALL SELECT s.id, s.name, t.depth+1 FROM staff s JOIN t ON s.boss_id=t.id) SELECT id, name, depth FROM t ORDER BY depth, id")
b.nt('2번 본부장 아래 모든 사람: 몇 단계 아래인지까지',
     '조직도 표 `staff` 에는 직원마다 직속 상사의 `id` 가 `boss_id` 로 적혀 있습니다(맨 위 사람은 `boss_id` 가 NULL). 본부 개편을 앞두고 **`id` 가 2 인 본부장 아래에 있는 모든 직원**(직속 부하, 그 부하의 부하, 그 아래 단계 전부)을 뽑으려 합니다. 본부장 본인은 뺍니다. 단계가 몇 개인지는 정해져 있지 않으니, 지금 조직도보다 깊어져도 맞아야 합니다.\n\n열은 순서대로 (1) 직원 `id` (2) 이름 (3) **본부장 기준 몇 단계 아래인지**(직속 부하는 1, 그 부하의 부하는 2 ...) 이고, 단계 오름차순, 같으면 `id` 오름차순으로 정렬합니다. SQL 을 `/tmp/q5.sql` 에 저장하세요.' + COMMON,
     '한 단계씩만 따라가는 JOIN 을 여러 번 겹쳐 쓰면 단계가 늘 때마다 고쳐야 합니다. 자기 자신의 결과를 다시 불러 쓸 수 있는 조회 방식을 찾아보세요. 시작할 행을 정하는 부분과, 이미 나온 행에 다음 단계를 붙이는 부분으로 나뉩니다.',
     sol(5, "WITH RECURSIVE t(id, name, depth) AS (\n  SELECT id, name, 1 FROM staff WHERE boss_id = 2\n  UNION ALL\n  SELECT s.id, s.name, t.depth + 1 FROM staff s JOIN t ON s.boss_id = t.id\n)\nSELECT id, name, depth FROM t ORDER BY depth, id;",
         "재귀 CTE 는 시작 행(직속 부하)에 '이미 나온 행의 부하'를 UNION ALL 로 계속 붙이다가 더 붙일 행이 없으면 멈춘다. 깊이 열을 1 에서 시작해 하나씩 더한다. 본부장 본인은 시작 행에 넣지 않았으니 결과에서 빠진다. JOIN 을 몇 번 겹치는 방식은 지금 단계 수에만 맞아 조직이 깊어지면 틀린다"),
     SETUP, [has(5), same('실행 결과(순서까지)가 정답 쿼리와 같다', '/tmp/q5.sql', REF5),
             same('조직이 더 깊어져도 같다', '/tmp/q5.sql', REF5,
                  extra=ins('staff', [(11, 'Kai', 8), (12, 'Lea', 5), (13, 'Max', 3), (14, 'Noa', 11), (15, 'Oli', 14), (16, 'Pia', 15), (17, 'Quin', 9)]))])
# 6
REF6 = "SELECT id, REGEXP_REPLACE(phone,'[^0-9]','') FROM members WHERE phone IS NOT NULL AND phone NOT REGEXP '^010-[0-9]{4}-[0-9]{4}$' ORDER BY id"
b.nt('형식이 틀린 전화번호와 숫자만 남긴 값',
     '회원 표(`members`)의 전화번호(`phone`)를 정리하려 합니다. 올바른 형식은 **`010`, 하이픈, 숫자 4자리, 하이픈, 숫자 4자리**(예: `010-1234-5678`)이고, 앞뒤에 다른 글자나 공백이 붙어 있어도 틀린 것입니다. 전화번호가 비어 있는(NULL) 회원은 "모르는 것"이라 이번 대상이 아닙니다. 빈 글자(`\'\'`)는 틀린 번호입니다.\n\n**형식이 틀린 회원**마다 열은 순서대로 (1) 회원 `id` (2) 전화번호에서 **숫자가 아닌 글자를 모두 지우고 숫자만 남긴 값** 이고, `id` 오름차순으로 정렬합니다. SQL 을 `/tmp/q6.sql` 에 저장하세요.' + COMMON,
     '`LIKE` 로 형식을 걸러 보고, 어떤 틀린 번호가 통과하는지 확인해 보세요. 글자 패턴을 더 정확하게 쓸 수 있는 도구와, 값에서 특정 종류의 글자만 지우는 함수를 찾아보세요.',
     sol(6, "SELECT id, REGEXP_REPLACE(phone, '[^0-9]', '')\nFROM members\nWHERE phone IS NOT NULL AND phone NOT REGEXP '^010-[0-9]{4}-[0-9]{4}$'\nORDER BY id;",
         "정규식에서 ^ 와 $ 로 처음과 끝을 고정하고 [0-9]{4} 로 숫자 4자리를 요구한다. 고정하지 않으면 'tel 010-...' 이나 자릿수가 많은 값이 통과하고, LIKE '010-____-____' 는 ABCD 같은 글자도 받아 준다. NULL 은 NOT REGEXP 의 결과가 NULL 이라 어차피 빠지지만 의도를 드러내려고 IS NOT NULL 도 쓴다. 숫자만 남기는 것은 REGEXP_REPLACE 로 [^0-9] 를 지운다 (REPLACE 로 하이픈만 지우면 공백·글자가 남는다)"),
     SETUP, [has(6), same('실행 결과(순서까지)가 정답 쿼리와 같다', '/tmp/q6.sql', REF6),
             same('새 회원이 생겨도 같다', '/tmp/q6.sql', REF6,
                  extra=ins('members', [(9001, 'n1', '010-0000-0000'), (9002, 'n2', ' 010-1111-2222'), (9003, 'n3', '010-2222-333'), (9004, 'n4', '82-10-1234-5678'), (9005, 'n5', None), (9006, 'n6', '010-1111-2222-'), (9007, 'n7', '010-12a4-5678')]))])
# 7
REF7 = ("SELECT COALESCE(JSON_VALUE(payload,'$.plan'),'(없음)') p, COUNT(*), COALESCE(SUM(CAST(JSON_VALUE(payload,'$.billing.amount') AS UNSIGNED)),0) s FROM events GROUP BY p ORDER BY s DESC, p")
b.nt('이벤트 로그 속 요금제별 건수와 금액 (JSON 열)',
     '결제 이벤트 로그(`events`)는 한 건이 JSON 글자 하나로 `payload` 열에 쌓여 있습니다. 예를 들어 `{"user":"kim","plan":"pro","billing":{"amount":9900,"currency":"KRW"}}` 처럼 요금제는 `plan`, 금액은 안쪽 `billing` 의 `amount` 에 있습니다. 어떤 줄은 `plan` 이 없거나 `null` 이고, 어떤 줄은 `billing` 이 없거나 `amount` 가 `null` 이거나 숫자가 글자("4900")로 들어 있습니다.\n\n요금제별로 열은 순서대로 (1) 요금제 이름(`plan` 이 없거나 `null` 이면 **`(없음)`** 이라는 글자로 합쳐 한 줄) (2) 이벤트 **건수** (3) `amount` 의 **합계**(없거나 `null` 이면 0 으로 칩니다) 이고, **합계가 큰 순**, 같으면 요금제 글자 순으로 정렬합니다. 숫자가 글자(`"4900"`)로 들어 있는 금액도 금액으로 더합니다. 요금제 이름에 따옴표가 붙으면 안 됩니다. JSON 글자에서 값을 꺼내는 함수를 찾아 쓰세요. SQL 을 `/tmp/q7.sql` 에 저장하세요.' + COMMON,
     'JSON 글자에서 경로로 값을 꺼내는 함수가 있습니다. 같은 일을 하는 함수가 둘 이상인데, 글자 값에 따옴표가 붙는지가 다릅니다. 키가 없을 때와 null 일 때 결과가 어떻게 나오는지 직접 SELECT 해 보세요.',
     sol(7, "SELECT COALESCE(JSON_VALUE(payload, '$.plan'), '(없음)') AS p, COUNT(*),\n       COALESCE(SUM(CAST(JSON_VALUE(payload, '$.billing.amount') AS UNSIGNED)), 0) AS s\nFROM events GROUP BY p ORDER BY s DESC, p;",
         "JSON_VALUE 는 값을 글자/숫자로 꺼내고 키가 없거나 JSON null 이면 SQL NULL 을 돌려줘 COALESCE 로 라벨을 붙일 수 있다. JSON_EXTRACT 는 글자 값에 따옴표가 붙은 JSON 형태로 꺼내고 null 이 'null' 글자가 되어 라벨 처리가 어긋난다. 중첩 키는 '$.billing.amount' 처럼 점으로 잇는다"),
     SETUP, [has(7), same('실행 결과(순서까지)가 정답 쿼리와 같다', '/tmp/q7.sql', REF7),
             same('새 이벤트가 생겨도 같다', '/tmp/q7.sql', REF7,
                  extra=ins('events', [(9001, '{"user":"a","plan":"team","billing":{"amount":1000}}'), (9002, '{"user":"b","plan":"free"}'), (9003, '{"user":"c","plan":"free","billing":{"amount":null}}'),
                                         (9005, '{"user":"e","billing":{"amount":"700"}}')]))])
# 8
REF8 = ("SELECT COALESCE(r,'합계'), COALESCE(c,IF(r IS NULL,'합계','소계')), SUM(q) FROM (SELECT COALESCE(region,'미지정') r, category c, qty q FROM sales) t GROUP BY r, c WITH ROLLUP")
b.nt('지역·분류별 수량과 소계·총합계 한 번에',
     '판매 수량 보고서(`sales` 표: 지역 `region`, 분류 `category`, 수량 `qty`)를 한 장으로 만들려 합니다. 보고서에는 세 종류의 줄이 있어야 합니다. (가) **지역·분류별** 수량 합계 (나) 지역마다 그 지역 전체의 **소계** 줄 — 분류 칸에 **`소계`** 라고 적습니다 (다) 맨 끝의 **전체 총합계** 한 줄 — 지역 칸과 분류 칸 모두 **`합계`** 라고 적습니다. 지역이 비어 있는(NULL) 판매는 **`미지정`** 이라는 지역으로 보고, 그 지역도 소계를 가집니다.\n\n열은 순서대로 (1) 지역 (2) 분류 (3) 수량 합계입니다. 줄의 순서는 채점에서 따지지 않습니다. 소계와 총합계를 한 번에 내 주는 GROUP BY 옵션이 있으니 찾아 쓰세요(다른 방법으로 만들어도 됩니다). SQL 을 `/tmp/q8.sql` 에 저장하세요.' + COMMON,
     '여러 단계의 합계를 한 번에 내는 GROUP BY 의 옵션이 있습니다. 그 합계 줄에서는 묶는 열의 값이 NULL 로 나옵니다. 그런데 원래 NULL 인 지역이 있으면 합계 줄의 NULL 과 구분이 안 됩니다. 이름을 붙여야 할 값을 합계 줄이 만들어지기 전에 바꿔 두면 어떨까요.',
     sol(8, "SELECT COALESCE(r, '합계'), COALESCE(c, IF(r IS NULL, '합계', '소계')), SUM(q)\nFROM (SELECT COALESCE(region, '미지정') AS r, category AS c, qty AS q FROM sales) t\nGROUP BY r, c WITH ROLLUP;",
         "GROUP BY r, c WITH ROLLUP 은 (지역, 분류) 합계에 지역 소계(c 가 NULL)와 총합계(r, c 모두 NULL)를 더해 준다. 진짜 NULL 지역이 소계 NULL 과 섞이지 않게 안쪽 서브쿼리에서 먼저 '미지정' 으로 바꾼다. 소계 줄의 c 는 r 이 있으면 '소계', r 도 NULL 이면 '합계' 로 라벨을 붙인다. UNION ALL 세 개로 만들어도 같은 결과다"),
     SETUP, [has(8), same('실행 결과(줄 순서 무관)가 정답 쿼리와 같다', '/tmp/q8.sql', REF8, srt=True),
             same('새 판매가 생겨도 같다', '/tmp/q8.sql', REF8, srt=True,
                  extra=ins('sales', [(9001, 'North', 'A', 4), (9002, 'North', 'D', 6), (9003, None, 'D', 9), (9004, 'West', 'C', 2)]))])
# 9
b.choice('정규식 비교와 대소문자', '`lab` 같은 기본 설정(대소문자를 구분하지 않는 정렬 규칙 `utf8mb4_general_ci`)의 서버에서 `SELECT \'A-1\' REGEXP \'^a-1$\';` 를 실행하면 어떤 값이 나올까요?', '`REGEXP` 도 비교 연산자의 하나입니다. 글자 비교를 할 때 따르는 정렬 규칙이 같은지 실제로 실행해 보세요. 앞에 `BINARY` 를 붙이면 어떻게 달라지는지도 확인해 보세요.',
         ['1 이 나온다. 글자 비교가 정렬 규칙을 따라 대소문자를 구분하지 않기 때문이다', '0 이 나온다. 정규식 비교는 정렬 규칙과 상관없이 대소문자를 구분하기 때문이다', '오류가 난다. 대소문자가 다른 글자를 비교하려면 먼저 BINARY 로 바꿔야 하기 때문이다', 'NULL 이 나온다. 정규식은 열이 아닌 글자 값에는 적용되지 않기 때문이다'], 0,
         '`REGEXP` 는 열의 정렬 규칙을 따라서 `_ci`(case insensitive) 규칙이면 대소문자를 구분하지 않아 `\'A-1\' REGEXP \'^a-1$\'` 는 1 입니다. 대소문자를 구분하려면 `\'A-1\' REGEXP BINARY \'^a-1$\'` 처럼 `BINARY` 를 붙이거나 열의 정렬 규칙을 `_bin` 으로 바꿉니다(결과 0). 형식 검사를 정규식으로 할 때 알파벳 대소문자 규칙을 따로 확인하지 않으면 의도와 다르게 통과하거나 걸러질 수 있습니다.')
# 10
b.fill('글자 속 번호를 뽑아 다음 번호 만들기', '티켓 번호 `ticket-2026-0042` 에서 **끝의 숫자 부분만 뽑아** 거기에 1 을 더해 다음 번호 43 을 구합니다. 빈칸에 알맞은 함수를 고르세요.', '글자 일부를 정규식 패턴으로 찾아 그 부분만 돌려주는 함수입니다. 패턴에 맞는 위치가 아니라 글자 자체가 필요합니다.',
       "SELECT {0}('ticket-2026-0042', '[0-9]+$') + 1 AS next_no;", ['REGEXP_SUBSTR', 'REGEXP_REPLACE', 'REGEXP_INSTR', 'SUBSTRING', 'LOCATE'], [0],
       '`REGEXP_SUBSTR(글자, 패턴)` 은 패턴에 맞는 첫 부분 글자(`0042`)를 돌려주고, 숫자로 바뀌어 `+ 1` 이 43 이 됩니다. `REGEXP_REPLACE` 는 인자가 셋(글자, 패턴, 바꿀 글자)이어야 해서 둘만 쓰면 오류(ERROR 1582)가 나고, `REGEXP_INSTR` 는 맞는 부분의 **위치** 를 돌려줍니다. `SUBSTRING` 의 둘째 인자는 시작 위치 숫자라 패턴을 받지 못합니다.')
# 11
b.order('조직도 아래 직원을 재귀로 뽑는 쿼리 만드는 순서', '본부장 아래 모든 직원을 단계 수와 함께 뽑는 재귀 CTE 쿼리를 새로 쓰려 합니다. 각 단계는 앞 단계에서 만든 것을 바탕으로 쓰며, 안쪽(WITH) 부분을 모두 끝낸 뒤에 바깥 SELECT 를 쓰고, 값 대조는 쿼리가 완성된 뒤에 합니다. 안전하게 쓰는 순서로 놓으세요.',
        '시작할 행이 없으면 이어 붙일 것도 없습니다. 멈추는 조건이 쓰는 열은 어디서 만들어지는지 생각해 보세요.',
        ['바깥 SELECT 로 결과를 단계와 번호 순서로 정렬해 내보낸다', '시작 행을 고르는 SELECT 를 단계 1 열과 함께 쓰고 단독으로 실행해 본다', '손으로 센 부하 수와 쿼리가 돌려준 줄 수를 맞춰 본다', '이미 나온 행에 그 부하를 붙이고 단계를 하나 늘리는 부분을 UNION ALL 로 잇는다', '단계가 너무 깊어지면 멈추는 조건을 이어 붙이는 부분에 더한다'], [1, 3, 4, 0, 2],
        '시작 행 -> 이어 붙이는 부분 -> 멈춤 조건 -> 바깥 SELECT -> 대조 순서입니다. 시작 행을 먼저 단독으로 확인하면 어디서부터 시작하는지 틀리지 않았음을 알 수 있고, 멈춤 조건은 단계 열이 만들어진 뒤에야 쓸 수 있습니다. 순환하는 데이터(자기 자신이 상사)가 있으면 재귀가 끝나지 않으니 단계 상한을 두는 것이 안전합니다. 마지막에는 직접 센 수와 맞춰 봅니다.')

if __name__ == '__main__':
    preview(b)
