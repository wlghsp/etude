import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1470: 메시지 큐 단원 149(RabbitMQ 와 Redis 큐 운영) 실습 — 진짜 RabbitMQ 시범 세트. 단원 149, 세트 1205 뒤에 둔다.
# 근거: 2026-12-17 Jiho 가 진짜 RabbitMQ 실습 환경을 허락(docs/specs/spec_rabbitmq_sandbox.md). RabbitMQ 실습(1012·1205·1201·1368)은 모두 출력 파일 읽기라
#   "실제 출력과 다를 수 있다" 는 지적이 Kafka 와 같이 반복될 수 있다. 이 세트는 진짜 브로커에서 만들고 고치고 결과를 확인한다.
# 샌드박스 linux-rabbitmq: Ubuntu 22.04 apt 의 RabbitMQ 3.9.27(단일 노드 rabbit@localhost, 관리 플러그인). 문제마다 setup 이 rabbitmq-lab-start 로
#   노드를 새로 띄우고(약 5초) 큐·exchange 를 만든 뒤, 필요하면 파이썬(pika) 생산자·소비자를 띄운다. 학습자는 rabbitmqctl·rabbitmqadmin·curl(HTTP API) 로 푼다.
#   채점은 관리 HTTP API(127.0.0.1:15672, guest)를 파이썬 표준 라이브러리로 읽고, 정해진 탐침 메시지를 실제로 보내 어디로 가는지 본다.
# 이 이미지에서 확인한 것(3.9.27): 이미 있는 exchange 를 다른 인자로 다시 선언하면 "inequivalent arg ... for exchange" 로 거부된다(그래서 AE 는 정책으로 붙인다).
#   HTTP API 로 보낸 메시지가 AE 로 가면 응답은 {"routed":true}. rabbitmqadmin get 의 기본 ackmode 는 ack_requeue_true(다시 넣음).
#   큐 종류(x-queue-type)는 바꿀 수 없고 지우면 그 큐의 바인딩도 함께 사라진다. 단일 노드의 쿼럼 큐는 복제본이 하나다.
#   x-single-active-consumer 큐에서는 소비자 하나만 activity_status=single_active, 나머지는 waiting 이다.
# 비교한 세트: 66(퀴즈: 구조·ack·prefetch·durable·DLX), 1012(출력 파일: 소비자 없는 큐·unacked·topic 패턴·재시작하면 사라질 큐·DLX 넣기·prefetch 빈칸),
#   1205(출력 파일: prefetch 상한 계산·정책 우선순위·길이 상한·TTL 맨 앞·shovel·권한·federation·reject-publish), 1368(손으로 라우팅 따라가기·mandatory),
#   1201(장애 출력 읽기), 1040·1053·1208·1465(Redis 큐). 겹치지 않게 진짜 브로커라서 의미 있는 각도만 골랐다:
#   1 이미 쓰는 exchange 에 정책으로 대체 exchange(AE) 붙이기(재선언 거부), 2 prefetch 0 인 작업자에게 일이 몰리는 것을 보고 고르게 나누기(1012:7 은 빈칸, 1205:1 은 계산),
#   3 TTL+DLX 로 5초 뒤 다시 보내는 재시도 큐 만들기(1012:5 는 DLX 넣기만), 4 classic 큐를 quorum 으로 바꾸기(PRECONDITION_FAILED, 바인딩이 함께 사라짐),
#   5 single active consumer 로 대기 소비자 두기. 객관식은 단일 노드 쿼럼 큐의 한계, 빈칸은 HTTP API 의 기본 exchange 이름.
# 학습자는 root, 채점은 dash. 기대값은 /var/tmp/.lab_* (위협 모델 안).

R = '/srv/mq'
WAIT = '노드는 이 컨테이너의 `rabbit@localhost` 하나입니다(AMQP `127.0.0.1:5672`, 관리 HTTP API `http://127.0.0.1:15672`, 계정 guest/guest). 문제를 열 때 진짜 RabbitMQ 를 새로 띄우느라 터미널이 열리기까지 {s}초쯤 걸리고, `rabbitmqctl` 은 한 번에 0.5~1초 걸립니다.'
TOOLS = ('쓰는 도구: `rabbitmqctl list_queues name messages` 같은 조회, `rabbitmqadmin declare queue name=이름 durable=true`·`rabbitmqadmin list bindings` 같은 만들기·조회, '
         '`curl -u guest:guest http://127.0.0.1:15672/api/...` (HTTP API). `rabbitmqadmin help subcommands` 로 쓸 수 있는 명령을 볼 수 있습니다.')


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


# 공통: 앞 문제의 파이썬 클라이언트를 끄고, 노드를 새로 띄운다(데이터·정책·사용자는 rabbitmq-lab-start 가 지운다).
# 클라이언트는 'python3 /srv/mq/...' 로만 띄우므로 시작을 고정한 pkill 은 setup 셸(bash /var/tmp/.s.sh)을 건드리지 않는다
COMMON = r'''set -e
umask 022
cd /
pkill -f '^python3 /srv/mq/' 2>/dev/null || true
rm -rf /srv/mq /tmp/*.txt /tmp/*.json /var/tmp/.lab_*; mkdir -p /srv/mq
rabbitmq-lab-start >/dev/null
# qv 큐 칸: 관리 HTTP API 로 큐의 값 하나를 읽는다(rabbitmqctl 은 한 번에 0.5~1초라 기다리는 반복에 쓰지 않는다)
qv() { curl -s -u guest:guest "http://127.0.0.1:15672/api/queues/%2F/$1" | python3 -c 'import json,sys; print(json.load(sys.stdin).get(sys.argv[1], ""))' "$2"; }
conn() { curl -s -u guest:guest http://127.0.0.1:15672/api/connections | grep -q "\"connection_name\":\"$1\""; }
'''


