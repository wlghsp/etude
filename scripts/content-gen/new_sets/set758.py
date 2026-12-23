import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 758: 트랜잭션·동시성 실습 3 (단원 73 "트랜잭션·동시성과 문제 해결" 의 세 번째 실습 짝). 선행 실습: 637(갱신 손실·원자적 갱신·FOR UPDATE·낙관적 락·UNIQUE 멱등), 638(SKIP LOCKED·write skew·데드락 재시도).
# 비교한 세트(데이터베이스 분야 터미널·퀴즈 전체, 형제 세트 set641~757 제목·퀴즈):
#  - 502(autocommit 값·ROLLBACK·SAVEPOINT·커밋 전 변경 안 보임·FOR UPDATE 락 대기·열린 트랜잭션 찾기·KILL·데드락 만들어 보기), 503(Lock wait timeout 의 막는 세션 찾아 KILL)
#  - 557(기본 격리 수준·READ UNCOMMITTED·스냅샷 읽기 vs 현재 읽기·SERIALIZABLE·서버 기본 격리 변경), 558(공유 락·갭 락·READ COMMITTED 갭 락 없음·ALTER 의 MDL 대기와 범인 KILL·락 대기 시간 변수)
#  - 561(오래된 행을 나눠서 지우기), 513(폭주한 세션 찾기·KILL QUERY), 665(계정별 접속 수 제한), 687(DML), 717(LAST_INSERT_ID 퀴즈), 371(AUTO_INCREMENT 기초)
#  - 637·638(위 선행), 747(표·인덱스 실습: 락 대기는 도구로만 쓰임), 742(백업·복구), 369·505·506(인덱스 만들기·EXPLAIN: 락 범위와 연결한 적 없음)
# 이 세트의 새 각도:
#  1 데드락이 이미 난 서버에서 SHOW ENGINE INNODB STATUS 의 "마지막 데드락" 구역을 읽어 희생 트랜잭션의 계정·표·문장을 찾는다 (502 는 데드락을 '만들기', 638 은 재시도, 읽기는 어디에도 없음)
#  2 조건 열에 인덱스가 없으면 UPDATE 가 훑은 모든 행에 락이 걸려 다른 좌석 판매까지 멈춘다 (558 의 갭 락은 빈 범위, 인덱스 실습은 락과 연결된 적 없음)
#  3 INSERT ... SELECT 로 복사하는 동안 원본 행이 잠겨 오늘 주문 결제가 멈춘다 (561 은 지우기 쪽 청크, 이 문제는 복사 쪽 락과 긴 트랜잭션)
#  4 MAX(번호)+1 로 청구서 번호를 매기면 동시 발급이 같은 번호를 받는다 (637 은 재고·쿠폰·주문 중복, 번호 채번은 어디에도 없음)
# 객관식(지난 데드락을 계속 남기는 설정), 빈칸(시퀀스로 다음 번호 받기), 순서(데드락 사고 분석·수정 순서)
# 채점: 학습자 스크립트는 DML 만 가진 OS 사용자 nobody(MariaDB unix_socket 계정)로 timeout 을 씌워 실행한다. 점검 때마다 데이터를 다시 맞추고 붙잡고 있던 세션은 KILL 로 정리한다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

KILL = ("mariadb -N -e \"SELECT CONCAT('KILL ',id,';') FROM information_schema.processlist WHERE id<>CONNECTION_ID() AND user<>'system user'\" > /tmp/.k.sql 2>/dev/null; "
        "mariadb --force < /tmp/.k.sql >/dev/null 2>&1; rm -f /tmp/.k.sql")
USERSQL = ("CREATE USER IF NOT EXISTS 'nobody'@'localhost' IDENTIFIED VIA unix_socket; GRANT SELECT, INSERT, UPDATE, DELETE, LOCK TABLES ON lab.* TO 'nobody'@'localhost'; "
           "GRANT USAGE ON *.* TO 'nobody'@'localhost' IDENTIFIED VIA unix_socket WITH MAX_STATEMENT_TIME 10;")
def lab(sql, scripts=(), post=''):
    """lab 데이터베이스를 새로 만들고(남은 세션은 먼저 끊는다) 앱 스크립트를 /opt/lab 에 둔다"""
    s = DBUP + "; " + KILL + "; " + put('/tmp/.lab_setup.sql', "SET SESSION lock_wait_timeout=5; DROP DATABASE IF EXISTS lab; CREATE DATABASE lab CHARACTER SET utf8mb4; USE lab; SET SESSION max_recursive_iterations=10000; " + sql + " " + USERSQL)
    s += "; mariadb --default-character-set=utf8mb4 < /tmp/.lab_setup.sql; rm -f /tmp/.lab_setup.sql; mkdir -p /opt/lab"
    for name, text in scripts:
        s += "; " + put('/opt/lab/' + name, text)
    return s + post + "; " + CLEAN
