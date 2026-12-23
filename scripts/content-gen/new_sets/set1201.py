import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1201: 메시지 큐 단원 151(장애 대응) 실습 — RabbitMQ 장애. 1200(Kafka 장애) 뒤에 둔다.
# 근거: 2026-12-15 미들웨어 나누기 뒤 메시지 큐 실습 비율 23.8%. 백로그 gap_middleware.md R2("RabbitMQ 문제 해결 상황집").
# 샌드박스 linux: RabbitMQ 는 없다. rabbitmqctl·rabbitmq-diagnostics 출력과 소비자 로그·정의 파일을 읽고 고치는 방식이다(1012 와 같은 방식).
#   값은 실행마다 무작위이고 정답은 /var/tmp/.lab_answer 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다).
# 비교한 세트: 66(퀴즈: 구조·ack·prefetch·durable·DLX), 1012(소비자 없는 큐·unacked·topic 패턴·재시작하면 사라질 큐·DLX 넣기).
#   겹치지 않게 장애만 골랐다: 메모리 알람으로 막힌 발행, 연결 누수, 끝없이 다시 오는 메시지(poison), 배달 횟수 상한, 과반을 잃은 쿼럼 큐.

R = "/srv/rabbit"
PREP = f"rm -rf {R} /tmp/*.txt /var/tmp/.lab_answer; mkdir -p {R}"


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


def same_sorted(f):
    return '[ -s /var/tmp/.lab_answer ] && [ "$(tr -s " \\t\\n" "\\n" < ' + f + ' | grep . | sort | tr "\\n" " ")" = "$(tr -s " \\t\\n" "\\n" < /var/tmp/.lab_answer | grep . | sort | tr "\\n" " ")" ]'


def first_line(f, n=1):
    return f'[ -s /var/tmp/.lab_answer ] && [ "$(grep . {f} | sed -n {n}p | tr -d " \\t")" = "$(sed -n {n}p /var/tmp/.lab_answer)" ]'


# 1: 메모리 알람이 난 노드와, 그 때문에 막힌 발행 연결 수
ALARM = PREP + "; awk '" + r'''
BEGIN{ srand(); a=int(rand()*3)+1; f="/srv/rabbit/alarms.txt"; g="/srv/rabbit/connections.txt"; nb=0;
  for(i=1;i<=3;i++){ printf "Asking node rabbit@mq%d to report any known resource alarms ...\n", i > f;
    if(i==a) printf "Node rabbit@mq%d reported 1 alarms\nMemory alarm on node rabbit@mq%d\n\n", i, i > f; else printf "Node rabbit@mq%d reported no alarms\n\n", i > f }
  print "Listing connections ...\nname\tuser\tstate\tchannels" > g;
  for(i=1;i<=24;i++){ r=rand(); s=(r<0.45)? "blocked" : (r<0.6? "blocking" : "running"); if(i==1) s="blocked"; if(s=="blocked") nb++;
    printf "192.0.2.%d:%d -> 192.0.2.%d:5672\t%s\t%s\t%d\n", 10+int(rand()*40), 40000+int(rand()*20000), 100+a, (i%3? "order-api" : "batch"), s, 1+int(rand()*4) > g }
  print "rabbit@mq" a "\n" nb > "/var/tmp/.lab_answer" }' '''

# 2: 연결을 닫지 않는 클라이언트(연결 누수)
LEAK = PREP + "; awk '" + r'''
BEGIN{ srand(); h=int(rand()*5)+1; g="/srv/rabbit/connections.txt"; print "Listing connections ...\nuser\tpeer_host\tpeer_port\tchannels" > g;
  for(i=1;i<=5;i++){ n=(i==h)? 300+int(rand()*200) : 3+int(rand()*12); c[i]=n;
    for(j=1;j<=n;j++) printf "%s\t192.0.2.%d\t%d\t%d\n", (i%2? "order-api" : "mail-worker"), 20+i, 40000+j, (i==h? 1 : 1+int(rand()*8)) > g }
  print "192.0.2." (20+h) "\n" c[h] > "/var/tmp/.lab_answer" }' '''

