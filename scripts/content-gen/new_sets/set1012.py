import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1012: 미들웨어 단원 19(메시징·CDC) 쉬운 실습 — 퀴즈 66(RabbitMQ 입문) 바로 뒤에 둔다.
# 근거: 2026-12-04 실습 비중 보강. 단원 19 는 퀴즈 58·66·67·68·86 뒤에 Kafka 실습 89 하나뿐이고, RabbitMQ 실습은 없었다. 번호 1000~1019 는 실습 비중 보강 세트용.
# 샌드박스 linux: RabbitMQ 는 없다. rabbitmqctl 출력과 정의 파일(definitions.json)을 읽고 고치는 방식이다(미들웨어 실습 89·113 과 같은 방식).
#   값은 실행마다 무작위이고 정답은 /var/tmp/.lab_answer 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다).
# 비교한 세트: 66(퀴즈), 89(Kafka 명령과 출력), 101·114(Kafka 개념·상황집). RabbitMQ 실습은 처음이다.
# 새 각도: 소비자가 없어 쌓이는 큐, ack 를 안 해 unacked 가 쌓이는 큐, topic 패턴으로 어느 큐에 가는지, 재시작하면 사라지는 큐, DLX 설정 넣기.

R = "/srv/rabbit"
PREP = f"rm -rf {R} /tmp/*.txt /var/tmp/.lab_answer; mkdir -p {R}"

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def same_sorted(f):
    return '[ -s /var/tmp/.lab_answer ] && [ "$(tr -s " \\t\\n" "\\n" < ' + f + ' | grep . | sort | tr "\\n" " ")" = "$(tr -s " \\t\\n" "\\n" < /var/tmp/.lab_answer | grep . | sort | tr "\\n" " ")" ]'

# 1·2: rabbitmqctl list_queues name messages_ready messages_unacknowledged consumers durable
QUEUES = PREP + "; awk '" + r'''BEGIN{srand(); split("order.created payment.done mail.send report.build audit.log sms.send",n," ");
  a=int(rand()*6)+1; do { b=int(rand()*6)+1 } while(b==a);
  f="/srv/rabbit/queues.txt"; print "Timeout: 60.0 seconds ...\nListing queues for vhost / ...\nname\tmessages_ready\tmessages_unacknowledged\tconsumers\tdurable" > f;
  for(i=1;i<=6;i++){ r=int(rand()*20); u=int(rand()*10); c=int(rand()*3)+1;
    if(i==a){ r=40000+int(rand()*9000); u=0; c=0 } if(i==b){ r=int(rand()*5); u=2000+int(rand()*900); c=1 }
    printf "%s\t%d\t%d\t%d\t%s\n", n[i], r, u, c, (i%3==0? "false" : "true") > f }
  print n[a] > "/var/tmp/.noconsumer"; print n[b] > "/var/tmp/.unacked" }' '''
S1 = QUEUES + "; cp /var/tmp/.noconsumer /var/tmp/.lab_answer"
S2 = QUEUES + "; cp /var/tmp/.unacked /var/tmp/.lab_answer"

# 3: topic exchange 바인딩. 무작위 라우팅 키 하나가 어느 큐로 가는지
BIND = PREP + "; awk '" + r'''BEGIN{srand();
  print "source_name\tdestination_name\trouting_key" > "/srv/rabbit/bindings.txt";
  B[1]="events\tq.all\t#"; B[2]="events\tq.orders\torder.*"; B[3]="events\tq.kr-orders\torder.*.kr"; B[4]="events\tq.created\t*.created.#";
  B[5]="events\tq.payment\tpayment.#"; B[6]="events\tq.kr\t*.*.kr";
  for(i=1;i<=6;i++) print B[i] > "/srv/rabbit/bindings.txt";
  split("order.created.kr order.created payment.failed.us order.cancelled.kr payment.created",K," "); k=K[int(rand()*5)+1];
  print k > "/srv/rabbit/routing_key.txt";
  # 정답 계산: * 는 한 단어, # 는 0개 이상 단어
  n=split(k,w,".");
  if(1) ans="q.all";
  if(n==2 && w[1]=="order") ans=ans "\nq.orders";
  if(n==3 && w[1]=="order" && w[3]=="kr") ans=ans "\nq.kr-orders";
  if(n>=2 && w[2]=="created") ans=ans "\nq.created";
  if(w[1]=="payment") ans=ans "\nq.payment";
  if(n==3 && w[3]=="kr") ans=ans "\nq.kr";
  print ans > "/var/tmp/.lab_answer" }' '''

