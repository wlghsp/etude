import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1203: 메시지 큐 단원 147(메시지 큐 기초) 실습. 이 단원은 퀴즈(58·66·101·86)만 있어, 개념을 진짜 Redis Stream 으로 손에 익힌다.
# 근거: 2026-12-15 미들웨어 나누기 뒤 메시지 큐 실습 비율이 낮다(단원 147 은 실습 0). 백로그 gap_middleware.md D9(큐 vs 로그, 전달 보장, 멱등).
# 샌드박스 linux: 이미지의 redis-server(6.0) Stream 을 Kafka 토픽·컨슈머 그룹 대신 쓴다. 할당 방식(RangeAssignor) 문제만 계산형이다.
#   값은 실행마다 무작위이고 정답은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다. 1040 과 같은 방식).
# 비교한 세트: 1040(Stream: 그룹 시작 위치 0/$, lag 세기, SETID 되돌리기, DLQ, XTRIM), 1053(List 작업 큐: RPOPLPUSH, 되살리기, Pub/Sub, LTRIM, 지연 큐),
#   964(DB 분야 Stream XCLAIM), 1110(DB 아웃박스: 릴레이 중복·CRC32 로 파티션 고르기), 101·58(퀴즈: 전달 보장 짝, 파티션보다 많은 컨슈머, 자동 커밋).
#   새 각도: 같은 그룹은 나눠 받고 다른 그룹은 모두 받는다(경쟁 소비자 대 팬아웃), 꺼내면 사라지는 큐와 다시 읽는 로그, ack(커밋) 시점을
#   스크립트에서 고쳐 유실 막기, 생산자 재전송에도 한 번만 반영하는 소비자(event_id 로 거르기), 여러 토픽에서 Range 할당이 한쪽에 몰리는 것.
#   1040 의 그룹 생성 위치·lag·SETID·DLQ·XTRIM 과 1053 의 List 명령은 풀이에 쓰지 않는다.

R = "redis-cli -p 6395"
L = '/srv/lab'


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


COMMON = r'''set -e
cd /
R="redis-cli -p 6395"
rm -rf /srv/lab /tmp/*.txt /var/tmp/.lab_*; mkdir -p /srv/lab
redis-cli -p 6395 shutdown nosave >/dev/null 2>&1 || true
redis-server --port 6395 --save "" --appendonly no --daemonize yes >/dev/null
for i in $(seq 1 40); do $R ping 2>/dev/null | grep -q PONG && break; sleep 0.25; done
$R FLUSHALL >/dev/null
'''


def setup(body):
    script = COMMON + body
    return put('/var/tmp/.s.sh', script) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


IDS = "grep -E '^[0-9]+-[0-9]+$'"

# 1: mail 그룹의 w1 이 앞쪽 K 개를 받아 갔다. audit 그룹은 만들어만 두었다
S1 = setup(r'''N=$(( 12 + RANDOM % 9 )); K=$(( 3 + RANDOM % 4 ))
for i in $(seq 1 $N); do $R XADD orders '*' order_id "o$(( 1000 + RANDOM % 9000 ))$i" >/dev/null; done
$R XGROUP CREATE orders mail 0 >/dev/null; $R XGROUP CREATE orders audit 0 >/dev/null
$R XREADGROUP GROUP mail w1 COUNT $K STREAMS orders '>' >/dev/null
echo "$N $K" > /var/tmp/.lab_answer
$R XPENDING orders mail - + 100 w1 | grep -E '^[0-9]+-[0-9]+$' | sort > /var/tmp/.lab_w1
''')

# 2: 같은 이벤트를 List(큐)와 Stream(로그)에 보냈고, 둘 다 이미 처리됐다
S2 = setup(r'''N=$(( 30 + RANDOM % 15 )); c=0
for i in $(seq 1 $N); do
  case $(( RANDOM % 3 )) in 0) t=order;; 1) t=payment;; *) t=refund;; esac
  h=$(( 8 + RANDOM % 3 )); m=$(( RANDOM % 60 ))
  [ $i = 1 ] && { t=refund; h=9; }
  ts=$(printf '2026-12-14 %02d:%02d' $h $m)
  [ $t = refund ] && [ $h = 9 ] && c=$(( c + 1 ))
  $R XADD events '*' type $t ts "$ts" >/dev/null
  $R LPUSH jobs "$t $ts" >/dev/null
done
# 작업자가 List 에서 모두 꺼내 갔고, mail 그룹은 Stream 을 모두 받아 처리 확인(ack)했다
while [ -n "$($R RPOP jobs)" ]; do :; done
$R XGROUP CREATE events mail 0 >/dev/null
for id in $($R XREADGROUP GROUP mail m1 COUNT 1000 STREAMS events '>' | grep -E '^[0-9]+-[0-9]+$'); do $R XACK events mail $id >/dev/null; done
echo $c > /var/tmp/.lab_answer; echo $N > /var/tmp/.lab_len
''')