# 3: nack(requeue) 로 같은 메시지가 끝없이 다시 온다
POISON = PREP + "; awk '" + r'''
BEGIN{ srand(); f="/srv/rabbit/consumer.log"; np=2+int(rand()*2); ans=""; tag=0;
  for(k=1;k<=np;k++){ pid[k]=sprintf("inv-%05d", 10000+int(rand()*89999)); ans=ans pid[k] "\n" }
  for(r=1;r<=12;r++){
    for(k=1;k<=np;k++){ tag++; printf "2026-12-15 13:%02d:%02d WARN  invoice-worker delivery_tag=%d message_id=%s redelivered=%s result=nack requeue=true error=\"amount is not a number\"\n", int(r*4), int(rand()*60), tag, pid[k], (r>1? "true" : "false") > f }
    for(j=1;j<=4;j++){ tag++; printf "2026-12-15 13:%02d:%02d INFO  invoice-worker delivery_tag=%d message_id=inv-%05d redelivered=false result=ack\n", int(r*4), int(rand()*60), tag, 10000+int(rand()*89999) > f } }
  printf "%s", ans > "/var/tmp/.lab_answer" }' '''

# 4: 쿼럼 큐에 배달 횟수 상한을 넣는다
DEFS = """{
  "queues": [
    {
      "name": "invoice.process",
      "vhost": "/",
      "durable": true,
      "auto_delete": false,
      "arguments": {
        "x-queue-type": "quorum",
        "x-dead-letter-exchange": "invoice.dlx"
      }
    },
    {
      "name": "invoice.dead",
      "vhost": "/",
      "durable": true,
      "auto_delete": false,
      "arguments": {
        "x-queue-type": "quorum"
      }
    }
  ]
}
"""
S4 = PREP + "; " + put(f"{R}/definitions.json", DEFS)


def q_arg(qname, key):
    return ("python3 -c 'import json,sys; d=json.load(open(\"" + R + "/definitions.json\")); q=[q for q in d[\"queues\"] if q[\"name\"]==\"" + qname + "\"]; "
            "print(json.dumps(q[0][\"arguments\"].get(\"" + key + "\")) if len(q)==1 else \"MISSING\")'")


# 5: 멤버 과반이 내려가 쓸 수 없는 쿼럼 큐. 노드 5대 중 2대가 내려갔다. 복제본 3개인 큐는 두 노드가 모두 그 큐의 멤버일 때만 멈춘다
QUORUM = PREP + "; awk '" + r'''
BEGIN{ srand(); g="/srv/rabbit/quorum.txt"; split("order.created payment.done invoice.process mail.send audit.log report.build sms.send", n, " ");
  do { d1=int(rand()*5)+1; do { d2=int(rand()*5)+1 } while(d2==d1); ans=""; cnt=0;
    for(i=1;i<=7;i++){ m[i]=(i==7)? 5 : 3; for(k=1;k<=5;k++) in_[i,k]=0;
      if(m[i]==5) for(k=1;k<=5;k++) in_[i,k]=1; else { c=0; while(c<3){ k=int(rand()*5)+1; if(!in_[i,k]){ in_[i,k]=1; c++ } } }
      up=0; for(k=1;k<=5;k++) if(in_[i,k] && k!=d1 && k!=d2) up++;
      if(up*2<=m[i]) { ans=ans n[i] "\n"; cnt++ } }
  } while(cnt<1 || cnt>4);
  print "Timeout: 60.0 seconds ...\nListing queues for vhost / ...\nname\ttype\tleader\tmembers\tonline" > g;
  for(i=1;i<=7;i++){ mem=""; on=""; lead="";
    for(k=1;k<=5;k++) if(in_[i,k]){ mem=mem (mem==""? "" : ",") "rabbit@mq" k; if(k!=d1 && k!=d2){ on=on (on==""? "" : ",") "rabbit@mq" k } }
    up=split(on, tmp, ","); if(up*2>m[i]) lead=tmp[1]; else lead="rabbit@mq" (in_[i,d1]? d1 : d2);
    printf "%s\tquorum\t%s\t[%s]\t[%s]\n", n[i], lead, mem, on > g }
  printf "%s", ans > "/var/tmp/.lab_answer" }' '''

