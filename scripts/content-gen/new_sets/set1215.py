import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1215: 관측 단원 144(관측 기초) 실습 — 단원에 퀴즈 57 하나뿐이라 개념(메트릭·로그·트레이스)을 손으로 해 보는 짝으로 57 뒤에 둔다.
# 근거: 2026-12-15 미들웨어 나누기(docs/specs/spec_middleware_split.md) 뒤 관측 분야 실습 비율 29%, 단원 144 는 0%.
#   백로그 gap_middleware.md O1(분산 추적 입문: trace/span·컨텍스트 전파)·D5(메트릭 형식)·D8.
# 샌드박스 linux(etude-linux, python3 3.10·curl 있음, jq·Prometheus 없음). 진짜로 할 수 있는 것은 진짜로 한다:
#   setup 이 띄우는 작은 python 앱이 진짜 /metrics(카운터·게이지·히스토그램)를 내보내고, 진짜 서비스 네 개가 traceparent 헤더를 주고받으며 span 을 남긴다.
# 비교한 세트: 57(관측 개념 퀴즈), 90(메트릭 텍스트 합산·user_id 카디널리티), 103:11(누적 버킷에서 p95 가 드는 le 고르기 — 여기서는 버킷 안을 나눠 값을 계산),
#   1052(HAProxy /metrics 의 5xx 서버·오류 비율·두 번 긁어 rate·느린 서버), 690:5(원시 값의 백분위수), 1119:1(span 자기 시간 — 여기서는 병렬 호출의 임계 경로),
#   832:6(traceparent 헤더 이름 퀴즈 — 여기서는 헤더를 넘기지 않는 서비스를 실제 요청으로 찾는다), 1119:2·1200:3(디스크 찰 시각). 겹치지 않게:
#   histogram_quantile 의 버킷 안 보간, 재시작으로 0 이 된 카운터의 실제 증가량, 텍스트 형식으로 내 메트릭 내보내기, 끊긴 trace 찾기, 병렬 호출에서 전체를 늦추는 span.
# 값은 실행마다 무작위이고 정답은 /var/tmp/.lab_answer 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다). 채점은 dash 에서 python3 로 돈다.


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


# ---------- 공통: 이전 문제의 프로세스·파일을 치우고 채점 도구를 둔다
CHK = r'''import json, os, random, re, subprocess, sys, urllib.request
def fail(msg): print(msg); sys.exit(1)
def answer(): return open('/var/tmp/.lab_answer').read().strip()
def one_line(path):
    if not os.path.exists(path): fail(path + ' 이 없습니다')
    lines = [l.strip() for l in open(path) if l.strip()]
    if len(lines) != 1: fail(path + ' 에는 값 한 줄만 씁니다')
    return lines[0]

def hist():
    txt = urllib.request.urlopen('http://127.0.0.1:8000/metrics', timeout=5).read().decode()
    b = []
    for l in txt.splitlines():
        m = re.match(r'^shop_request_duration_seconds_bucket\{le="([^"]+)"\} (\S+)$', l)
        if m: b.append((float('inf') if m.group(1) == '+Inf' else float(m.group(1)), float(m.group(2))))
    return b

def quantile(q, b):
    total = b[-1][1]; rank = q * total; lo, prev = 0.0, 0.0
    for le, c in b:
        if c >= rank:
            if le == float('inf'): return lo
            return lo + (le - lo) * (rank - prev) / (c - prev)
        lo, prev = le, c

def p90():
    v = one_line('/tmp/p90.txt')
    try: x = float(v)
    except ValueError: fail('숫자가 아닙니다: ' + v)
    want = quantile(0.9, hist())
    if abs(x - want) > 0.002 + want * 0.01: fail('버킷으로 계산한 p90 과 다릅니다')

PROM = re.compile(r'^([a-zA-Z_:][a-zA-Z0-9_:]*)(\{([^}]*)\})?[ \t]+(\S+)([ \t]+-?[0-9]+)?$')
def queue(mode):
    root = '/srv/queue'
    if not os.path.exists('/srv/lab/queue_metrics.sh'): fail('/srv/lab/queue_metrics.sh 가 없습니다')
    extra_dir = os.path.join(root, 'chk%d' % random.randint(100, 999)); added = []
    try:
        os.makedirs(extra_dir); qs = sorted(d for d in os.listdir(root) if os.path.isdir(os.path.join(root, d)))
        for p in [os.path.join(extra_dir, 'a.job'), os.path.join(extra_dir, 'b.job'), os.path.join(root, random.choice(qs), 'zz-chk.job')]:
            open(p, 'w').close(); added.append(p)
        want = {d: sum(1 for f in os.listdir(os.path.join(root, d)) if os.path.isfile(os.path.join(root, d, f))) for d in qs}
        r = subprocess.run(['bash', '/srv/lab/queue_metrics.sh'], capture_output=True, text=True, timeout=10)
    finally:
        for p in added:
            if os.path.exists(p): os.remove(p)
        if os.path.isdir(extra_dir): os.rmdir(extra_dir)
    if r.returncode != 0: fail('스크립트가 실패했습니다: ' + r.stderr[-200:])
    helps = types = 0; got = {}; seen_sample = False
    for l in r.stdout.splitlines():
        if not l.strip(): continue
        if l.startswith('#'):
            m = re.match(r'^# (HELP|TYPE) (\S+)(?: (.*))?$', l)
            if m and m.group(2) == 'lab_queue_files':
                if m.group(1) == 'HELP': helps += 1
                else:
                    types += 1
                    if (m.group(3) or '').strip() != 'gauge': fail('TYPE 줄의 종류가 gauge 가 아닙니다')
                    if seen_sample: fail('TYPE 줄은 그 메트릭의 값 줄보다 먼저 와야 합니다')
            continue
        m = PROM.match(l)
        if not m: fail('텍스트 형식에 맞지 않는 줄: ' + l)
        if m.group(1) != 'lab_queue_files': continue
        seen_sample = True
        labels = dict(re.findall(r'([a-zA-Z_][a-zA-Z0-9_]*)="([^"]*)"', m.group(3) or ''))
        if 'queue' not in labels: fail('queue 레이블이 없는 줄: ' + l)
        if labels['queue'] in got: fail('같은 queue 가 두 번 나옵니다: ' + labels['queue'])
        try: got[labels['queue']] = float(m.group(4))
        except ValueError: fail('값이 숫자가 아닙니다: ' + l)
    if mode == 'format':
        if helps != 1 or types != 1: fail('lab_queue_files 의 HELP 줄과 TYPE 줄이 하나씩 있어야 합니다')
        if not got: fail('lab_queue_files 값 줄이 없습니다')
    else:
        if set(got) != set(want): fail('큐 폴더 목록과 출력의 queue 값이 다릅니다')
        for k in want:
            if got[k] != want[k]: fail(k + ' 의 파일 수가 다릅니다')

def exact(path):
    if one_line(path).split() != answer().split(): fail('값이 다릅니다')

if __name__ == '__main__':
    t = sys.argv[1]
    if t == 'p90': p90()
    elif t == 'queue': queue(sys.argv[2])
    else: exact(sys.argv[2])
'''

