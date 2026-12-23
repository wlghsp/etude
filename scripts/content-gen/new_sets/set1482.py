import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1482: 메시지 큐 단원 148(Kafka 운영) 실습 — 진짜 Kafka 운영 손연습 2. 단원 148, 세트 1209 뒤에 둔다.
# 근거: 2026-12-18 조정자 지시. 1209(진짜)는 커밋 없는 파티션·키 파티션·토픽 설정 바꾸기·큰 메시지·shift-by 되돌리기·delete-records·dump-log 를 다뤘고,
#   1204 는 compaction·세그먼트 보관을 출력 파일로 계산했다. 이 세트는 진짜 브로커에서 정리(compaction·보관)가 실제로 일어나는 것을 보고, 1209 와 다른 오프셋 관리를 한다.
# 샌드박스 linux-kafka: 진짜 Apache Kafka 3.9.1(단일 노드 KRaft). setup 이 kafka-lab-start 에 정리 주기를 줄이는 브로커 설정을 넘긴다
#   (log.cleaner.backoff.ms=1000, log.retention.check.interval.ms=1000, log.initial.task.delay.ms=1000). 기본값이면 몇 분을 기다려야 한다.
#   1·2 는 앱 흉내(콘솔 프로듀서)가 6초마다 쓰고 있어 세그먼트가 실제로 닫힌다. 학습자에게는 실습용으로 segment.ms 를 짧게 두라고 안내한다.
# 이 이미지에서 확인한 것(3.9.1): 활성 세그먼트는 정리되지 않아 세그먼트가 닫혀야 compaction 이 돈다. tombstone(null 값)은 첫 정리 뒤에도 남고,
#   delete.retention.ms 가 지난 다음 정리에서 사라진다. console-producer 는 --property null.marker=NULL 로 null 값을 보낸다.
#   --to-datetime 은 시간대가 없으면 컨테이너 시간대(UTC)로 읽고 `+09:00` 을 붙일 수 있다. 그 시각 뒤 메시지가 없는 파티션은 끝으로 간다("Falling back to latest").
#   --delete-offsets 는 그룹이 붙어 있어도 구독하지 않는 토픽이면 되고, 구독 중인 토픽은 GroupSubscribedToTopicException 으로 거부된다.
# 비교한 세트: 67(퀴즈), 89·1015(출력 파일), 1204(출력 파일: compaction 뒤 남는 키·세그먼트 단위 보관·tombstone 을 바로 안 지우는 이유), 1209(위 목록),
#   1455:4(엉뚱한 토픽에 걸린 compact 를 delete 로 되돌리기), 1454·1200(장애). 겹치지 않게: 1 compact 로 바꾸고 활성 세그먼트를 닫아 실제로 정리되게 하기,
#   2 tombstone 으로 키 하나를 완전히 지우기(null.marker), 3 retention.bytes 로 세그먼트가 실제로 지워지고 남은 첫 오프셋 확인, 4 시간대가 다른 배포 시각으로
#   --to-datetime 되돌리기(한 토픽만), 5 붙어 있는 그룹에서 안 쓰는 토픽의 오프셋만 --delete-offsets. 객관식은 그 시각 뒤 메시지 없는 파티션, 빈칸은 --by-duration.
# 학습자는 root, 채점은 dash. 기대값은 setup 이 진짜 도구로 읽어 /var/tmp/.lab_* 에 둔다(위협 모델 안).

B = '--bootstrap-server localhost:9092'
L = '/srv/lab'
WAIT = '브로커는 `localhost:9092` 입니다. 문제를 열 때 진짜 브로커를 새로 띄우고 데이터를 넣느라 터미널이 열리기까지 {s}초쯤 걸리고, 도구는 자바 프로그램이라 한 번에 1~2초 걸립니다.'
FAST = '실습 브로커는 정리 작업을 1초마다 돌게 해 두었습니다(기본은 15초~5분).'


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


# 공통: 앞 문제의 앱·콘솔 도구를 끄고 브로커를 새로 띄운다(데이터는 kafka-lab-start 가 지운다)
COMMON = r'''set -e
cd /
pkill -f '^sh /srv/lab/app.sh' 2>/dev/null || true
pkill -f '[C]onsoleConsumer' 2>/dev/null || true
pkill -f '[C]onsoleProducer' 2>/dev/null || true
rm -rf /srv/lab /tmp/*.txt /var/tmp/.lab_*; mkdir -p /srv/lab
kafka-lab-start 'log.cleaner.backoff.ms=1000' 'log.retention.check.interval.ms=1000' 'log.initial.task.delay.ms=1000' >/dev/null
B="--bootstrap-server localhost:9092"
KV="--property parse.key=true --property key.separator=:"
'''