def setup(body, files=(), start=()):
    # start: rabbitmq-lab-start 에 넘길 rabbitmq.conf 줄(작은따옴표 없이)
    common = COMMON.replace('rabbitmq-lab-start >/dev/null', 'rabbitmq-lab-start' + ''.join(f" '{x}'" for x in start) + ' >/dev/null', 1)
    script = common + ''.join(put(p, t) + '\n' for p, t in files) + body
    return put('/var/tmp/.s.sh', script) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


# 체크용 파이썬: 관리 HTTP API 를 표준 라이브러리로 부른다. 본문에는 작은따옴표를 쓰지 않는다(sh -c '...' 로 감싼다)
PYPRE = '''import json,sys,time,urllib.request,urllib.parse
def api(p, data=None, method=None):
    r = urllib.request.Request("http://127.0.0.1:15672/api/" + p, data=None if data is None else json.dumps(data).encode(), method=method,
        headers={"Authorization": "Basic Z3Vlc3Q6Z3Vlc3Q=", "content-type": "application/json"})
    return json.load(urllib.request.urlopen(r, timeout=5))
def q(name):
    try: return api("queues/%2F/" + urllib.parse.quote(name, safe=""))
    except Exception: return None
def pub(ex, key, body, props=None):
    return api("exchanges/%2F/" + urllib.parse.quote(ex, safe="") + "/publish", {"properties": props or {}, "routing_key": key, "payload": body, "payload_encoding": "string"})["routed"]
def take(name, n=100000):
    return api("queues/%2F/" + urllib.parse.quote(name, safe="") + "/get", {"count": n, "ackmode": "ack_requeue_false", "encoding": "auto"})
def peek(name, n=100000):
    return api("queues/%2F/" + urllib.parse.quote(name, safe="") + "/get", {"count": n, "ackmode": "reject_requeue_true", "encoding": "auto"})
# 연결·소비자·메시지 수는 rabbitmqctl 로 읽는다(관리 API 의 통계는 새 연결·소비자를 몇 초 늦게 보여 준다)
def ctl(*a):
    import subprocess
    out = subprocess.run(["rabbitmqctl", "-q", "--no-table-headers"] + list(a), capture_output=True, text=True, timeout=10).stdout
    return [l.split("\t") for l in out.splitlines() if l.strip()]
def consumers(name):
    return [dict(ack_required=r[1] == "true", prefetch_count=int(r[2]), activity_status=r[3]) for r in ctl("list_consumers", "queue_name", "ack_required", "prefetch_count", "activity_status") if r[0] == name]
def conns():
    Q = chr(34); k = Q + "connection_name" + Q + "," + Q
    return [dict(name=r[0], user=r[1], state=r[2], cname=r[3].split(k)[1].split(Q)[0] if k in r[3] else "") for r in ctl("list_connections", "name", "user", "state", "client_properties")]
def qmsgs(name):
    r = [x for x in ctl("list_queues", "name", "messages") if x[0] == name]
    return int(r[0][1]) if r else -1
def tag(): return "probe-%d" % time.time_ns()
'''


def py(body):
    code = PYPRE + body
    assert "'" not in code, '체크 파이썬에 작은따옴표가 있다'
    return "python3 -c '" + code + "'"


# 1: 생산자가 쓰고 있는 topic exchange. 바인딩이 없는 키(refund.*, coupon.*)는 버려진다
PRODUCER = '''import pika, random
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", client_properties={"connection_name": "shop-api"}))
ch = c.channel()
keys = ["order.created.kr", "order.paid.us", "refund.requested.kr", "coupon.used.jp"]
i = 0
while True:
    i += 1
    ch.basic_publish("shop.events", random.choice(keys), ("event-%d" % i).encode())
    c.sleep(1)
'''
S1 = setup(r'''rabbitmqadmin declare exchange name=shop.events type=topic durable=true >/dev/null
rabbitmqadmin declare queue name=order.all durable=true >/dev/null
rabbitmqadmin declare queue name=order.kr durable=true >/dev/null
rabbitmqadmin declare binding source=shop.events destination=order.all routing_key='order.#' >/dev/null
rabbitmqadmin declare binding source=shop.events destination=order.kr routing_key='order.*.kr' >/dev/null
setsid nohup python3 /srv/mq/producer.py > /srv/mq/producer.log 2>&1 < /dev/null &
for i in $(seq 1 50); do conn shop-api && break; sleep 0.2; done
conn shop-api
''', [('/srv/mq/producer.py', PRODUCER)])

