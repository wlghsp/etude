import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 665: MariaDB 운영 기초 실습 (단원 20 "MariaDB 운영 기초" 의 실습 짝). 백로그: docs/research/content_gap_2026-11-19/gap_db.md
# 비교한 세트(데이터베이스 분야 터미널 전체 + 단원 20 퀴즈 + 형제 세트 set64x~set657):
#  - 502/513 (세션 찾기·KILL id), 507 (계정·권한·ROLE), 524 (보안·bind-address), 559 (상태 지표·가장 큰 테이블), 560 (문자셋),
#    561 (온라인 DDL·CSV), 506 (슬로우 로그·EXPLAIN), 634 (버퍼 풀·SET GLOBAL 로 못 바꾸는 값), 109 (덤프·복원 DB 단위), 637/638/557/558 (동시성·락), 657 (SQL 조회)
# 이 세트의 새 각도:
#  1 계정별 동시 접속 수 제한 (507 은 권한만 다룬다, MAX_USER_CONNECTIONS 는 어디에도 없음)
#  2 max_statement_time 으로 폭주 쿼리 자동 중단 (513 은 사람이 KILL, 여기는 서버가 알아서 끊게 한다)
#  3 SET GLOBAL 과 설정 파일 영구화, 재시작 뒤 확인 (634 는 재시작 없이 바꾸기만, 파일에 남기는 문제 없음)
#  4 mariadb-dump --where 로 일부 행만 덤프해 다른 DB 에 복원 (109 는 DB·표 전체 덤프)
#  5 PK 없는 테이블 찾기 (information_schema 점검 쿼리, 559 는 크기만 본다)
#  6 AUTO_INCREMENT 한계: SMALLINT id 가 차기 전에 확장 (91 은 복제 대역 문제)
#  7 read_only 로 점검 창 만들기 (앱은 막고 관리자는 허용)
#  8 KILL USER 로 한 계정의 세션만 한꺼번에 끊기 (502/513 은 id 하나씩)

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

KILL = "for id in $(mariadb -N -e \"SELECT id FROM information_schema.processlist WHERE id<>CONNECTION_ID() AND user<>'system user'\"); do mariadb -e \"KILL $id\" >/dev/null 2>&1; done"
RESET_SQL = """SET GLOBAL read_only=0; SET GLOBAL max_statement_time=0; SET GLOBAL max_connections=151;
DROP DATABASE IF EXISTS shop; DROP DATABASE IF EXISTS crm; DROP DATABASE IF EXISTS archive; DROP DATABASE IF EXISTS chk_restore;
CREATE DATABASE shop;
DROP USER IF EXISTS 'batch'@'localhost'; CREATE USER 'batch'@'localhost' IDENTIFIED BY 'Batch_pw_1'; GRANT SELECT, INSERT ON shop.* TO 'batch'@'localhost';
"""
ORDERS_DDL = "CREATE TABLE shop.orders (id INT AUTO_INCREMENT PRIMARY KEY, customer VARCHAR(20) NOT NULL, amount INT NOT NULL, created_at DATETIME NOT NULL) ENGINE=InnoDB;\n"
def base(extra_sql=''):
    return "rm -f /etc/mysql/mariadb.conf.d/99-ops.cnf; " + DBUP + "; " + KILL + "; " + put('/tmp/.s.sql', RESET_SQL + extra_sql) + "; mariadb < /tmp/.s.sql; " + CLEAN
BP = '-ubatch -pBatch_pw_1'
START = "nohup mysqld_safe >/dev/null 2>&1 &\nfor i in $(seq 1 60); do mariadb -e 'select 1' >/dev/null 2>&1 && break; sleep 0.5; done"
STOP = "mariadb-admin shutdown; for i in $(seq 1 30); do mariadb-admin ping >/dev/null 2>&1 || break; sleep 0.5; done"

