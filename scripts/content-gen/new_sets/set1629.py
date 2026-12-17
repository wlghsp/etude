import sys, os, hashlib; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put, save_ref, same_result, plan_has, plan_none, reads_below, body_of
# 세트 1629: 인덱스 실습 3 — 복합 인덱스의 열 순서 (SQL 튜닝 단원 172, 1620 뒤. 실습 비율 보강 두 번째 바퀴). docs/specs/spec_sql_tuning_category.md
# 데이터: sqlt_lab.SHOP. etude-linux-db(MariaDB 10.6.23)에서 잰 값(2026-12-17), 인덱스 ix_created·ix_cust·ix_amount 가 있는 상태:
#  1 status='C' AND created_at>='2026-12-01' → ix_created range, Handler 합 26926 / (status, created_at) 또는 (created_at, status) 2691 (결과 2690건). 한도 5000
#  2 cust_id=777 ORDER BY created_at DESC LIMIT 3 → ix_cust ref + Using filesort, 11 / (cust_id, created_at) 이면 filesort 없이 3. 한도 6
#  3 amount BETWEEN 100 AND 200 AND status IN ('D','E') → ix_amount 5067 / (amount, status) 5019 (범위 열이 앞이라 그대로) / (status, amount) 250. 한도 1000
#  3 의 (amount, status) EXPLAIN: range, key_len 8, Using where; Using index (두 열 길이를 쓰지만 status 는 거르기만 한다)
#  4 정리한 뒤 w1~w5 Handler 합: 5017 / 285 / 11 / 6 / 1431 (한도 6000 / 2000 / 50 / 50 / 2000).
#    앞 열이 같은 인덱스 정리: ix_status·ix_cust 는 ix_status_created·ix_cust_created 의 앞부분이라 지워도 계획이 같다. ix_created 는 아니다

COLS = ("mariadb -N -e \"SELECT GROUP_CONCAT(CONCAT(index_name, ':', column_name) ORDER BY index_name, seq_in_index) "
        "FROM information_schema.statistics WHERE table_schema='shop' AND table_name='orders'\"")


def unchanged(path, query):
    """파일의 쿼리(주석 줄·끝 세미콜론 제외)가 처음 준 것과 글자까지 같은지."""
    return f"[ \"$(printf '%s' \"{body_of(path)}\" | md5sum | cut -c1-32)\" = {hashlib.md5(query.encode()).hexdigest()} ]"


BASE = SHOP + ("CREATE INDEX ix_created ON orders (created_at); CREATE INDEX ix_cust ON orders (cust_id); "
               "CREATE INDEX ix_amount ON orders (amount); " + ANALYZED('orders'))
BASE4 = SHOP + ("CREATE INDEX ix_status ON orders (status); CREATE INDEX ix_status_created ON orders (status, created_at); "
                "CREATE INDEX ix_cust ON orders (cust_id); CREATE INDEX ix_cust_created ON orders (cust_id, created_at); "
                "CREATE INDEX ix_created ON orders (created_at); " + ANALYZED('orders'))
Q1 = "SELECT COUNT(*), SUM(amount) FROM orders WHERE status = 'C' AND created_at >= '2026-12-01'"
Q2 = "SELECT id, amount, created_at FROM orders WHERE cust_id = 777 ORDER BY created_at DESC LIMIT 3"
Q3 = "SELECT COUNT(*), SUM(amount) FROM orders WHERE amount BETWEEN 100 AND 200 AND status IN ('D', 'E')"
W = ["SELECT COUNT(*) FROM orders WHERE status = 'E'",
     "SELECT id, amount FROM orders WHERE status = 'D' AND created_at >= '2026-12-15'",
     "SELECT id, status, amount FROM orders WHERE cust_id = 777",
     "SELECT id FROM orders WHERE cust_id = 777 AND created_at >= '2026-06-01'",
     "SELECT COUNT(*) FROM orders WHERE created_at >= '2026-12-19'"]
W_LIMIT = [6000, 2000, 50, 50, 2000]
HANDLER = "SHOW SESSION STATUS LIKE 'Handler_read%';"
SHOWIDX = "mariadb shop -e \"SELECT index_name, GROUP_CONCAT(column_name ORDER BY seq_in_index) cols FROM information_schema.statistics WHERE table_schema='shop' AND table_name='orders' GROUP BY index_name\""

