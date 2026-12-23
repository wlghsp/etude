import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1053: 미들웨어 단원 19(메시징·CDC) 실습 — Redis Stream 실습 1040 바로 뒤에 둔다.
# 근거: 2026-12-05 실습 비율 보강. 미들웨어 분야 실습 문항 비율 25.9%(공개 기준 29%), 단원 19 는 16%로 분야에서 가장 낮다.
# 샌드박스 linux: 이미지의 진짜 redis-server(6.0)로 List·Pub/Sub·Sorted Set 기반 작업 큐를 다룬다. 1040 은 Stream(컨슈머 그룹·오프셋·DLQ)이라,
#   여기서는 그 앞 단계인 "단순한 큐" 의 함정(꺼낸 뒤 죽으면 사라짐, 구독자가 없으면 사라짐, 끝없이 쌓임, 나중에 할 일)을 다룬다.
#   Redis 6.0 이라 LMOVE·BLMOVE(6.2) 는 없고 RPOPLPUSH·BRPOPLPUSH 를 쓴다. 6.2 이상 명령을 풀이에 쓰지 않는다.
# 비교한 세트: 1040(Stream), 1012(RabbitMQ 출력), 66·58·67(퀴즈), 964(DB, Stream XCLAIM), 1051(Redis 락). 겹치지 않는다.
# 값은 실행마다 무작위이고 정답은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다).

R = "redis-cli -p 6393"
L = '/srv/lab'

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

COMMON = r'''set -e
cd /
R="redis-cli -p 6393"
pkill -f '^redis-cli -p 6393 (P)?SUBSCRIBE' 2>/dev/null || true
rm -rf /srv/lab /tmp/*.txt /var/tmp/.lab_*; mkdir -p /srv/lab
redis-cli -p 6393 shutdown nosave >/dev/null 2>&1 || true
redis-server --port 6393 --save "" --appendonly no --daemonize yes >/dev/null
for i in $(seq 1 40); do $R ping 2>/dev/null | grep -q PONG && break; sleep 0.25; done
$R FLUSHALL >/dev/null
'''

def setup(body):
    script = COMMON + body
    return put('/var/tmp/.s.sh', script) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'

