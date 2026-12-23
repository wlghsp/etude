import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from comm_lab import L, LOGD, put, setup
# 세트 1670: 서비스 간 통신 단원 184(타임아웃·재시도·멱등성) 세 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-21 Jiho "보강작업 하자 진행 해줘"(단원당 2세트 → 4세트).
# 1653 은 Retry-After·멱등 키·시도별 시간 제한·지수 백오프, 1659 는 서킷 브레이커·시간 예산·완전 지터·받는 쪽 중복 제거였다.
#   여기서는 연결 시간 제한과 전체 시간 제한 나누기, 벌크헤드(의존성별 동시 호출 수 제한), 429 를 받지 않게 보내는 속도 맞추기, 헤지 요청을 다룬다.
# 샌드박스 linux-comm. comm-lab-start http(8080, /slow)와, setup 이 띄우는 실습 서버(/var/tmp/.lab_bg_srv.py)를 쓴다.
#   실습 서버 127.0.0.1:9100: /item?id= 는 토큰 버킷(용량 5, 초당 5개)으로 제한하고 넘치면 429 + Retry-After: 1,
#   /price?id= 는 /var/tmp/.lab_slow 에 있는 id 의 첫 요청만 2.5초 늦게 답한다. 요청마다 /var/log/commlab/lab.log 에 "시각 경로 id= status= price=".
#   127.0.0.1:9101 은 연결을 받지 않는 포트: listen 대기열(backlog 0)을 서버가 스스로 한 번 채워, 그 뒤 연결은 SYN 에 답이 없어 연결 단계에서 멈춘다.
# 실제로 확인한 것(curl 7.81): 그 포트에 --connect-timeout 2 를 주면 2.0초에 종료 코드 28. -m 만 주면 -m 만큼 기다린다.

DOCS = [{"title": "curl 문서: --connect-timeout, --max-time", "url": "https://curl.se/docs/manpage.html#--connect-timeout"},
        {"title": "MDN: 429 Too Many Requests", "url": "https://developer.mozilla.org/ko/docs/Web/HTTP/Reference/Status/429"},
        {"title": "Microsoft Azure 아키텍처 센터: 격벽(Bulkhead) 패턴", "url": "https://learn.microsoft.com/ko-kr/azure/architecture/patterns/bulkhead"}]
NOTE = '이 터미널의 `http://localhost:8080` 은 실습 서버이고, 받은 요청은 `/var/log/commlab/http.log` 에 한 줄씩 남습니다.'

# 앞 문제의 배경 프로세스를 PID 파일로 끈다(명령줄에 .lab_bg_ 가 있을 때만. 명령줄 패턴으로 찾지 않는다)
KILLBG = r'''mkdir -p /run/commlab
for f in /run/commlab/bg-*.pid; do
  [ -f "$f" ] || continue; p=$(cat "$f")
  if kill -0 "$p" 2>/dev/null && grep -q .lab_bg_ /proc/$p/cmdline 2>/dev/null; then pkill -9 -P "$p" 2>/dev/null || true; kill -9 "$p" 2>/dev/null || true; fi
  rm -f "$f"
done
'''

