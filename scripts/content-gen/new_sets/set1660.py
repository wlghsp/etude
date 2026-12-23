import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from comm_lab import L, LOGD, put, setup
# 세트 1660: 서비스 간 통신 단원 183(메시지 기반 통신) 두 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-17 Jiho "계속 진행"(단원마다 두 번째 세트).
# 1654 는 reply_to·상관 ID·패턴 구독·Pub/Sub 대 작업 큐였다. 소비자 그룹·DLQ 는 메시지 큐 단원 149 에 있다.
#   여기서는 DB 저장과 메시지 발행을 함께 하는 아웃박스, 키별 순서 보장, 끊겼던 소비자의 이어 읽기(XREAD, 마지막 id), 시한이 지난 요청 버리기를 다룬다.
# 샌드박스 linux-comm(기본 이미지의 redis-server 6.0, python3 sqlite3. sqlite3 CLI 는 없다). 배경 작업자는 1654 와 같은 방식(PID 파일 + 명령줄 확인).
# Redis 6.0 이라 XRANGE 의 "(" 배타 시작은 없다(6.2부터). XREAD STREAMS 키 id 는 그 id 다음부터 준다.

DOCS = [{"title": "microservices.io: Transactional outbox", "url": "https://microservices.io/patterns/data/transactional-outbox.html"},
        {"title": "Redis 문서: XREAD", "url": "https://redis.io/docs/latest/commands/xread/"},
        {"title": "Kafka 문서: 파티션과 순서(Topics and Logs)", "url": "https://kafka.apache.org/documentation/#intro_concepts_and_terms"}]
NOTE = '이 터미널에는 Redis(`redis-cli`, `localhost:6379`)가 떠 있습니다.'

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


def lab(after='', files=None):
    return setup('', body='', files=files, after=REDIS + after)


b = SetBuilder(1660, '메시지 기반 통신 2: 아웃박스, 키별 순서, 이어 읽기, 시한 지난 요청',
               '메시지로 잇는 서비스에서 실제로 자주 터지는 네 가지를 고칩니다. DB 에는 저장됐는데 이벤트가 안 나가는 문제(아웃박스), 같은 주문의 이벤트 순서가 뒤집히는 문제(키별 순서), '
               '잠시 끊겼던 소비자가 놓친 메시지(마지막 id 부터 이어 읽기), 보낸 쪽이 이미 포기한 요청을 처리하느라 시간을 버리는 문제(시한)입니다.',
               'linux-comm', '서비스 간 통신', 183, 35, '📮', DOCS, 1660)
b.use_case = '주문은 저장됐는데 배송 이벤트가 사라지거나, "배송됨" 다음에 "결제됨" 이 덮어쓰는 장애를 메시지 설계로 막을 수 있어요.'

b.choice('저장하고 발행하기의 함정',
         '주문 서비스가 DB 에 주문을 커밋한 다음 메시지 브로커에 "주문 생성" 이벤트를 보냅니다. 커밋과 발행 사이에 프로세스가 죽으면 어떻게 되나?',
         'DB 커밋과 브로커 발행은 서로 다른 시스템이라 한 트랜잭션으로 묶이지 않습니다.',
         ['주문은 DB 에 남고 이벤트는 영영 사라진다', '주문과 이벤트가 함께 되돌려진다', '브로커가 DB 를 읽어 이벤트를 다시 만든다', '이벤트만 나가고 주문은 사라진다'], 0,
         '두 저장소에 따로 쓰는 "이중 쓰기" 는 중간에 죽으면 한쪽만 남습니다. 아웃박스 패턴은 이벤트를 같은 DB 의 outbox 테이블에 주문과 한 트랜잭션으로 쓰고, '
         '별도 중계기가 outbox 를 읽어 발행한 뒤 표시합니다. 중계기는 발행 후 표시 전에 죽으면 다시 보내므로 받는 쪽은 중복을 견뎌야 합니다(적어도 한 번).')
b.choice('같은 주문의 순서를 지키려면',
         'Kafka 토픽에 파티션이 6개이고 소비자 6개가 나눠 읽습니다. 주문 하나의 "생성 → 결제 → 배송" 이벤트를 순서대로 처리하게 하려면?',
         'Kafka 는 파티션 안에서만 순서를 지킵니다.',
         ['주문 번호를 키로 보내 한 파티션에 모은다', '파티션을 하나로 줄이고 소비자를 하나만 쓴다', '이벤트마다 무작위 키를 주어 고르게 나눈다', '소비자마다 처리 시간을 똑같이 맞춰 둔다'], 0,
         '같은 키는 같은 파티션으로 가고, 한 파티션은 한 소비자가 차례로 읽으니 주문별 순서가 지켜집니다. 파티션을 하나로 줄이면 순서는 지키지만 병렬성을 모두 잃습니다. '
         '전체 순서가 아니라 "같은 주문 안에서의 순서" 만 필요하다는 점이 핵심입니다.')
