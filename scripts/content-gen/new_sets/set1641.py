import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put, shq, body_of, one_select
# 세트 1641: 락 실습 4 — 동시에 도는 두 세션 (SQL 튜닝 단원 177, 1633 뒤. 실습 비율 보강 두 번째 바퀴). docs/specs/spec_sql_tuning_category.md
# 채점: 같은 파일을 두 세션이 0.3~0.5초 차이로 동시에 실행하고, 결과 값·Innodb_deadlocks·Innodb_row_lock_waits(전역 카운터의 차이)로 본다. 시간은 재지 않는다.
#       채점이 바꾼 값은 끝에 되돌린다(실패해도).
# etude-linux-db(MariaDB 10.6.23)에서 잰 값(2026-12-18):
#  1 작업 큐 10건 집기 FOR UPDATE: 두 번째 워커가 첫 워커의 커밋까지 기다림(lock_wait_timeout 1초면 ERROR 1205) / SKIP LOCKED 로 다른 10건을 바로 받음
#  2 재고 확인 LOCK IN SHARE MODE → UPDATE: 두 세션 모두 S 락을 쥔 채 X 를 기다려 교착(Innodb_deadlocks +1, 재고 1 만 줆) / FOR UPDATE 로 처음부터 X → 2 줆, 교착 0
#  3 잔액을 변수로 읽고(일반 SELECT) 계산해 덮어쓰기: 두 출금 중 하나가 사라짐(1000 → 990) / FOR UPDATE 나 bal = bal - 10 → 980
#  4 좋아요 수를 먼저 올리고 1초 걸리는 일을 한 뒤 커밋: 두 번째 세션(0.5초 뒤)이 기다림(Innodb_row_lock_waits +1) / 카운터 UPDATE 를 커밋 바로 앞으로 → 0
#  1 은 첫 워커가 행을 잠근 것을 INNODB_TRX 로 확인한 뒤 두 번째 워커를 띄운다. 2~4 의 DO SLEEP 은 겹침을 만드는 장치라 주석을 뺀 파일에 남아 있어야 한다
# 겹침: DB 분야 638(SKIP LOCKED)·784(교착 원인)·557/637(갱신 손실)에 같은 개념이 있다. 이 세트는 SQL 튜닝 분야 학습자가 락 단원에서 한 번에 손으로 재현하도록
#       같은 채점 틀(두 세션 동시 실행 + 카운터)로 묶었다. 1617 은 잠그는 행 수(인덱스), 1627·1633 은 교착 기록 읽기·잠그는 순서·없으면 넣기라 겹치지 않는다.

STATUS = "mariadb -N -e \"SHOW GLOBAL STATUS LIKE '{}'\" | cut -f2"


def kept(path, text):
    """주석(-- 뒤, # 뒤, /* */)을 뺀 파일에 text 가 남아 있는지. 오래 걸리는 일을 지우거나 주석으로 돌려 겹침을 없애는 우회를 막는다."""
    return f"sed -e 's/--.*$//' -e 's/#.*$//' {path} | tr '\\n' ' ' | sed -e 's:/[*][^*]*[*]/::g' | grep -qF '{text}'"


def both(cmd_a, cmd_b, gap):
    """두 셸 명령을 gap 초 차이로 함께 돌리고 둘 다 끝날 때까지 기다린다."""
    return f"{{ {cmd_a} & p1=$!; sleep {gap}; {{ {cmd_b}; }} & p2=$!; wait $p1 $p2; }}"


# 1 작업 큐
Q1 = "SELECT id FROM jobs WHERE status = 'ready' ORDER BY id LIMIT 10 FOR UPDATE"
BASE1 = (SHOP + "CREATE TABLE jobs (id INT PRIMARY KEY, status VARCHAR(10) NOT NULL, payload VARCHAR(40) NOT NULL, KEY ix_status (status, id)) ENGINE=InnoDB; "
         "INSERT INTO jobs SELECT seq, IF(seq % 3 = 0, 'done', 'ready'), CONCAT('job', seq) FROM seq_1_to_1000; " + ANALYZED('jobs'))
