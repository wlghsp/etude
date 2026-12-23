import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from set1470 import setup, py, WAIT, R
# 세트 1501: 메시지 큐 단원 147(메시지 큐 기초) 실습 — 진짜 RabbitMQ 기초 3: vhost·사용자·권한, 큐 인자, 메시지 속성, 관리 API, 정의 옮기기. 단원 147, 세트 1491 뒤에 둔다.
# 근거: 2026-12-22 조정자 지시(단원 147 실습 비율 36%, linux-rabbitmq 기초 3). 공통 setup·체크 도구는 set1470.py 에 있다.
# 이 이미지에서 확인한 것(3.9.27, pika 1.2):
#   - 새 vhost 에는 guest 도 권한이 없다(add_vhost 는 권한을 주지 않는다). 권한 없는 vhost 로 붙으면 연결 단계에서 530 NOT_ALLOWED.
#   - 권한 정규식: queue.declare 는 큐 이름에 configure, queue.bind 는 큐에 write·exchange 에 read, basic.get/consume 은 큐에 read,
#     basic.publish 는 exchange 에 write(기본 exchange 는 amq.default). 정규식은 앞에서부터 맞추지 않으므로 ^ 를 붙여야 접두가 된다.
#   - 이미 있는 큐를 인자 하나라도 다르게 선언하면 406 PRECONDITION_FAILED "inequivalent arg 'x-...'". 인자 순서는 상관없다.
#   - 관리 API 의 /api/definitions/<vhost> 로 받은 파일을 다른 vhost 의 같은 주소(rabbitmqadmin -V 새vhost import)에 넣으면 그 vhost 에 만들어진다.
#     권한·사용자·메시지는 vhost 정의에 들어 있지 않다. 관리자(guest)는 권한 없는 vhost 에도 import 할 수 있다.
# 비교한 세트: 66(퀴즈), 1368(출력·손 추적 라우팅), 1480(진짜: exchange 종류·topic 경계·durable/persistent·ack·nack·쌓인 양),
#   1490(진짜: mandatory·confirm·우선순위·RPC·headers), 1491(진짜: 전달 보장), 1205:6(출력 흉내: 소비만 하는 사용자 권한 읽기),
#   1470·1471·1493(진짜 운영·장애: 1493:3 은 정의 백업에서 바인딩 골라 되살리기, 1493:6 은 import 가 지우지 않는다는 객관식).
#   겹치지 않는 새 각도: 1 앱마다 vhost 를 나누고 자기 vhost 에만 권한 주기, 2 접두 정규식으로 configure/write/read 를 나눠 "자기 큐만 만들고 읽되 보내지는 못하게"
#   (바인딩에 필요한 권한까지, 1205:6 은 출력 읽기), 3 이미 있는 큐의 인자를 읽어 앱 선언을 맞추기(지우지 않고), 4 꺼내지 않고 메시지 속성(content_type·expiration·message_id) 읽기,
#   5 관리 HTTP API 로 큐 상태를 JSON 으로 읽는 스크립트(vhost `/` 의 %2F), 6 한 vhost 의 정의를 새 vhost 로 옮기고 권한 맞추기(1493:3 은 같은 vhost 에서 골라 되살리기).
#   객관식은 vhost 사이의 격리, 빈칸은 set_permissions 의 칸 순서(보내기만 하는 앱).
# 학습자는 root, 채점은 dash. 기대값은 /var/tmp/.lab_* (위협 모델 안).

# 체크용 pika 도구: 사용자·vhost 로 붙어 fn(ch) 를 해 보고 성공 여부를 돌려준다
PK = ('import pika\n'
      'def tryit(u, pw, v, fn):\n'
      '    try:\n'
      '        c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", virtual_host=v, credentials=pika.PlainCredentials(u, pw), connection_attempts=1))\n'
      '    except Exception:\n'
      '        return False\n'
      '    try:\n'
      '        fn(c.channel()); ok = True\n'
      '    except Exception:\n'
      '        ok = False\n'
      '    try: c.close()\n'
      '    except Exception: pass\n'
      '    return ok\n')

# 1: 두 앱이 기본 vhost `/` 를 같이 쓴다
S1 = setup(r'''rabbitmqctl -q add_user shop-app shop-pw >/dev/null
rabbitmqctl -q add_user billing-app billing-pw >/dev/null
rabbitmqctl -q set_permissions -p / shop-app '.*' '.*' '.*'
rabbitmqctl -q set_permissions -p / billing-app '.*' '.*' '.*'
rabbitmqadmin declare queue name=orders durable=true >/dev/null
rabbitmqadmin declare queue name=invoices durable=true >/dev/null
''')

# 2: 보고서 앱 사용자. 권한이 아직 없다
S2 = setup(r'''rabbitmqctl -q add_user report-app report-pw >/dev/null
rabbitmqadmin declare exchange name=events type=topic durable=true >/dev/null
for q in orders payments; do rabbitmqadmin declare queue name=$q durable=true >/dev/null; rabbitmqadmin publish routing_key=$q payload="secret-$q" >/dev/null; done
''')

# 3: 운영팀이 인자를 붙여 만든 큐 payments 와, 다른 인자로 선언하다 죽는 결제 작업자
PAYW = '''import os, pika
QUEUE = os.environ.get("PAY_QUEUE", "payments")  # 시험용으로 큐 이름을 바꿀 수 있다
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", client_properties={"connection_name": "pay-worker"}))
ch = c.channel()
# 큐가 없으면 만든다(새 환경에서도 이 작업자가 큐를 만든다)
ch.queue_declare(QUEUE, durable=True, arguments={"x-message-ttl": 60000})
log = open("/srv/mq/done.log", "a", buffering=1)
# 2초 동안 새 메시지가 없으면 끝난다
for m, p, body in ch.consume(QUEUE, inactivity_timeout=2):
    if m is None:
        break
    log.write("done %s\\n" % body.decode())
    ch.basic_ack(m.delivery_tag)
c.close()
print("idle")
'''
S3 = setup(r'''T=$(printf '21600000\n43200000\n64800000\n86400000\n' | shuf -n1); L=$(( (2 + RANDOM % 8) * 1000 ))
rabbitmqadmin declare exchange name=payments.dlx type=fanout durable=true >/dev/null
rabbitmqadmin declare queue name=payments.dlq durable=true >/dev/null
rabbitmqadmin declare binding source=payments.dlx destination=payments.dlq >/dev/null
rabbitmqadmin declare queue name=payments durable=true arguments="{\"x-message-ttl\": $T, \"x-max-length\": $L, \"x-dead-letter-exchange\": \"payments.dlx\"}" >/dev/null
echo "{\"x-message-ttl\": $T, \"x-max-length\": $L, \"x-dead-letter-exchange\": \"payments.dlx\"}" > /var/tmp/.lab_args
N=$(( 4 + RANDOM % 5 )); : > /var/tmp/.lab_pay
for i in $(seq 1 $N); do p="pay-$(( 1000 + RANDOM % 9000 ))-$i"; echo $p >> /var/tmp/.lab_pay; rabbitmqadmin publish routing_key=payments payload=$p >/dev/null; done
: > /srv/mq/done.log
python3 /srv/mq/pay_worker.py > /srv/mq/pay_worker.log 2>&1 || true
grep -q PRECONDITION_FAILED /srv/mq/pay_worker.log
''', [('/srv/mq/pay_worker.py', PAYW)])

