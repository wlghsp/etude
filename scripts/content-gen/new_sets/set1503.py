import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from set1470 import setup, py, put, WAIT, R
# 세트 1503: 메시지 큐 단원 149(RabbitMQ 와 Redis 큐 운영) 실습 — Redis Stream 운영 2 + 진짜 RabbitMQ 운영 3. 단원 149, 세트 1465 뒤에 둔다.
# 근거: 2026-12-22 조정자 지시(단원 149 에 Redis 6 Streams 운영, 겹치면 RabbitMQ 운영으로 바꾼다).
# 겹침 확인: Redis Stream 은 이미 964(XCLAIM 0 으로 죽은 작업자 메시지 넘기기), 1040(그룹 시작 위치·lag·SETID 되돌리기·전달 횟수로 DLQ·MAXLEN 정리),
#   1208(MAXLEN 에 잘린 미처리·DELCONSUMER·'>' 와 0·거부되는 ID·사라진 그룹, 빈칸 MAXLEN ~), 1203(나눠 받기·ack 시점·멱등·SETID), 1053·1465(List 큐)가 다룬다.
#   그래서 지시 후보 가운데 SETID·MAXLEN ~·XINFO 읽기는 빼고, 남은 새 각도 둘만 Redis 로 둔다:
#   1 쉰 시간 기준(XCLAIM min-idle-time)으로 멈춘 것만 넘기는 회수 스크립트(살아 있는 작업자가 처리 중인 것은 건드리지 않음. 964 는 0 으로 전부 넘김),
#   2 XDEL 만 하고 XACK 하지 않아 PEL 에 남은 유령 pending(6.0 의 XCLAIM 은 지운 항목에 빈 결과를 주고 PEL 은 그대로 둔다).
#   Redis 6.0.16 이라 XAUTOCLAIM·XPENDING IDLE 거르기(6.2+)는 없다. 학습자에게도 그렇게 알린다.
#   나머지 셋은 진짜 RabbitMQ 운영에서 1470(AE·prefetch·재시도 큐·쿼럼·SAC)·1471(알람 설정·멈춘 소비자·연결 누수·독 메시지·DL 사유)·
#   1493(설정 오류·consumer_timeout·바인딩 복구·넓은 TTL 정책·채널 누수)·1205(출력: 정책 우선순위·shovel·권한)·1012 와 겹치지 않는 것:
#   3 쓰다 버린 답장 큐가 쌓일 때 expires 정책(이미 걸린 전체 정책과 한 큐에 하나만 걸리는 정책의 우선순위), 4 firehose(trace_on)로 잘못된 메시지를 보내는 사용자 찾기,
#   5 ping 만으로는 못 잡는 상태(알람·앱 멈춤·리스너 정지)를 잡는 헬스 체크 스크립트. 객관식은 XCLAIM 최소 쉰 시간이 두 회수기의 경쟁을 막는 원리, 빈칸은 vhost 상한.
# 이 이미지(etude-linux-rabbitmq)에서 확인한 것: redis-server 6.0.16 이 들어 있다. XCLAIM ... IDLE ms 로 쉰 시간을 정할 수 있다(전달 횟수는 1 늘어난다).
#   MULTI 안의 XADD 뒤 XREADGROUP 은 BLOCK 으로 기다리던 다른 소비자보다 먼저 받는다. rabbitmq-diagnostics ping 은 stop_app 뒤에도·알람 중에도 0 이다.
#   check_running 은 stop_app 뒤 1, check_local_alarms 는 알람 중 1, check_port_connectivity 는 suspend_listeners 뒤 1. trace_on 의 firehose 메시지 헤더에 user·connection 이 있다.
#   rabbitmqctl list_queues --formatter json 의 effective_policy_definition 은 [["키", 값], ...] 꼴이다.
# 학습자는 root, 채점은 dash. 기대값은 /var/tmp/.lab_* (위협 모델 안).

L = '/srv/lab'
RC = 'redis-cli -p 6390'
RWAIT = 'Redis 6.0 서버가 이 컨테이너의 `127.0.0.1:6390` 에 떠 있습니다(`redis-cli -p 6390`). Redis 6.0 이라 6.2 에 생긴 `XAUTOCLAIM` 과 `XPENDING` 의 `IDLE` 거르기는 없습니다.'

# Redis 문제 setup: 앞 문제의 작업자와 Redis 를 끄고 새로 띄운다. RabbitMQ 노드는 건드리지 않는다
RCOMMON = r'''set -e
umask 022
cd /
pkill -f '^python3 /srv/mq/' 2>/dev/null || true
pkill -f '^sh /srv/lab/' 2>/dev/null || true
redis-cli -p 6390 shutdown nosave >/dev/null 2>&1 || true
rm -rf /srv/lab /srv/mq /tmp/*.txt /tmp/*.json /var/tmp/.lab_*; mkdir -p /srv/lab
redis-server --port 6390 --bind 127.0.0.1 --save '' --appendonly no --dir /tmp --daemonize yes >/dev/null
for i in $(seq 1 50); do redis-cli -p 6390 ping 2>/dev/null | grep -q PONG && break; sleep 0.1; done
R="redis-cli -p 6390"
'''


def rsetup(body, files=()):
    script = RCOMMON + ''.join(put(p, t) + '\n' for p, t in files) + body
    return put('/var/tmp/.s.sh', script) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


# 체크용 Redis 도구(파이썬). r() 은 redis-cli 의 줄 목록, pend() 는 XPENDING 자세한 꼴을 (id, 소비자, 쉰 ms, 횟수) 로
RPRE = ('import subprocess, re\n'
        'def r(*a, inp=None):\n'
        '    return [l for l in subprocess.run(["redis-cli", "-p", "6390"] + list(a), input=inp, capture_output=True, text=True, timeout=10).stdout.splitlines() if l.strip()]\n'
        'def pend(s, g, c=None):\n'
        '    x = r("XPENDING", s, g, "-", "+", "10000", *([c] if c else []))\n'
        '    return [(x[i], x[i + 1], int(x[i + 2]), int(x[i + 3])) for i in range(0, len(x) - 3, 4)]\n'
        'def grab(s, g, c, n):\n'
        '    # 새 메시지 n 개를 넣고 같은 MULTI 안에서 소비자 c 로 받는다(BLOCK 으로 기다리는 다른 작업자보다 먼저)\n'
        '    cmds = "MULTI\\n" + "".join("XADD %s * page lab%d\\n" % (s, i) for i in range(n)) + "XREADGROUP GROUP %s %s COUNT 100 STREAMS %s >\\nEXEC\\n" % (g, c, s)\n'
        '    before = set(p[0] for p in pend(s, g, c))\n'
        '    r(inp=cmds)\n'
        '    return [p[0] for p in pend(s, g, c) if p[0] not in before]\n')

