import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 737: SQL 조회 실습 5 - 이동 평균·부서 평균 비교·주문 시점 가격·4분위·빈 값 채우기·양쪽 대조·누적 80%·중앙값 (단원 44 "SQL 2 · JOIN·서브쿼리·윈도" 의 실습 짝)
# 비교한 기존 세트(데이터베이스 터미널 + 퀴즈 전체, 형제 세트 set641~732 제목과 퀴즈):
#  - 722(구간 겹침·번호 빈틈·둘 다 산 고객·연속 접속 일수·조직도 재귀 CTE·전화번호 REGEXP·JSON 열 집계·ROLLUP 소계 / 퀴즈: REGEXP 대소문자, REGEXP_SUBSTR, 재귀 CTE 순서)
#  - 706(LEFT JOIN ON/WHERE·JOIN 뒤 합계 증식·GROUP_CONCAT·공백/대소문자 중복·분류별 비중·TIMESTAMPDIFF·자연 정렬·이관 전후 <=>), 675(WHERE/HAVING·피벗·그룹별 최신 한 건·동점 포함 상위 3 등), 657(NULL 함정 등)
#  - 732(CASE UPDATE·댓글 수 재계산·로그 2건만 남기기·순위 저장·UNPIVOT·번호 이어 발급·동기화 — 모두 데이터 바꾸기), 687(UPDATE JOIN·서브쿼리 DELETE·업서트)
#  - 506(상관 서브쿼리를 JOIN 으로 바꾸기), 374/523(ROW_NUMBER·RANK·DENSE_RANK·PARTITION BY·누적 SUM OVER·LAG·그룹별 1등·WITH 입문), 372/522/510(LEFT JOIN IS NULL·평균보다 큰 주문(전체 평균)·IN/EXISTS/NOT EXISTS·FROM 절 서브쿼리·SELF JOIN·UNION), 331/141(JOIN 퀴즈)
#  - 퀴즈 전체: RANK 와 ROW_NUMBER 의 차이·동점일 때 순위·FULL OUTER JOIN 이 필요할 때·NOT IN 과 NULL 은 이미 있다. 윈도 프레임(ROWS/RANGE)·NTILE·MEDIAN·FIRST_VALUE·ANY/ALL 서브쿼리는 데이터베이스 분야 전체에서 터미널·퀴즈 모두 처음이다
# 이 세트의 새 각도(모두 SELECT 만으로 풀고, 새 행을 끼워 넣어도 맞아야 통과):
#  1 최근 3일 이동 평균: 하루에 여러 건인 로그를 먼저 일 단위로 줄인 뒤 윈도 프레임(ROWS BETWEEN) 으로 평균 (374/523 의 누적 합은 처음부터 지금까지, 프레임이 아니다)
#  2 (506 은 상관 서브쿼리를 JOIN 으로 바꾸는 성능 개선 — 여기는 부서별 평균 윈도 AVG 와 NULL 급여) 자기 부서 평균보다 많이 받는 사람: 부서 안에서 비교, NULL 급여·혼자인 부서 함정 (372/522 의 '평균보다 큰 것' 은 전체 평균 한 값)
#  3 주문 시점에 유효했던 단가: 가격 변경 이력에서 주문일 이전 중 가장 최근 것을 붙이는 JOIN, 단가가 없던 주문은 남기기 (조건 JOIN 이 행을 부풀리는 문제)
#  4 구매 합계로 고객을 4등분(NTILE): 주문 없는 고객 제외, 동점은 이름 순, 행 수가 4 로 안 나눠떨어지는 경우 (RANK 계열은 374/523/732)
#  5 비어 있는 센서 값을 직전 값으로 채우기: 값이 있는 행마다 번호를 늘려 묶음을 만들고 FIRST_VALUE (723~ 의 쉘 작업이나 732 의 UNPIVOT 과 무관)
#  6 예산표와 실적표 양쪽 대조: 어느 한쪽에만 있는 (월, 부서) 도 모두 보이기 (MariaDB 에는 FULL JOIN 이 없다. 510 퀴즈는 개념만)
#  7 누적 매출 80% 에 닿을 때까지의 상품: 합계를 먼저 만든 뒤 누적 비중, 동점이면 이름 순 (RANGE 기본 프레임이 동점 줄을 한꺼번에 더하는 함정)
#  8 서비스별 응답 시간 중앙값: 짝수 개면 가운데 두 값의 평균, NULL(시간 초과) 제외 (AVG 와 다른 대표값)
# 객관식(정렬 열이 같은 줄의 누적 합), 빈칸(ALL 로 모든 값보다 큰 행), 순서(빈 값 채우는 쿼리를 쌓는 순서)
# 채점: SQL 을 파일로 저장 -> 읽기 전용 계정(chkro, --binary-mode, 문장 5초 제한)이 '현재 데이터'와 '다른 데이터'에서 각각 실행 -> 정답 쿼리 결과와 비교. \! \. 클라이언트 명령은 막는다.
#  정답 쿼리는 학습자 SQL 보다 먼저 실행하고, 정답·임시 파일은 모든 경로에서 지운다. 학습자 실행은 timeout 으로 감싸고, 복원 전에 chkro 연결을 끊는다.

def sqlv(r): return '(' + ','.join('NULL' if v is None else (str(v) if isinstance(v, int) else "'" + v + "'") for v in r) + ')'
def ins(t, rows, cols=''): return f"INSERT INTO {t} {cols} VALUES " + ','.join(sqlv(r) for r in rows) + ";"
SALE = [(1, '2026-11-01', 100), (2, '2026-11-01', 50), (3, '2026-11-02', 201), (4, '2026-11-03', 90), (5, '2026-11-03', 30), (6, '2026-11-03', 40), (7, '2026-11-04', 300),
        (8, '2026-11-05', 121), (9, '2026-11-05', 80), (10, '2026-11-06', 50), (11, '2026-11-07', 211), (12, '2026-11-07', 100), (13, '2026-11-08', 70)]