b.choice('요청 메시지에 시한을 싣는 이유',
         '견적 요청을 큐로 받는 서비스가 밀려서 요청이 큐에 10초씩 머뭅니다. 보내는 쪽은 2초 기다리다 포기합니다. 요청 메시지에 `expires_at` 을 실어 보내면 무엇이 좋아지나?',
         '보내는 쪽이 이미 포기한 요청을 처리해도 받을 사람이 없습니다.',
         ['포기한 요청을 건너뛰어 밀린 큐를 빨리 줄인다', '큐에 넣는 순간 브로커가 요청을 더 빨리 보낸다', '보내는 쪽이 포기하지 않고 끝까지 기다린다', '만료된 요청을 브로커가 자동으로 재시도한다'], 0,
         '시한이 지난 요청을 처리하는 것은 순수한 낭비이고, 밀린 큐를 더 밀리게 합니다. 받는 쪽이 꺼낼 때 시한을 보고 버리면 아직 기다리는 요청부터 처리할 수 있습니다. '
         'HTTP·gRPC 의 데드라인 전파와 같은 생각을 메시지에 옮긴 것입니다.')
b.fill('놓친 메시지 이어 읽기',
       '소비자가 마지막으로 처리한 Stream 항목 id 가 `1702000000000-3` 입니다. 그다음 항목부터 100개까지 읽으세요. 빈칸을 채우세요.',
       '스트림 읽기 명령과, 읽을 스트림 이름 앞에 붙는 낱말입니다.',
       'redis-cli {0} COUNT 100 {1} ev:orders 1702000000000-3',
       ['XREAD', 'STREAMS', 'XRANGE', 'SUBSCRIBE', 'XADD', 'KEYS'], [0, 1],
       '`XREAD ... STREAMS 키 id` 는 그 id **다음** 항목부터 줍니다. 처리한 마지막 id 를 저장해 두면 끊겼다 돌아와도 놓친 것부터 이어 읽습니다. '
       'Pub/Sub 은 구독 중이 아닐 때 온 메시지를 남기지 않으므로 이렇게 할 수 없습니다. `XRANGE` 는 시작 id 를 포함합니다(배타 시작 `(` 는 6.2부터).')

# ---- 실습 1: 아웃박스
ORDER_PY = '''import os, sqlite3, subprocess, sys, json
# 사용: python3 /srv/lab/place_order.py <주문번호> <금액>
# 주문을 저장하고 "주문 생성" 이벤트를 Redis 목록 events:order 에 보낸다.
oid, amount = sys.argv[1], int(sys.argv[2])
db = sqlite3.connect('/srv/lab/shop.db')
db.execute('INSERT INTO orders(id, amount) VALUES (?, ?)', (oid, amount))
db.commit()
if os.environ.get('CRASH') == '1':      # 커밋 직후 프로세스가 죽는 상황 흉내
    os._exit(1)
subprocess.run(['redis-cli', 'LPUSH', 'events:order', json.dumps({'order_id': oid, 'amount': amount})], stdout=subprocess.DEVNULL, check=True)
'''
DB_INIT = r'''python3 -c "import sqlite3; d=sqlite3.connect('/srv/lab/shop.db'); d.execute('CREATE TABLE orders(id TEXT PRIMARY KEY, amount INTEGER)'); d.execute('CREATE TABLE outbox(seq INTEGER PRIMARY KEY AUTOINCREMENT, payload TEXT NOT NULL, sent INTEGER NOT NULL DEFAULT 0)'); d.commit()"
'''
OB = ('T=t$(date +%s%N | cut -c10-16); redis-cli DEL events:order >/dev/null; '
      'timeout 5 python3 /srv/lab/place_order.py $T-a 100 >/dev/null 2>&1; CRASH=1 timeout 5 python3 /srv/lab/place_order.py $T-b 250 >/dev/null 2>&1; '
      'N=$(python3 -c "import sqlite3,sys; d=sqlite3.connect(\'/srv/lab/shop.db\'); print(d.execute(\'SELECT count(*) FROM orders WHERE id LIKE ?\', (sys.argv[1] + \'-%\',)).fetchone()[0], d.execute(\'SELECT count(*) FROM outbox WHERE sent = 0 AND payload LIKE ?\', (\'%\' + sys.argv[1] + \'-%\',)).fetchone()[0])" $T); '
      'echo $T > /var/tmp/.ob_t; [ "$N" = "2 2" ] && [ "$(redis-cli LLEN events:order)" = 0 ]')