# 3: 받자마자 ack 하는 소비자 스크립트. 처리하다 죽으면 그 메시지를 잃는다
PROCESS3 = '''#!/bin/sh
# 결제 하나를 처리한다. CRASH_ON 에 적힌 주문을 만나면 처리 도중 죽는다(장애 흉내)
[ -n "$CRASH_ON" ] && [ "$1" = "$CRASH_ON" ] && exit 1
sleep 0.05
exit 0
'''
CONSUMER3 = '''#!/bin/sh
# 결제 이벤트를 하나씩 받아 처리한다
R="redis-cli -p 6395"
while :; do
  msg=$($R XREADGROUP GROUP billing c1 COUNT 1 STREAMS payments '>')
  [ -n "$msg" ] || break
  id=$(echo "$msg" | sed -n 2p)
  order=$(echo "$msg" | sed -n 4p)
  $R XACK payments billing "$id" >/dev/null
  /srv/lab/process.sh "$order" || exit 1
  echo "$order" >> /srv/lab/processed.log
done
'''
S3 = setup(put(f'{L}/process.sh', PROCESS3) + '\n' + put(f'{L}/consumer.sh', CONSUMER3) + r'''
chmod +x /srv/lab/process.sh /srv/lab/consumer.sh
for i in $(seq 1 6); do $R XADD payments '*' order_id "p$(( 1000 + RANDOM % 9000 ))$i" >/dev/null; done
$R XGROUP CREATE payments billing 0 >/dev/null
''')

# 채점: 스트림을 새로 만들고 학습자 스크립트를 돌린다. process.sh 는 원래 내용으로 다시 써 둔다
RESET3 = (put(f'{L}/process.sh', PROCESS3) + f'; chmod +x {L}/process.sh; {R} DEL payments >/dev/null; : > {L}/processed.log; '
          f'for i in 1 2 3 4 5 6; do {R} XADD payments "*" order_id "q$i" >/dev/null; done; {R} XGROUP CREATE payments billing 0 >/dev/null; ')

# 4: 생산자가 재전송한 이벤트(같은 event_id, 다른 메시지 ID)를 두 번 더하는 소비자
APPLY4 = '''#!/bin/sh
# 포인트 적립 이벤트를 받아 사용자 잔액(balance:사용자)에 더한다
R="redis-cli -p 6395"
while :; do
  msg=$($R XREADGROUP GROUP points w1 COUNT 1 STREAMS points.events '>')
  [ -n "$msg" ] || break
  id=$(echo "$msg" | sed -n 2p)
  ev=$(echo "$msg" | sed -n 4p)
  user=$(echo "$msg" | sed -n 6p)
  amount=$(echo "$msg" | sed -n 8p)
  $R INCRBY "balance:$user" "$amount" >/dev/null
  $R XACK points.events points "$id" >/dev/null
done
'''
S4 = setup(put(f'{L}/apply.sh', APPLY4) + r'''
chmod +x /srv/lab/apply.sh
n=0
for i in $(seq 1 8); do
  ev="ev-$(( 10000 + RANDOM % 89999 ))"; u=$(( RANDOM % 2 )); [ $u = 0 ] && u=alice || u=bob; a=$(( 10 * (1 + RANDOM % 9) ))
  $R XADD points.events '*' event_id $ev user $u amount $a >/dev/null
  # 생산자가 응답을 못 받아 몇 건은 다시 보냈다
  if [ $(( RANDOM % 3 )) = 0 ] || [ $i = 2 ]; then $R XADD points.events '*' event_id $ev user $u amount $a >/dev/null; fi
done
$R XGROUP CREATE points.events points 0 >/dev/null
''')

# 채점용 데이터: 재전송 3건이 섞인 이벤트 9건. 한 번씩만 더하면 alice 70, bob 90
EVENTS4 = [('e1', 'alice', 10), ('e2', 'bob', 20), ('e2', 'bob', 20), ('e3', 'alice', 30), ('e4', 'bob', 40),
           ('e3', 'alice', 30), ('e5', 'alice', 30), ('e6', 'bob', 30), ('e6', 'bob', 30)]
