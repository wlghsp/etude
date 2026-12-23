import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from comm_lab import L, LOGD, put, setup
# 세트 1656: 서비스 간 통신 단원 180(HTTP/1.1 과 HTTP/2) 두 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-17 Jiho "계속 진행"(단원마다 두 번째 세트).
# 1650 은 ALPN·다중화·동시 스트림 한도·h2c 였다. 여기서는 연결을 오래 쓰는 쪽(keep-alive, 유휴 시간 제한), 응답 압축, 머리글 크기 한도를 프록시(HAProxy 2.4) 앞에서 다룬다.
# 실습마다 두 번째 HAProxy(127.0.0.1:9480 → 8080)를 /srv/lab/haproxy.cfg 로 띄우고, 학습자는 고친 뒤 /srv/lab/restart-proxy.sh 로 다시 띄운다(1652 실습 4 와 같은 방식).
# 실제로 확인한 것(HAProxy 2.4.30): option httpclose 면 curl 이 URL 셋에 연결 셋(num_connects 1·1·1), 빼면 1·0·0.
#   compression algo gzip + compression type application/json 이면 Accept-Encoding: gzip 요청에 content-encoding: gzip(chunked).
#   tune.bufsize 16384(기본)에서 7KB 쿠키 머리글 셋(21KB)은 400, 32768 이면 200(aiohttp 는 머리글 줄 하나 8190 바이트까지라 20KB 한 줄은 웹 서버가 400). timeout http-keep-alive 3s 면 1초 쉰 뒤 같은 연결은 되고 4초 쉬면 RemoteDisconnected.

DOCS = [{"title": "MDN: Connection management in HTTP/1.x", "url": "https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Connection_management_in_HTTP_1.x"},
        {"title": "HAProxy 2.4 설정 문서", "url": "https://docs.haproxy.org/2.4/configuration.html"},
        {"title": "MDN: Accept-Encoding", "url": "https://developer.mozilla.org/ko/docs/Web/HTTP/Reference/Headers/Accept-Encoding"}]
NOTE = ('이 터미널에는 실습 웹 서버(`localhost:8080`) 앞에 HAProxy 프록시 `http://localhost:9480` 가 있습니다. 프록시 설정은 `/srv/lab/haproxy.cfg` 이고, '
        '고친 뒤 `sh /srv/lab/restart-proxy.sh` 로 다시 띄웁니다(설정이 틀리면 오류를 보여 주고 멈춤).')

RESTART = r'''#!/bin/sh
# /srv/lab/haproxy.cfg 로 실습 프록시(127.0.0.1:9480)를 다시 띄운다
haproxy -c -q -f /srv/lab/haproxy.cfg || { haproxy -c -f /srv/lab/haproxy.cfg; exit 1; }
if [ -f /run/commlab/lab-haproxy.pid ]; then p=$(cat /run/commlab/lab-haproxy.pid); kill -0 "$p" 2>/dev/null && grep -q haproxy /proc/$p/cmdline 2>/dev/null && kill "$p"; sleep 0.3; fi
nohup sh -c 'exec haproxy -db -f /srv/lab/haproxy.cfg' >>/var/log/commlab/lab-haproxy.log 2>&1 &
echo $! > /run/commlab/lab-haproxy.pid
i=0; until nc -z 127.0.0.1 9480 2>/dev/null; do i=$((i+1)); [ $i -lt 25 ] || { echo "proxy did not start" >&2; exit 1; }; sleep 0.2; done
echo "proxy restarted"
'''


def cfg(glob='', dflt='', front=''):
    return ('global\n    log stdout format raw local0\n' + glob +
            'defaults\n    mode http\n    log global\n    option httplog\n    timeout connect 5s\n    timeout client 60s\n    timeout server 60s\n' + dflt +
            'frontend web\n    bind 127.0.0.1:9480\n' + front + '    default_backend app\nbackend app\n    server app 127.0.0.1:8080\n')


def lab(conf, body='', after=''):
    return setup('http', body=body, files={f'{L}/haproxy.cfg': conf, f'{L}/restart-proxy.sh': RESTART},
                 after='chmod 755 /srv/lab/restart-proxy.sh\nsh /srv/lab/restart-proxy.sh >/dev/null\n' + after)


b = SetBuilder(1656, 'HTTP/1.1 과 HTTP/2 2: 연결 재사용, 유휴 시간 제한, 응답 압축, 머리글 크기 한도',
               '연결을 한 번 맺고 오래 쓰는 것이 왜 중요한지 프록시 앞에서 확인합니다. 요청마다 연결을 끊는 설정을 고치고, 연결이 놀다가 끊기는 시간을 직접 재고, '
               'JSON 응답을 압축해 보내게 하고, 큰 쿠키 때문에 나는 400 오류를 고칩니다.',
               'linux-comm', '서비스 간 통신', 180, 15, '🔗', DOCS, 1656)
