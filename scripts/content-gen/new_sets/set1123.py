import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1123: 미들웨어 단원 19(메시징·CDC) 실습 4 — 1110 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-09 Jiho "추가 실습 세트 생성도 병행 진행"(코디네이터 전달). 단원 19 는 실습 25%.
# 비교한 세트: 58·67·68(Kafka·CDC 개념 퀴즈), 1110(아웃박스·릴레이, 앱이 직접 이벤트를 쓰는 방식), 508(binlog 켜기·PITR), 742(백업 계정 최소 권한,
#   -vv 로 변경 전 값 읽기, MINIMAL 퀴즈), 513·820(binlog 보관), 810(GTID 복제). 겹치지 않게: 로그 기반 CDC 쪽에서 본 서버 설정(ROW·FULL,
#   뒤 파일이 앞 설정을 덮는 함정), 커넥터 계정 권한(Debezium 이 요구하는 권한, 쓰기 권한 없이), binlog 를 표 하나의 변경 이벤트(c/u/d)로 바꾸기
#   (다른 DB 의 같은 이름 표·비슷한 이름 표·여러 파일), 저장된 오프셋부터 이어 읽기를 다룬다.
# 샌드박스 linux-db(MariaDB 10.6, 서버는 mysqld_safe 로 띄움). 기대값은 /var/tmp/.lab_* (위협 모델 안).

CNFD = '/etc/mysql/mariadb.conf.d'
STOP = ("mariadb-admin shutdown >/dev/null 2>&1; for i in $(seq 1 30); do mariadb-admin ping >/dev/null 2>&1 || break; sleep 0.5; done; "
        f"rm -f {CNFD}/9*.cnf /var/tmp/.lab_* /tmp/changes.txt /tmp/resume.txt; rm -rf /srv/cdc; mkdir -p /srv/cdc")
ROWCNF = "[mysqld]\\nlog_bin=/var/lib/mysql/mysql-bin\\nserver_id=41\\nbinlog_format=ROW\\nbinlog_row_image=FULL\\n"

def boot(cnf, sql):
    return (STOP + f"; printf '{cnf}' > {CNFD}/90-cdc.cnf; chmod 644 {CNFD}/90-cdc.cnf; " + DBUP +
            "; mariadb -e 'RESET MASTER; DROP DATABASE IF EXISTS shop; DROP DATABASE IF EXISTS crm; CREATE DATABASE shop; CREATE DATABASE crm; "
            "CREATE TABLE shop.orders(id INT PRIMARY KEY, st VARCHAR(10), amt INT); CREATE TABLE shop.orders_archive LIKE shop.orders; "
            "CREATE TABLE crm.orders LIKE shop.orders' && " + sql)

# 변경 이벤트 뽑기(풀이에서 같이 쓴다)
AWK = ("awk '/^### (INSERT INTO|UPDATE|DELETE FROM) /{op=($2==\"INSERT\")?\"c\":($2==\"UPDATE\")?\"u\":\"d\"; grab=($NF==\"`shop`.`orders`\"); next} "
       "grab && /^###   @1=/{sub(/.*@1=/,\"\"); print op, $0; grab=0}'")

b = SetBuilder(1123, '로그 기반 CDC 손연습: 커넥터가 읽을 수 있는 binlog, 커넥터 계정 권한, binlog 를 변경 이벤트로, 저장된 위치부터 이어 읽기',
               'Debezium 같은 로그 기반 CDC 커넥터가 MariaDB 에서 무엇을 읽는지 직접 해 봅니다. 커넥터가 요구하는 binlog 설정과 계정 권한을 맞추고, '
               'binlog 를 표 하나의 변경 이벤트로 바꿔 보고, 커넥터가 죽었다 살아날 때처럼 저장된 위치부터 이어 읽습니다.',
               'linux-db', '메시지 큐', 150, 0, '🔁',
               [{"title": "Debezium MySQL/MariaDB connector: setting up", "url": "https://debezium.io/documentation/reference/stable/connectors/mysql.html#setting-up-mysql"},
                {"title": "MariaDB: Binary Log Formats", "url": "https://mariadb.com/kb/en/binary-log-formats/"},
                {"title": "MariaDB: mariadb-binlog options", "url": "https://mariadb.com/kb/en/mariadb-binlog-options/"},
                {"title": "MariaDB: GRANT (BINLOG MONITOR)", "url": "https://mariadb.com/kb/en/grant/"}], 1123)
