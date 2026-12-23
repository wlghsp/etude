import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from set1470 import setup, py, WAIT, TOOLS, R
# 세트 1471: 메시지 큐 단원 151(장애 대응) 실습 — 진짜 RabbitMQ 장애 재현·해결. 단원 151, 세트 1201 뒤에 둔다.
# 근거: docs/specs/spec_rabbitmq_sandbox.md (2026-12-17 Jiho 허락). 1201 은 같은 장애들을 출력 파일로 읽었다. 이 세트는 진짜 노드에서 장애를 일으켜 두고
#   학습자가 진단 도구로 원인을 찾아 실제로 푼다. 공통 setup·체크 도구는 set1470.py 에 있다(1470 원본을 고치면 이 세트도 다시 emit 한다).
# 샌드박스 linux-rabbitmq: RabbitMQ 3.9.27 단일 노드. 생산자·소비자는 파이썬(pika) 프로그램으로 실제로 돌고, 채점은 관리 HTTP API 와 그 프로그램들의 기록을 본다.
# 이 이미지에서 확인한 것(3.9.27): vm_memory_high_watermark.absolute = 100MB 면 빈 노드(약 130MB)도 바로 메모리 알람이 나고 발행 연결이 blocked 가 된다.
#   rabbitmqctl set_vm_memory_high_watermark 로 바꾸면 알람이 곧 풀리고 같은 연결이 running 으로 돌아온다(설정 파일은 그대로라 재시작하면 다시 난다).
#   메시지를 지워도 Erlang 이 잡은 메모리가 곧바로 줄지 않아 "큐를 비워 알람 풀기" 는 이 크기에서 재현이 들쭉날쭉했다 — 그래서 문제로 쓰지 않았다.
#   rabbitmqctl list_connections 에는 user_provided_name 칸이 없다(client_properties 에 connection_name 이 있다). close_all_user_connections·set_user_limits 가 있다.
#   쿼럼 큐에 delivery-limit·dead-letter-exchange 정책을 걸면 이미 여러 번 돌던 메시지도 다음에 돌아올 때 DLX 로 나간다.
# 비교한 세트: 1201(출력 파일: 알람 노드와 blocked 연결 수 세기, 연결 많은 주소 찾기, 계속 nack 되는 id 찾기, 정의 파일에 x-delivery-limit 넣기, 과반 잃은 쿼럼 큐, 디스크 알람 객관식,
#   정책을 쿼럼 큐에만 빈칸), 1012(unacked 큐 찾기), 1205, 1470(진짜 RabbitMQ 운영). 같은 장애라도 질문을 바꿨다:
#   1 알람의 원인이 된 설정을 찾아 실행 중에 풀고 설정 파일도 고치기(발행이 실제로 다시 흐르는지 본다), 2 unacked 를 쥔 채 멈춘 소비자 연결만 끊어 메시지 되살리기,
#   3 연결 누수를 사용자별 연결 상한으로 가두기, 4 돌고 있는 소비자를 건드리지 않고 정책으로 독 메시지를 DLQ 로 빼기, 5 DLQ 의 x-death 로 버려진 사유 세기(새 각도).
#   객관식은 DLX 없는 delivery-limit, 빈칸은 memory_breakdown.
# 학습자는 root, 채점은 dash. 기대값은 /var/tmp/.lab_* (위협 모델 안).

# 1: 옛 템플릿에서 옮겨 온 메모리 알람 기준(100MB). 주문 API 의 발행이 막혀 있다
PUB = '''import pika
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", client_properties={"connection_name": "order-api"}))
ch = c.channel()
ch.queue_declare("order.created", durable=True)
i = 0
while True:
    i += 1
    ch.basic_publish("", "order.created", b"{\\"order\\": %d}" % i, pika.BasicProperties(delivery_mode=2))
    c.sleep(0.2)
'''
S1 = setup(r'''setsid nohup python3 /srv/mq/order_api.py > /srv/mq/order_api.log 2>&1 < /dev/null &
for i in $(seq 1 20); do rabbitmqctl -q --no-table-headers list_connections state | grep -qx blocked && break; sleep 0.3; done
rabbitmqctl -q --no-table-headers list_connections state | grep -qx blocked
''', [('/srv/mq/order_api.py', PUB)],
    start=('# 예전 테스트 VM(메모리 512MB) 템플릿에서 옮겨 온 설정', 'vm_memory_high_watermark.absolute = 100MB'))

# 설정 파일의 메모리 알람 기준을 바이트로 읽는다(없으면 기본 0.4). 쓸 수 있는 메모리는 768MB(rabbitmq-lab-start 가 고정)
# relative 줄과 absolute 줄이 함께 있으면 어느 쪽이 쓰일지 헷갈리므로 실패(wm=-1)로 본다. 한 종류만 있으면 그 종류의 마지막 줄을 쓴다
CONF_WM = ('import re\n'
           'wm = 0.4 * 768e6\n'
           'U = {"": 1, "k": 1e3, "kb": 1e3, "kib": 1024, "m": 1024**2, "mb": 1e6, "mib": 1024**2, "g": 1024**3, "gb": 1e9, "gib": 1024**3}\n'
           'kinds = set()\n'
           'for l in open("/etc/rabbitmq/rabbitmq.conf"):\n'
           '    if not re.match(r"\\s*vm_memory_high_watermark\\.", l): continue\n'
           '    m = re.match(r"\\s*vm_memory_high_watermark\\.(relative|absolute)\\s*=\\s*([0-9.]+)\\s*([A-Za-z]*)\\s*$", l)\n'
           '    if not m: wm = -1; break\n'
           '    kinds.add(m.group(1))\n'
           '    wm = float(m.group(2)) * (768e6 if m.group(1) == "relative" else U.get(m.group(3).lower(), -1))\n'
           'if len(kinds) > 1: wm = -1\n')

