import sys, os, hashlib; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put, save_ref, same_result, plan_has, reads_below, one_select, body_of
# 세트 1624: 소트·페이징 실습 2 (SQL 튜닝 단원 175, 1613 뒤. 실습 비율 보강). docs/specs/spec_sql_tuning_category.md
# 데이터: sqlt_lab.SHOP + ix_cust(cust_id) + ix_created(created_at). etude-linux-db(MariaDB 10.6.23)에서 잰 값(2026-12-17):
#  1 ORDER BY id LIMIT 20 OFFSET 300000 → Handler 합 300032 / WHERE id > 300000 ORDER BY id LIMIT 20 (키셋) → 20. 한도 100
#  2 r7·G 고객 주문 최신 10건: 옵티마이저는 c 먼저 + 임시 표 정렬, 70592 / orders 를 ix_created 역순으로 먼저(STRAIGHT_JOIN) → 948. 한도 5000
#  3 status='A' 30만 행 memo 순 정렬: 기본 sort_buffer_size 2MiB 에서 Sort_merge_passes 1, 4·8MiB 1, 16MiB 0 (명세 4 (가) 의 SET STATEMENT 숫자 형식)

BASE = SHOP + "CREATE INDEX ix_cust ON orders (cust_id); CREATE INDEX ix_created ON orders (created_at); " + ANALYZED('orders', 'customers')
IDX_SAME = ("[ \"$(mariadb -N -e \"SELECT GROUP_CONCAT(CONCAT(index_name, ':', column_name) ORDER BY index_name, seq_in_index) "
            "FROM information_schema.statistics WHERE table_schema='shop' AND table_name='orders'\")\" = 'ix_created:created_at,ix_cust:cust_id,PRIMARY:id' ]")
Q1 = "SELECT id, cust_id, amount FROM orders ORDER BY id LIMIT 20 OFFSET 300000"
Q2 = ("SELECT o.id, o.created_at, c.name FROM orders o JOIN customers c ON c.id = o.cust_id "
      "WHERE c.grade = 'G' AND c.region = 'r7' ORDER BY o.created_at DESC, o.id DESC LIMIT 10")
Q3 = "SELECT id, memo FROM orders WHERE status = 'A' ORDER BY memo"
HANDLER = "SHOW SESSION STATUS LIKE 'Handler_read%';"
MAXBUF = 64 * 1024 * 1024
SB_N = "n=\"$(printf '%s' \"$b\" | sed -nE 's/^[[:space:]]*SET[[:space:]]+STATEMENT[[:space:]]+sort_buffer_size[[:space:]]*=[[:space:]]*([0-9]+)[[:space:]]+FOR[[:space:]].*/\\1/Ip')\""
SB_REST = "r=\"$(printf '%s' \"$b\" | sed -E 's/^[[:space:]]*SET[[:space:]]+STATEMENT[[:space:]]+sort_buffer_size[[:space:]]*=[[:space:]]*[0-9]+[[:space:]]+FOR[[:space:]]+//I')\""
P3 = '/root/tune/q3.sql'
SB_FORM = (f"b=\"{body_of(P3)}\"; {SB_N}; {SB_REST}; [ -n \"$n\" ] && [ \"$n\" -le {MAXBUF} ] && "
           f"[ \"$(printf '%s' \"$r\" | md5sum | cut -c1-32)\" = {hashlib.md5(Q3.encode()).hexdigest()} ]")
SB_PASSES = (f"b=\"{body_of(P3)}\"; v=\"$(printf 'FLUSH STATUS; %s; SELECT VARIABLE_VALUE FROM information_schema.SESSION_STATUS WHERE VARIABLE_NAME = \"SORT_MERGE_PASSES\";' \"$b\" "
             "| mariadb -N shop 2>/dev/null | tail -1)\"; [ \"$v\" = 0 ]")
SB_RESULT = (f"b=\"{body_of(P3)}\"; printf '%s;' \"$b\" | mariadb -N --default-character-set=utf8mb4 shop 2>/dev/null | md5sum | cmp -s - /var/lib/etude-tune/q3")
PASSES = "SHOW SESSION STATUS LIKE 'Sort_merge_passes';"

