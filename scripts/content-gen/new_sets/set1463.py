import sys, os, base64, json; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1463: 관측 단원 144(관측 기초) 지표 고르기 손연습 — 세트 1452(관측 기초 손으로 2) 뒤에 둔다.
# 근거: 2026-12-17 관측 분야 보강 지시(지표 고르기 기초 손연습). 단원 144 의 실습(1215·1231·1452)은 메트릭 형식 읽기·평균·카운터·trace 를 다루지만,
#   "무엇을 재야 하는가"(요청 쪽 RED 와 자원 쪽 USE), 오류율의 분모, 헬스체크·긁기 요청이 섞인 셈, 로그를 줄이면서도 셀 수 있게 남기는 일은 손으로 하지 않는다.
# 샌드박스 linux: 모두 진짜로 돈다. 1번은 python 서비스에 진짜 요청을 보낸 접근 로그, 2번은 진짜 HAProxy 2.4 와 계속 도는 부하(관리 소켓 show stat),
#   3·4번은 python exporter 의 /metrics 를 curl 로 긁고, 5번은 학습자가 고친 python 앱을 채점이 다시 띄워 진짜 요청과 계속 도는 프로브로 셈을 확인하고,
#   6번은 학습자가 쓴 샘플링 필터를 채점이 새 로그로 다시 돌려 본다.
# 비교한 세트: 1052(HAProxy /metrics 의 5xx 서버·오류 비율·초당 요청·느린 서버, 모두 요청 쪽), 1215:1(스냅샷 하나에서 p90 보간)·1215:6(p95 합치기 퀴즈),
#   103:11(p95 가 든 버킷 찾기), 1218:1(버킷으로 SLI 비율), 1452:2·3·4(_sum/_count 평균, JSON 로그 필드 거르기, 경로별 카운터 붙이기),
#   1219:4(수집기 drop 단계로 헬스 체크 줄 버리기), 1231:3(trace 머리 샘플링 비율로 요청 수 추정), 1452:6(헬스 200 인데 요청 실패 퀴즈).
#   새 각도: 원시 경로를 경로 틀로 묶어 RED 세 값 뽑기, HAProxy 관리 소켓의 scur/slim·qcur·econ 으로 USE 판정(사용률 100% 와 포화 구분),
#   두 번 긁은 버킷 차이를 여러 인스턴스 합쳐 최근 창 p99 보간(누적 값과 크게 다름), 비율의 평균 대 합의 비율·4xx·성공만 분모 함정,
#   앱 계측에서 헬스체크·/metrics 요청을 빼고 프로브는 따로 세기, 오류·느린 요청은 다 남기고 나머지는 request_id 해시로 1/10 남기며 sample_rate 로 다시 세기.
# 값은 실행마다 무작위이고 정답은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다). 채점은 dash 에서 python3 로 돈다.


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


CHK = r'''import json, os, re, socket, subprocess, sys, time, urllib.request, urllib.error, zlib
def fail(msg): print(msg); sys.exit(1)
def ans(): return json.load(open('/var/tmp/.lab_answer.json'))
def lines(path):
    if not os.path.exists(path): fail(path + ' 이 없습니다')
    return [l.split() for l in open(path) if l.strip() and not l.strip().startswith('#')]
def num(s):
    try: return float(s)
    except ValueError: fail('숫자가 아닙니다: ' + s)
def get(url, timeout=5):
    try: return urllib.request.urlopen(url, timeout=timeout).read().decode()
    except Exception as e: return None

# ---------- 1 RED
def t_red():
    a = ans()['red']; v = lines('/tmp/red.txt')
    got = {}
    for x in v:
        if len(x) != 4: fail('한 줄에 경로 틀, R, E, D 네 값을 씁니다: ' + ' '.join(x))
        if x[0] in got: fail('같은 경로 틀이 두 번 있습니다: ' + x[0])
        got[x[0]] = x[1:]
    if sorted(got) != sorted(a): fail('경로 틀 목록이 다릅니다(숫자 id 는 {id} 로 묶습니다): ' + ' '.join(sorted(got)))
    for r, (R, E, D) in got.items():
        w = a[r]
        if num(R) != w[0]: fail(r + ' 의 요청 수(R)가 다릅니다')
        if abs(num(E) - w[1]) > 0.051: fail(r + ' 의 5xx 비율(E)이 다릅니다')
        if num(D) != w[2]: fail(r + ' 의 p95 지연(D)이 다릅니다')

# ---------- 2 USE
def stat():
    s = socket.socket(socket.AF_UNIX); s.settimeout(5)
    try: s.connect('/run/haproxy.sock')
    except OSError: fail('HAProxy 관리 소켓에 붙지 못했습니다. HAProxy 를 멈췄나요?')
    s.sendall(b'show stat\n'); out = b''
    while True:
        b = s.recv(65536)
        if not b: break
        out += b
    hdr = None; rows = {}
    for l in out.decode().splitlines():
        if l.startswith('# '): hdr = l[2:].split(','); continue
        if hdr and l: d = dict(zip(hdr, l.split(','))); rows[(d['pxname'], d['svname'])] = d
    return rows
def t_use():
    a = ans()['use']; v = lines('/tmp/use.txt')
    got = {}
    for x in v:
        if len(x) != 4: fail('한 줄에 backend, U, S, E 네 값을 씁니다: ' + ' '.join(x))
        got[x[0]] = [num(y) for y in x[1:]]
    if sorted(got) != sorted(a): fail('backend 목록이 다릅니다')
    live = stat()
    for be, role in a.items():
        U, S, E = got[be]
        if not (0 <= U <= 100) or S < 0 or E < 0: fail(be + ' 의 값이 범위를 벗어났습니다')
        s1 = live.get((be, 's1'))
        if s1 is None: fail('HAProxy 에 ' + be + ' 가 없습니다')
        if E > int(s1['econ'] or 0) + int(s1['eresp'] or 0): fail(be + ' 의 E 가 지금까지 쌓인 econ+eresp 보다 큽니다')
        if role == 'sat' and not (U >= 80 and S >= 1 and E == 0): fail(be + ' 의 U·S·E 가 지금 상태와 맞지 않습니다')
        if role == 'idle' and not (U <= 50 and S == 0 and E == 0): fail(be + ' 의 U·S·E 가 지금 상태와 맞지 않습니다')
        if role == 'err' and not (E >= 1 and S == 0): fail(be + ' 의 U·S·E 가 지금 상태와 맞지 않습니다')
def t_usebusy():
    a = ans()['use']; v = lines('/tmp/use-busy.txt')
    if len(v) != 1 or len(v[0]) != 1: fail('/tmp/use-busy.txt 에 backend 이름 하나만 씁니다')
    if v[0][0] not in [b for b, r in a.items() if r == 'sat']: fail('먼저 손볼 backend 가 아닙니다')

# ---------- 3·4 한 값
def t_val(path, key, tol):
    v = lines(path)
    want = ans()[key]
    if len(v) != 1 or len(v[0]) != len(want): fail(path + ' 에 한 줄로 값 %d 개를 씁니다' % len(want))
    for x, w in zip(v[0], want):
        if abs(num(x) - w) > tol: fail(path + ' 의 값이 다릅니다: ' + x)

# ---------- 5 헬스체크 빼고 세기
def parse(text):
    out = {}
    for l in text.splitlines():
        m = re.match(r'^([a-zA-Z_:][a-zA-Z0-9_:]*)(\{[^}]*\})?\s+(\S+)$', l)
        if m: out[(m.group(1), m.group(2) or '')] = float(m.group(3))
    return out
def t_probe():
    r = subprocess.run(['sh', '/srv/lab/run-app.sh'], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=10)
    if r.returncode != 0: fail('run-app.sh 로 앱이 뜨지 않습니다: ' + r.stdout.decode()[-400:])
    t0 = get('http://127.0.0.1:8090/metrics')
    if t0 is None: fail('/metrics 가 응답하지 않습니다')
    want = {'/api/items': (200, b'[1, 2, 3]\n'), '/api/cart': (200, b'{"items": []}\n'), '/healthz': (200, b'ok\n'), '/ready': (200, b'ready\n'), '/api/nope': (404, b'not found\n')}
    for p in ['/api/items', '/healthz', '/api/items', '/ready', '/api/cart', '/api/nope', '/healthz', '/api/items', '/healthz', '/api/cart', '/ready', '/healthz']:
        try:
            r = urllib.request.urlopen('http://127.0.0.1:8090' + p, timeout=5); c, body = r.status, r.read()
        except urllib.error.HTTPError as e: c, body = e.code, e.read()
        except Exception as e: fail(p + ' 요청이 실패합니다: ' + str(e))
        if (c, body) != want[p]: fail('%s 의 응답이 원래와 다릅니다: 코드 %s, 본문 %r' % (p, c, body[:80]))
    time.sleep(0.6)
    t1 = get('http://127.0.0.1:8090/metrics')
    m0, m1 = parse(t0), parse(t1)
    req = {k: v - m0.get(k, 0) for k, v in m1.items() if k[0] == 'app_http_requests_total'}
    for (n, lb), v in req.items():
        if re.search(r'"/(healthz|ready|metrics)"', lb): fail('app_http_requests_total 에 헬스체크나 /metrics 요청이 들어 있습니다: ' + n + lb)
    by = {}
    for (n, lb), v in req.items():
        m = re.search(r'route="([^"]*)"', lb)
        if not m: fail('app_http_requests_total 에 route 레이블이 없습니다')
        by[m.group(1)] = by.get(m.group(1), 0) + v
    by = {k: v for k, v in by.items() if v}
    if by != {'/api/items': 3, '/api/cart': 2, 'other': 1}: fail('사용자 요청 6개(없는 주소 1개 포함)를 보냈는데 app_http_requests_total 의 route 별 증가가 다릅니다: ' + json.dumps(by))
    codes = {}
    for (n, lb), v in req.items():
        m = re.search(r'route="([^"]*)"', lb); c = re.search(r'code="([^"]*)"', lb)
        if v and m and m.group(1) == 'other': codes[c.group(1) if c else ''] = codes.get(c.group(1) if c else '', 0) + v
    if codes != {'404': 1}: fail('없는 주소 요청은 route="other", code="404" 로 세어야 합니다: ' + json.dumps(codes))
    pr = {}
    for (n, lb), v in m1.items():
        if n == 'app_probe_requests_total':
            m = re.search(r'path="([^"]*)"', lb)
            if not m: fail('app_probe_requests_total 에 path 레이블이 없습니다')
            pr[m.group(1)] = v - m0.get((n, lb), 0)
    if pr.get('/healthz', 0) < 4 or pr.get('/ready', 0) < 2: fail('app_probe_requests_total{path} 가 /healthz·/ready 요청을 세지 않습니다')
    if any(k not in ('/healthz', '/ready') for k, v in pr.items() if v): fail('app_probe_requests_total 에 프로브가 아닌 경로가 있습니다')

# ---------- 6 로그 샘플링
def want_sample(recs):
    out = []
    for r in recs:
        if r['status'] >= 500 or r['dur_ms'] >= 1000: out.append(dict(r, sample_rate=1))
        elif zlib.crc32(r['request_id'].encode()) % 10 == 0: out.append(dict(r, sample_rate=10))
    return out
def canon(xs): return sorted(json.dumps(x, sort_keys=True) for x in xs)
def read_jsonl(text, what):
    out = []
    for l in text.splitlines():
        if not l.strip(): continue
        try: out.append(json.loads(l))
        except ValueError: fail(what + ' 에 JSON 이 아닌 줄이 있습니다: ' + l[:120])
    return out
def t_sample(mode):
    if mode == 'filter':
        if not os.path.exists('/srv/lab/sample.py'): fail('/srv/lab/sample.py 가 없습니다')
        import random
        rnd = random.Random()
        recs = []
        for i in range(400):
            st = rnd.choice([200] * 20 + [201, 404, 500, 502, 503])
            d = int(rnd.lognormvariate(4.5, 1.0))
            recs.append({'ts': '2026-12-17T09:%02d:%02d.%03dZ' % (i // 60 % 60, i % 60, rnd.randint(0, 999)), 'request_id': '%016x' % rnd.getrandbits(64),
                         'method': rnd.choice(['GET', 'POST']), 'route': rnd.choice(['/api/items/{id}', '/api/cart', '/api/orders']), 'status': st, 'dur_ms': d})
        inp = ''.join(json.dumps(r) + '\n' for r in recs)
        r = subprocess.run(['python3', '/srv/lab/sample.py'], input=inp.encode(), stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10)
        if r.returncode != 0: fail('sample.py 가 실패합니다: ' + r.stderr.decode()[-300:])
        if canon(read_jsonl(r.stdout.decode(), 'sample.py 출력')) != canon(want_sample(recs)):
            fail('새 로그로 돌려 보니 남긴 줄이나 sample_rate 가 규칙과 다릅니다')
    elif mode == 'file':
        p = '/var/log/shop/access-sampled.log'
        if not os.path.exists(p): fail(p + ' 이 없습니다')
        src = read_jsonl(open('/var/log/shop/access-today.log').read(), '원본 로그')
        if canon(read_jsonl(open(p).read(), p)) != canon(want_sample(src)): fail(p + ' 이 원본 로그를 규칙대로 줄인 결과와 다릅니다')
    else:
        src = read_jsonl(open('/var/log/shop/access-today.log').read(), '원본 로그')
        v = lines('/tmp/estimate.txt')
        if len(v) != 1 or len(v[0]) != 1: fail('/tmp/estimate.txt 에 숫자 하나를 씁니다')
        if num(v[0][0]) != sum(x['sample_rate'] for x in want_sample(src)): fail('줄인 로그로 다시 센 전체 요청 수가 다릅니다')

if __name__ == '__main__':
    t = sys.argv[1]; m = sys.argv[2] if len(sys.argv) > 2 else ''
    if t == 'red': t_red()
    elif t == 'use': t_use()
    elif t == 'usebusy': t_usebusy()
    elif t == 'p99': t_val('/tmp/p99.txt', 'p99', 0.002)
    elif t == 'err': t_val('/tmp/errrate.txt', 'err', 0.011)
    elif t == 'probe': t_probe()
    elif t == 'sample': t_sample(m)
'''

