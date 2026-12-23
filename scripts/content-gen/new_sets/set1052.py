import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1052: 미들웨어 단원 18(관측) 실습 — Prometheus 문제 해결 상황집 104 바로 뒤에 둔다.
# 근거: 2026-12-05 실습 비율 보강. 미들웨어 분야 실습 문항 비율 25.9%(공개 기준 29%), 단원 18 은 21%이고 실습은 모두 샘플 텍스트를 읽는 방식이다.
# 샌드박스 linux: 이미지의 진짜 HAProxy 2.4 는 Prometheus 내보내기(prometheus-exporter 서비스)를 내장하고 있다. 진짜 /metrics 를 열고,
#   진짜 트래픽이 쌓는 카운터로 5xx 서버·오류 비율·초당 요청 수(rate 를 손으로)·느린 서버를 찾는다. Prometheus 서버는 이미지에 없다.
#   백엔드는 setup 이 띄우는 작은 perl 서버(포트마다 응답 코드·지연을 정함)다.
# 비교한 세트: 90(메트릭 텍스트 합산·카디널리티), 103·104(알림 규칙·scrape 설정 파일), 98(HAProxy stats 로 DOWN 서버), 84(HAProxy 로그).
#   겹치지 않게 "살아 있는 엔드포인트에서 카운터·평균을 읽고 계산" 만 다룬다.
# 값(나쁜 서버, 느린 서버, 요청 속도)은 실행마다 무작위다. 정답은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다).

C = '/etc/haproxy/lab.cfg'
M = "curl -s 127.0.0.1:8405/metrics"

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

SRV = r'''use strict; use IO::Socket::INET; $SIG{CHLD} = 'IGNORE'; $SIG{PIPE} = 'IGNORE';
# 사용법: srv.pl 포트 응답코드 지연초
my ($port, $code, $delay) = @ARGV;
my $s = IO::Socket::INET->new(Listen => 64, LocalPort => $port, ReuseAddr => 1, Proto => 'tcp') or die "bind $port: $!\n";
while (my $c = $s->accept) {
  my $pid = fork; if ($pid) { close $c; next }
  while (my $l = <$c>) { last if $l =~ /^\r?\n$/ }
  select(undef, undef, undef, $delay) if $delay > 0;
  my $b = $code == 200 ? "ok\n" : "error\n";
  print $c "HTTP/1.1 $code X\r\nContent-Type: text/plain\r\nContent-Length: " . length($b) . "\r\nConnection: close\r\n\r\n$b";
  close $c; exit 0;
}
'''

COMMON = r'''set -e
cd /
pkill -f '^perl /srv/lab/srv.pl' 2>/dev/null || true; pkill -f '^bash /srv/lab/.gen' 2>/dev/null || true
[ -f /run/haproxy-lab.pid ] && kill $(cat /run/haproxy-lab.pid) 2>/dev/null || true; pkill -x haproxy 2>/dev/null || true
rm -rf /srv/lab /tmp/*.txt /var/tmp/.lab_*; mkdir -p /srv/lab /etc/haproxy
SRVB64
# srv 포트 코드 지연: 백엔드 서버 하나를 띄운다
srv() { nohup setsid perl /srv/lab/srv.pl "$1" "$2" "$3" >/dev/null 2>&1 & }
up() { for p in "$@"; do for i in $(seq 1 40); do (echo > /dev/tcp/127.0.0.1/$p) 2>/dev/null && break; sleep 0.1; done; done; }
cfg() { # cfg 메트릭여부 -> 설정 파일을 쓴다. app 은 s1 s2 s3, api 는 a1 a2
cat > /etc/haproxy/lab.cfg <<EOF
global
  daemon
  pidfile /run/haproxy-lab.pid
defaults
  mode http
  timeout connect 2s
  timeout client 10s
  timeout server 10s
frontend web
  bind :8080
  use_backend api if { path_beg /api }
  default_backend app
EOF
[ "$1" = 1 ] && printf 'frontend metrics\n  bind 127.0.0.1:8405\n  http-request use-service prometheus-exporter if { path /metrics }\n' >> /etc/haproxy/lab.cfg
cat >> /etc/haproxy/lab.cfg <<EOF
backend app
  balance roundrobin
  server s1 127.0.0.1:9001
  server s2 127.0.0.1:9002
  server s3 127.0.0.1:9003
backend api
  balance roundrobin
  server a1 127.0.0.1:9011 weight ${W1:-1}
  server a2 127.0.0.1:9012 weight ${W2:-1}
EOF
haproxy -f /etc/haproxy/lab.cfg; up 8080
}
hit() { for i in $(seq 1 "$2"); do curl -s -o /dev/null "http://127.0.0.1:8080$1" || true; done; }
'''.replace('SRVB64', put('/srv/lab/srv.pl', SRV))