OLD = [(1, 'kim', 12000, '2025-01-15 10:00:00'), (2, 'lee', 8000, '2025-02-03 09:30:00'), (3, 'park', 15000, '2025-03-21 14:10:00'),
       (4, 'choi', 22000, '2025-04-30 23:59:59'), (5, 'kim', 9000, '2025-05-12 11:00:00'), (6, 'jung', 31000, '2025-06-18 16:45:00'),
       (7, 'lee', 4500, '2025-08-01 08:00:00'), (8, 'han', 27000, '2025-09-09 19:20:00'), (9, 'kim', 6000, '2025-10-10 10:10:10'),
       (10, 'seo', 18000, '2025-11-24 13:00:00'), (11, 'park', 7200, '2025-12-30 17:30:00'), (12, 'choi', 41000, '2025-12-31 23:59:59')]
NEW = [(13, 'kim', 5000, '2026-01-01 00:00:00'), (14, 'lee', 13000, '2026-01-20 12:00:00'), (15, 'han', 9900, '2026-02-14 15:15:00'),
       (16, 'seo', 25000, '2026-03-03 09:00:00'), (17, 'jung', 3300, '2026-04-18 18:18:18'), (18, 'park', 47000, '2026-05-25 10:00:00'),
       (19, 'kim', 8800, '2026-06-30 21:00:00'), (20, 'choi', 16000, '2026-07-07 07:07:07')]
def sqlv(r): return '(' + ','.join(str(v) if isinstance(v, int) else "'" + v + "'" for v in r) + ')'
ORDERS_DATA = "INSERT INTO shop.orders VALUES " + ','.join(sqlv(r) for r in OLD + NEW) + ";\n"

b = SetBuilder(665, 'MariaDB 운영 실습: 접속 수 제한, 폭주 쿼리 자동 중단, 설정 영구화, 부분 덤프, PK 점검, 점검 창',
               '운영 중인 MariaDB 에서 개발자가 자주 부딪히는 일을 직접 처리합니다. 한 계정이 접속 자리를 다 먹지 못하게 제한하고, 폭주하는 쿼리를 서버가 알아서 끊게 하고, SET GLOBAL 로 바꾼 값을 설정 파일에 남겨 재시작 뒤에도 확인합니다. 또 조건에 맞는 행만 덤프해 다른 DB 에 옮기고, PK 없는 표를 찾고, 꽉 차 가는 AUTO_INCREMENT 컬럼을 넓히고, read_only 로 점검 창을 열고, 한 계정의 세션만 한꺼번에 끊어 봅니다.',
               'linux-db', '데이터베이스', 20, 573, '🛠️',
               [{"title": "CREATE USER (자원 제한)", "url": "https://mariadb.com/kb/en/create-user/"}, {"title": "max_statement_time", "url": "https://mariadb.com/kb/en/aborting-statements/"}, {"title": "mariadb-dump", "url": "https://mariadb.com/kb/en/mariadb-dump/"}], 3)

# 1
b.nt('배치 계정이 접속을 다 먹지 않게: 계정별 접속 수 제한',
     '야간 배치가 `batch` 계정으로 접속을 수십 개 열어, 서비스가 쓸 접속 자리가 모자랐던 적이 있습니다. 서버 전체 한도(`max_connections`)는 그대로 두고, **`batch`@`localhost` 계정 하나가 동시에 2개까지만** 접속하도록 제한하세요.\n\n(이 계정의 비밀번호는 `Batch_pw_1` 입니다. 채점은 이 계정으로 접속을 실제로 여러 개 열어 봅니다.)',
     '계정 자체에 붙는 자원 제한이 있습니다. 서버 전체 설정과는 다릅니다.',
     "mariadb -e \"ALTER USER 'batch'@'localhost' WITH MAX_USER_CONNECTIONS 2\"\nmariadb -N -e \"SELECT user, max_user_connections FROM mysql.user WHERE user='batch'\"",
     base(),
     [chk('batch 계정에 접속 수 제한이 걸렸다', '[ "$(mariadb -N -e "SELECT max_user_connections FROM mysql.user WHERE user=\'batch\' AND host=\'localhost\'")" = 2 ]'),
      chk('접속 하나는 평소처럼 된다', f'mariadb {BP} -e "select 1" >/dev/null 2>&1'),
      chk('한도를 넘는 접속만 거절된다',
          f'mariadb {BP} -e "select sleep(3)" >/dev/null 2>&1 & mariadb {BP} -e "select sleep(3)" >/dev/null 2>&1 & for i in 1 2 3 4 5 6 7 8 9 10; do [ "$(mariadb -N -e "SELECT COUNT(*) FROM information_schema.processlist WHERE user=\'batch\'")" = 2 ] && break; sleep 0.2; done; mariadb {BP} -e "select 1" >/tmp/c3.out 2>&1; r=$?; wait; [ $r -ne 0 ] && grep -q 1226 /tmp/c3.out'),
      chk('서버 전체 접속 한도는 그대로다', '[ "$(mariadb -N -e "SELECT @@global.max_connections, @@global.max_user_connections")" = "$(printf \'151\\t0\')" ]')])
