import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from set1470 import setup, py, WAIT, R
# 세트 1480: 메시지 큐 단원 147(메시지 큐 기초) 실습 — 진짜 RabbitMQ 로 하는 기초 손연습. 단원 147, 세트 1368 뒤에 둔다.
# 근거: 2026-12-18 조정자 지시(단원 147 은 실습 비율이 22% 로 가장 낮다). 1368 은 같은 기초(direct·fanout·topic·재시작에 잃는 메시지)를 출력 파일과 손 추적으로 다뤘고,
#   66 은 퀴즈다. 이 세트는 진짜 브로커(linux-rabbitmq, RabbitMQ 3.9.27)에서 학습자가 직접 만들고 보내고 꺼내 본다. 공통 setup·체크 도구는 set1470.py 에 있다.
# 이 이미지에서 확인한 것(3.9.27): durable 큐에 delivery_mode 없이 넣은 메시지와 durable 이 아닌 큐는 `rabbitmqctl stop_app; start_app` 뒤 사라지고,
#   durable 큐의 delivery_mode=2 메시지는 남는다(재시작 약 6.6초라 채점은 재시작하지 않고 큐·메시지 속성으로 본다). 같은 이름 큐를 durable 값만 바꿔 선언하면
#   PRECONDITION_FAILED. 연결이 끊기면 ack 안 된 메시지는 곧바로 ready 로 돌아온다. nack(requeue=False) 는 큐의 DLX 로 간다.
# 비교한 세트: 66(퀴즈: exchange 종류·topic 패턴·ack·prefetch·durable·DLX), 1368(출력·손 추적: direct 정확 일치·fanout·버려지는 topic 키·바인딩 더하기·
#   재시작에 잃는 큐·기본 exchange·mandatory), 1012(출력: unacked·topic·재시작 큐·DLX), 1470(진짜: AE 정책·prefetch 0·TTL 재시도·쿼럼 큐·SAC),
#   1471(진짜 장애: 알람·멈춘 소비자 unacked 되살리기·연결 누수·독 메시지·DL 사유), 1203(Redis: ack 시점). 겹치지 않게 진짜라서 의미 있는 기초만 골랐다:
#   1 요구대로 fanout·direct exchange 와 바인딩을 직접 만들기(1368 은 읽기), 2 topic 의 `*`·`#` 경계(단어 0개, 정확히 한 단어)를 숨은 탐침으로 확인,
#   3 큐 durable + 메시지 persistent 를 둘 다 고치기(앱의 durable=False 재선언이 PRECONDITION_FAILED 로 막히는 함정 포함),
#   4 auto_ack 작업자가 죽으면 잃는 메시지를 수동 ack 로 고치기(채점이 실제로 죽여 본다), 5 nack 의 requeue true/false 를 실패 종류에 맞게 고르기(DLQ 로 가는지 본다),
#   6 messages 가 ready+unacked 합이라는 것과 소비자 없는 큐 읽기. 객관식은 여러 큐에 복사된 메시지의 ack, 빈칸은 rabbitmqadmin get 의 ackmode.
# 학습자는 root, 채점은 dash. 기대값은 /var/tmp/.lab_* (위협 모델 안).

# 체크용: 표 머리 옵션 없이 rabbitmqctl 을 부른다(set1470 의 ctl 은 list_ 명령 전용이라 purge_queue·delete_queue 에 --no-table-headers 를 붙이면 거부된다)
RQ = 'import subprocess\ndef rq(*a): return subprocess.run(["rabbitmqctl", "-q"] + list(a), capture_output=True, timeout=10).returncode\n'

# 1·2 는 setup 이 노드만 띄운다
S1 = setup('')
S2 = setup('rabbitmqadmin declare exchange name=logs type=topic durable=true >/dev/null\n')

# 3: durable 이 아닌 큐에 persistent 가 아닌 메시지를 넣는 송장 발송 스크립트
SENDER = '''import pika
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", client_properties={"connection_name": "invoice-sender"}))
ch = c.channel()
ch.queue_declare("invoices")  # 큐가 없으면 만든다
n = 0
for l in open("/srv/mq/invoices.txt"):
    if l.strip():
        ch.basic_publish("", "invoices", l.strip().encode())
        n += 1
c.close()
print("sent %d invoices" % n)
'''
S3 = setup(r''': > /srv/mq/invoices.txt
for i in $(seq 1 8); do echo "INV-$(( 10000 + RANDOM % 90000 ))-$i" >> /srv/mq/invoices.txt; done
sort /srv/mq/invoices.txt > /var/tmp/.lab_inv
python3 /srv/mq/send_invoices.py >/dev/null
[ "$(rabbitmqctl -q --no-table-headers list_queues name messages | awk '$1 == "invoices" {print $2}')" = 8 ]
''', [('/srv/mq/send_invoices.py', SENDER)])

# 4: auto_ack 로 받는 사진 줄이기 작업자. CRASH_AFTER=N 이면 N 건 처리 뒤 다음 메시지를 받자마자 죽는다
WORKER4 = '''import os, pika
CRASH_AFTER = int(os.environ.get("CRASH_AFTER", "0"))  # 시험용: N 건을 처리한 뒤 죽는다(0 이면 안 죽는다)
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", client_properties={"connection_name": "resize-worker"}))
ch = c.channel()
log = open("/srv/mq/done.log", "a", buffering=1)
done = 0

def work(body):
    log.write("done %s\\n" % body.decode())  # 사진을 줄였다고 친다

# 2초 동안 새 메시지가 없으면 끝난다
for m, p, body in ch.consume("resize", auto_ack=True, inactivity_timeout=2):
    if m is None:
        break
    if CRASH_AFTER and done >= CRASH_AFTER:
        print("crash!", flush=True)
        os._exit(1)  # 처리 도중 프로세스가 죽은 상황
    work(body)
    done += 1
print("idle, %d done" % done)
'''
S4 = setup(r'''rabbitmqadmin declare queue name=resize durable=true >/dev/null
for i in $(seq 1 10); do rabbitmqadmin publish routing_key=resize payload=photo-$i.jpg >/dev/null; done
: > /srv/mq/done.log
''', [('/srv/mq/worker.py', WORKER4)])

