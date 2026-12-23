import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1040: 미들웨어 단원 19(메시징·CDC) 실습 — Kafka 실습 89 바로 뒤에 둔다.
# 근거: 2026-12-04 미들웨어 공개 준비(Jiho "미들웨어 보강부터 가시죠"). 단원 19 는 7세트 중 실습이 89(Kafka 출력 읽기)·1012(RabbitMQ 출력 읽기) 둘뿐이라
#   실습 비율이 11% 였고, 둘 다 샘플 출력을 읽는 방식이었다. 번호 1040~1059 는 미들웨어 공개 준비용(2026-12-04 실습 비중 스레드와 나눔).
# 샌드박스 linux: 이미지에 들어 있는 진짜 redis-server(6.0)의 Stream 으로 컨슈머 그룹을 직접 다룬다. Kafka·RabbitMQ 는 이미지에 없어서,
#   같은 개념(그룹의 읽은 위치 = 오프셋, 받았지만 처리 확인 안 한 메시지 = pending, 처리가 밀린 정도 = lag, 오프셋 되돌리기, DLQ, 보관 한도)을
#   실제 명령으로 겪게 한다. Redis 6.0 이라 XINFO 의 lag 필드·XTRIM MINID·배타 범위 "(" 는 없다. 6.2 이상 명령을 풀이에 쓰지 않는다.
#   값은 실행마다 무작위이고 정답은 /var/tmp/.lab_answer 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다. 1012 와 같은 방식).
# 비교한 세트: 964(DB, Redis Stream: 죽은 작업자의 pending 을 XCLAIM 으로 넘겨받기), 89(Kafka lag·ISR 출력 계산), 101·114(Kafka 개념·상황집 퀴즈),
#   1012(RabbitMQ 출력), 100·115(동시성·멱등). 겹치지 않게 964 의 "넘겨받기" 는 빼고, 그룹 시작 위치·lag·오프셋 되돌리기·DLQ·보관 정리만 다룬다.

R = "redis-cli -p 6391"

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

# 공통: 6391 포트 Redis 를 비운 채로 띄우고, 사건(이벤트)을 분 단위 ID 로 넣는 함수 add 를 둔다.
COMMON = r'''set -e
R="redis-cli -p 6391"
rm -f /tmp/*.txt /var/tmp/.lab_answer; mkdir -p /srv/lab
redis-cli -p 6391 shutdown nosave >/dev/null 2>&1 || true
redis-server --port 6391 --save "" --appendonly no --daemonize yes >/dev/null
for i in $(seq 1 40); do $R ping 2>/dev/null | grep -q PONG && break; sleep 0.25; done
$R FLUSHALL >/dev/null
BASE=$(( 1764900000000 + (RANDOM % 1000) * 86400000 ))
id_of() { echo "$(( BASE + ($1 - 1) * 60000 ))-0"; }
ts_of() { printf '%02d:%02d' $(( 9 + ($1 - 1) / 60 )) $(( ($1 - 1) % 60 )); }
add() { for i in $(seq 1 "$1"); do $R XADD orders "$(id_of "$i")" order_id "o$(( 1000 + RANDOM % 9000 ))$i" ts "$(ts_of "$i")" >/dev/null; done; }
# 그룹 g 의 소비자 c 가 메시지 n 개를 받아 간다
take() { $R XREADGROUP GROUP "$1" "$2" COUNT "$3" STREAMS orders '>' >/dev/null; }
# 그룹 g 에서 i..j 번째를 처리 확인(ack)
ack() { for i in $(seq "$2" "$3"); do $R XACK orders "$1" "$(id_of "$i")" >/dev/null; done; }
'''

def setup(body):
    script = COMMON + body
    return put('/var/tmp/.s.sh', script) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'

# 1: mail 그룹은 이미 다 처리했다. 새 stats 그룹이 지난 이벤트까지 받아야 한다
S1 = setup(r'''N=$(( 12 + RANDOM % 9 )); add $N
$R XGROUP CREATE orders mail 0 >/dev/null; take mail w1 100; ack mail 1 $N
''')

