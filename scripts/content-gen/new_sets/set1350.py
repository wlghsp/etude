import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1350: 메시지 큐 단원 147(메시지 큐 기초) 쉬운 실습 — 퀴즈 58(Kafka 와 CDC: 토픽·파티션부터 Debezium 흐름까지) 바로 뒤, 101·1203 앞에 둔다.
# 근거: 2026-12-16 Jiho "분야별로 실습 세트들의 빈틈 채우기 작업 하자 아직 공개안한 분야들이 빈틈 작업 한적은 없으니". 규칙(2026-12-02) "퀴즈로 배웠으면 실습을 해주는 구조".
#   퀴즈 58 에서 배운 토픽·파티션, 읽어도 사라지지 않는 로그, 파티션마다 따로인 offset, 컨슈머 그룹 배정을 진짜 브로커에서 손으로 해 본다.
#   단원 147 의 첫 Kafka 실습이라 쓰는 도구(kafka-topics·console-producer·console-consumer·consumer-groups·get-offsets)와 옵션은 문제 설명에서 모두 소개한다.
# 샌드박스 linux-kafka: 진짜 Apache Kafka 3.9.1(단일 노드 KRaft, docs/specs/spec_kafka_sandbox.md). 문제마다 setup 이 kafka-lab-start 로 새 브로커를 띄운다(약 7~8초).
#   setup·체크의 도구 호출은 5번 이하(한 번 약 1.6~2초)로 두어 터미널이 열리기까지 20초 안팎, 체크 하나와 채점 전체가 15초 안이다.
#   기대값은 setup 이 진짜 도구로 읽어 /var/tmp/.lab_* 에 둔다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다, 1209 와 같다).
# 이 이미지에서 확인한 것(3.9.1): 그룹에 커밋 오프셋이 있으면 console-consumer 의 --from-beginning 은 무시되고 커밋 위치부터 읽는다.
#   키 없이 한꺼번에 보낸 메시지는 한 파티션에 몰린다(스티키 파티셔너). 같은 그룹 컨슈머를 몇 초 간격으로 띄우면 먼저 뜬 쪽이 쌓인 메시지를 다 읽고,
#   뒤에 붙은 쪽은 리밸런싱으로 파티션 절반만 받는다(RangeAssignor 2/2). --timeout-ms 로 끝나면 표준 에러에 TimeoutException ERROR 가 찍힌다(정상).
#   빈 파티션도 그룹으로 읽으면 커밋 오프셋 0 이 남는다. 브로커는 auto.create.topics.enable 기본값(true), num.partitions=1 이다.
# 겹침 점검(분야 전체 실습 제목 + new_sets·migrations 를 kafka-topics --create, console-producer, parse.key, print.partition, --from-beginning,
#   --partition --offset, kafka-consumer-groups --describe/--members, 토픽 만들기·키·파티션·그룹·나눠 받기 로 grep):
#   89(퀴즈형 빈칸: --create 명령·lag 조회 명령, 출력 파일로 lag 합계·ISR), 1015(출력 파일: 노는 컨슈머·핫 파티션·되돌리기 건수), 1200·1204·1206·1207(출력 파일),
#   1209(진짜 Kafka: 커밋 없는 파티션의 lag, 있는 고객 키의 파티션을 찾아 같은 파티션에 새 주문 보내기, kafka-configs, 큰 메시지, 붙은 컨슈머 되돌리기, delete-records),
#   1203(Redis Stream: 같은 그룹은 나눠 받고 다른 그룹은 모두 받는다 — 도구가 달라 같은 상황이 아니다. Kafka 에서는 파티션 단위로 나뉘는 것을 본다), 1040·1208(Redis Stream).
#   겹치지 않게 1209 보다 기초이거나 다른 각도만 골랐다:
#   1 토픽을 파티션 N개로 만들기(직접 만들기는 어디에도 없다, 89:1 은 빈칸), 2 보내고 처음부터 다시 읽기(읽어도 남는다), 3 로그에 찍힌 파티션·오프셋으로 메시지 하나 꺼내기
#   (--partition --offset, offset 이 파티션마다 따로), 4 키를 붙여 직접 보내 키마다 한 파티션에 모이는 것 확인(1209:2 는 이미 있는 키의 파티션을 찾아 맞춰 보내기),
#   5 그룹이 위치를 기억해 --from-beginning 이 무시되는 것과 describe 의 LAG(1209:1 은 커밋 없는 파티션, 89:7 은 출력 파일 합계),
#   6 같은 그룹 두 컨슈머는 파티션을 나누고 다른 그룹은 모두 받기(진짜 --members 로 배정 확인, 1015:1 은 출력 파일의 노는 컨슈머).
# 학습자는 root. 채점은 dash. 토픽 이름·파티션 수·메시지·키·커밋 위치는 매번 바뀐다.

B = '--bootstrap-server localhost:9092'
L = '/srv/lab'
WAIT = '브로커는 `localhost:9092` 입니다. 문제를 열 때 진짜 브로커를 새로 띄우고 데이터를 넣느라 터미널이 열리기까지 {s}초쯤 걸리고, 도구는 자바 프로그램이라 한 번에 1~2초 걸립니다.'
TMO = '`--timeout-ms` 로 끝내면 마지막에 `ERROR ... TimeoutException` 과 `Processed a total of N messages` 가 표준 에러로 찍히는데, 더 읽을 메시지가 없어 끝났다는 뜻이니 걱정하지 않아도 됩니다.'


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