b.use_case = 'CDC 커넥터를 붙이기 전에 DB 쪽 준비를 직접 하고, 커넥터가 binlog 에서 이벤트를 어떻게 만들고 어디서부터 다시 읽는지 설명할 수 있어요.'

# 1 커넥터가 읽을 수 있는 binlog
S1 = (STOP + f"; printf '[mysqld]\\nlog_bin=/var/lib/mysql/mysql-bin\\nserver_id=41\\nbinlog_format=STATEMENT\\nbinlog_row_image=MINIMAL\\n' > {CNFD}/90-repl.cnf; "
      f"printf '[mysqld]\\n# 2025-03 디스크 아끼려고 조정\\nmax_connections=200\\nbinlog_format=MIXED\\n' > {CNFD}/95-tune.cnf; chmod 644 {CNFD}/90-repl.cnf {CNFD}/95-tune.cnf; "
      "printf 'Debezium MariaDB 커넥터 요구 사항\\n- binlog 켜짐, server_id 는 0 이 아님\\n- binlog_format = ROW\\n- binlog_row_image = FULL\\n' > /srv/cdc/connector-req.txt; " + DBUP)

b.nt('CDC 커넥터가 읽을 수 있게 binlog 설정 바꾸기',
     '이 MariaDB 에 CDC 커넥터를 붙이려는데, 커넥터가 `binlog_format` 이 ROW 가 아니라며 시작을 거부합니다. 요구 사항은 `/srv/cdc/connector-req.txt` 에 있습니다.\n\n'
     '**재시작해도 유지되게** 설정 파일을 고치고 서버를 다시 시작해서, 지금 돌고 있는 서버도 요구 사항에 맞게 하세요. binlog 와 `server_id` 는 지금처럼 둡니다.\n\n'
     '서버를 끌 때는 `mariadb-admin shutdown`, 켤 때는 `nohup mysqld_safe >/dev/null 2>&1 &` 를 쓰고 접속될 때까지 몇 초 기다립니다.',
     '`SELECT @@binlog_format, @@binlog_row_image;` 로 지금 값을 봅니다. 같은 설정이 여러 파일에 있으면 **나중에 읽는 파일이 이깁니다**. '
     '`my_print_defaults --mysqld` 는 서버가 시작할 때 읽을 설정을 읽는 순서대로 모두 보여 줍니다. `SET GLOBAL` 은 재시작하면 사라집니다.',
     f"cat /srv/cdc/connector-req.txt\nmariadb -e 'SELECT @@binlog_format, @@binlog_row_image'\nmy_print_defaults --mysqld | grep binlog\n"
     f"sed -i 's/^binlog_format=.*/binlog_format=ROW/; s/^binlog_row_image=.*/binlog_row_image=FULL/' {CNFD}/90-repl.cnf\n"
     f"sed -i '/^binlog_format=/d' {CNFD}/95-tune.cnf    # 뒤에 읽히는 파일이 앞 설정을 덮고 있었다\n"
     "my_print_defaults --mysqld | grep binlog\n"
     "mariadb-admin shutdown; sleep 2\nnohup mysqld_safe >/dev/null 2>&1 &\nfor i in $(seq 1 60); do mariadb -e 'select 1' >/dev/null 2>&1 && break; sleep 0.5; done\n"
     "mariadb -e 'SELECT @@log_bin, @@server_id, @@binlog_format, @@binlog_row_image'\n\n"
     "# 문장(STATEMENT)이나 MIXED 로는 '어느 행이 어떻게 바뀌었는지'가 binlog 에 없을 수 있어 커넥터가 행 이벤트를 만들 수 없다\n"
     "# MINIMAL 이면 UPDATE·DELETE 이벤트에 바뀐 열과 키만 남아, 커넥터가 행 전체(before/after)를 보내지 못한다\n"
     "# 운영 중이라면 SET GLOBAL 로 먼저 바꾸고(새 세션부터 적용) 설정 파일도 같이 고쳐 둔다",
     S1,
     [chk('지금 서버가 ROW·FULL 이고 binlog·server_id 는 그대로다',
          '[ "$(mariadb -N -e "SELECT CONCAT_WS(\' \', @@log_bin, @@server_id, @@binlog_format, @@binlog_row_image)" 2>/dev/null)" = "ON 41 ROW FULL" ]'),
      chk('재시작해도 ROW·FULL 이 유지된다(설정 파일)',
          'm=$(my_print_defaults --mysqld 2>/dev/null | tr "-" "_"); '
          '[ "$(echo "$m" | grep "^__binlog_format=" | tail -1 | cut -d= -f2 | tr a-z A-Z)" = ROW ] && '
          '[ "$(echo "$m" | grep "^__binlog_row_image=" | tail -1 | cut -d= -f2 | tr a-z A-Z)" = FULL ]')])