# 2: 송장 큐. 소비자 하나가 10건을 받아 ack 없이 멈췄다
STUCK = '''import pika
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", client_properties={"connection_name": "invoice-worker-2"}))
ch = c.channel()
ch.basic_qos(prefetch_count=10)
got = open("/var/tmp/.lab_stuck", "a", buffering=1)
def on(ch, m, p, body):
    got.write(body.decode() + "\\n")  # 외부 결제 API 응답을 기다리다 멈춘 버그: ack 하지 않는다
ch.basic_consume("invoice", on)
ch.start_consuming()
'''
HEALTHY = '''import pika, time
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", client_properties={"connection_name": "invoice-worker-1"}))
ch = c.channel()
ch.basic_qos(prefetch_count=1)
log = open("/srv/mq/done.log", "a", buffering=1)
def on(ch, m, p, body):
    time.sleep(0.1)
    ch.basic_ack(m.delivery_tag)
    log.write("done %s\\n" % body.decode())
ch.basic_consume("invoice", on)
ch.start_consuming()
'''
S2 = setup(r'''rabbitmqadmin declare queue name=invoice durable=true >/dev/null
S=$(( 1000 + RANDOM % 9000 )); for i in $(seq 1 30); do echo "inv-$S-$i"; done > /var/tmp/.lab_ids
python3 - <<'EOF'
import pika
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1")); ch = c.channel()
for l in open("/var/tmp/.lab_ids"): ch.basic_publish("", "invoice", l.strip().encode(), pika.BasicProperties(delivery_mode=2))
c.close()
EOF
: > /var/tmp/.lab_stuck
setsid nohup python3 /srv/mq/invoice_worker2.py > /srv/mq/invoice_worker2.log 2>&1 < /dev/null &
for i in $(seq 1 50); do [ "$(grep -c . /var/tmp/.lab_stuck)" = 10 ] && break; sleep 0.2; done
[ "$(grep -c . /var/tmp/.lab_stuck)" = 10 ]
setsid nohup python3 /srv/mq/invoice_worker1.py > /srv/mq/invoice_worker1.log 2>&1 < /dev/null &
for i in $(seq 1 75); do [ "$(grep -c '^done ' /srv/mq/done.log 2>/dev/null)" = 20 ] && break; sleep 0.2; done
[ "$(grep -c '^done ' /srv/mq/done.log)" = 20 ]
''', [('/srv/mq/invoice_worker2.py', STUCK), ('/srv/mq/invoice_worker1.py', HEALTHY)])

# 3: 보고서 작업(사용자 report)이 연결을 열기만 하고 닫지 않는다
LEAK = '''import pika, time
conns = []
while True:
    alive = []
    for c in conns:  # 열어 둔 연결도 소켓은 읽는다(브로커가 끊으면 알아차린다). 닫지는 않는다
        try:
            c.process_data_events(0)
            alive.append(c)
        except Exception:
            pass
    conns = alive
    if len(conns) >= 150:  # 실습 노드 메모리를 지키려고 150개에서 멈춘다
        time.sleep(1)
        continue
    try:
        conns.append(pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", credentials=pika.PlainCredentials("report", "report"),
                                                                      client_properties={"connection_name": "report-job"})))
        time.sleep(0.2)
    except Exception as e:
        print("connect failed:", type(e).__name__, e, flush=True)
        time.sleep(1)
'''
APPC = '''import pika
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", credentials=pika.PlainCredentials("app", "app"), client_properties={"connection_name": "order-api"}))
ch = c.channel()
ch.queue_declare("order.created", durable=True)
while True:
    ch.basic_publish("", "order.created", b"{}")
    c.sleep(1)
'''
S3 = setup(r'''for u in app report; do rabbitmqctl -q add_user $u $u >/dev/null; rabbitmqctl -q set_permissions -p / $u '.*' '.*' '.*' >/dev/null; done
setsid nohup python3 /srv/mq/order_api.py > /srv/mq/order_api.log 2>&1 < /dev/null &
setsid nohup python3 /srv/mq/report_job.py > /srv/mq/report_job.log 2>&1 < /dev/null &
for i in $(seq 1 30); do [ "$(rabbitmqctl -q --no-table-headers list_connections user | grep -cx report)" -ge 20 ] && break; sleep 0.3; done
[ "$(rabbitmqctl -q --no-table-headers list_connections user | grep -cx report)" -ge 20 ]
''', [('/srv/mq/report_job.py', LEAK), ('/srv/mq/order_api.py', APPC)])

