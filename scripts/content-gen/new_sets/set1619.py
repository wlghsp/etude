import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put, save_ref, shq, REF, WORKLOAD
# 세트 1619: 튜닝 종합 사례 2 — 로그의 단서로 원인 좁히기 (SQL 튜닝 단원 178, 1618 뒤). docs/specs/spec_sql_tuning_category.md
# etude-linux-db(MariaDB 10.6.23), sqlt_lab.SHOP 에서 잰 값(2026-12-17):
#  1 calls(20만 행, phone latin1, ix_phone) 와 customers(phone utf8mb4, ix_phone) 조인, 고객 981명의 통화 수
#    → k index ix_phone(20만 전부) + Using temporary; Using filesort, Handler 합 410794
#    calls.phone 을 utf8mb4 로 바꾸면 c ref ix_region_grade 981 → k ref ix_phone, 5887. 결과 md5 같음(981행)
#  (선택지의 로그 항목은 문제 2 setup 이 남긴 실제 항목, 512MiB·1 CPU 컨테이너)
#  2 WHERE status='A' ORDER BY amount DESC, id DESC LIMIT 10 → ix_status_created 로 A 30만 행 + filesort, Handler 합 300013 (로그 Rows_sent 10 / Rows_examined 30만, Filesort: Yes, Priority_queue: Yes)
#    (status, amount) 인덱스 → 정렬 없음, 10
# 채점: 문제마다 정해진 쿼리를 채점 쪽이 실행해 결과(기준 md5)와 Handler 합을 본다. 학습자는 표·인덱스를 고친다.

Q1 = ("SELECT c.id, COUNT(*) AS calls FROM customers c JOIN calls k ON k.phone = c.phone "
      "WHERE c.region = 'r1' AND c.grade = 'G' GROUP BY c.id ORDER BY c.id")
CALLS = ("CREATE TABLE calls (id INT PRIMARY KEY, phone VARCHAR(20) CHARACTER SET latin1 NOT NULL, called_at DATETIME NOT NULL, KEY ix_phone (phone)) ENGINE=InnoDB STATS_SAMPLE_PAGES=200; "
         "INSERT INTO calls SELECT seq, CONCAT('010', LPAD((((seq * 13) % 50000) * 7919) % 100000000, 8, '0')), '2026-01-01' + INTERVAL seq MINUTE FROM seq_1_to_200000; ")
W1 = [Q1] * 10 + [f"SELECT id, name FROM customers WHERE id = {i}" for i in range(1, 101)]
Q2 = "SELECT id, cust_id, amount FROM orders WHERE status = 'A' ORDER BY amount DESC, id DESC LIMIT 10"
W2 = ([Q2] * 15 + [f"SELECT COUNT(*) FROM orders WHERE status = 'E' AND created_at >= '2026-12-1{i % 9}'" for i in range(30)]
      + [f"SELECT id, name FROM customers WHERE id = {i}" for i in range(1, 101)])


def reads_of(q):
    sql = f"FLUSH STATUS; {q}; SELECT SUM(VARIABLE_VALUE) FROM information_schema.SESSION_STATUS WHERE VARIABLE_NAME LIKE \"HANDLER_READ%\""
    return f"mariadb -N shop -e {shq(sql)} 2>/dev/null | tail -1"


def same_as_ref(q, name):
    return f"[ -s {REF}/{name} ] && mariadb -N --default-character-set=utf8mb4 shop -e {shq(q)} 2>/dev/null | md5sum | cmp -s - {REF}/{name}"


b = SetBuilder(1619, '튜닝 종합 사례 2: 로그의 단서로 원인 좁히기 — 문자 집합이 다른 조인 열, 10행 보내려고 30만 행 읽는 정렬',
               '느린 쿼리 로그의 한 줄 한 줄에는 원인의 단서가 있습니다. 인덱스가 있는 열인데 Full_scan 이 Yes 라면 비교하는 두 값의 자료형·문자 집합이 다른지, '
               'Rows_sent 는 10 인데 Rows_examined 가 30만이고 Filesort 가 Yes 라면 정렬 때문에 다 읽는지 의심합니다. 로그에서 단서를 읽고, 쿼리는 그대로 둔 채 표와 인덱스를 고칩니다.',
               'linux-db', 'SQL 튜닝', 178, 20, '🧭',
               [{"title": "문자 집합과 콜레이션", "url": "https://mariadb.com/kb/en/character-sets-and-collations/"},
                {"title": "느린 쿼리 로그 확장 통계", "url": "https://mariadb.com/kb/en/slow-query-log-extended-statistics/"},
                {"title": "ORDER BY 최적화", "url": "https://mariadb.com/kb/en/order-by/"}], 1619)
b.use_case = '앱 쿼리는 당장 못 바꾸는데 느린 쿼리 로그를 보고 표 정의·인덱스 쪽 원인을 찾아 고칠 때'