def setup(body, files=()):
    script = COMMON + ''.join(put(p, t) + '\n' for p, t in files) + body
    return put('/var/tmp/.s.sh', script) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


def same(f, ans):
    return f'[ -s /var/tmp/{ans} ] && [ -f {f} ] && [ "$(tr -d "[:space:]" < {f})" = "$(cat /var/tmp/{ans})" ]'


# 앱 흉내: 6초마다 키 하나의 새 값을 쓴다(쉬는 틈이 있어야 --timeout-ms 로 끝나는 읽기가 끝난다). 사용: sh /srv/lab/app.sh 토픽 키접두 키수
APP = '''#!/bin/sh
# 프로필 앱(흉내): 6초마다 프로필 하나를 고친다. 사용: sh /srv/lab/app.sh 토픽 키접두 키수
t=$1; p=$2; n=$3; i=0
while :; do
  i=$((i + 1)); echo "$p$((i % n + 1)):{\\"v\\":$i,\\"by\\":\\"app\\"}"; sleep 6
done | kafka-console-producer.sh --bootstrap-server localhost:9092 --topic "$t" --property parse.key=true --property key.separator=: > /dev/null 2>&1
'''
APPRUN = 'setsid nohup sh /srv/lab/app.sh {t} {p} {n} > /dev/null 2>&1 < /dev/null &\necho $! > /srv/lab/app.pid\n'
APPALIVE = 'kill -0 $(cat /srv/lab/app.pid) 2>/dev/null && pgrep -f "[C]onsoleProducer" > /dev/null'
READ = f'kafka-console-consumer.sh {B} --topic {{t}} --from-beginning --property print.key=true --timeout-ms 3000 2>/dev/null'

# 1: delete 정책 토픽에 프로필 변경 이력이 쌓였다
S1 = setup(r'''kafka-topics.sh $B --create --topic user-profile --partitions 1 >/dev/null 2>&1
seq 1 2000 | awk '{printf "user-%d:{\"v\":%d,\"by\":\"import\"}\n", $1 % 20 + 1, $1}' | kafka-console-producer.sh $B --topic user-profile $KV >/dev/null 2>&1
''' + APPRUN.format(t='user-profile', p='user-', n=20) + r'''sleep 2
''', [('/srv/lab/app.sh', APP)])

# 2: 이미 compact 인 토픽에서 한 사용자를 지워 달라는 요청
S2 = setup(r'''kafka-topics.sh $B --create --topic user-profile --partitions 1 --config cleanup.policy=compact --config segment.ms=3000 \
  --config min.cleanable.dirty.ratio=0.01 --config delete.retention.ms=2000 >/dev/null 2>&1
U="user-$(( 10000 + RANDOM % 90000 ))"
: > /var/tmp/.lab_static
for i in $(seq 1 12); do echo "member-$i" >> /var/tmp/.lab_static; done
{ for i in $(seq 1 12); do echo "member-$i:{\"name\":\"m$i\",\"v\":1}"; done
  for v in 1 2 3; do echo "$U:{\"name\":\"leaving\",\"v\":$v}"; done; } | kafka-console-producer.sh $B --topic user-profile $KV >/dev/null 2>&1
echo $U > /var/tmp/.lab_user
cat > /srv/lab/request.txt <<EOF
[개인정보 삭제 요청] 탈퇴한 회원 $U 의 프로필을 user-profile 토픽에서 지워 주세요.
다른 회원(member-1 ~ member-12, live-*) 의 프로필은 그대로 있어야 합니다.
EOF
''' + APPRUN.format(t='user-profile', p='live-', n=5) + r'''sleep 1
''', [('/srv/lab/app.sh', APP)])

# 3: 세그먼트 100KB 로 3MB 가 쌓인 클릭 토픽
S3 = setup(r'''kafka-topics.sh $B --create --topic clicks --partitions 1 --config segment.bytes=102400 >/dev/null 2>&1
seq 1 30000 | awk '{printf "{\"click\":%d,\"page\":\"/products/%d\",\"user\":\"u%d\",\"pad\":\"xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx\"}\n", $1, $1 % 977, $1 % 313}' \
  | kafka-console-producer.sh $B --topic clicks >/dev/null 2>&1
[ "$(kafka-get-offsets.sh $B --topic clicks 2>/dev/null | cut -d: -f3)" = 30000 ]
''')