PICK_A = f"printf 'START TRANSACTION; %s; DO SLEEP(2); COMMIT;' \"{body_of('/root/tune/pick.sql')}\" | mariadb -N shop > /tmp/.etude_a 2>&1"
PICK_B = f"printf 'SET SESSION innodb_lock_wait_timeout = 1; START TRANSACTION; %s; COMMIT;' \"{body_of('/root/tune/pick.sql')}\" | mariadb -N shop > /tmp/.etude_b 2>&1"
# 첫 워커가 실제로 행을 잠글 때까지(최대 5초) 기다린 뒤 두 번째 워커를 띄운다
HELD = ("i=0; until [ \"$(mariadb -N -e 'SELECT COALESCE(SUM(trx_rows_locked), 0) FROM information_schema.INNODB_TRX')\" -gt 0 ] || [ $i -ge 50 ]; "
        "do sleep 0.1; i=$((i + 1)); done")
PICK_OK = ("rm -f /tmp/.etude_a /tmp/.etude_b; { " + PICK_A + " & p1=$!; " + HELD + "; { " + PICK_B + "; } & p2=$!; wait $p1 $p2; }; "
           "[ \"$(grep -cE '^[0-9]+$' /tmp/.etude_a)\" = 10 ] && [ \"$(grep -cE '^[0-9]+$' /tmp/.etude_b)\" = 10 ] && "
           "[ \"$(cat /tmp/.etude_a /tmp/.etude_b | sort -u | wc -l)\" = 20 ] && "
           "ids=\"$(cat /tmp/.etude_a /tmp/.etude_b | paste -sd,)\" && "
           "[ \"$(mariadb -N shop -e \"SELECT COUNT(*) FROM jobs WHERE status = 'ready' AND id IN ($ids)\")\" = 20 ]")

# 2 재고 확인 뒤 차감
BUY = ("START TRANSACTION;\nSELECT stock FROM items WHERE id = 7 LOCK IN SHARE MODE;\nDO SLEEP(0.5);\n"
       "UPDATE items SET stock = stock - 1 WHERE id = 7;\nCOMMIT;\n")
BASE2 = (SHOP + "CREATE TABLE items (id INT PRIMARY KEY, name VARCHAR(20) NOT NULL, stock INT NOT NULL) ENGINE=InnoDB; "
         "INSERT INTO items SELECT seq, CONCAT('item', seq), 100 FROM seq_1_to_20; ")
RUN_BUY = "mariadb shop < /root/tune/buy.sql > /dev/null 2>&1"
BUY_OK = ("mariadb shop -e 'UPDATE items SET stock = 100 WHERE id = 7'; d0=\"$(" + STATUS.format('Innodb_deadlocks') + ")\"; "
          + both(RUN_BUY, RUN_BUY, 0.2) + "; "
          "s=\"$(mariadb -N shop -e 'SELECT stock FROM items WHERE id = 7')\"; d1=\"$(" + STATUS.format('Innodb_deadlocks') + ")\"; "
          "mariadb shop -e 'UPDATE items SET stock = 100 WHERE id = 7'; [ \"$s\" = 98 ] && [ \"$d0\" = \"$d1\" ]")

# 3 잔액 덮어쓰기
WD = ("START TRANSACTION;\nSELECT bal INTO @b FROM accounts WHERE id = 1;\nDO SLEEP(0.5);\n"
      "UPDATE accounts SET bal = @b - 10 WHERE id = 1;\nCOMMIT;\n")
BASE3 = (SHOP + "CREATE TABLE accounts (id INT PRIMARY KEY, owner VARCHAR(20) NOT NULL, bal INT NOT NULL) ENGINE=InnoDB; "
         "INSERT INTO accounts SELECT seq, CONCAT('u', seq), 1000 FROM seq_1_to_10; ")
RUN_WD = "mariadb shop < /root/tune/withdraw.sql > /dev/null 2>&1"
WD_OK = ("mariadb shop -e 'UPDATE accounts SET bal = 1000 WHERE id = 1'; " + both(RUN_WD, RUN_WD, 0.2) + "; "
         "b=\"$(mariadb -N shop -e 'SELECT bal FROM accounts WHERE id = 1')\"; "
         "mariadb shop -e 'UPDATE accounts SET bal = 1000 WHERE id = 1'; [ \"$b\" = 980 ]")

