import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from set1470 import setup, py, WAIT, R
# 세트 1493: 메시지 큐 단원 151(장애 대응) 실습 — 진짜 RabbitMQ 장애 손연습 2. 단원 151, 세트 1471 뒤에 둔다.
# 근거: 2026-12-18 조정자 지시(단원 151 실습 비율 39%, 1471 과 다른 진짜 RabbitMQ 장애 2). 공통 setup·체크 도구는 set1470.py 에 있다.
# 이 이미지에서 확인한 것(3.9.27, pika 1.2):
#   - 설정 파일의 값 꼴이 틀리면(heartbeat = 30s) "Error preparing configuration in phase transform_datatypes ... cannot be converted to a(n) integer",
#     없는 키(disk_free_limit.absolut)는 "Conf file attempted to set unknown variable" 로 노드가 뜨지 않는다. 두 오류가 한 번에 찍힌다.
#   - consumer_timeout 은 채널 점검 주기(channel_tick_interval, 기본 60초)마다 확인돼 실습에서는 setup 이 eval 로 1초로 줄인다. 시간이 지나면
#     "PRECONDITION_FAILED - delivery acknowledgement on channel 1 timed out" 으로 채널이 닫히고 메시지는 redelivered 로 돌아온다.
#     consumer_timeout 은 채널이 열릴 때 읽으므로 application:set_env 로 바꾸면 다시 연결한 채널부터 새 값을 쓴다.
#   - channel_max = 50 이면 pika 는 51번째 channel() 에서 NoFreeChannels 를 낸다(협상한 상한을 클라이언트가 지킨다).
#   - rabbitmqctl import_definitions 는 더하기만 하고 파일에 없는 것을 지우지 않는다. exchange 를 지웠다 다시 만들면 그 exchange 에서 나가는 바인딩이 모두 사라진다.
#   - rabbitmqctl list_queues 의 policy·effective_policy_definition 칸은 3.9 에서도 있다(관리 API 큐 객체에는 없다, lessons 1470~1479).
# 비교한 세트: 1471(진짜: 메모리 알람 설정·unacked 쥔 소비자 끊기·연결 누수 사용자 상한·독 메시지 delivery-limit·DL 사유, 객관식 DLX 없는 delivery-limit, 빈칸 memory_breakdown),
#   1201(출력: 메모리 알람·연결 누수 주소·끝없는 재배달·x-delivery-limit·과반 잃은 쿼럼 큐·디스크 알람 객관식), 1205(출력: prefetch·정책 우선순위·길이 상한·TTL 맨 앞·shovel·권한),
#   1012(출력: 소비자 없는 큐·unacked·topic·재시작 큐·DLX), 1470(진짜 운영), 1480·1490·1491(진짜 기초).
#   겹치지 않게 고른 각도: 1 설정 파일 오류로 뜨지 않는 노드를 로그로 찾아 의도한 값으로 고쳐 데이터째 띄우기, 2 consumer_timeout 에 닫히는 채널과 끝없이 다시 오는 긴 작업,
#   3 exchange 를 다시 만들어 사라진 바인딩을 정의 백업에서 골라 되살리기, 4 너무 넓은 정책 패턴의 TTL 이 업무 큐 메시지를 지우는 것, 5 채널 누수(1471:3 은 연결 누수).
#   객관식은 import_definitions 가 지우지 않는다는 것, 빈칸은 rabbitmq-diagnostics log_tail.
# 학습자는 root, 채점은 dash. 기대값은 /var/tmp/.lab_* (위협 모델 안).

# 1: 노드를 지금 설정 파일 그대로 띄우는 스크립트(데이터는 지우지 않는다). rabbitmq-lab-start 는 설정 파일을 새로 쓰고 데이터를 지우므로 이 문제에서는 쓰지 않는다
START = r'''#!/bin/sh
# 사용: sh /srv/mq/start-node.sh  — /etc/rabbitmq/rabbitmq.conf 를 그대로 읽어 노드를 띄운다(데이터는 그대로). 실패하면 로그 끝을 보여 준다
alive() { [ -n "$1" ] && kill -0 "$1" 2>/dev/null && [ "$(sed 's/.*) //' "/proc/$1/stat" 2>/dev/null | cut -c1)" != Z ]; }
if pgrep -u rabbitmq -x beam.smp >/dev/null; then echo "node is already running"; exit 0; fi
cd /var/lib/rabbitmq
nohup su rabbitmq -s /bin/sh -c 'exec /usr/lib/rabbitmq/bin/rabbitmq-server' >/var/log/rabbitmq-lab.out 2>&1 &
pid=$!
i=0
while [ $i -lt 300 ]; do
    if ! alive "$pid"; then echo "node exited while starting (see /var/log/rabbitmq-lab.out):"; grep -m 8 '\[error\]' /var/log/rabbitmq-lab.out; exit 1; fi
    if nc -z 127.0.0.1 5672 2>/dev/null && curl -sf -o /dev/null -u guest:guest http://127.0.0.1:15672/api/overview 2>/dev/null; then echo "node started"; exit 0; fi
    sleep 0.2; i=$((i+1))
done
echo "node did not start in 60s"; exit 1
'''
S1 = setup(r'''chmod 755 /srv/mq/start-node.sh
rabbitmqadmin declare queue name=orders durable=true >/dev/null
N=$(( 5 + RANDOM % 6 )); S=$(( 1000 + RANDOM % 9000 ))
for i in $(seq 1 $N); do rabbitmqadmin publish routing_key=orders payload=order-$S-$i properties='{"delivery_mode": 2}' >/dev/null; done
for i in $(seq 1 $N); do echo order-$S-$i; done > /var/tmp/.lab_orders
[ "$(rabbitmqctl -q --no-table-headers list_queues name messages | awk '$1 == "orders" {print $2}')" = $N ]
rabbitmqctl -q stop >/dev/null
for i in $(seq 1 50); do pgrep -u rabbitmq -x beam.smp >/dev/null || break; sleep 0.2; done
if pgrep -u rabbitmq -x beam.smp >/dev/null; then exit 1; fi
cat >> /etc/rabbitmq/rabbitmq.conf <<'EOF'
# 2026-12-17 점검 요청서 반영: 하트비트 30초, 디스크 여유 하한 500MB
heartbeat = 30s
disk_free_limit.absolut = 500MB
EOF
sh /srv/mq/start-node.sh > /srv/mq/start-node.out 2>&1 && exit 1
grep -q 'unknown variable' /var/log/rabbitmq-lab.out
''', [('/srv/mq/start-node.sh', START)])