# 4: list_queues name durable auto_delete arguments 일부
DUR = PREP + "; awk '" + r'''BEGIN{srand(); split("order.created payment.done mail.send report.build audit.log sms.send cache.purge",n," ");
  f="/srv/rabbit/durable.txt"; print "name\tdurable\tauto_delete\targuments" > f; ans="";
  for(i=1;i<=7;i++){ d=(rand()<0.35)? "false" : "true"; ad="false"; arg=(rand()<0.3)? "[{\"x-queue-type\",<<\"quorum\">>}]" : "[]";
    if(arg!="[]") d="true";
    printf "%s\t%s\t%s\t%s\n", n[i], d, ad, arg > f; if(d=="false") ans=ans n[i] "\n" }
  if(ans=="") { ans="NONE\n" } printf "%s", ans > "/var/tmp/.lab_answer" }' '''

# 5: 실패한 메시지를 받을 DLX 를 큐 정의에 넣는다
DEFS = """{
  "queues": [
    {
      "name": "order.process",
      "vhost": "/",
      "durable": true,
      "auto_delete": false,
      "arguments": {
        "x-queue-type": "quorum"
      }
    }
  ],
  "exchanges": [
    {"name": "order.dlx", "vhost": "/", "type": "fanout", "durable": true, "auto_delete": false, "internal": false, "arguments": {}}
  ]
}
"""
S5 = PREP + "; " + put(f"{R}/definitions.json", DEFS)

b = SetBuilder(1012, 'RabbitMQ 운영 출력 읽고 고치기: 소비자 없는 큐, ack 안 한 메시지, topic 패턴, 재시작하면 사라지는 큐, DLX 넣기',
               '앞 퀴즈에서 본 RabbitMQ 의 큐·바인딩·ack·지속성·Dead Letter 를 rabbitmqctl 출력과 정의 파일로 직접 다뤄 봅니다. 실제 서버에서는 같은 출력을 rabbitmqctl list_queues·list_bindings 로 봅니다.',
               'linux', '메시지 큐', 149, 0, '🐇',
               [{"title": "RabbitMQ 큐", "url": "https://www.rabbitmq.com/docs/queues"}, {"title": "RabbitMQ Dead Letter Exchanges", "url": "https://www.rabbitmq.com/docs/dlx"}, {"title": "RabbitMQ 튜토리얼: Topics", "url": "https://www.rabbitmq.com/tutorials/tutorial-five-python"}], 1012)
b.use_case = '메시지가 큐에 쌓여 줄지 않거나, 메시지가 엉뚱한 큐로 가거나, 브로커 재시작 뒤 메시지가 사라지거나, 실패한 메시지를 따로 모으려 할 때 써요.'

# 1
b.nt('메시지가 쌓이기만 하는 큐',
     f'모니터링에서 메시지가 계속 쌓인다는 알림이 왔습니다. `{R}/queues.txt` 는 `rabbitmqctl list_queues name messages_ready messages_unacknowledged consumers durable` 출력입니다. 꺼내 갈 소비자가 아예 없어서 쌓이는 큐 이름을 `/tmp/noconsumer.txt` 에 쓰세요.',
     '칸 이름을 먼저 보고, 소비자 수와 쌓인 메시지 수를 함께 보세요. 맨 위 세 줄은 안내 문구와 칸 이름입니다.',
     f"cat {R}/queues.txt\nawk -F'\\t' 'NR>3 && $4==0 && $2>0 {{print $1}}' {R}/queues.txt > /tmp/noconsumer.txt\ncat /tmp/noconsumer.txt\n\n# 소비자가 0 이면 앱이 죽었거나 다른 큐 이름으로 붙었을 수 있다. 큐 길이 제한(x-max-length)이나 TTL 이 없으면 디스크·메모리가 찰 때까지 쌓인다",
     S1,
     [chk('/tmp/noconsumer.txt 에 큐 이름을 썼다', '[ "$(grep -c . /tmp/noconsumer.txt)" = 1 ]'),
      chk('소비자가 없어 쌓이는 큐를 골랐다', same_sorted('/tmp/noconsumer.txt'))])