b = SetBuilder(1201, 'RabbitMQ 장애 손연습: 메모리 알람으로 막힌 발행, 연결 누수, 끝없이 다시 오는 메시지, 배달 횟수 상한, 과반을 잃은 쿼럼 큐',
               '퀴즈 66 과 실습 1012 에서 다룬 RabbitMQ 를 장애 상황에서 다시 봅니다. 이 실습 환경에는 RabbitMQ 가 없어서 rabbitmqctl·rabbitmq-diagnostics 출력과 소비자 로그, 정의 파일을 읽고 고칩니다.',
               'linux', '메시지 큐', 151, 123, '🐇',
               [{"title": "RabbitMQ: Memory and Disk Alarms", "url": "https://www.rabbitmq.com/docs/alarms"},
                {"title": "RabbitMQ: Connections (blocked)", "url": "https://www.rabbitmq.com/docs/connection-blocked"},
                {"title": "RabbitMQ: Quorum Queues (poison message handling)", "url": "https://www.rabbitmq.com/docs/quorum-queues"},
                {"title": "rabbitmqctl", "url": "https://www.rabbitmq.com/docs/man/rabbitmqctl.8"}], 1201)
b.use_case = '발행이 갑자기 멈추거나, 연결 수가 계속 늘거나, 같은 메시지가 끝없이 재처리되거나, 노드가 내려간 뒤 큐가 응답하지 않을 때 원인을 짚을 수 있어요.'

# 1
b.nt('메모리 알람으로 막힌 발행',
     f'주문 API 가 메시지를 보내다가 멈춘 채 응답하지 않습니다. 세 노드의 `rabbitmq-diagnostics alarms` 결과가 `{R}/alarms.txt`, `rabbitmqctl list_connections name user state channels` 결과가 `{R}/connections.txt` 에 있습니다. 알람이 난 노드 이름(`rabbit@...`)을 `/tmp/alarm.txt` 첫 줄에, 지금 발행이 막힌(`blocked`) 연결 수를 둘째 줄에 쓰세요.',
     '알람이 나면 브로커는 발행하는 연결을 멈춥니다. state 칸에서 `blocked` 와 `blocking` 은 다릅니다. `blocking` 은 아직 발행하지 않아 막히지 않은 연결입니다.',
     f"grep -i alarm {R}/alarms.txt\nawk '/Memory alarm|disk space alarm/{{print $NF}}' {R}/alarms.txt > /tmp/alarm.txt\nawk -F'\\t' '$3==\"blocked\"' {R}/connections.txt | wc -l >> /tmp/alarm.txt\ncat /tmp/alarm.txt\n\n# 메모리가 vm_memory_high_watermark 를 넘거나 디스크 여유가 disk_free_limit 아래로 내려가면 클러스터 전체의 발행이 멈춘다(소비는 계속된다).\n# 소비자를 살리거나 늘려 큐를 비우는 것이 먼저다. 상한만 올리면 노드가 메모리 부족으로 죽을 수 있다",
     ALARM,
     [chk('/tmp/alarm.txt 가 두 줄이다', '[ "$(grep -c . /tmp/alarm.txt)" = 2 ]'),
      chk('알람이 난 노드가 맞다', first_line('/tmp/alarm.txt', 1)),
      chk('막힌 연결 수가 맞다', first_line('/tmp/alarm.txt', 2))])

# 2
b.nt('연결을 닫지 않는 클라이언트',
     f'브로커의 연결 수가 계속 늘어 파일 디스크립터 한도에 가까워졌습니다. `rabbitmqctl list_connections user peer_host peer_port channels` 결과가 `{R}/connections.txt` 에 있습니다. 연결을 가장 많이 연 클라이언트 주소(peer_host)를 `/tmp/leak.txt` 첫 줄에, 그 주소의 연결 수를 둘째 줄에 쓰세요.',
     '처음 두 줄은 안내와 칸 이름입니다. 주소별로 줄 수를 세어 보세요(`sort | uniq -c`).',
     f"awk -F'\\t' 'NR>2{{print $2}}' {R}/connections.txt | sort | uniq -c | sort -n | tail -n 1 | awk '{{print $2; print $1}}' > /tmp/leak.txt\ncat /tmp/leak.txt\n\n# 요청마다 연결을 새로 열고 닫지 않는 코드가 흔한 원인이다. 연결은 오래 쓰고, 일은 채널로 나눈다.\n# 연결마다 채널이 하나뿐이면 연결을 다시 쓰지 않는다는 신호다",
     LEAK,
     [chk('/tmp/leak.txt 가 두 줄이다', '[ "$(grep -c . /tmp/leak.txt)" = 2 ]'),
      chk('연결을 가장 많이 연 주소다', first_line('/tmp/leak.txt', 1)),
      chk('그 주소의 연결 수가 맞다', first_line('/tmp/leak.txt', 2))])

