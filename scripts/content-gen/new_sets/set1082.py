import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1082: 시스템 설계 단원 93(형식 바꾸기와 호환) 실습 3 — 진짜 MariaDB 에서 옛 앱과 새 앱이 함께 도는 동안 스키마를 바꾼다. 907 뒤에 둔다.
# 근거: 2026-12-05 실습 비율 보강(Jiho "진행하시죠", 시스템 설계 19.3% → 29% 목표). 단원 93 은 23%(퀴즈 904·905, 실습 906·907).
# 비교한 세트: 904·905(새 필드에 멈춘 작업자·같은 키 다른 캐시·되돌린 배포·옛 API 끄기·값 목록에 새 값·기본값 퀴즈),
#   906(셸 앱: 새 필드·바뀐 필드 이름·캐시 형식), 907(셸 앱: 형식 버전·받는 팀 계약 검사·v1 호출자 찾기),
#   815(DB: 배포 중 멈추면 안 되는 열 늘리기·생성 열 추가), 1001(DB: 지우기 전 세기·백업 표), 1081(파생 데이터: 생성 열·트리거 카운터).
#   겹치지 않게: 열 이름 바꾸기를 두 열 + 양방향 트리거로(옛 앱과 새 앱이 함께 쓰는 기간), ENUM 에 새 값을 끝에 붙여 즉시 바꾸기,
#   옛 앱 INSERT 가 깨지지 않는 NOT NULL 새 열, 두 형식이 섞인 JSON 을 한 모양으로 읽는 뷰, 지우려는 열을 쓰는 뷰·프로시저 찾기를 다룬다.
# 샌드박스 linux-db(MariaDB 10.6). 학습자는 root.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def setup(body):
    return (DBUP + "; rm -rf /srv/lab /srv/.lab* /tmp/*.txt /tmp/*.sql; mkdir -p /srv/lab; "
            + put('/srv/.lab_s.sh', 'set -e\ncd /srv/lab\n' + body) + "; sh /srv/.lab_s.sh; rc=$?; rm -f /srv/.lab_s.sh; [ $rc = 0 ]")

M = 'mariadb -N app -e'
N = "n=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 200 + 300 ))\n"
DB = 'mariadb -e "DROP DATABASE IF EXISTS app; CREATE DATABASE app; USE app; '
RID = 'u=$(( $(date +%N | sed "s/^0*//") % 100000 + 100000 )); '

b = SetBuilder(1082, 'DB 열과 JSON 형식 바꾸기 실습: 옛 앱과 함께 열 이름 바꾸기, ENUM 에 새 값, 옛 INSERT 가 사는 NOT NULL 열, 섞인 JSON 을 한 모양으로, 지울 열을 쓰는 곳 찾기',
               '진짜 MariaDB 에서 옛 앱과 새 앱이 함께 도는 동안 스키마를 바꿉니다. 열 이름을 바꾸는 기간에 두 열을 트리거로 맞추고, ENUM 에 새 값을 즉시 바뀌는 방식으로 붙이고, '
               '옛 앱의 INSERT 가 깨지지 않게 NOT NULL 새 열을 더하고, 두 형식이 섞인 JSON 이벤트를 한 모양으로 읽는 뷰를 만들고, 지우려는 열을 아직 쓰는 뷰·프로시저를 찾습니다.',
               'linux-db', '시스템 설계', 93, 0, '🧬',
               [{"title": "MariaDB: CREATE TRIGGER", "url": "https://mariadb.com/kb/en/create-trigger/"},
                {"title": "MariaDB: InnoDB Online DDL (INSTANT)", "url": "https://mariadb.com/kb/en/innodb-online-ddl-operations-with-the-instant-alter-algorithm/"},
                {"title": "MariaDB: JSON_VALUE", "url": "https://mariadb.com/kb/en/json_value/"},
                {"title": "Expand and contract (parallel change)", "url": "https://martinfowler.com/bliki/ParallelChange.html"}], 1082)
b.use_case = '배포가 서버마다 몇 시간씩 섞여 도는 동안 열 이름·값 목록·필수 열·이벤트 형식을 바꿔도 옛 앱이 깨지지 않게 할 수 있어요.'

