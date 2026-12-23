import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from comm_lab import L, LOGD, put, setup
import base64
# 세트 1668: 서비스 간 통신 단원 183(메시지 기반 통신) 세 번째 세트. 객관식 3 + 순서 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-21 Jiho "보강작업 하자 진행 해줘"(단원당 2세트 → 4세트).
# 겹침 조회(2026-12-21 로컬 DB): 1654(reply_to·상관 ID·패턴 구독·Pub/Sub 대 작업 큐), 1660(아웃박스·키별 순서·이어 읽기·시한).
#   Redis Stream 소비자 그룹·DLQ·지연 작업·길이 제한은 메시지 큐 단원 149(1040, 1053, 1208, 1465)에, 아웃박스·CDC 는 단원 150 에 있다.
#   그래서 여기서는 여러 서비스에 걸친 일의 흐름을 다룬다: 사가의 보상 명령, 이벤트 스키마 버전(관대한 읽기와 모르는 버전 보류),
#   이벤트로 받은 다른 서비스 데이터의 사본(버전으로 늦게 온 이벤트 거르기), 메시지에 추적 ID 이어 붙이기.
# 샌드박스 linux-comm(기본 이미지의 redis-server 6.0 을 setup 이 띄운다, 저장 끔). 상대 서비스는 setup 이 띄우는 셸 스크립트다(1654 와 같은 방식).
# 실제로 확인한 것(redis-cli 6.0): --raw XRANGE 는 항목마다 id 한 줄 뒤에 필드·값을 한 줄씩 찍는다. BLPOP 시간 제한은 소수(0.5)도 된다.

DOCS = [{"title": "microservices.io: Saga", "url": "https://microservices.io/patterns/data/saga.html"},
        {"title": "Martin Fowler: What do you mean by \"Event-Driven\"? (Event-Carried State Transfer)", "url": "https://martinfowler.com/articles/201701-event-driven.html"},
        {"title": "W3C Trace Context", "url": "https://www.w3.org/TR/trace-context/"}]
NOTE = '이 터미널에는 Redis(`redis-cli` 로 접속, `localhost:6379`)가 떠 있습니다.'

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


def lab(after='', files=None):
    return setup('', body='', files=files, after=REDIS + after)


def pycheck(code):
    return f'python3 -c "$(echo {base64.b64encode(code.encode()).decode()} | base64 -d)"'


b = SetBuilder(1668, '메시지 기반 통신 3: 사가와 보상, 이벤트 스키마 버전, 이벤트로 받은 사본, 추적 ID 잇기',
               '여러 서비스에 걸친 일을 메시지로 이을 때 생기는 문제를 다룹니다. 중간 단계가 실패하면 앞 단계를 되돌리는 보상 명령(사가), '
               '보내는 쪽이 이벤트 형식을 바꿔도 받는 쪽이 깨지지 않게 버전을 나눠 읽기, 다른 서비스의 데이터를 이벤트로 받아 내 사본을 만들되 늦게 온 옛 이벤트는 거르기, '
               '큐를 지나도 요청의 추적이 끊기지 않게 추적 ID 를 이어 붙이기입니다.',
               'linux-comm', '서비스 간 통신', 183, 36, '🧩', DOCS, 1668)
b.use_case = '결제가 실패했는데 재고만 빠져 있거나, 이벤트 형식을 바꾼 날 소비자가 줄줄이 깨지거나, 큐 너머에서 요청 추적이 끊기는 일을 막을 수 있어요.'

b.choice('결제가 실패한 주문의 재고',
         '주문 사가가 "재고 예약 → 결제 → 배송 요청" 순서로 각 서비스에 메시지를 보냅니다. 재고 예약은 끝났는데 결제가 거절되었습니다. 서비스마다 DB 가 따로라 하나의 트랜잭션으로 묶을 수 없습니다. 알맞은 처리는?',
         '이미 커밋된 앞 단계는 DB 롤백으로 되돌릴 수 없습니다. 그 단계를 "거꾸로 하는" 일을 따로 시켜야 합니다.',
         ['재고 서비스에 예약을 푸는 보상 명령을 보내고 주문을 취소한다', '결제 서비스가 재고 DB 에 직접 접속해 예약 행을 지우게 한다', '결제가 성공할 때까지 같은 결제 메시지를 계속 다시 보낸다', '재고는 그대로 두고 나중에 재고 조사 때 맞추도록 남겨 둔다'], 0,
         '사가는 각 단계를 자기 DB 의 로컬 트랜잭션으로 끝내고, 뒤 단계가 실패하면 앞 단계마다 미리 정해 둔 보상 트랜잭션(예약 풀기, 환불)을 거꾸로 실행합니다. '
         '남의 DB 에 직접 손대면 서비스 경계가 깨지고, 거절된 결제는 다시 보내도 거절되며, 재고를 그대로 두면 팔 수 있는 물건이 묶입니다. 보상도 실패할 수 있으니 멱등하게 만들고 다시 시도합니다.')
b.choice('이벤트에 바뀐 값을 실어 보내면',
         '배송 서비스는 "고객 정보 바뀜" 이벤트를 받을 때마다 고객 서비스 API 를 불러 새 주소를 가져옵니다. 고객 서비스가 죽으면 배송도 멈춥니다. 이벤트에 바뀐 주소를 통째로 실어 보내고 배송 서비스가 자기 사본을 두게 바꾸면?',
         '배송 서비스가 일할 때 고객 서비스가 살아 있어야 하는지 보세요.',
         ['고객 서비스가 죽어도 배송은 자기 사본으로 계속 일한다', '고객 정보가 두 곳에 있어도 언제나 같은 순간에 바뀐다', '이벤트 크기가 줄어 메시지 브로커의 부하가 가벼워진다', '배송 서비스는 이벤트 순서를 전혀 신경 쓸 필요가 없다'], 0,
         '이벤트에 상태를 실어 보내면(Event-Carried State Transfer) 받는 쪽은 자기 사본으로 일해 보내는 쪽과 시간적으로 분리됩니다. '
         '대신 사본은 잠깐 늦을 수 있고(최종 일관성), 이벤트가 커지며, 늦게 온 옛 이벤트가 새 값을 덮지 않게 버전이나 순번으로 걸러야 합니다.')
