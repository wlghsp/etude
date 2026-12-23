import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put, save_ref, same_result, plan_has, reads_below, one_select, shq, REF
# 세트 1609: 조인 튜닝 실습 (SQL 튜닝 단원 173, 1608 뒤). docs/specs/spec_sql_tuning_category.md
# etude-linux-db(MariaDB 10.6.23), sqlt_lab.SHOP + upload(3000행, 모두 customers 에 있는 번호)에서 잰 값(2026-12-17):
#  1 upload u JOIN customers c ON c.phone = u.phone ORDER BY c.id: 인덱스 없음 → BNL, 약 8초(채점 시간 한도 5초를 넘김)
#    upload.phone 인덱스 → c ALL 5만 먼저, Handler 합 103001 / customers.phone 인덱스 → u 먼저, c ref, 9001
#  2 같은 쿼리를 SET STATEMENT join_cache_level=4 FOR → c hash_ALL BNLH, 0.1초 안쪽. Handler 합은 BNL 과 비슷해서(5만대) 계획(BNLH)과 결과로 채점한다
#  3 STRAIGHT_JOIN 으로 orders → customers 순서가 묶인 쿼리: Handler 합 1011774 / 힌트를 빼면 c(ix_region_grade 981행) → o(ix_cust) 11773, 결과 같음(981행)
# 시간이 아니라 Handler 합·계획·결과로 채점한다. 1 의 무행동은 시간 한도(5초)에 걸려 결과 대조에서 실패한다.

Q = "SELECT c.id, c.name FROM upload u JOIN customers c ON c.phone = u.phone ORDER BY c.id"
Q3 = ("SELECT STRAIGHT_JOIN c.id, SUM(o.amount) AS total FROM orders o JOIN customers c ON c.id = o.cust_id "
      "WHERE c.region = 'r1' AND c.grade = 'G' GROUP BY c.id ORDER BY c.id")
UPLOAD = ("CREATE TABLE upload (phone VARCHAR(20) NOT NULL) ENGINE=InnoDB; "
          "INSERT INTO upload SELECT CONCAT('010', LPAD((((seq * 13) % 50000) * 7919) % 100000000, 8, '0')) FROM seq_1_to_3000; ")
# 기준 결과는 빠른 해시 조인으로 만든다(같은 결과, ORDER BY 로 순서 고정)
REF_Q = f"SET STATEMENT join_cache_level=4 FOR {Q}"
# 인덱스 수(이 문제에서 만들 수 없는 경우를 확인)
def idx_count(tables):
    t = ", ".join(f"'{x}'" for x in tables)
    return f"mariadb -N shop -e \"SELECT COUNT(DISTINCT TABLE_NAME, INDEX_NAME) FROM information_schema.STATISTICS WHERE TABLE_SCHEMA='shop' AND TABLE_NAME IN ({t})\""

# 2번: 파일이 "SET STATEMENT join_cache_level=N FOR SELECT ..." 한 문장인지 보고, N 과 SELECT 부분을 나눈다.
HJ = '/root/tune/q2.sql'
HJ_BODY = f"body=\"$(grep -v '^[[:space:]]*--' {HJ} | tr '\\n' ' ' | sed 's/[[:space:]]*;[[:space:]]*$//')\""
HJ_PARSE = (f"[ -s {HJ} ] && {HJ_BODY} && case \"$body\" in *';'*) exit 1;; esac && "
            "lv=\"$(printf '%s' \"$body\" | sed -nE 's/^[[:space:]]*[Ss][Ee][Tt][[:space:]]+[Ss][Tt][Aa][Tt][Ee][Mm][Ee][Nn][Tt][[:space:]]+join_cache_level[[:space:]]*=[[:space:]]*([0-9]+)[[:space:]]+[Ff][Oo][Rr][[:space:]]+([Ss][Ee][Ll][Ee][Cc][Tt][[:space:]].*)$/\\1/p')\" && "
            "sel=\"$(printf '%s' \"$body\" | sed -nE 's/^[[:space:]]*[Ss][Ee][Tt][[:space:]]+[Ss][Tt][Aa][Tt][Ee][Mm][Ee][Nn][Tt][[:space:]]+join_cache_level[[:space:]]*=[[:space:]]*([0-9]+)[[:space:]]+[Ff][Oo][Rr][[:space:]]+([Ss][Ee][Ll][Ee][Cc][Tt][[:space:]].*)$/\\2/p')\" && "
            "[ -n \"$lv\" ] && [ -n \"$sel\" ]")