PAY = [(1, 'Ann', 'eng', 5000), (2, 'Bob', 'eng', 4000), (3, 'Cat', 'eng', 6100), (4, 'Dan', 'eng', None), (5, 'Eve', 'ops', 3000), (6, 'Fay', 'ops', 3500), (7, 'Gus', 'ops', 3200),
       (8, 'Hal', 'sales', 7000), (9, 'Ian', 'hr', 4100), (10, 'Jun', 'hr', 4100), (11, 'Kim', 'hr', 4200)]
PRICE = [('pen', '2026-01-01', 100), ('pen', '2026-06-01', 120), ('pen', '2026-10-01', 150), ('cup', '2026-03-01', 900), ('cup', '2026-11-10', 1000), ('bag', '2026-12-01', 5000)]
OL = [(1, 'pen', '2026-05-31', 2), (2, 'pen', '2026-06-01', 1), (3, 'pen', '2026-11-15', 3), (4, 'cup', '2026-02-28', 1), (5, 'cup', '2026-11-09', 2), (6, 'cup', '2026-11-10', 2),
      (7, 'bag', '2026-11-30', 1), (8, 'pen', '2026-10-01', 4), (9, 'mug', '2026-11-01', 1)]
BUYERS = [(1, 'Fox'), (2, 'Gil'), (3, 'Dora'), (4, 'Abe'), (5, 'Hana'), (6, 'Ivy'), (7, 'Jo'), (8, 'Kay'), (9, 'Cy'), (10, 'Bo'), (11, 'Lin'), (12, 'Max')]
BUYS = [(1, 1, 300), (2, 1, 500), (3, 2, 1200), (4, 3, 800), (5, 4, 500), (6, 4, 300), (7, 5, 100), (8, 6, 1500), (9, 6, 1000), (10, 7, 300), (11, 8, 650), (12, 9, 400), (13, 9, 400), (14, 10, 800), (15, 8, 150)]
RD = [(1, 's1', '2026-12-01 03:00:00', None), (2, 's2', '2026-12-01 01:00:00', None), (3, 's1', '2026-12-01 06:00:00', 0), (4, 's1', '2026-12-01 01:00:00', 10), (5, 's2', '2026-12-01 03:00:00', 5),
      (6, 's1', '2026-12-01 02:00:00', None), (7, 's3', '2026-12-01 01:00:00', None), (8, 's1', '2026-12-01 05:00:00', None), (9, 's2', '2026-12-01 02:00:00', None),
      (10, 's1', '2026-12-01 07:00:00', 7), (11, 's2', '2026-12-01 04:00:00', None), (12, 's1', '2026-12-01 04:00:00', None)]
BUD = [('2026-10', 'ops', 100), ('2026-10', 'dev', 200), ('2026-11', 'ops', 100), ('2026-11', 'dev', 200), ('2026-12', 'dev', 250)]
ACT = [('2026-10', 'ops', 90), ('2026-10', 'dev', 210), ('2026-11', 'dev', 190), ('2026-11', 'sales', 40), ('2026-12', 'ops', 30)]
SL = [(1, 'tag', 100), (2, 'pen', 300), (3, 'bag', 500), (4, 'cup', 200), (5, 'tag', 50), (6, 'mug', 150), (7, 'cap', 50), (8, 'pen', 200), (9, 'box', 50), (10, 'cup', 100)]
RT = [(1, 'api', 120), (2, 'api', 80), (3, 'api', 100), (4, 'api', 300), (5, 'db', 50), (6, 'db', 70), (7, 'db', 60), (8, 'web', 200), (9, 'web', None), (10, 'web', 100),
      (11, 'web', None), (12, 'web', 400), (13, 'cache', 5), (14, 'cache', 7), (15, 'mq', 40)]
LABSQL = ("DROP DATABASE IF EXISTS lab; CREATE DATABASE lab CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci; USE lab; "
 "DROP USER IF EXISTS 'chkro'@'localhost'; CREATE USER 'chkro'@'localhost'; GRANT SELECT ON lab.* TO 'chkro'@'localhost'; GRANT USAGE ON *.* TO 'chkro'@'localhost' WITH MAX_STATEMENT_TIME 5; "
 "CREATE TABLE sale_log (id INT PRIMARY KEY, sold_on DATE NOT NULL, amount INT NOT NULL) ENGINE=InnoDB; "
 "CREATE TABLE staff_pay (id INT PRIMARY KEY, name VARCHAR(20) NOT NULL, dept VARCHAR(10) NOT NULL, salary INT) ENGINE=InnoDB; "
 "CREATE TABLE price_log (item VARCHAR(10) NOT NULL, valid_from DATE NOT NULL, price INT NOT NULL, PRIMARY KEY (item, valid_from)) ENGINE=InnoDB; "
 "CREATE TABLE order_lines (id INT PRIMARY KEY, item VARCHAR(10) NOT NULL, ordered_on DATE NOT NULL, qty INT NOT NULL) ENGINE=InnoDB; "
 "CREATE TABLE buyers (id INT PRIMARY KEY, name VARCHAR(20) NOT NULL) ENGINE=InnoDB; "
 "CREATE TABLE buys (id INT PRIMARY KEY, buyer_id INT NOT NULL, amount INT NOT NULL) ENGINE=InnoDB; "
 "CREATE TABLE readings (id INT PRIMARY KEY, sensor VARCHAR(10) NOT NULL, taken_at DATETIME NOT NULL, val INT) ENGINE=InnoDB; "
 "CREATE TABLE budget (ym CHAR(7) NOT NULL, dept VARCHAR(10) NOT NULL, amount INT NOT NULL, PRIMARY KEY (ym, dept)) ENGINE=InnoDB; "
 "CREATE TABLE actual (ym CHAR(7) NOT NULL, dept VARCHAR(10) NOT NULL, amount INT NOT NULL, PRIMARY KEY (ym, dept)) ENGINE=InnoDB; "
 "CREATE TABLE sales_lines (id INT PRIMARY KEY, item VARCHAR(10) NOT NULL, revenue INT NOT NULL) ENGINE=InnoDB; "
 "CREATE TABLE response_times (id INT PRIMARY KEY, service VARCHAR(10) NOT NULL, ms INT) ENGINE=InnoDB; "
 + ins('sale_log', SALE) + ins('staff_pay', PAY) + ins('price_log', PRICE) + ins('order_lines', OL) + ins('buyers', BUYERS) + ins('buys', BUYS)
 + ins('readings', RD) + ins('budget', BUD) + ins('actual', ACT) + ins('sales_lines', SL) + ins('response_times', RT))
