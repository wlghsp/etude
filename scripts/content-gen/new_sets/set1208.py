import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1208: 메시지 큐 단원 149(RabbitMQ 와 Redis 큐 운영) 실습 — 진짜 Redis Stream 장애. 1205 뒤에 둔다.
# 근거: 2026-12-15 미들웨어 나누기 뒤 메시지 큐 실습 비율이 낮다. 백로그 gap_middleware.md C3(Redis 문제 해결 상황집)의 스트림 쪽.
#   1040 은 Stream 의 "정상 운영"(그룹 시작 위치·lag·되돌리기·DLQ·안전한 정리)이고, 장애 상황을 진짜로 겪는 세트는 없다.
# 샌드박스 linux: 이미지의 진짜 redis-server(6.0)를 6398 포트에 띄운다. 6.2 이상 명령(XAUTOCLAIM, XADD 의 MINID·<ms>-* ID, XINFO 의 entries-added·lag)은
#   풀이에 쓰지 않는다. 값은 실행마다 무작위이고 정답은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다).
# 비교한 세트: 1040(그룹 시작 0/$, lag 세기, SETID 되돌리기, 전달 횟수로 DLQ, MAXLEN 으로 안전하게 정리), 1053(List 작업 큐·Pub/Sub·LTRIM·지연 큐),
#   1203(같은 그룹 나눠 받기·다시 읽는 로그·ack 시점·event_id 중복 거르기), 964(DB 분야: 죽은 작업자의 pending 을 XCLAIM),
#   527·563·564(Redis 캐시·보안·복제). 새 각도: 생산자의 MAXLEN 이 느린 그룹의 미처리 메시지를 지운 규모, DELCONSUMER 가 pending 을 함께 지우는 함정,
#   0 으로만 읽어 새 메시지를 못 받는 작업자, 이벤트 시각을 ID 로 써서 거부되는 XADD, 정리 작업이 스트림 키에 건 만료(NOGROUP).

R = "redis-cli -p 6398"


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


COMMON = r'''set -e
cd /
R="redis-cli -p 6398"
rm -rf /srv/lab /tmp/*.txt /var/tmp/.lab_*; mkdir -p /srv/lab
redis-cli -p 6398 shutdown nosave >/dev/null 2>&1 || true
redis-server --port 6398 --save "" --appendonly no --daemonize yes >/dev/null
for i in $(seq 1 40); do $R ping 2>/dev/null | grep -q PONG && break; sleep 0.25; done
$R FLUSHALL >/dev/null
'''


def setup(body):
    return put('/var/tmp/.s.sh', COMMON + body) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


IDS = "grep -E '^[0-9]+-[0-9]+$'"
NORM = "sed 's/[[:space:]][[:space:]]*/ /g; s/^ //; s/ $//' | grep ."

# 1: 생산자의 MAXLEN 이 느린 그룹이 아직 읽지 않은 메시지를 지웠다
S1 = setup(r'''N=$(( 220 + RANDOM % 81 )); case $(( RANDOM % 3 )) in 0) M=100;; 1) M=120;; *) M=150;; esac
CUT=$(( N - M ))                     # 이 번호까지는 잘려 나갔다
hi=$(( M - 10 )); [ $hi -gt $(( CUT - 5 )) ] && hi=$(( CUT - 5 ))
A=$(( 20 + RANDOM % (hi - 19) ))     # stats 가 멈춘 위치
if [ $(( RANDOM % 2 )) = 0 ]; then B=$(( CUT - 30 + RANDOM % 28 )); else B=$(( CUT + 3 + RANDOM % (M - 23) )); fi   # audit 가 멈춘 위치
add() { awk -v s=$1 -v e=$2 -v m=$M 'BEGIN{for(i=s;i<=e;i++) printf "XADD orders MAXLEN %d * seq %d order_id o%d\n", m, i, 500000+i*7}' | $R >/dev/null; }
grab() { $R XREADGROUP GROUP $1 $1-1 COUNT 100000 STREAMS orders '>' | grep -E '^[0-9]+-[0-9]+$' | while read id; do echo "XACK orders $1 $id"; done | $R >/dev/null; }
$R XGROUP CREATE orders mail '$' MKSTREAM >/dev/null; $R XGROUP CREATE orders stats '$' >/dev/null; $R XGROUP CREATE orders audit '$' >/dev/null
if [ $A -lt $B ]; then add 1 $A; grab stats; add $(( A + 1 )) $B; grab audit; add $(( B + 1 )) $N
else add 1 $B; grab audit; add $(( B + 1 )) $A; grab stats; add $(( A + 1 )) $N; fi
grab mail
mkdir -p /srv/lab/logs
for g in mail:$N stats:$A audit:$B; do n=${g%%:*}; s=${g#*:}
  for k in 2 1 0; do printf '2026-12-15 08:%02d:%02d %s-1 processed seq=%d, ack ok\n' $(( (s - k) * 10 / 60 )) $(( (s - k) * 10 % 60 )) $n $(( s - k )); done > /srv/lab/logs/$n.log
done
cat > /srv/lab/producer.sh <<EOF
#!/bin/sh
# 주문 이벤트 생산자 (요약). 메모리를 아끼려고 스트림 길이를 $M 개로 묶어 둔다.
# seq 는 생산자가 1부터 하나씩 늘리는 번호다.
redis-cli -p 6398 XADD orders MAXLEN $M '*' seq "\$SEQ" order_id "\$ORDER_ID"
EOF
: > /var/tmp/.lab_answer
[ $A -lt $CUT ] && echo "stats $(( CUT - A ))" >> /var/tmp/.lab_answer
[ $B -lt $CUT ] && echo "audit $(( CUT - B ))" >> /var/tmp/.lab_answer
$R XLEN orders > /var/tmp/.lab_len; $R XINFO GROUPS orders > /var/tmp/.lab_groups   # 채점: 스트림 길이와 세 그룹(last-delivered-id·pending 등)이 그대로인지
true
''')

