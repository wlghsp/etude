import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put
# 세트 1602: 여러 줄짜리 실행계획 읽기 (SQL 튜닝 단원 170, 1601 뒤). docs/specs/spec_sql_tuning_category.md
# 데이터베이스 분야 505·506(함수로 감싼 열, 형 변환, 복합 인덱스, ANALYZE 전후 비교)과 겹치지 않게 "한 줄 계획"이 아니라
# 조인·서브쿼리가 있는 계획에서 읽는 순서, 안쪽 표를 몇 번 찾아갔는지(r_loops), 서브쿼리 줄의 select_type, 조건이 붙는 단계를 읽는다.
# 인덱스 가공·형 변환·결합 인덱스 열 순서는 단원 172(인덱스 액세스), 조인 방식 고르기는 173, 서브쿼리 변환은 174 에서 고친다.
# 기대값은 etude-linux-db(MariaDB 10.6.23), sqlt_lab.SHOP + ix_cust, ix_cust_status_created 에서 잰 값(2026-12-17):
#  j1: c ALL(50000, r_filtered 1.962) → o ref ix_cust, r_loops 981, r_rows 10 (예상 rows 4)
#  j2: o range PRIMARY(100) → c eq_ref PRIMARY
#  s1: 2 DEPENDENT SUBQUERY o2 / s2: 2 MATERIALIZED orders + <subquery2> eq_ref
#  k1: JSON key ix_cust, index_condition = cust_id between, attached_condition = status, memo

IDX = "CREATE INDEX ix_cust ON orders (cust_id); CREATE INDEX ix_cust_status_created ON orders (cust_id, status, created_at); "
BASE = SHOP + IDX + ANALYZED('orders', 'customers')
QF = {
    'j1.sql': "SELECT o.id, c.name FROM orders o JOIN customers c ON c.id = o.cust_id WHERE c.region = 'r3' AND c.grade = 'G';",
    'j2.sql': "SELECT o.id, c.name FROM customers c JOIN orders o ON o.cust_id = c.id WHERE o.id BETWEEN 1 AND 100;",
    's1.sql': "SELECT id, amount FROM orders o WHERE cust_id < 100 AND amount > (SELECT AVG(amount) FROM orders o2 WHERE o2.cust_id = o.cust_id);",
    's2.sql': "SELECT id, name FROM customers WHERE id IN (SELECT cust_id FROM orders WHERE status = 'E' AND amount < 50);",
    'k1.sql': "SELECT * FROM orders WHERE cust_id BETWEEN 100 AND 199 AND status = 'A' AND memo LIKE 'm1%';",
}


def S(*names):
    return SETUP(BASE) + '; ' + '; '.join(put(f'/root/tune/{n}', QF[n] + '\n') for n in names)


def line_is(path, regex):
    return f"grep -qE '^[[:space:]]*{regex}[[:space:]]*$' {path} 2>/dev/null"


b = SetBuilder(1602, '여러 줄 실행계획 읽기: 조인 순서, 안쪽 표를 찾아간 횟수, 서브쿼리 줄, 조건이 붙는 단계',
               '조인이나 서브쿼리가 있으면 실행계획이 여러 줄이 됩니다. FROM 에 쓴 순서와 실제로 읽는 순서가 다를 수 있고, 안쪽 표는 바깥 표의 행마다 다시 찾아갑니다. '
               '주문 50만 건 데이터로 조인의 드라이빙 표를 읽고, ANALYZE 의 r_loops 로 안쪽 표를 찾아간 횟수를 세고, 서브쿼리 줄의 select_type 으로 바깥 행마다 도는지 한 번만 도는지 가리고, JSON 계획에서 조건이 인덱스 단계와 표 단계 중 어디에 붙었는지 읽습니다.',
               'linux-db', 'SQL 튜닝', 170, 30, '🧩',
               [{"title": "EXPLAIN", "url": "https://mariadb.com/kb/en/explain/"},
                {"title": "ANALYZE FORMAT=JSON", "url": "https://mariadb.com/kb/en/analyze-format-json/"},
                {"title": "서브쿼리 최적화", "url": "https://mariadb.com/kb/en/subquery-optimizations/"}], 1602)
