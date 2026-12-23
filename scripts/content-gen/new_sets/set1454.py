import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1454: 메시지 큐 단원 151(장애 대응) 실습 — 진짜 Kafka 장애 손연습. 1200(Kafka 장애 손연습, 출력 파일) 뒤에 둔다.
# 근거: 2026-12-17 조정자 지시 "단원 151 은 실습 비율이 가장 낮다(16/59). 진짜 Kafka 장애 손연습". 1200 은 출력 파일을 읽는 방식이라
#   "실제로 겪어 보는" 장애가 없다. 이 세트는 linux-kafka 샌드박스에서 장애를 진짜로 일으키고 진짜 도구로 고친다.
# 샌드박스 linux-kafka: 진짜 Apache Kafka 3.9.1(docs/specs/spec_kafka_sandbox.md). 문제마다 setup 이 kafka-lab-start 로 새 브로커를 띄운다.
#   기대값은 setup 이 진짜 도구로 읽어 /var/tmp/.lab_* 에 둔다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다, 1209 와 같다).
# 이 이미지에서 확인한 것(3.9.1, 2026-12-17):
#   - 브로커 한 대(RF 1)에서는 min.insync.replicas=2 를 걸어도 acks=all 쓰기가 거부되지 않는다(브로커가 min.insync 를 복제 수로 낮춰 쓴다, 1209 에도 적음).
#     그래서 2번은 같은 컨테이너에 브로커를 하나 더(node.id=2, 9094, 브로커 전용) 띄워 RF 2 토픽을 만들고 그 브로커를 내려 진짜 NOT_ENOUGH_REPLICAS 를 낸다.
#     두 브로커 + 도구 한 번이 약 0.6GiB 로 1GiB 안이다. 두 번째 브로커는 힙 128MB 로도 뜨게 log.cleaner.dedupe.buffer.size 를 8MB 로 줄였다(기본 128MB 면 OOM).
#   - 보관 크기(retention.bytes)로 지우는 것은 세그먼트 단위라, 1번은 토픽에 segment.bytes=1024 를 걸고 batch.size 를 작게 보내 세그먼트를 여럿 만든다.
#     보관 점검은 브로커가 뜬 뒤 30초 지나야 처음 돌기 때문에 kafka-lab-start 에 log.initial.task.delay.ms=1000·log.retention.check.interval.ms=1000 을 준다.
#     커밋 위치가 지워진 범위에 들면 auto.offset.reset=latest 컨슈머(그룹, --from-beginning 없음)는 그 파티션을 끝으로 건너뛰고 그 위치를 커밋한다.
#   - 컨슈머의 max.partition.fetch.bytes(1MB)보다 큰 2MB 메시지도 컨슈머는 받아 간다(멈추지 않는다). 그래서 "컨슈머가 크기 한도에 걸려 멈춤" 은 실습으로 쓰지 않고 객관식으로 바로잡는다.
#   - 자동 생성이 꺼진 브로커에 없는 토픽으로 보내면 프로듀서는 max.block.ms(기본 60초) 동안 기다린 뒤 "not present in metadata" 로 실패한다. setup 은 3초로 줄여 진짜 로그를 만든다.
#   - 키 파티션은 murmur2 로 정해진다. 4번 setup 은 python3 로 같은 계산을 해 키를 고르고, 진짜 describe 로 맞는지 확인한다.
# 비교한 세트(분야 전체 실습 제목·문제와 new_sets 를 retention, auto.offset.reset, min.insync, NOT_ENOUGH, auto.create, UNKNOWN_TOPIC, lag, 핫 파티션, 오타 로 grep):
#   114(퀴즈: lag·리밸런싱·min.insync 개념), 1200(출력 파일: 없는 토픽 이름을 설정에서 고치기, 디스크 토픽, 리밸런싱, 읽기 전에 지워진 메시지 수 세기, 보관 기간 빈칸),
#   1007(출력 파일: 리더 없는 파티션·ISR), 1015(출력 파일: 노는 컨슈머, 한 파티션에 몰린 lag 찾기, 되돌리기 건수), 1209(진짜: 커밋 없는 파티션, 키와 파티션, 토픽 설정,
#   큰 메시지 토픽 설정, 붙은 컨슈머 되돌리기, delete-records, 객관식 "지운 범위에 걸린 커밋 오프셋"), 1350(진짜 기초: 토픽 만들기·보내기·키·그룹 위치·나눠 받기), 1204·1207(출력 파일).
#   겹치지 않게 고른 각도: 1 지워진 위치 때문에 latest 로 건너뛴 파티션만 남은 첫 기록으로 되돌리기(1200:5 는 잃은 수 세기, 1209 객관식은 earliest 일 때 개념),
#   2 브로커가 빠져 ISR 이 min.insync 아래로 떨어진 acks=all 쓰기 실패를 설정을 낮추지 않고 고치기, 3 자동 생성이 켜진 브로커에서 오타 토픽으로 샌 메시지를 키를 지켜 옮기고 오타 토픽 지우기
#   (1200:1 은 자동 생성이 꺼진 클러스터에서 설정 파일의 이름 고치기), 4 lag 이 몰린 파티션에서 아직 안 읽은 구간의 키를 세어 원인 키 찾기(1015:2 는 파티션만, 처음부터 세면 틀리게 만듦),
#   5 자동 생성이 꺼진 브로커에서 실패한 이벤트를 승인된 설정대로 토픽을 만들어 다시 보내기(1350:1 은 신청서대로 만들기만).
# 학습자는 root. 채점은 dash. 토픽·키·값·파티션 수·커밋 위치는 매번 바뀐다.

B = '--bootstrap-server localhost:9092'
L = '/srv/lab'
WAIT = '브로커는 `localhost:9092` 입니다. 문제를 열 때 진짜 브로커를 새로 띄우고 장애를 만드느라 터미널이 열리기까지 {s}초쯤 걸리고, 도구는 자바 프로그램이라 한 번에 1~2초 걸립니다.'
TMO = '`--timeout-ms` 로 끝내면 마지막에 `ERROR ... TimeoutException` 과 `Processed a total of N messages` 가 표준 에러로 찍히는데, 더 읽을 메시지가 없어 끝났다는 뜻입니다.'


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


# 공통: 앞 문제의 콘솔 컨슈머와 두 번째 브로커를 끄고, 브로커를 새로 띄운다(데이터는 kafka-lab-start 가 지운다)
COMMON = r'''set -e
cd /
pkill -f '[C]onsoleConsumer' 2>/dev/null || true
pkill -f 'kafka[.]Kafka /etc/kafka-lab/broker2' 2>/dev/null || true
for i in $(seq 1 40); do pgrep -f 'kafka[.]Kafka /etc/kafka-lab/broker2' >/dev/null || break; sleep 0.25; done
pkill -9 -f 'kafka[.]Kafka /etc/kafka-lab/broker2' 2>/dev/null || true
rm -rf /srv/lab /tmp/*.txt /tmp/*.json /tmp/*.csv /var/tmp/.lab_* /var/lib/kafka2 /etc/kafka-lab/broker2.properties; mkdir -p /srv/lab
kafka-lab-start LABARGS >/dev/null
B="--bootstrap-server localhost:9092"
'''


