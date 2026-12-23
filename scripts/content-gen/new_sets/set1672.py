import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from comm_lab import L, LOGD, put, setup
# 세트 1672: 서비스 간 통신 단원 185(통신 방식 고르기) 세 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-21 Jiho "보강작업 하자 진행 해줘"(단원당 2세트 → 4세트).
# 1655(HTTP/3·상황별 선택·포트 너머 프로토콜), 1661(병렬 호출·스트리밍 한 번·JSON 대 protobuf)과 겹치지 않게,
#   바깥에서 오는 웹훅을 받는 쪽(서명 검증, 재생 공격·중복 막기)과 호출 모양을 바꿔 비용 줄이기(일괄 API, 필요한 필드만)를 다룬다.
#   웹훅 중복 처리는 다른 분야(860)에서 개념으로 다뤘고, 여기서는 서명 머리글을 직접 검증한다.
# 샌드박스 linux-comm. setup 이 띄우는 실습 서버(/var/tmp/.lab_bg_srv.py, 127.0.0.1:9200). 기록 /var/log/commlab/lab.log.
#   POST /webhook: 받은 본문을 파일로 두고 `sh /srv/lab/verify.sh <본문 파일> <X-Signature 값>` 을 불러 종료 코드 0 → 200 처리, 2 → 200 중복(처리 안 함), 그 밖 → 401.
#   서명 머리글 꼴은 `t=<유닉스 초>,v1=<HMAC-SHA256(비밀, "t.본문") 16진수>`(Stripe 방식). 비밀 /srv/lab/webhook.secret.
#   GET /price?sku= (0.04초), POST /prices {"skus": [...]}(50개까지, 0.06초), GET /orders/<id>?fields=a,b(필드 고르기). 응답 바이트 수를 기록한다.
# 실제로 확인한 것: openssl dgst -sha256 -hmac 키 -r 은 "16진수 *stdin" 을 찍는다(3.0.2).

DOCS = [{"title": "Stripe 문서: Check the webhook signatures", "url": "https://docs.stripe.com/webhooks#verify-events"},
        {"title": "GitHub 문서: Validating webhook deliveries", "url": "https://docs.github.com/en/webhooks/using-webhooks/validating-webhook-deliveries"},
        {"title": "JSON:API: Sparse Fieldsets", "url": "https://jsonapi.org/format/#fetching-sparse-fieldsets"}]
NOTE = '이 터미널의 `http://localhost:9200` 은 실습 서버이고, 받은 요청은 `/var/log/commlab/lab.log` 에 한 줄씩 남습니다.'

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

SRV = r'''# 실습 서버(통신 방식 고르기 3). 127.0.0.1:9200
import asyncio, hashlib, json, os, tempfile, time
from aiohttp import web

LOG = '/var/log/commlab/lab.log'


def log(line):
    with open(LOG, 'a') as f:
        f.write('%.3f %s\n' % (time.time(), line))


def price_of(sku):
    return (int(hashlib.sha256(('p' + sku).encode()).hexdigest()[:6], 16) % 900 + 100) * 10


async def index(req):
    return web.json_response({'service': 'lab-9200', 'endpoints': {
        'POST /webhook': 'X-Signature: t=<unix>,v1=<hex>',
        'GET /price?sku=': 'one price',
        'POST /prices': '{"skus": [...]} -> {"prices": {...}}, max 50 skus',
        'GET /orders/<id>': 'full order. ?fields=id,status,... returns only those top-level fields'}})


async def webhook(req):
    body = await req.read()
    sig = req.headers.get('X-Signature', '')
    try:
        eid = json.loads(body).get('id', '-')
    except Exception:
        eid = '-'
    fd, path = tempfile.mkstemp(prefix='wh-', suffix='.body')
    os.write(fd, body); os.close(fd)
    try:
        p = await asyncio.create_subprocess_exec('timeout', '5', 'sh', '/srv/lab/verify.sh', path, sig)
        rc = await p.wait()
    finally:
        os.unlink(path)
    if rc == 0:
        with open('/var/log/commlab/processed.log', 'a') as f:
            f.write(eid + '\n')
        log('/webhook id=%s result=accepted status=200' % eid)
        return web.json_response({'ok': True})
    if rc == 2:
        log('/webhook id=%s result=duplicate status=200' % eid)
        return web.json_response({'ok': True, 'duplicate': True})
    log('/webhook id=%s result=rejected status=401' % eid)
    return web.json_response({'error': 'bad signature'}, status=401)


async def price(req):
    s = req.query.get('sku', '')
    await asyncio.sleep(0.04)
    body = json.dumps({'sku': s, 'price': price_of(s)})
    log('GET /price sku=%s bytes=%d' % (s, len(body)))
    return web.Response(text=body, content_type='application/json')


async def prices(req):
    try:
        skus = (await req.json())['skus']
        assert isinstance(skus, list)
    except Exception:
        log('POST /prices status=400')
        return web.json_response({'error': 'body must be {"skus": [...]}'}, status=400)
    if len(skus) > 50:
        log('POST /prices n=%d status=413' % len(skus))
        return web.json_response({'error': 'at most 50 skus'}, status=413)
    await asyncio.sleep(0.06)
    body = json.dumps({'prices': {s: price_of(s) for s in skus}})
    log('POST /prices n=%d status=200 bytes=%d' % (len(skus), len(body)))
    return web.Response(text=body, content_type='application/json')


async def order(req):
    oid = req.match_info['id']
    try:
        orders = json.load(open('/var/tmp/.lab_orders.json'))
    except (OSError, ValueError):
        orders = {}
    if oid not in orders:
        log('GET /orders/%s status=404 bytes=0' % oid)
        return web.json_response({'error': 'not found'}, status=404)
    o = orders[oid]
    f = req.query.get('fields')
    if f:
        o = {k: o[k] for k in f.split(',') if k in o}
    body = json.dumps(o)
    log('GET /orders/%s fields=%s status=200 bytes=%d' % (oid, f or '-', len(body)))
    return web.Response(text=body, content_type='application/json')


app = web.Application()
app.router.add_get('/', index)
app.router.add_post('/webhook', webhook)
app.router.add_get('/price', price)
app.router.add_post('/prices', prices)
app.router.add_get('/orders/{id}', order)
web.run_app(app, host='127.0.0.1', port=9200, access_log=None, print=lambda *_: None)
'''