b.choice('큐를 지나면 끊기는 추적',
         'HTTP 요청은 `traceparent` 머리글로 서비스 사이 추적이 이어지는데, 주문 서비스가 큐에 넣은 메시지를 배송 작업자가 처리한 부분부터는 추적 화면에 다른 요청처럼 따로 보입니다. 어떻게 고쳐야 하나?',
         '큐에는 HTTP 머리글이 없습니다. 추적에 필요한 값이 어디에 실려 가야 할지 보세요.',
         ['메시지에 추적 ID 와 보낸 쪽 스팬 ID 를 실어 받는 쪽이 잇는다', '배송 작업자가 처리할 때마다 새 추적 ID 를 만들어 로그에 남긴다', '큐 대신 HTTP 로 바꾸지 않는 한 비동기 구간은 추적할 수 없다', '추적 ID 대신 처리 시각을 남겨 로그를 시간순으로 맞춰 보며 잇는다'], 0,
         '비동기 구간도 메시지 속성(머리글)에 trace id 와 보낸 쪽 span id 를 실어 보내면, 받는 쪽이 같은 trace id 로 새 스팬을 만들고 부모를 보낸 쪽 스팬으로 둘 수 있습니다. '
         'Kafka·RabbitMQ 의 메시지 머리글, OpenTelemetry 의 메시징 계측이 이렇게 합니다. 시각으로 맞추면 동시에 들어온 요청을 구별할 수 없습니다.')
b.order('이벤트 필드 이름을 안전하게 바꾸는 순서',
        '주문 이벤트의 `amount` 를 `total.amount` 로 바꾸려 합니다(버전 1 → 2). 받는 서비스가 여럿이고, 큐에는 언제나 처리 전인 이벤트가 남아 있습니다. 배포 순서대로 놓으세요.',
        '어느 순간에도 "받는 쪽이 못 읽는 이벤트" 가 큐에 들어가면 안 됩니다.',
        ['보내는 쪽이 버전 2 형식으로 보내도록 배포한다', '받는 쪽에서 버전 1 을 읽는 코드를 지운다', '받는 쪽이 버전 1·2 를 모두 읽게 고쳐 배포한다', '큐에 남은 버전 1 이벤트가 모두 처리되기를 기다린다'], [2, 0, 3, 1],
        '받는 쪽이 먼저 두 형식을 모두 읽을 줄 알아야(하위 호환 읽기) 보내는 쪽을 바꿔도 깨지지 않습니다. 보내는 쪽을 바꾼 뒤에도 큐(또는 보관 기간 동안의 로그)에 옛 이벤트가 남아 있으니, '
        '모두 처리된 뒤에야 옛 형식 읽기를 지웁니다. 보내는 쪽부터 바꾸면 그 사이 들어간 버전 2 이벤트를 옛 소비자가 읽지 못합니다.')

# ---- 실습 1: 사가와 보상
INV = r'''#!/bin/sh
# 재고 서비스(실습용). cmd:inventory 에서 {"op": "reserve"|"release", "order", "item", "qty", "reply_to"} 를 꺼내 처리한다.
while :; do
  m=$(redis-cli --raw BRPOP cmd:inventory 0 | tail -1)
  op=$(echo "$m" | jq -r .op); o=$(echo "$m" | jq -r .order); it=$(echo "$m" | jq -r .item); q=$(echo "$m" | jq -r .qty); rt=$(echo "$m" | jq -r .reply_to)
  ok=false
  case "$op" in
    reserve) s=$(redis-cli HGET stock "$it"); if [ -n "$s" ] && [ "$s" -ge "$q" ]; then redis-cli HINCRBY stock "$it" "-$q" >/dev/null; ok=true; fi ;;
    release) redis-cli HINCRBY stock "$it" "$q" >/dev/null; ok=true ;;
  esac
  echo "$op order=$o item=$it qty=$q ok=$ok" >> /var/log/commlab/inventory.log
  redis-cli LPUSH "$rt" "{\"order\": \"$o\", \"op\": \"$op\", \"ok\": $ok}" >/dev/null
done
'''
PAY = r'''#!/bin/sh
# 결제 서비스(실습용). cmd:payment 에서 {"op": "charge", "order", "amount", "reply_to"} 를 꺼낸다. 한도(50000) 넘는 결제는 거절한다.
while :; do
  m=$(redis-cli --raw BRPOP cmd:payment 0 | tail -1)
  o=$(echo "$m" | jq -r .order); a=$(echo "$m" | jq -r .amount); rt=$(echo "$m" | jq -r .reply_to)
  if [ "$a" -le 50000 ]; then ok=true; else ok=false; fi
  echo "charge order=$o amount=$a ok=$ok" >> /var/log/commlab/payment.log
  redis-cli LPUSH "$rt" "{\"order\": \"$o\", \"op\": \"charge\", \"ok\": $ok}" >/dev/null
done
'''
SAGA = r'''#!/bin/sh
# 주문 사가(오케스트레이터). 사용: sh /srv/lab/saga.sh <주문번호> <상품> <수량> <금액>
# 1) 재고 예약 → 2) 결제. 결과를 해시 order:<주문번호> 의 status 에 적고 찍는다.
O=$1; RT=reply:saga:$O
send() { redis-cli LPUSH "$1" "$2" >/dev/null; redis-cli --raw BLPOP "$RT" 5 | tail -1; }

r=$(send cmd:inventory "{\"op\": \"reserve\", \"order\": \"$O\", \"item\": \"$2\", \"qty\": $3, \"reply_to\": \"$RT\"}")
if [ "$(echo "$r" | jq -r .ok)" != true ]; then redis-cli HSET order:$O status rejected >/dev/null; echo rejected; exit 1; fi

r=$(send cmd:payment "{\"op\": \"charge\", \"order\": \"$O\", \"amount\": $4, \"reply_to\": \"$RT\"}")
if [ "$(echo "$r" | jq -r .ok)" != true ]; then redis-cli HSET order:$O status failed >/dev/null; echo failed; exit 1; fi

redis-cli HSET order:$O status confirmed >/dev/null; echo confirmed
'''
STOCK = r'''for it in lamp fan dock hub cable; do redis-cli HSET stock $it $(( 20 + RANDOM % 30 )) >/dev/null; done
'''
SG = ('T=s$(date +%s%N | cut -c9-16); I=$(shuf -n1 -e lamp fan dock hub cable); S0=$(redis-cli HGET stock $I); '
      'timeout 8 sh /srv/lab/saga.sh $T-x $I 3 90000 > /var/tmp/.sg_out 2>/dev/null; '
      '[ "$(redis-cli HGET stock $I)" = "$S0" ] && [ "$(redis-cli HGET order:$T-x status)" = cancelled ] && [ "$(cat /var/tmp/.sg_out)" = cancelled ] && '
      'grep -q "^release order=$T-x item=$I qty=3 ok=true$" /var/log/commlab/inventory.log && grep -q "^charge order=$T-x .* ok=false$" /var/log/commlab/payment.log')