# 4 락을 쥔 채 오래 일하기
LIKE = ("START TRANSACTION;\nUPDATE counters SET n = n + 1 WHERE name = 'likes';\nINSERT INTO like_log (post_id) VALUES (1);\n"
        "DO SLEEP(1);  -- 알림 보내기 같은 오래 걸리는 일\nCOMMIT;\n")
BASE4 = (SHOP + "CREATE TABLE counters (name VARCHAR(20) PRIMARY KEY, n INT NOT NULL) ENGINE=InnoDB; INSERT INTO counters VALUES ('likes', 0); "
         "CREATE TABLE like_log (id INT PRIMARY KEY AUTO_INCREMENT, post_id INT NOT NULL, at DATETIME NOT NULL DEFAULT NOW()) ENGINE=InnoDB; ")
RUN_LIKE = "mariadb shop < /root/tune/like.sql > /dev/null 2>&1"
RESET4 = "mariadb shop -e \"UPDATE counters SET n = 0 WHERE name = 'likes'; DELETE FROM like_log\""
LIKE_OK = (RESET4 + "; w0=\"$(" + STATUS.format('Innodb_row_lock_waits') + ")\"; " + both(RUN_LIKE, RUN_LIKE, 0.5) + "; "
           "r=\"$(mariadb -N shop -e \"SELECT CONCAT((SELECT n FROM counters WHERE name = 'likes'), ':', (SELECT COUNT(*) FROM like_log))\")\"; "
           "w1=\"$(" + STATUS.format('Innodb_row_lock_waits') + ")\"; " + RESET4 + "; [ \"$r\" = 2:2 ] && [ \"$w0\" = \"$w1\" ]")
SLEEP_KEPT = kept('/root/tune/like.sql', 'DO SLEEP(1)')

b = SetBuilder(1641, '락 실습 4: 두 세션을 동시에 돌려 보기 — 기다리는 작업 큐, 공유 락의 교착, 사라진 출금, 락을 쥔 채 하는 일',
               '같은 SQL 파일을 두 세션이 동시에 실행할 때만 드러나는 문제 넷을 직접 재현하고 고칩니다. 잠긴 작업을 기다리는 워커, 공유 락을 쥔 둘이 서로를 기다리는 교착, '
               '읽고 계산해 덮어쓰다 사라지는 출금, 락을 쥔 채 오래 걸리는 일을 하는 트랜잭션을 결과 값과 서버 카운터로 확인합니다.',
               'linux-db', 'SQL 튜닝', 177, 50, '🔐',
               [{"title": "SELECT ... SKIP LOCKED", "url": "https://mariadb.com/kb/en/select/#skip-locked"},
                {"title": "LOCK IN SHARE MODE", "url": "https://mariadb.com/kb/en/lock-in-share-mode/"},
                {"title": "FOR UPDATE", "url": "https://mariadb.com/kb/en/for-update/"},
                {"title": "InnoDB Lock Modes", "url": "https://mariadb.com/kb/en/innodb-lock-modes/"}], 1641)
b.use_case = '동시 접속이 늘자 워커가 멈추거나, 교착이 나거나, 숫자가 맞지 않을 때'