def setup(body):
    script = COMMON + body
    return put('/var/tmp/.s.sh', script) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'

# 1: 메트릭 없이 시작
S1 = setup(r'''srv 9001 200 0; srv 9002 200 0; srv 9003 200 0; srv 9011 200 0; srv 9012 200 0; up 9001 9002 9003 9011 9012
cfg 0; hit / 3
''')
# 2: 네 서버 중 하나가 500 을 낸다
S2 = setup(r'''bad=$(printf 's1 9001 app\ns2 9002 app\ns3 9003 app\na1 9011 api\na2 9012 api\n' | shuf | head -1)
set -- $bad; for p in 9001 9002 9003 9011 9012; do if [ $p = $2 ]; then srv $p 500 0; else srv $p 200 0; fi; done; up 9001 9002 9003 9011 9012
cfg 1; hit / $(( 30 + RANDOM % 20 )); hit /api/orders $(( 20 + RANDOM % 20 ))
echo "$3/$1" > /var/tmp/.lab_answer
''')
# 3: api 의 a2 만 500. 가중치가 달라 비율이 50% 가 아니다
S3 = setup(r'''srv 9001 200 0; srv 9002 200 0; srv 9003 200 0; srv 9011 200 0; srv 9012 500 0; up 9001 9002 9003 9011 9012
W1=$(( 2 + RANDOM % 5 )); W2=1; cfg 1; hit /api/orders $(( 40 + RANDOM % 30 )); hit / 10
t=$(curl -s 127.0.0.1:8405/metrics | awk '/^haproxy_backend_http_requests_total\{proxy="api"\}/ {print $2}')
e=$(curl -s 127.0.0.1:8405/metrics | awk '/^haproxy_backend_http_responses_total\{proxy="api",code="5xx"\}/ {print $2}')
echo $(( 100 * e / t )) > /var/tmp/.lab_answer
''')
# 4: 배경에서 일정한 속도로 app 에 요청을 보낸다
S4 = setup(r'''srv 9001 200 0; srv 9002 200 0; srv 9003 200 0; srv 9011 200 0; srv 9012 200 0; up 9001 9002 9003 9011 9012
cfg 1; hit / $(( 50 + RANDOM % 200 ))
gap=$(printf '0.1\n0.15\n0.2\n0.3\n0.5\n' | shuf | head -1)
printf 'while :; do curl -s -o /dev/null http://127.0.0.1:8080/; sleep %s; done\n' "$gap" > /srv/lab/.gen
nohup setsid bash /srv/lab/.gen >/dev/null 2>&1 &
''')
# 5: app 의 세 서버 중 하나가 느리다
S5 = setup(r'''slow=$(printf 's1 9001\ns2 9002\ns3 9003\n' | shuf | head -1); set -- $slow
for p in 9001 9002 9003; do if [ $p = $2 ]; then srv $p 200 0.4; else srv $p 200 0.0$(( RANDOM % 3 )); fi; done
srv 9011 200 0; srv 9012 200 0; up 9001 9002 9003 9011 9012
cfg 1; hit / 30
echo $1 > /var/tmp/.lab_answer
''')

