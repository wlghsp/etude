import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1500: 메시지 큐 단원 147(메시지 큐 기초) 실습 — 진짜 Kafka 기초 손연습 3. 단원 147, 세트 1481 뒤에 둔다.
# 근거: 2026-12-22 조정자 지시(단원 147 실습 비율 36% 로 분야에서 가장 낮음, 1350·1481 과 겹치지 않는 Kafka 기초 3). linux-kafka 샌드박스(Apache Kafka 3.9.1 KRaft).
# 이 이미지에서 확인한 것(3.9.1, 2026-12-22):
#   - 콘솔 프로듀서는 --property parse.headers=true 면 "h1:v1,h2:v2<탭>값" 을 읽는다(--help 의 Default parsing pattern). 콘솔 컨슈머 print.headers=true 는 같은 꼴, 헤더가 없으면 NO_HEADERS.
#   - print.timestamp=true 는 "CreateTime:밀리초" 를 앞에 찍는다. 토픽을 message.timestamp.type=LogAppendTime 으로 바꾸면 그 뒤에 쓴 메시지만 "LogAppendTime:" 이고, 앞의 메시지는 CreateTime 그대로다.
#   - kafka-configs --describe 는 토픽에 따로 건 값(DYNAMIC_TOPIC_CONFIG)만, --describe --all 은 모든 값과 synonyms(STATIC_BROKER_CONFIG·DEFAULT_CONFIG)를 보인다.
#     브로커 server.properties 의 message.max.bytes 는 토픽의 max.message.bytes 에 STATIC_BROKER_CONFIG 로 잡힌다.
#   - kafka-consumer-groups --list --state 는 그룹마다 Empty·Stable 을 보인다. --delete 는 Empty 그룹만 지우고, 멤버가 있는 그룹은 거부한다.
#   - 콘솔 프로듀서는 설정 파일·--producer-property 의 compression.type 을 무시하고 --compression-codec(없으면 none)을 쓴다. 설정 파일의 acks 는 --request-required-acks 기본값보다 앞선다. acks=all 이면 멱등 프로듀서가 켜져 세그먼트의 배치에 producerId(0 이상)가 붙고,
#     acks=0·1 이면 producerId: -1 이다. compression.type=gzip 이면 kafka-dump-log 의 배치 줄이 compresscodec: gzip.
# 비교한 세트(분야 전체 Kafka 제목·문제와 new_sets 를 headers, timestamp, LogAppendTime, --all, synonyms, --state, --delete --group, acks, compression, dump-log 로 grep):
#   1350(진짜 첫 손연습: 토픽 만들기·처음부터 읽기·파티션/오프셋·키·그룹 위치·나눠 받기), 1481(진짜 기초 2: 노는 컨슈머·컨슈머 내리기·한 그룹 다시 읽기·주문 키·앞이 지워진 토픽),
#   1209(진짜 운영: 토픽 설정 요청서대로 바꾸기는 --describe 의 덮어쓴 값만, 큰 메시지, dump-log --print-data-log 빈칸), 1207(출력 파일: DLQ 헤더 읽기·트랜잭션 덤프),
#   1455(진짜 장애: 그룹 상태 --state 빈칸, 프로듀서 크기 한도), 1015(출력 파일: 잃지 않는 프로듀서), 58·101·67(퀴즈: acks·전달 보장).
#   겹치지 않게 고른 각도: 1 헤더를 붙여 보내기(진짜, 1207 은 샘플 읽기), 2 메시지 시각 읽기와 LogAppendTime 으로 바꾸기(새 각도), 3 --describe --all 로 토픽 덮어쓰기와 브로커 값 구분
#   (1209:3 은 덮어쓴 값만 보고 바꾸기), 4 그룹 상태(Empty·Stable)를 보고 안 쓰는 그룹만 지우기(1455:7 은 빈칸), 5 설정 파일의 gzip 이 콘솔 프로듀서 옵션에 덮여 압축되지 않는 앱을 dump-log 배치로 찾아 고치고 acks=all(producerId)로 확인.
#   객관식은 LogAppendTime 으로 바꾼 뒤 옛 메시지의 시각, 빈칸은 acks=1.
# 학습자는 root. 채점은 dash. 값은 매번 바뀐다. 기대값은 /var/tmp/.lab_* (위협 모델 안).

B = '--bootstrap-server localhost:9092'
L = '/srv/lab'
WAIT = '브로커는 `localhost:9092` 입니다. 문제를 열 때 진짜 브로커를 새로 띄우고 데이터를 넣느라 터미널이 열리기까지 {s}초쯤 걸리고, 도구는 자바 프로그램이라 한 번에 1~2초 걸립니다.'
TMO = '`--timeout-ms` 로 끝내면 마지막에 `ERROR ... TimeoutException` 이 표준 에러로 찍히는데, 더 읽을 메시지가 없어 끝났다는 뜻입니다.'


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


# 공통: 앞 문제의 콘솔 컨슈머·프로듀서를 끄고 브로커를 새로 띄운다(데이터는 kafka-lab-start 가 지운다)
COMMON = r'''set -e
umask 022
cd /
pkill -f '[C]onsoleConsumer' 2>/dev/null || true
pkill -f '[C]onsoleProducer' 2>/dev/null || true
for i in $(seq 1 20); do pgrep -f '[C]onsoleConsumer' >/dev/null || break; sleep 0.25; done
rm -rf /srv/lab /tmp/*.txt /tmp/*.csv /tmp/*.properties /var/tmp/.lab_*; mkdir -p /srv/lab
kafka-lab-start LABARGS >/dev/null
B="--bootstrap-server localhost:9092"
# worker 그룹 토픽: 그 그룹으로 계속 읽는 콘솔 컨슈머를 띄우고 PID 를 /var/tmp/.lab_pid_그룹 에 둔다
worker() {
  setsid nohup kafka-console-consumer.sh $B --topic $2 --group $1 --consumer-property client.id=$1-1 > /dev/null 2>&1 < /dev/null &
  echo $! > /var/tmp/.lab_pid_$1
}
'''


