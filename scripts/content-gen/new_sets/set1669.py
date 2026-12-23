import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from comm_lab import L, LOGD, put, setup
import base64
# 세트 1669: 서비스 간 통신 단원 183(메시지 기반 통신) 네 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-21 Jiho "보강작업 하자 진행 해줘"(단원당 2세트 → 4세트).
# 1654(reply_to·상관 ID·패턴 구독·Pub/Sub 대 작업 큐), 1660(아웃박스·키별 순서·이어 읽기·시한), 1668(사가·스키마 버전·사본·추적 ID)과 겹치지 않게,
#   그리고 단원 149 의 소비자 그룹·DLQ·지연 작업·길이 제한을 피해서, 여러 상대와 메시지를 주고받는 모양을 다룬다:
#   스캐터-개더(여럿에게 묻고 마감까지 온 답만 모으기), 배압(큐가 차면 보내는 쪽이 기다리기), 이벤트 재생(스트림 id 의 시각으로 특정 시점 상태 다시 만들기),
#   구독자마다 큐를 두는 팬아웃(꺼져 있던 구독자도 놓치지 않기).
# 샌드박스 linux-comm(기본 이미지의 redis-server 6.0). 상대 서비스는 setup 이 띄우는 셸 스크립트다(1654 와 같은 방식).
# 실제로 확인한 것(redis 6.0): XRANGE 의 끝을 "밀리초" 만 주면 그 밀리초의 모든 순번까지 포함한다. BLPOP 시간 제한은 소수(0.5)도 된다.

DOCS = [{"title": "Enterprise Integration Patterns: Scatter-Gather", "url": "https://www.enterpriseintegrationpatterns.com/patterns/messaging/BroadcastAggregate.html"},
        {"title": "Redis 문서: XRANGE", "url": "https://redis.io/docs/latest/commands/xrange/"},
        {"title": "Martin Fowler: Event Sourcing", "url": "https://martinfowler.com/eaaDev/EventSourcing.html"}]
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


def bg(name, script, arg=''):
    """배경 서비스 하나: 스크립트를 /var/tmp/.lab_bg_이름.sh 로 두고 띄운다"""
    return (put(f'/var/tmp/.lab_bg_{name}.sh', script) + '\n'
            f"nohup sh /var/tmp/.lab_bg_{name}.sh {arg} >/dev/null 2>&1 &\necho $! > /run/commlab/bg-{name}.pid\n")


def lab(after='', files=None):
    return setup('', body='', files=files, after=REDIS + after)


def pycheck(code):
    return f'python3 -c "$(echo {base64.b64encode(code.encode()).decode()} | base64 -d)"'


b = SetBuilder(1669, '메시지 기반 통신 4: 스캐터-개더, 배압, 이벤트 재생, 구독자마다 큐',
               '한 번에 여러 상대와 메시지를 주고받을 때의 모양을 다룹니다. 여러 공급사에 견적을 묻고 마감까지 온 답만 모으기(스캐터-개더), '
               '받는 쪽이 밀리면 보내는 쪽이 속도를 늦추기(배압), 쌓인 이벤트를 처음부터 다시 읽어 지금 또는 지난 시점의 상태를 만들기(이벤트 재생), '
               '구독자마다 자기 큐를 두어 잠깐 꺼져 있던 구독자도 이벤트를 놓치지 않게 하기(팬아웃)입니다.',
               'linux-comm', '서비스 간 통신', 183, 37, '📡', DOCS, 1669)
b.use_case = '느린 상대 하나 때문에 견적 화면이 멈추거나, 몰린 작업에 큐가 끝없이 불어나거나, 재시작한 구독 서비스가 그사이 이벤트를 잃는 일을 막을 수 있어요.'

b.choice('여러 곳에 묻고 답을 모을 때',
         '항공권 검색 서비스가 항공사 다섯 곳에 같은 요청을 보내고 답을 모아 보여 줍니다. 대개 0.5초 안에 답하지만 가끔 한 곳이 10초씩 늦습니다. 알맞은 설계는?',
         '사용자는 다섯 곳의 답을 모두 받을 때까지 기다려 줄까요?',
         ['마감 시간을 정해 그때까지 온 답만으로 결과를 만든다', '다섯 곳의 답이 모두 올 때까지 기다렸다가 한 번에 보여 준다', '가장 빨리 온 답 하나만 보여 주고 나머지는 모두 버린다', '늦는 항공사에는 답이 올 때까지 같은 요청을 계속 보낸다'], 0,
         '스캐터-개더는 여럿에게 보내고(scatter) 답을 모으되(gather), 마감이나 "충분한 답 수" 같은 끝 조건을 둡니다. 그래야 가장 느린 상대가 전체 응답 시간을 정하지 않습니다. '
         '첫 답만 쓰면 더 좋은 답을 놓치고, 늦는 상대에 요청을 더 보내면 부하만 늘어납니다. 늦게 온 답은 버리거나 다음 검색의 캐시로 씁니다.')