b = SetBuilder(1052, 'HAProxy 의 Prometheus 메트릭 직접 읽기: /metrics 열기, 5xx 내는 서버, 오류 비율, 초당 요청 수, 느린 서버',
               'Prometheus 가 긁어 가는 /metrics 를 진짜 HAProxy 에서 열고, 쌓이는 카운터로 장애를 찾아봅니다. 메트릭 엔드포인트를 안쪽에만 열고, '
               '5xx 를 내는 서버, 백엔드의 오류 비율, 두 번 긁어서 구하는 초당 요청 수(rate 를 손으로), 응답이 느린 서버를 메트릭만 보고 가려냅니다. '
               'PromQL 의 rate()·sum by 가 속에서 무엇을 계산하는지 손으로 해 보는 실습입니다.',
               'linux', '관측', 145, 0, '📈',
               [{"title": "HAProxy Prometheus exporter", "url": "https://github.com/haproxy/haproxy/blob/master/addons/promex/README"},
                {"title": "Prometheus 메트릭 종류(카운터·게이지)", "url": "https://prometheus.io/docs/concepts/metric_types/"},
                {"title": "PromQL rate()", "url": "https://prometheus.io/docs/prometheus/latest/querying/functions/#rate"},
                {"title": "Prometheus 텍스트 형식", "url": "https://prometheus.io/docs/instrumenting/exposition_formats/"}], 1052)
b.use_case = '로드밸런서 뒤에서 오류나 지연이 생겼을 때, 메트릭 엔드포인트를 열고 카운터로 어느 서버가 문제인지와 얼마나 심한지를 바로 계산할 수 있어요.'

RELOAD = f"haproxy -c -f {C} && haproxy -f {C} -sf $(cat /run/haproxy-lab.pid)"

# 1
b.nt('메트릭 엔드포인트를 안쪽에만 열기',
     f'HAProxy 는 `{C}` 설정으로 떠 있고(웹은 8080), 아직 메트릭을 내보내지 않습니다. 이 HAProxy 에는 Prometheus 내보내기 기능이 들어 있습니다.\n\n'
     '설정에 메트릭 전용 frontend 를 더해 **`127.0.0.1:8405` 의 `/metrics`** 에서 HAProxy 메트릭이 나오게 하세요. 메트릭은 운영 정보라 **바깥 주소로는 열지 않습니다**. '
     '고친 뒤 HAProxy 를 다시 읽혀 8080 웹도 계속 응답해야 합니다.\n\n'
     f'다시 읽기: `{RELOAD}`',
     'frontend 에 `bind 주소:포트` 를 주고, `http-request use-service prometheus-exporter if { path /metrics }` 로 그 경로를 내보내기 서비스가 받게 합니다. '
     '주소 없이 `:8405` 로 쓰면 모든 주소에서 열립니다.',
     f"cat >> {C} <<'EOF'\nfrontend metrics\n  bind 127.0.0.1:8405\n  http-request use-service prometheus-exporter if {{ path /metrics }}\nEOF\n"
     f"{RELOAD}\n{M} | grep -c '^haproxy_'\nss -ltn | grep 8405\n\n"
     "# Prometheus 는 이 주소를 scrape 대상으로 적어 긁어 간다. 바깥에서 긁어야 하면 방화벽이나 acl 로 수집 서버만 허락한다",
     S1,
     [chk('127.0.0.1:8405/metrics 에서 HAProxy 메트릭이 나온다', f'{M} | grep -q "^haproxy_backend_http_requests_total{{proxy=\\"app\\"}}"'),
      chk('8405 는 127.0.0.1 에서만 열려 있다', '[ "$(ss -ltnH | awk \'{print $4}\' | grep ":8405$" | sort -u)" = "127.0.0.1:8405" ]'),
      chk('8080 웹은 계속 응답한다', '[ "$(curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:8080/)" = 200 ]')])

# 2
b.nt('5xx 를 내는 서버 찾기',
     f'사용자들이 가끔 오류 페이지를 본다고 합니다. HAProxy 메트릭(`{M}`)만 보고 **5xx 응답을 낸 서버**를 찾아 `백엔드/서버` 모양(예: `app/s1`)으로 `/tmp/bad.txt` 에 쓰세요.\n\n'
     '백엔드는 `app`(s1~s3)과 `api`(a1·a2) 두 개입니다.',
     '서버별 응답 수 메트릭은 `haproxy_server_http_responses_total` 이고, 레이블 `proxy`(백엔드), `server`, `code`(2xx·5xx 등)로 나뉩니다. 5xx 이면서 값이 0 보다 큰 줄을 찾으세요.',
     f"{M} | grep '^haproxy_server_http_responses_total' | grep 'code=\"5xx\"'\n"
     f"{M} | grep '^haproxy_server_http_responses_total' | grep 'code=\"5xx\"' | awk '$2 > 0' \\\n"
     "  | sed -E 's/.*proxy=\"([^\"]+)\",server=\"([^\"]+)\".*/\\1\\/\\2/' > /tmp/bad.txt\ncat /tmp/bad.txt\n\n"
     "# PromQL 이면 sum by (proxy, server) (rate(haproxy_server_http_responses_total{code=\"5xx\"}[5m])) > 0 이다",
     S2,
     [chk('/tmp/bad.txt 를 썼다', '[ -s /tmp/bad.txt ]'),
      chk('5xx 를 낸 서버다', '[ "$(tr -d "[:space:]" < /tmp/bad.txt)" = "$(cat /var/tmp/.lab_answer)" ]')])