# 2
b.nt('폭주 쿼리를 서버가 알아서 끊게: 실행 시간 상한',
     '리포트 쿼리가 가끔 몇 분씩 돌아 서버를 붙잡습니다. 그때마다 사람이 KILL 할 수는 없으니, **새로 접속하는 모든 세션에서 한 쿼리가 1초를 넘기면 서버가 스스로 중단**하게 설정하세요.\n\n서버를 다시 시작하지 않고 바꿉니다. (채점은 새 접속으로 3초짜리 쿼리를 실제로 돌려 봅니다.)',
     '쿼리 한 개의 실행 시간에 거는 상한은 별도 변수입니다. 지금 세션만이 아니라 앞으로 열리는 세션 전체에 적용되어야 합니다.',
     "mariadb -e 'SET GLOBAL max_statement_time = 1'\nmariadb shop -e 'SELECT SLEEP(3)'   # ERROR 1969: ... max_statement_time exceeded",
     base(ORDERS_DDL),
     [chk('서버 전체 기본 실행 시간 상한이 걸렸다', '[ "$(mariadb -N -e "SELECT @@global.max_statement_time > 0 AND @@global.max_statement_time <= 1")" = 1 ]'),
      chk('새 접속에서 오래 걸리는 쿼리가 중단된다', 'mariadb shop -e "SELECT SLEEP(3)" >/tmp/st.out 2>&1; grep -q 1969 /tmp/st.out'),
      chk('짧은 쿼리는 영향이 없다', '[ "$(mariadb -N shop -e "SELECT 1+1")" = 2 ]')])
# 3
b.nt('SET GLOBAL 로 끝이 아니다: 재시작해도 남기고 확인하기',
     '접속이 늘어 `max_connections` 를 **300** 으로 올려야 합니다. `SET GLOBAL` 만 하면 다음 재시작 때 151 로 되돌아갑니다. 설정 파일 `/etc/mysql/mariadb.conf.d/99-ops.cnf` 를 만들어 값을 남기고, **서버를 한 번 다시 시작**해서 재시작 뒤에도 300 인지 확인될 때까지 하세요.\n\n서버 끄기는 `mariadb-admin shutdown`, 켜기는 `nohup mysqld_safe >/dev/null 2>&1 &` 입니다. (켠 뒤 몇 초 걸립니다.) 채점할 때 서버가 떠 있어야 합니다.',
     '설정 파일에서 서버 옵션은 서버용 그룹 제목 아래에 적습니다. 파일을 만든 뒤 서버를 다시 읽혀야 값이 들어옵니다.',
     "printf '[mysqld]\\nmax_connections = 300\\n' > /etc/mysql/mariadb.conf.d/99-ops.cnf\n" + STOP + "\n" + START + "\nmariadb -N -e 'SELECT @@max_connections'",
     base() + "; cp /run/mysqld/mysqld.pid /var/tmp/.ops_pid0",
     [chk('서버가 다시 시작됐다', '[ "$(cat /run/mysqld/mysqld.pid)" != "$(cat /var/tmp/.ops_pid0)" ] && mariadb-admin ping >/dev/null 2>&1'),
      chk('설정 파일에 값이 남아 있다', "my_print_defaults mysqld server mariadbd mariadb mysqld-10.6 mariadb-10.6 | grep -Eqx -- '--max[-_]connections=300'"),
      chk('다시 시작한 서버가 그 값으로 동작한다', '[ "$(mariadb -N -e "SELECT @@global.max_connections")" = 300 ]')])