# 4: 버그 배포 뒤의 결제 이벤트를 다시 정산한다. 배포 시각은 한국 시각으로 적혀 있다
S4 = setup(r'''kafka-topics.sh $B --create --topic payments --partitions 3 >/dev/null 2>&1
kafka-topics.sh $B --create --topic refunds --partitions 2 >/dev/null 2>&1
S=$RANDOM
seq 1 60 | awk -v s=$S '{printf "acct-%d:{\"pay\":\"%d-%d\",\"ver\":\"1.4\"}\n", $1 % 23, s, $1}' | kafka-console-producer.sh $B --topic payments $KV >/dev/null 2>&1
kafka-get-offsets.sh $B --topic payments 2>/dev/null | grep '^payments:' | awk -F: '{print $2, $3}' | sort > /var/tmp/.lab_want
[ "$(wc -l < /var/tmp/.lab_want)" = 3 ]
# 배포 시각 T: 앞 묶음이 끝난 뒤의 정각 초. 뒤 묶음은 T 보다 1초 넘게 뒤에 보낸다
T=$(( $(date +%s) + 2 ))
while [ "$(date +%s)" -le $(( T + 1 )) ]; do sleep 0.2; done
seq 61 100 | awk -v s=$S '{printf "acct-%d:{\"pay\":\"%d-%d\",\"ver\":\"1.5\"}\n", $1 % 7, s, $1}' | kafka-console-producer.sh $B --topic payments $KV >/dev/null 2>&1
seq 1 30 | awk '{printf "r-%d:{\"refund\":%d}\n", $1, $1}' | kafka-console-producer.sh $B --topic refunds $KV >/dev/null 2>&1
kafka-consumer-groups.sh $B --group settle --topic payments --reset-offsets --to-latest --execute >/dev/null 2>&1
kafka-get-offsets.sh $B --topic refunds 2>/dev/null | grep '^refunds:' | while IFS=: read t p e; do echo "refunds,$p,$(( 1 + RANDOM % (e > 1 ? e - 1 : 1) ))"; done > /var/tmp/.lab_csv
kafka-consumer-groups.sh $B --group settle --reset-offsets --from-file /var/tmp/.lab_csv --execute >/dev/null 2>&1
rm -f /var/tmp/.lab_csv
kafka-consumer-groups.sh $B --describe --group settle 2>/dev/null | awk '$1 == "settle" && $2 == "refunds" {print $3, $4}' | sort > /var/tmp/.lab_refunds
[ "$(wc -l < /var/tmp/.lab_refunds)" = 2 ]
# 이미지에 시간대 자료가 없어 TZ=Asia/Seoul 이 조용히 UTC 가 된다. 9시간을 직접 더한다
KST=$(date -u -d @$(( T + 32400 )) '+%Y-%m-%d %H:%M:%S')
cat > /srv/lab/incident.txt <<EOF
[장애 보고] 결제 정산기 1.5 배포에 버그가 있었습니다.
- 배포 시각: $KST (한국 시각, KST = UTC+9)
- 배포 시각 이후 정산된 결제(payments 토픽)는 모두 다시 정산해야 합니다. 그 전 결제는 다시 정산하면 이중 정산이 됩니다.
- 같은 그룹 settle 이 읽는 환불(refunds) 토픽은 버그와 무관하니 건드리지 마세요.
- 정산기는 지금 멈춰 있습니다(그룹에 붙은 컨슈머 없음).
EOF
''')

# 5: 그룹 ledger 가 orders 를 읽는 중이다. 예전에 읽던 orders-v1 의 오프셋이 남아 lag 경보가 울린다
S5 = setup(r'''kafka-topics.sh $B --create --topic orders --partitions 2 >/dev/null 2>&1
kafka-topics.sh $B --create --topic orders-v1 --partitions 2 >/dev/null 2>&1
seq 1 50 | awk '{printf "o-%d:{\"order\":%d}\n", $1, $1}' | kafka-console-producer.sh $B --topic orders-v1 $KV >/dev/null 2>&1
seq 1 30 | awk '{printf "o-%d:{\"order\":%d}\n", $1 + 1000, $1 + 1000}' | kafka-console-producer.sh $B --topic orders $KV >/dev/null 2>&1
kafka-get-offsets.sh $B --topic orders-v1 2>/dev/null | grep '^orders-v1:' | while IFS=: read t p e; do echo "orders-v1,$p,$(( e / 3 ))"; done > /var/tmp/.lab_csv
kafka-consumer-groups.sh $B --group ledger --reset-offsets --from-file /var/tmp/.lab_csv --execute >/dev/null 2>&1
rm -f /var/tmp/.lab_csv
setsid nohup kafka-console-consumer.sh $B --topic orders --group ledger --from-beginning --consumer-property client.id=ledger-app > /srv/lab/ledger.out 2>/dev/null < /dev/null &
echo $! > /srv/lab/ledger.pid
ok=0; for i in $(seq 1 30); do
  kafka-consumer-groups.sh $B --describe --group ledger 2>/dev/null | awk '$1 == "ledger" && $2 == "orders" && $NF == "ledger-app"' | grep -q . && { ok=1; break; }; sleep 1
done
[ $ok = 1 ]
''')


