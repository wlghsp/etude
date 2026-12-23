import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 742: MariaDB 백업·복구 실습 (단원 74 "백업·복구와 복제" 의 첫 실습 짝). 단원 퀴즈: 59·91·109·414·415·508·514·562·634. 복제는 퀴즈로만 두고(562·564 에서 이미 두 서버 실습을 했다) 여기서는 한 서버로 할 수 있는 백업·복구만 다룬다.
# 비교한 세트(데이터베이스 분야 터미널·퀴즈 전체, 형제 세트 set64x~set737 제목·퀴즈):
#  - 109(shop 덤프 뜨기·gzip 파이프·삭제된 DB 복원·전체 덤프에서 표 하나(sed)·새 DB 에 복원해 행 수 검증), 91(복제 필드 뽑기·dump 에서 복제 위치 찾기)
#  - 508(binlog 켜기·위치 읽기·사람이 읽게 열기·실수 직전 위치·풀 백업 위치·위치/시각으로 '실수 직전까지' 재생·binlog 가 둘로 나뉜 경우), 513(PURGE), 514(DROP 한 표 하나 되살리기·복제 상태 읽기·1062/1032)
#  - 562·564(두 서버 복제 구성·고장·승격), 665(--where 부분 덤프·계정별 접속 제한), 707(계정 이전 SQL·구조만 덤프·온전한 백업 고르기·일반 로그), 727(DEFINER 없는 복원·max_allowed_packet 복원)
#  - 634(퀴즈: 물리 백업 mariadb-backup — 이 이미지에는 도구가 없어 실습 불가), 403(binlog 형식 퀴즈), 524·507(계정·권한 일반)
#  - 648·649·718(리눅스 분야의 pipefail: 쉘 스크립트 문법 문제. 여기 7번은 "마지막 정상 백업을 지키는" DB 백업 스크립트 문제이고 dash 에는 pipefail 이 없다)
# 이 세트의 새 각도:
#  1 백업 전용 계정의 최소 권한: ALL 권한 계정을 덤프에 필요한 만큼만(오류 없이 끝나도 프로시저·함수가 조용히 빠지는 함정) (524/507 은 일반 권한, 백업 계정은 어디에도 없음)
#  2 로그 표는 구조만 담고 나머지는 데이터까지: 한 파일에 --ignore-table 과 --no-data 를 섞는다 (665 는 --where, 707 은 전체 구조만)
#  3 --databases 로 뜬 전체 덤프에서 DB 하나만 복원: 다른 DB 의 새 변경은 보존, 지워진 DB 는 미리 만들어야 하는 클라이언트 옵션의 함정 (109 는 표 하나를 sed 로 오려 내기)
#  4 지운 행 중 일부만 되살리기: 백업 뒤의 수정·신규·정상 삭제는 지키고 조건에 맞는 행만 (514 는 DROP 된 표 통째 복원)
#  5 문제의 한 문장만 건너뛰고 binlog 재생: 실수 '이후'의 정상 변경까지 살린다 (508 은 실수 직전에서 멈춘다)
#  6 백업이 없을 때 ROW binlog 의 변경 전 값으로 UPDATE 실수 되돌리기: -vv 로 읽고 바뀐 열만 되돌린다 (508 은 문장 형식 binlog 를 읽을 뿐)
#  7 (648 의 pipefail 과 비교: 648 은 쉘 문법, 여기는 마지막 정상 백업 보존) 야간 백업 스크립트가 실패한 밤에도 마지막 정상 백업을 지키기: 파이프의 종료 코드·반쯤 쓴 파일 (707 은 이미 망가진 파일을 고르는 문제)
#  8 명령줄에 비밀번호가 보이는 백업 스크립트 고치기: 옵션 파일과 파일 권한 (524 객관식이 개념을 다룸, 스크립트를 고치는 실습은 처음)
# 객관식(binlog_row_image=MINIMAL 이면 어떤 복구가 어려워지나), 빈칸(덤프가 끝까지 쓰였는지 보여 주는 마지막 줄), 순서(문제 트랜잭션만 건너뛰는 복구 순서)

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

STOP = "mariadb-admin shutdown >/dev/null 2>&1; for i in $(seq 1 30); do mariadb-admin ping >/dev/null 2>&1 || break; sleep 0.5; done"
def BINUP(extra=''):
    return STOP + "; printf '[mysqld]\\nlog_bin=/var/lib/mysql/mysql-bin\\nserver_id=1\\n" + extra + "' > /etc/mysql/mariadb.conf.d/99-binlog.cnf; " + DBUP
DIRS = "rm -rf /srv/backup; mkdir -p /srv/backup"
def sqlrun(sql):
    """긴 SQL 을 파일로 풀어 한 번에 실행하고 지운다 (셸 따옴표가 겹치지 않게)"""
    return put('/srv/.lab_setup.sql', sql) + "; mariadb < /srv/.lab_setup.sql; rm -f /srv/.lab_setup.sql"
def sqlv(r): return '(' + ','.join('NULL' if v is None else (str(v) if isinstance(v, int) else "'" + v + "'") for v in r) + ')'
def ins(t, rows, cols=''): return f"INSERT INTO {t} {cols} VALUES " + ','.join(sqlv(r) for r in rows) + ";"
def eqrows(label, db_table, expr, expected, where='1', order='id'):
    """표(의 일부 행)의 내용을 한 줄 문자열로 만들어 기대값과 견준다"""
    return chk(label, f"[ \"$(mariadb -N -e \"SELECT GROUP_CONCAT({expr} ORDER BY {order} SEPARATOR ';') FROM {db_table} WHERE {where}\" 2>/dev/null)\" = '{expected}' ]")

b = SetBuilder(742, 'MariaDB 백업·복구 실습 1: 최소 권한 백업 계정, 구조만 담은 로그 표, DB 하나만 복원, 일부 행만 복원, 문제 문장만 건너뛰기, 변경 전 값 찾기, 실패한 밤의 백업, 숨긴 비밀번호',
               '백업은 뜨는 것보다 되살릴 때가 더 중요합니다. 덤프에 필요한 권한만 가진 백업 계정을 만들고, 로그 표는 구조만 담은 한 파일 백업을 뜨고, 여러 DB 가 든 덤프에서 DB 하나만 되살리고, 지워진 행 중 일부만 되살리면서 그 뒤의 정상 변경은 지킵니다. 또 binlog 에서 문제의 문장 하나만 건너뛰며 재생하고, 백업이 없을 때 변경 전 값을 binlog 에서 찾아 되돌리고, 백업 스크립트가 실패한 밤에도 마지막 정상 백업을 지키게 고치고, 명령줄에 보이던 비밀번호를 숨깁니다.',
               'linux-db', '데이터베이스', 74, 90, '💾',
               [{"title": "mariadb-dump", "url": "https://mariadb.com/kb/en/mariadb-dump/"}, {"title": "mariadb-binlog", "url": "https://mariadb.com/kb/en/mariadb-binlog/"},
                {"title": "GRANT", "url": "https://mariadb.com/kb/en/grant/"}, {"title": "옵션 파일", "url": "https://mariadb.com/kb/en/configuring-mariadb-with-option-files/"}], 742)

