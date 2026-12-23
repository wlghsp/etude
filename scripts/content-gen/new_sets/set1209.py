import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1209: 메시지 큐 단원 148(Kafka 운영) 실습 — 진짜 Kafka 시범 세트. 1204 뒤에 둔다.
# 근거: docs/specs/spec_kafka_sandbox.md (2026-12-16 사용자 "진행"). 출력 파일을 흉내 내는 Kafka 세트는 리뷰에서 "실제 출력과 다를 수 있다" 는 지적이 반복됐다.
#   이 세트는 운영에서 메모리·시간을 재는 시범이라 문제 문구에 "터미널이 열리기까지 걸리는 시간" 안내를 넣는다.
# 샌드박스 linux-kafka: 이미지의 진짜 Apache Kafka 3.9.1 (단일 노드 KRaft). 문제마다 setup 이 `kafka-lab-start` 로 새 브로커를 띄우고 데이터를 만든다.
#   학습자는 kafka-*.sh 도구로 풀고, 채점도 진짜 도구(kafka-configs·kafka-consumer-groups·kafka-get-offsets·kafka-console-consumer)로 상태를 읽는다.
#   lag·파티션처럼 "찾아서 적는" 값은 setup 이 진짜 도구로 읽은 값을 /var/tmp/.lab_* 에 남겨 비교한다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다).
#   체크 하나는 15초 안(grade_cmd 전체도 15초)이라 문제마다 도구 호출을 4번 이하로 둔다. 도구 한 번은 약 1.6~2초.
# 실제로 확인한 것(3.9.1): 커밋이 없는 파티션은 그룹 describe 에 아예 안 나온다. 그룹에 컨슈머가 붙어 있으면 reset-offsets 는
#   "Assignments can only be reset if the group ... is inactive" 를 찍고도 종료 코드 0 이다. --execute 가 없으면 미리보기만 한다.
#   kafka-topics --alter --config 는 거부된다(kafka-configs 를 쓰라고 안내). 쉼표가 든 값은 [compact,delete] 처럼 대괄호로 감싼다.
#   max.message.bytes 보다 큰 메시지는 RecordTooLargeException. 단일 브로커(RF 1)에서 min.insync.replicas=2 를 걸어도 acks=all 쓰기가
#   이 환경에서는 거부되지 않았다(이유는 확인하지 않음) — 그래서 그 상황은 문제로 쓰지 않았다.
#   delete-records 로 커밋 오프셋 앞을 지우면 earliest 컨슈머는 남은 첫 기록부터 읽고, describe 의 LAG 은 지운 것까지 센다.
# 비교한 세트: 67(퀴즈: ISR·acks·보관 정책 개념), 89(lag 합계·ISR·보관 기간 계산 — 출력 읽기), 1015(노는 컨슈머·핫 파티션·되돌리기 건수·따라잡는 시간 — 출력 읽기,
#   1015:7 미리 본 대로 되돌리기 명령 작성), 1200(디스크 먹는 토픽·지워진 메시지·보관 기간 줄이기 빈칸), 1204(파티션을 늘리면 옮겨지는 키 계산·compaction·세그먼트·재배치),
#   1207(트랜잭션·DLQ). 겹치지 않게 진짜라서 의미 있는 각도만 골랐다: describe 에 안 보이는 파티션(커밋 없음), 키를 붙여 실제로 보내 파티션 확인,
#   kafka-configs 의 추가·삭제·대괄호 값, 진짜 RecordTooLargeException 고치기, 붙어 있는 컨슈머를 멈춰야 되는 되돌리기(한 토픽만),
#   delete-records 로 앞쪽 기록만 지우기, 세그먼트 파일 직접 보기(kafka-dump-log, 빈칸).

B = '--bootstrap-server localhost:9092'
L = '/srv/lab'
WAIT = '브로커는 `localhost:9092` 입니다. 문제를 열 때 진짜 브로커를 새로 띄우고 데이터를 넣느라 터미널이 열리기까지 {s}초쯤 걸리고, 도구는 자바 프로그램이라 한 번에 1~2초 걸립니다.'


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


# 공통: 앞 문제에서 띄운 콘솔 컨슈머를 끄고, 브로커를 새로 띄운다(데이터는 kafka-lab-start 가 지운다)
COMMON = r'''set -e
cd /
pkill -f '[C]onsoleConsumer' 2>/dev/null || true
rm -rf /srv/lab /tmp/*.txt /tmp/*.json /var/tmp/.lab_*; mkdir -p /srv/lab
kafka-lab-start >/dev/null
B="--bootstrap-server localhost:9092"
'''


def setup(body):
    script = COMMON + body
    return put('/var/tmp/.s.sh', script) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


def same(f, ans):
    return f'[ -s /var/tmp/{ans} ] && [ "$(tr -d "[:space:]" < {f})" = "$(cat /var/tmp/{ans})" ]'


# 1: 그룹 billing 은 일부 파티션만 커밋했고, 한 파티션은 커밋이 없다
S1 = setup(r'''P=$(( 3 + RANDOM % 3 ))
kafka-topics.sh $B --create --topic invoices --partitions $P >/dev/null 2>&1
N=$(( 20 * P + RANDOM % 30 )); S=$RANDOM
seq 1 $N | awk -v s=$S '{printf "inv-%d-%d:{\"invoice\":%d,\"amount\":%d}\n", s, $1, $1, ($1 * 37) % 900 + 100}' \
  | kafka-console-producer.sh $B --topic invoices --property parse.key=true --property key.separator=: >/dev/null 2>&1
kafka-get-offsets.sh $B --topic invoices 2>/dev/null | grep '^invoices:' > /var/tmp/.lab_leo
[ "$(wc -l < /var/tmp/.lab_leo)" = "$P" ]
m=$(( RANDOM % P )); total=0; : > /var/tmp/.lab_csv
while IFS=: read t p e; do
  if [ "$p" = "$m" ]; then total=$(( total + e )); continue; fi
  c=$(( e > 2 ? 1 + RANDOM % (e - 1) : 0 ))
  echo "invoices,$p,$c" >> /var/tmp/.lab_csv; total=$(( total + e - c ))
done < /var/tmp/.lab_leo
kafka-consumer-groups.sh $B --group billing --reset-offsets --from-file /var/tmp/.lab_csv --execute >/dev/null 2>&1
rm -f /var/tmp/.lab_csv /var/tmp/.lab_leo
echo $m > /var/tmp/.lab_missing; echo $total > /var/tmp/.lab_total
''')