# 공통: 앞 문제에서 띄운 콘솔 컨슈머를 끄고, 브로커를 새로 띄운다(데이터는 kafka-lab-start 가 지운다)
COMMON = r'''set -e
cd /
pkill -f '[C]onsoleConsumer' 2>/dev/null || true
rm -rf /srv/lab /tmp/*.txt /tmp/*.csv /var/tmp/.lab_*; mkdir -p /srv/lab
kafka-lab-start >/dev/null
B="--bootstrap-server localhost:9092"
'''


def setup(body):
    script = COMMON + body
    return put('/var/tmp/.s.sh', script) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


def same(f, ans):
    return f'[ -s /var/tmp/{ans} ] && [ -f {f} ] && [ "$(tr -d "[:space:]" < {f})" = "$(cat /var/tmp/{ans})" ]'


# 콘솔 컨슈머를 2>&1 로 받아도 되게, 도구가 찍는 안내 줄은 빼고 비교한다
CLEAN = "grep -v -e '^\\[20' -e '^org\\.apache' -e '^Processed a total' -e '^[[:space:]]*at ' -e '^[[:space:]]*$'"


def same_set(f, ans):
    return f'[ -s /var/tmp/{ans} ] && [ -f {f} ] && [ "$({CLEAN} {f} | sort -u)" = "$(sort -u /var/tmp/{ans})" ]'


# 1: 요청서의 토픽을 파티션 N개로
S1 = setup(r'''T=$(shuf -n1 -e signup-events stock-updates delivery-status coupon-issued)
P=$(( 3 + RANDOM % 4 ))
echo "$T" > /var/tmp/.lab_topic; echo "$P" > /var/tmp/.lab_parts
cat > /srv/lab/request.txt <<EOF
[토픽 신청서]
토픽 이름   : $T
파티션 수   : $P
복제 수     : 1 (실습 브로커가 한 대뿐입니다)
메모        : 컨슈머를 최대 $P 개까지 나란히 붙여 처리할 예정
EOF
''')

# 2: 공지 토픽에 이미 메시지가 있고, 새 공지 두 줄을 보낸다
S2 = setup(r'''kafka-topics.sh $B --create --topic notices --partitions 2 >/dev/null 2>&1
S=$(( 100 + RANDOM % 900 )); M=$(( 5 + RANDOM % 5 ))
for i in $(seq 1 $M); do echo "n$i:notice-$S-$i 점검 안내 $(( RANDOM % 24 ))시"; done > /var/tmp/.lab_in
kafka-console-producer.sh $B --topic notices --property parse.key=true --property key.separator=: < /var/tmp/.lab_in >/dev/null 2>&1
cut -d: -f2- /var/tmp/.lab_in > /var/tmp/.lab_all; rm -f /var/tmp/.lab_in
printf 'notice-%s-%d 새 기능 출시\nnotice-%s-%d 휴무 안내\n' $S $(( M + 1 )) $S $(( M + 2 )) > /srv/lab/new.txt
cat /srv/lab/new.txt >> /var/tmp/.lab_all; cp /srv/lab/new.txt /var/tmp/.lab_new
echo $(( M + 2 )) > /var/tmp/.lab_total
[ "$(kafka-get-offsets.sh $B --topic notices 2>/dev/null | awk -F: '{s += $3} END {print s + 0}')" = "$M" ]
''')

# 3: 앱 로그에 처리 실패한 메시지의 파티션·오프셋이 찍혀 있다
S3 = setup(r'''P=$(( 3 + RANDOM % 2 ))
kafka-topics.sh $B --create --topic payments --partitions $P >/dev/null 2>&1
S=$(( 1000 + RANDOM % 9000 )); N=$(( 10 * P + RANDOM % 10 ))
seq 1 $N | awk -v s=$S 'BEGIN {srand()} {printf "cust-%d:{\"payment\":\"pay-%d-%d\",\"amount\":%d}\n", int(rand() * 40), s, $1, (int(rand() * 900) + 10) * 100}' \
  | kafka-console-producer.sh $B --topic payments --property parse.key=true --property key.separator=: >/dev/null 2>&1
for try in 1 2; do
  kafka-console-consumer.sh $B --topic payments --from-beginning --property print.partition=true --property print.offset=true --max-messages $N --timeout-ms 15000 2>/dev/null \
    | awk -F'\t' '{sub(/Partition:/, "", $1); sub(/Offset:/, "", $2); print $1, $2, $3}' > /var/tmp/.lab_rows
  [ "$(wc -l < /var/tmp/.lab_rows)" = "$N" ] && break
done
[ "$(wc -l < /var/tmp/.lab_rows)" = "$N" ] || { echo "payments: read $(wc -l < /var/tmp/.lab_rows) of $N" >&2; exit 1; }
# 메시지가 둘 이상인 파티션에서 오프셋 1 이상을 고른다(같은 번호가 대개 다른 파티션에도 있다)
set -- $(awk '{c[$1]++} END {for (p in c) if (c[p] >= 2) print p, c[p]}' /var/tmp/.lab_rows | shuf -n1)
FP=$1; O=$(( 1 + RANDOM % ($2 - 1) ))
awk -v p=$FP -v o=$O '$1 == p && $2 == o {print $3}' /var/tmp/.lab_rows | sed 's/.*"payment":"\([^"]*\)".*/\1/' > /var/tmp/.lab_failed
grep -qE '^pay-[0-9]+-[0-9]+$' /var/tmp/.lab_failed
{
  awk -v p=$FP -v o=$O 'NR % 3 == 0 && !($1 == p && $2 == o) {printf "2026-12-16T09:%02d:%02d INFO  processed record topic=payments partition=%d offset=%d\n", NR % 60, (NR * 7) % 60, $1, $2}' /var/tmp/.lab_rows
  echo "2026-12-16T09:41:07 ERROR failed to process record topic=payments partition=$FP offset=$O: java.lang.NumberFormatException: For input string: \"N/A\""
  echo "2026-12-16T09:41:07 WARN  skipping record, will continue with next offset"
} > /srv/lab/app.log
rm -f /var/tmp/.lab_rows
''')

