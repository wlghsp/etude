import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1252: 시스템 설계 단원 91(여러 고객사 나눠 쓰기) 실습 3 — 1072 뒤에 둔다. 실습 4개(퀴즈 없음).
# 근거: 2026-12-15 Jiho "작업 계속 진행하자" / "병렬로 에이전트 돌려서 작업량을 늘려줘". 단원 91 은 실습 28%(877·1072).
# 비교한 세트: 875·876(나누는 방식·전용 DB·계약 끝난 고객사 퀴즈), 877(셸 앱의 고객사 조건·주소의 고객사 ID·고객사별 큐),
#   1072(고객사 전용 뷰·계정, 한 고객사만 되살리기, 멈춘 스키마 변경, 흩어진 사용량), 963·747·1001(일반 외래 키·CHECK·삭제 순서),
#   967(트리거·프로시저의 SIGNAL, 재고), 665·707(계정 접속 수 제한·--where 부분 덤프), 742(일부 행 복원), 563·767(Redis ACL 키 범위·접두어별 메모리),
#   1057(샤드·파티션), 505(복합 인덱스), 1187(테넌트별 공정 대기열 알고리즘).
#   겹치지 않게: 고객사까지 묶은 복합 외래 키(다른 회사 고객을 가리키는 주문 — 일반 FK 로는 못 막음), 고객사마다 따로 매기는 번호(전역 UNIQUE →
#   고객사 단위 UNIQUE), 큰 고객사 하나를 공유 DB 에서 전용 DB 로 옮기기(CREATE TABLE LIKE 는 외래 키를 복사하지 않는 함정),
#   요금제별 사용자 수 상한을 DB 트리거로(요금제 표를 읽어 판단)를 다룬다.
# 샌드박스 linux-db(MariaDB 10.6, 서버는 DBUP 의 mysqld_safe 로 띄움). 학습자는 root. 행 수·고객사·상한은 실행마다 무작위.
# 기대값은 /var/tmp/.lab_* (위협 모델 안).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def setup(body):
    return (DBUP + "; rm -rf /srv/lab /var/tmp/.lab_* /tmp/*.txt /tmp/*.sql; mkdir -p /srv/lab; "
            "for d in $(mariadb -N -e \"SHOW DATABASES LIKE 't\\_%'\"); do mariadb -e \"DROP DATABASE $d\"; done; "
            "mariadb -e 'DROP DATABASE IF EXISTS saas; CREATE DATABASE saas'; "
            + put('/var/tmp/.lab_s.sh', 'set -e\ncd /srv/lab\n' + body) + "; sh /var/tmp/.lab_s.sh; rc=$?; rm -f /var/tmp/.lab_s.sh; [ $rc = 0 ]")

def rnd(lo, span):
    return f"$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % {span} + {lo} ))"

def same(sql, f, db='saas'):
    return f'[ "$(mariadb -N {db} -e "{sql}" 2>/dev/null)" = "$(cat {f})" ]'

RID = "r=$(( $(od -An -N4 -tu4 /dev/urandom | tr -d ' ') % 100000 + 900000 ))"

b = SetBuilder(1252, '고객사 번호와 전용 DB 실습: 다른 회사 고객을 가리키는 주문, 고객사마다 1번부터 매기는 번호, 큰 고객사를 전용 DB 로, 요금제별 사용자 수 상한',
               '여러 고객사가 한 DB 를 같이 쓸 때 DB 가 직접 지켜야 하는 규칙을 진짜 MariaDB 로 만듭니다. 주문이 다른 회사의 고객을 가리키지 못하게 고객사까지 묶은 외래 키를 걸고, '
               '청구서 번호를 고객사마다 따로 매기게 유일 조건을 바꾸고, 커진 고객사 하나를 외래 키까지 그대로 전용 DB 로 옮기고, 요금제에 적힌 사용자 수 상한을 트리거로 지킵니다.',
               'linux-db', '시스템 설계', 91, 0, '🏢',
               [{"title": "MariaDB: Foreign Keys", "url": "https://mariadb.com/kb/en/foreign-keys/"},
                {"title": "MariaDB: ALTER TABLE", "url": "https://mariadb.com/kb/en/alter-table/"},
                {"title": "MariaDB: mariadb-dump", "url": "https://mariadb.com/kb/en/mariadb-dump/"},
                {"title": "MariaDB: CREATE TRIGGER", "url": "https://mariadb.com/kb/en/create-trigger/"},
                {"title": "MariaDB: SIGNAL", "url": "https://mariadb.com/kb/en/signal/"}], 1252)