# 2: 작업 큐 jobs 와 작업자 둘. 설정 prefetch=0(제한 없음)이라 먼저 붙은 A 가 일을 모두 들고 간다
WORKER = '''import pika, sys, time
name = sys.argv[1]
conf = dict(l.strip().split("=", 1) for l in open("/srv/mq/worker.conf") if "=" in l and not l.lstrip().startswith("#"))
prefetch = int(conf.get("prefetch", "0"))
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", client_properties={"connection_name": "worker-" + name}))
ch = c.channel()
ch.basic_qos(prefetch_count=prefetch)
log = open("/srv/mq/worker-%s.log" % name, "a", buffering=1)
log.write("start prefetch=%d\\n" % prefetch)
def on(ch, m, p, body):
    time.sleep(3)  # 작업 한 건에 3초
    log.write("done %s\\n" % body.decode())
    ch.basic_ack(m.delivery_tag)
ch.basic_consume("jobs", on)
ch.start_consuming()
'''
WORKERS_SH = '''#!/bin/bash
# 작업자 A·B 를 (다시) 띄운다. 둘 다 /srv/mq/worker.conf 를 읽는다. 사용: /srv/mq/workers.sh
cd /srv/mq
for n in A B; do
  if [ -f worker-$n.pid ]; then kill "$(cat worker-$n.pid)" 2>/dev/null || true; fi
done
sleep 1
for n in A B; do
  setsid nohup python3 /srv/mq/worker.py $n >> /srv/mq/worker-$n.out 2>&1 < /dev/null &
  echo $! > worker-$n.pid
done
echo "workers A, B started"
'''
WORKER_CONF = '''# 작업자 설정 (작업자 A·B 가 시작할 때 읽는다)
# prefetch: 처리 확인(ack) 없이 한 번에 받아 들고 있을 메시지 수. 0 은 제한 없음
prefetch=0
'''
S2 = setup(r'''chmod 755 /srv/mq/workers.sh
rabbitmqadmin declare queue name=jobs durable=true >/dev/null
for i in $(seq 1 40); do echo "job-$i"; done > /var/tmp/.lab_jobs
python3 - <<'EOF'
import pika
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1")); ch = c.channel()
for l in open("/var/tmp/.lab_jobs"): ch.basic_publish("", "jobs", l.strip().encode(), pika.BasicProperties(delivery_mode=2))
c.close()
EOF
cd /srv/mq
setsid nohup python3 /srv/mq/worker.py A >> /srv/mq/worker-A.out 2>&1 < /dev/null & echo $! > worker-A.pid
# A 가 40건을 모두 받아 갈 때까지 기다린 뒤 B 를 띄운다
for i in $(seq 1 50); do [ "$(qv jobs messages_ready)" = 0 ] && [ "$(qv jobs messages_unacknowledged)" -ge 30 ] 2>/dev/null && break; sleep 0.2; done
setsid nohup python3 /srv/mq/worker.py B >> /srv/mq/worker-B.out 2>&1 < /dev/null & echo $! > worker-B.pid
for i in $(seq 1 50); do [ "$(qv jobs consumers)" = 2 ] && break; sleep 0.2; done
[ "$(qv jobs consumers)" = 2 ]
cd /
''', [('/srv/mq/worker.py', WORKER), ('/srv/mq/workers.sh', WORKERS_SH), ('/srv/mq/worker.conf', WORKER_CONF)])

# 3: 메일 발송 큐. 실패한 메일을 5초 뒤 다시 보내는 재시도 큐를 만든다
S3 = setup(r'''rabbitmqadmin declare queue name=mail.send durable=true >/dev/null
''')

# 4: classic 큐 payment 를 쿼럼 큐로 선언하는 새 버전 앱이 뜨지 못한다. 바인딩 키는 매번 다르다
APP = '''import pika, sys
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", client_properties={"connection_name": "payment-app"}))
ch = c.channel()
# 새 버전: payment 큐를 쿼럼 큐로 쓴다 (바인딩은 운영팀이 관리하므로 앱은 만들지 않는다)
ch.queue_declare("payment", durable=True, arguments={"x-queue-type": "quorum"})
ch.basic_qos(prefetch_count=10)
print("payment-app started", flush=True)
def on(ch, m, p, body):
    ch.basic_ack(m.delivery_tag)
ch.basic_consume("payment", on)
ch.start_consuming()
'''
APP_SH = '''#!/bin/bash
# 결제 앱을 띄운다. 로그는 /srv/mq/app.log
setsid nohup python3 /srv/mq/app.py >> /srv/mq/app.log 2>&1 < /dev/null &
sleep 2
tail -n 3 /srv/mq/app.log
'''
S4 = setup(r'''chmod 755 /srv/mq/app.sh
rabbitmqadmin declare exchange name=payments type=direct durable=true >/dev/null
rabbitmqadmin declare queue name=payment durable=true >/dev/null
: > /var/tmp/.lab_keys
for k in $(printf 'pay.card\npay.bank\npay.point\npay.coupon\npay.mobile\n' | shuf -n $(( 2 + RANDOM % 2 ))); do
  rabbitmqadmin declare binding source=payments destination=payment routing_key=$k >/dev/null; echo $k >> /var/tmp/.lab_keys
done
rabbitmqadmin declare queue name=payment.audit durable=true >/dev/null
rabbitmqadmin declare binding source=payments destination=payment.audit routing_key=pay.refund >/dev/null
python3 /srv/mq/app.py > /srv/mq/app.log 2>&1 || true
grep -q PRECONDITION_FAILED /srv/mq/app.log
''', [('/srv/mq/app.py', APP), ('/srv/mq/app.sh', APP_SH)])

