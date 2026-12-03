import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 960: 기본 키 고르기와 클러스터드 인덱스 (단원 46 "SQL 4 · 테이블과 인덱스"). 책 기반 보강 백로그 1번(docs/research/db_book_backlog_2026-12-03.md).
# 근거(개념만, 문장은 옮기지 않음): Database Internals 2·4장(B-트리, 페이지 분할), High Performance MySQL 4판 6·7장(자료형, InnoDB 클러스터드 인덱스와 보조 인덱스).
# 비교한 세트: 369(인덱스 기초)·505·506(EXPLAIN·튜닝)·747(자료형·겹치는 인덱스는 "다른 인덱스의 앞부분"만 다룸)·773·802·815(인덱스 진단)·665:5(PK 없는 표 찾기)·525·526(모델링).
#   DB 검색: 클러스터드·GEN_CLUST_INDEX·innodb_index_stats·INNODB_SYS_INDEXES·UUID 키 0건.
# 새 각도:
#  1 같은 행 10만 건을 정수·UUID 문자열·16바이트 키로 넣은 세 표의 보조 인덱스 크기를 mysql.innodb_index_stats 로 재 보기 (보조 인덱스마다 PK 가 붙는다)
#  2 (customer_id, id) 인덱스는 InnoDB 에서 (customer_id) 와 같다: 보조 인덱스 끝에 PK 가 이미 붙어 있으니 덮는 조회·id 정렬도 그대로다 (747:4 는 앞부분이 같은 인덱스만)
#  3 PK 가 없는 표의 클러스터드 인덱스는 무엇인가: NOT NULL UNIQUE 중 먼저 선언된 것, 없으면 숨은 GEN_CLUST_INDEX (NULL 허용 UNIQUE 는 안 됨)
#  4 무작위 UUID 를 PK 로 쓰는 로그 표를 자동 증가 PK + UUID UNIQUE 로 바꾸기 (앱의 request_id 조회는 그대로)
# 채점: 학습자 SQL 은 실행하지 않고 information_schema·mysql.innodb_index_stats·EXPLAIN 으로 결과 상태만 읽는다. 크기 기대값은 채점 때 그 자리에서 다시 읽는다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"
def sqlrun(sql):
    return put('/srv/.lab_setup.sql', sql) + "; mariadb --default-character-set=utf8mb4 < /srv/.lab_setup.sql; rm -f /srv/.lab_setup.sql"
def SETUP(sql):
    return DBUP + "; " + sqlrun("SET max_recursive_iterations=1000000; " + sql) + "; " + CLEAN
def seq(n): return f"WITH RECURSIVE s(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM s WHERE n<{n}) "
def val(expr_sql):
    return f'"$(mariadb -N -e "{expr_sql}" 2>/dev/null)"'
def eqv(label, sql, expected):
    return chk(label, f"[ {val(sql)} = '{expected}' ]")

b = SetBuilder(960, '기본 키 고르기 실습: 클러스터드 인덱스, 무작위 UUID 키, 보조 인덱스에 붙는 PK',
               'InnoDB 표는 기본 키 순서대로 행을 저장하고(클러스터드 인덱스), 보조 인덱스마다 기본 키 값을 함께 담습니다. 그래서 어떤 값을 기본 키로 고르느냐가 표와 모든 인덱스의 크기, 쓰기 속도를 좌우합니다. '
               '정수·UUID 문자열·16바이트 키의 인덱스 크기를 직접 재 보고, PK 가 이미 붙어 있어 필요 없는 인덱스를 지우고, PK 가 없는 표에서 무엇이 행 순서를 정하는지 찾고, 무작위 UUID 를 PK 로 쓰던 로그 표를 자동 증가 키로 바꿉니다.',
               'linux-db', '데이터베이스', 46, 131, '🔑',
               [{"title": "InnoDB 영구 통계(mysql.innodb_index_stats)", "url": "https://mariadb.com/kb/en/innodb-persistent-statistics/"},
                {"title": "인덱스 시작하기", "url": "https://mariadb.com/kb/en/getting-started-with-indexes/"},
                {"title": "덮는 인덱스", "url": "https://mariadb.com/kb/en/covering-indexes/"},
                {"title": "ALTER TABLE", "url": "https://mariadb.com/kb/en/alter-table/"}], 960)
b.use_case = '새 표의 기본 키를 정할 때, UUID 키 때문에 표와 인덱스가 커지고 쓰기가 느려진 이유를 설명하고 고칠 때'

