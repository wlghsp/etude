import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from comm_lab import L, LOGD, put, setup
# 세트 1671: 서비스 간 통신 단원 184(타임아웃·재시도·멱등성) 네 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-21 Jiho "보강작업 하자 진행 해줘"(단원당 2세트 → 4세트).
# 1653(Retry-After·멱등 키·시도별 제한·지수 백오프), 1659(서킷 브레이커·시간 예산·완전 지터·받는 쪽 중복 제거), 1670(연결 제한·벌크헤드·429·헤지)과 겹치지 않게
#   재시도 예산, 과부하 때 일찍 거절하기(load shedding), 멱등 키 저장소의 진행 중 상태와 만료, 일괄 요청의 부분 실패, 멈춘 전송 끊기(속도 하한)를 다룬다.
# 샌드박스 linux-comm. setup 이 띄우는 실습 서버(/var/tmp/.lab_bg_srv.py, 127.0.0.1:9100)와 Redis 6.0 을 쓴다. 기록 /var/log/commlab/lab.log.
#   /item?id=: /var/tmp/.lab_fail 첫 단어가 down 이면 모두 503, "blip 토큰 id..." 이면 그 토큰에서 그 id 의 첫 요청만 503.
#   POST /batch: 항목마다 ok / 재시도 가능 실패(busy, 처음 한 번) / 재시도 불가 실패(qty 가 1 미만). /admin/reset, /admin/state 는 채점용.
#   /export?mode=steady|stall: 2001바이트 줄을 0.1초마다 보낸다. steady 는 50줄(약 5초), stall 은 5줄 뒤 멈춘다.
# 실제로 확인한 것(curl 7.81): --speed-limit/--speed-time 은 최근 몇 초의 평균 속도로 본다. 10KB 받고 멈춘 전송을
#   --speed-limit 1000 --speed-time 2 로 받으면 2초가 아니라 약 8.2초에 끊긴다(5000 이면 약 4.2초, 20000·1초면 약 1.2초).

DOCS = [{"title": "AWS Builders' Library: 타임아웃, 재시도, 지터를 사용한 백오프", "url": "https://aws.amazon.com/ko/builders-library/timeouts-retries-and-backoff-with-jitter/"},
        {"title": "IETF 초안: The Idempotency-Key HTTP Header Field", "url": "https://datatracker.ietf.org/doc/draft-ietf-httpapi-idempotency-key-header/"},
        {"title": "curl 문서: --speed-limit, --speed-time", "url": "https://curl.se/docs/manpage.html#-Y"}]
NOTE = '이 터미널의 `http://localhost:9100` 은 실습 서버이고, 받은 요청은 `/var/log/commlab/lab.log` 에 한 줄씩 남습니다.'

KILLBG = r'''mkdir -p /run/commlab
for f in /run/commlab/bg-*.pid; do
  [ -f "$f" ] || continue; p=$(cat "$f")
  if kill -0 "$p" 2>/dev/null && grep -q .lab_bg_ /proc/$p/cmdline 2>/dev/null; then pkill -9 -P "$p" 2>/dev/null || true; kill -9 "$p" 2>/dev/null || true; fi
  rm -f "$f"
done
if [ -f /run/commlab/redis.pid ]; then p=$(cat /run/commlab/redis.pid); kill -0 "$p" 2>/dev/null && grep -q redis-server /proc/$p/cmdline 2>/dev/null && kill -9 "$p"; rm -f /run/commlab/redis.pid; sleep 0.2; fi
'''
REDIS = r'''redis-server --daemonize yes --port 6379 --bind 127.0.0.1 --save '' --appendonly no --pidfile /run/commlab/redis.pid --logfile /var/log/commlab/redis.out >/dev/null
i=0; until redis-cli ping 2>/dev/null | grep -q PONG; do i=$((i+1)); [ $i -lt 50 ] || exit 1; sleep 0.1; done
'''

