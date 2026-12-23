import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1110: 미들웨어 단원 19(메시징·CDC) 실습 3 — 1053 뒤에 둔다. 실습 6개(퀴즈 없음).
# 근거: 2026-12-07 Jiho "좋습니다. 진행"(약한 단원부터, 분야별 35% 쪽으로). 단원 19 는 실습 20%(89·1012·1040·1053).
# 샌드박스 linux-db(etude-linux + MariaDB 10.6, redis 6.0): 진짜 DB 와 Redis Stream 으로 트랜잭셔널 아웃박스(CDC 의 가장 흔한 꼴)를 만든다.
# 비교한 세트: 1040(Stream 그룹 시작 위치·lag·되돌리기·DLQ·XTRIM), 1053(List 큐·되살리기·Pub/Sub·상한·지연 큐), 964(XCLAIM),
#   1059(DB 유일 키로 멱등 처리), 508·742·772(binlog 재생), 869·871·1074(다른 단원의 아웃박스: 퀴즈·설계 위주). 겹치지 않게: 주문과 아웃박스를 한 트랜잭션에, 아웃박스 릴레이,
#   스트림 ID 를 아웃박스 id 로 정해 다시 보내도 중복이 안 생기게, 보낸 아웃박스 정리, 키로 파티션 고르기, 릴레이 지연 재기만 다룬다.
# 학습자는 root. 정답은 /srv/.lab* 에 남긴다(위협 모델 안). 채점은 dash 라 $RANDOM 이 없다.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

P = 6471
R = f"redis-cli -p {P}"
RUP = (f"redis-cli -p {P} shutdown nosave >/dev/null 2>&1; sleep 0.3; redis-server --port {P} --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null; "
       f"i=0; while ! redis-cli -p {P} ping >/dev/null 2>&1 && [ $i -lt 50 ]; do sleep 0.1; i=$((i+1)); done")

def setup(sql, files=(), extra=''):
    s = DBUP + "; " + RUP + "; rm -rf /srv/lab /tmp/*.txt /srv/.lab*; mkdir -p /srv/lab; " + put('/srv/.lab.sql', sql) + "; mariadb < /srv/.lab.sql; rm -f /srv/.lab.sql"
    for n, x in files:
        s += '; ' + put(f'/srv/lab/{n}', x) + f'; chmod +x /srv/lab/{n}'
    return s + ('; ' + extra if extra else '')

def q(sql):
    return f'"$(mariadb -N shop -e "{sql}" 2>/dev/null)"'

BASE = """DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; USE shop;
CREATE TABLE orders (id INT AUTO_INCREMENT PRIMARY KEY, customer VARCHAR(30) NOT NULL, amount INT NOT NULL, created_at DATETIME NOT NULL DEFAULT NOW()) ENGINE=InnoDB;
CREATE TABLE outbox (id INT AUTO_INCREMENT PRIMARY KEY, aggregate_id INT NOT NULL, type VARCHAR(30) NOT NULL, payload VARCHAR(200) NOT NULL,
  created_at DATETIME(3) NOT NULL DEFAULT NOW(3), sent_at DATETIME(3) NULL) ENGINE=InnoDB;
"""

# 1: 주문은 들어가고 이벤트는 빠질 수 있는 스크립트
PLACE = r'''#!/bin/sh
# 사용: place_order.sh 고객 금액   (FAIL=1 이면 이벤트 쓰기 직전에 죽는 상황을 흉내 낸다)
c=$1; a=$2
mariadb shop -e "INSERT INTO orders (customer, amount) VALUES ('$c', $a)"
id=$(mariadb -N shop -e "SELECT MAX(id) FROM orders")
[ "$FAIL" = 1 ] && { echo "crash!"; exit 1; }
mariadb shop -e "INSERT INTO outbox (aggregate_id, type, payload) VALUES ($id, 'OrderPlaced', '{\"customer\":\"$c\",\"amount\":$a}')"
echo "order $id placed"
'''
SQL1 = BASE + "INSERT INTO orders (customer, amount) VALUES ('kim', 12000), ('lee', 8000);\nINSERT INTO outbox (aggregate_id, type, payload) VALUES (1, 'OrderPlaced', '{}'), (2, 'OrderPlaced', '{}');\n"