# 1: 작업이 쌓인 큐. 생산자는 LPUSH 로 넣는다
S1 = setup(r'''N=$(( 6 + RANDOM % 5 ))
for i in $(seq 1 $N); do $R LPUSH jobs "job-$i-$RANDOM" >/dev/null; done
''')
# 2: 작업자가 죽어 processing 에 남은 작업. 그중 일부는 이미 끝났다(done.log 에 있음)
S2 = setup(r''': > /srv/lab/done.log; : > /var/tmp/.lab_requeue; : > /var/tmp/.lab_done
for i in $(seq 1 $(( 3 + RANDOM % 3 ))); do $R LPUSH jobs "job-new-$i" >/dev/null; done
for i in $(seq 1 $(( 4 + RANDOM % 3 ))); do j="job-old-$i-$RANDOM"; $R LPUSH jobs:processing "$j" >/dev/null
  if [ $(( RANDOM % 3 )) = 0 ]; then echo "$j" >> /srv/lab/done.log; echo "$j" >> /var/tmp/.lab_done; else echo "$j" >> /var/tmp/.lab_requeue; fi
done
[ -s /var/tmp/.lab_done ] || { j=$($R LINDEX jobs:processing 0); echo "$j" >> /srv/lab/done.log; echo "$j" > /var/tmp/.lab_done; grep -vx "$j" /var/tmp/.lab_requeue > /var/tmp/.r || true; mv /var/tmp/.r /var/tmp/.lab_requeue; }
[ -s /var/tmp/.lab_requeue ] || { $R LPUSH jobs:processing job-old-x >/dev/null; echo job-old-x >> /var/tmp/.lab_requeue; }
$R LRANGE jobs 0 -1 | sort > /var/tmp/.lab_jobs
''')
# 3: 채널 구독자와 패턴 구독자를 배경으로 띄운다
S3 = setup(r'''C=$(( 1 + RANDOM % 3 )); P=$(( 1 + RANDOM % 3 )); O=$(( 1 + RANDOM % 2 ))
for i in $(seq 1 $C); do nohup setsid redis-cli -p 6393 SUBSCRIBE orders.created >/dev/null 2>&1 & done
for i in $(seq 1 $P); do nohup setsid redis-cli -p 6393 PSUBSCRIBE 'orders.*' >/dev/null 2>&1 & done
for i in $(seq 1 $O); do nohup setsid redis-cli -p 6393 SUBSCRIBE orders.cancelled >/dev/null 2>&1 & done
for i in $(seq 1 40); do [ "$($R PUBSUB NUMPAT)" = $P ] && [ "$($R PUBSUB NUMSUB orders.created | sed -n 2p)" = $C ] && break; sleep 0.25; done
echo "$C $(( C + P ))" > /var/tmp/.lab_answer
''')
# 4: 최근 이벤트만 보관해야 하는 목록이 끝없이 커졌다
S4 = setup(r'''cat > /srv/lab/record.sh <<'EOF'
#!/bin/bash
# 사용법: record.sh 이벤트  -> recent:events 맨 앞에 넣는다. 최근 50개만 보관해야 한다
redis-cli -p 6393 LPUSH recent:events "$1" >/dev/null
EOF
chmod +x /srv/lab/record.sh
N=$(( 300 + RANDOM % 200 )); for i in $(seq 1 $N); do echo "LPUSH recent:events old-$i"; done | $R >/dev/null
echo $N > /var/tmp/.lab_n
''')
# 5: 나중에 할 작업(재시도 대기)을 Sorted Set 에 시각을 점수로 넣어 두었다
S5 = setup(r'''now=$(date +%s); : > /var/tmp/.lab_due; : > /var/tmp/.lab_later
for i in $(seq 1 $(( 7 + RANDOM % 4 ))); do j="retry-$i-$RANDOM"
  if [ $(( RANDOM % 2 )) = 0 ]; then t=$(( now - 10 - RANDOM % 3000 )); echo "$t $j" >> /var/tmp/.lab_due; else t=$(( now + 86400 + RANDOM )); echo "$j" >> /var/tmp/.lab_later; fi
  $R ZADD delayed $t "$j" >/dev/null
done
[ -s /var/tmp/.lab_due ] || { $R ZADD delayed $(( now - 60 )) retry-a >/dev/null; echo "$(( now - 60 )) retry-a" >> /var/tmp/.lab_due; }
[ -s /var/tmp/.lab_later ] || { $R ZADD delayed $(( now + 90000 )) retry-b >/dev/null; echo retry-b >> /var/tmp/.lab_later; }
sort -n /var/tmp/.lab_due | cut -d' ' -f2 > /var/tmp/.lab_due_order
$R RPUSH jobs keep-1 >/dev/null
''')
# 6: 여러 큐 가운데 밀린 큐 찾기
S6 = setup(r'''best=0; ans=; lens=$(shuf -i 1-400 -n 6)
for q in mail sms push export report billing; do n=$(echo "$lens" | head -1); lens=$(echo "$lens" | sed 1d); [ $n -gt $best ] && best=$n && ans=$q
  [ $n -gt 0 ] && seq 1 $n | sed "s/^/RPUSH queue:$q j/" | $R >/dev/null
done
$R SET queue:config v1 >/dev/null
echo "queue:$ans" > /var/tmp/.lab_answer
''')

b = SetBuilder(1053, 'Redis 로 만드는 단순한 작업 큐의 함정: 안전하게 꺼내기, 죽은 작업자의 작업 되살리기, Pub/Sub 받는 수, 길이 상한, 나중에 할 작업, 밀린 큐',
               '메시지 브로커가 없을 때 흔히 Redis 의 List·Pub/Sub·Sorted Set 으로 작업 큐를 만듭니다. 진짜 Redis 로, 꺼낸 뒤 작업자가 죽어도 잃지 않게 꺼내기, '
               '죽은 작업자가 남긴 작업을 끝난 것과 안 끝난 것으로 나눠 되살리기, Pub/Sub 이 누구에게 전달되는지, 끝없이 커지는 목록에 상한 걸기, '
               '시각이 된 재시도 작업만 큐로 옮기기, 가장 밀린 큐 찾기를 직접 해 봅니다.',
               'linux', '메시지 큐', 149, 0, '📬',
               [{"title": "Redis List (큐 패턴)", "url": "https://redis.io/docs/latest/develop/data-types/lists/"},
                {"title": "RPOPLPUSH 와 안전한 큐", "url": "https://redis.io/docs/latest/commands/rpoplpush/"},
                {"title": "Redis Pub/Sub", "url": "https://redis.io/docs/latest/develop/interact/pubsub/"},
                {"title": "Sorted Set", "url": "https://redis.io/docs/latest/develop/data-types/sorted-sets/"}], 1053)
