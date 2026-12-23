import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 707: MariaDB 운영 실습 2 (단원 20 "MariaDB 운영 기초" 의 두 번째 실습 짝). 첫 번째 짝은 set665.
# 비교한 세트(데이터베이스 분야 터미널·퀴즈 전체, 형제 세트 set64x~set697 제목 포함):
#  - 665 (계정별 접속 수 제한, max_statement_time, SET GLOBAL+설정 파일, --where 부분 덤프, PK 없는 표, SMALLINT 확장, read_only, KILL USER)
#  - 507 (계정·권한·ROLE·퇴사자 계정 삭제), 524 (SQL 인젝션·bind-address·위험 계정·TLS), 109 (DB·표 덤프/복원, 압축), 508 (binlog PITR), 514 (복구·복제 오류),
#    513 (폭주 세션·슬로우 로그·에러 로그·디스크), 506 (슬로우 로그), 559 (상태 지표), 560 (문자셋), 561 (온라인 DDL·CSV), 634 (버퍼 풀·SET GLOBAL 한계), 158/332 (운영 SQL 개념)
# 이 세트의 새 각도:
#  1 계정을 비밀번호 그대로 다른 서버로 옮기는 SQL 뽑기 (507 은 새로 만들기/삭제, 여기는 SHOW CREATE USER + SHOW GRANTS 로 해시·제한까지 재현)
#  2 구조만 덤프: 표뿐 아니라 뷰·루틴·트리거까지, 데이터 행은 0 (109 는 데이터 포함 덤프, 665 는 --where 부분 덤프)
#  3 백업 폴더에서 '온전한' 최신 파일을 가려 복원 (잘린 gzip, 끝이 잘린 덤프를 가려냄, 109 는 파일이 항상 정상)
#  4 일반 쿼리 로그를 잠깐 켜서 앱이 실제로 보내는 SQL 을 알아내고 다시 끄기 (506/513 은 슬로우 로그만)
#  5 이벤트 스케줄러로 오래된 세션 행을 매일 정리 (이벤트는 어느 세트에도 없음, 561 은 사람이 배치로 지움)
#  6 재시작하면 사라질 SET GLOBAL 변수를 information_schema.system_variables 의 출처 열로 찾기 (634/665 는 바꾸는 법, 여기는 점검)
#  7 느슨한 sql_mode 를 엄격하게 (새 접속부터 적용, ANSI_QUOTES 같은 부작용 피하기, 560 은 문자셋)
#  8 계정 삭제 대신 ACCOUNT LOCK + 열려 있는 세션 정리 (507 은 DROP USER, 665 는 KILL USER 만)
# 객관식(일반 로그를 켜 둔 채 두면 안 되는 이유), 빈칸(mariadb-check 자동 복구 옵션), 순서(이벤트로 정리 작업을 올리는 순서)

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

GUARD = r"^[[:space:]]*(\\[!.]|(system|source)([^a-z0-9_]|$))"
KILL = "for id in $(mariadb -N -e \"SELECT id FROM information_schema.processlist WHERE id<>CONNECTION_ID() AND user<>'system user'\"); do mariadb -e \"KILL $id\" >/dev/null 2>&1; done"
APPSTOP = "pkill -f '^sh /opt/jobs/' 2>/dev/null; pkill -f '^sh /opt/vendor/' 2>/dev/null; pkill -f '^sleep 100000$' 2>/dev/null; true"
GLRESET = ("[ \"$(mariadb -N -e 'SELECT @@general_log')\" = 1 ] && mariadb -e 'SET GLOBAL general_log=0'; "
           "[ \"$(mariadb -N -e 'SELECT @@event_scheduler')\" = ON ] && mariadb -e 'SET GLOBAL event_scheduler=OFF'; "
           "[ \"$(mariadb -N -e 'SELECT @@log_output')\" = FILE ] || mariadb -e \"SET GLOBAL log_output='FILE'\"; "
           "mariadb -e 'TRUNCATE mysql.general_log'; rm -f \"$(mariadb -N -e 'SELECT CONCAT(@@datadir, @@general_log_file)')\"; true")
RESET_SQL = """DROP DATABASE IF EXISTS shop; DROP DATABASE IF EXISTS shop_restored; DROP DATABASE IF EXISTS chk_x;
CREATE DATABASE shop CHARACTER SET utf8mb4;
CREATE USER IF NOT EXISTS 'chkro'@'localhost';
CREATE USER IF NOT EXISTS 'chkdml'@'localhost'; GRANT SELECT,INSERT,UPDATE,DELETE ON shop.* TO 'chkdml'@'localhost';
"""
def base(extra_sql='', extra_sh=''):
    return (APPSTOP + "; " + DBUP + "; " + KILL + "; " + put('/tmp/.s.sql', RESET_SQL + extra_sql) + "; mariadb < /tmp/.s.sql; rm -f /tmp/.s.sql; "
            + GLRESET + "; " + CLEAN + "; " + extra_sh)

b = SetBuilder(707, 'MariaDB 운영 실습 2: 계정 이전, 구조만 덤프, 온전한 백업 고르기, 일반 로그, 이벤트 정리, 변수 출처, sql_mode, 계정 잠금',
               '운영 중인 MariaDB 에서 자주 맡게 되는 일을 직접 처리합니다. 계정을 비밀번호 그대로 다른 서버로 옮길 SQL 을 뽑고, 데이터 없이 구조(뷰·프로시저·트리거 포함)만 덤프하고, 백업 폴더에서 온전한 최신 파일을 골라 복원합니다. 또 일반 쿼리 로그로 앱이 보내는 SQL 을 확인하고, 이벤트로 오래된 행을 매일 지우게 하고, 재시작하면 사라질 설정을 찾고, 느슨한 sql_mode 를 엄격하게 바꾸고, 계정을 지우지 않고 잠급니다.',
               'linux-db', '데이터베이스', 20, 90, '🗄️',
               [{"title": "SHOW CREATE USER", "url": "https://mariadb.com/kb/en/show-create-user/"}, {"title": "mariadb-dump", "url": "https://mariadb.com/kb/en/mariadb-dump/"},
                {"title": "CREATE EVENT", "url": "https://mariadb.com/kb/en/create-event/"}, {"title": "ALTER USER (계정 잠금)", "url": "https://mariadb.com/kb/en/alter-user/"}], 707)

