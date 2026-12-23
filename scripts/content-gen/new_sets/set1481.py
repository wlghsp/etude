import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1481: 메시지 큐 단원 147(메시지 큐 기초) 실습 — 진짜 Kafka 기초 손연습 2. 단원 147, 세트 1350 뒤에 둔다.
# 근거: 2026-12-18 조정자 지시(단원 147 실습 비율 22%). 같은 단원의 진짜 Kafka 세트 1350 이 토픽 만들기·처음부터 읽기·파티션/오프셋으로 꺼내기·키와 파티션·
#   그룹 위치와 LAG·같은 그룹 나눠 받기/다른 그룹 모두 받기를 이미 다뤘다. 이 세트는 그 다음 기초를 진짜 브로커에서 해 본다.
# 샌드박스 linux-kafka: 진짜 Apache Kafka 3.9.1(단일 노드 KRaft). 문제마다 setup 이 kafka-lab-start 로 새 브로커를 띄운다(약 8~14초).
#   백그라운드 컨슈머는 콘솔 컨슈머이고 client.id 를 worker-a 처럼 붙여 --members --verbose 에서 알아보게 한다. 1 번은 파티션 추가를 빨리 알아채게
#   setup 이 컨슈머에 metadata.max.age.ms=3000 을 준다(기본 5분).
# 이 이미지에서 확인한 것(3.9.1): 파티션을 줄이면 "would not be an increase" 로 거부된다. 늘리면 노는 컨슈머가 몇 초 안에 새 파티션을 받는다.
#   SIGTERM 으로 끈 컨슈머는 그룹에서 바로 빠져 파티션이 곧바로 넘어가지만, kill -9 로 죽이면 session.timeout.ms(기본 45초) 동안 멤버로 남는다.
#   키 없이 한 번에 보낸 30건은 한 파티션에 모두 갔다(스티키 파티셔너). RoundRobinPartitioner 는 이 버전에서 파티션 하나를 건너뛰어(30건이 0/15/15) 실습에 쓰지 않았다.
#   그룹이 없거나 커밋이 없으면 console-consumer 는 기본(auto.offset.reset=latest)으로 끝에서 시작한다.
# 비교한 세트: 1350(위 목록), 58·101(퀴즈: 파티션·그룹 배정·컨슈머 수와 파티션 수·키 없이 보내면 순서), 89·1015(출력 파일: 노는 컨슈머·되돌리기 건수),
#   1204(출력 파일: 파티션을 늘리면 옮겨지는 키 계산), 1209(진짜: 커밋 없는 파티션·있는 키 파티션 맞추기·shift-by 되돌리기·delete-records),
#   1454·1455(진짜 장애). 겹치지 않게: 1 노는 컨슈머를 파티션 늘리기로 일하게(진짜 --alter, 줄이기 거부), 2 컨슈머를 정상 종료해 파티션이 넘어가는 모습 보기,
#   3 다른 그룹은 그대로 두고 한 그룹만 처음부터 다시 읽기(--to-earliest, 1209:5 는 붙은 컨슈머·shift-by), 4 값에서 키를 뽑아 보내 주문별 순서 지키기
#   (1350:4 는 이미 키가 붙은 줄을 보내 키마다 파티션 적기), 5 앞쪽이 지워진 토픽의 메시지 수(끝 오프셋 ≠ 개수). 객관식은 키 없는 한 묶음이 한 파티션에 가는 이유,
#   빈칸은 새 그룹의 시작 위치(auto.offset.reset).
# 학습자는 root, 채점은 dash. 기대값은 setup 이 진짜 도구로 읽어 /var/tmp/.lab_* 에 둔다(위협 모델 안).

B = '--bootstrap-server localhost:9092'
L = '/srv/lab'
WAIT = '브로커는 `localhost:9092` 입니다. 문제를 열 때 진짜 브로커를 새로 띄우고 데이터를 넣느라 터미널이 열리기까지 {s}초쯤 걸리고, 도구는 자바 프로그램이라 한 번에 1~2초 걸립니다.'
TMO = '`--timeout-ms` 로 끝내면 마지막에 `ERROR ... TimeoutException` 이 표준 에러로 찍히는데, 더 읽을 메시지가 없어 끝났다는 뜻입니다.'


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