START_SRV = KILLBG + put('/var/tmp/.lab_bg_srv.py', SRV) + r'''
: > /var/log/commlab/lab.log; : > /var/log/commlab/processed.log
nohup python3 /var/tmp/.lab_bg_srv.py >/var/log/commlab/lab-srv.out 2>&1 &
echo $! > /run/commlab/bg-srv.pid
i=0; until nc -z 127.0.0.1 9200 2>/dev/null; do i=$((i+1)); [ $i -lt 75 ] || { tail -5 /var/log/commlab/lab-srv.out; exit 1; }; sleep 0.2; done
'''
SECRET = 'od -An -N16 -tx1 /dev/urandom | tr -d " \\n" > /srv/lab/webhook.secret\n'


def lab(after='', files=None, redis=False):
    return setup('', files=files, after=START_SRV + (REDIS if redis else '') + after)


b = SetBuilder(1672, '통신 방식 고르기 3: 웹훅 서명 검증, 재생 공격 막기, 일괄 API, 필요한 필드만',
               '바깥 서비스가 우리에게 알려 오는 웹훅과, 우리가 남의 API 를 부르는 모양을 다룹니다. 웹훅은 서명을 검증해 위조를 막고, '
               '시각과 이벤트 id 로 가로챈 요청의 재생과 재전송 중복을 막습니다. 부르는 쪽에서는 하나씩 부르던 호출을 일괄 API 로 묶어 왕복을 줄이고, '
               '필요한 필드만 받아 전송량을 줄입니다.',
               'linux-comm', '서비스 간 통신', 185, 56, '🪝', DOCS, 1672)
b.use_case = '결제사·깃허브 같은 외부 서비스의 웹훅을 안전하게 받고, 느리고 무거운 API 호출을 묶고 줄여 화면 응답 시간을 당길 수 있어요.'

b.choice('서명은 어느 본문으로 계산하나',
         '결제사가 웹훅 본문의 HMAC 서명을 머리글로 보냅니다. 받는 서버가 본문을 JSON 으로 파싱한 뒤 다시 문자열로 만들어(`json.dumps`) 서명을 계산했더니, 진짜 결제사 요청도 자주 서명이 틀립니다. 왜 그런가?',
         '서명은 바이트 단위로 계산됩니다. 파싱했다가 다시 만든 문자열이 받은 바이트와 똑같을지 보세요.',
         ['다시 만든 문자열은 공백·키 순서가 달라 받은 바이트와 다르다', 'HMAC 은 JSON 본문에는 쓸 수 없고 폼 데이터에만 쓸 수 있다', '결제사가 보낸 서명 머리글은 받는 쪽에서 미리 디코딩해야 한다', '본문이 1KB 를 넘으면 HMAC 계산 결과가 매번 달라지기 때문이다'], 0,
         '서명은 보낸 쪽이 보낸 **원래 바이트**로 계산했습니다. 파싱 후 다시 만든 문자열은 공백·키 순서·유니코드 표기가 달라 바이트가 바뀝니다. '
         '서명 검증은 받은 그대로의 본문(raw body)으로 먼저 하고, 통과한 뒤에 파싱합니다. 비교는 비교 시간으로 서명이 새지 않게 상수 시간 비교(`hmac.compare_digest`)를 씁니다.')
b.choice('서명만 확인하면 남는 위험',
         '웹훅 서명 검증을 넣었습니다. 그런데 누군가 지난주에 오간 진짜 "결제 완료" 웹훅 요청 하나를 가로채 두었다가 그대로 다시 보냈습니다. 어떻게 되나?',
         '가로챈 요청의 본문과 서명은 진짜 결제사가 만든 것 그대로입니다.',
         ['서명이 맞으니 통과한다. 그래서 시각과 id 도 함께 본다', '서명은 한 번 쓰이면 저절로 무효가 되어 바로 거절된다', '비밀 키가 매주 자동으로 바뀌어 지난주 서명은 틀리게 된다', 'HTTPS 를 쓰면 가로챈 요청은 다시 보낼 수 없어 안전하다'], 0,
         '서명은 "결제사가 만든 내용" 임만 증명할 뿐 "지금 처음 보낸 것" 인지는 모릅니다(재생 공격). 그래서 서명에 시각(`t`)을 넣고 몇 분 넘게 지난 것은 거절하고, '
         '이벤트 id 를 기록해 같은 id 는 다시 처리하지 않습니다. 이 기록은 결제사의 정상 재전송 중복도 함께 거릅니다.')