# 4: 사용자 키를 붙여 클릭 기록을 보낸다
S4 = setup(r'''P=$(( 3 + RANDOM % 2 ))
kafka-topics.sh $B --create --topic clicks --partitions $P >/dev/null 2>&1
shuf -n4 -e alice bora chris dana erin feng gita hana ivan jun > /var/tmp/.lab_users
S=$(( 100 + RANDOM % 900 ))
for i in $(seq 1 16); do echo "$(sed -n "$(( (i - 1) % 4 + 1 ))p" /var/tmp/.lab_users):/page/$S-$i"; done | shuf > /srv/lab/clicks.txt
cp /srv/lab/clicks.txt /var/tmp/.lab_clicks
''')

# 5: 그룹 mailer 가 일부만 읽고 멈췄다
S5 = setup(r'''kafka-topics.sh $B --create --topic jobs --partitions 3 >/dev/null 2>&1
S=$(( 100 + RANDOM % 900 )); N=$(( 24 + RANDOM % 12 ))
seq 1 $N | awk -v s=$S 'BEGIN {srand()} {printf "u%d:mail-%d-%d\n", int(rand() * 50), s, $1}' \
  | kafka-console-producer.sh $B --topic jobs --property parse.key=true --property key.separator=: >/dev/null 2>&1
kafka-get-offsets.sh $B --topic jobs 2>/dev/null | grep '^jobs:' > /var/tmp/.lab_leo
[ "$(wc -l < /var/tmp/.lab_leo)" = 3 ]
: > /var/tmp/.lab_csv; total=0
while IFS=: read t p e; do
  if [ "$e" -gt 1 ]; then c=$(( 1 + RANDOM % (e - 1) )); else c=$e; fi
  echo "jobs,$p,$c" >> /var/tmp/.lab_csv; total=$(( total + e - c ))
done < /var/tmp/.lab_leo
[ $total -gt 0 ]
kafka-consumer-groups.sh $B --group mailer --reset-offsets --from-file /var/tmp/.lab_csv --execute >/dev/null 2>&1
for try in 1 2; do
  kafka-console-consumer.sh $B --topic jobs --from-beginning --property print.partition=true --property print.offset=true --max-messages $N --timeout-ms 15000 2>/dev/null \
    | awk -F'\t' 'NR == FNR {split($0, a, ","); c[a[2]] = a[3]; next} {sub(/Partition:/, "", $1); sub(/Offset:/, "", $2); if ($2 + 0 >= c[$1] + 0) print $3}' /var/tmp/.lab_csv - > /var/tmp/.lab_rest
  [ "$(wc -l < /var/tmp/.lab_rest)" = "$total" ] && break
done
[ "$(wc -l < /var/tmp/.lab_rest)" = "$total" ] || { echo "jobs: rest $(wc -l < /var/tmp/.lab_rest) of $total" >&2; exit 1; }
echo $total > /var/tmp/.lab_lag; rm -f /var/tmp/.lab_csv /var/tmp/.lab_leo
''')

# 6: 파티션 4개 토픽. 배송 그룹 컨슈머 둘, 분석 그룹 하나
S6 = setup(r'''kafka-topics.sh $B --create --topic shipments --partitions 4 >/dev/null 2>&1
S=$(( 100 + RANDOM % 900 ))
seq 1 20 | awk -v s=$S '{printf "order-%d-%d:ship-%d-%d 출고\n", s, $1, s, $1}' > /var/tmp/.lab_in
kafka-console-producer.sh $B --topic shipments --property parse.key=true --property key.separator=: < /var/tmp/.lab_in >/dev/null 2>&1
seq 21 32 | awk -v s=$S '{printf "order-%d-%d:ship-%d-%d 출고\n", s, $1, s, $1}' > /srv/lab/new.txt
cat /var/tmp/.lab_in /srv/lab/new.txt | cut -d: -f2- > /var/tmp/.lab_all; rm -f /var/tmp/.lab_in
''')

b = SetBuilder(1350, '진짜 Kafka 첫 손연습: 토픽 만들기, 보내고 처음부터 다시 읽기, 파티션·오프셋으로 메시지 찾기, 키와 파티션, 그룹이 기억하는 위치, 나눠 받기와 모두 받기',
               '앞 퀴즈에서 배운 토픽·파티션·오프셋·컨슈머 그룹을 진짜 Apache Kafka 3.9 브로커(단일 노드)에서 손으로 해 봅니다. '
               '토픽을 만들고, 메시지를 보내고 읽고, 키가 같은 메시지가 한 파티션에 모이는 것과 그룹이 읽은 위치를 기억하는 것, 같은 그룹의 컨슈머가 파티션을 나눠 받는 것을 직접 확인합니다. '
               '문제를 열 때 브로커를 띄우고 데이터를 넣느라 터미널이 열리기까지 15~25초쯤 걸립니다.',
               'linux-kafka', '메시지 큐', 147, 107, '📨',
               [{"title": "Kafka 빠른 시작 (토픽 만들기, 보내기, 읽기)", "url": "https://kafka.apache.org/39/documentation/#quickstart"},
                {"title": "Kafka 소개: 토픽·파티션·오프셋", "url": "https://kafka.apache.org/39/documentation/#intro_concepts_and_terms"},
                {"title": "Kafka 운영: 컨슈머 그룹 보기", "url": "https://kafka.apache.org/39/documentation/#basic_ops_consumer_group"}], 1350)
