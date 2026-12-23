import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put
# 세트 1601: 실행계획 직접 읽기 실습 (SQL 튜닝 단원 170, 1600 뒤). docs/specs/spec_sql_tuning_category.md
# 데이터: sqlt_lab.SHOP(주문 50만·고객 5만) + ix_cust, ix_cust_status_created. 기대값은 etude-linux-db(MariaDB 10.6.23)에서 잰 값(2026-12-17).
#  a.sql ref / b.sql ALL / c.sql index(인덱스 풀 스캔) / d.sql range
#  e1.sql ix_cust_status_created key_len 13(3열) / e2.sql ix_cust key_len 4(1열, status 를 건너뛴 created_at 조건은 못 씀)
#  f.sql ANALYZE: r_rows 1000, r_filtered 22 → 버린 780, attached_condition 은 memo
#  h1.sql/h2.sql Handler_read 합은 채점 때 같은 방법으로 다시 잰다(실행마다 같은 값).
# 채점: 학습자가 적은 답 파일만 본다. 표·인덱스를 바꿔 답을 맞추는 길을 막으려고 기대값은 채점 명령 안에 고정했다(1·2·3번).

IDX = "CREATE INDEX ix_cust ON orders (cust_id); CREATE INDEX ix_cust_status_created ON orders (cust_id, status, created_at); "
BASE = SHOP + IDX + ANALYZED('orders', 'customers')

QF = {
    'a.sql': "SELECT * FROM orders WHERE cust_id = 77;",
    'b.sql': "SELECT * FROM orders WHERE amount = 5;",
    'c.sql': "SELECT cust_id FROM orders WHERE status = 'E';",
    'd.sql': "SELECT id FROM orders WHERE id BETWEEN 100 AND 200;",
    'e1.sql': "SELECT * FROM orders WHERE cust_id = 77 AND status = 'B' AND created_at >= '2026-06-01';",
    'e2.sql': "SELECT * FROM orders WHERE cust_id = 77 AND created_at >= '2026-06-01';",
    'f.sql': "SELECT * FROM orders WHERE cust_id BETWEEN 100 AND 199 AND memo LIKE 'm1%';",
    'h1.sql': "SELECT COUNT(*) FROM orders WHERE cust_id IN (5, 6, 7);",
    'h2.sql': "SELECT COUNT(*) FROM orders WHERE cust_id + 0 IN (5, 6, 7);",
}


def files(*names):
    return '; '.join(put(f'/root/tune/{n}', QF[n] + '\n') for n in names)


def S(*names):
    return SETUP(BASE) + '; ' + files(*names)


def lines_eq(path, expected):
    """빈 줄·줄 끝 공백을 무시하고 정렬한 줄들이 expected 와 같은지"""
    exp = '\\n'.join(sorted(expected))
    return f"[ -f {path} ] && [ \"$(sed 's/[[:space:]]*$//' {path} | grep -v '^$' | LC_ALL=C sort)\" = \"$(printf '{exp}')\" ]"


b = SetBuilder(1601, '실행계획 직접 읽기 실습: 풀 스캔 골라내기, key_len 세기, 읽고 버린 행, 읽은 행 재기',
               '주문 50만 건이 든 MariaDB 에서 쿼리 파일들을 EXPLAIN 해 보고, 표나 인덱스를 통째로 읽는 쿼리를 골라내고, key_len 으로 결합 인덱스를 몇 열까지 썼는지 세고, '
               'ANALYZE 로 인덱스로 찾은 뒤 표에서 버린 행을 세고, 세션 카운터(Handler_read)로 두 쿼리가 실제로 읽은 행 수를 비교합니다.',
               'linux-db', 'SQL 튜닝', 170, 20, '🔎',
               [{"title": "EXPLAIN", "url": "https://mariadb.com/kb/en/explain/"},
                {"title": "ANALYZE 문", "url": "https://mariadb.com/kb/en/analyze-statement/"},
                {"title": "Handler 상태 변수", "url": "https://mariadb.com/kb/en/server-status-variables/#handler_read_first"}], 1601)
b.use_case = '운영 DB 에서 느린 쿼리의 실행계획을 직접 떠서 풀 스캔인지, 인덱스를 어디까지 쓰는지, 실제로 몇 행을 읽는지 숫자로 확인할 때'