# 2·3: 보내지 않은 아웃박스 행들
def sql_unsent(n_expr):
    return BASE + f"""INSERT INTO orders (customer, amount) SELECT CONCAT('c', seq), seq * 1000 FROM seq_1_to_{n_expr};
INSERT INTO outbox (aggregate_id, type, payload) SELECT id, IF(id % 4 = 0, 'OrderCancelled', 'OrderPlaced'), CONCAT('{{"order":', id, ',"amount":', amount, '}}') FROM orders ORDER BY id;
"""
RELAY_OLD = r'''#!/bin/sh
# 아웃박스 릴레이(1차 버전): 안 보낸 행을 orders.events 스트림에 넣고 보냄 표시를 한다
R="redis-cli -p 6471"
mariadb -N shop -e "SELECT id, type, payload FROM outbox WHERE sent_at IS NULL ORDER BY id" | while IFS="$(printf '\t')" read -r id type payload; do
  $R XADD orders.events '*' outbox_id "$id" type "$type" payload "$payload" >/dev/null
  [ -f /srv/lab/crash-after ] && [ "$id" = "$(cat /srv/lab/crash-after)" ] && { echo "relay crashed after $id"; exit 1; }
  mariadb shop -e "UPDATE outbox SET sent_at = NOW(3) WHERE id = $id"
done
'''

b = SetBuilder(1110, '트랜잭셔널 아웃박스 손연습: 한 트랜잭션에 쓰기, 릴레이, 다시 보내도 중복 없게, 정리, 키로 파티션, 릴레이 지연',
               '진짜 MariaDB 와 Redis Stream 으로 아웃박스 패턴을 만들어 봅니다. 주문과 이벤트를 한 트랜잭션에 쓰고, 안 보낸 이벤트를 스트림으로 보내는 릴레이를 만들고, '
               '릴레이가 중간에 죽어 다시 보내도 중복이 생기지 않게 고치고, 보낸 행을 정리하고, 주문 id 로 파티션을 골라 순서를 지키고, 릴레이 지연을 잽니다.',
               'linux-db', '메시지 큐', 150, 0, '📮',
               [{"title": "Transactional outbox pattern", "url": "https://microservices.io/patterns/data/transactional-outbox.html"},
                {"title": "Redis XADD (explicit IDs)", "url": "https://redis.io/docs/latest/commands/xadd/"},
                {"title": "MariaDB: START TRANSACTION", "url": "https://mariadb.com/kb/en/start-transaction/"},
                {"title": "Debezium: Outbox Event Router", "url": "https://debezium.io/documentation/reference/stable/transformations/outbox-event-router.html"}], 1110)
b.use_case = 'DB 에 저장한 일과 메시지로 알린 일이 어긋나는 문제(주문은 됐는데 알림이 없음, 알림이 두 번 감)를 아웃박스로 막는 법을 손으로 익혀요.'

