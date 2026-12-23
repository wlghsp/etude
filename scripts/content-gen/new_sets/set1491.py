import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from set1470 import setup, py, WAIT, R
# 세트 1491: 메시지 큐 단원 147(메시지 큐 기초) 실습 — 진짜 RabbitMQ 로 보는 전달 보장(잃음·중복·순서). 단원 147, 세트 1490 뒤에 둔다.
# 근거: 2026-12-18 조정자 지시(단원 147 실습 비율 보강, 전달 보장을 진짜 브로커로). 101 은 퀴즈(전달 보장 짝·자동 커밋), 1203 은 Redis Stream 으로 ack 시점·event_id 거르기를 했다.
#   Redis Stream 으로 다시 하면 1203·1040·1208 과 명령·상황이 겹쳐서, 진짜 RabbitMQ(linux-rabbitmq, 3.9.27, pika)에서 브로커가 다시 보낸 메시지(redelivered),
#   구독 중에만 있는 큐, 처리 뒤 죽은 작업자의 중복, 두 작업자 사이에서 뒤바뀌는 순서, 생산자 재전송의 중복을 직접 본다. 공통 setup·체크 도구는 set1470.py 에 있다.
# 이 이미지에서 확인한 것(3.9.27):
#   - ack 안 된 메시지는 연결이 끊기면 큐 앞쪽으로 돌아오고 redelivered=true 가 붙는다. prefetch 로 받아만 두고 앱이 보지 못한 메시지도 마찬가지다.
#   - 관리 API·rabbitmqadmin 의 get(ack_requeue_true)으로 엿보면 그 메시지도 다시 넣은 것이라 redelivered=true 가 된다(그래서 1번은 처음 본 결과를 저장하라고 적었다).
#   - exclusive 이름 없는 큐는 연결이 끊기는 순간 지워지고, fanout 에 큐가 없으면 그사이 메시지는 버려진다.
#   - 소비자 둘, prefetch 1 이면 바쁜 소비자를 건너 다음 메시지가 다른 소비자에게 가서, 오래 걸리는 앞 버전이 뒤 버전보다 늦게 끝난다.
# 비교한 세트: 101(퀴즈), 1203(Redis: 그룹 나눠 받기·큐와 로그·ack 시점·event_id 로 중복 거르기·Range 할당), 1480(진짜: auto_ack 작업자가 죽으면 잃는 메시지·nack),
#   1471:2(멈춘 소비자 연결 끊어 unacked 되살리기), 1470:5(SAC 로 순서 지키기), 1465·1053(Redis 작업 큐), 1207(Kafka 전달 보장 출력).
#   겹치지 않게 고른 각도: 1 다시 온 메시지(redelivered)와 이미 처리한 것 가려내기(묶음 ack 의 중복 범위), 2 구독자가 꺼진 동안 잃는 exclusive 큐를 이름 있는 durable 큐로,
#   3 DB 에 쓰고 ack 전에 죽은 작업자의 중복을 같은 DB 기록으로 거르기(1203:4 는 생산자 재전송·Redis), 4 두 작업자에서 뒤바뀐 상태 이벤트를 버전으로 거르기(1470:5 는 소비자를 하나로),
#   5 생산자 재전송이 매번 새 message_id 를 붙여 소비자 거르기를 무력화하는 것. 객관식은 at-most-once 가 맞는 곳, 빈칸은 ack 시점과 보장 이름.
# 학습자는 root, 채점은 dash. 기대값은 /var/tmp/.lab_* (위협 모델 안).

# 1: 메일 발송 작업자. prefetch 6, 3건마다 묶어서 ack(multiple). P 건을 보낸 뒤 SMTP 응답을 기다리다 멈췄고 운영자가 kill -9 했다
MAILER = '''import pika, time
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", client_properties={"connection_name": "mailer"}))
ch = c.channel()
ch.basic_qos(prefetch_count=6)
P = int(open("/var/tmp/.lab_p").read())
log = open("/srv/mq/sent.log", "a", buffering=1)
n = 0
def on(ch, m, p, body):
    global n
    if n == P:
        time.sleep(3600)  # SMTP 서버 응답을 기다리다 멈춤
    log.write("sent %s\\n" % body.decode())  # 메일을 보냈다
    n += 1
    if n % 3 == 0:
        ch.basic_ack(m.delivery_tag, multiple=True)  # 3건마다 묶어서 처리 확인
ch.basic_consume("mail.send", on)
ch.start_consuming()
'''
S1 = setup(r'''rabbitmqadmin declare queue name=mail.send durable=true >/dev/null
S=$(( 1000 + RANDOM % 9000 ))
python3 - $S <<'EOF'
import pika, sys
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1")); ch = c.channel()
for i in range(1, 21): ch.basic_publish("", "mail.send", ("mail-%s-%02d" % (sys.argv[1], i)).encode(), pika.BasicProperties(delivery_mode=2))
c.close()
EOF
set -- 7 8 10 11; shift $(( RANDOM % 4 )); P=$1; echo $P > /var/tmp/.lab_p
setsid nohup python3 /srv/mq/mailer.py > /srv/mq/mailer.out 2>&1 < /dev/null &
for i in $(seq 1 50); do [ "$(grep -c '^sent ' /srv/mq/sent.log 2>/dev/null)" = $P ] && break; sleep 0.2; done
[ "$(grep -c '^sent ' /srv/mq/sent.log)" = $P ]
A=$(( P / 3 * 3 ))
for i in $(seq 1 20); do [ "$(rabbitmqctl -q --no-table-headers list_queues name messages_unacknowledged | awk '$1 == "mail.send" {print $2}')" = 6 ] && break; sleep 0.3; done
[ "$(rabbitmqctl -q --no-table-headers list_queues name messages_unacknowledged | awk '$1 == "mail.send" {print $2}')" = 6 ]
pkill -9 -f '^python3 /srv/mq/mailer.py'
for i in $(seq 1 30); do [ "$(rabbitmqctl -q --no-table-headers list_queues name messages_ready | awk '$1 == "mail.send" {print $2}')" = $(( 20 - A )) ] && break; sleep 0.3; done
[ "$(rabbitmqctl -q --no-table-headers list_queues name messages_ready | awk '$1 == "mail.send" {print $2}')" = $(( 20 - A )) ]
for i in $(seq $(( A + 1 )) $(( A + 6 ))); do printf 'mail-%s-%02d\n' $S $i; done > /var/tmp/.lab_redel
for i in $(seq $(( A + 1 )) $P); do printf 'mail-%s-%02d\n' $S $i; done > /var/tmp/.lab_dup
echo $(( 20 - A )) > /var/tmp/.lab_left
rm -f /var/tmp/.lab_p
''', [('/srv/mq/mailer.py', MAILER)])

# 2: 가격 변경 이벤트(fanout price.changes)를 받는 검색 색인기. 이름 없는 exclusive 큐로 받는다
INDEXER = '''import pika
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", client_properties={"connection_name": "search-indexer"}))
ch = c.channel()
ch.exchange_declare("price.changes", "fanout", durable=True)
q = ch.queue_declare("", exclusive=True).method.queue  # 이름은 브로커가 짓는다
ch.queue_bind(q, "price.changes")
log = open("/srv/mq/indexed.log", "a", buffering=1)
def on(ch, m, p, body):
    log.write("indexed %s\\n" % body.decode())  # 검색 색인의 가격을 고쳤다
ch.basic_consume(q, on, auto_ack=True)
ch.start_consuming()
'''
S2 = setup(r'''rabbitmqadmin declare exchange name=price.changes type=fanout durable=true >/dev/null
setsid nohup python3 /srv/mq/indexer.py > /srv/mq/indexer.out 2>&1 < /dev/null &
for i in $(seq 1 50); do conn search-indexer && break; sleep 0.2; done
conn search-indexer
''', [('/srv/mq/indexer.py', INDEXER)])