# ---------------------------------------------------------------- 1 최소 권한 백업 계정
T1_SQL = ("DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop; "
          "CREATE TABLE customers (id INT PRIMARY KEY, name VARCHAR(30) NOT NULL) ENGINE=InnoDB; "
          "CREATE TABLE orders (id INT PRIMARY KEY, cid INT NOT NULL, amt INT NOT NULL) ENGINE=InnoDB; "
          "CREATE TABLE audit (id INT AUTO_INCREMENT PRIMARY KEY, msg VARCHAR(30)) ENGINE=InnoDB; "
          + ins('customers', [(1, 'kim'), (2, 'lee'), (3, 'park')]) + ins('orders', [(1, 1, 100), (2, 2, 200), (3, 2, 300), (4, 3, 50)]) +
          " CREATE VIEW v_big AS SELECT * FROM orders WHERE amt > 150;\n"
          "DELIMITER ;;\n"
          "CREATE PROCEDURE p_total() BEGIN SELECT SUM(amt) FROM orders; END;;\n"
          "CREATE FUNCTION f_dbl(x INT) RETURNS INT DETERMINISTIC RETURN x * 2;;\n"
          "CREATE TRIGGER trg_orders_ai AFTER INSERT ON orders FOR EACH ROW INSERT INTO audit (msg) VALUES ('new');;\n"
          "CREATE EVENT ev_purge ON SCHEDULE EVERY 1 DAY DO DELETE FROM audit WHERE id < 0;;\n"
          "DELIMITER ;\n"
          "DROP USER IF EXISTS 'nightly'@'localhost'; CREATE USER 'nightly'@'localhost' IDENTIFIED BY 'Nt-4821'; GRANT ALL PRIVILEGES ON *.* TO 'nightly'@'localhost' WITH GRANT OPTION;")
N1 = "mariadb -unightly -pNt-4821"
T1_ATTEMPTS = ["INSERT INTO shop.orders VALUES (9990,1,1)", "UPDATE shop.orders SET amt=amt WHERE id=-1", "DELETE FROM shop.orders WHERE id=-1",
               "CREATE TABLE shop.zz_t (a INT)", "DROP TABLE IF EXISTS shop.zz_none", "CREATE DATABASE zz_db", "GRANT SELECT ON shop.* TO 'nightly'@'localhost'",
               "CREATE USER 'zz_u'@'localhost'", "SET GLOBAL max_connections=@@global.max_connections", "SELECT 1 INTO OUTFILE '/tmp/.c_out.txt'"]
T1_LOOP = "for s in " + ' '.join('"' + s + '"' for s in T1_ATTEMPTS) + f"; do {N1} -e \"$s\" >/dev/null 2>&1 && f=$((f+1)); done"
PRIVCHK = '[ "$(mariadb -N -e "' + "SELECT COUNT(*) FROM (SELECT privilege_type p, is_grantable g FROM information_schema.user_privileges WHERE grantee LIKE '%nightly%' UNION ALL SELECT privilege_type, is_grantable FROM information_schema.schema_privileges WHERE grantee LIKE '%nightly%' UNION ALL SELECT privilege_type, is_grantable FROM information_schema.table_privileges WHERE grantee LIKE '%nightly%' UNION ALL SELECT privilege_type, is_grantable FROM information_schema.column_privileges WHERE grantee LIKE '%nightly%') t WHERE p NOT IN ('USAGE','SELECT','SHOW VIEW','TRIGGER','EVENT','LOCK TABLES','RELOAD') OR g='YES'" + '")" = 0 ]'
b.nt('백업 전용 계정에는 필요한 권한만',
     '야간 백업 스크립트가 `nightly`@`localhost` 계정(비밀번호 `Nt-4821`)으로 `shop` 데이터베이스를 `mariadb-dump --single-transaction --routines --events shop` 으로 덤프합니다. 그런데 이 계정이 지금은 **모든 권한(권한 부여 포함)** 을 갖고 있어서, 스크립트나 비밀번호가 새면 데이터를 바꾸거나 지우는 것까지 할 수 있습니다.\n\n'
     '**덤프에 꼭 필요한 권한만** 남기세요. 이 계정으로 덤프를 떴을 때 **표 데이터뿐 아니라 뷰·저장 프로시저·함수·트리거·이벤트까지 빠짐없이** 파일에 들어 있어야 하고, 반대로 데이터를 넣거나 고치거나 지우고, 표를 만들거나 없애고, 권한을 주는 일은 이 계정으로 할 수 없어야 합니다. 덤프에 쓰이지 않는 권한(실행·프로세스 보기·구조 변경 등)도 남기지 마세요. 계정은 같은 이름·같은 비밀번호로 남겨 두세요. (`shop` 에만 주든 전체 읽기 `SELECT ON *.*` 로 주든 상관없습니다.)',
     '프로시저·함수의 정의가 서버 안 어디에 저장되는지 생각해 보세요. 덤프 명령이 끝났다고 믿지 말고, 이 계정으로 뜬 덤프 파일 안에 루틴이 정말 들어 있는지 직접 확인하세요.',
     "mariadb -e \"REVOKE ALL PRIVILEGES, GRANT OPTION FROM 'nightly'@'localhost'\"\n"
     "mariadb -e \"GRANT SELECT, SHOW VIEW, TRIGGER, EVENT ON shop.* TO 'nightly'@'localhost'\"\n"
     "mariadb -e \"GRANT SELECT ON mysql.proc TO 'nightly'@'localhost'\"\n"
     "mariadb-dump -unightly -pNt-4821 --single-transaction --routines --events shop > /srv/t.sql; grep -c 'PROCEDURE' /srv/t.sql; rm -f /srv/t.sql\n\n"
     "# shop.* 에 SELECT, SHOW VIEW, TRIGGER, EVENT 만 주면 덤프는 경고도 없이 종료 코드 0 으로 끝나는데 프로시저·함수가 조용히 빠진다. 여기에 EXECUTE 를 더하면 이번에는 'insufficient privileges to SHOW CREATE FUNCTION' 오류가 나고 종료 코드가 2 가 된다. 루틴 정의는 mysql.proc 에 있어서 그 표의 SELECT 가 필요하다. 전체 SELECT(*.*) 를 줘도 되지만 쓰기·관리 권한은 하나도 없어야 한다",
     DBUP + "; " + sqlrun(T1_SQL) + "; " + CLEAN,
     [chk('같은 비밀번호로 접속된다', f"{N1} -e 'select 1' >/dev/null 2>&1"),
      chk('덤프가 경고 없이 끝나고 표·뷰·프로시저·함수·트리거·이벤트가 모두 들어 있다',
          "rm -f /tmp/.c_d.sql /tmp/.c_e.txt; mariadb-dump -unightly -pNt-4821 --single-transaction --routines --events shop > /tmp/.c_d.sql 2>/tmp/.c_e.txt; r=$?; "
          "if [ $r = 0 ] && ! grep -qi 'insufficient' /tmp/.c_e.txt && grep -q 'INSERT INTO `orders`' /tmp/.c_d.sql && grep -q 'PROCEDURE `p_total`' /tmp/.c_d.sql && grep -q 'FUNCTION `f_dbl`' /tmp/.c_d.sql "
          "&& grep -q 'trg_orders_ai' /tmp/.c_d.sql && grep -q 'EVENT `ev_purge`' /tmp/.c_d.sql && grep -q 'VIEW `v_big`' /tmp/.c_d.sql; then r=0; else r=1; fi; rm -f /tmp/.c_d.sql /tmp/.c_e.txt; [ $r = 0 ]"),
      chk('읽기 외의 권한이 하나도 남아 있지 않다', PRIVCHK),
      chk('이 계정으로는 데이터·구조·권한을 바꿀 수 없다',
          "f=0; " + T1_LOOP + "; mariadb -e \"DELETE FROM shop.orders WHERE id=9990; DROP TABLE IF EXISTS shop.zz_t; DROP DATABASE IF EXISTS zz_db; DROP USER IF EXISTS 'zz_u'@'localhost'\"; rm -f /tmp/.c_out.txt; [ $f = 0 ]")])