b.use_case = '새 서비스가 쓸 토픽을 만들고, 메시지가 제대로 들어갔는지·어느 파티션에 갔는지 확인하고, 컨슈머 그룹이 어디까지 읽었는지 볼 때 바로 써요.'

# 1
b.nt('신청서대로 토픽 만들기',
     f'`{L}/request.txt` 는 새 서비스가 쓸 토픽 신청서입니다. 신청서의 이름과 파티션 수대로 토픽을 만드세요.\n\n'
     f'- 만들기: `kafka-topics.sh {B} --create --topic 이름 --partitions 개수`\n'
     f'- 목록: `kafka-topics.sh {B} --list`\n'
     f'- 자세히: `kafka-topics.sh {B} --describe --topic 이름` (첫 줄의 `PartitionCount`, 아래로 파티션마다 한 줄)\n\n'
     + WAIT.format(s=10),
     '신청서의 숫자를 그대로 옵션에 넣으면 됩니다. 만든 뒤 --describe 로 파티션 줄이 몇 개인지 세어 보세요. '
     '이 브로커는 없는 토픽에 메시지를 보내면 파티션 1개짜리 토픽을 저절로 만들어 버리니, 보내기 전에 먼저 만듭니다.',
     f"cat {L}/request.txt\nT=$(sed -n 's/^토픽 이름 *: *//p' {L}/request.txt); P=$(sed -n 's/^파티션 수 *: *//p' {L}/request.txt)\n"
     f"kafka-topics.sh {B} --create --topic $T --partitions $P\n"
     f"kafka-topics.sh {B} --list\nkafka-topics.sh {B} --describe --topic $T\n\n"
     "# 파티션 수는 같은 그룹에서 나란히 일할 수 있는 컨슈머 수의 상한이다(파티션 하나는 그룹 안에서 컨슈머 하나만 읽는다).\n"
     "# 파티션은 나중에 늘릴 수만 있고 줄일 수 없으며, 늘리면 키가 가는 파티션이 바뀐다. 그래서 처음에 예상 처리량에 맞춰 정한다.\n"
     "# 운영에서는 --replication-factor 3 처럼 복제 수도 정한다. 이 실습 브로커는 한 대라 1 만 된다",
     S1,
     [chk('신청서의 토픽이 있다',
          f'kafka-topics.sh {B} --describe --topic "$(cat /var/tmp/.lab_topic)" 2>/dev/null > /var/tmp/.lab_desc; '
          'grep -q "^Topic: $(cat /var/tmp/.lab_topic)[[:space:]]" /var/tmp/.lab_desc'),
      chk('파티션 수가 신청서와 같다',
          f'kafka-topics.sh {B} --describe --topic "$(cat /var/tmp/.lab_topic)" 2>/dev/null > /var/tmp/.lab_desc; '
          'grep -q "PartitionCount: $(cat /var/tmp/.lab_parts)[[:space:]]" /var/tmp/.lab_desc '
          '&& [ "$(grep -c "^[[:space:]]*Topic: .*Partition: " /var/tmp/.lab_desc)" = "$(cat /var/tmp/.lab_parts)" ]')])

# 2
b.nt('보내고 처음부터 다시 읽기',
     f'토픽 `notices` 에는 이미 공지 몇 건이 들어 있습니다. 다음을 하세요.\n\n'
     f'1. `{L}/new.txt` 의 새 공지 두 줄을 `notices` 에 보내세요. 한 줄이 메시지 하나가 됩니다. 한 번만 보내세요.\n'
     '2. 토픽에 있는 공지를 **처음부터 전부** 읽어 `/tmp/notices.txt` 에 저장하세요(한 줄에 메시지 하나, 순서는 상관없습니다).\n\n'
     f'- 보내기: `kafka-console-producer.sh {B} --topic 토픽 < 파일` 은 파일의 줄마다 메시지 하나를 보내고 끝납니다.\n'
     f'- 읽기: `kafka-console-consumer.sh {B} --topic 토픽 --from-beginning --timeout-ms 5000` 은 맨 앞부터 읽어 메시지 값을 한 줄씩 찍고, 5초 동안 새 메시지가 없으면 끝납니다.\n'
     f'- 들어간 수 보기: `kafka-get-offsets.sh {B} --topic 토픽` 은 파티션마다 `토픽:파티션:끝 오프셋` 을 찍습니다. 끝 오프셋을 더하면 지금까지 들어간 메시지 수입니다.\n\n'
     + TMO + ' ' + WAIT.format(s=15),
     '읽기 옵션에서 --from-beginning 을 빼면 "지금부터 들어올 메시지"만 기다립니다. 메시지는 읽어도 지워지지 않으니 몇 번이든 처음부터 다시 읽을 수 있습니다. '
     '`> 파일` 은 표준 출력만 저장하므로 끝날 때의 안내 줄은 파일에 들어가지 않습니다.',
     f"cat {L}/new.txt\nkafka-console-producer.sh {B} --topic notices < {L}/new.txt\n"
     f"kafka-console-consumer.sh {B} --topic notices --from-beginning --timeout-ms 5000 > /tmp/notices.txt\n"
     "cat /tmp/notices.txt\n"
     f"kafka-get-offsets.sh {B} --topic notices\n\n"
     "# 큐처럼 꺼내면 사라지는 것이 아니라, 브로커는 보관 기간(retention) 동안 메시지를 디스크에 남긴다. 읽는 쪽은 자기가 어디까지 읽었는지만 따로 기억한다.\n"
     "# 파티션이 둘 이상이면 처음부터 읽어도 파티션끼리의 순서는 섞여 나온다. 순서는 한 파티션 안에서만 지켜진다",
     S2,
     [chk('새 공지가 한 번씩 들어갔다',
          f'[ "$(kafka-get-offsets.sh {B} --topic notices 2>/dev/null | awk -F: \'{{s += $3}} END {{print s + 0}}\')" = "$(cat /var/tmp/.lab_total)" ] '
          f'&& kafka-console-consumer.sh {B} --topic notices --from-beginning --max-messages $(cat /var/tmp/.lab_total) --timeout-ms 6000 2>/dev/null > /var/tmp/.lab_got; '
          'r=1; [ "$(sort /var/tmp/.lab_got)" = "$(sort /var/tmp/.lab_all)" ] && r=0; rm -f /var/tmp/.lab_got; exit $r'),
      chk('저장한 파일에 모든 공지가 있다', same_set('/tmp/notices.txt', '.lab_all'))])

