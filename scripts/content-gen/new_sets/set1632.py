import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put, save_ref, same_result, plan_none, reads_below, one_select
# 세트 1632: 소트·페이징 실습 3 (SQL 튜닝 단원 175, 1624 뒤. 실습 비율 보강 두 번째 바퀴). docs/specs/spec_sql_tuning_category.md
# 데이터: sqlt_lab.SHOP (+ 문제 3 은 events 50만 행: id 45만까지는 kind a~d, 그 뒤로 X·Y 가 번갈아). etude-linux-db(MariaDB 10.6.23)에서 잰 값(2026-12-17):
#  1 status='B' ORDER BY (created_at + INTERVAL 9 HOUR 의 별칭) DESC LIMIT 20 → ix_status_created range + Using filesort, Handler 합 125002
#    / ORDER BY created_at DESC → filesort 없음, 20 (B 의 created_at 은 모두 달라 결과가 같다). 한도 100
#  2 SQL_CALC_FOUND_ROWS ... status='B' ORDER BY created_at DESC LIMIT 20 → ALL + filesort, 500001 / 빼면 range, 20. 한도 100
#  3 kind IN ('X','Y') ORDER BY id LIMIT 10 → index PRIMARY (rows 51 로 어림), 450010 / IGNORE INDEX FOR ORDER BY (PRIMARY) 또는 FORCE INDEX (ix_kind) → range + filesort, 50002
#    / 값마다 LIMIT 10 을 UNION ALL 로 합치면 51. 한도 60000 (힌트와 UNION 둘 다 통과)

COLS = ("mariadb -N -e \"SELECT GROUP_CONCAT(CONCAT(table_name, '.', index_name, ':', column_name) ORDER BY table_name, index_name, seq_in_index) "
        "FROM information_schema.statistics WHERE table_schema='shop'\"")
IDX_SAVE = f"{COLS} > /var/lib/etude-tune/idx"
IDX_SAME = f"[ \"$({COLS})\" = \"$(cat /var/lib/etude-tune/idx)\" ]"

BASE = SHOP + "CREATE INDEX ix_status_created ON orders (status, created_at); " + ANALYZED('orders')
EVENTS = ("CREATE TABLE events (id INT PRIMARY KEY, kind CHAR(1) NOT NULL, user_id INT NOT NULL, KEY ix_kind (kind)) ENGINE=InnoDB STATS_SAMPLE_PAGES=200; "
          "INSERT INTO events SELECT seq, CASE WHEN seq > 450000 AND seq % 2 = 0 THEN 'X' WHEN seq > 450000 THEN 'Y' ELSE ELT(1 + seq % 4, 'a', 'b', 'c', 'd') END, "
          "seq % 9973 FROM seq_1_to_500000; ")
BASE3 = SHOP + EVENTS + ANALYZED('events')
Q1 = "SELECT id, amount, created_at + INTERVAL 9 HOUR AS created_kst FROM orders WHERE status = 'B' ORDER BY created_kst DESC LIMIT 20"
Q2 = "SELECT SQL_CALC_FOUND_ROWS id, amount, created_at FROM orders WHERE status = 'B' ORDER BY created_at DESC LIMIT 20"
Q3 = "SELECT id, kind, user_id FROM events WHERE kind IN ('X', 'Y') ORDER BY id LIMIT 10"
HANDLER = "SHOW SESSION STATUS LIKE 'Handler_read%';"


def paren(cmd):
    """UNION 의 첫 갈래를 괄호로 시작하는 문장도 SELECT 한 문장으로 받는다(첫 낱말 검사만 넓힌다). 문제 3 의 값마다 끊어 합치는 풀이용."""
    old = "'^[[:space:]]*(select|with)[[:space:]]'"
    assert old in cmd
    return cmd.replace(old, "'^[[:space:]]*[(]*[[:space:]]*(select|with)[[:space:]]'")

b = SetBuilder(1632, '소트·페이징 실습 3: 가공한 값으로 정렬하지 않기, 전체 건수를 세는 페이지 쿼리, LIMIT 때문에 PK 를 고른 옵티마이저',
               '목록 화면 쿼리 세 개가 20건을 보여 주려고 수만~수십만 행을 읽습니다. 시간대를 바꾼 값으로 정렬해 인덱스 순서를 못 쓰는 쿼리, 전체 건수까지 함께 세느라 인덱스를 버린 쿼리, '
               '"PK 순서로 읽으면 금방 10건이 찰 것" 이라고 어림했다가 45만 행을 읽는 쿼리를 고칩니다.',
               'linux-db', 'SQL 튜닝', 175, 40, '📃',
               [{"title": "LIMIT 최적화", "url": "https://mariadb.com/kb/en/limit/"},
                {"title": "인덱스 힌트 (IGNORE INDEX FOR ORDER BY)", "url": "https://mariadb.com/kb/en/ignore-index/"},
                {"title": "FOUND_ROWS", "url": "https://mariadb.com/kb/en/found_rows/"}], 1632)