b.nt('잠긴 작업을 기다리는 워커',
     f'작업 큐 `shop.jobs` 에서 워커가 처리할 작업 10건을 집는 `~/tune/pick.sql` 입니다. 워커는 이 문장을 트랜잭션 안에서 실행하고, 처리가 끝나면 커밋합니다.\n\n```sql\n{Q1};\n```\n\n'
     '워커 둘이 동시에 돌면 두 번째 워커는 첫 워커가 커밋할 때까지 아무 일도 못 하고 기다립니다. `~/tune/pick.sql` 을 고쳐, **두 워커가 기다리지 않고 서로 다른 ready 작업 10건씩**을 집게 하세요. '
     '채점은 첫 워커가 2초 동안 쥐고 있는 사이 두 번째 워커를 락 대기 1초 한도로 돌립니다.',
     '집으려는 행이 이미 다른 트랜잭션에 잠겨 있으면 기다리지 말고 건너뛰게 하는 FOR UPDATE 의 덧붙임이 있습니다(MariaDB 10.6 부터). 락을 아예 빼면 두 워커가 같은 작업을 집습니다.',
     "cd ~/tune\n# 두 터미널에서 같은 것을 하거나, 한 세션은 뒤로 돌려 재현한다\n"
     "(printf 'START TRANSACTION; %s DO SLEEP(5); COMMIT;' \"$(cat pick.sql)\" | mariadb -N shop) &\nsleep 1\n"
     "mariadb -N shop -e \"SET SESSION innodb_lock_wait_timeout = 1; START TRANSACTION; $(cat pick.sql) COMMIT\"   # ERROR 1205\nwait\n"
     "sed -i 's/FOR UPDATE/FOR UPDATE SKIP LOCKED/' pick.sql\n"
     "(printf 'START TRANSACTION; %s DO SLEEP(5); COMMIT;' \"$(cat pick.sql)\" | mariadb -N shop) &\nsleep 1\n"
     "mariadb -N shop -e \"SET SESSION innodb_lock_wait_timeout = 1; START TRANSACTION; $(cat pick.sql) COMMIT\"   # 다른 10건\nwait",
     SETUP(BASE1) + '; ' + put('/root/tune/pick.sql', Q1 + ';\n'),
     [chk('pick.sql 이 SELECT 한 문장이다', one_select('/root/tune/pick.sql')),
      chk('두 워커가 기다리지 않고 서로 다른 ready 작업 10건씩 집는다', PICK_OK)])

b.nt('공유 락끼리의 교착',
     f'주문 화면은 재고를 확인하고 하나 줄이는 `~/tune/buy.sql` 을 실행합니다. `DO SLEEP(0.5)` 는 확인 뒤 다른 처리를 흉내 낸 것으로 그대로 둡니다.\n\n```sql\n{BUY}```\n\n'
     '손님 둘이 거의 동시에 7번 상품을 사면 한 명은 ERROR 1213(교착)으로 실패하고 재고는 하나만 줄어듭니다. '
     '`~/tune/buy.sql` 을 고쳐, 두 세션이 동시에 실행해도 **교착 없이 재고가 둘 줄게** 하세요. 채점은 재고를 100 으로 맞추고 두 세션을 0.2초 차이로 돌린 뒤 되돌립니다.',
     'LOCK IN SHARE MODE 는 공유(S) 락이라 두 세션이 함께 쥘 수 있습니다. 그다음 UPDATE 는 배타(X) 락이 필요한데, 서로 상대의 S 락이 풀리기를 기다리게 됩니다. 처음부터 바꿀 행이라면 무엇으로 잠가야 할까요?',
     "cd ~/tune\nmariadb -N -e \"SHOW GLOBAL STATUS LIKE 'Innodb_deadlocks'\"\n"
     "mariadb shop < buy.sql & mariadb shop < buy.sql; wait   # 하나는 ERROR 1213\n"
     "mariadb -N -e \"SHOW GLOBAL STATUS LIKE 'Innodb_deadlocks'\"   # 1 늘었다\n"
     "sed -i 's/LOCK IN SHARE MODE/FOR UPDATE/' buy.sql\n"
     "mariadb shop -e 'UPDATE items SET stock = 100 WHERE id = 7'\n"
     "mariadb shop < buy.sql & mariadb shop < buy.sql; wait\nmariadb shop -e 'SELECT stock FROM items WHERE id = 7'   # 98",
     SETUP(BASE2) + '; ' + put('/root/tune/buy.sql', BUY),
     [chk('확인 뒤 기다리는 일(DO SLEEP(0.5))은 그대로 있다', kept('/root/tune/buy.sql', 'DO SLEEP(0.5)')),
      chk('두 세션이 동시에 사도 교착 없이 재고가 둘 준다', BUY_OK)])

