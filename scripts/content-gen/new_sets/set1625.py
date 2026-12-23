import sys, os, hashlib; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
from sqlt_lab import SETUP, SHOP, ANALYZED, put, reads_below, body_of
# 세트 1625: 파티션 실습 2 (SQL 튜닝 단원 176, 1615 뒤. 실습 비율 보강). docs/specs/spec_sql_tuning_category.md
# 데이터: sqlt_lab.SHOP 의 orders 를 복사한 파티션 표. etude-linux-db(MariaDB 10.6.23)에서 잰 값(2026-12-17):
#  1 orders_h PARTITION BY HASH(id) 8개 → 12월 보고서가 8개 모두, Handler 합 500001
#    / PK 만 두고 RANGE COLUMNS(created_at) 월별로 바꾸면 ERROR 1503 → PK (id, created_at) 로 바꿔 다시 나누면 p12,pmax, 26927 (ALTER 1초 남짓). 한도 50000
#  2 월별 파티션 orders_m: id = 77 → 13개, DATE(created_at) = '2026-12-05' → 13개, BETWEEN '2026-03-31' AND '2026-04-01' → p03,p04 (2개),
#    >= '2026-12-01' AND < '2026-12-08' → p12 (1개). 채점은 이 고정값과 비교하고, orders_m 이 처음 모양(RANGE COLUMNS 13개)인지도 본다
# 데이터베이스 분야 961(파티션 만들기·DROP PARTITION)·1057(한 달만 읽게 조건 바꾸기), 1614·1615 와 겹치지 않게 "파티션 키 고르기"와 "읽을 파티션 미리 세기"만 다룬다.

PARTS = ", ".join(f"PARTITION p{m:02d} VALUES LESS THAN ('{2026 + (m == 12)}-{(m % 12) + 1:02d}-01')" for m in range(1, 13)) + ", PARTITION pmax VALUES LESS THAN (MAXVALUE)"
COLS = "(id INT NOT NULL AUTO_INCREMENT, cust_id INT NOT NULL, status CHAR(1) NOT NULL, amount INT NOT NULL, created_at DATETIME NOT NULL, memo VARCHAR(40) NOT NULL, "
BASE_H = (SHOP + f"CREATE TABLE orders_h {COLS}PRIMARY KEY (id)) ENGINE=InnoDB PARTITION BY HASH (id) PARTITIONS 8; "
          "INSERT INTO orders_h SELECT * FROM orders; DROP TABLE orders; " + ANALYZED('orders_h'))
BASE_M = (SHOP + f"CREATE TABLE orders_m {COLS}PRIMARY KEY (id, created_at)) ENGINE=InnoDB PARTITION BY RANGE COLUMNS (created_at) ({PARTS}); "
          "INSERT INTO orders_m SELECT * FROM orders; DROP TABLE orders; " + ANALYZED('orders_m'))
Q1 = "SELECT COUNT(*), SUM(amount) FROM orders_h WHERE created_at >= '2026-12-01'"
SUM_H = "500000/125000250000/2492309666"
DATA_H = ("[ \"$(mariadb -N shop -e \"SELECT CONCAT(COUNT(*), '/', SUM(id), '/', SUM(amount)) FROM orders_h\")\" = '" + SUM_H + "' ]")
NO_SECONDARY = ("[ \"$(mariadb -N -e \"SELECT COUNT(*) FROM information_schema.statistics WHERE table_schema='shop' AND table_name='orders_h' AND index_name <> 'PRIMARY'\")\" = 0 ]")
PRUNED = (f"printf 'EXPLAIN PARTITIONS %s' \"{body_of('/root/tune/q1.sql')}\" | mariadb -N shop 2>/dev/null "
          "| awk -F'\\t' '$3==\"orders_h\" && $4!=\"NULL\" {n=split($4, a, \",\")} END {exit !(n>=1 && n<=2)}'")
RANGE_PARTS = ("[ \"$(mariadb -N -e \"SELECT CONCAT(MIN(partition_method), '/', COUNT(*) >= 12) FROM information_schema.partitions "
               "WHERE table_schema='shop' AND table_name='{t}'\")\" = 'RANGE COLUMNS/1' ]")
