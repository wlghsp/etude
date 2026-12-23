import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from comm_lab import L, LOGD, LABLOG, DOCS, put, setup, haproxy_cfg, wait_ports, LAB_HAPROXY_START
# 세트 1650: 서비스 간 통신 단원 180(HTTP/1.1 과 HTTP/2) 첫 세트, 분야 시범. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 2026-12-17 동료 피드백 "네트워크는 통신 방식을 더 다뤄야 한다" → Jiho "진행". 명세 docs/specs/spec_comm_nosql_sandbox.md.
# 샌드박스 linux-comm: setup 이 comm-lab-start tls 로 HAProxy(TLS, ALPN h2·http/1.1, 127.0.0.1:8443 / 평문 h2 8081) → aiohttp(8080) 를 띄운다.
#   HAProxy 기록(/var/log/commlab/tls.out)에 요청마다 클라이언트 포트와 "GET 경로 HTTP/2.0|HTTP/1.1" 이 남는다. 한 연결 = 같은 클라이언트 포트.
#   h2 요청은 기록에 절대 주소(https://localhost:8443/...)로, h1 은 경로(/...)로 남는다.
# 실제로 확인한 것(클라우드, 1 CPU): /slow?ms=500 6개를 한 연결로 h2load -m 6 은 0.51초, --h1 은 3.02초.
#   HAProxy tune.h2.max-concurrent-streams N 이면 nghttp -nv 의 recv SETTINGS 에 SETTINGS_MAX_CONCURRENT_STREAMS(0x03):N 이 보이고,
#   h2load -m 20 은 N 개만 성공하고 나머지는 실패(errored)한다. -m N 으로 맞추면 20개 모두 성공(N=4 에서 1.51초). -m 1 로 피하면 6초라 시간 조건(2.5초)이 막는다.
#   curl --http2 로 평문 8081 에 붙으면 Upgrade 를 시도하다 실패한다(코드 000, 종료 52). --http2-prior-knowledge 는 된다.
# 겹침: 새 분야라 기존 세트 없음. 네트워크 분야의 HTTP 세트는 상태 코드·머리글·curl 기초라 버전 비교는 다루지 않는다.

b = SetBuilder(1650, 'HTTP/1.1 과 HTTP/2 1: 한 연결에 요청 여러 개',
               'HTTP/1.1 은 한 연결에서 요청을 하나씩 주고받고, HTTP/2 는 한 연결에 여러 요청을 스트림으로 섞어 보냅니다. '
               'TLS 핸드셰이크에서 버전이 정해지는 ALPN 을 확인하고, 느린 요청 여러 개를 두 버전으로 직접 보내 걸린 시간을 비교하고, '
               '서버가 허용하는 동시 스트림 수와 TLS 없는 HTTP/2(h2c)를 다뤄 봅니다.',
               'linux-comm', '서비스 간 통신', 180, 10, '🔀', DOCS, 1650)
b.use_case = '서비스 사이 호출이 느릴 때 연결 하나에 요청이 줄 서 있는지(HTTP/1.1) 다중화되는지(HTTP/2) 확인하고, 로드밸런서·프록시의 HTTP/2 설정을 점검할 수 있어요.'

b.choice('느린 첫 요청 뒤에 선 요청',
         'HTTP/1.1 keep-alive 연결 **하나**로 `/a`(처리 2초), `/b`, `/c`(각각 0.1초)를 이 순서로 요청합니다(파이프라이닝 없음). `/c` 의 응답은 첫 요청을 보낸 뒤 언제쯤 오나요?',
         'HTTP/1.1 한 연결에서는 앞 요청의 응답이 끝나야 다음 요청을 보낼 수 있습니다.',
         ['약 2.2초 뒤, /a 와 /b 가 끝난 다음', '약 0.1초 뒤, 셋이 동시에 처리된다', '약 0.3초 뒤, 짧은 요청이 먼저 처리된다', '/a 가 끝나기 전에 연결이 끊겨 다시 보낸다'], 0,
         'HTTP/1.1 은 한 연결에서 요청과 응답을 하나씩 차례로 주고받습니다. 앞 요청이 느리면 뒤 요청이 그만큼 기다리는데, 이를 **HOL(head-of-line) 블로킹**이라 합니다. '
         '그래서 브라우저·클라이언트는 연결을 여러 개(보통 호스트당 6개) 열어 피해 왔습니다. HTTP/2 는 한 연결 안에서 요청을 스트림으로 나눠 동시에 보내 이 문제를 풉니다.')
