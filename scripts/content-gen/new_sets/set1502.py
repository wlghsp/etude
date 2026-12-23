import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1502: 메시지 큐 단원 148(Kafka 운영) 실습 — 진짜 Kafka 운영 손연습 3. 단원 148, 세트 1482 뒤에 둔다.
# 근거: 2026-12-22 조정자 지시(단원 148, 1209·1482 와 다른 진짜 Kafka 운영 3). linux-kafka 샌드박스(Apache Kafka 3.9.1 KRaft, docs/specs/spec_kafka_sandbox.md).
# 이 이미지에서 확인한 것(3.9.1, 2026-12-22):
#   - kafka-configs --entity-type brokers --entity-default --alter 는 재시작 없이 클러스터 기본값을 바꾼다(DYNAMIC_DEFAULT_BROKER_CONFIG). 토픽에 따로 건 값이 이를 이긴다.
#     server.properties 의 log.retention.hours 만 있을 때 토픽 retention.ms 의 synonyms 는 비어 보이고, 동적 기본값을 걸면 synonyms 에 STATIC_BROKER_CONFIG:log.retention.hours 가 함께 나온다.
#   - 쿼터(producer_byte_rate)는 기본 창(11×1초)으로는 2MB 남짓 보내는 동안 걸리지 않는다. 실습 브로커는 quota.window.size.seconds=1, quota.window.num=3 으로 띄워,
#     1MB 를 보내면 256KB/s 쿼터에 걸린 클라이언트는 약 0.23MB/s·throttle-time-max 약 1초, 쿼터 없는 클라이언트는 throttle 0 이다(kafka-producer-perf-test --print-metrics).
#   - kafka-consumer-groups --reset-offsets --to-current --all-topics --export --dry-run 은 "토픽,파티션,위치" CSV 를 찍고, 그 파일을 다른(없던) 그룹에 --from-file --execute 로 넣을 수 있다.
#   - 브로커 두 대(1492 와 같은 방식, 두 번째는 브로커 전용 9094)에서 RF 1 파티션을 kafka-reassign-partitions 로 옮기면 --execute 가 "Current partition replica assignment" JSON(되돌리기용)을 찍는다.
#     끝난 뒤 --verify 는 쓰로틀을 지우고, --list 는 "No partition reassignments found." 를 찍는다.
#   - kafka-log-dirs --describe 는 파티션마다 로그 크기(size, 바이트)를 JSON 으로 준다. du -sb 는 활성 세그먼트의 미리 잡은 인덱스(10MB 짜리 빈 파일 둘)까지 세어 크게 나온다.
# 비교한 세트(분야 전체 Kafka 실습 제목·문제와 new_sets 를 entity-default, quota, producer_byte_rate, --export, from-file, reassign, log-dirs, retention 으로 grep):
#   1209(진짜 운영: 토픽 설정 요청서대로 바꾸기·큰 메시지·붙은 컨슈머 되돌리기·delete-records), 1482(진짜 운영 2: compaction·tombstone·크기 보관·시각으로 되돌리기·안 쓰는 토픽 오프셋),
#   1492(진짜 장애 3: RF 1→2 재배치·몰린 리더·dump-log 로 그룹 위치 되찾기), 1454(진짜 장애: 보관 덮어쓰기 지우기·min.insync), 1204(출력 파일: 브로커 빼기 재배치 계획·log-dirs 로 걸리는 시간),
#   1015·89(출력 파일), 1309(쿼터 개념이 다른 분야), 67(퀴즈).
#   겹치지 않게 고른 각도: 1 재시작 없이 클러스터 기본 보관을 바꾸고 토픽 덮어쓰기와의 우선순위 정리(1209·1454 는 토픽 설정만), 2 잘못 걸린 기본 쿼터를 한 클라이언트로 옮기고 처리량으로 확인(새 각도),
#   3 그룹 위치를 내보내 새 그룹으로 옮기기(1492:3 은 dump-log 기록에서 되찾기), 4 한 브로커에 몰린 RF 1 파티션 나누기와 되돌리기 계획 남기기(1492:4 는 RF 늘리기, 1204 는 출력 파일),
#   5 kafka-log-dirs 로 디스크를 많이 쓰는 토픽·파티션 찾기(1204:5 는 출력 파일로 시간 어림). 객관식은 쿼터에 걸린 클라이언트가 겪는 일, 빈칸은 재배치 쓰로틀.
# 학습자는 root. 채점은 dash. 값은 매번 바뀐다. 기대값은 /var/tmp/.lab_* (위협 모델 안).

B = '--bootstrap-server localhost:9092'
L = '/srv/lab'
WAIT = '브로커는 `localhost:9092` 입니다. 문제를 열 때 진짜 브로커를 새로 띄우고 데이터를 넣느라 터미널이 열리기까지 {s}초쯤 걸리고, 도구는 자바 프로그램이라 한 번에 1~2초 걸립니다.'


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


# 공통: 앞 문제의 콘솔 컨슈머와 두 번째 브로커를 끄고, 브로커를 새로 띄운다(데이터는 kafka-lab-start 가 지운다)
COMMON = r'''set -e
umask 022
cd /
pkill -f '[C]onsoleConsumer' 2>/dev/null || true
pkill -f '[P]roducerPerformance' 2>/dev/null || true
pkill -f 'kafka[.]Kafka /etc/kafka-lab/broker2' 2>/dev/null || true
for i in $(seq 1 40); do pgrep -f 'kafka[.]Kafka /etc/kafka-lab/broker2' >/dev/null || break; sleep 0.25; done
pkill -9 -f 'kafka[.]Kafka /etc/kafka-lab/broker2' 2>/dev/null || true
rm -rf /srv/lab /tmp/*.txt /tmp/*.json /tmp/*.csv /var/tmp/.lab_* /var/lib/kafka2 /etc/kafka-lab/broker2.properties /run/kafka-lab2.pid; mkdir -p /srv/lab
kafka-lab-start LABARGS >/dev/null
B="--bootstrap-server localhost:9092"
'''


def setup(body, args='', files=()):
    script = COMMON.replace('LABARGS', args) + ''.join(put(p, t) + '\n' for p, t in files) + body
    return put('/var/tmp/.s.sh', script) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