# 2: 보고서 작업자. 작업 하나에 8초 걸리는데 consumer_timeout 이 3초라, ack 전에 채널이 닫혀 같은 작업이 끝없이 다시 온다
REPORT = '''import pika, time
log = open("/srv/mq/report_worker.log", "a", buffering=1)
def on(ch, m, p, body):
    log.write("start %s redelivered=%s\\n" % (body.decode(), m.redelivered))
    time.sleep(8)  # 월말 보고서를 만든다(8초)
    ch.basic_ack(m.delivery_tag)
    open("/srv/mq/done.log", "a").write(body.decode() + "\\n")
    log.write("done %s\\n" % body.decode())
while True:
    try:
        c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", client_properties={"connection_name": "report-worker"}))
        ch = c.channel()
        ch.basic_qos(prefetch_count=1)
        ch.basic_consume("reports", on)
        ch.start_consuming()
    except Exception as e:
        log.write("error %s: %s -> reconnect\\n" % (type(e).__name__, e))
        time.sleep(1)
'''
S2 = setup(r'''rabbitmqctl -q eval 'application:set_env(rabbit, channel_tick_interval, 1000).' >/dev/null
rabbitmqadmin declare queue name=reports durable=true >/dev/null
S=$(( 1000 + RANDOM % 9000 )); echo "report-2026-11-$S" > /var/tmp/.lab_job
rabbitmqadmin publish routing_key=reports payload=report-2026-11-$S properties='{"delivery_mode": 2}' >/dev/null
: > /srv/mq/done.log
setsid nohup python3 /srv/mq/report_worker.py > /srv/mq/report_worker.out 2>&1 < /dev/null &
for i in $(seq 1 150); do grep -q 'redelivered=True' /srv/mq/report_worker.log 2>/dev/null && break; sleep 0.2; done
grep -q 'PRECONDITION_FAILED' /srv/mq/report_worker.log
''', [('/srv/mq/report_worker.py', REPORT)], start=('# 소비자가 처리 확인을 너무 오래 안 하면 채널을 닫는다(밀리초)', 'consumer_timeout = 3000'))

# 3: topic exchange orders 와 바인딩. 어제 백업 뒤 legacy.reports 는 일부러 지웠다. 오늘 배포 스크립트가 orders 를 지웠다 다시 만들어 바인딩이 모두 사라졌다
PRODUCER3 = '''import pika, random, time
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", client_properties={"connection_name": "order-api"}))
ch = c.channel()
i = 0
while True:
    i += 1
    ch.basic_publish("orders", random.choice(["order.paid", "order.cancelled", "order.created.kr", "order.created.jp"]), ("ev-%d" % i).encode())
    c.sleep(0.3)
'''
S3 = setup(r'''rabbitmqadmin declare exchange name=orders type=topic durable=true >/dev/null
for q in billing shipping analytics legacy.reports audit; do rabbitmqadmin declare queue name=$q durable=true >/dev/null; done
rabbitmqadmin declare binding source=orders destination=billing routing_key=order.paid >/dev/null
rabbitmqadmin declare binding source=orders destination=shipping routing_key=order.paid >/dev/null
rabbitmqadmin declare binding source=orders destination=shipping routing_key=order.cancelled >/dev/null
rabbitmqadmin declare binding source=orders destination=analytics routing_key='order.#' >/dev/null
rabbitmqadmin declare binding source=orders destination=legacy.reports routing_key='order.*' >/dev/null
rabbitmqadmin declare exchange name=audit.events type=fanout durable=true >/dev/null
rabbitmqadmin declare binding source=audit.events destination=audit >/dev/null
mkdir -p /srv/mq/backup
rabbitmqctl -q export_definitions - > /srv/mq/backup/definitions-2026-12-17.json
python3 -m json.tool /srv/mq/backup/definitions-2026-12-17.json > /dev/null
rabbitmqadmin delete queue name=legacy.reports >/dev/null
rabbitmqadmin delete exchange name=orders >/dev/null
rabbitmqadmin declare exchange name=orders type=topic durable=true >/dev/null
cat > /srv/mq/backup/README.txt <<'EOF'
definitions-2026-12-17.json : 어제 저녁 rabbitmqctl export_definitions 로 뜬 전체 정의 백업
2026-12-18 09:10 legacy.reports 큐는 보고서 시스템을 옮기면서 일부러 지웠다(다시 만들지 말 것)
2026-12-18 10:30 배포 스크립트가 exchange orders 를 지우고 다시 만들었다
EOF
setsid nohup python3 /srv/mq/order_api.py > /srv/mq/order_api.out 2>&1 < /dev/null &
for i in $(seq 1 50); do conn order-api && break; sleep 0.2; done
conn order-api
''', [('/srv/mq/order_api.py', PRODUCER3)])