b.use_case = '조인·서브쿼리가 섞인 느린 쿼리에서 어느 표부터 읽는지, 어느 단계가 몇 번 반복되는지 실행계획으로 짚어 낼 때'

b.nt('FROM 에 쓴 순서와 실제로 읽는 순서',
     '`~/tune/j1.sql` 과 `~/tune/j2.sql` 은 주문(`orders o`)과 고객(`customers c`)을 조인합니다. 두 쿼리를 EXPLAIN 해서, 각각 **먼저 읽는 표(드라이빙 표)** 와 **그 행마다 찾아가는 표**의 별칭을 순서대로 `/tmp/order.txt` 에 적으세요.\n\n'
     '형식: 한 줄에 `파일 먼저 나중` (예: `j9.sql x y`)',
     '표 형식 EXPLAIN 에서 같은 id 의 줄들이 어떤 순서로 나오는지 보세요. 쿼리에 쓴 순서는 옵티마이저가 바꿀 수 있습니다.',
     "cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat j1.sql)\"   # c(ALL, 고객 조건) → o(ref ix_cust)\n"
     "mariadb shop -e \"EXPLAIN $(cat j2.sql)\"   # o(range PRIMARY, id 100개) → c(eq_ref PRIMARY)\n"
     "# 조건으로 많이 걸러지는 표를 먼저 읽고, 그 행마다 조인 열의 인덱스로 다른 표를 찾는다. FROM 순서와는 상관없다\n"
     "printf 'j1.sql c o\\nj2.sql o c\\n' > /tmp/order.txt",
     S('j1.sql', 'j2.sql'),
     [chk('/tmp/order.txt 에 두 줄이 있다', "[ \"$(grep -c . /tmp/order.txt 2>/dev/null)\" = 2 ]"),
      chk('j1.sql: c 를 먼저 읽고 o 를 찾아간다', line_is('/tmp/order.txt', 'j1\\.sql[[:space:]]+c[[:space:]]+o')),
      chk('j2.sql: o 를 먼저 읽고 c 를 찾아간다', line_is('/tmp/order.txt', 'j2\\.sql[[:space:]]+o[[:space:]]+c'))])

b.nt('안쪽 표를 몇 번 찾아갔나',
     '`~/tune/j1.sql` 은 조건에 맞는 고객마다 주문 인덱스를 찾아갑니다(Nested Loops). EXPLAIN 의 rows 는 "한 번 찾을 때" 의 예상이라, 전체 일의 양은 **찾아간 횟수 × 한 번에 읽은 행** 입니다.\n\n'
     '`j1.sql` 을 **실제로 실행하는 JSON 계획**으로 보고, 안쪽 표 `o` 를 **찾아간 횟수**와 **한 번 찾을 때 실제로 읽은 평균 행 수**를 `/tmp/loops.txt` 에 `횟수 평균행수` 형식으로 적으세요. (예: `120 3`)',
     'ANALYZE 의 JSON 형식에는 표마다 r_ 로 시작하는 실제 값이 있습니다. 바깥 표의 실제 읽은 행과 통과 비율로 횟수를 어림해 맞춰 볼 수도 있습니다.',
     "mariadb shop -e \"ANALYZE FORMAT=JSON $(cat ~/tune/j1.sql)\" | grep -E 'table_name|r_loops|\"rows\"|r_rows|r_filtered'\n"
     "# c: r_rows 50000, r_filtered 1.962 → 50000 × 1.962% ≈ 981 명이 통과\n"
     "# o: r_loops 981 (고객마다 한 번씩), rows 4(예상) / r_rows 10(실제, 고객마다 주문 10건)\n"
     "echo '981 10' > /tmp/loops.txt",
     S('j1.sql'),
     [chk('/tmp/loops.txt 에 숫자 두 개가 있다', "awk 'NF==2 && $1 ~ /^[0-9]+$/ && $2 ~ /^[0-9.]+$/ {n++} END {exit !(n==1)}' /tmp/loops.txt 2>/dev/null"),
      chk('찾아간 횟수 981', "awk 'NF==2 {v=$1+0; n++} END {exit !(n==1 && v==981)}' /tmp/loops.txt 2>/dev/null"),
      chk('한 번에 읽은 평균 행 10', "awk 'NF==2 {v=$2+0; n++} END {exit !(n==1 && v==10)}' /tmp/loops.txt 2>/dev/null")])