# 2: 재시작마다 새 이름으로 붙은 소비자들. pending 이 있는 소비자는 지우면 안 된다
S2 = setup(r'''N=$(( 60 + RANDOM % 21 ))
for i in $(seq 1 $N); do echo "XADD orders * order_id o$(( 1000 + RANDOM % 9000 ))$i"; done | $R >/dev/null
$R XGROUP CREATE orders mail 0 >/dev/null
keep=0; drop=0
for c in $(seq 1 7); do
  name="w-$(head -c 3 /dev/urandom | od -An -tx1 | tr -d ' \n')"
  ids=$($R XREADGROUP GROUP mail "$name" COUNT $(( 3 + RANDOM % 4 )) STREAMS orders '>' | grep -E '^[0-9]+-[0-9]+$')
  if [ $c -le 2 ] || { [ $c -le 5 ] && [ $(( RANDOM % 2 )) = 0 ]; }; then
    # 처리 도중 죽은 작업자: 앞의 몇 개만 ack 하고 나머지는 pending 으로 남았다
    for id in $(echo "$ids" | head -n 2); do $R XACK orders mail "$id" >/dev/null; done; keep=$(( keep + 1 ))
  else
    for id in $ids; do $R XACK orders mail "$id" >/dev/null; done; drop=$(( drop + 1 ))
  fi
done
ids=$($R XREADGROUP GROUP mail w-live COUNT 1000 STREAMS orders '>' | grep -E '^[0-9]+-[0-9]+$')
for id in $(echo "$ids" | head -n -2); do $R XACK orders mail "$id" >/dev/null; done
$R XPENDING orders mail - + 1000 | grep -E '^[0-9]+-[0-9]+$' | sort > /var/tmp/.lab_pending
''')

# 3: 0 으로만 읽어서 새 메시지를 하나도 받지 못하는 작업자
WORKER = r'''#!/bin/sh
# mail 그룹 작업자: 10개씩 받아 보내고(sent.log 에 ID 를 남긴다) 처리 확인(ack)한다. 더 받을 것이 없으면 끝난다.
R="redis-cli -p 6398"
while :; do
  ids=$($R XREADGROUP GROUP mail w1 COUNT 10 STREAMS orders 0 | grep -E '^[0-9]+-[0-9]+$')
  [ -z "$ids" ] && break
  for id in $ids; do
    echo "$id" >> /srv/lab/sent.log
    $R XACK orders mail "$id" >/dev/null
  done
done
'''
S3 = setup(r'''N=$(( 25 + RANDOM % 16 ))
for i in $(seq 1 $N); do echo "XADD orders * order_id o$(( 1000 + RANDOM % 9000 ))$i"; done | $R >/dev/null
$R XGROUP CREATE orders mail 0 >/dev/null
''' + put('/srv/lab/worker.sh', WORKER) + r'''
chmod +x /srv/lab/worker.sh; : > /srv/lab/sent.log
sh /srv/lab/worker.sh
''')
RUNW = (f"{R} XGROUP DESTROY orders mail >/dev/null; {R} XGROUP CREATE orders mail 0 >/dev/null; rm -f /srv/lab/sent.log; "
        "timeout 10 sh /srv/lab/worker.sh >/dev/null 2>&1; ")

