import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1200: 메시지 큐 단원 151(장애 대응) 실습 — 퀴즈 114(Kafka 문제 해결 상황집)를 손으로 해 보는 짝. 단원 끝(1007 뒤)에 둔다.
# 근거: 2026-12-15 미들웨어 나누기(docs/specs/spec_middleware_split.md) 뒤 메시지 큐 분야 실습 비율이 23.8% 로 가장 낮다.
#   백로그 gap_middleware.md K1("Kafka 상황집의 실습화: 114 는 터미널 0").
# 샌드박스 linux: Kafka 는 없다. 실제 명령의 출력·로그·설정 파일을 읽고 고치는 방식이다(1015·1007·89 와 같은 방식).
#   값은 실행마다 무작위이고 정답은 /var/tmp/.lab_answer 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다).
# 비교한 세트: 89(lag 합계·ISR 모자란 파티션·커넥터 오타·보관 기간 ms), 1007(리더 없는 파티션·선호 리더·Galera), 1015(노는 컨슈머·핫 파티션·
#   되돌리기 건수·따라잡는 시간·프로듀서 acks), 88(advertised 주소·보관 기간 설정). 겹치지 않는 장애만 골랐다:
#   없는 토픽 이름, 디스크를 먹는 토픽(du), 디스크가 찰 시각, poll 시간 초과로 도는 리밸런싱, 읽기 전에 지워진 메시지.

K = "/srv/kafka"
PREP = f"rm -rf {K} /tmp/*.txt /var/tmp/.lab_answer; mkdir -p {K}"


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


def first_line(f, n=1):
    return f'[ -s /var/tmp/.lab_answer ] && [ "$(grep . {f} | sed -n {n}p | tr -d " \\t")" = "$(sed -n {n}p /var/tmp/.lab_answer)" ]'


def one_value(f):
    return f'[ -s {f} ] && [ "$(grep -c . {f})" = 1 ] && ' + first_line(f)


def prop(path, key):
    # 같은 키가 여러 번 있으면 마지막 값이 쓰인다
    return f"grep -E '^[[:space:]]*{key}[[:space:]]*=' {path} | tail -n 1 | sed 's/^[^=]*=//; s/[[:space:]]//g'"


# 1: 앱이 없는 토픽 이름으로 보낸다
APP = """# 결제 서비스 프로듀서 설정
bootstrap.servers=kafka-0:9092,kafka-1:9092,kafka-2:9092
topic=payment
acks=all
enable.idempotence=true
"""
APPLOG = """2026-12-15 10:02:11 INFO  PaymentPublisher started, topic=payment
2026-12-15 10:02:12 WARN  [Producer clientId=payment-svc] Error while fetching metadata with correlation id 4 : {payment=UNKNOWN_TOPIC_OR_PARTITION}
2026-12-15 10:02:12 WARN  [Producer clientId=payment-svc] Error while fetching metadata with correlation id 5 : {payment=UNKNOWN_TOPIC_OR_PARTITION}
2026-12-15 10:03:12 ERROR PaymentPublisher send failed: org.apache.kafka.common.errors.TimeoutException: Topic payment not present in metadata after 60000 ms.
"""
TOPICS = "__consumer_offsets\norders\norder-events\npayments\npayments-retry\npayments-dlq\nshipments\n"
S1 = PREP + "; " + put(f"{K}/app.properties", APP) + "; " + put(f"{K}/app.log", APPLOG) + "; " + put(f"{K}/topics.txt", TOPICS)

# 2: 브로커 데이터 디렉터리. 파티션 디렉터리(토픽-번호)마다 로그 파일이 있다. 크기는 4KiB 단위, 한 토픽이 다른 토픽보다 1.3배 이상 크다
DISK = PREP + "; awk '" + r'''
BEGIN{ srand(); split("orders:6 clickstream:12 payments:3 audit-log:3 order-events:6", T, " ");
  do { for(i=1;i<=5;i++){ split(T[i], a, ":"); tot[i]=0;
         for(p=0;p<a[2];p++){ s=20+int(rand()*40); if(a[1]=="clickstream") s=4+int(rand()*10); if(a[1]=="audit-log" && p==1) s=s+int(rand()*150);
           sz[i,p]=s; tot[i]+=s } }
       best=1; for(i=2;i<=5;i++) if(tot[i]>tot[best]) best=i; second=0; for(i=1;i<=5;i++) if(i!=best && tot[i]>second) second=tot[i]
  } while(tot[best] < second*1.3);
  for(i=1;i<=5;i++){ split(T[i], a, ":");
    for(p=0;p<a[2];p++){ d="/srv/kafka/data/" a[1] "-" p; print "mkdir -p " d "; head -c " sz[i,p]*4096 " /dev/zero > " d "/00000000000000000000.log; : > " d "/00000000000000000000.index" } }
  for(p=0;p<10;p++){ d="/srv/kafka/data/__consumer_offsets-" p; print "mkdir -p " d "; head -c 4096 /dev/zero > " d "/00000000000000000000.log" }
  split(T[best], a, ":"); print "echo " a[1] " > /var/tmp/.lab_answer" }' | sh'''