OB2 = ('T=$(cat /var/tmp/.ob_t); timeout 5 python3 /srv/lab/relay.py >/dev/null 2>&1; timeout 5 python3 /srv/lab/relay.py >/dev/null 2>&1; '
       'redis-cli --raw LRANGE events:order 0 -1 > /var/tmp/.ob_ev; '
       '[ "$(wc -l < /var/tmp/.ob_ev)" = 2 ] && [ "$(jq -r .order_id /var/tmp/.ob_ev | sort | tr "\\n" " ")" = "$T-a $T-b " ] && '
       '[ "$(jq -r .amount /var/tmp/.ob_ev | sort -n | tr "\\n" " ")" = "100 250 " ] && '
       '[ "$(python3 -c "import sqlite3; print(sqlite3.connect(\'/srv/lab/shop.db\').execute(\'SELECT count(*) FROM outbox WHERE sent = 0\').fetchone()[0])")" = 0 ]')
b.nt('커밋 직후 죽어도 이벤트가 사라지지 않게(아웃박스)',
     NOTE + '\n\n`/srv/lab/place_order.py <주문번호> <금액>` 은 주문을 SQLite(`/srv/lab/shop.db`)에 저장하고 이벤트를 Redis 목록 `events:order` 에 보냅니다. '
     '`CRASH=1` 을 주면 커밋 직후 죽는 상황이 되어 **주문은 있는데 이벤트가 없습니다**. 아웃박스 패턴으로 고치세요.\n\n'
     '1. `place_order.py`: Redis 에 직접 보내지 말고, 주문과 같은 트랜잭션으로 `outbox` 테이블(이미 있음: `seq`, `payload`, `sent`)에 이벤트 JSON `{"order_id": ..., "amount": ...}` 을 넣는다.\n'
     '2. `/srv/lab/relay.py` 를 새로 만든다: `sent = 0` 인 outbox 행을 순서대로 `events:order` 에 LPUSH 하고 `sent = 1` 로 바꾼다. 여러 번 실행해도 같은 이벤트를 다시 보내지 않는다.\n\n'
     '채점: 주문 두 개(하나는 `CRASH=1`)를 넣고 outbox 에 둘 다 있는지, 그다음 `relay.py` 를 두 번 실행해 이벤트가 정확히 두 개인지 봅니다.',
     'INSERT 두 개를 하고 `db.commit()` 을 한 번 하면 한 트랜잭션입니다. `CRASH` 줄은 그대로 두어도 됩니다(커밋 뒤에 죽어도 outbox 에 이미 있으니까요). relay 는 한 행 보낼 때마다 `UPDATE outbox SET sent = 1 WHERE seq = ?` 후 커밋합니다.',
     "cat > /srv/lab/place_order.py <<'EOF'\nimport os, sqlite3, sys, json\noid, amount = sys.argv[1], int(sys.argv[2])\ndb = sqlite3.connect('/srv/lab/shop.db')\n"
     "db.execute('INSERT INTO orders(id, amount) VALUES (?, ?)', (oid, amount))\n"
     "db.execute('INSERT INTO outbox(payload) VALUES (?)', (json.dumps({'order_id': oid, 'amount': amount}),))\ndb.commit()   # 주문과 이벤트가 함께 저장되거나 함께 없다\n"
     "if os.environ.get('CRASH') == '1':\n    os._exit(1)\nEOF\n"
     "cat > /srv/lab/relay.py <<'EOF'\nimport sqlite3, subprocess\ndb = sqlite3.connect('/srv/lab/shop.db')\n"
     "for seq, payload in db.execute('SELECT seq, payload FROM outbox WHERE sent = 0 ORDER BY seq').fetchall():\n"
     "    subprocess.run(['redis-cli', 'LPUSH', 'events:order', payload], stdout=subprocess.DEVNULL, check=True)\n"
     "    db.execute('UPDATE outbox SET sent = 1 WHERE seq = ?', (seq,)); db.commit()\nEOF\n"
     'python3 /srv/lab/place_order.py o-1 100; CRASH=1 python3 /srv/lab/place_order.py o-2 250\npython3 /srv/lab/relay.py; redis-cli LRANGE events:order 0 -1\n\n'
     '# LPUSH 뒤 UPDATE 전에 죽으면 다시 보낸다(적어도 한 번). 그래서 받는 쪽은 order_id 로 중복을 걸러야 한다. 운영에서는 DB 변경 로그를 읽는 CDC(Debezium 등)로 중계하기도 한다',
     lab(DB_INIT, files={f'{L}/place_order.py': ORDER_PY}),
     [chk('죽은 주문도 outbox 에 남고 바로 보내지 않는다', OB),
      chk('중계기를 두 번 돌려도 이벤트는 주문마다 하나', OB2)])