def setup(body, args='', files=()):
    script = COMMON.replace('LABARGS', args) + ''.join(put(p, t) + '\n' for p, t in files) + body
    return put('/var/tmp/.s.sh', script) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


def same(f, ans):
    return f'[ -s /var/tmp/{ans} ] && [ -f {f} ] && [ "$(tr -d "[:space:]" < {f})" = "$(cat /var/tmp/{ans})" ]'


# 1: 일괄 가져오기 작업이 보낼 주문. 줄마다 "추적번호 주문"
S1 = setup(r'''kafka-topics.sh $B --create --topic imports --partitions 2 >/dev/null 2>&1
N=$(( 8 + RANDOM % 6 )); S=$(( 100 + RANDOM % 900 ))
: > /srv/lab/pending.txt; : > /var/tmp/.lab_exp; : > /var/tmp/.lab_vals
for i in $(seq 1 $N); do
  t="t$(( 1000 + RANDOM % 9000 ))$i"; v="order-$S-$i"
  echo "$t $v" >> /srv/lab/pending.txt
  echo "$t batch-import 2 $v" >> /var/tmp/.lab_exp
  echo "$v" >> /var/tmp/.lab_vals
done
echo $N > /var/tmp/.lab_n
sort -o /var/tmp/.lab_exp /var/tmp/.lab_exp; sort -o /var/tmp/.lab_vals /var/tmp/.lab_vals
''')

# 2: 감사 토픽 audit 에 이벤트 세 묶음. 묶음 사이에 시간이 지났다
S2 = setup(r'''kafka-topics.sh $B --create --topic audit --partitions 1 >/dev/null 2>&1
kafka-topics.sh $B --create --topic orders --partitions 1 >/dev/null 2>&1
S=$(( 100 + RANDOM % 900 )); X=$(( 2 + RANDOM % 18 ))
for b in 1 2 3; do
  seq 1 20 | awk -v s=$S -v b=$b '{printf "evt-%d-%d%02d\n", s, b, $1}' | kafka-console-producer.sh $B --topic audit >/dev/null 2>&1
  sleep 1
done
T=$(printf 'evt-%d-2%02d' $S $X)
kafka-console-consumer.sh $B --topic audit --from-beginning --property print.timestamp=true --max-messages 60 --timeout-ms 8000 2>/dev/null \
  | awk -F '\t' -v v=$T '$2 == v && $1 ~ /^CreateTime:/ {sub("CreateTime:", "", $1); print $1}' > /var/tmp/.lab_ts
[ "$(wc -l < /var/tmp/.lab_ts)" = 1 ]
cat > /srv/lab/ticket.txt <<EOF
[감사팀 요청]
1. 이벤트 $T 가 찍힌 시각을 밀리초 숫자 그대로 /tmp/ts.txt 에 적어 주세요.
2. 앱 서버 시계가 자주 틀려서, 앞으로 audit 토픽의 이벤트에는 앱이 만든 시각 말고 브로커가 받아 기록한 시각이 찍히게 해 주세요.
   audit 토픽만 바꿉니다. 다른 토픽(orders)과 브로커 전체 기본값은 그대로 둡니다.
EOF
''')

# 3: 브로커 server.properties 에 message.max.bytes 를 둔다. events 에 토픽 설정 3개, logs 에 2개를 따로 건다
S3 = setup(r'''M=$(sed -n 's/^message.max.bytes=//p' /etc/kafka-lab/server.properties)
[ -n "$M" ]; echo $M > /var/tmp/.lab_max
shuf > /var/tmp/.lab_pool <<EOF
retention.ms=$(( 3 + RANDOM % 9 ))00000000
segment.bytes=$(( 20 + RANDOM % 60 ))000000
cleanup.policy=compact,delete
min.cleanable.dirty.ratio=0.$(( 2 + RANDOM % 6 ))
segment.ms=$(( 2 + RANDOM % 20 ))00000
delete.retention.ms=$(( 2 + RANDOM % 9 ))000000
EOF
ev=$(head -n 3 /var/tmp/.lab_pool | sed 's/^/--config /' | tr '\n' ' ')
lg=$(tail -n 3 /var/tmp/.lab_pool | head -n 2 | sed 's/^/--config /' | tr '\n' ' ')
kafka-topics.sh $B --create --topic events --partitions 2 $ev >/dev/null 2>&1
kafka-topics.sh $B --create --topic logs --partitions 1 $lg >/dev/null 2>&1
head -n 3 /var/tmp/.lab_pool | cut -d= -f1 | sort > /var/tmp/.lab_over
rm -f /var/tmp/.lab_pool
[ "$(kafka-configs.sh $B --entity-type topics --entity-name events --describe 2>/dev/null | grep -c 'DYNAMIC_TOPIC_CONFIG')" = 3 ]
''', '"message.max.bytes=$(( 2000000 + RANDOM % 900000 ))"')