b.use_case = '프록시·로드밸런서 뒤에서 연결이 자꾸 새로 맺히거나, 응답이 너무 크거나, 큰 쿠키·토큰 때문에 400 이 날 때 설정으로 원인을 고칠 수 있어요.'

b.choice('연결을 다시 쓰면 줄어드는 것',
         'HTTPS 로 같은 서버에 요청 10개를 보냅니다. 요청마다 연결을 새로 맺을 때와 연결 하나를 계속 쓸 때(keep-alive)를 비교하면, 연결을 다시 쓸 때 줄어드는 것은?',
         '새 연결마다 데이터를 보내기 전에 해야 하는 일을 떠올려 보세요.',
         ['TCP·TLS 연결 준비 왕복과 CPU', '응답 본문의 크기와 압축에 드는 시간', '서버가 요청 하나를 처리하는 데 쓰는 시간', 'DNS 조회 결과가 캐시에 머무는 시간'], 0,
         '새 연결마다 TCP 3단계 악수와 TLS 악수(인증서 검증·키 교환)가 필요해 왕복이 몇 번 더 들고 CPU 도 씁니다. 연결을 다시 쓰면 이 비용을 처음 한 번만 냅니다. '
         'TCP 혼잡 창도 이미 커져 있어 첫 응답부터 빨리 보냅니다. 본문 크기나 서버 처리 시간은 그대로입니다.')
b.choice('유휴 연결 시간 제한이 어긋날 때',
         '앱의 HTTP 클라이언트는 쉬는 연결을 60초 동안 들고 있다가 다시 쓰는데, 앞의 로드밸런서는 30초 쉰 연결을 끊습니다. 가끔 생기는 일은?',
         '35초 쉰 연결을 클라이언트가 다시 쓰려 하면 어떻게 될까요?',
         ['이미 끊긴 연결에 보내 간헐적으로 연결 오류가 난다', '로드밸런서가 끊긴 연결을 자동으로 다시 이어 준다', '요청이 30초씩 늦게 도착하지만 오류는 없다', '클라이언트가 늘 새 연결만 맺어 오류는 없다'], 0,
         '끊긴 줄 모르는 연결로 보내면 connection reset·EOF 같은 오류가 납니다. 드물고 불규칙해서 찾기 어렵습니다. '
         '클라이언트 유휴 시간을 서버·로드밸런서보다 **짧게** 두는 것이 원칙이고, 멱등한 요청은 연결 오류 때 한 번 다시 보내게 합니다.')
b.choice('HTTP/2 의 머리글 압축',
         'HTTP/1.1 은 요청마다 같은 쿠키·User-Agent 머리글을 글자 그대로 다시 보냅니다. HTTP/2 의 HPACK 은 이것을 어떻게 줄이나?',
         '양쪽이 이미 주고받은 머리글을 기억해 둔다면 무엇을 보내면 될까요?',
         ['양쪽이 공유하는 표의 번호만 보낸다', '머리글을 본문과 합쳐 한 번에 gzip 한다', '쿠키를 서버에 저장하고 보내지 않는다', '머리글을 첫 요청에만 보내고 끝낸다'], 0,
         'HPACK 은 연결마다 양쪽이 같은 머리글 표(정적 표 + 동적 표)를 두고, 이미 보낸 이름·값은 표의 번호로 보냅니다. 새 값은 허프만 부호로 줄입니다. '
         '머리글을 gzip 으로 압축하던 SPDY 방식은 CRIME 공격(압축 길이로 비밀 추측)에 약해 HPACK 이 따로 만들어졌습니다. HTTP/3 는 비슷한 QPACK 을 씁니다.')
b.fill('압축을 주고받는 머리글',
       '클라이언트가 압축된 응답을 받을 수 있다고 알리고, 서버가 압축해서 보냈다고 알리는 머리글입니다. 빈칸을 채우세요.',
       '요청 쪽은 "받아들일 수 있는" 인코딩, 응답 쪽은 "본문에 쓴" 인코딩입니다.',
       'GET /events HTTP/1.1\nHost: api.example.com\n{0}: gzip, br\n\nHTTP/1.1 200 OK\nContent-Type: application/json\n{1}: gzip\nTransfer-Encoding: chunked',
       ['Accept-Encoding', 'Content-Encoding', 'Transfer-Encoding', 'Accept', 'Content-Type', 'TE'], [0, 1],
       '`Accept-Encoding` 으로 클라이언트가 풀 수 있는 방식을 알리면, 서버·프록시는 그중 하나로 압축하고 `Content-Encoding` 에 적습니다. '
       '`Transfer-Encoding: chunked` 는 전체 길이를 모른 채 조각으로 보낸다는 뜻으로, 압축과는 다른 층입니다(압축 결과 길이를 미리 모르니 함께 쓰는 일이 많음).')