PREP = ("cd /; umask 022; pkill -f '^python3 /srv/lab/' 2>/dev/null; pkill -x haproxy 2>/dev/null; sleep 0.3; "
        "rm -rf /srv/lab /var/log/shop /etc/haproxy/use.cfg /run/haproxy.sock /run/app.pid /tmp/*.txt /var/tmp/.lab_*; mkdir -p /srv/lab /var/log/shop; "
        + put('/var/tmp/.lab_chk.py', CHK))


def setup(py):
    return PREP + ' && ' + put('/var/tmp/.s.py', py) + ' && python3 /var/tmp/.s.py; rc=$?; rm -f /var/tmp/.s.py; exit $rc'


def run(task, arg=''):
    return f'python3 /var/tmp/.lab_chk.py {task} {arg}'.strip()


START = r'''
def start(args, ports):
    import socket, subprocess, time
    subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    for p in ports:
        for i in range(80):
            try: socket.create_connection(('127.0.0.1', p), 1).close(); break
            except OSError: time.sleep(0.1)
        else: raise SystemExit('port %d did not open' % p)
'''

# ---------- 1 RED: 진짜 서비스의 접근 로그
SHOP = r'''import json, random, re, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
# shop 서비스: 요청마다 JSON 한 줄을 /var/log/shop/access.log 에 남긴다
LOG = open('/var/log/shop/access.log', 'a', buffering=1); lock = threading.Lock()
P = json.load(open('/srv/lab/.shop.json'))   # 경로별 지연·오류 성질
class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): pass
    def handle_one(self, method):
        t0 = time.time(); path = self.path.split('?')[0]
        key = re.sub(r'/[0-9]+$', '/{id}', path)
        p = P.get(method + ' ' + key)
        if p is None: code, wait = 404, 0.002
        else:
            wait = random.uniform(p['lo'], p['hi']) / 1000.0
            if random.random() < p['slow']: wait += random.uniform(0.4, 0.9)
            code = 503 if random.random() < p['err'] else (404 if random.random() < p['nf'] else (201 if method == 'POST' else 200))
        time.sleep(wait)
        if method == 'POST': self.rfile.read(int(self.headers.get('Content-Length') or 0))
        b = b'{}\n'; self.send_response(code); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
        rec = {'ts': time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime(t0)) + '.%03dZ' % int(t0 % 1 * 1000), 'request_id': self.headers.get('X-Request-Id', '-'),
               'method': method, 'path': self.path, 'status': code, 'dur_ms': int((time.time() - t0) * 1000)}
        with lock: LOG.write(json.dumps(rec) + '\n')
    def do_GET(self): self.handle_one('GET')
    def do_POST(self): self.handle_one('POST')
ThreadingHTTPServer(('127.0.0.1', 8080), H).serve_forever()
'''
S1 = setup(START + r'''import base64, json, math, random, threading, urllib.request
open('/srv/lab/shop.py', 'w').write(base64.b64decode('SHOPB64').decode())
P = {'GET /api/items/{id}': dict(lo=3, hi=random.choice([25, 35, 45]), slow=0.0, err=0.0, nf=random.choice([0.04, 0.08])),
     'GET /api/search': dict(lo=20, hi=random.choice([120, 160, 200]), slow=random.choice([0.04, 0.07]), err=random.choice([0.02, 0.04]), nf=0),
     'POST /api/orders': dict(lo=30, hi=90, slow=random.choice([0.01, 0.02]), err=random.choice([0.06, 0.1, 0.12]), nf=0),
     'GET /api/cart': dict(lo=2, hi=12, slow=0.0, err=0.0, nf=0)}
json.dump(P, open('/srv/lab/.shop.json', 'w'))
start(['python3', '/srv/lab/shop.py'], [8080])
reqs = []
for i in range(random.randint(520, 620)):
    k = random.choice(['items'] * 5 + ['search'] * 3 + ['orders'] * 2 + ['cart'] * 3)
    if k == 'items': reqs.append(('GET', '/api/items/%d' % random.randint(1, 99999), None))
    elif k == 'search': reqs.append(('GET', '/api/search?q=' + random.choice(['shoe', 'bag', 'hat', 'coat']), None))
    elif k == 'orders': reqs.append(('POST', '/api/orders', b'{"item": 1}'))
    else: reqs.append(('GET', '/api/cart', None))
it = iter(list(enumerate(reqs))); lk = threading.Lock()
def worker():
    while True:
        with lk:
            try: i, (m, p, body) = next(it)
            except StopIteration: return
        rq = urllib.request.Request('http://127.0.0.1:8080' + p, data=body, method=m, headers={'X-Request-Id': '%016x' % random.getrandbits(64)})
        try: urllib.request.urlopen(rq, timeout=10).read()
        except urllib.error.HTTPError: pass
ts = [threading.Thread(target=worker) for i in range(8)]
[t.start() for t in ts]; [t.join() for t in ts]
import re, time
time.sleep(0.2)
recs = [json.loads(l) for l in open('/var/log/shop/access.log')]
assert len(recs) == len(reqs), (len(recs), len(reqs))
g = {}
for r in recs: g.setdefault(re.sub(r'/[0-9]+$', '/{id}', r['path'].split('?')[0]), []).append(r)
red = {}
for k, rs in g.items():
    d = sorted(r['dur_ms'] for r in rs)
    red[k] = [len(rs), round(100.0 * sum(1 for r in rs if r['status'] >= 500) / len(rs), 1), d[(95 * len(d) + 99) // 100 - 1]]
json.dump({'red': red}, open('/var/tmp/.lab_answer.json', 'w'))
'''.replace('SHOPB64', base64.b64encode(SHOP.encode()).decode()))