# 3: 결제 작업자. DB 에 쓰고 커밋한 뒤 ack 전에 죽으면, 다시 온 결제를 또 쓴다
CHARGE = '''import os, json, sqlite3, pika
CRASH_AFTER = int(os.environ.get("CRASH_AFTER", "0"))  # 시험용: N 번째 결제를 DB 에 쓴 뒤 ack 하기 전에 죽는다(0 이면 안 죽는다)
db = sqlite3.connect(os.environ.get("LEDGER_DB", "/srv/mq/ledger.db"))  # 채점은 다른 DB 파일로 돌려 본다
db.execute("CREATE TABLE IF NOT EXISTS ledger (pay_id TEXT, account TEXT, amount INTEGER)")
db.commit()
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", client_properties={"connection_name": "charge-worker"}))
ch = c.channel()
ch.basic_qos(prefetch_count=5)
n = 0
# 2초 동안 새 결제가 없으면 끝난다
for m, p, body in ch.consume("payments", inactivity_timeout=2):
    if m is None:
        break
    d = json.loads(body)
    db.execute("INSERT INTO ledger VALUES (?, ?, ?)", (d["pay_id"], d["account"], d["amount"]))
    db.commit()
    n += 1
    if CRASH_AFTER and n == CRASH_AFTER:
        os._exit(1)
    ch.basic_ack(m.delivery_tag)
c.close()
'''
S3 = setup(r'''rabbitmqadmin declare queue name=payments durable=true >/dev/null
S=$(( 1000 + RANDOM % 9000 ))
python3 - $S <<'EOF'
import pika, sys, json, random
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1")); ch = c.channel()
for i in range(1, 13):
    ch.basic_publish("", "payments", json.dumps({"pay_id": "pay-%s-%02d" % (sys.argv[1], i), "account": "acct-%d" % random.randint(1, 4), "amount": random.randint(1, 99) * 100}).encode(), pika.BasicProperties(delivery_mode=2))
c.close()
EOF
cd /srv/mq
CRASH_AFTER=$(( 3 + RANDOM % 4 )) python3 /srv/mq/charge.py >/dev/null 2>&1 || true
python3 /srv/mq/charge.py >/dev/null 2>&1
cd /
python3 -c 'import sqlite3; n = sqlite3.connect("/srv/mq/ledger.db").execute("SELECT COUNT(*), COUNT(DISTINCT pay_id) FROM ledger").fetchone(); exit(0 if n == (13, 12) else 1)'
python3 -c 'import sqlite3, json; d = sqlite3.connect("/srv/mq/ledger.db"); json.dump(d.execute("SELECT DISTINCT pay_id, account, amount FROM ledger ORDER BY pay_id").fetchall(), open("/var/tmp/.lab_pays", "w"))'
''', [('/srv/mq/charge.py', CHARGE)])

# 4: 주문 상태 작업자 둘. 이벤트에는 그 시점의 상태 전체와 버전이 실려 온다. 결제 확인(paid)은 외부 조회 때문에 오래 걸린다
STATUS = '''import os, sys, json, time, sqlite3, pika
name = sys.argv[1]  # 사용: python3 status_worker.py 이름
db = sqlite3.connect(os.environ.get("STATUS_DB", "/srv/mq/status.db"), timeout=10)  # 채점은 다른 DB 파일로 돌려 본다
db.execute("CREATE TABLE IF NOT EXISTS orders (id TEXT PRIMARY KEY, status TEXT, version INTEGER)")
db.commit()
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", client_properties={"connection_name": "status-" + name}))
ch = c.channel()
ch.basic_qos(prefetch_count=1)
log = open("/srv/mq/status-%s.log" % name, "a", buffering=1)
def on(ch, m, p, body):
    e = json.loads(body)  # {"order": 주문, "version": 버전, "status": 상태, "work": 처리 시간(초)}
    time.sleep(e.get("work", 0))
    db.execute("INSERT OR REPLACE INTO orders (id, status, version) VALUES (?, ?, ?)", (e["order"], e["status"], e["version"]))
    db.commit()
    ch.basic_ack(m.delivery_tag)
    log.write("%s v%d %s\\n" % (e["order"], e["version"], e["status"]))
ch.basic_consume("order.status", on)
ch.start_consuming()
'''
# 상태 이벤트를 보내는 도구(setup 과 채점이 같이 쓴다): 주문마다 v1 created(빠름) → 잠깐 뒤 v2 paid(느림)·v3 shipped(빠름)
EMIT = '''import pika, sys, json, time
orders = sys.argv[1:]
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1")); ch = c.channel()
for o in orders:
    ch.basic_publish("", "order.status", json.dumps({"order": o, "version": 1, "status": "created", "work": 0}).encode())
c.sleep(0.6)
for o in orders:
    ch.basic_publish("", "order.status", json.dumps({"order": o, "version": 2, "status": "paid", "work": 1.0}).encode())
    ch.basic_publish("", "order.status", json.dumps({"order": o, "version": 3, "status": "shipped", "work": 0}).encode())
c.close()
'''
S4 = setup(r'''rabbitmqadmin declare queue name=order.status durable=true >/dev/null
for w in a b; do setsid nohup python3 /srv/mq/status_worker.py $w > /srv/mq/status-$w.out 2>&1 < /dev/null & done
for i in $(seq 1 50); do conn status-a && conn status-b && break; sleep 0.2; done
conn status-a && conn status-b
S=$(( 1000 + RANDOM % 9000 ))
python3 /var/tmp/.lab_emit.py ord-$S-1 ord-$S-2
for i in $(seq 1 40); do [ "$(cat /srv/mq/status-a.log /srv/mq/status-b.log 2>/dev/null | grep -c .)" = 6 ] && break; sleep 0.2; done
[ "$(cat /srv/mq/status-a.log /srv/mq/status-b.log | grep -c .)" = 6 ]
python3 -c 'import sqlite3; r = sqlite3.connect("/srv/mq/status.db").execute("SELECT COUNT(*) FROM orders WHERE version <> 3").fetchone(); exit(0 if r[0] >= 1 else 1)'
''', [('/srv/mq/status_worker.py', STATUS), ('/var/tmp/.lab_emit.py', EMIT)])