def grader(code, args=''):
    """긴 채점 스크립트는 파일로 풀어 실행하고 지운다 (셸 따옴표가 겹치지 않게)"""
    return put('/tmp/.g.sh', code) + f"; sh /tmp/.g.sh {args}; r=$?; rm -f /tmp/.g.sh /tmp/.g_*; [ $r = 0 ]"
KILLSLEEP = ("mariadb -N -e \"SELECT CONCAT('KILL ',id,';') FROM information_schema.processlist WHERE info LIKE '%SLEEP(__N__)%' AND id<>CONNECTION_ID()\" > /tmp/.g_k.sql 2>/dev/null; "
             "mariadb --force < /tmp/.g_k.sql >/dev/null 2>&1; ")

b = SetBuilder(758, '트랜잭션·동시성 실습 3: 데드락 기록 읽기, 인덱스 없는 락, 복사가 잡는 락, 번호 중복',
               '이미 난 데드락을 서버가 남긴 기록에서 읽어 범인을 찾고, 인덱스가 없어서 다른 행까지 잠기는 일과 복사 작업이 원본 행을 잡고 있는 일을 재현해 고칩니다. 청구서 번호가 동시 요청에서 겹치는 문제도 고칩니다.',
               'linux-db', '데이터베이스', 73, 90, '🔐',
               [{"title": "SHOW ENGINE INNODB STATUS", "url": "https://mariadb.com/kb/en/show-engine-innodb-status/"}, {"title": "START TRANSACTION", "url": "https://mariadb.com/kb/en/start-transaction/"},
                {"title": "InnoDB 락 모드", "url": "https://mariadb.com/kb/en/innodb-lock-modes/"}, {"title": "SELECT ... FOR UPDATE (WAIT / NOWAIT)", "url": "https://mariadb.com/kb/en/wait-and-nowait/"}], 758)

# ---------------------------------------------------------------- 1 데드락 기록 읽기
T1_SQL = ("CREATE TABLE orders (id INT PRIMARY KEY, state VARCHAR(10) NOT NULL) ENGINE=InnoDB; CREATE TABLE stock (sku INT PRIMARY KEY, qty INT NOT NULL) ENGINE=InnoDB; "
          "INSERT INTO orders SELECT seq, 'new' FROM seq_1_to_1200; INSERT INTO stock SELECT seq, 50 FROM seq_1_to_1200; "
          "DROP USER IF EXISTS 'web'@'localhost'; DROP USER IF EXISTS 'batch'@'localhost'; CREATE USER 'web'@'localhost' IDENTIFIED BY 'W-4410'; CREATE USER 'batch'@'localhost' IDENTIFIED BY 'B-7702'; "
          "GRANT SELECT, UPDATE ON lab.* TO 'web'@'localhost'; GRANT SELECT, UPDATE ON lab.* TO 'batch'@'localhost';")
T1_RUN = ("; O=$(( $(date +%s) % 800 + 100 )); S=$(( ($(date +%s) / 3) % 800 + 100 )); "
          "if [ $(( $(date +%s) % 2 )) = 0 ]; then U1=web; P1='W-4410'; U2=batch; P2='B-7702'; else U1=batch; P1='B-7702'; U2=web; P2='W-4410'; fi; "
          "mariadb -u$U1 -p$P1 lab -e \"START TRANSACTION; UPDATE orders SET state='packed' WHERE id=$O; SELECT SLEEP(1); UPDATE stock SET qty=qty-1 WHERE sku=$S; COMMIT;\" >/dev/null 2>&1 & p1=$!; "
          "mariadb -u$U2 -p$P2 lab -e \"START TRANSACTION; UPDATE stock SET qty=qty-1 WHERE sku=$S; SELECT SLEEP(1); UPDATE orders SET state='packed' WHERE id=$O; COMMIT;\" >/dev/null 2>&1 & p2=$!; "
          "wait $p1; wait $p2")