# 4: 임시 내보내기 큐(tmp.*)에 걸려던 TTL 정책의 패턴이 너무 넓어 템플릿 렌더링 큐 mail.tmpl.render 의 메시지도 3초 뒤 사라진다
S4 = setup(r'''for q in tmp.export-1 tmp.export-2 mail.tmpl.render mail.send; do rabbitmqadmin declare queue name=$q durable=true >/dev/null; done
rabbitmqctl -q set_policy tmp-cleanup 'tmp' '{"message-ttl": 3000}' --apply-to queues --priority 1 >/dev/null
rabbitmqctl -q set_policy mail-limit '^mail\.' '{"max-length": 100000}' --apply-to queues --priority 0 >/dev/null
for i in 1 2 3 4 5; do rabbitmqadmin publish routing_key=mail.tmpl.render payload=welcome-$i >/dev/null; rabbitmqadmin publish routing_key=mail.send payload=mail-$i >/dev/null; done
for i in $(seq 1 40); do [ "$(rabbitmqctl -q --no-table-headers list_queues name messages | awk '$1 == "mail.tmpl.render" {print $2}')" = 0 ] && break; sleep 0.25; done
[ "$(rabbitmqctl -q --no-table-headers list_queues name messages | awk '$1 == "mail.tmpl.render" {print $2}')" = 0 ]
''')

# 5: 알림 서비스가 메시지마다 채널을 새로 열고 닫지 않는다. 채널 상한(실습용 50)에 닿으면 죽고, 감시 스크립트가 다시 띄운다
NOTIFIER = '''import pika, time
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", client_properties={"connection_name": "notifier"}))
c.channel().queue_declare("notify", durable=True)
log = open("/srv/mq/notifier.log", "a", buffering=1)
log.write("notifier started\\n")
i = 0
while True:
    i += 1
    ch = c.channel()  # 알림마다 채널을 새로 연다
    ch.basic_publish("", "notify", ("push-%d" % i).encode())
    c.sleep(0.1)
'''
RUNNER = '''#!/bin/sh
# 알림 서비스 감시: 죽으면 1초 뒤 다시 띄운다
while true; do
    python3 /srv/mq/notifier.py >> /srv/mq/notifier.log 2>&1
    echo "notifier exited with code $? -> restart" >> /srv/mq/notifier.log
    sleep 1
done
'''
S5 = setup(r'''chmod 755 /srv/mq/run_notifier.sh
setsid nohup /srv/mq/run_notifier.sh > /dev/null 2>&1 < /dev/null &
for i in $(seq 1 75); do grep -q 'NoFreeChannels' /srv/mq/notifier.log 2>/dev/null && break; sleep 0.2; done
grep -q 'NoFreeChannels' /srv/mq/notifier.log
''', [('/srv/mq/notifier.py', NOTIFIER), ('/srv/mq/run_notifier.sh', RUNNER)], start=('# 실습용으로 연결당 채널 상한을 낮춰 둔다', 'channel_max = 50'))


b = SetBuilder(1493, '진짜 RabbitMQ 장애 손연습 2: 설정 오류로 뜨지 않는 노드, 시간 초과로 닫히는 채널, 사라진 바인딩 되살리기, 너무 넓은 TTL 정책, 채널 누수',
               '실습마다 진짜 RabbitMQ 3.9 노드에 장애를 일으켜 둡니다. 설정 파일 실수로 뜨지 않는 노드, 처리 확인이 늦어 닫히는 채널과 끝없이 다시 오는 작업, 배포 스크립트가 날린 바인딩, '
               '엉뚱한 큐까지 걸린 TTL 정책, 닫지 않는 채널이 쌓여 죽는 서비스를 로그와 rabbitmqctl·rabbitmq-diagnostics·정의 백업으로 찾아 실제로 고칩니다. '
               '문제를 열 때 노드를 띄우고 장애를 만드느라 터미널이 열리기까지 10~25초 걸립니다.',
               'linux-rabbitmq', '메시지 큐', 151, 125, '🐇',
               [{"title": "RabbitMQ: Configuration (rabbitmq.conf)", "url": "https://www.rabbitmq.com/docs/configure#config-file"},
                {"title": "RabbitMQ: Delivery Acknowledgement Timeout", "url": "https://www.rabbitmq.com/docs/consumers#acknowledgement-timeout"},
                {"title": "RabbitMQ: Definitions export and import", "url": "https://www.rabbitmq.com/docs/definitions"},
                {"title": "RabbitMQ: Policies", "url": "https://www.rabbitmq.com/docs/parameters#policies"},
                {"title": "RabbitMQ: Channels (channel leaks, channel_max)", "url": "https://www.rabbitmq.com/docs/channels#channel-leaks"},
                {"title": "RabbitMQ: Logging", "url": "https://www.rabbitmq.com/docs/logging"}], 1493)
b.use_case = '실제 RabbitMQ 에서 뜨지 않는 노드, 닫히는 채널, 사라진 바인딩, 잘못 걸린 정책, 채널 누수를 로그와 도구로 찾아 데이터를 잃지 않고 고칠 수 있어요.'

EV = "rabbitmqctl eval 'application:get_env(rabbit, 이름).'"