b = SetBuilder(1482, '진짜 Kafka 운영 손연습 2: compaction 이 실제로 도는 조건, tombstone 으로 키 지우기, 크기 보관으로 지워지는 세그먼트, 한국 시각으로 되돌리기, 안 쓰는 토픽의 오프셋만 지우기',
               '진짜 Kafka 3.9 브로커에서 정리 작업(log compaction·보관 크기)이 실제로 기록을 지우는 모습을 보고, 컨슈머 그룹 오프셋을 시각 기준으로 되돌리거나 일부만 지웁니다. '
               '활성 세그먼트는 정리되지 않는다는 것, tombstone 이 바로 사라지지 않는다는 것, 보관 크기가 세그먼트 단위로 지킨다는 것, 시간대를 빼먹으면 엉뚱한 위치로 간다는 것을 직접 겪습니다. '
               '실습 브로커는 정리 주기를 1초로 줄여 두었습니다. 문제를 열 때 브로커를 띄우느라 터미널이 열리기까지 15~25초 걸립니다.',
               'linux-kafka', '메시지 큐', 148, 132, '📨',
               [{"title": "Apache Kafka: Log Compaction", "url": "https://kafka.apache.org/39/documentation/#compaction"},
                {"title": "Apache Kafka: Topic-level configs (cleanup.policy, retention.bytes, segment.ms, delete.retention.ms)", "url": "https://kafka.apache.org/39/documentation/#topicconfigs"},
                {"title": "Apache Kafka: Managing Consumer Groups (reset-offsets, delete-offsets)", "url": "https://kafka.apache.org/39/documentation/#basic_ops_consumer_group"}], 1482)
b.use_case = '실제 Kafka 에서 compact 토픽을 운영하고 키를 지우며, 보관 크기로 디스크를 줄이고, 배포 사고 뒤 컨슈머 그룹을 정확한 시각으로 되돌릴 수 있어요.'

# 1
b.nt('compaction 이 실제로 돌게 하기',
     '토픽 `user-profile` 에는 회원 20명의 프로필이 바뀔 때마다 새 값이 쌓입니다(지금 2천 건 넘음). 프로필 앱(`' + L + '/app.sh`, 끄지 마세요)이 6초마다 하나씩 더 씁니다. '
     '새 서비스는 이 토픽을 처음부터 읽어 회원별 최신 프로필만 얻으면 되므로, **키마다 최신 값만 남게** 바꾸려 합니다.\n\n'
     '1. `user-profile` 의 정리 정책을 compaction 으로 바꾸세요.\n'
     '2. 실제로 정리가 일어나 처음부터 읽은 기록이 **수십 건 정도로 줄어든 것**을 확인하세요. 20명 모두의 최신 프로필은 남아 있어야 합니다.\n\n'
     f'- 설정 보기·바꾸기: `kafka-configs.sh {B} --entity-type topics --entity-name user-profile --describe`, `... --alter --add-config 키=값[,키=값]`\n'
     f'- 세기: `kafka-console-consumer.sh {B} --topic user-profile --from-beginning --timeout-ms 4000 2>/dev/null | wc -l`\n'
     '- 정리는 **닫힌 세그먼트**에서만 일어납니다. 지금 세그먼트는 7일이 지나야 닫히니, 실습에서는 `segment.ms=10000`(10초)도 함께 거세요. '
     + FAST + ' ' + WAIT.format(s=20),
     '정책만 바꾸면 모든 기록이 아직 열려 있는(활성) 세그먼트에 있어 아무것도 정리되지 않습니다. 세그먼트가 닫히고 정리기가 한 번 돈 뒤(설정 후 20초쯤) 다시 세어 보세요.',
     f"kafka-configs.sh {B} --entity-type topics --entity-name user-profile --alter --add-config cleanup.policy=compact,segment.ms=10000\n"
     f"kafka-configs.sh {B} --entity-type topics --entity-name user-profile --describe\n"
     "sleep 25\n"
     f"kafka-console-consumer.sh {B} --topic user-profile --from-beginning --timeout-ms 4000 2>/dev/null | wc -l\n\n"
     "# compaction 은 닫힌 세그먼트에서 같은 키의 옛 값을 지운다. 활성 세그먼트는 손대지 않아 segment.ms/segment.bytes 로 닫혀야 정리된다.\n"
     "# 그래서 정리 뒤에도 최근 세그먼트에는 같은 키가 여러 번 보일 수 있다. 최신 값만 보장하는 것은 아니고 '적어도 최신 값은 남는다' 이다",
     S1,
     [chk('user-profile 의 정리 정책이 compact 다',
          f'kafka-configs.sh {B} --entity-type topics --entity-name user-profile --describe 2>/dev/null | grep -o "cleanup.policy=[^ ]*" | grep -q compact'),
      chk('처음부터 읽은 기록이 크게 줄었고 20명이 모두 남아 있다',
          READ.format(t='user-profile') + ' > /var/tmp/.lab_r1; n=$(wc -l < /var/tmp/.lab_r1); [ "$n" -gt 0 ] && [ "$n" -lt 300 ] && '
          '[ "$(cut -f1 /var/tmp/.lab_r1 | grep -c "^user-")" -ge 20 ] && [ "$(cut -f1 /var/tmp/.lab_r1 | grep "^user-" | sort -u | wc -l)" = 20 ]'),
      chk('프로필 앱은 계속 돌고 있다', APPALIVE)])

