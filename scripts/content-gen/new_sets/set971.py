import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 971: JSON 열 실습 (단원 46 "SQL 4 · 테이블과 인덱스", 967 뷰·프로시저·트리거 뒤).
# DB 2차 빈틈 E(docs/research/db_book_backlog_2026-12-03.md "2차"). JSON 은 722:7(JSON_VALUE 로 읽어 집계)과 707(계정 정보 읽기)에만 나온다.
# 새 각도(722 와 겹치지 않게 읽기 다음 단계):
#  1 JSON_TABLE 로 주문 안의 상품 배열을 행으로 펼쳐 상품별 수량 합계
#  2 JSON 안의 고객 번호로 찾는 조회가 전체 훑기: 생성 열(VIRTUAL) + 인덱스로 고치기
#  3 TEXT 열에 쌓인 깨진 JSON 찾아 세고 지운 뒤 CHECK (JSON_VALID) 로 막기
#  4 JSON_SET 으로 문서 안의 키 하나만 더하기(다른 키는 그대로)
# 샌드박스(MariaDB 10.6.23)에서 확인: JSON_TABLE 사용 가능(10.6+), 생성 열 인덱스로 EXPLAIN type=ref, JSON_SET 뒤 JSON_REMOVE 하면 원래 문서와 JSON_COMPACT 가 같다.
# 기대값은 생성 때 setup 과 같은 규칙으로 계산한다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"
def sqlrun(sql):
    return put('/srv/.lab_setup.sql', sql) + "; mariadb --default-character-set=utf8mb4 < /srv/.lab_setup.sql; rm -f /srv/.lab_setup.sql"
def val(sql):
    return f'"$(mariadb -N shop -e "{sql}" 2>/dev/null)"'

N = 3000
def cid(n): return n % 300 + 1
def tier(c): return 'gold' if c % 10 == 0 else ('silver' if c % 3 == 0 else 'bronze')
def status(n): return 'cancelled' if n % 9 == 0 else 'paid'
def items(n):
    its = [(f"S{n % 7 + 1}", n % 4 + 1), (f"S{(n + 3) % 7 + 1}", (n + 1) % 4 + 1), (f"S{(n + 6) % 7 + 1}", (n + 2) % 4 + 1)]
    return its[:n % 3 + 1]
IT = lambda a, b: f"JSON_OBJECT('sku', CONCAT('S', {a}), 'qty', {b})"
I0, I1, I2 = IT('n%7+1', 'n%4+1'), IT('(n+3)%7+1', '(n+1)%4+1'), IT('(n+6)%7+1', '(n+2)%4+1')
DOC = ("JSON_OBJECT('customer', JSON_OBJECT('id', n%300+1, 'tier', CASE WHEN (n%300+1)%10=0 THEN 'gold' WHEN (n%300+1)%3=0 THEN 'silver' ELSE 'bronze' END), "
       "'status', IF(n%9=0, 'cancelled', 'paid'), "
       f"'items', CASE n%3 WHEN 0 THEN JSON_ARRAY({I0}) WHEN 1 THEN JSON_ARRAY({I0}, {I1}) ELSE JSON_ARRAY({I0}, {I1}, {I2}) END)")
ORDERS = ("SET max_recursive_iterations=100000; DROP DATABASE IF EXISTS shop; CREATE DATABASE shop CHARACTER SET utf8mb4; USE shop; "
          "CREATE TABLE orders (id INT PRIMARY KEY, doc JSON NOT NULL) ENGINE=InnoDB; "
          f"INSERT INTO orders WITH RECURSIVE s(n) AS (SELECT 1 UNION ALL SELECT n+1 FROM s WHERE n<{N}) SELECT n, {DOC} FROM s; ANALYZE TABLE orders; ")
SETUP = DBUP + "; " + sqlrun(ORDERS) + "; " + CLEAN