b.use_case = '목록·페이지 쿼리가 몇십 건을 보여 주면서 표 전체를 읽거나 정렬할 때'

b.nt('바꾼 값으로 정렬하기',
     '`shop.orders` 에는 인덱스 `ix_status_created (status, created_at)` 가 있습니다. `~/tune/q1.sql` 은 B 상태 최근 주문 20건을 한국 시각으로 보여 줍니다.\n\n'
     f'```sql\n{Q1};\n```\n\n'
     '20건만 보여 주는데 B 주문 12만여 건을 모두 정렬합니다(Extra 의 `Using filesort`).\n\n'
     '`~/tune/q1.sql` 을 **같은 결과**(열 이름과 값 그대로)를 내면서 정렬 없이 읽고, 실제로 읽는 행(Handler_read 합)이 **100 미만**이 되게 고치세요. 인덱스는 바꾸지 않습니다.',
     '인덱스에 정렬돼 있는 것은 created_at 원래 값입니다. 9시간을 더해도 순서는 그대로이니, 정렬은 어느 값으로 해도 결과가 같습니다.',
     f"cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q1.sql)\"   # Using filesort\n"
     "cat > q1.sql <<'EOF'\nSELECT id, amount, created_at + INTERVAL 9 HOUR AS created_kst FROM orders\nWHERE status = 'B' ORDER BY created_at DESC LIMIT 20;\nEOF\n"
     f"mariadb shop -e \"EXPLAIN $(cat q1.sql)\"   # filesort 없음: 인덱스를 뒤에서부터 20건\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q1.sql) {HANDLER}\"   # 20",
     SETUP(BASE, save_ref('q1', Q1) + '; ' + IDX_SAVE) + '; ' + put('/root/tune/q1.sql', Q1 + ';\n'),
     [chk('q1.sql 이 SELECT 한 문장이다', one_select('/root/tune/q1.sql')),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q1.sql', 'q1')),
      chk('인덱스를 바꾸지 않았다', IDX_SAME),
      chk('정렬(Using filesort)이 없다', plan_none('/root/tune/q1.sql', '$10 ~ /filesort/')),
      chk('실제로 읽은 행이 100 미만이다', reads_below('/root/tune/q1.sql', 100))])

b.nt('전체 건수까지 세는 페이지 쿼리',
     f'`~/tune/q2.sql` 은 목록 첫 페이지를 가져오면서, 화면에 "전체 N건" 을 띄우려고 `SQL_CALC_FOUND_ROWS` 를 붙였습니다(뒤이어 `SELECT FOUND_ROWS()` 로 건수를 읽습니다).\n\n```sql\n{Q2};\n```\n\n'
     '인덱스가 있는데도 표 전체를 읽고 정렬합니다.\n\n'
     '`~/tune/q2.sql` 을 **같은 20건**을 돌려주면서 실제로 읽는 행이 **100 미만**이 되게 고치세요. 인덱스는 바꾸지 않습니다.',
     'LIMIT 에서 멈추면 남은 행이 몇 건인지 알 수 없습니다. 건수를 함께 세라고 하면 옵티마이저는 조건에 맞는 행을 끝까지 읽어야 합니다. 건수는 이 쿼리에서 떼어 내야 합니다.',
     f"cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q2.sql)\"   # ALL + Using filesort\n"
     "cat > q2.sql <<'EOF'\nSELECT id, amount, created_at FROM orders WHERE status = 'B' ORDER BY created_at DESC LIMIT 20;\nEOF\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q2.sql) {HANDLER}\"   # 20\n"
     "# 건수는 따로: 정확한 수가 필요하면 COUNT(*) 를 캐시해 두고, '다음 페이지가 있는지' 만 필요하면 LIMIT 21 로 한 건 더 읽어 본다",
     SETUP(BASE, save_ref('q2', Q2) + '; ' + IDX_SAVE) + '; ' + put('/root/tune/q2.sql', Q2 + ';\n'),
     [chk('q2.sql 이 SELECT 한 문장이다', one_select('/root/tune/q2.sql')),
      chk('돌려주는 20건이 원래 쿼리와 같다', same_result('/root/tune/q2.sql', 'q2')),
      chk('인덱스를 바꾸지 않았다', IDX_SAME),
      chk('실제로 읽은 행이 100 미만이다', reads_below('/root/tune/q2.sql', 100))])