b.use_case = '여러 고객사가 한 DB 를 쓰는 서비스에서 고객사 사이 참조·번호·요금제 상한을 DB 가 지키게 하고, 커진 고객사를 전용 DB 로 떼어 낼 수 있어요.'

# 1 다른 고객사의 고객을 가리키는 주문
S1 = setup(f"c=$(( {rnd(14, 7)} * 3 ))\nn={rnd(300, 200)}\nk={rnd(3, 5)}\n" + r'''mariadb saas -e "
CREATE TABLE customers (id INT PRIMARY KEY, tenant VARCHAR(20) NOT NULL, name VARCHAR(40) NOT NULL, KEY (tenant)) ENGINE=InnoDB;
INSERT INTO customers SELECT seq, ELT(seq % 3 + 1, 'acme', 'beta', 'gamma'), CONCAT('cust-', seq) FROM seq_1_to_$c;
CREATE TABLE orders (id INT PRIMARY KEY, tenant VARCHAR(20) NOT NULL, customer_id INT NOT NULL, amount INT NOT NULL,
  CONSTRAINT fk_orders_customer FOREIGN KEY (customer_id) REFERENCES customers (id)) ENGINE=InnoDB;
INSERT INTO orders SELECT o.seq, cu.tenant, cu.id, o.seq * 37 % 5000 + 100 FROM seq_1_to_$n o JOIN customers cu ON cu.id = o.seq % $c + 1;
UPDATE orders SET customer_id = customer_id % $c + 1 ORDER BY RAND() LIMIT $k;"
mariadb -N saas -e "SELECT o.id FROM orders o JOIN customers cu ON cu.id = o.customer_id WHERE cu.tenant <> o.tenant ORDER BY o.id" > /var/tmp/.lab_cross
mariadb -N saas -e "SELECT o.id, o.tenant, o.customer_id, o.amount FROM orders o JOIN customers cu ON cu.id = o.customer_id WHERE cu.tenant <> o.tenant ORDER BY o.id" > /var/tmp/.lab_hold
mariadb -N saas -e "SELECT COUNT(*), SUM(o.amount), SUM(o.customer_id) FROM orders o JOIN customers cu ON cu.id = o.customer_id WHERE cu.tenant = o.tenant" > /var/tmp/.lab_ok
[ "$(wc -l < /var/tmp/.lab_cross)" = "$k" ]
''')
b.nt('다른 회사의 고객을 가리키는 주문: 고객사까지 묶은 외래 키',
     '`saas.customers` 와 `saas.orders` 는 고객사 `acme`, `beta`, `gamma` 가 같이 쓰고, 행마다 `tenant` 열이 있습니다. `orders.customer_id` 에는 이미 외래 키(`customers.id` 참조)가 걸려 있는데도, '
     '가져오기 스크립트의 실수로 **다른 고객사의 고객**을 가리키는 주문이 몇 건 들어갔습니다(주문의 `tenant` 와 고객의 `tenant` 가 다름).\n\n'
     '1. 그런 주문의 `id` 를 한 줄에 하나씩, 작은 수부터 `/tmp/cross.txt` 에 쓰세요.\n'
     '2. 그 주문들을 `saas.orders_hold` 표(열은 `orders` 와 같게)로 옮기고 `orders` 에서는 빼세요. 나머지 주문은 그대로 둡니다.\n'
     '3. 앞으로는 DB 가 막게 하세요: 주문의 `(tenant, customer_id)` 가 **같은 고객사의** 고객 `(tenant, id)` 만 가리킬 수 있어야 합니다.',
     '찾기는 `orders` 와 `customers` 를 `customer_id = id` 로 잇고 두 `tenant` 가 다른 행입니다. 지금 외래 키는 `id` 하나만 보므로 고객이 있기만 하면 통과합니다. '
     '두 열 외래 키는 참조되는 쪽에 같은 순서의 인덱스가 있어야 하니 `customers` 에 `UNIQUE (tenant, id)` 를 먼저 더하고, `orders` 에 `FOREIGN KEY (tenant, customer_id) REFERENCES customers (tenant, id)` 를 겁니다. '
     '잘못된 행이 남아 있으면 외래 키를 걸 때 거절됩니다.',
     "mariadb -N saas -e \"SELECT o.id FROM orders o JOIN customers c ON c.id = o.customer_id WHERE c.tenant <> o.tenant ORDER BY o.id\" > /tmp/cross.txt\ncat /tmp/cross.txt\n"
     "mariadb saas -e \"CREATE TABLE orders_hold LIKE orders;\n"
     "  INSERT INTO orders_hold SELECT o.* FROM orders o JOIN customers c ON c.id = o.customer_id WHERE c.tenant <> o.tenant;\n"
     "  DELETE FROM orders WHERE id IN (SELECT id FROM orders_hold);\n"
     "  ALTER TABLE customers ADD UNIQUE KEY uq_tenant_id (tenant, id);\n"
     "  ALTER TABLE orders ADD CONSTRAINT fk_orders_tenant_customer FOREIGN KEY (tenant, customer_id) REFERENCES customers (tenant, id)\"\n"
     "# 확인: 다른 고객사 고객을 가리키는 주문은 거절된다(ERROR 1452)\n"
     "mariadb saas -e \"INSERT INTO orders VALUES (999999, 'acme', (SELECT id FROM customers WHERE tenant = 'beta' LIMIT 1), 1)\" || true\n\n"
     "# 고객 번호만 참조하는 외래 키는 '그 고객이 있는가'만 본다. 고객사 열까지 묶어 참조하면 앱 코드가 실수해도 다른 회사 데이터와 엮이지 않는다",
     S1,
     [chk('다른 고객사 고객을 가리키던 주문 번호를 작은 수부터 적었다',
          '[ "$(grep -E "^[0-9]+" /tmp/cross.txt 2>/dev/null | tr -d " \\r" | paste -sd,)" = "$(paste -sd, /var/tmp/.lab_cross)" ]'),
      chk('그 주문들은 orders_hold 로 옮겨졌고 orders 에는 없다',
          same("SELECT id, tenant, customer_id, amount FROM orders_hold ORDER BY id", '/var/tmp/.lab_hold') +
          ' && [ "$(mariadb -N saas -e "SELECT COUNT(*) FROM orders WHERE id IN ($(paste -sd, /var/tmp/.lab_cross))")" = 0 ]'),
      chk('나머지 주문은 그대로다', same("SELECT COUNT(*), SUM(amount), SUM(customer_id) FROM orders", '/var/tmp/.lab_ok')),
      chk('다른 고객사 고객을 가리키는 새 주문은 DB 가 거절하고, 같은 고객사 고객은 받는다',
          RID + '; ! mariadb saas -e "START TRANSACTION; INSERT INTO orders VALUES ($r, \'acme\', (SELECT id FROM customers WHERE tenant = \'beta\' LIMIT 1), 1); ROLLBACK" 2>/dev/null && '
          '! mariadb saas -e "START TRANSACTION; INSERT INTO orders VALUES ($r, \'gamma\', (SELECT id FROM customers WHERE tenant = \'acme\' LIMIT 1), 1); ROLLBACK" 2>/dev/null && '
          'mariadb saas -e "START TRANSACTION; INSERT INTO orders VALUES ($r, \'beta\', (SELECT id FROM customers WHERE tenant = \'beta\' LIMIT 1), 1); ROLLBACK"')])