# 3
b.nt('끝없이 다시 오는 메시지',
     f'송장 소비자의 CPU 가 계속 높은데 처리량은 늘지 않습니다. 소비자 로그 `{R}/consumer.log` 를 보면 처리하지 못한 메시지를 `nack`(`requeue=true`)로 큐에 되돌리고 있습니다. 같은 메시지가 계속 되돌아와 다시 실패하는 메시지의 message_id 를 한 줄에 하나씩 `/tmp/poison.txt` 에 쓰세요.',
     '`result=nack` 줄만 골라 message_id 별로 몇 번 나왔는지 세어 보세요. 한 번 실패하고 끝난 메시지는 없습니다.',
     f"grep -c 'result=nack' {R}/consumer.log\ngrep 'result=nack' {R}/consumer.log | grep -o 'message_id=[^ ]*' | sort | uniq -c | awk '$1>1{{sub(\"message_id=\", \"\", $2); print $2}}' > /tmp/poison.txt\ncat /tmp/poison.txt\n\n# 고칠 수 없는 메시지(형식 오류)를 requeue 하면 큐 맨 앞에 다시 와서 영원히 실패한다(poison message).\n# 몇 번 실패하면 requeue=false 로 거절해 DLX 로 보내거나, 쿼럼 큐의 배달 횟수 상한을 둔다",
     POISON,
     [chk('/tmp/poison.txt 를 썼다', '[ -s /tmp/poison.txt ]'),
      chk('계속 되돌아오는 메시지를 모두, 그것만 골랐다', same_sorted('/tmp/poison.txt'))])

# 4
b.nt('쿼럼 큐에 배달 횟수 상한 두기',
     f'앞 문제의 송장 큐 `invoice.process` 는 쿼럼 큐입니다. 정의 파일 `{R}/definitions.json` 을 고쳐, 한 메시지가 처리되지 못하고 되돌아온 횟수가 5번을 넘으면 이미 설정된 DLX 로 보내게 하세요. 큐의 `arguments` 에 배달 횟수 상한 `x-delivery-limit` 를 숫자 5 로 넣습니다. 다른 설정은 그대로 두고, 파일은 올바른 JSON 이어야 합니다.',
     '`"x-dead-letter-exchange": "invoice.dlx"` 줄 끝에 쉼표를 붙이고 다음 줄에 새 인자를 넣으면 됩니다. 숫자는 따옴표 없이 씁니다. `python3 -m json.tool 파일` 로 JSON 이 맞는지 확인할 수 있습니다.',
     f"sed -i 's/\"x-dead-letter-exchange\": \"invoice.dlx\"/\"x-dead-letter-exchange\": \"invoice.dlx\",\\n        \"x-delivery-limit\": 5/' {R}/definitions.json\npython3 -m json.tool {R}/definitions.json\n\n# 쿼럼 큐는 메시지마다 되돌아온(실패한 배달) 횟수를 센다. 상한을 넘으면 메시지를 버리거나, DLX 가 있으면 그쪽으로 보낸다.\n# 실제로는 정의 파일 대신 정책으로 거는 경우가 많다: rabbitmqctl set_policy ... '{{\"delivery-limit\":5}}' --apply-to quorum_queues",
     S4,
     [chk('파일이 올바른 JSON 이다', f'python3 -m json.tool {R}/definitions.json > /dev/null'),
      chk('invoice.process 의 배달 횟수 상한이 5 다', f'[ "$({q_arg("invoice.process", "x-delivery-limit")})" = 5 ]'),
      chk('큐 종류와 DLX 는 그대로다', f'[ "$({q_arg("invoice.process", "x-queue-type")})" = \'"quorum"\' ] && [ "$({q_arg("invoice.process", "x-dead-letter-exchange")})" = \'"invoice.dlx"\' ]'),
      chk('다른 큐는 그대로다', f'[ "$({q_arg("invoice.dead", "x-delivery-limit")})" = null ] && [ "$({q_arg("invoice.dead", "x-queue-type")})" = \'"quorum"\' ]')])

