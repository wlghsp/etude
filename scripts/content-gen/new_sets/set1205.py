import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1205: 메시지 큐 단원 149(RabbitMQ 와 Redis 큐 운영) 실습. 1053 뒤에 둔다.
# 근거: 2026-12-15 미들웨어 나누기 뒤 메시지 큐 실습 비율이 낮다. 백로그 gap_middleware.md D11·R1("사용자·vhost·권한 기본", 큐 적체).
# 샌드박스 linux: RabbitMQ 는 없다. rabbitmqctl 출력과 정의 파일(definitions.json)을 읽고 고치는 방식이다(1012·1201 과 같은 방식).
#   값은 실행마다 무작위이고 정답은 /var/tmp/.lab_answer 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다).
# 비교한 세트: 66(퀴즈: 구조·ack·prefetch 개념·durable·DLX), 1012(소비자 없는 큐·unacked·topic 패턴·재시작하면 사라질 큐·DLX 넣기, prefetch 빈칸),
#   1201(메모리 알람·연결 누수·poison·delivery-limit·쿼럼 과반, --apply-to 빈칸). 겹치지 않게: prefetch 로 정해지는 ack 대기 상한 계산,
#   정책 여러 개 중 실제로 걸리는 정책(패턴·우선순위·apply-to), max-length 의 overflow 동작, 메시지별 TTL 이 맨 앞에서만 지워지는 것,
#   큐를 옮기는 shovel 설정, 소비만 하는 사용자 권한 정규식.

R = "/srv/rabbit"
PREP = f"rm -rf {R} /tmp/*.txt /tmp/*.sh /var/tmp/.lab_answer; mkdir -p {R}"


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


def first_line(f, n=1):
    return f'[ -s /var/tmp/.lab_answer ] && [ "$(grep . {f} | sed -n {n}p | tr -d " \\t")" = "$(sed -n {n}p /var/tmp/.lab_answer)" ]'


def py(code):
    return f"python3 - <<'PYEOF'\n{code}\nPYEOF"


# 1: 소비자별 prefetch 로 정해지는 ack 대기 상한
S1 = PREP + '; ' + py(r'''import random
qs = ['invoice.process', 'mail.send', 'report.build', 'sms.send']
unl = random.choice(qs[1:])
rows, tot = [], 0
for q in qs:
    for i in range(random.randint(2, 4)):
        pf = random.choice([1, 5, 10, 20, 50, 100])
        if q == unl and i == 1:
            pf = 0
        ack = 'true'
        if q == 'invoice.process' and i == 0:
            ack = 'false'
        if q == 'invoice.process' and ack == 'true':
            tot += pf
        rows.append('%s\t<rabbit@mq%d.1765%06d.%d.0>\tamq.ctag-%s\t%s\t%d\ttrue\t[]' % (q, random.randint(1, 3), random.randint(0, 999999), random.randint(100, 999),
                    ''.join(random.choice('abcdefghijklmnopqrstuvwxyz0123456789') for _ in range(10)), ack, pf))
random.shuffle(rows)
open('/srv/rabbit/consumers.txt', 'w').write('Listing consumers in vhost / ...\nqueue_name\tchannel_pid\tconsumer_tag\tack_required\tprefetch_count\tactive\targuments\n' + '\n'.join(rows) + '\n')
open('/var/tmp/.lab_answer', 'w').write('%d\n%s\n' % (tot, unl))''')

# 2: 큐마다 실제로 걸리는 정책
S2 = PREP + '; ' + py(r'''import random, re, json
pr = random.sample(range(1, 10), 4)
pol = [('ttl-all', '.*', 'queues', {"message-ttl": 86400000}, 0),
       ('orders-limit', '^orders\\.', 'queues', {"max-length": 100000, "overflow": "reject-publish"}, pr[0]),
       ('orders-dlx', 'orders', 'all', {"dead-letter-exchange": "dlx"}, pr[1]),
       ('audit-len', '^audit$', 'queues', {"max-length": 5000}, pr[2]),
       ('orders-ae', '^orders\\.', 'exchanges', {"alternate-exchange": "unrouted"}, 10 + pr[3])]
qs = random.sample(['orders.created', 'orders.paid', 'old-orders.archive', 'reorders.batch', 'audit', 'audit.archive', 'mail.send'], 6)
ans = []
for q in qs:
    m = [p for p in pol if p[2] in ('queues', 'all') and re.search(p[1], q)]
    ans.append('%s %s' % (q, max(m, key=lambda p: p[4])[0] if m else '-'))
rows = ['/\t%s\t%s\t%s\t%s\t%d' % (n, pat, ap, json.dumps(d, separators=(',', ':')), p) for n, pat, ap, d, p in pol]
random.shuffle(rows)
open('/srv/rabbit/policies.txt', 'w').write('Listing policies for vhost "/" ...\nvhost\tname\tpattern\tapply-to\tdefinition\tpriority\n' + '\n'.join(rows) + '\n')
open('/srv/rabbit/queues.txt', 'w').write('Timeout: 60.0 seconds ...\nListing queues for vhost / ...\nname\n' + '\n'.join(qs) + '\n')
open('/var/tmp/.lab_answer', 'w').write('\n'.join(sorted(ans)) + '\n')''')