T1_AWK = r"""awk '
/^LATEST DETECTED DEADLOCK/ {on=1; next}
on && /^TRANSACTIONS/ {on=0}
on && /^\*\*\* WE ROLL BACK TRANSACTION/ {v=$NF; gsub(/[()]/,"",v)}
on && /^\*\*\* \([12]\) TRANSACTION:/ {b=$2; gsub(/[()]/,"",b); w=0}
on && /thread id/ {u[b]=$(NF-1)}
on && /^(UPDATE|INSERT|DELETE|SELECT)/ && s[b]=="" {s[b]=$0}
on && /WAITING FOR THIS LOCK TO BE GRANTED/ {w=1}
on && w && / of table / {t[b]=$0; w=0}
END {print u[v]; print t[v]; print s[v]}'"""
T1_G = ("mariadb -e 'SHOW ENGINE INNODB STATUS\\G' > /tmp/.g_st 2>/dev/null\n" + T1_AWK + " /tmp/.g_st > /tmp/.g_x\n"
        "case $1 in\n 1) E=$(sed -n 1p /tmp/.g_x | sed 's/[[:space:]]//g');;\n 2) E=$(sed -n 2p /tmp/.g_x | sed 's/.* of table `[^`]*`\\.`\\([^`]*\\)`.*/\\1/');;\n 3) E=$(sed -n 3p /tmp/.g_x | sed 's/.*=//; s/[^0-9]//g');;\nesac\n"
        "A=$(sed -n ${1}p /tmp/deadlock.txt 2>/dev/null | sed 's/[[:space:]]//g')\n[ -n \"$E\" ] && [ \"$A\" = \"$E\" ]\n")
b.nt('이미 난 데드락 기록 읽기: 누가 되돌려졌나',
     '운영 DB 에서 두 요청이 서로 상대가 쥔 행을 기다리다 **데드락**이 났고, InnoDB 가 한쪽 트랜잭션을 통째로 되돌렸습니다. 요청은 서로 다른 두 앱 계정(웹 요청과 배치)에서 들어왔고, 개발자는 오류를 받은 쪽만 알고 있습니다. 서버는 **가장 최근 데드락 하나**를 기억해 두는데, 이 기록에서 사고를 파악해 보세요. (연습으로 새 데드락을 또 만들면 기록이 바뀝니다. 그때는 바뀐 기록을 기준으로 답하면 됩니다.)\n\n'
     '`/tmp/deadlock.txt` 에 **세 줄**을 적으세요. 값만 한 줄에 하나씩입니다.\n1. 되돌려진(희생된) 트랜잭션을 실행한 **DB 계정 이름**\n2. 그 트랜잭션이 **기다리던 락**이 걸린 **표 이름** (데이터베이스 이름 없이)\n3. 그 트랜잭션이 **기다리다 멈춘 UPDATE 문**의 `WHERE` 조건에 있는 **숫자**',
     'InnoDB 엔진의 내부 상태를 보여 주는 SHOW 문이 있습니다. 출력이 길어서 세로(`\\G`)로 보고 `sed -n \'시작패턴,끝패턴p\'` 로 데드락 구역만 잘라 읽으면 편합니다. 구역 안에서 트랜잭션 (1) 과 (2) 중 어느 쪽이 되돌려졌는지가 어디에 적혀 있는지 찾아보세요.',
     "mariadb -e 'SHOW ENGINE INNODB STATUS\\G' | sed -n '/LATEST DETECTED DEADLOCK/,/^TRANSACTIONS/p'\n"
     "mariadb -e 'SHOW ENGINE INNODB STATUS\\G' > /tmp/st.txt\n" + T1_AWK + " /tmp/st.txt > /tmp/x.txt\n"
     "sed -n 1p /tmp/x.txt > /tmp/deadlock.txt\nsed -n 2p /tmp/x.txt | sed 's/.* of table `[^`]*`\\.`\\([^`]*\\)`.*/\\1/' >> /tmp/deadlock.txt\nsed -n 3p /tmp/x.txt | sed 's/.*=//' >> /tmp/deadlock.txt\ncat /tmp/deadlock.txt\n\n"
     "# 구역 맨 끝의 'WE ROLL BACK TRANSACTION (n)' 이 희생된 쪽이다. 그 트랜잭션 블록의 'MariaDB thread id ... localhost 계정 ...' 줄에 계정이, 그 아래 문장과 'WAITING FOR THIS LOCK TO BE GRANTED' 의 'of table' 에 표와 문장이 있다. 서버는 가장 최근 데드락 하나만 보관한다. 모두 남기려면 innodb_print_all_deadlocks 를 켠다",
     lab(T1_SQL, post=T1_RUN),
     [chk('되돌려진 쪽의 DB 계정이 맞다', grader(T1_G, '1')), chk('그 트랜잭션이 기다리던 락의 표가 맞다', grader(T1_G, '2')), chk('멈춰 있던 UPDATE 문의 조건 숫자가 맞다', grader(T1_G, '3'))])