# 5: 원장(ledger) 소비자 둘이 같은 큐를 나눠 받아 순서가 섞인다
LEDGER = '''import pika, sys
name = sys.argv[1]
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", client_properties={"connection_name": "ledger-" + name}))
ch = c.channel()
ch.basic_qos(prefetch_count=1)
log = open("/srv/mq/ledger-%s.log" % name, "a", buffering=1)
def on(ch, m, p, body):
    log.write("apply %s\\n" % body.decode())
    ch.basic_ack(m.delivery_tag)
ch.basic_consume("ledger", on)  # 큐는 만들지 않고 있는 것을 쓴다(운영팀이 만든다)
ch.start_consuming()
'''
LEDGER_SH = '''#!/bin/bash
# 원장 소비자 A·B 를 끄거나 띄운다. 사용: /srv/mq/ledger.sh stop | start
cd /srv/mq
case "$1" in
  stop)
    for n in A B; do [ -f ledger-$n.pid ] && kill "$(cat ledger-$n.pid)" 2>/dev/null; rm -f ledger-$n.pid; done
    sleep 1; echo "ledger consumers stopped" ;;
  start)
    for n in A B; do
      setsid nohup python3 /srv/mq/ledger.py $n >> /srv/mq/ledger-$n.out 2>&1 < /dev/null &
      echo $! > ledger-$n.pid
    done
    sleep 1; echo "ledger consumers A, B started" ;;
  *) echo "usage: $0 stop|start"; exit 2 ;;
esac
'''
S5 = setup(r'''chmod 755 /srv/mq/ledger.sh
rabbitmqadmin declare queue name=ledger durable=true >/dev/null
/srv/mq/ledger.sh start >/dev/null
for i in $(seq 1 50); do [ "$(qv ledger consumers)" = 2 ] && break; sleep 0.2; done
[ "$(qv ledger consumers)" = 2 ]
''', [('/srv/mq/ledger.py', LEDGER), ('/srv/mq/ledger.sh', LEDGER_SH)])


b = SetBuilder(1470, '진짜 RabbitMQ 로 하는 운영 손연습: 버려지던 메시지 모으기, 한 작업자에게 몰린 일, 5초 뒤 재시도 큐, 쿼럼 큐로 바꾸기, 대기 소비자 두기',
               '실습마다 진짜 RabbitMQ 3.9 노드(단일 노드, 관리 플러그인)를 새로 띄우고 rabbitmqctl·rabbitmqadmin·HTTP API 로 직접 만들고 고칩니다. '
               '앞 세트에서 출력으로 읽어 본 바인딩·prefetch·DLX·쿼럼 큐를 실제 브로커에서 다루며, 출력만 봐서는 모르는 함정(이미 있는 exchange·큐는 인자를 바꿔 다시 선언할 수 없다, '
               '큐를 지우면 바인딩도 사라진다, prefetch 0 은 제한 없음)을 겪어 봅니다. 생산자·소비자는 실습 안에서 파이썬 프로그램으로 실제로 돌아갑니다. '
               '문제를 열 때 노드를 띄우느라 터미널이 열리기까지 10초 안팎 걸립니다.',
               'linux-rabbitmq', '메시지 큐', 149, 125, '🐇',
               [{"title": "RabbitMQ: Alternate Exchanges", "url": "https://www.rabbitmq.com/docs/ae"},
                {"title": "RabbitMQ: Consumer Prefetch", "url": "https://www.rabbitmq.com/docs/consumer-prefetch"},
                {"title": "RabbitMQ: Dead Letter Exchanges / TTL", "url": "https://www.rabbitmq.com/docs/dlx"},
                {"title": "RabbitMQ: Quorum Queues", "url": "https://www.rabbitmq.com/docs/quorum-queues"},
                {"title": "RabbitMQ: Single Active Consumer", "url": "https://www.rabbitmq.com/docs/consumers#single-active-consumer"},
                {"title": "RabbitMQ: Management HTTP API", "url": "https://www.rabbitmq.com/docs/management#http-api"}], 1470)
b.use_case = '실제 RabbitMQ 에서 정책으로 동작을 바꾸고, 일이 한 소비자에게 몰리는 것을 고치고, 재시도 큐와 쿼럼 큐를 만들고, 순서가 중요한 큐에 대기 소비자를 둘 수 있어요.'