# 3: 길이 상한을 넘었을 때 overflow 동작
S3 = PREP + '; ' + py(r'''import random, json
n1, n2 = random.choice([100, 200, 500]), random.choice([100, 200, 500])
m1, m2 = n1 + random.randint(20, 300), n2 + random.randint(20, 300)
defs = {"queues": [
    {"name": "sms.send", "vhost": "/", "durable": True, "auto_delete": False, "arguments": {"x-queue-type": "classic", "x-max-length": n1}},
    {"name": "pay.request", "vhost": "/", "durable": True, "auto_delete": False, "arguments": {"x-queue-type": "classic", "x-max-length": n2, "x-overflow": "reject-publish"}}]}
open('/srv/rabbit/definitions.json', 'w').write(json.dumps(defs, indent=2) + '\n')
log = ['2026-12-15 02:10:00 WARN  sms-worker, pay-worker stopped (node maintenance)']
for i in range(max(m1, m2)):
    if i < m1:
        log.append('2026-12-15 02:%02d:%02d INFO  publish queue=sms.send message_id=sms-%05d' % (11 + i // 60 % 40, i % 60, i + 1))
    if i < m2:
        log.append('2026-12-15 02:%02d:%02d INFO  publish queue=pay.request message_id=pay-%05d' % (11 + i // 60 % 40, i % 60, i + 1))
log.append('2026-12-15 02:59:00 INFO  sms-worker, pay-worker started')
open('/srv/rabbit/publisher.log', 'w').write('\n'.join(log) + '\n')
open('/var/tmp/.lab_answer', 'w').write('sms-%05d\npay-%05d\n%d\n' % (m1 - n1 + 1, 1, m2 - n2))''')

# 4: 메시지별 TTL(expiration) 은 큐 맨 앞에서만 지워진다
S4 = PREP + '; ' + py(r'''import random
fmt = lambda s: '%02d:%02d:%02d' % (s // 3600, s % 3600 // 60, s % 60)
while True:
    now = 12 * 3600 + random.randint(0, 3000)
    lead = random.randint(2, 4)
    head = sorted((now - random.randint(1800, 3000), random.choice([60000, 300000, 600000])) for _ in range(lead))  # 맨 앞의 만료된 메시지
    block = (now - random.randint(600, 1200), 86400000)                       # 오래 사는 메시지가 맨 앞을 막는다
    tail = sorted((now - random.randint(10, 590), random.choice([30000, 60000, 600000, 3600000])) for _ in range(random.randint(8, 12)))
    expired = lambda r: r[0] + r[1] // 1000 <= now
    stuck = sum(1 for r in tail if expired(r))
    if 0 < stuck < len(tail):
        break
rows = head + [block] + tail
out = ['# 큐 notify (classic, 큐 단위 TTL 없음). 지금 시각 %s. 맨 위가 큐의 맨 앞이다' % fmt(now), 'position\tpublished_at\texpiration_ms']
for i, (p, e) in enumerate(rows):
    out.append('%d\t%s\t%d' % (i + 1, fmt(p), e))
open('/srv/rabbit/notify.txt', 'w').write('\n'.join(out) + '\n')
open('/var/tmp/.lab_answer', 'w').write('%d\n%d\n' % (len(rows) - lead, stuck))''')

# 5: 옛 클러스터의 큐를 새 클러스터로 옮기는 shovel
SHOVEL = {
    "parameters": [
        {"value": {"src-protocol": "amqp091", "src-uri": "amqp://", "src-queue": "orders.legacy",
                   "dest-protocol": "amqp091", "dest-uri": "amqp://shovel:secret@mq-new.example.com", "dest-queue": "orders.legacy",
                   "ack-mode": "no-ack", "src-delete-after": "never"},
         "vhost": "/", "component": "shovel", "name": "move-orders"},
        {"value": {"src-protocol": "amqp091", "src-uri": "amqp://", "src-queue": "audit.copy",
                   "dest-protocol": "amqp091", "dest-uri": "amqp://shovel:secret@mq-audit.example.com", "dest-queue": "audit",
                   "ack-mode": "on-confirm", "src-delete-after": "never"},
         "vhost": "/", "component": "shovel", "name": "audit-copy"}]}