b.choice('큐가 계속 불어날 때',
         '주문 이벤트를 받는 작업자가 1초에 100개를 처리하는데, 할인 행사로 1초에 300개씩 들어와 큐가 몇 시간째 불어나고 있습니다. 메모리도 곧 바닥납니다. 배압(backpressure)을 거는 대처로 맞는 것은?',
         '받는 쪽이 감당하지 못하는 속도를 누가 알고 누가 늦춰야 할지 생각해 보세요.',
         ['큐가 상한을 넘으면 보내는 쪽이 기다리거나 거절을 받는다', '큐 길이 제한을 없애고 디스크를 늘려 계속 쌓이게 둔다', '오래된 메시지부터 말없이 지워서 큐 길이를 늘 일정하게 맞춰 둔다', '작업자가 처리 속도를 그대로 두고 메시지를 두 번씩 꺼낸다'], 0,
         '배압은 받는 쪽의 한계를 보내는 쪽에 알려 속도를 맞추게 하는 것입니다. 큐 길이 상한을 두고, 넘으면 보내는 쪽이 기다리거나(블록) 429·거절을 받아 늦춥니다. 작업자를 늘리는 것과 함께 씁니다. '
         '끝없이 쌓으면 지연이 몇 시간이 되고 결국 무너지며, 말없이 지우면 데이터를 잃습니다.')
b.choice('이벤트를 다시 재생할 때 조심할 것',
         '주문 이벤트를 처음부터 다시 읽어(재생) 새 통계 서비스의 읽기 모델을 만들려 합니다. 이 소비자는 원래 "주문 완료" 이벤트를 받으면 통계도 쌓고 고객에게 감사 메일도 보냅니다. 재생할 때 맞는 것은?',
         '재생은 지난 일을 "다시 계산" 하는 것이지, 지난 일을 "다시 일으키는" 것이 아닙니다.',
         ['통계만 다시 계산하고 메일 같은 바깥 일은 다시 하지 않는다', '원래 동작을 그대로 되풀이해 메일도 한 번 더 보내 두어야 결과가 맞다', '재생 중에는 새 이벤트가 오지 않게 주문 서비스를 멈춰 둔다', '재생은 위험하니 지난 이벤트는 버리고 지금부터만 쌓는다'], 0,
         '재생은 상태(읽기 모델)를 다시 만드는 데만 써야 합니다. 메일·결제처럼 바깥에 영향을 주는 일은 재생 모드에서 끄거나, 처리 기록으로 걸러 다시 하지 않습니다. '
         '새 이벤트는 재생이 끝난 위치부터 이어 받으면 되므로 서비스를 멈출 필요가 없습니다.')
b.fill('지난 시점까지만 다시 읽기',
       'Redis Stream 의 항목 id 앞부분은 들어온 시각(밀리초)입니다. 2026-01-01 00:59:59.999(UTC, 1767229199999)까지 들어온 이벤트를 처음부터 모두 읽으세요. 빈칸을 채우세요.',
       '시작은 "가장 처음", 끝은 그 시각의 밀리초 값입니다.',
       'redis-cli XRANGE ev:account {0} {1}',
       ['-', '1767229199999', '+', '$', '>', '*'], [0, 1],
       '`XRANGE 키 - 끝` 의 `-` 는 가장 작은 id, 끝에 밀리초만 주면 그 밀리초의 모든 순번까지 포함합니다. `+` 는 가장 큰 id(끝까지)입니다. '
       '`$` 는 XREAD 에서 "지금 이후", `>` 는 소비자 그룹의 "아직 아무도 안 받은 것", `*` 는 XADD 에서 id 를 자동으로 만들 때 씁니다.')

# ---- 실습 1: 스캐터-개더
SUPPLIER = r'''#!/bin/sh
# 견적 공급사(실습용). 사용: sh 이 파일 <이름> <지연 초> <최저가> <최고가>
# 채널 quote.req 를 구독하다 {"id", "item", "reply_to"} 를 받으면, 지연 뒤 reply_to 목록에 {"id", "supplier", "price"} 를 넣는다.
N=$1; D=$2; LO=$3; HI=$4
redis-cli --raw SUBSCRIBE quote.req | while read -r line; do
  case "$line" in
    "{"*)
      id=$(echo "$line" | jq -r .id); it=$(echo "$line" | jq -r .item); rt=$(echo "$line" | jq -r .reply_to)
      p=$(( (LO + $(od -An -N2 -tu2 /dev/urandom) % (HI - LO)) / 100 * 100 ))
      echo "recv $N item=$it" >> /var/log/commlab/quotes.log
      ( sleep $D; redis-cli LPUSH "$rt" "{\"id\": \"$id\", \"supplier\": \"$N\", \"price\": $p}" >/dev/null
        echo "reply $N item=$it price=$p" >> /var/log/commlab/quotes.log ) &
      ;;
  esac
done
'''
SG_SET = (bg('alpha', SUPPLIER, 'alpha 0.2 30000 50000') + bg('beta', SUPPLIER, 'beta 0.6 10000 29000') + bg('gamma', SUPPLIER, 'gamma 3 5000 9000') +
          'i=0; until [ "$(redis-cli PUBSUB NUMSUB quote.req | tail -1)" = 3 ]; do i=$((i+1)); [ $i -lt 50 ] || exit 1; sleep 0.1; done\n')
