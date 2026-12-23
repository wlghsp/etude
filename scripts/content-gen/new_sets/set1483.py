import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1483: 메시지 큐 단원 150(CDC 와 아웃박스) 실습 — 아웃박스 운영 손연습 3. 단원 150, 세트 1464 뒤에 둔다.
# 근거: 2026-12-18 조정자 지시. 1110 이 한 트랜잭션에 쓰기(죽는 흉내)·릴레이·스트림 쪽 중복 막기·7일 지난 행 나눠 지우기·키로 파티션·지연 재기를,
#   1464 가 MINIMAL binlog·큰 트랜잭션·스키마 변경·GTID·폴링 인덱스·시계 순서·INSERT 후 바로 지우는 아웃박스를 다뤘다.
#   이 세트는 같은 주제(한 트랜잭션, 릴레이, 재시도와 멱등 키, 정리)를 운영에서 실제로 부딪히는 다른 각도로 진짜 MariaDB 에서 해 본다.
# 샌드박스 linux-db(MariaDB 10.6). 브로커는 흉내 스크립트 /srv/lab/publish.sh(보낸 것을 /srv/lab/broker.log 에 남김)이고, 릴레이·소비자는 sh + mariadb 클라이언트다.
#   채점은 학습자가 고친 스크립트를 새 데이터로 실제로 돌려(두 개를 동시에 돌리기, 실패 주입, 중복 배달) 결과 행과 broker.log 를 본다.
# 이 이미지에서 확인한 것(10.6): mariadb 클라이언트는 -e 의 문장 하나가 오류면 거기서 멈추고 끝나며, COMMIT 전에 끝난 트랜잭션은 되돌려진다.
#   CHECK 제약 위반은 ERROR 4025. UPDATE ... SET a = a + 1, b = f(a) 는 왼쪽부터 새 값을 쓴다. AUTO_INCREMENT 번호는 INSERT 때 정해지고 커밋은 나중이라
#   번호가 작은 행이 늦게 보일 수 있다. RANGE COLUMNS 파티션은 ALTER TABLE ... DROP PARTITION 으로 떼어 낸다.
# 비교한 세트: 1110·1464(위), 1123·1202·1207(CDC·Connect·Kafka 트랜잭션), 68·101(퀴즈: 아웃박스가 필요한 이유), 1059(유일 키로 멱등 처리, 다른 분야).
#   겹치지 않게: 1 업무 규칙 오류(재고 부족)로 취소된 주문의 유령 이벤트 막기(1110:1 은 죽는 흉내로 빠진 이벤트), 2 "마지막 보낸 id" 로 고르는 릴레이가
#   늦게 커밋된 행을 영영 건너뜀, 3 릴레이 두 대가 같은 행을 보내지 않게 행 맡기(claim), 4 실패한 행이 뒤를 막지 않게 지수 백오프·재시도 상한,
#   5 소비자 쪽 멱등 키(처리한 이벤트 표와 효과를 한 트랜잭션에, 동시에 두 번 배달), 6 날짜 파티션을 떼어 정리하되 안 보낸 행은 남기기(1110:4 는 DELETE 나눠 지우기).
#   객관식은 실패 행을 건너뛸 때 같은 주문의 순서, 빈칸은 SKIP LOCKED.
# 학습자는 root, 채점은 dash. 기대값은 /var/tmp/.lab_* (위협 모델 안).

L = '/srv/lab'


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


COMMON = r'''set -e
umask 022
cd /
if ! mariadb -e 'select 1' >/dev/null 2>&1; then
  setsid nohup mysqld_safe </dev/null >/dev/null 2>&1 &
  for i in $(seq 1 60); do mariadb -e 'select 1' >/dev/null 2>&1 && break; sleep 0.5; done
fi
rm -rf /srv/lab /tmp/*.txt /var/tmp/.lab_*; mkdir -p /srv/lab
mariadb -e 'DROP DATABASE IF EXISTS shop; DROP DATABASE IF EXISTS crm; CREATE DATABASE shop; CREATE DATABASE crm'
'''

OUTBOX = '''CREATE TABLE shop.outbox (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  aggregate_id INT NOT NULL,
  event_type VARCHAR(30) NOT NULL,
  payload VARCHAR(200) NOT NULL,
  created_at DATETIME(3) NOT NULL DEFAULT NOW(3),
  sent_at DATETIME(3) NULL,
  attempts INT NOT NULL DEFAULT 0,
  next_try_at DATETIME(3) NULL,
  last_error VARCHAR(100) NULL,
  claimed_by VARCHAR(20) NULL,
  claimed_at DATETIME(3) NULL,
  KEY (sent_at)
) ENGINE=InnoDB;
'''

PUBLISH = '''#!/bin/sh
# 메시지 브로커로 이벤트 하나를 보낸다(흉내). 사용: publish.sh 이벤트id 내용
# 보낸 것은 /srv/lab/broker.log 에 "이벤트id 내용 보낸릴레이" 로 남는다.
# 내용에 bad 가 있으면 브로커가 늘 거부하고, flaky 가 있으면 처음 한 번만 시간 초과로 실패한다.
id=$1; body=$2
case "$body" in *bad*) echo "broker: rejected $id" >&2; exit 1 ;; esac
case "$body" in *flaky*)
  if [ ! -e /var/tmp/.lab_flaky_$id ]; then : > /var/tmp/.lab_flaky_$id; echo "broker: timeout $id" >&2; exit 1; fi ;;
esac
[ -n "$PUBLISH_DELAY" ] && sleep "$PUBLISH_DELAY"
echo "$id $body ${RELAY_ID:-relay}" >> /srv/lab/broker.log
'''


def setup(body, files=()):
    script = COMMON + ''.join(put(p, t) + f'\nchmod 755 {p}\n' for p, t in files) + body
    return put('/var/tmp/.s.sh', script) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


def sql(q, db='shop'):
    return f'"$(mariadb -N {db} -e "{q}" 2>/dev/null)"'


# 1: 주문·아웃박스·재고를 따로 쓰는 주문 스크립트. 재고가 모자라면 주문만 지워 유령 이벤트가 남는다
PLACE = '''#!/bin/sh
# 주문을 넣는다. 사용: place_order.sh 고객 금액 상품코드 수량
c=$1; a=$2; sku=$3; n=$4
mariadb shop -e "INSERT INTO orders (customer, amount, status) VALUES ('$c', $a, 'placed')"
id=$(mariadb -N shop -e "SELECT MAX(id) FROM orders")
mariadb shop -e "INSERT INTO outbox (aggregate_id, event_type, payload) VALUES ($id, 'OrderPlaced', '{\\"order\\":$id,\\"amount\\":$a}')"
# 재고를 줄인다. 재고가 모자라면(qty 가 0 아래로 가면 CHECK 제약 오류) 주문을 지운다
if ! mariadb shop -e "UPDATE stock SET qty = qty - $n WHERE sku = '$sku'"; then
  mariadb shop -e "DELETE FROM orders WHERE id = $id"
  echo "out of stock: order $id cancelled"; exit 1
fi
echo "order $id placed"
'''
S1 = setup(r'''mariadb shop <<'SQL'
CREATE TABLE orders (id INT AUTO_INCREMENT PRIMARY KEY, customer VARCHAR(30) NOT NULL, amount INT NOT NULL, status VARCHAR(10) NOT NULL) ENGINE=InnoDB;
CREATE TABLE stock (sku VARCHAR(10) PRIMARY KEY, qty INT NOT NULL, CHECK (qty >= 0)) ENGINE=InnoDB;
INSERT INTO stock VALUES ('A1', 5), ('B2', 1), ('C3', 100);
SQL
mariadb <<'SQL'
''' + OUTBOX + r'''SQL
/srv/lab/place_order.sh kim 12000 A1 2 >/dev/null
/srv/lab/place_order.sh lee 30000 B2 3 >/dev/null 2>&1 || true
''', [('/srv/lab/place_order.sh', PLACE)])

