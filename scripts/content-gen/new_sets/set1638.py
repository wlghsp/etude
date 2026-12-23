import sys, os, hashlib; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put, save_ref, same_result, reads_below, one_select, body_of, data_same
# 세트 1638: 집계·임시 표 실습 4 (SQL 튜닝 단원 175, 1632 뒤. 실습 비율 보강 두 번째 바퀴). docs/specs/spec_sql_tuning_category.md
# 데이터: sqlt_lab.SHOP. etude-linux-db(MariaDB 10.6.23)에서 잰 값(2026-12-18). 임시 표 수는 쿼리 뒤 SHOW SESSION STATUS 로 읽는다(SHOW 자신은 세지 않음)
#  1 상태별 합계 + 전체 합계를 UNION ALL 두 번 훑기 → Handler 합 1000002 / GROUP BY status WITH ROLLUP 한 번 500001. 한도 600000
#  2 12월 E·D 주문을 UNION 으로 합침 → Created_tmp_tables 1 (중복 제거용) / 두 갈래가 겹치지 않으니 UNION ALL 이면 0, 결과·순서 같음
#  3 문의 10만 건의 category 가 TEXT 라 GROUP BY 임시 표가 처음부터 디스크(Aria): Created_tmp_disk_tables 1, Handler_tmp_write 100000
#    / CAST(category AS CHAR(10)) 이나 열을 VARCHAR 로 바꾸면 메모리 임시 표, 디스크 0
#  4 들어온 주문 30만 건의 ext_no 중복 찾기 GROUP BY HAVING → 임시 표가 16M 를 넘어 디스크로(Created_tmp_tables 2, disk 1) / (ext_no) 인덱스면 임시 표 0. 중복 60 건


def counter(path, var):
    """학습자 쿼리를 읽기 전용 트랜잭션에서 한 번 실행한 뒤 세션 상태 변수 하나의 값. 실패하면 빈 값."""
    return (f"printf 'FLUSH STATUS; START TRANSACTION READ ONLY; SET STATEMENT max_statement_time=5 FOR %s; ROLLBACK; SHOW SESSION STATUS LIKE \"{var}\";' "
            f"\"{body_of(path)}\" | mariadb -N shop 2>/dev/null | awk '$1 == \"{var}\" {{print $2}}'")


def counter_is(path, var, want):
    return one_select(path) + " && " + data_same() + f" && n=\"$({counter(path, var)})\" && [ \"$n\" = {want} ]"


Q1 = "SELECT status, COUNT(*), SUM(amount) FROM orders GROUP BY status UNION ALL SELECT '합계', COUNT(*), SUM(amount) FROM orders"
Q2 = ("SELECT id, cust_id, amount FROM orders WHERE status = 'E' AND created_at >= '2026-12-01' "
      "UNION SELECT id, cust_id, amount FROM orders WHERE status = 'D' AND created_at >= '2026-12-01'")
Q3 = "SELECT category, COUNT(*) FROM tickets GROUP BY category"
Q4 = "SELECT ext_no, COUNT(*) FROM imports GROUP BY ext_no HAVING COUNT(*) > 1"
BASE1 = SHOP + ANALYZED('orders')
BASE2 = SHOP + "CREATE INDEX ix_status_created ON orders (status, created_at); " + ANALYZED('orders')
BASE3 = (SHOP + "CREATE TABLE tickets (id INT PRIMARY KEY, cust_id INT NOT NULL, category TEXT NOT NULL, body TEXT NOT NULL, KEY ix_cust (cust_id)) ENGINE=InnoDB; "
         "INSERT INTO tickets SELECT seq, (seq * 11) % 50000, ELT(1 + seq % 6, '배송', '환불', '교환', '결제', '회원', '기타'), REPEAT('본문', 20 + seq % 30) FROM seq_1_to_100000; "
         + ANALYZED('tickets'))
BASE4 = (SHOP + "CREATE TABLE imports (id INT PRIMARY KEY, ext_no VARCHAR(20) NOT NULL, amount INT NOT NULL) ENGINE=InnoDB; "
         "INSERT INTO imports SELECT seq, CONCAT('X', LPAD(IF(seq % 5000 = 0, seq - 1, seq), 9, '0')), seq % 1000 FROM seq_1_to_300000; "
         + ANALYZED('imports'))
STATUS = "SHOW SESSION STATUS LIKE 'Created_tmp%'; SHOW SESSION STATUS LIKE 'Handler_tmp_write';"

