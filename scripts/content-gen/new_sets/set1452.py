import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1452: 관측 단원 144(관측 기초) 손연습 — 세트 1231 뒤에 둔다(57 개념 → 1215·1231 손연습 다음의 기초 손연습 3번째).
# 근거: 2026-12-17 관측 분야 새 세트 지시. 단원 144 의 실습은 1215(히스토그램 분위수·재시작 카운터·큐 gauge 내보내기·trace)와 1231(분산 추적)뿐이고,
#   /metrics 텍스트를 '종류별로' 읽기, _sum/_count 로 평균 내기, 구조화 로그를 필드로 거르기, 앱에 카운터 붙이기 같은 가장 기초 손연습이 없다.
# 샌드박스 linux: Prometheus 바이너리는 없다. python3 표준 라이브러리로 만든 작은 exporter 와 앱을 실제로 띄우고 curl·awk·python3 로 다룬다.
# 비교한 세트: 90:5(counter·gauge 개념 퀴즈), 90:7(텍스트에서 5xx 합계), 90:8(user_id 값 개수 = 카디널리티), 1052(HAProxy /metrics: 열기·5xx·오류 비율·두 번 긁어 초당 요청 수·느린 서버),
#   1215:1·6(히스토그램 분위수), 1215:2(재시작 카운터), 1215:3(큐 폴더를 gauge 로 내보내는 스크립트, textfile 은 주석으로만), 1219:1·3(request_id 로 따라가기, 서비스별 바이트),
#   1119:3(데이터 없음 알림 — 시스템 설계), 708:7(읽는 쪽이 반쯤 쓴 파일을 보지 않게 바꿔치기 — 리눅스. 여기서는 채점하지 않고 풀이 주석으로만).
#   새 각도: TYPE 줄로 family 와 종류·샘플 수 세기(히스토그램·요약의 _bucket/_sum/_count/quantile 이 한 family), 두 번 긁은 _sum/_count 차이로 '최근' 평균 지연(누적 평균과 다름),
#   JSON 로그를 문자열 grep 이 아니라 필드 값으로 거르기, 진짜 python 앱에 경로별 counter 붙이기(경로 값 묶기), 성공했을 때만 쓰는 마지막 성공 시각 gauge(textfile 수집기).
# 값은 실행마다 무작위이고 정답은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다). 채점은 dash 에서 python3 로 돈다.


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