# 3
b.nt('로그에 찍힌 파티션·오프셋으로 메시지 꺼내기',
     f'결제 처리 앱이 메시지 하나를 처리하지 못하고 건너뛰었습니다. 앱 로그 `{L}/app.log` 의 ERROR 줄에 그 메시지의 토픽·파티션·오프셋이 있습니다. '
     '그 메시지를 토픽 `payments` 에서 꺼내 보고, 메시지 안의 결제 번호(`pay-` 로 시작하는 값)만 `/tmp/failed.txt` 에 쓰세요.\n\n'
     f'- 한 파티션의 정한 위치부터 읽기: `kafka-console-consumer.sh {B} --topic 토픽 --partition 번호 --offset 오프셋 --max-messages 1` '
     '(`--offset` 은 `--partition` 과 함께만 쓸 수 있고, `--max-messages 1` 은 하나만 읽고 끝냅니다)\n'
     f'- 줄마다 위치 함께 찍기: 읽기 명령에 `--property print.partition=true --property print.offset=true` 를 붙이면 `Partition:번호` `Offset:번호` 가 값 앞에 붙습니다.\n\n'
     + WAIT.format(s=20),
     '오프셋은 파티션마다 0 부터 따로 셉니다. 같은 오프셋 번호가 다른 파티션에도 있으니 파티션 번호까지 맞춰야 합니다.',
     f"grep ERROR {L}/app.log\nP=$(grep ERROR {L}/app.log | sed 's/.*partition=\\([0-9]*\\).*/\\1/'); O=$(grep ERROR {L}/app.log | sed 's/.*offset=\\([0-9]*\\).*/\\1/')\n"
     f"kafka-console-consumer.sh {B} --topic payments --partition $P --offset $O --max-messages 1 2>/dev/null\n"
     f"kafka-console-consumer.sh {B} --topic payments --partition $P --offset $O --max-messages 1 2>/dev/null | sed 's/.*\"payment\":\"\\([^\"]*\\)\".*/\\1/' > /tmp/failed.txt\n"
     "cat /tmp/failed.txt\n\n"
     "# (토픽, 파티션, 오프셋) 세 개가 모여야 메시지 하나가 정해진다. 오프셋만으로는 어느 파티션의 메시지인지 알 수 없다.\n"
     "# 처리하지 못한 메시지를 건너뛰면 그 기록은 로그의 위치로만 남는다. 다시 꺼내 볼 수 있는 것은 보관 기간 안일 때뿐이다",
     S3,
     [chk('결제 번호가 맞다', same('/tmp/failed.txt', '.lab_failed'))])