def setup(body, args=''):
    script = COMMON.replace('LABARGS', args) + body
    return put('/var/tmp/.s.sh', script) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


def same(f, ans):
    return f'[ -s /var/tmp/{ans} ] && [ -f {f} ] && [ "$(tr -d "[:space:]" < {f})" = "$(cat /var/tmp/{ans})" ]'


def keyed_exact(topic, ans, total):
    # 토픽에 든 메시지(키<탭>값)가 기대 목록과 같고, 끝 오프셋 합이 기대 건수다(두 번 보내면 실패)
    return (f'[ "$(kafka-get-offsets.sh {B} --topic {topic} 2>/dev/null | awk -F: \'{{s += $3}} END {{print s + 0}}\')" = "$(cat /var/tmp/{total})" ] '
            f'&& kafka-console-consumer.sh {B} --topic {topic} --from-beginning --property print.key=true --max-messages $(cat /var/tmp/{total}) --timeout-ms 6000 2>/dev/null > /var/tmp/.lab_got; '
            f'r=1; [ "$(sort /var/tmp/.lab_got)" = "$(sort /var/tmp/{ans})" ] && r=0; rm -f /var/tmp/.lab_got; exit $r')


# 1: 보관 크기 덮어쓰기가 커밋 위치를 지웠고, latest 로 다시 뜬 앱이 그 파티션을 건너뛰었다
S1 = setup(r'''kafka-topics.sh $B --create --topic settlements --partitions 3 --config segment.bytes=1024 >/dev/null 2>&1
S=$RANDOM
seq 1 300 | awk -v s=$S '{printf "store-%d:{\"settle\":\"st-%d-%d\",\"amount\":%d}\n", $1 % 13, s, $1, ($1 * 37) % 900 + 100}' \
  | kafka-console-producer.sh $B --topic settlements --property parse.key=true --property key.separator=: --producer-property batch.size=200 --producer-property linger.ms=0 >/dev/null 2>&1
kafka-get-offsets.sh $B --topic settlements 2>/dev/null | grep '^settlements:' > /var/tmp/.lab_leo
[ "$(wc -l < /var/tmp/.lab_leo)" = 3 ]
m=$(( RANDOM % 3 )); : > /var/tmp/.lab_csv
while IFS=: read t p e; do
  if [ $p = $m ]; then c=$(( e - 2 - RANDOM % 3 )); else c=$(( 1 + RANDOM % 4 )); fi
  echo "settlements,$p,$c" >> /var/tmp/.lab_csv
done < /var/tmp/.lab_leo
kafka-consumer-groups.sh $B --group settle --reset-offsets --from-file /var/tmp/.lab_csv --execute >/dev/null 2>&1
kafka-consumer-groups.sh $B --describe --group settle > /srv/lab/before.txt 2>/dev/null
kafka-configs.sh $B --entity-type topics --entity-name settlements --alter --add-config retention.bytes=1024 >/dev/null 2>&1
ok=0
for i in 1 2 3 4 5 6 7 8; do
  sleep 1
  kafka-get-offsets.sh $B --topic settlements --time -2 2>/dev/null | grep '^settlements:' > /var/tmp/.lab_start
  if awk -F: -v m=$m 'NR == FNR {split($0, a, ","); c[a[2]] = a[3]; next} {n++; if ($2 == m) {if ($3 + 0 > c[$2]) bad = 1} else if ($3 + 0 <= c[$2]) bad = 1} END {exit bad || n != 3}' /var/tmp/.lab_csv /var/tmp/.lab_start; then ok=1; break; fi
done
[ $ok = 1 ]
# 건너뛸 파티션에도 남은 기록이 있어야 한다(남은 첫 기록 < 끝)
awk -F: -v m=$m 'NR == FNR {e[$2] = $3; next} $2 != m && $3 + 0 >= e[$2] + 0 {bad = 1} END {exit bad}' /var/tmp/.lab_leo /var/tmp/.lab_start
kafka-console-consumer.sh $B --topic settlements --group settle --timeout-ms 3000 > /srv/lab/app-processed.txt 2>/dev/null || true
kafka-consumer-groups.sh $B --describe --group settle 2>/dev/null | awk '$1 == "settle" && $2 == "settlements" {c++; if ($4 != $5) bad = 1} END {exit !(c == 3 && !bad)}'
awk -F: -v m=$m '$2 != m {print $2}' /var/tmp/.lab_leo > /var/tmp/.lab_skipped
rm -f /var/tmp/.lab_csv /var/tmp/.lab_start /var/tmp/.lab_leo
cat > /srv/lab/ticket.txt <<EOF
[장애 기록] 정산 서비스(컨슈머 그룹 settle, 토픽 settlements)가 이틀 멈췄다가 오늘 다시 떴습니다.
그 사이 누군가 settlements 에 보관 크기 덮어쓰기(retention.bytes)를 잘못 걸었습니다. 원래는 브로커 기본값을 따르던 토픽입니다.
before.txt 는 멈추기 직전에 저장해 둔 그룹 상태입니다. app-processed.txt 는 오늘 다시 뜬 앱이 처리한 메시지인데, 남아 있던 것보다 훨씬 적습니다.
앱 설정: auto.offset.reset=latest
(segment.bytes=1024 는 실습용으로 세그먼트를 작게 만든 것이니 그대로 두세요.)
EOF
''', '"log.initial.task.delay.ms=1000" "log.retention.check.interval.ms=1000"')