# 1
b.nt('버려지던 메시지를 따로 모으기',
     '쇼핑몰 API(연결 이름 `shop-api`)가 topic exchange `shop.events` 로 이벤트를 1초마다 보내고 있습니다. 바인딩은 `order.#`(큐 `order.all`)와 `order.*.kr`(큐 `order.kr`) 뿐이라, '
     '`refund.…`·`coupon.…` 처럼 맞는 바인딩이 없는 키로 온 메시지는 **조용히 버려집니다**.\n\n'
     '버려지던 메시지가 **durable 큐 `shop.unrouted`** 에 모이게 하세요. 조건:\n'
     '- 생산자가 쓰는 `shop.events` 는 지우거나 다시 만들지 않습니다(생산자가 끊깁니다).\n'
     '- `order.…` 메시지는 지금처럼 `order.all`·`order.kr` 로만 가고 `shop.unrouted` 에는 들어가지 않아야 합니다. `shop.events` 의 바인딩은 바꾸지 않습니다.\n\n'
     '어디에도 갈 곳이 없는 메시지를 받아 줄 exchange 를 **대체 exchange(alternate exchange)** 라고 합니다. 선언할 때 인자 `alternate-exchange` 로 주거나, 정책(policy)의 같은 키로 붙입니다. '
     '정책은 `rabbitmqctl set_policy 이름 \'이름 정규식\' \'{"키":"값"}\' --apply-to exchanges` 로 겁니다.\n\n'
     + TOOLS + ' ' + WAIT.format(s=10),
     '`rabbitmqadmin declare exchange name=shop.events type=topic arguments=\'{"alternate-exchange":"..."}\'` 처럼 다시 선언해 보면 어떤 오류가 나는지 확인해 보세요. '
     '대체 exchange 는 보통 fanout 으로 만들고 큐 하나를 묶습니다.',
     "rabbitmqadmin list bindings source destination routing_key\n"
     "rabbitmqadmin declare exchange name=shop.unrouted.x type=fanout durable=true\n"
     "rabbitmqadmin declare queue name=shop.unrouted durable=true\n"
     "rabbitmqadmin declare binding source=shop.unrouted.x destination=shop.unrouted\n"
     "rabbitmqctl set_policy shop-ae '^shop\\.events$' '{\"alternate-exchange\":\"shop.unrouted.x\"}' --apply-to exchanges\n"
     "sleep 3; rabbitmqctl list_queues name messages\n\n"
     "# exchange 의 인자는 만든 뒤 바꿀 수 없어 같은 이름으로 다시 선언하면 inequivalent arg 로 거부된다. 정책은 쓰는 중인 exchange 에도 바로 걸린다.\n"
     "# 대체 exchange 는 맞는 바인딩이 하나도 없을 때만 쓰이므로 order.* 는 그대로 원래 큐로 간다",
     S1,
     [chk('shop.unrouted 가 durable 큐로 있다', py('x = q("shop.unrouted"); sys.exit(0 if x and x["durable"] else 1)')),
      chk('맞는 바인딩이 없는 키의 메시지가 shop.unrouted 에 모인다',
          py('t1, t2 = tag(), tag() + "c"\n'
             'pub("shop.events", "refund.check.kr", t1); pub("shop.events", "coupon.check.jp", t2)\n'
             'got = set()\n'
             'for i in range(20):\n'
             '    got |= {m["payload"] for m in take("shop.unrouted")} if q("shop.unrouted") else set()\n'
             '    if {t1, t2} <= got: sys.exit(0)\n'
             '    time.sleep(0.2)\n'
             'sys.exit(1)')),
      chk('order 메시지는 shop.unrouted 로 가지 않고 shop.events 의 바인딩은 그대로다',
          py('bs = sorted((x["destination"], x["routing_key"]) for x in api("exchanges/%2F/shop.events/bindings/source"))\n'
             'if bs != [("order.all", "order.#"), ("order.kr", "order.*.kr")]: sys.exit(1)\n'
             't = tag(); pub("shop.events", "order.check.kr", t); time.sleep(1.5)\n'
             'ms = take("shop.unrouted") if q("shop.unrouted") else []\n'
             'sys.exit(1 if any(m["payload"] == t or m["routing_key"].startswith("order.") for m in ms) else 0)')),
      chk('생산자가 끊기지 않고 shop.events 는 topic exchange 그대로다',
          'pgrep -f "^python3 /srv/mq/producer.py" > /dev/null && ' + py('e = api("exchanges/%2F/shop.events"); sys.exit(0 if e["type"] == "topic" and e["durable"] else 1)'))])

# 2
b.nt('한 작업자에게 몰린 일 고르게 나누기',
     f'작업 큐 `jobs` 에 3초짜리 작업 40건이 들어 있고 작업자 A·B(연결 이름 `worker-A`·`worker-B`)가 붙어 있습니다. 그런데 B 는 놀고 A 혼자 일합니다. '
     f'작업자 설정은 `{R}/worker.conf` 이고, 두 작업자는 `{R}/workers.sh` 로 다시 띄웁니다(시작할 때 설정을 읽습니다).\n\n'
     '1. 지금 어느 작업자가 처리 확인(ack) 없이 메시지를 몇 개 들고 있는지 확인하세요. `rabbitmqctl list_consumers queue_name channel_pid ack_required prefetch_count` 와 '
     '`rabbitmqctl list_channels name prefetch_count messages_unacknowledged` 가 도움이 됩니다.\n'
     '2. 두 작업자 모두 **한 번에 하나씩만** 받아 가도록 설정을 고치고 다시 띄우세요. 메시지를 잃거나 자동 ack 로 바꾸면 안 됩니다.\n\n' + WAIT.format(s=15),
     'prefetch 0 은 "제한 없음" 이라 먼저 붙은 소비자가 큐의 메시지를 모두 받아 갑니다. 들고 있던 메시지는 작업자가 끊기면 큐로 돌아오니 다시 띄워도 잃지 않습니다.',
     f"rabbitmqctl list_channels name prefetch_count messages_unacknowledged\n"
     f"sed -i 's/^prefetch=.*/prefetch=1/' {R}/worker.conf\n{R}/workers.sh\n"
     "sleep 3; rabbitmqctl list_consumers queue_name ack_required prefetch_count\n"
     "rabbitmqctl list_channels name prefetch_count messages_unacknowledged\n\n"
     "# 브로커는 소비자에게 ack 대기 메시지가 prefetch 개 찰 때까지 계속 보낸다. 0 이면 상한이 없어 먼저 붙은 쪽이 다 가져간다.\n"
     "# 작업이 길고 소비자가 여럿이면 prefetch 를 작게(1~몇 개) 두어야 일이 고르게 나뉜다. 끊긴 소비자의 unacked 는 큐로 돌아온다",
     S2,
     [chk('jobs 의 소비자가 작업자 둘이고 모두 한 번에 하나씩 받는다',
          '[ "$(pgrep -fc "^python3 /srv/mq/worker.py [AB]$")" = 2 ] && ' +
          py('cs = consumers("jobs")\n'
             'sys.exit(0 if len(cs) == 2 and all(c["prefetch_count"] == 1 and c["ack_required"] for c in cs) else 1)')),
      chk('어느 작업자도 ack 대기 메시지를 둘 이상 들고 있지 않다',
          py('chs = [r for r in ctl("list_channels", "consumer_count", "messages_unacknowledged") if int(r[0]) > 0]\n'
             'sys.exit(0 if len(chs) == 2 and all(int(r[1]) <= 1 for r in chs) else 1)')),
      chk('작업을 잃지 않았다(처리했거나 큐에 남아 있다)',
          py('left = qmsgs("jobs")  # 큐를 먼저 센다(작업자는 기록을 남긴 뒤 ack 한다)\n'
             'done = set()\n'
             'import glob\n'
             'for f in glob.glob("/srv/mq/worker-[AB].log"):\n'
             '    done |= {l.split()[1] for l in open(f) if l.startswith("done ")}\n'
             'sys.exit(0 if len(done) + left >= 40 else 1)'))])