b.choice('HTTPS 에서 HTTP/2 로 정해지는 때',
         'HTTPS 로 접속할 때 클라이언트와 서버가 "이 연결은 HTTP/2 로 말한다" 고 정하는 것은 언제인가요?',
         '첫 HTTP 요청을 보내기 전에 이미 정해져 있어야 첫 요청을 어떤 형식으로 보낼지 알 수 있습니다.',
         ['TLS 핸드셰이크 중 ALPN 확장으로 고른다', '첫 요청의 Upgrade: h2 머리글로 바꾼다', 'DNS 의 HTTPS 레코드로만 정한다', '서버가 첫 응답의 상태 줄로 알려 준다'], 0,
         'TLS 핸드셰이크에서 클라이언트가 ALPN 확장에 지원하는 프로토콜(h2, http/1.1)을 보내고 서버가 하나를 골라 답합니다. 그래서 첫 요청부터 고른 버전으로 보냅니다. '
         '`Upgrade` 머리글 방식(h2c)은 TLS 없는 연결용이었고 지금은 거의 쓰지 않습니다(RFC 9113 에서 폐기). DNS HTTPS 레코드는 지원 여부를 미리 알려 줄 수 있지만 실제 선택은 ALPN 입니다.')
b.choice('HTTP/2 에서 패킷 하나가 사라지면',
         'HTTP/2 연결 하나로 요청 10개가 동시에 오가는 중에 TCP 패킷 하나가 손실됐습니다. 어떤 일이 생기나요?',
         'HTTP/2 의 스트림은 모두 TCP 연결 하나 위에 있습니다. TCP 는 순서를 지켜 넘겨 줍니다.',
         ['재전송될 때까지 그 연결의 스트림 모두가 멈춘다', '손실된 패킷이 속한 스트림 하나만 멈춘다', '그 스트림만 새 연결로 옮겨 다시 보낸다', 'HTTP/2 가 손실을 감지해 HTTP/1.1 로 돌아간다'], 0,
         'TCP 는 바이트 순서를 지켜 넘기므로, 패킷 하나가 빠지면 재전송될 때까지 뒤 데이터 전체가 애플리케이션에 전달되지 않습니다. 그 위의 모든 스트림이 함께 멈추는 **TCP 수준 HOL 블로킹**입니다. '
         'HTTP/3 는 UDP 위의 QUIC 에서 스트림별로 순서를 관리해, 손실된 스트림만 기다리게 합니다.')
b.fill('HTTP/2 로 요청하고 협상된 버전만 찍기',
       '자체 서명 인증서를 쓰는 실습 서버에 HTTP/2 로 요청하고, 실제로 쓴 HTTP 버전만 찍는 curl 명령입니다. 빈칸을 채우세요.',
       '하나는 HTTP/2 를 쓰겠다는 옵션, 하나는 `-w` 로 찍을 변수 이름입니다.',
       "curl -sk {0} -o /dev/null -w '{1}\\n' https://localhost:8443/",
       ['--http2', '%{http_version}', '--h2', '%{http_code}', '-H "Upgrade: h2"', '%{version}'], [0, 1],
       '`--http2` 는 TLS 에서 ALPN 으로 h2 를 먼저 제안합니다. `-w \'%{http_version}\'` 은 실제로 쓴 버전(2, 1.1)을 찍습니다. '
       '`%{http_code}` 는 상태 코드이고, `Upgrade: h2` 머리글은 TLS 연결에서 쓰지 않습니다. 서버가 h2 를 고르지 않으면 `--http2` 를 줘도 1.1 이 찍힙니다.')