# ---------------------------------------------------------------- 1 세 가지 키의 보조 인덱스 크기
# 같은 주문 10만 건(고객 번호·금액이 같음)을 키만 다르게 넣는다. 키 값은 MD5(n) 이라 넣는 순서가 무작위이고 실행마다 같다
T1_SQL = ("DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop; "
          "CREATE TABLE src (n INT PRIMARY KEY, h CHAR(32) NOT NULL, cust INT NOT NULL, amount INT NOT NULL); "
          "INSERT INTO src " + seq(100000) + "SELECT n, MD5(n), (n*37)%5000, n%997 FROM s; "
          "CREATE TABLE orders_int (id INT AUTO_INCREMENT PRIMARY KEY, customer_id INT NOT NULL, amount INT NOT NULL, KEY k_customer (customer_id)) ENGINE=InnoDB; "
          "CREATE TABLE orders_uuid (id CHAR(36) PRIMARY KEY, customer_id INT NOT NULL, amount INT NOT NULL, KEY k_customer (customer_id)) ENGINE=InnoDB; "
          "CREATE TABLE orders_bin (id BINARY(16) PRIMARY KEY, customer_id INT NOT NULL, amount INT NOT NULL, KEY k_customer (customer_id)) ENGINE=InnoDB; "
          "INSERT INTO orders_int (customer_id, amount) SELECT cust, amount FROM src ORDER BY n; "
          "INSERT INTO orders_uuid SELECT CONCAT_WS('-',SUBSTR(h,1,8),SUBSTR(h,9,4),SUBSTR(h,13,4),SUBSTR(h,17,4),SUBSTR(h,21,12)), cust, amount FROM src ORDER BY n; "
          "INSERT INTO orders_bin SELECT UNHEX(h), cust, amount FROM src ORDER BY n; "
          "DROP TABLE src; ANALYZE TABLE orders_int, orders_uuid, orders_bin;")
STATQ = "SELECT table_name, stat_value FROM mysql.innodb_index_stats WHERE database_name='shop' AND index_name='k_customer' AND stat_name='size' ORDER BY stat_value DESC"
b.nt('같은 주문 10만 건인데 고객 번호 인덱스 크기가 표마다 다르다',
     '`shop` 데이터베이스에 주문 표가 세 개 있습니다. 세 표에는 **똑같은 주문 10만 건**(고객 번호·금액이 같음)이 들어 있고, 모두 `customer_id` 에 보조 인덱스 `k_customer` 가 있습니다. 다른 점은 기본 키뿐입니다.\n\n'
     '- `orders_int`: 자동 증가 정수 `INT`\n- `orders_uuid`: `CHAR(36)` UUID 문자열 (예: `c4ca4238-a0b9-...`)\n- `orders_bin`: 같은 UUID 를 `BINARY(16)` 으로 저장\n\n'
     '세 표의 **`k_customer` 인덱스가 차지하는 페이지 수**를 서버의 InnoDB 통계에서 읽어, 큰 것부터 `/tmp/q1.txt` 에 `표이름 페이지수` 형식으로 한 줄에 하나씩 적으세요. (예: `orders_x 123`)',
     'InnoDB 가 인덱스마다 남기는 통계 표가 `mysql` 데이터베이스에 있습니다. 인덱스 이름(`index_name`)과 통계 이름(`stat_name`)으로 거르면 인덱스가 차지하는 전체 페이지 수를 볼 수 있습니다. 고객 번호만 담는 인덱스인데 왜 크기가 다를지도 생각해 보세요.',
     "mariadb -e \"SELECT table_name, index_name, stat_name, stat_value FROM mysql.innodb_index_stats WHERE database_name='shop'\"\n"
     "mariadb -N -e \"" + STATQ + "\" | tr '\\t' ' ' > /tmp/q1.txt\ncat /tmp/q1.txt\n\n"
     "# InnoDB 의 보조 인덱스 항목은 (인덱스 열 값, 기본 키 값) 이다. 행을 찾을 때 그 기본 키로 클러스터드 인덱스를 다시 찾아간다.\n"
     "# 그래서 고객 번호(4바이트)만 담는 인덱스라도 PK 가 36바이트 문자열이면 항목마다 36바이트가 더 붙는다. BINARY(16) 은 16바이트, INT 는 4바이트라 가장 작다.\n"
     "# 같은 값이라도 문자열 UUID 를 16바이트로 저장하면 PK 와 모든 보조 인덱스가 함께 줄어든다",
     SETUP(T1_SQL),
     [chk('세 줄이 표이름과 숫자로 적혀 있다', "[ \"$(grep -cE '^[[:space:]]*orders_(int|uuid|bin)[[:space:]]+[0-9]+[[:space:]]*$' /tmp/q1.txt 2>/dev/null)\" = 3 ]"),
      chk('표 순서와 페이지 수가 서버 통계와 같다',
          "mariadb -N -e \"" + STATQ + "\" 2>/dev/null | tr '\\t' ' ' > /tmp/.c_q1; awk '{print $1\" \"$2}' /tmp/q1.txt > /tmp/.c_q1u; "
          "[ \"$(wc -l < /tmp/.c_q1)\" = 3 ] && cmp -s /tmp/.c_q1 /tmp/.c_q1u; r=$?; rm -f /tmp/.c_q1 /tmp/.c_q1u; exit $r")])