# 2 고객사마다 따로 매기는 번호
S2 = setup(f"n={rnd(80, 120)}\nm={rnd(20, 30)}\n" + r'''mariadb saas -e "
CREATE TABLE invoices (id INT AUTO_INCREMENT PRIMARY KEY, tenant VARCHAR(20) NOT NULL, invoice_no INT NOT NULL, amount INT NOT NULL,
  UNIQUE KEY uq_invoice_no (invoice_no), KEY (tenant)) ENGINE=InnoDB;
INSERT INTO invoices (tenant, invoice_no, amount) SELECT 'acme', seq, seq * 31 % 7000 + 100 FROM seq_1_to_$n;"
{ echo "-- beta 가 옛 시스템에서 쓰던 청구서 번호 그대로 가져오기"
  for i in $(seq 1 $m); do echo "INSERT INTO invoices (tenant, invoice_no, amount) VALUES ('beta', $i, $(( i * 53 % 4000 + 200 )));"; done; } > /srv/lab/beta_import.sql
mariadb -N saas -e "SELECT COUNT(*), SUM(invoice_no), SUM(amount) FROM invoices WHERE tenant = 'acme'" > /var/tmp/.lab_acme
echo "$m $(( m * (m + 1) / 2 ))" > /var/tmp/.lab_beta
''')
b.nt('새로 들어온 고객사도 청구서를 1번부터: 고객사마다 따로 매기는 번호',
     '`saas.invoices` 는 처음에 고객사 `acme` 하나만 쓰던 표라 청구서 번호 `invoice_no` 에 표 전체에서 유일하라는 조건(`uq_invoice_no`)이 걸려 있습니다. '
     '새 고객사 `beta` 가 옛 시스템의 청구서(1번부터)를 그대로 가져오려고 `mariadb saas < /srv/lab/beta_import.sql` 을 돌렸더니 첫 줄부터 `Duplicate entry` 로 거절됩니다.\n\n'
     '1. 청구서 번호가 **고객사 안에서만** 유일하도록 조건을 바꾸세요. 같은 고객사 안에서 같은 번호는 여전히 거절되어야 합니다.\n'
     '2. `beta_import.sql` 을 다시 돌려 beta 의 청구서를 모두 넣으세요. acme 의 청구서는 그대로 둡니다.',
     '`SHOW CREATE TABLE invoices` 로 지금 조건을 봅니다. 조건을 그냥 지우면 같은 고객사의 번호 중복도 들어갑니다. '
     '`ALTER TABLE ... DROP INDEX 옛이름, ADD UNIQUE KEY 새이름 (tenant, invoice_no)` 처럼 고객사 열을 앞에 둔 두 열 유일 조건으로 바꿉니다.',
     "mariadb saas -e \"SHOW CREATE TABLE invoices\\G\"\n"
     "mariadb saas -e \"ALTER TABLE invoices DROP INDEX uq_invoice_no, ADD UNIQUE KEY uq_tenant_invoice_no (tenant, invoice_no)\"\n"
     "mariadb saas < /srv/lab/beta_import.sql\n"
     "mariadb saas -e \"SELECT tenant, COUNT(*), MIN(invoice_no), MAX(invoice_no) FROM invoices GROUP BY tenant\"\n"
     "mariadb saas -e \"INSERT INTO invoices (tenant, invoice_no, amount) VALUES ('beta', 1, 1)\" || true   # 같은 고객사 중복은 거절\n\n"
     "# 고객사가 하나일 때 만든 '표 전체에서 유일' 조건은 여러 고객사가 같이 쓰기 시작하면 고객사 단위로 바꿔야 한다. 고객사 열을 앞에 두면 고객사별 조회에도 그 인덱스를 쓸 수 있다",
     S2,
     [chk('beta 의 청구서가 1번부터 모두 들어갔다',
          '[ "$(mariadb -N saas -e "SELECT COUNT(*), SUM(invoice_no) FROM invoices WHERE tenant = \'beta\'" 2>/dev/null | tr "\\t" " ")" = "$(cat /var/tmp/.lab_beta)" ]'),
      chk('acme 의 청구서는 그대로다', same("SELECT COUNT(*), SUM(invoice_no), SUM(amount) FROM invoices WHERE tenant = 'acme'", '/var/tmp/.lab_acme')),
      chk('같은 고객사 안의 같은 번호는 여전히 거절된다',
          '! mariadb saas -e "START TRANSACTION; INSERT INTO invoices (tenant, invoice_no, amount) VALUES (\'acme\', 1, 1); ROLLBACK" 2>/dev/null && '
          '! mariadb saas -e "START TRANSACTION; INSERT INTO invoices (tenant, invoice_no, amount) VALUES (\'beta\', 1, 1); ROLLBACK" 2>/dev/null && '
          'mariadb saas -e "START TRANSACTION; INSERT INTO invoices (tenant, invoice_no, amount) VALUES (\'gamma\', 1, 1); ROLLBACK"')])