# 2
b.nt('tombstone 으로 키 하나를 완전히 지우기',
     f'토픽 `user-profile` 은 이미 compact 토픽입니다. `{L}/request.txt` 의 요청대로 탈퇴한 회원의 프로필을 지우세요. 앱(`{L}/app.sh`)은 다른 회원(`live-*`)의 프로필을 계속 씁니다.\n\n'
     '- compact 토픽에서 키를 지우려면 그 키로 **값이 null 인 메시지(tombstone)** 를 보냅니다. 콘솔 프로듀서는 `--property null.marker=NULL` 을 주면 값이 `NULL` 인 줄을 null 로 보냅니다.\n'
     f'- 확인: `kafka-console-consumer.sh {B} --topic user-profile --from-beginning --property print.key=true --timeout-ms 4000`. '
     '처음에는 지운 회원 줄이 `null` 로 보이다가, 얼마 뒤 그 키가 **아예 보이지 않게** 됩니다. 그때까지 확인하세요.\n\n'
     '이 토픽은 실습용으로 `segment.ms=3000`, `delete.retention.ms=2000` 입니다. ' + FAST + ' ' + WAIT.format(s=20),
     '`키:NULL` 줄을 `parse.key=true`, `key.separator=:`, `null.marker=NULL` 과 함께 보냅니다. 문자열 "null" 이나 빈 값은 tombstone 이 아닙니다.',
     f"cat {L}/request.txt\nU=$(grep -o 'user-[0-9]*' {L}/request.txt | head -1)\n"
     f"echo \"$U:NULL\" | kafka-console-producer.sh {B} --topic user-profile --property parse.key=true --property key.separator=: --property null.marker=NULL\n"
     "sleep 20\n"
     f"kafka-console-consumer.sh {B} --topic user-profile --from-beginning --property print.key=true --timeout-ms 4000 2>/dev/null | grep \"$U\" || echo gone\n\n"
     "# compaction 은 tombstone 을 만나면 그 키의 옛 값을 모두 지우고, tombstone 자체는 delete.retention.ms 동안 남겨 둔다(늦게 읽는 컨슈머도 삭제를 알게).\n"
     "# 그 시간이 지난 다음 정리에서 tombstone 도 사라져 키가 완전히 없어진다. 값이 빈 문자열이거나 'null' 글자인 메시지는 그냥 새 값이다",
     S2,
     [chk('지운 회원의 키가 토픽에서 완전히 사라졌다',
          '[ -s /var/tmp/.lab_user ] && ' + READ.format(t='user-profile') + ' > /var/tmp/.lab_r2; [ -s /var/tmp/.lab_r2 ] && ! cut -f1 /var/tmp/.lab_r2 | grep -qx "$(cat /var/tmp/.lab_user)"'),
      chk('다른 회원의 프로필은 그대로 있다',
          '[ -s /var/tmp/.lab_r2 ] && [ "$(cut -f1 /var/tmp/.lab_r2 | grep "^member-" | sort -u)" = "$(sort -u /var/tmp/.lab_static)" ] && '
          'awk -F"\\t" \'$1 ~ /^member-/ && $2 !~ /"name":"m/ {bad = 1} END {exit bad}\' /var/tmp/.lab_r2 && ' + APPALIVE)])