# ---------------------------------------------------------------- 2 PK 가 이미 붙어 있는 인덱스
T2_SQL = ("DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop; "
          "CREATE TABLE orders (id INT AUTO_INCREMENT PRIMARY KEY, customer_id INT NOT NULL, amount INT NOT NULL, memo VARCHAR(40) NOT NULL, "
          "KEY k_customer (customer_id), KEY k_cust_id (customer_id, id), KEY k_cust_amount (customer_id, amount)) ENGINE=InnoDB; "
          "INSERT INTO orders (customer_id, amount, memo) " + seq(50000) + "SELECT (n*37)%2000, n%997, CONCAT('m', n) FROM s; ANALYZE TABLE orders;")
Q2A = "SELECT id FROM orders WHERE customer_id = 7"
Q2B = "SELECT id FROM orders WHERE customer_id = 7 ORDER BY id DESC LIMIT 5"
Q2C = "SELECT SUM(amount) FROM orders WHERE customer_id = 7"
b.nt('주문 표의 인덱스 셋 중 하나는 InnoDB 에서 다른 하나와 똑같다',
     '`shop.orders` 는 쓰기가 많아 인덱스를 줄이려 합니다. 기본 키 `id` 말고 인덱스가 셋 있습니다.\n\n'
     '- `k_customer (customer_id)`\n- `k_cust_id (customer_id, id)`\n- `k_cust_amount (customer_id, amount)`\n\n'
     '이 표를 쓰는 조회는 아래 셋이고, 셋 모두 지금처럼 **표의 행을 읽지 않고 인덱스만으로**(EXPLAIN 의 `Using index`) 끝나야 하며 두 번째 조회는 따로 정렬(`Using filesort`)하지 않아야 합니다.\n\n'
     f'1. `{Q2A}`\n2. `{Q2B}`\n3. `{Q2C}`\n\n'
     '**InnoDB 가 이미 같은 내용을 담고 있어서 필요 없는 인덱스 하나**를 지우세요. 다른 인덱스를 더하거나 바꾸면 안 됩니다.',
     'InnoDB 보조 인덱스의 항목에는 인덱스 열 말고도 항상 함께 담기는 값이 있습니다. 그 값을 떠올리면 세 인덱스 중 두 개가 실제로 같은 내용이라는 것을 알 수 있습니다. 지운 뒤에는 세 조회를 EXPLAIN 해서 Extra 를 확인하세요.',
     "mariadb shop -e \"SHOW INDEX FROM orders\"\n"
     "mariadb shop -e \"ALTER TABLE orders DROP INDEX k_cust_id\"\n"
     f"mariadb shop -e \"EXPLAIN {Q2A}\"   # Using index\n"
     f"mariadb shop -e \"EXPLAIN {Q2B}\"   # Using where; Using index (filesort 없음)\n"
     f"mariadb shop -e \"EXPLAIN {Q2C}\"   # k_cust_amount, Using index\n\n"
     "# InnoDB 보조 인덱스 항목 끝에는 항상 기본 키(id)가 붙는다. 그래서 k_customer 는 실제로 (customer_id, id) 순서로 정렬되어 있고 k_cust_id 와 내용이 같다.\n"
     "# id 를 SELECT 하는 조회도, 고객 안에서 id 로 정렬하는 조회도 k_customer 하나로 인덱스만 읽고 끝난다.\n"
     "# k_customer 를 지우고 k_cust_id 를 남겨도 결과는 같다(채점도 둘 다 받는다). k_cust_amount 는 amount 를 담고 있어 3번 조회에 필요하다",
     SETUP(T2_SQL),
     [chk('인덱스가 둘로 줄었고 (customer_id) 순서로 시작하는 인덱스와 (customer_id, amount) 가 남아 있다',
          "[ " + val("SELECT GROUP_CONCAT(c ORDER BY c SEPARATOR '|') FROM (SELECT index_name, GROUP_CONCAT(column_name ORDER BY seq_in_index) c FROM information_schema.STATISTICS WHERE table_schema='shop' AND table_name='orders' AND index_name<>'PRIMARY' GROUP BY index_name) x") + " = 'customer_id|customer_id,amount' ] || "
          "[ " + val("SELECT GROUP_CONCAT(c ORDER BY c SEPARATOR '|') FROM (SELECT index_name, GROUP_CONCAT(column_name ORDER BY seq_in_index) c FROM information_schema.STATISTICS WHERE table_schema='shop' AND table_name='orders' AND index_name<>'PRIMARY' GROUP BY index_name) x") + " = 'customer_id,amount|customer_id,id' ]"),
      chk('세 조회가 모두 인덱스만 읽고, 두 번째 조회는 따로 정렬하지 않는다',
          f"for q in '{Q2A}' '{Q2B}' '{Q2C}'; do mariadb -N shop -e \"EXPLAIN $q\" > /tmp/.c_e.txt 2>/dev/null || exit 1; "
          "grep -q 'Using index' /tmp/.c_e.txt || exit 1; ! grep -q 'filesort' /tmp/.c_e.txt || exit 1; done; rm -f /tmp/.c_e.txt"),
      eqv('주문 5만 건이 그대로다', "SELECT CONCAT(COUNT(*),':',SUM(customer_id),':',SUM(amount)) FROM shop.orders",
          f"50000:{sum((n * 37) % 2000 for n in range(1, 50001))}:{sum(n % 997 for n in range(1, 50001))}")])

