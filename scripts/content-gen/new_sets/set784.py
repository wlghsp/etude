import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 784: 트랜잭션·동시성 실습 4 (단원 73 "트랜잭션·동시성과 문제 해결" 의 네 번째 실습 짝). 방향(사용자 결정): SQL 을 쓰는 연습이 아니라, 서버가 남긴 상태
# (데드락 기록·innodb_trx/innodb_lock_waits·서버 변수·설정 파일)에서 원인을 읽고 가장 작은 변경으로 고치는 판단을 훈련한다.
# 비교한 세트(데이터베이스 분야 터미널·퀴즈 전체 + 단원 73 퀴즈 + 형제 세트 set641~781):
#  - 502(autocommit 값·ROLLBACK·SAVEPOINT·커밋 전 안 보임·FOR UPDATE 락 대기·열린 트랜잭션 찾기·KILL·데드락 만들어 보기), 503(Lock wait timeout 의 막는 세션 하나 찾아 KILL), 557(격리 수준 4종·서버 기본 격리 변경),
#    558(공유 락·갭 락·RC 의 갭 락 없음·MDL 대기와 범인 KILL), 637(갱신 손실·원자적 갱신·FOR UPDATE·낙관적 락·UNIQUE 멱등), 638(SKIP LOCKED·write skew·데드락 재시도),
#    758(데드락 기록에서 희생자 읽기·인덱스 없는 UPDATE 의 락·INSERT...SELECT 복사 락·MAX+1 번호), 768(History list length·접속 거절·tmp 테이블·스레드 캐시), 526·732(정규화·FK 삭제 순서),
#    742·772(백업·복구), 403(binlog 형식은 퀴즈뿐), 513(폭주 세션·에러 로그)
#  - 단원 73 퀴즈(87·502·503·513·557·558·637·638·758): 격리 수준 개념·MVCC·로그·데드락을 줄이는 방법·재시도·SAVEPOINT 순서·락 종류. 이 세트의 실습은 모두 다른 상황이다.
# 이 세트의 새 각도(해당 도구·상황을 DB 에서 질의해 확인했다: init_connect / rollback_on_timeout / 1665 / 락 승격 / NOWAIT / 갭 락 데드락 / 외래 키 공유 락 어디에도 없음):
#  1 서로 다른 키를 넣는 두 요청이 데드락: '없으면 넣기'를 SELECT ... FOR UPDATE 후 INSERT 로 한 앱. 기록의 lock_mode(gap, insert intention)를 읽는다 (758:1 은 UPDATE 순서 엇갈림의 희생자 읽기, 502:8 은 일부러 만들기)
#  2 같은 주문에 상품 줄을 동시에 담으면 데드락: INSERT 가 FK 로 부모 행에 S 락을 걸고 이어서 부모를 UPDATE 하는 락 승격 (어느 세트에도 FK 가 락을 건다는 실습 없음, 732 는 삭제 순서)
#  3 막힌 요청이 줄줄이: 맨 뿌리 트랜잭션만 끊는다 — 오래된 읽기 트랜잭션과 락을 많이 쥔 배치는 끊으면 안 되는 미끼 (503·502·558 은 막는 세션이 하나)
#  4 1205(락 대기 초과)는 트랜잭션 전체가 아니라 그 문장만 되돌린다: 오류를 삼키고 COMMIT 하는 외부 프로그램에서 이체가 반만 남는다. 고칠 수 없는 앱이라 서버 설정으로 (503·638 은 1205 를 읽거나 데드락을 재시도)
#  5 저장 성공이라는데 사라진다: 서버의 init_connect 가 모든 접속을 autocommit=0 으로 시작시킨다 (root 는 적용 안 되어 재현이 안 된다). 502:1 은 autocommit 값을 읽기만 한다
#  6 READ COMMITTED 로 낮춘 앱의 쓰기가 ERROR 1665 로 실패: binlog_format=STATEMENT 와의 충돌 (557·558 은 RC 의 읽기·락 동작만, 403 은 binlog 형식 퀴즈)
# 객관식(REPEATABLE READ 스냅샷이 잡히는 시점), 빈칸(기다리지 않고 바로 실패하게 하는 FOR UPDATE 옵션), 순서(번진 락 대기의 뿌리를 찾아 끊는 순서)
# 채점: 학습자 스크립트·앱은 DML 만 가진 OS 사용자 nobody(MariaDB unix_socket 계정)로 timeout 을 씌워 실행하고, 고칠 수 없는 앱·앱 접속 파일은 채점기가 자기 사본을 쓴다.
# 점검 때마다 데이터를 다시 맞추고, 설정 파일을 바꾸는 과제는 다음 과제 준비 때 처음 상태로 되돌린 뒤 서버를 다시 띄운다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

STOP = "mariadb-admin shutdown >/dev/null 2>&1; for i in $(seq 1 30); do mariadb-admin ping >/dev/null 2>&1 || break; sleep 0.5; done"
CFG0 = '/var/tmp/.mycnf0'
RESET = f"[ -d {CFG0} ] || cp -a /etc/mysql {CFG0}; if ! diff -rq /etc/mysql {CFG0} >/dev/null 2>&1; then {STOP}; rm -rf /etc/mysql; cp -a {CFG0} /etc/mysql; fi"
KILL = ("mariadb -N -e \"SELECT CONCAT('KILL ',id,';') FROM information_schema.processlist WHERE id<>CONNECTION_ID() AND user<>'system user'\" > /tmp/.k.sql 2>/dev/null; "
        "mariadb --force < /tmp/.k.sql >/dev/null 2>&1; rm -f /tmp/.k.sql; pkill -f '^sleep 7211$' >/dev/null 2>&1; true")
USERSQL = ("CREATE USER IF NOT EXISTS 'nobody'@'localhost' IDENTIFIED VIA unix_socket; GRANT SELECT, INSERT, UPDATE, DELETE, LOCK TABLES ON lab.* TO 'nobody'@'localhost'; "
           "GRANT USAGE ON *.* TO 'nobody'@'localhost' IDENTIFIED VIA unix_socket WITH MAX_STATEMENT_TIME 10;")
def lab(sql, scripts=(), post='', cfg=None):
    """lab 데이터베이스를 새로 만들고(남은 세션은 먼저 끊는다) 앱 스크립트를 /opt/lab 에 둔다. cfg=(경로, 내용) 이면 설정 파일을 두고 서버를 다시 띄운다"""
    s = RESET
    if cfg:
        s += "; " + STOP + "; " + put(cfg[0], cfg[1])
    s += "; " + DBUP + "; " + KILL + "; " + put('/tmp/.lab_setup.sql', "SET SESSION lock_wait_timeout=5; DROP DATABASE IF EXISTS lab; CREATE DATABASE lab CHARACTER SET utf8mb4; USE lab; SET SESSION max_recursive_iterations=10000; " + sql + " " + USERSQL)
    s += "; mariadb --default-character-set=utf8mb4 < /tmp/.lab_setup.sql; rm -f /tmp/.lab_setup.sql; rm -rf /opt/lab; mkdir -p /opt/lab"
    for name, text in scripts:
        s += "; " + put('/opt/lab/' + name, text)
    return s + post + "; " + CLEAN