b = SetBuilder(1624, '소트·페이징 실습 2: 깊은 쪽 페이지를 키셋으로, 정렬 열의 인덱스를 따라 10건만, 정렬이 디스크로 넘치는지 재기',
               '정렬과 페이징이 읽는 양을 직접 줄입니다. OFFSET 30만을 건너뛰던 페이지를 "마지막으로 본 id 다음부터" 읽는 키셋 방식으로 바꾸고, '
               '조인 뒤 전부 정렬하던 최신 10건 조회를 정렬 열의 인덱스를 따라 읽다 10건이 차면 멈추게 하고, 큰 정렬이 정렬 버퍼를 넘쳐 임시 파일로 병합하는지 세션 카운터로 재서 이 문장에만 버퍼를 넉넉히 줍니다.',
               'linux-db', 'SQL 튜닝', 175, 30, '📜',
               [{"title": "LIMIT 최적화", "url": "https://mariadb.com/kb/en/limit-optimization/"},
                {"title": "filesort 와 sort_buffer_size", "url": "https://mariadb.com/kb/en/filesort-with-small-limit-optimization/"},
                {"title": "SET STATEMENT", "url": "https://mariadb.com/kb/en/set-statement/"}], 1624)
b.use_case = '목록 화면의 뒤쪽 페이지나 최신 N건 조회가 느리고, 큰 내보내기 쿼리의 정렬이 디스크를 쓰는지 확인할 때'

b.nt('30만 건 건너뛰는 페이지',
     '목록 화면이 주문을 id 순으로 20건씩 보여 줍니다. 15001번째 페이지를 여는 쿼리가 `~/tune/q1.sql` 입니다.\n\n'
     f'```sql\n{Q1};\n```\n\n'
     '앞 페이지에서 마지막으로 보여 준 주문의 id 는 **300000** 입니다(화면이 이 값을 들고 있습니다). `~/tune/q1.sql` 을 **같은 결과**를 내면서 실제로 읽는 행(Handler_read 합)이 **100 미만**이 되게 고치세요.',
     'OFFSET 은 건너뛸 행도 하나하나 읽은 뒤 버립니다. 정렬 기준인 id 에서 "어디부터" 를 조건으로 주면 PK 에서 그 자리로 바로 찾아갈 수 있습니다.',
     f"cd ~/tune\nmariadb shop -e \"FLUSH STATUS; $(cat q1.sql) {HANDLER}\"   # 30만여\n"
     "cat > q1.sql <<'EOF'\nSELECT id, cust_id, amount FROM orders WHERE id > 300000 ORDER BY id LIMIT 20;\nEOF\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q1.sql) {HANDLER}\"   # 20\n"
     "# 다음 페이지는 이번 결과의 마지막 id 를 다시 조건에 넣는다. 정렬 열이 유일하지 않으면 (정렬 열, id) 를 함께 비교한다",
     SETUP(BASE, save_ref('q1', Q1)) + '; ' + put('/root/tune/q1.sql', Q1 + ';\n'),
     [chk('q1.sql 이 SELECT 한 문장이다', one_select('/root/tune/q1.sql')),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q1.sql', 'q1')),
      chk('orders 를 PK 로 읽는다', plan_has('/root/tune/q1.sql', '$3=="orders" && $6=="PRIMARY"')),
      chk('실제로 읽은 행이 100 미만이다', reads_below('/root/tune/q1.sql', 100))])

