import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put, save_ref, same_result, reads_below
# 세트 1644: 소트·페이징 실습 4 — 원하는 순서를 인덱스 순서로 (SQL 튜닝 단원 175, 1638 뒤. 실습 비율 보강 두 번째 바퀴). docs/specs/spec_sql_tuning_category.md
# 겹침 확인: 1613(IN 목록 값마다 잘라 합치기·깊은 페이지 id 먼저), 1624(OFFSET 30만·sort_buffer·조인 뒤 정렬), 1632(별칭 식 정렬을 열로·SQL_CALC_FOUND_ROWS·LIMIT 이 PK 를 고름),
# 1638(UNION/ROLLUP/임시 표), 1607(뒷자리 검색 VIRTUAL 열), 1612(ROWNUM 퀴즈)와 다르게, 순서를 만드는 방식이 인덱스를 못 쓰게 하는 네 경우를 다룬다.
# etude-linux-db(MariaDB 10.6.23)에서 잰 값(2026-12-18):
#  1 Oracle 식 ROW_NUMBER() 페이지(rn BETWEEN 41 AND 60) → 파생 표가 B 25만 건 전부에 번호를 매김, Handler 합 1250009
#    / ORDER BY created_at DESC, id DESC LIMIT 40, 20 → ix_status_created 를 거꾸로 60 건. 한도 1000
#  2 ORDER BY priority, created_at DESC LIMIT 20 + 인덱스 (priority, created_at DESC) → 10.6 은 DESC 를 무시하고 오름차순으로 만든다(SHOW CREATE TABLE 에 DESC 없음)
#    → index + Using filesort, 300001 / VIRTUAL 열 -TO_SECONDS(created_at) 과 (priority, 그 열) 인덱스 → 20 남짓. 한도 1000 (값마다 UNION ALL 로 잘라 합쳐도 통과)
#  3 ORDER BY COALESCE(updated_at, created_at) DESC LIMIT 20 → ALL + filesort, 300001 / 같은 식의 VIRTUAL 열 + 인덱스 → 20. 한도 1000
#  4 ORDER BY due_at IS NULL, due_at, id LIMIT 20 (Oracle NULLS LAST 흉내) → ix_due 전체 + filesort / WHERE due_at IS NOT NULL ORDER BY due_at, id → range 20. 한도 1000
#    (마감 있는 티켓이 21만 건이라 결과가 같다. 20 건이 안 되면 NULL 쪽을 덧붙여야 한다는 점은 해설에 적는다)

HANDLER = "SHOW SESSION STATUS LIKE 'Handler_read%';"

Q1 = ("SELECT id, cust_id, created_at FROM (SELECT o.id, o.cust_id, o.created_at, ROW_NUMBER() OVER (ORDER BY o.created_at DESC, o.id DESC) AS rn "
      "FROM orders o WHERE o.status = 'B') t WHERE rn BETWEEN 41 AND 60 ORDER BY rn")
BASE1 = SHOP + "CREATE INDEX ix_status_created ON orders (status, created_at); " + ANALYZED('orders')

TICKETS = ("CREATE TABLE tickets (id INT PRIMARY KEY, priority TINYINT NOT NULL, created_at DATETIME NOT NULL, updated_at DATETIME NULL, due_at DATETIME NULL, "
           "title VARCHAR(60) NOT NULL, KEY ix_prio_created (priority, created_at DESC), KEY ix_due (due_at)) ENGINE=InnoDB; "
           "INSERT INTO tickets SELECT seq, seq % 5, '2026-01-01' + INTERVAL seq * 61 SECOND, "
           "IF(seq % 3 = 0, '2026-01-01' + INTERVAL seq * 61 + 3600 SECOND, NULL), "
           "IF(seq % 10 < 3, NULL, '2026-12-01' + INTERVAL (seq * 7919) % 5000000 SECOND), CONCAT('ticket ', seq) FROM seq_1_to_300000; "
           + ANALYZED('tickets'))
BASE_T = SHOP + TICKETS
Q2 = "SELECT id, priority, created_at FROM tickets ORDER BY priority, created_at DESC LIMIT 20"
Q3 = "SELECT id, title, created_at, updated_at FROM tickets ORDER BY COALESCE(updated_at, created_at) DESC LIMIT 20"
Q4 = "SELECT id, title, due_at FROM tickets ORDER BY due_at IS NULL, due_at, id LIMIT 20"

