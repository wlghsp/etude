import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 752: SQL 조회 실습 6 - 괄호가 필요한 조건·만 나이·주 단위 집계·비율의 합·이름 가리기·영업일 기준 일매출·쉼표 목록·문자열 금액 (단원 30 "SQL 1 · 조회" 의 실습 짝, 단표 조회만)
# 비교한 기존 세트(데이터베이스 터미널 + 퀴즈 전체, 형제 세트 set641~751 제목과 퀴즈):
#  - 657(NULL <> 함정·COALESCE 뺄셈·동점 OFFSET 페이지·LIKE % 이스케이프·반열린 날짜 범위·대소문자 철자 세기·COUNT 세 가지·NULL 정렬 /
#        퀴즈 NOT IN NULL, 하루가 새지 않는 날짜 범위), 675(WHERE/HAVING·월별 피벗·그룹별 최신 한 건·열 조합 DISTINCT·이메일 도메인·연체 DATEDIFF·FIELD 정렬·동점 포함 상위 3·DIV),
#    706(JOIN 뒤 집계·GROUP_CONCAT·공백/대소문자 중복·분류별 비중·첫 주문까지 일수·자연 정렬·이관 전후 <=>), 722(구간 겹침·번호 빈틈·연속 일수·재귀·REGEXP·JSON·ROLLUP),
#    732(CASE UPDATE·NULLIF·TRIM 정리), 737(윈도 함수), 747(자료형 바로잡기·인덱스), 126/139/140/329/330/366/509(기초 WHERE·집계·CASE·IFNULL·REPLACE·DATE_FORMAT·DATEDIFF 소개),
#    164(DECIMAL 과 FLOAT 퀴즈), 560(LENGTH/CHAR_LENGTH 연습 1문제), 505(함수를 씌우면 인덱스를 못 탄다)
#  - 단원 44 몫(JOIN·서브쿼리·윈도)은 쓰지 않는다. 모두 한 표만 조회한다.
# 이 세트의 새 각도(모두 SELECT 만으로 풀고, 새 행을 끼워 넣어도 맞아야 통과):
#  1 AND/OR 가 섞인 조건의 괄호: 닫힌·스팸 티켓이 VIP/긴급 조건에 딸려 들어오는 문제 (139 는 단순 AND·OR 퀴즈, 터미널 실습은 없음)
#  2 만 나이: 생일이 아직 안 지난 사람·생일 당일·2월 29일 (675/706 의 날짜 계산은 일수 DATEDIFF/TIMESTAMPDIFF 의 '일' 단위, 해 단위 나이는 없음)
#  3 주 단위 집계: 월요일 시작 주, 일요일 밤 11시 59분과 해를 넘는 주 (657/675 는 월별·일별 구간만, 요일·주 계산 함수는 어느 세트에도 없음)
#  4 채널별 전환율: 비율의 평균이 아니라 합계의 비율, 방문이 0 인 채널 제외 (706:5 는 분류별 비중 %, 같은 상황이 아님)
#  5 이름 가리기: 한글 글자 수(CHAR_LENGTH)와 바이트 수의 차이, 길이별 CASE, NULL (560 은 LENGTH vs CHAR_LENGTH 값 읽기만, 마스킹 조회는 없음)
#  6 영업일 기준 일매출: 새벽 4시에 날이 바뀌는 가게, 04:00:00 정각·03:59:59·월말·연말 새벽 (657/675 의 날짜 묶기는 달력 날짜 그대로, 시각을 밀어서 묶는 상황은 없음)
#  7 쉼표로 이어 붙인 태그 열: LIKE '%sql%' 가 nosql·mysql 까지 잡는 문제 (706 GROUP_CONCAT 은 반대 방향, 쉼표 목록 '찾기'는 없음)
#  8 '12,500원' 처럼 글자로 저장된 금액의 합계: 글자 + 0 이 쉼표에서 조용히 끊기는 문제 (747:1 은 열의 자료형을 ALTER 로 바로잡기, 여기는 SELECT 에서 정리해 더하기)
# 객관식(BETWEEN 앞뒤를 바꿔 쓰면), 빈칸(LPAD 로 번호 앞 0 채우기), 순서(주 단위 쿼리를 확인하며 만드는 순서). 어느 것도 기존 데이터베이스 퀘스트에 없는 주제다.
# 채점: SQL 을 파일로 저장 -> 읽기 전용 계정(chkro, --binary-mode, MAX_STATEMENT_TIME 5, timeout 8)이 '현재 데이터'와 '다른 데이터'에서 각각 실행 -> 정답 쿼리 결과와 비교.
#  정답 쿼리는 학습자 SQL 보다 먼저 실행하고 그 파일은 바로 지운다. \! \. system source 는 막고, chkro 접속은 데이터를 되돌리기 전에 KILL, 임시 파일은 모든 경로에서 지운다.

def sqlv(r): return '(' + ','.join('NULL' if v is None else (str(v) if isinstance(v, int) else "'" + v + "'") for v in r) + ')'
def ins(t, rows, cols=''): return f"INSERT INTO {t} {cols} VALUES " + ','.join(sqlv(r) for r in rows) + ";"
# (id, team, status, priority(1 긴급~4), vip)
TICKETS = [(1, 'billing', 'open', 1, 0), (2, 'billing', 'open', 3, 0), (3, 'infra', 'open', 3, 1), (4, 'infra', 'pending', 1, 0), (5, 'infra', 'pending', 2, 0),
           (6, 'billing', 'closed', 1, 0), (7, 'billing', 'closed', 3, 1), (8, 'web', 'spam', 1, 1), (9, 'web', 'open', 1, 1), (10, 'web', 'pending', 4, 1),
           (11, 'web', 'open', 2, 0), (12, 'infra', 'closed', 2, 0)]