b.nt('조인 뒤 전부 정렬하는 최신 10건',
     '`orders` 에는 `ix_cust (cust_id)` 와 `ix_created (created_at)` 가 있습니다. `~/tune/q2.sql` 은 r7 지역 G 등급 고객의 최신 주문 10건을 보여 줍니다.\n\n'
     f'```sql\n{Q2};\n```\n\n'
     '옵티마이저는 고객을 먼저 읽고 그 고객들의 주문을 모두 모아 정렬합니다. `~/tune/q2.sql` 을 **같은 결과**를 내면서 실제로 읽는 행이 **5천 미만**이 되게 고치세요. 인덱스는 바꾸지 않습니다.',
     'r7·G 고객은 전체의 2% 쯤이라, 최신 주문부터 거꾸로 훑으면 몇백 건 안에 10건이 찹니다. orders 를 먼저, `ix_created` 를 거꾸로 읽게 하면 정렬도 필요 없습니다. 조인 순서를 고정하는 방법을 떠올려 보세요.',
     f"cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q2.sql)\"   # c 먼저, Using temporary; Using filesort\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q2.sql) {HANDLER}\"   # 7만여\n"
     "cat > q2.sql <<'EOF'\nSELECT STRAIGHT_JOIN o.id, o.created_at, c.name\nFROM orders o JOIN customers c ON c.id = o.cust_id\n"
     "WHERE c.grade = 'G' AND c.region = 'r7'\nORDER BY o.created_at DESC, o.id DESC LIMIT 10;\nEOF\n"
     f"mariadb shop -e \"EXPLAIN $(cat q2.sql)\"   # o index ix_created 먼저, filesort 없음\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q2.sql) {HANDLER}\"   # 천 남짓\n"
     "# 조건에 맞는 고객이 아주 드물면 거꾸로 많이 훑게 되므로, 고객 조건의 비율을 보고 고른다",
     SETUP(BASE, save_ref('q2', Q2)) + '; ' + put('/root/tune/q2.sql', Q2 + ';\n'),
     [chk('q2.sql 이 SELECT 한 문장이다', one_select('/root/tune/q2.sql')),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q2.sql', 'q2')),
      chk('orders 인덱스는 그대로다', IDX_SAME),
      chk('orders 와 customers 를 모두 실제로 읽는다', plan_has('/root/tune/q2.sql', '$3=="o"') + ' && ' + plan_has('/root/tune/q2.sql', '$3=="c"')),
      chk('실제로 읽은 행이 5천 미만이다', reads_below('/root/tune/q2.sql', 5000))])

b.nt('정렬이 버퍼를 넘치는가',
     f'밤마다 도는 내보내기 쿼리 `~/tune/q3.sql` 은 A 상태 주문 30만 건을 메모 순으로 꺼냅니다.\n\n```sql\n{Q3};\n```\n\n'
     '정렬할 행이 정렬 버퍼(`sort_buffer_size`)에 다 들어가지 않으면, 나눠 정렬한 조각을 임시 파일에 쓰고 병합합니다. 병합 횟수는 세션 카운터 `Sort_merge_passes` 로 셉니다.\n\n'
     '서버 전체 설정은 그대로 두고, `~/tune/q3.sql` 을 `SET STATEMENT sort_buffer_size=숫자 FOR` 를 앞에 붙인 모양으로 고쳐서 이 쿼리의 **Sort_merge_passes 가 0** 이 되게 하세요. 숫자는 **64MiB(67108864) 이하**로, 쿼리 본문과 인덱스는 그대로 둡니다.',
     '먼저 지금 값(`SELECT @@sort_buffer_size`)에서 Sort_merge_passes 를 재 보세요. 실행 직전에 FLUSH STATUS 로 카운터를 비웁니다. 버퍼를 두 배씩 늘려 가며 0 이 되는 값을 찾습니다. 결과 30만 행은 화면 대신 /dev/null 로 보내면 됩니다.',
     "cd ~/tune\nmariadb -N -e \"SELECT @@sort_buffer_size\"   # 2097152 (2MiB)\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q3.sql) {PASSES}\" | tail -1   # Sort_merge_passes 1\n"
     "for sb in 4194304 8388608 16777216; do\n"
     f"  echo \"$sb $(mariadb -N shop -e \"FLUSH STATUS; SET STATEMENT sort_buffer_size=$sb FOR $(cat q3.sql) {PASSES}\" | tail -1)\"\ndone   # 16MiB 에서 0\n"
     "printf 'SET STATEMENT sort_buffer_size=16777216 FOR %s' \"$(cat q3.sql)\" > q3.sql\ncat q3.sql\n"
     "# 서버 전체를 키우면 정렬하는 접속마다 그만큼 잡을 수 있어 메모리가 위험하다. 큰 정렬 하나에만 준다",
     SETUP(BASE, save_ref('q3', Q3)) + '; ' + put(P3, Q3 + ';\n'),
     [chk('q3.sql 이 SET STATEMENT sort_buffer_size=숫자(64MiB 이하) FOR 원래 쿼리 모양이다', SB_FORM),
      chk('결과가 원래 쿼리와 같다', SB_RESULT),
      chk('이 쿼리의 Sort_merge_passes 가 0 이다', SB_PASSES),
      chk('orders 인덱스는 그대로다', IDX_SAME),
      chk('서버 전체 sort_buffer_size 는 그대로다', "[ \"$(mariadb -N -e 'SELECT @@GLOBAL.sort_buffer_size')\" = 2097152 ]")])