# 두 번째 브로커(node.id=2, 9094, 브로커 전용). 1492 와 같은 설정
START2 = r'''#!/bin/sh
# 사용: sh /srv/lab/start-broker2.sh — 브로커 2(localhost:9094)를 띄운다. 이미 떠 있으면 그대로 둔다
alive() { [ -n "$1" ] && kill -0 "$1" 2>/dev/null && [ "$(sed 's/.*) //' "/proc/$1/stat" 2>/dev/null | cut -c1)" != Z ]; }
p=$(cat /run/kafka-lab2.pid 2>/dev/null)
if alive "$p" && grep -q kafka.Kafka "/proc/$p/cmdline" 2>/dev/null; then echo "broker 2 is already running (pid $p)"; exit 0; fi
KAFKA_HEAP_OPTS="-Xms64m -Xmx128m" LOG_DIR=/var/log/kafka-lab-logs2 nohup sh -c 'exec "$0" "$1"' /opt/kafka/bin/kafka-server-start.sh /etc/kafka-lab/broker2.properties > /var/log/kafka-lab2.log 2>&1 &
pid=$!
echo $pid > /run/kafka-lab2.pid
i=0
while [ $i -lt 150 ]; do
    if ! alive $pid; then echo "broker 2 exited while starting:"; grep -m 5 -E 'ERROR|Exception' /var/log/kafka-lab2.log; exit 1; fi
    if grep -q 'Kafka Server started' /var/log/kafka-lab2.log 2>/dev/null && nc -z localhost 9094 2>/dev/null; then echo "broker 2 started"; exit 0; fi
    sleep 0.2; i=$((i+1))
done
echo "broker 2 did not start in 30s"; exit 1
'''
BROKER2 = r'''CID=$(sed -n 's/^cluster.id=//p' /var/lib/kafka/meta.properties)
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
chmod 755 /srv/lab/start-broker2.sh
sh /srv/lab/start-broker2.sh >/dev/null
'''

# 1: 브로커 server.properties 의 보관 시간은 몇 일. 토픽 셋: orders(덮어쓰기 없음), clicks(14일 덮어쓰기, 실수), audit(30일 덮어쓰기, 규정)
S1 = setup(r'''kafka-topics.sh $B --create --topic orders --partitions 2 >/dev/null 2>&1
kafka-topics.sh $B --create --topic clicks --partitions 2 --config retention.ms=1209600000 >/dev/null 2>&1
kafka-topics.sh $B --create --topic audit --partitions 1 --config retention.ms=2592000000 >/dev/null 2>&1
D=$(( 2 + RANDOM % 5 )); echo $(( D * 86400000 )) > /var/tmp/.lab_ret
cat /run/kafka-lab.pid > /var/tmp/.lab_pid
md5sum /etc/kafka-lab/server.properties > /var/tmp/.lab_md5
cat > /srv/lab/ticket.txt <<EOF
[변경 요청] 디스크가 모자라 보관 기간을 줄입니다. 브로커는 재시작하지 않습니다(지금 서비스 중).
1. 이 클러스터의 모든 토픽의 기본 보관 기간을 ${D}일로 바꿔 주세요. 앞으로 새로 만드는 토픽도 따로 정하지 않으면 ${D}일이어야 합니다.
2. audit 는 감사 규정 때문에 토픽에 따로 30일을 걸어 두었습니다. 이 값은 그대로 둡니다.
3. clicks 에 걸린 14일은 예전에 실수로 건 값입니다. 따로 건 값을 없애 기본값을 따르게 해 주세요.
EOF
''', '"log.retention.hours=$(( 150 + RANDOM % 40 ))"')

# 2: 쿼터를 1초 창으로 재는 브로커. 대량 적재 작업 bulk-loader 에만 걸려던 쿼터를 모든 클라이언트 기본값으로 걸어 버렸다
S2 = setup(r'''kafka-topics.sh $B --create --topic bulk --partitions 1 >/dev/null 2>&1
kafka-topics.sh $B --create --topic web-events --partitions 1 >/dev/null 2>&1
R=$(( (220 + RANDOM % 80) * 1024 )); echo $R > /var/tmp/.lab_rate
kafka-configs.sh $B --alter --entity-type clients --entity-default --add-config producer_byte_rate=$R >/dev/null 2>&1
kafka-configs.sh $B --describe --entity-type clients --entity-default 2>/dev/null | grep -q "producer_byte_rate=$R"
cat > /srv/lab/ticket.txt <<EOF
[장애 기록] 어제 대량 적재 작업(client.id 가 bulk-loader 인 프로듀서)이 브로커 대역을 다 써서, 그 작업에만 쓰기 쿼터 초당 $R 바이트를 걸었습니다.
그 뒤로 웹 서비스(client.id 가 web-app)를 포함해 모든 프로듀서가 느려졌습니다. 쿼터를 원래 뜻대로 bulk-loader 에만 걸어 주세요.
EOF
cat > /srv/lab/measure.sh <<'EOF'
#!/bin/sh
# 사용: sh /srv/lab/measure.sh client.id [건수] — 그 client.id 로 1KB 메시지를 건수(기본 1000건, 1MB)만큼 보내 처리량과 쿼터로 기다린 시간(throttle, ms)을 보여 준다
kafka-producer-perf-test.sh --topic bulk --num-records "${2:-1000}" --record-size 1000 --throughput -1 --print-metrics \
  --producer-props bootstrap.servers=localhost:9092 client.id="$1" 2>&1 | grep -E 'records sent|produce-throttle-time-(avg|max)'
EOF
chmod 755 /srv/lab/measure.sh
''', 'quota.window.size.seconds=1 quota.window.num=3')