MEMBERS = [(1, 'a', '2007-12-01'), (2, 'b', '2007-12-02'), (3, 'c', '2007-11-30'), (4, 'd', '2008-02-29'), (5, 'e', '2007-01-01'), (6, 'f', '2010-06-15'),
           (7, 'g', '1990-03-10'), (8, 'h', '1990-12-31'), (9, 'i', None), (10, 'j', '2000-02-29'), (11, 'k', '1960-12-01')]
PV = ['2026-12-14 09:00:00', '2026-12-20 23:59:59', '2026-12-21 00:00:00', '2026-12-22 10:00:00', '2026-12-27 12:00:00', '2026-12-28 08:30:00', '2026-12-31 18:00:00',
      '2027-01-03 23:59:59', '2027-01-04 00:00:00', '2027-01-05 11:11:11', '2027-01-10 22:00:00', '2027-01-11 07:00:00', '2026-01-05 09:00:00', '2026-01-11 21:00:00', '2026-01-12 06:00:00']
# (id, channel, visits, signups)  - 합계가 5000 약수에 가까워 100*합/합 이 어림 오차 없이 나오게 잡는다
CAMP = [(1, 'ad', 800, 40), (2, 'ad', 200, 20), (3, 'mail', 1000, 50), (4, 'mail', 10, 5), (5, 'mail', 0, 0), (6, 'sns', 500, 5), (7, 'sns', 100, 25), (8, 'event', 0, 0),
        (9, 'blog', 250, 10), (10, 'blog', 250, 40)]
APPL = [(1, '김철수'), (2, '이수'), (3, '남궁민수'), (4, '박'), (5, 'Amy'), (6, None), (7, '최유리'), (8, '선우재희아')]
RCPT = [(1, '2026-11-30 22:00:00', 5000), (2, '2026-12-01 00:30:00', 7000), (3, '2026-12-01 03:59:59', 3000), (4, '2026-12-01 04:00:00', 10000), (5, '2026-12-01 13:00:00', 2000),
        (6, '2026-12-02 02:00:00', 4000), (7, '2026-12-02 23:59:59', 1500), (8, '2026-12-03 04:00:01', 800), (9, '2026-11-29 03:00:00', 6000)]
ART = [(1, 'sql'), (2, 'db,sql,tuning'), (3, 'nosql'), (4, 'sql-server,db'), (5, 'mysql,sql'), (6, 'mysql'), (7, ''), (8, None), (9, 'sql,sql'), (10, 'sqlite,db'), (11, 'tuning,sqlx')]
EXP = [(1, 'dev', '12,500'), (2, 'dev', '12,500원'), (3, 'dev', '800'), (4, 'ops', '1,200,000'), (5, 'ops', ''), (6, 'hr', None), (7, 'hr', None), (8, 'sales', '4,000원'), (9, 'sales', '300원'), (10, 'sales', None)]
LABSQL = ("SET NAMES utf8mb4; SET SESSION lock_wait_timeout=5; DROP DATABASE IF EXISTS lab; CREATE DATABASE lab CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci; USE lab; "
 "DROP USER IF EXISTS 'chkro'@'localhost'; CREATE USER 'chkro'@'localhost'; GRANT SELECT ON lab.* TO 'chkro'@'localhost'; GRANT USAGE ON *.* TO 'chkro'@'localhost' WITH MAX_STATEMENT_TIME 5; "
 "CREATE TABLE tickets (id INT PRIMARY KEY, team VARCHAR(10) NOT NULL, status VARCHAR(10) NOT NULL, priority TINYINT NOT NULL, vip TINYINT NOT NULL) ENGINE=InnoDB; "
 "CREATE TABLE members (id INT PRIMARY KEY, nick VARCHAR(10) NOT NULL, birth DATE) ENGINE=InnoDB; "
 "CREATE TABLE pageviews (id INT AUTO_INCREMENT PRIMARY KEY, viewed_at DATETIME NOT NULL) ENGINE=InnoDB; "
 "CREATE TABLE campaigns (id INT PRIMARY KEY, channel VARCHAR(10) NOT NULL, visits INT NOT NULL, signups INT NOT NULL) ENGINE=InnoDB; "
 "CREATE TABLE applicants (id INT PRIMARY KEY, name VARCHAR(20)) ENGINE=InnoDB; "
 "CREATE TABLE receipts (id INT PRIMARY KEY, paid_at DATETIME NOT NULL, amount INT NOT NULL) ENGINE=InnoDB; "
 "CREATE TABLE articles (id INT PRIMARY KEY, tags VARCHAR(60)) ENGINE=InnoDB; "
 "CREATE TABLE expenses (id INT PRIMARY KEY, dept VARCHAR(10) NOT NULL, amount_text VARCHAR(20)) ENGINE=InnoDB; "
 + ins('tickets', TICKETS) + ins('members', MEMBERS) + ins('pageviews', [(t,) for t in PV], '(viewed_at)') + ins('campaigns', CAMP) + ins('applicants', APPL)
 + ins('receipts', RCPT) + ins('articles', ART) + ins('expenses', EXP))