SG2 = ('T=s$(date +%s%N | cut -c9-16); I=$(shuf -n1 -e lamp fan dock hub cable); S0=$(redis-cli HGET stock $I); '
       'timeout 8 sh /srv/lab/saga.sh $T-y $I 2 1000 > /var/tmp/.sg_out 2>/dev/null; '
       '[ "$(redis-cli HGET stock $I)" = "$((S0 - 2))" ] && [ "$(redis-cli HGET order:$T-y status)" = confirmed ] && ! grep -q "^release order=$T-y " /var/log/commlab/inventory.log')
b.nt('결제가 거절되면 재고 예약을 되돌리기(사가 보상)',
     NOTE + '\n\n재고 서비스와 결제 서비스가 Redis 목록으로 명령을 받습니다.\n'
     '- 재고: `cmd:inventory` 에 `{"op": "reserve" 또는 "release", "order", "item", "qty", "reply_to"}`. 예약하면 해시 `stock` 에서 빼고, 풀면 더한다. 기록 `/var/log/commlab/inventory.log`\n'
     '- 결제: `cmd:payment` 에 `{"op": "charge", "order", "amount", "reply_to"}`. 50000 을 넘으면 거절. 기록 `/var/log/commlab/payment.log`\n'
     '- 둘 다 `reply_to` 목록에 `{"order", "op", "ok": true/false}` 로 답한다.\n\n'
     '주문 사가 `/srv/lab/saga.sh <주문번호> <상품> <수량> <금액>` 은 재고를 예약한 뒤 결제하는데, **결제가 거절되면 예약한 재고가 빠진 채로 남습니다**. '
     '`sh /srv/lab/saga.sh o-1 lamp 3 90000` 뒤 `redis-cli HGETALL stock` 을 보세요.\n\n'
     '결제가 거절되면 재고 서비스에 **예약을 푸는 보상 명령**(`release`, 같은 주문·상품·수량)을 보내 답을 받고, 주문 상태를 `cancelled` 로 두고 `cancelled` 를 찍게 고치세요. '
     '결제가 성공하는 주문과 재고가 모자란 주문은 지금처럼 동작해야 합니다.',
     '보상 명령도 다른 명령과 같은 방식으로 보내고 답을 받습니다. 답의 `ok` 는 `jq -r .ok` 로 꺼낼 수 있습니다.',
     "cat > /srv/lab/saga.sh <<'EOF'\n#!/bin/sh\nO=$1; RT=reply:saga:$O\nsend() { redis-cli LPUSH \"$1\" \"$2\" >/dev/null; redis-cli --raw BLPOP \"$RT\" 5 | tail -1; }\n"
     'r=$(send cmd:inventory "{\\"op\\": \\"reserve\\", \\"order\\": \\"$O\\", \\"item\\": \\"$2\\", \\"qty\\": $3, \\"reply_to\\": \\"$RT\\"}")\n'
     'if [ "$(echo "$r" | jq -r .ok)" != true ]; then redis-cli HSET order:$O status rejected >/dev/null; echo rejected; exit 1; fi\n'
     'r=$(send cmd:payment "{\\"op\\": \\"charge\\", \\"order\\": \\"$O\\", \\"amount\\": $4, \\"reply_to\\": \\"$RT\\"}")\n'
     'if [ "$(echo "$r" | jq -r .ok)" != true ]; then\n'
     '  # 보상: 앞 단계(재고 예약)를 거꾸로 한다\n'
     '  c=$(send cmd:inventory "{\\"op\\": \\"release\\", \\"order\\": \\"$O\\", \\"item\\": \\"$2\\", \\"qty\\": $3, \\"reply_to\\": \\"$RT\\"}")\n'
     '  [ "$(echo "$c" | jq -r .ok)" = true ] || { echo compensation-failed; exit 2; }\n'
     '  redis-cli HSET order:$O status cancelled >/dev/null; echo cancelled; exit 1\nfi\n'
     'redis-cli HSET order:$O status confirmed >/dev/null; echo confirmed\nEOF\n'
     'sh /srv/lab/saga.sh o-1 lamp 3 90000; redis-cli HGETALL stock; tail -2 /var/log/commlab/inventory.log\n\n'
     '# 서비스마다 DB 가 다르면 한 트랜잭션으로 되돌릴 수 없다. 앞 단계마다 거꾸로 하는 명령(보상)을 정해 두고 실패하면 역순으로 보낸다. '
     '보상도 실패할 수 있으니 멱등하게 만들고 성공할 때까지 다시 시도한다',
     lab(STOCK + bg('inv', INV) + bg('pay', PAY), files={f'{L}/saga.sh': SAGA}),
     [chk('결제가 거절되면 보상으로 재고를 되돌리고 cancelled', SG),
      chk('결제가 성공하면 재고가 빠지고 confirmed', SG2)])