# ---------------------------------------------------------------- 2 로그 표는 구조만
T2_SQL = ("DROP DATABASE IF EXISTS shop; CREATE DATABASE shop CHARACTER SET utf8mb4; USE shop; "
          "CREATE TABLE customers (id INT PRIMARY KEY, name VARCHAR(30) NOT NULL, grade CHAR(1)) ENGINE=InnoDB; "
          "CREATE TABLE orders (id INT PRIMARY KEY, cid INT NOT NULL, amt INT NOT NULL, note VARCHAR(40)) ENGINE=InnoDB; "
          "CREATE TABLE access_log (id INT AUTO_INCREMENT PRIMARY KEY, at DATETIME NOT NULL, path VARCHAR(100) NOT NULL, ip VARCHAR(20), KEY k_at (at)) ENGINE=InnoDB; "
          + ins('customers', [(1, 'kim', 'A'), (2, 'lee', 'B'), (3, 'park', 'A'), (4, 'choi', 'C'), (5, '한글', 'B')]) +
          ins('orders', [(i, 1 + i % 5, 100 * i, 'n' + str(i)) for i in range(1, 13)]) +
          " SET SESSION max_recursive_iterations = 10000; INSERT INTO access_log (at, path, ip) WITH RECURSIVE s(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM s WHERE n < 3000) "
          "SELECT TIMESTAMP('2026-11-01 00:00:00') + INTERVAL n MINUTE, CONCAT('/page/', n, '/detail/with/a/rather/long/path/for/padding'), '192.0.2.10' FROM s;")
# 백업 파일을 임시 DB(chk_r2)에 풀어 본다. 다른 DB 를 건드리는 USE 가 있으면 풀지 않는다. 각 체크가 스스로 풀고 지운다
RESTORE2 = ("mariadb -e 'DROP DATABASE IF EXISTS chk_r2'; ok=1; [ -s /srv/backup/shop.sql ] || ok=0; "
            "if [ $ok = 1 ] && grep -E '^USE ' /srv/backup/shop.sql | grep -qv '^USE `shop`;'; then ok=0; fi; "
            "if [ $ok = 1 ]; then mariadb -e 'CREATE DATABASE chk_r2 CHARACTER SET utf8mb4' && sed -e 's/^USE `shop`;/USE `chk_r2`;/' -e '/^CREATE DATABASE/d' -e '/^\\/\\*!40000 DROP DATABASE/d' -e '/^DROP DATABASE/d' /srv/backup/shop.sql | mariadb chk_r2 2>/dev/null; fi; ")
COLS2 = lambda s: f"SELECT GROUP_CONCAT(column_name, column_type ORDER BY ordinal_position) FROM information_schema.columns WHERE table_schema='{s}' AND table_name='access_log'"
b.nt('접속 기록 표는 구조만, 나머지는 데이터까지: 한 파일 백업',
     '`shop` 데이터베이스에는 `customers`, `orders`, 그리고 매일 수십만 줄이 쌓이는 `access_log`(접속 기록) 표가 있습니다. 접속 기록은 백업에 넣을 필요가 없지만, **복원했을 때 표 자체(열과 인덱스)는 있어야** 앱이 에러 없이 뜹니다.\n\n'
     '`customers` 와 `orders` 는 **데이터까지**, `access_log` 는 **구조만** 담은 백업을 **한 파일 `/srv/backup/shop.sql`** 에 만드세요. 이 파일을 다른 DB 에 풀면 `access_log` 는 빈 표로 만들어지고 나머지는 운영과 같아야 합니다. (파일 하나에 이어 붙여도 됩니다)',
     '표 하나를 덤프에서 빼는 옵션과, 데이터 없이 구조만 뜨는 옵션이 따로 있습니다. 한 번에 안 되면 두 번 뜨는 방법을 생각해 보세요. 두 번째 결과를 첫 번째 파일에 이어 붙이려면 리다이렉트 기호가 하나 다릅니다.',
     "mariadb-dump --single-transaction --ignore-table=shop.access_log shop > /srv/backup/shop.sql\n"
     "mariadb-dump --single-transaction --no-data shop access_log >> /srv/backup/shop.sql\n"
     "grep -c 'INSERT INTO `access_log`' /srv/backup/shop.sql   # 0\n\n"
     "# --ignore-table 은 그 표의 구조와 데이터를 모두 뺀다. 구조는 --no-data 로 따로 떠서 >> 로 이어 붙인다 (> 로 쓰면 첫 번째 결과가 사라진다)",
     DBUP + "; " + DIRS + "; " + sqlrun(T2_SQL) + "; " + CLEAN,
     [chk('백업 파일이 있고 다른 DB 를 건드리는 문장이 없다', "[ -s /srv/backup/shop.sql ] && ! { grep -E '^USE ' /srv/backup/shop.sql | grep -qv '^USE `shop`;'; }"),
      chk('복원하면 고객·주문 표가 운영과 똑같다',
          RESTORE2 + "mariadb -N -e 'CHECKSUM TABLE shop.customers, shop.orders, chk_r2.customers, chk_r2.orders' > /tmp/.c_sum.txt 2>/dev/null; "
          "a=$(grep 'shop\\.' /tmp/.c_sum.txt | cut -f2 | tr '\\n' ' '); c=$(grep 'chk_r2\\.' /tmp/.c_sum.txt | cut -f2 | tr '\\n' ' '); rm -f /tmp/.c_sum.txt; mariadb -e 'DROP DATABASE IF EXISTS chk_r2'; [ -n \"$a\" ] && [ \"$a\" = \"$c\" ]"),
      chk('복원하면 접속 기록 표는 열과 인덱스만 있고 비어 있다',
          RESTORE2 + "[ \"$(mariadb -N -e 'SELECT COUNT(*) FROM chk_r2.access_log' 2>/dev/null)\" = 0 ] && "
          f"[ \"$(mariadb -N -e \"{COLS2('shop')}\")\" = \"$(mariadb -N -e \"{COLS2('chk_r2')}\")\" ] && "
          "[ \"$(mariadb -N -e \"SELECT COUNT(*) FROM information_schema.statistics WHERE table_schema='chk_r2' AND table_name='access_log' AND index_name='k_at'\")\" = 1 ]; r=$?; mariadb -e 'DROP DATABASE IF EXISTS chk_r2'; [ $r = 0 ]"),
      chk('운영 DB 의 접속 기록은 그대로다', "[ \"$(mariadb -N -e 'SELECT COUNT(*) FROM shop.access_log')\" = 3000 ]")])

# ---------------------------------------------------------------- 3 DB 하나만 복원
T3_SQL = ("DROP DATABASE IF EXISTS crm; DROP DATABASE IF EXISTS hr; DROP DATABASE IF EXISTS wiki; CREATE DATABASE crm; CREATE DATABASE hr; CREATE DATABASE wiki; "
          "CREATE TABLE crm.customers (id INT PRIMARY KEY, name VARCHAR(20) NOT NULL) ENGINE=InnoDB; CREATE TABLE crm.tickets (id INT PRIMARY KEY, cid INT NOT NULL, title VARCHAR(30)) ENGINE=InnoDB; "
          "CREATE TABLE hr.employees (id INT PRIMARY KEY, name VARCHAR(20) NOT NULL, salary INT NOT NULL) ENGINE=InnoDB; CREATE TABLE wiki.pages (id INT PRIMARY KEY, title VARCHAR(30)) ENGINE=InnoDB; "
          + ins('crm.customers', [(1, 'kim'), (2, 'lee'), (3, 'park'), (4, 'choi'), (5, 'han'), (6, 'yoon')])
          + ins('crm.tickets', [(1, 1, 'login'), (2, 1, 'refund'), (3, 2, 'login'), (4, 3, 'invoice'), (5, 3, 'refund'), (6, 4, 'login'), (7, 5, 'invoice'), (8, 6, 'refund')])
          + ins('hr.employees', [(1, 'ann', 4000), (2, 'bob', 4500), (3, 'cat', 5000), (4, 'dan', 5200)]) + ins('wiki.pages', [(1, 'home'), (2, 'setup'), (3, 'faq'), (4, 'tips')]))