def put(path, text): return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"
SETUP = DBUP + "; " + put('/tmp/.lab_setup.sql', LABSQL) + "; mariadb --default-character-set=utf8mb4 < /tmp/.lab_setup.sql; rm -f /tmp/.lab_setup.sql; " + CLEAN
GUARD = r"'[\\][!.]'"
GUARD2 = r"'^[[:space:]]*(system|source)([^a-zA-Z0-9_]|$)'"

KILL = "mariadb -N -e \"SELECT CONCAT('KILL ',id,';') FROM information_schema.processlist WHERE user='chkro' OR (db='lab' AND id<>CONNECTION_ID())\" > /tmp/.c_k.sql 2>/dev/null; mariadb < /tmp/.c_k.sql >/dev/null 2>&1; "
def same(label, qf, ref, extra=None, norm=False):
    """저장한 SQL(qf)의 결과가 정답 쿼리(ref)의 결과와 같은지. extra 가 있으면 새 행을 끼워 넣고 다시 비교한 뒤 처음 상태로 되돌린다."""
    pre = put('/tmp/.c_ref.sql', ref) + '; rm -f /tmp/.c_a.out /tmp/.c_b.out; '
    run = (f"mariadb --default-character-set=utf8mb4 -N lab < /tmp/.c_ref.sql > /tmp/.c_b.out; rm -f /tmp/.c_ref.sql; "
           f"if grep -Eq {GUARD} {qf} || grep -Eiq {GUARD2} {qf}; then : > /tmp/.c_a.out; "
           f"else timeout 8 mariadb --default-character-set=utf8mb4 --binary-mode -uchkro -N lab < {qf} > /tmp/.c_a.out 2>/dev/null; fi; ")
    if norm: run += "sed -i 's/\\.0*$//' /tmp/.c_a.out /tmp/.c_b.out; "
    cmpc = "[ -s /tmp/.c_b.out ] && cmp -s /tmp/.c_a.out /tmp/.c_b.out; r=$?; " + KILL
    if extra is None: return chk(label, pre + run + cmpc + "rm -f /tmp/.c_*; [ $r = 0 ]")
    return chk(label, pre + put('/tmp/.c_extra.sql', extra) + "; " + put('/tmp/.c_full.sql', LABSQL) + "; mariadb --default-character-set=utf8mb4 lab < /tmp/.c_extra.sql; " + run + cmpc + "mariadb --default-character-set=utf8mb4 < /tmp/.c_full.sql; rm -f /tmp/.c_*; [ $r = 0 ]")

b = SetBuilder(752, 'SQL 조회 실습 6: 괄호가 필요한 조건, 만 나이, 주 단위 집계, 비율의 합, 이름 가리기, 영업일 일매출, 쉼표 목록, 문자열 금액',
               '한 표만 조회하는 SQL 에서 실무자가 자주 틀리는 곳을 직접 쿼리로 작성합니다. AND 와 OR 가 섞인 조건의 괄호, 생일이 안 지난 사람의 만 나이, 월요일에 시작하는 주 단위 집계, 비율의 평균이 아닌 합계의 비율, 한글 이름 가리기, 새벽 결제를 전날 매출로 치는 영업일 집계, 쉼표로 이어 붙인 태그 찾기, 쉼표가 낀 글자 금액의 합계를 다룹니다. 쿼리는 파일로 저장하고, 채점은 그 쿼리를 직접 실행해 정답과 비교합니다. 새 행을 끼워 넣어도 맞는지도 확인합니다.',
               'linux-db', '데이터베이스', 30, 90, '🧮',
               [{"title": "SELECT", "url": "https://mariadb.com/kb/en/select/"}, {"title": "연산자 우선순위", "url": "https://mariadb.com/kb/en/operator-precedence/"}, {"title": "조건 함수", "url": "https://mariadb.com/kb/en/control-flow-functions/"}, {"title": "날짜·시간 함수", "url": "https://mariadb.com/kb/en/date-time-functions/"}, {"title": "문자열 함수", "url": "https://mariadb.com/kb/en/string-functions/"}, {"title": "집계 함수", "url": "https://mariadb.com/kb/en/aggregate-functions/"}], 752)
COMMON = '\n\n`lab` 데이터베이스에 `tickets`, `members`, `pageviews`, `campaigns`, `applicants`, `receipts`, `articles`, `expenses` 표가 있습니다. (`SHOW TABLES;`, `DESCRIBE tickets;` 로 열을 보세요.) SQL 을 파일로 저장하면, 채점이 읽기 전용 계정으로 `mariadb -N lab < 파일` 처럼 직접 실행해 정답 쿼리의 결과와 비교합니다. 정답 값을 손으로 적은 파일은 데이터가 바뀌면 틀립니다. 채점은 `lab` 데이터베이스를 처음 상태로 다시 만들기 때문에, 연습 중 직접 만든 뷰·임시 표 같은 것은 채점 뒤 사라집니다. 열어 둔 `mariadb` 세션도 채점 때 한 번 끊기는데, 다음 입력에서 자동으로 다시 연결됩니다.'
def sol(n, sql, note): return f"cat > /tmp/q{n}.sql <<'EOF'\n{sql}\nEOF\nmariadb -N lab < /tmp/q{n}.sql\n\n# {note}"
def has(n): return chk('SQL 파일이 있다', f'[ -s /tmp/q{n}.sql ]')