# 4: 쿼럼 큐 invoice.process 의 소비자가 형식이 틀린 메시지를 nack(requeue) 해서 끝없이 다시 받는다
POISON = '''import pika, json, time
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", client_properties={"connection_name": "invoice-worker"}))
ch = c.channel()
ch.basic_qos(prefetch_count=5)
log = open("/srv/mq/invoice_worker.log", "a", buffering=1)
def on(ch, m, p, body):
    d = json.loads(body)
    if not isinstance(d.get("amount"), (int, float)):
        time.sleep(0.2)
        log.write("FAIL %s amount is not a number -> nack requeue=true (x-delivery-count=%s)\\n" % (d["id"], (p.headers or {}).get("x-delivery-count")))
        ch.basic_nack(m.delivery_tag, requeue=True)
    else:
        ch.basic_ack(m.delivery_tag)
        log.write("OK %s\\n" % d["id"])
ch.basic_consume("invoice.process", on)
ch.start_consuming()
'''
S4 = setup(r'''rabbitmqadmin declare queue name=invoice.process durable=true arguments='{"x-queue-type":"quorum"}' >/dev/null
rabbitmqadmin declare exchange name=invoice.dlx type=fanout durable=true >/dev/null
rabbitmqadmin declare queue name=invoice.dead durable=true >/dev/null
rabbitmqadmin declare binding source=invoice.dlx destination=invoice.dead >/dev/null
S=$(( 1000 + RANDOM % 9000 )); NB=$(( 2 + RANDOM % 2 ))
python3 - $S $NB <<'EOF'
import pika, json, random, sys
s, nb = sys.argv[1], int(sys.argv[2])
bad = random.sample(range(1, 21), nb)
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1")); ch = c.channel()
with open("/var/tmp/.lab_bad", "w") as fb, open("/var/tmp/.lab_good", "w") as fg:
    for i in range(1, 21):
        mid = "inv-%s-%d" % (s, i)
        amt = random.choice(["1,200", "12.000won", ""]) if i in bad else random.randint(1000, 90000)
        ch.basic_publish("", "invoice.process", json.dumps({"id": mid, "amount": amt}).encode(), pika.BasicProperties(delivery_mode=2))
        (fb if i in bad else fg).write(mid + "\n")
c.close()
EOF
setsid nohup python3 /srv/mq/invoice_worker.py > /srv/mq/invoice_worker.out 2>&1 < /dev/null &
for i in $(seq 1 50); do [ "$(grep -c '^OK ' /srv/mq/invoice_worker.log 2>/dev/null)" -ge $(( 20 - NB )) ] && [ "$(grep -c '^FAIL ' /srv/mq/invoice_worker.log)" -ge $(( NB * 3 )) ] && break; sleep 0.2; done
[ "$(grep -c '^OK ' /srv/mq/invoice_worker.log)" -ge $(( 20 - NB )) ]
''', [('/srv/mq/invoice_worker.py', POISON)])

# 5: 알림 큐 notify 의 dead letter 가 notify.dead 에 쌓였다. 사유(거절·길이 초과·만료)별 수는 매번 다르다
S5 = setup(r'''rabbitmqadmin declare exchange name=notify.dlx type=fanout durable=true >/dev/null
rabbitmqadmin declare queue name=notify.dead durable=true >/dev/null
rabbitmqadmin declare binding source=notify.dlx destination=notify.dead >/dev/null
rabbitmqadmin declare queue name=notify durable=true arguments='{"x-max-length": 20, "x-message-ttl": 2500, "x-dead-letter-exchange": "notify.dlx"}' >/dev/null
python3 - <<'EOF'
import pika, random, time
R, M, K = random.randint(2, 7), random.randint(3, 9), random.randint(4, 15)
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1")); ch = c.channel()
n = 0
def send(kind):
    global n
    n += 1
    ch.basic_publish("", "notify", ("{\"id\": \"ntf-%d\", \"kind\": \"%s\"}" % (n, kind)).encode(), pika.BasicProperties(delivery_mode=2))
for i in range(R): send("bad-template")
for i in range(R):                      # 형식이 틀린 알림은 소비자가 거절한다(requeue=false)
    m, p, b = ch.basic_get("notify")
    ch.basic_reject(m.delivery_tag, requeue=False)
for i in range(20 + M): send("push")    # 소비자가 멈춘 사이 몰려 길이 상한 20 을 넘었다
for i in range(K):                      # 소비자가 돌아와 K 건만 처리하고 다시 멈췄다. 나머지는 TTL 로 만료된다
    m, p, b = ch.basic_get("notify")
    ch.basic_ack(m.delivery_tag)
c.close()
open("/var/tmp/.lab_reasons", "w").write("expired %d\nmaxlen %d\nrejected %d\n" % (20 - K, M, R))
open("/var/tmp/.lab_total", "w").write("%d\n" % (R + M + 20 - K))
EOF
T=$(cat /var/tmp/.lab_total)
for i in $(seq 1 50); do [ "$(qv notify.dead messages)" = "$T" ] && [ "$(qv notify messages)" = 0 ] && break; sleep 0.2; done
[ "$(qv notify.dead messages)" = "$T" ]
''')