# 공통: 앞 문제의 콘솔 컨슈머·프로듀서를 끄고 브로커를 새로 띄운다(데이터는 kafka-lab-start 가 지운다)
COMMON = r'''set -e
cd /
pkill -f '[C]onsoleConsumer' 2>/dev/null || true
pkill -f '[C]onsoleProducer' 2>/dev/null || true
rm -rf /srv/lab /tmp/*.txt /var/tmp/.lab_*; mkdir -p /srv/lab
kafka-lab-start >/dev/null
B="--bootstrap-server localhost:9092"
# worker 이름 그룹 토픽 [추가 속성...]: client.id=worker-이름 인 콘솔 컨슈머를 띄우고 PID 를 /srv/lab/worker-이름.pid 에 둔다
worker() {
  n=$1; g=$2; t=$3; shift 3
  setsid nohup kafka-console-consumer.sh $B --topic $t --group $g --consumer-property client.id=worker-$n "$@" > /srv/lab/worker-$n.out 2>/dev/null < /dev/null &
  echo $! > /srv/lab/worker-$n.pid
}
# members 그룹: CLIENT-ID 와 맡은 파티션 수
members() { kafka-consumer-groups.sh $B --describe --group $1 --members 2>/dev/null | awk -v g=$1 '$1 == g {print $4, $5}'; }
'''


def setup(body):
    return put('/var/tmp/.s.sh', COMMON + body) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


def same(f, ans):
    return f'[ -s /var/tmp/{ans} ] && [ -f {f} ] && [ "$(tr -d "[:space:]" < {f})" = "$(cat /var/tmp/{ans})" ]'


CLEAN = "grep -v -e '^\\[20' -e '^org\\.apache' -e '^Processed a total' -e '^[[:space:]]*at ' -e '^[[:space:]]*$'"
MEM = f'kafka-consumer-groups.sh {B} --describe --group {{g}} --members --verbose 2>/dev/null'

# 1: 파티션 2개 토픽에 컨슈머 셋. 하나는 논다
S1 = setup(r'''kafka-topics.sh $B --create --topic payments --partitions 2 >/dev/null 2>&1
seq 1 40 | awk '{printf "pay-%d:{\"payment\":%d}\n", $1, $1}' | kafka-console-producer.sh $B --topic payments --property parse.key=true --property key.separator=: >/dev/null 2>&1
for n in a b c; do worker $n billing payments --consumer-property metadata.max.age.ms=3000; sleep 1; done
ok=0; for i in $(seq 1 30); do [ "$(members billing | wc -l)" = 3 ] && [ "$(members billing | awk '$2 == 0' | wc -l)" = 1 ] && { ok=1; break; }; sleep 1; done
[ $ok = 1 ]
cat /srv/lab/worker-a.pid /srv/lab/worker-b.pid /srv/lab/worker-c.pid | sort > /var/tmp/.lab_pids
''')

# 2: 파티션 4~6개 토픽에 컨슈머 셋. 하나를 점검하려 내린다
S2 = setup(r'''P=$(( 4 + RANDOM % 3 ))
kafka-topics.sh $B --create --topic shipments --partitions $P >/dev/null 2>&1
seq 1 30 | awk '{printf "ship-%d:{\"box\":%d}\n", $1, $1}' | kafka-console-producer.sh $B --topic shipments --property parse.key=true --property key.separator=: >/dev/null 2>&1
for n in a b c; do worker $n shipping shipments; sleep 1; done
ok=0; for i in $(seq 1 30); do [ "$(members shipping | wc -l)" = 3 ] && [ "$(members shipping | awk '$2 > 0' | wc -l)" = 3 ] && { ok=1; break; }; sleep 1; done
[ $ok = 1 ]
X=$(printf 'a\nb\nc\n' | shuf -n1)
kafka-consumer-groups.sh $B --describe --group shipping 2>/dev/null | awk -v c=worker-$X '$1 == "shipping" && $NF == c {print $3}' | sort -n > /var/tmp/.lab_xparts
[ -s /var/tmp/.lab_xparts ]
echo $X > /var/tmp/.lab_x; echo $P > /var/tmp/.lab_p
cat > /srv/lab/ticket.txt <<EOF
[작업 요청] 배송 컨슈머 worker-$X 가 도는 서버를 점검합니다. worker-$X 만 내려 주세요.
다른 컨슈머(worker-a·b·c 중 나머지)는 그대로 돌아야 하고, worker-$X 가 맡던 파티션은 곧바로 다른 컨슈머가 이어받아야 합니다.
EOF
''')

