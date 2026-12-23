import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from set1470 import setup, py, WAIT, R
# 세트 1490: 메시지 큐 단원 147(메시지 큐 기초) 실습 — 진짜 RabbitMQ 로 하는 "보내는 쪽" 기초. 단원 147, 세트 1480 뒤에 둔다.
# 근거: 2026-12-18 조정자 지시(단원 147 은 실습 비율 30% 로 분야에서 가장 낮다, 발행 쪽 신뢰성 기초). 1480 은 받는 쪽 기초(exchange·바인딩·durable·ack·nack·쌓인 양),
#   1368 은 같은 기초를 출력·손 추적으로, 1470·1471 은 운영·장애를 다뤘다. 이 세트는 생산자가 "보냈다" 고 믿는 것과 브로커가 실제로 한 일의 차이를 진짜 브로커에서 본다.
# 샌드박스 linux-rabbitmq(RabbitMQ 3.9.27, python3-pika). 공통 setup·체크 도구는 set1470.py 에 있다.
# 이 이미지에서 확인한 것(3.9.27, pika 1.2):
#   - x-overflow=reject-publish 큐가 꽉 차면 confirm 모드 채널의 basic_publish 가 NackError 를 낸다. confirm 이 없으면 아무 오류 없이 지나간다. 그 뒤에도 채널은 계속 쓸 수 있다.
#   - confirm 모드에서도 바인딩이 없어 버려진 메시지는 ack 된다(오류 없음). mandatory=True 를 붙이면 UnroutableError 가 난다.
#   - x-max-priority=10 큐에서 priority 가 10 을 넘는 메시지는 10 으로 다뤄진다. 같은 우선순위 안에서는 넣은 순서다. priority 가 없는 큐는 속성을 무시한다.
#   - headers exchange 바인딩의 x-match all/any 는 문자열 헤더 값과 그대로 비교한다. rabbitmqadmin list bindings 의 arguments 칸은 비어 보인다(HTTP API 에는 있다).
#   - BlockingConnection.call_later 로 답을 늦게 보내면 RPC 답이 요청 순서와 다르게 도착한다.
# 비교한 세트: 66(퀴즈: exchange 종류·ack·prefetch·durable·DLX), 1368(출력·손 추적, 7번 빈칸이 mandatory 옵션 이름), 1480(진짜: fanout·direct·topic 만들기·durable·ack·nack·쌓인 양·ackmode),
#   1470(진짜 운영: AE·prefetch 0·TTL 재시도·쿼럼·SAC·HTTP 기본 exchange), 1471(진짜 장애), 1205(출력: reject-publish 동작 읽기·빈칸), 1465(Redis 우선순위 큐), 101·86(퀴즈).
#   겹치지 않게 고른 각도: 1 confirm 을 켜서 브로커가 거절한 발행만 따로 두기(1205 는 출력 읽기·빈칸), 2 confirm 만으로는 못 잡는 버려진 메시지를 mandatory 로 잡기
#   (1368:7 은 옵션 이름 빈칸, 여기는 confirm 과 mandatory 의 차이를 코드로), 3 우선순위 큐 새로 만들고 생산자에 priority 붙이기, 4 RPC 답장 큐와 correlation_id(새 각도),
#   5 headers exchange 의 x-match all/any(1480 은 fanout·direct·topic). 객관식은 confirm ack 의 뜻, 빈칸은 직접 답장(direct reply-to) 이름.
# 학습자는 root, 채점은 dash. 기대값은 /var/tmp/.lab_* (위협 모델 안).

# 1: 결제 요청 큐 pay.request 는 상한 5, 넘치면 새 발행을 거절한다(reject-publish). 소비자는 점검으로 멈춰 있고 이미 오래된 요청이 몇 개 있다
SENDPAY = '''import pika
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", client_properties={"connection_name": "pay-sender"}))
ch = c.channel()
sent = open("/srv/mq/sent.log", "a", buffering=1)
for l in open("/srv/mq/requests.txt"):
    rid = l.strip()
    if not rid:
        continue
    ch.basic_publish("", "pay.request", rid.encode(), pika.BasicProperties(delivery_mode=2, message_id=rid))
    sent.write(rid + "\\n")  # 보냈다고 기록한다
c.close()
'''
S1 = setup(r'''rabbitmqadmin declare queue name=pay.request durable=true arguments='{"x-max-length": 5, "x-overflow": "reject-publish"}' >/dev/null
K=$(( 1 + RANDOM % 3 )); for i in $(seq 1 $K); do rabbitmqadmin publish routing_key=pay.request payload=old-$i >/dev/null; done
S=$(( 1000 + RANDOM % 9000 )); for i in $(seq 1 8); do echo "pay-$S-$i"; done > /srv/mq/requests.txt
python3 /srv/mq/send_pay.py
[ "$(grep -c . /srv/mq/sent.log)" = 8 ]
''', [('/srv/mq/send_pay.py', SENDPAY)])

# 2: 주문 이벤트 생산자. confirm 은 켜져 있지만 바인딩이 없는 키(coupon 등)도 "delivered" 로 기록한다
SENDEV = '''import pika
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", client_properties={"connection_name": "event-sender"}))
ch = c.channel()
ch.confirm_delivery()  # 브로커가 받았다고 확인(ack)해야 basic_publish 가 끝난다
log = open("/srv/mq/delivered.log", "a", buffering=1)
for l in open("/srv/mq/events.txt"):
    if not l.strip():
        continue
    key, eid = l.split()
    ch.basic_publish("shop", key, eid.encode(), pika.BasicProperties(delivery_mode=2))
    log.write("%s %s\\n" % (key, eid))  # 확인을 받았으니 전달됐다고 기록한다
c.close()
'''
S2 = setup(r'''rabbitmqadmin declare exchange name=shop type=direct durable=true >/dev/null
for q in orders refunds; do rabbitmqadmin declare queue name=$q durable=true >/dev/null; done
rabbitmqadmin declare binding source=shop destination=orders routing_key=order >/dev/null
rabbitmqadmin declare binding source=shop destination=refunds routing_key=refund >/dev/null
S=$(( 1000 + RANDOM % 9000 ))
for i in $(seq 1 10); do
  case $(( RANDOM % 5 )) in 0|1) k=order ;; 2) k=refund ;; 3) k=coupon ;; *) k=Order ;; esac
  echo "$k ev-$S-$i"
done > /srv/mq/events.txt
echo "coupon ev-$S-11" >> /srv/mq/events.txt
python3 /srv/mq/send_events.py
''', [('/srv/mq/send_events.py', SENDEV)])

