import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from comm_lab import L, LOGD, put, setup, wait_ports, LAB_HAPROXY_START
# 세트 1663: 서비스 간 통신 단원 180(HTTP/1.1 과 HTTP/2) 네 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, Jiho 승인(단원당 2세트 → 4세트 보강).
# 1650(ALPN·다중화·스트림 한도·h2c), 1656(keep-alive·압축·머리글 크기), 1662(ETag·Range·캐시·chunked)와 겹치지 않게
#   리다이렉트 코드와 메서드 유지(301 대 308), Host 머리글과 TLS SNI 로 가르는 가상 호스트, Expect: 100-continue 대기, 손으로 쓰는 HTTP/1.1(파이프라이닝)을 다룬다.
# 샌드박스 linux-comm: setup 이 작은 aiohttp 원본 서버(127.0.0.1:8090, /srv/origin/origin.py)를 PID 파일로 띄운다. 기록 /var/log/commlab/origin.log.
# 실제로 확인한 것(curl 7.81, HAProxy 2.4.30, aiohttp 3.8.1):
#   curl -L -d 는 301·302 를 따라갈 때 POST 를 GET 으로 바꿔 본문을 버리고, 307·308 은 POST 와 본문을 그대로 보낸다.
#   curl 7.81 은 --data-binary 본문이 1 MiB(1048576) 를 넘으면 Expect: 100-continue 를 붙이고(1048570 바이트는 안 붙임), -T 는 크기와 상관없이 붙인다.
#     100 Continue 를 보내지 않는 서버(aiohttp 경로의 expect_handler 를 아무것도 안 하게 둠)면 curl 이 1초(--expect100-timeout 기본) 기다린 뒤 본문을 보낸다.
#     -H 'Expect:' 로 빼면 기다리지 않는다.
#   HAProxy 의 ssl_fc_sni 로 가르면 `curl -k -H 'Host: admin.lab.test' https://localhost:9443/` 은 SNI 가 localhost 라 기본 백엔드로 가고,
#     `--resolve admin.lab.test:9443:127.0.0.1 https://admin.lab.test:9443/` 은 SNI·Host 가 함께 맞는다. HTTP/2 에서는 -H Host 가 :authority 로 간다.
#   aiohttp 는 nc 로 한 연결에 이어 쓴 요청 두 개(파이프라이닝)를 차례로 답한다. 같은 클라이언트 포트로 기록된다.

DOCS = [{"title": "MDN: HTTP 리다이렉트", "url": "https://developer.mozilla.org/ko/docs/Web/HTTP/Guides/Redirections"},
        {"title": "MDN: Expect", "url": "https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Expect"},
        {"title": "RFC 9110 HTTP Semantics", "url": "https://www.rfc-editor.org/rfc/rfc9110"},
        {"title": "HAProxy 2.4 설정 문서", "url": "https://docs.haproxy.org/2.4/configuration.html"}]

