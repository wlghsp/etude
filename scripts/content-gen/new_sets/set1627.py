import sys, os, hashlib; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, put, REF
# 세트 1627: 락 실습 2 (SQL 튜닝 단원 177, 1617 뒤. 실습 비율 보강). docs/specs/spec_sql_tuning_category.md
# 데이터: 계좌 표 acct (id 1, 2, 잔액 1000) 하나. etude-linux-db(MariaDB 10.6.23)에서 확인(2026-12-17):
#  1 a: id 1 → SLEEP(1) → id 2, b(0.2초 늦게): id 2 → SLEEP(1) → id 1 → 언제나 교착. b 가 ERROR 1213 으로 롤백(Innodb_deadlocks +1),
#    LATEST DETECTED DEADLOCK 에서 b 는 id 1 행(hex 80000001), a 는 id 2 행을 기다렸다. 두 스레드 id 는 setup 이 REF 에 둔다
#    (10.6.23 에서 실제로 롤백된 것은 b 인데 기록 끝 줄은 'WE ROLL BACK TRANSACTION (2)'(a 의 번호)로 나왔다. 그래서 희생자 번호는 묻지 않는다)
#  2 b 가 id 1 → id 2 순서로 잠그게 고치면 어느 쪽이 먼저 시작해도 교착 없이 둘 다 커밋, 잔액 1010/990
#  3 FOR UPDATE 로 id 2 를 잡고 SLEEP 하는 세션 + 그 행을 기다리는 UPDATE(+5). INNODB_LOCK_WAITS 의 blocking_trx_id → INNODB_TRX 의 스레드 id,
#    막는 쪽을 KILL 하면 기다리던 UPDATE 가 이어져 1005. 1617(잠그는 행 수 줄이기)·1616(퀴즈)과 겹치지 않게 교착·대기 진단만 다룬다

BASE = ("DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop; "
        "CREATE TABLE acct (id INT PRIMARY KEY, owner VARCHAR(10) NOT NULL, bal INT NOT NULL) ENGINE=InnoDB; "
        "INSERT INTO acct VALUES (1, 'kim', 1000), (2, 'lee', 1000); ")
A_SQL = "START TRANSACTION;\nUPDATE acct SET bal = bal - 10 WHERE id = 1;\nDO SLEEP(1);\nUPDATE acct SET bal = bal + 10 WHERE id = 2;\nCOMMIT;\n"
B_SQL = "START TRANSACTION;\nUPDATE acct SET bal = bal - 20 WHERE id = 2;\nDO SLEEP(1);\nUPDATE acct SET bal = bal + 20 WHERE id = 1;\nCOMMIT;\n"
B_REF = "SELECT CONNECTION_ID() INTO @c;\n" + B_SQL
DEADLOCKS = "mariadb -N -e \"SHOW GLOBAL STATUS LIKE 'Innodb_deadlocks'\" | cut -f2"

# 1: setup 이 교착을 한 번 일으키고, 롤백된 b 의 스레드 id 를 REF 에 둔다
REF1 = (put(f'{REF}/a.sql', "SELECT CONCAT('tid ', CONNECTION_ID());\n" + A_SQL) + '; ' + put(f'{REF}/b.sql', "SELECT CONCAT('tid ', CONNECTION_ID());\n" + B_SQL) + '; '
        f"(mariadb -N shop < {REF}/a.sql > {REF}/a.out 2>&1) & p1=$!; (sleep 0.2; mariadb -N shop < {REF}/b.sql > {REF}/b.out 2>&1) & p2=$!; wait $p1 $p2; "
        f"sed -n 's/^tid //p' {REF}/a.out > {REF}/q1a; sed -n 's/^tid //p' {REF}/b.out > {REF}/q1b; rm -f {REF}/a.sql {REF}/b.sql")


