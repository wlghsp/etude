import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 810: MariaDB GTID 복제 운영 실습 (단원 74 "백업·복구와 복제" 의 실습 짝, 800 의 다음). 방향(사용자 결정): SQL 을 쓰는 연습이 아니라
# 서버의 실제 상태(SHOW SLAVE STATUS, gtid 변수, binlog 안의 GTID, 권한 표, 하트비트 행)를 읽고 가장 작은 변경으로 고치는 판단을 훈련한다.
# 한 컨테이너에 mariadbd 두 개(primary 3307 / replica 3308, 둘 다 127.0.0.1 과 유닉스 소켓만)를 띄우는 800 의 방식을 쓴다 (log_slave_updates·ROW binlog 켬).
# 비교한 세트(데이터베이스 분야 터미널·퀴즈 전체 + 단원 74 퀴즈 59·91·109·414·415·508·514·562·634 + 실습 짝 742·772·800 + 665(read_only) + 768 + 형제 set801~809 제목):
#  - 414(GTID 형식·gtid_slave_pos·slave_pos 권장·current_pos 위험 퀴즈), 91(GTID 로 복제 다시 잇기 빈칸), 562(복제 구성·1062 원인 행 제거·skip_counter 위험),
#    514(1062 복제본 충돌 행 정리·1032 건너뛰기), 665(read_only 인데도 SUPER 계정은 쓰기: 점검 창·퀴즈), 768(복제 지연 상태 출력 읽기),
#    800(빈 replica 를 덤프로 만들기·지연 복제본·MASTER_GTID_WAIT 읽기 일관성·sql_log_bin 복원 연습·낡은 replica 백업·계획된 전환 순서 퀴즈)
# 이 세트의 새 각도 (각 도구·상황을 DB 에서 질의해 확인했다: errant·heartbeat·MASTER_USE_GTID 전환·slave_exec_mode·READ_ONLY 지속은 터미널 과제에 없음):
#  1 file/position 으로 돌던 replica 를 GTID 로 바꿔야 하는데 current_pos 로는 1236 이다: 점검 때 replica 에서 돌린 ANALYZE 가 번호를 남겼다 (414 는 개념 퀴즈, 562 는 위치 4 로 새로 구성)
#  2 중복 키로 복제가 멈췄는데 건너뛰어도 되는 것과 고쳐야 하는 것이 섞여 있다: 이벤트 내용과 replica 행을 견주어 가른다 (562:13·514:7 은 충돌 행이 하나이고 건너뛰는 선택지가 없다)
#  3 replica 에 직접 쓴 주문이 있다: gtid_binlog_pos 와 gtid_slave_pos, binlog 안의 GTID 로 errant 를 찾고 데이터를 잃지 않고 정리한다 (errant 는 단원 74 어디에도 없다)
#  4 replica 는 read_only 인데 앱이 쓰기를 한다: SUPER 권한 계정과 재시작 뒤 사라지는 설정, 그리고 replica 에서 REVOKE 하면 생기는 errant (665 는 primary 점검 창과 개념 퀴즈)
#  5 Seconds_Behind_Master 가 NULL 일 때 실제 지연을 하트비트 행으로 잰다 (768 은 상태 출력 분류만, 하트비트 측정 실습 없음)
#  6 쓰기가 계속되는 서비스에서 데이터 한 건 잃지 않고 primary 를 계획대로 바꾼다 (800 의 전환은 순서 퀴즈뿐이고 실제 서버 전환 실습은 없다. 옛 primary 를 붙일 때는 current_pos)
# 객관식(승격 전 gtid 두 값이 다를 때), 빈칸(복제 모드의 정상 값), 순서(중복 키로 멈춘 복제를 되살리는 순서)

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

P = "mariadb -S /tmp/r1/mysql.sock"
R = "mariadb -S /tmp/r2/mysql.sock"
DOWN2 = ("pkill -f '^sh /opt/lab/' >/dev/null 2>&1; pkill -f '^sh /opt/lab' >/dev/null 2>&1; mariadb-admin shutdown >/dev/null 2>&1; "
         "for n in 1 2; do mariadb-admin -S /tmp/r$n/mysql.sock shutdown >/dev/null 2>&1; done; "
         "for i in $(seq 1 40); do [ -S /tmp/r1/mysql.sock ] || [ -S /tmp/r2/mysql.sock ] || [ -S /run/mysqld/mysqld.sock ] || break; sleep 0.5; done; "
         "pkill mysqld_safe >/dev/null 2>&1; pkill mariadbd >/dev/null 2>&1; sleep 0.5; rm -rf /tmp/r1 /tmp/r2 /opt/lab /srv/lag.sh /srv/.lab_setup.sql; mkdir -p /opt/lab; chmod 755 /opt/lab")
UP2 = ("for n in 1 2; do d=/tmp/r$n; mkdir -p $d; chown mysql:mysql $d; mariadb-install-db --user=mysql --datadir=$d/data --auth-root-authentication-method=normal --skip-test-db >/dev/null 2>&1; "
       "printf \"[mysqld]\\ndatadir=$d/data\\nsocket=$d/mysql.sock\\npid-file=$d/mysql.pid\\nport=330$((6+n))\\nbind-address=127.0.0.1\\nserver-id=$n\\nlog-bin=$d/binlog\\nbinlog-format=ROW\\nlog-slave-updates=1\\nrelay-log=$d/relay\\nlog-error=$d/error.log\\nuser=mysql\\ninnodb_buffer_pool_size=16M\\ninnodb_log_file_size=8M\\nperformance_schema=OFF\\n\" > $d/my.cnf; "
       "chown mysql:mysql $d/my.cnf; nohup mariadbd --defaults-file=$d/my.cnf >/dev/null 2>&1 & done; "
       "for n in 1 2; do for i in $(seq 1 60); do mariadb -S /tmp/r$n/mysql.sock -e 'select 1' >/dev/null 2>&1 && break; sleep 0.5; done; done")
BASE2 = DOWN2 + "; " + UP2
# 복제 계정은 양쪽에 만들어 둔다 (binlog 에 남기지 않는다: errant 로 보이면 안 된다)
REPLU = "SET sql_log_bin=0; CREATE USER 'repl'@'127.0.0.1' IDENTIFIED BY 'replpw'; GRANT REPLICATION SLAVE ON *.* TO 'repl'@'127.0.0.1'; SET sql_log_bin=1;"
CHGG = R + " -e \"CHANGE MASTER TO MASTER_HOST='127.0.0.1', MASTER_PORT=3307, MASTER_USER='repl', MASTER_PASSWORD='replpw', MASTER_USE_GTID=slave_pos; START SLAVE\""
# primary 의 마지막 GTID 까지 replica 가 따라잡을 때까지 기다린다 (최대 15초)
SYNC = P + " -N -e 'SELECT @@gtid_binlog_pos' > /tmp/.gp; " + R + " -N -e \"SELECT MASTER_GTID_WAIT('$(cat /tmp/.gp)', 15)\" >/dev/null 2>&1; rm -f /tmp/.gp"
def sqlrun(sock, sql, db=''):
    return put('/srv/.lab_setup.sql', sql) + f"; mariadb -S {sock} --default-character-set=utf8mb4 {db} < /srv/.lab_setup.sql; rm -f /srv/.lab_setup.sql"
def grader(code, args=''):
    """긴 채점 스크립트는 파일로 풀어 실행하고 지운다 (셸 따옴표가 겹치지 않게)"""
    return put('/tmp/.g.sh', code) + f"; sh /tmp/.g.sh {args}; r=$?; rm -f /tmp/.g.sh /tmp/.g_*; [ $r = 0 ]"