def grader(code, args=''):
    """긴 채점 스크립트는 파일로 풀어 실행하고 지운다 (셸 따옴표가 겹치지 않게)"""
    return put('/tmp/.g.sh', code) + f"; sh /tmp/.g.sh {args}; r=$?; rm -f /tmp/.g.sh /tmp/.g_*; [ $r = 0 ]"

b = SetBuilder(784, '트랜잭션·동시성 실습 4: 데드락 두 가지 원인, 번진 락 대기의 뿌리, 타임아웃 뒤 반쯤 남은 이체, 사라지는 저장, 격리 수준을 낮춘 뒤의 쓰기 실패',
               '서버가 남긴 상태를 읽어 동시성 사고의 원인을 찾습니다. 서로 다른 키를 넣는데도 나는 데드락과 외래 키가 건 락의 승격 데드락을 고치고, 줄줄이 막힌 요청의 뿌리 세션만 끊고, 락 대기 초과 뒤 이체가 반만 남는 일과 저장이 사라지는 일, 격리 수준을 낮춘 뒤 쓰기가 실패하는 일을 서버 설정으로 바로잡습니다.',
               'linux-db', '데이터베이스', 73, 90, '🧯',
               [{"title": "SHOW ENGINE INNODB STATUS", "url": "https://mariadb.com/kb/en/show-engine-innodb-status/"}, {"title": "INFORMATION_SCHEMA INNODB_LOCK_WAITS", "url": "https://mariadb.com/kb/en/information-schema-innodb_lock_waits-table/"},
                {"title": "InnoDB 시스템 변수", "url": "https://mariadb.com/kb/en/innodb-system-variables/"}, {"title": "WAIT / NOWAIT", "url": "https://mariadb.com/kb/en/wait-and-nowait/"}], 784)

# ---------------------------------------------------------------- 1 서로 다른 키인데 데드락
REG = """#!/bin/bash
# 기기 토큰을 등록한다. 사용법: register_device.sh 토큰 소유자
# 이미 등록됐는지 확인한 뒤 저장한다. SELECT SLEEP(1) 은 앱이 토큰 형식을 검사하는 시간이다(지우지 않는다)
mariadb lab -e "START TRANSACTION;
SELECT owner FROM devices WHERE token='$1' FOR UPDATE;
SELECT SLEEP(1);
INSERT INTO devices (token, owner) VALUES ('$1', '$2');
COMMIT;"
"""
T1_SQL = ("CREATE TABLE devices (token VARCHAR(12) PRIMARY KEY, owner VARCHAR(20) NOT NULL) ENGINE=InnoDB; "
          "INSERT INTO devices SELECT CONCAT('tk-', LPAD((seq-1)*100, 4, '0')), CONCAT('seed', seq) FROM seq_1_to_20;")
T1_POST = ("; bash /opt/lab/register_device.sh tk-0450 s1 >/dev/null 2>&1 & p1=$!; bash /opt/lab/register_device.sh tk-0470 s2 >/dev/null 2>&1 & p2=$!; wait $p1; wait $p2; "
           "mariadb lab -e \"DELETE FROM devices WHERE owner IN ('s1','s2')\"")
T1_G = r"""mariadb lab -e "DELETE FROM devices WHERE owner LIKE 'job%'"
t=$(date +%s); g=$(( (t % 15 + 2) * 100 ))
A=$(printf 'tk-%04d' $(( g + 10 + t % 30 ))); B=$(printf 'tk-%04d' $(( g + 50 + t % 30 )))
cd /tmp; rm -f /tmp/.g_r1 /tmp/.g_r2
( s=$(date +%s%N); su -s /bin/bash nobody -c "timeout 10 bash /tmp/register_device.sh $A job1" >/dev/null 2>&1; echo "$? $(( ($(date +%s%N) - s) / 1000000 ))" > /tmp/.g_r1 ) & p1=$!
( s=$(date +%s%N); su -s /bin/bash nobody -c "timeout 10 bash /tmp/register_device.sh $B job2" >/dev/null 2>&1; echo "$? $(( ($(date +%s%N) - s) / 1000000 ))" > /tmp/.g_r2 ) & p2=$!
wait $p1; wait $p2
read rc1 ms1 < /tmp/.g_r1; read rc2 ms2 < /tmp/.g_r2
N=$(mariadb -N lab -e "SELECT COUNT(*) FROM devices WHERE (token='$A' AND owner='job1') OR (token='$B' AND owner='job2')")
mariadb lab -e "DELETE FROM devices WHERE owner LIKE 'job%'"
if [ "$1" = 1 ]; then [ "$rc1" = 0 ] && [ "$rc2" = 0 ] && [ "$N" = 2 ]; else [ "${ms1:-0}" -ge 950 ] && [ "${ms2:-0}" -ge 950 ]; fi
"""
b.nt('서로 다른 기기를 동시에 등록하는데 한쪽이 데드락으로 실패한다',
     '기기 등록 서비스의 `lab.devices` 표(열: `token` 기본키, `owner`)에는 토큰 20개(`tk-0000`~`tk-1900`, 100 간격)가 들어 있습니다. 앱은 `/opt/lab/register_device.sh 토큰 소유자` 로 등록합니다(`cat` 으로 열어 보세요. `SELECT SLEEP(1)` 은 앱의 검사 시간입니다). '
     '그런데 요청 두 개가 거의 동시에 들어오면 **서로 다른 토큰인데도** 한쪽이 `ERROR 1213 Deadlock found` 로 실패합니다. 서버의 데드락 기록에도 남아 있습니다.\n\n'
     '재현: `bash /opt/lab/register_device.sh tk-0450 a & bash /opt/lab/register_device.sh tk-0470 b & wait` 한 뒤 `DELETE FROM devices WHERE owner IN (\'a\',\'b\')` 로 지우세요.\n\n'
     '`/tmp/register_device.sh` 로 복사해 고쳐서, **동시에 여러 요청이 와도 모두 오류 없이 저장**되게 하세요. 표 구조는 바꾸지 않고 `SELECT SLEEP(1)` 은 지우지 않습니다. (채점은 DML 권한만 가진 계정으로 요청 두 개를 같은 순간에 시작시킵니다.)',
     '데드락 기록에서 두 트랜잭션이 각각 어떤 락을 쥐고 어떤 락을 기다렸는지, `lock_mode` 줄에 적힌 글자를 하나씩 읽어 보세요. 서로 다른 토큰이 왜 부딪히는지가 거기에 있습니다. 확인과 저장을 두 단계로 나눈 것이 원인일 수 있습니다.',
     "mariadb -e 'SHOW ENGINE INNODB STATUS\\G' | sed -n '/LATEST DETECTED DEADLOCK/,/^TRANSACTIONS/p'   # lock_mode X locks gap before rec insert intention waiting\n"
     "cat > /tmp/register_device.sh <<'EOF'\n#!/bin/bash\nmariadb lab -e \"START TRANSACTION;\nSELECT SLEEP(1);\nINSERT INTO devices (token, owner) VALUES ('$1', '$2') ON DUPLICATE KEY UPDATE owner=VALUES(owner);\nCOMMIT;\"\nEOF\n"
     "bash /tmp/register_device.sh tk-0450 a & bash /tmp/register_device.sh tk-0470 b & wait\nmariadb lab -e \"SELECT * FROM devices WHERE owner IN ('a','b'); DELETE FROM devices WHERE owner IN ('a','b')\"\n\n"
     "# 없는 키를 SELECT ... FOR UPDATE 로 찾으면 REPEATABLE READ 는 그 키가 들어갈 빈 구간(갭)에 락을 건다. 갭 락끼리는 서로 막지 않아서 같은 구간에 들어갈 두 요청이 둘 다 갭을 잡고, 각자 INSERT 하려는 순간(insert intention) 상대의 갭 락에 막혀 서로 기다린다. 토큰이 달라도 같은 두 토큰 사이면 같은 갭이다. "
     "'있으면 건너뛰고 없으면 넣기'는 확인 없이 INSERT ... ON DUPLICATE KEY UPDATE(또는 INSERT IGNORE)로 한 문장에 맡기면 갭을 잡지 않는다. 앱 안에서 요청을 하나씩 줄 세우거나 데드락이 나면 처음부터 재시도해도 결과는 맞지만, 재시도는 1초가 더 걸린다. 격리 수준만 READ COMMITTED 로 바꾸면 갭 락은 없어지지만 같은 키를 동시에 넣을 때 중복 오류를 따로 처리해야 한다",
     lab(T1_SQL, [('register_device.sh', REG)], post=T1_POST),
     [chk('서로 다른 토큰 두 개를 동시에 등록해도 모두 오류 없이 저장된다', grader(T1_G, '1')), chk('앱의 처리 시간(1초)은 그대로 걸린다', grader(T1_G, '2'))])