CHK = r'''import json, os, re, socket, subprocess, sys, time, urllib.request, urllib.error
def fail(msg): print(msg); sys.exit(1)
def ans(): return json.load(open('/var/tmp/.lab_answer.json'))
def lines(path):
    if not os.path.exists(path): fail(path + ' 이 없습니다')
    return [l.strip() for l in open(path) if l.strip()]

def t_rows(path):
    v = [tuple(l.split()) for l in lines(path)]
    if len(v) != len(set(v)): fail('같은 줄이 두 번 있습니다')
    if set(v) != set(tuple(x) for x in ans()['rows']): fail('목록이 다릅니다')

def t_set(path):
    v = lines(path)
    if len(v) != len(set(v)) or set(v) != set(ans()['answer']): fail('목록이 다릅니다')

def t_avg(path):
    v = lines(path)
    if len(v) != 1: fail('숫자 하나만 쓰세요')
    try: x = float(v[0])
    except ValueError: fail('숫자가 아닙니다: ' + v[0])
    want = ans()['avg_ms']
    if abs(x - want) > want * 0.15: fail('최근 구간의 평균 지연(ms)과 다릅니다')

def wait_port(port, up=True, t=6):
    for i in range(int(t * 10)):
        try:
            socket.create_connection(('127.0.0.1', port), 0.3).close()
            if up: return True
        except OSError:
            if not up: return True
        time.sleep(0.1)
    return False

def get(path):
    try:
        r = urllib.request.urlopen('http://127.0.0.1:8000' + path, timeout=3); return r.status, r.read().decode()
    except urllib.error.HTTPError as e: return e.code, e.read().decode()

def parse(text):
    out = {}
    for l in text.splitlines():
        m = re.match(r'^app_http_requests_total\{(.*)\}\s+(\S+)\s*$', l)
        if m:
            lb = dict(re.findall(r'(\w+)="([^"]*)"', m.group(1)))
            try: v = float(m.group(2))
            except ValueError: fail('값이 숫자가 아닙니다: ' + l)
            out[(lb.get('path'), lb.get('code'))] = v
    return out

def kill_port(port):
    # 어떻게 띄웠든 8000 을 듣고 있는 프로세스를 /proc 에서 찾아 끈다
    inodes = set()
    for f in ('/proc/net/tcp', '/proc/net/tcp6'):
        try:
            for l in open(f).read().splitlines()[1:]:
                c = l.split()
                if c[3] == '0A' and int(c[1].rsplit(':', 1)[1], 16) == port: inodes.add(c[9])
        except OSError: pass
    if not inodes: return
    for pid in os.listdir('/proc'):
        if not pid.isdigit() or int(pid) == os.getpid(): continue
        try:
            for fd in os.listdir('/proc/%s/fd' % pid):
                try: t = os.readlink('/proc/%s/fd/%s' % (pid, fd))
                except OSError: continue
                if t.startswith('socket:[') and t[8:-1] in inodes:
                    os.kill(int(pid), 15); break
        except OSError: pass

def t_app(mode):
    if not os.path.exists('/srv/lab/app.py'): fail('/srv/lab/app.py 가 없습니다')
    subprocess.run(['pkill', '-f', '^python3 /srv/lab/app.py'])
    kill_port(8000)
    if not wait_port(8000, up=False, t=4): fail('8000 포트를 쓰는 프로세스가 멈추지 않습니다. 앱은 python3 /srv/lab/app.py 꼴로 띄우세요')
    subprocess.Popen(['python3', '/srv/lab/app.py'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    if not wait_port(8000): fail('앱이 8000 에서 뜨지 않습니다 (python3 /srv/lab/app.py 를 직접 실행해 오류를 보세요)')
    import random
    plan = [('/items', '/items', '200'), ('/items?page=2', '/items', '200'), ('/pay', '/pay', '502'), ('/healthz', '/healthz', '200'),
            ('/nope', 'other', '404'), ('/items/42', 'other', '404'), ('/admin?x=1', 'other', '404')]
    want = {}
    for i in range(random.randint(12, 20)):
        p, lp, c = random.choice(plan)
        code, body = get(p)
        if str(code) != c: fail('%s 의 응답 코드가 %s 가 아니라 %s 입니다 (원래 동작이 바뀌었습니다)' % (p, c, code))
        want[(lp, c)] = want.get((lp, c), 0) + 1
    if mode == 'routes':
        for p, c, b in (('/items', 200, 'items'), ('/pay', 502, 'payment gateway'), ('/healthz', 200, 'ok')):
            code, body = get(p)
            if code != c or b not in body: fail(p + ' 의 응답이 원래와 다릅니다')
        return
    code, text = get('/metrics')
    if code != 200: fail('/metrics 가 200 을 주지 않습니다')
    if mode == 'type':
        if not re.search(r'(?m)^# HELP app_http_requests_total \S', text): fail('# HELP app_http_requests_total 설명 줄이 없습니다')
        if not re.search(r'(?m)^# TYPE app_http_requests_total counter\s*$', text): fail('# TYPE app_http_requests_total counter 줄이 없습니다')
        return
    got = {k: v for k, v in parse(text).items() if v != 0}
    if got != {k: float(v) for k, v in want.items()}: fail('보낸 요청 수와 메트릭 값이 다릅니다. 보낸 것: %s / 메트릭: %s' % (sorted(want.items()), sorted(got.items())))
    code, text2 = get('/metrics')
    if {k: v for k, v in parse(text2).items() if v != 0} != got: fail('/metrics 요청까지 세고 있습니다')

# ---------- 5 마지막 성공 시각
PROM = '/var/lib/node_exporter/textfile/backup.prom'
def read_ts():
    if not os.path.exists(PROM): fail(PROM + ' 이 없습니다')
    t = open(PROM).read()
    if not re.search(r'(?m)^# HELP backup_last_success_timestamp_seconds \S', t): fail('# HELP 줄이 없습니다')
    if not re.search(r'(?m)^# TYPE backup_last_success_timestamp_seconds gauge\s*$', t): fail('# TYPE ... gauge 줄이 없습니다')
    v = re.findall(r'(?m)^backup_last_success_timestamp_seconds\s+(\S+)\s*$', t)
    if len(v) != 1: fail('값 줄이 하나 있어야 합니다')
    try: return float(v[0])
    except ValueError: fail('값이 숫자가 아닙니다')
def run_backup(env):
    os.chmod('/srv/lab/backup.sh', 0o755)
    e = dict(os.environ); e.update(env)
    return subprocess.run(['/srv/lab/backup.sh'], env=e, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10).returncode
def t_backup(mode):
    if mode == 'ok':
        n0 = len(os.listdir('/srv/backup')) if os.path.isdir('/srv/backup') else 0
        if run_backup({}) != 0: fail('백업이 성공해야 할 때 backup.sh 가 실패합니다')
        if len(os.listdir('/srv/backup')) <= n0: fail('백업 파일이 새로 생기지 않았습니다')
        if abs(read_ts() - time.time()) > 5: fail('값이 지금 시각(유닉스 초)이 아닙니다')
        others = [f for f in os.listdir(os.path.dirname(PROM)) if f.endswith('.prom') and f not in ('backup.prom', 'node_role.prom')]
        if others: fail('textfile 폴더에 다른 .prom 파일이 남아 있습니다: ' + ' '.join(others))
    else:
        old = int(time.time()) - 90000
        open(PROM, 'w').write('# HELP backup_last_success_timestamp_seconds Unix time of the last successful backup.\n# TYPE backup_last_success_timestamp_seconds gauge\nbackup_last_success_timestamp_seconds %d\n' % old)
        rc = run_backup({'DATA_DIR': '/srv/no-such-dir'})
        if rc == 0: fail('백업이 실패했는데 backup.sh 가 0 으로 끝납니다')
        if read_ts() != old: fail('백업이 실패했는데 마지막 성공 시각이 바뀌었습니다')
        run_backup({})

if __name__ == '__main__':
    t = sys.argv[1]; m = sys.argv[2] if len(sys.argv) > 2 else ''
    {'rows': t_rows, 'set': t_set, 'avg': t_avg, 'app': t_app, 'backup': t_backup}[t](m)
'''

PREP = ("cd /; pkill -f '^python3 /srv/lab/' 2>/dev/null; rm -rf /srv/lab /srv/data /srv/backup /var/log/shop /var/lib/node_exporter /tmp/*.txt /var/tmp/.lab_*; mkdir -p /srv/lab; "
        + put('/var/tmp/.lab_chk.py', CHK))


def setup(py):
    return PREP + ' && ' + put('/var/tmp/.s.py', py) + ' && python3 /var/tmp/.s.py; rc=$?; rm -f /var/tmp/.s.py; exit $rc'


def run(task, arg=''):
    return f'python3 /var/tmp/.lab_chk.py {task} {arg}'.strip()


# 정적인 텍스트를 /metrics 로 내주는 작은 exporter (1번)
STATIC = r'''import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
port, path = int(sys.argv[1]), sys.argv[2]
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path != '/metrics':
            self.send_response(404); self.end_headers(); return
        b = open(path, 'rb').read()
        self.send_response(200); self.send_header('Content-Type', 'text/plain; version=0.0.4'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
ThreadingHTTPServer(('127.0.0.1', port), H).serve_forever()
'''

START = r'''
def start(args, port):
    import socket, subprocess, time
    subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    for i in range(60):
        try: socket.create_connection(('127.0.0.1', port), 1).close(); return
        except OSError: time.sleep(0.1)
    raise SystemExit('port %d did not open' % port)
'''