b = SetBuilder(1609, '조인 튜닝 실습: 안쪽 표의 조인 열 인덱스, 인덱스 없이 해시 조인, 잘못 묶인 조인 순서',
               '같은 조인이라도 어느 표에 인덱스를 두느냐, 어떤 조인 방식을 쓰느냐, 어느 표부터 읽느냐에 따라 읽는 양이 수십 배 달라집니다. '
               '전화번호 목록(3000건)과 고객 표(5만 건)의 조인을 인덱스로 한 번, 인덱스를 만들 수 없는 상황에서 해시 조인으로 한 번 고치고, STRAIGHT_JOIN 으로 순서가 잘못 묶인 집계 쿼리를 바로잡습니다.',
               'linux-db', 'SQL 튜닝', 173, 20, '🧩',
               [{"title": "블록 기반 조인 알고리즘", "url": "https://mariadb.com/kb/en/block-based-join-algorithms/"},
                {"title": "SET STATEMENT", "url": "https://mariadb.com/kb/en/set-statement/"},
                {"title": "JOIN 문법(STRAIGHT_JOIN)", "url": "https://mariadb.com/kb/en/join-syntax/"}], 1609)
b.use_case = '목록 대조·집계 조인이 느릴 때 인덱스 위치, 조인 방식, 조인 순서 가운데 무엇이 문제인지 찾아 고칠 때'

b.nt('전화번호 목록 대조: 인덱스는 어느 표에',
     f'마케팅팀이 올린 전화번호 3000건(`shop.upload`)을 고객 표(`shop.customers`, 5만 행)와 대조합니다. 쿼리는 `~/tune/q1.sql` 에 있고 지금은 몇 초씩 걸립니다.\n\n```sql\n{Q};\n```\n\n'
     '**인덱스 하나**를 만들어 이 쿼리가 실제로 읽는 행(Handler_read 합)을 **2만 미만**으로 줄이세요. 쿼리는 바꾸지 않아도 됩니다(바꾼다면 결과가 같아야 합니다).',
     'EXPLAIN 에서 두 표 가운데 어느 쪽이 `ALL` 이고 Extra 에 무엇이 나오는지 보세요. NL 조인에서 인덱스가 필요한 쪽은 "행마다 찾으러 가는" 안쪽 표입니다. 반대쪽에 만들면 옵티마이저가 순서를 뒤집어 큰 표를 먼저 다 읽습니다.',
     "cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q1.sql)\"    # c ALL + Using join buffer (flat, BNL join): 3000 × 5만 비교\n"
     "mariadb shop -e \"CREATE INDEX ix_phone ON customers (phone)\"\n"
     "mariadb shop -e \"EXPLAIN $(cat q1.sql)\"    # u ALL 3000 → c ref ix_phone (행마다 인덱스로 찾음)\n"
     "mariadb shop -e \"FLUSH STATUS; $(cat q1.sql) SHOW SESSION STATUS LIKE 'Handler_read%';\" | tail -8   # 합 약 9000\n"
     "# upload.phone 에 만들면: 옵티마이저가 c 5만 행을 먼저 읽고 u 를 인덱스로 찾아 합 약 10만이 된다",
     SETUP(SHOP + UPLOAD + ANALYZED('orders', 'customers', 'upload'), save_ref('q1', REF_Q)) + '; ' + put('/root/tune/q1.sql', Q + ';\n'),
     [chk('q1.sql 이 SELECT 한 문장이다', one_select('/root/tune/q1.sql')),
      chk('결과가 원래 쿼리와 같다(5초 안에)', same_result('/root/tune/q1.sql', 'q1')),
      chk('customers 를 인덱스로 찾는다(ref)', plan_has('/root/tune/q1.sql', '$3=="c" && $4=="ref"')),
      chk('실제로 읽은 행이 2만 미만이다', reads_below('/root/tune/q1.sql', 20000))])

