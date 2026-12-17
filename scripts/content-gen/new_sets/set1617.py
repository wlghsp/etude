import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, REF, shq, rows_locked, locks_below
# 세트 1617: 락 범위 줄이기 실습 (SQL 튜닝 단원 177, 1616 뒤). docs/specs/spec_sql_tuning_category.md
# etude-linux-db(MariaDB 10.6.23), sqlt_lab.SHOP + ix_status(status) 에서 REPEATABLE READ 트랜잭션 안의 INNODB_TRX.trx_rows_locked(2026-12-17):
#  1 UPDATE orders SET memo = CONCAT(memo, '*') WHERE status = 'E' AND amount < 100 (52행) → ix_status 로 E 5000 항목: 10004
#    (status, amount) 인덱스를 더하면 range ix_status_amount rows 52: 106
#  2 SELECT id FROM orders WHERE status = 'B' ORDER BY created_at, id LIMIT 10 FOR UPDATE → ix_status + filesort: 250091
#    (status, created_at) 인덱스를 더하면 ref, 정렬 없음: 20
#  (amount, status) 인덱스를 FORCE INDEX 로 쓰면 amount < 100 의 5014 항목을 지나며 10034 (선택지 해설)
# 채점은 정해진 문장을 채점 쪽이 트랜잭션 안에서 실행하고 ROLLBACK 한다(sqlt_lab.rows_locked). 학습자는 인덱스만 바꾼다. 데이터는 체크섬으로 그대로인지 본다.
# 758(인덱스가 아예 없는 좌석 표의 락)과 달리, 인덱스가 있는데도 조건·정렬 열이 빠져 넓게 잠그는 경우다.

U = "UPDATE orders SET memo = CONCAT(memo, '*') WHERE status = 'E' AND amount < 100"
F = "SELECT id FROM orders WHERE status = 'B' ORDER BY created_at, id LIMIT 10 FOR UPDATE"
F_PLAIN = "SELECT id FROM orders WHERE status = 'B' ORDER BY created_at, id LIMIT 10"
SUM_ORDERS = "SELECT SUM(CRC32(CONCAT_WS(CHAR(44), id, cust_id, status, amount, created_at, memo))) FROM orders"
BASE = SHOP + "CREATE INDEX ix_status ON orders (status); " + ANALYZED('orders', 'customers')
SAME_DATA = f"[ -s {REF}/sum ] && [ \"$(mariadb -N shop -e {shq(SUM_ORDERS)} 2>/dev/null)\" = \"$(cat {REF}/sum)\" ]"
KEEP_IX = ("mariadb -N shop -e \"SELECT COUNT(*) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA='shop' AND TABLE_NAME='orders' "
           "AND INDEX_NAME='ix_status' AND COLUMN_NAME='status'\" | grep -qx 1")

b = SetBuilder(1617, '락 범위 줄이기 실습: 일괄 UPDATE 와 작업 큐 FOR UPDATE 가 잠그는 행을 인덱스로 줄이기',
               '인덱스가 있어도 조건이나 정렬에 쓰는 열이 인덱스에 없으면, InnoDB 는 인덱스로 좁힌 구간 전체를 읽으며 잠급니다. '
               '52행을 바꾸는 UPDATE 가 1만 행을, 10건을 집는 작업 큐가 25만 행을 잠그는 상황을 trx_rows_locked 로 재고, 인덱스를 더해 잠그는 행을 수십 개로 줄입니다.',
               'linux-db', 'SQL 튜닝', 177, 20, '🗝️',
               [{"title": "InnoDB 락 모드", "url": "https://mariadb.com/kb/en/innodb-lock-modes/"},
                {"title": "INNODB_TRX", "url": "https://mariadb.com/kb/en/information-schema-innodb_trx-table/"},
                {"title": "SELECT ... FOR UPDATE", "url": "https://mariadb.com/kb/en/for-update/"}], 1617)
b.use_case = '배치나 작업 큐가 다른 요청을 기다리게 할 때 문장이 잠그는 행 수를 재고 인덱스로 줄일 때'