# ---------------------------------------------------------------- 3 PK 가 없는 표의 클러스터드 인덱스
T3_SQL = ("DROP DATABASE IF EXISTS legacy; CREATE DATABASE legacy; USE legacy; "
          "CREATE TABLE coupons (id INT NOT NULL, code VARCHAR(12) NOT NULL, PRIMARY KEY (id), UNIQUE KEY uq_code (code)) ENGINE=InnoDB; "
          "CREATE TABLE zip_codes (zip CHAR(5) NOT NULL, city VARCHAR(20) NOT NULL, UNIQUE KEY uq_zip (zip)) ENGINE=InnoDB; "
          "CREATE TABLE members_old (email VARCHAR(60) NULL, name VARCHAR(20) NOT NULL, UNIQUE KEY uq_email (email)) ENGINE=InnoDB; "
          "CREATE TABLE access_log (ts DATETIME NOT NULL, path VARCHAR(80) NOT NULL, KEY k_ts (ts)) ENGINE=InnoDB; "
          "CREATE TABLE exchange_rates (rate_date DATE NOT NULL, seq_no INT NOT NULL, rate DECIMAL(10,4) NOT NULL, UNIQUE KEY uq_seq (seq_no), UNIQUE KEY uq_date (rate_date)) ENGINE=InnoDB; "
          "CREATE TABLE stock_moves (sku VARCHAR(20) NULL, wh CHAR(3) NOT NULL, moved_at DATETIME NOT NULL, UNIQUE KEY uq_move (sku, moved_at), UNIQUE KEY uq_wh_time (wh, moved_at)) ENGINE=InnoDB;")
CLUQ = ("SELECT CONCAT(SUBSTRING_INDEX(t.name,'/',-1),' ',i.name) FROM information_schema.INNODB_SYS_INDEXES i JOIN information_schema.INNODB_SYS_TABLES t ON t.table_id=i.table_id "
        "WHERE t.name LIKE 'legacy/%' AND (i.type & 1) = 1 ORDER BY 1")