b.use_case = 'Redis 로 만든 작업 큐에서 작업이 사라지거나 쌓이거나 늦게 처리될 때, 원인을 찾고 잃지 않게 꺼내고 되살리는 일을 직접 할 수 있어요.'

# 1
b.nt('꺼낸 작업을 잃지 않는 작업자 만들기',
     f'`jobs` 목록에 작업이 쌓여 있습니다. 생산자는 `LPUSH` 로 왼쪽에 넣으므로 오른쪽 끝이 가장 오래된 작업입니다. `{L}/worker.sh` 를 만드세요. 한 번 실행하면 작업을 **하나** 처리합니다.\n\n'
     f'1. 가장 오래된 작업을 꺼내면서 **같은 명령으로** `jobs:processing` 목록에 옮겨 둡니다(꺼낸 직후 작업자가 죽어도 작업이 남게).\n'
     f'2. 작업 이름을 `{L}/done.log` 끝에 한 줄로 덧붙입니다(처리했다는 뜻).\n'
     f'3. 끝났으니 `jobs:processing` 에서 그 작업을 지웁니다.\n\n'
     f'꺼낼 작업이 없으면 아무것도 하지 않고 1 로 끝납니다. Redis 는 `{R}` 로 접속합니다. (이 Redis 는 6.0 이라 LMOVE 는 없습니다.)',
     '`RPOP` 으로 꺼내면 꺼낸 순간 Redis 에서 사라집니다. 한쪽 목록의 오른쪽에서 꺼내 다른 목록의 왼쪽에 넣는 명령이 있습니다. 목록에서 값으로 지우는 명령은 `LREM 키 개수 값` 입니다.',
     f"cat > {L}/worker.sh <<'EOF'\n#!/bin/bash\nR='redis-cli -p 6393'\nj=$($R RPOPLPUSH jobs jobs:processing)\n[ -n \"$j\" ] || exit 1\n"
     "echo \"$j\" >> /srv/lab/done.log\n$R LREM jobs:processing 1 \"$j\" >/dev/null\nEOF\n"
     f"bash {L}/worker.sh; bash {L}/worker.sh\ncat {L}/done.log\n{R} LLEN jobs\n{R} LLEN jobs:processing\n\n"
     "# RPOP 뒤에 따로 LPUSH 하면 그 사이에 죽을 때 작업이 사라진다. 한 명령으로 옮기면 processing 에 남아 나중에 되살릴 수 있다.\n"
     "# 작업이 없을 때 계속 묻지 않으려면 막고 기다리는 BRPOPLPUSH jobs jobs:processing 5 를 쓴다",
     S1,
     [chk('스크립트가 있다', f'[ -f {L}/worker.sh ]'),
      chk('꺼내면서 같은 명령으로 processing 에 옮긴다',
          f"a=$({R} INFO commandstats | grep -E '^cmdstat_(rpoplpush|brpoplpush):' | sed -E 's/.*calls=([0-9]+).*/\\1/' | awk '{{s+=$1}} END {{print s+0}}'); "
          f"{R} LPUSH jobs probe-$(date +%N) >/dev/null; {R} RPUSH jobs probe-first >/dev/null; bash {L}/worker.sh >/dev/null 2>&1; "
          f"b=$({R} INFO commandstats | grep -E '^cmdstat_(rpoplpush|brpoplpush):' | sed -E 's/.*calls=([0-9]+).*/\\1/' | awk '{{s+=$1}} END {{print s+0}}'); "
          f"[ \"$b\" -gt \"$a\" ] && [ \"$(tail -1 {L}/done.log)\" = probe-first ]"),
      chk('작업을 가장 오래된 것부터 하나씩 처리하고 processing 을 비운다',
          f'{R} DEL jobs jobs:processing >/dev/null; : > {L}/done.log; for i in 1 2 3 4; do {R} LPUSH jobs k$i >/dev/null; done; '
          f'for i in 1 2 3; do bash {L}/worker.sh >/dev/null 2>&1; done; [ "$(tr "\\n" " " < {L}/done.log)" = "k1 k2 k3 " ] && [ "$({R} LLEN jobs:processing)" = 0 ] && [ "$({R} LRANGE jobs 0 -1)" = k4 ]'),
      chk('작업이 없으면 1 로 끝난다', f'{R} DEL jobs >/dev/null; ! bash {L}/worker.sh >/dev/null 2>&1')])

