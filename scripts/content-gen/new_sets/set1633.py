import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, REF, put, locks_below, data_same
# 세트 1633: 락 실습 3 (SQL 튜닝 단원 177, 1627 뒤. 실습 비율 보강 두 번째 바퀴). docs/specs/spec_sql_tuning_category.md
# etude-linux-db(MariaDB 10.6.23), sqlt_lab.SHOP 에서 잰 값(2026-12-17):
#  1 REPEATABLE READ 에서 INSERT INTO daily SELECT ... FROM orders WHERE created_at >= '2026-12-19' GROUP BY ... → orders 를 다 훑으며 읽은 행마다 S 락,
#    trx_rows_locked 501490 / created_at 인덱스를 더하면 range 1430행, 2862. 한도 5000 (READ COMMITTED 로 돌리면 0 — 해설)
#  2 고객 777 의 주문을 SELECT ... FROM orders WHERE cust_id = 777 FOR UPDATE 로 잡으면 다른 세션의 cust_id 777 새 주문 INSERT 가 기다린다(넥스트 키 락의 틈)
#    / 부모 행 SELECT ... FROM customers WHERE id = 777 FOR UPDATE 로 잡으면 INSERT 는 지나가고, 같은 잠금을 잡으려는 두 번째 작업은 여전히 기다린다
#  3 "없으면 넣기": START TRANSACTION; SELECT ... FOR UPDATE(없는 키); SLEEP 0.5; INSERT; COMMIT 를 0.1초 차이로 둘 → 교착 1번(틈 락끼리는 함께 잡히고, 서로의 INSERT 를 막는다)
#    / INSERT ... ON DUPLICATE KEY UPDATE 한 문장 → 교착 0, 두 쌍 돌린 뒤 hits 4

INNODB = ("[ \"$(mariadb -N -e \"SELECT GROUP_CONCAT(table_name, ':', engine ORDER BY table_name) FROM information_schema.tables "
          "WHERE table_schema='shop' AND table_name IN ('daily', 'orders')\")\" = 'daily:InnoDB,orders:InnoDB' ]")
DEADLOCKS = "mariadb -N -e \"SHOW GLOBAL STATUS LIKE 'Innodb_deadlocks'\" | cut -f2"
I1 = ("INSERT INTO daily SELECT DATE(created_at), status, COUNT(*), SUM(amount) FROM orders "
      "WHERE created_at >= '2026-12-19' GROUP BY DATE(created_at), status")
BASE1 = SHOP + "CREATE TABLE daily (d DATE NOT NULL, status CHAR(1) NOT NULL, cnt INT NOT NULL, total BIGINT NOT NULL, PRIMARY KEY (d, status)) ENGINE=InnoDB; " + ANALYZED('orders')
BASE2 = SHOP + "CREATE INDEX ix_cust ON orders (cust_id); " + ANALYZED('orders', 'customers')
BASE3 = SHOP + ("CREATE TABLE counters (day DATE PRIMARY KEY, hits INT NOT NULL) ENGINE=InnoDB; "
                "INSERT INTO counters VALUES ('2026-12-01', 1), ('2026-12-10', 1); ")
LOCK_SQL = "SELECT id FROM orders WHERE cust_id = 777 FOR UPDATE;\n"
HIT_SQL = ("START TRANSACTION;\n-- 오늘 줄이 있는지 보고, 있으면 잠근다\nSELECT hits FROM counters WHERE day = '2026-12-05' FOR UPDATE;\n"
           "-- (앱이 결과를 보고 판단하는 시간)\nDO SLEEP(0.5);\n-- 없었으니 넣는다\nINSERT INTO counters (day, hits) VALUES ('2026-12-05', 1);\nCOMMIT;\n")

# 2: 학습자 잠금 문장을 3초 잡아 두고, 그동안 (가) 777 새 주문 INSERT 가 1초 안에 되는지 (나) 같은 잠금을 두 번째로 잡으려 하면 1초 안에 못 잡는지
LOCK_BODY = "$(grep -v '^[[:space:]]*--' /root/tune/lock.sql | tr '\\n' ' ' | sed 's/[[:space:]]*;[[:space:]]*$//')"
LOCK_SHAPE = ("f=/root/tune/lock.sql; b=\"" + LOCK_BODY + "\"; [ -n \"$b\" ] && case \"$b\" in *';'*) exit 1;; esac && "
              "printf '%s' \"$b\" | grep -qiE '^[[:space:]]*select[[:space:]]' && printf '%s' \"$b\" | grep -qiE 'for[[:space:]]+update' && printf '%s' \"$b\" | grep -q 777")