RED_SOL = r'''python3 - <<'EOF'
import json, math, re
g = {}
for l in open('/var/log/shop/access.log'):
    r = json.loads(l)
    route = re.sub(r'/[0-9]+$', '/{id}', r['path'].split('?')[0])   # 쿼리 문자열을 떼고 숫자 id 를 묶는다
    g.setdefault(route, []).append(r)
out = []
for route, rs in sorted(g.items()):
    d = sorted(r['dur_ms'] for r in rs)
    e = 100.0 * sum(1 for r in rs if r['status'] >= 500) / len(rs)   # 404 는 서버 오류가 아니다
    out.append('%s %d %.1f %d' % (route, len(rs), e, d[(95 * len(d) + 99) // 100 - 1]))   # ceil(0.95n) 를 정수로(0.95*n 은 부동소수 오차가 난다)
open('/tmp/red.txt', 'w').write('\n'.join(out) + '\n')
EOF
cat /tmp/red.txt
'''

# ---------- 2 USE: 진짜 HAProxy 와 계속 도는 부하
UPS = r'''import json, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
# 뒷단 서버들: [[포트, 처리 시간(초)], ...]
def serve(port, wait):
    class H(BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'
        def log_message(self, *a): pass
        def do_GET(self):
            time.sleep(wait); b = b'ok\n'
            self.send_response(200); self.send_header('Content-Length', '3'); self.end_headers(); self.wfile.write(b)
    s = ThreadingHTTPServer(('127.0.0.1', port), H); s.daemon_threads = True; s.serve_forever()
for port, wait in json.load(open(sys.argv[1])):
    threading.Thread(target=serve, args=(port, wait), daemon=True).start()
threading.Event().wait()
'''
LOAD = r'''import json, sys, threading, time, urllib.request
# 부하: [[포트, 동시 사용자 수, 요청 사이 쉬는 시간], ...] 를 끝없이 보낸다
def user(port, pause):
    while True:
        try: urllib.request.urlopen('http://127.0.0.1:%d/' % port, timeout=60).read()
        except Exception: pass
        time.sleep(pause)
for port, n, pause in json.load(open(sys.argv[1])):
    for i in range(n): threading.Thread(target=user, args=(port, pause), daemon=True).start()
threading.Event().wait()
'''
S2 = setup(START + r'''import base64, json, os, random, socket, subprocess, time
open('/srv/lab/upstreams.py', 'w').write(base64.b64decode('UPSB64').decode())
open('/srv/lab/load.py', 'w').write(base64.b64decode('LOADB64').decode())
names = random.sample(['catalog', 'image', 'auth', 'search', 'review'], 4)
roles = ['sat', 'err', 'idle', random.choice(['sat', 'idle', 'err'])]; random.shuffle(roles)
cfg = """global
    stats socket /run/haproxy.sock mode 600 level admin
    maxconn 2000

defaults
    mode http
    timeout connect 1s
    timeout client 60s
    timeout server 30s
    timeout queue 50s
    retries 1
"""
ups, load, role = [], [], {}
for i, (n, r) in enumerate(zip(names, roles)):
    fp, sp = 8001 + i, 9001 + i
    if r == 'sat':
        mc = random.choice([2, 3]); ups.append([sp, 0.3]); load.append([fp, mc * 4, 0.0])
    elif r == 'idle':
        mc = random.choice([20, 30]); ups.append([sp, 0.05]); load.append([fp, 2, 0.05])
    else:
        mc = random.choice([10, 20]); load.append([fp, 2, 0.3])   # 서버 포트가 닫혀 있다
    cfg += "\nfrontend fe_%s\n    bind 127.0.0.1:%d\n    default_backend %s\n\nbackend %s\n    server s1 127.0.0.1:%d maxconn %d\n" % (n, fp, n, n, sp, mc)
    role[n] = r
os.makedirs('/etc/haproxy', exist_ok=True)
open('/etc/haproxy/use.cfg', 'w').write(cfg)
json.dump(ups, open('/srv/lab/.ups.json', 'w')); json.dump(load, open('/srv/lab/.load.json', 'w'))
if ups: start(['python3', '/srv/lab/upstreams.py', '/srv/lab/.ups.json'], [u[0] for u in ups])
subprocess.run(['haproxy', '-D', '-f', '/etc/haproxy/use.cfg'], check=True)
start(['python3', '/srv/lab/load.py', '/srv/lab/.load.json'], [])
def stat():
    s = socket.socket(socket.AF_UNIX); s.connect('/run/haproxy.sock'); s.sendall(b'show stat\n'); out = b''
    while True:
        b = s.recv(65536)
        if not b: break
        out += b
    L = out.decode().splitlines(); h = L[0][2:].split(',')
    return {(d['pxname'], d['svname']): d for d in (dict(zip(h, l.split(','))) for l in L[1:] if l)}
for i in range(100):
    time.sleep(0.2); st = stat()
    ok = all((r != 'sat' or int(st[(n, 'BACKEND')]['qcur']) >= 1) and (r != 'err' or int(st[(n, 's1')]['econ']) >= 1) for n, r in role.items())
    if ok and i >= 10: break
else: raise SystemExit('load did not settle')
json.dump({'use': role}, open('/var/tmp/.lab_answer.json', 'w'))
'''.replace('UPSB64', base64.b64encode(UPS.encode()).decode()).replace('LOADB64', base64.b64encode(LOAD.encode()).decode()))

USE_SOL = r'''echo "show stat" | nc -U /run/haproxy.sock | cut -d, -f1-7,14,15
echo "show stat" | nc -U /run/haproxy.sock | awk -F, '
  $2 == "BACKEND" { q[$1] = $3 }
  $2 == "s1"      { u[$1] = int($5 * 100 / $7); e[$1] = $14 + $15 }
  END { for (b in u) print b, u[b], q[b], e[b] }' > /tmp/use.txt
cat /tmp/use.txt
awk '$2 >= 80 && $3 > 0 { print $1; exit }' /tmp/use.txt > /tmp/use-busy.txt
cat /tmp/use-busy.txt
'''