b.choice('화면 하나가 API 여섯 개를 부른다',
         '모바일 앱 홈 화면이 사용자·알림·추천·쿠폰·장바구니·배너 API 여섯 개를 차례로 부르고, 받은 응답의 80% 는 쓰지 않습니다. 모바일 망이라 왕복 한 번이 비쌉니다. 가장 알맞은 개선은?',
         '왕복 수와 받는 양을 함께 줄이려면 누가 무엇을 묶어야 할지 보세요.',
         ['화면용 BFF 가 서버에서 여섯 곳을 불러 필요한 필드만 묶어 준다', '앱이 여섯 API 를 그대로 두고 응답을 오래 캐시해 덜 부르게 한다', '여섯 API 를 하나로 합쳐 모든 필드를 담은 큰 응답 하나를 돌려준다', '여섯 호출을 HTTP/1.1 연결 여섯 개로 나눠 동시에 보내게 한다'], 0,
         'BFF(Backend for Frontend)는 화면 하나에 필요한 것을 서버 쪽 빠른 망에서 모아, 그 화면에 맞는 모양과 필드만 한 번에 돌려줍니다. 왕복이 한 번이 되고 받는 양도 줍니다. '
         '모든 필드를 합친 큰 API 는 과다 조회를 키우고, 캐시는 최신성을 잃으며, 동시에 보내도 받는 양은 그대로입니다.')
b.fill('웹훅 서명 계산하기',
       '서명 머리글이 `t=1767225600,v1=<16진수>` 일 때, 받은 본문 파일 `body.json` 과 비밀 키로 기대 서명을 계산합니다. 빈칸을 채우세요.',
       '해시 종류를 고르는 옵션과, 키를 주어 HMAC 으로 계산하게 하는 옵션입니다.',
       'printf \'%s.%s\' "$t" "$(cat body.json)" | openssl dgst {0} {1} "$(cat webhook.secret)" -r | cut -d" " -f1',
       ['-sha256', '-hmac', '-md5', '-sign', '-verify', '-binary'], [0, 1],
       '`openssl dgst -sha256 -hmac 키` 는 HMAC-SHA256 을 계산하고, `-r` 은 `16진수 *stdin` 꼴로 찍어 `cut` 으로 값만 뽑기 쉽습니다. '
       '서명할 문자열에 시각을 함께 넣어(`t.본문`) 시각을 바꿔치기하지 못하게 합니다. `-sign`·`-verify` 는 공개키 서명용이고, MD5 는 쓰지 않습니다. '
       '(`$(cat ...)` 은 끝 줄바꿈을 지우므로, 본문 끝에 줄바꿈이 있을 수 있으면 파일 그대로 이어 붙여야 합니다.)')

# ---- 실습 1: 웹훅 서명 검증
VERIFY0 = '''#!/bin/sh
# 웹훅 검증. 사용: sh /srv/lab/verify.sh <받은 본문 파일> <X-Signature 머리글 값>
# 종료 코드 0 = 받아서 처리, 그 밖 = 거절(401).
# TODO: 지금은 아무것도 확인하지 않고 모두 받는다
exit 0
'''
SIGN = ('sig(){ printf "%s.%s" "$1" "$(cat $2)" | openssl dgst -sha256 -hmac "$3" -r | cut -d" " -f1; }; '
        'post(){ curl -s -o /dev/null -w "%{http_code}" -X POST localhost:9200/webhook -H "Content-Type: application/json" "$@"; }; ')
WH = (SIGN + 'K=$(cat /srv/lab/webhook.secret); T=$(date +%s); E=evt_$(date +%s%N | cut -c9-16); '
      'printf \'{"id":"%s-a","type":"payment.succeeded","amount":%d}\' $E $(( $(od -An -N2 -tu2 /dev/urandom) % 900 + 100 )) > /var/tmp/.wh_a; '
      'printf \'{"id":"%s-b","type":"payment.succeeded","amount":%d}\' $E 999000 > /var/tmp/.wh_b; '
      'SA=$(sig $T /var/tmp/.wh_a "$K"); SW=$(sig $T /var/tmp/.wh_a wrong-secret); '
      'C1=$(post -H "X-Signature: t=$T,v1=$SA" --data-binary @/var/tmp/.wh_a); '
      'C2=$(post -H "X-Signature: t=$T,v1=$SA" --data-binary @/var/tmp/.wh_b); '
      'C3=$(post -H "X-Signature: t=$T,v1=$SW" --data-binary @/var/tmp/.wh_a); '
      'C4=$(post --data-binary @/var/tmp/.wh_b); '
      '[ "$C1 $C2 $C3 $C4" = "200 401 401 401" ] && [ "$(grep -c "^$E-a$" /var/log/commlab/processed.log)" = 1 ] && ! grep -q "^$E-b$" /var/log/commlab/processed.log')