# ---- 실습 2: 키별 순서
WORKER2 = r'''#!/bin/sh
# 주문 상태 작업자. 사용: sh /srv/lab/worker.sh <작업자 이름>
# 이벤트 "주문번호 상태" 를 꺼내 처리하고 Redis 해시 state 에 주문의 현재 상태를 적는다.
# 상태마다 처리 시간이 다르다(created 0.6초, paid 0.3초, shipped 0.05초).
W=$1
while :; do
  ev=$(redis-cli --raw BRPOP q:events 0 | tail -1)
  set -- $ev; o=$1; st=$2
  case $st in created) sleep 0.6 ;; paid) sleep 0.3 ;; *) sleep 0.05 ;; esac
  redis-cli HSET state "$o" "$st" >/dev/null
  echo "$W $o $st" >> /var/log/commlab/worker.log
done
'''
PRODUCE2 = '''#!/bin/sh
# 주문 이벤트 넣기. 사용: sh /srv/lab/produce.sh o-1 o-2 ...
# 주문마다 created, paid, shipped 를 차례로 넣는다.
for o in "$@"; do
  for st in created paid shipped; do
    redis-cli LPUSH q:events "$o $st" >/dev/null
  done
done
'''
RESTART2 = r'''#!/bin/sh
# 작업자 둘(w1, w2)을 /srv/lab/worker.sh 로 다시 띄운다. 작업자 이름이 첫 인자로 넘어간다.
for w in w1 w2; do
  f=/run/commlab/bg-$w.pid
  if [ -f $f ]; then p=$(cat $f); kill -0 "$p" 2>/dev/null && grep -q .lab_bg_ /proc/$p/cmdline 2>/dev/null && { pkill -9 -P "$p" || true; kill -9 "$p"; }; fi
  cp /srv/lab/worker.sh /var/tmp/.lab_bg_$w.sh
  nohup sh /var/tmp/.lab_bg_$w.sh $w >/dev/null 2>&1 &
  echo $! > $f
done
sleep 0.5; echo "workers restarted"
'''
# 주문 12개: 학습자의 해시로 모두 한 큐에 몰릴 확률은 2/4096. 끝날 때까지 최대 11초 기다린다(한 큐에 9개 몰려도 약 8.6초)
ORD = (': > /var/log/commlab/worker.log; T=t$(date +%s%N | cut -c10-16); '
       'timeout 3 sh /srv/lab/produce.sh $(for k in 1 2 3 4 5 6 7 8 9 10 11 12; do echo $T-$k; done) >/dev/null 2>&1; '
       'i=0; until [ "$(grep -c " $T-" /var/log/commlab/worker.log)" -ge 36 ] || [ $i -ge 110 ]; do sleep 0.1; i=$((i+1)); done; sleep 0.3; '
       'for k in 1 2 3 4 5 6 7 8 9 10 11 12; do [ "$(redis-cli --raw HGET state $T-$k)" = shipped ] || exit 1; done; '
       '[ "$(grep " $T-" /var/log/commlab/worker.log | awk \'{print $1}\' | sort -u | wc -l)" = 2 ] && '
       '[ "$(grep -c " $T-" /var/log/commlab/worker.log)" = 36 ]')