# 3
b.nt('보관 크기로 지워지는 세그먼트',
     '클릭 토픽 `clicks`(파티션 1개)가 디스크를 3MB 가까이 씁니다. 세그먼트 크기는 100KB(`segment.bytes=102400`)입니다.\n\n'
     '1. 이 토픽이 파티션마다 **1MiB(1048576 바이트)** 만 남기고 오래된 데이터를 지우도록 보관 크기를 정하세요.\n'
     '2. 실제로 지워질 때까지 기다린 뒤, 지금 남아 있는 **첫 오프셋**을 `/tmp/first.txt` 에 숫자만 쓰세요.\n\n'
     f'- 설정: `kafka-configs.sh {B} --entity-type topics --entity-name clicks --alter --add-config 키=값`\n'
     f'- 첫 오프셋: `kafka-get-offsets.sh {B} --topic clicks --time -2`, 세그먼트 파일: `ls -l /var/lib/kafka/clicks-0/` (`.log` 파일 이름이 그 세그먼트의 첫 오프셋)\n\n'
     + FAST + ' ' + WAIT.format(s=20),
     '토픽 설정 문서의 보관(retention) 설정 가운데 시간이 아니라 크기로 정하는 것을 찾아보세요. 지우는 단위는 메시지가 아니라 세그먼트 파일입니다.',
     f"kafka-configs.sh {B} --entity-type topics --entity-name clicks --alter --add-config retention.bytes=1048576\n"
     "sleep 5\nls -l /var/lib/kafka/clicks-0/ | grep '\\.log$'\n"
     "du -cb /var/lib/kafka/clicks-0/*.log | tail -1\n"
     f"kafka-get-offsets.sh {B} --topic clicks --time -2 | cut -d: -f3 > /tmp/first.txt\ncat /tmp/first.txt\n\n"
     "# retention.bytes 는 파티션마다 지키는 크기이고, 넘으면 가장 오래된 세그먼트부터 통째로 지운다. 그래서 남는 크기는 1MiB 와 1MiB+세그먼트 하나 사이다.\n"
     "# 지워진 뒤 남은 첫 오프셋(log start offset)은 남은 첫 세그먼트의 시작 번호다. 그 앞을 읽으려는 컨슈머는 auto.offset.reset 을 따른다",
     S3,
     [chk('clicks 의 보관 크기 설정이 1MiB 다',
          f'kafka-configs.sh {B} --entity-type topics --entity-name clicks --describe 2>/dev/null | grep -q "retention.bytes=1048576 "'),
      chk('남은 로그가 1MiB+세그먼트 하나 안쪽으로 줄었다',
          'n=$(cat /var/lib/kafka/clicks-0/*.log | wc -c) && [ "$n" -le $(( 1048576 + 102400 + 4096 )) ] && [ "$n" -ge $(( 1048576 - 102400 )) ]'),
      chk('/tmp/first.txt 가 지금 남은 첫 오프셋이다',
          f'kafka-get-offsets.sh {B} --topic clicks --time -2 2>/dev/null | cut -d: -f3 > /var/tmp/.lab_first && [ "$(cat /var/tmp/.lab_first)" -gt 0 ] && '
          '[ -f /var/lib/kafka/clicks-0/$(printf "%020d" $(cat /var/tmp/.lab_first)).log ] && ' + same('/tmp/first.txt', '.lab_first'))])

# 4
b.nt('한국 시각으로 적힌 배포 시각부터 다시 읽기',
     f'`{L}/incident.txt` 의 장애 보고를 읽고, 그룹 `settle` 이 토픽 `payments` 를 **배포 시각 이후 메시지부터** 다시 읽도록 위치를 옮기세요. '
     '배포 전 메시지를 다시 읽으면 이중 정산이 되고, 그룹 `settle` 의 `refunds` 위치는 그대로 두어야 합니다. 다시 정산(읽기)까지는 하지 않아도 됩니다.\n\n'
     f'- 시각으로 옮기기: `kafka-consumer-groups.sh {B} --group 그룹 --topic 토픽 --reset-offsets --to-datetime 2026-01-02T03:04:05.000` (미리보기, 실제로 옮기려면 `--execute`)\n'
     '- 시각 뒤에 `+09:00` 처럼 시간대를 붙일 수 있습니다. **붙이지 않으면 이 컨테이너의 시간대(UTC)로 읽습니다**(`date` 로 확인).\n'
     f'- 확인: `kafka-consumer-groups.sh {B} --describe --group settle`\n\n' + WAIT.format(s=25),
     '보고서의 시각은 KST 입니다. 시간대를 붙이거나 9시간을 빼서 UTC 로 바꿉니다. 미리보기에서 파티션마다 NEW-OFFSET 이 0 이나 끝이 아닌 중간 값인지 보세요.',
     f"cat {L}/incident.txt; date\n"
     f"T=$(grep -oE '[0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}} [0-9]{{2}}:[0-9]{{2}}:[0-9]{{2}}' {L}/incident.txt | head -1 | tr ' ' T); echo $T\n"
     f"kafka-consumer-groups.sh {B} --group settle --topic payments --reset-offsets --to-datetime \"$T.000+09:00\"\n"
     f"kafka-consumer-groups.sh {B} --group settle --topic payments --reset-offsets --to-datetime \"$T.000+09:00\" --execute\n"
     f"kafka-consumer-groups.sh {B} --describe --group settle\n\n"
     "# --to-datetime 은 파티션마다 그 시각 이후 첫 메시지의 오프셋으로 옮긴다(메시지 타임스탬프 기준). 시간대가 없으면 도구가 도는 곳의 시간대로 읽는다.\n"
     "# KST 를 그대로 주면 UTC 로 9시간 뒤가 되어 모든 파티션이 끝으로 간다(다시 읽을 것이 없다). --topic 을 주어 다른 토픽 위치는 건드리지 않는다",
     S4,
     [chk('payments 의 위치가 파티션마다 배포 시각 직후다',
          '[ -s /var/tmp/.lab_want ] && [ "$(' + f'kafka-consumer-groups.sh {B} --describe --group settle 2>/dev/null' +
          ' | awk \'$1 == "settle" && $2 == "payments" {print $3, $4}\' | sort)" = "$(cat /var/tmp/.lab_want)" ]'),
      chk('refunds 의 위치는 그대로다',
          '[ -s /var/tmp/.lab_refunds ] && [ "$(' + f'kafka-consumer-groups.sh {B} --describe --group settle 2>/dev/null' +
          ' | awk \'$1 == "settle" && $2 == "refunds" {print $3, $4}\' | sort)" = "$(cat /var/tmp/.lab_refunds)" ]')])