RESET4 = (f'{R} FLUSHALL >/dev/null; '
          + ''.join(f'{R} XADD points.events "*" event_id {e} user {u} amount {a} >/dev/null; ' for e, u, a in EVENTS4)
          + f'{R} XGROUP CREATE points.events points 0 >/dev/null; sh {L}/apply.sh >/dev/null 2>&1; ')
BAL_OK = f'[ "$({R} GET balance:alice)" = 70 ] && [ "$({R} GET balance:bob)" = 90 ]'

# 5: RangeAssignor 로 나눌 때 가장 많이 받는 멤버
S5 = r'''rm -rf /srv/lab /tmp/*.txt /var/tmp/.lab_*; mkdir -p /srv/lab; awk '
BEGIN{ srand(); c=3+int(rand()*2); nt=3; split("orders payments refunds", tn, " ");
  do { one=0; ok=1; for(t=1;t<=nt;t++){ p[t]=c+1+int(rand()*7); r=p[t]%c; if(r==0) ok=0; if(r==1) one=1 } } while(!ok || !one);
  for(i=1;i<=c;i++){ m[i]=sprintf("billing-%04x-%04x%04x-%04x", int(rand()*65536), int(rand()*65536), int(rand()*65536), int(rand()*65536)) }
  f="/srv/lab/group.txt";
  print "그룹: billing   할당 방식(partition.assignment.strategy): RangeAssignor\n" > f;
  print "구독하는 토픽과 파티션 수" > f; for(t=1;t<=nt;t++) printf "  %-10s %d\n", tn[t], p[t] > f;
  print "\n그룹 멤버 ID (참여한 순서)" > f; for(i=1;i<=c;i++) print "  " m[i] > f;
  # 사전 순으로 첫 멤버를 찾는다
  first=m[1]; for(i=2;i<=c;i++) if(m[i]<first) first=m[i];
  tot=0; for(t=1;t<=nt;t++) tot+=int(p[t]/c)+((p[t]%c)>0?1:0);
  print first "\n" tot > "/var/tmp/.lab_answer" }'
'''


def first_line(f, n=1):
    return f'[ -s /var/tmp/.lab_answer ] && [ "$(grep . {f} | sed -n {n}p | tr -d " \\t")" = "$(sed -n {n}p /var/tmp/.lab_answer)" ]'


b = SetBuilder(1203, '메시지 큐 기초 손연습: 나눠 받기와 모두 받기, 다시 읽을 수 있는 로그, 처리 확인 시점, 두 번 와도 한 번만, 파티션 할당',
               '앞 퀴즈에서 본 컨슈머 그룹·오프셋 커밋·전달 보장·멱등을 진짜 메시지 저장소로 손에 익힙니다. 샌드박스의 Redis Stream 은 Kafka 토픽처럼 '
               '메시지를 순서대로 쌓아 두고, 그룹마다 어디까지 전달했는지와 받았지만 처리 확인(ack)을 안 한 메시지를 따로 기억합니다. '
               '같은 그룹과 다른 그룹의 차이, 꺼내면 사라지는 큐와 다시 읽을 수 있는 로그, ack 를 언제 해야 잃지 않는지, 같은 이벤트가 두 번 와도 한 번만 반영하기, '
               '여러 토픽을 구독할 때 파티션이 한 멤버에 몰리는 이유를 직접 확인합니다.',
               'linux', '메시지 큐', 147, 110, '📨',
               [{"title": "Redis Streams 소개", "url": "https://redis.io/docs/latest/develop/data-types/streams/"},
                {"title": "XREADGROUP", "url": "https://redis.io/docs/latest/commands/xreadgroup/"},
                {"title": "XPENDING", "url": "https://redis.io/docs/latest/commands/xpending/"},
                {"title": "Kafka: Consumer configs (partition.assignment.strategy)", "url": "https://kafka.apache.org/documentation/#consumerconfigs_partition.assignment.strategy"}], 1203)
b.use_case = '메시지 소비자를 새로 만들거나 고칠 때, 메시지를 잃거나 두 번 반영하지 않게 ack 시점과 중복 거르기를 직접 정할 수 있어요.'