b = SetBuilder(1471, '진짜 RabbitMQ 장애 손연습: 알람을 일으킨 설정, unacked 를 쥐고 멈춘 소비자, 연결 누수 가두기, 독 메시지 빼내기, dead letter 사유 세기',
               '실습마다 진짜 RabbitMQ 3.9 노드에 장애를 일으켜 두고(멈춘 발행, 쥐고 있는 메시지, 늘어나는 연결, 끝없이 도는 메시지), rabbitmqctl·rabbitmq-diagnostics·HTTP API 로 원인을 찾아 '
               '실제로 풉니다. 앞에서 출력으로 읽어 본 장애를, 돌고 있는 앱을 끊지 않고 고치는 연습입니다. 생산자·소비자는 실습 안에서 파이썬 프로그램으로 실제로 돌아갑니다. '
               '문제를 열 때 노드를 띄우고 장애를 만드느라 터미널이 열리기까지 10~20초 걸립니다.',
               'linux-rabbitmq', '메시지 큐', 151, 124, '🐇',
               [{"title": "RabbitMQ: Memory and Disk Alarms", "url": "https://www.rabbitmq.com/docs/alarms"},
                {"title": "RabbitMQ: Memory Threshold and Limit", "url": "https://www.rabbitmq.com/docs/memory"},
                {"title": "RabbitMQ: Consumer Acknowledgements", "url": "https://www.rabbitmq.com/docs/confirms"},
                {"title": "RabbitMQ: Per-user Resource Limits", "url": "https://www.rabbitmq.com/docs/user-limits"},
                {"title": "RabbitMQ: Quorum Queues (poison message handling)", "url": "https://www.rabbitmq.com/docs/quorum-queues#poison-message-handling"},
                {"title": "RabbitMQ: Dead Letter Exchanges (x-death)", "url": "https://www.rabbitmq.com/docs/dlx"}], 1471)
b.use_case = '실제 RabbitMQ 장애에서 발행이 막힌 원인, 처리가 멈춘 메시지, 늘어나는 연결, 끝없이 도는 메시지를 도구로 찾아 앱을 끊지 않고 풀 수 있어요.'

API = 'http://127.0.0.1:15672/api'

# 1
b.nt('메모리 알람을 일으킨 설정 찾아 풀기',
     '주문 API(연결 이름 `order-api`)가 큐 `order.created` 로 메시지를 보내다 멈췄습니다. 노드는 살아 있고 메모리도 넉넉한데 발행만 막혀 있습니다.\n\n'
     '1. `rabbitmq-diagnostics alarms`, `rabbitmq-diagnostics status`(Memory 부분), `rabbitmqctl list_connections name state` 로 무엇이 막혔고 알람 기준이 얼마인지 확인하세요.\n'
     '2. **노드를 다시 띄우지 않고** 알람 기준을 기본값(쓸 수 있는 메모리의 0.4)으로 돌려 발행이 다시 흐르게 하세요. 노드를 다시 띄우면 발행 중인 앱이 끊깁니다.\n'
     '3. 다음 재시작 때 같은 일이 없게 설정 파일 `/etc/rabbitmq/rabbitmq.conf` 도 고치세요. 100MB 로 정한 `vm_memory_high_watermark.absolute` 줄을 **지우거나** `vm_memory_high_watermark.relative = 0.4` 로 **바꿉니다**. '
     'absolute 줄을 남긴 채 relative 줄을 더하면 두 기준이 함께 있게 되어 어느 쪽이 쓰일지 알 수 없으니, 기준 줄은 한 종류만 둡니다.\n\n'
     '이 노드가 "쓸 수 있는 메모리" 는 768MB 로 고정돼 있습니다. 실행 중인 기준은 `rabbitmqctl set_vm_memory_high_watermark 값` 으로 바꿉니다. ' + WAIT.format(s=10),
     'status 의 `Memory high watermark setting` 과 `Total memory used` 를 비교해 보세요. 실행 중에 바꾼 값은 설정 파일에 남지 않습니다.',
     "rabbitmq-diagnostics alarms\nrabbitmqctl list_connections name state\n"
     "rabbitmq-diagnostics status | grep -iE 'total memory|watermark'\ngrep -n watermark /etc/rabbitmq/rabbitmq.conf\n"
     "rabbitmqctl set_vm_memory_high_watermark 0.4\n"
     "sed -i '/^vm_memory_high_watermark/d' /etc/rabbitmq/rabbitmq.conf\n"
     "sleep 2; rabbitmq-diagnostics alarms; rabbitmqctl list_queues name messages\n\n"
     "# 메모리가 알람 기준을 넘으면 노드는 발행하는 연결을 모두 blocked 로 멈춘다(소비는 계속된다). 빈 노드도 100MB 보다 커서 바로 알람이 났다.\n"
     "# set_vm_memory_high_watermark 는 실행 중인 값만 바꾼다. 설정 파일을 같이 고치지 않으면 재시작 뒤 다시 막힌다",
     S1,
     [chk('메모리 알람이 풀렸고 알람 기준이 쓸 수 있는 메모리의 0.3~0.7 사이다',
          py('for i in range(15):\n    n = api("nodes")[0]\n    if not n["mem_alarm"] and 0.3 * 768e6 <= n["mem_limit"] <= 0.7 * 768e6: sys.exit(0)\n    time.sleep(0.3)\nsys.exit(1)')),
      chk('처음부터 떠 있던 주문 API 가 다시 발행하고 있다',
          'pgrep -f "^python3 /srv/mq/order_api.py" > /dev/null && ' +
          py('cs = [c for c in conns() if c["cname"] == "order-api"]\n'
             'if len(cs) != 1 or cs[0]["state"] != "running": sys.exit(1)\n'
             'a = qmsgs("order.created"); time.sleep(1.5); b = qmsgs("order.created")\n'
             'sys.exit(0 if b > a >= 0 else 1)')),
      chk('설정 파일의 알람 기준도 0.3~0.7 사이다',
          py(CONF_WM + 'sys.exit(0 if 0.3 * 768e6 <= wm <= 0.7 * 768e6 else 1)') + ' && grep -q "^listeners.tcp.default = 127.0.0.1:5672" /etc/rabbitmq/rabbitmq.conf')])