import json as _json
S5 = PREP + '; ' + put(f'{R}/definitions.json', _json.dumps(SHOVEL, indent=2) + '\n')


def shovel(name, key):
    return ("python3 -c 'import json; d=json.load(open(\"" + R + "/definitions.json\")); p=[p for p in d.get(\"parameters\",[]) if p.get(\"component\")==\"shovel\" and p.get(\"name\")==\"" + name + "\"]; "
            "print(json.dumps(p[0][\"value\"].get(\"" + key + "\")) if len(p)==1 else \"MISSING\")'")


def shovel_same(name, keys):
    return ' && '.join(f'[ "$({shovel(name, k)})" = \'{_json.dumps(v)}\' ]' for k, v in
                       [(k, [p for p in SHOVEL["parameters"] if p["name"] == name][0]["value"][k]) for k in keys])


# 6: 소비만 하는 사용자의 권한 정규식
PERMCHK = r'''import re, shlex, sys
line = [l for l in open(sys.argv[1]).read().splitlines() if l.strip() and not l.strip().startswith('#')]
t = shlex.split(line[0]) if len(line) == 1 else []
if t[:1] == ['sudo']:
    t = t[1:]
if t[:2] != ['rabbitmqctl', 'set_permissions']:
    sys.exit(1)
t, vh, rest = t[2:], None, []
i = 0
while i < len(t):
    if t[i] in ('-p', '--vhost'):
        vh = t[i + 1]; i += 2
    elif t[i].startswith('--vhost='):
        vh = t[i].split('=', 1)[1]; i += 1
    else:
        rest.append(t[i]); i += 1
if vh != '/shop' or len(rest) != 4 or rest[0] != 'report':
    sys.exit(1)
pat = lambda s: '^$' if s == '' else s
conf, write, read = (pat(x) for x in rest[1:])
names = ['report.daily', 'report.weekly', 'orders.paid', 'reports.daily', 'myreport.daily', 'amq.default', 'amq.gen-x1y2', 'report.dlx']
try:
    if any(re.search(conf, n) or re.search(write, n) for n in names):
        sys.exit(1)
    ok = all(re.search(read, n) for n in ['report.daily', 'report.weekly', 'report.dlx']) and not any(re.search(read, n) for n in ['orders.paid', 'reports.daily', 'myreport.daily', 'amq.default', 'amq.gen-x1y2'])
except re.error:
    sys.exit(1)
sys.exit(0 if ok else 1)
'''
S6 = PREP + '; ' + put(f'{R}/permissions.txt', 'Listing permissions for vhost "/shop" ...\nuser\tconfigure\twrite\tread\nadmin\t.*\t.*\t.*\nshop-app\t^shop\\.\t^shop\\.\t^shop\\.\n')

b = SetBuilder(1205, 'RabbitMQ 운영 손연습 2: prefetch 로 정해지는 상한, 실제로 걸리는 정책, 길이 상한을 넘을 때, 맨 앞에서만 지워지는 TTL, 큐 옮기기, 소비만 하는 권한',
               '퀴즈 66 과 실습 1012 에서 다룬 RabbitMQ 를 설정 쪽에서 더 들어갑니다. 이 실습 환경에는 RabbitMQ 가 없어서 rabbitmqctl 출력과 정의 파일(definitions.json)을 읽고 고치고, 권한 명령을 직접 씁니다.',
               'linux', '메시지 큐', 149, 116, '🐇',
               [{"title": "RabbitMQ: Consumer Prefetch", "url": "https://www.rabbitmq.com/docs/consumer-prefetch"},
                {"title": "RabbitMQ: Policies", "url": "https://www.rabbitmq.com/docs/policies"},
                {"title": "RabbitMQ: Queue Length Limit", "url": "https://www.rabbitmq.com/docs/maxlength"},
                {"title": "RabbitMQ: Time-To-Live and Expiration", "url": "https://www.rabbitmq.com/docs/ttl"},
                {"title": "RabbitMQ: Dynamic Shovels", "url": "https://www.rabbitmq.com/docs/shovel-dynamic"},
                {"title": "RabbitMQ: Access Control", "url": "https://www.rabbitmq.com/docs/access-control"}], 1205)
b.use_case = 'RabbitMQ 큐에 정책·길이 상한·TTL 을 걸거나 큐를 옮기고 사용자 권한을 줄 때, 실제로 어떻게 동작할지 미리 따질 수 있어요.'

