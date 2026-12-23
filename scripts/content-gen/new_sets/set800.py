import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 800: MariaDB 백업·복구 실습 3 (단원 74 "백업·복구와 복제" 의 세 번째 실습 짝). 방향(사용자 결정): SQL 을 쓰는 연습이 아니라, 사고 압박 속에서
# "이 백업·복제본으로 정말 되살릴 수 있나, 어디서 어긋났나"를 서버의 실제 상태에서 읽고 가장 작은 변경으로 고치는 판단을 훈련한다.
# 한 컨테이너에 mariadbd 두 개(primary 3307 / replica 3308, 둘 다 127.0.0.1 과 유닉스 소켓만)를 띄우는 562 의 방식을 쓴다. mariadb-backup 은 이 이미지에 없다.
# 비교한 세트(데이터베이스 분야 터미널·퀴즈 전체 + 단원 74 퀴즈 59·91·109·414·415·508·514·562·634 + 실습 짝 742·772 + 768 의 복제 지연 읽기 + 형제 세트 set794~799):
#  - 109(덤프·gzip·삭제 DB 복구·표 하나만 복구·행 수 검증), 508(binlog 위치/시각 재생·둘로 나뉜 binlog), 514(DROP 한 표 복구·복제 1062/1032), 562(복제 구성·1062 원인 제거·IO 오류),
#    742(최소 권한 계정·구조만 덤프·DB 하나만 복원·지운 행 일부만 복원·문제 문장 건너뛰기·변경 전 값·실패한 밤의 백업·숨긴 비밀번호), 772(어긋난 백업·번호 겹침·위치 없는 백업·끊긴 binlog·한글·백업에 없는 표·시각),
#    707(계정 이전·구조만 덤프·온전한 덤프 고르기), 727(DEFINER·max_allowed_packet), 768(복제 지연 상태 출력 읽기), 564(Redis 복제)
#  - 단원 74 퀴즈의 개념(복제 필드·dump 필수 옵션·PITR 순서·GTID·반동기)은 이 세트에서 실제 서버로 다룬다.
# 이 세트의 새 각도 (각 도구·상황을 DB 에서 질의해 확인했다: MASTER_DELAY / UNTIL / MASTER_GTID_WAIT / sql_log_bin / all-databases 모두 터미널 과제에 없음):
#  1 백업은 매일 성공인데 이번 주에 만든 DB 가 빠져 있다: 스크립트가 DB 이름을 적어 두었다. 앞으로 만들 DB 까지 담기게 고친다 (742:2 는 표 하나를 구조만, 772:1 은 시점 불일치, 707 은 구조만 덤프. '목록에서 빠진 DB' 는 없다)
#  2 쓰기가 계속되는 primary 에서 빈 replica 를 덤프로 만든다: 덤프와 binlog 위치가 같은 시점이어야 빠지거나 겹치는 행이 없다 (562 는 갓 만든 서버라 위치 4 부터, 91 은 dump 에서 위치를 읽기만 한다)
#  3 지연 복제본으로 실수 삭제 되돌리기: replica 를 사고 직전까지만 진행시켜 멈추고 거기서 지운 행을 꺼낸다 (742:4·772 는 백업+binlog, 지연 복제본·UNTIL 은 없다. 그냥 읽으면 옛 상태라 어긋난다)
#  4 주문 직후 replica 에서 읽으면 비어 나온다: GTID 로 그 쓰기까지 따라잡기를 기다린다 (768:23 은 상태 출력 분류, 읽기 일관성 실습 없음)
#  5 복원 연습을 primary 에 하되 replica 로 퍼뜨리지 않는다: 연습용 복원이 복제 스트림을 타지 않게 한다 (742·772 의 복원은 모두 복제와 무관한 단일 서버)
#  6 replica 에서 뜨는 백업이 낡은 데이터를 '성공'으로 남긴다: SQL 스레드가 멈추면 지연이 숫자가 아니라 NULL 이다 (742:7 은 덤프 자체가 실패하는 밤, 이쪽은 덤프는 성공하는데 낡은 밤)
# 객관식(지연 복제본의 보호 창을 넘긴 사고), 빈칸(복제 지연 설정 단위), 순서(옛 primary 가 살아 있을 때의 계획된 전환 순서)
# 채점: 학습자 스크립트·앱은 권한을 좁힌 OS 사용자 nobody(MariaDB unix_socket 계정)로 timeout 을 씌워 실행하고, 복원 채점은 임시 DB 에만 권한이 있는 계정으로 한다.
#  채점기는 기대값을 학습자가 읽을 수 있는 파일에 두지 않는다(모두 채점 스크립트 안의 값이거나 서버의 실제 상태). 점검마다 바꾼 설정(복제 지연·스레드)은 끝에 되돌린다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

P = "mariadb -S /tmp/r1/mysql.sock"
R = "mariadb -S /tmp/r2/mysql.sock"
DOWN2 = ("pkill -f '^sh /opt/lab/app_writer.sh' >/dev/null 2>&1; rm -f /var/tmp/.aw.pid; mariadb-admin shutdown >/dev/null 2>&1; "
         "for n in 1 2; do mariadb-admin -S /tmp/r$n/mysql.sock shutdown >/dev/null 2>&1; done; "
         "for i in $(seq 1 40); do [ -S /tmp/r1/mysql.sock ] || [ -S /tmp/r2/mysql.sock ] || [ -S /run/mysqld/mysqld.sock ] || break; sleep 0.5; done; "
         "pkill mysqld_safe >/dev/null 2>&1; pkill mariadbd >/dev/null 2>&1; sleep 0.5; rm -rf /tmp/r1 /tmp/r2 /srv/backup /opt/lab; mkdir -p /srv/backup /opt/lab; chmod 777 /srv/backup")
UP2 = ("for n in 1 2; do d=/tmp/r$n; mkdir -p $d; chown mysql:mysql $d; mariadb-install-db --user=mysql --datadir=$d/data --auth-root-authentication-method=normal --skip-test-db >/dev/null 2>&1; "
       "printf \"[mysqld]\\ndatadir=$d/data\\nsocket=$d/mysql.sock\\npid-file=$d/mysql.pid\\nport=330$((6+n))\\nbind-address=127.0.0.1\\nserver-id=$n\\nlog-bin=$d/binlog\\nrelay-log=$d/relay\\nlog-error=$d/error.log\\nuser=mysql\\ninnodb_buffer_pool_size=16M\\ninnodb_log_file_size=8M\\nperformance_schema=OFF\\n\" > $d/my.cnf; "
       "chown mysql:mysql $d/my.cnf; nohup mariadbd --defaults-file=$d/my.cnf >/dev/null 2>&1 & done; "
       "for n in 1 2; do for i in $(seq 1 60); do mariadb -S /tmp/r$n/mysql.sock -e 'select 1' >/dev/null 2>&1 && break; sleep 0.5; done; done")
BASE2 = DOWN2 + "; " + UP2
REPL = "CREATE USER 'repl'@'127.0.0.1' IDENTIFIED BY 'replpw'; GRANT REPLICATION SLAVE ON *.* TO 'repl'@'127.0.0.1';"
CHG = R + " -e \"CHANGE MASTER TO MASTER_HOST='127.0.0.1', MASTER_PORT=3307, MASTER_USER='repl', MASTER_PASSWORD='replpw', MASTER_USE_GTID=slave_pos; START SLAVE\""
# primary 의 마지막 GTID 까지 replica 가 따라잡을 때까지 기다린다 (최대 15초)
SYNC = P + " -N -e 'SELECT @@gtid_binlog_pos' > /tmp/.gp; " + R + " -N -e \"SELECT MASTER_GTID_WAIT('$(cat /tmp/.gp)', 15)\" >/dev/null 2>&1; rm -f /tmp/.gp"
APPUSER = lambda sock, grants: f"mariadb -S {sock} -e \"SET sql_log_bin=0; DROP USER IF EXISTS 'nobody'@'localhost'; CREATE USER 'nobody'@'localhost' IDENTIFIED VIA unix_socket; {grants} GRANT USAGE ON *.* TO 'nobody'@'localhost' IDENTIFIED VIA unix_socket WITH MAX_STATEMENT_TIME 15\""
SS = 'ss() { ' + R + " -e 'SHOW SLAVE STATUS\\G' | sed -n \"s/^ *$1: //p\"; }"
def sqlrun(sock, sql, db=''):
    return put('/srv/.lab_setup.sql', sql) + f"; mariadb -S {sock} --default-character-set=utf8mb4 {db} < /srv/.lab_setup.sql; rm -f /srv/.lab_setup.sql"
def grader(code, args=''):
    """긴 채점 스크립트는 파일로 풀어 실행하고 지운다 (셸 따옴표가 겹치지 않게)"""
    return put('/tmp/.g.sh', code) + f"; sh /tmp/.g.sh {args}; r=$?; rm -f /tmp/.g.sh /tmp/.g_*; [ $r = 0 ]"

