import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1455: 메시지 큐 단원 151(장애 대응) 실습 — 진짜 Kafka 장애 손연습 2. 1454 뒤에 둔다.
# 근거: 2026-12-17 조정자 지시 "단원 151 은 실습 비율이 가장 낮다(16/59). 메시지 큐 장애 손연습 2".
#   샌드박스는 linux(redis 6.0) 와 linux-kafka 중 linux-kafka 를 골랐다. Redis Stream 장애는 1208(장애), 1040(운영), 1053(작업 큐 함정)이
#   길이 제한·pending·소비자 정리·ID·그룹 시작 위치·DLQ·되돌리기를 이미 다뤄 겹치지 않는 각도가 적다. Kafka 는 컨슈머 쪽 장애(독 메시지, 커밋 실패,
#   그룹 침범)와 토픽 설정 실수가 진짜로 재현된다.
# 샌드박스 linux-kafka: 진짜 Apache Kafka 3.9.1(docs/specs/spec_kafka_sandbox.md). 문제마다 setup 이 kafka-lab-start 로 새 브로커를 띄운다.
#   기대값은 setup 이 진짜 도구로 읽어 /var/tmp/.lab_* 에 둔다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다, 1209 와 같다).
#   앱 로그(pricer.log, processed.log)는 setup 이 진짜로 읽은 파티션·오프셋·값으로 만든 흉내다(콘솔 도구로는 "처리 실패·커밋 실패" 를 낼 수 없다, 1350:3 과 같은 방식).
# 이 이미지에서 확인한 것(3.9.1, 2026-12-17):
#   - cleanup.policy=compact 토픽에 키 없이 보내면 InvalidRecordException "Compacted topic cannot accept message without key" 로 거부된다(콘솔 프로듀서 종료 코드는 0).
#   - 프로듀서 max.request.size(기본 1MB)보다 큰 메시지는 토픽 max.message.bytes 를 올려 둬도 프로듀서가 보내기 전에
#     "RecordTooLargeException: The message is N bytes when serialized which is larger than 1048576, which is the value of the max.request.size configuration" 로 거부한다.
#   - 같은 group.id 로 다른 토픽을 읽는 컨슈머가 붙으면 --members --verbose 에 CLIENT-ID 와 맡은 파티션이 따로 보인다. 그 컨슈머가 떠난 뒤에도 그룹에는 그 토픽의
#     커밋 오프셋이 남고, kafka-consumer-groups --delete-offsets --topic 으로 지운다(그 토픽을 읽는 멤버가 있으면 거부).
#   - --reset-offsets --topic 토픽:파티션 --to-offset N 은 그 파티션만 옮긴다.
# 비교한 세트(분야 전체 실습 제목·문제와 new_sets 를 DLQ, poison, 독, 건너, CommitFailed, 커밋, group.id, 리밸런싱, compact, max.request.size 로 grep):
#   114(퀴즈: "같은 메시지에서 계속 실패해요", 리밸런싱 원인 개념), 1200(출력 파일: poll 시간 초과 리밸런싱), 1207(출력 파일: DLQ 에서 다시 넣을 메시지 고르기,
#   재시도 토픽이 바꾼 순서), 1040·1208(Redis Stream DLQ·pending), 1209(진짜: 커밋 없는 파티션, 토픽 설정 [compact,delete], 큰 메시지 토픽 max.message.bytes, 붙은 컨슈머 되돌리기),
#   1350(진짜 기초: 로그의 파티션·오프셋으로 메시지 하나 꺼내기, 나눠 받기), 1015(출력 파일: to-datetime 되돌리기), 1204(출력 파일: compaction 뒤 남는 키), 1454(같은 회차).
#   겹치지 않게 고른 각도: 1 독 메시지를 키·값 그대로 DLQ 로 보내고 그 파티션만 한 칸 넘기기(1350:3 은 꺼내 보기만, 1207:5 는 DLQ 에서 고르기),
#   2 처리하고 커밋 못 한 채 죽은 앱의 위치를 처리 기록으로 맞추기, 3 같은 group.id 를 쓰는 다른 작업 찾아 떼어 내고 남은 오프셋 지우기,
#   4 엉뚱한 토픽에 걸린 compact 때문에 거부되는 키 없는 이벤트(1209:3 은 요청서대로 설정만), 5 토픽은 맞는데 프로듀서 쪽 한도에 걸린 큰 메시지(1209:4 는 토픽 쪽).
# 학습자는 root. 채점은 dash. 토픽·키·값·오프셋은 매번 바뀐다.

B = '--bootstrap-server localhost:9092'
L = '/srv/lab'
WAIT = '브로커는 `localhost:9092` 입니다. 문제를 열 때 진짜 브로커를 새로 띄우고 장애를 만드느라 터미널이 열리기까지 {s}초쯤 걸리고, 도구는 자바 프로그램이라 한 번에 1~2초 걸립니다.'
TMO = '`--timeout-ms` 로 끝내면 마지막에 `ERROR ... TimeoutException` 과 `Processed a total of N messages` 가 표준 에러로 찍히는데, 더 읽을 메시지가 없어 끝났다는 뜻입니다.'


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


# 공통: 앞 문제의 콘솔 컨슈머를 끄고, 브로커를 새로 띄운다(데이터는 kafka-lab-start 가 지운다)
COMMON = r'''set -e
cd /
pkill -f '[C]onsoleConsumer' 2>/dev/null || true
rm -rf /srv/lab /tmp/*.txt /tmp/*.json /tmp/*.csv /var/tmp/.lab_*; mkdir -p /srv/lab
kafka-lab-start >/dev/null
B="--bootstrap-server localhost:9092"
'''


def setup(body):
    script = COMMON + body
    return put('/var/tmp/.s.sh', script) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


def group_is(group, topic, n):
    # 그룹의 topic 파티션마다 커밋 위치가 /var/tmp/.lab_expect(파티션 위치) 와 같다
    return (f'kafka-consumer-groups.sh {B} --describe --group {group} 2>/dev/null > /var/tmp/.lab_desc; '
            'awk \'FILENAME == "/var/tmp/.lab_expect" {w[$1] = $2; next} '
            f'$1 == "{group}" && $2 == "{topic}" {{c++; if ($4 == "-" || $4 + 0 != w[$3] + 0) bad = 1}} END {{exit !(c == {n} && !bad)}}\' /var/tmp/.lab_expect /var/tmp/.lab_desc')