# 3: 그룹 search 와 billing 이 articles 를 읽었다. search 만 처음부터 다시 읽어야 한다
S3 = setup(r'''kafka-topics.sh $B --create --topic articles --partitions 3 >/dev/null 2>&1
S=$RANDOM; N=$(( 45 + RANDOM % 30 ))
seq 1 $N | awk -v s=$S '{printf "art-%d:{\"article\":\"%d-%d\"}\n", $1, s, $1}' > /var/tmp/.lab_src
kafka-console-producer.sh $B --topic articles --property parse.key=true --property key.separator=: < /var/tmp/.lab_src >/dev/null 2>&1
cut -d: -f2- /var/tmp/.lab_src | sort > /var/tmp/.lab_all; rm -f /var/tmp/.lab_src
kafka-get-offsets.sh $B --topic articles 2>/dev/null | grep '^articles:' > /var/tmp/.lab_leo
[ "$(wc -l < /var/tmp/.lab_leo)" = 3 ]
# 두 그룹 모두 파티션마다 중간(1 ~ 끝-1)에 둔다. search 의 중간 위치는 채점 기준(이보다 앞으로 되돌린 커밋이 있어야 한다)
for g in search billing; do
  while IFS=: read t p e; do [ "$e" -ge 3 ]; echo "articles,$p,$(( 1 + RANDOM % (e - 2) ))"; done < /var/tmp/.lab_leo > /var/tmp/.lab_csv
  kafka-consumer-groups.sh $B --group $g --reset-offsets --from-file /var/tmp/.lab_csv --execute >/dev/null 2>&1
done
rm -f /var/tmp/.lab_csv /var/tmp/.lab_leo
kafka-consumer-groups.sh $B --describe --group billing 2>/dev/null | awk '$1 == "billing" {print $3, $4}' | sort > /var/tmp/.lab_billing
kafka-consumer-groups.sh $B --describe --group search 2>/dev/null | awk '$1 == "search" && $5 > $4 && $4 > 0 {print $3, $4}' | sort > /var/tmp/.lab_smid
[ "$(wc -l < /var/tmp/.lab_billing)" = 3 ] && [ "$(wc -l < /var/tmp/.lab_smid)" = 3 ]
''')

# 4: 주문 상태 이벤트. 키 없이 보내 순서가 섞였다
S4 = setup(r'''kafka-topics.sh $B --create --topic order-status --partitions 3 >/dev/null 2>&1
kafka-topics.sh $B --create --topic order-status-v2 --partitions 3 >/dev/null 2>&1
: > /srv/lab/events.txt
ids=""; for i in 1 2 3 4 5 6 7 8; do ids="$ids $(( 1000 * i + RANDOM % 1000 ))"; done
for st in created paid packed shipped; do
  for o in $(echo $ids | tr ' ' '\n' | shuf); do echo "order=$o status=$st at=$(date +%H:%M:%S)" >> /srv/lab/events.txt; done
done
cp /srv/lab/events.txt /var/tmp/.lab_events
cat > /srv/lab/send.sh <<'EOF'
#!/bin/sh
# 주문 상태 이벤트를 보낸다. 사용: /srv/lab/send.sh 토픽
kafka-console-producer.sh --bootstrap-server localhost:9092 --topic "$1" --batch-size 1 < /srv/lab/events.txt
EOF
chmod 755 /srv/lab/send.sh
/srv/lab/send.sh order-status >/dev/null 2>&1
''')

# 5: 앞쪽 기록을 지운 감사 토픽
S5 = setup(r'''P=$(( 2 + RANDOM % 3 ))
kafka-topics.sh $B --create --topic audit --partitions $P >/dev/null 2>&1
N=$(( 60 * P + RANDOM % 60 ))
seq 1 $N | awk '{printf "u%d:{\"event\":%d}\n", $1 % 37, $1}' | kafka-console-producer.sh $B --topic audit --property parse.key=true --property key.separator=: >/dev/null 2>&1
kafka-get-offsets.sh $B --topic audit 2>/dev/null | grep '^audit:' > /var/tmp/.lab_leo
[ "$(wc -l < /var/tmp/.lab_leo)" = "$P" ]
echo '{"version":1,"partitions":[' > /var/tmp/.lab_del.json; total=0; first=1
while IFS=: read t p e; do
  d=$(( e > 4 ? 1 + RANDOM % (e / 2) : 0 ))
  [ $first = 1 ] || echo ',' >> /var/tmp/.lab_del.json; first=0
  echo "{\"topic\":\"audit\",\"partition\":$p,\"offset\":$d}" >> /var/tmp/.lab_del.json
  total=$(( total + e - d ))
done < /var/tmp/.lab_leo
echo ']}' >> /var/tmp/.lab_del.json
kafka-delete-records.sh $B --offset-json-file /var/tmp/.lab_del.json >/dev/null 2>&1
rm -f /var/tmp/.lab_del.json /var/tmp/.lab_leo
echo $total > /var/tmp/.lab_count
''')


