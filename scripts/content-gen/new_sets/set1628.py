import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put, save_ref, same_result, reads_below, one_select
# 세트 1628: 튜닝 종합 사례 3 (SQL 튜닝 단원 178, 1619 뒤. 실습 비율 보강). docs/specs/spec_sql_tuning_category.md
# 데이터: sqlt_lab.SHOP + orders ix_cust·ix_amount, customers ix_name·ix_phone. etude-linux-db(MariaDB 10.6.23)에서 잰 값(2026-12-17):
#  1 IFNULL(cust_id, 0) = 777 → Handler 합 500013 / cust_id = 777 → 11 (cust_id 는 NOT NULL). 한도 100
#  2 amount * 1.1 > 10950 → 500001 / amount > 10950 / 1.1 → 903 (결과 같음). 한도 2000
#  3 LOWER(name) = 'c12345' → 50012 / name = 'C12345' → 2 (utf8mb4_general_ci 는 대소문자를 가리지 않는다). 한도 100
#  4 SUBSTRING(phone, 1, 7) = '0101234' → 50001 / phone LIKE '0101234%' → 7 (6행). 한도 100
# 앞 단원(172 의 가공한 열)을 종합 사례로 되풀이한다: 문제마다 무엇이 인덱스를 막는지는 학습자가 찾는다.

BASE = (SHOP + "CREATE INDEX ix_cust ON orders (cust_id); CREATE INDEX ix_amount ON orders (amount); "
        "CREATE INDEX ix_name ON customers (name); CREATE INDEX ix_phone ON customers (phone); " + ANALYZED('orders', 'customers'))
IDX_SAME = ("[ \"$(mariadb -N -e \"SELECT GROUP_CONCAT(CONCAT(table_name, '.', index_name, ':', column_name) ORDER BY table_name, index_name, seq_in_index) "
            "FROM information_schema.statistics WHERE table_schema='shop'\")\" = "
            "'customers.ix_name:name,customers.ix_phone:phone,customers.PRIMARY:id,orders.ix_amount:amount,orders.ix_cust:cust_id,orders.PRIMARY:id' ]")
QS = [
    ("고객 주문 목록 API", "SELECT id, amount FROM orders WHERE IFNULL(cust_id, 0) = 777 ORDER BY id", 100,
     "SELECT id, amount FROM orders WHERE cust_id = 777 ORDER BY id",
     '# cust_id 는 NOT NULL 이라 IFNULL 은 아무 일도 하지 않으면서 인덱스만 막는다. ORM 의 "NULL 안전" 옵션이 자주 만든다'),
    ("큰 주문 개수 API", "SELECT COUNT(*) FROM orders WHERE amount * 1.1 > 10950", 2000,
     "SELECT COUNT(*) FROM orders WHERE amount > 10950 / 1.1",
     "# 열에 계산을 걸지 말고 상수 쪽으로 옮긴다(부가세 포함 금액 비교). 정수 반올림 경계는 결과 비교로 확인"),
    ("이름으로 고객 찾기 API", "SELECT id, phone FROM customers WHERE LOWER(name) = 'c12345'", 100,
     "SELECT id, phone FROM customers WHERE name = 'c12345'",
     "# 열의 정렬 규칙(utf8mb4_general_ci)이 대소문자를 가리지 않으므로 LOWER 없이 비교해도 결과가 같다"),
    ("전화번호 앞자리 검색 API", "SELECT id, name FROM customers WHERE SUBSTRING(phone, 1, 7) = '0101234' ORDER BY id", 100,
     "SELECT id, name FROM customers WHERE phone LIKE '0101234%' ORDER BY id",
     "# 앞부분 일치는 LIKE '값%' 로 쓰면 인덱스 범위가 된다. 패턴에 _ 나 % 가 들어 있으면 이스케이프한다"),
]