# ---------- 1 family 와 종류
S1 = setup(START + r'''import base64, json, random
open('/srv/lab/exporter.py', 'w').write(base64.b64decode('STATICB64').decode())
def lbl(d): return '{' + ','.join('%s="%s"' % kv for kv in d) + '}' if d else ''
fam = []
combos = random.sample([(m, c) for m in ('GET', 'POST', 'PUT', 'DELETE') for c in ('200', '201', '400', '404', '500', '503')], random.randint(5, 11))
fam.append(('shop_orders_total', 'counter', 'Orders received by the shop API.', ['shop_orders_total%s %d' % (lbl([('method', m), ('code', c)]), random.randint(1, 90000)) for m, c in combos]))
stores = random.sample(['seoul', 'busan', 'incheon', 'daegu', 'gwangju', 'daejeon', 'ulsan'], random.randint(3, 6))
fam.append(('shop_cart_items', 'gauge', 'Items sitting in carts right now.', ['shop_cart_items{store="%s"} %d' % (s, random.randint(0, 400)) for s in stores]))
routes = random.sample(['/api/search', '/api/cart', '/api/pay', '/api/items', '/api/login'], random.randint(2, 4))
les = sorted(random.sample(['0.005', '0.01', '0.025', '0.05', '0.1', '0.25', '0.5', '1', '2.5', '5', '10'], random.randint(4, 7)), key=float) + ['+Inf']
hl = []
for r in routes:
    c = 0
    for le in les:
        c += random.randint(0, 500); hl.append('shop_request_duration_seconds_bucket{route="%s",le="%s"} %d' % (r, le, c))
    hl.append('shop_request_duration_seconds_sum{route="%s"} %.3f' % (r, c * random.uniform(0.05, 0.3)))
    hl.append('shop_request_duration_seconds_count{route="%s"} %d' % (r, c))
fam.append(('shop_request_duration_seconds', 'histogram', 'Time spent answering HTTP requests.', hl))
sl = []
for p in random.sample(['card', 'bank', 'point', 'mobile'], random.randint(1, 3)):
    for q in ('0.5', '0.9', '0.99'): sl.append('shop_payment_seconds{provider="%s",quantile="%s"} %.3f' % (p, q, random.uniform(0.1, 3)))
    n = random.randint(100, 9000); sl.append('shop_payment_seconds_sum{provider="%s"} %.2f' % (p, n * random.uniform(0.2, 1.5))); sl.append('shop_payment_seconds_count{provider="%s"} %d' % (p, n))
fam.append(('shop_payment_seconds', 'summary', 'Time the payment provider took to answer.', sl))
fam.append(('shop_login_failures_total', 'counter', 'Failed logins since start.', ['shop_login_failures_total %d' % random.randint(0, 999)]))
fam.append(('process_start_time_seconds', 'gauge', 'Start time of the process since unix epoch in seconds.', ['process_start_time_seconds %d' % (1797300000 + random.randint(0, 99999))]))
random.shuffle(fam)
txt = ''.join('# HELP %s %s\n# TYPE %s %s\n' % (n, h, n, t) + '\n'.join(ls) + '\n' for n, t, h, ls in fam)
open('/var/tmp/.lab_m1.prom', 'w').write(txt)
json.dump({'rows': [[n, t, str(len(ls))] for n, t, h, ls in fam]}, open('/var/tmp/.lab_answer.json', 'w'))
start(['python3', '/srv/lab/exporter.py', '9200', '/var/tmp/.lab_m1.prom'], 9200)
'''.replace('STATICB64', base64.b64encode(STATIC.encode()).decode()))

# ---------- 2 _sum/_count 로 최근 평균
LIVE = r'''import random, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
X, Y, Z = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3])
LES = [0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5]
lock = threading.Lock()
st = {}
for route, past, now in (('/api/search', Y, X), ('/api/items', Z, Z)):
    n = random.randint(50000, 70000)
    st[route] = {'b': [n if le >= past * 1.2 else 0 for le in LES], 'sum': n * past, 'count': n, 'lat': now}
def tick():
    while True:
        time.sleep(0.1)
        with lock:
            for s in st.values():
                for i in range(random.randint(2, 5)):
                    v = random.uniform(0.85, 1.15) * s['lat']
                    s['sum'] += v; s['count'] += 1
                    for k, le in enumerate(LES):
                        if v <= le: s['b'][k] += 1
threading.Thread(target=tick, daemon=True).start()
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path != '/metrics':
            self.send_response(404); self.end_headers(); return
        out = ['# HELP api_request_duration_seconds Time spent answering API requests, in seconds.', '# TYPE api_request_duration_seconds histogram']
        with lock:
            for r, s in st.items():
                for le, c in zip(LES, s['b']): out.append('api_request_duration_seconds_bucket{route="%s",le="%s"} %d' % (r, le, c))
                out.append('api_request_duration_seconds_bucket{route="%s",le="+Inf"} %d' % (r, s['count']))
                out.append('api_request_duration_seconds_sum{route="%s"} %.6f' % (r, s['sum']))
                out.append('api_request_duration_seconds_count{route="%s"} %d' % (r, s['count']))
        b = ('\n'.join(out) + '\n').encode()
        self.send_response(200); self.send_header('Content-Type', 'text/plain; version=0.0.4'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
ThreadingHTTPServer(('127.0.0.1', 9200), H).serve_forever()
'''
S2 = setup(START + r'''import base64, json, random
open('/srv/lab/api_exporter.py', 'w').write(base64.b64decode('LIVEB64').decode())
X = round(random.uniform(0.04, 0.12), 3); Y = round(random.uniform(0.6, 0.9), 3); Z = round(X * random.uniform(2.5, 4), 3)
json.dump({'avg_ms': X * 1000}, open('/var/tmp/.lab_answer.json', 'w'))
start(['python3', '/srv/lab/api_exporter.py', str(X), str(Y), str(Z)], 9200)
'''.replace('LIVEB64', base64.b64encode(LIVE.encode()).decode()))