# ---- 실습 1: 요청마다 끊는 프록시
CONNS = ('curl -s -o /dev/null -o /dev/null -o /dev/null -o /dev/null -w "%{num_connects}\\n" '
         'http://localhost:9480/ http://localhost:9480/events http://localhost:9480/stats http://localhost:9480/ | awk \'{s += $1} END {print s}\'')
b.nt('요청마다 새로 맺히는 연결 고치기',
     NOTE + '\n\n클라이언트가 같은 프록시에 요청을 이어 보내는데, 요청마다 연결이 새로 맺힙니다. 확인해 보세요:\n'
     '```\ncurl -s -o /dev/null -o /dev/null -o /dev/null -w "%{num_connects}\\n" http://localhost:9480/ http://localhost:9480/events http://localhost:9480/stats\n```\n'
     '(`num_connects` 는 그 요청을 위해 새로 맺은 연결 수. 연결을 다시 쓰면 0)\n\n'
     '프록시 설정을 고쳐 **연결 하나로 이어 보내지게** 하세요. 채점은 URL 4개를 한 번에 보내 새 연결이 모두 1개인지 봅니다.',
     '`/srv/lab/haproxy.cfg` 에서 응답마다 연결을 닫게 하는 옵션을 찾으세요. HAProxy 2.x 의 기본 동작은 keep-alive 입니다.',
     'grep -n option /srv/lab/haproxy.cfg\nsed -i "/option httpclose/d" /srv/lab/haproxy.cfg\nsh /srv/lab/restart-proxy.sh\n'
     'curl -s -o /dev/null -o /dev/null -o /dev/null -w "%{num_connects}\\n" http://localhost:9480/ http://localhost:9480/events http://localhost:9480/stats   # 1 0 0\n\n'
     '# option httpclose 는 응답마다 양쪽 연결을 닫는다. 요청마다 TCP(와 TLS) 악수를 다시 하게 된다',
     lab(cfg(dflt='    option httpclose\n')),
     [chk('URL 4개가 연결 하나로 간다', f'[ "$({CONNS})" = 1 ]')])

# ---- 실습 2: JSON 응답 압축
GZ = ('curl -s -H "Accept-Encoding: gzip" -D /tmp/.h -o /tmp/.b "http://localhost:9480/events" && grep -qi "^content-encoding: gzip" /tmp/.h && '
      'gzip -t /tmp/.b && [ "$(gzip -dc /tmp/.b | jq length)" -ge 1 ] && '
      'curl -s -D /tmp/.h2 -o /dev/null "http://localhost:9480/events" && ! grep -qi "^content-encoding" /tmp/.h2')
b.nt('큰 JSON 응답을 압축해 보내기',
     NOTE + '\n\n`/events` 는 이벤트가 쌓일수록 큰 JSON 을 돌려줍니다. 웹 서버는 압축을 하지 않으니 **프록시에서** 압축하게 하세요.\n'
     '- `Accept-Encoding: gzip` 을 보낸 요청에는 gzip 으로 압축해 보낸다(`Content-Encoding: gzip`).\n- 압축을 말하지 않은 요청에는 그대로 보낸다.\n'
     '- 대상은 JSON(`application/json`) 응답이다.\n\n'
     '고친 뒤 `curl -s -H "Accept-Encoding: gzip" -D - -o /tmp/b http://localhost:9480/events` 와 `--compressed` 로 확인해 보세요.',
     'HAProxy 의 `compression algo`, `compression type` 설정을 frontend(또는 backend)에 넣으세요. 압축 여부는 요청의 Accept-Encoding 을 보고 HAProxy 가 알아서 정합니다.',
     "sed -i 's/^frontend web$/frontend web\\n    compression algo gzip\\n    compression type application\\/json/' /srv/lab/haproxy.cfg\n"
     'sh /srv/lab/restart-proxy.sh\n'
     'curl -s -H "Accept-Encoding: gzip" -D - -o /tmp/b http://localhost:9480/events | grep -i encoding\n'
     'ls -l /tmp/b; curl -s http://localhost:9480/events | wc -c     # 압축 전후 크기 비교\n\n'
     '# 압축은 CPU 를 써서 네트워크를 아낀다. 이미 압축된 이미지·zip 은 대상에서 뺀다(compression type 으로 고른다)',
     lab(cfg(), body=put(f'{L}/http.json', '{"event_ms": 100}') + '\n', after='sleep 2\n'),
     [chk('gzip 을 원하는 요청에만 gzip 으로 보낸다', GZ)])