b = SetBuilder(1644, '소트·페이징 실습 5: 번호를 다 매기는 페이지, 무시된 DESC 인덱스, 식으로 정렬, NULL 을 뒤로',
               '앞 20 건만 필요한데 정렬하는 방식 때문에 표 전체를 읽는 쿼리 넷을 고칩니다. Oracle 식 ROW_NUMBER 페이지, MariaDB 10.6 이 조용히 무시하는 내림차순 인덱스, '
               '두 열 중 있는 값으로 정렬하는 식, 값 없는 행을 뒤로 보내는 정렬을 인덱스 순서로 읽게 바꿉니다.',
               'linux-db', 'SQL 튜닝', 175, 60, '↕️',
               [{"title": "LIMIT", "url": "https://mariadb.com/kb/en/limit/"},
                {"title": "Descending Indexes (10.8 부터)", "url": "https://mariadb.com/kb/en/descending-indexes/"},
                {"title": "Generated (Virtual and Persistent/Stored) Columns", "url": "https://mariadb.com/kb/en/generated-columns/"}], 1644)
b.use_case = '목록 화면이 앞 20 건만 보여 주는데 EXPLAIN 에 Using filesort 와 표 전체 행 수가 나올 때'

b.nt('번호를 다 매긴 뒤 자르는 페이지',
     'Oracle 에서 옮겨 온 주문 목록의 3쪽(41~60번째) 쿼리 `~/tune/q1.sql` 입니다. 상태 B 주문 25만 건 모두에 번호를 매긴 뒤 20 건만 씁니다.\n\n'
     f'```sql\n{Q1};\n```\n\n'
     '`ix_status_created (status, created_at)` 가 있습니다. 같은 결과(순서 포함)를 내는 SELECT 한 문장으로 고쳐 '
     '실제로 읽은 행(`FLUSH STATUS` 뒤 `Handler_read%` 합)이 **1000 미만**이 되게 하세요.',
     '창 함수는 파생 표 안의 모든 행을 만든 뒤 번호를 붙이므로, 바깥의 rn 조건이 안쪽 읽기를 멈추지 못합니다. '
     'MariaDB 에서 "정렬해서 몇 번째부터 몇 건" 을 말하는 방법은 무엇일까요? 정렬 열이 인덱스 순서와 같으면 거기서 멈춥니다.',
     "cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q1.sql)\"   # DERIVED: o ALL, Using temporary\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q1.sql) {HANDLER}\" | tail -7   # 125만\n"
     "cat > q1.sql <<'EOF'\nSELECT id, cust_id, created_at FROM orders\nWHERE status = 'B'\nORDER BY created_at DESC, id DESC\nLIMIT 40, 20;\nEOF\n"
     f"mariadb shop -e \"EXPLAIN $(cat q1.sql)\"   # range ix_status_created, filesort 없음\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q1.sql) {HANDLER}\" | tail -7   # 60\n\n"
     "# (status, created_at) 인덱스 끝에는 PK(id)가 붙어 있어서 created_at DESC, id DESC 순서로 거꾸로 걸으면 정렬 없이 60 건에서 멈춘다.\n"
     "# Oracle 은 ROWNUM/ROW_NUMBER 조건을 보고 상위 N 건에서 멈추는 최적화(STOPKEY)를 하지만, MariaDB 10.6 은 파생 표의 창 함수에 그런 변환을 하지 않는다.",
     SETUP(BASE1, save_ref('q1', Q1)) + '; ' + put('/root/tune/q1.sql', Q1 + ';\n'),
     [chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q1.sql', 'q1')),
      chk('실제로 읽은 행이 1000 미만이다', reads_below('/root/tune/q1.sql', 1000))])