# ---------- 3 JSON 로그 거르기
S3 = setup(r'''import json, os, random
os.makedirs('/var/log/shop')
svcs = ['checkout', 'search', 'cart', 'auth']
routes = {'checkout': ['/checkout', '/checkout/confirm'], 'search': ['/search'], 'cart': ['/cart', '/cart/add'], 'auth': ['/login']}
used = set()
def rid():
    while True:
        r = 'req-%06x' % random.randint(0, 0xffffff)
        if r not in used: used.add(r); return r
def mk(svc, status, dur, msg):
    return {'ts': None, 'level': 'error' if status >= 500 else 'warn' if status >= 400 else 'info', 'service': svc, 'route': random.choice(routes[svc]),
            'status': status, 'duration_ms': dur, 'request_id': rid(), 'msg': msg}
recs, ans = [], []
for i in range(random.randint(300, 420)):
    s = random.choice(svcs)
    recs.append(mk(s, random.choice([200, 200, 200, 201, 204, 400, 404]), random.randint(3, 900), 'ok' if random.random() < 0.7 else 'handled'))
for i in range(random.randint(4, 8)):
    r = mk('checkout', random.choice([500, 502, 503, 504]), random.randint(1000, 9000), random.choice(['payment gateway timeout', 'upstream reset', 'stock lock wait']))
    recs.append(r); ans.append(r['request_id'])
recs.append(mk('checkout', 503, 999, 'payment gateway timeout'))
recs.append(mk('checkout', 500, random.randint(10, 400), 'nil pointer in coupon'))
recs.append(mk('checkout', 404, random.randint(1200, 3000), 'upstream said {"status":503,"duration_ms":2400}'))
recs.append(mk('checkout', 200, random.randint(1500, 4000), 'retried after "status": 502 from bank'))
recs.append(mk('search', 502, random.randint(1500, 4000), 'checkout service call failed'))
recs.append(mk('cart', 503, random.randint(1500, 4000), 'calling checkout timed out'))
random.shuffle(recs)
t = 1797296400 + random.randint(0, 3000)
out = []
for r in recs:
    t += random.uniform(0.05, 3)
    s = int(t); r['ts'] = '2026-12-15T%02d:%02d:%02d.%03dZ' % ((s // 3600) % 24, (s // 60) % 60, s % 60, int((t - s) * 1000))
    keys = list(r); random.shuffle(keys)
    sep = random.choice([(',', ':'), (', ', ': ')])
    out.append(json.dumps({k: r[k] for k in keys}, separators=sep))
open('/var/log/shop/app.jsonl', 'w').write('\n'.join(out) + '\n')
json.dump({'answer': ans}, open('/var/tmp/.lab_answer.json', 'w'))
''')

# ---------- 4 앱에 counter 붙이기
APP = r'''from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, code, body):
        b = body.encode()
        self.send_response(code)
        self.send_header('Content-Type', 'text/plain')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        path = self.path.split('?', 1)[0]
        if path == '/items':
            self.reply(200, 'items: apple, pear, plum\n')
        elif path == '/pay':
            self.reply(502, 'payment gateway is down\n')
        elif path == '/healthz':
            self.reply(200, 'ok\n')
        else:
            self.reply(404, 'not found\n')


ThreadingHTTPServer(('127.0.0.1', 8000), H).serve_forever()
'''
S4 = setup(START + r'''import base64
open('/srv/lab/app.py', 'w').write(base64.b64decode('APPB64').decode())
start(['python3', '/srv/lab/app.py'], 8000)
'''.replace('APPB64', base64.b64encode(APP.encode()).decode()))

APP_SOL = r'''import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

KNOWN = ('/items', '/pay', '/healthz')
COUNTS = {}
LOCK = threading.Lock()


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, code, body, path):
        if path != '/metrics':
            key = (path if path in KNOWN else 'other', str(code))
            with LOCK:
                COUNTS[key] = COUNTS.get(key, 0) + 1
        b = body.encode()
        self.send_response(code)
        self.send_header('Content-Type', 'text/plain')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def metrics(self):
        out = ['# HELP app_http_requests_total HTTP requests handled, by path and status code.',
               '# TYPE app_http_requests_total counter']
        with LOCK:
            for (p, c), n in sorted(COUNTS.items()):
                out.append('app_http_requests_total{path="%s",code="%s"} %d' % (p, c, n))
        return '\n'.join(out) + '\n'

    def do_GET(self):
        path = self.path.split('?', 1)[0]
        if path == '/items':
            self.reply(200, 'items: apple, pear, plum\n', path)
        elif path == '/pay':
            self.reply(502, 'payment gateway is down\n', path)
        elif path == '/healthz':
            self.reply(200, 'ok\n', path)
        elif path == '/metrics':
            self.reply(200, self.metrics(), path)
        else:
            self.reply(404, 'not found\n', path)


ThreadingHTTPServer(('127.0.0.1', 8000), H).serve_forever()
'''

# ---------- 5 마지막 성공 시각
BACKUP = '''#!/bin/sh
# 매일 새벽 cron 이 돌리는 백업. 성공하면 0, 실패하면 0 이 아닌 값으로 끝난다
set -e
DATA_DIR=${DATA_DIR:-/srv/data}
mkdir -p /srv/backup
tar czf /srv/backup/data-$(date +%Y%m%d%H%M%S)-$$.tgz -C "$DATA_DIR" .
echo "backup done: $DATA_DIR"
'''
S5 = setup(r'''import base64, os, random
os.makedirs('/srv/data'); os.makedirs('/var/lib/node_exporter/textfile')
for i in range(random.randint(3, 6)): open('/srv/data/orders-%d.csv' % i, 'w').write('id,amount\n' + ''.join('%d,%d\n' % (k, random.randint(1, 900)) for k in range(50)))
open('/srv/lab/backup.sh', 'w').write(base64.b64decode('BKB64').decode()); os.chmod('/srv/lab/backup.sh', 0o755)
open('/var/lib/node_exporter/textfile/node_role.prom', 'w').write('# HELP node_role Role of this node.\n# TYPE node_role gauge\nnode_role{role="backup"} 1\n')
'''.replace('BKB64', base64.b64encode(BACKUP.encode()).decode()))