# 5: 실패하면 무조건 다시 넣는 주문 작업자. 큐 orders 의 DLX 는 orders.dlx(fanout) → orders.dlq
WORKER5 = '''import json, pika
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", client_properties={"connection_name": "order-worker"}))
ch = c.channel()
log = open("/srv/mq/done.log", "a", buffering=1)

class Invalid(Exception):
    """주문 형식이 틀렸다. 몇 번을 다시 해도 실패한다"""

class Busy(Exception):
    """재고 DB 가 잠깐 바쁘다. 조금 뒤 다시 하면 성공한다"""

def handle(body, redelivered):
    try:
        d = json.loads(body)
    except ValueError:
        raise Invalid("not json")
    if "sku" not in d:
        raise Invalid("no sku")
    if d.get("busy") and not redelivered:
        raise Busy("stock db busy")  # 처음 받았을 때만 바쁘다
    log.write("done %s\\n" % d["id"])

# 2초 동안 새 메시지가 없으면 끝난다
for m, p, body in ch.consume("orders", inactivity_timeout=2):
    if m is None:
        break
    try:
        handle(body, m.redelivered)
        ch.basic_ack(m.delivery_tag)
    except Exception as e:
        print("fail:", e, flush=True)
        ch.basic_nack(m.delivery_tag, requeue=True)  # 실패하면 무조건 큐에 다시 넣는다
print("idle")
'''
S5 = setup(r'''rabbitmqadmin declare exchange name=orders.dlx type=fanout durable=true >/dev/null
rabbitmqadmin declare queue name=orders.dlq durable=true >/dev/null
rabbitmqadmin declare binding source=orders.dlx destination=orders.dlq >/dev/null
rabbitmqadmin declare queue name=orders durable=true arguments='{"x-dead-letter-exchange": "orders.dlx"}' >/dev/null
rabbitmqadmin publish routing_key=orders payload='{"id": "o-1", "sku": "A1"}' >/dev/null
rabbitmqadmin publish routing_key=orders payload='{"id": "o-2", "sku": "B7", "busy": true}' >/dev/null
rabbitmqadmin publish routing_key=orders payload='{"id": "o-3"}' >/dev/null
rabbitmqadmin publish routing_key=orders payload='order o-4 sku=C2' >/dev/null
rabbitmqadmin publish routing_key=orders payload='{"id": "o-5", "sku": "D9"}' >/dev/null
: > /srv/mq/done.log
''', [('/srv/mq/worker.py', WORKER5)])

# 6: 큐 넷. reports 는 ack 하지 않는 소비자가 prefetch 만큼 쥐고 있고, 하나는 소비자 없이 쌓인다
HOLDER = '''import pika, sys
q, n = sys.argv[1], int(sys.argv[2])
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", client_properties={"connection_name": q + "-app"}))
ch = c.channel()
ch.basic_qos(prefetch_count=n)
def on(ch, m, p, body):
    if n == 1000:
        ch.basic_ack(m.delivery_tag)  # 바로 처리하는 앱
    # 아니면 처리 확인(ack)을 보내지 않고 쥐고만 있다
ch.basic_consume(q, on)
ch.start_consuming()
'''
S6 = setup(r'''U=$(( 3 + RANDOM % 7 )); T=$(( 20 + RANDOM % 25 )); X=$(( 5 + RANDOM % 30 ))
NOC=$(printf 'thumbnails\nemails\naudit\n' | shuf -n1)
for q in reports thumbnails emails audit; do rabbitmqadmin declare queue name=$q durable=true >/dev/null; done
python3 - "$T" "$X" "$NOC" <<'EOF'
import pika, sys
t, x, noc = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1")); ch = c.channel()
for i in range(t): ch.basic_publish("", "reports", ("report-%d" % i).encode())
for i in range(x): ch.basic_publish("", noc, ("job-%d" % i).encode())
c.close()
EOF
cd /srv/mq
setsid nohup python3 /srv/mq/holder.py reports $U > /dev/null 2>&1 < /dev/null &
for q in thumbnails emails audit; do
  [ $q = $NOC ] || { setsid nohup python3 /srv/mq/holder.py $q 1000 > /dev/null 2>&1 < /dev/null & }
done
cd /
for i in $(seq 1 50); do [ "$(qv reports messages_unacknowledged)" = $U ] && break; sleep 0.2; done
[ "$(qv reports messages_unacknowledged)" = $U ]
for i in $(seq 1 50); do [ "$(rabbitmqctl -q --no-table-headers list_queues name consumers | awk '$2 > 0' | wc -l)" = 3 ] && break; sleep 0.2; done
echo "$(( T - U )) $U" > /var/tmp/.lab_ru; echo $NOC > /var/tmp/.lab_noc
''', [('/srv/mq/holder.py', HOLDER)])