# 1
b.nt('같은 그룹은 나눠 받고, 다른 그룹은 모두 받는다',
     f'`orders` 스트림에 주문 이벤트가 쌓여 있습니다. 메일 서비스는 `mail` 그룹, 감사 기록 서비스는 `audit` 그룹으로 읽습니다(두 그룹 모두 만들어져 있습니다). '
     '`mail` 그룹의 작업자 `w1` 이 앞쪽 몇 개를 이미 받아 갔습니다.\n\n'
     '1. 메일 일을 나누려고 작업자 `w2` 를 `mail` 그룹에 붙입니다. `w2` 가 **아직 이 그룹의 누구도 받지 않은 나머지 메시지를 모두** 받아 가게 하세요. `w1` 이 받은 메시지를 다시 받으면 안 됩니다.\n'
     '2. `audit` 그룹의 소비자 `a1` 이 스트림의 메시지를 **모두** 받아 가게 하세요.\n\n'
     '처리 확인(ack)은 하지 않습니다. 그룹으로 받는 명령은 `XREADGROUP GROUP 그룹 소비자 COUNT 개수 STREAMS 스트림 >` 입니다. 끝의 `>` 는 "이 그룹에 아직 전달되지 않은 메시지" 라는 뜻입니다. '
     f'Redis 는 `{R}` 로 접속합니다.',
     '`XLEN 스트림` 은 메시지 수, `XPENDING 스트림 그룹` 은 그룹이 전달했지만 ack 를 기다리는 수와 소비자별 수를 보여 줍니다. COUNT 를 넉넉히 주면 남은 것을 한 번에 받습니다.',
     f"R='{R}'\n$R XLEN orders\n$R XPENDING orders mail\n$R XREADGROUP GROUP mail w2 COUNT 1000 STREAMS orders '>'\n"
     "$R XREADGROUP GROUP audit a1 COUNT 1000 STREAMS orders '>'\n$R XPENDING orders mail\n$R XPENDING orders audit\n\n"
     "# 같은 그룹 안의 소비자는 메시지를 나눠 받는다(큐처럼 경쟁 소비자). 그룹이 다르면 각 그룹이 모든 메시지를 받는다(팬아웃).\n"
     "# Kafka 도 같다: 같은 group.id 의 컨슈머는 파티션을 나눠 읽고, 다른 group.id 는 토픽 전체를 따로 읽는다",
     S1,
     [chk('w1 이 받은 메시지는 그대로 w1 에게 있다',
          f'[ -s /var/tmp/.lab_w1 ] && [ "$({R} XPENDING orders mail - + 1000 w1 | {IDS} | sort | tr "\\n" " ")" = "$(tr "\\n" " " < /var/tmp/.lab_w1)" ]'),
      chk('w2 가 나머지를 모두 받았다',
          f'n=$(cut -d" " -f1 /var/tmp/.lab_answer); k=$(cut -d" " -f2 /var/tmp/.lab_answer); [ "$({R} XPENDING orders mail - + 1000 w2 | {IDS} | wc -l)" = $(( n - k )) ]'),
      chk('mail 그룹에서 같은 메시지를 두 번 받지 않았다',
          f'[ "$({R} XPENDING orders mail | head -1)" = "$({R} XLEN orders)" ] && {R} XPENDING orders mail - + 1000 | paste - - - - | awk \'$4 != 1 {{bad=1}} END {{exit bad}}\''),
      chk('a1 이 모든 메시지를 받았다',
          f'[ "$({R} XPENDING orders audit - + 1000 a1 | {IDS} | wc -l)" = "$({R} XLEN orders)" ]')])

