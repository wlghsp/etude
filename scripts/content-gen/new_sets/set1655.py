import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from comm_lab import L, LOGD, put, setup, haproxy_cfg, wait_ports, LAB_HAPROXY_START
# 세트 1655: 서비스 간 통신 단원 185(통신 방식 고르기, HTTP/3·QUIC 포함) 첫 세트. 객관식 4 + 순서 1 + 빈칸 1 + 실습 2.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md (2026-12-17 Jiho "진행"). 종합 단원이라 퀴즈 비중이 크고, 분야 전체 실습 비율은 45% 이상을 지킨다.
# HTTP/3 는 이 이미지의 curl 7.81 이 지원하지 않아(QUIC 없음) 실습으로 직접 붙지 않는다. 대신 서버가 HTTP/3 를 알리는 Alt-Svc 머리글을 읽는다.
# 실습 1: 두 번째 HAProxy(mode tcp)가 무작위 포트 5개를 http/1.1(8080)·TLS h2(8443)·h2c(8081)·gRPC(50051)·Redis(6379) 로 넘긴다. 학습자는 직접 붙어 보고 무엇인지 알아낸다.
# 실제로 확인한 것: h2c 포트(HAProxy bind proto h2)에 HTTP/1.1 로 붙으면 응답 없이 끊기고, --http2-prior-knowledge 면 8080 의 첫 화면이 온다.
#   gRPC 포트는 grpcurl -plaintext list 가 서비스 목록을 준다. TLS 포트는 openssl s_client -alpn h2 에 "ALPN protocol: h2".

DOCS = [{"title": "MDN: HTTP/3", "url": "https://developer.mozilla.org/en-US/docs/Glossary/HTTP_3"},
        {"title": "MDN: Alt-Svc", "url": "https://developer.mozilla.org/ko/docs/Web/HTTP/Reference/Headers/Alt-Svc"},
        {"title": "RFC 9000 QUIC", "url": "https://www.rfc-editor.org/rfc/rfc9000"}]

REDIS = r'''if [ -f /run/commlab/redis.pid ]; then p=$(cat /run/commlab/redis.pid); kill -0 "$p" 2>/dev/null && grep -q redis-server /proc/$p/cmdline 2>/dev/null && kill -9 "$p"; rm -f /run/commlab/redis.pid; sleep 0.2; fi
redis-server --daemonize yes --port 6379 --bind 127.0.0.1 --save '' --appendonly no --pidfile /run/commlab/redis.pid --logfile /var/log/commlab/redis.out >/dev/null
i=0; until redis-cli ping 2>/dev/null | grep -q PONG; do i=$((i+1)); [ $i -lt 50 ] || exit 1; sleep 0.1; done
'''

b = SetBuilder(1655, '통신 방식 고르기 1: HTTP/3·QUIC, 상황별 선택, 포트 너머 프로토콜 알아내기',
               '지금까지 다룬 통신 방식을 상황에 맞게 고르는 기준을 정리합니다. HTTP/3 와 QUIC 이 TCP 위 HTTP/2 의 어떤 한계를 푸는지 보고, '
               '서버가 HTTP/3 를 알리는 방법을 확인하고, 이름 없는 포트들에 직접 붙어 어떤 프로토콜인지 알아냅니다.',
               'linux-comm', '서비스 간 통신', 185, 50, '🧭', DOCS, 1655)
b.use_case = '새 서비스를 붙일 때 REST·gRPC·SSE·WebSocket·메시지 중 무엇을 쓸지 근거를 들어 고르고, 모르는 포트가 무엇을 말하는지 직접 확인할 수 있어요.'

