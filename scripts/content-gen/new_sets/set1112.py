import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1112: 시스템 설계 단원 87(트래픽 급증과 요청 한도) 실습 3 — 진짜 HAProxy·curl 로 한도와 몰림을 다룬다. 1071 뒤에 둔다.
# 근거: 2026-12-07 실습 비율 3차(Jiho "좋습니다. 진행": 약한 단원부터, 분야마다 35% 가까이). 단원 87 은 25%(퀴즈 863·864, 실습 865·1071).
#   번호 1100~1149 (코디네이터 배정).
# 비교한 세트: 863·864(한도·재시도 몰림·우선순위 퀴즈), 865(Redis INCR 사용자 한도·동시 처리 수), 1071(API 키 한도·Retry-After 붙이기·붐빌 때 추천 거절),
#   1025(HAProxy maxconn·timeout queue·redispatch), 84(IP 단위 429), 788(장애 격리).
#   겹치지 않게: 받는 쪽(클라이언트)의 지수 백오프 재시도 스크립트, 요금제별 한도(map 파일), 줄 안에서 유료 요청 먼저(priority-class),
#   IP 하나의 동시 연결 수 한도(conn_cur), 느린 헤더 공격 막기(timeout http-request), 경로별 본문 크기 한도(413)를 다룬다.
# 샌드박스 linux(etude-linux: haproxy 2.4·curl·perl·nc). 느린 백엔드는 perl 서버(응답 전 1.5초), 몰리는 API 는 perl 서버(처음 세 번 429).

C = "/srv/haproxy/haproxy.cfg"
MAP = "/srv/haproxy/limits.map"
STOP = ("pkill -x haproxy 2>/dev/null; pkill -f 'bin/etude-httpd 90[0]' 2>/dev/null; pkill -f '^perl /srv/(slow|flaky).pl' 2>/dev/null; sleep 0.5; "
        "rm -rf /srv/haproxy /srv/retry.sh /srv/.hits /tmp/*.txt; mkdir -p /srv/haproxy")
FAST = "nohup etude-httpd 9001 A >/dev/null 2>&1 &"
SLOW_PL = ('use IO::Socket::INET; $SIG{CHLD}="IGNORE"; my $s=IO::Socket::INET->new(LocalPort=>9003,Listen=>50,ReuseAddr=>1) or die; '
           'while(my $c=$s->accept){ if(!fork){ my $l; while(defined($l=<$c>)){ last if $l=~/^\\r?$/ } select(undef,undef,undef,1.5); '
           'print $c "HTTP/1.0 200 OK\\r\\nContent-Length: 2\\r\\n\\r\\nOK"; close $c; exit } close $c }\n')
SLOW = f"echo {base64.b64encode(SLOW_PL.encode()).decode()} | base64 -d > /srv/slow.pl; nohup perl /srv/slow.pl >/dev/null 2>&1 &"
# 몰리는 주문 API: /order 는 처음 두 번 429(Retry-After 2, 1) 뒤 200, /always 는 늘 503(Retry-After 없음), /bad 는 400, /reset 은 횟수와 기록을 지운다.
# 채점 명령은 15초 안에 끝나야 해서(GRADE_TIMEOUT_MS) 기다림을 짧게 잡는다.
# 받은 요청마다 /srv/.hits 에 "시각 상태 Retry-After" 를 적는다(채점용).
FLAKY_PL = r'''use IO::Socket::INET; use Time::HiRes qw(time);
my $s = IO::Socket::INET->new(LocalPort => 9005, Listen => 50, ReuseAddr => 1) or die;
my $n = 0; my @ra = (2, 1);
while (my $c = $s->accept) {
    my $req = <$c> // ''; my (undef, $p) = split ' ', $req; $p //= '/';
    my $l; while (defined($l = <$c>)) { last if $l =~ /^\r?$/ }
    my ($code, $h, $body) = (200, '', 'done');
    if ($p eq '/reset') { $n = 0; open my $f, '>', '/srv/.hits'; close $f; $body = 'reset' }
    else {
        my $r = 0;
        if ($p eq '/bad') { ($code, $body) = (400, 'bad request') }
        elsif ($p eq '/always') { ($code, $body) = (503, 'busy') }
        elsif ($n < 2) { ($code, $r) = (429, $ra[$n]) }
        $n++;
        if ($r) { $h = "Retry-After: $r\r\n"; $body = 'busy' }
        open my $f, '>>', '/srv/.hits'; printf $f "%.3f %d %d\n", time, $code, $r; close $f;
    }
    my $t = $code == 200 ? 'OK' : $code == 429 ? 'Too Many Requests' : $code == 503 ? 'Service Unavailable' : 'Bad Request';
    print $c "HTTP/1.1 $code $t\r\n${h}Content-Length: " . length($body) . "\r\nConnection: close\r\n\r\n$body";
    close $c;
}
'''
FLAKY = f"echo {base64.b64encode(FLAKY_PL.encode()).decode()} | base64 -d > /srv/flaky.pl; nohup perl /srv/flaky.pl >/dev/null 2>&1 &"
START = f"sleep 1; haproxy -D -f {C} -p /run/haproxy.pid; sleep 1"
RELOAD = f"haproxy -c -q -f {C} && haproxy -D -f {C} -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)"