SRV = r'''# 실습 서버(타임아웃·재시도 3). 127.0.0.1:9100 과 연결을 받지 않는 127.0.0.1:9101.
import asyncio, json, socket, time
from aiohttp import web

LOG = '/var/log/commlab/lab.log'
VALS = '/var/tmp/.lab_vals.json'
SLOW = '/var/tmp/.lab_slow'
bucket = {'tokens': 5.0, 't': time.monotonic()}
seen = set()


def log(line):
    with open(LOG, 'a') as f:
        f.write('%.3f %s\n' % (time.time(), line))


def take():
    now = time.monotonic()
    bucket['tokens'] = min(5.0, bucket['tokens'] + (now - bucket['t']) * 5.0)
    bucket['t'] = now
    if bucket['tokens'] >= 1.0:
        bucket['tokens'] -= 1.0
        return True
    return False


async def item(req):
    i = req.query.get('id', '')
    if not take():
        log('/item id=%s status=429' % i)
        return web.json_response({'error': 'too many requests'}, status=429, headers={'Retry-After': '1'})
    try:
        vals = json.load(open(VALS))
    except (OSError, ValueError):
        vals = {}
    if i not in vals:
        log('/item id=%s status=404' % i)
        return web.json_response({'error': 'not found'}, status=404)
    log('/item id=%s status=200' % i)
    return web.json_response({'id': i, 'value': vals[i]})


async def price(req):
    i = req.query.get('id', '')
    try:
        slow = set(open(SLOW).read().split())
    except OSError:
        slow = set()
    first = i not in seen
    seen.add(i)
    p = (sum(ord(c) * (k + 7) for k, c in enumerate(i)) % 900 + 100) * 10
    log('/price id=%s status=200 price=%d' % (i, p))
    await asyncio.sleep(2.5 if (i in slow and first) else 0.05)
    return web.json_response({'id': i, 'price': p})


def dead_port():
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(('127.0.0.1', 9101))
    s.listen(0)
    c = socket.socket()
    c.connect(('127.0.0.1', 9101))   # 대기열을 채운다. accept 하지 않으므로 다음 연결부터는 SYN 에 답이 없다
    return s, c


keep = dead_port()
app = web.Application()
app.router.add_get('/item', item)
app.router.add_get('/price', price)
web.run_app(app, host='127.0.0.1', port=9100, access_log=None, print=lambda *_: None)
'''

START_SRV = KILLBG + put('/var/tmp/.lab_bg_srv.py', SRV) + r'''
: > /var/log/commlab/lab.log
nohup python3 /var/tmp/.lab_bg_srv.py >/var/log/commlab/lab-srv.out 2>&1 &
echo $! > /run/commlab/bg-srv.pid
i=0; until nc -z 127.0.0.1 9100 2>/dev/null; do i=$((i+1)); [ $i -lt 75 ] || { tail -5 /var/log/commlab/lab-srv.out; exit 1; }; sleep 0.2; done
'''


def lab(after='', files=None):
    return setup('http', files=files, after=START_SRV + after)


b = SetBuilder(1670, '타임아웃·재시도·멱등성 3: 연결 시간 제한, 벌크헤드, 429 와 보내는 속도, 헤지 요청',
               '느리거나 막힌 상대 때문에 내 서비스까지 멈추지 않게 하는 장치를 직접 겁니다. 응답 없는 주소는 연결 단계에서 빨리 포기하고, '
               '느린 의존 서비스 하나가 모든 일손을 붙잡지 않게 동시 호출 수를 나누고(벌크헤드), 상대의 속도 제한(429)에 걸리지 않게 보내는 속도를 맞추고, '
               '가끔 늦는 요청은 한 번 더 보내 먼저 온 답을 씁니다(헤지 요청).',
               'linux-comm', '서비스 간 통신', 184, 46, '⏱️', DOCS, 1670)
b.use_case = '추천 서비스 하나가 느려졌다고 상품 페이지 전체가 멈추거나, 외부 API 한도에 걸려 429 가 쏟아지는 일을 호출하는 쪽에서 막을 수 있어요.'

b.choice('응답 없는 주소를 오래 기다리지 않으려면',
         '주문 서비스가 재고 서비스를 `curl -m 30` 하나로만 부릅니다. 재고 서버 한 대가 꺼져 그 주소가 연결 요청(SYN)에 아무 답도 하지 않으면, 요청마다 30초씩 묶입니다. 어떻게 고치는 것이 가장 알맞은가?',
         '연결을 맺는 데 걸리는 시간과, 연결된 뒤 서버가 일을 처리하는 시간은 크기가 아주 다릅니다.',
         ['연결 제한은 짧게, 전체 제한은 처리 시간에 맞게 따로 둔다', '전체 시간 제한을 1초로 줄여 모든 호출에 똑같이 적용해 둔다', '연결 시간 제한을 60초로 늘려 꺼진 서버가 살아나길 기다린다', '시간 제한을 모두 없애고 실패하면 곧바로 다시 연결해 본다'], 0,
         '같은 망 안에서 연결은 보통 몇 밀리초면 맺어집니다. 연결 시간 제한(curl `--connect-timeout`)을 1초 안팎으로 짧게 두면 꺼진 주소는 빨리 포기하고 다른 서버로 갈 수 있습니다. '
         '처리에 몇 초 걸리는 정상 요청은 전체 제한(`-m`)으로 따로 지킵니다. 전체 제한만 1초로 줄이면 느리지만 정상인 요청까지 잘리고, 제한을 늘리거나 없애면 일손이 계속 묶입니다.')