# 4
b.nt('2025년 주문만 덤프해서 archive 로 옮기기',
     '`shop.orders` 에 2025년과 2026년 주문이 섞여 있습니다. 2025년(`created_at` 이 2026-01-01 이전) 주문만 보관용 DB `archive` 로 복사해 두려 합니다.\n\n1. `mariadb-dump` 로 `orders` **표 하나**에서 2025년 행만 `/tmp/orders_2025.sql` 로 덤프합니다. 표 정의도 함께 담겨 있어야 합니다. (데이터베이스 이름은 파일에 넣지 않습니다.)\n2. `archive` 데이터베이스를 만들고 그 파일을 불러옵니다.\n\n원본 `shop.orders` 는 지우지 않고 그대로 둡니다. 채점은 덤프 파일을 새 DB 에 직접 불러와 보고, 같은 행들이 들어오는지 봅니다.',
     '덤프 도구에는 행을 거르는 옵션이 있습니다. 거르는 조건은 WHERE 뒤에 쓰는 식 그대로입니다.',
     "mariadb-dump --where=\"created_at < '2026-01-01'\" shop orders > /tmp/orders_2025.sql\nmariadb -e 'CREATE DATABASE archive'\nmariadb archive < /tmp/orders_2025.sql\nmariadb -N archive -e 'SELECT COUNT(*) FROM orders'",
     base(ORDERS_DDL + ORDERS_DATA),
     [chk('덤프 파일은 표 하나짜리이고 2025년 행만 담았다',
          "[ -s /tmp/orders_2025.sql ] && ! grep -qiE '^(USE |CREATE DATABASE)' /tmp/orders_2025.sql && mariadb -e 'DROP DATABASE IF EXISTS chk_restore; CREATE DATABASE chk_restore' && mariadb chk_restore < /tmp/orders_2025.sql 2>/dev/null; "
          "a=$(mariadb -N chk_restore -e 'SELECT COUNT(*), SUM(id), SUM(amount) FROM orders' 2>/dev/null); mariadb -e 'DROP DATABASE IF EXISTS chk_restore'; "
          "[ -n \"$a\" ] && [ \"$a\" = \"$(mariadb -N shop -e \"SELECT COUNT(*), SUM(id), SUM(amount) FROM orders WHERE created_at < '2026-01-01'\")\" ]"),
      chk('archive.orders 에 같은 행이 들어갔다', "[ \"$(mariadb -N archive -e 'SELECT COUNT(*), SUM(id), SUM(amount) FROM orders' 2>/dev/null)\" = \"$(mariadb -N shop -e \"SELECT COUNT(*), SUM(id), SUM(amount) FROM orders WHERE created_at < '2026-01-01'\")\" ]"),
      chk('원본 orders 는 그대로다', '[ "$(mariadb -N shop -e "SELECT COUNT(*) FROM orders")" = 20 ]')])
