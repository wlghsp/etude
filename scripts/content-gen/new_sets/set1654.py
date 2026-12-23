import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from comm_lab import L, LOGD, put, setup
# 세트 1654: 서비스 간 통신 단원 183(메시지 기반 통신) 첫 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md (2026-12-17 Jiho "진행").
# 겹침 조회(2026-12-17 로컬 DB): Redis Stream 소비자 그룹·DLQ·작업 큐 함정은 메시지 큐 단원 149(1040, 1053, 1208)와 Redis 단원(964)에 있다.
#   그래서 이 세트는 "서비스끼리 메시지로 대화하는 방식" 에 집중한다: 메시지로 하는 요청·응답(reply_to), 공유 응답 큐에서 상관 ID 로 짝 맞추기,
#   패턴 구독으로 필요한 이벤트만 받기, 같은 메시지를 모두가 받는 Pub/Sub 과 하나만 받는 작업 큐의 차이.
# 샌드박스 linux-comm(기본 이미지의 redis-server 6.0 을 setup 이 띄운다, 저장 끔). 상대 서비스는 setup 이 띄우는 셸 스크립트다.
#   배경 프로세스는 /var/tmp/.lab_bg_이름.sh 로 실행하고 PID 를 /run/commlab/bg-이름.pid 에 둔다. 다음 문제의 setup 이 PID 와 명령줄을 확인해 끈다.
# 실제로 확인한 것(redis-cli 6.0): --raw PSUBSCRIBE 는 메시지마다 pmessage·패턴·채널·본문 네 줄을 찍는다. BRPOP 은 키·값 두 줄.

DOCS = [{"title": "Redis 문서: Pub/Sub", "url": "https://redis.io/docs/latest/develop/pubsub/"},
        {"title": "Redis 문서: Lists (BLPOP·BRPOP, 큐로 쓰기)", "url": "https://redis.io/docs/latest/develop/data-types/lists/"},
        {"title": "Enterprise Integration Patterns: Request-Reply, Correlation Identifier", "url": "https://www.enterpriseintegrationpatterns.com/patterns/messaging/RequestReply.html"}]
NOTE = '이 터미널에는 Redis(`redis-cli` 로 접속, `localhost:6379`)와, Redis 로 메시지를 주고받는 실습용 서비스가 떠 있습니다.'

# 앞 문제의 배경 프로세스를 PID 파일로 끄고(명령줄에 .lab_bg_ 가 있을 때만) Redis 를 비운 채 새로 띄운다
REDIS = r'''mkdir -p /run/commlab
for f in /run/commlab/bg-*.pid; do
  [ -f "$f" ] || continue; p=$(cat "$f")
  if kill -0 "$p" 2>/dev/null && grep -q .lab_bg_ /proc/$p/cmdline 2>/dev/null; then pkill -9 -P "$p" 2>/dev/null || true; kill -9 "$p" 2>/dev/null || true; fi
  rm -f "$f"
done
if [ -f /run/commlab/redis.pid ]; then p=$(cat /run/commlab/redis.pid); kill -0 "$p" 2>/dev/null && grep -q redis-server /proc/$p/cmdline 2>/dev/null && kill -9 "$p"; rm -f /run/commlab/redis.pid; sleep 0.2; fi
redis-server --daemonize yes --port 6379 --bind 127.0.0.1 --save '' --appendonly no --pidfile /run/commlab/redis.pid --logfile /var/log/commlab/redis.out >/dev/null
i=0; until redis-cli ping 2>/dev/null | grep -q PONG; do i=$((i+1)); [ $i -lt 50 ] || exit 1; sleep 0.1; done
'''


def bg(name, script):
    """배경 서비스 하나: 스크립트를 /var/tmp/.lab_bg_이름.sh 로 두고 띄운다"""
    return (put(f'/var/tmp/.lab_bg_{name}.sh', script) + '\n'
            f"nohup sh /var/tmp/.lab_bg_{name}.sh >/dev/null 2>&1 &\necho $! > /run/commlab/bg-{name}.pid\n")


def lab(after, files=None):
    return setup('', body='', files=files, after=REDIS + after)