b.nt('서명이 맞는 웹훅만 받기',
     NOTE + '\n\n결제사가 보내는 웹훅을 `POST /webhook` 이 받습니다. 서버는 본문을 파일로 두고 `/srv/lab/verify.sh <본문 파일> <X-Signature 값>` 을 불러 '
     '종료 코드가 0 이면 처리(처리한 이벤트 id 는 `/var/log/commlab/processed.log`), 아니면 401 로 거절합니다. 지금 `verify.sh` 는 **아무것도 확인하지 않습니다**.\n\n'
     '결제사의 서명 규칙(비밀 키는 `/srv/lab/webhook.secret` 의 내용 그대로):\n'
     '```\nX-Signature: t=<보낸 유닉스 초>,v1=<서명>\n서명 = HMAC-SHA256(비밀 키, "<t>.<받은 본문 그대로>") 의 16진수\n```\n'
     '`verify.sh` 를 고쳐 서명이 맞을 때만 0, 머리글이 없거나 서명이 틀리면 1 로 끝나게 하세요.\n\n'
     '채점은 바른 서명, 본문을 바꾼 요청, 다른 키로 서명한 요청, 머리글 없는 요청을 보내 응답 코드와 처리 기록을 봅니다.',
     '머리글에서 값 뽑기: `t=$(echo "$2" | tr \',\' \'\\n\' | sed -n \'s/^t=//p\')`. 서명 계산은 빈칸 문제의 `openssl dgst` 명령과 같습니다. 문자열 비교는 `[ "$a" = "$b" ]`, 빈 값도 거절하세요.',
     "cat > /srv/lab/verify.sh <<'EOF'\n#!/bin/sh\nB=$1; H=$2\n"
     "t=$(echo \"$H\" | tr ',' '\\n' | sed -n 's/^t=//p'); v=$(echo \"$H\" | tr ',' '\\n' | sed -n 's/^v1=//p')\n"
     '[ -n "$t" ] && [ -n "$v" ] || exit 1\n'
     'exp=$(printf \'%s.%s\' "$t" "$(cat "$B")" | openssl dgst -sha256 -hmac "$(cat /srv/lab/webhook.secret)" -r | cut -d" " -f1)\n'
     '[ "$exp" = "$v" ] || exit 1\nexit 0\nEOF\n'
     'B=\'{"id":"evt_1","type":"payment.succeeded","amount":500}\'; T=$(date +%s)\n'
     'S=$(printf \'%s.%s\' "$T" "$B" | openssl dgst -sha256 -hmac "$(cat /srv/lab/webhook.secret)" -r | cut -d" " -f1)\n'
     'curl -si -X POST localhost:9200/webhook -H "X-Signature: t=$T,v1=$S" --data-binary "$B" | head -1\n\n'
     '# 웹훅 주소는 누구나 부를 수 있다. 비밀 키로 만든 서명을 받은 바이트 그대로 다시 계산해 맞춰 본다. '
     '실제 코드에서는 비교 시간으로 서명이 새지 않게 상수 시간 비교(hmac.compare_digest)를 쓴다',
     lab(SECRET, files={f'{L}/verify.sh': VERIFY0}),
     [chk('서명이 맞는 요청만 처리하고 나머지는 401', WH)])

# ---- 실습 2: 재생 공격과 중복 막기
VERIFY1 = '''#!/bin/sh
# 웹훅 검증. 사용: sh /srv/lab/verify.sh <받은 본문 파일> <X-Signature 머리글 값>
# 종료 코드 0 = 받아서 처리, 2 = 이미 처리한 이벤트(200 으로 답하고 처리하지 않음), 그 밖 = 거절(401).
B=$1; H=$2
t=$(echo "$H" | tr ',' '\\n' | sed -n 's/^t=//p'); v=$(echo "$H" | tr ',' '\\n' | sed -n 's/^v1=//p')
[ -n "$t" ] && [ -n "$v" ] || exit 1
exp=$(printf '%s.%s' "$t" "$(cat "$B")" | openssl dgst -sha256 -hmac "$(cat /srv/lab/webhook.secret)" -r | cut -d" " -f1)
[ "$exp" = "$v" ] || exit 1
exit 0
'''
RP = (SIGN + 'K=$(cat /srv/lab/webhook.secret); N=$(date +%s); E=evt_$(date +%s%N | cut -c9-16); '
      'printf \'{"id":"%s-a","type":"payment.succeeded","amount":%d}\' $E $(( $(od -An -N2 -tu2 /dev/urandom) % 900 + 100 )) > /var/tmp/.rp_a; '
      'printf \'{"id":"%s-o","type":"payment.succeeded","amount":700}\' $E > /var/tmp/.rp_o; '
      'printf \'{"id":"%s-f","type":"payment.succeeded","amount":700}\' $E > /var/tmp/.rp_f; '
      'SA=$(sig $N /var/tmp/.rp_a "$K"); TO=$((N - 600)); SO=$(sig $TO /var/tmp/.rp_o "$K"); TF=$((N + 600)); SF=$(sig $TF /var/tmp/.rp_f "$K"); '
      'C1=$(post -H "X-Signature: t=$N,v1=$SA" --data-binary @/var/tmp/.rp_a); C2=$(post -H "X-Signature: t=$N,v1=$SA" --data-binary @/var/tmp/.rp_a); '
      'C3=$(post -H "X-Signature: t=$TO,v1=$SO" --data-binary @/var/tmp/.rp_o); C4=$(post -H "X-Signature: t=$TF,v1=$SF" --data-binary @/var/tmp/.rp_f); '
      '[ "$C1 $C2 $C3 $C4" = "200 200 401 401" ] && [ "$(grep -c "^$E-a$" /var/log/commlab/processed.log)" = 1 ] && '
      'grep -q "/webhook id=$E-a result=duplicate" /var/log/commlab/lab.log && ! grep -q "^$E-[of]$" /var/log/commlab/processed.log')