b.choice('추천 서비스가 느려지자 상품 페이지도 멈췄다',
         '상품 페이지 서버는 작업 스레드 200개로 상품 정보·리뷰·추천 서비스를 모두 부릅니다. 추천 서비스가 10초씩 늦어지자 스레드 200개가 모두 추천 호출에 묶여 상품 페이지가 통째로 멈췄습니다. 벌크헤드(격벽) 패턴으로 고친 모습은?',
         '배의 격벽은 한 칸에 물이 차도 다른 칸은 멀쩡하게 나눠 둡니다.',
         ['의존 서비스마다 동시 호출 수를 따로 정해 넘치면 바로 대체 응답한다', '작업 스레드를 200개에서 2000개로 늘려 느린 호출을 모두 받아 준다', '추천 호출이 끝날 때까지 상품 정보 호출을 미뤄 두고 차례로 부른다', '추천 서비스가 느릴 때도 같은 요청을 여러 번 보내 하나라도 받는다'], 0,
         '추천 호출에는 예를 들어 동시에 20개까지만 쓰게 칸을 나누면, 추천이 느려져도 묶이는 것은 그 20개뿐이고 나머지는 상품 정보·리뷰를 계속 처리합니다. 칸이 차면 기다리지 않고 "추천 없음" 같은 대체 응답을 줍니다. '
         '스레드를 늘리면 묶이는 시점만 늦출 뿐 같은 일이 생기고, 느린 상대에 요청을 더 보내면 상대도 더 무너집니다.')
b.choice('헤지 요청을 쓸 만한 경우',
         '응답의 99% 는 50ms 안에 오지만 1% 는 2초 넘게 걸리는 조회 API 가 있습니다. "일정 시간 안에 답이 없으면 같은 요청을 한 번 더 보내고 먼저 온 답을 쓴다"(헤지 요청)를 적용하려 합니다. 알맞은 설계는?',
         '두 번 보내도 안전한 요청인지, 그리고 두 번째 요청을 언제 보내야 부하가 크게 늘지 않는지 보세요.',
         ['멱등한 조회에만, p95 쯤 기다린 뒤 한 번 더 보낸다', '주문 생성 같은 쓰기 요청에도 똑같이 두 번 보낸다', '모든 요청을 처음부터 두 서버에 동시에 보내 둔다', '답이 없으면 답이 올 때까지 같은 요청을 하나씩 더 보낸다'], 0,
         '헤지 요청은 같은 일을 두 번 해도 되는 멱등한 조회에만 씁니다. 대부분의 응답이 오는 시간(p95 등)을 기다린 뒤에만 보내면 추가 요청은 몇 % 에 그치면서 꼬리 지연을 크게 줄입니다. '
         '처음부터 두 번 보내면 부하가 두 배가 되고, 쓰기 요청은 중복 실행되며, 끝없이 더 보내면 느린 상대를 더 무너뜨립니다.')
b.fill('연결과 전체 시간 제한 나누기',
       '연결은 1초 안에 못 맺으면 포기하고, 연결된 뒤에는 전체 4초까지 기다리게 curl 을 부르세요. 빈칸을 채우세요.',
       '하나는 연결 단계에만, 하나는 요청 전체에 걸리는 옵션입니다.',
       'curl -sf {0} 1 {1} 4 http://inventory:8080/stock?id=42',
       ['--connect-timeout', '--max-time', '--retry-delay', '--keepalive-time', '--speed-time', '--retry-max-time'], [0, 1],
       '`--connect-timeout` 은 TCP(와 TLS) 연결을 맺는 데까지의 제한이고, `--max-time`(-m)은 연결부터 응답을 다 받기까지 전체의 제한입니다. 둘 다 넘기면 종료 코드 28 입니다. '
       '`--retry-delay`·`--retry-max-time` 은 재시도 간격과 재시도 전체 시간, `--keepalive-time` 은 TCP keepalive 간격, `--speed-time` 은 느린 전송을 끊는 기준입니다.')