def total_is(topic, n):
    return f'[ "$(kafka-get-offsets.sh {B} --topic {topic} 2>/dev/null | awk -F: \'{{s += $3}} END {{print s + 0}}\')" = "{n}" ]'


# 1: 그룹 pricer 가 한 파티션의 독 메시지에서 계속 실패한다
S1 = setup(r'''kafka-topics.sh $B --create --topic prices --partitions 3 >/dev/null 2>&1
kafka-topics.sh $B --create --topic prices-dlq --partitions 1 >/dev/null 2>&1
S=$(( 100 + RANDOM % 900 )); X=$(( 10 + RANDOM % 30 ))
{
  seq 1 30 | awk -v s=$S '{printf "sku-%d:{\"sku\":\"sku-%d\",\"price\":%d,\"rev\":\"%d-%d\"}\n", ($1 * 7) % 40, ($1 * 7) % 40, ($1 * 131) % 9000 + 1000, s, $1}'
  echo "sku-$X:{\"sku\":\"sku-$X\",\"price\":\"N/A\",\"rev\":\"$S-bad\"}"
  seq 31 55 | awk -v s=$S '{printf "sku-%d:{\"sku\":\"sku-%d\",\"price\":%d,\"rev\":\"%d-%d\"}\n", ($1 * 7) % 40, ($1 * 7) % 40, ($1 * 131) % 9000 + 1000, s, $1}'
} > /var/tmp/.lab_in
kafka-console-producer.sh $B --topic prices --property parse.key=true --property key.separator=: < /var/tmp/.lab_in >/dev/null 2>&1
for try in 1 2; do
  kafka-console-consumer.sh $B --topic prices --from-beginning --property print.key=true --property print.partition=true --property print.offset=true --max-messages 56 --timeout-ms 15000 2>/dev/null > /var/tmp/.lab_rows
  [ "$(wc -l < /var/tmp/.lab_rows)" = 56 ] && break
done
[ "$(wc -l < /var/tmp/.lab_rows)" = 56 ]
# 줄: Partition:p <탭> Offset:o <탭> 키 <탭> 값
awk -F'\t' '/N\/A/ {sub(/Partition:/, "", $1); sub(/Offset:/, "", $2); print $1, $2; print $3 "\t" $4 > "/var/tmp/.lab_poison"}' /var/tmp/.lab_rows > /var/tmp/.lab_po
set -- $(cat /var/tmp/.lab_po); P=$1; O=$2
awk -F'\t' '{sub(/Partition:/, "", $1); n[$1]++} END {for (p in n) print p, n[p]}' /var/tmp/.lab_rows | sort > /var/tmp/.lab_leo
[ "$(wc -l < /var/tmp/.lab_leo)" = 3 ]
: > /var/tmp/.lab_csv; : > /var/tmp/.lab_expect
while read p e; do
  if [ $p = $P ]; then echo "prices,$p,$O" >> /var/tmp/.lab_csv; echo "$p $(( O + 1 ))" >> /var/tmp/.lab_expect
  else echo "prices,$p,$e" >> /var/tmp/.lab_csv; echo "$p $e" >> /var/tmp/.lab_expect; fi
done < /var/tmp/.lab_leo
kafka-consumer-groups.sh $B --group pricer --reset-offsets --from-file /var/tmp/.lab_csv --execute >/dev/null 2>&1
{
  awk -F'\t' -v p=$P -v o=$O '{sub(/Partition:/, "", $1); sub(/Offset:/, "", $2)} ($1 != p || $2 + 0 < o) && NR % 4 == 0 {printf "2026-12-17T10:%02d:%02d INFO  price updated topic=prices partition=%d offset=%d key=%s\n", 10 + NR % 40, (NR * 7) % 60, $1, $2, $3}' /var/tmp/.lab_rows
  for t in 01 06 11 16; do
    echo "2026-12-17T10:52:$t ERROR failed to process record topic=prices partition=$P offset=$O: java.lang.NumberFormatException: For input string: \"N/A\""
    echo "2026-12-17T10:52:$t WARN  not committing; will retry the same record"
  done
} > /srv/lab/pricer.log
rm -f /var/tmp/.lab_in /var/tmp/.lab_rows /var/tmp/.lab_po /var/tmp/.lab_leo /var/tmp/.lab_csv
''')