# 2
b.nt('ack 를 하지 않는 소비자',
     f'같은 `{R}/queues.txt` 에서, 소비자는 붙어 있는데 받아 간 메시지를 처리했다고 알리지(ack) 않아 확인 대기 메시지가 쌓인 큐 이름을 `/tmp/unacked.txt` 에 쓰세요.',
     '꺼내 갈 준비가 된 메시지(ready)와, 넘겨줬지만 아직 ack 받지 못한 메시지(unacknowledged)는 다른 칸입니다.',
     f"awk -F'\\t' 'NR>3 {{print $3, $1}}' {R}/queues.txt | sort -n | tail -1\nawk -F'\\t' 'NR>3 && $4>0 && $3>1000 {{print $1}}' {R}/queues.txt > /tmp/unacked.txt\ncat /tmp/unacked.txt\n\n# unacked 가 쌓이면 소비자가 ack 를 빼먹었거나 처리 중 멈춘 것이다. 소비자 연결이 끊기면 다시 ready 로 돌아간다. prefetch 로 한 번에 받는 양을 제한한다",
     S2,
     [chk('/tmp/unacked.txt 에 큐 이름을 썼다', '[ "$(grep -c . /tmp/unacked.txt)" = 1 ]'),
      chk('ack 대기 메시지가 쌓인 큐를 골랐다', same_sorted('/tmp/unacked.txt'))])

# 3
b.nt('topic 패턴으로 가는 큐 찾기',
     f'`events` 는 topic 타입 exchange 입니다. 바인딩이 `{R}/bindings.txt` 에 있습니다. `{R}/routing_key.txt` 의 라우팅 키로 메시지를 보내면 어느 큐들이 받는지 큐 이름을 한 줄에 하나씩 `/tmp/routed.txt` 에 쓰세요.',
     '라우팅 키와 패턴은 점(.)으로 나눈 단어 단위로 비교합니다. `*` 는 정확히 한 단어, `#` 는 0개 이상의 단어입니다.',
     "cat /srv/rabbit/bindings.txt; cat /srv/rabbit/routing_key.txt\n# 단어 단위로 패턴을 맞춘다: * 는 한 단어, # 는 0개 이상 단어\nk=$(cat /srv/rabbit/routing_key.txt)\nperl -F'\\t' -lane 'BEGIN {{ $k = shift }} next if $. == 1; print $F[1] if m2([split /\\./, $F[2]], [split /\\./, $k]); sub m2 {{ my ($p, $w) = @_; return !@$w if !@$p; my ($h, @r) = @$p; if ($h eq \"#\") {{ for my $i (0 .. @$w) {{ return 1 if m2(\\@r, [@$w[$i .. $#$w]]) }} return 0 }} return 0 if !@$w; return 0 unless $h eq \"*\" || $h eq $w->[0]; return m2(\\@r, [@$w[1 .. $#$w]]) }}' \"$k\" /srv/rabbit/bindings.txt > /tmp/routed.txt\ncat /tmp/routed.txt\n\n# # 하나만 있는 바인딩은 모든 메시지를 받는다(fanout 처럼). order.* 는 order.created 는 받지만 order.created.kr 은 받지 않는다".replace('{{', '{').replace('}}', '}'),
     BIND,
     [chk('/tmp/routed.txt 를 썼다', '[ -s /tmp/routed.txt ]'),
      chk('메시지를 받는 큐를 모두, 그것만 골랐다', same_sorted('/tmp/routed.txt'))])

