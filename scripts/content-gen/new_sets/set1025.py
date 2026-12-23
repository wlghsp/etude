import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1025: 미들웨어 단원 13 쉬운 실습 — 실습 1023(HAProxy TLS) 바로 뒤, 퀴즈 70 앞에 둔다.
# 근거: 2026-12-04 실습 비중 보강. 코디네이터 경유 방침: 진짜 명령 실습 우선, 실습 비율이 낮은 분야부터. 번호 1000~1059 는 실습 비중 보강 세트용.
# 퀴즈 63(HAProxy 심화)의 세션 고정(cookie)·redispatch·timeout·maxconn/queue·balance source 를 진짜 haproxy 로 해 본다.
# 샌드박스 linux: haproxy 2.4·curl·etude-httpd 가 진짜로 돈다. 느린 백엔드는 perl 한 줄 서버(응답 전에 5초 쉼)로 만든다(2026-12-04 컨테이너에서 확인:
#   timeout server 2s 면 2초 만에 504, 직접 붙으면 5초 뒤 SLOW).
# 비교한 세트: 51(roundrobin·acl·헬스체크·weight), 72(TCP 포워딩·backup), 84(로그·차단·429·balance uri), 98(503·DOWN·soft reload), 1023(TLS).
# 새 각도: 쿠키로 세션 고정, 쿠키가 가리키는 서버가 죽었을 때 redispatch, timeout server 로 504 빨리 내기, maxconn 과 timeout queue, TCP 에서 balance source.

C = "/srv/haproxy/haproxy.cfg"
STOP = "pkill -x haproxy 2>/dev/null; pkill -f 'bin/etude-httpd 90[0]' 2>/dev/null; pkill -f '^perl /srv/slow.pl' 2>/dev/null; sleep 0.5; rm -rf /srv/haproxy /tmp/*.txt; mkdir -p /srv/haproxy"
AB = "nohup etude-httpd 9001 A >/dev/null 2>&1 & nohup etude-httpd 9002 B >/dev/null 2>&1 &"
SLOW_PL = ('use IO::Socket::INET; $SIG{CHLD}="IGNORE"; my $s=IO::Socket::INET->new(LocalPort=>9003,Listen=>20,ReuseAddr=>1) or die; '
           'while(my $c=$s->accept){ if(!fork){ my $l; while(defined($l=<$c>)){ last if $l=~/^\\r?$/ } sleep 5; '
           'print $c "HTTP/1.0 200 OK\\r\\nContent-Length: 4\\r\\n\\r\\nSLOW"; close $c; exit } close $c }\n')
SLOW = f"echo {base64.b64encode(SLOW_PL.encode()).decode()} | base64 -d > /srv/slow.pl; nohup perl /srv/slow.pl >/dev/null 2>&1 &"
START = f"sleep 1; haproxy -D -f {C} -p /run/haproxy.pid; sleep 1"

