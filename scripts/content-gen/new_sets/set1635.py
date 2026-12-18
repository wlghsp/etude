import sys, os, hashlib; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put, save_ref, same_result, plan_has, reads_below, pages_below, one_select, body_of
# 세트 1635: 인덱스 실습 4 (SQL 튜닝 단원 172, 1629 뒤. 실습 비율 보강 두 번째 바퀴). docs/specs/spec_sql_tuning_category.md
# 데이터: sqlt_lab.SHOP. etude-linux-db(MariaDB 10.6.23)에서 잰 값(2026-12-18):
#  1 SELECT COUNT(*) FROM orders, PK 만 → index PRIMARY, pages_accessed 1492 / 좁은 보조 인덱스 (status) → index ix_status, 355. 한도 600
#  2 MAX(created_at) WHERE status='B' → ALL, Handler 합 500001 / (status, created_at) → Select tables optimized away, 1. 한도 10
#  3 NOT IN ('A','B','C') 의 COUNT·SUM, ix_status 가 있을 때 옵티마이저가 range ix_status 를 고름 → Handler 25004 인데 pages 75025
#    / IGNORE INDEX 로 풀 스캔 1492, (status, amount) 커버링 32. 한도 1600 페이지

COLS = ("mariadb -N -e \"SELECT GROUP_CONCAT(CONCAT(index_name, ':', column_name) ORDER BY index_name, seq_in_index) "
        "FROM information_schema.statistics WHERE table_schema='shop' AND table_name='orders'\"")


def unchanged(path, query):
    """파일의 쿼리(주석 줄·끝 세미콜론 제외)가 처음 준 것과 글자까지 같은지."""
    return f"[ \"$(printf '%s' \"{body_of(path)}\" | md5sum | cut -c1-32)\" = {hashlib.md5(query.encode()).hexdigest()} ]"


BASE = SHOP + ANALYZED('orders')
BASE3 = SHOP + "CREATE INDEX ix_status ON orders (status); " + ANALYZED('orders')
Q1 = "SELECT COUNT(*) FROM orders"
Q2 = "SELECT MAX(created_at) FROM orders WHERE status = 'B'"
Q3 = "SELECT COUNT(*), SUM(amount) FROM orders WHERE status NOT IN ('A', 'B', 'C')"
HANDLER = "SHOW SESSION STATUS LIKE 'Handler_read%';"
PAGES = "grep -o '\"pages_accessed\": [0-9]*'"

b = SetBuilder(1635, '인덱스 실습 4: 건수는 좁은 인덱스로 세기, 최댓값은 인덱스 끝 한 칸, 옵티마이저가 고른 인덱스가 페이지를 더 읽을 때',
               '주문 50만 건 표에서 인덱스의 생김새를 이용하는 문제 셋을 풉니다. 표 전체 건수를 가장 좁은 인덱스로 세게 하고, 조건별 최댓값을 인덱스 끝 한 칸만 읽어 얻고, '
               '옵티마이저가 "행 수가 적다" 며 고른 보조 인덱스가 실제로는 풀 스캔의 50배 페이지를 읽는 것을 재서 고칩니다.',
               'linux-db', 'SQL 튜닝', 172, 60, '📏',
               [{"title": "ANALYZE FORMAT=JSON (r_engine_stats)", "url": "https://mariadb.com/kb/en/analyze-format-json/"},
                {"title": "MIN/MAX 최적화", "url": "https://mariadb.com/kb/en/min-max-optimization/"},
                {"title": "인덱스 힌트 (IGNORE INDEX)", "url": "https://mariadb.com/kb/en/ignore-index/"}], 1635)
b.use_case = '건수·최댓값처럼 단순한 집계가 표 전체를 읽거나, 인덱스를 쓰는데도 풀 스캔보다 느릴 때'