b.nt('표나 인덱스를 통째로 읽는 쿼리 골라내기',
     '`shop` 데이터베이스의 `orders` 표(50만 행)에는 인덱스 `ix_cust (cust_id)` 와 `ix_cust_status_created (cust_id, status, created_at)` 가 있습니다. '
     '`~/tune/` 에 쿼리 파일 `a.sql`, `b.sql`, `c.sql`, `d.sql` 이 있습니다.\n\n'
     '각 쿼리를 EXPLAIN 해서 **표 전체나 인덱스 전체를 처음부터 끝까지 읽는** 쿼리의 파일 이름을 `/tmp/full.txt` 에 한 줄에 하나씩 적으세요. (예: `x.sql`)',
     '`mariadb shop -e "EXPLAIN $(cat ~/tune/a.sql)"` 처럼 파일 내용을 EXPLAIN 뒤에 붙여 실행할 수 있습니다. type 열의 값마다 무엇을 얼마나 읽는지 떠올려 보세요.',
     "cd ~/tune\nfor f in a b c d; do echo \"== $f.sql\"; mariadb shop -e \"EXPLAIN $(cat $f.sql)\"; done\n"
     "# a: ref(ix_cust), b: ALL(표 전체, amount 에 인덱스 없음), c: index(인덱스 전체, status 는 결합 인덱스의 둘째 열), d: range(PRIMARY 의 한 구간)\n"
     "printf 'b.sql\\nc.sql\\n' > /tmp/full.txt",
     S('a.sql', 'b.sql', 'c.sql', 'd.sql'),
     [chk('/tmp/full.txt 가 있다', '[ -s /tmp/full.txt ]'),
      chk('표 전체(ALL)와 인덱스 전체(index)를 읽는 쿼리 둘만 적었다', lines_eq('/tmp/full.txt', ['b.sql', 'c.sql']))])

b.nt('key_len 으로 결합 인덱스를 몇 열까지 썼는지 세기',
     '`~/tune/e1.sql` 과 `~/tune/e2.sql` 은 조건 하나만 다릅니다. 두 쿼리를 EXPLAIN 해서 **고른 인덱스 이름**과 그 인덱스의 **앞에서 몇 열까지 찾는 데 썼는지**를 `/tmp/cols.txt` 에 적으세요.\n\n'
     '형식: 한 줄에 `파일 인덱스이름 열수` (예: `e9.sql ix_abc 2`)\n\n'
     '열 크기: `cust_id INT`(4바이트), `status CHAR(1)` utf8mb4(4바이트), `created_at DATETIME`(5바이트), 모두 NOT NULL.',
     'EXPLAIN 의 key 열과 key_len 열을 보세요. key_len 을 열 크기의 누적 합과 맞춰 보면 몇 열인지 나옵니다. e2 에는 인덱스의 가운데 열 조건이 없습니다.',
     "cd ~/tune\nmariadb shop -e \"EXPLAIN $(cat e1.sql)\"   # key=ix_cust_status_created, key_len=13 = 4+4+5 → 3열\n"
     "mariadb shop -e \"EXPLAIN $(cat e2.sql)\"   # key=ix_cust, key_len=4 → 1열\n"
     "# e2 는 status 조건이 없어 결합 인덱스의 셋째 열 created_at 으로 구간을 좁힐 수 없다. 그래서 cust_id 만 쓰는 더 작은 ix_cust 를 골랐다\n"
     "printf 'e1.sql ix_cust_status_created 3\\ne2.sql ix_cust 1\\n' > /tmp/cols.txt",
     S('e1.sql', 'e2.sql'),
     [chk('/tmp/cols.txt 에 두 줄이 있다', "[ \"$(grep -c . /tmp/cols.txt 2>/dev/null)\" = 2 ]"),
      chk('e1.sql: ix_cust_status_created 를 3열까지 썼다', "grep -qE '^[[:space:]]*e1\\.sql[[:space:]]+ix_cust_status_created[[:space:]]+3[[:space:]]*$' /tmp/cols.txt"),
      chk('e2.sql: ix_cust 를 1열 썼다', "grep -qE '^[[:space:]]*e2\\.sql[[:space:]]+ix_cust[[:space:]]+1[[:space:]]*$' /tmp/cols.txt")])