b.nt('주문과 이벤트를 한 트랜잭션에 쓰기',
     '`/srv/lab/place_order.sh 고객 금액` 은 주문(orders)을 넣고, 그다음 이벤트를 아웃박스(outbox)에 넣습니다. 그런데 둘 사이에서 죽으면(`FAIL=1` 로 흉내 냄) 주문만 남고 이벤트는 사라집니다. '
     '스크립트를 고쳐 **둘이 함께 들어가거나 둘 다 안 들어가게** 하세요. `FAIL=1` 이면 여전히 실패로 끝나되 아무 행도 남기지 않아야 합니다.',
     '두 INSERT 를 `mariadb` 한 번에 `START TRANSACTION; ...; COMMIT;` 으로 묶습니다. 새 주문 id 는 같은 연결에서 `LAST_INSERT_ID()` 로 받습니다. 죽는 흉내는 COMMIT 전에 두면 됩니다(연결이 끊기면 커밋 안 된 일은 되돌려집니다).',
     "cat > /srv/lab/place_order.sh <<'EOF'\n#!/bin/sh\nc=$1; a=$2\n[ \"$FAIL\" = 1 ] && end='' || end='COMMIT;'    # FAIL=1 이면 COMMIT 전에 끊긴다\n"
     "mariadb shop -e \"START TRANSACTION;\n  INSERT INTO orders (customer, amount) VALUES ('$c', $a);\n  INSERT INTO outbox (aggregate_id, type, payload) VALUES (LAST_INSERT_ID(), 'OrderPlaced', '{\\\"customer\\\":\\\"$c\\\",\\\"amount\\\":$a}');\n  $end\" || exit 1\n"
     "[ \"$FAIL\" = 1 ] && { echo 'crash!'; exit 1; }\necho placed\nEOF\n"
     "FAIL=1 /srv/lab/place_order.sh park 5000; echo rc=$?\n/srv/lab/place_order.sh choi 7000\nmariadb shop -e 'SELECT * FROM orders; SELECT * FROM outbox'\n\n"
     "# 메시지 브로커와 DB 를 한 트랜잭션으로 묶을 수는 없다. 그래서 이벤트를 같은 DB 의 outbox 표에 같이 쓰고, 보내는 일은 릴레이가 따로 한다\n"
     "# COMMIT 없이 연결이 끊기면(오류든 프로세스가 죽든) 열린 트랜잭션은 되돌려진다",
     setup(SQL1, [('place_order.sh', PLACE)]),
     [chk('FAIL=1 이면 실패로 끝나고 아무 행도 남지 않는다',
          'grep -Eiq "START TRANSACTION|BEGIN" /srv/lab/place_order.sh || exit 1; o=' + q('SELECT COUNT(*) FROM orders') + '; e=' + q('SELECT COUNT(*) FROM outbox') + '; ! FAIL=1 /srv/lab/place_order.sh probe1 111 >/dev/null 2>&1 && '
          '[ ' + q('SELECT COUNT(*) FROM orders') + ' = "$o" ] && [ ' + q('SELECT COUNT(*) FROM outbox') + ' = "$e" ]'),
      chk('정상이면 주문과 그 주문의 이벤트가 함께 들어간다',
          't=$(date +%N | cut -c1-6); /srv/lab/place_order.sh "p$t" 222 >/dev/null 2>&1 && id=' + q("SELECT id FROM orders WHERE customer = CONCAT('p', '$t')") + ' && [ -n "$id" ] && '
          '[ ' + q("SELECT COUNT(*) FROM outbox WHERE aggregate_id = '$id' AND type = 'OrderPlaced'") + ' = 1 ]')])

N2 = "@N@"
S2 = (DBUP + "; " + RUP + "; rm -rf /srv/lab /tmp/*.txt /srv/.lab*; mkdir -p /srv/lab; n=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 20 + 15 )); "
      + put('/srv/.lab.sql', sql_unsent(N2)) + "; sed -i \"s/@N@/$n/\" /srv/.lab.sql; mariadb < /srv/.lab.sql; rm -f /srv/.lab.sql")
b.nt('안 보낸 이벤트를 스트림으로 보내는 릴레이 만들기',
     '`shop.outbox` 에 아직 보내지 않은(`sent_at` 이 NULL) 이벤트가 쌓여 있습니다. 이것을 Redis(포트 6471) 스트림 `orders.events` 로 보내는 릴레이 `/srv/lab/relay.sh` 를 쓰고 한 번 돌리세요.\n\n'
     '- 아웃박스 id 순서대로 보낸다. 스트림 항목의 필드는 `outbox_id`·`type`·`payload`\n- 보낸 행은 `sent_at` 에 보낸 시각을 적는다\n- 다시 돌려도 이미 보낸 행은 또 보내지 않는다(채점에서 한 번 더 돌립니다)',
     '`mariadb -N shop -e "SELECT id, type, payload FROM outbox WHERE sent_at IS NULL ORDER BY id"` 의 줄을 `while IFS=탭 read -r id type payload` 로 읽어 `redis-cli -p 6471 XADD orders.events \'*\' outbox_id "$id" type "$type" payload "$payload"` 하고, 그다음 `UPDATE outbox SET sent_at = NOW(3) WHERE id = $id`.',
     "cat > /srv/lab/relay.sh <<'EOF'\n" + ''.join(l + '\n' for l in RELAY_OLD.splitlines() if 'crash-after' not in l) + "EOF\nchmod +x /srv/lab/relay.sh\n/srv/lab/relay.sh\n"
     f"{R} XLEN orders.events\n{R} XRANGE orders.events - + COUNT 3\nmariadb shop -e 'SELECT COUNT(*) FROM outbox WHERE sent_at IS NULL'\n\n"
     "# 보내고 나서 표시한다. 그 사이에 죽으면 다시 돌 때 한 번 더 보낸다(최소 한 번 전달). 받는 쪽은 중복을 견뎌야 한다(다음 실습)\n"
     "# 표시하고 나서 보내면 그 사이에 죽을 때 이벤트를 잃는다. 잃는 것보다 두 번 가는 쪽이 고치기 쉽다",
     S2,
     [chk('모든 행을 아웃박스 id 순서대로 한 번씩 보냈다',
          f'/srv/lab/relay.sh >/dev/null 2>&1; [ ' + q('SELECT COUNT(*) FROM outbox WHERE sent_at IS NULL') + ' = 0 ] && '
          f'[ "$({R} XRANGE orders.events - + 2>/dev/null | grep -A1 "^outbox_id$" | grep -v "^outbox_id$" | grep -v "^--$" | tr "\\n" " ")" = "$(mariadb -N shop -e "SELECT id FROM outbox ORDER BY id" | tr "\\n" " ")" ]'),
      chk('스트림 항목마다 type 과 payload 가 그 행과 같다',
          f'[ "$({R} XRANGE orders.events - + 2>/dev/null | awk \'/^outbox_id$/{{getline; i=$0}} /^type$/{{getline; t=$0}} /^payload$/{{getline; print i "|" t "|" $0}}\')" = "$(mariadb -N shop -e "SELECT CONCAT(id, \'|\', type, \'|\', payload) FROM outbox ORDER BY id")" ]')])