b = SetBuilder(1481, '진짜 Kafka 기초 손연습 2: 노는 컨슈머에게 파티션 주기, 컨슈머를 내리면 넘어가는 파티션, 한 그룹만 처음부터 다시 읽기, 주문별 순서를 지키는 키, 앞이 지워진 토픽의 메시지 수',
               '진짜 Kafka 3.9 브로커(단일 노드)를 문제마다 새로 띄우고, 컨슈머 그룹이 파티션을 나눠 맡는 모습을 직접 바꿔 봅니다. 컨슈머가 파티션보다 많을 때와 하나가 빠질 때 '
               '파티션이 어떻게 다시 나뉘는지, 그룹마다 따로 기억하는 위치를 한 그룹만 처음으로 되돌리는 법, 같은 주문의 이벤트를 한 파티션에 모아 순서를 지키는 법, '
               '오프셋 번호와 메시지 개수가 다를 수 있다는 점을 kafka-*.sh 도구로 확인합니다. 문제를 열 때 브로커를 띄우느라 터미널이 열리기까지 15~25초 걸립니다.',
               'linux-kafka', '메시지 큐', 147, 131, '📨',
               [{"title": "Apache Kafka: Consumer groups and partitions (Design)", "url": "https://kafka.apache.org/39/documentation/#intro_consumers"},
                {"title": "Apache Kafka: Basic Kafka Operations — Modifying topics, Managing Consumer Groups", "url": "https://kafka.apache.org/39/documentation/#basic_ops"},
                {"title": "KIP-480: Sticky Partitioner", "url": "https://cwiki.apache.org/confluence/display/KAFKA/KIP-480%3A+Sticky+Partitioner"},
                {"title": "Apache Kafka: Consumer configs — auto.offset.reset, session.timeout.ms", "url": "https://kafka.apache.org/39/documentation/#consumerconfigs"}], 1481)
b.use_case = '실제 Kafka 에서 컨슈머 수에 맞춰 파티션을 늘리고, 컨슈머를 안전하게 내리고, 한 서비스만 처음부터 다시 읽게 하고, 순서가 필요한 이벤트에 키를 붙일 수 있어요.'

# 1
b.nt('노는 컨슈머에게 파티션 주기',
     '결제 토픽 `payments` 를 그룹 `billing` 의 컨슈머 셋(client-id `worker-a`·`worker-b`·`worker-c`)이 읽고 있는데, 처리량이 생각만큼 늘지 않습니다.\n\n'
     '1. 어느 컨슈머가 파티션을 몇 개 맡았는지 확인하세요.\n'
     '2. 컨슈머를 끄거나 다시 띄우지 않고, **세 컨슈머가 모두 파티션을 하나 이상 맡게** 하세요.\n\n'
     f'- 그룹의 컨슈머별 배정 보기: `kafka-consumer-groups.sh {B} --describe --group billing --members --verbose` (#PARTITIONS·ASSIGNMENT 칸)\n'
     f'- 토픽 보기·바꾸기: `kafka-topics.sh {B} --describe --topic payments`, `kafka-topics.sh {B} --alter --topic payments --partitions 개수`\n'
     '- 컨슈머는 토픽이 바뀐 것을 몇 초 안에 알아채고 파티션을 다시 나눕니다. 바꾼 뒤 5~10초 기다렸다가 다시 보세요.\n\n' + WAIT.format(s=25),
     '그룹 안에서 파티션 하나는 컨슈머 하나만 맡습니다. 컨슈머가 파티션보다 많으면 남는 컨슈머가 놉니다. 파티션은 늘릴 수만 있고 줄일 수는 없으니 필요한 만큼만 늘립니다.',
     f"kafka-consumer-groups.sh {B} --describe --group billing --members --verbose\n"
     f"kafka-topics.sh {B} --alter --topic payments --partitions 3\n"
     "sleep 10\n"
     f"kafka-consumer-groups.sh {B} --describe --group billing --members --verbose\n\n"
     "# 파티션 2개를 컨슈머 3개가 나누면 하나는 0개를 맡아 논다. 파티션을 컨슈머 수만큼 늘리면 리밸런싱으로 하나씩 맡는다.\n"
     "# 파티션은 줄일 수 없고(would not be an increase), 늘리면 키의 해시가 가리키는 파티션이 바뀌어 같은 키의 새 메시지가 다른 파티션으로 갈 수 있다",
     S1,
     [chk('payments 의 파티션이 3개 이상이다',
          f'kafka-topics.sh {B} --describe --topic payments 2>/dev/null | grep -o "PartitionCount: *[0-9]*" | awk \'{{exit !($2 >= 3)}}\''),
      chk('처음 띄운 컨슈머 셋이 모두 살아서 파티션을 하나 이상 맡았다',
          'for p in $(cat /var/tmp/.lab_pids); do kill -0 $p 2>/dev/null || exit 1; done && [ "$(wc -l < /var/tmp/.lab_pids)" = 3 ] && '
          + MEM.format(g='billing') + ' | awk \'$1 == "billing" && $4 ~ /^worker-[abc]$/ {c++; if ($5 + 0 < 1) bad = 1} END {exit !(c == 3 && !bad)}\'')])