# 2: 마지막으로 보낸 id 를 기억해 그 뒤만 고르는 릴레이. 늦게 커밋된 작은 id 를 건너뛰었다
RELAY_POS = '''#!/bin/sh
# 아웃박스 릴레이: 안 보낸 이벤트를 id 순서로 브로커에 보내고 보낸 표시를 한다. 한 번 돌고 끝난다. 사용: relay.sh
cd /srv/lab
last=$(cat relay.pos 2>/dev/null || echo 0)
mariadb -N shop -e "SELECT id, payload FROM outbox WHERE id > $last ORDER BY id" > /tmp/.relay.$$
while read -r id payload; do
  ./publish.sh "$id" "$payload" || exit 1
  mariadb shop -e "UPDATE outbox SET sent_at = NOW(3) WHERE id = $id"
  echo "$id" > relay.pos
done < /tmp/.relay.$$
rm -f /tmp/.relay.$$
'''
S2 = setup(r'''mariadb <<'SQL'
''' + OUTBOX + r'''SQL
: > /srv/lab/broker.log
mariadb shop -e "INSERT INTO outbox (aggregate_id, event_type, payload) VALUES (11,'OrderPlaced','{\"order\":11}'),(12,'OrderPlaced','{\"order\":12}'),(13,'OrderPaid','{\"order\":11}')"
# 결제 트랜잭션이 아웃박스 행을 넣고 2초 동안 커밋하지 않는다. 그사이 다른 주문이 커밋되고 릴레이가 돈다
mariadb shop -e "START TRANSACTION; INSERT INTO outbox (aggregate_id, event_type, payload) VALUES (14,'OrderPaid','{\"order\":14}'); DO SLEEP(2); COMMIT" &
p=$!
sleep 0.5
mariadb shop -e "INSERT INTO outbox (aggregate_id, event_type, payload) VALUES (15,'OrderPlaced','{\"order\":15}')"
/srv/lab/relay.sh
wait $p
/srv/lab/relay.sh
mariadb -N shop -e "SELECT id FROM outbox WHERE sent_at IS NULL" > /var/tmp/.lab_missed
[ "$(wc -l < /var/tmp/.lab_missed)" = 1 ]
''', [('/srv/lab/relay.sh', RELAY_POS), ('/srv/lab/publish.sh', PUBLISH)])

# 3·4 의 출발점: sent_at 으로 고르는 릴레이(2 번을 고친 꼴)
RELAY = '''#!/bin/sh
# 아웃박스 릴레이: 안 보낸 이벤트를 id 순서로 브로커에 보내고 보낸 표시를 한다. 한 번 돌고 끝난다. 사용: relay.sh
# 보낸 쪽 이름은 환경 변수 RELAY_ID (없으면 relay)
cd /srv/lab
mariadb -N shop -e "SELECT id, payload FROM outbox WHERE sent_at IS NULL ORDER BY id" > /tmp/.relay.$$
while read -r id payload; do
  ./publish.sh "$id" "$payload" || exit 1
  mariadb shop -e "UPDATE outbox SET sent_at = NOW(3) WHERE id = $id"
done < /tmp/.relay.$$
rm -f /tmp/.relay.$$
'''
S3 = setup(r'''mariadb <<'SQL'
''' + OUTBOX + r'''SQL
: > /srv/lab/broker.log
mariadb shop -e "INSERT INTO outbox (aggregate_id, event_type, payload) SELECT seq, 'OrderPlaced', CONCAT('{\"order\":', seq, '}') FROM seq_1_to_40"
cd /srv/lab
RELAY_ID=relay-a PUBLISH_DELAY=0.03 ./relay.sh & p1=$!
RELAY_ID=relay-b PUBLISH_DELAY=0.03 ./relay.sh & p2=$!
wait $p1 $p2
[ "$(cut -d' ' -f1 broker.log | sort | uniq -d | wc -l)" -gt 0 ]
''', [('/srv/lab/relay.sh', RELAY), ('/srv/lab/publish.sh', PUBLISH)])

# 4: 브로커가 늘 거부하는 이벤트 하나가 맨 앞에서 뒤를 모두 막는다
S4 = setup(r'''mariadb <<'SQL'
''' + OUTBOX + r'''SQL
: > /srv/lab/broker.log
mariadb shop -e "INSERT INTO outbox (aggregate_id, event_type, payload) VALUES (21,'OrderPlaced','{\"order\":21}'),(22,'OrderPlaced','{\"order\":22,\"coupon\":\"bad-code\"}'),
  (23,'OrderPlaced','{\"order\":23}'),(24,'OrderPlaced','{\"order\":24}'),(25,'OrderPaid','{\"order\":23}')"
/srv/lab/relay.sh 2>/dev/null || true
/srv/lab/relay.sh 2>/dev/null || true
[ "$(mariadb -N shop -e 'SELECT COUNT(*) FROM outbox WHERE sent_at IS NULL')" = 4 ]
''', [('/srv/lab/relay.sh', RELAY), ('/srv/lab/publish.sh', PUBLISH)])

# 5: 포인트 적립 소비자. 같은 이벤트가 두 번 오면 두 번 적립한다
APPLY = '''#!/bin/sh
# 포인트 적립 소비자: 받은 이벤트 파일을 읽어 고객 포인트를 더한다. 사용: points_consumer.sh 이벤트파일
# 이벤트 한 줄: 이벤트id 고객 포인트   (브로커는 적어도 한 번 배달하므로 같은 이벤트가 다시 올 수 있다)
while read -r eid cust pts; do
  [ -n "$eid" ] || continue
  mariadb crm -e "INSERT INTO points (customer, pts) VALUES ('$cust', $pts) ON DUPLICATE KEY UPDATE pts = pts + $pts"
done < "$1"
'''
S5 = setup(r'''mariadb crm <<'SQL'
CREATE TABLE points (customer VARCHAR(30) PRIMARY KEY, pts INT NOT NULL) ENGINE=InnoDB;
CREATE TABLE processed_events (event_id VARCHAR(40) PRIMARY KEY, processed_at DATETIME(3) NOT NULL DEFAULT NOW(3)) ENGINE=InnoDB;
SQL
cat > /srv/lab/events-1.txt <<'EOF'
evt-1001 kim 100
evt-1002 lee 50
evt-1003 kim 30
EOF
cat > /srv/lab/events-2.txt <<'EOF'
evt-1003 kim 30
evt-1004 park 70
evt-1002 lee 50
EOF
/srv/lab/points_consumer.sh /srv/lab/events-1.txt; /srv/lab/points_consumer.sh /srv/lab/events-2.txt
''', [('/srv/lab/points_consumer.sh', APPLY)])

# 6: 날짜 파티션 아웃박스. 기준 날짜 전 파티션을 떼어 내되 안 보낸 행은 남긴다
S6 = setup(r'''T0=$(date -u +%s); D() { date -u -d @$(( T0 - $1 * 86400 )) +%Y-%m-%d; }; P() { date -u -d @$(( T0 - $1 * 86400 )) +%Y%m%d; }
parts=""
for k in 9 8 7 6 5 4 3 2 1 0; do parts="$parts PARTITION p$(P $k) VALUES LESS THAN ('$(D $(( k - 1 )))'),"; done
mariadb shop -e "CREATE TABLE outbox (id BIGINT AUTO_INCREMENT, aggregate_id INT NOT NULL, payload VARCHAR(200) NOT NULL, created_at DATETIME(3) NOT NULL,
  sent_at DATETIME(3) NULL, PRIMARY KEY (id, created_at)) ENGINE=InnoDB
  PARTITION BY RANGE COLUMNS(created_at) (${parts} PARTITION pmax VALUES LESS THAN (MAXVALUE))"
# 하루에 120건씩. 보낸 시각은 만든 뒤 몇 초. 한 옛 날짜에는 끝내 못 보낸 행이 둘 있다
K=$(( 6 + RANDOM % 3 ))
for k in 9 8 7 6 5 4 3 2 1 0; do
  mariadb shop -e "INSERT INTO outbox (aggregate_id, payload, created_at, sent_at)
    SELECT seq, CONCAT('{\"order\":', seq, '}'), TIMESTAMP('$(D $k)') + INTERVAL seq * 7 MINUTE, TIMESTAMP('$(D $k)') + INTERVAL seq * 7 MINUTE + INTERVAL 3 SECOND FROM seq_1_to_120"
done
mariadb shop -e "UPDATE outbox SET sent_at = NULL WHERE created_at >= '$(D $K)' AND created_at < '$(D $(( K - 1 )))' AND aggregate_id IN (17, 88)"
mariadb shop -e "UPDATE outbox SET sent_at = NULL WHERE created_at >= '$(D 0)' AND aggregate_id > 110"
C=$(D 4)
echo "$C" > /var/tmp/.lab_cut
# 남아야 할 파티션: 기준 날짜 이후 + 못 보낸 행이 있는 옛 파티션
{ for k in 4 3 2 1 0; do echo p$(P $k); done; echo p$(P $K); echo pmax; } | sort > /var/tmp/.lab_parts
mariadb -N shop -e "SELECT id FROM outbox WHERE sent_at IS NULL ORDER BY id" > /var/tmp/.lab_unsent
mariadb -N shop -e "SELECT COUNT(*) FROM outbox WHERE created_at >= '$C'" > /var/tmp/.lab_newer
cat > /srv/lab/ticket.txt <<EOF
[정리 요청] shop.outbox 가 너무 큽니다. $C 0시(UTC) 전에 만든 행은 더 이상 필요 없습니다.
- 행을 DELETE 하지 말고 날짜 파티션을 통째로 떼어 내 주세요(큰 표에서 DELETE 는 오래 걸리고 잠금·undo 가 큽니다).
- 단, 아직 보내지 않은(sent_at 이 NULL) 행은 지우면 안 됩니다. 그런 행이 든 파티션은 남겨 두고, 그 파티션의 보낸 행만 지우세요.
- $C 이후 데이터는 건드리지 않습니다.
EOF
''')