# 2
b.nt('ack 없이 멈춘 소비자의 메시지 되살리기',
     '송장 큐 `invoice` 를 작업자 둘이 읽습니다. `invoice-worker-1` 은 잘 돌고 있는데, `invoice-worker-2` 는 외부 결제 API 응답을 기다리다 멈춰 메시지 10건을 받아 놓고 처리 확인(ack)을 하지 않습니다. '
     '그래서 큐는 ready 0 인데 unacked 10 인 채로 그 10건이 처리되지 않습니다.\n\n'
     '**멈춘 `invoice-worker-2` 의 연결만 끊어서** 그 10건이 `invoice-worker-1` 에게 가 처리되게 하세요. `invoice-worker-1` 과 그 연결은 그대로 두고, 노드를 다시 띄우거나 큐를 지우지 않습니다.\n\n'
     '- `rabbitmqctl list_channels connection name messages_unacknowledged` : 채널마다 들고 있는 unacked 수와 연결\n'
     '- `rabbitmqctl list_connections pid name client_properties` : 연결의 Erlang pid(`<rabbit@localhost.…>` 꼴)·이름과 앱이 붙인 이름(connection_name)\n'
     '- `rabbitmqctl close_connection "연결 pid" "사유"` : 그 연결 하나를 끊습니다. 연결 이름이 아니라 pid 를 줍니다.\n'
     '- `rabbitmqctl -q --no-table-headers list_connections …` 처럼 `rabbitmqctl -q`(안내 줄 없이)와 `rabbitmqctl --no-table-headers`(칸 이름 없이)를 붙이면 값만 나와 `grep`·`cut` 에 넘기기 좋습니다.\n\n' + WAIT.format(s=15),
     'unacked 를 들고 있는 채널의 연결을 찾고, `list_connections` 에서 그 연결의 connection_name 과 pid 를 확인하세요. 연결이 끊기면 그 연결이 들고 있던 unacked 메시지는 큐로 돌아갑니다.',
     "rabbitmqctl list_queues name messages_ready messages_unacknowledged consumers\n"
     "rabbitmqctl list_channels connection name messages_unacknowledged\n"
     "C=$(rabbitmqctl -q --no-table-headers list_connections pid client_properties | grep '\"invoice-worker-2\"' | cut -f1)\n"
     "echo \"$C\"; rabbitmqctl close_connection \"$C\" \"stuck consumer, messages requeued\"\n"
     "sleep 3; rabbitmqctl list_queues name messages_ready messages_unacknowledged consumers\n\n"
     "# ack 를 받지 못한 메시지는 채널·연결이 닫힐 때 큐로 돌아가(redelivered=true) 다른 소비자에게 간다. 멈춘 소비자가 있는 한 그대로 묶여 있다.\n"
     "# 3.8 이후는 consumer_timeout(기본 30분)이 지나면 브로커가 그 채널을 닫는다. 처리 시간이 긴 작업은 이 값과 함께 정한다",
     S2,
     [chk('멈춘 invoice-worker-2 의 연결이 없다',
          py('sys.exit(0 if not [c for c in conns() if c["cname"] == "invoice-worker-2"] else 1)')),
      chk('invoice-worker-1 은 처음 연결 그대로 떠 있다',
          'pgrep -f "^python3 /srv/mq/invoice_worker1.py" > /dev/null && ' +
          py('sys.exit(0 if len([c for c in conns() if c["cname"] == "invoice-worker-1"]) == 1 else 1)')),
      chk('붙잡혀 있던 10건을 포함해 30건이 모두 처리됐다',
          py('ids = {l.strip() for l in open("/var/tmp/.lab_ids") if l.strip()}\n'
             'for i in range(25):\n'
             '    done = {l.split()[1] for l in open("/srv/mq/done.log") if l.startswith("done ")}\n'
             '    if len(ids) == 30 and ids <= done: sys.exit(0)\n'
             '    time.sleep(0.3)\n'
             'sys.exit(1)'))])