# 1 열 이름 바꾸기 (두 열 + 트리거)
S1 = setup(N + DB + r'''CREATE TABLE customers (id INT PRIMARY KEY, name VARCHAR(60) NOT NULL) ENGINE=InnoDB;
INSERT INTO customers SELECT seq, CONCAT('customer ', seq) FROM seq_1_to_$n;"
''')
b.nt('옛 앱과 새 앱이 함께 도는 동안 열 이름 바꾸기: 두 열을 트리거로 맞추기',
     '`app.customers.name` 을 `full_name` 으로 바꾸려 합니다. 서버를 한 대씩 배포하므로 한동안 **옛 앱은 `name` 만**, **새 앱은 `full_name` 만** 읽고 씁니다. `RENAME COLUMN` 을 바로 하면 옛 앱이 깨집니다.\n\n'
     '1. `full_name VARCHAR(60)` 열을 더하고 기존 행을 채우세요.\n'
     '2. 트리거를 걸어, 어느 쪽 열로 넣거나 고쳐도 **두 열이 늘 같게** 하세요. 옛 앱은 `INSERT INTO customers (id, name)`, 새 앱은 `INSERT INTO customers (id, full_name)` 처럼 씁니다(`UPDATE` 도 각자 자기 열만 바꿈).',
     '`BEFORE INSERT` 트리거에서 `NEW.full_name` 이 NULL 이면 `NEW.name` 을, `NEW.name` 이 NULL 이면 반대로 채웁니다. `name` 이 NOT NULL 이면 새 앱 INSERT 가 막힐 수 있으니 `MODIFY name VARCHAR(60) NULL` 로 풀어 두면 안전합니다. `BEFORE UPDATE` 에서는 `NEW.name <> OLD.name` 이면 full_name 을, `NEW.full_name <> OLD.full_name` 이면 name 을 맞춥니다(`<=>` 로 NULL 도 비교).',
     "mariadb app <<'EOF'\nALTER TABLE customers MODIFY name VARCHAR(60) NULL, ADD COLUMN full_name VARCHAR(60) NULL;\nUPDATE customers SET full_name = name;\n"
     "DELIMITER //\nCREATE TRIGGER customers_bi BEFORE INSERT ON customers FOR EACH ROW BEGIN\n  IF NEW.full_name IS NULL THEN SET NEW.full_name = NEW.name; END IF;\n  IF NEW.name IS NULL THEN SET NEW.name = NEW.full_name; END IF;\nEND//\n"
     "CREATE TRIGGER customers_bu BEFORE UPDATE ON customers FOR EACH ROW BEGIN\n  IF NOT (NEW.name <=> OLD.name) THEN SET NEW.full_name = NEW.name;\n  ELSEIF NOT (NEW.full_name <=> OLD.full_name) THEN SET NEW.name = NEW.full_name; END IF;\nEND//\nDELIMITER ;\nEOF\n"
     "mariadb app -e \"INSERT INTO customers (id, name) VALUES (90001, 'old app'); INSERT INTO customers (id, full_name) VALUES (90002, 'new app'); SELECT * FROM customers WHERE id > 90000\"\n\n"
     "# 늘리기(새 열 + 양쪽 맞추기) → 옮기기(모든 앱이 새 열을 씀) → 줄이기(옛 열과 트리거 지움) 순서로 하면 어느 시점에 배포를 되돌려도 깨지지 않는다",
     S1,
     [chk('기존 행이 모두 채워졌다', f'[ "$({M} "SELECT COUNT(*) FROM customers WHERE NOT (full_name <=> name) OR full_name IS NULL")" = 0 ]'),
      chk('옛 앱·새 앱 INSERT 모두 두 열이 같다', RID + f'{M} "INSERT INTO customers (id, name) VALUES ($u, \'o$u\'); INSERT INTO customers (id, full_name) VALUES ($u + 1, \'n$u\')" && '
          f'[ "$({M} "SELECT CONCAT(name, \'/\', full_name) FROM customers WHERE id IN ($u, $u + 1) ORDER BY id" | paste -sd,)" = "o$u/o$u,n$u/n$u" ]'),
      chk('옛 앱·새 앱 UPDATE 모두 두 열이 같다', f'{M} "UPDATE customers SET name = \'renamed old\' WHERE id = 1; UPDATE customers SET full_name = \'renamed new\' WHERE id = 2" && '
          f'[ "$({M} "SELECT CONCAT(name, \'/\', full_name) FROM customers WHERE id IN (1, 2) ORDER BY id" | paste -sd,)" = "renamed old/renamed old,renamed new/renamed new" ]')])

