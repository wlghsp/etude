import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put, save_ref, same_result, plan_has, reads_below, one_select, shq, REF, WORKLOAD
# 세트 1618: 튜닝 종합 사례 1 — 느린 쿼리 로그로 범인 찾기 (SQL 튜닝 단원 178, 첫 세트). docs/specs/spec_sql_tuning_category.md
# 문제마다 setup 이 앱처럼 문장들을 돌려 느린 쿼리 로그(long_query_time=0, log_slow_verbosity=query_plan)를 남기고 ~/tune/slow.log 로 복사한다(sqlt_lab.WORKLOAD).
# etude-linux-db(MariaDB 10.6.23), sqlt_lab.SHOP 에서 잰 값(2026-12-17):
#  1 고객별 주문 조회 50번(cust_id 인덱스 없음) → mariadb-dumpslow -s e 첫 줄, Rows_examined 500000 씩 합 2450만. 50번 가운데 1번은 세션의 첫 문장이라 로그에 use shop; SET timestamp 줄이 붙어 dumpslow 가 다른 꼴로 묶는다 / ix_cust 뒤 Handler 합 수십
#  2 화면 한 번에 고객 981명 각각의 주문 조회(N+1) → dumpslow Count: 981 / 한 번의 조인(c ref 981 → o ref ix_cust, 정렬 포함)으로 바꾸면 Handler 합 31394
#  3 phone(VARCHAR, 인덱스 있음)을 숫자 상수로 비교 → EXPLAIN type=index 5만, 로그 Rows_examined 50000 / 문자열 상수면 ref, Handler 합 2
# 데이터베이스 분야 962(performance_schema digest)·505(형 변환으로 못 쓰는 인덱스, 개념)와 달리 로그에서 범인을 찾아 고치는 흐름을 연습한다.

Q1_PROBE = "SELECT id, status, amount FROM orders WHERE cust_id = 1850 ORDER BY id"
W1 = ([f"SELECT id, status, amount FROM orders WHERE cust_id = {i * 37} ORDER BY id" for i in range(1, 51)]
      + [f"SELECT id, name FROM customers WHERE id = {i}" for i in range(1, 201)]
      + ["SELECT status, COUNT(*) FROM orders GROUP BY status"]
      + [f"SELECT COUNT(*) FROM orders WHERE status = 'E' AND created_at >= '2026-12-0{i % 9 + 1}'" for i in range(20)])
G_IDS = [i for i in range(50000) if i % 17 == 1 and i % 3 == 0]  # region='r1' AND grade='G'
W2 = (["SELECT id FROM customers WHERE region = 'r1' AND grade = 'G' ORDER BY id"]
      + [f"SELECT id, amount FROM orders WHERE cust_id = {c} ORDER BY id" for c in G_IDS]
      + [f"SELECT id, name FROM customers WHERE id = {i}" for i in range(1, 51)])
Q2_REF = ("SELECT o.cust_id, o.id, o.amount FROM customers c JOIN orders o ON o.cust_id = c.id "
          "WHERE c.region = 'r1' AND c.grade = 'G' ORDER BY o.cust_id, o.id")
Q3_BAD = "SELECT id, name, grade FROM customers WHERE phone = 01009772046"
W3 = ([Q3_BAD] * 100 + [f"SELECT id, name FROM customers WHERE id = {i}" for i in range(1, 101)]
      + [f"SELECT id, amount FROM orders WHERE id = {i * 101}" for i in range(1, 51)])
Q3_GOOD = "SELECT id, name, grade FROM customers WHERE phone = '01009772046'"