# 3
b.nt('연결 누수를 사용자별 상한으로 가두기',
     '보고서 작업(사용자 `report`, 연결 이름 `report-job`)이 연결을 열기만 하고 닫지 않아 연결 수가 계속 늘고 있습니다. 코드를 고쳐 배포할 때까지, 이 작업이 브로커의 연결을 다 먹지 못하게 막으려고 합니다.\n\n'
     '1. 사용자 `report` 가 **동시에 열 수 있는 연결을 10개로** 제한하세요.\n'
     '2. 이미 열려 있는 `report` 의 연결을 끊어 10개 이하로 만드세요.\n'
     '3. 주문 API(사용자 `app`, 연결 이름 `order-api`)의 연결은 끊지 않습니다. 사용자 `report` 를 지우거나 권한을 바꾸지 않고, 노드를 다시 띄우지 않습니다.\n\n'
     '- `rabbitmqctl list_connections user name state` 로 사용자별 연결을 봅니다.\n'
     '- 사용자 상한: `rabbitmqctl set_user_limits 사용자 \'{"max-connections": N}\'`, 확인 `rabbitmqctl list_user_limits`\n'
     '- 사용자의 연결 모두 끊기: `rabbitmqctl close_all_user_connections 사용자 "사유"`\n\n' + WAIT.format(s=15),
     '상한은 새 연결부터 막고 이미 열린 연결은 끊지 않습니다. 끊은 뒤 작업이 다시 연결해도 10개에서 멈추는지 몇 초 뒤 다시 세어 보세요.',
     "rabbitmqctl list_connections user | sort | uniq -c\n"
     "rabbitmqctl set_user_limits report '{\"max-connections\": 10}'\n"
     "rabbitmqctl close_all_user_connections report \"connection leak, limited to 10\"\n"
     f"sleep 5; rabbitmqctl list_connections user | sort | uniq -c; tail -n 2 {R}/report_job.log\n\n"
     "# 사용자·vhost 단위 상한(max-connections, max-channels)은 새 연결을 거부할 뿐 이미 열린 연결은 그대로 둔다. 그래서 상한을 건 뒤 한 번 끊어 준다.\n"
     "# 누수가 있는 작업은 상한까지 다시 연결하고 그 뒤로는 거부된다. 근본 해결은 연결 하나를 오래 쓰고 채널로 나누도록 코드를 고치는 것이다",
     S3,
     [chk('사용자 report 의 연결 상한이 10 이다',
          py('l = api("user-limits/report")\nsys.exit(0 if l and l[0]["value"].get("max-connections") == 10 else 1)')),
      chk('report 의 연결이 10개 이하이고 몇 초 뒤에도 늘지 않는다',
          py('n1 = len([c for c in conns() if c["user"] == "report"]); time.sleep(2)\n'
             'n2 = len([c for c in conns() if c["user"] == "report"])\n'
             'sys.exit(0 if n1 <= 10 and n2 <= 10 else 1)')),
      chk('주문 API 의 연결은 그대로이고 사용자 report 와 권한도 그대로다',
          'pgrep -f "^python3 /srv/mq/order_api.py" > /dev/null && pgrep -f "^python3 /srv/mq/report_job.py" > /dev/null && ' +
          py('cs = [c for c in conns() if c["cname"] == "order-api" and c["user"] == "app"]\n'
             'p = [x for x in api("permissions") if x["user"] == "report"]\n'
             'sys.exit(0 if len(cs) == 1 and len(p) == 1 and (p[0]["configure"], p[0]["write"], p[0]["read"]) == (".*", ".*", ".*") else 1)'))])

# 4
b.nt('돌고 있는 소비자 그대로 두고 독 메시지 빼내기',
     f'송장 작업자(연결 이름 `invoice-worker`)가 쿼럼 큐 `invoice.process` 를 읽습니다. 금액이 숫자가 아닌 메시지를 받으면 `nack`(`requeue=true`)로 되돌려서, 그 메시지가 끝없이 다시 돌아옵니다(`{R}/invoice_worker.log`).\n\n'
     '**작업자를 멈추거나 코드를 바꾸지 않고**, 같은 메시지가 **3번을 넘게** 되돌아오면(배달 횟수 상한 3) 이미 만들어 둔 dead letter exchange `invoice.dlx` 로 보내 큐 `invoice.dead` 에 모이게 하세요. '
     '정상 메시지는 지금처럼 처리돼야 하고, `invoice.process` 를 지우거나 다시 만들지 않습니다.\n\n'
     '정책으로 겁니다: `rabbitmqctl set_policy 이름 \'큐 이름 정규식\' \'{"키": 값, ...}\' --apply-to queues`. 쿼럼 큐의 배달 횟수 상한 키는 `delivery-limit`, DLX 키는 `dead-letter-exchange` 입니다. '
     '확인은 `rabbitmqctl list_queues name messages` 와 `rabbitmqadmin get queue=invoice.dead count=10`. ' + WAIT.format(s=12),
     '쿼럼 큐는 메시지마다 되돌아온 횟수를 셉니다(`x-delivery-count`). 정책은 쓰고 있는 큐에도 바로 걸려서, 이미 여러 번 돈 메시지는 다음에 돌아올 때 바로 빠집니다. 숫자는 따옴표 없이 씁니다.',
     f"tail -n 5 {R}/invoice_worker.log\n"
     "rabbitmqctl set_policy invoice-poison '^invoice\\.process$' '{\"delivery-limit\": 3, \"dead-letter-exchange\": \"invoice.dlx\"}' --apply-to queues\n"
     "sleep 3; rabbitmqctl list_queues name messages\nrabbitmqadmin get queue=invoice.dead count=10\n\n"
     "# requeue=true 로 되돌린 메시지는 큐 앞쪽으로 와서 곧바로 다시 실패한다(poison message). 쿼럼 큐는 delivery-limit 을 넘으면 DLX 로 보내고, DLX 가 없으면 버린다.\n"
     "# 정책은 큐를 다시 만들지 않고 바로 적용된다. classic 큐에는 배달 횟수 상한이 없어 소비자가 requeue=false 로 거절해야 한다",
     S4,
     [chk('독 메시지만 모두 invoice.dead 에 모였다',
          py('bad = {l.strip() for l in open("/var/tmp/.lab_bad") if l.strip()}\n'
             'for i in range(25):\n'
             '    got = {json.loads(m["payload"])["id"] for m in peek("invoice.dead")} if q("invoice.dead") else set()\n'
             '    if bad and got == bad: sys.exit(0)\n'
             '    time.sleep(0.3)\n'
             'sys.exit(1)')),
      chk('invoice.process 가 비었고 정상 메시지는 모두 처리됐다',
          py('good = {l.strip() for l in open("/var/tmp/.lab_good") if l.strip()}\n'
             'ok = {l.split()[1] for l in open("/srv/mq/invoice_worker.log") if l.startswith("OK ")}\n'
             'x = q("invoice.process")\n'
             'sys.exit(0 if good and good <= ok and x and x.get("type") == "quorum" and qmsgs("invoice.process") == 0 else 1)')),
      chk('invoice.process 에 걸린 정책의 배달 횟수 상한이 3 이고 DLX 가 invoice.dlx 다',
          py('import re\n'
             'ps = [p for p in api("policies/%2F") if p["apply-to"] in ("queues", "all") and re.search(p["pattern"], "invoice.process")]\n'
             'd = max(ps, key=lambda p: p["priority"])["definition"] if ps else {}  # 3.9 의 큐 API 에는 적용된 정책 내용이 없어 정책 목록에서 고른다\n'
             'sys.exit(0 if d.get("delivery-limit") == 3 and d.get("dead-letter-exchange") == "invoice.dlx" else 1)')),
      chk('작업자가 처음 연결 그대로 돌고 있다',
          'pgrep -f "^python3 /srv/mq/invoice_worker.py" > /dev/null && ' +
          py('sys.exit(0 if len(consumers("invoice.process")) == 1 else 1)'))])