def put(text, path=C):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

HEAD = """global
    stats socket /run/haproxy.sock mode 600 level admin

defaults
    mode http
    timeout connect 2s
    timeout client 30s
    timeout server 30s
    timeout queue 20s
"""

RETRY0 = """#!/bin/sh
# 사용법: /srv/retry.sh URL   200 이면 본문을 찍고 0 으로 끝난다
for i in 1 2 3 4 5; do
  code=$(curl -s -o /tmp/b.txt -w '%{http_code}' "$1")
  [ "$code" = 200 ] && { cat /tmp/b.txt; exit 0; }
done
exit 1
"""

C_TIER = HEAD + """
backend per_key
    stick-table type string len 64 size 10k expire 10s store http_req_rate(10s)

# 지금은 모든 키가 10초에 10건이다. 요금제별 한도는 limits.map 에 적혀 있다
frontend api
    bind *:8080
    http-request track-sc0 req.hdr(X-Api-Key) table per_key
    http-request deny deny_status 429 if { sc_http_req_rate(0) gt 10 }
    default_backend app

backend app
    server a1 127.0.0.1:9001
"""
MAP0 = "# API 키  10초당 한도\nk-acme 20\nk-globex 50\n"

C_PRIO = HEAD + """
frontend shop
    bind *:8080
    default_backend app

# 서버는 한 번에 1건만 처리하고, 나머지는 줄을 선다
backend app
    server s1 127.0.0.1:9003 maxconn 1
"""

C_CONN = HEAD + """
frontend shop
    bind *:8080
    default_backend app

backend app
    server s1 127.0.0.1:9003 maxconn 50
"""

C_SLOWHDR = HEAD + """
frontend api
    bind *:8080
    default_backend app

backend app
    server a1 127.0.0.1:9001
"""

def burst(key, n):
    return f"for i in $(seq 1 {n}); do curl -s -o /dev/null -w '%{{http_code}}\\n' -H \"X-Api-Key: {key}\" http://127.0.0.1:8080/items; done"

b = SetBuilder(1112, '요청 한도 실습 3: 지수 백오프 재시도, 요금제별 한도, 유료 요청 먼저, 동시 연결·느린 헤더·큰 본문 막기',
               '진짜 HAProxy 와 curl 로 트래픽이 몰릴 때를 다룹니다. 429 를 받은 클라이언트가 Retry-After 와 지수 백오프로 다시 보내게 고치고, '
               '요금제마다 다른 한도를 map 파일로 걸고, 줄이 길 때 유료 요청을 앞에 세우고, IP 하나의 동시 연결 수를 제한하고, '
               '헤더를 아주 천천히 보내 연결을 붙잡는 요청과 너무 큰 본문을 일찍 끊습니다.',
               'linux', '시스템 설계', 87, 0, '🚦',
               [{"title": "HAProxy 2.4 configuration manual", "url": "https://docs.haproxy.org/2.4/configuration.html"},
                {"title": "AWS Architecture Blog: Exponential Backoff And Jitter", "url": "https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/"},
                {"title": "RFC 9110: Retry-After", "url": "https://www.rfc-editor.org/rfc/rfc9110#field.retry-after"}], 1112)
b.use_case = '트래픽이 몰릴 때 재시도가 몰림을 키우거나, 무료 사용자와 유료 고객이 같은 줄에서 기다리거나, 느린 연결 몇 개가 서버를 붙잡을 때 바로 고칠 수 있어요.'