b.nt('인덱스가 둘 다 있는데 통화 표를 다 읽는다',
     f'상담 화면의 "고객별 통화 수"가 느립니다. 앱 쿼리는 아래와 같고 당장 바꿀 수 없습니다. 화면이 돈 뒤의 로그가 `~/tune/slow.log` 에 있습니다.\n\n```sql\n{Q1};\n```\n\n'
     '`calls.phone` 과 `customers.phone` 에는 모두 인덱스가 있습니다. **calls 표를 고쳐서** 이 쿼리가 읽는 행(Handler_read 합)을 **2만 미만**으로 줄이세요. 결과는 같아야 하고, 다른 화면도 쓰는 `customers` 는 바꾸지 않습니다.',
     'EXPLAIN 에서 calls(k) 가 어떤 type 으로 읽히는지, 인덱스를 찾는 데 쓰이지 않는다면 왜인지 보세요. `SHOW CREATE TABLE calls` 와 `SHOW CREATE TABLE customers` 의 phone 열 정의를 나란히 비교해 보세요.',
     "grep -B3 'Full_scan: Yes' ~/tune/slow.log | head    # 고객별 통화 수 쿼리가 Full_scan\n"
     "mariadb shop -e \"EXPLAIN " + Q1.replace('"', '\\"') + "\"   # k index(20만) + 임시 표·정렬\n"
     "mariadb shop -e \"SHOW CREATE TABLE calls\\G\" | grep phone       # CHARACTER SET latin1\n"
     "mariadb shop -e \"SHOW CREATE TABLE customers\\G\" | grep CHARSET  # utf8mb4\n"
     "mariadb shop -e \"ALTER TABLE calls MODIFY phone VARCHAR(20) CHARACTER SET utf8mb4 NOT NULL\"\n"
     "mariadb shop -e \"EXPLAIN " + Q1.replace('"', '\\"') + "\"   # c ref → k ref ix_phone\n"
     "# latin1 열의 인덱스는 latin1 값 순서로 정렬돼 있다. utf8mb4 값으로 찾으려면 열 쪽을 바꿔 비교해야 해서 인덱스를 쓰지 못한다",
     SETUP(SHOP + CALLS + "CREATE INDEX ix_region_grade ON customers (region, grade); CREATE INDEX ix_phone ON customers (phone); " + ANALYZED('orders', 'customers', 'calls'),
           save_ref('q1', Q1) + '; ' + WORKLOAD(W1)),
     [chk('slow.log 가 남아 있다', "[ -s /root/tune/slow.log ]"),
      chk('customers.phone 정의는 그대로다(utf8mb4)',
          "[ \"$(mariadb -N -e \"SELECT CHARACTER_SET_NAME FROM information_schema.COLUMNS WHERE TABLE_SCHEMA='shop' AND TABLE_NAME='customers' AND COLUMN_NAME='phone'\")\" = utf8mb4 ]"),
      chk('결과가 그대로다', same_as_ref(Q1, 'q1')),
      chk('calls 를 인덱스로 찾는다(ref)', f"mariadb -N shop -e {shq('EXPLAIN ' + Q1)} 2>/dev/null | awk -F'\\t' '$3==\"k\" && $4==\"ref\" {{f=1}} END {{exit !f}}'"),
      chk('읽은 행이 2만 미만이다', f"n=\"$({reads_of(Q1)})\" && [ -n \"$n\" ] && [ \"$n\" -lt 20000 ]")])

b.nt('10행 보내려고 30만 행을 읽는 순위',
     f'"고액 주문 순위 10" 위젯이 느립니다. 앱 쿼리는 아래와 같습니다. 로그가 `~/tune/slow.log` 에 있습니다.\n\n```sql\n{Q2};\n```\n\n'
     '로그에서 이 쿼리의 `Rows_sent`·`Rows_examined`·`Filesort` 를 확인하고, **인덱스 하나를 더해** 이 쿼리가 읽는 행을 **100 미만**으로 줄이세요. 결과는 같아야 합니다.',
     'Rows_sent 와 Rows_examined 의 차이가 크고 Filesort: Yes 라면, 정렬할 순서를 알려고 조건에 맞는 행을 다 읽은 것입니다. 인덱스 순서가 WHERE 의 등치 열 다음에 ORDER BY 열이 오면 앞의 10개만 읽고 멈춥니다. ORDER BY 가 모두 DESC 이면 오름차순 인덱스를 거꾸로 읽으면 되고, ASC·DESC 가 섞이면 MariaDB 10.6 에서는 인덱스로 맞출 수 없습니다(내림차순 인덱스 없음).',
     "grep -A4 'Rows_sent: 10  Rows_examined: 3' ~/tune/slow.log | head -6   # Filesort: Yes  Priority_queue: Yes\n"
     "mariadb shop -e \"CREATE INDEX ix_status_amount ON orders (status, amount)\"\n"
     "mariadb shop -e \"EXPLAIN " + Q2.replace('"', '\\"') + "\"   # Using where (filesort 없음): 인덱스를 뒤에서 읽는다\n"
     "# 보조 인덱스 끝에 PK(id)가 붙어 있어 amount DESC, id DESC 순서가 인덱스를 거꾸로 읽은 순서와 같다",
     SETUP(SHOP + "CREATE INDEX ix_status_created ON orders (status, created_at); " + ANALYZED('orders', 'customers'),
           save_ref('q2', Q2) + '; ' + WORKLOAD(W2)),
     [chk('slow.log 가 남아 있다', "[ -s /root/tune/slow.log ]"),
      chk('결과가 그대로다', same_as_ref(Q2, 'q2')),
      chk('정렬(filesort) 없이 읽는다', f"mariadb -N shop -e {shq('EXPLAIN ' + Q2)} 2>/dev/null | grep -q . && ! mariadb -N shop -e {shq('EXPLAIN ' + Q2)} 2>/dev/null | grep -q filesort"),
      chk('읽은 행이 100 미만이다', f"n=\"$({reads_of(Q2)})\" && [ -n \"$n\" ] && [ \"$n\" -lt 100 ]")])