b = SetBuilder(1480, '진짜 RabbitMQ 기초 손연습: exchange 종류와 바인딩 만들기, topic 패턴의 경계, 재시작에도 남는 큐와 메시지, 죽어도 잃지 않는 ack, nack 으로 다시 넣기와 버리기, 쌓인 양 읽기',
               '진짜 RabbitMQ 3.9 노드를 문제마다 새로 띄우고, exchange·큐·바인딩을 직접 만들고 메시지를 보내고 꺼내 보며 기초를 손으로 익힙니다. '
               'fanout·direct·topic 이 메시지를 어디로 보내는지, durable 큐와 persistent 메시지가 각각 무엇을 지키는지, 처리 확인(ack)을 언제 보내야 작업자가 죽어도 잃지 않는지, '
               '실패한 메시지를 다시 넣을지 버릴지를 실제로 해 보고, 큐에 쌓인 양을 읽습니다. 작업자는 실습 안에서 도는 짧은 파이썬(pika) 프로그램이고 학습자가 직접 고칩니다. '
               '문제를 열 때 노드를 띄우느라 터미널이 열리기까지 10초 안팎 걸립니다.',
               'linux-rabbitmq', '메시지 큐', 147, 130, '🐇',
               [{"title": "RabbitMQ: AMQP 0-9-1 Model Explained (exchange types, bindings)", "url": "https://www.rabbitmq.com/tutorials/amqp-concepts"},
                {"title": "RabbitMQ Tutorial: Topics", "url": "https://www.rabbitmq.com/tutorials/tutorial-five-python"},
                {"title": "RabbitMQ: Queues (durability)", "url": "https://www.rabbitmq.com/docs/queues#durability"},
                {"title": "RabbitMQ: Consumer Acknowledgements and Publisher Confirms", "url": "https://www.rabbitmq.com/docs/confirms"},
                {"title": "RabbitMQ: Negative Acknowledgements", "url": "https://www.rabbitmq.com/docs/nack"},
                {"title": "RabbitMQ: rabbitmqctl list_queues", "url": "https://www.rabbitmq.com/docs/man/rabbitmqctl.8#list_queues"}], 1480)
b.use_case = '실제 RabbitMQ 에서 요구대로 exchange 와 바인딩을 만들고, 재시작과 작업자 장애에도 메시지를 잃지 않게 큐·메시지·ack 를 설정하고, 큐에 쌓인 양을 바르게 읽을 수 있어요.'

# 1
b.nt('요구대로 fanout·direct exchange 만들기',
     '알림·주문 서비스가 쓸 exchange 와 큐를 처음부터 만듭니다. 모두 **durable** 로 만드세요.\n\n'
     '1. 알림: exchange `notify` 로 보낸 메시지는 라우팅 키와 상관없이 큐 `notify.mail`·`notify.sms`·`notify.push` **셋 모두**에 들어가야 합니다.\n'
     '2. 주문: exchange `orders` 로 보낸 메시지는 라우팅 키가 **정확히** `kr` 이면 큐 `orders.kr`, `jp` 이면 `orders.jp` 로 갑니다. '
     '아시아 집계 큐 `orders.asia` 는 `kr`·`jp` 를 둘 다 받습니다. 그 밖의 키(예: `us`)는 어느 큐에도 가지 않습니다.\n\n'
     '만들기: `rabbitmqadmin declare exchange name=이름 type=종류 durable=true`, `rabbitmqadmin declare queue name=이름 durable=true`, '
     '`rabbitmqadmin declare binding source=exchange destination=큐 routing_key=키`. 시험 보내기: `rabbitmqadmin publish exchange=이름 routing_key=키 payload=내용` '
     '(어디에도 안 가면 "Message published but NOT routed"). 확인: `rabbitmqctl list_queues name messages`, `rabbitmqadmin list bindings source destination routing_key`.\n\n'
     + WAIT.format(s=8),
     'exchange 종류마다 바인딩 키를 쓰는 방식이 다릅니다. 하나는 키를 아예 보지 않고, 하나는 글자 그대로 같은지만 봅니다. 큐 하나에 바인딩을 여러 개 달 수 있습니다.',
     "rabbitmqadmin declare exchange name=notify type=fanout durable=true\n"
     "for q in mail sms push; do rabbitmqadmin declare queue name=notify.$q durable=true; rabbitmqadmin declare binding source=notify destination=notify.$q; done\n"
     "rabbitmqadmin declare exchange name=orders type=direct durable=true\n"
     "for q in kr jp asia; do rabbitmqadmin declare queue name=orders.$q durable=true; done\n"
     "rabbitmqadmin declare binding source=orders destination=orders.kr routing_key=kr\n"
     "rabbitmqadmin declare binding source=orders destination=orders.jp routing_key=jp\n"
     "rabbitmqadmin declare binding source=orders destination=orders.asia routing_key=kr\n"
     "rabbitmqadmin declare binding source=orders destination=orders.asia routing_key=jp\n"
     "rabbitmqadmin publish exchange=orders routing_key=us payload=test\n\n"
     "# fanout 은 라우팅 키를 보지 않고 묶인 큐 모두에 복사한다. direct 는 바인딩 키와 글자 그대로 같은 큐에만 보낸다.\n"
     "# 한 큐가 키 두 개를 받으려면 바인딩을 두 개 단다. 맞는 바인딩이 없는 메시지는 조용히 버려진다",
     S1,
     [chk('exchange·큐가 모두 durable 이고 종류가 맞다',
          py('e1, e2 = api("exchanges/%2F/notify"), api("exchanges/%2F/orders")\n'
             'if (e1["type"], e2["type"]) != ("fanout", "direct") or not (e1["durable"] and e2["durable"]): sys.exit(1)\n'
             'qs = [q(n) for n in ["notify.mail", "notify.sms", "notify.push", "orders.kr", "orders.jp", "orders.asia"]]\n'
             'sys.exit(0 if all(x and x["durable"] for x in qs) else 1)')),
      chk('notify 로 보낸 메시지가 키와 상관없이 세 큐 모두에 간다',
          py('t = tag()\n'
             'if not pub("notify", "x" + t[-5:], t): sys.exit(1)\n'
             'time.sleep(0.3)\n'
             'sys.exit(0 if all(any(m["payload"] == t for m in take(n)) for n in ["notify.mail", "notify.sms", "notify.push"]) else 1)')),
      chk('orders 는 kr·jp 를 정확히 맞는 큐와 orders.asia 로만 보내고 다른 키는 버린다',
          py('want = {"kr": {"orders.kr", "orders.asia"}, "jp": {"orders.jp", "orders.asia"}, "us": set(), "KR": set(), "kr.seoul": set()}\n'
             'ts = {}\n'
             'for k in want:\n'
             '    ts[k] = tag() + k; pub("orders", k, ts[k])\n'
             'time.sleep(0.3)\n'
             'got = {n: {m["payload"] for m in take(n)} for n in ["orders.kr", "orders.jp", "orders.asia"]}\n'
             'sys.exit(0 if all({n for n in got if ts[k] in got[n]} == want[k] for k in want) else 1)'))])