b = SetBuilder(1483, '아웃박스 운영 손연습: 취소된 주문의 유령 이벤트, 늦게 커밋된 행을 건너뛰는 릴레이, 릴레이 두 대의 중복, 뒤를 막는 실패 행과 백오프, 소비자 쪽 멱등 키, 파티션으로 정리',
               '트랜잭셔널 아웃박스를 운영하다 실제로 부딪히는 일을 진짜 MariaDB 와 셸 스크립트로 고칩니다. 업무 규칙 오류로 취소된 주문의 이벤트가 나가지 않게 한 트랜잭션으로 묶고, '
               '마지막 보낸 번호로 고르는 릴레이가 늦게 커밋된 행을 영영 놓치는 문제, 릴레이 두 대가 같은 행을 보내는 문제, 실패한 행 하나가 뒤를 모두 막는 문제를 고칩니다. '
               '받는 쪽에서는 같은 이벤트가 다시 와도 한 번만 반영되게 멱등 키를 두고, 커진 아웃박스는 날짜 파티션을 떼어 정리합니다. '
               '채점은 고친 스크립트를 새 데이터로 실제로 돌려 봅니다(동시에 두 개, 실패 주입, 중복 배달).',
               'linux-db', '메시지 큐', 150, 133, '🔁',
               [{"title": "microservices.io: Transactional outbox", "url": "https://microservices.io/patterns/data/transactional-outbox.html"},
                {"title": "microservices.io: Idempotent consumer", "url": "https://microservices.io/patterns/communication-style/idempotent-consumer.html"},
                {"title": "MariaDB: SELECT ... SKIP LOCKED", "url": "https://mariadb.com/kb/en/select/#skip-locked"},
                {"title": "MariaDB: Partition maintenance (DROP PARTITION)", "url": "https://mariadb.com/kb/en/partition-maintenance/"},
                {"title": "MariaDB: BEGIN ... END / transactions", "url": "https://mariadb.com/kb/en/start-transaction/"}], 1483)
b.use_case = '아웃박스 릴레이를 여러 대로 돌려도 빠짐·중복 없이 보내고, 실패를 백오프로 다시 보내며, 받는 쪽은 멱등 키로 한 번만 반영하고, 큰 아웃박스를 파티션으로 정리할 수 있어요.'

# 1
b.nt('취소된 주문의 유령 이벤트 막기',
     f'주문 스크립트 `{L}/place_order.sh 고객 금액 상품코드 수량` 은 주문(`orders`), 이벤트(`outbox` 의 OrderPlaced), 재고(`stock`)를 **각각 따로** 씁니다. '
     '재고가 모자라면(재고 표의 CHECK 제약이 거부) 주문만 지우고 끝나서, 이미 들어간 OrderPlaced 이벤트가 남아 릴레이가 **없는 주문의 이벤트**를 내보냅니다. '
     '`SELECT * FROM shop.outbox` 와 `SELECT * FROM shop.orders` 를 비교해 보세요.\n\n'
     '1. 스크립트를 고쳐, 주문·이벤트·재고 줄이기가 **모두 되거나 모두 안 되게** 하세요. 재고가 모자라면 실패(0 이 아닌 종료 코드)로 끝나고 아무 행도 남기지 않아야 합니다.\n'
     '2. 이벤트의 `aggregate_id` 와 payload 의 주문 번호는 방금 넣은 주문의 id 여야 합니다(다른 주문이 동시에 들어와도).\n'
     '3. 이미 남아 있는 유령 이벤트(없는 주문을 가리키는 OrderPlaced)는 지우세요.\n\n'
     '채점은 고친 스크립트로 재고가 넉넉한 주문과 모자란 주문을 넣어 봅니다.',
     '`mariadb shop -e "START TRANSACTION; ...; ...; COMMIT;"` 처럼 한 번의 연결에 묶으면, 중간 문장이 오류일 때 클라이언트가 거기서 멈추고 커밋 없이 끝나 모두 되돌려집니다. '
     '방금 넣은 주문 id 는 같은 연결의 `LAST_INSERT_ID()` 로 얻습니다(`MAX(id)` 는 다른 연결의 주문을 집을 수 있습니다).',
     f"mariadb shop -e 'SELECT * FROM orders; SELECT id, aggregate_id, payload FROM outbox'\n"
     f"cat > {L}/place_order.sh <<'EOF'\n"
     "#!/bin/sh\n# 주문을 넣는다. 사용: place_order.sh 고객 금액 상품코드 수량\nc=$1; a=$2; sku=$3; n=$4\n"
     "mariadb shop -e \"START TRANSACTION;\n"
     "INSERT INTO orders (customer, amount, status) VALUES ('$c', $a, 'placed');\n"
     "SET @id = LAST_INSERT_ID();\n"
     "INSERT INTO outbox (aggregate_id, event_type, payload) VALUES (@id, 'OrderPlaced', CONCAT('{\\\"order\\\":', @id, ',\\\"amount\\\":$a}'));\n"
     "UPDATE stock SET qty = qty - $n WHERE sku = '$sku';\n"
     "COMMIT;\" || { echo 'order failed, nothing written'; exit 1; }\n"
     "echo 'order placed'\nEOF\n"
     "mariadb shop -e \"DELETE o FROM outbox o LEFT JOIN orders r ON r.id = o.aggregate_id WHERE o.event_type = 'OrderPlaced' AND r.id IS NULL\"\n"
     f"{L}/place_order.sh choi 5000 B2 9; echo rc=$?\n"
     "mariadb shop -e 'SELECT * FROM orders; SELECT id, aggregate_id, payload FROM outbox; SELECT * FROM stock'\n\n"
     "# 세 쓰기를 한 트랜잭션에 묶으면 재고 오류(CHECK 위반)에서 클라이언트가 멈추고 커밋 없이 끝나 주문·이벤트도 함께 되돌려진다.\n"
     "# 나중에 지워 '보상' 하는 방식은 그 사이에 릴레이가 이벤트를 이미 보낼 수 있다. 이벤트는 업무 행과 같은 커밋에만 들어가야 한다",
     S1,
     [chk('남아 있던 유령 이벤트가 없다',
          '[ ' + sql("SELECT COUNT(*) FROM outbox o LEFT JOIN orders r ON r.id = o.aggregate_id WHERE r.id IS NULL") + ' = 0 ] && [ ' + sql("SELECT COUNT(*) FROM outbox") + ' -ge 1 ]'),
      chk('재고가 모자란 주문은 실패로 끝나고 아무 행도 남기지 않는다',
          'o=' + sql("SELECT COUNT(*) FROM orders") + '; e=' + sql("SELECT COUNT(*) FROM outbox") + '; s=' + sql("SELECT qty FROM stock WHERE sku='C3'") + '; '
          '! /srv/lab/place_order.sh probe 777 C3 1000 >/dev/null 2>&1 && [ ' + sql("SELECT COUNT(*) FROM orders") + ' = "$o" ] && '
          '[ ' + sql("SELECT COUNT(*) FROM outbox") + ' = "$e" ] && [ ' + sql("SELECT qty FROM stock WHERE sku='C3'") + ' = "$s" ]'),
      chk('재고가 넉넉한 주문은 주문·이벤트·재고가 함께 들어가고 이벤트가 그 주문을 가리킨다',
          's=' + sql("SELECT qty FROM stock WHERE sku='C3'") + '; m=' + sql("SELECT COALESCE(MAX(id),0) FROM orders") + '; '
          '/srv/lab/place_order.sh probe2 4321 C3 2 >/dev/null 2>&1 && id=' + sql("SELECT id FROM orders WHERE customer='probe2' ORDER BY id DESC LIMIT 1") + ' && [ -n "$id" ] && [ "$id" -gt "$m" ] && '
          '[ ' + sql("SELECT qty FROM stock WHERE sku='C3'") + ' = $(( s - 2 )) ] && '
          '[ ' + sql("SELECT COUNT(*) FROM outbox WHERE aggregate_id = $id AND event_type = 'OrderPlaced' AND payload LIKE CONCAT('%\\\"order\\\":', $id, '%')") + ' = 1 ]'),
      chk('재고 줄이기가 기다리는 동안 이벤트가 먼저 보이지 않는다(커밋과 함께 보인다)',
          'm=' + sql("SELECT COALESCE(MAX(id),0) FROM outbox") + '; '
          'mariadb shop -e "START TRANSACTION; SELECT qty FROM stock WHERE sku=\'C3\' FOR UPDATE; DO SLEEP(4); COMMIT" >/dev/null 2>&1 & l=$!; sleep 0.7; '
          'timeout 15 /srv/lab/place_order.sh probe3 1111 C3 1 >/dev/null 2>&1 & q=$!; seen=0; '
          'for i in 1 2 3 4 5 6; do sleep 0.4; [ ' + sql("SELECT COUNT(*) FROM outbox WHERE id > $m") + ' = 0 ] || seen=1; done; '
          'wait $l; wait $q; rc=$?; [ $seen = 0 ] && [ $rc = 0 ] && [ ' + sql("SELECT COUNT(*) FROM outbox WHERE id > $m") + ' = 1 ]')])