# 3
b.nt('백엔드의 오류 비율 계산하기',
     f'`api` 백엔드의 서버 하나가 5xx 를 내고 있습니다(서버 가중치가 달라 반반이 아닙니다). 메트릭(`{M}`)으로 **`api` 백엔드가 받은 요청 가운데 5xx 응답의 비율**을 '
     '퍼센트로 구해, 소수점 아래는 버린 정수만 `/tmp/ratio.txt` 에 쓰세요(예: 23.8% 면 `23`).\n\n'
     '계산하기 전에 `api` 로 요청을 더 보내지는 마세요(값이 바뀝니다).',
     '백엔드 단위 메트릭은 `haproxy_backend_` 로 시작합니다. 받은 요청 수는 `haproxy_backend_http_requests_total`, 응답 코드별 수는 `haproxy_backend_http_responses_total` 입니다.',
     f"t=$({M} | awk '/^haproxy_backend_http_requests_total\\{{proxy=\"api\"\\}}/ {{print $2}}')\n"
     f"e=$({M} | awk '/^haproxy_backend_http_responses_total\\{{proxy=\"api\",code=\"5xx\"\\}}/ {{print $2}}')\n"
     "echo \"$e / $t\"\necho $(( 100 * e / t )) > /tmp/ratio.txt\ncat /tmp/ratio.txt\n\n"
     "# 누적 카운터의 비율은 '띄운 뒤 전체' 의 비율이다. 지금 상태를 보려면 PromQL 처럼 일정 구간의 증가량끼리 나눈다:\n"
     "# sum(rate(haproxy_backend_http_responses_total{proxy=\"api\",code=\"5xx\"}[5m])) / sum(rate(haproxy_backend_http_requests_total{proxy=\"api\"}[5m]))",
     S3,
     [chk('/tmp/ratio.txt 에 정수를 썼다', 'grep -qxE "[0-9]+" /tmp/ratio.txt'),
      chk('api 백엔드의 5xx 비율이다', f'x=$(cat /tmp/ratio.txt); t=$({M} | awk \'/^haproxy_backend_http_requests_total\\{{proxy="api"\\}}/ {{print $2}}\'); e=$({M} | awk \'/^haproxy_backend_http_responses_total\\{{proxy="api",code="5xx"\\}}/ {{print $2}}\'); [ "$x" = "$(cat /var/tmp/.lab_answer)" ] || [ "$x" = "$(( 100 * e / t ))" ]')])

# 4
RATE_CHK = (f'a=$({M} | awk \'/^haproxy_backend_http_requests_total\\{{proxy="app"\\}}/ {{print $2}}\'); sleep 5; '
            f'b=$({M} | awk \'/^haproxy_backend_http_requests_total\\{{proxy="app"\\}}/ {{print $2}}\'); '
            'awk -v x="$(cat /tmp/rate.txt)" -v r="$(( b - a ))" \'BEGIN {r = r / 5; exit !(r > 0 && x >= r * 0.7 && x <= r * 1.3)}\'')