# 3: 상담 티켓. 큐 support.tickets 에는 우선순위가 없고, 생산자는 VIP 표시를 헤더에만 단다. 밀린 일반 티켓이 6건 있다
TICKET = '''import pika, sys
tier, tid = sys.argv[1], sys.argv[2]  # 사용: python3 open_ticket.py normal|vip 티켓번호
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", client_properties={"connection_name": "ticket-api"}))
ch = c.channel()
ch.basic_publish("support", "ticket", tid.encode(), pika.BasicProperties(delivery_mode=2, headers={"tier": tier}))
c.close()
'''
S3 = setup(r'''rabbitmqadmin declare exchange name=support type=direct durable=true >/dev/null
rabbitmqadmin declare queue name=support.tickets durable=true >/dev/null
rabbitmqadmin declare binding source=support destination=support.tickets routing_key=ticket >/dev/null
S=$(( 1000 + RANDOM % 9000 )); for i in $(seq 1 6); do python3 /srv/mq/open_ticket.py normal "old-$S-$i"; done
[ "$(rabbitmqctl -q --no-table-headers list_queues name messages | awk '$1 == "support.tickets" {print $2}')" = 6 ]
''', [('/srv/mq/open_ticket.py', TICKET)])

# 4: 가격 조회 RPC. 서버는 SKU 마다 걸리는 시간이 달라 답이 요청 순서와 다르게 간다. 클라이언트는 모두가 함께 쓰는 답장 큐에서 온 순서대로 읽는다
PRICESRV = '''import pika, hashlib, random
salt = open("/var/tmp/.lab_salt").read().strip()
def h(s): return int(hashlib.sha256((salt + s).encode()).hexdigest(), 16)
def price(sku): return 1000 + h(sku) % 90000
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", client_properties={"connection_name": "price-service"}))
ch = c.channel()
ch.queue_declare("rpc.price", durable=True)
log = open("/srv/mq/price_server.log", "a", buffering=1)
def on(ch, m, p, body):
    sku = body.decode().strip()
    log.write("request sku=%s reply_to=%s correlation_id=%s\\n" % (sku, p.reply_to, p.correlation_id))
    ch.basic_ack(m.delivery_tag)
    if not p.reply_to:
        return
    reply = lambda: ch.basic_publish("", p.reply_to, str(price(sku)).encode(), pika.BasicProperties(correlation_id=p.correlation_id))
    c.call_later(0.2 + (h("d" + sku) % 5) * 0.25, reply)  # 재고 DB 조회 시간이 SKU 마다 다르다
ch.basic_qos(prefetch_count=20)
ch.basic_consume("rpc.price", on)
ch.start_consuming()
'''
ASK = '''import pika, sys
skus = sys.argv[1:]  # 사용: python3 ask_price.py SKU [SKU ...]  → 줄마다 "SKU 가격"
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", client_properties={"connection_name": "price-client"}))
ch = c.channel()
ch.queue_declare("price.replies")  # 답장 큐
for s in skus:
    ch.basic_publish("", "rpc.price", s.encode(), pika.BasicProperties(reply_to="price.replies"))
answers = []
for m, p, body in ch.consume("price.replies", auto_ack=True, inactivity_timeout=5):
    if m is None:
        break
    answers.append(body.decode())
    if len(answers) == len(skus):
        break
for s, a in zip(skus, answers):
    print(s, a)
c.close()
'''
S4 = setup(r'''head -c 12 /dev/urandom | od -An -tx1 | tr -d ' \n' > /var/tmp/.lab_salt
setsid nohup python3 /srv/mq/price_server.py > /srv/mq/price_server.out 2>&1 < /dev/null &
for i in $(seq 1 50); do conn price-service && break; sleep 0.2; done
conn price-service
''', [('/srv/mq/price_server.py', PRICESRV), ('/srv/mq/ask_price.py', ASK)])

# 5: 문서 처리용 headers exchange docs 만 있다
S5 = setup('rabbitmqadmin declare exchange name=docs type=headers durable=true >/dev/null\n')


b = SetBuilder(1490, '진짜 RabbitMQ 보내는 쪽 기초: 거절된 발행 잡기, 확인을 받고도 버려진 메시지, 우선순위 큐, 답장 큐와 correlation_id, 헤더로 보내기',
               '생산자가 "보냈다" 고 기록한 것과 브로커가 실제로 한 일이 다를 수 있습니다. 진짜 RabbitMQ 3.9 노드에서 발행 확인(publisher confirm)과 mandatory 로 '
               '거절·버려진 메시지를 잡고, 급한 메시지를 먼저 꺼내는 우선순위 큐, 요청-응답(RPC)의 답장 큐와 correlation_id, 헤더로 보내는 exchange 를 직접 만들고 고칩니다. '
               '생산자·서버는 파이썬(pika) 프로그램이라 코드를 고쳐 다시 돌려 봅니다. 문제를 열 때 노드를 띄우느라 터미널이 열리기까지 10초 안팎 걸립니다.',
               'linux-rabbitmq', '메시지 큐', 147, 131, '🐇',
               [{"title": "RabbitMQ: Consumer Acknowledgements and Publisher Confirms", "url": "https://www.rabbitmq.com/docs/confirms"},
                {"title": "RabbitMQ: Publishers (mandatory flag, returned messages)", "url": "https://www.rabbitmq.com/docs/publishers#unroutable"},
                {"title": "RabbitMQ: Queue Length Limit (reject-publish)", "url": "https://www.rabbitmq.com/docs/maxlength"},
                {"title": "RabbitMQ: Priority Queue Support", "url": "https://www.rabbitmq.com/docs/priority"},
                {"title": "RabbitMQ Tutorial: Remote procedure call (RPC)", "url": "https://www.rabbitmq.com/tutorials/tutorial-six-python"},
                {"title": "RabbitMQ: Direct Reply-to", "url": "https://www.rabbitmq.com/docs/direct-reply-to"},
                {"title": "RabbitMQ: AMQP 0-9-1 Model Explained (headers exchange)", "url": "https://www.rabbitmq.com/tutorials/amqp-concepts#exchange-headers"}], 1490)