# 5: 주문 생산자는 confirm 응답을 못 받으면 다시 보내는데, 보낼 때마다 새 message_id 를 붙인다. 소비자는 message_id 로 중복을 거른다
SENDORD = '''import os, json, uuid, pika
FLAKY = os.environ.get("FLAKY") == "1"  # 시험용: 3건마다 confirm 응답을 잃은 것처럼 한 번 실패시킨다
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", client_properties={"connection_name": "order-sender"}))
ch = c.channel()
ch.confirm_delivery()
log = open("/srv/mq/sender.log", "a", buffering=1)
for i, l in enumerate(open("/srv/mq/orders.txt")):
    oid = l.strip()
    if not oid:
        continue
    for attempt in range(3):
        mid = str(uuid.uuid4())
        try:
            ch.basic_publish("", "orders", json.dumps({"order": oid}).encode(), pika.BasicProperties(delivery_mode=2, message_id=mid))
            if FLAKY and attempt == 0 and i % 3 == 0:
                raise TimeoutError("confirm 응답을 기다리다 시간 초과")
            log.write("sent %s message_id=%s\\n" % (oid, mid))
            break
        except TimeoutError as e:
            log.write("retry %s (%s)\\n" % (oid, e))
c.close()
'''
WORKER5 = '''import os, sqlite3, json, pika
db = sqlite3.connect(os.environ.get("SEEN_DB", "/srv/mq/seen.db"))
db.execute("CREATE TABLE IF NOT EXISTS seen (message_id TEXT PRIMARY KEY)")
log = open(os.environ.get("CREATED_LOG", "/srv/mq/created.log"), "a", buffering=1)
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", client_properties={"connection_name": "order-worker"}))
ch = c.channel()
for m, p, body in ch.consume("orders", inactivity_timeout=2):
    if m is None:
        break
    try:
        with db:
            db.execute("INSERT INTO seen VALUES (?)", (p.message_id,))  # 처음 보는 message_id 만 처리한다
            log.write("created %s\\n" % json.loads(body)["order"])
    except sqlite3.IntegrityError:
        pass  # 이미 처리한 메시지
    ch.basic_ack(m.delivery_tag)
c.close()
'''
S5 = setup(r'''rabbitmqadmin declare queue name=orders durable=true >/dev/null
cp /srv/mq/order_worker.py /var/tmp/.lab_worker5.py
S=$(( 1000 + RANDOM % 9000 )); for i in $(seq 1 7); do echo "ord-$S-$i"; done > /srv/mq/orders.txt
cd /srv/mq && FLAKY=1 python3 send_orders.py && python3 order_worker.py
[ "$(grep -c '^created ' /srv/mq/created.log)" -gt 7 ]
''', [('/srv/mq/send_orders.py', SENDORD), ('/srv/mq/order_worker.py', WORKER5)])


b = SetBuilder(1491, '진짜 RabbitMQ 로 보는 전달 보장: 다시 온 메시지 가려내기, 꺼진 동안 잃는 구독, 죽은 작업자의 중복, 뒤바뀐 순서, 재전송이 만든 중복',
               '"최대 한 번(at-most-once)" 과 "적어도 한 번(at-least-once)" 은 실제로 어떤 모습일까요? 진짜 RabbitMQ 3.9 노드에서 작업자를 죽이고 다시 띄우며, '
               '브로커가 다시 보낸 메시지, 구독자가 꺼진 사이 사라지는 메시지, 처리하고 ack 전에 죽어 생기는 중복, 작업자 둘 사이에서 뒤바뀌는 순서, 생산자 재전송이 만드는 중복을 '
               '직접 보고 코드로 막습니다. 작업자·생산자는 파이썬(pika) 프로그램입니다. 문제를 열 때 노드를 띄우고 상황을 만드느라 터미널이 열리기까지 10~15초 걸립니다.',
               'linux-rabbitmq', '메시지 큐', 147, 132, '🐇',
               [{"title": "RabbitMQ: Reliability Guide", "url": "https://www.rabbitmq.com/docs/reliability"},
                {"title": "RabbitMQ: Consumer Acknowledgements (redeliveries, multiple)", "url": "https://www.rabbitmq.com/docs/confirms#consumer-acknowledgements"},
                {"title": "RabbitMQ: Queues (exclusive, temporary queues)", "url": "https://www.rabbitmq.com/docs/queues#temporary-queues"},
                {"title": "RabbitMQ: Queues (message ordering)", "url": "https://www.rabbitmq.com/docs/queues#message-ordering"},
                {"title": "RabbitMQ Tutorial: Publish/Subscribe", "url": "https://www.rabbitmq.com/tutorials/tutorial-three-python"}], 1491)
b.use_case = '실제 RabbitMQ 작업자가 죽고 다시 뜰 때 잃거나 두 번 처리하거나 순서가 바뀌는 메시지를 알아보고, 코드와 큐 설정으로 막을 수 있어요.'

SQ = '`python3 -c \'import sqlite3; print(sqlite3.connect("파일").execute("SELECT …").fetchall())\'` 로 DB 를 봅니다(이 컨테이너에는 sqlite3 명령이 없습니다).'

# 1
b.nt('다시 온 메시지 중 이미 보낸 메일 가려내기',
     f'메일 발송 작업자 `{R}/mailer.py` 가 큐 `mail.send` 를 처리하다 SMTP 응답을 기다리며 멈췄고, 운영자가 `kill -9` 로 죽였습니다. '
     f'작업자는 메일을 보낼 때마다 `{R}/sent.log` 에 적고, 처리 확인(ack)은 **3건마다 묶어서**(`multiple=True`) 보냈습니다. 작업자를 다시 띄우기 전에 두 가지를 확인하려 합니다.\n\n'
     '1. 지금 큐에 있는 메시지 가운데 **브로커가 한 번 보냈다가 돌려받은(redelivered) 것**의 메시지 본문(payload)을 그대로 `/tmp/redelivered.txt` 에 한 줄에 하나씩 쓰세요.\n'
     '2. 그 가운데 **이미 메일을 보낸 것**(다시 처리하면 두 번 가는 것)의 메시지 본문(payload)을 그대로 `/tmp/dup.txt` 에 한 줄에 하나씩 쓰세요.\n\n'
     '큐의 메시지는 하나도 지우지 않습니다. `rabbitmqadmin get queue=mail.send count=30` 은 메시지마다 `redelivered` 칸을 보여 주고 다시 넣습니다. '
     '**주의**: 이렇게 엿보고 다시 넣은 메시지도 브로커는 "돌려받은 것" 으로 표시합니다. 처음 엿본 결과를 파일로 저장해 두고 그것으로 판단하세요'
     '(`rabbitmqadmin -f tsv get …` 은 칸을 탭으로 나눠 줍니다. 저장한 파일은 `python3 -c \'…\'` 로 짧은 파이썬을 돌려 걸러도 됩니다). 잘못 엿봤으면 문제를 다시 열면 됩니다. ' + WAIT.format(s=12),
     'ack 를 받지 못한 메시지는 작업자가 실제로 처리했든 안 했든 모두 돌아오고 redelivered 가 붙습니다. 묶음 ack 를 쓰면 마지막 묶음 뒤에 보낸 메일이 그 안에 섞입니다.',
     "rabbitmqctl list_queues name messages_ready messages_unacknowledged\n"
     "rabbitmqadmin -f tsv get queue=mail.send count=30 > /tmp/peek.tsv; head -3 /tmp/peek.tsv\n"
     "python3 -c 'import csv; r = list(csv.DictReader(open(\"/tmp/peek.tsv\"), delimiter=\"\\t\")); print(\"\\n\".join(x[\"payload\"] for x in r if x[\"redelivered\"] == \"True\"))' > /tmp/redelivered.txt\n"
     f"sed -n 's/^sent //p' {R}/sent.log | grep -Fxf /tmp/redelivered.txt > /tmp/dup.txt\n"
     "cat /tmp/redelivered.txt; echo ---; cat /tmp/dup.txt\n\n"
     "# 브로커는 ack 받지 못한 메시지를 연결이 끊길 때 돌려놓고 redelivered 를 붙인다. 작업자가 받아만 두고 보지 못한 메시지(prefetch)도 포함된다.\n"
     "# 묶음 ack 는 마지막 ack 뒤에 처리한 것까지 다시 오게 해 중복 범위를 넓힌다. at-least-once 에서는 redelivered 메시지를 '이미 했을 수도 있는 일' 로 다룬다",
     S1,
     [chk('/tmp/redelivered.txt 의 목록이 맞다',
          '[ -s /var/tmp/.lab_redel ] && [ -f /tmp/redelivered.txt ] && [ "$(grep -v "^[[:space:]]*$" /tmp/redelivered.txt | tr -d " \\t\\r" | sort)" = "$(sort /var/tmp/.lab_redel)" ]'),
      chk('/tmp/dup.txt 의 목록이 맞다',
          '[ -s /var/tmp/.lab_dup ] && [ -f /tmp/dup.txt ] && [ "$(grep -v "^[[:space:]]*$" /tmp/dup.txt | tr -d " \\t\\r" | sort)" = "$(sort /var/tmp/.lab_dup)" ]'),
      chk('큐의 메시지를 지우지 않았다',
          py('sys.exit(0 if qmsgs("mail.send") == int(open("/var/tmp/.lab_left").read()) else 1)'))])