# ---------------------------------------------------------------- 3 인덱스 없는 락
HOLD = """#!/bin/bash
# 매표소 A: 좌석 코드로 한 좌석을 임시로 잡고 결제를 기다린다(8초 동안 트랜잭션이 열려 있다). 사용법: hold_ticket.sh 코드
mariadb lab -e "START TRANSACTION; UPDATE tickets SET status='held' WHERE code='$1'; SELECT SLEEP(8); COMMIT;"
"""
T3_SQL = ("CREATE TABLE tickets (id INT PRIMARY KEY, code VARCHAR(10) NOT NULL, status VARCHAR(10) NOT NULL) ENGINE=InnoDB; "
          "INSERT INTO tickets SELECT seq, CONCAT('T-', LPAD(seq, 4, '0')), 'free' FROM seq_1_to_2000;")
T3_G = r"""mariadb lab -e "UPDATE tickets SET status='free'"
C=$(( $(date +%s) % 1500 + 200 )); B=$(( C + 300 )); CODE=$(printf 'T-%04d' $C)
( mariadb lab -e "START TRANSACTION; UPDATE tickets SET status='held' WHERE code='$CODE'; SELECT SLEEP(6); COMMIT;" >/dev/null 2>&1 ) & p=$!
sleep 1
if [ "$1" = 1 ]; then
  printf "SET SESSION innodb_lock_wait_timeout=2;\nUPDATE tickets SET status='sold' WHERE id=%s;\n" $B > /tmp/.g_p.sql
else
  printf "SET SESSION innodb_lock_wait_timeout=1;\nUPDATE tickets SET status='sold' WHERE code='%s';\n" $CODE > /tmp/.g_p.sql
fi
cd /tmp; su -s /bin/bash nobody -c 'mariadb lab < /tmp/.g_p.sql' >/dev/null 2>&1; r=$?
""" + KILLSLEEP.replace('__N__', '6') + r"""wait $p
if [ "$1" = 2 ]; then [ $r != 0 ]; else [ $r = 0 ]; fi
"""
b.nt('한 좌석만 잡았는데 다른 좌석 판매가 멈춘다',
     '매표 앱의 좌석 표 `lab.tickets` 입니다(2천 석, 열은 `id`, 좌석 코드 `code`(예: `T-0042`), `status`). 매표소 A 는 `/opt/lab/hold_ticket.sh 코드` 로 한 좌석을 **코드로** 임시 예약하고 결제를 기다리는 동안(8초) 트랜잭션을 열어 둡니다. 그런데 그동안 매표소 B 가 **전혀 다른 좌석**을 `id` 로 팔려고 하면(`UPDATE tickets SET status=\'sold\' WHERE id=1500`) 기다리다가 `ERROR 1205` 로 실패합니다.\n\n'
     '재현해 보세요. A 를 `&` 로 띄우고 곧바로 B 의 UPDATE 를 `SET SESSION innodb_lock_wait_timeout=2;` 와 함께 실행하면 됩니다. 그런 뒤 **앱의 SQL 은 바꾸지 않고 DB 쪽을 고쳐서**, 다른 좌석 판매는 기다리지 않게 하세요. 단, **같은 좌석 코드**를 또 잡으려는 요청은 여전히 기다려야 하고(락을 없애는 것이 아닙니다) 서버 기본 격리 수준은 그대로여야 합니다.',
     'A 의 UPDATE 가 어떤 행을 훑으며 찾는지 `EXPLAIN UPDATE ...` 로 보세요. 조건에 쓰는 열로 행을 바로 찾아갈 수 없으면 InnoDB 는 얼마나 많은 행을 훑고, 훑은 행의 락은 어떻게 될까요?',
     "bash /opt/lab/hold_ticket.sh T-0042 &\nsleep 1\nmariadb lab -e \"SET SESSION innodb_lock_wait_timeout=2; UPDATE tickets SET status='sold' WHERE id=1500\"   # ERROR 1205\nwait\nmariadb lab -e \"EXPLAIN UPDATE tickets SET status='held' WHERE code='T-0042'\"   # type ALL, 2000 행\n"
     "mariadb lab -e 'ALTER TABLE tickets ADD INDEX idx_code (code)'\n\n"
     "# code 에 인덱스가 없어 UPDATE 가 표 전체를 훑고, REPEATABLE READ 의 UPDATE 는 훑은 모든 행에 락을 건다(조건이 안 맞는 행도). 인덱스를 만들면 code 로 한 행만 찾아가 그 행(과 인덱스 범위)만 잠근다. 같은 코드를 또 잡으려는 요청은 같은 행이라 여전히 기다린다. 격리 수준을 READ COMMITTED 로 낮추면 증상이 줄지만 서버 전체 동작이 바뀌므로 이 문제의 답이 아니다",
     lab(T3_SQL, [('hold_ticket.sh', HOLD)]),
     [chk('코드로 잡은 좌석 때문에 다른 좌석 판매가 기다리지 않는다', grader(T3_G, '1')),
      chk('같은 코드를 또 잡으려는 요청은 여전히 기다린다', grader(T3_G, '2')),
      chk('서버 기본 격리 수준은 그대로다', "[ \"$(mariadb -N -e 'SELECT @@global.tx_isolation')\" = REPEATABLE-READ ]")])