b = SetBuilder(971, 'JSON 열 실습: 배열을 행으로 펼치기, JSON 안의 값에 인덱스, 깨진 JSON 막기, 키 하나만 고치기',
               '주문 문서를 JSON 열 하나에 담는 표가 늘고 있습니다. 문서 안 상품 배열을 JSON_TABLE 로 행으로 펼쳐 집계하고, JSON 안의 고객 번호로 찾는 느린 조회를 생성 열과 인덱스로 고치고, '
               '앱이 넣은 깨진 JSON 을 찾아 정리한 뒤 다시 못 들어오게 막고, 문서 전체를 다시 쓰지 않고 키 하나만 더합니다.',
               'linux-db', '데이터베이스', 46, 117, '🧾',
               [{"title": "JSON_TABLE", "url": "https://mariadb.com/kb/en/json_table/"},
                {"title": "Generated (Virtual and Persistent/Stored) Columns", "url": "https://mariadb.com/kb/en/generated-columns/"},
                {"title": "JSON_VALID", "url": "https://mariadb.com/kb/en/json_valid/"},
                {"title": "JSON_SET", "url": "https://mariadb.com/kb/en/json_set/"}], 971)
b.use_case = '주문·설정·로그를 JSON 열에 담은 표에서 배열을 집계하거나, JSON 안의 값으로 찾는 조회가 느리거나, 깨진 JSON 이 쌓일 때'

ENV = (f'`shop.orders(id, doc)` 표에 주문 {N} 건이 있습니다. `doc` 은 이런 JSON 문서입니다.\n'
       '```json\n{"customer": {"id": 6, "tier": "silver"}, "status": "paid", "items": [{"sku": "S6", "qty": 2}, {"sku": "S2", "qty": 3}]}\n```\n'
       '`status` 는 `paid` 또는 `cancelled`, `items` 는 상품(`sku`)과 수량(`qty`)의 배열(1~3개)입니다.\n\n')

# ---------------------------------------------------------------- 1 JSON_TABLE
tot = {}
for n in range(1, N + 1):
    if status(n) == 'paid':
        for s_, q_ in items(n):
            tot[s_] = tot.get(s_, 0) + q_
EXP1 = '\n'.join(f"{k} {tot[k]}" for k in sorted(tot))
b.nt('주문 안의 상품 배열을 행으로 펼쳐 상품별 판매 수량 구하기',
     ENV + '**결제(`paid`) 주문만** 대상으로, 상품(`sku`)마다 팔린 **수량 합계**를 구해 `/tmp/q1.txt` 에 `상품 합계` 한 줄씩, 상품 이름 순으로 저장하세요(예: `S1 2024`). '
     '주문 하나에 상품이 여러 개 들어 있으니 배열의 원소를 모두 세야 합니다.',
     '`JSON_VALUE` 는 값 하나만 꺼냅니다. 배열의 원소마다 한 행씩 만들어 주는 표 함수 `JSON_TABLE(문서, \'$.items[*]\' COLUMNS (열 자료형 PATH \'$.키\', ...))` 를 FROM 에 쓰면 보통 표처럼 GROUP BY 할 수 있습니다.',
     "mariadb -N shop -e \"\nSELECT it.sku, SUM(it.qty)\nFROM orders o,\n     JSON_TABLE(o.doc, '$.items[*]' COLUMNS (sku VARCHAR(10) PATH '$.sku', qty INT PATH '$.qty')) AS it\n"
     "WHERE JSON_VALUE(o.doc, '$.status') = 'paid'\nGROUP BY it.sku ORDER BY it.sku\" > /tmp/q1.txt\ncat /tmp/q1.txt\n\n"
     "# JSON_TABLE 은 문서 하나를 여러 행의 표로 바꾼다. FROM 에서 앞 표(orders)의 열을 받아 주문마다 펼치므로, 결과는 '주문 × 상품' 행이 된다.\n"
     "# JSON_VALUE 로 items[0], items[1] 처럼 자리를 정해 꺼내면 상품 수가 바뀔 때마다 SQL 을 고쳐야 한다",
     SETUP,
     [chk('상품마다 결제 주문의 수량 합계가 맞다', f"[ \"$(tr -s ' \\t' ' ' < /tmp/q1.txt 2>/dev/null | sed 's/ *$//')\" = '{EXP1}' ]")])