# 4
b.nt('키를 붙여 보내고 키마다 모인 파티션 적기',
     f'`{L}/clicks.txt` 는 사용자별 클릭 기록입니다. 한 줄이 `사용자:페이지` 꼴입니다. 사용자마다 클릭 순서가 지켜지도록 **사용자 이름을 키로** 붙여 토픽 `clicks` 에 보내세요(줄마다 메시지 하나, 값은 페이지, 한 번만).\n\n'
     '보낸 뒤 사용자마다 그 메시지들이 들어간 파티션 번호를 `/tmp/user_part.txt` 에 `사용자 파티션번호` 꼴로 한 줄씩 쓰세요(예: `alice 2`, 사용자 순서는 상관없습니다).\n\n'
     f'- 키 붙여 보내기: `kafka-console-producer.sh {B} --topic 토픽 --property parse.key=true --property key.separator=:` 는 줄마다 `:` 앞을 키, 뒤를 값으로 보냅니다.\n'
     f'- 키와 파티션 함께 읽기: `kafka-console-consumer.sh {B} --topic 토픽 --from-beginning --timeout-ms 5000 --property print.key=true --property print.partition=true` 는 줄마다 `Partition:번호`, 키, 값을 탭으로 나눠 찍습니다.\n\n'
     + TMO + ' ' + WAIT.format(s=10),
     'parse.key 를 빼고 보내면 `alice:/page/..` 줄 전체가 값이 되고 키는 null 입니다. 그러면 사용자와 상관없이 파티션이 정해집니다. '
     '읽은 결과를 사용자(키)별로 묶어 보면 한 사용자의 메시지가 모두 같은 파티션에 있을 것입니다.',
     f"head -3 {L}/clicks.txt\n"
     f"kafka-console-producer.sh {B} --topic clicks --property parse.key=true --property key.separator=: < {L}/clicks.txt\n"
     f"kafka-console-consumer.sh {B} --topic clicks --from-beginning --property print.key=true --property print.partition=true --timeout-ms 5000 2>/dev/null > /tmp/read.txt\n"
     "cat /tmp/read.txt\n"
     "awk -F'\\t' '{sub(/Partition:/, \"\", $1); print $2, $1}' /tmp/read.txt | sort -u > /tmp/user_part.txt\n"
     "cat /tmp/user_part.txt\n\n"
     "# 기본 파티셔너는 키의 해시를 파티션 수로 나눈 나머지로 파티션을 고른다. 키가 같으면 늘 같은 파티션이라 그 키의 순서가 지켜진다.\n"
     "# 사용자 수가 파티션 수보다 많으니 다른 사용자끼리 한 파티션을 나눠 쓸 수도 있고, 빈 파티션이 생길 수도 있다",
     S4,
     [chk('클릭 기록이 사용자 키를 달고 한 번씩 들어갔다',
          f'[ "$(kafka-get-offsets.sh {B} --topic clicks 2>/dev/null | awk -F: \'{{s += $3}} END {{print s + 0}}\')" = 16 ] '
          f'&& kafka-console-consumer.sh {B} --topic clicks --from-beginning --property print.key=true --property print.partition=true --max-messages 16 --timeout-ms 6000 2>/dev/null > /var/tmp/.lab_got '
          '&& [ "$(cut -f2- /var/tmp/.lab_got | tr "\\t" : | sort)" = "$(sort /var/tmp/.lab_clicks)" ]'),
      chk('사용자마다 적은 파티션이 실제와 같다',
          f'kafka-console-consumer.sh {B} --topic clicks --from-beginning --property print.key=true --property print.partition=true --max-messages 16 --timeout-ms 6000 2>/dev/null > /var/tmp/.lab_got; '
          '[ -f /tmp/user_part.txt ] && [ "$(awk -F\'\\t\' \'{sub(/Partition:/, "", $1); print $2, $1}\' /var/tmp/.lab_got | sort -u)" = "$(awk \'NF {print $1, $2}\' /tmp/user_part.txt | sort -u)" ] '
          '&& [ "$(awk \'NF\' /tmp/user_part.txt | wc -l)" = 4 ]')])

# 5
GRP = f'kafka-consumer-groups.sh {B} --describe --group mailer 2>/dev/null'
b.nt('그룹이 기억하는 위치와 밀린 양(LAG)',
     '메일 발송 서비스(컨슈머 그룹 `mailer`)가 토픽 `jobs` 를 읽다가 멈췄습니다. 그룹은 파티션마다 어디까지 읽었는지(커밋한 오프셋)를 브로커에 남겨 둡니다.\n\n'
     '1. 그룹 `mailer` 의 상태를 보고, 아직 읽지 않은 메시지 수(모든 파티션의 LAG 합)를 `/tmp/lag.txt` 에 숫자만 쓰세요.\n'
     '2. 그룹 `mailer` 로 `jobs` 를 읽어 밀린 메시지를 처리하세요. 이때 받은 메시지를 `/tmp/resumed.txt` 에 저장하세요. 다 읽고 나면 그룹의 LAG 이 모두 0 이어야 합니다.\n\n'
     f'- 그룹 보기: `kafka-consumer-groups.sh {B} --describe --group 그룹` 은 파티션마다 CURRENT-OFFSET(커밋한 위치), LOG-END-OFFSET(끝), LAG(그 차이)을 보여 줍니다.\n'
     f'- 그룹으로 읽기: 읽기 명령에 `--group 그룹` 을 붙이면 그 그룹 이름으로 읽고, 읽은 위치를 그룹에 커밋합니다. 예: `kafka-console-consumer.sh {B} --topic jobs --group mailer --timeout-ms 5000`\n\n'
     + TMO + ' ' + WAIT.format(s=20),
     '그룹이 이미 커밋한 위치가 있으면 --from-beginning 을 붙여도 처음부터가 아니라 커밋한 위치부터 읽습니다. 그래서 받은 메시지 수가 1번에서 센 LAG 과 같아야 합니다. '
     '그룹을 붙이지 않고 읽으면 그룹의 위치는 그대로라 LAG 이 줄지 않습니다.',
     f"kafka-consumer-groups.sh {B} --describe --group mailer\n"
     f"{GRP} | awk '$1 == \"mailer\" {{s += $6}} END {{print s}}' > /tmp/lag.txt\ncat /tmp/lag.txt\n"
     f"kafka-console-consumer.sh {B} --topic jobs --group mailer --from-beginning --timeout-ms 5000 > /tmp/resumed.txt\n"
     "wc -l /tmp/resumed.txt\n"
     f"kafka-consumer-groups.sh {B} --describe --group mailer\n\n"
     "# --from-beginning 은 그룹에 커밋한 위치가 없을 때만 쓰이는 시작점이다(auto.offset.reset=earliest). 커밋이 있으면 그 위치가 이긴다.\n"
     "# 그룹 위치를 일부러 앞으로 돌리려면 kafka-consumer-groups.sh --reset-offsets 를 쓴다(뒤 단원)",
     S5,
     [chk('/tmp/lag.txt 의 값이 맞다', same('/tmp/lag.txt', '.lab_lag')),
      chk('밀린 메시지만 받아 저장했다', same_set('/tmp/resumed.txt', '.lab_rest') + ' && [ "$(' + CLEAN + ' /tmp/resumed.txt | wc -l)" = "$(cat /var/tmp/.lab_lag)" ]'),
      chk('그룹 mailer 의 LAG 이 모두 0 이다',
          f'{GRP} | awk \'$1 == "mailer" && $2 == "jobs" {{c++; if ($4 + 0 != $5 + 0 || $4 == "-") bad = 1}} END {{exit !(c == 3 && !bad)}}\'')])