SRV = r'''# 실습 서버(타임아웃·재시도 4). 127.0.0.1:9100
import asyncio, json, time
from collections import Counter
from aiohttp import web

LOG = '/var/log/commlab/lab.log'
st = {'created': Counter(), 'submitted': Counter(), 'busy_seen': set(), 'batches': 0, 'blip_seen': set()}


def log(line):
    with open(LOG, 'a') as f:
        f.write('%.3f %s\n' % (time.time(), line))


def read(path, default):
    try:
        with open(path) as f:
            return f.read()
    except OSError:
        return default


async def item(req):
    i = req.query.get('id', '')
    fail = read('/var/tmp/.lab_fail', '').split()
    if fail[:1] == ['down']:
        log('/item id=%s status=503' % i)
        return web.json_response({'error': 'unavailable'}, status=503)
    if fail[:1] == ['blip'] and i in fail[2:] and (fail[1], i) not in st['blip_seen']:
        st['blip_seen'].add((fail[1], i))
        log('/item id=%s status=503' % i)
        return web.json_response({'error': 'unavailable'}, status=503)
    vals = json.loads(read('/var/tmp/.lab_vals.json', '{}'))
    if i not in vals:
        log('/item id=%s status=404' % i)
        return web.json_response({'error': 'not found'}, status=404)
    log('/item id=%s status=200' % i)
    return web.json_response({'id': i, 'value': vals[i]})


async def batch(req):
    try:
        body = await req.json()
        items = body['items']
        assert isinstance(items, list)
    except Exception:
        log('/batch status=400')
        return web.json_response({'error': 'body must be {"items": [...]}'}, status=400)
    if len(items) > 50:
        log('/batch n=%d status=413' % len(items))
        return web.json_response({'error': 'at most 50 items'}, status=413)
    st['batches'] += 1
    busy = set(read('/var/tmp/.lab_busy', '').split())
    out = []
    for it in items:
        i = str(it.get('id'))
        st['submitted'][i] += 1
        q = it.get('qty')
        if not isinstance(q, int) or q < 1:
            r = {'id': i, 'status': 'error', 'retryable': False, 'error': 'invalid qty'}
        elif i in busy and i not in st['busy_seen']:
            st['busy_seen'].add(i)
            r = {'id': i, 'status': 'error', 'retryable': True, 'error': 'inventory busy, try again'}
        else:
            st['created'][i] += 1
            r = {'id': i, 'status': 'ok'}
        out.append(r)
        log('/batch item id=%s result=%s' % (i, r['status'] if r['status'] == 'ok' else r['error']))
    log('/batch n=%d status=200' % len(items))
    return web.json_response({'results': out})


async def reset(req):
    st.update(created=Counter(), submitted=Counter(), busy_seen=set(), batches=0)
    return web.json_response({'ok': True})


async def state(req):
    return web.json_response({'created': st['created'], 'submitted': st['submitted'], 'batches': st['batches']})


async def export(req):
    mode = req.query.get('mode', 'steady')
    log('/export mode=%s' % mode)
    r = web.StreamResponse(headers={'Content-Type': 'text/csv'})
    await r.prepare(req)
    for k in range(50):
        if mode == 'stall' and k == 5:
            await asyncio.sleep(120)
        await r.write(('row-%05d,' % k + 'x' * 1990 + '\n').encode())
        await asyncio.sleep(0.1)
    await r.write_eof()
    return r


app = web.Application()
app.router.add_get('/item', item)
app.router.add_post('/batch', batch)
app.router.add_post('/admin/reset', reset)
app.router.add_get('/admin/state', state)
app.router.add_get('/export', export)
web.run_app(app, host='127.0.0.1', port=9100, access_log=None, print=lambda *_: None)
'''

START_SRV = KILLBG + put('/var/tmp/.lab_bg_srv.py', SRV) + r'''
: > /var/log/commlab/lab.log
nohup python3 /var/tmp/.lab_bg_srv.py >/var/log/commlab/lab-srv.out 2>&1 &
echo $! > /run/commlab/bg-srv.pid
i=0; until nc -z 127.0.0.1 9100 2>/dev/null; do i=$((i+1)); [ $i -lt 75 ] || { tail -5 /var/log/commlab/lab-srv.out; exit 1; }; sleep 0.2; done
'''


def lab(after='', files=None, redis=False):
    return setup('', files=files, after=START_SRV + (REDIS if redis else '') + after)


b = SetBuilder(1671, '타임아웃·재시도·멱등성 4: 재시도 예산, 진행 중인 멱등 키, 부분 실패, 멈춘 전송',
               '재시도와 멱등성을 실제 운영 규칙으로 다듬습니다. 상대가 완전히 죽었을 때 재시도가 부하를 불리지 않게 한 번 실행의 재시도 수를 묶고(재시도 예산), '
               '같은 멱등 키가 처리 중에 또 오거나 끝난 뒤 또 올 때를 나눠 답하고, 일괄 요청에서 실패한 항목만 골라 다시 보내고, '
               '오래 걸리는 정상 전송과 멈춰 버린 전송을 속도 하한으로 구분해 끊습니다.',
               'linux-comm', '서비스 간 통신', 184, 47, '🧮', DOCS, 1671)
b.use_case = '장애 때 재시도가 상대를 더 무너뜨리거나, 결제 버튼을 두 번 눌러 두 번 빠지거나, 일괄 요청의 일부 실패를 놓치는 사고를 호출하는 쪽에서 막을 수 있어요.'

b.choice('재시도 예산이 막는 것',
         '클라이언트가 실패한 요청을 3번까지 다시 보냅니다. 평소에는 실패가 드물어 문제없지만, 상대 서비스가 완전히 죽자 들어가는 요청이 평소의 4배가 되었습니다. "재시도는 전체 요청의 10% 까지만" 이라는 재시도 예산을 두면 어떻게 되나?',
         '평소의 드문 실패와, 모든 요청이 실패하는 장애 때를 나눠 생각해 보세요.',
         ['평소 실패는 다시 시도하고, 장애 때는 부하가 1.1배에 그친다', '평소에도 재시도를 거의 못 해 일시적 실패가 그대로 사용자에게 간다', '장애 때 재시도를 늘려 상대가 살아나는 순간 바로 성공할 수 있다', '재시도 간격이 자동으로 늘어나 지수 백오프를 쓸 필요가 없어진다'], 0,
         '평소에는 실패가 요청의 1~2% 라 예산 안에서 모두 다시 시도합니다. 상대가 죽어 모든 요청이 실패할 때는 예산이 바닥나 재시도가 요청의 10% 로 묶이므로 부하가 4배가 아니라 1.1배에 그칩니다. '
         '횟수 제한(3번)만으로는 장애 때 부하가 (1+3)배가 됩니다. 예산은 백오프를 대신하지 않고 함께 씁니다.')