# 2
b.nt('꺼내면 사라지는 큐, 다시 읽을 수 있는 로그',
     f'어제(2026-12-14) 결제 이벤트를 두 곳에 똑같이 보냈습니다. 하나는 Redis List `jobs`(큐처럼 쓰는 목록, 작업자가 `RPOP` 으로 꺼내 감), 하나는 Stream `events`(`mail` 그룹이 받아 처리 확인함)입니다. 둘 다 이미 처리가 끝났습니다.\n\n'
     '정산팀이 **어제 09:00~09:59 사이의 `refund` 이벤트 수**를 다시 세어 달라고 합니다. 세어서 숫자만 `/tmp/refunds.txt` 에 쓰세요. 이벤트를 지우거나 새로 넣지 마세요.\n\n'
     f'Redis 는 `{R}` 로 접속합니다. `LLEN 키` 는 목록 길이, `XRANGE 스트림 - +` 는 스트림의 메시지를 처음(`-`)부터 끝(`+`)까지 보여 줍니다.',
     '먼저 두 곳에 무엇이 남아 있는지 보세요. XRANGE 출력은 메시지마다 ID, 칸 이름, 값이 한 줄씩 이어집니다. `paste - - - - -` 로 다섯 줄을 한 줄로 붙이면 세기 쉽습니다.',
     f"R='{R}'\n$R LLEN jobs\n$R XLEN events\n$R XRANGE events - + | paste - - - - - | head -3\n"
     "$R XRANGE events - + | paste - - - - - | grep -P '\\trefund\\t' | grep -c '2026-12-14 09:' > /tmp/refunds.txt\ncat /tmp/refunds.txt\n\n"
     "# 큐(List, RabbitMQ 큐)는 소비자가 꺼내 처리하면 메시지가 사라진다. 로그(Stream, Kafka 토픽)는 다 읽은 뒤에도 보관 기간 동안 남아 있어 다시 읽을 수 있다.\n"
     "# 그래서 로그에는 새 소비자를 나중에 붙이거나, 버그를 고친 뒤 다시 처리하는 일이 가능하다",
     S2,
     [chk('/tmp/refunds.txt 에 숫자를 썼다', 'grep -qxE "[0-9]+" /tmp/refunds.txt'),
      chk('센 수가 맞다', '[ "$(cat /tmp/refunds.txt)" = "$(cat /var/tmp/.lab_answer)" ]'),
      chk('이벤트는 그대로다', f'[ "$({R} XLEN events)" = "$(cat /var/tmp/.lab_len)" ]')])

# 3
b.nt('처리 확인(ack)은 언제 해야 잃지 않을까',
     f'결제 소비자 `{L}/consumer.sh` 는 `payments` 스트림에서 메시지를 하나씩 받아 `{L}/process.sh` 로 처리하고, 끝나면 `{L}/processed.log` 에 주문 번호를 적습니다. '
     '그런데 처리 도중 작업자가 죽으면 그 결제가 다시 오지 않고 사라집니다.\n\n'
     '`consumer.sh` 를 고쳐, 처리 도중 죽은 메시지는 처리 확인(ack)되지 않은 채 그룹에 남게(나중에 다시 처리할 수 있게) 하세요. 정상으로 처리한 메시지는 모두 ack 되어야 합니다. '
     f'`process.sh` 는 고치지 마세요(채점이 원래대로 되돌려 놓고 확인합니다). 시험해 보려면 `CRASH_ON=주문번호 sh {L}/consumer.sh` 처럼 실행하면 그 주문에서 죽습니다.',
     '`XACK 스트림 그룹 ID` 는 "이 메시지 처리를 끝냈다" 를 그룹에 알립니다. XACK 가 호출되는 시점과, 처리가 실패해 exit 하는 시점의 선후를 따라가 보세요.',
     f"cat {L}/consumer.sh\ncat > {L}/consumer.sh <<'EOF'\n#!/bin/sh\n# 결제 이벤트를 하나씩 받아 처리한다\nR=\"redis-cli -p 6395\"\nwhile :; do\n"
     "  msg=$($R XREADGROUP GROUP billing c1 COUNT 1 STREAMS payments '>')\n  [ -n \"$msg\" ] || break\n  id=$(echo \"$msg\" | sed -n 2p)\n  order=$(echo \"$msg\" | sed -n 4p)\n"
     "  /srv/lab/process.sh \"$order\" || exit 1\n  echo \"$order\" >> /srv/lab/processed.log\n  $R XACK payments billing \"$id\" >/dev/null\ndone\nEOF\n"
     f"sh {L}/consumer.sh\n{R} XPENDING payments billing\n\n"
     "# 받자마자 ack(커밋)하고 처리하면 at-most-once: 처리 중에 죽으면 그 메시지는 잃는다.\n"
     "# 처리한 뒤 ack 하면 at-least-once: 죽은 메시지는 pending 에 남아 다시 처리할 수 있다. 대신 처리와 ack 사이에 죽으면 두 번 처리될 수 있다(다음 문제)",
     S3,
     [chk('consumer.sh 가 있다', f'[ -s {L}/consumer.sh ]'),
      chk('처리 도중 죽은 메시지만 ack 되지 않고 남는다',
          RESET3 + f'CRASH_ON=q3 sh {L}/consumer.sh >/dev/null 2>&1; '
          f'[ "$({R} XPENDING payments billing | head -1)" = 1 ] && '
          f'[ "$({R} XRANGE payments "$({R} XPENDING payments billing | sed -n 2p)" + COUNT 1 | sed -n 3p)" = q3 ] && '
          f'[ "$(tr "\\n" " " < {L}/processed.log)" = "q1 q2 " ]'),
      chk('정상일 때는 모두 처리하고 모두 ack 한다',
          RESET3 + f'sh {L}/consumer.sh >/dev/null 2>&1; [ "$({R} XPENDING payments billing | head -1)" = 0 ] && '
          f'[ "$(tr "\\n" " " < {L}/processed.log)" = "q1 q2 q3 q4 q5 q6 " ]')])