b = SetBuilder(1452, '관측 기초 손으로 2: /metrics 를 종류별로 읽기, _sum 과 _count 로 최근 평균, JSON 로그를 필드로 거르기, 내 앱에 카운터 붙이기, 마지막 성공 시각 남기기',
               '진짜로 돌아가는 작은 exporter 와 앱으로 관측의 기초를 손으로 해 봅니다. /metrics 텍스트에서 HELP·TYPE 을 읽어 counter·gauge·histogram·summary 를 가르고, 히스토그램을 두 번 긁어 '
               '최근 구간의 평균 지연을 계산하고, JSON 로그를 글자가 아니라 필드 값으로 거르고, python 앱에 경로별 요청 카운터를 직접 붙이고, 백업이 성공했을 때만 마지막 성공 시각을 남깁니다. '
               'Prometheus 는 이 환경에 없어서 curl 로 직접 긁습니다.',
               'linux', '관측', 144, 1452, '📏',
               [{"title": "Prometheus 텍스트 형식", "url": "https://prometheus.io/docs/instrumenting/exposition_formats/"},
                {"title": "Prometheus 메트릭 종류", "url": "https://prometheus.io/docs/concepts/metric_types/"},
                {"title": "메트릭 이름과 레이블 짓기", "url": "https://prometheus.io/docs/practices/naming/"},
                {"title": "node_exporter textfile 수집기", "url": "https://github.com/prometheus/node_exporter#textfile-collector"}], 1452)
b.use_case = '앱이 내놓는 /metrics 와 로그를 직접 읽고, 내 서비스와 배치 작업에 필요한 메트릭을 올바른 종류와 형식으로 붙일 수 있어요.'

M = 'curl -s 127.0.0.1:9200/metrics'

# 1
b.nt('/metrics 를 메트릭 묶음(family)과 종류별로 읽기',
     '`127.0.0.1:9200/metrics` 에서 작은 exporter 가 돌고 있습니다. Prometheus 텍스트 형식에서 `# TYPE 이름 종류` 줄은 **메트릭 묶음(family)** 하나의 이름과 종류(counter, gauge, histogram, summary)를 알려 주고, '
     '그 아래 샘플 줄(주석이 아닌 줄)이 그 묶음의 시계열입니다. histogram 과 summary 는 한 묶음이 `_bucket`, `_sum`, `_count`, `quantile` 처럼 이름이 다른 여러 샘플 줄을 냅니다.\n\n'
     '묶음마다 한 줄씩 `이름 종류 샘플줄수` 를 `/tmp/families.txt` 에 쓰세요(예: `foo_seconds histogram 14`). 순서는 상관없습니다.',
     '`# TYPE` 줄을 만나면 지금 묶음이 바뀝니다. 그 뒤 `#` 로 시작하지 않는 줄을 다음 `# TYPE` 까지 세면 됩니다.',
     f"{M} | head -n 20\n"
     f"{M} | awk '/^# TYPE / {{ f = $3; t[f] = $4; n[f] = 0; next }} /^#/ || NF == 0 {{ next }} {{ n[f]++ }} END {{ for (k in t) print k, t[k], n[k] }}' > /tmp/families.txt\n"
     "cat /tmp/families.txt\n\n"
     "# histogram 하나는 레이블 조합마다 버킷 수 + _sum + _count 줄을, summary 는 quantile 수 + _sum + _count 줄을 낸다. 시계열 수(=메모리)는 묶음 수가 아니라 이 샘플 줄 수로 늘어난다.\n"
     "# counter 는 _total 로 끝나게 짓는 것이 관례이고, gauge 는 늘었다 줄었다 하는 지금 값이라 rate() 를 걸면 안 된다",
     S1,
     [chk('/tmp/families.txt 를 썼다', '[ -s /tmp/families.txt ]'),
      chk('묶음마다 이름·종류·샘플 줄 수가 맞다', run('rows', '/tmp/families.txt'))])

# 2
b.nt('두 번 긁은 _sum 과 _count 로 최근 평균 지연 구하기',
     '`127.0.0.1:9200/metrics` 의 히스토그램 `api_request_duration_seconds` 는 서버가 뜬 뒤의 **누적** 값입니다. 오늘 새벽에 `/api/search` 가 한동안 아주 느렸는데, 지금은 어떤지 알고 싶습니다.\n\n'
     '`/api/search` 경로의 **지금 몇 초 동안의** 평균 응답 시간을 밀리초로 구해 `/tmp/avg_ms.txt` 에 숫자 하나로 쓰세요(소수점이 있어도 됩니다). 15% 안쪽이면 맞습니다.',
     '`_sum` 은 걸린 시간의 합(초), `_count` 는 요청 수입니다. 지금 값끼리 나누면 서버가 뜬 뒤 전체의 평균이 됩니다. 몇 초 사이를 두고 두 번 긁어 **늘어난 만큼끼리** 나누세요.',
     "curl -s 127.0.0.1:9200/metrics | awk '/^api_request_duration_seconds_(sum|count)\\{route=\"\\/api\\/search\"\\}/' > /tmp/a.txt\n"
     "sleep 5\n"
     "curl -s 127.0.0.1:9200/metrics | awk '/^api_request_duration_seconds_(sum|count)\\{route=\"\\/api\\/search\"\\}/' > /tmp/b.txt\n"
     "paste /tmp/a.txt /tmp/b.txt\n"
     "awk '{ v[$1] = $2 } END { for (k in v) if (k ~ /_sum/) s = v[k]; else c = v[k]; print \"누적 평균:\", s / c * 1000, \"ms\" }' /tmp/b.txt\n"
     "awk 'FNR == NR { a[$1] = $2; next } { d = $2 - a[$1]; if ($1 ~ /_sum/) s = d; else c = d } END { printf \"%.1f\\n\", s / c * 1000 }' /tmp/a.txt /tmp/b.txt > /tmp/avg_ms.txt\n"
     "cat /tmp/avg_ms.txt\n\n"
     "# PromQL 이면 rate(api_request_duration_seconds_sum{route=\"/api/search\"}[5m]) / rate(api_request_duration_seconds_count{route=\"/api/search\"}[5m]) 이다.\n"
     "# 누적끼리 나눈 평균은 새벽의 느린 구간이 계속 섞여 지금 상태를 못 보여 준다. 단위도 확인한다(HELP 에 seconds)",
     S2,
     [chk('/tmp/avg_ms.txt 에 숫자 하나를 썼다', '[ "$(grep -c . /tmp/avg_ms.txt 2>/dev/null)" = 1 ]'),
      chk('최근 구간의 평균 지연(밀리초)이다', run('avg', '/tmp/avg_ms.txt'))])