b.nt('건수는 좁은 인덱스로 세기',
     '`shop.orders` 에는 PK 만 있습니다. 관리 화면 첫 줄에 뜨는 `~/tune/q1.sql` 입니다.\n\n'
     f'```sql\n{Q1};\n```\n\n'
     'InnoDB 는 건수를 따로 적어 두지 않아서 어떤 인덱스든 처음부터 끝까지 세어야 합니다. 지금은 PK(행 전체가 들어 있는 클러스터드 인덱스)를 셉니다.\n\n'
     '**쿼리는 그대로 두고** 인덱스를 만들어, 이 쿼리가 InnoDB 에서 읽는 페이지(`ANALYZE FORMAT=JSON` 의 `pages_accessed` 합)가 **600 미만**이 되게 하세요.',
     '모든 인덱스에는 표의 모든 행이 한 번씩 들어 있습니다. 같은 행 수를 세는데 항목 하나가 작으면 페이지가 적습니다. 가장 짧은 열 하나로 만든 보조 인덱스에는 그 열과 PK 만 들어 있습니다.',
     f"cd ~/tune\nmariadb shop -e \"ANALYZE FORMAT=JSON $(cat q1.sql)\" | {PAGES}   # 1492\n"
     "mariadb shop -e \"CREATE INDEX ix_status ON orders (status)\"\n"
     f"mariadb shop -e \"EXPLAIN $(cat q1.sql)\"   # index ix_status, Using index\n"
     f"mariadb shop -e \"ANALYZE FORMAT=JSON $(cat q1.sql)\" | {PAGES}   # 3백여",
     SETUP(BASE, save_ref('q1', Q1)) + '; ' + put('/root/tune/q1.sql', Q1 + ';\n'),
     [chk('q1.sql 의 쿼리를 바꾸지 않았다', unchanged('/root/tune/q1.sql', Q1)),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q1.sql', 'q1')),
      chk('읽은 페이지 합이 600 미만이다', pages_below('/root/tune/q1.sql', 600))])

b.nt('최댓값은 인덱스 끝 한 칸',
     f'`~/tune/q2.sql` 은 B 상태 주문 가운데 가장 최근 시각을 구합니다.\n\n```sql\n{Q2};\n```\n\n'
     '**쿼리는 그대로 두고** 인덱스를 만들어, 실제로 읽는 행(Handler_read 합)이 **10 미만**이 되게 하세요.',
     'status 가 B 인 항목들이 created_at 순서로 줄지어 있다면, 최댓값은 그 줄의 맨 끝 하나입니다. EXPLAIN 의 Extra 에 무엇이 나오는지 보세요.',
     f"cd ~/tune\nmariadb shop -e \"FLUSH STATUS; $(cat q2.sql) {HANDLER}\"   # 50만\n"
     "mariadb shop -e \"CREATE INDEX ix_status_created ON orders (status, created_at)\"\n"
     f"mariadb shop -e \"EXPLAIN $(cat q2.sql)\"   # Select tables optimized away: 계획을 세우며 이미 답을 찾았다\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q2.sql) {HANDLER}\"   # 1",
     SETUP(BASE, save_ref('q2', Q2)) + '; ' + put('/root/tune/q2.sql', Q2 + ';\n'),
     [chk('q2.sql 의 쿼리를 바꾸지 않았다', unchanged('/root/tune/q2.sql', Q2)),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q2.sql', 'q2')),
      chk('실제로 읽은 행이 10 미만이다', reads_below('/root/tune/q2.sql', 10))])