# 4
b.nt('같은 이벤트가 두 번 와도 한 번만 더하기',
     f'포인트 적립 소비자 `{L}/apply.sh` 는 `points.events` 스트림의 이벤트(칸: `event_id`, `user`, `amount`)를 받아 `balance:사용자` 키에 금액을 더합니다. '
     '생산자는 응답을 못 받으면 **같은 event_id 로 이벤트를 다시 보내서**, 스트림에는 메시지 ID 는 다르지만 event_id 가 같은 이벤트가 섞여 있습니다. 지금은 그런 이벤트를 두 번 더합니다.\n\n'
     '`apply.sh` 를 고쳐 **같은 event_id 는 한 번만** 잔액에 더하게 하세요. 받은 메시지는 중복이어도 모두 ack 해야 합니다. 이미 반영한 event_id 는 **같은 Redis 에 기록**하세요'
     '(채점은 Redis 를 비우고 새 이벤트로 두 번 돌려 봅니다). 고친 뒤 `sh /srv/lab/apply.sh` 로 실행해 볼 수 있습니다.',
     '`SET 키 값 NX` 는 키가 없을 때만 넣고 `OK` 를 돌려주며, 이미 있으면 아무것도 돌려주지 않습니다. `SADD 집합 값` 은 새로 넣었으면 1, 이미 있었으면 0 을 돌려줍니다. 둘 중 하나로 "처음 보는 event_id 인가" 를 한 번에 확인하고 표시할 수 있습니다.',
     f"cat {L}/apply.sh\ncat > {L}/apply.sh <<'EOF'\n#!/bin/sh\n# 포인트 적립 이벤트를 받아 사용자 잔액(balance:사용자)에 더한다\nR=\"redis-cli -p 6395\"\nwhile :; do\n"
     "  msg=$($R XREADGROUP GROUP points w1 COUNT 1 STREAMS points.events '>')\n  [ -n \"$msg\" ] || break\n  id=$(echo \"$msg\" | sed -n 2p)\n  ev=$(echo \"$msg\" | sed -n 4p)\n"
     "  user=$(echo \"$msg\" | sed -n 6p)\n  amount=$(echo \"$msg\" | sed -n 8p)\n"
     "  if [ \"$($R SET \"done:$ev\" 1 NX)\" = OK ]; then\n    $R INCRBY \"balance:$user\" \"$amount\" >/dev/null\n  fi\n"
     "  $R XACK points.events points \"$id\" >/dev/null\ndone\nEOF\n"
     f"sh {L}/apply.sh\n{R} MGET balance:alice balance:bob\n\n"
     "# at-least-once 에서는 중복이 생긴다(생산자 재전송, ack 전에 죽은 소비자). 메시지 ID 가 아니라 업무 ID(event_id)로 걸러야 재전송도 막는다.\n"
     "# 실제로는 '반영' 과 '기록' 을 한 트랜잭션에 넣는다(여기서는 SET NX 를 먼저 해서, 그 사이에 죽으면 반영이 빠질 수 있다). 기록에는 EX 로 보관 기간을 준다",
     S4,
     [chk('apply.sh 가 있다', f'[ -s {L}/apply.sh ]'),
      chk('같은 event_id 는 한 번만 더한다', RESET4 + BAL_OK),
      chk('받은 메시지를 중복까지 모두 ack 한다', RESET4 + f'[ "$({R} XPENDING points.events points | head -1)" = 0 ]'),
      chk('같은 이벤트를 다시 받아도 잔액이 그대로다',
          RESET4 + f'{R} XGROUP SETID points.events points 0 >/dev/null; sh {L}/apply.sh >/dev/null 2>&1; ' + BAL_OK)])

