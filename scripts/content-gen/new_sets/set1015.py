import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1015: 미들웨어 단원 27 쉬운 실습 — 퀴즈 101(이벤트 스트리밍 기본기)·114(Kafka 문제 해결 상황집) 뒤, 실습 115 앞에 둔다.
# 근거: 2026-12-04 실습 비중 보강. 미들웨어 분야 실습 비율 22%. 단원 27 의 Kafka 세트 101·114 는 퀴즈뿐이다. 번호 1000~1019 는 실습 비중 보강 세트용.
# 샌드박스 linux: Kafka 는 없다. kafka-consumer-groups 출력과 프로듀서 설정 파일을 읽고 고치는 방식이다(실습 89·1007 과 같은 방식).
#   값은 실행마다 무작위이고 정답은 /var/tmp/.lab_answer 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다).
# 비교한 세트: 89(lag 합계·ISR 모자란 파티션·커넥터 오타·보관 기간 ms), 1007(장애 기록). 겹치지 않게 다른 각도를 골랐다.
# 새 각도(101·114 의 내용): 파티션보다 많은 컨슈머 중 노는 것, 한 파티션에 몰린 lag, 오프셋 되돌리기 미리 보기로 다시 처리할 건수,
#   lag 을 다 따라잡는 시간, 메시지를 잃지도 겹치지도 않는 프로듀서 설정.

K = "/srv/kafka"
PREP = f"rm -rf {K} /tmp/*.txt /var/tmp/.lab_answer; mkdir -p {K}"

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def same_lines(f):
    return '[ -s /var/tmp/.lab_answer ] && [ "$(tr -s " \\t" "\\n" < ' + f + ' | grep . | sort | tr "\\n" " ")" = "$(grep . /var/tmp/.lab_answer | sort | tr "\\n" " ")" ]'

def first_line(f, n=1):
    return f'[ -s /var/tmp/.lab_answer ] && [ "$(grep . {f} | sed -n {n}p | tr -d " \\t")" = "$(sed -n {n}p /var/tmp/.lab_answer)" ]'

# 1: 컨슈머 8개, 파티션 6개. 노는 컨슈머 두 개가 무작위다
MEMBERS = PREP + "; awk '" + r'''
function hx(   s, i) { s=""; for(i=0;i<8;i++) s=s substr("0123456789abcdef", int(rand()*16)+1, 1); return s }
BEGIN{ srand(); a=int(rand()*8)+1; do { b=int(rand()*8)+1 } while(b==a);
  f="/srv/kafka/members.txt";
  printf "%-12s %-44s %-14s %-14s %s\n", "GROUP", "CONSUMER-ID", "HOST", "CLIENT-ID", "#PARTITIONS" > f;
  for(i=1;i<=8;i++){ c="orders-app-" i; p=(i==a || i==b)? 0 : 1;
    printf "%-12s %-44s %-14s %-14s %d\n", "orders-app", c "-" hx() "-" hx(), "/10.0.3." (10+i), c, p > f;
    if(p==0) print c > "/var/tmp/.lab_answer" } }' '''

# 2: 한 파티션에만 lag 이 몰렸다
HOT = PREP + "; awk '" + r'''
BEGIN{ srand(); h=int(rand()*6); f="/srv/kafka/describe.txt";
  printf "%-12s %-8s %-10s %-15s %-15s %-8s %-14s\n", "GROUP", "TOPIC", "PARTITION", "CURRENT-OFFSET", "LOG-END-OFFSET", "LAG", "CLIENT-ID" > f;
  for(p=0;p<6;p++){ e=800000+int(rand()*200000); l=(p==h)? 150000+int(rand()*50000) : int(rand()*40);
    printf "%-12s %-8s %-10d %-15d %-15d %-8d %-14s\n", "orders-app", "orders", p, e-l, e, l, "orders-app-" (p%3+1) > f;
    if(p==h) ans=p "\norders-app-" (p%3+1) }
  print ans > "/var/tmp/.lab_answer" }' '''