# 가격 서비스: req:price 에서 요청 JSON 을 꺼내 reply_to 목록에 {"id", "price"} 를 넣는다. batch 개를 모아 거꾸로 답할 수 있다.
PRICE_SVC = r'''#!/bin/sh
# 가격 서비스(실습용). req:price 목록에서 {"id": 상관 ID, "reply_to": 응답 목록, "item": 상품} 을 꺼내 처리한다.
P=/var/tmp/.lab_bg_prices.json
B=${BATCH:-1}
while :; do
  : > /tmp/.lab_batch
  n=0
  while [ $n -lt $B ]; do
    m=$(redis-cli --raw BRPOP req:price 0 | tail -1)
    [ -n "$m" ] || { sleep 1; continue; }
    echo "$m" >> /tmp/.lab_batch; n=$((n+1))
  done
  tac /tmp/.lab_batch | while read -r m; do
    id=$(echo "$m" | jq -r '.id // empty' 2>/dev/null); rt=$(echo "$m" | jq -r '.reply_to // empty' 2>/dev/null); it=$(echo "$m" | jq -r '.item // empty' 2>/dev/null)
    echo "$(date +%s.%N) id=${id:--} reply_to=${rt:--} item=${it:--}" >> /var/log/commlab/price.log
    [ -n "$rt" ] || continue
    pr=$(jq -r --arg i "$it" '.[$i] // empty' $P)
    if [ -n "$pr" ]; then redis-cli LPUSH "$rt" "$(jq -nc --arg id "$id" --argjson p "$pr" '{id: $id, price: $p}')" >/dev/null
    else redis-cli LPUSH "$rt" "$(jq -nc --arg id "$id" '{id: $id, error: "unknown item"}')" >/dev/null; fi
  done
done
'''
PRICES = r'''python3 - <<'PY'
import json, random
items = ['lamp', 'fan', 'dock', 'hub', 'cable', 'stand', 'mouse', 'router']
json.dump({i: random.randint(10, 400) * 100 for i in items}, open('/var/tmp/.lab_bg_prices.json', 'w'))
PY
'''

b = SetBuilder(1654, '메시지 기반 통신 1: 메시지로 요청·응답, 상관 ID, 패턴 구독, Pub/Sub 과 작업 큐',
               '서비스끼리 HTTP 로 바로 부르지 않고 메시지로 대화하는 방법을 Redis 로 해 봅니다. '
               '응답 받을 곳(reply_to)을 실어 요청하고, 여러 응답이 섞여 오는 공유 응답 큐에서 상관 ID 로 짝을 맞추고, 필요한 이벤트만 패턴으로 구독하고, '
               '모두에게 가는 Pub/Sub 과 한 명에게만 가는 작업 큐를 바꿔 중복 처리를 막습니다.',
               'linux-comm', '서비스 간 통신', 183, 35, '✉️', DOCS, 1654)
b.use_case = '주문·결제·알림 서비스를 메시지로 이을 때 요청·응답과 이벤트 방송을 구분하고, 응답 섞임이나 중복 처리 같은 사고를 막을 수 있어요.'

b.choice('메시지로 이을 때 얻는 것',
         '주문 서비스가 "주문 완료" 뒤에 메일·포인트·추천 서비스를 HTTP 로 차례로 부르다가, 이벤트를 메시지로 내보내고 각 서비스가 받아 가게 바꿨습니다. 이렇게 바꾸면 얻는 것으로 가장 맞는 것은?',
         '주문 서비스가 기다려야 하는 상대가 몇이 되었는지, 그 상대가 잠깐 죽으면 어떻게 되는지 보세요.',
         ['받는 쪽이 느리거나 죽어도 주문은 바로 끝난다', '모든 서비스가 같은 순간에 처리를 끝낸다', '메시지는 언제나 정확히 한 번만 처리된다', '주문 서비스가 각 처리 결과를 바로 받는다'], 0,
         '메시지로 이으면 보내는 쪽은 메시지를 넘기는 데서 끝나고, 받는 쪽은 자기 속도로 처리합니다(시간적 분리). 받는 쪽이 잠깐 죽어도 주문은 막히지 않습니다. '
         '대신 처리는 나중에 끝나고(최종 일관성), 중복·순서 문제는 직접 다뤄야 하며, 결과가 필요하면 응답 메시지를 따로 받아야 합니다.')