def put(path, text): return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"
SETUP = DBUP + "; " + put('/tmp/.lab_setup.sql', LABSQL) + "; mariadb < /tmp/.lab_setup.sql; rm -f /tmp/.lab_setup.sql; " + CLEAN
GUARD = r"'[\\][!.]'"

KILL = "mariadb -N -e \"SELECT CONCAT('KILL ',id,';') FROM information_schema.processlist WHERE user='chkro'\" > /tmp/.c_k.sql 2>/dev/null; mariadb < /tmp/.c_k.sql >/dev/null 2>&1; "
def same(label, qf, ref, extra=None):
    """저장한 SQL(qf)의 결과가 정답 쿼리(ref)의 결과와 같은지. extra 가 있으면 새 행을 끼워 넣고 다시 비교한 뒤 처음 상태로 되돌린다."""
    pre = put('/tmp/.c_ref.sql', ref) + '; rm -f /tmp/.c_a.out /tmp/.c_b.out; '
    run = (f"mariadb -N lab < /tmp/.c_ref.sql > /tmp/.c_b.out; if grep -Eq {GUARD} {qf}; then : > /tmp/.c_a.out; "
           f"else timeout 8 mariadb --binary-mode -uchkro -N lab < {qf} > /tmp/.c_a.out 2>/dev/null; fi; ")
    cmpc = "[ -s /tmp/.c_b.out ] && cmp -s /tmp/.c_a.out /tmp/.c_b.out; r=$?; " + KILL
    if extra is None: return chk(label, pre + run + cmpc + "rm -f /tmp/.c_*; [ $r = 0 ]")
    return chk(label, pre + put('/tmp/.c_extra.sql', extra) + "; " + put('/tmp/.c_full.sql', LABSQL) + "; mariadb lab < /tmp/.c_extra.sql; " + run + cmpc + "mariadb < /tmp/.c_full.sql; rm -f /tmp/.c_*; [ $r = 0 ]")

b = SetBuilder(737, 'SQL 조회 실습 5: 이동 평균, 부서 평균 비교, 주문 시점 단가, 4분위, 빈 값 채우기, 예산·실적 대조, 누적 80%, 중앙값',
               '운영 보고서에서 자주 나오는 조회를 직접 SQL 로 작성합니다. 하루에 여러 건인 매출의 최근 3일 이동 평균, 자기 부서 평균보다 많이 받는 사람, 주문 당시 유효했던 단가 붙이기, 구매액으로 고객 4등분, 비어 있는 센서 값을 직전 값으로 채우기, 예산표와 실적표를 어느 한쪽에만 있는 항목까지 대조하기, 누적 매출 80% 까지의 상품, 서비스별 응답 시간 중앙값을 다룹니다. 윈도 프레임과 ALL 서브쿼리, 빈 값 채우는 순서도 짚습니다.',
               'linux-db', '데이터베이스', 44, 90, '📊',
               [{"title": "Window Functions", "url": "https://mariadb.com/kb/en/window-functions/"}, {"title": "NTILE", "url": "https://mariadb.com/kb/en/ntile/"}, {"title": "MEDIAN", "url": "https://mariadb.com/kb/en/median/"}, {"title": "FIRST_VALUE", "url": "https://mariadb.com/kb/en/first_value/"}], 737)
COMMON = '\n\n`lab` 데이터베이스에 `sale_log`, `staff_pay`, `price_log`, `order_lines`, `buyers`, `buys`, `readings`, `budget`, `actual`, `sales_lines`, `response_times` 표가 있습니다. (`SHOW TABLES;`, `DESCRIBE sale_log;` 로 열을 보세요.) SQL 을 파일로 저장하면, 채점이 읽기 전용 계정으로 `mariadb -N lab < 파일` 처럼 직접 실행해 정답 쿼리의 결과와 비교합니다. 정답 값을 손으로 적은 파일은 데이터가 바뀌면 틀립니다. 채점은 `lab` 데이터베이스를 처음 상태로 다시 만들기 때문에, 연습 중 직접 만든 뷰·임시 표 같은 것은 채점 뒤 사라집니다.'
def sol(n, sql, note): return f"cat > /tmp/q{n}.sql <<'EOF'\n{sql}\nEOF\nmariadb -N lab < /tmp/q{n}.sql\n\n# {note}"
def has(n): return chk('SQL 파일이 있다', f'[ -s /tmp/q{n}.sql ]')

# 1
REF1 = ("SELECT sold_on, a FROM (SELECT sold_on, ROUND(AVG(s) OVER (ORDER BY sold_on ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 1) a, ROW_NUMBER() OVER (ORDER BY sold_on) rn "
        "FROM (SELECT sold_on, SUM(amount) s FROM sale_log GROUP BY sold_on) d) t WHERE rn >= 3 ORDER BY sold_on")