# 2
b.nt('꺼진 동안 잃는 구독을 기다려 주는 큐로',
     f'검색 색인기 `{R}/indexer.py`(연결 이름 `search-indexer`)는 fanout exchange `price.changes` 의 가격 변경을 받아 `{R}/indexed.log` 에 적습니다. '
     '그런데 색인기를 배포하느라 잠깐 내린 사이에 바뀐 가격은 다시 띄워도 들어오지 않습니다.\n\n'
     '색인기를 고쳐 **꺼져 있던 동안 온 가격 변경도 다시 뜨면 받게** 하세요. 받는 큐 이름은 `search.indexer` 로 하고, 브로커를 다시 시작해도 남는 큐로 만듭니다. '
     f'고친 뒤 지금 도는 색인기를 끄고(`pkill -f "^python3 {R}/indexer.py"`) 새로 띄워 두세요: `setsid nohup python3 {R}/indexer.py > {R}/indexer.out 2>&1 < /dev/null &`.\n\n'
     '채점은 색인기를 띄웠다가 죽이고, 그사이 가격 변경을 보낸 뒤 다시 띄워 그것이 색인되는지 봅니다. '
     '시험 보내기: `rabbitmqadmin publish exchange=price.changes routing_key=x payload=sku-1:990`. 확인: `rabbitmqctl list_queues name durable exclusive auto_delete messages`. ' + WAIT.format(s=8),
     '이름 없이 exclusive 로 만든 큐는 그 연결이 살아 있는 동안만 있습니다. fanout 은 그 순간 묶여 있는 큐에만 복사하고, 묶인 큐가 없으면 버립니다.',
     f"rabbitmqctl list_queues name durable exclusive auto_delete; rabbitmqadmin list bindings source destination\n"
     f"cat > {R}/indexer.py <<'EOF'\n"
     "import pika\n"
     "c = pika.BlockingConnection(pika.ConnectionParameters(\"127.0.0.1\", client_properties={\"connection_name\": \"search-indexer\"}))\n"
     "ch = c.channel()\n"
     "ch.exchange_declare(\"price.changes\", \"fanout\", durable=True)\n"
     "q = ch.queue_declare(\"search.indexer\", durable=True).method.queue  # 꺼져 있어도 남아 메시지를 모아 두는 큐\n"
     "ch.queue_bind(q, \"price.changes\")\n"
     "log = open(\"/srv/mq/indexed.log\", \"a\", buffering=1)\n"
     "def on(ch, m, p, body):\n"
     "    log.write(\"indexed %s\\n\" % body.decode())\n"
     "    ch.basic_ack(m.delivery_tag)  # 색인한 뒤에 처리 확인\n"
     "ch.basic_consume(q, on)\n"
     "ch.start_consuming()\n"
     "EOF\n"
     f"grep -n 'queue_declare\\|basic_ack\\|auto_ack' {R}/indexer.py\n"
     f"pkill -f '^python3 {R}/indexer.py'; sleep 1\n"
     f"setsid nohup python3 {R}/indexer.py > {R}/indexer.out 2>&1 < /dev/null &\n"
     "sleep 2; rabbitmqctl list_queues name durable exclusive consumers\n\n"
     "# exclusive 큐는 연결이 끊기면 바로 지워져, 꺼진 동안 온 메시지는 갈 큐가 없어 버려진다(구독 중에만 받는 최대 한 번).\n"
     "# 이름 있는 durable 큐는 소비자가 없어도 남아 메시지를 모아 둔다. 처리 뒤 ack 까지 하면 처리 도중 죽어도 다시 받는다",
     S2,
     [chk('search.indexer 가 price.changes 에 묶인 durable 큐다',
          py('x = q("search.indexer")\n'
             'bs = [b["source"] for b in api("queues/%2F/search.indexer/bindings")] if x else []\n'
             'sys.exit(0 if x and x["durable"] and not x["exclusive"] and not x["auto_delete"] and "price.changes" in bs else 1)')),
      chk('색인기가 꺼진 동안 온 가격 변경도 다시 뜨면 색인된다',
          py('import subprocess\n'
             'def kill(): subprocess.run(["pkill", "-9", "-f", "^python3 /srv/mq/indexer.py"])\n'
             'def start(): subprocess.Popen(["python3", "/srv/mq/indexer.py"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, cwd="/srv/mq", start_new_session=True)\n'
             'def up():\n'
             '    for i in range(20):\n'
             '        if [r for r in ctl("list_consumers", "queue_name") if r[0] == "search.indexer"]: return True\n'
             '        time.sleep(0.25)\n'
             '    return False\n'
             'kill(); time.sleep(0.5); start()\n'
             'if not up(): sys.exit(1)\n'
             'kill()\n'
             'for i in range(20):\n'
             '    if not [r for r in ctl("list_consumers", "queue_name") if r[0] == "search.indexer"]: break\n'
             '    time.sleep(0.2)\n'
             't = tag(); ev = ["sku-%s-%d:%d" % (t, i, 900 + i) for i in range(4)]\n'
             'for e in ev: pub("price.changes", "x", e)\n'
             'start()\n'
             'for i in range(25):\n'
             '    got = {l.split()[1] for l in open("/srv/mq/indexed.log") if l.startswith("indexed ")}\n'
             '    if set(ev) <= got: sys.exit(0)\n'
             '    time.sleep(0.25)\n'
             'sys.exit(1)'))])

