import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put, save_ref, same_result, reads_below, one_select, body_of, data_same, handler_reads
# 세트 1643: 튜닝 종합 사례 6 (SQL 튜닝 단원 178, 1639 뒤. 실습 비율 보강 두 번째 바퀴). docs/specs/spec_sql_tuning_category.md
# 앱 기능 넷이 흔히 쓰는 SQL 의 낭비: 무작위 한 건, 대소문자를 가리는 아이디 비교, 태그를 모두 가진 글, IP 대역 찾기.
# 겹침 확인: 657(BINARY/COLLATE 로 대소문자만 다른 중복 찾기)·722:3(둘 다 산 고객을 바르게 쓰기)은 결과를 맞게 쓰는 연습이고, 여기는 같은 결과를 덜 읽게 하는 일이다.
# 1252 의 ORDER BY RAND() 는 데이터 준비용이다. 526 은 쉼표 목록 정규화다.
# etude-linux-db(MariaDB 10.6.23)에서 잰 값(2026-12-18):
#  1 ORDER BY RAND() LIMIT 1 → 표 전체 + 정렬, Handler 합 1000003 / id >= FLOOR(1 + RAND() * MAX(id)) ORDER BY id LIMIT 1 → 3. 한도 1000
#    (결과가 매번 달라 md5 대신 "한 행·실제 주문과 같음·열 번 중 8가지 이상, 가장 작은 id < 40만, 가장 큰 id > 10만"을 본다. 맞는 답이 떨어질 확률 1e-7 아래)
#  2 WHERE BINARY username = 'User4242' → 인덱스로 찾지 못하고 ix_username 전체를 훑는다(type index), 200001 / username = ? AND BINARY username = ? → ref 2. 한도 100
#  3 tag IN (3개) GROUP BY post_id HAVING COUNT(*) = 3 → range 33만여 + 임시 표, 467203 / 가장 드문 태그부터 자기 조인(eq_ref) → 467. 한도 5000
#  4 ip BETWEEN ip_start AND ip_end → Range checked for each record, 2천만 넘게(4초 넘게 걸림) / ip_start > ip - 80000(가장 넓은 대역) 을 더하면 수천. 한도 50000

HANDLER = "SHOW SESSION STATUS LIKE 'Handler_read%';"

Q1 = "SELECT id, cust_id, amount FROM orders ORDER BY RAND() LIMIT 1"
BASE1 = SHOP + ANALYZED('orders')
# 한 번 돌려 한 행이 나오고 그 행이 실제 주문과 같은지, 다섯 번 돌려 id 가 두 가지 이상인지
RAND_ONE = (one_select('/root/tune/q1.sql') + " && r=\"$(printf 'SET STATEMENT max_statement_time=5 FOR %s;' \"" + body_of('/root/tune/q1.sql')
            + "\" | mariadb -N shop 2>/dev/null)\" && [ \"$(printf '%s\\n' \"$r\" | grep -c .)\" = 1 ] && set -- $r && [ $# = 3 ] && "
            "[ \"$(mariadb -N shop -e \"SELECT COUNT(*) FROM orders WHERE id = '$1' AND cust_id = '$2' AND amount = '$3'\")\" = 1 ]")
RAND_MANY = (one_select('/root/tune/q1.sql') + " && ids=\"$(for i in 1 2 3 4 5 6 7 8 9 10; do printf 'SET STATEMENT max_statement_time=5 FOR %s;' \""
             + body_of('/root/tune/q1.sql') + "\" | mariadb -N shop 2>/dev/null | cut -f1; done | sort -n)\" && "
             "[ \"$(printf '%s\\n' \"$ids\" | sort -u | grep -c .)\" -ge 8 ] && [ \"$(printf '%s\\n' \"$ids\" | head -1)\" -lt 400000 ] && "
             "[ \"$(printf '%s\\n' \"$ids\" | tail -1)\" -gt 100000 ]")

Q2 = "SELECT id, username FROM members WHERE BINARY username = 'User4242'"
BASE2 = (SHOP + "CREATE TABLE members (id INT PRIMARY KEY, username VARCHAR(30) NOT NULL, KEY ix_username (username)) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_general_ci; "
         "INSERT INTO members SELECT seq, CONCAT(IF(seq % 2 = 0, 'user', 'User'), seq DIV 2) FROM seq_1_to_200000; " + ANALYZED('members'))