# 1: 렌더링 작업 스트림. 생산자가 1초마다 넣고, 살아 있는 작업자 w-live 는 2초씩 걸려 처리한다. w-old 는 죽어서 pending 을 오래 쥐고 있다
PRODUCER1 = '''#!/bin/sh
# 렌더링 요청을 1초마다 넣는다
while true; do
  redis-cli -p 6390 XADD jobs '*' page "p$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')" > /dev/null
  sleep 1
done
'''
LIVE1 = '''#!/bin/sh
# 살아 있는 작업자 w-live: 한 건씩 받아 2초 동안 처리하고 처리 확인(XACK)을 보낸다
while true; do
  id=$(redis-cli -p 6390 XREADGROUP GROUP render w-live COUNT 1 BLOCK 2000 STREAMS jobs '>' | sed -n 2p)
  [ -n "$id" ] || continue
  sleep 2
  redis-cli -p 6390 XACK jobs render "$id" > /dev/null
done
'''
RECLAIM1 = '''#!/bin/sh
# 멈춘 작업 회수 스크립트 (rescue 작업자가 넘겨받아 처리한다)
# TODO: 60초 넘게 처리 확인이 없는 pending 을 소비자 rescue 에게 넘긴다
R="redis-cli -p 6390"
$R XPENDING jobs render
'''
S1 = rsetup(r'''for i in $(seq 1 30); do $R XADD jobs '*' page "old$i" > /dev/null; done
$R XGROUP CREATE jobs render '$' > /dev/null
N=$(( 12 + RANDOM % 9 ))
for i in $(seq 1 $N); do $R XADD jobs '*' page "p$i" > /dev/null; done
$R XREADGROUP GROUP render w-old COUNT $N STREAMS jobs '>' > /dev/null
$R XPENDING jobs render - + 1000 w-old | sed -n '1~4p' > /var/tmp/.lab_stale
[ "$(wc -l < /var/tmp/.lab_stale)" = $N ]
# w-old 는 10~20분 전에 받아 간 채 멈췄다
for id in $(cat /var/tmp/.lab_stale); do $R XCLAIM jobs render w-old 0 $id IDLE $(( (600 + RANDOM % 600) * 1000 )) JUSTID > /dev/null; done
chmod 755 /srv/lab/*.sh
cd /srv/lab
setsid nohup sh /srv/lab/producer.sh > /dev/null 2>&1 < /dev/null &
setsid nohup sh /srv/lab/live.sh > /dev/null 2>&1 < /dev/null &
cd /
for i in $(seq 1 50); do [ -n "$($R XPENDING jobs render - + 10 w-live)" ] && break; sleep 0.2; done
[ -n "$($R XPENDING jobs render - + 10 w-live)" ]
''', [('/srv/lab/producer.sh', PRODUCER1), ('/srv/lab/live.sh', LIVE1), ('/srv/lab/reclaim.sh', RECLAIM1)])

# 2: 메일 스트림. 정리 작업이 독 메시지를 XDEL 로만 지워 PEL 에 유령이 남았다
CLEAN2 = '''#!/bin/sh
# 독 메시지 정리: poison.txt 에 적힌 메시지를 스트림에서 지운다 (운영팀이 매시 돌린다)
R="redis-cli -p 6390"
for id in $(cat /srv/lab/poison.txt); do
  $R XDEL mails "$id" > /dev/null
done
echo "cleaned"
'''
S2 = rsetup(r'''N=$(( 30 + RANDOM % 10 ))
for i in $(seq 1 $N); do $R XADD mails '*' to "u$i@example.com" > /dev/null; done
$R XGROUP CREATE mails senders 0 > /dev/null
$R XREADGROUP GROUP senders s1 COUNT 1000 STREAMS mails '>' > /dev/null
$R XPENDING mails senders - + 1000 | sed -n '1~4p' > /var/tmp/.all
# 대부분은 보냈고(ack), 몇 개는 실패해 pending 으로 남았다. 그중 일부가 독 메시지로 지워졌다
shuf -n $(( 10 + RANDOM % 5 )) /var/tmp/.all | sort > /var/tmp/.pend
for id in $(grep -vxF -f /var/tmp/.pend /var/tmp/.all); do $R XACK mails senders $id > /dev/null; done
shuf -n $(( 4 + RANDOM % 3 )) /var/tmp/.pend | sort > /srv/lab/poison.txt
grep -vxF -f /srv/lab/poison.txt /var/tmp/.pend > /var/tmp/.lab_real
cp /srv/lab/poison.txt /var/tmp/.lab_ghost
chmod 755 /srv/lab/cleanup.sh
sh /srv/lab/cleanup.sh > /dev/null
# 회수 작업이 유령을 넘겨받으려다 빈 결과만 받았다
for id in $(cat /srv/lab/poison.txt); do $R XCLAIM mails senders rescue 0 $id > /dev/null; done
rm -f /var/tmp/.all /var/tmp/.pend
[ "$($R XPENDING mails senders | head -1)" = "$(cat /var/tmp/.lab_real /var/tmp/.lab_ghost | wc -l)" ]
''', [('/srv/lab/cleanup.sh', CLEAN2)])