# 2: 고객 키를 붙인 주문들. 고객 하나를 골라 새 주문을 보내게 한다
S2 = setup(r'''P=$(( 3 + RANDOM % 4 ))
kafka-topics.sh $B --create --topic orders --partitions $P >/dev/null 2>&1
: > /var/tmp/.lab_cust; for i in 1 2 3 4 5 6 7 8; do echo "cust-$(( 100 + RANDOM % 900 ))$i" >> /var/tmp/.lab_cust; done
N=48; S=$RANDOM; : > /var/tmp/.lab_msgs
for i in $(seq 1 $N); do echo "$(shuf -n1 /var/tmp/.lab_cust):order-$S-$i" >> /var/tmp/.lab_msgs; done
kafka-console-producer.sh $B --topic orders --property parse.key=true --property key.separator=: < /var/tmp/.lab_msgs >/dev/null 2>&1
K=$(cut -d: -f1 /var/tmp/.lab_msgs | shuf -n1)
kafka-console-consumer.sh $B --topic orders --from-beginning --property print.key=true --property print.partition=true --max-messages $N --timeout-ms 15000 2>/dev/null \
  | awk -F'\t' -v k="$K" '!f && $2 == k {sub(/Partition:/, "", $1); print $1; f = 1}' > /var/tmp/.lab_part
grep -qxE '[0-9]+' /var/tmp/.lab_part
O="order-new-$(( 1000 + RANDOM % 9000 ))"
echo "$K" > /var/tmp/.lab_key; echo "$O" > /var/tmp/.lab_order; rm -f /var/tmp/.lab_cust /var/tmp/.lab_msgs
cat > /srv/lab/ticket.txt <<EOF
[요청] 고객 $K 의 새 주문 $O 를 orders 토픽에 보내 주세요.
같은 고객의 주문은 들어온 순서대로 처리돼야 합니다.
EOF
''')

# 3: 토픽 설정 요청서
S3 = setup(r'''H=$(( 6 + RANDOM % 60 )); RB=$(( (200 + RANDOM % 800) * 1048576 )); A=$(( (30 + RANDOM % 300) * 86400000 ))
kafka-topics.sh $B --create --topic clickstream --partitions 1 --config retention.ms=604800000 --config retention.bytes=$RB >/dev/null 2>&1
kafka-topics.sh $B --create --topic user-profile --partitions 1 >/dev/null 2>&1
kafka-topics.sh $B --create --topic audit-log --partitions 1 --config retention.ms=$A >/dev/null 2>&1
echo $(( H * 3600000 )) > /var/tmp/.lab_ms; echo $A > /var/tmp/.lab_audit
cat > /srv/lab/request.txt <<EOF
[토픽 설정 요청서]
1. clickstream : 보관 기간을 ${H}시간으로 줄인다.
2. clickstream : 예전에 걸어 둔 크기 상한(retention.bytes) 덮어쓰기를 없애 브로커 기본값을 따르게 한다.
3. user-profile: 키마다 최신 값만 남기는 정리(compact)와 보관 기간이 지난 기록 삭제(delete)를 함께 쓴다.
4. audit-log   : 건드리지 않는다.
EOF
''')

# 4: 토픽의 메시지 크기 상한보다 큰 보고서
S4 = setup(r'''LIM=$(( 10000 + RANDOM % 20000 ))
kafka-topics.sh $B --create --topic exports --partitions 1 --config max.message.bytes=$LIM >/dev/null 2>&1
SZ=$(( LIM + 15000 + RANDOM % 30000 ))
{ printf '{"report":"daily-sales","data":"'; head -c $(( SZ * 3 / 4 )) /dev/urandom | base64 -w0; printf '"}\n'; } > /srv/lab/report.json
cp /srv/lab/report.json /var/tmp/.lab_report
kafka-console-producer.sh $B --topic exports < /srv/lab/report.json > /srv/lab/producer.log 2>&1 || true
grep -q RecordTooLargeException /srv/lab/producer.log
''')

