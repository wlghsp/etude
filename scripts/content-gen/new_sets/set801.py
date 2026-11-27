import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 801: 트랜잭션·동시성 실습 5 (단원 73 "트랜잭션·동시성과 문제 해결" 의 다섯 번째 실습 짝, 주제 "DB 장애 상황집 2"). 방향(사용자 결정): SQL 을 쓰는 연습이 아니라, 살아 있는 서버의 상태
# (processlist·innodb_trx·상태 카운터·사용자 통계·메타데이터 락 목록)에서 원인을 읽고 가장 작은 변경으로 고치는 판단을 훈련한다. 채점은 모두 서버의 실제 상태·동작만 읽는다.
# 비교한 세트(데이터베이스 분야 터미널·퀴즈 전체 + 단원 73 퀴즈 + 형제 세트 set641~800):
#  - 502(열린 트랜잭션 하나를 찾아 KILL·락 대기·데드락 만들기), 503(Too many connections: app 계정 세션을 전부 KILL, Lock wait timeout: 트랜잭션 하나 KILL), 513(폭주 세션 KILL QUERY·느린 쿼리),
#    558(ALTER 의 State 읽기·열린 트랜잭션 KILL·ALTER 뒤에 줄 선 SELECT), 559(접속 실패 횟수 값 읽기), 665(계정별 접속 수 제한·한 계정 세션 한꺼번에 끊기), 727(wait_timeout 로 끊기는 야간 스크립트),
#    757·758(데드락 기록·인덱스 없는 락), 768(ERROR 1129 호스트 차단·접속당 메모리·FTWRL 읽기 잠금·replica 지연), 784(데드락·번진 락 대기의 뿌리·1205·init_connect·1665), 793(접속 위치별 권한·설정 재시작 실패),
#    767(Redis 연결 한도), 800(백업·replica)
#  - 단원 73 퀴즈(87·502·503·513·557·558·637·638·758·784): 격리 수준·MVCC·데드락 줄이기·재시도·SAVEPOINT·락 종류·Too many connections 해결 순서·ALTER 안전 순서·번진 락 대기 순서. 이 세트의 실습은 모두 다른 상황이다.
# 이 세트의 새 각도(해당 도구·상황을 DB 에서 질의해 확인했다. metadata_lock_info / userstat / idle_transaction_timeout / CONNECTION ADMIN / extra_port / Innodb_history_list_length 터미널 과제 어디에도 없음):
#  1 접속이 가득 찼다(1040): 세션 수가 많은 계정이 범인이 아니라 '놀고만 있는 접속을 쌓는' 계정이 범인이다. 같은 수의 접속을 쓰는 정상 풀·일하는 긴 작업은 끊지 않고, 한도를 올리지 않고, 앞으로 놀고 있는 접속이 서버에서 정리되게 한다
#    (503:5 는 app 의 세션을 모두 KILL 하고 끝, 665 는 계정별 한도 제한, 727 은 wait_timeout 이 짧아 끊기는 쪽의 문제 — 여기서는 wait_timeout 이 너무 길어 쌓이는 쪽)
#  2 ALTER 가 'Waiting for table metadata lock' 에서 멈췄다: 막는 세션은 읽고 놀고 있는 트랜잭션인데 다른 표를 읽고 있는 놀고 있는 트랜잭션이 여럿이라 시각·세션 수로는 못 고른다. 어느 세션이 어느 표의 메타데이터 락을 쥐는지(METADATA_LOCK_INFO)로 범인만 끊는다
#    (558 의 ALTER 과제는 State 문자열 읽기와 열린 트랜잭션 하나 KILL: innodb_trx 에는 표 이름이 없어서 이 방법이 통하지 않는 상황)
#  3 undo 가 쌓인다(History list length 가 계속 늘어난다): 락도 대기도 없고 오래된 순도 아니다. 읽기 시점을 붙들고 있는 트랜잭션은 격리 수준으로 가려낸다 (768 은 이 증상을 객관식 하나로만 묻고, 502 는 LIMIT 1 로 아무거나 끊는다)
#  4 Aborted_connects 가 계속 오른다: 서버 안에서 주기적으로 접속하는 클라이언트 셋 중 하나가 옛 비밀번호로 계속 실패한다. 계정은 그대로 두고 어느 클라이언트인지 서버 통계로 찾아 그 클라이언트의 설정만 고친다 (559 는 카운터 값 읽기, 768:1 은 호스트 차단 한도, 503:1 은 알려 준 파일을 고침)
#  5 앱이 트랜잭션을 열고 방치하는 일이 반복된다: 앱은 못 고친다. 서버가 놀고 있는 트랜잭션만 스스로 끊게 하되 트랜잭션 없는 놀고 있는 연결과 일하는 트랜잭션은 건드리지 않는다
#  6 접속이 가득 차면 점검용 운영 계정도 못 들어온다: 한도를 올리지 않고, 서버를 바꾸는 권한(SUPER)을 주지 않고 운영자가 들어올 길을 남긴다 (권한 하나를 주는 방법, 서버 설정으로 예비 포트를 여는 방법 둘 다 정답)
# 객관식(Aborted_connects 와 Aborted_clients 의 차이를 상황으로 묻기), 빈칸(접속 한도를 정할 때 보는 상태 값), 순서(History list length 증가에 대응하는 순서)
# 채점: 모두 서버 상태·동작에서 읽는다(참조 파일 없음). 시간이 걸리는 점검은 한 과제에서 15초를 넘지 않게 짧게 잡고, 상태를 바꾸는 점검은 끝에서 되돌린다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

STOP = "mariadb-admin shutdown >/dev/null 2>&1; for i in $(seq 1 30); do mariadb-admin ping >/dev/null 2>&1 || break; sleep 0.5; done"
CFG0 = '/var/tmp/.mycnf801'
RESET = f"[ -d {CFG0} ] || cp -a /etc/mysql {CFG0}; if ! diff -rq /etc/mysql {CFG0} >/dev/null 2>&1; then {STOP}; rm -rf /etc/mysql; cp -a {CFG0} /etc/mysql; fi"
PRE = "pkill -f '^sh /opt/lab/' >/dev/null 2>&1; pkill -f '^sleep 72[0-9][0-9]$' >/dev/null 2>&1; true"
KILL = ("mariadb -N -e \"SELECT CONCAT('KILL ',id,';') FROM information_schema.processlist WHERE id<>CONNECTION_ID() AND user NOT IN ('system user','event_scheduler')\" > /tmp/.k.sql 2>/dev/null; "
        "mariadb --force < /tmp/.k.sql >/dev/null 2>&1; rm -f /tmp/.k.sql; true")
USERS = ['svc_orders', 'svc_catalog', 'svc_report', 'app_web', 'app_batch', 'app_report', 'app_pay', 'app_writer', 'migrator', 'reporter', 'svc_metrics', 'svc_backup', 'probe', 'ops', 'svc_app']
def base(maxconn=True):
    s = ("SET GLOBAL wait_timeout=28800; SET GLOBAL interactive_timeout=28800; SET GLOBAL idle_transaction_timeout=0; SET GLOBAL idle_write_transaction_timeout=0; SET GLOBAL idle_readonly_transaction_timeout=0; "
         "SET GLOBAL userstat=0; SET GLOBAL general_log=0; SET GLOBAL max_connect_errors=100; ")
    if maxconn:
        s += "SET GLOBAL max_connections=151; "
    s += " ".join(f"DROP USER IF EXISTS '{u}'@'localhost';" for u in USERS) + " DROP DATABASE IF EXISTS lab; "
    return s