# 2
b.nt('죽은 작업자가 남긴 작업 되살리기',
     f'작업자가 죽어서 `jobs:processing` 에 작업 몇 개가 남았습니다. 작업자는 처리를 마치면 `{L}/done.log` 에 이름을 적고 나서 processing 에서 지우는데, '
     '그중 몇 개는 **적은 뒤 지우기 전에** 죽어서 이미 끝난 작업입니다.\n\n'
     '`jobs:processing` 을 비우되, **아직 안 끝난 작업은 `jobs` 로 되돌려** 다시 처리되게 하고, 이미 끝난(done.log 에 있는) 작업은 되돌리지 마세요. '
     '`jobs` 에 원래 있던 작업은 그대로여야 하고, 같은 작업이 두 번 들어가면 안 됩니다.',
     '`LRANGE 키 0 -1` 로 목록 전체를 봅니다. 끝났는지는 `grep -qx` 로 done.log 에서 확인합니다. 되돌릴 때는 다음에 먼저 처리되게 꺼내는 쪽(오른쪽, `RPUSH`)에 넣어도 됩니다.',
     f"R='{R}'\n$R LRANGE jobs:processing 0 -1\ncat {L}/done.log\n"
     f"for j in $($R LRANGE jobs:processing 0 -1); do\n  grep -qx \"$j\" {L}/done.log || $R RPUSH jobs \"$j\" >/dev/null\n  $R LREM jobs:processing 1 \"$j\" >/dev/null\ndone\n"
     "$R LRANGE jobs 0 -1\n\n"
     "# 이 판단이 가능하려면 처리 결과(done.log, DB 의 처리 기록)가 있어야 한다. 없으면 모두 되돌리고 작업을 멱등하게 만든다(두 번 처리돼도 결과가 같게)",
     S2,
     [chk('processing 이 비었다', f'[ "$({R} LLEN jobs:processing)" = 0 ]'),
      chk('안 끝난 작업이 jobs 로 돌아왔고, 원래 작업과 함께 하나씩만 있다',
          f'[ "$({R} LRANGE jobs 0 -1 | sort | tr "\\n" " ")" = "$(sort /var/tmp/.lab_jobs /var/tmp/.lab_requeue | tr "\\n" " ")" ]'),
      chk('이미 끝난 작업은 되돌리지 않았다', f'for j in $(cat /var/tmp/.lab_done); do {R} LRANGE jobs 0 -1 | grep -qx "$j" && exit 1; done; exit 0')])

# 3
b.nt('Pub/Sub 메시지를 몇 명이 받는지',
     f'주문 이벤트를 Redis Pub/Sub 으로 퍼뜨립니다. 어떤 서비스는 채널 `orders.created` 를 구독하고, 어떤 서비스는 패턴 `orders.*` 로 구독합니다(지금 모두 떠 있습니다).\n\n'
     f'- `orders.created` 채널 이름으로 구독한 수(패턴 구독 제외)를 `/tmp/numsub.txt` 에\n'
     f'- `orders.created` 에 `ping` 메시지를 **실제로 보내서** 이 메시지를 받은 구독 수를 `/tmp/recv.txt` 에\n\n'
     f'숫자만 쓰세요. Redis 는 `{R}` 로 접속합니다.',
     '`PUBSUB NUMSUB 채널` 은 채널 이름으로 구독한 수만 셉니다. `PUBLISH` 는 메시지를 받은 수를 돌려주는데, 패턴 구독도 포함합니다. 패턴 구독 수는 `PUBSUB NUMPAT` 입니다.',
     f"R='{R}'\n$R PUBSUB NUMSUB orders.created\n$R PUBSUB NUMPAT\n$R PUBSUB NUMSUB orders.created | sed -n 2p > /tmp/numsub.txt\n"
     "$R PUBLISH orders.created ping > /tmp/recv.txt\ncat /tmp/numsub.txt /tmp/recv.txt\n\n"
     "# PUBLISH 가 0 을 돌려주면 아무도 못 받았고 메시지는 그냥 사라진다. Pub/Sub 은 저장하지 않는다(그 순간 연결된 구독자에게만).\n"
     "# 잃으면 안 되는 이벤트는 List 나 Stream 처럼 저장되는 구조로 보낸다",
     S3,
     [chk('채널 이름으로 구독한 수다', '[ "$(tr -d "[:space:]" < /tmp/numsub.txt)" = "$(cut -d" " -f1 /var/tmp/.lab_answer)" ]'),
      chk('실제로 보내 받은 수다(패턴 구독 포함)', f'[ "$(tr -d "[:space:]" < /tmp/recv.txt)" = "$(cut -d" " -f2 /var/tmp/.lab_answer)" ] && {R} INFO commandstats | grep -q "^cmdstat_publish:"')])

