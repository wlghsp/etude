import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1057: 시스템 설계 단원 79(데이터 확장과 일관성) 실습 2 — 진짜 MariaDB 파티션과 Redis 샤드로. 835 뒤에 둔다.
# 근거: 2026-12-05 실습 비율 보강(Jiho "진행하시죠", 시스템 설계 19.3% → 29% 목표). 단원 79 는 13%(퀴즈 786·831, 실습 835).
#   번호 1050~1059 는 2026-12-05 실습 비율 보강용.
# 비교한 세트: 786(읽기 경로·샤딩 키·시간 파티션 퀴즈, 90일 지난 파티션 지우기 빈칸), 831(보였다 사라지는 글·이메일로 찾기·두 샤드 송금 퀴즈),
#   835(복제본 읽기, 파일 복사로 흉내), 961(DB: 달별 파티션 만들기·MAXVALUE 에서 떼어 내기), 1054(Redis 복제 장애), 1051(Redis 락).
#   겹치지 않게: 오래된 월 파티션 통째로 지우기(DROP PARTITION), 파티션 가지치기가 되게 조건 바꾸기(EXPLAIN PARTITIONS),
#   샤드에 흩어진 사용자로 이메일 조회 표 만들기, 한 샤드만 바쁠 때 뜨거운 키 찾기(LFU·--hotkeys), 반만 끝난 두 샤드 송금 마저 끝내기를 다룬다.
# 샌드박스 linux-db(etude-linux + MariaDB 10.6, redis 6.0). 학습자는 root. 값은 실행마다 무작위이고 기대값은 /srv/.lab* 에 남긴다(위협 모델 안).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def script(body):
    return put('/srv/.lab_s.sh', 'set -e\n' + body) + '; sh /srv/.lab_s.sh; rc=$?; rm -f /srv/.lab_s.sh; [ $rc = 0 ]'

CLEAN = "rm -f /tmp/*.txt /tmp/*.sql /srv/.lab*; pkill -f '[l]ab-load' 2>/dev/null; "
PORTS = (6411, 6412, 6413)
RUP = ' '.join(f"redis-cli -p {p} shutdown nosave >/dev/null 2>&1;" for p in PORTS) + " sleep 0.3; " + ' '.join(
    f"redis-server --port {p} --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null;" for p in PORTS) + \
    " for p in " + ' '.join(map(str, PORTS)) + "; do i=0; while ! redis-cli -p $p ping >/dev/null 2>&1 && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done; done; "

# 월 파티션 7개(이번 달 포함 6달 전까지), 하루 두 건씩 180일
PARTS = r'''parts=""
for i in 6 5 4 3 2 1 0; do
  m=$(date -d "$(date +%Y-%m-15) -$i month" +%Y%m)
  nx=$(date -d "$(date +%Y-%m-15) -$i month +1 month" +%Y-%m-01)
  parts="$parts PARTITION p$m VALUES LESS THAN ('$nx'),"
  echo p$m >> /srv/.lab_parts
done
parts=${parts%,}
mariadb -e "DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop;
CREATE TABLE orders (id INT NOT NULL, created_at DATETIME NOT NULL, amount INT NOT NULL, PRIMARY KEY (id, created_at))
  PARTITION BY RANGE COLUMNS(created_at) ($parts);
INSERT INTO orders SELECT seq, NOW() - INTERVAL (seq DIV 2) DAY - INTERVAL (seq % 2) HOUR, 1000 + (seq * 37) % 9000 FROM seq_0_to_359;"
'''

def q(sql):
    return f'"$(mariadb -N shop -e "{sql}" 2>/dev/null)"'