# ---------------------------------------------------------------- 2 외래 키가 건 락의 승격
ADD = """#!/bin/bash
# 주문에 상품 줄을 담고 주문 합계를 올린다. 사용법: add_item.sh 주문번호 금액
# SELECT SLEEP(1) 은 앱이 가격을 검증하는 시간이다(지우지 않는다)
mariadb lab -e "START TRANSACTION;
INSERT INTO order_items (order_id, amt) VALUES ($1, $2);
SELECT SLEEP(1);
UPDATE orders SET total = total + $2 WHERE id = $1;
COMMIT;"
"""
T2_SQL = ("CREATE TABLE orders (id INT PRIMARY KEY, total INT NOT NULL) ENGINE=InnoDB; "
          "CREATE TABLE order_items (id INT AUTO_INCREMENT PRIMARY KEY, order_id INT NOT NULL, amt INT NOT NULL, CONSTRAINT fk_item_order FOREIGN KEY (order_id) REFERENCES orders (id)) ENGINE=InnoDB; "
          "INSERT INTO orders SELECT seq, 0 FROM seq_1_to_30;")
T2_POST = ("; bash /opt/lab/add_item.sh 7 10 >/dev/null 2>&1 & p1=$!; bash /opt/lab/add_item.sh 7 20 >/dev/null 2>&1 & p2=$!; wait $p1; wait $p2; "
           "mariadb lab -e \"DELETE FROM order_items; UPDATE orders SET total=0\"")
T2_G = r"""mariadb lab -e "DELETE FROM order_items; UPDATE orders SET total=0"
t=$(date +%s); O=$(( t % 25 + 3 )); a1=$(( 10 + t % 40 )); a2=$(( 60 + t % 40 ))
cd /tmp; rm -f /tmp/.g_r1 /tmp/.g_r2
( s=$(date +%s%N); su -s /bin/bash nobody -c "timeout 10 bash /tmp/add_item.sh $O $a1" >/dev/null 2>&1; echo "$? $(( ($(date +%s%N) - s) / 1000000 ))" > /tmp/.g_r1 ) & p1=$!
( s=$(date +%s%N); su -s /bin/bash nobody -c "timeout 10 bash /tmp/add_item.sh $O $a2" >/dev/null 2>&1; echo "$? $(( ($(date +%s%N) - s) / 1000000 ))" > /tmp/.g_r2 ) & p2=$!
wait $p1; wait $p2
read rc1 ms1 < /tmp/.g_r1; read rc2 ms2 < /tmp/.g_r2
R=$(mariadb -N lab -e "SELECT CONCAT((SELECT total FROM orders WHERE id=$O),':',COUNT(*),':',SUM(amt)) FROM order_items WHERE order_id=$O")
mariadb lab -e "DELETE FROM order_items; UPDATE orders SET total=0"
if [ "$1" = 1 ]; then [ "$rc1" = 0 ] && [ "$rc2" = 0 ] && [ "$R" = "$(( a1 + a2 )):2:$(( a1 + a2 ))" ]
elif [ "$1" = 2 ]; then [ "${ms1:-0}" -ge 950 ] && [ "${ms2:-0}" -ge 950 ]
else ! grep -qi 'foreign_key_checks' /tmp/add_item.sh 2>/dev/null && [ "$(mariadb -N -e 'SELECT @@global.foreign_key_checks')" = 1 ] && [ "$(mariadb -N -e "SELECT COUNT(*) FROM information_schema.referential_constraints WHERE constraint_schema='lab' AND table_name='order_items' AND referenced_table_name='orders'")" = 1 ]; fi
"""
b.nt('같은 주문에 상품 줄을 동시에 담으면 한쪽이 데드락으로 실패한다',
     '주문 서비스의 `lab.orders`(열: `id`, `total`)와 `lab.order_items`(열: `id`, `order_id`, `amt`)는 외래 키로 이어져 있습니다. 앱은 `/opt/lab/add_item.sh 주문번호 금액` 으로 상품 줄을 담고 주문 합계를 올립니다(`cat` 으로 열어 보세요. `SELECT SLEEP(1)` 은 앱의 가격 검증 시간입니다). '
     '그런데 **같은 주문**에 줄을 담는 요청 두 개가 거의 동시에 들어오면 한쪽이 `ERROR 1213 Deadlock found` 로 실패합니다. 서버의 데드락 기록에도 남아 있습니다.\n\n'
     '재현: `bash /opt/lab/add_item.sh 7 10 & bash /opt/lab/add_item.sh 7 20 & wait` 한 뒤 `DELETE FROM order_items; UPDATE orders SET total=0` 으로 되돌리세요.\n\n'
     '`/tmp/add_item.sh` 로 복사해 고쳐서, **같은 주문에 동시에 담아도 모두 오류 없이 저장되고 합계가 줄 금액의 합과 맞게** 하세요. 외래 키는 그대로 두고 `SELECT SLEEP(1)` 은 지우지 않습니다. (채점은 DML 권한만 가진 계정으로 요청 두 개를 같은 순간에 시작시킵니다.)',
     '데드락 기록에서 두 트랜잭션이 각각 어떤 표의 어떤 행에 어떤 모드의 락을 쥐고 있었는지 보세요. 앱이 `INSERT` 한 표가 아닌 다른 표의 행이 나옵니다. 그 락이 왜 생겼는지, 같은 행을 둘이 쥔 채 바꾸려 하면 어떻게 되는지 생각해 보세요.',
     "mariadb -e 'SHOW ENGINE INNODB STATUS\\G' | sed -n '/LATEST DETECTED DEADLOCK/,/^TRANSACTIONS/p'   # orders 행에 lock mode S, 기다리는 쪽은 lock_mode X\n"
     "cat > /tmp/add_item.sh <<'EOF'\n#!/bin/bash\nmariadb lab -e \"START TRANSACTION;\nUPDATE orders SET total = total + $2 WHERE id = $1;\nSELECT SLEEP(1);\nINSERT INTO order_items (order_id, amt) VALUES ($1, $2);\nCOMMIT;\"\nEOF\n"
     "bash /tmp/add_item.sh 7 10 & bash /tmp/add_item.sh 7 20 & wait\nmariadb lab -e 'SELECT * FROM orders WHERE id=7; SELECT * FROM order_items; DELETE FROM order_items; UPDATE orders SET total=0'\n\n"
     "# 외래 키가 있는 자식 표에 INSERT 하면 InnoDB 는 부모 행(orders)에 공유(S) 락을 건다. 두 요청이 모두 S 락을 쥔 채(S 끼리는 부딪히지 않는다) 부모 행을 UPDATE 하려 하면 X 락이 필요해서 서로 상대의 S 락이 풀리길 기다리는 락 승격 데드락이 된다. "
     "부모 행을 먼저 UPDATE(또는 SELECT ... FOR UPDATE)로 X 락부터 잡으면 둘째 요청이 첫째가 끝나길 줄 서서 기다릴 뿐이라 데드락이 없다. 외래 키를 지우면 막히지 않지만 고아 행을 막아 주던 보장을 잃는다. 데드락 오류를 받고 처음부터 재시도해도 결과는 맞다",
     lab(T2_SQL, [('add_item.sh', ADD)], post=T2_POST),
     [chk('같은 주문에 동시에 두 줄을 담아도 모두 오류 없이 저장되고 합계가 맞다', grader(T2_G, '1')), chk('앱의 처리 시간(1초)은 그대로 걸린다', grader(T2_G, '2')), chk('외래 키 제약은 그대로 남아 있고 검사도 꺼지지 않았다', grader(T2_G, '3'))])