# 4: 이벤트 시각을 ID 로 써서 늦게 온 이벤트가 거부되는 생산자
PRODUCER = r'''#!/bin/sh
# 주문 이벤트를 orders 스트림에 넣는다. 다시 돌려도 되게 먼저 비운다.
R="redis-cli -p 6398"
$R DEL orders >/dev/null
while read ts oid; do
  $R XADD orders "$ts-0" order_id "$oid" ts "$ts"
done < /srv/lab/incoming.txt
'''
S4 = setup(r'''python3 - <<'EOF'
import random
while True:
    n = random.randint(20, 28); t = 1765760400000 + random.randint(0, 10**6) * 1000; rows = []
    for i in range(n):
        t += random.randint(200, 3000); rows.append([t, f'o{random.randint(1000, 9999)}{i}'])
    late = random.sample(range(3, n), 3)
    for i in late[:2]: rows[i][0] = rows[i - 1][0] - random.randint(500, 4000)   # 늦게 도착한 이벤트
    d = late[2]; rows[d][0] = rows[d - 1][0]                                       # 같은 밀리초의 이벤트
    if len({r[0] for r in rows}) < n: break
open('/srv/lab/incoming.txt', 'w').write(''.join(f'{a} {b}\n' for a, b in rows))
EOF
''' + put('/srv/lab/producer.sh', PRODUCER) + r'''
chmod +x /srv/lab/producer.sh
sh /srv/lab/producer.sh > /srv/lab/producer.out 2>&1
''')
RUNP = "timeout 10 sh /srv/lab/producer.sh >/dev/null 2>&1; "
PAIRS = f"{R} XRANGE orders - + | paste - - - - - | awk -F'\\t' '{{v[$2]=$3; v[$4]=$5; print v[\"order_id\"], v[\"ts\"]}}'"

# 5: 정리 작업이 스트림 키에도 만료를 걸어, payments 가 사라졌다 다시 생기며 그룹을 잃었다
CLEANUP = r'''#!/bin/sh
# 매일 새벽 도는 정리 작업: 만료 시간이 없는 키에 하루짜리 만료를 건다(캐시가 끝없이 쌓이지 않게).
R="redis-cli -p 6398"
for k in $($R --scan); do
  [ "$($R TTL "$k")" = -1 ] && $R EXPIRE "$k" 86400 >/dev/null
done
true
'''
S5 = setup(put('/srv/lab/cleanup.sh', CLEANUP) + r'''
chmod +x /srv/lab/cleanup.sh
for s in orders:mail payments:billing shipments:tracker; do k=${s%%:*}; g=${s#*:}
  for i in $(seq 1 $(( 15 + RANDOM % 10 ))); do echo "XADD $k * id $k-$i"; done | $R >/dev/null
  $R XGROUP CREATE $k $g 0 >/dev/null
  $R XREADGROUP GROUP $g ${g}-1 COUNT 1000 STREAMS $k '>' | grep -E '^[0-9]+-[0-9]+$' | while read id; do echo "XACK $k $g $id"; done | $R >/dev/null
done
for i in $(seq 1 20); do $R SET cache:user:$i "{\"name\":\"user$i\"}" >/dev/null; done
sh /srv/lab/cleanup.sh
# 어제 payments 키가 만료로 사라졌고, 생산자가 새 이벤트를 넣으며 그룹 없이 다시 생겼다
$R DEL payments >/dev/null
for i in $(seq 1 $(( 4 + RANDOM % 5 ))); do $R XADD payments '*' id payments-new-$i >/dev/null; done
for i in $(seq 1 20); do $R PERSIST cache:user:$i >/dev/null; done
cat > /srv/lab/billing.log <<'EOF'
2026-12-15 04:00:12 INFO  billing-1 processed payments 1764-0
2026-12-15 04:00:41 ERROR billing-1 NOGROUP No such key 'payments' or consumer group 'billing' in XREADGROUP with GROUP option
2026-12-15 04:00:42 ERROR billing-1 NOGROUP No such key 'payments' or consumer group 'billing' in XREADGROUP with GROUP option
2026-12-15 04:00:43 ERROR billing-1 NOGROUP No such key 'payments' or consumer group 'billing' in XREADGROUP with GROUP option
EOF
for k in orders shipments payments; do echo "$k $($R XLEN $k)"; done > /var/tmp/.lab_len
''')
RUNC = f"for k in $({R} --scan --pattern 'cache:*'); do {R} PERSIST \"$k\" >/dev/null; done; timeout 10 sh /srv/lab/cleanup.sh >/dev/null 2>&1; "

b = SetBuilder(1208, 'Redis Stream 장애 손연습: 길이 제한에 잘린 미처리 메시지, pending 을 지우는 소비자 정리, 새 메시지를 못 받는 작업자, 거부되는 ID, 사라진 그룹',
               '진짜 Redis Stream 에서 메시지가 사라지거나 처리가 멈추는 장애를 직접 겪고 고칩니다. 앞 세트에서 다룬 컨슈머 그룹·pending·ack 를 바탕으로, '
               '길이 제한, 소비자 정리, 작업자 스크립트, 생산자 ID, 키 만료 때문에 생기는 문제를 찾습니다.',
               'linux', '메시지 큐', 149, 116, '🩹',
               [{"title": "Redis Streams 소개", "url": "https://redis.io/docs/latest/develop/data-types/streams/"},
                {"title": "XADD (MAXLEN, ID)", "url": "https://redis.io/docs/latest/commands/xadd/"},
                {"title": "XINFO STREAM", "url": "https://redis.io/docs/latest/commands/xinfo-stream/"},
                {"title": "XGROUP DELCONSUMER", "url": "https://redis.io/docs/latest/commands/xgroup-delconsumer/"},
                {"title": "XREADGROUP", "url": "https://redis.io/docs/latest/commands/xreadgroup/"}], 1208)