# 4: 컨슈머 그룹 다섯. 둘은 지금 이 서버에서 읽는 중(Stable), 셋은 멤버가 없다(Empty). settle-nightly 는 밤에만 도는 배치
S4 = setup(r'''kafka-topics.sh $B --create --topic events --partitions 2 >/dev/null 2>&1
seq 1 60 | awk '{printf "k%d:e%d\n", $1 % 7, $1}' | kafka-console-producer.sh $B --topic events --property parse.key=true --property key.separator=: >/dev/null 2>&1
for g in mailer search-indexer stats thumbs settle-nightly; do
  printf 'events,0,%d\nevents,1,%d\n' $(( RANDOM % 20 )) $(( RANDOM % 20 )) > /var/tmp/.lab_csv
  kafka-consumer-groups.sh $B --group $g --reset-offsets --from-file /var/tmp/.lab_csv --execute >/dev/null 2>&1
done
rm -f /var/tmp/.lab_csv
printf 'mailer\nsearch-indexer\nstats\nthumbs\n' | shuf -n 2 | sort > /var/tmp/.lab_run
for g in $(cat /var/tmp/.lab_run); do worker $g events; done
ok=0; for i in $(seq 1 40); do
  [ "$(kafka-consumer-groups.sh $B --list --state 2>/dev/null | awk '$2 == "Stable" {print $1}' | sort)" = "$(cat /var/tmp/.lab_run)" ] && { ok=1; break; }; sleep 1
done
[ $ok = 1 ]
kafka-consumer-groups.sh $B --describe --group settle-nightly 2>/dev/null | awk '$1 == "settle-nightly" {print $3, $4}' | sort > /var/tmp/.lab_keep
[ "$(wc -l < /var/tmp/.lab_keep)" = 2 ]
{ cat /var/tmp/.lab_run; echo settle-nightly; } | sort > /var/tmp/.lab_left
cat > /srv/lab/ticket.txt <<'EOF'
[정리 요청] 브로커에 컨슈머 그룹이 쌓여 있습니다. 지금 아무 컨슈머도 붙어 있지 않은 그룹은 지워 주세요.
- 지금 돌고 있는 서비스의 그룹은 건드리지 않습니다(컨슈머를 끄지 마세요).
- settle-nightly 는 밤에만 도는 정산 배치라 낮에는 비어 있습니다. 이 그룹은 위치를 그대로 남겨 둡니다.
EOF
''')

# 5: 결제 로그 앱. 설정 파일에 gzip 을 넣었지만 콘솔 프로듀서는 자기 옵션(--compression-codec, 없으면 none)으로 덮어 압축하지 않는다. acks=0
PROP5 = '''# 결제 로그 앱(send.sh)이 쓰는 프로듀서 설정
client.id=paylog-app
acks=0
compression.type=gzip
linger.ms=20
'''
SEND5 = '''#!/bin/sh
# 결제 로그 앱: 사용 sh /srv/lab/send.sh 파일 — 파일의 줄을 한 줄에 메시지 하나로 paylog 토픽에 보낸다
kafka-console-producer.sh --bootstrap-server localhost:9092 --topic paylog --producer.config /srv/lab/producer.properties < "$1"
'''
S5 = setup(r'''chmod 755 /srv/lab/send.sh
kafka-topics.sh $B --create --topic paylog --partitions 2 >/dev/null 2>&1
S=$(( 100 + RANDOM % 900 )); N=$(( 150 + RANDOM % 100 ))
seq 1 80 | awk -v s=$S '{printf "pay-%d-y%d amount=%d status=OK\n", s, $1, ($1 * 41) % 9000 + 100}' > /var/tmp/.lab_old
sh /srv/lab/send.sh /var/tmp/.lab_old >/dev/null 2>&1
kafka-get-offsets.sh $B --topic paylog 2>/dev/null | awk -F: '{printf "%s %s ", $2, $3; s += $3} END {print ""; exit s != 80}' > /var/tmp/.lab_end
seq 1 $N | awk -v s=$S '{printf "pay-%d-%d amount=%d status=OK\n", s, $1, ($1 * 37) % 9000 + 100}' > /srv/lab/pending.txt
cat /var/tmp/.lab_old /srv/lab/pending.txt | sort > /var/tmp/.lab_exp; echo $(( N + 80 )) > /var/tmp/.lab_n; rm -f /var/tmp/.lab_old
cat > /srv/lab/ticket.txt <<'EOF'
[요청] 결제 로그 앱(/srv/lab/send.sh, 설정 /srv/lab/producer.properties)을 고쳐 주세요. 어제 보낸 결제 로그 80건이 이미 paylog 토픽에 있습니다.
1. 결제 로그는 잃으면 안 됩니다. 브로커가 모든 동기화 복제본(ISR)에 쓴 뒤에야 확인을 받도록 해 주세요.
2. 양이 많아 설정 파일에 compression.type=gzip 을 넣어 두었는데, 디스크 사용량이 줄지 않습니다. 앞으로 보내는 배치가 실제로 gzip 으로 압축되게 해 주세요.
고친 앱으로 오늘 보낼 /srv/lab/pending.txt 를 한 번만 보내 주세요(어제 것은 다시 보내지 않습니다).
EOF
''', files=[('/srv/lab/producer.properties', PROP5), ('/srv/lab/send.sh', SEND5)])


b = SetBuilder(1500, '진짜 Kafka 기초 손연습 3: 헤더 붙여 보내기, 메시지 시각 읽기와 브로커 시각, 기본값과 덮어쓴 설정 구분, 그룹 상태 보고 정리하기, 설정대로 압축되지 않는 프로듀서',
               '실습마다 진짜 Kafka 3.9 브로커를 띄웁니다. 메시지에 헤더를 붙여 보내고, 메시지에 찍힌 시각을 읽고 브로커가 받은 시각으로 바꾸고, 토픽 설정에서 따로 건 값과 브로커에서 온 값을 가려내고, '
               '그룹 상태(Empty·Stable)를 보고 안 쓰는 그룹만 지우고, 설정 파일대로 압축되지 않는 프로듀서 앱을 세그먼트 파일로 확인해 고칩니다. 문제를 열 때 터미널이 열리기까지 15~40초 걸립니다.',
               'linux-kafka', '메시지 큐', 147, 131, '📨',
               [{"title": "Apache Kafka: Producer configs (acks, compression.type)", "url": "https://kafka.apache.org/documentation/#producerconfigs"},
                {"title": "Apache Kafka: Topic configs (message.timestamp.type)", "url": "https://kafka.apache.org/documentation/#topicconfigs_message.timestamp.type"},
                {"title": "Apache Kafka: Updating broker configs (config sources)", "url": "https://kafka.apache.org/documentation/#dynamicbrokerconfigs"},
                {"title": "Apache Kafka: Managing consumer groups", "url": "https://kafka.apache.org/documentation/#basic_ops_consumer_group"},
                {"title": "Apache Kafka: Message format (record batch, headers)", "url": "https://kafka.apache.org/documentation/#messageformat"}], 1500)