# ---- 실습 2: 이벤트 스키마 버전
CONSUME = r'''#!/bin/sh
# 주문 이벤트 소비자: 목록 ev:orders 가 빌 때까지 꺼내 /srv/lab/ledger.txt 끝에 "주문번호 금액" 을 붙인다.
# 이벤트 형식(버전 1): {"v": 1, "order": "o-1", "amount": 1200}
while :; do
  m=$(redis-cli --raw RPOP ev:orders)
  [ -n "$m" ] || break
  echo "$m" | jq -r '"\(.order) \(.amount)"' >> /srv/lab/ledger.txt
done
'''
SV_PY = r'''import json, random, subprocess, sys
t = sys.argv[1]
evs, led, park = [], [], []
for k in range(10):
    o = '%s-%d' % (t, k); a = random.randint(1, 99) * 100
    kind = random.choice(['v1', 'v1n', 'v2', 'v2', 'v3']) if k > 2 else ['v1', 'v2', 'v3'][k]
    if kind == 'v1': e = {'v': 1, 'order': o, 'amount': a}
    elif kind == 'v1n': e = {'order': o, 'amount': a}
    elif kind == 'v2': e = {'v': 2, 'order_id': o, 'total': {'amount': a, 'currency': 'KRW'}, 'coupon': random.choice(['', 'WELCOME'])}
    else: e = {'v': 3, 'order_id': o, 'lines': [{'sku': 'x', 'amount': a}]}
    s = json.dumps(e)
    evs.append(s)
    (park if kind == 'v3' else led).append(s if kind == 'v3' else '%s %d' % (o, a))
for s in evs:
    subprocess.run(['redis-cli', 'LPUSH', 'ev:orders', s], stdout=subprocess.DEVNULL, check=True)
open('/var/tmp/.sv_led', 'w').write(''.join(l + '\n' for l in led))
open('/var/tmp/.sv_park', 'w').write(''.join(l + '\n' for l in park))
'''
SV = ('T=e$(date +%s%N | cut -c9-16); redis-cli DEL ev:orders ev:parked >/dev/null; : > /srv/lab/ledger.txt; '
      f'{pycheck(SV_PY)} $T && timeout 8 sh /srv/lab/consume.sh >/dev/null 2>&1; '
      '[ "$(cat /srv/lab/ledger.txt)" = "$(cat /var/tmp/.sv_led)" ] && [ "$(redis-cli LLEN ev:orders)" = 0 ]')
SV2 = ('redis-cli --raw LRANGE ev:parked 0 -1 | tac > /var/tmp/.sv_got; '
       '[ -s /var/tmp/.sv_park ] && [ "$(jq -c . /var/tmp/.sv_got)" = "$(jq -c . /var/tmp/.sv_park)" ]')