# 3 큰 고객사를 전용 DB 로
S3 = setup(r'''set -- acme beta gamma delta omega
i=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 5 + 1 ))
eval big=\${$i}
mariadb saas -e "
CREATE TABLE projects (id INT PRIMARY KEY, tenant VARCHAR(20) NOT NULL, name VARCHAR(40) NOT NULL, KEY (tenant)) ENGINE=InnoDB;
CREATE TABLE tasks (id INT PRIMARY KEY, tenant VARCHAR(20) NOT NULL, project_id INT NOT NULL, title VARCHAR(40) NOT NULL, done TINYINT NOT NULL,
  KEY (tenant), CONSTRAINT fk_tasks_project FOREIGN KEY (project_id) REFERENCES projects (id)) ENGINE=InnoDB;
INSERT INTO projects SELECT seq, ELT(seq % 5 + 1, 'acme', 'beta', 'gamma', 'delta', 'omega'), CONCAT('proj-', seq) FROM seq_1_to_40;
INSERT INTO tasks SELECT t.seq, p.tenant, p.id, CONCAT('task-', t.seq), t.seq % 3 = 0 FROM seq_1_to_400 t JOIN projects p ON p.id = t.seq % 40 + 1;
INSERT INTO tasks SELECT 1000 + t.seq, p.tenant, p.id, CONCAT('task-', 1000 + t.seq), 0 FROM seq_1_to_300 t JOIN projects p ON p.id = t.seq % 40 + 1 WHERE p.tenant = '$big';"
echo "$big" > /var/tmp/.lab_big
P="SELECT COUNT(*), SUM(CRC32(CONCAT_WS('|', id, tenant, name))) FROM projects"
T="SELECT COUNT(*), SUM(CRC32(CONCAT_WS('|', id, tenant, project_id, title, done))) FROM tasks"
mariadb -N saas -e "$P WHERE tenant = '$big'; $T WHERE tenant = '$big'" > /var/tmp/.lab_bigrows
mariadb -N saas -e "$P WHERE tenant <> '$big'; $T WHERE tenant <> '$big'" > /var/tmp/.lab_others
''')
CHKP = "SELECT COUNT(*), SUM(CRC32(CONCAT_WS('|', id, tenant, name))) FROM projects"
CHKT = "SELECT COUNT(*), SUM(CRC32(CONCAT_WS('|', id, tenant, project_id, title, done))) FROM tasks"
b.nt('커진 고객사 하나를 공유 DB 에서 전용 DB 로 옮기기',
     '`saas` 데이터베이스의 `projects`, `tasks` 표는 다섯 고객사가 같이 쓰고 행마다 `tenant` 열이 있습니다(`tasks.project_id` 는 외래 키로 `projects.id` 를 가리킴). '
     '그중 **작업(`tasks`) 행이 가장 많은 고객사**가 다른 고객사를 느리게 만들어서, 그 고객사만 전용 데이터베이스로 떼어 내기로 했습니다.\n\n'
     '1. 그 고객사를 찾고, 이름이 `t_<고객사>`(예: `t_acme`)인 데이터베이스를 만드세요.\n'
     '2. 그 안에 `projects`, `tasks` 를 원래와 같은 구조로(**외래 키 포함**) 만들고, 그 고객사의 행만 번호(`id`)와 값을 그대로 옮기세요.\n'
     '3. 옮긴 행은 `saas` 에서 지우세요. 다른 고객사의 행은 그대로 둡니다.',
     '`SELECT tenant, COUNT(*) FROM tasks GROUP BY tenant` 로 고릅니다. `CREATE TABLE ... LIKE` 는 인덱스는 복사하지만 외래 키는 복사하지 않습니다(`SHOW CREATE TABLE` 로 비교해 보세요). '
     '`mariadb-dump --where="tenant=\'고객사\'" saas projects tasks` 는 표 구조(외래 키 포함)와 조건에 맞는 행만 덤프하니, 이것을 새 데이터베이스에 부어도 됩니다. '
     '`saas` 에서 지울 때는 외래 키 때문에 `tasks` 를 먼저 지웁니다.',
     "mariadb saas -e \"SELECT tenant, COUNT(*) FROM tasks GROUP BY tenant ORDER BY 2 DESC\"\n"
     "t=$(mariadb -N saas -e \"SELECT tenant FROM tasks GROUP BY tenant ORDER BY COUNT(*) DESC LIMIT 1\")\n"
     "mariadb -e \"CREATE DATABASE t_$t\"\n"
     "mariadb-dump --single-transaction --where=\"tenant='$t'\" saas projects tasks | mariadb t_$t\n"
     "mariadb t_$t -e \"SHOW CREATE TABLE tasks\\G; SELECT COUNT(*) FROM projects; SELECT COUNT(*) FROM tasks\"\n"
     "mariadb saas -e \"DELETE FROM tasks WHERE tenant = '$t'; DELETE FROM projects WHERE tenant = '$t'\"\n\n"
     "# 고객사를 떼어 낼 때는 데이터만이 아니라 제약까지 옮겨야 새 DB 에서도 같은 규칙이 지켜진다. 실제 서비스에서는 그 사이 쓰기를 막거나 변경분을 따라잡는 단계와, 앱이 이 고객사를 새 DB 로 보내도록 바꾸는 단계가 더 붙는다",
     S3,
     [chk('t_<고객사> 에 그 고객사의 행이 번호와 값 그대로 다 있다',
          'b=$(cat /var/tmp/.lab_big); [ "$(mariadb -N t_$b -e "' + CHKP + '; ' + CHKT + '" 2>/dev/null)" = "$(cat /var/tmp/.lab_bigrows)" ]'),
      chk('새 데이터베이스의 tasks 에도 projects 를 가리키는 외래 키가 있다',
          'b=$(cat /var/tmp/.lab_big); [ "$(mariadb -N -e "SELECT COUNT(*) FROM information_schema.REFERENTIAL_CONSTRAINTS WHERE CONSTRAINT_SCHEMA = \'t_$b\' AND TABLE_NAME = \'tasks\' AND REFERENCED_TABLE_NAME = \'projects\' AND UNIQUE_CONSTRAINT_SCHEMA = \'t_$b\'")" -ge 1 ]'),
      chk('옮긴 고객사의 행은 saas 에 없다',
          'b=$(cat /var/tmp/.lab_big); [ "$(mariadb -N saas -e "SELECT (SELECT COUNT(*) FROM projects WHERE tenant = \'$b\') + (SELECT COUNT(*) FROM tasks WHERE tenant = \'$b\')")" = 0 ]'),
      chk('다른 고객사의 행은 saas 에 그대로다',
          'b=$(cat /var/tmp/.lab_big); [ "$(mariadb -N saas -e "' + CHKP + ' WHERE tenant <> \'$b\'; ' + CHKT + ' WHERE tenant <> \'$b\'")" = "$(cat /var/tmp/.lab_others)" ]')])