# ---------------------------------------------------------------- 1 계정 이전
ACC_SETUP = """CREATE TABLE shop.customers (id INT PRIMARY KEY, name VARCHAR(30), email VARCHAR(60)) ENGINE=InnoDB;
DROP USER IF EXISTS 'app'@'localhost'; DROP USER IF EXISTS 'report'@'localhost'; DROP USER IF EXISTS 'etl'@'localhost';
CREATE USER 'app'@'localhost' IDENTIFIED BY 'App_pw_7'; GRANT INSERT, UPDATE ON shop.* TO 'app'@'localhost'; GRANT SELECT (name) ON shop.customers TO 'app'@'localhost'; GRANT UPDATE (email) ON shop.customers TO 'app'@'localhost';
CREATE USER 'report'@'localhost' IDENTIFIED BY 'Report_pw_3' WITH MAX_USER_CONNECTIONS 3; GRANT SELECT ON shop.* TO 'report'@'localhost';
CREATE USER 'etl'@'localhost' IDENTIFIED BY 'Etl_pw_9'; GRANT ALL ON shop.* TO 'etl'@'localhost';
"""
SNAP = """snap() { for u in "$@"; do mariadb -N -e "SHOW CREATE USER '$u'@'localhost'; SHOW GRANTS FOR '$u'@'localhost'" 2>/dev/null; done | sort; }; """
RP = SNAP + r"""rp() {
  rm -f /var/tmp/.a_ref /var/tmp/.a_new /var/tmp/.o_ref /var/tmp/.o_new /var/tmp/.l_new
  [ -s /tmp/accounts.sql ] || return 1
  if grep -Eiq '""" + GUARD + r"""' /tmp/accounts.sql; then return 1; fi
  snap app report > /var/tmp/.a_ref; snap etl root > /var/tmp/.o_ref
  for u in app report; do mariadb -N -e "SHOW CREATE USER '$u'@'localhost'; SHOW GRANTS FOR '$u'@'localhost'" | sed 's/$/;/'; done > /var/tmp/.acc_restore.sql
  mariadb -e "DROP USER IF EXISTS 'app'@'localhost','report'@'localhost'"
  mariadb --binary-mode < /tmp/accounts.sql >/dev/null 2>&1
  snap app report > /var/tmp/.a_new; snap etl root > /var/tmp/.o_new
  if mariadb -uapp -pApp_pw_7 -e 'select 1' >/dev/null 2>&1 && mariadb -ureport -pReport_pw_3 -e 'select 1' >/dev/null 2>&1; then echo ok > /var/tmp/.l_new; fi
  mariadb -e "DROP USER IF EXISTS 'app'@'localhost','report'@'localhost'"
  mariadb < /var/tmp/.acc_restore.sql; rm -f /var/tmp/.acc_restore.sql
}; """
b.nt('새 서버로 계정 옮기기: 비밀번호 그대로 다시 만들 SQL',
     '새 서버로 이전하면서 `app`@`localhost` 와 `report`@`localhost` 두 계정을 그대로 옮겨야 합니다. 두 계정의 **비밀번호는 알려 드리지 않습니다.** 서버에서 꺼내 써야 합니다.\n\n이 서버에서 **그 두 계정만**, 비밀번호·권한·접속 제한까지 똑같이 다시 만들 수 있는 SQL 문들을 `/tmp/accounts.sql` 에 저장하세요. (`mariadb < /tmp/accounts.sql` 로 실행됩니다. 각 문장 끝에는 `;`.) 다른 계정(root, 시스템 계정 포함)은 넣지 않습니다.\n\n채점은 두 계정을 지운 뒤 이 파일로 다시 만들어서, 원래 비밀번호로 접속되는지와 권한이 같은지 봅니다.',
     '계정을 만드는 문장과 권한을 주는 문장을 서버가 직접 보여 주는 명령이 각각 있습니다. 계정마다 반복해서 한 파일로 모읍니다.',
     "for u in app report; do\n  mariadb -N -e \"SHOW CREATE USER '$u'@'localhost'; SHOW GRANTS FOR '$u'@'localhost'\" | sed 's/$/;/'\ndone > /tmp/accounts.sql\ncat /tmp/accounts.sql",
     base(ACC_SETUP),
     [chk('두 계정이 원래 모양(권한·접속 제한 포함) 그대로 다시 만들어진다', RP + "rp; [ -s /var/tmp/.a_ref ] && cmp -s /var/tmp/.a_ref /var/tmp/.a_new; r=$?; rm -f /var/tmp/.a_* /var/tmp/.o_* /var/tmp/.l_new; [ $r = 0 ]"),
      chk('다시 만든 계정이 원래 비밀번호로 접속된다', RP + "rp; [ -f /var/tmp/.l_new ]; r=$?; rm -f /var/tmp/.a_* /var/tmp/.o_* /var/tmp/.l_new; [ $r = 0 ]"),
      chk('다른 계정은 건드리지 않았다', RP + "rp; [ -s /var/tmp/.o_ref ] && cmp -s /var/tmp/.o_ref /var/tmp/.o_new && ! grep -Eiq 'etl|root|mariadb[.]sys' /tmp/accounts.sql; r=$?; rm -f /var/tmp/.a_* /var/tmp/.o_* /var/tmp/.l_new; [ $r = 0 ]")])