b.nt('LIMIT 때문에 PK 를 고른 옵티마이저',
     f'`shop.events` 는 50만 행의 이벤트 기록이고 `ix_kind (kind)` 가 있습니다. 새 이벤트 종류 X·Y 는 최근(id 45만 이후)에만 있습니다. `~/tune/q3.sql` 은 X·Y 이벤트를 id 순서로 10건 봅니다.\n\n```sql\n{Q3};\n```\n\n'
     'EXPLAIN 은 PK 를 순서대로 읽으며 51행만 보면 된다고 어림합니다. `ANALYZE` 로 실제로 읽은 행을 확인해 보세요.\n\n'
     '`~/tune/q3.sql` 을 **같은 결과**를 내면서 PK 를 처음부터 훑지 않고(type `index` + key `PRIMARY` 가 아님), 실제로 읽는 행이 **6만 미만**이 되게 고치세요. 인덱스는 바꾸지 않습니다.',
     'X·Y 는 전체의 10%입니다. 옵티마이저는 이 행들이 표에 고르게 퍼져 있다고 보고, PK 순서로 읽으면 몇십 행 만에 10건이 찰 거라고 어림합니다. '
     'PK 를 정렬에 쓰지 말라고 힌트를 주거나, 값마다 따로 10건씩 가져와 합치는 방법이 있습니다.',
     f"cd ~/tune\nmariadb shop -e \"ANALYZE $(cat q3.sql)\"   # index PRIMARY, rows 51 / r_rows 45만\n"
     "cat > q3.sql <<'EOF'\nSELECT id, kind, user_id FROM events IGNORE INDEX FOR ORDER BY (PRIMARY)\nWHERE kind IN ('X', 'Y') ORDER BY id LIMIT 10;\nEOF\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q3.sql) {HANDLER}\"   # 5만여: ix_kind 로 X·Y 를 읽고 정렬\n"
     "# 더 줄이려면: 값마다 ORDER BY id LIMIT 10 (ix_kind 는 kind 안에서 id 순서) 을 UNION ALL 로 합친 뒤 다시 LIMIT 10 → 50여 행\n"
     "#   (SELECT id, kind, user_id FROM events WHERE kind = 'X' ORDER BY id LIMIT 10) UNION ALL\n"
     "#   (SELECT id, kind, user_id FROM events WHERE kind = 'Y' ORDER BY id LIMIT 10) ORDER BY id LIMIT 10;",
     SETUP(BASE3, save_ref('q3', Q3) + '; ' + IDX_SAVE) + '; ' + put('/root/tune/q3.sql', Q3 + ';\n'),
     [chk('q3.sql 이 SELECT 한 문장이다', paren(one_select('/root/tune/q3.sql'))),
      chk('결과가 원래 쿼리와 같다', paren(same_result('/root/tune/q3.sql', 'q3'))),
      chk('인덱스를 바꾸지 않았다', IDX_SAME),
      chk('events 를 PK 로 처음부터 훑지 않는다', paren(plan_none('/root/tune/q3.sql', '$3=="events" && $4=="index" && $6=="PRIMARY"'))),
      chk('실제로 읽은 행이 6만 미만이다', paren(reads_below('/root/tune/q3.sql', 60000)))])

b.choice('PK 로 51행이면 된다는 어림',
         '문제 3 에서 옵티마이저가 PK 를 순서대로 읽으면 51행만 보면 된다고 어림했지만 실제로는 45만 행을 읽었습니다. 어림이 빗나간 까닭으로 맞는 것은?',
         '전체의 10% 인 행이 표 안에 어떻게 놓여 있다고 가정해야 51행이라는 숫자가 나올까요?',
         ['조건에 맞는 행이 고르게 퍼져 있다고 가정했는데, 실제로는 모두 id 끝쪽에 몰려 있었다',
          'ix_kind 의 통계가 낡아 X·Y 가 전체의 10%가 아니라 0.1%라고 잘못 알고 있었다',
          'IN 목록이 두 값이라 옵티마이저가 그중 첫 값 X 의 행 수만 따져 어림했다',
          'LIMIT 이 붙으면 옵티마이저가 행 수를 어림하지 않고 늘 51행으로 정해 둔다'],
         0,
         'ORDER BY ... LIMIT 에서 정렬 순서와 같은 인덱스(여기선 PK)를 쓸 수 있으면, 옵티마이저는 "조건에 맞는 행의 비율" 로 몇 행을 읽어야 LIMIT 이 차는지 어림합니다. ix_kind 로 어림한 X·Y 는 약 10만 행(전체의 약 20%)이라, 10건을 채우는 데 50행 남짓이면 된다는 계산이 51행입니다. '
         '이 계산은 맞는 행이 고르게 퍼져 있다는 가정에 기댑니다. 새 종류처럼 최근에만 생긴 값은 PK 끝에 몰려 있어, 앞에서부터 45만 행을 버린 뒤에야 처음 만납니다. 통계는 오히려 실제(5만 행)보다 많게 어림했으니, 적게 알고 있어서 생긴 일이 아닙니다. '
         '그래서 이런 쿼리는 IGNORE INDEX FOR ORDER BY 로 PK 정렬을 막거나, 값마다 인덱스 순서로 끊어 읽게 바꿉니다. Oracle 에서도 FIRST_ROWS 계열 목표에서 같은 함정이 생깁니다.')