# 3
b.nt('5초 뒤 다시 보내는 재시도 큐 만들기',
     '메일 발송 큐 `mail.send` 를 읽는 발송기가 메일 서버 오류로 실패한 메일을 곧바로 다시 넣으면, 서버가 회복할 틈 없이 같은 실패를 반복합니다. '
     '그래서 실패한 메일은 **재시도 큐 `mail.retry`** 에 넣고, 거기서 **5초 기다린 뒤 자동으로 `mail.send` 로 돌아가게** 하려고 합니다. `mail.retry` 에는 소비자를 붙이지 않습니다.\n\n'
     '- durable 큐 `mail.retry` 를 만드세요. 발송기는 기본 exchange(이름 없는 exchange)에 라우팅 키 `mail.retry` 로 넣습니다.\n'
     '- 큐의 메시지 TTL 은 `x-message-ttl`(밀리초), 만료된 메시지를 보낼 곳은 `x-dead-letter-exchange`(빈 문자열이면 기본 exchange)와 `x-dead-letter-routing-key` 입니다. '
     '`rabbitmqadmin declare queue name=… durable=true arguments=\'{"키": 값}\'` 으로 인자를 줍니다.\n\n'
     '확인: `rabbitmqadmin publish routing_key=mail.retry payload=test` 로 넣고 몇 초 간격으로 `rabbitmqctl list_queues name messages` 를 보세요. ' + WAIT.format(s=8),
     '기본 exchange 는 라우팅 키와 이름이 같은 큐로 보냅니다. 만료된 메시지가 원래 키(mail.retry)로 다시 나가면 제자리로 돌아오니 보낼 키를 따로 정해야 합니다. 숫자는 따옴표 없이 씁니다.',
     "rabbitmqadmin declare queue name=mail.retry durable=true arguments='{\"x-message-ttl\": 5000, \"x-dead-letter-exchange\": \"\", \"x-dead-letter-routing-key\": \"mail.send\"}'\n"
     "rabbitmqadmin publish routing_key=mail.retry payload=test\n"
     "rabbitmqctl list_queues name messages; sleep 6; rabbitmqctl list_queues name messages\n\n"
     "# 큐 TTL 이 지나면 메시지가 dead letter 가 되어 DLX 로 나간다. 소비자가 없는 큐에 TTL+DLX 를 두면 '지연 후 다시 보내기' 가 된다.\n"
     "# 같은 큐로 돌아오지 않게 x-dead-letter-routing-key 로 원래 큐 이름을 준다. 큐마다 지연이 하나라서 1초·10초·60초 단계는 큐를 여러 개 둔다",
     S3,
     [chk('mail.retry 가 durable 큐로 있다', py('x = q("mail.retry"); sys.exit(0 if x and x["durable"] else 1)')),
      chk('mail.retry 에 넣은 메시지가 3초 동안은 머물다가 8초 안에 mail.send 로 돌아온다',
          py('t = tag()\n'
             'if not pub("amq.default", "mail.retry", t): sys.exit(1)\n'
             'start = time.time(); time.sleep(3)\n'
             'if any(m["payload"] == t for m in take("mail.send")): sys.exit(1)\n'
             'while time.time() - start < 8.5:\n'
             '    if any(m["payload"] == t for m in take("mail.send")): sys.exit(0)\n'
             '    time.sleep(0.3)\n'
             'sys.exit(1)'))])

