import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1002: 네트워크 단원 84(웹·TLS·원격 접속) 쉬운 실습 — 부하 분산 개념을 HAProxy 로 확인. 퀴즈 591(부하 분산과 VIP 개념) 뒤에 둔다.
# 근거: 2026-12-04 실습 비중 보강. 591 은 단원 84 의 마지막 세트인데 뒤따르는 실습이 없었다. 번호 1000~1019 는 실습 비중 보강 세트용.
# 샌드박스 linux: haproxy·curl·nc·perl 이 있다(etude-httpd 는 이미지의 작은 HTTP 서버).
# 비교한 세트(미들웨어 분야, 이 분야 학습자에게는 보이지 않음): 51(문법 검사·server 추가·roundrobin·acl 경로·헬스체크·stats·weight),
#   72(mode tcp 포워딩·Host 분기·헬스체크 경로·리다이렉트·backup), 84(로그·403·429·balance uri), 98(503·DOWN·soft reload), 788(타임아웃, 시스템 설계 심화).
# 새 각도(591 의 개념 그대로): L4(mode tcp)는 경로를 못 본다, 헬스체크 깊이(TCP 만 보면 응답 못 하는 서버를 못 거른다),
#   원래 클라이언트 IP 전달(X-Forwarded-For), 출발지 기준 세션 유지(balance source), 느린 서버와 timeout server(504).
# 상태 확인은 stats 소켓에 nc -U 로 묻는다(socat 없음).

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

KILL = "pkill -x haproxy 2>/dev/null; pkill -f '^perl /srv/lab/hdrsrv' 2>/dev/null; pkill -f '^sh -c : stuck-loop' 2>/dev/null; pkill -f '^nc -l 9002' 2>/dev/null; rm -rf /srv/lab /tmp/*.txt /tmp/*.log; mkdir -p /srv/lab; sleep 0.5"
DEF = """global
    stats socket /tmp/haproxy.sock mode 600 level admin
defaults
    mode http
    timeout connect 2s
    timeout client 10s
    timeout server 10s
"""
START = "haproxy -D -f /tmp/haproxy.cfg -p /tmp/haproxy.pid"
RELOAD = "haproxy -D -f /tmp/haproxy.cfg -p /tmp/haproxy.pid -sf $(cat /tmp/haproxy.pid)"
def STAT(server):
    return "echo 'show stat' | nc -U -w1 /tmp/haproxy.sock 2>/dev/null | awk -F, '$2==\"" + server + "\" {print $18}'"

# 받은 요청 머리를 /srv/lab/<포트>.log 에 남기는 작은 서버 (perl). 지연(초)을 줄 수 있다
HDRSRV = r'''use IO::Socket::INET; $SIG{CHLD}='IGNORE'; my ($port,$name,$delay)=@ARGV; $delay||=0;
my $s=IO::Socket::INET->new(Listen=>20,LocalPort=>$port,ReuseAddr=>1) or die;
while(my $c=$s->accept){ if(fork){close $c;next}
  my $h=''; while(my $l=<$c>){ $h.=$l; last if $l=~/^\r?\n$/ }
  open my $f,'>>',"/srv/lab/$port.log"; print $f $h; close $f; sleep $delay;
  my $b="$name\n"; print $c "HTTP/1.1 200 OK\r\nContent-Length: ".length($b)."\r\nConnection: close\r\n\r\n$b"; close $c; exit 0 }'''
def hdrsrv(port, name, delay=0):
    return f"setsid perl /srv/lab/hdrsrv.pl {port} {name} {delay} </dev/null >/dev/null 2>&1 &"
SRV = put('/srv/lab/hdrsrv.pl', HDRSRV)
def waitport(p):
    return f"for i in $(seq 1 30); do nc -z 127.0.0.1 {p} && break; sleep 0.2; done"