b.choice('키셋 방식의 약점',
         '문제 1 처럼 "마지막으로 본 id 다음부터" 읽는 키셋 방식을 목록 화면에 쓰려고 합니다. OFFSET 방식과 비교해 맞는 설명은?',
         '키셋은 "어디까지 봤는가" 라는 값으로 다음 위치를 찾습니다. 몇 번째 페이지인지는 알지 못합니다.',
         ['뒤쪽 페이지도 빠르지만 임의의 쪽 번호로 바로 건너뛰기는 어렵다',
          '정렬 열에 인덱스가 없어도 OFFSET 보다 언제나 적게 읽는다',
          '앞 페이지를 보는 사이 새 주문이 들어오면 같은 행이 두 번 보이는 일이 더 잦다',
          '정렬 열 값이 겹치면 id 를 같이 비교할 수 없어 키셋을 쓸 수 없다'],
         0,
         '키셋(seek) 방식은 정렬 열의 인덱스에서 마지막 값 바로 다음 자리를 찾아 LIMIT 만큼만 읽으므로 몇 번째 페이지든 일정하게 빠릅니다. 대신 "15001쪽" 처럼 번호로 건너뛰려면 그 앞의 마지막 값을 알아야 해서, 무한 스크롤·다음/이전 버튼에 맞습니다. '
         '정렬 열에 인덱스가 없으면 결국 정렬해야 해 이득이 줄고, 중간에 행이 추가돼도 기준 값으로 이어 읽으므로 OFFSET 보다 중복·누락이 적습니다. 정렬 열이 유일하지 않으면 `(created_at, id) < (?, ?)` 처럼 id 를 함께 비교합니다. Oracle 에서도 같은 기법을 쓰며, OFFSET ... FETCH 도 건너뛴 행을 읽는 점은 같습니다.')

b.fill('이 문장에만 정렬 버퍼 더 주기',
       '서버 전체 설정은 두고 내보내기 쿼리 하나에만 정렬 버퍼를 16MiB 로 줍니다. 빈칸을 채우세요.',
       '문장 앞에 붙여 그 문장 동안만 변수를 바꾸는 형식입니다.',
       "{0} {1} = 16777216 FOR\nSELECT id, memo FROM orders WHERE status = 'A' ORDER BY memo;",
       ['SET STATEMENT', 'SET GLOBAL', 'sort_buffer_size', 'join_buffer_size', 'tmp_table_size', 'WITH'], [0, 2],
       '`sort_buffer_size` 는 filesort 가 한 번에 정렬할 메모리입니다. 넘치면 조각마다 정렬해 임시 파일에 쓰고 병합하며, 그 횟수가 `Sort_merge_passes` 입니다. '
       '`SET GLOBAL` 로 키우면 정렬하는 모든 접속이 그만큼 잡을 수 있어 메모리가 위험하므로, 큰 정렬에만 `SET STATEMENT` 로 줍니다. join_buffer_size 는 블록 NL 조인 버퍼, tmp_table_size 는 메모리 임시 표 한도라 정렬과는 다릅니다. Oracle 에서는 PGA(작업 영역)에서 정렬하며, 넘치면 실행 통계의 one-pass / multi-pass 와 임시 표 공간 사용으로 보입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q1.sql) SHOW SESSION STATUS LIKE 'Handler_read%';"   # 30만여

# OFFSET 으로 건너뛰지 않고 앞 페이지의 마지막 id 다음부터 읽는다
```edit /root/tune/q1.sql
-SELECT id, cust_id, amount FROM orders ORDER BY id LIMIT 20 OFFSET 300000;
+SELECT id, cust_id, amount FROM orders WHERE id > 300000 ORDER BY id LIMIT 20;
```

mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q1.sql) SHOW SESSION STATUS LIKE 'Handler_read%';"   # 20