b.nt('DESC 로 만든 인덱스인데 정렬을 한다',
     '티켓 목록은 우선순위가 높은(숫자가 작은) 것부터, 같은 우선순위에서는 최근 것부터 20 건을 보여 줍니다. 이 순서에 맞추려고 '
     '`KEY ix_prio_created (priority, created_at DESC)` 를 만들었는데도 `~/tune/q2.sql` 이 티켓 30만 건을 다 읽고 정렬합니다.\n\n'
     f'```sql\n{Q2};\n```\n\n'
     '`SHOW CREATE TABLE tickets` 로 인덱스가 실제로 어떻게 만들어졌는지 보세요. 같은 결과를 내는 SELECT 한 문장(필요하면 열·인덱스 추가)으로 '
     '실제로 읽은 행이 **1000 미만**이 되게 하세요.',
     'MariaDB 10.6 은 인덱스 정의의 DESC 를 문법으로만 받고 무시합니다(내림차순 인덱스는 10.8 부터). 그래서 인덱스는 (priority 오름, created_at 오름) 입니다. '
     '두 열의 방향이 섞인 순서를 한 방향의 인덱스로 읽으려면, 한쪽 열의 방향을 값으로 뒤집은 열을 만들 수 있습니다.',
     "cd ~/tune\nmariadb shop -e \"SHOW CREATE TABLE tickets\" | grep ix_prio   # (priority, created_at): DESC 가 없다\n"
     "mariadb shop -e \"EXPLAIN $(cat q2.sql)\"   # Using filesort\n"
     "mariadb shop -e \"ALTER TABLE tickets ADD COLUMN created_rev BIGINT AS (-TO_SECONDS(created_at)) VIRTUAL, ADD INDEX ix_prio_rev (priority, created_rev)\"\n"
     "cat > q2.sql <<'EOF'\nSELECT id, priority, created_at FROM tickets\nORDER BY priority, created_rev\nLIMIT 20;\nEOF\n"
     f"mariadb shop -e \"EXPLAIN $(cat q2.sql)\"   # index ix_prio_rev, filesort 없음\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q2.sql) {HANDLER}\" | tail -7   # 20 남짓\n\n"
     "# created_rev 는 created_at 이 클수록 작으니 오름차순 인덱스에서 최근 것이 앞에 온다. VIRTUAL 열은 표에 값을 저장하지 않고 인덱스에만 둔다.\n"
     "# priority 값이 몇 가지뿐이면 값마다 ORDER BY created_at DESC LIMIT 20 을 UNION ALL 로 합쳐도 된다. 10.8 이상이면 DESC 인덱스가 그대로 동작한다.",
     SETUP(BASE_T, save_ref('q2', Q2)) + '; ' + put('/root/tune/q2.sql', Q2 + ';\n'),
     [chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q2.sql', 'q2')),
      chk('실제로 읽은 행이 1000 미만이다', reads_below('/root/tune/q2.sql', 1000))])

b.nt('두 열 중 있는 값으로 정렬',
     '"최근 활동순" 목록은 수정한 티켓은 수정 시각, 아니면 만든 시각으로 정렬합니다. `~/tune/q3.sql` 이 20 건을 보여 주려고 30만 건을 다 읽고 정렬합니다.\n\n'
     f'```sql\n{Q3};\n```\n\n'
     '같은 결과를 내는 SELECT 한 문장(필요하면 열·인덱스 추가)으로 실제로 읽은 행이 **1000 미만**이 되게 하세요.',
     '정렬 기준이 식이면 어느 인덱스도 그 순서로 정렬되어 있지 않습니다. 그 식의 값을 열로 만들어 인덱스를 걸면, 옵티마이저가 그 열로 정렬할 수 있습니다.',
     "cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q3.sql)\"   # ALL, Using filesort\n"
     "mariadb shop -e \"ALTER TABLE tickets ADD COLUMN touched_at DATETIME AS (COALESCE(updated_at, created_at)) VIRTUAL, ADD INDEX ix_touched (touched_at)\"\n"
     "cat > q3.sql <<'EOF'\nSELECT id, title, created_at, updated_at FROM tickets\nORDER BY touched_at DESC\nLIMIT 20;\nEOF\n"
     f"mariadb shop -e \"EXPLAIN $(cat q3.sql)\"   # index ix_touched, rows 20\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q3.sql) {HANDLER}\" | tail -7   # 20 남짓\n\n"
     "# 10.6 은 ORDER BY 에 식을 그대로 쓰면 같은 식의 생성 열 인덱스를 찾아 주지 않는다. 쿼리도 열 이름으로 바꿔야 한다.",
     SETUP(BASE_T, save_ref('q3', Q3)) + '; ' + put('/root/tune/q3.sql', Q3 + ';\n'),
     [chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q3.sql', 'q3')),
      chk('실제로 읽은 행이 1000 미만이다', reads_below('/root/tune/q3.sql', 1000))])