HANDLER = "SHOW SESSION STATUS LIKE 'Handler_read%';"
W2 = {'a': "id = 77", 'b': "DATE(created_at) = '2026-12-05'", 'c': "created_at BETWEEN '2026-03-31' AND '2026-04-01'",
      'd': "created_at >= '2026-12-01' AND created_at < '2026-12-08'"}
Q2_TEXT = '\n'.join(f"-- {k}\nSELECT COUNT(*) FROM orders_m WHERE {w};" for k, w in W2.items()) + '\n'


EXPECT = {'a': 13, 'b': 13, 'c': 2, 'd': 1}  # 헤더의 측정값. 학습자가 표를 바꿔도 기대값은 그대로다


def kv_is(key):
    return f"awk -v k='{key}' '$1==k {{n++; x=$2}} END {{exit !(n==1 && x+0=={EXPECT[key]})}}' /tmp/parts.txt 2>/dev/null"


b = SetBuilder(1625, '파티션 실습 2: 보고서에 맞게 파티션 키 다시 고르기, 쿼리마다 읽을 파티션 미리 세기',
               '파티션은 키를 잘못 고르면 표를 나눠 놓고도 전부 읽습니다. id 해시로 나눈 주문 표를 날짜 범위 파티션으로 다시 나누며 "PK 에 파티션 키가 들어 있어야 한다" 는 제약을 직접 만나고, '
               '월별 파티션 표에서 쿼리 네 개가 각각 몇 개의 파티션을 읽을지 실행계획으로 세어 봅니다.',
               'linux-db', 'SQL 튜닝', 176, 30, '🗃️',
               [{"title": "파티션 종류", "url": "https://mariadb.com/kb/en/partitioning-types/"},
                {"title": "파티션 키와 기본 키", "url": "https://mariadb.com/kb/en/partitioning-limitations/"},
                {"title": "파티션 가지치기", "url": "https://mariadb.com/kb/en/partition-pruning-and-selection/"}], 1625)
b.use_case = '파티션 표를 설계하거나, 이미 나눈 표가 기대만큼 덜 읽지 않을 때 파티션 키와 조건을 점검할 때'

b.nt('해시로 나눈 표의 월간 보고서',
     '`shop.orders_h` 는 주문 50만 건을 `PARTITION BY HASH (id) PARTITIONS 8` 로 나눈 표입니다(PK `id`, 보조 인덱스 없음). 월간 보고서 `~/tune/q1.sql` 은 이렇게 씁니다.\n\n'
     f'```sql\n{Q1};\n```\n\n'
     '보고서는 늘 날짜 범위로 읽는데, 지금은 파티션 8개를 모두 읽습니다. **쿼리는 그대로 두고 보조 인덱스도 만들지 말고**, `orders_h` 를 다시 나눠서 이 쿼리가 **파티션 1~2개만** 읽고 실제로 읽는 행(Handler_read 합)이 **5만 미만**이 되게 하세요. 데이터는 그대로여야 합니다.\n\n'
     '월별 경계는 `PARTITION p01 VALUES LESS THAN (\'2026-02-01\')` 처럼 잡고, 마지막에 `pmax VALUES LESS THAN (MAXVALUE)` 를 둡니다.',
     '`ALTER TABLE ... PARTITION BY RANGE COLUMNS (created_at) (...)` 를 그대로 실행하면 오류가 납니다. 메시지를 읽고, 기본 키를 어떻게 바꿔야 하는지 보세요. 기본 키 변경과 파티션 변경은 ALTER 한 문장에 함께 적을 수 있습니다(파티션 절 앞에는 쉼표가 없습니다).',
     f"cd ~/tune\nmariadb shop -e \"EXPLAIN PARTITIONS $(cat q1.sql)\"   # p0~p7 모두\n"
     "P=\"" + PARTS + "\"\n"
     "mariadb shop -e \"ALTER TABLE orders_h PARTITION BY RANGE COLUMNS (created_at) ($P)\"   # ERROR 1503 PRIMARY KEY must include all columns\n"
     "mariadb shop -e \"ALTER TABLE orders_h DROP PRIMARY KEY, ADD PRIMARY KEY (id, created_at) PARTITION BY RANGE COLUMNS (created_at) ($P)\"\n"
     f"mariadb shop -e \"EXPLAIN PARTITIONS $(cat q1.sql)\"   # p12,pmax\n"
     f"mariadb shop -e \"FLUSH STATUS; $(cat q1.sql) {HANDLER}\"   # 2만 7천여\n"
     "# 이제 id 만으로는 유일함을 DB 가 보장하지 않는다(AUTO_INCREMENT 가 값을 정해 주긴 한다). id 로 한 건 찾으면 파티션 13개를 모두 본다",
     SETUP(BASE_H) + '; ' + put('/root/tune/q1.sql', Q1 + ';\n'),
     [chk('q1.sql 의 쿼리를 바꾸지 않았다', f"[ \"$(printf '%s' \"{body_of('/root/tune/q1.sql')}\" | md5sum | cut -c1-32)\" = {hashlib.md5(Q1.encode()).hexdigest()} ]"),
      chk('orders_h 의 데이터는 그대로다', DATA_H),
      chk('보조 인덱스를 만들지 않았다', NO_SECONDARY),
      chk('orders_h 가 날짜 범위(RANGE COLUMNS)로 월마다 나뉘어 있다', RANGE_PARTS.format(t='orders_h')),
      chk('쿼리가 파티션 1~2개만 읽는다', PRUNED),
      chk('실제로 읽은 행이 5만 미만이다', reads_below('/root/tune/q1.sql', 50000))])