b.nt('사라진 출금',
     f'출금 처리 `~/tune/withdraw.sql` 은 잔액을 읽어 변수에 두고, 확인 작업(`DO SLEEP(0.5)`, 그대로 둡니다)을 한 뒤 계산한 값으로 덮어씁니다.\n\n```sql\n{WD}```\n\n'
     '1번 계좌(잔액 1000)에서 10원씩 두 번 거의 동시에 출금하면 잔액이 980 이 아니라 990 이 됩니다. '
     '`~/tune/withdraw.sql` 을 고쳐, 두 세션이 동시에 실행해도 **잔액이 980** 이 되게 하세요. 채점은 잔액을 1000 으로 맞추고 두 세션을 0.2초 차이로 돌린 뒤 되돌립니다.',
     'REPEATABLE READ 의 일반 SELECT 는 락 없이 트랜잭션이 처음 읽은 시점의 값을 봅니다. 두 세션이 모두 1000 을 읽고 990 을 씁니다. 읽을 때부터 잠그거나, 읽은 값 대신 현재 값으로 계산하게 하세요.',
     "cd ~/tune\nmariadb shop < withdraw.sql & mariadb shop < withdraw.sql; wait\nmariadb shop -e 'SELECT bal FROM accounts WHERE id = 1'   # 990\n"
     "cat > withdraw.sql <<'EOF'\nSTART TRANSACTION;\nSELECT bal INTO @b FROM accounts WHERE id = 1 FOR UPDATE;\nDO SLEEP(0.5);\n"
     "UPDATE accounts SET bal = @b - 10 WHERE id = 1;\nCOMMIT;\nEOF\n"
     "mariadb shop -e 'UPDATE accounts SET bal = 1000 WHERE id = 1'\n"
     "mariadb shop < withdraw.sql & mariadb shop < withdraw.sql; wait\nmariadb shop -e 'SELECT bal FROM accounts WHERE id = 1'   # 980\n"
     "# UPDATE accounts SET bal = bal - 10 WHERE id = 1 처럼 현재 값으로 계산해도 된다",
     SETUP(BASE3) + '; ' + put('/root/tune/withdraw.sql', WD),
     [chk('확인 작업(DO SLEEP(0.5))은 그대로 있다', kept('/root/tune/withdraw.sql', 'DO SLEEP(0.5)')),
      chk('두 출금이 동시에 돌아도 잔액이 980 이 된다', WD_OK)])

b.nt('락을 쥔 채 하는 일',
     f'좋아요를 누르면 `~/tune/like.sql` 이 돕니다. `DO SLEEP(1)` 은 알림 보내기처럼 오래 걸리는 일을 흉내 낸 것으로, 지우면 안 됩니다.\n\n```sql\n{LIKE}```\n\n'
     '두 사람이 0.5초 차이로 누르면 두 번째 세션은 첫 세션이 커밋할 때까지 counters 행에서 기다립니다(`Innodb_row_lock_waits` 가 늘어남). '
     '`~/tune/like.sql` 을 고쳐, 두 세션이 0.5초 차이로 돌아도 **락을 기다리지 않고**(`Innodb_row_lock_waits` 변화 0) 좋아요 수와 기록이 모두 2 가 되게 하세요. '
     '`DO SLEEP(1)` 줄은 그대로 둡니다. 채점은 끝에 수와 기록을 0 으로 되돌립니다.',
     '행 락은 그 행을 바꾼 순간부터 커밋할 때까지 쥡니다. 모두가 함께 바꾸는 행일수록 늦게 잠그고 빨리 놓아야 합니다. 같은 트랜잭션 안에서 문장 순서를 바꾸거나, 오래 걸리는 일을 트랜잭션 밖으로 빼 보세요.',
     "cd ~/tune\nmariadb -N -e \"SHOW GLOBAL STATUS LIKE 'Innodb_row_lock_waits'\"\n"
     "mariadb shop < like.sql & sleep 0.5; mariadb shop < like.sql; wait\n"
     "mariadb -N -e \"SHOW GLOBAL STATUS LIKE 'Innodb_row_lock_waits'\"   # 1 늘었다\n"
     "cat > like.sql <<'EOF'\nSTART TRANSACTION;\nINSERT INTO like_log (post_id) VALUES (1);\nDO SLEEP(1);  -- 알림 보내기 같은 오래 걸리는 일\n"
     "UPDATE counters SET n = n + 1 WHERE name = 'likes';\nCOMMIT;\nEOF\n"
     "mariadb shop < like.sql & sleep 0.5; mariadb shop < like.sql; wait\n"
     "mariadb -N -e \"SHOW GLOBAL STATUS LIKE 'Innodb_row_lock_waits'\"   # 그대로",
     SETUP(BASE4) + '; ' + put('/root/tune/like.sql', LIKE),
     [chk('오래 걸리는 일(DO SLEEP(1))은 그대로 있다', SLEEP_KEPT),
      chk('두 세션이 락을 기다리지 않고 좋아요 수와 기록이 2 가 된다', LIKE_OK)])

