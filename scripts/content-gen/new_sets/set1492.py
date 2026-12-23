import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1492: 메시지 큐 단원 151(장애 대응) 실습 — 진짜 Kafka 장애 손연습 3. 단원 151, 세트 1455 뒤에 둔다.
# 근거: 2026-12-18 조정자 지시(단원 151 실습 비율 39%, 1454·1455 와 다른 진짜 Kafka 장애 3). linux-kafka 샌드박스(Apache Kafka 3.9.1 KRaft, docs/specs/spec_kafka_sandbox.md).
# 이 이미지에서 확인한 것(3.9.1, 2026-12-18):
#   - log.dirs 를 빈 폴더로 바꾸면 KRaft 브로커는 "No readable meta.properties files found." 로 바로 죽는다. 옛 폴더로 되돌리거나 옛 폴더 내용을 새 폴더로 복사(cp -a)하면 데이터째 뜬다.
#     kafka-storage.sh format 으로 새 폴더를 만들면 뜨기는 하지만 클러스터 ID 가 달라지거나 토픽이 비어 데이터를 잃는다.
#   - 그룹 커밋 기록은 __consumer_offsets 세그먼트에 남고 kafka-dump-log.sh --offsets-decoder 로 key {"group","topic","partition"} 와 payload {"offset"} 를 읽을 수 있다.
#     --reset-offsets --execute 도 파티션마다 커밋 기록을 하나씩 남긴다.
#   - 브로커 두 대(1454 와 같은 방식, 두 번째는 브로커 전용 9094)에서 auto.leader.rebalance.enable=false 면, 브로커 2 를 재시작한 뒤 리더가 브로커 1 에 몰린 채로 남는다.
#     kafka-leader-election.sh --election-type preferred 로 첫 번째 복제본에게 리더를 돌려준다.
#   - RF 1 토픽의 유일한 복제본이 있는 브로커가 내려가면 그 파티션은 Leader: none 이다. kafka-reassign-partitions.sh 로 복제본을 더하면 RF 가 늘고, --verify 로 끝났는지 본다.
#   - enable.auto.commit=false 인 콘솔 컨슈머는 커밋하지 않아 그룹 위치가 비고, auto.offset.reset=earliest 로 다시 뜰 때마다 처음부터 다시 읽는다. true 면 닫을 때 커밋한다.
# 비교한 세트(분야 전체 Kafka 실습 제목·문제를 log.dirs, meta.properties, dump-log, leader-election, reassign, replication, auto.commit, reset-offsets 로 grep):
#   1454(진짜: 지워진 위치로 건너뛴 파티션·ISR 모자란 쓰기·오타 토픽·핫 키 lag·자동 생성 꺼짐), 1455(진짜: 독 메시지 DLQ·커밋 못 하고 죽은 앱의 위치를 앱 로그로 맞추기·같은 group.id·
#   엉뚱한 compact·프로듀서 크기 한도·리밸런싱), 1200(출력: 없는 토픽·디스크·poll 시간 초과 계산·지워진 메시지·클러스터 ID), 1007(출력: ISR·리더 없는 파티션 읽기),
#   1204(출력: 브로커를 빼는 재배치), 1209·1481·1482(진짜 운영·기초), 114(퀴즈).
#   겹치지 않게 고른 각도: 1 log.dirs 를 바꿔 뜨지 않는 브로커(1200 의 클러스터 ID 와 다른 원인, 진짜로), 2 재시작 뒤 한쪽에 몰린 리더 되돌리기(새 각도),
#   3 잘못된 --to-latest 리셋을 __consumer_offsets 기록에서 되돌리기(1455:2 는 앱 로그로, 1454:1 은 보관으로 지워진 위치), 4 RF 1 토픽이 브로커 정지로 멈춘 뒤 RF 2 로 올리기(1204 는 브로커 빼기),
#   5 자동 커밋을 끈 앱이 매번 처음부터 다시 처리하는 것. 객관식은 자동 커밋에서도 생기는 재처리, 빈칸은 unclean 선거.
# 학습자는 root. 채점은 dash. 값·위치는 매번 바뀐다. 기대값은 /var/tmp/.lab_* (위협 모델 안).

B = '--bootstrap-server localhost:9092'
L = '/srv/lab'
WAIT = '브로커는 `localhost:9092` 입니다. 문제를 열 때 진짜 브로커를 새로 띄우고 장애를 만드느라 터미널이 열리기까지 {s}초쯤 걸리고, 도구는 자바 프로그램이라 한 번에 1~2초 걸립니다.'


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


# 공통: 앞 문제의 콘솔 컨슈머와 두 번째 브로커를 끄고, 브로커를 새로 띄운다(데이터는 kafka-lab-start 가 지운다)
COMMON = r'''set -e
umask 022
cd /
pkill -f '[C]onsoleConsumer' 2>/dev/null || true
pkill -f 'kafka[.]Kafka /etc/kafka-lab/broker2' 2>/dev/null || true
for i in $(seq 1 40); do pgrep -f 'kafka[.]Kafka /etc/kafka-lab/broker2' >/dev/null || break; sleep 0.25; done
pkill -9 -f 'kafka[.]Kafka /etc/kafka-lab/broker2' 2>/dev/null || true
rm -rf /srv/lab /tmp/*.txt /tmp/*.json /tmp/*.csv /var/tmp/.lab_* /var/lib/kafka2 /etc/kafka-lab/broker2.properties /data/kafka /run/kafka-lab2.pid; mkdir -p /srv/lab
kafka-lab-start LABARGS >/dev/null
B="--bootstrap-server localhost:9092"
'''


def setup(body, args='', files=()):
    script = COMMON.replace('LABARGS', args) + ''.join(put(p, t) + '\n' for p, t in files) + body
    return put('/var/tmp/.s.sh', script) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