b.nt('쿼리마다 읽을 파티션 세기',
     '`shop.orders_m` 은 주문을 `created_at` 으로 월마다 나눈 표입니다(p01~p12, pmax 의 13개, PK `(id, created_at)`). `~/tune/q2.sql` 에 쿼리 네 개(a~d)가 있습니다.\n\n'
     f'```sql\n{Q2_TEXT}```\n\n'
     '쿼리마다 **읽는 파티션 수**를 실행계획으로 확인해 `/tmp/parts.txt` 에 적으세요. 형식은 한 줄에 `글자 개수` 입니다(예: `a 5`). 네 줄을 모두 적습니다.',
     '`EXPLAIN PARTITIONS` 의 partitions 열에 읽을 파티션 이름이 쉼표로 나옵니다. 경계 값 하나가 다음 달 파티션에 걸리는지도 눈여겨보세요. BETWEEN 의 끝값 \'2026-04-01\' 은 4월 1일 0시입니다.',
     "cd ~/tune\nfor k in a b c d; do\n  q=$(sed -n \"/^-- $k\\$/{n;p}\" q2.sql)\n"
     "  n=$(mariadb -N shop -e \"EXPLAIN PARTITIONS $q\" | awk -F'\\t' '{print split($4, a, \",\")}')\n"
     "  echo \"$k $n\"\ndone | tee /tmp/parts.txt   # a 13, b 13, c 2, d 1\n"
     "# a: 파티션 키 없는 조회, b: 키를 함수로 감쌈, c: 끝값 4월 1일 0시가 p04 에 걸림, d: 한 달 안의 범위",
     SETUP(BASE_M) + '; ' + put('/root/tune/q2.sql', Q2_TEXT),
     [chk('/tmp/parts.txt 에 네 줄이 있다', "[ \"$(grep -c . /tmp/parts.txt 2>/dev/null)\" = 4 ]")]
     + [chk(f'{k} 가 읽는 파티션 수가 맞다', kv_is(k)) for k in W2]
     + [chk('orders_m 은 처음처럼 월별 13개 파티션 그대로다', "[ \"$(mariadb -N -e \"SELECT CONCAT(MIN(partition_method), '/', COUNT(*)) FROM information_schema.partitions WHERE table_schema='shop' AND table_name='orders_m'\")\" = 'RANGE COLUMNS/13' ]")])

