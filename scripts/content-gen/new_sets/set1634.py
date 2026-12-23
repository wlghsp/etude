import sys, os, hashlib; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put, save_ref, same_result, plan_has, plan_none, reads_below, one_select, body_of
# 세트 1634: 튜닝 종합 사례 4 — 상담 화면 쿼리 네 개 (SQL 튜닝 단원 178, 1628 뒤. 실습 비율 보강 두 번째 바퀴). docs/specs/spec_sql_tuning_category.md
# 데이터: sqlt_lab.SHOP (+ 문제 3 은 cust_ext: 고객마다 한 줄). etude-linux-db(MariaDB 10.6.23)에서 잰 값(2026-12-17):
#  1 phone = 01006153063 (숫자) → ALL, Handler 합 50001 / '01006153063' (문자) → ix_phone ref, 1 (결과 1행: 고객 777). 한도 10
#  2 (o.status='E' AND o.created_at>='2026-12-15') OR c.phone='01006034278' → c ALL + o ref, 600162 / UNION 두 갈래 → 247 (결과 80행). 고객 762 는 12월 15일 이후 E 주문이 있어 두 갈래에 겹친다: UNION ALL 은 81행으로 틀린다. 한도 1000
#  3 LEFT JOIN cust_ext e ON e.cust_id = o.cust_id (e 열은 안 씀), e.ix_cust 는 보통 인덱스 → e 를 행마다 읽음, 1077 / UNIQUE 로 바꾸면 e 가 계획에서 빠짐(테이블 제거), 539. 한도 800
#  4 r3 고객 중 9000원 넘는 주문이 있는 고객(EXISTS), customers 에 인덱스 없음 → 세미조인 MATERIALIZED, orders ALL, 552943 / customers (region) 인덱스 → FirstMatch, 20749. 한도 30000

COLS = ("mariadb -N -e \"SELECT GROUP_CONCAT(CONCAT(table_name, '.', index_name, ':', column_name) ORDER BY table_name, index_name, seq_in_index) "
        "FROM information_schema.statistics WHERE table_schema='shop'\"")
IDX_SAVE = f"{COLS} > /var/lib/etude-tune/idx"
IDX_SAME = f"[ \"$({COLS})\" = \"$(cat /var/lib/etude-tune/idx)\" ]"


def unchanged(path, query):
    """파일의 쿼리(주석 줄·끝 세미콜론 제외)가 처음 준 것과 글자까지 같은지."""
    return f"[ \"$(printf '%s' \"{body_of(path)}\" | md5sum | cut -c1-32)\" = {hashlib.md5(query.encode()).hexdigest()} ]"


def paren(cmd):
    """UNION 의 첫 갈래를 괄호로 시작하는 문장도 SELECT 한 문장으로 받는다(첫 낱말 검사만 넓힌다)."""
    old = "'^[[:space:]]*(select|with)[[:space:]]'"
    assert old in cmd
    return cmd.replace(old, "'^[[:space:]]*[(]*[[:space:]]*(select|with)[[:space:]]'")


BASE1 = SHOP + "CREATE INDEX ix_phone ON customers (phone); " + ANALYZED('customers')
BASE2 = SHOP + ("CREATE INDEX ix_phone ON customers (phone); CREATE INDEX ix_cust ON orders (cust_id); "
                "CREATE INDEX ix_status_created ON orders (status, created_at); " + ANALYZED('orders', 'customers'))
BASE3 = SHOP + ("CREATE INDEX ix_status_created ON orders (status, created_at); "
                "CREATE TABLE cust_ext (id INT AUTO_INCREMENT PRIMARY KEY, cust_id INT NOT NULL, tier CHAR(1) NOT NULL, note VARCHAR(20) NOT NULL, KEY ix_cust (cust_id)) ENGINE=InnoDB; "
                "INSERT INTO cust_ext (cust_id, tier, note) SELECT seq, ELT(1 + seq % 3, 'x', 'y', 'z'), CONCAT('n', seq) FROM seq_0_to_49999; "
                + ANALYZED('orders', 'customers', 'cust_ext'))