# 4
b.nt('classic 큐를 쿼럼 큐로 바꾸기',
     f'결제 앱 새 버전은 큐 `payment` 를 **쿼럼 큐**(`x-queue-type: quorum`)로 선언합니다. 그런데 지금 `payment` 는 예전에 만든 classic 큐라 앱이 뜨자마자 끝납니다(`{R}/app.log`). '
     '배포 전에 생산자를 멈춰 두어서 `payment` 는 비어 있습니다.\n\n'
     '1. `payment` 를 durable 쿼럼 큐로 바꾸세요. exchange `payments` 에서 `payment` 로 오던 바인딩(라우팅 키)은 **지금과 똑같이** 남아 있어야 합니다. 바인딩은 운영팀이 관리해서 앱은 만들지 않습니다.\n'
     f'2. `{R}/app.sh` 로 앱을 띄워 `payment` 를 읽고 있게 하세요.\n\n'
     '다른 큐(`payment.audit`)와 그 바인딩은 건드리지 않습니다. 쿼럼 큐는 `rabbitmqadmin declare queue name=… durable=true arguments=\'{"x-queue-type":"quorum"}\'` 로 만듭니다. ' + WAIT.format(s=10),
     '큐 종류는 만든 뒤 바꿀 수 없어 지우고 다시 만들어야 합니다. 큐를 지우면 그 큐로 오던 바인딩도 함께 사라지니, 지우기 전에 `rabbitmqadmin list bindings source destination routing_key` 로 적어 두세요.',
     f"cat {R}/app.log\n"
     "rabbitmqadmin list bindings source destination routing_key | grep ' payment ' | tee /tmp/bindings.txt\n"
     "rabbitmqadmin delete queue name=payment\n"
     "rabbitmqadmin declare queue name=payment durable=true arguments='{\"x-queue-type\":\"quorum\"}'\n"
     "for k in $(awk '$4 == \"payment\" {print $6}' /tmp/bindings.txt); do rabbitmqadmin declare binding source=payments destination=payment routing_key=$k; done\n"
     f"{R}/app.sh\nrabbitmqctl list_queues name type durable consumers\n\n"
     "# 큐의 인자(x-queue-type 등)는 바꿀 수 없어 다른 값으로 다시 선언하면 PRECONDITION_FAILED(inequivalent arg) 로 채널이 닫힌다.\n"
     "# 지우고 다시 만들면 바인딩이 함께 사라진다. 메시지가 남아 있다면 새 이름 큐로 옮긴(shovel) 뒤 바꾼다",
     S4,
     [chk('payment 가 durable 쿼럼 큐다', py('x = q("payment"); sys.exit(0 if x and x["durable"] and x.get("type") == "quorum" else 1)')),
      chk('payments 에서 payment 로 오는 바인딩 키가 전과 같다',
          'sort /var/tmp/.lab_keys > /var/tmp/.lab_k1 && [ -s /var/tmp/.lab_k1 ] && ' +
          py('print("\\n".join(sorted(x["routing_key"] for x in api("exchanges/%2F/payments/bindings/source") if x["destination"] == "payment")))') +
          ' > /var/tmp/.lab_k2 && cmp -s /var/tmp/.lab_k1 /var/tmp/.lab_k2'),
      chk('payment.audit 와 그 바인딩은 그대로다',
          py('x = q("payment.audit"); bs = [(b["destination"], b["routing_key"]) for b in api("exchanges/%2F/payments/bindings/source") if b["destination"] == "payment.audit"]\n'
             'sys.exit(0 if x and x.get("type") == "classic" and bs == [("payment.audit", "pay.refund")] else 1)')),
      chk('앱이 떠서 payment 를 읽고 있다',
          'pgrep -f "^python3 /srv/mq/app.py" > /dev/null && ' + py('for i in range(15):\n    if len(consumers("payment")) == 1: sys.exit(0)\n    time.sleep(0.3)\nsys.exit(1)'))])

# 5
b.nt('순서를 지키며 대기 소비자 두기',
     f'원장 소비자 A·B(연결 이름 `ledger-A`·`ledger-B`)가 큐 `ledger` 를 함께 읽습니다. 장애에 대비해 둘을 띄웠는데, 둘이 메시지를 번갈아 나눠 받으니 같은 계좌의 입출금 순서가 섞입니다. '
     '**한 번에 하나만 받고, 다른 하나는 대기하다가 받던 쪽이 끊기면 이어받게** 하려고 합니다.\n\n'
     f'- 큐 `ledger` 를 single active consumer(인자 `x-single-active-consumer`)가 켜진 durable 큐로 만드세요. `ledger` 는 지금 비어 있습니다.\n'
     f'- 소비자는 `{R}/ledger.sh stop` 으로 끄고 `{R}/ledger.sh start` 로 띄웁니다. 소비자 코드는 큐를 만들지 않고 있는 큐를 씁니다. 마지막에 A·B 가 모두 떠 있어야 합니다.\n\n'
     '확인: `rabbitmqctl list_consumers queue_name channel_pid active activity_status` 의 active 칸. ' + WAIT.format(s=10),
     '큐 인자는 만든 뒤 바꿀 수 없어서 소비자를 끄고, 큐를 지운 뒤 인자를 넣어 다시 만들고, 소비자를 띄우는 순서입니다. `true` 는 따옴표 없이 씁니다.',
     f"rabbitmqctl list_consumers queue_name active activity_status\n{R}/ledger.sh stop\n"
     "rabbitmqadmin delete queue name=ledger\n"
     "rabbitmqadmin declare queue name=ledger durable=true arguments='{\"x-single-active-consumer\": true}'\n"
     f"{R}/ledger.sh start\nsleep 2; rabbitmqctl list_consumers queue_name active activity_status\n\n"
     "# single active consumer 큐는 소비자가 여럿 붙어도 하나(single_active)에게만 보내고 나머지는 waiting 으로 둔다. 받던 쪽이 끊기면 다음 소비자가 이어받는다.\n"
     "# 인자를 바꿀 수 없는 것은 쿼럼 큐와 같다. prefetch 와 달리 소비자 수를 늘려도 처리량은 늘지 않는다",
     S5,
     [chk('ledger 가 single active consumer 가 켜진 durable 큐다',
          py('x = q("ledger"); sys.exit(0 if x and x["durable"] and x["arguments"].get("x-single-active-consumer") is True else 1)')),
      chk('소비자 A·B 가 모두 붙어 있고 하나만 받고 하나는 대기한다',
          '[ "$(pgrep -fc "^python3 /srv/mq/ledger.py [AB]$")" = 2 ] && ' +
          py('cs = consumers("ledger")\n'
             'st = sorted(c.get("activity_status", "") for c in cs)\n'
             'sys.exit(0 if st == ["single_active", "waiting"] else 1)'))])