b.use_case = '실제 Kafka 에서 메시지 헤더·시각을 다루고, 설정이 어디서 왔는지 가려내고, 안 쓰는 그룹을 안전하게 정리하고, 프로듀서 설정이 실제로 적용됐는지 디스크의 배치로 확인할 수 있어요.'

# 1
b.nt('추적번호를 헤더에 붙여 보내기',
     f'일괄 가져오기 작업이 보낼 주문이 `{L}/pending.txt` 에 있습니다. 줄마다 `추적번호 주문` 입니다(빈칸 하나로 나뉨).\n\n'
     '토픽 `imports` 에 줄마다 메시지 하나를 보내세요.\n'
     '- 메시지 **값**은 주문(둘째 칸)만, 키는 붙이지 않습니다.\n'
     '- 메시지마다 **헤더** 두 개를 붙입니다: `trace-id` = 그 줄의 추적번호, `source` = `batch-import`\n'
     '- 줄마다 한 번씩만 보냅니다(잘못 보냈으면 문제를 다시 열어 처음부터 하세요).\n\n'
     '헤더는 값과 따로 실리는 `이름:값` 꼬리표라서, 값을 바꾸지 않고도 추적·출처 같은 정보를 함께 보낼 수 있습니다. '
     '콘솔 프로듀서가 한 줄에서 헤더를 읽는 꼴은 `kafka-console-producer.sh --help` 의 `--property` 설명(Default parsing pattern)에 있고, '
     '보낸 헤더는 콘솔 컨슈머에 `--property print.headers=true` 를 붙여 봅니다. ' + TMO + ' ' + WAIT.format(s=15),
     '헤더를 읽게 하는 속성을 켜면 한 줄을 "헤더 묶음, 구분 문자, 값" 으로 나눕니다. 헤더 여럿과 이름·값을 나누는 문자는 기본값을 그대로 쓰면 됩니다. pending.txt 를 그 꼴로 바꿔 넣으세요.',
     f"head -3 {L}/pending.txt\n"
     f"awk '{{printf \"trace-id:%s,source:batch-import\\t%s\\n\", $1, $2}}' {L}/pending.txt | kafka-console-producer.sh {B} --topic imports --property parse.headers=true\n"
     f"kafka-console-consumer.sh {B} --topic imports --from-beginning --property print.headers=true --timeout-ms 5000\n\n"
     "# parse.headers=true 의 기본 꼴은 '이름:값,이름:값<탭>메시지 값' 이다(헤더끼리 쉼표, 이름과 값은 콜론, 헤더와 값 사이는 탭).\n"
     "# 헤더 없이 보낸 메시지는 print.headers 에 NO_HEADERS 로 찍힌다. 같은 줄을 두 번 보내면 메시지도 두 개가 된다",
     S1,
     [chk('주문마다 메시지가 하나씩 들어갔다',
          'rm -f /var/tmp/.lab_got; N=$(cat /var/tmp/.lab_n); '
          f'[ "$(kafka-get-offsets.sh {B} --topic imports 2>/dev/null | awk -F: \'{{s += $3}} END {{print s + 0}}\')" = "$N" ] && '
          f'kafka-console-consumer.sh {B} --topic imports --from-beginning --property print.headers=true --max-messages $N --timeout-ms 4000 2>/dev/null > /var/tmp/.lab_got.tmp && '
          '[ "$(awk -F \'\\t\' \'{print $NF}\' /var/tmp/.lab_got.tmp | sort)" = "$(cat /var/tmp/.lab_vals)" ] && mv /var/tmp/.lab_got.tmp /var/tmp/.lab_got'),
      chk('메시지마다 요청한 헤더 두 개가 붙어 있다',
          '[ -s /var/tmp/.lab_got ] && [ "$(awk -F \'\\t\' \'NF == 2 {n = split($1, h, ","); t = ""; s = ""; for (i = 1; i <= n; i++) {split(h[i], kv, ":"); if (kv[1] == "trace-id") t = kv[2]; if (kv[1] == "source") s = kv[2]} print t, s, n, $2}\' /var/tmp/.lab_got | sort)" = "$(cat /var/tmp/.lab_exp)" ]')])