# 1
b.nt('설정 파일 실수로 뜨지 않는 노드',
     '어제 점검 요청서(하트비트 **30초**, 디스크 여유 하한 **500MB**)대로 운영자가 `/etc/rabbitmq/rabbitmq.conf` 끝에 두 줄을 더하고 노드를 다시 띄웠는데, 노드가 뜨지 않습니다. '
     '큐 `orders` 에는 아직 처리하지 않은 주문이 남아 있습니다.\n\n'
     '1. 노드가 왜 뜨지 않는지 로그(`/var/log/rabbitmq-lab.out`)에서 찾으세요.\n'
     '2. 설정 파일을 고쳐 **요청서의 두 값이 실제로 적용된 채** 노드가 뜨게 하세요. 줄을 지워 버리면 요청서대로가 아닙니다.\n'
     f'3. 노드는 `sh {R}/start-node.sh` 로 띄웁니다(설정 파일을 그대로 읽고 데이터는 지우지 않습니다). `rabbitmq-lab-start` 는 데이터를 지우므로 쓰지 마세요. 남아 있던 주문을 잃으면 안 됩니다.\n\n'
     f'뜬 뒤 확인: `{EV}`(예: heartbeat), `rabbitmq-diagnostics status`(Disk 부분), `rabbitmqctl list_queues name messages`. 노드가 뜨는 데 5~10초 걸립니다. ' + WAIT.format(s=20),
     '로그의 `Error preparing configuration` 아래에 문제가 된 키와 이유가 나옵니다. 더한 두 줄의 값 꼴과 키 이름을 설정 문서의 예와 하나씩 견주어 보세요.',
     "grep -A4 'Error preparing configuration' /var/log/rabbitmq-lab.out | head\n"
     "tail -n 4 /etc/rabbitmq/rabbitmq.conf\n"
     "sed -i 's/^heartbeat = 30s$/heartbeat = 30/; s/^disk_free_limit\\.absolut = /disk_free_limit.absolute = /' /etc/rabbitmq/rabbitmq.conf\n"
     f"sh {R}/start-node.sh\n"
     "rabbitmqctl eval 'application:get_env(rabbit, heartbeat).'\n"
     "rabbitmq-diagnostics status | grep -A2 -i 'disk'; rabbitmqctl list_queues name messages\n\n"
     "# rabbitmq.conf 는 노드가 뜰 때 한 번 검사한다. 값의 꼴(30s 대신 30)이나 키 이름(absolut)이 틀리면 노드 전체가 뜨지 않으니, 고친 뒤 로그부터 본다.\n"
     "# 같은 키가 두 번 있으면 뒤의 줄이 쓰인다(앞의 disk_free_limit.absolute = 50MB 는 덮인다). 데이터를 지우는 초기화 스크립트로 띄우면 남은 메시지를 잃는다",
     S1,
     [chk('노드가 떠 있고 하트비트가 30초다',
          'pgrep -u rabbitmq -x beam.smp > /dev/null && [ "$(rabbitmqctl -q eval "application:get_env(rabbit, heartbeat)." 2>/dev/null)" = "{ok,30}" ]'),
      chk('디스크 여유 하한이 500MB 로 적용됐다',
          '[ "$(rabbitmqctl -q eval "rabbit_disk_monitor:get_disk_free_limit()." 2>/dev/null)" = 500000000 ]'),
      chk('남아 있던 주문이 하나도 빠지지 않았다',
          py('want = sorted(l.strip() for l in open("/var/tmp/.lab_orders") if l.strip())\n'
             'sys.exit(0 if want and qmsgs("orders") == len(want) and sorted(m["payload"] for m in peek("orders")) == want else 1)'))])

# 2
b.nt('처리 확인을 기다리다 닫히는 채널',
     f'월말 보고서 작업자(`{R}/report_worker.py`, 연결 이름 `report-worker`)가 큐 `reports` 의 작업 하나를 붙잡고 끝내지 못합니다. 작업 하나에 8초쯤 걸리는데, '
     f'`{R}/report_worker.log` 를 보면 같은 작업을 몇 번이고 처음부터 다시 시작합니다.\n\n'
     '1. 작업자 로그와 노드 로그(`/var/log/rabbitmq/rabbit@localhost.log`)에서 채널이 왜 닫히는지 찾으세요.\n'
     '2. 보고서 작업은 길면 몇 분까지 걸린다고 합니다. 원인이 된 브로커 설정을 **1분(60000) 이상의 숫자로** 늘리세요. **노드를 다시 띄우지 않고** 실행 중에 바꾸고, '
     '다음 재시작 때도 같게 설정 파일 `/etc/rabbitmq/rabbitmq.conf` 도 고칩니다(그 설정 줄은 하나만 둡니다).\n'
     '3. 작업자와 작업 코드는 그대로 둡니다. 고친 뒤 그 작업이 끝나 `done.log` 에 남을 때까지 기다리세요(작업자가 다음에 다시 연결할 때부터 새 값이 쓰여 15초쯤 걸릴 수 있습니다).\n\n'
     '실행 중인 설정 값은 `rabbitmqctl eval \'application:get_env(rabbit, 이름).\'` 으로 보고 `rabbitmqctl eval \'application:set_env(rabbit, 이름, 값).\'` 으로 바꿉니다(끝의 마침표까지 씁니다). '
     '이 실습 노드는 이 점검을 1초마다 하도록 줄여 두었습니다(기본은 1분). ' + WAIT.format(s=25),
     '노드 로그에서 `timed out` 을 찾아보세요. 같이 적힌 "Timeout value used" 가 설정 파일의 어느 줄과 같은지 봅니다. 그 값은 채널이 열릴 때 읽혀서, 바꾼 뒤 새로 열린 채널부터 적용됩니다.',
     f"tail -n 4 {R}/report_worker.log\n"
     "grep -i 'timed out' /var/log/rabbitmq/rabbit@localhost.log | tail -n 2\n"
     "grep -n consumer_timeout /etc/rabbitmq/rabbitmq.conf\n"
     "rabbitmqctl eval 'application:set_env(rabbit, consumer_timeout, 1800000).'\n"
     "sed -i 's/^consumer_timeout = .*/consumer_timeout = 1800000/' /etc/rabbitmq/rabbitmq.conf\n"
     "rabbitmqctl eval 'application:get_env(rabbit, consumer_timeout).'\n"
     f"for i in $(seq 1 40); do [ -s {R}/done.log ] && break; sleep 1; done; cat {R}/done.log; tail -n 3 {R}/report_worker.log\n\n"
     "# consumer_timeout 이 지나도록 ack 가 없으면 브로커는 채널을 PRECONDITION_FAILED 로 닫고 메시지를 큐로 돌려보낸다. 긴 작업은 끝까지 가지 못하고 끝없이 다시 시작한다.\n"
     "# 값은 채널이 열릴 때 읽으므로 set_env 뒤 다시 연결한 채널부터 적용된다. 실행 중 값만 바꾸면 재시작 때 되돌아가니 설정 파일도 함께 고친다",
     S2,
     [chk('실행 중인 값이 1분(60000) 이상이다',
          'v=$(rabbitmqctl -q eval "application:get_env(rabbit, consumer_timeout)." 2>/dev/null | sed -n "s/^{ok,\\([0-9][0-9]*\\)}$/\\1/p"); [ -n "$v" ] && [ "$v" -ge 60000 ]'),
      chk('설정 파일의 값도 60000 이상이고 한 줄뿐이다',
          '[ "$(grep -c "^[[:space:]]*consumer_timeout[[:space:]]*=" /etc/rabbitmq/rabbitmq.conf)" = 1 ] && '
          'v=$(sed -n "s/^[[:space:]]*consumer_timeout[[:space:]]*=[[:space:]]*\\([0-9][0-9]*\\)[[:space:]]*$/\\1/p" /etc/rabbitmq/rabbitmq.conf); [ -n "$v" ] && [ "$v" -ge 60000 ]'),
      chk('붙잡혀 있던 보고서 작업이 끝났다',
          'pgrep -f "^python3 /srv/mq/report_worker.py" > /dev/null && for i in $(seq 1 26); do grep -qxF "$(cat /var/tmp/.lab_job)" /srv/mq/done.log && exit 0; sleep 0.5; done; exit 1')])