# 2: 처리하고 커밋하기 전에 죽은 앱. 처리 기록이 남아 있다
S2 = setup(r'''kafka-topics.sh $B --create --topic ledger --partitions 3 >/dev/null 2>&1
S=$(( 100 + RANDOM % 900 )); N=$(( 66 + RANDOM % 15 ))
seq 1 $N | awk -v s=$S '{printf "acct-%d:{\"tx\":\"tx-%d-%d\",\"amount\":%d}\n", ($1 * 13) % 31, s, $1, ($1 * 71) % 90000 + 1000}' > /var/tmp/.lab_in
kafka-console-producer.sh $B --topic ledger --property parse.key=true --property key.separator=: < /var/tmp/.lab_in >/dev/null 2>&1
for try in 1 2; do
  kafka-console-consumer.sh $B --topic ledger --from-beginning --property print.partition=true --property print.offset=true --max-messages $N --timeout-ms 15000 2>/dev/null \
    | awk -F'\t' '{sub(/Partition:/, "", $1); sub(/Offset:/, "", $2); match($3, /tx-[0-9]+-[0-9]+/); print $1, $2, substr($3, RSTART, RLENGTH)}' > /var/tmp/.lab_rows
  [ "$(wc -l < /var/tmp/.lab_rows)" = "$N" ] && break
done
[ "$(wc -l < /var/tmp/.lab_rows)" = "$N" ]
awk '{n[$1]++} END {for (p in n) print p, n[p]}' /var/tmp/.lab_rows | sort > /var/tmp/.lab_leo
[ "$(wc -l < /var/tmp/.lab_leo)" = 3 ]
awk '$2 < 12 {bad = 1} END {exit bad}' /var/tmp/.lab_leo
z=$(( RANDOM % 3 )); : > /var/tmp/.lab_csv; : > /var/tmp/.lab_expect; : > /var/tmp/.lab_range
while read p e; do
  c=$(( 2 + RANDOM % 4 ))
  if [ $p = $z ]; then d=$c; else d=$(( c + 3 + RANDOM % (e - c - 4) )); fi
  echo "ledger,$p,$c" >> /var/tmp/.lab_csv; echo "$p $d" >> /var/tmp/.lab_expect; echo "$p $c $d" >> /var/tmp/.lab_range
done < /var/tmp/.lab_leo
kafka-consumer-groups.sh $B --group ledger-writer --reset-offsets --from-file /var/tmp/.lab_csv --execute >/dev/null 2>&1
awk 'NR == FNR {c[$1] = $2; d[$1] = $3; next} $2 >= c[$1] && $2 < d[$1] {print}' /var/tmp/.lab_range /var/tmp/.lab_rows | shuf > /var/tmp/.lab_done
{
  echo "2026-12-17T09:58:40 INFO  ledger-writer started (group.id=ledger-writer, enable.auto.commit=false: commit after each batch is written to the ledger DB)"
  awk '{printf "2026-12-17T10:%02d:%02d INFO  wrote %s to ledger DB (topic=ledger partition=%d offset=%d)\n", NR / 6, (NR * 11) % 60, $3, $1, $2}' /var/tmp/.lab_done
  echo "2026-12-17T10:14:02 WARN  commitSync failed: org.apache.kafka.common.errors.TimeoutException: Timeout of 60000ms expired before successfully committing offsets"
  echo "2026-12-17T10:14:02 ERROR ledger-writer killed by deploy (SIGKILL)"
} > /srv/lab/processed.log
rm -f /var/tmp/.lab_in /var/tmp/.lab_rows /var/tmp/.lab_leo /var/tmp/.lab_csv /var/tmp/.lab_range /var/tmp/.lab_done
''')

# 3: billing 그룹에 같은 group.id 를 쓰는 보고서 작업이 끼어들었다
S3 = setup(r'''kafka-topics.sh $B --create --topic invoices --partitions 3 >/dev/null 2>&1
kafka-topics.sh $B --create --topic reports --partitions 2 >/dev/null 2>&1
S=$(( 100 + RANDOM % 900 )); R=$(( 6 + RANDOM % 10 ))
seq 1 12 | awk -v s=$S '{printf "inv-%d:{\"invoice\":\"inv-%d-%d\"}\n", $1 % 7, s, $1}' | kafka-console-producer.sh $B --topic invoices --property parse.key=true --property key.separator=: >/dev/null 2>&1
seq 1 $R | awk -v s=$S '{printf "rep-%d:{\"report\":\"rep-%d-%d\"}\n", $1 % 5, s, $1}' | kafka-console-producer.sh $B --topic reports --property parse.key=true --property key.separator=: >/dev/null 2>&1
setsid nohup kafka-console-consumer.sh $B --topic invoices --group billing --consumer-property client.id=billing-worker > /dev/null 2>&1 < /dev/null &
setsid nohup kafka-console-consumer.sh $B --topic reports --group billing --from-beginning --consumer-property client.id=report-batch --consumer-property auto.commit.interval.ms=1000 > /dev/null 2>&1 < /dev/null &
ok=0
for i in $(seq 1 12); do
  sleep 1
  out=$(kafka-consumer-groups.sh $B --describe --group billing 2>/dev/null || true)
  if [ "$(echo "$out" | awk '$1 == "billing" && $2 == "reports" && $4 == $5 && $4 != "-"' | wc -l)" = 2 ] && [ "$(echo "$out" | awk '$1 == "billing" && $2 == "invoices"' | wc -l)" = 3 ]; then ok=1; break; fi
done
[ $ok = 1 ]
cat > /srv/lab/report-batch.properties <<EOF
# 매일 밤 보고서를 만드는 배치 작업(report-batch)의 컨슈머 설정. 읽는 토픽: reports
bootstrap.servers=localhost:9092
group.id=billing
client.id=report-batch
auto.offset.reset=earliest
enable.auto.commit=true
EOF
cp /srv/lab/report-batch.properties /var/tmp/.lab_props
cat > /srv/lab/ticket.txt <<EOF
[장애 기록] 청구 서비스(컨슈머 그룹 billing, client.id=billing-worker)는 invoices 토픽만 읽습니다.
지난주부터 billing 그룹이 자꾸 리밸런싱하고, 모니터링에는 billing 그룹이 읽지도 않는 reports 토픽의 lag 이 보입니다.
지금 이 서버에서 billing-worker 가 돌고 있습니다(멈추면 안 됩니다).
EOF
''')

# 4: 다른 토픽에 걸어야 할 compact 가 이벤트 토픽에 걸렸다
S4 = setup(r'''kafka-topics.sh $B --create --topic user-events --partitions 2 >/dev/null 2>&1
kafka-topics.sh $B --create --topic user-profile --partitions 1 >/dev/null 2>&1
S=$(( 100 + RANDOM % 900 )); M=$(( 8 + RANDOM % 6 )); F=$(( 4 + RANDOM % 4 ))
seq 1 $(( M + F )) | awk -v s=$S '{printf "evt-%d-%d user=u%d action=%s\n", s, $1, ($1 * 7) % 23, ($1 % 3 == 0) ? "logout" : "login"}' > /var/tmp/.lab_all
head -n $M /var/tmp/.lab_all | kafka-console-producer.sh $B --topic user-events >/dev/null 2>&1
printf 'u1:{"name":"kim","plan":"free"}\nu2:{"name":"lee","plan":"pro"}\n' | kafka-console-producer.sh $B --topic user-profile --property parse.key=true --property key.separator=: >/dev/null 2>&1
kafka-configs.sh $B --entity-type topics --entity-name user-events --alter --add-config cleanup.policy=compact >/dev/null 2>&1
tail -n $F /var/tmp/.lab_all > /srv/lab/failed.txt
kafka-console-producer.sh $B --topic user-events < /srv/lab/failed.txt > /srv/lab/producer.log 2>&1 || true
grep -q 'Compacted topic cannot accept message without key' /srv/lab/producer.log
[ "$(kafka-get-offsets.sh $B --topic user-events 2>/dev/null | awk -F: '{s += $3} END {print s + 0}')" = "$M" ]
echo $(( M + F )) > /var/tmp/.lab_total
cat > /srv/lab/change-request.txt <<EOF
[변경 요청 #$S - 어제 처리 완료로 닫힘]
대상 토픽 : user-profile
내용      : 사용자마다 마지막 프로필만 남도록 정리 방식(cleanup.policy)을 compact 로 바꾼다.
EOF
''')