def setup(sql='', post='', cfgs=(), maxconn=True):
    """이전 과제의 접속·프로세스·설정을 정리하고(설정 파일이 바뀌었으면 서버를 내렸다 올린다) 서버를 처음 상태로 만든 뒤 sql 을 넣는다"""
    s = PRE + "; " + RESET + "; rm -rf /opt/lab /srv/runbook /etc/lab-clients; mkdir -p /opt/lab"
    if cfgs:
        s += "; " + STOP + "; " + "; ".join(put(p, t) for p, t in cfgs)
    s += "; " + DBUP + "; " + KILL + "; sleep 1; mariadb -e \"UNINSTALL SONAME 'metadata_lock_info'\" >/dev/null 2>&1"
    s += "; " + put('/tmp/.s801.sql', base(maxconn) + sql) + "; mariadb --default-character-set=utf8mb4 < /tmp/.s801.sql; rm -f /tmp/.s801.sql"
    return s + post

def grader(code, args=''):
    """채점 스크립트는 파일로 풀어 실행하고 지운다 (셸 따옴표가 겹치지 않게)"""
    return put('/tmp/.g.sh', code) + f"; sh /tmp/.g.sh {args}; r=$?; rm -f /tmp/.g.sh /tmp/.g_*; [ $r = 0 ]"

def hold(user, pw, n, secs, stmt='select 1;'):
    """접속을 맺고 문장 하나를 실행한 뒤 아무 일도 하지 않는(Sleep) 세션 n 개"""
    return f"for i in $(seq 1 {n}); do ( (echo '{stmt}'; exec sleep {secs}) | mariadb -u{user} -p{pw} >/dev/null 2>&1 ) & done"

def wait_count(cond, n, tries=40):
    return f"for i in $(seq 1 {tries}); do [ \"$(mariadb -N -e \"SELECT COUNT(*) FROM information_schema.processlist WHERE {cond}\")\" -ge {n} ] && break; sleep 0.5; done"

b = SetBuilder(801, '트랜잭션·동시성 실습 5: DB 장애 상황집 2 — 놀고만 있는 접속이 한도를 채운 서버, 메타데이터 락에 멈춘 ALTER, 쌓이기만 하는 undo, 계속 오르는 Aborted_connects, 방치된 트랜잭션, 한도가 차도 들어올 수 있는 운영 계정',
               '개발자와 운영자가 실제로 만나는 DB 장애를 살아 있는 서버의 상태에서 진단합니다. 놀고 있는 접속만 쌓는 풀 때문에 접속이 가득 찬 서버, 다른 표를 읽는 놀고 있는 트랜잭션이 여럿인 가운데 ALTER 를 막는 세션, 락도 대기도 없이 쌓이는 undo 의 원인 트랜잭션, '
               '접속 실패 카운터를 올리는 클라이언트, 앱을 고칠 수 없을 때 서버가 방치된 트랜잭션을 스스로 정리하게 하는 설정, 접속이 가득 차도 운영자가 들어올 길을 남기는 방법을 다룹니다. 정답은 SQL 문법이 아니라 상태를 읽고 가장 작은 변경으로 고치는 판단입니다.',
               'linux-db', '데이터베이스', 73, 90, '🚑',
               [{"title": "METADATA_LOCK_INFO", "url": "https://mariadb.com/kb/en/metadata-lock-info-plugin/"}, {"title": "Server System Variables", "url": "https://mariadb.com/kb/en/server-system-variables/"},
                {"title": "User Statistics", "url": "https://mariadb.com/kb/en/user-statistics/"}, {"title": "Server Status Variables", "url": "https://mariadb.com/kb/en/server-status-variables/"},
                {"title": "Thread Pool in MariaDB (extra_port)", "url": "https://mariadb.com/kb/en/thread-pool-in-mariadb/"}], 801)

# ---------------------------------------------------------------- 1 접속이 가득 찼다: 놀고 있는 접속을 쌓는 쪽
CATP = "#!/bin/sh\n# 상품 조회 풀의 연결 하나: 2초마다 쿼리를 보낸다 (일하는 풀)\nwhile :; do echo 'select 1;'; sleep 2; done | mariadb -usvc_catalog -pCat-5521 >/dev/null 2>&1\n"
T1_SQL = ("CREATE USER 'svc_orders'@'localhost' IDENTIFIED BY 'Ord-4182'; CREATE USER 'svc_catalog'@'localhost' IDENTIFIED BY 'Cat-5521'; CREATE USER 'svc_report'@'localhost' IDENTIFIED BY 'Rpt-6103'; "
          "SET GLOBAL max_connections=20;")
T1_POST = ("; " + put('/opt/lab/pool_ping.sh', CATP) + "; "
           "for i in 1 2 3 4; do setsid sh /opt/lab/pool_ping.sh </dev/null >/dev/null 2>&1 & done; sleep 1; "
           "(mariadb -usvc_orders -pOrd-4182 -e 'SELECT SLEEP(7202)' >/dev/null 2>&1 &); (mariadb -usvc_report -pRpt-6103 -e 'SELECT SLEEP(7203)' >/dev/null 2>&1 &); sleep 1; "
           + hold('svc_orders', 'Ord-4182', 14, 7201) + "; sleep 3; "
           "for k in 1 2 3 4 5 6; do [ \"$(mariadb -N -e \"SELECT COUNT(*) FROM information_schema.processlist WHERE user LIKE 'svc\\\\_%'\")\" -ge 20 ] && break; "
           + hold('svc_orders', 'Ord-4182', 1, 7201) + "; sleep 1; done; sleep 8")