# 5
b.nt('안 쓰는 토픽의 오프셋만 지우기',
     '그룹 `ledger` 는 예전에 토픽 `orders-v1` 을 읽다가 지금은 `orders` 만 읽습니다(컨슈머 client-id `ledger-app` 이 돌고 있습니다). '
     '그런데 그룹에 `orders-v1` 의 오래된 위치가 남아 있어 LAG 이 계속 크게 보이고 경보가 울립니다.\n\n'
     '그룹 `ledger` 에서 **`orders-v1` 의 위치만** 지우세요. 조건:\n'
     '- 돌고 있는 컨슈머 `ledger-app` 은 끄지 않습니다(그룹을 통째로 지우려면 컨슈머를 꺼야 합니다).\n'
     '- `orders-v1` 토픽은 감사용으로 보관하니 지우지 않습니다.\n\n'
     f'- 그룹 보기: `kafka-consumer-groups.sh {B} --describe --group ledger`\n'
     f'- 도움말: `kafka-consumer-groups.sh --help 2>&1 | grep -A2 delete` 에서 그룹의 일부 위치만 지우는 옵션을 찾아보세요.\n\n' + WAIT.format(s=20),
     '`kafka-consumer-groups.sh --bootstrap-server ... --delete-offsets --group 그룹 --topic 토픽` 은 그 토픽의 위치만 지웁니다. 그룹이 지금 구독 중인 토픽은 거부되고, 구독하지 않는 토픽은 컨슈머가 붙어 있어도 지울 수 있습니다.',
     f"kafka-consumer-groups.sh {B} --describe --group ledger\n"
     f"kafka-consumer-groups.sh {B} --delete-offsets --group ledger --topic orders-v1\n"
     f"kafka-consumer-groups.sh {B} --describe --group ledger\n\n"
     "# 그룹 위치는 토픽·파티션별로 저장된다. --delete-offsets 로 안 쓰는 토픽의 위치만 지우면 LAG 경보가 멎고 지금 읽는 토픽은 영향이 없다.\n"
     "# 지금 구독 중인 토픽은 GroupSubscribedToTopicException 으로 거부된다. 그룹 전체를 지우는 --delete 는 컨슈머가 붙어 있으면 안 된다",
     S5,
     [chk('그룹 ledger 에 orders-v1 위치가 없고 orders 는 ledger-app 이 읽고 있다',
          f'kafka-consumer-groups.sh {B} --describe --group ledger 2>/dev/null > /var/tmp/.lab_g5; '
          '! awk \'$1 == "ledger" && $2 == "orders-v1"\' /var/tmp/.lab_g5 | grep -q . && '
          '[ "$(awk \'$1 == "ledger" && $2 == "orders" && $NF == "ledger-app"\' /var/tmp/.lab_g5 | wc -l)" = 2 ] && kill -0 $(cat /srv/lab/ledger.pid) 2>/dev/null'),
      chk('orders-v1 토픽은 그대로 있다',
          f'kafka-get-offsets.sh {B} --topic orders-v1 2>/dev/null | grep -c "^orders-v1:" | grep -qx 2')])