# 5
b.nt('dead letter 가 된 사유 세기',
     '알림이 사용자에게 가지 않는다는 문의가 들어왔습니다. 알림 큐 `notify` 는 길이 상한 20(`x-max-length`), TTL 2.5초(`x-message-ttl`)이고, 버려지는 메시지는 dead letter exchange `notify.dlx` 를 거쳐 큐 `notify.dead` 에 모입니다.\n\n'
     '`notify.dead` 의 메시지를 **사유별로** 세어 `/tmp/reasons.txt` 에 아래처럼 세 줄로 쓰세요(숫자는 실제 개수). 증거이므로 `notify.dead` 의 메시지는 하나도 지우지 않습니다.\n\n'
     '```\nexpired 0\nmaxlen 0\nrejected 0\n```\n\n'
     'dead letter 가 된 메시지에는 브로커가 헤더 `x-death` 를 붙입니다. 그 안의 `reason` 이 사유입니다(`expired` TTL 만료, `maxlen` 길이 상한 초과, `rejected` 소비자가 requeue 없이 거절). '
     '`rabbitmqadmin get queue=notify.dead count=100` 은 메시지를 보여 주고 다시 넣습니다(기본 `ackmode=ack_requeue_true`). '
     f'HTTP API 로는 `curl -s -u guest:guest -H "content-type: application/json" -X POST {API}/queues/%2F/notify.dead/get -d \'{{"count":100,"ackmode":"ack_requeue_true","encoding":"auto"}}\'` 입니다. ' + WAIT.format(s=12),
     '`x-death` 말고도 같은 사유가 `x-first-death-reason` 헤더에 한 번 더 적혀 있어서, 사유 글자를 그냥 세면 두 번씩 셉니다. JSON 으로 읽어 `x-death` 의 첫 항목만 보세요.',
     f"curl -s -u guest:guest -H 'content-type: application/json' -X POST {API}/queues/%2F/notify.dead/get -d '{{\"count\":1000,\"ackmode\":\"ack_requeue_true\",\"encoding\":\"auto\"}}' > /tmp/dead.json\n"
     "python3 -c 'import json,collections; c=collections.Counter(m[\"properties\"][\"headers\"][\"x-death\"][0][\"reason\"] for m in json.load(open(\"/tmp/dead.json\"))); "
     "print(\"\\n\".join(\"%s %d\" % (r, c[r]) for r in (\"expired\", \"maxlen\", \"rejected\")))' > /tmp/reasons.txt\n"
     "cat /tmp/reasons.txt; rabbitmqctl list_queues name messages\n\n"
     "# 같은 큐에서도 사유가 다르면 고칠 곳이 다르다: rejected 는 소비자(형식 오류), maxlen 은 소비자가 멈춘 동안 넘친 것, expired 는 TTL 안에 처리하지 못한 것.\n"
     "# x-death 는 큐·사유별 count 를 쌓는 배열이고, 가장 최근 것이 맨 앞이다. 조사할 때는 requeue 로 읽어 증거를 남긴다",
     S5,
     [chk('/tmp/reasons.txt 의 사유별 수가 맞다',
          '[ -s /var/tmp/.lab_reasons ] && [ "$(grep -v "^[[:space:]]*$" /tmp/reasons.txt | sed "s/[[:space:]]\\{1,\\}/ /g; s/ $//" | sort)" = "$(sort /var/tmp/.lab_reasons)" ]'),
      chk('notify.dead 의 메시지를 지우지 않았다',
          py('sys.exit(0 if qmsgs("notify.dead") == int(open("/var/tmp/.lab_total").read()) else 1)'))])