b.choice('Pub/Sub 메시지가 사라지는 때',
         'Redis `PUBLISH alerts ...` 로 보낸 경보를 경보 서비스가 `SUBSCRIBE alerts` 로 받습니다. 경보 서비스가 재시작하는 10초 사이에 보낸 경보는 어떻게 되나?',
         'Redis Pub/Sub 이 메시지를 어디에 보관하는지 생각해 보세요.',
         ['구독자가 없던 동안의 메시지는 그냥 사라진다', '다시 구독하면 밀린 경보를 순서대로 받는다', 'Redis 가 구독자가 올 때까지 보관해 둔다', '보낸 쪽 PUBLISH 가 오류를 내며 실패한다'], 0,
         'Redis Pub/Sub 은 보관하지 않습니다. PUBLISH 는 그 순간 붙어 있는 구독자 수를 돌려줄 뿐(0 이어도 성공), 없던 동안의 메시지는 사라집니다(최대 한 번 전달). '
         '놓치면 안 되는 메시지는 Redis Stream·Kafka·RabbitMQ 처럼 보관하고 확인(ack)하는 방식을 씁니다.')
b.choice('응답 큐를 같이 쓸 때 필요한 것',
         '주문 서비스 인스턴스들이 가격 서비스에 메시지로 요청하고, 응답은 모두 `reply:orders` 목록 하나로 받습니다. 응답 순서는 요청 순서와 다를 수 있습니다. 응답을 제 요청에 맞게 짝지으려면?',
         '응답 안에 "이것은 어느 요청의 답인가" 를 알려 줄 것이 있어야 합니다.',
         ['요청마다 고유 ID 를 넣고 응답에 그대로 돌려받는다', '응답이 오는 순서대로 요청 목록과 짝을 짓는다', '응답 큐를 목록 대신 Pub/Sub 채널로 바꾼다', '요청을 하나 보낼 때마다 1초씩 쉬고 보낸다'], 0,
         '상관 ID(correlation id)를 요청에 넣고, 응답하는 쪽은 그 값을 응답에 그대로 실어 보냅니다. 받는 쪽은 그 ID 로 짝을 찾습니다. '
         '순서에 기대면 처리 시간이 다르거나 일괄 처리될 때 엉뚱한 요청에 엉뚱한 답이 붙습니다.')
b.fill('Redis 로 보내고 받기',
       '작업 큐와 방송을 Redis 명령으로 씁니다. 빈칸을 채우세요.',
       '목록 오른쪽 끝에서 꺼내되 비어 있으면 기다리는 명령, 그리고 패턴으로 여러 채널을 한 번에 구독하는 명령입니다.',
       '# 작업 큐: 넣는 쪽은 LPUSH, 작업자 여럿이 다음처럼 기다렸다 하나씩 꺼낸다(한 작업은 한 작업자만 받음)\nredis-cli {0} jobs 0\n\n'
       '# 방송: orders.kr.created, orders.us.created ... 를 한 번에 구독\nredis-cli {1} \'orders.*.created\'',
       ['BRPOP', 'PSUBSCRIBE', 'RPOP', 'SUBSCRIBE', 'XREAD', 'MONITOR'], [0, 1],
       '`BRPOP 키 시간` 은 목록 끝에서 하나 꺼내고, 비어 있으면 들어올 때까지(0 이면 무한히) 기다립니다. 여러 작업자가 같은 목록을 기다리면 한 메시지는 한 작업자에게만 갑니다. '
       '`PSUBSCRIBE` 는 `*`·`?` 패턴의 채널을 모두 받고, 메시지마다 pmessage·패턴·채널·본문이 옵니다. `RPOP` 은 기다리지 않고, `SUBSCRIBE` 는 패턴을 쓰지 않습니다.')