# ---------------------------------------------------------------- 3 번진 락 대기의 뿌리
T3_SQL = ("CREATE TABLE items (id INT PRIMARY KEY, stock INT NOT NULL) ENGINE=InnoDB; INSERT INTO items VALUES (1,10),(2,10),(3,10),(4,10); "
          "CREATE TABLE ledger (id INT PRIMARY KEY, seen INT NOT NULL DEFAULT 0) ENGINE=InnoDB; INSERT INTO ledger (id) SELECT seq FROM seq_1_to_3000; "
          "DROP USER IF EXISTS 'support'@'localhost'; DROP USER IF EXISTS 'web'@'localhost'; DROP USER IF EXISTS 'api'@'localhost'; DROP USER IF EXISTS 'report'@'localhost'; DROP USER IF EXISTS 'batch'@'localhost'; "
          "CREATE USER 'support'@'localhost' IDENTIFIED BY 'Sp-8420'; CREATE USER 'web'@'localhost' IDENTIFIED BY 'Wb-3317'; CREATE USER 'api'@'localhost' IDENTIFIED BY 'Ap-6054'; "
          "CREATE USER 'report'@'localhost' IDENTIFIED BY 'Rp-5521'; CREATE USER 'batch'@'localhost' IDENTIFIED BY 'Bt-9083'; "
          "GRANT SELECT, UPDATE ON lab.* TO 'support'@'localhost', 'web'@'localhost', 'api'@'localhost', 'report'@'localhost', 'batch'@'localhost';")
def sess(user, pw, sql):
    return "( printf '" + sql + "'; exec sleep 7211 ) | setsid mariadb -u" + user + " -p" + pw + " lab >/dev/null 2>&1 &"
T3_POST = ("; " + sess('report', 'Rp-5521', 'START TRANSACTION;\\nSELECT COUNT(*) FROM items;\\n') + " sleep 1; "
           + sess('batch', 'Bt-9083', 'START TRANSACTION;\\nUPDATE ledger SET seen=1 WHERE id<=2500;\\n') + " sleep 1; "
           + sess('support', 'Sp-8420', 'START TRANSACTION;\\nUPDATE items SET stock=0 WHERE id=1;\\n') + " sleep 1; "
           + sess('web', 'Wb-3317', 'SET SESSION innodb_lock_wait_timeout=100000;\\nSTART TRANSACTION;\\nUPDATE items SET stock=stock-1 WHERE id=2;\\nUPDATE items SET stock=stock-1 WHERE id=1;\\nCOMMIT;\\n') + " sleep 1; "
           + sess('api', 'Ap-6054', 'SET SESSION innodb_lock_wait_timeout=100000;\\nUPDATE items SET stock=stock-1 WHERE id=2;\\n') + " "
           "for i in $(seq 1 40); do [ \"$(mariadb -N -e 'SELECT COUNT(*) FROM information_schema.innodb_lock_waits')\" = 2 ] && break; sleep 0.5; done")