b.use_case = 'Redis Stream 을 메시지 큐로 쓰다가 메시지가 사라졌거나, 작업자가 일을 안 하거나, 생산자가 거부당하거나, 그룹이 없어졌을 때 원인을 찾고 손볼 수 있어요.'

# 1
b.nt('길이 제한에 잘려 나간 미처리 메시지',
     f'주문 이벤트 생산자는 `/srv/lab/producer.sh` 처럼 스트림 길이를 묶어 두고 넣습니다(`MAXLEN N` 은 넣을 때마다 오래된 것부터 지워 최근 N 개만 남깁니다). 그룹은 `mail`, `stats`, `audit` 셋이고, 그룹마다 작업자 로그가 `/srv/lab/logs/<그룹>.log` 에 있습니다(마지막으로 처리한 `seq`). '
     '오늘 아침 `stats`·`audit` 작업자가 멈춰 있던 것을 알았습니다.\n\n'
     '**읽기도 전에 길이 제한으로 지워진 메시지가 있는 그룹**마다 `그룹이름 지워진개수` 를 한 줄씩 `/tmp/lost.txt` 에 쓰세요(잃은 것이 없는 그룹은 쓰지 않습니다). '
     f'Redis 는 `{R}` 로 접속합니다. 스트림이나 그룹은 바꾸지 마세요.',
     '`XINFO STREAM orders` 의 first-entry 가 지금 남아 있는 가장 오래된 메시지입니다. 그 메시지의 seq 와 그룹이 마지막으로 처리한 seq 사이에 빈 번호가 있으면, 그만큼이 읽히기 전에 지워졌습니다.',
     f"R='{R}'\ncat /srv/lab/producer.sh\n$R XINFO STREAM orders\n$R XINFO GROUPS orders\ntail -n 1 /srv/lab/logs/*.log\n"
     "first=$($R XINFO STREAM orders | grep -A3 -x first-entry | grep -A1 -x seq | sed -n 2p)\n"
     "for g in mail stats audit; do s=$(tail -n 1 /srv/lab/logs/$g.log | grep -oE 'seq=[0-9]+' | cut -d= -f2)\n"
     "  [ $(( first - s - 1 )) -gt 0 ] && echo \"$g $(( first - s - 1 ))\"; done > /tmp/lost.txt\ncat /tmp/lost.txt\n\n"
     "# MAXLEN 은 그룹이 읽었는지 보지 않고 지운다. 느린 그룹이 있는 스트림은 길이를 가장 느린 그룹의 밀림보다 넉넉히 잡거나,\n"
     "# 1040 에서 본 것처럼 모든 그룹이 끝낸 앞쪽만 따로 정리한다. 6.0 에서는 지워진 개수를 Redis 가 알려 주지 않아 생산자의 번호(seq)가 유일한 단서다",
     S1,
     [chk('그룹마다 한 줄씩 썼다', '[ -s /tmp/lost.txt ] && ! grep . /tmp/lost.txt | ' + NORM + ' | grep -qvxE "[a-z]+ [0-9]+"'),
      chk('지워진 메시지가 있는 그룹과 개수가 맞다', f'[ -s /var/tmp/.lab_answer ] && [ "$(cat /tmp/lost.txt | {NORM} | sort | tr "\\n" ",")" = "$(sort /var/tmp/.lab_answer | tr "\\n" ",")" ]'),
      chk('스트림 길이와 세 그룹의 상태가 그대로다', f'[ -s /var/tmp/.lab_len ] && [ -s /var/tmp/.lab_groups ] && [ "$({R} XLEN orders)" = "$(cat /var/tmp/.lab_len)" ] && [ "$({R} XINFO GROUPS orders)" = "$(cat /var/tmp/.lab_groups)" ]')])