b = SetBuilder(1629, '인덱스 실습 3: 복합 인덱스의 열 순서 — 두 조건을 다 담기, 정렬까지 담기, 등치 열 먼저, 겹치는 인덱스 정리',
               '주문 50만 건 표에 열 하나짜리 인덱스만 있을 때 생기는 문제를 복합 인덱스로 풉니다. 두 조건을 모두 인덱스 구간에 담고, '
               'ORDER BY 까지 인덱스 순서로 읽어 정렬을 없애고, 범위 열을 앞에 둔 인덱스가 왜 덜 줄이는지 재 보고, 다른 인덱스의 앞부분과 같아 쓸모없어진 인덱스를 정리합니다.',
               'linux-db', 'SQL 튜닝', 172, 50, '🧱',
               [{"title": "복합 인덱스 (Compound Index)", "url": "https://mariadb.com/kb/en/compound-composite-indexes/"},
                {"title": "ORDER BY 최적화", "url": "https://mariadb.com/kb/en/filesort-with-small-limit-optimization/"},
                {"title": "EXPLAIN", "url": "https://mariadb.com/kb/en/explain/"}], 1629)
b.use_case = '열마다 인덱스를 하나씩 만들어 둔 표에서 쿼리가 여전히 많이 읽거나 정렬할 때, 또는 인덱스가 쌓여 쓰기가 느려질 때'

b.nt('두 조건을 다 담는 인덱스',
     '`shop.orders` 에는 열 하나짜리 인덱스 `ix_created (created_at)`, `ix_cust (cust_id)`, `ix_amount (amount)` 가 있습니다. `~/tune/q1.sql` 은 12월의 C 상태 주문을 셉니다.\n\n'
     f'```sql\n{Q1};\n```\n\n'
     '`ix_created` 로 12월 주문을 모두 찾은 뒤, 표에서 status 를 확인해 대부분을 버립니다.\n\n'
     '**쿼리는 그대로 두고** 인덱스를 만들어, 실제로 읽는 행(Handler_read 합)이 **5천 미만**이 되게 하세요.',
     '두 조건이 모두 인덱스 안에 있으면 맞는 항목만 골라 읽을 수 있습니다. EXPLAIN 의 key_len 이 늘어나는지 보세요(DATETIME 5바이트, CHAR(1) 은 문자 집합에 따라 1~4바이트).',
     f"cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q1.sql)\"   # ix_created, key_len 5\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q1.sql) {HANDLER}\"   # 2만 6천여\n"
     "mariadb shop -e \"CREATE INDEX ix_status_created ON orders (status, created_at)\"\n"
     f"mariadb shop -e \"EXPLAIN $(cat q1.sql)\"   # ix_status_created range, key_len 9\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q1.sql) {HANDLER}\"   # 2천 7백여",
     SETUP(BASE, save_ref('q1', Q1)) + '; ' + put('/root/tune/q1.sql', Q1 + ';\n'),
     [chk('q1.sql 의 쿼리를 바꾸지 않았다', unchanged('/root/tune/q1.sql', Q1)),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q1.sql', 'q1')),
      chk('실제로 읽은 행이 5천 미만이다', reads_below('/root/tune/q1.sql', 5000))])

b.nt('정렬까지 인덱스에 담기',
     f'`~/tune/q2.sql` 은 고객 777번의 최근 주문 3건을 보여 줍니다.\n\n```sql\n{Q2};\n```\n\n'
     '`ix_cust` 로 이 고객의 주문 10건을 모두 읽은 뒤 정렬(Extra 의 `Using filesort`)해서 3건을 고릅니다. 주문이 수천 건인 고객이라면 3건을 위해 수천 건을 정렬합니다.\n\n'
     '**쿼리는 그대로 두고** 인덱스를 만들어, 이 쿼리가 **정렬 없이**(Using filesort 없음) 읽고 실제로 읽는 행이 **6 미만**이 되게 하세요.',
     'cust_id 가 하나로 정해지면, 그 안에서 created_at 순서로 정렬된 인덱스를 뒤에서부터 3건만 읽으면 됩니다. 인덱스는 거꾸로도 읽을 수 있습니다.',
     f"cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q2.sql)\"   # ix_cust, Using filesort\n"
     "mariadb shop -e \"CREATE INDEX ix_cust_created ON orders (cust_id, created_at)\"\n"
     f"mariadb shop -e \"EXPLAIN $(cat q2.sql)\"   # ix_cust_created, filesort 없음\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q2.sql) {HANDLER}\"   # 3\n"
     "# 이제 ix_cust 는 ix_cust_created 의 앞부분과 같다(문제 4)",
     SETUP(BASE, save_ref('q2', Q2)) + '; ' + put('/root/tune/q2.sql', Q2 + ';\n'),
     [chk('q2.sql 의 쿼리를 바꾸지 않았다', unchanged('/root/tune/q2.sql', Q2)),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q2.sql', 'q2')),
      chk('정렬(Using filesort)이 없다', plan_none('/root/tune/q2.sql', '$10 ~ /filesort/')),
      chk('실제로 읽은 행이 6 미만이다', reads_below('/root/tune/q2.sql', 6))])