# 3: 쓰고 버린 답장 큐가 쌓인 노드. 모든 큐에 길이 상한 정책이 이미 걸려 있다
S3 = setup(r'''rabbitmqctl -q set_policy limits '.*' '{"max-length": 100000}' --apply-to queues --priority 1
for q in reports reply-log; do rabbitmqadmin declare queue name=$q durable=true >/dev/null; done
python3 - <<'EOF'
import pika, random
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1")); ch = c.channel()
names = ["reply.%08x" % random.getrandbits(32) for i in range(random.randint(120, 180))]
for n in names: ch.queue_declare(n)
open("/var/tmp/.lab_leak", "w").write("\n".join(names) + "\n")
c.close()
EOF
[ "$(rabbitmqctl -q --no-table-headers list_queues name | grep -c '^reply\.')" -ge 120 ]
''', [('/srv/mq/report_client.py', '''import pika, uuid
# 보고서 RPC 클라이언트: 요청마다 답장 큐 reply.<무작위> 를 만들고, 답을 받으면 지운다.
# 그런데 답을 받기 전에 죽거나 시간 초과가 나면 큐를 지우지 못하고 끝난다.
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1"))
ch = c.channel()
reply = "reply.%s" % uuid.uuid4().hex[:8]
ch.queue_declare(reply)
ch.basic_publish("", "reports", b"monthly", pika.BasicProperties(reply_to=reply))
m = None
for m, p, body in ch.consume(reply, inactivity_timeout=5):
    break
if m is None:
    raise SystemExit("timeout")  # 여기서 끝나면 답장 큐가 남는다
ch.queue_delete(reply)
''')])

# 4: 주문 이벤트를 보내는 서비스 셋. 그중 하나가 가끔 JSON 이 아닌 메시지를 보낸다(어느 것인지는 문제마다 다르다)
PRODUCER4 = '''import json, os, pika, random, sys, time
user = sys.argv[1]
cfg = "/srv/mq/.%s.cfg" % user
bad = os.path.exists(cfg) and open(cfg).read().strip() == "1"
if os.path.exists(cfg): os.remove(cfg)
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", credentials=pika.PlainCredentials(user, user + "-pw"),
                                                      client_properties={"connection_name": user}))
ch = c.channel()
i = 0
while True:
    i += 1
    oid = random.randint(10000, 99999)
    if bad and i % 3 == 0:
        body = "order_id=%d status=created" % oid
        open("/var/tmp/.lab_badoids", "a").write("%d\\n" % oid)
    else:
        body = json.dumps({"order_id": oid, "status": "created"})
    ch.basic_publish("orders", "order.created", body.encode(), pika.BasicProperties(content_type="application/json", delivery_mode=2))
    c.sleep(random.uniform(0.4, 0.9))
'''
CONSUMER4 = '''import json, pika
c = pika.BlockingConnection(pika.ConnectionParameters("127.0.0.1", client_properties={"connection_name": "order-consumer"}))
ch = c.channel()
log = open("/srv/mq/consumer.log", "a", buffering=1)
def on(ch, m, p, body):
    try:
        json.loads(body)
    except ValueError:
        log.write("bad message (not json)\\n")
    ch.basic_ack(m.delivery_tag)
ch.basic_consume("orders.new", on)
ch.start_consuming()
'''
S4 = setup(r'''rabbitmqadmin declare exchange name=orders type=topic durable=true >/dev/null
rabbitmqadmin declare queue name=orders.new durable=true >/dev/null
rabbitmqadmin declare binding source=orders destination=orders.new routing_key='order.#' >/dev/null
BAD=$(printf 'web-api\nbatch-import\npartner-gw\n' | shuf -n1); echo $BAD > /var/tmp/.lab_bad
for u in web-api batch-import partner-gw; do
  rabbitmqctl -q add_user $u $u-pw >/dev/null; rabbitmqctl -q set_permissions -p / $u '^$' '^orders$' '^$'
  [ $u = $BAD ] && echo 1 > /srv/mq/.$u.cfg || echo 0 > /srv/mq/.$u.cfg
done
cd /srv/mq
setsid nohup python3 /srv/mq/consumer.py > /dev/null 2>&1 < /dev/null &
for u in web-api batch-import partner-gw; do setsid nohup python3 /srv/mq/producer.py $u > /dev/null 2>&1 < /dev/null & done
cd /
for i in $(seq 1 60); do grep -q 'bad message' /srv/mq/consumer.log 2>/dev/null && break; sleep 0.25; done
grep -q 'bad message' /srv/mq/consumer.log
''', [('/srv/mq/producer.py', PRODUCER4), ('/srv/mq/consumer.py', CONSUMER4)])

# 5: 로드밸런서가 부를 헬스 체크. 지금은 ping 만 본다
HEALTH5 = '''#!/bin/sh
# 로드밸런서·감시가 부르는 RabbitMQ 헬스 체크. 0 으로 끝나면 "정상" 이다
rabbitmq-diagnostics -q ping
'''
S5 = setup(r'''chmod 755 /srv/mq/health.sh
rabbitmqadmin declare queue name=orders durable=true >/dev/null
''', [('/srv/mq/health.sh', HEALTH5)])

# 5 체크: 상태를 바꾼 뒤 헬스 체크를 돌려 종료 코드를 본다(바꾼 상태는 끝에 되돌린다)
H = ('import subprocess\n'
     'def hc():\n'
     '    try: return subprocess.run(["sh", "/srv/mq/health.sh"], capture_output=True, timeout=10).returncode\n'
     '    except subprocess.TimeoutExpired: return 124\n'
     'def run(*a): return subprocess.run(list(a), capture_output=True, timeout=15).returncode\n')

b = SetBuilder(1503, 'Redis·RabbitMQ 큐 운영 손연습: 멈춘 것만 넘기는 회수 스크립트, 지운 메시지의 유령 pending, 쌓이는 답장 큐, firehose 로 찾는 보낸 사람, 진짜 헬스 체크',
               '큐를 운영하며 만나는 일을 진짜 Redis 6.0 Stream 과 진짜 RabbitMQ 3.9 노드로 해 봅니다. Redis 에서는 쉰 시간을 기준으로 멈춘 작업만 넘기는 회수 스크립트를 쓰고, '
               '메시지를 지우고 처리 확인을 빠뜨려 남은 유령 pending 을 치웁니다. RabbitMQ 에서는 버려진 답장 큐가 저절로 지워지게 정책을 걸고, '
               'firehose 추적으로 잘못된 메시지를 보내는 사용자를 찾고, ping 이 놓치는 상태까지 잡는 헬스 체크를 만듭니다. '
               'RabbitMQ 문제는 노드를 띄우느라 터미널이 열리기까지 10초 안팎 걸립니다.',
               'linux-rabbitmq', '메시지 큐', 149, 132, '🐇',
               [{"title": "Redis: XPENDING", "url": "https://redis.io/docs/latest/commands/xpending/"},
                {"title": "Redis: XCLAIM", "url": "https://redis.io/docs/latest/commands/xclaim/"},
                {"title": "Redis: Streams (consumer groups, recovering from permanent failures)", "url": "https://redis.io/docs/latest/develop/data-types/streams/"},
                {"title": "RabbitMQ: Time-To-Live and Expiration (queue TTL)", "url": "https://www.rabbitmq.com/docs/ttl#queue-ttl"},
                {"title": "RabbitMQ: Policies", "url": "https://www.rabbitmq.com/docs/policies"},
                {"title": "RabbitMQ: Firehose Tracer", "url": "https://www.rabbitmq.com/docs/firehose"},
                {"title": "RabbitMQ: Monitoring (health checks)", "url": "https://www.rabbitmq.com/docs/monitoring#health-checks"}], 1503)