# 5
NOPK_SETUP = """CREATE DATABASE crm;
CREATE TABLE shop.customers (id INT PRIMARY KEY, name VARCHAR(20)) ENGINE=InnoDB;
CREATE TABLE shop.orders (id INT AUTO_INCREMENT PRIMARY KEY, customer_id INT, amount INT) ENGINE=InnoDB;
CREATE TABLE shop.event_log (at DATETIME, msg VARCHAR(40)) ENGINE=InnoDB;
CREATE TABLE shop.codes (code VARCHAR(10) NOT NULL, label VARCHAR(20), UNIQUE KEY uq_code (code)) ENGINE=InnoDB;
CREATE VIEW shop.v_big AS SELECT id, amount FROM shop.orders WHERE amount > 100;
CREATE TABLE crm.contacts (id INT PRIMARY KEY, email VARCHAR(40)) ENGINE=InnoDB;
CREATE TABLE crm.notes (contact_id INT, body VARCHAR(60)) ENGINE=InnoDB;
"""
REF5 = "SELECT t.table_schema, t.table_name FROM information_schema.tables t LEFT JOIN information_schema.table_constraints c ON c.table_schema=t.table_schema AND c.table_name=t.table_name AND c.constraint_type='PRIMARY KEY' WHERE t.table_type='BASE TABLE' AND t.table_schema NOT IN ('mysql','information_schema','performance_schema','sys') AND c.constraint_name IS NULL;"
b.nt('PK 없는 테이블 찾아내는 점검 쿼리',
     'PK 가 없는 표는 복제와 온라인 변경에서 말썽을 일으킵니다. 서버의 모든 사용자 데이터베이스에서 **PK(기본 키)가 없는 표**를 찾는 쿼리를 `/tmp/nopk.sql` 로 저장하세요.\n\n- 출력은 **스키마 이름, 표 이름** 두 열입니다. (`mariadb -N < /tmp/nopk.sql` 로 실행됩니다.)\n- 시스템 스키마(`mysql`, `information_schema`, `performance_schema`, `sys`)와 뷰는 뺍니다.\n- UNIQUE 키만 있고 PK 는 없는 표도 PK 없는 표로 셉니다.\n\n채점은 표를 새로 만들어 보면서 쿼리가 늘 정답을 내는지 봅니다. 결과를 손으로 적은 파일은 통과하지 못합니다.',
     '표의 제약 조건 목록에서 PK 종류를 가진 표를 먼저 떠올려 보세요. 없는 쪽을 찾는 방법은 여러 가지입니다.',
     "cat > /tmp/nopk.sql <<'EOF'\n" + REF5 + "\nEOF\nmariadb -N < /tmp/nopk.sql",
     base(NOPK_SETUP),
     [chk('쿼리가 PK 없는 표를 정확히 골라낸다',
          put('/tmp/.ref5.sql', REF5) + "; mariadb -e 'CREATE TABLE crm.chk_x1 (a INT); CREATE TABLE crm.chk_x2 (a INT PRIMARY KEY, b INT)'; "
          "mariadb -N < /tmp/.ref5.sql > /tmp/b.out; mariadb -N < /tmp/nopk.sql > /tmp/a.out 2>/dev/null; sort /tmp/a.out -o /tmp/a.out; sort /tmp/b.out -o /tmp/b.out; "
          "[ -s /tmp/b.out ] && cmp -s /tmp/a.out /tmp/b.out; r=$?; mariadb -e 'DROP TABLE IF EXISTS crm.chk_x1, crm.chk_x2'; [ $r = 0 ]")])
# 6
b.nt('곧 꽉 찰 알림 번호: SMALLINT 를 넓히기',
     '`shop.notifications` 의 `id` 는 `SMALLINT`(최대 32767) AUTO_INCREMENT 입니다. 지금 32760번까지 쌓였으니 며칠 뒤면 INSERT 가 모두 실패합니다. 지금 있는 알림은 **그대로 두고**, 앞으로도 번호가 계속 매겨지도록 컬럼을 넓히세요.\n\n(채점은 새 알림을 20개 넣어 봅니다. 넣은 행은 채점이 곧바로 지웁니다.)',
     '컬럼의 자료형을 바꾸는 문장입니다. 바꿀 때 컬럼에 붙어 있던 속성이 함께 사라지지 않게 주의하세요.',
     "mariadb shop -e 'ALTER TABLE notifications MODIFY id BIGINT NOT NULL AUTO_INCREMENT'\nmariadb shop -e 'SHOW CREATE TABLE notifications\\G'",
     base("CREATE TABLE shop.notifications (id SMALLINT NOT NULL AUTO_INCREMENT PRIMARY KEY, msg VARCHAR(20) NOT NULL) ENGINE=InnoDB;\nINSERT INTO shop.notifications (msg) SELECT 'n' FROM shop.seq_1_to_32760;\n"),
     [chk('id 가 더 큰 정수형이다', '[ "$(mariadb -N -e "SELECT data_type IN (\'mediumint\',\'int\',\'bigint\') FROM information_schema.columns WHERE table_schema=\'shop\' AND table_name=\'notifications\' AND column_name=\'id\'")" = 1 ]'),
      chk('기존 알림이 그대로다', '[ "$(mariadb -N shop -e "SELECT CONCAT_WS(\',\', COUNT(*), MIN(id), MAX(id)) FROM notifications WHERE id <= 32760")" = "32760,1,32760" ]'),
      chk('한도를 넘어서도 번호가 계속 매겨진다',
          "mariadb shop -e \"INSERT INTO notifications (msg) SELECT 'chk' FROM seq_1_to_20\" >/dev/null 2>&1; "
          "r=$(mariadb -N shop -e \"SELECT COUNT(*) FROM notifications WHERE msg='chk' AND id>32767\"); mariadb shop -e \"DELETE FROM notifications WHERE msg='chk'\"; [ \"$r\" -ge 1 ]")])