T3_G = r"""NS=$(mariadb -N -e "SELECT COUNT(*) FROM information_schema.processlist WHERE user='support'")
case $1 in
1) [ "$NS" = 0 ];;
2) [ "$(mariadb -N -e "SELECT COUNT(*) FROM information_schema.innodb_trx t JOIN information_schema.processlist p ON p.id=t.trx_mysql_thread_id WHERE p.user='report' OR (p.user='batch' AND t.trx_rows_locked>=2000)")" = 2 ];;
3) [ "$NS" = 0 ] || exit 1
   Q="SELECT (SELECT COUNT(*) FROM lab.items WHERE (id=1 AND stock<=9) OR (id=2 AND stock<=8))=2 AND (SELECT COUNT(DISTINCT p.user) FROM information_schema.processlist p WHERE p.user IN ('web','api') AND p.command='Sleep' AND p.id NOT IN (SELECT trx_mysql_thread_id FROM information_schema.innodb_trx))=2"
   i=0; while [ $i -lt 12 ]; do [ "$(mariadb -N -e "$Q")" = 1 ] && exit 0; i=$((i+1)); sleep 0.5; done; exit 1;;
esac
"""
b.nt('재고 수정 요청이 줄줄이 멈췄다: 열려 있는 세션이 여럿이다',
     '쇼핑몰의 `lab.items`(열: `id`, `stock`)를 고치는 요청이 줄줄이 멈췄습니다. 지금 `UPDATE items SET stock=stock-1 WHERE id=2` 를 하면 오래 기다리다 `ERROR 1205` 가 납니다(확인할 때는 `SET SESSION innodb_lock_wait_timeout=2;` 를 먼저 하세요). 서버에는 계정 5개(`support`, `web`, `api`, `report`, `batch`)의 접속이 남아 있고, 그중 `web` 과 `api` 의 재고 수정 요청이 기다리는 중입니다.\n\n'
     '**멈춘 요청들이 풀리도록** 하세요. 단, `web` 과 `api` 의 요청은 **끊기지 않고 끝까지 처리**되어야 하고(둘의 세션이 끊기면 안 됩니다), 재고와 무관하게 다른 일을 하던 세션도 끊으면 안 됩니다. 끊을 세션은 최소로 하세요.',
     '`information_schema.innodb_trx` 로 열린 트랜잭션의 상태를 보고, `innodb_lock_waits` 로 누가 누구를 기다리는지 짝을 읽으세요. 짝을 따라가면 기다리기만 하는 쪽과 기다림을 받기만 하는 쪽이 갈립니다. 오래됐다거나 락이 많다는 것만으로는 막는 세션이 아닙니다.',
     "mariadb -e \"SELECT trx_id, trx_mysql_thread_id, trx_state, trx_started, trx_rows_locked FROM information_schema.innodb_trx\"\n"
     "mariadb -e \"SELECT * FROM information_schema.innodb_lock_waits\"\n"
     "mariadb -N -e \"SELECT trx_mysql_thread_id FROM information_schema.innodb_trx WHERE trx_id IN (SELECT blocking_trx_id FROM information_schema.innodb_lock_waits) AND trx_id NOT IN (SELECT requesting_trx_id FROM information_schema.innodb_lock_waits)\" > /tmp/root_id.txt\n"
     "mariadb -e \"KILL $(cat /tmp/root_id.txt)\"\n\n"
     "# 대기 짝은 api -> web -> support 로 이어진다. 맨 앞의 support 세션(id 1 행을 잡은 채 쉬는 트랜잭션)을 끊으면 web 이 id 1 을 얻어 끝나고, 이어서 api 도 끝난다. 가장 오래 열린 트랜잭션(report, 락 0개)과 락을 가장 많이 쥔 트랜잭션(batch, 2500행)은 아무도 막지 않는 세션이라 끊으면 남의 일만 잃는다. "
     "sys.innodb_lock_waits 가 알려 주는 'KILL 대상'은 각 대기자를 직접 막는 세션이라, api 줄에서는 web 이 나와 뿌리가 아니다. web 을 끊으면 재고 수정 요청 하나를 잃고 support 는 그대로 남는다",
     lab(T3_SQL, post=T3_POST),
     [chk('막힌 요청들의 뿌리가 되는 세션이 정리되었다', grader(T3_G, '1')), chk('다른 일을 하던 세션들은 끊기지 않았다', grader(T3_G, '2')), chk('web·api 의 요청이 끊기지 않고 끝까지 처리되어 재고에 모두 반영되었다', grader(T3_G, '3'))])

# ---------------------------------------------------------------- 4 타임아웃 뒤 반쯤 남은 이체
VENDOR = """#!/bin/bash
# 외부 업체가 준 이체 프로그램(수정할 수 없다). 사용법: vendor_transfer.sh 보내는계좌 받는계좌 금액
# 서버가 한 문장을 거절해도 다음 문장을 계속 보낸다(--force). 락을 오래 기다리지 않도록 대기 시간은 1초로 둔다.
mariadb --force lab <<SQL
SET SESSION innodb_lock_wait_timeout=1;
START TRANSACTION;
INSERT INTO transfers (from_id, to_id, amt) VALUES ($1, $2, $3);
UPDATE accounts SET bal = bal - $3 WHERE id = $1;
UPDATE accounts SET bal = bal + $3 WHERE id = $2;
COMMIT;
SQL
"""
T4_SQL = ("CREATE TABLE accounts (id INT PRIMARY KEY, bal INT NOT NULL) ENGINE=InnoDB; INSERT INTO accounts VALUES (1,1000),(2,1000); "
          "CREATE TABLE transfers (id INT AUTO_INCREMENT PRIMARY KEY, from_id INT NOT NULL, to_id INT NOT NULL, amt INT NOT NULL) ENGINE=InnoDB;")