Q3 = "SELECT post_id FROM post_tags WHERE tag IN ('db', 'tuning', 'mariadb-10.6') GROUP BY post_id HAVING COUNT(*) = 3 ORDER BY post_id"
BASE3 = (SHOP + "CREATE TABLE post_tags (post_id INT NOT NULL, tag VARCHAR(20) NOT NULL, PRIMARY KEY (post_id, tag), KEY ix_tag (tag, post_id)) ENGINE=InnoDB; "
         "INSERT INTO post_tags SELECT seq, 'db' FROM seq_1_to_200000 WHERE seq % 2 = 0; "
         "INSERT INTO post_tags SELECT seq, 'tuning' FROM seq_1_to_200000 WHERE seq % 3 = 0; "
         "INSERT INTO post_tags SELECT seq, 'mariadb-10.6' FROM seq_1_to_200000 WHERE seq % 997 = 0; "
         "INSERT INTO post_tags SELECT seq, CONCAT('t', seq % 500) FROM seq_1_to_200000; " + ANALYZED('post_tags'))

Q4 = ("SELECT r.country, COUNT(*) FROM access_log a JOIN ip_ranges r ON a.ip BETWEEN r.ip_start AND r.ip_end "
      "GROUP BY r.country ORDER BY r.country")
FAST4 = ("SELECT r.country, COUNT(*) FROM access_log a JOIN ip_ranges r ON r.ip_start <= a.ip AND r.ip_start > a.ip - 80000 AND a.ip <= r.ip_end "
         "GROUP BY r.country ORDER BY r.country")
BASE4 = (SHOP + "CREATE TABLE ip_ranges (id INT PRIMARY KEY, ip_start INT UNSIGNED NOT NULL, ip_end INT UNSIGNED NOT NULL, country CHAR(2) NOT NULL, "
         "UNIQUE KEY ux_start (ip_start)) ENGINE=InnoDB; "
         "INSERT INTO ip_ranges SELECT seq, seq * 80000, seq * 80000 + 20000 + (seq * 7919) % 60000 - 1, ELT(1 + seq % 5, 'KR', 'US', 'JP', 'DE', 'FR') FROM seq_1_to_50000; "
         "CREATE TABLE access_log (id INT PRIMARY KEY, ip INT UNSIGNED NOT NULL) ENGINE=InnoDB; "
         "INSERT INTO access_log SELECT seq, 80000 + (seq * 2654435761) % 3999920000 FROM seq_1_to_1000; " + ANALYZED('ip_ranges', 'access_log'))

b = SetBuilder(1643, '튜닝 종합 사례 6: 무작위 한 건, 대소문자를 가리는 아이디, 태그를 모두 가진 글, IP 대역 찾기',
               '앱 기능 넷이 흔히 쓰는 SQL 이 결과에 비해 얼마나 많이 읽는지 재고 고칩니다. 무작위로 한 건 뽑으려고 표 전체를 정렬하는 쿼리, '
               '인덱스를 버리는 대소문자 구분 비교, 태그 셋을 모두 가진 글을 찾으려고 흔한 태그를 다 읽는 쿼리, IP 마다 대역 표를 절반씩 훑는 조인입니다.',
               'linux-db', 'SQL 튜닝', 178, 60, '🧩',
               [{"title": "RAND", "url": "https://mariadb.com/kb/en/rand/"},
                {"title": "BINARY Operator", "url": "https://mariadb.com/kb/en/binary-operator/"},
                {"title": "Range checked for each record (EXPLAIN)", "url": "https://mariadb.com/kb/en/explain/"}], 1643)
b.use_case = '앱의 무작위 추천·로그인·태그 검색·접속 국가 집계 쿼리가 데이터가 늘수록 느려질 때'