# 3
b.nt('DB 에 쓰고 ack 전에 죽은 결제 작업자의 중복 막기',
     f'결제 작업자 `{R}/charge.py` 는 큐 `payments` 의 결제를 받아 SQLite 장부 `{R}/ledger.db` 의 `ledger` 표에 쓰고 커밋한 뒤 처리 확인(ack)을 보냅니다. '
     '어제 작업자가 커밋과 ack **사이에** 죽었고, 다시 띄우자 브로커가 그 결제를 다시 보내 장부에 같은 결제가 두 번 들어갔습니다.\n\n'
     '1. 작업자를 고쳐 **커밋 뒤 ack 전에 죽어도 같은 결제(`pay_id`)는 장부에 한 번만** 들어가게 하세요. 이미 처리한 결제인지는 **같은 DB 파일 안에** 기록해 판단합니다. '
     '다시 온 결제도 처리를 마친 것으로 ack 해서 큐가 비어야 합니다. `ledger` 표의 칸은 그대로 둡니다.\n'
     f'2. 지금 `{R}/ledger.db` 에 두 번 들어간 결제를 하나만 남기세요. 다른 결제는 그대로 둡니다.\n\n'
     f'시험: `CRASH_AFTER=N python3 {R}/charge.py` 는 N 번째 결제를 커밋한 뒤 ack 전에 죽습니다. 채점은 `LEDGER_DB` 로 빈 DB 파일을 주고 새 결제 10건을 넣어 한 번 죽였다가 다시 돌려 봅니다'
     '(작업자는 2초 동안 새 결제가 없으면 끝납니다. `LEDGER_DB` 를 읽는 줄은 그대로 두세요). ' + SQ + ' ' + WAIT.format(s=12),
     '브로커가 다시 보낸 메시지는 redelivered 표시가 있지만, 표시만 보고 건너뛰면 받아만 두고 처리하지 못한 결제(prefetch)까지 버립니다. 결제 번호로 판단하세요. '
     '장부에 쓰는 것과 "처리했다" 는 기록이 한 트랜잭션에 들어가야 그 사이에 죽어도 어긋나지 않습니다.',
     f"python3 -c 'import sqlite3; print(sqlite3.connect(\"{R}/ledger.db\").execute(\"SELECT pay_id, COUNT(*) FROM ledger GROUP BY pay_id HAVING COUNT(*) > 1\").fetchall())'\n"
     f"python3 -c 'import sqlite3; d = sqlite3.connect(\"{R}/ledger.db\"); d.execute(\"DELETE FROM ledger WHERE rowid NOT IN (SELECT MIN(rowid) FROM ledger GROUP BY pay_id)\"); d.commit()'\n"
     f"python3 - <<'EOF'\n"
     f"p = '{R}/charge.py'; s = open(p).read()\n"
     "s = s.replace('db.commit()\\nc = pika', 'db.execute(\"CREATE TABLE IF NOT EXISTS done (pay_id TEXT PRIMARY KEY)\")\\ndb.commit()\\nc = pika')\n"
     "s = s.replace('    db.execute(\"INSERT INTO ledger VALUES (?, ?, ?)\", (d[\"pay_id\"], d[\"account\"], d[\"amount\"]))\\n    db.commit()\\n',\n"
     "              '    try:\\n        with db:  # 장부와 처리 기록을 한 트랜잭션으로\\n            db.execute(\"INSERT INTO done VALUES (?)\", (d[\"pay_id\"],))\\n'\n"
     "              '            db.execute(\"INSERT INTO ledger VALUES (?, ?, ?)\", (d[\"pay_id\"], d[\"account\"], d[\"amount\"]))\\n'\n"
     "              '    except sqlite3.IntegrityError:\\n        pass  # 이미 처리한 결제\\n')\n"
     "open(p, 'w').write(s)\nEOF\n"
     f"grep -n 'done\\|IntegrityError' {R}/charge.py\n\n"
     "# at-least-once 에서 '처리했는데 ack 전에 죽음' 은 반드시 다시 온다. 받는 쪽이 같은 메시지를 두 번 처리해도 결과가 같게(멱등) 만든다.\n"
     "# 처리 기록(done)과 결과(ledger)를 한 트랜잭션에 넣어야 둘 중 하나만 남는 틈이 없다. 기록을 다른 곳(파일·다른 DB)에 두면 그 사이에 죽을 때 어긋난다",
     S3,
     [chk('지금 장부에 결제마다 한 줄씩만 있다',
          'python3 -c \'import sqlite3, json; w = json.load(open("/var/tmp/.lab_pays")); r = sqlite3.connect("/srv/mq/ledger.db").execute("SELECT pay_id, account, amount FROM ledger ORDER BY pay_id").fetchall(); exit(0 if len(w) == 12 and [list(x) for x in r] == w else 1)\''),
      chk('새 DB 로 한 번 죽였다가 다시 돌려도 결제마다 한 번씩만 들어가고 큐가 빈다',
          py('import subprocess, os, random, sqlite3\n'
             'subprocess.run(["rabbitmqctl", "-q", "purge_queue", "payments"], capture_output=True, timeout=10)\n'
             'f = "/var/tmp/.lab_ledger.db"\n'
             'if os.path.exists(f): os.remove(f)\n'
             't = tag(); ids = ["pay-%s-%d" % (t, i) for i in range(10)]\n'
             'for i in ids: pub("amq.default", "payments", json.dumps({"pay_id": i, "account": "acct-1", "amount": 100}), {"delivery_mode": 2})\n'
             'env = dict(os.environ, LEDGER_DB=f)\n'
             'subprocess.run(["timeout", "8", "python3", "/srv/mq/charge.py"], env=dict(env, CRASH_AFTER=str(random.randint(2, 4))), capture_output=True, cwd="/srv/mq")\n'
             'subprocess.run(["timeout", "8", "python3", "/srv/mq/charge.py"], env=env, capture_output=True, cwd="/srv/mq")\n'
             'rows = sqlite3.connect(f).execute("SELECT pay_id, account, amount FROM ledger").fetchall()\n'
             'ok = sorted(r[0] for r in rows) == sorted(ids) and all(r[1:] == ("acct-1", 100) for r in rows)\n'
             'for i in range(10):\n'
             '    if qmsgs("payments") == 0: break\n'
             '    time.sleep(0.3)\n'
             'sys.exit(0 if ok and qmsgs("payments") == 0 else 1)'))])