b.nt('PK 가 없는 옛 표들: 행은 무엇의 순서로 저장되고 있을까',
     '옛 시스템에서 넘어온 `legacy` 데이터베이스에는 표가 여섯 개 있고, 몇 개는 `PRIMARY KEY` 가 없습니다. InnoDB 는 모든 표의 행을 어떤 인덱스 하나의 순서대로 저장합니다(클러스터드 인덱스). PK 가 없으면 그 자리를 다른 것이 대신합니다.\n\n'
     '여섯 표 각각에 대해 **클러스터드 인덱스로 쓰이는 인덱스의 이름**을 `/tmp/q3.txt` 에 `표이름 인덱스이름` 형식으로 한 줄에 하나씩 적으세요. (줄 순서는 상관없습니다. PK 이면 `PRIMARY`, InnoDB 가 몰래 만든 것이면 서버가 붙인 이름 그대로 적습니다.)',
     '`SHOW CREATE TABLE` 로 키의 정의를 볼 수 있지만, 서버가 실제로 무엇을 골랐는지는 `information_schema` 의 InnoDB 시스템 표(`INNODB_SYS_` 로 시작)에 인덱스 종류 번호로 남습니다. 종류 번호는 비트 값의 합이고 1 이 클러스터드입니다. 표 이름은 `데이터베이스/표` 형식입니다.',
     "mariadb -e \"SELECT t.name, i.name, i.type FROM information_schema.INNODB_SYS_INDEXES i JOIN information_schema.INNODB_SYS_TABLES t USING (table_id) WHERE t.name LIKE 'legacy/%'\"\n"
     "mariadb -N -e \"" + CLUQ.replace('"', '\\"') + "\" > /tmp/q3.txt\ncat /tmp/q3.txt\n\n"
     "# type 값: 1 클러스터드, 2 UNIQUE, 3 = 둘 다(PK 나 클러스터드로 뽑힌 UNIQUE), 0 일반 보조 인덱스.\n"
     "# PK 가 없으면 InnoDB 는 모든 열이 NOT NULL 인 UNIQUE 인덱스 중 먼저 선언된 것을 클러스터드 인덱스로 쓴다(zip_codes 는 uq_zip, exchange_rates 는 먼저 선언한 uq_seq, stock_moves 는 sku 가 NULL 을 허용하므로 uq_wh_time).\n"
     "# 그런 인덱스도 없으면(members_old 의 email 은 NULL 허용, access_log 는 UNIQUE 없음) 6바이트 숨은 행 번호로 GEN_CLUST_INDEX 를 만든다. 이 숨은 번호는 서버 전체가 함께 쓰는 카운터에서 나오고 조회에 쓸 수 없다",
     SETUP(T3_SQL),
     [chk('여섯 줄이 표이름과 인덱스이름으로 적혀 있다', "[ \"$(grep -cE '^[[:space:]]*[a-z_]+[[:space:]]+[A-Za-z_]+[[:space:]]*$' /tmp/q3.txt 2>/dev/null)\" = 6 ]"),
      chk('표마다 클러스터드 인덱스가 서버가 실제로 고른 것과 같다',
          "mariadb -N -e \"" + CLUQ.replace('"', '\\"') + "\" 2>/dev/null > /tmp/.c_q3; awk '{print $1\" \"$2}' /tmp/q3.txt | LC_ALL=C sort > /tmp/.c_q3u; LC_ALL=C sort /tmp/.c_q3 -o /tmp/.c_q3; "
          "[ \"$(wc -l < /tmp/.c_q3)\" = 6 ] && cmp -s /tmp/.c_q3 /tmp/.c_q3u; r=$?; rm -f /tmp/.c_q3 /tmp/.c_q3u; exit $r")])

# ---------------------------------------------------------------- 4 무작위 UUID PK 를 자동 증가 PK 로
T4_SQL = ("DROP DATABASE IF EXISTS logs; CREATE DATABASE logs; USE logs; "
          "CREATE TABLE api_logs (request_id CHAR(36) NOT NULL, path VARCHAR(60) NOT NULL, status SMALLINT NOT NULL, created_at DATETIME NOT NULL, PRIMARY KEY (request_id), KEY k_created (created_at)) ENGINE=InnoDB; "
          "INSERT INTO api_logs " + seq(60000) + "SELECT CONCAT_WS('-',SUBSTR(MD5(n),1,8),SUBSTR(MD5(n),9,4),SUBSTR(MD5(n),13,4),SUBSTR(MD5(n),17,4),SUBSTR(MD5(n),21,12)), "
          "CONCAT('/api/v1/items/', n%300), ELT(1+n%10,200,200,200,200,200,200,200,404,500,201), '2026-11-01' + INTERVAL n SECOND FROM s; ANALYZE TABLE api_logs;")