# ---------------------------------------------------------------- 4 복사가 잡는 락
ARCHIVE = """#!/bin/bash
# 지난달 이전 주문을 보관 표로 복사한다.
# SELECT SLEEP(3) 은 복사 뒤 건수 검증 같은 후처리 시간이다(지우지 않는다)
mariadb lab -e "START TRANSACTION;
INSERT INTO orders_archive SELECT * FROM orders WHERE created < '2026-11-01';
SELECT SLEEP(3);
COMMIT;" >/dev/null
"""
T4_SQL = ("CREATE TABLE orders (id INT AUTO_INCREMENT PRIMARY KEY, created DATE NOT NULL, status VARCHAR(10) NOT NULL) ENGINE=InnoDB; "
          "CREATE TABLE orders_archive (id INT PRIMARY KEY, created DATE NOT NULL, status VARCHAR(10) NOT NULL) ENGINE=InnoDB; "
          "INSERT INTO orders (created, status) SELECT IF(seq <= 2000, DATE('2026-09-01') + INTERVAL (seq % 61) DAY, DATE('2026-11-01') + INTERVAL (seq % 20) DAY), 'open' FROM seq_1_to_3000;")
T4_RESET = "mariadb lab -e \"TRUNCATE orders_archive; DELETE FROM orders WHERE id>3000; UPDATE orders SET status='open'\"\n"
T4_G1 = T4_RESET + r"""R=$(( 2001 + $(date +%s) % 900 )); O=$(( 1 + $(date +%s) % 1900 ))
( cd /tmp; su -s /bin/bash nobody -c 'timeout 12 bash /tmp/archive.sh' >/dev/null 2>&1 ) & p=$!
sleep 1
cd /tmp
printf "SET SESSION innodb_lock_wait_timeout=1;\nUPDATE orders SET status='paid' WHERE id=%s;\n" $R > /tmp/.g_p1.sql
printf "SET SESSION innodb_lock_wait_timeout=1;\nUPDATE orders SET status='refunded' WHERE id=%s;\n" $O > /tmp/.g_p2.sql
su -s /bin/bash nobody -c 'mariadb lab < /tmp/.g_p1.sql' >/dev/null 2>&1; r1=$?
su -s /bin/bash nobody -c 'mariadb lab < /tmp/.g_p2.sql' >/dev/null 2>&1; r2=$?
wait $p
[ $r1 = 0 ] && [ $r2 = 0 ]
"""
T4_G2 = T4_RESET + r"""cd /tmp; s=$(date +%s); su -s /bin/bash nobody -c 'timeout 12 bash /tmp/archive.sh' >/dev/null 2>&1; e=$(( $(date +%s) - s ))
OLD=$(mariadb -N lab -e "SELECT COUNT(*) FROM orders WHERE created < '2026-11-01'")
[ $e -ge 3 ] && [ "$OLD" -gt 0 ] && [ "$(mariadb -N lab -e 'SELECT COUNT(*) FROM orders_archive')" = "$OLD" ] && [ "$(mariadb -N lab -e "SELECT COUNT(*) FROM orders_archive a JOIN orders o ON o.id=a.id AND o.created=a.created WHERE a.created < '2026-11-01'")" = "$OLD" ]
"""
b.nt('야간 보관 작업이 도는 동안 오늘 주문의 결제가 멈춘다',
     '`/opt/lab/archive.sh` 는 지난달 이전 주문을 `orders_archive` 로 복사하는 야간 작업입니다(`cat` 으로 열어 보세요). 복사가 끝난 뒤 후처리(`SELECT SLEEP(3)`)까지 한 트랜잭션입니다. 그런데 이 작업이 도는 동안 **복사 대상이 아닌 오늘 주문**의 결제 처리(`UPDATE orders SET status=\'paid\' WHERE id=2500`)까지 기다리다 `ERROR 1205` 가 납니다. (재현: 작업을 `&` 로 띄운 뒤 곧바로 `SET SESSION innodb_lock_wait_timeout=1;` 와 함께 그 UPDATE 를 실행하세요. `orders` 의 `id` 2001 이후가 오늘 쪽 주문입니다.)\n\n'
     '`/tmp/archive.sh` 로 복사해 고치세요. 복사 결과는 **지난달 이전 주문이 빠짐없이 한 번씩** `orders_archive` 에 들어가야 하고, 작업이 도는 동안에도 **어느 주문이든 UPDATE 가 기다리지 않아야** 합니다. `SELECT SLEEP(3)` 은 지우지 않습니다.',
     'SELECT 는 보통 락을 걸지 않는다고 알고 있지만, `INSERT ... SELECT` 가 원본 표를 읽을 때는 REPEATABLE READ 에서 어떻게 될까요? 서버의 기본 격리 수준을 바꾸지 말고, 이 작업만 락을 덜 잡거나 짧게 잡는 방법을 생각해 보세요.',
     "cat > /tmp/archive.sh <<'EOF'\n#!/bin/bash\nmariadb lab -e \"SET SESSION TRANSACTION ISOLATION LEVEL READ COMMITTED;\nSTART TRANSACTION;\nINSERT INTO orders_archive SELECT * FROM orders WHERE created < '2026-11-01';\nSELECT SLEEP(3);\nCOMMIT;\" >/dev/null\nEOF\n"
     "bash /tmp/archive.sh &\nsleep 1\nmariadb lab -e \"SET SESSION innodb_lock_wait_timeout=1; UPDATE orders SET status='paid' WHERE id=2500\"\nwait\nmariadb lab -e 'SELECT COUNT(*) FROM orders_archive'\n\n"
     "# REPEATABLE READ 의 INSERT ... SELECT 는 읽는 모든 행에 공유 락을 걸고 커밋까지 쥔다(이 표는 created 에 인덱스가 없어 표 전체). 이 작업만 READ COMMITTED 로 돌리면 원본을 락 없이 읽는다(SET SESSION 이라 서버 설정은 그대로). 복사 문장을 COMMIT 한 뒤에 SLEEP 을 두어 락을 쥐는 시간을 줄이거나, id 구간으로 나눠 조금씩 복사해도 된다",
     lab(T4_SQL, [('archive.sh', ARCHIVE)]),
     [chk('복사가 도는 동안 주문 결제·환불이 기다리지 않는다', grader(T4_G1)),
      chk('후처리 시간을 지키면서 지난달 이전 주문이 빠짐없이 한 번씩 복사된다', grader(T4_G2))])