b.nt('52행 바꾸는 UPDATE 가 1만 행을 잠근다',
     f'밤마다 도는 정리 작업입니다. 도는 동안 취소(E) 주문의 결제 취소 처리가 자꾸 기다립니다.\n\n```sql\n{U};\n```\n\n'
     '`orders` 에는 `ix_status (status)` 가 있습니다. 이 문장은 **바꾸지 않고** 인덱스를 **더해서**, 이 문장이 REPEATABLE READ 트랜잭션에서 잠그는 행(`INNODB_TRX.trx_rows_locked`)을 **500 미만**으로 줄이세요. '
     '`ix_status` 는 다른 화면이 쓰므로 지우지 않습니다. 시험 삼아 실행할 때는 반드시 `ROLLBACK` 하세요(데이터가 바뀌면 실패).',
     '트랜잭션을 열고 문장을 실행한 뒤 `SELECT trx_rows_locked FROM information_schema.INNODB_TRX WHERE trx_mysql_thread_id = CONNECTION_ID()` 로 재 보세요(0.1초쯤 뒤에 갱신됩니다). '
     'status 로만 구간을 좁히면 E 주문 5000개를 모두 지나며 잠급니다. amount 조건도 인덱스 구간으로 쓸 수 있으면 어떻게 될까요?',
     "mariadb shop -e \"START TRANSACTION; " + U.replace('"', '\\"') + "; DO SLEEP(0.3); SELECT trx_rows_locked FROM information_schema.INNODB_TRX WHERE trx_mysql_thread_id = CONNECTION_ID(); ROLLBACK;\"   # 약 1만\n"
     "mariadb shop -e \"CREATE INDEX ix_status_amount ON orders (status, amount)\"\n"
     "mariadb shop -e \"EXPLAIN " + U.replace('"', '\\"') + "\"   # range ix_status_amount, rows 52\n"
     "mariadb shop -e \"START TRANSACTION; " + U.replace('"', '\\"') + "; DO SLEEP(0.3); SELECT trx_rows_locked FROM information_schema.INNODB_TRX WHERE trx_mysql_thread_id = CONNECTION_ID(); ROLLBACK;\"   # 약 100",
     SETUP(BASE, f"mariadb -N shop -e {shq(SUM_ORDERS)} > {REF}/sum"),
     [chk('데이터가 그대로다(실험을 커밋하지 않았다)', SAME_DATA),
      chk('ix_status 가 그대로 있다', KEEP_IX),
      chk('UPDATE 가 잠그는 행이 500 미만이다', locks_below(U, 500))])

b.nt('작업 큐 10건 집기가 25만 행을 잠근다',
     f'결제 확인 워커가 처리할 주문 10건을 잠그며 가져갑니다. 워커가 둘만 돌아도 서로 기다리고, 그동안 B 상태 주문의 모든 수정이 멈춥니다.\n\n```sql\n{F};\n```\n\n'
     '이 문장은 **바꾸지 않고** 인덱스를 **더해서**, 이 문장이 잠그는 행을 **100 미만**으로 줄이세요. 가져가는 10건은 지금과 같아야 하고, `ix_status` 는 지우지 않습니다.',
     'EXPLAIN 의 Extra 를 보세요. 정렬(filesort)을 하려면 B 주문 12만5천 건을 모두 읽어야 하고, FOR UPDATE 는 읽은 행을 모두 잠급니다. 인덱스 순서가 ORDER BY 와 같으면 앞에서 10건만 읽고 멈춥니다.',
     "mariadb shop -e \"EXPLAIN " + F.replace('"', '\\"') + "\"   # range ix_status + Using filesort\n"
     "mariadb shop -e \"CREATE INDEX ix_status_created ON orders (status, created_at)\"\n"
     "mariadb shop -e \"EXPLAIN " + F.replace('"', '\\"') + "\"   # ref ix_status_created, 정렬 없음\n"
     "mariadb shop -e \"START TRANSACTION; " + F.replace('"', '\\"') + "; DO SLEEP(0.3); SELECT trx_rows_locked FROM information_schema.INNODB_TRX WHERE trx_mysql_thread_id = CONNECTION_ID(); ROLLBACK;\"   # 약 20\n"
     "# 보조 인덱스 뒤에 PK(id)가 붙어 있어 (status, created_at) 만으로 ORDER BY created_at, id 순서가 된다",
     SETUP(BASE, f"mariadb -N shop -e {shq(F_PLAIN)} | md5sum > {REF}/f; mariadb -N shop -e {shq(SUM_ORDERS)} > {REF}/sum"),
     [chk('데이터가 그대로다', SAME_DATA),
      chk('ix_status 가 그대로 있다', KEEP_IX),
      chk('가져가는 10건이 같다', f"[ -s {REF}/f ] && mariadb -N shop -e {shq(F_PLAIN)} 2>/dev/null | md5sum | cmp -s - {REF}/f"),
      chk('FOR UPDATE 가 잠그는 행이 100 미만이다', locks_below(F, 100))])