# 2: 브로커 두 대, RF 2 토픽에 min.insync.replicas=2. 브로커 2 가 내려가 acks=all 쓰기가 거부된다
S2 = setup(r'''CID=$(sed -n 's/^cluster.id=//p' /var/lib/kafka/meta.properties)
mkdir -p /etc/kafka-lab /var/lib/kafka2
cat > /etc/kafka-lab/broker2.properties <<CFG
process.roles=broker
node.id=2
controller.quorum.voters=1@localhost:9093
listeners=PLAINTEXT://localhost:9094
advertised.listeners=PLAINTEXT://localhost:9094
controller.listener.names=CONTROLLER
listener.security.protocol.map=CONTROLLER:PLAINTEXT,PLAINTEXT:PLAINTEXT
log.dirs=/var/lib/kafka2
num.network.threads=2
num.io.threads=2
background.threads=2
log.retention.bytes=104857600
log.cleaner.dedupe.buffer.size=8388608
group.initial.rebalance.delay.ms=0
offsets.topic.replication.factor=1
CFG
kafka-storage.sh format -t "$CID" -c /etc/kafka-lab/broker2.properties >/dev/null
LOG_DIR=/var/log/kafka-lab-logs2 nohup sh -c 'exec "$0" "$1"' /opt/kafka/bin/kafka-server-start.sh /etc/kafka-lab/broker2.properties > /var/log/kafka-lab2.log 2>&1 &
b2=$!
ok=0; for i in $(seq 1 150); do grep -q 'Kafka Server started' /var/log/kafka-lab2.log && nc -z localhost 9094 && { ok=1; break; }; sleep 0.2; done
[ $ok = 1 ] || { tail -20 /var/log/kafka-lab2.log >&2; exit 1; }
kafka-topics.sh $B --create --topic payments --partitions 2 --replication-factor 2 --config min.insync.replicas=2 >/dev/null 2>&1
S=$(( 100 + RANDOM % 900 )); M=$(( 6 + RANDOM % 5 )); K=$(( 4 + RANDOM % 4 ))
seq 1 $M | awk -v s=$S '{printf "cust-%d:{\"payment\":\"pay-%d-%d\",\"amount\":%d}\n", ($1 * 7) % 13, s, $1, ($1 * 53) % 900 + 100}' > /var/tmp/.lab_first
seq $(( M + 1 )) $(( M + K )) | awk -v s=$S '{printf "cust-%d:{\"payment\":\"pay-%d-%d\",\"amount\":%d}\n", ($1 * 7) % 13, s, $1, ($1 * 53) % 900 + 100}' > /srv/lab/pending.txt
kafka-console-producer.sh $B --topic payments --property parse.key=true --property key.separator=: < /var/tmp/.lab_first >/dev/null 2>&1
[ "$(kafka-get-offsets.sh $B --topic payments 2>/dev/null | awk -F: '{s += $3} END {print s + 0}')" = "$M" ]
kill $b2; wait $b2 2>/dev/null || true
# 리더가 모두 브로커 1 로 옮겨지고 ISR 이 1 로 줄 때까지
ok=0; for i in $(seq 1 10); do
  [ "$(kafka-topics.sh $B --describe --topic payments 2>/dev/null | grep -c 'Leader: 1[[:space:]].*Isr: 1[[:space:]]')" = 2 ] && { ok=1; break; }; sleep 1
done
[ $ok = 1 ]
kafka-console-producer.sh $B --topic payments --property parse.key=true --property key.separator=: --request-required-acks all < /srv/lab/pending.txt > /srv/lab/producer.log 2>&1 || true
grep -q NotEnoughReplicasException /srv/lab/producer.log
[ "$(kafka-get-offsets.sh $B --topic payments 2>/dev/null | awk -F: '{s += $3} END {print s + 0}')" = "$M" ]
cat /var/tmp/.lab_first /srv/lab/pending.txt | sed 's/:/\t/' > /var/tmp/.lab_expect; echo $(( M + K )) > /var/tmp/.lab_total; rm -f /var/tmp/.lab_first
''')

# 3: 자동 생성이 켜진 브로커. 설정 오타로 주문 이벤트가 엉뚱한 토픽에 샜다
S3 = setup(r'''kafka-topics.sh $B --create --topic orders --partitions 3 >/dev/null 2>&1
kafka-topics.sh $B --create --topic orders-retry --partitions 1 >/dev/null 2>&1
kafka-topics.sh $B --create --topic orders-dlq --partitions 1 >/dev/null 2>&1
T=$(shuf -n1 -e ordres oders ordrs)
S=$(( 100 + RANDOM % 900 )); M=$(( 12 + RANDOM % 8 )); K=$(( 6 + RANDOM % 6 ))
seq 1 $(( M + K )) | awk -v s=$S '{printf "cust-%d:{\"order\":\"o-%d-%d\",\"amount\":%d}\n", ($1 * 11) % 17, s, $1, ($1 * 29) % 900 + 100}' > /var/tmp/.lab_all
head -n $M /var/tmp/.lab_all > /var/tmp/.lab_a; tail -n $K /var/tmp/.lab_all > /var/tmp/.lab_b
kafka-console-producer.sh $B --topic orders --property parse.key=true --property key.separator=: < /var/tmp/.lab_a >/dev/null 2>&1
printf 'cust-1:{"order":"o-%d-r1","retry":1}\ncust-2:{"order":"o-%d-r2","retry":1}\n' $S $S | kafka-console-producer.sh $B --topic orders-retry --property parse.key=true --property key.separator=: >/dev/null 2>&1
printf 'cust-3:{"order":"o-%d-d1","error":"bad amount"}\n' $S | kafka-console-producer.sh $B --topic orders-dlq --property parse.key=true --property key.separator=: >/dev/null 2>&1
kafka-console-producer.sh $B --topic $T --property parse.key=true --property key.separator=: < /var/tmp/.lab_b >/dev/null 2>&1
[ "$(kafka-get-offsets.sh $B --topic $T 2>/dev/null | awk -F: '{s += $3} END {print s + 0}')" = "$K" ]
sed 's/:/\t/' /var/tmp/.lab_all > /var/tmp/.lab_expect; echo $(( M + K )) > /var/tmp/.lab_total; echo $T > /var/tmp/.lab_typo
rm -f /var/tmp/.lab_all /var/tmp/.lab_a /var/tmp/.lab_b
cat > /srv/lab/ticket.txt <<EOF
[장애 기록] 어제 오후 배포한 주문 서비스 설정에서 토픽 이름에 오타가 나, 그동안의 주문 이벤트가 orders 가 아닌 엉뚱한 토픽으로 나갔습니다.
설정은 이미 고쳐 다시 배포했습니다. orders-retry 와 orders-dlq 는 원래 쓰는 재시도·실패 토픽입니다.
EOF
''')