RP2 = (SIGN + 'K=$(cat /srv/lab/webhook.secret); N=$(date +%s); E=evt_$(date +%s%N | cut -c9-16); '
       'printf \'{"id":"%s-x","type":"payment.succeeded","amount":300}\' $E > /var/tmp/.rp_x; '
       'printf \'{"id":"%s-x","type":"payment.succeeded","amount":300} \' $E > /var/tmp/.rp_y; '
       'S1=$(sig $((N - 100)) /var/tmp/.rp_x "$K"); S2=$(sig $((N - 100)) /var/tmp/.rp_y "$K"); '
       'C1=$(post -H "X-Signature: t=$((N - 100)),v1=$S1" --data-binary @/var/tmp/.rp_x); C2=$(post -H "X-Signature: t=$((N - 100)),v1=$S2" --data-binary @/var/tmp/.rp_y); '
       '[ "$C1 $C2" = "200 200" ] && [ "$(grep -c "^$E-x$" /var/log/commlab/processed.log)" = 1 ] && TL=$(redis-cli TTL "webhook:$E-x") && [ "$TL" -gt 300 ]')
b.nt('가로챈 웹훅의 재생과 재전송 중복 막기',
     NOTE + ' Redis(`redis-cli`)도 떠 있습니다.\n\n실습 1 과 같은 웹훅 수신기입니다. `/srv/lab/verify.sh` 는 이제 서명을 확인합니다. 하지만 서명이 맞는 옛 요청을 그대로 다시 보내면(재생 공격) 또 처리하고, '
     '결제사가 같은 이벤트를 다시 보내도(재전송) 두 번 처리합니다.\n\n'
     '`verify.sh` 에 다음을 더하세요(종료 코드 0 = 처리, 2 = 이미 처리한 이벤트라 200 으로 답만 함, 1 = 거절).\n'
     '- 서명의 `t` 가 지금과 **300초 넘게** 차이 나면(과거든 미래든) 거절한다.\n'
     '- 서명과 시각이 맞으면 본문의 이벤트 `id` 로 Redis 키 `webhook:<id>` 를 **원자적으로** 기록하고(만료 86400초) 처음이면 0, 이미 있으면 2.\n\n'
     '채점은 새 이벤트를 두 번 보내고, 10분 전·10분 뒤 시각으로 서명한 요청을 보내고, 같은 id 가 본문 모양만 달라 다시 온 경우를 보내 응답 코드·처리 기록·Redis 키를 봅니다.',
     '지금 시각(초)은 `date +%s`, 셸 산술은 `$(( ))` 입니다. Redis `SET` 에는 "키가 없을 때만 쓰기"(`NX`)와 "몇 초 뒤 만료"(`EX`) 옵션이 있습니다.',
     "cat > /srv/lab/verify.sh <<'EOF'\n#!/bin/sh\nB=$1; H=$2\n"
     "t=$(echo \"$H\" | tr ',' '\\n' | sed -n 's/^t=//p'); v=$(echo \"$H\" | tr ',' '\\n' | sed -n 's/^v1=//p')\n"
     '[ -n "$t" ] && [ -n "$v" ] || exit 1\n'
     'exp=$(printf \'%s.%s\' "$t" "$(cat "$B")" | openssl dgst -sha256 -hmac "$(cat /srv/lab/webhook.secret)" -r | cut -d" " -f1)\n'
     '[ "$exp" = "$v" ] || exit 1\n'
     'd=$(( $(date +%s) - t )); [ $d -lt 0 ] && d=$(( -d ))\n[ $d -le 300 ] || exit 1          # 오래된(또는 미래의) 요청은 재생으로 본다\n'
     'id=$(jq -r .id "$B")\n[ "$(redis-cli SET "webhook:$id" 1 NX EX 86400)" = OK ] || exit 2      # 이미 처리한 이벤트\nexit 0\nEOF\n'
     'cat /srv/lab/verify.sh\n\n'
     '# 서명은 "누가 만들었나" 만 증명한다. 받는 쪽 중복 제거(이벤트 id 기록)만으로는 기록이 만료된 뒤 옛 요청을 그대로 다시 보내면 또 처리된다. '
     '그래서 여기서 새로 더하는 것이 시각 창이다: 창(300초)이 기록 만료(86400초)보다 훨씬 짧으니, 창 밖의 재생은 시각으로, 창 안의 재생과 정상 재전송 중복은 id 기록으로 걸러 빈틈이 없다. '
     '중복에 401 을 주면 보낸 쪽이 계속 다시 보내므로 200 으로 답한다',
     lab(SECRET, files={f'{L}/verify.sh': VERIFY1}, redis=True),
     [chk('같은 이벤트는 한 번만 처리하고 시각이 먼 요청은 거절한다', RP),
      chk('id 로 중복을 알아보고 기록에 하루 만료를 둔다', RP2)])