SG = ('T=it$(date +%s%N | cut -c9-16); S=$(date +%s%N); timeout 6 sh /srv/lab/best.sh $T > /var/tmp/.sg_out 2>/dev/null; E=$(date +%s%N); sleep 0.2; '
      'P=$(grep "^reply beta item=$T " /var/log/commlab/quotes.log | sed "s/.*price=//"); MS=$(( (E - S) / 1000000 )); '
      '[ -n "$P" ] && [ "$(cat /var/tmp/.sg_out)" = "beta $P" ] && [ $MS -lt 2100 ] && [ $MS -gt 1300 ] && '
      '[ "$(grep -c "^recv .* item=$T$" /var/log/commlab/quotes.log)" = 3 ]')
b.nt('세 공급사에 묻고 1.5초까지 온 답 중 가장 싼 것 고르기',
     NOTE + '\n\n공급사 셋(alpha, beta, gamma)이 Redis 채널 `quote.req` 를 구독하고 있습니다. 이 채널에 `{"id": "요청 ID", "item": "상품", "reply_to": "답 받을 목록"}` 을 PUBLISH 하면, '
     '공급사마다 `reply_to` 목록에 `{"id", "supplier", "price"}` 를 넣어 답합니다. 답하는 데 걸리는 시간은 공급사마다 다르고, 기록은 `/var/log/commlab/quotes.log` 에 남습니다.\n\n'
     '`/srv/lab/best.sh <상품>` 을 만드세요.\n- 견적 요청을 **한 번** 보내고, 보낸 때부터 **1.5초까지** 온 답만 모은다(그 뒤에 오는 답은 기다리지 않는다).\n'
     '- 모은 답 가운데 가장 싼 것을 `공급사 가격` 한 줄로 찍는다. 예) `beta 21300`\n\n'
     '채점은 새 상품 이름으로 실행해 걸린 시간(1.3~2.1초), 찍은 줄, 공급사들이 요청을 한 번씩 받았는지 봅니다.',
     '답 받을 목록을 요청마다 새로 정하고, `BLPOP 목록 남은초`(소수 가능)로 하나씩 받으세요. 남은 시간은 시작 시각(`date +%s%N`)에서 계산하고, 0 이하가 되면 그만 받습니다.',
     "cat > /srv/lab/best.sh <<'EOF'\n#!/bin/sh\nID=$(cat /proc/sys/kernel/random/uuid); RT=reply:quote:$ID; S=$(date +%s%N)\n"
     'redis-cli PUBLISH quote.req "{\\"id\\": \\"$ID\\", \\"item\\": \\"$1\\", \\"reply_to\\": \\"$RT\\"}" >/dev/null\n: > /tmp/quotes.$$\n'
     'while :; do\n  left=$(( 1500 - ($(date +%s%N) - S) / 1000000 ))      # 마감까지 남은 ms\n  [ $left -gt 0 ] || break\n'
     '  r=$(redis-cli --raw BLPOP $RT $(awk "BEGIN{print $left/1000}") | tail -1)\n  [ -n "$r" ] && echo "$r" >> /tmp/quotes.$$\ndone\n'
     "jq -rs 'min_by(.price) | \"\\(.supplier) \\(.price)\"' /tmp/quotes.$$\nEOF\n"
     'sh /srv/lab/best.sh lamp; cat /var/log/commlab/quotes.log\n\n'
     '# 가장 느린 상대가 전체 응답 시간을 정하지 않게 마감을 둔다. gamma 가 가장 싸지만 3초 걸려 빠진다. '
     '마감 대신 "답 N개면 끝" 을 함께 쓰기도 하고, 늦게 온 답은 버리거나 다음 요청의 캐시로 쓴다',
     lab(SG_SET),
     [chk('1.5초까지 온 답 중 가장 싼 것을 골랐다', SG)])