def pair(ref, waited):
    """/tmp/deadlock.txt 에서 ref 의 스레드 id 줄이 하나이고 기다린 행이 waited 인지."""
    return (f"t=\"$(cat {ref})\"; [ -n \"$t\" ] && awk -v t=\"$t\" '$1==t {{n++; x=$2}} END {{exit !(n==1 && x+0=={waited})}}' /tmp/deadlock.txt 2>/dev/null")


def kv(path, key, expect_shell):
    return (f"v=\"$({expect_shell})\"; [ -n \"$v\" ] && awk -v k='{key}' -v v=\"$v\" '$1==k {{n++; x=$2}} END {{exit !(n==1 && x\"\"==v\"\")}}' {path} 2>/dev/null")


# 2: 두 순서로 동시에 돌려 교착이 없고 둘 다 커밋되는지. 채점 앞뒤로 잔액을 1000 으로 되돌린다(상태를 남기지 않는다)
def run_pair(first, second):
    return (f"(mariadb shop < /root/tune/{first}.sql >/dev/null 2>&1; echo $? > /tmp/.r_{first}) & "
            f"p1=$!; (sleep 0.2; mariadb shop < /root/tune/{second}.sql >/dev/null 2>&1; echo $? > /tmp/.r_{second}) & p2=$!; wait $p1 $p2")


RESET = "mariadb shop -e 'UPDATE acct SET bal = 1000'"
BALS = "[ \"$(mariadb -N shop -e 'SELECT GROUP_CONCAT(bal ORDER BY id) FROM acct')\" = '1010,990' ]"
OK_PAIR = "[ \"$(cat /tmp/.r_a)$(cat /tmp/.r_b)\" = 00 ]"
NO_DEADLOCK = (f"{RESET}; d0=\"$({DEADLOCKS})\"; {run_pair('a', 'b')}; {OK_PAIR} && {BALS} && "
               f"{{ {RESET}; {run_pair('b', 'a')}; {OK_PAIR} && {BALS}; }} && [ \"$({DEADLOCKS})\" = \"$d0\" ]; r=$?; {RESET}; exit $r")
B_SHAPE = ("f=/root/tune/b.sql; [ \"$(grep -ciE '^[[:space:]]*START TRANSACTION' $f)\" = 1 ] && [ \"$(grep -ciE '^[[:space:]]*COMMIT' $f)\" = 1 ] "
           "&& [ \"$(grep -ciE '^[[:space:]]*UPDATE acct' $f)\" = 2 ]")
A_SAME = f"[ \"$(md5sum < /root/tune/a.sql | cut -c1-32)\" = {hashlib.md5(A_SQL.encode()).hexdigest()} ]"

# 3: 막는 세션과 기다리는 세션을 띄운다
HOLD = "START TRANSACTION;\nSELECT * FROM acct WHERE id = 2 FOR UPDATE;\nDO SLEEP(3600);\nCOMMIT;\n"
WAIT = "SET SESSION innodb_lock_wait_timeout = 3600;\nUPDATE acct SET bal = bal + 5 WHERE id = 2;\n"
REF3 = (put(f'{REF}/hold.sql', HOLD) + '; ' + put(f'{REF}/wait.sql', WAIT) + '; '
        f"setsid sh -c 'mariadb shop < {REF}/hold.sql' </dev/null >/dev/null 2>&1 & sleep 1; "
        f"setsid sh -c 'mariadb shop < {REF}/wait.sql' </dev/null >/dev/null 2>&1 & "
        "for i in 1 2 3 4 5 6 7 8 9 10; do sleep 1; "
        f"mariadb -N -e \"SELECT trx_mysql_thread_id FROM information_schema.INNODB_TRX WHERE trx_query LIKE 'DO SLEEP%'\" > {REF}/q3bid; "
        f"[ -s {REF}/q3bid ] && [ \"$(mariadb -N -e 'SELECT COUNT(*) FROM information_schema.INNODB_LOCK_WAITS')\" = 1 ] && break; done")

