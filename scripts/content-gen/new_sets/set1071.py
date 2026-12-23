import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1071: 시스템 설계 단원 87(트래픽 급증과 요청 한도) 실습 2 — 진짜 HAProxy 로 한도를 건다. 865 뒤에 둔다.
# 근거: 2026-12-05 실습 비율 보강(Jiho "진행하시죠", 시스템 설계 19.3% → 29% 목표). 단원 87 은 16%(퀴즈 863·864, 실습 865).
#   번호 1070~1099 (1050~1059 소진, 1063~1069 는 OpenStack 몫).
# 비교한 세트: 863(키 단위 한도·같은 IP 300명·429·재시도 몰림 퀴즈), 864(줄·우선순위 거절·비용 다른 요청 퀴즈), 865(Redis INCR 사용자 한도·동시 처리 수·비밀번호 시도, 셸 앱),
#   84(미들웨어: HAProxy 로 IP 단위 429), 1025(HAProxy maxconn·timeout queue), 788(장애 격리: /report 가 /health 를 막음).
#   겹치지 않게: IP 가 아니라 API 키 단위 한도(같은 NAT 뒤 사용자들), 429 에 Retry-After 붙이기, 붐빌 때 덜 중요한 경로(추천)부터 거절하기를 다룬다.
# 샌드박스 linux(etude-linux: haproxy 2.4·curl·perl). 느린 백엔드는 perl 한 줄 서버(응답 전 1.5초).

C = "/srv/haproxy/haproxy.cfg"
STOP = ("pkill -x haproxy 2>/dev/null; pkill -f 'bin/etude-httpd 90[0]' 2>/dev/null; pkill -f '^perl /srv/slow.pl' 2>/dev/null; sleep 0.5; "
        "rm -rf /srv/haproxy /tmp/*.txt; mkdir -p /srv/haproxy")
FAST = "nohup etude-httpd 9001 A >/dev/null 2>&1 &"
SLOW_PL = ('use IO::Socket::INET; $SIG{CHLD}="IGNORE"; my $s=IO::Socket::INET->new(LocalPort=>9003,Listen=>50,ReuseAddr=>1) or die; '
           'while(my $c=$s->accept){ if(!fork){ my $l; while(defined($l=<$c>)){ last if $l=~/^\\r?$/ } select(undef,undef,undef,1.5); '
           'print $c "HTTP/1.0 200 OK\\r\\nContent-Length: 2\\r\\n\\r\\nOK"; close $c; exit } close $c }\n')
SLOW = f"echo {base64.b64encode(SLOW_PL.encode()).decode()} | base64 -d > /srv/slow.pl; nohup perl /srv/slow.pl >/dev/null 2>&1 &"
START = f"sleep 1; haproxy -D -f {C} -p /run/haproxy.pid; sleep 1"
RELOAD = f"haproxy -c -f {C} && haproxy -D -f {C} -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)"