b.nt('최근 3일 이동 평균 매출',
     '매출 로그(`sale_log`)는 하루에 여러 건이 쌓입니다. 추세를 보려고 **그날과 앞의 이틀, 세 날의 일 매출 합계의 평균**(이동 평균)을 날짜마다 구하려 합니다. 날짜가 하루도 빠지지 않고 이어져 있습니다. **세 날이 모두 모이지 않는 처음 두 날은 내지 않습니다.**\n\n열은 순서대로 (1) `sold_on` (2) 이동 평균을 **소수 첫째 자리까지 반올림**(`ROUND(값, 1)`)한 값이고, 날짜 오름차순으로 정렬하는 SQL 을 `/tmp/q1.sql` 에 저장하세요.' + COMMON,
     '로그 한 줄이 아니라 하루가 한 칸이 되도록 먼저 줄여야 합니다. 그다음 현재 줄 앞의 몇 줄까지를 계산에 넣을지, 윈도의 프레임(`ROWS ...`)으로 범위를 정할 수 있는지 찾아보세요.',
     sol(1, "SELECT sold_on, a\nFROM (SELECT sold_on,\n             ROUND(AVG(s) OVER (ORDER BY sold_on ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 1) AS a,\n             ROW_NUMBER() OVER (ORDER BY sold_on) AS rn\n      FROM (SELECT sold_on, SUM(amount) AS s FROM sale_log GROUP BY sold_on) d) t\nWHERE rn >= 3\nORDER BY sold_on;",
         "먼저 날짜별 합계로 줄여 하루를 한 줄로 만든 뒤, 그 위에서 'ROWS BETWEEN 2 PRECEDING AND CURRENT ROW' 로 현재 줄과 앞 두 줄만 평균낸다. 로그 줄에 바로 윈도를 걸면 하루에 3건인 날이 세 칸을 차지해 평균이 틀린다. 앞 두 줄이 없는 처음 두 날은 rn 으로 걸러낸다")
     , SETUP, [has(1), same('실행 결과(순서까지)가 정답 쿼리와 같다', '/tmp/q1.sql', REF1),
             same('로그가 늘어도 같다', '/tmp/q1.sql', REF1,
                  extra=ins('sale_log', [(101, '2026-11-09', 130), (102, '2026-11-09', 22), (103, '2026-11-10', 61), (104, '2026-11-08', 33), (105, '2026-11-11', 17), (106, '2026-11-11', 5), (107, '2026-11-11', 9)], '(id,sold_on,amount)'))])
# 2
REF2 = "SELECT id, dept, ROUND(av, 1) FROM (SELECT id, dept, salary, AVG(salary) OVER (PARTITION BY dept) av FROM staff_pay) t WHERE salary > av ORDER BY dept, id"
b.nt('자기 부서 평균보다 많이 받는 사람',
     '급여표(`staff_pay`)에서 **자기가 속한 부서의 평균 급여보다 많이 받는 사람**을 찾으려 합니다. 급여가 아직 정해지지 않아 `NULL` 인 사람은 평균 계산에도, 결과에도 넣지 않습니다. 혼자뿐인 부서의 사람은 자기 평균과 같으니 나오지 않습니다.\n\n열은 순서대로 (1) `id` (2) `dept` (3) 그 부서 평균 급여를 **소수 첫째 자리까지 반올림**(`ROUND(값, 1)`)한 값이고, `dept` 글자 순, 같으면 `id` 순으로 정렬하는 SQL 을 `/tmp/q2.sql` 에 저장하세요.' + COMMON,
     '전체 평균 한 값이 아니라 부서마다 다른 평균이 각 줄 옆에 붙어 있어야 비교할 수 있습니다. 평균을 붙이는 방법은 서브쿼리와 윈도 함수 둘 다 가능합니다. NULL 급여가 평균에서 어떻게 취급되는지도 직접 실행해 보세요.',
     sol(2, "SELECT id, dept, ROUND(av, 1)\nFROM (SELECT id, dept, salary, AVG(salary) OVER (PARTITION BY dept) AS av FROM staff_pay) t\nWHERE salary > av\nORDER BY dept, id;",
         "AVG 는 NULL 을 건너뛰므로 NULL 급여는 평균에 들어가지 않고, 비교 salary > av 도 NULL 이면 참이 아니라 결과에서 빠진다. 윈도 함수 결과는 WHERE 에 바로 쓸 수 없어 바깥 SELECT 에서 거른다. 서브쿼리라면 (SELECT AVG(salary) FROM staff_pay s2 WHERE s2.dept = s.dept) 로 같은 부서 평균을 줄마다 구해도 같다")
     , SETUP, [has(2), same('실행 결과(순서까지)가 정답 쿼리와 같다', '/tmp/q2.sql', REF2),
             same('직원이 늘어도 같다', '/tmp/q2.sql', REF2,
                  extra=ins('staff_pay', [(12, 'Lee', 'ops', 3300), (13, 'Mia', 'eng', 9000), (14, 'Noa', 'qa', None), (15, 'Oz', 'qa', 2000), (16, 'Pam', 'sales', 7000), (17, 'Quin', 'qa', 2500)]))])
# 3
REF3 = ("SELECT o.id, p.price, o.qty * p.price FROM order_lines o LEFT JOIN price_log p ON p.item = o.item AND p.valid_from = "
        "(SELECT MAX(valid_from) FROM price_log WHERE item = o.item AND valid_from <= o.ordered_on) ORDER BY o.id")