# 2
b.nt('pending 을 잃지 않고 남은 소비자 정리하기',
     f'`orders` 스트림의 `mail` 그룹 작업자는 재시작할 때마다 `w-<무작위>` 같은 새 이름으로 붙었습니다. 그래서 `XINFO CONSUMERS orders mail` 이 길어졌습니다. 지금 도는 작업자는 `w-live` 하나입니다.\n\n'
     '쓰지 않는 소비자를 `XGROUP DELCONSUMER orders mail <이름>` 으로 정리하세요. 단, **처리 확인(ack)을 기다리는 메시지는 하나도 잃으면 안 됩니다**. '
     '정리한 뒤에는 `w-live` 말고는 pending 이 0 인 소비자가 남지 않아야 합니다. 메시지를 지우거나 ack 하지 마세요.\n\n'
     f'Redis 는 `{R}` 로 접속합니다.',
     '`XINFO CONSUMERS` 는 소비자마다 pending 수를 보여 줍니다. 소비자를 지우면 그 소비자가 들고 있던 pending 은 어떻게 될까요? DELCONSUMER 의 반환값이 무엇인지 문서에서 확인해 보세요.',
     f"R='{R}'\n$R XINFO CONSUMERS orders mail | paste - - - - - -\n$R XPENDING orders mail\n"
     "# pending 이 0 인 옛 소비자만 지운다 (pending 이 있는 소비자를 지우면 그 메시지들은 그룹의 pending 목록에서 사라져 다시 처리되지 않는다)\n"
     "for c in $($R XINFO CONSUMERS orders mail | paste - - - - - - | awk '$2 != \"w-live\" && $4 == 0 {print $2}'); do $R XGROUP DELCONSUMER orders mail \"$c\"; done\n"
     "$R XINFO CONSUMERS orders mail | paste - - - - - -\n$R XPENDING orders mail\n\n"
     "# DELCONSUMER 는 지운 소비자의 pending 수를 돌려주고 그 항목을 pending 목록에서 없앤다. 그 메시지는 ack 된 것도 아닌데 아무도 다시 처리하지 않는다.\n"
     "# pending 이 있는 소비자는 남겨 두거나, XCLAIM 으로 살아 있는 소비자에게 넘긴 뒤에 지운다. 작업자 이름은 재시작해도 같은 이름(호스트 이름 등)을 쓰게 한다",
     S2,
     [chk('ack 를 기다리던 메시지가 모두 pending 으로 남았다', f'[ -s /var/tmp/.lab_pending ] && [ "$({R} XPENDING orders mail - + 1000 | {IDS} | sort | tr "\\n" " ")" = "$(tr "\\n" " " < /var/tmp/.lab_pending)" ]'),
      chk('w-live 말고 pending 이 0 인 소비자가 없다', f'[ -z "$({R} XINFO CONSUMERS orders mail | paste - - - - - - | awk \'$2 != "w-live" && $4 == 0\')" ]'),
      chk('w-live 는 남아 있다', f'{R} XINFO CONSUMERS orders mail | grep -qx w-live')])

# 3
b.nt('새 메시지를 하나도 받지 못하는 작업자',
     f'`mail` 그룹 작업자 `/srv/lab/worker.sh` 를 돌려도 `/srv/lab/sent.log` 는 비어 있고, 그룹이 밀린 메시지는 줄지 않습니다. 오류도 나지 않습니다.\n\n'
     '스크립트를 고쳐, 그룹에 쌓인 메시지를 **모두 한 번씩** 받아 `sent.log` 에 남기고 ack 하게 하세요. 채점은 `mail` 그룹을 처음 상태(아무것도 받지 않음)로 되돌리고 `sent.log` 를 지운 뒤, `sh /srv/lab/worker.sh` 로 고친 스크립트를 돌려 봅니다(10초 안에 끝나야 합니다).\n\n'
     f'Redis 는 `{R}` 로 접속합니다.',
     'XREADGROUP 의 마지막 인자가 ID 일 때와 특수 기호일 때 무엇을 돌려주는지 떠올려 보세요(앞 세트 1040 의 빈칸 문제). 셸에서 그 기호를 따옴표 없이 쓰면 리디렉션이 됩니다.',
     "cat /srv/lab/worker.sh\nsed -i \"s/STREAMS orders 0 |/STREAMS orders '>' |/\" /srv/lab/worker.sh\ngrep XREADGROUP /srv/lab/worker.sh\nsh /srv/lab/worker.sh\n"
     f"wc -l < /srv/lab/sent.log\n{R} XLEN orders\n{R} XPENDING orders mail\n\n"
     "# ID(0 등)를 주면 새 메시지가 아니라 이 소비자의 pending(받았지만 ack 안 한 것)만 다시 준다. 처음에는 pending 이 없으니 빈 결과로 바로 끝난다.\n"
     "# 재시작한 작업자는 먼저 0 으로 자기 pending 을 처리하고, 비면 '>' 로 넘어가는 것이 맞는 흐름이다",
     S3,
     [chk('고친 작업자가 모든 메시지를 한 번씩 보냈다', RUNW + f'[ -s /srv/lab/sent.log ] && [ "$(sort /srv/lab/sent.log | tr "\\n" " ")" = "$({R} XRANGE orders - + | {IDS} | sort | tr "\\n" " ")" ]'),
      chk('그룹으로 받아 모두 ack 했다', RUNW + f'[ "$({R} XPENDING orders mail | head -1)" = 0 ] && [ "$({R} XINFO GROUPS orders | grep -A1 -x last-delivered-id | sed -n 2p)" = "$({R} XREVRANGE orders + - COUNT 1 | head -1)" ]')])