# 2
b.nt('메시지에 찍힌 시각 읽고 브로커 시각으로 바꾸기',
     f'`{L}/ticket.txt` 의 감사팀 요청 두 가지를 처리하세요. 토픽 `audit` 은 파티션 하나이고, 이벤트가 세 묶음으로 몇 초씩 떨어져 들어왔습니다.\n\n'
     '- Kafka 메시지마다 시각(밀리초)이 하나 붙습니다. 콘솔 컨슈머에 `--property print.timestamp=true` 를 붙이면 줄 앞에 `시각종류:밀리초` 로 찍힙니다.\n'
     '- 시각 종류는 토픽 설정으로 정합니다. 앱(프로듀서)이 메시지를 만들 때 정한 시각을 쓸지, 브로커가 받아 로그에 붙인 시각으로 덮어쓸지 고를 수 있습니다. '
     '토픽 설정 보기·바꾸기: `kafka-configs.sh --bootstrap-server localhost:9092 --entity-type topics --entity-name 토픽 --describe --all`, `kafka-configs.sh … --alter --add-config 이름=값`\n\n'
     '채점은 `audit` 에 새 메시지를 하나 보내 어떤 시각이 찍히는지 봅니다. ' + TMO + ' ' + WAIT.format(s=20),
     '`--describe --all` 에서 이름에 timestamp 가 든 설정을 찾아 보세요. 값으로 쓸 수 있는 것은 두 가지이고, 지금 값이 아닌 쪽이 "브로커가 기록한 시각" 입니다.',
     f"cat {L}/ticket.txt\n"
     f"kafka-console-consumer.sh {B} --topic audit --from-beginning --property print.timestamp=true --timeout-ms 5000 | grep \"$(grep -o 'evt-[0-9-]*' {L}/ticket.txt)\"\n"
     f"kafka-console-consumer.sh {B} --topic audit --from-beginning --property print.timestamp=true --timeout-ms 5000 2>/dev/null | awk -F '\\t' -v v=$(grep -o 'evt-[0-9-]*' {L}/ticket.txt) '$2 == v {{sub(\"CreateTime:\", \"\", $1); print $1}}' > /tmp/ts.txt; cat /tmp/ts.txt\n"
     f"kafka-configs.sh {B} --entity-type topics --entity-name audit --alter --add-config message.timestamp.type=LogAppendTime\n"
     f"echo test | kafka-console-producer.sh {B} --topic audit; kafka-console-consumer.sh {B} --topic audit --from-beginning --property print.timestamp=true --timeout-ms 5000 | tail -2\n\n"
     "# 기본(CreateTime)은 프로듀서가 메시지를 만들 때의 시각이라 앱 서버 시계가 틀리면 그대로 틀린다. LogAppendTime 은 브로커가 로그에 붙일 때 시각으로 덮어쓴다.\n"
     "# 토픽에 따로 걸면 그 토픽만 바뀐다(브로커 전체 기본값은 log.message.timestamp.type). 바꾸기 전에 쓴 메시지의 시각은 그대로 남는다",
     S2,
     [chk('/tmp/ts.txt 의 시각이 그 이벤트에 찍힌 시각이다', same('/tmp/ts.txt', '.lab_ts')),
      chk('audit 토픽만 바뀌고 orders 는 그대로다',
          f'kafka-configs.sh {B} --entity-type topics --describe --all 2>/dev/null | '
          'awk \'/^All configs for topic/ {t = $5} /^  message.timestamp.type=/ {split($1, a, "="); print t, a[2]}\' | grep -E "^(audit|orders) " | sort | tr "\\n" " " | grep -qx "audit LogAppendTime orders CreateTime "'),
      chk('audit 에 새로 쓴 메시지에 브로커가 받은 시각이 찍힌다',
          'p="probe-$(date +%s%N)"; '
          f'echo "$p" | kafka-console-producer.sh {B} --topic audit >/dev/null 2>&1 && '
          f'N=$(kafka-get-offsets.sh {B} --topic audit 2>/dev/null | awk -F: \'{{s += $3}} END {{print s + 0}}\') && '
          f'kafka-console-consumer.sh {B} --topic audit --from-beginning --property print.timestamp=true --max-messages $N --timeout-ms 4000 2>/dev/null | '
          'awk -F \'\\t\' -v p="$p" \'$2 == p && $1 ~ /^LogAppendTime:[0-9]+$/ {f = 1} END {exit !f}\'')])

# 3
b.nt('따로 건 토픽 설정과 브로커에서 온 값 가려내기',
     '토픽 `events` 를 넘겨받았습니다. 어떤 설정을 이 토픽에만 따로 걸어 두었는지, 그리고 지금 실제로 몇 바이트짜리 메시지까지 받는지 정리하려고 합니다.\n\n'
     '1. `events` 에 **토픽 설정으로 따로 건(덮어쓴) 설정의 이름**만 한 줄에 하나씩 `/tmp/overrides.txt` 에 쓰세요(값은 빼고 이름만).\n'
     '2. `events` 가 지금 받는 메시지 한 건의 최대 크기(`max.message.bytes`, 바이트)를 숫자만 `/tmp/max.txt` 에 쓰세요.\n\n'
     '토픽 설정은 `kafka-configs.sh --bootstrap-server localhost:9092 --entity-type topics --entity-name events --describe` 로 봅니다. '
     '여기에 `--all` 을 붙이면 따로 걸지 않은 설정까지 모두, 값이 어디서 왔는지(`synonyms={출처:이름=값, …}`)와 함께 나옵니다. '
     '출처는 토픽에 건 값(`DYNAMIC_TOPIC_CONFIG`), 브로커 설정 파일의 값(`STATIC_BROKER_CONFIG`), Kafka 기본값(`DEFAULT_CONFIG`) 등이고, 앞에 있는 것이 이깁니다. '
     '설정은 바꾸지 않습니다. ' + WAIT.format(s=15),
     '`--all` 없이 본 목록과 `--all` 로 본 목록의 차이를 보세요. 크기 한도는 기본값 1048588 이 아닐 수 있습니다. 브로커 설정 파일(`/etc/kafka-lab/server.properties`)에서 온 값이 있는지 synonyms 를 읽어 보세요.',
     f"kafka-configs.sh {B} --entity-type topics --entity-name events --describe\n"
     f"kafka-configs.sh {B} --entity-type topics --entity-name events --describe | grep -o '^  [a-z.]*' | tr -d ' ' > /tmp/overrides.txt; cat /tmp/overrides.txt\n"
     f"kafka-configs.sh {B} --entity-type topics --entity-name events --describe --all | grep 'max.message.bytes'\n"
     f"kafka-configs.sh {B} --entity-type topics --entity-name events --describe --all | sed -n 's/^  max.message.bytes=\\([0-9]*\\) .*/\\1/p' > /tmp/max.txt; cat /tmp/max.txt\n\n"
     "# --describe 는 토픽에 따로 건 값(DYNAMIC_TOPIC_CONFIG)만 보여 주므로, 보이지 않는 설정이 Kafka 기본값이라고 단정하면 틀린다.\n"
     "# --all 의 synonyms 는 이 값을 정한 곳을 우선순위대로 보여 준다. 여기서는 브로커 server.properties 의 message.max.bytes 가 토픽의 max.message.bytes 가 된다",
     S3,
     [chk('/tmp/overrides.txt 의 이름이 events 에 따로 건 설정과 같다',
          '[ -s /var/tmp/.lab_over ] && [ -f /tmp/overrides.txt ] && [ "$(tr -d " \\r\\t" < /tmp/overrides.txt | grep . | sort)" = "$(cat /var/tmp/.lab_over)" ]'),
      chk('/tmp/max.txt 가 events 에 지금 적용되는 크기 한도다', same('/tmp/max.txt', '.lab_max'))])