# 2
b.nt('컨슈머를 내리면 넘어가는 파티션',
     f'배송 토픽 `shipments` 를 그룹 `shipping` 의 컨슈머 셋(client-id `worker-a`·`worker-b`·`worker-c`)이 나눠 읽습니다. `{L}/ticket.txt` 의 작업 요청대로 컨슈머 하나를 내리세요. '
     f'각 컨슈머의 PID 는 `{L}/worker-이름.pid` 에 있습니다.\n\n'
     '1. 내리기 전에 그 컨슈머가 맡은 파티션을 확인하세요.\n'
     '2. 그 컨슈머를 **정상 종료**하세요(신호를 보내 끝내면 그룹에서 빠지겠다고 알리고 끝납니다).\n'
     '3. 그 컨슈머가 맡던 파티션을 지금 누가 맡았는지 `/tmp/moved.txt` 에 `파티션번호 client-id` 꼴로 한 줄에 하나씩 쓰세요(예: `3 worker-b`).\n\n'
     f'컨슈머별 배정: `kafka-consumer-groups.sh {B} --describe --group shipping --members --verbose`, 파티션별 담당: `kafka-consumer-groups.sh {B} --describe --group shipping` 의 CLIENT-ID 칸. '
     + WAIT.format(s=25),
     '`kill PID` 는 정상 종료 신호(SIGTERM)를 보냅니다. `kill -9` 로 죽이면 그룹에 알리지 못해, 브로커가 세션이 끊긴 것을 알아챌 때까지(기본 45초) 그 파티션을 아무도 읽지 않습니다.',
     f"cat {L}/ticket.txt\n"
     f"X=$(grep -o 'worker-[abc]' {L}/ticket.txt | head -1)\n"
     f"kafka-consumer-groups.sh {B} --describe --group shipping | awk -v c=$X '$NF == c {{print $3}}' | sort -n > /tmp/xparts\n"
     f"kill $(cat {L}/$X.pid)\n"
     "sleep 3\n"
     f"kafka-consumer-groups.sh {B} --describe --group shipping > /tmp/now\n"
     "for p in $(cat /tmp/xparts); do awk -v p=$p '$1 == \"shipping\" && $3 == p {print $3, $NF}' /tmp/now; done > /tmp/moved.txt\n"
     "cat /tmp/moved.txt\n\n"
     "# 정상 종료한 컨슈머는 그룹을 떠난다고 알리므로 바로 리밸런싱이 일어나 남은 컨슈머가 파티션을 나눠 받는다.\n"
     "# kill -9 나 서버 정지처럼 알리지 못하고 죽으면 session.timeout.ms(3.x 기본 45초)가 지나야 빠지고, 그동안 그 파티션은 밀린다",
     S2,
     [chk('요청한 컨슈머만 내려갔고 남은 둘이 모든 파티션을 맡았다',
          'X=$(cat /var/tmp/.lab_x) && [ -n "$X" ] && ! kill -0 $(cat /srv/lab/worker-$X.pid) 2>/dev/null && '
          'for n in a b c; do [ $n = $X ] || kill -0 $(cat /srv/lab/worker-$n.pid) 2>/dev/null || exit 1; done && '
          + MEM.format(g='shipping') + ' | awk -v x=worker-$X -v p=$(cat /var/tmp/.lab_p) \'$1 == "shipping" && $4 ~ /^worker-/ {c++; s += $5; if ($4 == x) bad = 1} END {exit !(c == 2 && s == p && !bad)}\''),
      chk('/tmp/moved.txt 가 내린 컨슈머의 파티션과 지금 담당을 맞게 적었다',
          '[ -f /tmp/moved.txt ] && '
          f'kafka-consumer-groups.sh {B} --describe --group shipping 2>/dev/null | awk \'$1 == "shipping" {{print $3, $NF}}\' > /var/tmp/.lab_now && '
          'for p in $(cat /var/tmp/.lab_xparts); do awk -v p=$p \'$1 == p\' /var/tmp/.lab_now; done | sort > /var/tmp/.lab_want && [ -s /var/tmp/.lab_want ] && '
          '[ "$(grep -v "^[[:space:]]*$" /tmp/moved.txt | awk \'{print $1, $2}\' | sort)" = "$(cat /var/tmp/.lab_want)" ]')])