b.use_case = '실제 RabbitMQ 생산자 코드에서 거절되거나 버려진 메시지를 놓치지 않게 확인을 붙이고, 우선순위·요청-응답·헤더 라우팅을 바르게 만들 수 있어요.'

PYS = 'pika 문서: `ch.confirm_delivery()` 로 발행 확인을 켜면, 브로커가 거절한 발행은 `basic_publish` 에서 `pika.exceptions.NackError` 예외가 납니다.'

# 1
b.nt('브로커가 거절한 결제 요청 따로 두기',
     f'결제 요청 큐 `pay.request` 는 **최대 5건**까지만 담고, 꽉 차면 새로 오는 요청을 거절합니다(`x-max-length`, `x-overflow=reject-publish`). 결제 처리기는 점검으로 멈춰 있습니다.\n\n'
     f'요청 생산자 `{R}/send_pay.py` 는 `{R}/requests.txt` 의 요청을 보내고 모두 `{R}/sent.log` 에 "보냈다" 고 적었습니다. 그런데 큐에는 그보다 적게 들어 있습니다.\n\n'
     f'생산자를 고쳐서, **브로커가 받아들인 요청만** `sent.log` 에 한 줄씩 적고, **거절된 요청은** 나중에 다시 보내도록 `{R}/retry.txt` 에 한 줄씩(요청 번호만, 보낸 순서대로) 적게 하세요. '
     '큐의 상한·넘침 설정은 바꾸지 않고, 큐를 비우거나 지우지 않습니다. 채점은 큐를 비우고 다른 요청 목록으로 고친 생산자를 다시 돌려 봅니다.\n\n'
     '확인: `rabbitmqctl list_queues name messages arguments`, `rabbitmqadmin get queue=pay.request count=10`(보여 주고 다시 넣음). ' + PYS + ' ' + WAIT.format(s=8),
     '확인(confirm)을 켜지 않은 채널에서는 브로커가 메시지를 거절해도 생산자는 알 길이 없습니다. 예외를 잡아 어느 파일에 적을지 나눕니다.',
     f"rabbitmqctl list_queues name messages arguments; wc -l {R}/sent.log\n"
     f"cat > {R}/send_pay.py <<'EOF'\n"
     "import pika\nfrom pika.exceptions import NackError\n"
     "c = pika.BlockingConnection(pika.ConnectionParameters(\"127.0.0.1\", client_properties={\"connection_name\": \"pay-sender\"}))\n"
     "ch = c.channel()\nch.confirm_delivery()\n"
     "sent = open(\"/srv/mq/sent.log\", \"a\", buffering=1)\nretry = open(\"/srv/mq/retry.txt\", \"a\", buffering=1)\n"
     "for l in open(\"/srv/mq/requests.txt\"):\n    rid = l.strip()\n    if not rid:\n        continue\n"
     "    try:\n        ch.basic_publish(\"\", \"pay.request\", rid.encode(), pika.BasicProperties(delivery_mode=2, message_id=rid))\n"
     "        sent.write(rid + \"\\n\")\n    except NackError:\n        retry.write(rid + \"\\n\")\n"
     "c.close()\nEOF\n"
     f"python3 {R}/send_pay.py; cat {R}/retry.txt\n\n"
     "# 확인을 켜지 않으면 basic_publish 는 소켓에 쓰기만 하고 끝나서, 넘쳐 거절된 메시지도 성공처럼 보인다.\n"
     "# confirm 모드에서는 브로커가 ack(받음)/nack(거절)을 돌려주고, pika 는 nack 을 NackError 로 알린다. 거절된 것만 따로 모아 다시 보낸다",
     S1,
     [chk('큐의 상한과 넘침 설정이 처음 그대로다',
          py('x = q("pay.request")\n'
             'sys.exit(0 if x and x["durable"] and x["arguments"] == {"x-max-length": 5, "x-overflow": "reject-publish"} else 1)')),
      chk('다른 요청으로 다시 돌리면 받아들인 것만 sent.log, 거절된 것은 retry.txt 에 남는다',
          py('import subprocess, random\n'
             'subprocess.run(["rabbitmqctl", "-q", "purge_queue", "pay.request"], capture_output=True, timeout=10)\n'
             'k = random.randint(1, 3); t = tag()\n'
             'olds = ["old-%s-%d" % (t, i) for i in range(k)]\n'
             'for o in olds: pub("amq.default", "pay.request", o)\n'
             'ids = ["req-%s-%d" % (t, i) for i in range(7)]\n'
             'open("/srv/mq/requests.txt", "w").write("\\n".join(ids) + "\\n")\n'
             'open("/srv/mq/sent.log", "w").close(); open("/srv/mq/retry.txt", "w").close()\n'
             'subprocess.run(["timeout", "10", "python3", "/srv/mq/send_pay.py"], capture_output=True, cwd="/srv/mq")\n'
             'ok = ids[:5 - k]\n'
             'sent = [l.strip() for l in open("/srv/mq/sent.log") if l.strip()]\n'
             'retry = [l.strip() for l in open("/srv/mq/retry.txt") if l.strip()]\n'
             'inq = [m["payload"] for m in peek("pay.request")]\n'
             'sys.exit(0 if sent == ok and retry == ids[5 - k:] and inq == olds + ok else 1)'))])