# ---- 실습 1: 연결 시간 제한과 전체 시간 제한
FETCH = '''#!/bin/sh
# 사용: sh /srv/lab/fetch.sh <URL>
# 다른 서비스를 부르고 응답 본문을 찍는다. 실패하면 0 이 아닌 코드로 끝난다.
curl -sf -m 10 "$1"
'''
RUN = 'run(){ S=$(date +%s%N); timeout 8 sh /srv/lab/fetch.sh "$1" > /var/tmp/.f_out 2>/dev/null; rc=$?; E=$(date +%s%N); echo $rc $(( (E - S) / 1000000 )); }; '
T1 = RUN + 'set -- $(run http://127.0.0.1:9101/stock); [ $1 != 0 ] && [ $1 != 124 ] && [ $2 -gt 800 ] && [ $2 -lt 1600 ]'
T2 = RUN + 'set -- $(run "http://localhost:8080/slow?ms=2500"); [ $1 = 0 ] && [ "$(jq -r .slept_ms /var/tmp/.f_out)" = 2500 ]'
T3 = RUN + 'set -- $(run "http://localhost:8080/slow?ms=9000"); [ $1 != 0 ] && [ $1 != 124 ] && [ $2 -gt 3500 ] && [ $2 -lt 4700 ]'
b.nt('응답 없는 주소는 1초 만에 포기하기',
     NOTE + '\n\n`/srv/lab/fetch.sh <URL>` 은 다른 서비스를 `curl -m 10` 으로 부릅니다. 그런데 꺼진 서버의 주소 `http://127.0.0.1:9101/` 은 연결 요청에 답이 없어 **매번 10초**를 기다립니다. '
     '`curl -v http://127.0.0.1:9101/` 로 어디서 멈추는지 보세요.\n\n'
     '`fetch.sh` 를 고쳐 다음을 모두 지키게 하세요.\n'
     '- 연결을 **1초** 안에 맺지 못하면 포기하고 0 이 아닌 코드로 끝난다.\n'
     '- 연결된 뒤 처리가 느린 정상 응답(예: `http://localhost:8080/slow?ms=2500`, 2.5초)은 끝까지 받는다.\n'
     '- 그래도 전체로는 **4초**를 넘기지 않는다(`/slow?ms=9000` 은 약 4초에 실패).\n\n'
     '채점은 세 URL 로 `fetch.sh` 를 실행해 종료 코드와 걸린 시간을 봅니다.',
     '`curl -v` 출력이 `Trying 127.0.0.1:9101...` 에서 멈춘다면 연결 단계입니다. curl 에는 연결 단계에만 걸리는 시간 제한 옵션이 따로 있습니다.',
     "cat > /srv/lab/fetch.sh <<'EOF'\n#!/bin/sh\ncurl -sf --connect-timeout 1 -m 4 \"$1\"\nEOF\n"
     'sh /srv/lab/fetch.sh http://127.0.0.1:9101/stock; echo "rc=$?"     # 약 1초 뒤 28\n'
     'sh /srv/lab/fetch.sh "http://localhost:8080/slow?ms=2500"; echo "rc=$?"\n\n'
     '# 연결은 같은 망에서 몇 ms 면 끝난다. 연결 제한을 짧게 두면 꺼진 서버를 빨리 건너뛰고, 처리 시간은 전체 제한으로 따로 지킨다',
     lab(files={f'{L}/fetch.sh': FETCH}),
     [chk('응답 없는 주소는 약 1초에 실패한다', T1),
      chk('2.5초 걸리는 정상 응답은 받는다', T2),
      chk('전체로는 약 4초에 끊는다', T3)])

# ---- 실습 2: 벌크헤드
PAGE = '''#!/bin/sh
# 상품 페이지 한 장 만들기: 상품 정보(빠름)와 추천(지금 1.5초씩 느림)을 불러 합친다.
# 여러 사용자의 요청이 동시에 이 스크립트를 실행한다.
P=$(curl -s -m 3 "localhost:8080/slow?ms=100")
R=$(curl -s -m 3 "localhost:8080/slow?ms=1500")
echo "product: $P"
echo "reco: $R"
'''
BH = ('rm -rf /var/tmp/.bh; mkdir -p /var/tmp/.bh; B=$(wc -l < /var/log/commlab/http.log); S=$(date +%s%N); '
      'for k in 1 2 3 4 5 6; do timeout 5 sh /srv/lab/page.sh > /var/tmp/.bh/$k 2>/dev/null & done; wait; E=$(date +%s%N); '
      'tail -n +$((B + 1)) /var/log/commlab/http.log > /var/tmp/.bh_log; '
      '[ $(( (E - S) / 1000000 )) -lt 2600 ] && [ "$(grep -c "ms=1500" /var/tmp/.bh_log)" = 2 ] && [ "$(grep -c "ms=100 " /var/tmp/.bh_log)" = 6 ] && '
      '[ "$(cat /var/tmp/.bh/* | grep -c "^reco: fallback$")" = 4 ] && [ "$(cat /var/tmp/.bh/* | grep -c "^product: {")" = 6 ]')