# 4 요금제별 사용자 수 상한
S4 = setup(f"f={rnd(3, 4)}\np={rnd(20, 21)}\n" + r'''mariadb saas -e "
CREATE TABLE plans (plan VARCHAR(10) PRIMARY KEY, max_users INT NOT NULL) ENGINE=InnoDB;
INSERT INTO plans VALUES ('free', $f), ('pro', $p);
CREATE TABLE tenants (tenant VARCHAR(20) PRIMARY KEY, plan VARCHAR(10) NOT NULL, FOREIGN KEY (plan) REFERENCES plans (plan)) ENGINE=InnoDB;
INSERT INTO tenants VALUES ('acme', 'free'), ('beta', 'free'), ('gamma', 'pro');
CREATE TABLE users (id INT AUTO_INCREMENT PRIMARY KEY, tenant VARCHAR(20) NOT NULL, email VARCHAR(60) NOT NULL, KEY (tenant),
  FOREIGN KEY (tenant) REFERENCES tenants (tenant)) ENGINE=InnoDB;
INSERT INTO users (tenant, email) SELECT 'acme', CONCAT('a', seq, '@acme.test') FROM seq_1_to_$f;
INSERT INTO users (tenant, email) SELECT 'beta', CONCAT('b', seq, '@beta.test') FROM seq_1_to_$((f - 2));
INSERT INTO users (tenant, email) SELECT 'gamma', CONCAT('g', seq, '@gamma.test') FROM seq_1_to_$((p - 3));"
mariadb -N saas -e "SELECT tenant, COUNT(*), SUM(CRC32(email)) FROM users GROUP BY tenant ORDER BY tenant; SELECT * FROM plans ORDER BY plan; SELECT * FROM tenants ORDER BY tenant" > /var/tmp/.lab_base
''')
BASE4 = "SELECT tenant, COUNT(*), SUM(CRC32(email)) FROM users GROUP BY tenant ORDER BY tenant; SELECT * FROM plans ORDER BY plan; SELECT * FROM tenants ORDER BY tenant"
def ins(t, i):
    return f"INSERT INTO users (tenant, email) VALUES ('{t}', 'chk{i}@x.test');"