# 2
b.nt('topic 패턴의 `*` 와 `#` 경계 맞추기',
     'topic exchange `logs` 에는 `서비스.레벨.지역` 꼴의 키로 로그가 옵니다(예: `pay.error.kr`). 다만 감사 로그는 `audit` 한 단어로만 오기도 하고, `audit.login.kr.web` 처럼 더 길게 오기도 합니다.\n\n'
     'durable 큐 둘을 만들고 `logs` 에 바인딩하세요.\n'
     '- `audit.all`: 첫 단어가 `audit` 인 키는 **단어 수와 상관없이 모두** 받습니다. 키가 `audit` 하나뿐인 것도 받습니다. `auditor.x.kr` 처럼 첫 단어가 다르면 받지 않습니다.\n'
     '- `alerts`: 서비스는 아무거나, 레벨이 `critical`, 지역이 붙은 **딱 세 단어** 키만 받습니다. `pay.critical` 이나 `pay.critical.kr.retry` 는 받지 않습니다.\n\n'
     'topic 바인딩 키에서 `*` 는 단어 하나, `#` 는 단어 0개 이상입니다(단어는 `.` 으로 나뉩니다). '
     '시험: `rabbitmqadmin publish exchange=logs routing_key=키 payload=내용` 뒤 `rabbitmqadmin get queue=큐 count=10`. 채점은 여기 적은 것 말고 다른 키로도 보내 봅니다. '
     + WAIT.format(s=8),
     '`audit.*` 은 `audit` 한 단어짜리와 네 단어짜리를 놓칩니다. `#` 는 비어 있어도 됩니다. 세 단어로 고정하려면 `#` 대신 `*` 를 씁니다.',
     "rabbitmqadmin declare queue name=audit.all durable=true\n"
     "rabbitmqadmin declare queue name=alerts durable=true\n"
     "rabbitmqadmin declare binding source=logs destination=audit.all routing_key='audit.#'\n"
     "rabbitmqadmin declare binding source=logs destination=alerts routing_key='*.critical.*'\n"
     "rabbitmqadmin publish exchange=logs routing_key=audit payload=t1\n"
     "rabbitmqadmin get queue=audit.all count=10\n\n"
     "# `#` 는 단어 0개 이상이라 'audit.#' 는 audit 하나뿐인 키와 audit.a.b.c 를 모두 받는다. 'audit.*' 은 정확히 두 단어만 받는다.\n"
     "# `*` 는 정확히 한 단어라 '*.critical.*' 는 세 단어 키만 받는다. 'auditor' 는 다른 단어라 'audit.#' 에 걸리지 않는다",
     S2,
     [chk('두 큐가 durable 로 있고 logs 는 그대로 topic 이다',
          py('e = api("exchanges/%2F/logs"); a, c = q("audit.all"), q("alerts")\n'
             'sys.exit(0 if e["type"] == "topic" and a and c and a["durable"] and c["durable"] else 1)')),
      chk('여러 키를 보냈을 때 두 큐가 받아야 할 것만 받는다',
          py('cases = [("audit", "A"), ("audit.login", "A"), ("audit.login.kr.web", "A"), ("audit.critical.kr", "AC"), ("auditor.info.kr", ""),\n'
             '         ("pay.audit.kr", ""), ("pay.critical.kr", "C"), ("db.critical.jp", "C"), ("pay.critical", ""), ("pay.critical.kr.retry", ""), ("pay.error.kr", "")]\n'
             'ts = {}\n'
             'for k, w in cases:\n'
             '    ts[k] = tag() + "-" + k; pub("logs", k, ts[k])\n'
             'time.sleep(0.3)\n'
             'ga = {m["payload"] for m in take("audit.all")}; gc = {m["payload"] for m in take("alerts")}\n'
             'sys.exit(0 if all((ts[k] in ga) == ("A" in w) and (ts[k] in gc) == ("C" in w) for k, w in cases) else 1)'))])