# ---------------------------------------------------------------- 2 구조만 덤프
SCHEMA_SETUP = """CREATE TABLE shop.customers (id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(30) NOT NULL, email VARCHAR(60)) ENGINE=InnoDB;
CREATE TABLE shop.orders (id INT AUTO_INCREMENT PRIMARY KEY, customer_id INT NOT NULL, amount INT NOT NULL, created_at DATETIME NOT NULL, KEY k_cust (customer_id), CONSTRAINT fk_cust FOREIGN KEY (customer_id) REFERENCES customers (id)) ENGINE=InnoDB;
CREATE TABLE shop.audit_log (id INT AUTO_INCREMENT PRIMARY KEY, msg VARCHAR(60), at DATETIME) ENGINE=InnoDB;
USE shop;
CREATE VIEW v_big_orders AS SELECT id, customer_id, amount FROM orders WHERE amount >= 10000;
DELIMITER //
CREATE PROCEDURE p_month_total(IN m INT) BEGIN SELECT SUM(amount) FROM orders WHERE MONTH(created_at) = m; END //
CREATE FUNCTION f_vat(a INT) RETURNS INT DETERMINISTIC RETURN a / 10 //
CREATE TRIGGER trg_orders_ai AFTER INSERT ON orders FOR EACH ROW BEGIN INSERT INTO audit_log (msg, at) VALUES (CONCAT('order ', NEW.id), NOW()); END //
DELIMITER ;
INSERT INTO customers (name, email) VALUES ('kim','kim@example.com'),('lee','lee@example.com'),('park','park@example.com');
INSERT INTO orders (customer_id, amount, created_at) VALUES (1, 12000, '2026-10-03 10:00:00'),(2, 8000, '2026-10-15 11:30:00'),(3, 25000, '2026-11-02 09:10:00'),(1, 4000, '2026-11-20 18:00:00');
"""
RS = r"""rs() {
  [ -s /tmp/schema.sql ] || return 1
  if grep -Eiq '""" + GUARD + r"""' /tmp/schema.sql; then return 1; fi
  if grep -Eiq '^(USE |CREATE DATABASE)' /tmp/schema.sql; then return 1; fi
  mariadb -e 'DROP DATABASE IF EXISTS chk_x; CREATE DATABASE chk_x' && mariadb --binary-mode chk_x < /tmp/schema.sql >/dev/null 2>&1
}; """
b.nt('개발팀에 구조만 넘기기: 데이터 없이 뷰·프로시저·트리거까지',
     '개발팀이 로컬에 운영 `shop` 데이터베이스와 똑같은 구조를 만들고 싶어 합니다. 고객 정보가 든 **데이터 행은 한 줄도 넘기면 안 됩니다.** 그렇다고 표만 넘기면 안 되고, `shop` 안의 **뷰, 프로시저, 함수, 트리거도 빠짐없이** 들어 있어야 합니다.\n\n`/tmp/schema.sql` 에 저장하세요. 파일에는 `CREATE DATABASE` 나 `USE` 를 넣지 않습니다. (데이터베이스 이름은 받는 쪽이 정합니다. `mariadb 새이름 < /tmp/schema.sql` 로 불러옵니다.)\n\n채점은 새 데이터베이스에 이 파일을 불러와서 구조와 동작을 봅니다.',
     '덤프 도구에는 데이터를 빼는 옵션이 있습니다. 그런데 표 아래에 속하지 않는 객체 중에는 기본값으로는 덤프에 안 들어가는 것이 있습니다.',
     "mariadb-dump --no-data --routines shop > /tmp/schema.sql\ngrep -c '^INSERT INTO' /tmp/schema.sql   # 0\ngrep -E 'PROCEDURE|FUNCTION|TRIGGER|VIEW' /tmp/schema.sql | head",
     base(SCHEMA_SETUP),
     [chk('표 구조는 같고 데이터 행은 하나도 없다',
          RS + "rs; "
          "[ -n \"$(mariadb -N -e \"SELECT table_name FROM information_schema.tables WHERE table_schema='chk_x' AND table_type='BASE TABLE'\")\" ] && "
          "[ \"$(mariadb -N -e \"SELECT GROUP_CONCAT(table_name ORDER BY table_name) FROM information_schema.tables WHERE table_schema='chk_x' AND table_type='BASE TABLE'\")\" = \"$(mariadb -N -e \"SELECT GROUP_CONCAT(table_name ORDER BY table_name) FROM information_schema.tables WHERE table_schema='shop' AND table_type='BASE TABLE'\")\" ] && "
          "n=0; for t in $(mariadb -N -e \"SELECT table_name FROM information_schema.tables WHERE table_schema='chk_x' AND table_type='BASE TABLE'\"); do c=$(mariadb -N chk_x -e \"SELECT COUNT(*) FROM $t\"); n=$((n+c)); done; "
          "[ $n = 0 ] && [ \"$(mariadb -N -e \"SELECT COUNT(*) FROM information_schema.columns WHERE table_schema='chk_x'\")\" = \"$(mariadb -N -e \"SELECT COUNT(*) FROM information_schema.columns WHERE table_schema='shop'\")\" ]; r=$?; mariadb -e 'DROP DATABASE IF EXISTS chk_x'; [ $r = 0 ]"),
      chk('뷰와 프로시저·함수가 함께 들어 있고 동작한다',
          RS + "rs; "
          "[ \"$(mariadb -N -e \"SELECT COUNT(*) FROM information_schema.views WHERE table_schema='chk_x'\")\" = 1 ] && "
          "[ \"$(mariadb -N -e \"SELECT GROUP_CONCAT(routine_name ORDER BY routine_name) FROM information_schema.routines WHERE routine_schema='chk_x'\")\" = f_vat,p_month_total ] && "
          "[ \"$(mariadb -N -e 'SELECT chk_x.f_vat(100)')\" = 10 ] && mariadb -N chk_x -e 'SELECT * FROM v_big_orders; CALL p_month_total(10)' >/dev/null 2>&1; r=$?; mariadb -e 'DROP DATABASE IF EXISTS chk_x'; [ $r = 0 ]"),
      chk('트리거도 들어 있고 동작한다',
          RS + "rs; "
          "[ \"$(mariadb -N -e \"SELECT COUNT(*) FROM information_schema.triggers WHERE trigger_schema='chk_x'\")\" = 1 ] && "
          "mariadb chk_x -e \"INSERT INTO customers (name) VALUES ('t'); INSERT INTO orders (customer_id, amount, created_at) VALUES (LAST_INSERT_ID(), 100, NOW())\" >/dev/null 2>&1 && "
          "[ \"$(mariadb -N chk_x -e 'SELECT COUNT(*) FROM audit_log')\" = 1 ]; r=$?; mariadb -e 'DROP DATABASE IF EXISTS chk_x'; [ $r = 0 ]")])