# 1
REF1 = "SELECT id FROM tickets WHERE status IN ('open','pending') AND (priority=1 OR vip=1) ORDER BY id"
b.nt('긴급하거나 VIP 인 처리 중 티켓: AND 와 OR 가 섞이면 괄호',
     '지원팀 대시보드에 "**아직 처리 중인 티켓 중에서, 긴급(`priority` 가 1)이거나 VIP 고객(`vip` 가 1)인 것**" 목록을 띄우려 합니다. 처리 중이란 `status` 가 `open` 또는 `pending` 인 것입니다. `closed`(종료)와 `spam` 은 긴급이든 VIP 든 목록에 나오면 안 됩니다.\n\n`tickets` 에서 해당하는 티켓의 `id` 만 `id` 오름차순으로 뽑는 SQL 을 `/tmp/q1.sql` 에 저장하세요.' + COMMON,
     '조건을 쓰는 대로 이어 붙인 뒤, 종료·스팸 티켓이 섞여 나오는지 결과를 직접 보세요. 조건 연결자들은 쓴 순서대로가 아니라 정해진 우선순위로 묶입니다.',
     sol(1, "SELECT id\nFROM tickets\nWHERE status IN ('open', 'pending')\n  AND (priority = 1 OR vip = 1)\nORDER BY id;",
         "AND 는 OR 보다 먼저 묶인다. 괄호 없이 status IN (...) AND priority = 1 OR vip = 1 로 쓰면 (status IN ... AND priority = 1) OR (vip = 1) 이 되어 종료·스팸 VIP 티켓이 딸려 나온다. '긴급이거나 VIP' 를 괄호로 한 덩어리로 묶는다. status NOT IN ('closed', 'spam') 도 같은 결과다"),
     SETUP, [has(1), same('실행 결과(순서까지)가 정답 쿼리와 같다', '/tmp/q1.sql', REF1),
             same('새 티켓이 생겨도 같다', '/tmp/q1.sql', REF1,
                  extra=ins('tickets', [(9001, 'x', 'closed', 1, 1), (9002, 'x', 'spam', 3, 1), (9003, 'x', 'pending', 3, 1), (9004, 'x', 'open', 4, 0), (9005, 'x', 'open', 1, 0), (9006, 'x', 'pending', 2, 0)]))])
# 2
REF2 = "SELECT id, TIMESTAMPDIFF(YEAR, birth, '2026-12-01') FROM members WHERE TIMESTAMPDIFF(YEAR, birth, '2026-12-01') >= 19 ORDER BY id"
b.nt('만 19세 이상 회원: 생일이 아직 안 지난 사람',
     '성인 전용 서비스를 여는 날(**2026년 12월 1일**)에 만 19세 이상인 회원만 안내 메일을 보내려 합니다. `members` 의 `birth` 는 생년월일(DATE)이고, 생일이 비어 있는(NULL) 회원은 나이를 알 수 없으니 대상이 아닙니다. 만 나이는 **생일이 지나야 한 살이 늘어납니다.** 해당 날짜에 생일이 딱 그날인 사람은 이미 한 살이 늘었습니다.\n\n대상 회원마다 열은 순서대로 (1) 회원 `id` (2) 2026-12-01 기준 **만 나이** 이고, `id` 오름차순으로 정렬합니다. 기준 날짜는 `CURDATE()` 가 아니라 2026-12-01 로 직접 씁니다. SQL 을 `/tmp/q2.sql` 에 저장하세요.' + COMMON,
     '연도만 빼면 올해 생일이 아직 안 온 사람이 한 살 많게 나옵니다. 두 날짜 사이가 몇 해인지 "꽉 찬" 해 수로 세어 주는 함수를 찾아보세요. 기준일 바로 앞뒤(11월 30일, 12월 1일, 12월 2일)에 태어난 회원이 몇 살로 나오는지 직접 SELECT 로 확인해 보세요.',
     sol(2, "SELECT id, TIMESTAMPDIFF(YEAR, birth, '2026-12-01') AS age\nFROM members\nWHERE TIMESTAMPDIFF(YEAR, birth, '2026-12-01') >= 19\nORDER BY id;",
         "TIMESTAMPDIFF(YEAR, 시작, 끝) 은 꽉 찬 해 수만 센다. YEAR(끝) - YEAR(시작) 으로 하면 12월 말 생일(생일이 아직 안 옴)이 한 살 많게 나온다. DATEDIFF / 365 는 윤년 때문에 경계에서 틀린다. birth 가 NULL 이면 나이도 NULL 이라 >= 19 가 참이 되지 않아 빠진다"),
     SETUP, [has(2), same('실행 결과(순서까지)가 정답 쿼리와 같다', '/tmp/q2.sql', REF2),
             same('새 회원이 생겨도 같다', '/tmp/q2.sql', REF2,
                  extra=ins('members', [(9001, 'x', '2007-12-01'), (9002, 'x', '2007-12-31'), (9003, 'x', '1999-12-01'), (9004, 'x', '2000-01-01'), (9005, 'x', '2004-02-29'), (9006, 'x', '2007-03-31'), (9007, 'x', None)]))])