# 5: 두 토픽을 읽는 그룹 reporting 의 컨슈머가 떠 있다. sales 만 N건씩 되돌려야 한다
S5 = setup(r'''kafka-topics.sh $B --create --topic sales --partitions 3 >/dev/null 2>&1
kafka-topics.sh $B --create --topic audit --partitions 2 >/dev/null 2>&1
S=$RANDOM
seq 1 90 | awk -v s=$S '{printf "sale-%d-%d:{\"sale\":%d}\n", s, $1, $1}' | kafka-console-producer.sh $B --topic sales --property parse.key=true --property key.separator=: >/dev/null 2>&1
seq 1 40 | awk -v s=$S '{printf "audit-%d-%d:{\"event\":%d}\n", s, $1, $1}' | kafka-console-producer.sh $B --topic audit --property parse.key=true --property key.separator=: >/dev/null 2>&1
setsid nohup kafka-console-consumer.sh $B --include 'sales|audit' --group reporting --from-beginning \
  --consumer-property session.timeout.ms=6000 --consumer-property auto.commit.interval.ms=1000 >/dev/null 2>&1 < /dev/null &
ok=0
for i in $(seq 1 20); do
  out=$(kafka-consumer-groups.sh $B --describe --group reporting 2>/dev/null || true)
  if [ "$(echo "$out" | awk '$1 == "reporting" && $6 == "0" && $7 != "-"' | wc -l)" = 5 ]; then ok=1; break; fi
  sleep 0.5
done
[ $ok = 1 ]
N=$(( 3 + RANDOM % 6 ))
echo "$out" | awk -v n=$N '$1 == "reporting" && $2 == "sales" && $5 + 0 <= n {bad = 1} END {exit bad}'
echo $N > /var/tmp/.lab_n
cat > /srv/lab/ticket.txt <<EOF
[작업 요청] 어제 배포한 보고서 서비스(컨슈머 그룹 reporting)의 버그로 sales 토픽의 파티션마다 마지막 ${N}건을 잘못 집계했습니다.
버그를 고친 새 버전은 배포 담당이 띄웁니다. 그 전에 sales 의 ${N}건을 다시 처리하도록 오프셋을 파티션마다 ${N}만큼 되돌려 주세요.
audit 토픽은 다시 처리하면 감사 기록이 두 번 남으니 되돌리면 안 됩니다.
EOF
''')

# 6: 앞쪽 기록에만 개인정보(owner_phone)가 들어간 토픽
S6 = setup(r'''kafka-topics.sh $B --create --topic sensor-raw --partitions 3 >/dev/null 2>&1
M=$(( 12 + RANDOM % 12 )); C=$(( 30 + RANDOM % 15 ))
for i in $(seq 1 $M); do s=$(( RANDOM % 9 )); echo "s-$s:{\"sensor\":\"s-$s\",\"temp\":$(( 150 + RANDOM % 200 )),\"owner_phone\":\"555-01$(( 10 + RANDOM % 90 ))\"}"; done \
  | kafka-console-producer.sh $B --topic sensor-raw --property parse.key=true --property key.separator=: >/dev/null 2>&1
kafka-get-offsets.sh $B --topic sensor-raw 2>/dev/null | grep '^sensor-raw:' > /var/tmp/.lab_start
for i in $(seq 1 $C); do s=$(( RANDOM % 9 )); echo "s-$s:{\"sensor\":\"s-$s\",\"temp\":$(( 150 + RANDOM % 200 ))}"; done \
  | kafka-console-producer.sh $B --topic sensor-raw --property parse.key=true --property key.separator=: >/dev/null 2>&1
kafka-get-offsets.sh $B --topic sensor-raw 2>/dev/null | grep '^sensor-raw:' > /var/tmp/.lab_end
[ "$(wc -l < /var/tmp/.lab_start)" = 3 ] && [ "$(wc -l < /var/tmp/.lab_end)" = 3 ]
# 쓰기가 조용히 실패하지 않았는지: 앞쪽 끝 오프셋 합이 M, 전체 합이 M+C
[ "$(awk -F: '{s += $3} END {print s + 0}' /var/tmp/.lab_start)" = "$M" ] && [ "$(awk -F: '{s += $3} END {print s + 0}' /var/tmp/.lab_end)" = "$(( M + C ))" ]
''')

b = SetBuilder(1209, '진짜 Kafka 로 하는 운영 손연습: 커밋 없는 파티션의 lag, 키와 파티션, 토픽 설정, 너무 큰 메시지, 붙어 있는 컨슈머와 오프셋 되돌리기, 앞쪽 기록 지우기',
               '실습마다 진짜 Apache Kafka 3.9 브로커(단일 노드, KRaft)를 새로 띄우고 kafka-topics.sh·kafka-configs.sh·kafka-consumer-groups.sh 같은 도구로 직접 풉니다. '
               '앞 세트에서 출력으로 읽어 본 lag·오프셋 되돌리기·보관 설정을 실제 브로커에서 해 보고, 출력만 봐서는 모르는 함정(그룹 목록에 안 보이는 파티션, '
               '컨슈머가 붙어 있으면 거부되는 되돌리기, 쉼표가 든 설정 값, 브로커가 거부하는 큰 메시지)을 겪어 봅니다. '
               '문제를 열 때 브로커를 띄우고 데이터를 넣느라 터미널이 열리기까지 15~30초쯤 걸립니다.',
               'linux-kafka', '메시지 큐', 148, 113, '📨',
               [{"title": "Kafka 운영: 컨슈머 그룹 관리 (describe, reset-offsets)", "url": "https://kafka.apache.org/39/documentation/#basic_ops_consumer_group"},
                {"title": "Kafka 운영: 토픽 설정 바꾸기 (kafka-configs)", "url": "https://kafka.apache.org/39/documentation/#basic_ops_modify_topic"},
                {"title": "Kafka 토픽 설정 (retention.ms, cleanup.policy, max.message.bytes)", "url": "https://kafka.apache.org/39/documentation/#topicconfigs"},
                {"title": "Kafka 프로듀서 설정 (파티셔너와 키)", "url": "https://kafka.apache.org/39/documentation/#producerconfigs"}], 1209)
b.use_case = '실제 Kafka 클러스터에서 밀린 메시지를 세고, 키가 간 파티션을 확인하고, 토픽 설정을 바꾸고, 오프셋을 되돌리거나 잘못 들어간 기록을 지우는 일을 도구로 바로 할 수 있어요.'