b.nt('서브쿼리 줄: 바깥 행마다 도는가, 한 번만 도는가',
     '`~/tune/s1.sql` 과 `~/tune/s2.sql` 에는 서브쿼리가 하나씩 있습니다. EXPLAIN 하면 서브쿼리는 id 가 2 인 줄로 나옵니다.\n\n'
     '두 쿼리에서 **서브쿼리 줄(id 2)의 select_type** 을 `/tmp/sub.txt` 에 `파일 select_type` 형식으로 한 줄씩 적고, 그중 **바깥 쿼리의 행마다 다시 실행되는** 쪽의 파일 이름을 `/tmp/per_row.txt` 에 적으세요.',
     'select_type 값은 공백이 들어갈 수 있으니 그대로 옮기세요. 서브쿼리 안에서 바깥 표의 열을 쓰는지 보세요.',
     "cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat s1.sql)\"   # 2 DEPENDENT SUBQUERY: o.cust_id 를 쓰는 상관 서브쿼리, 바깥 행마다 실행\n"
     "mariadb shop -e \"EXPLAIN $(cat s2.sql)\"   # 2 MATERIALIZED: 한 번 실행해 임시 표로 만든 뒤 <subquery2> 로 조인\n"
     "printf 's1.sql DEPENDENT SUBQUERY\\ns2.sql MATERIALIZED\\n' > /tmp/sub.txt\necho s1.sql > /tmp/per_row.txt",
     S('s1.sql', 's2.sql'),
     [chk('s1.sql 의 서브쿼리 줄은 DEPENDENT SUBQUERY', line_is('/tmp/sub.txt', 's1\\.sql[[:space:]]+DEPENDENT[[:space:]]+SUBQUERY')),
      chk('s2.sql 의 서브쿼리 줄은 MATERIALIZED', line_is('/tmp/sub.txt', 's2\\.sql[[:space:]]+MATERIALIZED')),
      chk('바깥 행마다 도는 쪽은 s1.sql', "[ \"$(grep -c . /tmp/per_row.txt 2>/dev/null)\" = 1 ] && " + line_is('/tmp/per_row.txt', 's1\\.sql'))])

b.nt('조건이 인덱스 단계에 붙었나, 표 단계에 붙었나',
     '`~/tune/k1.sql` 은 조건이 셋입니다(`cust_id`, `status`, `memo`). 표 형식 EXPLAIN 의 Extra 만으로는 어느 조건이 어디서 검사되는지 알 수 없습니다.\n\n'
     '`k1.sql` 의 JSON 계획을 보고 **인덱스 항목을 읽는 단계에서 검사하는 조건의 열**과 **표의 행을 읽은 뒤 검사하는 조건의 열**을 `/tmp/where.txt` 에 적으세요.\n\n'
     '형식: `index 열이름...` 한 줄, `table 열이름...` 한 줄 (열이 여럿이면 공백으로 나눔, 순서 상관없음)',
     'JSON 계획의 표 항목에서 이름이 condition 으로 끝나는 키를 찾아보세요. 고른 인덱스(key)에 어떤 열이 들어 있는지도 함께 보세요.',
     "mariadb shop -e \"EXPLAIN FORMAT=JSON $(cat ~/tune/k1.sql)\"\n"
     "# key: ix_cust (cust_id 하나뿐)\n# index_condition: cust_id between 100 and 199   → 인덱스 단계(ICP)\n"
     "# attached_condition: status = 'A' and memo like 'm1%'   → 표를 읽은 뒤\n"
     "# status 는 ix_cust_status_created 에는 있지만 옵티마이저가 고른 ix_cust 에는 없어 인덱스 단계에서 검사할 수 없다\n"
     "printf 'index cust_id\\ntable status memo\\n' > /tmp/where.txt",
     S('k1.sql'),
     [chk('index 줄: cust_id', "awk '$1==\"index\" {n++; for (i=2;i<=NF;i++) s=s\" \"$i} END {exit !(n==1 && s==\" cust_id\")}' /tmp/where.txt 2>/dev/null"),
      chk('table 줄: status 와 memo', "awk '$1==\"table\" {n++; k=NF-1; for (i=2;i<=NF;i++) {if ($i==\"status\") a=1; if ($i==\"memo\") m=1}} END {exit !(n==1 && k==2 && a && m)}' /tmp/where.txt 2>/dev/null")])