b.fill('정렬에만 PK 를 쓰지 않게 하는 힌트',
       '`WHERE kind IN (\'X\', \'Y\') ORDER BY id LIMIT 10` 에서 PK 를 찾기에는 써도 되지만 정렬에는 쓰지 말라고 알려 주는 힌트입니다. 빈칸을 채우세요.',
       'MariaDB 인덱스 힌트에는 어디에 쓰지 말지 고르는 FOR 절이 있습니다.',
       'SELECT id, kind, user_id FROM events IGNORE INDEX FOR {0} BY (PRIMARY) WHERE kind IN (\'X\', \'Y\') ORDER BY id LIMIT 10',
       ['ORDER', 'GROUP', 'JOIN', 'SORT', 'LIMIT', 'RANGE'], [0],
       '`IGNORE INDEX FOR ORDER BY (PRIMARY)` 는 PK 를 정렬 순서로 쓰는 계획만 빼고, 행 찾기에는 계속 쓸 수 있게 둡니다. FOR 절로 고를 수 있는 것은 JOIN(행 찾기), ORDER BY, GROUP BY 세 가지입니다. '
       'FOR JOIN 으로 막으면 정렬은 여전히 PK 로 할 수 있어 같은 문제가 남습니다. 힌트는 데이터 분포가 바뀌면 오히려 해가 될 수 있으니, 왜 붙였는지 주석으로 남겨 둡니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q1.sql)"   # Using filesort

# 더한 값이 아니라 원래 열(created_at)로 정렬한다. 모두 9시간씩 더하므로 순서는 같다
```edit /root/tune/q1.sql
-SELECT id, amount, created_at + INTERVAL 9 HOUR AS created_kst FROM orders WHERE status = 'B' ORDER BY created_kst DESC LIMIT 20;
+SELECT id, amount, created_at + INTERVAL 9 HOUR AS created_kst FROM orders
+WHERE status = 'B' ORDER BY created_at DESC LIMIT 20;
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q1.sql)"   # filesort 없음: 인덱스를 뒤에서부터 20건
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q1.sql) SHOW SESSION STATUS LIKE 'Handler_read%';"   # 20''',
    2: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q2.sql)"   # ALL + Using filesort

# SQL_CALC_FOUND_ROWS 를 지운다. 이것이 있으면 20건을 찾고도 끝까지 센다
```edit /root/tune/q2.sql
-SELECT SQL_CALC_FOUND_ROWS id, amount, created_at FROM orders WHERE status = 'B' ORDER BY created_at DESC LIMIT 20;
+SELECT id, amount, created_at FROM orders WHERE status = 'B' ORDER BY created_at DESC LIMIT 20;
```

mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q2.sql) SHOW SESSION STATUS LIKE 'Handler_read%';"   # 20

# 건수는 따로: 정확한 수가 필요하면 COUNT(*) 를 캐시해 두고, '다음 페이지가 있는지' 만 필요하면 LIMIT 21 로 한 건 더 읽어 본다''',
    3: '''mariadb shop -e "ANALYZE $(cat ~/tune/q3.sql)"   # index PRIMARY, rows 51 / r_rows 45만

# 정렬 때문에 PK 를 고르지 않게 힌트를 붙인다
```edit /root/tune/q3.sql
-SELECT id, kind, user_id FROM events WHERE kind IN ('X', 'Y') ORDER BY id LIMIT 10;
+SELECT id, kind, user_id FROM events IGNORE INDEX FOR ORDER BY (PRIMARY)
+WHERE kind IN ('X', 'Y') ORDER BY id LIMIT 10;
```

mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q3.sql) SHOW SESSION STATUS LIKE 'Handler_read%';"   # 5만여: ix_kind 로 X·Y 를 읽고 정렬

# 더 줄이려면: 값마다 ORDER BY id LIMIT 10 (ix_kind 는 kind 안에서 id 순서) 을 UNION ALL 로 합친 뒤 다시 LIMIT 10 → 50여 행
#   (SELECT id, kind, user_id FROM events WHERE kind = 'X' ORDER BY id LIMIT 10) UNION ALL
#   (SELECT id, kind, user_id FROM events WHERE kind = 'Y' ORDER BY id LIMIT 10) ORDER BY id LIMIT 10;''',
})

if __name__ == '__main__':
    preview(b)