b = SetBuilder(1627, '락 실습 2: 교착 기록 읽기, 잠그는 순서 맞춰 교착 없애기, 막고 있는 세션 찾아 끊기',
               '계좌 이체 두 개가 서로를 기다리다 교착에 빠지는 장면을 InnoDB 상태 출력에서 읽고, 잠그는 순서를 맞춰 다시는 교착이 나지 않게 고칩니다. '
               '마지막으로 행 하나를 잡은 채 잠든 세션 때문에 UPDATE 가 멈춘 상황에서, 누가 누구를 막는지 찾아 막는 쪽만 끊습니다.',
               'linux-db', 'SQL 튜닝', 177, 30, '🔐',
               [{"title": "InnoDB 교착", "url": "https://mariadb.com/kb/en/innodb-lock-modes/"},
                {"title": "SHOW ENGINE INNODB STATUS", "url": "https://mariadb.com/kb/en/show-engine-innodb-status/"},
                {"title": "INNODB_LOCK_WAITS", "url": "https://mariadb.com/kb/en/information-schema-innodb_lock_waits-table/"}], 1627)
b.use_case = '"Deadlock found" 오류나 멈춘 UPDATE 신고를 받고, 원인 세션과 잠금 순서를 찾아 고칠 때'

b.nt('교착 기록 읽기',
     '방금 이 서버에서 계좌 이체 두 개(`acct` 표의 id 1, 2 를 서로 반대 순서로 바꾸는 트랜잭션)가 동시에 돌다 교착에 빠졌고, 한쪽이 `ERROR 1213 Deadlock found` 로 롤백됐습니다.\n\n'
     'InnoDB 가 남긴 마지막 교착 기록을 읽고, 기록에 나온 **두 트랜잭션마다** 한 줄씩 `/tmp/deadlock.txt` 에 적으세요.\n\n'
     '- 형식: `스레드번호 기다리던행id` (예: `12 7`)\n- 스레드번호는 MariaDB 스레드 id, 기다리던 행 id 는 그 트랜잭션이 락을 기다리던 `acct` 행의 id 값입니다.',
     '`SHOW ENGINE INNODB STATUS\\G` 의 `LATEST DETECTED DEADLOCK` 부분에 트랜잭션 (1), (2) 가 나옵니다. 각 트랜잭션의 `MariaDB thread id`, 실행 중이던 문장, `WAITING FOR THIS LOCK TO BE GRANTED` 아래 레코드의 첫 필드를 보세요. hex 80000001 은 INT 1 입니다(부호 비트를 뒤집어 저장). 실행 중이던 UPDATE 의 WHERE 와도 맞춰 보세요.',
     "mariadb -e \"SHOW ENGINE INNODB STATUS\\G\" | sed -n '/LATEST DETECTED DEADLOCK/,/WE ROLL BACK/p'\n"
     "mariadb -e \"SHOW ENGINE INNODB STATUS\\G\" | sed -n '/LATEST DETECTED DEADLOCK/,/WE ROLL BACK/p' \\\n"
     "  | awk '/MariaDB thread id/ {t=$4; sub(\",\", \"\", t)} /WAITING FOR THIS LOCK/ {w=1} w && /^ 0: len 4; hex/ {h=$5; sub(\";\", \"\", h); print t, h; w=0}' \\\n"
     "  | while read t h; do echo \"$t $(( 0x$h - 0x80000000 ))\"; done > /tmp/deadlock.txt\ncat /tmp/deadlock.txt   # 한 스레드는 1, 다른 스레드는 2\n"
     "# 'UPDATE ... WHERE id = 1' 을 실행하던 쪽이 id 1 행을, 'WHERE id = 2' 쪽이 id 2 행을 기다렸다: 서로 상대가 잡은 행을 기다리는 원",
     SETUP(BASE, REF1),
     [chk('/tmp/deadlock.txt 에 두 줄이 있다', "[ \"$(grep -c . /tmp/deadlock.txt 2>/dev/null)\" = 2 ]"),
      chk('id 2 행으로 이체를 시작한 트랜잭션은 id 1 행을 기다렸다', pair(f"{REF}/q1b", 1)),
      chk('id 1 행으로 이체를 시작한 트랜잭션은 id 2 행을 기다렸다', pair(f"{REF}/q1a", 2))])