b.nt('범위 열과 등치 열, 무엇을 앞에',
     f'`~/tune/q3.sql` 은 금액이 100~200 인 D·E 상태 주문을 셉니다.\n\n```sql\n{Q3};\n```\n\n'
     '`ix_amount` 로 금액 구간의 5천여 건을 읽은 뒤 status 로 대부분을 버립니다. 동료가 `(amount, status)` 인덱스를 만들면 된다고 합니다. 먼저 그 인덱스를 만들어 읽는 행이 얼마나 줄어드는지 재 보세요.\n\n'
     '**쿼리는 그대로 두고** 인덱스를 만들어, 실제로 읽는 행이 **1천 미만**이 되게 하세요.',
     '인덱스는 첫 열로 정렬되고, 첫 열이 같은 항목끼리만 둘째 열로 정렬됩니다. 첫 열이 범위(BETWEEN)이면 그 구간 안에서 status 는 뒤섞여 있습니다. 첫 열이 등치(IN 의 값 하나하나)라면 어떨까요?',
     "cd ~/tune\nmariadb shop -e \"CREATE INDEX ix_amount_status ON orders (amount, status)\"\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q3.sql) {HANDLER}\"   # 5천여: 금액 구간 전체를 읽고 status 는 걸러 낼 뿐\n"
     "mariadb shop -e \"DROP INDEX ix_amount_status ON orders; CREATE INDEX ix_status_amount ON orders (status, amount)\"\n"
     f"mariadb shop -e \"EXPLAIN $(cat q3.sql)\"   # ix_status_amount range: D 의 100~200, E 의 100~200 두 구간\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q3.sql) {HANDLER}\"   # 250",
     SETUP(BASE, save_ref('q3', Q3)) + '; ' + put('/root/tune/q3.sql', Q3 + ';\n'),
     [chk('q3.sql 의 쿼리를 바꾸지 않았다', unchanged('/root/tune/q3.sql', Q3)),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q3.sql', 'q3')),
      chk('실제로 읽은 행이 1천 미만이다', reads_below('/root/tune/q3.sql', 1000))])

wl_files = '; '.join(put(f'/root/tune/w{i + 1}.sql', q + ';\n') for i, q in enumerate(W))
b.nt('겹치는 인덱스 정리',
     '`shop.orders` 에 인덱스가 다섯 개 쌓였습니다. 행을 넣고 바꿀 때마다 인덱스 다섯 개를 모두 고쳐야 합니다. `~/tune/w1.sql` ~ `w5.sql` 은 이 표에서 자주 도는 쿼리입니다.\n\n'
     '**다른 인덱스가 있으면 하는 일이 없는 인덱스만** 지우세요. 지운 뒤에도 w1~w5 가 모두 인덱스로 읽어야 합니다(지우기 전과 거의 같은 행 수). 인덱스를 새로 만들거나 바꾸지는 않습니다.',
     '인덱스 (a, b) 는 a 로만 찾는 일도 할 수 있습니다. 반대로 (b) 하나로 찾는 일은 (a, b) 가 대신하지 못합니다. 열 목록이 다른 인덱스의 앞부분과 같은 인덱스를 찾아보세요.',
     f"cd ~/tune\n{SHOWIDX}\n"
     "# ix_status (status) 는 ix_status_created (status, created_at) 의 앞부분, ix_cust (cust_id) 는 ix_cust_created 의 앞부분\n"
     "# ix_created (created_at) 는 어느 인덱스의 앞부분도 아니다: w5 가 쓴다\n"
     "mariadb shop -e \"DROP INDEX ix_status ON orders; DROP INDEX ix_cust ON orders\"\n"
     "for f in w*.sql; do mariadb shop -e \"EXPLAIN $(cat $f)\"; done   # 모두 ix_..._created 나 ix_created 를 쓴다",
     SETUP(BASE4) + '; ' + wl_files,
     [chk('ix_status 와 ix_cust 를 지웠고 나머지 인덱스는 그대로다',
          f"[ \"$({COLS})\" = 'ix_created:created_at,ix_cust_created:cust_id,ix_cust_created:created_at,ix_status_created:status,ix_status_created:created_at,PRIMARY:id' ]")]
     + [chk(f'w{i + 1}.sql 을 바꾸지 않았고 읽는 행이 {lim} 미만이다',
            unchanged(f'/root/tune/w{i + 1}.sql', q) + ' && ' + reads_below(f'/root/tune/w{i + 1}.sql', lim))
        for i, (q, lim) in enumerate(zip(W, W_LIMIT))])