import hashlib, zlib
def _uuid(n):
    h = hashlib.md5(str(n).encode()).hexdigest()
    return '-'.join([h[0:8], h[8:12], h[12:16], h[16:20], h[20:32]])
T4_CRC = sum(zlib.crc32(_uuid(n).encode()) for n in range(1, 60001)) % 1000000007
T4_ST = sum([200, 200, 200, 200, 200, 200, 200, 404, 500, 201][n % 10] for n in range(1, 60001))
RID = "c81e728d-9d4c-2f63-6f06-7f89cc14862c"   # MD5(2) 로 만든 행
assert _uuid(2) == RID
Q4 = f"SELECT path, status FROM api_logs WHERE request_id = '{RID}'"
PKCOLS = "SELECT GROUP_CONCAT(column_name ORDER BY seq_in_index) FROM information_schema.STATISTICS WHERE table_schema='logs' AND table_name='api_logs' AND index_name='PRIMARY'"
b.nt('요청 로그 표의 PK 가 무작위 UUID 라 쓰기가 갈수록 느려진다',
     '`logs.api_logs` 는 API 요청마다 한 줄씩 쌓는 표입니다. 앱이 만든 요청 번호 `request_id`(무작위 UUID 문자열)를 그대로 **기본 키**로 쓰고 있어서, 행이 늘수록 새 행이 표의 아무 데나 끼어들어 쓰기가 느려지고 있습니다.\n\n'
     '표를 고쳐서 **행이 들어온 순서대로 쌓이는 자동 증가 정수 열 `id` 를 기본 키**로 바꾸세요. 조건은 셋입니다.\n\n'
     f'- 앱은 지금처럼 `request_id` 로 한 줄을 찾습니다: `{Q4}`. 이 조회가 인덱스로 바로 찾아야 합니다.\n'
     '- `request_id` 는 계속 중복이 없어야 합니다(같은 번호를 두 번 넣으면 거절).\n- 로그 6만 건과 `created_at` 인덱스는 그대로입니다.',
     '기존 PK 를 내리고, 새 열을 만들어 PK 로 올리고, 요청 번호의 중복 금지는 다른 종류의 인덱스로 지켜야 합니다. `ALTER TABLE` 한 문장에 쉼표로 여러 변경을 함께 적을 수 있습니다. 자동 증가 열은 키가 걸려 있어야 만들 수 있습니다.',
     "mariadb logs -e \"SHOW CREATE TABLE api_logs\\G\"\n"
     "mariadb logs -e \"ALTER TABLE api_logs DROP PRIMARY KEY, ADD COLUMN id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT FIRST, ADD PRIMARY KEY (id), ADD UNIQUE KEY uq_request (request_id)\"\n"
     f"mariadb logs -e \"EXPLAIN {Q4}\"   # type const, key uq_request\n\n"
     "# 무작위 UUID 가 PK 이면 새 행이 클러스터드 인덱스의 아무 페이지에나 들어가야 해서, 표가 메모리보다 커지면 그 페이지를 디스크에서 읽어 오고 꽉 찬 페이지는 둘로 쪼갠다.\n"
     "# 자동 증가 PK 는 새 행이 늘 맨 끝 페이지에 붙는다. request_id 는 UNIQUE 보조 인덱스로 남겨 중복을 막고 앱 조회도 그 인덱스로 찾는다.\n"
     "# 덤으로 k_created 같은 보조 인덱스 항목에 붙는 PK 가 36바이트에서 8바이트로 줄어 모든 인덱스가 작아진다",
     SETUP(T4_SQL),
     [chk('기본 키가 자동 증가 정수 열 하나다',
          "c=" + val(PKCOLS) + "; [ -n \"$c\" ] && [ \"${c#*,}\" = \"$c\" ] && "
          "mariadb -N -e \"SELECT data_type, extra FROM information_schema.COLUMNS WHERE table_schema='logs' AND table_name='api_logs' AND column_name='$c'\" 2>/dev/null | grep -Eq '^(tinyint|smallint|mediumint|int|bigint)[[:space:]]+auto_increment'"),
      chk('request_id 는 UNIQUE 인덱스로 중복이 막혀 있다',
          "[ " + val("SELECT COUNT(*) FROM information_schema.STATISTICS WHERE table_schema='logs' AND table_name='api_logs' AND non_unique=0 AND index_name<>'PRIMARY' AND column_name='request_id' AND seq_in_index=1 AND index_name IN (SELECT index_name FROM information_schema.STATISTICS WHERE table_schema='logs' AND table_name='api_logs' GROUP BY index_name HAVING COUNT(*)=1)") + " -ge 1 ]"),
      chk('앱의 request_id 조회가 인덱스로 한 줄을 바로 찾는다',
          f"mariadb -N logs -e \"EXPLAIN {Q4}\" > /tmp/.c_e.txt 2>/dev/null; t=$(cut -f4 /tmp/.c_e.txt | head -1); k=$(cut -f6 /tmp/.c_e.txt | head -1); rm -f /tmp/.c_e.txt; "
          "{ [ \"$t\" = const ] || [ \"$t\" = eq_ref ]; } && [ -n \"$k\" ] && [ \"$k\" != NULL ] && [ \"$k\" != PRIMARY ]"),
      eqv('로그 6만 건과 created_at 인덱스가 그대로다',
          "SELECT CONCAT(COUNT(*),':',SUM(CRC32(request_id)) % 1000000007,':',SUM(status),':',(SELECT COUNT(*) FROM information_schema.STATISTICS WHERE table_schema='logs' AND table_name='api_logs' AND column_name='created_at' AND seq_in_index=1)) FROM logs.api_logs",
          f"60000:{T4_CRC}:{T4_ST}:1")])