b = SetBuilder(1638, '소트·그룹 실습 4: 소계를 한 번에, 필요 없는 중복 제거, TEXT 열이 부르는 디스크 임시 표, 인덱스로 임시 표 없이 그룹 짓기',
               '집계 쿼리가 몰래 만드는 일을 줄이는 문제 넷을 풉니다. 같은 표를 두 번 훑는 소계 보고서를 한 번에 끝내고, 겹칠 일 없는 UNION 의 중복 제거를 빼고, '
               'TEXT 열 때문에 처음부터 디스크로 가는 임시 표와 너무 커서 디스크로 넘치는 임시 표를 세션 카운터로 재서 없앱니다.',
               'linux-db', 'SQL 튜닝', 175, 50, '🧮',
               [{"title": "GROUP BY ... WITH ROLLUP", "url": "https://mariadb.com/kb/en/select-with-rollup/"},
                {"title": "UNION", "url": "https://mariadb.com/kb/en/union/"},
                {"title": "Server Status Variables (Created_tmp_disk_tables)", "url": "https://mariadb.com/kb/en/server-status-variables/"},
                {"title": "GROUP BY 최적화", "url": "https://mariadb.com/kb/en/group-by/"}], 1638)
b.use_case = '집계 보고서가 같은 표를 여러 번 읽거나, Created_tmp_disk_tables 가 계속 늘 때'

b.nt('소계와 합계를 한 번에',
     f'`~/tune/q1.sql` 은 상태별 주문 건수·금액에 마지막 줄로 전체 합계를 붙이는 보고서입니다.\n\n```sql\n{Q1};\n```\n\n'
     'UNION ALL 의 두 갈래가 50만 건 표를 한 번씩, 모두 두 번 훑습니다. `~/tune/q1.sql` 을 **결과(행 순서와 "합계" 줄까지)는 같게**, '
     '실제로 읽은 행(`FLUSH STATUS` 뒤 `Handler_read%` 합)이 **600000 미만**이 되게 고치세요.',
     '그룹별 줄을 만들면서 전체 합계 줄까지 덧붙여 주는 GROUP BY 의 수식어가 있습니다. 합계 줄의 status 는 NULL 로 나오니 글자로 바꿔야 합니다.',
     f"cd ~/tune\nmariadb shop -e \"FLUSH STATUS; $(cat q1.sql) SHOW SESSION STATUS LIKE 'Handler_read_rnd_next'\"   # 100만\n"
     "cat > q1.sql <<'EOF'\nSELECT COALESCE(status, '합계'), COUNT(*), SUM(amount) FROM orders GROUP BY status WITH ROLLUP;\nEOF\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q1.sql) SHOW SESSION STATUS LIKE 'Handler_read_rnd_next'\"   # 50만",
     SETUP(BASE1, save_ref('q1', Q1)) + '; ' + put('/root/tune/q1.sql', Q1 + ';\n'),
     [chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q1.sql', 'q1')),
      chk('실제로 읽은 행이 600000 미만이다', reads_below('/root/tune/q1.sql', 600000))])

b.nt('겹칠 일 없는 UNION',
     f'`~/tune/q2.sql` 은 12월의 E 상태 주문과 D 상태 주문을 이어 붙입니다.\n\n```sql\n{Q2};\n```\n\n'
     '한 주문의 상태는 하나뿐이라 두 갈래에 같은 행이 나올 수 없습니다. 그런데도 `UNION` 은 중복을 지우려고 임시 표를 만듭니다. '
     '`~/tune/q2.sql` 을 **결과(행 순서까지)는 같게**, 임시 표를 하나도 만들지 않게(`Created_tmp_tables` 0) 고치세요.',
     'UNION 은 기본이 DISTINCT 입니다. 중복 제거가 필요 없을 때 쓰는 형태가 따로 있습니다. 두 갈래를 IN 하나로 합치면 행 순서가 바뀌니 주의하세요.',
     f"cd ~/tune\nmariadb shop -e \"FLUSH STATUS; $(cat q2.sql) {STATUS}\" | tail -4   # Created_tmp_tables 1\n"
     "sed -i 's/ UNION SELECT/ UNION ALL SELECT/' q2.sql\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q2.sql) {STATUS}\" | tail -4   # 0",
     SETUP(BASE2, save_ref('q2', Q2)) + '; ' + put('/root/tune/q2.sql', Q2 + ';\n'),
     [chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q2.sql', 'q2')),
      chk('임시 표를 만들지 않는다', counter_is('/root/tune/q2.sql', 'Created_tmp_tables', 0))])