# 1: mode tcp 인데 경로로 나누려는 설정
CFG1 = DEF.replace('mode http', 'mode tcp') + """frontend web
    bind *:8080
    acl is_api path_beg /api
    use_backend api if is_api
    default_backend app
backend app
    server a1 127.0.0.1:9001
backend api
    server p1 127.0.0.1:9002
"""
S1 = KILL + "; " + SRV + "; " + hdrsrv(9001, 'APP') + " " + hdrsrv(9002, 'API') + " " + waitport(9001) + "; " + waitport(9002) + "; " + put('/tmp/haproxy.cfg', CFG1)

# 2: 9002 는 연결은 받지만 HTTP 로 답하지 않는 서버(멈춘 앱). TCP 헬스체크만 하고 있다
CFG2 = DEF + """frontend web
    bind *:8080
    default_backend app
backend app
    balance roundrobin
    server good 127.0.0.1:9001 check inter 1s fall 1 rise 1
    server stuck 127.0.0.1:9002 check inter 1s fall 1 rise 1
"""
S2 = (KILL + "; " + SRV + "; " + hdrsrv(9001, 'GOOD') + " setsid sh -c ': stuck-loop; while true; do sleep 600 | nc -l 9002 >/dev/null; done' </dev/null >/dev/null 2>&1 & "
      + waitport(9001) + "; " + waitport(9002) + "; " + put('/tmp/haproxy.cfg', CFG2) + "; " + START + "; sleep 2")

# 3: 백엔드가 받은 머리를 남긴다
CFG3 = DEF + """frontend web
    bind *:8080
    default_backend app
backend app
    server a1 127.0.0.1:9001 check
"""
S3 = KILL + "; " + SRV + "; " + hdrsrv(9001, 'APP') + " " + waitport(9001) + "; " + put('/tmp/haproxy.cfg', CFG3) + "; " + START

# 4: 세 서버 roundrobin. 같은 클라이언트가 늘 같은 서버로 가게 바꿔야 한다
CFG4 = DEF + """frontend web
    bind *:8080
    default_backend app
backend app
    balance roundrobin
    server s1 127.0.0.1:9001 check
    server s2 127.0.0.1:9002 check
    server s3 127.0.0.1:9003 check
"""
S4 = (KILL + "; " + SRV + "; " + hdrsrv(9001, 'S1') + " " + hdrsrv(9002, 'S2') + " " + hdrsrv(9003, 'S3') + " "
      + waitport(9001) + "; " + waitport(9002) + "; " + waitport(9003) + "; " + put('/tmp/haproxy.cfg', CFG4) + "; " + START)

# 5: 3초 걸리는 보고서 서버, timeout server 1s 라 504
CFG5 = DEF.replace('timeout server 10s', 'timeout server 1s') + """frontend web
    bind *:8080
    default_backend report
backend report
    server r1 127.0.0.1:9001
"""
S5 = KILL + "; " + SRV + "; " + hdrsrv(9001, 'REPORT', 3) + " " + waitport(9001) + "; " + put('/tmp/haproxy.cfg', CFG5) + "; " + START

b = SetBuilder(1002, '부하 분산 개념을 HAProxy 로 확인하기: L4 와 L7, 헬스체크 깊이, 원래 클라이언트 IP, 세션 유지, 느린 서버와 504',
               '앞 퀴즈에서 본 부하 분산 개념을 HAProxy 로 직접 확인합니다. L4(tcp) 모드에서는 경로로 나눌 수 없다는 것, 연결만 보는 헬스체크로는 멈춘 서버를 못 거른다는 것, 뒤 서버가 원래 클라이언트 IP 를 알게 하는 법, 같은 손님을 같은 서버로 보내는 법, 느린 서버 때문에 나는 504 를 차례로 해 봅니다.',
               'linux', '네트워크', 84, 0, '⚖️',
               [{"title": "HAProxy 설정 매뉴얼", "url": "https://docs.haproxy.org/2.4/configuration.html"}, {"title": "HAProxy 헬스체크", "url": "https://www.haproxy.com/documentation/haproxy-configuration-tutorials/reliability/health-checks/"}], 1002)