T1_G = r"""q(){ mariadb -N -e "$1"; }
case "$1" in
1) [ "$(q 'SELECT @@global.max_connections')" = 20 ] && [ "$(q "SELECT COUNT(*) FROM information_schema.processlist WHERE user NOT IN ('system user','event_scheduler')")" -le 15 ] ;;
2) [ "$(q "SELECT COUNT(*) FROM information_schema.processlist WHERE user='svc_orders' AND command='Query' AND info LIKE 'SELECT SLEEP%'")" = 1 ] && [ "$(q "SELECT COUNT(*) FROM information_schema.processlist WHERE user='svc_report' AND command='Query'")" = 1 ] ;;
3) [ "$(q "SELECT COUNT(*) FROM information_schema.processlist WHERE user='svc_catalog'")" -ge 4 ] ;;
4) w=$(timeout 8 mariadb -usvc_orders -pOrd-4182 -N -e 'SELECT @@session.wait_timeout' 2>/dev/null); [ -n "$w" ] && [ "$w" -ge 30 ] && [ "$w" -le 900 ] ;;
esac
"""
b.nt('주문 서비스에서 ERROR 1040 이 쏟아진다: 접속 20개가 모두 찼다',
     '서버의 `max_connections` 는 20 이고 지금 20개가 모두 차서 서비스 앱이 `ERROR 1040 Too many connections` 를 받습니다. (root 는 예외로 한 칸 더 들어올 수 있어 지금도 접속됩니다. 다만 그 한 칸뿐이라 root 접속을 동시에 둘 열 수는 없습니다.) '
     '계정은 `svc_orders`, `svc_catalog`, `svc_report` 세 개입니다. 접속 수와 세션이 하는 일을 보고 원인을 가려, **다음 조건으로** 고치세요.\n\n'
     '- 한도(`max_connections`)를 올려서 덮지 않는다.\n- 지금 일하고 있는 세션(진행 중인 쿼리와 계속 쿼리를 보내는 풀의 연결)은 끊지 않는다.\n- 접속 여유를 만들고(5칸 이상), 앞으로 이런 접속이 다시 쌓이지 않도록 **서버 쪽 예방**도 해 둔다: 새로 맺는 접속이 놀고 있으면 서버가 스스로 끊게 하되, 그 허용 시간은 **30초에서 900초 사이**로 정한다. (앱 풀 설정은 지금 고칠 수 없습니다.)',
     '접속 수가 가장 많은 계정이 무조건 범인은 아닙니다. 세션마다 지금 무슨 일을 하는지(Command 와 Time)를 계정별로 묶어서 비교해 보세요. 이미 맺어진 접속에는 소급 적용되지 않는 설정이 있다는 점도 생각해 보세요.',
     "mariadb -e \"SELECT user, command, COUNT(*), MAX(time) FROM information_schema.processlist WHERE user NOT IN ('system user') GROUP BY user, command\"\n"
     "mariadb -N -e \"SELECT CONCAT('KILL ',id,';') FROM information_schema.processlist WHERE user='svc_orders' AND command='Sleep'\" > /tmp/k.sql\n"
     "mariadb < /tmp/k.sql\n"
     "mariadb -e \"SET GLOBAL wait_timeout=300\"\n"
     "mariadb -usvc_orders -pOrd-4182 -N -e 'SELECT @@session.wait_timeout'    # 새 접속은 300\n\n"
     "# 계정별로 묶어 보면 svc_orders 는 놀고 있는(Sleep) 접속 14개가 시간이 갈수록 Time 이 커지고, svc_catalog 의 접속 4개도 Sleep 이지만 Time 이 0~2 에서 계속 리셋됩니다(2초마다 쿼리를 보내는 일하는 풀). "
     "svc_orders 의 쿼리 실행 중인 세션 하나와 svc_report 의 세션은 일하는 중입니다. 그래서 svc_orders 의 Command 가 Sleep 인 세션만 KILL 합니다(계정 전체를 끊으면 일하는 작업까지 잃습니다). "
     "예방은 wait_timeout 입니다. 기본값 28800초(8시간)라서 앱이 반납하지 못하고 방치한 접속이 하루 종일 한도를 차지합니다. 값을 줄이면 놀고 있는 접속을 서버가 스스로 끊습니다. "
     "단, 이미 맺어진 접속에는 소급 적용되지 않으므로(그래서 KILL 이 필요하다) 새로 맺는 접속부터 적용됩니다. 너무 짧게 잡으면 한가한 정상 풀의 연결까지 끊어 앱이 끊긴 연결로 쿼리를 보내다 오류가 나므로 앱 풀의 유휴 한도보다 길게 잡아야 합니다. "
     "한도(max_connections)를 올리면 누수가 한도를 늘린 만큼 더 쌓일 뿐이고 접속당 메모리도 늘어납니다",
     setup(T1_SQL, T1_POST),
     [chk('접속 한도는 그대로이고 여유 접속이 5칸 이상 남았다', grader(T1_G, '1')),
      chk('진행 중이던 주문 내보내기와 보고서 쿼리는 계속 실행 중이다', grader(T1_G, '2')),
      chk('쿼리를 계속 보내는 상품 조회 풀의 연결은 4개 모두 살아 있다', grader(T1_G, '3')),
      chk('같은 일이 되풀이되지 않도록 서버 쪽 예방이 되어 있다', grader(T1_G, '4'))])

# ---------------------------------------------------------------- 2 ALTER 가 메타데이터 락에서 멈췄다: 범인은 어느 표를 읽고 있나
T2_SQL = ("CREATE DATABASE lab; USE lab; "
          "CREATE TABLE lab.orders (id INT AUTO_INCREMENT PRIMARY KEY, customer_id INT NOT NULL, amount INT NOT NULL, status VARCHAR(10) NOT NULL) ENGINE=InnoDB; "
          "INSERT INTO lab.orders (customer_id, amount, status) SELECT seq % 500, (seq * 3) % 9000, 'paid' FROM seq_1_to_5000; "
          "CREATE TABLE lab.order_items (id INT PRIMARY KEY, order_id INT NOT NULL, qty INT NOT NULL) ENGINE=InnoDB; INSERT INTO lab.order_items SELECT seq, seq, 1 FROM seq_1_to_100; "
          "CREATE TABLE lab.customers (id INT PRIMARY KEY, name VARCHAR(20)) ENGINE=InnoDB; INSERT INTO lab.customers SELECT seq, CONCAT('c', seq) FROM seq_1_to_100; "
          "CREATE TABLE lab.products (id INT PRIMARY KEY, name VARCHAR(20)) ENGINE=InnoDB; INSERT INTO lab.products SELECT seq, CONCAT('p', seq) FROM seq_1_to_100; "
          "CREATE USER 'app_web'@'localhost' IDENTIFIED BY 'Web-1157'; CREATE USER 'app_batch'@'localhost' IDENTIFIED BY 'Bat-2284'; CREATE USER 'app_report'@'localhost' IDENTIFIED BY 'Rpt-2210'; "
          "CREATE USER 'app_pay'@'localhost' IDENTIFIED BY 'Pay-7790'; CREATE USER 'migrator'@'localhost' IDENTIFIED BY 'Mig-3377'; "
          "GRANT SELECT ON lab.* TO 'app_web'@'localhost'; GRANT SELECT ON lab.* TO 'app_batch'@'localhost'; GRANT SELECT ON lab.* TO 'app_report'@'localhost'; GRANT SELECT ON lab.* TO 'app_pay'@'localhost'; "
          "GRANT ALL ON lab.* TO 'migrator'@'localhost';")
def trx_session(user, pw, table, secs):
    return f"( (echo 'START TRANSACTION; SELECT COUNT(*) FROM lab.{table};'; exec sleep {secs}) | mariadb -u{user} -p{pw} >/dev/null 2>&1 ) &"
T2_POST = ("; " + trx_session('app_web', 'Web-1157', 'order_items', 7201) + " sleep 1; " + trx_session('app_report', 'Rpt-2210', 'orders', 7202) + " sleep 1; "
           + trx_session('app_batch', 'Bat-2284', 'customers', 7203) + " sleep 1; "
           "( (echo 'SELECT COUNT(*) FROM lab.orders;'; exec sleep 7204) | mariadb -uapp_pay -pPay-7790 >/dev/null 2>&1 ) & sleep 1; "
           "(mariadb -umigrator -pMig-3377 lab -e 'ALTER TABLE orders ADD COLUMN memo VARCHAR(40) NULL' >/dev/null 2>&1 &); "
           + wait_count("state='Waiting for table metadata lock'", 1) + "; sleep 1")