# 4: 알림 그룹의 lag 이 한 파티션에 몰렸다. 이미 처리한 구간에는 다른 키가 많다
S4 = setup(r'''kafka-topics.sh $B --create --topic notifications --partitions 3 >/dev/null 2>&1
cat > /var/tmp/.lab_mm.py <<'PY'
import random, sys
def murmur2(d):
    m = 0x5bd1e995; h = (0x9747b28c ^ len(d)) & 0xffffffff
    for i in range(len(d) // 4):
        k = d[i*4] | (d[i*4+1] << 8) | (d[i*4+2] << 16) | (d[i*4+3] << 24)
        k = (k * m) & 0xffffffff; k ^= k >> 24; k = (k * m) & 0xffffffff
        h = (h * m) & 0xffffffff; h ^= k
    r = len(d) % 4; b = len(d) & ~3
    if r == 3: h ^= d[b+2] << 16
    if r >= 2: h ^= d[b+1] << 8
    if r >= 1: h ^= d[b]; h = (h * m) & 0xffffffff
    h ^= h >> 13; h = (h * m) & 0xffffffff; h ^= h >> 15
    return h
def part(k): return (murmur2(k.encode()) & 0x7fffffff) % 3
keys = ['tenant-%d' % random.randint(1000, 9999) for _ in range(40)]
keys = list(dict.fromkeys(keys))
hot = keys[0]; hp = part(hot)
old = next(k for k in keys[1:] if part(k) == hp)
others = [k for k in keys[1:] if k != old][:9]
s = random.randint(100, 999)
done, new = [], []
for i in range(70): done.append('%s:{"notify":"n-%d-a%d"}' % (old, s, i))
for k in others + [hot]:
    for i in range(2): done.append('%s:{"notify":"n-%d-%s-a%d"}' % (k, s, k, i))
for i in range(random.randint(45, 60)): new.append('%s:{"notify":"n-%d-b%d"}' % (hot, s, i))
for k in others + [old]:
    for i in range(random.randint(1, 3)): new.append('%s:{"notify":"n-%d-%s-b%d"}' % (k, s, k, i))
random.shuffle(done); random.shuffle(new)
open('/var/tmp/.lab_done', 'w').write('\n'.join(done) + '\n')
open('/var/tmp/.lab_new', 'w').write('\n'.join(new) + '\n')
open('/var/tmp/.lab_part', 'w').write('%d\n' % hp)
open('/var/tmp/.lab_key', 'w').write(hot + '\n')
PY
python3 /var/tmp/.lab_mm.py; rm -f /var/tmp/.lab_mm.py
kafka-console-producer.sh $B --topic notifications --property parse.key=true --property key.separator=: < /var/tmp/.lab_done >/dev/null 2>&1
kafka-consumer-groups.sh $B --group notifier --topic notifications --reset-offsets --to-latest --execute >/dev/null 2>&1
kafka-console-producer.sh $B --topic notifications --property parse.key=true --property key.separator=: < /var/tmp/.lab_new >/dev/null 2>&1
# 진짜 describe 로 lag 이 가장 큰 파티션이 계산과 같은지 확인
kafka-consumer-groups.sh $B --describe --group notifier 2>/dev/null | awk '$1 == "notifier" && $6 + 0 > max {max = $6 + 0; p = $3} END {print p}' > /var/tmp/.lab_chk
[ "$(cat /var/tmp/.lab_chk)" = "$(cat /var/tmp/.lab_part)" ]
rm -f /var/tmp/.lab_chk /var/tmp/.lab_done /var/tmp/.lab_new
''')

# 5: 자동 생성이 꺼진 브로커. 새 서비스가 아직 없는 토픽에 보내다 실패했다
S5 = setup(r'''kafka-topics.sh $B --create --topic shipments --partitions 3 >/dev/null 2>&1
P=$(( 4 + RANDOM % 3 )); D=$(( 2 + RANDOM % 5 ))
S=$(( 100 + RANDOM % 900 )); K=$(( 8 + RANDOM % 6 ))
seq 1 $K | awk -v s=$S '{printf "order-%d-%d:{\"event\":\"picked\",\"seq\":%d}\n", s, $1, $1}' > /srv/lab/pending.txt
head -n 1 /srv/lab/pending.txt > /var/tmp/.lab_one  # 메시지마다 max.block.ms 를 기다리므로 로그는 첫 건으로만 만든다
kafka-console-producer.sh $B --topic shipment-events --property parse.key=true --property key.separator=: --producer-property max.block.ms=3000 < /var/tmp/.lab_one > /srv/lab/producer.log 2>&1 || true
grep -q 'not present in metadata' /srv/lab/producer.log; rm -f /var/tmp/.lab_one
sed 's/:/\t/' /srv/lab/pending.txt > /var/tmp/.lab_expect; echo $K > /var/tmp/.lab_total
echo $P > /var/tmp/.lab_parts; echo $(( D * 86400000 )) > /var/tmp/.lab_ms
cat > /srv/lab/topic-request.txt <<EOF
[토픽 신청서 - 승인됨]
토픽 이름 : shipment-events
파티션 수 : $P
보관 기간 : ${D}일 (이 토픽에만 따로 겁니다)
복제 수   : 1 (실습 브로커가 한 대뿐입니다)
EOF
''', 'auto.create.topics.enable=false')

b = SetBuilder(1454, '진짜 Kafka 장애 손연습: 지워진 위치에서 건너뛴 파티션, ISR 이 모자라 거부되는 쓰기, 오타 토픽으로 샌 메시지, 한 키에 몰린 lag, 자동 생성이 꺼진 브로커',
               '진짜 Apache Kafka 3.9 브로커에서 장애를 실제로 일으켜 놓고, 원인을 찾아 kafka-*.sh 도구로 고칩니다. '
               '보관 설정이 커밋 위치를 지워 컨슈머가 조용히 건너뛴 메시지를 되찾고, 브로커 한 대가 빠져 acks=all 쓰기가 거부될 때 안전 설정을 낮추지 않고 고치고, '
               '오타 토픽으로 샌 메시지를 옮기고, lag 이 한 파티션에 몰린 원인을 읽지 않은 구간에서 찾습니다. '
               '문제를 열 때 브로커를 띄우고 장애를 만드느라 터미널이 열리기까지 15~40초쯤 걸립니다.',
               'linux-kafka', '메시지 큐', 151, 200, '📨',
               [{"title": "Kafka 컨슈머 설정 (auto.offset.reset, max.partition.fetch.bytes)", "url": "https://kafka.apache.org/39/documentation/#consumerconfigs"},
                {"title": "Kafka 토픽 설정 (retention.bytes, min.insync.replicas)", "url": "https://kafka.apache.org/39/documentation/#topicconfigs"},
                {"title": "Kafka 설계: 복제와 ISR", "url": "https://kafka.apache.org/39/documentation/#replication"},
                {"title": "Kafka 운영: 컨슈머 그룹 관리", "url": "https://kafka.apache.org/39/documentation/#basic_ops_consumer_group"}], 1454)
b.use_case = '컨슈머가 메시지를 건너뛰었거나, 쓰기가 NOT_ENOUGH_REPLICAS 로 거부되거나, 메시지가 엉뚱한 토픽으로 갔거나, lag 이 한 파티션에만 쌓일 때 원인을 찾고 데이터를 잃지 않게 되돌릴 수 있어요.'

GRP1 = f'kafka-consumer-groups.sh {B} --describe --group settle 2>/dev/null'
CFG = f'kafka-configs.sh {B} --entity-type topics --entity-name'