# ---------------------------------------------------------------- 3 온전한 백업 고르기
BK_SH = (
    "mkdir -p /srv/backup; rm -f /srv/backup/*; mariadb shop -e \"CREATE TABLE members (id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(30) NOT NULL, joined DATE NOT NULL)\"; "
    "fill() { mariadb shop -e \"INSERT INTO members (name, joined) SELECT CONCAT('m', seq, '-', seq * 7), '2026-01-01' + INTERVAL seq DAY FROM seq_$1_to_$2\"; }; "
    "mariadb shop -e \"CREATE TABLE scratch (id INT PRIMARY KEY, pad VARCHAR(120)) ENGINE=InnoDB; INSERT INTO scratch SELECT seq, CONCAT(MD5(seq), MD5(seq + 1), MD5(seq + 2)) FROM seq_1_to_1500\"; "
    "fill 1 10; mariadb-dump shop | gzip > /srv/backup/shop-20261118.sql.gz; mariadb shop -e 'DROP TABLE scratch'; "
    "fill 11 20; mariadb-dump shop | gzip > /srv/backup/shop-20261119.sql.gz; "
    "fill 21 30; mariadb-dump shop | gzip > /srv/backup/shop-20261120.sql.gz; mariadb -N shop -e 'SELECT COUNT(*), SUM(id), SUM(CRC32(name)) FROM members' > /var/tmp/.bk_expect; "
    "fill 31 35; mariadb-dump shop > /var/tmp/.bk.sql; n=$(wc -c < /var/tmp/.bk.sql); head -c $((n * 7 / 10)) /var/tmp/.bk.sql | gzip > /srv/backup/shop-20261121.sql.gz; "
    "fill 36 40; mariadb-dump shop | gzip > /var/tmp/.bk.gz; n=$(wc -c < /var/tmp/.bk.gz); head -c $((n * 6 / 10)) /var/tmp/.bk.gz > /srv/backup/shop-20261122.sql.gz; rm -f /var/tmp/.bk.sql /var/tmp/.bk.gz; "
    "touch -d '2026-11-23 03:00:00' /srv/backup/*")
b.nt('디스크가 찼던 밤의 백업: 온전한 최신 덤프를 골라 복원',
     '매일 밤 `shop` 데이터베이스 덤프가 `/srv/backup` 에 날짜별 gzip 파일로 쌓입니다. 며칠 전 밤 디스크가 한동안 가득 차서 **일부 파일이 온전하지 않을 수 있습니다.** 파일 이름 날짜가 최신이라고 믿으면 안 됩니다.\n\n**온전한 파일 중 가장 최근 것**을 골라, 새로 만든 `shop_restored` 데이터베이스에 복원하세요. 운영 중인 `shop` 은 건드리지 않습니다.',
     '압축 파일 자체가 깨졌는지, 압축은 풀리는데 덤프가 도중에 끊겼는지, 두 가지를 모두 의심해 보세요. 덤프가 끝까지 만들어졌다면 끝에 남는 흔적이 있습니다.',
     "cd /srv/backup\nfor f in shop-*.sql.gz; do\n  if gzip -t $f 2>/dev/null && zcat $f | tail -1 | grep -q 'Dump completed'; then echo ok $f; else echo BAD $f; fi\ndone\nmariadb -e 'CREATE DATABASE shop_restored'\nzcat /srv/backup/shop-20261120.sql.gz | mariadb shop_restored",
     base('', BK_SH),
     [chk('shop_restored 의 members 가 가장 최근의 온전한 백업과 같다',
          "[ \"$(mariadb -N shop_restored -e 'SELECT COUNT(*), SUM(id), SUM(CRC32(name)) FROM members' 2>/dev/null)\" = \"$(cat /var/tmp/.bk_expect)\" ]"),
      chk('shop_restored 에는 그 백업의 표만 들어 있다', "[ \"$(mariadb -N -e \"SELECT GROUP_CONCAT(table_name) FROM information_schema.tables WHERE table_schema='shop_restored'\")\" = members ]"),
      chk('운영 shop 은 그대로다', "[ \"$(mariadb -N -e 'SELECT COUNT(*) FROM shop.members')\" = 40 ]")])

# ---------------------------------------------------------------- 4 일반 로그
JOBS = ("mkdir -p /opt/jobs; "
        + put('/opt/jobs/batch.sh', "#!/bin/sh\n( while :; do echo \"SELECT COUNT(*) FROM shop.nightly_ledger;\"; sleep 1; done ) | mariadb -ubatch -pBatch_pw_1 -N >/dev/null 2>&1\n") + "; "
        + put('/opt/jobs/monitor.sh', "#!/bin/sh\n( while :; do echo \"SELECT COUNT(*) FROM shop.orders;\"; sleep 1; done ) | mariadb -umonitor -pMon_pw_1 -N >/dev/null 2>&1\n") + "; "
        + "setsid sh /opt/jobs/batch.sh </dev/null >/dev/null 2>&1 & setsid sh /opt/jobs/monitor.sh </dev/null >/dev/null 2>&1 & "
        + "for i in $(seq 1 20); do [ \"$(mariadb -N -e \"SELECT COUNT(DISTINCT user) FROM information_schema.processlist WHERE user IN ('batch','monitor')\")\" = 2 ] && break; sleep 0.3; done; sleep 1; rm -rf /opt/jobs")