# 4
b.nt('늦게 온 이벤트가 거부되는 생산자',
     '`/srv/lab/producer.sh` 는 `/srv/lab/incoming.txt`(줄마다 `이벤트시각(밀리초) 주문번호`)를 `orders` 스트림에 넣습니다. 그런데 넣은 개수가 파일 줄 수보다 적습니다. 지난번 실행 출력은 `/srv/lab/producer.out` 에 있습니다.\n\n'
     '스크립트를 고쳐 파일의 **모든 줄이 파일 순서대로 한 번씩** 들어가게 하세요. 항목마다 `order_id` 와 `ts`(이벤트 시각) 두 칸은 지금처럼 남깁니다. 채점은 `sh /srv/lab/producer.sh` 로 고친 스크립트를 다시 돌려 봅니다(스크립트가 먼저 스트림을 비웁니다).\n\n'
     f'Redis 는 `{R}` 로 접속합니다.',
     '오류 문구를 보세요. 스트림 ID 는 넣을수록 커져야 합니다. 이벤트 시각은 늦게 도착하거나 같은 밀리초에 여러 개일 수 있습니다. ID 를 Redis 가 정하게 하는 기호가 있습니다.',
     "cat /srv/lab/producer.out | sort | uniq -c\nwc -l < /srv/lab/incoming.txt\n"
     "sed -i 's/XADD orders \"$ts-0\"/XADD orders \"*\"/' /srv/lab/producer.sh\ngrep XADD /srv/lab/producer.sh\nsh /srv/lab/producer.sh > /dev/null\n"
     f"{R} XLEN orders\n{R} XRANGE orders - + COUNT 2\n\n"
     "# 직접 ID 를 주면 마지막 ID 보다 커야 한다(The ID specified in XADD is equal or smaller than the target stream top item). 이 오류는 생산자 쪽에만 보이고 메시지는 조용히 빠진다.\n"
     "# 스트림 ID 는 '들어온 순서' 로 두고, 이벤트가 일어난 시각은 값 칸에 따로 둔다. 시각 순서가 필요하면 읽는 쪽에서 ts 로 정렬한다",
     S4,
     [chk('파일의 모든 줄이 순서대로 한 번씩 들어갔다', RUNP + f'[ -s /srv/lab/incoming.txt ] && [ "$({PAIRS} | tr "\\n" ",")" = "$(awk \'{{print $2, $1}}\' /srv/lab/incoming.txt | tr "\\n" ",")" ]')])

# 5
b.nt('정리 작업이 지운 스트림과 사라진 그룹',
     f'새벽마다 도는 `/srv/lab/cleanup.sh` 는 만료가 없는 키에 하루짜리 만료를 겁니다. 오늘 새벽 `billing` 작업자가 `NOGROUP` 오류를 내며 멈췄습니다(`/srv/lab/billing.log`). 스트림 키는 `orders`, `payments`, `shipments` 이고 그룹은 각각 `mail`, `billing`, `tracker` 입니다. 캐시 키는 `cache:` 로 시작합니다.\n\n'
     '다음을 하세요.\n'
     '1. 스트림 키에 걸린 만료를 모두 없앱니다(데이터와 그룹은 그대로).\n'
     '2. `cleanup.sh` 를 고쳐, 캐시 키에는 계속 만료를 걸고 스트림에는 걸지 않게 합니다.\n'
     '3. `payments` 에 `billing` 그룹을 다시 만들어, 지금 `payments` 에 있는 이벤트를 **모두** 받을 수 있게 합니다(만들기만 하고 읽지는 않습니다).\n\n'
     f'채점은 캐시 키의 만료를 지운 뒤 `sh /srv/lab/cleanup.sh` 를 돌려 봅니다. Redis 는 `{R}` 로 접속합니다.',
     '`TTL 키` 가 -1 이면 만료가 없고 양수면 남은 초입니다. `PERSIST 키` 는 만료를 없앱니다. `TYPE 키` 는 stream·string 같은 종류를 알려 주고, `--scan --pattern 무늬` 는 이름이 맞는 키만 훑습니다. 그룹을 만들 때 시작 위치의 뜻은 1040 에서 봤습니다.',
     f"R='{R}'\ncat /srv/lab/billing.log\nfor k in orders payments shipments; do echo \"$k $($R TYPE $k) $($R TTL $k)\"; done\n"
     "for k in orders payments shipments; do $R PERSIST $k; done\n"
     "sed -i 's/for k in $($R --scan); do/for k in $($R --scan --pattern \"cache:*\"); do/' /srv/lab/cleanup.sh\ngrep scan /srv/lab/cleanup.sh\n"
     "$R XGROUP CREATE payments billing 0\nsh /srv/lab/cleanup.sh\nfor k in orders payments shipments cache:user:1; do echo \"$k $($R TTL $k)\"; done\n\n"
     "# 스트림 키가 만료되면 메시지와 함께 컨슈머 그룹도 사라진다. 생산자의 XADD 는 키를 새로 만들어 버리므로 겉으로는 정상처럼 보이고, 작업자만 NOGROUP 을 낸다.\n"
     "# 키 이름으로 용도를 나누고(cache:*), 정리 작업은 그 무늬만 건드리게 한다. 다시 만든 그룹은 0 으로 만들어야 그사이 쌓인 이벤트를 받는다",
     S5,
     [chk('스트림 키에 만료가 없다', RUNC + f'for k in orders payments shipments; do [ "$({R} TTL $k)" = -1 ] || exit 1; done'),
      chk('cleanup.sh 는 캐시 키에 계속 만료를 건다', RUNC + f'for k in $({R} --scan --pattern "cache:*"); do t=$({R} TTL "$k"); [ "$t" -gt 0 ] 2>/dev/null || exit 1; done; [ "$({R} --scan --pattern "cache:*" | grep -c .)" = 20 ]'),
      chk('스트림의 데이터와 그룹이 그대로다', f'[ -s /var/tmp/.lab_len ] && while read k n; do [ "$({R} XLEN $k)" = "$n" ] || exit 1; done < /var/tmp/.lab_len && {R} XINFO GROUPS orders | grep -qx mail && {R} XINFO GROUPS shipments | grep -qx tracker'),
      chk('billing 그룹이 지금 있는 이벤트를 모두 받을 수 있다', f'{R} XINFO GROUPS payments | grep -qx billing && [ "$({R} XINFO GROUPS payments | grep -A1 -x last-delivered-id | sed -n 2p)" = 0-0 ]  && [ "$({R} XPENDING payments billing | head -1)" = 0 ]')])