# 2: mail 그룹이 K 개를 받았고 그중 P 개를 아직 ack 하지 않았다. 남은 일 = P + (N-K)
S2 = setup(r'''N=$(( 25 + RANDOM % 16 )); K=$(( 10 + RANDOM % (N - 14) )); P=$(( 2 + RANDOM % 4 ))
add $N; $R XGROUP CREATE orders mail 0 >/dev/null; take mail w1 $K
# 앞에서부터 처리하다 가운데 P 개가 남았다
S=$(( 1 + RANDOM % (K - P) )); ack mail 1 $(( S - 1 )); ack mail $(( S + P )) $K
echo $(( P + N - K )) > /var/tmp/.lab_answer
''')

# 3: stats 그룹은 다 처리했다. 장애 시각부터 다시 처리하게 그룹 위치를 되돌린다
S3 = setup(r'''N=$(( 20 + RANDOM % 11 )); T=$(( 6 + RANDOM % (N - 10) ))
add $N; $R XGROUP CREATE orders stats 0 >/dev/null; take stats s1 100; ack stats 1 $N
cat > /srv/lab/incident.txt <<EOF
[장애 기록] stats 집계 작업
- $(ts_of $T) 이벤트부터 금액을 두 번 더하는 버그가 있었다 (그 앞 이벤트는 정상).
- 고친 코드를 배포했다. $(ts_of $T) 이벤트부터 끝까지 stats 그룹이 다시 처리해야 한다.
- 집계 결과 테이블의 해당 구간은 이미 지웠다.
EOF
echo "$(id_of $(( T - 1 ))) $(id_of $T) $N" > /var/tmp/.lab_answer
''')

# 4: 처리하다 계속 실패해 여러 번 다시 전달된 메시지(독성 메시지)를 DLQ 로
S4 = setup(r'''N=$(( 10 + RANDOM % 6 )); add $N
$R XGROUP CREATE orders mail 0 >/dev/null; take mail w1 100
# 처리 못 한 메시지 5개를 고른다: 앞의 2~3개는 3~5번, 나머지는 1~2번 전달된 상태로 만든다
idx=$(seq 1 $N | shuf | head -5); bad=$(( 2 + RANDOM % 2 )); n=0; : > /var/tmp/.lab_answer; : > /var/tmp/.keep
for i in $(seq 1 $N); do echo "$idx" | grep -qx "$i" || $R XACK orders mail "$(id_of $i)" >/dev/null; done
for i in $idx; do n=$(( n + 1 ))
  if [ $n -le $bad ]; then extra=$(( 2 + RANDOM % 3 )); echo "$(id_of $i)" >> /var/tmp/.lab_answer; else extra=$(( RANDOM % 2 )); echo "$(id_of $i)" >> /var/tmp/.keep; fi
  for k in $(seq 1 $extra); do $R XCLAIM orders mail w1 0 "$(id_of $i)" >/dev/null; done
done
echo $N > /var/tmp/.len
''')

# 5: 두 그룹 중 느린 그룹이 아직 처리하지 못한 메시지는 남기고 앞쪽만 지운다
S5 = setup(r'''N=$(( 30 + RANDOM % 11 )); A=$(( 20 + RANDOM % (N - 22) )); S=$(( 9 + RANDOM % 7 )); P=$(( 3 + RANDOM % (S - 4) ))
add $N
$R XGROUP CREATE orders mail 0 >/dev/null; take mail w1 $A; ack mail 1 $A
$R XGROUP CREATE orders stats 0 >/dev/null; take stats s1 $S; ack stats 1 $(( P - 1 )); ack stats $(( P + 2 )) $S
echo "$(( N - P + 1 )) $(id_of $P)" > /var/tmp/.lab_answer
$R XPENDING orders mail | head -1 > /var/tmp/.pm; $R XPENDING orders stats | head -1 > /var/tmp/.ps
''')

# 채점용: 그룹의 last-delivered-id, pending 수
LAST = lambda g: f"$({R} XINFO GROUPS orders | grep -A1 -x last-delivered-id | sed -n 2p | head -1)" if g is None else \
    f"$({R} XINFO GROUPS orders | paste - - - - - - - - | awk -v g={g} '$2==g {{print $8}}')"
PEND = lambda g: f"$({R} XPENDING orders {g} | head -1)"
LASTID = f"$({R} XREVRANGE orders + - COUNT 1 | head -1)"