# ---------- 3 최근 창 p99: 두 번 긁은 버킷 차이 + 인스턴스 합치기
STATIC = r'''import sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
# 정적 exporter: 인자 "포트=파일" 마다 그 파일 내용을 /metrics 로 낸다
def serve(port, path):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            if self.path != '/metrics': self.send_response(404); self.end_headers(); return
            b = open(path, 'rb').read()
            self.send_response(200); self.send_header('Content-Type', 'text/plain; version=0.0.4'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    ThreadingHTTPServer(('127.0.0.1', port), H).serve_forever()
for a in sys.argv[1:]:
    p, f = a.split('=', 1); threading.Thread(target=serve, args=(int(p), f), daemon=True).start()
threading.Event().wait()
'''
S3 = setup(START + r'''import base64, json, os, random
open('/srv/lab/static_exporter.py', 'w').write(base64.b64decode('STB64').decode())
os.makedirs('/srv/lab/exp'); os.makedirs('/srv/lab/scrape-10m-ago')
LE = [0.05, 0.1, 0.25, 0.5, 1, 2.5, 5]
def text(c, s):
    out = ['# HELP checkout_request_duration_seconds Checkout latency.', '# TYPE checkout_request_duration_seconds histogram']
    for le, v in zip(LE + ['+Inf'], c): out.append('checkout_request_duration_seconds_bucket{le="%s"} %d' % (le, v))
    out += ['checkout_request_duration_seconds_sum %.3f' % s, 'checkout_request_duration_seconds_count %d' % c[-1]]
    return '\n'.join(out) + '\n'
def hist(durs):
    return [sum(1 for d in durs if d <= le) for le in LE] + [len(durs)], sum(durs)
def quant(q, c):
    rank = q * c[-1]; prev, lo = 0, 0.0
    for le, v in zip(LE, c):
        if v >= rank: return lo + (le - lo) * (rank - prev) / (v - prev) if v > prev else lo
        prev, lo = v, le
    return None
while True:
    olds = [[random.lognormvariate(-3.0, 0.5) for i in range(random.randint(30000, 45000))] for k in range(3)]
    slow = random.randrange(3)
    news = [[random.lognormvariate(-2.6 if k != slow else -0.9, 0.6 if k != slow else 0.7) for i in range(random.randint(1500, 2500) if k != slow else random.randint(250, 450))] for k in range(3)]
    H0 = [hist(o) for o in olds]; H1 = [hist(o + n) for o, n in zip(olds, news)]
    win = [sum(H1[k][0][j] - H0[k][0][j] for k in range(3)) for j in range(len(LE) + 1)]
    cum = [sum(H1[k][0][j] for k in range(3)) for j in range(len(LE) + 1)]
    p = quant(0.99, win); pc = quant(0.99, cum); ps = [quant(0.99, [H1[k][0][j] - H0[k][0][j] for j in range(len(LE) + 1)]) for k in range(3)]
    if p is None or pc is None or None in ps: continue
    if abs(p - pc) > 0.1 and all(abs(p - x) > 0.05 for x in ps): break
ports = random.sample(range(9201, 9260), 3)
for k in range(3):
    open('/srv/lab/scrape-10m-ago/checkout-%d.prom' % (k + 1), 'w').write('# 10분 전 127.0.0.1:%d/metrics 를 긁은 결과\n' % ports[k] + text(*H0[k]))
    open('/srv/lab/exp/checkout-%d.prom' % (k + 1), 'w').write(text(*H1[k]))
open('/srv/lab/targets.txt', 'w').write(''.join('checkout-%d 127.0.0.1:%d\n' % (k + 1, ports[k]) for k in range(3)))
json.dump({'p99': [round(p, 4)]}, open('/var/tmp/.lab_answer.json', 'w'))
start(['python3', '/srv/lab/static_exporter.py'] + ['%d=/srv/lab/exp/checkout-%d.prom' % (ports[k], k + 1) for k in range(3)], ports)
'''.replace('STB64', base64.b64encode(STATIC.encode()).decode()))

P99_SOL = r'''python3 - <<'EOF'
import re, urllib.request
def buckets(text):
    return {m.group(1): float(m.group(2)) for m in re.finditer(r'_bucket\{le="([^"]+)"\} (\S+)', text)}
win = {}
for line in open('/srv/lab/targets.txt'):
    name, addr = line.split()
    now = buckets(urllib.request.urlopen('http://%s/metrics' % addr).read().decode())
    old = buckets(open('/srv/lab/scrape-10m-ago/%s.prom' % name).read())
    for le in now:                              # 인스턴스마다 10분 동안 늘어난 만큼(rate 와 같은 뜻), 그다음 le 별로 합친다
        win[le] = win.get(le, 0) + now[le] - old[le]
les = sorted((float(k), v) for k, v in win.items())   # +Inf 는 inf 로 맨 뒤에 온다
rank = 0.99 * les[-1][1]
lo, prev = 0.0, 0.0
for le, c in les:
    if c >= rank:
        p = lo + (le - lo) * (rank - prev) / (c - prev)     # 버킷 안에서는 고르게 퍼졌다고 보고 선형 보간
        break
    lo, prev = le, c
open('/tmp/p99.txt', 'w').write('%.4f\n' % p)
print('p99 =', p)
EOF
'''

# ---------- 4 오류율 분모 함정
S4 = setup(START + r'''import base64, json, os, random
open('/srv/lab/static_exporter.py', 'w').write(base64.b64decode('STB64').decode())
os.makedirs('/srv/lab/exp')
codes = ['200', '201', '404', '429', '500', '503']
def mk(n, e5, e4):
    c = {'200': 0, '201': int(n * random.uniform(0.05, 0.1)), '404': int(n * e4 * 0.7), '429': int(n * e4 * 0.3), '500': int(n * e5 * 0.6), '503': int(n * e5 * 0.4)}
    c['200'] = n - sum(c.values()); return c
while True:
    C = [mk(random.randint(8000, 12000), random.uniform(0.003, 0.008), random.uniform(0.02, 0.05)),
         mk(random.randint(7000, 11000), random.uniform(0.003, 0.008), random.uniform(0.02, 0.05)),
         mk(random.randint(30, 60), random.uniform(0.2, 0.35), random.uniform(0.05, 0.1))]
    right = 100.0 * sum(c['500'] + c['503'] for c in C) / sum(sum(c.values()) for c in C)
    dash = sum(100.0 * (c['404'] + c['429'] + c['500'] + c['503']) / c['200'] for c in C) / 3
    if dash - right > 3: break
random.shuffle(C)
ports = random.sample(range(9301, 9360), 3)
for k, c in enumerate(C):
    open('/srv/lab/exp/shop-%d.prom' % (k + 1), 'w').write('# HELP shop_requests_total Requests by status code.\n# TYPE shop_requests_total counter\n'
        + ''.join('shop_requests_total{code="%s"} %d\n' % (x, c[x]) for x in codes if c[x]))
open('/srv/lab/targets.txt', 'w').write(''.join('shop-%d 127.0.0.1:%d\n' % (k + 1, ports[k]) for k in range(3)))
open('/srv/lab/dashboard.promql', 'w').write('# 지금 "오류율(%)" 패널의 식\n100 * avg(\n    sum by (instance) (rate(shop_requests_total{code=~"4..|5.."}[1h]))\n  / sum by (instance) (rate(shop_requests_total{code="200"}[1h]))\n)\n')
json.dump({'err': [round(right, 2), round(dash, 2)]}, open('/var/tmp/.lab_answer.json', 'w'))
start(['python3', '/srv/lab/static_exporter.py'] + ['%d=/srv/lab/exp/shop-%d.prom' % (ports[k], k + 1) for k in range(3)], ports)
'''.replace('STB64', base64.b64encode(STATIC.encode()).decode()))

ERR_SOL = r'''python3 - <<'EOF'
import re, urllib.request
inst = []
for line in open('/srv/lab/targets.txt'):
    name, addr = line.split()
    t = urllib.request.urlopen('http://%s/metrics' % addr).read().decode()
    inst.append({m.group(1): float(m.group(2)) for m in re.finditer(r'code="(\d+)"\} (\S+)', t)})
def s(c, pat): return sum(v for k, v in c.items() if re.fullmatch(pat, k))
right = 100 * sum(s(c, '5..') for c in inst) / sum(s(c, '...') for c in inst)       # 모두 더한 뒤 나눈다, 분모는 전체 요청
dash = sum(100 * s(c, '[45]..') / s(c, '200') for c in inst) / len(inst)              # 지금 패널: 인스턴스별 비율의 평균, 분모는 200 만
open('/tmp/errrate.txt', 'w').write('%.2f %.2f\n' % (right, dash))
EOF
cat /tmp/errrate.txt
'''