# 1
b.nt('지워진 위치 때문에 건너뛴 파티션 되찾기',
     f'`{L}/ticket.txt` 의 장애를 처리하세요. 지워진 기록은 되살릴 수 없지만, **아직 남아 있는데 앱이 건너뛴 기록**은 다시 처리하게 할 수 있습니다.\n\n'
     '1. `settlements` 에 잘못 걸린 보관 크기 덮어쓰기(`retention.bytes`)를 없애세요.\n'
     '2. 그룹 `settle` 이 건너뛴 파티션만, 남아 있는 첫 기록부터 다시 읽게 위치를 옮기세요. 멈추기 전 위치에서 제대로 이어 읽은 파티션은 이미 처리했으니 그대로 둡니다.\n\n'
     f'- 그룹 상태: `kafka-consumer-groups.sh {B} --describe --group settle` (CURRENT-OFFSET 이 커밋한 위치)\n'
     f'- 남은 첫 오프셋: `kafka-get-offsets.sh {B} --topic settlements --time -2` (`--time -1` 이면 끝 오프셋)\n'
     f'- 토픽 설정: `{CFG} settlements --describe`, 지우기는 `--alter --delete-config 키`\n'
     f'- 위치 옮기기: `kafka-consumer-groups.sh {B} --group settle --topic settlements:파티션 --reset-offsets --to-earliest --execute` 처럼 `토픽:파티션` 으로 파티션 하나만 고를 수 있습니다(`--dry-run` 으로 먼저 보기). `kafka-consumer-groups.sh {B} --group settle --reset-offsets --from-file 파일 --execute`(파일은 줄마다 `토픽,파티션,오프셋`)를 쓰면 여러 파티션을 한 번에 정한 위치로 옮깁니다.\n\n'
     + WAIT.format(s=40),
     '멈추기 전 커밋 위치(before.txt)와 지금 남은 첫 오프셋을 파티션마다 비교해 보세요. 커밋 위치가 이미 지워진 범위에 있으면, 컨슈머는 그 위치를 읽을 수 없어서 '
     '`auto.offset.reset` 을 따릅니다. latest 면 끝으로 뛰어 그 사이에 남아 있던 기록까지 건너뜁니다. `--all-topics` 나 `--topic settlements` 로 한꺼번에 되돌리면 제대로 읽은 파티션까지 다시 처리합니다.',
     f"cat {L}/ticket.txt {L}/before.txt\n{GRP1.replace(' 2>/dev/null', '')}\nkafka-get-offsets.sh {B} --topic settlements --time -2\n"
     f"{CFG} settlements --describe\n{CFG} settlements --alter --delete-config retention.bytes\n"
     f"kafka-get-offsets.sh {B} --topic settlements --time -2 2>/dev/null > /tmp/start.txt\n"
     "awk -F: 'NR == FNR {s[$2] = $3; next} $1 == \"settle\" && $2 == \"settlements\" && $4 + 0 < s[$3] + 0 {print \"settlements,\" $3 \",\" s[$3]}' /tmp/start.txt FS=' ' "
     f"{L}/before.txt > /tmp/reset.csv\ncat /tmp/reset.csv\n"
     f"kafka-consumer-groups.sh {B} --group settle --reset-offsets --from-file /tmp/reset.csv --execute\n{GRP1.replace(' 2>/dev/null', '')}\n\n"
     "# 커밋 위치가 남은 범위 밖이면 컨슈머는 OffsetOutOfRange 를 받고 auto.offset.reset 대로 옮긴다. latest 는 오류 없이 조용히 끝으로 뛰어 남아 있던 기록까지 건너뛴다.\n"
     "# 그래서 되돌릴 파티션은 '멈추기 전 커밋 < 지금 남은 첫 오프셋' 인 것뿐이다. 그 사이(커밋~남은 첫 오프셋)는 보관 설정이 이미 지워 되살릴 수 없다",
     S1,
     [chk('settlements 에 retention.bytes 덮어쓰기가 없다',
          f'out=$({CFG} settlements --describe 2>/dev/null); echo "$out" | grep -q "^Dynamic configs for topic settlements " && ! echo "$out" | grep -q "^  retention.bytes="'),
      chk('건너뛴 파티션은 남은 첫 기록부터, 이어 읽은 파티션은 그대로다',
          f'kafka-get-offsets.sh {B} --topic settlements --time -2 2>/dev/null > /var/tmp/.lab_now; {GRP1} > /var/tmp/.lab_desc; '
          'awk \'FILENAME == "/var/tmp/.lab_skipped" {sk[$1] = 1; next} FILENAME == "/var/tmp/.lab_now" {split($0, a, ":"); s[a[2]] = a[3]; next} '
          '$1 == "settle" && $2 == "settlements" {c++; want = ($3 in sk) ? s[$3] : $5; if ($4 == "-" || $4 + 0 != want + 0) bad = 1} END {exit !(c == 3 && !bad)}\' '
          '/var/tmp/.lab_skipped /var/tmp/.lab_now /var/tmp/.lab_desc')])

# 2
TD = f'kafka-topics.sh {B} --describe --topic payments 2>/dev/null'
b.nt('브로커가 빠져 거부되는 acks=all 쓰기',
     '이 문제는 브로커 **두 대**를 한 컨테이너에서 돌립니다(브로커 1: `localhost:9092`, 브로커 2: `localhost:9094`, 브로커 2 의 설정 파일은 `/etc/kafka-lab/broker2.properties`). '
     f'결제 이벤트 토픽 `payments` 는 복제 수 2 입니다. 방금 결제 서비스가 `{L}/pending.txt` 의 이벤트를 보내지 못했고, 그때 출력이 `{L}/producer.log` 에 있습니다.\n\n'
     '원인을 고치고, 실패한 이벤트를 `pending.txt` 그대로(`키:값`, 한 번씩) `payments` 에 다시 보내세요. '
     '**결제 데이터라서 안전 설정은 낮추면 안 됩니다**: 토픽의 `min.insync.replicas=2` 와 프로듀서의 `acks=all` 은 그대로 둡니다.\n\n'
     f'- 파티션마다 리더·복제본(Replicas)·따라잡은 복제본(Isr): `kafka-topics.sh {B} --describe --topic payments`\n'
     f'- 문제 있는 파티션만: `kafka-topics.sh {B} --describe --under-replicated-partitions` (ISR 이 복제본보다 적은 파티션), `--under-min-isr-partitions` (ISR 이 min.insync.replicas 보다 적은 파티션)\n'
     '- 브로커 띄우기: `kafka-server-start.sh -daemon 설정파일` (로그는 `/opt/kafka/logs/server.log`)\n'
     f'- 키 붙여 보내기: `kafka-console-producer.sh {B} --topic 토픽 --property parse.key=true --property key.separator=: < 파일` (이 도구의 기본 acks 는 all 입니다)\n\n'
     + WAIT.format(s=40),
     'NOT_ENOUGH_REPLICAS 는 "따라잡은 복제본(ISR) 수가 min.insync.replicas 보다 적어서 받지 않았다" 는 뜻입니다. Replicas 에는 있는데 Isr 에서 빠진 브로커가 누구인지 보세요. '
     '그 브로커를 다시 띄우면 몇 초 안에 따라잡고 ISR 에 돌아옵니다. 돌아온 것을 확인한 뒤 보내세요.',
     f"grep -m2 -E 'NOT_ENOUGH|NotEnough' {L}/producer.log\n{TD.replace(' 2>/dev/null', '')}\n"
     "kafka-server-start.sh -daemon /etc/kafka-lab/broker2.properties\n"
     f"for i in 1 2 3 4 5 6 7 8 9 10; do sleep 2; [ -z \"$(kafka-topics.sh {B} --describe --topic payments --under-replicated-partitions 2>/dev/null)\" ] && break; done\n"
     f"{TD.replace(' 2>/dev/null', '')}\n"
     f"kafka-console-producer.sh {B} --topic payments --property parse.key=true --property key.separator=: < {L}/pending.txt\n"
     f"kafka-get-offsets.sh {B} --topic payments\n\n"
     "# acks=all 은 'ISR 의 모든 복제본이 받았다' 는 뜻이라, ISR 이 1 로 줄면 min.insync.replicas=2 가 쓰기를 거부해 한 대만 가진 데이터를 막는다.\n"
     "# min.insync.replicas 를 1 로 낮추면 당장은 써지지만, 그 브로커 디스크가 죽으면 결제가 사라진다. 빠진 복제본을 되살리는 것이 맞는 수리다",
     S2,
     [chk('min.insync.replicas 는 2 그대로이고 모든 파티션의 ISR 에 두 브로커가 다 있다',
          f'{TD} > /var/tmp/.lab_td; grep -q "Configs:.*min.insync.replicas=2" /var/tmp/.lab_td && '
          'awk \'/Partition: / {c++; for (i = 1; i <= NF; i++) if ($i == "Isr:") {if (split($(i + 1), a, ",") != 2) bad = 1}} END {exit !(c == 2 && !bad)}\' /var/tmp/.lab_td'),
      chk('실패한 이벤트가 키를 달고 한 번씩 들어갔다', keyed_exact('payments', '.lab_expect', '.lab_total'))])