# 5
b.nt('과반을 잃은 쿼럼 큐',
     f'노드 다섯 대 중 두 대가 함께 내려간 뒤 일부 큐만 응답하지 않습니다. `rabbitmqctl list_queues name type leader members online` 결과가 `{R}/quorum.txt` 에 있습니다. members 는 큐의 복제본이 있는 노드, online 은 그중 지금 살아 있는 노드입니다. leader 칸은 마지막으로 알려진 리더라서 그 노드가 내려가 있어도 남아 있을 수 있습니다. 살아 있는 복제본이 과반이 안 돼 쓸 수 없는 큐 이름을 한 줄에 하나씩 `/tmp/unavailable.txt` 에 쓰세요. 없으면 `NONE` 을 쓰세요.',
     '복제본이 3개면 2개, 5개면 3개가 살아 있어야 리더를 뽑고 쓸 수 있습니다. 대괄호 안의 노드 수를 쉼표로 세어 보세요.',
     f"awk -F'\\t' 'NR>3{{gsub(/[][]/, \"\", $4); gsub(/[][]/, \"\", $5); m=split($4, a, \",\"); o=($5==\"\")? 0 : split($5, b, \",\"); if(o*2<=m) print $1}}' {R}/quorum.txt > /tmp/unavailable.txt\n[ -s /tmp/unavailable.txt ] || echo NONE > /tmp/unavailable.txt\ncat /tmp/unavailable.txt\n\n# 쿼럼 큐는 Raft 로 복제본 과반이 동의해야 쓰고 읽는다. 과반을 잃으면 리더를 뽑지 못해 그 큐만 멈춘다(데이터는 남은 복제본에 있다).\n# 내려간 노드를 되살리는 것이 먼저다. 복제본을 5개로 둔 큐는 두 대가 내려가도 버틴다",
     QUORUM,
     [chk('/tmp/unavailable.txt 를 썼다', '[ -s /tmp/unavailable.txt ]'),
      chk('쓸 수 없는 큐를 모두, 그것만 골랐다', same_sorted('/tmp/unavailable.txt'))])

b.choice('디스크 알람이 났을 때',
         '한 노드에서 `Free disk space alarm` 이 났습니다. 이때 클러스터에서 일어나는 일로 맞는 것은?',
         '알람은 노드 하나에서 났지만, 막히는 범위를 생각해 보세요.',
         ['클러스터 전체에서 발행이 멈추고, 소비는 계속된다',
          '알람이 난 노드의 큐만 지워져 디스크를 비운다',
          '소비가 멈추고, 발행은 계속된다',
          '알람이 난 노드만 클러스터에서 빠지고 나머지는 평소처럼 받는다'], 0,
         '메모리·디스크 알람은 어느 노드에서 나든 클러스터 전체의 발행 연결을 막습니다(blocked). 소비자는 계속 받을 수 있습니다. 디스크 알람은 디스크 여유가 disk_free_limit 위로 돌아와야 풀리므로, 큐를 비우거나 디스크를 늘립니다. 브로커가 큐를 지우거나 노드를 스스로 빼지는 않습니다. 디스크 알람은 기본값(50MB)이 너무 작아 운영에서는 disk_free_limit 를 메모리 크기 정도로 올려 둡니다.')