# 3: 배송 서비스 그룹 shipper 가 orders(3)·returns(2)를 읽다 멈춰 있다. 위치는 파티션마다 중간
S3 = setup(r'''kafka-topics.sh $B --create --topic orders --partitions 3 >/dev/null 2>&1
kafka-topics.sh $B --create --topic returns --partitions 2 >/dev/null 2>&1
seq 1 120 | awk '{printf "o%d:order-%d\n", $1 % 17, $1}' | kafka-console-producer.sh $B --topic orders --property parse.key=true --property key.separator=: >/dev/null 2>&1
seq 1 60 | awk '{printf "r%d:return-%d\n", $1 % 11, $1}' | kafka-console-producer.sh $B --topic returns --property parse.key=true --property key.separator=: >/dev/null 2>&1
kafka-get-offsets.sh $B --topic orders,returns 2>/dev/null | grep -E '^(orders|returns):' > /var/tmp/.lab_leo
[ "$(wc -l < /var/tmp/.lab_leo)" = 5 ]
while IFS=: read t p e; do [ "$e" -ge 4 ]; echo "$t,$p,$(( 1 + RANDOM % (e - 2) ))"; done < /var/tmp/.lab_leo | sort > /var/tmp/.lab_csv
kafka-consumer-groups.sh $B --group shipper --reset-offsets --from-file /var/tmp/.lab_csv --execute >/dev/null 2>&1
kafka-consumer-groups.sh $B --describe --group shipper 2>/dev/null | awk '$1 == "shipper" {print $2 "," $3 "," $4}' | sort > /var/tmp/.lab_truth
[ "$(cat /var/tmp/.lab_truth)" = "$(cat /var/tmp/.lab_csv)" ]
rm -f /var/tmp/.lab_csv /var/tmp/.lab_leo
cat > /srv/lab/ticket.txt <<'EOF'
[배포 요청] 배송 서비스 새 버전은 컨슈머 그룹 이름을 shipper-v2 로 씁니다. 옛 버전(shipper)은 지금 멈춰 있습니다.
1. 새 버전이 옛 버전이 멈춘 바로 그 자리부터 읽게, shipper-v2 의 위치를 shipper 와 파티션마다 똑같이 맞춰 주세요(orders·returns 모두).
2. 배포가 잘못되면 되돌릴 수 있게, shipper 의 지금 위치를 /srv/lab/shipper-backup.csv 로 남겨 주세요.
   kafka-consumer-groups.sh --from-file 에 그대로 넣을 수 있는 꼴(줄마다 토픽,파티션,위치)이어야 합니다.
shipper 의 위치는 바꾸지 않습니다.
EOF
''')

# 4: 브로커 두 대. 로그 토픽 logs 의 파티션 4개(RF 1)가 모두 브로커 1 에 있다. metrics 도 브로커 1 에 있다
S4 = setup(BROKER2 + r'''kafka-topics.sh $B --create --topic logs --replica-assignment 1,1,1,1 >/dev/null 2>&1
kafka-topics.sh $B --create --topic metrics --replica-assignment 1,1 >/dev/null 2>&1
S=$(( 100 + RANDOM % 900 ))
seq 1 400 | awk -v s=$S '{printf "h%d:log-%d-%d\n", $1 % 23, s, $1}' > /var/tmp/.lab_logs
kafka-console-producer.sh $B --topic logs --property parse.key=true --property key.separator=: < /var/tmp/.lab_logs >/dev/null 2>&1
cut -d: -f2 /var/tmp/.lab_logs | sort > /var/tmp/.lab_vals; rm -f /var/tmp/.lab_logs
seq 1 30 | kafka-console-producer.sh $B --topic metrics >/dev/null 2>&1
# 채점의 콘솔 컨슈머가 그룹 참여(__consumer_offsets 만들기)에 시간을 쓰지 않게 미리 한 번 읽어 둔다
kafka-console-consumer.sh $B --topic metrics --from-beginning --max-messages 1 --timeout-ms 20000 >/dev/null 2>&1
kafka-topics.sh $B --list 2>/dev/null | grep -qx __consumer_offsets
[ "$(kafka-get-offsets.sh $B --topic logs 2>/dev/null | awk -F: '{s += $3} END {print s + 0}')" = 400 ]
cat > /srv/lab/ticket.txt <<'EOF'
[작업 요청] 브로커 1 의 디스크가 차서 브로커 2(localhost:9094)를 새로 붙였습니다. 브로커 2 에는 아직 아무 파티션도 없습니다.
1. 토픽 logs 의 파티션 4개 중 2개를 브로커 2 로 옮겨, 두 브로커가 logs 파티션을 2개씩 갖게 해 주세요. 복제본 수(1)는 그대로 둡니다.
2. 작업이 잘못되면 되돌릴 수 있게, 옮기기 전 배치를 /tmp/rollback.json 에 남겨 주세요(kafka-reassign-partitions.sh 에 --reassignment-json-file 로 바로 넣을 수 있는 JSON).
3. metrics 토픽은 옮기지 않습니다. 로그는 하나도 잃으면 안 됩니다.
EOF
''', files=[('/srv/lab/start-broker2.sh', START2)])

# 5: 디스크 경보. 토픽 셋의 크기가 다르다. media 는 파티션 하나에 큰 메시지, clicks 는 파티션 6개에 나뉜 작은 메시지
S5 = setup(r'''kafka-topics.sh $B --create --topic media --partitions 1 >/dev/null 2>&1
kafka-topics.sh $B --create --topic clicks --partitions 6 >/dev/null 2>&1
kafka-topics.sh $B --create --topic audit --partitions 2 >/dev/null 2>&1
P=$(head -c 3000 /dev/zero | tr '\0' 'x')
seq 1 $(( 300 + RANDOM % 100 )) | awk -v p=$P '{printf "m%d:%s-%d\n", $1, substr(p, 1, 1500 + ($1 * 7) % 400), $1}' | kafka-console-producer.sh $B --topic media --property parse.key=true --property key.separator=: >/dev/null 2>&1
seq 1 $(( 2400 + RANDOM % 600 )) | awk -v p=$P '{printf "u%d:%s-%d\n", $1 % 97, substr(p, 1, 300 + ($1 * 13) % 200), $1}' | kafka-console-producer.sh $B --topic clicks --property parse.key=true --property key.separator=: >/dev/null 2>&1
seq 1 $(( 200 + RANDOM % 100 )) | awk -v p=$P '{printf "a%d:%s-%d\n", $1 % 5, substr(p, 1, 200), $1}' | kafka-console-producer.sh $B --topic audit --property parse.key=true --property key.separator=: >/dev/null 2>&1
kafka-log-dirs.sh $B --describe 2>/dev/null | grep '^{' > /var/tmp/.lab_ld
python3 - <<'PY'
import json, collections
d = json.load(open('/var/tmp/.lab_ld'))
tot, part = collections.Counter(), {}
for br in d['brokers']:
    for ld in br['logDirs']:
        for p in ld['partitions']:
            if p['partition'].startswith('__'):
                continue
            tot[p['partition'].rsplit('-', 1)[0]] += p['size']; part[p['partition']] = p['size']
t = max(tot, key=tot.get); q = max(part, key=part.get)
assert t == 'clicks' and q == 'media-0', (tot, part)
open('/var/tmp/.lab_top', 'w').write(f'{t} {tot[t]}\n'); open('/var/tmp/.lab_part', 'w').write(q + '\n')
PY
rm -f /var/tmp/.lab_ld
cat > /srv/lab/ticket.txt <<'EOF'
[디스크 경보] 브로커 데이터 폴더(/var/lib/kafka)가 빠르게 차고 있습니다. 어디부터 손볼지 정하려고 합니다.
1. 디스크를 가장 많이 쓰는 토픽(파티션을 모두 더한 로그 크기)의 이름과 그 크기(바이트)를 한 줄에 빈칸으로 나눠 /tmp/top.txt 에 적어 주세요. 예) orders 123456
2. 가장 큰 파티션 하나의 이름(토픽-번호, 예: orders-0)을 /tmp/part.txt 에 적어 주세요.
EOF
''')