b = SetBuilder(1057, '파티션과 샤드 다루기 실습: 오래된 월 파티션 지우기·파티션 가지치기·샤드 밖 조회 표·뜨거운 키·반만 끝난 두 샤드 송금',
               '진짜 MariaDB 와 Redis 로 데이터를 나눈 뒤에 생기는 일을 직접 다룹니다. 보관 기간이 지난 월 파티션을 통째로 지우고, 리포트 조회가 한 달 파티션만 읽게 조건을 고치고, '
               '사용자 번호로 나눈 두 샤드에 흩어진 사용자로 이메일 조회 표를 만들고, 한 샤드만 바쁠 때 가장 많이 불리는 키를 찾고, 중간에 멈춘 두 샤드 사이 송금을 마저 끝냅니다.',
               'linux-db', '시스템 설계', 79, 0, '🧩',
               [{"title": "MariaDB: Partition Maintenance (DROP PARTITION)", "url": "https://mariadb.com/kb/en/partition-maintenance/"},
                {"title": "MariaDB: Partition Pruning", "url": "https://mariadb.com/kb/en/partition-pruning-and-selection/"},
                {"title": "redis-cli --hotkeys", "url": "https://redis.io/docs/latest/develop/tools/cli/"},
                {"title": "Redis maxmemory-policy (LFU)", "url": "https://redis.io/docs/latest/develop/reference/eviction/"}], 1057)
b.use_case = '테이블을 달별로 나누거나 데이터를 여러 서버에 나눈 뒤 정리·조회·장애 처리를 해야 할 때, 실제 명령으로 어떻게 하는지 알 수 있어요.'

# 1
S1 = DBUP + "; " + CLEAN + script(PARTS + r'''
tail -3 /srv/.lab_parts > /srv/.lab_keep
mariadb -N shop -e "SELECT COUNT(*) FROM orders PARTITION ($(paste -sd, /srv/.lab_keep))" > /srv/.lab_keepn
''')
b.nt('보관 기간이 지난 월 파티션 통째로 지우기',
     '`shop.orders` 는 달마다 파티션(`pYYYYMM`)으로 나뉘어 있습니다. 보관 정책은 **이번 달을 포함한 최근 3개월**입니다.\n\n'
     '그보다 오래된 월 파티션을 **파티션째** 지우세요. 남는 최근 3개 파티션의 주문은 한 건도 줄면 안 됩니다. (`DELETE` 로 행만 지우면 빈 파티션이 남고, 큰 표에서는 오래 걸리고 언두 로그를 잔뜩 씁니다.)',
     '파티션 이름과 행 수는 `information_schema.PARTITIONS` 에서 `TABLE_NAME=\'orders\'` 로 봅니다. 지우는 문장은 `ALTER TABLE ... DROP PARTITION 이름1, 이름2, ...` 입니다.',
     "mariadb shop -e \"SELECT PARTITION_NAME, TABLE_ROWS FROM information_schema.PARTITIONS WHERE TABLE_SCHEMA='shop' AND TABLE_NAME='orders' ORDER BY PARTITION_ORDINAL_POSITION\"\n"
     "old=$(mariadb -N shop -e \"SELECT GROUP_CONCAT(PARTITION_NAME ORDER BY PARTITION_ORDINAL_POSITION) FROM information_schema.PARTITIONS WHERE TABLE_SCHEMA='shop' AND TABLE_NAME='orders' AND PARTITION_ORDINAL_POSITION <= 4\")\n"
     "mariadb shop -e \"ALTER TABLE orders DROP PARTITION $old\"\n\n"
     "# DROP PARTITION 은 그 달의 데이터 파일을 통째로 버려 몇 행이든 금방 끝난다. 되돌릴 수 없으니 필요하면 먼저 백업(또는 EXCHANGE PARTITION 으로 떼어 보관)한다",
     S1,
     [chk('남은 파티션이 최근 3개월뿐이다',
          '[ ' + q("SELECT GROUP_CONCAT(PARTITION_NAME ORDER BY PARTITION_ORDINAL_POSITION) FROM information_schema.PARTITIONS WHERE TABLE_SCHEMA='shop' AND TABLE_NAME='orders'") + ' = "$(paste -sd, /srv/.lab_keep)" ]'),
      chk('남은 3개월의 주문은 그대로다', '[ ' + q("SELECT COUNT(*) FROM orders") + ' = "$(cat /srv/.lab_keepn)" ]')])