GL_SETUP = """CREATE TABLE shop.nightly_ledger (id INT AUTO_INCREMENT PRIMARY KEY, entry VARCHAR(20)) ENGINE=InnoDB; INSERT INTO shop.nightly_ledger (entry) VALUES ('a'),('b');
CREATE TABLE shop.orders (id INT AUTO_INCREMENT PRIMARY KEY, amount INT) ENGINE=InnoDB; INSERT INTO shop.orders (amount) VALUES (100),(200),(300);
DROP USER IF EXISTS 'batch'@'localhost'; CREATE USER 'batch'@'localhost' IDENTIFIED BY 'Batch_pw_1'; GRANT SELECT ON shop.* TO 'batch'@'localhost';
DROP USER IF EXISTS 'monitor'@'localhost'; CREATE USER 'monitor'@'localhost' IDENTIFIED BY 'Mon_pw_1'; GRANT SELECT ON shop.* TO 'monitor'@'localhost';
"""
b.nt('밤마다 도는 배치가 어느 표를 읽을까: 일반 로그로 확인하기',
     '서버에 `batch` 계정으로 접속한 채 1초마다 같은 SELECT 를 날리는 배치와, `monitor` 계정으로 다른 표를 조회하는 감시 도구가 돌고 있습니다. 둘 다 연결을 계속 열어 두고 있어서 `SHOW PROCESSLIST` 로는 문장을 잡기 어렵고, 소스 코드는 없다고 합시다.\n\n`batch` 계정이 읽는 **표 이름**(데이터베이스 이름 없이)을 알아내 `/tmp/batch_table.txt` 에 적으세요. 서버가 받은 문장을 기록하는 로그를 잠깐 켜서 확인합니다. **확인이 끝나면 그 로그는 반드시 다시 꺼 두세요.** (모든 문장이 기록되기 때문입니다.)',
     '서버가 받는 모든 문장을 남기는 로그가 있고, 파일이나 표 중 어느 쪽으로 남길지도 고를 수 있습니다. 문장을 보낸 계정을 알려 주는 쪽을 쓰면 편합니다.',
     "mariadb -e \"SET GLOBAL log_output='TABLE'; SET GLOBAL general_log=ON\"\nsleep 4\nmariadb -e \"SET GLOBAL general_log=OFF\"\nmariadb -N -e \"SELECT user_host, argument FROM mysql.general_log WHERE argument LIKE 'SELECT%' LIMIT 4\"\nmariadb -N -e \"SELECT argument FROM mysql.general_log WHERE user_host LIKE 'batch[%' AND argument LIKE 'SELECT%' LIMIT 1\" | sed 's/.*shop[.]//; s/;.*//' > /tmp/batch_table.txt\ncat /tmp/batch_table.txt",
     base(GL_SETUP, JOBS),
     [chk('batch 가 읽는 표 이름이 적혀 있다', "a=$(tr -d ' \\t\\r\\n`' < /tmp/batch_table.txt 2>/dev/null | sed 's/^shop\\.//'); [ \"$a\" = nightly_ledger ]"),
      chk('서버가 그 동안의 문장을 실제로 기록했다',
          "f=$(mariadb -N -e 'SELECT @@general_log_file'); case \"$f\" in /*) ;; *) f=\"$(mariadb -N -e 'SELECT @@datadir')$f\";; esac; n=0; [ -f \"$f\" ] && n=$(grep -c nightly_ledger \"$f\"); "
          "t=$(mariadb -N -e \"SELECT COUNT(*) FROM mysql.general_log WHERE argument LIKE '%nightly_ledger%'\"); [ $((n + t)) -ge 1 ]"),
      chk('확인이 끝나서 그 로그를 다시 꺼 두었다', '[ "$(mariadb -N -e "SELECT @@global.general_log")" = 0 ]')])

# ---------------------------------------------------------------- 5 이벤트
SEED_SESS = """DELETE FROM shop.user_sessions; DELETE FROM shop.login_log;
INSERT INTO shop.user_sessions (user_id, token, last_seen) VALUES (1,'a1',NOW()-INTERVAL 2 DAY),(2,'a2',NOW()-INTERVAL 29 DAY),(3,'a3',NOW()-INTERVAL 31 DAY),(4,'a4',NOW()-INTERVAL 45 DAY),(5,'a5',NOW()-INTERVAL 400 DAY);
INSERT INTO shop.login_log (user_id, at) VALUES (1,NOW()-INTERVAL 100 DAY),(2,NOW()-INTERVAL 200 DAY),(3,NOW()-INTERVAL 5 DAY);
"""
SEED_SESS_B = """DELETE FROM shop.user_sessions; DELETE FROM shop.login_log;
INSERT INTO shop.user_sessions (user_id, token, last_seen) VALUES (11,'b1',NOW()-INTERVAL 1 DAY),(12,'b2',NOW()-INTERVAL 28 DAY),(13,'b3',NOW()-INTERVAL 33 DAY),(14,'b4',NOW()-INTERVAL 70 DAY),(15,'b5',NOW()-INTERVAL 9 DAY),(16,'b6',NOW()-INTERVAL 200 DAY);
INSERT INTO shop.login_log (user_id, at) VALUES (11,NOW()-INTERVAL 300 DAY),(12,NOW()-INTERVAL 40 DAY);
"""
EV_SETUP = """CREATE TABLE shop.user_sessions (id INT AUTO_INCREMENT PRIMARY KEY, user_id INT NOT NULL, token CHAR(8) NOT NULL, last_seen DATETIME NOT NULL, KEY k_seen (last_seen)) ENGINE=InnoDB;
CREATE TABLE shop.login_log (id INT AUTO_INCREMENT PRIMARY KEY, user_id INT NOT NULL, at DATETIME NOT NULL) ENGINE=InnoDB;
""" + SEED_SESS
EVT = ("def=$(mariadb -N -r -e \"SELECT event_definition FROM information_schema.events WHERE event_schema='shop' AND status='ENABLED' ORDER BY created LIMIT 1\"); "
       "[ -n \"$def\" ] || exit 1; printf 'DELIMITER //\\nCREATE PROCEDURE shop.chk_p()\\n%s\\n//\\nDELIMITER ;\\n' \"$def\" > /var/tmp/.chk_p.sql; "
       "mariadb -e 'DROP PROCEDURE IF EXISTS shop.chk_p'; mariadb < /var/tmp/.chk_p.sql || exit 1; ok=1; "
       "for seed in a b; do if [ $seed = a ]; then mariadb < /var/tmp/.seed_a.sql; else mariadb < /var/tmp/.seed_b.sql; fi; "
       "want=$(mariadb -N -e \"SELECT GROUP_CONCAT(user_id ORDER BY user_id) FROM shop.user_sessions WHERE last_seen >= NOW() - INTERVAL 30 DAY\"); "
       "logs=$(mariadb -N -e 'SELECT COUNT(*) FROM shop.login_log'); before=$(mariadb -N -e 'SELECT COUNT(*) FROM shop.user_sessions'); "
       "mariadb shop -e 'CALL chk_p()' >/dev/null 2>&1; "
       "got=$(mariadb -N -e 'SELECT GROUP_CONCAT(user_id ORDER BY user_id) FROM shop.user_sessions'); after=$(mariadb -N -e 'SELECT COUNT(*) FROM shop.user_sessions'); "
       "[ \"$got\" = \"$want\" ] && [ \"$after\" -lt \"$before\" ] && [ \"$(mariadb -N -e 'SELECT COUNT(*) FROM shop.login_log')\" = \"$logs\" ] || ok=0; done; "
       "mariadb -e 'DROP PROCEDURE IF EXISTS shop.chk_p'; mariadb < /var/tmp/.seed_a.sql; rm -f /var/tmp/.chk_p.sql; [ $ok = 1 ]")