b.nt('같은 주문의 이벤트가 뒤집히지 않게',
     NOTE + '\n\n작업자 둘(w1, w2)이 큐 `q:events` 에서 주문 이벤트를 꺼내 주문 상태(해시 `state`)를 적습니다. 그런데 `sh /srv/lab/produce.sh o-1 o-2` 로 넣어 보면 '
     '`redis-cli HGETALL state` 의 최종 상태가 shipped 가 아니라 **created 로 남습니다**(처리 기록은 `/var/log/commlab/worker.log`).\n\n'
     '작업자는 **둘 그대로** 두고, 같은 주문의 이벤트는 넣은 순서대로 처리되게 `produce.sh` 와 `worker.sh` 를 고치세요. 작업자를 다시 띄우려면 `sh /srv/lab/restart-workers.sh`.\n\n'
     '채점은 새 주문 12개를 넣고 처리가 끝나면 모두 shipped 인지, 두 작업자가 모두 일했는지, 이벤트 36개가 한 번씩 처리됐는지 봅니다.',
     '작업자마다 자기 큐(`q:events:w1`, `q:events:w2`)를 두고, 보내는 쪽이 주문 번호로 큐를 고르세요(Kafka 의 키 → 파티션). 예: 주문 번호의 `cksum` 값 % 2.',
     "cat > /srv/lab/produce.sh <<'EOF'\n#!/bin/sh\nfor o in \"$@\"; do\n  n=$(( $(echo \"$o\" | cksum | cut -d' ' -f1) % 2 + 1 ))   # 같은 주문은 늘 같은 큐로\n"
     "  for st in created paid shipped; do redis-cli LPUSH q:events:w$n \"$o $st\" >/dev/null; done\ndone\nEOF\n"
     "sed -i 's/BRPOP q:events 0/BRPOP q:events:$W 0/' /srv/lab/worker.sh\nsh /srv/lab/restart-workers.sh\n"
     'sh /srv/lab/produce.sh o-1 o-2 o-3 o-4; sleep 6; redis-cli HGETALL state\n\n'
     '# 한 큐를 여럿이 나눠 꺼내면 처리 시간이 다를 때 순서가 뒤집힌다. 키로 큐(파티션)를 정하면 같은 주문은 한 작업자가 차례로 처리한다. '
     '다른 방법: 이벤트에 순번을 싣고 받는 쪽이 더 오래된 순번은 버리기',
     lab('chmod 755 /srv/lab/*.sh\nsh /srv/lab/restart-workers.sh >/dev/null\n',
         files={f'{L}/worker.sh': WORKER2, f'{L}/produce.sh': PRODUCE2, f'{L}/restart-workers.sh': RESTART2}),
     [chk('주문 12개가 모두 shipped 이고 두 작업자가 나눠 처리했다', ORD)])

# ---- 실습 3: 마지막 id 부터 이어 읽기
SEED3 = r'''for o in o-101 o-102 o-103 o-104 o-105 o-106; do redis-cli XADD ev:orders '*' order $o >/dev/null; done
redis-cli --raw XRANGE ev:orders - + | sed -n 4p > /srv/lab/last_id
cp /srv/lab/last_id /var/tmp/.lab_id0
printf 'o-101\no-102\n' > /srv/lab/seen.txt
'''
# 채점 기준은 처음 저장된 id 뒤의 스트림 전체(채점 명령이 항목을 더 넣었어도 맞게)
CU = ('timeout 5 sh /srv/lab/catchup.sh >/dev/null 2>&1; '
      'redis-cli --raw XREAD COUNT 1000 STREAMS ev:orders "$(cat /var/tmp/.lab_id0)" | tail -n +2 | awk "NR % 3 == 0" > /var/tmp/.lab_exp; '
      '[ "$(wc -l < /var/tmp/.lab_exp)" -ge 4 ] && [ "$(sed -n 3,999p /srv/lab/seen.txt)" = "$(cat /var/tmp/.lab_exp)" ] && '
      '[ "$(sed -n 1,2p /srv/lab/seen.txt | tr "\\n" " ")" = "o-101 o-102 " ]')
CU2 = ('B=$(wc -l < /srv/lab/seen.txt); T=t$(date +%s%N | cut -c10-16); for k in 1 2 3; do redis-cli XADD ev:orders "*" order $T-$k >/dev/null; done; '
       'timeout 5 sh /srv/lab/catchup.sh >/dev/null 2>&1; timeout 5 sh /srv/lab/catchup.sh >/dev/null 2>&1; '
       '[ "$(wc -l < /srv/lab/seen.txt)" = $((B + 3)) ] && [ "$(tail -3 /srv/lab/seen.txt | tr "\\n" " ")" = "$T-1 $T-2 $T-3 " ] && '
       '[ "$(cat /srv/lab/last_id)" = "$(redis-cli --raw XREVRANGE ev:orders + - COUNT 1 | head -1)" ]')