b.nt('잠그는 순서 맞추기',
     '`~/tune/a.sql` 과 `~/tune/b.sql` 은 같은 두 계좌 사이의 이체입니다(a: 1 → 2 로 10, b: 2 → 1 로 20). 둘이 동시에 돌면 교착이 납니다.\n\n'
     '```sql\n-- a.sql\n' + A_SQL + '-- b.sql\n' + B_SQL + '```\n\n'
     '**`b.sql` 만 고쳐서**, 두 파일을 어느 쪽이 먼저 시작하든 동시에 돌려도 교착 없이 둘 다 커밋되게 하세요. 이체 금액과 결과(id 1 은 +10, id 2 는 -10)는 같아야 하고, 한 트랜잭션(`START TRANSACTION` ~ `COMMIT`) 안에 UPDATE 두 개라는 모양도 그대로 둡니다. `a.sql` 은 바꾸지 않습니다.',
     '교착은 두 트랜잭션이 같은 자원들을 서로 다른 순서로 잡을 때 생깁니다. 모든 트랜잭션이 같은 순서(예: id 가 작은 행부터)로 잡으면, 늦게 온 쪽은 첫 행에서 기다렸다가 이어서 진행합니다.',
     "cd ~/tune\nmariadb shop -e 'UPDATE acct SET bal = 1000'\n(mariadb shop < a.sql) & (sleep 0.2; mariadb shop < b.sql) & wait   # ERROR 1213\n"
     "cat > b.sql <<'EOF'\nSTART TRANSACTION;\nUPDATE acct SET bal = bal + 20 WHERE id = 1;\nDO SLEEP(1);\nUPDATE acct SET bal = bal - 20 WHERE id = 2;\nCOMMIT;\nEOF\n"
     "mariadb shop -e 'UPDATE acct SET bal = 1000'\n(mariadb shop < a.sql) & (sleep 0.2; mariadb shop < b.sql) & wait\nmariadb shop -e 'SELECT * FROM acct'   # 1010, 990\n"
     "# 실무에서는 바꿀 행의 id 를 정렬해 그 순서로 UPDATE 하거나, 처음에 SELECT ... ORDER BY id FOR UPDATE 로 함께 잡는다",
     SETUP(BASE) + '; ' + put('/root/tune/a.sql', A_SQL) + '; ' + put('/root/tune/b.sql', B_SQL),
     [chk('a.sql 은 그대로다', A_SAME),
      chk('b.sql 이 한 트랜잭션 안의 UPDATE 두 개다', B_SHAPE),
      chk('어느 쪽이 먼저 시작해도 교착 없이 둘 다 커밋되고 잔액이 1010 / 990 이 된다', NO_DEADLOCK)])