b = SetBuilder(1040, 'Redis Stream 으로 해 보는 메시지 큐 운영: 그룹 시작 위치, 밀린 양, 오프셋 되돌리기, DLQ, 안전한 보관 정리',
               '앞 퀴즈에서 본 컨슈머 그룹·오프셋·lag·DLQ 를 진짜 메시지 저장소에서 직접 다뤄 봅니다. 샌드박스의 Redis Stream 은 Kafka 처럼 '
               '메시지를 순서대로 쌓아 두고, 그룹마다 어디까지 읽었는지(오프셋)와 받았지만 처리 확인을 안 한 메시지(pending)를 따로 기억합니다. '
               '그룹을 처음부터 읽게 만들기, 밀린 양 세기, 장애 시각부터 다시 처리하게 되돌리기, 계속 실패하는 메시지를 DLQ 로 빼기, 아직 필요한 메시지는 남기고 정리하기를 합니다.',
               'linux', '메시지 큐', 149, 0, '📮',
               [{"title": "Redis Streams 소개", "url": "https://redis.io/docs/latest/develop/data-types/streams/"},
                {"title": "XREADGROUP", "url": "https://redis.io/docs/latest/commands/xreadgroup/"},
                {"title": "XPENDING", "url": "https://redis.io/docs/latest/commands/xpending/"},
                {"title": "XGROUP SETID", "url": "https://redis.io/docs/latest/commands/xgroup-setid/"}], 1040)
b.use_case = '메시지 소비자를 새로 붙이거나 처리가 밀리거나 장애 뒤 다시 처리해야 할 때, 그룹 위치·밀린 양·DLQ·보관 정리를 직접 판단할 수 있어요.'

# 1
b.nt('새 서비스가 지난 이벤트까지 받게 그룹 만들기',
     f'`orders` 스트림에 주문 이벤트가 쌓여 있고, 메일 서비스(`mail` 그룹)는 이미 모두 처리했습니다. 통계 서비스를 새로 붙입니다. 통계는 **지금까지 쌓인 이벤트도 모두** 받아야 합니다.\n\n'
     f'`orders` 에 `stats` 그룹을 만들고, 그 그룹의 소비자 `s1` 이 쌓여 있는 이벤트를 **모두 받아 가게** 하세요. 처리 확인(ack)은 아직 하지 않습니다. `mail` 그룹은 건드리지 마세요.\n\n'
     f'Redis 는 `{R}` 로 접속합니다.',
     '그룹을 만들 때 마지막 인자로 어디부터 읽을지 정합니다. `$` 와 `0` 의 뜻이 다릅니다. 그룹으로 읽을 때 "아직 이 그룹에 전달되지 않은 것" 을 뜻하는 특수 ID 가 있습니다.',
     f"{R} XLEN orders\n{R} XGROUP CREATE orders stats 0\n{R} XREADGROUP GROUP stats s1 COUNT 1000 STREAMS orders '>'\n{R} XPENDING orders stats\n\n"
     "# 0 은 스트림의 처음부터, $ 는 그룹을 만든 뒤 새로 들어오는 것만이다. $ 로 만들면 지난 이벤트는 영영 받지 못한다(Kafka 의 auto.offset.reset=latest 와 같은 함정).\n"
     "# 받아 간 메시지는 ack 하기 전까지 그 소비자의 pending 목록에 남는다",
     S1,
     [chk('stats 그룹이 있다', f'{R} XINFO GROUPS orders | grep -qx stats'),
      chk('s1 이 쌓여 있던 이벤트를 모두 받아 갔다', f'[ "{PEND("stats")}" = "$({R} XLEN orders)" ]'),
      chk('mail 그룹은 그대로다', f'[ "{PEND("mail")}" = 0 ] && [ "{LAST("mail")}" = "{LASTID}" ]')])