# 브로커를 지금 설정 그대로 띄우는 스크립트. PID 파일은 kafka-lab-start 와 같아서 다음 문제의 setup 이 끌 수 있다
START1 = r'''#!/bin/sh
# 사용: sh /srv/lab/start-broker.sh — /etc/kafka-lab/server.properties 를 그대로 읽어 브로커 1 을 띄운다(데이터는 그대로). 실패하면 로그의 오류를 보여 준다
alive() { [ -n "$1" ] && kill -0 "$1" 2>/dev/null && [ "$(sed 's/.*) //' "/proc/$1/stat" 2>/dev/null | cut -c1)" != Z ]; }
p=$(cat /run/kafka-lab.pid 2>/dev/null)
if alive "$p" && grep -q kafka.Kafka "/proc/$p/cmdline" 2>/dev/null; then echo "broker is already running (pid $p)"; exit 0; fi
KAFKA_HEAP_OPTS="-Xms128m -Xmx256m" LOG_DIR=/var/log/kafka-lab-logs nohup sh -c 'exec "$0" "$1"' /opt/kafka/bin/kafka-server-start.sh /etc/kafka-lab/server.properties > /var/log/kafka-lab.log 2>&1 &
pid=$!
echo $pid > /run/kafka-lab.pid
i=0
while [ $i -lt 150 ]; do
    if ! alive $pid; then echo "broker exited while starting (see /var/log/kafka-lab.log):"; grep -m 5 -E 'ERROR|Exception' /var/log/kafka-lab.log; exit 1; fi
    if grep -q 'Kafka Server started' /var/log/kafka-lab.log 2>/dev/null && nc -z localhost 9092 2>/dev/null; then echo "broker started"; exit 0; fi
    sleep 0.2; i=$((i+1))
done
echo "broker did not start in 30s"; exit 1
'''

# 두 번째 브로커(node.id=2, 9094, 브로커 전용). 설정을 만들고, 띄우는 스크립트를 둔다(1454 와 같은 설정, 리더 자동 되돌리기는 끈다)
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
auto.leader.rebalance.enable=false
CFG
kafka-storage.sh format -t "$CID" -c /etc/kafka-lab/broker2.properties >/dev/null
chmod 755 /srv/lab/start-broker2.sh
sh /srv/lab/start-broker2.sh >/dev/null
stop2() { p=$(cat /run/kafka-lab2.pid); kill $p; for i in $(seq 1 60); do kill -0 $p 2>/dev/null || break; sleep 0.25; done; }
'''

# 1: 새 디스크로 옮기려고 log.dirs 만 바꾸고 다시 띄웠더니 브로커가 뜨지 않는다
S1 = setup(r'''chmod 755 /srv/lab/start-broker.sh
kafka-topics.sh $B --create --topic orders --partitions 3 >/dev/null 2>&1
S=$(( 100 + RANDOM % 900 )); N=$(( 40 + RANDOM % 30 ))
seq 1 $N | awk -v s=$S '{printf "cust-%d:order-%d-%d\n", $1 % 11, s, $1}' > /var/tmp/.lab_orders
kafka-console-producer.sh $B --topic orders --property parse.key=true --property key.separator=: < /var/tmp/.lab_orders >/dev/null 2>&1
[ "$(kafka-get-offsets.sh $B --topic orders 2>/dev/null | awk -F: '{s += $3} END {print s + 0}')" = $N ]
echo $N > /var/tmp/.lab_n
p=$(cat /run/kafka-lab.pid); kill $p; for i in $(seq 1 60); do kill -0 $p 2>/dev/null || break; sleep 0.25; done
if kill -0 $p 2>/dev/null; then exit 1; fi
mkdir -p /data/kafka
sed -i 's|^log.dirs=.*|log.dirs=/data/kafka|' /etc/kafka-lab/server.properties
cat > /srv/lab/change.txt <<'EOF'
[작업 기록 2026-12-18 02:10]
브로커 데이터가 늘어 새 디스크를 /data/kafka 에 붙였다.
/etc/kafka-lab/server.properties 의 log.dirs 를 /data/kafka 로 바꾸고 sh /srv/lab/start-broker.sh 로 다시 띄웠다. → 뜨지 않음
(예전 데이터 폴더: /var/lib/kafka)
EOF
sh /srv/lab/start-broker.sh > /srv/lab/start-broker.out 2>&1 && exit 1
grep -q 'meta.properties' /var/log/kafka-lab.log
''', files=[('/srv/lab/start-broker.sh', START1)])

# 2: 브로커 두 대, RF 2 토픽 둘. 브로커 2 를 재시작한 뒤 리더가 모두 브로커 1 에 몰렸다(리더 자동 되돌리기는 꺼져 있다)
S2 = setup(BROKER2 + r'''kafka-topics.sh $B --create --topic clicks --partitions 6 --replication-factor 2 >/dev/null 2>&1
kafka-topics.sh $B --create --topic views --partitions 4 --replication-factor 2 >/dev/null 2>&1
seq 1 60 | awk '{print "u" $1 % 9 ":click-" $1}' | kafka-console-producer.sh $B --topic clicks --property parse.key=true --property key.separator=: >/dev/null 2>&1
kafka-topics.sh $B --describe --topic clicks,views 2>/dev/null | awk '$1 == "Topic:" && $3 == "Partition:" {print $2, $4, $8}' | sort > /var/tmp/.lab_replicas
[ "$(wc -l < /var/tmp/.lab_replicas)" = 10 ]
stop2
ok=0; for i in $(seq 1 40); do [ "$(kafka-topics.sh $B --describe --topic clicks,views 2>/dev/null | grep -c 'Leader: 1[[:space:]]')" = 10 ] && { ok=1; break; }; sleep 0.5; done
[ $ok = 1 ]
sh /srv/lab/start-broker2.sh >/dev/null
ok=0; for i in $(seq 1 60); do [ "$(kafka-topics.sh $B --describe --topic clicks,views 2>/dev/null | grep -c 'Isr: [12],[12]')" = 10 ] && { ok=1; break; }; sleep 0.5; done
[ $ok = 1 ]
kafka-topics.sh $B --describe --topic clicks,views 2>/dev/null | awk '$1 == "Topic:" && $3 == "Partition:" {split($8, r, ","); if ($6 != r[1]) n++} END {print n + 0}' > /var/tmp/.lab_skewed
[ "$(cat /var/tmp/.lab_skewed)" -ge 3 ]
''', '"auto.leader.rebalance.enable=false"', files=[('/srv/lab/start-broker2.sh', START2)])

# 3: 정산 그룹 settle 의 위치를 누군가 --to-latest 로 옮겨 처리하지 않은 결제를 건너뛰었다
S3 = setup(r'''kafka-topics.sh $B --create --topic payments --partitions 3 >/dev/null 2>&1
S=$(( 100 + RANDOM % 900 ))
seq 1 150 | awk -v s=$S '{printf "store-%d:pay-%d-%d\n", $1 % 13, s, $1}' | kafka-console-producer.sh $B --topic payments --property parse.key=true --property key.separator=: >/dev/null 2>&1
kafka-get-offsets.sh $B --topic payments 2>/dev/null | grep '^payments:' | sort > /var/tmp/.lab_leo
[ "$(wc -l < /var/tmp/.lab_leo)" = 3 ]
: > /var/tmp/.lab_truth
for r in 1 2 3; do
  : > /var/tmp/.lab_csv
  while IFS=: read t p e; do
    if [ $r = 3 ]; then o=$(( e / 2 + RANDOM % (e / 3 + 1) )); echo "$p $o" >> /var/tmp/.lab_truth; else o=$(( e * r / 6 + RANDOM % 3 )); fi
    echo "payments,$p,$o" >> /var/tmp/.lab_csv
  done < /var/tmp/.lab_leo
  kafka-consumer-groups.sh $B --group settle --reset-offsets --from-file /var/tmp/.lab_csv --execute >/dev/null 2>&1
  kafka-consumer-groups.sh $B --group audit --reset-offsets --topic payments --to-offset $(( r * 4 )) --execute >/dev/null 2>&1