# 2 ENUM
S2 = setup(N + DB + r'''CREATE TABLE orders (id INT PRIMARY KEY, status ENUM('new','paid','shipped') NOT NULL) ENGINE=InnoDB;
INSERT INTO orders SELECT seq, ELT(seq % 3 + 1, 'new', 'paid', 'shipped') FROM seq_1_to_$n;"
''')
TYPE2 = f'$({M} "SELECT COLUMN_TYPE FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=\'app\' AND TABLE_NAME=\'orders\' AND COLUMN_NAME=\'status\'")'
b.nt('ENUM 에 새 값을 즉시(INSTANT) 붙이기',
     '`app.orders.status` 는 `ENUM(\'new\',\'paid\',\'shipped\')` 입니다. 환불 기능 때문에 `refunded` 값을 더해야 합니다. 주문 표가 매우 커서, 표를 다시 만드는 변경은 몇 시간 걸립니다.\n\n'
     '`refunded` 를 더하되, 표를 다시 만들지 않고 **즉시 끝나는 방식**(`ALGORITHM=INSTANT`)으로 바꾸세요. 기존 행의 값은 그대로여야 하고, 기존 값들의 순서도 바뀌면 안 됩니다(옛 앱 일부가 ENUM 순번을 씁니다).',
     'ENUM 은 값마다 순번이 있어서 **목록 끝에** 붙일 때만 기존 행을 고칠 필요가 없어 즉시 바뀝니다. `ALTER TABLE orders MODIFY status ENUM(...) NOT NULL, ALGORITHM=INSTANT` 처럼 알고리즘을 적으면, 즉시 바꿀 수 없는 변경은 오류로 거절되어 실수로 몇 시간짜리 변경을 거는 일을 막아 줍니다.',
     "mariadb app -e \"ALTER TABLE orders MODIFY status ENUM('new','paid','shipped','refunded') NOT NULL, ALGORITHM=INSTANT\"\n"
     "mariadb app -e \"ALTER TABLE orders MODIFY status ENUM('new','refunded','paid','shipped','x') NOT NULL, ALGORITHM=INSTANT\" || echo '가운데 끼우면 INSTANT 로는 안 된다'\n"
     "mariadb app -e \"UPDATE orders SET status = 'refunded' WHERE id = 1; SELECT status, status + 0 FROM orders WHERE id <= 3\"\n\n"
     "# 값 목록에 새 값을 더할 때는 끝에 붙인다. 받는 쪽(옛 앱·다른 팀)이 모르는 값을 만나도 멈추지 않게 '모르는 값' 처리를 먼저 배포하고 새 값을 쓰기 시작한다",
     S2,
     [chk("목록이 'new','paid','shipped','refunded' 순이다", f'[ "{TYPE2}" = "enum(\'new\',\'paid\',\'shipped\',\'refunded\')" ]'),
      chk('기존 행 값과 순번이 그대로이고 refunded 를 넣을 수 있다',
          f'[ "$({M} "SELECT COUNT(*) FROM orders WHERE id < 1000 AND status <> \'refunded\' AND (status <> ELT(id % 3 + 1, \'new\', \'paid\', \'shipped\') OR status + 0 <> id % 3 + 1)")" = 0 ] && '
          f'{M} "INSERT INTO orders VALUES (900000 + $(date +%N | sed "s/^0*//") % 99999, \'refunded\')" && [ "$({M} "SELECT COUNT(*) FROM orders WHERE status + 0 = 0")" = 0 ]')])