# 1 클라이언트: Retry-After + 지수 백오프 + 다시 보낼 응답만
S1 = STOP + "; " + FLAKY + " " + put(RETRY0, '/srv/retry.sh') + "; chmod +x /srv/retry.sh; sleep 0.5"
GAP = "awk 'NR>1 && $1-t < r-0.05 {bad=1} {t=$1; r=$3} END{exit bad}' /srv/.hits"
b.nt('429 를 받으면 바로 다시 보내는 재시도 고치기',
     '주문 API(`http://127.0.0.1:9005`)는 붐비면 429 와 함께 **`Retry-After`**(몇 초 뒤에 다시 오라)를 돌려줍니다. 그런데 우리 앱의 재시도 스크립트 `/srv/retry.sh URL` 은 실패하면 **쉬지 않고 곧바로** 다섯 번을 보내 몰림을 더 키웁니다.\n\n'
     '`/srv/retry.sh` 를 고쳐 아래를 모두 만족하게 하세요.\n\n'
     '- 200 이면 본문을 출력하고 0 으로 끝난다\n'
     '- **429·503 만** 다시 보낸다. 400 같은 다른 실패는 다시 보내지 않고 바로 0 이 아닌 값으로 끝난다\n'
     '- 다시 보내기 전에 응답에 Retry-After 가 있으면 **그 초 이상** 기다린다\n'
     '- 기다리는 시간(백오프)은 **0.2초에서 시작해 실패할 때마다 두 배**(0.2 → 0.4 → 0.8 → 1.6초)로 늘리고, Retry-After 가 더 길면 그만큼 기다린다\n'
     '- 처음 보내기를 포함해 **최대 5번**까지만 보내고, 그래도 안 되면 0 이 아닌 값으로 끝난다\n\n'
     '시험: `/srv/retry.sh http://127.0.0.1:9005/order`(처음 두 번 429 와 Retry-After, 그다음 200), `/always`(늘 503, Retry-After 없음), `/bad`(400). '
     '`curl -s http://127.0.0.1:9005/reset` 은 서버의 횟수를 처음으로 돌리고, 서버가 받은 요청은 `cat /srv/.hits`(시각, 상태, Retry-After)로 봅니다.',
     '응답 헤더는 `curl -s -D /tmp/h.txt -o /tmp/b.txt -w \'%{http_code}\' URL` 로 따로 받습니다. 헤더 줄 끝의 `\\r` 은 `tr -d \'\\r\'` 로 지우고 '
     '`awk -F\': *\' \'tolower($1)=="retry-after"{print $2}\'` 로 값을 꺼냅니다. 기다릴 시간은 `max(Retry-After, 백오프)` 로 정하고, 한 번 실패할 때마다 백오프를 두 배로 늘립니다. 소수 계산은 awk 로 합니다(`sleep 0.4` 처럼 소수도 됩니다). '
     '여러 클라이언트가 같은 때 다시 오지 않게 백오프의 10% 안쪽 무작위 지연(jitter)을 더하는 것이 좋습니다.',
     "cat > /srv/retry.sh <<'EOF'\n#!/bin/sh\nurl=$1; n=1; back=0.2\nwhile :; do\n"
     "  code=$(curl -s -D /tmp/h.txt -o /tmp/b.txt -w '%{http_code}' \"$url\")\n"
     "  [ \"$code\" = 200 ] && { cat /tmp/b.txt; exit 0; }\n"
     "  case $code in 429|503) ;; *) exit 1 ;; esac     # 요청이 틀렸으면 다시 보내도 소용없다\n"
     "  [ $n -ge 5 ] && exit 1\n"
     "  ra=$(tr -d '\\r' < /tmp/h.txt | awk -F': *' 'tolower($1)==\"retry-after\"{print $2}')\n"
     "  s=$(od -An -N2 -tu2 /dev/urandom | tr -d ' ')\n"
     "  sleep $(awk -v b=$back -v r=\"${ra:-0}\" -v s=$s 'BEGIN{srand(s); w = (r > b) ? r : b; printf \"%.2f\", w + b * rand() / 10}')    # 무작위 지연(jitter)\n"
     "  back=$(awk -v b=$back 'BEGIN{print b * 2}'); n=$((n+1))\n"
     "done\nEOF\nchmod +x /srv/retry.sh\n"
     "curl -s http://127.0.0.1:9005/reset; /srv/retry.sh http://127.0.0.1:9005/order; echo \" rc=$?\"; cat /srv/.hits\n\n"
     "# 바로 다시 보내는 재시도는 붐비는 서버에 요청을 몇 배로 더 보낸다(재시도 폭풍). 기다리고, 늘리고, 흩고, 횟수를 끊는다\n"
     "# 다시 보내도 되는 요청인지(멱등성)도 따진다. 주문 같은 쓰기는 멱등 키와 함께 보내야 두 번 처리되지 않는다",
     S1,
     [chk('실패가 이어지다 성공하면 Retry-After 를 지켜 다시 보내고 결국 본문을 받는다',
          'curl -s -o /dev/null http://127.0.0.1:9005/reset; out=$(timeout 6 /srv/retry.sh http://127.0.0.1:9005/order 2>/dev/null); '
          '[ "$out" = done ] && [ "$(wc -l < /srv/.hits)" = 3 ] && ' + GAP),
      chk('계속 503 이면 5번까지만 보내고 실패로 끝나며, 기다림이 0.2초부터 두 배씩 늘어난다',
          'curl -s -o /dev/null http://127.0.0.1:9005/reset; timeout 6 /srv/retry.sh http://127.0.0.1:9005/always >/dev/null 2>&1; rc=$?; '
          '[ $rc -ne 0 ] && [ $rc -ne 124 ] && [ "$(wc -l < /srv/.hits)" = 5 ] && '
          "awk 'NR>1 {g[NR]=$1-t} {t=$1} END{exit !(g[2] >= 0.18 && g[3] >= g[2]+0.1 && g[4] >= g[3]+0.25 && g[5] >= g[4]+0.6)}' /srv/.hits"),
      chk('400 은 다시 보내지 않고 실패로 끝난다',
          'curl -s -o /dev/null http://127.0.0.1:9005/reset; timeout 2 /srv/retry.sh http://127.0.0.1:9005/bad >/dev/null 2>&1; rc=$?; '
          '[ $rc -ne 0 ] && [ $rc -ne 124 ] && [ "$(wc -l < /srv/.hits)" = 1 ]')])