b.choice('같은 멱등 키가 처리 중에 또 왔다',
         '결제 API 가 `Idempotency-Key` 로 중복을 막습니다. 첫 요청이 아직 처리 중(카드사 응답 대기)인데 같은 키의 요청이 또 왔습니다. 서버의 알맞은 응답은?',
         '아직 결과가 없으니 "같은 결과를 돌려주기" 는 할 수 없습니다. 그렇다고 새로 처리하면 어떻게 될지 보세요.',
         ['처리하지 않고 409 로 "처리 중" 이라 알려 나중에 묻게 한다', '첫 요청과 따로 한 번 더 결제를 진행하고 두 결과를 모두 저장한다', '첫 요청이 끝날 때까지 연결을 무한히 붙잡아 두었다가 함께 답한다', '키가 이미 있으니 결제가 끝난 것으로 보고 성공 응답을 바로 준다'], 0,
         '진행 중인 키는 "처리 중" 상태로 기록해 두고, 그 사이 같은 키가 오면 처리하지 않고 409 Conflict 같은 응답으로 나중에 다시 시도하게 합니다(IETF Idempotency-Key 초안도 409 를 권합니다). '
         '진행 중 표시에는 짧은 만료를 두어, 처리하던 서버가 죽어도 영영 막히지 않게 합니다. 끝난 뒤에는 저장된 결과를 그대로 돌려줍니다. 결과가 없는데 성공이라 답하면 실패한 결제를 성공으로 알립니다.')
b.choice('과부하 때 다 받아 줄 세우면',
         '주문 서비스는 1초에 100건을 처리할 수 있는데 1초에 150건이 들어옵니다. 부르는 쪽은 모두 2초 기다리다 포기합니다. 서버가 들어온 요청을 모두 줄(큐)에 세워 순서대로 처리하면 몇 분 뒤 어떻게 되고, 어떻게 막나?',
         '줄에서 2초 넘게 기다린 요청을 처리해 주면 그 답을 받을 쪽이 아직 있는지 보세요.',
         ['줄이 끝없이 길어져 거의 모든 응답이 늦는다. 넘치는 요청은 바로 503 으로 거절한다',
          '줄이 길어져도 처리량은 그대로라 1초에 100건은 제시간에 끝난다. 그대로 두면 된다',
          '부르는 쪽이 포기하면 줄도 저절로 짧아져 오래 가지 않는다. 시간 제한만 늘리면 된다',
          '바쁠수록 서버가 처리 속도를 저절로 올려 곧 따라잡는다. 잠시 기다리면 풀린다'], 0,
         '처리량보다 많이 들어오면 줄이 계속 길어지고, 줄에서 2초 넘게 기다린 요청은 처리해도 받을 쪽이 이미 포기했습니다. 서버는 바쁘게 일하는데 제시간에 끝나는 요청(goodput)은 0 에 가까워집니다. '
         '그래서 감당할 만큼만 받고 넘치는 요청은 일찍, 싸게 거절합니다(load shedding, 503 과 `Retry-After`). 받아 준 요청은 제시간에 끝나고, 거절된 쪽은 다른 서버나 나중을 택할 수 있습니다. '
         '부르는 쪽이 포기해도 서버 줄에 들어간 요청은 그대로 남고, 시간 제한을 늘리면 줄만 더 길어집니다.')
b.fill('멈춘 전송만 끊기',
       '큰 파일 내려받기는 정상이라도 몇 분 걸릴 수 있어 전체 시간 제한을 걸기 어렵습니다. 대신 "1초에 5000바이트보다 느린 상태가 2초 넘게 이어지면" 끊으려 합니다. 빈칸을 채우세요.',
       '하나는 "이보다 느리면" 의 기준 속도(바이트/초), 하나는 "이만큼 이어지면" 의 시간(초)입니다.',
       'curl -sf {0} 5000 {1} 2 -o big.csv http://files:8080/export',
       ['--speed-limit', '--speed-time', '--limit-rate', '--max-time', '--connect-timeout', '--keepalive-time'], [0, 1],
       '`--speed-limit`(-Y)은 기준 속도, `--speed-time`(-y)은 그보다 느린 상태가 이어질 시간입니다. 둘을 함께 쓰면 꾸준히 받고 있는 큰 파일은 끝까지 받고, 멈춘 전송만 끊습니다(종료 코드 28). '
       '`--limit-rate` 는 반대로 내 속도를 제한하는 옵션이고, `--max-time` 은 정상인 긴 전송까지 자릅니다. 주의: curl 은 최근 몇 초의 평균 속도로 보므로, 멈춘 순간부터 정확히 2초 뒤에 끊기지는 않습니다.')