b = SetBuilder(1628, '튜닝 종합 사례 3: ORM 이 만든 쿼리 네 개, 인덱스를 막는 표현 찾아 풀기',
               '쇼핑몰 API 서버가 만든 쿼리 네 개가 인덱스를 두고도 표를 통째로 읽습니다. 쿼리마다 무엇이 인덱스를 막는지 실행계획과 표 정의로 찾아내고, '
               '인덱스는 그대로 둔 채 같은 결과를 내는 모양으로 고칩니다. 같은 증상, 서로 다른 원인을 가려내는 연습입니다.',
               'linux-db', 'SQL 튜닝', 178, 30, '🧰',
               [{"title": "인덱스를 쓰는 조건 (sargable)", "url": "https://mariadb.com/kb/en/building-the-best-index-for-a-given-select/"},
                {"title": "문자 집합과 정렬 규칙", "url": "https://mariadb.com/kb/en/setting-character-sets-and-collations/"},
                {"title": "LIKE", "url": "https://mariadb.com/kb/en/like/"}], 1628)
b.use_case = '애플리케이션이나 ORM 이 만든 쿼리가 인덱스를 못 탈 때, 원인 표현을 찾아 같은 뜻으로 고쳐 줄 때'

for n, (title, q, limit, fix, note) in enumerate(QS, 1):
    path = f'/root/tune/q{n}.sql'
    b.nt(title,
         f'`~/tune/q{n}.sql` 은 API 서버 로그에서 뽑은 쿼리입니다.\n\n```sql\n{q};\n```\n\n'
         f'관련 열에는 인덱스가 있는데도 많이 읽습니다. `~/tune/q{n}.sql` 을 **같은 결과**를 내면서 실제로 읽는 행(Handler_read 합)이 **{limit:,} 미만**이 되게 고치세요. 인덱스는 바꾸지 않습니다.',
         '먼저 EXPLAIN 으로 인덱스를 쓰는지 보고, WHERE 에서 인덱스 열이 무엇에 감싸여 있는지 찾으세요. `SHOW CREATE TABLE` 로 열의 NULL 허용 여부와 정렬 규칙(COLLATE)도 확인합니다. 열을 가공하지 않고 같은 뜻을 쓰는 방법을 찾습니다.',
         f"cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q{n}.sql)\"   # type=ALL\n"
         f"mariadb shop -e \"FLUSH STATUS; $(cat q{n}.sql) SHOW SESSION STATUS LIKE 'Handler_read%';\"\n"
         f"cat > q{n}.sql <<'EOF'\n{fix};\nEOF\n"
         f"mariadb shop -e \"EXPLAIN $(cat q{n}.sql)\"   # ref 또는 range\n{note}",
         SETUP(BASE, save_ref(f'q{n}', q)) + '; ' + put(path, q + ';\n'),
         [chk(f'q{n}.sql 이 SELECT 한 문장이다', one_select(path)),
          chk('결과가 원래 쿼리와 같다', same_result(path, f'q{n}')),
          chk('인덱스는 그대로다', IDX_SAME),
          chk(f'실제로 읽은 행이 {limit:,} 미만이다', reads_below(path, limit))])

b.choice('LOWER 를 빼도 결과가 같은 까닭',
         '문제 3 에서 `LOWER(name) = \'c12345\'` 를 `name = \'c12345\'` 로 바꿨는데, 이름이 \'C12345\' 로 저장돼 있어도 결과가 같았습니다. 까닭은?',
         '문자열 비교 결과는 열의 정렬 규칙(collation)이 정합니다. 이름 끝의 _ci 가 무엇의 줄임말일까요?',
         ['정렬 규칙이 utf8mb4_general_ci 라 대소문자를 가리지 않는다',
          'MariaDB 는 문자열을 저장할 때마다 모두 소문자로 바꿔서 넣어 둔다',
          '인덱스가 있는 열에는 옵티마이저가 LOWER 를 자동으로 덧붙여 준다',
          '숫자가 섞인 문자열은 대소문자 구분 없이 숫자 부분만 비교한다'],
         0,
         '`_ci` 는 case-insensitive 입니다. 이 정렬 규칙에서는 \'C12345\' = \'c12345\' 가 참이고, 인덱스도 같은 규칙으로 정렬돼 있어 `name = ?` 로 바로 찾습니다. LOWER 로 감싸면 인덱스에 없는 값을 비교하게 되어 풀 스캔이 됩니다. '
         '대소문자를 구분해야 한다면 `_bin` 이나 `_cs` 정렬 규칙의 열(또는 `COLLATE` 절)을 씁니다. Oracle 은 기본 비교가 대소문자를 구분하므로 같은 요구를 `UPPER(name)` 함수 기반 인덱스로 푸는 경우가 많아, 옮겨 온 쿼리에 LOWER·UPPER 가 남아 있곤 합니다.')