# 7
b.nt('이전 작업 동안 앱은 막고 관리자는 쓰기: read_only 점검 창',
     '내일 새벽 데이터 이전 작업을 합니다. 작업 중에 앱(`batch` 계정)이 데이터를 쓰지 못하게 서버를 **읽기 전용**으로 돌리되, 관리자(`root`)는 계속 쓸 수 있어야 하고 앱의 **조회**도 계속 되어야 합니다. 서버를 다시 시작하지 않고 지금 바꾸세요. 읽기 전용 상태는 켜 둔 채로 두세요.\n\n(`batch` 계정의 비밀번호는 `Batch_pw_1`. 채점은 이 계정으로 INSERT 를 시도해 보고, 곧바로 지웁니다.)',
     '앱의 권한을 빼앗거나 계정을 잠그는 방법은 조회까지 막아 버립니다. 서버 전체의 쓰기 모드를 바꾸는 변수가 있습니다.',
     "mariadb -e 'SET GLOBAL read_only = 1'\nmariadb " + BP + " shop -e \"INSERT INTO orders (customer, amount, created_at) VALUES ('x', 1, NOW())\"   # ERROR 1290 read-only",
     base(ORDERS_DDL + ORDERS_DATA),
     [chk('서버가 읽기 전용이다', '[ "$(mariadb -N -e "SELECT @@global.read_only")" = 1 ]'),
      chk('앱 계정의 쓰기는 읽기 전용 오류로 거절된다',
          f"mariadb {BP} shop -e \"INSERT INTO orders (customer, amount, created_at) VALUES ('chk', 1, NOW())\" >/tmp/ro.out 2>&1; mariadb -e \"DELETE FROM shop.orders WHERE customer='chk'\"; grep -q 1290 /tmp/ro.out"),
      chk('앱 계정의 조회는 계속 된다', f'[ "$(mariadb {BP} -N shop -e "SELECT COUNT(*) FROM orders")" = 20 ]'),
      chk('관리자는 여전히 쓸 수 있다', "mariadb -e \"INSERT INTO shop.orders (customer, amount, created_at) VALUES ('chk', 1, NOW())\" && mariadb -e \"DELETE FROM shop.orders WHERE customer='chk'\"")])
# 8
SLEEPERS = " ".join(f"setsid mariadb {BP} -e 'SELECT SLEEP(300)' </dev/null >/dev/null 2>&1 &" for _ in range(3)) + \
           " setsid mariadb -e 'SELECT SLEEP(300)' </dev/null >/dev/null 2>&1 &" + \
           " for i in $(seq 1 30); do [ \"$(mariadb -N -e \"SELECT COUNT(*) FROM information_schema.processlist WHERE command='Query' AND info='SELECT SLEEP(300)'\")\" = 4 ] && break; sleep 0.3; done"
b.nt('한 계정의 세션만 한꺼번에 끊기',
     '`batch` 계정의 배치 세 개가 서로 엉켜 멈춘 채 접속을 붙잡고 있습니다. 같은 서버에는 관리자(`root`)가 돌리는 **긴 작업 하나**도 있는데 이것은 건드리면 안 됩니다.\n\n`batch` 계정의 **세션을 모두 끊되**, 계정을 지우거나 잠그지는 마세요. (끊은 뒤에도 `batch` 로 접속은 되어야 합니다. 비밀번호 `Batch_pw_1`.) 관리자의 긴 작업은 계속 돌고 있어야 합니다.',
     '세션 번호를 하나씩 찾아 끊는 것 말고, 계정 이름을 대상으로 한 번에 끊는 방법도 있습니다.',
     "mariadb -e \"KILL USER 'batch'@'localhost'\"\nmariadb -e \"SELECT id, user, info FROM information_schema.processlist\"",
     base() + "; " + SLEEPERS,
     [chk('batch 의 세션이 모두 끊겼다', '[ "$(mariadb -N -e "SELECT COUNT(*) FROM information_schema.processlist WHERE user=\'batch\'")" = 0 ]'),
      chk('관리자의 긴 작업은 살아 있다', '[ "$(mariadb -N -e "SELECT COUNT(*) FROM information_schema.processlist WHERE user=\'root\' AND command=\'Query\' AND info=\'SELECT SLEEP(300)\'")" = 1 ]'),
      chk('batch 계정은 그대로 접속된다', f'mariadb {BP} -e "select 1" >/dev/null 2>&1')])