b.nt('끊겼던 알림 서비스가 놓친 주문부터 이어 읽기',
     NOTE + '\n\n주문 이벤트가 Redis Stream `ev:orders` 에 쌓입니다(항목마다 필드 `order` 하나). 알림 서비스는 처리한 주문 번호를 `/srv/lab/seen.txt` 에 한 줄씩 적고, '
     '**마지막으로 처리한 항목 id** 를 `/srv/lab/last_id` 에 둡니다. 서비스가 잠시 꺼진 사이 주문이 더 들어왔습니다.\n\n'
     '`/srv/lab/catchup.sh` 를 만드세요. 실행하면\n- `last_id` 다음 항목부터 지금까지 들어온 것을 모두 읽어 주문 번호를 `seen.txt` 끝에 순서대로 붙이고\n'
     '- `last_id` 를 마지막으로 읽은 항목 id 로 바꾼다. 새 항목이 없으면 아무것도 붙이지 않고 바로 끝난다(기다리지 않는다).\n\n'
     '채점은 `catchup.sh` 를 실행해 놓친 4개가 붙는지, 그다음 새 항목 3개를 넣고 두 번 실행해 3개만 한 번씩 붙는지 봅니다.',
     '`redis-cli --raw XREAD COUNT 1000 STREAMS ev:orders <id>` 의 출력은 스트림 이름 한 줄 뒤에 항목마다 `id`, `order`, `값` 세 줄입니다. 새 항목이 없으면 빈 출력입니다.',
     "cat > /srv/lab/catchup.sh <<'EOF'\n#!/bin/sh\nlast=$(cat /srv/lab/last_id)\nredis-cli --raw XREAD COUNT 1000 STREAMS ev:orders \"$last\" | tail -n +2 > /tmp/new\n"
     '[ -s /tmp/new ] || exit 0\nawk \'NR % 3 == 0\' /tmp/new >> /srv/lab/seen.txt      # 값 줄\nawk \'NR % 3 == 1\' /tmp/new | tail -1 > /srv/lab/last_id   # 마지막 id\nEOF\n'
     'sh /srv/lab/catchup.sh; cat /srv/lab/seen.txt /srv/lab/last_id\n\n'
     '# Pub/Sub 은 꺼져 있던 동안의 메시지를 남기지 않는다. 로그처럼 쌓이는 Stream(Kafka 의 오프셋도 같다)은 "어디까지 읽었나" 만 기억하면 이어 읽을 수 있다. '
     '처리를 끝낸 뒤에 last_id 를 저장해야 놓치지 않는다(대신 중복 가능)',
     lab(SEED3),
     [chk('놓친 주문 4개를 순서대로 붙였다', CU),
      chk('새 항목만 한 번씩 이어 붙이고 마지막 id 를 갱신한다', CU2)])

# ---- 실습 4: 시한이 지난 요청 버리기
QWORKER = r'''#!/bin/sh
# 견적 작업자: 큐 req:quote 가 빌 때까지 요청을 꺼내 처리한다. 사용: sh /srv/lab/quote-worker.sh
# 요청 JSON: {"id": ..., "item": ..., "expires_at": 밀리초 epoch}. 처리(0.4초)하고 reply:<id> 목록에 답을 넣는다.
while :; do
  req=$(redis-cli --raw RPOP req:quote)
  [ -n "$req" ] || break
  id=$(echo "$req" | jq -r .id)
  sleep 0.4
  redis-cli LPUSH "reply:$id" "{\"id\": \"$id\", \"price\": 1000}" >/dev/null
  echo "done $id" >> /var/log/commlab/quote.log
done
'''
EXP = ('T=t$(date +%s%N | cut -c10-16); N=$(($(date +%s%3N))); : > /var/log/commlab/quote.log; : > /var/log/commlab/expired.log; '
       'for k in 1 2 3 4 5 6; do case $k in 2|3|5) e=$((N - 3000)) ;; *) e=$((N + 60000)) ;; esac; '
       'redis-cli LPUSH req:quote "{\\"id\\": \\"$T-$k\\", \\"item\\": \\"lamp\\", \\"expires_at\\": $e}" >/dev/null; done; '
       'timeout 8 sh /srv/lab/quote-worker.sh >/dev/null 2>&1; '
       '[ "$(grep -o "$T-[0-9]" /var/log/commlab/quote.log | tr "\\n" " ")" = "$T-1 $T-4 $T-6 " ] && '
       '[ "$(grep -o "$T-[0-9]" /var/log/commlab/expired.log | tr "\\n" " ")" = "$T-2 $T-3 $T-5 " ] && '
       'for k in 1 4 6; do [ "$(redis-cli LLEN reply:$T-$k)" = 1 ] || exit 1; done; '
       'for k in 2 3 5; do [ "$(redis-cli EXISTS reply:$T-$k)" = 0 ] || exit 1; done')