# 5: 토픽은 4MB 까지 받는데 프로듀서 쪽 한도에 걸린 큰 보고서
S5 = setup(r'''kafka-topics.sh $B --create --topic exports --partitions 1 --config max.message.bytes=4000000 >/dev/null 2>&1
SZ=$(( 1300000 + RANDOM * 30 ))
{ printf '{"report":"monthly-sales","data":"'; head -c $(( SZ * 3 / 4 )) /dev/urandom | base64 -w0; printf '"}\n'; } > /srv/lab/report.json
cp /srv/lab/report.json /var/tmp/.lab_report
cat > /srv/lab/producer.properties <<EOF
# 보고서 내보내기 프로듀서 설정
bootstrap.servers=localhost:9092
acks=all
compression.type=none
linger.ms=5
EOF
cp /srv/lab/producer.properties /var/tmp/.lab_props
kafka-console-producer.sh $B --topic exports --producer.config /srv/lab/producer.properties < /srv/lab/report.json > /srv/lab/producer.log 2>&1 || true
grep -q 'max.request.size' /srv/lab/producer.log
''')

b = SetBuilder(1455, '진짜 Kafka 장애 손연습 2: 독 메시지를 DLQ 로 빼고 넘기기, 커밋 못 하고 죽은 앱의 위치, 같은 group.id 를 쓰는 다른 작업, 엉뚱한 토픽에 걸린 compact, 프로듀서 쪽 크기 한도',
               '진짜 Apache Kafka 3.9 브로커에서 컨슈머와 프로듀서 쪽 장애를 일으켜 놓고 도구로 고칩니다. '
               '한 메시지에서 계속 실패하는 컨슈머를 그 메시지만 DLQ 로 빼고 넘기고, 처리하고 커밋하지 못한 채 죽은 앱의 위치를 처리 기록에 맞추고, '
               '같은 그룹 이름을 쓰는 다른 작업을 떼어 내고, 잘못 걸린 토픽 설정과 프로듀서 쪽 크기 한도 때문에 거부된 메시지를 다시 보냅니다. '
               '문제를 열 때 브로커를 띄우고 장애를 만드느라 터미널이 열리기까지 20~30초쯤 걸립니다.',
               'linux-kafka', '메시지 큐', 151, 201, '📨',
               [{"title": "Kafka 운영: 컨슈머 그룹 관리 (reset-offsets, delete-offsets)", "url": "https://kafka.apache.org/39/documentation/#basic_ops_consumer_group"},
                {"title": "Kafka 컨슈머 설정 (group.id, group.instance.id, enable.auto.commit)", "url": "https://kafka.apache.org/39/documentation/#consumerconfigs"},
                {"title": "Kafka 토픽 설정 (cleanup.policy)", "url": "https://kafka.apache.org/39/documentation/#topicconfigs"},
                {"title": "Kafka 프로듀서 설정 (max.request.size)", "url": "https://kafka.apache.org/39/documentation/#producerconfigs"}], 1455)
b.use_case = '컨슈머가 한 메시지에서 멈추거나, 앱이 죽어 같은 일을 다시 하려 하거나, 그룹이 이유 없이 리밸런싱하거나, 프로듀서가 설정 때문에 메시지를 거부당할 때 데이터를 잃거나 겹치지 않게 고칠 수 있어요.'

GRP = f'kafka-consumer-groups.sh {B} --describe --group'