# ---------------------------------------------------------------- 2 생성 열 + 인덱스
C42 = sum(1 for n in range(1, N + 1) if cid(n) == 42)
EXPL = "EXPLAIN SELECT id FROM orders WHERE customer_id = 42"
b.nt('JSON 안의 고객 번호로 찾는 조회를 인덱스로 빠르게',
     ENV + '고객 화면이 `SELECT id FROM orders WHERE JSON_VALUE(doc, \'$.customer.id\') = 42` 를 부르는데, 주문이 늘수록 느려집니다(EXPLAIN 이 전체 훑기).\n\n'
     '`orders` 에 문서의 고객 번호를 담는 열 `customer_id`(정수)를 **`doc` 에서 자동으로 계산되게** 더하고 인덱스를 거세요. 앱은 앞으로 `WHERE customer_id = 42` 로 찾습니다. '
     '문서가 바뀌면 `customer_id` 도 저절로 바뀌어야 하므로, 값을 한 번 복사해 넣는 열로는 안 됩니다.',
     '`열 자료형 AS (식) VIRTUAL` 처럼 식으로 계산되는 생성 열(generated column)을 만들 수 있고, 생성 열에도 인덱스를 걸 수 있습니다. 만든 뒤 `EXPLAIN` 의 type·key 를 보세요.',
     "mariadb shop -e \"EXPLAIN SELECT id FROM orders WHERE JSON_VALUE(doc, '\\$.customer.id') = 42\"   # type ALL\n"
     "mariadb shop -e \"ALTER TABLE orders ADD COLUMN customer_id INT AS (JSON_VALUE(doc, '\\$.customer.id')) VIRTUAL, ADD INDEX idx_customer (customer_id)\"\n"
     f"mariadb shop -e '{EXPL}'   # type ref, key idx_customer\n\n"
     "# VIRTUAL 생성 열은 표에 값을 저장하지 않고 읽을 때 계산하지만, 그 열의 인덱스에는 계산된 값이 저장된다. 문서가 바뀌면 인덱스도 함께 고쳐진다.\n"
     "# 조회는 생성 열 이름으로 써야 인덱스를 탄다(같은 JSON_VALUE 식을 WHERE 에 다시 쓰면 MariaDB 는 생성 열 인덱스로 바꿔 주지 않는다)",
     SETUP,
     [chk('customer_id 가 doc 에서 계산되는 생성 열이다',
          "e=$(mariadb -N -e \"SELECT CONCAT(IFNULL(generation_expression, ''), '|', extra) FROM information_schema.columns WHERE table_schema='shop' AND table_name='orders' AND column_name='customer_id'\" 2>/dev/null); "
          "echo \"$e\" | grep -qi 'doc' && echo \"$e\" | grep -qiE 'VIRTUAL|STORED|PERSISTENT'"),
      chk('WHERE customer_id = 42 가 인덱스로 찾는다', f"mariadb -N shop -e '{EXPL}' 2>/dev/null | awk -F'\\t' '{{ print $4, $6 }}' | grep -qE '^(ref|range|eq_ref) [^N]'"),
      chk('고객 42 의 주문 수가 맞고, 문서를 바꾸면 customer_id 도 바뀐다',
          f"[ \"$(mariadb -N shop -e 'SELECT COUNT(*) FROM orders WHERE customer_id = 42' 2>/dev/null)\" = {C42} ] && "
          "mariadb shop -e \"UPDATE orders SET doc = JSON_SET(doc, '$.customer.id', 9999) WHERE id = 1\" && "
          "r=$(mariadb -N shop -e 'SELECT customer_id FROM orders WHERE id = 1' 2>/dev/null); "
          "mariadb shop -e \"UPDATE orders SET doc = JSON_SET(doc, '$.customer.id', 2) WHERE id = 1\"; [ \"$r\" = 9999 ]")])

# ---------------------------------------------------------------- 3 깨진 JSON 막기
GOOD = [f'{{"event": "login", "user": {i}}}' for i in range(1, 41)]
BAD = ['{"event": "login", "user": 41', '{"event": "logout" "user": 42}', 'event=login user=43', '{"event": "pay", "amount": 1,000}', '']
LOGS = GOOD[:10] + [BAD[0]] + GOOD[10:20] + [BAD[1], BAD[2]] + GOOD[20:30] + [BAD[3]] + GOOD[30:] + [BAD[4]]
def sq(s): return "'" + s.replace("'", "''") + "'"
LOGSQL = ("DROP DATABASE IF EXISTS shop; CREATE DATABASE shop CHARACTER SET utf8mb4; USE shop; "
          "CREATE TABLE app_logs (id INT AUTO_INCREMENT PRIMARY KEY, body TEXT NOT NULL) ENGINE=InnoDB; "
          "INSERT INTO app_logs (body) VALUES " + ','.join(f"({sq(x)})" for x in LOGS) + "; ")