b.use_case = '로드밸런서 뒤의 서버가 죽었는데도 요청이 가거나, 로그에 클라이언트 IP 대신 로드밸런서 IP 만 찍히거나, 로그인 세션이 자꾸 풀릴 때 원인을 찾는 데 써요.'

# 1
b.nt('L4 모드에서는 경로를 못 본다',
     '`/tmp/haproxy.cfg` 는 `/api` 로 시작하는 요청은 `api` 백엔드(9002), 나머지는 `app`(9001)로 보내려는 설정인데 `haproxy -c -f /tmp/haproxy.cfg` 가 경고·오류를 냅니다. 경로를 보고 나눌 수 있게 설정을 고친 뒤 HAProxy 를 `haproxy -D -f /tmp/haproxy.cfg -p /tmp/haproxy.pid` 로 띄우세요. `curl localhost:8080/api/x` 는 `API`, `curl localhost:8080/` 는 `APP` 가 나와야 합니다.',
     '경로(path)는 HTTP 안에 들어 있습니다. TCP 연결만 보는 모드로는 HTTP 내용을 읽지 못합니다. defaults 의 mode 를 보세요.',
     "haproxy -c -f /tmp/haproxy.cfg\nsed -i 's/mode tcp/mode http/' /tmp/haproxy.cfg\nhaproxy -c -f /tmp/haproxy.cfg\nhaproxy -D -f /tmp/haproxy.cfg -p /tmp/haproxy.pid\ncurl -s localhost:8080/api/x\ncurl -s localhost:8080/\n\n# mode tcp(L4) 는 주소·포트까지만 보고, mode http(L7) 여야 경로·Host·헤더로 나눌 수 있다. 대신 L7 은 HTTP 를 풀어 읽는 만큼 일이 많다",
     S1,
     [chk('HTTP 모드로 바꿨다', 'grep -Eq "^[[:space:]]*mode[[:space:]]+http" /tmp/haproxy.cfg && ! grep -Eq "^[[:space:]]*mode[[:space:]]+tcp" /tmp/haproxy.cfg'),
      chk('/api 요청은 api 백엔드로 간다', '[ "$(curl -s -m 3 localhost:8080/api/x)" = API ]'),
      chk('나머지는 app 으로 간다', '[ "$(curl -s -m 3 localhost:8080/)" = APP ]')])

# 2
b.nt('멈춘 서버를 헬스체크로 거르기',
     'HAProxy 가 두 서버 `good`(9001)·`stuck`(9002)로 나눠 보내는데, 가끔 요청이 멈췄다가 실패합니다. `stuck` 은 연결은 받지만 HTTP 로 답하지 않는 멈춘 앱입니다. 지금 헬스체크는 연결만 확인해서 `stuck` 도 살아 있다고 봅니다. HTTP 요청 `GET /` 로 확인하도록 헬스체크를 바꾸고 다시 읽혀(reload) `stuck` 이 DOWN 이 되게 하세요.',
     '`option httpchk` 를 backend 에 넣으면 헬스체크가 HTTP 요청을 보냅니다. 다시 읽힐 때는 `-sf $(cat /tmp/haproxy.pid)` 로 옛 프로세스를 넘겨받습니다. 상태는 `echo "show stat" | nc -U /tmp/haproxy.sock` 로 봅니다.',
     "echo 'show stat' | nc -U -w1 /tmp/haproxy.sock | cut -d, -f1,2,18\nsed -i '/^backend app/a\\    option httpchk GET /' /tmp/haproxy.cfg\n" + RELOAD + "\nsleep 3\necho 'show stat' | nc -U -w1 /tmp/haproxy.sock | cut -d, -f1,2,18\n\n# 연결(L4) 헬스체크는 포트가 열려 있으면 통과한다. 앱이 멈춰도 포트는 열려 있을 수 있어서, 실제 요청(L7)으로 확인해야 거를 수 있다",
     S2,
     [chk('HTTP 헬스체크를 쓴다', 'grep -Eq "^[[:space:]]*option[[:space:]]+httpchk" /tmp/haproxy.cfg'),
      chk('stuck 이 DOWN 이다', 'for i in 1 2 3 4 5 6; do case "$(' + STAT('stuck') + ')" in DOWN*) exit 0;; esac; sleep 1; done; exit 1'),
      chk('good 은 UP 이다', 'case "$(' + STAT('good') + ')" in UP*) true;; *) false;; esac')])