# ---- 실습 1: 재시도 예산
VALS = r'''python3 - <<'PY'
import json, random
ids = ['a-%03d' % k for k in random.sample(range(100, 999), 20)]
vals = {i: random.randint(1, 999) for i in ids}
json.dump(vals, open('/var/tmp/.lab_vals.json', 'w'))
open('/srv/lab/ids.txt', 'w').write(''.join(i + '\n' for i in ids))
open('/var/tmp/.lab_ans', 'w').write(''.join('%s %d\n' % (i, vals[i]) for i in ids))
PY
echo down > /var/tmp/.lab_fail
'''
BATCH = '''#!/bin/sh
# 상품 20개의 값을 받아 /srv/lab/out.txt 에 "id 값" 으로 적는다. 끝내 실패하면 "id FAIL".
# 실패하면 3번까지 다시 시도한다.
: > /srv/lab/out.txt
while read -r id; do
  n=0; v=FAIL
  while [ $n -lt 4 ]; do
    if r=$(curl -sf "localhost:9100/item?id=$id"); then v=$(echo "$r" | jq -r .value); break; fi
    n=$((n + 1))
  done
  echo "$id $v" >> /srv/lab/out.txt
done < /srv/lab/ids.txt
'''
RB = ('echo down > /var/tmp/.lab_fail; B=$(wc -l < /var/log/commlab/lab.log); timeout 10 sh /srv/lab/batch.sh >/dev/null 2>&1; '
      '[ "$(tail -n +$((B + 1)) /var/log/commlab/lab.log | grep -c " /item ")" = 22 ] && [ "$(grep -c " FAIL$" /srv/lab/out.txt)" = 20 ]')
RB2 = ('T=t$(date +%s%N | cut -c9-16); echo "blip $T $(shuf -n2 /srv/lab/ids.txt | tr "\\n" " ")" > /var/tmp/.lab_fail; '
       'B=$(wc -l < /var/log/commlab/lab.log); timeout 10 sh /srv/lab/batch.sh >/dev/null 2>&1; '
       '[ "$(tail -n +$((B + 1)) /var/log/commlab/lab.log | grep -c " /item ")" = 22 ] && [ "$(cat /srv/lab/out.txt)" = "$(cat /var/tmp/.lab_ans)" ]')
b.nt('죽은 상대에게 재시도를 쏟지 않게(재시도 예산)',
     NOTE + '\n\n`/srv/lab/batch.sh` 는 상품 20개의 값을 `GET /item?id=` 로 받아 `/srv/lab/out.txt` 에 `id 값`(끝내 실패하면 `id FAIL`)으로 적습니다. '
     '실패하면 id 마다 3번까지 다시 시도해서, 지금처럼 **상대가 완전히 죽으면** 한 번 실행에 요청 80개를 쏟아붓습니다(`lab.log` 에서 세어 보세요).\n\n'
     '재시도 예산을 넣으세요.\n'
     '- 한 id 는 **한 번만** 다시 시도한다(바로 다시 보내도 된다).\n'
     '- 한 번 실행에서 재시도는 모두 합쳐 **2번까지**(처음 시도 20번의 10%). 예산을 다 쓰면 실패한 id 는 다시 시도하지 않고 바로 `FAIL`.\n\n'
     '채점은 두 번 실행합니다. 상대가 죽었을 때는 요청이 22개(20 + 2)인지, 상대가 두 id 에서만 잠깐 실패할 때는 요청 22개로 20개 값을 모두 받는지 봅니다.',
     '실행 전체에서 쓴 재시도 수를 변수 하나로 세세요. `while read` 안에서 바꾼 변수는 파이프 없이 `< 파일` 로 읽으면 루프 밖에서도 남습니다.',
     "cat > /srv/lab/batch.sh <<'EOF'\n#!/bin/sh\n: > /srv/lab/out.txt\nbudget=2      # 처음 시도 20번의 10%\n"
     'while read -r id; do\n  v=FAIL\n  if r=$(curl -sf "localhost:9100/item?id=$id"); then v=$(echo "$r" | jq -r .value)\n'
     '  elif [ $budget -gt 0 ]; then\n    budget=$((budget - 1))\n    r=$(curl -sf "localhost:9100/item?id=$id") && v=$(echo "$r" | jq -r .value)\n  fi\n'
     '  echo "$id $v" >> /srv/lab/out.txt\ndone < /srv/lab/ids.txt\nEOF\n'
     'sh /srv/lab/batch.sh; grep -c " /item " /var/log/commlab/lab.log      # 22\n\n'
     '# 횟수 제한만 있으면 장애 때 부하가 (1 + 재시도 수)배가 된다. 예산은 "재시도 / 전체 요청" 비율로 묶어 장애 때 1.1배에 그치게 한다. '
     '여러 요청에 걸친 예산은 토큰 버킷(성공마다 0.1개 쌓고 재시도마다 1개 씀)으로 구현하기도 한다',
     lab(VALS, files={f'{L}/batch.sh': BATCH}),
     [chk('상대가 죽었을 때 한 번 실행에 요청이 22개뿐이다', RB),
      chk('잠깐 실패한 두 id 는 다시 시도해 20개를 모두 받는다', RB2)])

# ---- 실습 2: 멱등 키의 진행 중 상태와 만료
HANDLE = '''#!/bin/sh
# 사용: sh /srv/lab/handle.sh <멱등 키> <금액>
# 결제 요청 하나를 처리하고 결과를 한 줄 찍는다. 결제(카드사 호출)는 1초 걸린다.
tx=tx-$(od -An -N4 -tx1 /dev/urandom | tr -d ' ')
sleep 1
echo "$(date +%s) key=$1 amount=$2 $tx" >> /var/log/commlab/charges.log
echo "charged $2 $tx"
'''
IK = ('K=k$(date +%s%N | cut -c9-16); : > /var/tmp/.ik_a; '
      '(timeout 5 sh /srv/lab/handle.sh $K 700 > /var/tmp/.ik_a 2>/dev/null) & sleep 0.3; '
      'timeout 5 sh /srv/lab/handle.sh $K 700 > /var/tmp/.ik_b 2>/dev/null; RB=$?; '
      'V=$(redis-cli --raw GET idem:$K); TL=$(redis-cli TTL idem:$K); wait; '
      '[ "$RB" = 1 ] && [ "$(cat /var/tmp/.ik_b)" = "409 in progress" ] && [ "$V" = processing ] && [ "$TL" -ge 1 ] && [ "$TL" -le 30 ] && '
      'grep -q "^charged 700 tx-" /var/tmp/.ik_a && [ "$(grep -c " key=$K " /var/log/commlab/charges.log)" = 1 ] && echo $K > /var/tmp/.ik_k')