b.nt('TEXT 열이 부르는 디스크 임시 표',
     f'고객 문의 표 `shop.tickets` (10만 건)의 분류별 건수 `~/tune/q3.sql` 입니다. 분류는 여섯 가지뿐인데, 실행할 때마다 `Created_tmp_disk_tables` 가 하나씩 늘어납니다.\n\n```sql\n{Q3};\n```\n\n'
     '`SHOW CREATE TABLE tickets` 로 category 의 형을 보세요. **결과는 같게**, 이 쿼리가 디스크 임시 표를 만들지 않게(`Created_tmp_disk_tables` 0) 하세요. '
     '쿼리를 고쳐도 되고 표 정의를 고쳐도 됩니다. 행은 지우지 않습니다.',
     'MariaDB 의 메모리 임시 표(MEMORY 엔진)는 TEXT·BLOB 을 담지 못해, 그런 열로 그룹을 지으면 처음부터 디스크(Aria) 임시 표를 씁니다. 분류 이름은 몇 글자뿐입니다.',
     f"cd ~/tune\nmariadb shop -e \"FLUSH STATUS; $(cat q3.sql) {STATUS}\" | tail -4   # disk 1, tmp_write 10만\n"
     "mariadb shop -e \"SHOW CREATE TABLE tickets\\G\" | grep category   # text\n"
     "# 방법 1: 쿼리에서 짧은 문자열로 바꿔 그룹 짓기\n"
     "cat > q3.sql <<'EOF'\nSELECT CAST(category AS CHAR(10)) AS category, COUNT(*) FROM tickets GROUP BY 1;\nEOF\n"
     "# 방법 2: 열을 VARCHAR 로 바꾸기 (ALTER TABLE tickets MODIFY category VARCHAR(10) NOT NULL)\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q3.sql) {STATUS}\" | tail -4   # disk 0",
     SETUP(BASE3, save_ref('q3', Q3)) + '; ' + put('/root/tune/q3.sql', Q3 + ';\n'),
     [chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q3.sql', 'q3')),
      chk('디스크 임시 표를 만들지 않는다', counter_is('/root/tune/q3.sql', 'Created_tmp_disk_tables', 0))])

b.nt('중복 찾기가 디스크로 넘친다',
     f'외부 시스템에서 들어온 주문 30만 건 `shop.imports` 에서 같은 외부 주문 번호가 두 번 들어온 것을 찾는 점검 `~/tune/q4.sql` 입니다.\n\n```sql\n{Q4};\n```\n\n'
     '번호마다 그룹이 하나라 임시 표가 30만 줄로 커지고, 메모리 한도(`tmp_memory_table_size` 16M)를 넘어 디스크로 옮겨 갑니다. '
     '**q4.sql 은 그대로 두고 서버 설정도 바꾸지 말고**, 결과는 같게 이 쿼리가 임시 표를 하나도 만들지 않게(`Created_tmp_tables` 0) 하세요.',
     '같은 번호끼리 이미 붙어 있는 순서로 읽으면, 그룹이 바뀔 때마다 앞 그룹의 건수를 내보내면 되니 임시 표가 필요 없습니다. EXPLAIN 의 Extra 에서 Using temporary 가 사라지는지 보세요.',
     f"cd ~/tune\nmariadb shop -e \"FLUSH STATUS; $(cat q4.sql) {STATUS}\" | tail -4   # tmp 2, disk 1\n"
     "mariadb shop -e \"CREATE INDEX ix_ext ON imports (ext_no)\"\n"
     f"mariadb shop -e \"EXPLAIN $(cat q4.sql)\"   # index ix_ext, Using index\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q4.sql) {STATUS}\" | tail -4   # 0",
     SETUP(BASE4, save_ref('q4', Q4)) + '; ' + put('/root/tune/q4.sql', Q4 + ';\n'),
     [chk('q4.sql 의 쿼리를 바꾸지 않았다', f"[ \"$(printf '%s' \"{body_of('/root/tune/q4.sql')}\" | md5sum | cut -c1-32)\" = {hashlib.md5(Q4.encode()).hexdigest()} ]"),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q4.sql', 'q4')),
      chk('임시 표를 만들지 않는다', counter_is('/root/tune/q4.sql', 'Created_tmp_tables', 0))])

b.choice('UNION 과 UNION ALL 사이',
         '`SELECT a FROM t1 UNION SELECT a FROM t2` 를 `UNION ALL` 로 바꿔도 결과가 같다고 말할 수 있는 경우는?',
         'UNION 이 지우는 중복은 갈래 사이의 중복만이 아닙니다.',
         ['두 갈래 사이에도, 한 갈래 안에서도 같은 행이 나올 수 없을 때',
          't1 과 t2 가 서로 다른 표일 때',
          '두 갈래의 WHERE 조건이 겹치지 않아 갈래 사이에 같은 행이 없을 때',
          '두 갈래 모두 SELECT 목록 맨 앞에 각 표의 PK 열이 들어 있을 때'],
         0,
         'UNION 은 결과 전체에서 중복을 지웁니다. 한 갈래 안에서 같은 값이 두 번 나와도 하나로 줄이므로, 갈래 사이가 겹치지 않는 것만으로는 부족하고 각 갈래 안에서도 중복이 없어야 합니다. '
         '표가 달라도 같은 값은 얼마든지 나올 수 있고, PK 를 넣어도 두 표의 PK 값이 같을 수 있습니다(문제 2 는 같은 표의 PK 를 넣었고, 한 주문의 상태가 하나라 두 조건이 겹치지 않아 안전했습니다). '
         '조건이 성립하면 UNION ALL 은 중복 제거용 임시 표를 만들지 않습니다.')