ORIGIN = r'''#!/usr/bin/env python3
# 세트 1663 실습 원본 서버 (127.0.0.1:8090, HTTP/1.1). 기록 /var/log/commlab/origin.log
import hashlib, json, os, time
from aiohttp import web

LOG = '/var/log/commlab/origin.log'
CONF = {}
if os.path.exists('/srv/origin/conf.json'):
    CONF = json.load(open('/srv/origin/conf.json'))
    os.remove('/srv/origin/conf.json')
orders = []


def log(req, status, extra=''):
    peer = req.transport.get_extra_info('peername') if req.transport else None
    with open(LOG, 'a') as f:
        f.write('%.3f %s %s %d port=%s ua=%s site=%s %s\n' % (time.time(), req.method, req.path, status, peer[1] if peer else '-',
                (req.headers.get('User-Agent') or '-').replace(' ', '_'), req.headers.get('X-Site', '-'), extra))


async def v2_orders(req):
    if req.method == 'POST':
        body = await req.read()
        try:
            o = json.loads(body)
        except ValueError:
            log(req, 400, 'len=%d' % len(body))
            return web.json_response({'error': 'body must be JSON'}, status=400)
        orders.append(o)
        log(req, 201, 'len=%d' % len(body))
        return web.json_response({'created': len(orders), 'order': o}, status=201)
    log(req, 200)
    return web.json_response(orders)


async def v1_orders(req):
    log(req, 410)
    return web.json_response({'error': 'moved to /v2/orders'}, status=410)


async def token(req):
    t = CONF.get('tokens', {}).get(req.headers.get('X-Site', ''), 'public-site')
    log(req, 200)
    return web.Response(text=t + '\n')


async def no_continue(req):
    # 100 Continue 를 보내지 않는 옛 서버 흉내
    return None


async def upload(req):
    body = await req.read()
    log(req, 200, 'len=%d sha=%s expect=%s' % (len(body), hashlib.sha1(body).hexdigest()[:12], req.headers.get('Expect', '-')))
    return web.json_response({'stored': len(body)})


async def raw(req):
    if not req.headers.get('Host'):
        log(req, 400)
        return web.Response(status=400, text='missing Host header\n')
    t = CONF.get('raw', {}).get(req.match_info['name'])
    if t is None:
        log(req, 404)
        raise web.HTTPNotFound()
    log(req, 200)
    return web.Response(text=t + '\n')


app = web.Application(client_max_size=16 * 1024 * 1024)
app.router.add_route('*', '/v2/orders', v2_orders)
app.router.add_route('*', '/v1/orders', v1_orders)
app.router.add_get('/token', token)
app.router.add_post('/upload', upload, expect_handler=no_continue)
app.router.add_get('/raw/{name}', raw)
web.run_app(app, host='127.0.0.1', port=8090, access_log=None, print=None)
'''

ORIGIN_START = r'''mkdir -p /run/commlab
if [ -f /run/commlab/origin.pid ]; then p=$(cat /run/commlab/origin.pid); if kill -0 "$p" 2>/dev/null && grep -q origin /proc/$p/cmdline 2>/dev/null; then kill -9 "$p" 2>/dev/null || true; fi; rm -f /run/commlab/origin.pid; fi
i=0; while nc -z 127.0.0.1 8090 2>/dev/null; do i=$((i+1)); [ $i -lt 25 ] || exit 1; sleep 0.2; done
: >> /var/log/commlab/origin.log
nohup python3 /srv/origin/origin.py >/var/log/commlab/origin.out 2>&1 &
echo $! > /run/commlab/origin.pid
''' + wait_ports([8090])


def lab(prep='', after='', files=None, services='http'):
    body = 'rm -rf /srv/origin; mkdir -p /srv/origin\n' + put('/srv/origin/origin.py', ORIGIN) + '\n' + prep
    return setup(services, body=body, files=files, after=ORIGIN_START + after)


RESTART = r'''#!/bin/sh
# /srv/lab/haproxy.cfg 로 실습 프록시(127.0.0.1:9480)를 다시 띄운다
haproxy -c -q -f /srv/lab/haproxy.cfg || { haproxy -c -f /srv/lab/haproxy.cfg; exit 1; }
if [ -f /run/commlab/lab-haproxy.pid ]; then p=$(cat /run/commlab/lab-haproxy.pid); kill -0 "$p" 2>/dev/null && grep -q haproxy /proc/$p/cmdline 2>/dev/null && kill "$p"; sleep 0.3; fi
nohup sh -c 'exec haproxy -db -f /srv/lab/haproxy.cfg' >>/var/log/commlab/lab-haproxy.log 2>&1 &
echo $! > /run/commlab/lab-haproxy.pid
i=0; until nc -z 127.0.0.1 9480 2>/dev/null; do i=$((i+1)); [ $i -lt 25 ] || { echo "proxy did not start" >&2; exit 1; }; sleep 0.2; done
echo "proxy restarted"
'''
HEAD = ('global\n    log stdout format raw local0\ndefaults\n    mode http\n    log global\n    option httplog\n    timeout connect 5s\n    timeout client 60s\n    timeout server 60s\n')