# 4: 받은편지함 큐. 메시지마다 속성이 다르다(본문 모양으로는 알 수 없게 섞는다)
S4 = setup(r'''python3 - <<'EOF'
import pika, random
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1")); ch = c.channel()
ch.queue_declare("inbox", durable=True)
n = random.randint(11, 14)
ids = random.sample(range(1000, 9999), n)
kinds = ["application/json"] * (n - 5) + ["text/plain", "text/plain", "application/xml", None, "application/json; charset=utf-8"]
random.shuffle(kinds)
# 만료 시간이 붙은 메시지: json 둘, json 아닌 것 하나 이상
exp = set(random.sample([i for i in range(n) if kinds[i] == "application/json"], 2)) | set(random.sample([i for i in range(n) if kinds[i] != "application/json"], 2))
bad, ex = [], []
for i in range(n):
    mid = "m-%d" % ids[i]
    body = random.choice(['{"to": "u%d", "text": "hi"}' % i, 'to=u%d text=hi' % i, '<mail><to>u%d</to></mail>' % i])
    props = pika.BasicProperties(content_type=kinds[i], message_id=mid, delivery_mode=2, expiration="86400000" if i in exp else None)
    ch.basic_publish("", "inbox", body.encode(), props)
    if kinds[i] != "application/json": bad.append(mid)
    if i in exp: ex.append(mid)
open("/var/tmp/.lab_bad", "w").write("\n".join(bad) + "\n")
open("/var/tmp/.lab_exp", "w").write("\n".join(ex) + "\n")
open("/var/tmp/.lab_n", "w").write("%d\n" % n)
c.close()
EOF
for i in $(seq 1 30); do [ "$(rabbitmqctl -q --no-table-headers list_queues name messages | awk '$1 == "inbox" {print $2}')" = "$(cat /var/tmp/.lab_n)" ] && break; sleep 0.3; done
''')

# 5: vhost 둘에 큐 상태가 다르다. 소비자는 ack 하지 않고 prefetch 만큼 쥐고 있는 앱
HOLDER = '''import pika, sys
v, q, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", virtual_host=v, client_properties={"connection_name": q + "-app"}))
ch = c.channel()
ch.basic_qos(prefetch_count=n)
ch.basic_consume(q, lambda ch, m, p, body: None)  # 처리 확인을 보내지 않고 쥐고만 있다
ch.start_consuming()
'''
S5 = setup(r'''rabbitmqctl -q add_vhost shop
rabbitmqctl -q set_permissions -p shop guest '.*' '.*' '.*'
R1=$(( 5 + RANDOM % 20 )); R2=$(( 10 + RANDOM % 20 )); U2=$(( 2 + RANDOM % 5 ))
rabbitmqadmin declare queue name=mail.send durable=true >/dev/null
rabbitmqadmin -V shop declare queue name=mail.send durable=true >/dev/null
rabbitmqadmin -V shop declare queue name=orders.new durable=true >/dev/null
python3 - $R1 $R2 <<'EOF'
import pika, sys
for v, q, n in [("/", "mail.send", int(sys.argv[1])), ("shop", "orders.new", int(sys.argv[2]))]:
    c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", virtual_host=v)); ch = c.channel()
    for i in range(n): ch.basic_publish("", q, ("m%d" % i).encode())
    c.close()
EOF
cd /srv/mq
setsid nohup python3 /srv/mq/holder.py shop orders.new $U2 > /dev/null 2>&1 < /dev/null &
setsid nohup python3 /srv/mq/holder.py shop mail.send 5 > /dev/null 2>&1 < /dev/null &
cd /
api() { curl -s -u guest:guest "http://127.0.0.1:15672/api/queues/$1" | python3 -c 'import json,sys; d=json.load(sys.stdin); print(d.get("messages_ready"), d.get("messages_unacknowledged"), d.get("consumers"))'; }
for i in $(seq 1 60); do [ "$(api shop/orders.new)" = "$(( R2 - U2 )) $U2 1" ] && [ "$(api %2F/mail.send)" = "$R1 0 0" ] && [ "$(api shop/mail.send)" = "0 0 1" ] && break; sleep 0.25; done
[ "$(api shop/orders.new)" = "$(( R2 - U2 )) $U2 1" ] && [ "$(api %2F/mail.send)" = "$R1 0 0" ] && [ "$(api shop/mail.send)" = "0 0 1" ]
''', [('/srv/mq/holder.py', HOLDER)])