# ---- 실습 3: 일괄 API 로 왕복 줄이기
SKUS = r'''python3 - <<'PY'
import hashlib, random
skus = ['SKU-%05d' % k for k in random.sample(range(10000, 99999), 120)]
open('/srv/lab/skus.txt', 'w').write(''.join(s + '\n' for s in skus))
pr = lambda s: (int(hashlib.sha256(('p' + s).encode()).hexdigest()[:6], 16) % 900 + 100) * 10
open('/var/tmp/.lab_ans', 'w').write(''.join('%s %d\n' % (s, pr(s)) for s in skus))
PY
'''
PRICES = '''#!/bin/sh
# 장바구니 상품 120개의 가격을 /srv/lab/prices.txt 에 "sku 가격" 으로 적는다(skus.txt 순서).
: > /srv/lab/prices.txt
while read -r s; do
  curl -s "localhost:9200/price?sku=$s" | jq -r '"\\(.sku) \\(.price)"' >> /srv/lab/prices.txt
done < /srv/lab/skus.txt
'''
BT = ('B=$(wc -l < /var/log/commlab/lab.log); S=$(date +%s%N); timeout 10 sh /srv/lab/prices.sh >/dev/null 2>&1; E=$(date +%s%N); '
      'tail -n +$((B + 1)) /var/log/commlab/lab.log > /var/tmp/.bt_log; '
      '[ "$(grep -c "GET /price " /var/tmp/.bt_log)" = 0 ] && N=$(grep -c "POST /prices n=.* status=200" /var/tmp/.bt_log); [ "$N" -ge 1 ] && [ "$N" -le 3 ] && ! grep -q "status=4" /var/tmp/.bt_log && '
      '[ $(( (E - S) / 1000000 )) -lt 2000 ] && [ "$(cat /srv/lab/prices.txt)" = "$(cat /var/tmp/.lab_ans)" ]')
b.nt('상품마다 부르던 가격 조회를 일괄 API 로 묶기',
     NOTE + '\n\n`/srv/lab/prices.sh` 는 장바구니 상품 120개(`/srv/lab/skus.txt`)의 가격을 `GET /price?sku=` 로 **하나씩** 불러 `/srv/lab/prices.txt` 에 `sku 가격` 으로 적습니다. 왕복이 120번이라 몇 초 걸립니다.\n\n'
     '이 서버에는 일괄 API 가 있습니다(`curl localhost:9200/` 로 목록 확인):\n'
     '```\nPOST /prices   본문 {"skus": ["SKU-1", "SKU-2", ...]}  (한 번에 50개까지, 넘으면 413)\n응답 {"prices": {"SKU-1": 1200, "SKU-2": 3400, ...}}\n```\n'
     '`prices.sh` 를 일괄 API 로 바꿔 **호출 3번 이하**, **2초 안에** 같은 `prices.txt`(skus.txt 순서)를 만들게 하세요.\n\n'
     '채점은 `prices.sh` 를 실행해 서버가 받은 호출 종류와 수, 걸린 시간, 결과 파일을 봅니다.',
     '`split -l 50` 이나 `sed -n 1,50p` 로 50개씩 나누고, `jq -R . 파일 | jq -sc \'{skus: .}\'` 로 본문을 만들 수 있습니다. 응답은 객체라 순서가 없으니, 결과는 skus.txt 순서대로 다시 꺼내 적으세요.',
     "cat > /srv/lab/prices.sh <<'EOF'\n#!/bin/sh\nD=$(mktemp -d); split -l 50 /srv/lab/skus.txt $D/part.\n"
     "for p in $D/part.*; do\n  jq -R . $p | jq -sc '{skus: .}' | curl -s -X POST localhost:9200/prices -H 'Content-Type: application/json' -d @- | jq -c .prices > $p.json\ndone\n"
     "jq -rs 'add | to_entries[] | \"\\(.key) \\(.value)\"' $D/part.*.json > $D/all.txt      # 응답 셋을 \"sku 가격\" 줄로\n"
     "awk 'NR == FNR {p[$1] = $2; next} {print $1, p[$1]}' $D/all.txt /srv/lab/skus.txt > /srv/lab/prices.txt      # skus.txt 순서로\nEOF\n"
     'sh /srv/lab/prices.sh; grep -c "POST /prices" /var/log/commlab/lab.log\n\n'
     '# 호출마다 드는 왕복 지연과 처리 비용을 한 번에 나눠 낸다. 한 번에 너무 많이 묶으면 응답이 커지고 일부 실패 처리도 복잡해지니 서버가 정한 상한(여기서는 50)을 지킨다',
     lab(SKUS, files={f'{L}/prices.sh': PRICES}),
     [chk('일괄 호출 3번 이하로 2초 안에 같은 결과를 만든다', BT)])