# 1
b.nt('prefetch 로 정해지는 ack 대기 상한',
     f'`rabbitmqctl list_consumers queue_name channel_pid consumer_tag ack_required prefetch_count active arguments` 결과가 `{R}/consumers.txt` 에 있습니다. '
     'prefetch_count 는 그 소비자가 처리 확인(ack) 없이 한 번에 들고 있을 수 있는 메시지 수이고, 0 은 제한이 없다는 뜻입니다. ack_required 가 false 인 소비자는 받는 즉시 처리 끝으로 치므로 ack 대기 메시지를 들고 있지 않습니다.\n\n'
     '- `invoice.process` 큐에서 동시에 ack 를 기다릴 수 있는 메시지 수의 최댓값을 `/tmp/prefetch.txt` 첫 줄에\n'
     '- ack 가 필요한데 prefetch 제한이 없는 소비자가 붙은 큐 이름을 둘째 줄에 쓰세요.',
     '처음 두 줄은 안내와 칸 이름입니다. 큐 이름과 ack_required 로 거른 뒤 prefetch_count 를 더해 보세요.',
     f"awk -F'\\t' 'NR>2 && $1==\"invoice.process\" && $4==\"true\" {{s+=$5}} END {{print s}}' {R}/consumers.txt > /tmp/prefetch.txt\n"
     f"awk -F'\\t' 'NR>2 && $4==\"true\" && $5==0 {{print $1}}' {R}/consumers.txt | sort -u >> /tmp/prefetch.txt\ncat /tmp/prefetch.txt\n\n"
     "# 큐의 messages_unacknowledged 는 이 합을 넘지 못한다. prefetch 가 0(무제한)인 소비자는 큐의 메시지를 한꺼번에 가져가 메모리를 쓰고, 다른 소비자는 논다.\n"
     "# 처리 시간이 길면 작게(1~10), 짧고 많으면 크게(수십~수백) 잡는다. autoAck(ack_required=false)는 빠르지만 소비자가 죽으면 들고 있던 메시지를 잃는다",
     S1,
     [chk('/tmp/prefetch.txt 가 두 줄이다', '[ "$(grep -c . /tmp/prefetch.txt)" = 2 ]'),
      chk('ack 대기 상한이 맞다', first_line('/tmp/prefetch.txt', 1)),
      chk('제한 없는 소비자가 붙은 큐가 맞다', first_line('/tmp/prefetch.txt', 2))])

# 2
b.nt('정책 여러 개 중 실제로 걸리는 정책',
     f'`rabbitmqctl list_policies` 결과가 `{R}/policies.txt`, 큐 목록이 `{R}/queues.txt` 에 있습니다. 큐 하나에는 정책이 **하나만** 걸립니다. '
     'pattern(정규식)이 큐 이름에 맞고 apply-to 가 큐를 포함하는(`queues` 나 `all`) 정책 가운데 priority 가 가장 큰 것이 걸립니다.\n\n'
     '큐마다 실제로 걸리는 정책 이름을 `큐 정책` 꼴로 한 줄에 하나씩 `/tmp/policy.txt` 에 쓰세요(예: `mail.send ttl-all`).',
     'pattern 은 앞뒤를 고정하지 않으면 이름 **가운데**에 있어도 맞습니다(`^` 는 시작, `$` 는 끝). apply-to 가 exchanges 인 정책은 큐에 걸리지 않습니다. `grep -E` 로 패턴을 큐 이름에 하나씩 대어 볼 수 있습니다.',
     f"cat {R}/policies.txt\nfor q in $(sed 1,3d {R}/queues.txt); do\n"
     f"  p=$(awk -F'\\t' 'NR>2 && ($4==\"queues\" || $4==\"all\") {{print $6, $2, $3}}' {R}/policies.txt | sort -rn | while read -r pri name pat; do echo \"$q\" | grep -qE \"$pat\" && {{ echo $name; break; }}; done)\n"
     "  echo \"$q ${p:--}\"\ndone > /tmp/policy.txt\ncat /tmp/policy.txt\n\n"
     "# 정책은 합쳐지지 않는다. 우선순위가 높은 정책이 걸리면 낮은 정책의 설정(TTL·DLX)은 모두 빠진다. 필요한 키를 높은 정책에도 함께 넣는다.\n"
     "# 우선순위가 같은 정책이 둘 다 맞으면 어느 쪽이 걸릴지 정해지지 않는다. 실제로 걸린 정책은 rabbitmqctl list_queues name policy 로 확인한다",
     S2,
     [chk('/tmp/policy.txt 를 썼다', '[ -s /tmp/policy.txt ]'),
      chk('큐마다 걸리는 정책이 맞다',
          '[ -s /var/tmp/.lab_answer ] && [ "$(grep . /tmp/policy.txt | tr -s " \\t" " " | sed "s/^ //; s/ $//" | sort | tr "\\n" "|")" = "$(sort /var/tmp/.lab_answer | tr "\\n" "|")" ]')])