# 다음 페이지는 이번 결과의 마지막 id 를 다시 조건에 넣는다. 정렬 열이 유일하지 않으면 (정렬 열, id) 를 함께 비교한다''',
    2: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q2.sql)"   # c 먼저, Using temporary; Using filesort
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q2.sql) SHOW SESSION STATUS LIKE 'Handler_read%';"   # 7만여

# STRAIGHT_JOIN 을 붙이면 적은 순서대로 읽는다. 주문을 최신순으로 읽다가 10건이 차면 멈춘다
```edit /root/tune/q2.sql
-SELECT o.id, o.created_at, c.name FROM orders o JOIN customers c ON c.id = o.cust_id WHERE c.grade = 'G' AND c.region = 'r7' ORDER BY o.created_at DESC, o.id DESC LIMIT 10;
+SELECT STRAIGHT_JOIN o.id, o.created_at, c.name
+FROM orders o JOIN customers c ON c.id = o.cust_id
+WHERE c.grade = 'G' AND c.region = 'r7'
+ORDER BY o.created_at DESC, o.id DESC LIMIT 10;
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q2.sql)"   # o index ix_created 먼저, filesort 없음
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q2.sql) SHOW SESSION STATUS LIKE 'Handler_read%';"   # 천 남짓

# 조건에 맞는 고객이 아주 드물면 거꾸로 많이 훑게 되므로, 고객 조건의 비율을 보고 고른다''',
    3: '''mariadb -N -e "SELECT @@sort_buffer_size"   # 2097152 (2MiB)
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q3.sql) SHOW SESSION STATUS LIKE 'Sort_merge_passes';" | tail -1   # Sort_merge_passes 1

# 4MiB, 8MiB, 16MiB 로 두 배씩 늘려 가며 0 이 되는 크기를 찾는다
mariadb shop -e "FLUSH STATUS; SET STATEMENT sort_buffer_size=4194304 FOR $(cat ~/tune/q3.sql) SHOW SESSION STATUS LIKE 'Sort_merge_passes';" | tail -1
mariadb shop -e "FLUSH STATUS; SET STATEMENT sort_buffer_size=8388608 FOR $(cat ~/tune/q3.sql) SHOW SESSION STATUS LIKE 'Sort_merge_passes';" | tail -1
mariadb shop -e "FLUSH STATUS; SET STATEMENT sort_buffer_size=16777216 FOR $(cat ~/tune/q3.sql) SHOW SESSION STATUS LIKE 'Sort_merge_passes';" | tail -1   # 0

# 0 이 된 크기를 쿼리 앞에 붙인다
```edit /root/tune/q3.sql
-SELECT id, memo FROM orders WHERE status = 'A' ORDER BY memo;
+SET STATEMENT sort_buffer_size=16777216 FOR SELECT id, memo FROM orders WHERE status = 'A' ORDER BY memo;
```

mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q3.sql) SHOW SESSION STATUS LIKE 'Sort_merge_passes';" | tail -1   # 0

# 서버 전체를 키우면 정렬하는 접속마다 그만큼 잡을 수 있어 메모리가 위험하다. 큰 정렬 하나에만 준다''',
})

if __name__ == '__main__':
    preview(b)