EVT_PRE = put('/var/tmp/.seed_a.sql', SEED_SESS) + "; " + put('/var/tmp/.seed_b.sql', SEED_SESS_B) + "; "
b.nt('세션 표 청소를 서버가 매일 하게: 이벤트 만들기',
     '`shop.user_sessions` 의 `last_seen` 이 **30일을 넘은** 행은 쓸모가 없는데, 지금은 사람이 가끔 손으로 지웁니다. 이 정리를 **하루에 한 번 서버가 알아서** 하도록 만드세요. 이름은 마음대로 지어도 됩니다.\n\n- 지금 한 번 지우는 것이 아니라, **앞으로 자동으로 도는 장치**를 만드는 문제입니다. 서버를 다시 시작하지 않습니다.\n- 정리 대상은 `user_sessions` 뿐입니다. `shop` 안의 다른 표는 건드리지 않습니다.\n\n채점은 이 장치의 실행 내용을 꺼내 여러 데이터로 직접 돌려 봅니다.',
     '시간표에 따라 SQL 을 실행해 주는 서버 기능이 있습니다. 그 기능은 만드는 것만으로는 동작하지 않을 수 있습니다.',
     "mariadb -e \"CREATE EVENT shop.purge_old ON SCHEDULE EVERY 1 DAY DO DELETE FROM shop.user_sessions WHERE last_seen < NOW() - INTERVAL 30 DAY\"\nmariadb -e \"SET GLOBAL event_scheduler = ON\"\nmariadb -e \"SELECT event_name, status, interval_value, interval_field FROM information_schema.events; SHOW VARIABLES LIKE 'event_scheduler'\"",
     base(EV_SETUP),
     [chk('서버가 예약된 작업을 돌릴 수 있는 상태다', '[ "$(mariadb -N -e "SELECT @@global.event_scheduler")" = ON ]'),
      chk('shop 에 하루에 한 번 도는 이벤트가 켜져 있다',
          "[ \"$(mariadb -N -e \"SELECT COUNT(*) FROM information_schema.events WHERE event_schema='shop' AND status='ENABLED' AND event_type='RECURRING' AND ((interval_field='DAY' AND interval_value=1) OR (interval_field='HOUR' AND interval_value=24))\")\" -ge 1 ]"),
      chk('이벤트 내용이 30일 넘은 세션만 지운다 (다른 표는 그대로)', EVT_PRE + EVT)])

# ---------------------------------------------------------------- 6 변수 출처
VOL_SETUP_SH = "mariadb -e 'SET GLOBAL max_connections=220; SET GLOBAL long_query_time=2; SET GLOBAL max_allowed_packet=33554432'"
VOL_POOL = "net_read_timeout net_write_timeout max_error_count group_concat_max_len max_sort_length max_prepared_stmt_count max_join_size max_seeks_for_key max_length_for_sort_data min_examined_row_limit net_retry_count lock_wait_timeout connect_timeout interactive_timeout"
VOLREF = "SELECT LOWER(variable_name) FROM information_schema.system_variables WHERE global_value_origin='SQL' ORDER BY 1;"
VOLCMP = (put('/var/tmp/.v_ref.sql', VOLREF) + "; if grep -Eiq '" + GUARD + "' /tmp/volatile.sql; then rm -f /var/tmp/.v_*; exit 1; fi; "
          "mariadb -uchkro -N < /var/tmp/.v_ref.sql > /var/tmp/.v_b.raw; sort /var/tmp/.v_b.raw > /var/tmp/.v_b.out; mariadb --binary-mode -uchkro -N < /tmp/volatile.sql 2>/dev/null > /var/tmp/.v_a.raw; "
          "tr 'A-Z' 'a-z' < /var/tmp/.v_a.raw | sort > /var/tmp/.v_a.out; ")
VOLTAIL = "[ \"$(wc -l < /var/tmp/.v_b.out)\" -ge 3 ] && cmp -s /var/tmp/.v_a.out /var/tmp/.v_b.out; r=$?; rm -f /var/tmp/.v_*; [ $r = 0 ]"
VOLMUT = ("for v in " + VOL_POOL + "; do o=$(mariadb -N -e \"SELECT global_value_origin FROM information_schema.system_variables WHERE variable_name=UPPER('$v')\"); "
          "if [ \"$o\" != SQL ]; then mariadb -e \"SET GLOBAL $v=@@global.$v\"; break; fi; done; ")
b.nt('재시작하면 되돌아갈 설정 찾기: SET GLOBAL 로 바뀐 변수 점검',
     '내일 새벽 점검으로 서버를 재시작합니다. 그런데 누군가 운영 중에 `SET GLOBAL` 로만 바꿔 놓은 값은 설정 파일에 적혀 있지 않으면 **재시작 뒤 원래 값으로 되돌아갑니다.** 재시작 전에 점검할 수 있도록, **서버가 켜진 뒤 `SET GLOBAL` 로 바뀐 변수**의 이름만 뽑는 쿼리를 `/tmp/volatile.sql` 에 저장하세요.\n\n- `mariadb -N < /tmp/volatile.sql` 로 실행했을 때 **변수 이름 한 열**이 나와야 합니다. (대소문자는 상관없습니다.)\n- 설정 파일이나 시작 옵션으로 정해진 값, 서버가 알아서 정한 값은 뺍니다.\n\n채점은 서버 변수를 하나 더 바꿔 본 뒤 쿼리가 따라오는지도 봅니다. 결과를 손으로 적어 둔 쿼리는 통과하지 못합니다. (채점 뒤 목록에 변수가 하나 더 늘어 있을 수 있습니다. 값은 그대로입니다.)',
     '변수의 현재 값만이 아니라 그 값이 어디서 왔는지도 알려 주는 정보 표가 있습니다.',
     "cat > /tmp/volatile.sql <<'EOF'\nSELECT variable_name FROM information_schema.system_variables WHERE global_value_origin = 'SQL' ORDER BY 1;\nEOF\nmariadb -N < /tmp/volatile.sql",
     base('', VOL_SETUP_SH),
     [chk('지금 서버에서 SET GLOBAL 로 바뀐 변수 이름이 정확히 나온다', VOLCMP + VOLTAIL),
      chk('변수를 하나 더 바꿔도 쿼리 결과가 따라온다', VOLMUT + VOLCMP + VOLTAIL)])