# 2 요금제별 한도 (map 파일)
S2 = STOP + "; " + FAST + " " + put(C_TIER) + "; " + put(MAP0, MAP) + "; " + START
NEWKEY = 'p=kp$(date +%N); echo "$p 12" >> ' + MAP + '; ' + RELOAD + ' >/dev/null 2>&1; sleep 1; '
b.nt('요금제마다 다른 한도를 map 파일로 걸기',
     f'`{C}` 는 모든 API 키에 10초당 10건 한도를 겁니다. 유료 고객은 더 많이 써야 해서, 키별 한도를 `{MAP}` 에 `키 한도` 꼴로 적어 두었습니다.\n\n'
     f'설정을 고쳐 **map 파일에 있는 키는 거기 적힌 한도**까지, **map 에 없는 키는 10초당 5건**까지만 받게 하고 반영하세요. '
     '앞으로 영업팀이 map 파일에 줄을 더하고 다시 읽기만 하면 새 고객 한도가 적용되어야 합니다(키 이름을 설정에 적지 않습니다).',
     '`req.hdr(X-Api-Key),map(파일,기본값)` 은 헤더 값을 map 에서 찾아 그 값을, 없으면 기본값을 돌려줍니다. 이 값을 '
     '`http-request set-var(txn.limit) ...` 로 변수에 담고, 지금 요청률에서 한도를 뺀 값이 0 보다 크면 막습니다: '
     '`http-request deny deny_status 429 if { sc_http_req_rate(0),sub(txn.limit) gt 0 }`. '
     f'반영: `{RELOAD}`',
     f"sed -i 's/    http-request deny deny_status 429 if {{ sc_http_req_rate(0) gt 10 }}/    http-request set-var(txn.limit) req.hdr(X-Api-Key),map({MAP.replace('/', chr(92) + '/')},5)\\n    http-request deny deny_status 429 if {{ sc_http_req_rate(0),sub(txn.limit) gt 0 }}/' {C}\n"
     f"grep -A3 track-sc0 {C}\n{RELOAD}\nsleep 1\n"
     "for i in $(seq 25); do curl -s -o /dev/null -w '%{http_code}\\n' -H 'X-Api-Key: k-acme' http://127.0.0.1:8080/; done | sort | uniq -c\n"
     "for i in $(seq 8); do curl -s -o /dev/null -w '%{http_code}\\n' -H 'X-Api-Key: trial' http://127.0.0.1:8080/; done | sort | uniq -c\n\n"
     "# X-Api-Key 가 없는 요청은 추적되지 않아 한도를 받지 않는다. 실제로는 키 없는 요청을 먼저 401 로 막는다\n# 고객별 값을 설정에 박지 않고 map 파일로 빼면 설정을 고치지 않고 고객을 더할 수 있다(관리 소켓의 add map 으로는 다시 읽기 없이도 바뀐다)\n"
     "# 한도를 비용이 아니라 건수로만 세면 무거운 요청과 가벼운 요청이 같게 센다. 필요하면 경로마다 표를 나눈다",
     S2,
     [chk('map 에 새로 적은 키(12)는 10초에 정확히 12건 받는다',
          NEWKEY + 'r=$(' + burst('$p', 16) + '); [ "$(echo "$r" | grep -c 200)" = 12 ] && [ "$(echo "$r" | grep -c 429)" = 4 ]'),
      chk('map 에 없는 키는 10초에 5건까지만 받는다',
          'a=kf$(date +%N); r=$(' + burst('$a', 8) + '); [ "$(echo "$r" | grep -c 200)" = 5 ] && [ "$(echo "$r" | grep -c 429)" = 3 ]'),
      chk('설정에 키 이름을 적지 않았고 설정이 올바르다', f'haproxy -c -q -f {C} && ! grep -q "k-acme\\|k-globex\\|kp[0-9]" {C}')])