b.choice('노드 한 대에 만든 쿼럼 큐',
         '이 실습 노드처럼 RabbitMQ 노드가 **한 대뿐인** 환경에서 쿼럼 큐를 만들었습니다. 이 큐에 대해 맞는 설명은?',
         '쿼럼 큐의 복제본은 노드마다 하나씩 놓입니다.',
         ['멤버가 이 노드 하나뿐이라 읽고 쓰기는 되지만, 이 노드가 죽으면 큐도 함께 멈춘다',
          '과반을 만들 수 없어 선언은 되지만 발행이 PRECONDITION_FAILED 로 거부된다',
          '같은 노드 안에 복제본 셋을 따로 두어, 디스크 하나가 고장 나도 메시지를 지킨다',
          '노드가 셋이 될 때까지 classic 큐로 돌다가, 노드를 더하면 복제본이 저절로 는다'], 0,
         '쿼럼 큐의 복제본(멤버)은 노드마다 하나라서 노드가 한 대면 멤버도 하나입니다. 하나뿐인 멤버가 곧 과반이라 쓰고 읽을 수 있지만, 그 노드가 죽으면 큐도 멈춥니다. '
         '같은 노드에 복제본을 여러 개 두지 않고, 노드를 나중에 더해도 멤버가 저절로 늘지 않습니다(`rabbitmq-queues add_member` 나 `grow` 로 늘립니다). '
         '쿼럼 큐로 바꾸는 것만으로 내구성이 생기지 않는다는 점을 기억하세요.')

b.fill('HTTP API 로 기본 exchange 에 보내기',
       '관리 HTTP API 로 큐 `mail.send` 에 시험 메시지를 하나 넣으려고 합니다. 이름 없는 기본 exchange 로 보내야 큐 이름이 라우팅 키가 됩니다. 빈칸을 고르세요.',
       'HTTP 주소에는 빈 이름을 넣을 수 없어서, 관리 플러그인은 기본 exchange 를 다른 이름으로 부릅니다.',
       "curl -u guest:guest -H 'content-type: application/json' -X POST http://127.0.0.1:15672/api/exchanges/%2F/{0}/publish -d '{\"properties\":{},\"routing_key\":\"mail.send\",\"payload\":\"test\",\"payload_encoding\":\"string\"}'",
       ['amq.default', 'amq.direct', 'default', '%2F'], [0],
       '관리 HTTP API 와 화면은 기본 exchange 를 `amq.default` 로 부릅니다(AMQP 로는 빈 문자열). 응답 `{"routed":true}` 면 큐에 들어간 것입니다. '
       '`amq.direct` 는 따로 있는 direct exchange 라 큐를 바인딩해야 받고, `default` 라는 exchange 는 없으며, `%2F` 는 주소 앞쪽에 이미 있는 vhost `/` 입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: '''rabbitmqctl list_channels name prefetch_count messages_unacknowledged

# 한 번에 하나만 받아 처리하게 한다
```edit /srv/mq/worker.conf
 # prefetch: 처리 확인(ack) 없이 한 번에 받아 들고 있을 메시지 수. 0 은 제한 없음
-prefetch=0
+prefetch=1
```

/srv/mq/workers.sh
sleep 3; rabbitmqctl list_consumers queue_name ack_required prefetch_count
rabbitmqctl list_channels name prefetch_count messages_unacknowledged

# 브로커는 소비자에게 ack 대기 메시지가 prefetch 개 찰 때까지 계속 보낸다. 0 이면 상한이 없어 먼저 붙은 쪽이 다 가져간다.
# 작업이 길고 소비자가 여럿이면 prefetch 를 작게(1~몇 개) 두어야 일이 고르게 나뉜다. 끊긴 소비자의 unacked 는 큐로 돌아온다''',
    4: EX + '''cat /srv/mq/app.log

# 큐를 지우면 바인딩도 사라진다. payments 에서 payment 로 가는 키를 먼저 봐 둔다
rabbitmqadmin list bindings source destination routing_key

rabbitmqadmin delete queue name=payment
rabbitmqadmin declare queue name=payment durable=true arguments='{"x-queue-type":"quorum"}'

# 봐 둔 키마다 한 줄씩 다시 묶는다
rabbitmqadmin declare binding source=payments destination=payment routing_key=pay.card
rabbitmqadmin declare binding source=payments destination=payment routing_key=pay.coupon
rabbitmqadmin declare binding source=payments destination=payment routing_key=pay.point

/srv/mq/app.sh
rabbitmqctl list_queues name type durable consumers; rabbitmqadmin list bindings source destination routing_key

# 큐의 인자(x-queue-type 등)는 바꿀 수 없어 다른 값으로 다시 선언하면 PRECONDITION_FAILED(inequivalent arg) 로 채널이 닫힌다.
# 지우고 다시 만들면 바인딩이 함께 사라진다. 메시지가 남아 있다면 새 이름 큐로 옮긴(shovel) 뒤 바꾼다'''
})

if __name__ == '__main__':
    preview(b)