b.choice('HTTP/3 가 푸는 문제',
         'HTTP/2 는 연결 하나에 여러 요청을 동시에 실어 HTTP 수준의 줄서기 문제를 풀었습니다. 그런데 손실이 잦은 모바일 망에서는 여전히 한 요청이 늦으면 다른 요청도 함께 멈춥니다. HTTP/3(QUIC)가 이 문제를 푸는 방법은?',
         'HTTP/2 의 스트림들은 결국 TCP 바이트 흐름 하나 위에 있습니다. TCP 는 빠진 바이트가 올 때까지 뒤 데이터를 넘기지 않습니다.',
         ['UDP 위에서 스트림마다 따로 손실을 복구한다', '요청마다 TCP 연결을 새로 열어 따로 보낸다', '머리글을 압축해 패킷 손실 자체를 줄인다', 'TCP 혼잡 제어를 꺼서 재전송을 없앤다'], 0,
         'HTTP/2 는 TCP 하나 위에 스트림을 섞어 보내므로 패킷 하나가 빠지면 TCP 가 뒤의 모든 스트림 데이터를 붙잡습니다(TCP 수준 줄서기). '
         'QUIC 은 UDP 위에서 스트림을 직접 관리해, 손실된 스트림만 기다리고 나머지는 계속 넘깁니다. TLS 1.3 도 QUIC 안에 들어 있어 연결 준비 왕복도 줄어듭니다.')
b.choice('와이파이에서 LTE 로 바뀌어도',
         '휴대폰이 와이파이에서 LTE 로 바뀌면 IP 주소가 달라집니다. TCP 위 HTTP/2 는 연결을 새로 맺어야 하는데, QUIC 은 같은 연결을 이어 갈 수 있습니다. 그 이유는?',
         'TCP 연결은 무엇으로 구분되는지, QUIC 은 무엇으로 구분하는지 비교해 보세요.',
         ['연결을 IP·포트가 아닌 연결 ID 로 구분한다', 'LTE 망이 예전 IP 를 그대로 넘겨준다', 'QUIC 은 연결이라는 개념 없이 요청마다 보낸다', '서버가 새 IP 를 DNS 로 미리 알아 둔다'], 0,
         'TCP 연결은 (출발 IP, 출발 포트, 도착 IP, 도착 포트) 네 값으로 구분해 하나만 바뀌어도 끊깁니다. '
         'QUIC 은 연결 ID 로 구분하므로 주소가 바뀌어도 같은 연결로 알아보고 이어 갑니다(연결 이전, connection migration).')
b.choice('내부 서비스 사이 호출',
         '사내 서비스 30개가 서로 초당 수만 번 부릅니다. 팀마다 언어가 다르고, 요청·응답 형식이 바뀔 때 깨지는 것을 미리 알고 싶습니다. 브라우저가 직접 부르는 일은 없습니다. 가장 알맞은 것은?',
         '스키마로 계약을 정하고 코드를 만들어 주는 방식, 그리고 연결 재사용·작은 메시지를 생각해 보세요.',
         ['proto 스키마로 계약을 정한 gRPC', '서비스마다 다른 JSON 을 쓰는 REST', '모든 호출을 Redis Pub/Sub 방송으로', '브라우저와 같은 SSE 스트림으로 호출'], 0,
         'gRPC 는 .proto 로 계약을 정하고 여러 언어의 코드를 만들어 주어, 형식이 바뀌면 컴파일·호환성 검사에서 드러납니다. HTTP/2 연결 재사용과 작은 이진 메시지로 많은 호출에 유리합니다. '
         '브라우저가 부르는 공개 API 라면 REST/JSON 이 다루기 쉽고, 결과를 기다리지 않아도 되는 일은 메시지가 낫습니다.')