# 3: 오프셋 되돌리기 미리 보기(--dry-run)
RESET = PREP + "; awk '" + r'''
BEGIN{ srand(); f="/srv/kafka/describe.txt"; g="/srv/kafka/reset-dry-run.txt"; t=0;
  printf "%-12s %-8s %-10s %-15s %-15s %-6s\n", "GROUP", "TOPIC", "PARTITION", "CURRENT-OFFSET", "LOG-END-OFFSET", "LAG" > f;
  printf "%-12s %-8s %-10s %s\n", "GROUP", "TOPIC", "PARTITION", "NEW-OFFSET" > g;
  for(p=0;p<4;p++){ c=500000+int(rand()*100000); n=c-1000-int(rand()*20000);
    printf "%-12s %-8s %-10d %-15d %-15d %-6d\n", "billing", "invoice", p, c, c, 0 > f;
    printf "%-12s %-8s %-10d %d\n", "billing", "invoice", p, n > g; t+=c-n }
  print t > "/var/tmp/.lab_answer" }' '''

# 4: lag 을 다 따라잡는 시간
DRAIN = PREP + "; awk '" + r'''
BEGIN{ srand(); lag=600000+int(rand()*900000); pin=800+int(rand()*400); pout=pin+200+int(rand()*800);
  f="/srv/kafka/status.txt";
  printf "group: orders-app  topic: orders\ntotal lag (messages): %d\nproduce rate (msg/s): %d\nconsume rate (msg/s): %d\n", lag, pin, pout > f;
  s=lag/(pout-pin); m=int(s/60); if(m*60<s) m++;
  print m > "/var/tmp/.lab_answer" }' '''

PROD = """# 결제 이벤트 프로듀서
bootstrap.servers=kafka-0:9092,kafka-1:9092,kafka-2:9092
key.serializer=org.apache.kafka.common.serialization.StringSerializer
value.serializer=org.apache.kafka.common.serialization.StringSerializer
acks=1
retries=3
enable.idempotence=false
max.in.flight.requests.per.connection=5
linger.ms=5
"""
S5 = PREP + "; " + put(f"{K}/producer.properties", PROD) + "; " + put(f"{K}/topic.txt", "Topic: payments  PartitionCount: 6  ReplicationFactor: 3  Configs: min.insync.replicas=2\n")

def prop(key):
    # 같은 키가 여러 번 있으면 마지막 값이 쓰인다
    return f"grep -E '^[[:space:]]*{key}[[:space:]]*=' {K}/producer.properties | tail -n 1 | sed 's/^[^=]*=//; s/[[:space:]]//g'"

b = SetBuilder(1015, 'Kafka 컨슈머와 프로듀서 운영 손연습: 노는 컨슈머, 한 파티션에 몰린 lag, 되돌리면 다시 처리할 건수, 따라잡는 시간, 잃지 않는 프로듀서',
               '앞 퀴즈에서 본 컨슈머 그룹·lag·오프셋 되돌리기·전달 보장을 kafka-consumer-groups 출력과 프로듀서 설정으로 직접 다뤄 봅니다. 이 실습 환경에는 Kafka 가 없어서 실제 명령의 출력을 읽고 고칩니다.',
               'linux', '메시지 큐', 148, 0, '📨',
               [{"title": "Kafka 운영: 컨슈머 그룹 관리", "url": "https://kafka.apache.org/documentation/#basic_ops_consumer_group"}, {"title": "Kafka 프로듀서 설정", "url": "https://kafka.apache.org/documentation/#producerconfigs"}], 1015)
b.use_case = '컨슈머를 늘렸는데 처리량이 그대로일 때, lag 이 한쪽에만 쌓일 때, 오프셋을 되돌리기 전에 영향을 볼 때, 결제처럼 잃으면 안 되는 메시지를 보낼 때 써요.'