# 3
b.nt('뒤 서버에 원래 클라이언트 IP 알려 주기',
     '뒤 서버(9001)의 로그에는 모든 요청이 HAProxy 의 주소에서 온 것으로만 보여서, 누가 요청했는지 알 수 없습니다. HAProxy 가 원래 클라이언트 IP 를 `X-Forwarded-For` 헤더로 붙여 보내게 설정을 고치고 다시 읽히세요. 뒤 서버가 받은 요청 머리는 `/srv/lab/9001.log` 에 쌓입니다.',
     '`option forwardfor` 를 defaults 나 backend 에 넣으면 됩니다. 다시 읽힌 뒤 `curl localhost:8080` 을 하고 로그를 보세요.',
     "sed -i '/^backend app/a\\    option forwardfor' /tmp/haproxy.cfg\n" + RELOAD + "\nsleep 1\ncurl -s localhost:8080\ngrep -i x-forwarded-for /srv/lab/9001.log\n\n# 뒤 서버(웹 서버·앱)는 이 헤더를 믿을 만한 프록시에서 온 것만 받아들이게 설정해야 한다. 아무나 이 헤더를 꾸며 보낼 수 있기 때문이다",
     S3,
     [chk('forwardfor 를 켰다', 'grep -Eq "^[[:space:]]*option[[:space:]]+forwardfor" /tmp/haproxy.cfg'),
      chk('뒤 서버가 X-Forwarded-For 를 받는다', ': > /srv/lab/9001.log; curl -s -m 3 localhost:8080 >/dev/null; sleep 0.5; grep -qi "^x-forwarded-for: 127\\.0\\.0\\.1" /srv/lab/9001.log')])

# 4
b.nt('같은 손님은 같은 서버로',
     '세 서버(s1·s2·s3)에 roundrobin 으로 나누다 보니, 서버 메모리에 로그인 세션을 두는 앱에서 요청마다 서버가 바뀌어 로그인이 풀립니다. 같은 클라이언트 IP 는 늘 같은 서버로 가게 분산 방식을 바꾸고 다시 읽히세요. `curl localhost:8080` 을 여러 번 해도 같은 서버 이름이 나와야 합니다.',
     '분산 방식(`balance`) 중에 출발지 IP 의 해시로 서버를 고르는 것이 있습니다.',
     "sed -i 's/balance roundrobin/balance source/' /tmp/haproxy.cfg\n" + RELOAD + "\nsleep 1\nfor i in 1 2 3 4 5 6; do curl -s localhost:8080; done\n\n# source 는 IP 해시라 서버가 늘거나 줄면 짝이 바뀐다. 쿠키로 서버를 기억시키거나, 세션을 Redis 같은 공유 저장소에 두면 더 단단하다",
     S4,
     [chk('출발지 기준으로 나눈다', 'grep -Eq "^[[:space:]]*balance[[:space:]]+source" /tmp/haproxy.cfg'),
      chk('여러 번 요청해도 같은 서버다', 'sleep 1; n=$(for i in 1 2 3 4 5 6; do curl -s -m 3 localhost:8080; done | sort -u | grep -c .); [ "$n" = 1 ]')])