BH2 = ('B=$(wc -l < /var/log/commlab/http.log); timeout 5 sh /srv/lab/page.sh > /var/tmp/.bh_one 2>/dev/null; '
       '[ "$(tail -n +$((B + 1)) /var/log/commlab/http.log | grep -c "ms=1500")" = 1 ] && grep -q "^reco: {" /var/tmp/.bh_one')
b.nt('느린 추천 호출이 일손을 다 붙잡지 않게(벌크헤드)',
     NOTE + '\n\n`/srv/lab/page.sh` 는 상품 페이지 한 장을 만듭니다. 상품 정보(`/slow?ms=100`)와 추천(`/slow?ms=1500`, 지금 느림)을 불러 합칩니다. '
     '사용자 요청마다 이 스크립트가 **동시에** 실행됩니다.\n\n'
     '추천 호출에 칸막이를 넣으세요.\n'
     '- 추천 호출은 모든 `page.sh` 를 통틀어 **동시에 2개까지만** 한다.\n'
     '- 두 칸이 다 차 있으면 추천을 부르지 않고 기다리지도 않은 채 `reco: fallback` 을 찍는다. 상품 정보는 언제나 부르고 `product: ...` 줄은 그대로다.\n'
     '- 추천 호출이 끝나면 그 칸은 다시 쓸 수 있어야 한다.\n\n'
     '채점은 `page.sh` 6개를 동시에 실행해 추천 요청이 2개만 갔는지, 넷은 `reco: fallback` 인지, 2.6초 안에 모두 끝났는지 본 뒤, 한 번 더 실행해 칸이 비었는지 봅니다.',
     '`flock -n <잠금파일> <명령>` 은 잠금을 바로 얻지 못하면 기다리지 않고 실패합니다(종료 코드 1). 명령이 끝나면 잠금은 저절로 풀립니다.',
     "cat > /srv/lab/page.sh <<'EOF'\n#!/bin/sh\nP=$(curl -s -m 3 \"localhost:8080/slow?ms=100\")\nR=fallback\n"
     'for slot in 1 2; do\n  if out=$(flock -n /tmp/reco.slot$slot curl -s -m 3 "localhost:8080/slow?ms=1500"); then R=$out; break; fi\ndone\n'
     'echo "product: $P"\necho "reco: $R"\nEOF\n'
     'for k in 1 2 3 4 5 6; do sh /srv/lab/page.sh & done; wait\n\n'
     '# 추천이 아무리 느려도 묶이는 것은 두 칸뿐이다. 실제 서비스에서는 의존 서비스마다 스레드 풀·세마포어·연결 풀 크기를 따로 둔다',
     lab(files={f'{L}/page.sh': PAGE}),
     [chk('동시에 6개 와도 추천은 2개만 부르고 넷은 바로 대체 응답', BH),
      chk('추천 호출이 끝나면 칸이 다시 빈다', BH2)])