# ---- 실습 1: 세 포트 가운데 HTTP/2 를 받는 포트 찾기
HEAD = haproxy_cfg('').split('backend app')[0]
S1 = setup('tls', after=put('/run/commlab/lab-haproxy.cfg', HEAD) + r'''
n=$(( 1 + RANDOM % 4 )); : > /var/tmp/.lab_h2; i=0
for p in $(shuf -e 9441 9442 9443 9444 9445); do
  if [ $i -lt $n ]; then alpn="h2,http/1.1"; echo $p >> /var/tmp/.lab_h2; else alpn="http/1.1"; fi
  printf 'frontend f%s\n    bind 127.0.0.1:%s ssl crt /srv/lab/tls/server.pem alpn %s\n    default_backend app\n' $p $p "$alpn" >> /run/commlab/lab-haproxy.cfg
  i=$((i+1))
done
printf 'backend app\n    server app 127.0.0.1:8080\n' >> /run/commlab/lab-haproxy.cfg
sort -n -o /var/tmp/.lab_h2 /var/tmp/.lab_h2
''' + LAB_HAPROXY_START + wait_ports([9441, 9442, 9443, 9444, 9445]))
b.nt('HTTP/2 를 받는 포트 찾기',
     '이 터미널의 `127.0.0.1` 에 HTTPS 포트 `9441`~`9445` 다섯 개가 열려 있습니다(자체 서명 인증서). 모두 같은 서버로 이어지지만, 어떤 포트는 HTTP/2 를 받고 어떤 포트는 HTTP/1.1 만 받습니다.\n\n'
     '**HTTP/2 로 통신할 수 있는 포트**를 찾아 `/srv/lab/h2ports.txt` 에 한 줄에 하나씩 적으세요(작은 번호부터).\n\n'
     '자체 서명 인증서라 curl 에는 `-k` 가 필요합니다.',
     'HTTP/2 를 제안해도 서버가 고르지 않으면 1.1 로 통신합니다. 실제로 쓴 버전을 찍어 보세요.',
     "for p in 9441 9442 9443 9444 9445; do\n  v=$(curl -sk --http2 -o /dev/null -w '%{http_version}' https://localhost:$p/)\n  echo \"$p $v\"\n  [ \"$v\" = 2 ] && echo $p >> /srv/lab/h2ports.txt\ndone\ncat /srv/lab/h2ports.txt\n\n"
     '# --http2 는 ALPN 으로 h2 를 제안할 뿐이다. 서버가 http/1.1 만 내놓으면 1.1 로 통신한다(nghttp 나 openssl s_client -alpn h2 로도 확인할 수 있다)',
     S1,
     [chk('h2ports.txt 가 있다', f'[ -s {L}/h2ports.txt ]'),
      chk('HTTP/2 를 받는 포트만 정확히 적었다', f'[ "$(grep -oE "[0-9]+" {L}/h2ports.txt | sort -n)" = "$(cat /var/tmp/.lab_h2)" ]')])

# ---- 실습 2: 느린 요청 6개를 한 연결로, 두 버전으로 보내 시간 비교
S2 = setup('tls')
H1 = f'grep -E \'"GET [^ ]*/slow\\?ms=400 HTTP/1\\.1"\' {LOGD}/tls.out | awk \'{{print $1}}\' | sort | uniq -c | awk \'$1 >= 6\' | grep -q .'
H2 = f'grep -E \'"GET [^ ]*/slow\\?ms=400 HTTP/2\\.0"\' {LOGD}/tls.out | awk \'{{print $1}}\' | sort | uniq -c | awk \'$1 >= 6\' | grep -q .'
b.nt('느린 요청 6개: HTTP/1.1 과 HTTP/2 의 걸린 시간',
     '`https://localhost:8443/slow?ms=400` 은 0.4초 뒤에 답하는 주소입니다(HTTP/1.1·HTTP/2 둘 다 받음).\n\n'
     '부하 도구 `h2load` 로 이 주소에 **연결 하나**(`-c 1`)로 요청 **6개**(`-n 6`)를 보내되,\n'
     '1. HTTP/1.1 로: `--h1` 을 붙이고 한 번에 하나씩(`-m 1`)\n'
     '2. HTTP/2 로: 한 연결에 동시에 6개까지(`-m 6`)\n\n'
     '각각 실행하고, 출력의 `finished in` 에 나온 걸린 시간을 **초 단위 숫자**로 `/srv/lab/timing.txt` 에 두 줄로 적으세요. 예:\n\n```\nh1 2.41\nh2 0.43\n```\n\n'
     '(`507.34ms` 처럼 나오면 `0.51` 로 적습니다.)',
     '`-m` 은 한 연결에서 동시에 보낼 요청 수입니다. HTTP/1.1 은 한 연결에서 하나씩만 주고받습니다.',
     'h2load --h1 -n 6 -c 1 -m 1 https://localhost:8443/slow?ms=400 | grep "finished in"   # 약 2.4초\n'
     'h2load -n 6 -c 1 -m 6 https://localhost:8443/slow?ms=400 | grep "finished in"        # 약 0.4초\n'
     'printf "h1 2.41\\nh2 0.43\\n" > /srv/lab/timing.txt   # 실제로 나온 값으로\n\n'
     '# HTTP/1.1 은 한 연결에서 요청이 줄을 서서 0.4초 × 6. HTTP/2 는 6개가 스트림으로 동시에 오가 한 번의 0.4초 남짓',
     S2,
     [chk('HTTP/1.1 로 한 연결에서 6번 이상 요청했다', H1),
      chk('HTTP/2 로 한 연결에서 6번 이상 요청했다', H2),
      chk('timing.txt 의 값이 실제와 맞다(h1 은 2초 이상, h2 는 1.2초 미만)',
          f"awk '$2 !~ /^[0-9]+(\\.[0-9]+)?$/ {{bad = 1}} $1 == \"h1\" {{a = $2 + 0}} $1 == \"h2\" {{b = $2 + 0}} END {{exit !(!bad && a >= 2.0 && b > 0 && b < 1.2)}}' {L}/timing.txt")])