# 6
b.nt('같은 그룹은 나눠 받고, 다른 그룹은 모두 받기',
     '토픽 `shipments`(파티션 4개)에 출고 기록이 쌓여 있습니다. 배송 서비스는 컨슈머 두 개로 일을 나누고, 분석 서비스는 모든 기록을 따로 받으려 합니다. 이 순서대로 하세요.\n\n'
     '1. 그룹 `shipping` 으로 `shipments` 를 처음부터 읽는 컨슈머 **두 개**를 백그라운드로 띄워 **계속 돌게** 두세요. 하나는 받은 것을 `/tmp/ship-a.txt`, 다른 하나는 `/tmp/ship-b.txt` 에 저장합니다.\n'
     f'2. 두 컨슈머가 붙은 뒤 `{L}/new.txt` 의 새 출고 기록을 주문 번호(`:` 앞)를 키로 붙여 `shipments` 에 한 번 보내세요.\n'
     '3. 그룹 `analytics` 로 `shipments` 를 처음부터 끝까지 읽어 `/tmp/analytics.txt` 에 저장하세요(이 컨슈머는 다 읽고 끝나도 됩니다).\n\n'
     f'- 백그라운드로 띄우기: `kafka-console-consumer.sh {B} --topic shipments --group shipping --from-beginning > /tmp/ship-a.txt 2>/dev/null &` 처럼 끝에 `&` 를 붙입니다. 띄운 컨슈머는 `jobs` 로 보고, 그룹에 붙는 데 몇 초 걸립니다.\n'
     f'- 그룹에 붙은 컨슈머 보기: `kafka-consumer-groups.sh {B} --describe --group 그룹 --members` 는 컨슈머마다 맡은 파티션 수(#PARTITIONS)를 보여 줍니다.\n\n'
     + WAIT.format(s=15),
     '같은 그룹의 컨슈머끼리는 파티션을 나눠 맡으므로, 메시지 하나는 대체로 두 파일 가운데 한쪽에만 들어갑니다. 먼저 뜬 컨슈머가 쌓인 기록을 혼자 다 읽어도, 둘째가 붙은 뒤 보낸 새 기록은 맡은 파티션에 따라 갈라집니다. '
     '다른 그룹은 위치를 따로 기억하므로 shipping 이 읽은 것과 상관없이 처음부터 모두 받습니다.',
     f"kafka-console-consumer.sh {B} --topic shipments --group shipping --from-beginning > /tmp/ship-a.txt 2>/dev/null &\n"
     f"kafka-console-consumer.sh {B} --topic shipments --group shipping --from-beginning > /tmp/ship-b.txt 2>/dev/null &\n"
     "sleep 8\n"
     f"kafka-consumer-groups.sh {B} --describe --group shipping --members\n"
     f"kafka-console-producer.sh {B} --topic shipments --property parse.key=true --property key.separator=: < {L}/new.txt\n"
     "sleep 2\nwc -l /tmp/ship-a.txt /tmp/ship-b.txt\n"
     f"kafka-console-consumer.sh {B} --topic shipments --group analytics --from-beginning --timeout-ms 5000 > /tmp/analytics.txt\n"
     "wc -l /tmp/analytics.txt\n\n"
     "# 그룹 안에서 파티션 하나는 컨슈머 하나만 맡는다. 컨슈머가 붙거나 빠지면 리밸런싱으로 파티션을 다시 나눈다(파티션 4개, 컨슈머 2개면 2개씩).\n"
     "# 컨슈머를 파티션 수보다 많이 띄우면 남는 컨슈머는 파티션을 못 받고 논다. 그룹이 다르면 서로 영향 없이 같은 메시지를 각자 받는다",
     S6,
     [chk('그룹 shipping 에 컨슈머 둘이 붙어 파티션을 나눠 맡았다',
          f'kafka-consumer-groups.sh {B} --describe --group shipping --members 2>/dev/null '
          '| awk \'$1 == "shipping" && $2 != "-" {c++; s += $NF; if ($NF + 0 < 1) bad = 1} END {exit !(c == 2 && s == 4 && !bad)}\''),
      chk('두 배송 컨슈머가 받은 기록을 합치면 전체이고 둘 다 받은 것이 있다',
          '[ -s /tmp/ship-a.txt ] && [ -s /tmp/ship-b.txt ] && [ "$(cat /tmp/ship-a.txt /tmp/ship-b.txt | ' + CLEAN + ' | sort -u)" = "$(sort -u /var/tmp/.lab_all)" ]'),
      chk('그룹 analytics 가 모든 기록을 받았다',
          same_set('/tmp/analytics.txt', '.lab_all') + f' && kafka-consumer-groups.sh {B} --describe --group analytics 2>/dev/null '
          '| awk \'$1 == "analytics" && $2 == "shipments" {c++; if ($4 + 0 != $5 + 0 || $4 == "-") bad = 1} END {exit !(c == 4 && !bad)}\'')])

