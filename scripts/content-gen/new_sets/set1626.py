import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put, REF
# 세트 1626: 실행계획 읽기 실습 3 (SQL 튜닝 단원 170, 1602 뒤. 실습 비율 보강). docs/specs/spec_sql_tuning_category.md
# 데이터: sqlt_lab.SHOP + ix_status_created(status, created_at) + ix_cust + ix_created. etude-linux-db(MariaDB 10.6.23)에서 확인(2026-12-17):
#  1 ANALYZE UPDATE 는 문장을 실제로 실행한다 → 트랜잭션 안에서 재고 ROLLBACK. 기대값은 setup 이 같은 방법으로 재서 REF 에 둔다
#  2 SLEEP 을 끼운 느린 보고서를 setup 이 뒤에서 띄운다(행마다 0.3초, 1시간 넘게 돈다). SHOW EXPLAIN FOR 스레드 → o range ix_created, c eq_ref PRIMARY
#  3 (ix_status_created 없이) status='E' AND cust_id < 5000 AND created_at >= 12-01: o range ix_created rows 5만여, r_rows 26925, filtered 21.71 vs r_filtered 0.08 (예상이 크게 빗나감)
#    기대값은 setup 이 ANALYZE 로 재서 REF 에 둔다(학습자가 바꿀 수 있는 표에서 채점 때 다시 재지 않는다)

BASE = (SHOP + "CREATE INDEX ix_status_created ON orders (status, created_at); CREATE INDEX ix_cust ON orders (cust_id); "
        "CREATE INDEX ix_created ON orders (created_at); " + ANALYZED('orders', 'customers'))
U1 = "UPDATE orders SET memo = CONCAT(memo, '-x') WHERE status = 'E' AND amount < 1000"
SLOW = "SELECT COUNT(*) FROM orders o JOIN customers c ON c.id = o.cust_id WHERE o.created_at >= '2026-12-10' AND SLEEP(0.3) = 0"
BASE3 = SHOP + "CREATE INDEX ix_cust ON orders (cust_id); CREATE INDEX ix_created ON orders (created_at); " + ANALYZED('orders', 'customers')
J3 = "SELECT COUNT(*) FROM orders o WHERE o.status = 'E' AND o.cust_id < 5000 AND o.created_at >= '2026-12-01'"
MEMO_SUM = "mariadb -N shop -e 'SELECT SUM(CRC32(memo)) FROM orders'"

# 기대값 만들기 (setup 에서 실행, 결과는 REF 에만)
REF1 = (f"printf 'START TRANSACTION; ANALYZE {U1.replace(chr(39), chr(39) + chr(92) + chr(39) + chr(39))}; ROLLBACK;' | mariadb -N shop "
        f"| awk -F'\\t' '{{printf \"est %d\\nexamined %d\\n\", $9, $10}}' > {REF}/q1; "
        f"mariadb -N shop -e \"SELECT CONCAT('changed ', COUNT(*)) FROM orders WHERE status = 'E' AND amount < 1000\" >> {REF}/q1; {MEMO_SUM} > {REF}/memo")
SLOW_SH = ("#!/bin/sh\nmariadb shop -e \"" + SLOW + "\" >/dev/null 2>&1\n")
REF2 = (put(f'{REF}/slow.sh', SLOW_SH) + f"; setsid sh {REF}/slow.sh </dev/null >/dev/null 2>&1 & for i in 1 2 3 4 5 6 7 8 9 10; do sleep 1; "
        f"mariadb -N -e \"SELECT id FROM information_schema.PROCESSLIST WHERE command = 'Query' AND info LIKE 'SELECT COUNT(*) FROM orders o JOIN%'\" > {REF}/q2id; "
        f"[ -s {REF}/q2id ] && break; done")
REF3 = (f"mariadb -N shop -e \"ANALYZE {J3}\" | awk -F'\\t' '{{printf \"rows %s\\nr_rows %s\\nfiltered %s\\nr_filtered %s\\n\", $9, $10, $11, $12}}' > {REF}/q3")


def same_kv(path, ref, key):
    """학습자 파일과 기준 파일에서 key 의 값이 수로 같은지."""
    return (f"r=\"$(awk -v k='{key}' '$1==k {{print $2}}' {ref})\"; [ -n \"$r\" ] && "
            f"awk -v k='{key}' -v r=\"$r\" '$1==k {{n++; x=$2}} END {{exit !(n==1 && x+0==r+0)}}' {path} 2>/dev/null")