# 4
b.nt('그룹 상태를 보고 안 쓰는 그룹만 지우기',
     f'`{L}/ticket.txt` 의 정리 요청을 처리하세요. 컨슈머 그룹이 다섯 개 있고, 그중 몇 개는 지금 이 서버에서 컨슈머가 붙어 읽고 있습니다.\n\n'
     '- 그룹 목록: `kafka-consumer-groups.sh --bootstrap-server localhost:9092 --list`. 여기에 `--state` 를 붙이면 그룹마다 상태가 나옵니다. '
     '`Stable` 은 멤버(컨슈머)가 붙어 파티션을 나눠 가진 상태, `Empty` 는 멤버 없이 커밋한 위치만 남은 상태입니다.\n'
     '- 한 그룹의 상태와 멤버 수: `kafka-consumer-groups.sh … --describe --group 그룹 --state`\n'
     '- 그룹 지우기: `kafka-consumer-groups.sh … --delete --group 그룹1 --group 그룹2` (그 그룹이 커밋한 위치도 함께 지워집니다)\n\n'
     '컨슈머 프로세스를 끄거나 다시 띄우지 마세요. ' + WAIT.format(s=35),
     '먼저 상태를 보고 지울 그룹을 고르세요. 멤버가 있는 그룹을 지우려 하면 브로커가 거부합니다. 요청서에 남기라고 한 그룹도 상태로는 지울 수 있어 보이니 빼야 합니다.',
     f"cat {L}/ticket.txt\n"
     f"kafka-consumer-groups.sh {B} --list --state\n"
     f"kafka-consumer-groups.sh {B} --list --state | awk '$2 == \"Empty\" && $1 != \"settle-nightly\" {{print \"--group \" $1}}' | xargs kafka-consumer-groups.sh {B} --delete\n"
     f"kafka-consumer-groups.sh {B} --list --state\n\n"
     "# Empty 는 지금 붙은 컨슈머가 없을 뿐 위치는 남아 있는 그룹이다. 지우면 그 위치가 사라져, 다음에 그 그룹으로 붙으면 auto.offset.reset 대로 처음이나 끝에서 시작한다.\n"
     "# 그래서 밤에만 도는 배치처럼 낮에 비어 있는 그룹은 지우면 안 된다. Stable(멤버 있음) 그룹은 --delete 가 거부한다",
     S4,
     [chk('남아야 할 그룹만 남았다',
          f'[ -s /var/tmp/.lab_left ] && [ "$(kafka-consumer-groups.sh {B} --list 2>/dev/null | grep . | sort)" = "$(cat /var/tmp/.lab_left)" ]'),
      chk('돌던 서비스는 그대로 돌고 settle-nightly 의 위치도 그대로다',
          'for g in $(cat /var/tmp/.lab_run); do p=$(cat /var/tmp/.lab_pid_$g) && kill -0 $p 2>/dev/null && [ "$(sed \'s/.*) //\' /proc/$p/stat | cut -c1)" != Z ] || exit 1; done; '
          f'[ "$(kafka-consumer-groups.sh {B} --list --state 2>/dev/null | awk \'$2 == "Stable" {{print $1}}\' | sort)" = "$(cat /var/tmp/.lab_run)" ] && '
          f'[ "$(kafka-consumer-groups.sh {B} --describe --group settle-nightly 2>/dev/null | awk \'$1 == "settle-nightly" {{print $3, $4}}\' | sort)" = "$(cat /var/tmp/.lab_keep)" ]')])