b.nt('인덱스를 만들 수 없을 때: 해시 조인',
     f'같은 대조를 한 번만 돌리는 리포트로 뽑아야 합니다. 운영 표라서 **인덱스를 새로 만들 수 없고**, 서버 설정도 바꾸지 않습니다.\n\n```sql\n{Q};\n```\n\n'
     '`~/tune/q2.sql` 에 **이 문장 하나에만** 해시 조인을 허락하는 형태로 쿼리를 쓰세요. 형식은 `SET STATEMENT join_cache_level=숫자 FOR SELECT ...;` 한 문장입니다. '
     '계획에 `BNLH` 가 나오고, 결과가 같고, 5초 안에 끝나야 합니다.',
     'MariaDB 10.6 은 join_cache_level 이 기본 2 라서 해시 조인을 쓰지 않습니다. 몇 이상이어야 BNLH 가 나오는지는 조인 방식 퀴즈에서 봤습니다. EXPLAIN 은 `SET STATEMENT ... FOR EXPLAIN SELECT ...` 로 볼 수 있습니다.',
     "cd ~/tune\ncat > q2.sql <<'EOF'\nSET STATEMENT join_cache_level=4 FOR\n" + Q + ";\nEOF\n"
     "mariadb shop -e \"SET STATEMENT join_cache_level=4 FOR EXPLAIN " + Q + "\"   # c hash_ALL, (flat, BNLH join)\n"
     "mariadb shop < q2.sql > /dev/null    # 0.1초 안팎에 끝난다. 기본(BNL)은 몇 초\n"
     "# 읽는 행 수는 BNL 과 비슷하다. 줄어드는 것은 비교 횟수(3000 × 5만 → 해시 찾기 5만 번)",
     SETUP(SHOP + UPLOAD + ANALYZED('orders', 'customers', 'upload'), save_ref('q2', REF_Q)),
     [chk('customers·upload 에 인덱스를 더 만들지 않았다', f"[ \"$({idx_count(['customers', 'upload'])})\" = 1 ]"),
      chk('q2.sql 이 SET STATEMENT join_cache_level=N FOR SELECT 한 문장이다', HJ_PARSE),
      chk('계획이 해시 조인(BNLH)이다',
          HJ_PARSE + " && printf 'SET STATEMENT join_cache_level=%s FOR EXPLAIN %s' \"$lv\" \"$sel\" | mariadb -N shop 2>/dev/null | grep -q 'BNLH'"),
      chk('결과가 같다(5초 안에)',
          HJ_PARSE + " && printf 'START TRANSACTION READ ONLY; SET STATEMENT max_statement_time=5, join_cache_level=%s FOR %s; ROLLBACK;' \"$lv\" \"$sel\" "
          f"| mariadb -N --default-character-set=utf8mb4 shop 2>/dev/null | md5sum | cmp -s - {REF}/q2"),
      chk('서버 전체 join_cache_level 은 그대로(2)다', "[ \"$(mariadb -N -e 'SELECT @@GLOBAL.join_cache_level')\" = 2 ]")])