# 3
REF3 = "SELECT DATE(viewed_at) - INTERVAL WEEKDAY(viewed_at) DAY AS wk, COUNT(*) FROM pageviews GROUP BY wk ORDER BY wk"
b.nt('주간 조회수: 월요일에 시작하는 주, 일요일 밤과 해를 넘는 주',
     '사이트 조회 기록(`pageviews`, 조회한 시각 `viewed_at`)을 **월요일에 시작하는 주** 단위로 세어 주간 보고서를 만들려 합니다. 월요일 00:00:00 부터 일요일 23:59:59 까지가 한 주이고, 주가 해를 넘어도(예: 12월 28일 월요일~1월 3일 일요일) 한 주로 셉니다.\n\n주마다 열은 순서대로 (1) **그 주의 월요일 날짜**(`2026-12-21` 같은 날짜 형식, 시각은 붙이지 않습니다) (2) 그 주의 조회 건수 이고, 월요일 날짜가 빠른 주부터 정렬합니다. 조회가 하나도 없는 주는 나오지 않아도 됩니다. SQL 을 `/tmp/q3.sql` 에 저장하세요.' + COMMON,
     '시각에서 날짜만 떼고, 그 날짜가 그 주의 월요일에서 며칠째인지 알려 주는 함수와 날짜에서 일수를 빼는 방법을 조합해 보세요. 요일 번호는 함수마다 시작이 다릅니다. 일요일 밤 23:59:59 의 행이 다음 주로 넘어가지 않는지 확인해 보세요.',
     sol(3, "SELECT DATE(viewed_at) - INTERVAL WEEKDAY(viewed_at) DAY AS week_start, COUNT(*)\nFROM pageviews\nGROUP BY week_start\nORDER BY week_start;",
         "WEEKDAY() 는 월요일이 0, 일요일이 6 이라, 날짜에서 그 수만큼 일을 빼면 그 주의 월요일이다. DAYOFWEEK() 는 일요일이 1 이라 그대로 빼면 일요일에 시작하는 주가 된다. WEEK()·YEARWEEK() 의 번호만으로 묶으면 해를 넘는 주가 둘로 쪼개지거나 다른 해의 같은 번호와 섞일 수 있다. DATE(...) 로 시각을 먼저 떼서 일요일 23:59:59 가 제 주에 남는다"),
     SETUP, [has(3), same('실행 결과(순서까지)가 정답 쿼리와 같다', '/tmp/q3.sql', REF3),
             same('새 조회가 생겨도 같다', '/tmp/q3.sql', REF3,
                  extra=ins('pageviews', [('2027-02-28 23:59:59',), ('2027-03-01 00:00:00',), ('2026-12-26 05:00:00',), ('2027-01-03 00:00:00',), ('2027-01-04 23:00:00',), ('2027-06-30 12:00:00',)], '(viewed_at)'))])
# 4
REF4 = "SELECT channel, ROUND(100*SUM(signups)/SUM(visits),1) FROM campaigns GROUP BY channel HAVING SUM(visits)>0 ORDER BY 2 DESC, channel"
b.nt('채널별 전환율: 비율의 평균이 아니라 합계의 비율',
     '마케팅팀이 채널(`channel`)별 **전환율(%)** 을 알려 달라고 합니다. `campaigns` 는 캠페인마다 방문 수(`visits`)와 가입 수(`signups`)가 있고, 한 채널에 캠페인이 여러 개입니다. 채널의 전환율은 **그 채널 전체**의 방문 대비 가입 비율(%)입니다. (캠페인마다 전환율을 구해 평균 내면 방문 10 건짜리가 1000 건짜리와 같은 무게가 되어 틀립니다.) 방문 합계가 0 인 채널은 비율을 낼 수 없으니 결과에서 뺍니다.\n\n채널마다 열은 순서대로 (1) 채널 이름 (2) 전환율을 **소수 첫째 자리까지 반올림**한 값 이고, 전환율이 높은 채널부터, 같으면 채널 이름 순으로 정렬합니다. SQL 을 `/tmp/q4.sql` 에 저장하세요.' + COMMON,
     '캠페인별 비율을 먼저 내지 말고, 채널로 묶은 뒤 분자 합계와 분모 합계를 각각 구해 나눠 보세요. 묶은 결과를 거르는 조건은 어느 절에 쓰는지 생각해 보세요. 나눗셈의 분모가 0 인 줄이 어디서 생기는지도 확인해 보세요.',
     sol(4, "SELECT channel, ROUND(100 * SUM(signups) / SUM(visits), 1) AS rate\nFROM campaigns\nGROUP BY channel\nHAVING SUM(visits) > 0\nORDER BY rate DESC, channel;",
         "채널의 전환율은 SUM(signups) / SUM(visits) 이다. AVG(signups / visits) 는 캠페인마다의 비율을 같은 무게로 평균 내서 작은 캠페인이 결과를 끌어당기고, 방문이 0 인 캠페인은 NULL 이라 평균에서도 조용히 빠진다. 방문 합계가 0 인 채널은 HAVING 으로 뺀다(집계 결과를 거르는 조건이라 WHERE 가 아니라 HAVING)"),
     SETUP, [has(4), same('실행 결과(순서까지)가 정답 쿼리와 같다', '/tmp/q4.sql', REF4),
             same('새 캠페인이 생겨도 같다', '/tmp/q4.sql', REF4,
                  extra=ins('campaigns', [(9001, 'sns', 400, 100), (9002, 'event', 0, 0), (9003, 'tv', 1000, 100), (9004, 'tv', 4, 4), (9005, 'tv', 1000, 100), (9006, 'push', 0, 0), (9007, 'push', 0, 0), (9008, 'blog', 500, 0)]))])