# 4
b.nt('끝없이 커진 "최근 이벤트" 목록에 상한 걸기',
     f'화면의 "최근 활동" 은 `recent:events` 목록의 앞 50개만 씁니다. 그런데 `{L}/record.sh` 가 넣기만 하고 지우지 않아 목록이 수백 개로 커졌습니다.\n\n'
     f'1. `record.sh` 를 고쳐, 넣을 때마다 **가장 최근 50개만 남기게** 하세요. 사용법은 그대로입니다.\n2. 지금 쌓인 목록도 가장 최근 50개만 남기세요.',
     '`LPUSH` 로 앞에 넣으니 앞쪽이 최근입니다. 범위 밖을 잘라 내는 `LTRIM 키 시작 끝` 은 남길 범위를 적습니다(0 부터 셉니다).',
     f"cat > {L}/record.sh <<'EOF'\n#!/bin/bash\nredis-cli -p 6393 LPUSH recent:events \"$1\" >/dev/null\nredis-cli -p 6393 LTRIM recent:events 0 49 >/dev/null\nEOF\n"
     f"{R} LTRIM recent:events 0 49\n{R} LLEN recent:events\n\n"
     "# 작업 큐에는 쓰면 안 된다(넘친 작업이 말없이 사라진다). 로그·최근 목록처럼 잃어도 되는 것에만 쓰고, 큐는 길이를 지켜보다 생산을 늦춘다(backpressure)",
     S4,
     [chk('지금 목록에 가장 최근 50개가 남았다', f'n=$(cat /var/tmp/.lab_n); [ "$({R} LLEN recent:events)" = 50 ] && [ "$({R} LINDEX recent:events 0)" = old-$n ] && [ "$({R} LINDEX recent:events 49)" = old-$(( n - 49 )) ]'),
      chk('넣을 때마다 최근 50개만 남는다',
          f'{R} DEL recent:bak >/dev/null; {R} RENAME recent:events recent:bak >/dev/null 2>&1; for i in $(seq 1 70); do bash {L}/record.sh "e$i" >/dev/null 2>&1; done; '
          f'[ "$({R} LLEN recent:events)" = 50 ] && [ "$({R} LINDEX recent:events 0)" = e70 ] && [ "$({R} LINDEX recent:events 49)" = e21 ]; r=$?; '
          f'{R} DEL recent:events >/dev/null; {R} RENAME recent:bak recent:events >/dev/null 2>&1; exit $r')])