IK2 = ('K=$(cat /var/tmp/.ik_k); timeout 5 sh /srv/lab/handle.sh $K 700 > /var/tmp/.ik_c 2>/dev/null; RC=$?; TL=$(redis-cli TTL idem:$K); '
       '[ "$RC" = 0 ] && [ "$(cat /var/tmp/.ik_c)" = "$(cat /var/tmp/.ik_a)" ] && [ "$(redis-cli --raw GET idem:$K)" = "$(cat /var/tmp/.ik_a)" ] && '
       '[ "$TL" -gt 3600 ] && [ "$TL" -le 86400 ] && [ "$(grep -c " key=$K " /var/log/commlab/charges.log)" = 1 ]')
b.nt('처리 중인 멱등 키와 끝난 멱등 키 나눠 답하기',
     '이 터미널에는 Redis(`redis-cli`)가 떠 있습니다. `/srv/lab/handle.sh <멱등 키> <금액>` 은 결제 요청 하나를 처리합니다(1초 걸림, 결제 기록 `/var/log/commlab/charges.log`). '
     '지금은 같은 키로 두 번 오면 **두 번 결제**합니다.\n\n'
     'Redis 키 `idem:<멱등 키>` 를 써서 고치세요.\n'
     '- **처음 온 키**: 결제 전에 값 `processing`, **30초 만료**로 "처리 중" 을 원자적으로 기록한다. 결제가 끝나면 결과 줄(`charged 금액 tx-...`)을 같은 키에 저장하고 만료를 **86400초**로 바꾼 뒤 그 줄을 찍는다.\n'
     '- **처리 중인 키**로 또 오면: 결제하지 않고 `409 in progress` 를 찍고 종료 코드 1.\n'
     '- **끝난 키**로 또 오면: 결제하지 않고 저장된 결과 줄을 그대로 찍고 종료 코드 0.\n\n'
     '채점은 새 키로 두 요청을 0.3초 간격으로 동시에 보내고, 끝난 뒤 한 번 더 보내 응답·종료 코드·Redis 값과 만료·결제 기록을 봅니다.',
     'Redis `SET` 에는 "키가 없을 때만 쓰기"(`NX`)와 "몇 초 뒤 만료"(`EX`) 옵션이 있습니다. 남은 만료는 `TTL` 로 볼 수 있습니다.',
     "cat > /srv/lab/handle.sh <<'EOF'\n#!/bin/sh\nK=idem:$1\n"
     'if [ "$(redis-cli SET $K processing NX EX 30)" != OK ]; then\n'
     '  v=$(redis-cli --raw GET $K)\n  if [ "$v" = processing ]; then echo "409 in progress"; exit 1; fi\n  echo "$v"; exit 0\nfi\n'
     "tx=tx-$(od -An -N4 -tx1 /dev/urandom | tr -d ' ')\nsleep 1\n"
     'echo "$(date +%s) key=$1 amount=$2 $tx" >> /var/log/commlab/charges.log\nr="charged $2 $tx"\n'
     'redis-cli SET $K "$r" EX 86400 >/dev/null\necho "$r"\nEOF\n'
     'sh /srv/lab/handle.sh k1 500 & sleep 0.2; sh /srv/lab/handle.sh k1 500; wait; sh /srv/lab/handle.sh k1 500\n\n'
     '# 멱등 키를 "있다/없다" 로만 보면 결과가 아직 없는 처리 중에 온 같은 키를 다룰 수 없다. 그래서 키에 "처리 중" 과 "끝남(결과)" 두 상태를 두고, 처리 중이면 409 로 돌려보낸다. '
     '진행 중 표시에는 짧은 만료(30초)를 두어 처리하던 서버가 죽어도 키가 영영 막히지 않게 하고, 끝난 결과는 클라이언트가 다시 시도할 만한 기간(보통 24시간) 동안 보관한다. 두 상태의 만료가 다르다는 것이 핵심이다',
     lab(files={f'{L}/handle.sh': HANDLE}, redis=True),
     [chk('처리 중에 온 같은 키는 409 로 답하고 결제하지 않는다', IK),
      chk('끝난 키에는 저장된 결과를 돌려주고 24시간 보관한다', IK2)])