# ---- 실습 3: 서버의 동시 스트림 한도를 읽고 맞춰 보내기
S3 = setup('tls', after=r'''N=$(( 4 + RANDOM % 12 )); echo $N > /var/tmp/.lab_n
''' + put('/run/commlab/lab-haproxy.cfg.in', haproxy_cfg('frontend f\n    bind 127.0.0.1:9450 ssl crt /srv/lab/tls/server.pem alpn h2,http/1.1\n    default_backend app\n',
                                                           '    tune.h2.max-concurrent-streams __N__\n')) + r'''
sed "s/__N__/$N/" /run/commlab/lab-haproxy.cfg.in > /run/commlab/lab-haproxy.cfg; rm -f /run/commlab/lab-haproxy.cfg.in
''' + LAB_HAPROXY_START + wait_ports([9450]))
M = f'grep -E \'"GET [^ ]*/slow\\?ms=300 HTTP/2\\.0" *$\' {LABLOG} | grep " 200 " | awk \'{{print $1}}\' | sort | uniq -c | awk \'$1 >= 20\' | grep -q .'
b.nt('서버가 허용하는 동시 스트림 수에 맞추기',
     '`https://localhost:9450` 은 HTTP/2 를 받는 서버입니다. 누군가 `h2load -n 20 -c 1 -m 20 https://localhost:9450/slow?ms=300` 으로 시험했더니 20개 가운데 일부만 성공했습니다. '
     '서버는 연결을 맺을 때 SETTINGS 프레임으로 "한 연결에서 동시에 열 수 있는 스트림 수" 를 알려 줍니다.\n\n'
     '1. 이 서버가 알려 주는 **동시 스트림 한도**를 찾아 `/srv/lab/streams.txt` 에 숫자만 적으세요.\n'
     '2. 연결 하나(`-c 1`)로 `/slow?ms=300` 요청 20개(`-n 20`)를 **모두 성공**하게 다시 보내고, h2load 출력 전체를 `/srv/lab/h2load.txt` 에 저장하세요.\n\n'
     '`nghttp -nv https://localhost:9450/` 은 주고받은 HTTP/2 프레임을 모두 보여 줍니다(`send` 는 내가 보낸 것, `recv` 는 받은 것).',
     '서버가 보낸(recv) SETTINGS 프레임에서 SETTINGS_MAX_CONCURRENT_STREAMS 를 찾으세요. h2load 의 `-m` 을 그 값 이하로 두면 됩니다.',
     'nghttp -nv https://localhost:9450/ 2>&1 | grep -A3 "recv SETTINGS"\n'
     '# [SETTINGS_MAX_CONCURRENT_STREAMS(0x03):5] 처럼 나온다\n'
     'N=$(nghttp -nv https://localhost:9450/ 2>&1 | grep -A4 "recv SETTINGS" | grep -oE "MAX_CONCURRENT_STREAMS\\(0x03\\):[0-9]+" | head -1 | cut -d: -f2)\n'
     'echo $N > /srv/lab/streams.txt\n'
     'h2load -n 20 -c 1 -m $N https://localhost:9450/slow?ms=300 > /srv/lab/h2load.txt\n'
     'grep requests: /srv/lab/h2load.txt   # 20 succeeded\n\n'
     '# 한도를 넘겨 연 스트림은 서버가 거부한다. 걸린 시간은 대략 (20 ÷ N 을 올림) × 0.3초',
     S3,
     [chk('streams.txt 가 서버의 한도와 같다', f'[ -s /var/tmp/.lab_n ] && [ "$(tr -d "[:space:]" < {L}/streams.txt)" = "$(cat /var/tmp/.lab_n)" ]'),
      chk('h2load.txt 에 20개 모두 성공이 있다', f'grep -qE "requests: 20 total, 20 started, 20 done, 20 succeeded, 0 failed" {L}/h2load.txt'),
      chk('한도만큼 동시에 보내 2.5초 안에 끝났다', f"grep -oE 'finished in [0-9.]+m?s' {L}/h2load.txt | awk '{{v = $3; ms = (v ~ /ms$/); sub(/m?s$/, \"\", v); t = ms ? v / 1000 : v + 0}} END {{exit !(NR == 1 && t > 0 && t < 2.5)}}'"),
      chk('서버 기록에 한 연결로 성공한 /slow?ms=300 HTTP/2 요청이 20개 이상 있다', M)])