# 2
S2 = DBUP + "; " + CLEAN + script(PARTS + r'''
lm=$(date -d "$(date +%Y-%m-15) -1 month" +%Y%m)
echo p$lm > /srv/.lab_target
echo "SELECT COUNT(*), SUM(amount) FROM orders WHERE DATE_FORMAT(created_at, '%Y%m') = '$lm';" > /tmp/report.sql
mariadb -N shop < /tmp/report.sql > /srv/.lab_ans
''')
b.nt('리포트가 한 달 파티션만 읽게 조건 바꾸기',
     '`/tmp/report.sql` 은 지난달 주문 수와 금액 합을 구하는 리포트입니다. 결과는 맞지만, `EXPLAIN PARTITIONS` 로 보면 **모든 월 파티션**을 읽습니다.\n\n'
     '같은 결과를 내면서 **지난달 파티션 하나만** 읽도록 `/tmp/report.sql` 의 `WHERE` 조건을 고치세요(SELECT 문 하나로, `PARTITION (...)` 으로 직접 고르지 말고 조건으로).',
     '열에 함수를 씌우면(`DATE_FORMAT(created_at, ...)`) 서버가 어느 파티션에 있을지 알 수 없습니다. `created_at` 을 그대로 두고 `>=` 시작일 `AND <` 다음 달 1일 범위로 쓰세요. 확인: `mariadb shop -e "EXPLAIN PARTITIONS $(cat /tmp/report.sql)"`.',
     "cat /tmp/report.sql\nmariadb shop -e \"EXPLAIN PARTITIONS $(cat /tmp/report.sql)\"      # partitions 칸에 전부\n"
     "s=$(date -d \"$(date +%Y-%m-15) -1 month\" +%Y-%m-01); e=$(date +%Y-%m-01)\n"
     "echo \"SELECT COUNT(*), SUM(amount) FROM orders WHERE created_at >= '$s' AND created_at < '$e';\" > /tmp/report.sql\n"
     "mariadb shop -e \"EXPLAIN PARTITIONS $(cat /tmp/report.sql)\"\nmariadb shop < /tmp/report.sql\n\n"
     "# 파티션 가지치기(pruning)는 파티션 키 열을 그대로 비교할 때 된다. 시간 파티션을 쓰면 조회 조건도 시간 범위로 쓰는 습관이 필요하다",
     S2,
     [chk('결과가 원래 리포트와 같다', '[ "$(mariadb -N shop < /tmp/report.sql 2>/dev/null)" = "$(cat /srv/.lab_ans)" ]'),
      chk('지난달 파티션 하나만 읽는다',
          '! grep -qiE "partition[[:space:]]*\\(" /tmp/report.sql && s=$(grep -v "^[[:space:]]*--" /tmp/report.sql | tr "\\n" " " | sed "s/; *$//; s/;[[:space:]]*$//"); [ "$(mariadb shop -e "EXPLAIN PARTITIONS $s" 2>/dev/null | awk -F"\\t" "NR==1{for(i=1;i<=NF;i++) if(\\$i==\\"partitions\\") c=i} NR==2{print \\$c}")" = "$(cat /srv/.lab_target)" ]')])

# 3
S3 = CLEAN + RUP + script(r'''n=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 20 + 40 ))
for i in $(seq 1 $n); do
  p=$(( 6411 + i % 2 ))
  e="u$i.$(tr -dc a-z </dev/urandom | head -c 4)@mail.test"
  redis-cli -p $p hset user:$i name "user$i" email "$e" >/dev/null
  echo "$e $i" >> /srv/.lab_emails
done
''')
b.nt('두 샤드에 흩어진 사용자로 이메일 조회 표 만들기',
     '사용자는 번호로 나눠 저장됩니다. 짝수 번호는 샤드 `6411`, 홀수 번호는 샤드 `6412` 의 Redis 에 해시 `user:번호`(필드 `name`, `email`)로 있습니다. '
     '그런데 로그인은 이메일로 하니 어느 샤드를 봐야 할지 알 수 없습니다.\n\n'
     '조회 표 전용 Redis `6413` 에 모든 사용자에 대해 문자열 키 **`email:이메일` → 사용자 번호**를 넣으세요. 다른 키는 넣지 마세요.',
     '샤드마다 `redis-cli -p 포트 --scan --pattern \'user:*\'` 로 키를 훑고, `HGET 키 email` 로 이메일을 읽어 `redis-cli -p 6413 SET email:이메일 번호` 를 합니다. 번호는 키 이름 `user:` 뒤입니다.',
     "for p in 6411 6412; do\n  redis-cli -p $p --scan --pattern 'user:*' | while read k; do\n    redis-cli -p 6413 set \"email:$(redis-cli -p $p hget $k email)\" \"${k#user:}\" >/dev/null\n  done\ndone\n"
     "redis-cli -p 6413 dbsize\n\n# 샤드 키가 아닌 값(이메일)으로 찾으려면 따로 조회 표(전역 인덱스)가 필요하다. 가입·이메일 변경 때 이 표도 함께 고쳐야 하고, 둘이 어긋날 때는 이렇게 샤드를 훑어 표를 다시 만든다",
     S3,
     [chk('모든 사용자의 이메일이 맞는 번호로 이어진다',
          'while read e i; do [ "$(redis-cli -p 6413 get "email:$e")" = "$i" ] || exit 1; done < /srv/.lab_emails'),
      chk('조회 표에 다른 키가 없다', '[ "$(redis-cli -p 6413 dbsize)" = "$(wc -l < /srv/.lab_emails | tr -d " ")" ]')])