NBAD = len(BAD)
b.nt('TEXT 열에 쌓인 깨진 JSON 정리하고 다시 못 들어오게 막기',
     '`shop.app_logs(id, body)` 표의 `body` 는 `TEXT` 열인데, 앱이 JSON 문자열을 넣어 왔습니다. 그런데 분석 작업이 JSON 함수 오류로 자꾸 멈춥니다.\n\n'
     '1. `/tmp/q3.txt` 첫째 줄에 `body` 가 **올바른 JSON 이 아닌 행 수**를 적으세요.\n'
     '2. 그 행들을 지우세요(올바른 행은 그대로).\n'
     '3. 앞으로 올바른 JSON 이 아닌 `body` 는 **INSERT 가 거절**되게 표에 제약을 거세요(`body` 의 자료형은 바꾸지 않아도 됩니다).',
     '`JSON_VALID(문자열)` 은 문자열이 올바른 JSON 이면 1, 아니면 0 을 돌려줍니다(예: `SELECT JSON_VALID(\'{"a": 1}\'), JSON_VALID(\'{a: 1}\')` → `1 0`). 행마다 확인하는 규칙은 `ALTER TABLE ... ADD CONSTRAINT 이름 CHECK (조건)` 으로 겁니다. 빈 문자열도 JSON 이 아닙니다.',
     "mariadb -N shop -e 'SELECT COUNT(*) FROM app_logs WHERE NOT JSON_VALID(body)' > /tmp/q3.txt\n"
     "mariadb shop -e 'SELECT id, body FROM app_logs WHERE NOT JSON_VALID(body)'\n"
     "mariadb shop -e 'DELETE FROM app_logs WHERE NOT JSON_VALID(body)'\n"
     "mariadb shop -e 'ALTER TABLE app_logs ADD CONSTRAINT chk_body_json CHECK (JSON_VALID(body))'\n"
     "mariadb shop -e \"INSERT INTO app_logs (body) VALUES ('{broken')\"   # ERROR 4025: CONSTRAINT chk_body_json failed\n\n"
     "# MariaDB 의 JSON 자료형은 LONGTEXT 에 JSON_VALID 검사를 자동으로 붙인 별칭이다. 그래서 TEXT 열도 같은 CHECK 를 걸면 같은 보호를 받는다.\n"
     "# 깨진 행이 남아 있으면 CHECK 를 거는 ALTER 가 실패하므로, 먼저 세고 정리한 다음 건다",
     DBUP + "; " + sqlrun(LOGSQL) + "; " + CLEAN,
     [chk('첫째 줄의 깨진 행 수가 맞다', f"[ \"$(sed -n 1p /tmp/q3.txt 2>/dev/null | tr -d ' \\r')\" = {NBAD} ]"),
      chk('깨진 행은 없고 올바른 행은 모두 남아 있다',
          f"[ {val('SELECT COUNT(*) FROM app_logs WHERE NOT JSON_VALID(body)')} = 0 ] && [ {val('SELECT COUNT(*) FROM app_logs')} = {len(GOOD)} ] && [ {val('SELECT SUM(JSON_VALUE(body, ' + chr(39) + '$.user' + chr(39) + ')) FROM app_logs')} = {sum(range(1, 41))} ]"),
      chk('깨진 JSON 은 INSERT 가 거절되고 올바른 JSON 은 들어간다',
          # 제약이 없으면 깨진 행이 들어가므로, 결과와 상관없이 넣어 본 두 행을 지운다
          "mariadb shop -e \"INSERT INTO app_logs (body) VALUES ('{\\\"event\\\": 1')\" >/dev/null 2>&1; r1=$?; "
          "mariadb shop -e \"DELETE FROM app_logs WHERE body = '{\\\"event\\\": 1'\" >/dev/null 2>&1; "
          "mariadb shop -e \"INSERT INTO app_logs (body) VALUES ('{\\\"event\\\": \\\"chk\\\"}')\" >/dev/null 2>&1; r2=$?; "
          "mariadb shop -e \"DELETE FROM app_logs WHERE body = '{\\\"event\\\": \\\"chk\\\"}'\" >/dev/null 2>&1; "
          "[ $r1 -ne 0 ] && [ $r2 -eq 0 ]")])