# 5
b.nt('여러 토픽을 구독하면 한 멤버에 몰리는 파티션',
     f'Kafka 컨슈머 그룹 `billing` 이 토픽 여러 개를 구독합니다. 그룹 설정과 토픽별 파티션 수, 멤버 ID 가 `{L}/group.txt` 에 있습니다. 할당 방식은 RangeAssignor 입니다.\n\n'
     'RangeAssignor 는 **토픽마다 따로**, 파티션을 번호 순으로, 멤버를 **멤버 ID 사전 순**으로 늘어놓고 파티션 수를 멤버 수로 나눠 앞에서부터 나눠 줍니다. 나누어떨어지지 않으면 **앞쪽 멤버가 하나씩 더** 받습니다.\n\n'
     '모든 토픽을 합쳐 파티션을 가장 많이 받는 멤버 ID 를 `/tmp/assign.txt` 첫 줄에, 그 멤버가 받는 파티션 수의 합을 둘째 줄에 쓰세요.',
     '참여한 순서가 아니라 ID 사전 순입니다. `sort` 로 정렬해 보세요. 한 토픽에서 멤버 하나가 받는 수는 "몫" 이거나 "몫 + 1" 입니다.',
     f"cat {L}/group.txt\ngrep -E '^  billing-' {L}/group.txt | sort | head -1 | tr -d ' ' > /tmp/assign.txt\n"
     f"c=$(grep -cE '^  billing-' {L}/group.txt)\nawk -v c=$c '$1~/^(orders|payments|refunds)$/ {{s += int($2/c) + ($2%c > 0)}} END {{print s}}' {L}/group.txt >> /tmp/assign.txt\ncat /tmp/assign.txt\n\n"
     "# 토픽마다 앞쪽 멤버가 나머지를 받으니, 토픽이 많을수록 사전 순 첫 멤버에 파티션이 몰린다.\n"
     "# 고르게 나누려면 partition.assignment.strategy 를 RoundRobinAssignor 나 CooperativeStickyAssignor 로 바꾼다",
     S5,
     [chk('/tmp/assign.txt 가 두 줄이다', '[ "$(grep -c . /tmp/assign.txt)" = 2 ]'),
      chk('가장 많이 받는 멤버가 맞다', first_line('/tmp/assign.txt', 1)),
      chk('그 멤버가 받는 파티션 수가 맞다', first_line('/tmp/assign.txt', 2))])

b.choice('Range 할당이 한 멤버에 몰릴 때',
         '컨슈머 그룹이 토픽 다섯 개를 구독하는데, RangeAssignor 때문에 멤버 하나가 다른 멤버보다 파티션을 훨씬 많이 받습니다. 고르게 나누려면 무엇을 바꾸나요?',
         '파티션을 멤버에게 어떻게 나눠 줄지 정하는 설정(partition.assignment.strategy)을 떠올려 보세요.',
         ['할당 방식을 RoundRobin 이나 CooperativeSticky 로 바꾼다',
          'auto.offset.reset 을 earliest 로 바꿔 처음부터 읽게 한다',
          'enable.auto.commit 을 false 로 바꿔 수동 커밋으로 한다',
          '토픽마다 replication factor 를 멤버 수만큼 늘린다'], 0,
         'RangeAssignor 는 토픽마다 따로 나누므로 나머지가 매번 사전 순 앞쪽 멤버에게 갑니다. RoundRobinAssignor 는 모든 토픽의 파티션을 한 줄로 늘어놓고 돌아가며 나누고, '
         'CooperativeStickyAssignor 는 고르게 나누면서 리밸런싱 때 옮기는 파티션을 줄입니다. auto.offset.reset 은 시작 위치, 자동 커밋은 커밋 시점, replication factor 는 복제본 수라 할당과 관계없습니다.')