b = SetBuilder(1502, '진짜 Kafka 운영 손연습 3: 재시작 없이 바꾸는 클러스터 기본값, 잘못 걸린 쿼터 옮기기, 그룹 위치를 새 그룹으로 옮기기, 한 브로커에 몰린 파티션 나누기, 디스크를 많이 쓰는 토픽 찾기',
               '실습마다 진짜 Kafka 3.9 브로커를 띄웁니다. 브로커를 재시작하지 않고 클러스터 기본 보관 기간을 바꾸고, 모든 클라이언트에 잘못 걸린 쓰기 쿼터를 한 작업으로 옮겨 처리량으로 확인하고, '
               '그룹 위치를 파일로 내보내 새 그룹에 넣고, 한 브로커에 몰린 파티션을 새 브로커로 나누며 되돌리기 계획을 남기고, 로그 크기로 디스크를 많이 쓰는 토픽을 찾습니다. '
               '일부 문제는 같은 컨테이너에 브로커를 두 대 띄웁니다. 문제를 열 때 터미널이 열리기까지 15~40초 걸립니다.',
               'linux-kafka', '메시지 큐', 148, 131, '🛠️',
               [{"title": "Apache Kafka: Updating broker configs (cluster-wide default)", "url": "https://kafka.apache.org/documentation/#dynamicbrokerconfigs"},
                {"title": "Apache Kafka: Quotas", "url": "https://kafka.apache.org/documentation/#design_quotas"},
                {"title": "Apache Kafka: Setting quotas", "url": "https://kafka.apache.org/documentation/#quotas"},
                {"title": "Apache Kafka: Managing consumer groups", "url": "https://kafka.apache.org/documentation/#basic_ops_consumer_group"},
                {"title": "Apache Kafka: Expanding your cluster (reassign partitions)", "url": "https://kafka.apache.org/documentation/#basic_ops_cluster_expansion"}], 1502)
b.use_case = '실제 Kafka 를 재시작하지 않고 기본 설정·쿼터를 바꾸고, 그룹 위치를 새 버전에 옮기고, 새 브로커로 파티션을 나누고, 디스크를 많이 쓰는 토픽을 찾을 수 있어요.'

# 1
b.nt('재시작 없이 클러스터 기본 보관 기간 바꾸기',
     f'`{L}/ticket.txt` 의 변경 요청을 처리하세요. 브로커는 재시작하지 않고, `/etc/kafka-lab/server.properties` 도 고치지 않습니다(파일을 고쳐도 재시작해야 읽습니다).\n\n'
     '- 설정은 재시작 없이 `kafka-configs.sh` 로 바꿀 수 있는 것이 많습니다. 대상(`--entity-type`)은 토픽(`topics`)이나 브로커(`brokers`)이고, '
     '대상 하나는 `--entity-name 이름`, 클러스터 전체 기본값은 `--entity-default` 로 고릅니다. 바꾸기는 `--alter --add-config 이름=값`, 따로 건 값 없애기는 `--alter --delete-config 이름` 입니다.\n'
     '- 토픽 하나에 지금 적용되는 값과 그 출처: `kafka-configs.sh --bootstrap-server localhost:9092 --entity-type topics --entity-name 토픽 --describe --all` 의 `retention.ms` 줄. '
     'synonyms 는 앞에 있는 출처가 이깁니다.\n\n'
     '채점은 토픽을 하나 새로 만들어 보관 기간이 어떻게 잡히는지도 봅니다. ' + WAIT.format(s=15),
     '토픽마다 하나씩 걸면 지금 토픽은 맞아도 새 토픽은 옛 기본값을 받습니다. 브로커 쪽 보관 설정 이름은 토픽 쪽 이름 앞에 `log.` 이 붙은 꼴입니다. 토픽에 따로 건 값은 브로커 기본값보다 앞섭니다.',
     f"cat {L}/ticket.txt\n"
     f"kafka-configs.sh {B} --entity-type topics --entity-name clicks --describe --all | grep ' retention.ms'\n"
     f"D=$(grep -o '[0-9]*일로' {L}/ticket.txt | tr -dc 0-9)\n"
     f"kafka-configs.sh {B} --entity-type brokers --entity-default --alter --add-config log.retention.ms=$(( D * 86400000 ))\n"
     f"kafka-configs.sh {B} --entity-type topics --entity-name clicks --alter --delete-config retention.ms\n"
     f"kafka-configs.sh {B} --entity-type topics --describe --all | grep -E '^All|  retention.ms='\n\n"
     "# --entity-default 로 건 브로커 설정(DYNAMIC_DEFAULT_BROKER_CONFIG)은 재시작 없이 모든 브로커에 바로 적용되고 server.properties 값보다 앞선다.\n"
     "# 토픽에 따로 건 값(DYNAMIC_TOPIC_CONFIG)은 그보다도 앞서므로 audit 의 30일은 그대로이고, clicks 는 따로 건 값을 지워야 새 기본값을 따른다",
     S1,
     [chk('브로커를 재시작하지 않았고 클러스터 기본값이 바뀌어 새로 만든 토픽이 요청한 보관 기간을 받는다',
          'p=$(cat /var/tmp/.lab_pid) && [ "$(cat /run/kafka-lab.pid 2>/dev/null)" = "$p" ] && grep -q kafka.Kafka /proc/$p/cmdline 2>/dev/null && md5sum -c --status /var/tmp/.lab_md5 && '
          f'kafka-configs.sh {B} --entity-type brokers --entity-default --describe 2>/dev/null | grep -q "log.retention.ms=$(cat /var/tmp/.lab_ret) " && '
          f't=chk-$(date +%s%N) && kafka-topics.sh {B} --create --topic $t --partitions 1 >/dev/null 2>&1 && '
          f'v=$(kafka-configs.sh {B} --entity-type topics --entity-name $t --describe --all 2>/dev/null | sed -n "s/^  retention.ms=\\([0-9]*\\) .*/\\1/p"); '
          f'kafka-topics.sh {B} --delete --topic $t >/dev/null 2>&1; [ -n "$v" ] && [ "$v" = "$(cat /var/tmp/.lab_ret)" ]'),
      chk('orders·clicks 는 새 기본값을 따르고 audit 은 30일 그대로다',
          f'kafka-configs.sh {B} --entity-type topics --describe --all 2>/dev/null | '
          'awk \'/^All configs for topic/ {t = $5} /^  retention.ms=/ {split($1, a, "="); print t, a[2], ($0 ~ /synonyms=\\{DYNAMIC_TOPIC_CONFIG/ ? "topic" : "-")}\' | grep -E "^(orders|clicks|audit) " | sort > /var/tmp/.lab_r; '
          'r=1; R=$(cat /var/tmp/.lab_ret); [ "$(cat /var/tmp/.lab_r)" = "$(printf "audit 2592000000 topic\\nclicks %s -\\norders %s -" $R $R)" ] && r=0; rm -f /var/tmp/.lab_r; exit $r')])