T2_G = r"""q(){ mariadb -N -e "$1"; }
case "$1" in
1) for i in 1 2 3 4 5 6; do [ "$(q "SELECT COUNT(*) FROM information_schema.columns WHERE table_schema='lab' AND table_name='orders'")" -ge 5 ] && break; sleep 1; done
   [ "$(q "SELECT COUNT(*) FROM information_schema.columns WHERE table_schema='lab' AND table_name='orders'")" -ge 5 ] && [ "$(q 'SELECT COUNT(*) FROM lab.orders')" = 5000 ] ;;
2) [ "$(q "SELECT COUNT(*) FROM information_schema.innodb_trx t JOIN information_schema.processlist p ON p.id=t.trx_mysql_thread_id WHERE p.user IN ('app_web','app_batch')")" = 2 ] ;;
3) [ "$(q "SELECT COUNT(*) FROM information_schema.processlist WHERE user='app_pay'")" -ge 1 ] ;;
esac
"""
b.nt('운영 표에 컬럼을 추가하는 ALTER 가 끝나지 않는다: 놀고 있는 세션이 여럿이다',
     '`lab.orders` 에 컬럼을 추가하는 ALTER(`migrator` 계정)를 걸었는데 몇 분째 끝나지 않고 `Waiting for table metadata lock` 에서 멈춰 있습니다. 서버에는 앱 계정들의 놀고 있는(Sleep) 세션이 여럿 있고, '
     '그중 일부는 트랜잭션을 열어 둔 채입니다(어느 표를 읽었는지는 세션 목록에 나오지 않습니다). 원인 세션만 정리해 **ALTER 가 끝나게** 하세요.\n\n'
     '- ALTER 를 건 세션을 죽이지 말고, 이 표와 상관없는 다른 세션은 건드리지 않습니다. (`lab.order_items` 는 `lab.orders` 와 다른 표입니다.)\n- 끝나면 `lab.orders` 에 컬럼이 늘어 있고 행 5000개가 그대로여야 합니다.',
     '트랜잭션을 연 세션은 읽기만 해도 그 표의 메타데이터 락을 쥡니다. innodb_trx 에는 표 이름이 없으니, 서버가 메타데이터 락의 주인을 표별로 보여 주는 방법이 있는지 찾아보세요. 기본으로는 켜져 있지 않을 수 있습니다.',
     "mariadb -e \"SELECT id, user, command, time, state FROM information_schema.processlist\"       # ALTER 는 Waiting for table metadata lock, 나머지는 Sleep\n"
     "mariadb -e \"INSTALL SONAME 'metadata_lock_info'\"\n"
     "mariadb -e \"SELECT m.thread_id, p.user, m.lock_mode, m.table_name FROM information_schema.metadata_lock_info m JOIN information_schema.processlist p ON p.id=m.thread_id WHERE m.table_schema='lab'\"\n"
     "ID=$(mariadb -N -e \"SELECT thread_id FROM information_schema.metadata_lock_info WHERE table_schema='lab' AND table_name='orders' AND lock_mode='MDL_SHARED_READ'\")\n"
     "mariadb -e \"KILL $ID\"\nsleep 2\nmariadb lab -e 'SHOW COLUMNS FROM orders'\n\n"
     "# 트랜잭션을 연 채 놀고 있는 세션은 읽은 표마다 MDL_SHARED_READ 를 쥐고 있어서, ALTER 가 필요로 하는 독점 락을 기다립니다. innodb_trx 에는 표 이름이 없고 processlist 의 Info 는 놀고 있으면 NULL 이라, "
     "metadata_lock_info 플러그인(INSTALL SONAME 'metadata_lock_info')으로 표별 락 주인을 봅니다. 이 서버에는 order_items 를 읽는 세션과 customers 를 읽는 세션이 따로 있고, orders 의 MDL_SHARED_READ 주인은 app_report 의 세션 하나뿐입니다. "
     "가장 오래 열린 트랜잭션이나 세션 수가 아니라 표로 고른 세션만 KILL 해야 합니다. app_pay 의 세션은 트랜잭션이 없어(autocommit) 락을 쥐고 있지 않습니다. "
     "그 세션만 끊으면 ALTER 는 이어서 끝나고, ALTER 를 죽이면 컬럼이 안 늘어납니다",
     setup(T2_SQL, T2_POST),
     [chk('lab.orders 에 컬럼이 늘었고 행 5000개는 그대로다', grader(T2_G, '1')),
      chk('다른 표를 읽던 앱 세션의 트랜잭션 두 개는 끊기지 않았다', grader(T2_G, '2')),
      chk('트랜잭션 없이 놀고 있던 결제 앱의 연결도 그대로다', grader(T2_G, '3'))])

# ---------------------------------------------------------------- 3 undo 가 쌓인다: 읽기 시점을 붙든 트랜잭션
T3_SQL = ("CREATE DATABASE lab; CREATE TABLE lab.counters (id INT PRIMARY KEY, n BIGINT NOT NULL, pad CHAR(100) NOT NULL) ENGINE=InnoDB; INSERT INTO lab.counters VALUES (1,0,'x'),(2,0,'x'),(3,0,'x'); "
          "CREATE TABLE lab.audit (id INT PRIMARY KEY, v INT NOT NULL) ENGINE=InnoDB; INSERT INTO lab.audit VALUES (1,1),(2,2); "
          "\nDELIMITER //\n"
          "CREATE PROCEDURE lab.churn() BEGIN DECLARE i INT DEFAULT 0; WHILE i < 15000 DO UPDATE lab.counters SET n = n + 1, pad = REPEAT('y', 100) WHERE id = 1; UPDATE lab.counters SET n = n + 1 WHERE id = 2; DO SLEEP(0.004); SET i = i + 1; END WHILE; END//\n"
          "DELIMITER ;\n"
          "CREATE USER 'reporter'@'localhost' IDENTIFIED BY 'Rep-4471'; CREATE USER 'app_batch'@'localhost' IDENTIFIED BY 'Bat-2284'; CREATE USER 'app_pay'@'localhost' IDENTIFIED BY 'Pay-7790'; CREATE USER 'app_writer'@'localhost' IDENTIFIED BY 'Wri-8830'; "
          "GRANT SELECT ON lab.* TO 'reporter'@'localhost'; GRANT SELECT ON lab.* TO 'app_batch'@'localhost'; GRANT SELECT ON lab.* TO 'app_pay'@'localhost'; GRANT SELECT, UPDATE, EXECUTE ON lab.* TO 'app_writer'@'localhost';")
T3_POST = ("; ( (echo 'select 1;'; exec sleep 7201) | mariadb -uapp_pay -pPay-7790 >/dev/null 2>&1 ) & sleep 1; "
           "( (echo 'SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED; START TRANSACTION; SELECT * FROM lab.audit;'; exec sleep 7202) | mariadb -uapp_batch -pBat-2284 >/dev/null 2>&1 ) & sleep 1; "
           "( (echo 'START TRANSACTION WITH CONSISTENT SNAPSHOT; SELECT COUNT(*) FROM lab.counters;'; exec sleep 7203) | mariadb -ureporter -pRep-4471 >/dev/null 2>&1 ) & sleep 1; "
           "(mariadb -uapp_writer -pWri-8830 -e 'CALL lab.churn()' >/dev/null 2>&1 &); "
           "for i in $(seq 1 50); do [ \"$(mariadb -N -e \"SELECT variable_value FROM information_schema.global_status WHERE variable_name='INNODB_HISTORY_LIST_LENGTH'\")\" -ge 6000 ] && break; sleep 0.5; done")