# 4
b.nt('두 작업자에서 뒤바뀐 주문 상태 바로잡기',
     f'주문 상태 작업자 둘(`python3 {R}/status_worker.py a`, `… b`)이 큐 `order.status` 를 나눠 받아 SQLite `{R}/status.db` 의 `orders` 표에 주문 상태를 씁니다. '
     '이벤트에는 그 시점의 상태와 **버전**(1 created → 2 paid → 3 shipped)이 실려 옵니다. 결제 확인(paid)은 외부 조회 때문에 1초쯤 걸립니다.\n\n'
     '그런데 이미 배송된(shipped, 버전 3) 주문이 표에는 paid 로 남아 있습니다. 작업자가 둘이라 늦게 끝난 버전 2 가 버전 3 을 덮어썼기 때문입니다.\n\n'
     '작업자를 고쳐 **표에 있는 버전보다 낮거나 같은 버전의 이벤트는 표를 바꾸지 않게** 하세요(그런 이벤트도 ack 는 합니다). 작업자 둘로 나눠 받는 구조와 prefetch 는 그대로 둡니다. '
     f'고친 뒤 두 작업자를 끄고(`pkill -f "^python3 {R}/status_worker.py"`) 다시 띄워 두세요.\n\n'
     f'채점은 `STATUS_DB` 로 빈 DB 파일을 주고 작업자 둘을 띄워 새 주문 이벤트를 보내 봅니다(`STATUS_DB` 를 읽는 줄은 그대로 두세요). 채점은 작업 시간과 상관없이 늦게 도착한 옛 버전·같은 버전 재전송도 따로 보내 봅니다. 시험 보내기: `python3 /var/tmp/.lab_emit.py 주문번호 …`. ' + SQ + ' ' + WAIT.format(s=12),
     '한 큐도 소비자가 여럿이면 처리 끝나는 순서는 보장되지 않습니다. 이벤트가 그때의 상태 전체를 싣고 오므로, 더 새 버전만 반영하면 늦게 온 옛 버전은 버려도 됩니다. '
     '읽고 비교한 뒤 따로 쓰면 두 작업자 사이에 틈이 생기니, 비교와 쓰기를 한 문장으로 하는 방법(SQLite 의 UPSERT)을 찾아보세요.',
     f"python3 -c 'import sqlite3; print(sqlite3.connect(\"{R}/status.db\").execute(\"SELECT * FROM orders\").fetchall())'\n"
     f"python3 - <<'EOF'\n"
     f"p = '{R}/status_worker.py'; s = open(p).read()\n"
     "s = s.replace('db.execute(\"INSERT OR REPLACE INTO orders (id, status, version) VALUES (?, ?, ?)\", (e[\"order\"], e[\"status\"], e[\"version\"]))',\n"
     "              'db.execute(\"INSERT INTO orders (id, status, version) VALUES (?, ?, ?) ON CONFLICT(id) DO UPDATE SET status = excluded.status, version = excluded.version \"\\n'\n"
     "              '               \"WHERE excluded.version > orders.version\", (e[\"order\"], e[\"status\"], e[\"version\"]))')\n"
     "open(p, 'w').write(s)\nEOF\n"
     f"grep -n 'ON CONFLICT' -A1 {R}/status_worker.py\n"
     f"pkill -f '^python3 {R}/status_worker.py'; sleep 1\n"
     f"for w in a b; do setsid nohup python3 {R}/status_worker.py $w > {R}/status-$w.out 2>&1 < /dev/null & done\n"
     "sleep 2; python3 /var/tmp/.lab_emit.py test-1; sleep 3\n"
     f"python3 -c 'import sqlite3; print(sqlite3.connect(\"{R}/status.db\").execute(\"SELECT * FROM orders\").fetchall())'\n\n"
     "# 큐는 내보내는 순서를 지키지만 소비자가 여럿이면 끝나는 순서는 바뀐다. 상태 전체를 싣는 이벤트는 버전을 비교해 더 새 것만 쓰면 된다.\n"
     "# 비교와 쓰기를 한 문장(조건부 UPSERT)으로 해야 두 작업자가 동시에 읽고 쓰는 틈이 없다. '+1' 같은 변화량 이벤트에는 이 방법이 맞지 않는다",
     S4,
     [chk('새 DB 로 작업자 둘을 돌려도 주문마다 마지막 버전(shipped)이 남는다',
          py('import subprocess, os\n'
             'subprocess.run(["pkill", "-f", "^python3 /srv/mq/status_worker.py"])\n'
             'f = "/var/tmp/.lab_status.db"\n'
             'for i in range(20):\n'
             '    if not ctl("list_consumers", "queue_name"): break\n'
             '    time.sleep(0.2)\n'
             'if os.path.exists(f): os.remove(f)\n'
             'subprocess.run(["rabbitmqctl", "-q", "purge_queue", "order.status"], capture_output=True, timeout=10)\n'
             'env = dict(os.environ, STATUS_DB=f)\n'
             'for w in "ab": subprocess.Popen(["python3", "/srv/mq/status_worker.py", w], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, cwd="/srv/mq", start_new_session=True)\n'
             'for i in range(30):\n'
             '    if len(consumers("order.status")) == 2: break\n'
             '    time.sleep(0.2)\n'
             'if len(consumers("order.status")) != 2: sys.exit(1)\n'
             't = "%d" % (time.time_ns() % 1000000); os_ = ["chk-%s-%d" % (t, i) for i in range(3)]\n'
             'subprocess.run(["python3", "/var/tmp/.lab_emit.py"] + os_, capture_output=True, timeout=10)\n'
             'for i in range(30):\n'
             '    time.sleep(0.25)\n'
             '    if qmsgs("order.status") == 0: break\n'
             'time.sleep(1.2)\n'
             'import sqlite3\n'
             'r = dict((x[0], x[1:]) for x in sqlite3.connect(f, timeout=5).execute("SELECT id, status, version FROM orders").fetchall())\n'
             'subprocess.run(["pkill", "-f", "^python3 /srv/mq/status_worker.py"])\n'
             'time.sleep(0.5)\n'
             'for w in "ab": subprocess.Popen(["python3", "/srv/mq/status_worker.py", w], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, cwd="/srv/mq", start_new_session=True)\n'
             'sys.exit(0 if all(r.get(o) == ("shipped", 3) for o in os_) else 1)')),
      chk('늦게 도착한 옛 버전과 같은 버전 재전송이 표를 바꾸지 않는다',
          py('import subprocess, os, sqlite3\n'
             'subprocess.run(["pkill", "-f", "^python3 /srv/mq/status_worker.py"])\n'
             'f = "/var/tmp/.lab_status2.db"\n'
             'for i in range(20):\n'
             '    if not ctl("list_consumers", "queue_name"): break\n'
             '    time.sleep(0.2)\n'
             'if os.path.exists(f): os.remove(f)\n'
             'subprocess.run(["rabbitmqctl", "-q", "purge_queue", "order.status"], capture_output=True, timeout=10)\n'
             'env = dict(os.environ, STATUS_DB=f)\n'
             'for w in "ab": subprocess.Popen(["python3", "/srv/mq/status_worker.py", w], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, cwd="/srv/mq", start_new_session=True)\n'
             'for i in range(30):\n'
             '    if len(consumers("order.status")) == 2: break\n'
             '    time.sleep(0.2)\n'
             'o = "late-%d" % (time.time_ns() % 1000000)\n'
             'def ev(v, s): pub("amq.default", "order.status", json.dumps({"order": o, "version": v, "status": s, "work": 0}))\n'
             'def row():\n'
             '    try: return sqlite3.connect(f, timeout=5).execute("SELECT status, version FROM orders WHERE id = ?", (o,)).fetchone()\n'
             '    except Exception: return None\n'
             'def seen():\n'
             '    n = 0\n'
             '    for w in "ab":\n'
             '        p = "/srv/mq/status-%s.log" % w\n'
             '        if os.path.exists(p): n += sum(1 for l in open(p) if l.startswith(o + " "))\n'
             '    return n\n'
             'def settle(k):\n'
             '    for i in range(15):\n'
             '        if seen() >= k: break\n'
             '        time.sleep(0.2)\n'
             '    time.sleep(0.4)\n'
             'ok = len(consumers("order.status")) == 2\n'
             'ev(3, "shipped"); settle(1)\n'
             'ok = ok and row() == ("shipped", 3)\n'
             'ev(2, "paid"); ev(1, "created"); settle(3)\n'
             'ok = ok and row() == ("shipped", 3)\n'
             'ev(3, "cancelled"); settle(4)\n'
             'ok = ok and row() == ("shipped", 3)\n'
             'subprocess.run(["pkill", "-f", "^python3 /srv/mq/status_worker.py"])\n'
             'time.sleep(0.5)\n'
             'for w in "ab": subprocess.Popen(["python3", "/srv/mq/status_worker.py", w], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL, cwd="/srv/mq", start_new_session=True)\n'
             'sys.exit(0 if ok else 1)'))])