b = SetBuilder(1663, 'HTTP/1.1 과 HTTP/2 4: 리다이렉트와 메서드, Host 와 SNI, Expect: 100-continue, 손으로 쓰는 요청',
               'HTTP 요청이 어디로, 어떤 모양으로 가는지를 직접 다룹니다. 옮긴 API 로 POST 가 본문째 따라가게 리다이렉트를 고치고, '
               '한 주소에 여러 사이트를 둔 프록시에 Host 와 SNI 를 맞춰 붙고, 업로드마다 1초씩 멈추는 Expect 문제를 고치고, nc 로 HTTP/1.1 요청을 손으로 써 봅니다.',
               'linux-comm', '서비스 간 통신', 180, 17, '🧭', DOCS, 1663)
b.use_case = 'API 주소를 옮긴 뒤 POST 가 조용히 사라지거나, 한 로드밸런서에 붙은 여러 도메인 중 엉뚱한 곳으로 가거나, 업로드가 이유 없이 느릴 때 요청 모양을 보고 원인을 찾을 수 있어요.'

b.choice('POST 를 옮긴 주소로 보내는 리다이렉트',
         '주문 API 를 `/v1/orders` 에서 `/v2/orders` 로 **영구히** 옮깁니다. 클라이언트가 리다이렉트를 따라갈 때 **POST 와 본문을 그대로** 다시 보내게 하려면 어떤 코드로 답해야 하나요?',
         '301·302 가 처음 정해질 때의 뜻과, 실제 클라이언트들이 해 온 동작이 달랐습니다. 그래서 메서드를 바꾸지 말라는 코드가 나중에 생겼습니다.',
         ['308 Permanent Redirect', '301 Moved Permanently', '303 See Other', '307 Temporary Redirect'], 0,
         '308 은 영구 이동이면서 메서드와 본문을 바꾸지 말라고 정해진 코드입니다(임시 이동은 307). '
         '307 도 메서드를 지키지만 임시 이동이라 클라이언트·검색 엔진이 새 주소를 기억하지 않습니다. 301·302 는 많은 클라이언트(브라우저, curl -L)가 POST 를 GET 으로 바꿔 따라가 본문이 사라집니다. 303 은 "결과는 GET 으로 저쪽에서 보라" 는 뜻이라 일부러 GET 으로 바꿉니다.')
b.choice('같은 IP 의 여러 HTTPS 사이트',
         '로드밸런서 IP 하나에 `api.example.com` 과 `admin.example.com` 을 HTTPS 로 함께 서비스합니다. 로드밸런서가 **어느 사이트의 인증서를 내밀지** 정하는 근거는?',
         'HTTP 요청(Host 머리글)은 TLS 연결이 맺어진 뒤에야 보입니다.',
         ['TLS 핸드셰이크의 SNI 확장에 든 이름', '첫 HTTP 요청의 Host 머리글에 적힌 값', '클라이언트가 접속한 목적지 포트', '응답 뒤에 클라이언트가 보내는 쿠키'], 0,
         '인증서는 TLS 핸드셰이크 때 내밀어야 하는데, Host 머리글은 그 뒤 암호화된 HTTP 요청에 들어 있습니다. 그래서 클라이언트는 ClientHello 의 SNI 확장에 접속할 이름을 실어 보내고, 서버는 그 이름으로 인증서와 사이트를 고릅니다. '
         '`curl -H "Host: ..."` 는 Host 만 바꾸고 SNI 는 URL 의 이름을 쓰므로, 이름과 IP 를 함께 맞추려면 `--resolve` 를 씁니다.')