# 6: 결제 앱의 옛 vhost legacy. 큐·바인딩·인자·정책은 문제마다 조금씩 다르다
S6 = setup(r'''rabbitmqctl -q add_vhost legacy
rabbitmqctl -q set_permissions -p legacy guest '.*' '.*' '.*'
rabbitmqctl -q add_user pay-app pay-pw >/dev/null
P=$(printf '^pay\\.\n^pay[.-]\n^(pay|payment)\\.\n' | shuf -n1)
rabbitmqctl -q set_permissions -p legacy pay-app "$P" "$P" "$P"
A="rabbitmqadmin -V legacy declare"
T=$(( (1 + RANDOM % 6) * 5000 )); L=$(( (1 + RANDOM % 9) * 1000 ))
$A exchange name=pay.events type=topic durable=true >/dev/null
$A exchange name=pay.dlx type=fanout durable=true >/dev/null
$A queue name=pay.requests durable=true arguments="{\"x-dead-letter-exchange\": \"pay.dlx\", \"x-max-length\": $L}" >/dev/null
$A queue name=pay.retry durable=true arguments="{\"x-message-ttl\": $T, \"x-dead-letter-exchange\": \"pay.events\", \"x-dead-letter-routing-key\": \"pay.request.retry\"}" >/dev/null
$A queue name=pay.dlq durable=true >/dev/null
$A binding source=pay.dlx destination=pay.dlq >/dev/null
for k in $(printf 'pay.request.card\npay.request.bank\npay.request.*\npay.request.#\npay.request.retry\n' | shuf -n $(( 2 + RANDOM % 2 ))); do
  $A binding source=pay.events destination=pay.requests routing_key="$k" >/dev/null
done
X=$(printf 'audit\nreport\nnotify\n' | shuf -n1)
$A queue name=pay.$X durable=true >/dev/null
$A binding source=pay.events destination=pay.$X routing_key="pay.#" >/dev/null
$A policy name=pay-limit pattern='^pay\.' apply-to=queues definition="{\"max-length-bytes\": $(( (1 + RANDOM % 9) * 1048576 ))}" priority=$(( RANDOM % 5 )) >/dev/null
for i in 1 2 3; do rabbitmqadmin -V legacy publish routing_key=pay.requests payload="req-$i" >/dev/null; done
python3 - <<'EOF'
import json, urllib.request
r = urllib.request.Request("http://127.0.0.1:15672/api/definitions/legacy", headers={"Authorization": "Basic Z3Vlc3Q6Z3Vlc3Q="})
json.dump(json.load(urllib.request.urlopen(r)), open("/var/tmp/.lab_def", "w"), sort_keys=True)
r = urllib.request.Request("http://127.0.0.1:15672/api/permissions/legacy/pay-app", headers={"Authorization": "Basic Z3Vlc3Q6Z3Vlc3Q="})
json.dump(json.load(urllib.request.urlopen(r)), open("/var/tmp/.lab_perm", "w"))
EOF
''')

# 6 체크: vhost 정의를 vhost 이름 없이 비교할 수 있게 고른 칸만 정렬해 둔다
NORM = ('def norm(d):\n'
        '    pick = lambda xs, ks: sorted(json.dumps({k: x.get(k) for k in ks}, sort_keys=True) for x in xs)\n'
        '    return [pick(d.get("exchanges", []), ["name", "type", "durable", "auto_delete", "internal", "arguments"]),\n'
        '            pick(d.get("queues", []), ["name", "durable", "auto_delete", "arguments"]),\n'
        '            pick(d.get("bindings", []), ["source", "destination", "destination_type", "routing_key", "arguments"]),\n'
        '            pick(d.get("policies", []), ["name", "pattern", "apply-to", "definition", "priority"])]\n'
        'saved = json.load(open("/var/tmp/.lab_def"))\n')

b = SetBuilder(1501, '진짜 RabbitMQ 기초 손연습 3: 앱마다 vhost 나누기, 접두로 나눈 권한, 이미 있는 큐의 인자, 메시지 속성 읽기, 관리 API 로 큐 상태 읽기, 정의를 새 vhost 로 옮기기',
               '진짜 RabbitMQ 3.9 노드에서 여러 앱이 브로커 하나를 함께 쓸 때 필요한 기초를 손으로 익힙니다. 앱마다 vhost 를 나누고 사용자에게 자기 vhost 만 열어 주고, '
               'configure·write·read 권한을 이름 접두로 나눠 "자기 큐만 만들고 읽게" 합니다. 이미 있는 큐의 인자를 읽어 앱 선언을 맞추고, 메시지를 꺼내 버리지 않고 속성을 읽고, '
               '관리 HTTP API 의 JSON 으로 큐 상태를 읽는 스크립트를 쓰고, 한 vhost 의 정의를 새 vhost 로 옮깁니다. 문제를 열 때 노드를 띄우느라 터미널이 열리기까지 10초 안팎 걸립니다.',
               'linux-rabbitmq', '메시지 큐', 147, 131, '🐇',
               [{"title": "RabbitMQ: Virtual Hosts", "url": "https://www.rabbitmq.com/docs/vhosts"},
                {"title": "RabbitMQ: Authentication, Authorisation, Access Control", "url": "https://www.rabbitmq.com/docs/access-control"},
                {"title": "RabbitMQ: Queues (optional arguments, property equivalence)", "url": "https://www.rabbitmq.com/docs/queues#optional-arguments"},
                {"title": "RabbitMQ: Publishers (message properties)", "url": "https://www.rabbitmq.com/docs/publishers#message-properties"},
                {"title": "RabbitMQ: Management Plugin HTTP API", "url": "https://www.rabbitmq.com/docs/management#http-api"},
                {"title": "RabbitMQ: Schema Definition Export and Import", "url": "https://www.rabbitmq.com/docs/definitions"}], 1501)
b.use_case = '여러 서비스가 RabbitMQ 하나를 함께 쓸 때 vhost·사용자·권한을 나눠 서로 건드리지 못하게 하고, 큐 인자·메시지 속성·관리 API 로 상태를 읽고, 정의를 다른 vhost 로 옮길 수 있어요.'

