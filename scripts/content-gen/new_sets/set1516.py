import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1516: 관측 단원 144(관측 기초) 첫 실습 — 57(개념) 바로 뒤에 둔다.
# 근거: 2026-12-23 학습자 눈 점검. 57 다음 첫 실습이 1215:1(히스토그램 분위수 보간)이고, counter·gauge 의 뜻은 단원 145 의 90:5 와 1498:7 에서야 나왔다.
#   PromQL 의 rate·sum by 도 소개 없이 1452·1463 의 설명에 나왔다.
# 샌드박스 linux: Prometheus 는 없다. python3 로 만든 작은 서비스가 /metrics 를 내주고, curl·grep·awk 로 읽는다.
# 비교한 세트: 1452(TYPE 별 family 세기·_sum/_count 평균·exporter 만들기), 1052(HAProxy 메트릭으로 초당 요청 수·느린 서버), 1215(분위수 보간·재시작한 카운터).
#   여기서는 값 하나 찾기, 두 번 읽어 초당 수·오류 비율, 누적 버킷 빼기까지만 한다.


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


GEN = r'''import json, os, random, sys
r = random.SystemRandom(); mode = sys.argv[1]; ans = {}
def req(rows): return ['# HELP http_requests_total 처리한 요청 수(누적)', '# TYPE http_requests_total counter'] + ['http_requests_total{method="%s",path="%s",code="%s"} %d' % (m, p, c, v) for (m, p, c), v in rows.items()]
KEYS = [('GET', '/', '200'), ('GET', '/cart', '200'), ('GET', '/cart', '500'), ('POST', '/cart', '200'), ('POST', '/cart', '500'), ('POST', '/checkout', '200'), ('POST', '/checkout', '500'), ('POST', '/checkout', '503')]
base = {k: r.randint(200000, 900000) if k[2] == '200' else r.randint(100, 9000) for k in KEYS}
if mode == 'read':
    g = r.randint(11, 79)
    L = req(base) + ['# HELP http_requests_in_progress 지금 처리 중인 요청 수', '# TYPE http_requests_in_progress gauge', 'http_requests_in_progress %d' % g,
        '# HELP http_requests_in_progress_limit 한 번에 처리할 수 있는 요청 수', '# TYPE http_requests_in_progress_limit gauge', 'http_requests_in_progress_limit 100',
        '# HELP process_start_time_seconds 서비스가 뜬 시각', '# TYPE process_start_time_seconds gauge', 'process_start_time_seconds 1.7665344e+09']
    ans['v'] = [g, base[('POST', '/cart', '500')]]
elif mode == 'rate':
    while True:
        inc = {k: r.randint(200, 2000) if k[2] == '200' else r.randint(5, 90) for k in KEYS}
        t = sum(inc.values()); e = sum(v for k, v in inc.items() if k[2][0] == '5')
        tb = sum(base.values()); eb = sum(v for k, v in base.items() if k[2][0] == '5')
        if abs(100 * e / t - 100 * (eb + e) / (tb + t)) > 1: break
    os.makedirs('/srv/lab/scrapes')
    open('/srv/lab/scrapes/10-00-00.txt', 'w').write('\n'.join(req(base)) + '\n')
    L = req({k: base[k] + inc[k] for k in KEYS})
    open('/srv/lab/scrapes/10-01-00.txt', 'w').write('\n'.join(L) + '\n')
    ans['v'] = [t / 60, 100 * e / t]
else:
    L = ['# HELP request_duration_seconds 요청을 처리하는 데 걸린 시간(초)', '# TYPE request_duration_seconds histogram']
    for p in ('/cart', '/checkout'):
        n = [r.randint(3000, 9000), r.randint(500, 2500), r.randint(200, 900), r.randint(60, 300), r.randint(5, 50)]; c = 0
        for le, x in zip(('0.1', '0.25', '0.5', '1', '+Inf'), n):
            c += x; L.append('request_duration_seconds_bucket{path="%s",le="%s"} %d' % (p, le, c))
        L += ['request_duration_seconds_sum{path="%s"} %.3f' % (p, n[0] * .05 + n[1] * .17 + n[2] * .36 + n[3] * .7 + n[4] * 1.6), 'request_duration_seconds_count{path="%s"} %d' % (p, c)]
        if p == '/checkout': ans['v'] = [c, n[3] + n[4], n[1] + n[2]]
open('/srv/lab/metrics.txt', 'w').write('\n'.join(L) + '\n')
json.dump(ans, open('/var/tmp/.lab_answer.json', 'w'))
'''
APP = r'''# 연습용 상점 서비스: /metrics 를 내준다
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        ok = self.path == '/metrics'
        b = open('/srv/lab/metrics.txt', 'rb').read() if ok else b'shop\n'
        self.send_response(200); self.send_header('Content-Type', 'text/plain; version=0.0.4; charset=utf-8'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
ThreadingHTTPServer.allow_reuse_address = True
ThreadingHTTPServer(('127.0.0.1', 8000), H).serve_forever()
'''