# 3 줄 안에서 유료 요청 먼저
S3 = STOP + "; " + SLOW + " " + put(C_PRIO) + "; " + START
b.nt('줄이 길 때 유료 고객 요청을 앞에 세우기',
     f'`{C}` 의 서버는 한 번에 1건만 처리하고(`maxconn 1`), 넘치는 요청은 HAProxy 에서 줄을 섭니다. 요청 하나는 약 1.5초 걸립니다. '
     '무료 요청이 줄을 길게 세우면 **유료 고객(`X-Plan: paid` 헤더)도 맨 뒤에서** 몇 초씩 기다립니다.\n\n'
     '설정을 고쳐 **`X-Plan: paid` 요청이 줄에 선 무료 요청들보다 먼저** 처리되게 하고 반영하세요. 서버 한도 `maxconn 1` 은 그대로 둡니다. 무료 요청을 거절해서는 안 됩니다(조금 늦어질 뿐 모두 200).',
     'HAProxy 는 줄에 선 요청의 순서를 `http-request set-priority-class <정수>` 로 정합니다. **값이 작을수록 먼저** 나가고 기본은 0 입니다. '
     '예: `http-request set-priority-class int(-10) if { req.hdr(X-Plan) -m str paid }` 를 frontend 에 더합니다. '
     f'반영: `{RELOAD}`',
     f"sed -i '/default_backend app/i\\    http-request set-priority-class int(-10) if {{ req.hdr(X-Plan) -m str paid }}' {C}\n{RELOAD}\nsleep 1\n"
     "curl -s -o /dev/null http://127.0.0.1:8080/ & sleep 0.2\n"
     "for i in 1 2 3 4; do curl -s -o /dev/null -w 'free %{time_total}\\n' http://127.0.0.1:8080/ & sleep 0.05; done; sleep 0.2\n"
     "curl -s -o /dev/null -w 'paid %{http_code} %{time_total}\\n' -H 'X-Plan: paid' http://127.0.0.1:8080/\nwait\n\n"
     "# 우선순위는 줄 안의 순서만 바꾼다. 유료 요청이 계속 몰리면 무료 요청은 timeout queue 까지 밀릴 수 있다(굶주림)\n"
     "# 그래서 우선순위와 함께 무료 쪽 한도나 줄 길이 제한을 둔다. set-priority-offset 은 '몇 밀리초 앞으로' 처럼 시간으로 당긴다",
     S3,
     [chk('무료 요청 넷이 줄에 있어도 유료 요청은 3.6초 안에 200 을 받고, 무료 요청도 모두 200 이다',
          'rm -f /tmp/free.txt; curl -s -o /dev/null -m 20 http://127.0.0.1:8080/ & sleep 0.2; '
          'for i in 1 2 3 4; do curl -s -o /dev/null -m 20 -w "%{http_code}\\n" http://127.0.0.1:8080/ >> /tmp/free.txt & sleep 0.05; done; sleep 0.2; '
          'r=$(curl -s -o /dev/null -m 20 -w "%{http_code} %{time_total}" -H "X-Plan: paid" http://127.0.0.1:8080/); wait; '
          '[ "$(grep -c 200 /tmp/free.txt)" = 4 ] && echo "$r" | awk \'{exit !($1 == 200 && $2 < 3.6)}\''),
      chk('서버 한도 maxconn 1 은 그대로다', f'haproxy -c -q -f {C} && grep -Eq "^ *server s1 127.0.0.1:9003 maxconn 1( |$)" {C}')])

# 4 IP 하나의 동시 연결 수 한도
S4 = STOP + "; " + SLOW + " " + put(C_CONN) + "; " + START
PAR = 'rm -f /tmp/par.txt; for i in 1 2 3 4; do curl -s -o /dev/null -m 10 -w "%{http_code}\\n" http://127.0.0.1:8080/ >> /tmp/par.txt & sleep 0.05; done; '
b.nt('IP 하나가 동시에 붙잡는 연결 수 제한하기',
     f'`{C}` 의 쇼핑몰 서버는 요청 하나에 약 1.5초가 걸립니다. 어떤 크롤러가 한 IP 에서 동시에 수십 개 요청을 열어 서버 자리를 다 차지합니다.\n\n'
     '설정을 고쳐 **보내는 IP 하나가 동시에 처리 중인 요청을 2개까지만** 허용하고, 그 이상은 **429** 로 바로 거절하게 하고 반영하세요. '
     '다른 IP 의 요청은 영향을 받지 않아야 하고, 앞의 요청이 끝나면 같은 IP 도 다시 받아야 합니다. '
     '(다른 IP 시험: `curl --interface 127.0.0.2 http://127.0.0.1:8080/`)',
     '초당 요청 수가 아니라 **지금 열려 있는 연결 수**를 셉니다. stick-table 에 `store conn_cur` 를 두고, `http-request track-sc0 src table 표이름` 으로 IP 를 추적한 뒤 '
     '`http-request deny deny_status 429 if { sc_conn_cur(0) gt 2 }` 로 막습니다. 표는 1071 처럼 별도 backend 에 `stick-table type ip size 10k expire 30s store conn_cur` 로 만듭니다. '
     f'반영: `{RELOAD}`',
     f"cat >> {C} <<'EOF'\n\nbackend per_ip\n    stick-table type ip size 10k expire 30s store conn_cur\nEOF\n"
     f"sed -i '/default_backend app/i\\    http-request track-sc0 src table per_ip\\n    http-request deny deny_status 429 if {{ sc_conn_cur(0) gt 2 }}' {C}\n{RELOAD}\nsleep 1\n"
     "for i in 1 2 3 4; do curl -s -o /dev/null -w '%{http_code} ' http://127.0.0.1:8080/ & sleep 0.05; done; wait; echo\n\n"
     "# 초당 요청 수 한도는 느린 요청을 오래 붙잡는 클라이언트를 못 막는다. 동시 연결 수는 서버 자리를 직접 지킨다\n"
     "# 같은 NAT 뒤 사람들은 한 IP 로 보이니 값을 너무 작게 잡지 않는다. 로그인 뒤라면 사용자 단위로 센다",
     S4,
     [chk('한 IP 가 동시에 4개를 보내면 2개는 200, 2개는 429 다',
          PAR + 'wait; [ "$(grep -c 200 /tmp/par.txt)" = 2 ] && [ "$(grep -c 429 /tmp/par.txt)" = 2 ]'),
      chk('한 IP 가 꽉 차 있어도 다른 IP 는 200 이다',
          PAR + 'sleep 0.2; r=$(curl -s -o /dev/null -m 10 -w "%{http_code}" --interface 127.0.0.2 http://127.0.0.1:8080/); wait; [ "$r" = 200 ]'),
      chk('앞의 요청이 끝나면 같은 IP 도 다시 200 이다',
          PAR + 'wait; sleep 0.3; [ "$(curl -s -o /dev/null -m 10 -w "%{http_code}" http://127.0.0.1:8080/)" = 200 ]')])