BASE4 = SHOP + "CREATE INDEX ix_cust ON orders (cust_id); " + ANALYZED('orders', 'customers')
Q1 = "SELECT id, name, phone FROM customers WHERE phone = 01006153063"
Q2 = ("SELECT o.id, o.amount FROM orders o JOIN customers c ON c.id = o.cust_id "
      "WHERE (o.status = 'E' AND o.created_at >= '2026-12-15') OR c.phone = '01006034278' ORDER BY o.id")
Q3 = ("SELECT o.id, o.amount, c.name FROM orders o JOIN customers c ON c.id = o.cust_id LEFT JOIN cust_ext e ON e.cust_id = o.cust_id "
      "WHERE o.status = 'E' AND o.created_at >= '2026-12-01' ORDER BY o.id")
Q4 = ("SELECT c.id, c.name FROM customers c WHERE c.region = 'r3' "
      "AND EXISTS (SELECT 1 FROM orders o WHERE o.cust_id = c.id AND o.amount > 9000) ORDER BY c.id")
HANDLER = "SHOW SESSION STATUS LIKE 'Handler_read%';"
EXT_ONE = ("[ \"$(mariadb -N shop -e 'SELECT CONCAT(COUNT(*), \":\", COUNT(DISTINCT cust_id), \":\", SUM(cust_id)) FROM cust_ext')\" = '50000:50000:1249975000' ]")

b = SetBuilder(1634, '튜닝 종합 사례 4: 상담 화면 쿼리 네 개 — 숫자로 비교한 전화번호, 두 표에 걸친 OR, 쓰지 않는 외부 조인, 세미조인 방식',
               '고객 상담 화면이 느리다는 신고를 받고 쿼리 네 개를 차례로 고칩니다. 문자 열을 숫자와 비교해 인덱스를 못 쓰는 조회, 두 표의 조건을 OR 로 묶어 조인 전체를 훑는 조회, '
               '쓰지도 않는 표를 외부 조인해 행마다 읽는 조회, EXISTS 가 주문 50만 건을 통째로 읽어 구체화하는 조회입니다. 앞 단원에서 배운 것을 실행계획부터 읽어 골라 씁니다.',
               'linux-db', 'SQL 튜닝', 178, 40, '🎧',
               [{"title": "타입 변환과 비교", "url": "https://mariadb.com/kb/en/type-conversion/"},
                {"title": "테이블 제거 (Table Elimination)", "url": "https://mariadb.com/kb/en/table-elimination/"},
                {"title": "Semi-join 구체화 전략", "url": "https://mariadb.com/kb/en/semi-join-materialization-strategy/"}], 1634)
b.use_case = '한 화면의 여러 쿼리가 저마다 다른 이유로 느릴 때, 실행계획을 보고 원인별로 고칠 때'

b.nt('숫자로 비교한 전화번호',
     '`shop.customers.phone` 은 `VARCHAR(20)` 이고 인덱스 `ix_phone` 이 있습니다. 상담원이 전화번호로 고객을 찾는 `~/tune/q1.sql` 입니다.\n\n'
     f'```sql\n{Q1};\n```\n\n'
     '`~/tune/q1.sql` 을 **같은 결과**를 내면서 `ix_phone` 으로 찾고(type `ref`), 실제로 읽는 행(Handler_read 합)이 **10 미만**이 되게 고치세요. 표와 인덱스는 바꾸지 않습니다.',
     '전화번호를 따옴표 없이 적으면 숫자입니다. 문자 열과 숫자를 비교하면 행마다 phone 을 숫자로 바꿔 비교해야 합니다. 앞의 0 은 숫자로 바꾸면 사라집니다.',
     f"cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q1.sql)\"   # ALL, possible_keys 에 ix_phone 도 없음\n"
     "cat > q1.sql <<'EOF'\nSELECT id, name, phone FROM customers WHERE phone = '01006153063';\nEOF\n"
     f"mariadb shop -e \"EXPLAIN $(cat q1.sql)\"   # ref ix_phone\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q1.sql) {HANDLER}\"   # 1",
     SETUP(BASE1, save_ref('q1', Q1) + '; ' + IDX_SAVE) + '; ' + put('/root/tune/q1.sql', Q1 + ';\n'),
     [chk('q1.sql 이 SELECT 한 문장이다', one_select('/root/tune/q1.sql')),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q1.sql', 'q1')),
      chk('인덱스를 바꾸지 않았다', IDX_SAME),
      chk('customers 를 ix_phone 으로 ref 로 찾는다', plan_has('/root/tune/q1.sql', '$3=="customers" && $4=="ref" && $6=="ix_phone"')),
      chk('실제로 읽은 행이 10 미만이다', reads_below('/root/tune/q1.sql', 10))])