b.use_case = 'Redis Stream 의 멈춘 작업과 유령 pending 을 안전하게 정리하고, RabbitMQ 에서 쌓이는 임시 큐·잘못된 생산자·헬스 체크를 운영 관점에서 다룰 수 있어요.'

# 1
b.nt('멈춘 것만 넘기는 회수 스크립트',
     '렌더링 작업 스트림 `jobs` 를 그룹 `render` 가 처리합니다. 살아 있는 작업자 `w-live` 는 한 건을 2초쯤 걸려 처리하고, 생산자는 1초마다 새 작업을 넣습니다. '
     '그런데 예전 작업자 `w-old` 가 작업 여러 건을 받아 간 채 죽어서, 그 작업들이 10분 넘게 처리되지 않고 있습니다.\n\n'
     f'`{L}/reclaim.sh` 를 완성하세요. 실행하면 **60초 넘게 처리 확인(XACK)이 없는** pending 을 **모두** 소비자 `rescue` 에게 넘깁니다. '
     '`w-live` 가 지금 처리 중인 작업처럼 쉰 시간이 짧은 것은 **건드리면 안 됩니다**(두 작업자가 같은 작업을 동시에 하게 됩니다). '
     '넘긴 작업의 처리 확인은 하지 않습니다(rescue 작업자가 처리한 뒤 합니다).\n\n'
     f'다 쓰면 `sh {L}/reclaim.sh` 로 한 번 돌리세요. 채점은 다른 소비자 이름으로 새로 멈춘 작업과 막 받아 간 작업을 만든 뒤 스크립트를 `sh` 로 다시 돌려 봅니다. '
     '멈춘 작업은 수십 건일 수 있습니다.\n\n' + RWAIT,
     '`XPENDING 스트림 그룹 - + 개수` 는 한 건마다 ID·소비자·쉰 시간(ms)·전달 횟수를 네 줄씩 보여 줍니다. `XCLAIM` 에는 "이만큼 쉬었을 때만 넘긴다" 는 최소 쉰 시간 인자가 있어서, 확인과 넘기기 사이에 상태가 바뀌어도 안전합니다.',
     f"R='{RC}'\n"
     "$R XPENDING jobs render\n"
     "$R XPENDING jobs render - + 10 | paste - - - -\n"
     f"cat > {L}/reclaim.sh <<'EOF'\n"
     "#!/bin/sh\n"
     "# 60초 넘게 처리 확인이 없는 pending 을 rescue 에게 넘긴다\n"
     "R=\"redis-cli -p 6390\"\n"
     "$R XPENDING jobs render - + 10000 | paste - - - - | awk '$3 >= 60000 {print $1}' | while read id; do\n"
     "  $R XCLAIM jobs render rescue 60000 \"$id\" JUSTID > /dev/null\n"
     "done\n"
     "EOF\n"
     f"sh {L}/reclaim.sh\n"
     "$R XPENDING jobs render\n\n"
     "# XCLAIM 의 최소 쉰 시간(60000)은 넘기는 순간에 다시 확인된다. 그사이 w-live 가 처리하거나 다른 회수기가 먼저 가져가 쉰 시간이 0 이 됐으면 넘어가지 않는다.\n"
     "# 0 을 주면 처리 중인 작업까지 빼앗는다. XPENDING 의 개수 인자를 작게 주면 일부만 보고 끝난다(Redis 6.2+ 는 XAUTOCLAIM 이 이 일을 한다)",
     S1,
     [chk('멈춰 있던 작업이 모두 rescue 에게 갔다',
          py(RPRE +
             'stale = [l.strip() for l in open("/var/tmp/.lab_stale") if l.strip()]\n'
             'own = {p[0]: p[1] for p in pend("jobs", "render")}\n'
             'sys.exit(0 if stale and all(own.get(s) == "rescue" for s in stale) else 1)')),
      chk('rescue 에게 간 것은 오래 멈춘 작업뿐이다',
          py(RPRE +
             'stale = set(l.strip() for l in open("/var/tmp/.lab_stale") if l.strip())\n'
             'sys.exit(0 if all(p[0] in stale for p in pend("jobs", "render", "rescue")) else 1)')),
      chk('다시 돌리면 새로 멈춘 것만 넘기고 막 받아 간 것은 그대로 둔다',
          py(RPRE +
             'crash = grab("jobs", "render", "w-crash", 6)\n'
             'busy = grab("jobs", "render", "w-busy", 3)\n'
             'if len(crash) < 6 or len(busy) < 3: sys.exit(1)\n'
             'r("XCLAIM", "jobs", "render", "w-crash", "0", *crash, "IDLE", "180000", "JUSTID")\n'
             'try: subprocess.run(["sh", "/srv/lab/reclaim.sh"], capture_output=True, timeout=10)\n'
             'except subprocess.TimeoutExpired: pass\n'
             'own = {p[0]: p[1] for p in pend("jobs", "render")}\n'
             'ok = all(own.get(i) == "rescue" for i in crash) and all(own.get(i) == "w-busy" for i in busy)\n'
             'r("XACK", "jobs", "render", *(crash + busy))\n'
             'r("XGROUP", "DELCONSUMER", "jobs", "render", "w-crash"); r("XGROUP", "DELCONSUMER", "jobs", "render", "w-busy")\n'
             'sys.exit(0 if ok else 1)'))])