# 채점 스크립트가 함께 쓰는 도구들
H = r"""P="mariadb -S /tmp/r1/mysql.sock"; R="mariadb -S /tmp/r2/mysql.sock"
ss() { $R -e 'SHOW SLAVE STATUS\G' 2>/dev/null | sed -n "s/^ *$1: //p"; }
wait_sync() {  # R 의 gtid_slave_pos 가 P 의 gtid_binlog_pos 와 같아질 때까지 (최대 $1 초). 두 스레드가 1초 넘게 계속 서 있으면 바로 포기한다
  end=$(( $(date +%s) + $1 )); bad=0
  while [ $(date +%s) -lt $end ]; do
    if [ "$(ss Slave_IO_Running)" = Yes ] && [ "$(ss Slave_SQL_Running)" = Yes ]; then bad=0; else bad=$((bad+1)); [ $bad -ge 4 ] && return 1; fi
    a=$($P -N -e 'SELECT @@gtid_binlog_pos' 2>/dev/null); b=$($R -N -e 'SELECT @@gtid_slave_pos' 2>/dev/null); [ -n "$a" ] && [ "$a" = "$b" ] && return 0; sleep 0.2; done; return 1; }
errant_free() {  # replica 의 gtid_binlog_state 에 서버 번호 2(replica 자신)의 GTID 가 없다 (서버 변수라 binlog 파일을 지워도 남는다)
  s=$($R -N -e 'SELECT @@gtid_binlog_state' 2>/dev/null) || return 1; ! printf '%s' "$s" | tr ',' '\n' | grep -q -- '^[0-9]*-2-[0-9]*$'; }
"""

b = SetBuilder(810, 'MariaDB GTID 복제 운영 실습: GTID 로 갈아타기, 중복 키로 멈춘 복제, replica 에 직접 쓴 변경, 쓰기가 되는 replica, 하트비트 지연, 계획된 전환',
               '백업·복구와 복제 단원의 GTID 복제를 실제 서버 두 대로 운영해 봅니다. file/position 으로 돌던 replica 를 GTID 로 옮기고, 중복 키로 멈춘 복제에서 건너뛰어도 되는 것과 고쳐야 하는 것을 가르고, replica 에 직접 쓰인 변경(errant)을 데이터를 잃지 않고 정리하고, replica 에 쓰기가 되는 구멍을 막고, Seconds_Behind_Master 가 못 보는 지연을 하트비트로 재고, 서비스가 도는 중에 쓰기 한 건 잃지 않고 primary 를 바꿉니다.',
               'linux-db', '데이터베이스', 74, 90, '🔁',
               [{"title": "CHANGE MASTER TO", "url": "https://mariadb.com/kb/en/change-master-to/"}, {"title": "Global Transaction ID", "url": "https://mariadb.com/kb/en/gtid/"},
                {"title": "SHOW SLAVE STATUS", "url": "https://mariadb.com/kb/en/show-replica-status/"}, {"title": "read_only", "url": "https://mariadb.com/kb/en/server-system-variables/#read_only"}], 810)

# ---------------------------------------------------------------- 1 file/position replica 를 GTID 로
T1_SQL = ("CREATE DATABASE shop; CREATE TABLE shop.t (id INT PRIMARY KEY, v VARCHAR(20) NOT NULL) ENGINE=InnoDB; INSERT INTO shop.t VALUES (1,'a'),(2,'b'),(3,'c'),(4,'d'),(5,'e')")
T1_SETUP = (BASE2 + "; " + P + " -e \"" + REPLU + " " + T1_SQL + "\"; " +
            R + " -e \"CHANGE MASTER TO MASTER_HOST='127.0.0.1', MASTER_PORT=3307, MASTER_USER='repl', MASTER_PASSWORD='replpw', MASTER_LOG_FILE='binlog.000001', MASTER_LOG_POS=4, MASTER_USE_GTID=no; START SLAVE\"; " +
            SYNC + "; " + R + " -e \"STOP SLAVE; ANALYZE TABLE shop.t\" >/dev/null; " +
            P + " -e \"INSERT INTO shop.t VALUES (6,'f'),(7,'g'); INSERT INTO shop.t VALUES (8,'h')\"")
T1_G = H + r"""case $1 in
1) [ "$(ss Slave_IO_Running)" = Yes ] && [ "$(ss Slave_SQL_Running)" = Yes ] && [ "$(ss Master_Host)" = 127.0.0.1 ] && [ "$(ss Master_Port)" = 3307 ];;
2) u=$(ss Using_Gtid); [ -n "$u" ] && [ "$u" != No ];;
3) $P -e "INSERT INTO shop.t (id,v) SELECT MAX(id)+1,'probe' FROM shop.t" || exit 1
   wait_sync 6; w=$?
   a=$($P -N -e "SELECT GROUP_CONCAT(id,v ORDER BY id) FROM shop.t"); b=$($R -N -e "SELECT GROUP_CONCAT(id,v ORDER BY id) FROM shop.t")
   c=$($R -N -e "SELECT COUNT(*) FROM shop.t WHERE id BETWEEN 6 AND 8")
   $P -e "DELETE FROM shop.t WHERE v='probe'"
   [ $w = 0 ] && [ -n "$a" ] && [ "$a" = "$b" ] && [ "$c" = 3 ];;
esac
"""
b.nt('점검하려고 멈춘 replica 를 GTID 방식으로 바꿔 다시 붙여야 한다: 원본은 그동안 계속 써 왔다',
     '원본(primary, 소켓 `/tmp/r1/mysql.sock`)과 replica(`/tmp/r2/mysql.sock`)가 같은 컴퓨터에서 돕니다. replica 는 지금까지 **로그 파일 이름과 위치**로 복제해 왔고, 점검하느라 복제를 멈춰 둔 상태입니다. 멈춰 있는 동안 원본에는 새 주문 몇 건이 더 들어왔고, 점검 중에 replica 에서는 표 통계를 갱신하는 작업을 한 번 돌렸습니다. 접속은 `mariadb -S 소켓경로` 입니다.\n\n'
     '이제 replica 가 위치 번호가 아니라 **GTID 를 기준으로** 복제를 이어 가게 바꾸고 다시 시작하세요. 원본의 변경이 하나도 빠지지 않고 따라와야 하고, 복제가 끊기지 않고 돌아야 합니다. 원본의 접속 정보(`127.0.0.1`, 포트 `3307`, 계정 `repl` / `replpw`)는 이미 설정에 들어 있습니다.',
     'GTID 로 이어 붙이는 방식이 둘이고 이름이 비슷하지만 replica 가 "어디까지 했는지"를 읽는 곳이 다릅니다. 바꾼 뒤 시작했을 때 두 스레드가 정말 도는지, 오류가 나면 상태 출력에서 어느 줄이 말해 주는지 읽어 보세요. replica 에서 돌린 작업이 번호를 남겼는지도 볼 수 있습니다.',
     "mariadb -S /tmp/r2/mysql.sock -e \"SELECT @@gtid_slave_pos, @@gtid_binlog_pos, @@gtid_current_pos\"\n"
     "mariadb -S /tmp/r2/mysql.sock -e \"STOP SLAVE; CHANGE MASTER TO MASTER_USE_GTID=slave_pos; START SLAVE\"\nsleep 2\n"
     "mariadb -S /tmp/r2/mysql.sock -e 'SHOW SLAVE STATUS\\G' | egrep 'Using_Gtid|Running:|Last_IO_Err'\n\n"
     "# 멈춰 있던 동안 replica 에서 돌린 ANALYZE TABLE 은 기본으로 binlog 에 남아 replica 자신의 GTID(0-2-4, 서버 번호 2)가 생겼다. 그래서 gtid_binlog_pos 는 0-2-4 이고 "
     "gtid_slave_pos 는 원본에서 받은 마지막(0-1-3)이다. 이 경우 gtid_current_pos 도 0-2-4 가 된다(이 서버에서 확인했다). "
     "current_pos 로 이으면 replica 가 원본에게 '0-2-4 부터 주세요'라고 하는데, 원본의 binlog 에는 그 번호가 없고 더 높은 번호(0-1-4 …)만 있어서 IO 스레드가 오류 1236 으로 끊긴다. "
     "slave_pos 는 '원본에서 받아 적용한 마지막(0-1-3)' 만 기준이라 그 다음(0-1-4)부터 받는다. replica 에서 binlog 를 비워(RESET MASTER) 번호를 없앤 뒤 current_pos 로 이어도 같은 결과이지만, "
     "replica 의 binlog 를 잃으므로 필요한 일이 아니면 slave_pos 가 가장 작은 변경이다",
     T1_SETUP,
     [chk('replica 의 두 복제 스레드가 모두 돌고 있다', grader(T1_G, '1')), chk('복제 위치를 파일·위치가 아닌 방식으로 이어 간다', grader(T1_G, '2')),
      chk('원본에 새로 쓴 변경까지 replica 에 모두 따라온다', grader(T1_G, '3'))])