b = SetBuilder(1618, '튜닝 종합 사례 1: 느린 쿼리 로그로 범인 찾기 — 가장 많이 읽는 쿼리, 981번 도는 쿼리, 인덱스를 못 타는 비교',
               '실제 튜닝은 "어느 쿼리를 고칠지" 찾는 데서 시작합니다. 서버가 남긴 느린 쿼리 로그를 mariadb-dumpslow 로 모아 보면 한 번은 빠르지만 수천 번 도는 쿼리, 매번 표 전체를 읽는 쿼리가 드러납니다. '
               '문제마다 앱이 한동안 돈 뒤의 로그가 ~/tune/slow.log 에 있습니다. 로그에서 범인을 찾아 인덱스나 쿼리로 고칩니다.',
               'linux-db', 'SQL 튜닝', 178, 10, '🕵️',
               [{"title": "느린 쿼리 로그", "url": "https://mariadb.com/kb/en/slow-query-log-overview/"},
                {"title": "mariadb-dumpslow", "url": "https://mariadb.com/kb/en/mariadb-dumpslow/"},
                {"title": "log_slow_verbosity", "url": "https://mariadb.com/kb/en/slow-query-log-extended-statistics/"}], 1618)
b.use_case = '서버가 느리다는 말만 있을 때 느린 쿼리 로그에서 고칠 쿼리를 골라 고치고 효과를 확인할 때'

b.nt('읽은 행 합이 가장 큰 쿼리',
     '주문 서비스가 한동안 돈 뒤의 느린 쿼리 로그가 `~/tune/slow.log` 에 있습니다(모든 쿼리를 남기도록 long_query_time=0). '
     '로그를 모아 **읽은 행(Rows_examined)의 합이 가장 큰 쿼리 꼴**을 찾고, `shop` 에 **인덱스 하나**를 만들어 그 꼴의 쿼리가 한 번에 읽는 행(Handler_read 합)을 **100 미만**으로 줄이세요. '
     '채점은 그 꼴의 쿼리 하나(고객 번호만 다름)를 실행해 봅니다.',
     '`mariadb-dumpslow -s e ~/tune/slow.log | head` 는 같은 꼴(숫자·문자열을 N·S 로 바꾼 것)끼리 묶어 Rows_examined 합이 큰 순서로 보여 줍니다(`--help` 에 정렬 기준 목록). 괄호 안이 합, 앞이 평균입니다. '
     '로그의 `# Full_scan: Yes` 줄도 단서입니다.',
     "mariadb-dumpslow -s e ~/tune/slow.log | head -8\n"
     "# Count: 49  ... Rows_examined=500000.0 (24500000) ...\n#   SELECT id, status, amount FROM orders WHERE cust_id = N ORDER BY id\n"
     "mariadb shop -e \"SHOW INDEX FROM orders\"          # cust_id 인덱스가 없다\n"
     "mariadb shop -e \"CREATE INDEX ix_cust ON orders (cust_id)\"\n"
     "mariadb shop -e \"FLUSH STATUS; SELECT id, status, amount FROM orders WHERE cust_id = 1850 ORDER BY id; SHOW SESSION STATUS LIKE 'Handler_read%';\"   # 합 약 10\n"
     "# 한 번 도는 GROUP BY 집계(50만)보다 50번 도는 고객별 조회의 합(2500만)이 훨씬 크다. Count 49 와 1 로 나뉜 것은 첫 문장의 로그 머리 줄 때문",
     SETUP(SHOP + ANALYZED('orders', 'customers'), save_ref('q1', Q1_PROBE) + '; ' + WORKLOAD(W1)),
     [chk('slow.log 가 남아 있다', "[ -s /root/tune/slow.log ]"),
      chk('고객별 주문 조회의 결과가 그대로다',
          f"[ -s {REF}/q1 ] && mariadb -N --default-character-set=utf8mb4 shop -e {shq(Q1_PROBE)} 2>/dev/null | md5sum | cmp -s - {REF}/q1"),
      chk('고객별 주문 조회가 읽는 행이 100 미만이다',
          f"n=\"$(mariadb -N shop -e {shq('FLUSH STATUS; ' + Q1_PROBE + '; SELECT SUM(VARIABLE_VALUE) FROM information_schema.SESSION_STATUS WHERE VARIABLE_NAME LIKE ' + chr(34) + 'HANDLER_READ%' + chr(34))} 2>/dev/null | tail -1)\" && [ -n \"$n\" ] && [ \"$n\" -lt 100 ]")])