# 3: 디스크가 가득 찰 때까지 남은 시간
FULL = PREP + "; awk '" + r'''
BEGIN{ srand(); size=1000; used=600+int(rand()*250); g=5+int(rand()*20); prev=used-g;
  printf "Filesystem      Size  Used Avail Use%% Mounted on\n/dev/sdb1      %dG  %dG  %dG  %d%% /var/lib/kafka\n", size, used, size-used, int(used*100/size) > "/srv/kafka/df.txt";
  printf "# du -s --block-size=1G /var/lib/kafka/data 를 한 시간마다 남긴 기록\n2026-12-15 09:00 %d\n2026-12-15 10:00 %d\n", prev, used > "/srv/kafka/usage.log";
  print int((size-used)/g) > "/var/tmp/.lab_answer" }' '''

# 4: 배치 하나를 처리하는 시간이 max.poll.interval.ms 를 넘겨 리밸런싱이 반복된다
CONS = """# 송장 처리 컨슈머
bootstrap.servers=kafka-0:9092,kafka-1:9092,kafka-2:9092
group.id=invoice
enable.auto.commit=false
max.poll.interval.ms=300000
max.poll.records=500
session.timeout.ms=45000
"""
POLL = PREP + "; " + put(f"{K}/consumer.properties", CONS) + "; awk '" + r'''
BEGIN{ srand(); worst=700+int(rand()*600); f="/srv/kafka/consumer.log"; t=0;
  for(i=1;i<=8;i++){ n=(i==5 || i==8)? 500 : 120+int(rand()*380); per=(i==5)? worst : 150+int(rand()*300); if(per>worst) per=worst;
    printf "2026-12-15 11:%02d:%02d INFO  InvoiceWorker batch done: records=%d elapsed_ms=%d\n", 10+i*3, int(rand()*60), n, n*per > f;
    if(n*per>300000){ printf "2026-12-15 11:%02d:%02d WARN  [Consumer clientId=invoice-1, groupId=invoice] consumer poll timeout has expired. This means the time between subsequent calls to poll() was longer than the configured max.poll.interval.ms, which typically implies that the poll loop is spending too much time processing messages. You can address this either by increasing max.poll.interval.ms or by reducing the maximum size of batches returned in poll() with max.poll.records.\n", 10+i*3, 59 > f;
      printf "2026-12-15 11:%02d:%02d INFO  [Consumer clientId=invoice-1, groupId=invoice] Member invoice-1-3f2a sending LeaveGroup request to coordinator kafka-1:9092 (id: 2147483646 rack: null) due to consumer poll timeout has expired.\n", 10+i*3, 59 > f } }
  print int(150000/worst) > "/var/tmp/.lab_answer" }' '''

# 5: 컨슈머가 멈춘 사이 보관 기간이 지나 읽기 전에 지워진 메시지
LOST = PREP + "; awk '" + r'''
BEGIN{ srand(); f="/srv/kafka/describe.txt"; g="/srv/kafka/earliest.txt"; t=0; n=0;
  printf "%-8s %-10s %-10s %-15s %-15s %-8s\n", "GROUP", "TOPIC", "PARTITION", "CURRENT-OFFSET", "LOG-END-OFFSET", "LAG" > f;
  for(p=0;p<6;p++){ e=900000+int(rand()*100000); c=300000+int(rand()*200000);
    lost=(p==1 || p==4 || (p==2 && rand()<0.5)); s=lost? c+1000+int(rand()*50000) : c-1000-int(rand()*50000);
    printf "%-8s %-10s %-10d %-15d %-15d %-8d\n", "audit", "audit-log", p, c, e, e-c > f;
    printf "audit-log:%d:%d\n", p, s > g; if(lost) t+=s-c }
  print t > "/var/tmp/.lab_answer" }' '''