b = SetBuilder(800, 'MariaDB 백업·복구 실습 3: 빠진 데이터베이스, 쓰기 중인 primary 에서 replica 만들기, 지연 복제본으로 되돌리기, 복제 지연 뒤 읽기, 퍼지지 않는 복원 연습, 낡은 백업',
               '사고 압박 속에서 백업과 복제본을 믿어도 되는지 판단합니다. 백업 대상에서 빠진 데이터베이스를 찾고, 쓰기가 계속되는 primary 에서 덤프로 replica 를 만들고, 일부러 늦게 따라오게 해 둔 replica 로 지운 데이터를 사고 직전 모습으로 되살리고, 복제 지연이 있어도 방금 쓴 값을 정확히 읽고, 복원 연습이 replica 로 번지지 않게 하고, 낡은 replica 에서 뜬 백업이 성공으로 남지 않게 막습니다.',
               'linux-db', '데이터베이스', 74, 90, '🛟',
               [{"title": "mariadb-dump", "url": "https://mariadb.com/kb/en/mariadb-dump/"}, {"title": "CHANGE MASTER TO", "url": "https://mariadb.com/kb/en/change-master-to/"},
                {"title": "MASTER_GTID_WAIT", "url": "https://mariadb.com/kb/en/master_gtid_wait/"}, {"title": "SET sql_log_bin", "url": "https://mariadb.com/kb/en/set-sql_log_bin/"}], 800)

# ---------------------------------------------------------------- 1 이번 주에 만든 DB 가 백업에 없다
NIGHTLY1 = """#!/bin/sh
# 매일 밤 도는 백업. 결과는 /srv/backup/nightly.sql
mariadb-dump --single-transaction --databases shop crm wiki > /srv/backup/nightly.sql
"""
T1_SQL = ("DROP DATABASE IF EXISTS shop; DROP DATABASE IF EXISTS crm; DROP DATABASE IF EXISTS wiki; DROP DATABASE IF EXISTS billing; "
          "CREATE DATABASE shop; USE shop; CREATE TABLE shop.customers (id INT PRIMARY KEY, name VARCHAR(20) NOT NULL) ENGINE=InnoDB; INSERT INTO shop.customers SELECT seq, CONCAT('cust', seq) FROM seq_1_to_40; "
          "CREATE TABLE shop.orders (id INT PRIMARY KEY, customer_id INT NOT NULL, amount INT NOT NULL) ENGINE=InnoDB; INSERT INTO shop.orders SELECT seq, 1 + seq % 40, 100 + seq FROM seq_1_to_120; "
          "CREATE DATABASE crm; CREATE TABLE crm.contacts (id INT PRIMARY KEY, email VARCHAR(40) NOT NULL) ENGINE=InnoDB; INSERT INTO crm.contacts SELECT seq, CONCAT('c', seq, '@example.com') FROM seq_1_to_30; "
          "CREATE DATABASE wiki; CREATE TABLE wiki.pages (id INT PRIMARY KEY, title VARCHAR(30) NOT NULL) ENGINE=InnoDB; INSERT INTO wiki.pages SELECT seq, CONCAT('page', seq) FROM seq_1_to_20; "
          "CREATE DATABASE billing; CREATE TABLE billing.invoices (id INT PRIMARY KEY, order_id INT NOT NULL, total INT NOT NULL) ENGINE=InnoDB; INSERT INTO billing.invoices SELECT seq, seq, 200 + seq FROM seq_1_to_25; "
          "CREATE TABLE billing.refunds (id INT PRIMARY KEY, invoice_id INT NOT NULL) ENGINE=InnoDB; INSERT INTO billing.refunds SELECT seq, seq FROM seq_1_to_5; "
          "CREATE USER IF NOT EXISTS 'nobody'@'localhost' IDENTIFIED VIA unix_socket; GRANT SELECT, SHOW VIEW, TRIGGER, EVENT, LOCK TABLES, PROCESS, EXECUTE ON *.* TO 'nobody'@'localhost'; "
          "GRANT USAGE ON *.* TO 'nobody'@'localhost' IDENTIFIED VIA unix_socket WITH MAX_STATEMENT_TIME 10;")
T1_SETUP = (DOWN2 + "; " + DBUP + "; " + sqlrun('/run/mysqld/mysqld.sock', T1_SQL) + "; " + put('/srv/backup/nightly.sh', NIGHTLY1) + "; sh /srv/backup/nightly.sh; " + CLEAN)
T1_G = r"""t=$(date +%s)
DBS="shop crm wiki billing"
ROOT="mariadb --default-character-set=utf8mb4"
$ROOT -e "DROP DATABASE IF EXISTS team_$t; CREATE DATABASE team_$t; CREATE TABLE team_$t.notes (id INT PRIMARY KEY, body VARCHAR(20)); INSERT INTO team_$t.notes VALUES (1,'n$t'),(2,'m$t')"
cp /srv/backup/nightly.sh /tmp/.g_nightly.sh; chmod 755 /tmp/.g_nightly.sh
[ -f /srv/backup/nightly.sql ] && cp /srv/backup/nightly.sql /tmp/.g_keep.sql
cleanup() { for d in $DBS team_$t; do $ROOT -e "DROP DATABASE IF EXISTS z800_$d"; done; $ROOT -e "DROP DATABASE IF EXISTS team_$t; DROP USER IF EXISTS 'chk800'@'localhost'"; if [ -f /tmp/.g_keep.sql ]; then cp /tmp/.g_keep.sql /srv/backup/nightly.sql; else rm -f /srv/backup/nightly.sql; fi; }
rm -f /srv/backup/nightly.sql
(cd /tmp; su -s /bin/sh nobody -c "timeout 12 sh /tmp/.g_nightly.sh" >/dev/null 2>&1; echo $? > /tmp/.g_rc)
rc=$(cat /tmp/.g_rc)
restore() {  # $1=DB 이름. 덤프의 해당 DB 구간만 잘라, 임시 DB(z800_ 로 시작하는 DB 에만 권한이 있는 계정)에 푼다
  awk -v d="$1" '/^-- Current Database: `/{p=($0=="-- Current Database: `" d "`")} p' /srv/backup/nightly.sql | grep -v -i -E '^(/\*![0-9]+ )?(CREATE|DROP) DATABASE|^USE |^[[:space:]]*(\\|system[[:space:]]|source[[:space:]]|![[:space:]]|\.[[:space:]])|;[[:space:]]*\\[!.a-z]' > /tmp/.g_sec.sql
  [ -s /tmp/.g_sec.sql ] || return 1
  $ROOT -e "DROP DATABASE IF EXISTS z800_$1; CREATE DATABASE z800_$1" || return 1
  mariadb --force --default-character-set=utf8mb4 -u chk800 -pCk-800x z800_$1 < /tmp/.g_sec.sql >/dev/null 2>&1
  for tb in $($ROOT -N -e "SELECT table_name FROM information_schema.tables WHERE table_schema='$1' ORDER BY 1"); do
    a=$($ROOT -N -e "CHECKSUM TABLE $1.$tb" | cut -f2); c=$($ROOT -N -e "CHECKSUM TABLE z800_$1.$tb" | cut -f2)
    [ -n "$a" ] && [ "$a" != NULL ] && [ "$a" = "$c" ] || return 1
  done
  return 0
}
$ROOT -e "DROP USER IF EXISTS 'chk800'@'localhost'; CREATE USER 'chk800'@'localhost' IDENTIFIED BY 'Ck-800x'; GRANT ALL ON \`z800\_%\`.* TO 'chk800'@'localhost'; GRANT USAGE ON *.* TO 'chk800'@'localhost' WITH MAX_STATEMENT_TIME 5" >/dev/null 2>&1
res=1
case $1 in
1) [ "$rc" = 0 ] && [ -s /srv/backup/nightly.sql ] && res=0;;
2) ok=1; [ "$rc" = 0 ] && for d in $DBS; do restore $d || ok=0; done; [ "$ok" = 1 ] && [ "$rc" = 0 ] && res=0;;
3) [ "$rc" = 0 ] && restore team_$t && res=0;;
esac
cleanup
exit $res
"""
b.nt('매일 밤 백업은 성공인데, 이번 주에 만든 데이터베이스가 복원 연습에 없다',
     '야간 백업 스크립트 `/srv/backup/nightly.sh` 가 `/srv/backup/nightly.sql` 을 만듭니다(`cat` 으로 열어 보세요). 매일 밤 오류 없이 끝나는데, 오늘 복원 연습을 하던 담당자가 "**백업 파일에 없는 데이터베이스가 있다**"고 합니다. 서버에는 `shop`, `crm`, `wiki` 말고도 데이터베이스가 더 있습니다.\n\n'
     '원인을 찾아 스크립트를 고치세요. 앞으로 **누가 새 데이터베이스를 만들어도** 스크립트를 다시 고치지 않고 백업에 들어가야 합니다. 스크립트 경로와 결과 파일 경로는 그대로 둡니다.\n\n'
     '채점은 읽기 권한만 가진 `nobody` 계정으로 스크립트를 돌린 뒤, 결과 파일을 **임시 데이터베이스에 복원**해서 표 내용을 서버의 원본과 견줍니다. 채점 때 새 데이터베이스가 하나 더 만들어집니다. (서버 시스템 데이터베이스는 견주지 않습니다.)',
     '백업 파일에 어떤 데이터베이스가 들어 있는지 파일 안의 표지 줄로 세어 보고, 서버의 데이터베이스 목록과 견줘 보세요. 스크립트가 백업할 데이터베이스를 어떻게 정하는지가 핵심입니다.',
     "cat /srv/backup/nightly.sh\nmariadb -N -e 'SHOW DATABASES'\ngrep '^-- Current Database' /srv/backup/nightly.sql      # shop crm wiki 만 있다\n"
     "cat > /srv/backup/nightly.sh <<'EOF'\n#!/bin/sh\n# 매일 밤 도는 백업. 결과는 /srv/backup/nightly.sql\nmariadb-dump --single-transaction --all-databases > /srv/backup/nightly.sql\nEOF\n"
     "sh /srv/backup/nightly.sh\ngrep '^-- Current Database' /srv/backup/nightly.sql\n\n"
     "# --databases 뒤에 이름을 적어 두면 그 이름들만 담긴다. 새 데이터베이스는 누군가 스크립트에 이름을 보태기 전까지 빠진다. 그래도 파일은 멀쩡하게 만들어지고 종료 코드도 0 이라서, 복원 연습을 해 보기 전에는 알 수 없다. "
     "--all-databases 는 서버에 있는 데이터베이스를 모두 담는다(information_schema 와 performance_schema 는 담지 않으며, mysql 시스템 데이터베이스는 계정·권한까지 담긴다). "
     "시스템 데이터베이스를 빼고 싶으면 SHOW DATABASES 결과에서 이름을 걸러 --databases 에 넘기면 된다. 어느 쪽이든 새 데이터베이스는 이름을 적지 않아도 따라 들어온다",
     T1_SETUP,
     [chk('스크립트가 오류 없이 끝나고 백업 파일이 만들어진다', grader(T1_G, '1')), chk('원래 있던 데이터베이스가 모두 온전하게 복원된다', grader(T1_G, '2')),
      chk('스크립트를 고치지 않아도 나중에 생긴 데이터베이스가 백업에 담긴다', grader(T1_G, '3'))])