# 2
b.nt('모든 클라이언트에 잘못 걸린 쓰기 쿼터 옮기기',
     f'`{L}/ticket.txt` 의 장애를 처리하세요. 쓰기 쿼터(`producer_byte_rate`, 초당 바이트)는 브로커가 클라이언트마다 쓰는 양을 재어, 넘으면 응답을 늦춰 속도를 맞추게 하는 장치입니다.\n\n'
     '- 쿼터 보기: `kafka-configs.sh --bootstrap-server localhost:9092 --describe --entity-type clients` (`--entity-name 클라이언트` 하나, 모든 클라이언트 기본값은 `--entity-default`)\n'
     '- 걸기·없애기는 토픽 설정과 같이 `--alter --add-config 이름=값`, `--alter --delete-config 이름` 입니다. 쿼터는 브로커를 재시작하지 않아도 바로 적용됩니다.\n'
     f'- 재 보기: `sh {L}/measure.sh 클라이언트이름` 은 그 client.id 로 1MB 를 보내 처리량(MB/sec)과 쿼터 때문에 기다린 시간(`produce-throttle-time-max`, ms)을 보여 줍니다.\n\n'
     '쿼터 값은 장애 기록에 적힌 숫자 그대로 씁니다. 이 실습 브로커는 쿼터를 1초 단위로 재도록 맞춰 두어 1MB 만 보내도 차이가 보입니다. 채점은 두 클라이언트로 실제로 보내 봅니다. ' + WAIT.format(s=15),
     '먼저 쿼터가 어느 대상(특정 client.id 인지, 모든 클라이언트 기본값인지)에 걸려 있는지 보세요. 기본값에 걸린 쿼터는 따로 쿼터가 없는 모든 클라이언트에 적용됩니다.',
     f"cat {L}/ticket.txt; kafka-configs.sh {B} --describe --entity-type clients --entity-default\n"
     f"sh {L}/measure.sh web-app\n"
     f"R=$(grep -o '초당 [0-9]*' {L}/ticket.txt | tr -dc 0-9)\n"
     f"kafka-configs.sh {B} --alter --entity-type clients --entity-name bulk-loader --add-config producer_byte_rate=$R\n"
     f"kafka-configs.sh {B} --alter --entity-type clients --entity-default --delete-config producer_byte_rate\n"
     f"kafka-configs.sh {B} --describe --entity-type clients; sh {L}/measure.sh web-app; sh {L}/measure.sh bulk-loader\n\n"
     "# --entity-default 에 건 쿼터는 따로 쿼터가 없는 모든 client.id 에 적용된다. 한 작업에만 걸려면 --entity-name 으로 그 client.id 를 고른다.\n"
     "# 쿼터를 넘은 클라이언트는 오류를 받지 않고 응답이 늦어진다(throttle). 그래서 증상이 '실패' 가 아니라 '느려짐' 으로 보인다",
     S2,
     [chk('쿼터가 bulk-loader 에만 장애 기록의 값으로 걸려 있다',
          f'[ "$(kafka-configs.sh {B} --describe --entity-type clients 2>/dev/null | grep producer_byte_rate | sed "s/[.]0$//")" = "Quota configs for client-id \'bulk-loader\' are producer_byte_rate=$(cat /var/tmp/.lab_rate)" ]'),
      chk('web-app 은 기다리지 않고 보낸다',
          f'sh {L}/measure.sh web-app > /var/tmp/.lab_m 2>&1; r=1; grep -q "1000 records sent" /var/tmp/.lab_m && grep "produce-throttle-time-max" /var/tmp/.lab_m | awk \'{{exit !($NF + 0 == 0)}}\' && r=0; rm -f /var/tmp/.lab_m; exit $r'),
      chk('bulk-loader 는 쿼터에 걸려 늦춰진다',
          f'sh {L}/measure.sh bulk-loader > /var/tmp/.lab_m 2>&1; r=1; grep -q "1000 records sent" /var/tmp/.lab_m && grep "produce-throttle-time-max" /var/tmp/.lab_m | awk \'{{exit !($NF + 0 > 0)}}\' && r=0; rm -f /var/tmp/.lab_m; exit $r')])