# 1
b.nt('앱마다 vhost 를 나눠 서로 못 보게 하기',
     '주문 앱(사용자 `shop-app`, 비밀번호 `shop-pw`)과 정산 앱(사용자 `billing-app`, 비밀번호 `billing-pw`)이 기본 vhost `/` 를 함께 씁니다. '
     '그래서 주문 앱이 정산 큐를 실수로 지우거나 읽을 수 있습니다.\n\n'
     '1. vhost `shop` 과 `billing` 을 만드세요.\n'
     '2. `shop-app` 은 `shop` 에서만, `billing-app` 은 `billing` 에서만 무엇이든(만들기·보내기·받기) 할 수 있게 하세요.\n'
     '3. 두 사용자가 `/` 와 상대 vhost 에는 **아예 붙지 못하게** 하세요. guest 는 그대로 둡니다.\n\n'
     '도구: `rabbitmqctl add_vhost 이름`, `rabbitmqctl set_permissions -p vhost 사용자 configure write read`(정규식 세 개), `rabbitmqctl clear_permissions -p vhost 사용자`, '
     '`rabbitmqctl list_permissions -p vhost`, `rabbitmqctl list_user_permissions 사용자`. 채점은 두 사용자로 각 vhost 에 실제로 붙어 큐를 만들고 보내고 받아 봅니다. ' + WAIT.format(s=8),
     'vhost 는 이름 공간을 통째로 나눕니다. 사용자는 권한이 있는 vhost 에만 붙을 수 있고, 권한은 vhost 마다 따로 줍니다. 이미 준 `/` 의 권한도 거둬야 합니다.',
     "rabbitmqctl list_user_permissions shop-app\n"
     "rabbitmqctl add_vhost shop\nrabbitmqctl add_vhost billing\n"
     "rabbitmqctl set_permissions -p shop shop-app '.*' '.*' '.*'\n"
     "rabbitmqctl set_permissions -p billing billing-app '.*' '.*' '.*'\n"
     "rabbitmqctl clear_permissions -p / shop-app\nrabbitmqctl clear_permissions -p / billing-app\n"
     "rabbitmqctl list_user_permissions shop-app; rabbitmqctl list_user_permissions billing-app\n\n"
     "# 권한은 (사용자, vhost) 마다 있다. 권한이 없는 vhost 에는 연결부터 NOT_ALLOWED 로 거절된다.\n"
     "# 새 vhost 를 만들어도 예전 vhost 권한은 그대로 남으니 clear_permissions 로 거둔다",
     S1,
     [chk('두 앱이 각자 자기 vhost 에서 만들고 보내고 받을 수 있다',
          py(PK +
             'def full(ch):\n'
             '    n = "lab.probe.%d" % time.time_ns()\n'
             '    ch.queue_declare(n, exclusive=True)\n'
             '    ch.basic_publish("", n, b"x")\n'
             '    for i in range(20):\n'
             '        m = ch.basic_get(n, auto_ack=True)\n'
             '        if m[0]: return\n'
             '        time.sleep(0.1)\n'
             '    raise Exception("no message")\n'
             'sys.exit(0 if tryit("shop-app", "shop-pw", "shop", full) and tryit("billing-app", "billing-pw", "billing", full) else 1)')),
      chk('두 앱이 / 와 상대 vhost 에는 붙지 못한다',
          py(PK +
             'nop = lambda ch: None\n'
             'bad = [("shop-app", "shop-pw", "/"), ("shop-app", "shop-pw", "billing"), ("billing-app", "billing-pw", "/"), ("billing-app", "billing-pw", "shop")]\n'
             'sys.exit(1 if any(tryit(u, p, v, nop) for u, p, v in bad) else 0)')),
      chk('guest 는 / 를 그대로 쓴다', py(PK + 'sys.exit(0 if tryit("guest", "guest", "/", lambda ch: ch.queue_declare("orders", passive=True)) else 1)'))])

# 2
b.nt('자기 큐만 만들고 읽되 보내지는 못하는 사용자',
     '보고서 앱(사용자 `report-app`, 비밀번호 `report-pw`)은 vhost `/` 에서 이렇게 일합니다.\n'
     '- 이름이 `report.` 으로 시작하는 자기 큐를 만들고(예: `report.daily`), topic exchange `events` 에 바인딩해서 이벤트를 받아 읽습니다.\n'
     '- 메시지를 **보내지는 않습니다.**\n\n'
     '지금 `report-app` 에는 권한이 하나도 없습니다. 위 일은 모두 되고, 다음은 **모두 거부되게** 권한 하나를 정하세요.\n'
     '- `report.` 으로 시작하지 않는 큐 만들기(예: `orders.tmp`, `old-report.x`, `reports`)\n'
     '- 다른 큐(`orders`, `payments`) 읽기\n'
     '- `events` 나 기본 exchange 로 메시지 보내기\n\n'
     '`rabbitmqctl set_permissions -p / report-app configure write read` 의 세 칸은 각각 정규식이고, 이름의 **일부**만 맞아도 맞은 것으로 칩니다. '
     '바인딩(queue.bind)은 큐 쪽 write 와 exchange 쪽 read 를 봅니다. 시험해 보려면 pika 로 `report-app` 으로 붙어 보세요(실패하면 `ACCESS_REFUSED`). ' + WAIT.format(s=8),
     '세 칸에 무엇을 넣을지 동작별로 나눠 보세요. 큐 만들기, 바인딩, 받기, 보내기가 각각 어느 칸의 어떤 이름(큐 또는 exchange)을 보는지 정리하면 됩니다. 정규식의 `.` 은 아무 글자 하나입니다.',
     "rabbitmqctl set_permissions -p / report-app '^report\\.' '^report\\.' '^(report\\..*|events)$'\n"
     "rabbitmqctl list_user_permissions report-app\n\n"
     "# configure 는 큐 만들기·지우기, write 는 보내기(exchange)와 바인딩의 큐 쪽, read 는 받기(큐)와 바인딩의 exchange 쪽에 쓰인다.\n"
     "# ^ 가 없으면 이름 중간에서도 맞고, 이스케이프하지 않은 . 은 아무 글자라 'reports' 도 맞는다. write 에 events 를 넣으면 보낼 수 있게 된다",
     S2,
     [chk('자기 큐를 만들어 events 에 묶고 받아 읽을 수 있다',
          py(PK +
             'n = "report.%d" % time.time_ns(); t = tag()\n'
             'def work(ch):\n'
             '    ch.queue_declare(n, exclusive=True)\n'
             '    ch.queue_bind(n, "events", "lab.#")\n'
             '    pub("events", "lab.x", t)\n'
             '    for i in range(20):\n'
             '        m = ch.basic_get(n, auto_ack=True)\n'
             '        if m[0] and m[2].decode() == t: return\n'
             '        time.sleep(0.1)\n'
             '    raise Exception("no message")\n'
             'sys.exit(0 if tryit("report-app", "report-pw", "/", work) else 1)')),
      chk('다른 이름의 큐 만들기와 남의 큐 읽기는 거부된다',
          py(PK +
             's = "%d" % time.time_ns()\n'
             'tries = [lambda ch: ch.queue_declare("orders.tmp" + s, exclusive=True), lambda ch: ch.queue_declare("old-report." + s, exclusive=True),\n'
             '         lambda ch: ch.queue_declare("reports" + s, exclusive=True), lambda ch: ch.queue_declare("xreport." + s, exclusive=True),\n'
             '         lambda ch: ch.basic_get("orders"), lambda ch: ch.basic_get("payments")]\n'
             'sys.exit(1 if any(tryit("report-app", "report-pw", "/", f) for f in tries) else 0)')),
      chk('어느 exchange 로도 보낼 수 없다',
          py(PK +
             'def send(ex, key):\n'
             '    def f(ch):\n'
             '        ch.confirm_delivery(); ch.basic_publish(ex, key, b"x")\n'
             '    return f\n'
             'sys.exit(1 if any(tryit("report-app", "report-pw", "/", send(e, k)) for e, k in [("events", "lab.x"), ("", "orders"), ("amq.topic", "x")]) else 0)'))])