b.nt('옛 형식과 새 형식 이벤트를 함께 읽기',
     NOTE + '\n\n`/srv/lab/consume.sh` 는 목록 `ev:orders` 가 빌 때까지 주문 이벤트를 꺼내(`RPOP`) `/srv/lab/ledger.txt` 끝에 `주문번호 금액` 을 붙입니다. '
     '그런데 보내는 서비스들이 형식을 바꾸는 중이라 여러 버전이 섞여 옵니다.\n'
     '```\n버전 1:  {"v": 1, "order": "o-1", "amount": 1200}\n'
     '버전 1:  {"order": "o-2", "amount": 800}                      ← 아주 옛 서비스는 v 를 안 붙인다\n'
     '버전 2:  {"v": 2, "order_id": "o-3", "total": {"amount": 1500, "currency": "KRW"}, "coupon": "WELCOME"}\n'
     '버전 3:  {"v": 3, ...}                                         ← 아직 정해지지 않은 형식\n```\n'
     '`consume.sh` 를 고치세요.\n- 버전 1(v 가 없으면 1)과 버전 2 를 모두 읽어 `주문번호 금액` 을 적는다. 모르는 필드(`coupon` 등)는 무시한다.\n'
     '- 모르는 버전(1·2 가 아닌 것)은 장부에 적지도, 버리지도 말고 원래 메시지 그대로 목록 `ev:parked` 에 `LPUSH` 해 둔다.\n\n'
     '채점은 여러 버전이 섞인 새 이벤트 10개를 넣고 `consume.sh` 를 실행해 장부와 `ev:parked` 를 봅니다.',
     'jq 의 `//` 는 앞이 null 이면 뒤를 씁니다: `.v // 1`. 버전마다 꺼낼 경로가 다르니 `if .v == 2 then ... else ... end` 를 쓰거나 셸의 `case` 로 나누세요.',
     "cat > /srv/lab/consume.sh <<'EOF'\n#!/bin/sh\nwhile :; do\n  m=$(redis-cli --raw RPOP ev:orders)\n  [ -n \"$m\" ] || break\n"
     "  case \"$(echo \"$m\" | jq -r '.v // 1')\" in\n"
     "    1) echo \"$m\" | jq -r '\"\\(.order) \\(.amount)\"' >> /srv/lab/ledger.txt ;;\n"
     "    2) echo \"$m\" | jq -r '\"\\(.order_id) \\(.total.amount)\"' >> /srv/lab/ledger.txt ;;\n"
     '    *) redis-cli LPUSH ev:parked "$m" >/dev/null ;;      # 모르는 버전은 보류(버리지 않는다)\n  esac\ndone\nEOF\n'
     'sh /srv/lab/consume.sh; cat /srv/lab/ledger.txt; redis-cli LRANGE ev:parked 0 -1\n\n'
     '# 받는 쪽은 "아는 것만 읽고 모르는 필드는 무시" 하는 관대한 읽기(tolerant reader)를 한다. 모르는 버전을 버리면 데이터를 잃고, 오류로 멈추면 뒤 메시지가 막힌다. '
     '보류해 두었다가 소비자를 고친 뒤 다시 넣는다. 스키마 레지스트리(Avro·Protobuf)는 이런 호환성을 배포 전에 검사한다',
     lab(r'''redis-cli LPUSH ev:orders '{"v": 1, "order": "o-1", "amount": 1200}' '{"order": "o-2", "amount": 800}' '{"v": 2, "order_id": "o-3", "total": {"amount": 1500, "currency": "KRW"}, "coupon": "WELCOME"}' '{"v": 3, "order_id": "o-4", "lines": []}' >/dev/null
''', files={f'{L}/consume.sh': CONSUME}),
     [chk('버전 1·2 이벤트를 모두 장부에 맞게 적었다', SV),
      chk('모르는 버전은 원래 메시지 그대로 ev:parked 에 보류했다', SV2)])

# ---- 실습 3: 이벤트로 받은 사본과 버전
SEED3 = r'''python3 - <<'PY'
import random, subprocess
cities = ['Seoul', 'Busan', 'Incheon', 'Daegu', 'Gwangju', 'Daejeon', 'Ulsan', 'Suwon']
evs = []
for c in range(6):
    cid = 'c-%d' % random.randint(100, 999) + str(c)
    n = random.randint(2, 5)
    for v in range(1, n + 1):
        evs.append((cid, v, random.choice(['kim', 'lee', 'park', 'choi']) + str(v), random.choice(cities)))
random.shuffle(evs)                     # 재전송·파티션 사이 경쟁으로 순서가 섞여 도착한다
evs += random.sample(evs, 3)            # 같은 이벤트가 두 번 오기도 한다
for cid, v, name, city in evs:
    subprocess.run(['redis-cli', 'XADD', 'ev:customers', '*', 'id', cid, 'version', str(v), 'name', name, 'city', city], stdout=subprocess.DEVNULL, check=True)
PY
'''
APPLY = r'''#!/bin/sh
# 고객 사본 만들기: 스트림 ev:customers 의 "고객 정보 바뀜" 이벤트(필드 id, version, name, city)를 처음부터 읽어
# 해시 cust:<id> 에 version, name, city 를 적는다. 여러 번 실행해도 된다.
redis-cli --raw XRANGE ev:customers - + | awk 'NR % 9 == 0 {print p[3], p[5], p[7], $0} {p[NR % 9] = $0}' |
while read -r id v name city; do
  redis-cli HSET cust:$id version $v name $name city $city >/dev/null
done
'''
CU_PY = r'''import subprocess, sys
def r(*a): return subprocess.run(['redis-cli', '--raw'] + list(a), capture_output=True, text=True).stdout
lines = r('XRANGE', 'ev:customers', '-', '+').split('\n')
best = {}
for k in range(0, len(lines) - 8, 9):
    f = dict(zip(lines[k + 1:k + 9:2], lines[k + 2:k + 9:2]))
    v = int(f['version'])
    if f['id'] not in best or v > best[f['id']][0]:
        best[f['id']] = (v, f['name'], f['city'])
keys = sorted(x for x in r('KEYS', 'cust:*').split('\n') if x)
if keys != sorted('cust:' + i for i in best): sys.exit(1)
for i, (v, n, c) in best.items():
    h = r('HMGET', 'cust:' + i, 'version', 'name', 'city').split('\n')[:3]
    if h != [str(v), n, c]: sys.exit(1)
'''
CU = ('timeout 8 sh /srv/lab/apply.sh >/dev/null 2>&1; ' + pycheck(CU_PY))
CU2 = ('C=$(redis-cli --raw XRANGE ev:customers - + COUNT 1 | sed -n 3p); M=$(redis-cli --raw HGET cust:$C version); '
       'redis-cli XADD ev:customers "*" id $C version $((M + 1)) name newest city Jeju >/dev/null; '
       'redis-cli XADD ev:customers "*" id $C version 1 name stale city STALE >/dev/null; '
       'timeout 8 sh /srv/lab/apply.sh >/dev/null 2>&1; timeout 8 sh /srv/lab/apply.sh >/dev/null 2>&1; '
       '[ "$(redis-cli --raw HGET cust:$C city)" = Jeju ] && ' + pycheck(CU_PY))