b.nt('마감 없는 티켓을 뒤로 보내는 정렬',
     '마감이 가까운 티켓 20 건을 보여 주되 마감이 없는(NULL) 티켓은 뒤로 보내려고, Oracle 의 `NULLS LAST` 대신 `due_at IS NULL` 을 정렬 앞에 넣었습니다. '
     '`ix_due (due_at)` 가 있는데도 `~/tune/q4.sql` 이 30만 건을 다 읽고 정렬합니다. 마감이 있는 티켓은 21만 건입니다.\n\n'
     f'```sql\n{Q4};\n```\n\n'
     '같은 결과를 내는 SELECT 한 문장으로 고쳐 실제로 읽은 행이 **1000 미만**이 되게 하세요.',
     'MariaDB 는 오름차순에서 NULL 을 맨 앞에 둡니다. 인덱스에서도 NULL 항목이 앞쪽에 모여 있습니다. 마감이 있는 티켓만으로 20 건을 채울 수 있다면, '
     'NULL 을 처음부터 건너뛰고 인덱스 순서로 읽으면 됩니다.',
     "cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q4.sql)\"   # index ix_due, Using filesort\n"
     "cat > q4.sql <<'EOF'\nSELECT id, title, due_at FROM tickets\nWHERE due_at IS NOT NULL\nORDER BY due_at, id\nLIMIT 20;\nEOF\n"
     f"mariadb shop -e \"EXPLAIN $(cat q4.sql)\"   # range ix_due, filesort 없음\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q4.sql) {HANDLER}\" | tail -7   # 20 남짓\n\n"
     "# 마감 있는 티켓이 20 건보다 적을 수 있다면 이 쿼리만으로는 부족하다. 그때는 (마감 있는 것 LIMIT 20) UNION ALL (마감 없는 것 LIMIT 20) 을 합친 뒤 다시 20 건을 자른다.",
     SETUP(BASE_T, save_ref('q4', Q4)) + '; ' + put('/root/tune/q4.sql', Q4 + ';\n'),
     [chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q4.sql', 'q4')),
      chk('실제로 읽은 행이 1000 미만이다', reads_below('/root/tune/q4.sql', 1000))])

b.choice('10.6 의 DESC 인덱스',
         'MariaDB 10.6 에서 `CREATE INDEX ix ON tickets (priority, created_at DESC)` 를 실행하면 어떻게 되나요?',
         '문제 2 에서 SHOW CREATE TABLE 이 보여 준 인덱스 정의를 떠올려 보세요.',
         ['오류 없이 만들어지고 DESC 는 무시된다',
          'created_at 만 내림차순으로 저장된 인덱스가 만들어진다',
          '문법 오류가 나서 인덱스가 만들어지지 않는다',
          '경고와 함께 priority 까지 내림차순으로 저장된다'],
         0,
         'MariaDB 는 10.8 부터 내림차순 인덱스를 지원합니다. 그 전 버전은 DESC 를 문법으로만 받아들이고 오름차순 인덱스를 만들며, 오류도 경고도 없습니다. '
         '그래서 방향이 섞인 ORDER BY(priority ASC, created_at DESC)는 이 인덱스로 정렬을 건너뛰지 못합니다. 방향이 모두 같으면(둘 다 DESC) 인덱스를 거꾸로 읽어 해결됩니다.')