b.choice('Expect: 100-continue 를 쓰는 이유',
         '클라이언트가 500 MB 파일을 올리기 전에 `Expect: 100-continue` 를 붙여 머리글만 먼저 보냅니다. 이렇게 해서 얻는 것은?',
         '서버가 머리글만 보고도 거절할 수 있는 경우를 떠올려 보세요(인증, 크기 제한).',
         ['거절될 요청이면 본문을 보내기 전에 알 수 있다', '본문을 여러 연결로 나눠 동시에 올릴 수 있다', '서버가 본문을 받는 동안 응답을 먼저 보낸다', '연결이 끊겨도 받은 데까지 이어서 올릴 수 있다'], 0,
         '서버가 머리글을 보고 받아도 되면 `100 Continue` 를, 아니면 401·413 같은 최종 응답을 바로 돌려줍니다. 거절될 업로드라면 500 MB 를 헛되이 보내지 않습니다. '
         '대신 100 을 보내지 않는 서버·프록시를 만나면 클라이언트가 정해진 시간(curl 은 1초)만큼 기다렸다가 본문을 보내 요청마다 지연이 생깁니다.')
b.fill('손으로 쓰는 HTTP/1.1 요청',
       'nc 로 보내는 HTTP/1.1 요청입니다. HTTP/1.1 에서 빠지면 안 되는 머리글과, 이 요청의 응답 뒤에 연결을 닫아 달라는 머리글을 채우세요(줄 끝은 `\\r\\n`, 빈 줄로 머리글이 끝남).',
       '하나는 HTTP/1.1 에서 필수인 머리글, 하나는 연결을 계속 쓸지 정하는 머리글입니다.',
       'GET /raw/a HTTP/1.1\\r\\n{0}: localhost\\r\\n{1}: close\\r\\n\\r\\n',
       ['Host', 'Connection', 'Server', 'Keep-Alive', 'Origin', 'Upgrade'], [0, 1],
       'HTTP/1.1 은 `Host` 머리글이 반드시 있어야 하고, 없으면 서버가 400 으로 거절할 수 있습니다(한 IP 에 여러 사이트를 두는 근거). '
       '기본이 keep-alive 라 `Connection: close` 를 보내야 응답 뒤 서버가 연결을 닫고 nc 도 끝납니다. HTTP/2 에서는 Host 대신 `:authority` 가상 머리글을 쓰고 Connection 머리글은 금지입니다.')

# ---- 실습 1: 301 을 308 로
CFG1 = HEAD + ('frontend web\n    bind 127.0.0.1:9480\n    http-request redirect location /v2/orders code 301 if { path /v1/orders }\n'
               '    default_backend origin\nbackend origin\n    server o 127.0.0.1:8090\n')
C1 = ('n=$(grep -c " POST /v2/orders 201 " ' + LOGD + '/origin.log); '
      '[ "$(curl -s -o /dev/null -w "%{http_code} %{redirect_url}" -d "{}" http://localhost:9480/v1/orders)" = "308 http://localhost:9480/v2/orders" ] && '
      '[ "$(curl -s -o /dev/null -w "%{http_code}" http://localhost:9480/v1/orders)" = 308 ] && '
      'r=$(curl -sL -H "Content-Type: application/json" -d "{\\"item\\": \\"grade-$$\\"}" http://localhost:9480/v1/orders) && '
      '[ "$(grep -c " POST /v2/orders 201 " ' + LOGD + '/origin.log)" = $((n + 1)) ] && echo "$r" | grep -q "grade-$$"')