# 1
b.nt('그룹 목록에 안 보이는 파티션까지 남은 일 세기',
     '청구 서비스(컨슈머 그룹 `billing`)가 토픽 `invoices` 를 읽다가 멈춰 있습니다. 다시 띄우기 전에 남은 일이 얼마나 되는지 세려고 합니다. '
     '이 앱은 커밋한 오프셋이 **없는** 파티션은 처음부터 읽습니다(`auto.offset.reset=earliest`).\n\n'
     '- 그룹 `billing` 이 커밋한 오프셋이 없는 `invoices` 의 파티션 번호를 `/tmp/missing.txt` 에\n'
     '- 그룹이 다시 붙으면 읽어야 할 메시지 수(모든 파티션 합)를 `/tmp/remaining.txt` 에\n\n'
     '숫자만 쓰세요. 쓰는 도구:\n'
     f'- `kafka-consumer-groups.sh {B} --describe --group 그룹` : 파티션마다 커밋 오프셋(CURRENT-OFFSET), 끝 오프셋(LOG-END-OFFSET), 그 차이(LAG)\n'
     f'- `kafka-get-offsets.sh {B} --topic 토픽` : 파티션마다 `토픽:파티션:끝 오프셋`\n\n' + WAIT.format(s=20),
     'describe 결과에는 그룹이 한 번이라도 커밋한 파티션만 나옵니다. 토픽의 파티션 목록과 비교해 빠진 번호를 찾고, 그 파티션은 처음(0)부터 끝까지가 남은 일입니다. '
     '컨슈머가 붙어 있지 않다는 안내 줄도 함께 나옵니다.',
     f"kafka-consumer-groups.sh {B} --describe --group billing\nkafka-get-offsets.sh {B} --topic invoices\n"
     f"kafka-consumer-groups.sh {B} --describe --group billing 2>/dev/null | awk '$1 == \"billing\" {{print $3 \":\" $6}}' > /tmp/lag.txt\n"
     f"kafka-get-offsets.sh {B} --topic invoices 2>/dev/null | awk -F: 'NR == FNR {{lag[$1] = $2; next}} !($2 in lag) {{print $2 > \"/tmp/missing.txt\"; s += $3; next}} {{s += lag[$2]}} END {{print s}}' /tmp/lag.txt - > /tmp/remaining.txt\n"
     "cat /tmp/missing.txt /tmp/remaining.txt\n\n"
     "# 커밋이 없는 파티션은 describe 에 안 나오므로 LAG 열만 더하면 그 파티션의 메시지를 통째로 빠뜨린다.\n"
     "# 그 파티션을 처음부터 읽을지 끝부터 읽을지는 앱의 auto.offset.reset 이 정한다(latest 면 쌓인 메시지를 건너뛴다)",
     S1,
     [chk('커밋이 없는 파티션 번호가 맞다', same('/tmp/missing.txt', '.lab_missing')),
      chk('남은 메시지 수가 맞다', same('/tmp/remaining.txt', '.lab_total'))])

# 2
b.nt('키를 붙여 보내 같은 파티션에 넣기',
     f'토픽 `orders` 에는 고객 번호를 **키**로 붙인 주문이 들어 있습니다. 키가 같으면 같은 파티션에 들어가서 순서가 지켜집니다. `{L}/ticket.txt` 의 요청을 처리하세요.\n\n'
     '1. 요청서의 고객 주문이 들어 있는 파티션 번호를 `/tmp/partition.txt` 에 숫자만 쓰세요.\n'
     '2. 요청서의 새 주문을 그 고객 번호를 **키로 붙여** 보내세요(값은 주문 번호 그대로). 같은 파티션에 들어가야 합니다.\n\n'
     '도구에 이런 속성을 붙이면 키를 다룹니다:\n'
     f'- 읽기: `kafka-console-consumer.sh {B} --topic 토픽 --from-beginning --timeout-ms 5000 --property print.key=true --property print.partition=true` 는 줄마다 파티션과 키를 함께 찍습니다.\n'
     f'- 보내기: `kafka-console-producer.sh {B} --topic 토픽 --property parse.key=true --property key.separator=:` 는 표준 입력의 `키:값` 한 줄을 메시지 하나로 보냅니다.\n\n'
     + WAIT.format(s=20),
     '읽은 결과에서 그 고객 번호가 키인 줄을 골라 파티션 번호를 봅니다. 보낼 때 키를 붙이지 않으면 키가 null 이 되어 아무 파티션에나 들어갑니다. '
     '보낸 뒤 `kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic orders --partition 번호 --offset earliest --timeout-ms 3000` 처럼 그 파티션만 읽어 들어갔는지 확인해 보세요.',
     f"cat {L}/ticket.txt\nK=$(sed -n 's/.*고객 \\([^ ]*\\) 의 새 주문.*/\\1/p' {L}/ticket.txt); O=$(sed -n 's/.*새 주문 \\([^ ]*\\) 를.*/\\1/p' {L}/ticket.txt)\n"
     f"kafka-console-consumer.sh {B} --topic orders --from-beginning --property print.key=true --property print.partition=true --timeout-ms 5000 2>/dev/null > /tmp/all.txt\n"
     "grep -P \"\\t$K\\t\" /tmp/all.txt | head -3\n"
     "awk -F'\\t' -v k=\"$K\" '$2 == k {sub(/Partition:/, \"\", $1); print $1; exit}' /tmp/all.txt > /tmp/partition.txt\n"
     f"echo \"$K:$O\" | kafka-console-producer.sh {B} --topic orders --property parse.key=true --property key.separator=:\n"
     f"kafka-console-consumer.sh {B} --topic orders --partition $(cat /tmp/partition.txt) --offset earliest --property print.key=true --timeout-ms 3000 2>/dev/null | tail -2\n\n"
     "# 기본 파티셔너는 키의 해시(murmur2)를 파티션 수로 나눈 나머지로 고른다. 그래서 키가 같으면 같은 파티션에 들어가 순서가 지켜진다.\n"
     "# 파티션 수를 늘리면 나머지가 바뀌어 같은 키가 다른 파티션으로 간다(세트 1204)",
     S2,
     [chk('파티션 번호가 맞다', same('/tmp/partition.txt', '.lab_part')),
      chk('새 주문이 고객 번호를 키로 달고 그 파티션에 들어갔다',
          f'p=$(cat /var/tmp/.lab_part); k=$(cat /var/tmp/.lab_key); o=$(cat /var/tmp/.lab_order); '
          f'kafka-console-consumer.sh {B} --topic orders --partition $p --offset earliest --property print.key=true --timeout-ms 3000 2>/dev/null '
          "| awk -F'\\t' -v k=\"$k\" -v o=\"$o\" '$1 == k && $2 == o {f = 1} END {exit !f}'")])