b.nt('STRAIGHT_JOIN 으로 묶인 순서 풀기',
     f'예전에 누군가 넣어 둔 힌트 때문에 지역·등급별 고객 주문 합계가 느립니다. 쿼리는 `~/tune/q3.sql` 에 있습니다.\n\n```sql\n{Q3};\n```\n\n'
     '인덱스는 이미 `customers (region, grade)` 와 `orders (cust_id)` 에 있습니다. **인덱스를 더 만들지 말고** 쿼리만 고쳐서 실제로 읽는 행을 **5만 미만**으로 줄이세요. 결과는 같아야 합니다.',
     'EXPLAIN 의 첫 줄이 드라이빙 표입니다. 50만 행 orders 를 먼저 다 읽고 있는지, 조건으로 981행까지 줄어드는 customers 를 먼저 읽는지 보세요. STRAIGHT_JOIN 은 FROM 에 쓴 순서대로 조인하게 묶습니다.',
     "cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q3.sql)\"   # o ALL 50만 → c eq_ref: 50만 번 찾음\n"
     "cat > q3.sql <<'EOF'\nSELECT c.id, SUM(o.amount) AS total FROM orders o JOIN customers c ON c.id = o.cust_id\nWHERE c.region = 'r1' AND c.grade = 'G' GROUP BY c.id ORDER BY c.id;\nEOF\n"
     "mariadb shop -e \"EXPLAIN $(cat q3.sql)\"   # c ref ix_region_grade 981 → o ref ix_cust\n"
     "# 순서를 계속 고정하고 싶다면 FROM customers c STRAIGHT_JOIN orders o 처럼 작은 쪽을 앞에 쓴다(Oracle 의 LEADING(c))",
     SETUP(SHOP + "CREATE INDEX ix_cust ON orders (cust_id); CREATE INDEX ix_region_grade ON customers (region, grade); " + ANALYZED('orders', 'customers'),
           save_ref('q3', Q3)) + '; ' + put('/root/tune/q3.sql', Q3 + ';\n'),
     [chk('q3.sql 이 SELECT 한 문장이다', one_select('/root/tune/q3.sql')),
      chk('인덱스를 더 만들지 않았다', f"[ \"$({idx_count(['customers', 'orders'])})\" = 4 ]"),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q3.sql', 'q3')),
      chk('customers 를 먼저 읽는다', one_select('/root/tune/q3.sql') + " && printf 'EXPLAIN %s' \"$(grep -v '^[[:space:]]*--' /root/tune/q3.sql | tr '\\n' ' ' | sed 's/[[:space:]]*;[[:space:]]*$//')\" | mariadb -N shop 2>/dev/null | head -1 | awk -F'\\t' '$3==\"c\" {f=1} END {exit !f}'"),
      chk('실제로 읽은 행이 5만 미만이다', reads_below('/root/tune/q3.sql', 50000))])

b.choice('인덱스를 반대쪽에 만들었더니',
         '문제 1 에서 `customers.phone` 대신 `upload.phone` 에 인덱스를 만들면 계획은 `c ALL 50000` → `u ref ix_up` 이 되고 Handler 합은 103001 이었습니다(customers.phone 에 만들면 9001). 왜 이렇게 되었나요?',
         'NL 조인에서 인덱스는 안쪽 표를 찾는 데 쓰입니다. upload 에 인덱스가 생기면 upload 를 안쪽에 두는 순서만 NL 이 가능합니다.',
         ['upload 인덱스는 VARCHAR 라서 조인에 쓸 수 없고, 옵티마이저가 두 표를 모두 다 읽었다',
          'upload 를 안쪽으로 해야 인덱스를 쓰므로 c 5만 행이 드라이빙이 되어 행마다 찾았다',
          '인덱스가 생긴 표는 반드시 드라이빙 표가 되어 upload 3000행을 5만 번씩 반복해 읽었다',
          'upload 에 인덱스를 만들면 통계가 갱신되며 customers 의 행 수 추정이 10배로 늘었다'],
         1,
         'upload.phone 인덱스는 "c 의 행 하나에 맞는 upload 행을 찾는" 데만 쓸 수 있으므로 c 가 드라이빙 표가 됩니다. 그러면 c 5만 행을 모두 읽고 행마다 upload 인덱스를 찾아(5만 번) 합이 약 10만이 됩니다. '
         'customers.phone 에 만들면 작은 upload(3000)를 드라이빙으로 두고 3000 번만 찾습니다. 조인 열 인덱스는 **안쪽에 둘 큰 표**에 만들어야 하고, 어느 표가 안쪽이 될지는 걸러진 뒤 행 수가 작은 쪽을 드라이빙으로 잡아 정합니다.')