b.nt('인덱스로 찾아 놓고 표에서 버린 행 세기',
     '`~/tune/f.sql` 은 고객 번호 구간과 메모 앞글자로 주문을 찾습니다. 두 조건 가운데 하나는 인덱스로 찾고, 다른 하나는 표의 행을 읽은 **뒤에** 검사합니다. 읽고 버리는 행이 많다면 인덱스를 고칠 후보입니다.\n\n'
     '`f.sql` 을 **실제로 실행해 보는 실행계획**으로 확인해서, `orders` 에서 읽었다가 **나머지 조건에 걸러져 버린 행 수**와 **그 조건이 걸린 열 이름**을 `/tmp/discard.txt` 에 `버린행수 열이름` 형식으로 적으세요. (예: `350 amount`)',
     '예상 값(rows, filtered)이 아니라 실제 값이 필요합니다. 실제로 읽은 행과 그중 통과한 비율에서 버린 행을 계산할 수 있습니다. 어느 조건이 표를 읽은 뒤에 붙는지는 JSON 계획에 이름이 따로 나옵니다.',
     "mariadb shop -e \"ANALYZE $(cat ~/tune/f.sql)\"\n"
     "# type=range key=ix_cust r_rows=1000.00 r_filtered=22.00 → 1000건을 읽어 22%(220건)만 남고 780건을 버렸다\n"
     "mariadb shop -e \"EXPLAIN FORMAT=JSON $(cat ~/tune/f.sql)\"\n"
     "# \"index_condition\": cust_id between ... (인덱스 단계), \"attached_condition\": memo like 'm1%' (표를 읽은 뒤)\n"
     "echo '780 memo' > /tmp/discard.txt",
     S('f.sql'),
     [chk('/tmp/discard.txt 에 숫자와 열 이름이 있다', "awk 'NF==2 && $1 ~ /^[0-9]+$/ {n++} END {exit !(n==1)}' /tmp/discard.txt 2>/dev/null"),
      chk('버린 행 780', "awk 'NF==2 {r=$1+0; n++} END {exit !(n==1 && r==780)}' /tmp/discard.txt 2>/dev/null"),
      chk('표를 읽은 뒤 거른 조건의 열은 memo', "awk 'NF==2 {c=$2; n++} END {exit !(n==1 && c==\"memo\")}' /tmp/discard.txt 2>/dev/null")])

H = ("printf 'FLUSH STATUS; %s SELECT SUM(VARIABLE_VALUE) FROM information_schema.SESSION_STATUS WHERE VARIABLE_NAME LIKE \"HANDLER_READ%%\";' "
     "\"$(cat /root/tune/{f})\" | mariadb -N shop 2>/dev/null | tail -1")
b.nt('같은 결과, 다른 읽기 양: Handler_read 카운터로 재기',
     '`~/tune/h1.sql` 과 `~/tune/h2.sql` 은 같은 숫자를 돌려줍니다. 실행 시간은 서버 부하에 따라 흔들리니, 대신 **각 쿼리가 실제로 읽은 행 수**를 세션 카운터로 재려 합니다.\n\n'
     '같은 접속 안에서 `FLUSH STATUS` 로 세션 카운터를 0 으로 만들고, 쿼리를 실행한 뒤, `Handler_read_` 로 시작하는 세션 상태 값들을 **모두 더한** 값을 구하세요. '
     '두 쿼리의 값을 `/tmp/reads.txt` 에 한 줄에 `파일 값` 형식으로 적으세요. (예: `h9.sql 1234`)',
     '`mariadb` 를 한 번 실행할 때 `-e` 에 문장 세 개(FLUSH STATUS; 쿼리; SHOW SESSION STATUS LIKE ...)를 함께 넣어야 같은 세션입니다. 따로 실행하면 카운터가 새 세션 것이라 0 입니다. 합은 information_schema.SESSION_STATUS 를 SUM 하면 편합니다.',
     "cd ~/tune\nmariadb shop -e \"FLUSH STATUS; $(cat h1.sql) SHOW SESSION STATUS LIKE 'Handler_read%';\"\n"
     "# 합 구하기 (h1 은 ix_cust 로 30여 항목, h2 는 cust_id + 0 처럼 열을 가공해 인덱스 전체 50만 항목을 읽는다)\n"
     "for f in h1.sql h2.sql; do\n  n=$(mariadb -N shop -e \"FLUSH STATUS; $(cat $f) SELECT SUM(VARIABLE_VALUE) FROM information_schema.SESSION_STATUS WHERE VARIABLE_NAME LIKE 'HANDLER_READ%';\" | tail -1)\n  echo \"$f $n\"\ndone > /tmp/reads.txt\ncat /tmp/reads.txt",
     S('h1.sql', 'h2.sql'),
     [chk('/tmp/reads.txt 에 두 줄이 있다', "[ \"$(grep -c . /tmp/reads.txt 2>/dev/null)\" = 2 ]"),
      chk('h1.sql 의 값이 실제로 잰 값과 같다', "v=\"$(" + H.format(f='h1.sql') + ")\"; [ -n \"$v\" ] && grep -qE \"^[[:space:]]*h1\\.sql[[:space:]]+$v[[:space:]]*\\$\" /tmp/reads.txt"),
      chk('h2.sql 의 값이 실제로 잰 값과 같다', "v=\"$(" + H.format(f='h2.sql') + ")\"; [ -n \"$v\" ] && grep -qE \"^[[:space:]]*h2\\.sql[[:space:]]+$v[[:space:]]*\\$\" /tmp/reads.txt")])