# ---- 실습 1: 메시지로 요청·응답
S1 = lab(PRICES + bg('price', PRICE_SVC) + r'''I=$(jq -r 'keys[]' /var/tmp/.lab_bg_prices.json | shuf -n1); echo $I > /srv/lab/item.txt
''')
b.nt('메시지로 가격을 묻고 답 받기',
     NOTE + '\n\n가격 서비스는 Redis 목록 `req:price` 에서 요청을 꺼내 처리합니다. 요청은 JSON 한 줄입니다:\n'
     '```\n{"id": "상관 ID", "reply_to": "답을 넣어 줄 목록 이름", "item": "상품 이름"}\n```\n'
     '가격 서비스는 `reply_to` 목록에 `{"id": ..., "price": ...}` 를 넣어 답합니다. 가격 서비스의 처리 기록은 `/var/log/commlab/price.log` 에 남습니다.\n\n'
     '`/srv/lab/item.txt` 의 상품 가격을 **자기만의 응답 목록**으로 물어 받아, 가격 숫자만 `/srv/lab/price.txt` 에 적으세요.',
     '`redis-cli LPUSH req:price \'JSON\'` 으로 보내고, 응답 목록을 `BLPOP 목록 초` 로 기다리면 됩니다. `--raw` 를 붙이면 따옴표 없이 나옵니다.',
     'I=$(cat /srv/lab/item.txt); ID=$(cat /proc/sys/kernel/random/uuid); RT="reply:me:$ID"\n'
     'redis-cli LPUSH req:price "{\\"id\\": \\"$ID\\", \\"reply_to\\": \\"$RT\\", \\"item\\": \\"$I\\"}"\n'
     'redis-cli --raw BLPOP "$RT" 5 | tail -1 | tee /tmp/r.json\njq -r .price /tmp/r.json > /srv/lab/price.txt\n\n'
     '# 메시지로 하는 요청·응답: 요청에 답 받을 곳(reply_to)과 상관 ID 를 실어 보낸다. 받을 곳을 요청한 쪽만 쓰는 목록으로 하면 남의 답과 섞이지 않는다',
     S1,
     [chk('가격 서비스가 reply_to 가 있는 요청을 받았다', f'I=$(cat {L}/item.txt); grep " item=$I$" {LOGD}/price.log | grep -qv "reply_to=- "'),
      chk('받은 가격이 맞다', f'I=$(cat {L}/item.txt); [ "$(tr -d "[:space:]" < {L}/price.txt)" = "$(jq -r --arg i "$I" ".[\\$i]" /var/tmp/.lab_bg_prices.json)" ]')])

# ---- 실습 2: 공유 응답 큐에서 상관 ID 로 짝 맞추기
S2 = lab(PRICES + 'export BATCH=3\n' + bg('price', PRICE_SVC) + r'''jq -r 'keys[]' /var/tmp/.lab_bg_prices.json | shuf -n3 > /srv/lab/items.txt
''')
EXP2 = 'while read -r i; do echo "$i $(jq -r --arg i "$i" ".[\\$i]" /var/tmp/.lab_bg_prices.json)"; done < /srv/lab/items.txt'
b.nt('섞여 오는 응답을 상관 ID 로 짝 맞추기',
     NOTE + '\n\n실습 1 과 같은 가격 서비스(`req:price`, 요청 `{"id", "reply_to", "item"}`, 답 `{"id", "price"}`)인데, 이번에는 요청을 **3개씩 모아 처리하고 답하는 순서가 요청 순서와 다릅니다**.\n\n'
     '`/srv/lab/items.txt` 의 상품 3개를 모두 물어보되, 응답은 **하나의 목록 `reply:shared`** 로 받으세요. 그리고 `/srv/lab/prices.txt` 에 `상품 가격` 을 `items.txt` 와 **같은 순서로** 한 줄씩 적으세요.\n\n'
     '예)\n```\nlamp 12300\nhub 4500\nfan 39000\n```',
     '응답에는 상품 이름이 없습니다. 요청마다 다른 `id` 를 정해 두고, 응답의 `id` 로 어느 상품의 답인지 찾으세요.',
     'n=0; while read -r i; do n=$((n+1)); redis-cli LPUSH req:price "{\\"id\\": \\"q$n-$i\\", \\"reply_to\\": \\"reply:shared\\", \\"item\\": \\"$i\\"}" >/dev/null; done < /srv/lab/items.txt\n'
     ': > /tmp/replies; for k in 1 2 3; do redis-cli --raw BLPOP reply:shared 10 | tail -1 >> /tmp/replies; done\ncat /tmp/replies             # 순서가 섞여 있다\n'
     'n=0; while read -r i; do n=$((n+1)); echo "$i $(jq -r --arg id "q$n-$i" \'select(.id == $id) | .price\' /tmp/replies)"; done < /srv/lab/items.txt > /srv/lab/prices.txt\ncat /srv/lab/prices.txt\n\n'
     '# 공유 응답 큐에서는 순서를 믿을 수 없다. 상관 ID 로 짝을 찾는다(Correlation Identifier 패턴)',
     S2,
     [chk('세 요청 모두 reply:shared 로 받게 보냈다', f'[ "$(grep -c "reply_to=reply:shared " {LOGD}/price.log)" -ge 3 ] && [ "$(grep "reply_to=reply:shared " {LOGD}/price.log | awk \'{{print $2}}\' | sort -u | wc -l)" -ge 3 ]'),
      chk('상품별 가격을 순서대로 맞게 적었다', f'[ "$({EXP2})" = "$(sed "s/[[:space:]]*$//" {L}/prices.txt | grep .)" ]')])