# ---- 실습 2: 배압
CONSUMER = r'''#!/bin/sh
# 작업자(실습용): q:jobs 에서 작업을 하나씩 꺼내 처리한다(1초에 30~40개).
while :; do
  j=$(redis-cli --raw BRPOP q:jobs 0 | tail -1)
  sleep 0.02
  echo "done $j" >> /var/log/commlab/done.log
done
'''
PRODUCE = '''#!/bin/sh
# 작업 넣기. 사용: sh /srv/lab/produce.sh <이름 앞부분> <개수>
# "앞부분-1" 부터 "앞부분-개수" 까지 큐 q:jobs 에 넣는다.
i=1
while [ $i -le $2 ]; do
  redis-cli LPUSH q:jobs "$1-$i" >/dev/null
  i=$((i + 1))
done
'''
BP = ('T=j$(date +%s%N | cut -c9-16); rm -f /var/tmp/.bp_stop; : > /var/tmp/.bp_len; '
      '( while [ ! -e /var/tmp/.bp_stop ]; do redis-cli LLEN q:jobs >> /var/tmp/.bp_len; sleep 0.03; done ) & '
      'timeout 10 sh /srv/lab/produce.sh $T 120 >/dev/null 2>&1; RC=$?; touch /var/tmp/.bp_stop; wait; '
      'i=0; until [ "$(redis-cli LLEN q:jobs)" = 0 ] || [ $i -ge 40 ]; do sleep 0.1; i=$((i+1)); done; sleep 0.2; '
      '[ $RC = 0 ] && [ "$(sort -n /var/tmp/.bp_len | tail -1)" -le 30 ] && [ "$(sort -n /var/tmp/.bp_len | tail -1)" -ge 20 ] && '
      '[ "$(grep "^done $T-" /var/log/commlab/done.log | sort -u | wc -l)" = 120 ] && [ "$(grep -c "^done $T-" /var/log/commlab/done.log)" = 120 ]')
b.nt('큐가 차면 보내는 쪽이 기다리게(배압)',
     NOTE + '\n\n작업자 하나가 큐 `q:jobs` 에서 작업을 꺼내 처리합니다(1초에 30~40개, 기록 `/var/log/commlab/done.log`). '
     '`/srv/lab/produce.sh <이름 앞부분> <개수>` 는 작업을 있는 대로 빨리 넣어서, `sh /srv/lab/produce.sh t 120` 을 하면 큐가 100개 가까이 불어납니다.\n\n'
     '`produce.sh` 에 배압을 넣으세요.\n- 큐 길이가 **30 이상**이면 넣지 말고 잠깐(0.05초 정도) 기다렸다가 다시 본다. 큐 길이는 **30 을 넘지 않아야** 한다.\n'
     '- 작업을 버리지 않는다. 넣으라고 한 작업은 모두 한 번씩 들어가 처리되어야 한다.\n\n'
     '채점은 작업 120개를 넣는 동안 큐 길이를 0.03초마다 재서 가장 길 때가 20~30 인지 보고, 끝난 뒤 120개가 한 번씩 처리됐는지 봅니다.',
     '넣기 전에 `redis-cli LLEN q:jobs` 로 길이를 보고, 30 이상이면 `sleep 0.05` 하고 다시 보는 반복을 넣으세요.',
     "cat > /srv/lab/produce.sh <<'EOF'\n#!/bin/sh\ni=1\nwhile [ $i -le $2 ]; do\n"
     '  while [ "$(redis-cli LLEN q:jobs)" -ge 30 ]; do sleep 0.05; done      # 받는 쪽이 따라올 때까지 기다린다\n'
     '  redis-cli LPUSH q:jobs "$1-$i" >/dev/null\n  i=$((i + 1))\ndone\nEOF\n'
     'sh /srv/lab/produce.sh t 120 & while sleep 0.2; do redis-cli LLEN q:jobs; done | head -15; wait\n\n'
     '# 큐는 순간적인 몰림을 받아 주는 완충이지 무한 저장소가 아니다. 상한을 두고 넘치면 보내는 쪽을 늦추거나(블록) 거절해(429) 위로 알린다. '
     '작업자 수를 늘리는 것은 그다음 일이다. 여러 생산자라면 LLEN 확인과 넣기 사이에 끼어들 수 있으니 Lua 로 묶는다',
     lab(bg('consumer', CONSUMER), files={f'{L}/produce.sh': PRODUCE}),
     [chk('큐 길이가 30 을 넘지 않고 120개가 모두 한 번씩 처리됐다', BP)])