# 2
b.nt('그룹이 얼마나 밀렸는지 세기',
     f'메일 발송이 늦다는 문의가 왔습니다. `mail` 그룹이 아직 끝내지 못한 메시지가 몇 개인지 세어 숫자만 `/tmp/lag.txt` 에 쓰세요. '
     '끝내지 못한 메시지는 **받아 갔지만 처리 확인(ack)을 안 한 것**과 **아직 받아 가지도 않은 것**을 합친 수입니다.\n\n'
     f'Redis 는 `{R}` 로 접속합니다. (이 Redis 는 6.0 이라 그룹 정보에 lag 칸이 없습니다.)',
     '받아 간 뒤 ack 를 기다리는 수는 그룹의 pending 요약에 나옵니다. 아직 받아 가지 않은 것은 그룹이 마지막으로 전달한 ID(last-delivered-id) 뒤에 있는 메시지입니다. XRANGE 는 시작 ID 를 포함해서 돌려줍니다.',
     f"R='{R}'\n$R XINFO GROUPS orders\np=$($R XPENDING orders mail | head -1)\nlast=$($R XINFO GROUPS orders | grep -A1 -x last-delivered-id | sed -n 2p)\n"
     "after=$($R XRANGE orders \"$last\" + | grep -cE '^[0-9]+-[0-9]+$')\necho $(( p + after - 1 )) > /tmp/lag.txt\ncat /tmp/lag.txt\n\n"
     "# XRANGE 는 last 자신도 돌려주므로 1 을 뺀다. Kafka 의 lag 은 '끝 오프셋 - 커밋한 오프셋' 이라 받아 갔지만 커밋 안 한 것도 lag 에 들어간다. 같은 생각이다",
     S2,
     [chk('/tmp/lag.txt 에 숫자를 썼다', 'grep -qxE "[0-9]+" /tmp/lag.txt'),
      chk('받았지만 ack 안 한 것과 아직 안 받은 것을 합친 수다', '[ "$(cat /tmp/lag.txt)" = "$(cat /var/tmp/.lab_answer)" ]')])

# 3
b.nt('장애 시각부터 다시 처리하게 그룹 위치 되돌리기',
     f'`/srv/lab/incident.txt` 에 장애 기록이 있습니다. 이벤트마다 `ts` 칸에 발생 시각이 들어 있습니다. 기록대로 `stats` 그룹이 다음에 읽을 때 **장애가 시작된 시각의 이벤트부터** 다시 받도록 그룹의 위치를 바꾸세요. '
     '그 앞의 이벤트는 다시 받으면 안 됩니다.\n\n이벤트를 지우거나 새로 넣지 말고, 위치만 바꾼 뒤 직접 읽어 보지는 마세요(읽으면 위치가 다시 끝 쪽으로 옮겨져 되돌린 것이 무효가 됩니다).',
     '그룹은 "마지막으로 전달한 ID" 를 기억하고, 그보다 **큰** ID 부터 줍니다. 그러니 다시 받을 첫 이벤트 바로 앞의 ID 를 기억하게 하면 됩니다. 그룹의 기억을 바꾸는 하위 명령은 XGROUP 에 있습니다.',
     f"R='{R}'\ncat /srv/lab/incident.txt\n$R XRANGE orders - + | paste - - - - - | head\nt=$(grep -oE '[0-9][0-9]:[0-9][0-9]' /srv/lab/incident.txt | head -1)   # 장애 기록의 시각\n"
     "prev=$($R XRANGE orders - + | paste - - - - - | awk -v t=$t '$5 < t {id=$1} END {print id}')\n$R XGROUP SETID orders stats \"$prev\"\n$R XINFO GROUPS orders\n\n"
     "# Kafka 의 kafka-consumer-groups --reset-offsets --to-datetime 과 같은 일이다. 되돌리기 전에 소비자를 멈추고, 다시 처리해도 결과가 두 번 쌓이지 않게(멱등) 해 둔다",
     S3,
     [chk('이벤트 수는 그대로다', f'[ "$({R} XLEN orders)" = "$(cut -d" " -f3 /var/tmp/.lab_answer)" ]'),
      chk('다음 읽기가 장애 시각의 이벤트부터 시작한다',
          f'l="{LAST("stats")}"; p=$(cut -d" " -f1 /var/tmp/.lab_answer); t=$(cut -d" " -f2 /var/tmp/.lab_answer); '
          'awk -v l="$l" -v p="$p" -v t="$t" \'BEGIN{split(l,a,"-"); split(p,b,"-"); split(t,c,"-"); '
          'ge = (a[1]+0 > b[1]+0) || (a[1]+0 == b[1]+0 && a[2]+0 >= b[2]+0); lt = (a[1]+0 < c[1]+0) || (a[1]+0 == c[1]+0 && a[2]+0 < c[2]+0); exit !(l != "" && ge && lt)}\''),
      chk('아직 다시 읽지 않았다', f'[ "{PEND("stats")}" = 0 ]')])