# ---------- 5 헬스체크·긁기 요청 빼고 세기
APP = r'''import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
# 작은 상점 API. 받은 요청을 경로별로 세어 /metrics 로 낸다.
COUNTS = {}            # (route, code) -> 횟수
LOCK = threading.Lock()

def count(route, code):
    with LOCK:
        COUNTS[(route, code)] = COUNTS.get((route, code), 0) + 1

def metrics():
    out = ['# HELP app_http_requests_total HTTP requests handled.', '# TYPE app_http_requests_total counter']
    for (route, code), n in sorted(COUNTS.items()):
        out.append('app_http_requests_total{route="%s",code="%s"} %d' % (route, code, n))
    return '\n'.join(out) + '\n'

ROUTES = {'/api/items': b'[1, 2, 3]\n', '/api/cart': b'{"items": []}\n', '/healthz': b'ok\n', '/ready': b'ready\n'}

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        path = self.path.split('?')[0]
        if path == '/metrics':
            body, code = metrics().encode(), 200
        elif path in ROUTES:
            body, code = ROUTES[path], 200
        else:
            body, code = b'not found\n', 404
        count(path if code != 404 else 'other', str(code))
        self.send_response(code); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)

ThreadingHTTPServer(('127.0.0.1', 8090), H).serve_forever()
'''
RUNAPP = r'''#!/bin/sh
# 앱(/srv/lab/app.py)을 다시 띄운다
if [ -f /run/app.pid ]; then
  pid=$(cat /run/app.pid)
  if grep -q /srv/lab/app.py /proc/$pid/cmdline 2>/dev/null; then kill $pid; fi
  for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do kill -0 $pid 2>/dev/null || break; sleep 0.1; done
fi
setsid python3 /srv/lab/app.py </dev/null >/var/log/shop/app.log 2>&1 &
echo $! > /run/app.pid
for i in $(seq 1 50); do
  curl -s -o /dev/null 127.0.0.1:8090/healthz && { echo "앱 시작 (pid $(cat /run/app.pid))"; exit 0; }
  kill -0 $(cat /run/app.pid) 2>/dev/null || break
  sleep 0.1
done
echo "앱이 뜨지 않았습니다:"; cat /var/log/shop/app.log; exit 1
'''
PROBE = r'''import time, urllib.request
# kubelet 흉내: /healthz 를 0.2초, /ready 를 0.5초마다 부른다. Prometheus 흉내: /metrics 를 2초마다 긁는다
n = 0
while True:
    for p in ['/healthz'] + (['/ready'] if n % 5 == 0 else []) + (['/metrics'] if n % 10 == 0 else []):
        try: urllib.request.urlopen('http://127.0.0.1:8090' + p, timeout=2).read()
        except Exception: pass
    n += 1; time.sleep(0.1)
'''
S5 = setup(START + r'''import base64, json, subprocess, time, urllib.request
open('/srv/lab/app.py', 'w').write(base64.b64decode('APPB64').decode())
open('/srv/lab/run-app.sh', 'w').write(base64.b64decode('RUNB64').decode())
open('/srv/lab/probe.py', 'w').write(base64.b64decode('PROBEB64').decode())
subprocess.run(['sh', '/srv/lab/run-app.sh'], check=True, stdout=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
start(['python3', '/srv/lab/probe.py'], [])
for p in ['/api/items'] * 7 + ['/api/cart'] * 3 + ['/api/nope']:
    try: urllib.request.urlopen('http://127.0.0.1:8090' + p, timeout=5).read()
    except Exception: pass
json.dump({}, open('/var/tmp/.lab_answer.json', 'w'))
'''.replace('APPB64', base64.b64encode(APP.encode()).decode()).replace('RUNB64', base64.b64encode(RUNAPP.encode()).decode()).replace('PROBEB64', base64.b64encode(PROBE.encode()).decode()))

PROBE_SOL = r'''cp /srv/lab/app.py /srv/lab/app.py.bak
python3 - <<'EOF'
t = open('/srv/lab/app.py').read()
# 1) 프로브 요청을 따로 셀 자리
t = t.replace("LOCK = threading.Lock()\n", "LOCK = threading.Lock()\nPROBES = {}           # path -> 횟수\nPROBE_PATHS = ('/healthz', '/ready')\n", 1)
# 2) /metrics 에 프로브 카운터를 함께 낸다
t = t.replace("    return '\\n'.join(out) + '\\n'\n",
              "    out += ['# HELP app_probe_requests_total Health and readiness probes.', '# TYPE app_probe_requests_total counter']\n"
              "    for path, n in sorted(PROBES.items()):\n"
              "        out.append('app_probe_requests_total{path=\"%s\"} %d' % (path, n))\n"
              "    return '\\n'.join(out) + '\\n'\n", 1)
# 3) 셀 때 헬스체크와 /metrics 는 사용자 요청 카운터에 넣지 않는다
t = t.replace("        count(path if code != 404 else 'other', str(code))\n",
              "        if path in PROBE_PATHS:\n"
              "            with LOCK:\n"
              "                PROBES[path] = PROBES.get(path, 0) + 1\n"
              "        elif path != '/metrics':\n"
              "            count(path if code != 404 else 'other', str(code))\n", 1)
open('/srv/lab/app.py', 'w').write(t)
EOF
sh /srv/lab/run-app.sh
sleep 1; curl -s 127.0.0.1:8090/api/items >/dev/null; curl -s 127.0.0.1:8090/metrics
'''

# ---------- 6 로그 샘플링
S6 = setup(r'''import json, random, time
recs = []
t = 1797490800
for i in range(random.randint(18000, 24000)):
    t += random.random() * 0.4
    route = random.choice(['/api/items/{id}'] * 5 + ['/api/search'] * 3 + ['/api/orders'] * 2 + ['/api/cart'] * 3)
    st = random.choice([200] * 60 + [201, 404, 404, 429]) if random.random() > 0.012 else random.choice([500, 502, 503])
    d = int(random.lognormvariate(3.6, 0.8)) + (random.randint(1000, 4000) if random.random() < 0.006 else 0)
    recs.append({'ts': '%s.%03dZ' % (time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime(t)), int(t % 1 * 1000)),
                 'request_id': '%016x' % random.getrandbits(64), 'method': 'POST' if route == '/api/orders' else 'GET', 'route': route, 'status': st, 'dur_ms': d})
open('/var/log/shop/access-today.log', 'w').write(''.join(json.dumps(r) + '\n' for r in recs))
open('/srv/lab/sample.py', 'w').write("""import json, sys, zlib
# 접근 로그(JSON 한 줄씩)를 표준 입력으로 받아, 남길 줄만 sample_rate 를 붙여 표준 출력으로 낸다.
for line in sys.stdin:
    r = json.loads(line)
    # TODO: 규칙대로 남길지 정하고 sample_rate 를 붙인다
    print(json.dumps(r))
""")
json.dump({}, open('/var/tmp/.lab_answer.json', 'w'))
''')

SAMPLE_SOL = r'''cat > /srv/lab/sample.py <<'EOF'
import json, sys, zlib
for line in sys.stdin:
    r = json.loads(line)
    if r['status'] >= 500 or r['dur_ms'] >= 1000:
        r['sample_rate'] = 1          # 문제를 보여 주는 줄은 하나도 버리지 않는다
    elif zlib.crc32(r['request_id'].encode()) % 10 == 0:
        r['sample_rate'] = 10         # 이 한 줄이 버린 9줄까지 대표한다
    else:
        continue
    print(json.dumps(r))
EOF
python3 /srv/lab/sample.py < /var/log/shop/access-today.log > /var/log/shop/access-sampled.log
wc -l /var/log/shop/access-today.log /var/log/shop/access-sampled.log
python3 -c "import json; print(sum(json.loads(l)['sample_rate'] for l in open('/var/log/shop/access-sampled.log')))" > /tmp/estimate.txt
cat /tmp/estimate.txt
'''


b = SetBuilder(1463, '지표 고르기 손연습: 진짜 서비스에서 RED·USE 뽑기, 최근 창 p99 보간, 오류율 분모 함정, 헬스체크 빼고 세기, 로그 샘플링',
               '무엇을 재야 서비스 상태를 바로 볼 수 있는지 직접 뽑아 봅니다. 진짜로 도는 서비스의 접근 로그에서 요청 쪽 RED(요청 수·오류·지연)를, 부하가 걸린 HAProxy 의 관리 소켓에서 자원 쪽 USE(사용률·포화·오류)를 뽑고, '
               '두 번 긁은 히스토그램으로 최근 창의 p99 를 계산하고, 오류율의 분모를 바로잡고, 헬스체크와 긁기 요청을 빼고 세게 앱을 고치고, 오류는 다 남기면서 로그를 1/10 로 줄여도 다시 셀 수 있게 만듭니다.',
               'linux', '관측', 144, 1463, '🎯',
               [{"title": "The RED Method (Grafana Labs)", "url": "https://grafana.com/blog/2018/08/02/the-red-method-how-to-instrument-your-services/"},
                {"title": "The USE Method (Brendan Gregg)", "url": "https://www.brendangregg.com/usemethod.html"},
                {"title": "Prometheus histogram_quantile", "url": "https://prometheus.io/docs/prometheus/latest/querying/functions/#histogram_quantile"},
                {"title": "HAProxy 2.4 관리 소켓 show stat", "url": "https://docs.haproxy.org/2.4/management.html#9.3-show%20stat"}], 1463)