# 3
b.nt('오타 토픽으로 샌 메시지를 키 그대로 옮기기',
     f'`{L}/ticket.txt` 의 장애를 처리하세요. 이 브로커는 없는 토픽에 메시지를 보내면 그 토픽을 저절로 만듭니다(`auto.create.topics.enable=true`, 기본 파티션 1개).\n\n'
     '1. 오타 때문에 생긴 토픽을 찾아, 그 안의 주문 이벤트를 **원래 키(고객 번호) 그대로** `orders` 로 옮기세요. 한 번씩만 옮깁니다.\n'
     '2. 옮긴 뒤 오타 토픽을 지우세요. `orders-retry`, `orders-dlq` 는 지우면 안 됩니다.\n\n'
     f'- 토픽 목록: `kafka-topics.sh {B} --list`, 지우기: `kafka-topics.sh {B} --delete --topic 이름`\n'
     f'- 키와 함께 읽기: `kafka-console-consumer.sh {B} --topic 토픽 --from-beginning --timeout-ms 5000 --property print.key=true --property key.separator=:` 는 줄마다 `키:값` 을 찍습니다(`key.separator` 를 빼면 탭).\n'
     f'- 키 붙여 보내기: `kafka-console-producer.sh {B} --topic 토픽 --property parse.key=true --property key.separator=: < 파일`\n\n'
     + TMO + ' ' + WAIT.format(s=30),
     '목록에서 orders 와 비슷한데 다른 이름을 찾으세요. 키 없이 값만 옮기면 같은 고객의 주문이 여러 파티션에 흩어져 순서가 깨집니다. '
     '읽은 결과를 파일로 저장해 줄 수를 확인한 뒤 보내고, 지우는 것은 맨 마지막에 합니다.',
     f"cat {L}/ticket.txt\nkafka-topics.sh {B} --list\n"
     f"T=$(kafka-topics.sh {B} --list 2>/dev/null | grep -vx -e orders -e orders-retry -e orders-dlq -e '__consumer_offsets')\necho $T\n"
     f"kafka-console-consumer.sh {B} --topic $T --from-beginning --property print.key=true --property key.separator=: --timeout-ms 5000 2>/dev/null > /tmp/moved.txt\n"
     "wc -l /tmp/moved.txt; head -3 /tmp/moved.txt\n"
     f"kafka-console-producer.sh {B} --topic orders --property parse.key=true --property key.separator=: < /tmp/moved.txt\n"
     f"kafka-topics.sh {B} --delete --topic $T\nkafka-topics.sh {B} --list\n\n"
     "# 자동 생성이 켜져 있으면 오타 이름도 오류 없이 새 토픽이 되어 메시지가 조용히 쌓인다(기본 파티션 수, 기본 설정). 운영 클러스터는 보통 auto.create.topics.enable=false 로 둔다.\n"
     "# 옮길 때 키를 지켜야 기본 파티셔너가 같은 고객을 같은 파티션에 넣어 고객별 순서가 이어진다. 지우기는 옮긴 수를 확인한 뒤에 한다",
     S3,
     [chk('orders 에 원래 주문과 옮긴 주문이 키를 달고 한 번씩 있다', keyed_exact('orders', '.lab_expect', '.lab_total')),
      chk('오타 토픽은 없고 재시도·실패 토픽은 남아 있다',
          f'kafka-topics.sh {B} --list 2>/dev/null > /var/tmp/.lab_list; ! grep -qx "$(cat /var/tmp/.lab_typo)" /var/tmp/.lab_list '
          '&& grep -qx orders-retry /var/tmp/.lab_list && grep -qx orders-dlq /var/tmp/.lab_list && grep -qx orders /var/tmp/.lab_list')])

# 4
b.nt('lag 이 한 파티션에 몰린 원인 키 찾기',
     '알림 서비스(컨슈머 그룹 `notifier`, 토픽 `notifications`)의 lag 이 한 파티션에만 쌓여 그 파티션의 알림만 늦게 나갑니다. 컨슈머가 죽었는지, 특정 키가 몰렸는지 가리려고 합니다.\n\n'
     '- lag 이 가장 큰 파티션 번호를 `/tmp/partition.txt` 에\n'
     '- 그 파티션에서 **아직 읽지 않은** 메시지 가운데 가장 많은 키를 `/tmp/key.txt` 에\n\n'
     '값만 쓰세요. 쓰는 도구:\n'
     f'- `kafka-consumer-groups.sh {B} --describe --group notifier`\n'
     f'- 한 파티션의 정한 위치부터 읽기: `kafka-console-consumer.sh {B} --topic 토픽 --partition 번호 --offset 오프셋 --timeout-ms 5000 --property print.key=true` (줄마다 키와 값이 탭으로 나뉩니다)\n\n'
     + TMO + ' ' + WAIT.format(s=25),
     '읽지 않은 구간은 그 파티션의 CURRENT-OFFSET 부터 끝까지입니다. 처음부터 세면 이미 처리한 메시지의 키가 섞여 엉뚱한 답이 나옵니다. '
     '키마다 세려면 `cut -f1 | sort | uniq -c | sort -n` 을 쓰면 됩니다.',
     f"kafka-consumer-groups.sh {B} --describe --group notifier\n"
     f"kafka-consumer-groups.sh {B} --describe --group notifier 2>/dev/null | awk '$1 == \"notifier\" && $6 + 0 > m {{m = $6 + 0; p = $3; o = $4}} END {{print p, o}}' > /tmp/po.txt\n"
     "P=$(cut -d' ' -f1 /tmp/po.txt); O=$(cut -d' ' -f2 /tmp/po.txt); echo $P > /tmp/partition.txt\n"
     f"kafka-console-consumer.sh {B} --topic notifications --partition $P --offset $O --property print.key=true --timeout-ms 5000 2>/dev/null | cut -f1 | sort | uniq -c | sort -n | tail -3\n"
     f"kafka-console-consumer.sh {B} --topic notifications --partition $P --offset $O --property print.key=true --timeout-ms 5000 2>/dev/null | cut -f1 | sort | uniq -c | sort -n | tail -1 | awk '{{print $2}}' > /tmp/key.txt\n"
     "cat /tmp/partition.txt /tmp/key.txt\n\n"
     "# 한 키가 몰리면(대형 고객, 같은 키로 보내는 버그) 그 키의 파티션 하나만 밀리고 컨슈머를 늘려도 나아지지 않는다(파티션 하나는 그룹 안에서 컨슈머 하나만 읽는다).\n"
     "# 컨슈머가 죽은 것이라면 그 컨슈머가 맡은 파티션이 모두 함께 밀리고 키는 고르게 섞여 있다. 몰린 키는 키 설계(키에 하위 값 붙이기)나 그 고객 전용 토픽으로 푼다",
     S4,
     [chk('lag 이 가장 큰 파티션 번호가 맞다', same('/tmp/partition.txt', '.lab_part')),
      chk('읽지 않은 구간에 가장 많은 키가 맞다', same('/tmp/key.txt', '.lab_key'))])