T3_G = r"""q(){ mariadb -N -e "$1"; }
case "$1" in
1) for i in 1 2 3 4 5 6 7 8; do [ "$(q "SELECT variable_value FROM information_schema.global_status WHERE variable_name='INNODB_HISTORY_LIST_LENGTH'")" -lt 2000 ] && exit 0; sleep 1; done; exit 1 ;;
2) [ "$(q "SELECT COUNT(*) FROM information_schema.innodb_trx t JOIN information_schema.processlist p ON p.id=t.trx_mysql_thread_id WHERE p.user='app_batch'")" = 1 ] && [ "$(q "SELECT COUNT(*) FROM information_schema.processlist WHERE user='app_pay'")" -ge 1 ] ;;
esac
"""
b.nt('서버 상태의 History list length 가 계속 늘기만 한다: 락 대기도 오류도 없다',
     '모니터링에서 `Innodb_history_list_length`(지워지지 않고 쌓인 undo 기록 수)가 몇 분째 계속 늘기만 합니다. 쓰기 작업(`app_writer`)은 정상이고 락 대기나 오류는 없습니다. 열려 있는 트랜잭션은 몇 개 보이고, 원인은 그중 하나입니다.\n\n'
     '**원인이 되는 트랜잭션의 세션만 끊어서** 이 값이 다시 줄어들게 하세요(2000 아래). 다른 세션은 건드리지 않습니다. (끊은 뒤 값이 줄어드는 데는 몇 초 걸립니다.)',
     '쌓인 기록을 지우는 일(purge)은 아직 읽고 있을지 모르는 가장 오래된 읽기 시점까지만 갈 수 있습니다. 열려 있는 트랜잭션마다 시작 시각 말고도 격리 수준을 함께 보고, 그 트랜잭션이 실제로 오래된 읽기 시점을 들고 있는지 따져 보세요.',
     "mariadb -e \"SHOW GLOBAL STATUS LIKE 'Innodb_history_list_length'\"\n"
     "mariadb -e \"SELECT trx_mysql_thread_id, trx_started, trx_isolation_level, trx_rows_locked, trx_state FROM information_schema.innodb_trx ORDER BY trx_started\"\n"
     "mariadb -e \"SELECT id, user, command, time FROM information_schema.processlist\"\n"
     "ID=$(mariadb -N -e \"SELECT trx_mysql_thread_id FROM information_schema.innodb_trx WHERE trx_isolation_level='REPEATABLE READ'\")\n"
     "mariadb -e \"KILL $ID\"\nsleep 3\nmariadb -e \"SHOW GLOBAL STATUS LIKE 'Innodb_history_list_length'\"\n\n"
     "# 열려 있는 트랜잭션은 둘입니다. 가장 먼저 시작한 것은 app_batch 의 READ COMMITTED 트랜잭션이지만, 이 격리 수준은 문장마다 읽기 시점을 새로 잡으므로 놀고 있는 동안은 오래된 읽기 시점이 없어 undo 정리를 막지 않습니다. "
     "reporter 의 REPEATABLE READ 트랜잭션은 시작할 때 잡은 읽기 시점(스냅샷)을 끝날 때까지 유지하므로, 그 뒤에 쌓이는 모든 undo 기록을 지울 수 없습니다. 쓰는 쪽이 정상이어도, 락이 없어도, 앱 오류가 없어도 History list length 는 계속 늘어납니다. "
     "그래서 그 세션만 끊으면 값이 곧 줄어듭니다. app_pay 의 놀고 있는 연결은 트랜잭션이 없어 무관합니다",
     setup(T3_SQL, T3_POST),
     [chk('쌓인 undo 기록 수가 줄어든다', grader(T3_G, '1')),
      chk('원인이 아닌 다른 앱의 세션은 끊기지 않았다', grader(T3_G, '2'))])

# ---------------------------------------------------------------- 4 Aborted_connects 가 계속 오른다
AGENT = "#!/bin/sh\n# 주기적으로 DB 에 접속해 값을 읽는 에이전트. 사용법: agent.sh 설정파일 간격(초)\nwhile :; do mariadb --defaults-file=\"$1\" -N -e 'SELECT 1' >/dev/null 2>&1; sleep \"$2\"; done\n"
T4_SQL = ("CREATE USER 'svc_orders'@'localhost' IDENTIFIED BY 'Ord-4183'; CREATE USER 'svc_metrics'@'localhost' IDENTIFIED BY 'Mtr-9052'; CREATE USER 'svc_backup'@'localhost' IDENTIFIED BY 'Bkp-3306';")
def cnf(user, pw):
    return f"[client]\nuser={user}\npassword={pw}\n"
RUNBOOK = ("# 비밀번호 정기 교체 기록 (2026-11-20)\n- svc_orders: 새 비밀번호 Ord-4183 (서버 계정 교체 완료, 사용하는 쪽 설정은 각 팀이 반영)\n- svc_metrics: 새 비밀번호 Mtr-9052 (서버 계정 교체 완료, 사용하는 쪽 설정은 각 팀이 반영)\n- svc_backup: 교체 없음\n")
T4_POST = ("; mkdir -p /etc/lab-clients /srv/runbook; " + put('/etc/lab-clients/orders.cnf', cnf('svc_orders', 'Ord-4183')) + "; " + put('/etc/lab-clients/metrics.cnf', cnf('svc_metrics', 'Mtr-9051')) + "; "
           + put('/etc/lab-clients/backup.cnf', cnf('svc_backup', 'Bkp-3306')) + "; chmod 600 /etc/lab-clients/*.cnf; " + put('/srv/runbook/password-rotation.txt', RUNBOOK) + "; " + put('/opt/lab/agent.sh', AGENT) + "; "
           "setsid sh /opt/lab/agent.sh /etc/lab-clients/orders.cnf 1 </dev/null >/dev/null 2>&1 & setsid sh /opt/lab/agent.sh /etc/lab-clients/metrics.cnf 1 </dev/null >/dev/null 2>&1 & "
           "setsid sh /opt/lab/agent.sh /etc/lab-clients/backup.cnf 2 </dev/null >/dev/null 2>&1 & sleep 3")