T4_CFG = ('/etc/mysql/mariadb.conf.d/60-lab-tune.cnf', "[mysqld]\nmax_connections=88\n")
T4_G = put('/tmp/.g_vendor.sh', VENDOR) + "\n" + r"""reset() { mariadb lab -e "DELETE FROM transfers; UPDATE accounts SET bal=1000"; }
run() { cd /tmp; su -s /bin/bash nobody -c "timeout 10 bash /tmp/.g_vendor.sh 1 2 $1" >/dev/null 2>&1; }
t=$(date +%s); amt=$(( 50 + t % 200 ))
case $1 in
1) reset
   ( mariadb lab -e "START TRANSACTION; UPDATE accounts SET bal=bal WHERE id=2; SELECT SLEEP(3); ROLLBACK" >/dev/null 2>&1 ) & p=$!
   sleep 0.7; run $amt; wait $p
   R=$(mariadb -N lab -e "SELECT CONCAT((SELECT COUNT(*) FROM transfers),':',(SELECT GROUP_CONCAT(bal ORDER BY id) FROM accounts))"); reset
   [ "$R" = "0:1000,1000" ];;
2) reset; run $amt
   R=$(mariadb -N lab -e "SELECT CONCAT((SELECT COUNT(*) FROM transfers),':',(SELECT GROUP_CONCAT(bal ORDER BY id) FROM accounts))"); reset
   [ "$R" = "1:$(( 1000 - amt )),$(( 1000 + amt ))" ];;
3) [ "$(mariadb -N -e 'SELECT @@innodb_rollback_on_timeout')" = 1 ] || exit 1
   l=$(mariadbd --print-defaults 2>/dev/null | tr ' ' '\n' | grep -i '^--innodb[_-]rollback[_-]on[_-]timeout' | tail -1)
   case "$l" in --innodb[_-]rollback[_-]on[_-]timeout|*=1|*=[Oo][Nn]|*=[Tt][Rr][Uu][Ee]) exit 0;; esac; exit 1;;
4) [ "$(mariadb -N -e 'SELECT @@max_connections')" = 88 ] && mariadbd --print-defaults 2>/dev/null | tr ' ' '\n' | grep -q '^--max[_-]connections=88$';;
esac
"""
b.nt('락 대기 초과(1205)가 난 이체가 일부만 반영되었다',
     '`lab.accounts`(열: `id`, `bal`)와 이체 기록 `lab.transfers` 를 쓰는 이체 프로그램 `/opt/lab/vendor_transfer.sh 보내는계좌 받는계좌 금액` 은 외부 업체가 준 것이라 **고칠 수 없습니다**(`cat` 으로 열어 볼 수는 있습니다). '
     '받는 계좌 행을 다른 세션이 잠시 쥐고 있으면 이체가 `ERROR 1205 Lock wait timeout exceeded` 를 내는데, 프로그램은 오류와 상관없이 정상 종료합니다. 그리고 나중에 보면 **이체 기록은 남아 있고 보내는 계좌의 잔액만 줄어 있습니다.**\n\n'
     '재현: `mariadb lab -e "START TRANSACTION; UPDATE accounts SET bal=bal WHERE id=2; SELECT SLEEP(5); ROLLBACK" &` 직후에 `bash /opt/lab/vendor_transfer.sh 1 2 100` 을 실행하고, 끝나면 두 표를 확인한 뒤 `DELETE FROM transfers; UPDATE accounts SET bal=1000` 으로 되돌리세요.\n\n'
     '프로그램은 그대로 두고 **서버 쪽을 고쳐서**, 락 대기 초과로 실패한 이체는 **이체 기록도 잔액 변경도 남지 않게** 하세요. 서버를 **다시 시작해도** 같아야 하고, 설정 파일의 다른 설정(`max_connections`)은 그대로 두어야 합니다. 대기가 없을 때의 이체는 지금처럼 정상 처리되어야 합니다.',
     '1205 가 난 뒤 서버가 그 트랜잭션을 어떻게 다루는지 생각해 보세요. 문장 하나만 실패하고 앞의 변경은 그대로 열려 있는지, 전체가 되돌려지는지를 정하는 서버 변수가 있습니다. 그 변수가 지금 어떤 값이고 언제 바꿀 수 있는지 `SHOW VARIABLES` 와 `SET GLOBAL` 의 반응으로 확인해 보세요.',
     "mariadb lab -e \"START TRANSACTION; UPDATE accounts SET bal=bal WHERE id=2; SELECT SLEEP(5); ROLLBACK\" >/dev/null 2>&1 &\nsleep 1\nbash /opt/lab/vendor_transfer.sh 1 2 100\nwait\nmariadb lab -e 'SELECT * FROM accounts; SELECT * FROM transfers'   # 이체 기록 1건, 1번 계좌만 900\n"
     "mariadb lab -e 'DELETE FROM transfers; UPDATE accounts SET bal=1000'\n"
     "mariadb -e \"SHOW VARIABLES LIKE 'innodb_rollback_on_timeout'\"      # OFF\nmariadb -e \"SET GLOBAL innodb_rollback_on_timeout=1\"          # 읽기 전용 변수라 오류\n"
     "printf '[mysqld]\\ninnodb_rollback_on_timeout=1\\n' > /etc/mysql/mariadb.conf.d/80-rollback.cnf\n"
     "mariadb-admin shutdown\nfor i in $(seq 1 30); do mariadb-admin ping >/dev/null 2>&1 || break; sleep 0.5; done\n"
     "nohup mysqld_safe >/dev/null 2>&1 &\nfor i in $(seq 1 60); do mariadb -e 'select 1' >/dev/null 2>&1 && break; sleep 0.5; done\nmariadb -e 'SELECT @@innodb_rollback_on_timeout, @@max_connections'\n\n"
     "# InnoDB 는 락 대기 초과(1205)가 나도 기본값(OFF)에서는 그 문장만 취소하고 트랜잭션은 열어 둔다. 오류를 삼키고 COMMIT 까지 보내는 프로그램이면 앞서 바뀐 이체 기록과 보내는 계좌 변경이 그대로 커밋된다. "
     "innodb_rollback_on_timeout=ON 이면 시간 초과 때 트랜잭션 전체를 되돌려 COMMIT 이 와도 남는 것이 없다. 이 변수는 읽기 전용이라 SET GLOBAL 로는 못 바꾸고 설정 파일에 쓴 뒤 서버를 다시 띄워야 한다. "
     "데드락(1213)은 이 변수와 상관없이 항상 트랜잭션 전체가 되돌려진다. 앱을 고칠 수 있다면 오류가 나면 ROLLBACK 하고 처음부터 다시 하는 쪽이 더 확실하다",
     lab(T4_SQL, [('vendor_transfer.sh', VENDOR)], cfg=T4_CFG),
     [chk('락 대기 초과로 실패한 이체는 이체 기록도 잔액 변경도 남지 않는다', grader(T4_G, '1')), chk('대기가 없을 때의 이체는 기록과 잔액이 모두 정상 처리된다', grader(T4_G, '2')),
      chk('서버를 다시 시작해도 같은 설정이 적용된다 (지금 값과 설정 파일 모두)', grader(T4_G, '3')), chk('설정 파일의 다른 설정은 그대로 남아 있다', grader(T4_G, '4'))])

# ---------------------------------------------------------------- 5 저장 성공인데 사라진다
APPCNF = "[client]\nuser=app\npassword=Ap-3175\ndatabase=lab\n"
T5_SQL = ("CREATE TABLE notes (id INT PRIMARY KEY, body VARCHAR(40) NOT NULL) ENGINE=InnoDB; INSERT INTO notes VALUES (1,'init'),(2,'init'),(3,'init'); "
          "DROP USER IF EXISTS 'app'@'localhost'; CREATE USER 'app'@'localhost' IDENTIFIED BY 'Ap-3175'; GRANT SELECT, INSERT, UPDATE, DELETE ON lab.* TO 'app'@'localhost';")