done
kafka-consumer-groups.sh $B --describe --group settle 2>/dev/null | awk '$1 == "settle" {print $3, $4}' | sort > /var/tmp/.lab_chk
[ "$(cat /var/tmp/.lab_chk)" = "$(sort /var/tmp/.lab_truth)" ]
kafka-consumer-groups.sh $B --group settle --reset-offsets --topic payments --to-latest --execute >/dev/null 2>&1
kafka-consumer-groups.sh $B --describe --group settle 2>/dev/null | awk '$1 == "settle" && $4 != $5 {bad = 1} END {exit bad}'
rm -f /var/tmp/.lab_csv /var/tmp/.lab_chk /var/tmp/.lab_leo
cat > /srv/lab/ticket.txt <<'EOF'
[장애 기록] 정산 서비스(컨슈머 그룹 settle, 토픽 payments)는 어젯밤부터 멈춰 있었습니다.
오늘 아침 다른 팀 작업자가 audit 그룹을 고치려다 settle 그룹에 --reset-offsets --to-latest --execute 를 실행했습니다(마지막으로 한 작업).
그래서 정산 서비스가 다시 뜨면 아직 처리하지 않은 결제를 건너뜁니다. 그 직전 위치가 어디였는지는 아무도 적어 두지 않았습니다.
EOF
''')

# 4: 브로커 두 대. 토픽 invoices 는 RF 1 로 만들어져 모든 파티션이 브로커 2 에만 있다. 브로커 2 점검 중에 이 토픽이 멈췄다
S4 = setup(BROKER2 + r'''kafka-topics.sh $B --create --topic invoices --replica-assignment 2,2,2 >/dev/null 2>&1
S=$(( 100 + RANDOM % 900 ))
seq 1 45 | awk -v s=$S '{printf "inv-%d-%d\n", s, $1}' > /var/tmp/.lab_inv
kafka-console-producer.sh $B --topic invoices < /var/tmp/.lab_inv >/dev/null 2>&1
[ "$(kafka-get-offsets.sh $B --topic invoices 2>/dev/null | awk -F: '{s += $3} END {print s + 0}')" = 45 ]
stop2
ok=0; for i in $(seq 1 40); do [ "$(kafka-topics.sh $B --describe --topic invoices 2>/dev/null | grep -c 'Leader: none')" = 3 ] && { ok=1; break; }; sleep 0.5; done
[ $ok = 1 ]
cat > /srv/lab/ticket.txt <<'EOF'
[장애 기록] 브로커 2 디스크 점검(지금도 꺼져 있음) 동안 송장 토픽 invoices 를 읽지도 쓰지도 못했습니다. 다른 토픽은 괜찮았습니다.
점검은 끝났으니 브로커 2 를 다시 띄우고(sh /srv/lab/start-broker2.sh), 다음 점검 때는 멈추지 않게 해 주세요.
EOF
''', files=[('/srv/lab/start-broker2.sh', START2)])

# 5: 정산 앱은 콘솔 컨슈머다. 자동 커밋을 꺼 둔 채 커밋을 하지 않아, 다시 뜰 때마다 처음부터 모두 다시 처리한다
APPPROP = '''# 정산 앱 컨슈머 설정
auto.offset.reset=earliest
enable.auto.commit=false
max.poll.records=100
'''
RUNAPP = '''#!/bin/sh
# 정산 앱: billing 그룹으로 invoices 를 읽어 처리한 메시지를 processed.log 에 남긴다. 3초 동안 새 메시지가 없으면 끝난다(cron 이 몇 분마다 띄운다)
kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic invoices --group billing --consumer.config /srv/lab/app.properties \\
  --property print.partition=true --property print.offset=true --timeout-ms 3000 2>/dev/null >> /srv/lab/processed.log