# ---------------------------------------------------------------- 객관식·빈칸·순서
b.choice('보조 인덱스로 찾은 뒤 행을 읽으러 가는 길',
         '`orders` 표(기본 키 `id`)에 `customer_id` 보조 인덱스 `k_customer` 가 있습니다. `SELECT * FROM orders WHERE customer_id = 7` 을 실행할 때 InnoDB 가 행을 가져오는 방법으로 맞는 것은?',
         '보조 인덱스 항목에 무엇이 함께 담겨 있었는지(1·2번 과제) 떠올려 보세요.',
         ['k_customer 에서 얻은 기본 키 값으로 클러스터드 인덱스(기본 키 B-트리)를 다시 찾아 행을 읽는다',
          'k_customer 항목에 담긴 행의 디스크 위치(파일 오프셋)로 그 자리를 바로 찾아가 읽는다',
          'k_customer 항목마다 행 전체가 복사되어 있으므로 인덱스만 읽으면 행이 모두 나온다',
          'k_customer 로 몇 번째 행인지 알아낸 뒤 표 파일을 처음부터 그 줄까지 차례로 읽는다'], 0,
         'InnoDB 에서 행은 클러스터드 인덱스(기본 키 B-트리)의 잎 페이지에 저장됩니다. 보조 인덱스 항목은 (인덱스 열 값, 기본 키 값) 이라서, `SELECT *` 처럼 인덱스에 없는 열이 필요하면 얻은 기본 키로 클러스터드 인덱스를 한 번 더 찾아갑니다. 행 위치를 직접 담지 않기 때문에 페이지가 쪼개져 행이 옮겨도 보조 인덱스를 고칠 필요가 없지만, 기본 키가 크면 모든 보조 인덱스가 커지고 기본 키 값을 바꾸는 UPDATE 는 모든 보조 인덱스 항목을 고쳐야 합니다. 필요한 열이 모두 인덱스(와 붙어 있는 기본 키)에 있으면 행을 읽으러 가지 않고 끝나는데, EXPLAIN 의 `Using index` 가 그 뜻입니다.')