b.nt('이벤트로 받은 고객 사본에 옛 이벤트가 덮어쓰지 않게',
     NOTE + '\n\n배송 서비스는 고객 서비스를 부르지 않고, 스트림 `ev:customers` 로 오는 "고객 정보 바뀜" 이벤트(필드 `id`, `version`, `name`, `city`)로 '
     '자기 사본(해시 `cust:<id>`)을 만들어 씁니다. 고객 서비스는 바뀔 때마다 `version` 을 1씩 올려 이벤트에 **바뀐 정보 전체**를 싣습니다.\n\n'
     '그런데 이벤트가 재전송·경쟁 때문에 **순서가 섞이고 두 번 오기도 해서**, `/srv/lab/apply.sh` 로 만든 사본에 옛 주소가 남습니다.\n\n'
     '`apply.sh` 를 고쳐, 고객마다 **가장 큰 version** 의 정보가 사본에 남게 하세요. 사본에 있는 version 보다 작거나 같은 이벤트는 무시합니다. 여러 번 실행해도 결과가 같아야 합니다.\n\n'
     '채점은 `apply.sh` 를 실행해 사본을 보고, 새 version 과 늦게 온 version 1 이벤트를 넣은 뒤 두 번 더 실행해 봅니다.',
     '`redis-cli HGET 키 필드` 로 해시의 필드 하나를 읽을 수 있습니다. 없는 필드는 빈 값이 나옵니다.',
     "cat > /srv/lab/apply.sh <<'EOF'\n#!/bin/sh\n"
     "redis-cli --raw XRANGE ev:customers - + | awk 'NR % 9 == 0 {print p[3], p[5], p[7], $0} {p[NR % 9] = $0}' |\n"
     'while read -r id v name city; do\n  cur=$(redis-cli --raw HGET cust:$id version); [ -n "$cur" ] || cur=0\n'
     '  [ "$v" -gt "$cur" ] && redis-cli HSET cust:$id version $v name $name city $city >/dev/null      # 더 새 것만\ndone\nexit 0\nEOF\n'
     'sh /srv/lab/apply.sh; for k in $(redis-cli KEYS "cust:*"); do echo "$k $(redis-cli HGET $k version) $(redis-cli HGET $k city)"; done\n\n'
     '# 이벤트에 상태 전체를 실으면 받는 쪽은 보낸 쪽 없이 일할 수 있다. 대신 늦게 온 옛 이벤트가 새 값을 덮지 않게 버전(순번)을 비교해야 한다. '
     '읽고 비교하고 쓰는 사이에 다른 작업자가 끼어들 수 있으면 Lua 스크립트나 WATCH 로 묶는다',
     lab(SEED3, files={f'{L}/apply.sh': APPLY}),
     [chk('고객마다 가장 큰 version 의 정보가 사본에 있다', CU),
      chk('늦게 온 옛 이벤트는 새 값을 덮지 않는다', CU2)])