b.choice('회사 프록시 뒤 대시보드',
         '사내 모니터링 대시보드가 서버에서 1초마다 바뀌는 숫자를 받아 보여 주기만 합니다. 사용자는 대부분 회사 프록시 뒤에 있고, 프록시가 낯선 업그레이드 연결을 자주 끊습니다. 가장 무난한 선택은?',
         '데이터가 한 방향으로만 흐르는지, 그리고 평범한 HTTP 응답으로 보낼 수 있는지 보세요.',
         ['SSE 로 서버가 밀어 주고 끊기면 이어 받기', 'WebSocket 으로 양방향 연결을 계속 유지', '0.1초마다 짧은 폴링으로 숫자를 물어보기', 'gRPC 양방향 스트림을 브라우저에서 직접 열기'], 0,
         '받기만 하는 화면이고 프록시를 지나야 하므로 평범한 HTTP 응답인 SSE 가 무난합니다. 끊기면 브라우저가 Last-Event-ID 로 이어 받습니다(유휴 시간 제한은 하트비트로 넘깁니다). '
         'WebSocket 은 업그레이드를 막는 프록시에서 문제가 생기기 쉽고, 0.1초 폴링은 낭비가 크며, 브라우저는 gRPC 를 바로 쓰지 못합니다(gRPC-Web 이 따로 필요).')
b.order('브라우저가 HTTP/3 로 옮겨 가는 순서',
        '브라우저가 어떤 사이트에 처음 갈 때부터 HTTP/3 로 통신하게 되기까지의 순서입니다. 차례대로 놓으세요.',
        '브라우저는 처음에는 그 사이트가 HTTP/3 를 하는지 모릅니다. 알게 되는 것은 첫 응답을 받은 뒤입니다.',
        ['다음 요청부터 UDP 443 으로 QUIC 연결을 시도한다', 'TCP 로 TLS 연결을 맺고 HTTP/2 로 첫 요청을 보낸다', 'UDP 가 막혀 있으면 TCP 의 HTTP/2 로 돌아간다', '응답의 Alt-Svc 머리글에서 h3 를 알게 된다'], [1, 3, 0, 2],
        '처음엔 TCP+TLS(HTTP/2 또는 1.1)로 붙습니다. 응답의 `Alt-Svc: h3=":443"` 로 HTTP/3 를 알게 되고, 다음부터 UDP 로 QUIC 을 시도합니다. '
        '회사망처럼 UDP 443 이 막혀 있으면 실패하고 TCP 로 돌아가므로, 서버는 HTTP/3 를 켜도 TCP 쪽을 함께 열어 둡니다. DNS 의 HTTPS 레코드로 처음부터 알리는 방법도 있습니다.')
b.fill('HTTP/3 를 알리는 머리글',
       '서버가 같은 사이트를 HTTP/3 로도 쓸 수 있다고 알리는 응답 머리글입니다. 빈칸을 채우세요.',
       '머리글 이름은 "다른 서비스(대체 서비스)" 라는 뜻이고, HTTP/3 가 쓰는 전송 계층은 TCP 가 아닙니다.',
       'HTTP/2 200\n{0}: h3=":443"; ma=86400\n\n# 이 응답을 받은 브라우저는 다음 연결을 {1} 443 포트의 QUIC 으로 시도한다',
       ['alt-svc', 'UDP', 'upgrade', 'TCP', 'location', 'SCTP'], [0, 1],
       '`Alt-Svc`(Alternative Services) 는 "같은 사이트를 이 프로토콜·포트로도 쓸 수 있다" 고 알립니다. `h3` 는 HTTP/3, `ma` 는 그 정보를 기억할 초입니다. '
       'HTTP/3 는 QUIC 위에서 돌고 QUIC 은 UDP 를 씁니다. `Upgrade` 는 같은 연결을 WebSocket·h2c 로 바꿀 때 씁니다.')