# 5
REF5 = ("SELECT id, CASE WHEN CHAR_LENGTH(name) <= 1 THEN name WHEN CHAR_LENGTH(name) = 2 THEN CONCAT(LEFT(name,1),'*') "
        "ELSE CONCAT(LEFT(name,1), REPEAT('*', CHAR_LENGTH(name)-2), RIGHT(name,1)) END FROM applicants ORDER BY id")
b.nt('지원자 이름 가리기: 한글은 글자 수로 센다',
     '외부 심사위원에게 보낼 지원자 명단(`applicants`)에서 이름을 가려야 합니다. 규칙은 이렇습니다. 이름이 **3글자 이상**이면 첫 글자와 마지막 글자만 남기고 가운데를 글자 수만큼 `*` 로 바꿉니다(`김철수` → `김*수`, `남궁민수` → `남**수`). **2글자**는 첫 글자만 남기고 `이수` → `이*`. **1글자**는 그대로 둡니다. 이름이 비어 있는(NULL) 행은 결과도 NULL 입니다. 영문 이름도 같은 규칙입니다.\n\n지원자마다 열은 순서대로 (1) `id` (2) 가린 이름 이고, `id` 오름차순으로 정렬합니다. SQL 을 `/tmp/q5.sql` 에 저장하세요.' + COMMON,
     '한글 한 글자는 바이트로는 한 글자가 아닙니다. 이름 길이를 어느 함수로 재느냐에 따라 별 개수가 달라집니다. 길이에 따라 다르게 처리해야 하니 조건에 따라 값을 고르는 구문이 필요합니다. 첫 글자와 끝 글자를 꺼내는 함수, 같은 글자를 여러 번 반복하는 함수를 찾아보세요.',
     sol(5, "SELECT id,\n       CASE WHEN CHAR_LENGTH(name) <= 1 THEN name\n            WHEN CHAR_LENGTH(name) = 2 THEN CONCAT(LEFT(name, 1), '*')\n            ELSE CONCAT(LEFT(name, 1), REPEAT('*', CHAR_LENGTH(name) - 2), RIGHT(name, 1))\n       END\nFROM applicants\nORDER BY id;",
         "CHAR_LENGTH 는 글자 수, LENGTH 는 바이트 수다. utf8mb4 에서 한글 한 글자는 3바이트라 LENGTH('김철수') 는 9 이고, 이것으로 별을 세면 한 글자짜리 이름에도 별이 여러 개 붙는다. 2글자 이름을 3글자 이상 규칙으로 처리하면 REPEAT('*', 0) 이 빈 글자라 '이수' 가 그대로 나온다. 이름이 NULL 이면 CHAR_LENGTH 도 NULL 이라 어떤 WHEN 도 맞지 않고, ELSE 의 CONCAT 이 NULL 을 돌려준다"),
     SETUP, [has(5), same('실행 결과(순서까지)가 정답 쿼리와 같다', '/tmp/q5.sql', REF5),
             same('새 지원자가 생겨도 같다', '/tmp/q5.sql', REF5,
                  extra=ins('applicants', [(9001, '정'), (9002, '오서'), (9003, '황보지후'), (9004, 'Jo'), (9005, '가나다라마'), (9006, None), (9007, 'Bob Lee')]))])
# 6
REF6 = "SELECT DATE(paid_at - INTERVAL 4 HOUR) AS d, SUM(amount) FROM receipts GROUP BY d ORDER BY d"
b.nt('새벽 결제는 전날 매출: 영업일 기준 일매출',
     '심야 식당 결제 기록(`receipts`, 결제 시각 `paid_at`, 금액 `amount`)으로 일매출을 내려 합니다. 이 가게는 **새벽 4시에 영업일이 바뀝니다.** 04:00:00 부터 다음 날 03:59:59 까지의 결제가 한 영업일이고, 예를 들어 12월 2일 02:00 결제는 **12월 1일** 매출입니다. 정확히 04:00:00 결제는 새 영업일에 속합니다.\n\n영업일마다 열은 순서대로 (1) 영업일 날짜(`2026-12-01` 같은 날짜 형식, 시각은 붙이지 않습니다) (2) 그 영업일의 `amount` 합계 이고, 날짜가 빠른 영업일부터 정렬합니다. SQL 을 `/tmp/q6.sql` 에 저장하세요.' + COMMON,
     '결제 시각을 몇 시간 뒤로 물리면 새벽 결제가 전날로 넘어갑니다. 그 값에서 날짜만 떼어 묶으세요. 월말·연말 새벽과 04:00:00 정각, 03:59:59 의 행이 어느 날로 가는지 직접 SELECT 로 확인해 보세요.',
     sol(6, "SELECT DATE(paid_at - INTERVAL 4 HOUR) AS biz_day, SUM(amount)\nFROM receipts\nGROUP BY biz_day\nORDER BY biz_day;",
         "결제 시각에서 4시간을 빼면 04:00:00 이후는 같은 날, 그 전은 전날이 된다. 그래서 DATE(paid_at - INTERVAL 4 HOUR) 로 묶으면 영업일이 된다. DATE(paid_at) 로 묶으면 새벽 결제가 다음 날 매출에 들어가고, 날짜를 떼지 않고 묶으면 영업일마다 시각이 붙어 날짜 형식이 맞지 않는다. WHERE HOUR(paid_at) < 4 처럼 새벽만 따로 거르면 낮 매출이 사라진다. CASE 로 새벽이면 하루를 빼도 같은 결과다"),
     SETUP, [has(6), same('실행 결과(순서까지)가 정답 쿼리와 같다', '/tmp/q6.sql', REF6),
             same('새 결제가 생겨도 같다', '/tmp/q6.sql', REF6,
                  extra=ins('receipts', [(9001, '2027-01-01 01:00:00', 900), (9002, '2026-12-04 04:00:00', 400), (9003, '2026-12-04 03:59:59', 300), (9004, '2026-12-31 23:00:00', 100), (9005, '2027-01-01 04:00:00', 50), (9006, '2026-12-05 00:00:00', 70)]))])