# 3
b.nt('배포 스크립트가 날린 바인딩 되살리기',
     '오늘 오전 배포 뒤로 주문 이벤트가 결제(`billing`)·배송(`shipping`)·분석(`analytics`) 큐에 하나도 들어오지 않습니다. 주문 API(연결 이름 `order-api`)는 topic exchange `orders` 로 계속 보내고 있습니다.\n\n'
     f'`{R}/backup/` 에 어제 저녁 뜬 정의 백업(`definitions-2026-12-17.json`)과 작업 기록(`README.txt`)이 있습니다. '
     '**`orders` 에서 나가던 바인딩을 백업대로 되살려** 주문 이벤트가 다시 큐로 들어가게 하세요. 단, 기록에 일부러 지웠다고 적힌 것은 되살리지 않습니다. '
     '다른 exchange·큐·바인딩은 건드리지 않고, 주문 API 는 끄지 않습니다.\n\n'
     '도구: `rabbitmqctl list_bindings source_name destination_name routing_key`, `rabbitmqadmin list exchanges name type`, '
     '`rabbitmqadmin declare binding source=… destination=… routing_key=…`, `rabbitmqctl import_definitions 파일`(파일의 정의를 더합니다). '
     '백업 JSON 은 `python3 -m json.tool` 로 보기 좋게 볼 수 있습니다. ' + WAIT.format(s=10),
     'exchange 를 지웠다 다시 만들면 거기서 나가던 바인딩은 어떻게 되는지, 백업 파일을 통째로 들여오면 무엇까지 함께 생기는지 생각해 보세요.',
     f"cat {R}/backup/README.txt; rabbitmqctl list_bindings source_name destination_name routing_key\n"
     f"python3 -c 'import json; [print(b[\"destination\"], b[\"routing_key\"]) for b in json.load(open(\"{R}/backup/definitions-2026-12-17.json\"))[\"bindings\"] if b[\"source\"] == \"orders\" and b[\"destination\"] != \"legacy.reports\"]' > /tmp/restore.txt\n"
     "cat /tmp/restore.txt\n"
     "while read d k; do rabbitmqadmin declare binding source=orders destination=$d routing_key=\"$k\"; done < /tmp/restore.txt\n"
     "sleep 2; rabbitmqctl list_queues name messages\n\n"
     "# exchange 를 지웠다 다시 만들면 이름이 같아도 바인딩은 새로 시작한다. 생산자는 오류 없이 계속 보내고 메시지는 맞는 큐가 없어 버려진다.\n"
     "# import_definitions 는 파일에 있는 것을 더하기만 해서, 일부러 지운 큐까지 되살린다. 필요한 바인딩만 골라 다시 만든다",
     S3,
     [chk('orders 의 바인딩이 백업에서 지운 큐를 뺀 것과 같다',
          py('bk = json.load(open("/srv/mq/backup/definitions-2026-12-17.json"))["bindings"]\n'
             'want = sorted((x["destination"], x["routing_key"]) for x in bk if x["source"] == "orders" and x["destination"] != "legacy.reports")\n'
             'got = sorted((x["destination"], x["routing_key"]) for x in api("exchanges/%2F/orders/bindings/source"))\n'
             'sys.exit(0 if len(want) == 4 and got == want else 1)')),
      chk('지운 legacy.reports 는 되살아나지 않았고 다른 정의는 그대로다',
          py('aud = [(x["source"], x["destination"]) for x in api("queues/%2F/audit/bindings") if x["source"]]\n'
             'sys.exit(0 if q("legacy.reports") is None and aud == [("audit.events", "audit")] and api("exchanges/%2F/orders")["type"] == "topic" else 1)')),
      chk('주문 API 가 보내는 이벤트가 다시 분석 큐에 들어온다',
          'pgrep -f "^python3 /srv/mq/order_api.py" > /dev/null && ' +
          py('a = qmsgs("analytics")\n'
             'for i in range(8):\n'
             '    time.sleep(0.5)\n'
             '    if qmsgs("analytics") > a: sys.exit(0)\n'
             'sys.exit(1)'))])

