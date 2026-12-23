import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put, save_ref, same_result, plan_has, reads_below, one_select, REF
# 세트 1607: 인덱스 구조를 이용한 접근 (SQL 튜닝 단원 172, 1606 뒤). docs/specs/spec_sql_tuning_category.md
# etude-linux-db(MariaDB 10.6.23), sqlt_lab.SHOP 에서 잰 값(2026-12-17):
#  1 phone LIKE '%9772046' → customers ALL 5만 / 뒤집은 가상 열 phone_rev + 인덱스, phone_rev LIKE '6402779%' → range, 결과 같음
#  2 SELECT status, MAX(created_at) ... GROUP BY status: ix_status 만 있으면 표 전체 / (status, created_at) 인덱스면 range "Using index for group-by", Handler 합 27
# 데이터베이스 분야 747 은 생성 열을 "계산식 조건" 에 쓰고, 이 세트는 뒤에서 일치 검색(LIKE '%...')을 앞에서 일치로 바꾸는 데 쓴다.
# 506 의 GROUP BY 문제는 Using temporary 없애기이고, 이 세트는 그룹마다 끝값 하나만 읽는 루스 인덱스 스캔(읽은 행 수)이다.

Q1 = "SELECT id, name FROM customers WHERE phone LIKE '%9772046'"
Q2 = "SELECT status, MAX(created_at) FROM orders GROUP BY status"
Q2_REF = f"{REF}/q2"

b = SetBuilder(1607, '인덱스 구조를 이용하기: 뒤에서 일치 검색을 앞에서 일치로, 그룹마다 끝값만 읽는 루스 스캔',
               '인덱스는 값이 정렬된 트리라서 "앞부분이 같은 것"과 "정렬된 끝값"을 빨리 찾습니다. 전화번호 뒷자리 검색처럼 뒤에서 일치하는 LIKE 는 값을 뒤집은 열에 인덱스를 두어 앞에서 일치로 바꾸고, '
               '상태별 최근 주문 시각처럼 그룹마다 최댓값 하나만 필요한 쿼리는 그룹 열과 값 열을 이은 인덱스로 그룹마다 한 항목만 읽게(루스 인덱스 스캔) 만듭니다.',
               'linux-db', 'SQL 튜닝', 172, 30, '🔁',
               [{"title": "생성 열", "url": "https://mariadb.com/kb/en/generated-columns/"},
                {"title": "GROUP BY 최적화", "url": "https://mariadb.com/kb/en/group-by/"},
                {"title": "LIKE", "url": "https://mariadb.com/kb/en/like/"}], 1607)
b.use_case = '전화번호 뒷자리·주문번호 끝자리 검색이나 그룹별 최신값 조회가 표 전체를 읽을 때 인덱스 구조에 맞게 바꿀 때'

b.nt('전화번호 뒷자리 검색을 인덱스로',
     f'고객 표 `shop.customers`(5만 행)에서 상담원이 전화번호 **뒷자리**로 고객을 찾습니다. 쿼리는 `~/tune/q1.sql` 에 있습니다.\n\n```sql\n{Q1};\n```\n\n'
     '앞에 `%` 가 있어 인덱스를 만들어도 표 전체를 읽습니다. 고객 표에 **열과 인덱스를 더해서**, `~/tune/q1.sql` 을 같은 결과를 내면서 새 인덱스를 **range** 로 읽는 쿼리로 바꾸세요. 기존 열(phone)의 값은 그대로 둡니다.',
     '인덱스는 앞에서부터 비교합니다. 문자열을 거꾸로 뒤집으면 "끝이 같다"가 "시작이 같다"로 바뀝니다. 값을 따로 저장하지 않고 식으로 계산되는 열도 인덱스를 둘 수 있습니다.',
     "mariadb shop -e \"ALTER TABLE customers ADD COLUMN phone_rev VARCHAR(20) AS (REVERSE(phone)) VIRTUAL, ADD INDEX ix_phone_rev (phone_rev)\"\n"
     "cat > ~/tune/q1.sql <<'EOF'\nSELECT id, name FROM customers WHERE phone_rev LIKE '6402779%';\nEOF\n"
     "mariadb shop -e \"EXPLAIN $(cat ~/tune/q1.sql)\"   # type=range, key=ix_phone_rev\n"
     "# '9772046' 을 뒤집으면 '6402779'. 앱에서는 REVERSE('9772046') 처럼 검색어도 뒤집어 넘긴다\n"
     "# VIRTUAL 열은 행에 값을 저장하지 않아 표를 복사하지 않고, 인덱스만 새로 만든다",
     SETUP(SHOP + ANALYZED('orders', 'customers'), save_ref('q1', Q1)) + '; ' + put('/root/tune/q1.sql', Q1 + ';\n'),
     [chk('q1.sql 이 SELECT 한 문장이다', one_select('/root/tune/q1.sql')),
      chk('phone 값은 그대로다', "[ \"$(mariadb -N shop -e \"SELECT phone FROM customers WHERE id = 1234\")\" = '01009772046' ]"),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q1.sql', 'q1')),
      chk('customers 의 새 인덱스를 range 로 읽는다', plan_has('/root/tune/q1.sql', '$3=="customers" && $4=="range" && $6!="NULL" && $6!=""')),
      chk('실제로 읽은 행이 100 미만이다', reads_below('/root/tune/q1.sql', 100))])