# ---------------------------------------------------------------- 2 중복 키 1062 : 건너뛸 것과 고칠 것
T2_P = ("CREATE DATABASE shop; CREATE TABLE shop.accounts (id INT PRIMARY KEY, owner VARCHAR(20) NOT NULL, balance INT NOT NULL) ENGINE=InnoDB; "
        "INSERT INTO shop.accounts VALUES (1,'ann',100),(2,'bob',200),(3,'cho',300)")
T2_P2 = ("INSERT INTO shop.accounts VALUES (4,'dana',400); INSERT INTO shop.accounts VALUES (5,'eli',500); INSERT INTO shop.accounts VALUES (6,'fay',600); "
         "INSERT INTO shop.accounts VALUES (7,'gus',700); UPDATE shop.accounts SET balance=balance+50 WHERE id=5")
T2_R = ("SET sql_log_bin=0; CREATE DATABASE shop; CREATE TABLE shop.accounts (id INT PRIMARY KEY, owner VARCHAR(20) NOT NULL, balance INT NOT NULL) ENGINE=InnoDB; "
        "INSERT INTO shop.accounts VALUES (1,'ann',100),(2,'bob',200),(3,'cho',300),(4,'dana',400),(5,'eli',500),(6,'tmp-test',0); SET GLOBAL gtid_slave_pos='0-1-3'")
T2_SETUP = (BASE2 + "; " + P + " -e \"" + REPLU + " " + T2_P + "\"; " + R + " -e \"" + T2_R + "\"; " + P + " -e \"" + T2_P2 + "\"; " + CHGG + "; " +
            "for i in $(seq 1 40); do [ \"$(" + R + " -e 'SHOW SLAVE STATUS\\G' | sed -n 's/^ *Last_SQL_Errno: //p')\" = 1062 ] && break; sleep 0.5; done")
EXP2 = "1ann100,2bob200,3cho300,4dana400,5eli550,6fay600,7gus700"
T2_G = H + r"""EXP='""" + EXP2 + r"""'
case $1 in
1) [ "$(ss Slave_IO_Running)" = Yes ] && [ "$(ss Slave_SQL_Running)" = Yes ] && [ -z "$(ss Last_SQL_Errno | sed 's/^0$//')" ];;
2) wait_sync 6 || exit 1
   a=$($P -N -e "SELECT GROUP_CONCAT(id,owner,balance ORDER BY id) FROM shop.accounts"); b=$($R -N -e "SELECT GROUP_CONCAT(id,owner,balance ORDER BY id) FROM shop.accounts")
   [ "$a" = "$EXP" ] && [ "$b" = "$EXP" ];;
3) [ "$($R -N -e 'SELECT @@slave_exec_mode')" = STRICT ] && [ "$($R -N -e 'SELECT @@slave_skip_errors')" = OFF ] || exit 1
   $P -e "INSERT INTO shop.accounts VALUES (8,'hal',800)" || exit 1
   wait_sync 6; w=$?
   c=$($R -N -e "SELECT COUNT(*) FROM shop.accounts WHERE id=8 AND owner='hal'")
   $P -e "DELETE FROM shop.accounts WHERE id=8"
   [ $w = 0 ] && [ "$c" = 1 ];;
esac
"""
b.nt('복제가 중복 키로 멈췄다: 건너뛰어도 되는 것과 그러면 안 되는 것이 섞여 있다',
     '원본(`/tmp/r1/mysql.sock`)과 replica(`/tmp/r2/mysql.sock`) 중 replica 의 SQL 스레드가 `Duplicate entry` (1062) 로 멈췄습니다. 이 replica 는 원본의 덤프를 **원본의 진행보다 조금 나중 시점**에 떠서 만들었고, 그 뒤 점검하느라 replica 에서 직접 시험 행을 넣어 본 적도 있다고 합니다. '
     '원본의 `shop.accounts` 가 **맞는 데이터**입니다. 접속은 `mariadb -S 소켓경로` 입니다.\n\n'
     '복제를 되살려 replica 의 `shop.accounts` 가 원본과 **값까지 똑같아지게** 하세요. 멈춘 이벤트가 한 번에 하나씩 나타날 수 있습니다. '
     '복제 오류를 덮어 두는 모드(오류를 계속 무시하는 설정)는 끝났을 때 꺼져 있어야 하고, 원본의 데이터는 건드리지 않습니다.',
     '멈출 때마다 그 이벤트가 어떤 행을 넣으려 했는지 읽고, replica 에 이미 있는 같은 키의 행과 견주어 보세요. 이미 같은 값이면 그 행은 한 번 더 넣을 필요가 없고, 값이 다르면 그대로 두는 것이 위험합니다. 이벤트 내용은 relay log 를 읽는 도구로 볼 수 있습니다.',
     "mariadb -S /tmp/r2/mysql.sock -e 'SHOW SLAVE STATUS\\G' | egrep 'Last_SQL_Err|Relay_Log_File|Relay_Log_Pos|Exec_Master_Log_Pos'\nmariadb -S /tmp/r2/mysql.sock -e 'SELECT * FROM shop.accounts'\n"
     "# 1) 멈춘 이벤트가 넣으려던 행은 relay log 로 읽는다 (예: mariadb-binlog -vv --start-position=<Relay_Log_Pos> /tmp/r2/relay.0000NN | head -40)\n"
     "# 2) id 4, 5 는 replica 의 행이 이벤트의 값과 같다(덤프에 이미 들어 있던 행) -> 그 거래만 건너뛴다.\n"
     "# 3) id 6 은 replica 의 행(tmp-test, 0)이 원본(fay, 600)과 다르다 -> 건너뛰면 틀린 값이 남으므로 replica 의 행을 지우고 이벤트가 들어오게 한다\n"
     "for n in 1 2; do mariadb -S /tmp/r2/mysql.sock -e 'STOP SLAVE; SET GLOBAL sql_slave_skip_counter=1; START SLAVE'; sleep 1; done\n"
     "mariadb -S /tmp/r2/mysql.sock -e \"SET sql_log_bin=0; DELETE FROM shop.accounts WHERE id=6\"\n"
     "mariadb -S /tmp/r2/mysql.sock -e 'STOP SLAVE; START SLAVE'\nsleep 2\n"
     "# 결과 확인: 두 서버의 shop.accounts 를 견준다\n"
     "mariadb -S /tmp/r2/mysql.sock -e 'SHOW SLAVE STATUS\\G' | egrep 'Running:|Last_SQL_Errno'\n\n"
     "# 행 단위(ROW) binlog 라서 이벤트의 값이 relay log 에 그대로 보인다. 건너뛰기는 sql_slave_skip_counter 대신 gtid_slave_pos 를 멈춘 거래 번호로 옮겨도 되고, "
     "slave_exec_mode=IDEMPOTENT 로 잠시 돌려 중복을 덮어쓰게 한 뒤 STRICT 로 되돌려도 같은 결과다(덮어쓰기라 id 6 도 원본 값이 된다). 행을 지울 때는 replica 에서 sql_log_bin=0 으로 해야 replica 만의 GTID 가 남지 않는다. "
     "slave_skip_errors=1062 는 서버를 다시 띄워야 하고 id 6 까지 덮어 두므로 값이 어긋난 채 끝난다",
     T2_SETUP,
     [chk('replica 의 두 복제 스레드가 돌고 오류가 남아 있지 않다', grader(T2_G, '1')), chk('replica 의 행이 값까지 원본과 같다', grader(T2_G, '2')),
      chk('오류를 덮는 모드를 끈 채로 새 변경이 정상으로 따라온다', grader(T2_G, '3'))])