b.nt('무작위로 한 건 뽑기',
     '이벤트 화면이 주문 하나를 무작위로 골라 보여 주는 `~/tune/q1.sql` 은 한 건을 뽑으려고 50만 건을 모두 읽고 정렬합니다.\n\n'
     f'```sql\n{Q1};\n```\n\n'
     '같은 열(id, cust_id, amount)의 주문 **한 건**을 돌려주되 **부를 때마다 다른 주문이 나올 수 있는** SELECT 한 문장으로 고쳐, '
     '실제로 읽은 행(`FLUSH STATUS` 뒤 `Handler_read%` 합)이 **1000 미만**이 되게 하세요. 주문 id 는 1 부터 빈틈없이 이어집니다.',
     '`ORDER BY RAND()` 는 모든 행에 난수를 붙여 정렬한 뒤 첫 행만 씁니다. 행을 고르는 대신 id 를 고르면 어떨까요? '
     '1 과 가장 큰 id 사이의 난수를 하나 만들고, 그 이상인 첫 id 를 PK 로 찾으면 됩니다.',
     "cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q1.sql)\"   # ALL, Using temporary; Using filesort\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q1.sql) {HANDLER}\" | tail -7   # 100만\n"
     "cat > q1.sql <<'EOF'\nSELECT o.id, o.cust_id, o.amount\nFROM orders o\nJOIN (SELECT FLOOR(1 + RAND() * (SELECT MAX(id) FROM orders)) AS r) x ON o.id >= x.r\n"
     "ORDER BY o.id LIMIT 1;\nEOF\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q1.sql) {HANDLER}\" | tail -7   # 3\n"
     "for i in 1 2 3; do mariadb -N shop < q1.sql; done   # 매번 다른 주문\n\n"
     "# 난수는 한 번만 만들고(파생 표), MAX(id) 는 PK 끝 한 칸, id >= r 은 PK 범위의 첫 행이다.\n"
     "# id 에 빈틈이 많으면 빈틈 바로 뒤의 행이 더 자주 뽑힌다. 그럴 때는 빈틈없는 번호 열을 따로 두거나, 뽑을 후보를 미리 표로 만들어 둔다.",
     SETUP(BASE1) + '; ' + put('/root/tune/q1.sql', Q1 + ';\n'),
     [chk('한 건을 돌려주고 그 행이 실제 주문과 같다', RAND_ONE),
      chk('열 번 부르면 표 전체에 고루 퍼진 여러 주문이 나온다', RAND_MANY),
      chk('실제로 읽은 행이 1000 미만이다', reads_below('/root/tune/q1.sql', 1000))])

b.nt('대소문자를 가리는 아이디 비교',
     '로그인 아이디는 대소문자를 가립니다(`user4242` 와 `User4242` 는 다른 회원). 그래서 앱은 아래처럼 `BINARY` 로 비교하는데, `ix_username` 이 있어도 찾아가지 못하고 회원 20만 명의 항목을 다 훑습니다.\n\n'
     f'```sql\n{Q2};\n```\n\n'
     '열의 정렬 규칙(collation)은 대소문자를 가리지 않는 `utf8mb4_general_ci` 입니다. `~/tune/q2.sql` 을 **같은 결과**를 내는 SELECT 한 문장으로 고쳐 '
     '실제로 읽은 행이 **100 미만**이 되게 하세요.',
     '`BINARY username` 은 열 값을 바이트 문자열로 바꾼 식이라 인덱스(대소문자를 가리지 않는 순서로 정렬됨)를 쓸 수 없습니다. '
     '대소문자를 가리지 않는 같음으로 먼저 좁히면 몇 건이 남을까요? 그 뒤에 대소문자까지 확인하면 됩니다.',
     "cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q2.sql)\"   # type index: 인덱스 전체를 훑는다, rows 20만\n"
     "mariadb shop -e \"SELECT id, username FROM members WHERE username = 'User4242'\"   # user4242, User4242 두 건\n"
     "cat > q2.sql <<'EOF'\nSELECT id, username FROM members\nWHERE username = 'User4242' AND BINARY username = 'User4242';\nEOF\n"
     f"mariadb shop -e \"EXPLAIN $(cat q2.sql)\"   # ref ix_username\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q2.sql) {HANDLER}\" | tail -7   # 2\n\n"
     "# 앞 조건이 인덱스로 대소문자만 다른 후보(여기선 2건)를 찾고, BINARY 비교가 그중 정확히 같은 것만 남긴다.\n"
     "# 아이디는 늘 대소문자를 가린다면 열을 utf8mb4_bin 으로 정의해 두는 것도 방법이다(이때는 user4242 와 User4242 가 인덱스에서도 다른 값).",
     SETUP(BASE2, save_ref('q2', Q2)) + '; ' + put('/root/tune/q2.sql', Q2 + ';\n'),
     [chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q2.sql', 'q2')),
      chk('실제로 읽은 행이 100 미만이다', reads_below('/root/tune/q2.sql', 100))])