# ---- 실습 4: 필요한 필드만 받기
ORDERS = r'''python3 - <<'PY'
import json, random
st = ['paid', 'shipped', 'delivered', 'cancelled']
orders = {}
for k in random.sample(range(10000, 99999), 30):
    oid = 'o%d' % k
    orders[oid] = {'id': oid, 'status': random.choice(st), 'customer': {'id': 'c%d' % random.randint(1, 999), 'name': 'kim', 'address': 'x' * 300},
                   'items': [{'sku': 'SKU-%05d' % random.randint(10000, 99999), 'qty': random.randint(1, 3), 'desc': 'y' * 400} for _ in range(20)],
                   'history': [{'at': 1767225600 + i * 60, 'event': 'z' * 200} for i in range(30)]}
json.dump(orders, open('/var/tmp/.lab_orders.json', 'w'))
ids = list(orders)
open('/srv/lab/order_ids.txt', 'w').write(''.join(i + '\n' for i in ids))
open('/var/tmp/.lab_ans', 'w').write(''.join('%s %s\n' % (i, orders[i]['status']) for i in ids))
PY
'''
STATUS = '''#!/bin/sh
# 주문 30개의 상태를 /srv/lab/status.txt 에 "id 상태" 로 적는다(order_ids.txt 순서).
: > /srv/lab/status.txt
while read -r id; do
  curl -s "localhost:9200/orders/$id" | jq -r '"\\(.id) \\(.status)"' >> /srv/lab/status.txt
done < /srv/lab/order_ids.txt
'''
SF = ('B=$(wc -l < /var/log/commlab/lab.log); timeout 10 sh /srv/lab/status.sh >/dev/null 2>&1; '
      'tail -n +$((B + 1)) /var/log/commlab/lab.log | grep "GET /orders/" > /var/tmp/.sf_log; '
      '[ "$(grep -c "status=200" /var/tmp/.sf_log)" = 30 ] && [ "$(sed "s/.*bytes=//" /var/tmp/.sf_log | awk \'{s += $1} END {print s + 0}\')" -le 3000 ] && '
      '[ "$(cat /srv/lab/status.txt)" = "$(cat /var/tmp/.lab_ans)" ]')