PREP = ("cd /; pkill -f '^python3 /srv/lab/' 2>/dev/null; rm -rf /srv/lab /srv/queue /tmp/*.txt /var/tmp/.lab_*; mkdir -p /srv/lab; "
        + put('/var/tmp/.lab_chk.py', CHK))


def setup(py):
    return PREP + ' && ' + put('/var/tmp/.s.py', py) + ' && python3 /var/tmp/.s.py; rc=$?; rm -f /var/tmp/.s.py; exit $rc'


def run(task, *args):
    return 'python3 /var/tmp/.lab_chk.py ' + ' '.join((task,) + args)


# ---------- 1 히스토그램 버킷 안을 나눠 p90 계산
APP = r'''import random, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
LE = [0.025, 0.05, 0.1, 0.2, 0.4, 0.8]
lock = threading.Lock(); cnt = [0] * (len(LE) + 1); tot = [0.0, 0]; req = {}; inflight = [0]
PLAN = [float(x) for x in open('/srv/lab/plan.txt').read().split()]  # setup 이 정한 요청별 처리 시간
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def reply(self, code, body, ctype='text/plain'):
        b = body.encode(); self.send_response(code); self.send_header('Content-Type', ctype); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path == '/metrics':
            with lock:
                out = ['# HELP shop_requests_total Requests handled by the shop API.', '# TYPE shop_requests_total counter']
                out += ['shop_requests_total{path="%s"} %d' % (p, n) for p, n in sorted(req.items())]
                out += ['# HELP shop_inflight_requests Requests being handled right now.', '# TYPE shop_inflight_requests gauge', 'shop_inflight_requests %d' % inflight[0]]
                out += ['# HELP shop_request_duration_seconds Time spent handling a request.', '# TYPE shop_request_duration_seconds histogram']
                c = 0
                for i, le in enumerate(LE):
                    c += cnt[i]; out.append('shop_request_duration_seconds_bucket{le="%s"} %d' % (le, c))
                c += cnt[-1]
                out += ['shop_request_duration_seconds_bucket{le="+Inf"} %d' % c, 'shop_request_duration_seconds_sum %.6f' % tot[0], 'shop_request_duration_seconds_count %d' % tot[1]]
            return self.reply(200, '\n'.join(out) + '\n', 'text/plain; version=0.0.4')
        if not self.path.startswith('/api/'): return self.reply(404, 'not found\n')
        with lock: inflight[0] += 1
        t0 = time.perf_counter()
        with lock: w = PLAN.pop() if PLAN else random.uniform(0.005, 0.015)
        time.sleep(w)
        d = time.perf_counter() - t0
        with lock:
            inflight[0] -= 1; tot[0] += d; tot[1] += 1; req[self.path] = req.get(self.path, 0) + 1
            i = 0
            while i < len(LE) and d > LE[i]: i += 1
            cnt[i] += 1
        self.reply(200, 'ok\n')
ThreadingHTTPServer(('127.0.0.1', 8000), H).serve_forever()
'''
S1 = setup(r'''import base64, random, subprocess, time, urllib.request
# 요청 240개의 처리 시간을 미리 정한다. p90(순위 216)이 버킷 안의 30~70% 지점에 오게 해서 버킷 경계값만 적은 답은 맞지 않게 한다
E = [0.0, 0.025, 0.05, 0.1, 0.2, 0.4, 0.8]; k = random.choice([3, 4, 5]); m = random.randint(15, 60); f = random.uniform(0.3, 0.7)
prev = round(216 - f * m); cnt = [0] * 7
for i in range(prev): cnt[random.choice([1, 1, 1, 2, 2] + list(range(1, k)))] += 1
cnt[k] = m
for i in range(240 - prev - m): cnt[random.randint(k + 1, 6)] += 1
plan = [E[b - 1] + (E[b] - E[b - 1]) * random.uniform(0.2, 0.65) for b in range(1, 7) for _ in range(cnt[b])]
random.shuffle(plan); open('/srv/lab/plan.txt', 'w').write(' '.join('%.4f' % x for x in plan))
open('/srv/lab/app.py', 'w').write(base64.b64decode('APPB64').decode())
subprocess.Popen(['python3', '/srv/lab/app.py'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
for i in range(50):
    try: urllib.request.urlopen('http://127.0.0.1:8000/metrics', timeout=1); break
    except Exception: time.sleep(0.1)
subprocess.run("seq 240 | xargs -P 8 -I{} curl -s -o /dev/null http://127.0.0.1:8000/api/items", shell=True, check=True)
'''.replace('APPB64', base64.b64encode(APP.encode()).decode()))

