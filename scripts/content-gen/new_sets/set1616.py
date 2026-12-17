import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1616: 락과 동시성 — 접근 경로가 정하는 락 범위 (SQL 튜닝 단원 177, 첫 세트·퀴즈). docs/specs/spec_sql_tuning_category.md
# 수치는 etude-linux-db(MariaDB 10.6.23), sqlt_lab.SHOP + ix_status_created(status, created_at), ix_cust_created(cust_id, created_at) 에서
# 트랜잭션 안에서 문장을 실행하고 INNODB_TRX.trx_rows_locked 를 읽은 값(2026-12-17, 0.2초 기다린 뒤 읽음):
#  UPDATE ... WHERE amount = 77 (amount 인덱스 없음, 50행 바뀜) → REPEATABLE READ 501490 / READ COMMITTED 50 (lock_structs 둘 다 1491)
#  UPDATE ... WHERE status = 'E' AND created_at >= '2026-12-15' (71행) → RR 143, RC 142
#  UPDATE ... WHERE status = 'E' AND amount < 100 (52행, ix_status_created 의 E 구간 5000 항목) → RR 10006
#  UPDATE ... WHERE cust_id = 7 AND created_at >= '2026-12-01' (0행) → RR 2
#   이 트랜잭션이 열린 동안(다른 세션, lock_wait_timeout 2초): 고객 7 의 12-20 INSERT → 1205 대기 초과 / 고객 8 의 12-10 INSERT, 고객 7 의 11-14 주문 UPDATE → 바로 됨
#   (고객 7 주문은 01-01~11-14, 고객 8 은 01-06~11-19)
# 데이터베이스 분야 558(락 종류 직접 만나기)·758(인덱스 없는 락)·784(데드락 원인)·638(SKIP LOCKED)과 겹치지 않게
# "어떤 인덱스로 읽느냐가 잠그는 행 수를 정한다"를 수치로 다루고, Oracle 의 락 방식과 비교한다.

b = SetBuilder(1616, '락과 동시성: 잠그는 행 수는 접근 경로가 정한다, 격리 수준과 semi-consistent read, Oracle 과 다른 점',
               'InnoDB 는 UPDATE·DELETE·FOR UPDATE 가 **읽으며 지나간 인덱스 항목**을 잠급니다. 조건에 맞는 행만이 아닙니다. 그래서 같은 문장이라도 어떤 인덱스로 읽느냐에 따라 잠그는 행이 50개일 수도 50만 개일 수도 있습니다. '
               'INNODB_TRX 의 trx_rows_locked 로 그 수를 재고, 격리 수준과 갭 락이 어떻게 바꾸는지, Oracle 의 행 락과 무엇이 다른지 정리합니다.',
               'linux-db', 'SQL 튜닝', 177, 10, '🔒',
               [{"title": "InnoDB 락 모드", "url": "https://mariadb.com/kb/en/innodb-lock-modes/"},
                {"title": "INNODB_TRX", "url": "https://mariadb.com/kb/en/information-schema-innodb_trx-table/"},
                {"title": "격리 수준", "url": "https://mariadb.com/kb/en/set-transaction/"}], 1616)
b.use_case = '일괄 UPDATE·작업 큐가 다른 트랜잭션을 막을 때 그 문장이 몇 행을 잠그는지 재고 인덱스·격리 수준으로 줄일 때'

b.choice('50행을 바꿨는데 50만 행을 잠갔다',
         '`orders`(50만 행)의 amount 열에는 인덱스가 없습니다. 트랜잭션 안에서 `UPDATE orders SET memo = \'x\' WHERE amount = 77` 을 실행하자 50행이 바뀌었고, `INNODB_TRX.trx_rows_locked` 는 REPEATABLE READ 에서 501490, READ COMMITTED 에서 50 이었습니다. 차이를 바르게 설명한 것은?',
         'amount 로 찾을 인덱스가 없으니 기본 키를 처음부터 끝까지 읽습니다. 읽은 행 가운데 조건에 맞지 않는 행의 락을 언제 푸는지가 격리 수준마다 다릅니다.',
         ['READ COMMITTED 는 UPDATE 때 인덱스를 새로 만들어 50행만 찾아갔다',
          'RR 은 훑은 모든 행의 락을 끝까지 쥐었고, RC 는 맞지 않는 행의 락을 바로 풀었다',
          'RR 에서는 표 락으로 올라가서 행 수가 표 전체로 표시된 것일 뿐 실제 락은 하나다',
          'RC 는 바뀐 행만 세고 RR 은 읽은 행을 세는 등 trx_rows_locked 의 뜻이 다르다'],
         1,
         '인덱스가 없으면 기본 키 전체를 훑으며 행마다 락을 겁니다. REPEATABLE READ 는 훑은 행(과 그 사이 갭)의 락을 트랜잭션 끝까지 쥐어 사실상 표 전체를 막습니다. '
         'READ COMMITTED 는 조건에 맞지 않는 행의 락을 바로 풀어 50행만 남깁니다(semi-consistent read: 잠긴 행을 만나면 마지막 커밋 값으로 조건부터 확인). 두 경우 모두 표 전체를 훑은 것은 같고, 다른 것은 끝까지 쥐고 있는 락의 수입니다. '
         'InnoDB 는 락을 표 락으로 올리지(락 에스컬레이션) 않습니다. 근본 해결은 조건 열에 인덱스를 두는 것이고, 격리 수준을 바꾸는 것은 복제(바이너리 로그 형식)와 앱의 읽기 일관성까지 확인한 뒤의 일입니다.')