T4_G = r"""q(){ mariadb -N -e "$1"; }
mariadb -e "SET GLOBAL userstat=1"
ab(){ q "SELECT variable_value FROM information_schema.global_status WHERE variable_name='ABORTED_CONNECTS'"; }
ms(){ q "SELECT COALESCE(SUM(total_connections),0) FROM information_schema.user_statistics WHERE user='svc_metrics'"; }
mt(){ q "SELECT COALESCE(SUM(total_connections),0) FROM information_schema.user_statistics WHERE user IN ('svc_orders','svc_metrics','svc_backup')"; }
case "$1" in
1) a1=$(ab); sleep 3; a2=$(ab); [ "$a1" = "$a2" ] ;;
2) s1=$(ms); t1=$(mt); sleep 3; s2=$(ms); t2=$(mt); [ $((s2 - s1)) -ge 2 ] && [ $((t2 - t1)) -ge 5 ] ;;
3) [ "$(q "SELECT COUNT(*) FROM mysql.user WHERE user='svc_metrics' AND host='localhost' AND password=PASSWORD('Mtr-9052')")" = 1 ] && [ "$(q "SELECT COUNT(*) FROM mysql.user WHERE user='svc_orders' AND password=PASSWORD('Ord-4183')")" = 1 ] && [ "$(q "SELECT COUNT(*) FROM mysql.user WHERE user='svc_backup' AND password=PASSWORD('Bkp-3306')")" = 1 ] ;;
esac
"""
b.nt('Aborted_connects 가 1초에 하나씩 계속 오른다: 이 서버에서 주기적으로 접속하는 것은 셋',
     '서버 안에서 `svc_orders`, `svc_metrics`, `svc_backup` 세 클라이언트(에이전트)가 주기적으로 DB 에 접속해 값을 읽어 갑니다. 그런데 서버의 `Aborted_connects` 가 1초에 하나꼴로 계속 오르고 있습니다. '
     '셋 중 어느 클라이언트가 접속에 실패하는지 서버의 정보로 찾아, **그 클라이언트 쪽 설정만** 고쳐 실패가 멈추게 하세요.\n\n'
     '- 서버의 계정과 그 비밀번호, 서버 설정(`max_connect_errors` 등)은 바꾸지 않습니다.\n- 접속을 멈추거나 계정을 바꿔 치는 방법은 안 됩니다. 에이전트는 계속 정상적으로 접속해야 합니다.\n- 필요한 정보는 서버 안의 운영 기록(`/srv/runbook/`)에 있습니다.',
     '접속 시도를 하나하나 적어 주는 서버의 로그가 있는지 찾아보세요(운영 중에 잠깐 켜고 끌 수 있습니다). 어느 계정이 거절되는지 알았다면, 그 계정을 쓰는 설정 파일은 이 서버 안에서 찾습니다. 어느 에이전트가 어느 설정 파일을 받았는지는 프로세스 목록에 나옵니다.',
     "mariadb -e \"SET GLOBAL general_log_file='/tmp/g.log'; SET GLOBAL general_log=1\"; sleep 4; mariadb -e \"SET GLOBAL general_log=0\"\n"
     "grep 'Access denied' /tmp/g.log | sort | uniq -c      # Access denied for user 'svc_metrics'@'localhost' (using password: YES)\n"
     "ps -ef | grep '[a]gent.sh'\ncat /srv/runbook/password-rotation.txt\n"
     "sed -i 's/^password=.*/password=Mtr-9052/' /etc/lab-clients/metrics.cnf\n"
     "sleep 4; mariadb -N -e \"SHOW GLOBAL STATUS LIKE 'Aborted_connects'\"      # 더 늘지 않는다\n\n"
     "# general_log 를 잠깐 켜면 접속 시도가 한 줄씩 남고, 실패한 시도는 'Access denied for user ...' 줄로 남아 어느 계정이 거절되는지 알 수 있습니다(끝나면 꺼서 로그가 계속 커지지 않게 합니다). "
     "계정별 접속 통계(userstat)는 성공한 접속만 계정별로 세고, 거절은 호스트별로만 세기 때문에 어느 계정이 실패하는지는 알려 주지 않습니다. 계정이 정해지면 ps 로 그 계정의 설정 파일을 받은 에이전트를 찾고, 운영 기록의 새 비밀번호로 그 파일의 옛 비밀번호만 고칩니다(다른 에이전트는 이미 새 값을 쓰고 있습니다). "
     "서버의 계정 비밀번호를 옛 값으로 되돌리면 교체한 의미가 없어지고, max_connect_errors 를 올리거나 에이전트를 멈추면 증상만 가려질 뿐 점검이 끊깁니다",
     setup(T4_SQL, T4_POST),
     [chk('3초 동안 Aborted_connects 가 늘지 않는다', grader(T4_G, '1')),
      chk('세 에이전트 모두 같은 시간 동안 접속에 계속 성공하고 있다', grader(T4_G, '2')),
      chk('세 계정의 비밀번호는 교체 기록대로 그대로다', grader(T4_G, '3'))])

# ---------------------------------------------------------------- 5 트랜잭션을 열고 방치하는 앱: 서버가 스스로 끊게
T5_SQL = ("CREATE DATABASE lab; CREATE TABLE lab.t (id INT PRIMARY KEY, v INT NOT NULL) ENGINE=InnoDB; INSERT INTO lab.t VALUES (1,1),(2,2); "
          "CREATE USER 'probe'@'localhost' IDENTIFIED BY 'Prb-0001'; GRANT SELECT, UPDATE ON lab.* TO 'probe'@'localhost';")
T5_G = r"""cd /tmp; rm -f /tmp/.g_a /tmp/.g_r /tmp/.g_b /tmp/.g_c
P="-uprobe -pPrb-0001 -N lab"
q(){ mariadb -N -e "$1"; }
case "$1" in
1) ( (echo "START TRANSACTION; UPDATE t SET v=v+10 WHERE id=1;"; sleep 8; echo "SELECT 91;") | timeout 20 mariadb $P > /tmp/.g_a 2>&1 ) &
   ( (echo "START TRANSACTION; SELECT COUNT(*) FROM t;"; sleep 8; echo "SELECT 92;") | timeout 20 mariadb $P > /tmp/.g_r 2>&1 ) &
   ( (echo "SELECT 1;"; sleep 8; echo "SELECT 93;") | timeout 20 mariadb $P > /tmp/.g_b 2>&1 ) &
   ( (echo "START TRANSACTION; SELECT 1;"; for i in 1 2 3 4 5 6 7; do sleep 1; echo "UPDATE t SET v=v WHERE id=2; SELECT 9$i;"; done; echo "COMMIT; SELECT 99;") | timeout 20 mariadb $P > /tmp/.g_c 2>&1 ) &
   wait
   ! grep -qx 91 /tmp/.g_a && ! grep -qx 92 /tmp/.g_r && grep -qx 93 /tmp/.g_b && grep -qx 99 /tmp/.g_c && [ "$(q "SELECT v FROM lab.t WHERE id=1")" = 1 ] ;;
esac
"""
b.nt('앱이 트랜잭션을 열고 가만히 두고 간다: 앱은 지금 고칠 수 없다',
     '결제 앱이 가끔 `START TRANSACTION` 으로 트랜잭션을 열고는 커밋도 롤백도 하지 않은 채 연결만 놀리고 있다가, 그 세션이 락과 undo 정리를 오래 붙들어 ALTER 와 배치를 막습니다. 앱은 지금 당장 고칠 수 없습니다. '
     '**서버가 트랜잭션을 연 채 5초 넘게 아무것도 하지 않는 세션을 스스로 끊게** 해서, 앞으로 새로 맺는 접속부터 적용되게 하세요.\n\n'
     '- 읽기만 하고 놀고 있는 트랜잭션도, 쓰고 나서 놀고 있는 트랜잭션도 모두 끊겨야 합니다. 끊길 때 쓴 내용은 롤백됩니다.\n'
     '- 트랜잭션 없이 연결만 놀고 있는 접속과, 문장 사이가 짧은 일하는 트랜잭션(1~2초 간격)은 끊기면 안 됩니다. 접속 전체의 유휴 한도는 그대로 둡니다.\n'
     '- (채점은 `probe` 계정으로 새 접속을 맺어 8초 동안 놀려 봅니다.)',
     '서버 변수 중 트랜잭션이 놀고 있는 시간에 대한 것이 따로 있습니다. 서버 변수 목록에서 단어로 찾아보세요. 접속 전체가 놀고 있는 시간을 정하는 변수는 이 일에 맞지 않습니다.',
     "mariadb -e \"SHOW VARIABLES LIKE '%idle%'\"\n"
     "mariadb -e \"SET GLOBAL idle_transaction_timeout=5\"\n"
     "( (echo 'START TRANSACTION; UPDATE lab.t SET v=v+10 WHERE id=1;'; sleep 8; echo 'SELECT 91;') | mariadb -uprobe -pPrb-0001 -N lab ) 2>&1 | tail -2    # Server has gone away\n"
     "mariadb -N -e 'SELECT v FROM lab.t WHERE id=1'    # 1 (롤백됨)\n\n"
     "# MariaDB 에는 idle_transaction_timeout(트랜잭션을 연 채 놀면 쓰기든 읽기든 끊는다)과, 쓰기를 한 트랜잭션만 / 읽기만 한 트랜잭션만 따로 정하는 idle_write_transaction_timeout, idle_readonly_transaction_timeout 이 있습니다. "
     "읽기까지 끊어야 하므로 앞의 하나, 또는 뒤의 둘을 함께 설정합니다. 기본값 0 은 끊지 않는다는 뜻입니다. wait_timeout(접속 전체의 유휴 시간)을 5초로 줄이면 트랜잭션 없이 풀에 놓아 둔 정상 연결까지 끊깁니다. "
     "SET GLOBAL 은 새로 맺는 접속부터 적용되고 서버를 재시작하면 사라지므로 오래 가져가려면 설정 파일에도 적어야 합니다. 끊긴 세션은 서버가 롤백하므로 앱은 다음 문장에서 연결이 끊겼다는 오류를 받아 다시 시도해야 합니다",
     setup(T5_SQL),
     [chk('트랜잭션을 연 채 놀던 세션은 쓰기를 했든 읽기만 했든 서버가 끊고, 접속만 놀던 세션과 일하는 트랜잭션은 그대로다', grader(T5_G, '1'))])