# ---- 실습 3: 유휴 연결이 끊기는 시간 재기
S3 = setup('http', files={f'{L}/haproxy.cfg': cfg(), f'{L}/restart-proxy.sh': RESTART}, after=r'''N=$(shuf -n1 -e 3 5 7); echo $N > /var/tmp/.lab_n
sed -i "s/^    timeout server 60s$/    timeout server 60s\n    timeout http-keep-alive ${N}s/" /srv/lab/haproxy.cfg
sh /srv/lab/restart-proxy.sh >/dev/null
rm -f /srv/lab/haproxy.cfg /srv/lab/restart-proxy.sh
''')
b.nt('쉬는 연결이 몇 초 만에 끊기는지 재기',
     '이 터미널의 `http://localhost:9480` 은 HAProxy 프록시입니다. 설정 파일은 볼 수 없습니다. '
     '클라이언트의 연결 풀 유휴 시간을 프록시보다 짧게 맞추려고, **프록시가 쉬는 연결을 몇 초 만에 끊는지** 직접 재려 합니다.\n\n'
     '같은 연결로 요청을 하나 보내고, 몇 초 쉬었다가 같은 연결로 다시 보내 보세요. 쉬는 시간을 늘려 가며 끊기기 시작하는 지점을 찾아, '
     '그 시간 제한(초, 정수)을 `/srv/lab/idle.txt` 에 적으세요.',
     'curl 은 요청 사이에 쉬지 못합니다. 파이썬 `http.client.HTTPConnection` 은 연결을 다시 쓰고, 끊긴 연결로 보내면 `RemoteDisconnected` 같은 예외가 납니다. 매번 새 연결로 시작해 시험하세요. `(printf 요청; sleep 초; printf 요청) | nc` 처럼 셸로 해도 됩니다.',
     "python3 - <<'PY'\nimport http.client, time\n"
     "for s in range(1, 9):\n    c = http.client.HTTPConnection('localhost', 9480)\n    c.request('GET', '/'); c.getresponse().read()\n    time.sleep(s)\n"
     "    try:\n        c.request('GET', '/'); c.getresponse().read(); print(s, 'reused')\n"
     "    except Exception as e:\n        print(s, 'closed', type(e).__name__); open('/srv/lab/idle.txt', 'w').write(str(s - 1) + '\\n'); break\nPY\ncat /srv/lab/idle.txt\n\n"
     '# 클라이언트 풀의 유휴 시간(예: keepAliveTimeout, idle timeout)을 이 값보다 짧게 두면 끊긴 연결을 다시 쓰는 오류가 사라진다',
     S3,
     [chk('유휴 시간 제한을 1초 안으로 맞게 쟀다', 'N=$(cat /var/tmp/.lab_n); A=$(tr -d "[:space:]" < /srv/lab/idle.txt); [ -n "$A" ] && [ "$A" -ge $((N - 1)) ] 2>/dev/null && [ "$A" -le $((N + 1)) ]')])

# ---- 실습 4: 큰 쿠키로 나는 400
BIG = ('C=$(head -c 7000 /dev/zero | tr "\\0" c); [ "$(curl -s -o /dev/null -w "%{http_code}" -H "Cookie: a=$C" -H "Cookie: b=$C" -H "Cookie: c=$C" http://localhost:9480/)" = 200 ] && '
       '[ "$(curl -s -o /dev/null -w "%{http_code}" http://localhost:9480/)" = 200 ]')