b.nt('보낸 쪽이 이미 포기한 요청은 처리하지 않기',
     NOTE + '\n\n`/srv/lab/quote-worker.sh` 는 큐 `req:quote` 가 빌 때까지 견적 요청을 꺼내 0.4초씩 처리하고 `reply:<id>` 에 답합니다. '
     '요청에는 보내는 쪽이 기다리는 시한 `expires_at`(밀리초 epoch)이 들어 있는데, 지금은 이를 보지 않아 **이미 포기한 요청까지** 처리합니다.\n\n'
     '작업자를 고치세요.\n- 꺼낸 시점에 `expires_at` 이 지났으면 처리하지 않고(답도 넣지 않고) `/var/log/commlab/expired.log` 에 `expired <id>` 를 한 줄 남긴다.\n'
     '- 시한이 남은 요청은 지금처럼 처리하고 `quote.log` 에 `done <id>` 를 남긴다.\n\n'
     '채점은 요청 6개(그중 3개는 이미 시한이 지남)를 넣고 작업자를 한 번 실행해 두 기록과 답을 봅니다.',
     '지금 시각을 밀리초로 얻으려면 `date +%s%3N` 입니다. `jq -r .expires_at` 으로 꺼내 셸 산술로 비교하세요.',
     "sed -i 's|^  sleep 0.4|  exp=$(echo \"$req\" \\| jq -r .expires_at)\\n  if [ \"$exp\" -le \"$(date +%s%3N)\" ]; then echo \"expired $id\" >> /var/log/commlab/expired.log; continue; fi\\n  sleep 0.4|' /srv/lab/quote-worker.sh\n"
     'cat /srv/lab/quote-worker.sh\n\n'
     '# 꺼낼 때 시한을 본다. 넣을 때만 보면 큐에서 기다리는 동안 지난 것을 못 거른다. 서로 다른 서버의 시계를 비교하므로 시계 차이(NTP)만큼 여유를 두기도 한다',
     lab(files={f'{L}/quote-worker.sh': QWORKER}),
     [chk('시한이 지난 3개는 버리고 남은 3개만 처리했다', EXP)])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    6: '''# 주문 번호로 큐 1과 2 가운데 하나를 고른다. 같은 주문은 늘 같은 큐로 간다
```edit /srv/lab/produce.sh
 for o in "$@"; do
+  n=$(( $(echo "$o" | cksum | cut -d ' ' -f 1) % 2 + 1 ))
   for st in created paid shipped; do
-    redis-cli LPUSH q:events "$o $st" >/dev/null
+    redis-cli LPUSH q:events:w$n "$o $st" >/dev/null
   done
```

# 작업자는 자기 이름(w1, w2)이 붙은 큐에서만 꺼낸다
```edit /srv/lab/worker.sh
 while :; do
-  ev=$(redis-cli --raw BRPOP q:events 0 | tail -1)
+  ev=$(redis-cli --raw BRPOP q:events:$W 0 | tail -1)
   set -- $ev; o=$1; st=$2
```

sh /srv/lab/restart-workers.sh
sh /srv/lab/produce.sh o-1 o-2 o-3 o-4
sleep 6; redis-cli HGETALL state

# 한 큐를 여럿이 나눠 꺼내면 처리 시간이 다를 때 순서가 뒤집힌다. 키로 큐(파티션)를 정하면 같은 주문은 한 작업자가 차례로 처리한다. 다른 방법: 이벤트에 순번을 싣고 받는 쪽이 더 오래된 순번은 버리기''',
    8: '''# 꺼낸 바로 뒤에 시한을 지금 시각(밀리초)과 견준다. 지났으면 기록만 남기고 다음 요청으로 간다
```edit /srv/lab/quote-worker.sh
   id=$(echo "$req" | jq -r .id)
+  exp=$(echo "$req" | jq -r .expires_at)
+  if [ "$exp" -le "$(date +%s%3N)" ]; then
+    echo "expired $id" >> /var/log/commlab/expired.log
+    continue
+  fi
   sleep 0.4
```

redis-cli LPUSH req:quote "{\\"id\\": \\"old\\", \\"expires_at\\": 1000}"                       # 시한이 지난 요청
redis-cli LPUSH req:quote "{\\"id\\": \\"new\\", \\"expires_at\\": $(date +%s%3N -d "+60 sec")}"   # 시한이 남은 요청
sh /srv/lab/quote-worker.sh
cat /var/log/commlab/expired.log

# 꺼낼 때 시한을 본다. 넣을 때만 보면 큐에서 기다리는 동안 지난 것을 못 거른다. 서로 다른 서버의 시계를 비교하므로 시계 차이(NTP)만큼 여유를 두기도 한다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    5: dict(file='/srv/lab/place_order.py', runs=['python3 /srv/lab/place_order.py o-1 100', 'CRASH=1 python3 /srv/lab/place_order.py o-2 250', 'python3 /srv/lab/relay.py', 'python3 /srv/lab/relay.py', 'redis-cli LRANGE events:order 0 -1'], also=[('/srv/lab/relay.py', "\nimport sqlite3, subprocess\n# 아직 보내지 않은 outbox 행을 순서대로 Redis 로 보낸다\ndb = sqlite3.connect('/srv/lab/shop.db')\nrows = db.execute('SELECT seq, payload FROM outbox WHERE sent = 0 ORDER BY seq').fetchall()\nfor seq, payload in rows:\n    subprocess.run(['redis-cli', 'LPUSH', 'events:order', payload], stdout=subprocess.DEVNULL, check=True)\n    #[ 보낸 행의 sent 를 1 로 바꾸고 commit 한다 (UPDATE outbox ... WHERE seq = ?)\n    #> 표시해 두어야 다시 실행했을 때 같은 이벤트를 또 보내지 않는다\n    db.execute('UPDATE outbox SET sent = 1 WHERE seq = ?', (seq,))\n    db.commit()\n    #]\n")], desc=[('`/srv/lab/relay.py` 를 새로 만든다: ', '`/srv/lab/relay.py` 를 완성한다: ')], code=r'''
import os, sqlite3, subprocess, sys, json
# 사용: python3 /srv/lab/place_order.py <주문번호> <금액>
oid, amount = sys.argv[1], int(sys.argv[2])
event = json.dumps({'order_id': oid, 'amount': amount})
db = sqlite3.connect('/srv/lab/shop.db')
db.execute('INSERT INTO orders(id, amount) VALUES (?, ?)', (oid, amount))
#[ 같은 트랜잭션에서 outbox 테이블의 payload 에 event 를 넣는다 (위 줄과 같은 모양의 INSERT)
#> commit 하기 전에 넣으면 주문과 이벤트가 함께 저장되거나 함께 없다
db.execute('INSERT INTO outbox(payload) VALUES (?)', (event,))
#]
db.commit()
if os.environ.get('CRASH') == '1':      # 커밋 직후 프로세스가 죽는 상황 흉내
    os._exit(1)