# 4
b.nt('브로커를 재시작하면 사라질 큐',
     f'RabbitMQ 노드를 재시작할 예정입니다. `{R}/durable.txt` 는 `rabbitmqctl list_queues name durable auto_delete arguments` 출력입니다. 재시작하면 큐 자체가 사라질 큐 이름을 한 줄에 하나씩 `/tmp/transient.txt` 에 쓰세요. 없으면 `NONE` 입니다.',
     '큐를 디스크에 정의해 두는지를 나타내는 칸을 보세요. quorum 큐는 늘 지속형입니다.',
     f"cat {R}/durable.txt\nawk -F'\\t' 'NR>1 && $2==\"false\" {{print $1}}' {R}/durable.txt > /tmp/transient.txt\n[ -s /tmp/transient.txt ] || echo NONE > /tmp/transient.txt\ncat /tmp/transient.txt\n\n# 큐가 durable 이어도 메시지를 persistent(delivery_mode 2)로 보내야 메시지까지 남는다. 재시작 전에 non-durable 큐의 메시지를 비우거나 소비자가 다시 만들게 한다",
     DUR,
     [chk('/tmp/transient.txt 를 썼다', '[ -s /tmp/transient.txt ]'),
      chk('사라질 큐를 모두, 그것만 골랐다', same_sorted('/tmp/transient.txt'))])

# 5
b.nt('실패한 주문 메시지를 따로 모으기',
     f'`order.process` 큐에서 처리하다 거절(reject)된 메시지가 그냥 버려집니다. `{R}/definitions.json` 의 큐 정의를 고쳐, 거절되거나 만료된 메시지가 이미 정의된 `order.dlx` exchange 로 가게 하세요. JSON 형식이 깨지면 안 됩니다.',
     '큐의 arguments 에 Dead Letter Exchange 를 가리키는 키를 넣습니다. 키 이름은 x- 로 시작합니다. 기존 인자 뒤에 쉼표를 잊지 마세요.',
     f"sed -i 's#\"x-queue-type\": \"quorum\"#\"x-queue-type\": \"quorum\",\\n        \"x-dead-letter-exchange\": \"order.dlx\"#' {R}/definitions.json\ncat {R}/definitions.json\n\n# 실제로는 큐 인자 대신 정책(rabbitmqctl set_policy ... '{{\"dead-letter-exchange\":\"order.dlx\"}}' --apply-to queues)으로 거는 편이 바꾸기 쉽다. 이미 선언된 큐의 인자는 나중에 바꿀 수 없기 때문이다. DLX 에 바인딩된 큐가 없으면 메시지는 거기서도 버려진다",
     S5,
     [chk('JSON 형식이 맞다', f'perl -MJSON::PP -e \'local $/; open F, "<", "{R}/definitions.json" or die; decode_json(<F>)\' 2>/dev/null'),
      chk('order.process 의 DLX 가 order.dlx 다', f'perl -MJSON::PP -e \'local $/; open F, "<", "{R}/definitions.json" or die; my $d = decode_json(<F>); my ($q) = grep {{ $_->{{name}} eq "order.process" }} @{{$d->{{queues}}}}; exit(($q && ($q->{{arguments}}{{"x-dead-letter-exchange"}} // "") eq "order.dlx") ? 0 : 1)\''),
      chk('큐 종류는 그대로다', f'perl -MJSON::PP -e \'local $/; open F, "<", "{R}/definitions.json" or die; my $d = decode_json(<F>); my ($q) = grep {{ $_->{{name}} eq "order.process" }} @{{$d->{{queues}}}}; exit(($q && ($q->{{arguments}}{{"x-queue-type"}} // "") eq "quorum") ? 0 : 1)\'')])

b.choice('ready 와 unacked',
         '`messages_ready` 는 0 인데 `messages_unacknowledged` 가 계속 늘어납니다. 가장 그럴듯한 원인은?',
         '두 칸이 각각 무엇을 세는지 떠올려 보세요.',
         ['소비자가 메시지를 받아 가고 ack 를 보내지 않는다', '소비자가 하나도 없다', '생산자가 메시지를 보내지 않는다', '큐가 durable 이 아니다'], 0,
         'unacked 는 소비자에게 넘겼지만 처리 완료(ack)를 받지 못한 메시지입니다. 소비자가 ack 를 빼먹거나 처리 중 멈추면 늘어납니다. 소비자가 없으면 ready 가 늘어납니다.')