b.choice('공유 락 두 개가 만나면',
         '두 세션이 같은 행에 `LOCK IN SHARE MODE` 로 공유 락을 쥔 뒤, 둘 다 그 행을 UPDATE 하려 합니다. 어떻게 되나요?',
         '공유 락끼리는 함께 쥘 수 있지만, 배타 락은 다른 세션의 어떤 락과도 함께 쥘 수 없습니다.',
         ['서로 상대의 공유 락을 기다려 교착이 되고 한쪽이 롤백된다',
          '먼저 공유 락을 쥔 세션이 우선권을 얻어 바로 배타 락으로 올린다',
          '공유 락은 UPDATE 를 막지 않으므로 둘 다 기다림 없이 바뀐다',
          '두 번째 세션의 공유 락 요청이 처음부터 막혀 순서대로 실행된다'],
         0,
         '공유(S) 락은 서로 함께 쥘 수 있어 두 세션 모두 얻습니다. UPDATE 에는 배타(X) 락이 필요한데, 각자 상대의 S 락 때문에 X 로 올리지 못해 서로를 기다립니다. '
         'InnoDB 는 이 순환을 교착으로 보고 한 트랜잭션을 롤백합니다(ERROR 1213). 먼저 쥔 쪽에 우선권은 없고, 공유 락도 다른 세션의 UPDATE 를 막습니다. '
         '곧 바꿀 행이라면 처음부터 `FOR UPDATE` 로 배타 락을 잡아 두 번째 세션이 읽는 단계에서 기다리게 합니다.')