# 1
b.nt('파티션을 받지 못한 컨슈머 찾기',
     f'처리량을 올리려고 `orders-app` 컨슈머를 8개로 늘렸는데 빨라지지 않았습니다. `orders` 토픽의 파티션은 6개입니다. `kafka-consumer-groups --describe --group orders-app --members` 출력이 `{K}/members.txt` 에 있습니다. 파티션을 하나도 받지 못하고 노는 컨슈머의 CLIENT-ID 를 한 줄에 하나씩 `/tmp/idle.txt` 에 쓰세요.',
     '#PARTITIONS 칸이 그 컨슈머가 맡은 파티션 수입니다. 첫 줄은 칸 이름입니다.',
     f"cat {K}/members.txt\nawk 'NR>1 && $5==0 {{print $4}}' {K}/members.txt > /tmp/idle.txt\ncat /tmp/idle.txt\n\n# 한 파티션은 그룹 안에서 컨슈머 하나만 읽는다. 파티션보다 많은 컨슈머는 놀고, 다른 컨슈머가 죽으면 대신 받는 예비가 될 뿐이다",
     MEMBERS,
     [chk('/tmp/idle.txt 를 썼다', '[ -s /tmp/idle.txt ]'),
      chk('노는 컨슈머를 모두, 그것만 골랐다', same_lines('/tmp/idle.txt'))])

# 2
b.nt('한 파티션에 몰린 lag',
     f'`orders-app` 의 lag 이 계속 늘어서 컨슈머를 더 붙이자는 의견이 나왔습니다. `kafka-consumer-groups --describe` 출력이 `{K}/describe.txt` 에 있습니다. lag 이 몰린 파티션 번호를 `/tmp/hot.txt` 첫 줄에, 그 파티션을 맡은 컨슈머의 CLIENT-ID 를 둘째 줄에 쓰세요.',
     'LAG 칸을 파티션끼리 비교해 보세요. 다른 파티션은 거의 0 입니다.',
     f"cat {K}/describe.txt\nsort -k6,6n {K}/describe.txt | tail -n 1 | awk '{{print $3; print $7}}' > /tmp/hot.txt\ncat /tmp/hot.txt\n\n# 한 파티션만 밀리면 컨슈머를 늘려도 소용없다(그 파티션은 여전히 하나가 읽는다). 특정 키에 메시지가 몰렸거나(핫 키) 그 컨슈머의 처리가 한 메시지에서 막혔는지 본다",
     HOT,
     [chk('/tmp/hot.txt 가 두 줄이다', '[ "$(grep -c . /tmp/hot.txt)" = 2 ]'),
      chk('lag 이 몰린 파티션이다', first_line('/tmp/hot.txt', 1)),
      chk('그 파티션을 맡은 컨슈머다', first_line('/tmp/hot.txt', 2))])

# 3
b.nt('되돌리면 다시 처리할 메시지 수',
     f'`billing` 그룹이 잘못 처리한 송장을 다시 처리하려고 오프셋을 어제 시각으로 되돌리려 합니다. 지금 상태는 `{K}/describe.txt`, `--reset-offsets --to-datetime ... --dry-run` 결과는 `{K}/reset-dry-run.txt` 에 있습니다. 되돌리면 다시 처리하게 되는 메시지 수의 합을 `/tmp/replay.txt` 에 숫자 하나로 쓰세요.',
     '파티션마다 지금 오프셋(CURRENT-OFFSET)에서 새 오프셋(NEW-OFFSET)을 뺀 만큼 다시 읽습니다. 두 파일을 파티션 번호로 짝지으세요.',
     f"cat {K}/describe.txt {K}/reset-dry-run.txt\nawk 'FNR==1{{next}} NR==FNR{{cur[$3]=$4; next}} {{t+=cur[$3]-$4}} END{{print t}}' {K}/describe.txt {K}/reset-dry-run.txt > /tmp/replay.txt\ncat /tmp/replay.txt\n\n# 확인한 뒤 --dry-run 을 --execute 로 바꿔 실행한다. 그 전에 그룹의 컨슈머를 모두 멈춰야 한다(활성 그룹은 되돌릴 수 없다). 다시 처리해도 안전한지(멱등) 먼저 본다",
     RESET,
     [chk('/tmp/replay.txt 를 썼다', '[ -s /tmp/replay.txt ]'),
      chk('다시 처리할 건수가 맞다', first_line('/tmp/replay.txt', 1) + ' && [ "$(grep -c . /tmp/replay.txt)" = 1 ]')])