# 3
b.nt('그룹 위치를 내보내 새 그룹으로 옮기기',
     f'`{L}/ticket.txt` 의 배포 요청을 처리하세요. 컨슈머 그룹의 위치는 그룹 이름마다 따로 있어서, 그룹 이름을 바꾼 새 버전은 그대로 두면 처음이나 끝에서 시작합니다.\n\n'
     '- 그룹 위치 보기: `kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group 그룹`\n'
     '- 위치 옮기기: `kafka-consumer-groups.sh … --group 그룹 --reset-offsets 대상 위치 --dry-run` 으로 미리 보고 `--execute` 로 실행합니다. 대상은 `--topic 토픽` 이나 `--all-topics`, '
     '위치는 `--to-earliest`·`--to-offset N`·지금 위치 그대로(`--to-current`) 등이고, 파티션마다 다른 위치는 `--from-file 파일.csv`(줄마다 `토픽,파티션,위치`)로 줍니다.\n'
     '- 미리 보기 결과를 사람이 읽는 표 대신 `--from-file` 에 넣을 수 있는 CSV 로 찍는 옵션도 있습니다(`--help` 에서 찾아 보세요).\n\n'
     '파티션은 다섯 개(orders 3, returns 2)입니다. ' + WAIT.format(s=15),
     '`--to-current` 로 미리 보기만 하면 지금 위치가 그대로 나옵니다. 이것을 CSV 로 찍어 파일로 남기면 백업이 되고, 같은 파일을 새 그룹의 `--from-file` 로 넣을 수 있습니다.',
     f"cat {L}/ticket.txt; kafka-consumer-groups.sh {B} --describe --group shipper\n"
     f"kafka-consumer-groups.sh {B} --group shipper --reset-offsets --all-topics --to-current --dry-run --export > {L}/shipper-backup.csv; cat {L}/shipper-backup.csv\n"
     f"kafka-consumer-groups.sh {B} --group shipper-v2 --reset-offsets --from-file {L}/shipper-backup.csv --execute\n"
     f"kafka-consumer-groups.sh {B} --describe --group shipper-v2\n\n"
     "# --export 를 붙이면 리셋 계획을 '토픽,파티션,위치' CSV 로 찍는다. --to-current --dry-run 과 함께 쓰면 지금 위치를 그대로 백업한다.\n"
     "# 그 파일은 --from-file 로 다른 그룹(새 이름)에도 넣을 수 있다. 그룹 이름이 바뀌면 위치가 따라오지 않으므로 배포 전에 옮겨 둔다",
     S3,
     [chk('shipper-v2 의 위치가 파티션마다 shipper 와 같다',
          f'[ -s /var/tmp/.lab_truth ] && [ "$(kafka-consumer-groups.sh {B} --describe --group shipper-v2 2>/dev/null | awk \'$1 == "shipper-v2" {{print $2 "," $3 "," $4}}\' | sort)" = "$(cat /var/tmp/.lab_truth)" ]'),
      chk('shipper 의 위치는 그대로다',
          f'[ "$(kafka-consumer-groups.sh {B} --describe --group shipper 2>/dev/null | awk \'$1 == "shipper" {{print $2 "," $3 "," $4}}\' | sort)" = "$(cat /var/tmp/.lab_truth)" ]'),
      chk('백업 파일이 --from-file 에 넣을 수 있는 지금 위치다',
          f'[ -f {L}/shipper-backup.csv ] && [ "$(tr -d " \\r\\t" < {L}/shipper-backup.csv | grep . | sort)" = "$(cat /var/tmp/.lab_truth)" ]')])

# 4
b.nt('한 브로커에 몰린 파티션을 새 브로커로 나누기',
     f'`{L}/ticket.txt` 의 작업을 처리하세요. 이 클러스터는 브로커 두 대(1: `localhost:9092`, 2: `localhost:9094`)입니다.\n\n'
     '- 파티션 배치 보기: `kafka-topics.sh --bootstrap-server localhost:9092 --describe --topic 토픽` 의 `Replicas` 칸\n'
     '- 배치 바꾸기: 바꿀 배치를 JSON 파일(`{"version":1,"partitions":[{"topic":"logs","partition":0,"replicas":[2]}, …]}`)로 적고 '
     '`kafka-reassign-partitions.sh --bootstrap-server localhost:9092 --reassignment-json-file 파일 --execute` 로 시작합니다. '
     '같은 명령에 `--execute` 대신 `--verify` 를 주면 끝났는지 봅니다. `--execute` 는 시작하면서 지금 배치를 화면에 먼저 보여 줍니다.\n'
     '- 무엇을 옮길지 도구가 제안하게 하는 `--generate` 도 있지만, 여기서는 직접 적는 편이 쉽습니다.\n\n'
     '채점은 옮기기가 끝났는지(진행 중인 재배치가 없는지)도 봅니다. ' + WAIT.format(s=35),
     '되돌리기 계획은 옮기기 전 배치입니다. 직접 적어도 되지만, 실행할 때 도구가 찍어 주는 "Current partition replica assignment" 아래 JSON 이 바로 그것입니다.',
     f"cat {L}/ticket.txt; kafka-topics.sh {B} --describe --topic logs\n"
     "echo '{\"version\":1,\"partitions\":[{\"topic\":\"logs\",\"partition\":1,\"replicas\":[2]},{\"topic\":\"logs\",\"partition\":3,\"replicas\":[2]}]}' > /tmp/move.json\n"
     f"kafka-reassign-partitions.sh {B} --reassignment-json-file /tmp/move.json --execute | tee /tmp/execute.out\n"
     "grep -A2 'Current partition replica assignment' /tmp/execute.out | grep '^{' > /tmp/rollback.json; cat /tmp/rollback.json\n"
     f"for i in $(seq 1 20); do kafka-reassign-partitions.sh {B} --reassignment-json-file /tmp/move.json --verify | grep -q 'is still in progress' || break; sleep 1; done\n"
     f"kafka-topics.sh {B} --describe --topic logs\n\n"
     "# 새 브로커를 붙여도 기존 파티션은 저절로 옮겨지지 않는다. 재배치로 옮겨야 그 브로커가 디스크·요청을 나눠 맡는다.\n"
     "# --execute 가 찍는 지금 배치를 파일로 남겨 두면, 문제가 생겼을 때 그 파일로 다시 --execute 해 되돌릴 수 있다",
     S4,
     [chk('logs 의 파티션이 두 브로커에 2개씩 있고 옮기기가 끝났다',
          f'rm -f /var/tmp/.lab_d; kafka-topics.sh {B} --describe --topic logs,metrics 2>/dev/null > /var/tmp/.lab_d.tmp && '
          'awk \'$1 == "Topic:" && $2 == "logs" && $3 == "Partition:" {n++; c[$8]++; if ($6 != $8 || $10 != $8) bad = 1} END {exit bad || n != 4 || c["1"] != 2 || c["2"] != 2}\' /var/tmp/.lab_d.tmp && '
          f'kafka-reassign-partitions.sh {B} --list 2>/dev/null | grep -q "No partition reassignments found" && mv /var/tmp/.lab_d.tmp /var/tmp/.lab_d'),
      chk('로그를 하나도 잃지 않았고 metrics 는 브로커 1 에 그대로다',
          '[ -s /var/tmp/.lab_d ] && awk \'$1 == "Topic:" && $2 == "metrics" && $3 == "Partition:" {n++; if ($8 != "1") bad = 1} END {exit bad || n != 2}\' /var/tmp/.lab_d && '
          f'kafka-console-consumer.sh {B} --topic logs --from-beginning --max-messages 400 --timeout-ms 4000 2>/dev/null | sort > /var/tmp/.lab_got; '
          'r=1; [ "$(cat /var/tmp/.lab_got)" = "$(cat /var/tmp/.lab_vals)" ] && r=0; rm -f /var/tmp/.lab_got; exit $r'),
      chk('/tmp/rollback.json 이 옮긴 파티션의 옮기기 전 배치다',
          '[ -f /tmp/rollback.json ] && [ -s /var/tmp/.lab_d ] && awk \'$1 == "Topic:" && $2 == "logs" && $3 == "Partition:" && $8 == "2" {print $4}\' /var/tmp/.lab_d | sort > /var/tmp/.lab_moved && '
          'python3 -c \'import json, sys\n'
          'd = json.load(open("/tmp/rollback.json"))\n'
          'm = {(p["topic"], p["partition"]): p["replicas"] for p in d["partitions"]}\n'
          'moved = [int(x) for x in open("/var/tmp/.lab_moved").read().split()]\n'
          'ok = d.get("version") == 1 and len(moved) == 2 and all(k[0] == "logs" and v == [1] for k, v in m.items()) and all(("logs", p) in m for p in moved)\n'
          'sys.exit(0 if ok else 1)\'')])