# ---------------------------------------------------------------- 2 쓰기 중인 primary 에서 replica 만들기
WRITER2 = """#!/bin/sh
# 주문 앱: 주문을 넣고 고객의 주문 수를 올린다 (멈추면 안 되는 서비스)
trap 'mariadb -S /tmp/r1/mysql.sock -e "SET sql_log_bin=0; INSERT INTO appmeta.paused VALUES (NOW(3))"' CONT
i=0
while :; do
  i=$((i+1)); c=$((i%50+1))
  mariadb -S /tmp/r1/mysql.sock -e "START TRANSACTION; INSERT INTO shop.orders (customer_id, amount) VALUES ($c, $((i%97+10))); UPDATE shop.customers SET orders_cnt=orders_cnt+1 WHERE id=$c; COMMIT" >/dev/null 2>&1
  sleep 0.05
done
"""
T2_SQL = ("SET sql_log_bin=0; " + REPL + " CREATE DATABASE appmeta; CREATE TABLE appmeta.paused (at DATETIME(3)); CREATE DATABASE shop; USE shop; CREATE TABLE customers (id INT PRIMARY KEY, name VARCHAR(20) NOT NULL, orders_cnt INT NOT NULL DEFAULT 0) ENGINE=InnoDB; "
          "CREATE TABLE orders (id INT AUTO_INCREMENT PRIMARY KEY, customer_id INT NOT NULL, amount INT NOT NULL, ts TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP(3)) ENGINE=InnoDB; "
          "INSERT INTO customers SELECT seq, CONCAT('cust', seq), 0 FROM seq_1_to_50; INSERT INTO orders (customer_id, amount) SELECT 1 + seq % 50, 100 + seq FROM seq_1_to_30000;")
T2_SETUP = (BASE2 + "; " + sqlrun('/tmp/r1/mysql.sock', T2_SQL) + "; " + P + " -e 'FLUSH BINARY LOGS'; " + put('/opt/lab/app_writer.sh', WRITER2) +
            "; setsid sh /opt/lab/app_writer.sh </dev/null >/dev/null 2>&1 & echo $! > /var/tmp/.aw.pid; sleep 2; " + CLEAN)
T2_G = r"""P="mariadb -S /tmp/r1/mysql.sock"; R="mariadb -S /tmp/r2/mysql.sock"
ss() { $R -e 'SHOW SLAVE STATUS\G' 2>/dev/null | sed -n "s/^ *$1: //p"; }
case $1 in
1) pgrep -f '^sh /opt/lab/app_writer.sh' >/dev/null || exit 1
   a=$($P -N -e 'SELECT MAX(id) FROM shop.orders'); sleep 1; b=$($P -N -e 'SELECT MAX(id) FROM shop.orders'); [ "$b" -gt "$a" ]
   ;;
2) g=$($P -N -e 'SELECT COALESCE(MAX(d),0) FROM (SELECT TIMESTAMPDIFF(MICROSECOND, LAG(ts) OVER (ORDER BY id), ts) d FROM shop.orders WHERE id > 30000 AND ts > (SELECT MIN(ts) + INTERVAL 15 SECOND FROM shop.orders WHERE id > 30000)) x')
   [ "$g" -le 3000000 ] && [ "$($P -N -e 'SELECT COUNT(*) FROM appmeta.paused')" = 0 ] && [ "$(ss Slave_IO_Running)" = Yes ] && [ "$(ss Slave_SQL_Running)" = Yes ] && [ "$(ss Last_SQL_Errno)" = 0 ] && [ "$(ss Last_IO_Errno)" = 0 ] && [ "$(ss Master_Port)" = 3307 ];;
3) pgrep -f '^sh /opt/lab/app_writer.sh' >/dev/null || exit 1
   for i in 1 2 3 4 5 6 7 8 9 10; do
     M=$($R -N -e 'SELECT MAX(id) FROM shop.orders' 2>/dev/null)
     q="SELECT COUNT(*), SUM(amount), BIT_XOR(CRC32(CONCAT(id,'-',customer_id,'-',amount))) FROM shop.orders WHERE id <= $M"
     a=$($P -N -e "$q" 2>/dev/null); c=$($R -N -e "$q" 2>/dev/null)
     k=$($R -N -e "SELECT (SELECT SUM(orders_cnt) FROM shop.customers) = (SELECT COUNT(*) FROM shop.orders WHERE id > 30000 AND id <= $M)" 2>/dev/null)
     [ -n "$M" ] && [ -n "$a" ] && [ "$a" = "$c" ] && [ "$k" = 1 ] && exit 0; sleep 0.5; done; exit 1;;
esac
"""
b.nt('쓰기가 한창인 primary 에 비어 있는 replica 를 붙여야 한다',
     'primary(소켓 `/tmp/r1/mysql.sock`, 포트 3307)의 `shop` 에서는 주문 앱(`/opt/lab/app_writer.sh`)이 **지금도 계속** 주문을 넣고 고객의 주문 수를 올리고 있습니다. 앱은 멈출 수 없습니다. '
     '새 replica(소켓 `/tmp/r2/mysql.sock`, 포트 3308)는 데이터가 하나도 없는 서버입니다. primary 의 binlog 에는 `shop` 을 처음 만든 기록이 없어서, binlog 만 처음부터 읽어서는 데이터를 만들 수 없습니다. '
     '복제 계정은 `repl` / `replpw` 입니다(primary 주소 `127.0.0.1`, 포트 3307).\n\n'
     'replica 를 `shop` 이 채워진 채로 primary 를 따라가게 하세요. **빠지거나 두 번 들어간 행 없이** 두 서버의 `customers`·`orders` 가 같아져야 합니다. 앱을 멈추거나 느리게 하지 않습니다(채점은 앱이 계속 쓰고 있는지, 주문 사이에 3초 넘는 끊김이 없었는지, 앱을 잠시 멈췄다 되살린 적이 없는지도 봅니다).',
     '"어디부터 이어서 받을지"를 replica 에 알려 줘야 합니다. 덤프의 내용과 그 위치가 **같은 순간**이어야 하는데, `mariadb-dump --help` 에서 위치를 덤프 안에 적어 주는 옵션과 읽는 동안 한 시점을 유지하는 옵션을 찾아보세요.',
     "mariadb-dump -S /tmp/r1/mysql.sock --single-transaction --master-data=2 --databases shop > /tmp/full.sql\n"
     "grep -m1 'CHANGE MASTER' /tmp/full.sql       # -- CHANGE MASTER TO MASTER_LOG_FILE='binlog.000002', MASTER_LOG_POS=...\n"
     "mariadb -S /tmp/r2/mysql.sock < /tmp/full.sql\n"
     "F=$(grep -m1 'CHANGE MASTER' /tmp/full.sql | sed \"s/.*LOG_FILE='\\([^']*\\)'.*/\\1/\"); POS=$(grep -m1 'CHANGE MASTER' /tmp/full.sql | sed 's/.*LOG_POS=\\([0-9]*\\).*/\\1/')\n"
     "mariadb -S /tmp/r2/mysql.sock -e \"CHANGE MASTER TO MASTER_HOST='127.0.0.1', MASTER_PORT=3307, MASTER_USER='repl', MASTER_PASSWORD='replpw', MASTER_LOG_FILE='$F', MASTER_LOG_POS=$POS; START SLAVE\"\n"
     "sleep 2; mariadb -S /tmp/r2/mysql.sock -e 'SHOW SLAVE STATUS\\G' | grep -E 'Running|Behind'\n\n"
     "# --single-transaction 은 덤프를 한 시점의 스냅샷으로 읽고, --master-data=2 는 그 스냅샷과 같은 순간의 binlog 파일·위치를 주석으로 적는다. 그 위치부터 이어 받으면 덤프에 이미 들어 있는 변경은 건너뛰고 그 뒤의 변경만 한 번씩 적용된다. "
     "덤프를 뜬 뒤에 SHOW MASTER STATUS 로 위치를 따로 읽으면 그 사이의 주문이 빠지거나(늦게 읽을 때) 두 번 들어간다(빨리 읽을 때). 처음(위치 4)부터 읽으면 표가 없어서 바로 멈춘다. "
     "--gtid 로 덤프를 떠서 MASTER_USE_GTID=slave_pos 로 잇는 방법도 같은 원리다",
     T2_SETUP,
     [chk('앱이 멈추지 않고 계속 주문을 넣고 있다', grader(T2_G, '1')), chk('주문 앱을 멈췄다 되살린 적이 없고 3초 넘게 끊긴 적도 없으며 replica 의 두 복제 스레드가 오류 없이 돌고 있다', grader(T2_G, '2')),
      chk('주문 앱이 큰 끊김 없이 돌았고 두 서버의 주문·고객 내용이 같다', grader(T2_G, '3'))])