b.choice('33 대 500001: 실행계획에서는 무엇이 달랐나',
         '앞 문제에서 h1.sql 은 Handler_read 합이 33, h2.sql(`WHERE cust_id + 0 IN (5, 6, 7)`)은 500001 이었습니다. 두 쿼리의 EXPLAIN 은 key 가 둘 다 `ix_cust` 입니다. 읽은 양의 차이를 실행계획의 어느 값으로 알아볼 수 있을까요?',
         'key 가 같아도 그 인덱스를 "어떻게" 읽는지는 다른 열이 말해 줍니다. rows 열도 함께 보세요.',
         ['type 이 h1 은 range(rows 30), h2 는 index(약 50만)다',
          'Extra 에 h2 만 Using index 가 붙어서 인덱스를 두 번 읽었다는 뜻이다',
          'key_len 이 h2 쪽이 두 배라서 항목마다 두 배의 바이트를 읽었다',
          'possible_keys 가 h1 에만 있으니 h2 는 결국 표 전체를 읽었다'],
         0,
         'key 는 "어느 인덱스"만 말합니다. h1 은 `type=range` 로 ix_cust 에서 5·6·7 세 구간만 읽었고(rows 30, Handler_read_key 3 + next 30), h2 는 `type=index` 로 ix_cust 를 처음부터 끝까지 읽으며 항목마다 `cust_id + 0` 을 계산했습니다(rows 약 50만). '
         '두 쿼리 모두 COUNT(*) 에 필요한 값이 인덱스에 있어 Extra 는 둘 다 Using index 이고, key_len 은 둘 다 4 입니다. 열을 식으로 감싸면 왜 구간을 못 잡는지와 고치는 법은 단원 "인덱스 액세스"에서 다룹니다.')

b.fill('쿼리 파일로 실행계획을 JSON 으로 보기',
       '쿼리 파일 `~/tune/q.sql` 의 실행계획을 JSON 으로 보는 명령을 완성하세요. JSON 계획에는 표 형식에 없는, 조건이 어느 단계에 붙었는지와 결합 인덱스의 어느 열을 썼는지가 나옵니다.',
       '셸의 명령 치환으로 파일 내용을 문자열 안에 넣습니다. 형식은 EXPLAIN 뒤에 FORMAT=... 으로 줍니다.',
       'mariadb shop -e "EXPLAIN FORMAT={0} {1}(cat ~/tune/q.sql)"',
       ['JSON', 'TREE', 'TRADITIONAL', '$', '`', '%'], [0, 3],
       '`EXPLAIN FORMAT=JSON` 은 MariaDB 에서 쓸 수 있는 JSON 계획입니다(TREE 형식은 MySQL 8 의 기능으로 MariaDB 10.6 에는 없습니다). `"$(cat 파일)"` 처럼 큰따옴표 안의 `$( )` 는 파일 내용으로 바뀝니다. '
       'JSON 계획의 `attached_condition` 은 그 표에서 걸러 내는 조건, `index_condition` 은 ICP 로 인덱스 단계에서 거르는 조건, `used_key_parts` 는 찾는 데 쓴 인덱스 열 목록입니다(MariaDB 10.6 의 JSON 계획에는 MySQL 처럼 비용 숫자가 나오지 않습니다).')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    4: '''cat ~/tune/h1.sql ~/tune/h2.sql

# 카운터를 0 으로 만들고, 쿼리를 돌리고, 카운터를 보는 일을 한 접속에서 이어서 한다. 나온 값들을 모두 더한다
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/h1.sql) SHOW SESSION STATUS LIKE 'Handler_read%'"
mariadb shop -e "FLUSH STATUS; $(cat ~/tune/h2.sql) SHOW SESSION STATUS LIKE 'Handler_read%'"

# 더한 값을 파일마다 한 줄씩 적는다
printf 'h1.sql 33\\nh2.sql 500001\\n' > /tmp/reads.txt

# h1 은 인덱스로 필요한 곳만 읽는다. h2 는 cust_id + 0 처럼 열을 가공해서 인덱스 전체 50만 항목을 읽는다''',
})

if __name__ == '__main__':
    preview(b)