# ---- 실습 3: 패턴 구독
PUB = r'''#!/bin/sh
# 주문 이벤트 발행기(실습용): 0.4초마다 orders.<지역>.<종류> 채널에 주문 번호를 보낸다
n=0
while :; do
  n=$((n+1)); r=$(shuf -n1 -e kr us jp); t=$(shuf -n1 -e created created cancelled paid)
  redis-cli PUBLISH "orders.$r.$t" "ord-$n" >/dev/null
  echo "orders.$r.$t ord-$n" >> /var/tmp/.lab_bg_pub.log
  sleep 0.4
done
'''
S3 = lab(bg('pub', PUB))
CHK3 = ('F=/srv/lab/created.txt; [ "$(grep -c . $F)" = 5 ] && '
        'awk \'$1 ~ /^orders\\.[a-z]+\\.created$/ {print $2}\' /var/tmp/.lab_bg_pub.log > /tmp/.c && '
        '[ "$(grep -x -A4 -F "$(head -1 $F)" /tmp/.c | head -5)" = "$(cat $F)" ]')
b.nt('필요한 이벤트만 패턴으로 구독하기',
     NOTE + '\n\n발행기가 0.4초마다 `orders.<지역>.<종류>` 채널(지역 kr·us·jp, 종류 created·cancelled·paid)로 주문 번호(`ord-N`)를 보냅니다.\n\n'
     '지역과 상관없이 **created 이벤트만** 구독해서, 지금부터 받은 5개의 주문 번호를 받은 순서대로 `/srv/lab/created.txt` 에 한 줄씩 적으세요(번호만).',
     '채널마다 따로 구독하지 말고 패턴 구독을 쓰세요. `redis-cli --raw` 로 받으면 메시지마다 `pmessage`, 패턴, 채널, 본문이 한 줄씩 나옵니다.',
     "redis-cli --raw PSUBSCRIBE 'orders.*.created' | awk '/^pmessage$/{getline; getline; getline; print; fflush()}' | head -5 > /srv/lab/created.txt\n"
     'cat /srv/lab/created.txt\n\n'
     '# 받는 쪽이 필요한 이벤트만 고른다. 보내는 쪽은 누가 받는지 모른다(PUBLISH 는 받은 구독자 수만 돌려준다)',
     S3,
     [chk('created 이벤트 5개를 빠짐없이 순서대로 받았다', CHK3)])