# ---------------------------------------------------------------- 3 지연 복제본으로 지운 쿠폰 되살리기
def coupon_model():
    campaign = lambda i: {1: 'spring', 2: 'summer', 0: 'autumn'}[i % 3]
    rows = {i: ['C%03d' % i, campaign(i), 'issued'] for i in range(1, 31)}
    for c in ('C001', 'C004', 'C010'):
        for k, v in rows.items():
            if v[0] == c: v[2] = 'used'
    for c in ('C007', 'C013'):
        for k in [k for k, v in rows.items() if v[0] == c]: del rows[k]
    rows[31] = ['C031', 'spring', 'issued']; rows[32] = ['C032', 'spring', 'issued']
    deleted = {k: v for k, v in rows.items() if v[1] == 'spring'}
    for k in deleted: del rows[k]
    rows[33] = ['C033', 'spring', 'issued']
    rows[2][2] = 'used'
    del rows[3]
    rows.update(deleted)
    return ','.join(f'{k}:{v[0]}:{v[1]}:{v[2]}' for k, v in sorted(rows.items()))
T3_EXPECT = coupon_model()
T3_SQL1 = ("CREATE DATABASE shop; USE shop; CREATE TABLE shop.coupons (id INT AUTO_INCREMENT PRIMARY KEY, code VARCHAR(12) NOT NULL, campaign VARCHAR(10) NOT NULL, status VARCHAR(10) NOT NULL) ENGINE=InnoDB; "
           "INSERT INTO shop.coupons (id, code, campaign, status) SELECT seq, CONCAT('C', LPAD(seq, 3, '0')), CASE seq % 3 WHEN 1 THEN 'spring' WHEN 2 THEN 'summer' ELSE 'autumn' END, 'issued' FROM seq_1_to_30;")
T3_STEPS = ["UPDATE shop.coupons SET status='used' WHERE code IN ('C001','C004','C010')",
            "DELETE FROM shop.coupons WHERE code IN ('C007','C013')",
            "INSERT INTO shop.coupons (code, campaign, status) VALUES ('C031','spring','issued'),('C032','spring','issued')",
            "DELETE FROM shop.coupons WHERE campaign='spring'",
            "INSERT INTO shop.coupons (code, campaign, status) VALUES ('C033','spring','issued')",
            "UPDATE shop.coupons SET status='used' WHERE code='C002'",
            "DELETE FROM shop.coupons WHERE code='C003'"]
T3_SETUP = (BASE2 + "; " + P + " -e \"" + REPL + " " + T3_SQL1 + "\"; " + CHG + "; for i in $(seq 1 40); do [ \"$(" + R + " -N -e 'SELECT COUNT(*) FROM shop.coupons' 2>/dev/null)\" = 30 ] && break; sleep 0.5; done; "
            + R + " -e 'STOP SLAVE; CHANGE MASTER TO MASTER_DELAY=7200; START SLAVE'; " +
            "; ".join(P + f' -e "{s}"' for s in T3_STEPS) + "; " + P + " -N -e 'SELECT @@gtid_binlog_pos' > /tmp/.gp; for i in $(seq 1 40); do [ \"$(" + R + " -e 'SHOW SLAVE STATUS\\G' | sed -n 's/^ *Gtid_IO_Pos: //p')\" = \"$(cat /tmp/.gp)\" ] && break; sleep 0.5; done; rm -f /tmp/.gp; " + CLEAN)
T3_G = ("EXP='" + T3_EXPECT + "'\n" + r"""P="mariadb -S /tmp/r1/mysql.sock"; R="mariadb -S /tmp/r2/mysql.sock"
cur() { $1 -N -e "SELECT GROUP_CONCAT(CONCAT(id,':',code,':',campaign,':',status) ORDER BY id SEPARATOR ',') FROM shop.coupons" 2>/dev/null; }
ss() { $R -e 'SHOW SLAVE STATUS\G' 2>/dev/null | sed -n "s/^ *$1: //p"; }
case $1 in
1) [ "$(cur "$P")" = "$EXP" ];;
2) for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do
     [ "$(ss Slave_IO_Running)" = Yes ] && [ "$(ss Slave_SQL_Running)" = Yes ] && [ "$(cur "$R")" = "$EXP" ] && exit 0; sleep 0.5; done; exit 1;;
esac
""")
b.nt('쿠폰이 한꺼번에 지워졌다: 백업은 없고, replica 는 일부러 늦게 따라온다',
     'primary(소켓 `/tmp/r1/mysql.sock`)의 `shop.coupons`(열: `id`, `code`, `campaign`, `status`)에서 누군가 `DELETE FROM coupons WHERE campaign=\'spring\'` 을 실행해 **봄 캠페인 쿠폰이 모두 사라졌습니다.** 백업은 없습니다. '
     '다만 replica(소켓 `/tmp/r2/mysql.sock`)는 이런 사고를 대비해 primary 보다 **일부러 두 시간 늦게** 따라가도록 설정돼 있습니다.\n\n'
     '사고 전에도 정상 변경이 있었고(쿠폰 사용 처리, 만료된 쿠폰 삭제, 새 쿠폰 발급) 사고 뒤에도 있었습니다(새 쿠폰 발급, 다른 캠페인 쿠폰의 사용 처리와 삭제). '
     '봄 쿠폰을 **사고 직전의 모습 그대로** 되살리세요. 사고 전에 정상적으로 지워진 쿠폰은 되살리지 않고, 사고 뒤의 정상 변경은 그대로 남아야 합니다.\n\n'
     '끝나면 replica 도 **지연 없이** primary 와 같은 내용으로 따라잡아 복제가 돌고 있어야 합니다.\n\n주의: replica 가 사고 문장을 한 번 적용하면 되돌릴 수 없습니다. 멈출 위치를 먼저 확인하고 진행하세요.',
     'replica 에 지금 보이는 데이터가 언제 시점인지부터 확인해 보세요(`SHOW SLAVE STATUS\\G` 의 지연 관련 항목). 사고가 일어난 binlog 위치를 찾으면, replica 가 그 직전까지만 진행하고 멈추게 할 수 있습니다. 멈춘 replica 는 읽을 수 있습니다.',
     "mariadb -S /tmp/r2/mysql.sock -e 'SELECT * FROM shop.coupons'          # 두 시간 전 모습 (사고 전 정상 변경도 아직 없다)\n"
     "mariadb -S /tmp/r2/mysql.sock -e 'SHOW SLAVE STATUS\\G' | grep -E 'SQL_Delay|Exec_Master|Running_State'\n"
     "mariadb -S /tmp/r1/mysql.sock -e \"SHOW BINLOG EVENTS IN 'binlog.000001'\" | grep -B1 'DELETE FROM shop.coupons WHERE campaign'    # 위 줄(GTID)의 Pos 가 사고 트랜잭션의 시작\n"
     "POS=$(mariadb -S /tmp/r1/mysql.sock -N -e \"SHOW BINLOG EVENTS IN 'binlog.000001'\" | grep -B1 'DELETE FROM shop.coupons WHERE campaign' | head -1 | cut -f2)\n"
     "mariadb -S /tmp/r2/mysql.sock -e \"STOP SLAVE; CHANGE MASTER TO MASTER_DELAY=0; START SLAVE UNTIL MASTER_LOG_FILE='binlog.000001', MASTER_LOG_POS=$POS\"\n"
     "sleep 2; mariadb -S /tmp/r2/mysql.sock -e 'SELECT * FROM shop.coupons; SHOW SLAVE STATUS\\G' | grep -E 'coupon|spring|Slave_SQL_Running:'\n"
     "mariadb-dump -S /tmp/r2/mysql.sock --no-create-info --where=\"campaign='spring'\" shop coupons > /tmp/spring.sql\n"
     "mariadb -S /tmp/r1/mysql.sock shop < /tmp/spring.sql\n"
     "mariadb -S /tmp/r2/mysql.sock -e 'START SLAVE'      # 이어서 사고 문장과 그 뒤의 변경, 방금 되살린 행까지 차례로 적용한다\n\n"
     "# 지연 복제본(MASTER_DELAY)은 primary 가 실행한 지 일정 시간이 지난 이벤트만 적용하므로, 사고 문장이 아직 적용되지 않은 상태로 남는다. 그냥 읽으면 두 시간 전 모습이라 그 사이의 정상 변경(사용 처리·만료 삭제·새 쿠폰)이 빠져 있어서, "
     "그대로 되살리면 이미 정상적으로 지운 쿠폰이 되살아나고 사용 처리가 사라진다. UNTIL 로 사고 직전까지만 진행시키면(지연은 0 으로 풀어야 진행한다) 사고 직전의 정확한 모습이 된다. "
     "되살린 INSERT 는 primary 에 쓰고, replica 는 START SLAVE 로 이어 가면 사고 문장을 적용한 뒤 되살린 행을 받아 두 서버가 같아진다. 사고 문장이 ROW 형식이 아닌 문장 단위라서 binlog 에는 지워진 행의 값이 없다(이 서버 설정에서 확인했다)",
     T3_SETUP,
     [chk('봄 쿠폰이 사고 직전 모습으로 돌아왔고 사고 뒤의 정상 변경은 그대로다', grader(T3_G, '1')), chk('replica 도 지연 없이 같은 내용으로 따라잡아 복제가 돌고 있다', grader(T3_G, '2'))])