# ---- 실습 3: 이벤트 재생
SEED3 = r'''python3 - <<'PY'
import random, subprocess
t = 1767225600000 + random.randint(0, 3600) * 1000
cmds = []
for k in range(300):
    t += random.randint(1, 40) * 1000 + random.randint(0, 999)
    a = random.choice(['a1', 'a2', 'a3', 'a4', 'a5'])
    typ = 'deposit' if random.random() < 0.6 else 'withdraw'
    cmds.append('XADD ev:account %d-0 acct %s type %s amount %d' % (t, a, typ, random.randint(1, 50) * 100))
subprocess.run(['redis-cli'], input='\n'.join(cmds) + '\n', text=True, stdout=subprocess.DEVNULL, check=True)
PY
redis-cli HSET balance a1 999999 a3 -5 >/dev/null
'''
RP_PY = r'''import random, subprocess, sys
def r(*a): return subprocess.run(['redis-cli', '--raw'] + list(a), capture_output=True, text=True).stdout
def bal(lines):
    out = {}
    for k in range(0, len(lines) - 6, 7):
        f = dict(zip(lines[k + 1:k + 7:2], lines[k + 2:k + 7:2]))
        n = int(f['amount']) * (1 if f['type'] == 'deposit' else -1)
        out[f['acct']] = out.get(f['acct'], 0) + n
    return out
allv = bal(r('XRANGE', 'ev:account', '-', '+').split('\n'))
h = r('HGETALL', 'balance').split('\n')
got = dict(zip(h[0::2], h[1:-1:2]))
if {k: str(v) for k, v in allv.items()} != got: sys.exit(1)
ids = [l for l in r('XRANGE', 'ev:account', '-', '+').split('\n') if '-' in l and l[0].isdigit()]
for _ in range(2):
    ms = ids[random.randint(20, len(ids) - 20)].split('-')[0]
    exp = bal(r('XRANGE', 'ev:account', '-', ms).split('\n'))
    want = ''.join('%s %d\n' % (k, exp[k]) for k in sorted(exp))
    o = subprocess.run(['timeout', '5', 'sh', '/srv/lab/asof.sh', ms], capture_output=True, text=True).stdout
    if o.strip() != want.strip(): sys.exit(1)
'''
RP = ('redis-cli HSET balance a1 123 a2 -999 >/dev/null; redis-cli HDEL balance a4 >/dev/null; '
      'redis-cli XADD ev:account "*" acct a2 type deposit amount 700 >/dev/null; redis-cli XADD ev:account "*" acct a4 type withdraw amount 300 >/dev/null; '
      'timeout 8 sh /srv/lab/rebuild.sh >/dev/null 2>&1; ' + pycheck(RP_PY))
b.nt('쌓인 이벤트를 다시 읽어 잔액 만들기(지금과 지난 시점)',
     NOTE + '\n\n스트림 `ev:account` 에 계좌 이벤트(필드 `acct`, `type`(deposit 또는 withdraw), `amount`)가 처음부터 모두 쌓여 있습니다. '
     '항목 id 의 앞부분은 이벤트가 들어온 시각(밀리초)입니다. 잔액 읽기 모델인 해시 `balance`(필드 계좌, 값 잔액)는 버그로 값이 틀어졌습니다.\n\n'
     '스크립트 두 개를 만드세요.\n'
     '1. `/srv/lab/rebuild.sh`: 스트림을 처음부터 끝까지 다시 읽어 `balance` 를 새로 만든다(입금은 더하고 출금은 뺀다). 틀어진 값·없어진 필드가 남지 않아야 하고, 여러 번 실행해도 결과가 같아야 한다.\n'
     '2. `/srv/lab/asof.sh <밀리초>`: 그 시각까지(그 밀리초 포함) 들어온 이벤트만으로 계산한 잔액을 `계좌 잔액` 으로 계좌 이름 순으로 찍는다. 그때까지 이벤트가 없던 계좌는 찍지 않는다.\n\n'
     '채점은 `balance` 를 다시 망가뜨리고 이벤트를 두 개 더 넣은 뒤 `rebuild.sh` 를 실행해 보고, 스트림 중간의 두 시각으로 `asof.sh` 를 실행해 봅니다.',
     '`redis-cli --raw XRANGE ev:account - <끝>` 의 출력은 항목마다 id, `acct`, 계좌, `type`, 종류, `amount`, 금액의 7줄입니다. awk 로 계좌별로 더하세요. '
     '`balance` 는 임시 키에 다 만든 뒤 `RENAME` 으로 바꾸면 읽는 쪽이 반쯤 만든 값을 보지 않습니다.',
     "cat > /srv/lab/asof.sh <<'EOF'\n#!/bin/sh\n# 사용: sh asof.sh <밀리초>   (없으면 끝까지)\n"
     "redis-cli --raw XRANGE ev:account - \"${1:-+}\" |\n"
     "  awk 'NR % 7 == 3 {a = $0} NR % 7 == 5 {t = $0} NR % 7 == 0 {s[a] += (t == \"deposit\" ? $0 : -$0)} END {for (k in s) print k, s[k]}' | sort\nEOF\n"
     "cat > /srv/lab/rebuild.sh <<'EOF'\n#!/bin/sh\nredis-cli DEL balance:new >/dev/null\n"
     'sh /srv/lab/asof.sh | while read -r a n; do redis-cli HSET balance:new $a $n >/dev/null; done\n'
     'redis-cli RENAME balance:new balance >/dev/null      # 다 만든 뒤 한 번에 바꾼다\nEOF\n'
     'sh /srv/lab/rebuild.sh; redis-cli HGETALL balance\nsh /srv/lab/asof.sh $(redis-cli --raw XRANGE ev:account - + COUNT 50 | sed -n 344p | cut -d- -f1)\n\n'
     '# 이벤트를 지우지 않고 쌓아 두면 읽기 모델은 언제든 다시 만들 수 있고, 지난 시점의 상태도 계산할 수 있다(이벤트 소싱). '
     '이벤트가 많아지면 일정 시점의 상태를 스냅숏으로 저장해 그 뒤부터만 재생한다',
     lab(SEED3),
     [chk('다시 만든 잔액과 지난 시점의 잔액이 맞다', RP)])