b = SetBuilder(1626, '실행계획 읽기 실습 3: 실제로 바꾸지 않고 UPDATE 재기, 돌고 있는 쿼리의 계획 보기, 예상과 실제 비교',
               '실행계획을 보는 도구를 운영에서 안전하게 쓰는 법을 익힙니다. 실행해 버리는 ANALYZE 로 UPDATE 를 재되 트랜잭션으로 되돌리고, '
               '이미 한 시간째 도는 보고서 쿼리의 계획을 그 스레드에서 직접 꺼내 본 뒤 멈추고, EXPLAIN 의 예상 행과 거르기 비율이 실제와 얼마나 어긋나는지 ANALYZE 로 확인합니다.',
               'linux-db', 'SQL 튜닝', 170, 40, '🩺',
               [{"title": "ANALYZE statement", "url": "https://mariadb.com/kb/en/analyze-statement/"},
                {"title": "SHOW EXPLAIN", "url": "https://mariadb.com/kb/en/show-explain/"},
                {"title": "KILL", "url": "https://mariadb.com/kb/en/kill/"}], 1626)
b.use_case = '운영 DB 에서 데이터는 건드리지 않고 UPDATE 의 영향 범위를 재거나, 지금 돌고 있는 느린 쿼리의 계획을 확인하고 멈출 때'

b.nt('바꾸지 않고 UPDATE 재기',
     f'배치 담당자가 아래 UPDATE 를 오늘 밤 돌리려 합니다. 실행 전에 얼마나 읽고 몇 행을 바꾸는지 알고 싶습니다.\n\n```sql\n{U1};\n```\n\n'
     '`ANALYZE` 를 앞에 붙이면 실제 읽은 행(r_rows)을 볼 수 있지만, **문장을 실제로 실행합니다**. 데이터를 바꾸지 않고 다음 세 값을 `/tmp/upd.txt` 에 적으세요.\n\n'
     '- `est N`: EXPLAIN 이 예상한 읽을 행(rows)\n- `examined N`: 실제로 읽은 행(r_rows, 정수로)\n- `changed N`: 이 UPDATE 가 바꿀 행 수\n\n'
     '`orders` 의 데이터는 끝까지 그대로여야 합니다.',
     'ANALYZE 를 트랜잭션 안에서 실행하고 바로 ROLLBACK 하면 실행 결과는 남지 않습니다. 바꿀 행 수는 같은 WHERE 로 COUNT(*) 를 세면 됩니다. EXPLAIN UPDATE 는 실행하지 않습니다.',
     f"mariadb shop -e \"EXPLAIN {U1}\"   # rows 가 예상\n"
     f"mariadb shop -e \"START TRANSACTION; ANALYZE {U1}; ROLLBACK;\"   # r_rows 가 실제. ROLLBACK 으로 되돌림\n"
     "est=$(mariadb -N shop -e \"EXPLAIN " + U1 + "\" | cut -f9)\n"
     "ex=$(mariadb -N shop -e \"START TRANSACTION; ANALYZE " + U1 + "; ROLLBACK;\" | cut -f10)\n"
     "ch=$(mariadb -N shop -e \"SELECT COUNT(*) FROM orders WHERE status = 'E' AND amount < 1000\")\n"
     "printf 'est %s\\nexamined %d\\nchanged %s\\n' \"$est\" \"${ex%.*}\" \"$ch\" > /tmp/upd.txt\ncat /tmp/upd.txt",
     SETUP(BASE, REF1),
     [chk('/tmp/upd.txt 에 세 줄이 있다', "[ \"$(grep -c . /tmp/upd.txt 2>/dev/null)\" = 3 ]"),
      chk('est 가 EXPLAIN 의 예상과 같다', same_kv('/tmp/upd.txt', f'{REF}/q1', 'est')),
      chk('examined 가 실제로 읽은 행과 같다', same_kv('/tmp/upd.txt', f'{REF}/q1', 'examined')),
      chk('changed 가 바뀔 행 수와 같다', same_kv('/tmp/upd.txt', f'{REF}/q1', 'changed')),
      chk('orders 의 데이터는 그대로다', f"[ \"$({MEMO_SUM})\" = \"$(cat {REF}/memo)\" ]")])