# 3
CFG = f'kafka-configs.sh {B} --entity-type topics --entity-name'
b.nt('토픽 설정 요청서대로 바꾸기',
     f'`{L}/request.txt` 의 토픽 설정 요청을 처리하세요. 토픽마다 따로 건 설정(덮어쓰기)은 `kafka-configs.sh` 로 보고 바꿉니다.\n\n'
     f'- 보기: `{CFG} 토픽 --describe` (토픽에 따로 건 설정만 나옵니다)\n'
     f'- 바꾸기: `{CFG} 토픽 --alter --add-config 키=값`\n'
     f'- 지우기: `{CFG} 토픽 --alter --delete-config 키`\n\n'
     '보관 기간 `retention.ms` 는 밀리초, 정리 방식은 `cleanup.policy` 입니다. ' + WAIT.format(s=15),
     '`kafka-topics.sh --alter --config` 는 3.x 에서 거부됩니다. 값에 쉼표가 들어가면 `--add-config` 가 설정을 쉼표로 나누므로 값 전체를 대괄호로 감싸야 합니다. '
     '시간은 밀리초로 바꿔서 넣습니다.',
     f"cat {L}/request.txt\nH=$(sed -n 's/.*보관 기간을 \\([0-9]*\\)시간.*/\\1/p' {L}/request.txt)\n"
     f"{CFG} clickstream --describe\n"
     f"{CFG} clickstream --alter --add-config retention.ms=$(( H * 3600000 ))\n"
     f"{CFG} clickstream --alter --delete-config retention.bytes\n"
     f"{CFG} user-profile --alter --add-config 'cleanup.policy=[compact,delete]'\n"
     f"{CFG} clickstream --describe\n{CFG} user-profile --describe\n\n"
     "# --add-config 는 적은 키만 바꾸고 다른 덮어쓰기는 그대로 둔다. 덮어쓰기를 지우면 브로커 기본값(log.retention.bytes 등)을 따른다.\n"
     "# 보관 기간을 줄여도 지금 쓰는 세그먼트는 닫힐 때까지 안 지워진다(세트 1204)",
     S3,
     [chk('clickstream 보관 기간을 요청서대로 바꿨고 크기 상한 덮어쓰기가 없다',
          f'out=$({CFG} clickstream --describe 2>/dev/null); echo "$out" | grep -q "^Dynamic configs for topic clickstream " '
          '&& echo "$out" | grep -q "^  retention.ms=$(cat /var/tmp/.lab_ms) " && ! echo "$out" | grep -q "^  retention.bytes="'),
      chk('user-profile 이 compact 와 delete 를 함께 쓴다',
          f'{CFG} user-profile --describe 2>/dev/null | grep -qE "^  cleanup.policy=(compact,delete|delete,compact) "'),
      chk('audit-log 설정은 그대로다',
          f'out=$({CFG} audit-log --describe 2>/dev/null); echo "$out" | grep -q "^  retention.ms=$(cat /var/tmp/.lab_audit) " '
          '&& [ "$(echo "$out" | grep -c "^  [a-z]")" = 1 ]')])

# 4
b.nt('브로커가 거부한 큰 메시지 보내기',
     f'보고서 생성기가 `{L}/report.json`(한 줄짜리 메시지)을 토픽 `exports` 에 보내다 실패했습니다. 그때 프로듀서 출력이 `{L}/producer.log` 에 있습니다.\n\n'
     '원인을 찾아 **토픽 `exports` 의 설정만** 고친 뒤(브로커 설정·프로듀서 설정은 그대로), `report.json` 을 `exports` 에 보내세요. '
     f'보내기는 `kafka-console-producer.sh {B} --topic exports < {L}/report.json` 처럼 파일을 표준 입력으로 넘기면 됩니다.\n\n'
     '토픽 설정은 앞 문제처럼 `kafka-configs.sh` 로 봅니다. ' + WAIT.format(s=15),
     '로그의 예외 이름이 무엇을 넘었는지 알려 줍니다. 토픽에 따로 건 설정 가운데 메시지 크기와 관련된 것을 찾으세요. '
     '메시지는 배치 머리말이 붙어 파일 크기보다 조금 커지니, 파일 크기(`wc -c`)보다 넉넉하게 잡습니다. 덮어쓰기를 지우면 브로커 기본값(약 1MB)을 따릅니다.',
     f"cat {L}/producer.log\nwc -c {L}/report.json\n{CFG} exports --describe\n"
     f"{CFG} exports --alter --add-config max.message.bytes=200000\n"
     f"kafka-console-producer.sh {B} --topic exports < {L}/report.json\n"
     f"kafka-get-offsets.sh {B} --topic exports\n\n"
     "# RecordTooLargeException 은 다시 보내도 같은 결과라 프로듀서가 재시도하지 않고 바로 실패한다.\n"
     "# 메시지 크기 상한은 세 곳에 있다: 프로듀서 max.request.size(기본 1MB), 브로커 message.max.bytes, 토픽 max.message.bytes. 컨슈머는 큰 배치도 받아 간다",
     S4,
     [chk('exports 토픽이 보고서를 받아들인다',
          f'out=$({CFG} exports --describe 2>/dev/null); echo "$out" | grep -q "^Dynamic configs for topic exports " && '
          'v=$(echo "$out" | sed -n "s/^  max.message.bytes=\\([0-9]*\\) .*/\\1/p") && { [ -z "$v" ] || [ "$v" -gt "$(wc -c < /var/tmp/.lab_report)" ]; }'),
      chk('report.json 이 그대로 토픽에 들어갔다',
          f'kafka-console-consumer.sh {B} --topic exports --partition 0 --offset earliest --timeout-ms 3000 2>/dev/null > /var/tmp/.lab_got; '
          'grep -qxF -f /var/tmp/.lab_report /var/tmp/.lab_got; r=$?; rm -f /var/tmp/.lab_got; exit $r')])