# 5
b.nt('디스크를 가장 많이 쓰는 토픽과 파티션 찾기',
     f'`{L}/ticket.txt` 의 디스크 경보를 처리하세요. 토픽은 `media`·`clicks`·`audit` 셋이고, 내부 토픽(`__` 로 시작)은 빼고 셉니다.\n\n'
     '- 브로커가 아는 로그 크기: `kafka-log-dirs.sh --bootstrap-server localhost:9092 --describe` 는 브로커·데이터 폴더·파티션마다 `size`(바이트)를 JSON 한 줄로 줍니다. '
     '`--topic-list 토픽1,토픽2` 로 좁힐 수 있습니다. jq 는 없으니 `python3 -c` 나 `tr`·`awk` 로 나눠 보세요.\n'
     '- 데이터 폴더를 `du` 로 재면 로그 말고도 인덱스 파일(활성 세그먼트는 미리 크게 잡아 둠)까지 섞여 숫자가 다릅니다. 크기는 `kafka-log-dirs.sh` 의 값으로 적습니다.\n\n'
     '데이터는 바꾸지 않습니다. ' + WAIT.format(s=20),
     '파티션이 많은 토픽은 파티션 하나하나는 작아도 합이 클 수 있습니다. 토픽 크기는 `토픽-번호` 에서 마지막 `-번호` 를 떼어 같은 토픽끼리 더합니다.',
     f"cat {L}/ticket.txt; du -sb /var/lib/kafka/*-[0-9]*\n"
     f"kafka-log-dirs.sh {B} --describe | grep '^{{' > /tmp/ld.json\n"
     "python3 -c 'import json, collections\n"
     "d = json.load(open(\"/tmp/ld.json\")); t = collections.Counter(); part = {}\n"
     "for b in d[\"brokers\"]:\n"
     "    for l in b[\"logDirs\"]:\n"
     "        for p in l[\"partitions\"]:\n"
     "            if not p[\"partition\"].startswith(\"__\"): t[p[\"partition\"].rsplit(\"-\", 1)[0]] += p[\"size\"]; part[p[\"partition\"]] = p[\"size\"]\n"
     "print(t.most_common()); top = t.most_common(1)[0]; open(\"/tmp/top.txt\", \"w\").write(f\"{top[0]} {top[1]}\\n\"); open(\"/tmp/part.txt\", \"w\").write(max(part, key=part.get) + \"\\n\")'\n"
     "cat /tmp/top.txt /tmp/part.txt\n\n"
     "# kafka-log-dirs 의 size 는 파티션 로그(세그먼트) 크기다. du -sb 는 활성 세그먼트의 미리 잡은 .index·.timeindex(각 10MB, 대부분 빈 곳)까지 세어 파티션 수가 많을수록 부풀린다.\n"
     "# 가장 큰 파티션과 가장 큰 토픽은 다를 수 있다. 파티션이 많은 토픽은 하나하나 작아도 합이 크다",
     S5,
     [chk('/tmp/top.txt 가 가장 큰 토픽과 그 로그 크기다',
          '[ -s /var/tmp/.lab_top ] && [ -f /tmp/top.txt ] && [ "$(grep . /tmp/top.txt | tr -s " \\t" "  " | sed "s/^ //; s/ $//")" = "$(cat /var/tmp/.lab_top)" ]'),
      chk('/tmp/part.txt 가 가장 큰 파티션이다', '[ -s /var/tmp/.lab_part ] && [ -f /tmp/part.txt ] && [ "$(tr -d "[:space:]" < /tmp/part.txt)" = "$(cat /var/tmp/.lab_part)" ]')])

b.choice('쓰기 쿼터를 넘은 프로듀서가 겪는 일',
         '`client.id=bulk-loader` 에 쓰기 쿼터 `producer_byte_rate=1048576`(초당 1MB)을 걸었습니다. 이 프로듀서가 초당 5MB 씩 보내려고 하면 어떻게 될까요?',
         '쿼터는 쓰기를 막는 장치가 아니라 속도를 맞추는 장치입니다. 브로커가 응답에 무엇을 실어 보내는지 생각해 보세요.',
         ['브로커는 받되 응답을 늦추고 그 시간을 알려, 프로듀서가 기다리며 초당 1MB 근처로 맞춰진다',
          '브로커가 1MB 를 넘는 요청을 QuotaViolationException 으로 거부해 프로듀서가 재시도를 반복한다',
          '브로커가 1MB 를 넘는 메시지를 받은 뒤 버리고, 프로듀서는 성공 응답만 받아 메시지를 잃는다',
          '쿼터를 넘으면 브로커가 그 client.id 의 연결을 끊고 쿼터 창이 지날 때까지 다시 받지 않는다'], 0,
         'Kafka 쿼터는 넘은 만큼 응답을 늦추고 응답에 기다릴 시간(throttle_time_ms)을 실어 보냅니다. 클라이언트도 그 시간 동안 같은 브로커에 보내지 않아 평균 속도가 쿼터 근처로 맞춰집니다. '
         '그래서 오류·유실·연결 끊김이 아니라 "느려짐" 으로 나타나고, 실습에서처럼 `produce-throttle-time-max` 같은 지표로 확인합니다.')