# 4
b.nt('lag 을 다 따라잡는 시간',
     f'장애가 끝난 뒤 lag 이 쌓였습니다. `{K}/status.txt` 에 쌓인 lag 과, 지금 들어오는 속도와 처리하는 속도가 적혀 있습니다. 이 속도가 그대로라면 lag 이 0 이 되기까지 몇 분 걸릴까요? 분 단위로 올림한 정수를 `/tmp/drain.txt` 에 쓰세요.',
     '처리하는 동안에도 메시지가 계속 들어옵니다. lag 이 1초에 줄어드는 양은 두 속도의 차이입니다.',
     f"cat {K}/status.txt\nawk -F': ' '/total lag/{{l=$2}} /produce rate/{{i=$2}} /consume rate/{{o=$2}} END{{s=l/(o-i); m=int(s/60); if(m*60<s) m++; print m}}' {K}/status.txt > /tmp/drain.txt\ncat /tmp/drain.txt\n\n# 처리 속도만으로 나누면(lag/consume) 너무 짧게 잡는다. 따라잡는 시간이 보관 기간(retention)보다 길면 읽기 전에 메시지가 지워질 수 있다",
     DRAIN,
     [chk('/tmp/drain.txt 를 썼다', '[ -s /tmp/drain.txt ]'),
      chk('걸리는 분이 맞다', first_line('/tmp/drain.txt', 1) + ' && [ "$(grep -c . /tmp/drain.txt)" = 1 ]')])

# 5
b.nt('잃지도 겹치지도 않는 프로듀서',
     f'결제 이벤트 프로듀서 설정이 `{K}/producer.properties` 에 있고, 토픽 설정은 `{K}/topic.txt` 에 있습니다. 리더 브로커가 죽어도 이미 성공 응답을 받은 메시지를 잃지 않고, 재시도 때문에 같은 메시지가 두 번 저장되지 않게 설정을 고치세요. 다른 설정은 그대로 둡니다.',
     '확인 응답을 받는 기준(acks)과, 재시도로 생기는 중복을 브로커가 걸러 내게 하는 설정을 보세요. 퀴즈 67·101 에서 본 내용입니다.',
     f"sed -i 's/^acks=1$/acks=all/; s/^enable.idempotence=false$/enable.idempotence=true/' {K}/producer.properties\ncat {K}/producer.properties\n\n# acks=all 이면 ISR 모두(최소 min.insync.replicas=2)가 받은 뒤 성공을 돌려준다. 멱등 프로듀서는 재시도해도 브로커가 순번으로 중복을 걸러 낸다.\n# 멱등을 켜면 max.in.flight 는 5 이하, retries 는 0 보다 커야 한다",
     S5,
     [chk('리더가 죽어도 성공 응답한 메시지를 잃지 않는다', f'a=$({prop("acks")} | tr A-Z a-z); [ "$a" = all ] || [ "$a" = -1 ]'),
      chk('재시도해도 중복 저장되지 않는다', f'[ "$({prop("enable\\.idempotence")} | tr A-Z a-z)" = true ]'),
      chk('재시도를 끄지 않았다', f'r=$({prop("retries")}); [ -z "$r" ] || [ "$r" -gt 0 ] 2>/dev/null'),
      chk('다른 설정은 그대로다', f'[ "$({prop("bootstrap\\.servers")})" = kafka-0:9092,kafka-1:9092,kafka-2:9092 ] && [ "$({prop("max\\.in\\.flight\\.requests\\.per\\.connection")})" = 5 ] && [ "$({prop("linger\\.ms")})" = 5 ]')])

b.choice('파티션보다 많은 컨슈머',
         '파티션 6개 토픽을 읽는 그룹에 컨슈머를 10개 붙였습니다. 어떻게 될까요?',
         '그룹 안에서 한 파티션은 컨슈머 하나가 맡습니다.',
         ['6개만 파티션을 받고 4개는 논다', '10개가 메시지를 나눠 읽어 더 빨라진다', '파티션이 10개로 자동으로 늘어난다', '그룹이 만들어지지 않고 오류가 난다'], 0,
         '컨슈머 그룹에서 파티션 하나는 한 컨슈머만 읽습니다. 파티션보다 많은 컨슈머는 할당을 못 받고 대기하다가, 다른 컨슈머가 빠지면 리밸런싱으로 그 파티션을 넘겨받습니다. 처리량을 더 올리려면 파티션 수부터 늘려야 합니다.')