# ---------- 2 재시작으로 0 이 된 카운터의 실제 증가량
S2 = setup(r'''import random
v = random.randint(40000, 90000); out = ['# 결제 API 의 payments_processed_total 을 15초마다 긁은 값 (시각 값)']; inc = 0
n = random.randint(14, 20)
while True:  # 재시작끼리 붙으면 뒤 재시작 값이 앞 값보다 클 수 있어 파일에서 줄지 않은 것으로 보인다
    resets = sorted(random.sample(range(3, n - 1), random.choice([1, 2])))
    if all(b - a >= 2 for a, b in zip(resets, resets[1:])): break
for i in range(n):
    if i in resets:
        v = random.randint(3, 60); inc += v
    elif i > 0:
        d = random.randint(80, 400); v += d; inc += d
    out.append('10:%02d:%02d %d' % (i * 15 // 60, i * 15 % 60, v))
open('/srv/lab/scrapes.txt', 'w').write('\n'.join(out) + '\n')
open('/var/tmp/.lab_answer', 'w').write('%d\n' % inc)
''')

# ---------- 3 텍스트 형식으로 내 메트릭 내보내기
S3 = setup(r'''import os, random
for q, (a, b) in {'inbox': (5, 40), 'retry': (1, 12), 'dead': (0, 3)}.items():
    d = '/srv/queue/' + q; os.makedirs(d)
    for i in range(random.randint(a, b)): open('%s/job-%04d.json' % (d, random.randint(0, 9999) * 10 + i % 10), 'w').write('{}\n')
os.makedirs('/srv/queue/inbox/processing')
for i in range(random.randint(2, 6)): open('/srv/queue/inbox/processing/job-p%d.json' % i, 'w').write('{}\n')
''')

# ---------- 4 traceparent 를 넘기지 않는 서비스
SVC = r'''import json, os, random, re, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
CHAIN = [('gateway', 9001), ('order', 9002), ('payment', 9003), ('ledger', 9004)]
DROP = open('/var/tmp/.lab_answer').read().strip()
lock = threading.Lock()
def log(rec):
    with lock:
        with open('/srv/lab/spans.log', 'a') as f: f.write(json.dumps(rec) + '\n')
def make(i):
    name, port = CHAIN[i]
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            m = re.match(r'^00-([0-9a-f]{32})-([0-9a-f]{16})-[0-9a-f]{2}$', self.headers.get('traceparent', '').strip())
            trace, parent = (m.group(1), m.group(2)) if m else (os.urandom(16).hex(), '')
            span = os.urandom(8).hex()
            log({'time': time.strftime('%H:%M:%S'), 'service': name, 'trace': trace, 'span': span, 'parent': parent, 'path': self.path})
            time.sleep(random.uniform(0.005, 0.03))
            if i + 1 < len(CHAIN):
                h = {} if name == DROP else {'traceparent': '00-%s-%s-01' % (trace, span)}
                urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:%d%s' % (CHAIN[i + 1][1], self.path), headers=h), timeout=5).read()
            b = b'ok\n'; self.send_response(200); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    srv = ThreadingHTTPServer(('127.0.0.1', port), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
for i in range(len(CHAIN)): make(i)
while True:
    time.sleep(random.uniform(0.5, 2))
    try: urllib.request.urlopen('http://127.0.0.1:9001/checkout', timeout=5).read()
    except Exception: pass
'''
S4 = setup(r'''import base64, random, subprocess, time, urllib.request
open('/var/tmp/.lab_answer', 'w').write(random.choice(['gateway', 'order', 'payment']) + '\n')
open('/srv/lab/services.py', 'w').write(base64.b64decode('SVCB64').decode())
subprocess.Popen(['python3', '/srv/lab/services.py'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
import socket
for i in range(50):
    try: socket.create_connection(('127.0.0.1', 9004), 1).close(); break
    except OSError: time.sleep(0.1)
for i in range(3): urllib.request.urlopen('http://127.0.0.1:9001/checkout', timeout=5).read()
'''.replace('SVCB64', base64.b64encode(SVC.encode()).decode()))