LOCK_RUNS = "printf 'START TRANSACTION; %s; ROLLBACK;' \"" + LOCK_BODY + "\" | mariadb shop >/dev/null 2>&1"
HOLD = ("(printf 'START TRANSACTION; %s; DO SLEEP(3); ROLLBACK;' \"" + LOCK_BODY + "\" | mariadb shop >/dev/null 2>&1) & p=$!; sleep 0.5; ")
INS = ("mariadb shop -e \"SET SESSION innodb_lock_wait_timeout = 1; START TRANSACTION; "
       "INSERT INTO orders (cust_id, status, amount, created_at, memo) VALUES (777, 'A', 1, '2026-12-20 10:00:00', 'new'); ROLLBACK\" >/dev/null 2>&1")
SECOND = "printf 'SET SESSION innodb_lock_wait_timeout = 1; START TRANSACTION; %s; ROLLBACK;' \"" + LOCK_BODY + "\" | mariadb shop 2>&1 | grep -q 'ERROR 1205'"
# HOLD 는 "( ... ) & p=$!" 로 시작하므로 반드시 { } 안에 둔다(앞의 && 목록까지 함께 백그라운드로 가지 않게)
INSERT_PASSES = LOCK_SHAPE + " && { " + HOLD + INS + "; r=$?; wait $p; [ $r -eq 0 ]; }"
SECOND_WAITS = LOCK_SHAPE + " && " + LOCK_RUNS + " && { " + HOLD + SECOND + "; r=$?; wait $p; [ $r -eq 0 ]; }"

# 3: 두 세션을 0.1초 차이로 두 번 돌린다. 앞뒤로 2026-12-05 줄을 지워 상태를 남기지 않는다
RESET3 = "mariadb shop -e \"DELETE FROM counters WHERE day = '2026-12-05'\""
RUN_PAIR = ("{ (mariadb shop < /root/tune/hit.sql >/dev/null 2>&1; echo $? > /tmp/.r_1) & p1=$!; "
            "(sleep 0.1; mariadb shop < /root/tune/hit.sql >/dev/null 2>&1; echo $? > /tmp/.r_2) & p2=$!; wait $p1 $p2; "
            "[ \"$(cat /tmp/.r_1)$(cat /tmp/.r_2)\" = 00 ]; }")
HITS = "[ \"$(mariadb -N shop -e 'SELECT GROUP_CONCAT(CONCAT(day, \"=\", hits) ORDER BY day) FROM counters')\" = '2026-12-01=1,2026-12-05=4,2026-12-10=1' ]"
NO_DEADLOCK = (f"{RESET3}; d0=\"$({DEADLOCKS})\"; {{ {RUN_PAIR} && {RUN_PAIR} && {HITS} && [ \"$({DEADLOCKS})\" = \"$d0\" ]; }}; r=$?; {RESET3}; exit $r")
HIT_ONE = ("[ -s /root/tune/hit.sql ] && grep -qiE 'counters' /root/tune/hit.sql && ! grep -qiE '(lock|unlock)[[:space:]]+tables?|get_lock' /root/tune/hit.sql")

b = SetBuilder(1633, '락 실습 3: 집계 적재가 원본을 잠그는 범위, 자식 행 대신 부모 행 잠그기, "없으면 넣기" 교착 없애기',
               '읽기만 하는 줄 알았던 INSERT ... SELECT 가 원본 표의 행을 잠그는 범위를 재서 줄이고, 고객의 주문을 잠갔더니 그 고객의 새 주문까지 막히는 틈 락을 부모 행 잠금으로 피하고, '
               '"있는지 보고 없으면 넣기" 를 동시에 돌리면 생기는 교착을 한 문장으로 없앱니다.',
               'linux-db', 'SQL 튜닝', 177, 40, '🔐',
               [{"title": "InnoDB 락 모드 (틈 락·넥스트 키 락)", "url": "https://mariadb.com/kb/en/innodb-lock-modes/"},
                {"title": "INSERT ... ON DUPLICATE KEY UPDATE", "url": "https://mariadb.com/kb/en/insert-on-duplicate-key-update/"},
                {"title": "information_schema.INNODB_TRX", "url": "https://mariadb.com/kb/en/information-schema-innodb_trx-table/"}], 1633)
b.use_case = '배치·작업 큐·카운터처럼 여러 세션이 같은 표를 쓰는 곳에서 기다림이나 교착이 잦을 때'