b.nt('주문한 날 기준으로 유효했던 단가',
     '상품 단가는 바뀔 때마다 `price_log` 에 **적용 시작일(`valid_from`)과 새 단가**로 쌓입니다. 한 단가는 다음 변경일 전날까지 쓰입니다. `order_lines` 의 주문마다 **주문일(`ordered_on`)에 적용 중이던 단가**를 붙이려 합니다. 변경 당일에 들어온 주문은 새 단가를 씁니다. 주문일 이전에 시작된 단가가 하나도 없는 주문은 단가와 금액을 **`NULL`** 로 두고 줄은 남깁니다.\n\n열은 순서대로 (1) 주문 `id` (2) 적용 단가 (3) 수량 x 단가 이고, 주문 `id` 오름차순으로 정렬하는 SQL 을 `/tmp/q3.sql` 에 저장하세요. 주문마다 정확히 한 줄이어야 합니다.' + COMMON,
     '주문일 이전에 시작된 단가가 여러 개일 때 그중 하나만 고르는 방법이 필요합니다. 그냥 두 표를 이으면 주문 줄이 몇 배로 늘어나는지 먼저 확인해 보세요. 단가가 없는 주문을 남기려면 어느 쪽 표를 기준으로 잇는지도 생각해 보세요.',
     sol(3, "SELECT o.id, p.price, o.qty * p.price\nFROM order_lines o\nLEFT JOIN price_log p\n  ON p.item = o.item\n AND p.valid_from = (SELECT MAX(valid_from) FROM price_log\n                      WHERE item = o.item AND valid_from <= o.ordered_on)\nORDER BY o.id;",
         "주문일 이전(같은 날 포함)에 시작된 단가 중 시작일이 가장 늦은 한 건만 붙인다. 서브쿼리로 그 시작일을 구해 ON 에 걸면 줄이 늘지 않고, 해당 단가가 없는 주문은 LEFT JOIN 이라 줄은 남고 단가가 NULL 이 되어 금액도 NULL 이 된다. 단순히 p.valid_from <= o.ordered_on 으로 잇기만 하면 이전 단가 줄까지 모두 붙어 주문이 여러 줄이 된다. ROW_NUMBER 로 주문마다 가장 최근 단가 한 건만 남겨도 같다")
     , SETUP, [has(3), same('실행 결과(순서까지)가 정답 쿼리와 같다', '/tmp/q3.sql', REF3),
             same('단가 변경과 주문이 늘어도 같다', '/tmp/q3.sql', REF3,
                  extra=ins('price_log', [('pen', '2026-11-20', 180), ('mug', '2026-11-05', 700)]) + ins('order_lines', [(10, 'pen', '2026-11-20', 1), (11, 'pen', '2026-11-19', 1), (12, 'bag', '2026-12-01', 2), (13, 'mug', '2026-11-04', 1), (14, 'mug', '2026-11-30', 3)]))])
# 4
REF4 = ("SELECT name, q FROM (SELECT id, name, t, NTILE(4) OVER (ORDER BY t DESC, name DESC) q FROM (SELECT b.id, b.name, SUM(x.amount) t FROM buyers b JOIN buys x ON x.buyer_id = b.id GROUP BY b.id, b.name) s) z "
        "ORDER BY t DESC, id")
b.nt('구매액으로 고객을 4등분하기',
     '구매 금액이 큰 순서로 고객을 정확히 **네 그룹으로 나누려** 합니다(`buyers` 고객, `buys` 구매 내역). 구매가 한 건도 없는 고객은 대상이 아닙니다. **구매 합계가 가장 큰 쪽이 1 그룹**이고, 고객 수가 4 로 나눠떨어지지 않으면 앞쪽 그룹에 한 명씩 더 들어갑니다. 합계가 같은 고객은 `name` 글자 순서가 **뒤인** 쪽을 더 큰 쪽(작은 번호 그룹 쪽)으로 봅니다.\n\n열은 순서대로 (1) 고객 `name` (2) 그룹 번호(1~4) 이고, 줄은 구매 합계가 큰 순서, 같으면 `buyers.id` 오름차순으로 정렬하는 SQL 을 `/tmp/q4.sql` 에 저장하세요.' + COMMON,
     '고객별 합계를 한 줄씩 만든 다음 그 줄들을 같은 크기의 덩어리로 나누는 `NTILE` 같은 윈도 함수를 찾아보세요. 합계가 같은 고객의 앞뒤를 정하는 열이 정렬에 빠지면 실행할 때마다 그룹이 달라질 수 있습니다.',
     sol(4, "SELECT name, q\nFROM (SELECT id, name, t, NTILE(4) OVER (ORDER BY t DESC, name DESC) AS q\n      FROM (SELECT b.id, b.name, SUM(x.amount) AS t\n            FROM buyers b JOIN buys x ON x.buyer_id = b.id\n            GROUP BY b.id, b.name) s) z\nORDER BY t DESC, id;",
         "고객별 합계를 구한 뒤 NTILE(4) 로 줄을 4 덩어리로 나눈다. 구매가 없는 고객은 JOIN 이 걸러 주고, 합계가 같은 고객의 순서는 윈도의 ORDER BY 에 name DESC 를 더해 정한다(출력 정렬과는 별개다)(빠지면 경계에 걸린 동점 고객의 그룹이 정해지지 않는다). 고객이 10명이면 3,3,2,2 처럼 앞 그룹이 하나씩 더 가진다. RANK 로 순위를 매긴 뒤 계산식으로 나누면 동점·나머지 처리를 직접 맞춰야 한다")
     , SETUP, [has(4), same('실행 결과(순서까지)가 정답 쿼리와 같다', '/tmp/q4.sql', REF4),
             same('고객과 구매가 늘어도 같다', '/tmp/q4.sql', REF4,
                  extra=ins('buyers', [(13, 'Eli'), (14, 'Zed'), (15, 'Moe')]) + ins('buys', [(101, 13, 800), (102, 14, 20), (103, 11, 800), (104, 12, 5)]))])