# ---------------------------------------------------------------- 6 번호 중복
ISSUE = """#!/bin/bash
# 청구서 번호를 발급해 저장한다. 사용법: issue.sh 고객이름
# 번호는 지금까지 가장 큰 번호 + 1 이다. sleep 1 은 앱의 처리 시간이다(지우지 않는다)
N=$(mariadb -N lab -e "SELECT COALESCE(MAX(no), 1000) + 1 FROM invoices")
sleep 1
mariadb lab -e "INSERT INTO invoices (no, customer) VALUES ($N, '$1')"
echo "$N"
"""
T6_SQL = ("CREATE TABLE invoices (no INT NOT NULL, customer VARCHAR(20) NOT NULL, issued_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP) ENGINE=InnoDB; "
          "INSERT INTO invoices (no, customer) VALUES (1001,'seed1'),(1002,'seed2'),(1003,'seed3'),(1004,'seed4'),(1005,'seed5');")
T6_G = r"""mariadb lab -e "DELETE FROM invoices WHERE customer LIKE 'job%'"
cd /tmp; rm -f /tmp/.g_rc*
( mariadb lab -e "LOCK TABLES invoices WRITE; SELECT SLEEP(2); UNLOCK TABLES" >/dev/null 2>&1 ) & g=$!
sleep 0.5
for i in 1 2 3 4 5 6; do ( su -s /bin/bash nobody -c "timeout 9 bash /tmp/issue.sh job$i" >/dev/null 2>&1; echo $? > /tmp/.g_rc$i ) & done
wait
[ "$(cat /tmp/.g_rc* | sort -u | tr -d '\n')" = 0 ] || { mariadb lab -e "DELETE FROM invoices WHERE customer LIKE 'job%'"; exit 1; }
s=$(date +%s); su -s /bin/bash nobody -c "timeout 9 bash /tmp/issue.sh job7" >/dev/null 2>&1; rc=$?; e=$(( $(date +%s) - s ))
R=$(mariadb -N lab -e "SELECT CONCAT(COUNT(*),',',COUNT(DISTINCT no),',',MIN(no) > 1005,',',MAX(no)-MIN(no)) FROM invoices WHERE customer LIKE 'job%'")
mariadb lab -e "DELETE FROM invoices WHERE customer LIKE 'job%'"
[ $rc = 0 ] && [ $e -ge 1 ] && [ "$R" = "7,7,1,6" ]
"""
b.nt('청구서 번호가 겹친다: 가장 큰 번호 + 1',
     '청구서 번호를 `/opt/lab/issue.sh 고객이름` 이 "지금 가장 큰 번호 + 1" 로 매깁니다(`cat` 으로 열어 보세요. `sleep 1` 은 앱의 처리 시간입니다). 그런데 요청 두 개가 동시에 들어오면 **같은 번호**가 두 장 발급되고, `invoices` 에는 이를 막는 제약도 없습니다. (재현: `bash /opt/lab/issue.sh a & bash /opt/lab/issue.sh b & wait` 한 뒤 표를 보세요. 만든 청구서는 **초기화** 버튼으로 지울 수 있습니다.)\n\n'
     '`/tmp/issue.sh 고객이름` 을 만들어, **동시에 여러 요청이 와도 번호가 모두 다르고 오류 없이**(종료 코드 0) 발급되게 하세요. 새 번호는 기존 번호(1005)보다 커야 하고, 이번에 발급한 번호들끼리는 **빈 번호 없이 이어져야** 합니다(청구서 번호입니다). 표 구조를 바꾸거나 새 표·객체를 만들어도 됩니다. `sleep 1` 은 지우지 않습니다. (채점은 학습자 스크립트를 DML 권한만 가진 계정으로 실행하고, 요청들이 같은 순간에 시작하게 맞춥니다.)',
     '"가장 큰 번호를 읽는 것"과 "저장하는 것" 사이에 다른 요청이 끼어드는 문제입니다. 여러 요청이 같은 번호를 보지 못하게 하려면 무엇을 한 줄로 세워야 할지 생각해 보세요. DDL 이 필요하면 터미널에서 직접 실행하면 됩니다.',
     "mariadb lab -e 'ALTER TABLE invoices ADD PRIMARY KEY (no), MODIFY no INT NOT NULL AUTO_INCREMENT'\n"
     "cat > /tmp/issue.sh <<'EOF'\n#!/bin/bash\nsleep 1\nmariadb -N lab -e \"INSERT INTO invoices (customer) VALUES ('$1'); SELECT LAST_INSERT_ID()\"\nEOF\n"
     "bash /tmp/issue.sh a & bash /tmp/issue.sh b & wait\nmariadb lab -e 'SELECT no, customer FROM invoices'\n\n"
     "# 번호를 DB 가 매기게(AUTO_INCREMENT. 키로 정의해야 해서 PRIMARY KEY 를 함께 건다. 기존 최댓값 다음부터 이어진다) 하면 동시에 와도 서버가 차례로 다른 번호를 준다. 번호 한 줄짜리 표를 UPDATE counters SET n = LAST_INSERT_ID(n + 1) 로 올리거나 CREATE SEQUENCE 와 NEXTVAL 을 써도 된다. 한 문장 INSERT ... SELECT MAX(no)+1 도 안전하지 않다(동시에 돌면 데드락이나 중복이 날 수 있다). 빈 번호 없이 이어져야 하는 법적 청구서 번호라면 번호 표 갱신을 INSERT 와 같은 트랜잭션에 넣는다(AUTO_INCREMENT·SEQUENCE 는 롤백되어도 번호가 건너뛴다)",
     lab(T6_SQL, [('issue.sh', ISSUE)]),
     [chk('동시에 6건, 이어서 1건을 발급해도 모두 성공하고 번호가 다르고 빈 번호가 없으며 처리 시간이 그대로다', grader(T6_G))])