# 3
GD = f'kafka-consumer-groups.sh {B} --describe --group {{g}} 2>/dev/null'
b.nt('한 그룹만 처음부터 다시 읽기',
     '토픽 `articles` 를 두 서비스가 각자 그룹으로 읽습니다. 검색 색인(그룹 `search`)은 색인 작업이 중간에 멈췄고, 정산(그룹 `billing`)도 절반쯤 읽은 채 쉬고 있습니다. '
     '멈춘 색인이 망가져 처음부터 새로 만들게 되어, `search` 가 **처음부터 다시** 읽어야 합니다(이어서 읽으면 앞쪽 메시지가 빠집니다).\n\n'
     '1. 그룹 `search` 의 위치를 처음으로 옮기세요. 그룹 `billing` 의 위치는 **그대로** 두어야 합니다.\n'
     '2. 그룹 `search` 로 `articles` 를 읽어 받은 메시지를 `/tmp/reindex.txt` 에 저장하세요. 다 읽은 뒤 `search` 의 LAG 은 모두 0 이어야 합니다.\n\n'
     f'- 그룹 위치 옮기기: `kafka-consumer-groups.sh {B} --group 그룹 --topic 토픽 --reset-offsets --to-earliest` 는 바뀔 위치를 보여 주기만 하고, `kafka-consumer-groups.sh {B} --group 그룹 --topic 토픽 --reset-offsets --to-earliest --execute` 처럼 끝에 `--execute` 를 붙여야 실제로 옮깁니다. '
     '그룹에 붙어 있는 컨슈머가 없을 때만 옮겨집니다.\n'
     f'- 그룹으로 읽기: `kafka-console-consumer.sh {B} --topic articles --group search --timeout-ms 5000`\n\n' + TMO + ' ' + WAIT.format(s=25),
     '그룹이 위치를 기억하고 있으면 `--from-beginning` 은 쓰이지 않습니다. 위치를 옮기는 명령에 `--group search` 만 주면 다른 그룹은 바뀌지 않습니다.',
     f"kafka-consumer-groups.sh {B} --describe --group search\n"
     f"kafka-consumer-groups.sh {B} --group search --topic articles --reset-offsets --to-earliest\n"
     f"kafka-consumer-groups.sh {B} --group search --topic articles --reset-offsets --to-earliest --execute\n"
     f"kafka-console-consumer.sh {B} --topic articles --group search --timeout-ms 5000 > /tmp/reindex.txt\n"
     f"wc -l /tmp/reindex.txt; kafka-consumer-groups.sh {B} --describe --group billing\n\n"
     "# 그룹 위치(커밋 오프셋)는 그룹마다 따로라 search 만 되돌려도 billing 은 그대로다. --execute 가 없으면 미리보기만 한다.\n"
     "# 그룹을 지우고 다시 읽는 방법도 있지만(이 문제는 위치 되돌리기를 본다), 그때 시작점은 auto.offset.reset(콘솔 기본은 끝)이라 --from-beginning 을 빼먹으면 아무것도 못 읽는다",
     S3,
     [chk('/tmp/reindex.txt 에 모든 메시지가 있다',
          f'[ -f /tmp/reindex.txt ] && [ "$({CLEAN} /tmp/reindex.txt | sort)" = "$(cat /var/tmp/.lab_all)" ]'),
      chk('그룹 search 가 모든 파티션을 끝까지 읽었다',
          GD.format(g='search') + ' | awk \'$1 == "search" && $2 == "articles" {c++; if ($4 == "-" || $4 + 0 != $5 + 0) bad = 1} END {exit !(c == 3 && !bad)}\''),
      chk('그룹 search 의 위치를 멈춘 곳보다 앞(처음)으로 되돌렸다',
          # 브로커가 그룹 위치를 적어 두는 __consumer_offsets 로그 파일을 읽어 search 의 커밋 기록을 본다(컨슈머로 읽으면 기다리는 시간이 길다)
          'kafka-dump-log.sh --offsets-decoder --files $(ls /var/lib/kafka/__consumer_offsets-*/*.log | paste -sd, -) 2>/dev/null | '
          'sed -n \'s/.*"group":"search","topic":"articles","partition":\\([0-9]*\\)}} payload: {.*"data":{"offset":\\([0-9]*\\),.*/\\1 \\2/p\' > /var/tmp/.lab_commits; '
          '[ -s /var/tmp/.lab_smid ] && awk \'NR == FNR {mid[$1] = $2; next} ($1 in mid) && $2 + 0 < mid[$1] + 0 {ok[$1] = 1} END {for (p in mid) if (!(p in ok)) exit 1; exit 0}\' /var/tmp/.lab_smid /var/tmp/.lab_commits'),
      chk('그룹 billing 의 위치는 그대로다',
          '[ -s /var/tmp/.lab_billing ] && [ "$(' + GD.format(g='billing') + ' | awk \'$1 == "billing" {print $3, $4}\' | sort)" = "$(cat /var/tmp/.lab_billing)" ]')])