b.nt('두 표에 걸친 OR',
     f'상담 화면의 "확인할 주문" 목록은 최근 E 상태 주문과, 전화번호로 찾은 고객의 주문을 함께 보여 줍니다.\n\n```sql\n{Q2};\n```\n\n'
     '`orders` 에는 `ix_status_created (status, created_at)`·`ix_cust`, `customers` 에는 `ix_phone` 이 있는데도 실제로 읽는 행은 60만이 넘습니다.\n\n'
     '`~/tune/q2.sql` 을 **같은 결과**를 내면서 실제로 읽는 행이 **1천 미만**이 되게 고치세요. 인덱스는 바꾸지 않습니다.',
     'WHERE 의 OR 한쪽은 orders 의 열, 다른 쪽은 customers 의 열입니다. 한 표만 읽어서는 어느 행이 결과에 들어갈지 알 수 없으니 조인 결과 전체를 만들고 걸러야 합니다. '
     '두 조건을 각각 자기 인덱스로 찾는 쿼리 둘로 나눈 뒤 합쳐 보세요. 두 쪽에 모두 해당하는 주문이 두 번 나오지 않아야 합니다.',
     f"cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q2.sql)\"   # c ALL → o ref: 고객 5만 명 × 주문\n"
     "cat > q2.sql <<'EOF'\nSELECT o.id, o.amount FROM orders o WHERE o.status = 'E' AND o.created_at >= '2026-12-15'\nUNION\n"
     "SELECT o.id, o.amount FROM orders o JOIN customers c ON c.id = o.cust_id WHERE c.phone = '01006034278'\nORDER BY id;\nEOF\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q2.sql) {HANDLER}\"   # 수백\n"
     "# UNION(중복 제거)을 쓴 까닭: 이 고객의 E 주문 하나가 12월 15일 이후라 두 갈래에 모두 나온다. UNION ALL 이면 그 주문이 두 번 나온다",
     SETUP(BASE2, save_ref('q2', Q2) + '; ' + IDX_SAVE) + '; ' + put('/root/tune/q2.sql', Q2 + ';\n'),
     [chk('q2.sql 이 SELECT 한 문장이다', paren(one_select('/root/tune/q2.sql'))),
      chk('결과가 원래 쿼리와 같다', paren(same_result('/root/tune/q2.sql', 'q2'))),
      chk('인덱스를 바꾸지 않았다', IDX_SAME),
      chk('실제로 읽은 행이 1천 미만이다', paren(reads_below('/root/tune/q2.sql', 1000)))])

b.nt('쓰지 않는 외부 조인',
     f'ORM 이 만든 주문 목록 쿼리에는 고객 확장 정보 `cust_ext` 를 붙이는 LEFT JOIN 이 늘 따라옵니다. 이 화면은 cust_ext 의 열을 하나도 쓰지 않습니다.\n\n```sql\n{Q3};\n```\n\n'
     '`cust_ext` 는 고객마다 한 줄이지만, `cust_id` 에는 보통 인덱스 `ix_cust` 만 있습니다. 쿼리는 ORM 이 만들어 고칠 수 없습니다.\n\n'
     '**쿼리는 그대로 두고** cust_ext 의 인덱스를 바꿔서, 실행계획에서 cust_ext 가 **아예 빠지고** 실제로 읽는 행이 **800 미만**이 되게 하세요. 데이터는 바꾸지 않습니다.',
     'LEFT JOIN 은 왼쪽 행을 하나도 버리지 않습니다. 오른쪽 열을 안 쓰면서, 오른쪽에서 맞는 행이 많아야 하나라는 것까지 보장되면 결과는 조인하지 않은 것과 같습니다. 옵티마이저가 그 보장을 어디서 알 수 있을까요?',
     f"cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q3.sql)\"   # e ref ix_cust 줄이 있다\n"
     "mariadb shop -e \"ALTER TABLE cust_ext DROP INDEX ix_cust, ADD UNIQUE KEY ux_cust (cust_id)\"\n"
     f"mariadb shop -e \"EXPLAIN $(cat q3.sql)\"   # e 줄이 없다: 테이블 제거\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q3.sql) {HANDLER}\"   # 5백여",
     SETUP(BASE3, save_ref('q3', Q3)) + '; ' + put('/root/tune/q3.sql', Q3 + ';\n'),
     [chk('q3.sql 의 쿼리를 바꾸지 않았다', unchanged('/root/tune/q3.sql', Q3)),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q3.sql', 'q3')),
      chk('cust_ext 는 고객마다 한 줄 그대로다', EXT_ONE),
      chk('실행계획에 cust_ext 가 없다', plan_none('/root/tune/q3.sql', '$3=="e"')),
      chk('실제로 읽은 행이 800 미만이다', reads_below('/root/tune/q3.sql', 800))])