# 4
S4 = CLEAN + RUP + script(r'''hot=seller:$(od -An -tu2 -N2 /dev/urandom | tr -d ' ')
echo $hot > /srv/.lab_hot
for i in $(seq 1 300); do echo "SET seller:$((i*7+3)) $i"; done | redis-cli -p 6411 >/dev/null
redis-cli -p 6411 set $hot hot >/dev/null
cat > /srv/.lab-load.sh <<EOF
i=0; while [ \$i -lt 4000 ]; do i=\$((i+1)); redis-cli -p 6411 -r 40 get $hot >/dev/null; redis-cli -p 6411 get seller:\$(( (\$(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 300 + 1) * 7 + 3 )) >/dev/null; sleep 0.2; done
EOF
nohup sh /srv/.lab-load.sh >/dev/null 2>&1 &
''')
b.nt('한 샤드만 바쁠 때 가장 많이 불리는 키 찾기',
     '판매자 정보를 나눠 담은 샤드 중 `6411` 만 CPU 가 높습니다. 지금도 요청이 계속 들어오고 있습니다. 판매자 키는 300개가 넘습니다.\n\n'
     '이 샤드에서 **가장 많이 읽히는 키 이름**을 `/tmp/hotkey.txt` 에 쓰세요.',
     '`redis-cli --hotkeys` 가 키마다 접근 빈도를 보여 주는데, 이 기능은 `maxmemory-policy` 가 LFU(`allkeys-lfu`) 일 때만 됩니다. 정책을 바꾼 뒤 몇 초 기다렸다가 돌리세요. (`MONITOR` 로 몇 초 모아 세어도 됩니다.)',
     "redis-cli -p 6411 --hotkeys            # 정책이 LFU 가 아니면 오류\nredis-cli -p 6411 config set maxmemory-policy allkeys-lfu\nsleep 5\nredis-cli -p 6411 --hotkeys\n"
     "redis-cli -p 6411 --hotkeys | grep 'hot key found' | sort -k6 -nr | head -1 | sed \"s/.*key found with counter: [0-9]*[[:space:]]*keyname: //\" > /tmp/hotkey.txt\ncat /tmp/hotkey.txt\n\n"
     "# 한 키에 몰린 부하는 샤드를 늘려도 그 키가 있는 샤드 하나에 그대로 남는다. 앱 쪽 로컬 캐시나 키를 여러 개로 복제해 나눠 읽기로 푼다",
     S4,
     [chk('가장 많이 읽힌 키를 찾았다', '[ "$(tr -d "[:space:]\\"" < /tmp/hotkey.txt)" = "$(cat /srv/.lab_hot)" ]')])