# 5
b.nt('다시 보낼 때마다 새 번호를 붙이는 생산자',
     f'주문 생산자 `{R}/send_orders.py` 는 `{R}/orders.txt` 의 주문을 큐 `orders` 로 보내고, 발행 확인(confirm) 응답을 못 받으면 같은 주문을 다시 보냅니다. '
     f'주문 작업자 `{R}/order_worker.py` 는 메시지의 `message_id` 로 이미 처리한 메시지를 걸러 `{R}/created.log` 에 주문을 만듭니다.\n\n'
     f'그런데 응답이 늦었던 날은 같은 주문이 `created.log` 에 두 번 만들어졌습니다(`FLAKY=1 python3 {R}/send_orders.py` 로 3건마다 응답을 한 번 잃은 상황을 흉내 냅니다).\n\n'
     '**생산자를 고쳐** 다시 보내더라도 작업자가 같은 주문을 한 번만 만들게 하세요. 작업자는 고치지 않습니다(채점은 원래 작업자로 돌려 봅니다). '
     f'채점은 큐를 비우고 새 주문 목록으로 `FLAKY=1` 생산자와 작업자를 돌려 봅니다. 기록: `{R}/sender.log`. ' + WAIT.format(s=10),
     '"응답을 못 받았다" 는 것이 "브로커가 못 받았다" 는 뜻은 아닙니다. 다시 보낸 메시지가 처음 메시지와 같은 것임을 작업자가 알 수 있어야 합니다. 지금은 시도마다 무엇이 달라지는지 보세요.',
     f"grep -c '^created ' {R}/created.log; sort {R}/created.log | uniq -d\n"
     f"sed -n '/for attempt/,/mid = /p' {R}/send_orders.py\n"
     f"sed -i 's/^        mid = str(uuid.uuid4())$/        mid = \"order-\" + oid  # 같은 주문은 몇 번을 보내도 같은 번호/' {R}/send_orders.py\n"
     f"grep -n 'mid = ' {R}/send_orders.py\n"
     f"rabbitmqctl purge_queue orders; cd {R} && FLAKY=1 python3 send_orders.py && python3 order_worker.py; sort {R}/created.log | uniq -d\n\n"
     "# 생산자는 확인을 못 받으면 다시 보낼 수밖에 없고(적어도 한 번), 그 사이 첫 메시지가 이미 들어가 있으면 중복이 된다.\n"
     "# 받는 쪽이 거르려면 같은 일에는 늘 같은 id 가 붙어야 한다. 시도마다 새 uuid 를 만들면 거르기가 아무것도 못 거른다",
     S5,
     [chk('새 주문으로 FLAKY 생산자와 원래 작업자를 돌려도 주문마다 한 번씩만 만들어진다',
          py('import subprocess, os\n'
             'subprocess.run(["rabbitmqctl", "-q", "purge_queue", "orders"], capture_output=True, timeout=10)\n'
             'for f in ["/var/tmp/.lab_seen.db", "/var/tmp/.lab_created.log"]:\n'
             '    if os.path.exists(f): os.remove(f)\n'
             't = "%d" % (time.time_ns() % 1000000); ids = ["ord-c%s-%d" % (t, i) for i in range(7)]\n'
             'open("/srv/mq/orders.txt", "w").write("\\n".join(ids) + "\\n")\n'
             'nr = lambda: sum(1 for l in open("/srv/mq/sender.log") if l.startswith("retry ")) if os.path.exists("/srv/mq/sender.log") else 0\n'
             'r0 = nr()\n'
             'subprocess.run(["timeout", "8", "python3", "/srv/mq/send_orders.py"], env=dict(os.environ, FLAKY="1"), capture_output=True, cwd="/srv/mq")\n'
             'r = nr() - r0\n'
             'subprocess.run(["timeout", "8", "python3", "/var/tmp/.lab_worker5.py"], env=dict(os.environ, SEEN_DB="/var/tmp/.lab_seen.db", CREATED_LOG="/var/tmp/.lab_created.log"), capture_output=True, cwd="/srv/mq")\n'
             'got = [l.split()[1] for l in open("/var/tmp/.lab_created.log") if l.startswith("created ")]\n'
             'sys.exit(0 if sorted(got) == sorted(ids) and r >= 3 else 1)'))])

b.choice('최대 한 번(at-most-once)이 알맞은 곳',
         '처리 확인을 받자마자 보내는(auto_ack) 소비자는 작업자가 죽으면 받아 둔 메시지를 잃지만, 같은 메시지를 두 번 처리하는 일은 없습니다. 이런 "최대 한 번" 전달이 가장 알맞은 곳은?',
         '보기마다 메시지 하나를 잃었을 때의 손해와 두 번 처리했을 때의 손해 가운데 어느 쪽이 큰지 따져 보세요.',
         ['카드 결제 승인 요청: 결제가 두 번 되면 고객 불만이 크니 잃더라도 한 번만 처리한다',
          '지도 화면의 배달 기사 위치: 1초마다 새 위치가 와서 몇 개 잃어도 곧 덮인다',
          '주문 생성 이벤트: 주문이 빠지면 안 되니 소비자가 받자마자 확인해 빨리 넘긴다',
          '회원 탈퇴 처리: 개인정보를 지우는 일이라 실패하면 다시 시도하지 않고 넘어간다'], 1,
         '최대 한 번은 잃어도 괜찮은 데이터에 맞습니다. 위치·시세·모니터링 값처럼 곧 새 값이 오는 데이터는 하나 잃어도 다음 값이 덮고, 다시 보내는 비용이 더 큽니다. '
         '결제는 잃으면 더 큰 문제라 적어도 한 번 + 멱등 처리(결제 번호로 거르기)로 중복을 막습니다. 주문 생성을 받자마자 확인하면 오히려 잃을 수 있고, '
         '탈퇴 처리는 반드시 끝나야 하는 일이라 다시 시도해야 합니다.')