# 3
b.nt('이미 있는 큐의 인자에 앱 선언 맞추기',
     f'결제 작업자 `{R}/pay_worker.py` 는 시작할 때 큐 `payments` 를 선언(없으면 만들기)한 뒤 메시지를 처리하고 `{R}/done.log` 에 남깁니다(2초 동안 새 메시지가 없으면 끝납니다). '
     f'그런데 운영팀이 이 큐를 인자를 붙여 미리 만들어 두어서, 작업자가 바로 죽습니다(`{R}/pay_worker.log`).\n\n'
     '큐에는 처리를 기다리는 결제가 쌓여 있으니 **큐는 지우지 말고**, 작업자의 선언을 **지금 큐의 인자와 똑같이** 고친 뒤 작업자를 돌려 쌓인 결제를 처리하세요. '
     '새 환경에서는 이 작업자가 큐를 처음 만들기도 하므로, 선언을 지우거나 "있는지 확인만" 하게 바꾸지 말고 같은 인자로 만들게 하세요. '
     '채점은 환경 변수 `PAY_QUEUE` 로 새 이름을 주고 작업자를 돌려, 새로 생긴 큐의 인자도 봅니다.\n\n'
     '`rabbitmqctl list_queues name durable arguments messages` 로 큐의 인자를 봅니다. ' + WAIT.format(s=8),
     '오류 문구에 어떤 인자가 다른지 나옵니다. 하나만 고치고 다시 돌리면 다음 인자에서 또 걸릴 수 있으니 큐의 인자를 모두 보고 맞추세요. 값의 종류(숫자인지 글자인지)도 같아야 합니다.',
     f"cat {R}/pay_worker.log\n"
     "rabbitmqctl list_queues name durable arguments messages\n"
     "# 예: [{\"x-message-ttl\",43200000},{\"x-max-length\",5000},{\"x-dead-letter-exchange\",<<\"payments.dlx\">>}] 라면\n"
     "python3 - <<'EOF'\n"
     "import json, subprocess, urllib.request\n"
     "r = urllib.request.Request('http://127.0.0.1:15672/api/queues/%2F/payments', headers={'Authorization': 'Basic Z3Vlc3Q6Z3Vlc3Q='})\n"
     "args = json.load(urllib.request.urlopen(r))['arguments']\n"
     "p = '/srv/mq/pay_worker.py'\n"
     "s = open(p).read().replace('arguments={\"x-message-ttl\": 60000}', 'arguments=' + json.dumps(args))\n"
     "open(p, 'w').write(s)\n"
     "EOF\n"
     f"grep -n queue_declare {R}/pay_worker.py\n"
     f"python3 {R}/pay_worker.py; rabbitmqctl list_queues name messages\n\n"
     "# 이미 있는 큐를 다시 선언할 때는 durable·인자가 모두 같아야 한다. 하나라도 다르면 406 PRECONDITION_FAILED 로 채널이 닫힌다.\n"
     "# 큐 인자는 만든 뒤 바꿀 수 없다. 바꿀 값이 자주 바뀌면 큐 인자 대신 정책(policy)으로 거는 편이 운영하기 쉽다",
     S3,
     [chk('payments 가 처음 인자 그대로 남아 있고 쌓인 결제가 모두 처리됐다',
          py('x = q("payments"); want = json.load(open("/var/tmp/.lab_args"))\n'
             'if not x or x["arguments"] != want or not x["durable"]: sys.exit(1)\n'
             'pays = sorted(l.strip() for l in open("/var/tmp/.lab_pay") if l.strip())\n'
             'done = sorted(set(l.split()[1] for l in open("/srv/mq/done.log") if l.startswith("done ")))\n'
             'sys.exit(0 if pays and all(p in done for p in pays) and qmsgs("payments") == 0 else 1)')),
      chk('작업자가 새 이름의 큐를 같은 인자로 만들고 정상으로 끝난다',
          py('import subprocess, os\n'
             'n = "lab.pay.%d" % time.time_ns(); want = json.load(open("/var/tmp/.lab_args"))\n'
             'r = subprocess.run(["timeout", "8", "python3", "/srv/mq/pay_worker.py"], env=dict(os.environ, PAY_QUEUE=n), capture_output=True, cwd="/srv/mq")\n'
             'x = q(n)\n'
             'try: api("queues/%2F/" + n, method="DELETE")\n'
             'except Exception: pass\n'
             'sys.exit(0 if r.returncode == 0 and x and x["durable"] and x["arguments"] == want else 1)'))])