b.choice('DLX 없이 배달 횟수 상한만 건 쿼럼 큐',
         '쿼럼 큐에 정책 `{"delivery-limit": 5}` 만 걸고 dead letter exchange 는 정하지 않았습니다. 어떤 메시지가 5번을 넘게 되돌아오면 어떻게 될까요?',
         '상한을 넘은 메시지를 보낼 곳이 없을 때를 생각해 보세요.',
         ['큐에서 빠져 버려지고, 어디에도 남지 않아 나중에 원인을 볼 수 없다',
          '큐 맨 뒤로 옮겨져 다른 메시지를 모두 처리한 다음에 다시 배달된다',
          '보낼 곳이 없으니 상한이 무시되고 지금처럼 계속 다시 배달된다',
          '브로커가 기본 exchange 의 이름이 같은 .dlq 큐를 만들어 거기로 옮긴다'], 0,
         '쿼럼 큐는 delivery-limit 을 넘은 메시지를 dead letter 로 처리하는데, DLX 가 없으면 그냥 버립니다. 무한 반복은 멈추지만 그 메시지는 사라져 원인을 조사할 수 없습니다. '
         '그래서 delivery-limit 은 `dead-letter-exchange` 와 함께 걸고, 그 exchange 에 큐를 묶어 둡니다. 맨 뒤로 옮기거나 상한을 무시하는 동작은 없고, 브로커가 큐를 알아서 만들지도 않습니다.')

b.fill('메모리를 무엇이 쓰는지 영역별로 보기',
       '메모리 알람이 났을 때 노드 메모리를 큐 프로세스·연결·메시지 본문(binary)·관리 DB 같은 영역별로 나눠 보고 싶습니다. 빈칸을 고르세요.',
       'status 는 합계만 보여 줍니다. 영역별 내역을 주는 하위 명령이 따로 있습니다.',
       'rabbitmq-diagnostics {0} --unit mb',
       ['memory_breakdown', 'alarms', 'status', 'environment'], [0],
       '`rabbitmq-diagnostics memory_breakdown` 은 connection_readers·queue_procs·binary·mgmt_db 처럼 영역별로 얼마나 쓰는지 크기 순으로 보여 줍니다(`--unit mb` 로 단위를 정함). '
       '`alarms` 는 알람이 났는지만, `status` 는 합계와 기준만, `environment` 는 설정 값만 보여 줍니다. binary 가 크면 큐에 쌓인 메시지 본문, connection_* 가 크면 연결 수를 먼저 의심합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# 알람 때문에 보내는 연결이 막혀(blocked) 있고, 기준이 100MB 로 너무 낮다
rabbitmq-diagnostics alarms; rabbitmqctl list_connections name state
rabbitmq-diagnostics status | grep -iE 'total memory|watermark'

# 지금 도는 노드의 기준을 기본값(메모리의 40%)으로 돌린다
rabbitmqctl set_vm_memory_high_watermark 0.4

# 재시작해도 다시 막히지 않게 설정 파일에서도 지운다
```edit /etc/rabbitmq/rabbitmq.conf
-vm_memory_high_watermark.absolute = 100MB
```

rabbitmq-diagnostics alarms; rabbitmqctl list_queues name messages

# 메모리가 알람 기준을 넘으면 노드는 발행하는 연결을 모두 blocked 로 멈춘다(소비는 계속된다). 빈 노드도 100MB 보다 커서 바로 알람이 났다.
# set_vm_memory_high_watermark 는 실행 중인 값만 바꾼다. 설정 파일을 같이 고치지 않으면 재시작 뒤 다시 막힌다''',
    2: EX + '''rabbitmqctl list_queues name messages_ready messages_unacknowledged consumers

# 연결 pid 와 앱이 붙인 이름만 뽑아 본다. invoice-worker-2 바로 앞의 pid 가 끊을 연결이다
rabbitmqctl list_connections pid client_properties | grep -o '<rabbit[^>]*>\\|invoice-worker-[0-9]'
rabbitmqctl close_connection '<rabbit@localhost.1798022806.822.0>' 'stuck consumer'

sleep 3; rabbitmqctl list_queues name messages_ready messages_unacknowledged consumers

# ack 를 받지 못한 메시지는 채널·연결이 닫힐 때 큐로 돌아가(redelivered=true) 다른 소비자에게 간다. 멈춘 소비자가 있는 한 그대로 묶여 있다.
# 3.8 이후는 consumer_timeout(기본 30분)이 지나면 브로커가 그 채널을 닫는다. 처리 시간이 긴 작업은 이 값과 함께 정한다''',
    5: EX + '''# 메시지를 JSON 으로 엿보고 reason 만 뽑아 센다
rabbitmqadmin -f raw_json get queue=notify.dead count=100 | grep -o '"reason":"[a-z]*"' | sort | uniq -c

cat > /tmp/reasons.txt <<'EOF'
expired 6
maxlen 8
rejected 4
EOF

# 같은 큐에서도 사유가 다르면 고칠 곳이 다르다: rejected 는 소비자(형식 오류), maxlen 은 소비자가 멈춘 동안 넘친 것, expired 는 TTL 안에 처리하지 못한 것.
# x-death 는 큐·사유별 count 를 쌓는 배열이고, 가장 최근 것이 맨 앞이다. 조사할 때는 requeue 로 읽어 증거를 남긴다'''
})

if __name__ == '__main__':
    preview(b)