b.nt('한 시간째 도는 보고서',
     '누군가 띄운 보고서 쿼리가 서버에서 오래 돌고 있습니다. 끝나기를 기다리지 말고, **지금 돌고 있는 그 실행의 계획**을 확인하세요.\n\n'
     '1. `SHOW PROCESSLIST` 로 그 쿼리의 스레드 id 를 찾습니다.\n2. 그 스레드가 쓰고 있는 계획을 꺼내 봅니다.\n3. `/tmp/running.txt` 에 `id 스레드번호` 한 줄, 그리고 표 별칭마다 `별칭 쓰는인덱스` 를 한 줄씩(o, c) 적습니다.\n4. 확인이 끝나면 그 쿼리를 멈춥니다.',
     'MariaDB 에는 실행 중인 스레드의 계획을 보여 주는 `SHOW EXPLAIN FOR 스레드번호` 가 있습니다. 같은 쿼리를 새로 EXPLAIN 하면 그동안 통계가 바뀌어 다른 계획이 나올 수 있습니다. 쿼리만 멈추려면 `KILL QUERY`, 접속까지 끊으려면 `KILL` 입니다.',
     "mariadb -e \"SHOW PROCESSLIST\"\n"
     "id=$(mariadb -N -e \"SELECT id FROM information_schema.PROCESSLIST WHERE command = 'Query' AND info LIKE 'SELECT COUNT(*) FROM orders o JOIN%'\")\n"
     "mariadb shop -e \"SHOW EXPLAIN FOR $id\"   # o range ix_created, c eq_ref PRIMARY\n"
     "printf 'id %s\\no ix_created\\nc PRIMARY\\n' \"$id\" > /tmp/running.txt\n"
     "mariadb -e \"KILL $id\"\nmariadb -e \"SHOW PROCESSLIST\"",
     SETUP(BASE, REF2),
     [chk('/tmp/running.txt 의 id 가 그 보고서의 스레드다',
          f"r=\"$(cat {REF}/q2id)\"; [ -n \"$r\" ] && awk -v r=\"$r\" '$1==\"id\" {{n++; x=$2}} END {{exit !(n==1 && x+0==r+0)}}' /tmp/running.txt 2>/dev/null"),
      chk('o 가 쓰는 인덱스가 맞다', "awk '$1==\"o\" {n++; x=$2} END {exit !(n==1 && x==\"ix_created\")}' /tmp/running.txt 2>/dev/null"),
      chk('c 가 쓰는 인덱스가 맞다', "awk '$1==\"c\" {n++; x=$2} END {exit !(n==1 && x==\"PRIMARY\")}' /tmp/running.txt 2>/dev/null"),
      chk('보고서 쿼리가 더는 돌지 않는다',
          f"i=\"$(cat {REF}/q2id)\"; [ -n \"$i\" ] && [ \"$(mariadb -N -e \"SELECT COUNT(*) FROM information_schema.PROCESSLIST WHERE id = $i AND command = 'Query'\")\" = 0 ]")])

b.nt('예상이 얼마나 빗나갔나',
     f'다음 쿼리의 orders 줄에서 옵티마이저의 예상과 실제를 비교합니다.\n\n```sql\n{J3};\n```\n\n'
     '`ANALYZE` 로 실행해서 orders 줄의 네 값을 `/tmp/est.txt` 에 그대로 옮겨 적으세요.\n\n'
     '- `rows N` / `r_rows N`: 접근 방법으로 읽을 것이라 예상한 행 / 실제로 읽은 행\n- `filtered N` / `r_filtered N`: 그중 나머지 조건을 통과할 것이라 예상한 비율(%) / 실제 비율(%)',
     '`ANALYZE SELECT ...` 의 표 형식 출력에는 rows 옆에 r_rows, filtered 옆에 r_filtered 가 붙습니다. 예상 결과 행은 rows x filtered, 실제는 r_rows x r_filtered 로 어림합니다.',
     f"mariadb shop -e \"ANALYZE {J3}\"\n"
     f"mariadb -N shop -e \"ANALYZE {J3}\" | awk -F'\\t' '{{printf \"rows %s\\nr_rows %s\\nfiltered %s\\nr_filtered %s\\n\", $9, $10, $11, $12}}' > /tmp/est.txt\ncat /tmp/est.txt\n"
     "# 예상 결과는 만 2천여 행, 실제는 스무 행 남짓. 인덱스도 열 통계도 없는 status 조건의 선택도를 옵티마이저가 모른 채 어림했기 때문이다",
     SETUP(BASE3, REF3),
     [chk('/tmp/est.txt 에 네 줄이 있다', "[ \"$(grep -c . /tmp/est.txt 2>/dev/null)\" = 4 ]")]
     + [chk(f'{k} 가 실제 ANALYZE 출력과 같다', same_kv('/tmp/est.txt', f'{REF}/q3', k)) for k in ('rows', 'r_rows', 'filtered', 'r_filtered')])