# 2
RUN2 = ('mariadb shop -e "INSERT INTO outbox (aggregate_id, event_type, payload) VALUES (901, \'Probe\', \'{\\"probe\\":1}\')"; '
        'mariadb shop -e "START TRANSACTION; INSERT INTO outbox (aggregate_id, event_type, payload) VALUES (902, \'Probe\', \'{\\"probe\\":2}\'); DO SLEEP(2); COMMIT" & p=$!; '
        'sleep 0.5; mariadb shop -e "INSERT INTO outbox (aggregate_id, event_type, payload) VALUES (903, \'Probe\', \'{\\"probe\\":3}\')"; '
        '/srv/lab/relay.sh >/dev/null 2>&1; wait $p; /srv/lab/relay.sh >/dev/null 2>&1; ')
b.nt('늦게 커밋된 행을 영영 건너뛰는 릴레이',
     f'릴레이 `{L}/relay.sh` 는 마지막으로 보낸 아웃박스 id 를 `{L}/relay.pos` 에 적어 두고, 다음에는 **그보다 큰 id** 만 고릅니다. '
     f'그런데 보낸 기록(`{L}/broker.log`)을 보면 이벤트 하나가 빠졌고, 그 행은 `sent_at` 이 NULL 인 채 남아 있습니다.\n\n'
     '1. 왜 빠졌는지 확인하세요. 아웃박스 id(AUTO_INCREMENT)는 INSERT 할 때 정해지지만, 그 행이 다른 연결에 보이는 것은 **커밋한 뒤**입니다.\n'
     '2. 릴레이를 고쳐 **아직 안 보낸 행을 빠짐없이, 한 번씩** 보내게 하고, 한 번 돌려 빠진 이벤트를 보내세요. 이미 보낸 이벤트를 다시 보내면 안 됩니다.\n\n'
     '채점은 오래 걸리는 트랜잭션이 끼어 있는 상황을 다시 만들어 릴레이를 두 번 돌려 봅니다.',
     '"어디까지 보냈나" 를 번호 하나로 기억하면, 그 번호보다 작은데 늦게 보이게 된 행은 다시 보지 않습니다. 번호 대신 행마다 남는 표시로 고를 방법을 찾아보세요.',
     f"cat {L}/broker.log; cat {L}/relay.pos\n"
     "mariadb shop -e 'SELECT id, aggregate_id, created_at, sent_at FROM outbox ORDER BY id'\n"
     f"sed -i 's/WHERE id > $last ORDER BY id/WHERE sent_at IS NULL ORDER BY id/; /relay.pos/d' {L}/relay.sh\n"
     f"cat {L}/relay.sh\n{L}/relay.sh\ncat {L}/broker.log\n\n"
     "# AUTO_INCREMENT 는 INSERT 순서로 번호를 주지만 커밋 순서는 다르다. 긴 트랜잭션의 작은 번호는 큰 번호보다 늦게 보인다.\n"
     "# 그래서 '마지막 번호보다 큰 것' 은 늦게 커밋된 행을 영영 놓친다. 행마다 보냄 표시를 두고 '아직 안 보낸 것' 을 고르면 빠지지 않는다",
     S2,
     [chk('빠졌던 이벤트가 한 번 보내졌고 보낸 표시가 있다',
          'm=$(cat /var/tmp/.lab_missed) && [ -n "$m" ] && [ "$(awk -v m=$m \'$1 == m\' /srv/lab/broker.log | wc -l)" = 1 ] && [ ' + sql("SELECT COUNT(*) FROM outbox WHERE id = $m AND sent_at IS NOT NULL") + ' = 1 ]'),
      chk('늦게 커밋되는 행이 끼어도 모두 한 번씩 보내고, 이미 보낸 것은 다시 보내지 않는다',
          'u=' + sql("SELECT COUNT(*) FROM outbox WHERE sent_at IS NULL") + '; k=$(wc -l < /srv/lab/broker.log); '
          + RUN2 + 'tail -n +$(( k + 1 )) /srv/lab/broker.log > /var/tmp/.lab_new; [ ' + sql("SELECT COUNT(*) FROM outbox WHERE sent_at IS NULL") + ' = 0 ] && '
          '[ "$(grep probe /var/tmp/.lab_new | cut -d" " -f1 | sort -u | wc -l)" = 3 ] && [ "$(grep -c probe /var/tmp/.lab_new)" = 3 ] && '
          '[ "$(wc -l < /var/tmp/.lab_new)" = $(( u + 3 )) ]')])

# 3
b.nt('릴레이 두 대가 같은 행을 보내지 않게 행 맡기',
     f'릴레이 `{L}/relay.sh` 를 두 서버에서 함께 돌리기로 했습니다(한 대가 죽어도 이벤트가 나가게). 시험 삼아 두 개를 동시에 돌렸더니(`RELAY_ID` 로 이름을 줌) '
     f'`{L}/broker.log` 에 같은 이벤트가 두 번씩 나갔습니다.\n\n'
     '릴레이를 고쳐 **두 개를 동시에 돌려도 각 이벤트가 한 번만** 나가고, **두 릴레이가 일을 나눠 맡게**(둘 다 몇 건씩은 보냄) 하세요. 서버가 다르니 파일 잠금(flock)으로는 막을 수 없습니다.\n\n'
     '- `shop.outbox` 에는 쓰지 않던 열 `claimed_by`·`claimed_at` 이 있습니다. 한 번의 UPDATE 는 그 자체로 원자적이라, '
     '`UPDATE ... SET claimed_by = 내이름 WHERE 아직 아무도 안 맡은 행 ORDER BY id LIMIT 10` 으로 **먼저 행을 맡고**, 내가 맡은 행만 골라 보내면 겹치지 않습니다. 맡을 행이 없을 때까지 되풀이합니다.\n'
     '- 시험: `cd /srv/lab; : > broker.log; mariadb shop -e "UPDATE outbox SET sent_at = NULL, claimed_by = NULL"` 뒤 '
     '`RELAY_ID=a PUBLISH_DELAY=0.03 ./relay.sh & RELAY_ID=b PUBLISH_DELAY=0.03 ./relay.sh & wait`\n\n'
     '채점은 새 이벤트 60건을 넣고 두 릴레이를 동시에 돌려 봅니다.',
     'SELECT 로 고른 뒤 따로 표시하면 두 릴레이가 같은 행을 고를 틈이 있습니다. "고르기와 맡기" 를 UPDATE 한 문장으로 하고, `ROW_COUNT()` 나 다시 고른 결과가 비면 끝냅니다.',
     f"cat > {L}/relay.sh <<'EOF'\n"
     "#!/bin/sh\n# 아웃박스 릴레이: 10건씩 행을 맡아 보내고 보낸 표시를 한다. 맡을 행이 없으면 끝난다. 사용: RELAY_ID=이름 relay.sh\n"
     "cd /srv/lab\nme=${RELAY_ID:-relay}-$$\n"
     "while :; do\n"
     "  n=$(mariadb -N shop -e \"UPDATE outbox SET claimed_by = '$me', claimed_at = NOW(3) WHERE sent_at IS NULL AND claimed_by IS NULL ORDER BY id LIMIT 10; SELECT ROW_COUNT()\")\n"
     "  [ \"$n\" -gt 0 ] || break\n"
     "  mariadb -N shop -e \"SELECT id, payload FROM outbox WHERE claimed_by = '$me' AND sent_at IS NULL ORDER BY id\" > /tmp/.relay.$$\n"
     "  while read -r id payload; do\n"
     "    ./publish.sh \"$id\" \"$payload\" || exit 1\n"
     "    mariadb shop -e \"UPDATE outbox SET sent_at = NOW(3) WHERE id = $id\"\n"
     "  done < /tmp/.relay.$$\n"
     "done\nrm -f /tmp/.relay.$$\nEOF\n"
     "cd /srv/lab; : > broker.log; mariadb shop -e 'UPDATE outbox SET sent_at = NULL, claimed_by = NULL'\n"
     "RELAY_ID=a PUBLISH_DELAY=0.03 ./relay.sh & RELAY_ID=b PUBLISH_DELAY=0.03 ./relay.sh & wait\n"
     "cut -d' ' -f1 broker.log | sort | uniq -d | wc -l; cut -d' ' -f3 broker.log | sort | uniq -c\n\n"
     "# 한 UPDATE 문은 고른 행에 잠금을 걸고 바꾸므로 두 릴레이가 같은 행을 맡을 수 없다(먼저 맡은 쪽 커밋 뒤 다른 쪽은 claimed_by 가 차 있어 건너뜀).\n"
     "# 맡은 채 죽은 릴레이의 행은 claimed_at 이 오래된 것을 다시 풀어 주는 정리가 필요하다. 한 연결 안에서는 SELECT ... FOR UPDATE SKIP LOCKED 로도 나눌 수 있다",
     S3,
     [chk('두 릴레이를 동시에 돌리면 새 이벤트 60건이 한 번씩 나가고 둘 다 일했다',
          'cd /srv/lab && : > broker.log && mariadb shop -e "INSERT INTO outbox (aggregate_id, event_type, payload) SELECT 500 + seq, \'Probe\', CONCAT(\'{\\"probe\\":\', seq, \'}\') FROM seq_1_to_60" && '
          '{ RELAY_ID=ra PUBLISH_DELAY=0.03 timeout 12 ./relay.sh >/dev/null 2>&1 & p1=$!; RELAY_ID=rb PUBLISH_DELAY=0.03 timeout 12 ./relay.sh >/dev/null 2>&1 & p2=$!; wait $p1 $p2; } ; '
          '[ "$(grep -c "probe" broker.log)" = 60 ] && [ "$(wc -l < broker.log)" = 60 ] && [ "$(cut -d" " -f1 broker.log | sort | uniq -d | wc -l)" = 0 ] && '
          '[ "$(grep -c " ra" broker.log)" -ge 1 ] && [ "$(grep -c " rb" broker.log)" -ge 1 ] && [ ' + sql("SELECT COUNT(*) FROM outbox WHERE sent_at IS NULL") + ' = 0 ]')])