# 7
REF7 = "SELECT id FROM articles WHERE FIND_IN_SET('sql', tags) > 0 ORDER BY id"
b.nt('태그가 sql 인 글 찾기: nosql 과 mysql 은 빼고',
     '글 표(`articles`)의 `tags` 열에는 태그가 쉼표로 이어 붙어 있습니다(예: `db,sql,tuning`). 쉼표 앞뒤에 공백은 없습니다. 태그가 정확히 **`sql`** 인 글을 찾으려 합니다. `nosql`, `mysql`, `sql-server`, `sqlite` 처럼 글자만 포함할 뿐 태그가 `sql` 이 아닌 글은 나오면 안 됩니다. 태그가 `sql` 하나인 글도, 여러 태그 중 하나가 `sql` 인 글도 포함합니다. 태그가 비어 있거나(`\'\'`) NULL 인 글은 대상이 아닙니다.\n\n해당하는 글의 `id` 만 `id` 오름차순으로 뽑는 SQL 을 `/tmp/q7.sql` 에 저장하세요.' + COMMON,
     '`LIKE \'%sql%\'` 로 먼저 해 보고, 어떤 글이 딸려 나오는지 보세요. 쉼표로 구분된 목록에서 한 항목이 통째로 있는지 묻는 전용 함수가 있습니다. 다른 방법으로는 목록의 앞뒤에 쉼표를 하나씩 붙여서 찾을 수도 있습니다.',
     sol(7, "SELECT id\nFROM articles\nWHERE FIND_IN_SET('sql', tags) > 0\nORDER BY id;",
         "FIND_IN_SET(찾는 값, 쉼표 목록) 은 목록에서 그 항목이 통째로 몇 번째인지(없으면 0)를 돌려준다. LIKE '%sql%' 은 nosql·mysql·sqlite 까지 잡는다. CONCAT(',', tags, ',') LIKE '%,sql,%' 나 REGEXP '(^|,)sql(,|$)' 도 같은 결과다. 빈 글자는 0, NULL 은 NULL 이라 둘 다 조건을 통과하지 못해 빠진다. 다만 쉼표 목록을 한 칸에 담는 설계는 이런 조회가 어렵고 인덱스도 못 쓰므로 표를 나누는 쪽이 낫다"),
     SETUP, [has(7), same('실행 결과(순서까지)가 정답 쿼리와 같다', '/tmp/q7.sql', REF7),
             same('새 글이 생겨도 같다', '/tmp/q7.sql', REF7,
                  extra=ins('articles', [(9001, 'a,sql'), (9002, 'sql,b'), (9003, 'sqlx'), (9004, 'x,sqlx,y'), (9005, 'a,b,sql,c'), (9006, 'my,sql'), (9007, 'nosql,mysql'), (9008, None), (9009, 'sq,l')]))])
# 8
REF8 = "SELECT dept, COALESCE(SUM(CAST(REPLACE(REPLACE(amount_text,',',''),'원','') AS UNSIGNED)),0) s FROM expenses GROUP BY dept ORDER BY s DESC, dept"
b.nt('금액이 글자로 저장된 경비 표: 부서별 합계',
     '경비 표(`expenses`)의 `amount_text` 는 엑셀에서 옮겨 온 **글자** 입니다. `12,500`, `12,500원`, `800`, `1,200,000` 처럼 천 단위 쉼표가 있고 끝에 `원` 이 붙은 것도 있습니다. 비어 있는 칸(NULL 이나 `\'\'`)은 0 원으로 칩니다. 열의 자료형은 바꾸지 않고 조회에서만 처리합니다.\n\n부서(`dept`)마다 열은 순서대로 (1) 부서 이름 (2) 경비 **합계(원, 정수)** 이고, 합계가 큰 부서부터, 같으면 부서 이름 순으로 정렬합니다. 모든 칸이 비어 있는 부서도 합계 0 으로 나와야 합니다. SQL 을 `/tmp/q8.sql` 에 저장하세요.' + COMMON,
     '`SELECT \'12,500\' + 0;` 을 실행해 어떤 값이 나오는지 보세요. 글자를 숫자로 바꾸기 전에 숫자가 아닌 글자를 먼저 없애야 합니다. 모든 값이 NULL 인 묶음의 합계가 무엇인지도 직접 확인해 보세요.',
     sol(8, "SELECT dept,\n       COALESCE(SUM(CAST(REPLACE(REPLACE(amount_text, ',', ''), '원', '') AS UNSIGNED)), 0) AS total\nFROM expenses\nGROUP BY dept\nORDER BY total DESC, dept;",
         "글자를 숫자로 바꿀 때는 맨 앞의 숫자까지만 읽고 나머지를 버려서 '12,500' + 0 은 12 가 된다(경고만 나오고 조용히). 쉼표와 '원' 을 REPLACE 로 먼저 지운 뒤 CAST 한다. 빈 글자는 CAST 로 0 이 되고, NULL 은 SUM 이 건너뛰므로 모두 NULL 인 부서는 SUM 이 NULL 이라 COALESCE 로 0 을 준다"),
     SETUP, [has(8), same('실행 결과(순서까지)가 정답 쿼리와 같다', '/tmp/q8.sql', REF8, norm=True),
             same('새 경비가 생겨도 같다', '/tmp/q8.sql', REF8, norm=True,
                  extra=ins('expenses', [(9001, 'hr', '2,000원'), (9002, 'ops', '999'), (9003, 'legal', None), (9004, 'legal', None), (9005, 'dev', '1,000,000원'), (9006, 'qa', '7,654,321')]))])