b.fill('그룹별 줄과 합계 줄을 한 번에',
       '상태별 건수에 전체 합계 줄을 덧붙이는 쿼리를 한 번 훑기로 완성하세요.',
       '합계 줄에서 그룹 열은 NULL 이 됩니다.',
       "SELECT {0}(status, '합계'), COUNT(*) FROM orders GROUP BY status WITH {1};",
       ['COALESCE', 'ROLLUP', 'NULLIF', 'CUBE'], [0, 1],
       '`WITH ROLLUP` 은 그룹별 줄 뒤에 상위 합계 줄을 붙이고, 그 줄의 그룹 열을 NULL 로 둡니다. `COALESCE` 로 NULL 을 "합계" 로 바꿉니다. '
       '`NULLIF` 는 두 값이 같을 때 NULL 을 만드는 반대 방향 함수이고, `CUBE` 는 MariaDB 10.6 에 없습니다(Oracle 에는 ROLLUP·CUBE·GROUPING SETS 가 모두 있습니다). '
       'status 열 자체에 NULL 이 있다면 합계 줄과 구별되지 않으니, 그때는 다른 방법으로 가려야 합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q1.sql) SHOW SESSION STATUS LIKE 'Handler_read_rnd_next'"   # 100만

# WITH ROLLUP 은 마지막에 전체 합계 줄을 붙여 준다. 그 줄의 status 는 NULL 이라 COALESCE 로 이름을 넣는다
```edit /root/tune/q1.sql
-SELECT status, COUNT(*), SUM(amount) FROM orders GROUP BY status UNION ALL SELECT '합계', COUNT(*), SUM(amount) FROM orders;
+SELECT COALESCE(status, '합계'), COUNT(*), SUM(amount) FROM orders GROUP BY status WITH ROLLUP;
```

mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q1.sql) SHOW SESSION STATUS LIKE 'Handler_read_rnd_next'"   # 50만''',
    2: '''mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q2.sql) SHOW SESSION STATUS LIKE 'Created_tmp%'; SHOW SESSION STATUS LIKE 'Handler_tmp_write';" | tail -4   # Created_tmp_tables 1

# UNION 을 UNION ALL 로 바꾼다. 중복을 지우지 않으니 임시 표가 필요 없다
```edit /root/tune/q2.sql
-SELECT id, cust_id, amount FROM orders WHERE status = 'E' AND created_at >= '2026-12-01' UNION SELECT id, cust_id, amount FROM orders WHERE status = 'D' AND created_at >= '2026-12-01';
+SELECT id, cust_id, amount FROM orders WHERE status = 'E' AND created_at >= '2026-12-01' UNION ALL SELECT id, cust_id, amount FROM orders WHERE status = 'D' AND created_at >= '2026-12-01';
```

mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q2.sql) SHOW SESSION STATUS LIKE 'Created_tmp%'; SHOW SESSION STATUS LIKE 'Handler_tmp_write';" | tail -4   # 0''',
    3: '''mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q3.sql) SHOW SESSION STATUS LIKE 'Created_tmp%'; SHOW SESSION STATUS LIKE 'Handler_tmp_write';" | tail -4   # disk 1, tmp_write 10만
mariadb shop -e "SHOW CREATE TABLE tickets\\G" | grep category   # text
# 쿼리에서 짧은 문자열로 바꿔 묶는다. 길이가 정해진 문자열은 메모리 임시 표에 담을 수 있다
```edit /root/tune/q3.sql
-SELECT category, COUNT(*) FROM tickets GROUP BY category;
+SELECT CAST(category AS CHAR(10)) AS category, COUNT(*) FROM tickets GROUP BY 1;
```

mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q3.sql) SHOW SESSION STATUS LIKE 'Created_tmp%'; SHOW SESSION STATUS LIKE 'Handler_tmp_write';" | tail -4   # disk 0

# 열을 VARCHAR 로 바꿔도 된다: ALTER TABLE tickets MODIFY category VARCHAR(10) NOT NULL''',
})

if __name__ == '__main__':
    preview(b)