# 4
b.nt('계속 실패하는 메시지를 DLQ 로 빼기',
     f'`mail` 그룹의 소비자 `w1` 이 몇몇 메시지를 처리하다 실패해, 같은 메시지가 계속 다시 전달되고 있습니다. 팀 규칙은 **3번 이상 전달된 메시지는 DLQ 로 뺀다** 입니다.\n\n'
     '그런 메시지마다 `orders.dlq` 스트림에 `orig_id`(원래 메시지 ID)와 `order_id`(원래 메시지의 order_id 값) 두 칸으로 한 건씩 넣고, `mail` 그룹에서는 처리 끝(ack)으로 정리하세요. '
     '2번 이하로 전달된 메시지는 그대로 두어 다시 시도되게 합니다. `orders` 의 메시지는 지우지 않습니다.',
     'pending 목록을 자세히 보는 형식(시작·끝·개수)을 쓰면 메시지마다 소비자, 쉰 시간, **전달 횟수**가 나옵니다. 원래 메시지 내용은 XRANGE 의 시작과 끝을 같은 ID 로 주면 한 건만 나옵니다.',
     f"R='{R}'\n$R XPENDING orders mail - + 100 | paste - - - -\n"
     "for id in $($R XPENDING orders mail - + 100 | paste - - - - | awk '$4 >= 3 {print $1}'); do\n"
     "  oid=$($R XRANGE orders \"$id\" \"$id\" | sed -n 3p)\n  $R XADD orders.dlq '*' orig_id \"$id\" order_id \"$oid\"\n  $R XACK orders mail \"$id\"\ndone\n$R XRANGE orders.dlq - +\n\n"
     "# 독성 메시지를 계속 재시도하면 뒤의 메시지까지 막힌다. DLQ 로 옮길 때 원래 ID 와 내용을 남겨야 나중에 원인을 고치고 다시 넣을 수 있다. 옮긴 뒤에 ack 해야 유실이 없다",
     S4,
     [chk('DLQ 에 3번 이상 전달된 메시지만, 모두 들어갔다',
          f'[ "$({R} XRANGE orders.dlq - + | grep -A1 -x orig_id | grep -vx -- orig_id | grep -vx -- -- | sort | tr "\\n" " ")" = "$(sort /var/tmp/.lab_answer | tr "\\n" " ")" ]'),
      chk('DLQ 의 order_id 가 원래 메시지와 같다',
          f'ok=1; for id in $(cat /var/tmp/.lab_answer); do o=$({R} XRANGE orders "$id" "$id" | sed -n 3p); {R} XRANGE orders.dlq - + | paste - - - - - | awk -v i="$id" -v o="$o" \'($2=="orig_id" && $3==i && $4=="order_id" && $5==o) || ($2=="order_id" && $3==o && $4=="orig_id" && $5==i) {{f=1}} END {{exit !f}}\' || ok=0; done; [ $ok = 1 ]'),
      chk('DLQ 로 뺀 메시지는 mail 그룹에서 정리됐고, 나머지는 재시도 대기로 남았다',
          f'[ "$({R} XPENDING orders mail - + 100 | paste - - - - | cut -f1 | sort | tr "\\n" " ")" = "$(sort /var/tmp/.keep | tr "\\n" " ")" ]'),
      chk('orders 의 메시지는 그대로다', f'[ "$({R} XLEN orders)" = "$(cat /var/tmp/.len)" ]')])

# 5
b.nt('아직 필요한 메시지는 남기고 오래된 것만 지우기',
     f'`orders` 스트림이 메모리를 많이 써서 오래된 메시지를 지우려 합니다. `mail`·`stats` 두 그룹이 읽고 있습니다. '
     '**어느 그룹이든 아직 끝내지 못한 메시지**(받았지만 ack 안 한 것, 아직 받지 않은 것)는 하나도 지우면 안 되고, 그보다 앞의 메시지는 **모두** 지워야 합니다.\n\n'
     '그룹의 상태(위치·pending)는 바꾸지 마세요.',
     '두 그룹 각각에서 "아직 끝내지 못한 가장 오래된 메시지" 를 찾고, 그중 더 오래된 것부터 남깁니다. pending 요약의 두 번째 줄은 가장 작은 pending ID 입니다. 이 Redis(6.0)의 XTRIM 은 "최근 N 개만 남기기"(MAXLEN) 방식만 있고, `~` 를 붙이면 대충 지웁니다.',
     f"R='{R}'\n$R XINFO GROUPS orders | paste - - - - - - - -\n$R XPENDING orders mail\n$R XPENDING orders stats\n"
     "# mail 은 pending 이 없고 위치가 stats 보다 뒤다. stats 의 가장 오래된 pending 이 남길 첫 메시지다\nfirst=$($R XPENDING orders stats | sed -n 2p)\n"
     "keep=$($R XRANGE orders \"$first\" + | grep -cE '^[0-9]+-[0-9]+$')\n$R XTRIM orders MAXLEN \"$keep\"\n$R XRANGE orders - + COUNT 1\n\n"
     "# 보관 한도를 무작정 줄이면 느린 그룹이 아직 처리하지 못한 메시지가 사라진다(Kafka 의 retention 이 컨슈머 lag 보다 짧을 때와 같다). 가장 느린 그룹 기준으로 정한다",
     S5,
     [chk('남은 메시지 수가 맞다', f'[ "$({R} XLEN orders)" = "$(cut -d" " -f1 /var/tmp/.lab_answer)" ]'),
      chk('가장 오래된 미처리 메시지부터 남았다', f'[ "$({R} XRANGE orders - + COUNT 1 | head -1)" = "$(cut -d" " -f2 /var/tmp/.lab_answer)" ]'),
      chk('그룹의 pending 은 그대로다', f'[ "{PEND("mail")}" = "$(cat /var/tmp/.pm)" ] && [ "{PEND("stats")}" = "$(cat /var/tmp/.ps)" ]')])