b.nt('옮긴 주문 API 로 POST 가 따라가게 하기',
     '이 터미널에는 원본 서버(`localhost:8090`) 앞에 HAProxy 프록시 `http://localhost:9480` 가 있습니다. 설정은 `/srv/lab/haproxy.cfg`, 고친 뒤 `sh /srv/lab/restart-proxy.sh` 로 다시 띄웁니다. '
     '원본 서버 기록은 `/var/log/commlab/origin.log` 입니다.\n\n'
     '주문 API 를 `/v1/orders` 에서 `/v2/orders` 로 영구히 옮기고 프록시가 리다이렉트하게 했는데, 옛 클라이언트가 보낸 주문이 만들어지지 않습니다. 재현:\n'
     '```\ncurl -sL -H "Content-Type: application/json" -d \'{"item": "pen"}\' http://localhost:9480/v1/orders\n```\n'
     '응답은 200 인데 주문 목록만 돌아옵니다. 원본 기록에서 `/v2/orders` 에 무엇이 왔는지 보고, 프록시를 고쳐 **POST 가 본문째 `/v2/orders` 로 따라가게** 하세요. '
     '영구 이동이라는 뜻은 그대로 둡니다(`/v1/orders` 는 여전히 리다이렉트로 답함).',
     'curl -L 은 301·302 를 따라갈 때 POST 를 GET 으로 바꿉니다. 메서드를 바꾸지 말라는 리다이렉트 코드를 쓰세요.',
     'grep v2/orders /var/log/commlab/origin.log            # GET /v2/orders 200 — 본문 없는 GET 으로 바뀌었다\n'
     "sed -i 's/code 301/code 308/' /srv/lab/haproxy.cfg\nsh /srv/lab/restart-proxy.sh\n"
     'curl -sL -H "Content-Type: application/json" -d \'{"item": "pen"}\' http://localhost:9480/v1/orders   # {"created": 1, ...}\n\n'
     '# 301·302 는 역사적으로 POST 를 GET 으로 바꿔 따라가는 클라이언트가 많다. 영구 이동은 308, 임시 이동은 307 이 메서드와 본문을 지킨다',
     lab(files={f'{L}/haproxy.cfg': CFG1, f'{L}/restart-proxy.sh': RESTART}, after='chmod 755 /srv/lab/restart-proxy.sh\nsh /srv/lab/restart-proxy.sh >/dev/null\n'),
     [chk('/v1/orders 가 영구 이동이면서 메서드를 지키는 코드로 /v2/orders 를 가리킨다, POST 가 본문째 따라간다', C1)])

# ---- 실습 2: Host 와 SNI
CFG2 = HEAD + ('frontend plain\n    bind 127.0.0.1:9480\n    use_backend admin_plain if { req.hdr(host),field(1,:) -i admin.lab.test }\n    default_backend public\n'
               'frontend tls\n    bind 127.0.0.1:9443 ssl crt /srv/lab/tls/server.pem alpn h2,http/1.1\n    use_backend admin_tls if { ssl_fc_sni -i admin.lab.test }\n    default_backend public\n'
               'backend admin_plain\n    http-request set-header X-Site admin-plain\n    server o 127.0.0.1:8090\n'
               'backend admin_tls\n    http-request set-header X-Site admin-tls\n    server o 127.0.0.1:8090\n'
               'backend public\n    http-request set-header X-Site public\n    server o 127.0.0.1:8090\n')