# 4
b.nt('주문별 순서를 지키는 키 붙이기',
     f'주문 상태 이벤트(`{L}/events.txt`, 한 줄이 `order=주문번호 status=상태 at=시각`)를 `{L}/send.sh` 가 토픽 `order-status`(파티션 3개)로 보냈더니, '
     '컨슈머 셋이 나눠 처리하면서 같은 주문의 `paid` 가 `created` 보다 먼저 처리되는 일이 생겼습니다.\n\n'
     f'같은 주문의 이벤트가 **늘 같은 파티션에, 파일에 적힌 순서대로** 들어가도록, `{L}/events.txt` 의 이벤트를 새 토픽 `order-status-v2`(파티션 3개, 이미 있음)에 한 번씩 보내세요. '
     '이때 메시지 키는 **주문번호**(숫자만), 값은 원래 줄 그대로여야 합니다.\n\n'
     f'- 키를 붙여 보내기: `kafka-console-producer.sh {B} --topic 토픽 --property parse.key=true --property key.separator=구분자` 는 각 줄의 구분자 앞을 키로 씁니다. '
     '줄 앞에 키를 붙인 파일을 만들어 보내면 됩니다(`sed` 나 `awk`).\n'
     f'- 확인: `kafka-console-consumer.sh {B} --topic order-status-v2 --from-beginning --property print.key=true --property print.partition=true --timeout-ms 5000`\n\n'
     + TMO + ' ' + WAIT.format(s=20),
     '키가 같으면 같은 파티션으로 가고, 한 파티션 안에서는 넣은 순서가 지켜집니다. 값에 `:` 가 없으니 구분자로 `:` 를 쓸 수 있습니다. 각 줄의 `order=` 뒤 숫자를 뽑아 줄 앞에 붙이면 됩니다.',
     f"head -3 {L}/events.txt\n"
     f"sed -E 's/^order=([0-9]+) /\\1:&/' {L}/events.txt > /tmp/keyed.txt\nhead -3 /tmp/keyed.txt\n"
     f"kafka-console-producer.sh {B} --topic order-status-v2 --property parse.key=true --property key.separator=: < /tmp/keyed.txt\n"
     f"kafka-console-consumer.sh {B} --topic order-status-v2 --from-beginning --property print.key=true --property print.partition=true --timeout-ms 5000\n\n"
     "# 키 없이 보내면 파티션이 키와 상관없이 정해져 같은 주문의 이벤트가 여러 파티션에 흩어지고, 파티션끼리는 순서가 보장되지 않는다.\n"
     "# 주문번호를 키로 주면 해시가 같아 한 파티션에 모이고, 그 안에서는 보낸 순서대로 읽힌다. 순서는 파티션 안에서만 보장된다",
     S4,
     [chk('order-status-v2 에 모든 이벤트가 주문번호 키로 한 번씩 들어갔다',
          f'kafka-console-consumer.sh {B} --topic order-status-v2 --from-beginning --property print.key=true --property print.partition=true --property print.offset=true '
          '--timeout-ms 5000 2>/dev/null > /var/tmp/.lab_v2; '
          '[ "$(awk -F"\\t" \'{print $4}\' /var/tmp/.lab_v2 | sort)" = "$(sort /var/tmp/.lab_events)" ] && '
          'awk -F"\\t" \'{split($4, a, " "); sub(/^order=/, "", a[1]); if ($3 != a[1]) bad = 1; n++} END {exit !(n > 0 && !bad)}\' /var/tmp/.lab_v2'),
      chk('같은 주문은 한 파티션에 파일 순서대로 있다',
          '[ -s /var/tmp/.lab_v2 ] && awk -F"\\t" \'NR == FNR {split($0, a, " "); o = a[1]; pos[$0] = ++k[o]; next} '
          '{sub(/^Partition:/, "", $1); sub(/^Offset:/, "", $2); split($4, a, " "); o = a[1]; '
          'if ((o in part) && part[o] != $1) bad = 1; part[o] = $1; '
          'if (pos[$4] != ++seen[o]) bad = 1} END {exit bad}\' /var/tmp/.lab_events /var/tmp/.lab_v2')])

# 5
b.nt('앞쪽이 지워진 토픽의 메시지 수 세기',
     '감사 토픽 `audit` 은 오래된 기록 일부를 지웠습니다. 지금 이 토픽에 **남아 있는 메시지 수**(모든 파티션 합)를 `/tmp/count.txt` 에 숫자만 쓰세요.\n\n'
     f'- 파티션별 끝 오프셋(다음에 쓸 번호): `kafka-get-offsets.sh {B} --topic audit` (기본 `--time -1`, 출력은 `토픽:파티션:오프셋`)\n'
     f'- 파티션별 남아 있는 첫 오프셋: `kafka-get-offsets.sh {B} --topic audit --time -2`\n\n'
     '메시지를 모두 읽어 세어도 되지만, 오프셋 두 개로 바로 셀 수 있습니다. ' + WAIT.format(s=20),
     '오프셋은 0 부터 매기고 지워도 번호를 다시 매기지 않습니다. 그래서 끝 오프셋은 "지금까지 쓴 수" 이고, 남은 수는 끝 오프셋에서 남은 첫 오프셋을 뺀 값입니다.',
     f"kafka-get-offsets.sh {B} --topic audit --time -1 | sort > /tmp/end\n"
     f"kafka-get-offsets.sh {B} --topic audit --time -2 | sort > /tmp/start\n"
     "paste -d: /tmp/end /tmp/start\n"
     "paste -d: /tmp/end /tmp/start | awk -F: '{s += $3 - $6} END {print s}' > /tmp/count.txt\ncat /tmp/count.txt\n\n"
     "# 보관 기간·크기 정리나 delete-records 로 앞을 지우면 남은 첫 오프셋(log start offset)이 올라간다. 끝 오프셋만 더하면 지운 것까지 센다.\n"
     "# compact 토픽은 중간도 비어 있어 이 셈도 상한일 뿐이다. 그때는 실제로 읽어서 센다",
     S5,
     [chk('/tmp/count.txt 의 값이 맞다', same('/tmp/count.txt', '.lab_count'))])