# ---- 실습 1: 이름 없는 포트 5개의 프로토콜 알아내기
S1 = setup('http tls grpc', after=REDIS + r'''set -- $(shuf -i 9470-9499 -n5)
KINDS=$(printf '%s\n' http1:8080 h2-tls:8443 h2c:8081 grpc:50051 redis:6379 | shuf)
{ printf 'global\n    log stdout format raw local0\ndefaults\n    mode tcp\n    timeout connect 5s\n    timeout client 60s\n    timeout server 60s\n'
  i=0; for kv in $KINDS; do i=$((i+1)); eval p=\${$i}; printf 'listen p%s\n    bind 127.0.0.1:%s\n    server s 127.0.0.1:%s\n' $p $p ${kv#*:}; done; } > /run/commlab/lab-haproxy.cfg
: > /var/tmp/.lab_ans; i=0; for kv in $KINDS; do i=$((i+1)); eval p=\${$i}; echo "$p ${kv%%:*}" >> /var/tmp/.lab_ans; done
sort -n /var/tmp/.lab_ans -o /var/tmp/.lab_ans
cut -d' ' -f1 /var/tmp/.lab_ans > /srv/lab/ports.txt
''' + LAB_HAPROXY_START + r'''for p in $(cat /srv/lab/ports.txt); do i=0; until nc -z 127.0.0.1 $p 2>/dev/null; do i=$((i+1)); [ $i -lt 50 ] || exit 1; sleep 0.1; done; done
rm -f /run/commlab/lab-haproxy.cfg
''')
b.nt('포트 너머의 프로토콜 알아내기',
     '이 터미널의 `/srv/lab/ports.txt` 에 포트 5개가 있습니다. 각 포트 뒤에는 다음 다섯 가지가 하나씩 있습니다(이름표는 없음):\n'
     '- `http1`: 평문 HTTP/1.1 웹 서버\n- `h2-tls`: TLS 로 HTTP/2 를 하는 서버(인증서는 자체 서명)\n- `h2c`: TLS 없이 처음부터 HTTP/2 로만 말하는 서버\n'
     '- `grpc`: 평문 gRPC 서버(리플렉션 켬)\n- `redis`: Redis\n\n'
     '직접 붙어 보고 `/srv/lab/answer.txt` 에 `포트 이름` 을 한 줄씩 적으세요(이름은 위 영문 그대로, 줄 순서는 상관없음).',
     '`curl -s http://localhost:포트/`, `curl -sk https://localhost:포트/ -w "%{http_version}"`, `curl -s --http2-prior-knowledge http://localhost:포트/`, '
     '`grpcurl -plaintext localhost:포트 list`, `redis-cli -p 포트 ping` 을 차례로 대 보세요. `-m 2` 로 기다리는 시간을 줄이면 편합니다. '
     'h2c 와 gRPC 는 둘 다 TLS 없는 HTTP/2 라 HTTP/2 로 붙는 것만으로는 구분되지 않습니다.',
     'for p in $(cat /srv/lab/ports.txt); do\n'
     '  if redis-cli -p $p ping 2>/dev/null | grep -q PONG; then k=redis\n'
     '  elif curl -sk -m 2 -o /dev/null https://localhost:$p/; then k=h2-tls\n'
     '  elif curl -s -m 2 -o /dev/null --http1.1 http://localhost:$p/; then k=http1\n'
     '  elif grpcurl -plaintext -max-time 2 localhost:$p list >/dev/null 2>&1; then k=grpc\n'
     '  else k=h2c; fi\n  echo "$p $k"\ndone | tee /srv/lab/answer.txt\n\n'
     '# 포트 번호만 보고 짐작하지 말고 말을 걸어 본다. TLS 는 ALPN(openssl s_client -alpn h2)으로 무엇을 하는지도 알 수 있다',
     S1,
     [chk('다섯 포트의 프로토콜을 모두 맞혔다', '[ "$(sort -n /srv/lab/answer.txt 2>/dev/null | awk \'NF{print $1, $2}\')" = "$(cat /var/tmp/.lab_ans)" ]')])