b.nt('태그 셋을 모두 가진 글',
     '글 20만 개에 태그가 붙어 있습니다(`post_tags`, PK `(post_id, tag)`, 인덱스 `ix_tag (tag, post_id)`). '
     '`db` 는 글의 절반, `tuning` 은 3분의 1에 붙고 `mariadb-10.6` 은 200개뿐입니다. 셋을 모두 가진 글을 찾는 `~/tune/q3.sql` 이 결과는 33건인데 Handler_read 합으로 46만 넘게 읽습니다.\n\n'
     f'```sql\n{Q3};\n```\n\n'
     '같은 결과(순서 포함)를 내는 SELECT 한 문장으로 고쳐 실제로 읽은 행이 **5000 미만**이 되게 하세요.',
     'IN 으로 셋을 한꺼번에 모으면 흔한 태그의 행을 다 읽은 뒤에야 글마다 셀 수 있습니다. 가장 드문 태그를 가진 글 200개에서 시작해, '
     '그 글에 나머지 두 태그가 있는지 PK 로 한 번씩만 확인하면 어떨까요?',
     "cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q3.sql)\"   # range ix_tag rows 33만(어림), Using temporary; Using filesort\n"
     "mariadb shop -e \"SELECT tag, COUNT(*) FROM post_tags WHERE tag IN ('db', 'tuning', 'mariadb-10.6') GROUP BY tag\"\n"
     "cat > q3.sql <<'EOF'\nSELECT a.post_id\nFROM post_tags a\nJOIN post_tags b ON b.post_id = a.post_id AND b.tag = 'db'\n"
     "JOIN post_tags c ON c.post_id = a.post_id AND c.tag = 'tuning'\nWHERE a.tag = 'mariadb-10.6'\nORDER BY a.post_id;\nEOF\n"
     f"mariadb shop -e \"EXPLAIN $(cat q3.sql)\"   # a ref ix_tag 200, b·c eq_ref PRIMARY\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q3.sql) {HANDLER}\" | tail -7   # 467\n\n"
     "# EXISTS 두 개로 써도 같다. 드문 조건부터 읽고 나머지는 키로 확인하는 것이 핵심이다.",
     SETUP(BASE3, save_ref('q3', Q3)) + '; ' + put('/root/tune/q3.sql', Q3 + ';\n'),
     [chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q3.sql', 'q3')),
      chk('실제로 읽은 행이 5000 미만이다', reads_below('/root/tune/q3.sql', 5000))])

b.nt('IP 마다 대역 표를 훑는 조인',
     '접속 로그 1000건(`access_log.ip`, 정수로 바꾼 IPv4)의 국가를 IP 대역 표 `ip_ranges` (5만 개, `ip_start` 에 유일 인덱스)에서 찾아 국가별로 세는 `~/tune/q4.sql` 이 '
     '4초 넘게 걸리고 2천만 행 넘게 읽습니다. 대역끼리는 겹치지 않고, 어느 대역에도 속하지 않는 IP 도 있습니다.\n\n'
     f'```sql\n{Q4};\n```\n\n'
     '같은 결과를 내는 SELECT 한 문장으로 고쳐 실제로 읽은 행이 **50000 미만**이 되게 하세요. 표와 데이터는 바꾸지 않습니다.',
     '`ip_start <= ip` 만으로는 인덱스에서 ip 아래의 대역을 모두 지나야 합니다(EXPLAIN 의 Range checked for each record). '
     '대역 하나가 가장 넓어 봐야 얼마인지 알면, ip_start 가 들어갈 수 있는 구간의 아래쪽 끝도 정할 수 있습니다.',
     "cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat q4.sql)\"   # r ALL, Range checked for each record\n"
     "mariadb shop -e \"SELECT MAX(ip_end - ip_start) FROM ip_ranges\"   # 79998: 대역은 8만 칸을 넘지 않는다\n"
     "cat > q4.sql <<'EOF'\nSELECT r.country, COUNT(*)\nFROM access_log a\nJOIN ip_ranges r ON r.ip_start <= a.ip AND r.ip_start > a.ip - 80000 AND a.ip <= r.ip_end\n"
     "GROUP BY r.country ORDER BY r.country;\nEOF\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q4.sql) {HANDLER}\" | tail -7   # 수천\n\n"
     "# 아래쪽 끝이 생기면 IP 마다 ux_start 에서 많아야 대역 한두 개만 읽는다. 가장 넓은 대역이 바뀔 수 있으니 대역을 넣는 쪽에서 그 값을 함께 관리한다.\n"
     "# ORDER BY ip_start DESC LIMIT 1 을 쓰는 상관 서브쿼리는 여기서 인덱스를 위에서부터 훑는 계획이 나와 더 느렸다(EXPLAIN 으로 꼭 확인).",
     SETUP(BASE4, save_ref('q4', FAST4)) + '; ' + put('/root/tune/q4.sql', Q4 + ';\n'),
     [chk('결과가 원래 쿼리와 같다', same_result('/root/tune/q4.sql', 'q4', secs=60)),
      chk('실제로 읽은 행이 50000 미만이다', reads_below('/root/tune/q4.sql', 50000))])