# ---- 실습 4: Pub/Sub 을 작업 큐로 바꿔 중복 처리 막기
WORKER = '''#!/bin/sh
# 메일 발송 작업자. 사용: sh /srv/lab/worker.sh <작업자 이름>
# 작업 하나를 받으면 /var/log/commlab/sent.log 에 "작업자 작업" 을 한 줄 남긴다(= 메일 한 통).
W=$1
redis-cli --raw SUBSCRIBE mail-jobs | while read -r line; do
  case "$line" in
    job-*) echo "$W $line" >> /var/log/commlab/sent.log ;;
  esac
done
'''
PRODUCE = '''#!/bin/sh
# 메일 작업 넣기. 사용: sh /srv/lab/produce.sh job-1 job-2 ...
for j in "$@"; do
  redis-cli PUBLISH mail-jobs "$j" >/dev/null
done
'''
RESTART4 = r'''#!/bin/sh
# 작업자 둘(w1, w2)을 /srv/lab/worker.sh 로 다시 띄운다
for w in w1 w2; do
  f=/run/commlab/bg-$w.pid
  if [ -f $f ]; then p=$(cat $f); kill -0 "$p" 2>/dev/null && grep -q .lab_bg_ /proc/$p/cmdline 2>/dev/null && { pkill -9 -P "$p" || true; kill -9 "$p"; }; fi
  cp /srv/lab/worker.sh /var/tmp/.lab_bg_$w.sh
  nohup sh /var/tmp/.lab_bg_$w.sh $w >/dev/null 2>&1 &
  echo $! > $f
done
sleep 0.5; echo "workers restarted"
'''
S4 = lab('chmod 755 /srv/lab/*.sh\nsh /srv/lab/restart-workers.sh >/dev/null\n',
         files={f'{L}/worker.sh': WORKER, f'{L}/produce.sh': PRODUCE, f'{L}/restart-workers.sh': RESTART4})
CHK4 = (': > /var/log/commlab/sent.log; T=t$(date +%s%N | cut -c10-16); '
        'timeout 5 sh /srv/lab/produce.sh job-$T-1 job-$T-2 job-$T-3 job-$T-4 job-$T-5 job-$T-6 >/dev/null 2>&1; sleep 2; '
        'G=$(grep -c " job-$T-" /var/log/commlab/sent.log); U=$(grep " job-$T-" /var/log/commlab/sent.log | awk \'{print $2}\' | sort -u | wc -l); '
        '[ "$G" = 6 ] && [ "$U" = 6 ]')