b.fill('해시 조인을 문장 하나에만',
       '서버 설정을 바꾸지 않고 리포트 쿼리 하나에만 해시 조인을 허락합니다. 빈칸을 채우세요.',
       '문장 하나에만 변수 값을 바꾸는 MariaDB 구문과, 해시 조인을 허락하는 변수입니다.',
       "{0} join_cache_level=4 FOR\nSELECT c.id, c.name FROM upload u JOIN customers c ON c.phone = u.phone;\n-- EXPLAIN 의 Extra: Using join buffer (flat, {1} join)",
       ['SET STATEMENT', 'SET SESSION', 'SET GLOBAL', 'BNLH', 'BNL', 'BKA'], [0, 3],
       '`SET STATEMENT 변수=값 FOR 문장` 은 그 문장이 실행되는 동안만 값을 바꿉니다. `SET SESSION` 은 접속이 끝날 때까지 남아 같은 접속의 다른 쿼리 계획도 바꾸고, `SET GLOBAL` 은 서버 전체를 바꿉니다. '
       'join_cache_level 3~4 에서 동등 조인에 인덱스가 없으면 `BNLH`(해시) 가 나옵니다. 5 이상은 BKA(인덱스로 안쪽 표를 찾을 때 키를 모아 정렬해 읽는 방식)까지 허락합니다. Oracle 에서는 `/*+ USE_HASH(c) */` 힌트가 같은 역할입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    2: '''# 문장 앞에 SET STATEMENT 를 붙이면 이 문장에서만 해시 조인을 쓸 수 있다. 값이 3 이상이면 해시 조인을 쓸 수 있고, 여기서는 4 로 둔다
```edit /root/tune/q2.sql
+SET STATEMENT join_cache_level=4 FOR
+SELECT c.id, c.name FROM upload u JOIN customers c ON c.phone = u.phone ORDER BY c.id;
```

mariadb shop -e "SET STATEMENT join_cache_level=4 FOR EXPLAIN SELECT c.id, c.name FROM upload u JOIN customers c ON c.phone = u.phone ORDER BY c.id"   # c hash_ALL, (flat, BNLH join)
mariadb shop < ~/tune/q2.sql > /dev/null    # 0.1초 안팎에 끝난다. 기본(BNL)은 몇 초

# 읽는 행 수는 BNL 과 비슷하다. 줄어드는 것은 비교 횟수(3000 × 5만 → 해시 찾기 5만 번)''',
    3: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q3.sql)"   # o ALL 50만 → c eq_ref: 50만 번 찾음

# STRAIGHT_JOIN 을 지운다. 그러면 옵티마이저가 작은 쪽(고객)부터 읽는다
```edit /root/tune/q3.sql
-SELECT STRAIGHT_JOIN c.id, SUM(o.amount) AS total FROM orders o JOIN customers c ON c.id = o.cust_id WHERE c.region = 'r1' AND c.grade = 'G' GROUP BY c.id ORDER BY c.id;
+SELECT c.id, SUM(o.amount) AS total FROM orders o JOIN customers c ON c.id = o.cust_id
+WHERE c.region = 'r1' AND c.grade = 'G' GROUP BY c.id ORDER BY c.id;
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q3.sql)"   # c ref ix_region_grade 981 → o ref ix_cust

# 순서를 계속 고정하고 싶다면 FROM customers c STRAIGHT_JOIN orders o 처럼 작은 쪽을 앞에 쓴다(Oracle 의 LEADING(c))''',
})

if __name__ == '__main__':
    preview(b)