def put(text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {C}"

HEAD = """global
    stats socket /run/haproxy.sock mode 600 level admin

defaults
    mode http
    timeout connect 2s
    timeout client 30s
    timeout server 30s
    timeout queue 20s
"""

C1 = HEAD + """
# API 는 회사 NAT 뒤에서도 쓰인다. 지금은 보내는 IP 하나에 10초당 10건까지만 받는다
backend per_client
    stick-table type ip size 10k expire 10s store http_req_rate(10s)

frontend api
    bind *:8080
    http-request track-sc0 src table per_client
    http-request deny deny_status 429 if { sc_http_req_rate(0) gt 10 }
    default_backend app

backend app
    server a1 127.0.0.1:9001
"""
C2 = HEAD + """
backend per_key
    stick-table type string len 64 size 10k expire 10s store http_req_rate(10s)

frontend api
    bind *:8080
    http-request track-sc0 req.hdr(X-Api-Key) table per_key
    http-request deny deny_status 429 if { sc_http_req_rate(0) gt 10 }
    default_backend app

backend app
    server a1 127.0.0.1:9001
"""
C3 = HEAD + """
frontend shop
    bind *:8080
    default_backend app

# 서버는 한 번에 4건만 처리하고, 나머지는 줄을 선다
backend app
    server s1 127.0.0.1:9003 maxconn 4
"""

def burst(key, n):
    return f"for i in $(seq 1 {n}); do curl -s -o /dev/null -w '%{{http_code}}\\n' -H \"X-Api-Key: {key}\" http://127.0.0.1:8080/items; done"

b = SetBuilder(1071, '요청 한도 실습 2: API 키 단위 한도, 429 에 Retry-After, 붐빌 때 추천부터 거절',
               '진짜 HAProxy 로 요청 한도를 다룹니다. 같은 회사 NAT 뒤에서 오는 여러 고객이 IP 하나로 묶여 함께 막히는 한도를 API 키 단위로 바꾸고, '
               '429 응답에 언제 다시 오라는 Retry-After 를 붙이고, 서버가 붐빌 때 결제는 받고 추천 요청부터 바로 거절하게 만듭니다.',
               'linux', '시스템 설계', 87, 0, '🚦',
               [{"title": "HAProxy: Rate limiting", "url": "https://www.haproxy.com/documentation/haproxy-configuration-tutorials/traffic-policing/"},
                {"title": "HAProxy 2.4 configuration manual", "url": "https://docs.haproxy.org/2.4/configuration.html"},
                {"title": "RFC 9110: Retry-After", "url": "https://www.rfc-editor.org/rfc/rfc9110#field.retry-after"}], 1071)
b.use_case = 'API 한도가 엉뚱한 사람까지 막거나, 붐빌 때 중요한 요청까지 같이 느려질 때 로드 밸런서 설정으로 고칠 수 있어요.'

# 1 IP 가 아니라 API 키 단위
S1 = STOP + "; " + FAST + " " + put(C1) + "; " + START
K = 'a=k$(date +%N); c=k$(date +%N)x'
b.nt('같은 NAT 뒤 고객들이 함께 막힌다: API 키 단위 한도로 바꾸기',
     f'`{C}` 의 HAProxy 는 보내는 **IP** 하나에 10초당 10건까지만 받습니다. 그런데 큰 고객사의 직원들이 회사 NAT 하나(같은 IP)로 들어와, 한 사람이 많이 부르면 **다른 고객의 요청까지 429** 를 받습니다.\n\n'
     '한도를 요청 헤더 **`X-Api-Key`** 값마다 10초당 10건으로 바꾸세요. 한 키가 한도를 넘어도 다른 키는 계속 받아야 합니다. 설정을 고친 뒤 HAProxy 에 반영하세요(포트 8080 그대로).\n\n'
     '확인: `for i in $(seq 15); do curl -s -o /dev/null -w "%{http_code} " -H "X-Api-Key: a" http://127.0.0.1:8080/; done; curl -s -o /dev/null -w "%{http_code}\\n" -H "X-Api-Key: b" http://127.0.0.1:8080/`',
     'stick-table 의 `type ip` 는 IP 를 키로 씁니다. 문자열을 키로 쓰려면 `type string len 64` 로 바꾸고, `track-sc0` 에 `src` 대신 헤더 값을 주는 표본 함수 `req.hdr(X-Api-Key)` 를 씁니다. '
     f'반영: `{RELOAD}`',
     f"sed -i 's/stick-table type ip size/stick-table type string len 64 size/; s/track-sc0 src table/track-sc0 req.hdr(X-Api-Key) table/' {C}\n{RELOAD}\n"
     "for i in $(seq 15); do curl -s -o /dev/null -w '%{http_code} ' -H 'X-Api-Key: a' http://127.0.0.1:8080/; done; echo\n"
     "curl -s -o /dev/null -w '%{http_code}\\n' -H 'X-Api-Key: b' http://127.0.0.1:8080/\n\n"
     "# IP 한도는 NAT·프록시 뒤의 여러 사람을 한 명으로 센다. 로그인 전이면 IP, 로그인 뒤면 사용자·API 키처럼 '누구' 를 가장 잘 나타내는 값으로 센다.\n"
     "# 헤더가 없는 요청은 키가 비어 따로 세지지 않으니, 실제로는 키 없는 요청을 먼저 401 로 막거나 IP 한도를 함께 둔다",
     S1,
     [chk('한 키는 10초에 10건까지만 받고 나머지는 429 다', K + '; r=$(' + burst('$a', 14) + '); [ "$(echo "$r" | grep -c 200)" = 10 ] && [ "$(echo "$r" | grep -c 429)" = 4 ]'),
      chk('한 키가 한도를 넘어도 다른 키는 200 이다', K + '; ' + burst('$a', 14) + ' >/dev/null; [ "$(' + burst('$c', 5) + ' | grep -c 200)" = 5 ]')])

# 2 429 에 Retry-After
S2 = STOP + "; " + FAST + " " + put(C2) + "; " + START
b.nt('429 에 언제 다시 오라고 알려 주기(Retry-After)',
     f'`{C}` 는 API 키마다 10초당 10건을 넘으면 429 를 돌려줍니다. 그런데 앱들이 429 를 받고 바로 다시 보내 더 몰립니다.\n\n'
     '한도를 넘어 받는 **429 응답에만** 헤더 **`Retry-After: 10`** 이 붙게 설정을 고쳐 반영하세요. 정상(200) 응답에는 붙으면 안 되고, 한도 동작은 그대로(한 키당 10초에 정확히 10건 통과)여야 합니다.',
     '`http-request deny` 대신 응답을 직접 만드는 `http-request return status 429 hdr Retry-After 10 if ...` 를 쓰거나, '
     '나가는 응답을 고치는 `http-after-response set-header Retry-After 10 if { status 429 }` 를 frontend 에 더할 수 있습니다(HAProxy 2.2 이상). '
     f'반영: `{RELOAD}`',
     f"sed -i '/http-request deny deny_status 429/a\\    http-after-response set-header Retry-After 10 if {{ status 429 }}' {C}\n{RELOAD}\n"
     "for i in $(seq 12); do curl -s -o /dev/null -w '%{http_code} ' -H 'X-Api-Key: a' http://127.0.0.1:8080/; done; echo\n"
     "curl -si -H 'X-Api-Key: a' http://127.0.0.1:8080/ | head -5\n\n"
     "# Retry-After 는 초 수(또는 날짜)로 다시 와도 되는 때를 알린다. 클라이언트는 이 값에 무작위 지연(jitter)을 더해 한꺼번에 다시 오지 않게 한다",
     S2,
     [chk('한도를 넘은 429 응답에 Retry-After: 10 이 있다',
          'a=k$(date +%N); for i in $(seq 1 12); do curl -s -o /dev/null -H "X-Api-Key: $a" http://127.0.0.1:8080/; done; '
          'h=$(curl -si -H "X-Api-Key: $a" http://127.0.0.1:8080/ | tr -d "\\r"); echo "$h" | head -1 | grep -q " 429" && echo "$h" | grep -qix "retry-after: 10"'),
      chk('정상 응답에는 Retry-After 가 없다',
          'a=k$(date +%N)y; h=$(curl -si -H "X-Api-Key: $a" http://127.0.0.1:8080/ | tr -d "\\r"); echo "$h" | head -1 | grep -q " 200" && ! echo "$h" | grep -qi "^retry-after:"'),
      chk('한도는 그대로(10초당 10건)다',
          'a=k$(date +%N)z; [ "$(' + burst('$a', 13) + ' | grep -c 200)" = 10 ]')])

# 3 붐빌 때 추천부터 거절
S3 = STOP + "; " + SLOW + " " + put(C3) + "; " + START
FILL = "for i in 1 2 3 4 5 6; do curl -s -o /dev/null -m 15 http://127.0.0.1:8080/pay & done; sleep 0.5; "
b.nt('붐빌 때 결제는 받고 추천부터 바로 거절하기',
     f'`{C}` 의 쇼핑몰 서버는 한 번에 4건만 처리하고(`maxconn 4`), 넘치는 요청은 줄을 섭니다. 요청 하나는 약 1.5초 걸립니다. 행사 때 `/recommend`(추천) 요청이 몰려 줄이 길어지자 **`/pay`(결제)까지 오래 기다립니다**.\n\n'
     'HAProxy 설정을 고쳐서 **서버가 꽉 차 줄이 생긴 동안에는 `/recommend` 로 시작하는 요청을 줄에 세우지 말고 곧바로 503 으로 거절**하게 하세요. `/pay` 는 붐빌 때도 줄을 서서 처리되어야 하고, 한가할 때는 `/recommend` 도 정상(200)이어야 합니다.',
     '지금 줄에 선 요청 수는 표본 함수 `queue(app)`, 처리 중인 연결 수는 `be_conn(app)` 으로 읽습니다. frontend 에 '
     '`http-request deny deny_status 503 if { path_beg /recommend } { queue(app) gt 0 }` 처럼 경로 조건과 붐빔 조건을 함께 겁니다(`be_conn(app) ge 4` 도 됩니다). '
     f'반영: `{RELOAD}`',
     f"sed -i '/default_backend app/i\\    http-request deny deny_status 503 if {{ path_beg /recommend }} {{ be_conn(app) ge 4 }}' {C}\n{RELOAD}\n"
     "for i in 1 2 3 4 5 6; do curl -s -o /dev/null http://127.0.0.1:8080/pay & done; sleep 0.5\n"
     "curl -s -o /dev/null -w 'recommend %{http_code} %{time_total}s\\n' http://127.0.0.1:8080/recommend\n"
     "curl -s -o /dev/null -w 'pay %{http_code} %{time_total}s\\n' http://127.0.0.1:8080/pay\nwait\n\n"
     "# 과부하 때 모든 요청을 똑같이 기다리게 하면 중요한 요청까지 늦어진다. 덜 중요한 요청을 먼저, 빨리 거절해(load shedding) 남은 자원을 중요한 요청에 쓴다",
     S3,
     [chk('한가할 때는 /recommend 가 200 이다', '[ "$(curl -s -o /dev/null -m 5 -w "%{http_code}" http://127.0.0.1:8080/recommend)" = 200 ]'),
      chk('붐빌 때 /recommend 는 1초 안에 503 이다',
          FILL + 'r=$(curl -s -o /dev/null -m 1 -w "%{http_code}" http://127.0.0.1:8080/recommend); wait; [ "$r" = 503 ]'),
      chk('붐빌 때도 /pay 는 줄을 서서 200 이다',
          FILL + 'r=$(curl -s -o /dev/null -m 10 -w "%{http_code}" http://127.0.0.1:8080/pay); wait; [ "$r" = 200 ]')])

b.choice('Retry-After 를 받은 앱 1만 개가 모두 정확히 10초 뒤에 다시 온다',
         '429 에 `Retry-After: 10` 을 붙였더니 앱 1만 개가 모두 정확히 10초 뒤에 한꺼번에 다시 와서 또 한도에 걸립니다. 앱 쪽에서 가장 알맞은 대응은?',
         '모두가 같은 시각에 오지 않게 하려면 무엇을 섞어야 할까요?',
         ['Retry-After 이상 기다리되 각자 무작위 지연(jitter)을 더하고, 계속 실패하면 간격을 늘린다', 'Retry-After 를 무시하고 1초마다 다시 보낸다', '모두 정확히 10초를 지키면 서버가 알아서 나눠 처리한다', '429 를 받으면 같은 요청을 동시에 두 번 보내 하나라도 통과하게 한다'], 0,
         '같은 값을 받은 클라이언트가 같은 때 다시 오면 몰림이 그대로 옮겨 갑니다(thundering herd). 기다릴 최소 시간은 지키고 무작위 지연을 더해 흩고, 계속 실패하면 지수적으로 늘려(backoff) 서버가 회복할 틈을 줍니다.')

b.fill('헤더 값마다 세는 stick-table',
       'HAProxy 에서 IP 가 아니라 `X-Api-Key` 헤더 값마다 요청 수를 세려 합니다. stick-table 의 종류와 추적 값의 빈칸을 고르세요.',
       'IP 가 아니라 글자를 키로 쓰는 표 종류와, 요청 헤더를 꺼내는 표본 함수입니다.',
       'stick-table type {0} len 64 size 10k expire 10s store http_req_rate(10s)\nhttp-request track-sc0 {1}',
       ['string', 'req.hdr(X-Api-Key)', 'ip', 'src', 'integer'], [0, 1],
       '`type string len 64` 는 64바이트까지의 문자열을 키로 쓰는 표이고, `req.hdr(X-Api-Key)` 는 요청의 그 헤더 값을 꺼냅니다. `type ip` 와 `src` 는 보내는 IP 를 키로 써서 NAT 뒤 사용자들을 한 명으로 셉니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# 세는 기준을 IP(src)에서 X-Api-Key 헤더로 바꾼다. 표에 담는 키의 종류도 글자(string)로 바꾼다
```edit /srv/haproxy/haproxy.cfg
 backend per_client
-    stick-table type ip size 10k expire 10s store http_req_rate(10s)
+    stick-table type string len 64 size 10k expire 10s store http_req_rate(10s)
 
```

```edit /srv/haproxy/haproxy.cfg
     bind *:8080
-    http-request track-sc0 src table per_client
+    http-request track-sc0 req.hdr(X-Api-Key) table per_client
     http-request deny deny_status 429 if { sc_http_req_rate(0) gt 10 }
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
for i in $(seq 15); do curl -s -o /dev/null -w '%{http_code} ' -H 'X-Api-Key: a' http://127.0.0.1:8080/; done; echo
curl -s -o /dev/null -w '%{http_code}\\n' -H 'X-Api-Key: b' http://127.0.0.1:8080/

# IP 한도는 NAT·프록시 뒤의 여러 사람을 한 명으로 센다. 로그인 전이면 IP, 로그인 뒤면 사용자·API 키처럼 '누구' 를 가장 잘 나타내는 값으로 센다.
# 헤더가 없는 요청은 키가 비어 따로 세지지 않으니, 실제로는 키 없는 요청을 먼저 401 로 막거나 IP 한도를 함께 둔다''',
    2: '''# 상태가 429 인 응답에 Retry-After 헤더를 붙인다. HAProxy 가 스스로 만든 응답이라 http-response 가 아니라 http-after-response 로 붙인다
```edit /srv/haproxy/haproxy.cfg
     http-request deny deny_status 429 if { sc_http_req_rate(0) gt 10 }
+    http-after-response set-header Retry-After 10 if { status 429 }
     default_backend app
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
for i in $(seq 12); do curl -s -o /dev/null -w '%{http_code} ' -H 'X-Api-Key: a' http://127.0.0.1:8080/; done; echo
curl -si -H 'X-Api-Key: a' http://127.0.0.1:8080/ | head -5

# Retry-After 는 초 수(또는 날짜)로 다시 와도 되는 때를 알린다. 클라이언트는 이 값에 무작위 지연(jitter)을 더해 한꺼번에 다시 오지 않게 한다''',
    3: '''# 추천 주소이고 backend 에 붙은 연결이 4개 이상이면 바로 503 으로 거절한다
```edit /srv/haproxy/haproxy.cfg
     bind *:8080
+    http-request deny deny_status 503 if { path_beg /recommend } { be_conn(app) ge 4 }
     default_backend app
```

haproxy -c -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
for i in 1 2 3 4 5 6; do curl -s -o /dev/null http://127.0.0.1:8080/pay & done; sleep 0.5; curl -s -o /dev/null -w 'recommend %{http_code} %{time_total}s\\n' http://127.0.0.1:8080/recommend; curl -s -o /dev/null -w 'pay %{http_code} %{time_total}s\\n' http://127.0.0.1:8080/pay; wait

# 과부하 때 모든 요청을 똑같이 기다리게 하면 중요한 요청까지 늦어진다. 덜 중요한 요청을 먼저, 빨리 거절해(load shedding) 남은 자원을 중요한 요청에 쓴다'''
})

if __name__ == '__main__':
    preview(b)