# ---------------------------------------------------------------- 3 replica 에 직접 쓴 주문 (errant)
T3_SQL = ("CREATE DATABASE shop; CREATE TABLE shop.orders (id INT PRIMARY KEY, token VARCHAR(30) NOT NULL, amount INT NOT NULL) ENGINE=InnoDB; "
          "INSERT INTO shop.orders VALUES (1,'o-001',100),(2,'o-002',200),(3,'o-003',300),(4,'o-004',400),(5,'o-005',500)")
T3_SETUP = (BASE2 + "; " + P + " -e \"" + REPLU + " " + T3_SQL + "\"; " + CHGG + "; " + SYNC + "; " +
            R + " -e \"INSERT INTO shop.orders VALUES (900,'walkin-0417',777)\"")
T3_G = H + r"""case $1 in
1) p=$($P -N -e 'SELECT @@gtid_binlog_pos'); case "$p" in 0-1-[0-9]*) [ "${p##*-}" -gt 3 ] || exit 1;; *) exit 1;; esac
   [ "$($P -N -e "SELECT COUNT(*) FROM shop.orders WHERE id=900 AND token='walkin-0417' AND amount=777")" = 1 ] && [ "$($P -N -e "SELECT COUNT(*) FROM shop.orders")" = 6 ] && [ "$($P -N -e "SELECT SUM(amount) FROM shop.orders WHERE id<900")" = 1500 ];;
2) errant_free;;
3) [ "$(ss Slave_IO_Running)" = Yes ] && [ "$(ss Slave_SQL_Running)" = Yes ] || exit 1
   wait_sync 6 || exit 1
   [ "$($R -N -e "SELECT COUNT(*) FROM shop.orders WHERE id=900 AND token='walkin-0417' AND amount=777")" = 1 ] && [ "$($R -N -e "SELECT COUNT(*) FROM shop.orders")" = 6 ];;
esac
"""
b.nt('replica 를 primary 로 올리기 전 점검: replica 에서만 보이는 주문 한 건',
     '원본(primary, `/tmp/r1/mysql.sock`)과 replica(`/tmp/r2/mysql.sock`)가 GTID 로 복제 중이고 지금은 지연 없이 따라잡은 상태입니다. 다음 점검 때 replica 를 **새 primary 로 올릴** 계획인데, '
     '지난주 누가 실수로 replica 에 접속해 주문 한 건을 직접 받았다는 제보가 있습니다. 그 주문은 **고객이 실제로 결제한 건이라 잃으면 안 됩니다.**\n\n'
     '주문을 잃지 않으면서, 올리기 전에 replica 가 원본과 **같은 이력**이 되게 정리하세요. 끝났을 때 원본과 replica 모두 그 주문이 **정확히 한 번씩** 있어야 하고, 복제는 돌고 있어야 합니다. 이미 있는 다른 주문의 데이터는 그대로입니다.',
     '두 서버에서 서로 다른 GTID 변수를 비교해 보면 replica 에만 있는 번호가 드러납니다. 데이터가 같아 보여도 이력(binlog)이 다르면 나중에 문제가 되고, 어떤 쪽을 먼저 비우고 어떤 쪽에 먼저 써야 중복으로 멈추지 않는지도 생각해 보세요.',
     "mariadb -S /tmp/r2/mysql.sock -e 'SELECT @@gtid_slave_pos, @@gtid_binlog_pos'\nmariadb -S /tmp/r1/mysql.sock -e 'SELECT @@gtid_binlog_pos'\n"
     "mariadb -S /tmp/r2/mysql.sock -e 'SELECT * FROM shop.orders WHERE id>=900'\n"
     "# 1) replica 의 주문을 replica 에서 지운다. 이 DELETE 가 또 다른 replica 만의 번호를 만들지 않게 binlog 를 끄고 한다\n"
     "mariadb -S /tmp/r2/mysql.sock -e \"SET sql_log_bin=0; DELETE FROM shop.orders WHERE id=900\"\n"
     "# 2) replica 만의 이력(0-2-N)이 남은 binlog 를 비운다\n"
     "mariadb -S /tmp/r2/mysql.sock -e 'RESET MASTER'\n"
     "# 3) 같은 주문을 원본에 정상 쓰기로 넣으면 복제로 replica 에도 들어간다\n"
     "mariadb -S /tmp/r1/mysql.sock -e \"INSERT INTO shop.orders VALUES (900,'walkin-0417',777)\"\nsleep 2\n"
     "mariadb -S /tmp/r2/mysql.sock -e 'SELECT * FROM shop.orders WHERE id>=900; SHOW SLAVE STATUS\\G' | egrep '^900|Running:'\n\n"
     "# replica 의 gtid_binlog_pos 는 0-2-N (서버 번호 2 = replica 자신), gtid_slave_pos 는 원본에서 받은 마지막(0-1-N-1) 이라 두 값이 다르다. 원본에는 0-2-N 이 없다. "
     "행만 원본에 옮기고 replica 의 binlog 를 그대로 두면 데이터는 같아 보여도 이력이 달라, replica 를 올린 뒤 옛 원본을 붙일 때 문제가 된다. "
     "순서도 중요하다: replica 의 행을 먼저 비우지 않고 원본에 같은 id 를 넣으면 replica 가 1062 로 멈춘다. DELETE 를 binlog 가 켜진 채로 하면 새로 0-2-N+1 이 생겨 같은 문제가 반복된다",
     T3_SETUP,
     [chk('주문 한 건이 원본에 정상으로 들어가 있고 다른 주문은 그대로다', grader(T3_G, '1')), chk('replica 에 원본이 모르는 이력이 남아 있지 않다', grader(T3_G, '2')),
      chk('복제가 돌고 replica 에도 그 주문이 한 번만 있다', grader(T3_G, '3'))])

# ---------------------------------------------------------------- 4 replica 에 쓰기가 되는 구멍
T4_SQL = ("CREATE DATABASE shop; CREATE TABLE shop.orders (id INT AUTO_INCREMENT PRIMARY KEY, token VARCHAR(30) NOT NULL) ENGINE=InnoDB; INSERT INTO shop.orders (token) VALUES ('seed1'),('seed2'); "
          "CREATE USER 'nobody'@'localhost' IDENTIFIED VIA unix_socket; GRANT ALL PRIVILEGES ON *.* TO 'nobody'@'localhost' IDENTIFIED VIA unix_socket")