# ---- 실습 4: 추적 ID 이어 붙이기
WORKER = r'''#!/bin/sh
# 주문 처리 작업자: q:orders 에서 {"order", "trace_id", "span_id"} 를 꺼내 처리하고
# 배송 요청 {"order"} 를 q:shipping 에 넣는다. 처리 기록은 /var/log/commlab/worker.log.
while :; do
  m=$(redis-cli --raw BRPOP q:orders 0 | tail -1)
  o=$(echo "$m" | jq -r .order)
  redis-cli LPUSH q:shipping "$(jq -nc --arg o "$o" '{order: $o}')" >/dev/null
  echo "$(date +%s) processed order=$o" >> /var/log/commlab/worker.log
done
'''
RESTART = r'''#!/bin/sh
# 작업자를 /srv/lab/worker.sh 로 다시 띄운다
f=/run/commlab/bg-worker.pid
if [ -f $f ]; then p=$(cat $f); kill -0 "$p" 2>/dev/null && grep -q .lab_bg_ /proc/$p/cmdline 2>/dev/null && kill -9 -$p; fi      # 프로세스 묶음째(BRPOP 하던 손자까지) 끈다
cp /srv/lab/worker.sh /var/tmp/.lab_bg_worker.sh
setsid nohup sh /var/tmp/.lab_bg_worker.sh >/dev/null 2>&1 &
echo $! > $f
sleep 0.3; echo "worker restarted"
'''
TR_PY = r'''import json, os, re, subprocess, sys, time
def r(*a): return subprocess.run(['redis-cli', '--raw'] + list(a), capture_output=True, text=True).stdout
t = sys.argv[1]
sent = {}
subprocess.run(['redis-cli', 'DEL', 'q:shipping'], stdout=subprocess.DEVNULL)
for k in range(4):
    o = '%s-%d' % (t, k)
    if k < 3:
        sent[o] = (os.urandom(16).hex(), os.urandom(8).hex())
        m = {'order': o, 'trace_id': sent[o][0], 'span_id': sent[o][1]}
    else:
        sent[o] = None
        m = {'order': o}
    subprocess.run(['redis-cli', 'LPUSH', 'q:orders', json.dumps(m)], stdout=subprocess.DEVNULL, check=True)
for _ in range(40):
    if r('LLEN', 'q:shipping').strip() == '4': break
    time.sleep(0.1)
out = {}
for line in r('LRANGE', 'q:shipping', '0', '-1').split('\n'):
    if line.strip():
        d = json.loads(line); out[d.get('order')] = d
log = open('/var/log/commlab/worker.log').read()
hx = lambda s, n: isinstance(s, str) and re.fullmatch('[0-9a-f]{%d}' % n, s)
for o, ts in sent.items():
    d = out.get(o)
    if not d or not hx(d.get('trace_id'), 32) or not hx(d.get('span_id'), 16): sys.exit(1)
    if ts:
        if d['trace_id'] != ts[0] or d.get('parent_id') != ts[1] or d['span_id'] == ts[1]: sys.exit(1)
    elif d.get('parent_id'): sys.exit(1)
    if not re.search('order=%s .*trace=%s|trace=%s .*order=%s' % (o, d['trace_id'], d['trace_id'], o), log): sys.exit(1)
'''
TR = 'T=r$(date +%s%N | cut -c9-16); ' + pycheck(TR_PY) + ' $T'
b.nt('큐를 지나도 추적 ID 가 이어지게',
     NOTE + '\n\n주문 처리 작업자(`/srv/lab/worker.sh`, 지금 떠 있음)는 큐 `q:orders` 에서 `{"order", "trace_id", "span_id"}` 를 꺼내 배송 요청 `{"order"}` 를 큐 `q:shipping` 에 넣고, '
     '`/var/log/commlab/worker.log` 에 기록합니다. 배송 요청과 기록에 추적 정보가 없어 **배송 쪽부터 추적이 끊깁니다**.\n\n'
     '`worker.sh` 를 고친 뒤 `sh /srv/lab/restart-worker.sh` 로 다시 띄우세요.\n'
     '- 배송 요청에 `trace_id` 는 받은 것 **그대로**, `parent_id` 는 받은 메시지의 `span_id`, `span_id` 는 작업자가 **새로 만든** 16자리 16진수를 싣는다.\n'
     '- 받은 메시지에 `trace_id` 가 없으면 새 추적을 시작한다: `trace_id` 를 32자리 16진수로 새로 만들고 `parent_id` 는 넣지 않는다.\n'
     '- 기록 줄에 `order=<주문번호>` 와 함께 `trace=<trace_id>` 를 남긴다.\n\n'
     '채점은 새 주문 4개(그중 하나는 추적 정보 없음)를 넣고 3초 안에 나온 배송 요청과 기록을 봅니다.',
     '16진수 n바이트는 `od -An -N8 -tx1 /dev/urandom | tr -d \' \\n\'`(16자리), `-N16` 이면 32자리입니다. 배송 요청 JSON 은 `jq -nc --arg ...` 로 만들면 따옴표를 덜 신경 써도 됩니다.',
     "cat > /srv/lab/worker.sh <<'EOF'\n#!/bin/sh\nhex() { od -An -N$1 -tx1 /dev/urandom | tr -d ' \\n'; }\nwhile :; do\n"
     '  m=$(redis-cli --raw BRPOP q:orders 0 | tail -1)\n'
     "  o=$(echo \"$m\" | jq -r .order); t=$(echo \"$m\" | jq -r '.trace_id // empty'); p=$(echo \"$m\" | jq -r '.span_id // empty')\n"
     '  [ -n "$t" ] || { t=$(hex 16); p=; }       # 추적 정보가 없으면 새 추적을 시작\n  s=$(hex 8)\n'
     '  if [ -n "$p" ]; then j=$(jq -nc --arg o "$o" --arg t "$t" --arg p "$p" --arg s "$s" \'{order: $o, trace_id: $t, parent_id: $p, span_id: $s}\')\n'
     '  else j=$(jq -nc --arg o "$o" --arg t "$t" --arg s "$s" \'{order: $o, trace_id: $t, span_id: $s}\'); fi\n'
     '  redis-cli LPUSH q:shipping "$j" >/dev/null\n  echo "$(date +%s) processed order=$o trace=$t" >> /var/log/commlab/worker.log\ndone\nEOF\n'
     'sh /srv/lab/restart-worker.sh\nredis-cli LPUSH q:orders \'{"order": "o-1", "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736", "span_id": "00f067aa0ba902b7"}\'\n'
     'sleep 1; redis-cli LRANGE q:shipping 0 -1; tail -1 /var/log/commlab/worker.log\n\n'
     '# HTTP 는 traceparent 머리글로, 메시지는 메시지 머리글·속성으로 추적 정보를 넘긴다(W3C Trace Context, OpenTelemetry 메시징 계측). '
     '같은 trace_id 로 이어져야 "주문 API → 큐 → 작업자 → 배송" 이 한 줄로 보인다',
     lab('chmod 755 /srv/lab/*.sh\nsh /srv/lab/restart-worker.sh >/dev/null\n',
         files={f'{L}/worker.sh': WORKER, f'{L}/restart-worker.sh': RESTART}),
     [chk('배송 요청과 기록에 추적 ID 를 이어 붙였다', TR)])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    5: '''# 결제가 거절되면 앞에서 한 예약을 푼다. 예약 명령에서 op 만 release 로 바꿔 보내면 된다
```edit /srv/lab/saga.sh
 r=$(send cmd:payment "{\\"op\\": \\"charge\\", \\"order\\": \\"$O\\", \\"amount\\": $4, \\"reply_to\\": \\"$RT\\"}")
-if [ "$(echo "$r" | jq -r .ok)" != true ]; then redis-cli HSET order:$O status failed >/dev/null; echo failed; exit 1; fi
+if [ "$(echo "$r" | jq -r .ok)" != true ]; then
+  send cmd:inventory "{\\"op\\": \\"release\\", \\"order\\": \\"$O\\", \\"item\\": \\"$2\\", \\"qty\\": $3, \\"reply_to\\": \\"$RT\\"}" >/dev/null
+  redis-cli HSET order:$O status cancelled >/dev/null; echo cancelled; exit 1
+fi
 
```

sh /srv/lab/saga.sh o-1 lamp 3 90000
redis-cli HGETALL stock
tail -n 2 /var/log/commlab/inventory.log

# 서비스마다 DB 가 다르면 한 트랜잭션으로 되돌릴 수 없다. 앞 단계마다 거꾸로 하는 명령(보상)을 정해 두고 실패하면 역순으로 보낸다. 보상도 실패할 수 있으니 멱등하게 만들고 성공할 때까지 다시 시도한다''',
    6: '''# 버전에 따라 읽는 자리를 바꾼다. v 가 없으면 1 로 본다. 모르는 버전은 버리지 않고 따로 둔다
```edit /srv/lab/consume.sh
   [ -n "$m" ] || break
-  echo "$m" | jq -r '"\\(.order) \\(.amount)"' >> /srv/lab/ledger.txt
+  v=$(echo "$m" | jq -r '.v // 1')
+  case "$v" in
+    1) echo "$m" | jq -r '"\\(.order) \\(.amount)"' >> /srv/lab/ledger.txt ;;
+    2) echo "$m" | jq -r '"\\(.order_id) \\(.total.amount)"' >> /srv/lab/ledger.txt ;;
+    *) redis-cli LPUSH ev:parked "$m" >/dev/null ;;
+  esac
 done
```

sh /srv/lab/consume.sh
cat /srv/lab/ledger.txt
redis-cli LRANGE ev:parked 0 -1

# 받는 쪽은 "아는 것만 읽고 모르는 필드는 무시" 하는 관대한 읽기(tolerant reader)를 한다. 모르는 버전을 버리면 데이터를 잃고, 오류로 멈추면 뒤 메시지가 막힌다. 보류해 두었다가 소비자를 고친 뒤 다시 넣는다. 스키마 레지스트리(Avro·Protobuf)는 이런 호환성을 배포 전에 검사한다''',
    7: '''# 사본의 version 을 먼저 읽고(없으면 0), 더 새 이벤트일 때만 적는다
```edit /srv/lab/apply.sh
 while read -r id v name city; do
-  redis-cli HSET cust:$id version $v name $name city $city >/dev/null
+  cur=$(redis-cli --raw HGET cust:$id version)
+  if [ "$v" -gt "${cur:-0}" ]; then
+    redis-cli HSET cust:$id version $v name $name city $city >/dev/null
+  fi
 done
```

sh /srv/lab/apply.sh
for k in $(redis-cli KEYS 'cust:*'); do echo $k; redis-cli HGETALL $k; done

# 이벤트에 상태 전체를 실으면 받는 쪽은 보낸 쪽 없이 일할 수 있다. 대신 늦게 온 옛 이벤트가 새 값을 덮지 않게 버전(순번)을 비교해야 한다. 읽고 비교하고 쓰는 사이에 다른 작업자가 끼어들 수 있으면 Lua 스크립트나 WATCH 로 묶는다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    8: dict(file='/srv/lab/worker.sh', runs=['sh /srv/lab/restart-worker.sh', 'redis-cli LPUSH q:orders \'{"order": "o-1", "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736", "span_id": "00f067aa0ba902b7"}\'', 'sleep 1; redis-cli LRANGE q:shipping 0 -1', 'tail -n 1 /var/log/commlab/worker.log'], code=r'''
#!/bin/sh
# 주문 처리 작업자: q:orders 에서 {"order", "trace_id", "span_id"} 를 꺼내 처리하고
# 배송 요청을 q:shipping 에 넣는다. 처리 기록은 /var/log/commlab/worker.log.
hex() { openssl rand -hex $1; }          # hex 8 은 16자리, hex 16 은 32자리 16진수를 만든다
while :; do
  m=$(redis-cli --raw BRPOP q:orders 0 | tail -1)
  o=$(echo "$m" | jq -r .order)
  t=$(echo "$m" | jq -r '.trace_id // empty')      # 없으면 빈 값
  p=$(echo "$m" | jq -r '.span_id // empty')
  #[ t 가 비어 있으면 새 추적을 시작한다: t 에 hex 16 의 결과를 담고 p 는 비운다
  #> 추적 정보 없이 온 주문은 여기서부터 새 추적이 시작된다
  [ -n "$t" ] || { t=$(hex 16); p=; }
  #]
  #[ 작업자의 span_id 를 hex 8 로 새로 만들어 s 에 담는다
  #> 추적 ID 는 끝까지 같고, 구간(span) ID 는 일하는 곳마다 새로 만든다
  s=$(hex 8)
  #]
  #[ 배송 요청에 trace_id 는 $t, parent_id 는 $p, span_id 는 $s 로 싣는다
  #> 받은 span_id 가 새 구간의 부모가 된다. 받은 것이 없으면 아래 줄이 parent_id 를 뺀다
  #| j=$(jq -nc --arg o "$o" '{order: $o}')
  j=$(jq -nc --arg o "$o" --arg t "$t" --arg p "$p" --arg s "$s" '{order: $o, trace_id: $t, parent_id: $p, span_id: $s}')
  #]
  [ -n "$p" ] || j=$(echo "$j" | jq -c 'del(.parent_id)')
  redis-cli LPUSH q:shipping "$j" >/dev/null
  #[ 기록 줄 끝에 trace=<trace_id> 도 남긴다
  #> 기록에서도 추적 ID 로 찾을 수 있어야 한다
  #| echo "$(date +%s) processed order=$o" >> /var/log/commlab/worker.log
  echo "$(date +%s) processed order=$o trace=$t" >> /var/log/commlab/worker.log
  #]
done
'''),
})

if __name__ == '__main__':
    preview(b)