# 2
b.nt('지운 메시지의 유령 pending 치우기',
     '메일 스트림 `mails` 를 그룹 `senders` 가 보냅니다. 보내기에 실패한 메일은 pending 으로 남아 다시 시도됩니다. '
     f'운영팀은 매시 `{L}/cleanup.sh` 로 `{L}/poison.txt` 에 적힌 독 메시지를 스트림에서 지웁니다.\n\n'
     '그런데 감시 화면의 pending 수가 아무리 기다려도 줄지 않고, 회수 작업이 몇몇 ID 를 `XCLAIM` 하면 **빈 결과**만 돌아옵니다.\n\n'
     '1. 그룹 `senders` 의 pending 가운데 **스트림에서 이미 지워진 메시지**만 정리하세요. 아직 스트림에 있는(다시 보내야 할) pending 은 그대로 둡니다.\n'
     f'2. `{L}/cleanup.sh` 를 고쳐, 앞으로 지우는 메시지가 pending 에 남지 않게 하세요. 채점은 새 독 메시지를 만들어 `poison.txt` 에 더하고 스크립트를 `sh` 로 돌려 봅니다.\n\n'
     + RWAIT,
     'XDEL 은 스트림에서 메시지만 지우고 그룹의 pending 목록(PEL)은 건드리지 않습니다. 지워진 메시지인지는 `XRANGE 스트림 ID ID` 가 비어 있는지로 알 수 있습니다. pending 에서 빼는 명령은 하나뿐입니다.',
     f"R='{RC}'\n"
     "$R XPENDING mails senders\n"
     "for id in $($R XPENDING mails senders - + 10000 | sed -n '1~4p'); do\n"
     "  [ -z \"$($R XRANGE mails $id $id)\" ] && $R XACK mails senders $id\n"
     "done\n"
     f"sed -i 's|  \\$R XDEL mails \"\\$id\" > /dev/null|  $R XACK mails senders \"$id\" > /dev/null\\n  $R XDEL mails \"$id\" > /dev/null|' {L}/cleanup.sh\n"
     f"cat {L}/cleanup.sh\n"
     "$R XPENDING mails senders\n\n"
     "# 그룹은 '누가 무엇을 받아 갔는지' 를 따로 기억한다. 메시지를 지워도 PEL 항목은 남아 pending 수·감시가 틀어진다.\n"
     "# 지울 때는 그 메시지를 읽는 모든 그룹에서 먼저 XACK 한다. Redis 6.0 의 XCLAIM 은 지운 항목에 빈 결과를 주고 PEL 에서 빼지 않는다",
     S2,
     [chk('유령 pending 만 사라지고 다시 보낼 pending 은 남았다',
          py(RPRE +
             'real = sorted(l.strip() for l in open("/var/tmp/.lab_real") if l.strip())\n'
             'sys.exit(0 if real and sorted(p[0] for p in pend("mails", "senders")) == real else 1)')),
      chk('고친 정리 스크립트는 지운 메시지를 pending 에 남기지 않는다',
          py(RPRE +
             'new = grab("mails", "senders", "s1", 2)\n'
             'if len(new) != 2: sys.exit(1)\n'
             'keep = open("/srv/lab/poison.txt").read()\n'
             'open("/srv/lab/poison.txt", "a").write("\\n".join(new) + "\\n")\n'
             'try: subprocess.run(["sh", "/srv/lab/cleanup.sh"], capture_output=True, timeout=10)\n'
             'except subprocess.TimeoutExpired: pass\n'
             'open("/srv/lab/poison.txt", "w").write(keep)\n'
             'ids = [p[0] for p in pend("mails", "senders")]\n'
             'gone = all(not r("XRANGE", "mails", i, i) and i not in ids for i in new)\n'
             'r("XACK", "mails", "senders", *new); r("XDEL", "mails", *new)\n'
             'real = sorted(l.strip() for l in open("/var/tmp/.lab_real") if l.strip())\n'
             'sys.exit(0 if gone and sorted(ids) == real else 1)'))])

# 3
b.nt('쌓이기만 하는 답장 큐 저절로 지우기',
     f'보고서 RPC 클라이언트(`{R}/report_client.py`)는 요청마다 답장 큐 `reply.<무작위>` 를 만들고 답을 받으면 지웁니다. '
     '그런데 답을 받기 전에 죽거나 시간이 지나면 큐가 남아, 노드에 `reply.` 큐가 백 개 넘게 쌓였습니다(`rabbitmqctl list_queues name consumers`).\n\n'
     '클라이언트 코드는 다른 팀 것이라 바로 못 고칩니다. **브로커 쪽 정책**으로 다음을 맞추세요.\n'
     '- 이름이 `reply.` 으로 시작하는 큐는 **10초** 동안 아무도 쓰지 않으면 브로커가 지웁니다. 이미 쌓인 것도 사라져야 합니다.\n'
     '- 이름이 다른 큐(`reports`, `reply-log` 등)는 지워지면 안 됩니다.\n'
     '- 운영 규칙상 노드의 **모든 큐**에 걸려 있는 길이 상한(`limits` 정책)은 `reply.` 큐에도 계속 걸려 있어야 합니다.\n\n'
     '`rabbitmqctl list_policies`, `rabbitmqctl set_policy 이름 패턴 정의JSON --apply-to queues --priority N`, '
     '`rabbitmqctl list_queues name policy effective_policy_definition` 이 도움이 됩니다. 채점은 새 `reply.` 큐와 다른 이름의 큐를 만들어 실제로 걸리는 정책 값을 봅니다. ' + WAIT.format(s=10),
     '쓰지 않는 큐를 지우는 정책 키는 메시지 TTL 과 다릅니다. 한 큐에는 정책이 **하나만**(우선순위가 가장 높은 것) 걸리므로, 새 정책이 이기면 `limits` 의 값은 빠집니다.',
     "rabbitmqctl list_policies\n"
     "rabbitmqctl set_policy reply-expire '^reply\\.' '{\"expires\": 10000, \"max-length\": 100000}' --apply-to queues --priority 10\n"
     "rabbitmqctl list_queues name policy effective_policy_definition | head\n"
     "sleep 12; rabbitmqctl list_queues name | grep -c '^reply\\.'\n\n"
     "# expires(큐 인자 x-expires)는 소비자도 없고 다시 선언·get 도 없이 그 시간이 지난 큐를 지운다. message-ttl 은 메시지를 지울 뿐 큐는 남는다.\n"
     "# 큐마다 우선순위가 가장 높은 정책 하나만 걸린다. 그래서 새 정책에 limits 의 max-length 를 함께 적고 우선순위를 더 높인다",
     S3,
     [chk('쌓여 있던 답장 큐가 모두 사라졌다',
          py('leak = set(l.strip() for l in open("/var/tmp/.lab_leak") if l.strip())\n'
             'names = set(r[0] for r in ctl("list_queues", "name"))\n'
             'sys.exit(0 if leak and not (leak & names) and {"reports", "reply-log"} <= names else 1)')),
      chk('새 큐마다 실제로 걸리는 정책 값이 요구와 맞다',
          py('import subprocess\n'
             's = "%d" % time.time_ns(); new = {"reply.lab" + s: True, "reply-lab" + s: False, "xreply.lab" + s: False, "lab.reply." + s: False}\n'
             'for n in new: subprocess.run(["rabbitmqadmin", "declare", "queue", "name=" + n, "durable=false"], capture_output=True, timeout=5)\n'
             'out = json.loads(subprocess.run(["rabbitmqctl", "-q", "list_queues", "name", "effective_policy_definition", "--formatter", "json"], capture_output=True, text=True, timeout=10).stdout)\n'
             'eff = {x["name"]: dict(x["effective_policy_definition"] or []) for x in out}\n'
             'for n in new: subprocess.run(["rabbitmqadmin", "delete", "queue", "name=" + n], capture_output=True, timeout=5)\n'
             'want = lambda e: {"expires": 10000, "max-length": 100000} if e else {"max-length": 100000}\n'
             'ok = all(n in eff and {k: v for k, v in eff[n].items() if k in ("expires", "max-length", "message-ttl")} == want(e) for n, e in new.items())\n'
             'ok = ok and all(eff.get(n) == {"max-length": 100000} for n in ["reports", "reply-log"])\n'
             'sys.exit(0 if ok else 1)'))])