b.nt('981번 도는 쿼리 하나로 묶기',
     '고객 목록 화면 하나를 열 때마다 느려집니다. 화면을 한 번 연 뒤의 로그가 `~/tune/slow.log` 에 있습니다. 한 번 실행은 빠른데 **많이 도는 쿼리**를 찾고, '
     '화면이 그 쿼리들로 가져오던 행을 **한 번의 SELECT** 로 가져오도록 `~/tune/q2.sql` 을 쓰세요. 열은 `cust_id, id, amount` 순서이고 `cust_id, id` 순으로 정렬합니다. '
     '실제로 읽는 행(Handler_read 합)은 **5만 미만**이어야 합니다(표 전체를 읽는 조인이면 50만이 넘습니다).',
     '`mariadb-dumpslow -s c` 는 실행 횟수(Count) 순입니다. 그 쿼리에 들어간 고객 번호는 어디서 왔을까요? 로그에서 그 쿼리 바로 앞에 한 번 실행된 쿼리를 보세요(앱이 고객 목록을 먼저 읽고 한 명씩 주문을 물었습니다).',
     "mariadb-dumpslow -s c ~/tune/slow.log | head -8\n"
     "# Count: 981 ... SELECT id, amount FROM orders WHERE cust_id = N ORDER BY id\n"
     "# Count: 1   ... SELECT id FROM customers WHERE region = 'S' AND grade = 'S' ORDER BY id\n"
     "grep -m3 'FROM customers WHERE region' ~/tune/slow.log     # region = 'r1' AND grade = 'G'\n"
     "cat > ~/tune/q2.sql <<'EOF'\nSELECT o.cust_id, o.id, o.amount\nFROM customers c JOIN orders o ON o.cust_id = c.id\nWHERE c.region = 'r1' AND c.grade = 'G'\nORDER BY o.cust_id, o.id;\nEOF\n"
     "mariadb shop -e \"FLUSH STATUS; $(cat ~/tune/q2.sql) SHOW SESSION STATUS LIKE 'Handler_read%';\" | tail -8\n"
     "# 981번의 왕복(N+1)이 한 번으로 줄어든다. 네트워크 왕복·파싱·로그 기록도 981배에서 1배로",
     SETUP(SHOP + "CREATE INDEX ix_cust ON orders (cust_id); CREATE INDEX ix_region_grade ON customers (region, grade); " + ANALYZED('orders', 'customers'),
           save_ref('q2', Q2_REF) + '; ' + WORKLOAD(W2)),
     [chk('q2.sql 이 SELECT 한 문장이다', one_select('/root/tune/q2.sql')),
      chk('981번 가져오던 행과 같다', same_result('/root/tune/q2.sql', 'q2')),
      chk('실제로 읽은 행이 5만 미만이다', reads_below('/root/tune/q2.sql', 50000))])