# 3
b.nt('길이 상한을 넘었을 때 무엇이 남나',
     f'점검 때문에 두 소비자를 멈춘 사이 생산자는 계속 보냈습니다. 큐 정의는 `{R}/definitions.json`, 생산자 기록은 `{R}/publisher.log` 에 있습니다. 두 큐는 처음에 비어 있었습니다. '
     '`x-max-length` 는 큐에 둘 수 있는 메시지 수 상한이고, `x-overflow` 는 넘쳤을 때의 동작입니다. 따로 정하지 않으면 `drop-head` 로 동작합니다.\n\n'
     '소비자를 다시 켰을 때 `sms.send` 에서 처음 받는 message_id 를 `/tmp/overflow.txt` 첫 줄에, `pay.request` 에서 처음 받는 message_id 를 둘째 줄에, '
     '`pay.request` 에 보냈지만 큐에 들어가지 못한 메시지 수를 셋째 줄에 쓰세요.',
     '`drop-head` 는 넘치면 맨 앞(가장 오래된) 메시지를 버리고 새 메시지를 받습니다. `reject-publish` 는 새 메시지를 거절하고 이미 있는 것은 둡니다. 큐마다 보낸 수를 세어 상한과 비교하세요.',
     f"python3 -m json.tool {R}/definitions.json\ns=$(grep -c 'queue=sms.send' {R}/publisher.log); p=$(grep -c 'queue=pay.request' {R}/publisher.log)\n"
     f"ns=$(python3 -c 'import json; print(json.load(open(\"{R}/definitions.json\"))[\"queues\"][0][\"arguments\"][\"x-max-length\"])')\n"
     f"np=$(python3 -c 'import json; print(json.load(open(\"{R}/definitions.json\"))[\"queues\"][1][\"arguments\"][\"x-max-length\"])')\n"
     "printf 'sms-%05d\\npay-%05d\\n%d\\n' $(( s - ns + 1 )) 1 $(( p - np )) > /tmp/overflow.txt\ncat /tmp/overflow.txt\n\n"
     "# drop-head 는 오래된 메시지를 조용히 버린다(DLX 가 있으면 그쪽으로 간다). 문자처럼 최신이 중요한 큐에 맞다.\n"
     "# reject-publish 는 새 메시지를 거절하고, 생산자가 publisher confirm 을 켰다면 nack 을 받아 다시 보내거나 알릴 수 있다. 결제처럼 잃으면 안 되는 큐에 맞다",
     S3,
     [chk('/tmp/overflow.txt 가 세 줄이다', '[ "$(grep -c . /tmp/overflow.txt)" = 3 ]'),
      chk('sms.send 의 첫 메시지가 맞다', first_line('/tmp/overflow.txt', 1)),
      chk('pay.request 의 첫 메시지가 맞다', first_line('/tmp/overflow.txt', 2)),
      chk('들어가지 못한 수가 맞다', first_line('/tmp/overflow.txt', 3))])

# 4
b.nt('만료된 메시지가 큐에 남아 있는 이유',
     f'알림 큐 `notify` 는 큐 단위 TTL 없이, 생산자가 메시지마다 `expiration`(밀리초)을 붙여 보냅니다. 큐의 메시지 목록(맨 위가 큐의 맨 앞)과 지금 시각이 `{R}/notify.txt` 에 있습니다. '
     '메시지별 TTL 은 만료된 메시지가 **큐의 맨 앞에 왔을 때만** 버려집니다. 맨 앞의 메시지가 아직 살아 있으면 그 뒤의 만료된 메시지는 큐에 남아 메시지 수에 잡힙니다.\n\n'
     '지금 `rabbitmqctl list_queues name messages` 가 보여 줄 `notify` 의 메시지 수를 `/tmp/ttl.txt` 첫 줄에, 그중 이미 만료됐지만 남아 있는 메시지 수를 둘째 줄에 쓰세요. '
     '만료 시각은 published_at 에 expiration 을 더한 시각이고, 그 시각이 지금과 같거나 지났으면 만료입니다.',
     '맨 위부터 차례로 보세요.',
     f"cat {R}/notify.txt\nawk -F'\\t' 'NR==1 {{split($0, a, \"지금 시각 \"); split(substr(a[2], 1, 8), t, \":\"); now=t[1]*3600+t[2]*60+t[3]; next}}\n"
     "NR==2 {next}\n{split($2, t, \":\"); end = t[1]*3600+t[2]*60+t[3] + int($3/1000); dead = (end <= now)\n"
     " if (!blocked && dead) next; blocked=1; n++; if (dead) s++}\nEND {print n; print s+0}' " + f"{R}/notify.txt > /tmp/ttl.txt\ncat /tmp/ttl.txt\n\n"
     "# 큐 단위 TTL(x-message-ttl)은 모든 메시지의 기간이 같아 만료 순서가 큐 순서와 같으므로 바로 지워진다.\n"
     "# 메시지마다 기간이 다르면 짧은 메시지가 긴 메시지 뒤에 막혀 메모리·디스크를 계속 쓴다. 기간별로 큐를 나누거나 큐 단위 TTL 을 쓴다",
     S4,
     [chk('/tmp/ttl.txt 가 두 줄이다', '[ "$(grep -c . /tmp/ttl.txt)" = 2 ]'),
      chk('보이는 메시지 수가 맞다', first_line('/tmp/ttl.txt', 1)),
      chk('만료됐지만 남은 수가 맞다', first_line('/tmp/ttl.txt', 2))])