# ---- 실습 2: Alt-Svc 읽기
S2 = setup('http', after=r'''H=$(shuf -i 8400-8999 -n1); MA=$(( (1 + RANDOM % 48) * 3600 )); W=$(shuf -i 9461-9469 -n1)
echo "$H $MA" > /var/tmp/.lab_ans
cat > /run/commlab/lab-haproxy.cfg <<CFG
global
    log stdout format raw local0
defaults
    mode http
    timeout connect 5s
    timeout client 60s
    timeout server 60s
frontend web
    bind 127.0.0.1:$W
    http-response set-header Alt-Svc 'h3=":$H"; ma=$MA'
    default_backend app
backend app
    server app 127.0.0.1:8080
CFG
echo "http://localhost:$W/" > /srv/lab/url.txt
''' + LAB_HAPROXY_START + r'''i=0; until nc -z 127.0.0.1 $W 2>/dev/null; do i=$((i+1)); [ $i -lt 50 ] || exit 1; sleep 0.1; done
rm -f /run/commlab/lab-haproxy.cfg
''')
b.nt('서버가 알리는 HTTP/3 주소 읽기',
     '`/srv/lab/url.txt` 의 웹 서버는 HTTP/3 도 한다고 응답 머리글로 알리고 있습니다. '
     '브라우저가 HTTP/3 로 시도할 **UDP 포트**와, 그 정보를 기억할 **시간(초)** 을 `/srv/lab/h3.txt` 에 `포트 초` 한 줄로 적으세요(예: `443 86400`).\n\n'
     '이 터미널의 curl 은 HTTP/3 를 하지 못하므로 실제로 붙지는 않습니다. 머리글만 읽으면 됩니다.',
     '`curl -sI 주소` 로 응답 머리글만 보세요. `h3=":포트"` 와 `ma=초` 를 찾습니다.',
     'curl -sI "$(cat /srv/lab/url.txt)" | grep -i alt-svc\n'
     'curl -sI "$(cat /srv/lab/url.txt)" | grep -i alt-svc | sed -E \'s/.*h3=":([0-9]+)".*ma=([0-9]+).*/\\1 \\2/\' > /srv/lab/h3.txt\ncat /srv/lab/h3.txt\n\n'
     '# 같은 호스트의 다른 포트로 HTTP/3 를 알릴 수 있다. 방화벽이 그 UDP 포트를 막으면 브라우저는 조용히 TCP 로 돌아가므로, HTTP/3 가 실제로 쓰이는지는 브라우저 개발자 도구의 Protocol(h3) 로 확인한다',
     S2,
     [chk('HTTP/3 포트와 기억 시간이 맞다', '[ "$(awk \'NF{print $1, $2}\' /srv/lab/h3.txt 2>/dev/null)" = "$(cat /var/tmp/.lab_ans)" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    7: EX + '''cat /srv/lab/ports.txt

# 포트마다 네 가지로 말을 걸어 본다
for p in $(cat /srv/lab/ports.txt); do
  echo "== $p"
  timeout 2 redis-cli -p $p ping
  curl -sk -m 2 -o /dev/null -w "https: HTTP/%{http_version} %{http_code}\\n" https://localhost:$p/
  curl -s -m 2 --http1.1 -o /dev/null -w "http/1.1: %{http_code}\\n" http://localhost:$p/
  grpcurl -plaintext -max-time 2 localhost:$p list
done

# PONG 이면 redis, https 가 200 이면 h2-tls, http/1.1 이 200 이면 http1, 서비스 이름이 나오면 grpc, 모두 아니면 h2c 다
cat > /srv/lab/answer.txt <<'EOF'
9472 h2c
9477 http1
9480 h2-tls
9482 redis
9484 grpc
EOF

# 포트 번호만 보고 짐작하지 말고 말을 걸어 본다. TLS 는 ALPN(openssl s_client -alpn h2)으로 무엇을 하는지도 알 수 있다''',
    8: EX + '''# alt-svc 줄의 h3=":포트" 와 ma=초 를 읽는다
curl -sI "$(cat /srv/lab/url.txt)"

echo "8552 147600" > /srv/lab/h3.txt

# 같은 호스트의 다른 포트로 HTTP/3 를 알릴 수 있다. 방화벽이 그 UDP 포트를 막으면 브라우저는 조용히 TCP 로 돌아가므로, HTTP/3 가 실제로 쓰이는지는 브라우저 개발자 도구의 Protocol(h3) 로 확인한다''',
})

if __name__ == '__main__':
    preview(b)