# 5
GRP = f'kafka-consumer-groups.sh {B} --describe --group reporting 2>/dev/null'
b.nt('붙어 있는 컨슈머를 멈추고 한 토픽만 되돌리기',
     f'`{L}/ticket.txt` 의 작업 요청을 처리하세요. 컨슈머 그룹 `reporting` 은 토픽 `sales` 와 `audit` 을 함께 읽고, 지금 이 서버에서 그 컨슈머 하나가 돌고 있습니다.\n\n'
     f'- 미리 보기: `kafka-consumer-groups.sh {B} --group g --topic t --reset-offsets --shift-by -2 --dry-run` 은 t 의 파티션마다 커밋 오프셋을 2만큼 뒤로 옮긴 결과(NEW-OFFSET)를 보여 주기만 합니다. '
     '`--shift-by` 대신 `--to-offset 번호`, `--to-earliest` 같은 방법도 있습니다.\n'
     f'- 실제로 바꾸기: `kafka-consumer-groups.sh {B} --group g --topic t --reset-offsets --shift-by -2 --execute` 처럼 `--dry-run` 자리에 `--execute` 를 붙입니다.\n'
     '- 되돌린 뒤 컨슈머를 다시 띄우지는 마세요(새 버전은 배포 담당이 띄웁니다). 채점은 그룹에 커밋된 오프셋을 봅니다.\n\n'
     + WAIT.format(s=30),
     '그룹에 컨슈머가 붙어 있으면 되돌리기가 거부됩니다(출력을 잘 읽으세요. 종료 코드는 0 입니다). `kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group reporting --members` 로 붙어 있는 컨슈머를, '
     '`ps -ef | grep [C]onsoleConsumer` 로 그 프로세스를 찾아 `kill` 로 끝내면 그룹을 떠납니다. `kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group reporting --state` 로 그룹이 Empty 인지 확인하세요. '
     '토픽을 고르지 않고 `--all-topics` 를 쓰면 audit 까지 되돌아갑니다.',
     f"cat {L}/ticket.txt\nN=$(sed -n 's/.*마지막 \\([0-9]*\\)건.*/\\1/p' {L}/ticket.txt)\n"
     f"kafka-consumer-groups.sh {B} --describe --group reporting --members\nps -ef | grep [C]onsoleConsumer\n"
     "kill $(pgrep -f '[C]onsoleConsumer')\nsleep 2\n"
     f"kafka-consumer-groups.sh {B} --describe --group reporting --state\n"
     f"kafka-consumer-groups.sh {B} --group reporting --topic sales --reset-offsets --shift-by -$N --dry-run\n"
     f"kafka-consumer-groups.sh {B} --group reporting --topic sales --reset-offsets --shift-by -$N --execute\n"
     f"kafka-consumer-groups.sh {B} --describe --group reporting\n\n"
     "# 컨슈머가 붙어 있는 동안 되돌리면 컨슈머가 곧 자기 위치를 다시 커밋해 덮어쓰기 때문에 도구가 막는다(그룹이 Empty 여야 한다).\n"
     "# --topic sales 처럼 범위를 좁히고, 먼저 --dry-run 으로 NEW-OFFSET 을 본 뒤 --execute 한다. --topic sales:0 처럼 파티션 하나만 고를 수도 있다",
     S5,
     [chk('sales 의 커밋 오프셋을 요청한 만큼 되돌렸다',
          f'{GRP} | awk -v n=$(cat /var/tmp/.lab_n) \'$1 == "reporting" && $2 == "sales" {{c++; if ($4 + 0 != $5 - n) bad = 1}} END {{exit !(c == 3 && !bad)}}\''),
      chk('audit 의 커밋 오프셋은 그대로다',
          f'{GRP} | awk \'$1 == "reporting" && $2 == "audit" {{c++; if ($4 + 0 != $5 + 0) bad = 1}} END {{exit !(c == 2 && !bad)}}\'')])