S3 = (DBUP + "; " + RUP + "; rm -rf /srv/lab /tmp/*.txt /srv/.lab*; mkdir -p /srv/lab; n=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 10 + 20 )); k=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 8 + 6 )); "
      + put('/srv/.lab.sql', sql_unsent(N2)) + "; sed -i \"s/@N@/$n/\" /srv/.lab.sql; mariadb < /srv/.lab.sql; rm -f /srv/.lab.sql; "
      + put('/srv/lab/relay.sh', RELAY_OLD) + "; chmod +x /srv/lab/relay.sh; echo $k > /srv/lab/crash-after; /srv/lab/relay.sh >/dev/null 2>&1; "
      + "mariadb shop -e \"UPDATE outbox SET sent_at = NULL WHERE id = $k\"; echo $n > /srv/.lab_n")
b.nt('릴레이가 죽었다 다시 돌아도 중복이 안 생기게',
     '릴레이 `/srv/lab/relay.sh` 가 이벤트 하나를 스트림에 넣은 직후, 보냄 표시를 하기 전에 죽었습니다(`/srv/lab/crash-after` 에 적힌 id). 지금 그대로 다시 돌리면 그 이벤트가 스트림에 두 번 들어갑니다.\n\n'
     '릴레이를 고쳐 **같은 아웃박스 행은 스트림에 한 번만 들어가게** 한 뒤, `crash-after` 파일을 지우고 다시 돌려 남은 이벤트를 모두 보내세요. 스트림에 이미 들어간 항목은 지우지 마세요.',
     '스트림 항목에는 `outbox_id` 필드가 있습니다. 보내기 전에 `XRANGE orders.events - +` 로 이미 들어간 outbox_id 를 읽어 두고, 그 id 는 XADD 하지 않고 보냄 표시만 하게 바꾸세요.',
     "cd /srv/lab\nredis-cli -p 6471 XRANGE orders.events - + | grep -A1 outbox_id | grep -v outbox_id | grep -v -- -- | tail -3\n"
     "cat > relay.sh <<'EOF'\n#!/bin/sh\nR=\"redis-cli -p 6471\"\n"
     "# 이미 스트림에 들어간 outbox_id 목록(옛 자동 ID 항목 포함)\nsent=$($R XRANGE orders.events - + | grep -A1 '^outbox_id$' | grep -v '^outbox_id$' | grep -v '^--$' | tr '\\n' ' ')\n"
     "mariadb -N shop -e \"SELECT id, type, payload FROM outbox WHERE sent_at IS NULL ORDER BY id\" | while IFS=\"$(printf '\\t')\" read -r id type payload; do\n"
     "  case \" $sent \" in *\" $id \"*) ;; *) $R XADD orders.events '*' outbox_id \"$id\" type \"$type\" payload \"$payload\" >/dev/null ;; esac\n"
     "  mariadb shop -e \"UPDATE outbox SET sent_at = NOW(3) WHERE id = $id\"\ndone\nEOF\nrm -f crash-after\n./relay.sh\n"
     "redis-cli -p 6471 XRANGE orders.events - + | grep -A1 '^outbox_id$' | grep -v '^outbox_id$' | grep -v -- -- | sort -n | uniq -d    # 비어 있어야 한다\n\n"
     "# 처음부터 스트림 ID 를 아웃박스 id 로 정해 두면(XADD orders.events \"$id-0\") Redis 가 마지막 ID 이하를 모두 거부한다. 그 오류는 '이미 보냄' 으로 보고 표시만 한다(자동 ID 항목이 이미 있는 스트림에서는 쓸 수 없다)\n"
     "# Kafka 의 멱등 프로듀서도 한 프로듀서 세션 안의 재시도 중복만 막는다. 릴레이를 다시 시작한 뒤의 재전송은 받는 쪽이 이벤트의 아웃박스 id 로 걸러 낸다",
     S3,
     [chk('스트림에 아웃박스 id 가 모두, 한 번씩만 있다',
          f'[ "$({R} XRANGE orders.events - + 2>/dev/null | grep -A1 "^outbox_id$" | grep -v "^outbox_id$" | grep -v "^--$" | sort -n | tr "\\n" " ")" = "$(seq 1 $(cat /srv/.lab_n) | tr "\\n" " ")" ]'),
      chk('모두 보냄 표시가 됐고, 한 번 더 돌려도 늘지 않는다',
          f'[ ! -f /srv/lab/crash-after ] && n=$({R} XLEN orders.events); /srv/lab/relay.sh >/dev/null 2>&1; [ "$({R} XLEN orders.events)" = "$n" ] && [ ' + q('SELECT COUNT(*) FROM outbox WHERE sent_at IS NULL') + ' = 0 ]')])