T3_AFTER = ("UPDATE hr.employees SET salary = 4800 WHERE id = 2; INSERT INTO hr.employees VALUES (5, 'eve', 4100); DELETE FROM wiki.pages WHERE id = 1; INSERT INTO wiki.pages VALUES (5, 'news'); DROP DATABASE crm;")
b.nt('여러 DB 가 든 덤프에서 `crm` 하나만 되살리기',
     '어젯밤 백업 `/srv/backup/all_nightly.sql` 은 `mariadb-dump --databases crm hr wiki` 로 세 데이터베이스를 한 파일에 뜬 것입니다. 오늘 아침 누군가 **`crm` 데이터베이스를 통째로 삭제**했습니다. 그런데 어젯밤 이후 `hr` 와 `wiki` 에는 **새로 쓴 변경**(직원 추가·급여 수정, 문서 삭제·추가)이 이미 쌓여 있어서, 덤프를 통째로 다시 풀면 그 변경이 사라집니다.\n\n'
     '`crm` 의 표들을 **백업 시점의 내용**으로 되살리되, `hr` 와 `wiki` 의 현재 상태는 **그대로** 두세요.',
     '덤프 안에서 데이터베이스마다 `USE` 로 시작하는 구간이 나뉩니다. mariadb 클라이언트에는 한 데이터베이스의 문장만 실행하게 하는 옵션이 있는데, 그 데이터베이스가 지금 존재해야 시작할 수 있다는 점에 주의하세요. 파일을 구간별로 오려 쓰는 방법도 있습니다.',
     "mariadb -e 'CREATE DATABASE crm'\nmariadb --one-database crm < /srv/backup/all_nightly.sql\nmariadb -N -e 'SELECT COUNT(*) FROM crm.customers'\n\n"
     "# --one-database 는 USE 로 그 DB 를 고른 구간의 문장만 실행한다. 그 DB 가 없으면 시작부터 Unknown database 로 실패해서 먼저 만들어 둬야 한다. sed -n '/^-- Current Database: `crm`/,/^-- Current Database: `hr`/p' 로 구간을 오려 파이프로 넣어도 같다",
     DBUP + "; " + DIRS + "; " + sqlrun(T3_SQL) + "; mariadb-dump --databases crm hr wiki > /srv/backup/all_nightly.sql; " + sqlrun(T3_AFTER) + "; " + CLEAN,
     [eqrows('crm 고객 표가 백업 시점 그대로다', 'crm.customers', "CONCAT(id,':',name)", '1:kim;2:lee;3:park;4:choi;5:han;6:yoon'),
      eqrows('crm 문의 표도 백업 시점 그대로다', 'crm.tickets', "CONCAT(id,':',cid,':',title)", '1:1:login;2:1:refund;3:2:login;4:3:invoice;5:3:refund;6:4:login;7:5:invoice;8:6:refund'),
      eqrows('hr 의 현재 상태가 그대로다', 'hr.employees', "CONCAT(id,':',name,':',salary)", '1:ann:4000;2:bob:4800;3:cat:5000;4:dan:5200;5:eve:4100'),
      eqrows('wiki 의 현재 상태가 그대로다', 'wiki.pages', "CONCAT(id,':',title)", '2:setup;3:faq;4:tips;5:news')])

# ---------------------------------------------------------------- 4 일부 행만 되살리기
T4_SQL = ("DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop; "
          "CREATE TABLE customers (id INT PRIMARY KEY, name VARCHAR(20) NOT NULL, region VARCHAR(10) NOT NULL, tier VARCHAR(10) NOT NULL) ENGINE=InnoDB; "
          + ins('customers', [(1, 'kim', 'seoul', 'gold'), (2, 'lee', 'busan', 'silver'), (3, 'park', 'daegu', 'silver'), (4, 'choi', 'busan', 'gold'), (5, 'han', 'seoul', 'silver'),
                              (6, 'yoon', 'seoul', 'gold'), (7, 'lim', 'busan', 'silver'), (8, 'oh', 'daegu', 'gold'), (9, 'seo', 'busan', 'silver'), (10, 'baek', 'seoul', 'silver')]))
T4_AFTER = ("USE shop; UPDATE customers SET tier = 'gold' WHERE id IN (3, 9); INSERT INTO customers VALUES (11, 'jung', 'busan', 'silver'), (12, 'nam', 'seoul', 'gold'); "
            "DELETE FROM customers WHERE id = 5; DELETE FROM customers WHERE region = 'busan';")
b.nt('실수로 지운 부산 고객만 되살리기: 그 뒤의 변경은 지키면서',
     '`shop.customers` 에서 누군가 `DELETE FROM customers WHERE region = \'busan\'` 을 실행해 **부산 고객이 모두 사라졌습니다.** 어젯밤 백업 `/srv/backup/shop_nightly.sql` 이 있습니다.\n\n'
     '그런데 어젯밤 이후에도 정상적인 변경이 있었습니다. 일부 고객의 등급(`tier`)이 바뀌었고, 새 고객이 가입했고, **탈퇴한 고객 한 명이 지워졌습니다.** 백업을 통째로 덮어쓰면 이 정상 변경이 모두 사라지고 탈퇴한 고객이 되살아납니다.\n\n'
     '**백업에 있던 부산 고객만** 되살리세요. (백업 뒤에 가입한 부산 고객은 백업에 없으니 되살릴 수 없습니다. 되살린 행은 백업 시점의 값이어도 됩니다.) 부산이 아닌 고객은 지금 상태 그대로여야 합니다.',
     '운영 표에 바로 덤프를 풀면 안 됩니다. 백업을 다른 곳에 풀어 놓고 거기서 필요한 행만 골라 옮기는 방법을 생각해 보세요.',
     "mariadb -e 'CREATE DATABASE shop_old'\nmariadb shop_old < /srv/backup/shop_nightly.sql\n"
     "mariadb -e \"INSERT INTO shop.customers SELECT * FROM shop_old.customers WHERE region = 'busan'\"\nmariadb -e 'DROP DATABASE shop_old'\nmariadb -N -e 'SELECT * FROM shop.customers ORDER BY id'\n\n"
     "# 백업은 임시 DB 에 풀고, 조건에 맞는 행만 INSERT ... SELECT 로 옮긴다. 조건 없이 옮기면 탈퇴한 고객(5번)이 되살아나고, INSERT IGNORE 로 전부 옮겨도 마찬가지다",
     DBUP + "; " + DIRS + "; " + sqlrun(T4_SQL) + "; mariadb-dump --single-transaction shop > /srv/backup/shop_nightly.sql; " + sqlrun(T4_AFTER) + "; " + CLEAN,
     [eqrows('부산 고객이 백업에 있던 만큼 돌아왔다', 'shop.customers', "CONCAT(id,':',name,':',tier)", '2:lee:silver;4:choi:gold;7:lim:silver;9:seo:silver', "region='busan'"),
      eqrows('부산이 아닌 고객은 지금 상태 그대로다 (등급 변경·신규 가입·탈퇴 유지)', 'shop.customers', "CONCAT(id,':',name,':',tier)", '1:kim:gold;3:park:gold;6:yoon:gold;8:oh:gold;10:baek:silver;12:nam:gold', "region<>'busan'")])