b.choice('운영에서 ANALYZE UPDATE 를 그냥 실행하면',
         '문제 1 의 UPDATE 를 운영 DB 에서 트랜잭션 없이 `ANALYZE UPDATE ...` 로 실행했습니다(autocommit 켜짐). 어떻게 될까요?',
         'ANALYZE 는 EXPLAIN 과 달리 계획만 보여 주는 문장이 아닙니다.',
         ['UPDATE 가 실제로 실행·커밋되어 memo 가 바뀐 채 남는다',
          'ANALYZE 는 실행 계획만 계산하므로 데이터는 바뀌지 않는다',
          '바뀐 행은 ANALYZE 가 끝난 뒤 자동으로 되돌려진다',
          'UPDATE 문에는 ANALYZE 를 붙일 수 없어서 문법 오류가 난다'],
         0,
         '`ANALYZE 문장` 은 문장을 실제로 실행하면서 r_rows·r_filtered 같은 실제 값을 함께 보여 줍니다. autocommit 이면 UPDATE 가 그대로 커밋됩니다. 그래서 DML 을 잴 때는 `START TRANSACTION; ANALYZE ...; ROLLBACK;` 으로 감싸거나 복제본에서 잽니다. '
         'EXPLAIN UPDATE 는 실행하지 않고 예상만 보여 줍니다. Oracle 의 EXPLAIN PLAN 은 실행하지 않고, 실제 값을 보려면 GATHER_PLAN_STATISTICS 힌트로 실행한 뒤 DBMS_XPLAN.DISPLAY_CURSOR(ALLSTATS LAST)를 봅니다(DML 이면 역시 롤백이 필요합니다).')

b.fill('돌고 있는 쿼리의 계획을 보고 멈추기',
       '스레드 42 가 오래 돌고 있습니다. 그 실행의 계획을 보고, 접속은 남긴 채 쿼리만 멈춥니다. 빈칸을 채우세요.',
       '실행 중인 스레드의 계획을 보여 주는 MariaDB 명령, 그리고 쿼리만 끊는 KILL 의 형식입니다.',
       "{0} FOR 42;\nKILL {1} 42;",
       ['SHOW EXPLAIN', 'EXPLAIN', 'SHOW PROFILE', 'QUERY', 'CONNECTION', 'STATEMENT'], [0, 3],
       '`SHOW EXPLAIN FOR 스레드` 는 그 스레드가 지금 실행하고 있는 계획을 그대로 보여 줍니다(10.9 부터는 `EXPLAIN FOR CONNECTION` 도 같은 뜻). 같은 SQL 을 새로 EXPLAIN 하면 그사이 통계나 바인드 값이 달라 다른 계획이 나올 수 있습니다. '
       '`KILL QUERY 스레드` 는 실행 중인 문장만 멈추고 접속은 남기며, `KILL [CONNECTION] 스레드` 는 접속까지 끊습니다. Oracle 에서는 V$SQL_PLAN_MONITOR·DBMS_XPLAN.DISPLAY_CURSOR(sql_id) 로 실행 중인 계획을 보고, ALTER SYSTEM CANCEL SQL / KILL SESSION 으로 멈춥니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# EXPLAIN 은 실행하지 않는다. rows 칸이 est 다
mariadb shop -e "EXPLAIN UPDATE orders SET memo = CONCAT(memo, '-x') WHERE status = 'E' AND amount < 1000"

# ANALYZE 는 정말 바꾸므로 트랜잭션 안에서 돌리고 ROLLBACK 으로 되돌린다. r_rows 칸이 examined 다(소수점 아래는 버린다)
mariadb shop -e "START TRANSACTION; ANALYZE UPDATE orders SET memo = CONCAT(memo, '-x') WHERE status = 'E' AND amount < 1000; ROLLBACK;"

# 바꿀 행 수는 같은 조건으로 세면 된다
mariadb shop -e "SELECT COUNT(*) FROM orders WHERE status = 'E' AND amount < 1000"

printf 'est 5000\\nexamined 5000\\nchanged 506\\n' > /tmp/upd.txt''',
    2: EX + '''# Info 칸이 SELECT COUNT(*) FROM orders o JOIN … 인 줄의 Id 가 그 보고서다
mariadb -e "SHOW PROCESSLIST"

# 그 번호로 지금 쓰는 계획을 본다. table 칸이 별칭, key 칸이 쓰는 인덱스다
mariadb shop -e "SHOW EXPLAIN FOR 5"

printf 'id 5\\no ix_created\\nc PRIMARY\\n' > /tmp/running.txt

# 적은 뒤에 멈춘다
mariadb -e "KILL 5"
mariadb -e "SHOW PROCESSLIST"''',
    3: EX + '''mariadb shop -e "ANALYZE SELECT COUNT(*) FROM orders o WHERE o.status = 'E' AND o.cust_id < 5000 AND o.created_at >= '2026-12-01'"

# 표의 오른쪽에 있는 rows, r_rows, filtered, r_filtered 네 칸을 그대로 옮겨 적는다
printf 'rows 55976\\nr_rows 26925.00\\nfiltered 21.71\\nr_filtered 0.08\\n' > /tmp/est.txt

# 예상으로는 rows × filtered 만큼 남는데 실제는 스무 행 남짓이다. status 에는 인덱스도 열 통계도 없어 옵티마이저가 어림했기 때문이다''',
})

if __name__ == '__main__':
    preview(b)