b.nt('옵티마이저가 고른 인덱스가 페이지를 더 읽는다',
     f'`shop.orders` 에 `ix_status (status)` 가 있습니다. `~/tune/q3.sql` 은 D·E 상태(전체의 5%) 주문의 건수와 금액 합을 구합니다.\n\n```sql\n{Q3};\n```\n\n'
     '옵티마이저는 ix_status 로 2만 5천 행만 읽는 계획을 고릅니다. `ANALYZE FORMAT=JSON` 으로 InnoDB 가 실제로 들여다본 페이지(`pages_accessed`)를 풀 스캔과 비교해 보세요.\n\n'
     '`~/tune/q3.sql` 을 **같은 결과**를 내면서 읽은 페이지 합이 **1600 미만**이 되게 고치세요. 쿼리를 고쳐도 되고, 인덱스를 더해도 됩니다.',
     '보조 인덱스로 찾은 항목마다 표(클러스터드 인덱스)를 루트부터 다시 찾아갑니다. 행 수로는 5%지만 찾아갈 때마다 몇 페이지씩 읽습니다. 표를 찾아가지 않거나, 차라리 표를 한 번에 훑는 방법을 생각해 보세요.',
     f"cd ~/tune\nmariadb shop -e \"ANALYZE FORMAT=JSON $(cat q3.sql)\" | {PAGES}   # 7만 5천\n"
     f"mariadb shop -e \"ANALYZE FORMAT=JSON SELECT COUNT(*), SUM(amount) FROM orders IGNORE INDEX (ix_status) WHERE status NOT IN ('A', 'B', 'C')\" | {PAGES}   # 1492: 풀 스캔이 50배 적다\n"
     "# 방법 1: 쿼리에 IGNORE INDEX (ix_status) 를 붙인다\n# 방법 2: 표를 찾아가지 않게 커버링 인덱스를 더한다\n"
     "mariadb shop -e \"CREATE INDEX ix_status_amount ON orders (status, amount)\"\n"
     f"mariadb shop -e \"ANALYZE FORMAT=JSON $(cat q3.sql)\" | {PAGES}   # 수십",
     SETUP(BASE3, save_ref('q3', Q3)) + '; ' + put('/root/tune/q3.sql', Q3 + ';\n'),
     [chk('q3.sql 이 SELECT 한 문장이다', one_select('/root/tune/q3.sql')),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q3.sql', 'q3')),
      chk('읽은 페이지 합이 1600 미만이다', pages_below('/root/tune/q3.sql', 1600))])

b.choice('행은 적게, 페이지는 많이',
         '문제 3 에서 ix_status 로 읽은 행은 2만 5천(전체의 5%)인데, 읽은 페이지는 풀 스캔(1492)의 50배였습니다. 까닭으로 맞는 것은?',
         '보조 인덱스 항목에는 status 와 PK 만 있습니다. amount 는 어디서 가져와야 할까요?',
         ['찾은 항목마다 amount 를 가지러 표를 루트부터 다시 찾아가 몇 페이지씩 읽는다',
          'NOT IN 은 인덱스로 찾을 수 없어서 ix_status 를 처음부터 끝까지 모두 읽었다',
          '보조 인덱스의 페이지는 표의 페이지보다 작아서 같은 양을 담으려면 더 많이 필요하다',
          'ANALYZE 로 실행하면 통계를 다시 모으느라 표 전체를 한 번 더 읽기 때문이다'],
         0,
         '보조 인덱스로 찾은 2만 5천 항목마다 amount 를 가지러 클러스터드 인덱스를 루트부터 내려가야 합니다(트리 높이만큼 몇 페이지). 행들이 표 곳곳에 흩어져 있어 같은 페이지를 다시 들르는 일도 많습니다. '
         '풀 스캔은 표의 잎 페이지 1492개를 한 번씩만 읽습니다. 옵티마이저의 비용 계산은 이 차이를 충분히 반영하지 못해 행 수가 적은 쪽을 고르기도 하니, 의심스러우면 pages_accessed 로 재 봅니다. '
         'NOT IN 은 A·B·C 를 뺀 나머지 구간(여러 개의 범위)으로 바뀌어 인덱스를 썼고(type range), ANALYZE 는 쿼리를 실행할 뿐 통계를 다시 모으지 않습니다. Oracle 에서 클러스터링 팩터가 나쁜 인덱스의 테이블 액세스 비용과 같은 이야기입니다.')

b.fill('표를 찾아가지 않는 인덱스',
       '`SELECT COUNT(*), SUM(amount) FROM orders WHERE status IN (\'D\', \'E\')` 가 표를 찾아가지 않고 인덱스만 읽게 하는 인덱스의 열 순서를 고르세요.',
       '조건 열로 구간을 잡고, 고르기만 하는 열은 뒤에 둡니다.',
       'CREATE INDEX ix ON orders ({0}, {1})',
       ['status', 'amount', 'id', 'created_at'], [0, 1],
       '(status, amount) 는 status 로 D·E 구간을 잡고, 그 안에 amount 가 함께 있어 표를 찾아가지 않습니다(Extra 에 Using index). 순서를 바꾼 (amount, status) 도 인덱스만 읽을 수는 있지만 status 로 구간을 잡지 못해 인덱스 전체를 훑습니다. '
       'id 는 PK 라 모든 보조 인덱스에 이미 들어 있어 따로 넣을 필요가 없습니다.')

if __name__ == '__main__':
    preview(b)