# 3 NOT NULL 새 열
OLD3 = "#!/bin/sh\n# 옛 앱의 주문 넣기(아직 서버 몇 대에서 돈다). 사용: old_insert.sh 번호 금액\nmariadb app -e \"INSERT INTO payments (id, amount) VALUES ($1, $2)\"\n"
S3 = setup(N + DB + r'''CREATE TABLE payments (id INT PRIMARY KEY, amount INT NOT NULL) ENGINE=InnoDB;
INSERT INTO payments SELECT seq, seq * 100 FROM seq_1_to_$n;"
''' + put('/srv/lab/old_insert.sh', OLD3) + '\nchmod +x old_insert.sh\n')
b.nt('옛 앱의 INSERT 가 깨지지 않게 NOT NULL 새 열 더하기',
     '해외 결제 때문에 `app.payments` 에 통화 열 `currency CHAR(3)` 를 더하려 합니다. 이 값은 **없으면 안 되는 값(NOT NULL)** 입니다. 그런데 아직 서버 몇 대에서 도는 옛 앱(`/srv/lab/old_insert.sh 번호 금액`)은 `currency` 를 모르고 `INSERT INTO payments (id, amount)` 만 합니다.\n\n'
     '`currency` 를 **NOT NULL** 로 더하되, 기존 행과 옛 앱이 넣는 행은 `KRW` 가 되게 하세요. 새 앱은 `currency` 를 직접 넣습니다.',
     'NOT NULL 열을 기본값 없이 더하면 엄격 모드에서 옛 앱의 INSERT 가 "기본값이 없다" 오류로 실패합니다. `ADD COLUMN currency CHAR(3) NOT NULL DEFAULT \'KRW\'` 로 더하면 기존 행도 KRW 로 보이고 옛 INSERT 도 삽니다.',
     "mariadb app -e \"ALTER TABLE payments ADD COLUMN currency CHAR(3) NOT NULL DEFAULT 'KRW'\"\n/srv/lab/old_insert.sh 99001 500\n"
     "mariadb app -e \"INSERT INTO payments VALUES (99002, 700, 'USD'); SELECT * FROM payments WHERE id > 99000\"\n\n"
     "# 필수 열을 더할 때는 옛 쓰기가 무엇을 넣을지 먼저 정한다(기본값). 모든 앱이 값을 넣게 된 뒤에 필요하면 기본값을 뗀다",
     S3,
     [chk('currency 가 NOT NULL 이고 기존 행은 KRW 다',
          f'[ "$({M} "SELECT IS_NULLABLE FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=\'app\' AND TABLE_NAME=\'payments\' AND COLUMN_NAME=\'currency\'")" = NO ] && '
          f'[ "$({M} "SELECT COUNT(*) FROM payments WHERE currency <> \'KRW\' AND id < 1000")" = 0 ]'),
      chk('옛 앱 INSERT 가 살고 KRW 가 된다', RID + '! grep -qi currency /srv/lab/old_insert.sh && ' + f'/srv/lab/old_insert.sh $u 123 >/dev/null 2>&1 && [ "$({M} "SELECT currency FROM payments WHERE id = $u")" = KRW ]'),
      chk('새 앱은 통화를 직접 넣는다', RID + f'{M} "INSERT INTO payments (id, amount, currency) VALUES ($u, 9, \'USD\')" && [ "$({M} "SELECT currency FROM payments WHERE id = $u")" = USD ]')])

# 4 섞인 JSON 뷰
S4 = setup(N + DB + r'''CREATE TABLE events (id INT PRIMARY KEY, body LONGTEXT NOT NULL CHECK (JSON_VALID(body))) ENGINE=InnoDB;
INSERT INTO events SELECT seq, IF(seq % 3 = 0,
  CONCAT('{\"v\":2,\"order\":', seq, ',\"amount_minor\":', seq * 150, ',\"currency\":\"', ELT(seq % 2 + 1, 'USD', 'EUR'), '\"}'),
  CONCAT('{\"order\":', seq, ',\"amount\":', seq * 10, '}')) FROM seq_1_to_$n;"
''')
VIEW4 = (f'[ "$({M} "SELECT COUNT(*) FROM events e LEFT JOIN payments_v2 p ON p.event_id = e.id AND p.order_id = e.id '
         'AND p.amount_minor = IF(e.id % 3 = 0, e.id * 150, e.id * 10000) AND p.currency = IF(e.id % 3 = 0, ELT(e.id % 2 + 1, \'USD\', \'EUR\'), \'KRW\') WHERE p.event_id IS NULL")" = 0 ]')