# 5
b.nt('시각이 된 재시도 작업만 큐로 옮기기',
     f'실패한 작업은 바로 다시 하지 않고, 다시 할 시각(유닉스 초)을 점수로 Sorted Set `delayed` 에 넣어 둡니다. `{L}/due.sh` 를 만드세요. 실행하면:\n\n'
     '- 다시 할 시각이 **지금이거나 지난** 작업을, 시각이 이른 것부터 `jobs` 목록의 오른쪽 끝에 차례로 넣고(`RPUSH`) `delayed` 에서 지웁니다.\n'
     '- 아직 시각이 안 된 작업은 `delayed` 에 그대로 둡니다. `jobs` 에 원래 있던 작업도 그대로입니다.\n\n'
     '여러 작업자가 동시에 실행해도 같은 작업이 두 번 옮겨지면 안 되니, 꺼내기와 지우기를 **Redis 안에서 한 번에** 하세요.',
     '점수 범위로 고르는 `ZRANGEBYSCORE 키 -inf 지금` 은 점수 순으로 돌려줍니다. `EVAL` 로 Lua 안에서 고르고(`redis.call`), RPUSH 하고, ZREM 하면 한 번에 됩니다. 지금 시각은 셸의 `date +%s` 로 넘기세요.',
     f"cat > {L}/due.sh <<'EOF'\n#!/bin/bash\n"
     "redis-cli -p 6393 EVAL \"local d = redis.call('zrangebyscore', KEYS[1], '-inf', ARGV[1])\n"
     "for _, j in ipairs(d) do redis.call('rpush', KEYS[2], j); redis.call('zrem', KEYS[1], j) end\nreturn #d\" 2 delayed jobs \"$(date +%s)\"\nEOF\n"
     f"{R} ZRANGE delayed 0 -1 WITHSCORES\nbash {L}/due.sh\n{R} LRANGE jobs 0 -1\n\n"
     "# 재시도 간격을 1, 2, 4, 8분처럼 늘리면(지수 백오프) 장애 난 상대를 몰아치지 않는다. Sidekiq·Celery 같은 도구의 예약 작업도 이 구조다",
     S5,
     [chk('스크립트가 있다', f'[ -f {L}/due.sh ]'),
      chk('시각이 된 작업이 이른 것부터 jobs 끝에 들어갔다', f'bash {L}/due.sh >/dev/null 2>&1; [ "$({R} LRANGE jobs 0 -1 | tr "\\n" " ")" = "keep-1 $(tr "\\n" " " < /var/tmp/.lab_due_order)" ]'),
      chk('옮긴 작업은 delayed 에서 지워지고 아직 안 된 작업은 남았다',
          f'[ "$({R} ZRANGE delayed 0 -1 | sort | tr "\\n" " ")" = "$(sort /var/tmp/.lab_later | tr "\\n" " ")" ]'),
      chk('두 번 실행해도 다시 옮기지 않는다', f'n=$({R} LLEN jobs); bash {L}/due.sh >/dev/null 2>&1; [ "$({R} LLEN jobs)" = "$n" ]'),
      chk('Redis 안에서 한 번에 한다(EVAL)',
          f"a=$({R} INFO commandstats | grep -E '^cmdstat_eval(sha)?:' | sed -E 's/.*calls=([0-9]+).*/\\1/' | awk '{{s+=$1}} END {{print s+0}}'); "
          f"{R} ZADD delayed 1 probe-eval >/dev/null; bash {L}/due.sh >/dev/null 2>&1; "
          f"b=$({R} INFO commandstats | grep -E '^cmdstat_eval(sha)?:' | sed -E 's/.*calls=([0-9]+).*/\\1/' | awk '{{s+=$1}} END {{print s+0}}'); "
          f"{R} LREM jobs 0 probe-eval >/dev/null; {R} ZREM delayed probe-eval >/dev/null; [ \"$b\" -gt \"$a\" ]")])

# 6
b.nt('가장 밀린 큐 찾기',
     f'작업 큐는 `queue:이름` 목록들입니다(`queue:` 로 시작하지만 목록이 아닌 키도 있습니다). 처리가 가장 밀린 큐, 곧 **목록 길이가 가장 긴 큐**의 키 이름(예: `queue:mail`)을 `/tmp/longest.txt` 에 쓰세요. Redis 는 `{R}` 로 접속합니다.',
     '`--scan --pattern` 으로 키를 훑고, 키 종류는 `TYPE`, 목록 길이는 `LLEN` 으로 봅니다. 목록이 아닌 키에 LLEN 을 쓰면 오류(WRONGTYPE)가 납니다.',
     f"R='{R}'\n$R --scan --pattern 'queue:*' | while read k; do [ \"$($R TYPE $k)\" = list ] && echo \"$($R LLEN $k) $k\"; done | sort -n\n"
     f"$R --scan --pattern 'queue:*' | while read k; do [ \"$($R TYPE $k)\" = list ] && echo \"$($R LLEN $k) $k\"; done | sort -n | tail -1 | cut -d' ' -f2 > /tmp/longest.txt\n"
     "cat /tmp/longest.txt\n\n# 큐 길이는 모니터링에 꼭 넣는다. 길이가 계속 늘면 소비자가 느리거나 죽은 것이다(Kafka 의 lag 과 같은 신호)",
     S6,
     [chk('/tmp/longest.txt 를 썼다', '[ -s /tmp/longest.txt ]'),
      chk('가장 긴 큐다', '[ "$(tr -d "[:space:]" < /tmp/longest.txt)" = "$(cat /var/tmp/.lab_answer)" ]')])