# ---- 실습 4: 구독자마다 큐
SUB = '''#!/bin/sh
# 주문 이벤트 구독자. 사용: sh /srv/lab/sub.sh <구독자 이름>
# 이벤트를 하나 받으면 /var/log/commlab/sub.log 에 "구독자 이벤트" 를 한 줄 남긴다.
N=$1
redis-cli --raw SUBSCRIBE orders | while read -r line; do
  case "$line" in
    ev-*) echo "$N $line" >> /var/log/commlab/sub.log ;;
  esac
done
'''
PUBLISH = '''#!/bin/sh
# 주문 이벤트 보내기. 사용: sh /srv/lab/publish.sh <이벤트>   (이벤트 이름은 ev- 로 시작)
redis-cli PUBLISH orders "$1" >/dev/null
'''
RESTART4 = r'''#!/bin/sh
# 집합 subs:orders 에 있는 구독자를 모두 /srv/lab/sub.sh 로 다시 띄운다(구독자 이름이 첫 인자로 넘어간다)
for n in $(redis-cli SMEMBERS subs:orders); do
  f=/run/commlab/bg-sub-$n.pid
  if [ -f $f ]; then p=$(cat $f); kill -0 "$p" 2>/dev/null && grep -q .lab_bg_ /proc/$p/cmdline 2>/dev/null && kill -9 -$p; fi      # 프로세스 묶음째(BRPOP 하던 손자까지) 끈다
  cp /srv/lab/sub.sh /var/tmp/.lab_bg_sub_$n.sh
  setsid nohup sh /var/tmp/.lab_bg_sub_$n.sh $n >/dev/null 2>&1 &
  echo $! > $f
done
sleep 0.5; echo "subscribers restarted"
'''
FO = ('T=v$(date +%s%N | cut -c9-16); f=/run/commlab/bg-sub-points.pid; p=$(cat $f); kill -0 "$p" 2>/dev/null && kill -9 -$p; sleep 0.3; '
      'for k in 1 2 3 4 5; do timeout 3 sh /srv/lab/publish.sh ev-$T-$k >/dev/null 2>&1; done; sleep 0.3; '
      'timeout 5 sh /srv/lab/restart-subs.sh >/dev/null 2>&1; '
      'i=0; until [ "$(grep -c " ev-$T-" /var/log/commlab/sub.log)" -ge 15 ] || [ $i -ge 30 ]; do sleep 0.1; i=$((i+1)); done; sleep 0.3; '
      'for n in mail points stats; do [ "$(grep "^$n ev-$T-" /var/log/commlab/sub.log | sort -u | wc -l)" = 5 ] || exit 1; done; '
      '[ "$(grep -c " ev-$T-" /var/log/commlab/sub.log)" = 15 ]')
FO2 = ('T=w$(date +%s%N | cut -c9-16); redis-cli SADD subs:orders audit$T >/dev/null; timeout 3 sh /srv/lab/publish.sh ev-$T-1 >/dev/null 2>&1; '
       'R=$(redis-cli --raw LRANGE q:orders:audit$T 0 -1); redis-cli SREM subs:orders audit$T >/dev/null; redis-cli DEL q:orders:audit$T >/dev/null; '
       '[ "$R" = "ev-$T-1" ]')