# 2 커넥터 계정
S2 = boot(ROWCNF, "mariadb -e \"DROP USER IF EXISTS cdc@localhost; CREATE USER cdc@localhost IDENTIFIED BY 'Cdc-Read-2026'; GRANT ALL PRIVILEGES ON *.* TO cdc@localhost WITH GRANT OPTION; "
              "INSERT INTO shop.orders VALUES (1,'new',10)\"")

b.nt('CDC 커넥터 계정을 필요한 권한만으로 줄이기',
     '처음 커넥터를 붙일 때 급하게 `cdc@localhost` 계정에 **모든 권한**을 줬습니다. 커넥터는 읽기만 하므로, Debezium 문서가 요구하는 권한만 남기세요.\n\n'
     '- 남길 것: `SELECT`, `RELOAD`, `SHOW DATABASES`, `REPLICATION SLAVE`, `REPLICATION CLIENT`(전역 `*.*`)\n'
     '- 없앨 것: 그 밖의 모든 권한과 `GRANT OPTION`\n'
     '- 비밀번호(`Cdc-Read-2026`)는 그대로 두고, 계정을 지웠다 만들지 않아도 됩니다.',
     '`SHOW GRANTS FOR cdc@localhost;` 로 봅니다. `REVOKE ALL PRIVILEGES, GRANT OPTION FROM cdc@localhost;` 로 비운 뒤 필요한 것만 `GRANT ... ON *.* TO cdc@localhost;` 합니다. '
     'MariaDB 10.5 부터 `REPLICATION CLIENT` 는 `BINLOG MONITOR` 라는 이름으로 보입니다.',
     "mariadb -e 'SHOW GRANTS FOR cdc@localhost'\n"
     "mariadb -e 'REVOKE ALL PRIVILEGES, GRANT OPTION FROM cdc@localhost'\n"
     "mariadb -e 'GRANT SELECT, RELOAD, SHOW DATABASES, REPLICATION SLAVE, REPLICATION CLIENT ON *.* TO cdc@localhost'\n"
     "mariadb -e 'SHOW GRANTS FOR cdc@localhost'\nmariadb -ucdc -pCdc-Read-2026 -e 'SHOW MASTER STATUS; SELECT COUNT(*) FROM shop.orders'\n\n"
     "# REPLICATION SLAVE: binlog 를 복제본처럼 받아 가는 권한. REPLICATION CLIENT(BINLOG MONITOR): SHOW MASTER STATUS·SHOW BINARY LOGS 로 위치를 보는 권한\n"
     "# RELOAD: 처음 스냅숏 때 FLUSH TABLES WITH READ LOCK 을 쓰기 위한 권한. SELECT: 스냅숏으로 표를 읽는 권한\n"
     "# 커넥터 계정에 쓰기 권한이 있으면, 설정 실수나 계정 유출이 곧 데이터 변경으로 이어진다",
     S2,
     [chk('커넥터가 할 일(위치 보기, binlog 목록, 표 읽기)을 이 계정으로 할 수 있다',
          'mariadb -ucdc -pCdc-Read-2026 -N -e "SHOW MASTER STATUS; SHOW BINARY LOGS; SELECT COUNT(*) FROM shop.orders" >/dev/null 2>&1 && '
          'g=$(mariadb -N -e "SHOW GRANTS FOR cdc@localhost" 2>/dev/null | head -1) && for p in "SELECT" "RELOAD" "SHOW DATABASES" "REPLICATION SLAVE" "BINLOG MONITOR"; do echo "$g" | grep -q "$p" || exit 1; done'),
      chk('그 밖의 권한과 GRANT OPTION 이 없다',
          'g=$(mariadb -N -e "SHOW GRANTS FOR cdc@localhost" 2>/dev/null) && [ -n "$g" ] && '
          '[ "$(echo "$g" | grep -c "^GRANT")" = 1 ] && ! echo "$g" | grep -q "GRANT OPTION" && '
          '[ -z "$(echo "$g" | sed -n "s/^GRANT \\(.*\\) ON \\*\\.\\* TO .*/\\1/p" | tr "," "\\n" | sed "s/^ *//" | grep -v -x -e SELECT -e RELOAD -e "SHOW DATABASES" -e "REPLICATION SLAVE" -e "BINLOG MONITOR")" ]')])