b.choice('로그 줄이 알려 주는 것',
         '느린 쿼리 로그의 한 항목이 아래와 같습니다.\n\n```\n# Query_time: 0.691635  Lock_time: 0.000081  Rows_sent: 10  Rows_examined: 300009\n# Rows_affected: 0  Bytes_sent: 401\n# Full_scan: No  Full_join: No  Tmp_table: No  Tmp_table_on_disk: No\n# Filesort: Yes  Filesort_on_disk: No  Merge_passes: 0  Priority_queue: Yes\n```\n\n가장 먼저 의심할 원인은?',
         'Full_scan 은 No 이니 인덱스로 구간은 찾았습니다. 보낸 행과 읽은 행의 차이, 그리고 Priority_queue 가 무엇을 뜻하는지(단원의 Top-N 정렬) 떠올려 보세요.',
         ['락을 오래 기다려서 느렸다. Lock_time 을 줄여야 한다',
          '구간은 인덱스로 찾았지만 정렬 순서가 달라 상위 10개를 고르려고 다 읽었다',
          '임시 표가 디스크로 넘쳐서 느렸다. tmp_table_size 를 키워야 한다',
          '정렬 버퍼가 모자라 여러 번 병합했다. sort_buffer_size 를 키워야 한다'],
         1,
         'Full_scan: No 이므로 인덱스로 구간을 찾았고, Filesort: Yes·Priority_queue: Yes 는 그 구간의 행을 모두 읽으며 상위 N 개를 큐로 골랐다는 뜻입니다. 10행을 보내려고 30만 행을 읽은 까닭은 정렬이고, 해결은 ORDER BY 와 같은 순서의 인덱스로 부분 범위 처리를 하는 것입니다. '
         'Lock_time 은 0, Tmp_table_on_disk·Filesort_on_disk 는 No, Merge_passes 는 0 이라 버퍼·임시 표 설정은 원인이 아닙니다. 설정을 키우는 것은 읽는 행을 줄이지 못합니다.')

b.fill('문자 집합을 맞춰 조인 인덱스 살리기',
       '조인 열의 문자 집합이 달라 인덱스를 못 쓰는 표를 고칩니다. 빈칸을 채우세요.',
       '열 정의를 바꾸는 ALTER TABLE 구문과, 고객 표와 같은 문자 집합 이름입니다.',
       "-- customers.phone: VARCHAR(20) utf8mb4, calls.phone: VARCHAR(20) latin1\nALTER TABLE calls {0} phone VARCHAR(20) CHARACTER SET {1} NOT NULL;",
       ['MODIFY', 'RENAME', 'ADD', 'utf8mb4', 'latin1', 'binary'], [0, 3],
       '`ALTER TABLE ... MODIFY` 로 열 정의를 다시 쓰면서 문자 집합을 고객 표와 같은 utf8mb4 로 맞추면, 조인 값끼리 변환 없이 비교되어 calls.ix_phone 으로 찾을 수 있습니다. 표를 다시 쓰는 작업이라 큰 표에서는 온라인 DDL 가능 여부와 시간을 먼저 확인합니다. '
       '반대로 customers 를 latin1 로 바꿔도 인덱스는 살지만, 다른 화면이 쓰는 표와 한글 데이터를 망가뜨릴 수 있습니다. 표를 만들 때 데이터베이스 기본 문자 집합을 하나로 정해 두는 것이 예방입니다. Oracle 에서도 조인 열의 자료형이 다르면 한쪽에 암묵 변환이 걸려 그쪽 인덱스를 못 쓰는 같은 문제가 생깁니다.')

if __name__ == '__main__':
    preview(b)