T4_SETUP = (BASE2 + "; " + P + " -e \"" + REPLU + " " + T4_SQL + "\"; " + CHGG + "; " + SYNC)
T4_G = H + r"""case $1 in
1) [ "$($R -N -e 'SELECT @@read_only')" = 1 ];;
2) pf=$($R -N -e 'SELECT @@pid_file'); pid=$(cat "$pf" 2>/dev/null); [ -n "$pid" ] || exit 1
   df=$(tr '\0' '\n' < /proc/$pid/cmdline | sed -n 's/^--defaults-file=//p'); [ -f "$df" ] || exit 1
   mariadbd --defaults-file="$df" --print-defaults 2>/dev/null | tr ' ' '\n' | grep -iE '^--(skip-)?read[_-]only' > /tmp/.g_ro
   v=$(tail -n 1 /tmp/.g_ro); case "$v" in --read_only|--read-only|--read_only=1|--read-only=1|--read_only=ON|--read-only=ON|--read_only=on|--read-only=on|--read_only=TRUE|--read-only=TRUE|--read_only=true|--read-only=true) exit 0;; esac; exit 1;;
3) # replica 에서 앱 계정의 권한이 쓰기 구멍이 아니어야 한다 (권한 표 전체를 읽는다)
   u=$($R -N -e "SELECT COUNT(*) FROM information_schema.USER_PRIVILEGES WHERE grantee=\"'nobody'@'localhost'\" AND privilege_type<>'USAGE'")
   s=$($R -N -e "SELECT COUNT(*) FROM information_schema.SCHEMA_PRIVILEGES WHERE grantee=\"'nobody'@'localhost'\" AND (table_schema<>'shop' OR is_grantable='YES')")
   t=$($R -N -e "SELECT COUNT(*) FROM information_schema.TABLE_PRIVILEGES WHERE grantee=\"'nobody'@'localhost'\" AND (table_schema<>'shop' OR is_grantable='YES')")
   [ "$u" = 0 ] && [ "$s" = 0 ] && [ "$t" = 0 ];;
4) # 원본에서 앱 계정은 shop 에 읽고 쓸 수 있어야 한다 (권한 표를 읽는다)
   n=$($P -N -e "SELECT COUNT(DISTINCT privilege_type) FROM (SELECT privilege_type FROM information_schema.USER_PRIVILEGES WHERE grantee=\"'nobody'@'localhost'\" UNION ALL SELECT privilege_type FROM information_schema.SCHEMA_PRIVILEGES WHERE grantee=\"'nobody'@'localhost'\" AND table_schema='shop') x WHERE privilege_type IN ('SELECT','INSERT','UPDATE')")
   [ "$n" = 3 ];;
5) [ "$(ss Slave_IO_Running)" = Yes ] && [ "$(ss Slave_SQL_Running)" = Yes ] || exit 1
   errant_free;;
esac
"""
b.nt('replica 에 앱이 쓴 주문이 보인다: 감사에서 replica 에 쓰기가 된다고 지적했다',
     '원본(`/tmp/r1/mysql.sock`)과 replica(`/tmp/r2/mysql.sock`)가 GTID 로 복제 중입니다. 감사에서 "**replica 에 앱 계정으로 쓰기가 들어간다**"고 지적했습니다. 주문 앱은 OS 사용자 `nobody` 로 접속하는 계정(`nobody`@`localhost`, 소켓 인증)을 쓰고, '
     '앱은 원본의 `shop` 데이터베이스에 읽고 쓸 수 있어야 합니다. 접속은 `mariadb -S 소켓경로` 입니다.\n\n'
     '앞으로 replica 에서는 앱 계정으로 **어떤 쓰기도 되지 않게** 막으세요(복제 스레드가 원본의 변경을 적용하는 것은 계속 돼야 합니다). '
     '서버를 다시 띄운 뒤에도 유지돼야 하고, 고치는 과정에서 replica 에 원본이 모르는 변경 기록이 새로 남으면 안 됩니다. 앱이 원본에서 `shop` 을 읽고 쓰는 권한은 그대로여야 합니다.',
     'replica 를 읽기 전용으로 두는 서버 설정이 있지만 그것만으로 막히지 않는 계정이 있습니다. 어느 권한 때문인지 앱 계정이 가진 권한 전체를 읽어 보세요. 설정은 지금 바꾼 값이 서버를 다시 띄울 때 어디서 오는지도 확인해야 합니다. replica 에서 권한을 바꾸는 문장도 기본으로는 binlog 에 남습니다.',
     "mariadb -S /tmp/r2/mysql.sock -e \"SELECT @@read_only; SHOW GRANTS FOR 'nobody'@'localhost'\"\n"
     "# 1) 앱 계정에서 전역 권한을 빼고 shop 에만 준다. 원본에서 하면 복제로 replica 에도 같은 권한이 간다 (replica 에서 직접 하면 sql_log_bin=0 으로 해야 새 이력이 안 생긴다)\n"
     "mariadb -S /tmp/r1/mysql.sock -e \"REVOKE ALL PRIVILEGES, GRANT OPTION FROM 'nobody'@'localhost'; GRANT SELECT, INSERT, UPDATE, DELETE ON shop.* TO 'nobody'@'localhost'\"\n"
     "# 2) replica 를 읽기 전용으로 켜고, 다시 떠도 유지되게 설정 파일에도 적는다 (서버가 읽는 파일은 프로세스의 --defaults-file)\n"
     "mariadb -S /tmp/r2/mysql.sock -e 'SET GLOBAL read_only=1'\nsed -i 's/^\\[mysqld\\]$/[mysqld]\\nread_only=1/' /tmp/r2/my.cnf\n"
     "mariadb -S /tmp/r2/mysql.sock -e \"SELECT @@read_only; SHOW GRANTS FOR 'nobody'@'localhost'\"\n\n"
     "# 이 서버(MariaDB 10.6)의 read_only=1 은 SUPER 권한이 있는 계정의 쓰기는 막지 않는다. 앱 계정이 ALL PRIVILEGES ON *.* 를 갖고 있으면 SUPER 도 가진 것이라 read_only 를 켜도 replica 에 써진다. "
     "SET GLOBAL 은 재시작하면 사라지므로 설정 파일의 [mysqld] 에 read_only 를 적어야 한다. replica 에서 REVOKE 를 binlog 켠 채로 하면 0-2-N 이 생겨 errant 가 된다(이 서버에서 확인했다). "
     "원본에서 권한을 고치면 복제로 두 서버에 같은 권한이 들어가 이력이 갈라지지 않는다",
     T4_SETUP,
     [chk('replica 가 읽기 전용으로 켜져 있다', grader(T4_G, '1')), chk('서버를 다시 띄워도 읽기 전용이 유지되게 설정 파일에 있다', grader(T4_G, '2')),
      chk('replica 에서 앱 계정의 권한이 알맞다', grader(T4_G, '3')), chk('원본에서 앱 계정은 shop 에 읽고 쓸 수 있다', grader(T4_G, '4')),
      chk('복제가 돌고 replica 에 원본이 모르는 변경 기록이 없다', grader(T4_G, '5'))])

# ---------------------------------------------------------------- 5 하트비트로 지연 재기
HB = """#!/bin/sh
# 원본에서 1초마다 ops.heartbeat 의 ts 를 지금 시각으로 고친다
while :; do
  mariadb -S /tmp/r1/mysql.sock -e "UPDATE ops.heartbeat SET ts=NOW(3) WHERE id=1" >/dev/null 2>&1
  sleep 1
done
"""
T5_SQL = "CREATE DATABASE ops; CREATE TABLE ops.heartbeat (id INT PRIMARY KEY, ts DATETIME(3) NOT NULL) ENGINE=InnoDB; INSERT INTO ops.heartbeat VALUES (1, NOW(3))"
T5_SETUP = (BASE2 + "; " + P + " -e \"" + REPLU + " " + T5_SQL + "\"; " + CHGG + "; " + SYNC + "; " + put('/opt/lab/hb.sh', HB) +
            "; chmod 755 /opt/lab/hb.sh; (setsid sh /opt/lab/hb.sh </dev/null >/dev/null 2>&1 &); sleep 2")