# 3
b.nt('JSON 로그를 글자가 아니라 필드 값으로 거르기',
     '`/var/log/shop/app.jsonl` 은 한 줄이 JSON 하나인 구조화 로그입니다. 필드는 `ts`, `level`, `service`, `route`, `status`(숫자), `duration_ms`(숫자), `request_id`, `msg` 이고, 줄마다 필드 순서와 띄어쓰기가 다릅니다.\n\n'
     '`service` 가 `checkout` 이고, `status` 가 **500 이상**이고, `duration_ms` 가 **1000 이상**인 줄의 `request_id` 를 한 줄에 하나씩 `/tmp/slow_errors.txt` 에 쓰세요.',
     '`msg` 안에도 `"status":503` 이나 `checkout` 같은 글자가 들어 있는 줄이 있습니다. 이 이미지에는 jq 가 없으니 `python3 -c` 로 줄마다 `json.loads` 해서 필드 값을 비교해 보세요.',
     "head -n 3 /var/log/shop/app.jsonl\n"
     "python3 -c '\nimport json, sys\nfor line in open(\"/var/log/shop/app.jsonl\"):\n    r = json.loads(line)\n    if r[\"service\"] == \"checkout\" and r[\"status\"] >= 500 and r[\"duration_ms\"] >= 1000:\n        print(r[\"request_id\"])\n' > /tmp/slow_errors.txt\n"
     "cat /tmp/slow_errors.txt\n\n"
     "# grep '\"status\":5' 같은 글자 찾기는 msg 안의 글자, 필드 순서·띄어쓰기 차이, 999 같은 경계에서 틀린다. 구조화 로그는 필드로 읽는다.\n"
     "# Loki 라면 {app=\"shop\"} | json | service=\"checkout\" and status >= 500 and duration_ms >= 1000 이다",
     S3,
     [chk('/tmp/slow_errors.txt 를 썼다', '[ -s /tmp/slow_errors.txt ]'),
      chk('조건에 맞는 request_id 목록이다', run('set', '/tmp/slow_errors.txt'))])

# 4
b.nt('내 python 앱에 경로별 요청 카운터 붙이기',
     '`/srv/lab/app.py` 는 `127.0.0.1:8000` 에서 도는 작은 웹 앱입니다(`/items` 200, `/pay` 502, `/healthz` 200, 그 밖은 404). 이 앱에 `/metrics` 를 더해 처리한 요청 수를 내보내세요.\n\n'
     '- 메트릭 이름 `app_http_requests_total`, 종류 **counter**. 값 줄보다 먼저 `# HELP` 줄과 `# TYPE` 줄을 씁니다.\n'
     '- 레이블 `path` 와 `code`(응답 코드, 예 `"502"`). `path` 는 `?` 뒤를 뗀 경로이고, `/items`·`/pay`·`/healthz` 가 아닌 경로는 모두 `other` 로 묶습니다(경로를 그대로 넣으면 `/items/1`, `/items/2`… 로 시계열이 끝없이 늘어납니다).\n'
     '- `/metrics` 요청 자체는 세지 않습니다. 원래 경로들의 응답은 그대로 둡니다.\n\n'
     '채점은 8000 포트를 쓰는 프로세스를 끄고 `python3 /srv/lab/app.py` 로 앱을 다시 띄운 뒤 여러 요청을 보내고 `/metrics` 를 읽어 봅니다. 고친 뒤에는 앱을 다시 띄워 직접 확인해 보세요.',
     '요청마다 어떤 값을 키로 세어야 할지 먼저 정하세요. `ThreadingHTTPServer` 는 요청을 여러 스레드로 받으니, 여러 스레드가 동시에 고치는 값은 잠금(`threading.Lock`)이 필요합니다.',
     "cp /srv/lab/app.py /srv/lab/app.py.orig\n"
     "cat > /srv/lab/app.py <<'EOF'\n" + APP_SOL + "EOF\n"
     "pkill -f '^python3 /srv/lab/app.py'; sleep 0.5\n"
     "setsid python3 /srv/lab/app.py </dev/null >/dev/null 2>&1 &\n"
     "sleep 1; curl -s 127.0.0.1:8000/items >/dev/null; curl -s '127.0.0.1:8000/items/7' >/dev/null; curl -s 127.0.0.1:8000/metrics\n\n"
     "# 실제 서비스에서는 prometheus_client 라이브러리의 Counter('app_http_requests', ..., ['path', 'code']) 가 같은 일을 한다(이름에 _total 을 붙여 준다).\n"
     "# 레이블 값은 정해진 몇 가지로 묶는다. 경로·사용자 id 를 그대로 넣으면 시계열 수가 요청 수만큼 늘어난다",
     S4,
     [chk('# HELP 와 # TYPE ... counter 줄이 있다', run('app', 'type')),
      chk('보낸 요청 수와 (path, code) 별 값이 맞고 /metrics 는 세지 않는다', run('app', 'count')),
      chk('원래 경로의 응답은 그대로다', run('app', 'routes'))])