SQL4 = BASE + """INSERT INTO outbox (aggregate_id, type, payload, created_at, sent_at)
  SELECT seq, 'OrderPlaced', '{}', c, c + INTERVAL 1 SECOND
  FROM (SELECT seq, NOW(3) - INTERVAL (m + IF(m BETWEEN 9720 AND 10440, 1440, 0)) MINUTE c FROM (SELECT seq, (seq * 37 % 1440) * 30 m FROM seq_1_to_3000) a) t;
UPDATE outbox SET sent_at = NULL WHERE id % 97 = 0;
CREATE TABLE expected AS SELECT id FROM outbox WHERE sent_at IS NULL OR created_at >= NOW() - INTERVAL 7 DAY;
"""
b.nt('보낸 아웃박스 행 정리하기',
     '`shop.outbox` 가 계속 커집니다. **보낸 지(sent_at) 7일이 넘은 행만** 지우세요. 아직 보내지 않은 행(`sent_at` 이 NULL)은 아무리 오래됐어도 남겨야 합니다(릴레이가 아직 못 보낸 이벤트입니다). 운영 DB 라면 한 번에 지우지 말고 1000행 이하씩 나눠 지우는 것이 좋습니다(풀이처럼).',
     '조건은 `sent_at IS NOT NULL AND sent_at < NOW() - INTERVAL 7 DAY`. `DELETE ... LIMIT 1000` 을 `ROW_COUNT()` 가 0 이 될 때까지 되풀이합니다.',
     "mariadb shop -e 'SELECT COUNT(*), SUM(sent_at IS NULL) FROM outbox'\n"
     "while :; do\n  n=$(mariadb -N shop -e 'DELETE FROM outbox WHERE sent_at IS NOT NULL AND sent_at < NOW() - INTERVAL 7 DAY LIMIT 1000; SELECT ROW_COUNT()')\n  echo deleted $n; [ \"$n\" = 0 ] && break\ndone\n"
     "mariadb shop -e 'SELECT COUNT(*), SUM(sent_at IS NULL), MIN(created_at) FROM outbox'\n\n"
     "# 큰 DELETE 한 번은 긴 트랜잭션·락·복제 지연을 만든다. 나눠 지우면 그 사이에 다른 쓰기가 끼어들 수 있다\n"
     "# 못 보낸 행이 오래 남아 있다면 릴레이가 막혀 있다는 신호다. 지우기 전에 이유를 본다",
     setup(SQL4),
     [chk('남은 행이 정확히 "안 보냈거나 7일 안" 인 행이다',
          '[ ' + q('SELECT COUNT(*) FROM outbox') + ' = ' + q('SELECT COUNT(*) FROM expected') + ' ] && [ ' + q('SELECT COUNT(*) FROM expected e LEFT JOIN outbox o USING (id) WHERE o.id IS NULL') + ' = 0 ]')])