P2 = r'''A="adm-$(head -c 6 /dev/urandom | od -An -tx1 | tr -d ' \n')"; B="sni-$(head -c 6 /dev/urandom | od -An -tx1 | tr -d ' \n')"
echo $A > /var/tmp/.lab_plain; echo $B > /var/tmp/.lab_tls
printf '{"tokens": {"admin-plain": "%s", "admin-tls": "%s"}}' $A $B > /srv/origin/conf.json
'''
b.nt('한 프록시에 붙은 관리 사이트 찾아가기',
     '이 터미널의 HAProxy 는 원본 서버 앞에서 사이트 여러 개를 함께 받습니다.\n'
     '- `http://localhost:9480` (평문)\n- `https://localhost:9443` (TLS, 자체 서명 인증서라 curl 에 `-k`)\n\n'
     '두 입구 모두 이름이 `admin.lab.test` 인 요청은 관리 사이트로, 나머지는 공개 사이트로 보냅니다. 관리 사이트의 `/token` 은 토큰을, 공개 사이트는 `public-site` 를 돌려줍니다. '
     '`admin.lab.test` 는 DNS 에 없는 이름입니다(`/etc/hosts` 는 고치지 마세요).\n\n'
     '1. 평문 입구에서 관리 사이트의 `/token` 을 받아 `/srv/lab/plain.txt` 에 저장하세요.\n'
     '2. TLS 입구에서 관리 사이트의 `/token` 을 받아 `/srv/lab/tls.txt` 에 저장하세요. 평문에서 쓴 방법이 TLS 에서도 되는지 먼저 해 보세요.',
     '평문 HTTP 에서 프록시는 `Host` 머리글로 사이트를 고릅니다. TLS 입구는 핸드셰이크의 SNI 로 고릅니다. curl 에는 이름은 URL 그대로 두고 그 이름을 특정 IP 로 보내게 하는 옵션이 있습니다(`man curl` 에서 resolve).',
     'curl -s -H "Host: admin.lab.test" http://localhost:9480/token | tee /srv/lab/plain.txt\n'
     'curl -sk -H "Host: admin.lab.test" https://localhost:9443/token      # public-site: SNI 는 여전히 localhost\n'
     'curl -sk --resolve admin.lab.test:9443:127.0.0.1 https://admin.lab.test:9443/token | tee /srv/lab/tls.txt\n\n'
     '# -H Host 는 HTTP 머리글만 바꾼다. --resolve 는 URL 의 이름을 그대로 써서 SNI 와 Host 가 함께 admin.lab.test 가 되고, 연결만 127.0.0.1 로 간다',
     lab(P2, services='tls', after=put('/run/commlab/lab-haproxy.cfg', CFG2) + '\n' + LAB_HAPROXY_START + wait_ports([9480, 9443])),
     [chk('평문 입구의 관리 사이트 토큰이 맞다', f'[ -s /var/tmp/.lab_plain ] && [ "$(tr -d "[:space:]" < {L}/plain.txt)" = "$(cat /var/tmp/.lab_plain)" ]'),
      chk('TLS 입구의 관리 사이트 토큰이 맞다', f'[ -s /var/tmp/.lab_tls ] && [ "$(tr -d "[:space:]" < {L}/tls.txt)" = "$(cat /var/tmp/.lab_tls)" ]')])

# ---- 실습 3: Expect: 100-continue 대기
UP = r'''#!/bin/sh
# 측정 파일을 수집 서버로 올린다
for f in /srv/lab/out/*.bin; do
  curl -s -o /dev/null --data-binary @"$f" -H "Content-Type: application/octet-stream" http://localhost:8090/upload || exit 1
done
echo uploaded
'''
P3 = r'''mkdir -p /srv/lab/out
n=$(( 5 + RANDOM % 3 ))
for i in $(seq 1 $n); do head -c $(( 1100000 + RANDOM * 10 )) /dev/urandom > /srv/lab/out/m$i.bin; done
'''
C3 = ('n0=$(grep -c " POST /upload " ' + LOGD + '/origin.log); s=$(date +%s%N); sh /srv/lab/upload.sh >/dev/null || exit 1; e=$(( ($(date +%s%N) - s) / 1000000 )); '
      'echo "elapsed ${e}ms"; [ $e -lt 2500 ] && '
      'tail -n +$((n0 + 1)) ' + LOGD + '/origin.log | grep " POST /upload " | sed -E "s/.*len=([0-9]+) sha=([0-9a-f]+).*/\\1 \\2/" | sort > /tmp/.got && '
      'for f in /srv/lab/out/*.bin; do echo "$(stat -c %s $f) $(sha1sum $f | cut -c1-12)"; done | sort > /tmp/.want && '
      '[ "$(ls /srv/lab/out/*.bin | wc -l)" -ge 5 ] && cmp -s /tmp/.got /tmp/.want')