# 4
RELAY4 = '/srv/lab/relay.sh >/dev/null 2>&1'
b.nt('실패한 행이 뒤를 막지 않게 백오프로 다시 보내기',
     f'릴레이 `{L}/relay.sh` 는 보내다 실패하면 그 자리에서 끝납니다. 그런데 브로커가 **늘 거부하는** 이벤트(쿠폰 코드가 잘못된 주문)가 맨 앞에 있어, 그 뒤 이벤트가 하나도 나가지 못하고 있습니다. '
     '`SELECT id, payload, sent_at, attempts FROM shop.outbox` 와 `bash -x` 로 확인해 보세요.\n\n'
     '릴레이를 고쳐 다음처럼 동작하게 하고, 한 번 돌려 막혀 있던 이벤트를 보내세요.\n'
     '- 보내기에 실패하면 그 행의 `attempts` 를 1 늘리고, `next_try_at` 을 **지금 + 2^attempts 초**(늘린 뒤 값, 1번째 실패면 2초, 2번째면 4초)로, `last_error` 에 이유를 적고 **다음 행으로 넘어갑니다**.\n'
     '- `next_try_at` 이 아직 오지 않은 행과 `attempts` 가 **5 이상**인 행(사람이 볼 행)은 고르지 않습니다.\n'
     '- 보낸 행은 지금처럼 `sent_at` 을 적습니다.\n\n'
     f'채점은 새 이벤트(성공·늘 실패·처음 한 번만 실패·이미 5번 실패)를 넣고 릴레이를 바로 두 번, 2초 남짓 뒤 한 번 더 돌려 봅니다. 브로커 흉내는 `{L}/publish.sh` 입니다.\n\n'
     '이 문제는 막힘만 풉니다. 실패한 행을 건너뛰면 같은 주문의 뒤 이벤트가 앞지를 수 있는데, 순서가 필요할 때는 뒤의 객관식에서 다룹니다.',
     'MariaDB 의 UPDATE 는 SET 을 왼쪽부터 적용해, 앞에서 늘린 열을 뒤의 식이 쓰면 늘린 값이 들어갑니다. 실패했을 때 끝내지 말고 실패를 기록한 뒤 다음 행으로 넘어가게 하세요.',
     f"mariadb shop -e 'SELECT id, payload, sent_at, attempts FROM outbox'\n"
     f"cat > {L}/relay.sh <<'EOF'\n"
     "#!/bin/sh\n# 아웃박스 릴레이: 보낼 때가 된 행을 보내고, 실패하면 백오프로 미룬 뒤 다음 행으로 넘어간다. 사용: relay.sh\n"
     "cd /srv/lab\n"
     "mariadb -N shop -e \"SELECT id, payload FROM outbox WHERE sent_at IS NULL AND attempts < 5 AND (next_try_at IS NULL OR next_try_at <= NOW(3)) ORDER BY id\" > /tmp/.relay.$$\n"
     "while read -r id payload; do\n"
     "  if err=$(./publish.sh \"$id\" \"$payload\" 2>&1); then\n"
     "    mariadb shop -e \"UPDATE outbox SET sent_at = NOW(3) WHERE id = $id\"\n"
     "  else\n"
     "    mariadb shop -e \"UPDATE outbox SET attempts = attempts + 1, next_try_at = NOW(3) + INTERVAL POW(2, attempts) SECOND, last_error = LEFT('$err', 100) WHERE id = $id\"\n"
     "  fi\n"
     "done < /tmp/.relay.$$\nrm -f /tmp/.relay.$$\nEOF\n"
     f"{L}/relay.sh\nmariadb shop -e 'SELECT id, payload, sent_at, attempts, next_try_at, last_error FROM outbox'\n\n"
     "# 실패 행에서 멈추면 그 뒤 이벤트가 모두 갇힌다(머리 막힘). 실패는 기록하고 미룬 뒤 넘어가고, 간격을 2·4·8초로 늘려 브로커가 회복할 틈을 준다.\n"
     "# 늘 실패하는 행은 상한(5번)에서 멈춰 사람이 보게 한다. 다만 같은 주문의 뒤 이벤트까지 앞질러 보내면 순서가 바뀌니, 실제로는 같은 aggregate 의 뒤 행도 함께 미룬다",
     S4,
     [chk('막혀 있던 이벤트가 나갔고 늘 실패하는 행은 기록과 함께 미뤄졌다',
          '[ ' + sql("SELECT COUNT(*) FROM outbox WHERE aggregate_id IN (21,23,24,25) AND sent_at IS NOT NULL") + ' = 4 ] && '
          '[ ' + sql("SELECT COUNT(*) FROM outbox WHERE aggregate_id = 22 AND sent_at IS NULL AND attempts >= 1 AND last_error IS NOT NULL AND last_error <> ''") + ' = 1 ]'),
      chk('새 이벤트로 돌려 보면 실패 기록·백오프·상한을 지킨다',
          'cd /srv/lab && : > broker.log && mariadb shop -e "DELETE FROM outbox WHERE aggregate_id BETWEEN 700 AND 799; INSERT INTO outbox (aggregate_id, event_type, payload, attempts, next_try_at) VALUES '
          '(701, \'Probe\', \'{\\"probe\\":\\"ok1\\"}\', 0, NULL), (702, \'Probe\', \'{\\"probe\\":\\"bad\\"}\', 0, NULL), (703, \'Probe\', \'{\\"probe\\":\\"flaky\\"}\', 0, NULL), '
          '(704, \'Probe\', \'{\\"probe\\":\\"ok2\\"}\', 0, NULL), (705, \'Probe\', \'{\\"probe\\":\\"bad-capped\\"}\', 5, NOW(3) - INTERVAL 1 HOUR)" && '
          + RELAY4 + '; '
          '[ ' + sql("SELECT CONCAT_WS(',', SUM(aggregate_id IN (701,704) AND sent_at IS NOT NULL), SUM(aggregate_id = 702 AND attempts = 1 AND next_try_at BETWEEN NOW(3) + INTERVAL 1 SECOND AND NOW(3) + INTERVAL 2100000 MICROSECOND), SUM(aggregate_id = 703 AND attempts = 1 AND sent_at IS NULL)) FROM outbox") + ' = "2,1,1" ] && '
          + RELAY4 + '; '
          '[ ' + sql("SELECT CONCAT_WS(',', SUM(aggregate_id = 702 AND attempts = 1), SUM(aggregate_id = 703 AND sent_at IS NULL), SUM(aggregate_id = 705 AND attempts = 5)) FROM outbox") + ' = "1,1,1" ] && '
          'sleep 2.3 && ' + RELAY4 + '; '
          '[ ' + sql("SELECT CONCAT_WS(',', SUM(aggregate_id = 703 AND sent_at IS NOT NULL), SUM(aggregate_id = 702 AND attempts = 2 AND next_try_at > NOW(3) + INTERVAL 3 SECOND), SUM(aggregate_id = 705 AND attempts = 5 AND sent_at IS NULL)) FROM outbox") + ' = "1,1,1" ] && '
          '[ "$(grep -c probe broker.log)" = 3 ] && [ "$(cut -d" " -f1 broker.log | sort | uniq -d | wc -l)" = 0 ]')])