# 6
GO = f'kafka-get-offsets.sh {B} --topic sensor-raw'
b.nt('개인정보가 든 앞쪽 기록만 지우기',
     '센서 수집기의 옛 버전이 기록에 소유자 전화번호(`owner_phone`)를 넣어 토픽 `sensor-raw` 에 보냈습니다. 고친 버전부터는 넣지 않습니다. '
     '보관 기간이 지나기를 기다릴 수 없어서, **모든 파티션에서 `owner_phone` 이 든 앞쪽 기록만** 지우려고 합니다. 깨끗한 기록은 하나도 지우면 안 되고, 토픽을 지웠다 다시 만들면 안 됩니다.\n\n'
     f'- `kafka-delete-records.sh {B} --offset-json-file 파일` 은 파티션마다 적은 오프셋 **앞**의 기록을 지웁니다. 파일 예: '
     '`{"partitions":[{"topic":"t","partition":0,"offset":5}],"version":1}` 은 t 의 0번 파티션에서 0~4번을 지웁니다.\n'
     f'- `kafka-console-consumer.sh` 에 `--property print.partition=true --property print.offset=true` 를 붙이면 줄마다 파티션과 오프셋이 나옵니다.\n'
     f'- `{GO} --time -2` 는 파티션마다 지금 남아 있는 첫 오프셋을 찍습니다(`--time -1` 은 끝 오프셋).\n\n'
     + WAIT.format(s=20),
     '파티션마다 owner_phone 이 없는 첫 기록의 오프셋을 찾으면, 그 오프셋을 적으면 됩니다. 앞쪽에 잘못된 기록이 없는 파티션은 빼거나 그대로 두면 됩니다. '
     '여러 파티션은 partitions 배열에 항목을 여러 개 넣습니다.',
     f"kafka-console-consumer.sh {B} --topic sensor-raw --from-beginning --property print.partition=true --property print.offset=true --timeout-ms 5000 2>/dev/null > /tmp/all.txt\n"
     "head /tmp/all.txt\n"
     "awk -F'\\t' '/owner_phone/ {sub(/Partition:/, \"\", $1); sub(/Offset:/, \"\", $2); if ($2 + 1 > n[$1]) n[$1] = $2 + 1} "
     "END {s = \"\"; for (p in n) s = s (s ? \",\" : \"\") \"{\\\"topic\\\":\\\"sensor-raw\\\",\\\"partition\\\":\" p \",\\\"offset\\\":\" n[p] \"}\"; print \"{\\\"partitions\\\":[\" s \"],\\\"version\\\":1}\"}' /tmp/all.txt > /tmp/delete.json\n"
     f"cat /tmp/delete.json\nkafka-delete-records.sh {B} --offset-json-file /tmp/delete.json\n{GO} --time -2\n\n"
     "# delete-records 는 파티션의 시작 오프셋(log start offset)을 앞으로 당긴다. 디스크에서는 세그먼트 단위로 나중에 지워지지만, 그 앞은 바로 읽을 수 없게 된다.\n"
     "# 지운 범위에 커밋 오프셋이 있던 그룹은 auto.offset.reset 에 따라 다시 시작한다",
     S6,
     [chk('owner_phone 이 든 기록이 남아 있지 않다',
          f'{GO} --time -2 2>/dev/null > /var/tmp/.lab_now; awk -F: \'NR == FNR {{s[$2] = $3; next}} $1 == "sensor-raw" {{c++; if ($3 + 0 < s[$2] + 0) bad = 1}} END {{exit !(c == 3 && !bad)}}\' /var/tmp/.lab_start /var/tmp/.lab_now'),
      chk('깨끗한 기록은 하나도 지우지 않았다',
          f'{GO} --time -2 2>/dev/null > /var/tmp/.lab_now; {GO} --time -1 2>/dev/null | grep \'^sensor-raw:\' > /var/tmp/.lab_now_end; '
          'awk -F: \'NR == FNR {s[$2] = $3; next} $1 == "sensor-raw" {c++; if ($3 + 0 > s[$2] + 0) bad = 1} END {exit !(c == 3 && !bad)}\' /var/tmp/.lab_start /var/tmp/.lab_now '
          '&& [ "$(sort /var/tmp/.lab_now_end)" = "$(sort /var/tmp/.lab_end)" ]')])

b.choice('지운 범위에 걸린 커밋 오프셋',
         '어느 파티션에서 멈춘 그룹의 커밋 오프셋은 3 입니다. 그 사이 운영자가 `kafka-delete-records.sh` 로 그 파티션의 10번 앞까지 지웠습니다. '
         '이 그룹의 컨슈머(`auto.offset.reset=earliest`)가 다시 붙으면 그 파티션에서 어디부터 읽을까요?',
         '3번 기록이 아직 있는지부터 생각해 보세요.',
         ['3번은 이미 없으니 리셋 규칙대로 남은 첫 기록인 10번부터 읽는다',
          '지운 기록을 다른 복제본에서 되찾아 와서 3번부터 다시 읽는다',
          '커밋 오프셋이 잘못됐다며 그룹이 지워져 맨 끝부터 읽는다',
          '브로커가 지울 때 커밋 오프셋도 옮겨 두어 설정과 관계없이 10번부터'], 0,
         '커밋 오프셋 3 은 이미 지워진 범위라 컨슈머가 OffsetOutOfRange 를 받고 `auto.offset.reset` 을 따릅니다. earliest 면 남은 첫 기록(10번), latest 면 끝부터입니다. '
         'delete-records 는 모든 복제본의 시작 오프셋을 함께 당기므로 되찾을 곳이 없고, 그룹도 커밋 오프셋도 그대로 남습니다(브로커가 옮기지 않으므로 설정에 따라 결과가 달라집니다). '
         '그래서 그 사이 describe 의 LAG 에는 지운 7건까지 세어집니다.')