b.choice('잃으면 안 되는 주문 이벤트를 보낼 곳',
         '결제 서비스가 "주문 완료" 이벤트를 보내면 배송 서비스가 받아 처리합니다. 배송 서비스가 재배포로 1분 동안 내려가 있어도 이벤트를 잃으면 안 됩니다. Redis 에서 무엇을 쓰나요?',
         '구독자가 없을 때 메시지가 어디에 남는지 생각해 보세요.',
         ['Stream(또는 List) 에 넣고 소비자가 읽은 뒤 처리 확인', 'Pub/Sub 채널로 PUBLISH', '키 하나에 SET 으로 마지막 이벤트만 저장', 'Pub/Sub 에 패턴 구독을 더 붙인다'], 0,
         'Pub/Sub 은 저장하지 않아 그 순간 연결된 구독자가 없으면 메시지가 사라집니다(패턴 구독을 늘려도 같음). Stream·List 는 저장되므로 소비자가 돌아와 이어서 읽을 수 있고, Stream 은 처리 확인(ACK)과 다시 보내기까지 됩니다. SET 하나는 이벤트가 겹치면 앞의 것을 덮어씁니다.')

b.fill('최근 100개만 남기기',
       '`LPUSH` 로 맨 앞에 넣는 `recent:logins` 목록에서 가장 최근 100개만 남기려 합니다. 빈칸을 고르세요.',
       '범위는 0 부터 세고, 끝 번호도 남깁니다.',
       'LTRIM recent:logins {0} {1}',
       ['0', '99', '100', '-100', '1'], [0, 1],
       '`LTRIM 키 0 99` 는 0번부터 99번까지 100개만 남기고 나머지를 지웁니다. `0 100` 이면 101개가 남습니다. `-100 -1` 은 뒤쪽 100개(가장 오래된 쪽)를 남기는 것이라 LPUSH 목록에서는 반대입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''# 남은 작업과 끝난 작업을 나란히 본다
redis-cli -p 6393 LRANGE jobs:processing 0 -1
cat /srv/lab/done.log

# done.log 에 없는 것만 jobs 로 되돌린다. 오른쪽 끝에 넣으면 다음에 먼저 꺼내진다
redis-cli -p 6393 RPUSH jobs job-old-3-29512
redis-cli -p 6393 DEL jobs:processing
redis-cli -p 6393 LRANGE jobs 0 -1

# 이 판단이 가능하려면 처리 결과(done.log, DB 의 처리 기록)가 있어야 한다. 없으면 모두 되돌리고 작업을 멱등하게 만든다(두 번 처리돼도 결과가 같게)''',
    3: EX + '''# 채널 이름으로 구독한 수
redis-cli -p 6393 PUBSUB NUMSUB orders.created
echo 1 > /tmp/numsub.txt

# PUBLISH 는 메시지를 받은 구독 수를 돌려준다. 패턴으로 구독한 쪽도 함께 센다
redis-cli -p 6393 PUBLISH orders.created ping > /tmp/recv.txt
cat /tmp/recv.txt

# PUBLISH 가 0 을 돌려주면 아무도 못 받았고 메시지는 그냥 사라진다. Pub/Sub 은 저장하지 않는다(그 순간 연결된 구독자에게만).
# 잃으면 안 되는 이벤트는 List 나 Stream 처럼 저장되는 구조로 보낸다''',
    4: '''# 맨 앞에 넣은 뒤 앞에서부터 50개(0~49번)만 남긴다
```edit /srv/lab/record.sh
 #!/bin/bash
 # 사용법: record.sh 이벤트  -> recent:events 맨 앞에 넣는다. 최근 50개만 보관해야 한다
 redis-cli -p 6393 LPUSH recent:events "$1" >/dev/null
+redis-cli -p 6393 LTRIM recent:events 0 49 >/dev/null
```

redis-cli -p 6393 LTRIM recent:events 0 49
redis-cli -p 6393 LLEN recent:events

# 작업 큐에는 쓰면 안 된다(넘친 작업이 말없이 사라진다). 로그·최근 목록처럼 잃어도 되는 것에만 쓰고, 큐는 길이를 지켜보다 생산을 늦춘다(backpressure)''',
    6: EX + '''# 키마다 목록 길이를 본다. WRONGTYPE 이 나온 키는 목록이 아니니 뺀다
for k in $(redis-cli -p 6393 --scan --pattern 'queue:*'); do echo "$k $(redis-cli -p 6393 LLEN $k)"; done

echo 'queue:push' > /tmp/longest.txt

# 큐 길이는 모니터링에 꼭 넣는다. 길이가 계속 늘면 소비자가 느리거나 죽은 것이다(Kafka 의 lag 과 같은 신호)''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    1: dict(file='/srv/lab/worker.sh', runs=['bash /srv/lab/worker.sh; cat /srv/lab/done.log', 'redis-cli -p 6393 LLEN jobs; redis-cli -p 6393 LLEN jobs:processing'], desc=[('`/srv/lab/worker.sh` 를 만드세요.', '쓰다 만 작업자 `/srv/lab/worker.sh` 의 TODO 두 곳을 채우세요.')], code=r'''
#!/bin/bash
# 가장 오래된 작업 하나를 처리한다
R='redis-cli -p 6393'

#[ jobs 의 오른쪽 끝을 꺼내면서 같은 명령으로 jobs:processing 에 옮겨($R RPOPLPUSH 원본 대상), 그 작업 이름을 j 에 담는다
#> 꺼내기와 옮기기가 한 명령이라, 바로 뒤에 죽어도 작업이 processing 에 남는다
j=$($R RPOPLPUSH jobs jobs:processing)
#]
[ -n "$j" ] || exit 1          # 꺼낼 작업이 없다

echo "$j" >> /srv/lab/done.log # 처리했다
#[ 끝난 작업 j 를 jobs:processing 에서 지운다
#> 끝난 것만 지운다. LREM 은 목록에서 값이 같은 것을 개수(1)만큼 지운다
$R LREM jobs:processing 1 "$j" > /dev/null
#]
'''),
    5: dict(file='/srv/lab/due.sh', runs=['redis-cli -p 6393 ZRANGE delayed 0 -1 WITHSCORES', 'bash /srv/lab/due.sh', 'redis-cli -p 6393 LRANGE jobs 0 -1'], desc=[('`/srv/lab/due.sh` 를 만드세요.', '쓰다 만 `/srv/lab/due.sh` 의 TODO 두 곳을 채우세요.')], code=r'''
#!/bin/bash
# 시각이 된 재시도 작업을 delayed 에서 jobs 로 옮긴다. EVAL 로 준 Lua 는 Redis 안에서 끝까지 한 번에 돈다
# KEYS[1] 은 delayed, KEYS[2] 는 jobs, ARGV[1] 은 지금 시각이다. Lua 의 주석은 -- 로 쓴다
cat > /tmp/due.lua <<'EOF'
local due = {}
#[ 점수가 -inf 부터 지금(ARGV[1])까지인 작업을 redis.call 로 골라 due 에 담는다
#> 시각이 이른 것부터 나온다
due = redis.call('ZRANGEBYSCORE', KEYS[1], '-inf', ARGV[1])
#]
for _, job in ipairs(due) do
  #[ job 을 KEYS[2] 의 오른쪽 끝에 넣고, KEYS[1] 에서 지운다
  #> 넣기와 지우기가 같은 스크립트 안이라 다른 작업자가 끼어들지 못한다
  redis.call('RPUSH', KEYS[2], job)
  redis.call('ZREM', KEYS[1], job)
  #]
end
return #due
EOF
redis-cli -p 6393 EVAL "$(cat /tmp/due.lua)" 2 delayed jobs "$(date +%s)"
'''),
})

if __name__ == '__main__':
    preview(b)