# 2
b.nt('확인을 받고도 버려진 이벤트 잡기',
     f'주문 이벤트 생산자 `{R}/send_events.py` 는 `{R}/events.txt` 의 줄(`라우팅키 이벤트번호`)마다 direct exchange `shop` 으로 보냅니다. '
     '발행 확인(confirm)을 켜 두었고, 확인을 받으면 `delivered.log` 에 적습니다. 바인딩은 `order` → 큐 `orders`, `refund` → 큐 `refunds` 둘뿐입니다.\n\n'
     '그런데 `delivered.log` 에 있는 이벤트 일부가 어느 큐에도 없습니다. 생산자를 고쳐서, **어느 큐에도 들어가지 못한 이벤트는** `delivered.log` 대신 '
     f'`{R}/unrouted.txt` 에 원래 줄 그대로(`라우팅키 이벤트번호`, 보낸 순서대로) 적게 하세요. 큐에 들어간 이벤트만 `delivered.log` 에 남아야 합니다.\n\n'
     '바인딩·exchange 는 바꾸지 않습니다(대체 exchange 도 달지 않습니다). 채점은 두 큐를 비우고 다른 이벤트 목록으로 고친 생산자를 다시 돌려 봅니다. '
     '확인: `rabbitmqctl list_queues name messages`, `rabbitmqadmin list bindings source destination routing_key`. ' + WAIT.format(s=8),
     '발행 확인의 ack 는 "브로커가 책임지고 받았다" 는 뜻이지 "큐에 들어갔다" 는 뜻이 아닙니다. 맞는 큐가 없는 메시지를 생산자에게 돌려 달라고 요청하는 발행 옵션이 있고, '
     'confirm 모드의 pika 는 돌아온 메시지를 `pika.exceptions.UnroutableError` 예외로 알립니다.',
     f"rabbitmqctl list_queues name messages; cat {R}/delivered.log\n"
     f"cat > {R}/send_events.py <<'EOF'\n"
     "import pika\nfrom pika.exceptions import UnroutableError\n"
     "c = pika.BlockingConnection(pika.ConnectionParameters(\"127.0.0.1\", client_properties={\"connection_name\": \"event-sender\"}))\n"
     "ch = c.channel()\nch.confirm_delivery()\n"
     "log = open(\"/srv/mq/delivered.log\", \"a\", buffering=1)\nlost = open(\"/srv/mq/unrouted.txt\", \"a\", buffering=1)\n"
     "for l in open(\"/srv/mq/events.txt\"):\n    if not l.strip():\n        continue\n    key, eid = l.split()\n"
     "    try:\n        ch.basic_publish(\"shop\", key, eid.encode(), pika.BasicProperties(delivery_mode=2), mandatory=True)\n"
     "        log.write(\"%s %s\\n\" % (key, eid))\n    except UnroutableError:\n        lost.write(\"%s %s\\n\" % (key, eid))\n"
     "c.close()\nEOF\n"
     f": > {R}/delivered.log; rabbitmqctl purge_queue orders; rabbitmqctl purge_queue refunds\n"
     f"python3 {R}/send_events.py; cat {R}/unrouted.txt\n\n"
     "# 맞는 바인딩이 없는 메시지는 조용히 버려지는데, 브로커는 그 메시지도 confirm ack 를 준다(버린 것까지 처리를 끝냈으니).\n"
     "# mandatory=True 로 보내면 브로커가 basic.return 으로 돌려보내고 pika 는 UnroutableError 를 낸다. 키 대소문자(Order)도 다른 키다",
     S2,
     [chk('shop 의 바인딩·설정이 처음 그대로다',
          py('bs = sorted((x["destination"], x["routing_key"]) for x in api("exchanges/%2F/shop/bindings/source"))\n'
             'e = api("exchanges/%2F/shop")\n'
             'sys.exit(0 if bs == [("orders", "order"), ("refunds", "refund")] and e["type"] == "direct" and not e["arguments"] and not api("policies") else 1)')),
      chk('다른 이벤트로 다시 돌리면 큐에 들어간 것만 delivered.log, 나머지는 unrouted.txt 에 남는다',
          py('import subprocess, random\n'
             'for n in ["orders", "refunds"]: subprocess.run(["rabbitmqctl", "-q", "purge_queue", n], capture_output=True, timeout=10)\n'
             't = tag()\n'
             'keys = ["order", "refund", "coupon", "ORDER", "refund", "review", "order", "refunds"]\n'
             'random.shuffle(keys)\n'
             'ev = [(k, "ev-%s-%d" % (t, i)) for i, k in enumerate(keys)]\n'
             'open("/srv/mq/events.txt", "w").write("".join("%s %s\\n" % x for x in ev))\n'
             'open("/srv/mq/delivered.log", "w").close(); open("/srv/mq/unrouted.txt", "w").close()\n'
             'subprocess.run(["timeout", "10", "python3", "/srv/mq/send_events.py"], capture_output=True, cwd="/srv/mq")\n'
             'ok = [x for x in ev if x[0] in ("order", "refund")]\n'
             'rd = lambda f: [tuple(l.split()) for l in open(f) if l.strip()]\n'
             'got = {n: [m["payload"] for m in peek(n)] for n in ["orders", "refunds"]}\n'
             'want = {"orders": [i for k, i in ev if k == "order"], "refunds": [i for k, i in ev if k == "refund"]}\n'
             'sys.exit(0 if rd("/srv/mq/delivered.log") == ok and rd("/srv/mq/unrouted.txt") == [x for x in ev if x not in ok] and got == want else 1)'))])

