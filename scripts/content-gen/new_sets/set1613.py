import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put, save_ref, same_result, reads_below, pages_below, one_select, REF
# 세트 1613: 소트·페이징 튜닝 실습 (SQL 튜닝 단원 175, 1612 뒤). docs/specs/spec_sql_tuning_category.md
# etude-linux-db(MariaDB 10.6.23), sqlt_lab.SHOP + ix_status_created(status, created_at) 에서 잰 값(2026-12-17):
#  1 WHERE status='A' ORDER BY created_at, id LIMIT 200000, 20 → range ix_status_created, Handler 합 200020, ANALYZE pages_accessed 합 600277
#    id 만 먼저 고르는 파생 표(인덱스만 읽음) + PK 로 20행 조인 → Handler 합 200102(비슷), pages_accessed 합 265, 결과 같음
#    Handler 합은 보조 인덱스 → 표 행 찾기(랜덤 액세스)를 세지 않아 두 쿼리가 비슷하다. 그래서 1 은 pages_accessed(sqlt_lab.pages_below)로 채점한다.
#  2 WHERE status IN ('D','E') ORDER BY created_at DESC, id DESC LIMIT 20 → "Using where; Using index; Using filesort", Handler 합 25002
#    status 마다 LIMIT 20 을 한 UNION ALL + 바깥 ORDER BY LIMIT 20 → 101, 결과 같음
# keyset 페이징(506·657·924·926)은 다른 세트에 있어, 여기서는 OFFSET 을 유지해야 할 때의 늦은 행 찾기와 IN 목록 정렬을 다룬다.

Q1 = "SELECT id, cust_id, amount, created_at, memo FROM orders WHERE status = 'A' ORDER BY created_at, id LIMIT 200000, 20"
Q2 = "SELECT id, status, created_at FROM orders WHERE status IN ('D', 'E') ORDER BY created_at DESC, id DESC LIMIT 20"
BASE = SHOP + "CREATE INDEX ix_status_created ON orders (status, created_at); " + ANALYZED('orders', 'customers')
IDX_SAME = ("[ \"$(mariadb -N shop -e \"SELECT GROUP_CONCAT(CONCAT(TABLE_NAME, '.', INDEX_NAME, '.', SEQ_IN_INDEX, '.', COLUMN_NAME) ORDER BY TABLE_NAME, INDEX_NAME, SEQ_IN_INDEX) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA='shop'\")\" "
            "= 'customers.PRIMARY.1.id,orders.ix_status_created.1.status,orders.ix_status_created.2.created_at,orders.PRIMARY.1.id' ]")


def paren(cmd):
    """UNION 의 첫 갈래를 괄호로 시작하는 문장도 SELECT 한 문장으로 받는다(첫 낱말 검사만 넓힌다)."""
    old = "'^[[:space:]]*(select|with)[[:space:]]'"
    assert old in cmd
    return cmd.replace(old, "'^[[:space:]]*[(]*[[:space:]]*(select|with)[[:space:]]'")


b = SetBuilder(1613, '소트·페이징 튜닝 실습: 깊은 쪽 번호는 id 만 먼저 고르고, IN 목록 정렬은 값마다 잘라 합치기',
               '관리 화면의 1만 번째 쪽처럼 OFFSET 이 깊으면 버릴 20만 행도 표에서 하나씩 찾아 읽습니다. id 만 인덱스로 고른 뒤 필요한 20행만 표에서 찾게 바꿉니다(늦은 행 찾기). '
               '`status IN (...) ORDER BY 시각 LIMIT 20` 은 인덱스가 값마다 따로 정렬돼 있어 전체를 정렬하는데, 값마다 20개씩 잘라 합치면 정렬할 것이 40개로 줄어듭니다.',
               'linux-db', 'SQL 튜닝', 175, 20, '📑',
               [{"title": "LIMIT 최적화", "url": "https://mariadb.com/kb/en/limit/"},
                {"title": "ANALYZE 문(r_engine_stats)", "url": "https://mariadb.com/kb/en/analyze-statement/"},
                {"title": "UNION", "url": "https://mariadb.com/kb/en/union/"}], 1613)
b.use_case = 'OFFSET 이 깊은 목록이나 여러 상태를 섞은 최신 목록이 느릴 때 인덱스를 늘리지 않고 쿼리 모양으로 읽는 양을 줄일 때'