b.nt('집계 적재가 잠그는 원본 행',
     '매일 밤 배치가 `shop.orders` 에서 최근 이틀 주문을 날짜·상태별로 집계해 `shop.daily` 에 넣습니다. 배치가 도는 동안 주문 수정이 줄줄이 기다린다는 신고가 들어왔습니다.\n\n'
     f'```sql\n{I1};\n```\n\n'
     '기본 격리 수준(REPEATABLE READ)에서 이 문장을 트랜잭션 안에서 실행하고 `information_schema.INNODB_TRX` 의 `trx_rows_locked` 를 보세요. 원본을 읽기만 하는데도 행을 잠급니다.\n\n'
     '**문장은 그대로 두고** 인덱스를 만들어, 이 문장이 잠그는 행이 **5천 미만**이 되게 하세요. 데이터는 바꾸지 않습니다.',
     'REPEATABLE READ 에서 INSERT ... SELECT 는 읽은 원본 행마다 공유(S) 락을 겁니다. 잠그는 범위는 접근 경로가 정합니다. 지금은 조건에 맞는 1천여 행을 찾으려고 무엇을 읽나요?',
     "cd ~/tune\nmariadb shop -e \"START TRANSACTION; " + I1 + "; DO SLEEP(0.3); SELECT trx_rows_locked FROM information_schema.INNODB_TRX WHERE trx_mysql_thread_id = CONNECTION_ID(); ROLLBACK\"   # 50만여\n"
     "mariadb shop -e \"CREATE INDEX ix_created ON orders (created_at)\"\n"
     "mariadb shop -e \"START TRANSACTION; " + I1 + "; DO SLEEP(0.3); SELECT trx_rows_locked FROM information_schema.INNODB_TRX WHERE trx_mysql_thread_id = CONNECTION_ID(); ROLLBACK\"   # 3천 미만\n"
     "# (INNODB_TRX 는 0.1초마다 새로 채워져 잠깐 기다린 뒤 읽는다)\n# 배치 세션을 READ COMMITTED 로 돌리면 원본에 락을 걸지 않는다(대신 읽는 동안 바뀐 값이 섞일 수 있다)",
     SETUP(BASE1),
     [chk('데이터는 그대로다', data_same()),
      chk('orders·daily 는 InnoDB 그대로다', INNODB),
      chk('집계 적재 문장이 잠그는 행이 5천 미만이다', locks_below(I1, 5000))])

b.nt('고객의 주문을 잠갔더니 새 주문이 막힌다',
     '정산 작업은 한 고객의 정산이 겹치지 않게 `~/tune/lock.sql` 의 문장으로 잠금을 잡고 시작합니다.\n\n'
     f'```sql\n{LOCK_SQL}```\n\n'
     '그런데 정산이 도는 동안 그 고객이 새로 주문하면 INSERT 가 기다립니다. `orders` 에는 `ix_cust (cust_id)` 가 있습니다.\n\n'
     '`~/tune/lock.sql` 을 고객 777번의 정산 잠금을 잡는 **FOR UPDATE 문장 하나**로 고쳐서, (1) 이 잠금을 잡고 있는 동안 고객 777번의 새 주문 INSERT 는 기다리지 않고, (2) 같은 잠금을 잡으려는 두 번째 정산 작업은 여전히 기다리게 하세요. 표와 인덱스는 바꾸지 않습니다.',
     'REPEATABLE READ 에서 보조 인덱스로 찾은 범위를 잠그면, 찾은 행뿐 아니라 그 다음 값까지의 틈도 잠깁니다(넥스트 키 락). 새 주문은 cust_id 777 의 맨 끝, 바로 그 틈으로 들어가야 합니다. '
     '정산이 겹치지 않게만 하면 되니, 주문들 대신 하나뿐인 다른 행을 잠가도 됩니다.',
     "cd ~/tune\n# 정산 잠금을 3초 잡아 두고, 그사이 새 주문을 넣어 본다(롤백)\n"
     "mariadb shop -e \"START TRANSACTION; $(cat lock.sql) DO SLEEP(3); ROLLBACK\" & sleep 0.5\n"
     "mariadb shop -e \"SET innodb_lock_wait_timeout=1; START TRANSACTION; INSERT INTO orders (cust_id, status, amount, created_at, memo) VALUES (777, 'A', 1, NOW(), 'x'); ROLLBACK\"   # ERROR 1205\nwait\n"
     "cat > lock.sql <<'EOF'\nSELECT id FROM customers WHERE id = 777 FOR UPDATE;\nEOF\n"
     "# 고객 행 하나만 잠그면 orders 의 틈은 그대로 열려 있어 새 주문이 들어가고, 같은 고객을 정산하려는 다른 작업은 이 행에서 기다린다",
     SETUP(BASE2) + '; ' + put('/root/tune/lock.sql', LOCK_SQL),
     [chk('lock.sql 이 고객 777 을 FOR UPDATE 로 잠그는 SELECT 한 문장이다', LOCK_SHAPE),
      chk('데이터는 그대로다', data_same()),
      chk('잠금을 잡고 있는 동안 고객 777 의 새 주문 INSERT 가 기다리지 않는다', INSERT_PASSES),
      chk('같은 잠금을 잡으려는 두 번째 작업은 기다린다', SECOND_WAITS)])