# 5
b.nt('처리 표와 적립을 한 트랜잭션에: 두 소비자가 동시에 받아도 한 번만 적립',
     '이 문제의 핵심은 **처리한 이벤트 표(DB)와 적립을 한 트랜잭션에** 넣고, **소비자 두 개가 동시에** 같은 이벤트를 받아도 한 번만 반영되게 하는 것입니다.\n\n'
     f'포인트 적립 소비자 `{L}/points_consumer.sh 이벤트파일` 은 받은 이벤트(`이벤트id 고객 포인트`)마다 `crm.points` 에 포인트를 더합니다. 브로커는 **적어도 한 번** 배달하므로 '
     f'같은 이벤트가 다시 올 수 있는데, 지금은 다시 오면 또 더합니다. `{L}/events-1.txt`·`events-2.txt` 를 처리한 지금 kim·lee 의 포인트가 실제보다 많습니다.\n\n'
     '1. 소비자를 고쳐 **같은 이벤트id 는 한 번만** 반영하게 하세요. 처리한 이벤트id 는 `crm.processed_events`(이벤트id 가 기본 키)에 남기고, '
     '**기록과 포인트 반영을 한 트랜잭션에** 넣어 둘 중 하나만 되는 일이 없게 합니다. 소비자 두 개가 같은 파일을 **동시에** 처리해도 한 번만 반영돼야 합니다.\n'
     '2. `crm.points` 를 바른 값으로 고치세요(지금까지 받은 이벤트를 한 번씩만 반영한 값). `processed_events` 에도 그 이벤트id 들이 있어야 합니다.\n\n'
     '채점은 새 고객의 이벤트 파일(중복 포함)을 두 소비자로 동시에 돌려 봅니다.',
     '`INSERT INTO processed_events` 를 같은 트랜잭션의 첫 문장으로 두면, 이미 처리한 id 는 기본 키 중복 오류로 거기서 멈추고 커밋 없이 끝납니다. '
     '"먼저 SELECT 로 있는지 보고 없으면 처리" 는 동시에 두 소비자가 둘 다 "없다" 를 볼 수 있습니다.',
     f"cat > {L}/points_consumer.sh <<'EOF'\n"
     "#!/bin/sh\n# 포인트 적립 소비자(멱등): 이벤트id 를 처리 표에 넣는 것과 적립을 한 트랜잭션에. 사용: points_consumer.sh 이벤트파일\n"
     "while read -r eid cust pts; do\n"
     "  [ -n \"$eid\" ] || continue\n"
     "  mariadb crm -e \"START TRANSACTION;\n"
     "    INSERT INTO processed_events (event_id) VALUES ('$eid');\n"
     "    INSERT INTO points (customer, pts) VALUES ('$cust', $pts) ON DUPLICATE KEY UPDATE pts = pts + $pts;\n"
     "    COMMIT;\" 2>/dev/null || echo \"skip $eid (already processed)\"\n"
     "done < \"$1\"\nEOF\n"
     "mariadb crm -e 'DELETE FROM points; DELETE FROM processed_events'\n"
     f"{L}/points_consumer.sh {L}/events-1.txt; {L}/points_consumer.sh {L}/events-2.txt\n"
     "mariadb crm -e 'SELECT * FROM points; SELECT * FROM processed_events'\n\n"
     "# 적어도 한 번 배달에서는 받는 쪽이 멱등해야 한다. 이벤트id 를 기본 키로 기록하면 두 번째 기록이 중복 키로 거부되고, 같은 트랜잭션의 적립도 커밋되지 않는다.\n"
     "# 기록과 효과를 다른 트랜잭션에 두면, 그 사이에서 죽었을 때 두 번 적립되거나 한 번도 안 된다",
     S5,
     [chk('지금까지 받은 이벤트를 한 번씩만 반영한 포인트와 처리 기록이 있다',
          '[ "$(mariadb -N crm -e "SELECT customer, pts FROM points WHERE customer IN (\'kim\',\'lee\',\'park\') ORDER BY customer" | tr -s "\\t\\n" "  ")" = "kim 130 lee 50 park 70 " ] && '
          '[ ' + sql("SELECT COUNT(*) FROM processed_events WHERE event_id IN ('evt-1001','evt-1002','evt-1003','evt-1004')", 'crm') + ' = 4 ]'),
      chk('중복이 든 파일을 두 소비자가 동시에 처리해도 한 번만 적립한다',
          'u=p$(date +%s%N); f=/var/tmp/.lab_ev; : > $f; for i in 1 2 3 4 5 6 7 8; do echo "$u-e$i $u-c$(( i % 3 )) $(( i * 10 ))" >> $f; done; '
          'cat $f $f > $f.2; '
          '{ timeout 12 /srv/lab/points_consumer.sh $f.2 >/dev/null 2>&1 & p1=$!; timeout 12 /srv/lab/points_consumer.sh $f.2 >/dev/null 2>&1 & p2=$!; wait $p1 $p2; } ; '
          '[ "$(mariadb -N crm -e "SELECT customer, pts FROM points WHERE customer LIKE \'$u-%\' ORDER BY customer" | tr -s "\\t\\n" "  ")" = "$u-c0 90 $u-c1 120 $u-c2 150 " ] && '
          '[ "$(mariadb -N crm -e "SELECT COUNT(*) FROM processed_events WHERE event_id LIKE \'$u-%\'")" = 8 ]')])