# 9
b.choice('BETWEEN 의 앞뒤를 바꿔 쓰면', '`receipts` 에서 금액이 1만 원에서 5만 원 사이인 결제를 찾으려다 실수로 값을 거꾸로 써서 `SELECT id FROM receipts WHERE amount BETWEEN 50000 AND 10000;` 를 실행했습니다. 어떻게 될까요?',
         '`BETWEEN a AND b` 는 `amount >= a AND amount <= b` 와 같은 뜻입니다. 이 식을 풀어 써서 두 조건을 동시에 만족하는 값이 있는지 생각해 보세요.',
         ['오류 없이 0행이 나온다. 50000 이상이면서 10000 이하인 값은 없기 때문이다', '1만 원에서 5만 원 사이 행이 나온다. 서버가 작은 값을 앞으로 바꿔 비교하기 때문이다', '오류가 난다. 앞 값이 뒤 값보다 크면 구문을 처리할 수 없기 때문이다', '5만 원 이상인 행만 나온다. 뒤에 쓴 값은 무시되기 때문이다'], 0,
         '`amount BETWEEN 50000 AND 10000` 은 `amount >= 50000 AND amount <= 10000` 으로 풀리고, 이 두 조건을 함께 만족하는 값은 없어서 **오류 없이 0행** 이 나옵니다. 서버가 앞뒤를 알아서 바꿔 주지 않아서, 값을 변수나 입력으로 받는 쿼리에서 순서가 뒤집히면 조용히 빈 결과가 나옵니다. 의심스러우면 `LEAST`/`GREATEST` 로 작은 값을 앞에 오게 하거나 앱에서 먼저 확인합니다.')
# 10
b.fill('주문 번호 앞을 0 으로 채우기', '주문 번호 `42` 를 `ORD-000042` 처럼 **여섯 자리가 되도록 앞을 0 으로 채워** 보여 주려 합니다. 빈칸에 알맞은 함수를 고르세요.', '숫자를 글자로 바꿔 일정한 길이가 되도록 한쪽에 같은 글자를 채워 넣는 함수입니다. 어느 쪽에 채우는지가 중요합니다.',
       "SELECT CONCAT('ORD-', {0}(42, 6, '0')) AS order_no;", ['LPAD', 'RPAD', 'REPEAT', 'FORMAT', 'CONCAT'], [0],
       '`LPAD(값, 길이, 채울 글자)` 는 **왼쪽** 에 채워 지정한 길이로 맞추므로 `000042` 가 됩니다. `RPAD` 는 오른쪽에 채워 `420000` 이 되고, `REPEAT` 는 인자가 둘(글자, 횟수)이라 셋을 주면 오류가 납니다. `FORMAT` 은 숫자를 소수 자릿수와 지역 형식으로 꾸미는 함수이고, `CONCAT` 은 단순히 이어 붙여 `4260` 이 됩니다. `LPAD` 는 값이 지정한 길이보다 길면 **뒤를 잘라** 버리니(`LPAD(\'1234567\', 6, \'0\')` 은 `123456`) 번호가 자릿수를 넘을 수 있으면 길이를 넉넉히 잡습니다.')
# 11
b.order('주 단위 집계 쿼리를 확인하며 만드는 순서', '`pageviews` 의 시각 열로 월요일 시작 주 단위 건수 쿼리를 새로 만들려 합니다. 안전하게 만드는 순서로 놓으세요. 식은 저장 형식을 안 뒤에 쓰고 묶기 전에 몇 행으로 확인하며, 정렬은 묶은 결과를 확인한 뒤에 붙이며, 경계 점검은 쿼리가 완성된 뒤에 합니다.',
        '단계마다 앞 단계의 결과가 다음 단계의 재료입니다.',
        ['그 식으로 GROUP BY 하고 COUNT(*) 를 붙여 주별 건수를 낸다', '주 월요일 날짜로 ORDER BY 를 붙여 오래된 주부터 보이게 한다', '시각 열의 형식과 값 몇 개를 SELECT 로 살펴본다', '12월 말~1월 초 행으로 해를 넘는 주가 한 줄로 나오는지 점검한다', '시각을 월요일 날짜로 바꾸는 식을 SELECT 로 몇 행만 확인한다'], [2, 4, 0, 1, 3],
        '시각 열 확인 -> 식 확인 -> 묶어서 세기 -> 정렬 -> 경계 점검 순서입니다. 열의 형식(DATETIME 인지 글자인지)을 모르면 식을 쓸 수 없고, 식은 GROUP BY 에 넣기 전에 몇 행으로 먼저 확인해야 틀린 식이 집계 속에 숨지 않습니다. 정렬은 묶은 결과가 맞는지 본 뒤에 붙이고, 해를 넘는 주 같은 경계는 쿼리가 완성된 뒤 그 구간 행으로 확인합니다.')

if __name__ == '__main__':
    preview(b)