b.choice('ORDER BY RAND() LIMIT 1 의 비용',
         '행이 50만인 표에서 `SELECT ... ORDER BY RAND() LIMIT 1` 이 하는 일로 맞는 것은?',
         'LIMIT 1 이 있어도 어떤 행이 가장 작은 난수를 받았는지 알려면 무엇이 필요한지 생각해 보세요.',
         ['모든 행을 읽어 난수를 붙인 뒤 가장 작은 한 행을 고른다',
          'LIMIT 1 이라 첫 행을 읽으면 바로 멈추고 그 행을 돌려준다',
          'PK 범위에서 난수 위치 하나로 바로 건너뛰어 그 행만 읽는다',
          '통계의 행 수로 난수 위치를 정하고 그 근처 페이지만 읽는다'],
         0,
         'RAND() 는 행마다 새로 계산되는 값이라, 가장 작은(정렬의 첫) 값을 가진 행을 알려면 모든 행에 값을 붙여 봐야 합니다. '
         'LIMIT 이 있으면 정렬은 전부 하지 않고 위쪽 하나만 남기는 방식(priority queue)을 쓸 수 있지만 읽는 양은 그대로 표 전체입니다. '
         '옵티마이저가 PK 위치로 건너뛰는 변환은 하지 않으므로, 난수로 id 를 먼저 고르고 PK 로 찾도록 직접 써야 합니다.')

b.fill('대역 찾기의 아래쪽 끝',
       '겹치지 않는 IP 대역 표에서 IP 하나가 속한 대역을 인덱스로 짧게 찾으려 합니다. 가장 넓은 대역의 폭을 구하고, 그 값으로 ip_start 의 아래쪽 끝을 정하는 조건을 완성하세요.',
       '폭의 가장 큰 값을 구하는 집계 함수와, ip_start 가 (ip - 80000) 보다 어느 쪽이어야 하는지입니다.',
       "SELECT {0}(ip_end - ip_start) FROM ip_ranges;   -- 79998\n"
       "... JOIN ip_ranges r\n  ON r.ip_start <= a.ip AND r.ip_start {1} a.ip - 80000 AND a.ip <= r.ip_end",
       ['MAX', '>', 'MIN', '<'], [0, 1],
       '대역 폭이 79998 이하이면, ip 를 담는 대역의 시작은 ip - 79998 이상이므로 ip - 80000 보다 큽니다. '
       '그래서 ip_start 가 (ip - 80000, ip] 구간에 있는 항목만 ux_start 에서 읽으면 됩니다. MIN 을 쓰면 가장 좁은 폭이라 그보다 넓은 대역을 놓치고, '
       '`<` 로 쓰면 오히려 먼 대역만 남습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q1.sql)"   # ALL, Using temporary; Using filesort
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q1.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 100만

# 난수를 한 번만 뽑고(r) id 가 그 번호 이상인 첫 주문을 읽는다
```edit /root/tune/q1.sql
-SELECT id, cust_id, amount FROM orders ORDER BY RAND() LIMIT 1;
+SELECT o.id, o.cust_id, o.amount
+FROM orders o
+JOIN (SELECT FLOOR(1 + RAND() * (SELECT MAX(id) FROM orders)) AS r) x ON o.id >= x.r
+ORDER BY o.id LIMIT 1;
```

mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q1.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 3
for i in 1 2 3; do mariadb -N shop < ~/tune/q1.sql; done   # 매번 다른 주문

# 난수는 한 번만 만들고(파생 표), MAX(id) 는 PK 끝 한 칸, id >= r 은 PK 범위의 첫 행이다.
# id 에 빈틈이 많으면 빈틈 바로 뒤의 행이 더 자주 뽑힌다. 그럴 때는 빈틈없는 번호 열을 따로 두거나, 뽑을 후보를 미리 표로 만들어 둔다.''',
    2: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q2.sql)"   # type index: 인덱스 전체를 훑는다, rows 20만