# ---------- 5 병렬 호출 가운데 전체를 늦추는 span
S5 = setup(r'''import json, os, random
tid = os.urandom(16).hex(); sp = lambda: os.urandom(8).hex(); rows = []
root = sp(); auth = random.randint(8, 25); t = 2 + auth + random.randint(1, 3)
par = ['inventory', 'pricing', 'recommend']; random.shuffle(par)
gap = random.choice([random.randint(4, 25), random.randint(35, 70)])
second = random.randint(60, 140)
starts = {s: t + k for k, s in enumerate(par)}
ends = {par[0]: starts[par[0]] + second + gap, par[1]: starts[par[0]] + second, par[2]: starts[par[0]] + second - random.randint(10, 40)}
durs = {s: ends[s] - starts[s] for s in par}
pay_start = max(ends.values()) + random.randint(1, 3); pay = random.randint(30, 90); total = pay_start + pay + 2
rows.append(dict(trace=tid, span=root, parent='', service='gateway', name='POST /checkout', start_ms=0, dur_ms=total))
rows.append(dict(trace=tid, span=sp(), parent=root, service='auth', name='verify token', start_ms=2, dur_ms=auth))
ids = {}
for s in par:
    ids[s] = sp(); rows.append(dict(trace=tid, span=ids[s], parent=root, service=s, name='GET /' + s, start_ms=starts[s], dur_ms=durs[s]))
r = 'recommend'; rows.append(dict(trace=tid, span=sp(), parent=ids[r], service='model', name='predict', start_ms=starts[r] + 3, dur_ms=durs[r] - 8))
rows.append(dict(trace=tid, span=sp(), parent=root, service='payment', name='charge', start_ms=pay_start, dur_ms=pay))
random.shuffle(rows)
open('/srv/lab/trace.jsonl', 'w').write(''.join(json.dumps(x) + '\n' for x in rows))
open('/var/tmp/.lab_answer', 'w').write('%s %d\n' % (par[0], min(30, gap)))
''')

b = SetBuilder(1215, '관측 기초 손으로: 히스토그램 분위수, 재시작한 카운터, 내 메트릭 내보내기, 끊긴 trace, 전체를 늦추는 span',
               '퀴즈 57 에서 배운 메트릭·트레이스를 직접 다뤄 봅니다. 작은 앱의 진짜 /metrics 히스토그램으로 p90 을 계산하고, 재시작으로 0 이 된 카운터의 실제 증가량을 구하고, '
               '큐 길이를 Prometheus 텍스트 형식으로 내보내는 스크립트를 씁니다. 서로 부르는 서비스 네 개에 trace 헤더를 실어 보내 끊기는 곳을 찾고, '
               '병렬 호출이 섞인 trace 에서 전체 응답을 늦추는 호출을 찾습니다.',
               'linux', '관측', 144, 100, '🔭',
               [{"title": "Prometheus 메트릭 종류", "url": "https://prometheus.io/docs/concepts/metric_types/"},
                {"title": "Prometheus 텍스트 형식", "url": "https://prometheus.io/docs/instrumenting/exposition_formats/"},
                {"title": "histogram_quantile()", "url": "https://prometheus.io/docs/prometheus/latest/querying/functions/#histogram_quantile"},
                {"title": "W3C Trace Context (traceparent)", "url": "https://www.w3.org/TR/trace-context/"}], 1215)
b.use_case = '대시보드의 숫자가 어떻게 계산되는지 알고, 직접 메트릭을 내보내고, 끊긴 trace 나 느린 호출을 스스로 짚을 수 있어요.'

M = 'curl -s 127.0.0.1:8000/metrics'