# ---- 실습 3: 429 를 받지 않게 보내는 속도 맞추기
IDS = r'''python3 - <<'PY'
import json, random
ids = ['p-%04d' % k for k in random.sample(range(1000, 9999), 30)]
vals = {i: random.randint(1, 999) for i in ids}
json.dump(vals, open('/var/tmp/.lab_vals.json', 'w'))
open('/srv/lab/ids.txt', 'w').write(''.join(i + '\n' for i in ids))
open('/var/tmp/.lab_ans', 'w').write(''.join('%s %d\n' % (i, vals[i]) for i in ids))
PY
'''
SYNC = '''#!/bin/sh
# 상품 30개의 값을 외부 API 에서 받아 /srv/lab/out.txt 에 "id 값" 으로 적는다.
: > /srv/lab/out.txt
while read -r id; do
  curl -s "localhost:9100/item?id=$id" | jq -r '"\\(.id) \\(.value)"' >> /srv/lab/out.txt
done < /srv/lab/ids.txt
'''
RL = ('sleep 1.2; B=$(wc -l < /var/log/commlab/lab.log); S=$(date +%s%N); timeout 12 sh /srv/lab/sync.sh >/dev/null 2>&1; E=$(date +%s%N); '
      'tail -n +$((B + 1)) /var/log/commlab/lab.log > /var/tmp/.rl_log; '
      '[ "$(grep -c "status=429" /var/tmp/.rl_log)" = 0 ] && [ "$(grep -c "status=200" /var/tmp/.rl_log)" = 30 ] && '
      '[ $(( (E - S) / 1000000 )) -lt 11000 ] && [ "$(cat /srv/lab/out.txt)" = "$(cat /var/tmp/.lab_ans)" ]')
b.nt('상대의 속도 제한에 걸리지 않게 보내기',
     '이 터미널의 `http://localhost:9100/item?id=` 는 외부 API 흉내입니다. **1초에 5개**까지 받고(잠깐 몰려도 5개까지는 받아 줌), 넘으면 `429` 와 `Retry-After: 1` 을 돌려줍니다. '
     '받은 요청과 응답 코드는 `/var/log/commlab/lab.log` 에 남습니다.\n\n'
     '`/srv/lab/sync.sh` 는 `/srv/lab/ids.txt` 의 상품 30개 값을 받아 `/srv/lab/out.txt` 에 `id 값` 으로 적는데, 한꺼번에 보내 **429 가 쏟아지고** 결과에 `null` 이 섞입니다.\n\n'
     '`sync.sh` 를 고쳐 **429 를 한 번도 받지 않고** 30개를 모두 받게 하세요. 전체는 **11초 안에** 끝나야 합니다(무작정 1초씩 쉬면 너무 느립니다). '
     '`out.txt` 의 순서는 `ids.txt` 와 같습니다.\n\n'
     '채점은 1.2초 쉰 뒤(한도가 다시 차게) `sync.sh` 를 실행해 그동안 받은 응답 코드와 걸린 시간, `out.txt` 를 봅니다.',
     '1초에 5개면 요청 사이를 0.2초 이상 두면 됩니다. `sleep` 은 소수 초를 받습니다.',
     "cat > /srv/lab/sync.sh <<'EOF'\n#!/bin/sh\n: > /srv/lab/out.txt\nwhile read -r id; do\n"
     "  curl -s \"localhost:9100/item?id=$id\" | jq -r '\"\\(.id) \\(.value)\"' >> /srv/lab/out.txt\n  sleep 0.2      # 초당 5개 아래로\ndone < /srv/lab/ids.txt\nEOF\n"
     'sh /srv/lab/sync.sh; grep -c status=429 /var/log/commlab/lab.log\n\n'
     '# 429 를 받고 Retry-After 만큼 쉬는 것은 사후 대처다. 한도를 알면 보내는 쪽이 미리 속도를 맞춘다(클라이언트 쪽 토큰 버킷·속도 제한기). '
     '여러 프로세스가 같은 한도를 나눠 쓰면 한도를 프로세스 수로 나누거나 공용 카운터(Redis)를 쓴다',
     lab(IDS, files={f'{L}/sync.sh': SYNC}),
     [chk('429 없이 30개를 11초 안에 모두 받았다', RL)])

# ---- 실습 4: 헤지 요청
HEDGE = '''#!/bin/sh
# 사용: sh /srv/lab/hedge.sh <id>
# 가격 조회 API 를 불러 응답 JSON 을 그대로 찍는다.
curl -s "localhost:9100/price?id=$1"
'''
HG_SET = 'printf "t1\\nt2\\nt3\\nt4\\nt5\\n" > /var/tmp/.lab_slow\n'
HG = ('T=h$(date +%s%N | cut -c9-16); echo "$T-s" >> /var/tmp/.lab_slow; S=$(date +%s%N); timeout 5 sh /srv/lab/hedge.sh $T-s > /var/tmp/.h_out 2>/dev/null; E=$(date +%s%N); '
      'P=$(grep " id=$T-s " /var/log/commlab/lab.log | head -1 | sed "s/.*price=//"); '
      '[ $(( (E - S) / 1000000 )) -lt 1200 ] && [ "$(grep -c " id=$T-s " /var/log/commlab/lab.log)" = 2 ] && '
      '[ "$(jq -r .id /var/tmp/.h_out)" = "$T-s" ] && [ "$(jq -r .price /var/tmp/.h_out)" = "$P" ]')