# 1
b.nt('독 메시지를 DLQ 로 빼고 그 파티션만 한 칸 넘기기',
     f'가격 갱신 서비스(컨슈머 그룹 `pricer`, 토픽 `prices`)가 메시지 하나에서 계속 실패하며 같은 메시지를 다시 시도하고 있습니다. 로그는 `{L}/pricer.log` 입니다. '
     '그 파티션의 뒤쪽 메시지가 모두 밀려 있습니다. 서비스는 지금 멈춰 두었습니다.\n\n'
     '1. 실패하는 그 메시지를 **키와 값 그대로** 토픽 `prices-dlq` 에 한 번 보내세요(나중에 사람이 보고 고칩니다).\n'
     '2. 그룹 `pricer` 가 다시 뜨면 그 메시지 **하나만** 건너뛰고 바로 다음부터 읽게, 그 파티션의 위치만 옮기세요. 다른 파티션은 건드리지 않습니다.\n\n'
     f'- 한 메시지 꺼내기: `kafka-console-consumer.sh {B} --topic 토픽 --partition 번호 --offset 오프셋 --max-messages 1 --property print.key=true --property key.separator=:` (`키:값` 으로 찍힘)\n'
     f'- 키 붙여 보내기: `kafka-console-producer.sh {B} --topic 토픽 --property parse.key=true --property key.separator=: < 파일`\n'
     f'- 파티션 하나만 옮기기: `kafka-consumer-groups.sh {B} --group 그룹 --topic 토픽:파티션 --reset-offsets --to-offset 번호 --execute` (`--dry-run` 으로 먼저 보기)\n\n'
     + WAIT.format(s=25),
     '로그의 ERROR 줄에 파티션과 오프셋이 있습니다. 커밋 위치는 "다음에 읽을 오프셋" 이라, 그 메시지를 건너뛰려면 실패한 오프셋 + 1 로 둡니다. '
     '`--topic prices` 처럼 파티션을 빼면 모든 파티션이 같은 번호로 옮겨집니다.',
     f"grep ERROR {L}/pricer.log | tail -1\n"
     f"P=$(grep ERROR {L}/pricer.log | tail -1 | sed 's/.*partition=\\([0-9]*\\).*/\\1/'); O=$(grep ERROR {L}/pricer.log | tail -1 | sed 's/.*offset=\\([0-9]*\\).*/\\1/')\n"
     f"{GRP} pricer\n"
     f"kafka-console-consumer.sh {B} --topic prices --partition $P --offset $O --max-messages 1 --property print.key=true --property key.separator=: 2>/dev/null > /tmp/poison.txt\n"
     "cat /tmp/poison.txt\n"
     f"kafka-console-producer.sh {B} --topic prices-dlq --property parse.key=true --property key.separator=: < /tmp/poison.txt\n"
     f"kafka-consumer-groups.sh {B} --group pricer --topic prices:$P --reset-offsets --to-offset $(( O + 1 )) --execute\n"
     f"{GRP} pricer\n\n"
     "# 독 메시지(poison message)는 몇 번을 다시 해도 실패하므로, 그대로 두면 그 파티션 전체가 막힌다. 다른 곳(DLQ)에 남기고 넘겨야 잃지도 막히지도 않는다.\n"
     "# 키를 지켜 DLQ 에 두어야 나중에 고쳐 다시 넣을 때 같은 키의 순서를 따질 수 있다. 앱이 이 일을 스스로 하게 만드는 것이 근본 해결이다",
     S1,
     [chk('DLQ 에 그 메시지 하나가 키·값 그대로 있다',
          total_is('prices-dlq', 1) + f' && kafka-console-consumer.sh {B} --topic prices-dlq --from-beginning --property print.key=true --max-messages 1 --timeout-ms 6000 2>/dev/null > /var/tmp/.lab_got; '
          'r=1; [ "$(cat /var/tmp/.lab_got)" = "$(cat /var/tmp/.lab_poison)" ] && r=0; rm -f /var/tmp/.lab_got; exit $r'),
      chk('그 파티션만 한 칸 넘겼고 다른 파티션은 그대로다', group_is('pricer', 'prices', 3))])

# 2
b.nt('커밋하지 못하고 죽은 앱의 위치 맞추기',
     f'원장 기록 서비스(컨슈머 그룹 `ledger-writer`, 토픽 `ledger`)는 메시지를 원장 DB 에 쓴 **뒤에** 직접 커밋합니다(`enable.auto.commit=false`). '
     f'그런데 커밋이 계속 실패하다가 배포 때 강제로 죽었습니다. 로그 `{L}/processed.log` 에는 DB 에 쓴 메시지마다 파티션과 오프셋이 남아 있습니다.\n\n'
     '이대로 다시 띄우면 이미 DB 에 쓴 이체를 또 씁니다. 다시 띄우기 전에 그룹 `ledger-writer` 의 위치를 **로그에 남은 처리 기록에 맞춰** 옮기세요. '
     '로그에 처리 기록이 없는 파티션은 지금 위치 그대로 둡니다.\n\n'
     f'- 그룹 상태: `{GRP} ledger-writer`\n'
     f'- 여러 파티션을 한 번에 옮기기: `kafka-consumer-groups.sh {B} --group 그룹 --reset-offsets --from-file 파일 --execute` (파일은 줄마다 `토픽,파티션,오프셋`, `--dry-run` 으로 먼저 보기)\n\n'
     + WAIT.format(s=25),
     '파티션마다 로그에 남은 가장 큰 오프셋을 찾으세요. 커밋 위치는 "다음에 읽을 오프셋" 이라 그 값에 1 을 더합니다. 로그 줄은 파티션이 섞여 있고 순서도 오프셋 순이 아닙니다.',
     f"head -3 {L}/processed.log; tail -2 {L}/processed.log\n{GRP} ledger-writer\n"
     f"grep 'wrote' {L}/processed.log | sed 's/.*partition=\\([0-9]*\\) offset=\\([0-9]*\\).*/\\1 \\2/' "
     "| awk '{if (!($1 in m) || $2 + 0 > m[$1]) m[$1] = $2 + 0} END {for (p in m) print \"ledger,\" p \",\" m[p] + 1}' > /tmp/commit.csv\n"
     "cat /tmp/commit.csv\n"
     f"kafka-consumer-groups.sh {B} --group ledger-writer --reset-offsets --from-file /tmp/commit.csv --dry-run\n"
     f"kafka-consumer-groups.sh {B} --group ledger-writer --reset-offsets --from-file /tmp/commit.csv --execute\n{GRP} ledger-writer\n\n"
     "# '처리 → 커밋' 순서는 최소 한 번 전달이다. 처리와 커밋 사이에 죽으면 다시 뜬 앱이 같은 메시지를 또 처리한다.\n"
     "# 위치를 처리 기록에 맞추는 것은 사고 뒤의 수습이다. 근본적으로는 DB 쪽에서 같은 tx 를 두 번 쓰지 않게(멱등) 하거나, 오프셋을 결과와 같은 DB 트랜잭션에 함께 저장한다",
     S2,
     [chk('파티션마다 처리 기록 다음 위치로 옮겼고 기록 없는 파티션은 그대로다', group_is('ledger-writer', 'ledger', 3))])