# 6
b.nt('날짜 파티션을 떼어 아웃박스 정리하기',
     f'`shop.outbox` 는 하루 단위 파티션(`p날짜`)으로 나뉘어 있습니다. `{L}/ticket.txt` 의 정리 요청대로 정리하세요.\n\n'
     '- 파티션 보기: `SELECT PARTITION_NAME, TABLE_ROWS FROM information_schema.PARTITIONS WHERE TABLE_SCHEMA=\'shop\' AND TABLE_NAME=\'outbox\'` '
     '(TABLE_ROWS 는 어림값이니 정확한 수는 `SELECT COUNT(*) FROM outbox PARTITION (p이름)`)\n'
     '- 파티션 떼어 내기: `ALTER TABLE outbox DROP PARTITION p이름1, p이름2`\n'
     '- 파티션의 범위는 `SHOW CREATE TABLE outbox` 에서 봅니다. 파티션 이름의 날짜는 그날 0시(UTC)부터 다음 날 0시 전까지입니다.',
     '먼저 기준 날짜 전 파티션마다 안 보낸 행(`sent_at IS NULL`)이 있는지 세어 보세요. 없는 파티션은 떼어 내고, 있는 파티션은 남긴 채 그 안의 보낸 행만 지웁니다. 떼어 낼 이름 여러 줄은 `paste -sd, -` 로 쉼표로 이을 수 있습니다.',
     f"cat {L}/ticket.txt\nC=$(grep -o '20[0-9-]*' {L}/ticket.txt | head -1); echo $C\n"
     "mariadb shop -e \"SELECT PARTITION_NAME, PARTITION_DESCRIPTION FROM information_schema.PARTITIONS WHERE TABLE_SCHEMA='shop' AND TABLE_NAME='outbox'\"\n"
     "mariadb shop -e \"SELECT DATE(created_at) d, COUNT(*), SUM(sent_at IS NULL) FROM outbox WHERE created_at < '$C' GROUP BY d\"\n"
     "keep=$(mariadb -N shop -e \"SELECT DISTINCT DATE_FORMAT(created_at, 'p%Y%m%d') FROM outbox WHERE created_at < '$C' AND sent_at IS NULL\")\n"
     "drop=$(mariadb -N shop -e \"SELECT DISTINCT DATE_FORMAT(created_at, 'p%Y%m%d') FROM outbox WHERE created_at < '$C'\" | grep -vxF \"$keep\" | paste -sd, -)\n"
     "echo keep=$keep drop=$drop\n"
     "mariadb shop -e \"ALTER TABLE outbox DROP PARTITION $drop\"\n"
     "mariadb shop -e \"DELETE FROM outbox WHERE created_at < '$C' AND sent_at IS NOT NULL\"\n"
     "mariadb shop -e \"SELECT PARTITION_NAME FROM information_schema.PARTITIONS WHERE TABLE_SCHEMA='shop' AND TABLE_NAME='outbox'; SELECT COUNT(*), SUM(sent_at IS NULL) FROM outbox WHERE created_at < '$C'\"\n\n"
     "# DROP PARTITION 은 파티션 파일을 통째로 버려 행 수와 상관없이 빠르고, 큰 DELETE 처럼 잠금·undo·복제 지연을 만들지 않는다.\n"
     "# 아직 안 보낸 이벤트는 날짜가 오래돼도 지우면 영영 사라지니, 그 파티션은 남기고 원인(릴레이 실패)을 따로 본다",
     S6,
     [chk('남은 파티션이 요청대로다',
          '[ -s /var/tmp/.lab_parts ] && [ "$(mariadb -N shop -e "SELECT PARTITION_NAME FROM information_schema.PARTITIONS WHERE TABLE_SCHEMA=\'shop\' AND TABLE_NAME=\'outbox\'" | sort)" = "$(cat /var/tmp/.lab_parts)" ]'),
      chk('안 보낸 행은 모두 남았고 기준 날짜 전에는 그것만 있다',
          'C=$(cat /var/tmp/.lab_cut) && [ "$(mariadb -N shop -e "SELECT id FROM outbox WHERE sent_at IS NULL ORDER BY id")" = "$(cat /var/tmp/.lab_unsent)" ] && '
          '[ "$(mariadb -N shop -e "SELECT COUNT(*) FROM outbox WHERE created_at < \'$C\' AND sent_at IS NOT NULL")" = 0 ] && '
          '[ "$(mariadb -N shop -e "SELECT COUNT(*) FROM outbox WHERE created_at < \'$C\'")" -ge 1 ]'),
      chk('기준 날짜 이후 데이터는 그대로다',
          'C=$(cat /var/tmp/.lab_cut) && [ "$(mariadb -N shop -e "SELECT COUNT(*) FROM outbox WHERE created_at >= \'$C\'")" = "$(cat /var/tmp/.lab_newer)" ]')])

b.choice('실패한 행을 건너뛸 때 같은 주문의 순서',
         '아웃박스 릴레이가 실패한 행을 백오프로 미루고 **다음 행으로 넘어가게** 고쳤습니다. 주문 7 의 `OrderPlaced`(id 100)가 실패해 미뤄졌고, 바로 뒤 같은 주문 7 의 `OrderPaid`(id 101)는 보낼 수 있는 상태입니다. '
         '받는 쪽은 주문별로 Placed 다음 Paid 가 와야 합니다. 어떻게 해야 할까요?',
         '건너뛰기는 머리 막힘을 풀지만, 순서가 필요한 범위가 어디까지인지 떠올려 보세요.',
         ['같은 주문(aggregate)의 101 도 100 이 나갈 때까지 미루고, 다른 주문의 행만 먼저 보낸다',
          '101 을 먼저 보내고, 100 은 나중에 보낸 뒤 받는 쪽이 created_at 으로 다시 줄 세우게 한다',
          '100 이 나갈 때까지 표 전체를 멈춘다. 아웃박스는 id 순서로만 내보내야 안전하다',
          '100 을 지우고 101 을 보낸다. 실패한 이벤트는 받는 쪽에 어차피 다시 만들어진다'], 0,
         '순서가 필요한 것은 같은 주문 안에서입니다. 그래서 실패 행과 같은 aggregate_id 의 뒤 행은 함께 미루고, 다른 주문의 행은 먼저 보내 머리 막힘을 피합니다. '
         '받는 쪽이 시각으로 다시 줄 세우는 것은 앱 서버 시계가 다르면 틀리고, 표 전체를 멈추면 머리 막힘이 그대로이며, 실패 이벤트를 지우면 그 사실이 영영 전달되지 않습니다.')