b.choice('다시 띄웠더니 사라진 스트림',
         '점검 때문에 `redis-server` 를 재시작했더니 스트림과 컨슈머 그룹이 모두 사라졌습니다. 이 서버는 `--save "" --appendonly no` 로 떠 있었습니다. 원인으로 가장 알맞은 것은?',
         '설정 두 개가 무엇을 끄는지 떠올려 보세요.',
         ['RDB·AOF 저장을 모두 꺼 두어 데이터가 메모리에만 있었다', 'MAXLEN 이 없어 메모리가 넘치자 재시작 때 지워졌다', '컨슈머 그룹은 재시작할 때마다 지워지는 것이 정상이다', '그룹을 0 이 아닌 $ 로 만들어서 재시작 뒤에는 그룹이 보이지 않는다'], 0,
         '`--save ""` 는 RDB 스냅샷을, `--appendonly no` 는 AOF 를 끕니다. 둘 다 꺼져 있으면 Redis 는 메모리에만 데이터를 두므로 재시작하면 스트림과 그룹(그룹 위치·pending 포함)이 모두 사라집니다. '
         '메시지 큐로 쓰는 Redis 는 AOF 를 켜고(`appendfsync everysec` 이면 최대 1초 정도 잃을 수 있음) 레플리카를 둡니다. 컨슈머 그룹 정보는 스트림과 함께 저장되므로 저장만 켜 두면 재시작 뒤에도 남습니다.')