def setup(mode, serve=True):
    s = ("cd /; for p in $(pgrep -f '^python3 /srv/lab/shop.py'); do kill $p; done; rm -rf /srv/lab /tmp/*.txt /var/tmp/.lab_*; mkdir -p /srv/lab; "
         + put('/var/tmp/.lab_gen.py', GEN) + f"; python3 /var/tmp/.lab_gen.py {mode} || exit 1; rm -f /var/tmp/.lab_gen.py")
    if serve:
        s += ("; " + put('/srv/lab/shop.py', APP) + "; setsid python3 /srv/lab/shop.py </dev/null >/dev/null 2>&1 & "
              "for i in $(seq 50); do curl -s -o /dev/null --max-time 1 127.0.0.1:8000/metrics && exit 0; sleep 0.1; done; exit 1")
    else:
        s += '; rm -f /srv/lab/metrics.txt; true'
    return s


def line(path, n, tol=0.0001):
    return (f"""python3 -c "import json; a=json.load(open('/var/tmp/.lab_answer.json'))['v'][{n - 1}]; """
            f"""L=[x.strip().rstrip('%').strip() for x in open('{path}') if x.strip()]; raise SystemExit(0 if len(L) >= {n} and abs(float(L[{n - 1}]) - a) <= {tol} else 1)" 2>/dev/null""")


b = SetBuilder(1516, '메트릭 첫걸음: /metrics 에서 값 찾기, 두 번 읽어 초당 요청 수와 오류 비율 구하기, 응답 시간 버킷 읽기, 첫 PromQL',
               '서비스가 내놓는 메트릭을 처음 읽어 봅니다. 쌓이기만 하는 counter, 오르내리는 gauge, 구간별로 세는 histogram 이 어떻게 다른지 알고, /metrics 에서 필요한 값을 찾아 초당 요청 수·오류 비율·느린 요청 수를 직접 계산합니다. 손으로 한 계산을 PromQL 로는 어떻게 쓰는지도 봅니다.',
               'linux', '관측', 144, 101, '🌱',
               [{"title": "Prometheus: Metric types", "url": "https://prometheus.io/docs/concepts/metric_types/"},
                {"title": "Prometheus: Querying basics", "url": "https://prometheus.io/docs/prometheus/latest/querying/basics/"},
                {"title": "Prometheus: rate()", "url": "https://prometheus.io/docs/prometheus/latest/querying/functions/#rate"}], 1516)
b.use_case = '대시보드가 없는 서비스라도 /metrics 를 바로 열어 지금 몰린 요청 수, 초당 요청, 오류 비율을 스스로 계산할 수 있어요.'

b.choice('counter 와 gauge 나누기',
         '메트릭 이름만 보고 종류를 정하려 합니다. **counter** 로 내보내야 알맞은 것은 무엇일까요?',
         '서비스가 재시작하지 않아도 값이 줄어들 수 있는 것부터 지워 보세요.',
         ['처리를 마친 주문 수', '큐에 쌓여 있는 메일 수', '쓰고 있는 메모리 바이트', '연결된 DB 커넥션 수'], 0,
         '**counter** 는 "지금까지 몇 번" 을 세는 값이라 늘기만 합니다. 이름은 보통 `_total` 로 끝납니다(`orders_total`). **gauge** 는 "지금 얼마" 를 재는 값이라 오르내립니다(큐 길이, 메모리, 커넥션 수). '
         'counter 는 값 자체보다 **얼마나 빨리 느는지**가 중요하고, gauge 는 값을 그대로 봅니다.')

