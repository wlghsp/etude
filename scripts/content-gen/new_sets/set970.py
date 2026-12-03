import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 970: MariaDB 반동기 복제 실습 (단원 74 "백업·복구와 복제", 810 GTID 복제 운영 실습 뒤).
# 단원 74 에서 IO 스레드 명령을 처음 쓰는 800·810 뒤에 둔다. DB 2차 빈틈 D(docs/research/db_book_backlog_2026-12-03.md "2차"). 415 는 반동기 복제를 퀴즈로만 묻고, 세트 원본에 rpl_semi_sync 실습이 없다(검색 0건).
# 서버 두 대(primary 3307 / replica 3308)를 한 컨테이너에 띄우는 방식과 도구는 810 에서 그대로 가져왔다(SHOW SLAVE STATUS 읽기, 따라잡기 대기).
# 샌드박스(etude-linux-db, MariaDB 10.6.23)에서 확인: 반동기는 서버에 들어 있어 플러그인 설치가 필요 없다. replica IO 스레드를 멈추면 다음 커밋이
#   rpl_semi_sync_master_timeout(2000ms 로 둔 때 2007ms) 만큼 기다린 뒤 비동기로 내려가고(status OFF, no_tx 증가) 그다음 커밋은 바로 끝난다.
#   IO 스레드를 다시 켜고 따라잡으면 status 가 저절로 ON 으로 돌아온다. wait_point 기본값은 AFTER_COMMIT(MySQL 과 다름).
#   docker exec 셸의 umask 가 0000 이면 my.cnf 가 누구나 쓸 수 있게 만들어져 mariadbd 가 무시하므로 setup 첫머리에서 umask 022 로 정한다.
# 새 각도:
#  1 반동기 켜기: primary·replica 변수, replica IO 스레드 다시 시작, 설정 파일에 남기기, 커밋이 replica 확인을 받는지(yes_tx) 확인
#  2 커밋이 몇 초씩 멈췄다가 빨라졌다: replica 가 멈춰 비동기로 내려간 상태를 상태값으로 읽고, replica 를 살려 반동기로 되돌리기
#  3 replica 가 죽어도 커밋이 0.5초 넘게 멈추면 안 된다: 타임아웃 조정(채점이 replica 를 멈추고 커밋 시간을 잰다)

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
"""

UMASK = "umask 022"
BASE = UMASK + "; " + BASE2 + "; " + sqlrun('/tmp/r1/mysql.sock', REPLU) + "; " + sqlrun('/tmp/r2/mysql.sock', REPLU) + "; " + CHGG + "; " + \
    sqlrun('/tmp/r1/mysql.sock', "CREATE DATABASE shop; CREATE TABLE shop.orders (id INT AUTO_INCREMENT PRIMARY KEY, amount INT NOT NULL); INSERT INTO shop.orders (amount) VALUES (1000),(2000);") + "; " + SYNC
def SEMI(timeout):
    return (P + f" -e 'SET GLOBAL rpl_semi_sync_master_enabled=ON, GLOBAL rpl_semi_sync_master_timeout={timeout}'; "
            + R + " -e 'SET GLOBAL rpl_semi_sync_slave_enabled=ON; STOP SLAVE IO_THREAD; START SLAVE IO_THREAD'; "
            "for i in $(seq 1 40); do [ \"$(" + P + " -N -e \"SHOW GLOBAL STATUS LIKE 'Rpl_semi_sync_master_clients'\" | cut -f2)\" = 1 ] && break; sleep 0.25; done; "
            + P + " -e 'INSERT INTO shop.orders (amount) VALUES (3000)'; " + SYNC)
def CNF(n, *lines):   # my.cnf 의 [mysqld] 에 한 줄씩 더한다 (setup 용)
    return "; ".join(f"printf '%s\\n' '{l}' >> /tmp/r{n}/my.cnf" for l in lines)
def gs(name):
    return f"$({P} -N -e \"SHOW GLOBAL STATUS LIKE '{name}'\" 2>/dev/null | cut -f2)"
def gv(sock, name):
    return f"$(mariadb -S {sock} -N -e 'SELECT @@{name}' 2>/dev/null)"
def cnf_has(n, var, valre):
    re_ = var.replace('_', '[-_]')
    return f"grep -Eiq '^[[:space:]]*(loose[-_])?{re_}[[:space:]]*=[[:space:]]*{valre}[[:space:]]*$' /tmp/r{n}/my.cnf"
ON_CHK = chk('primary 의 반동기 상태가 ON 이고 replica 하나가 붙어 있다',
             f"for i in $(seq 1 20); do [ \"{gs('Rpl_semi_sync_master_status')}\" = ON ] && [ \"{gs('Rpl_semi_sync_master_clients')}\" = 1 ] && exit 0; sleep 0.5; done; exit 1")
ACK_CHK = chk('새 커밋이 replica 의 확인을 받고 끝난다(yes_tx 증가)',
              grader(H + "for t in 1 2 3 4 5; do y0=$($P -N -e \"SHOW GLOBAL STATUS LIKE 'Rpl_semi_sync_master_yes_tx'\" | cut -f2); "
                     "$P -e 'INSERT INTO shop.orders (amount) VALUES (7)' || exit 1; y1=$($P -N -e \"SHOW GLOBAL STATUS LIKE 'Rpl_semi_sync_master_yes_tx'\" | cut -f2); "
                     "$P -e 'DELETE FROM shop.orders WHERE amount = 7'; [ $((y1 - y0)) -ge 1 ] && wait_sync 10 && exit 0; sleep 0.5; done; exit 1\n"))

b = SetBuilder(970, 'MariaDB 반동기 복제 실습: 켜고 설정에 남기기, 비동기로 내려간 커밋 찾기, 타임아웃 정하기',
               '보통 복제는 비동기라 primary 가 커밋을 알린 뒤 죽으면 replica 에 아직 안 간 주문이 사라질 수 있습니다. 반동기 복제는 커밋을 알리기 전에 replica 하나가 받았다는 확인을 기다립니다. '
               '서버 두 대로 반동기를 켜고, replica 가 멈췄을 때 커밋이 타임아웃만큼 멈췄다가 비동기로 내려가는 것을 상태값으로 읽고, 서비스가 견딜 타임아웃을 정합니다.',
               'linux-db', '데이터베이스', 74, 92, '🤝',
               [{"title": "Semisynchronous Replication", "url": "https://mariadb.com/kb/en/semisynchronous-replication/"},
                {"title": "SHOW SLAVE STATUS", "url": "https://mariadb.com/kb/en/show-replica-status/"}], 970)
b.use_case = 'primary 가 죽어도 확인받은 주문은 replica 에 남게 하고 싶을 때, 커밋이 몇 초씩 멈추는 원인이 반동기 대기인지 볼 때'

ENV = ('이 컨테이너에 MariaDB 두 대가 복제로 이어져 있습니다. **primary** 는 `mariadb -S /tmp/r1/mysql.sock`(포트 3307, 설정 `/tmp/r1/my.cnf`), '
       '**replica** 는 `mariadb -S /tmp/r2/mysql.sock`(포트 3308, 설정 `/tmp/r2/my.cnf`) 로 접속합니다. `shop.orders` 표가 복제되고 있습니다.\n\n')

# ---------------------------------------------------------------- 1 반동기 켜기
b.nt('반동기 복제 켜고 재시작 뒤에도 남기기',
     ENV + '지금은 보통(비동기) 복제입니다. 반동기 복제를 켜세요.\n'
     '- primary: 반동기 켜기, replica 확인을 기다리는 시간(타임아웃) **1000ms**\n- replica: 반동기 켜기\n'
     '- 두 서버의 `my.cnf` 의 `[mysqld]` 에도 같은 설정을 넣어 재시작 뒤에도 유지되게 합니다.\n\n'
     '끝나면 primary 의 상태값으로 반동기가 실제로 동작하는지(replica 가 붙었는지) 확인하세요.',
     'MariaDB 10.6 은 반동기가 서버에 들어 있어 변수만 켜면 됩니다. `SHOW VARIABLES LIKE \'rpl_semi%\'` 로 이름을 보세요. replica 쪽 설정은 IO 스레드(primary 에서 이벤트를 받아 오는 스레드)가 primary 에 다시 붙을 때 반영되며, `STOP SLAVE IO_THREAD` / `START SLAVE IO_THREAD` 로 그 스레드만 멈추고 다시 시작할 수 있습니다. 상태는 `SHOW GLOBAL STATUS LIKE \'Rpl_semi_sync_master%\'` 입니다.',
     "mariadb -S /tmp/r1/mysql.sock -e 'SET GLOBAL rpl_semi_sync_master_enabled = ON, GLOBAL rpl_semi_sync_master_timeout = 1000'\n"
     "mariadb -S /tmp/r2/mysql.sock -e 'SET GLOBAL rpl_semi_sync_slave_enabled = ON; STOP SLAVE IO_THREAD; START SLAVE IO_THREAD'\n"
     "printf 'rpl_semi_sync_master_enabled=ON\\nrpl_semi_sync_master_timeout=1000\\n' >> /tmp/r1/my.cnf\n"
     "printf 'rpl_semi_sync_slave_enabled=ON\\n' >> /tmp/r2/my.cnf\nsleep 1\n"
     "mariadb -S /tmp/r1/mysql.sock -e \"SHOW GLOBAL STATUS LIKE 'Rpl_semi_sync_master_%'\" | grep -E 'status|clients|yes_tx'\n\n"
     "# replica 의 IO 스레드는 primary 에 붙을 때 반동기로 붙겠다고 알린다. 그래서 replica 변수를 켠 뒤 IO 스레드를 다시 시작해야 clients 가 1 이 된다.\n"
     "# my.cnf 는 [mysqld] 가 파일의 유일한 구역이라 끝에 덧붙이면 된다(다른 구역이 있으면 [mysqld] 아래에 넣는다)",
     BASE + "; " + CLEAN,
     [chk('primary 는 반동기 켜짐, 타임아웃 1000ms', f"[ \"{gv('/tmp/r1/mysql.sock', 'rpl_semi_sync_master_enabled')}\" = 1 ] && [ \"{gv('/tmp/r1/mysql.sock', 'rpl_semi_sync_master_timeout')}\" = 1000 ]"),
      chk('replica 는 반동기 켜짐', f"[ \"{gv('/tmp/r2/mysql.sock', 'rpl_semi_sync_slave_enabled')}\" = 1 ]"),
      ON_CHK, ACK_CHK,
      chk('두 서버의 my.cnf 에 설정이 남아 있다',
          cnf_has(1, 'rpl_semi_sync_master_enabled', '(on|1)') + " && " + cnf_has(1, 'rpl_semi_sync_master_timeout', '1000') + " && " + cnf_has(2, 'rpl_semi_sync_slave_enabled', '(on|1)'))])

# ---------------------------------------------------------------- 2 비동기로 내려간 상태
STALL = (R + " -e 'STOP SLAVE IO_THREAD'; " + P + " -e 'INSERT INTO shop.orders (amount) VALUES (4100)'; "
         + P + " -e 'INSERT INTO shop.orders (amount) VALUES (4200)'; " + P + " -e 'INSERT INTO shop.orders (amount) VALUES (4300)'")
b.nt('커밋이 몇 초 멈췄다가 갑자기 빨라졌다',
     ENV + '반동기 복제(타임아웃 2000ms)를 쓰고 있습니다. 조금 전 주문 저장 하나가 2초 넘게 걸렸고, 그 뒤 주문은 다시 빨라졌습니다. 개발팀은 "빨라졌으니 문제없다" 고 합니다.\n\n'
     '1. `/tmp/q2.txt` 첫째 줄에 primary 가 지금까지 **replica 확인 없이 커밋을 끝낸 트랜잭션 수**(서버 상태값)를 숫자만 적으세요.\n'
     '2. 원인을 고쳐 다시 **반동기로 동작**하게 하세요. replica 는 primary 를 끝까지 따라잡아야 합니다.',
     'primary 의 `Rpl_semi_sync_master_%` 상태값과 replica 의 `SHOW SLAVE STATUS\\G` 를 함께 보세요. 반동기는 타임아웃 동안 확인이 안 오면 어떻게 되는지 떠올려 보세요.',
     "mariadb -S /tmp/r1/mysql.sock -e \"SHOW GLOBAL STATUS LIKE 'Rpl_semi_sync_master_%'\"    # status OFF, clients 0\n"
     "mariadb -S /tmp/r1/mysql.sock -N -e \"SHOW GLOBAL STATUS LIKE 'Rpl_semi_sync_master_no_tx'\" | cut -f2 > /tmp/q2.txt\n"
     "mariadb -S /tmp/r2/mysql.sock -e 'SHOW SLAVE STATUS\\G' | grep -E 'Slave_(IO|SQL)_Running:'   # IO: No\n"
     "mariadb -S /tmp/r2/mysql.sock -e 'START SLAVE IO_THREAD'\nsleep 2\n"
     "mariadb -S /tmp/r1/mysql.sock -e \"SHOW GLOBAL STATUS LIKE 'Rpl_semi_sync_master_status'\"   # ON\n\n"
     "# replica 확인이 타임아웃 안에 오지 않으면 primary 는 기다리기를 멈추고 비동기로 내려간다(status OFF). 그 뒤 커밋은 빠르지만 replica 에 간다는 보장이 없다.\n"
     "# 빨라진 것이 오히려 위험 신호다. replica 가 다시 붙어 따라잡으면 반동기는 저절로 ON 으로 돌아온다. no_tx 가 늘어나는지 감시한다",
     BASE + "; " + SEMI(2000) + "; " + CNF(1, 'rpl_semi_sync_master_enabled=ON', 'rpl_semi_sync_master_timeout=2000') + "; " + CNF(2, 'rpl_semi_sync_slave_enabled=ON') + "; " + STALL + "; " + CLEAN,
     [chk('첫째 줄이 확인 없이 끝난 커밋 수와 같다',
          f"n=\"{gs('Rpl_semi_sync_master_no_tx')}\"; [ -n \"$n\" ] && [ \"$(sed -n 1p /tmp/q2.txt 2>/dev/null | tr -d ' \\r')\" = \"$n\" ]"),
      ON_CHK,
      chk('replica 가 primary 를 끝까지 따라잡았다', grader(H + "wait_sync 10\n")),
      ACK_CHK])

# ---------------------------------------------------------------- 3 타임아웃 정하기
TIMED = grader(H + "$R -e 'STOP SLAVE IO_THREAD' >/dev/null 2>&1; s=$(date +%s%N); $P -e 'INSERT INTO shop.orders (amount) VALUES (8)'; e=$(date +%s%N); "
               "$P -e 'DELETE FROM shop.orders WHERE amount = 8'; $R -e 'START SLAVE IO_THREAD' >/dev/null 2>&1; ms=$(( (e - s) / 1000000 )); echo \"$ms\" > /tmp/.g_ms; "
               "for i in $(seq 1 20); do [ \"$($P -N -e \"SHOW GLOBAL STATUS LIKE 'Rpl_semi_sync_master_status'\" | cut -f2)\" = ON ] && break; sleep 0.25; done; [ $ms -le 1200 ]\n")
b.nt('replica 가 죽어도 커밋은 0.5초 넘게 멈추지 않게',
     ENV + '반동기 복제가 기본 타임아웃으로 켜져 있습니다. 결제팀 요구는 이렇습니다: "replica 가 죽거나 끊겨도 결제 커밋이 **0.5초 넘게** 멈추면 안 된다. 그 대신 replica 가 살아 있을 때는 반동기로 확인을 받아야 하니, 네트워크가 잠깐 느린 정도로 비동기로 내려가지 않게 **0.1초는** 기다려 달라."\n\n'
     '설정을 고쳐 이 요구를 맞추세요. 재시작 뒤에도 유지되어야 합니다. 채점은 replica 를 잠깐 멈추고 커밋 하나의 시간을 잽니다.',
     '지금 타임아웃 값부터 보세요(`SHOW VARIABLES LIKE \'rpl_semi_sync_master_timeout\'`, 단위는 밀리초). 반동기를 끄면 두 번째 요구를 못 맞춥니다.',
     "mariadb -S /tmp/r1/mysql.sock -e \"SHOW VARIABLES LIKE 'rpl_semi_sync_master_timeout'\"   # 10000 (10초)\n"
     "mariadb -S /tmp/r1/mysql.sock -e 'SET GLOBAL rpl_semi_sync_master_timeout = 500'\n"
     "sed -i 's/^rpl_semi_sync_master_timeout=.*/rpl_semi_sync_master_timeout=500/' /tmp/r1/my.cnf\ngrep semi /tmp/r1/my.cnf\n\n"
     "# 타임아웃은 'replica 확인을 최대 얼마나 기다릴까' 다. 길면 replica 장애 때 모든 커밋이 그만큼 멈추고, 짧으면 네트워크가 잠깐 느려도 비동기로 자주 내려간다.\n"
     "# 내려간 동안은 확인 없이 커밋하므로 그 사이 primary 가 죽으면 잃을 수 있다. 그래서 no_tx·status 를 감시한다",
     BASE + "; " + SEMI(10000) + "; " + CNF(1, 'rpl_semi_sync_master_enabled=ON', 'rpl_semi_sync_master_timeout=10000') + "; " + CNF(2, 'rpl_semi_sync_slave_enabled=ON') + "; " + CLEAN,
     [chk('반동기는 켜진 채로, 타임아웃이 100ms 이상 500ms 이하다',
          f"t=\"{gv('/tmp/r1/mysql.sock', 'rpl_semi_sync_master_timeout')}\"; [ \"{gv('/tmp/r1/mysql.sock', 'rpl_semi_sync_master_enabled')}\" = 1 ] && [ -n \"$t\" ] && [ \"$t\" -ge 100 ] && [ \"$t\" -le 500 ]"),
      chk('my.cnf 의 타임아웃도 100ms 이상 500ms 이하다',
          "t=$(grep -Ei '^[[:space:]]*(loose[-_])?rpl[-_]semi[-_]sync[-_]master[-_]timeout[[:space:]]*=' /tmp/r1/my.cnf | tail -1 | sed 's/.*=[[:space:]]*//; s/[[:space:]]*$//'); [ -n \"$t\" ] && [ \"$t\" -ge 100 ] && [ \"$t\" -le 500 ]"),
      chk('replica 를 멈춘 채 커밋해도 빨리 끝난다', TIMED),
      ON_CHK, ACK_CHK])

# ---------------------------------------------------------------- 객관식·빈칸·순서
b.choice('반동기 복제가 보장하는 것',
         '반동기 복제가 켜져 있고 정상 동작(status ON) 중입니다. 클라이언트가 COMMIT 성공을 받았다면 무엇이 보장될까요?',
         'replica 가 이벤트를 "받은 것" 과 "적용한 것" 을 구분해 보세요.',
         ['replica 하나 이상이 그 트랜잭션을 받아 relay log 에 썼다. 아직 적용되지 않았을 수는 있다',
          '모든 replica 가 그 트랜잭션을 적용까지 마쳐서, 바로 replica 에서 읽어도 새 값이 보인다',
          'replica 하나가 적용까지 마쳤으므로, 그 replica 에서 읽으면 언제나 새 값이 보인다',
          'primary 가 죽어도 그 트랜잭션은 모든 replica 에 반드시 남고 적용까지 이어진다'], 0,
         '반동기에서 primary 는 replica 하나가 이벤트를 받아 relay log 에 기록했다는 확인(ACK)을 기다립니다. 적용(SQL 스레드 실행)까지 기다리지는 않으므로 replica 에서 바로 읽으면 옛 값이 보일 수 있고, 모든 replica 를 기다리지도 않습니다. '
         '그래도 primary 가 죽었을 때 확인받은 트랜잭션은 적어도 한 replica 의 relay log 에 있으니, 그 replica 를 올리면 잃지 않습니다. 타임아웃으로 비동기로 내려간 동안은 이 보장도 없습니다.')
b.choice('AFTER_COMMIT 과 AFTER_SYNC',
         'MariaDB 10.6 의 `rpl_semi_sync_master_wait_point` 기본값은 `AFTER_COMMIT` 입니다. `AFTER_SYNC` 로 바꾸면 무엇이 달라질까요?',
         'replica 확인을 기다리는 시점이 엔진 커밋 앞인지 뒤인지, 그 사이 다른 세션이 무엇을 볼 수 있는지 생각해 보세요.',
         ['binlog 에 쓴 뒤 엔진 커밋 전에 기다려서, 확인 전의 값을 다른 세션이 먼저 보는 일이 없다',
          '엔진 커밋을 끝낸 뒤 기다려서, 다른 세션은 확인 전에도 새 값을 볼 수 있게 된다',
          'replica 가 적용까지 마칠 때까지 기다려서, replica 에서 읽어도 언제나 새 값이 보인다',
          '모든 replica 의 확인을 기다려서, replica 가 여럿이면 커밋이 가장 느린 replica 에 맞춰진다'], 0,
         '`AFTER_SYNC` 는 binlog 에 쓰고 replica 확인을 받은 다음 엔진 커밋을 합니다. 그래서 확인 전의 값을 다른 세션이 볼 수 없고, primary 가 그 순간 죽어도 "누군가 이미 본 주문이 새 primary 에는 없는" 일이 생기지 않습니다. '
         '`AFTER_COMMIT`(MariaDB 기본)은 엔진 커밋 뒤에 기다리므로 그 사이 다른 세션이 새 값을 볼 수 있습니다. 둘 다 replica 하나의 수신 확인만 기다리고 적용까지 기다리지는 않습니다.')
b.fill('반동기가 지금 동작하는지 보기',
       'primary 가 지금 반동기로 동작하는지(타임아웃으로 비동기로 내려가지 않았는지) 보는 상태값입니다. 빈칸을 채우세요.',
       '켜졌는지(ON) 꺼졌는지(OFF)를 보여 주는 이름입니다.',
       "SHOW GLOBAL STATUS LIKE 'Rpl_semi_sync_master_{0}';",
       ['status', 'enabled', 'clients', 'timeout', 'yes_tx'], [0],
       '`Rpl_semi_sync_master_status` 는 지금 반동기로 동작 중이면 ON, 타임아웃으로 비동기로 내려갔거나 꺼져 있으면 OFF 입니다. `rpl_semi_sync_master_enabled` 는 켜 두었는지를 보여 주는 설정 변수라 내려간 상태에서도 ON 입니다. '
       '`clients` 는 반동기로 붙은 replica 수, `yes_tx`·`no_tx` 는 확인을 받은·못 받은 커밋 수, `timeout` 은 상태값이 아니라 설정 변수입니다.')
b.order('운영 중인 복제에 반동기를 켜는 순서',
        '비동기로 돌던 primary·replica 한 쌍에 반동기를 켜고 확인하는 순서로 놓으세요. 설정은 primary 쪽을 먼저 하고 replica 쪽을 합니다.',
        'replica 쪽 설정은 IO 스레드가 primary 에 다시 붙을 때 반영됩니다. 확인은 켠 뒤에 합니다.',
        ['replica 에서 STOP SLAVE IO_THREAD; START SLAVE IO_THREAD 로 다시 붙인다',
         'primary 에서 rpl_semi_sync_master_enabled 와 타임아웃을 켠다',
         'primary 의 Rpl_semi_sync_master_status·clients 로 붙었는지 확인하고 my.cnf 에 남긴다',
         'replica 에서 rpl_semi_sync_slave_enabled 를 켠다'], [1, 3, 0, 2],
        'primary 가 먼저 반동기를 받을 준비를 해 두고(그래야 replica 가 붙자마자 확인을 주고받음), replica 에서 반동기를 켠 뒤 IO 스레드를 다시 시작해야 replica 가 반동기 클라이언트로 붙습니다. 그다음 primary 의 status 가 ON, clients 가 1 인지 보고, 두 서버 my.cnf 에 남겨 재시작 뒤에도 유지합니다.')

if __name__ == '__main__':
    preview(b)