b.fill('대략 최근 1만 개만 남기기',
       '주문 스트림이 끝없이 커지지 않게 넣을 때마다 길이를 묶으려 합니다. 정확히 1만 개일 필요는 없고, 지우는 비용을 줄이려고 **대략** 1만 개만 남기게 하려 합니다. 빈칸을 고르세요.',
       'Redis 가 내부 덩어리 단위로만 지워도 되게 허락하는 기호입니다.',
       'XADD orders MAXLEN {0} 10000 * order_id o1001',
       ['~', '=', '<', '>'], [0],
       '`MAXLEN ~ 10000` 은 1만 개를 조금 넘게 남기더라도 내부 노드 단위로 통째로 지워 훨씬 빠릅니다. `=`(또는 생략)는 정확히 1만 개로 자릅니다. '
       '어느 쪽이든 그룹이 아직 읽지 않은 메시지까지 지울 수 있다는 점은 같으니, 가장 느린 그룹의 밀림보다 넉넉하게 잡습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# 스트림에 남은 첫 메시지(first-entry)의 seq 를 본다. 110 이다
redis-cli -p 6398 XINFO STREAM orders

# 그룹마다 마지막으로 처리한 seq 를 본다
tail -n 1 /srv/lab/logs/*.log

# 처리한 seq 다음부터 110 바로 앞까지가 읽기 전에 지워진 메시지다. 처리한 seq 바로 다음이 110 인 그룹은 잃은 것이 없으니 적지 않는다
echo "stats $(( 110 - 76 - 1 ))" > /tmp/lost.txt
echo "audit $(( 110 - 102 - 1 ))" >> /tmp/lost.txt
cat /tmp/lost.txt

# MAXLEN 은 그룹이 읽었는지 보지 않고 지운다. 느린 그룹이 있는 스트림은 길이를 가장 느린 그룹의 밀림보다 넉넉히 잡거나,
# 1040 에서 본 것처럼 모든 그룹이 끝낸 앞쪽만 따로 정리한다. 6.0 에서는 지워진 개수를 Redis 가 알려 주지 않아 생산자의 번호(seq)가 유일한 단서다''',
    2: EX + '''# 소비자마다 pending 수를 본다
redis-cli -p 6398 XINFO CONSUMERS orders mail | paste - - - - - -

# pending 이 0 인 옛 소비자만 지운다. pending 이 있는 소비자를 지우면 그 메시지는 다시 처리되지 않는다
redis-cli -p 6398 XGROUP DELCONSUMER orders mail w-234c89
redis-cli -p 6398 XGROUP DELCONSUMER orders mail w-749774
redis-cli -p 6398 XGROUP DELCONSUMER orders mail w-eebd63

redis-cli -p 6398 XINFO CONSUMERS orders mail | paste - - - - - -
redis-cli -p 6398 XPENDING orders mail

# DELCONSUMER 는 지운 소비자의 pending 수를 돌려주고 그 항목을 pending 목록에서 없앤다. 그 메시지는 ack 된 것도 아닌데 아무도 다시 처리하지 않는다.
# pending 이 있는 소비자는 남겨 두거나, XCLAIM 으로 살아 있는 소비자에게 넘긴 뒤에 지운다. 작업자 이름은 재시작해도 같은 이름(호스트 이름 등)을 쓰게 한다''',
    3: '''cat /srv/lab/worker.sh

# 0 은 '이미 받았지만 ack 안 한 것' 을 달라는 뜻이다. 아직 아무도 받지 않은 메시지는 > 로 달라고 한다
```edit /srv/lab/worker.sh
 while :; do
-  ids=$($R XREADGROUP GROUP mail w1 COUNT 10 STREAMS orders 0 | grep -E '^[0-9]+-[0-9]+$')
+  ids=$($R XREADGROUP GROUP mail w1 COUNT 10 STREAMS orders '>' | grep -E '^[0-9]+-[0-9]+$')
   [ -z "$ids" ] && break
```

sh /srv/lab/worker.sh
wc -l < /srv/lab/sent.log
redis-cli -p 6398 XLEN orders
redis-cli -p 6398 XPENDING orders mail

# ID(0 등)를 주면 새 메시지가 아니라 이 소비자의 pending(받았지만 ack 안 한 것)만 다시 준다. 처음에는 pending 이 없으니 빈 결과로 바로 끝난다.
# 재시작한 작업자는 먼저 0 으로 자기 pending 을 처리하고, 비면 '>' 로 넘어가는 것이 맞는 흐름이다''',
    4: '''# 거부된 줄이 몇 개인지, 이유가 무엇인지 본다
cat /srv/lab/producer.out | sort | uniq -c
wc -l < /srv/lab/incoming.txt

# 직접 만든 ID 가 앞의 것보다 작으면 거부된다. * 를 주면 Redis 가 들어온 순서대로 ID 를 붙인다
```edit /srv/lab/producer.sh
 while read ts oid; do
-  $R XADD orders "$ts-0" order_id "$oid" ts "$ts"
+  $R XADD orders "*" order_id "$oid" ts "$ts"
 done < /srv/lab/incoming.txt
```

sh /srv/lab/producer.sh > /dev/null
redis-cli -p 6398 XLEN orders
redis-cli -p 6398 XRANGE orders - + COUNT 2

# 직접 ID 를 주면 마지막 ID 보다 커야 한다(The ID specified in XADD is equal or smaller than the target stream top item). 이 오류는 생산자 쪽에만 보이고 메시지는 조용히 빠진다.
# 스트림 ID 는 '들어온 순서' 로 두고, 이벤트가 일어난 시각은 값 칸에 따로 둔다. 시각 순서가 필요하면 읽는 쪽에서 ts 로 정렬한다''',
    5: '''cat /srv/lab/billing.log
cat /srv/lab/cleanup.sh

# 스트림에 걸린 만료를 없앤다. TTL 이 -1 이면 만료가 없는 것이다
for k in orders payments shipments; do redis-cli -p 6398 PERSIST $k; done
for k in orders payments shipments; do redis-cli -p 6398 TTL $k; done

# 0 은 처음부터라는 뜻이다. 지금 쌓여 있는 이벤트를 모두 받는다
redis-cli -p 6398 XGROUP CREATE payments billing 0

# 모든 키를 훑지 말고, 캐시 키만 훑어 만료를 걸게 한다
```edit /srv/lab/cleanup.sh
-for k in $($R --scan); do
+for k in $($R --scan --pattern "cache:*"); do
```

sh /srv/lab/cleanup.sh
for k in orders payments shipments cache:user:1; do echo "$k $(redis-cli -p 6398 TTL $k)"; done

# 스트림 키가 만료되면 메시지와 함께 컨슈머 그룹도 사라진다. 생산자의 XADD 는 키를 새로 만들어 버리므로 겉으로는 정상처럼 보이고, 작업자만 NOGROUP 을 낸다.
# 키 이름으로 용도를 나누고(cache:*), 정리 작업은 그 무늬만 건드리게 한다. 다시 만든 그룹은 0 으로 만들어야 그사이 쌓인 이벤트를 받는다''',
})

if __name__ == '__main__':
    preview(b)