# ---------------------------------------------------------------- 5 문제 문장만 건너뛰고 재생
T5_SQL1 = ("RESET MASTER; DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop; CREATE TABLE items (id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(30) NOT NULL, price INT NOT NULL, qty INT NOT NULL) ENGINE=InnoDB; "
           + ins('items', [(1, 'apple', 1000, 10), (2, 'pear', 2000, 20), (3, 'grape', 3000, 30), (4, 'peach', 4000, 40), (5, 'plum', 5000, 50)]))
T5_STEPS = ["INSERT INTO items VALUES (6,'melon',3500,15)", "UPDATE items SET price=1500 WHERE id=1", "UPDATE items SET qty=0", "INSERT INTO items VALUES (7,'kiwi',2500,8)",
            "UPDATE items SET qty=qty+5 WHERE id=2", "UPDATE items SET price=3600 WHERE id=6"]
T5_SETUP = (BINUP() + "; " + DIRS + "; " + sqlrun(T5_SQL1) + "; mariadb-dump --single-transaction --master-data=2 shop > /srv/backup/full.sql; " +
            "; ".join(f"mariadb shop -e \"{s}\"" for s in T5_STEPS) + "; " + CLEAN)
T5_EXPECT = '1:apple:1500:10;2:pear:2000:25;3:grape:3000:30;4:peach:4000:40;5:plum:5000:50;6:melon:3600:15;7:kiwi:2500:8'
b.nt('실수한 UPDATE 한 문장만 빼고 binlog 를 재생하기',
     '`shop.items` 에서 누군가 **WHERE 없는 `UPDATE items SET qty = 0`** 을 실행해 재고가 모두 0 이 됐습니다. 이 서버는 binlog 가 켜져 있고(파일 `/var/lib/mysql/mysql-bin.000001`), 풀 백업 `/srv/backup/full.sql` 은 `--master-data=2` 로 뜬 것입니다.\n\n'
     '그런데 이 실수 **뒤에도** 정상적인 변경(새 상품 추가, 재고 가산, 가격 수정)이 이어졌습니다. 실수 직전까지만 재생하면 그 뒤의 정상 변경을 잃습니다. **실수 한 문장만 빼고, 그 앞뒤의 모든 정상 변경은 반영된 상태**로 `shop.items` 를 되돌리세요.',
     '백업 파일 안에 binlog 재생을 시작할 위치가 적혀 있습니다. 문장마다 시작하는 위치가 binlog 출력에 보이니, 실수 문장이 어디서 시작해 어디서 끝나는지 찾아 보세요. 재생을 두 번에 나누면 됩니다. 복구 작업을 하는 동안에도 binlog 는 계속 쌓인다는 점을 기억하세요.',
     "F=/var/lib/mysql/mysql-bin.000001\n"
     "mariadb-binlog $F | grep -n 'qty=0\\|^# at\\|GTID [0-9]' | tail -30   # 눈으로 실수 문장의 위치 찾기\n"
     "START=$(grep -o 'MASTER_LOG_POS=[0-9]*' /srv/backup/full.sql | cut -d= -f2)\n"
     "mariadb-binlog $F > /srv/ev.txt\n"
     "# BAD: 실수 문장의 GTID 이벤트가 시작하는 위치, NEXT: 그 다음 GTID 이벤트가 시작하는 위치 (= 실수 문장이 끝나는 곳)\n"
     "set -- $(awk '/^# at /{p=$3} /GTID [0-9]/{if(f){if(!n)n=p}else g=p} /SET qty=0/{f=1} END{print g, n}' /srv/ev.txt)\n"
     "BAD=$1; NEXT=$2; rm -f /srv/ev.txt\n"
     "END=$(mariadb -N -e 'SHOW MASTER STATUS' | cut -f2)   # 복구 작업 자체도 binlog 에 쌓이므로, 시작하기 전의 끝 위치를 적어 둔다\n"
     "mariadb -e 'DROP DATABASE shop; CREATE DATABASE shop'\nmariadb shop < /srv/backup/full.sql\n"
     "mariadb-binlog --start-position=$START --stop-position=$BAD $F | mariadb\n"
     "mariadb-binlog --start-position=$NEXT --stop-position=$END $F | mariadb\n\n"
     "# 백업 → 백업 위치부터 실수 직전까지 → 실수 바로 다음부터 (복구 전의) 끝까지. 실수 문장은 두 구간 사이에 빠진다. 복구하려고 DROP·복원·재생하는 문장도 binlog 에 기록되기 때문에 '파일 끝까지' 재생하면 그것까지 다시 실행해 복구가 되돌려진다. 끝 위치는 '그 위치 직전까지' 재생하므로 실수의 시작 위치를 stop-position 으로, 실수의 끝(다음 이벤트의 시작)을 두 번째의 start-position 으로 쓴다",
     T5_SETUP,
     [eqrows('재고가 되살아나고 실수 뒤의 정상 변경도 반영됐다', 'shop.items', "CONCAT(id,':',name,':',price,':',qty)", T5_EXPECT)])

# ---------------------------------------------------------------- 6 ROW binlog 변경 전 값
T6_SQL = ("RESET MASTER; DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop; CREATE TABLE products (id INT PRIMARY KEY, name VARCHAR(20) NOT NULL, price INT NOT NULL, stock INT NOT NULL) ENGINE=InnoDB; "
          + ins('products', [(1, 'pen', 1000, 50), (2, 'note', 2500, 30), (3, 'bag', 30000, 5), (4, 'cup', 4000, 12), (5, 'clip', 300, 200)]))
T6_STEPS = ["UPDATE products SET price=1200 WHERE id=1", "UPDATE products SET price=3200 WHERE id=4", "UPDATE products SET price=0 WHERE stock>=10",
            "UPDATE products SET stock=stock-3 WHERE id=2", "UPDATE products SET stock=stock-20 WHERE id=5"]