# 5
REF5 = ("SELECT sensor, taken_at, FIRST_VALUE(val) OVER (PARTITION BY sensor, g ORDER BY taken_at) FROM (SELECT sensor, taken_at, val, COUNT(val) OVER (PARTITION BY sensor ORDER BY taken_at) g FROM readings) t "
        "ORDER BY sensor, taken_at")
b.nt('비어 있는 센서 값을 직전 값으로 채우기',
     '센서 값(`readings`)은 통신이 끊기면 `val` 이 `NULL` 로 들어옵니다. 보고서에서는 **같은 센서에서 시각 순으로 바로 앞에 있던 값이 있는 마지막 값**으로 빈칸을 채워 보여 주려 합니다. 값이 `0` 인 것은 정상 값입니다. 그 센서의 첫 값이 이미 비어 있으면 채울 값이 없으니 `NULL` 로 둡니다. 행 번호(`id`)는 시각 순서와 상관없습니다.\n\n열은 순서대로 (1) `sensor` (2) `taken_at` (3) 채운 값이고, `sensor`, `taken_at` 오름차순으로 정렬하는 SQL 을 `/tmp/q5.sql` 에 저장하세요.' + COMMON,
     '값이 있는 줄이 나올 때마다 구분되는 표식을 만들 수 있는지 생각해 보세요. `FIRST_VALUE` 같은 윈도 함수가 도움이 됩니다. 값 0 을 빈 값으로 착각하지 않는지도 확인하세요.',
     sol(5, "SELECT sensor, taken_at,\n       FIRST_VALUE(val) OVER (PARTITION BY sensor, g ORDER BY taken_at) AS filled\nFROM (SELECT sensor, taken_at, val,\n             COUNT(val) OVER (PARTITION BY sensor ORDER BY taken_at) AS g\n      FROM readings) t\nORDER BY sensor, taken_at;",
         "COUNT(val) 은 NULL 이 아닌 값만 세므로 값이 있는 줄에서만 번호가 늘고, 뒤따르는 빈 줄은 같은 번호(g)를 갖는다. 같은 (sensor, g) 안에서 시각이 가장 이른 줄이 값이 있는 줄이므로 FIRST_VALUE 가 그 값을 모든 줄에 붙인다. 센서 첫 값이 비어 있으면 g 가 0 인 묶음의 첫 값이 NULL 이라 NULL 로 남고, 0 은 값이라 COUNT 에 세어져 정상적으로 이어진다. 상관 서브쿼리로 '이 줄보다 이르면서 값이 있는 줄 중 가장 늦은 시각' 의 값을 찾아도 같다")
     , SETUP, [has(5), same('실행 결과(순서까지)가 정답 쿼리와 같다', '/tmp/q5.sql', REF5),
             same('측정 값이 늘어도 같다', '/tmp/q5.sql', REF5,
                  extra=ins('readings', [(101, 's4', '2026-12-02 09:00:00', 3), (102, 's4', '2026-12-02 08:00:00', None), (103, 's4', '2026-12-02 10:00:00', None), (104, 's1', '2026-12-01 08:00:00', None),
                                         (105, 's2', '2026-12-01 05:00:00', 9), (106, 's2', '2026-12-01 06:00:00', None), (107, 's3', '2026-12-01 02:00:00', 0), (108, 's3', '2026-12-01 03:00:00', None)]))])
# 6
REF6 = ("SELECT ym, dept, SUM(b), SUM(a), SUM(a) - SUM(b) FROM (SELECT ym, dept, amount b, 0 a FROM budget UNION ALL SELECT ym, dept, 0, amount FROM actual) t GROUP BY ym, dept ORDER BY ym, dept")
b.nt('예산과 실적을 양쪽 모두 대조하기',
     '월별·부서별 예산(`budget`)과 실적(`actual`)을 한 표로 대조하려 합니다. 두 표 모두 (`ym`, `dept`) 한 쌍이 한 줄입니다. 예산만 잡히고 실적이 없는 달·부서도, 예산이 없는데 실적이 잡힌 달·부서도 **빠짐없이 모두** 보여야 합니다. 없는 쪽 금액은 `0` 으로 봅니다.\n\n열은 순서대로 (1) `ym` (2) `dept` (3) 예산 (4) 실적 (5) 실적 - 예산 이고, `ym` 순, 같으면 `dept` 글자 순으로 정렬하는 SQL 을 `/tmp/q6.sql` 에 저장하세요. 이 서버에는 한쪽에만 있는 행까지 남기는 `FULL JOIN` 이 없습니다.' + COMMON,
     '어느 한쪽 표를 기준으로 잇기만 하면 다른 쪽에만 있는 줄이 사라집니다. 두 표의 (월, 부서) 쌍을 모두 모은 뒤에 각각의 금액을 붙이는 방법과, 두 표의 줄을 아래로 이어 붙여 다시 묶는 방법을 생각해 보세요.',
     sol(6, "SELECT ym, dept, SUM(b), SUM(a), SUM(a) - SUM(b)\nFROM (SELECT ym, dept, amount AS b, 0 AS a FROM budget\n      UNION ALL\n      SELECT ym, dept, 0, amount FROM actual) t\nGROUP BY ym, dept\nORDER BY ym, dept;",
         "두 표의 줄을 UNION ALL 로 아래로 이어 붙이되, 예산 쪽 줄은 실적 열을 0 으로, 실적 쪽 줄은 예산 열을 0 으로 채운다. 그러고 (ym, dept) 로 묶어 더하면 한쪽에만 있는 쌍도 다른 쪽이 0 인 채로 남는다. LEFT JOIN 과 RIGHT JOIN 을 UNION 으로 합쳐도 같지만, 이때 두 번 나오는 양쪽 모두 있는 줄이 UNION 으로 하나가 되도록 해야 하고 NULL 은 COALESCE 로 0 으로 바꿔야 한다")
     , SETUP, [has(6), same('실행 결과(순서까지)가 정답 쿼리와 같다', '/tmp/q6.sql', REF6),
             same('예산·실적이 늘어도 같다', '/tmp/q6.sql', REF6,
                  extra=ins('budget', [('2027-01', 'hr', 60), ('2026-10', 'hr', 10), ('2027-01', 'ops', 5)]) + ins('actual', [('2027-01', 'hr', 70), ('2027-01', 'ops', 5), ('2027-02', 'dev', 12)]))])