b.nt('멈춘 UPDATE: 누가 막고 있나',
     '`acct` 의 id 2 를 바꾸는 UPDATE 하나가 몇 분째 끝나지 않는다는 신고가 왔습니다. 어떤 세션이 id 2 행을 잡은 채 커밋하지 않고 있습니다.\n\n'
     '1. 기다리는 트랜잭션과 **막고 있는 트랜잭션**을 찾고, 막는 쪽의 스레드 id 를 `/tmp/blocker.txt` 에 `blocker 스레드번호` 로 적습니다.\n'
     '2. **막는 세션만** 끊어서, 기다리던 UPDATE(id 2 에 +5)가 이어서 끝나게 합니다. 기다리던 세션은 끊지 마세요.',
     '`information_schema.INNODB_LOCK_WAITS` 는 (기다리는 trx_id, 막는 trx_id) 짝을 보여 줍니다. trx_id 를 `INNODB_TRX` 와 이으면 스레드 id(trx_mysql_thread_id)와 지금 실행 중인 문장이 나옵니다. 막는 쪽은 아무 문장도 실행하지 않거나 엉뚱한 일을 하고 있을 수 있습니다.',
     "mariadb -e \"SELECT r.trx_mysql_thread_id AS waiting, r.trx_query, b.trx_mysql_thread_id AS blocking, b.trx_query, b.trx_started\n"
     "  FROM information_schema.INNODB_LOCK_WAITS w\n  JOIN information_schema.INNODB_TRX r ON r.trx_id = w.requesting_trx_id\n"
     "  JOIN information_schema.INNODB_TRX b ON b.trx_id = w.blocking_trx_id\"\n"
     "bid=$(mariadb -N -e \"SELECT b.trx_mysql_thread_id FROM information_schema.INNODB_LOCK_WAITS w JOIN information_schema.INNODB_TRX b ON b.trx_id = w.blocking_trx_id\")\n"
     "echo \"blocker $bid\" > /tmp/blocker.txt\nmariadb -e \"KILL $bid\"\nsleep 1\nmariadb shop -e 'SELECT * FROM acct'   # id 2 가 1005",
     SETUP(BASE, REF3),
     [chk('blocker 가 막고 있던 세션의 스레드다', kv('/tmp/blocker.txt', 'blocker', f"cat {REF}/q3bid")),
      chk('막던 세션이 끊겼다', f"i=\"$(cat {REF}/q3bid)\"; [ -n \"$i\" ] && [ \"$(mariadb -N -e \"SELECT COUNT(*) FROM information_schema.PROCESSLIST WHERE id = $i\")\" = 0 ]"),
      chk('기다리던 UPDATE 가 끝나 id 2 의 잔액이 1005 다', "[ \"$(mariadb -N shop -e 'SELECT bal FROM acct WHERE id = 2')\" = 1005 ]")])

b.choice('교착이 나면 InnoDB 는',
         '문제 1 처럼 두 트랜잭션이 서로를 기다리면 InnoDB 는 어떻게 하나요?',
         '기다림이 원을 이루면 아무리 기다려도 풀리지 않습니다. innodb_lock_wait_timeout(기본 50초)까지 기다릴 필요가 없습니다.',
         ['곧바로 교착을 알아채고 한쪽 트랜잭션 전체를 롤백해 다른 쪽을 진행시킨다',
          '두 트랜잭션 모두 lock wait timeout 까지 기다린 뒤 둘 다 실패한다',
          '나중에 들어온 문장 하나만 취소하고, 그 트랜잭션의 앞선 변경은 남겨 둔다',
          '먼저 시작한 트랜잭션을 언제나 희생자로 골라 롤백한다'],
         0,
         'InnoDB 는 락을 기다리기 시작할 때 대기 그래프를 확인해 원(교착)이 생기면 바로 한 트랜잭션을 희생자로 골라 **트랜잭션 전체**를 롤백합니다(ERROR 1213). 대개 바꾼 행이 적어 되돌리기 싼 쪽을 고릅니다. '
         '애플리케이션은 1213 을 받으면 트랜잭션을 처음부터 다시 실행해야 합니다. 50초를 기다리는 것은 교착이 아닌 단순 대기(ERROR 1205)이고, 1205 는 기본으로 그 문장만 취소합니다. Oracle 은 교착을 알아채면 문장 하나만 되돌리고(ORA-00060) 트랜잭션 처리는 애플리케이션에 맡기는 점이 다릅니다.')