b.fill('세그먼트 파일을 직접 열어 메시지 보기',
       '브로커 데이터 디렉터리의 세그먼트 파일을 직접 열어, 배치 정보뿐 아니라 **메시지 내용(키와 값)** 까지 보려고 합니다. 빈칸을 고르세요.',
       '배치 안의 레코드까지 펼치는 옵션과, 내용을 찍는 옵션은 다릅니다. 내용을 찍으면 레코드도 펼쳐집니다.',
       'kafka-dump-log.sh --files /var/lib/kafka/orders-0/00000000000000000000.log --{0}',
       ['print-data-log', 'deep-iteration', 'verify-index-only', 'offsets-decoder'], [0],
       '`--print-data-log` 는 레코드마다 `key:` 와 `payload:` 를 찍고, 이 옵션을 주면 배치 안의 레코드까지 펼칩니다. `--deep-iteration` 은 레코드를 펼치지만 내용은 찍지 않고, '
       '`--verify-index-only` 는 인덱스 파일만 검사하며, `--offsets-decoder` 는 내용도 찍지만 `__consumer_offsets` 토픽의 커밋 기록 형식으로만 풀어 보는 옵션입니다. '
       '파일 이름의 숫자는 그 세그먼트의 첫 오프셋입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# 앞 표에는 커밋한 파티션만 나온다. 뒤 목록에만 있는 파티션이 커밋이 없는 파티션이다
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group billing
kafka-get-offsets.sh --bootstrap-server localhost:9092 --topic invoices
echo 3 > /tmp/missing.txt

# 표에 있는 파티션은 LAG 을, 3번 파티션은 끝 오프셋 전체를 더한다(파티션 번호 순서)
echo $((3 + 4 + 9 + 31)) > /tmp/remaining.txt
cat /tmp/missing.txt /tmp/remaining.txt

# 커밋이 없는 파티션은 describe 에 안 나오므로 LAG 열만 더하면 그 파티션의 메시지를 통째로 빠뜨린다.
# 그 파티션을 처음부터 읽을지 끝부터 읽을지는 앱의 auto.offset.reset 이 정한다(latest 면 쌓인 메시지를 건너뛴다)''',
    2: EX + '''cat /srv/lab/ticket.txt

# 고객 cust-5092 의 주문만 골라 앞에 찍힌 파티션 번호를 본다
kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic orders --from-beginning --property print.key=true --property print.partition=true --timeout-ms 5000 2>/dev/null | grep -w cust-5092
echo 1 > /tmp/partition.txt

# '키:값' 한 줄을 보낸다
echo 'cust-5092:order-new-5326' | kafka-console-producer.sh --bootstrap-server localhost:9092 --topic orders --property parse.key=true --property key.separator=:

# 새 주문도 같은 파티션에 들어갔는지 본다
kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic orders --from-beginning --property print.key=true --property print.partition=true --timeout-ms 5000 2>/dev/null | grep -w cust-5092

# 기본 파티셔너는 키의 해시(murmur2)를 파티션 수로 나눈 나머지로 고른다. 그래서 키가 같으면 같은 파티션에 들어가 순서가 지켜진다.
# 파티션 수를 늘리면 나머지가 바뀌어 같은 키가 다른 파티션으로 간다(세트 1204)''',
    3: EX + '''cat /srv/lab/request.txt
kafka-configs.sh --bootstrap-server localhost:9092 --entity-type topics --entity-name clickstream --describe

# 11시간 × 3600초 × 1000 = 39600000 밀리초
kafka-configs.sh --bootstrap-server localhost:9092 --entity-type topics --entity-name clickstream --alter --add-config retention.ms=39600000
kafka-configs.sh --bootstrap-server localhost:9092 --entity-type topics --entity-name clickstream --alter --delete-config retention.bytes

# 값에 쉼표가 들어가면 대괄호로 묶는다
kafka-configs.sh --bootstrap-server localhost:9092 --entity-type topics --entity-name user-profile --alter --add-config 'cleanup.policy=[compact,delete]'
kafka-configs.sh --bootstrap-server localhost:9092 --entity-type topics --entity-name clickstream --describe
kafka-configs.sh --bootstrap-server localhost:9092 --entity-type topics --entity-name user-profile --describe

# --add-config 는 적은 키만 바꾸고 다른 덮어쓰기는 그대로 둔다. 덮어쓰기를 지우면 브로커 기본값(log.retention.bytes 등)을 따른다.
# 보관 기간을 줄여도 지금 쓰는 세그먼트는 닫힐 때까지 안 지워진다(세트 1204)''',
    5: EX + '''cat /srv/lab/ticket.txt
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group reporting --members

# 컨슈머가 붙어 있으면 되돌릴 수 없다. 프로세스를 찾아 끝낸다
ps -ef | grep [C]onsoleConsumer
pkill -f ConsoleConsumer
sleep 2; kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group reporting --state

# 미리 보고(--dry-run) 맞으면 실행한다(--execute)
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --group reporting --topic sales --reset-offsets --shift-by -3 --dry-run
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --group reporting --topic sales --reset-offsets --shift-by -3 --execute
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group reporting

# 컨슈머가 붙어 있는 동안 되돌리면 컨슈머가 곧 자기 위치를 다시 커밋해 덮어쓰기 때문에 도구가 막는다(그룹이 Empty 여야 한다).
# --topic sales 처럼 범위를 좁히고, 먼저 --dry-run 으로 NEW-OFFSET 을 본 뒤 --execute 한다. --topic sales:0 처럼 파티션 하나만 고를 수도 있다''',
    6: EX + '''kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic sensor-raw --from-beginning --property print.partition=true --property print.offset=true --timeout-ms 5000 2>/dev/null > /tmp/all.txt

# 파티션마다 owner_phone 이 든 마지막 기록을 본다
for p in 0 1 2; do grep "Partition:$p" /tmp/all.txt | grep owner_phone | tail -1; done

# 적은 오프셋 '앞' 까지 지우므로, 마지막 오프셋에 1을 더해 적는다. 위에서 줄이 나온 파티션은 모두 적는다(셋이 나왔으면 세 줄)
cat > /tmp/delete.json <<'EOF'
{"partitions":[
  {"topic":"sensor-raw","partition":0,"offset":8},
  {"topic":"sensor-raw","partition":1,"offset":5}
],"version":1}
EOF
kafka-delete-records.sh --bootstrap-server localhost:9092 --offset-json-file /tmp/delete.json

# 남은 기록에 owner_phone 이 없어야 한다
kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic sensor-raw --from-beginning --timeout-ms 5000 2>/dev/null | grep -c owner_phone

# delete-records 는 파티션의 시작 오프셋(log start offset)을 앞으로 당긴다. 디스크에서는 세그먼트 단위로 나중에 지워지지만, 그 앞은 바로 읽을 수 없게 된다.
# 지운 범위에 커밋 오프셋이 있던 그룹은 auto.offset.reset 에 따라 다시 시작한다'''
})

if __name__ == '__main__':
    preview(b)