T6_SETUP = (BINUP('binlog_format=ROW\\n') + "; " + sqlrun(T6_SQL) + "; " + "; ".join(f"mariadb shop -e \"{s}\"" for s in T6_STEPS) + "; " + CLEAN)
b.nt('백업이 없을 때: binlog 에서 바뀌기 전 가격 찾아 되돌리기',
     '`shop.products` 에서 누군가 `UPDATE products SET price = 0 WHERE stock >= 10` 을 실행해 **재고가 10 이상인 상품의 가격이 모두 0** 이 됐습니다. 원래 가격이 얼마였는지 아는 사람이 없고, **백업도 없습니다.** 다행히 서버의 binlog(`/var/lib/mysql/mysql-bin.000001`)는 행 단위(ROW) 형식으로 켜져 있습니다.\n\n'
     '이 실수 뒤에도 일부 상품의 **재고는 정상적으로 바뀌었습니다.** 그 재고 변경은 지키면서, 가격이 0 이 된 상품들의 **가격만 실수 직전 값으로** 되돌리세요. (실수 전에도 가격이 한 번씩 바뀐 상품이 있으니, 맨 처음 값이 아니라 **실수 직전 값**이어야 합니다.)',
     '옵션 없이 `mariadb-binlog` 로 열면 행 변경은 알아보기 힘든 base64 덩어리로 나옵니다. 행의 변경 전·후 값을 글자로 풀어 보여 주는 옵션을 찾아 보세요. 출력에서 열은 이름이 아니라 순번(@1, @2…)으로 나옵니다.',
     "mariadb-binlog -vv --base64-output=decode-rows /var/lib/mysql/mysql-bin.000001 | grep -A40 'price=0' | head -70\n"
     "# WHERE 아래가 변경 전 행, SET 아래가 변경 후 행. 열 순서는 id, name, price, stock → @3 이 가격. 변경 전 가격: 1번 1200, 2번 2500, 4번 3200, 5번 300\n"
     "mariadb shop -e 'UPDATE products SET price=1200 WHERE id=1; UPDATE products SET price=2500 WHERE id=2; UPDATE products SET price=3200 WHERE id=4; UPDATE products SET price=300 WHERE id=5'\n\n"
     "# ROW 형식 binlog 는 UPDATE 마다 변경 전 행(WHERE)과 후 행(SET)을 모두 담는다. 그래서 백업 없이도 변경 전 값을 읽을 수 있다. 바뀐 열만 되돌려야 실수 뒤의 재고 변경이 유지된다",
     T6_SETUP,
     [eqrows('가격은 실수 직전 값이고 재고는 실수 뒤 변경까지 반영돼 있다', 'shop.products', "CONCAT(id,':',name,':',price,':',stock)", '1:pen:1200:50;2:note:2500:27;3:bag:30000:5;4:cup:3200:12;5:clip:300:180')])

# ---------------------------------------------------------------- 7 실패한 밤에도 마지막 정상 백업을 지키기
T7_SQL = ("DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop; CREATE TABLE customers (id INT PRIMARY KEY, name VARCHAR(20)) ENGINE=InnoDB; "
          "CREATE TABLE notes (id INT AUTO_INCREMENT PRIMARY KEY, token VARCHAR(40)) ENGINE=InnoDB; CREATE TABLE orders (id INT PRIMARY KEY, cid INT, amt INT) ENGINE=InnoDB; "
          + ins('customers', [(1, 'kim'), (2, 'lee')]) + ins('orders', [(1, 1, 100), (2, 2, 200), (3, 1, 300)]) +
          " DROP USER IF EXISTS 'bkp'@'localhost'; CREATE USER 'bkp'@'localhost' IDENTIFIED BY 'Bk-7391'; GRANT SELECT ON shop.* TO 'bkp'@'localhost';")
NIGHTLY = """#!/bin/sh
# 매일 밤 shop 을 백업한다. 마지막으로 성공한 백업은 항상 shop-latest.sql.gz 에 있어야 한다.
mariadb-dump -ubkp -pBk-7391 --single-transaction shop 2>/dev/null | gzip > /srv/backup/shop-latest.sql.gz
"""
T7_SETUP = DBUP + "; " + DIRS + "; " + sqlrun(T7_SQL) + "; " + put('/srv/backup/nightly.sh', NIGHTLY) + "; chmod 755 /srv/backup/nightly.sh; /srv/backup/nightly.sh; " + CLEAN
RST7 = "rst() { mariadb --no-defaults -e \"ALTER USER 'bkp'@'localhost' IDENTIFIED BY 'Bk-7391'; REVOKE ALL PRIVILEGES, GRANT OPTION FROM 'bkp'@'localhost'; GRANT SELECT ON shop.* TO 'bkp'@'localhost'\" >/dev/null 2>&1; }; rst; trap rst EXIT; "
BKPPW = "mariadb --no-defaults -e \"ALTER USER 'bkp'@'localhost' IDENTIFIED BY '{}'\""
b.nt('덤프가 실패한 밤에도 마지막 정상 백업을 지키기',
     '`/srv/backup/nightly.sh` 는 매일 밤 `shop` 을 덤프해 `/srv/backup/shop-latest.sql.gz` 로 압축해 두는 스크립트입니다(`cat` 으로 열어 보세요). 그런데 어느 날 DB 계정 비밀번호가 바뀌어 덤프가 접속에 실패했는데, 스크립트는 **성공(종료 코드 0)** 으로 끝났고 어제의 정상 백업이 **빈 압축 파일로 덮어써졌습니다.** 아침에 백업이 필요해서 열어 보고서야 알았습니다.\n\n'
     '스크립트를 고치세요. 접속 계정은 `bkp` 그대로 쓰고, 스크립트는 이 경로 그대로 **직접 실행**됩니다.\n'
     '- 덤프가 **끝까지 성공하면** `/srv/backup/shop-latest.sql.gz` 가 **최신 백업으로 바뀝니다.**\n'
     '- 덤프가 **접속에 실패하거나 도중에 끊기면** 스크립트는 **0 이 아닌 종료 코드**로 끝나고, `/srv/backup/shop-latest.sql.gz` 는 **직전의 정상 백업 그대로** 남아야 합니다.',
     '실패한 밤에 무엇이 어디에 남아야 하는지부터 정해 보세요. 이 서버의 `sh` 가 파이프의 종료 코드로 어느 명령의 것을 돌려주는지도 직접 확인해 보세요.',
     "cat > /srv/backup/nightly.sh <<'EOF'\n#!/bin/sh\nT=/srv/backup/shop-latest.sql.gz.tmp\nrm -f \"$T\" \"$T.sql\"\nif mariadb-dump -ubkp -pBk-7391 --single-transaction shop 2>/dev/null > \"$T.sql\" && gzip -c \"$T.sql\" > \"$T\" && mv \"$T\" /srv/backup/shop-latest.sql.gz; then\n  rm -f \"$T.sql\"\nelse\n  rm -f \"$T\" \"$T.sql\"\n  exit 1\nfi\nEOF\n"
     "/srv/backup/nightly.sh; echo rc=$?\n\n"
     "# 파이프(| gzip) 의 종료 코드는 마지막 명령(gzip) 것이라 덤프가 실패해도 0 이다. 임시 파일에 덤프가 성공한 것을 확인한 뒤에야 mv 로 최종 이름에 놓으면, 실패한 밤에는 어제 파일이 그대로 남고 종료 코드도 1 이 된다. bash 로 바꾸어 set -o pipefail 을 써도 되지만 임시 파일에 쓰고 mv 해야 반쯤 쓴 파일이 남지 않는다",
     T7_SETUP,
     [chk('덤프가 잘 되는 밤에는 새 백업으로 바뀌고 성공으로 끝난다',
          RST7 + "t=$(date +%s%N); mariadb --no-defaults shop -e \"INSERT INTO notes (token) VALUES ('$t')\"; timeout 8 /srv/backup/nightly.sh >/dev/null 2>&1; r=$?; "
          "mariadb --no-defaults shop -e \"DELETE FROM notes WHERE token='$t'\"; gzip -t /srv/backup/shop-latest.sql.gz 2>/dev/null && zcat /srv/backup/shop-latest.sql.gz | grep -q \"$t\" && zcat /srv/backup/shop-latest.sql.gz | grep -q 'Dump completed' && [ $r = 0 ]"),
      chk('접속에 실패한 밤에는 실패로 끝나고 직전 백업이 그대로다',
          RST7 + "m1=$(md5sum < /srv/backup/shop-latest.sql.gz); " + BKPPW.format('zz-broken') + "; timeout 8 /srv/backup/nightly.sh >/dev/null 2>&1; r=$?; " + BKPPW.format('Bk-7391') + "; "
          "m2=$(md5sum < /srv/backup/shop-latest.sql.gz); [ $r != 0 ] && [ \"$m1\" = \"$m2\" ] && gzip -t /srv/backup/shop-latest.sql.gz"),
      chk('도중에 끊긴 밤에도 실패로 끝나고 직전 백업이 그대로다',
          RST7 + "m1=$(md5sum < /srv/backup/shop-latest.sql.gz); mariadb --no-defaults -e \"REVOKE ALL PRIVILEGES, GRANT OPTION FROM 'bkp'@'localhost'; GRANT SELECT ON shop.customers TO 'bkp'@'localhost'; GRANT SELECT (id) ON shop.notes TO 'bkp'@'localhost'; GRANT SELECT ON shop.orders TO 'bkp'@'localhost'\"; timeout 8 /srv/backup/nightly.sh >/dev/null 2>&1; r=$?; "
          "mariadb --no-defaults -e \"REVOKE ALL PRIVILEGES, GRANT OPTION FROM 'bkp'@'localhost'; GRANT SELECT ON shop.* TO 'bkp'@'localhost'\"; m2=$(md5sum < /srv/backup/shop-latest.sql.gz); [ $r != 0 ] && [ \"$m1\" = \"$m2\" ] && gzip -t /srv/backup/shop-latest.sql.gz")])