exit 0
'''
S5 = setup(r'''chmod 755 /srv/lab/run-app.sh
kafka-topics.sh $B --create --topic invoices --partitions 2 >/dev/null 2>&1
S=$(( 100 + RANDOM % 900 ))
seq 1 20 | awk -v s=$S '{printf "inv-%d-%d\n", s, $1}' | kafka-console-producer.sh $B --topic invoices >/dev/null 2>&1
sh /srv/lab/run-app.sh; sh /srv/lab/run-app.sh
[ "$(grep -c . /srv/lab/processed.log)" = 40 ]
''', files=[('/srv/lab/app.properties', APPPROP), ('/srv/lab/run-app.sh', RUNAPP)])


b = SetBuilder(1492, '진짜 Kafka 장애 손연습 3: 데이터 폴더를 바꿔 뜨지 않는 브로커, 한쪽에 몰린 리더, 잘못 옮긴 그룹 위치 되찾기, 복제본 하나뿐인 토픽, 매번 처음부터 읽는 앱',
               '실습마다 진짜 Kafka 3.9 에 장애를 일으켜 둡니다. 데이터 폴더 설정을 바꿔 뜨지 않는 브로커, 재시작 뒤 한 브로커에 몰린 리더, 잘못된 리셋으로 건너뛴 그룹 위치, '
               '복제본이 하나뿐이라 브로커 점검 때 멈춘 토픽, 자동 커밋을 꺼서 매번 처음부터 다시 처리하는 앱을 로그와 Kafka 도구로 찾아 데이터를 잃지 않고 고칩니다. '
               '일부 문제는 같은 컨테이너에 브로커를 두 대 띄웁니다. 문제를 열 때 터미널이 열리기까지 15~40초 걸립니다.',
               'linux-kafka', '메시지 큐', 151, 126, '🧯',
               [{"title": "Apache Kafka: KRaft operations (meta.properties, log.dirs)", "url": "https://kafka.apache.org/documentation/#kraft"},
                {"title": "Apache Kafka: Balancing leadership (preferred replica election)", "url": "https://kafka.apache.org/documentation/#basic_ops_leader_balancing"},
                {"title": "Apache Kafka: Increasing replication factor", "url": "https://kafka.apache.org/documentation/#basic_ops_increase_replication_factor"},
                {"title": "Apache Kafka: Consumer configs (enable.auto.commit)", "url": "https://kafka.apache.org/documentation/#consumerconfigs_enable.auto.commit"},
                {"title": "Apache Kafka: Managing consumer groups", "url": "https://kafka.apache.org/documentation/#basic_ops_consumer_group"}], 1492)
b.use_case = '실제 Kafka 에서 뜨지 않는 브로커, 몰린 리더, 잘못 옮긴 그룹 위치, 복제본이 모자란 토픽, 커밋하지 않는 앱을 도구로 찾아 데이터를 잃지 않고 고칠 수 있어요.'

DESC = '`kafka-topics.sh --bootstrap-server localhost:9092 --describe --topic 토픽` 의 `Leader`·`Replicas`·`Isr` 칸으로 파티션 상태를 봅니다.'

# 1
b.nt('데이터 폴더를 바꾼 뒤 뜨지 않는 브로커',
     f'새벽 작업 뒤로 브로커가 뜨지 않습니다. 작업 기록은 `{L}/change.txt`, 브로커 로그는 `/var/log/kafka-lab.log` 입니다. 토픽 `orders` 에는 아직 처리하지 않은 주문이 들어 있습니다.\n\n'
     '1. 브로커가 왜 뜨지 않는지 로그에서 찾으세요.\n'
     '2. **주문을 하나도 잃지 않고** 브로커가 다시 뜨게 하세요. 새 디스크(`/data/kafka`)로 데이터를 옮겨 쓰든, 예전 폴더로 되돌리든 괜찮습니다.\n'
     f'3. 브로커는 `sh {L}/start-broker.sh` 로 띄웁니다(설정 파일을 그대로 읽고 데이터는 지우지 않습니다). `kafka-lab-start` 는 데이터를 지우므로 쓰지 마세요.\n\n'
     '`kafka-storage.sh format` 으로 빈 폴더를 초기화하면 브로커는 뜨지만 그 폴더에는 토픽이 없습니다. 확인: `kafka-get-offsets.sh --bootstrap-server localhost:9092 --topic orders`. ' + WAIT.format(s=20),
     'KRaft 브로커는 데이터 폴더마다 있는 meta.properties(클러스터 ID·노드 ID)를 읽고 뜹니다. 설정을 바꿀 때는 그 폴더의 내용도 함께 있어야 합니다. 옮길 때는 브로커가 꺼진 상태에서 소유자·권한째 복사합니다.',
     f"cat {L}/change.txt; grep -m 3 -E 'ERROR|Exception' /var/log/kafka-lab.log\n"
     "grep '^log.dirs' /etc/kafka-lab/server.properties; ls /var/lib/kafka | head; ls -A /data/kafka\n"
     "cp -a /var/lib/kafka/. /data/kafka/\n"
     f"sh {L}/start-broker.sh\n"
     f"kafka-get-offsets.sh {B} --topic orders\n\n"
     "# 'No readable meta.properties files found' 는 log.dirs 가 가리키는 폴더가 브로커가 쓰던 데이터 폴더가 아니라는 뜻이다(빈 새 디스크).\n"
     "# 브로커를 끈 채 옛 폴더 내용을 그대로 복사하거나 설정을 되돌린다. 새 폴더를 format 하면 뜨기는 해도 토픽·메시지가 없다(데이터를 잃는다)",
     S1,
     [chk('브로커가 떠 있다',
          'p=$(cat /run/kafka-lab.pid 2>/dev/null) && [ -n "$p" ] && grep -q kafka.Kafka /proc/$p/cmdline 2>/dev/null && nc -z localhost 9092'),
      chk('orders 의 주문이 하나도 빠지지 않았다',
          f'[ "$(kafka-get-offsets.sh {B} --topic orders 2>/dev/null | awk -F: \'{{s += $3}} END {{print s + 0}}\')" = "$(cat /var/tmp/.lab_n)" ] && '
          f'kafka-console-consumer.sh {B} --topic orders --from-beginning --property print.key=true --property key.separator=: --max-messages $(cat /var/tmp/.lab_n) --timeout-ms 8000 2>/dev/null > /var/tmp/.lab_got; '
          'r=1; [ "$(sort /var/tmp/.lab_got)" = "$(sort /var/tmp/.lab_orders)" ] && r=0; rm -f /var/tmp/.lab_got; exit $r')])

# 2
b.nt('재시작 뒤 한 브로커에 몰린 리더',
     '이 클러스터는 브로커 두 대(1: `localhost:9092`, 2: `localhost:9094`)입니다. 어제 브로커 2 를 재시작한 뒤로 브로커 1 의 CPU·네트워크만 바쁘고 브로커 2 는 놀고 있습니다. '
     '두 토픽 `clicks`·`views` 는 복제본이 둘(RF 2)이고, 이 클러스터는 리더를 자동으로 되돌리는 기능(`auto.leader.rebalance.enable`)을 꺼 두었습니다.\n\n'
     '1. 지금 **리더가 원래 맡아야 할 브로커(복제본 목록의 첫 번째, preferred replica)가 아닌 파티션**이 두 토픽을 합쳐 몇 개인지 세어 숫자만 `/tmp/skewed.txt` 에 쓰세요. 고치기 **전에** 세어야 합니다.\n'
     '2. 복제본 배치(`Replicas`)는 바꾸지 말고, 각 파티션의 리더를 첫 번째 복제본으로 돌려주세요.\n\n'
     + DESC + ' 리더 선거 도구는 `kafka-leader-election.sh --bootstrap-server localhost:9092 --election-type 종류 …` 이고, 대상 파티션은 `--topic`·`--partition` 으로 고르거나, '
     '모든 파티션이면 `kafka-leader-election.sh --all-topic-partitions` 처럼 씁니다. 종류는 `--help` 에서 찾으세요. ' + WAIT.format(s=35),
     '브로커가 내려가면 그 브로커가 리더이던 파티션은 다른 복제본으로 리더가 넘어가고, 브로커가 돌아와 ISR 에 들어와도 리더는 돌아오지 않습니다. 첫 번째 복제본에게 되돌리는 선거 종류가 따로 있습니다.',
     f"kafka-topics.sh {B} --describe --topic clicks,views\n"
     f"kafka-topics.sh {B} --describe --topic clicks,views | awk '$3 == \"Partition:\" {{split($8, r, \",\"); if ($6 != r[1]) n++}} END {{print n + 0}}' > /tmp/skewed.txt; cat /tmp/skewed.txt\n"
     f"kafka-leader-election.sh {B} --election-type preferred --all-topic-partitions\n"
     f"kafka-topics.sh {B} --describe --topic clicks,views | grep Leader\n\n"
     "# 브로커 재시작 뒤 리더는 남은 복제본에 머문다. 자동 되돌리기가 꺼져 있으면(또는 점검 주기를 기다리기 전에는) 한 브로커에 리더와 요청이 몰린다.\n"
     "# preferred 선거는 복제본 배치는 그대로 두고 리더만 첫 번째 복제본으로 돌려준다(그 복제본이 ISR 에 있어야 한다)",
     S2,
     [chk('/tmp/skewed.txt 의 수가 맞다',
          '[ -s /var/tmp/.lab_skewed ] && [ -f /tmp/skewed.txt ] && [ "$(tr -d "[:space:]" < /tmp/skewed.txt)" = "$(cat /var/tmp/.lab_skewed)" ]'),
      chk('모든 파티션의 리더가 첫 번째 복제본이고 복제본 배치는 그대로다',
          f'kafka-topics.sh {B} --describe --topic clicks,views 2>/dev/null > /var/tmp/.lab_d; '
          'r=1; [ "$(awk \'$1 == "Topic:" && $3 == "Partition:" {print $2, $4, $8}\' /var/tmp/.lab_d | sort)" = "$(cat /var/tmp/.lab_replicas)" ] && '
          'awk \'$1 == "Topic:" && $3 == "Partition:" {n++; split($8, r, ","); if ($6 != r[1]) bad = 1} END {exit bad || n != 10}\' /var/tmp/.lab_d && r=0; rm -f /var/tmp/.lab_d; exit $r')])

# 3
b.nt('잘못된 리셋으로 건너뛴 그룹 위치 되찾기',
     f'정산 그룹 `settle` 의 위치를 다른 팀 작업자가 실수로 끝(`--to-latest`)으로 옮겼습니다(`{L}/ticket.txt`). 이대로 정산 서비스가 뜨면 처리하지 않은 결제를 건너뜁니다. '
     '그 직전 위치는 아무도 적어 두지 않았습니다.\n\n'
     '`settle` 의 토픽 `payments` 파티션마다 위치를 **잘못된 리셋 바로 전의 커밋 위치**로 되돌리세요. 다른 그룹(`audit`)과 토픽은 건드리지 않습니다.\n\n'
     '그룹이 커밋한 위치는 브로커 내부 토픽 `__consumer_offsets` 에 기록으로 쌓이고, 세그먼트 파일은 `/var/lib/kafka/__consumer_offsets-번호/` 에 있습니다. '
     '`kafka-dump-log.sh --files 세그먼트.log` 로 그 파일을 읽고, `--offsets-decoder` 를 붙이면 그룹 커밋 기록을 사람이 읽을 수 있게 풀어 줍니다(`kafka-dump-log.sh --offsets-decoder --files a.log,b.log` 처럼 파일 여럿은 쉼표로 잇습니다). '
     '위치 옮기기: `kafka-consumer-groups.sh --bootstrap-server localhost:9092 --group settle --reset-offsets … --execute`(`--dry-run` 으로 먼저 봅니다). '
     '파티션마다 다른 위치는 `kafka-consumer-groups.sh --from-file 파일.csv`(줄마다 `토픽,파티션,위치`)로 한 번에 줄 수 있습니다. ' + WAIT.format(s=25),
     '같은 그룹·토픽·파티션의 커밋 기록은 시간 순서로 여러 개 쌓입니다. 잘못된 리셋도 기록을 하나 남기므로, 파티션마다 마지막 기록이 아니라 그 바로 앞 기록을 찾습니다.',
     f"cat {L}/ticket.txt; kafka-consumer-groups.sh {B} --describe --group settle\n"
     "kafka-dump-log.sh --offsets-decoder --files $(ls /var/lib/kafka/__consumer_offsets-*/*.log | paste -sd,) 2>/dev/null | grep '\"group\":\"settle\"' > /tmp/settle.txt\n"
     "grep -o '\"partition\":[0-9]*}} payload: {\"version\":\"[0-9]*\",\"data\":{\"offset\":[0-9]*' /tmp/settle.txt | sed 's/\"partition\":\\([0-9]*\\).*\"offset\":\\([0-9]*\\)/\\1 \\2/' > /tmp/hist.txt\n"
     "for p in 0 1 2; do o=$(awk -v p=$p '$1 == p {print $2}' /tmp/hist.txt | tail -n 2 | head -n 1); echo \"payments,$p,$o\"; done > /tmp/restore.csv; cat /tmp/restore.csv\n"
     f"kafka-consumer-groups.sh {B} --group settle --reset-offsets --from-file /tmp/restore.csv --execute\n"
     f"kafka-consumer-groups.sh {B} --describe --group settle\n\n"
     "# 그룹 위치는 __consumer_offsets 에 '그룹·토픽·파티션 → 위치' 기록으로 계속 덧붙는다(최신 기록이 지금 위치). --reset-offsets --execute 도 기록을 하나 남긴다.\n"
     "# 그래서 잘못 옮긴 위치는 그 앞 기록에서 되찾을 수 있다. 기록이 compaction·보관으로 지워지기 전에 해야 하고, 되돌리기 전에 --dry-run 으로 확인한다",
     S3,
     [chk('settle 의 파티션마다 위치가 잘못된 리셋 바로 전 커밋 위치다',
          f'[ -s /var/tmp/.lab_truth ] && [ "$(kafka-consumer-groups.sh {B} --describe --group settle 2>/dev/null | awk \'$1 == "settle" && $2 == "payments" {{print $3, $4}}\' | sort)" = "$(sort /var/tmp/.lab_truth)" ]'),
      chk('audit 그룹의 위치는 그대로다',
          f'[ "$(kafka-consumer-groups.sh {B} --describe --group audit 2>/dev/null | awk \'$1 == "audit" && $2 == "payments" {{print $4}}\' | sort -u)" = 12 ]')])

# 4
b.nt('복제본이 하나뿐이라 점검 때 멈춘 토픽',
     f'브로커 2 를 점검하는 동안 송장 토픽 `invoices` 만 읽지도 쓰지도 못했습니다(`{L}/ticket.txt`). 브로커 2 는 아직 꺼져 있습니다.\n\n'
     f'1. `invoices` 가 왜 멈췄는지 파티션 상태로 확인하고, 브로커 2 를 다시 띄우세요(`sh {L}/start-broker2.sh`).\n'
     '2. 다음 브로커 2 점검 때 멈추지 않게 `invoices` 의 **모든 파티션이 두 브로커(1, 2)에 복제본을 하나씩** 갖게 하세요. 복제가 끝나 두 복제본이 모두 ISR 에 들어와야 합니다.\n'
     '3. 송장은 하나도 잃으면 안 됩니다. 토픽을 지웠다 다시 만들지 않습니다.\n\n'
     + DESC + ' 복제본 배치 바꾸기는 `kafka-reassign-partitions.sh --bootstrap-server localhost:9092 --reassignment-json-file 파일 --execute` 로 시작하고, '
     '같은 명령을 `--execute` 대신 `kafka-reassign-partitions.sh --verify` 처럼 돌려 끝났는지 봅니다. 파일에는 바꿀 배치를 JSON(`{"version":1,"partitions":[{"topic":"…","partition":0,"replicas":[…]}]}`)으로 적습니다. ' + WAIT.format(s=35),
     '복제본이 하나(RF 1)면 그 브로커가 꺼질 때 파티션에 리더가 없어집니다. 파티션 수를 늘리는 것과 복제본 수를 늘리는 것은 다른 일입니다. 지금 리더가 있는 브로커를 replicas 목록의 첫 번째에 두면 리더가 옮겨 다니지 않습니다.',
     f"cat {L}/ticket.txt; kafka-topics.sh {B} --describe --topic invoices\n"
     f"sh {L}/start-broker2.sh; sleep 3; kafka-topics.sh {B} --describe --topic invoices\n"
     "echo '{\"version\":1,\"partitions\":[{\"topic\":\"invoices\",\"partition\":0,\"replicas\":[2,1]},{\"topic\":\"invoices\",\"partition\":1,\"replicas\":[2,1]},{\"topic\":\"invoices\",\"partition\":2,\"replicas\":[2,1]}]}' > /tmp/rf2.json\n"
     f"kafka-reassign-partitions.sh {B} --reassignment-json-file /tmp/rf2.json --execute\n"
     f"for i in $(seq 1 20); do kafka-reassign-partitions.sh {B} --reassignment-json-file /tmp/rf2.json --verify | grep -q 'is still in progress' || break; sleep 1; done\n"
     f"kafka-topics.sh {B} --describe --topic invoices\n\n"
     "# RF 1 파티션은 복제본이 있는 브로커가 꺼지면 Leader: none 이 되어 읽기·쓰기가 모두 멈춘다. 브로커를 되살린 뒤 복제본 배치에 다른 브로커를 더해 RF 를 올린다.\n"
     "# 재배치는 새 복제본이 리더를 따라잡아 ISR 에 들어와야 끝난다(--verify). kafka-topics --alter 로는 복제본 수를 바꿀 수 없다",
     S4,
     [chk('브로커 2 가 떠 있다',
          'p=$(cat /run/kafka-lab2.pid 2>/dev/null) && [ -n "$p" ] && grep -q kafka.Kafka /proc/$p/cmdline 2>/dev/null && nc -z localhost 9094'),
      chk('invoices 의 모든 파티션이 두 브로커에 복제본을 두고 둘 다 ISR 에 있다',
          f'kafka-topics.sh {B} --describe --topic invoices 2>/dev/null | awk \'$1 == "Topic:" && $3 == "Partition:" {{n++; if (!($8 == "1,2" || $8 == "2,1") || !($10 == "1,2" || $10 == "2,1")) bad = 1}} END {{exit bad || n != 3}}\''),
      chk('송장이 하나도 빠지지 않았다',
          f'[ "$(kafka-get-offsets.sh {B} --topic invoices 2>/dev/null | awk -F: \'{{s += $3}} END {{print s + 0}}\')" = 45 ] && '
          f'kafka-console-consumer.sh {B} --topic invoices --from-beginning --max-messages 45 --timeout-ms 8000 2>/dev/null > /var/tmp/.lab_got; '
          'r=1; [ "$(sort /var/tmp/.lab_got)" = "$(sort /var/tmp/.lab_inv)" ] && r=0; rm -f /var/tmp/.lab_got; exit $r')])

# 5
b.nt('다시 뜰 때마다 처음부터 다시 처리하는 앱',
     f'정산 앱(`{L}/run-app.sh`, 컨슈머 그룹 `billing`, 설정 `{L}/app.properties`)은 몇 분마다 떠서 토픽 `invoices` 의 새 송장을 처리하고 끝납니다. '
     f'그런데 뜰 때마다 이미 처리한 송장까지 처음부터 모두 다시 처리합니다. 처리 기록은 `{L}/processed.log` 입니다(두 번 돌아 송장 20건이 두 번씩 있습니다).\n\n'
     '1. `kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group billing` 등으로 왜 그런지 찾으세요.\n'
     '2. 앱이 **처리한 위치를 그룹에 남기게** 설정을 고치세요(앱 스크립트의 토픽·그룹 이름은 그대로).\n'
     '3. 지금 있는 송장 20건은 이미 처리했으니, 다음에 앱이 뜰 때 **다시 처리하지 않게** 하세요.\n\n'
     '그룹 위치는 `kafka-consumer-groups.sh … --group 그룹 --topic 토픽 --reset-offsets 위치 --execute` 로 옮깁니다(앱이 꺼져 있을 때). '
     '위치는 처음(`kafka-consumer-groups.sh --to-earliest`), 끝(`kafka-consumer-groups.sh --to-latest`), 번호(`--to-offset N`) 처럼 줍니다. '
     '채점은 새 송장 몇 건을 보낸 뒤 앱을 한 번 돌려, 새 송장만 처리하고 그 위치를 그룹에 남기는지 봅니다. ' + WAIT.format(s=20),
     '그룹 상태에서 CURRENT-OFFSET 이 비어 있으면 그 그룹은 한 번도 위치를 남기지 않은 것입니다. 남긴 위치가 없을 때 어디서 시작할지는 다른 설정이 정합니다. '
     '설정을 고친 뒤 처음 뜰 때도 남긴 위치가 없으니, 이미 처리한 곳까지 위치를 먼저 옮겨 둡니다.',
     f"kafka-consumer-groups.sh {B} --describe --group billing; cat {L}/app.properties\n"
     f"sed -i 's/^enable.auto.commit=false/enable.auto.commit=true/' {L}/app.properties\n"
     f"kafka-consumer-groups.sh {B} --group billing --topic invoices --reset-offsets --to-latest --execute\n"
     f"kafka-consumer-groups.sh {B} --describe --group billing\n\n"
     "# enable.auto.commit=false 인데 코드(여기서는 콘솔 컨슈머)가 직접 커밋하지 않으면 그룹 위치가 남지 않는다. 다시 뜰 때마다 auto.offset.reset=earliest 로 처음부터 읽는다.\n"
     "# 자동 커밋을 켜면 주기마다·닫을 때 위치를 남긴다. 고치기 전에 처리한 곳까지는 위치를 직접 옮겨야 한 번 더 처리하지 않는다",
     S5,
     [chk('새 송장을 보내고 앱을 돌리면 새 송장만 처리하고 그 위치를 그룹에 남긴다',
          't=$(date +%s%N); for i in 1 2 3; do echo "new-$t-$i"; done > /var/tmp/.lab_new; '
          'n0=$(grep -c . /srv/lab/processed.log); '
          f'kafka-console-producer.sh {B} --topic invoices < /var/tmp/.lab_new >/dev/null 2>&1 && '
          'sh /srv/lab/run-app.sh && '
          '[ "$(tail -n +$(( n0 + 1 )) /srv/lab/processed.log | awk -F "\\t" \'{print $NF}\' | sort)" = "$(sort /var/tmp/.lab_new)" ] && '
          f'kafka-get-offsets.sh {B} --topic invoices 2>/dev/null | awk -F: \'{{print $2, $3}}\' | sort > /var/tmp/.lab_end && '
          f'[ "$(kafka-consumer-groups.sh {B} --describe --group billing 2>/dev/null | awk \'$1 == "billing" && $2 == "invoices" {{print $3, $4}}\' | sort)" = "$(cat /var/tmp/.lab_end)" ]')])

b.choice('자동 커밋을 켜도 다시 처리되는 메시지',
         '컨슈머가 `enable.auto.commit=true`, `auto.commit.interval.ms=5000` 으로 돌다가, 마지막 자동 커밋 3초 뒤에 프로세스가 강제로 죽었습니다(`kill -9`). 다시 뜨면 어떻게 될까요?',
         '자동 커밋은 언제, 어디까지를 남기는지 생각해 보세요. 강제로 죽으면 닫을 때의 커밋도 없습니다.',
         ['마지막 커밋 뒤 3초 동안 처리한 메시지를 다시 받아 두 번 처리될 수 있다',
          '자동 커밋은 메시지마다 바로 남기므로 다시 받는 메시지는 없다',
          '커밋 사이에 처리한 메시지는 건너뛰고, 죽기 직전에 받은 메시지부터 다시 받는다',
          '자동 커밋이 켜져 있으면 auto.offset.reset 값에 따라 처음이나 끝에서 다시 시작한다'], 0,
         '자동 커밋은 poll 할 때 주기(여기서는 5초)가 지났으면 그 앞까지 받은 위치를 남기고, 정상 종료(close) 때 한 번 더 남깁니다. 강제로 죽으면 마지막 커밋 뒤에 처리한 3초어치는 위치가 남지 않아 다시 받습니다. '
         '그래서 자동 커밋도 "적어도 한 번" 이고 받는 쪽이 중복에 견뎌야 합니다. 메시지마다 바로 남기지 않으며, 남긴 위치가 있으면 auto.offset.reset 은 쓰이지 않습니다.')

b.fill('ISR 밖 복제본이라도 리더로 세우기',
       '파티션의 ISR 복제본이 모두 사라져 리더가 없습니다. 데이터 일부를 잃더라도 지금 살아 있는 ISR 밖 복제본을 리더로 세워 서비스를 먼저 살리기로 했습니다. 빈칸을 고르세요.',
       '첫 번째 복제본에게 리더를 돌려주는 선거는 ISR 안의 복제본만 뽑습니다. 여기서는 그 조건을 넘어서야 합니다.',
       'kafka-leader-election.sh --bootstrap-server localhost:9092 --election-type {0} --topic payments --partition 0',
       ['unclean', 'preferred', 'force', 'isr'], [0],
       '`--election-type unclean` 은 ISR 에 없는(뒤처졌을 수 있는) 복제본도 리더로 뽑습니다. 그 복제본이 갖지 못한 메시지는 잃고, 옛 리더가 돌아오면 그 메시지는 잘려 나갑니다. '
       '그래서 데이터를 잃어도 가용성이 먼저일 때만 씁니다. `preferred` 는 첫 번째 복제본에게 리더를 돌려주는 선거라 ISR 에 있어야 하고, `force`·`isr` 는 없는 값입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''# Leader 의 번호가 Replicas 의 첫 번호와 다른 줄을 센다
kafka-topics.sh --bootstrap-server localhost:9092 --describe --topic clicks,views
echo 5 > /tmp/skewed.txt

# 리더만 첫 번째 복제본으로 돌려준다
kafka-leader-election.sh --bootstrap-server localhost:9092 --election-type preferred --all-topic-partitions
kafka-topics.sh --bootstrap-server localhost:9092 --describe --topic clicks,views

# 브로커 재시작 뒤 리더는 남은 복제본에 머문다. 자동 되돌리기가 꺼져 있으면(또는 점검 주기를 기다리기 전에는) 한 브로커에 리더와 요청이 몰린다.
# preferred 선거는 복제본 배치는 그대로 두고 리더만 첫 번째 복제본으로 돌려준다(그 복제본이 ISR 에 있어야 한다)''',
    3: EX + '''cat /srv/lab/ticket.txt; kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group settle

# settle 이 커밋한 기록에서 파티션과 위치만 뽑아 시간 순서로 본다
kafka-dump-log.sh --offsets-decoder --files $(ls /var/lib/kafka/__consumer_offsets-*/*.log | paste -sd,) | grep '"group":"settle"' | grep -o '"partition":[0-9]*\\|"offset":[0-9]*' | paste - -

# 파티션마다 맨 마지막 기록은 잘못된 리셋이다. 그 바로 앞 기록의 위치를 적는다
cat > /tmp/restore.csv <<'EOF'
payments,0,21
payments,1,30
payments,2,48
EOF
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --group settle --reset-offsets --from-file /tmp/restore.csv --dry-run
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --group settle --reset-offsets --from-file /tmp/restore.csv --execute
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group settle

# 그룹 위치는 __consumer_offsets 에 '그룹·토픽·파티션 → 위치' 기록으로 계속 덧붙는다(최신 기록이 지금 위치). --reset-offsets --execute 도 기록을 하나 남긴다.
# 그래서 잘못 옮긴 위치는 그 앞 기록에서 되찾을 수 있다. 기록이 compaction·보관으로 지워지기 전에 해야 하고, 되돌리기 전에 --dry-run 으로 확인한다''',
    4: '''# Replicas 가 2 하나뿐이라, 브로커 2 가 꺼지자 리더가 없다
cat /srv/lab/ticket.txt; kafka-topics.sh --bootstrap-server localhost:9092 --describe --topic invoices
sh /srv/lab/start-broker2.sh; sleep 3; kafka-topics.sh --bootstrap-server localhost:9092 --describe --topic invoices

# 파티션마다 복제본을 두 브로커에 둔다
cat > /tmp/rf2.json <<'EOF'
{"version":1,"partitions":[
  {"topic":"invoices","partition":0,"replicas":[2,1]},
  {"topic":"invoices","partition":1,"replicas":[2,1]},
  {"topic":"invoices","partition":2,"replicas":[2,1]}
]}
EOF
kafka-reassign-partitions.sh --bootstrap-server localhost:9092 --reassignment-json-file /tmp/rf2.json --execute

# 모두 complete 가 될 때까지 다시 돌려 본다
sleep 5; kafka-reassign-partitions.sh --bootstrap-server localhost:9092 --reassignment-json-file /tmp/rf2.json --verify
kafka-topics.sh --bootstrap-server localhost:9092 --describe --topic invoices

# RF 1 파티션은 복제본이 있는 브로커가 꺼지면 Leader: none 이 되어 읽기·쓰기가 모두 멈춘다. 브로커를 되살린 뒤 복제본 배치에 다른 브로커를 더해 RF 를 올린다.
# 재배치는 새 복제본이 리더를 따라잡아 ISR 에 들어와야 끝난다(--verify). kafka-topics --alter 로는 복제본 수를 바꿀 수 없다''',
    5: '''kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group billing

# 위치를 커밋하는 코드가 없으니 자동 커밋을 켠다
```edit /srv/lab/app.properties
-enable.auto.commit=false
+enable.auto.commit=true
```

# 이미 처리한 것을 또 읽지 않게 위치를 끝으로 옮긴다
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --group billing --topic invoices --reset-offsets --to-latest --execute
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group billing

# enable.auto.commit=false 인데 코드(여기서는 콘솔 컨슈머)가 직접 커밋하지 않으면 그룹 위치가 남지 않는다. 다시 뜰 때마다 auto.offset.reset=earliest 로 처음부터 읽는다.
# 자동 커밋을 켜면 주기마다·닫을 때 위치를 남긴다. 고치기 전에 처리한 곳까지는 위치를 직접 옮겨야 한 번 더 처리하지 않는다'''
})

if __name__ == '__main__':
    preview(b)