b.use_case = '새 서비스에 대시보드·알림을 붙일 때 요청 쪽(RED)과 자원 쪽(USE) 지표를 골라 직접 뽑고, 셈이 틀어지는 함정(분모·헬스체크·샘플링)을 피할 수 있어요.'

# 1
b.nt('접근 로그에서 경로 틀별 RED 세 값 뽑기',
     '`127.0.0.1:8080` 의 shop 서비스가 방금 받은 요청을 `/var/log/shop/access.log` 에 JSON 한 줄씩 남겼습니다(`path`, `status`, `dur_ms` 등). '
     '이 로그로 **경로 틀마다** RED 세 값을 구해 `/tmp/red.txt` 에 한 줄씩 `경로틀 R E D` 로 쓰세요. 순서는 상관없습니다.\n\n'
     '- **경로 틀**: 쿼리 문자열(`?` 뒤)을 떼고, 끝의 숫자 id 는 `{id}` 로 묶습니다. 예: `/api/items/4812` → `/api/items/{id}`\n'
     '- **R**(Rate): 그 경로 틀의 요청 수\n'
     '- **E**(Errors): 5xx 비율(%), 소수 첫째 자리까지. 404 같은 4xx 는 서버 오류가 아닙니다.\n'
     '- **D**(Duration): p95 지연(ms). `dur_ms` 를 작은 것부터 늘어놓고 `ceil(0.95 × 요청 수)` 번째 값입니다.',
     '`path` 를 그대로 묶으면 id 마다 줄이 생겨 수백 줄이 됩니다. 경로 틀로 묶어야 대시보드의 한 줄이 됩니다. python3 의 `json`·`re`·`math` 로 충분합니다.',
     RED_SOL + "\n"
     "# RED 는 요청을 받는 서비스라면 무엇이든 처음 붙일 세 값이다(얼마나 오나, 얼마나 실패하나, 얼마나 걸리나). 경로 틀로 묶지 않으면 레이블 값이 id 만큼 늘어 시계열이 폭발한다.\n"
     "# 평균 대신 p95 를 쓰는 것은 느린 소수 요청(검색·주문의 꼬리)이 평균에 묻히기 때문이다",
     S1,
     [chk('/tmp/red.txt 를 썼다', '[ -s /tmp/red.txt ]'),
      chk('경로 틀마다 R·E·D 가 로그와 맞다', run('red'))])

# 2
b.nt('부하가 걸린 HAProxy 에서 backend 마다 USE 세 값 뽑기',
     '`/etc/haproxy/use.cfg` 로 뜬 HAProxy 에 backend 네 개가 있고, 지금도 사용자들이 계속 요청을 보내고 있습니다. 서버마다 `maxconn` 으로 동시에 처리할 수 있는 수가 정해져 있습니다. '
     '관리 소켓 `/run/haproxy.sock` 의 `show stat`(CSV)으로 backend 마다 USE 세 값을 구하세요. `echo "show stat" | nc -U /run/haproxy.sock` 로 읽습니다(첫 줄이 열 이름).\n\n'
     '1. `/tmp/use.txt` 에 backend 마다 한 줄 `backend U S E`:\n'
     '   - **U**(Utilization): 서버 `s1` 줄의 `scur ÷ slim × 100`, 정수(소수점 버림)\n'
     '   - **S**(Saturation): `BACKEND` 줄의 `qcur`, 서버가 꽉 차서 줄 서 기다리는 요청 수\n'
     '   - **E**(Errors): 서버 `s1` 줄의 `econ + eresp`, 서버에 붙지 못했거나 응답이 깨진 수\n'
     '2. 서버 자리를 늘리거나 서버를 더해야 하는(포화된) backend 하나를 `/tmp/use-busy.txt` 에 쓰세요.\n\n'
     '값은 계속 바뀝니다. 채점은 지금 상태와 어울리는지를 봅니다. HAProxy 와 부하는 멈추지 마세요.',
     '`cut -d, -f1-7,14,15` 로 필요한 열만 잘라 보면 읽기 쉽습니다. U 가 100 이어도 S 가 0 이면 아직 줄은 서지 않은 것입니다.',
     USE_SOL + "\n"
     "# USE 는 자원(여기서는 서버 자리) 쪽에서 본다. 사용률이 100% 라는 것만으로는 부족하고, 줄 선 요청(qcur)이 있어야 사용자가 기다리는 포화다.\n"
     "# 포트가 닫힌 backend 는 사용률이 0 이라 한가해 보이지만 econ 이 쌓인다. 세 값을 함께 봐야 '한가함'과 '고장'을 가른다",
     S2,
     [chk('/tmp/use.txt 를 썼다', '[ -s /tmp/use.txt ]'),
      chk('backend 마다 U·S·E 가 지금 상태와 맞다', run('use')),
      chk('포화된 backend 를 골랐다', run('usebusy'))])

# 3
b.nt('두 번 긁은 히스토그램으로 최근 10분 p99 계산하기',
     'checkout 서비스 인스턴스 세 개의 주소는 `/srv/lab/targets.txt` 에 있습니다. 각 `/metrics` 의 `checkout_request_duration_seconds` 히스토그램은 **프로세스가 뜬 뒤로 쌓인 누적값**입니다. '
     '10분 전에 긁어 둔 결과는 `/srv/lab/scrape-10m-ago/인스턴스이름.prom` 에 있습니다.\n\n'
     '**최근 10분 동안**, 인스턴스 **셋을 합친** 요청의 p99 지연(초)을 구해 `/tmp/p99.txt` 에 숫자 하나로 쓰세요(소수 넷째 자리까지). '
     '`histogram_quantile(0.99, sum by (le) (rate(checkout_request_duration_seconds_bucket[10m])))` 과 같은 값입니다.\n\n'
     '- 인스턴스마다 `le` 별로 (지금 − 10분 전)을 구한 뒤, 같은 `le` 끼리 더합니다.\n'
     '- 순위는 `0.99 × (+Inf 버킷 값)` 입니다. 그 순위가 처음 들어가는 버킷 안에서, 아래 경계(첫 버킷은 0)와 위 경계 사이를 개수 비율로 나눕니다(선형 보간).',
     '누적값을 그대로 쓰면 며칠 치 빠른 요청에 묻혀 지금의 느려짐이 안 보입니다. 한 인스턴스만 봐도 답이 다릅니다.',
     P99_SOL + "\n"
     "# rate 를 먼저, 그다음 sum by (le), 마지막에 histogram_quantile 순서다. 인스턴스별 p99 를 구해 평균 내면 틀린 값이 된다(백분위는 더하거나 평균 낼 수 없다).\n"
     "# 보간은 버킷 안이 고르게 퍼졌다고 가정한 추정이라, 버킷이 넓으면 오차도 크다. SLO 경계에 버킷 경계를 두는 이유다",
     S3,
     [chk('/tmp/p99.txt 를 썼다', '[ -s /tmp/p99.txt ]'),
      chk('최근 10분, 세 인스턴스 합친 p99 가 맞다', run('p99'))])