# 5
b.nt('쌓인 메시지만 옮기고 끝나는 shovel',
     f'옛 클러스터의 `orders.legacy` 큐에 남은 메시지를 새 클러스터로 옮기려고 shovel `move-orders` 를 정의 파일 `{R}/definitions.json` 에 적어 두었습니다. 넣기 전에 두 가지를 고치세요.\n\n'
     '- 옮기는 도중 어느 쪽이 죽어도 메시지를 잃지 않게: 새 클러스터가 받았다고 확인해 준 뒤에 원래 큐에서 ack 하도록 `ack-mode` 를 `on-confirm` 으로\n'
     '- 지금 쌓인 만큼만 옮기고 shovel 이 스스로 멈추게: `src-delete-after` 를 `queue-length` 로\n\n'
     '`audit-copy` shovel 과 다른 설정은 그대로 두고, 파일은 올바른 JSON 이어야 합니다.',
     '`ack-mode` 의 값은 `on-confirm`·`on-publish`·`no-ack` 세 가지이고, `no-ack` 은 원래 큐에서 꺼내자마자 처리 끝으로 칩니다. 값을 바꾼 뒤 `python3 -m json.tool 파일` 로 JSON 이 맞는지 확인하세요.',
     f"python3 -c '\nimport json\nf = \"{R}/definitions.json\"\nd = json.load(open(f))\nfor p in d[\"parameters\"]:\n    if p[\"name\"] == \"move-orders\":\n"
     "        p[\"value\"][\"ack-mode\"] = \"on-confirm\"\n        p[\"value\"][\"src-delete-after\"] = \"queue-length\"\njson.dump(d, open(f, \"w\"), indent=2)\n'\n"
     f"python3 -m json.tool {R}/definitions.json\n\n"
     "# on-publish 는 새 클러스터로 보낸 직후 ack 하므로 그 사이 장애에 잃을 수 있다. on-confirm 은 가장 느리지만 잃지 않는다.\n"
     "# 실제로는 rabbitmqctl set_parameter shovel move-orders '{...}' 로 넣고, rabbitmqctl shovel_status 로 진행을 본다",
     S5,
     [chk('파일이 올바른 JSON 이다', f'python3 -m json.tool {R}/definitions.json > /dev/null'),
      chk('move-orders 가 확인 뒤에 ack 한다', f'[ "$({shovel("move-orders", "ack-mode")})" = \'"on-confirm"\' ]'),
      chk('move-orders 가 쌓인 만큼만 옮기고 멈춘다', f'[ "$({shovel("move-orders", "src-delete-after")})" = \'"queue-length"\' ]'),
      chk('move-orders 의 다른 설정은 그대로다', shovel_same('move-orders', ['src-uri', 'src-queue', 'dest-uri', 'dest-queue', 'src-protocol', 'dest-protocol'])),
      chk('audit-copy 는 그대로다', shovel_same('audit-copy', ['src-queue', 'dest-uri', 'dest-queue', 'ack-mode', 'src-delete-after']))])