# ---- 실습 4: TLS 없는 HTTP/2(h2c)
S4 = setup('tls')
b.nt('TLS 없는 HTTP/2 포트에 붙기',
     '`http://localhost:8081` 은 **TLS 없이 HTTP/2 만** 받는 포트입니다(gRPC 처럼 내부망에서 평문 HTTP/2 를 쓰는 경우가 있다). '
     '이 포트로 `/stats` 를 받아 응답 본문(JSON)을 `/srv/lab/stats.json` 에 저장하세요.\n\n'
     '먼저 `curl -v --http2 http://localhost:8081/stats` 를 해 보고 왜 안 되는지 보세요.',
     'TLS 가 없으면 ALPN 으로 고를 수 없습니다. `--http2` 는 평문에서 HTTP/1.1 요청에 Upgrade 머리글을 붙여 바꾸자고 청합니다. 처음부터 HTTP/2 로 말하는 옵션이 curl 에 있습니다.',
     'curl -v --http2 http://localhost:8081/stats      # HTTP/1.1 요청 + Upgrade: h2c → 이 포트는 HTTP/2 만 알아 연결이 끊긴다\n'
     'curl -s --http2-prior-knowledge http://localhost:8081/stats > /srv/lab/stats.json\n'
     'jq . /srv/lab/stats.json\n\n'
     '# 평문 HTTP/2 는 "상대가 HTTP/2 를 안다" 고 미리 알고 첫 바이트부터 HTTP/2 로 말한다(prior knowledge). gRPC 의 평문 연결이 이렇다',
     S4,
     [chk('stats.json 이 JSON 객체다', f'jq -e "type == \\"object\\"" {L}/stats.json >/dev/null'),
      chk('8081 로 /stats 를 HTTP/2 로 받았다', f'grep -qE \'"GET http://(localhost|127\\.0\\.0\\.1):8081/stats HTTP/2\\.0"\' {LOGD}/tls.out')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: EX + '''# 포트마다 무엇으로 통신했는지 본다. 2 가 나온 포트가 HTTP/2 를 받는 포트다
for p in 9441 9442 9443 9444 9445; do
  curl -sk --http2 -o /dev/null -w "$p %{http_version}\\n" https://localhost:$p/
done

cat > /srv/lab/h2ports.txt <<'EOF'
9441
9443
9444
9445
EOF

# --http2 는 ALPN 으로 h2 를 제안할 뿐이다. 서버가 http/1.1 만 내놓으면 1.1 로 통신한다(nghttp 나 openssl s_client -alpn h2 로도 확인할 수 있다)''',
    7: EX + '''# 서버가 보낸 SETTINGS 에서 SETTINGS_MAX_CONCURRENT_STREAMS 를 찾는다
nghttp -nv https://localhost:9450/ | grep MAX_CONCURRENT
echo 12 > /srv/lab/streams.txt

# 동시에 여는 수(-m)를 한도에 맞춘다
h2load -n 20 -c 1 -m 12 "https://localhost:9450/slow?ms=300" > /srv/lab/h2load.txt
grep requests: /srv/lab/h2load.txt   # 20 succeeded

# 한도를 넘겨 연 스트림은 서버가 거부한다. 걸린 시간은 대략 (20 ÷ N 을 올림) × 0.3초''',
})

if __name__ == '__main__':
    preview(b)