b.nt('같은 메일이 두 번 나가는 작업자 고치기',
     NOTE + '\n\n메일 작업자 둘(w1, w2)이 일을 나눠 하려고 함께 떠 있는데, 작업 하나를 넣으면 **메일이 두 통씩** 나갑니다. '
     '`sh /srv/lab/produce.sh job-a job-b` 로 넣어 보고 `/var/log/commlab/sent.log` 를 보세요.\n\n'
     '`/srv/lab/produce.sh` 와 `/srv/lab/worker.sh` 를 고쳐 **작업 하나는 작업자 하나만** 처리하게 하세요. 작업자를 다시 띄우려면 `sh /srv/lab/restart-workers.sh`.\n\n'
     '채점은 `produce.sh` 로 새 작업 6개를 넣고 2초 뒤 `sent.log` 에 각 작업이 **정확히 한 번씩** 남았는지 봅니다(작업 이름은 `job-` 으로 시작).',
     'Pub/Sub 은 구독자 모두에게 같은 메시지를 줍니다. 한 메시지를 한 명만 가져가게 하려면 목록에 넣고(LPUSH) 작업자들이 꺼내 가게(BRPOP) 하세요. BRPOP 의 --raw 출력은 키와 값 두 줄입니다.',
     "cat > /srv/lab/produce.sh <<'EOF'\n#!/bin/sh\nfor j in \"$@\"; do redis-cli LPUSH mail-jobs \"$j\" >/dev/null; done\nEOF\n"
     "cat > /srv/lab/worker.sh <<'EOF'\n#!/bin/sh\nW=$1\nwhile :; do\n  j=$(redis-cli --raw BRPOP mail-jobs 0 | tail -1)\n  case \"$j\" in job-*) echo \"$W $j\" >> /var/log/commlab/sent.log ;; esac\ndone\nEOF\n"
     'sh /srv/lab/restart-workers.sh\nsh /srv/lab/produce.sh job-a job-b job-c; sleep 1; cat /var/log/commlab/sent.log\n\n'
     '# 방송(Pub/Sub): 모든 구독자가 받는다 → 알림을 여러 서비스에 퍼뜨릴 때\n'
     '# 작업 큐(경쟁 소비자): 한 작업자만 받는다 → 일을 나눠 처리할 때. 작업자가 처리 중 죽어도 잃지 않으려면 BRPOPLPUSH(6.2 부터 BLMOVE)나 Stream 소비자 그룹을 쓴다',
     S4,
     [chk('새 작업 6개가 각각 한 번씩만 처리됐다', CHK4)])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: EX + '''cat /srv/lab/item.txt

# 상관 ID 는 겹치지 않는 아무 글자면 된다. 답은 나만 쓰는 목록 reply:me 로 받는다
redis-cli LPUSH req:price '{"id": "my-1", "reply_to": "reply:me", "item": "dock"}'
redis-cli --raw BLPOP reply:me 5

echo 31400 > /srv/lab/price.txt

# 메시지로 하는 요청·응답: 요청에 답 받을 곳(reply_to)과 상관 ID 를 실어 보낸다. 받을 곳을 요청한 쪽만 쓰는 목록으로 하면 남의 답과 섞이지 않는다''',
    6: EX + '''cat /srv/lab/items.txt

# 상관 ID 를 상품 이름으로 하면 답만 보고도 어느 상품인지 안다
redis-cli LPUSH req:price '{"id": "router", "reply_to": "reply:shared", "item": "router"}'
redis-cli LPUSH req:price '{"id": "mouse", "reply_to": "reply:shared", "item": "mouse"}'
redis-cli LPUSH req:price '{"id": "cable", "reply_to": "reply:shared", "item": "cable"}'

# 답 셋을 하나씩 꺼낸다. 순서가 섞여 있다
redis-cli --raw BLPOP reply:shared 10
redis-cli --raw BLPOP reply:shared 10
redis-cli --raw BLPOP reply:shared 10

# id 를 보고 items.txt 순서로 적는다
cat > /srv/lab/prices.txt <<'EOF'
router 14900
mouse 8400
cable 18900
EOF

# 공유 응답 큐에서는 순서를 믿을 수 없다. 상관 ID 로 짝을 찾는다(Correlation Identifier 패턴)''',
    7: '''# 15초 동안 받아 둔다. 가운데 * 는 어느 지역이든이라는 뜻이다
timeout 15 redis-cli --raw PSUBSCRIBE 'orders.*.created' > /tmp/sub.txt
head -n 7 /tmp/sub.txt

grep '^ord-' /tmp/sub.txt | head -n 5 > /srv/lab/created.txt
cat /srv/lab/created.txt

# 받는 쪽이 필요한 이벤트만 고른다. 보내는 쪽은 누가 받는지 모른다(PUBLISH 는 받은 구독자 수만 돌려준다)''',
    8: '''# 방송(PUBLISH)은 두 작업자가 모두 받는다. 목록에 넣어 두면 한 작업자만 꺼내 간다
```edit /srv/lab/produce.sh
 for j in "$@"; do
-  redis-cli PUBLISH mail-jobs "$j" >/dev/null
+  redis-cli LPUSH mail-jobs "$j" >/dev/null
 done
```

# 구독 대신, 목록에서 하나 꺼낼 때까지 기다린다. BRPOP 은 목록 이름과 값을 찍으니 마지막 줄만 쓴다
```edit /srv/lab/worker.sh
 W=$1
-redis-cli --raw SUBSCRIBE mail-jobs | while read -r line; do
+while true; do
+  line=$(redis-cli --raw BRPOP mail-jobs 0 | tail -n 1)
   case "$line" in
```

sh /srv/lab/restart-workers.sh
sh /srv/lab/produce.sh job-a job-b job-c
sleep 1; cat /var/log/commlab/sent.log

# 방송(Pub/Sub): 모든 구독자가 받는다 → 알림을 여러 서비스에 퍼뜨릴 때
# 작업 큐(경쟁 소비자): 한 작업자만 받는다 → 일을 나눠 처리할 때. 작업자가 처리 중 죽어도 잃지 않으려면 BRPOPLPUSH(6.2 부터 BLMOVE)나 Stream 소비자 그룹을 쓴다''',
})

if __name__ == '__main__':
    preview(b)