# 6
b.nt('소비만 하는 사용자 권한',
     f'리포트 서비스 계정 `report` 에 vhost `/shop` 권한을 줍니다. 이 계정은 이름이 `report.` 으로 시작하는 큐에서 메시지를 **받기만** 합니다. 큐·exchange 를 만들거나 지우기(configure), 보내기(write)는 어디에도 못 해야 합니다. '
     f'지금 권한은 `{R}/permissions.txt` 에 있습니다.\n\n'
     '권한은 `rabbitmqctl set_permissions -p vhost 사용자 configure정규식 write정규식 read정규식` 로 주고, 정규식이 맞는 이름의 큐·exchange 에만 그 일을 허락합니다. '
     '이 계정에 줄 명령 한 줄을 `/tmp/perm.sh` 에 쓰세요(실행은 하지 않습니다).',
     '정규식은 이름 가운데에 맞아도 허락됩니다. 아무것도 허락하지 않으려면 빈 문자열만 맞는 `^$` 를 씁니다. 셸이 `^`·`$`·`.` 를 건드리지 않게 정규식을 작은따옴표로 감싸고, `.` 은 아무 글자나 뜻하므로 점 자체는 `\\.` 으로 씁니다.',
     f"cat {R}/permissions.txt\necho \"rabbitmqctl set_permissions -p /shop report '^$' '^$' '^report\\..*'\" > /tmp/perm.sh\ncat /tmp/perm.sh\n\n"
     "# 큐에서 받기(basic.consume)는 그 큐의 read 권한만 있으면 된다. 보내기는 exchange 의 write, 큐 선언은 configure 가 필요하다.\n"
     "# 'report' 처럼 고정하지 않은 정규식은 myreport.daily 같은 이름에도 맞는다. 계정마다 필요한 일만 허락한다",
     S6,
     joined('/tmp/perm.sh', [
         chk('/tmp/perm.sh 를 썼다', '[ -s /tmp/perm.sh ]'),
         chk('주석이 아닌 명령이 한 줄이다', '[ "$(grep -cvE "^[[:space:]]*(#|$)" /tmp/perm.sh)" = 1 ]'),
         chk('/shop 의 report 에게 report. 큐 받기만 허락한다', f'echo {base64.b64encode(PERMCHK.encode()).decode()} | base64 -d > /var/tmp/.permchk.py && python3 /var/tmp/.permchk.py /tmp/perm.sh')]))

b.choice('다른 클러스터의 exchange 메시지를 받기',
         '데이터센터 두 곳에 RabbitMQ 클러스터가 따로 있습니다. 원격 클러스터의 `events` exchange 에 발행된 메시지를 이쪽 클러스터의 같은 이름 exchange 에서도 받게 하고, '
         '정책 하나로 이름이 맞는 exchange 여럿에 한꺼번에 걸고 싶습니다. 알맞은 것은?',
         '정책으로 업스트림(원격 클러스터)을 지정하는 플러그인입니다.',
         ['federation 플러그인으로 업스트림을 정하고 정책으로 exchange 에 건다',
          'shovel 하나로 두 exchange 를 잇고 정책 패턴으로 여러 개에 퍼뜨린다',
          '두 클러스터의 노드를 join_cluster 로 한 클러스터로 묶어 버린다',
          'exchange 를 쿼럼 큐로 바꿔 두 데이터센터에 복제본을 나눠 둔다'], 0,
         'federation 은 업스트림을 정의해 두고 `federation-upstream-set` 같은 정책으로 이름이 맞는 exchange·큐에 한꺼번에 겁니다. shovel 은 정의 하나가 출발지 하나와 도착지 하나를 잇는 방식이라 정책 패턴으로 퍼지지 않습니다. '
         '클러스터는 지연이 낮은 한 곳 안에서 묶는 것이 원칙이라 데이터센터를 넘어 join_cluster 하지 않고, exchange 는 큐가 아니라 쿼럼 큐로 바꿀 수 없습니다.')