b.choice('그룹을 $ 로 만들면',
         '쌓여 있는 이벤트가 500개인 스트림에 `XGROUP CREATE orders report $` 로 새 그룹을 만들고 소비자를 붙였습니다. 이 그룹은 무엇을 받나요?',
         '`$` 는 "지금 맨 끝" 을 뜻합니다.',
         ['그룹을 만든 뒤 새로 들어오는 이벤트만', '쌓여 있던 500개부터 모두', '가장 최근 이벤트 1개와 그 뒤의 이벤트', '다른 그룹이 ack 하지 않은 이벤트만'], 0,
         '`$` 로 만든 그룹은 위치가 지금 맨 끝이라 앞의 500개는 받지 않습니다. 지난 이벤트까지 받으려면 `0` 으로 만들거나 `XGROUP SETID` 로 위치를 옮깁니다. Kafka 에서 새 컨슈머 그룹의 auto.offset.reset 이 latest 일 때와 같습니다.')

b.fill('그룹으로 새 메시지 받기',
       '`mail` 그룹의 소비자 `w2` 가 아직 이 그룹에 전달되지 않은 새 메시지를 10개까지 받으려 합니다. 빈칸을 고르세요.',
       '특정 ID 를 주면 자기 pending 목록을 다시 읽습니다. 새 메시지를 뜻하는 기호는 따로 있습니다.',
       'XREADGROUP GROUP mail w2 COUNT 10 STREAMS orders {0}',
       ['>', '0', '$', '+'], [0],
       '`>` 는 "이 그룹에 아직 전달되지 않은 메시지" 입니다. `0` 처럼 ID 를 주면 새 메시지가 아니라 이 소비자의 pending 목록(받았지만 ack 안 한 것)을 다시 돌려줍니다. 소비자가 재시작하면 먼저 `0` 으로 자기 pending 을 처리하고 `>` 로 넘어갑니다.')

b.order('계속 실패하는 메시지를 다루는 순서',
        '같은 메시지가 계속 다시 전달되며 실패해 뒤의 메시지까지 밀리고 있습니다. 처리 순서로 카드를 놓으세요.',
        '먼저 어떤 메시지인지 찾고, 유실 없이 옮긴 뒤, 원인을 고칩니다.',
        ['원래 그룹에서 ack 해 재시도 대상에서 뺀다', 'pending 목록의 전달 횟수로 기준을 넘은 메시지를 찾는다', '원인을 고친 뒤 DLQ 의 메시지를 다시 넣어 처리한다', '원래 ID 와 내용을 DLQ 에 복사한다'], [1, 3, 0, 2],
        '전달 횟수로 독성 메시지를 찾고, DLQ 에 먼저 복사한 뒤 ack 합니다(순서가 바뀌면 그 사이 장애에 메시지를 잃습니다). 원인을 고친 뒤 DLQ 에서 다시 넣습니다.')