b = SetBuilder(1200, 'Kafka 장애 손연습: 없는 토픽, 디스크를 먹는 토픽, 디스크가 찰 시각, 끝없는 리밸런싱, 읽기 전에 지워진 메시지',
               '퀴즈 114 에서 본 Kafka 장애를 로그·명령 출력·설정 파일로 직접 풀어 봅니다. 이 실습 환경에는 Kafka 가 없어서 실제 명령의 출력과 브로커 데이터 디렉터리를 흉내 낸 파일을 읽고 고칩니다.',
               'linux', '메시지 큐', 151, 123, '🧯',
               [{"title": "Kafka 운영: 컨슈머 그룹 관리", "url": "https://kafka.apache.org/documentation/#basic_ops_consumer_group"},
                {"title": "Kafka 컨슈머 설정 (max.poll.interval.ms, max.poll.records)", "url": "https://kafka.apache.org/documentation/#consumerconfigs"},
                {"title": "Kafka 토픽 설정 (retention.ms)", "url": "https://kafka.apache.org/documentation/#topicconfigs"}], 1200)
b.use_case = '메시지가 안 나가거나, 브로커 디스크가 차오르거나, 컨슈머 그룹이 계속 리밸런싱하거나, 처리하지 못한 메시지가 사라졌을 때 원인과 규모를 빨리 짚을 수 있어요.'

# 1
b.nt('보낼 토픽이 없다는 프로듀서',
     f'결제 서비스가 결제 이벤트를 하나도 보내지 못하고 있습니다. 서비스 로그는 `{K}/app.log`, 설정은 `{K}/app.properties`, `kafka-topics --list` 결과는 `{K}/topics.txt` 에 있습니다. 이 클러스터는 토픽을 자동으로 만들지 않습니다. 결제 이벤트 원본이 가는 토픽으로 설정의 토픽 이름을 고치세요. 다른 설정은 그대로 둡니다.',
     '로그의 `UNKNOWN_TOPIC_OR_PARTITION` 앞에 적힌 이름과 토픽 목록을 비교해 보세요. 재시도·DLQ 토픽은 원본이 아닙니다.',
     f"grep UNKNOWN {K}/app.log\ncat {K}/topics.txt\nsed -i 's/^topic=payment$/topic=payments/' {K}/app.properties\ncat {K}/app.properties\n\n# 브로커가 토픽을 자동으로 만들지 않으면(auto.create.topics.enable=false) 오타 난 이름은 메타데이터 조회에서 계속 실패하다가 시간 초과가 난다.\n# 자동 생성이 켜져 있으면 오히려 기본 설정(파티션 1개 등)의 엉뚱한 토픽이 조용히 생기므로 더 늦게 발견된다",
     S1,
     [chk('토픽 이름이 결제 이벤트 원본 토픽이다', f'[ "$({prop(f"{K}/app.properties", "topic")})" = payments ] && [ "$(grep -cE "^[[:space:]]*topic[[:space:]]*=" {K}/app.properties)" = 1 ]'),
      chk('다른 설정은 그대로다', f'[ "$({prop(f"{K}/app.properties", "bootstrap\\.servers")})" = kafka-0:9092,kafka-1:9092,kafka-2:9092 ] && [ "$({prop(f"{K}/app.properties", "acks")})" = all ] && [ "$({prop(f"{K}/app.properties", "enable\\.idempotence")})" = true ]')])

# 2
b.nt('디스크를 가장 많이 쓰는 토픽',
     f'브로커 디스크가 빠르게 차고 있습니다. 브로커 데이터 디렉터리를 흉내 낸 `{K}/data` 에는 파티션마다 `토픽이름-파티션번호` 디렉터리가 있습니다(실제는 GB 단위지만 여기서는 작게 만들었습니다). 파티션을 모두 더했을 때 디스크를 가장 많이 쓰는 토픽 이름을 `/tmp/top_topic.txt` 에 쓰세요.',
     '`du -s 디렉터리들` 은 디렉터리마다 쓰는 용량(KB)을 보여 줍니다. 디렉터리 이름 끝의 `-숫자` 를 떼면 토픽 이름이고, 토픽 이름 안에도 `-` 가 있을 수 있습니다.',
     f"du -s {K}/data/* | sort -n | tail\ndu -s {K}/data/* | awk '{{t=$2; sub(\".*/\", \"\", t); sub(/-[0-9]+$/, \"\", t); s[t]+=$1}} END{{for(k in s) print s[k], k}}' | sort -n | tail -n 1 | awk '{{print $2}}' > /tmp/top_topic.txt\ncat /tmp/top_topic.txt\n\n# 파티션 하나만 보면 다른 토픽이 커 보일 수 있다. 토픽 단위로 더해야 보관 기간(retention.ms)이나 압축을 손볼 대상이 나온다",
     DISK,
     [chk('토픽 이름을 하나 썼다', '[ -s /tmp/top_topic.txt ] && [ "$(grep -c . /tmp/top_topic.txt)" = 1 ]'),
      chk('파티션을 더한 용량이 가장 큰 토픽이다', first_line('/tmp/top_topic.txt'))])