SQL5 = BASE + """CREATE TABLE published (stream VARCHAR(20) NOT NULL, outbox_id INT NOT NULL, aggregate_id INT NOT NULL) ENGINE=InnoDB;
INSERT INTO outbox (aggregate_id, type, payload) SELECT 1000 + seq * 13 % 37, ELT(seq % 3 + 1, 'OrderPlaced', 'OrderPaid', 'OrderShipped'), '{}' FROM seq_1_to_60;
INSERT INTO published SELECT CONCAT('orders.p', CRC32(aggregate_id) % 3), id, aggregate_id FROM outbox;
UPDATE published SET stream = CONCAT('orders.p', (CRC32(aggregate_id) + 1) % 3) WHERE outbox_id IN (@B@);
CREATE TABLE expected AS SELECT outbox_id FROM published WHERE outbox_id IN (@B@);
"""
S5 = (DBUP + "; " + RUP + "; rm -rf /srv/lab /tmp/*.txt /srv/.lab*; mkdir -p /srv/lab; "
      "b=$(for i in 1 2 3 4; do echo $(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 60 + 1 )); done | sort -nu | tr '\\n' ',' | sed 's/,$//'); "
      + put('/srv/.lab.sql', SQL5) + "; sed -i \"s/@B@/$b/g\" /srv/.lab.sql; mariadb < /srv/.lab.sql; rm -f /srv/.lab.sql")
b.nt('주문 id 로 파티션을 골라 순서 지키기',
     '이벤트를 스트림 셋(`orders.p0`·`p1`·`p2`)에 나눠 보냅니다. 같은 주문의 이벤트가 순서대로 처리되려면 **같은 주문은 늘 같은 스트림**으로 가야 하고, 규칙은 `p(CRC32(주문id) % 3)` 입니다. '
     '보낸 기록 `shop.published`(stream·outbox_id·aggregate_id)에서 규칙과 다른 스트림으로 간 이벤트의 `outbox_id` 를 한 줄에 하나씩, 작은 것부터 `/tmp/misrouted.txt` 에 쓰세요.',
     'MariaDB 에는 `CRC32()` 함수가 있습니다. `CONCAT(\'orders.p\', CRC32(aggregate_id) % 3)` 와 `stream` 을 비교하세요.',
     "mariadb -N shop -e \"SELECT outbox_id FROM published WHERE stream <> CONCAT('orders.p', CRC32(aggregate_id) % 3) ORDER BY outbox_id\" > /tmp/misrouted.txt\ncat /tmp/misrouted.txt\n\n"
     "# Kafka 도 같은 방식이다. 메시지 키를 해시해 파티션을 고르고, 한 파티션 안에서만 순서가 지켜진다\n"
     "# 파티션 수를 바꾸면 같은 키가 다른 파티션으로 가므로, 바꾸는 순간 순서가 깨질 수 있다",
     S5,
     [chk('잘못 간 이벤트를 모두, 그것만 적었다',
          '[ "$(grep . /tmp/misrouted.txt 2>/dev/null | tr -d " \\t" | tr "\\n" " ")" = "$(mariadb -N shop -e "SELECT outbox_id FROM expected ORDER BY outbox_id" | tr "\\n" " ")" ]')])

SQL6 = BASE + """INSERT INTO outbox (aggregate_id, type, payload, created_at, sent_at)
  SELECT seq, 'OrderPlaced', '{}', c, c + INTERVAL (seq * 7 % 900) * 10000 MICROSECOND
  FROM (SELECT seq, IF(seq > 140, NOW(3) - INTERVAL (200 - seq) * 20 SECOND, NOW(3) - INTERVAL (230 - seq) MINUTE) c FROM seq_1_to_200) t;
UPDATE outbox SET sent_at = created_at + INTERVAL (40 + @S@) SECOND WHERE id = @W@;
UPDATE outbox SET sent_at = created_at + INTERVAL 95 SECOND WHERE id = 20;
"""
S6 = (DBUP + "; " + RUP + "; rm -rf /srv/lab /tmp/*.txt /srv/.lab*; mkdir -p /srv/lab; "
      "w=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 45 + 150 )); s=$(( $(od -An -tu2 -N2 /dev/urandom | tr -d ' ') % 50 )); "
      + put('/srv/.lab.sql', SQL6) + "; sed -i \"s/@S@/$s/; s/@W@/$w/\" /srv/.lab.sql; mariadb < /srv/.lab.sql; rm -f /srv/.lab.sql; "
      "mariadb -N shop -e \"SELECT id, ROUND(TIMESTAMPDIFF(MICROSECOND, created_at, sent_at) / 1000000, 1) FROM outbox WHERE created_at >= NOW() - INTERVAL 1 HOUR ORDER BY 2 DESC, 1 LIMIT 1\" | tr '\\t' ' ' > /srv/.lab_slow")