# 3
b.nt('같은 group.id 를 쓰는 다른 작업 떼어 내기',
     f'`{L}/ticket.txt` 의 장애를 처리하세요. 같은 그룹 이름(group.id)을 쓰는 컨슈머는 무엇을 읽든 한 그룹으로 묶여서, 하나가 붙거나 떠날 때마다 그룹 전체가 리밸런싱합니다.\n\n'
     '1. billing 그룹에 끼어든 다른 작업의 컨슈머를 찾아 멈추세요. billing-worker 는 계속 돌아야 합니다.\n'
     f'2. 그 작업의 설정 파일(`{L}` 안에 있습니다)에서 그룹 이름을 `report-batch` 로 바꾸세요. 다른 줄은 그대로 둡니다.\n'
     '3. billing 그룹에 남아 있는 `reports` 토픽의 커밋 오프셋을 지우세요(그래야 모니터링에서 lag 이 사라집니다). invoices 쪽은 지우면 안 됩니다.\n\n'
     f'- 그룹의 컨슈머마다 client.id 와 맡은 파티션: `{GRP} billing --members --verbose`\n'
     f'- 그룹에서 한 토픽의 오프셋 지우기: `kafka-consumer-groups.sh {B} --group 그룹 --delete-offsets --topic 토픽`\n'
     '- 컨슈머 프로세스 찾기: `ps -ef | grep [C]onsoleConsumer` (명령줄에 client.id 가 보입니다)\n\n'
     + WAIT.format(s=30),
     '멤버 목록에서 CLIENT-ID 가 billing-worker 가 아닌 것이 끼어든 작업입니다. 오프셋 지우기는 그 토픽을 읽는 멤버가 그룹에 남아 있으면 거부되니, 컨슈머를 먼저 멈추고 몇 초 뒤에 합니다.',
     f"cat {L}/ticket.txt\n{GRP} billing --members --verbose\nps -ef | grep [C]onsoleConsumer\n"
     "kill $(pgrep -f 'client[.]id=report-batch')\nsleep 3\n"
     f"{GRP} billing --members --verbose\n"
     f"sed -i 's/^group.id=billing$/group.id=report-batch/' {L}/report-batch.properties\ncat {L}/report-batch.properties\n"
     f"kafka-consumer-groups.sh {B} --group billing --delete-offsets --topic reports\n{GRP} billing\n\n"
     "# 그룹은 group.id 로만 묶인다. 다른 토픽을 읽는 작업이 같은 이름을 쓰면, 그 작업이 뜨고 질 때마다 billing 쪽 파티션도 멈췄다가 다시 나눠진다.\n"
     "# 떠난 작업의 커밋 오프셋은 offsets.retention.minutes(기본 7일) 동안 남아 lag 경보를 울리므로 --delete-offsets 로 치운다. 새 그룹 report-batch 는 earliest 로 처음부터 읽게 된다(필요하면 위치를 옮겨 둔다)",
     S3,
     [chk('billing 그룹에는 billing-worker 하나만 붙어 있다',
          f'{GRP} billing --members --verbose 2>/dev/null | awk \'$1 == "billing" && $2 != "-" {{c++; if ($4 != "billing-worker") bad = 1}} END {{exit !(c == 1 && !bad)}}\''),
      chk('보고서 작업 설정의 그룹 이름만 바뀌었다',
          f'f={L}/report-batch.properties; [ "$(grep -c "^group.id=" $f)" = 1 ] && grep -qx "group.id=report-batch" $f '
          '&& [ "$(grep -v "^group.id=" $f)" = "$(grep -v "^group.id=" /var/tmp/.lab_props)" ]'),
      chk('billing 그룹에 reports 오프셋이 없고 invoices 는 남아 있다',
          f'{GRP} billing 2>/dev/null > /var/tmp/.lab_desc; ! awk \'$1 == "billing" && $2 == "reports"\' /var/tmp/.lab_desc | grep -q . '
          '&& [ "$(awk \'$1 == "billing" && $2 == "invoices"\' /var/tmp/.lab_desc | wc -l)" = 3 ]')])

# 4
CFG = f'kafka-configs.sh {B} --entity-type topics --entity-name'
b.nt('엉뚱한 토픽에 걸린 compact 바로잡기',
     f'로그인 이벤트를 모으는 서비스가 어제부터 `user-events` 토픽에 이벤트를 보내지 못합니다. 실패한 이벤트는 `{L}/failed.txt`(키 없이 한 줄이 메시지 하나), 그때 출력은 `{L}/producer.log` 입니다. '
     f'어제 처리한 변경 요청이 `{L}/change-request.txt` 에 있습니다.\n\n'
     '1. 두 토픽(`user-events`, `user-profile`)의 정리 방식을 변경 요청이 뜻한 대로 바로잡으세요. user-events 는 원래 보관 기간이 지나면 지우는 기본 방식이었습니다.\n'
     '2. 실패한 이벤트를 `failed.txt` 그대로(키 없이, 한 번씩) `user-events` 에 다시 보내세요.\n\n'
     f'- 토픽 설정 보기: `{CFG} 토픽 --describe`, 바꾸기 `--alter --add-config 키=값`, 지우기 `--alter --delete-config 키`\n\n'
     + WAIT.format(s=30),
     'compact 토픽은 "키마다 마지막 값" 을 남기는 방식이라 키 없는 메시지는 받지 않습니다. 오류 문구와 두 토픽의 설정을 견주어 보면 누가 어디에 무엇을 걸었는지 보입니다. '
     '이벤트에 키를 붙여 보내 우회하면, 나중에 compaction 이 같은 키의 옛 이벤트를 지워 버립니다.',
     f"grep -m1 -E 'Exception' {L}/producer.log\ncat {L}/change-request.txt\n{CFG} user-events --describe\n{CFG} user-profile --describe\n"
     f"{CFG} user-events --alter --delete-config cleanup.policy\n{CFG} user-profile --alter --add-config cleanup.policy=compact\n"
     f"kafka-console-producer.sh {B} --topic user-events < {L}/failed.txt\nkafka-get-offsets.sh {B} --topic user-events\n\n"
     "# 브로커는 compact 토픽에 키 없는 메시지가 오면 InvalidRecordException 으로 거부한다. 키가 있어야 '키마다 마지막 값' 을 남길 수 있기 때문이다.\n"
     "# 이벤트 기록(모두 남겨야 하는 것)은 delete, 최신 상태(키마다 하나)는 compact 다. 설정을 바꿀 때는 --describe 로 대상 토픽 이름을 다시 확인한다",
     S4,
     [chk('user-events 는 보관 기간으로 지우는 방식이다',
          f'out=$({CFG} user-events --describe 2>/dev/null); echo "$out" | grep -q "^Dynamic configs for topic user-events " '
          '&& { ! echo "$out" | grep -q "^  cleanup.policy=" || echo "$out" | grep -q "^  cleanup.policy=delete "; }'),
      chk('user-profile 은 compact 다', f'{CFG} user-profile --describe 2>/dev/null | grep -q "^  cleanup.policy=compact "'),
      chk('실패한 이벤트가 한 번씩 들어갔다',
          total_is('user-events', '$(cat /var/tmp/.lab_total)')
          + f' && kafka-console-consumer.sh {B} --topic user-events --from-beginning --max-messages $(cat /var/tmp/.lab_total) --timeout-ms 6000 2>/dev/null > /var/tmp/.lab_got; '
          'r=1; [ "$(sort /var/tmp/.lab_got)" = "$(sort /var/tmp/.lab_all)" ] && r=0; rm -f /var/tmp/.lab_got; exit $r')])