# 3
b.nt('재시작해도 남는 큐와 메시지',
     f'송장 발송 스크립트 `{R}/send_invoices.py` 가 `{R}/invoices.txt` 의 송장 8건을 큐 `invoices` 에 넣었습니다. 그런데 브로커를 다시 시작하면(`rabbitmqctl stop_app` 뒤 `rabbitmqctl start_app`) '
     '큐와 송장이 모두 사라집니다. 지금 한 번 해 봐도 됩니다(스크립트를 다시 돌리면 다시 들어갑니다).\n\n'
     '**브로커를 다시 시작해도 `invoices` 큐와 송장 8건이 남게** 고치세요.\n'
     '- 스크립트를 고쳐 `python3 /srv/mq/send_invoices.py` 로 다시 돌리세요. 큐에는 송장 8건이 **한 벌만** 있어야 합니다(잘못 넣었으면 `rabbitmqctl purge_queue invoices` 로 비우고 다시).\n'
     '- 고친 뒤 실제로 다시 시작해서 8건이 남는지 확인하세요. 다시 시작은 6~7초 걸립니다.\n\n'
     '`rabbitmqctl list_queues name durable messages` 로 큐가 durable 인지 봅니다. 파이썬 pika 에서 큐 선언은 `ch.queue_declare("이름", durable=True)`, '
     '메시지 속성은 `ch.basic_publish(exchange, key, body, pika.BasicProperties(delivery_mode=2))` 꼴입니다. ' + WAIT.format(s=10),
     '지켜야 할 것이 두 가지입니다. 큐 정의(durable)와 메시지 하나하나(persistent, delivery_mode=2). 이미 있는 큐를 durable 값만 바꿔 다시 선언하면 거부되니 큐를 먼저 지웁니다.',
     "rabbitmqctl list_queues name durable messages\n"
     "rabbitmqctl delete_queue invoices\n"
     f"sed -i 's/ch.queue_declare(\"invoices\")/ch.queue_declare(\"invoices\", durable=True)/; "
     f"s/l.strip().encode())/l.strip().encode(), pika.BasicProperties(delivery_mode=2))/' {R}/send_invoices.py\n"
     f"python3 {R}/send_invoices.py\n"
     "rabbitmqctl stop_app; rabbitmqctl start_app\n"
     "sleep 1; rabbitmqctl list_queues name durable messages\n\n"
     "# durable 은 큐 정의만 지킨다. 그 안의 메시지는 delivery_mode=2(persistent)로 보낸 것만 디스크에 남아 재시작 뒤 살아난다.\n"
     "# 큐의 durable 값은 바꿀 수 없어 다른 값으로 다시 선언하면 PRECONDITION_FAILED 다. 큐를 지우고, 앱의 선언도 같이 고친다",
     S3,
     [chk('invoices 가 durable 큐다', py('x = q("invoices"); sys.exit(0 if x and x["durable"] else 1)')),
      chk('송장 8건이 한 벌만 있고 모두 persistent 다',
          py('ms = api("queues/%2F/invoices/get", {"count": 100, "ackmode": "reject_requeue_true", "encoding": "auto"})\n'
             'want = sorted(l.strip() for l in open("/var/tmp/.lab_inv") if l.strip())\n'
             'ok = len(want) == 8 and sorted(m["payload"] for m in ms) == want and all(isinstance(m["properties"], dict) and m["properties"].get("delivery_mode") == 2 for m in ms)\n'
             'sys.exit(0 if ok else 1)')),
      chk('고친 스크립트로 보내면 durable 큐에 persistent 메시지로 들어간다',
          f'cp {R}/send_invoices.py /var/tmp/.lab_s.py && sed -i -e "s#/srv/mq/invoices.txt#/var/tmp/.lab_inv2#" -e "s#[\\"\']invoices[\\"\']#\\"lab.probe\\"#g" /var/tmp/.lab_s.py && '
          'echo probe-$(date +%s%N) > /var/tmp/.lab_inv2 && ' +
          py(RQ +
             'rq("delete_queue", "lab.probe")\n'
             'subprocess.run(["python3", "/var/tmp/.lab_s.py"], capture_output=True, timeout=10)\n'
             'p = open("/var/tmp/.lab_inv2").read().strip()\n'
             'x = q("lab.probe"); ms = take("lab.probe") if x else []\n'
             'rq("delete_queue", "lab.probe")\n'
             'sys.exit(0 if x and x["durable"] and len(ms) == 1 and ms[0]["payload"] == p and ms[0]["properties"].get("delivery_mode") == 2 else 1)'))])

# 4
b.nt('작업자가 죽어도 잃지 않게 처리 확인(ack) 고치기',
     f'사진 줄이기 작업자 `{R}/worker.py` 는 큐 `resize` 를 읽어 처리하고 `{R}/done.log` 에 남깁니다(2초 동안 새 메시지가 없으면 끝납니다). '
     f'`CRASH_AFTER=3 python3 {R}/worker.py` 로 돌리면 3건을 처리한 뒤 죽는 상황을 흉내 냅니다. 해 보면 큐에 남아 있던 일 7건까지 사라집니다.\n\n'
     '작업자를 고쳐 **처리 도중 죽어도 아직 처리하지 못한 일은 큐에 남게** 하세요. 죽지 않을 때는 지금처럼 모두 처리하고 끝나야 합니다. '
     '채점은 큐를 비우고 새 일 10건을 넣은 뒤 `CRASH_AFTER=3` 으로 한 번, 그냥 한 번 돌려 봅니다.\n\n'
     '`rabbitmqctl list_queues name messages_ready messages_unacknowledged` 로 큐를 봅니다. pika 에서 처리 확인은 `ch.basic_ack(m.delivery_tag)` 입니다. ' + WAIT.format(s=8),
     '`auto_ack=True` 는 브로커가 메시지를 보내는 순간 처리된 것으로 칩니다. 처리 확인을 일이 끝난 **뒤에** 직접 보내야, 확인 못 받은 메시지가 연결이 끊길 때 큐로 돌아옵니다.',
     f"CRASH_AFTER=3 python3 {R}/worker.py; rabbitmqctl list_queues name messages\n"
     f"sed -i 's/auto_ack=True/auto_ack=False/; s/^    work(body)$/    work(body)\\n    ch.basic_ack(m.delivery_tag)/' {R}/worker.py\n"
     f"grep -n 'auto_ack\\|basic_ack' {R}/worker.py\n"
     "for i in $(seq 1 10); do rabbitmqadmin publish routing_key=resize payload=retry-$i.jpg; done\n"
     f"CRASH_AFTER=3 python3 {R}/worker.py; rabbitmqctl list_queues name messages_ready messages_unacknowledged\n\n"
     "# auto_ack 이면 브로커가 보내는 즉시 지운다. prefetch 상한도 없어 큐의 일을 한꺼번에 받아 두었다가 죽으면 모두 잃는다.\n"
     "# 수동 ack 는 처리한 뒤 보낸다. 확인 안 된 메시지는 연결이 끊기면 ready 로 돌아와 다른 작업자가 받는다(대신 두 번 처리될 수 있다)",
     S4,
     [chk('3건 처리 뒤 죽으면 나머지 7건이 큐에 남는다',
          py(RQ + 'import os\n'
             'rq("purge_queue", "resize")\n'
             'ts = [tag() + "-%d" % i for i in range(10)]\n'
             'for t in ts: pub("amq.default", "resize", t)\n'
             'n0 = sum(1 for _ in open("/srv/mq/done.log"))\n'
             'subprocess.run(["timeout", "8", "python3", "/srv/mq/worker.py"], env=dict(os.environ, CRASH_AFTER="3"), capture_output=True, cwd="/srv/mq")\n'
             'done = [l.split()[1] for l in list(open("/srv/mq/done.log"))[n0:] if l.startswith("done ")]\n'
             'if done != ts[:3]: sys.exit(1)\n'
             'for i in range(20):\n'
             '    left = sorted(m["payload"] for m in peek("resize"))\n'
             '    if len(left) >= 7: break\n'
             '    time.sleep(0.2)\n'
             'sys.exit(0 if left == sorted(ts[3:]) else 1)')),
      chk('죽지 않으면 남은 일을 모두 처리하고 큐가 빈다',
          py('import subprocess\n'
             'left = sorted(m["payload"] for m in peek("resize"))\n'
             'if len(left) != 7: sys.exit(1)\n'
             'n0 = sum(1 for _ in open("/srv/mq/done.log"))\n'
             'subprocess.run(["timeout", "8", "python3", "/srv/mq/worker.py"], capture_output=True, cwd="/srv/mq")\n'
             'done = sorted(l.split()[1] for l in list(open("/srv/mq/done.log"))[n0:] if l.startswith("done "))\n'
             'for i in range(15):\n'
             '    if qmsgs("resize") == 0: break\n'
             '    time.sleep(0.2)\n'
             'sys.exit(0 if done == left and qmsgs("resize") == 0 else 1)'))])