# 5
b.nt('설정 파일대로 압축되지 않는 결제 로그 앱 고치기',
     f'`{L}/ticket.txt` 의 요청을 처리하세요. 결제 로그 앱 `{L}/send.sh` 는 콘솔 프로듀서에 설정 파일 `{L}/producer.properties` 를 주어 보냅니다.\n\n'
     '- 브로커가 디스크에 쓴 배치는 직접 열어 볼 수 있습니다. `kafka-dump-log.sh --files /var/lib/kafka/paylog-0/00000000000000000000.log` 는 배치마다 한 줄씩 '
     '`count`(메시지 수), `compresscodec`(압축 방식), `producerId` 를 보여 줍니다. 파일 여럿은 쉼표로 잇습니다.\n'
     '- 앱 스크립트와 설정 파일 어느 쪽을 고쳐도 됩니다. 프로듀서 설정은 [Producer configs](https://kafka.apache.org/documentation/#producerconfigs), 콘솔 프로듀서 옵션은 `kafka-console-producer.sh --help` 에 있습니다.\n\n'
     '채점은 어제 배치 뒤에 새로 쓴 배치만 봅니다. 잘못 보냈으면 문제를 다시 열어 처음부터 하세요. ' + WAIT.format(s=20),
     '먼저 어제 배치를 dump-log 로 보세요. 설정 파일에 gzip 이 있는데 다르게 찍힌다면, 콘솔 프로듀서가 압축을 자기 옵션 값으로 정하고 있다는 뜻입니다(`--help` 에서 compression 을 찾아 보세요). '
     '확인 시점 설정(acks)이 all 이면 Kafka 3 이후 기본으로 멱등 프로듀서가 켜져 배치마다 producerId 가 붙습니다(0·1 이면 -1).',
     f"cat {L}/ticket.txt {L}/producer.properties {L}/send.sh\n"
     "kafka-dump-log.sh --files /var/lib/kafka/paylog-0/00000000000000000000.log | grep -o 'count: [0-9]*\\|producerId: [-0-9]*\\|compresscodec: [a-z]*' | paste - - -\n"
     f"sed -i 's/^acks=.*/acks=all/' {L}/producer.properties\n"
     f"sed -i 's|--producer.config|--compression-codec gzip --producer.config|' {L}/send.sh\n"
     f"sh {L}/send.sh {L}/pending.txt\n"
     "kafka-dump-log.sh --files \"$(ls /var/lib/kafka/paylog-*/*.log | paste -sd, -)\" | grep -o 'count: [0-9]*\\|producerId: [-0-9]*\\|compresscodec: [a-z]*' | paste - - -\n\n"
     "# 콘솔 프로듀서는 압축을 자기 옵션 --compression-codec(주지 않으면 none)으로 정해 설정 파일의 compression.type 을 덮는다(이 이미지에서 확인). 설정은 디스크의 배치로 확인한다.\n"
     "# acks=0 은 확인을 기다리지 않아 실패해도 모른다. acks=all 은 ISR 모두가 받은 뒤 확인하고 멱등 프로듀서가 켜져 producerId 가 붙는다\n"
     "# 토픽에 compression.type=gzip 을 걸어도 통과한다(브로커가 gzip 으로 다시 압축해 쓴다). 다만 브로커가 압축하느라 CPU 를 쓰고 네트워크로는 압축 안 된 채 오가므로, 보통은 프로듀서에서 압축한다",
     S5,
     [chk('어제 것과 오늘 것이 한 번씩 모두 들어갔다',
          'N=$(cat /var/tmp/.lab_n); '
          f'[ "$(kafka-get-offsets.sh {B} --topic paylog 2>/dev/null | awk -F: \'{{s += $3}} END {{print s + 0}}\')" = "$N" ] && '
          f'kafka-console-consumer.sh {B} --topic paylog --from-beginning --max-messages $N --timeout-ms 4000 2>/dev/null > /var/tmp/.lab_got; '
          'r=1; [ "$(sort /var/tmp/.lab_got)" = "$(cat /var/tmp/.lab_exp)" ] && r=0; rm -f /var/tmp/.lab_got; exit $r'),
      chk('새로 쓴 배치가 모두 gzip 이고 모든 ISR 확인을 받는 프로듀서가 썼다',
          'kafka-dump-log.sh --files "$(ls /var/lib/kafka/paylog-*/*.log | paste -sd, -)" 2>/dev/null | '
          'awk -v E="$(cat /var/tmp/.lab_end)" \'BEGIN {n = split(E, a, " "); for (i = 1; i < n; i += 2) lim[a[i]] = a[i + 1]} '
          '/^Dumping/ {match($2, /paylog-[0-9]+/); p = substr($2, RSTART + 7, RLENGTH - 7)} '
          '/^baseOffset:/ && p != "" && $2 + 0 >= lim[p] + 0 {k++; if ($0 !~ /compresscodec: gzip/ || $0 ~ /producerId: -1 /) bad = 1} END {exit bad || k == 0}\'')])

b.choice('브로커 시각으로 바꾼 뒤 옛 메시지의 시각',
         '토픽에 메시지 1,000건이 들어 있는 상태에서 `message.timestamp.type` 을 `CreateTime` 에서 `LogAppendTime` 으로 바꿨습니다. '
         '그 뒤 콘솔 컨슈머에 `--property print.timestamp=true` 를 붙여 처음부터 읽으면, 바꾸기 전에 들어온 1,000건의 시각은 어떻게 보일까요?',
         '설정을 바꾼다고 브로커가 이미 디스크에 쓴 세그먼트를 다시 쓰지는 않습니다. 시각 종류는 배치마다 함께 기록됩니다.',
         ['처음 찍힌 CreateTime 그대로 보이고, 바꾼 뒤에 쓴 메시지부터 LogAppendTime 이 찍힌다',
          '브로커가 기존 세그먼트를 곧바로 다시 써서 1,000건도 모두 바꾼 시점의 LogAppendTime 으로 보인다',
          '옛 메시지는 시각을 잃어 -1 로 보이고, 바꾼 뒤에 쓴 메시지부터 LogAppendTime 이 찍힌다',
          '메시지가 남아 있는 토픽은 이 설정 변경이 거부되어 토픽을 새로 만들어야만 바꿀 수 있다'], 0,
         '시각 종류는 토픽 설정이지만, 실제 시각과 그 종류는 메시지 배치를 쓸 때 함께 기록됩니다. 설정을 바꾸면 그 뒤에 쓰는 배치부터 브로커가 받은 시각으로 덮어쓰고, '
         '이미 쓴 세그먼트는 다시 쓰지 않으므로 옛 메시지는 `CreateTime:` 으로 그대로 보입니다(이 이미지에서 직접 확인). 설정 변경은 메시지가 있어도 바로 적용되고, 옛 시각이 -1 로 바뀌지도 않습니다.')