# 4
b.nt('firehose 로 잘못된 메시지를 보내는 서비스 찾기',
     '주문 서비스 셋(사용자 `web-api`, `batch-import`, `partner-gw`)이 모두 exchange `orders` 로 같은 라우팅 키 `order.created` 를 달아 주문 이벤트를 보냅니다. '
     f'소비자 로그(`{R}/consumer.log`)에 **JSON 이 아닌 메시지**가 가끔 찍히는데, 메시지에는 보낸 쪽 정보가 없어 어느 서비스인지 모릅니다.\n\n'
     '1. RabbitMQ 의 firehose 추적을 잠깐 켜서, 잘못된 메시지를 보내는 **사용자 이름**을 찾아 `/tmp/bad_sender.txt` 에 한 줄로 쓰세요.\n'
     '2. 추적으로 본 잘못된 메시지의 `order_id` 숫자를 `/tmp/bad_orders.txt` 에 한 줄에 하나씩(하나 이상) 쓰세요. 소비자 로그에는 본문이 남지 않습니다.\n'
     '3. 찾은 뒤에는 추적을 끄고, 추적을 보려고 만든 큐도 지우세요(추적은 모든 메시지를 한 번 더 복사해 노드에 부담을 줍니다).\n\n'
     '`rabbitmqctl trace_on`/`trace_off` 로 vhost 의 추적을 켜고 끕니다. 켜면 보낸 메시지마다 사본이 exchange `amq.rabbitmq.trace` 로 라우팅 키 `publish.<exchange 이름>` 을 달고 갑니다. '
     '그 exchange 에 큐를 바인딩해 받아 보세요. 사본의 헤더에 보낸 연결·사용자가 들어 있습니다. '
     '`rabbitmqadmin get queue=큐 count=30` 은 표가 넓으니 `-f raw_json` 으로 받아 python3 로 읽으면 편합니다. ' + WAIT.format(s=12),
     '추적 사본은 원래 메시지와 본문이 같고, 헤더(`user`, `connection`, `routing_keys` 등)가 덧붙습니다. 본문이 JSON 으로 읽히지 않는 사본의 `user` 를 보세요.',
     "rabbitmqctl trace_on\n"
     "rabbitmqadmin declare queue name=trace.tmp durable=false\n"
     "rabbitmqadmin declare binding source=amq.rabbitmq.trace destination=trace.tmp routing_key='publish.orders'\n"
     "sleep 8\n"
     "rabbitmqctl trace_off\n"
     "rabbitmqadmin -f raw_json get queue=trace.tmp count=200 ackmode=ack_requeue_false > /tmp/trace.json\n"
     "python3 - <<'EOF'\n"
     "import json\n"
     "bad = set(); oids = []\n"
     "for m in json.load(open('/tmp/trace.json')):\n"
     "    try: json.loads(m['payload'])\n"
     "    except ValueError:\n"
     "        bad.add(m['properties']['headers']['user']); oids.append(m['payload'].split()[0].split('=')[1])\n"
     "print(bad, oids)\n"
     "open('/tmp/bad_sender.txt', 'w').write(''.join(u + '\\n' for u in bad))\n"
     "open('/tmp/bad_orders.txt', 'w').write(''.join(o + '\\n' for o in oids))\n"
     "EOF\n"
     "rabbitmqctl delete_queue trace.tmp\n\n"
     "# firehose 는 vhost 의 모든 보내기(publish.<exchange>)와 배달(deliver.<큐>)을 amq.rabbitmq.trace 로 복사한다. 헤더의 user·connection 으로 보낸 쪽을 알 수 있다.\n"
     "# 모든 메시지를 한 번 더 라우팅하므로 운영에서는 짧게 켜고 바로 끈다. 사본을 받던 큐도 치워야 쌓이지 않는다",
     S4,
     [chk('찾은 사용자 이름이 맞다', '[ -s /var/tmp/.lab_bad ] && [ "$(grep -v "^[[:space:]]*$" /tmp/bad_sender.txt | tr -d " \\r")" = "$(cat /var/tmp/.lab_bad)" ]'),
      chk('적은 order_id 가 모두 실제로 잘못 보낸 메시지의 것이다',
          '[ -s /var/tmp/.lab_badoids ] && [ -n "$(tr -d " \\r" < /tmp/bad_orders.txt | grep -v "^$")" ] && '
          '! tr -d " \\r" < /tmp/bad_orders.txt | grep -v "^$" | grep -vxF -f /var/tmp/.lab_badoids'),
      chk('추적이 꺼졌고 추적 사본을 받는 큐가 남지 않았다',
          '[ -s /tmp/bad_sender.txt ] && ' +
          py('v = api("vhosts/%2F")\n'
             'bs = api("exchanges/%2F/amq.rabbitmq.trace/bindings/source")\n'
             'sys.exit(0 if v.get("tracing") is False and not bs else 1)'))])