mariadb shop -e "SELECT id, username FROM members WHERE username = 'User4242'"   # user4242, User4242 두 건

# 인덱스를 쓰는 비교를 하나 더 넣어 후보를 좁히고, BINARY 비교로 정확히 같은 것만 남긴다
```edit /root/tune/q2.sql
-SELECT id, username FROM members WHERE BINARY username = 'User4242';
+SELECT id, username FROM members
+WHERE username = 'User4242' AND BINARY username = 'User4242';
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q2.sql)"   # ref ix_username
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q2.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 2

# 앞 조건이 인덱스로 대소문자만 다른 후보(여기선 2건)를 찾고, BINARY 비교가 그중 정확히 같은 것만 남긴다.
# 아이디는 늘 대소문자를 가린다면 열을 utf8mb4_bin 으로 정의해 두는 것도 방법이다(이때는 user4242 와 User4242 가 인덱스에서도 다른 값).''',
    3: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q3.sql)"   # range ix_tag rows 33만(어림), Using temporary; Using filesort
mariadb shop -e "SELECT tag, COUNT(*) FROM post_tags WHERE tag IN ('db', 'tuning', 'mariadb-10.6') GROUP BY tag"

# 200개뿐인 mariadb-10.6 부터 읽고, 나머지 두 태그가 있는지는 글마다 확인한다
```edit /root/tune/q3.sql
-SELECT post_id FROM post_tags WHERE tag IN ('db', 'tuning', 'mariadb-10.6') GROUP BY post_id HAVING COUNT(*) = 3 ORDER BY post_id;
+SELECT a.post_id
+FROM post_tags a
+JOIN post_tags b ON b.post_id = a.post_id AND b.tag = 'db'
+JOIN post_tags c ON c.post_id = a.post_id AND c.tag = 'tuning'
+WHERE a.tag = 'mariadb-10.6'
+ORDER BY a.post_id;
```

mariadb shop -e "EXPLAIN $(cat ~/tune/q3.sql)"   # a ref ix_tag 200, b·c eq_ref PRIMARY
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q3.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 467

# EXISTS 두 개로 써도 같다. 드문 조건부터 읽고 나머지는 키로 확인하는 것이 핵심이다.''',
    4: '''mariadb shop -e "EXPLAIN $(cat ~/tune/q4.sql)"   # r ALL, Range checked for each record
mariadb shop -e "SELECT MAX(ip_end - ip_start) FROM ip_ranges"   # 79998: 대역은 8만 칸을 넘지 않는다

# 시작 값에 아래쪽 끝(a.ip - 80000)도 적어 준다. 대역이 8만 칸을 넘지 않으니 빠지는 것이 없다
```edit /root/tune/q4.sql
-SELECT r.country, COUNT(*) FROM access_log a JOIN ip_ranges r ON a.ip BETWEEN r.ip_start AND r.ip_end GROUP BY r.country ORDER BY r.country;
+SELECT r.country, COUNT(*)
+FROM access_log a
+JOIN ip_ranges r ON r.ip_start <= a.ip AND r.ip_start > a.ip - 80000 AND a.ip <= r.ip_end
+GROUP BY r.country ORDER BY r.country;
```

mariadb shop -e "FLUSH STATUS; $(cat ~/tune/q4.sql) SHOW SESSION STATUS LIKE 'Handler_read%';" | tail -7   # 수천

# 아래쪽 끝이 생기면 IP 마다 ux_start 에서 많아야 대역 한두 개만 읽는다. 가장 넓은 대역이 바뀔 수 있으니 대역을 넣는 쪽에서 그 값을 함께 관리한다.
# ORDER BY ip_start DESC LIMIT 1 을 쓰는 상관 서브쿼리는 여기서 인덱스를 위에서부터 훑는 계획이 나와 더 느렸다(EXPLAIN 으로 꼭 확인).''',
})

if __name__ == '__main__':
    preview(b)