# 3 binlog → 변경 이벤트
S3 = boot(ROWCNF, r'''B=$(( $(od -An -N2 -tu2 /dev/urandom | tr -d ' ') % 8000 + 1000 ))
mariadb <<SQL
INSERT INTO shop.orders VALUES ($B+1,'new',10),($B+2,'new',20),($B+3,'new',30);
INSERT INTO shop.orders_archive VALUES ($B+9,'done',5);
FLUSH BINARY LOGS;
UPDATE shop.orders SET st='paid' WHERE id IN ($B+1,$B+3);
INSERT INTO crm.orders VALUES ($B+2,'lead',0);
BEGIN; INSERT INTO shop.orders VALUES ($B+7,'new',70); ROLLBACK;
DELETE FROM shop.orders WHERE id=$B+2;
INSERT INTO shop.orders VALUES ($B+4,'new',40);
DELETE FROM shop.orders_archive WHERE id=$B+9;
FLUSH BINARY LOGS;
UPDATE shop.orders SET amt=amt+1 WHERE id=$B+4;
UPDATE crm.orders SET st='won' WHERE id=$B+2;
SQL
printf 'c %s\nc %s\nc %s\nu %s\nu %s\nd %s\nc %s\nu %s\n' $((B+1)) $((B+2)) $((B+3)) $((B+1)) $((B+3)) $((B+2)) $((B+4)) $((B+4)) > /var/tmp/.lab_ev3''')

b.nt('binlog 를 shop.orders 의 변경 이벤트로 바꾸기',
     '커넥터가 하는 일을 손으로 해 봅니다. 이 서버의 **binlog 전부**에서 `shop.orders` 표의 행 변경만 골라, 일어난 순서대로 `/tmp/changes.txt` 에 한 줄에 하나씩 쓰세요.\n\n'
     '- 형식: `연산 id` — 연산은 INSERT 면 `c`, UPDATE 면 `u`, DELETE 면 `d`, id 는 그 행의 `id`(첫 번째 열)\n'
     '- 여러 행을 한 문장으로 바꿨으면 행마다 한 줄\n'
     '- 다른 DB 의 같은 이름 표, 이름이 비슷한 다른 표는 넣지 않습니다.',
     '`SHOW BINARY LOGS;` 로 파일 목록을 봅니다(binlog 는 `/var/lib/mysql/` 에 있습니다). 행 이벤트는 `mariadb-binlog -v --base64-output=DECODE-ROWS 파일...` 로 읽으면 '
     '`### INSERT INTO \\`shop\\`.\\`orders\\`` 다음 줄들에 `@1=...` 처럼 열 번호로 값이 나옵니다. UPDATE 는 `WHERE`(바뀌기 전) 쪽의 `@1` 을 쓰면 됩니다. '
     '롤백한 트랜잭션은 binlog 에 남지 않습니다.',
     "mariadb -e 'SHOW BINARY LOGS'\ncd /var/lib/mysql\n"
     "mariadb-binlog -v --base64-output=DECODE-ROWS $(sed 's#.*/##' mysql-bin.index) \\\n  | " + AWK + " > /tmp/changes.txt\ncat /tmp/changes.txt\n\n"
     "# 행 이벤트에는 열 이름이 없고 순서(@1, @2 ...)만 있다. 커넥터는 표 구조를 따로 기억해 두고 이름을 붙인다(그래서 스키마 변경 기록이 따로 필요하다)\n"
     "# 파일이 바뀌어도(FLUSH BINARY LOGS, 재시작, 크기 초과) 순서는 mysql-bin.index 에 적힌 순서다",
     S3,
     [chk('shop.orders 의 변경만 순서대로 담겼다',
          '[ -f /tmp/changes.txt ] && [ "$(sed "s/[[:space:]]*$//" /tmp/changes.txt | grep -v "^$")" = "$(cat /var/tmp/.lab_ev3)" ]')])