# 5 느린 헤더(slowloris)
S5 = STOP + "; " + FAST + " " + put(C_SLOWHDR) + "; " + START
b.nt('헤더를 아주 천천히 보내 연결을 붙잡는 요청 끊기',
     f'`{C}` 의 API 에 헤더를 몇 초에 한 줄씩 보내 연결을 오래 붙잡는 요청이 몰립니다(slowloris). 지금은 `timeout client 30s` 뿐이라 조금씩이라도 보내는 한 연결이 계속 살아 있습니다.\n\n'
     '설정을 고쳐 **요청 헤더 전체가 5초 안에 다 오지 않으면 408 로 끊게** 하고 반영하세요. 헤더를 1초쯤 걸려 보내는 보통의 느린 클라이언트는 정상(200)이어야 합니다.\n\n'
     '시험: `(printf "GET / HTTP/1.1\\r\\nHost: x\\r\\n"; sleep 8) | nc 127.0.0.1 8080`',
     '`timeout client` 는 클라이언트가 아무것도 보내지 않는 시간을 재므로, 조금씩 보내면 계속 살아 있습니다. '
     '요청 헤더를 다 받기까지의 전체 시간은 **`timeout http-request`** 로 따로 정합니다(defaults 나 frontend 에 `timeout http-request 5s`). '
     f'반영: `{RELOAD}`',
     f"sed -i 's/    timeout client 30s/    timeout client 30s\\n    timeout http-request 5s/' {C}\n{RELOAD}\nsleep 1\n"
     "(printf 'GET / HTTP/1.1\\r\\nHost: x\\r\\n'; sleep 8) | timeout 7 nc 127.0.0.1 8080 | head -1\n\n"
     "# 느린 연결 수백 개면 연결 자리(maxconn)가 바닥난다. 헤더 시간 제한, IP 당 연결 수 한도, 앞단 버퍼링을 함께 쓴다\n"
     "# 본문을 천천히 보내는 공격은 option http-buffer-request 와 같이 timeout http-request 로 잡는다",
     S5,
     [chk('헤더가 다 오지 않은 연결은 6초 안에 408 을 받는다',
          'r=$( (printf "GET / HTTP/1.1\\r\\nHost: x\\r\\n"; sleep 6) | timeout 6 nc 127.0.0.1 8080 | head -1); echo "$r" | grep -q " 408"'),
      chk('헤더를 1초 걸려 보내는 요청은 200 이다',
          'r=$( (printf "GET / HTTP/1.1\\r\\nHost: x\\r\\n"; sleep 1; printf "Connection: close\\r\\n\\r\\n"; sleep 1) | timeout 4 nc 127.0.0.1 8080 | head -1); echo "$r" | grep -q " 200"'),
      chk('설정이 올바르다', f'haproxy -c -q -f {C}')])

# 6 경로별 본문 크기 한도
S6 = STOP + "; " + FAST + " " + put(C_SLOWHDR) + "; " + START + "; head -c 2000000 /dev/zero > /tmp/2m.bin; head -c 11000000 /dev/zero > /tmp/11m.bin"
def post(path, f):
    return f'curl -s -o /dev/null -m 20 -w "%{{http_code}}" --data-binary @{f} http://127.0.0.1:8080{path}'