T6_SQL = ("CREATE USER 'ops'@'localhost' IDENTIFIED BY 'Ops-5150'; GRANT PROCESS ON *.* TO 'ops'@'localhost'; CREATE USER 'svc_app'@'localhost' IDENTIFIED BY 'App-6612';")
T6_POST = ("; " + hold('svc_app', 'App-6612', 9, 7201) + "; sleep 2; for k in 1 2 3 4 5 6 7 8; do [ \"$(mariadb -N -e \"SELECT COUNT(*) FROM information_schema.processlist WHERE user='svc_app'\")\" -ge 10 ] && break; "
           + hold('svc_app', 'App-6612', 1, 7201) + "; sleep 1; done")
T6_G = r"""q(){ mariadb -N -e "$1"; }
PRIV="SELECT COUNT(*) FROM information_schema.user_privileges WHERE grantee=\"'ops'@'localhost'\" AND (privilege_type NOT IN ('USAGE','PROCESS','CONNECTION ADMIN') OR is_grantable='YES')"
if [ "$1" = 2 ]; then [ "$(q 'SELECT @@max_connections')" = 10 ] && [ "$(q "$PRIV")" = 0 ]; exit $?; fi
fin(){ mariadb -N -e "SELECT CONCAT('KILL ',id,';') FROM information_schema.processlist WHERE user='svc_app'" > /tmp/.g_k.sql 2>/dev/null; mariadb --force < /tmp/.g_k.sql >/dev/null 2>&1; pkill -f '^sleep 72[0-9][0-9]$' >/dev/null 2>&1; }
timeout 5 mariadb -e 'select 1' >/dev/null 2>&1 || { echo 'root 접속이 한도 때문에 거절됐습니다: 열어 둔 root 세션을 모두 닫고 다시 채점하세요' >&2; exit 1; }
fin; sleep 1
for i in $(seq 1 9); do ( (echo 'select 1;'; exec sleep 7260) | mariadb -usvc_app -pApp-6612 >/dev/null 2>&1 ) & done
sleep 2
for i in $(seq 1 8); do c=$(q "SELECT COUNT(*) FROM information_schema.processlist WHERE user='svc_app'") || { echo 'root 접속이 한도 때문에 거절됐습니다: 열어 둔 root 세션을 모두 닫고 다시 채점하세요' >&2; fin; exit 1; }; [ "$c" -ge 10 ] && break; ( (echo 'select 1;'; exec sleep 7260) | mariadb -usvc_app -pApp-6612 >/dev/null 2>&1 ) & sleep 0.7; done
if [ "$(q "SELECT COUNT(*) FROM information_schema.processlist WHERE user='svc_app'")" != 10 ]; then fin; exit 1; fi
P=$(q 'SELECT @@extra_port'); ok=1
n=$(timeout 8 mariadb -uops -pOps-5150 -N -e "SELECT COUNT(*) FROM information_schema.processlist WHERE user='svc_app'" 2>/dev/null)
[ "$n" = 10 ] && ok=0
if [ $ok = 1 ] && [ "${P:-0}" -gt 0 ] 2>/dev/null; then
  n=$(timeout 8 mariadb -uops -pOps-5150 -h127.0.0.1 -P"$P" -N -e "SELECT COUNT(*) FROM information_schema.processlist WHERE user='svc_app'" 2>/dev/null)
  [ "$n" = 10 ] && ok=0
fi
fin; exit $ok
"""
b.nt('접속이 가득 차면 점검용 운영 계정도 ERROR 1040 으로 들어오지 못한다',
     '서버의 `max_connections` 는 10 이고 앱(`svc_app`)이 접속 10개를 모두 잡고 있어서, 장애가 났을 때 운영자가 쓰는 점검용 계정 `ops`(비밀번호 `Ops-5150`, 세션 목록만 볼 수 있는 계정)도 `ERROR 1040 Too many connections` 로 들어오지 못합니다. '
     '(root 는 예외라 지금도 들어옵니다.) 접속이 가득 차 있어도 **`ops` 계정으로 서버에 들어와 앱의 세션 목록을 볼 수 있게** 해 두세요.\n\n'
     '- 한도(`max_connections`)를 올리지 않습니다. 서버를 다시 시작해도 10 이어야 합니다.\n- `ops` 에는 세션 목록 말고 서버를 바꾸는 권한(전체 권한·`SUPER` 등)을 주지 않습니다.\n'
     '- 서버는 loopback(127.0.0.1)과 소켓으로만 접속을 받습니다. 그대로 둡니다.\n- 채점은 접속이 가득 찬 상태를 만들어 `ops` 로 접속해 봅니다. root 도 한 칸 예외뿐이라, **열어 둔 root 세션(대화형 mariadb 등)은 채점 전에 모두 닫으세요.**',
     '앱이 한도를 다 쓰는 상황에서도 관리자가 들어올 수 있도록 서버가 남겨 두는 길이 두 가지 있습니다. 하나는 계정에 주는 권한 하나이고, 하나는 서버 설정으로 여는 별도의 접속 통로입니다. 설정은 서버를 다시 시작해야 적용되는 것도 있습니다.',
     "mariadb -uops -pOps-5150 -e 'select 1'    # ERROR 1040\n"
     "mariadb -e \"GRANT CONNECTION ADMIN ON *.* TO 'ops'@'localhost'\"\n"
     "mariadb -uops -pOps-5150 -N -e \"SELECT COUNT(*) FROM information_schema.processlist\"\n"
     "mariadb -e \"SHOW GRANTS FOR 'ops'@'localhost'\"\n\n"
     "# max_connections 에 닿아도 SUPER 나 CONNECTION ADMIN 권한이 있는 계정은 한 칸 더 접속할 수 있습니다. SUPER 는 서버 설정을 바꿀 수 있는 큰 권한이라 접속만을 위해 주지 않고, 접속 가능 권한(CONNECTION ADMIN)만 줍니다(다른 계정의 세션을 KILL 할 수도 있게 됩니다). "
     "다른 방법은 서버 설정의 extra_port(예: 새 설정 파일 70-extra.cnf 의 [mysqld] 에 extra_port=3307, extra_max_connections=2 를 쓰고 서버를 다시 시작한 뒤 mariadb -h127.0.0.1 -P3307 로 접속. 기존 60-lab.cnf 의 max_connections=10 은 지우지 않는다)입니다. 별도 포트는 한도와 따로 세므로 한도가 차도 들어오지만, "
     "이 포트로 들어온 ops 는 PROCESS 권한만으로 세션 목록을 볼 뿐 KILL 할 권한은 없습니다. 한도를 올리는 것은 누수가 있으면 또 가득 차므로 길이 아니고, ops 에게 ALL PRIVILEGES 를 주는 것은 최소 권한 원칙에 어긋납니다",
     setup(T6_SQL, T6_POST, cfgs=[('/etc/mysql/mariadb.conf.d/60-lab.cnf', "[mysqld]\nmax_connections=10\n")], maxconn=False),
     [chk('접속이 가득 차도 ops 계정이 들어와 앱의 세션 10개를 볼 수 있다', grader(T6_G, '1')),
      chk('접속 한도는 그대로이고 ops 에게 필요 이상의 권한은 없다', grader(T6_G, '2'))])