# ---------------------------------------------------------------- 8 객관식·빈칸·순서
b.choice('지난밤의 데드락을 아침에 볼 수 있게 하려면', '새벽 3시에 데드락이 났는데, 아침에 `SHOW ENGINE INNODB STATUS` 를 열어 보니 그 뒤에 난 다른 데드락만 보입니다. 앞으로 **데드락이 날 때마다** 기록이 남게 하려면?', '엔진 상태 화면은 최근 하나만 보여 줍니다. 서버가 데드락 정보를 다른 곳에도 쓰게 하는 설정이 있는지 생각해 보세요.',
         ['`innodb_print_all_deadlocks` 를 ON 으로 하면 서버 에러 로그에 모두 쌓인다',
          '`innodb_lock_wait_timeout` 을 길게 잡으면 데드락 기록이 상태 화면에 계속 쌓인다',
          '격리 수준을 READ COMMITTED 로 바꾸면 모든 데드락이 에러 로그에 자동으로 남는다',
          '`innodb_deadlock_detect` 를 OFF 로 하면 감지가 늦어지는 대신 기록이 더 자세해진다'], 0,
         '`SHOW ENGINE INNODB STATUS` 의 LATEST DETECTED DEADLOCK 구역은 **가장 최근 하나**만 보관해서 새 데드락이 나면 덮입니다. `innodb_print_all_deadlocks` 를 ON 으로 하면 데드락이 날 때마다 에러 로그에 같은 내용이 쌓여 나중에 읽을 수 있습니다(에러 로그를 파일로 남기는 일반 서버에서 확인할 수 있습니다). 락 대기 시간(`innodb_lock_wait_timeout`)은 데드락과 무관한 대기 상한이고, 격리 수준은 기록 여부와 상관없습니다. `innodb_deadlock_detect` 를 끄면 데드락을 즉시 알아채지 못하고 락 대기 시간이 지나서야 한쪽이 실패하므로 오히려 나빠집니다.')