#[ Redis 에는 relay.py 가 보낸다. 아래 줄을 지운다
#> 보내는 일은 relay.py 한 곳에서만 한다. 남겨 두면 같은 이벤트가 두 번 간다
#| subprocess.run(['redis-cli', 'LPUSH', 'events:order', event], stdout=subprocess.DEVNULL, check=True)
#]
'''),
    7: dict(file='/srv/lab/catchup.sh', runs=['sh /srv/lab/catchup.sh', 'cat /srv/lab/seen.txt /srv/lab/last_id'], desc=[('`/srv/lab/catchup.sh` 를 만드세요.', '`/srv/lab/catchup.sh` 를 완성하세요.')], code=r'''
#!/bin/sh
last=$(cat /srv/lab/last_id)
#[ 스트림 ev:orders 에서 last 다음 항목부터 읽어 /tmp/raw 에 담는다 (redis-cli --raw XREAD COUNT 1000 STREAMS 스트림 id)
#> XREAD 는 준 id 의 바로 다음 항목부터 돌려준다. BLOCK 을 쓰지 않으니 새것이 없으면 바로 끝난다
#| : > /tmp/raw
redis-cli --raw XREAD COUNT 1000 STREAMS ev:orders "$last" > /tmp/raw
#]
# 첫 줄은 스트림 이름이고, 그 뒤로 항목마다 세 줄(id, 필드 이름, 주문 번호)이 온다
tail -n +2 /tmp/raw > /tmp/new
[ -s /tmp/new ] || exit 0
awk 'NR % 3 == 0' /tmp/new >> /srv/lab/seen.txt      # 셋째 줄마다 주문 번호
#[ 마지막 항목의 id 를 last_id 에 적는다 (id 줄은 awk 'NR % 3 == 1' 로 고른다)
#> 처리를 끝낸 뒤에 적어야, 중간에 죽어도 놓치지 않는다
awk 'NR % 3 == 1' /tmp/new | tail -n 1 > /srv/lab/last_id
#]
'''),
})

if __name__ == '__main__':
    preview(b)