b.nt('두 형식이 섞인 JSON 이벤트를 한 모양으로 읽는 뷰',
     '`app.events.body` 에는 결제 이벤트가 JSON 으로 쌓여 있는데 형식이 두 가지입니다.\n\n'
     '- 옛 형식(버전 표시 없음): `{"order": 번호, "amount": 원}` — 통화는 늘 원화, 금액은 **원 단위**\n'
     '- 새 형식: `{"v": 2, "order": 번호, "amount_minor": 최소단위금액, "currency": "USD"}`\n\n'
     '정산 팀이 형식을 신경 쓰지 않게 뷰 `app.payments_v2(event_id, order_id, amount_minor, currency)` 를 만드세요. 옛 형식은 `currency` 를 `KRW`, `amount_minor` 를 **원 × 1000** 으로 바꿉니다(이 정산 시스템은 모든 통화 금액을 1/1000 단위 정수로 저장합니다).',
     '`JSON_VALUE(body, \'$.v\')` 로 버전을 보고 `IF` 나 `CASE` 로 나눕니다. `JSON_VALUE(body, \'$.amount\') * 1000`, `COALESCE(JSON_VALUE(body, \'$.currency\'), \'KRW\')` 처럼 씁니다.',
     "mariadb app <<'EOF'\nCREATE OR REPLACE VIEW payments_v2 AS\nSELECT id AS event_id,\n       JSON_VALUE(body, '$.order') + 0 AS order_id,\n"
     "       CASE WHEN JSON_VALUE(body, '$.v') = '2' THEN JSON_VALUE(body, '$.amount_minor') + 0 ELSE JSON_VALUE(body, '$.amount') * 1000 END AS amount_minor,\n"
     "       COALESCE(JSON_VALUE(body, '$.currency'), 'KRW') AS currency\nFROM events;\nEOF\nmariadb app -e 'SELECT * FROM payments_v2 LIMIT 4'\n\n"
     "# 형식이 바뀌어도 쌓인 옛 이벤트는 그대로 남는다. 읽는 곳마다 두 형식을 다루게 하지 말고, 한 곳(뷰·변환 계층)에서 새 모양으로 맞춰 준다. 새 형식에 버전 표시를 넣어 두면 다음 변경이 쉬워진다",
     S4,
     [chk('모든 이벤트가 한 모양으로 맞게 나온다', VIEW4),
      chk('이벤트 수와 뷰 행 수가 같다', f'[ "$({M} "SELECT COUNT(*) FROM payments_v2")" = "$({M} "SELECT COUNT(*) FROM events")" ]')])