# 3
b.nt('VIP 티켓을 먼저 꺼내는 우선순위 큐',
     f'상담 티켓은 direct exchange `support` 에 키 `ticket` 으로 들어가 큐 `support.tickets` 에 쌓입니다. 티켓은 `python3 {R}/open_ticket.py normal|vip 티켓번호` 로 넣습니다. '
     '상담원이 모자라 일반 티켓이 밀려 있는데, VIP 티켓도 그 뒤에 줄을 섭니다.\n\n'
     '1. **우선순위 큐** `support.tickets.pri` 를 durable 로 새로 만드세요. 최대 우선순위는 **10** 입니다.\n'
     '2. `support` 의 키 `ticket` 이 이제 **새 큐로만** 가게 바인딩을 옮기세요. 옛 큐 `support.tickets` 는 지우지 말고 밀린 티켓 6건을 그대로 둡니다(상담원이 마저 처리합니다).\n'
     f'3. `{R}/open_ticket.py` 를 고쳐 VIP 티켓에는 우선순위 **9**, 일반 티켓에는 **0** 을 붙여 보내게 하세요.\n\n'
     '채점은 고친 스크립트로 일반·VIP 티켓을 섞어 넣고 새 큐에서 꺼내는 순서를 봅니다(VIP 가 먼저, 같은 등급끼리는 넣은 순서). '
     '만들기: `rabbitmqadmin declare queue name=이름 durable=true arguments=\'{"x-max-priority": N}\'`, 바인딩 지우기: `rabbitmqadmin delete binding source=… destination_type=queue destination=… properties_key=…`. ' + WAIT.format(s=8),
     '이미 있는 큐에는 우선순위 인자를 더할 수 없어서 새 큐를 만듭니다. 큐에 우선순위가 있어도, 메시지에 우선순위 속성(`priority`)이 없으면 모두 0 으로 다뤄집니다.',
     "rabbitmqadmin declare queue name=support.tickets.pri durable=true arguments='{\"x-max-priority\": 10}'\n"
     "rabbitmqadmin declare binding source=support destination=support.tickets.pri routing_key=ticket\n"
     "rabbitmqadmin delete binding source=support destination_type=queue destination=support.tickets properties_key=ticket\n"
     f"sed -i 's/delivery_mode=2, headers=/delivery_mode=2, priority=9 if tier == \"vip\" else 0, headers=/' {R}/open_ticket.py\n"
     f"python3 {R}/open_ticket.py normal t1; python3 {R}/open_ticket.py vip t2\n"
     "rabbitmqadmin get queue=support.tickets.pri count=5 ackmode=ack_requeue_false\n"
     "rabbitmqadmin list bindings source destination routing_key\n\n"
     "# 우선순위 큐는 만들 때 x-max-priority 로 정하고 나중에 바꿀 수 없다. 우선순위는 메시지 속성 priority 로 붙이고, 쌓여 있을 때만 순서가 바뀐다.\n"
     "# 바인딩 키는 그대로 두고 대상 큐만 옮기면 생산자는 고칠 것이 없다. 큐 쪽 키 이름은 properties_key 로 지운다",
     S3,
     [chk('새 큐가 최대 우선순위 10 의 durable 큐다',
          py('x = q("support.tickets.pri")\nsys.exit(0 if x and x["durable"] and x["arguments"].get("x-max-priority") == 10 else 1)')),
      chk('키 ticket 은 새 큐로만 가고, 옛 큐의 밀린 티켓 6건은 그대로다',
          py('bs = sorted((x["destination"], x["routing_key"]) for x in api("exchanges/%2F/support/bindings/source"))\n'
             'sys.exit(0 if bs == [("support.tickets.pri", "ticket")] and qmsgs("support.tickets") == 6 else 1)')),
      chk('고친 스크립트로 넣으면 VIP 가 먼저, 같은 등급은 넣은 순서로 나온다',
          py('import subprocess\n'
             'subprocess.run(["rabbitmqctl", "-q", "purge_queue", "support.tickets.pri"], capture_output=True, timeout=10)\n'
             't = tag(); seq = ["normal", "vip", "normal", "normal", "vip", "normal"]\n'
             'ids = ["%s-%d" % (t, i) for i in range(len(seq))]\n'
             'for tier, i in zip(seq, ids): subprocess.run(["timeout", "8", "python3", "/srv/mq/open_ticket.py", tier, i], capture_output=True, cwd="/srv/mq")\n'
             'got = [m["payload"] for m in take("support.tickets.pri")]\n'
             'want = [i for s, i in zip(seq, ids) if s == "vip"] + [i for s, i in zip(seq, ids) if s == "normal"]\n'
             'sys.exit(0 if got == want and qmsgs("support.tickets") == 6 else 1)'))])