b.nt('큰 쿠키를 보내면 400 이 나는 문제 고치기',
     NOTE + '\n\n로그인 토큰을 쿠키에 담는 서비스에서, 권한이 많은 사용자만 프록시에서 `400 Bad Request` 를 받습니다. 그 사용자는 7KB 쿠키 셋, 모두 약 21KB 를 보냅니다. 재현:\n'
     '```\nC=$(head -c 7000 /dev/zero | tr \'\\0\' c)\ncurl -s -o /dev/null -w "%{http_code}\\n" -H "Cookie: a=$C" -H "Cookie: b=$C" -H "Cookie: c=$C" http://localhost:9480/\n```\n'
     '프록시 설정을 고쳐 **이 요청도 200** 이 되게 하세요(웹 서버는 머리글 줄 하나에 8KB 까지 받으므로 이 요청을 받습니다). 프록시 기록 `/var/log/commlab/lab-haproxy.log` 도 보세요.',
     'HAProxy 는 요청 머리글 전체를 버퍼 하나에 담습니다. 그 버퍼 크기를 정하는 global 설정(`tune.` 으로 시작)을 찾으세요. 머리글이 담길 몫은 버퍼에서 `tune.maxrewrite` 를 뺀 만큼입니다.',
     'tail -3 /var/log/commlab/lab-haproxy.log      # 400 이 프록시에서 났다(<BADREQ>)\n'
     "sed -i 's/tune.bufsize 16384/tune.bufsize 32768/' /srv/lab/haproxy.cfg\nsh /srv/lab/restart-proxy.sh\n"
     'C=$(head -c 7000 /dev/zero | tr \'\\0\' c)\ncurl -s -o /dev/null -w "%{http_code}\\n" -H "Cookie: a=$C" -H "Cookie: b=$C" -H "Cookie: c=$C" http://localhost:9480/\n\n'
     '# 버퍼를 키우면 연결마다 메모리를 더 쓴다. 근본적으로는 큰 토큰을 쿠키에 넣지 않고 서버 쪽 세션 id 만 보내는 편이 낫다',
     lab(cfg(glob='    tune.bufsize 16384\n')),
     [chk('21KB 쿠키 요청과 보통 요청이 모두 200 이다', BIG)])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: '''# option httpclose 는 응답마다 연결을 닫는다. 이 줄을 지운다
```edit /srv/lab/haproxy.cfg
     timeout server 60s
-    option httpclose
 frontend web
```

sh /srv/lab/restart-proxy.sh
curl -s -o /dev/null -o /dev/null -o /dev/null -w "%{num_connects}\\n" http://localhost:9480/ http://localhost:9480/events http://localhost:9480/stats   # 1 0 0

# option httpclose 는 응답마다 양쪽 연결을 닫는다. 요청마다 TCP(와 TLS) 악수를 다시 하게 된다''',
    6: '''# 압축 방법과 압축할 응답의 종류를 적는다
```edit /srv/lab/haproxy.cfg
 frontend web
     bind 127.0.0.1:9480
+    compression algo gzip
+    compression type application/json
     default_backend app
```

sh /srv/lab/restart-proxy.sh
curl -s -H "Accept-Encoding: gzip" -D - -o /tmp/b http://localhost:9480/events
ls -l /tmp/b
curl -s http://localhost:9480/events | wc -c     # 압축하지 않은 크기

# 압축은 CPU 를 써서 네트워크를 아낀다. 이미 압축된 이미지·zip 은 대상에서 뺀다(compression type 으로 고른다)''',
    7: EX + '''# 요청을 보내고 3초 쉰 뒤 같은 연결로 한 번 더 보낸다. 2 가 나오면 응답이 둘이니 연결이 살아 있던 것이다
R='GET / HTTP/1.1\\r\\nHost: localhost\\r\\n\\r\\n'
(printf "$R"; sleep 3; printf "$R"; sleep 0.5) | nc -q 1 localhost 9480 | grep -c "HTTP/1.1 200"

# 쉬는 초만 늘려 다시 해 본다. 4초에서는 1 이 나온다
(printf "$R"; sleep 4; printf "$R"; sleep 0.5) | nc -q 1 localhost 9480 | grep -c "HTTP/1.1 200"

# 2 가 나온 마지막 초를 적는다
echo 3 > /srv/lab/idle.txt

# 클라이언트 풀의 유휴 시간(예: keepAliveTimeout, idle timeout)을 이 값보다 짧게 두면 끊긴 연결을 다시 쓰는 오류가 사라진다''',
    8: '''tail -n 3 /var/log/commlab/lab-haproxy.log      # 400 이 프록시에서 났다(<BADREQ>)

# 머리글 전체가 버퍼 하나에 들어가야 한다. 21KB 가 들어가게 키운다
```edit /srv/lab/haproxy.cfg
     log stdout format raw local0
-    tune.bufsize 16384
+    tune.bufsize 32768
 defaults
```

sh /srv/lab/restart-proxy.sh
C=$(head -c 7000 /dev/zero | tr '\\0' c)
curl -s -o /dev/null -w "%{http_code}\\n" -H "Cookie: a=$C" -H "Cookie: b=$C" -H "Cookie: c=$C" http://localhost:9480/

# 버퍼를 키우면 연결마다 메모리를 더 쓴다. 근본적으로는 큰 토큰을 쿠키에 넣지 않고 서버 쪽 세션 id 만 보내는 편이 낫다''',
})

if __name__ == '__main__':
    preview(b)