b.fill('미리 본 대로 오프셋 되돌리기',
       '`--reset-offsets --to-datetime 2026-12-03T00:00:00.000 --dry-run` 으로 결과를 확인했습니다. 실제로 적용하려면 --dry-run 대신 무엇을 쓸까요?',
       '실행(execute)하는 옵션입니다.',
       'kafka-consumer-groups --bootstrap-server kafka-0:9092 --group billing --topic invoice --reset-offsets --to-datetime 2026-12-03T00:00:00.000 {0}',
       ['--execute', '--apply', '--commit', '--force'], [0],
       '`--execute` 를 붙여야 오프셋이 실제로 바뀝니다. 옵션 없이 실행하면 --dry-run 처럼 결과만 보여 줍니다. 그룹에 활성 컨슈머가 있으면 실패하므로 먼저 멈춥니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# #PARTITIONS 칸이 0 인 줄의 CLIENT-ID 를 적는다
cat /srv/kafka/members.txt

cat > /tmp/idle.txt <<'EOF'
orders-app-2
orders-app-5
EOF

# 한 파티션은 그룹 안에서 컨슈머 하나만 읽는다. 파티션보다 많은 컨슈머는 놀고, 다른 컨슈머가 죽으면 대신 받는 예비가 될 뿐이다''',
    2: EX + '''# LAG 이 유난히 큰 줄 하나를 찾아 PARTITION 과 CLIENT-ID 를 적는다
cat /srv/kafka/describe.txt

cat > /tmp/hot.txt <<'EOF'
1
orders-app-2
EOF

# 한 파티션만 밀리면 컨슈머를 늘려도 소용없다(그 파티션은 여전히 하나가 읽는다). 특정 키에 메시지가 몰렸거나(핫 키) 그 컨슈머의 처리가 한 메시지에서 막혔는지 본다''',
    3: EX + '''# 파티션마다 지금 위치(CURRENT-OFFSET)에서 되돌릴 위치(NEW-OFFSET)를 뺀 만큼 다시 처리한다
cat /srv/kafka/describe.txt /srv/kafka/reset-dry-run.txt

echo $(( (517671 - 504385) + (537944 - 523040) + (506581 - 491388) + (525985 - 512108) )) > /tmp/replay.txt
cat /tmp/replay.txt

# 확인한 뒤 --dry-run 을 --execute 로 바꿔 실행한다. 그 전에 그룹의 컨슈머를 모두 멈춰야 한다(활성 그룹은 되돌릴 수 없다). 다시 처리해도 안전한지(멱등) 먼저 본다''',
    4: EX + '''cat /srv/kafka/status.txt

# 처리하는 동안에도 새 메시지가 들어오니, 1초에 줄어드는 양은 처리 속도에서 들어오는 속도를 뺀 값이다
awk 'BEGIN { print 759041 / (1548 - 1045) / 60 }'

# 소수점 아래가 있으면 올린다
echo 26 > /tmp/drain.txt

# 처리 속도만으로 나누면(lag/consume) 너무 짧게 잡는다. 따라잡는 시간이 보관 기간(retention)보다 길면 읽기 전에 메시지가 지워질 수 있다''',
    5: '''# 리더만이 아니라 따라오는 복제본까지 받은 뒤에 성공으로 친다. 멱등을 켜면 다시 보낸 메시지를 브로커가 걸러 낸다
```edit /srv/kafka/producer.properties
 value.serializer=org.apache.kafka.common.serialization.StringSerializer
-acks=1
+acks=all
 retries=3
-enable.idempotence=false
+enable.idempotence=true
 max.in.flight.requests.per.connection=5
```

cat /srv/kafka/producer.properties

# acks=all 이면 ISR 모두(최소 min.insync.replicas=2)가 받은 뒤 성공을 돌려준다. 멱등 프로듀서는 재시도해도 브로커가 순번으로 중복을 걸러 낸다.
# 멱등을 켜면 max.in.flight 는 5 이하, retries 는 0 보다 커야 한다''',
})

if __name__ == '__main__':
    preview(b)