# 4
b.nt('여러 가격을 한꺼번에 물어보는 RPC 클라이언트 고치기',
     f'가격 서비스(`{R}/price_server.py`, 연결 이름 `price-service`)는 큐 `rpc.price` 로 SKU 를 받아, 요청의 `reply_to` 큐로 가격만 답합니다. '
     '답에는 요청의 `correlation_id` 를 그대로 붙여 줍니다. SKU 마다 조회 시간이 달라서 **답이 요청 순서와 다르게** 올 수 있습니다.\n\n'
     f'클라이언트 `{R}/ask_price.py SKU [SKU ...]` 는 줄마다 `SKU 가격` 을 찍어야 하는데, 가격이 엉뚱한 SKU 에 붙어 나옵니다. 둘 이상이 동시에 돌리면 남의 답을 가져가기도 합니다. '
     '모든 클라이언트가 같은 답장 큐 `price.replies` 를 쓰고, 온 순서대로 짝을 짓기 때문입니다.\n\n'
     '클라이언트를 고쳐 **여러 개가 동시에 돌아도** 각자 자기 요청의 가격을 SKU 순서대로 바르게 찍게 하세요. 가격 서비스는 고치지 않습니다. '
     f'서버가 받은 요청은 `{R}/price_server.log` 에 남습니다. ' + WAIT.format(s=10),
     '여럿이 한 답장 큐를 함께 쓰면 먼저 꺼낸 쪽이 남의 답을 가져갑니다. 또 답이 온 순서로는 어느 요청의 답인지 알 수 없으니, 요청과 답을 이어 주는 값이 필요합니다.',
     f"python3 {R}/ask_price.py A-1 B-2 C-3; tail -n 3 {R}/price_server.log\n"
     f"cat > {R}/ask_price.py <<'EOF'\n"
     "import pika, sys, uuid\n"
     "skus = sys.argv[1:]\n"
     "c = pika.BlockingConnection(pika.ConnectionParameters(\"127.0.0.1\", client_properties={\"connection_name\": \"price-client\"}))\n"
     "ch = c.channel()\n"
     "rq = ch.queue_declare(\"\", exclusive=True).method.queue  # 나만 쓰는 답장 큐\n"
     "want = {}\n"
     "for s in skus:\n    cid = str(uuid.uuid4()); want[cid] = s\n"
     "    ch.basic_publish(\"\", \"rpc.price\", s.encode(), pika.BasicProperties(reply_to=rq, correlation_id=cid))\n"
     "got = {}\n"
     "for m, p, body in ch.consume(rq, auto_ack=True, inactivity_timeout=5):\n    if m is None:\n        break\n"
     "    if p.correlation_id in want:\n        got[want[p.correlation_id]] = body.decode()\n"
     "    if len(got) == len(skus):\n        break\n"
     "for s in skus:\n    print(s, got.get(s, \"?\"))\n"
     "c.close()\nEOF\n"
     f"python3 {R}/ask_price.py A-1 B-2 C-3 & python3 {R}/ask_price.py D-4 E-5; wait $!\n\n"
     "# 답장 큐를 여럿이 함께 쓰면 먼저 꺼낸 쪽이 남의 답을 가져간다. exclusive 로 이름 없는 큐를 만들면 클라이언트마다 따로 생기고 연결이 끝나면 지워진다.\n"
     "# 답은 처리 시간에 따라 순서가 바뀌므로, 요청마다 correlation_id 를 붙이고 답의 correlation_id 로 짝을 짓는다",
     S4,
     [chk('두 클라이언트를 동시에 돌려도 각자 자기 SKU 의 가격을 순서대로 찍는다',
          py('import subprocess, hashlib\n'
             'salt = open("/var/tmp/.lab_salt").read().strip()\n'
             'h = lambda s: int(hashlib.sha256((salt + s).encode()).hexdigest(), 16)\n'
             't = "%d" % (time.time_ns() % 100000)\n'
             'pool = ["SKU-%s-%d" % (t, i) for i in range(60)]\n'
             'by = {}\n'
             'for s in pool: by.setdefault(h("d" + s) % 5, []).append(s)\n'
             'if not all(k in by and len(by[k]) >= 2 for k in (0, 2, 4)): sys.exit(1)\n'
             'a = [by[4][0], by[2][0], by[0][0]]; b = [by[4][1], by[0][1], by[2][1]]\n'
             'ps = [subprocess.Popen(["timeout", "10", "python3", "/srv/mq/ask_price.py"] + x, stdout=subprocess.PIPE, text=True, cwd="/srv/mq") for x in (a, b)]\n'
             'outs = [p.communicate()[0] for p in ps]\n'
             'want = ["".join("%s %d\\n" % (s, 1000 + h(s) % 90000) for s in x) for x in (a, b)]\n'
             'sys.exit(0 if outs == want else 1)')),
      chk('가격 서비스는 처음 그대로 돌고 있다',
          'pgrep -f "^python3 /srv/mq/price_server.py" > /dev/null && [ -f /var/tmp/.lab_salt ] && ' +
          py('sys.exit(0 if len(consumers("rpc.price")) == 1 else 1)'))])

# 5
b.nt('헤더 값으로 문서를 나누는 headers exchange',
     '인쇄·보관 서비스가 문서 메시지를 라우팅 키가 아니라 **헤더 값**으로 받아 가려고 합니다. headers exchange `docs` 는 만들어져 있습니다. durable 큐 둘을 만들고 `docs` 에 바인딩하세요.\n\n'
     '- `print.color`: 헤더 `format` 이 `pdf` **이고** `color` 가 `yes` 인 문서만 받습니다(다른 헤더가 더 있어도 됩니다).\n'
     '- `legal.archive`: 헤더 `dept` 가 `legal` 이거나 `retention` 이 `long` 인 문서를 받습니다(**둘 중 하나만** 맞아도 받습니다).\n\n'
     'headers exchange 의 바인딩은 인자로 비교할 헤더와 값, 그리고 `x-match`(`all` 이면 모두 맞아야, `any` 면 하나만 맞아도)를 줍니다. '
     '예: `rabbitmqadmin declare binding source=docs destination=큐 arguments=\'{"x-match": "all", "키": "값"}\'`. '
     '시험 보내기: `rabbitmqadmin publish exchange=docs routing_key=x payload=test properties=\'{"headers": {"format": "pdf"}}\'`. 헤더 값은 모두 문자열입니다. '
     '채점은 여러 헤더 조합으로 보내 봅니다. ' + WAIT.format(s=8),
     '바인딩 하나에 x-match 는 하나만 정해집니다. "이고" 와 "이거나" 를 각각 어느 값으로 나타낼지 생각해 보세요. 라우팅 키는 headers exchange 에서 쓰이지 않습니다.',
     "for q in print.color legal.archive; do rabbitmqadmin declare queue name=$q durable=true; done\n"
     "rabbitmqadmin declare binding source=docs destination=print.color arguments='{\"x-match\": \"all\", \"format\": \"pdf\", \"color\": \"yes\"}'\n"
     "rabbitmqadmin declare binding source=docs destination=legal.archive arguments='{\"x-match\": \"any\", \"dept\": \"legal\", \"retention\": \"long\"}'\n"
     "rabbitmqadmin publish exchange=docs routing_key=x payload=t1 properties='{\"headers\": {\"format\": \"pdf\", \"color\": \"yes\"}}'\n"
     "rabbitmqctl list_queues name messages\n\n"
     "# headers exchange 는 라우팅 키 대신 메시지 헤더를 바인딩 인자와 비교한다. x-match=all 은 모든 값이 같아야, any 는 하나라도 같으면 보낸다.\n"
     "# 바인딩에 적지 않은 헤더는 비교하지 않으므로 헤더가 더 있어도 받는다",
     S5,
     [chk('두 큐가 durable 로 있고 docs 는 그대로 headers 다',
          py('e = api("exchanges/%2F/docs"); a, c = q("print.color"), q("legal.archive")\n'
             'sys.exit(0 if e["type"] == "headers" and a and c and a["durable"] and c["durable"] else 1)')),
      chk('여러 헤더 조합을 보냈을 때 두 큐가 받아야 할 것만 받는다',
          py('cases = [({"format": "pdf", "color": "yes"}, "P"), ({"format": "pdf", "color": "yes", "dept": "legal"}, "PL"), ({"format": "pdf"}, ""),\n'
             '         ({"color": "yes"}, ""), ({"format": "doc", "color": "yes"}, ""), ({"format": "pdf", "color": "no", "retention": "long"}, "L"),\n'
             '         ({"dept": "legal"}, "L"), ({"dept": "sales", "retention": "short"}, ""), ({}, ""), ({"retention": "long", "dept": "hr"}, "L")]\n'
             'ts = []\n'
             'for i, (hd, w) in enumerate(cases):\n'
             '    t = tag() + "-%d" % i; ts.append(t)\n'
             '    pub("docs", "x", t, {"headers": hd})\n'
             'time.sleep(0.3)\n'
             'gp = {m["payload"] for m in take("print.color")}; gl = {m["payload"] for m in take("legal.archive")}\n'
             'sys.exit(0 if all((t in gp) == ("P" in w) and (t in gl) == ("L" in w) for t, (hd, w) in zip(ts, cases)) else 1)'))])