# 4
b.nt('꺼내 버리지 않고 메시지 속성 읽기',
     '알림 서비스의 큐 `inbox` 에 메시지가 쌓여 있습니다. 알림 작업자는 `content_type` 속성이 정확히 `application/json` 인 메시지만 처리할 수 있습니다. '
     '본문 모양은 믿을 수 없습니다(JSON 처럼 생긴 글자도 속성은 다를 수 있습니다).\n\n'
     '1. `/tmp/not_json.txt`: `content_type` 이 정확히 `application/json` 이 **아닌**(속성이 아예 없는 것도 포함) 메시지의 `message_id` 를 큐에 있는 순서대로 한 줄에 하나씩.\n'
     '2. `/tmp/expiring.txt`: `expiration` 속성이 붙어 있는 메시지의 `message_id` 를 큐에 있는 순서대로 한 줄에 하나씩.\n\n'
     '**메시지는 하나도 큐에서 없어지면 안 됩니다.** `rabbitmqadmin get queue=inbox count=20 ackmode=모드` 의 ackmode 를 잘 고르세요. '
     '`rabbitmqadmin -f raw_json get ...` 은 결과를 JSON 으로 줍니다(속성은 `properties` 안). ' + WAIT.format(s=8),
     '꺼낸 뒤 다시 넣는 ackmode 를 쓰면 순서와 수가 그대로입니다. 속성이 없는 메시지는 `properties` 에 그 키가 아예 없습니다. `application/json; charset=utf-8` 은 정확히 같은 값이 아닙니다.',
     "rabbitmqadmin get queue=inbox count=20 ackmode=reject_requeue_true\n"
     "rabbitmqadmin -f raw_json get queue=inbox count=20 ackmode=reject_requeue_true > /tmp/inbox.json\n"
     "python3 - <<'EOF'\n"
     "import json\n"
     "ms = json.load(open('/tmp/inbox.json'))\n"
     "open('/tmp/not_json.txt', 'w').write(''.join(m['properties']['message_id'] + '\\n' for m in ms if m['properties'].get('content_type') != 'application/json'))\n"
     "open('/tmp/expiring.txt', 'w').write(''.join(m['properties']['message_id'] + '\\n' for m in ms if 'expiration' in m['properties']))\n"
     "EOF\n"
     "cat /tmp/not_json.txt /tmp/expiring.txt; rabbitmqctl list_queues name messages\n\n"
     "# reject_requeue_true(또는 기본 ack_requeue_true)는 보고 나서 큐에 되돌린다. ack_requeue_false 는 지운다.\n"
     "# 속성은 본문과 따로 오는 머리 정보다. content_type 은 보내는 쪽이 적는 값이라 본문 모양과 다를 수 있다",
     S4,
     [chk('큐의 메시지가 하나도 줄지 않았다', '[ -s /var/tmp/.lab_n ] && [ "$(rabbitmqctl -q --no-table-headers list_queues name messages | awk \'$1 == "inbox" {print $2}\')" = "$(cat /var/tmp/.lab_n)" ]'),
      chk('첫 번째 파일의 목록과 순서가 맞다', '[ -s /var/tmp/.lab_bad ] && [ "$(grep -v "^[[:space:]]*$" /tmp/not_json.txt | tr -d " \\r")" = "$(cat /var/tmp/.lab_bad)" ]'),
      chk('두 번째 파일의 목록과 순서가 맞다', '[ -s /var/tmp/.lab_exp ] && [ "$(grep -v "^[[:space:]]*$" /tmp/expiring.txt | tr -d " \\r")" = "$(cat /var/tmp/.lab_exp)" ]')])

# 5
b.nt('관리 HTTP API 로 큐 상태 읽는 스크립트',
     f'감시 도구가 부를 스크립트 `{R}/qstat.sh` 를 만드세요. `{R}/qstat.sh vhost 큐` 로 부르면 그 큐의 **아직 안 보낸 메시지 수, 보냈지만 처리 확인(ack)을 기다리는 수, 소비자 수**를 '
     '빈칸으로 띄워 한 줄로 찍습니다(예: `12 3 1`).\n\n'
     '- 관리 HTTP API(`http://127.0.0.1:15672/api/queues/vhost/큐`, 계정 guest/guest)를 `curl -s -u guest:guest 주소` 로 읽어 JSON 에서 꺼내세요(`-u` 는 `사용자:비밀번호` 로 로그인). JSON 은 `python3 -c` 로 읽으면 됩니다(jq 는 없습니다).\n'
     '- vhost `shop` 과 기본 vhost `/` 둘 다 되어야 합니다. 예: `qstat.sh shop orders.new`, `qstat.sh / mail.send`.\n\n'
     '지금 노드에는 vhost `/` 와 `shop` 에 같은 이름의 큐 `mail.send` 가 있습니다. 채점은 두 vhost 의 큐로 스크립트를 부르고, 메시지를 더 넣은 뒤에도 다시 불러 봅니다. '
     '채점은 `sh qstat.sh vhost 큐` 처럼 sh 로 돌립니다(bash 전용 문법은 피하세요). 관리 API 의 수는 1~2초 늦게 바뀝니다. ' + WAIT.format(s=10),
     'API 주소에서 vhost 이름은 URL 인코딩합니다. `/` 를 그대로 넣으면 주소의 경로 구분자가 되어 다른 주소가 됩니다. 큐 JSON 의 `messages_ready`, `messages_unacknowledged`, `consumers` 를 보세요.',
     f"curl -s -u guest:guest http://127.0.0.1:15672/api/queues/shop/orders.new | head -c 400; echo\n"
     f"cat > {R}/qstat.sh <<'EOF'\n"
     "#!/bin/sh\n"
     "# 사용: qstat.sh vhost 큐  ->  ready unacked consumers\n"
     "v=$(python3 -c 'import sys, urllib.parse; print(urllib.parse.quote(sys.argv[1], safe=\"\"))' \"$1\")\n"
     "q=$(python3 -c 'import sys, urllib.parse; print(urllib.parse.quote(sys.argv[1], safe=\"\"))' \"$2\")\n"
     "curl -sf -u guest:guest \"http://127.0.0.1:15672/api/queues/$v/$q\" |\n"
     "  python3 -c 'import json, sys; d = json.load(sys.stdin); print(d.get(\"messages_ready\", 0), d.get(\"messages_unacknowledged\", 0), d.get(\"consumers\", 0))'\n"
     "EOF\n"
     f"chmod +x {R}/qstat.sh\n{R}/qstat.sh / mail.send; {R}/qstat.sh shop orders.new; {R}/qstat.sh shop mail.send\n\n"
     "# 기본 vhost 이름은 '/' 라 주소에는 %2F 로 넣는다(그냥 넣으면 /api/queues//mail.send 가 되어 404).\n"
     "# messages 는 ready + unacknowledged 의 합이다. 관리 API 의 수는 통계 주기만큼 늦게 바뀐다",
     S5,
     [chk('두 vhost 의 큐 상태를 바르게 찍는다',
          py('import subprocess\n'
             'def run(v, n): return subprocess.run(["sh", "/srv/mq/qstat.sh", v, n], capture_output=True, text=True, timeout=5).stdout.split()\n'
             'def real(v, n):\n'
             '    x = api("queues/" + urllib.parse.quote(v, safe="") + "/" + n)\n'
             '    return [str(x["messages_ready"]), str(x["messages_unacknowledged"]), str(x["consumers"])]\n'
             'ok = all(run(v, n) == real(v, n) for v, n in [("/", "mail.send"), ("shop", "orders.new"), ("shop", "mail.send")])\n'
             'sys.exit(0 if ok else 1)')),
      chk('메시지가 늘면 새 값을 찍는다',
          py('import subprocess\n'
             'def run(v, n): return subprocess.run(["sh", "/srv/mq/qstat.sh", v, n], capture_output=True, text=True, timeout=5).stdout.split()\n'
             'before = int([r for r in ctl("list_queues", "name", "messages_ready") if r[0] == "mail.send"][0][1])\n'
             'k = 2 + time.time_ns() % 4\n'
             'for i in range(k): pub("amq.default", "mail.send", tag())\n'
             'for i in range(40):\n'
             '    x = q("mail.send")\n'
             '    if x.get("messages_ready") == before + k: break\n'
             '    time.sleep(0.2)\n'
             'out = run("/", "mail.send")\n'
             'take("mail.send", k)\n'
             'sys.exit(0 if out == [str(before + k), "0", "0"] else 1)'))])