b.fill('처리 확인을 보내는 때와 전달 보장',
       '소비자가 처리 확인(ack)을 언제 보내느냐에 따라 작업자가 죽었을 때 생기는 일이 달라집니다. 빈칸에 알맞은 전달 보장을 고르세요.',
       '죽었을 때 메시지가 큐로 돌아오는지, 이미 한 일이 다시 오는지를 따져 보세요.',
       '# 받자마자 ack(auto_ack=True) 하고 처리 → 처리 중 죽으면 잃는다: {0}\n'
       '# 처리를 끝낸 뒤 ack → 처리 뒤 ack 전에 죽으면 다시 온다: {1}',
       ['at-least-once', 'at-most-once', 'exactly-once', 'best-effort-twice'], [1, 0],
       'ack 를 먼저 보내면 브로커는 메시지를 지우므로 처리 중에 죽으면 다시 오지 않습니다. 최대 한 번(at-most-once)입니다. '
       '처리 뒤에 ack 하면 ack 전에 죽은 메시지는 다시 오므로 잃지는 않지만 두 번 처리될 수 있습니다. 적어도 한 번(at-least-once)입니다. '
       '정확히 한 번(exactly-once)은 브로커의 ack 만으로는 얻을 수 없고, 적어도 한 번에 받는 쪽의 멱등 처리(같은 id 거르기)를 더해 결과를 한 번으로 만듭니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# 이 명령은 한 번만 돌린다. 다시 엿보면 모두 redelivered 가 True 로 바뀐다
rabbitmqadmin get queue=mail.send count=30

# redelivered 가 True 인 메시지의 payload 를 적는다
cat > /tmp/redelivered.txt <<'EOF'
mail-1152-07
mail-1152-08
mail-1152-09
mail-1152-10
mail-1152-11
mail-1152-12
EOF

# 그 가운데 보낸 기록에 있는 것만 적는다
cat /srv/mq/sent.log
echo 'mail-1152-07' > /tmp/dup.txt

# 브로커는 ack 받지 못한 메시지를 연결이 끊길 때 돌려놓고 redelivered 를 붙인다. 작업자가 받아만 두고 보지 못한 메시지(prefetch)도 포함된다.
# 묶음 ack 는 마지막 ack 뒤에 처리한 것까지 다시 오게 해 중복 범위를 넓힌다. at-least-once 에서는 redelivered 메시지를 '이미 했을 수도 있는 일' 로 다룬다''',
    2: '''rabbitmqctl list_queues name durable exclusive auto_delete; rabbitmqadmin list bindings source destination

# 이름 있는 durable 큐를 써서, 꺼져 있는 동안에도 큐가 남아 메시지를 모으게 한다
```edit /srv/mq/indexer.py
 ch.exchange_declare("price.changes", "fanout", durable=True)
-q = ch.queue_declare("", exclusive=True).method.queue  # 이름은 브로커가 짓는다
+q = ch.queue_declare("search.indexer", durable=True).method.queue  # 꺼져 있어도 남아 메시지를 모아 두는 큐
 ch.queue_bind(q, "price.changes")
```

# 받자마자가 아니라 색인한 뒤에 처리 확인을 보낸다
```edit /srv/mq/indexer.py
 def on(ch, m, p, body):
-    log.write("indexed %s\\n" % body.decode())  # 검색 색인의 가격을 고쳤다
-ch.basic_consume(q, on, auto_ack=True)
+    log.write("indexed %s\\n" % body.decode())
+    ch.basic_ack(m.delivery_tag)  # 색인한 뒤에 처리 확인
+ch.basic_consume(q, on)
 ch.start_consuming()
```

# 고친 코드로 다시 띄운다
pkill -f indexer.py; sleep 1; nohup python3 /srv/mq/indexer.py > /srv/mq/indexer.out 2>&1 &
sleep 2; rabbitmqctl list_queues name durable exclusive consumers

# exclusive 큐는 연결이 끊기면 바로 지워져, 꺼진 동안 온 메시지는 갈 큐가 없어 버려진다(구독 중에만 받는 최대 한 번).
# 이름 있는 durable 큐는 소비자가 없어도 남아 메시지를 모아 둔다. 처리 뒤 ack 까지 하면 처리 도중 죽어도 다시 받는다''',
    3: '''# 두 번 적힌 결제를 찾고, 결제마다 첫 줄만 남긴다
python3 -c 'import sqlite3; print(sqlite3.connect("/srv/mq/ledger.db").execute("SELECT pay_id, COUNT(*) FROM ledger GROUP BY pay_id HAVING COUNT(*) > 1").fetchall())'
python3 -c 'import sqlite3; d = sqlite3.connect("/srv/mq/ledger.db"); d.execute("DELETE FROM ledger WHERE rowid NOT IN (SELECT MIN(rowid) FROM ledger GROUP BY pay_id)"); d.commit()'

# 처리한 결제 번호를 적는 표를 만든다. 기본 키라 같은 번호는 한 번만 들어간다
```edit /srv/mq/charge.py
 db.execute("CREATE TABLE IF NOT EXISTS ledger (pay_id TEXT, account TEXT, amount INTEGER)")
+db.execute("CREATE TABLE IF NOT EXISTS done (pay_id TEXT PRIMARY KEY)")
```

# 새로 들어갔을 때(rowcount 1)만 장부에 쓴다. 둘은 같은 commit 에 들어간다
```edit /srv/mq/charge.py
-    db.execute("INSERT INTO ledger VALUES (?, ?, ?)", (d["pay_id"], d["account"], d["amount"]))
+    if db.execute("INSERT OR IGNORE INTO done VALUES (?)", (d["pay_id"],)).rowcount:
+        db.execute("INSERT INTO ledger VALUES (?, ?, ?)", (d["pay_id"], d["account"], d["amount"]))
```

# at-least-once 에서 '처리했는데 ack 전에 죽음' 은 반드시 다시 온다. 받는 쪽이 같은 메시지를 두 번 처리해도 결과가 같게(멱등) 만든다.
# 처리 기록(done)과 결과(ledger)를 한 트랜잭션에 넣어야 둘 중 하나만 남는 틈이 없다. 기록을 다른 곳(파일·다른 DB)에 두면 그 사이에 죽을 때 어긋난다''',
    4: '''python3 -c 'import sqlite3; print(sqlite3.connect("/srv/mq/status.db").execute("SELECT * FROM orders").fetchall())'

# 이미 있는 주문이면, 새로 온 버전이 더 클 때만 덮어쓴다
```edit /srv/mq/status_worker.py
-    db.execute("INSERT OR REPLACE INTO orders (id, status, version) VALUES (?, ?, ?)", (e["order"], e["status"], e["version"]))
+    db.execute("INSERT INTO orders (id, status, version) VALUES (?, ?, ?) ON CONFLICT(id) DO UPDATE SET status = excluded.status, version = excluded.version WHERE excluded.version > orders.version", (e["order"], e["status"], e["version"]))
```

# 두 작업자를 고친 코드로 다시 띄운다
pkill -f status_worker.py; sleep 1; for w in a b; do nohup python3 /srv/mq/status_worker.py $w > /srv/mq/status-$w.out 2>&1 & done

# 시험 주문을 보내 본다. test-1 줄이 shipped(3)로 남아야 한다. 전에 이미 덮인 옛 주문은 paid(2) 그대로다
python3 /var/tmp/.lab_emit.py test-1; sleep 4; python3 -c 'import sqlite3; print(sqlite3.connect("/srv/mq/status.db").execute("SELECT * FROM orders").fetchall())'

# 큐는 내보내는 순서를 지키지만 소비자가 여럿이면 끝나는 순서는 바뀐다. 상태 전체를 싣는 이벤트는 버전을 비교해 더 새 것만 쓰면 된다.
# 비교와 쓰기를 한 문장(조건부 UPSERT)으로 해야 두 작업자가 동시에 읽고 쓰는 틈이 없다. '+1' 같은 변화량 이벤트에는 이 방법이 맞지 않는다''',
    5: '''grep -c '^created ' /srv/mq/created.log; sort /srv/mq/created.log | uniq -d
cat /srv/mq/send_orders.py

# 시도할 때마다 새 번호를 만들지 않고 주문 번호로 정한다
```edit /srv/mq/send_orders.py
     for attempt in range(3):
-        mid = str(uuid.uuid4())
+        mid = "order-" + oid
         try:
```

# 옛 기록을 비우고, 응답이 끊기는 상황(FLAKY=1)을 흉내 내 다시 보낸다. 겹친 주문이 없어야 한다
: > /srv/mq/created.log; rabbitmqctl purge_queue orders; cd /srv/mq && FLAKY=1 python3 send_orders.py && python3 order_worker.py; sort /srv/mq/created.log | uniq -d

# 생산자는 확인을 못 받으면 다시 보낼 수밖에 없고(적어도 한 번), 그 사이 첫 메시지가 이미 들어가 있으면 중복이 된다.
# 받는 쪽이 거르려면 같은 일에는 늘 같은 id 가 붙어야 한다. 시도마다 새 uuid 를 만들면 거르기가 아무것도 못 거른다'''
})

if __name__ == '__main__':
    preview(b)