b.fill('막는 세션 찾기',
       '기다리는 트랜잭션과 막는 트랜잭션의 스레드 id 를 함께 봅니다. 빈칸을 채우세요.',
       '대기 짝을 보여 주는 표와, 트랜잭션마다 스레드 id 를 가진 표입니다.',
       "SELECT r.trx_mysql_thread_id AS waiting, b.trx_mysql_thread_id AS blocking\n  FROM information_schema.{0} w\n  JOIN information_schema.{1} r ON r.trx_id = w.requesting_trx_id\n  JOIN information_schema.{1} b ON b.trx_id = w.blocking_trx_id;",
       ['INNODB_LOCK_WAITS', 'INNODB_TRX', 'PROCESSLIST', 'INNODB_LOCKS', 'INNODB_METRICS', 'TABLES'], [0, 1],
       '`INNODB_LOCK_WAITS` 는 requesting_trx_id(기다리는 쪽)와 blocking_trx_id(막는 쪽)의 짝을, `INNODB_TRX` 는 열린 트랜잭션마다 trx_id·trx_mysql_thread_id·trx_query·trx_started 를 보여 줍니다. '
       '막는 쪽의 trx_query 가 NULL 이면 문장은 끝났는데 커밋하지 않은 채 놀고 있는 세션입니다(애플리케이션 버그가 흔한 원인). `KILL 스레드` 로 끊으면 그 트랜잭션이 롤백되며 락이 풀립니다. Oracle 에서는 V$SESSION 의 BLOCKING_SESSION 열로 같은 짝을 봅니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# 마지막 교착 기록은 LATEST DETECTED DEADLOCK 이라는 제목 아래에 있다
mariadb -e "SHOW ENGINE INNODB STATUS\\G" | grep -A60 'LATEST DETECTED DEADLOCK'

# (1) TRANSACTION 과 (2) TRANSACTION 에서 두 가지를 찾는다
# - 'MariaDB thread id' 뒤의 숫자가 스레드번호다
# - 'WAITING FOR THIS LOCK' 아래에 처음 나오는 ' 0: len 4; hex 8000000N' 의 N 이 기다리던 행의 id 다
printf '6 1\\n5 2\\n' > /tmp/deadlock.txt

# 'UPDATE ... WHERE id = 1' 을 실행하던 쪽이 id 1 행을, 'WHERE id = 2' 쪽이 id 2 행을 기다렸다. 서로 상대가 잡은 행을 기다린 것이다''',
    2: '''mariadb shop -e 'UPDATE acct SET bal = 1000'
(mariadb shop < ~/tune/a.sql) & (sleep 0.2; mariadb shop < ~/tune/b.sql) & wait   # ERROR 1213

# b 도 a 처럼 id 1 을 먼저, id 2 를 나중에 바꾸게 순서를 맞춘다. 금액은 그대로 둔다
```edit /root/tune/b.sql
 START TRANSACTION;
+UPDATE acct SET bal = bal + 20 WHERE id = 1;
+DO SLEEP(1);
 UPDATE acct SET bal = bal - 20 WHERE id = 2;
-DO SLEEP(1);
-UPDATE acct SET bal = bal + 20 WHERE id = 1;
 COMMIT;
```

mariadb shop -e 'UPDATE acct SET bal = 1000'
(mariadb shop < ~/tune/a.sql) & (sleep 0.2; mariadb shop < ~/tune/b.sql) & wait
mariadb shop -e 'SELECT * FROM acct'   # 1010, 990

# 실무에서는 바꿀 행의 id 를 정렬해 그 순서로 UPDATE 하거나, 처음에 SELECT ... ORDER BY id FOR UPDATE 로 함께 잡는다''',
    3: EX + '''# INNODB_LOCK_WAITS 의 두 트랜잭션 번호를 INNODB_TRX 와 이어 스레드 번호로 바꿔 본다
mariadb -e "SELECT r.trx_mysql_thread_id AS waiting, r.trx_query, b.trx_mysql_thread_id AS blocking, b.trx_started
  FROM information_schema.INNODB_LOCK_WAITS w
  JOIN information_schema.INNODB_TRX r ON r.trx_id = w.requesting_trx_id
  JOIN information_schema.INNODB_TRX b ON b.trx_id = w.blocking_trx_id"

# blocking 칸의 번호를 적고, 그 세션만 끊는다
echo 'blocker 5' > /tmp/blocker.txt
mariadb -e "KILL 5"

# 기다리던 UPDATE 가 끝나 id 2 가 1005 가 된다
mariadb shop -e "SELECT * FROM acct"''',
})

if __name__ == '__main__':
    preview(b)