b.nt('요금제에 적힌 사용자 수 상한을 DB 가 지키게: 트리거',
     '`saas.plans` 에는 요금제별 사용자 수 상한(`max_users`)이, `saas.tenants` 에는 고객사의 요금제가, `saas.users` 에는 고객사별 사용자가 있습니다. '
     '가입 API 가 여러 개라 한 곳에서 상한 검사를 빠뜨렸고, 무료 요금제 고객사가 상한보다 많은 사용자를 만든 적이 있습니다.\n\n'
     '`users` 에 사용자를 넣을 때, 그 고객사의 사용자 수가 이미 **자기 요금제의 `max_users` 이상이면** DB 가 `SIGNAL SQLSTATE \'45000\'` 으로 거절하게 하세요. '
     '상한은 숫자로 박아 넣지 말고 `plans`·`tenants` 에서 읽어야 합니다(요금제를 바꾸거나 상한을 고치면 바로 따라야 함). 지금 있는 사용자·요금제·고객사 행은 그대로 둡니다.',
     '`BEFORE INSERT ON users FOR EACH ROW` 트리거 안에서 `NEW.tenant` 의 사용자 수와, `tenants` 와 `plans` 를 이어 얻은 `max_users` 를 비교합니다. '
     '`IF ... THEN SIGNAL ...; END IF` 안에 세미콜론이 있으니 `mariadb` 클라이언트에서는 `DELIMITER //` 로 구분자를 잠시 바꿉니다. '
     '`>` 와 `>=` 를 헷갈리면 한 명이 더 들어가거나 마지막 한 자리가 막힙니다.',
     "mariadb saas <<'EOF'\nDELIMITER //\nCREATE TRIGGER users_plan_limit BEFORE INSERT ON users FOR EACH ROW\nBEGIN\n"
     "  IF (SELECT COUNT(*) FROM users WHERE tenant = NEW.tenant) >=\n"
     "     (SELECT p.max_users FROM tenants t JOIN plans p ON p.plan = t.plan WHERE t.tenant = NEW.tenant) THEN\n"
     "    SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'user limit of plan reached';\n  END IF;\nEND//\nDELIMITER ;\nEOF\n"
     "mariadb saas -e \"INSERT INTO users (tenant, email) VALUES ('acme', 'new@acme.test')\" || true   # 상한이라 거절(ERROR 1644)\n\n"
     "# 상한 검사가 여러 API 에 흩어져 있으면 하나는 빠지기 마련이다. 규칙을 DB 한 곳에 두면 어느 경로로 들어와도 같이 막힌다. "
     "동시에 들어오는 가입이 둘 다 통과하지 않게까지 하려면 고객사 행을 잠그는(SELECT ... FOR UPDATE) 등의 처리가 더 필요할 수 있다",
     S4,
     [chk('상한에 닿은 acme 에 사용자를 더 넣으면 SIGNAL 로 거절된다',
          'mariadb saas -e "START TRANSACTION; ' + ins('acme', 1) + ' ROLLBACK" 2>&1 | grep -q "ERROR 1644"'),
      chk('beta 는 남은 두 자리까지 넣을 수 있고 세 번째는 거절된다',
          'mariadb saas -e "START TRANSACTION; ' + ins('beta', 1) + ins('beta', 2) + ' ROLLBACK" && '
          'mariadb saas -e "START TRANSACTION; ' + ins('beta', 1) + ins('beta', 2) + ins('beta', 3) + ' ROLLBACK" 2>&1 | grep -q "ERROR 1644"'),
      chk('상한은 요금제 표를 따른다(acme 를 pro 로 바꾸거나 free 상한을 올리면 넣을 수 있다)',
          'mariadb saas -e "START TRANSACTION; UPDATE tenants SET plan = \'pro\' WHERE tenant = \'acme\'; ' + ins('acme', 1) + ' ROLLBACK" && '
          'mariadb saas -e "START TRANSACTION; UPDATE plans SET max_users = max_users + 1 WHERE plan = \'free\'; ' + ins('acme', 1) + ' ROLLBACK"'),
      chk('있던 사용자·요금제·고객사 행은 그대로다', same(BASE4, '/var/tmp/.lab_base'))])

if __name__ == '__main__':
    preview(b)