b.nt('EXISTS 가 주문 전체를 구체화한다',
     f'"이 지역에 큰 주문을 한 고객" 을 찾는 `~/tune/q4.sql` 입니다.\n\n```sql\n{Q4};\n```\n\n'
     '`orders` 에는 `ix_cust` 가 있는데도, EXPLAIN 을 보면 서브쿼리가 `MATERIALIZED` 로 주문 50만 건을 통째로 읽어 임시 표를 만듭니다.\n\n'
     '**쿼리는 그대로 두고** 인덱스를 만들어, 고객마다 주문을 찾아가다 첫 행에서 멈추게(Extra 의 `FirstMatch`) 하고 실제로 읽는 행이 **3만 미만**이 되게 하세요.',
     '세미조인은 여러 방식 가운데 하나를 고릅니다. 바깥 고객을 5만 명 다 훑어야 한다면, 고객마다 주문을 찾아가는 것보다 조건에 맞는 주문의 고객 번호를 한 번에 모아 두는 쪽이 싸다고 봅니다. 바깥 고객 수를 줄이면 판단이 바뀝니다.',
     f"cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q4.sql)\"   # c 5만 행, <subquery2>, MATERIALIZED o ALL\n"
     "mariadb shop -e \"CREATE INDEX ix_region ON customers (region)\"\n"
     f"mariadb shop -e \"EXPLAIN $(cat q4.sql)\"   # c ref ix_region 3천 명 남짓, o ref ix_cust FirstMatch(c)\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q4.sql) {HANDLER}\"   # 2만여",
     SETUP(BASE4, save_ref('q4', Q4)) + '; ' + put('/root/tune/q4.sql', Q4 + ';\n'),
     [chk('q4.sql 의 쿼리를 바꾸지 않았다', unchanged('/root/tune/q4.sql', Q4)),
      chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q4.sql', 'q4')),
      chk('orders 를 고객마다 찾아 첫 행에서 멈춘다(FirstMatch)', plan_has('/root/tune/q4.sql', '$3=="o" && $10 ~ /FirstMatch/')),
      chk('실제로 읽은 행이 3만 미만이다', reads_below('/root/tune/q4.sql', 30000))])