b.choice('PK 를 (id, created_at) 으로 바꾼 대가',
         '문제 1 에서 날짜로 나누려고 기본 키를 `(id, created_at)` 으로 바꿨습니다. 그 뒤에 생기는 일로 맞는 것은?',
         'MariaDB 의 파티션 인덱스는 파티션마다 따로 있습니다(로컬 인덱스). 유일성 검사도 파티션 안에서만 합니다.',
         ['id 로 찾으면 파티션 13개를 다 보고, id 만의 유일성은 보장되지 않는다',
          'id 로 찾는 쿼리도 created_at 이 PK 에 들어 있어 파티션 하나만 읽는다',
          '기본 키가 두 열이 되면서 AUTO_INCREMENT 를 더는 쓸 수 없게 된다',
          '월간 보고서는 빨라지지만 날짜 범위 조회는 모두 풀 스캔으로 바뀐다'],
         0,
         '파티션마다 따로 PK 인덱스가 있으므로 `WHERE id = 77` 은 13개 파티션에서 각각 찾아봅니다(type ref, 13번 탐색). 유일성 검사도 파티션 안에서만 하므로 같은 id 에 날짜가 다른 두 행이 들어갈 수 있고, 지금은 AUTO_INCREMENT 가 값을 나눠 줄 뿐입니다. '
         'AUTO_INCREMENT 열은 PK 의 첫 열이면 그대로 쓸 수 있습니다. Oracle 은 표 전체에 하나인 글로벌 인덱스로 id 유일성을 지킬 수 있지만, MariaDB 에는 글로벌 인덱스가 없어 파티션 키를 고를 때 이 대가를 함께 따집니다.')

b.fill('파티션 키를 바꾸며 PK 도 함께',
       '해시 파티션 표를 날짜 범위 파티션으로 바꿉니다. 빈칸을 채우세요.',
       '파티션 함수에 쓰는 열은 모든 유일 키(PK 포함)에 들어 있어야 합니다.',
       "ALTER TABLE orders_h\n  DROP PRIMARY KEY, ADD PRIMARY KEY (id, {0})\n  PARTITION BY {1} (created_at) (\n    PARTITION p01 VALUES LESS THAN ('2026-02-01'),\n    ...\n    PARTITION pmax VALUES LESS THAN (MAXVALUE));",
       ['created_at', 'cust_id', 'RANGE COLUMNS', 'HASH', 'LIST', 'KEY'], [0, 2],
       '`RANGE COLUMNS (created_at)` 은 DATETIME 열을 그대로 경계 값과 비교하므로 함수 없이 날짜 문자열로 경계를 적을 수 있습니다(`RANGE (TO_DAYS(created_at))` 로도 됩니다). '
       '파티션 키는 모든 유일 키에 들어 있어야 해서 PK 를 `(id, created_at)` 으로 바꿉니다. 그러지 않으면 ERROR 1503 이 납니다. HASH·KEY 는 날짜 범위로 가지치기할 수 없고, LIST 는 값 목록으로 나눌 때 씁니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    2: '''cat ~/tune/q2.sql

# 쿼리마다 partitions 칸에 나온 이름을 센다
mariadb shop -e "EXPLAIN PARTITIONS SELECT COUNT(*) FROM orders_m WHERE id = 77"
mariadb shop -e "EXPLAIN PARTITIONS SELECT COUNT(*) FROM orders_m WHERE DATE(created_at) = '2026-12-05'"
mariadb shop -e "EXPLAIN PARTITIONS SELECT COUNT(*) FROM orders_m WHERE created_at BETWEEN '2026-03-31' AND '2026-04-01'"
mariadb shop -e "EXPLAIN PARTITIONS SELECT COUNT(*) FROM orders_m WHERE created_at >= '2026-12-01' AND created_at < '2026-12-08'"

printf 'a 13\\nb 13\\nc 2\\nd 1\\n' > /tmp/parts.txt

# a: 파티션 키(created_at)가 조건에 없다. b: 키를 함수로 감쌌다. c: 끝값 4월 1일 0시가 4월 파티션에 걸린다. d: 한 달 안의 범위다''',
})

if __name__ == '__main__':
    preview(b)