b.choice('71행을 바꿨는데 143행을 잠갔다',
         '`UPDATE orders SET memo = \'x\' WHERE status = \'E\' AND created_at >= \'2026-12-15\'` 는 인덱스 `(status, created_at)` 로 71행을 찾아 바꿨고, trx_rows_locked 는 143 이었습니다. 143 이 나온 까닭으로 가장 알맞은 것은?',
         '보조 인덱스로 찾은 행을 바꾸려면 어떤 인덱스의 항목들을 잠가야 할까요? 범위의 끝은 어떻게 알까요?',
         ['71행이 두 번 바뀌어서(한 번은 memo, 한 번은 갱신 시각) 두 배가 되었다',
          '보조 인덱스 항목·기본 키 행을 각각 잠그고 범위 끝 항목도 잠갔다',
          '같은 페이지에 있는 다른 행까지 페이지 단위로 한꺼번에 잠가서 두 배쯤 되었다',
          '언두 로그에 남긴 이전 값도 잠긴 행으로 함께 세어서 두 배가 되었다'],
         1,
         '보조 인덱스로 찾으면 그 인덱스 항목(넥스트 키 락)과 실제 행인 기본 키 레코드를 모두 잠급니다(71 + 71). 범위 스캔은 조건을 벗어나는 첫 항목을 읽어야 끝난 줄 알기 때문에 그 항목도 잠급니다(+1). READ COMMITTED 에서는 그 1개가 빠져 142 였습니다. '
         'InnoDB 의 락은 행이 아니라 인덱스 항목에 걸리므로, 같은 행을 다른 인덱스로 찾는 트랜잭션과도 부딪힐 수 있습니다. InnoDB 는 페이지 락을 쓰지 않습니다.')

b.choice('0행을 바꿨는데 막힌 INSERT',
         '`UPDATE orders SET memo = \'x\' WHERE cust_id = 7 AND created_at >= \'2026-12-01\'` 은 인덱스 `(cust_id, created_at)` 로 찾았는데 맞는 행이 없어 0행이 바뀌었고, trx_rows_locked 는 2 였습니다(REPEATABLE READ). 이 트랜잭션이 끝나기 전에 다른 세션이 하는 일 가운데 기다리게 되는 것은?',
         '맞는 행이 없어도 "그 범위에 새 행이 생기지 않게" 막아야 같은 UPDATE 를 다시 해도 같은 결과가 나옵니다. 잠긴 것은 행이 아니라 행 사이의 틈입니다.',
         ['고객 8의 12월 주문을 새로 INSERT 한다',
          '고객 7의 12월 20일 주문을 새로 INSERT 한다',
          '고객 7의 11월 주문 memo 를 UPDATE 한다',
          '고객 7의 주문을 SELECT 로 읽는다(잠금 없는 읽기)'],
         1,
         'REPEATABLE READ 에서 범위 조건으로 찾은 UPDATE 는 맞는 행이 없어도 그 범위의 갭(고객 7의 12월 1일 이후 자리부터 다음 항목까지)에 넥스트 키 락을 겁니다. 그래서 그 틈에 들어갈 고객 7의 12월 주문 INSERT 가 기다립니다. '
         '다른 고객(8)의 주문이나 범위 밖(11월) 행은 다른 자리라 막히지 않고, 일반 SELECT 는 락 없이 스냅숏을 읽습니다. READ COMMITTED 에서는 갭 락을 걸지 않아 이 INSERT 도 바로 됩니다.')