# 6
b.nt('한 vhost 의 정의를 새 vhost 로 옮기기',
     '결제 앱은 옛 vhost `legacy` 에서 돌고 있습니다. 결제 앱을 새 vhost `pay` 로 옮기려 합니다. 앱이 새 vhost 에서 바로 돌 수 있게 준비하세요.\n\n'
     '1. vhost `pay` 를 만드세요.\n'
     '2. `legacy` 의 exchange·큐·바인딩·정책을 `pay` 에 **똑같이**(이름·종류·큐 인자·바인딩 키·정책 값까지) 만드세요. 메시지는 옮기지 않습니다.\n'
     '3. 앱 사용자 `pay-app`(비밀번호 `pay-pw`)에게 `pay` 에서 `legacy` 와 **같은 권한**을 주세요.\n'
     '4. `legacy` 는 그대로 둡니다(아직 옛 앱이 돕니다).\n\n'
     '바인딩 키·인자·정책 값은 문제마다 다르니 직접 확인하세요. 하나씩 손으로 만들어도 되지만, 관리 API 의 vhost 정의 내보내기·들여오기를 쓰면 빠릅니다: '
     '`rabbitmqadmin -V vhost export 파일`, `rabbitmqadmin -V vhost import 파일`. 권한은 정의 파일에 들어 있지 않습니다(`rabbitmqctl list_permissions -p legacy`). ' + WAIT.format(s=10),
     '`-V` 를 주면 그 vhost 하나의 정의만 내보내고, 들여올 때도 `-V` 로 준 vhost 에 만들어집니다. 새 vhost 에는 아무도 권한이 없습니다.',
     "rabbitmqctl list_permissions -p legacy\n"
     "rabbitmqctl add_vhost pay\n"
     "rabbitmqadmin -V legacy export /tmp/legacy.json\n"
     "rabbitmqadmin -V pay import /tmp/legacy.json\n"
     "set -- $(rabbitmqctl -q --no-table-headers list_permissions -p legacy | awk '$1 == \"pay-app\" {print $2, $3, $4}')\n"
     "rabbitmqctl set_permissions -p pay pay-app \"$1\" \"$2\" \"$3\"\n"
     "rabbitmqadmin -V pay list bindings source destination routing_key; rabbitmqctl list_permissions -p pay\n\n"
     "# vhost 하나의 정의(-V)에는 exchange·큐·바인딩·정책·파라미터만 있고 사용자·권한·메시지는 없다. 권한은 따로 준다.\n"
     "# 전체 정의(-V 없이)를 들여오면 원래 vhost 이름 그대로 만들어지므로 새 vhost 로 옮겨지지 않는다",
     S6,
     [chk('pay 의 exchange·큐·바인딩·정책이 legacy 와 같다',
          py(NORM + 'sys.exit(0 if norm(api("definitions/pay")) == norm(saved) else 1)')),
      chk('legacy 는 그대로다', py(NORM + 'sys.exit(0 if norm(api("definitions/legacy")) == norm(saved) else 1)')),
      chk('pay-app 이 pay 에서 legacy 와 같은 권한으로 일할 수 있다',
          py(PK +
             'p = json.load(open("/var/tmp/.lab_perm"))\n'
             'try: x = api("permissions/pay/pay-app")\n'
             'except Exception: sys.exit(1)\n'
             'if [x.get(k) for k in ["configure", "write", "read"]] != [p[k] for k in ["configure", "write", "read"]]: sys.exit(1)\n'
             'sys.exit(0 if tryit("pay-app", "pay-pw", "pay", lambda ch: ch.queue_declare("pay.requests", passive=True)) else 1)'))])

b.choice('vhost 가 다른 같은 이름의 큐',
         'vhost `shop` 과 `billing` 에 각각 이름이 `orders` 인 큐가 있고, 두 vhost 모두에 기본 exchange 와 `amq.topic` 이 있습니다. '
         '`shop` 에 붙은 앱이 `amq.topic` 으로 라우팅 키 `orders` 를 달아 보내고, `billing` 의 `orders` 큐는 `billing` 의 `amq.topic` 에 키 `orders` 로 바인딩돼 있습니다. 이 메시지는?',
         'vhost 는 exchange·큐·바인딩의 이름 공간을 통째로 나눕니다.',
         ['`billing` 큐에는 가지 않는다. 바인딩은 같은 vhost 의 exchange·큐 사이에만 있다',
          '`billing` 의 큐에도 간다. 이름이 같은 exchange 는 노드 안에서 하나로 합쳐진다',
          '`billing` 의 큐에도 간다. 기본으로 깔린 amq.* exchange 는 vhost 를 넘어 공유된다',
          '앱 사용자에게 `billing` 권한이 있을 때만 `billing` 의 큐로도 복사되어 들어간다'], 0,
         'vhost 마다 exchange·큐·바인딩이 따로 있고, `amq.topic` 같은 기본 exchange 도 vhost 마다 따로 만들어집니다. 그래서 `shop` 의 `amq.topic` 으로 보낸 메시지는 `shop` 안의 바인딩만 따라가고, '
         '`billing` 의 큐에는 닿지 않습니다. 사용자의 권한은 어느 vhost 에 붙을 수 있는지를 정할 뿐 메시지를 vhost 사이로 옮기지 않습니다. vhost 사이로 옮기려면 shovel 같은 별도 도구가 필요합니다.')