b.nt('/metrics 에서 값 두 개 찾기',
     '이 터미널에는 연습용 상점 서비스가 `127.0.0.1:8000` 에 떠 있습니다. Prometheus 가 하듯 메트릭을 읽어 보세요: `curl -s 127.0.0.1:8000/metrics`\n\n'
     '```\n# HELP http_requests_total 처리한 요청 수(누적)          ← 설명\n# TYPE http_requests_total counter                    ← 종류\nhttp_requests_total{method="GET",path="/",code="200"} 51234   ← 이름{레이블} 값\n```\n\n'
     '`/tmp/read.txt` 에 숫자만 쓰세요.\n- 첫 줄: **지금 처리 중인** 요청 수(gauge)\n- 둘째 줄: `/cart` 에 **POST** 로 온 요청 가운데 **500** 으로 끝난 누적 개수',
     '`# TYPE` 줄에서 gauge 인 이름을 먼저 찾습니다. 이름은 같아도 레이블이 다르면 다른 줄이니, 세 레이블이 모두 맞는 줄을 `grep` 으로 고르세요.',
     "curl -s 127.0.0.1:8000/metrics\n{ curl -s 127.0.0.1:8000/metrics | awk '$1 == \"http_requests_in_progress\" {print $2}'\n"
     "  curl -s 127.0.0.1:8000/metrics | grep 'method=\"POST\",path=\"/cart\",code=\"500\"' | awk '{print $2}'; } > /tmp/read.txt\ncat /tmp/read.txt\n\n"
     '# 이름과 레이블 조합 하나가 시계열 하나다. Prometheus 는 이 글자를 정해진 간격(예: 15초)마다 읽어 시각과 함께 저장한다',
     setup('read'),
     [chk('첫 줄이 지금 처리 중인 요청 수다', line('/tmp/read.txt', 1)), chk('둘째 줄이 POST /cart 의 500 누적 개수다', line('/tmp/read.txt', 2))])

b.nt('두 번 읽어 초당 요청 수와 오류 비율 구하기',
     '같은 서비스의 `/metrics` 를 1분 간격으로 두 번 저장해 두었습니다.\n\n- `/srv/lab/scrapes/10-00-00.txt`\n- `/srv/lab/scrapes/10-01-00.txt` (60초 뒤)\n\n'
     '`http_requests_total` 은 서비스가 뜬 뒤로 쌓인 값이라 한 번만 읽어서는 지금 상황을 알 수 없습니다. 두 값의 **차이**가 그 1분 동안 생긴 일입니다.\n\n`/tmp/rate.txt` 에 숫자만 쓰세요.\n'
     '- 첫 줄: 이 1분 동안의 **초당 요청 수**(모든 줄의 합, 소수 첫째 자리까지)\n- 둘째 줄: 이 1분 동안 온 요청 중 **5xx 의 비율(%)**(소수 둘째 자리까지)',
     '파일마다 모든 줄을 더해 뺀 다음 60 으로 나눕니다. 비율은 5xx 의 늘어난 수를 전체의 늘어난 수로 나눕니다. 누적값끼리 나누면 지난 며칠의 평균이 나옵니다.',
     "cd /srv/lab/scrapes\nall() { awk '/^http_requests_total/ {s += $2} END {print s}' $1; }\nerr() { awk '/^http_requests_total/ && /code=\"5/ {s += $2} END {print s}' $1; }\n"
     "t=$(( $(all 10-01-00.txt) - $(all 10-00-00.txt) )); e=$(( $(err 10-01-00.txt) - $(err 10-00-00.txt) ))\n"
     "awk -v t=$t -v e=$e 'BEGIN {printf \"%.1f\\n%.2f\\n\", t / 60, 100 * e / t}' > /tmp/rate.txt\ncat /tmp/rate.txt\n\n"
     '# PromQL 의 rate(http_requests_total[5m]) 이 하는 일이 바로 이것이다: 창 안에서 늘어난 만큼을 초로 나눈다(중간에 재시작해 값이 줄어든 것도 보정한다)',
     setup('rate', serve=False),
     [chk('첫 줄이 1분 동안의 초당 요청 수다', line('/tmp/rate.txt', 1, 0.11)), chk('둘째 줄이 1분 동안의 5xx 비율(%)이다', line('/tmp/rate.txt', 2, 0.02))])