# 5
b.nt('백업이 성공했을 때만 마지막 성공 시각 남기기',
     '`/srv/lab/backup.sh` 는 cron 이 매일 돌리는 백업입니다. 어느 날부터 조용히 실패해도 아무도 몰랐습니다. node_exporter 의 **textfile 수집기**는 `/var/lib/node_exporter/textfile/` 안의 `*.prom` 파일을 읽어 그대로 메트릭으로 내보냅니다.\n\n'
     '`backup.sh` 를 고쳐 **백업이 성공했을 때만** `/var/lib/node_exporter/textfile/backup.prom` 에 다음을 쓰게 하세요. 실패하면 이 파일을 건드리지 않고 0 이 아닌 값으로 끝나야 합니다.\n\n'
     '- `# HELP backup_last_success_timestamp_seconds 설명`\n- `# TYPE backup_last_success_timestamp_seconds gauge`\n- `backup_last_success_timestamp_seconds 지금시각` (유닉스 초)\n\n'
     '채점은 백업을 성공하게 한 번, `DATA_DIR` 을 없는 폴더로 줘서 실패하게 한 번 돌려 봅니다. 같은 폴더의 `node_role.prom` 은 그대로 둡니다.',
     '`date +%s` 는 지금 시각을 유닉스 초로 보여 줍니다.',
     "cat /srv/lab/backup.sh\n"
     "cat >> /srv/lab/backup.sh <<'EOF'\n"
     "D=/var/lib/node_exporter/textfile\n"
     "printf '# HELP backup_last_success_timestamp_seconds Unix time of the last successful backup.\\n# TYPE backup_last_success_timestamp_seconds gauge\\nbackup_last_success_timestamp_seconds %s\\n' \"$(date +%s)\" > $D/.backup.prom.tmp\n"
     "mv $D/.backup.prom.tmp $D/backup.prom\n"
     "EOF\n"
     "/srv/lab/backup.sh && cat /var/lib/node_exporter/textfile/backup.prom\n"
     "DATA_DIR=/nope /srv/lab/backup.sh; echo \"exit=$?\"\n\n"
     "# 알림은 time() - backup_last_success_timestamp_seconds > 26*3600 처럼 '마지막 성공이 너무 오래됨' 으로 건다. 실패 횟수만 세면 cron 자체가 안 돈 날을 놓친다.\n"
     "# 임시 파일에 쓰고 mv 로 바꿔치기하면 수집기가 반쯤 쓴 파일을 읽지 않는다. 임시 파일 이름은 .prom 으로 끝나지 않게 한다",
     S5,
     [chk('성공하면 지금 시각을 gauge 로 쓰고 다른 .prom 파일을 남기지 않는다', run('backup', 'ok')),
      chk('실패하면 0 이 아닌 값으로 끝나고 마지막 성공 시각을 바꾸지 않는다', run('backup', 'fail')),
      chk('node_role.prom 은 그대로다', 'grep -qx \'node_role{role="backup"} 1\' /var/lib/node_exporter/textfile/node_role.prom')])

b.choice('헬스 엔드포인트는 200 인데 요청의 30% 가 실패할 때',
         '서버 세 대 앞에 로드 밸런서가 있고, 로드 밸런서는 `/healthz` 가 200 이면 그 서버로 요청을 보냅니다. 세 서버 모두 `/healthz` 는 200 을 주는데 사용자 요청의 30% 가 502 로 실패합니다. 이 상황을 바르게 설명한 것은?',
         '헬스 엔드포인트와 메트릭 엔드포인트가 각각 누구에게 무엇을 답하는지 떠올려 보세요.',
         ['/healthz 는 지금 요청을 받을 수 있는지만 답하고, 오류 비율은 /metrics 카운터를 긁어 계산해야 보인다',
          '/healthz 가 200 이면 서버 쪽은 정상이니 사용자 쪽 네트워크와 브라우저 캐시부터 먼저 조사해야 한다',
          '/healthz 가 오류 비율 30% 를 넘으면 500 을 주게 고치면 알림과 메트릭 수집은 따로 둘 필요가 없다',
          '/metrics 는 사람이 화면으로 보는 용도라서 알림 규칙에는 /healthz 의 응답 코드만 쓸 수 있다'], 0,
         '헬스 엔드포인트는 로드 밸런서·오케스트레이터가 "이 인스턴스에 요청을 보내도 되나, 다시 띄워야 하나" 를 판단하는 예/아니오 신호입니다. 일부 요청만 실패하는 상황(특정 경로·의존 서비스 문제)은 여기에 드러나지 않습니다. '
         '오류 비율·지연 같은 추세는 /metrics 의 카운터·히스토그램을 주기적으로 긁어 계산하고 알림을 겁니다. 헬스 체크에 오류 비율을 넣으면 공통 의존 서비스가 잠깐 느려질 때 모든 서버가 한꺼번에 빠져 전체 장애가 됩니다.')