# ---------------------------------------------------------------- 4 주문 직후 replica 에서 읽으면 비어 나온다
PLACE = """#!/bin/sh
# 주문 접수. 사용법: place_order.sh 토큰
# 쓰기는 primary(3307), 접수 화면에 보여 줄 주문 번호는 읽기 부하를 나누려고 replica(3308)에서 읽는다
tok="$1"
mariadb -S /tmp/r1/mysql.sock -e "INSERT INTO shop.orders (token, status) VALUES ('$tok', 'placed')"
mariadb -S /tmp/r2/mysql.sock -N -e "SELECT id FROM shop.orders WHERE token='$tok'"
"""
T4_SQL = P + " -e \"" + REPL + " CREATE DATABASE shop; CREATE SEQUENCE shop.order_no; CREATE TABLE shop.orders (id INT NOT NULL PRIMARY KEY, token VARCHAR(40) NOT NULL UNIQUE, status VARCHAR(10) NOT NULL); CREATE TRIGGER shop.orders_no BEFORE INSERT ON shop.orders FOR EACH ROW SET NEW.id = NEXTVAL(shop.order_no); INSERT INTO shop.orders (token, status) VALUES ('seed1','done'),('seed2','done'),('seed3','done')\""
T4_SETUP = (BASE2 + "; " + T4_SQL + "; " + CHG + "; " + SYNC + "; " + APPUSER('/tmp/r1/mysql.sock', "GRANT INSERT ON shop.orders TO 'nobody'@'localhost';") + "; " +
            APPUSER('/tmp/r2/mysql.sock', "GRANT SELECT ON shop.orders TO 'nobody'@'localhost';") + "; " + put('/opt/lab/place_order.sh', PLACE) + "; chmod 755 /opt/lab/place_order.sh; " + CLEAN)
T4_G = r"""P="mariadb -S /tmp/r1/mysql.sock"; R="mariadb -S /tmp/r2/mysql.sock"
cp /opt/lab/place_order.sh /tmp/.g_app.sh; chmod 755 /tmp/.g_app.sh
heal() { $R -e "STOP SLAVE; CHANGE MASTER TO MASTER_DELAY=0; START SLAVE" >/dev/null 2>&1; $P -N -e 'SELECT @@gtid_binlog_pos' > /tmp/.g_gp; $R -N -e "SELECT MASTER_GTID_WAIT('$(cat /tmp/.g_gp)', 8)" >/dev/null 2>&1; }
run() {  # $1=복제 지연(초) $2=번호표
  $R -e "STOP SLAVE; CHANGE MASTER TO MASTER_DELAY=$1; START SLAVE" >/dev/null 2>&1; sleep 0.3
  for k in $(seq 1 $(( $(date +%s) % 6 + 1 ))); do $P -e "INSERT INTO shop.orders (token, status) VALUES ('pad$k$(date +%s%N)', 'done')"; done
  tok="t$(date +%s%N)"; s=$(date +%s%N)
  (cd /tmp; su -s /bin/sh nobody -c "timeout 12 sh /tmp/.g_app.sh $tok" > /tmp/.g_out 2>/dev/null)
  ms=$(( ($(date +%s%N) - s) / 1000000 ))
  id=$($P -N -e "SELECT id FROM shop.orders WHERE token='$tok'")
  out=$(cat /tmp/.g_out)
  echo "$ms" > /tmp/.g_ms; echo "$out" > /tmp/.g_o; echo "$id" > /tmp/.g_id
  heal
}
case $1 in
1) run 0; [ "$(cat /tmp/.g_o)" = "$(cat /tmp/.g_id)" ] && [ -n "$(cat /tmp/.g_id)" ];;
2) run 0; [ "$(cat /tmp/.g_ms)" -lt 2500 ] && [ "$(cat /tmp/.g_o)" = "$(cat /tmp/.g_id)" ] && [ -n "$(cat /tmp/.g_id)" ];;
3) run 3; [ "$(cat /tmp/.g_o)" = "$(cat /tmp/.g_id)" ] && [ -n "$(cat /tmp/.g_id)" ] && [ "$(cat /tmp/.g_ms)" -lt 9500 ];;
esac
"""
b.nt('주문 직후 접수 화면의 주문 번호가 가끔 비어 나온다',
     '주문 접수 앱 `/opt/lab/place_order.sh 번호표` 는 주문을 primary(소켓 `/tmp/r1/mysql.sock`)에 넣고, 접수 화면에 보여 줄 **주문 번호를 replica(`/tmp/r2/mysql.sock`)에서 읽어** 출력합니다(`cat` 으로 열어 보세요). '
     '그런데 복제가 조금이라도 뒤처진 순간에는 **번호가 비어 나옵니다.**\n\n'
     '앱의 DB 계정(OS 사용자 `nobody` 로 접속)은 primary 에는 INSERT 권한만, replica 에는 SELECT 권한만 있고 읽기는 계속 replica 에서 해야 합니다. 앱과 같은 권한으로 해 보려면 `su -s /bin/sh nobody -c \'sh /opt/lab/place_order.sh 아무번호표\'` 를 쓰세요. '
     '복제를 일부러 늦춰 보려면 replica 에서 `STOP SLAVE; CHANGE MASTER TO MASTER_DELAY=3; START SLAVE;` 를 하고, 시험이 끝나면 `MASTER_DELAY=0` 으로 되돌리세요.\n\n'
     '앱을 고쳐서 복제가 얼마나 뒤처져 있든 **방금 넣은 주문의 번호를 정확히** 출력하게 하세요. 복제가 이미 따라잡은 평소에는 **바로**(2초 안에) 끝나야 합니다. 채점은 복제를 일부러 늦춘 상태와 아닌 상태에서 각각 돌려 봅니다.',
     '방금 쓴 변경이 replica 에 도착했는지 알 방법이 필요합니다. primary 가 그 쓰기에 붙인 일련번호가 무엇인지, replica 가 그 번호까지 적용했는지를 기다려 주는 기능이 있는지 찾아보세요. 정해 둔 시간만큼 자는 것은 두 상태를 모두 맞출 수 없습니다.',
     "cat > /opt/lab/place_order.sh <<'EOF'\n#!/bin/sh\ntok=\"$1\"\ng=$(mariadb -S /tmp/r1/mysql.sock -N -e \"INSERT INTO shop.orders (token, status) VALUES ('$tok', 'placed'); SELECT @@last_gtid\")\n"
     "mariadb -S /tmp/r2/mysql.sock -N -e \"SELECT MASTER_GTID_WAIT('$g', 10)\" >/dev/null\nmariadb -S /tmp/r2/mysql.sock -N -e \"SELECT id FROM shop.orders WHERE token='$tok'\"\nEOF\n"
     "su -s /bin/sh nobody -c 'sh /opt/lab/place_order.sh test1'\n\n"
     "# 같은 연결에서 INSERT 뒤에 @@last_gtid 를 읽으면 방금 쓴 트랜잭션의 GTID 가 나오고, replica 의 MASTER_GTID_WAIT(gtid, 초) 는 그 GTID 까지 적용될 때까지 기다린 뒤 0 을 돌려준다(시간이 지나도 못 따라가면 -1). "
     "따라잡은 평소에는 기다림 없이 바로 돌아오고, 늦은 때에만 그만큼 기다린다. 정해진 시간을 자는 방식은 늦은 정도가 그 시간보다 크면 비고, 작으면 평소에도 괜히 기다린다. "
     "primary 의 @@gtid_binlog_pos(전체 마지막 GTID)를 읽어 기다려도 되고(다른 쓰기가 끼면 조금 더 기다릴 뿐 틀리지는 않는다), 번호가 보일 때까지 짧게 다시 조회하는 방식도 같은 결과를 낸다. primary 에서 읽는 것은 이 계정에는 권한이 없어 안 되고, 읽기를 primary 로 돌리면 부하를 나누려던 목적이 사라진다",
     T4_SETUP,
     [chk('복제가 따라잡은 평소에 번호가 정확히 나온다', grader(T4_G, '1')), chk('따라잡은 평소에는 오래 기다리지 않고 끝난다', grader(T4_G, '2')),
      chk('복제를 늦춘 상태에서도 번호가 정확히 나온다', grader(T4_G, '3'))])