# 5
b.nt('실패한 메시지를 다시 넣을지 버릴지 고르기(nack)',
     f'주문 작업자 `{R}/worker.py` 는 큐 `orders` 를 읽고, 실패하면 무조건 `basic_nack(..., requeue=True)` 로 큐에 다시 넣습니다. '
     '실패는 두 가지입니다.\n'
     '- `Invalid`: 주문 형식이 틀렸습니다. 몇 번을 다시 해도 실패하니 **다시 넣지 말고** 버려야 합니다. 큐 `orders` 에는 dead letter exchange 가 걸려 있어 버린 메시지는 `orders.dlq` 에 모입니다.\n'
     '- `Busy`: 재고 DB 가 잠깐 바쁩니다. **다시 넣으면** 다음에는 성공합니다.\n\n'
     f'지금 `python3 {R}/worker.py` 를 돌리면 형식이 틀린 주문이 끝없이 되돌아와 끝나지 않습니다(Ctrl+C 로 멈춥니다). '
     '작업자를 고쳐 **틀린 주문은 `orders.dlq` 로 가고, 바쁨으로 실패한 주문은 다시 받아 처리되게** 한 뒤 돌려서 `orders` 를 비우세요. '
     f'처리한 주문은 `{R}/done.log` 에 남습니다. 채점은 새 주문들을 넣고 작업자를 한 번 더 돌려 봅니다.\n\n'
     '확인: `rabbitmqctl list_queues name messages`, `rabbitmqadmin get queue=orders.dlq count=10`. ' + WAIT.format(s=8),
     '실패 종류마다 "다시 해서 나아질 실패인가" 를 생각해 보세요. nack 에는 큐에 되돌릴지 정하는 인자가 있고, 되돌리지 않은 메시지는 큐의 dead letter exchange 로 갑니다.',
     f"cd {R}\n"
     "python3 - <<'EOF'\n"
     "p = '/srv/mq/worker.py'\n"
     "s = open(p).read()\n"
     "old = '''    except Exception as e:\n        print(\"fail:\", e, flush=True)\n        ch.basic_nack(m.delivery_tag, requeue=True)  # 실패하면 무조건 큐에 다시 넣는다\n'''\n"
     "new = '''    except Invalid as e:\n        print(\"invalid:\", e, flush=True)\n        ch.basic_nack(m.delivery_tag, requeue=False)  # 다시 해도 안 된다 -> DLQ\n"
     "    except Busy as e:\n        print(\"busy:\", e, flush=True)\n        ch.basic_nack(m.delivery_tag, requeue=True)  # 잠깐 뒤 다시\n'''\n"
     "assert old in s\n"
     "open(p, 'w').write(s.replace(old, new))\n"
     "EOF\n"
     "python3 worker.py\n"
     "rabbitmqctl list_queues name messages; rabbitmqadmin get queue=orders.dlq count=10\n\n"
     "# requeue=True 는 같은 큐로 되돌린다(redelivered 표시). 다시 해도 안 되는 메시지를 되돌리면 끝없이 돌며 다른 메시지를 막는다.\n"
     "# requeue=False(또는 basic_reject)는 큐에서 빼고, 큐에 DLX 가 있으면 그리로 보낸다. 없으면 그냥 버려진다",
     S5,
     [chk('작업자가 끝나고 틀린 주문은 DLQ 로, 나머지는 한 번씩 처리된다',
          py(RQ +
             'rq("purge_queue", "orders"); rq("purge_queue", "orders.dlq")\n'
             't = tag()\n'
             'ok = ["%s-ok%d" % (t, i) for i in range(2)]; busy = ["%s-busy%d" % (t, i) for i in range(2)]\n'
             'bad = [json.dumps({"id": t + "-nosku"}), t + "-notjson"]\n'
             'for i in ok: pub("amq.default", "orders", json.dumps({"id": i, "sku": "X1"}))\n'
             'for i in busy: pub("amq.default", "orders", json.dumps({"id": i, "sku": "X2", "busy": True}))\n'
             'for x in bad: pub("amq.default", "orders", x)\n'
             'n0 = sum(1 for _ in open("/srv/mq/done.log"))\n'
             'r = subprocess.run(["timeout", "7", "python3", "/srv/mq/worker.py"], capture_output=True, cwd="/srv/mq")\n'
             'if r.returncode != 0: sys.exit(1)\n'
             'done = sorted(l.split()[1] for l in list(open("/srv/mq/done.log"))[n0:] if l.startswith("done "))\n'
             'if done != sorted(ok + busy): sys.exit(1)\n'
             'time.sleep(0.3)\n'
             'dl = sorted(m["payload"] for m in take("orders.dlq"))\n'
             'sys.exit(0 if dl == sorted(bad) and qmsgs("orders") == 0 else 1)'))])