b.choice('인덱스를 더했는데도 잠금이 그대로라면',
         '문제 1 에서 누군가 `(amount, status)` 순서로 인덱스를 만들었습니다. 이 인덱스로 `WHERE status = \'E\' AND amount < 100` 을 읽는다면 잠그는 범위는 어떻게 될까요?',
         '결합 인덱스에서 앞 열이 범위 조건이면 뒤 열로는 구간을 좁히지 못합니다. 잠그는 범위는 지나간 인덱스 항목입니다.',
         ['(status, amount) 와 똑같이 52행 근처만 잠근다. 열 순서는 락과 관계없다',
          'amount < 100 인 모든 상태의 항목을 지나가므로 E 가 아닌 주문까지 잠근다',
          'amount 가 앞이면 인덱스를 쓸 수 없어 표 전체를 잠근다',
          'status 가 등치 조건이므로 옵티마이저가 열 순서를 바꿔 읽어 잠금이 줄어든다'],
         1,
         '`(amount, status)` 에서는 amount < 100 이 첫 열의 범위라, amount 가 0~99 인 모든 상태의 항목 5014개를 지나가며 status 를 확인하고, 지나간 항목을 잠급니다(이 인덱스를 강제해 재 보니 52행을 바꾸며 trx_rows_locked 10034, ix_status 만 있을 때와 비슷). '
         '그래서 E 가 아닌 주문(다른 업무가 쓰는 행)까지 막을 수 있습니다. 등치 조건 열을 앞에, 범위 열을 뒤에 두는 인덱스 액세스 단원의 규칙이 읽는 양뿐 아니라 잠그는 양에도 그대로 적용됩니다.')

b.fill('기다리지 않고 남은 일감만',
       '워커가 여럿일 때 서로 잠근 행을 기다리지 않고 남은 행만 가져가게 합니다. 빈칸을 채우세요.',
       'MariaDB 10.6 부터 쓸 수 있는, 잠긴 행을 건너뛰는 FOR UPDATE 옵션입니다. 정렬 열과 같은 인덱스가 없으면 이 옵션도 많은 행을 지나며 확인합니다.',
       "SELECT id FROM orders WHERE status = 'B'\nORDER BY created_at, id LIMIT 10\nFOR UPDATE {0};\n-- 인덱스: ({1}, created_at)",
       ['SKIP LOCKED', 'NOWAIT', 'WAIT 0', 'status', 'id', 'created_at'], [0, 3],
       '`FOR UPDATE SKIP LOCKED` 는 다른 트랜잭션이 잠근 행을 건너뛰고 다음 행을 가져와, 워커끼리 기다리지 않습니다(MariaDB 10.6 부터). `NOWAIT`·`WAIT 0` 은 잠긴 행을 만나면 바로 오류를 냅니다. '
       '`(status, created_at)` 인덱스가 있어야 정렬 없이 앞에서부터 읽으며 잠긴 행만 건너뛰고 10건에서 멈춥니다. 인덱스가 없으면 정렬하려고 B 주문 전체를 읽어야 해서 건너뛰기의 효과가 줄어듭니다.')

if __name__ == '__main__':
    preview(b)