# 5
S5 = CLEAN + RUP + script(r'''a=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 50000 + 100000 ))
bb=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 50000 + 100000 ))
amt=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 9000 + 1000 ))
tid=t$(od -An -tu4 -N4 /dev/urandom | tr -d ' ')
redis-cli -p 6411 set balance:kim $((a - amt)) >/dev/null
redis-cli -p 6412 set balance:lee $bb >/dev/null
for k in 1 2 3; do redis-cli -p 6413 hset transfer:t10$k from kim to lee amount $((k*100)) state done >/dev/null; done
redis-cli -p 6413 hset transfer:$tid from kim to lee amount $amt state debited >/dev/null
echo "$tid $((a - amt)) $((bb + amt))" > /srv/.lab_t
''')
b.nt('중간에 멈춘 두 샤드 송금 마저 끝내기',
     'kim 의 잔액은 샤드 `6411`(`balance:kim`), lee 의 잔액은 샤드 `6412`(`balance:lee`)에 있습니다. 송금은 기록 Redis `6413` 의 해시 `transfer:번호`(`from`, `to`, `amount`, `state`)를 따라 '
     '`state` 가 `debited`(보내는 쪽에서 뺌) → `done`(받는 쪽에 더함) 순서로 진행합니다.\n\n'
     '송금 서버가 한 건을 처리하다 죽었습니다. **`debited` 에서 멈춘 송금**을 찾아 받는 사람에게 금액을 **한 번만** 더하고 `state` 를 `done` 으로 바꾸세요. 보내는 쪽 잔액과 이미 `done` 인 송금은 건드리지 마세요.',
     '`redis-cli -p 6413 --scan --pattern \'transfer:*\'` 로 송금 기록을 훑어 `HGET 키 state` 를 봅니다. 더하기는 `INCRBY` 입니다. 다른 사람이 같은 일을 동시에 하지 않는다고 가정해도 됩니다.',
     "for k in $(redis-cli -p 6413 --scan --pattern 'transfer:*'); do echo \"$k $(redis-cli -p 6413 hget $k state)\"; done\n"
     "t=$(for k in $(redis-cli -p 6413 --scan --pattern 'transfer:*'); do [ \"$(redis-cli -p 6413 hget $k state)\" = debited ] && echo $k; done)\n"
     "redis-cli -p 6413 hgetall $t\nredis-cli -p 6412 incrby balance:lee $(redis-cli -p 6413 hget $t amount)\nredis-cli -p 6413 hset $t state done\n\n"
     "# 두 샤드에 걸친 일은 한 트랜잭션으로 묶을 수 없어, 단계마다 상태를 남기고 멈춘 곳부터 이어 간다.\n"
     "# 실제 서비스라면 '더하기'와 '상태 바꾸기'를 받는 샤드에서 같은 송금 번호로 한 번만 되게(멱등) 만들어 두 번 재시도해도 안전하게 한다",
     S5,
     [chk('멈췄던 송금이 done 이고 다른 송금도 모두 done 이다',
          't=$(cut -d" " -f1 /srv/.lab_t); [ "$(redis-cli -p 6413 hget transfer:$t state)" = done ] && for k in 1 2 3; do [ "$(redis-cli -p 6413 hget transfer:t10$k state)" = done ] || exit 1; done'),
      chk('받는 사람에게 한 번만 더해졌다', '[ "$(redis-cli -p 6412 get balance:lee)" = "$(cut -d" " -f3 /srv/.lab_t)" ]'),
      chk('보내는 사람 잔액은 그대로다', '[ "$(redis-cli -p 6411 get balance:kim)" = "$(cut -d" " -f2 /srv/.lab_t)" ]')])

b.choice('오래된 데이터를 DELETE 대신 DROP PARTITION 으로 지우면',
         '월 파티션으로 나눈 1억 행 표에서 1년 지난 달을 지우려 합니다. `DELETE ... WHERE created_at < ...` 대신 `ALTER TABLE ... DROP PARTITION` 을 쓸 때의 차이로 맞는 것은?',
         '한쪽은 행을 하나씩 지우며 기록을 남기고, 다른 쪽은 그 달의 데이터 묶음을 통째로 버립니다.',
         ['행 수와 상관없이 금방 끝나지만 ROLLBACK 으로 되돌릴 수 없다', '행마다 언두 로그를 남겨 DELETE 보다 느리지만 안전하다', '지운 뒤에도 빈 파티션이 남아 다음 달 데이터를 받는다', '파티션 키가 아닌 열 조건으로도 지울 수 있다'], 0,
         'DROP PARTITION 은 그 파티션의 데이터 파일을 버리는 DDL 이라 행 수와 상관없이 빠르고, 언두 로그를 쓰지 않아 ROLLBACK 이 안 됩니다. 파티션 자체가 없어지고, 지우는 단위는 파티션 경계뿐입니다. DELETE 는 행마다 잠그고 기록하므로 큰 표에서 오래 걸리고 복제 지연도 만듭니다.')