# 6
b.nt('큐에 쌓인 양 바르게 읽기',
     '큐 넷(`reports`·`thumbnails`·`emails`·`audit`)을 앱들이 읽고 있습니다. 상황을 보고 `/tmp/queues.txt` 에 두 줄을 쓰세요.\n\n'
     '1. 첫 줄: 큐 `reports` 에서 **소비자에게 아직 안 간 메시지 수**와 **소비자가 받아 갔지만 처리 확인(ack)을 안 보낸 메시지 수**를 빈칸 하나로 띄워 `ready unacked` 꼴로(예: `12 3`).\n'
     '2. 둘째 줄: 메시지가 쌓여 있는데 **소비자가 하나도 붙어 있지 않은** 큐 이름.\n\n'
     '`rabbitmqctl list_queues` 뒤에 보고 싶은 칸 이름을 적습니다. 쓸 수 있는 칸은 `rabbitmqctl list_queues --help` 에 있습니다(예: `name messages consumers`). '
     '`rabbitmqctl -q --no-table-headers list_queues name messages` 처럼 `-q --no-table-headers` 를 붙이면 안내·머리 줄 없이 값만 나와 awk 로 다루기 쉽습니다. ' + WAIT.format(s=12),
     '`messages` 는 두 수의 합입니다. `messages_ready`, `messages_unacknowledged`, `consumers` 칸을 따로 보세요.',
     "rabbitmqctl list_queues name messages messages_ready messages_unacknowledged consumers\n"
     "{ rabbitmqctl -q --no-table-headers list_queues name messages_ready messages_unacknowledged | awk '$1 == \"reports\" {print $2, $3}'\n"
     "  rabbitmqctl -q --no-table-headers list_queues name messages consumers | awk '$2 > 0 && $3 == 0 {print $1}'; } > /tmp/queues.txt\n"
     "cat /tmp/queues.txt\n\n"
     "# messages = messages_ready(아직 안 보낸 것) + messages_unacknowledged(보냈지만 ack 를 기다리는 것). unacked 는 소비자의 prefetch 만큼까지 쌓인다.\n"
     "# unacked 가 줄지 않으면 소비자가 멈췄거나 ack 를 잊은 것이다. 소비자 0 인 큐는 아무도 읽지 않아 계속 쌓인다",
     S6,
     [chk('첫 줄의 ready unacked 가 맞다',
          '[ -s /var/tmp/.lab_ru ] && [ "$(sed -n 1p /tmp/queues.txt | tr -s " \t" " " | sed "s/^ //; s/ $//")" = "$(cat /var/tmp/.lab_ru)" ]'),
      chk('둘째 줄의 큐 이름이 맞다',
          '[ -s /var/tmp/.lab_noc ] && [ "$(sed -n 2p /tmp/queues.txt | tr -d "[:space:]")" = "$(cat /var/tmp/.lab_noc)" ] && [ "$(grep -c . /tmp/queues.txt)" = 2 ]')])

b.choice('여러 큐에 복사된 메시지의 처리 확인',
         'fanout exchange `notify` 에 큐 `notify.mail`·`notify.sms` 가 묶여 있습니다. 메시지 하나를 보낸 뒤, 메일 앱이 `notify.mail` 에서 그 메시지를 받아 처리 확인(ack)을 보냈습니다. '
         '`notify.sms` 에 들어간 같은 메시지는 어떻게 될까요?',
         '메시지가 exchange 를 지나 큐에 들어가는 순간을 떠올려 보세요.',
         ['그대로 남는다. 큐마다 따로 사본을 갖고, ack 는 그 큐의 사본만 지운다',
          '함께 지워진다. 같은 메시지 ID 라서 한 큐의 ack 가 모든 사본에 적용된다',
          'sms 앱이 받기 전까지는 mail 쪽 ack 가 보류되었다가 둘이 함께 지워진다',
          'exchange 가 ack 를 받아 sms 쪽 사본을 dead letter 로 돌린다'], 0,
         'exchange 는 메시지를 묶인 큐마다 하나씩 복사해 넣고, 그 뒤로 각 큐의 사본은 서로 상관없이 처리됩니다. ack 는 소비자가 받은 그 큐의 그 배달에만 적용됩니다. '
         'exchange 는 메시지를 저장하거나 ack 를 받지 않고, 메시지 ID 로 사본을 묶지도 않습니다. 그래서 fanout 으로 여러 서비스에 나눠 줄 때 한 서비스가 느려도 다른 서비스 큐에는 영향이 없습니다.')