b.fill('동시에 와도 겹치지 않는 번호 받기', '청구서 번호를 시퀀스 `inv_seq` 에서 **새로 받아** 저장하는 문장입니다. 빈칸에 알맞은 함수를 고르세요. (이미 받은 번호를 다시 읽는 함수가 아닙니다.)', '시퀀스에서 값을 꺼낼 때마다 번호가 하나씩 늘어나게 하는 함수가 따로 있습니다.',
       "INSERT INTO invoices (no, customer) VALUES ({0}(inv_seq), 'kim');", ['NEXTVAL', 'LASTVAL', 'MAX', 'COUNT', 'LAST_INSERT_ID'], [0],
       '`NEXTVAL(시퀀스)` 는 호출할 때마다 서버가 다음 번호를 하나 만들어 주므로 동시에 불러도 서로 다른 번호를 받습니다. `LASTVAL` 은 이 세션이 마지막으로 받은 번호를 다시 읽을 뿐 새 번호를 만들지 않고, `MAX`·`COUNT` 는 집계 함수라 이 자리에 쓸 수 없습니다. `LAST_INSERT_ID` 는 AUTO_INCREMENT 용 함수라 시퀀스 이름을 받지 않습니다.')
b.order('데드락 사고를 분석해 고치는 순서', '서비스에서 데드락(ERROR 1213)이 났다는 보고를 받았습니다. 원인을 파악해 고치고 확인하는 일을 올바른 순서로 놓으세요. 각 단계는 앞 단계의 결과를 가지고 하는 일로 적혀 있고, 서버의 데드락 기록은 새 데드락이 나면 덮입니다.', '각 단계가 앞 단계에서 얻은 것을 쓰는지 살펴보세요.',
        ['정리한 표를 바탕으로 그 문장을 낸 코드 경로를 찾아 락을 잡는 순서를 비교한다', '읽은 기록에서 두 트랜잭션의 문장과 각자 쥔 락·기다린 락을 표로 정리한다', '배포 뒤 `Innodb_deadlocks` 값이 더 늘지 않는지 지켜본다',
         '앱 로그에서 ERROR 1213 이 난 요청과 시각을 확인한다', '비교로 드러난 순서 차이가 없어지도록 코드를 고쳐 배포한다', '확인한 시각 부근의 데드락 구역을 `SHOW ENGINE INNODB STATUS` 에서 읽는다'], [3, 5, 1, 0, 4, 2],
        '신고 -> 기록 읽기 -> 정리 -> 코드 경로 비교 -> 수정 -> 확인 순서입니다. 데드락 기록은 최근 하나만 남으므로 오류를 확인한 직후에 읽어야 하고, 기록 없이 코드를 먼저 고치면 추측이 됩니다. 원인은 대개 두 코드가 같은 행을 다른 순서로 잠그는 것이라 순서를 통일하는 것이 가장 확실하며, 고친 뒤에는 `Innodb_deadlocks` 상태 값이 더 늘지 않는지로 효과를 확인합니다. 모든 데드락을 에러 로그에 남기려면 `innodb_print_all_deadlocks` 를 켭니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# 출력이 길어서 데드락 구역만 잘라 본다
mariadb -e 'SHOW ENGINE INNODB STATUS\\G' | sed -n '/LATEST DETECTED DEADLOCK/,/^TRANSACTIONS/p'

''' + EX + '''# 맨 끝 'WE ROLL BACK TRANSACTION (2)' 의 번호가 희생된 쪽이다. 위로 올라가 '*** (2) TRANSACTION' 아래에서 셋을 읽는다
# 계정은 'thread id' 줄의 localhost 다음, 숫자는 그 아래 UPDATE 문, 표는 'WAITING FOR THIS LOCK' 아래의 of table 다음에 있다
echo batch > /tmp/deadlock.txt
echo orders >> /tmp/deadlock.txt
echo 780 >> /tmp/deadlock.txt

# 'CONFLICTING WITH' 아래의 표는 상대가 이미 쥔 락이라서 답이 아니다. 서버는 가장 최근 데드락 하나만 보관한다. 모두 남기려면 innodb_print_all_deadlocks 를 켠다''',
})

if __name__ == '__main__':
    preview(b)