# ---------------------------------------------------------------- 8 명령줄에 보이는 비밀번호
WEEKLY = """#!/bin/sh
# 매주 shop 을 덤프한다 (백업 전용 계정 bkp)
mariadb-dump -ubkp -pWk-5520 --single-transaction shop > /srv/backup/shop-weekly.sql
"""
WRAP = ("mkdir -p /usr/local/lib/.mdump; [ -x /usr/local/lib/.mdump/mariadb-dump ] || mv /usr/bin/mariadb-dump /usr/local/lib/.mdump/mariadb-dump; "
        + put('/usr/bin/mariadb-dump', "#!/bin/bash\numask 077\necho \"$@\" >> /var/tmp/.dumpargv.log\nexec -a mariadb-dump /usr/local/lib/.mdump/mariadb-dump \"$@\"\n") + "; chmod 755 /usr/bin/mariadb-dump; rm -f /var/tmp/.dumpargv.log")
T8_SQL = ("DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop; CREATE TABLE notes (id INT AUTO_INCREMENT PRIMARY KEY, token VARCHAR(40)) ENGINE=InnoDB; CREATE TABLE orders (id INT PRIMARY KEY, amt INT) ENGINE=InnoDB; "
          + ins('orders', [(1, 100), (2, 200)]) + " DROP USER IF EXISTS 'bkp'@'localhost'; CREATE USER 'bkp'@'localhost' IDENTIFIED BY 'Wk-5520'; GRANT SELECT, SHOW VIEW, TRIGGER ON shop.* TO 'bkp'@'localhost';")
T8_SETUP = DBUP + "; " + DIRS + "; " + sqlrun(T8_SQL) + "; " + put('/srv/backup/weekly.sh', WEEKLY) + "; chmod 755 /srv/backup/weekly.sh; rm -f /root/.my.cnf; " + WRAP + "; " + CLEAN
def t8_run():
    return ("gl() { mariadb --no-defaults -e 'SET GLOBAL general_log=OFF' >/dev/null 2>&1; rm -f /var/tmp/.c_gen.log /var/tmp/.dumpargv.log; }; gl; trap gl EXIT; "
            "t=$(date +%s%N); mariadb --no-defaults shop -e \"INSERT INTO notes (token) VALUES ('$t')\"; rm -f /srv/backup/shop-weekly.sql; "
            "mariadb --no-defaults -e \"SET GLOBAL general_log_file='/var/tmp/.c_gen.log'; SET GLOBAL general_log=ON\"; timeout 8 /srv/backup/weekly.sh >/dev/null 2>&1; r=$?; "
            "mariadb --no-defaults -e \"SET GLOBAL general_log=OFF\"; mariadb --no-defaults shop -e \"DELETE FROM notes WHERE token='$t'\"; ")
b.nt('명령줄에 비밀번호가 그대로 보이는 백업 스크립트',
     '`/srv/backup/weekly.sh` 는 매주 `shop` 을 백업 전용 계정 `bkp` 로 덤프합니다(`cat` 으로 열어 보세요). 그런데 비밀번호가 스크립트 안의 **명령줄에 그대로** 적혀 있어서, 스크립트를 공유하거나 버전 관리에 올리면 비밀번호가 함께 퍼지고, 실행 중에는 같은 서버의 다른 사용자가 `ps` 로도 볼 수 있습니다.\n\n'
     '스크립트를 고치세요. 접속 계정은 계속 `bkp` 이고 비밀번호도 그대로 써야 합니다(바꾸지 마세요). 고친 뒤에도 스크립트는 같은 경로로 실행되어 같은 덤프를 만들어야 합니다. 비밀번호가 **스크립트 안에도, 실행하는 명령의 인자에도** 나타나면 안 되고, 비밀번호가 적힌 파일이 있다면 **소유자만 읽을 수 있어야** 합니다. 비밀번호는 `Wk-5520` 입니다.',
     '클라이언트는 `-p` 로 받지 않아도 접속 정보를 읽어 오는 곳이 있습니다. 어디서, 어떤 형식으로 읽는지 `mariadb-dump --help` 첫머리의 안내를 보세요. 읽는 파일에 아무나 접근하면 소용이 없습니다.',
     "touch /root/.bkp.cnf; chmod 600 /root/.bkp.cnf\ncat > /root/.bkp.cnf <<'EOF'\n[client]\nuser=bkp\npassword=Wk-5520\nEOF\n"
     "cat > /srv/backup/weekly.sh <<'EOF'\n#!/bin/sh\n# 매주 shop 을 덤프한다 (접속 정보는 옵션 파일에서 읽는다)\nmariadb-dump --defaults-extra-file=/root/.bkp.cnf --single-transaction shop > /srv/backup/shop-weekly.sql\nEOF\n"
     "/srv/backup/weekly.sh; ls -l /root/.bkp.cnf; grep -c Wk-5520 /srv/backup/weekly.sh\n\n"
     "# 옵션 파일([client] 의 user, password)에 접속 정보를 두되, 비밀번호를 쓰기 전에 chmod 600 으로 먼저 막는다(umask 는 이미 있는 파일의 권한을 바꾸지 못한다). --defaults-extra-file 은 다른 옵션보다 앞에 와야 한다. ~/.my.cnf 에 두면 옵션 없이도 읽힌다. 스크립트·명령줄에는 비밀번호가 없다",
     T8_SETUP,
     [chk('스크립트에 비밀번호가 적혀 있지 않다', "! grep -q 'Wk-5520' /srv/backup/weekly.sh"),
      chk('스크립트를 실행하면 새 덤프가 만들어진다', t8_run() + "[ $r = 0 ] && grep -q \"$t\" /srv/backup/shop-weekly.sql && grep -q 'Dump completed' /srv/backup/shop-weekly.sql"),
      chk('덤프 명령의 인자에 비밀번호가 보이지 않고 계정은 bkp 로 접속한다',
          t8_run() + "[ -s /var/tmp/.dumpargv.log ] && ! grep -q 'Wk-5520' /var/tmp/.dumpargv.log && grep -Eq 'Connect.*bkp@' /var/tmp/.c_gen.log; r2=$?; [ $r2 = 0 ]"),
      chk('비밀번호가 적힌 파일은 소유자만 읽을 수 있다',
          "n=0; bad=0; for f in $(grep -rIl -s -F --exclude-dir=proc --exclude-dir=sys --exclude-dir=dev 'Wk-5520' / 2>/dev/null); do n=$((n+1)); m=$(stat -c %a \"$f\"); [ $((0$m & 077)) = 0 ] || bad=1; done; [ $n -ge 1 ] && [ $bad = 0 ]")])