b.fill('락 문제를 세는 카운터',
       '동시에 돌린 뒤 락 대기와 교착이 몇 번 있었는지 서버 상태 변수로 확인하는 명령을 완성하세요.',
       '실습 2·4 의 채점이 앞뒤로 읽은 값입니다.',
       "-- 행 락을 기다린 횟수\nSHOW GLOBAL STATUS LIKE '{0}';\n-- 교착으로 한쪽을 롤백한 횟수\nSHOW GLOBAL STATUS LIKE '{1}';",
       ['Innodb_row_lock_waits', 'Innodb_deadlocks', 'Innodb_row_lock_time', 'Table_locks_waited'], [0, 1],
       '`Innodb_row_lock_waits` 는 InnoDB 행 락을 기다려야 했던 횟수, `Innodb_deadlocks` 는 교착을 찾아 트랜잭션 하나를 롤백한 횟수입니다(서버 시작 뒤 누적). '
       '`Innodb_row_lock_time` 은 기다린 시간의 합(밀리초)이라 횟수가 아니고, `Table_locks_waited` 는 표 단위 락(MyISAM 등)의 대기입니다. '
       '두 값을 작업 앞뒤로 읽어 차이를 보면, 시간에 흔들리지 않고 "기다렸는가, 교착이 났는가" 를 셀 수 있습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 첫 워커를 뒤에서(&) 3초 쥐고 있게 두고, 그사이 두 번째 워커를 돌린다
mariadb -N shop -e "START TRANSACTION; $(cat ~/tune/pick.sql) DO SLEEP(3); COMMIT" & sleep 1; mariadb -N shop -e "SET SESSION innodb_lock_wait_timeout = 1; START TRANSACTION; $(cat ~/tune/pick.sql) COMMIT"; wait   # ERROR 1205

# SKIP LOCKED 를 붙이면 다른 워커가 잠근 행은 건너뛰고 다음 행을 집는다
```edit /root/tune/pick.sql
-SELECT id FROM jobs WHERE status = 'ready' ORDER BY id LIMIT 10 FOR UPDATE;
+SELECT id FROM jobs WHERE status = 'ready' ORDER BY id LIMIT 10 FOR UPDATE SKIP LOCKED;
```

mariadb -N shop -e "START TRANSACTION; $(cat ~/tune/pick.sql) DO SLEEP(3); COMMIT" & sleep 1; mariadb -N shop -e "SET SESSION innodb_lock_wait_timeout = 1; START TRANSACTION; $(cat ~/tune/pick.sql) COMMIT"; wait   # 서로 다른 10건씩''',
    2: '''mariadb -N -e "SHOW GLOBAL STATUS LIKE 'Innodb_deadlocks'"
mariadb shop < ~/tune/buy.sql & mariadb shop < ~/tune/buy.sql; wait   # 하나는 ERROR 1213
mariadb -N -e "SHOW GLOBAL STATUS LIKE 'Innodb_deadlocks'"   # 1 늘었다

# 읽을 때부터 혼자만 잡는 잠금(FOR UPDATE)으로 바꾼다. 둘째 세션은 첫 세션이 끝날 때까지 기다린다
```edit /root/tune/buy.sql
 START TRANSACTION;
-SELECT stock FROM items WHERE id = 7 LOCK IN SHARE MODE;
+SELECT stock FROM items WHERE id = 7 FOR UPDATE;
 DO SLEEP(0.5);
```

mariadb shop -e 'UPDATE items SET stock = 100 WHERE id = 7'
mariadb shop < ~/tune/buy.sql & mariadb shop < ~/tune/buy.sql; wait
mariadb shop -e 'SELECT stock FROM items WHERE id = 7'   # 98''',
    3: '''mariadb shop < ~/tune/withdraw.sql & mariadb shop < ~/tune/withdraw.sql; wait
mariadb shop -e 'SELECT bal FROM accounts WHERE id = 1'   # 990

# 읽을 때 FOR UPDATE 로 잠가 두면 둘째 세션은 첫 세션이 바꾼 뒤의 잔액을 읽는다
```edit /root/tune/withdraw.sql
 START TRANSACTION;
-SELECT bal INTO @b FROM accounts WHERE id = 1;
+SELECT bal INTO @b FROM accounts WHERE id = 1 FOR UPDATE;
 DO SLEEP(0.5);
```

mariadb shop -e 'UPDATE accounts SET bal = 1000 WHERE id = 1'
mariadb shop < ~/tune/withdraw.sql & mariadb shop < ~/tune/withdraw.sql; wait
mariadb shop -e 'SELECT bal FROM accounts WHERE id = 1'   # 980

# UPDATE accounts SET bal = bal - 10 WHERE id = 1 처럼 현재 값으로 계산해도 된다''',
    4: '''mariadb -N -e "SHOW GLOBAL STATUS LIKE 'Innodb_row_lock_waits'"
mariadb shop < ~/tune/like.sql & sleep 0.5; mariadb shop < ~/tune/like.sql; wait
mariadb -N -e "SHOW GLOBAL STATUS LIKE 'Innodb_row_lock_waits'"   # 1 늘었다

# 모두가 함께 쓰는 counters 를 맨 뒤에서 바꾼다. 그러면 잠근 채 기다리는 시간이 없다
```edit /root/tune/like.sql
 START TRANSACTION;
-UPDATE counters SET n = n + 1 WHERE name = 'likes';
 INSERT INTO like_log (post_id) VALUES (1);
 DO SLEEP(1);  -- 알림 보내기 같은 오래 걸리는 일
+UPDATE counters SET n = n + 1 WHERE name = 'likes';
 COMMIT;
```

mariadb shop < ~/tune/like.sql & sleep 0.5; mariadb shop < ~/tune/like.sql; wait
mariadb -N -e "SHOW GLOBAL STATUS LIKE 'Innodb_row_lock_waits'"   # 그대로''',
})

if __name__ == '__main__':
    preview(b)