# ---------------------------------------------------------------- 5 복원 연습이 replica 로 퍼지지 않게
T5_SQL = ("CREATE DATABASE shop; USE shop; CREATE TABLE shop.customers (id INT PRIMARY KEY, name VARCHAR(20) NOT NULL) ENGINE=InnoDB; INSERT INTO shop.customers SELECT seq, CONCAT('cust', seq) FROM seq_1_to_60; "
          "CREATE TABLE shop.orders (id INT PRIMARY KEY, customer_id INT NOT NULL, amount INT NOT NULL) ENGINE=InnoDB; INSERT INTO shop.orders SELECT seq, 1 + seq % 60, 100 + seq FROM seq_1_to_500;")
T5_SETUP = (BASE2 + "; " + P + " -e \"" + REPL + " " + T5_SQL + "\"; " + CHG + "; " + SYNC + "; mariadb-dump -S /tmp/r1/mysql.sock --single-transaction shop > /srv/backup/shop.sql; " + P + " -e \"UPDATE shop.orders SET amount = amount + 1000 WHERE id <= 50; DELETE FROM shop.customers WHERE id > 55\"; " + SYNC + "; " + CLEAN)
T5_G = r"""P="mariadb -S /tmp/r1/mysql.sock"; R="mariadb -S /tmp/r2/mysql.sock"
ss() { $R -e 'SHOW SLAVE STATUS\G' 2>/dev/null | sed -n "s/^ *$1: //p"; }
$P -N -e 'SELECT @@gtid_binlog_pos' > /tmp/.g_gp; $R -N -e "SELECT MASTER_GTID_WAIT('$(cat /tmp/.g_gp)', 8)" >/dev/null 2>&1
case $1 in
1) [ "$($P -N -e 'SELECT COUNT(*), SUM(amount), SUM(id) FROM shop_rehearsal.orders' 2>/dev/null)" = "$(printf '500\t175250\t125250')" ] &&
   [ "$($P -N -e 'SELECT COUNT(*), SUM(id) FROM shop_rehearsal.customers' 2>/dev/null)" = "$(printf '60\t1830')" ] &&
   [ "$($P -N -e "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='shop_rehearsal'")" = 2 ];;
2) [ "$($R -N -e "SELECT COUNT(*) FROM information_schema.schemata WHERE schema_name='shop_rehearsal'")" = 0 ] &&
   [ "$(grep -la shop_rehearsal /tmp/r1/binlog.0* 2>/dev/null | wc -l)" = 0 ];;
3) [ "$(ss Slave_IO_Running)" = Yes ] && [ "$(ss Slave_SQL_Running)" = Yes ] && [ "$(ss Last_SQL_Errno)" = 0 ] &&
   [ "$($P -N -e 'SELECT COUNT(*), SUM(amount) FROM shop.orders')" = "$(printf '500\t225250')" ] && [ "$($P -N -e 'SELECT COUNT(*) FROM shop.customers')" = 55 ] &&
   [ "$($R -N -e 'CHECKSUM TABLE shop.customers, shop.orders')" = "$($P -N -e 'CHECKSUM TABLE shop.customers, shop.orders')" ];;
esac
"""
b.nt('복원 연습을 primary 에서 하고 싶은데, replica 에는 남기고 싶지 않다',
     '`/srv/backup/shop.sql` 은 오늘 새벽의 `shop` 백업입니다(데이터베이스를 만드는 줄이 없는 형식이라 받을 데이터베이스를 직접 정해야 합니다). 이 백업이 쓸 만한지 확인하려고 **primary(소켓 `/tmp/r1/mysql.sock`)에 `shop_rehearsal` 이라는 이름의 데이터베이스로 복원**해 보려 합니다.\n\n'
     '다만 이 primary 는 변경을 replica(소켓 `/tmp/r2/mysql.sock`)로 계속 보내고 있습니다. 연습용 복원이 replica 까지 따라가면 안 됩니다(replica 는 읽기 부하를 받는 중이고, 연습은 끝나면 지울 것이라 따라갈 이유가 없습니다). 복제를 받는 쪽에서 걸러 내는 방법(replica 의 무시 설정)이나, 복원한 뒤 replica 에서 지우는 방법은 인정하지 않습니다. 이미 기록된 변경은 되돌릴 수 없으니, 시작하기 전에 방법부터 확인하세요.\n\n'
     '`shop` 은 백업을 뜬 뒤에도 바뀌었습니다. 끝났을 때 primary 의 `shop_rehearsal` 은 **백업 파일에 담긴 내용**이어야 하고(현재의 `shop` 과 다를 수 있습니다), replica 에는 `shop_rehearsal` 이 **없어야** 하고, primary 의 binlog 에도 `shop_rehearsal` 에 대한 기록이 없어야 하며, 복제는 정상이어야 합니다. 기존 `shop` 은 건드리지 않습니다.',
     '복원하는 문장들이 복제의 원료인 변경 기록(binlog)에 실리지 않게 하는 방법을 찾아보세요. 이 세션에만 적용되는 설정이면 충분합니다. 데이터베이스를 만드는 문장도 기록에 실린다는 점을 잊지 마세요.',
     "mariadb -S /tmp/r1/mysql.sock -e 'SET sql_log_bin=0; CREATE DATABASE shop_rehearsal'     # 이 연결은 끝나면 설정도 사라진다\n"
     "mariadb -S /tmp/r1/mysql.sock --init-command='SET sql_log_bin=0' shop_rehearsal < /srv/backup/shop.sql\n"
     "mariadb -S /tmp/r1/mysql.sock -N -e 'CHECKSUM TABLE shop.orders, shop_rehearsal.orders'\nmariadb -S /tmp/r2/mysql.sock -e 'SHOW DATABASES'\n\n"
     "# sql_log_bin=0 은 그 세션이 실행하는 문장을 binlog 에 쓰지 않게 한다(SUPER 권한이 필요하다). replica 는 primary 의 binlog 를 읽어 따라 하므로 기록되지 않은 변경은 가지 않는다. "
     "CREATE DATABASE 도 기록되므로 같은 세션(또는 같은 설정)으로 만들어야 하고, 복원 도중 연결을 새로 열면 그 연결에도 다시 설정해야 한다(--init-command 는 접속할 때마다 실행된다). "
     "반대로 장애로 진짜 복원할 때는 replica 도 같이 고쳐져야 하니 binlog 에 싣는 쪽이 맞다. 연습용이든 진짜 복원이든 어느 쪽인지 먼저 정하고 시작해야 한다",
     T5_SETUP,
     [chk('primary 의 연습용 데이터베이스가 백업 파일의 내용 그대로다', grader(T5_G, '1')), chk('replica 에도 primary 의 binlog 에도 연습용 데이터베이스의 흔적이 없다', grader(T5_G, '2')),
      chk('복제는 오류 없이 돌고 현재의 shop 은 두 서버에서 그대로다', grader(T5_G, '3'))])

# ---------------------------------------------------------------- 6 낡은 replica 에서 뜬 백업
NIGHTLY6 = """#!/bin/sh
# 읽기 부하를 피하려고 백업은 replica(3308)에서 뜬다. 결과는 /srv/backup/orders.sql
mariadb-dump -S /tmp/r2/mysql.sock --single-transaction shop > /srv/backup/orders.sql.tmp && mv /srv/backup/orders.sql.tmp /srv/backup/orders.sql
"""
T6_SQL = ("CREATE DATABASE shop; CREATE TABLE shop.orders (id INT AUTO_INCREMENT PRIMARY KEY, token VARCHAR(40) NOT NULL, amount INT NOT NULL) ENGINE=InnoDB; "
          "INSERT INTO shop.orders (token, amount) SELECT CONCAT('o', seq), 100 + seq FROM seq_1_to_200;")
T6_SETUP = (BASE2 + "; " + P + " -e \"" + REPL + " " + T6_SQL + "\"; " + CHG + "; " + SYNC + "; " +
            APPUSER('/tmp/r1/mysql.sock', "GRANT SELECT, LOCK TABLES ON shop.* TO 'nobody'@'localhost';") + "; " + APPUSER('/tmp/r2/mysql.sock', "GRANT SELECT, LOCK TABLES ON shop.* TO 'nobody'@'localhost'; GRANT SLAVE MONITOR ON *.* TO 'nobody'@'localhost';") + "; " +
            put('/srv/backup/nightly.sh', NIGHTLY6) + "; sh /srv/backup/nightly.sh; " + R + " -e 'STOP SLAVE SQL_THREAD'; sleep 1; " +
            P + " -e \"INSERT INTO shop.orders (token, amount) SELECT CONCAT('late', seq), 50 + seq FROM seq_1_to_30\"; sleep 1; " + CLEAN)