b.nt('"없으면 넣기" 의 교착',
     '방문 카운터 `shop.counters (day PRIMARY KEY, hits)` 에 그날 첫 방문을 넣는 `~/tune/hit.sql` 입니다. 두 요청이 거의 동시에 오면 한쪽이 `ERROR 1213 Deadlock` 으로 실패합니다.\n\n'
     f'```sql\n{HIT_SQL}```\n\n'
     '`~/tune/hit.sql` 을 고쳐서, 두 세션이 0.1초 차이로 동시에 돌아도 교착 없이 둘 다 성공하게 하세요. 줄이 없으면 1로 넣고, 있으면 1 늘려야 합니다(같은 날 네 번 돌면 4). 다른 날의 줄은 건드리지 않습니다. 표 잠금(LOCK TABLES)·이름 잠금(GET_LOCK)은 쓰지 않습니다.',
     '없는 키를 FOR UPDATE 로 찾으면 그 키가 들어갈 틈이 잠기는데, 틈 락은 두 세션이 함께 잡을 수 있습니다. 그 뒤 둘 다 INSERT 하려 하면 서로의 틈 락에 막힙니다. '
     '"있는지 보고" 와 "넣기" 를 두 문장으로 나누지 말고, 키가 겹치면 어떻게 할지까지 한 문장에 담아 보세요.',
     "cd ~/tune\nmariadb shop -e \"DELETE FROM counters WHERE day='2026-12-05'\"\n"
     "(mariadb shop < hit.sql) & (sleep 0.1; mariadb shop < hit.sql) & wait   # ERROR 1213\n"
     "cat > hit.sql <<'EOF'\nINSERT INTO counters (day, hits) VALUES ('2026-12-05', 1)\nON DUPLICATE KEY UPDATE hits = hits + 1;\nEOF\n"
     "mariadb shop -e \"DELETE FROM counters WHERE day='2026-12-05'\"\n"
     "(mariadb shop < hit.sql) & (sleep 0.1; mariadb shop < hit.sql) & wait\nmariadb shop -e 'SELECT * FROM counters'   # 2026-12-05 2",
     SETUP(BASE3) + '; ' + put('/root/tune/hit.sql', HIT_SQL),
     [chk('hit.sql 이 counters 를 쓰고 표 잠금·이름 잠금을 쓰지 않는다', HIT_ONE),
      chk('두 세션씩 두 번 돌려도 교착 없이 모두 성공하고 2026-12-05 가 4 가 된다', NO_DEADLOCK)])

b.choice('INSERT ... SELECT 가 원본을 잠그는 까닭',
         '문제 1 에서 REPEATABLE READ 의 INSERT ... SELECT 는 원본 orders 의 행에 공유 락을 걸었습니다. 그렇게 하는 까닭으로 맞는 것은?',
         '이 문장이 넣은 결과를 나중에 복제 서버나 복구에서 다시 실행한다면 어떻게 돼야 할까요?',
         ['문장이 끝날 때까지 원본이 바뀌지 않게 막아, 다시 실행해도 같은 행이 들어가게 하려고',
          '읽은 행을 바로 버퍼 풀에서 내보내지 않게 붙잡아 두어 다음 읽기를 빠르게 하려고',
          'daily 표의 PK 가 원본 orders 의 PK 를 참조하므로 외래 키 검사를 위해 잠가야 해서',
          'GROUP BY 가 임시 표를 쓰면 InnoDB 가 읽은 행을 모두 잠그도록 정해져 있어서'],
         0,
         'INSERT ... SELECT 는 읽은 결과를 다른 표에 씁니다. 문장 기반 복제나 바이너리 로그로 복구할 때 같은 문장을 다시 실행해도 같은 행이 들어가려면, 실행하는 동안 원본이 바뀌지 않아야 합니다. '
         '그래서 REPEATABLE READ 에서는 읽은 원본 행에 공유 락(넥스트 키)을 겁니다. 잠그는 범위는 접근 경로를 따르므로, 인덱스로 필요한 행만 읽으면 그만큼만 잠깁니다. '
         'READ COMMITTED 로 돌리면 원본에 락을 걸지 않지만, 그 경우 행 기반 바이너리 로그가 필요하고 읽는 동안 바뀐 값이 섞일 수 있습니다. 외래 키나 임시 표와는 관계가 없습니다. '
         'Oracle 은 읽기에 락을 걸지 않고 언두로 읽기 일관성을 지키므로 이 문제가 없습니다.')