b.choice('표가 메모리보다 커진 뒤 UUID 키 쓰기가 유독 느려지는 이유',
         '하루 수백만 건이 쌓이는 표가 있습니다. 처음에는 무작위 UUID 를 기본 키로 써도 쓰기가 빨랐는데, 표가 버퍼 풀(InnoDB 메모리)보다 커지자 같은 서버에서 자동 증가 키 표보다 쓰기가 훨씬 느려졌습니다. 가장 큰 원인은?',
         '새 행이 들어갈 자리가 어디인지, 그 자리가 들어 있는 페이지가 지금 메모리에 있을지 생각해 보세요.',
         ['새 행이 아무 페이지에나 들어가, 메모리에 없는 페이지를 디스크에서 읽고 꽉 찬 페이지를 쪼개야 한다',
          'UUID 문자열을 비교하는 계산이 정수 비교보다 훨씬 비싸서 CPU 가 먼저 바닥난다',
          'UUID() 함수가 값을 만들 때마다 디스크에 기록을 남기므로 쓰기 한 번이 두 번이 된다',
          '자동 증가 키는 행 락만 잡지만 UUID 키는 새 행을 넣을 때마다 표 전체에 락을 잡는다'], 0,
         '기본 키가 무작위이면 새 행은 B-트리의 아무 잎 페이지에나 들어가야 합니다. 표가 작을 때는 모든 페이지가 메모리에 있어 문제가 없지만, 표가 버퍼 풀보다 커지면 들어갈 페이지를 디스크에서 읽어 와야 하는 경우가 대부분이 되고, 꽉 찬 페이지를 반으로 쪼개면서 페이지가 반쯤 빈 채로 남아 표도 커집니다. 자동 증가처럼 늘 커지는 키는 맨 오른쪽 페이지에만 붙으므로 그 페이지만 메모리에 있으면 됩니다. 문자열 비교 비용은 있지만 디스크 읽기에 비하면 작고, UUID 생성이 디스크에 기록하거나 표 락을 잡지는 않습니다. UUID 를 꼭 써야 하면 시간 순으로 커지는 형식을 쓰거나(1번의 BINARY(16) 처럼) 작게 저장하고, 4번처럼 자동 증가 PK 를 따로 두는 방법이 있습니다.')
b.fill('인덱스 하나가 차지하는 페이지 수 읽기',
       '인덱스마다 **차지하는 전체 페이지 수**를 보는 쿼리입니다. 빈칸에 알맞은 통계 이름을 고르세요.',
       '1번 과제에서 쓴 통계 이름입니다. 잎 페이지만 센 값, 서로 다른 값의 개수와 헷갈리지 마세요.',
       "SELECT table_name, index_name, stat_value FROM mysql.innodb_index_stats WHERE database_name = 'shop' AND stat_name = '{0}';",
       ['size', 'n_leaf_pages', 'n_diff_pfx01', 'n_rows', 'data_length'], [0],
       '`size` 는 인덱스가 차지하는 전체 페이지 수(잎과 그 위 페이지, 비어 있지만 잡아 둔 페이지 포함)이고, `n_leaf_pages` 는 실제 항목이 놓인 잎 페이지 수, `n_diff_pfx01` 은 인덱스 첫 열의 서로 다른 값 개수 추정입니다. 페이지 하나는 기본 16KB 라 `size` 에 16KB 를 곱하면 크기가 됩니다. `n_rows` 는 표 통계(`innodb_table_stats`)에 있고, `data_length` 는 `information_schema.TABLES` 의 열입니다. 통계는 `ANALYZE TABLE` 때 다시 계산됩니다.')
b.order('운영 중인 로그 표의 기본 키를 바꾸는 순서',
        '4번 과제처럼 운영 중인 큰 표의 기본 키를 UUID 에서 자동 증가 정수로 바꾸려 합니다. 기본 키를 바꾸면 표 전체를 다시 만들기 때문에 시간이 오래 걸릴 수 있습니다. 안전한 순서로 놓으세요.',
        '실제 표에 손대기 전에 확인할 것, 손댄 직후 확인할 것을 나눠 보세요.',
        ['한 문장의 ALTER TABLE 로 기존 PK 를 내리고 자동 증가 id 를 PK 로, request_id 에는 UNIQUE 인덱스를 건다',
         '이 표를 가리키는 외래 키와 앱이 쓰는 조회 조건(request_id 로 찾기 등)을 확인해, 새 구조에 지켜야 할 것을 정한다',
         '앱의 request_id 조회를 EXPLAIN 해서 새 UNIQUE 인덱스로 한 줄을 바로 찾는지 확인한다',
         '앞에서 정한 새 구조대로 쓴 ALTER 를 같은 크기의 사본 표에 미리 돌려 걸리는 시간과 그동안 쓰기가 막히는지 잰다'], [1, 3, 0, 2],
        '먼저 이 표에 기대는 것(외래 키, 앱 조회)을 확인해야 무엇을 지켜야 하는지 알 수 있고, 운영 표에 손대기 전에 사본으로 시간과 잠금을 재야 점검 창을 정할 수 있습니다. 변경은 한 문장으로 해서 표를 한 번만 다시 만들게 하고(PK 를 내린 채 두 번째 문장을 기다리는 동안 중복 금지가 사라지지 않게), 끝난 뒤 앱 조회가 새 인덱스를 쓰는지 EXPLAIN 으로 확인합니다.')

if __name__ == '__main__':
    preview(b)