# ---------------------------------------------------------------- 4 JSON_SET
GOLD = sum(1 for n in range(1, N + 1) if tier(cid(n)) == 'gold')
REF = DBUP + "; " + sqlrun(ORDERS) + "; " + sqlrun("DROP DATABASE IF EXISTS labref; CREATE DATABASE labref; CREATE TABLE labref.orders AS SELECT * FROM shop.orders;") + "; " + CLEAN
b.nt('골드 고객 주문 문서에 키 하나만 더하기',
     ENV + '배송팀이 골드 등급(`customer.tier` 가 `gold`) 고객의 주문을 먼저 처리하려 합니다. 골드 고객 주문의 `doc` 에만 최상위 키 `"priority": true` 를 더하세요. '
     '문서의 **다른 내용은 하나도 바뀌면 안 되고**, 골드가 아닌 주문에는 `priority` 가 없어야 합니다.',
     '문서를 통째로 새로 만들지 말고, 경로 하나에 값을 넣는 함수를 쓰세요(`JSON_SET(문서, \'$.키\', 값)`). JSON 의 참은 SQL 에서 `true` 로 씁니다. 조건은 1번 과제처럼 `JSON_VALUE` 로 꺼냅니다.',
     "mariadb shop -e \"UPDATE orders SET doc = JSON_SET(doc, '\\$.priority', true) WHERE JSON_VALUE(doc, '\\$.customer.tier') = 'gold'\"\n"
     "mariadb shop -e \"SELECT doc FROM orders WHERE JSON_VALUE(doc, '\\$.customer.tier') = 'gold' LIMIT 1\"\n\n"
     "# JSON_SET 은 경로가 있으면 값을 바꾸고 없으면 더한다. JSON_INSERT 는 없을 때만 더하고, JSON_REPLACE 는 있을 때만 바꾼다.\n"
     "# 문자열 'true' 를 넣으면 JSON 문자열 \"true\" 가 되니 SQL 의 true(또는 JSON_EXTRACT('true', '$'))를 쓴다",
     REF,
     [chk('골드 고객 주문에만 priority 가 참으로 들어 있다',
          f"[ \"$(mariadb -N shop -e \"SELECT COUNT(*) FROM orders WHERE JSON_EXTRACT(doc, '$.priority') = true AND JSON_TYPE(JSON_EXTRACT(doc, '$.priority')) = 'BOOLEAN'\" 2>/dev/null)\" = {GOLD} ] && "
          f"[ \"$(mariadb -N shop -e \"SELECT COUNT(*) FROM orders WHERE JSON_CONTAINS_PATH(doc, 'one', '$.priority')\" 2>/dev/null)\" = {GOLD} ] && "
          f"[ \"$(mariadb -N shop -e \"SELECT COUNT(*) FROM orders WHERE JSON_CONTAINS_PATH(doc, 'one', '$.priority') AND JSON_VALUE(doc, '$.customer.tier') <> 'gold'\" 2>/dev/null)\" = 0 ]"),
      chk('priority 말고는 모든 문서가 그대로다',
          f"[ \"$(mariadb -N -e \"SELECT COUNT(*) FROM shop.orders o JOIN labref.orders r USING (id) WHERE JSON_COMPACT(JSON_REMOVE(o.doc, '$.priority')) = JSON_COMPACT(r.doc)\" 2>/dev/null)\" = {N} ]")])

# ---------------------------------------------------------------- 객관식·빈칸·순서
b.choice('JSON 열을 쓸 때와 열로 나눌 때',
         '주문 표를 설계합니다. 다음 중 **JSON 열 하나에 담기보다 보통 열로 나누는 것이 맞는** 값은?',
         '자주 조건으로 찾고, 제약(NOT NULL·외래 키)을 걸고 싶은 값인지 생각해 보세요.',
         ['모든 조회의 조건과 조인에 쓰이고 고객 표를 가리키는 고객 번호',
          '상품마다 종류와 개수가 달라 고정 열로 만들기 어려운 옵션 목록',
          '외부 결제사가 보내 준 그대로 보관만 하고 거의 읽지 않는 응답 원문',
          '앱 버전마다 키가 조금씩 늘거나 바뀌는 화면 설정 묶음'], 0,
         '자주 조건·조인에 쓰고 외래 키·NOT NULL 같은 제약을 걸고 싶은 값은 보통 열이 맞습니다. JSON 안에 두면 2번 과제처럼 생성 열을 따로 만들어야 인덱스를 쓸 수 있고, 외래 키는 걸 수 없습니다. '
         '모양이 행마다 다르거나 자주 바뀌는 값, 그대로 보관만 하는 원문은 JSON 열이 편합니다.')