def put(text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {C}"

def cfg(timeout_server, body):
    return f"""global
    stats socket /run/haproxy.sock mode 600 level admin

defaults
    mode http
    timeout connect 2s
    timeout client 30s
    timeout server {timeout_server}
    timeout queue 30s

{body}"""

C1 = cfg("30s", """frontend web
    bind *:8080
    default_backend app

backend app
    balance roundrobin
    server s1 127.0.0.1:9001
    server s2 127.0.0.1:9002
""")
C2 = cfg("30s", """frontend web
    bind *:8080
    default_backend app

backend app
    balance roundrobin
    cookie SRV insert indirect nocache
    server s1 127.0.0.1:9001 cookie s1
    server s2 127.0.0.1:9002 cookie s2
""")
C3 = cfg("60s", """frontend web
    bind *:8080
    default_backend app

frontend api
    bind *:8081
    default_backend report

backend app
    server s2 127.0.0.1:9002

backend report
    server r1 127.0.0.1:9003
""")
C4 = cfg("30s", """frontend api
    bind *:8081
    default_backend report

backend report
    server r1 127.0.0.1:9003
""")
C5 = cfg("30s", """frontend db
    bind *:5433
    mode tcp
    default_backend pool

backend pool
    mode tcp
    balance roundrobin
    server s1 127.0.0.1:9001
    server s2 127.0.0.1:9002
""")

S1 = STOP + "; " + AB + " " + put(C1) + "; " + START
S2 = STOP + "; nohup etude-httpd 9002 B >/dev/null 2>&1 & " + put(C2) + "; " + START
S3 = STOP + "; " + AB + " " + SLOW + " " + put(C3) + "; " + START
S4 = STOP + "; " + SLOW + " " + put(C4) + "; " + START
S5 = STOP + "; " + AB + " " + put(C5) + "; " + START

VALID = f"haproxy -c -f {C} >/dev/null 2>&1"
RUNNING = "pgrep -x haproxy >/dev/null"
RELOAD = f"haproxy -c -f {C}\nhaproxy -D -f {C} -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)"

b = SetBuilder(1025, 'HAProxy 세션 고정과 기다림 다루기: 쿠키로 같은 서버에, 죽은 서버의 손님 넘기기, 느린 서버 끊기, 동시 연결 상한과 대기열, TCP 에서 같은 서버로',
               '앞 퀴즈에서 본 HAProxy 의 세션 고정·redispatch·timeout·maxconn 을 진짜 haproxy 로 해 봅니다. 뒤 서버는 응답에 자기 이름(A·B)을 돌려주고, 느린 서버는 5초 뒤에 답합니다.',
               'linux', '로드밸런서', 141, 0, '🍪',
               [{"title": "HAProxy 2.4 설정 설명서: cookie", "url": "https://docs.haproxy.org/2.4/configuration.html#4-cookie"}, {"title": "HAProxy 2.4 설정 설명서: timeout server", "url": "https://docs.haproxy.org/2.4/configuration.html#4-timeout%20server"}], 1025)
b.use_case = '로그인 세션을 서버 메모리에 두는 옛 앱을 여러 대로 늘릴 때, 서버 한 대가 죽어도 손님을 잃지 않게 할 때, 느린 백엔드 때문에 프록시 연결이 쌓일 때 써요.'

# 1
b.nt('쿠키로 같은 서버에 붙이기',
     f'`{C}` 의 backend app 은 A(9001)와 B(9002)에 번갈아 보냅니다. 로그인 세션을 서버 메모리에 두는 앱이라, 한 사용자는 처음 붙은 서버에 계속 가야 합니다. HAProxy 가 `SRV` 라는 쿠키를 넣어 서버를 기억하게 고치고 다시 읽게 하세요. 쿠키가 없는 새 사용자는 여전히 번갈아 나뉘어야 합니다.',
     'backend 에 cookie 이름과 insert 방식을 적고, 각 server 줄에 그 서버를 뜻하는 cookie 값을 붙입니다.',
     f"sed -i '/balance roundrobin/a\\    cookie SRV insert indirect nocache' {C}\nsed -i 's/^\\(    server s1 .*\\)$/\\1 cookie s1/; s/^\\(    server s2 .*\\)$/\\1 cookie s2/' {C}\n{RELOAD}\nfor i in 1 2 3; do curl -s -c /tmp/jar -b /tmp/jar localhost:8080/; echo; done\n\n# insert 는 HAProxy 가 Set-Cookie 를 붙이고, indirect 는 앱에 그 쿠키를 넘기지 않으며, nocache 는 중간 캐시가 이 응답을 남과 나눠 쓰지 않게 한다",
     S1,
     [chk('설정 파일이 올바르고 실행 중이다', VALID + " && " + RUNNING),
      chk('첫 응답에 SRV 쿠키를 준다', 'curl -s --max-time 3 -D - -o /dev/null localhost:8080/ | grep -iq "^set-cookie: *SRV="'),
      chk('쿠키를 들고 오면 같은 서버로 간다', 'rm -f /tmp/.ck; r=""; for i in 1 2 3 4 5; do r="$r$(curl -s --max-time 3 -c /tmp/.ck -b /tmp/.ck localhost:8080/)"; done; rm -f /tmp/.ck; [ "$r" = AAAAA ] || [ "$r" = BBBBB ]'),
      chk('쿠키 없는 손님은 번갈아 나뉜다', 'r=""; for i in 1 2 3 4; do r="$r$(curl -s --max-time 3 localhost:8080/)"; done; echo "$r" | grep -q A && echo "$r" | grep -q B')])

# 2
b.nt('쿠키가 가리키는 서버가 죽었을 때',
     f'A 서버(s1, 9001)가 죽었습니다. 헬스체크가 없어서, 쿠키 `SRV=s1` 을 들고 오는 사용자는 계속 죽은 서버로 가 503 을 받습니다. 헬스체크(check)는 다음 점검 때 켜기로 하고, 지금은 이 사용자들이 연결에 실패하면 살아 있는 다른 서버로 넘어가게 `{C}` 를 고치고 다시 읽게 하세요.',
     '연결을 몇 번 다시 시도할지와, 다시 시도할 때 쿠키를 무시하고 다른 서버를 고르게 하는 옵션이 있습니다.',
     f"curl -s -b 'SRV=s1' localhost:8080/   # 503\nsed -i '/cookie SRV insert/a\\    option redispatch\\n    retries 2' {C}\n{RELOAD}\ncurl -s -b 'SRV=s1' localhost:8080/   # B\n\n# redispatch 는 마지막 재시도 때 고정을 풀고 다른 서버로 보낸다. 헬스체크를 켜면 DOWN 된 서버의 쿠키는 처음부터 무시된다. 둘을 함께 쓰는 것이 보통이다",
     S2,
     [chk('설정 파일이 올바르고 실행 중이다', VALID + " && " + RUNNING),
      chk('죽은 서버 쿠키를 든 손님도 응답을 받는다', '[ "$(curl -s --max-time 5 -b SRV=s1 localhost:8080/)" = B ]'),
      chk('헬스체크 없이 해결했다', f'! grep -Eq "^ *server .* check( |$)" {C}'),
      chk('s1 과 그 쿠키는 그대로 두었다', f'grep -Eq "^ *server s1 127\\.0\\.0\\.1:9001 .*cookie s1( |$)" {C} && ! grep -Eq "^ *server s1 .*disabled" {C}'),
      chk('연결에 실패하면 다른 서버를 고를 수 있다', f'awk \'/^backend app/{{a=1;next}} /^(frontend|backend)/{{a=0}} a&&$1=="option"&&$2=="redispatch"\' {C} | grep -q .')])

# 3
b.nt('느린 서버를 빨리 끊기',
     f'8081 의 report 백엔드(9003)는 가끔 5초가 넘게 걸려 프록시 연결이 쌓입니다. 이 서비스는 2초 안에 답하지 못하면 사용자에게 바로 오류를 주는 편이 낫다고 정했습니다. report 백엔드만 서버 응답을 최대 2초 기다리게 하고 다시 읽게 하세요. 8080 의 app 은 지금 설정(60초)을 그대로 씁니다.',
     'defaults 의 timeout 은 backend 안에 같은 줄을 써서 덮어쓸 수 있습니다. 서버가 늦으면 HAProxy 는 504 를 돌려줍니다.',
     f"sed -i '/^backend report/a\\    timeout server 2s' {C}\n{RELOAD}\ntime curl -s -o /dev/null -w '%{{http_code}}\\n' localhost:8081/\n\n# timeout server 는 서버가 응답을 보내다 멈춘 시간에도 걸린다. 너무 짧게 잡으면 원래 오래 걸리는 정상 요청(보고서·내보내기)까지 끊기니 경로별로 backend 를 나눠 정한다",
     S3,
     [chk('설정 파일이 올바르고 실행 중이다', VALID + " && " + RUNNING),
      chk('report 는 오래 기다리지 않고 504 로 끝난다', 't0=$(date +%s); c=$(curl -s --max-time 8 -o /dev/null -w "%{http_code}" localhost:8081/); t=$(( $(date +%s) - t0 )); [ "$c" = 504 ] && [ $t -le 4 ]'),
      chk('app 의 기다리는 시간은 그대로다', f'awk \'/^defaults/{{d=1}} /^(frontend|backend)/{{d=0}} d&&/timeout server/{{print $3}}\' {C} | grep -qx 60s && ! awk \'/^backend app/{{a=1;next}} /^(frontend|backend)/{{a=0}} a&&/timeout server/\' {C} | grep -q .')])

# 4
b.nt('동시 연결 상한과 대기열',
     f'report 서버(9003)는 한 번에 요청 하나만 감당할 수 있습니다. r1 서버에 동시 연결 상한을 1 로 두어 나머지는 HAProxy 대기열에서 기다리게 하고, 대기열에서 2초를 넘게 기다린 요청은 오류로 끝나게 `{C}` 를 고친 뒤 다시 읽게 하세요.',
     'server 줄의 maxconn 이 서버별 상한입니다. 대기열에서 기다리는 시간은 timeout queue 로 정합니다. 확인은 요청 두 개를 동시에 보내 봅니다. 직접 시험한 뒤에는 느린 요청이 끝나도록 5초쯤 기다렸다가 채점하세요.',
     f"sed -i 's/^\\(    server r1 .*\\)$/\\1 maxconn 1/' {C}\nsed -i '/^backend report/a\\    timeout queue 2s' {C}\n{RELOAD}\n(curl -s -o /dev/null -w '%{{http_code}}\\n' localhost:8081/ &); curl -s -o /dev/null -w '%{{http_code}}\\n' localhost:8081/; sleep 5\n\n# 대기열에서 시간이 다 된 요청은 503 을 받는다. maxconn 은 서버를 보호하고, 대기열은 잠깐 몰리는 요청을 버리지 않고 흡수한다",
     S4,
     [chk('설정 파일이 올바르고 실행 중이다', VALID + " && " + RUNNING),
      chk('동시에 두 개가 오면 하나는 처리되고 하나는 대기열에서 끝난다', 'rm -f /tmp/.q1 /tmp/.q2; curl -s --max-time 9 -o /dev/null -w "%{http_code}" localhost:8081/ > /tmp/.q1 & sleep 0.3; t0=$(date +%s); curl -s --max-time 9 -o /dev/null -w "%{http_code}" localhost:8081/ > /tmp/.q2; t=$(( $(date +%s) - t0 )); wait; r="$(cat /tmp/.q1) $(cat /tmp/.q2)"; rm -f /tmp/.q1 /tmp/.q2; [ "$r" = "200 503" ] && [ $t -le 4 ]')])

# 5
b.nt('TCP 에서 같은 손님을 같은 서버로',
     f'5433 의 TCP 프록시(backend pool)는 쿠키를 넣을 수 없는 프로토콜을 다룹니다. 그래도 한 클라이언트는 늘 같은 서버로 가야 합니다. 클라이언트 IP 를 기준으로 서버를 고르게 `{C}` 를 고치고 다시 읽게 하세요.',
     'balance 방식 중에 출발지 주소를 해시해 서버를 고르는 것이 있습니다.',
     f"sed -i '/^backend pool/,/^$/ s/balance roundrobin/balance source/' {C}\n{RELOAD}\nfor i in 1 2 3 4; do curl -s localhost:5433/; done; echo\n\n# 서버 수가 바뀌면 해시 결과가 바뀌어 손님이 다른 서버로 옮겨 간다(hash-type consistent 로 줄일 수 있다). 같은 NAT 뒤 손님들이 한 서버에 몰릴 수 있다",
     S5,
     [chk('설정 파일이 올바르고 실행 중이다', VALID + " && " + RUNNING),
      chk('같은 클라이언트는 늘 같은 서버로 간다', 'r=""; for i in 1 2 3 4 5 6; do r="$r$(curl -s --max-time 3 localhost:5433/)"; done; [ "$r" = AAAAAA ] || [ "$r" = BBBBBB ]'),
      chk('pool 이 클라이언트 주소로 서버를 고른다', f'awk \'/^backend pool/{{p=1;next}} /^(frontend|backend)/{{p=0}} p&&$1=="balance"{{print $2, $3}}\' {C} | grep -Eqx "source ?" && [ "$(awk \'/^backend pool/{{p=1;next}} /^(frontend|backend)/{{p=0}} p&&$1=="server"\' {C} | wc -l)" = 2 ]')])

b.choice('쿠키 고정과 헬스체크',
         '`cookie SRV insert` 로 세션을 고정했고 server 줄에 check 를 켰습니다. s1 이 헬스체크에서 DOWN 이 되면, SRV=s1 쿠키를 든 사용자는 어떻게 될까요?',
         'DOWN 인 서버를 고르지 않는 것은 분산의 기본 동작입니다.',
         ['살아 있는 다른 서버로 가고, 새 쿠키를 받는다', '계속 s1 로 가서 503 을 받는다', '쿠키를 지울 때까지 접속이 막힌다', 'HAProxy 가 s1 이 살아날 때까지 요청을 붙잡아 둔다'], 0,
         '헬스체크로 DOWN 이 된 서버의 쿠키는 무시되고 다른 서버로 보내집니다. 그 서버가 새 Set-Cookie 를 주므로 그 뒤로는 새 서버에 고정됩니다. 다만 세션이 서버 메모리에 있었다면 로그인이 풀리니, 세션은 Redis 같은 공유 저장소에 두는 것이 근본 해결입니다.')

b.fill('서버별 동시 연결 상한',
       '서버 하나가 동시에 50개 연결만 받게 하고 나머지는 HAProxy 대기열에서 기다리게 하려 합니다. 빈칸을 고르세요.',
       'server 줄에 붙이는 옵션입니다.',
       'server api1 10.0.0.11:8080 check {0} 50',
       ['maxconn', 'weight', 'maxqueue', 'rise'], [0],
       '`maxconn` 을 server 줄에 두면 그 서버에 동시에 보내는 연결 수의 상한이 되고, 넘는 요청은 대기열에서 기다립니다. `weight` 는 분산 비율, `maxqueue` 는 대기열 길이 상한, `rise` 는 헬스체크가 몇 번 성공해야 UP 이 되는지입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    1: '''# HAProxy 가 SRV 라는 쿠키를 붙이게 하고, 서버마다 쿠키에 적을 이름(s1, s2)을 정한다.
# 다음 요청의 쿠키에 적힌 이름을 보고 같은 서버로 보낸다
```edit /srv/haproxy/haproxy.cfg
     balance roundrobin
-    server s1 127.0.0.1:9001
-    server s2 127.0.0.1:9002
+    cookie SRV insert indirect nocache
+    server s1 127.0.0.1:9001 cookie s1
+    server s2 127.0.0.1:9002 cookie s2
```

haproxy -c -f /srv/haproxy/haproxy.cfg
haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
for i in 1 2 3; do curl -s -c /tmp/jar -b /tmp/jar localhost:8080/; echo; done

# insert 는 HAProxy 가 Set-Cookie 를 붙이고, indirect 는 앱에 그 쿠키를 넘기지 않으며, nocache 는 중간 캐시가 이 응답을 남과 나눠 쓰지 않게 한다''',
    2: '''curl -s -b 'SRV=s1' localhost:8080/   # 503. 쿠키가 죽은 서버를 가리킨다

# redispatch 는 쿠키가 가리킨 서버에 연결하지 못하면 다른 서버로 보내도 좋다는 뜻이다
```edit /srv/haproxy/haproxy.cfg
     cookie SRV insert indirect nocache
+    option redispatch
+    retries 2
     server s1 127.0.0.1:9001 cookie s1
```

haproxy -c -f /srv/haproxy/haproxy.cfg
haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
curl -s -b 'SRV=s1' localhost:8080/   # B

# redispatch 는 마지막 재시도 때 고정을 풀고 다른 서버로 보낸다. 헬스체크를 켜면 DOWN 된 서버의 쿠키는 처음부터 무시된다. 둘을 함께 쓰는 것이 보통이다''',
    3: '''# 이 backend 의 서버가 2초 동안 답하지 않으면 끊고 504 를 돌려준다
```edit /srv/haproxy/haproxy.cfg
 backend report
+    timeout server 2s
     server r1 127.0.0.1:9003
```

haproxy -c -f /srv/haproxy/haproxy.cfg
haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
time curl -s -o /dev/null -w '%{http_code}\\n' localhost:8081/

# timeout server 는 서버가 응답을 보내다 멈춘 시간에도 걸린다. 너무 짧게 잡으면 원래 오래 걸리는 정상 요청(보고서·내보내기)까지 끊기니 경로별로 backend 를 나눠 정한다''',
    4: '''# 서버에는 한 번에 요청 하나만 보내고, 나머지는 HAProxy 의 줄에서 2초까지만 기다리게 한다
```edit /srv/haproxy/haproxy.cfg
 backend report
-    server r1 127.0.0.1:9003
+    timeout queue 2s
+    server r1 127.0.0.1:9003 maxconn 1
```

haproxy -c -f /srv/haproxy/haproxy.cfg
haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
(curl -s -o /dev/null -w '%{http_code}\\n' localhost:8081/ &); curl -s -o /dev/null -w '%{http_code}\\n' localhost:8081/; sleep 5

# 대기열에서 시간이 다 된 요청은 503 을 받는다. maxconn 은 서버를 보호하고, 대기열은 잠깐 몰리는 요청을 버리지 않고 흡수한다''',
    5: '''# source 는 손님 주소로 서버를 고른다. TCP 에는 쿠키가 없으니 주소를 쓴다
```edit /srv/haproxy/haproxy.cfg
     mode tcp
-    balance roundrobin
+    balance source
     server s1 127.0.0.1:9001
```

haproxy -c -f /srv/haproxy/haproxy.cfg
haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
for i in 1 2 3 4; do curl -s localhost:5433/; done; echo

# 서버 수가 바뀌면 해시 결과가 바뀌어 손님이 다른 서버로 옮겨 간다(hash-type consistent 로 줄일 수 있다). 같은 NAT 뒤 손님들이 한 서버에 몰릴 수 있다''',
})

if __name__ == '__main__':
    preview(b)