b.fill('3쪽을 LIMIT 으로',
       '한 쪽에 20 건씩 보여 주는 목록의 3쪽(41~60번째)을 가져오는 LIMIT 을 완성하세요.',
       'LIMIT 의 앞 숫자는 건너뛸 행 수, 뒤 숫자는 가져올 행 수입니다.',
       "SELECT id, cust_id, created_at FROM orders\nWHERE status = 'B'\nORDER BY created_at DESC, id DESC\nLIMIT {0}, {1};",
       ['40', '20', '41', '60'], [0, 1],
       '`LIMIT 40, 20` 은 앞의 40 건을 건너뛰고 20 건을 가져옵니다(41~60번째). `LIMIT 20 OFFSET 40` 과 같습니다. '
       'ROW_NUMBER 의 BETWEEN 41 AND 60 과 달리 첫 행이 0 번부터 세어지므로 41 이 아니라 40 입니다. 쪽이 깊어지면 건너뛸 행도 읽어야 하므로 그때는 마지막 값부터 이어 읽습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q1.sql)"   # DERIVED: o ALL, Using temporary
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q1.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 125만

# 번호를 매기지 않고 LIMIT 으로 40건을 건너뛴 뒤 20건만 읽는다
```edit /root/tune/q1.sql
-SELECT id, cust_id, created_at FROM (SELECT o.id, o.cust_id, o.created_at, ROW_NUMBER() OVER (ORDER BY o.created_at DESC, o.id DESC) AS rn FROM orders o WHERE o.status = 'B') t WHERE rn BETWEEN 41 AND 60 ORDER BY rn;
+SELECT id, cust_id, created_at FROM orders
+WHERE status = 'B'
+ORDER BY created_at DESC, id DESC
+LIMIT 40, 20;
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q1.sql)"   # range ix_status_created, filesort 없음
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q1.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 60

# (status, created_at) 인덱스 끝에는 PK(id)가 붙어 있어서 created_at DESC, id DESC 순서로 거꾸로 걸으면 정렬 없이 60 건에서 멈춘다.
# Oracle 은 ROWNUM/ROW_NUMBER 조건을 보고 상위 N 건에서 멈추는 최적화(STOPKEY)를 하지만, MariaDB 10.6 은 파생 표의 창 함수에 그런 변환을 하지 않는다.''',
    2: '''mariadb shop -e "SHOW CREATE TABLE tickets" | grep ix_prio   # (priority, created_at): DESC 가 없다
mariadb shop -e "EXPLAIN $(cat ~/tune/q2.sql)"   # Using filesort

# DESC 인덱스 대신, 시각이 클수록 작아지는 열을 만들어 인덱스를 건다
mariadb shop -e "ALTER TABLE tickets ADD COLUMN created_rev BIGINT AS (-TO_SECONDS(created_at)) VIRTUAL, ADD INDEX ix_prio_rev (priority, created_rev)"

# 새로 만든 열로 정렬한다. 두 열이 모두 오름차순이라 인덱스 순서와 같다
```edit /root/tune/q2.sql
-SELECT id, priority, created_at FROM tickets ORDER BY priority, created_at DESC LIMIT 20;
+SELECT id, priority, created_at FROM tickets
+ORDER BY priority, created_rev
+LIMIT 20;
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q2.sql)"   # index ix_prio_rev, filesort 없음
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q2.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 20 남짓

# created_rev 는 created_at 이 클수록 작으니 오름차순 인덱스에서 최근 것이 앞에 온다. VIRTUAL 열은 표에 값을 저장하지 않고 인덱스에만 둔다.
# priority 값이 몇 가지뿐이면 값마다 ORDER BY created_at DESC LIMIT 20 을 UNION ALL 로 합쳐도 된다. 10.8 이상이면 DESC 인덱스가 그대로 동작한다.''',
    3: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q3.sql)"   # ALL, Using filesort

# 정렬에 쓰는 식을 그대로 열로 만들고 인덱스를 건다
mariadb shop -e "ALTER TABLE tickets ADD COLUMN touched_at DATETIME AS (COALESCE(updated_at, created_at)) VIRTUAL, ADD INDEX ix_touched (touched_at)"

# 정렬을 새로 만든 열로 바꾼다
```edit /root/tune/q3.sql
-SELECT id, title, created_at, updated_at FROM tickets ORDER BY COALESCE(updated_at, created_at) DESC LIMIT 20;
+SELECT id, title, created_at, updated_at FROM tickets
+ORDER BY touched_at DESC
+LIMIT 20;
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q3.sql)"   # index ix_touched, rows 20
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q3.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 20 남짓

# 10.6 은 ORDER BY 에 식을 그대로 쓰면 같은 식의 생성 열 인덱스를 찾아 주지 않는다. 쿼리도 열 이름으로 바꿔야 한다.''',
    4: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q4.sql)"   # index ix_due, Using filesort

# 마감이 있는 티켓만 해도 21만 건이라 20건은 늘 그 안에서 찬다. NULL 을 조건으로 빼면 인덱스 순서대로 읽을 수 있다
```edit /root/tune/q4.sql
-SELECT id, title, due_at FROM tickets ORDER BY due_at IS NULL, due_at, id LIMIT 20;
+SELECT id, title, due_at FROM tickets
+WHERE due_at IS NOT NULL
+ORDER BY due_at, id
+LIMIT 20;
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q4.sql)"   # range ix_due, filesort 없음
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q4.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 20 남짓

# 마감 있는 티켓이 20 건보다 적을 수 있다면 이 쿼리만으로는 부족하다. 그때는 (마감 있는 것 LIMIT 20) UNION ALL (마감 없는 것 LIMIT 20) 을 합친 뒤 다시 20 건을 자른다.''',
})

if __name__ == '__main__':
    preview(b)