b.nt('업로드마다 1초씩 멈추는 스크립트 고치기',
     '`/srv/lab/upload.sh` 는 `/srv/lab/out/` 의 측정 파일(각 1 MB 남짓)을 수집 서버 `http://localhost:8090/upload` 로 올립니다. 같은 머신 안인데도 파일마다 **1초씩** 걸립니다. '
     '`time sh /srv/lab/upload.sh` 로 확인하고, `curl -v` 로 한 파일을 올려 머리글을 보세요.\n\n'
     '서버는 고칠 수 없습니다. `upload.sh` 를 고쳐 **모든 파일이 그대로 올라가면서 전체가 2.5초 안에** 끝나게 하세요(채점이 스크립트를 직접 돌려 시간과 서버가 받은 내용을 봅니다).',
     '`curl -v` 출력에서 요청 머리글 가운데 본문을 보내기 전에 서버의 허락을 기다리게 하는 것을 찾으세요. 서버가 그 허락(100)을 보내지 않으면 curl 은 1초 기다립니다. curl 은 값을 비운 `-H \'이름:\'` 로 자동 머리글을 뺄 수 있습니다.',
     'time sh /srv/lab/upload.sh\ncurl -sv -o /dev/null --data-binary @"$(ls /srv/lab/out/*.bin | head -1)" http://localhost:8090/upload 2>&1 | grep -iE "expect|continue|done waiting"\n'
     "sed -i 's|curl -s -o /dev/null --data-binary|curl -s -o /dev/null -H \"Expect:\" --data-binary|' /srv/lab/upload.sh\n"
     'time sh /srv/lab/upload.sh\n\n'
     '# curl 7.81 은 1 MiB 를 넘는 본문에 Expect: 100-continue 를 붙이고 100 Continue 를 기다린다. 이 서버는 100 을 보내지 않아 매번 1초(--expect100-timeout) 뒤에야 본문을 보낸다',
     lab(P3, files={f'{L}/upload.sh': UP}, after='chmod 755 /srv/lab/upload.sh\n'),
     [chk('upload.sh 가 모든 파일을 그대로 올리고 2.5초 안에 끝난다', C3)])