b.fill('넘치면 생산자에게 거절 알리기',
       '결제 요청 큐가 상한을 넘으면 오래된 요청을 버리지 말고, 새로 오는 요청을 거절해 생산자가 confirm 으로 nack 을 받게 하려 합니다. 정책 정의의 빈칸을 고르세요.',
       '넘칠 때의 동작 이름입니다. 지정하지 않을 때의 기본값과 반대 방향입니다.',
       'rabbitmqctl set_policy pay-limit "^pay\\." \'{"max-length":10000,"overflow":"{0}"}\' --apply-to queues',
       ['reject-publish', 'drop-head', 'reject', 'dead-letter'], [0],
       '`reject-publish` 는 상한에 닿으면 새 메시지를 버리고, confirm 을 켠 생산자에게 nack 을 보냅니다. 기본값 `drop-head` 는 맨 앞(가장 오래된) 메시지를 버립니다. '
       '`reject`·`dead-letter` 라는 값은 없습니다. 거절한 메시지를 DLX 로도 보내려면 `reject-publish-dlx` 를 씁니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# 넷째 칸이 ack_required, 다섯째 칸이 prefetch_count 다
grep invoice.process /srv/rabbit/consumers.txt

# ack_required 가 true 인 줄의 prefetch 만 더한다. 여러 줄이면 $(( 20 + 30 )) 처럼 모두 적는다
echo $(( 20 )) > /tmp/prefetch.txt

# 전체에서 ack_required 가 true 인데 prefetch 가 0 인 줄을 찾는다
cut -f1,4,5 /srv/rabbit/consumers.txt
echo 'sms.send' >> /tmp/prefetch.txt
cat /tmp/prefetch.txt

# 큐의 messages_unacknowledged 는 이 합을 넘지 못한다. prefetch 가 0(무제한)인 소비자는 큐의 메시지를 한꺼번에 가져가 메모리를 쓰고, 다른 소비자는 논다.
# 처리 시간이 길면 작게(1~10), 짧고 많으면 크게(수십~수백) 잡는다. autoAck(ack_required=false)는 빠르지만 소비자가 죽으면 들고 있던 메시지를 잃는다''',
    2: EX + '''cat /srv/rabbit/policies.txt /srv/rabbit/queues.txt

# 큐마다 이렇게 고른다.
# 1. apply-to 가 exchanges 인 정책은 뺀다
# 2. pattern 이 이름에 맞는 정책만 남긴다. ^ 는 이름의 처음, $ 는 끝이다. 둘 다 없으면 가운데에 들어 있어도 맞는다
# 3. 남은 것 가운데 priority(맨 끝 칸)가 가장 큰 것을 적는다

cat > /tmp/policy.txt <<'EOF'
orders.created orders-dlx
orders.paid orders-dlx
audit.archive ttl-all
old-orders.archive orders-dlx
reorders.batch orders-dlx
mail.send ttl-all
EOF

# 정책은 합쳐지지 않는다. 우선순위가 높은 정책이 걸리면 낮은 정책의 설정(TTL·DLX)은 모두 빠진다. 필요한 키를 높은 정책에도 함께 넣는다.
# 우선순위가 같은 정책이 둘 다 맞으면 어느 쪽이 걸릴지 정해지지 않는다. 실제로 걸린 정책은 rabbitmqctl list_queues name policy 로 확인한다''',
    3: EX + '''# 큐마다 상한(x-max-length)과 넘쳤을 때의 동작(x-overflow), 그리고 보낸 수를 본다
cat /srv/rabbit/definitions.json
grep -c queue=sms.send /srv/rabbit/publisher.log
grep -c queue=pay.request /srv/rabbit/publisher.log

# sms.send 는 정한 것이 없으니 오래된 것부터 버린다(drop-head). 맨 뒤 100건만 남으니 120 - 100 + 1 번째가 처음이다
# pay.request 는 새 메시지를 거절한다. 1번부터 100건이 남고, 못 들어간 수는 208 - 100 다
cat > /tmp/overflow.txt <<'EOF'
sms-00021
pay-00001
108
EOF

# drop-head 는 오래된 메시지를 조용히 버린다(DLX 가 있으면 그쪽으로 간다). 문자처럼 최신이 중요한 큐에 맞다.
# reject-publish 는 새 메시지를 거절하고, 생산자가 publisher confirm 을 켰다면 nack 을 받아 다시 보내거나 알릴 수 있다. 결제처럼 잃으면 안 되는 큐에 맞다''',
    4: EX + '''# published_at 에 expiration_ms 를 더한 시각이 지금보다 뒤면 살아 있다(60000 은 1분, 600000 은 10분, 3600000 은 1시간, 86400000 은 하루)
cat /srv/rabbit/notify.txt

# 맨 앞부터 보면 position 3 이 처음으로 살아 있다. 그 앞은 이미 버려졌고, 3 부터는 모두 큐에 남아 있다.
# 남은 것 가운데 만료된 것은 position 5, 7, 8, 9 이다
cat > /tmp/ttl.txt <<'EOF'
9
4
EOF

# 큐 단위 TTL(x-message-ttl)은 모든 메시지의 기간이 같아 만료 순서가 큐 순서와 같으므로 바로 지워진다.
# 메시지마다 기간이 다르면 짧은 메시지가 긴 메시지 뒤에 막혀 메모리·디스크를 계속 쓴다. 기간별로 큐를 나누거나 큐 단위 TTL 을 쓴다''',
    5: '''# audit-copy 에도 같은 이름의 칸이 있다. orders.legacy 를 옮기는 move-orders 쪽만 고친다
```edit /srv/rabbit/definitions.json
         "dest-queue": "orders.legacy",
-        "ack-mode": "no-ack",
-        "src-delete-after": "never"
+        "ack-mode": "on-confirm",
+        "src-delete-after": "queue-length"
       },
```

python3 -m json.tool /srv/rabbit/definitions.json

# on-publish 는 새 클러스터로 보낸 직후 ack 하므로 그 사이 장애에 잃을 수 있다. on-confirm 은 가장 느리지만 잃지 않는다.
# 실제로는 rabbitmqctl set_parameter shovel move-orders '{...}' 로 넣고, rabbitmqctl shovel_status 로 진행을 본다''',
})

if __name__ == '__main__':
    preview(b)