# 1
b.nt('히스토그램 버킷 사이를 나눠 p90 계산하기',
     f'`127.0.0.1:8000` 에서 쇼핑 API 가 돌고 있고, 요청을 수백 번 받았습니다. `{M}` 로 메트릭을 열면 응답 시간 히스토그램 `shop_request_duration_seconds` 가 있습니다.\n\n'
     '이 히스토그램으로 **응답 시간의 90번째 백분위수(p90)** 를 초 단위로 계산해 소수점 셋째 자리까지 `/tmp/p90.txt` 에 쓰세요(예: `0.073`). '
     'Prometheus 의 `histogram_quantile()` 과 같은 방법으로 계산합니다.\n\n'
     '1. `_bucket` 의 값은 **누적**입니다. `le="0.1"` 은 "0.1초 이하인 요청 수" 입니다. `+Inf` 버킷이 전체 요청 수입니다.\n'
     '2. 순위 = 전체 × 0.9. 누적 값이 처음으로 순위 이상이 되는 버킷을 찾습니다.\n'
     '3. 그 버킷 안에서는 요청이 고르게 퍼져 있다고 보고 나눕니다: `아래 경계 + (위 경계 - 아래 경계) × (순위 - 앞 버킷 누적) ÷ (이 버킷 누적 - 앞 버킷 누적)`. 첫 버킷의 아래 경계는 0 입니다.\n\n'
     '계산한 뒤에는 `/api/` 로 요청을 더 보내지 마세요(값이 바뀝니다).',
     '`grep _bucket` 으로 버킷 줄만 보고 손으로 계산해도 됩니다. `awk` 로 하려면 버킷마다 `le` 와 누적 값을 배열에 담아 두고 END 에서 위 식을 적용하세요.',
     f"{M} | grep '^shop_request_duration_seconds'\n"
     f"{M} | awk '/^shop_request_duration_seconds_bucket/ {{ match($0, /le=\"[^\"]+\"/); n++; L[n] = substr($0, RSTART + 4, RLENGTH - 5); C[n] = $2 }}\n"
     "  END { rank = 0.9 * C[n]; lo = 0; prev = 0\n"
     "        for (i = 1; i <= n; i++) { if (C[i] >= rank) { printf \"%.3f\\n\", lo + (L[i] - lo) * (rank - prev) / (C[i] - prev); exit } lo = L[i]; prev = C[i] } }' > /tmp/p90.txt\n"
     "cat /tmp/p90.txt\n\n"
     "# PromQL 이면 histogram_quantile(0.9, sum by (le) (rate(shop_request_duration_seconds_bucket[5m]))) 이다.\n"
     "# 버킷 안을 고르게 나눈다고 가정하므로 버킷 경계가 성길수록 실제 값과 멀어진다. 목표 값(예: 0.2초) 근처에 경계를 두는 이유다",
     S1,
     [chk('/tmp/p90.txt 에 값을 썼다', '[ -s /tmp/p90.txt ]'),
      chk('버킷으로 계산한 p90 과 맞다', run('p90'))])

# 2
b.nt('재시작으로 0 이 된 카운터의 실제 증가량',
     '`/srv/lab/scrapes.txt` 는 결제 API 의 카운터 `payments_processed_total`(처리한 결제 수)을 15초마다 긁은 기록입니다. 이 사이에 API 가 **재시작**해서 카운터가 0 부터 다시 센 적이 있습니다.\n\n'
     '첫 기록부터 마지막 기록까지 **실제로 처리한 결제 수**를 `/tmp/increase.txt` 에 숫자 하나로 쓰세요. '
     'Prometheus 의 `increase()` 처럼 계산합니다: 값이 앞 기록보다 **줄었으면** 재시작으로 보고, 그 구간에서는 새 값 전체를 증가량으로 셉니다(0 에서 다시 셌으니까). '
     '재시작 직전 마지막 기록 뒤에 처리했다가 함께 사라진 건수는 알 수 없으니 셈에 넣지 않습니다.',
     '마지막 값에서 첫 값을 빼면 재시작 때문에 틀립니다. 줄마다 앞 값과의 차이를 더하되, 차이가 음수인 줄에서는 그 줄의 값을 더하세요.',
     "cat /srv/lab/scrapes.txt\n"
     "awk '!/^#/ { if (seen) { d = $2 - prev; inc += (d >= 0) ? d : $2 } prev = $2; seen = 1 } END { print inc }' /srv/lab/scrapes.txt > /tmp/increase.txt\n"
     "cat /tmp/increase.txt\n\n"
     "# 카운터는 줄지 않는다는 약속이 있어서 Prometheus 는 값이 줄면 재시작으로 보고 보정한다. 그래서 _total 에는 rate()·increase() 를 쓰고,\n"
     "# 게이지(줄 수 있는 값)에 rate() 를 쓰면 줄어든 순간마다 엉뚱한 증가가 생긴다",
     S2,
     [chk('/tmp/increase.txt 에 숫자 하나를 썼다', 'grep -qxE "[[:space:]]*[0-9]+[[:space:]]*" /tmp/increase.txt && [ "$(grep -c . /tmp/increase.txt)" = 1 ]'),
      chk('재시작을 보정한 증가량이다', run('exact', '/tmp/increase.txt'))])