b.nt('상태별 최근 주문 시각: 그룹마다 한 항목만',
     f'대시보드가 1분마다 아래 쿼리를 돌립니다. 앱 코드에 박혀 있어 **쿼리는 바꿀 수 없습니다**.\n\n```sql\n{Q2};\n```\n\n'
     '`orders`(50만 행)에는 `ix_status (status)` 가 있는데도 매번 표를 다 읽습니다. 인덱스를 **하나 더 만들어** 이 쿼리가 실제로 읽는 행(Handler_read 합)을 **100 미만**으로 줄이세요. 결과는 그대로여야 합니다. 쿼리는 확인용으로 `~/tune/q2.sql` 에 있습니다.',
     'status 로 그룹을 나눈 뒤 각 그룹에서 created_at 의 가장 큰 값 하나만 필요합니다. 인덱스에서 같은 status 안에 created_at 이 정렬되어 있다면 그룹마다 어디만 보면 될까요? EXPLAIN 의 Extra 에 무엇이 나오는지 보세요.',
     "cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q2.sql)\"    # ix_status 는 created_at 이 없어 표를 읽어야 한다\n"
     "mariadb shop -e \"CREATE INDEX ix_status_created ON orders (status, created_at)\"\n"
     "mariadb shop -e \"EXPLAIN $(cat q2.sql)\"    # type=range, Extra: Using index for group-by (루스 인덱스 스캔)\n"
     "mariadb shop -e \"FLUSH STATUS; $(cat q2.sql) SHOW SESSION STATUS LIKE 'Handler_read%';\"   # 합 수십: 그룹(5개)마다 끝 항목만 찾아간다",
     SETUP(SHOP + "CREATE INDEX ix_status ON orders (status); " + ANALYZED('orders', 'customers'),
           f"mariadb -N shop -e {chr(34)}{Q2}{chr(34)} | md5sum > {Q2_REF}") + '; ' + put('/root/tune/q2.sql', Q2 + ';\n'),
     [chk('결과가 그대로다', f"[ -s {Q2_REF} ] && mariadb -N shop -e {chr(34)}{Q2}{chr(34)} 2>/dev/null | md5sum | cmp -s - {Q2_REF}"),
      chk('Using index for group-by 로 읽는다', f"mariadb -N shop -e {chr(34)}EXPLAIN {Q2}{chr(34)} 2>/dev/null | grep -q 'Using index for group-by'"),
      chk('쿼리가 실제로 읽은 행이 100 미만이다',
          f"n=\"$(mariadb -N shop -e \"FLUSH STATUS; {Q2}; SELECT SUM(VARIABLE_VALUE) FROM information_schema.SESSION_STATUS WHERE VARIABLE_NAME LIKE 'HANDLER_READ%'\" 2>/dev/null | tail -1)\"; [ -n \"$n\" ] && [ \"$n\" -lt 100 ]")])