# 9
b.choice('read_only=1 인데도 어떤 계정은 쓰기가 된다',
         '점검 창을 열려고 `SET GLOBAL read_only=1` 을 했습니다. 앱 계정의 INSERT 는 막혔는데, 관리자 계정으로는 같은 서버에 여전히 INSERT 가 됩니다. 그 이유로 알맞은 것은?',
         '이 설정이 모든 계정에 똑같이 적용되는지 생각해 보세요.',
         ['SUPER 같은 강한 관리 권한이 있는 계정은 제한을 받지 않아서다',
          'read_only 는 로그인한 시각이 가장 오래된 세션에만 적용되기 때문이다',
          'root 처럼 이름이 짧은 계정은 서버가 쓰기 작업을 따로 기록하지 않아서다',
          '값을 바꾼 세션이 열려 있는 동안만 다른 세션이 막히기 때문이다'], 0,
         'read_only 는 SUPER(10.5 부터는 READ_ONLY ADMIN 포함) 같은 관리 권한이 없는 계정의 쓰기를 막습니다. 그래서 점검 창에서 관리자는 계속 일할 수 있고, 반대로 앱 계정에 강한 권한을 주면 read_only 가 무력해집니다. 설정은 서버 전체(GLOBAL)에 적용되고 세션 수명과는 관계없습니다.')
# 10
b.fill('이 쿼리 하나에만 실행 시간 상한 걸기',
       '서버 전체 설정은 그대로 두고, 지금 돌리려는 **이 SELECT 한 문장에만** 실행 시간 상한 2초를 거는 명령을 완성하세요.',
       '변수 값을 문장 하나에만 잠깐 바꿔서 실행하는 구문이 있습니다.',
       "SET {0} max_statement_time = 2 FOR SELECT COUNT(*) FROM big_log;", ['STATEMENT', 'GLOBAL', 'SESSION', 'QUERY', 'LOCAL'], [0],
       '`SET STATEMENT 변수=값 FOR 문장` 은 그 문장 하나를 실행하는 동안만 변수를 바꿉니다. `SET GLOBAL` 은 앞으로 열리는 모든 세션에, `SET SESSION`(`LOCAL` 도 같은 뜻) 은 지금 세션의 이후 모든 쿼리에 적용되어 범위가 다릅니다. `SET QUERY` 라는 구문은 없습니다.')
# 11
b.order('설정을 바꾸고 영구히 남기는 순서', '운영 중인 서버의 `max_connections` 를 올리는 작업입니다. 먼저 지금 값을 알아보고, 재시작 없이 적용해 효과를 보고, 재시작해도 남게 설정 파일에 적은 뒤, 마지막으로 재시작했을 때도 같은 값인지 확인하는 순서로 놓으세요.', '파일에 적는 것은 바로 적용되지 않습니다.',
        ['설정 파일의 서버 그룹에 같은 값을 적는다', '서버를 다시 시작한 뒤 값이 유지되는지 확인한다', '`SHOW VARIABLES` 로 현재 값을 확인한다', '`SET GLOBAL` 로 재시작 없이 새 값을 적용한다'], [2, 3, 0, 1],
        '현재 값 확인 → SET GLOBAL 로 즉시 적용 → 설정 파일에 기록 → 재시작 뒤 확인 순서입니다. SET GLOBAL 만 하면 재시작에 사라지고, 파일만 고치면 다시 시작하기 전까지 반영되지 않습니다. 마지막에 재시작 뒤 값을 확인해야 파일에 오타가 없다는 것을 알 수 있습니다.')

if __name__ == '__main__':
    preview(b)