b.fill('히스토그램 버킷의 뜻',
       '히스토그램 `http_request_duration_seconds` 의 샘플 줄을 읽는 법입니다. 빈칸을 고르세요.',
       '버킷 값은 위로 갈수록 작아지지 않습니다. `+Inf` 는 끝없이 큰 값입니다.',
       '`_bucket{le="0.5"}` 의 값은 0.5초 {0} 걸린 요청 수이고, `_bucket{le="+Inf"}` 의 값은 언제나 {1} 의 값과 같다.',
       ['이하', '초과', '_count', '_sum', '0.25초부터 0.5초 사이로'], [0, 2],
       '`le` 는 less than or equal(이하)이라 버킷은 누적입니다. 0.25~0.5초 사이 요청 수는 `le="0.5"` 값에서 `le="0.25"` 값을 빼서 구합니다. `+Inf` 버킷에는 모든 요청이 들어가니 `_count` 와 같고, '
       '`_sum` 은 걸린 시간의 합이라 `_sum / _count` 가 평균입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# 묶음 이름과 종류는 TYPE 줄에 있다
curl -s 127.0.0.1:9200/metrics | grep '^# TYPE'

# 샘플 줄은 { 앞의 이름만 잘라 이름마다 몇 줄인지 센다
curl -s 127.0.0.1:9200/metrics | grep -v '^#' | cut -d'{' -f1 | cut -d' ' -f1 | sort | uniq -c

# histogram 은 _bucket, _sum, _count 줄을, summary 는 이름 그대로인 줄과 _sum, _count 줄을 더한다
cat > /tmp/families.txt <<'EOF'
process_start_time_seconds gauge 1
shop_request_duration_seconds histogram 14
shop_login_failures_total counter 1
shop_cart_items gauge 6
shop_orders_total counter 11
shop_payment_seconds summary 15
EOF

# histogram 하나는 레이블 조합마다 버킷 수 + _sum + _count 줄을, summary 는 quantile 수 + _sum + _count 줄을 낸다. 시계열 수(=메모리)는 묶음 수가 아니라 이 샘플 줄 수로 늘어난다.
# counter 는 _total 로 끝나게 짓는 것이 관례이고, gauge 는 늘었다 줄었다 하는 지금 값이라 rate() 를 걸면 안 된다''',
    2: EX + '''# 5초 사이를 두고 누적 시간(_sum)과 누적 개수(_count)를 두 번 읽는다
curl -s 127.0.0.1:9200/metrics | grep -E '_(sum|count).*search'     # 52363.357659 , 60478
sleep 5
curl -s 127.0.0.1:9200/metrics | grep -E '_(sum|count).*search'     # 52381.387972 , 60643

# 그 사이 늘어난 시간 / 늘어난 개수 가 지금의 평균이다. 초를 밀리초로 바꾼다
python3 -c 'print((52381.387972 - 52363.357659) / (60643 - 60478) * 1000)'
echo 109.3 > /tmp/avg_ms.txt

# PromQL 이면 rate(api_request_duration_seconds_sum{route="/api/search"}[5m]) / rate(api_request_duration_seconds_count{route="/api/search"}[5m]) 이다.
# 누적끼리 나눈 평균은 새벽의 느린 구간이 계속 섞여 지금 상태를 못 보여 준다. 단위도 확인한다(HELP 에 seconds)''',
    5: '''# 맨 끝에 덧붙인다. set -e 라서 tar 가 실패하면 여기까지 오지 않는다.
# 수집기가 반쯤 쓴 파일을 읽지 않게, 다른 이름으로 쓴 뒤 mv 로 바꾼다
```edit /srv/lab/backup.sh
 tar czf /srv/backup/data-$(date +%Y%m%d%H%M%S)-$$.tgz -C "$DATA_DIR" .
 echo "backup done: $DATA_DIR"
+D=/var/lib/node_exporter/textfile
+cat > $D/backup.prom.tmp <<EOF
+# HELP backup_last_success_timestamp_seconds Unix time of the last successful backup.
+# TYPE backup_last_success_timestamp_seconds gauge
+backup_last_success_timestamp_seconds $(date +%s)
+EOF
+mv $D/backup.prom.tmp $D/backup.prom
```

/srv/lab/backup.sh && cat /var/lib/node_exporter/textfile/backup.prom
DATA_DIR=/nope /srv/lab/backup.sh; echo "exit=$?"     # 실패하면 0 이 아니다

# 알림은 time() - backup_last_success_timestamp_seconds > 26*3600 처럼 '마지막 성공이 너무 오래됨' 으로 건다. 실패 횟수만 세면 cron 자체가 안 돈 날을 놓친다.
# 임시 파일에 쓰고 mv 로 바꿔치기하면 수집기가 반쯤 쓴 파일을 읽지 않는다. 임시 파일 이름은 .prom 으로 끝나지 않게 한다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    4: dict(file='/srv/lab/app.py', runs=["pkill -f '^python3 /srv/lab/app.py'; sleep 0.5; setsid python3 /srv/lab/app.py </dev/null >/dev/null 2>&1 &\nsleep 1", 'curl -s 127.0.0.1:8000/items; curl -s 127.0.0.1:8000/items/7; curl -s 127.0.0.1:8000/metrics'], desc=[('이 앱에 `/metrics` 를 더해 처리한 요청 수를 내보내세요.', '처리한 요청 수를 `/metrics` 로 내보내려고 합니다. 파일에 경로는 만들어 두었지만 세고 내보내는 곳이 비어 있으니, 그곳을 채우고 앱을 다시 띄우세요.')], code=r'''
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

KNOWN = ('/items', '/pay', '/healthz')   # 이 밖의 경로는 other 로 묶는다
COUNTS = {}                              # (path, code) -> 횟수
LOCK = threading.Lock()


def count(path, code):
    # 요청 하나를 센다. 응답을 보낼 때마다 reply 가 부른다
    #[ /metrics 는 세지 않는다. KNOWN 에 없는 경로는 other 로 바꾼 뒤 COUNTS[(path, code)] 를 1 늘린다
    #> 경로를 그대로 쓰면 /items/1, /items/2 … 마다 시계열이 하나씩 생긴다
    #| pass
    if path == '/metrics':
        return
    if path not in KNOWN:
        path = 'other'
    with LOCK:
        COUNTS[(path, code)] = COUNTS.get((path, code), 0) + 1
    #]


def metrics():
    out = []
    #[ HELP 줄과 TYPE 줄을 넣고, COUNTS 의 값마다 한 줄씩 넣는다. 모양: 이름{path="...",code="..."} 값
    #> 쌓이기만 하는 값이라 종류는 counter 다
    #| pass
    out.append('# HELP app_http_requests_total HTTP requests handled.')
    out.append('# TYPE app_http_requests_total counter')
    with LOCK:
        for (path, code), n in COUNTS.items():
            out.append('app_http_requests_total{path="%s",code="%d"} %d' % (path, code, n))
    #]
    return '\n'.join(out) + '\n'


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def reply(self, code, body):
        count(self.path.split('?', 1)[0], code)
        b = body.encode()
        self.send_response(code)
        self.send_header('Content-Type', 'text/plain')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        path = self.path.split('?', 1)[0]
        if path == '/items':
            self.reply(200, 'items: apple, pear, plum\n')
        elif path == '/pay':
            self.reply(502, 'payment gateway is down\n')
        elif path == '/healthz':
            self.reply(200, 'ok\n')
        elif path == '/metrics':
            self.reply(200, metrics())
        else:
            self.reply(404, 'not found\n')


ThreadingHTTPServer(('127.0.0.1', 8000), H).serve_forever()
'''),
})

if __name__ == '__main__':
    preview(b)