T6_G = r"""P="mariadb -S /tmp/r1/mysql.sock"; R="mariadb -S /tmp/r2/mysql.sock"
t=$(date +%s)
ss() { $R -e 'SHOW SLAVE STATUS\G' 2>/dev/null | sed -n "s/^ *$1: //p"; }
cnt() { $1 -N -e 'SELECT COUNT(*) FROM shop.orders' 2>/dev/null; }
heal() { $R -e "START SLAVE" >/dev/null 2>&1
  for i in 1 2 3 4 5 6 7 8 9 10 11 12; do
    [ "$(ss Slave_IO_Running)" = Yes ] && [ "$(ss Slave_SQL_Running)" = Yes ] && [ "$(ss Seconds_Behind_Master)" = 0 ] && [ "$(cnt "$R")" = "$(cnt "$P")" ] && return 0; sleep 0.5; done; return 1; }
ok() {  # 읽기만 한다: 두 스레드가 돌고 지연 0 이며 두 서버의 행 수가 같다 (최대 6초 기다림)
  for i in 1 2 3 4 5 6 7 8 9 10 11 12; do
    [ "$(ss Slave_IO_Running)" = Yes ] && [ "$(ss Slave_SQL_Running)" = Yes ] && [ "$(ss Seconds_Behind_Master)" = 0 ] && [ "$(cnt "$R")" = "$(cnt "$P")" ] && return 0; sleep 0.5; done; return 1; }
cp /srv/backup/nightly.sh /tmp/.g_nightly.sh; chmod 755 /tmp/.g_nightly.sh
[ -f /srv/backup/orders.sql ] && cp /srv/backup/orders.sql /tmp/.g_keep.sql
restore_keep() { if [ -f /tmp/.g_keep.sql ]; then cp /tmp/.g_keep.sql /srv/backup/orders.sql; else rm -f /srv/backup/orders.sql; fi; rm -f /srv/backup/orders.sql.tmp; }
verdict() {  # $1=표식 값 $2=1 이면 반드시 성공해야 하는 밤. 낡은 백업이 성공으로 남으면 실패다
  echo "-- baseline $t" > /srv/backup/orders.sql; chmod 666 /srv/backup/orders.sql
  (cd /tmp; su -s /bin/sh nobody -c "timeout 12 sh /tmp/.g_nightly.sh" >/dev/null 2>&1; echo $? > /tmp/.g_rc)
  rc=$(cat /tmp/.g_rc)
  if [ "$rc" = 0 ]; then grep -q "'$1'" /srv/backup/orders.sql && grep -q '^-- Dump completed' /srv/backup/orders.sql; r=$?
  else [ "$2" != 1 ] && [ "$(cat /srv/backup/orders.sql)" = "-- baseline $t" ]; r=$?; fi
  restore_keep; return $r
}
case $1 in
1) ok;;
2) ok || exit 1; $P -e "INSERT INTO shop.orders (token, amount) VALUES ('mA$t', 1)"; ok || exit 1; verdict "mA$t" 1; r=$?; exit $r;;
3) ok || exit 1; $R -e "STOP SLAVE SQL_THREAD"; $P -e "INSERT INTO shop.orders (token, amount) VALUES ('mB$t', 1)"; sleep 0.5; verdict "mB$t"; r=$?; heal; exit $r;;
4) ok || exit 1; $R -e "STOP SLAVE IO_THREAD"; $P -e "INSERT INTO shop.orders (token, amount) VALUES ('mC$t', 1)"; sleep 0.5; verdict "mC$t"; r=$?; heal; exit $r;;
esac
"""
b.nt('복원 연습을 해 보니 어제 오후 주문이 백업에 없다: 백업은 매일 성공으로 끝난다',
     '야간 백업 `/srv/backup/nightly.sh` 는 읽기 부하를 피하려고 **replica**(소켓 `/tmp/r2/mysql.sock`)에서 `shop` 을 덤프해 `/srv/backup/orders.sql` 로 둡니다(`cat` 으로 열어 보세요). '
     '매일 오류 없이 끝나는데, 오늘 복원 연습을 해 보니 **최근 주문 일부가 빠져** 있습니다. primary 는 소켓 `/tmp/r1/mysql.sock` 입니다.\n\n'
     '1. 원인을 찾아 replica 가 primary 를 다시 따라잡게 하세요.\n'
     '2. 같은 일이 또 생겨도 **낡은 데이터가 담긴 백업이 정상 백업을 덮어쓰고 성공으로 끝나지 않도록** 스크립트를 고치세요. 복제가 정상인 밤에는 지금처럼 최신 데이터가 담긴 `orders.sql` 이 만들어져야 합니다.\n\n'
     '스크립트 경로와 결과 파일 경로는 그대로이고, 채점은 읽기 권한만 가진 `nobody` 계정으로 돌립니다(replica 의 복제 상태를 읽는 권한은 있습니다). 채점은 복제 스레드를 몇 가지 방식으로 멈춘 밤을 흉내 내 보고, 끝나면 복제를 되돌려 놓습니다.',
     'replica 의 복제 상태 출력에서 두 스레드가 모두 돌고 있는지 먼저 보세요. 스레드가 멈춘 replica 의 지연 값이 어떻게 표시되는지(숫자인지)도 확인해서, 스크립트가 그 값을 어떻게 읽어야 안전한지 생각해 보세요.',
     "mariadb -S /tmp/r2/mysql.sock -e 'SHOW SLAVE STATUS\\G' | grep -E 'Running|Behind'      # SQL 스레드 No, Seconds_Behind_Master NULL\n"
     "mariadb -S /tmp/r2/mysql.sock -e 'START SLAVE SQL_THREAD'\n"
     "cat > /srv/backup/nightly.sh <<'EOF'\n#!/bin/sh\n"
     "st=$(mariadb -S /tmp/r2/mysql.sock -e 'SHOW SLAVE STATUS\\G')\n"
     "io=$(echo \"$st\" | sed -n 's/^ *Slave_IO_Running: //p'); sql=$(echo \"$st\" | sed -n 's/^ *Slave_SQL_Running: //p'); lag=$(echo \"$st\" | sed -n 's/^ *Seconds_Behind_Master: //p')\n"
     "if [ \"$io\" != Yes ] || [ \"$sql\" != Yes ] || [ \"$lag\" != 0 ]; then echo \"replica 가 primary 를 따라가고 있지 않다: 백업하지 않는다\" >&2; exit 1; fi\n"
     "mariadb-dump -S /tmp/r2/mysql.sock --single-transaction shop > /srv/backup/orders.sql.tmp && mv /srv/backup/orders.sql.tmp /srv/backup/orders.sql\nEOF\n\n"
     "# 두 스레드가 멈춘 replica 의 Seconds_Behind_Master 는 0 이 아니라 NULL 이다. 그래서 `[ \"$lag\" -gt 60 ]` 처럼 숫자 비교만 하면 NULL 이 비교에서 오류가 나도 조건이 거짓으로 처리되어 그대로 백업이 진행된다(낡은 백업이 성공으로 남는다). "
     "스레드 두 개의 Yes 확인과 값이 숫자인지 확인을 함께 하거나, 아예 최신이 보장되는 primary 에서 --single-transaction 으로 뜨도록 바꿔도 된다. 복제가 멈췄을 때 실패(종료 코드 0 이 아님)로 끝내고 이전 정상 백업을 그대로 두는 것이 핵심이다. "
     "또한 지연이 0 이어도 방금 쓴 변경이 아직 안 왔을 수 있어서(초 단위 값) 중요한 백업이면 GTID 위치로 따라잡았는지까지 견주는 방법도 있다",
     T6_SETUP,
     [chk('replica 의 두 복제 스레드가 돌고 있고 primary 를 따라잡았다', grader(T6_G, '1')), chk('복제가 정상인 밤에는 최신 데이터가 담긴 백업이 만들어진다', grader(T6_G, '2')),
      chk('SQL 적용이 멈춘 밤에 낡은 백업이 성공으로 남지 않는다', grader(T6_G, '3')), chk('변경 수신이 멈춘 밤에도 낡은 백업이 성공으로 남지 않는다', grader(T6_G, '4'))])

# ---------------------------------------------------------------- 객관식·빈칸·순서
b.choice('1시간 지연 복제본이 있는데 사고를 90분 뒤에 알았다',
         'DB 팀은 사고를 대비해 replica 를 primary 보다 **1시간 늦게** 따라가도록 해 두었습니다. 그런데 어떤 표가 실수로 지워졌고, 사람들은 그 사실을 **90분이 지나서야** 알았습니다. 복제는 한 번도 멈추거나 끊기지 않았습니다. 이 상황에서 맞는 판단은 무엇일까요?',
         '지연 복제본이 지켜 주는 시간이 어떻게 정해지는지, 그 시간이 지나면 어떻게 되는지 생각해 보세요.',
         ['지연 복제본도 이미 지워진 상태이므로 백업과 binlog 로 복구해야 한다', '지연이 1시간이어도 사고 문장은 아직 적용 전이라 replica 에 표가 있다', '복제가 멈추지 않았으니 지연 복제본이 primary 보다 앞선 상태다', '지연 복제본은 DROP 같은 문장을 받지 않으므로 표가 그대로 남는다'], 0,
         '지연 복제본(`MASTER_DELAY`)은 primary 가 실행한 이벤트를 **지정한 시간만큼 지난 뒤에** 적용합니다. 그래서 사고를 지연 시간 안에 알아야만 replica 가 아직 사고를 적용하기 전이라 거기서 꺼낼 수 있습니다. '
         '90분이 지나면 1시간 지연 replica 는 이미 사고 문장을 적용해 지워진 상태입니다. DROP 도 다른 문장처럼 복제되고, replica 는 primary 보다 앞서지 않습니다. 이 경우는 풀 백업에 binlog 를 이어 재생하는 시점 복구로 해야 하므로, 지연 시간은 "사고를 알아채는 데 걸리는 시간"보다 길게 잡는 것이 안전합니다.')