b.fill('정책을 쿼럼 큐에만 걸기',
       '`invoice.` 로 시작하는 쿼럼 큐에만 배달 횟수 상한 정책을 걸려고 합니다. 빈칸에 들어갈 값은?',
       '정책을 걸 대상의 종류를 고르는 옵션입니다.',
       'rabbitmqctl set_policy invoice-limit "^invoice\\." \'{"delivery-limit":5}\' --apply-to {0}',
       ['quorum_queues', 'exchanges', 'streams', 'all'], [0],
       '`--apply-to` 는 정책을 걸 대상(queues, classic_queues, quorum_queues, streams, exchanges, all)을 정합니다. delivery-limit 는 쿼럼 큐의 기능이라 `quorum_queues` 로 좁힙니다. exchanges 에는 이 키가 의미가 없고, all 은 이름이 맞는 exchange 까지 포함합니다. quorum_queues·classic_queues 값은 RabbitMQ 3.12 부터 쓸 수 있고, 그 전 버전은 queues 로 겁니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''grep -i 'alarm on' /srv/rabbit/alarms.txt

# state 칸(셋째)만 모아 센다. blocking 은 아직 막히지 않은 연결이라 넣지 않는다
cut -f3 /srv/rabbit/connections.txt | sort | uniq -c

cat > /tmp/alarm.txt <<'EOF'
rabbit@mq1
15
EOF

# 메모리가 vm_memory_high_watermark 를 넘거나 디스크 여유가 disk_free_limit 아래로 내려가면 클러스터 전체의 발행이 멈춘다(소비는 계속된다).
# 소비자를 살리거나 늘려 큐를 비우는 것이 먼저다. 상한만 올리면 노드가 메모리 부족으로 죽을 수 있다''',
    2: EX + '''# peer_host 칸(둘째)만 모아 센다
cut -f2 /srv/rabbit/connections.txt | sort | uniq -c

cat > /tmp/leak.txt <<'EOF'
192.0.2.22
354
EOF

# 요청마다 연결을 새로 열고 닫지 않는 코드가 흔한 원인이다. 연결은 오래 쓰고, 일은 채널로 나눈다.
# 연결마다 채널이 하나뿐이면 연결을 다시 쓰지 않는다는 신호다''',
    3: EX + '''# 되돌린 메시지의 번호만 모아 센다. 여러 번 나오는 것이 계속 되돌아오는 메시지다
grep 'result=nack' /srv/rabbit/consumer.log | grep -o 'message_id=[^ ]*' | sort | uniq -c

cat > /tmp/poison.txt <<'EOF'
inv-71171
inv-74838
EOF

# 고칠 수 없는 메시지(형식 오류)를 requeue 하면 큐 맨 앞에 다시 와서 영원히 실패한다(poison message).
# 몇 번 실패하면 requeue=false 로 거절해 DLX 로 보내거나, 쿼럼 큐의 배달 횟수 상한을 둔다''',
    4: '''# 되돌아온 횟수가 5번을 넘으면 위에 적힌 DLX 로 보낸다. 앞줄 끝에 쉼표를 더한다
```edit /srv/rabbit/definitions.json
         "x-queue-type": "quorum",
-        "x-dead-letter-exchange": "invoice.dlx"
+        "x-dead-letter-exchange": "invoice.dlx",
+        "x-delivery-limit": 5
       }
```

python3 -m json.tool /srv/rabbit/definitions.json

# 쿼럼 큐는 메시지마다 되돌아온(실패한 배달) 횟수를 센다. 상한을 넘으면 메시지를 버리거나, DLX 가 있으면 그쪽으로 보낸다.
# 실제로는 정의 파일 대신 정책으로 거는 경우가 많다: rabbitmqctl set_policy ... '{"delivery-limit":5}' --apply-to quorum_queues''',
    5: EX + '''# 큐마다 members(복제본이 있는 노드)와 online(그중 살아 있는 노드)의 수를 센다.
# 3개면 2개, 5개면 3개가 살아 있어야 과반이다. 모자란 큐를 적고, 없으면 NONE 이다
cat /srv/rabbit/quorum.txt

cat > /tmp/unavailable.txt <<'EOF'
audit.log
report.build
EOF

# 쿼럼 큐는 Raft 로 복제본 과반이 동의해야 쓰고 읽는다. 과반을 잃으면 리더를 뽑지 못해 그 큐만 멈춘다(데이터는 남은 복제본에 있다).
# 내려간 노드를 되살리는 것이 먼저다. 복제본을 5개로 둔 큐는 두 대가 내려가도 버틴다''',
})

if __name__ == '__main__':
    preview(b)