# 4
b.nt('업무 큐 메시지까지 지우는 TTL 정책',
     '메일 템플릿 렌더링 큐 `mail.tmpl.render` 에 넣은 메시지가 렌더러가 가져가기도 전에 몇 초 만에 사라진다는 신고가 들어왔습니다. 오류는 어디에도 없습니다. '
     '같은 노드에는 하루 지나면 버리는 임시 내보내기 큐(`tmp.export-1`, `tmp.export-2` 처럼 이름이 `tmp.` 로 시작)도 있습니다.\n\n'
     '1. 왜 사라지는지 찾으세요. `rabbitmqctl list_queues name policy effective_policy_definition messages`, `rabbitmqctl list_policies` 가 도움이 됩니다.\n'
     '2. 원인이 된 정책을 고쳐 **이름이 `tmp.` 로 시작하는 큐에만** 지금의 TTL(3초)이 걸리게 하세요. `mail.tmpl.render`·`mail.send` 의 다른 정책은 그대로 둡니다. 큐를 지우거나 다시 만들지 않습니다.\n\n'
     '정책 바꾸기: 같은 이름으로 `rabbitmqctl set_policy 이름 \'정규식\' \'{"키": 값}\' --apply-to queues --priority N` 을 다시 실행하면 덮어씁니다. '
     '채점은 두 큐에 메시지를 넣고 4초 뒤에 남아 있는지 보고, 여러 이름의 큐를 새로 만들어 TTL 이 걸리는지도 봅니다. ' + WAIT.format(s=12),
     '정책 패턴이 큐 이름과 어떻게 맞춰지는지 문서에서 확인하고, 지금 패턴과 맞는 큐가 어떤 것들인지 따져 보세요.',
     "rabbitmqctl list_queues name policy effective_policy_definition messages\n"
     "rabbitmqctl list_policies\n"
     "rabbitmqctl set_policy tmp-cleanup '^tmp\\.' '{\"message-ttl\": 3000}' --apply-to queues\n"
     "rabbitmqctl list_queues name policy effective_policy_definition\n\n"
     "# 정책 패턴 'tmp' 는 이름 가운데의 tmpl 에도 맞아 mail.tmpl.render 에 메시지 TTL 3초가 걸렸다. 만료된 메시지는 DLX 가 없으면 조용히 버려진다.\n"
     "# 큐 하나에는 우선순위가 가장 높은 정책 하나만 걸린다. 패턴은 '^tmp\\.' 처럼 시작과 점을 고정해 좁힌다",
     S4,
     [chk('tmp. 로 시작하는 큐에만 TTL 3초가 걸리고 mail 큐는 원래 정책 그대로다',
          py('r = {x[0]: (x[1], x[2]) for x in ctl("list_queues", "name", "policy", "effective_policy_definition")}\n'
             'ttl = lambda n: "message-ttl" in r.get(n, ("", ""))[1]\n'
             'ok = all(ttl(n) and "3000" in r[n][1] for n in ["tmp.export-1", "tmp.export-2"])\n'
             'ok = ok and not ttl("mail.tmpl.render") and not ttl("mail.send")\n'
             'ok = ok and all(r.get(n, ("", ""))[0] == "mail-limit" for n in ["mail.tmpl.render", "mail.send"])\n'
             'sys.exit(0 if ok else 1)')),
      chk('넣은 메시지가 mail.tmpl.render 에는 4초 뒤에도 남고 tmp 큐에서는 사라진다',
          py('t = tag()\n'
             'pub("amq.default", "mail.tmpl.render", t); pub("amq.default", "tmp.export-1", t)\n'
             'time.sleep(4.2)\n'
             'a = [m["payload"] for m in peek("mail.tmpl.render")]; b = [m["payload"] for m in peek("tmp.export-1")]\n'
             'sys.exit(0 if t in a and t not in b else 1)')),
      chk('새로 만든 큐도 이름이 tmp. 로 시작할 때만 TTL 이 걸린다',
          py('def call(p, d=None, m=None):\n'
             '    try: api(p, d, m)\n'
             '    except Exception: pass\n'
             't = "%d" % (time.time_ns() % 1000000)\n'
             'ns = {"a.tmpl.cache-" + t: False, "xtmp-" + t: False, "report.tmp-" + t: False, "tmp.check-" + t: True}\n'
             'for n in ns: call("queues/%2F/" + n, {"durable": False, "auto_delete": False}, "PUT")\n'
             'time.sleep(0.5)\n'
             'r = {x[0]: x[1] for x in ctl("list_queues", "name", "effective_policy_definition")}\n'
             'for n in ns: call("queues/%2F/" + n, None, "DELETE")\n'
             'sys.exit(0 if all(n in r and ("message-ttl" in r[n]) == w for n, w in ns.items()) else 1)'))])