# ---- 실습 3: 일괄 요청의 부분 실패
ITEMS = r'''python3 - <<'PY'
import json, random
ids = ['o-%03d' % k for k in random.sample(range(100, 999), 12)]
idx = list(range(12)); random.shuffle(idx)
bad = sorted(idx[:2]); busy = sorted(idx[2:5])
items = []
for k, i in enumerate(ids):
    q = random.choice([0, -1]) if k in bad else random.randint(1, 5)
    items.append({'id': i, 'sku': 'sku-%d' % random.randint(10, 99), 'qty': q})
json.dump({'items': items}, open('/srv/lab/items.json', 'w'), indent=1)
open('/var/tmp/.lab_busy', 'w').write(' '.join(ids[k] for k in busy))
good = [ids[k] for k in range(12) if k not in bad]
open('/var/tmp/.lab_created', 'w').write(' '.join(sorted('%s=1' % i for i in good)))
sub = {i: 1 for i in ids}
for k in busy: sub[ids[k]] = 2
open('/var/tmp/.lab_sub', 'w').write(' '.join(sorted('%s=%d' % (i, n) for i, n in sub.items())))
open('/var/tmp/.lab_rej', 'w').write(''.join(ids[k] + '\n' for k in bad))
PY
'''
SEND = '''#!/bin/sh
# /srv/lab/items.json 의 주문 항목들을 일괄 API(POST /batch)로 보낸다.
curl -s -X POST localhost:9100/batch -H 'Content-Type: application/json' -d @/srv/lab/items.json > /srv/lab/resp.json
echo "sent $(jq '.items | length' /srv/lab/items.json) items: HTTP 200"
'''
JQKV = '| to_entries | map("\\(.key)=\\(.value)") | sort | join(" ")'
PF = ('curl -s -X POST localhost:9100/admin/reset >/dev/null; rm -f /srv/lab/rejected.txt; timeout 10 sh /srv/lab/send.sh >/dev/null 2>&1; '
      'curl -s localhost:9100/admin/state > /var/tmp/.pf_st; '
      f'[ "$(jq -r \'.created {JQKV}\' /var/tmp/.pf_st)" = "$(cat /var/tmp/.lab_created)" ] && '
      f'[ "$(jq -r \'.submitted {JQKV}\' /var/tmp/.pf_st)" = "$(cat /var/tmp/.lab_sub)" ] && '
      '[ "$(jq -r .batches /var/tmp/.pf_st)" -le 3 ]')
PF2 = '[ -s /srv/lab/rejected.txt ] && [ "$(cat /srv/lab/rejected.txt)" = "$(cat /var/tmp/.lab_rej)" ]'
b.nt('일괄 요청에서 실패한 항목만 골라 다시 보내기',
     NOTE + '\n\n`POST /batch` 는 주문 항목 여러 개(`{"items": [{"id", "sku", "qty"}, ...]}`, 한 번에 50개까지)를 받아 **HTTP 200** 과 함께 항목별 결과를 돌려줍니다.\n'
     '```\n{"results": [{"id": "o-101", "status": "ok"},\n             {"id": "o-102", "status": "error", "retryable": true,  "error": "inventory busy, try again"},\n'
     '             {"id": "o-103", "status": "error", "retryable": false, "error": "invalid qty"}]}\n```\n'
     '`/srv/lab/send.sh` 는 `/srv/lab/items.json` 을 보내고 200 이면 모두 성공한 줄 압니다. 고치세요.\n'
     '- `retryable: true` 인 항목**만** 모아 0.5초 뒤 다시 일괄로 보낸다. 이미 성공한 항목·재시도 불가 항목은 다시 보내지 않는다(다시 보내면 주문이 두 번 생긴다). 일괄 요청은 모두 합쳐 3번까지.\n'
     '- 재시도 불가 항목의 id 를 `/srv/lab/rejected.txt` 에 `items.json` 순서대로 한 줄씩 적는다.\n\n'
     '채점은 서버의 처리 기록을 지우고(`POST /admin/reset`) `send.sh` 를 실행한 뒤, 항목별로 몇 번 보냈고 몇 번 만들어졌는지(`GET /admin/state`)와 `rejected.txt` 를 봅니다. '
     '직접 시험할 때도 그 전에 `curl -X POST localhost:9100/admin/reset` 을 하세요.',
     'jq 로 응답에서 `retryable == true` 인 id 를 뽑고, `items.json` 에서 그 id 의 항목만 골라 `{"items": [...]}` 를 다시 만드세요. 예: `jq --argjson ids \'["o-1"]\' \'{items: [.items[] | select(.id as $i | $ids | index($i))]}\'`.',
     "cat > /srv/lab/send.sh <<'EOF'\n#!/bin/sh\ncp /srv/lab/items.json /tmp/todo.json; : > /tmp/rej\n"
     'for round in 1 2 3; do\n'
     "  curl -s -X POST localhost:9100/batch -H 'Content-Type: application/json' -d @/tmp/todo.json > /tmp/resp.json\n"
     "  jq -r '.results[] | select(.status == \"error\" and .retryable == false) | .id' /tmp/resp.json >> /tmp/rej\n"
     "  retry=$(jq -c '[.results[] | select(.status == \"error\" and .retryable == true) | .id]' /tmp/resp.json)\n"
     '  [ "$retry" = "[]" ] && break\n'
     "  jq --argjson ids \"$retry\" '{items: [.items[] | select(.id as $i | $ids | index($i))]}' /tmp/todo.json > /tmp/next.json && mv /tmp/next.json /tmp/todo.json\n"
     '  sleep 0.5\ndone\n'
     "jq -r '.items[].id' /srv/lab/items.json | grep -Fx -f /tmp/rej > /srv/lab/rejected.txt\nEOF\n"
     'curl -s -X POST localhost:9100/admin/reset; sh /srv/lab/send.sh; cat /srv/lab/rejected.txt; curl -s localhost:9100/admin/state\n\n'
     '# 일괄 API 는 HTTP 200 이어도 일부가 실패할 수 있다(207 Multi-Status 를 쓰는 API 도 있다). 항목별 결과를 보고, 다시 보내도 안전한 실패만 다시 보낸다. '
     '항목마다 멱등 키(여기서는 id)를 서버가 확인하면 실수로 다시 보내도 중복이 생기지 않는다',
     lab(ITEMS, files={f'{L}/send.sh': SEND}),
     [chk('재시도 가능한 항목만 다시 보내 주문이 항목마다 한 번씩 생겼다', PF),
      chk('재시도 불가 항목을 rejected.txt 에 적었다', PF2)])