T5_CFG = ('/etc/mysql/mariadb.conf.d/60-legacy-tuning.cnf', "[mysqld]\n# 예전 서버에서 가져온 설정\ninit_connect='SET autocommit=0'\nmax_connections=88\n")
T5_G = put('/tmp/.g_app.cnf', APPCNF) + "\n" + r"""APP="mariadb --defaults-extra-file=/tmp/.g_app.cnf"
case $1 in
1) [ "$($APP -N -e 'SELECT @@autocommit' 2>/dev/null)" = 1 ];;
2) t="v$(date +%s%N)"; $APP -e "UPDATE notes SET body='$t' WHERE id=1" >/dev/null 2>&1; R=$(mariadb -N lab -e "SELECT body FROM notes WHERE id=1"); mariadb lab -e "UPDATE notes SET body='init'"; [ "$R" = "$t" ];;
3) mariadbd --print-defaults 2>/dev/null | sed 's/ --/\n--/g' > /tmp/.g_pd
   ! grep -Eiq '^"?--autocommit *= *(0|off|false)' /tmp/.g_pd || exit 1
   l=$(grep -i '^"\{0,1\}--init[_-]connect=' /tmp/.g_pd | tail -1)
   ! echo "$l" | grep -Eiq 'autocommit *= *(0|off|false)';;
4) [ "$(mariadb -N -e 'SELECT @@max_connections')" = 88 ] && mariadbd --print-defaults 2>/dev/null | tr ' ' '\n' | grep -q '^--max[_-]connections=88$';;
5) [ "$(mariadb -N -e "SHOW GRANTS FOR 'app'@'localhost'" | grep -v '^GRANT USAGE ON ')" = 'GRANT SELECT, INSERT, UPDATE, DELETE ON `lab`.* TO `app`@`localhost`' ];;
esac
"""
b.nt('저장은 성공이라고 나오는데 다시 조회하면 옛 값이다',
     '앱은 `/opt/lab/app.cnf`(접속 정보 파일)의 `app` 계정으로 `lab.notes`(열: `id`, `body`)에 저장합니다. 그런데 앱 화면에는 저장이 성공했다고 나오는데 **조금 뒤 조회하면 옛 값**이 보입니다. 같은 일을 관리자(root)로 하면 문제없이 저장됩니다.\n\n'
     '재현: `mariadb --defaults-extra-file=/opt/lab/app.cnf -e "UPDATE notes SET body=\'x\' WHERE id=1"` 뒤에 root 로 `SELECT * FROM notes` 를 보세요. 원인을 찾아 **서버 쪽을 고쳐서**, 앱 계정으로 새로 접속해 저장한 값이 바로 남게 하세요. '
     '**서버를 다시 시작해도** 같아야 하고, 설정 파일에 있는 다른 설정(`max_connections`)과 앱 계정의 권한은 그대로 두어야 합니다. 앱의 접속 정보 파일은 채점이 자기 사본을 쓰므로 고쳐도 소용없습니다.',
     'root 로는 재현되지 않으니 **앱 계정으로 접속해서** 그 접속의 설정값을 확인해 보세요(`SELECT @@변수`). 접속이 열릴 때 서버가 자동으로 실행하는 문장이 있는지, 그 값이 어디서 왔는지(실행 중인 서버 변수와 서버가 읽는 설정 파일)를 찾아야 합니다.',
     "mariadb --defaults-extra-file=/opt/lab/app.cnf -e 'SELECT @@autocommit'      # 0\nmariadb -N -e 'SELECT @@autocommit'                                          # 1 (root 는 안 걸린다)\n"
     "mariadb -e \"SHOW VARIABLES LIKE 'init_connect'\"\ngrep -rn init_connect /etc/mysql/\n"
     "sed -i '/^init_connect/d' /etc/mysql/mariadb.conf.d/60-legacy-tuning.cnf\nmariadb -e \"SET GLOBAL init_connect=''\"\n"
     "mariadb --defaults-extra-file=/opt/lab/app.cnf -e \"UPDATE notes SET body='x' WHERE id=1\"\nmariadb lab -e 'SELECT * FROM notes; UPDATE notes SET body=\\'init\\''\n\n"
     "# 서버 변수 init_connect 는 SUPER 권한이 없는 계정이 접속할 때마다 실행할 문장을 정한다. 옛 서버의 설정에서 가져온 'SET autocommit=0' 때문에 앱 계정의 접속은 모두 트랜잭션을 연 채 시작하고, 앱이 COMMIT 을 하지 않으니 접속이 끊길 때 저장이 롤백되어 사라진다(그동안 잠긴 행도 계속 쥔다). root 는 이 문장이 적용되지 않아 재현이 안 된다. "
     "SET GLOBAL 은 새 접속부터 적용되고 재시작하면 사라지므로 설정 파일의 줄도 함께 고친다(줄을 지우거나 autocommit=1 로 바꾼다). 앱 계정에 SUPER 를 주면 init_connect 를 건너뛰지만 권한을 넓히는 잘못된 우회다",
     lab(T5_SQL, [('app.cnf', APPCNF)], cfg=T5_CFG),
     [chk('앱 계정으로 새로 접속하면 문장이 바로 저장되는 모드다', grader(T5_G, '1')), chk('앱 계정으로 저장한 값이 다른 접속에서도 보인다', grader(T5_G, '2')),
      chk('서버를 다시 시작해도 같은 증상이 돌아오지 않는다 (설정 파일 기준)', grader(T5_G, '3')), chk('설정 파일의 다른 설정은 그대로 남아 있다', grader(T5_G, '4')), chk('앱 계정의 권한은 그대로다', grader(T5_G, '5'))])

# ---------------------------------------------------------------- 6 격리 수준을 낮춘 뒤 쓰기 실패
SAVE = """#!/bin/bash
# 프로필 소개글을 저장한다. 사용법: app_save.sh 번호 글
# 락 대기를 줄이려고 지난 배포부터 이 앱의 접속은 READ COMMITTED 를 쓴다(되돌리지 않는다)
mariadb lab -e "SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED; UPDATE profiles SET bio='$2' WHERE id=$1;"
"""
T6_SQL = "CREATE TABLE profiles (id INT PRIMARY KEY, bio VARCHAR(40) NOT NULL) ENGINE=InnoDB; INSERT INTO profiles VALUES (1,'init'),(2,'init'),(3,'init');"
T6_CFG = ('/etc/mysql/mariadb.conf.d/70-legacy-binlog.cnf', "[mysqld]\n# 예전 서버에서 가져온 설정\nlog_bin=/var/lib/mysql/mysql-bin\nserver_id=1\nbinlog_format=STATEMENT\n")
T6_G = put('/tmp/.g_save.sh', SAVE) + "\n" + r"""case $1 in
1) t="v$(date +%s%N)"; cd /tmp; su -s /bin/bash nobody -c "timeout 10 bash /tmp/.g_save.sh 2 $t" >/dev/null 2>&1
   R=$(mariadb -N lab -e "SELECT bio FROM profiles WHERE id=2"); mariadb lab -e "UPDATE profiles SET bio='init'"; [ "$R" = "$t" ];;
2) [ "$(mariadb -N -e 'SELECT @@global.log_bin')" = 1 ] && [ "$(mariadb -N -e 'SELECT @@global.binlog_format')" != STATEMENT ];;
3) l=$(mariadbd --print-defaults 2>/dev/null | tr ' ' '\n' | grep -i '^--binlog[_-]format=' | tail -1)
   case "$l" in *[Ss][Tt][Aa][Tt][Ee][Mm][Ee][Nn][Tt]*) exit 1;; esac
   mariadbd --print-defaults 2>/dev/null | tr ' ' '\n' | grep -q '^--log[_-]bin=' && mariadbd --print-defaults 2>/dev/null | tr ' ' '\n' | grep -q '^--server[_-]id=1$';;
esac
"""
b.nt('배포 뒤 앱의 저장이 ERROR 1665 로 실패한다',
     '프로필 서비스의 앱은 `/opt/lab/app_save.sh 번호 글` 로 `lab.profiles`(열: `id`, `bio`)에 저장합니다(`cat` 으로 열어 보세요). 락 대기를 줄이려고 지난 배포부터 앱의 접속이 **READ COMMITTED** 를 쓰는데, 배포 뒤로 **모든 저장이 오류**로 실패합니다. 관리자(root)가 기본 설정으로 저장하는 것은 됩니다.\n\n'
     '재현: `bash /opt/lab/app_save.sh 1 hello` 의 오류를 읽어 보세요. 앱의 격리 수준은 **되돌리지 않고**(앱은 고칠 수 없습니다. 채점은 자기 사본을 씁니다), **서버 쪽을 고쳐서** 저장이 되게 하세요. '
     '서버를 **다시 시작해도** 같아야 하고, 바이너리 로그(복구에 필요합니다)와 서버 번호 설정은 그대로 두어야 합니다.',
     '오류 메시지가 어떤 서버 설정 두 개의 조합을 말하는지 끝까지 읽어 보세요. 지금 서버의 값은 `SHOW VARIABLES` 로, 다시 띄울 때 읽는 값은 설정 파일에서 확인합니다. 바이너리 로그를 끄는 것은 해결이 아닙니다.',
     "bash /opt/lab/app_save.sh 1 hello      # ERROR 1665 ... BINLOG_FORMAT = STATEMENT ... READ COMMITTED\nmariadb -e \"SELECT @@binlog_format, @@log_bin\"\ngrep -rn binlog_format /etc/mysql/\n"
     "sed -i 's/^binlog_format=.*/binlog_format=ROW/' /etc/mysql/mariadb.conf.d/70-legacy-binlog.cnf\nmariadb -e \"SET GLOBAL binlog_format='ROW'\"\n"
     "bash /opt/lab/app_save.sh 1 hello\nmariadb lab -e \"SELECT * FROM profiles; UPDATE profiles SET bio='init'\"\n\n"
     "# STATEMENT 형식의 바이너리 로그는 문장 그대로를 기록하는데, InnoDB 가 READ COMMITTED 나 READ UNCOMMITTED 로 쓰면 같은 문장이 복제본에서 다른 결과를 낼 수 있어 서버가 쓰기를 거절한다(1665). ROW 로 바꾸면 바뀐 행 자체를 기록하고, MIXED 도 이런 문장은 ROW 로 기록해 통과한다. "
     "SET GLOBAL 은 새 접속부터 적용되고 재시작하면 사라지므로 설정 파일도 함께 고친다. 격리 수준을 REPEATABLE READ 로 되돌리거나 바이너리 로그를 꺼도 오류는 사라지지만, 앞은 락 대기를 줄이려던 배포를 되돌리는 것이고 뒤는 복구 수단을 잃는 것이다",
     lab(T6_SQL, [('app_save.sh', SAVE)], cfg=T6_CFG),
     [chk('READ COMMITTED 로 접속한 앱의 저장이 성공한다', grader(T6_G, '1')), chk('바이너리 로그와 서버 번호 설정이 켜진 채 유지되고 저장 문제가 풀린다', grader(T6_G, '2')),
      chk('서버를 다시 시작해도 같은 증상이 돌아오지 않고 다른 설정은 그대로다 (설정 파일 기준)', grader(T6_G, '3'))])