# 5
b.nt('느린 서버 때문에 나는 504 고치기',
     '보고서 서버(9001)는 응답에 약 3초가 걸립니다. 그런데 `curl -s -o /dev/null -w "%{http_code}" localhost:8080` 이 `504` 를 돌려줍니다. HAProxy 가 뒤 서버를 기다리는 시간을 10초로 늘려 다시 읽히고, 200 으로 응답이 오게 하세요.',
     '504 Gateway Timeout 은 프록시가 뒤 서버의 응답을 기다리다 포기했다는 뜻입니다. defaults 의 timeout 세 줄 중 뒤 서버를 기다리는 것을 찾으세요.',
     "curl -s -o /dev/null -w '%{http_code}\\n' localhost:8080\nsed -i 's/timeout server 1s/timeout server 10s/' /tmp/haproxy.cfg\n" + RELOAD + "\nsleep 1\ncurl -s -o /dev/null -w '%{http_code}\\n' localhost:8080\n\n# timeout connect 는 연결 맺기, client 는 클라이언트 쪽, server 는 뒤 서버 응답을 기다리는 시간이다. 무작정 늘리기보다 그 경로만 따로 백엔드로 나누는 편이 안전하다",
     S5,
     [chk('뒤 서버를 10초 기다린다', 'grep -Eq "^[[:space:]]*timeout[[:space:]]+server[[:space:]]+10(s|000)?$" /tmp/haproxy.cfg'),
      chk('200 으로 응답이 온다', '[ "$(curl -s -m 8 -o /dev/null -w "%{http_code}" localhost:8080)" = 200 ]')])

b.choice('연결만 보는 헬스체크의 한계',
         '헬스체크가 TCP 연결만 확인합니다. 앱이 멈춰 요청에 답하지 않지만 포트는 열려 있는 서버는 어떻게 될까요?',
         '헬스체크가 무엇을 보는지 생각해 보세요.',
         ['살아 있다고 보고 계속 요청을 보낸다', '바로 DOWN 으로 빠진다', '요청 절반만 보낸다', 'backup 서버로 자동 전환한다'], 0,
         '포트가 열려 있으면 TCP 헬스체크는 통과합니다. 앱이 실제로 답하는지 보려면 `option httpchk` 처럼 HTTP 요청으로 확인해야 합니다.')

b.fill('원래 클라이언트 IP 전달',
       'HAProxy 뒤의 서버가 원래 클라이언트 IP 를 알 수 있게 하는 설정입니다. 빈칸을 고르세요.',
       '이 옵션은 X-Forwarded-For 헤더를 붙입니다.',
       'option {0}',
       ['forwardfor', 'httpchk', 'redispatch', 'httplog'], [0],
       '`option forwardfor` 가 `X-Forwarded-For` 헤더를 붙입니다. `httpchk` 는 HTTP 헬스체크, `redispatch` 는 죽은 서버에 묶인 세션을 다른 서버로 넘기기, `httplog` 는 HTTP 형식 로그입니다.')

b.order('HAProxy 설정을 안전하게 바꾸는 순서',
        '운영 중인 HAProxy 의 설정을 바꿉니다. 끊김 없이 적용하고, 문법 오류로 서비스가 내려가지 않게 하려고 합니다. 안전한 순서로 카드를 놓으세요.',
        '틀린 설정을 적용하기 전에 걸러야 합니다.',
        ['haproxy -c -f 로 문법을 검사한다', 'curl 과 show stat 으로 결과를 확인한다', '설정 파일을 고친다', '-sf 로 옛 프로세스를 넘겨받으며 다시 읽힌다'], [2, 0, 3, 1],
        '고친 파일을 `-c` 로 먼저 검사하고, 통과하면 `-sf` 로 옛 프로세스가 받던 연결을 마치게 하며 새 프로세스로 넘깁니다. 끝나면 실제 요청과 상태로 확인합니다.')

if __name__ == '__main__':
    preview(b)