b.nt('두 번 긁어서 초당 요청 수 구하기',
     f'`app` 백엔드에 지금도 요청이 일정한 속도로 들어오고 있습니다. 메트릭(`{M}`)으로 **`app` 백엔드가 받는 초당 요청 수**를 구해 숫자만 `/tmp/rate.txt` 에 쓰세요(소수 가능, 예: `4.5`).\n\n'
     '카운터 값 하나는 HAProxy 가 뜬 뒤 쌓인 합계라서 그대로는 속도가 아닙니다. 시간 간격을 두고 두 번 읽으세요(10초 이상 권장). 채점은 그 순간의 속도와 30% 안쪽으로 맞는지 봅니다.',
     '`haproxy_backend_http_requests_total{proxy="app"}` 을 읽고, `sleep` 으로 기다린 뒤 다시 읽어 (뒤 값 - 앞 값) / 기다린 초 를 계산합니다. 셸의 `$(( ))` 는 정수만 되니 소수는 `awk` 로 나누세요.',
     f"q() {{ {M} | awk '/^haproxy_backend_http_requests_total\\{{proxy=\"app\"\\}}/ {{print $2}}'; }}\n"
     "a=$(q); sleep 10; b=$(q)\necho \"$a -> $b\"\nawk -v a=$a -v b=$b 'BEGIN {printf \"%.1f\\n\", (b - a) / 10}' > /tmp/rate.txt\ncat /tmp/rate.txt\n\n"
     "# PromQL 의 rate(x[1m]) 가 하는 일이 이것이다(구간 안의 증가량 / 초, 재시작으로 카운터가 0 이 되면 보정). 그래서 _total 카운터에는 거의 늘 rate() 를 씌운다",
     S4,
     [chk('/tmp/rate.txt 에 숫자를 썼다', 'grep -qxE "[0-9]+(\\.[0-9]+)?" /tmp/rate.txt'),
      chk('지금 들어오는 초당 요청 수와 30% 안쪽으로 맞다', RATE_CHK)])

# 5
b.nt('응답이 느린 서버 찾기',
     f'`app` 백엔드가 가끔 느리다는 이야기가 있습니다. 메트릭(`{M}`)으로 `app` 의 세 서버 가운데 **평균 응답 시간이 가장 긴 서버**의 이름만(예: `s2`) `/tmp/slow.txt` 에 쓰세요.',
     'HAProxy 는 서버마다 최근 요청들의 평균 시간을 게이지로 내보냅니다. 이름에 `response_time_average_seconds` 가 들어간 서버 메트릭을 보세요.',
     f"{M} | grep '^haproxy_server_response_time_average_seconds' | grep 'proxy=\"app\"'\n"
     f"{M} | grep '^haproxy_server_response_time_average_seconds' | grep 'proxy=\"app\"' | sort -k2 -g | tail -1 \\\n"
     "  | sed -E 's/.*server=\"([^\"]+)\".*/\\1/' > /tmp/slow.txt\ncat /tmp/slow.txt\n\n"
     "# 이 평균은 최근 요청들에 걸친 값이라 막 뜬 직후에는 실제보다 작게 나온다. 크기보다 서버끼리의 차이를 본다.\n"
     "# 평균은 일부 느린 요청을 가린다. 지연 목표는 보통 히스토그램의 p95·p99 로 본다",
     S5,
     [chk('/tmp/slow.txt 를 썼다', '[ -s /tmp/slow.txt ]'),
      chk('가장 느린 서버다', '[ "$(tr -d "[:space:]" < /tmp/slow.txt)" = "$(cat /var/tmp/.lab_answer)" ]')])

b.choice('_total 메트릭을 그대로 그래프로 그리면',
         '대시보드에 `haproxy_backend_http_responses_total{code="5xx"}` 를 아무 함수 없이 그렸더니, 장애가 끝난 뒤에도 선이 내려오지 않고 계속 올라가기만 합니다. 왜 그런가요?',
         '이 메트릭이 카운터인지 게이지인지 생각해 보세요.',
         ['카운터라서 뜬 뒤의 누적 합계이기 때문이다. rate() 나 increase() 로 구간의 증가량을 봐야 한다', '수집 주기가 너무 길어서다', 'HAProxy 가 오류를 다시 세고 있기 때문이다', '게이지라서 마지막 값을 유지하기 때문이다'], 0,
         '`_total` 로 끝나는 카운터는 줄지 않고(재시작 때만 0) 누적됩니다. 지금 얼마나 오류가 나는지는 `rate(...[5m])`(초당) 나 `increase(...[1h])`(구간 합)처럼 증가량으로 봅니다. 응답 시간 평균·현재 연결 수 같은 게이지는 값 그대로 봅니다.')