b.fill('재배치가 운영 트래픽을 잡아먹지 않게 하기',
       '큰 파티션을 다른 브로커로 옮기려 합니다. 복제 때문에 운영 트래픽이 느려지지 않게, 재배치 복제 속도를 초당 약 10MB 로 묶어서 시작하려고 합니다. 빈칸을 고르세요.',
       '재배치를 시작하는 명령에 복제 속도 상한(바이트/초)을 함께 주는 옵션입니다. 끝난 뒤 `--verify` 가 이 상한을 지워 줍니다.',
       'kafka-reassign-partitions.sh --bootstrap-server localhost:9092 --reassignment-json-file move.json --execute {0} 10000000',
       ['--throttle', '--replica-rate', '--max-bytes', '--quota'], [0],
       '`--throttle 바이트/초` 는 재배치 복제에 쓰는 속도 상한을 브로커·토픽 설정(`leader/follower.replication.throttled.*`)으로 걸어 둡니다. '
       '재배치가 끝난 뒤 `--verify` 를 돌려야 이 상한이 지워집니다(안 지우면 이후 정상 복제도 느려질 수 있음). `--replica-rate`·`--max-bytes`·`--quota` 는 이 도구에 없는 옵션입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /srv/lab/ticket.txt
kafka-configs.sh --bootstrap-server localhost:9092 --entity-type topics --entity-name clicks --describe --all | grep ' retention.ms'

# 클러스터 기본값: 2일 × 86400초 × 1000 = 172800000 밀리초
kafka-configs.sh --bootstrap-server localhost:9092 --entity-type brokers --entity-default --alter --add-config log.retention.ms=172800000

# clicks 에 따로 건 값을 지우면 새 기본값을 따른다
kafka-configs.sh --bootstrap-server localhost:9092 --entity-type topics --entity-name clicks --alter --delete-config retention.ms
kafka-configs.sh --bootstrap-server localhost:9092 --entity-type topics --describe --all | grep -E '^All|  retention.ms='

# --entity-default 로 건 브로커 설정(DYNAMIC_DEFAULT_BROKER_CONFIG)은 재시작 없이 모든 브로커에 바로 적용되고 server.properties 값보다 앞선다.
# 토픽에 따로 건 값(DYNAMIC_TOPIC_CONFIG)은 그보다도 앞서므로 audit 의 30일은 그대로이고, clicks 는 따로 건 값을 지워야 새 기본값을 따른다''',
    2: EX + '''# 쿼터가 모든 클라이언트 기본값(default)으로 걸려 있어 web-app 까지 느리다
cat /srv/lab/ticket.txt; kafka-configs.sh --bootstrap-server localhost:9092 --describe --entity-type clients --entity-default
sh /srv/lab/measure.sh web-app

# bulk-loader 에만 걸고, 기본값에 걸린 것은 지운다
kafka-configs.sh --bootstrap-server localhost:9092 --alter --entity-type clients --entity-name bulk-loader --add-config producer_byte_rate=229376
kafka-configs.sh --bootstrap-server localhost:9092 --alter --entity-type clients --entity-default --delete-config producer_byte_rate

kafka-configs.sh --bootstrap-server localhost:9092 --describe --entity-type clients; sh /srv/lab/measure.sh web-app; sh /srv/lab/measure.sh bulk-loader

# --entity-default 에 건 쿼터는 따로 쿼터가 없는 모든 client.id 에 적용된다. 한 작업에만 걸려면 --entity-name 으로 그 client.id 를 고른다.
# 쿼터를 넘은 클라이언트는 오류를 받지 않고 응답이 늦어진다(throttle). 그래서 증상이 '실패' 가 아니라 '느려짐' 으로 보인다''',
    4: '''cat /srv/lab/ticket.txt; kafka-topics.sh --bootstrap-server localhost:9092 --describe --topic logs

# 파티션 1과 3을 브로커 2 로 옮기는 배치를 적는다
cat > /tmp/move.json <<'EOF'
{"version":1,"partitions":[
  {"topic":"logs","partition":1,"replicas":[2]},
  {"topic":"logs","partition":3,"replicas":[2]}
]}
EOF

# 시작하면서 찍는 지금 배치(첫 JSON 줄)를 되돌리기용으로 남긴다
kafka-reassign-partitions.sh --bootstrap-server localhost:9092 --reassignment-json-file /tmp/move.json --execute | tee /tmp/execute.out
grep -m1 '^{' /tmp/execute.out > /tmp/rollback.json; cat /tmp/rollback.json

# 모두 complete 가 될 때까지 다시 돌려 본다
sleep 5; kafka-reassign-partitions.sh --bootstrap-server localhost:9092 --reassignment-json-file /tmp/move.json --verify
kafka-topics.sh --bootstrap-server localhost:9092 --describe --topic logs

# 새 브로커를 붙여도 기존 파티션은 저절로 옮겨지지 않는다. 재배치로 옮겨야 그 브로커가 디스크·요청을 나눠 맡는다.
# --execute 가 찍는 지금 배치를 파일로 남겨 두면, 문제가 생겼을 때 그 파일로 다시 --execute 해 되돌릴 수 있다''',
    5: EX + '''cat /srv/lab/ticket.txt

# 출력이 JSON 한 줄이라 { 마다 줄을 바꾸고 크기가 든 줄만 본다
kafka-log-dirs.sh --bootstrap-server localhost:9092 --describe --topic-list media,clicks,audit | tr '{' '\\n' | grep '"size"'

# 토픽마다 size 를 더해 견준다
echo media 592591
echo clicks $((145561 + 245318 + 100011 + 255837 + 111102 + 222903))
echo audit $((19872 + 29738))
echo 'clicks 1080732' > /tmp/top.txt

# size 가 가장 큰 파티션 하나
echo 'media-0' > /tmp/part.txt

# kafka-log-dirs 의 size 는 파티션 로그(세그먼트) 크기다. du -sb 는 활성 세그먼트의 미리 잡은 .index·.timeindex(각 10MB, 대부분 빈 곳)까지 세어 파티션 수가 많을수록 부풀린다.
# 가장 큰 파티션과 가장 큰 토픽은 다를 수 있다. 파티션이 많은 토픽은 하나하나 작아도 합이 크다'''
})

if __name__ == '__main__':
    preview(b)