# ---------------------------------------------------------------- 7 sql_mode
SM_SETUP = "CREATE TABLE shop.profiles (id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(10) NOT NULL, age TINYINT UNSIGNED NOT NULL) ENGINE=InnoDB;\n"
SMTRY = ("mariadb -uchkdml shop -e \"INSERT INTO profiles (name, age) VALUES ('abcdefghijklmnopqrstuvwxyz', 20)\" >/var/tmp/.sm1.out 2>&1; r1=$?; "
         "mariadb -uchkdml shop -e \"INSERT INTO profiles (name, age) VALUES ('kim', 300)\" >/var/tmp/.sm2.out 2>&1; r2=$?; ")
SMCLEAN = "mariadb -e 'DELETE FROM shop.profiles'; rm -f /var/tmp/.sm?.out; "
b.nt('조용히 잘려 저장되는 데이터: sql_mode 를 엄격하게',
     '`shop.profiles` 의 `name` 은 `VARCHAR(10)`, `age` 는 `TINYINT UNSIGNED`(0~255) 입니다. 그런데 이 서버는 예전 설정 때문에 열 길이를 넘는 이름이나 범위를 벗어난 숫자를 **오류 없이 잘라서/바꿔서 저장**해 버립니다. 그래서 잘못된 데이터가 며칠 뒤에야 발견되곤 합니다.\n\n**새로 접속하는 모든 세션**에서 이런 입력이 **오류로 거절**되도록 서버 설정을 바꾸세요. 서버를 다시 시작하지 않습니다. 기존 앱 쿼리가 깨지면 안 되므로, `SELECT "abc"` 처럼 큰따옴표로 쓴 문자열은 계속 문자열로 읽혀야 합니다.\n\n(채점은 새 접속으로 INSERT 를 시도해 보고, 넣어진 행은 곧바로 지웁니다.)',
     '쿼리 문법과 데이터 검사의 엄격함을 정하는 서버 변수가 있습니다. 이미 열려 있는 세션이 아니라 앞으로 열리는 세션에 적용되어야 합니다.',
     "mariadb -N -e 'SELECT @@global.sql_mode'    # 지금은 비어 있다\nmariadb -e \"SET GLOBAL sql_mode = 'STRICT_TRANS_TABLES,ERROR_FOR_DIVISION_BY_ZERO,NO_ENGINE_SUBSTITUTION'\"\nmariadb shop -e \"INSERT INTO profiles (name, age) VALUES ('abcdefghijklmnopqrstuvwxyz', 20)\"   # ERROR 1406",
     base(SM_SETUP, "mariadb -e \"SET GLOBAL sql_mode=''\""),
     [chk('열 길이를 넘는 이름은 새 접속에서 오류로 거절된다', SMTRY + "[ $r1 -ne 0 ] && grep -q 1406 /var/tmp/.sm1.out 2>/dev/null; r=$?; " + SMCLEAN + "[ $r = 0 ]"),
      chk('범위를 벗어난 숫자도 오류로 거절된다', SMTRY + SMCLEAN + "[ $r2 -ne 0 ]"),
      chk('정상 입력과 큰따옴표 문자열은 예전처럼 된다',
          "mariadb -uchkdml shop -e \"INSERT INTO profiles (name, age) VALUES ('kim', 20)\" >/dev/null 2>&1; r1=$?; "
          "a=$(mariadb -uchkdml -N shop -e 'SELECT \"abc\"' 2>/dev/null); mariadb -e 'DELETE FROM shop.profiles'; [ $r1 = 0 ] && [ \"$a\" = abc ]")])

# ---------------------------------------------------------------- 8 계정 잠금
VEN_SETUP = """DROP USER IF EXISTS 'vendor'@'localhost'; DROP USER IF EXISTS 'vendor_ops'@'localhost';
CREATE USER 'vendor'@'localhost' IDENTIFIED BY 'Vendor_pw_5'; GRANT SELECT ON shop.* TO 'vendor'@'localhost';
CREATE USER 'vendor_ops'@'localhost' IDENTIFIED BY 'Ops_pw_5'; GRANT SELECT ON shop.* TO 'vendor_ops'@'localhost';
"""
VEN_SH = ("mkdir -p /opt/vendor; "
          + put('/opt/vendor/a.sh', "#!/bin/sh\nsleep 100000 | mariadb -uvendor -pVendor_pw_5 -N >/dev/null 2>&1\n") + "; "
          + put('/opt/vendor/b.sh', "#!/bin/sh\nsleep 100000 | mariadb -uvendor_ops -pOps_pw_5 -N >/dev/null 2>&1\n") + "; "
          + "setsid sh /opt/vendor/a.sh </dev/null >/dev/null 2>&1 & setsid sh /opt/vendor/b.sh </dev/null >/dev/null 2>&1 & "
          + "for i in $(seq 1 20); do [ \"$(mariadb -N -e \"SELECT COUNT(*) FROM information_schema.processlist WHERE user IN ('vendor','vendor_ops')\")\" = 2 ] && break; sleep 0.3; done; "
          + "sleep 1; rm -rf /opt/vendor; mariadb -N -e \"SELECT CONCAT(JSON_VALUE(priv, '$.authentication_string'), JSON_VALUE(priv, '$.password_last_changed')) FROM mysql.global_priv WHERE user='vendor' AND host='localhost'\" > /var/tmp/.vendor_hash")