# 5
b.nt('ping 이 놓치는 상태까지 잡는 헬스 체크',
     f'로드밸런서는 `{R}/health.sh` 가 0 으로 끝나면 이 노드로 클라이언트를 보냅니다. 지금 스크립트는 `rabbitmq-diagnostics -q ping` 하나뿐입니다.\n\n'
     '다음 경우에 스크립트가 **0 이 아닌 값**으로 끝나게 고치세요. 정상일 때는 0 으로 끝나야 하고, 10초 안에 끝나야 합니다.\n'
     '1. 메모리·디스크 알람이 울려 이 노드로 보내는 쪽이 막혀 있을 때\n'
     '2. 클라이언트가 붙는 포트가 연결을 받지 않을 때(`rabbitmqctl suspend_listeners` 로 만들 수 있습니다)\n\n'
     '`rabbitmq-diagnostics help` 의 `Health Checks` 묶음을 보세요. 위 상황을 직접 만들어 시험해도 됩니다(되돌리기는 `rabbitmqctl resume_listeners`, '
     '알람은 `rabbitmqctl set_vm_memory_high_watermark absolute 10MB` 로 켜고 `rabbitmqctl set_vm_memory_high_watermark 0.4` 로 되돌립니다). '
     f'채점은 두 상황을 하나씩 만들어 `sh {R}/health.sh` 를 돌린 뒤 되돌립니다. ' + WAIT.format(s=8),
     '`ping` 은 Erlang 노드가 대답하는지만 봅니다. 알람이 있는지, 포트가 실제로 연결을 받는지는 각각 따로 확인하는 명령이 있고, 하나라도 실패하면 실패로 끝나게 이으면 됩니다.',
     f"cat > {R}/health.sh <<'EOF'\n"
     "#!/bin/sh\n"
     "# 앱이 돌고, 알람이 없고, 리스너 포트가 연결을 받아야 정상\n"
     "rabbitmq-diagnostics -q check_running &&\n"
     "rabbitmq-diagnostics -q check_local_alarms &&\n"
     "rabbitmq-diagnostics -q check_port_connectivity\n"
     "EOF\n"
     f"sh {R}/health.sh; echo rc=$?\n"
     f"rabbitmqctl suspend_listeners; sh {R}/health.sh; echo rc=$?; rabbitmqctl resume_listeners\n\n"
     "# ping 은 Erlang 노드만 보므로 알람 중에도 0 이다. check_local_alarms 는 이 노드의 알람,\n"
     "# check_port_connectivity 는 리스너 포트에 실제로 붙어 본다. && 로 이으면 처음 실패한 것의 종료 코드로 끝난다",
     S5,
     [chk('정상일 때 0 으로 끝난다', py(H + 'sys.exit(0 if hc() == 0 else 1)')),
      chk('알람이 울리면 실패로 끝난다',
          py(H + 'run("rabbitmqctl", "-q", "set_vm_memory_high_watermark", "absolute", "10MB")\n'
             'for i in range(25):\n'
             '    if run("rabbitmq-diagnostics", "-q", "check_local_alarms") != 0: break\n'
             '    time.sleep(0.2)\n'
             'rc = hc()\n'
             'run("rabbitmqctl", "-q", "set_vm_memory_high_watermark", "0.4")\n'
             'for i in range(25):\n'
             '    if run("rabbitmq-diagnostics", "-q", "check_local_alarms") == 0: break\n'
             '    time.sleep(0.2)\n'
             'sys.exit(0 if rc != 0 else 1)')),
      chk('리스너가 멈추면 실패로 끝난다',
          py(H + 'run("rabbitmqctl", "-q", "suspend_listeners")\n'
             'rc = hc()\n'
             'run("rabbitmqctl", "-q", "resume_listeners")\n'
             'sys.exit(0 if rc != 0 else 1)'))])

b.choice('두 회수기가 같은 pending 을 동시에 넘겨받으려 할 때',
         '회수 스크립트가 두 서버에서 동시에 돕니다. 둘 다 `XPENDING` 으로 같은 메시지 M 이 90초 쉰 것을 보고, 거의 같은 순간에 '
         '각자 `XCLAIM jobs render 자기이름 60000 M` 을 보냅니다. 어떻게 될까요?',
         'XCLAIM 이 메시지를 넘길 때 그 메시지의 쉰 시간이 어떻게 바뀌는지 생각해 보세요.',
         ['먼저 도착한 쪽만 받는다. 넘기면서 쉰 시간이 0 이 되어 나중 것은 60초 조건에 걸린다',
          '둘 다 받는다. 두 소비자의 pending 목록에 M 이 하나씩 들어가 각자 처리하게 된다',
          '나중에 도착한 쪽이 받는다. 앞서 넘겨받은 쪽은 M 을 XACK 할 때 오류를 받는다',
          '두 번째 XCLAIM 은 오류로 거절되고, Redis 가 그 회수기의 연결을 끊어 버린다'], 0,
         'XCLAIM 은 넘기는 순간에 최소 쉰 시간을 다시 확인하고, 넘기면 그 메시지의 쉰 시간을 0 으로 되돌립니다(전달 횟수는 1 늘어납니다). '
         'Redis 는 명령을 하나씩 처리하므로 먼저 온 XCLAIM 이 넘겨받고, 나중 XCLAIM 은 쉰 시간이 60초가 안 되어 아무것도 돌려주지 않습니다. '
         '그래서 최소 쉰 시간을 0 으로 주면 이 보호가 사라져 나중 것이 빼앗아 갑니다. 한 메시지는 PEL 에서 한 소비자에게만 속하므로 "둘 다 받는" 일은 없고, '
         '빼앗긴 쪽의 XACK 도 오류가 아니라 그 메시지를 처리 끝으로 기록합니다. 연결을 끊는 동작은 없습니다.')