b.choice('JSON_VALUE 와 JSON_EXTRACT',
         '`doc` 이 `{"status": "paid"}` 일 때 `WHERE JSON_EXTRACT(doc, \'$.status\') = \'paid\'` 가 한 행도 찾지 못합니다. 이유는?',
         '두 함수가 돌려주는 값을 그대로 SELECT 해 보면 차이가 보입니다.',
         ['JSON_EXTRACT 는 따옴표가 붙은 JSON 값 "paid" 를 돌려줘서 글자 paid 와 같지 않다',
          'JSON_EXTRACT 는 경로 앞에 $ 를 쓰지 않으므로 $.status 경로가 없는 것으로 본다',
          'JSON_EXTRACT 는 숫자만 꺼낼 수 있어서 문자열 값은 언제나 NULL 을 돌려준다',
          'JSON 열은 대소문자를 구분하지 않으므로 비교 전에 LOWER 로 감싸야 같아진다'], 0,
         '`JSON_EXTRACT` 는 JSON 조각을 돌려주므로 문자열이면 따옴표까지 포함한 `"paid"` 가 나옵니다. `JSON_VALUE`(또는 `JSON_UNQUOTE(JSON_EXTRACT(...))`)는 따옴표를 벗긴 스칼라 값 `paid` 를 돌려주므로 글자와 비교할 때는 이쪽을 씁니다. '
         '경로는 두 함수 모두 `$` 로 시작하고, 문자열도 꺼낼 수 있습니다.')
b.fill('JSON 안의 값으로 인덱스를 쓰는 열',
       '문서 안 고객 번호를 담는 생성 열을 더하는 문장을 완성하세요. 값은 표에 저장하지 않고 읽을 때 계산합니다.',
       '생성 열은 식으로 정의하고, 저장하지 않는 종류의 이름을 붙입니다.',
       "ALTER TABLE orders ADD COLUMN customer_id INT\n  AS (JSON_VALUE(doc, '$.customer.id')) {0},\n  ADD INDEX idx_customer (customer_id);",
       ['VIRTUAL', 'DEFAULT', 'STATIC', 'COMPUTED', 'HIDDEN'], [0],
       '`AS (식) VIRTUAL` 은 값을 표에 저장하지 않고 읽을 때 계산하는 생성 열이고, 인덱스를 걸면 계산된 값은 인덱스에 저장됩니다. 값을 표에도 저장하려면 `STORED`(MariaDB 의 `PERSISTENT`)를 씁니다. '
       '`DEFAULT` 는 넣을 값이 없을 때의 기본값이라 문서가 바뀌어도 따라 바뀌지 않고, `STATIC`·`COMPUTED`·`HIDDEN` 은 MariaDB 에 없는 키워드입니다.')
b.order('TEXT 열의 깨진 JSON 을 정리하고 막는 순서',
        '3번 과제처럼 깨진 JSON 이 섞인 TEXT 열에 JSON 검사를 거는 순서로 놓으세요.',
        '각 단계가 앞 단계의 어떤 결과(표의 상태)를 필요로 하는지 따져 보세요.',
        ['ALTER TABLE ... ADD CONSTRAINT ... CHECK (JSON_VALID(body)) 로 제약을 건다',
         'JSON_VALID(body) 가 0 인 행을 세고 내용을 확인해 남겨 둔다',
         '깨진 JSON 을 INSERT 해 보아 거절되는지 확인한다',
         '확인한 깨진 행을 지우거나 고친다'], [1, 3, 0, 2],
        '먼저 깨진 행을 세고 내용을 남겨 둔 다음(나중에 원인을 찾거나 되살릴 수 있게) 지우거나 고칩니다. 깨진 행이 남아 있으면 CHECK 를 거는 ALTER 가 실패합니다. 제약을 건 뒤 깨진 JSON 을 넣어 보아 거절되는지 확인합니다.')

if __name__ == '__main__':
    preview(b)