# 3
b.nt('디스크가 가득 차기까지 남은 시간',
     f'`{K}/df.txt` 는 브로커 데이터 디스크의 지금 `df -h` 결과이고, `{K}/usage.log` 는 한 시간 간격으로 남긴 데이터 디렉터리 사용량(GB)입니다. 지금처럼 늘어난다면 몇 시간 뒤에 디스크가 가득 찰까요? 소수점 아래는 버린 정수를 `/tmp/hours.txt` 에 쓰세요.',
     '남은 용량은 df 의 Avail 칸입니다. 한 시간에 늘어나는 양은 기록 두 줄의 차이입니다.',
     f"cat {K}/df.txt {K}/usage.log\nav=$(awk 'NR==2{{print $4+0}}' {K}/df.txt)\ngrowth=$(awk '!/^#/{{v[++n]=$3}} END{{print v[n]-v[n-1]}}' {K}/usage.log)\necho $((av / growth)) > /tmp/hours.txt\ncat /tmp/hours.txt\n\n# 브로커 디스크가 가득 차면 그 로그 디렉터리가 오프라인이 되고 브로커가 멈출 수 있다. 그 전에 큰 토픽의 retention 을 줄이거나 디스크를 늘린다",
     FULL,
     [chk('남은 시간을 썼다', one_value('/tmp/hours.txt'))])

# 4
b.nt('poll 시간 초과로 반복되는 리밸런싱',
     f'송장 컨슈머 그룹이 몇 분마다 리밸런싱하며 같은 송장을 다시 처리합니다. 로그는 `{K}/consumer.log`, 설정은 `{K}/consumer.properties` 입니다. 로그의 배치 기록에서 레코드 하나를 처리하는 데 가장 오래 걸린 시간(밀리초, elapsed_ms ÷ records)을 찾고, 그 속도로도 배치 하나가 `max.poll.interval.ms` 의 절반 안에 끝나는 가장 큰 `max.poll.records` 로 고치세요. `max.poll.interval.ms` 와 다른 설정은 그대로 둡니다.',
     '배치마다 elapsed_ms 를 records 로 나눠 가장 큰 값을 찾습니다. 절반 시간(밀리초)을 그 값으로 나누고 소수점 아래를 버립니다.',
     f"grep -c LeaveGroup {K}/consumer.log\nworst=$(awk '/batch done/{{split($7,r,\"=\"); split($8,e,\"=\"); v=e[2]/r[2]; if(v>m) m=v}} END{{print m}}' {K}/consumer.log)\nn=$(awk -v w=$worst 'BEGIN{{print int(300000/2/w)}}')\nsed -i \"s/^max.poll.records=.*/max.poll.records=$n/\" {K}/consumer.properties\ncat {K}/consumer.properties\n\n# poll() 사이가 max.poll.interval.ms 를 넘으면 컨슈머는 그룹에서 빠지고(LeaveGroup) 파티션이 다른 컨슈머로 넘어간다. 커밋 전이던 배치는 다시 처리된다.\n# 한 번에 받는 양을 줄이면 배치가 짧아진다. 간격을 늘리는 방법도 있지만 진짜 멈춘 컨슈머를 알아채는 시간도 함께 늘어난다",
     POLL,
     [chk('max.poll.records 를 조건에 맞는 가장 큰 값으로 고쳤다', f'[ -s /var/tmp/.lab_answer ] && [ "$({prop(f"{K}/consumer.properties", "max\\.poll\\.records")})" = "$(cat /var/tmp/.lab_answer)" ]'),
      chk('max.poll.interval.ms 와 다른 설정은 그대로다', f'[ "$({prop(f"{K}/consumer.properties", "max\\.poll\\.interval\\.ms")})" = 300000 ] && [ "$({prop(f"{K}/consumer.properties", "group\\.id")})" = invoice ] && [ "$({prop(f"{K}/consumer.properties", "enable\\.auto\\.commit")})" = false ] && [ "$({prop(f"{K}/consumer.properties", "session\\.timeout\\.ms")})" = 45000 ]')])