# 4 저장된 위치부터 이어 읽기
S4 = boot(ROWCNF, r'''B=$(( $(od -An -N2 -tu2 /dev/urandom | tr -d ' ') % 8000 + 1000 ))
q() { mariadb -e "$1"; }
q "INSERT INTO shop.orders VALUES ($B+1,'new',10),($B+2,'new',20)"
q "FLUSH BINARY LOGS"
q "UPDATE shop.orders SET st='paid' WHERE id=$B+1"
q "INSERT INTO shop.orders VALUES ($B+3,'new',30)"
set -- $(mariadb -N -e 'SHOW MASTER STATUS')
printf '{"file":"%s","pos":%s,"server_id":41}\n' "$1" "$2" > /srv/cdc/offset.json
q "DELETE FROM shop.orders WHERE id=$B+2"
q "UPDATE shop.orders SET amt=amt*2 WHERE id IN ($B+1,$B+3)"
q "FLUSH BINARY LOGS"
q "INSERT INTO crm.orders VALUES ($B+5,'lead',0)"
q "INSERT INTO shop.orders VALUES ($B+4,'new',40)"
printf 'd %s\nu %s\nu %s\nc %s\n' $((B+2)) $((B+1)) $((B+3)) $((B+4)) > /var/tmp/.lab_ev4''')