T5_G = H + r"""[ -f /srv/lag.sh ] || exit 1
rnd() { echo $(( $(od -An -N2 -tu2 /dev/urandom | tr -d ' ') % $2 + $1 )); }  # $1 이상 $1+$2 미만의 무작위 정수
run() { timeout 5 sh /srv/lag.sh > /tmp/.g_lag 2>/dev/null; v=$(head -n 1 /tmp/.g_lag); case "$v" in ''|*[!0-9.]*) return 1;; esac; [ "$(wc -l < /tmp/.g_lag)" -le 1 ]; }
settle() { g=$($P -N -e 'SELECT @@gtid_binlog_pos' 2>/dev/null); $R -N -e "SELECT MASTER_GTID_WAIT('$g', 8)" >/dev/null 2>&1; }
inwin() { awk -v v="$1" -v n="$2" 'BEGIN{exit !(v+0>=n-0.5 && v+0<=n+2.5)}'; }
healthy() { [ "$(ss Slave_IO_Running)" = Yes ] && [ "$(ss Slave_SQL_Running)" = Yes ]; }
case $1 in
1) healthy || exit 1; run || exit 1; v=$(head -n 1 /tmp/.g_lag); awk -v v="$v" 'BEGIN{exit !(v+0<=2.5)}';;
2) healthy || exit 1; n=$(rnd 4 5)
   $R -e "STOP SLAVE IO_THREAD" >/dev/null 2>&1; sleep $n; run; r=$?; v=$(head -n 1 /tmp/.g_lag)
   $R -e "START SLAVE IO_THREAD" >/dev/null 2>&1; settle
   [ $r = 0 ] && inwin "$v" $n;;
3) healthy || exit 1; n=$(rnd 3 4)
   $R -e "STOP SLAVE SQL_THREAD" >/dev/null 2>&1; sleep $n; run; r=$?; v=$(head -n 1 /tmp/.g_lag)
   $R -e "START SLAVE SQL_THREAD" >/dev/null 2>&1; settle
   [ $r = 0 ] && inwin "$v" $n;;
esac
"""
b.nt('복제 지연 알림은 조용한데 replica 의 데이터가 몇 분씩 낡아 있을 때가 있다: 진짜 지연을 재는 스크립트',
     '원본(`/tmp/r1/mysql.sock`)과 replica(`/tmp/r2/mysql.sock`)가 복제 중입니다. 모니터링은 replica 의 `Seconds_Behind_Master` 만 보는데, 네트워크가 끊겨 replica 가 변경을 받지 못하는 동안에도 알림이 울리지 않았다고 합니다. '
     '그래서 원본에서 **1초마다 시각을 적어 두는** 행이 이미 돌고 있습니다(`ops.heartbeat` 표의 `ts` 열). 접속은 `mariadb -S 소켓경로` 입니다.\n\n'
     '**replica 의 데이터가 실제로 몇 초 낡았는지**를 정수(또는 소수) 한 줄로 출력하는 스크립트 `/srv/lag.sh` 를 만드세요. 복제가 정상일 때는 0~2 정도, replica 가 변경을 못 받는 동안에는 그만큼 커져야 합니다. '
     '채점은 정상일 때와, replica 가 변경을 받지 못하거나 적용하지 못하게 몇 초(채점할 때마다 달라집니다) 둔 때에 각각 스크립트를 돌려 봅니다. (스크립트는 `sh` 로 실행됩니다.)',
     '지연은 "replica 가 지금 보고 있는 원본의 마지막 시각이 지금보다 얼마나 전인가"로 잴 수 있습니다. 어느 서버의 행을 읽어야 그 값이 되는지, 시각 비교의 한쪽 끝을 어느 서버의 시계로 할지 생각해 보세요. 변경 수신이 멈췄을 때 Seconds_Behind_Master 가 어떻게 나오는지도 직접 보세요.',
     "cat > /srv/lag.sh <<'EOF'\n#!/bin/sh\n# replica 에 도착해 있는 하트비트 시각과 지금의 차이(초)\nmariadb -S /tmp/r2/mysql.sock -N -e \"SELECT TIMESTAMPDIFF(SECOND, ts, NOW(3)) FROM ops.heartbeat WHERE id=1\"\nEOF\nsh /srv/lag.sh\n"
     "mariadb -S /tmp/r2/mysql.sock -e 'STOP SLAVE IO_THREAD'; sleep 6; sh /srv/lag.sh; mariadb -S /tmp/r2/mysql.sock -e 'SHOW SLAVE STATUS\\G' | grep Seconds_Behind; mariadb -S /tmp/r2/mysql.sock -e 'START SLAVE IO_THREAD'\n\n"
     "# replica 에 복제된 하트비트 행의 ts 는 원본이 그 행을 마지막으로 고친 시각이다. replica 가 변경을 받지 못하면 그 값이 멈추므로 지금(NOW)과의 차이가 시간이 갈수록 커진다. "
     "원본의 하트비트 행은 계속 새로 고쳐져 항상 최신이라 지연을 못 잰다. Seconds_Behind_Master 는 변경 수신(IO 스레드)이 멈추면 NULL 이 되어(이 서버에서 확인했다) 숫자로 쓸 수 없다. "
     "원본과 replica 가 같은 컴퓨터라 시계 차이는 없지만 서로 다른 컴퓨터라면 시계가 맞아야 한다(NTP). 하트비트가 1초에 한 번이라 정상일 때도 최대 1초 정도는 나온다. 변경을 적용하는 SQL 스레드만 멈춰도 같은 이유로 값이 커지므로(이때도 Seconds_Behind_Master 는 NULL) 같은 스크립트가 그대로 맞는다",
     T5_SETUP,
     [chk('스크립트가 있고 복제가 정상일 때 0~2 초 안의 숫자 한 줄을 낸다', grader(T5_G, '1')), chk('replica 가 변경을 받지 못하는 동안에는 그만큼 큰 값을 낸다', grader(T5_G, '2')), chk('replica 가 변경을 적용하지 못하는 동안에도 그만큼 큰 값을 낸다', grader(T5_G, '3'))])

# ---------------------------------------------------------------- 6 쓰기가 계속되는 동안 계획된 전환
AW = """#!/bin/sh
# 이벤트 기록 앱. 접속할 서버는 /opt/lab/app.sock 에 적힌 소켓이고, 실패하면 같은 번호를 다시 시도한다
n=$(mariadb -S "$(cat /opt/lab/app.sock)" -N -e "SELECT IFNULL(MAX(id),0)+1 FROM shop.events")
while :; do
  s=$(cat /opt/lab/app.sock)
  if mariadb -S "$s" -e "INSERT INTO shop.events (id, src) VALUES ($n, @@server_id)" >/dev/null 2>&1; then n=$((n+1)); fi
  sleep 0.3
done
"""
T6_SQL = ("CREATE DATABASE shop; CREATE TABLE shop.events (id INT PRIMARY KEY, src INT NOT NULL) ENGINE=InnoDB")
APPU = lambda sock: f"{('mariadb -S ' + sock)} -e \"SET sql_log_bin=0; CREATE USER 'nobody'@'localhost' IDENTIFIED VIA unix_socket; GRANT SELECT, INSERT ON shop.* TO 'nobody'@'localhost'\""
T6_SETUP = (BASE2 + "; " + P + " -e \"" + REPLU + " " + T6_SQL + "\"; " + R + " -e \"" + REPLU + "\"; " + CHGG + "; " + SYNC + "; " + APPU('/tmp/r1/mysql.sock') + "; " + APPU('/tmp/r2/mysql.sock') + "; " +
            R + " -e 'STOP SLAVE; CHANGE MASTER TO MASTER_DELAY=4; START SLAVE'; " +
            put('/opt/lab/app_writer.sh', AW) + "; echo /tmp/r1/mysql.sock > /opt/lab/app.sock; chmod 755 /opt/lab/app_writer.sh; chmod 644 /opt/lab/app.sock; "
            "(setsid su -s /bin/sh nobody -c 'sh /opt/lab/app_writer.sh' </dev/null >/dev/null 2>&1 &); sleep 3")