# ---------------------------------------------------------------- 객관식·빈칸·순서
b.choice('트랜잭션을 연 뒤 한참 있다가 처음 읽었다: 어느 시점의 데이터가 보일까',
         '기본 격리 수준(REPEATABLE READ)에서 배치가 10:00 에 `START TRANSACTION` 만 하고 다른 일을 하다가 10:05 에 처음 `SELECT` 했습니다. 다른 세션이 같은 행을 10:02 와 10:07 에 바꿔 각각 커밋했습니다. 배치가 10:05 와 10:10 에 그 행을 읽으면 무엇이 보일까요? (`WITH CONSISTENT SNAPSHOT` 은 쓰지 않았습니다.)',
         '스냅샷이 트랜잭션을 연 때가 아니라 어느 순간에 정해지는지 생각해 보세요.',
         ['10:02 의 변경은 보이고, 10:10 에 읽어도 10:07 의 변경은 안 보인다', '10:00 시점의 값이 두 번 모두 보이고, 10:02 의 변경도 보이지 않는다', '10:05 에는 10:02 의 변경이, 10:10 에는 10:07 의 변경까지 보인다', '10:05 에 읽는 순간 10:02 에 커밋된 행의 락을 기다리며 멈춘다'], 0,
         'REPEATABLE READ 의 스냅샷은 `START TRANSACTION` 때가 아니라 **그 트랜잭션의 첫 번째 읽기(일관된 읽기)** 때 만들어지고 끝까지 유지됩니다. 그래서 10:02 에 커밋된 변경은 첫 읽기(10:05) 전이라 보이고, 10:07 의 변경은 스냅샷 뒤라 10:10 에 다시 읽어도 보이지 않습니다. '
         '트랜잭션을 연 시점의 데이터로 고정하려면 `START TRANSACTION WITH CONSISTENT SNAPSHOT` 으로 시작해야 합니다(이 서버에서 확인했습니다). 일반 SELECT 는 락을 걸지 않으므로 기다리며 멈추지도 않습니다. 읽을 때마다 최신 커밋이 보이는 것은 READ COMMITTED 의 동작입니다.')
b.fill('기다리지 않고 바로 실패하는 FOR UPDATE', '좌석 한 개를 잠그려는데 다른 손님이 이미 그 행을 잠갔다면 **락 대기 시간을 기다리지 않고 바로 오류**가 나게 하려고 합니다. 빈칸에 알맞은 옵션을 고르세요. (오류 없이 잠긴 행을 건너뛰는 옵션이 아닙니다.)',
       '이 서버의 `FOR UPDATE` 뒤에 붙일 수 있는 옵션 중 기다림을 없애는 것을 떠올려 보세요.',
       'SELECT * FROM seats WHERE id = 7 FOR UPDATE {0};', ['NOWAIT', 'SKIP LOCKED', 'WAIT 5', 'NO LOCK', 'LOCK IN SHARE MODE'], [0],
       '`NOWAIT` 는 행이 이미 잠겨 있으면 기다리지 않고 즉시 오류를 냅니다(이 서버에서 6ms 만에 `ERROR 1205 Lock wait timeout exceeded` 가 났습니다). `SKIP LOCKED` 는 잠긴 행을 오류 없이 건너뛰고 나머지만 돌려주며, `WAIT 5` 는 5초까지 기다립니다. `NO LOCK` 은 이 문법에 없고, `LOCK IN SHARE MODE` 는 다른 형태의 락 문장이라 뒤에 붙지 않습니다.')
b.order('번진 락 대기의 뿌리를 찾아 끊는 순서', '락 대기가 줄줄이 번져 요청이 멈춘 서버에서 원인 세션을 찾아 정리합니다. 각 단계는 **바로 앞 단계의 결과**를 써서 하는 일이고, 세션은 **끊어도 되는 일인지 확인이 끝난 뒤에만** 끊으며, 끊은 다음에는 결과를 확인합니다.',
        '앞 단계에서 얻은 정보를 다음 단계가 어떻게 쓰는지 따라가 보세요.',
        ['그 트랜잭션의 세션 번호로 `PROCESSLIST` 에서 계정과 열린 시간을 확인한다', '멈춘 트랜잭션이 끝나 `innodb_trx` 에서 `LOCK WAIT` 가 없어졌는지 확인한다', '`innodb_lock_waits` 에서 멈춘 트랜잭션마다 누구를 기다리는지 짝을 읽는다',
         '끊어도 되는 일인지 확인한 뒤 그 세션을 `KILL` 한다', '`innodb_trx` 에서 `LOCK WAIT` 상태로 멈춘 트랜잭션들을 모은다', '짝에서 기다리는 쪽에는 나오지 않고 기다림만 받는 트랜잭션을 가려낸다'], [4, 2, 5, 0, 3, 1],
        '멈춘 트랜잭션을 모으고(`innodb_trx`) -> 대기 짝을 읽고(`innodb_lock_waits`) -> 그중 기다리지 않는 맨 뿌리를 고르고 -> 그 세션이 누구의 무슨 일인지 확인하고 -> 끊고 -> 풀렸는지 확인하는 순서입니다. 직접 막는 세션(줄의 바로 앞)이 아니라 뿌리를 끊어야 하고, 오래 열렸거나 락이 많다는 이유만으로 끊으면 안 막는 세션을 잃을 수 있습니다. '
        '끊긴 세션의 트랜잭션은 롤백되므로 그 일을 맡은 쪽에 알려 다시 시도하게 해야 합니다.')

if __name__ == '__main__':
    preview(b)