# 5
b.nt('읽기 전에 지워진 메시지',
     f'감사 로그 컨슈머 그룹 `audit` 이 며칠 멈춰 있다가 다시 붙었습니다. 그룹 상태는 `{K}/describe.txt`, 파티션마다 지금 남아 있는 가장 오래된 오프셋(`kafka-get-offsets --time -2` 결과, `토픽:파티션:오프셋` 꼴)은 `{K}/earliest.txt` 에 있습니다. 보관 기간이 지나 그룹이 읽기도 전에 지워진 메시지 수의 합을 `/tmp/lost.txt` 에 숫자 하나로 쓰세요.',
     '그룹이 다음에 읽을 오프셋(CURRENT-OFFSET)이 남아 있는 가장 오래된 오프셋보다 작으면, 그 사이의 메시지는 이미 지워졌습니다. 그렇지 않은 파티션은 잃은 것이 없습니다.',
     f"cat {K}/describe.txt {K}/earliest.txt\nawk 'NR==FNR{{split($0,a,\":\"); early[a[2]]=a[3]; next}} FNR>1 && $4<early[$3] {{t+=early[$3]-$4}} END{{print t+0}}' {K}/earliest.txt {K}/describe.txt > /tmp/lost.txt\ncat /tmp/lost.txt\n\n# 이런 파티션을 다시 읽으면 오프셋이 범위 밖이라 auto.offset.reset 에 따라 earliest(남은 것부터) 나 latest(지금부터)로 옮겨진다. 어느 쪽이든 지워진 구간은 되살릴 수 없다.\n# 컨슈머가 오래 멈출 수 있는 토픽은 보관 기간을 그만큼 길게 잡거나 lag 알림을 둔다",
     LOST,
     [chk('지워진 메시지 수를 썼다', one_value('/tmp/lost.txt'))])

b.choice('클러스터 ID 가 다르다며 뜨지 않는 브로커',
         '디스크를 교체한 뒤 브로커 하나가 `InconsistentClusterIdException: The Cluster ID ... doesn\'t match stored clusterId ... in meta.properties` 를 남기고 바로 꺼집니다. 먼저 할 일로 가장 알맞은 것은?',
         '이 브로커의 데이터 디렉터리에 적힌 클러스터 ID 와, 브로커가 접속한 클러스터의 ID 가 다르다는 뜻입니다.',
         ['붙인 디스크와 설정이 이 클러스터 것인지 확인한다 (다른 클러스터의 데이터 디렉터리를 붙였거나 다른 클러스터를 가리키는지)',
          'meta.properties 의 클러스터 ID 를 오류에 나온 값으로 바로 고치고 다시 띄운다',
          '클러스터의 모든 브로커를 새 클러스터 ID 로 다시 포맷한다',
          '컨슈머 그룹의 오프셋을 처음으로 되돌린다'], 0,
         '데이터 디렉터리의 `meta.properties` 에는 그 디렉터리를 처음 쓴 클러스터의 ID 가 적혀 있습니다. 다른 클러스터의 디스크를 붙였거나 설정이 다른 클러스터(또는 다른 ZooKeeper 경로·KRaft 컨트롤러)를 가리키면 이 오류가 납니다. 브로커가 엉뚱한 데이터를 섞지 않게 막는 장치라서, 원인을 확인하기 전에 ID 를 고쳐 띄우면 다른 클러스터의 데이터가 섞이거나 지워질 수 있습니다. 클러스터 전체를 다시 포맷하면 모든 데이터를 잃습니다. 오프셋은 이 오류와 관계가 없습니다.')