b.choice('그룹을 붙여 다시 읽었더니 아무것도 안 나온다',
         '어제 `kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic jobs --group report --from-beginning` 으로 `jobs` 를 끝까지 읽었습니다. '
         '오늘 새 메시지가 없는 상태에서 똑같은 명령을 다시 실행했더니 아무것도 나오지 않았습니다. 왜 그럴까요?',
         '--from-beginning 이 언제 쓰이는 시작점인지 떠올려 보세요.',
         ['그룹이 커밋한 위치부터 읽었고 그 뒤로 새 메시지가 없다',
          '어제 읽은 메시지는 읽는 순간 브로커에서 지워져서 남은 것이 없다',
          '--from-beginning 은 한 토픽에 하루 한 번만 쓸 수 있다',
          '같은 그룹 이름은 다시 쓸 수 없어 컨슈머가 그룹에 붙지 못했다'], 0,
         '그룹으로 읽으면 읽은 위치가 그룹에 커밋되고, 다음에 같은 그룹으로 읽으면 그 위치부터 이어 읽습니다. --from-beginning 은 그룹에 커밋한 위치가 없을 때만 쓰이는 시작점입니다. '
         '메시지는 읽어도 지워지지 않으므로 그룹 없이 읽거나 새 그룹 이름으로 읽으면 처음부터 다시 볼 수 있습니다.')

b.fill('키를 붙여 보내는 프로듀서 옵션',
       '`user42:login` 같은 줄을 키 `user42`, 값 `login` 인 메시지로 보내려 합니다. 빈칸을 고르세요.',
       '하나는 "줄에서 키를 읽어라", 다른 하나는 "키와 값을 가르는 글자"입니다.',
       'kafka-console-producer.sh --bootstrap-server localhost:9092 --topic logins --property {0}=true --property {1}=:',
       ['parse.key', 'key.separator', 'print.key', 'print.partition'], [0, 1],
       '`parse.key=true` 는 줄에서 키를 떼어 내게 하고, `key.separator` 는 키와 값을 가르는 글자입니다(기본은 탭). '
       '`print.key`·`print.partition` 은 컨슈머가 찍을 때 쓰는 속성이라 보내는 쪽에는 효과가 없습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /srv/lab/request.txt

# 신청서에 적힌 이름과 파티션 수를 그대로 넣는다
kafka-topics.sh --bootstrap-server localhost:9092 --create --topic coupon-issued --partitions 3
kafka-topics.sh --bootstrap-server localhost:9092 --list
kafka-topics.sh --bootstrap-server localhost:9092 --describe --topic coupon-issued

# 파티션 수는 같은 그룹에서 나란히 일할 수 있는 컨슈머 수의 상한이다(파티션 하나는 그룹 안에서 컨슈머 하나만 읽는다).
# 파티션은 나중에 늘릴 수만 있고 줄일 수 없으며, 늘리면 키가 가는 파티션이 바뀐다. 그래서 처음에 예상 처리량에 맞춰 정한다.
# 운영에서는 --replication-factor 3 처럼 복제 수도 정한다. 이 실습 브로커는 한 대라 1 만 된다''',
    3: EX + '''# ERROR 줄의 partition 과 offset 을 본다
grep ERROR /srv/lab/app.log

# 그 파티션의 그 오프셋에서 메시지 하나만 읽는다. payment 값이 결제 번호다
kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic payments --partition 0 --offset 2 --max-messages 1

echo 'pay-3195-13' > /tmp/failed.txt

# (토픽, 파티션, 오프셋) 세 개가 모여야 메시지 하나가 정해진다. 오프셋만으로는 어느 파티션의 메시지인지 알 수 없다.
# 처리하지 못한 메시지를 건너뛰면 그 기록은 로그의 위치로만 남는다. 다시 꺼내 볼 수 있는 것은 보관 기간 안일 때뿐이다''',
    4: EX + '''head -3 /srv/lab/clicks.txt
kafka-console-producer.sh --bootstrap-server localhost:9092 --topic clicks --property parse.key=true --property key.separator=: < /srv/lab/clicks.txt

# 파티션과 키만 남기고(cut), 같은 줄은 한 번만 보이게 한다(sort -u)
kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic clicks --from-beginning --property print.key=true --property print.partition=true --timeout-ms 5000 2>/dev/null | cut -f1,2 | sort -u

# 위에서 본 대로 '사용자 파티션번호' 로 적는다
cat > /tmp/user_part.txt <<'EOF'
bora 1
dana 0
feng 0
hana 0
EOF

# 기본 파티셔너는 키의 해시를 파티션 수로 나눈 나머지로 파티션을 고른다. 키가 같으면 늘 같은 파티션이라 그 키의 순서가 지켜진다.
# 사용자 수가 파티션 수보다 많으니 다른 사용자끼리 한 파티션을 나눠 쓸 수도 있고, 빈 파티션이 생길 수도 있다''',
    5: EX + '''# LAG 칸이 파티션마다 아직 읽지 않은 수다. 모두 더한다
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group mailer
echo $((6 + 1 + 5)) > /tmp/lag.txt

# 같은 그룹 이름으로 읽으면 멈춘 곳부터 이어 읽는다
kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic jobs --group mailer --timeout-ms 5000 > /tmp/resumed.txt
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group mailer

# --from-beginning 을 붙여도 결과는 같다. 이 옵션은 그룹에 커밋한 위치가 없을 때만 쓰이는 시작점이다(auto.offset.reset=earliest). 커밋이 있으면 그 위치가 이긴다.
# 그룹 위치를 일부러 앞으로 돌리려면 kafka-consumer-groups.sh --reset-offsets 를 쓴다(뒤 단원)'''
})

if __name__ == '__main__':
    preview(b)