# ---------------------------------------------------------------- 7 객관식·빈칸·순서
b.choice('Aborted_connects 만 분당 수십 건씩 늘고 Aborted_clients 는 그대로다: 먼저 의심할 곳',
         '모니터링에서 `Aborted_connects` 가 분당 수십 건씩 늘고 있습니다. `Aborted_clients` 는 거의 그대로이고, `Threads_connected` 는 `max_connections` 보다 한참 낮으며 서버 부하도 평소와 같습니다. 가장 먼저 의심할 것은 무엇일까요?',
         '두 카운터는 이름이 비슷하지만 세는 일이 다릅니다. 하나는 접속이 맺어지지 못한 시도를, 다른 하나는 맺어진 뒤에 비정상으로 끊긴 접속을 셉니다.',
         ['접속하려는 클라이언트가 비밀번호나 권한이 안 맞아 거절되는데, 그 시도를 주기적으로 계속 반복한다',
          '앱이 풀의 연결을 닫지 않고 프로세스를 갑자기 종료해서, 서버가 끊어진 연결을 대신 치우고 있다',
          '서버의 wait_timeout 이 짧아서, 풀에서 놀고 있던 연결을 서버가 먼저 끊어 버리고 있다',
          '서버의 max_connections 에 걸려서, 접속이 가득 차 새 접속 시도가 계속 거절되고 있다'], 0,
         '`Aborted_connects` 는 접속이 맺어지지 못한 시도(틀린 비밀번호, 권한 없는 계정이나 호스트, 핸드셰이크 실패)를 세고, `Aborted_clients` 는 맺어진 뒤 클라이언트가 연결을 제대로 닫지 않고 사라지거나 서버가 유휴 시간 초과로 끊은 접속을 셉니다. 이 서버에서 직접 재 보면 틀린 비밀번호로 접속하면 `Aborted_connects` 가 1 올랐고, '
         '`wait_timeout` 을 1초로 줄인 세션을 놀리거나 클라이언트를 `kill -9` 하면 `Aborted_clients` 가 올랐습니다. 그래서 `Aborted_connects` 만 오르면 접속 자체가 거절되는 클라이언트를 의심하고, 서버의 사용자 통계(userstat)나 일반 로그로 어느 계정인지 찾습니다. '
         '`max_connections` 에 막혀 거절될 때(ERROR 1040)도 `Aborted_connects` 는 오르지만, 그 경우에는 `Threads_connected` 가 한도에 붙어 있어야 하는데 이 문제에서는 한참 낮습니다')
b.fill('History list length 는 InnoDB 상태 출력의 어느 구역에 있나', '`SHOW ENGINE INNODB STATUS\\G` 의 출력은 구역으로 나뉩니다. 쌓인 undo 기록 수 `History list length` 와 열려 있는 트랜잭션 목록이 함께 나오는 구역의 이름을 고르세요.',
       '출력의 가운데쯤에 `----` 줄로 둘러싸인 구역 제목이 여럿 있습니다. 락 대기나 데드락 구역과 헷갈리지 않게 구역의 이름을 보세요.',
       "-- 출력의 구역 제목: {0}", ['TRANSACTIONS', 'SEMAPHORES', 'LATEST DETECTED DEADLOCK', 'BUFFER POOL AND MEMORY', 'FILE I/O'], [0],
       '`TRANSACTIONS` 구역에는 `Trx id counter`, `Purge done for trx\'s n:o`, `History list length` 와 열려 있는 트랜잭션 목록(활성 시간, 락 수 등)이 함께 나옵니다. `LATEST DETECTED DEADLOCK` 은 마지막 데드락 기록, `SEMAPHORES` 는 내부 뮤텍스·래치 대기, `BUFFER POOL AND MEMORY` 는 버퍼 풀 상태, `FILE I/O` 는 디스크 입출력 스레드 상태입니다')
b.order('History list length 가 계속 늘 때 대응하는 순서',
        '운영 서버의 `Innodb_history_list_length` 가 몇 시간째 늘기만 한다는 알림을 받았습니다. 원인 트랜잭션을 찾아 정리하고 같은 일이 다시 생기지 않게 하려고 합니다. 여섯 단계를 올바른 순서로 놓으세요.',
        '되돌릴 수 없는 단계는 확인을 모두 마친 뒤에 둡니다.',
        ['읽은 목록에서 읽기 시점을 오래 들고 있는 트랜잭션 하나로 좁히고, `processlist` 에서 그 세션의 계정과 하는 일을 확인한다', '알림이 맞는지 `SHOW GLOBAL STATUS` 로 `Innodb_history_list_length` 를 몇 번 읽어 계속 늘고 있는지 본다', '`Innodb_history_list_length` 를 다시 읽어 값이 줄어드는지 확인한다', '값이 줄어든 것을 확인했다면, 놀고 있는 트랜잭션을 서버가 스스로 끊도록 `idle_transaction_timeout` 을 설정하고 앱 담당자에게 알린다', '`information_schema.innodb_trx` 에서 열려 있는 트랜잭션의 시작 시각과 격리 수준을 모두 읽는다', '좁힌 그 세션 하나만 `KILL` 로 끊는다'], [1, 4, 0, 5, 2, 3],
        '증상을 먼저 확인해야 후보를 찾는 데 시간을 쓸 가치가 있고, innodb_trx 로 후보를 모두 모아야 격리 수준 등으로 하나를 가려낼 수 있습니다(가장 오래된 것이 아닐 수 있습니다). 세션의 계정과 하는 일을 확인해야 끊어도 되는 세션인지 알 수 있고, KILL 은 롤백이 따르는 되돌릴 수 없는 단계라 확인 뒤에 합니다. '
        '효과 확인은 끊은 직후에 값이 줄어드는지 보는 것이고, idle_transaction_timeout 같은 예방 설정은 급한 불이 꺼진 것을 확인한 뒤에 넣습니다')

if __name__ == '__main__':
    preview(b)