# 7
REF7 = ("SELECT item, tot, cum FROM (SELECT item, tot, SUM(tot) OVER (ORDER BY tot DESC, item ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) cum, SUM(tot) OVER () g "
        "FROM (SELECT item, SUM(revenue) tot FROM sales_lines GROUP BY item) a) b WHERE (cum - tot) * 100 < 80 * g ORDER BY tot DESC, item")
b.nt('매출 상위 상품: 누적 80% 에 닿을 때까지',
     '`sales_lines` 의 매출을 상품(`item`)별로 합친 뒤, **합계가 큰 상품부터 차례로** 더해 가며 **전체 매출의 80% 에 처음 닿거나 넘을 때까지의 상품**을 뽑으려 합니다. 즉 어떤 상품이 포함되려면 **그 상품을 더하기 직전의 누적 합계가 전체 합계의 80% 보다 작아야** 합니다(80% 에 걸쳐 넘기는 상품은 포함). 합계가 같은 상품은 `item` 글자 순서가 앞선 쪽을 먼저 더합니다.\n\n열은 순서대로 (1) `item` (2) 상품 합계 (3) 그 상품까지 더한 누적 합계이고, 합계가 큰 순서, 같으면 `item` 글자 순으로 정렬하는 SQL 을 `/tmp/q7.sql` 에 저장하세요.' + COMMON,
     '상품별 합계를 만든 뒤에야 누적을 낼 수 있고, 누적 합계와 전체 합계를 같은 줄에서 비교하게 됩니다. 합계가 같은 두 상품의 누적 값이 서로 같게 나오지는 않는지 직접 실행해 확인해 보세요. 윈도 함수의 기본 범위는 정렬 열 값이 같은 줄을 어떻게 다룰까요.',
     sol(7, "SELECT item, tot, cum\nFROM (SELECT item, tot,\n             SUM(tot) OVER (ORDER BY tot DESC, item ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS cum,\n             SUM(tot) OVER () AS g\n      FROM (SELECT item, SUM(revenue) AS tot FROM sales_lines GROUP BY item) a) b\nWHERE (cum - tot) * 100 < 80 * g\nORDER BY tot DESC, item;",
         "상품별 합계를 먼저 만들고, 그 위에서 큰 순서(동점은 item 순)로 누적 합계(cum)와 전체 합계(g)를 구한다. '더하기 직전 누적 = cum - tot' 가 전체의 80% 보다 작은 상품까지 남기면, 80% 를 넘기는 상품까지 포함된다. 소수 비교를 피하려고 양쪽에 100 을 곱해 정수로 비교한다. ORDER BY 에 동점을 가르는 열이 없으면 기본 범위가 같은 합계의 줄을 한꺼번에 더해 동점 상품의 누적 값이 같아져 경계가 틀린다")
     , SETUP, [has(7), same('실행 결과(순서까지)가 정답 쿼리와 같다', '/tmp/q7.sql', REF7),
             same('매출이 늘어도 같다', '/tmp/q7.sql', REF7,
                  extra=ins('sales_lines', [(101, 'tag', 200), (102, 'zip', 20), (103, 'cap', 100), (104, 'mug', 100), (105, 'ink', 150)]))])
# 8
REF8 = ("SELECT service, CAST(m AS DECIMAL(10,1)) FROM (SELECT DISTINCT service, MEDIAN(ms) OVER (PARTITION BY service) m FROM response_times) t ORDER BY service")
b.nt('서비스별 응답 시간 중앙값',
     '서비스별 응답 시간(`response_times.ms`)의 **중앙값**을 구하려 합니다. 값을 작은 순서로 늘어놓았을 때 가운데 값이고, 개수가 짝수이면 **가운데 두 값의 평균**입니다. 시간 초과로 `ms` 가 `NULL` 인 줄은 값이 없는 것이니 개수에도 계산에도 넣지 않습니다.\n\n열은 순서대로 (1) `service` (2) 중앙값을 `CAST(값 AS DECIMAL(10,1))` 로 바꾼 것이고, `service` 글자 순으로 정렬하는 SQL 을 `/tmp/q8.sql` 에 저장하세요. 서비스마다 한 줄이어야 합니다.' + COMMON,
     '평균과 달리 중앙값은 값을 줄 세워야 나옵니다. 이 서버에 `MEDIAN` 같은 윈도 함수가 있는지 찾아보거나, 줄 번호와 전체 개수를 함께 써서 가운데 줄을 고를 수도 있습니다. NULL 줄이 개수에 섞이지 않는지 확인하세요.',
     sol(8, "SELECT DISTINCT service,\n       CAST(MEDIAN(ms) OVER (PARTITION BY service) AS DECIMAL(10,1))\nFROM response_times\nORDER BY service;",
         "MEDIAN 은 윈도 함수로만 쓸 수 있어 OVER (PARTITION BY service) 를 붙이고, 줄마다 같은 값이 붙으니 DISTINCT 로 서비스당 한 줄로 줄인다. NULL 은 건너뛰고, 짝수 개면 가운데 두 값의 평균이 나온다. ROW_NUMBER 와 COUNT 로 가운데 줄(홀수면 한 줄, 짝수면 두 줄)을 골라 AVG 해도 같고, 이때 WHERE ms IS NOT NULL 을 먼저 걸어야 NULL 줄이 개수에 들어가지 않는다")
     , SETUP, [has(8), same('실행 결과(순서까지)가 정답 쿼리와 같다', '/tmp/q8.sql', REF8),
             same('응답 기록이 늘어도 같다', '/tmp/q8.sql', REF8,
                  extra=ins('response_times', [(101, 'api', 90), (102, 'db', 65), (103, 'search', 10), (104, 'search', 20), (105, 'search', 30), (106, 'search', None), (107, 'cache', 9), (108, 'mq', 50)]))])