# 3
b.nt('큐 길이를 Prometheus 텍스트 형식으로 내보내기',
     '`/srv/queue` 아래의 폴더 하나하나가 작업 큐이고(`inbox`, `retry`, `dead` 등), 폴더 안의 파일 하나가 기다리는 작업 하나입니다. 이 값을 Prometheus 가 읽게 하려 합니다.\n\n'
     '`/srv/lab/queue_metrics.sh` 를 만드세요. `bash /srv/lab/queue_metrics.sh` 를 실행하면 Prometheus 텍스트 형식으로 다음을 출력해야 합니다.\n\n'
     '- 메트릭 이름 `lab_queue_files`, 종류는 **gauge**(늘었다 줄었다 하는 값). 값 줄보다 먼저 `# HELP 이름 설명` 줄과 `# TYPE 이름 gauge` 줄을 한 번씩 씁니다.\n'
     '- 큐 폴더마다 한 줄: `lab_queue_files{queue="폴더이름"} 파일수`. 폴더 바로 안의 **파일만** 셉니다(하위 폴더와 그 안의 파일은 세지 않습니다).\n\n'
     '채점은 큐 폴더를 하나 더 만들고 파일을 넣은 뒤 스크립트를 실행해 봅니다. 폴더 이름을 스크립트에 적어 두지 말고 그때그때 찾으세요.',
     '`for d in /srv/queue/*/` 로 큐 폴더를 돌고, `find 폴더 -maxdepth 1 -type f | wc -l` 로 바로 안의 파일만 셉니다(`ls | wc -l` 은 하위 폴더도 셉니다). 큰따옴표는 `\\"` 로 출력합니다.',
     "cat > /srv/lab/queue_metrics.sh <<'EOF'\n"
     "echo '# HELP lab_queue_files Jobs waiting in each queue directory.'\n"
     "echo '# TYPE lab_queue_files gauge'\n"
     "for d in /srv/queue/*/; do\n"
     "  q=$(basename \"$d\")\n"
     "  n=$(find \"$d\" -maxdepth 1 -type f | wc -l)\n"
     "  echo \"lab_queue_files{queue=\\\"$q\\\"} $n\"\n"
     "done\n"
     "EOF\n"
     "bash /srv/lab/queue_metrics.sh\n\n"
     "# node_exporter 의 textfile 수집기를 쓰면 cron 으로 이 출력을 /var/lib/node_exporter/textfile/queue.prom 같은 곳에 저장해 두기만 하면 된다.\n"
     "# 쓰는 중인 파일을 읽지 않도록 임시 파일에 쓴 뒤 mv 로 바꿔 넣는다",
     S3,
     [chk('스크립트가 HELP·TYPE 이 있는 텍스트 형식을 출력한다', run('queue', 'format')),
      chk('큐 폴더마다 지금 파일 수가 나온다', run('queue', 'count'))])

# 4
b.nt('trace 가 끊기는 서비스 찾기',
     '서비스 네 개가 `gateway(9001) → order(9002) → payment(9003) → ledger(9004)` 차례로 서로를 부릅니다. 각 서비스는 요청을 받을 때 span 을 `/srv/lab/spans.log` 에 JSON 한 줄로 남깁니다(`trace`, `span`, `parent`). '
     '요청에 `traceparent` 헤더가 있으면 그 trace 를 이어 쓰고, 없으면 새 trace 를 시작합니다(`parent` 가 빈 값). 배경에서 다른 요청도 계속 들어옵니다.\n\n'
     '그런데 trace 화면에서 결제 요청 하나가 두 조각으로 보입니다. 어느 서비스가 **다음 서비스를 부를 때 `traceparent` 를 넘기지 않는지** 찾아 그 서비스 이름을 `/tmp/broken.txt` 에 쓰세요.\n\n'
     '`traceparent` 모양: `00-<trace id 16진수 32자리>-<부른 쪽 span id 16진수 16자리>-01`',
     '내가 정한 trace id 를 헤더에 실어 `curl -H "traceparent: ..." 127.0.0.1:9001/checkout` 으로 보낸 뒤 그 id 로 로그를 grep 하세요. 16진수 32자리는 `od -An -N16 -tx1 /dev/urandom | tr -d \' \\n\'` 로 만들 수 있습니다(무작위 16바이트를 16진수로).',
     "t=$(od -An -N16 -tx1 /dev/urandom | tr -d ' \\n')\n"
     "curl -s -H \"traceparent: 00-$t-00f067aa0ba902b7-01\" 127.0.0.1:9001/checkout\n"
     "grep \"$t\" /srv/lab/spans.log\n"
     "# 이 trace 에 마지막으로 남은 서비스가 다음 서비스에 헤더를 넘기지 않은 곳이다\n"
     "grep \"$t\" /srv/lab/spans.log | tail -n 1 | sed 's/.*\"service\": \"\\([a-z]*\\)\".*/\\1/' > /tmp/broken.txt\n"
     "cat /tmp/broken.txt\n\n"
     "# 그 다음 서비스부터는 parent 가 빈 새 trace 로 남는다. 서비스마다 같은 계측 라이브러리를 쓰고, 직접 만든 HTTP 클라이언트·메시지 큐·스레드 풀을 건널 때\n"
     "# 헤더(또는 메시지 속성)에 컨텍스트를 실어 넘기는지 확인한다",
     S4,
     [chk('/tmp/broken.txt 에 서비스 이름을 썼다', '[ -s /tmp/broken.txt ]'),
      chk('헤더를 넘기지 않는 서비스다', run('exact', '/tmp/broken.txt'))])