b.fill('복제를 1시간 늦추는 설정', 'replica 가 primary 의 변경을 **1시간 늦게** 적용하게 하려고 합니다. 이 서버의 지연 설정은 **초 단위**입니다. 빈칸에 알맞은 값을 고르세요.',
       '시간 단위가 아니라 초라는 점을 떠올려 보세요.',
       'CHANGE MASTER TO MASTER_DELAY={0};', ['3600', '60', '1h', '3600000', '1'], [0],
       '`MASTER_DELAY` 는 초 단위 정수입니다. 1시간은 3600초입니다. 60 은 1분이고, 3600000 은 밀리초로 계산한 값이라 약 41일이 됩니다. `1h` 같은 단위 문자열은 받지 않습니다. 설정을 바꾸려면 복제 스레드를 멈춘 뒤 `CHANGE MASTER TO` 를 하고 다시 시작합니다(이 서버에서 확인했습니다).')
b.order('옛 primary 가 살아 있을 때 replica 로 계획된 전환을 하는 순서',
        '점검을 위해 정상 동작 중인 primary(A)에서 replica(B)로 **데이터를 잃지 않고** 역할을 바꿉니다. 모든 단계는 이 순서의 앞 단계 결과를 써서 하는 일입니다. '
        '쓰기를 먼저 막아야 마지막 변경 위치가 더는 늘지 않고, B 가 그 위치까지 따라잡은 것을 확인한 뒤에만 B 를 열 수 있습니다. 옛 primary 를 replica 로 붙이는 일은 새 primary 가 쓰기를 받을 수 있게 된 뒤에 하고, 앱의 접속 주소를 바꾸는 일은 모든 서버를 정리한 마지막에 합니다.',
        '앞 단계의 결과가 다음 단계의 입력이 되는 흐름을 따라가 보세요.',
        ['A 의 마지막 GTID 를 확인한다', 'B 에서 복제를 끊고 쓰기를 받도록 연다', 'A 를 새 primary B 의 replica 로 붙인다', 'A 에서 새 쓰기를 막는다', '앱의 접속 주소를 B 로 바꾼다', 'B 가 그 GTID 까지 따라잡을 때까지 기다린다'], [3, 0, 5, 1, 2, 4],
        'A 에서 새 쓰기를 막고(`read_only=1`) -> 그 뒤의 마지막 GTID(`@@gtid_binlog_pos`)를 확인하고 -> B 에서 `MASTER_GTID_WAIT` 으로 그 GTID 까지 따라잡을 때까지 기다리고 -> B 의 복제를 끊고(`STOP SLAVE; RESET SLAVE ALL`) 쓰기를 받게 열고 -> A 를 B 의 replica 로 `CHANGE MASTER` 해 붙이고 -> 마지막으로 앱의 접속 주소를 B 로 바꿉니다. '
        '쓰기를 막기 전에 GTID 를 읽으면 그 뒤에 들어온 쓰기가 B 로 가지 못해 유실되고, B 가 따라잡기 전에 열면 마지막 변경이 빠진 채 새 primary 가 됩니다. 앱을 먼저 돌리면 아직 준비되지 않은 서버로 쓰기가 가고, 쓰기를 막는 `read_only` 는 SUPER 권한 계정에는 적용되지 않으니 관리 계정이 끼어들지 않게 주의해야 합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: '''# 한 시점의 덤프를 뜨면서, 그 순간의 binlog 위치도 주석으로 적게 한다
mariadb-dump -S /tmp/r1/mysql.sock --single-transaction --master-data=2 --databases shop > /tmp/full.sql

# 덤프 안에 적힌 파일 이름과 위치를 읽는다
grep 'CHANGE MASTER' /tmp/full.sql

# 새 replica 에 덤프를 넣는다
mariadb -S /tmp/r2/mysql.sock < /tmp/full.sql

''' + EX + '''# 읽은 파일 이름과 위치부터 이어서 받게 한다
mariadb -S /tmp/r2/mysql.sock -e "CHANGE MASTER TO MASTER_HOST='127.0.0.1', MASTER_PORT=3307, MASTER_USER='repl', MASTER_PASSWORD='replpw', MASTER_LOG_FILE='binlog.000002', MASTER_LOG_POS=13558"
mariadb -S /tmp/r2/mysql.sock -e 'START SLAVE'
sleep 2

# 두 스레드가 Yes 이고 지연이 0 인지 본다
mariadb -S /tmp/r2/mysql.sock -e 'SHOW SLAVE STATUS\\G' | grep -E 'Running|Behind'

# 덤프와 같은 순간의 위치부터 받으면 덤프에 이미 든 변경은 건너뛰고 그 뒤의 변경만 한 번씩 적용된다. 덤프를 뜬 뒤 SHOW MASTER STATUS 로 위치를 따로 읽으면 그 사이의 주문이 빠진다. --gtid 로 덤프를 떠서 MASTER_USE_GTID=slave_pos 로 잇는 방법도 같은 원리다''',
    3: '''# replica 는 7200초(두 시간) 늦게 따라온다. 지금 보이는 것은 두 시간 전 모습이다
mariadb -S /tmp/r2/mysql.sock -e 'SHOW SLAVE STATUS\\G' | grep SQL_Delay

# primary 의 binlog 에서 사고 문장(campaign='spring')을 찾는다. 바로 위 Gtid 줄의 둘째 칸이 사고가 시작하는 위치다
mariadb -S /tmp/r1/mysql.sock -e "SHOW BINLOG EVENTS IN 'binlog.000001'" | grep -B1 DELETE

''' + EX + '''# 지연을 풀고, 사고 직전 위치까지만 따라가서 멈추게 한다
mariadb -S /tmp/r2/mysql.sock -e 'STOP SLAVE; CHANGE MASTER TO MASTER_DELAY=0'
mariadb -S /tmp/r2/mysql.sock -e "START SLAVE UNTIL MASTER_LOG_FILE='binlog.000001', MASTER_LOG_POS=2848"
sleep 2

# 멈춘 replica 에 사고 직전의 봄 쿠폰이 보인다
mariadb -S /tmp/r2/mysql.sock -e "SELECT * FROM shop.coupons WHERE campaign='spring'"

# 봄 쿠폰만 INSERT 문으로 뽑아 primary 에 넣는다
mariadb-dump -S /tmp/r2/mysql.sock --no-create-info --where="campaign='spring'" shop coupons > /tmp/spring.sql
mariadb -S /tmp/r1/mysql.sock shop < /tmp/spring.sql

# 복제를 이어 간다. 사고 문장, 그 뒤의 변경, 방금 되살린 행이 차례로 적용된다
mariadb -S /tmp/r2/mysql.sock -e 'START SLAVE'

# 처음에 보인 두 시간 전 모습을 그대로 되살리면, 사고 전에 정상적으로 지운 쿠폰이 되살아나고 사용 처리가 사라진다. 그래서 UNTIL 로 사고 직전까지 진행시킨 뒤에 뽑는다''',
    6: '''# SQL 스레드가 No 이고 지연 값은 숫자가 아니라 NULL 이다
mariadb -S /tmp/r2/mysql.sock -e 'SHOW SLAVE STATUS\\G' | grep -E 'Running:|Behind'

# 멈춘 스레드를 다시 켠다
mariadb -S /tmp/r2/mysql.sock -e 'START SLAVE'

# 원래 덤프 줄 앞에 확인 세 줄을 넣는다: 두 스레드가 Yes 이고 지연이 0 일 때만 덤프로 넘어간다
cat /srv/backup/nightly.sh
cat > /srv/backup/nightly.sh <<'EOF'
#!/bin/sh
mariadb -S /tmp/r2/mysql.sock -e 'SHOW SLAVE STATUS\\G' | grep -q 'Slave_IO_Running: Yes' || exit 1
mariadb -S /tmp/r2/mysql.sock -e 'SHOW SLAVE STATUS\\G' | grep -q 'Slave_SQL_Running: Yes' || exit 1
mariadb -S /tmp/r2/mysql.sock -e 'SHOW SLAVE STATUS\\G' | grep -q 'Seconds_Behind_Master: 0' || exit 1
mariadb-dump -S /tmp/r2/mysql.sock --single-transaction shop > /srv/backup/orders.sql.tmp && mv /srv/backup/orders.sql.tmp /srv/backup/orders.sql
EOF
sh /srv/backup/nightly.sh; echo $?

# grep -q 는 그 글자가 있으면 성공, 없으면 실패로 끝난다. NULL 을 숫자와 비교하면([ "$lag" -gt 60 ]) 오류가 나도 조건이 거짓이 되어 백업이 그대로 진행되므로, 있어야 할 글자를 찾는 쪽이 안전하다. 복제가 멈춘 밤에는 실패로 끝나고 이전 정상 백업이 남는 것이 핵심이다''',
})

if __name__ == '__main__':
    preview(b)