b.fill('보내기만 하는 앱의 권한',
       '주문 API 사용자 `order-api` 는 vhost `shop` 에서 이미 있는 exchange `events` 로 **보내기만** 합니다. 큐를 만들거나 메시지를 받지는 않습니다. 필요한 만큼만 권한을 주려면 빈칸에 무엇을 넣을까요?',
       'set_permissions 의 세 정규식 칸이 각각 어떤 동작을 허락하는지 떠올려 보세요. 빈 문자열은 아무 이름에도 맞지 않습니다.',
       "rabbitmqctl set_permissions -p shop order-api '' {0} ''",
       ["'^events$'", "'.*'", "'^events'", "'^amq\\.default$'"], [0],
       '세 칸은 configure, write, read 순서입니다. 보내기(basic.publish)는 exchange 이름에 write 권한을 보므로 가운데 칸에 `^events$` 를 넣습니다. '
       '`.*` 는 모든 exchange 로 보낼 수 있어 너무 넓고, `^events` 는 끝을 막지 않아 `events.audit` 같은 다른 exchange 에도 맞습니다. '
       '`^amq\\.default$` 는 기본 exchange(빈 이름)로 큐에 바로 보내는 권한이라 `events` 로는 보낼 수 없습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    3: EX + '''# 큐는 이미 있는데 코드의 인자가 달라 거부당한다. 지금 큐의 인자를 본다
cat /srv/mq/pay_worker.log
rabbitmqctl list_queues name durable arguments messages

# 코드의 인자를 실제 큐와 똑같이 맞춘다
```edit /srv/mq/pay_worker.py
-ch.queue_declare(QUEUE, durable=True, arguments={"x-message-ttl": 60000})
+ch.queue_declare(QUEUE, durable=True, arguments={"x-dead-letter-exchange": "payments.dlx", "x-max-length": 7000, "x-message-ttl": 86400000})
```

python3 /srv/mq/pay_worker.py; rabbitmqctl list_queues name messages

# 이미 있는 큐를 다시 선언할 때는 durable·인자가 모두 같아야 한다. 하나라도 다르면 406 PRECONDITION_FAILED 로 채널이 닫힌다.
# 큐 인자는 만든 뒤 바꿀 수 없다. 바꿀 값이 자주 바뀌면 큐 인자 대신 정책(policy)으로 거는 편이 운영하기 쉽다''',
    4: EX + '''# reject_requeue_true 는 보고 나서 큐에 되돌린다. 메시지마다 줄을 바꿔 properties 부터 본다
rabbitmqadmin -f raw_json get queue=inbox count=20 ackmode=reject_requeue_true | sed 's/},{/},\\n{/g' | grep -o '"properties".*'

# content_type 이 없거나 application/json 과 조금이라도 다른 것
cat > /tmp/not_json.txt <<'EOF'
m-7327
m-1712
m-6457
m-8860
m-1689
EOF

# expiration 이 있는 것
cat > /tmp/expiring.txt <<'EOF'
m-6143
m-1712
m-6457
m-9601
EOF

# reject_requeue_true(또는 기본 ack_requeue_true)는 보고 나서 큐에 되돌린다. ack_requeue_false 는 지운다.
# 속성은 본문과 따로 오는 머리 정보다. content_type 은 보내는 쪽이 적는 값이라 본문 모양과 다를 수 있다''',
    6: EX + '''rabbitmqctl list_permissions -p legacy

# legacy 의 정의를 내보내 pay 에 들여온다
rabbitmqctl add_vhost pay
rabbitmqadmin -V legacy export /tmp/legacy.json
rabbitmqadmin -V pay import /tmp/legacy.json

# 권한은 따로 준다. legacy 에서 본 configure·write·read 를 그대로 적는다
rabbitmqctl set_permissions -p pay pay-app '^pay[.-]' '^pay[.-]' '^pay[.-]'
rabbitmqadmin -V pay list bindings source destination routing_key; rabbitmqctl list_permissions -p pay

# vhost 하나의 정의(-V)에는 exchange·큐·바인딩·정책·파라미터만 있고 사용자·권한·메시지는 없다. 권한은 따로 준다.
# 전체 정의(-V 없이)를 들여오면 원래 vhost 이름 그대로 만들어지므로 새 vhost 로 옮겨지지 않는다'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    5: dict(file='/srv/mq/qstat.sh', runs=['curl -s -u guest:guest http://127.0.0.1:15672/api/queues/shop/orders.new | python3 -m json.tool | grep -E \'"(messages_ready|messages_unacknowledged|consumers)"\'', 'sh /srv/mq/qstat.sh / mail.send; sh /srv/mq/qstat.sh shop orders.new; sh /srv/mq/qstat.sh shop mail.send'], desc=[('감시 도구가 부를 스크립트 `/srv/mq/qstat.sh` 를 만드세요.', '감시 도구가 부를 스크립트 `/srv/mq/qstat.sh` 가 쓰다 만 채로 있습니다. TODO 두 곳을 채우세요.')], code=r'''
#!/bin/sh
# 사용: qstat.sh vhost 큐  ->  아직 안 보낸 수, 처리 확인을 기다리는 수, 소비자 수
vhost=$1; queue=$2
#[ vhost 가 / 이면 %2F 로 바꾼다(주소에서 / 는 칸을 나누는 글자라 그대로 넣을 수 없다)
#> 기본 vhost 의 이름은 / 하나다. 주소에는 %2F 로 적는다
if [ "$vhost" = / ]; then vhost=%2F; fi
#]

curl -s -u guest:guest "http://127.0.0.1:15672/api/queues/$vhost/$queue" | python3 -c '
import json, sys
q = json.load(sys.stdin)
#[ q 에서 messages_ready, messages_unacknowledged, consumers 를 꺼내 빈칸으로 띄워 한 줄로 찍는다
#> 어떤 이름이 있는지는 curl 결과를 그대로 찍어 보면 보인다
print(q["messages_ready"], q["messages_unacknowledged"], q["consumers"])
#]
'
'''),
})

if __name__ == '__main__':
    preview(b)