b.fill('열에 걸린 계산을 상수 쪽으로',
       '부가세 포함 금액이 10950 을 넘는 주문을 셉니다. amount 의 인덱스를 쓰게 빈칸을 채우세요.',
       '부등식의 양쪽을 같은 양수로 나눠도 뜻은 같습니다. 열은 혼자 두세요.',
       "SELECT COUNT(*) FROM orders WHERE {0} > {1};",
       ['amount', 'amount * 1.1', '10950 / 1.1', '10950 * 1.1', 'ROUND(amount)', '9954'], [0, 2],
       '`amount * 1.1 > 10950` 은 행마다 계산해야 해서 인덱스 범위를 못 잡습니다. 양변을 1.1 로 나눈 `amount > 10950 / 1.1` 은 상수 쪽만 한 번 계산하므로 ix_amount 로 범위를 읽습니다. '
       '나눈 값(9954.54...)을 손으로 반올림해 `amount > 9954` 처럼 적으면 경계에서 결과가 달라질 수 있어, 식을 그대로 두거나 결과를 비교해 확인합니다. 함수나 계산이 감싼 열은 Oracle 에서도 일반 인덱스를 쓰지 못합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q1.sql)"   # type=index: 인덱스를 처음부터 끝까지 읽는다
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q1.sql) SHOW SESSION STATUS LIKE 'Handler_read%';"

# IFNULL 을 벗기고 열을 바로 비교한다
```edit /root/tune/q1.sql
-SELECT id, amount FROM orders WHERE IFNULL(cust_id, 0) = 777 ORDER BY id;
+SELECT id, amount FROM orders WHERE cust_id = 777 ORDER BY id;
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q1.sql)"   # ref 또는 range

# cust_id 는 NOT NULL 이라 IFNULL 은 아무 일도 하지 않으면서 인덱스만 막는다. ORM 의 "NULL 안전" 옵션이 자주 만든다''',
    2: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q2.sql)"   # type=index: 인덱스를 처음부터 끝까지 읽는다
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q2.sql) SHOW SESSION STATUS LIKE 'Handler_read%';"

# 열에 걸린 곱셈을 오른쪽 숫자의 나눗셈으로 옮긴다
```edit /root/tune/q2.sql
-SELECT COUNT(*) FROM orders WHERE amount * 1.1 > 10950;
+SELECT COUNT(*) FROM orders WHERE amount > 10950 / 1.1;
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q2.sql)"   # ref 또는 range

# 열에 계산을 걸지 말고 상수 쪽으로 옮긴다(부가세 포함 금액 비교). 정수 반올림 경계는 결과 비교로 확인''',
    3: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q3.sql)"   # type=ALL
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q3.sql) SHOW SESSION STATUS LIKE 'Handler_read%';"

# LOWER 를 벗긴다
```edit /root/tune/q3.sql
-SELECT id, phone FROM customers WHERE LOWER(name) = 'c12345';
+SELECT id, phone FROM customers WHERE name = 'c12345';
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q3.sql)"   # ref 또는 range

# 열의 정렬 규칙(utf8mb4_general_ci)이 대소문자를 가리지 않으므로 LOWER 없이 비교해도 결과가 같다''',
    4: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q4.sql)"   # type=index: 인덱스를 처음부터 끝까지 읽는다
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q4.sql) SHOW SESSION STATUS LIKE 'Handler_read%';"

# SUBSTRING 대신 앞부분 일치인 LIKE 로 적는다
```edit /root/tune/q4.sql
-SELECT id, name FROM customers WHERE SUBSTRING(phone, 1, 7) = '0101234' ORDER BY id;
+SELECT id, name FROM customers WHERE phone LIKE '0101234%' ORDER BY id;
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q4.sql)"   # ref 또는 range

# 앞부분 일치는 LIKE '값%' 로 쓰면 인덱스 범위가 된다. 패턴에 _ 나 % 가 들어 있으면 이스케이프한다''',
})

if __name__ == '__main__':
    preview(b)