b.fill('리더만 받으면 확인하는 acks',
       '이 프로듀서는 리더 복제본이 자기 로그에 쓰기만 하면 바로 확인을 받고, 팔로워가 복제할 때까지는 기다리지 않게 하려고 합니다. 빈칸을 고르세요.',
       '확인을 아예 기다리지 않는 값, ISR 모두를 기다리는 값, 그 사이에 있는 값이 있습니다.',
       'kafka-console-producer.sh --bootstrap-server localhost:9092 --topic clicks --producer-property acks={0}',
       ['1', '0', 'all', 'leader'], [0],
       '`acks=1` 은 리더가 자기 로그에 쓰면 확인을 보냅니다. 확인 직후 팔로워가 복제하기 전에 리더가 죽으면 그 메시지는 잃을 수 있습니다. '
       '`acks=0` 은 확인을 기다리지 않고, `acks=all`(-1)은 ISR 모두가 받은 뒤 확인합니다. `leader` 라는 값은 없습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''head -3 /srv/lab/pending.txt

# 기본 꼴은 '이름:값,이름:값<탭>메시지' 다. 줄 앞의 추적번호를 이 꼴로 바꾼다
sed -E 's/^([^ ]+) /trace-id:\\1,source:batch-import\\t/' /srv/lab/pending.txt > /tmp/headers.txt
head -3 /tmp/headers.txt
kafka-console-producer.sh --bootstrap-server localhost:9092 --topic imports --property parse.headers=true < /tmp/headers.txt
kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic imports --from-beginning --property print.headers=true --timeout-ms 5000

# parse.headers=true 의 기본 꼴은 '이름:값,이름:값<탭>메시지 값' 이다(헤더끼리 쉼표, 이름과 값은 콜론, 헤더와 값 사이는 탭).
# 헤더 없이 보낸 메시지는 print.headers 에 NO_HEADERS 로 찍힌다. 같은 줄을 두 번 보내면 메시지도 두 개가 된다''',
    2: EX + '''cat /srv/lab/ticket.txt

# 그 이벤트 줄의 CreateTime 뒤 숫자를 적는다
kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic audit --from-beginning --property print.timestamp=true --timeout-ms 5000 | grep -w evt-919-203
echo 1798023067930 > /tmp/ts.txt

# 이제부터 브로커가 받은 시각을 찍게 한다
kafka-configs.sh --bootstrap-server localhost:9092 --entity-type topics --entity-name audit --alter --add-config message.timestamp.type=LogAppendTime

# 하나 보내 보면 새 메시지에는 LogAppendTime 이 찍힌다
echo test | kafka-console-producer.sh --bootstrap-server localhost:9092 --topic audit
kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic audit --from-beginning --property print.timestamp=true --timeout-ms 5000 | tail -2

# 기본(CreateTime)은 프로듀서가 메시지를 만들 때의 시각이라 앱 서버 시계가 틀리면 그대로 틀린다. LogAppendTime 은 브로커가 로그에 붙일 때 시각으로 덮어쓴다.
# 토픽에 따로 걸면 그 토픽만 바뀐다(브로커 전체 기본값은 log.message.timestamp.type). 바꾸기 전에 쓴 메시지의 시각은 그대로 남는다''',
    3: EX + '''# 따로 건 설정만 나온다. = 앞의 이름을 적는다
kafka-configs.sh --bootstrap-server localhost:9092 --entity-type topics --entity-name events --describe
cat > /tmp/overrides.txt <<'EOF'
cleanup.policy
min.cleanable.dirty.ratio
segment.bytes
EOF

# 위에 없는 max.message.bytes 는 --all 로 본다. 맨 앞의 값이 지금 쓰이는 값이다
kafka-configs.sh --bootstrap-server localhost:9092 --entity-type topics --entity-name events --describe --all | grep max.message.bytes
echo 2032398 > /tmp/max.txt

# --describe 는 토픽에 따로 건 값(DYNAMIC_TOPIC_CONFIG)만 보여 주므로, 보이지 않는 설정이 Kafka 기본값이라고 단정하면 틀린다.
# --all 의 synonyms 는 이 값을 정한 곳을 우선순위대로 보여 준다. 여기서는 브로커 server.properties 의 message.max.bytes 가 토픽의 max.message.bytes 가 된다''',
    4: EX + '''cat /srv/lab/ticket.txt

# Empty 인 그룹 가운데, 남기라고 한 settle-nightly 를 뺀 것만 지운다
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --list --state
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --delete --group mailer --group thumbs
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --list --state

# Empty 는 지금 붙은 컨슈머가 없을 뿐 위치는 남아 있는 그룹이다. 지우면 그 위치가 사라져, 다음에 그 그룹으로 붙으면 auto.offset.reset 대로 처음이나 끝에서 시작한다.
# 그래서 밤에만 도는 배치처럼 낮에 비어 있는 그룹은 지우면 안 된다. Stable(멤버 있음) 그룹은 --delete 가 거부한다''',
    5: '''cat /srv/lab/ticket.txt /srv/lab/producer.properties /srv/lab/send.sh

# 어제 쓴 배치를 열어 보면 설정과 달리 compresscodec 이 none 이다. 어느 파티션에 들어갔는지 모르니 둘 다 연다
kafka-dump-log.sh --files /var/lib/kafka/paylog-0/00000000000000000000.log,/var/lib/kafka/paylog-1/00000000000000000000.log | grep -o 'compresscodec: [a-z]*'

# 모든 복제본이 받은 뒤 확인하게 한다
```edit /srv/lab/producer.properties
-acks=0
+acks=all
```

# 콘솔 프로듀서는 설정 파일의 compression.type 을 쓰지 않아 옵션으로 준다
```edit /srv/lab/send.sh
-kafka-console-producer.sh --bootstrap-server localhost:9092 --topic paylog --producer.config /srv/lab/producer.properties < "$1"
+kafka-console-producer.sh --bootstrap-server localhost:9092 --topic paylog --compression-codec gzip --producer.config /srv/lab/producer.properties < "$1"
```

# 꼭 고친 뒤에 한 번만 보낸다. 새로 생긴 배치는 gzip 이어야 한다
sh /srv/lab/send.sh /srv/lab/pending.txt; kafka-dump-log.sh --files /var/lib/kafka/paylog-0/00000000000000000000.log,/var/lib/kafka/paylog-1/00000000000000000000.log | grep -o 'compresscodec: [a-z]*'

# 콘솔 프로듀서는 압축을 자기 옵션 --compression-codec(주지 않으면 none)으로 정해 설정 파일의 compression.type 을 덮는다(이 이미지에서 확인). 설정은 디스크의 배치로 확인한다.
# acks=0 은 확인을 기다리지 않아 실패해도 모른다. acks=all 은 ISR 모두가 받은 뒤 확인하고 멱등 프로듀서가 켜져 producerId 가 붙는다
# 토픽에 compression.type=gzip 을 걸어도 통과한다(브로커가 gzip 으로 다시 압축해 쓴다). 다만 브로커가 압축하느라 CPU 를 쓰고 네트워크로는 압축 안 된 채 오가므로, 보통은 프로듀서에서 압축한다'''
}, no_run=[5])

if __name__ == '__main__':
    preview(b)