# 9
b.choice('정렬 열 값이 같은 줄의 누적 합계', '표 `x` 의 `(d, a)` 가 `(1, 100)`, `(1, 50)`, `(2, 10)` 입니다. `SELECT d, a, SUM(a) OVER (ORDER BY d) FROM x;` 를 실행하면 `d` 가 1 인 두 줄의 누적 합계 열은 어떻게 나올까요?',
         '`ORDER BY` 만 쓴 윈도 함수가 계산에 넣는 줄의 범위가 기본으로 어디까지인지 생각해 보세요. 실제로 표를 만들어 실행해 보면 가장 빠릅니다.',
         ['두 줄 모두 150 이 나온다. 값이 같은 줄은 한 묶음으로 더하기 때문이다', '한 줄은 100, 다른 줄은 150 이 나온다. 줄마다 앞에서부터 하나씩 더해 가기 때문이다', '오류가 난다. 정렬 열 값이 겹치면 누적 계산을 할 수 없기 때문이다', '두 줄 모두 100 이 나온다. 같은 값이 겹치면 먼저 나온 줄만 쓰기 때문이다'], 0,
         '`OVER (ORDER BY d)` 처럼 범위를 따로 쓰지 않으면 기본 범위가 `RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW` 라서, 정렬 열 값이 같은 줄(피어)은 현재 줄에 함께 들어옵니다. 그래서 `d = 1` 인 두 줄은 모두 150, 다음 줄은 160 입니다(서버에서 확인). 줄마다 하나씩 쌓이는 누적 합계를 원하면 `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW` 를 쓰고, 같은 값 안의 순서는 `ORDER BY` 에 열을 더 넣어 정해야 합니다.')
# 10
b.fill('모든 값보다 큰 행 고르기', '`staff_pay` 에서 **`ops` 부서의 모든 사람보다** 급여가 많은 사람의 이름을 고르려 합니다. 빈칸에 알맞은 말을 고르세요.', '서브쿼리가 여러 줄을 돌려줄 때 비교 연산자 뒤에 붙여 "모두와", "하나라도와" 를 정하는 말입니다.',
       "SELECT name FROM staff_pay WHERE salary > {0} (SELECT salary FROM staff_pay WHERE dept = 'ops');", ['ALL', 'ANY', 'SOME', 'IN', 'BETWEEN'], [0],
       '`salary > ALL (서브쿼리)` 는 서브쿼리의 **모든 값보다** 클 때 참입니다. `ANY` 와 `SOME` 은 같은 뜻으로 **하나라도** 보다 크면 참이라 가장 낮은 `ops` 급여만 넘으면 통과합니다. `IN` 과 `BETWEEN` 은 `>` 바로 뒤에 붙일 수 없어 문법 오류가 납니다. 서브쿼리 결과에 `NULL` 이 섞이면 `> ALL` 이 참이 되지 못하므로 값이 비어 있을 수 있는 열에는 `IS NOT NULL` 로 거르세요.')
# 11
b.order('비어 있는 값을 직전 값으로 채우는 쿼리를 쌓는 순서', '센서 값 표에서 빈 값을 같은 센서의 직전 값으로 채우는 쿼리를 새로 쓰려 합니다. 윈도의 정렬 기준이 되는 열이 믿을 만한지는 그 열로 윈도를 만들기 전에 확인하고, 채우는 계산은 앞 단계 결과를 이어받아 쓰며, 정렬해 내보내는 것은 채우는 계산이 끝난 뒤에 쓰고, 값 대조는 쿼리가 완성된 뒤에 합니다. 안전하게 쓰는 순서로 놓으세요.',
        '각 단계는 앞 단계가 만든 것을 이어받습니다.',
        ['값이 있는 줄마다 번호가 하나씩 늘도록 센서별·시각 순으로 묶음 번호를 만든다', '완성한 쿼리의 결과를 센서와 시각 순으로 정렬하도록 마무리한다', '센서마다 같은 시각의 줄이 겹치지 않는지와 빈 값이 어디에 몰려 있는지를 먼저 조회로 확인한다', '쿼리를 실행해 채운 결과의 NULL 줄 수를 원본의 첫 빈 구간 수와 맞춰 본다', '같은 묶음 안 맨 앞 줄의 값을 묶음의 모든 줄에 붙이는 계산을 더한다'], [2, 0, 4, 1, 3],
        '조회로 정렬 기준과 빈 값 분포 확인 -> 묶음 번호 만들기 -> 묶음 안 첫 값 붙이기 -> 정렬해 내보내기 -> 원본과 대조 순서입니다. 시각이 겹치는 줄이 있으면 윈도의 정렬이 정해지지 않아 어느 줄이 먼저인지에 따라 결과가 달라지므로 윈도를 만들기 전에 확인합니다. 묶음 번호가 있어야 그 안의 첫 값을 고를 수 있고, 채우는 계산이 끝나야 정렬해 내보낼 결과가 있으며, 마지막에 NULL 이 센서의 맨 앞 구간에만 남았는지 원본과 맞춰 봅니다.')

if __name__ == '__main__':
    preview(b)