b.fill('다른 릴레이가 잡은 행은 건너뛰고 고르기',
       '한 연결 안에서 트랜잭션을 열고 보낼 행 10개를 잠그며 고르려고 합니다. 다른 릴레이가 이미 잠근 행에서 **기다리지 않고 건너뛰려면** 빈칸에 무엇을 넣을까요?',
       'MariaDB 10.6 부터 쓸 수 있는, 잠긴 행을 결과에서 빼는 옵션입니다.',
       'START TRANSACTION;\nSELECT id, payload FROM outbox WHERE sent_at IS NULL ORDER BY id LIMIT 10 FOR UPDATE {0};',
       ['SKIP LOCKED', 'NOWAIT', 'LOCK IN SHARE MODE', 'WAIT 0'], [0],
       '`FOR UPDATE SKIP LOCKED` 는 다른 트랜잭션이 잠근 행을 기다리지 않고 결과에서 빼, 여러 릴레이가 서로 다른 행을 나눠 갖게 합니다(보내고 sent_at 을 적은 뒤 COMMIT). '
       '`NOWAIT`·`WAIT 0` 은 잠긴 행을 만나면 기다리지 않고 **오류로 끝나고**, `LOCK IN SHARE MODE` 는 공유 잠금이라 여러 릴레이가 같은 행을 함께 고릅니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''mariadb shop -e 'SELECT * FROM orders; SELECT id, aggregate_id, payload FROM outbox'

# 세 쓰기를 한 트랜잭션으로 묶는다. 중간에 실패하면 COMMIT 까지 가지 못해 앞의 쓰기도 남지 않는다
```edit /srv/lab/place_order.sh
 c=$1; a=$2; sku=$3; n=$4
-mariadb shop -e "INSERT INTO orders (customer, amount, status) VALUES ('$c', $a, 'placed')"
-id=$(mariadb -N shop -e "SELECT MAX(id) FROM orders")
-mariadb shop -e "INSERT INTO outbox (aggregate_id, event_type, payload) VALUES ($id, 'OrderPlaced', '{\\"order\\":$id,\\"amount\\":$a}')"
-# 재고를 줄인다. 재고가 모자라면(qty 가 0 아래로 가면 CHECK 제약 오류) 주문을 지운다
-if ! mariadb shop -e "UPDATE stock SET qty = qty - $n WHERE sku = '$sku'"; then
-  mariadb shop -e "DELETE FROM orders WHERE id = $id"
-  echo "out of stock: order $id cancelled"; exit 1
-fi
-echo "order $id placed"
+mariadb shop -e "START TRANSACTION;
+INSERT INTO orders (customer, amount, status) VALUES ('$c', $a, 'placed');
+SET @id = LAST_INSERT_ID();
+INSERT INTO outbox (aggregate_id, event_type, payload) VALUES (@id, 'OrderPlaced', CONCAT('{\\"order\\":', @id, ',\\"amount\\":$a}'));
+UPDATE stock SET qty = qty - $n WHERE sku = '$sku';
+COMMIT;" || { echo 'order failed, nothing written'; exit 1; }
+echo 'order placed'
```

# 주문 없이 남은 이벤트를 지운다
mariadb shop -e "DELETE o FROM outbox o LEFT JOIN orders r ON r.id = o.aggregate_id WHERE o.event_type = 'OrderPlaced' AND r.id IS NULL"

# 재고보다 많이 주문하면 아무것도 남지 않아야 한다
/srv/lab/place_order.sh choi 5000 B2 9; echo rc=$?
mariadb shop -e 'SELECT * FROM orders; SELECT id, aggregate_id, payload FROM outbox; SELECT * FROM stock'

# 세 쓰기를 한 트랜잭션에 묶으면 재고 오류(CHECK 위반)에서 클라이언트가 멈추고 커밋 없이 끝나 주문·이벤트도 함께 되돌려진다.
# 나중에 지워 '보상' 하는 방식은 그 사이에 릴레이가 이벤트를 이미 보낼 수 있다. 이벤트는 업무 행과 같은 커밋에만 들어가야 한다''',
    2: '''# 늦게 커밋된 작은 번호가 sent_at 이 NULL 인 채 남아 있다
cat /srv/lab/broker.log; cat /srv/lab/relay.pos
mariadb shop -e 'SELECT id, aggregate_id, created_at, sent_at FROM outbox ORDER BY id'

# 마지막 번호 대신, 아직 안 보낸 행(sent_at 이 NULL)을 고른다
```edit /srv/lab/relay.sh
 cd /srv/lab
-last=$(cat relay.pos 2>/dev/null || echo 0)
-mariadb -N shop -e "SELECT id, payload FROM outbox WHERE id > $last ORDER BY id" > /tmp/.relay.$$
+mariadb -N shop -e "SELECT id, payload FROM outbox WHERE sent_at IS NULL ORDER BY id" > /tmp/.relay.$$
 while read -r id payload; do
```

# 이제 쓰지 않는 마지막 번호 저장은 지운다
```edit /srv/lab/relay.sh
   mariadb shop -e "UPDATE outbox SET sent_at = NOW(3) WHERE id = $id"
-  echo "$id" > relay.pos
 done < /tmp/.relay.$$
```

/srv/lab/relay.sh; cat /srv/lab/broker.log

# AUTO_INCREMENT 는 INSERT 순서로 번호를 주지만 커밋 순서는 다르다. 긴 트랜잭션의 작은 번호는 큰 번호보다 늦게 보인다.
# 그래서 '마지막 번호보다 큰 것' 은 늦게 커밋된 행을 영영 놓친다. 행마다 보냄 표시를 두고 '아직 안 보낸 것' 을 고르면 빠지지 않는다''',
    3: '''# 보내기 전에 아무도 안 맡은 행을 10개까지 내 이름으로 맡고, 내가 맡은 행만 고른다. 맡은 행이 없으면 끝낸다
```edit /srv/lab/relay.sh
 cd /srv/lab
-mariadb -N shop -e "SELECT id, payload FROM outbox WHERE sent_at IS NULL ORDER BY id" > /tmp/.relay.$$
+me=${RELAY_ID:-relay}-$$
+while :; do
+mariadb shop -e "UPDATE outbox SET claimed_by = '$me', claimed_at = NOW(3) WHERE sent_at IS NULL AND claimed_by IS NULL ORDER BY id LIMIT 10"
+mariadb -N shop -e "SELECT id, payload FROM outbox WHERE sent_at IS NULL AND claimed_by = '$me' ORDER BY id" > /tmp/.relay.$$
+[ -s /tmp/.relay.$$ ] || break
```

# 위에서 연 while 을 닫는다
```edit /srv/lab/relay.sh
 done < /tmp/.relay.$$
+done
 rm -f /tmp/.relay.$$
```

# 둘을 동시에 돌린다. 겹친 이벤트(uniq -d)는 0 이고, 둘 다 몇 건씩 보냈어야 한다
cd /srv/lab; : > broker.log; mariadb shop -e 'UPDATE outbox SET sent_at = NULL, claimed_by = NULL'; RELAY_ID=a PUBLISH_DELAY=0.03 ./relay.sh & RELAY_ID=b PUBLISH_DELAY=0.03 ./relay.sh & wait
cut -d' ' -f1 /srv/lab/broker.log | sort | uniq -d | wc -l; cut -d' ' -f3 /srv/lab/broker.log | sort | uniq -c

# 한 UPDATE 문은 고른 행에 잠금을 걸고 바꾸므로 두 릴레이가 같은 행을 맡을 수 없다(먼저 맡은 쪽 커밋 뒤 다른 쪽은 claimed_by 가 차 있어 건너뜀).
# 맡은 채 죽은 릴레이의 행은 claimed_at 이 오래된 것을 다시 풀어 주는 정리가 필요하다. 한 연결 안에서는 SELECT ... FOR UPDATE SKIP LOCKED 로도 나눌 수 있다''',
    4: '''mariadb shop -e 'SELECT id, payload, sent_at, attempts FROM outbox'

# 다섯 번 실패한 행과 아직 기다릴 행은 고르지 않는다
```edit /srv/lab/relay.sh
-mariadb -N shop -e "SELECT id, payload FROM outbox WHERE sent_at IS NULL ORDER BY id" > /tmp/.relay.$$
+mariadb -N shop -e "SELECT id, payload FROM outbox WHERE sent_at IS NULL AND attempts < 5 AND (next_try_at IS NULL OR next_try_at <= NOW(3)) ORDER BY id" > /tmp/.relay.$$
```

# 실패하면 멈추지 않고 횟수·다음 시각·오류를 적은 뒤 다음 행으로 넘어간다
```edit /srv/lab/relay.sh
-  ./publish.sh "$id" "$payload" || exit 1
-  mariadb shop -e "UPDATE outbox SET sent_at = NOW(3) WHERE id = $id"
+  if err=$(./publish.sh "$id" "$payload" 2>&1); then
+    mariadb shop -e "UPDATE outbox SET sent_at = NOW(3) WHERE id = $id"
+  else
+    mariadb shop -e "UPDATE outbox SET attempts = attempts + 1, next_try_at = NOW(3) + INTERVAL POW(2, attempts) SECOND, last_error = LEFT('$err', 100) WHERE id = $id"
+  fi
```

/srv/lab/relay.sh; mariadb shop -e 'SELECT id, payload, sent_at, attempts, next_try_at, last_error FROM outbox'

# 실패 행에서 멈추면 그 뒤 이벤트가 모두 갇힌다(머리 막힘). 실패는 기록하고 미룬 뒤 넘어가고, 간격을 2·4·8초로 늘려 브로커가 회복할 틈을 준다.
# 늘 실패하는 행은 상한(5번)에서 멈춰 사람이 보게 한다. 다만 같은 주문의 뒤 이벤트까지 앞질러 보내면 순서가 바뀌니, 실제로는 같은 aggregate 의 뒤 행도 함께 미룬다''',
    5: '''# 이벤트id 기록과 적립을 한 트랜잭션에 넣는다. 이미 있는 id 면 첫 INSERT 가 중복 키로 실패해 적립도 되지 않는다
```edit /srv/lab/points_consumer.sh
-  mariadb crm -e "INSERT INTO points (customer, pts) VALUES ('$cust', $pts) ON DUPLICATE KEY UPDATE pts = pts + $pts"
+  mariadb crm -e "START TRANSACTION;
+    INSERT INTO processed_events (event_id) VALUES ('$eid');
+    INSERT INTO points (customer, pts) VALUES ('$cust', $pts) ON DUPLICATE KEY UPDATE pts = pts + $pts;
+    COMMIT;" 2>/dev/null || echo "skip $eid (already processed)"
```

# 표를 비우고 두 파일을 처음부터 다시 처리한다
mariadb crm -e 'DELETE FROM points; DELETE FROM processed_events'; /srv/lab/points_consumer.sh /srv/lab/events-1.txt; /srv/lab/points_consumer.sh /srv/lab/events-2.txt
mariadb crm -e 'SELECT * FROM points; SELECT * FROM processed_events'

# 적어도 한 번 배달에서는 받는 쪽이 멱등해야 한다. 이벤트id 를 기본 키로 기록하면 두 번째 기록이 중복 키로 거부되고, 같은 트랜잭션의 적립도 커밋되지 않는다.
# 기록과 효과를 다른 트랜잭션에 두면, 그 사이에서 죽었을 때 두 번 적립되거나 한 번도 안 된다''',
    6: EX + '''cat /srv/lab/ticket.txt

# 날짜마다 아직 안 보낸(sent_at 이 NULL) 행 수를 본다
mariadb shop -e "SELECT DATE(created_at) d, COUNT(*), SUM(sent_at IS NULL) FROM outbox WHERE created_at < '2026-12-19' GROUP BY d"

# 안 보낸 행이 0 인 날짜의 파티션만 떼어 낸다. 파티션 이름은 꼭 위 표에서 확인한 내 날짜로 바꾼다
mariadb shop -e "ALTER TABLE outbox DROP PARTITION p20261214, p20261215, p20261216, p20261218"

# 남긴 p20261217 에서는 보낸 행만 지운다
mariadb shop -e "DELETE FROM outbox WHERE created_at < '2026-12-19' AND sent_at IS NOT NULL"
mariadb shop -e "SELECT id, created_at, sent_at FROM outbox WHERE created_at < '2026-12-19'"

# DROP PARTITION 은 파티션 파일을 통째로 버려 행 수와 상관없이 빠르고, 큰 DELETE 처럼 잠금·undo·복제 지연을 만들지 않는다.
# 아직 안 보낸 이벤트는 날짜가 오래돼도 지우면 영영 사라지니, 그 파티션은 남기고 원인(릴레이 실패)을 따로 본다'''
})

if __name__ == '__main__':
    preview(b)