b.fill('한 번에 받을 메시지 수 제한',
       '소비자가 ack 하지 않은 메시지를 최대 10개까지만 받게 하려 합니다. 빈칸을 고르세요.',
       '퀴즈 66 에서 본 "미리 가져오기" 설정입니다.',
       'channel.basic_qos({0}=10)',
       ['prefetch_count', 'max_length', 'message_ttl', 'priority'], [0],
       '`prefetch_count` 는 ack 받지 않은 메시지를 소비자에게 몇 개까지 넘길지 정합니다. 너무 크면 한 소비자가 메시지를 몰아 쥐고, 처리 중 죽으면 많은 메시지가 다시 돌아옵니다.')

b.order('큐에 메시지가 쌓일 때 보는 순서',
        '어떤 큐의 메시지 수가 계속 늘어난다는 알림이 왔습니다. 원인을 좁히는 순서로 카드를 놓으세요.',
        '쌓인 메시지가 어느 상태인지부터 봅니다.',
        ['소비자 앱의 로그와 처리 시간을 본다', 'list_queues 로 ready·unacked·consumers 를 본다', 'consumers 가 0 이면 소비자 앱이 떠 있고 맞는 큐에 붙었는지 본다', '원인을 고친 뒤 쌓인 메시지가 줄어드는지 본다'], [1, 2, 0, 3],
        '먼저 큐 상태로 소비자가 없는지(ready 증가), ack 를 안 하는지(unacked 증가) 가릅니다. 소비자가 없으면 앱과 큐 이름을, 있으면 앱의 처리 속도와 오류를 봅니다. 고친 뒤 줄어드는지 확인합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# messages_ready 는 많은데 consumers 가 0 인 큐를 찾는다
cat /srv/rabbit/queues.txt

echo 'payment.done' > /tmp/noconsumer.txt

# 소비자가 0 이면 앱이 죽었거나 다른 큐 이름으로 붙었을 수 있다. 큐 길이 제한(x-max-length)이나 TTL 이 없으면 디스크·메모리가 찰 때까지 쌓인다''',
    2: EX + '''# messages_unacknowledged 가 유난히 큰 큐를 찾는다. consumers 는 0 이 아니다
cat /srv/rabbit/queues.txt

echo 'sms.send' > /tmp/unacked.txt

# unacked 가 쌓이면 소비자가 ack 를 빼먹었거나 처리 중 멈춘 것이다. 소비자 연결이 끊기면 다시 ready 로 돌아간다. prefetch 로 한 번에 받는 양을 제한한다''',
    3: EX + '''cat /srv/rabbit/bindings.txt /srv/rabbit/routing_key.txt

# 라우팅 키 payment.created 를 점으로 나눠, 바인딩의 routing_key 와 앞에서부터 한 단어씩 맞춰 본다.
# * 는 아무 단어나 꼭 하나, # 는 0개 이상이다. 단어 수가 남거나 모자라면 맞지 않는다

cat > /tmp/routed.txt <<'EOF'
q.all
q.created
q.payment
EOF

# # 하나만 있는 바인딩은 모든 메시지를 받는다(fanout 처럼). order.* 는 order.created 는 받지만 order.created.kr 은 받지 않는다''',
    4: EX + '''# durable 칸이 false 인 큐를 찾는다. 하나도 없으면 NONE 이다
cat /srv/rabbit/durable.txt

echo 'audit.log' > /tmp/transient.txt

# 큐가 durable 이어도 메시지를 persistent(delivery_mode 2)로 보내야 메시지까지 남는다. 재시작 전에 non-durable 큐의 메시지를 비우거나 소비자가 다시 만들게 한다''',
    5: '''# 거절되거나 만료된 메시지를 보낼 exchange 를 큐의 인자에 적는다. 앞줄 끝에 쉼표를 더한다
```edit /srv/rabbit/definitions.json
       "arguments": {
-        "x-queue-type": "quorum"
+        "x-queue-type": "quorum",
+        "x-dead-letter-exchange": "order.dlx"
       }
```

python3 -m json.tool /srv/rabbit/definitions.json

# 실제로는 큐 인자 대신 정책(rabbitmqctl set_policy ... '{"dead-letter-exchange":"order.dlx"}' --apply-to queues)으로 거는 편이 바꾸기 쉽다. 이미 선언된 큐의 인자는 나중에 바꿀 수 없기 때문이다. DLX 에 바인딩된 큐가 없으면 메시지는 거기서도 버려진다''',
})

if __name__ == '__main__':
    preview(b)