b.nt('주문 상태만 필요하면 상태만 받기',
     NOTE + '\n\n`/srv/lab/status.sh` 는 주문 30개의 상태를 `GET /orders/<id>` 로 받아 `/srv/lab/status.txt` 에 `id 상태` 로 적습니다. '
     '그런데 주문 하나의 응답이 고객 정보·상품 20개·이력 30개까지 담아 **20KB 가 넘고**, 쓰는 것은 `id` 와 `status` 뿐입니다(서버 기록의 `bytes=` 를 보세요).\n\n'
     '서버가 지원하는 방법(`curl localhost:9200/` 의 설명 참고)으로 필요한 필드만 받게 `status.sh` 를 고치세요. 결과 파일은 그대로이고, '
     '주문 조회 30번의 응답을 모두 합쳐 **3000바이트 이하**여야 합니다.\n\n'
     '채점은 `status.sh` 를 실행해 서버가 기록한 응답 바이트 합과 결과 파일을 봅니다.',
     '`curl localhost:9200/ | jq` 로 `/orders/<id>` 에 붙일 수 있는 질의 매개변수를 확인하세요.',
     "sed -i 's|localhost:9200/orders/$id\"|localhost:9200/orders/$id?fields=id,status\"|' /srv/lab/status.sh\n"
     'sh /srv/lab/status.sh; grep "GET /orders/" /var/log/commlab/lab.log | tail -3\n\n'
     '# 필요 없는 필드까지 받는 과다 조회(over-fetching)는 전송량·직렬화 비용을 키운다. 필드 고르기(JSON:API 의 fields, Google API 의 fields), '
     'GraphQL 처럼 받는 쪽이 모양을 정하는 방법, 화면용 BFF 가 있다',
     lab(ORDERS, files={f'{L}/status.sh': STATUS}),
     [chk('필요한 필드만 받아 응답이 3000바이트 이하이고 결과가 맞다', SF)])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    6: '''# 서명을 확인한 뒤 두 가지를 더 본다. 시각이 지금과 300초 안인지, 처음 보는 이벤트인지다
```edit /srv/lab/verify.sh
 [ "$exp" = "$v" ] || exit 1
+now=$(date +%s)
+[ "$t" -ge $((now - 300)) ] && [ "$t" -le $((now + 300)) ] || exit 1
+id=$(jq -r .id "$B")
+[ "$(redis-cli SET "webhook:$id" 1 NX EX 86400)" = OK ] || exit 2
 exit 0
```

cat /srv/lab/verify.sh

# 서명은 "누가 만들었나" 만 증명한다. 받는 쪽 중복 제거(이벤트 id 기록)만으로는 기록이 만료된 뒤 옛 요청을 그대로 다시 보내면 또 처리된다. 그래서 여기서 새로 더하는 것이 시각 창이다: 창(300초)이 기록 만료(86400초)보다 훨씬 짧으니, 창 밖의 재생은 시각으로, 창 안의 재생과 정상 재전송 중복은 id 기록으로 걸러 빈틈이 없다. 중복에 401 을 주면 보낸 쪽이 계속 다시 보내므로 200 으로 답한다''',
    8: '''curl localhost:9200/     # ?fields= 로 필드를 고를 수 있다

```edit /srv/lab/status.sh
 while read -r id; do
-  curl -s "localhost:9200/orders/$id" | jq -r '"\\(.id) \\(.status)"' >> /srv/lab/status.txt
+  curl -s "localhost:9200/orders/$id?fields=id,status" | jq -r '"\\(.id) \\(.status)"' >> /srv/lab/status.txt
 done < /srv/lab/order_ids.txt
```

sh /srv/lab/status.sh
grep "GET /orders/" /var/log/commlab/lab.log | tail -n 3

# 필요 없는 필드까지 받는 과다 조회(over-fetching)는 전송량·직렬화 비용을 키운다. 필드 고르기(JSON:API 의 fields, Google API 의 fields), GraphQL 처럼 받는 쪽이 모양을 정하는 방법, 화면용 BFF 가 있다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    5: dict(file='/srv/lab/verify.sh', desc=[('지금 `verify.sh` 는 **아무것도 확인하지 않습니다**.', '지금 `verify.sh` 는 머리글에서 `t` 와 `v1` 만 꺼내고 **서명은 확인하지 않습니다**.')], runs=['echo -n \'{"id":"evt_1"}\' > /tmp/b.json', 'T=$(date +%s); S=$(printf "$T.%s" "$(cat /tmp/b.json)" | openssl dgst -sha256 -hmac "$(cat /srv/lab/webhook.secret)" -r | cut -d " " -f 1)', 'curl -si localhost:9200/webhook -H "X-Signature: t=$T,v1=$S" --data-binary @/tmp/b.json', 'curl -si localhost:9200/webhook -H "X-Signature: t=$T,v1=0000" --data-binary @/tmp/b.json'], code=r'''
#!/bin/sh
# 웹훅 검증. 사용: sh /srv/lab/verify.sh <받은 본문 파일> <X-Signature 머리글 값>
# 종료 코드 0 = 받아서 처리, 그 밖 = 거절(401).
B=$1; H=$2
t=$(echo "$H" | tr ',' '\n' | sed -n 's/^t=//p')       # t= 뒤의 시각
v=$(echo "$H" | tr ',' '\n' | sed -n 's/^v1=//p')      # v1= 뒤의 서명
[ -n "$t" ] && [ -n "$v" ] || exit 1
key=$(cat /srv/lab/webhook.secret)
#[ "<t>.<본문>" 의 HMAC-SHA256 을 구해 want 에 담는다 (printf '%s.%s' 로 잇고 openssl dgst -sha256 -hmac "$key" -r, 앞 칸만 cut 으로)
#> 결제사와 같은 키, 같은 글로 계산하니 본문이 한 글자라도 다르면 다른 값이 나온다
#| want=$v
want=$(printf '%s.%s' "$t" "$(cat "$B")" | openssl dgst -sha256 -hmac "$key" -r | cut -d ' ' -f 1)
#]
#[ 받은 서명 v 가 want 와 다르면 1 로 끝낸다
#> 여기까지 지나온 요청만 0 으로 끝나 처리된다
[ "$v" = "$want" ] || exit 1
#]
exit 0
'''),
    7: dict(file='/srv/lab/prices.sh', runs=['time sh /srv/lab/prices.sh', 'head -n 3 /srv/lab/prices.txt', 'grep -c "POST /prices" /var/log/commlab/lab.log'], desc=[('는 장바구니 상품 120개(`/srv/lab/skus.txt`)의 가격을 `GET /price?sku=` 로 **하나씩** 불러 `/srv/lab/prices.txt` 에 `sku 가격` 으로 적습니다. 왕복이 120번이라 몇 초 걸립니다.', '는 장바구니 상품 120개(`/srv/lab/skus.txt`)의 가격을 `/srv/lab/prices.txt` 에 `sku 가격` 으로 적습니다. 원래는 `GET /price?sku=` 로 **하나씩** 불러 왕복이 120번이고 몇 초가 걸렸습니다.')], code=r'''
#!/bin/sh
# 장바구니 상품 120개의 가격을 /srv/lab/prices.txt 에 "sku 가격" 으로 적는다(skus.txt 순서).
D=$(mktemp -d)
#[ skus.txt 를 50줄씩 나눠 $D/part.aa, $D/part.ab ... 로 만든다 (split -l 50 파일 앞이름)
#> 한 번에 50개까지만 받으니 120개는 세 묶음이 된다
split -l 50 /srv/lab/skus.txt $D/part.
#]
for p in $D/part.*; do
  # 한 줄에 하나인 상품을 {"skus": ["SKU-1", ...]} 로 바꾼다
  jq -Rn '{skus: [inputs]}' $p > $D/body.json
  #[ $D/body.json 을 POST /prices 로 보내고 응답을 $D/res.json 끝에 붙인다 (Content-Type 은 application/json)
  #> 왕복이 120번에서 세 번으로 준다
  curl -s -X POST localhost:9200/prices -H 'Content-Type: application/json' -d @$D/body.json >> $D/res.json
  #]
done
# 응답 셋의 가격표를 하나로 합쳐, skus.txt 순서대로 "sku 가격" 을 찍는다
jq -s 'map(.prices) | add' $D/res.json > $D/all.json
jq -Rr --slurpfile p $D/all.json '. + " " + ($p[0][.] | tostring)' /srv/lab/skus.txt > /srv/lab/prices.txt
'''),
})

if __name__ == '__main__':
    preview(b)