b.choice('Oracle 의 행 락과 다른 점',
         'Oracle 에서 같은 일괄 UPDATE 를 실행할 때 MariaDB(InnoDB, REPEATABLE READ)와 다른 점으로 맞는 것은?',
         'Oracle 은 기본 격리 수준이 READ COMMITTED 이고, 행 락 정보를 데이터 블록 안에 적어 둡니다.',
         ['Oracle 은 행이 1만 개를 넘으면 표 락으로 올려 메모리를 아낀다',
          'Oracle 은 바꾼 행만 잠그고 갭 락이 없어 새 행 INSERT 를 막지 않는다',
          'Oracle 은 UPDATE 중인 행을 다른 세션이 읽지 못하도록 공유 읽기 락을 건다',
          'Oracle 은 인덱스가 없으면 UPDATE 를 거부하므로 표 전체 락이 생기지 않는다'],
         1,
         'Oracle 은 실제로 바꾼(또는 FOR UPDATE 로 고른) 행에만 락을 걸고, 그 정보를 블록 헤더의 ITL 에 적어 별도 락 메모리가 없습니다. 갭 락이 없어 범위에 새 행이 들어오는 것은 막지 않습니다. '
         '두 DB 모두 읽기는 언두로 만든 스냅숏을 보므로 쓰는 중인 행도 기다리지 않고 읽고, 락 에스컬레이션도 하지 않습니다. 그래서 MariaDB 에서 옮겨 온 배치가 Oracle 보다 훨씬 많이 막는다면 접근 경로와 갭 락부터 의심합니다.')

b.fill('지금 트랜잭션이 잠근 행 수',
       '배치 UPDATE 가 몇 행을 잠그는지 직접 잽니다. 빈칸을 채우세요.',
       '실행 중인 InnoDB 트랜잭션 목록을 담은 information_schema 표와, 그 트랜잭션이 잠근 행 수 열입니다.',
       "START TRANSACTION;\nUPDATE orders SET memo = CONCAT(memo, '*') WHERE status = 'E' AND amount < 100;\n"
       "SELECT trx_id, {1}, trx_lock_structs\nFROM information_schema.{0}\nWHERE trx_mysql_thread_id = CONNECTION_ID();\nROLLBACK;",
       ['INNODB_TRX', 'PROCESSLIST', 'INNODB_LOCK_WAITS', 'trx_rows_locked', 'trx_rows_modified', 'trx_tables_locked'], [0, 3],
       '`information_schema.INNODB_TRX` 는 실행 중인 트랜잭션마다 한 행이고, `trx_rows_locked` 가 지금까지 잠근 행 수(대략값), `trx_rows_modified` 가 바꾼 행 수입니다. 둘의 차이가 크면 필요 이상으로 넓게 읽으며 잠근 것입니다. '
       'INNODB_TRX 는 0.1초마다 새로 채우는 캐시라 문장 바로 뒤에 읽으면 이전 값이 보일 수 있습니다. `INNODB_LOCK_WAITS` 는 누가 누구를 기다리는지(대기 중일 때만)를 보여 줍니다. 실험은 꼭 ROLLBACK 으로 끝냅니다.')

b.order('보조 인덱스로 찾은 UPDATE 가 락을 거는 순서',
        '`UPDATE orders SET memo = \'x\' WHERE status = \'E\' AND amount < 100` 이 인덱스 `(status, created_at)` 로 실행됩니다(REPEATABLE READ). 행 하나를 처리하는 순서대로 놓으세요.',
        '인덱스 항목 → 실제 행 → 나머지 조건 확인 순입니다. 조건에 맞지 않아도 이미 건 락은 남습니다.',
        ['amount < 100 을 확인해 맞으면 memo 를 바꾸고, 맞지 않아도 락은 트랜잭션 끝까지 남긴다', 'status=\'E\' 구간의 다음 보조 인덱스 항목을 읽고 그 항목에 넥스트 키 락을 건다',
         '구간을 벗어난 첫 항목까지 잠근 뒤 끝낸다', '항목의 PK 로 기본 키 레코드를 찾아 레코드 락을 건다'],
        [1, 3, 0, 2],
        '인덱스로 구간을 좁힐 수 있는 것은 status 뿐이라 E 구간 5000 항목을 모두 지나가며 잠그고(보조 + 기본 키 = 약 1만), amount 는 표 행을 읽은 뒤에야 확인합니다. 그래서 52행만 바뀌어도 trx_rows_locked 는 10006 이었습니다. '
        '조건을 모두 인덱스 구간으로 바꿀 수 있게 `(status, amount)` 인덱스를 두면 맞는 행 근처만 지나가 잠그는 행이 크게 줄어듭니다. 튜닝이 "읽는 양"뿐 아니라 "막는 양"도 줄이는 까닭입니다.')

if __name__ == '__main__':
    preview(b)