b.fill('토픽 하나의 보관 기간 줄이기',
       '디스크를 가장 많이 쓰는 `clickstream` 토픽만 보관 기간을 하루(86400000ms)로 줄이려 합니다. 브로커 기본값은 그대로 둡니다. 빈칸에 들어갈 옵션은?',
       '토픽에 설정 하나를 더하거나 바꾸는 옵션입니다.',
       'kafka-configs --bootstrap-server kafka-0:9092 --alter --entity-type topics --entity-name clickstream {0} retention.ms=86400000',
       ['--add-config', '--set-config', '--config', '--update-config'], [0],
       '`kafka-configs --alter ... --add-config 키=값` 이 토픽 단위 설정을 더하거나 바꿉니다(지우는 것은 `--delete-config`). 토픽 설정은 브로커 기본값(log.retention.hours)보다 우선합니다. 줄인 뒤 오래된 세그먼트는 브로커의 정리 주기에 맞춰 지워지므로 디스크가 바로 줄지 않을 수 있습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''grep UNKNOWN /srv/kafka/app.log
cat /srv/kafka/topics.txt

# 로그에 없다고 나온 이름을, 토픽 목록에 있는 결제 이벤트 원본 토픽의 이름으로 바꾼다
```edit /srv/kafka/app.properties
 bootstrap.servers=kafka-0:9092,kafka-1:9092,kafka-2:9092
-topic=payment
+topic=payments
 acks=all
```

cat /srv/kafka/app.properties

# 브로커가 토픽을 자동으로 만들지 않으면(auto.create.topics.enable=false) 오타 난 이름은 메타데이터 조회에서 계속 실패하다가 시간 초과가 난다.
# 자동 생성이 켜져 있으면 오히려 기본 설정(파티션 1개 등)의 엉뚱한 토픽이 조용히 생기므로 더 늦게 발견된다''',
    2: EX + '''# 어떤 토픽이 있는지 보고, 토픽마다 파티션을 모두 더한 크기를 잰다(-c 가 마지막에 합계를 찍는다)
ls /srv/kafka/data
for t in __consumer_offsets audit-log clickstream order-events orders payments; do echo "$t $(du -sc /srv/kafka/data/$t-* | tail -1)"; done

echo 'order-events' > /tmp/top_topic.txt

# 파티션 하나만 보면 다른 토픽이 커 보일 수 있다. 토픽 단위로 더해야 보관 기간(retention.ms)이나 압축을 손볼 대상이 나온다''',
    3: EX + '''cat /srv/kafka/df.txt /srv/kafka/usage.log

# 남은 공간(Avail)을 한 시간에 늘어난 양으로 나눈다. 셸의 나눗셈은 소수점 아래를 버린다
echo $(( 328 / (672 - 659) )) > /tmp/hours.txt
cat /tmp/hours.txt

# 브로커 디스크가 가득 차면 그 로그 디렉터리가 오프라인이 되고 브로커가 멈출 수 있다. 그 전에 큰 토픽의 retention 을 줄이거나 디스크를 늘린다''',
    4: EX + '''grep 'batch done' /srv/kafka/consumer.log
cat /srv/kafka/consumer.properties

# elapsed_ms 를 records 로 나눠 보면 records=500 elapsed_ms=350500 인 배치가 가장 느리다.
# max.poll.interval.ms 의 절반(150000) 동안 그 속도로 몇 개를 처리할 수 있는지 센다
echo $(( 150000 * 500 / 350500 ))

# 나온 수를 한 번에 받는 상한으로 쓴다
```edit /srv/kafka/consumer.properties
-max.poll.records=500
+max.poll.records=213
```

cat /srv/kafka/consumer.properties

# poll() 사이가 max.poll.interval.ms 를 넘으면 컨슈머는 그룹에서 빠지고(LeaveGroup) 파티션이 다른 컨슈머로 넘어간다. 커밋 전이던 배치는 다시 처리된다.
# 한 번에 받는 양을 줄이면 배치가 짧아진다. 간격을 늘리는 방법도 있지만 진짜 멈춘 컨슈머를 알아채는 시간도 함께 늘어난다''',
    5: EX + '''cat /srv/kafka/describe.txt /srv/kafka/earliest.txt

# 남은 첫 오프셋이 그룹의 CURRENT-OFFSET 보다 뒤인 파티션만 고른다. 그 차이가 읽기 전에 지워진 수다
echo $(( (473545 - 450732) + (327115 - 316576) )) > /tmp/lost.txt
cat /tmp/lost.txt

# 이런 파티션을 다시 읽으면 오프셋이 범위 밖이라 auto.offset.reset 에 따라 earliest(남은 것부터) 나 latest(지금부터)로 옮겨진다. 어느 쪽이든 지워진 구간은 되살릴 수 없다.
# 컨슈머가 오래 멈출 수 있는 토픽은 보관 기간을 그만큼 길게 잡거나 lag 알림을 둔다''',
})

if __name__ == '__main__':
    preview(b)