# 5
b.nt('자동 생성이 꺼진 브로커에서 실패한 이벤트 다시 보내기',
     f'새 배송 서비스가 이벤트를 하나도 보내지 못했습니다. 보내려던 이벤트는 `{L}/pending.txt`(`키:값`), 그때 출력은 `{L}/producer.log` 에 있습니다. '
     f'이 브로커는 토픽을 저절로 만들지 않습니다. `{L}/topic-request.txt` 는 승인된 토픽 신청서입니다.\n\n'
     '원인을 확인하고, 신청서대로 토픽을 만든 뒤(파티션 수와 이 토픽만의 보관 기간) 실패한 이벤트를 키를 달고 한 번씩 보내세요.\n\n'
     f'- 토픽 만들기: `kafka-topics.sh {B} --create --topic 이름 --partitions 개수 --config 키=값` (보관 기간 `retention.ms` 는 밀리초)\n'
     f'- 확인: `kafka-topics.sh {B} --describe --topic 이름` 첫 줄의 `PartitionCount` 와 `Configs`\n\n'
     + WAIT.format(s=15),
     '`not present in metadata` 는 프로듀서가 그 토픽 정보를 받지 못한 채 기다리다 시간이 다 됐다는 뜻입니다(기본 60초, 이 앱은 3초). 그 사이 UNKNOWN_TOPIC_OR_PARTITION 경고가 반복됩니다. '
     '하루는 86400000 밀리초입니다.',
     f"grep -m3 -E 'UNKNOWN|not present' {L}/producer.log\ncat {L}/topic-request.txt\n"
     f"P=$(sed -n 's/^파티션 수 *: *//p' {L}/topic-request.txt); D=$(sed -n 's/^보관 기간 *: *\\([0-9]*\\)일.*/\\1/p' {L}/topic-request.txt)\n"
     f"kafka-topics.sh {B} --create --topic shipment-events --partitions $P --config retention.ms=$(( D * 86400000 ))\n"
     f"kafka-topics.sh {B} --describe --topic shipment-events\n"
     f"kafka-console-producer.sh {B} --topic shipment-events --property parse.key=true --property key.separator=: < {L}/pending.txt\n\n"
     "# 자동 생성이 꺼진 클러스터에서 없는 토픽으로 보내면 프로듀서는 오류 대신 메타데이터를 기다리다 max.block.ms 뒤에 실패한다. 그동안 send() 가 막혀 앱이 멈춘 것처럼 보인다.\n"
     "# 자동 생성에 기대지 않고 토픽을 미리 만들어야 파티션 수·보관 기간을 정한 대로 쓸 수 있다",
     S5,
     [chk('토픽의 파티션 수와 보관 기간이 신청서와 같다',
          f'kafka-topics.sh {B} --describe --topic shipment-events 2>/dev/null > /var/tmp/.lab_desc; '
          'grep -q "PartitionCount: $(cat /var/tmp/.lab_parts)[[:space:]]" /var/tmp/.lab_desc '
          '&& grep "^Topic: shipment-events" /var/tmp/.lab_desc | grep -qE "Configs:(.*,)? ?retention.ms=$(cat /var/tmp/.lab_ms)(,|$|[[:space:]])"'),
      chk('실패한 이벤트가 키를 달고 한 번씩 들어갔다', keyed_exact('shipment-events', '.lab_expect', '.lab_total'))])

b.choice('컨슈머 한도보다 큰 메시지',
         '토픽은 3MB 메시지까지 받도록 설정했고, 2MB 짜리 메시지 하나가 들어왔습니다. 컨슈머 설정은 기본값(`max.partition.fetch.bytes`=1MB, `fetch.max.bytes`=50MB)입니다. '
         'Kafka 3.9 컨슈머가 그 파티션을 읽으면 어떻게 될까요?',
         '컨슈머가 진행을 멈추지 않게 하려는 규칙이 있습니다(이 실습 이미지에서 직접 확인했습니다).',
         ['한도를 넘더라도 그 메시지 배치를 받아 와서 처리하고 다음 오프셋으로 넘어간다',
          '한도에 걸려 같은 오프셋을 계속 요청하며 그 파티션에서 영영 멈춰 선다',
          '한도를 넘는 메시지는 건너뛰고 경고만 남긴 채 다음 메시지부터 읽는다',
          'RecordTooLargeException 을 던지고 컨슈머가 그룹에서 빠져 끝나 버린다'], 0,
         '0.10.1(KIP-74)부터는 가져올 첫 배치가 `max.partition.fetch.bytes`·`fetch.max.bytes` 보다 커도 그 배치는 돌려줘서 컨슈머가 계속 나아갑니다. 한도는 "한 번에 얼마나 담을지" 의 기준일 뿐 메시지를 막지 않습니다. '
         '아주 옛 컨슈머는 실제로 같은 오프셋에서 멈췄기 때문에 "한도를 올려라" 는 오래된 조언이 남아 있습니다. 크기 때문에 실제로 막히는 곳은 쓰는 쪽(프로듀서 `max.request.size`, 토픽 `max.message.bytes`)이고, '
         '컨슈머 쪽은 큰 메시지가 많으면 메모리를 많이 쓰는 문제가 됩니다.')