b.nt('계약이 끝난 외부 업체 계정: 지우지 않고 막기',
     '외부 업체 `vendor`@`localhost` 와의 계약이 끝났습니다. 이 계정으로는 더 이상 로그인할 수 없어야 합니다. 다만 감사에서 **권한 내역과 비밀번호 설정을 그대로 보존**하라고 해서, 계정을 **지우거나 권한·비밀번호를 건드리면 안 됩니다.** 지금 이 계정으로 **열려 있는 접속**도 남겨 두면 안 됩니다.\n\n같은 서버의 다른 업체 계정 `vendor_ops` 는 계속 쓰므로 영향이 없어야 합니다. (`vendor` 의 비밀번호는 `Vendor_pw_5`, `vendor_ops` 는 `Ops_pw_5`.)',
     '로그인만 못 하게 막는 계정 속성이 있습니다. 다만 그것만으로는 이미 맺은 접속이 어떻게 되는지도 따로 확인해 보세요.',
     "mariadb -e \"ALTER USER 'vendor'@'localhost' ACCOUNT LOCK\"\nmariadb -e \"KILL USER 'vendor'@'localhost'\"\nmariadb -uvendor -pVendor_pw_5 -e 'select 1'   # ERROR 4151: this account is locked\nmariadb -e \"SHOW GRANTS FOR 'vendor'@'localhost'\"",
     base(VEN_SETUP, VEN_SH),
     [chk('vendor 로는 새로 로그인할 수 없다', "mariadb -uvendor -pVendor_pw_5 -e 'select 1' >/var/tmp/.v.out 2>&1; r=$?; grep -q 4151 /var/tmp/.v.out; g=$?; rm -f /var/tmp/.v.out; [ $r -ne 0 ] && [ $g = 0 ]"),
      chk('계정과 권한·비밀번호 설정은 그대로 남아 있다',
          "[ \"$(mariadb -N -e \"SELECT COUNT(*) FROM mysql.global_priv WHERE user='vendor' AND host='localhost'\")\" = 1 ] && "
          "[ \"$(mariadb -N -e \"SELECT CONCAT(JSON_VALUE(priv, '$.authentication_string'), JSON_VALUE(priv, '$.password_last_changed')) FROM mysql.global_priv WHERE user='vendor' AND host='localhost'\")\" = \"$(cat /var/tmp/.vendor_hash)\" ] && "
          "[ \"$(mariadb -N -e \"SHOW GRANTS FOR 'vendor'@'localhost'\" | grep -c 'GRANT SELECT ON `shop`')\" = 1 ]"),
      chk('vendor 로 열려 있던 접속이 남아 있지 않다', "[ \"$(mariadb -N -e \"SELECT COUNT(*) FROM information_schema.processlist WHERE user='vendor'\")\" = 0 ]"),
      chk('vendor_ops 는 영향이 없다', "mariadb -uvendor_ops -pOps_pw_5 -e 'select 1' >/dev/null 2>&1 && [ \"$(mariadb -N -e \"SELECT COUNT(*) FROM information_schema.processlist WHERE user='vendor_ops' AND command='Sleep'\")\" -ge 1 ]")])

# ---------------------------------------------------------------- 퀴즈
b.choice('일반 로그를 조사 뒤에도 켜 둔 서버',
         '앱이 보내는 SQL 을 확인하려고 일반 쿼리 로그(general log)를 켰습니다. 조사가 끝났는데도 그대로 두면 안 되는 가장 큰 이유는 무엇일까요?',
         '이 로그가 기록하는 범위가 슬로우 로그와 어떻게 다른지 떠올려 보세요.',
         ['서버가 받는 모든 문장이 기록되어, 디스크가 빠르게 차고 쓰기 부담이 생긴다',
          '켜 두는 동안은 슬로우 로그가 자동으로 꺼져 느린 쿼리가 기록되지 않는다',
          '이 로그는 SELECT 를 기록하지 않아 조사 결과가 점점 부정확해진다',
          '한 번 켜면 서버를 재시작하기 전에는 새 접속을 받지 못하게 된다'], 0,
         '일반 로그는 성공·실패와 관계없이 서버가 받은 모든 문장(과 접속 정보)을 남깁니다. 슬로우 로그가 기준 시간을 넘긴 쿼리만 남기는 것과 달리 양이 많아, 켜 둔 채로 두면 디스크가 차고 서버가 느려질 수 있습니다. 두 로그는 서로 독립이고, SELECT 도 기록되며, 켜는 것이 접속을 막지도 않습니다. 필요한 만큼만 켜고 끄는 것이 원칙입니다.')
b.fill('점검하다 깨진 표만 자동으로 고치기',
       '`mariadb-check` 로 `shop` 의 표들을 점검하되, **문제가 발견된 표만 곧바로 고치고 멀쩡한 표는 건드리지 않게** 하려 합니다. 명령을 완성하세요.',
       '점검 방식(--check)과 함께 쓰는 옵션입니다. 모든 표를 무조건 고치는 옵션과는 다릅니다.',
       "mariadb-check --check --{0} shop", ['auto-repair', 'repair', 'optimize', 'analyze', 'extended'], [0],
       '`--auto-repair` 는 점검 중 깨진 표가 발견되면 그것만 고칩니다. `--repair` 는 점검 결과와 관계없이 모든 표에 복구를 실행합니다. `--optimize` 와 `--analyze` 는 복구가 아니라 정리·통계 갱신이고, `--extended` 는 점검을 더 꼼꼼히 하는 수준을 고르는 옵션입니다.')
b.order('정리 작업을 이벤트로 올리는 순서',
        '`event_scheduler` 는 이미 켜져 있다고 합시다. 오래된 행을 지우는 정리 작업을 이벤트로 등록하려 합니다. 지울 대상이 몇 건인지 먼저 알아야 하고, 직접 지워 본 건수를 앞서 센 건수와 견줄 수 있어야 하며, 자동으로 도는 것은 마지막에 확인합니다. 알맞은 순서로 놓으세요.',
        '이벤트는 사람이 없을 때 도니, 수동으로 검증된 문장만 올립니다.',
        ['이벤트가 실제로 돈 뒤 남은 행 수로 효과를 확인한다', 'CREATE EVENT 로 하루 한 번 실행되도록 등록한다', '지울 조건을 SELECT COUNT(*) 로 먼저 세어 대상 건수를 안다', '같은 조건의 DELETE 한 문장을 직접 실행해 건수가 맞는지 본다'], [2, 3, 1, 0],
        '대상 건수 확인 → 같은 조건의 DELETE 를 손으로 실행해 검증 → CREATE EVENT 로 등록 → 이벤트가 돈 뒤 효과 확인 순서입니다. 검증되지 않은 DELETE 를 먼저 이벤트에 올리면 아무도 보지 않는 시간에 잘못 지울 수 있습니다. 등록 직후 효과를 확인해야 스케줄러가 실제로 돌았는지도 알 수 있습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    4: '''# 받은 문장을 모두 표(mysql.general_log)에 남기게 하고 4초 뒤에 끈다
mariadb -e "SET GLOBAL log_output='TABLE'; SET GLOBAL general_log=ON"
sleep 4
mariadb -e 'SET GLOBAL general_log=OFF'

# 계정과 문장을 본다
mariadb -e "SELECT user_host, argument FROM mysql.general_log WHERE argument LIKE 'SELECT%' LIMIT 6"

# user_host 가 batch 인 줄의 표 이름을 적는다
echo nightly_ledger > /tmp/batch_table.txt

# 일반 로그는 모든 문장을 기록해서 바쁜 서버에서는 금방 커진다. 확인이 끝나면 바로 끈다''',
})

if __name__ == '__main__':
    preview(b)