# 5 지울 열을 쓰는 곳 찾기
S5 = setup(DB + r'''CREATE TABLE products (id INT PRIMARY KEY, name VARCHAR(40), legacy_code VARCHAR(20), sku VARCHAR(20)) ENGINE=InnoDB;
CREATE TABLE stock (product_id INT, qty INT) ENGINE=InnoDB;"
k=$(( $(od -An -tu1 -N1 /dev/urandom | tr -d ' ') % 4 ))
mariadb app <<'EOF'
CREATE VIEW v_catalog AS SELECT id, name, sku FROM products;
CREATE VIEW v_export AS SELECT id, legacy_code AS code FROM products;
CREATE VIEW v_stock AS SELECT p.sku, s.qty FROM products p JOIN stock s ON s.product_id = p.id;
CREATE VIEW v_old_feed AS SELECT p.legacy_code, s.qty FROM products p JOIN stock s ON s.product_id = p.id;
CREATE PROCEDURE find_by_code(IN c VARCHAR(20)) SELECT * FROM products WHERE legacy_code = c;
CREATE PROCEDURE find_by_sku(IN c VARCHAR(20)) SELECT * FROM products WHERE sku = c;
EOF
case $k in
  0) mariadb app -e "CREATE VIEW v_partner AS SELECT id, UPPER(legacy_code) AS c FROM products" ;;
  1) mariadb app -e "CREATE PROCEDURE sync_partner() UPDATE products SET legacy_code = sku WHERE legacy_code IS NULL" ;;
  2) mariadb app -e "CREATE VIEW v_label AS SELECT id, CONCAT(name, ' ', sku) AS label FROM products" ;;
  3) mariadb app -e "CREATE FUNCTION code_of(i INT) RETURNS VARCHAR(20) READS SQL DATA RETURN (SELECT legacy_code FROM products WHERE id = i)" ;;
esac
{ mariadb -N -e "SELECT TABLE_NAME FROM information_schema.VIEWS WHERE TABLE_SCHEMA='app' AND VIEW_DEFINITION LIKE '%legacy_code%'"
  mariadb -N -e "SELECT ROUTINE_NAME FROM information_schema.ROUTINES WHERE ROUTINE_SCHEMA='app' AND ROUTINE_DEFINITION LIKE '%legacy_code%'"; } | sort > /srv/.lab_ans
''')
b.nt('지우려는 열을 아직 쓰는 뷰·프로시저·함수 찾기',
     '`app.products.legacy_code` 열을 지우려 합니다. 앱 코드는 다 고쳤지만, DB 안의 **뷰·저장 프로시저·함수**가 이 열을 쓰고 있으면 지운 뒤 그것들이 깨집니다(뷰는 지울 때 막아 주지도 않습니다).\n\n'
     '`app` 데이터베이스에서 `legacy_code` 를 쓰는 뷰와 프로시저·함수의 이름을 모두 찾아 한 줄에 하나씩 정렬(`sort`)해 `/tmp/users_of_legacy.txt` 에 쓰세요. 아직 열은 지우지 마세요.',
     '뷰 정의는 `information_schema.VIEWS` 의 `VIEW_DEFINITION`, 프로시저와 함수의 본문은 `information_schema.ROUTINES` 의 `ROUTINE_DEFINITION` 에 있습니다. `LIKE \'%legacy_code%\'` 로 찾고 이름 열(`TABLE_NAME`, `ROUTINE_NAME`)만 뽑습니다.',
     "{ mariadb -N -e \"SELECT TABLE_NAME FROM information_schema.VIEWS WHERE TABLE_SCHEMA = 'app' AND VIEW_DEFINITION LIKE '%legacy_code%'\"\n"
     "  mariadb -N -e \"SELECT ROUTINE_NAME FROM information_schema.ROUTINES WHERE ROUTINE_SCHEMA = 'app' AND ROUTINE_DEFINITION LIKE '%legacy_code%'\"; } | sort > /tmp/users_of_legacy.txt\ncat /tmp/users_of_legacy.txt\n\n"
     "# 열을 지우기 전에 쓰는 곳을 모두 찾는다: 앱 코드, DB 안의 뷰·루틴·트리거, 그리고 다른 팀의 보고서·추출 작업. 먼저 쓰는 곳을 옮기고, 한동안 열을 숨겨 두었다가(또는 쓰기만 멈추고) 지운다",
     S5,
     [chk('legacy_code 를 쓰는 뷰·루틴 이름이 모두 맞다', '[ "$(grep . /tmp/users_of_legacy.txt 2>/dev/null | tr -d " " | sort | paste -sd,)" = "$(paste -sd, /srv/.lab_ans)" ]'),
      chk('열은 아직 지우지 않았다', f'[ "$({M} "SELECT COUNT(*) FROM information_schema.COLUMNS WHERE TABLE_SCHEMA=\'app\' AND TABLE_NAME=\'products\' AND COLUMN_NAME=\'legacy_code\'")" = 1 ]')])

b.choice('ENUM 가운데에 값을 끼우면',
         '`ENUM(\'new\',\'paid\',\'shipped\')` 의 `new` 와 `paid` 사이에 `pending` 을 끼웠습니다. 무엇이 문제일까요?',
         'ENUM 은 값마다 순번(1, 2, 3...)으로 저장됩니다.',
         ['기존 값들의 순번이 밀려 표를 다시 쓰고, 순번을 쓰던 곳이 틀린다', '아무 문제 없이 즉시 끝난다', '새 값을 넣을 수 없다', '기존 행이 모두 pending 으로 바뀐다'], 0,
         '가운데에 끼우면 `paid`·`shipped` 의 순번이 하나씩 밀리므로 모든 행을 다시 써야 하고(즉시 변경 불가), `status + 0` 이나 정렬처럼 순번에 기대던 곳이 틀립니다. 새 값은 끝에 붙입니다.')

b.fill('옛 앱의 INSERT 를 살리는 필수 열',
       '옛 앱은 `currency` 를 모르고 `INSERT INTO payments (id, amount)` 만 합니다. 필수 열을 더해도 옛 INSERT 가 살게 빈칸을 고르세요.',
       '값이 주어지지 않으면 쓸 값을 정합니다.',
       "ALTER TABLE payments ADD COLUMN currency CHAR(3) NOT NULL {0};",
       ["DEFAULT 'KRW'", 'NULL', 'UNIQUE', 'AFTER amount'], [0],
       '기본값이 있으면 옛 INSERT 는 그 값으로 채워지고 기존 행도 그 값으로 보입니다. `NULL` 은 NOT NULL 과 모순이고, `UNIQUE` 는 같은 값을 막아 오히려 실패하며, `AFTER` 는 열 위치만 정합니다.')

if __name__ == '__main__':
    preview(b)