b.nt('커넥터가 저장해 둔 위치부터 이어 읽기',
     '커넥터가 죽었다가 다시 떴습니다. 커넥터는 마지막으로 처리를 마친 binlog 위치를 `/srv/cdc/offset.json` 에 저장해 두었고, 그 **다음 변경부터** 이어 보내야 합니다.\n\n'
     '저장된 위치 이후에 일어난 `shop.orders` 의 행 변경만, 앞 문제와 같은 형식(`연산 id`, 일어난 순서, 한 줄에 하나)으로 `/tmp/resume.txt` 에 쓰세요. '
     '이미 보낸 변경이 다시 들어가면 안 되고, 빠지는 변경도 없어야 합니다.',
     '`offset.json` 의 `file` 은 binlog 파일 이름, `pos` 는 그 파일 안의 바이트 위치입니다. `mariadb-binlog --start-position=위치 그파일 그다음파일...` 처럼 주면 '
     '**첫 파일에만** 시작 위치가 적용되고 뒤 파일은 처음부터 읽습니다. 저장된 파일보다 앞선 파일은 읽지 않습니다.',
     "cat /srv/cdc/offset.json\nf=$(sed 's/.*\"file\":\"\\([^\"]*\\)\".*/\\1/' /srv/cdc/offset.json); p=$(sed 's/.*\"pos\":\\([0-9]*\\).*/\\1/' /srv/cdc/offset.json)\n"
     "cd /var/lib/mysql\nfiles=$(sed 's#.*/##' mysql-bin.index | sed -n \"/^$f\\$/,\\$p\")\necho $files\n"
     "mariadb-binlog -v --base64-output=DECODE-ROWS --start-position=$p $files \\\n  | " + AWK + " > /tmp/resume.txt\ncat /tmp/resume.txt\n\n"
     "# 커넥터는 트랜잭션 경계(커밋이 끝난 곳)의 위치나 GTID 를 저장한다. 처리 도중 죽으면 마지막 커밋부터 다시 보내므로, 받는 쪽은 같은 이벤트가 두 번 올 수 있다고 가정한다\n"
     "# 저장된 파일이 보관 기간이 지나 지워졌다면 이어 읽을 수 없다. 그때는 스냅숏부터 다시 해야 하니, binlog 보관 기간은 커넥터가 멈출 수 있는 시간보다 길게 둔다",
     S4,
     [chk('저장된 위치 이후의 shop.orders 변경만 순서대로 담겼다',
          '[ -f /tmp/resume.txt ] && [ "$(sed "s/[[:space:]]*$//" /tmp/resume.txt | grep -v "^$")" = "$(cat /var/tmp/.lab_ev4)" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''cat /srv/cdc/connector-req.txt
mariadb -e 'SELECT @@binlog_format, @@binlog_row_image'

# binlog_format 이 두 번 나온다. 어느 파일에 적혀 있는지 찾는다
my_print_defaults --mysqld | grep binlog
grep -r binlog_format /etc/mysql

# 행 단위(ROW)로, 바뀐 열만이 아니라 행 전체(FULL)를 남기게 한다
```edit /etc/mysql/mariadb.conf.d/90-repl.cnf
 server_id=41
-binlog_format=STATEMENT
-binlog_row_image=MINIMAL
+binlog_format=ROW
+binlog_row_image=FULL
```

# 뒤에 읽히는 이 파일이 앞의 설정을 덮고 있었다. 이 줄을 지운다
```edit /etc/mysql/mariadb.conf.d/95-tune.cnf
 max_connections=200
-binlog_format=MIXED
```

my_print_defaults --mysqld | grep binlog
mariadb-admin shutdown; sleep 2; nohup mysqld_safe >/dev/null 2>&1 & sleep 8; mariadb -e 'SELECT @@log_bin, @@server_id, @@binlog_format, @@binlog_row_image'

# 문장(STATEMENT)이나 MIXED 로는 '어느 행이 어떻게 바뀌었는지'가 binlog 에 없을 수 있어 커넥터가 행 이벤트를 만들 수 없다
# MINIMAL 이면 UPDATE·DELETE 이벤트에 바뀐 열과 키만 남아, 커넥터가 행 전체(before/after)를 보내지 못한다
# 운영 중이라면 SET GLOBAL 로 먼저 바꾸고(새 세션부터 적용) 설정 파일도 같이 고쳐 둔다''',
    3: EX + '''# binlog 파일을 순서대로 읽어, shop.orders 의 행 이벤트마다 아래 두 줄까지 본다. @1 이 첫 번째 열(id)이다
cd /var/lib/mysql; mariadb-binlog -v --base64-output=DECODE-ROWS mysql-bin.00000? | grep -A2 '^### .*`shop`.`orders`$'

# INSERT INTO 는 c, UPDATE 는 u, DELETE FROM 은 d 로 바꿔 나온 순서대로 적는다

cat > /tmp/changes.txt <<'EOF'
c 2223
c 2224
c 2225
u 2223
u 2225
d 2224
c 2226
u 2226
EOF

# 행 이벤트에는 열 이름이 없고 순서(@1, @2 ...)만 있다. 커넥터는 표 구조를 따로 기억해 두고 이름을 붙인다(그래서 스키마 변경 기록이 따로 필요하다)
# 파일이 바뀌어도(FLUSH BINARY LOGS, 재시작, 크기 초과) 순서는 mysql-bin.index 에 적힌 순서다''',
    4: EX + '''cat /srv/cdc/offset.json
mariadb -e 'SHOW BINARY LOGS'

# 저장된 파일부터 마지막 파일까지 읽는다. --start-position 은 첫 파일에만 적용된다
cd /var/lib/mysql; mariadb-binlog -v --base64-output=DECODE-ROWS --start-position=886 mysql-bin.000002 mysql-bin.000003 | grep -A2 '^### .*`shop`.`orders`$'

cat > /tmp/resume.txt <<'EOF'
d 1004
u 1003
u 1005
c 1006
EOF

# 커넥터는 트랜잭션 경계(커밋이 끝난 곳)의 위치나 GTID 를 저장한다. 처리 도중 죽으면 마지막 커밋부터 다시 보내므로, 받는 쪽은 같은 이벤트가 두 번 올 수 있다고 가정한다
# 저장된 파일이 보관 기간이 지나 지워졌다면 이어 읽을 수 없다. 그때는 스냅숏부터 다시 해야 하니, binlog 보관 기간은 커넥터가 멈출 수 있는 시간보다 길게 둔다''',
})

if __name__ == '__main__':
    preview(b)