b.fill('뜨거운 키 찾기',
       'Redis 에서 `maxmemory-policy` 를 `allkeys-lfu` 로 둔 뒤, 접근 빈도가 높은 키를 훑어 보여 주는 redis-cli 옵션의 빈칸을 고르세요.',
       '"뜨거운 키" 를 영어로 쓴 이름입니다. 큰 키를 찾는 옵션과 헷갈리지 마세요.',
       'redis-cli -p 6411 {0}',
       ['--hotkeys', '--bigkeys', '--memkeys', '--latency'], [0],
       '`--hotkeys` 는 키마다 LFU 접근 빈도를 읽어 상위 키를 보여 줍니다(LFU 정책일 때만). `--bigkeys` 는 원소가 많은 키, `--memkeys` 는 메모리를 많이 쓰는 키, `--latency` 는 응답 지연을 잽니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''mariadb shop -e "SELECT PARTITION_NAME, TABLE_ROWS FROM information_schema.PARTITIONS WHERE TABLE_SCHEMA='shop' AND TABLE_NAME='orders' ORDER BY PARTITION_ORDINAL_POSITION"

# 맨 아래 세 개(이번 달까지 3개월)만 남기고, 그보다 오래된 이름을 모두 적는다
mariadb shop -e "ALTER TABLE orders DROP PARTITION p202606, p202607, p202608, p202609"

# DROP PARTITION 은 그 달의 데이터 파일을 통째로 버려 몇 행이든 금방 끝난다. 되돌릴 수 없으니 필요하면 먼저 백업(또는 EXCHANGE PARTITION 으로 떼어 보관)한다''',
    2: EX + '''cat /tmp/report.sql
mariadb shop -e "EXPLAIN PARTITIONS $(cat /tmp/report.sql)"      # partitions 칸에 전부

# 열에 함수를 씌우지 말고, 지난달 1일부터 이번 달 1일 전까지의 범위로 바꾼다
```edit /tmp/report.sql
-SELECT COUNT(*), SUM(amount) FROM orders WHERE DATE_FORMAT(created_at, '%Y%m') = '202611';
+SELECT COUNT(*), SUM(amount) FROM orders WHERE created_at >= '2026-11-01' AND created_at < '2026-12-01';
```

mariadb shop -e "EXPLAIN PARTITIONS $(cat /tmp/report.sql)"
mariadb shop < /tmp/report.sql

# 파티션 가지치기(pruning)는 파티션 키 열을 그대로 비교할 때 된다. 시간 파티션을 쓰면 조회 조건도 시간 범위로 쓰는 습관이 필요하다''',
    4: EX + '''redis-cli -p 6411 --hotkeys            # 정책이 LFU 가 아니면 오류
redis-cli -p 6411 config set maxmemory-policy allkeys-lfu
sleep 5
redis-cli -p 6411 --hotkeys

# 맨 끝 요약(summary)의 첫 줄, counter 가 가장 큰 키의 이름을 적는다
echo 'seller:59391' > /tmp/hotkey.txt

# 한 키에 몰린 부하는 샤드를 늘려도 그 키가 있는 샤드 하나에 그대로 남는다. 앱 쪽 로컬 캐시나 키를 여러 개로 복제해 나눠 읽기로 푼다''',
    5: EX + '''for k in $(redis-cli -p 6413 --scan --pattern 'transfer:*'); do echo "$k $(redis-cli -p 6413 hget $k state)"; done

# debited 에서 멈춘 송금의 금액(amount)을 보고, 받는 쪽에 그만큼 더한다
redis-cli -p 6413 hgetall transfer:t1389013627
redis-cli -p 6412 incrby balance:lee 2111
redis-cli -p 6413 hset transfer:t1389013627 state done

# 두 샤드에 걸친 일은 한 트랜잭션으로 묶을 수 없어, 단계마다 상태를 남기고 멈춘 곳부터 이어 간다.
# 실제 서비스라면 '더하기'와 '상태 바꾸기'를 받는 샤드에서 같은 송금 번호로 한 번만 되게(멱등) 만들어 두 번 재시도해도 안전하게 한다''',
})

if __name__ == '__main__':
    preview(b)