b.nt('잠깐 꺼져 있던 구독자도 이벤트를 놓치지 않게(구독자마다 큐)',
     NOTE + '\n\n주문 이벤트를 구독자 셋(mail, points, stats)이 **모두** 받아야 합니다. 구독자 이름은 집합 `subs:orders` 에 있습니다. '
     '지금은 `/srv/lab/publish.sh <이벤트>` 가 Pub/Sub 채널 `orders` 로 보내고 `/srv/lab/sub.sh <이름>` 이 구독해서, **재시작 중이던 구독자는 그사이 이벤트를 잃습니다**(기록 `/var/log/commlab/sub.log`).\n\n'
     '두 스크립트를 고친 뒤 `sh /srv/lab/restart-subs.sh` 로 구독자를 다시 띄우세요.\n'
     '- `publish.sh`: 보낼 때마다 `subs:orders` 의 구독자마다 자기 목록 `q:orders:<이름>` 에 이벤트를 넣는다(구독자가 늘면 고치지 않아도 새 구독자 목록에도 들어가야 한다).\n'
     '- `sub.sh`: 자기 목록에서 꺼내 지금처럼 `이름 이벤트` 를 기록한다. 이벤트 하나는 구독자마다 한 번씩만 기록된다.\n\n'
     '채점은 points 구독자를 끈 채 이벤트 5개를 보내고 다시 띄워 세 구독자가 모두 5개를 받았는지 보고, 새 구독자 이름을 집합에 넣고 보내 그 목록에 들어가는지 봅니다.',
     '보낼 때 `redis-cli SMEMBERS subs:orders` 로 이름을 받아 하나씩 `LPUSH q:orders:$n` 하세요. 받는 쪽은 `BRPOP q:orders:$N 0` 을 반복합니다(출력 두 줄 중 마지막 줄이 값).',
     "cat > /srv/lab/publish.sh <<'EOF'\n#!/bin/sh\nfor n in $(redis-cli SMEMBERS subs:orders); do\n  redis-cli LPUSH q:orders:$n \"$1\" >/dev/null      # 구독자마다 자기 큐\ndone\nEOF\n"
     "cat > /srv/lab/sub.sh <<'EOF'\n#!/bin/sh\nN=$1\nwhile :; do\n  e=$(redis-cli --raw BRPOP q:orders:$N 0 | tail -1)\n"
     '  case "$e" in ev-*) echo "$N $e" >> /var/log/commlab/sub.log ;; esac\ndone\nEOF\n'
     'sh /srv/lab/restart-subs.sh; sh /srv/lab/publish.sh ev-1; sleep 0.5; cat /var/log/commlab/sub.log\n\n'
     '# Pub/Sub 은 그 순간 붙어 있는 구독자에게만 간다. 구독자마다 보관되는 큐를 두면(RabbitMQ 의 fanout 교환기 + 구독자별 큐, '
     'Kafka 의 소비자 그룹별 오프셋과 같은 생각) 꺼져 있던 동안의 이벤트도 돌아와서 받는다',
     lab('redis-cli SADD subs:orders mail points stats >/dev/null\nchmod 755 /srv/lab/*.sh\nsh /srv/lab/restart-subs.sh >/dev/null\n',
         files={f'{L}/sub.sh': SUB, f'{L}/publish.sh': PUBLISH, f'{L}/restart-subs.sh': RESTART4}),
     [chk('꺼져 있던 구독자까지 세 구독자가 이벤트 5개를 한 번씩 받았다', FO),
      chk('집합에 새로 넣은 구독자의 목록에도 이벤트가 들어간다', FO2)])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    6: '''# 넣기 전에 큐 길이를 보고, 30 이상이면 받는 쪽이 따라올 때까지 기다린다
```edit /srv/lab/produce.sh
 while [ $i -le $2 ]; do
+  while [ "$(redis-cli LLEN q:jobs)" -ge 30 ]; do sleep 0.05; done
   redis-cli LPUSH q:jobs "$1-$i" >/dev/null
```

sh /srv/lab/produce.sh t 120 &
sleep 1; redis-cli LLEN q:jobs
sleep 1; redis-cli LLEN q:jobs     # 30 을 넘지 않는다

# 큐는 순간적인 몰림을 받아 주는 완충이지 무한 저장소가 아니다. 상한을 두고 넘치면 보내는 쪽을 늦추거나(블록) 거절해(429) 위로 알린다. 작업자 수를 늘리는 것은 그다음 일이다. 여러 생산자라면 LLEN 확인과 넣기 사이에 끼어들 수 있으니 Lua 로 묶는다''',
    8: '''# 구독자 이름마다 있는 목록에 하나씩 넣는다
```edit /srv/lab/publish.sh
-redis-cli PUBLISH orders "$1" >/dev/null
+for n in $(redis-cli SMEMBERS subs:orders); do
+  redis-cli LPUSH q:orders:$n "$1" >/dev/null
+done
```

# 구독 대신 자기 목록에서 꺼낸다. 꺼져 있던 동안의 이벤트도 목록에 남아 있다
```edit /srv/lab/sub.sh
 N=$1
-redis-cli --raw SUBSCRIBE orders | while read -r line; do
+while true; do
+  line=$(redis-cli --raw BRPOP q:orders:$N 0 | tail -n 1)
   case "$line" in
```

sh /srv/lab/restart-subs.sh
sh /srv/lab/publish.sh ev-1
sleep 0.5; cat /var/log/commlab/sub.log

# Pub/Sub 은 그 순간 붙어 있는 구독자에게만 간다. 구독자마다 보관되는 큐를 두면(RabbitMQ 의 fanout 교환기 + 구독자별 큐, Kafka 의 소비자 그룹별 오프셋과 같은 생각) 꺼져 있던 동안의 이벤트도 돌아와서 받는다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    5: dict(file='/srv/lab/best.sh', runs=['time sh /srv/lab/best.sh lamp', 'cat /var/log/commlab/quotes.log'], desc=[('`/srv/lab/best.sh <상품>` 을 만드세요.', '`/srv/lab/best.sh <상품>` 을 완성하세요.')], code=r'''
#!/bin/sh
# 사용: sh /srv/lab/best.sh <상품>
ID=$(cat /proc/sys/kernel/random/uuid)
RT=reply:quote:$ID                       # 이번 요청의 답만 받을 목록
start=$(date +%s%N)
#[ 채널 quote.req 에 요청을 한 번 보낸다 (redis-cli PUBLISH). id 는 $ID, item 은 $1, reply_to 는 $RT
#> 채널에 한 번만 보내도 구독 중인 공급사 셋이 모두 받는다
redis-cli PUBLISH quote.req "{\"id\": \"$ID\", \"item\": \"$1\", \"reply_to\": \"$RT\"}" >/dev/null
#]
: > /tmp/quotes.$ID
while :; do
  passed=$(( ($(date +%s%N) - start) / 1000000 ))      # 지난 시간(밀리초)
  #[ 마감 1500밀리초까지 남은 시간을 left 에 담는다
  #> 답이 하나 올 때마다 남은 시간을 다시 계산해야 전체가 1.5초를 넘지 않는다
  #| left=0
  left=$((1500 - passed))
  #]
  [ $left -gt 0 ] || break
  redis-cli --raw BLPOP $RT $(awk "BEGIN{print $left / 1000}") | sed 1d >> /tmp/quotes.$ID