b.fill('처리를 끝냈다고 알리기',
       '`billing` 그룹으로 받은 `payments` 스트림의 메시지 `1765700000000-0` 을 처리했습니다. 그룹에 처리 끝을 알려 pending 목록에서 빼는 명령의 빈칸을 고르세요.',
       'Kafka 의 오프셋 커밋에 해당하는 일입니다. 메시지를 지우는 명령과 헷갈리지 마세요.',
       '{0} payments billing 1765700000000-0',
       ['XACK', 'XDEL', 'XTRIM', 'XCLAIM'], [0],
       '`XACK` 은 그룹의 pending 목록에서 메시지를 빼서 "처리 끝" 으로 기록합니다. 메시지 자체는 스트림에 남아 다른 그룹이 계속 읽을 수 있습니다. XDEL·XTRIM 은 스트림에서 메시지를 지우고, XCLAIM 은 다른 소비자의 pending 메시지를 넘겨받습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: '''# jobs 는 작업자가 다 꺼내 가서 비었고, events 에는 처리한 뒤에도 그대로 남아 있다
redis-cli -p 6395 LLEN jobs
redis-cli -p 6395 XLEN events

# 이벤트 하나가 5줄로 나온다. 한 줄로 붙여 refund 와 09시대만 고른다
redis-cli -p 6395 XRANGE events - + | paste - - - - - | grep refund | grep '2026-12-14 09:'
redis-cli -p 6395 XRANGE events - + | paste - - - - - | grep refund | grep -c '2026-12-14 09:' > /tmp/refunds.txt
cat /tmp/refunds.txt

# 큐(List, RabbitMQ 큐)는 소비자가 꺼내 처리하면 메시지가 사라진다. 로그(Stream, Kafka 토픽)는 다 읽은 뒤에도 보관 기간 동안 남아 있어 다시 읽을 수 있다.
# 그래서 로그에는 새 소비자를 나중에 붙이거나, 버그를 고친 뒤 다시 처리하는 일이 가능하다''',
    3: '''cat /srv/lab/consumer.sh

# ack 를 처리가 끝난 뒤로 옮긴다. 처리하다 죽으면 이 줄까지 오지 못해 메시지가 그룹에 남는다
```edit /srv/lab/consumer.sh
   order=$(echo "$msg" | sed -n 4p)
-  $R XACK payments billing "$id" >/dev/null
   /srv/lab/process.sh "$order" || exit 1
   echo "$order" >> /srv/lab/processed.log
+  $R XACK payments billing "$id" >/dev/null
 done
```

sh /srv/lab/consumer.sh
redis-cli -p 6395 XPENDING payments billing

# 받자마자 ack(커밋)하고 처리하면 at-most-once: 처리 중에 죽으면 그 메시지는 잃는다.
# 처리한 뒤 ack 하면 at-least-once: 죽은 메시지는 pending 에 남아 다시 처리할 수 있다. 대신 처리와 ack 사이에 죽으면 두 번 처리될 수 있다(다음 문제)''',
    4: '''cat /srv/lab/apply.sh

# event_id 를 키로 남긴다. SET … NX 는 처음 보는 event_id 일 때만 OK 를 돌려주므로, 그때만 더한다
```edit /srv/lab/apply.sh
   amount=$(echo "$msg" | sed -n 8p)
-  $R INCRBY "balance:$user" "$amount" >/dev/null
+  if [ "$($R SET "done:$ev" 1 NX)" = OK ]; then
+    $R INCRBY "balance:$user" "$amount" >/dev/null
+  fi
   $R XACK points.events points "$id" >/dev/null
```

sh /srv/lab/apply.sh
redis-cli -p 6395 MGET balance:alice balance:bob

# at-least-once 에서는 중복이 생긴다(생산자 재전송, ack 전에 죽은 소비자). 메시지 ID 가 아니라 업무 ID(event_id)로 걸러야 재전송도 막는다.
# 실제로는 '반영' 과 '기록' 을 한 트랜잭션에 넣는다(여기서는 SET NX 를 먼저 해서, 그 사이에 죽으면 반영이 빠질 수 있다). 기록에는 EX 로 보관 기간을 준다''',
    5: EX + '''cat /srv/lab/group.txt

# 멤버 ID 를 사전 순으로 늘어놓는다. 나머지는 늘 앞쪽 멤버가 받으니 첫 멤버가 가장 많이 받는다
grep '  billing-' /srv/lab/group.txt | sort

# 토픽마다 파티션 수를 멤버 수(3)로 나눠 올린 값이 첫 멤버의 몫이다. 셋을 더한다
echo 'billing-03b6-e47d6731-2268' > /tmp/assign.txt
echo $(( 4 + 3 + 3 )) >> /tmp/assign.txt
cat /tmp/assign.txt

# 토픽마다 앞쪽 멤버가 나머지를 받으니, 토픽이 많을수록 사전 순 첫 멤버에 파티션이 몰린다.
# 고르게 나누려면 partition.assignment.strategy 를 RoundRobinAssignor 나 CooperativeStickyAssignor 로 바꾼다''',
})

if __name__ == '__main__':
    preview(b)