b.choice('발행 확인(confirm)의 ack 가 알려 주는 것',
         'durable 큐로 `delivery_mode=2`(persistent) 메시지를 confirm 모드 채널에서 보냈고, 브로커에게서 그 메시지의 ack 를 받았습니다. 이 ack 로 알 수 있는 것은?',
         '발행 확인은 생산자와 브로커 사이의 약속입니다. 소비자 쪽 처리 확인(consumer ack)과 헷갈리지 마세요.',
         ['소비자가 그 메시지를 받아 처리를 끝내고 처리 확인(basic_ack)까지 보냈다',
          '브로커가 책임지고 받았다(큐에 넣는 경우 디스크에 쓴 뒤 온다)',
          '바인딩이 맞는 큐가 적어도 하나 있어서 메시지가 큐에 들어갔다',
          '같은 message_id 의 메시지가 큐에 없어 중복 없이 한 번만 들어갔다'], 1,
         '발행 확인의 ack 는 브로커가 그 메시지를 책임지게 됐다는 뜻입니다. durable 큐에 들어가는 persistent 메시지는 디스크에 쓴 뒤 ack 가 옵니다. '
         '소비자가 처리했는지와는 상관없고(그건 소비자의 ack), 맞는 큐가 없어 버려진 메시지도 ack 를 받습니다(돌려받으려면 mandatory). '
         'RabbitMQ 는 message_id 로 중복을 거르지 않습니다.')