b.nt('인덱스가 있는데 Full_scan: Yes',
     '고객 센터의 "전화번호로 고객 찾기"가 느리다는 신고입니다. 로그가 `~/tune/slow.log` 에 있습니다. `customers.phone` 에는 인덱스가 **이미 있습니다**. '
     '로그에서 그 쿼리를 찾아 왜 표 전체를 읽는지 확인하고, 같은 고객을 찾으면서 인덱스로 읽는 쿼리를 `~/tune/q3.sql` 에 쓰세요(인덱스는 바꾸지 않습니다). 읽는 행은 **10 미만**이어야 합니다.',
     '로그에서 `Full_scan: Yes` 인 쿼리의 WHERE 를 보세요. phone 열의 자료형은 `SHOW CREATE TABLE customers` 로 볼 수 있습니다. 문자열 열을 숫자와 비교하면 어느 쪽이 바뀔까요?',
     "grep -A3 'Full_scan: Yes' ~/tune/slow.log | grep -m1 'phone'\n"
     "# SELECT id, name, grade FROM customers WHERE phone = 01009772046   ← 따옴표 없는 숫자\n"
     "mariadb shop -e \"EXPLAIN SELECT id, name, grade FROM customers WHERE phone = 01009772046\"   # type=index 5만\n"
     "cat > ~/tune/q3.sql <<'EOF'\nSELECT id, name, grade FROM customers WHERE phone = '01009772046';\nEOF\n"
     "mariadb shop -e \"EXPLAIN $(cat ~/tune/q3.sql)\"   # ref ix_phone\n"
     "# 문자열 열을 숫자와 비교하면 행마다 phone 을 숫자로 바꿔 비교해 인덱스 순서를 쓸 수 없다. 앱이 값을 문자열로 넘기게 고친다",
     SETUP(SHOP + "CREATE INDEX ix_phone ON customers (phone); " + ANALYZED('orders', 'customers'),
           save_ref('q3', Q3_BAD) + '; ' + WORKLOAD(W3)),
     [chk('q3.sql 이 SELECT 한 문장이다', one_select('/root/tune/q3.sql')),
      chk('인덱스를 바꾸지 않았다',
          "[ \"$(mariadb -N shop -e \"SELECT GROUP_CONCAT(CONCAT(TABLE_NAME, '.', INDEX_NAME, '.', COLUMN_NAME) ORDER BY TABLE_NAME, INDEX_NAME, SEQ_IN_INDEX) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA='shop'\")\" = 'customers.ix_phone.phone,customers.PRIMARY.id,orders.PRIMARY.id' ]"),
      chk('같은 고객을 찾는다', same_result('/root/tune/q3.sql', 'q3')),
      chk('customers 를 인덱스로 찾는다(ref)', plan_has('/root/tune/q3.sql', '$4=="ref" || $4=="const"')),
      chk('실제로 읽은 행이 10 미만이다', reads_below('/root/tune/q3.sql', 10))])

b.choice('로그를 무엇으로 정렬해 볼까',
         '문제 1 의 로그를 `mariadb-dumpslow` 로 정렬하는 기준을 고릅니다. 고객별 주문 조회(50번, 한 번에 50만 행)와 고객 PK 조회(200번, 한 번에 1행)가 섞여 있습니다. 서버 부담이 가장 큰 쿼리를 먼저 찾으려면?',
         '-s 뒤의 글자: c 는 횟수, t 는 시간 합, e 는 읽은 행 합, r 은 보낸 행 합, at 는 평균 시간입니다. 하나만 보면 놓치는 쿼리가 있습니다.',
         ['-s c 로 실행 횟수가 가장 많은 쿼리부터 본다. 많이 도는 쿼리가 대개 가장 무겁다',
          '-s t 나 -s e 로 합계가 큰 쿼리부터 보고, 횟수와 평균을 함께 읽는다',
          '-s at 로 평균 시간이 가장 긴 쿼리부터 본다. 한 번이 느린 쿼리가 범인이다',
          '정렬하지 않고 로그 끝부분만 본다. 최근 쿼리가 지금의 문제다'],
         1,
         '서버 부담은 "한 번의 비용 × 횟수"입니다. 합계(시간 합 t, 읽은 행 합 e)로 정렬하면 PK 조회 200번(합 200행)보다 고객별 조회 50번(합 2500만 행)이 위로 옵니다. 그 뒤 Count 와 평균을 보고 "한 번이 무거운가(인덱스·쿼리 문제), 너무 자주 도는가(N+1·캐시 문제)"를 가릅니다. '
         '횟수만 보면 가벼운 PK 조회가, 평균만 보면 하루 한 번 도는 리포트가 위로 와서 우선순위를 그르칩니다. 시간은 부하에 따라 흔들리므로 Rows_examined 합도 같이 봅니다. Oracle 에서는 AWR 의 SQL ordered by Elapsed Time·Gets 가 같은 역할입니다.')