# ---- 실습 4: 멈춘 전송 끊기
DL = '''#!/bin/sh
# 사용: sh /srv/lab/download.sh <URL> <저장할 파일>
# 내보내기 파일을 내려받는다. 크기에 따라 몇 초에서 몇 분까지 걸린다.
curl -sf "$1" -o "$2"
'''
EXP_SZ = 50 * 2001
DL1 = ('rm -f /tmp/ok.csv; timeout 9 sh /srv/lab/download.sh "http://localhost:9100/export?mode=steady" /tmp/ok.csv >/dev/null 2>&1; RC=$?; '
       f'[ $RC = 0 ] && [ "$(wc -c < /tmp/ok.csv)" = {EXP_SZ} ] && [ "$(tail -1 /tmp/ok.csv | cut -c1-9)" = row-00049 ]')
DL2 = ('rm -f /tmp/st.csv; S=$(date +%s%N); timeout 7 sh /srv/lab/download.sh "http://localhost:9100/export?mode=stall" /tmp/st.csv >/dev/null 2>&1; RC=$?; E=$(date +%s%N); '
       '[ $RC != 0 ] && [ $RC != 124 ] && [ $(( (E - S) / 1000000 )) -lt 5000 ] && [ ! -e /tmp/st.csv ]')
b.nt('오래 걸리는 정상 전송은 받고 멈춘 전송만 끊기',
     NOTE + '\n\n`/srv/lab/download.sh <URL> <파일>` 은 내보내기 파일을 내려받는데, 시간 제한이 없어 **전송이 멈추면 끝없이 기다립니다**. 시험용 주소:\n'
     '- `http://localhost:9100/export?mode=steady`: 0.1초마다 2KB 씩 꾸준히 와서 약 5초에 끝나는 정상 전송\n'
     '- `http://localhost:9100/export?mode=stall`: 처음 0.5초 동안 10KB 를 보내고 멈춤\n\n'
     '`download.sh` 를 고치세요.\n- 꾸준히 오는 전송은 **5초가 넘게 걸려도** 끝까지 받는다(실제 파일은 몇 분 걸리므로 전체 시간 제한으로 자르면 안 된다).\n'
     '- 멈춘 전송은 시작부터 **5초 안에** 끊고 0 이 아닌 코드로 끝난다.\n- 실패하면 받다 만 파일을 남기지 않는다(성공했을 때만 그 이름의 파일이 생긴다).\n\n'
     '채점은 두 주소로 실행해 종료 코드, 걸린 시간, 파일을 봅니다.',
     'curl 에는 "몇 바이트/초보다 느린 상태가 몇 초 이어지면 끊기" 옵션 한 쌍이 있습니다. curl 은 최근 몇 초의 평균 속도로 판단하니 직접 시간을 재 보며 값을 고르세요. 임시 파일로 받고 성공하면 `mv` 하세요.',
     "cat > /srv/lab/download.sh <<'EOF'\n#!/bin/sh\n"
     'curl -sf --speed-limit 5000 --speed-time 2 "$1" -o "$2.part" && mv "$2.part" "$2" || { rm -f "$2.part"; exit 1; }\nEOF\n'
     'sh /srv/lab/download.sh "http://localhost:9100/export?mode=stall" /tmp/a.csv; echo "rc=$?"; ls /tmp/a.csv\n\n'
     '# 전체 시간 제한(-m)은 큰 정상 전송까지 자른다. "느린 상태가 이어지는 시간" 으로 보면 멈춘 전송만 끊는다. '
     'curl 은 최근 몇 초의 평균 속도를 보므로 멈춘 직후 바로 끊기지는 않는다(여기서는 약 4.2초). 끊긴 뒤에는 `-C -` 로 이어 받을 수 있다',
     lab(files={f'{L}/download.sh': DL}),
     [chk('5초 걸리는 정상 전송은 끝까지 받는다', DL1),
      chk('멈춘 전송은 5초 안에 끊고 파일을 남기지 않는다', DL2)])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: '''# 한 번 실행하는 동안 쓸 수 있는 재시도 수를 루프 밖에 둔다
```edit /srv/lab/batch.sh
 : > /srv/lab/out.txt
+budget=2
 while read -r id; do
```

# id 마다 두 번까지만 시도한다. 두 번째 시도를 하려면 예산에서 하나를 쓰고, 예산이 없으면 그만둔다
```edit /srv/lab/batch.sh
   n=0; v=FAIL
-  while [ $n -lt 4 ]; do
+  while [ $n -lt 2 ]; do
     if r=$(curl -sf "localhost:9100/item?id=$id"); then v=$(echo "$r" | jq -r .value); break; fi
     n=$((n + 1))
+    [ $budget -gt 0 ] || break
+    [ $n -lt 2 ] && budget=$((budget - 1))
   done
```

sh /srv/lab/batch.sh
grep -c " /item " /var/log/commlab/lab.log      # 22

# 횟수 제한만 있으면 장애 때 부하가 (1 + 재시도 수)배가 된다. 예산은 "재시도 / 전체 요청" 비율로 묶어 장애 때 1.1배에 그치게 한다. 여러 요청에 걸친 예산은 토큰 버킷(성공마다 0.1개 쌓고 재시도마다 1개 씀)으로 구현하기도 한다''',
    6: '''# 처음 온 키면 processing 을 적고 지나간다(NX). 이미 있으면 값을 보고 처리 중인지 끝났는지 가른다
```edit /srv/lab/handle.sh
+K=idem:$1
+if [ "$(redis-cli SET $K processing NX EX 30)" != OK ]; then
+  v=$(redis-cli --raw GET $K)
+  if [ "$v" = processing ]; then echo "409 in progress"; exit 1; fi
+  echo "$v"
+  exit 0
+fi
 tx=tx-$(od -An -N4 -tx1 /dev/urandom | tr -d ' ')
```

# 결제가 끝나면 결과 줄을 같은 키에 하루 동안 남긴다
```edit /srv/lab/handle.sh
-echo "charged $2 $tx"
+redis-cli SET $K "charged $2 $tx" EX 86400 >/dev/null
+echo "charged $2 $tx"
```

sh /srv/lab/handle.sh k1 500 &
sleep 0.2; sh /srv/lab/handle.sh k1 500     # 409 in progress
sleep 1; sh /srv/lab/handle.sh k1 500       # 저장된 결과가 그대로 나온다

# 멱등 키를 "있다/없다" 로만 보면 결과가 아직 없는 처리 중에 온 같은 키를 다룰 수 없다. 그래서 키에 "처리 중" 과 "끝남(결과)" 두 상태를 두고, 처리 중이면 409 로 돌려보낸다. 진행 중 표시에는 짧은 만료(30초)를 두어 처리하던 서버가 죽어도 키가 영영 막히지 않게 하고, 끝난 결과는 클라이언트가 다시 시도할 만한 기간(보통 24시간) 동안 보관한다. 두 상태의 만료가 다르다는 것이 핵심이다''',
    8: '''# 속도가 2초 동안 초당 5000바이트보다 느리면 끊는다. 다 받은 뒤에만 제 이름으로 바꾸고, 실패하면 지운다
```edit /srv/lab/download.sh
-curl -sf "$1" -o "$2"
+if curl -sf --speed-limit 5000 --speed-time 2 "$1" -o "$2.part"; then
+  mv "$2.part" "$2"
+else
+  rm -f "$2.part"
+  exit 1
+fi
```

time sh /srv/lab/download.sh "http://localhost:9100/export?mode=stall" /tmp/a.csv
time sh /srv/lab/download.sh "http://localhost:9100/export?mode=steady" /tmp/b.csv
ls -l /tmp/*.csv

# 전체 시간 제한(-m)은 큰 정상 전송까지 자른다. "느린 상태가 이어지는 시간" 으로 보면 멈춘 전송만 끊는다. curl 은 최근 몇 초의 평균 속도를 보므로 멈춘 직후 바로 끊기지는 않는다(여기서는 약 4.2초). 끊긴 뒤에는 `-C -` 로 이어 받을 수 있다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    7: dict(file='/srv/lab/send.sh', runs=['curl -s -X POST localhost:9100/admin/reset', 'sh /srv/lab/send.sh', 'cat /srv/lab/rejected.txt', 'curl -s localhost:9100/admin/state'], code=r'''
#!/bin/sh
# /srv/lab/items.json 의 주문 항목들을 일괄 API(POST /batch)로 보낸다.
cp /srv/lab/items.json /tmp/todo.json      # 이번에 보낼 본문
: > /tmp/rejected
for round in 1 2 3; do
  curl -s -X POST localhost:9100/batch -H 'Content-Type: application/json' -d @/tmp/todo.json > /srv/lab/resp.json
  #[ 다시 보내도 안 되는 항목(retryable 이 false)의 id 를 /tmp/rejected 끝에 붙인다 (jq -r '.results[] | select(조건) | .id')
  #> 성공한 항목에는 retryable 이 없어 이 조건에 걸리지 않는다
  jq -r '.results[] | select(.retryable == false) | .id' /srv/lab/resp.json >> /tmp/rejected
  #]
  #[ 다시 보낼 항목(retryable 이 true)의 id 를 목록 하나로 retry 에 담는다 (jq -c '[ ... ]')
  #> 성공한 항목을 다시 보내면 주문이 두 번 생기니 이 항목만 고른다
  #| retry='[]'
  retry=$(jq -c '[.results[] | select(.retryable == true) | .id]' /srv/lab/resp.json)
  #]
  [ "$retry" = "[]" ] && break
  # retry 에 든 id 의 항목만 남겨 다음에 보낼 본문을 만든다
  jq --argjson retry "$retry" '.items |= map(select(.id | IN($retry[])))' /tmp/todo.json > /tmp/next.json
  mv /tmp/next.json /tmp/todo.json
  sleep 0.5
done
# items.json 에 적힌 순서대로 적는다
jq -r '.items[].id' /srv/lab/items.json | grep -Fx -f /tmp/rejected > /srv/lab/rejected.txt
'''),
})

if __name__ == '__main__':
    preview(b)