T6_G = H + r"""cnt() { $R -N -e "SELECT COUNT(*) FROM shop.events WHERE src=2" 2>/dev/null; }
case $1 in
1) [ "$($R -N -e 'SELECT @@read_only')" = 0 ] && [ "$(ss Slave_IO_Running)" != Yes ] && [ "$(ss Slave_SQL_Running)" != Yes ] && [ "$($R -N -e 'SELECT COUNT(*) FROM shop.events WHERE src=1')" -gt 0 ] || exit 1
   a=$(cnt); sleep 2; c=$(cnt); [ -n "$a" ] && [ -n "$c" ] && [ "$c" -gt "$a" ];;
2) mariadb -S /tmp/r1/mysql.sock -e 'SHOW SLAVE STATUS\G' > /tmp/.g_a 2>/dev/null
   g() { sed -n "s/^ *$1: //p" /tmp/.g_a; }
   [ "$(g Slave_IO_Running)" = Yes ] && [ "$(g Slave_SQL_Running)" = Yes ] && [ "$(g Master_Host)" = 127.0.0.1 ] && [ "$(g Master_Port)" = 3308 ];;
3) # 쓰기가 한 건도 빠지지 않았고 두 서버가 같다 (번호가 1 부터 끊김 없이 이어지고, 두 서버의 같은 구간이 같다)
   sleep 1
   mr=$($R -N -e "SELECT MAX(id) FROM shop.events"); mp=$($P -N -e "SELECT MAX(id) FROM shop.events"); [ -n "$mr" ] && [ -n "$mp" ] || exit 1
   lim=$(( mr < mp ? mr : mp )); lim=$(( lim - 3 )); [ $lim -gt 20 ] || exit 1
   q="SELECT CONCAT(COUNT(*),'/',MIN(id),'/',MAX(id),'/',SUM(src)) FROM shop.events WHERE id<=$lim"
   a=$($R -N -e "$q"); b=$($P -N -e "$q")
   [ "$a" = "$b" ] && [ "$a" = "$lim/1/$lim/$($R -N -e "SELECT SUM(src) FROM shop.events WHERE id<=$lim")" ] && [ "$($R -N -e "SELECT COUNT(*) FROM shop.events WHERE src=1 AND id<=$lim")" -gt 0 ];;
esac
"""
b.nt('서비스가 쓰는 중에 primary 를 서버 A 에서 B 로 바꾼다: 쓰기 한 건도 잃으면 안 된다',
     '서버 A(primary, 소켓 `/tmp/r1/mysql.sock`)와 서버 B(replica, `/tmp/r2/mysql.sock`)가 GTID 로 복제 중이고(B 는 실수로 지운 데이터를 대비해 A 보다 **몇 초 일부러 늦게** 따라오게 해 둔 복제본입니다), 이벤트 기록 앱이 0.3초마다 `shop.events` 에 번호를 하나씩 올려 가며 **A 에 쓰고 있습니다**. '
     '앱은 `/opt/lab/app_writer.sh` 이고(`cat` 으로 읽어 볼 수 있습니다) 접속할 서버를 `/opt/lab/app.sock` 파일에서 읽으며, 쓰기가 거절되면 **같은 번호로 다시 시도합니다.** 앱의 DB 계정은 SELECT·INSERT 권한만 갖습니다.\n\n'
     'A 의 점검 때문에 앱이 도는 채로 **B 를 새 primary 로, A 를 B 의 replica 로** 바꾸세요. 앱은 멈추거나 다시 띄우지 마세요. 끝났을 때 B 가 쓰기를 받으며 앱의 새 쓰기가 B 에 들어오고, A 는 B 를 따라가며, '
     '앱이 쓴 번호가 **하나도 빠지거나 겹치지 않고** 두 서버에 똑같이 있어야 합니다. 복제 계정은 `repl` / `replpw` 이고 양쪽에 있습니다.',
     '마지막 번호가 더는 늘지 않는 순간이 있어야 하고, 그 번호를 B 가 가졌는지 확인할 방법을 찾아보세요. 한 번도 복제본이었던 적 없는 A 의 복제 위치를 무엇으로 잡을지도 생각해 보세요.',
     "mariadb -S /tmp/r1/mysql.sock -e 'SET GLOBAL read_only=1'\nsleep 1\n"
     "g=$(mariadb -S /tmp/r1/mysql.sock -N -e 'SELECT @@gtid_binlog_pos')\n"
     "mariadb -S /tmp/r2/mysql.sock -N -e \"SELECT MASTER_GTID_WAIT('$g', 15)\"\n"
     "mariadb -S /tmp/r2/mysql.sock -e 'STOP SLAVE; RESET SLAVE ALL; SET GLOBAL read_only=0'\n"
     "mariadb -S /tmp/r1/mysql.sock -e \"CHANGE MASTER TO MASTER_HOST='127.0.0.1', MASTER_PORT=3308, MASTER_USER='repl', MASTER_PASSWORD='replpw', MASTER_USE_GTID=current_pos; START SLAVE\"\n"
     "echo /tmp/r2/mysql.sock > /opt/lab/app.sock\nsleep 4\n"
     "mariadb -S /tmp/r1/mysql.sock -e 'SHOW SLAVE STATUS\\G' | egrep 'Master_Port|Running:'\n\n"
     "# 앱 계정은 SUPER 가 없어 A 를 read_only=1 로 하면 쓰기가 즉시 거절되고 앱은 같은 번호를 재시도한다. 그 뒤의 gtid_binlog_pos 가 A 의 마지막 쓰기이고, B 가 그 GTID 까지 적용한 것을 MASTER_GTID_WAIT 가 0 으로 확인해 준다. "
     "기다리지 않고 B 를 열면 앱의 마지막 몇 번호가 B 에 없어 이후 번호와 사이에 구멍이 생기고 A 에만 남은 행 때문에 두 서버가 달라진다. "
     "A 를 B 에 붙일 때는 current_pos 를 쓴다: A 는 복제본이었던 적이 없어 gtid_slave_pos 가 비어 있고 자신의 마지막 위치는 gtid_binlog_pos 에 있다. current_pos 는 그 위치에서 이어 B 가 가진 그다음부터 받는다(이 서버에서는 slave_pos 로 이어도 같은 결과가 나왔으니 채점은 둘 다 받는다). 앱 접속 주소는 B 가 열린 뒤 마지막에 바꾼다",
     T6_SETUP,
     [chk('B 가 쓰기를 받는 primary 로 일하고 앱의 새 쓰기가 계속 들어온다', grader(T6_G, '1')), chk('A 가 B 를 따라가는 replica 로 돌고 있다', grader(T6_G, '2')),
      chk('앱이 쓴 번호가 빠지거나 겹치지 않고 두 서버가 같다', grader(T6_G, '3'))])