b.choice('그 시각 뒤 메시지가 없는 파티션',
         '파티션 3개인 토픽에서 그룹 위치를 `--reset-offsets --to-datetime` 으로 어제 18시로 옮기려고 미리보기를 했습니다. 파티션 2 에는 어제 18시 **뒤에 쓰인 메시지가 하나도 없습니다**. '
         '파티션 2 의 NEW-OFFSET 은 어디가 될까요?',
         '그 시각 이후 첫 메시지를 찾지 못했을 때 도구가 무엇으로 대신하는지 떠올려 보세요.',
         ['끝(LOG-END-OFFSET). 그 시각 뒤 읽을 것이 없어 끝으로 간다',
          '0(맨 앞). 찾지 못한 파티션은 맨 처음부터 다시 읽도록 안전하게 되돌린다',
          '지금 위치 그대로. 찾지 못한 파티션은 옮기지 않고 건너뛰며 경고만 찍는다',
          '명령 전체가 실패한다. 모든 파티션에 그 시각 뒤 메시지가 하나 이상 있어야 한다'], 0,
         '`--to-datetime` 은 파티션마다 그 시각 이후 첫 메시지의 오프셋을 찾고, 없으면 "Falling back to latest known offset" 이라고 알리며 끝 오프셋을 씁니다. '
         '그 시각 뒤로 읽을 메시지가 없으니 끝이 맞는 위치이고, 0 으로 되돌리거나 건너뛰거나 실패하지 않습니다. 시간대를 잘못 줘서 미래 시각이 되면 모든 파티션이 이렇게 끝으로 갑니다.')

b.fill('30분 전부터 다시 읽기',
       '그룹 `search` 가 토픽 `articles` 를 **지금부터 30분 전** 메시지부터 다시 읽게 하려고 합니다. 빈칸을 고르세요.',
       '시각을 적지 않고 "지금부터 얼마 전" 을 ISO-8601 기간(`PT30M`)으로 줍니다.',
       'kafka-consumer-groups.sh --bootstrap-server localhost:9092 --group search --topic articles --reset-offsets {0} PT30M --execute',
       ['--by-duration', '--shift-by', '--to-datetime', '--to-offset'], [0],
       '`--by-duration PT30M` 은 지금으로부터 30분 전 시각을 계산해 그 뒤 첫 메시지로 옮깁니다. `--shift-by` 는 메시지 개수만큼 앞뒤로 옮기고, `--to-datetime` 은 정해진 시각 문자열을, '
       '`--to-offset` 은 오프셋 번호를 받으므로 `PT30M` 을 읽지 못합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''cat /srv/lab/request.txt

# 그 키로 값이 null 인 메시지(tombstone)를 보낸다
echo 'user-30576:NULL' | kafka-console-producer.sh --bootstrap-server localhost:9092 --topic user-profile --property parse.key=true --property key.separator=: --property null.marker=NULL

# 정리가 돌 때까지 기다린 뒤 찾는다. 아무것도 안 나오면 지워진 것이다(나오면 조금 뒤 다시 본다)
sleep 20; kafka-console-consumer.sh --bootstrap-server localhost:9092 --topic user-profile --from-beginning --property print.key=true --timeout-ms 4000 2>/dev/null | grep -w user-30576

# compaction 은 tombstone 을 만나면 그 키의 옛 값을 모두 지우고, tombstone 자체는 delete.retention.ms 동안 남겨 둔다(늦게 읽는 컨슈머도 삭제를 알게).
# 그 시간이 지난 다음 정리에서 tombstone 도 사라져 키가 완전히 없어진다. 값이 빈 문자열이거나 'null' 글자인 메시지는 그냥 새 값이다''',
    4: EX + '''# 보고서의 시각은 한국 시각인데 이 컨테이너는 UTC 다
cat /srv/lab/incident.txt; date

# 날짜와 시각 사이에 T, 끝에 .000+09:00 을 붙인다. 먼저 미리 본다
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --group settle --topic payments --reset-offsets --to-datetime 2026-12-23T19:45:22.000+09:00
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --group settle --topic payments --reset-offsets --to-datetime 2026-12-23T19:45:22.000+09:00 --execute
kafka-consumer-groups.sh --bootstrap-server localhost:9092 --describe --group settle

# --to-datetime 은 파티션마다 그 시각 이후 첫 메시지의 오프셋으로 옮긴다(메시지 타임스탬프 기준). 시간대가 없으면 도구가 도는 곳의 시간대로 읽는다.
# KST 를 그대로 주면 UTC 로 9시간 뒤가 되어 모든 파티션이 끝으로 간다(다시 읽을 것이 없다). --topic 을 주어 다른 토픽 위치는 건드리지 않는다'''
})

if __name__ == '__main__':
    preview(b)