# 5
b.nt('메시지마다 채널을 여는 알림 서비스',
     f'알림 서비스(`{R}/notifier.py`, 연결 이름 `notifier`)가 몇 초마다 죽고, 감시 스크립트(`{R}/run_notifier.sh`)가 1초 뒤 다시 띄우기를 되풀이합니다. 기록은 `{R}/notifier.log` 입니다. '
     '이 노드는 실습용으로 연결 하나가 열 수 있는 채널 수를 50 으로 낮춰 두었습니다(운영 기본값은 2047 이라 같은 버그가 몇 분 뒤에 터집니다).\n\n'
     '1. `rabbitmqctl list_connections name channels client_properties` 와 `rabbitmqctl list_channels connection number` 로 무엇이 쌓이는지 확인하세요.\n'
     '2. 알림 서비스를 고쳐 **채널 하나를 계속 쓰게** 하세요. 감시 스크립트는 그대로 두면 고친 코드로 다시 띄웁니다(지금 도는 것은 끄지 않아도 곧 죽습니다).\n\n'
     '채널 상한을 올리는 것은 답이 아닙니다(설정 파일·노드는 그대로 둡니다). 채점은 알림 서비스의 연결이 몇 초 동안 채널을 늘리지 않고 같은 프로세스로 계속 보내는지 봅니다. ' + WAIT.format(s=15),
     '연결 하나 안에 채널을 여럿 둘 수 있지만, 연 채널은 닫지 않는 한 계속 남습니다. 메시지마다 열 필요가 없으니 반복문 밖에서 한 번 엽니다.',
     f"tail -n 3 {R}/notifier.log; rabbitmqctl list_connections name channels\n"
     f"sed -i 's/^i = 0$/ch = c.channel()  # 채널은 한 번만 연다\\ni = 0/; /^    ch = c.channel()/d' {R}/notifier.py\n"
     f"grep -n 'channel()' {R}/notifier.py\n"
     "sleep 8; rabbitmqctl list_connections name channels; rabbitmqctl list_queues name messages\n\n"
     "# 채널은 가벼운 대신 닫지 않으면 연결마다 쌓인다. 상한(channel_max)에 닿으면 새 채널을 못 열어 앱이 죽고, 브로커 메모리도 채널마다 든다.\n"
     "# 채널은 오래 쓰는 것이 원칙이다(스레드마다 하나). 상한을 올리면 터지는 시점만 늦어진다",
     S5,
     [chk('알림 서비스가 채널을 늘리지 않고 같은 프로세스로 계속 보낸다',
          'pgrep -f "^/bin/sh /srv/mq/run_notifier.sh" > /dev/null && ' +
          py('import subprocess\n'
             'def pid():\n'
             '    r = subprocess.run(["pgrep", "-f", "^python3 /srv/mq/notifier.py"], capture_output=True, text=True).stdout.split()\n'
             '    return r[0] if len(r) == 1 else None\n'
             'def chans():\n'
             '    Q = chr(34); k = Q + "connection_name" + Q + "," + Q + "notifier" + Q\n'
             '    return [int(x[0]) for x in ctl("list_connections", "channels", "client_properties") if k in x[1]]\n'
             'p0 = pid(); c0 = chans(); n0 = qmsgs("notify")\n'
             'time.sleep(6)\n'
             'p1 = pid(); c1 = chans(); n1 = qmsgs("notify")\n'
             'sys.exit(0 if p0 and p0 == p1 and len(c0) == 1 and len(c1) == 1 and c1[0] <= 3 and n1 > n0 + 10 else 1)')),
      chk('채널 상한 설정은 실습 값 그대로다',
          '[ "$(grep -c "^channel_max = 50$" /etc/rabbitmq/rabbitmq.conf)" = 1 ] && [ "$(rabbitmqctl -q eval "application:get_env(rabbit, channel_max)." 2>/dev/null)" = "{ok,50}" ]')])

b.choice('정의 파일을 들여오면 생기는 일',
         '어제 뜬 정의 백업에는 큐 A·B·C 가 있고, 오늘 노드에는 큐 A·D 가 있습니다(B·C 는 오늘 지웠고 D 는 오늘 만들었습니다). 이 노드에서 `rabbitmqctl import_definitions 어제백업.json` 을 실행하면?',
         '정의 들여오기는 "파일대로 맞추기" 인지 "파일의 것을 더하기" 인지 생각해 보세요.',
         ['노드가 백업 시점과 똑같아져서 A·B·C 만 남고 오늘 만든 D 는 지워진다',
          'A 가 이미 있어 이름이 겹친다는 오류로 멈추고 아무것도 바뀌지 않는다',
          'B·C 가 다시 생기고, A 와 오늘 만든 D 는 그대로 남는다',
          '큐 정의는 들여오지 않고 사용자·권한·정책 같은 설정만 들여온다'], 2,
         '`import_definitions` 는 파일에 있는 exchange·큐·바인딩·정책·사용자를 만들거나 덮어쓸 뿐, 파일에 없는 것을 지우지 않습니다. 그래서 오늘 만든 D 는 남고, '
         '일부러 지운 B·C 는 다시 생깁니다. 이미 있는 같은 이름의 큐는 오류 없이 넘어갑니다(인자가 다르면 그 항목에서 실패할 수 있습니다). '
         '백업에서 일부만 되살릴 때는 파일을 고르거나 필요한 것만 직접 만듭니다.')