b.choice('루스 인덱스 스캔이 안 되는 경우',
         '인덱스 `(status, created_at)` 로 `SELECT status, MAX(created_at) FROM orders GROUP BY status` 는 그룹마다 한 항목만 읽었습니다. 아래 중 **그룹마다 한 항목만 읽는 방식으로 끝낼 수 없는** 쿼리는?',
         '그룹 안에서 정렬된 인덱스의 끝 한 항목으로 답을 알 수 있는지 보세요. 모든 항목을 봐야 하는 집계도 있습니다.',
         ['SELECT status, MIN(created_at) FROM orders GROUP BY status',
          'SELECT status, COUNT(DISTINCT created_at) FROM orders GROUP BY status',
          'SELECT status, MAX(created_at) FROM orders WHERE status IN (\'D\', \'E\') GROUP BY status',
          'SELECT DISTINCT status FROM orders'],
         1,
         'MIN·MAX 는 그룹 안의 처음·끝 항목 하나로 답이 나오고, DISTINCT status 는 그룹마다 첫 항목만 보면 됩니다. 그룹 열에 등치·IN 조건이 있어도 됩니다. '
         'COUNT(DISTINCT created_at) 는 그룹 안의 서로 다른 값을 모두 세야 해서 항목을 다 읽어야 합니다. EXPLAIN 에는 `Using index for group-by (scanning)` 으로 나오고 rows 가 약 50만입니다(그룹마다 한 항목이 아니라 모두 훑는다는 뜻). SUM·AVG 도 그룹의 모든 항목이 필요합니다. Oracle 에서는 비슷한 접근이 INDEX FULL SCAN (MIN/MAX) 이나 INDEX SKIP SCAN 으로 나타납니다.')

b.fill('뒤에서 일치를 앞에서 일치로',
       '주문 메모(memo) 끝 네 자리로 찾는 화면을 인덱스로 받치려 합니다. 가상 열과 쿼리를 완성하세요.',
       '저장하지 않고 읽을 때 계산되는 생성 열의 종류와, 문자열을 거꾸로 만드는 함수입니다.',
       "ALTER TABLE orders ADD COLUMN memo_rev VARCHAR(40) AS ({0}(memo)) {1},\n  ADD INDEX ix_memo_rev (memo_rev);\nSELECT id FROM orders WHERE memo_rev LIKE CONCAT(REVERSE('1234'), '%');",
       ['REVERSE', 'SUBSTR', 'RIGHT', 'VIRTUAL', 'STORED', 'PERSISTENT INDEX'], [0, 3],
       '`REVERSE(memo)` 를 담은 열에 인덱스를 두면 `memo LIKE \'%1234\'`(뒤에서 일치)를 `memo_rev LIKE \'4321%\'`(앞에서 일치)로 바꿔 range 로 찾습니다. '
       '`VIRTUAL` 은 값을 행에 저장하지 않아 열 추가가 표 복사 없이 끝나고(인덱스에는 값이 저장됨), `STORED` 는 행에 저장해 표를 다시 씁니다. `RIGHT(memo, 4)` 열도 끝 네 자리 고정 검색에는 쓸 수 있지만 자릿수가 바뀌면 다시 만들어야 합니다. Oracle 에서는 `REVERSE` 함수 기반 인덱스로 같은 일을 합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''mariadb shop -e "ALTER TABLE customers ADD COLUMN phone_rev VARCHAR(20) AS (REVERSE(phone)) VIRTUAL, ADD INDEX ix_phone_rev (phone_rev)"

# 뒤집은 열에서는 뒷자리가 앞에 오므로 % 를 뒤에 둘 수 있다. 9772046 을 뒤집으면 6402779 다
```edit /root/tune/q1.sql
-SELECT id, name FROM customers WHERE phone LIKE '%9772046';
+SELECT id, name FROM customers WHERE phone_rev LIKE '6402779%';
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q1.sql)"   # type=range, key=ix_phone_rev

# '9772046' 을 뒤집으면 '6402779'. 앱에서는 REVERSE('9772046') 처럼 검색어도 뒤집어 넘긴다
# VIRTUAL 열은 행에 값을 저장하지 않아 표를 복사하지 않고, 인덱스만 새로 만든다''',
})

if __name__ == '__main__':
    preview(b)