b.fill('답장 큐를 따로 만들지 않는 RPC',
       'RPC 클라이언트가 요청마다 답장 큐를 선언하지 않고, RabbitMQ 가 제공하는 **직접 답장(direct reply-to)** 기능으로 답을 받으려 합니다. '
       '이 기능은 클라이언트가 정해진 가짜 큐 이름을 auto_ack 로 소비하고, 같은 이름을 `reply_to` 에 적어 요청을 보내면 됩니다. 빈칸을 고르세요.',
       '이름은 브로커가 예약한 `amq.` 로 시작합니다.',
       'REPLY = "{0}"\n'
       'ch.basic_consume(REPLY, on_reply, auto_ack=True)\n'
       'ch.basic_publish("", "rpc.price", b"SKU-1", pika.BasicProperties(reply_to=REPLY, correlation_id=cid))',
       ['amq.rabbitmq.reply-to', 'amq.direct', 'amq.default.reply', 'rpc.price.reply'], [0],
       '`amq.rabbitmq.reply-to` 는 실제 큐가 아니라 브로커가 답을 그 채널로 바로 넘겨 주는 가짜 큐입니다. 클라이언트는 같은 채널에서 auto_ack 로 먼저 소비를 시작한 뒤 '
       '요청의 reply_to 에 이 이름을 적습니다. 답장 큐를 만들고 지우는 비용이 없어 요청이 많은 RPC 에 알맞습니다. `amq.direct` 는 기본으로 있는 direct exchange 이고, 나머지 두 이름은 예약된 이름이 아닙니다. '
       '이때도 여러 요청을 한꺼번에 보내면 correlation_id 로 짝을 지어야 합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''rabbitmqctl list_queues name messages arguments; wc -l /srv/mq/sent.log

# 브로커의 확인을 기다리는 모드(confirm)를 켠다. 거절된 요청을 적을 파일도 연다
```edit /srv/mq/send_pay.py
 ch = c.channel()
+ch.confirm_delivery()
 sent = open("/srv/mq/sent.log", "a", buffering=1)
+retry = open("/srv/mq/retry.txt", "a", buffering=1)
```

# 거절(nack)되면 pika 가 NackError 를 낸다. 성공한 것만 sent.log 에 적는다
```edit /srv/mq/send_pay.py
-    ch.basic_publish("", "pay.request", rid.encode(), pika.BasicProperties(delivery_mode=2, message_id=rid))
-    sent.write(rid + "\\n")  # 보냈다고 기록한다
+    try:
+        ch.basic_publish("", "pay.request", rid.encode(), pika.BasicProperties(delivery_mode=2, message_id=rid))
+        sent.write(rid + "\\n")
+    except pika.exceptions.NackError:
+        retry.write(rid + "\\n")
```

python3 /srv/mq/send_pay.py; cat /srv/mq/retry.txt

# 확인을 켜지 않으면 basic_publish 는 소켓에 쓰기만 하고 끝나서, 넘쳐 거절된 메시지도 성공처럼 보인다.
# confirm 모드에서는 브로커가 ack(받음)/nack(거절)을 돌려주고, pika 는 nack 을 NackError 로 알린다. 거절된 것만 따로 모아 다시 보낸다''',
    2: '''rabbitmqctl list_queues name messages; cat /srv/mq/delivered.log

# 갈 곳이 없던 이벤트를 적을 파일을 연다
```edit /srv/mq/send_events.py
 log = open("/srv/mq/delivered.log", "a", buffering=1)
+lost = open("/srv/mq/unrouted.txt", "a", buffering=1)
```

# mandatory 로 보내면 맞는 큐가 없는 메시지가 돌아와 UnroutableError 가 난다
```edit /srv/mq/send_events.py
-    ch.basic_publish("shop", key, eid.encode(), pika.BasicProperties(delivery_mode=2))
-    log.write("%s %s\\n" % (key, eid))  # 확인을 받았으니 전달됐다고 기록한다
+    try:
+        ch.basic_publish("shop", key, eid.encode(), pika.BasicProperties(delivery_mode=2), mandatory=True)
+        log.write("%s %s\\n" % (key, eid))
+    except pika.exceptions.UnroutableError:
+        lost.write("%s %s\\n" % (key, eid))
```

# 기록과 큐를 비우고 다시 보낸다
: > /srv/mq/delivered.log; rabbitmqctl purge_queue orders; rabbitmqctl purge_queue refunds; python3 /srv/mq/send_events.py; cat /srv/mq/unrouted.txt

# 맞는 바인딩이 없는 메시지는 조용히 버려지는데, 브로커는 그 메시지도 confirm ack 를 준다(버린 것까지 처리를 끝냈으니).
# mandatory=True 로 보내면 브로커가 basic.return 으로 돌려보내고 pika 는 UnroutableError 를 낸다. 키 대소문자(Order)도 다른 키다''',
    3: '''# 우선순위는 큐를 만들 때만 정할 수 있어, 새 큐를 만들고 바인딩을 옮긴다
rabbitmqadmin declare queue name=support.tickets.pri durable=true arguments='{"x-max-priority": 10}'
rabbitmqadmin declare binding source=support destination=support.tickets.pri routing_key=ticket
rabbitmqadmin delete binding source=support destination_type=queue destination=support.tickets properties_key=ticket

# vip 문의에만 높은 우선순위를 붙인다
```edit /srv/mq/open_ticket.py
 ch = c.channel()
-ch.basic_publish("support", "ticket", tid.encode(), pika.BasicProperties(delivery_mode=2, headers={"tier": tier}))
+ch.basic_publish("support", "ticket", tid.encode(), pika.BasicProperties(delivery_mode=2, priority=9 if tier == "vip" else 0, headers={"tier": tier}))
 c.close()
```

# 뒤에 넣은 vip 가 먼저 나와야 한다
python3 /srv/mq/open_ticket.py normal t1; python3 /srv/mq/open_ticket.py vip t2
rabbitmqadmin get queue=support.tickets.pri count=5 ackmode=ack_requeue_false
rabbitmqadmin list bindings source destination routing_key

# 우선순위 큐는 만들 때 x-max-priority 로 정하고 나중에 바꿀 수 없다. 우선순위는 메시지 속성 priority 로 붙이고, 쌓여 있을 때만 순서가 바뀐다.
# 바인딩 키는 그대로 두고 대상 큐만 옮기면 생산자는 고칠 것이 없다. 큐 쪽 키 이름은 properties_key 로 지운다''',
    4: '''python3 /srv/mq/ask_price.py A-1 B-2 C-3; tail -n 3 /srv/mq/price_server.log

# 답장 큐를 클라이언트마다 따로 만들고, 요청마다 SKU 를 correlation_id 로 붙인다
```edit /srv/mq/ask_price.py
-ch.queue_declare("price.replies")  # 답장 큐
+rq = ch.queue_declare("", exclusive=True).method.queue  # 나만 쓰는 답장 큐
 for s in skus:
-    ch.basic_publish("", "rpc.price", s.encode(), pika.BasicProperties(reply_to="price.replies"))
-answers = []
-for m, p, body in ch.consume("price.replies", auto_ack=True, inactivity_timeout=5):
+    ch.basic_publish("", "rpc.price", s.encode(), pika.BasicProperties(reply_to=rq, correlation_id=s))
+answers = {}
+for m, p, body in ch.consume(rq, auto_ack=True, inactivity_timeout=5):
```

# 온 순서가 아니라 답에 붙은 correlation_id 로 짝을 짓는다
```edit /srv/mq/ask_price.py
-    answers.append(body.decode())
-    if len(answers) == len(skus):
+    answers[p.correlation_id] = body.decode()
+    if len(answers) == len(set(skus)):
         break
-for s, a in zip(skus, answers):
-    print(s, a)
+for s in skus:
+    print(s, answers.get(s, "?"))
```

# 둘을 동시에 돌려도 섞이지 않아야 한다
python3 /srv/mq/ask_price.py A-1 B-2 C-3 & python3 /srv/mq/ask_price.py D-4 E-5; wait

# 답장 큐를 여럿이 함께 쓰면 먼저 꺼낸 쪽이 남의 답을 가져간다. exclusive 로 이름 없는 큐를 만들면 클라이언트마다 따로 생기고 연결이 끝나면 지워진다.
# 답은 처리 시간에 따라 순서가 바뀌므로, 요청마다 correlation_id 를 붙이고 답의 correlation_id 로 짝을 짓는다'''
}, no_run=[3])

if __name__ == '__main__':
    preview(b)