b.choice('Oracle 실행계획과 읽는 순서가 다른 점',
         'Oracle 의 실행계획은 들여쓰기 나무 모양이고, MariaDB 의 표 형식 EXPLAIN 은 표마다 한 줄입니다. 두 표를 Nested Loops 로 조인할 때 읽는 순서를 바르게 말한 것은?',
         'Oracle 계획은 부모 아래 자식이 들여쓰기로 붙습니다. MariaDB 는 줄 순서와 조인 순서의 관계를 앞 문제에서 확인했습니다.',
         ['MariaDB 는 아래 줄부터 위로 읽고, Oracle 은 맨 위 줄부터 아래로 차례대로 읽는다',
          '두 DB 모두 FROM 절에 쓴 표 순서대로 계획을 출력하므로 출력 순서는 조인 순서와 무관하다',
          'MariaDB 는 위 줄이, Oracle 은 NESTED LOOPS 의 첫 자식이 바깥 집합이다',
          'Oracle 은 가장 깊이 들여쓴 줄 하나만 실제로 실행되고 나머지 줄은 참고용 통계일 뿐이다'],
         2,
         'MariaDB 표 형식 계획에서 같은 id 의 줄들은 위가 바깥(드라이빙), 아래가 안쪽 표입니다. Oracle 계획은 `NESTED LOOPS` 줄 밑에 자식 두 개가 들여쓰기로 붙고, 첫 자식이 바깥 집합, 둘째 자식이 바깥 행마다 반복되는 안쪽 접근입니다. '
         '출력 순서는 FROM 순서가 아니라 옵티마이저가 정한 순서입니다. Oracle 의 `Starts`(DISPLAY_CURSOR ALLSTATS)가 MariaDB ANALYZE JSON 의 `r_loops` 와 같은 뜻입니다.')

b.fill('ANALYZE JSON 의 실제 값 이름',
       'ANALYZE FORMAT=JSON 결과에서 안쪽 표 항목의 실제 값을 읽고 있습니다. 빈칸에 맞는 이름을 고르세요.',
       '앞 실습의 JSON 계획에서 안쪽 표 항목을 다시 보세요.',
       '"table_name": "o",\n"{0}": 981,        -- 이 표를 찾아간 횟수\n"rows": 4,          -- 한 번 찾을 때 예상 행\n"{1}": 10,         -- 한 번 찾을 때 실제 평균 행\n"r_filtered": 100   -- 조건을 통과한 실제 비율(%)',
       ['r_loops', 'r_rows', 'loops', 'r_total_rows', 'filtered'], [0, 1],
       '`r_loops` 는 그 표(또는 서브쿼리)를 실행한 횟수, `r_rows` 는 한 번 실행할 때 읽은 행의 **평균**입니다. 안쪽 표가 실제로 읽은 전체 행은 r_loops × r_rows(여기서 981 × 10 = 9810)입니다. '
       '예상 rows(4)와 실제 r_rows(10)가 다르면 통계가 실제 분포를 못 따라가는 것이고, 조인 순서를 잘못 고르는 원인이 됩니다(다음 단원 통계와 옵티마이저).')

if __name__ == '__main__':
    preview(b)