b.choice('(amount, status) 가 덜 줄인 까닭',
         '문제 3 에서 `(amount, status)` 인덱스는 key_len 이 8 로 두 열을 다 쓰는 것처럼 보였지만 읽은 행은 5천여 건 그대로였습니다. 까닭으로 맞는 것은?',
         '인덱스 안에서 amount 가 100 인 항목과 101 인 항목 사이에 status 는 어떤 순서로 놓여 있을까요?',
         ['첫 열이 범위라 그 구간 안에서 status 가 정렬돼 있지 않아, 다 읽고 걸러야 한다',
          'IN 목록은 인덱스로 찾을 수 없어서, status 조건은 표를 다시 읽은 뒤에만 비교할 수 있다',
          'CHAR(1) 열은 인덱스에서 1바이트만 저장되므로 D 와 E 를 서로 구별하지 못한다',
          '인덱스를 막 만들어 통계가 없어서, 옵티마이저가 status 열을 쓰지 않는 계획을 골랐다'],
         0,
         '복합 인덱스는 첫 열 순서로 정렬되고, 첫 열 값이 같은 항목끼리만 둘째 열로 정렬됩니다. amount 가 100~200 인 구간에는 amount 값이 101개 있고 그 각각 안에서만 status 가 정렬돼 있으니, '
         '"status 가 D 또는 E" 를 하나의 연속 구간으로 잡을 수 없습니다. 그래서 구간 전체(5천여 항목)를 읽으며 status 를 인덱스 안에서 걸러 낼 뿐입니다(Using where; Using index). '
         '`(status, amount)` 는 D 안의 100~200, E 안의 100~200 두 구간만 읽습니다. 그래서 "등치 조건 열을 앞에, 범위 조건 열을 뒤에" 둡니다. '
         'IN 은 등치 여러 개라 인덱스로 찾을 수 있고(문제 3 정답), 통계가 문제였다면 계획이 달라졌을 텐데 같은 인덱스로 같은 구간을 읽었습니다. Oracle 에서도 같은 원리로 범위 열 뒤의 조건은 액세스가 아닌 필터 조건이 됩니다.')

b.fill('등치와 정렬을 담는 인덱스 열 순서',
       '`SELECT * FROM members WHERE region = ? ORDER BY joined_at DESC LIMIT 20` 이 정렬 없이 20건만 읽게 하는 인덱스의 열 순서를 고르세요.',
       '등치 조건 열의 값이 정해지면 그 안에서 다음 열의 순서대로 읽을 수 있습니다.',
       'CREATE INDEX ix ON members ({0}, {1})',
       ['region', 'joined_at', 'id', 'name'], [0, 1],
       '등치 조건 열 region 을 앞에 두면 region 값이 정해진 구간 안에서 항목이 joined_at 순서로 놓입니다. 그 구간을 뒤에서부터 20건만 읽으면 정렬이 필요 없습니다(문제 2). '
       '순서를 바꿔 (joined_at, region) 으로 만들면 joined_at 순서로 읽으며 region 을 걸러야 해서, 맞는 지역의 회원이 드물수록 많이 읽습니다. '
       '조건이 범위(region IN 여러 값, 또는 >=)로 바뀌면 그 구간 안에서 joined_at 순서가 깨져 다시 정렬하게 된다는 점도 기억해 두세요.')

if __name__ == '__main__':
    preview(b)