b.nt('깊은 쪽 번호: id 만 먼저 고르기',
     f'관리 화면의 1만 번째 쪽(한 쪽 20건)을 여는 쿼리입니다. 화면이 쪽 번호로 이동하는 방식이라 OFFSET 은 그대로 써야 합니다. 쿼리는 `~/tune/q1.sql` 에 있습니다.\n\n```sql\n{Q1};\n```\n\n'
     '인덱스는 `(status, created_at)` 하나뿐이고 **인덱스는 바꾸지 않습니다**. 쿼리를 고쳐서 실제로 읽는 InnoDB 페이지 수(ANALYZE FORMAT=JSON 의 `pages_accessed` 합)를 **5000 미만**으로 줄이세요. 결과(순서 포함)는 같아야 합니다.',
     '`ANALYZE FORMAT=JSON` 에서 orders 의 `r_engine_stats.pages_accessed` 를 보세요. 버릴 20만 행도 memo 를 읽으려고 표(클러스터드 인덱스)를 하나씩 찾아갑니다. '
     'status·created_at·id 는 보조 인덱스 항목에 모두 들어 있습니다(보조 인덱스에는 PK 가 붙습니다). 20개의 id 를 먼저 정하고 그 20행만 표에서 읽으면 됩니다.',
     "cd ~/tune\nmariadb shop -e \"ANALYZE FORMAT=JSON $(cat q1.sql)\" | grep -E 'r_rows|pages_accessed'   # 20만 행, 60만 페이지\n"
     "cat > q1.sql <<'EOF'\nSELECT o.id, o.cust_id, o.amount, o.created_at, o.memo\nFROM orders o\n"
     "JOIN (SELECT id FROM orders WHERE status = 'A' ORDER BY created_at, id LIMIT 200000, 20) t ON t.id = o.id\nORDER BY o.created_at, o.id;\nEOF\n"
     "mariadb shop -e \"ANALYZE FORMAT=JSON $(cat q1.sql)\" | grep -E 'r_rows|pages_accessed'   # 안쪽은 인덱스만(Using index), 표는 20행만: 수백 페이지\n"
     "# 바깥 ORDER BY 가 없으면 조인 결과의 순서가 보장되지 않는다",
     SETUP(BASE, save_ref('q1', Q1)) + '; ' + put('/root/tune/q1.sql', Q1 + ';\n'),
     [chk('q1.sql 이 SELECT 한 문장이다', one_select('/root/tune/q1.sql')),
      chk('인덱스를 바꾸지 않았다', IDX_SAME),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q1.sql', 'q1')),
      chk('읽은 페이지가 5000 미만이다', pages_below('/root/tune/q1.sql', 5000))])

b.nt('IN 목록 + 최신순: 값마다 잘라 합치기',
     f'"보류(D)·취소(E) 주문 최신 20건" 위젯의 쿼리입니다. `~/tune/q2.sql` 에 있습니다.\n\n```sql\n{Q2};\n```\n\n'
     '인덱스 `(status, created_at)` 가 있는데도 Extra 에 `Using filesort` 가 나오고 D·E 주문 2만5천 건을 모두 읽습니다. **인덱스는 바꾸지 말고** 쿼리를 고쳐 실제로 읽는 행(Handler_read 합)을 **1000 미만**으로 줄이세요. 결과(순서 포함)는 같아야 합니다.',
     '인덱스에서 D 구간과 E 구간은 각각 created_at 순으로 정렬돼 있지만, 두 구간을 합친 순서는 아닙니다. 각 구간에서 최신 20개만 읽으면 합친 최신 20개는 그 40개 안에 반드시 있습니다.',
     "cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q2.sql)\"   # range + Using filesort\n"
     "cat > q2.sql <<'EOF'\n(SELECT id, status, created_at FROM orders WHERE status = 'D' ORDER BY created_at DESC, id DESC LIMIT 20)\nUNION ALL\n"
     "(SELECT id, status, created_at FROM orders WHERE status = 'E' ORDER BY created_at DESC, id DESC LIMIT 20)\nORDER BY created_at DESC, id DESC LIMIT 20;\nEOF\n"
     "mariadb shop -e \"EXPLAIN $(cat q2.sql)\"   # 갈래마다 ref + Using index(정렬 없음), 마지막에 40행만 정렬\n"
     "# 갈래마다 ORDER BY 를 쓰려면 괄호로 감싸야 한다. D·E 는 서로 겹치지 않으므로 UNION ALL",
     SETUP(BASE, save_ref('q2', Q2)) + '; ' + put('/root/tune/q2.sql', Q2 + ';\n'),
     [chk('q2.sql 이 SELECT 한 문장이다', paren(one_select('/root/tune/q2.sql'))),
      chk('인덱스를 바꾸지 않았다', IDX_SAME),
      chk('결과가 원래 쿼리와 같다', paren(same_result('/root/tune/q2.sql', 'q2'))),
      chk('실제로 읽은 행이 1000 미만이다', paren(reads_below('/root/tune/q2.sql', 1000)))])