# 5
b.nt('토픽은 받는데 프로듀서가 거부한 큰 보고서',
     f'월간 보고서(`{L}/report.json`, 한 줄짜리 메시지)를 토픽 `exports` 에 보내다 실패했습니다. 그때 출력은 `{L}/producer.log`, 프로듀서 설정은 `{L}/producer.properties` 입니다. '
     '토픽 `exports` 는 이미 4MB(`max.message.bytes=4000000`)까지 받도록 맞춰 두었으니 **토픽 설정은 바꾸지 마세요**.\n\n'
     '원인이 되는 설정을 `producer.properties` 에 더해 고친 뒤(다른 줄은 그대로), 그 설정 파일로 `report.json` 을 `exports` 에 보내세요.\n\n'
     f'- 설정 파일로 보내기: `kafka-console-producer.sh {B} --topic exports --producer.config {L}/producer.properties < {L}/report.json`\n'
     f'- 토픽 설정 보기: `{CFG} exports --describe`\n\n'
     + WAIT.format(s=15),
     '오류 문구가 어떤 설정의 값(1048576)을 넘었는지 알려 줍니다. 그 설정은 브로커나 토픽이 아니라 프로듀서 쪽 설정입니다. 파일 크기(`wc -c`)보다 넉넉하고 토픽 한도보다 크지 않게 잡습니다.',
     f"grep -m1 RecordTooLarge {L}/producer.log\nwc -c {L}/report.json\n{CFG} exports --describe\n"
     f"echo 'max.request.size=4000000' >> {L}/producer.properties\ncat {L}/producer.properties\n"
     f"kafka-console-producer.sh {B} --topic exports --producer.config {L}/producer.properties < {L}/report.json\n"
     f"kafka-get-offsets.sh {B} --topic exports\n\n"
     "# 메시지 크기 한도는 세 곳에 있다: 프로듀서 max.request.size(기본 1MB), 토픽 max.message.bytes(브로커 기본 message.max.bytes). 프로듀서 쪽은 보내기 전에 걸러 브로커 로그에는 아무것도 남지 않는다.\n"
     "# 세트 1209 는 토픽 쪽 한도였다. 큰 메시지가 잦으면 한도를 올리기보다 파일은 저장소에 두고 위치만 보내는 방식을 검토한다",
     S5,
     [chk('exports 토픽 설정은 그대로다',
          f'{CFG} exports --describe 2>/dev/null > /var/tmp/.lab_cfg; [ "$(grep -c "^  [a-z]" /var/tmp/.lab_cfg)" = 1 ] && grep -q "^  max.message.bytes=4000000 " /var/tmp/.lab_cfg'),
      chk('프로듀서 설정에 보고서를 보낼 수 있는 한도를 더했고 다른 줄은 그대로다',
          f'f={L}/producer.properties; v=$(grep -E "^[[:space:]]*max.request.size[[:space:]]*=" $f | tail -1 | sed "s/^[^=]*=//; s/[[:space:]]//g"); '
          '[ -n "$v" ] && [ "$v" -gt "$(wc -c < /var/tmp/.lab_report)" ] && [ "$(grep -v "max.request.size" $f)" = "$(cat /var/tmp/.lab_props)" ]'),
      chk('report.json 이 그대로 토픽에 들어갔다',
          total_is('exports', 1) + f' && kafka-console-consumer.sh {B} --topic exports --from-beginning --max-messages 1 --timeout-ms 6000 2>/dev/null > /var/tmp/.lab_got; '
          'r=1; cmp -s /var/tmp/.lab_got /var/tmp/.lab_report && r=0; rm -f /var/tmp/.lab_got; exit $r')])

b.choice('배포 때마다 일어나는 리밸런싱 줄이기',
         '컨슈머 6개가 한 그룹으로 도는 서비스를 배포할 때마다 인스턴스를 하나씩 다시 시작합니다(한 대에 약 20초). 그때마다 그룹 전체가 리밸런싱해 처리가 자주 멈춥니다. '
         '다시 시작하는 동안 그 인스턴스의 파티션을 다른 컨슈머에게 넘기지 않고 기다리게 하려면 무엇을 쓰나요?',
         '컨슈머마다 바뀌지 않는 이름을 붙이는 방법이 있습니다.',
         ['인스턴스마다 고정 group.instance.id, session.timeout.ms 는 재시작 시간보다 길게 둔다',
          '인스턴스마다 서로 다른 group.id 를 주어, 다시 시작해도 다른 컨슈머의 그룹에는 영향이 없게 미리 나눠 둔다',
          'max.poll.interval.ms 를 크게 늘려, 다시 시작하는 동안에도 그룹에서 빠지지 않은 것으로 보이게 만든다',
          'enable.auto.commit 을 끄고, 종료하기 직전에 직접 커밋하도록 바꿔서 리밸런싱 자체가 일어나지 않게 한다'], 0,
         '정적 멤버십(`group.instance.id`)을 쓰면 컨슈머가 떠날 때 그룹을 나가지 않고, 같은 id 로 `session.timeout.ms` 안에 돌아오면 같은 파티션을 그대로 받아 리밸런싱이 일어나지 않습니다. '
         'group.id 를 나누면 컨슈머마다 모든 파티션을 따로 받아 같은 메시지를 여러 번 처리합니다(3번 문제의 반대 실수). '
         'max.poll.interval.ms 는 "poll 사이 처리 시간" 의 한도라 프로세스가 내려가 연결이 끊기는 것과는 관계가 없고, 커밋 방식은 리밸런싱이 일어나는지를 바꾸지 못합니다.')