b.choice('키 없이 한꺼번에 보낸 메시지가 한 파티션에 몰린 이유',
         '파티션 3개인 토픽에 키 없는 메시지 30건을 `kafka-console-producer.sh` 한 번으로 빠르게 보냈더니, 30건이 모두 파티션 하나에 들어갔습니다. 이유로 맞는 것은?',
         '키가 없을 때 프로듀서가 파티션을 고르는 단위를 떠올려 보세요.',
         ['키가 없으면 묶음(배치) 단위로 한 파티션을 골라 채우고, 묶음이 차야 다음 파티션으로 넘어간다',
          '키가 없으면 메시지마다 차례로 돌려 보내는데, 콘솔 프로듀서만 예외로 늘 파티션 0 을 쓰기 때문이다',
          '키가 없으면 빈 문자열을 키로 삼아 해시하므로, 같은 해시가 나와 같은 파티션으로 가기 때문이다',
          '브로커가 받은 순서를 지키려고, 키 없는 메시지를 리더가 가장 오래된 파티션 하나에만 받기 때문이다'], 0,
         'Kafka 2.4 부터 키 없는 메시지는 스티키 파티셔너가 한 파티션을 골라 묶음(batch.size)을 채운 뒤 다른 파티션으로 바꿉니다. 작은 메시지를 한꺼번에 보내면 한 묶음에 다 들어가 한 파티션에 몰립니다. '
         '오래 보내면 여러 파티션에 고르게 퍼집니다. 콘솔 프로듀서도 같은 규칙을 쓰고, 키가 없을 때는 해시하지 않으며, 브로커는 파티션을 고르지 않습니다(프로듀서가 고릅니다).')

b.fill('새 그룹이 처음부터 읽게 하기',
       '새로 만드는 그룹 `report` 가 처음 붙을 때(커밋한 위치가 없을 때) 토픽의 맨 앞부터 읽게 하려고 합니다. 빈칸을 고르세요.',
       '`--from-beginning` 이 사실 이 설정을 바꾸는 옵션입니다.',
       'kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic orders --group report --consumer-property {0}=earliest',
       ['auto.offset.reset', 'enable.auto.commit', 'isolation.level', 'group.instance.id'], [0],
       '`auto.offset.reset` 은 그룹에 커밋한 위치가 없거나 그 위치가 지워졌을 때 어디서 시작할지(earliest 맨 앞, latest 끝)를 정합니다. 콘솔 컨슈머의 기본은 latest 라 새 그룹은 이미 있는 메시지를 건너뜁니다. '
       '`enable.auto.commit` 은 읽은 위치를 저절로 커밋할지, `isolation.level` 은 트랜잭션 메시지를 어디까지 볼지, `group.instance.id` 는 고정 멤버 이름이라 시작 위치와 상관이 없습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''# 내릴 컨슈머 worker-c 가 CLIENT-ID 칸에 있는 줄의 PARTITION 을 봐 둔다
cat /srv/lab/ticket.txt
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group shipping

# 정상 종료 신호를 보낸다
kill $(cat /srv/lab/worker-c.pid)

# worker-c 가 맡던 파티션(4, 5)이 지금 누구 것인지 본다
sleep 3; kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group shipping
cat > /tmp/moved.txt <<'EOF'
4 worker-b
5 worker-b
EOF

# 정상 종료한 컨슈머는 그룹을 떠난다고 알리므로 바로 리밸런싱이 일어나 남은 컨슈머가 파티션을 나눠 받는다.
# kill -9 나 서버 정지처럼 알리지 못하고 죽으면 session.timeout.ms(3.x 기본 45초)가 지나야 빠지고, 그동안 그 파티션은 밀린다''',
    5: EX + '''# 파티션별 끝 오프셋과 남아 있는 첫 오프셋
kafka-get-offsets.sh --bootstrap-server localhost:9092 --topic audit --time -1
kafka-get-offsets.sh --bootstrap-server localhost:9092 --topic audit --time -2

# 파티션마다 (끝 - 처음) 을 구해 더한다
echo $(((97 - 43) + (37 - 12) + (98 - 1) + (45 - 12))) > /tmp/count.txt
cat /tmp/count.txt

# 보관 기간·크기 정리나 delete-records 로 앞을 지우면 남은 첫 오프셋(log start offset)이 올라간다. 끝 오프셋만 더하면 지운 것까지 센다.
# compact 토픽은 중간도 비어 있어 이 셈도 상한일 뿐이다. 그때는 실제로 읽어서 센다'''
})

if __name__ == '__main__':
    preview(b)