done
#[ 모은 답 가운데 price 가 가장 작은 것을 "공급사 가격" 으로 찍는다 (jq -rs 와 min_by(.price))
#> jq -s 는 여러 줄의 JSON 을 배열 하나로 모은다
#| jq -rs '.[0] | "\(.supplier) \(.price)"' /tmp/quotes.$ID
jq -rs 'min_by(.price) | "\(.supplier) \(.price)"' /tmp/quotes.$ID
#]
'''),
    7: dict(file='/srv/lab/asof.sh', runs=['sh /srv/lab/rebuild.sh', 'redis-cli HGETALL balance', 'sh /srv/lab/asof.sh $(date +%s%3N)'], also=[('/srv/lab/rebuild.sh', '\n#!/bin/sh\nredis-cli DEL balance:new >/dev/null\nsh /srv/lab/asof.sh | while read -r acct amount; do\n  #[ 해시 balance:new 의 필드 $acct 에 $amount 를 넣는다 (HSET)\n  #> 쓰고 있는 balance 는 건드리지 않고 옆에 새로 만든다\n  #| :\n  redis-cli HSET balance:new $acct $amount >/dev/null\n  #]\ndone\n#[ 다 만든 balance:new 를 balance 로 바꾼다 (RENAME)\n#> 이름을 한 번에 바꾸니 틀어진 옛 값과 없어진 필드가 남지 않는다\nredis-cli RENAME balance:new balance >/dev/null\n#]\n')], desc=[('스크립트 두 개를 만드세요.', '스크립트 두 개를 완성하세요.')], code=r'''
#!/bin/sh
# 사용: sh /srv/lab/asof.sh <밀리초>   (밀리초가 없으면 끝까지)
#[ 스트림 처음(-)부터 $1 시각까지만 읽는다. $1 이 없으면 끝(+)까지다 (셸에서 값이 없을 때 대신 쓸 값: ${변수:-기본값})
#> XRANGE 의 끝에 밀리초만 주면 그 밀리초에 들어온 항목까지 포함한다
#| redis-cli --raw XRANGE ev:account - + > /tmp/ev.txt
redis-cli --raw XRANGE ev:account - "${1:-+}" > /tmp/ev.txt
#]
# 항목마다 일곱 줄이다: id, acct, 계좌, type, 종류, amount, 금액
awk '
  NR % 7 == 3 { acct = $0 }
  NR % 7 == 5 { type = $0 }
  #[ 일곱째 줄은 금액이다. 입금(deposit)이면 더하고, 출금이면 뺀다
  #> 이벤트를 처음부터 차례로 더하고 빼면 그 시점의 잔액이 된다
  #| NR % 7 == 0 { sum[acct] += $0 }
  NR % 7 == 0 { if (type == "deposit") sum[acct] += $0; else sum[acct] -= $0 }
  #]
  END { for (a in sum) print a, sum[a] }
' /tmp/ev.txt | sort
'''),
})

if __name__ == '__main__':
    preview(b)