b.fill('같은 계산을 PromQL 로 쓰기',
       '방금 한 계산을 Prometheus 의 질의 언어 PromQL 로 씁니다. **경로(`path`)별 초당 요청 수**를 최근 5분 기준으로 구하세요.',
       '안쪽부터 읽습니다. 먼저 시계열마다 "초당 얼마나 늘었나" 를 구하고, 그다음 경로가 같은 것끼리 더합니다.',
       'sum by ({0}) ({1}(http_requests_total[5m]))', ['path', 'rate', 'code', 'count', 'avg', 'max'], [0, 1],
       '`http_requests_total[5m]` 은 시계열마다 최근 5분의 값들을, `rate(...)` 는 그 값이 **초당 얼마나 늘었는지**를 줍니다. `sum by (path)` 는 레이블 `path` 가 같은 결과끼리 더해 경로마다 한 줄로 만듭니다. '
       'counter 는 `rate` 를 먼저 하고 `sum` 을 나중에 합니다. 순서를 바꾸면 한 서버가 재시작해 값이 0 으로 돌아간 것을 보정하지 못합니다.')

b.nt('응답 시간 버킷에서 느린 요청 세기',
     '이 터미널에는 연습용 상점 서비스가 `127.0.0.1:8000` 에 떠 있습니다. `/metrics` 의 `request_duration_seconds` 는 **histogram** 이라 요청을 걸린 시간 구간(버킷)별로 세어 둡니다.\n\n'
     '```\nrequest_duration_seconds_bucket{path="/cart",le="0.1"} 5000    ← 0.1초 이하가 5000건\nrequest_duration_seconds_bucket{path="/cart",le="0.25"} 6200   ← 0.25초 이하가 6200건(앞의 5000건도 들어 있다)\n```\n\n'
     '버킷은 **누적**입니다. `le` 는 "이하(less than or equal)" 라는 뜻이고 `+Inf` 버킷이 전체 개수입니다. `/checkout` 요청에 대해 `/tmp/slow.txt` 에 숫자만 쓰세요.\n\n'
     '- 첫 줄: 전체 요청 수\n- 둘째 줄: **0.5초보다 오래** 걸린 요청 수\n- 셋째 줄: 0.1초보다 오래 걸리고 **0.5초 이하**인 요청 수',
     '0.5초보다 오래 걸린 수는 전체에서 0.5초 이하를 뺀 값입니다. `/cart` 줄과 섞이지 않게 `path` 를 먼저 고르세요.',
     "curl -s 127.0.0.1:8000/metrics | grep 'path=\"/checkout\"'\nb() { curl -s 127.0.0.1:8000/metrics | grep 'bucket{path=\"/checkout\"' | grep -F \"le=\\\"$1\\\"\" | awk '{print $2}'; }\n"
     "{ b +Inf; echo $(( $(b +Inf) - $(b 0.5) )); echo $(( $(b 0.5) - $(b 0.1) )); } > /tmp/slow.txt\ncat /tmp/slow.txt\n\n"
     '# 평균(_sum / _count)만 보면 느린 요청이 가려진다. 버킷이 있어야 "0.5초 안에 끝난 비율" 이나 p95 를 구할 수 있다',
     setup('hist'),
     [chk('첫 줄이 /checkout 전체 요청 수다', line('/tmp/slow.txt', 1)), chk('둘째 줄이 0.5초보다 오래 걸린 수다', line('/tmp/slow.txt', 2)), chk('셋째 줄이 0.1초 초과 0.5초 이하인 수다', line('/tmp/slow.txt', 3))])