# 4
b.nt('오류율 패널의 분모 바로잡기',
     'shop 인스턴스 세 개(`/srv/lab/targets.txt`)가 `shop_requests_total{code}` 를 냅니다. 이 exporter 들은 지난 1시간 전에 막 떴기 때문에 **지금 값이 곧 지난 1시간의 증가량**이라고 봅니다. '
     '지금 대시보드의 "오류율(%)" 패널 식은 `/srv/lab/dashboard.promql` 에 있는데, 인스턴스 하나가 늘 경보선을 넘긴다며 사람들이 패널을 믿지 않습니다.\n\n'
     '`/tmp/errrate.txt` 에 한 줄로 `바른값 패널값` 을 쓰세요(둘 다 %, 소수 둘째 자리까지).\n\n'
     '- **바른값**: 세 인스턴스 전체에서 **서버 오류(5xx) 수 ÷ 모든 요청 수 × 100**\n'
     '- **패널값**: 지금 패널 식이 보여 주는 값. 인스턴스마다 (4xx+5xx) ÷ (code="200" 수) × 100 을 구해 세 값을 평균 낸 것',
     '인스턴스마다 요청 수를 먼저 보세요. 비율의 평균은 요청이 아주 적은 인스턴스에도 같은 무게를 줍니다.',
     ERR_SOL + "\n"
     "# 바른 오류율은 sum(rate(shop_requests_total{code=~\"5..\"}[1h])) / sum(rate(shop_requests_total[1h])) 이다. 분모는 성공만이 아니라 모든 요청이고, 4xx(없는 주소·요청 제한)는 클라이언트 쪽 일이다.\n"
     "# 합한 뒤 나누면 요청이 많은 인스턴스가 그만큼 무게를 갖는다. 막 뜬 인스턴스 하나의 몇 건이 전체 오류율을 끌어올리지 않는다",
     S4,
     [chk('/tmp/errrate.txt 를 썼다', '[ -s /tmp/errrate.txt ]'),
      chk('바른 오류율과 지금 패널 값이 맞다', run('err'))])

# 5
b.nt('헬스체크와 긁기 요청을 빼고 사용자 요청만 세게 앱 고치기',
     '`/srv/lab/app.py` 는 받은 요청을 모두 `app_http_requests_total{route,code}` 로 셉니다. 그런데 이 앱에는 kubelet 흉내 프로브가 `/healthz`·`/ready` 를 계속 부르고, Prometheus 흉내가 `/metrics` 를 긁고 있어서 '
     '사용자가 한 명도 없어도 초당 요청 수가 높고 오류율이 낮아 보입니다. `curl -s 127.0.0.1:8090/metrics` 로 확인해 보세요.\n\n'
     '`/srv/lab/app.py` 를 고쳐 다음처럼 세게 하고 `sh /srv/lab/run-app.sh` 로 다시 띄우세요.\n\n'
     '- `app_http_requests_total` 에는 사용자 요청만 셉니다. `/healthz`, `/ready`, `/metrics` 요청은 넣지 않습니다. 없는 주소(404, route="other")는 그대로 셉니다.\n'
     '- 프로브가 살아 있는지는 봐야 하므로 `/healthz`·`/ready` 요청은 `app_probe_requests_total{path="/healthz"}` 처럼 따로 셉니다.\n'
     '- 모든 경로의 응답은 지금과 같아야 합니다.\n\n'
     '채점은 `run-app.sh` 로 앱을 다시 띄운 뒤 사용자 요청(없는 주소 포함)과 프로브를 섞어 보내고, 응답 코드·본문과 카운터가 늘어난 만큼을 봅니다. 프로브는 계속 돕니다.',
     '`count(...)` 를 부르는 곳이 한 군데입니다. 그 앞에서 경로를 보고 어느 카운터에 넣을지 나누면 됩니다. 새 카운터도 `metrics()` 에서 함께 내야 합니다.',
     PROBE_SOL + "\n"
     "# 프로브·긁기 요청은 늘 빠르고 늘 성공해서, 사용자 요청과 섞이면 오류율·지연을 좋아 보이게 만든다. 셀 때부터 나눠 두면 대시보드에서 매번 빼는 식을 쓰지 않아도 된다.\n"
     "# 아예 세지 않으면 프로브가 멈춘 것을 못 본다. 그래서 따로 센다",
     S5,
     [chk('사용자 요청만 app_http_requests_total 로 센다', run('probe'))])

# 6
b.nt('오류·느린 요청은 다 남기고 나머지는 1/10 로 줄인 로그로 다시 세기',
     '`/var/log/shop/access-today.log` 는 하루 접근 로그입니다(JSON 한 줄씩). 저장 비용을 줄이려고 로그를 줄이되, 문제를 보여 주는 줄은 하나도 잃지 않고 줄인 로그로도 전체 요청 수를 다시 셀 수 있게 하려고 합니다.\n\n'
     '1. 표준 입력의 로그를 받아 남길 줄만 내는 `/srv/lab/sample.py` 를 완성하세요(뼈대가 있습니다).\n'
     '   - `status` 가 500 이상이거나 `dur_ms` 가 1000 이상이면 **모두** 남기고 `"sample_rate": 1` 을 붙입니다.\n'
     '   - 그 밖의 줄은 `zlib.crc32(request_id.encode()) % 10 == 0` 인 것만 남기고 `"sample_rate": 10` 을 붙입니다.\n'
     '   - 원래 필드는 그대로 둡니다.\n'
     '2. 오늘 로그를 줄여 `/var/log/shop/access-sampled.log` 에 쓰세요.\n'
     '3. 줄인 로그의 `sample_rate` 를 모두 더한 값(추정한 전체 요청 수)을 `/tmp/estimate.txt` 에 쓰세요. 원래 줄 수와 비교해 보세요.\n\n'
     '채점은 `sample.py` 를 새로 만든 다른 로그로도 돌려 봅니다.',
     '무작위(`random`)로 고르면 같은 요청의 다른 줄(게이트웨이·앱)이 따로 버려져 이어 볼 수 없습니다. request_id 해시로 고르면 어느 서버에서 돌려도 같은 요청을 함께 남깁니다.',
     SAMPLE_SOL + "\n"
     "# 줄마다 sample_rate 를 남겨야 나중에 count 대신 sum(sample_rate) 로 원래 규모를 추정할 수 있다. 오류 줄을 표본에 맡기면 드문 오류가 통째로 사라진다.\n"
     "# 단, 남긴 오류는 1 배라서 sample_rate 를 무시하고 줄 수로 오류율을 구하면 오류율이 약 10 배로 부풀어 보인다",
     S6,
     [chk('sample.py 가 새 로그에서도 규칙대로 남긴다', run('sample', 'filter')),
      chk('오늘 로그를 규칙대로 줄였다', run('sample', 'file')),
      chk('줄인 로그로 다시 센 전체 요청 수가 맞다', run('sample', 'estimate'))])

b.choice('큐를 소비하는 작업자 풀에 먼저 붙일 지표',
         'HTTP 요청은 받지 않고 메시지 큐에서 작업을 꺼내 처리하는 작업자 20개짜리 풀이 있습니다. "밀리고 있나"를 가장 먼저 알려 줄 지표 묶음은 무엇일까요?',
         '요청을 받지 않는 쪽은 자원(작업자 자리) 관점에서 봅니다.',
         ['바쁜 작업자 비율, 큐 길이와 가장 오래 기다린 작업의 나이, 실패한 작업 수',
          '작업자 프로세스마다 HTTP 초당 요청 수·5xx 비율·응답 지연 p99 를 재서 RED 로 합친다',
          '작업자 서버의 CPU 평균 사용률을 1분마다 재서, 80% 를 넘으면 밀리는 것으로 본다',
          '작업자마다 /healthz 응답 코드와 응답 시간을 1초마다 재서 연속 실패 횟수를 센다'], 0,
         '요청을 받지 않는 작업자 풀은 USE 로 봅니다. 사용률은 바쁜 작업자 비율, 포화는 큐 길이와 가장 오래 기다린 작업의 나이(사용자가 느끼는 지연), 오류는 실패한 작업 수입니다. '
         '받는 HTTP 요청이 없으니 RED 의 요청 지표는 비어 있고, CPU 평균은 I/O 를 기다리는 작업자를 바쁘지 않다고 보여 줄 수 있습니다. 헬스체크는 프로세스가 살아 있는지만 알려 줍니다.')