b.fill('한 vhost 가 만들 수 있는 큐 수 묶기',
       '여러 팀이 쓰는 노드에서 vhost `tenant-a` 의 버그가 큐를 끝없이 만들어 다른 팀까지 느려진 적이 있습니다. 이 vhost 가 만들 수 있는 연결과 큐 수에 상한을 두려 합니다. 빈칸을 고르세요.',
       '상한을 거는 대상이 사용자인지, vhost 인지, 큐 하나하나인지 구분해 보세요.',
       "rabbitmqctl {0} -p tenant-a '{\"max-connections\": 50, \"max-queues\": 200}'",
       ['set_vhost_limits', 'set_user_limits', 'set_policy', 'set_parameter'], [0],
       '`set_vhost_limits` 는 vhost 전체의 연결 수(`max-connections`)와 큐 수(`max-queues`) 상한을 정합니다. 넘으면 새 연결이나 큐 선언이 거부됩니다. '
       '`set_user_limits` 는 vhost 가 아니라 사용자 한 명의 연결·채널 수를 묶고, `set_policy` 는 이름 패턴에 맞는 큐·exchange 하나하나에 거는 설정이라 큐의 개수를 셀 수 없습니다. '
       '`set_parameter` 는 shovel·federation 같은 플러그인 설정을 넣는 명령입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: '''redis-cli -p 6390 XPENDING mails senders

# poison.txt 의 메시지는 스트림에서 지워졌는데 pending 에는 남아 있다
cat /srv/lab/poison.txt
redis-cli -p 6390 XPENDING mails senders - + 1000 | paste - - - -

# 그 메시지들만 처리 확인을 보내 pending 에서 뺀다
for id in $(cat /srv/lab/poison.txt); do redis-cli -p 6390 XACK mails senders $id; done

# 앞으로는 지우기 전에 처리 확인부터 보내게 한다
```edit /srv/lab/cleanup.sh
 for id in $(cat /srv/lab/poison.txt); do
+  $R XACK mails senders "$id" > /dev/null
```

redis-cli -p 6390 XPENDING mails senders

# 그룹은 '누가 무엇을 받아 갔는지' 를 따로 기억한다. 메시지를 지워도 PEL 항목은 남아 pending 수·감시가 틀어진다.
# 지울 때는 그 메시지를 읽는 모든 그룹에서 먼저 XACK 한다. Redis 6.0 의 XCLAIM 은 지운 항목에 빈 결과를 주고 PEL 에서 빼지 않는다''',
    4: EX + '''# 추적을 켜기 전에 사본을 받을 큐를 묶는다
rabbitmqadmin declare queue name=trace.tmp durable=false
rabbitmqadmin declare binding source=amq.rabbitmq.trace destination=trace.tmp routing_key=publish.orders

# 8초만 켰다가 끈다
rabbitmqctl trace_on; sleep 8; rabbitmqctl trace_off

# 메시지마다 줄을 바꾸고, payload 가 JSON({ 로 시작)이 아닌 것의 사용자와 주문 번호만 뽑는다
rabbitmqadmin -f raw_json get queue=trace.tmp count=200 | sed 's/},{/},\\n{/g' | grep -v '"payload":"{' | grep -o '"user":"[^"]*"\\|order_id=[0-9]*'

echo 'partner-gw' > /tmp/bad_sender.txt
cat > /tmp/bad_orders.txt <<'EOF'
36307
18763
63713
29715
EOF
rabbitmqctl delete_queue trace.tmp

# firehose 는 vhost 의 모든 보내기(publish.<exchange>)와 배달(deliver.<큐>)을 amq.rabbitmq.trace 로 복사한다. 헤더의 user·connection 으로 보낸 쪽을 알 수 있다.
# 모든 메시지를 한 번 더 라우팅하므로 운영에서는 짧게 켜고 바로 끈다. 사본을 받던 큐도 치워야 쌓이지 않는다''',
    5: '''# 앱이 도는지, 알람이 없는지, 포트가 연결을 받는지를 차례로 본다. && 라서 하나라도 실패하면 거기서 끝난다
```edit /srv/mq/health.sh
-rabbitmq-diagnostics -q ping
+rabbitmq-diagnostics -q check_running &&
+rabbitmq-diagnostics -q check_local_alarms &&
+rabbitmq-diagnostics -q check_port_connectivity
```

sh /srv/mq/health.sh; echo rc=$?

# 포트를 닫으면 0 이 아니어야 한다. 바로 다시 연다
rabbitmqctl suspend_listeners; sh /srv/mq/health.sh; echo rc=$?; rabbitmqctl resume_listeners

# ping 은 Erlang 노드만 보므로 알람 중에도 0 이다. check_local_alarms 는 이 노드의 알람,
# check_port_connectivity 는 리스너 포트에 실제로 붙어 본다. && 로 이으면 처음 실패한 것의 종료 코드로 끝난다'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    1: dict(file='/srv/lab/reclaim.sh', runs=['redis-cli -p 6390 XPENDING jobs render - + 10 | paste - - - -', 'sh /srv/lab/reclaim.sh', 'redis-cli -p 6390 XPENDING jobs render'], desc=[('`/srv/lab/reclaim.sh` 를 완성하세요.', '`/srv/lab/reclaim.sh` 는 pending 을 읽는 데까지만 쓰여 있습니다. TODO 를 채워 완성하세요.'), ('다 쓰면 `sh', '채우면 `sh')], code=r'''
#!/bin/sh
# 멈춘 작업 회수 스크립트 (rescue 작업자가 넘겨받아 처리한다)
R="redis-cli -p 6390"

# 처리 확인을 기다리는 작업을 한 줄에 하나씩 읽는다: ID, 가진 소비자, 쉰 시간(밀리초), 배달 횟수
$R XPENDING jobs render - + 10000 | paste - - - - | while read -r id owner idle count; do
  :
  #[ idle 이 60000(60초) 이상이면 그 id 를 소비자 rescue 에게 넘긴다($R XCLAIM 스트림 그룹 새소비자 최소쉰시간 ID)
  #> 최소 쉰 시간(60000)을 XCLAIM 에도 주면, 그사이 누가 처리하기 시작한 작업은 빼앗지 않는다
  if [ "$idle" -ge 60000 ]; then $R XCLAIM jobs render rescue 60000 "$id" JUSTID; fi
  #]
done
'''),
})

if __name__ == '__main__':
    preview(b)