b.fill('서버별 초당 5xx 수',
       '서버마다 최근 5분 동안 초당 5xx 응답 수를 보려 합니다. 빈칸을 고르세요.',
       '카운터를 초당 속도로 바꾸는 함수와, 레이블별로 묶는 방법입니다.',
       'sum {0} (proxy, server) ({1}(haproxy_server_http_responses_total{code="5xx"}[5m]))',
       ['by', 'rate', 'without', 'delta', 'avg_over_time'], [0, 1],
       '`rate()` 는 카운터의 구간 증가량을 초당으로 바꾸고, `sum by (proxy, server)` 는 그 두 레이블만 남기고 합칩니다. `without` 은 적은 레이블을 빼고 묶는 반대 뜻이고, `delta` 는 게이지용, `avg_over_time` 은 게이지의 구간 평균입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# 파일 맨 끝에 메트릭 전용 frontend 를 더한다. 127.0.0.1 에만 묶어 바깥에서는 못 들어온다
```edit /etc/haproxy/lab.cfg
   server a1 127.0.0.1:9011 weight 1
   server a2 127.0.0.1:9012 weight 1
+
+frontend metrics
+  bind 127.0.0.1:8405
+  http-request use-service prometheus-exporter if { path /metrics }
```

haproxy -c -f /etc/haproxy/lab.cfg && haproxy -f /etc/haproxy/lab.cfg -sf $(cat /run/haproxy-lab.pid)
curl -s 127.0.0.1:8405/metrics | head
ss -ltn | grep 8405

# Prometheus 는 이 주소를 scrape 대상으로 적어 긁어 간다. 바깥에서 긁어야 하면 방화벽이나 acl 로 수집 서버만 허락한다''',
    2: EX + '''# 서버마다 응답 코드 묶음별로 센 값이 있다. 5xx 가 0 이 아닌 줄을 찾는다
curl -s 127.0.0.1:8405/metrics | grep server_http_responses | grep 5xx
echo app/s2 > /tmp/bad.txt

# PromQL 이면 sum by (proxy, server) (rate(haproxy_server_http_responses_total{code="5xx"}[5m])) > 0 이다''',
    3: EX + '''curl -s 127.0.0.1:8405/metrics | grep '^haproxy_backend_http_re' | grep api

# 5xx 응답 10, 전체 요청 41. 셸의 나눗셈은 소수점 아래를 버린다
echo $((100 * 10 / 41)) > /tmp/ratio.txt
cat /tmp/ratio.txt

# 누적 카운터의 비율은 '띄운 뒤 전체' 의 비율이다. 지금 상태를 보려면 PromQL 처럼 일정 구간의 증가량끼리 나눈다:
# sum(rate(haproxy_backend_http_responses_total{proxy="api",code="5xx"}[5m])) / sum(rate(haproxy_backend_http_requests_total{proxy="api"}[5m]))''',
    4: EX + '''# 10초 사이를 두고 두 번 읽는다
curl -s 127.0.0.1:8405/metrics | grep 'backend_http_requests_total{proxy="app"'      # 107
sleep 10
curl -s 127.0.0.1:8405/metrics | grep 'backend_http_requests_total{proxy="app"'      # 164

# (164 - 107) / 10
echo 5.7 > /tmp/rate.txt

# PromQL 의 rate(x[1m]) 가 하는 일이 이것이다(구간 안의 증가량 / 초, 재시작으로 카운터가 0 이 되면 보정). 그래서 _total 카운터에는 거의 늘 rate() 를 씌운다''',
    5: EX + '''# 평균 응답 시간(초)이 서버마다 나온다. app 의 세 줄 가운데 가장 큰 값을 고른다
curl -s 127.0.0.1:8405/metrics | grep server_response_time_average | grep app
echo s3 > /tmp/slow.txt

# 이 평균은 최근 요청들에 걸친 값이라 막 뜬 직후에는 실제보다 작게 나온다. 크기보다 서버끼리의 차이를 본다.
# 평균은 일부 느린 요청을 가린다. 지연 목표는 보통 히스토그램의 p95·p99 로 본다''',
})

if __name__ == '__main__':
    preview(b)