# ---- 실습 4: nc 로 손으로 쓰는 요청
P4 = r'''A="ra-$(head -c 5 /dev/urandom | od -An -tx1 | tr -d ' \n')"; B="rb-$(head -c 5 /dev/urandom | od -An -tx1 | tr -d ' \n')"
echo $A > /var/tmp/.lab_a; echo $B > /var/tmp/.lab_b
printf '{"raw": {"a": "%s", "b": "%s"}}' $A $B > /srv/origin/conf.json
'''
C4A = (f'[ "$(grep -c "^HTTP/1.1 200" {L}/raw.txt)" = 2 ] && grep -qx "$(cat /var/tmp/.lab_a)" {L}/raw.txt && grep -qx "$(cat /var/tmp/.lab_b)" {L}/raw.txt')
C4B = (f"awk '$3 == \"/raw/a\" && $4 == 200 && tolower($6) !~ /curl/ {{a[$5] = 1}} $3 == \"/raw/b\" && $4 == 200 && tolower($6) !~ /curl/ && ($5 in a) {{ok = 1}} END {{exit !ok}}' {LOGD}/origin.log")
b.nt('nc 로 요청 두 개를 한 연결에 써 보내기',
     '이 터미널의 `localhost:8090` 은 HTTP/1.1 서버입니다(기록 `/var/log/commlab/origin.log`, 클라이언트 포트와 User-Agent 가 남음). '
     'curl 없이 `nc` 로 TCP 연결 **하나**를 열고, 그 안에 `GET /raw/a` 와 `GET /raw/b` 요청 두 개를 **이어서** 써 보내세요(첫 응답을 기다리지 않고 함께 보내는 파이프라이닝). '
     '서버가 돌려준 응답 두 개를 그대로 `/srv/lab/raw.txt` 에 저장하세요.\n\n'
     '먼저 `printf \'GET /raw/a HTTP/1.1\\r\\n\\r\\n\' | nc -q 1 127.0.0.1 8090` 처럼 머리글 없이 보내 보고 무엇이 빠졌는지 확인하세요.',
     '요청 줄과 머리글 줄은 `\\r\\n` 으로 끝나고, 빈 줄(`\\r\\n`)이 요청의 끝입니다. 두 요청을 `printf` 하나에 이어 쓰면 됩니다. 마지막 요청에 연결을 닫아 달라는 머리글을 붙이면 nc 가 기다리지 않고 끝납니다.',
     "printf 'GET /raw/a HTTP/1.1\\r\\nHost: localhost\\r\\n\\r\\nGET /raw/b HTTP/1.1\\r\\nHost: localhost\\r\\nConnection: close\\r\\n\\r\\n' | nc 127.0.0.1 8090 > /srv/lab/raw.txt\n"
     'cat /srv/lab/raw.txt\ntail -2 /var/log/commlab/origin.log   # 두 요청이 같은 port= 로 왔다\n\n'
     '# HTTP/1.1 은 Host 가 필수다(없으면 400). 파이프라이닝은 응답이 요청 순서대로만 와서 앞 응답이 느리면 뒤가 막힌다(HOL). 그래서 HTTP/2 의 스트림 다중화가 나왔다',
     lab(P4),
     [chk('raw.txt 에 200 응답 두 개와 두 토큰이 있다', C4A),
      chk('서버 기록에 curl 이 아닌 한 연결로 /raw/a 와 /raw/b 가 왔다', C4B)])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    5: '''# 문제 글대로 재현한 뒤 원 서버 기록을 보면 GET 으로 왔고 본문도 사라졌다
curl -sL -H "Content-Type: application/json" -d '{"item": "pen"}' http://localhost:9480/v1/orders
grep v2/orders /var/log/commlab/origin.log

# 301 을 받은 curl 은 POST 를 GET 으로 바꾼다. 308 은 메서드와 본문을 그대로 두고 옮기라는 뜻이다
```edit /srv/lab/haproxy.cfg
     bind 127.0.0.1:9480
-    http-request redirect location /v2/orders code 301 if { path /v1/orders }
+    http-request redirect location /v2/orders code 308 if { path /v1/orders }
     default_backend origin
```

sh /srv/lab/restart-proxy.sh
curl -sL -H "Content-Type: application/json" -d '{"item": "pen"}' http://localhost:9480/v1/orders   # {"created": 1, ...}

# 301·302 는 역사적으로 POST 를 GET 으로 바꿔 따라가는 클라이언트가 많다. 영구 이동은 308, 임시 이동은 307 이 메서드와 본문을 지킨다''',
    7: '''time sh /srv/lab/upload.sh
head -c 1500000 /dev/zero > /tmp/t.bin
curl -v -o /dev/null --data-binary @/tmp/t.bin http://localhost:8090/upload     # Expect: 100-continue 를 보내고 1초 기다린다

# 값이 빈 -H "Expect:" 는 그 머리글을 보내지 말라는 뜻이다
```edit /srv/lab/upload.sh
 for f in /srv/lab/out/*.bin; do
-  curl -s -o /dev/null --data-binary @"$f" -H "Content-Type: application/octet-stream" http://localhost:8090/upload || exit 1
+  curl -s -o /dev/null -H "Expect:" --data-binary @"$f" -H "Content-Type: application/octet-stream" http://localhost:8090/upload || exit 1
 done
```

time sh /srv/lab/upload.sh

# curl 7.81 은 1 MiB 를 넘는 본문에 Expect: 100-continue 를 붙이고 100 Continue 를 기다린다. 이 서버는 100 을 보내지 않아 매번 1초(--expect100-timeout) 뒤에야 본문을 보낸다''',
})

if __name__ == '__main__':
    preview(b)