b.fill('로그에 실행계획 요약까지 남기기',
       '느린 쿼리 로그에 쿼리마다 풀 스캔·정렬 여부까지 남기도록 설정하고, 읽은 행 합 순서로 상위 5개를 봅니다. 빈칸을 채우세요.',
       '로그에 남길 추가 정보를 정하는 변수와, mariadb-dumpslow 에서 상위 몇 개만 보는 옵션입니다.',
       "SET GLOBAL long_query_time = 0.5;\nSET GLOBAL {0} = 'query_plan';\nSET GLOBAL slow_query_log = 1;\n-- 셸에서\n-- mariadb-dumpslow -s e {1} 5 /var/log/mysql/slow.log",
       ['log_slow_verbosity', 'log_queries_not_using_indexes', 'slow_query_log_file', '-t', '-n', '-l'], [0, 3],
       '`log_slow_verbosity = query_plan` 이면 쿼리마다 `Full_scan`, `Filesort`, `Filesort_on_disk`, `Tmp_table_on_disk` 같은 줄이 붙어, 로그만 보고도 무엇이 문제인지 짐작할 수 있습니다(문제 3 의 Full_scan: Yes). '
       '`mariadb-dumpslow -s e -t 5` 는 읽은 행 합(e) 순으로 상위 5개 꼴만 보여 줍니다(r 은 보낸 행 합이라 결과가 작은 풀 스캔을 놓칩니다). long_query_time 을 0 으로 두면 모든 쿼리를 남겨 디스크를 빨리 채우므로(이 세트의 연습 로그가 그렇게 만든 것) 운영에서는 잠깐만 씁니다. `log_queries_not_using_indexes` 는 인덱스를 안 쓴 쿼리를 시간과 관계없이 남기는 별개 옵션입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    2: '''mariadb-dumpslow -s c ~/tune/slow.log | head -8
# Count: 981 ... SELECT id, amount FROM orders WHERE cust_id = N ORDER BY id
# Count: 1   ... SELECT id FROM customers WHERE region = 'S' AND grade = 'S' ORDER BY id
grep -m3 'FROM customers WHERE region' ~/tune/slow.log     # region = 'r1' AND grade = 'G'

# 로그의 981번을 조인 하나로 쓴다. 조건은 고객을 고르던 쿼리의 것을 그대로 옮긴다
```edit /root/tune/q2.sql
+SELECT o.cust_id, o.id, o.amount
+FROM customers c JOIN orders o ON o.cust_id = c.id
+WHERE c.region = 'r1' AND c.grade = 'G'
+ORDER BY o.cust_id, o.id;
```

mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q2.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -8

# 981번의 왕복(N+1)이 한 번으로 줄어든다. 네트워크 왕복·파싱·로그 기록도 981배에서 1배로''',
    3: '''grep -A3 'Full_scan: Yes' ~/tune/slow.log | grep -m1 'phone'
# SELECT id, name, grade FROM customers WHERE phone = 01009772046   ← 따옴표 없는 숫자
mariadb shop -e "EXPLAIN SELECT id, name, grade FROM customers WHERE phone = 01009772046"   # type=index 5만

# 전화번호를 따옴표로 감싼다
```edit /root/tune/q3.sql
+SELECT id, name, grade FROM customers WHERE phone = '01009772046';
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q3.sql)"   # ref ix_phone

# 문자열 열을 숫자와 비교하면 행마다 phone 을 숫자로 바꿔 비교해 인덱스 순서를 쓸 수 없다. 앱이 값을 문자열로 넘기게 고친다''',
})

if __name__ == '__main__':
    preview(b)