HG2 = ('T=h$(date +%s%N | cut -c9-16); timeout 5 sh /srv/lab/hedge.sh $T-f > /var/tmp/.h_out 2>/dev/null; sleep 0.5; '
       'P=$(grep " id=$T-f " /var/log/commlab/lab.log | head -1 | sed "s/.*price=//"); '
       '[ "$(grep -c " id=$T-f " /var/log/commlab/lab.log)" = 1 ] && [ "$(jq -r .price /var/tmp/.h_out)" = "$P" ]')
b.nt('늦는 요청은 한 번 더 보내 먼저 온 답 쓰기(헤지 요청)',
     '이 터미널의 `http://localhost:9100/price?id=<id>` 는 가격 조회 API 입니다(멱등한 조회). 보통 0.05초에 답하지만 **가끔 어떤 id 의 첫 요청이 2.5초** 걸립니다. '
     '같은 요청을 다시 보내면 빨리 답합니다. 시험용으로 `t1`~`t5` 는 첫 요청이 느리고, 그 밖의 id 는 빠릅니다. 받은 요청은 `/var/log/commlab/lab.log` 에 남습니다.\n\n'
     '`/srv/lab/hedge.sh <id>` 를 고쳐 헤지 요청을 넣으세요.\n'
     '- 첫 요청을 보내고 **0.3초 안에** 답이 없으면 같은 요청을 **한 번만** 더 보낸다.\n'
     '- 둘 중 **먼저 온 응답 JSON** 을 그대로 찍고 바로 끝난다(늦은 쪽을 기다리지 않는다). 느린 id 도 1.2초 안에 끝나야 한다.\n'
     '- 0.3초 안에 답이 온 요청은 두 번째 요청을 보내지 않는다.\n\n'
     '채점은 새 id 로 느린 경우와 빠른 경우를 한 번씩 실행해 걸린 시간, 서버가 받은 요청 수, 찍은 응답을 봅니다.',
     '요청을 배경(`&`)으로 보내 결과를 파일에 쓰게 하고, 0.1초 간격으로 파일이 생겼는지(`[ -s 파일 ]`) 보세요. 배경 프로세스가 끝났는지를 `kill -0` 으로 보면 좀비 때문에 계속 살아 있는 것처럼 보일 수 있습니다. '
     '파일은 다 받은 뒤에 `mv` 로 옮기면 반쯤 쓴 내용을 읽지 않습니다.',
     "cat > /srv/lab/hedge.sh <<'EOF'\n#!/bin/sh\nU=\"localhost:9100/price?id=$1\"; D=$(mktemp -d)\n"
     '(curl -s "$U" > $D/a.part && mv $D/a.part $D/a) &\n'
     'i=0; while [ $i -lt 3 ] && [ ! -s $D/a ]; do sleep 0.1; i=$((i+1)); done\n'
     '[ -s $D/a ] || (curl -s "$U" > $D/b.part && mv $D/b.part $D/b) &      # 0.3초 안에 답이 없을 때만 두 번째 요청\n'
     'while :; do for f in $D/a $D/b; do [ -s $f ] && { cat $f; echo; exit 0; }; done; sleep 0.05; done\nEOF\n'
     'sh /srv/lab/hedge.sh t1; sh /srv/lab/hedge.sh f1; grep price /var/log/commlab/lab.log\n\n'
     '# 꼬리 지연(가끔 아주 늦는 응답)은 다른 서버·다른 연결로 한 번 더 보내면 대개 빨리 온다. 멱등한 조회에만 쓰고, '
     '두 번째 요청은 대부분의 응답이 오는 시간(p95 등)을 기다린 뒤 보내야 추가 부하가 몇 % 에 그친다',
     lab(HG_SET, files={f'{L}/hedge.sh': HEDGE}),
     [chk('느린 첫 요청에는 한 번 더 보내 1.2초 안에 답을 찍는다', HG),
      chk('빠른 요청에는 두 번째 요청을 보내지 않는다', HG2)])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    5: '''curl -v -m 3 http://127.0.0.1:9101/     # Trying ... 에서 멈춘다. 연결을 맺지 못한 것이다

# 연결은 1초, 전체는 4초로 따로 묶는다
```edit /srv/lab/fetch.sh
-curl -sf -m 10 "$1"
+curl -sf --connect-timeout 1 -m 4 "$1"
```

time sh /srv/lab/fetch.sh http://127.0.0.1:9101/
time sh /srv/lab/fetch.sh "http://localhost:8080/slow?ms=2500"

# 연결은 같은 망에서 몇 ms 면 끝난다. 연결 제한을 짧게 두면 꺼진 서버를 빨리 건너뛰고, 처리 시간은 전체 제한으로 따로 지킨다''',
    6: '''# 잠금 파일 두 개가 두 칸이다. flock -n 은 칸이 비어 있으면 명령을 돌리고, 차 있으면 기다리지 않고 실패한다
```edit /srv/lab/page.sh
 P=$(curl -s -m 3 "localhost:8080/slow?ms=100")
-R=$(curl -s -m 3 "localhost:8080/slow?ms=1500")
+R=$(flock -n /tmp/reco1.lock curl -s -m 3 "localhost:8080/slow?ms=1500") ||
+  R=$(flock -n /tmp/reco2.lock curl -s -m 3 "localhost:8080/slow?ms=1500") ||
+  R=fallback
 echo "product: $P"
```

for k in 1 2 3 4 5 6; do sh /srv/lab/page.sh & done; wait

# 추천이 아무리 느려도 묶이는 것은 두 칸뿐이다. 실제 서비스에서는 의존 서비스마다 스레드 풀·세마포어·연결 풀 크기를 따로 둔다''',
    7: '''# 하나 보내고 0.2초 쉬면 1초에 5개를 넘지 않는다
```edit /srv/lab/sync.sh
   curl -s "localhost:9100/item?id=$id" | jq -r '"\\(.id) \\(.value)"' >> /srv/lab/out.txt
+  sleep 0.2
 done < /srv/lab/ids.txt
```

time sh /srv/lab/sync.sh
cat /srv/lab/out.txt

# 429 를 받고 Retry-After 만큼 쉬는 것은 사후 대처다. 한도를 알면 보내는 쪽이 미리 속도를 맞춘다(클라이언트 쪽 토큰 버킷·속도 제한기). 여러 프로세스가 같은 한도를 나눠 쓰면 한도를 프로세스 수로 나누거나 공용 카운터(Redis)를 쓴다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    8: dict(file='/srv/lab/hedge.sh', runs=['time sh /srv/lab/hedge.sh t1', 'time sh /srv/lab/hedge.sh f1', 'grep price /var/log/commlab/lab.log'], code=r'''
#!/bin/sh
# 사용: sh /srv/lab/hedge.sh <id>
D=$(mktemp -d)
# ask a 는 가격을 물어 답을 $D/a 에 둔다. 답을 다 받은 뒤에만 $D/a 가 생긴다
ask() { curl -s "localhost:9100/price?id=$id" > $D/$1.part && mv $D/$1.part $D/$1; }
id=$1

ask a &
# 0.3초까지 기다린다. 답이 오면 바로 넘어간다
for i in 1 2 3; do [ -s $D/a ] || sleep 0.1; done
#[ 아직 $D/a 가 없으면 같은 요청을 한 번 더 백그라운드로 보낸다 ([ -s 파일 ] 은 파일이 있고 비어 있지 않은지 본다)
#> 0.3초 안에 답이 온 요청은 여기서 두 번째 요청을 보내지 않는다
[ -s $D/a ] || ask b &
#]
while :; do
  #[ $D/a 와 $D/b 가운데 먼저 생긴 것을 찍고 바로 끝난다
  #> 늦은 쪽은 기다리지 않는다
  #| if [ -s $D/a ]; then cat $D/a; echo; exit 0; fi
  if [ -s $D/a ]; then cat $D/a; echo; exit 0; fi
  if [ -s $D/b ]; then cat $D/b; echo; exit 0; fi
  #]
  sleep 0.05
done
'''),
})

if __name__ == '__main__':
    preview(b)