b.fill('위치를 잃으면 건너뛰지 말고 멈추게 하기',
       '1번처럼 커밋 위치가 지워져 조용히 건너뛰는 일을 막으려고 합니다. 위치를 잃은 파티션을 만나면 처음이나 끝으로 옮기지 말고 예외를 던져 앱이 멈추게(사람이 판단하게) 하려면 컨슈머 설정을 무엇으로 두나요?',
       'earliest·latest 말고 "아무 데로도 옮기지 않는다" 는 값이 있습니다.',
       'auto.offset.reset={0}',
       ['none', 'error', 'disabled', 'committed'], [0],
       '`none` 이면 커밋 위치가 없거나 범위를 벗어난 파티션에서 `NoOffsetForPartitionException`·`OffsetOutOfRangeException` 을 던집니다. 앱은 멈추고 경보가 울리니, 사람이 확인하고 위치를 정합니다. '
       '`latest` 는 오류 없이 끝으로 뛰어 1번처럼 남은 기록을 건너뛰고, `earliest` 는 남은 처음부터 읽습니다. `error`·`disabled`·`committed` 는 이 설정에 없는 값이라 컨슈머가 뜨지 않습니다. '
       'none 은 새 그룹이 처음 붙을 때도 예외가 나므로, 처음 위치는 kafka-consumer-groups 로 미리 정해 둡니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /srv/lab/ticket.txt

# 잘못 걸린 보관 크기를 먼저 없앤다(더 지워지지 않게)
kafka-configs.sh --bootstrap-server localhost:9092 --entity-type topics --entity-name settlements --describe
kafka-configs.sh --bootstrap-server localhost:9092 --entity-type topics --entity-name settlements --alter --delete-config retention.bytes

# 멈추기 전 위치(CURRENT-OFFSET)가 지금 남은 첫 오프셋보다 앞이면, 그 파티션은 이어 읽지 못하고 끝으로 뛰었다
cat /srv/lab/before.txt
kafka-get-offsets.sh --bootstrap-server localhost:9092 --topic settlements --time -2

# 그런 파티션(0,1)만 남아 있는 첫 기록으로 옮긴다
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --group settle --topic settlements:0,1 --reset-offsets --to-earliest --dry-run
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --group settle --topic settlements:0,1 --reset-offsets --to-earliest --execute
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group settle

# 커밋 위치가 남은 범위 밖이면 컨슈머는 OffsetOutOfRange 를 받고 auto.offset.reset 대로 옮긴다. latest 는 오류 없이 조용히 끝으로 뛰어 남아 있던 기록까지 건너뛴다.
# 그래서 되돌릴 파티션은 '멈추기 전 커밋 < 지금 남은 첫 오프셋' 인 것뿐이다. 그 사이(커밋~남은 첫 오프셋)는 보관 설정이 이미 지워 되살릴 수 없다''',
    2: '''grep -m2 -E 'NOT_ENOUGH|NotEnough' /srv/lab/producer.log

# Isr 에 1만 있다. 브로커 2 가 빠져 있으니 다시 띄운다
kafka-topics.sh --bootstrap-server localhost:9092 --describe --topic payments
kafka-server-start.sh -daemon /etc/kafka-lab/broker2.properties

# Isr 에 1과 2가 모두 보이면 보낸다(안 보이면 몇 초 뒤 다시 본다)
sleep 15; kafka-topics.sh --bootstrap-server localhost:9092 --describe --topic payments
kafka-console-producer.sh --bootstrap-server localhost:9092 --topic payments --property parse.key=true --property key.separator=: < /srv/lab/pending.txt
kafka-get-offsets.sh --bootstrap-server localhost:9092 --topic payments

# acks=all 은 'ISR 의 모든 복제본이 받았다' 는 뜻이라, ISR 이 1 로 줄면 min.insync.replicas=2 가 쓰기를 거부해 한 대만 가진 데이터를 막는다.
# min.insync.replicas 를 1 로 낮추면 당장은 써지지만, 그 브로커 디스크가 죽으면 결제가 사라진다. 빠진 복제본을 되살리는 것이 맞는 수리다''',
    3: EX + '''cat /srv/lab/ticket.txt

# orders 와 비슷하지만 잘못 적힌 이름을 찾는다
kafka-topics.sh --bootstrap-server localhost:9092 --list

# '키:값' 으로 파일에 받아, 같은 꼴로 orders 에 보낸다
kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic ordres --from-beginning --property print.key=true --property key.separator=: --timeout-ms 5000 > /tmp/moved.txt
cat /tmp/moved.txt
kafka-console-producer.sh --bootstrap-server localhost:9092 --topic orders --property parse.key=true --property key.separator=: < /tmp/moved.txt

# 옮긴 것을 확인한 뒤 오타 토픽을 지운다
kafka-topics.sh --bootstrap-server localhost:9092 --delete --topic ordres
kafka-topics.sh --bootstrap-server localhost:9092 --list

# 자동 생성이 켜져 있으면 오타 이름도 오류 없이 새 토픽이 되어 메시지가 조용히 쌓인다(기본 파티션 수, 기본 설정). 운영 클러스터는 보통 auto.create.topics.enable=false 로 둔다.
# 옮길 때 키를 지켜야 기본 파티셔너가 같은 고객을 같은 파티션에 넣어 고객별 순서가 이어진다. 지우기는 옮긴 수를 확인한 뒤에 한다''',
    4: EX + '''# LAG 이 가장 큰 파티션과 그 줄의 CURRENT-OFFSET(다음에 읽을 위치)을 본다
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group notifier
echo 0 > /tmp/partition.txt

# 그 위치부터 끝까지 읽어 키(첫 칸)만 세고, 많은 키가 맨 아래에 오게 정렬한다
kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic notifications --partition 0 --offset 74 --property print.key=true --timeout-ms 5000 2>/dev/null | cut -f1 | sort | uniq -c | sort -n
echo tenant-1935 > /tmp/key.txt

# 한 키가 몰리면(대형 고객, 같은 키로 보내는 버그) 그 키의 파티션 하나만 밀리고 컨슈머를 늘려도 나아지지 않는다(파티션 하나는 그룹 안에서 컨슈머 하나만 읽는다).
# 컨슈머가 죽은 것이라면 그 컨슈머가 맡은 파티션이 모두 함께 밀리고 키는 고르게 섞여 있다. 몰린 키는 키 설계(키에 하위 값 붙이기)나 그 고객 전용 토픽으로 푼다''',
    5: EX + '''# 토픽이 없어서(UNKNOWN_TOPIC_OR_PARTITION) 실패했다
grep -m3 -E 'UNKNOWN|not present' /srv/lab/producer.log
cat /srv/lab/topic-request.txt

# 2일 × 86400초 × 1000 = 172800000 밀리초
kafka-topics.sh --bootstrap-server localhost:9092 --create --topic shipment-events --partitions 6 --config retention.ms=172800000
kafka-topics.sh --bootstrap-server localhost:9092 --describe --topic shipment-events
kafka-console-producer.sh --bootstrap-server localhost:9092 --topic shipment-events --property parse.key=true --property key.separator=: < /srv/lab/pending.txt

# 자동 생성이 꺼진 클러스터에서 없는 토픽으로 보내면 프로듀서는 오류 대신 메타데이터를 기다리다 max.block.ms 뒤에 실패한다. 그동안 send() 가 막혀 앱이 멈춘 것처럼 보인다.
# 자동 생성에 기대지 않고 토픽을 미리 만들어야 파티션 수·보관 기간을 정한 대로 쓸 수 있다'''
})

if __name__ == '__main__':
    preview(b)