b.fill('키가 겹치면 늘리기',
       '`counters (day PRIMARY KEY, hits)` 에 그날 줄이 없으면 1로 넣고, 있으면 1 늘리는 한 문장입니다. 빈칸을 채우세요.',
       '키가 이미 있을 때의 동작을 INSERT 뒤에 이어 적습니다.',
       "INSERT INTO counters (day, hits) VALUES ('2026-12-05', 1) ON {0} KEY {1} hits = hits + 1",
       ['DUPLICATE', 'UPDATE', 'CONFLICT', 'SET', 'PRIMARY', 'REPLACE'], [0, 1],
       '`ON DUPLICATE KEY UPDATE` 는 PK·유일 키가 겹치면 그 줄을 UPDATE 합니다. 한 문장이 키를 직접 잠그고 처리하므로, "있는지 보기" 와 "넣기" 사이에 다른 세션이 끼어들 틈이 없습니다. '
       '`ON CONFLICT ... DO UPDATE` 는 PostgreSQL 문법이고, `REPLACE` 는 겹치는 줄을 지운 뒤 다시 넣어 hits 가 1로 돌아갑니다. Oracle 에서는 MERGE 문으로 같은 일을 합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    2: '''# 정산 잠금을 3초 잡아 두고, 그사이 새 주문을 넣어 본다(롤백)
mariadb shop -e "START TRANSACTION; $(cat ~/tune/lock.sql) DO SLEEP(3); ROLLBACK" & sleep 0.5; mariadb shop -e "SET innodb_lock_wait_timeout=1; START TRANSACTION; INSERT INTO orders (cust_id, status, amount, created_at, memo) VALUES (777, 'A', 1, NOW(), 'x'); ROLLBACK"; wait   # ERROR 1205

# 주문 대신 고객 표의 777번 행 하나를 잠근다
```edit /root/tune/lock.sql
-SELECT id FROM orders WHERE cust_id = 777 FOR UPDATE;
+SELECT id FROM customers WHERE id = 777 FOR UPDATE;
```

mariadb shop -e "START TRANSACTION; $(cat ~/tune/lock.sql) DO SLEEP(3); ROLLBACK" & sleep 0.5; mariadb shop -e "SET innodb_lock_wait_timeout=1; START TRANSACTION; INSERT INTO orders (cust_id, status, amount, created_at, memo) VALUES (777, 'A', 1, NOW(), 'x'); ROLLBACK"; wait   # 오류 없음

# 고객 행 하나만 잠그면 orders 의 틈은 그대로 열려 있어 새 주문이 들어가고, 같은 고객을 정산하려는 다른 작업은 이 행에서 기다린다''',
    3: '''mariadb shop -e "DELETE FROM counters WHERE day='2026-12-05'"
(mariadb shop < ~/tune/hit.sql) & (sleep 0.1; mariadb shop < ~/tune/hit.sql) & wait   # ERROR 1213

# 먼저 보고 넣는 대신, 넣다가 이미 있으면 1을 더하는 문장 하나로 바꾼다
```edit /root/tune/hit.sql
-START TRANSACTION;
--- 오늘 줄이 있는지 보고, 있으면 잠근다
-SELECT hits FROM counters WHERE day = '2026-12-05' FOR UPDATE;
--- (앱이 결과를 보고 판단하는 시간)
-DO SLEEP(0.5);
--- 없었으니 넣는다
-INSERT INTO counters (day, hits) VALUES ('2026-12-05', 1);
-COMMIT;
+INSERT INTO counters (day, hits) VALUES ('2026-12-05', 1)
+ON DUPLICATE KEY UPDATE hits = hits + 1;
```

mariadb shop -e "DELETE FROM counters WHERE day='2026-12-05'"
(mariadb shop < ~/tune/hit.sql) & (sleep 0.1; mariadb shop < ~/tune/hit.sql) & wait
mariadb shop -e 'SELECT * FROM counters'   # 2026-12-05 2''',
})

if __name__ == '__main__':
    preview(b)