b.fill('바른 오류율 PromQL',
       '서비스 전체의 서버 오류 비율입니다. 빈칸을 고르세요.',
       '분자는 서버 잘못, 분모는 받은 요청 전부입니다.',
       'sum(rate(http_requests_total{code=~"{0}"}[5m])) / sum(rate({1}[5m]))',
       ['5..', 'http_requests_total', '4..|5..', 'http_requests_total{code="200"}'], [0, 1],
       '분자는 서버가 잘못한 5xx 만, 분모는 코드와 상관없이 받은 모든 요청입니다. 분모를 200 만으로 하면 오류가 늘수록 분모가 줄어 비율이 과장되고 201·204 같은 성공이 빠집니다. '
       '4xx 를 분자에 넣으면 스캐너의 404 나 요청 제한 429 처럼 서버가 정상적으로 거절한 요청까지 오류로 셉니다. 또 sum 으로 먼저 합친 뒤 나눠야 인스턴스마다 요청 수에 맞는 무게가 실립니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /var/log/shop
head -n 3 access.log

# R: ? 뒤와 끝의 숫자 id 를 떼고 경로마다 줄 수를 센다
grep -o '"path": "[^"?]*' access.log | sed 's/[0-9]*$//' | sort | uniq -c

# E: 5xx 줄만 같은 방법으로 센다. 비율 = 5xx 수 / 요청 수 × 100
grep '"status": 5' access.log | grep -o '"path": "[^"?]*' | sed 's/[0-9]*$//' | sort | uniq -c

# D: 경로마다 dur_ms 를 작은 것부터 늘어놓고 ceil(0.95 × 요청 수)번째 줄을 본다.
# /api/orders 는 82건이라 78번째다. 나머지 경로도 이름과 번째 수만 바꿔 되풀이한다
grep '"/api/orders' access.log | grep -o 'dur_ms": [0-9]*' | cut -d' ' -f2 | sort -n | sed -n '78p'

cat > /tmp/red.txt <<'EOF'
/api/cart 127 0.0 12
/api/items/{id} 227 0.0 44
/api/orders 82 14.6 90
/api/search 115 1.7 633
EOF

# RED 는 요청을 받는 서비스라면 무엇이든 처음 붙일 세 값이다(얼마나 오나, 얼마나 실패하나, 얼마나 걸리나). 경로 틀로 묶지 않으면 레이블 값이 id 만큼 늘어 시계열이 폭발한다.
# 평균 대신 p95 를 쓰는 것은 느린 소수 요청(검색·주문의 꼬리)이 평균에 묻히기 때문이다''',
    2: EX + '''# 열 이름은 첫 줄에 있다. 볼 열만 고른다 (3 qcur, 5 scur, 7 slim, 14 econ, 15 eresp)
echo "show stat" | nc -U /run/haproxy.sock | cut -d, -f1,2,3,5,7,14,15

# U = s1 줄의 scur / slim × 100,  S = BACKEND 줄의 qcur,  E = s1 줄의 econ + eresp
cat > /tmp/use.txt <<'EOF'
auth 100 6 0
catalog 0 0 0
review 0 0 0
image 0 0 4
EOF

# 자리가 꽉 찼고(U) 줄까지 서 있는(S) backend 가 포화된 곳이다
echo auth > /tmp/use-busy.txt

# USE 는 자원(여기서는 서버 자리) 쪽에서 본다. 사용률이 100% 라는 것만으로는 부족하고, 줄 선 요청(qcur)이 있어야 사용자가 기다리는 포화다.
# 포트가 닫힌 backend 는 사용률이 0 이라 한가해 보이지만 econ 이 쌓인다. 세 값을 함께 봐야 '한가함'과 '고장'을 가른다''',
    3: EX + '''cat /srv/lab/targets.txt

# 지금 값: 세 인스턴스의 버킷을 le 가 같은 것끼리 더한다 (첫 칸 이름이 같은 줄끼리 둘째 칸을 더한다)
for a in 127.0.0.1:9246 127.0.0.1:9236 127.0.0.1:9202; do curl -s $a/metrics; done | awk '/_bucket/ {s[$1] += $2} END {for (k in s) print s[k], k}' | sort -n

# 10분 전 값도 똑같이 더한다
cat /srv/lab/scrape-10m-ago/*.prom | awk '/_bucket/ {s[$1] += $2} END {for (k in s) print s[k], k}' | sort -n

# 같은 le 끼리 (지금 - 10분 전)을 구한다. 전체(+Inf)는 112396 - 108356 = 4040 이고 순위는 0.99 × 4040 = 3999.60 이다.
# 순위가 처음 들어가는 버킷은 le=1(4018개), 바로 앞은 0.5(3946개)이다. 그 사이를 비율로 나눈다
python3 -c 'print(0.5 + (1 - 0.5) * (3999.60 - 3946) / (4018 - 3946))'
echo 0.8722 > /tmp/p99.txt

# rate 를 먼저, 그다음 sum by (le), 마지막에 histogram_quantile 순서다. 인스턴스별 p99 를 구해 평균 내면 틀린 값이 된다(백분위는 더하거나 평균 낼 수 없다).
# 보간은 버킷 안이 고르게 퍼졌다고 가정한 추정이라, 버킷이 넓으면 오차도 크다. SLO 경계에 버킷 경계를 두는 이유다''',
    4: EX + '''cat /srv/lab/targets.txt /srv/lab/dashboard.promql
curl -s 127.0.0.1:9316/metrics | grep code=
curl -s 127.0.0.1:9346/metrics | grep code=
curl -s 127.0.0.1:9304/metrics | grep code=

# 바른값: 세 인스턴스의 5xx 를 모두 더해, 세 인스턴스의 모든 요청 수로 나눈다
python3 -c 'print(100 * (30 + 15 + 50) / (8386 + 55 + 8934))'

# 패널값: 인스턴스마다 (4xx + 5xx) / 200 수 를 구해 셋을 평균 낸다
python3 -c 'print(100 * (413/7275 + 18/34 + 375/8036) / 3)'

echo "0.55 21.09" > /tmp/errrate.txt

# 바른 오류율은 sum(rate(shop_requests_total{code=~"5.."}[1h])) / sum(rate(shop_requests_total[1h])) 이다. 분모는 성공만이 아니라 모든 요청이고, 4xx(없는 주소·요청 제한)는 클라이언트 쪽 일이다.
# 합한 뒤 나누면 요청이 많은 인스턴스가 그만큼 무게를 갖는다. 막 뜬 인스턴스 하나의 몇 건이 전체 오류율을 끌어올리지 않는다''',
    5: '''curl -s 127.0.0.1:8090/metrics        # 프로브와 /metrics 요청이 섞여 있다

# 셀 때 나눈다: 프로브는 따로 세고, /metrics 는 세지 않고, 나머지만 지금처럼 센다
```edit /srv/lab/app.py
             body, code = b'not found\\n', 404
-        count(path if code != 404 else 'other', str(code))
+        if path in ('/healthz', '/ready'):
+            with LOCK:
+                PROBES[path] = PROBES.get(path, 0) + 1
+        elif path != '/metrics':
+            count(path if code != 404 else 'other', str(code))
```

# 프로브 수를 담을 자리를 만들고, /metrics 에 함께 낸다
```edit /srv/lab/app.py
 COUNTS = {}            # (route, code) -> 횟수
+PROBES = {}            # 프로브 경로 -> 횟수
```

```edit /srv/lab/app.py
         out.append('app_http_requests_total{route="%s",code="%s"} %d' % (route, code, n))
+    out.append('# HELP app_probe_requests_total Health and readiness probes.')
+    out.append('# TYPE app_probe_requests_total counter')
+    for path, n in sorted(PROBES.items()):
+        out.append('app_probe_requests_total{path="%s"} %d' % (path, n))
     return '\\n'.join(out) + '\\n'
```

sh /srv/lab/run-app.sh
sleep 1; curl -s 127.0.0.1:8090/api/items; curl -s 127.0.0.1:8090/metrics

# 프로브·긁기 요청은 늘 빠르고 늘 성공해서, 사용자 요청과 섞이면 오류율·지연을 좋아 보이게 만든다. 셀 때부터 나눠 두면 대시보드에서 매번 빼는 식을 쓰지 않아도 된다.
# 아예 세지 않으면 프로브가 멈춘 것을 못 본다. 그래서 따로 센다''',
    6: '''# 문제가 되는 줄은 모두 남기고(1), 나머지는 10줄에 하나만 남긴다(10). 나머지 9줄은 continue 로 버린다
```edit /srv/lab/sample.py
     r = json.loads(line)
-    # TODO: 규칙대로 남길지 정하고 sample_rate 를 붙인다
+    if r['status'] >= 500 or r['dur_ms'] >= 1000:
+        r['sample_rate'] = 1
+    elif zlib.crc32(r['request_id'].encode()) % 10 == 0:
+        r['sample_rate'] = 10
+    else:
+        continue
     print(json.dumps(r))
```

python3 /srv/lab/sample.py < /var/log/shop/access-today.log > /var/log/shop/access-sampled.log
wc -l /var/log/shop/access-today.log /var/log/shop/access-sampled.log

# sample_rate 는 줄의 맨 끝에 있다. 그 수만 뽑아 더한다
grep -o 'sample_rate": [0-9]*' /var/log/shop/access-sampled.log | awk '{s += $2} END {print s}' > /tmp/estimate.txt
cat /tmp/estimate.txt

# 줄마다 sample_rate 를 남겨야 나중에 count 대신 sum(sample_rate) 로 원래 규모를 추정할 수 있다. 오류 줄을 표본에 맡기면 드문 오류가 통째로 사라진다.
# 단, 남긴 오류는 1 배라서 sample_rate 를 무시하고 줄 수로 오류율을 구하면 오류율이 약 10 배로 부풀어 보인다''',
})

if __name__ == '__main__':
    preview(b)