b.nt('경로마다 본문 크기 한도 걸기(413)',
     f'`{C}` 의 API 에 수십 MB 짜리 JSON 을 보내는 요청이 와서 서버 메모리를 씁니다. 파일 올리기(`/upload` 로 시작하는 경로)만 큰 본문이 필요합니다.\n\n'
     '설정을 고쳐 본문 크기(`Content-Length`)가 **`/upload` 는 10MB(10485760바이트), 그 밖의 경로는 1MB(1048576바이트)** 를 넘으면 서버에 보내지 않고 **413** 으로 거절하게 하고 반영하세요. '
     '한도 안의 요청은 그대로 200 이어야 합니다. 시험 파일: `/tmp/2m.bin`(2MB), `/tmp/11m.bin`(11MB).\n\n'
     '시험: `curl -s -o /dev/null -w "%{http_code}\\n" --data-binary @/tmp/2m.bin http://127.0.0.1:8080/api`',
     '요청 헤더 값을 숫자로 읽는 `req.hdr_val(content-length)` 와 경로 조건 `path_beg /upload` 를 함께 씁니다. 예: '
     '`http-request deny deny_status 413 if !{ path_beg /upload } { req.hdr_val(content-length) gt 1048576 }` 와 '
     '`/upload` 용 10485760 줄을 frontend 에 더합니다. '
     f'반영: `{RELOAD}`',
     f"sed -i '/default_backend app/i\\    http-request deny deny_status 413 if !{{ path_beg /upload }} {{ req.hdr_val(content-length) gt 1048576 }}\\n    http-request deny deny_status 413 if {{ path_beg /upload }} {{ req.hdr_val(content-length) gt 10485760 }}' {C}\n{RELOAD}\nsleep 1\n"
     "for f in 2m 11m; do for p in /api /upload; do echo \"$f $p $(curl -s -o /dev/null -w '%{http_code}' --data-binary @/tmp/$f.bin http://127.0.0.1:8080$p)\"; done; done\n\n"
     "# 앞단에서 헤더만 보고 거절하면 큰 본문을 받지도 않는다(curl 은 Expect: 100-continue 로 먼저 묻는다)\n"
     "# Content-Length 없이 chunked 로 보내는 본문은 이 조건에 걸리지 않으니, 서버(앱)에도 최대 본문 크기를 꼭 둔다",
     S6,
     [chk('/api 에 2MB 는 413, 작은 본문은 200 이다',
          '[ "$(' + post('/api', '/tmp/2m.bin') + ')" = 413 ] && [ "$(curl -s -o /dev/null -m 10 -w "%{http_code}" -d hi http://127.0.0.1:8080/api)" = 200 ]'),
      chk('/upload 에 2MB 는 200, 11MB 는 413 이다',
          '[ "$(' + post('/upload', '/tmp/2m.bin') + ')" = 200 ] && [ "$(' + post('/upload/photo', '/tmp/11m.bin') + ')" = 413 ]'),
      chk('설정이 올바르다', f'haproxy -c -q -f {C}')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    2: '''# map 파일에서 키의 한도를 찾아 두고(없으면 5), 요청 수에서 한도를 뺀 값이 0 보다 크면 거절한다
```edit /srv/haproxy/haproxy.cfg
     http-request track-sc0 req.hdr(X-Api-Key) table per_key
-    http-request deny deny_status 429 if { sc_http_req_rate(0) gt 10 }
+    http-request set-var(txn.limit) req.hdr(X-Api-Key),map(/srv/haproxy/limits.map,5)
+    http-request deny deny_status 429 if { sc_http_req_rate(0),sub(txn.limit) gt 0 }
     default_backend app
```

grep -A3 track-sc0 /srv/haproxy/haproxy.cfg
haproxy -c -q -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
sleep 1
for i in $(seq 25); do curl -s -o /dev/null -w '%{http_code}\\n' -H 'X-Api-Key: k-acme' http://127.0.0.1:8080/; done | sort | uniq -c
for i in $(seq 8); do curl -s -o /dev/null -w '%{http_code}\\n' -H 'X-Api-Key: trial' http://127.0.0.1:8080/; done | sort | uniq -c

# X-Api-Key 가 없는 요청은 추적되지 않아 한도를 받지 않는다. 실제로는 키 없는 요청을 먼저 401 로 막는다
# 고객별 값을 설정에 박지 않고 map 파일로 빼면 설정을 고치지 않고 고객을 더할 수 있다(관리 소켓의 add map 으로는 다시 읽기 없이도 바뀐다)
# 한도를 비용이 아니라 건수로만 세면 무거운 요청과 가벼운 요청이 같게 센다. 필요하면 경로마다 표를 나눈다''',
    3: '''# X-Plan 이 paid 인 요청의 우선순위를 높인다. 숫자가 작을수록 줄에서 먼저 나간다
```edit /srv/haproxy/haproxy.cfg
     bind *:8080
+    http-request set-priority-class int(-10) if { req.hdr(X-Plan) -m str paid }
     default_backend app
```

haproxy -c -q -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid); sleep 1
curl -s -o /dev/null http://127.0.0.1:8080/ & sleep 0.2; for i in 1 2 3 4; do curl -s -o /dev/null -w 'free %{time_total}\\n' http://127.0.0.1:8080/ & sleep 0.05; done; sleep 0.2; curl -s -o /dev/null -w 'paid %{http_code} %{time_total}\\n' -H 'X-Plan: paid' http://127.0.0.1:8080/; wait

# 우선순위는 줄 안의 순서만 바꾼다. 유료 요청이 계속 몰리면 무료 요청은 timeout queue 까지 밀릴 수 있다(굶주림)
# 그래서 우선순위와 함께 무료 쪽 한도나 줄 길이 제한을 둔다. set-priority-offset 은 '몇 밀리초 앞으로' 처럼 시간으로 당긴다''',
    4: '''# IP 마다 지금 붙은 연결 수(conn_cur)를 세는 표를 만들고, 2개를 넘으면 429 로 거절한다
```edit /srv/haproxy/haproxy.cfg
     bind *:8080
+    http-request track-sc0 src table per_ip
+    http-request deny deny_status 429 if { sc_conn_cur(0) gt 2 }
     default_backend app
```

```edit /srv/haproxy/haproxy.cfg
     server s1 127.0.0.1:9003 maxconn 50
+
+backend per_ip
+    stick-table type ip size 10k expire 30s store conn_cur
```

haproxy -c -q -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
sleep 1
for i in 1 2 3 4; do curl -s -o /dev/null -w '%{http_code} ' http://127.0.0.1:8080/ & sleep 0.05; done; wait; echo

# 초당 요청 수 한도는 느린 요청을 오래 붙잡는 클라이언트를 못 막는다. 동시 연결 수는 서버 자리를 직접 지킨다
# 같은 NAT 뒤 사람들은 한 IP 로 보이니 값을 너무 작게 잡지 않는다. 로그인 뒤라면 사용자 단위로 센다''',
    5: '''# 요청 헤더를 다 보낼 때까지 5초만 기다린다
```edit /srv/haproxy/haproxy.cfg
     timeout client 30s
+    timeout http-request 5s
     timeout server 30s
```

haproxy -c -q -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
sleep 1
(printf 'GET / HTTP/1.1\\r\\nHost: x\\r\\n'; sleep 8) | timeout 7 nc 127.0.0.1 8080 | head -1

# 느린 연결 수백 개면 연결 자리(maxconn)가 바닥난다. 헤더 시간 제한, IP 당 연결 수 한도, 앞단 버퍼링을 함께 쓴다
# 본문을 천천히 보내는 공격은 option http-buffer-request 와 같이 timeout http-request 로 잡는다''',
    6: '''# content-length 헤더의 값을 경로마다 다른 한도(바이트)와 비교한다. 1MB 는 1048576, 10MB 는 10485760 이다
```edit /srv/haproxy/haproxy.cfg
     bind *:8080
+    http-request deny deny_status 413 if !{ path_beg /upload } { req.hdr_val(content-length) gt 1048576 }
+    http-request deny deny_status 413 if { path_beg /upload } { req.hdr_val(content-length) gt 10485760 }
     default_backend app
```

haproxy -c -q -f /srv/haproxy/haproxy.cfg && haproxy -D -f /srv/haproxy/haproxy.cfg -p /run/haproxy.pid -sf $(cat /run/haproxy.pid)
sleep 1
for f in 2m 11m; do for p in /api /upload; do echo "$f $p $(curl -s -o /dev/null -w '%{http_code}' --data-binary @/tmp/$f.bin http://127.0.0.1:8080$p)"; done; done

# 앞단에서 헤더만 보고 거절하면 큰 본문을 받지도 않는다(curl 은 Expect: 100-continue 로 먼저 묻는다)
# Content-Length 없이 chunked 로 보내는 본문은 이 조건에 걸리지 않으니, 서버(앱)에도 최대 본문 크기를 꼭 둔다'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    1: dict(file='/srv/retry.sh', runs=['curl -s http://127.0.0.1:9005/reset; /srv/retry.sh http://127.0.0.1:9005/order; echo " rc=$?"; cat /srv/.hits'], hint='여러 값 중 하나인지는 `case $code in 429|503) ;; *) exit 1 ;; esac` 로 가릅니다. 헤더 값은 `tr -d \'\\r\' < /tmp/h.txt | awk -F\': *\' \'tolower($1)=="retry-after"{print $2}\'` 로 꺼냅니다. 소수 계산은 `awk -v b=$back \'BEGIN {print b * 2}\'` 처럼 합니다(`sleep 0.4` 처럼 소수도 됩니다).', end='실패하자마자 다시 보내면 붐비는 서버를 더 누른다. 서버가 알려 준 시간(Retry-After)을 지키고, 없으면 기다리는 시간을 두 배씩 늘린다\n여러 클라이언트가 같은 순간에 다시 오지 않게 기다리는 시간에 작은 무작위 값(jitter)을 더하면 더 좋다', code=r'''
#!/bin/sh
# 사용법: /srv/retry.sh URL   200 이면 본문을 찍고 0 으로 끝난다
url=$1; n=1
back=0.2                       # 다음에 기다릴 시간(초)
while :; do
  # 응답 헤더는 /tmp/h.txt, 본문은 /tmp/b.txt 에 받는다
  code=$(curl -s -D /tmp/h.txt -o /tmp/b.txt -w '%{http_code}' "$url")
  [ "$code" = 200 ] && { cat /tmp/b.txt; exit 0; }
  #[ 429 와 503 이 아니면 다시 보내지 않고 바로 1 로 끝낸다
  #> 400 처럼 요청이 틀린 실패는 다시 보내도 똑같다
  case $code in 429|503) ;; *) exit 1 ;; esac
  #]
  [ $n -ge 5 ] && exit 1       # 처음을 포함해 5번까지만
  #[ /tmp/h.txt 에서 Retry-After 의 값을 ra 에 담는다(줄 끝의 \r 은 tr -d 로 지운다). 없으면 0
  #| ra=0
  ra=$(tr -d '\r' < /tmp/h.txt | awk -F': *' 'tolower($1) == "retry-after" {print $2}')
  ra=${ra:-0}
  #]
  #[ ra 와 back 중 더 큰 값을 w 에 담는다. 소수라 awk 로 비교한다
  #| w=0
  w=$(awk -v r=$ra -v b=$back 'BEGIN {print (r > b ? r : b)}')
  #]
  sleep $w
  #[ back 을 두 배로 늘린다(awk 로 계산)
  back=$(awk -v b=$back 'BEGIN {print b * 2}')
  #]
  n=$((n + 1))
done
'''),
})

if __name__ == '__main__':
    preview(b)