# 5
b.nt('병렬 호출 가운데 전체 응답을 늦추는 호출 찾기',
     '`/srv/lab/trace.jsonl` 은 느렸던 결제 요청 하나의 trace 입니다. span 이 한 줄에 하나씩 섞여 있습니다(`span`, `parent`, `service`, `start_ms`(요청 시작부터 몇 ms 뒤에 시작), `dur_ms`).\n\n'
     '`gateway` 는 `auth` 를 부른 뒤, `inventory`·`pricing`·`recommend` 세 곳을 **동시에** 부르고, 세 곳이 **모두 끝나야** `payment` 를 부릅니다.\n\n'
     '세 병렬 호출 가운데 한 곳의 응답을 30ms 빠르게 만들 수 있다면 어느 곳을 고르겠습니까? 그 서비스 이름과, 그렇게 했을 때 **전체 응답이 줄어드는 ms** 를 `서비스 ms` 꼴로 `/tmp/critical.txt` 에 쓰세요(예: `pricing 12`).',
     '병렬 구간은 가장 늦게 **끝나는** 호출(start_ms + dur_ms)을 기다립니다. 그 호출을 30ms 줄여도 두 번째로 늦게 끝나는 호출보다 일찍 끝날 수는 없습니다.',
     "cat /srv/lab/trace.jsonl\n"
     "# 병렬 세 호출의 끝나는 시각(start_ms + dur_ms)을 뽑아 늦게 끝나는 순서로 본다\n"
     "awk '/\"service\": \"(inventory|pricing|recommend)\"/ { match($0, /\"service\": \"[a-z]+\"/); s = substr($0, RSTART + 12, RLENGTH - 13)\n"
     "  match($0, /\"start_ms\": [0-9]+/); st = substr($0, RSTART + 12, RLENGTH - 12); match($0, /\"dur_ms\": [0-9]+/); d = substr($0, RSTART + 10, RLENGTH - 10); print st + d, s }' /srv/lab/trace.jsonl | sort -n > /tmp/ends.txt\n"
     "cat /tmp/ends.txt\n"
     "tail -n 2 /tmp/ends.txt | awk 'NR == 1 { a = $1 } NR == 2 { d = $1 - a; if (d > 30) d = 30; print $2, d }' > /tmp/critical.txt\n"
     "cat /tmp/critical.txt\n\n"
     "# 끝에서 끝까지 이어지는 가장 긴 경로(임계 경로)에 있는 span 만 전체 시간을 바꾼다. 병렬로 기다리는 나머지는 줄여도 전체가 그대로다.\n"
     "# 자기 시간(dur 에서 자식 시간을 뺀 값)이 큰 곳과 임계 경로 위의 곳은 다를 수 있으니 둘 다 본다",
     S5,
     [chk('/tmp/critical.txt 에 서비스와 ms 를 썼다', '[ "$(grep -c . /tmp/critical.txt 2>/dev/null)" = 1 ]'),
      chk('고른 서비스와 줄어드는 시간이 맞다', run('exact', '/tmp/critical.txt'))])

b.choice('서버 여러 대의 p95 를 합치기',
         '같은 API 서버 10대가 응답 시간을 내보냅니다. 10대 전체 요청의 p95 를 구하려 합니다. 어떻게 해야 맞는 값이 나오나요?',
         '분위수 값 자체는 더하거나 평균낼 수 있는 값인지 생각해 보세요.',
         ['서버들의 버킷 수를 먼저 더한 뒤 분위수를 계산한다', '서버마다 낸 p95 값들을 더해 서버 수로 나눈다', '서버마다 낸 p95 값들 가운데 가장 큰 값을 쓴다', '서버마다 낸 p95 값들을 요청 수로 가중 평균한다'], 0,
         '분위수는 정렬한 순위에서 나오는 값이라 서버별 p95 를 평균·최댓값·가중 평균으로 합쳐도 전체의 p95 가 되지 않습니다. 히스토그램의 버킷은 "이 시간 이하인 요청 수" 라서 서버끼리 더할 수 있고, 더한 버킷으로 계산하면 전체의 분위수가 나옵니다(`histogram_quantile(0.95, sum by (le) (rate(..._bucket[5m])))`). 서버 안에서 분위수를 미리 계산해 내보내는 summary 는 이렇게 합칠 수 없습니다.')