b.fill('꺼내서 확인하고 큐에서 지우기',
       '큐 `orders.dlq` 의 맨 앞 메시지 하나를 꺼내 내용을 확인하고, **큐에서 지우려고**(다시 넣지 않음) 합니다. 빈칸을 고르세요.',
       '`rabbitmqadmin get` 의 기본값은 꺼낸 뒤 다시 넣습니다.',
       'rabbitmqadmin get queue=orders.dlq count=1 ackmode={0}',
       ['ack_requeue_false', 'ack_requeue_true', 'reject_requeue_true', 'auto_ack'], [0],
       '`ackmode=ack_requeue_false` 는 꺼낸 메시지를 처리한 것으로 확인해 큐에서 지웁니다. `ack_requeue_true`(기본값)와 `reject_requeue_true` 는 꺼낸 뒤 큐에 다시 넣으므로 보기만 하는 셈이고, '
       '`auto_ack` 는 rabbitmqadmin 의 ackmode 값이 아닙니다(클라이언트 라이브러리의 소비 옵션 이름입니다).')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    3: '''rabbitmqctl list_queues name durable messages

# durable 은 만든 뒤 바꿀 수 없어 큐를 지우고 다시 만들게 한다
rabbitmqctl delete_queue invoices

# 재시작 뒤에도 큐가 남게 durable 로 만든다
```edit /srv/mq/send_invoices.py
 ch = c.channel()
-ch.queue_declare("invoices")  # 큐가 없으면 만든다
+ch.queue_declare("invoices", durable=True)  # 큐가 없으면 만든다
 n = 0
```

# 메시지도 디스크에 남게(persistent) 보낸다
```edit /srv/mq/send_invoices.py
     if l.strip():
-        ch.basic_publish("", "invoices", l.strip().encode())
+        ch.basic_publish("", "invoices", l.strip().encode(), pika.BasicProperties(delivery_mode=2))
         n += 1
```

# 송장은 한 벌만 있어야 하니 고친 뒤에 한 번만 보낸다
python3 /srv/mq/send_invoices.py

# 노드를 껐다 켜도 큐와 메시지가 남아 있어야 한다
rabbitmqctl stop_app; rabbitmqctl start_app; rabbitmqctl list_queues name durable messages

# durable 은 큐 정의만 지킨다. 그 안의 메시지는 delivery_mode=2(persistent)로 보낸 것만 디스크에 남아 재시작 뒤 살아난다.
# 큐의 durable 값은 바꿀 수 없어 다른 값으로 다시 선언하면 PRECONDITION_FAILED 다. 큐를 지우고, 앱의 선언도 같이 고친다''',
    4: '''CRASH_AFTER=3 python3 /srv/mq/worker.py; rabbitmqctl list_queues name messages

# 받자마자 지우지 않고 처리 확인(ack)을 기다리게 한다
```edit /srv/mq/worker.py
 # 2초 동안 새 메시지가 없으면 끝난다
-for m, p, body in ch.consume("resize", auto_ack=True, inactivity_timeout=2):
+for m, p, body in ch.consume("resize", auto_ack=False, inactivity_timeout=2):
     if m is None:
```

# 작업이 끝난 뒤에 확인을 보낸다
```edit /srv/mq/worker.py
     work(body)
+    ch.basic_ack(m.delivery_tag)
     done += 1
```

# 작업을 넣고 3건째에 죽여 본다. 나머지가 큐에 남아 있어야 한다
for i in $(seq 1 10); do rabbitmqadmin publish routing_key=resize payload=retry-$i.jpg; done
CRASH_AFTER=3 python3 /srv/mq/worker.py; rabbitmqctl list_queues name messages_ready messages_unacknowledged

# auto_ack 이면 브로커가 보내는 즉시 지운다. prefetch 상한도 없어 큐의 일을 한꺼번에 받아 두었다가 죽으면 모두 잃는다.
# 수동 ack 는 처리한 뒤 보낸다. 확인 안 된 메시지는 연결이 끊기면 ready 로 돌아와 다른 작업자가 받는다(대신 두 번 처리될 수 있다)''',
    5: '''# 다시 해도 안 되는 오류는 되돌리지 않고(DLQ 로 간다), 잠깐 바쁜 것만 되돌린다
```edit /srv/mq/worker.py
-    except Exception as e:
-        print("fail:", e, flush=True)
-        ch.basic_nack(m.delivery_tag, requeue=True)  # 실패하면 무조건 큐에 다시 넣는다
+    except Invalid as e:
+        print("invalid:", e, flush=True)
+        ch.basic_nack(m.delivery_tag, requeue=False)
+    except Busy as e:
+        print("busy:", e, flush=True)
+        ch.basic_nack(m.delivery_tag, requeue=True)
```

python3 /srv/mq/worker.py
rabbitmqctl list_queues name messages; rabbitmqadmin get queue=orders.dlq count=10

# requeue=True 는 같은 큐로 되돌린다(redelivered 표시). 다시 해도 안 되는 메시지를 되돌리면 끝없이 돌며 다른 메시지를 막는다.
# requeue=False(또는 basic_reject)는 큐에서 빼고, 큐에 DLX 가 있으면 그리로 보낸다. 없으면 그냥 버려진다''',
    6: EX + '''# reports 줄의 ready·unacked 와, messages 는 있는데 consumers 가 0 인 큐를 찾는다
rabbitmqctl list_queues name messages messages_ready messages_unacknowledged consumers

cat > /tmp/queues.txt <<'EOF'
22 6
audit
EOF

# messages = messages_ready(아직 안 보낸 것) + messages_unacknowledged(보냈지만 ack 를 기다리는 것). unacked 는 소비자의 prefetch 만큼까지 쌓인다.
# unacked 가 줄지 않으면 소비자가 멈췄거나 ack 를 잊은 것이다. 소비자 0 인 큐는 아무도 읽지 않아 계속 쌓인다'''
}, no_run=[3, 5])

if __name__ == '__main__':
    preview(b)