b.fill('그룹이 리밸런싱 중인지 보기',
       '그룹이 지금 파티션을 다시 나누는 중(`PreparingRebalance`·`CompletingRebalance`)인지, 안정된 상태(`Stable`)인지, 멤버가 하나도 없는지(`Empty`) 한 줄로 보려고 합니다. 빈칸의 옵션은?',
       '멤버 목록이나 오프셋이 아니라 그룹 하나의 상태를 묻는 옵션입니다.',
       'kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group billing --{0}',
       ['state', 'members', 'offsets', 'verbose'], [0],
       '`--state` 는 그룹의 코디네이터 브로커, 할당 전략, 상태(STATE), 멤버 수를 한 줄로 보여 줍니다. 리밸런싱이 잦으면 이 값이 Stable 과 PreparingRebalance 를 오갑니다. '
       '`--members` 는 컨슈머마다 client.id·호스트·맡은 파티션 수를, `--offsets` 는 파티션마다 커밋 위치와 lag 을(기본값), `--verbose` 는 `--members`·`--state` 에 붙여 더 자세히 보여 주는 옵션입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# 계속 실패하는 메시지의 partition 과 offset 을 본다
grep ERROR /srv/lab/pricer.log | tail -1
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group pricer

# 그 메시지 하나를 '키:값' 으로 꺼내 DLQ 에 보낸다
kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic prices --partition 2 --offset 9 --max-messages 1 --property print.key=true --property key.separator=: > /tmp/poison.txt
cat /tmp/poison.txt
kafka-console-producer.sh --bootstrap-server localhost:9092 --topic prices-dlq --property parse.key=true --property key.separator=: < /tmp/poison.txt

# 9번을 건너뛰고 다음인 10번부터 읽게 한다
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --group pricer --topic prices:2 --reset-offsets --to-offset 10 --execute
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group pricer

# 독 메시지(poison message)는 몇 번을 다시 해도 실패하므로, 그대로 두면 그 파티션 전체가 막힌다. 다른 곳(DLQ)에 남기고 넘겨야 잃지도 막히지도 않는다.
# 키를 지켜 DLQ 에 두어야 나중에 고쳐 다시 넣을 때 같은 키의 순서를 따질 수 있다. 앱이 이 일을 스스로 하게 만드는 것이 근본 해결이다''',
    2: EX + '''kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group ledger-writer

# DB 에 쓴 기록의 파티션·오프셋만 뽑아 번호 순서로 본다(로그에는 순서가 섞여 있다)
grep -o 'partition=[0-9]* offset=[0-9]*' /srv/lab/processed.log | sort -V

# 파티션마다 가장 큰 오프셋의 다음 번호로 옮긴다. 기록이 없는 파티션은 적지 않는다
cat > /tmp/commit.csv <<'EOF'
ledger,1,11
ledger,2,17
EOF
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --group ledger-writer --reset-offsets --from-file /tmp/commit.csv --dry-run
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --group ledger-writer --reset-offsets --from-file /tmp/commit.csv --execute
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group ledger-writer

# '처리 → 커밋' 순서는 최소 한 번 전달이다. 처리와 커밋 사이에 죽으면 다시 뜬 앱이 같은 메시지를 또 처리한다.
# 위치를 처리 기록에 맞추는 것은 사고 뒤의 수습이다. 근본적으로는 DB 쪽에서 같은 tx 를 두 번 쓰지 않게(멱등) 하거나, 오프셋을 결과와 같은 DB 트랜잭션에 함께 저장한다''',
    3: '''cat /srv/lab/ticket.txt

# invoices 가 아닌 reports 를 맡은 컨슈머가 끼어든 작업이다. client.id 로 프로세스를 찾아 끝낸다
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group billing --members --verbose
ps -ef | grep [C]onsoleConsumer
pkill -f client.id=report-batch

# 다음에 떠도 billing 에 끼지 않게 그룹 이름을 바꾼다
```edit /srv/lab/report-batch.properties
-group.id=billing
+group.id=report-batch
```

# 떠난 작업이 남긴 reports 위치를 지운다
sleep 3; kafka-consumer-groups.sh --bootstrap-server localhost:9092 --group billing --delete-offsets --topic reports
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group billing

# 그룹은 group.id 로만 묶인다. 다른 토픽을 읽는 작업이 같은 이름을 쓰면, 그 작업이 뜨고 질 때마다 billing 쪽 파티션도 멈췄다가 다시 나눠진다.
# 떠난 작업의 커밋 오프셋은 offsets.retention.minutes(기본 7일) 동안 남아 lag 경보를 울리므로 --delete-offsets 로 치운다. 새 그룹 report-batch 는 earliest 로 처음부터 읽게 된다(필요하면 위치를 옮겨 둔다)''',
    5: '''# 브로커가 아니라 프로듀서가 max.request.size(기본 1MB)를 넘었다며 거부했다
grep -m1 RecordTooLarge /srv/lab/producer.log
wc -c /srv/lab/report.json
kafka-configs.sh --bootstrap-server localhost:9092 --entity-type topics --entity-name exports --describe

# 보고서보다 크고 토픽 한도(4000000)를 넘지 않는 값을 맨 아래에 더한다
echo 'max.request.size=4000000' >> /srv/lab/producer.properties
cat /srv/lab/producer.properties
kafka-console-producer.sh --bootstrap-server localhost:9092 --topic exports --producer.config /srv/lab/producer.properties < /srv/lab/report.json
kafka-get-offsets.sh --bootstrap-server localhost:9092 --topic exports

# 메시지 크기 한도는 세 곳에 있다: 프로듀서 max.request.size(기본 1MB), 토픽 max.message.bytes(브로커 기본 message.max.bytes). 프로듀서 쪽은 보내기 전에 걸러 브로커 로그에는 아무것도 남지 않는다.
# 세트 1209 는 토픽 쪽 한도였다. 큰 메시지가 잦으면 한도를 올리기보다 파일은 저장소에 두고 위치만 보내는 방식을 검토한다'''
})

if __name__ == '__main__':
    preview(b)