b.fill('히스토그램으로 p90 구하는 PromQL',
       '1번에서 손으로 한 계산을 Prometheus 에 맡기려 합니다. 서버들을 합친 최근 5분의 p90 을 구하도록 빈칸을 고르세요.',
       '버킷끼리 더할 때 남겨야 하는 레이블과, 누적 버킷 시계열의 이름 끝을 생각해 보세요.',
       'histogram_quantile(0.9, sum by ({0}) (rate(shop_request_duration_seconds_{1}[5m])))',
       ['le', 'instance', 'bucket', 'count', 'sum'], [0, 2],
       '`histogram_quantile` 은 `le` 레이블로 버킷 경계를 압니다. 그래서 서버들을 합칠 때 `sum by (le)` 로 `le` 만 남깁니다(`instance` 만 남기면 경계 정보가 사라집니다). 누적 버킷 시계열은 `_bucket` 으로 끝나고, `_count`·`_sum` 은 전체 개수와 합계라 평균(`_sum / _count`)을 낼 때 씁니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''curl -s 127.0.0.1:8000/metrics | grep shop_request_duration_seconds_bucket

# 순위 = 전체 240 × 0.9 = 216
# 누적 값이 처음으로 216 이상이 되는 버킷은 le="0.2"(240개)이고, 바로 앞 버킷은 0.1(188개)이다
python3 -c 'print(0.1 + (0.2 - 0.1) * (216 - 188) / (240 - 188))'
echo 0.154 > /tmp/p90.txt

# PromQL 이면 histogram_quantile(0.9, sum by (le) (rate(shop_request_duration_seconds_bucket[5m]))) 이다.
# 버킷 안을 고르게 나눈다고 가정하므로 버킷 경계가 성길수록 실제 값과 멀어진다. 목표 값(예: 0.2초) 근처에 경계를 두는 이유다''',
    2: EX + '''cat /srv/lab/scrapes.txt

# 값이 뚝 떨어진 곳마다 재시작이다. 재시작 직전 값(54310 + 1032)까지는 그대로 처리한 수이고, 그 뒤는 0 부터 다시 셌다.
# 재시작 직전 값들과 마지막 값(562)을 더하고, 기록을 시작할 때 이미 있던 첫 값(53451)을 뺀다
echo $((54310 + 1032 + 562 - 53451)) > /tmp/increase.txt
cat /tmp/increase.txt

# 카운터는 줄지 않는다는 약속이 있어서 Prometheus 는 값이 줄면 재시작으로 보고 보정한다. 그래서 _total 에는 rate()·increase() 를 쓰고,
# 게이지(줄 수 있는 값)에 rate() 를 쓰면 줄어든 순간마다 엉뚱한 증가가 생긴다''',
    4: EX + '''# 알아보기 쉬운 trace id 를 직접 정해 요청을 하나 보낸다
curl -s -H "traceparent: 00-0af7651916cd43dd8448eb211c80319c-00f067aa0ba902b7-01" 127.0.0.1:9001/checkout

# 이 trace id 로 남은 줄을 본다. gateway → order → payment → ledger 가운데 어디까지 이어졌는지 센다
grep 0af7651916cd43dd8448eb211c80319c /srv/lab/spans.log

# 마지막으로 남은 서비스가 다음 서비스에 헤더를 넘기지 않은 곳이다
echo gateway > /tmp/broken.txt

# 그 다음 서비스부터는 parent 가 빈 새 trace 로 남는다. 서비스마다 같은 계측 라이브러리를 쓰고, 직접 만든 HTTP 클라이언트·메시지 큐·스레드 풀을 건널 때
# 헤더(또는 메시지 속성)에 컨텍스트를 실어 넘기는지 확인한다''',
    5: EX + '''# 병렬로 부른 세 곳의 줄에서 start_ms + dur_ms 로 끝나는 시각을 구한다
grep -E 'inventory|pricing|recommend' /srv/lab/trace.jsonl | cut -d, -f4,6,7
echo "inventory $((15 + 192))  pricing $((16 + 132))  recommend $((17 + 116))"

# payment 는 가장 늦게 끝나는 inventory(207ms)를 기다린다. 30ms 를 줄여도
# 두 번째로 늦은 곳(148ms)보다 빨라질 수는 없으니, 둘의 차이와 30 가운데 작은 값만 줄어든다
echo "inventory 30" > /tmp/critical.txt

# 끝에서 끝까지 이어지는 가장 긴 경로(임계 경로)에 있는 span 만 전체 시간을 바꾼다. 병렬로 기다리는 나머지는 줄여도 전체가 그대로다.
# 자기 시간(dur 에서 자식 시간을 뺀 값)이 큰 곳과 임계 경로 위의 곳은 다를 수 있으니 둘 다 본다''',
})

if __name__ == '__main__':
    preview(b)