b.nt('릴레이 지연 재기',
     '이벤트가 DB 에 쓰이고(`created_at`) 실제로 보내지기까지(`sent_at`) 걸리는 시간이 릴레이 지연입니다. 최근 1시간에 만들어진 이벤트 중 **지연이 가장 길었던 이벤트의 id 와 그 지연(초, 소수 첫째 자리까지)** 을 `id 초` 꼴로 `/tmp/slowest.txt` 에 쓰세요(예: `123 41.5`).',
     '`TIMESTAMPDIFF(MICROSECOND, created_at, sent_at) / 1000000` 이 초 단위 지연입니다. `ROUND(값, 1)`, `WHERE created_at >= NOW() - INTERVAL 1 HOUR`, `ORDER BY ... DESC LIMIT 1`.',
     "mariadb -N shop -e \"SELECT id, ROUND(TIMESTAMPDIFF(MICROSECOND, created_at, sent_at) / 1000000, 1) lag_s FROM outbox\n"
     "  WHERE created_at >= NOW() - INTERVAL 1 HOUR ORDER BY lag_s DESC, id LIMIT 1\" | tr '\\t' ' ' > /tmp/slowest.txt\ncat /tmp/slowest.txt\n\n"
     "# 지연이 길면 받는 쪽이 오래된 상태를 본다. 평소 지연(수백 ms)과 튀는 값을 함께 보고, 튀는 시각의 릴레이 로그·DB 락을 확인한다\n"
     "# 폴링 릴레이는 폴링 간격만큼 지연이 생긴다. binlog 를 읽는 CDC(Debezium 등)는 지연이 더 짧다",
     S6,
     [chk('가장 늦은 이벤트와 지연을 맞게 적었다', '[ -s /srv/.lab_slow ] && [ "$(grep . /tmp/slowest.txt 2>/dev/null | tr -s " \\t" " " | sed "s/ $//")" = "$(cat /srv/.lab_slow)" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 주문과 이벤트를 START TRANSACTION 과 COMMIT 사이에 함께 쓴다. LAST_INSERT_ID() 는 방금 넣은 주문의 id 다.
# FAIL=1 이면 COMMIT 을 빼서, 다 쓰기 전에 끊긴 상황을 만든다. COMMIT 없이 끝나면 DB 가 둘 다 되돌린다
```edit /srv/lab/place_order.sh
 c=$1; a=$2
-mariadb shop -e "INSERT INTO orders (customer, amount) VALUES ('$c', $a)"
-id=$(mariadb -N shop -e "SELECT MAX(id) FROM orders")
+commit='COMMIT;'; [ "$FAIL" = 1 ] && commit=''
+mariadb shop -e "START TRANSACTION;
+  INSERT INTO orders (customer, amount) VALUES ('$c', $a);
+  INSERT INTO outbox (aggregate_id, type, payload) VALUES (LAST_INSERT_ID(), 'OrderPlaced', '{\\"customer\\":\\"$c\\",\\"amount\\":$a}');
+  $commit" || exit 1
 [ "$FAIL" = 1 ] && { echo "crash!"; exit 1; }
-mariadb shop -e "INSERT INTO outbox (aggregate_id, type, payload) VALUES ($id, 'OrderPlaced', '{\\"customer\\":\\"$c\\",\\"amount\\":$a}')"
-echo "order $id placed"
+echo "order placed"
```

FAIL=1 /srv/lab/place_order.sh park 5000; echo rc=$?
/srv/lab/place_order.sh choi 7000
mariadb shop -e 'SELECT * FROM orders; SELECT * FROM outbox'

# 메시지 브로커와 DB 를 한 트랜잭션으로 묶을 수는 없다. 그래서 이벤트를 같은 DB 의 outbox 표에 같이 쓰고, 보내는 일은 릴레이가 따로 한다''',
    3: '''# 죽기 직전에 보낸 id 가 스트림에 이미 들어 있다
cat /srv/lab/crash-after
redis-cli -p 6471 XRANGE orders.events - + | grep -A1 outbox_id | tail -2

# 스트림에서 outbox_id 바로 아랫줄들을 뽑아, 이 id 가 이미 있으면 보내지 않고 표시만 한다
```edit /srv/lab/relay.sh
-  $R XADD orders.events '*' outbox_id "$id" type "$type" payload "$payload" >/dev/null
+  if ! $R XRANGE orders.events - + | grep -A1 '^outbox_id$' | grep -qx "$id"; then
+    $R XADD orders.events '*' outbox_id "$id" type "$type" payload "$payload" >/dev/null
+  fi
```

# 꼭 고친 뒤에 돌린다. 먼저 돌리면 그 이벤트가 스트림에 또 들어간다
rm -f /srv/lab/crash-after; /srv/lab/relay.sh
redis-cli -p 6471 XRANGE orders.events - + | grep -A1 '^outbox_id$' | grep -E '^[0-9]+$' | sort -n | uniq -d    # 비어 있어야 한다

# 처음부터 스트림 ID 를 아웃박스 id 로 정해 두면(XADD orders.events "$id-0") Redis 가 마지막 ID 이하를 모두 거부한다. 그 오류는 '이미 보냄' 으로 보고 표시만 한다(자동 ID 항목이 이미 있는 스트림에서는 쓸 수 없다)
# Kafka 의 멱등 프로듀서도 한 프로듀서 세션 안의 재시도 중복만 막는다. 릴레이를 다시 시작한 뒤의 재전송은 받는 쪽이 이벤트의 아웃박스 id 로 걸러 낸다''',
}, no_run=[3])

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    2: dict(file='/srv/lab/relay.sh', runs=['/srv/lab/relay.sh', "redis-cli -p 6471 XRANGE orders.events - + COUNT 3; mariadb shop -e 'SELECT COUNT(*) FROM outbox WHERE sent_at IS NULL'"], buttons=[], desc=[('보내는 릴레이 `/srv/lab/relay.sh` 를 쓰고 한 번 돌리세요.', '보내는 릴레이 `/srv/lab/relay.sh` 가 쓰다 만 채로 있습니다. TODO 를 모두 채운 뒤에 한 번 돌리세요(보냄 표시 없이 돌리면 같은 이벤트가 또 들어갑니다).')], code=r'''
#!/bin/bash
# 아웃박스 릴레이: 안 보낸 이벤트를 Redis 스트림 orders.events 로 보내고 보냄 표시를 한다
R="redis-cli -p 6471"
sql="SELECT 0 LIMIT 0"
#[ 아직 안 보낸 행의 id, type, payload 를 id 순서대로 고르는 SQL 을 sql 에 담는다
#> sent_at 이 NULL 인 행만 고르므로, 다시 돌려도 보낸 행은 나오지 않는다
sql="SELECT id, type, payload FROM outbox WHERE sent_at IS NULL ORDER BY id"
#]

# 결과의 한 줄(탭으로 나뉨)이 id, type, payload 로 들어온다
mariadb -N shop -e "$sql" | while IFS=$'\t' read -r id type payload; do
  echo "보낼 이벤트 $id"
  #[ 스트림 orders.events 에 필드 outbox_id, type, payload 를 가진 항목을 하나 넣는다($R XADD). 넣지 못하면 1 로 끝낸다
  #> 보내기를 먼저 한다. 실패하면 표시하지 않고 끝내, 다음에 다시 보낸다
  $R XADD orders.events '*' outbox_id "$id" type "$type" payload "$payload" > /dev/null || exit 1
  #]
  #[ 보낸 행의 sent_at 에 지금 시각을 적는다
  #> 보낸 뒤에 표시한다. 순서를 바꾸면 그 사이에 죽을 때 이벤트를 잃는다
  mariadb shop -e "UPDATE outbox SET sent_at = NOW(3) WHERE id = $id"
  #]
done
'''),
})

if __name__ == '__main__':
    preview(b)