# ---------------------------------------------------------------- 객관식·빈칸·순서
b.choice('승격할 replica 에서 gtid_binlog_pos 는 0-2-9, gtid_slave_pos 는 0-1-8 이다',
         '서버 번호가 1 인 primary 의 `gtid_binlog_pos` 는 `0-1-8` 입니다. 서버 번호가 2 인 replica 는 지연 없이 복제 중이고, 곧 새 primary 로 올릴 예정입니다. replica 에서 두 값을 읽었더니 `gtid_binlog_pos` 는 `0-2-9`, `gtid_slave_pos` 는 `0-1-8` 이었습니다. 맞는 판단은 무엇일까요?',
         '두 번호의 가운데 숫자가 무엇을 뜻하는지, primary 의 값에 그 번호가 있는지 비교해 보세요.',
         ['번호 9 가 더 크니 replica 가 앞선 최신 상태라 승격에 유리하다', '복제가 한 건 뒤처진 것이라 곧 따라잡으면 두 값이 같아진다', '서버 번호만 다른 같은 거래의 기록이라 합쳐 보면 문제가 없다', 'replica 에서만 실행된 거래가 있어 승격 전에 정리해야 한다'], 3,
         '`gtid_slave_pos` 는 원본에서 받아 적용한 마지막 GTID 이고, `gtid_binlog_pos` 는 replica 자신의 binlog 에 마지막으로 쓰인 GTID 입니다. 가운데 숫자(서버 번호)가 2 인 `0-2-9` 는 replica 가 **직접 실행한** 거래라는 뜻이고, 원본(`0-1-8` 까지)에는 없는 이력(errant)입니다. '
         '번호가 크다고 앞선 것이 아니며(서로 다른 서버가 만든 번호라 비교 대상이 아닙니다), 지연이 아니라서 기다려도 같아지지 않습니다. 이대로 승격하면 옛 원본이 새 primary 를 따라갈 때 이 거래의 번호를 두고 오류가 나거나 데이터가 갈라집니다. 그 거래의 데이터가 필요하면 원본으로 옮기고 replica 의 이력을 정리합니다.')
b.fill('복제 오류를 덮지 않는 모드', '중복 키 같은 오류가 나면 **멈추지 않고 덮어쓰며 넘어가는 모드**(IDEMPOTENT)를 잠시 켜 두었다가, 복구가 끝나면 오류를 하나도 덮지 않는 **정상 모드**로 되돌려야 합니다. 이 모드를 정하는 서버 변수는 `slave_exec_mode` 입니다. 빈칸에 알맞은 값을 고르세요.',
       '정상 모드는 오류를 하나도 덮지 않고 그대로 멈추게 하는 모드입니다. 서버 변수 문서에서 이 변수의 값 목록을 볼 수 있습니다.',
       "SET GLOBAL slave_exec_mode='{0}';", ['STRICT', 'DEFAULT', 'SAFE', 'NORMAL', 'OFF'], [0],
       '`slave_exec_mode` 의 값은 `STRICT`(기본, 오류가 나면 멈춤)와 `IDEMPOTENT`(중복 키·없는 행 같은 오류를 덮고 넘어감) 두 가지입니다. `DEFAULT`·`SAFE`·`NORMAL`·`OFF` 는 이 변수의 값이 아닙니다. '
       'IDEMPOTENT 를 켜 둔 채 두면 이후의 진짜 데이터 어긋남도 조용히 덮이므로 복구가 끝나면 반드시 STRICT 로 되돌립니다(이 서버에서 확인했습니다).')
b.order('중복 키로 멈춘 복제를 데이터가 어긋나지 않게 되살리는 순서',
        'replica 의 SQL 스레드가 `Duplicate entry` 로 멈췄습니다. 멈춘 이벤트가 어떤 행을 넣으려 했는지 알아야 replica 의 같은 키 행과 견줄 수 있고, 그 견줌의 결과로 "건너뛰거나 / 행을 고치거나"를 정합니다. '
        '복제는 정한 조치를 끝낸 뒤에야 다시 시작하며, 마지막에는 두 서버의 데이터를 견주어 어긋남이 없는지 확인합니다. 멈춘 이유를 알기 전에는 아무것도 바꾸지 않습니다.',
        '문제 설명에서 "~전에는", "~뒤에야", "마지막에는" 같은 순서 단서를 찾아 보세요.',
        ['두 서버의 해당 표를 견주어 어긋남이 없는지 확인한다', '건너뛸지 행을 고칠지 정하고 그 조치만 한다', '멈춘 이벤트가 넣으려던 행의 내용을 읽는다', '복제를 다시 시작한다', '상태 출력에서 오류 번호와 멈춘 지점을 읽는다', 'replica 에 있는 같은 키의 행과 견준다'], [4, 2, 5, 1, 3, 0],
        '상태 출력에서 오류 번호와 멈춘 지점을 읽고 -> 멈춘 이벤트(relay log)가 넣으려던 행의 내용을 읽고 -> replica 에 있는 같은 키의 행과 견주어 -> 같은 값이면 그 거래만 건너뛰고 다르면 replica 의 행을 고치는 조치만 하고 -> 복제를 다시 시작하고 -> 마지막으로 두 서버의 표를 견줍니다. '
        '내용을 읽기 전에 건너뛰면 값이 다른 행이 틀린 채 남을 수 있고, 조치 전에 재시작하면 같은 오류로 다시 멈춥니다. 견줌은 한 이벤트가 아니라 멈출 때마다 반복되므로, 마지막 확인은 모든 이벤트가 지나간 뒤 표 전체로 합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: '''# 멈춘 이유와, relay log 의 어느 파일 어느 위치에서 멈췄는지 본다
mariadb -S /tmp/r2/mysql.sock -e 'SHOW SLAVE STATUS\\G' | grep -E 'Last_SQL_Error:|Relay_Log_File|Relay_Log_Pos'

# replica 에 지금 있는 행을 본다
mariadb -S /tmp/r2/mysql.sock -e 'SELECT * FROM shop.accounts'

''' + EX + '''# 그 위치부터 적용하지 못한 행들을 읽는다. relay log 파일은 replica 의 폴더 /tmp/r2 에 있다 (@1 은 id, @2 는 owner, @3 은 balance)
mariadb-binlog -vv --start-position=664 /tmp/r2/relay.000002 | grep '###'

# 4번과 5번은 replica 의 행과 값이 같다. 이미 들어 있으니 그 이벤트를 하나씩 건너뛴다
mariadb -S /tmp/r2/mysql.sock -e 'STOP SLAVE; SET GLOBAL sql_slave_skip_counter=1; START SLAVE'
sleep 1
mariadb -S /tmp/r2/mysql.sock -e 'STOP SLAVE; SET GLOBAL sql_slave_skip_counter=1; START SLAVE'
sleep 1

# 이제 6번에서 멈춘다. replica 의 6번은 시험으로 넣은 행이라 값이 다르다. 그 행을 지우고 이벤트가 들어오게 한다
mariadb -S /tmp/r2/mysql.sock -e 'SET sql_log_bin=0; DELETE FROM shop.accounts WHERE id=6'
mariadb -S /tmp/r2/mysql.sock -e 'STOP SLAVE; START SLAVE'
sleep 2

# 두 스레드가 Yes 인지, 두 서버의 행이 같은지 본다
mariadb -S /tmp/r2/mysql.sock -e 'SHOW SLAVE STATUS\\G' | grep Running:
mariadb -S /tmp/r1/mysql.sock -e 'SELECT * FROM shop.accounts'
mariadb -S /tmp/r2/mysql.sock -e 'SELECT * FROM shop.accounts'

# 6번까지 건너뛰면 틀린 값이 남는다. 지울 때 sql_log_bin=0 은 이 삭제를 replica 의 binlog 에 남기지 않으려는 것이다. slave_exec_mode=IDEMPOTENT 로 잠시 돌려 덮어쓰게 한 뒤 STRICT 로 되돌려도 결과가 같다''',
})

if __name__ == '__main__':
    preview(b)