b.choice('누적 요청 수를 그대로 그린 그래프',
         '대시보드에 `http_requests_total` 을 그대로 그렸더니 늘 오른쪽 위로 올라가기만 하고, 어제 장애 시간에 요청이 줄었는지 알아볼 수 없습니다. 어떻게 그려야 할까요?',
         '알고 싶은 것은 "지금까지 몇 건" 이 아니라 "그때 얼마나 빨리 들어왔나" 입니다.',
         ['`rate(http_requests_total[5m])` 으로 초당 증가량을 그린다',
          '`http_requests_total` 을 gauge 로 바꿔 내보낸다',
          '`avg(http_requests_total)` 로 서버들의 평균을 그린다',
          '세로축을 로그 눈금으로 바꿔 기울기를 줄인다'], 0,
         'counter 는 쌓인 값이라 그대로 그리면 기울기만 조금씩 달라집니다. `rate` 로 초당 증가량을 그리면 요청이 줄거나 몰린 때가 바로 보입니다. 앱이 재시작하면 counter 는 0 으로 돌아가는데 `rate` 는 이것도 보정합니다. '
         'gauge 인 큐 길이나 메모리에는 `rate` 를 쓰지 않고 값을 그대로 그립니다.')

b.order('메트릭이 알림이 되기까지',
        '서비스의 숫자 하나가 담당자의 휴대폰 알림이 되기까지의 순서로 카드를 놓으세요. 다음 단원에서 하나씩 다룹니다.',
        '누가 누구에게 가져가는지 보세요. Prometheus 는 스스로 읽으러 갑니다.',
        ['Prometheus 가 알림 규칙의 식을 주기적으로 계산한다',
         '서비스가 `/metrics` 에 지금 값을 내놓는다',
         'Alertmanager 가 알림을 묶어 메신저·문자로 보낸다',
         'Prometheus 가 15초마다 읽어 시각과 함께 저장한다'], [1, 3, 0, 2],
        '서비스는 값을 내놓기만 하고, Prometheus 가 정해진 간격으로 읽어(scrape) 시각과 함께 저장합니다. 저장된 값으로 대시보드를 그리고 알림 규칙을 계산하며, 조건이 이어지면 Alertmanager 로 넘깁니다. Alertmanager 는 비슷한 알림을 묶고 받을 사람을 골라 보냅니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''curl -s 127.0.0.1:8000/metrics

# http_requests_in_progress 줄의 값과, method="POST",path="/cart",code="500" 줄의 값을 차례로 적는다
cat > /tmp/read.txt <<'EOF'
17
3229
EOF

# 이름과 레이블 조합 하나가 시계열 하나다. Prometheus 는 이 글자를 정해진 간격(예: 15초)마다 읽어 시각과 함께 저장한다''',
    3: EX + '''cd /srv/lab/scrapes
cat 10-00-00.txt 10-01-00.txt

# 전체 요청 수: 두 번째 칸(값)을 모두 더한다
awk '/^http_requests_total/ {s += $2} END {print s}' 10-00-00.txt     # 2790641
awk '/^http_requests_total/ {s += $2} END {print s}' 10-01-00.txt     # 2794256

# 5xx 만: code 가 5 로 시작하는 줄만 더한다
awk '/code="5/ {s += $2} END {print s}' 10-00-00.txt     # 11655
awk '/code="5/ {s += $2} END {print s}' 10-01-00.txt     # 11887

# 차이로 계산한다: 초당 = 늘어난 요청 / 60, 비율 = 늘어난 5xx / 늘어난 요청 × 100
python3 -c 'print((2794256 - 2790641) / 60, 100 * (11887 - 11655) / (2794256 - 2790641))'

printf '60.2\\n6.42\\n' > /tmp/rate.txt

# PromQL 의 rate(http_requests_total[5m]) 이 하는 일이 바로 이것이다: 창 안에서 늘어난 만큼을 초로 나눈다(중간에 재시작해 값이 줄어든 것도 보정한다)''',
    5: EX + '''curl -s 127.0.0.1:8000/metrics | grep /checkout

# 버킷은 누적이다. 전체는 +Inf 값, 0.5초보다 오래는 (+Inf - 0.5), 0.1~0.5초는 (0.5 - 0.1)
cat > /tmp/slow.txt <<EOF
10464
$((10464 - 10169))
$((10169 - 8504))
EOF
cat /tmp/slow.txt

# 평균(_sum / _count)만 보면 느린 요청이 가려진다. 버킷이 있어야 "0.5초 안에 끝난 비율" 이나 p95 를 구할 수 있다''',
})

if __name__ == '__main__':
    preview(b)