b.choice('Kafka 의 오프셋 되돌리기에 해당하는 것',
         'Kafka 에서 `kafka-consumer-groups --reset-offsets --to-datetime ...` 로 하던 일을 Redis Stream 에서 하려면 무엇을 쓰나요?',
         '그룹이 기억하는 "어디까지 전달했는지" 를 바꾸는 명령입니다.',
         ['XGROUP SETID', 'XTRIM', 'XACK', 'XDEL'], 0,
         '`XGROUP SETID 스트림 그룹 ID` 는 그룹의 마지막 전달 위치를 바꿉니다. 그 뒤의 메시지가 다시 전달됩니다. XTRIM·XDEL 은 메시지를 지우고, XACK 은 처리 끝을 알릴 뿐 위치를 바꾸지 않습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''# pending 은 받아 갔지만 ack 하지 않은 수, last-delivered-id 는 마지막으로 받아 간 메시지의 ID 다
redis-cli -p 6391 XINFO GROUPS orders

# 그 ID 부터 끝까지 메시지를 센다. 마지막으로 받아 간 것도 들어 있으니 1 을 뺀다
redis-cli -p 6391 XRANGE orders 1823048400000-0 + | grep -c order_id

echo $(( 4 + 18 - 1 )) > /tmp/lag.txt
cat /tmp/lag.txt

# Kafka 의 lag 은 '끝 오프셋 - 커밋한 오프셋' 이라 받아 갔지만 커밋 안 한 것도 lag 에 들어간다. 같은 생각이다''',
    3: EX + '''# 어느 시각의 이벤트부터 다시 받아야 하는지 본다
cat /srv/lab/incident.txt

# 이벤트를 한 줄씩 붙여 보고(5줄이 한 건), 09:17 이벤트와 바로 앞 이벤트의 ID 를 찾는다
redis-cli -p 6391 XRANGE orders - + | paste - - - - - | grep -B1 '09:17'

# 그룹의 위치는 "여기까지 받았다" 는 뜻이다. 바로 앞 이벤트의 ID 를 주면 다음에 09:17 부터 받는다
redis-cli -p 6391 XGROUP SETID orders stats 1786328160000-0
redis-cli -p 6391 XINFO GROUPS orders

# Kafka 의 kafka-consumer-groups --reset-offsets --to-datetime 과 같은 일이다. 되돌리기 전에 소비자를 멈추고, 다시 처리해도 결과가 두 번 쌓이지 않게(멱등) 해 둔다''',
    4: EX + '''# 한 줄이 메시지 하나다: ID, 소비자, 받아 간 뒤 지난 시간, 전달된 횟수. 마지막 칸이 3 이상인 것을 고른다
redis-cli -p 6391 XPENDING orders mail - + 100 | paste - - - -

# 고른 메시지의 order_id 를 본다
for id in 1798423380000-0 1798423740000-0; do redis-cli -p 6391 XRANGE orders $id $id; done

# 하나씩 DLQ 에 넣고 나서 ack 한다
redis-cli -p 6391 XADD orders.dlq '*' orig_id 1798423380000-0 order_id o81534
redis-cli -p 6391 XACK orders mail 1798423380000-0
redis-cli -p 6391 XADD orders.dlq '*' orig_id 1798423740000-0 order_id o375910
redis-cli -p 6391 XACK orders mail 1798423740000-0
redis-cli -p 6391 XRANGE orders.dlq - +

# 독성 메시지를 계속 재시도하면 뒤의 메시지까지 막힌다. DLQ 로 옮길 때 원래 ID 와 내용을 남겨야 나중에 원인을 고치고 다시 넣을 수 있다. 옮긴 뒤에 ack 해야 유실이 없다''',
    5: EX + '''# 그룹마다 어디까지 받았는지(last-delivered-id)와 ack 안 한 것이 있는지(pending) 본다
redis-cli -p 6391 XINFO GROUPS orders
redis-cli -p 6391 XPENDING orders mail
redis-cli -p 6391 XPENDING orders stats

# mail 은 pending 이 없고 stats 보다 앞서 있다. stats 의 pending 가운데 가장 앞의 ID(둘째 줄)부터 남겨야 한다
redis-cli -p 6391 XRANGE orders 1782180540000-0 + | grep -c order_id

# 그 개수만큼만 뒤에서 남기고 앞을 지운다
redis-cli -p 6391 XTRIM orders MAXLEN 28
redis-cli -p 6391 XRANGE orders - + COUNT 1

# 보관 한도를 무작정 줄이면 느린 그룹이 아직 처리하지 못한 메시지가 사라진다(Kafka 의 retention 이 컨슈머 lag 보다 짧을 때와 같다). 가장 느린 그룹 기준으로 정한다''',
})

if __name__ == '__main__':
    preview(b)