# ---------------------------------------------------------------- 객관식·빈칸·순서
b.choice('binlog_row_image 를 MINIMAL 로 두면',
         '이 서버는 행 단위(ROW) binlog 를 쓰는데, 디스크를 아끼려고 `binlog_row_image` 를 기본값(FULL)에서 **MINIMAL** 로 바꿨습니다. 나중에 "UPDATE 실수로 바뀌기 전의 값을 binlog 에서 읽어 되돌리는" 복구를 하려 할 때 어떤 일이 생길까요?',
         '변경 전 행(WHERE 쪽)에 어떤 열이 남는지 떠올려 보세요.',
         ['변경 전 행에는 행을 찾는 키만 남아서, 바뀐 열의 옛 값이 없다',
          '변경 후 행이 통째로 사라져서, 새 값이 무엇이었는지 알 수 없다',
          'UPDATE 문은 binlog 에 남지 않아서, 변경 내역을 읽을 수 없다',
          '변경 전·후 행이 모두 압축되어서, 읽으려면 복호화 키가 필요하다'], 0,
         'FULL 은 변경 전·후 행의 모든 열을 기록하지만, MINIMAL 은 (기본 키가 있는 표라면) 변경 전 행에는 행을 식별하는 기본 키만, 변경 후 행에는 실제로 바뀐 열만 기록합니다. 그래서 binlog 로 "바뀌기 전 값"을 되찾을 수 없게 됩니다. (기본 키가 없는 표는 변경 전 열이 모두 남습니다.) 변경 후 행은 남고 UPDATE 도 기록되며, 압축이나 암호화와는 상관이 없습니다.')
b.fill('덤프가 끝까지 쓰였는지 보여 주는 마지막 줄',
       '밤사이 디스크가 가득 차서 어떤 덤프 파일이 중간에 끊겼는지 알고 싶습니다. `mariadb-dump` 는 파일을 끝까지 정상으로 썼을 때만 **마지막 줄에 주석으로 마무리 표시와 시각**을 남깁니다. 그 줄이 있는지 찾는 명령을 완성하세요.',
       '덤프가 정상으로 끝났을 때 마지막 줄에 남는 주석의 첫머리를 떠올려 보세요.',
       "tail -n 3 /srv/backup/shop.sql | grep -q 'Dump {0}'", ['completed', 'finished', 'done', 'ended', 'success'], [0],
       '정상으로 끝난 덤프의 마지막에는 `-- Dump completed on 2026-11-26  4:37:04` 같은 줄이 붙습니다. 중간에 끊기면 이 줄이 없으므로 `tail` 로 끝부분을 보고 확인할 수 있습니다. 다만 `--skip-comments` 로 뜬 덤프에는 이 줄이 처음부터 없으니 그 경우에는 쓸 수 없습니다.')
b.order('문제의 UPDATE 한 문장만 건너뛰는 복구 순서',
        '풀 백업(`--master-data=2`)과 binlog 가 있고, 실수한 UPDATE 뒤에도 정상 변경이 이어진 상황입니다. 실수 문장만 빼고 나머지를 모두 반영하려 합니다. 서비스가 멈춰 있는 시간을 줄이려고 **DB 를 비우는 일은 재생할 범위를 모두 정해 둔 뒤에** 합니다. 백업 복원이 끝나야 binlog 재생이 의미가 있고, 실수 이후 구간의 재생은 실수 이전 구간을 재생한 뒤에 하고, 결과 확인은 모든 재생이 끝난 뒤에 합니다. 알맞은 순서로 놓으세요.',
        '재생 범위를 정하는 데 필요한 것이 무엇인지, 그리고 결과를 확인하는 일이 언제 가능한지 나누어 보세요.',
        ['백업 파일과 binlog 에서 재생을 시작할 위치, 실수 문장의 시작·끝 위치, binlog 의 현재 끝 위치를 적어 둔다', '실수 문장의 끝 위치부터 처음 적어 둔 binlog 끝 위치까지 재생한다', 'DB 를 비우고 풀 백업을 복원한다', '백업 위치부터 실수 문장의 시작 위치 직전까지 재생한다', '표의 내용이 기대와 맞는지 확인한다'], [0, 2, 3, 1, 4],
        '위치를 먼저 알아내고 → DB 를 비우고 백업을 복원 → 백업 위치부터 실수 직전까지 재생 → 실수 다음 위치부터 끝까지 재생 → 결과 확인 순서입니다. 위치를 모르면 범위를 정할 수 없고, 복원 전에 재생하면 이미 있는 행과 부딪히며, 두 구간의 순서가 바뀌면 변경이 뒤집힌 순서로 적용되어 값이 달라집니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: '''# 시작 위치: 백업 파일 주석의 MASTER_LOG_POS 숫자
grep MASTER_LOG_POS /srv/backup/full.sql

# 실수 문장의 앞뒤를 본다. 위쪽 GTID 줄의 바로 위 '# at' 이 실수의 시작, 아래쪽 GTID 줄의 바로 위 '# at' 이 실수가 끝난 곳이다
mariadb-binlog /var/lib/mysql/mysql-bin.000001 | grep -B8 -A8 'SET qty=0'

# 복구 작업도 binlog 에 쌓이므로, 시작하기 전에 지금의 끝 위치(Position)를 봐 둔다
mariadb -e 'SHOW MASTER STATUS'

# 백업을 복원한다
mariadb -e 'DROP DATABASE shop; CREATE DATABASE shop'
mariadb shop < /srv/backup/full.sql

''' + EX + '''# 백업 위치부터 실수의 시작까지, 이어서 실수가 끝난 곳부터 처음에 본 끝 위치까지 재생한다
cd /var/lib/mysql
mariadb-binlog --start-position=1117 --stop-position=1479 mysql-bin.000001 | mariadb
mariadb-binlog --start-position=1641 --stop-position=2178 mysql-bin.000001 | mariadb
mariadb shop -e 'SELECT * FROM items'

# 실수 문장만 두 구간 사이에 빠진다. 끝 위치 없이 파일 끝까지 재생하면 방금 한 DROP 과 복원까지 다시 실행돼 복구가 되돌려진다''',
    7: '''# 원본은 파이프(|) 로 이어져 있어서, 덤프가 실패해도 마지막 명령 gzip 의 성공(0)이 스크립트의 결과가 된다
cat /srv/backup/nightly.sh

# 다른 이름으로 덤프하고, 실패하면 거기서 끝낸다. 압축까지 끝난 파일만 최종 이름으로 옮긴다
cat > /srv/backup/nightly.sh <<'EOF'
#!/bin/sh
mariadb-dump -ubkp -pBk-7391 --single-transaction shop > /srv/backup/new.sql || exit 1
gzip -f /srv/backup/new.sql || exit 1
mv /srv/backup/new.sql.gz /srv/backup/shop-latest.sql.gz
EOF

# 직접 돌려 보고 종료 코드와 압축 파일 내용을 확인한다
/srv/backup/nightly.sh; echo $?
zcat /srv/backup/shop-latest.sql.gz | tail -1

# '|| exit 1' 은 앞 명령이 실패하면 여기서 1 로 끝내라는 뜻이다. mv 까지 가지 못한 밤에는 어제 파일이 그대로 남는다. bash 로 바꾸고 set -o pipefail 을 써도 종료 코드는 잡히지만, 최종 파일에 바로 쓰면 반쯤 쓴 파일이 남는다''',
})

if __name__ == '__main__':
    preview(b)