b.choice('숫자 비교는 왜 인덱스를 막나',
         '문제 1 에서 `phone = 01006153063` 은 인덱스를 못 썼고 `phone = \'01006153063\'` 은 썼습니다. 반대로 INT 열 `id = \'777\'` 은 인덱스를 씁니다. 이 차이를 바르게 설명한 것은?',
         '비교할 때 어느 쪽 값이 바뀌는지 보세요. 열의 값이 바뀌어야 하면 정렬된 인덱스를 그대로 쓸 수 없습니다.',
         ['문자 열을 숫자와 비교하면 열 쪽을 행마다 숫자로 바꿔야 하고, 숫자 열과 문자 상수는 상수만 바꾸면 된다',
          '따옴표가 없으면 옵티마이저가 상수를 열 이름으로 읽어, 비교할 대상을 찾지 못하고 표 전체를 훑는다',
          'VARCHAR 열의 인덱스는 문자 상수만 받도록 만들어져 있고, INT 열의 인덱스는 어떤 타입이든 받는다',
          '숫자 상수는 11자리라 INT 범위를 넘어서, 비교할 때 큰 수를 다루는 느린 경로로 넘어간다'],
         0,
         '문자 열과 숫자를 비교하면 MariaDB 는 둘 다 숫자로 바꿔 비교합니다. 그러면 \'01006153063\', \'1006153063\', \' 1006153063\' 이 모두 같은 값이 되어, 문자 순서로 정렬된 인덱스에서 한 구간으로 찾을 수 없습니다. 그래서 행마다 phone 을 숫자로 바꿔 봐야 합니다. '
         '반대로 INT 열에 문자 상수 \'777\' 을 비교하면 상수 하나만 숫자로 바꾸면 되니 인덱스를 그대로 씁니다. 화면·ORM 에서 숫자처럼 생긴 문자열(전화번호·우편번호·주문 번호)을 숫자 타입으로 넘기지 않게 하는 것이 근본 해결입니다. '
         'Oracle 에서도 문자 열 쪽에 TO_NUMBER 가 씌워져 같은 일이 생깁니다.')

b.fill('외부 조인을 빼려면',
       '`LEFT JOIN cust_ext e ON e.cust_id = o.cust_id` 에서 e 의 열을 하나도 쓰지 않을 때, 옵티마이저가 이 조인을 계획에서 빼려면 e.cust_id 에 무엇이 있어야 할까요?',
       '오른쪽에서 맞는 행이 많아야 하나라는 보장이 필요합니다.',
       'ALTER TABLE cust_ext ADD {0} KEY ux_cust (cust_id)',
       ['UNIQUE', 'FOREIGN', 'FULLTEXT', 'SPATIAL'], [0],
       'LEFT JOIN 은 왼쪽 행을 모두 남기고, 오른쪽에 맞는 행이 둘 이상이면 왼쪽 행이 여러 번 나옵니다. 오른쪽 열을 쓰지 않더라도 그 "여러 번" 때문에 조인을 뺄 수 없습니다. '
       'cust_id 에 UNIQUE(또는 PK)가 있으면 맞는 행이 많아야 하나이므로, 조인하든 안 하든 결과가 같다는 것을 옵티마이저가 알고 그 표를 계획에서 뺍니다(테이블 제거). '
       '외래 키는 반대 방향(왼쪽 값이 오른쪽에 있는지)을 보장할 뿐 중복을 막지 않습니다. Oracle 에도 같은 이름의 최적화(join elimination)가 있고, 마찬가지로 유일 키나 PK 제약에 기댑니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q1.sql)"   # ALL, possible_keys 에 ix_phone 도 없음

# 번호를 따옴표로 감싸 문자끼리 비교한다
```edit /root/tune/q1.sql
-SELECT id, name, phone FROM customers WHERE phone = 01006153063;
+SELECT id, name, phone FROM customers WHERE phone = '01006153063';
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q1.sql)"   # ref ix_phone
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q1.sql) SHOW SESSION STATUS LIKE 'Handler_read%';"   # 1''',
    2: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q2.sql)"   # c ALL → o ref: 고객 5만 명 × 주문

# OR 의 두 조건을 SELECT 둘로 나누고 UNION 으로 합친다
```edit /root/tune/q2.sql
-SELECT o.id, o.amount FROM orders o JOIN customers c ON c.id = o.cust_id WHERE (o.status = 'E' AND o.created_at >= '2026-12-15') OR c.phone = '01006034278' ORDER BY o.id;
+SELECT o.id, o.amount FROM orders o WHERE o.status = 'E' AND o.created_at >= '2026-12-15'
+UNION
+SELECT o.id, o.amount FROM orders o JOIN customers c ON c.id = o.cust_id WHERE c.phone = '01006034278'
+ORDER BY id;
```

mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q2.sql) SHOW SESSION STATUS LIKE 'Handler_read%';"   # 수백

# UNION(중복 제거)을 쓴 까닭: 이 고객의 E 주문 하나가 12월 15일 이후라 두 갈래에 모두 나온다. UNION ALL 이면 그 주문이 두 번 나온다''',
})

if __name__ == '__main__':
    preview(b)