b.choice('Handler 합으로는 차이가 안 보였다',
         '문제 1 에서 고치기 전과 후의 Handler_read 합은 200020 과 200102 로 거의 같았는데, pages_accessed 합은 600277 과 265 였습니다. Handler 합이 줄지 않은 까닭은?',
         'Handler_read_next 는 인덱스에서 다음 항목으로 넘어갈 때 셉니다. 보조 인덱스 항목에서 PK 로 표 행을 찾으러 가는 일은 어떻게 세어질까요?',
         ['고친 쿼리도 사실 표 행 20만 개를 읽었고, pages_accessed 는 캐시에 있던 페이지를 빼고 센다',
          '둘 다 인덱스 항목 20만 개를 지나며, 표를 찾아가는 횟수는 Handler 합에 안 잡힌다',
          '파생 표를 만들 때 임시 표에 20만 행을 쓰고 읽어서 Handler 합이 늘었다',
          'ANALYZE 와 Handler 는 서로 다른 통계 표본을 써서 원래 값이 맞지 않는다'],
         1,
         '두 쿼리 모두 `(status, created_at)` 인덱스에서 20만 개의 항목을 지나가므로 Handler_read_next 는 같습니다. 차이는 항목마다 클러스터드 인덱스(표)를 다시 찾아가느냐입니다. 원래 쿼리는 memo 를 내야 해서 20만 번 표를 찾아갔고(페이지 60만), 고친 쿼리는 인덱스만 읽어(Using index) 20개의 id 를 정한 뒤 20번만 찾아갔습니다. '
         'Oracle 에서는 이 "표 랜덤 액세스"가 실행계획의 TABLE ACCESS BY INDEX ROWID 의 횟수(Starts·A-Rows)로 보입니다. 읽는 양을 볼 때 무엇을 세는 지표인지 먼저 확인합니다.')

b.fill('늦은 행 찾기(Deferred Join)',
       '깊은 OFFSET 쿼리를 "id 만 먼저 고르고 나중에 행을 찾는" 모양으로 바꿉니다. 빈칸을 채우세요.',
       '안쪽은 인덱스에 든 열만 써야 표를 읽지 않습니다. 바깥은 찾은 20행의 순서를 다시 정해야 합니다.',
       "SELECT o.* FROM orders o\nJOIN (SELECT {0} FROM orders WHERE status = 'A'\n      ORDER BY created_at, id LIMIT 200000, 20) t ON t.id = o.id\n{1} o.created_at, o.id;",
       ['id', 'memo', '*', 'ORDER BY', 'GROUP BY', 'LIMIT'], [0, 3],
       '안쪽 파생 표가 `id` 만 고르면 `(status, created_at)` 보조 인덱스(뒤에 PK id 가 붙음)만으로 처리되어 표를 읽지 않습니다. `memo` 나 `*` 를 고르면 다시 20만 번 표를 찾아갑니다. '
       '조인 결과의 순서는 보장되지 않으므로 바깥에 `ORDER BY` 를 다시 씁니다. 근본적으로는 OFFSET 대신 마지막으로 본 값으로 이어 읽는 keyset 페이징이 가장 싸지만, 쪽 번호로 바로 이동해야 하는 화면에서는 이 방법을 씁니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''mariadb shop -e "ANALYZE FORMAT=JSON $(cat ~/tune/q1.sql)" | grep -E 'r_rows|pages_accessed'   # 20만 행, 60만 페이지

# 안쪽에서 id 20개만 먼저 고르고, 그 20건만 표에서 읽는다. 안쪽은 인덱스만 읽어도 된다
```edit /root/tune/q1.sql
-SELECT id, cust_id, amount, created_at, memo FROM orders WHERE status = 'A' ORDER BY created_at, id LIMIT 200000, 20;
+SELECT o.id, o.cust_id, o.amount, o.created_at, o.memo
+FROM orders o
+JOIN (SELECT id FROM orders WHERE status = 'A' ORDER BY created_at, id LIMIT 200000, 20) t ON t.id = o.id
+ORDER BY o.created_at, o.id;
```

mariadb shop -e "ANALYZE FORMAT=JSON $(cat ~/tune/q1.sql)" | grep -E 'r_rows|pages_accessed'   # 안쪽은 인덱스만(Using index), 표는 20행만: 수백 페이지

# 바깥 ORDER BY 가 없으면 조인 결과의 순서가 보장되지 않는다''',
    2: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q2.sql)"   # range + Using filesort

# 상태마다 최신 20건씩 뽑아 합친 뒤 다시 20건을 고른다
```edit /root/tune/q2.sql
-SELECT id, status, created_at FROM orders WHERE status IN ('D', 'E') ORDER BY created_at DESC, id DESC LIMIT 20;
+(SELECT id, status, created_at FROM orders WHERE status = 'D' ORDER BY created_at DESC, id DESC LIMIT 20)
+UNION ALL
+(SELECT id, status, created_at FROM orders WHERE status = 'E' ORDER BY created_at DESC, id DESC LIMIT 20)
+ORDER BY created_at DESC, id DESC LIMIT 20;
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q2.sql)"   # 갈래마다 ref + Using index(정렬 없음), 마지막에 40행만 정렬

# 갈래마다 ORDER BY 를 쓰려면 괄호로 감싸야 한다. D·E 는 서로 겹치지 않으므로 UNION ALL''',
})

if __name__ == '__main__':
    preview(b)