b.fill('돌고 있는 노드의 로그 끝 보기',
       '노드에 로그인하지 않고 rabbitmq-diagnostics 로 실행 중인 노드의 로그 마지막 50줄을 보려 합니다. 빈칸을 고르세요.',
       '`rabbitmq-diagnostics help` 의 로그 관련 하위 명령 가운데, 파일 경로가 아니라 내용을 보여 주는 것을 고르세요.',
       'rabbitmq-diagnostics {0} -N 50',
       ['log_tail', 'alarms', 'log_location', 'listeners'], [0],
       '`rabbitmq-diagnostics log_tail -N 50` 은 노드에 물어 로그 파일의 마지막 N 줄을 보여 줍니다(`log_tail_stream` 은 새 줄을 계속 보여 줌). '
       '`log_location` 은 로그 파일 경로만, `alarms` 는 알람 여부만, `listeners` 는 열린 포트만 보여 줍니다. '
       '노드가 아예 뜨지 않을 때는 이 명령도 노드에 닿지 못하니, 시작 출력이나 로그 파일을 직접 읽습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# 노드가 뜨지 못한 이유가 로그에 있다
grep -A4 'Error preparing configuration' /var/log/rabbitmq-lab.out | head
tail -n 4 /etc/rabbitmq/rabbitmq.conf

# 하트비트는 단위 없이 숫자만, 키 이름은 absolute 다
```edit /etc/rabbitmq/rabbitmq.conf
 # 2026-12-17 점검 요청서 반영: 하트비트 30초, 디스크 여유 하한 500MB
-heartbeat = 30s
-disk_free_limit.absolut = 500MB
+heartbeat = 30
+disk_free_limit.absolute = 500MB
```

sh /srv/mq/start-node.sh
rabbitmqctl eval 'application:get_env(rabbit, heartbeat).'
rabbitmq-diagnostics status | grep -A2 -i 'disk'; rabbitmqctl list_queues name messages

# rabbitmq.conf 는 노드가 뜰 때 한 번 검사한다. 값의 꼴(30s 대신 30)이나 키 이름(absolut)이 틀리면 노드 전체가 뜨지 않으니, 고친 뒤 로그부터 본다.
# 같은 키가 두 번 있으면 뒤의 줄이 쓰인다(앞의 disk_free_limit.absolute = 50MB 는 덮인다). 데이터를 지우는 초기화 스크립트로 띄우면 남은 메시지를 잃는다''',
    2: '''# 보고서를 만드는 동안 3초(consumer_timeout)가 지나 채널이 끊긴다
tail -n 4 /srv/mq/report_worker.log
grep -i 'timed out' /var/log/rabbitmq/rabbit@localhost.log | tail -n 2

# 지금 도는 노드의 값을 30분(1800000 밀리초)으로 올린다
rabbitmqctl eval 'application:set_env(rabbit, consumer_timeout, 1800000).'

# 재시작해도 남게 설정 파일도 고친다
```edit /etc/rabbitmq/rabbitmq.conf
-consumer_timeout = 3000
+consumer_timeout = 1800000
```

rabbitmqctl eval 'application:get_env(rabbit, consumer_timeout).'

# 작업자가 다시 붙어 보고서를 끝낼 때까지 기다린다(비어 있으면 조금 뒤 다시 본다)
sleep 30; cat /srv/mq/done.log; tail -n 3 /srv/mq/report_worker.log

# consumer_timeout 이 지나도록 ack 가 없으면 브로커는 채널을 PRECONDITION_FAILED 로 닫고 메시지를 큐로 돌려보낸다. 긴 작업은 끝까지 가지 못하고 끝없이 다시 시작한다.
# 값은 채널이 열릴 때 읽으므로 set_env 뒤 다시 연결한 채널부터 적용된다. 실행 중 값만 바꾸면 재시작 때 되돌아가니 설정 파일도 함께 고친다''',
    3: EX + '''cat /srv/mq/backup/README.txt; rabbitmqctl list_bindings source_name destination_name routing_key

# 백업에서 source 가 orders 인 바인딩의 destination 과 routing_key 를 본다
python3 -m json.tool /srv/mq/backup/definitions-2026-12-17.json | grep -B4 '"source": "orders"'

# 일부러 지운 legacy.reports 만 빼고 다시 묶는다
rabbitmqadmin declare binding source=orders destination=analytics routing_key='order.#'
rabbitmqadmin declare binding source=orders destination=shipping routing_key='order.cancelled'
rabbitmqadmin declare binding source=orders destination=billing routing_key='order.paid'
rabbitmqadmin declare binding source=orders destination=shipping routing_key='order.paid'

sleep 2; rabbitmqctl list_queues name messages

# exchange 를 지웠다 다시 만들면 이름이 같아도 바인딩은 새로 시작한다. 생산자는 오류 없이 계속 보내고 메시지는 맞는 큐가 없어 버려진다.
# import_definitions 는 파일에 있는 것을 더하기만 해서, 일부러 지운 큐까지 되살린다. 필요한 바인딩만 골라 다시 만든다''',
    5: '''tail -n 3 /srv/mq/notifier.log; rabbitmqctl list_connections name channels

# 채널을 되풀이 밖에서 한 번만 연다
```edit /srv/mq/notifier.py
+ch = c.channel()
 i = 0
```

```edit /srv/mq/notifier.py
-    ch = c.channel()  # 알림마다 채널을 새로 연다
```

# 채널 수가 더 늘지 않아야 한다
sleep 8; rabbitmqctl list_connections name channels; rabbitmqctl list_queues name messages

# 채널은 가벼운 대신 닫지 않으면 연결마다 쌓인다. 상한(channel_max)에 닿으면 새 채널을 못 열어 앱이 죽고, 브로커 메모리도 채널마다 든다.
# 채널은 오래 쓰는 것이 원칙이다(스레드마다 하나). 상한을 올리면 터지는 시점만 늦어진다'''
})

if __name__ == '__main__':
    preview(b)
