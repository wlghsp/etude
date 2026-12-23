import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1453: 관측 단원 146(장애 대응) 손연습 2 — 세트 1219 뒤에 둔다(104 상황집 → 1217·1219 손연습 다음).
# 근거: 2026-12-17 관측 분야 새 세트 지시. 단원 146 의 실습은 1217(카디널리티·스크레이프 시간 초과·알림 폭주·level 레이블·시계)과 1219(로그로 좁히기)뿐이다.
# 샌드박스 linux: Prometheus 바이너리는 없다. python3 로 만든 진짜 exporter·로그 생성기·수집기를 띄우고 curl·awk·/proc 로 다룬다.
# 비교한 세트: 104(타깃 DOWN·빈 쿼리·라우트·promtool 퀴즈와 손연습), 1217:2(느린 exporter 에 scrape_timeout 늘리기 — 여기서는 exporter 안의 어느 수집기·경로가 느린지 찾아 빼고 timeout 은 그대로),
#   1217:4(로그 형식이 바뀌어 레이블 빠짐 — 여기서는 메트릭 이름·레이블이 바뀌어 대시보드가 빔), 1217:5(시계 어긋남), 1219:6(로그 시각을 어떻게 남길지 퀴즈 — 여기서는 시간대가 다른 세 로그를 UTC 로 맞춰 직접 줄 세움),
#   1219:3(로그 저장소를 채운 서비스·이벤트를 바이트로 — 여기서는 지금 빨리 커지는 로그를 재고 다시 읽기로 level 을 내리고 비움), 103:5·9(for 개념·for 달기), 1218:3(소진 속도 알림이 켜지고 꺼지는 시각 — 분당 집계),
#   700:8·708:1(리눅스: tail -F, mv 로 치운 로그에 계속 쓰는 프로세스 — 여기서는 inode·위치 파일로 따라 읽는 수집기를 고치고 빠짐·중복 없이 보냈는지 채점).
#   새 각도: 수집기별·경로별 소요 시간 메트릭으로 느린 곳 찾기, 옛·새 /metrics 를 HELP 로 짝지어 대시보드 식 고치기, 위치 파일(inode+offset) 수집기의 회전 뒤 누락,
#   디버그 로그 폭주를 재시작 없이 다시 읽기(HUP)로 끄고 지우지 않고 비우기, 시간대 맞추기, 평가 주기·for·group_wait 로 알림 도착 시각 계산.
# 값은 실행마다 무작위이고 정답과 원본 사본은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다). 채점은 dash 에서 python3 로 돈다.


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


CHK = r'''import configparser, glob, json, os, re, signal, subprocess, sys, time, urllib.request
def fail(msg): print(msg); sys.exit(1)
def ans(): return json.load(open('/var/tmp/.lab_answer.json'))
def lines(path):
    if not os.path.exists(path): fail(path + ' 이 없습니다')
    return [l.strip() for l in open(path) if l.strip()]
def fetch(url, t):
    try: return urllib.request.urlopen(url, timeout=t).read().decode()
    except Exception as e: fail(url + ' 에서 %s 초 안에 응답을 받지 못했습니다: %s' % (t, e))

def t_exact(path):
    v = lines(path)
    if len(v) != 1 or v[0] != str(ans()['answer']): fail('값이 다릅니다')

def t_seq(path):
    v = [' '.join(l.split()) for l in lines(path)]
    if v != ans()['rows']: fail('줄 목록이나 순서가 다릅니다')

# ---------- 1 느린 수집기
def t_slow(mode):
    a = ans(); c = configparser.ConfigParser()
    try: c.read('/etc/lab-exporter.ini')
    except configparser.Error as e: fail('설정을 읽지 못했습니다: ' + str(e))
    try:
        en = [x.strip() for x in c['collectors']['enabled'].split(',') if x.strip()]
        paths = [x.strip() for x in c['dirsize']['paths'].split(',') if x.strip()]
    except KeyError as e: fail('설정에 ' + str(e) + ' 가 없습니다')
    if mode == 'conf':
        if sorted(en) != sorted(a['enabled']): fail('켜 둔 수집기 목록이 바뀌었습니다 (dirsize 를 통째로 끄면 다른 경로의 크기도 사라집니다)')
        if sorted(paths) != sorted(p for p in a['paths'] if p != a['slow']): fail('경로 목록이 맞지 않습니다')
        return
    t = fetch('http://127.0.0.1:9100/metrics', 1.5)
    for p in a['paths']:
        if p != a['slow'] and ('lab_dir_size_bytes{path="%s"}' % p) not in t: fail(p + ' 의 크기 메트릭이 없습니다')

# ---------- 2 이름이 바뀐 메트릭
def series():
    t = fetch('http://127.0.0.1:9400/metrics', 3); out = {}
    for l in t.splitlines():
        m = re.match(r'^([a-zA-Z_:][a-zA-Z0-9_:]*)(?:\{(.*)\})?\s+\S+$', l)
        if m: out.setdefault(m.group(1), []).append(dict(re.findall(r'(\w+)="([^"]*)"', m.group(2) or '')))
    return out
def sels(expr):
    out = []
    for m in re.finditer(r'\b(shop_[a-zA-Z0-9_:]*)\s*(\{([^}]*)\})?', expr):
        ms = re.findall(r'([a-zA-Z_]\w*)\s*(=~|!~|!=|=)\s*"((?:[^"\\]|\\.)*)"', m.group(3) or '')
        out.append((m.group(1), ms))
    return out
def picked(vals, op, v):
    if op == '=': return {x for x in vals if x == v}
    if op == '!=': return {x for x in vals if x != v}
    try: r = re.compile(v)
    except re.error: fail('정규식을 읽지 못했습니다: ' + v)
    if op == '=~': return {x for x in vals if r.fullmatch(x)}
    return {x for x in vals if not r.fullmatch(x)}
def panels():
    try: d = json.load(open('/srv/grafana/shop.json'))
    except Exception as e: fail('대시보드 JSON 을 읽지 못했습니다: ' + str(e))
    out = {}
    for p in d.get('panels') or []:
        ts = p.get('targets') or []
        if len(ts) != 1 or not isinstance(ts[0].get('expr'), str): fail('패널마다 식이 하나 있어야 합니다: ' + str(p.get('title')))
        out[p.get('title')] = ts[0]['expr']
    if sorted(out) != sorted(ans()['titles']): fail('패널 제목 목록이 바뀌었습니다')
    return out
def nows(s): return re.sub(r'\s+', '', s)
def t_dash(mode):
    P = panels(); S = series()
    if mode == 'names':
        for title, e in P.items():
            ss = sels(e)
            if not ss: fail(title + ': 메트릭이 없습니다')
            for name, ms in ss:
                if name not in S: fail('%s: %s 는 지금 /metrics 에 없습니다' % (title, name))
                for k, op, v in ms:
                    vals = {x[k] for x in S[name] if k in x}
                    if not vals: fail('%s: %s 에 레이블 %s 가 없습니다' % (title, name, k))
                    if not picked(vals, op, v): fail('%s: %s%s"%s" 에 맞는 시계열이 없습니다' % (title, k, op, v))
            for grp in re.findall(r'\b(?:by|without)\s*\(([^)]*)\)', e):
                for k in [x.strip() for x in grp.split(',') if x.strip()]:
                    if not any(k in x for name, ms in ss for x in S[name]): fail('%s: 묶는 레이블 %s 가 그 메트릭에 없습니다' % (title, k))
        return
    a = ans()
    def need(title, name, fns):
        e = P[title]
        if name not in [n for n, ms in sels(e)]: fail(title + ': 이 패널이 보던 값의 새 이름을 쓰지 않습니다')
        for f in fns:
            if f not in nows(e): fail(title + ': 원래 식의 ' + f + ' 가 사라졌습니다')
        return e
    need('초당 요청', 'shop_http_requests_total', ['sum(', 'rate('])
    e = need('5xx 비율', 'shop_http_requests_total', ['sum(', 'rate(', '/'])
    ss = [x for x in sels(e) if x[0] == 'shop_http_requests_total']
    codes = {x['code'] for x in S['shop_http_requests_total']}
    five = {c for c in codes if c.startswith('5')}
    def sel_codes(ms):
        got = set(codes)
        for k, op, v in ms:
            if k == 'code': got &= picked(codes, op, v)
        return got
    if len(ss) != 2 or sorted(sel_codes(ms) == five for n, ms in ss) != [False, True] or sorted(sel_codes(ms) == codes for n, ms in ss) != [False, True]:
        fail('5xx 비율: 분자는 5xx 응답 코드 전부, 분모는 모든 요청이어야 합니다')
    need('p95 지연', 'shop_request_duration_seconds_bucket', ['histogram_quantile(0.95', 'rate(', 'by(le)'])
    e = need('메일 큐 길이', 'shop_queue_length', [])
    if not any(n == 'shop_queue_length' and {v for k, op, v in ms if k == 'queue' and op == '='} == {'mail'} for n, ms in sels(e)): fail('메일 큐 길이: queue="mail" 만 골라야 합니다')
    if nows(P['재고 갱신 실패']) != nows(a['stock']): fail('재고 갱신 실패: 바뀌지 않은 메트릭의 식까지 바뀌었습니다')

# ---------- 3 회전 뒤 수집기
def t_ship(mode):
    a = ans()
    if mode == 'conf':
        kv = dict(re.findall(r'(?m)^\s*(\w+)\s*=\s*(\S+)\s*$', open('/etc/shipper.conf').read()))
        if kv.get('follow') != 'name': fail('follow 가 name 이 아닙니다')
        if kv.get('path') != '/var/log/app/app.log' or kv.get('output') != '/var/spool/shipper/sent.log': fail('path 나 output 이 바뀌었습니다')
        return
    def src(): return [l for f in glob.glob('/var/log/app/app.log*') for l in open(f).read().splitlines() if l]
    def sent():
        s = open('/var/spool/shipper/sent.log').read().splitlines() if os.path.exists('/var/spool/shipper/sent.log') else []
        if len(s) != len(set(s)): fail('같은 줄을 두 번 보냈습니다')
        return set(s)
    sent()
    subprocess.run(['/usr/local/bin/rotate-app-log'], check=True)
    time.sleep(1.2)
    want = set(src())
    for i in range(40):
        miss = want - sent()
        if not miss: return
        time.sleep(0.2)
    fail('보내지 못한 줄이 %d 개 있습니다 (예: %s)' % (len(miss), sorted(miss)[0]))

# ---------- 4 디버그 로그 폭주
def t_flood(mode):
    a = ans(); bad = a['bad']
    if mode == 'level':
        for n, lv in a['levels'].items():
            t = open('/etc/svc/%s.conf' % n).read()
            m = re.search(r'(?m)^\s*level\s*=\s*(\w+)\s*$', t)
            got = m.group(1) if m else None
            if n == bad and got != 'info': fail(n + ' 의 level 이 info 가 아닙니다')
            if n != bad and got != lv: fail(n + ' 의 설정이 바뀌었습니다')
        return
    if mode == 'pid':
        for n, pid in a['pids'].items():
            try: os.kill(pid, 0)
            except OSError: fail(n + ' 의 원래 프로세스(PID %d)가 없습니다. 재시작하지 말고 설정을 다시 읽게 하세요' % pid)
            if 'svc.py' not in open('/proc/%d/cmdline' % pid).read(): fail(n + ' 의 원래 프로세스가 아닙니다')
        return
    log = '/var/log/svc/%s.log' % bad
    if not os.path.exists(log): fail(log + ' 이 없습니다 (지우면 서비스는 지워진 파일에 계속 쓰고 공간도 돌아오지 않습니다)')
    if mode == 'quiet':
        s0 = os.path.getsize(log); time.sleep(1.5)
        if os.path.getsize(log) - s0 > 5000: fail(bad + ' 로그가 아직 빠르게 커집니다')
        return
    if os.path.getsize(log) > 1000000: fail(bad + ' 로그가 아직 1MB 를 넘습니다')
    pid = a['pids'][bad]
    fds = [os.readlink('/proc/%d/fd/%s' % (pid, f)) for f in os.listdir('/proc/%d/fd' % pid)]
    if log not in fds: fail(bad + ' 가 ' + log + ' 에 쓰고 있지 않습니다 (지운 파일에 쓰고 있으면 공간이 돌아오지 않습니다)')
    for n, size in a['sizes'].items():
        if os.path.getsize('/var/log/svc/%s.log' % n) < size: fail(n + ' 의 로그까지 줄었습니다')

if __name__ == '__main__':
    t = sys.argv[1]; m = sys.argv[2] if len(sys.argv) > 2 else ''
    {'exact': t_exact, 'seq': t_seq, 'slow': t_slow, 'dash': t_dash, 'ship': t_ship, 'flood': t_flood}[t](m)
'''

PREP = ("cd /; pkill -f '^python3 /srv/lab/' 2>/dev/null; sleep 0.2; rm -rf /srv/lab /srv/prom /srv/am /srv/grafana /srv/data /srv/uploads /mnt/archive /etc/svc /etc/lab-exporter.ini /etc/shipper.conf "
        "/var/log/app /var/log/svc /var/log/edge /var/log/pay /var/log/partner /var/spool/shipper /var/lib/shipper /usr/local/bin/rotate-app-log /tmp/*.txt /var/tmp/.lab_*; mkdir -p /srv/lab /srv/prom; "
        + put('/var/tmp/.lab_chk.py', CHK))


def setup(py):
    return PREP + ' && ' + put('/var/tmp/.s.py', py) + ' && python3 /var/tmp/.s.py; rc=$?; rm -f /var/tmp/.s.py; exit $rc'


def run(task, arg=''):
    return f'python3 /var/tmp/.lab_chk.py {task} {arg}'.strip()


START = r'''
def start(args, port=None, pidfile=None, out='/dev/null'):
    import socket, subprocess, time
    p = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=open(out, 'a'), stderr=subprocess.STDOUT, start_new_session=True)
    if pidfile: open(pidfile, 'w').write('%d\n' % p.pid)
    if port:
        for i in range(60):
            try: socket.create_connection(('127.0.0.1', port), 1).close(); return p.pid
            except OSError: time.sleep(0.1)
        raise SystemExit('port %d did not open' % port)
    return p.pid
'''

# ---------- 1 느린 수집기
EXP1 = r'''import configparser, os, signal, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
# 작은 node exporter. /etc/lab-exporter.ini 의 수집기를 긁을 때마다 돌린다. SIGHUP 을 받으면 설정을 다시 읽는다.
CONF = '/etc/lab-exporter.ini'
cfg = {}
def load(*a):
    c = configparser.ConfigParser(); c.read(CONF)
    cfg['enabled'] = [x.strip() for x in c['collectors']['enabled'].split(',') if x.strip()]
    cfg['paths'] = [x.strip() for x in c['dirsize']['paths'].split(',') if x.strip()]
load(); signal.signal(signal.SIGHUP, load)
def slow(p):
    # 응답이 느린 네트워크 저장소(NFS)를 흉내 낸다: 이 경로를 훑으면 몇 초씩 멈춘다
    try: s = open('/var/tmp/.lab_slow').read().split()
    except OSError: return
    if p.rstrip('/') == s[0]: time.sleep(float(s[1]))
def cpu():
    f = open('/proc/stat').readline().split()
    names = ['user', 'nice', 'system', 'idle', 'iowait', 'irq', 'softirq', 'steal']
    return ['# HELP lab_cpu_seconds_total Seconds the CPUs spent in each mode.', '# TYPE lab_cpu_seconds_total counter'] + \
           ['lab_cpu_seconds_total{mode="%s"} %.2f' % (n, int(v) / 100) for n, v in zip(names, f[1:9])]
def meminfo():
    m = dict(l.split(':', 1) for l in open('/proc/meminfo'))
    return ['# HELP lab_memory_available_bytes Memory available for new work.', '# TYPE lab_memory_available_bytes gauge',
            'lab_memory_available_bytes %d' % (int(m['MemAvailable'].split()[0]) * 1024)]
def dirsize():
    out = ['# HELP lab_dir_size_bytes Bytes used by files under each path.', '# TYPE lab_dir_size_bytes gauge']
    scan = ['# HELP lab_dir_scan_seconds Time spent walking each path.', '# TYPE lab_dir_scan_seconds gauge']
    for p in cfg['paths']:
        t0 = time.time(); slow(p); n = 0
        for d, ds, fs in os.walk(p):
            for f in fs:
                try: n += os.path.getsize(os.path.join(d, f))
                except OSError: pass
        out.append('lab_dir_size_bytes{path="%s"} %d' % (p, n)); scan.append('lab_dir_scan_seconds{path="%s"} %.4f' % (p, time.time() - t0))
    return out + scan
COLL = {'cpu': cpu, 'meminfo': meminfo, 'dirsize': dirsize}
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path != '/metrics':
            self.send_response(404); self.end_headers(); return
        out, dur = [], ['# HELP lab_exporter_collector_duration_seconds Time each collector took in this scrape.', '# TYPE lab_exporter_collector_duration_seconds gauge']
        for c in cfg['enabled']:
            t0 = time.time(); out += COLL[c](); dur.append('lab_exporter_collector_duration_seconds{collector="%s"} %.4f' % (c, time.time() - t0))
        b = ('\n'.join(out + dur) + '\n').encode()
        self.send_response(200); self.send_header('Content-Type', 'text/plain; version=0.0.4'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
ThreadingHTTPServer(('127.0.0.1', 9100), H).serve_forever()
'''
START1 = '''#!/bin/sh
# exporter 를 띄운다 (이미 떠 있으면 먼저 끈다)
[ -f /run/lab-exporter.pid ] && kill "$(cat /run/lab-exporter.pid)" 2>/dev/null && sleep 0.5
setsid python3 /srv/lab/exporter.py </dev/null >>/var/log/lab-exporter.log 2>&1 &
echo $! > /run/lab-exporter.pid
'''
S1 = setup(START + r'''import base64, json, os, random
open('/srv/lab/exporter.py', 'w').write(base64.b64decode('EXPB64').decode())
open('/srv/lab/start-exporter.sh', 'w').write(base64.b64decode('STB64').decode()); os.chmod('/srv/lab/start-exporter.sh', 0o755)
paths = ['/srv/data', '/var/log', '/srv/uploads', '/mnt/archive']
for p in paths:
    os.makedirs(p, exist_ok=True)
    for i in range(random.randint(2, 5)): open(os.path.join(p, 'f%d.bin' % i), 'wb').write(os.urandom(random.randint(1000, 90000)))
slow = random.choice(paths); d = round(random.uniform(3.5, 5.5), 1)
open('/var/tmp/.lab_slow', 'w').write('%s %s\n' % (slow, d))
open('/etc/lab-exporter.ini', 'w').write('[collectors]\nenabled = cpu, meminfo, dirsize\n\n[dirsize]\n# 크기를 잴 폴더. 쉼표로 나눈다\npaths = %s\n' % ', '.join(paths))
open('/srv/prom/prometheus.yml', 'w').write("global:\n  scrape_interval: 15s\n\nscrape_configs:\n  - job_name: node\n    scrape_timeout: 3s\n    static_configs:\n      - targets: ['127.0.0.1:9100']\n")
open('/srv/prom/prometheus.log', 'w').write(''.join('ts=2026-12-17T09:%02d:%02d.%03dZ caller=scrape.go:1384 level=debug component="scrape manager" scrape_pool=node target=http://127.0.0.1:9100/metrics msg="Scrape failed" err="Get \\"http://127.0.0.1:9100/metrics\\": context deadline exceeded"\n' % (i // 4, i * 15 % 60, random.randint(0, 999)) for i in range(8)))
json.dump({'slow': slow, 'paths': paths, 'enabled': ['cpu', 'meminfo', 'dirsize']}, open('/var/tmp/.lab_answer.json', 'w'))
start(['python3', '/srv/lab/exporter.py'], 9100, '/run/lab-exporter.pid', '/var/log/lab-exporter.log')
'''.replace('EXPB64', base64.b64encode(EXP1.encode()).decode()).replace('STB64', base64.b64encode(START1.encode()).decode()))

# ---------- 2 이름이 바뀐 메트릭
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
DASH = {"title": "shop", "schemaVersion": 39, "panels": [
    {"id": 1, "type": "timeseries", "title": "초당 요청", "targets": [{"refId": "A", "expr": "sum(rate(shop_http_requests[5m]))"}]},
    {"id": 2, "type": "timeseries", "title": "5xx 비율", "targets": [{"refId": "A", "expr": "sum(rate(shop_http_requests{status=\"5xx\"}[5m])) / sum(rate(shop_http_requests[5m]))"}]},
    {"id": 3, "type": "timeseries", "title": "p95 지연", "targets": [{"refId": "A", "expr": "histogram_quantile(0.95, sum by (le) (rate(shop_latency_seconds_bucket[5m])))"}]},
    {"id": 4, "type": "stat", "title": "메일 큐 길이", "targets": [{"refId": "A", "expr": "max(shop_queue_depth{queue=\"mail\"})"}]},
    {"id": 5, "type": "timeseries", "title": "재고 갱신 실패", "targets": [{"refId": "A", "expr": "sum(rate(shop_stock_sync_failures_total[5m]))"}]}]}
S2 = setup(START + r'''import base64, json, os, random
open('/srv/lab/exporter.py', 'w').write(base64.b64decode('STB64').decode())
os.makedirs('/srv/grafana'); dash = json.loads(base64.b64decode('DASHB64').decode())
open('/srv/grafana/shop.json', 'w').write(json.dumps(dash, ensure_ascii=False, indent=2) + '\n')
H = {'req': 'HTTP requests handled.', 'lat': 'HTTP request latency in seconds.', 'q': 'Messages waiting in each outgoing queue.', 'stock': 'Failed stock sync runs.'}
def hist(name, extra):
    out = ['# HELP %s %s' % (name, H['lat']), '# TYPE %s histogram' % name]; c = 0
    for le in ('0.05', '0.1', '0.25', '0.5', '1', '2.5', '+Inf'):
        c += random.randint(10, 900); out.append('%s_bucket{%sle="%s"} %d' % (name, extra, le, c))
    return out + ['%s_sum{%s} %.2f' % (name, extra.rstrip(','), c * random.uniform(0.1, 0.4)), '%s_count{%s} %d' % (name, extra.rstrip(','), c)]
v1 = ['# HELP shop_http_requests ' + H['req'], '# TYPE shop_http_requests counter']
v1 += ['shop_http_requests{method="%s",status="%s"} %d' % (m, s, random.randint(10, 90000)) for m in ('GET', 'POST') for s in ('2xx', '4xx', '5xx')]
v1 += hist('shop_latency_seconds', '')
v1 += ['# HELP shop_queue_depth ' + H['q'], '# TYPE shop_queue_depth gauge'] + ['shop_queue_depth{queue="%s"} %d' % (q, random.randint(0, 300)) for q in ('mail', 'sms', 'push')]
v1 += ['# HELP shop_stock_sync_failures_total ' + H['stock'], '# TYPE shop_stock_sync_failures_total counter', 'shop_stock_sync_failures_total %d' % random.randint(0, 50)]
codes = ['200', '201', '404'] + random.sample(['500', '502', '503', '504'], 2)
v2 = ['# HELP shop_build_info Build version of the shop.', '# TYPE shop_build_info gauge', 'shop_build_info{version="2.0.0"} 1']
v2 += ['# HELP shop_http_requests_total ' + H['req'], '# TYPE shop_http_requests_total counter']
v2 += ['shop_http_requests_total{method="%s",code="%s"} %d' % (m, c, random.randint(10, 90000)) for m in ('GET', 'POST') for c in codes]
v2 += hist('shop_request_duration_seconds', 'route="/api",')
v2 += ['# HELP shop_queue_length ' + H['q'], '# TYPE shop_queue_length gauge'] + ['shop_queue_length{queue="%s"} %d' % (q, random.randint(0, 300)) for q in ('mail', 'sms', 'push')]
v2 += ['# HELP shop_stock_sync_failures_total ' + H['stock'], '# TYPE shop_stock_sync_failures_total counter', 'shop_stock_sync_failures_total %d' % random.randint(0, 50)]
open('/srv/lab/metrics-v1.txt', 'w').write('# 업그레이드 전(v1.9) curl -s 127.0.0.1:9400/metrics 결과\n' + '\n'.join(v1) + '\n')
open('/var/tmp/.lab_m2.prom', 'w').write('\n'.join(v2) + '\n')
json.dump({'titles': [p['title'] for p in dash['panels']], 'stock': dash['panels'][4]['targets'][0]['expr']}, open('/var/tmp/.lab_answer.json', 'w'))
start(['python3', '/srv/lab/exporter.py', '9400', '/var/tmp/.lab_m2.prom'], 9400)
'''.replace('STB64', base64.b64encode(STATIC.encode()).decode()).replace('DASHB64', base64.b64encode(json.dumps(DASH, ensure_ascii=False).encode()).decode()))

# ---------- 3 회전 뒤 수집기
WRITER = r'''import datetime, random, time
# 주문을 처리하며 줄마다 로그 파일을 열어 덧붙이는 앱 (회전되면 다음 줄부터 새 파일에 쓴다)
seq = random.randint(100000, 900000)
while True:
    seq += 1
    with open('/var/log/app/app.log', 'a') as f:
        f.write('%s INFO seq=%d order handled\n' % (datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%S.%fZ'), seq))
    time.sleep(0.2)
'''
SHIPPER = r'''import glob, json, os, re, time
# 작은 로그 수집기 (Promtail·Fluent Bit 의 따라 읽기를 흉내 낸 것). 읽은 줄을 output 에 덧붙이고 (inode, offset) 을 positions 에 적는다.
# follow = descriptor : 처음 연 파일 하나를 끝까지 붙들고 읽는다
# follow = name       : 경로의 inode 가 바뀌면(회전) 옛 파일을 끝까지 읽은 뒤 새 파일로 옮긴다. 시작할 때 positions 의 inode 를 회전된 파일에서 찾아 남은 줄부터 읽는다
cfg = dict(re.findall(r'(?m)^\s*(\w+)\s*=\s*(\S+)\s*$', open('/etc/shipper.conf').read()))
path, follow, posf, outp = cfg['path'], cfg.get('follow', 'descriptor'), cfg['positions'], cfg['output']
try: pos = json.load(open(posf))
except (OSError, ValueError): pos = {}
out = open(outp, 'ab')
def save(ino, off):
    json.dump({'path': path, 'inode': ino, 'offset': off}, open(posf + '.tmp', 'w')); os.replace(posf + '.tmp', posf)
def pump(f, ino, buf):
    data = f.read()
    if data:
        buf += data; i = buf.rfind(b'\n')
        if i >= 0:
            out.write(buf[:i + 1]); out.flush(); buf = buf[i + 1:]
            save(ino, f.tell() - len(buf))
    return bool(data), buf
if follow == 'name' and pos:
    found = False  # 회전된 파일을 오래된 것(번호가 큰 것)부터 보며, 읽던 파일은 남은 곳부터, 그 뒤에 회전된 파일은 처음부터 읽는다
    for cand in sorted(glob.glob(path + '.[0-9]*'), key=lambda p: -int(p.rsplit('.', 1)[1])):
        ci = os.stat(cand).st_ino
        if found or ci == pos.get('inode'):
            g = open(cand, 'rb'); g.seek(pos['offset'] if not found else 0); pump(g, ci, b''); g.close(); found = True
f = open(path, 'rb'); ino = os.fstat(f.fileno()).st_ino
if pos.get('inode') == ino: f.seek(pos['offset'])
save(ino, f.tell())
buf = b''
while True:
    got, buf = pump(f, ino, buf)
    if got: continue
    if follow == 'name':
        try: st = os.stat(path)
        except FileNotFoundError: st = None
        if st and st.st_ino != ino:
            got, buf = pump(f, ino, buf); f.close()
            f = open(path, 'rb'); ino = st.st_ino; buf = b''; save(ino, 0); continue
    time.sleep(0.2)
'''
ROTATE = '''#!/bin/sh
# logrotate 의 create 방식 흉내: 옛 파일은 이름만 app.log.1 로 바꾸고(번호를 하나씩 민다) 빈 app.log 를 새로 만든다
cd /var/log/app || exit 1
for i in 8 7 6 5 4 3 2 1; do [ -f app.log.$i ] && mv app.log.$i app.log.$((i + 1)); done
mv app.log app.log.1
: > app.log
'''
START3 = '''#!/bin/sh
# 수집기를 띄운다 (이미 떠 있으면 먼저 끈다)
[ -f /run/shipper.pid ] && kill "$(cat /run/shipper.pid)" 2>/dev/null && sleep 0.5
setsid python3 /srv/lab/shipper.py </dev/null >>/var/log/shipper.log 2>&1 &
echo $! > /run/shipper.pid
'''
S3 = setup(START + r'''import base64, json, os, time
for d in ('/var/log/app', '/var/spool/shipper', '/var/lib/shipper'): os.makedirs(d, exist_ok=True)
for n, k, x in (('/srv/lab/writer.py', 'WRB64', 0o644), ('/srv/lab/shipper.py', 'SHB64', 0o644), ('/usr/local/bin/rotate-app-log', 'ROB64', 0o755), ('/srv/lab/start-shipper.sh', 'STB64', 0o755)):
    open(n, 'w').write(base64.b64decode(k).decode()); os.chmod(n, x)
open('/etc/shipper.conf', 'w').write('# 수집기 설정\npath = /var/log/app/app.log\nfollow = descriptor\npositions = /var/lib/shipper/positions.json\noutput = /var/spool/shipper/sent.log\n')
open('/var/log/app/app.log', 'w').close()
start(['python3', '/srv/lab/writer.py'], pidfile='/run/app-writer.pid')
time.sleep(0.5)
start(['python3', '/srv/lab/shipper.py'], pidfile='/run/shipper.pid', out='/var/log/shipper.log')
time.sleep(1.5)
ino = os.stat('/var/log/app/app.log').st_ino
os.system('/usr/local/bin/rotate-app-log')
time.sleep(1.5)
json.dump({'answer': ino}, open('/var/tmp/.lab_answer.json', 'w'))
'''.replace("'WRB64'", repr(base64.b64encode(WRITER.encode()).decode())).replace("'SHB64'", repr(base64.b64encode(SHIPPER.encode()).decode()))
   .replace("'ROB64'", repr(base64.b64encode(ROTATE.encode()).decode())).replace("'STB64'", repr(base64.b64encode(START3.encode()).decode())))

# ---------- 4 디버그 로그 폭주
SVC = r'''import os, random, signal, sys, time
# 작은 서비스. /etc/svc/이름.conf 의 level 을 따른다. SIGHUP 을 받으면 설정을 다시 읽는다. 로그 파일은 시작할 때 한 번 연다
name = sys.argv[1]
def level(*a):
    global LV
    for l in open('/etc/svc/%s.conf' % name):
        k, _, v = l.partition('=')
        if k.strip() == 'level': LV = v.strip()
level(); signal.signal(signal.SIGHUP, level)
log = open('/var/log/svc/%s.log' % name, 'a', buffering=1)
n = 0
while True:
    n += 1
    if LV == 'debug':
        for i in range(40):
            log.write('%s DEBUG %s cache probe key=item:%d hit=%s payload=%s\n' % (time.strftime('%Y-%m-%dT%H:%M:%S'), name, random.randint(1, 99999), random.choice(['true', 'false']), 'x' * 60))
    if n % 10 == 0:
        log.write('%s INFO %s handled batch=%d\n' % (time.strftime('%Y-%m-%dT%H:%M:%S'), name, n))
    time.sleep(0.05)
'''
S4 = setup(START + r'''import base64, json, os, random, time
os.makedirs('/etc/svc'); os.makedirs('/var/log/svc')
open('/srv/lab/svc.py', 'w').write(base64.b64decode('SVB64').decode())
names = random.sample(['report', 'mailer', 'search', 'billing', 'thumbnail'], 3)
bad, big = names[0], names[1]
levels = {n: ('debug' if n == bad else 'info') for n in names}
for n in names:
    open('/etc/svc/%s.conf' % n, 'w').write('# %s 서비스 설정. 바꾼 뒤 kill -HUP 으로 다시 읽힌다\nport = %d\nlevel = %s\n' % (n, random.randint(8100, 8199), levels[n]))
    size = {bad: random.randint(5, 8), big: random.randint(12, 16)}.get(n, random.randint(1, 3)) * 1000000
    line = ('2026-12-16T23:00:00 %s %s handled batch=1 ' % ('DEBUG' if n == bad else 'INFO', n)).ljust(99, '.') + '\n'
    open('/var/log/svc/%s.log' % n, 'w').write(line * (size // 100))
pids = {n: start(['python3', '/srv/lab/svc.py', n], pidfile='/run/svc-%s.pid' % n) for n in names}
time.sleep(0.5)
json.dump({'bad': bad, 'levels': levels, 'pids': pids, 'sizes': {n: os.path.getsize('/var/log/svc/%s.log' % n) for n in names if n != bad}}, open('/var/tmp/.lab_answer.json', 'w'))
'''.replace('SVB64', base64.b64encode(SVC.encode()).decode()))

# ---------- 5 시간대가 다른 로그
S5 = setup(r'''import datetime, json, os, random
for d in ('edge', 'pay', 'partner'): os.makedirs('/var/log/' + d)
U = datetime.timezone.utc; KST = datetime.timezone(datetime.timedelta(hours=9)); EST = datetime.timezone(datetime.timedelta(hours=-5))
base = datetime.datetime(2026, 12, 15, 0, 50, 0, tzinfo=U) + datetime.timedelta(seconds=random.randint(0, 1800))
order = 'ORD-%05d' % random.randint(10000, 99999)
seq = ['edge', 'pay', 'partner', 'pay', 'partner', 'edge']
if random.random() < 0.5: seq = ['edge', 'partner', 'pay', 'partner', 'pay', 'edge']
seq.insert(random.randint(1, 5), random.choice(['pay', 'partner']))
STEP = {'edge': ['POST /orders/%s/pay', 'GET /orders/%s/status'], 'pay': ['authorize', 'capture', 'receipt'], 'partner': ['reserve', 'confirm', 'ship']}
ev, t = [], base
for s in seq:
    t += datetime.timedelta(seconds=random.randint(2, 25), milliseconds=random.randint(0, 999))
    ev.append((t, s, order))
others = ['ORD-%05d' % random.randint(10000, 99999) for i in range(12)]
for o in others:
    if o == order: continue
    for i in range(random.randint(2, 4)):
        ev.append((base + datetime.timedelta(seconds=random.randint(-200, 400), milliseconds=random.randint(0, 999)), random.choice(['edge', 'pay', 'partner']), o))
L = {'edge': [], 'pay': [], 'partner': []}; cnt = {}
for t, s, o in sorted(ev):
    k = cnt[(s, o)] = cnt.get((s, o), -1) + 1
    if s == 'edge':
        p = STEP['edge'][min(k, 1)] % o
        L[s].append('10.0.%d.%d - - [%s] "%s HTTP/1.1" %d %d' % (random.randint(0, 9), random.randint(2, 250), t.astimezone(KST).strftime('%d/%b/%Y:%H:%M:%S %z'), p, 200, random.randint(80, 900)))
    elif s == 'pay':
        L[s].append(json.dumps({'ts': t.strftime('%Y-%m-%dT%H:%M:%S.') + '%03dZ' % (t.microsecond // 1000), 'order': o, 'event': STEP['pay'][min(k, 2)], 'ok': True}))
    else:
        L[s].append('%s INFO order=%s step=%s' % (t.astimezone(EST).strftime('%Y-%m-%d %H:%M:%S %z'), o, STEP['partner'][min(k, 2)]))
open('/var/log/edge/access.log', 'w').write('\n'.join(L['edge']) + '\n')
open('/var/log/pay/pay.jsonl', 'w').write('\n'.join(L['pay']) + '\n')
open('/var/log/partner/partner.log', 'w').write('\n'.join(L['partner']) + '\n')
rows = ['%s %s' % (t.strftime('%Y-%m-%dT%H:%M:%SZ'), s) for t, s, o in sorted(ev) if o == order]
json.dump({'rows': rows, 'order': order}, open('/var/tmp/.lab_answer.json', 'w'))
open('/srv/lab/ORDER', 'w').write(order + '\n')
''')

# ---------- 6 알림 도착 시각
S6 = setup(r'''import json, os, random
os.makedirs('/srv/am')
def fmt(s): return '10:%02d:%02d' % (s // 60, s % 60)
while True:
    FOR = random.choice([2, 3, 4]); GW = random.choice([30, 60])
    v = {t: random.randint(30, 90) for t in range(0, 1800, 15)}
    m1 = random.choice([1, 2, 3])
    for t in range(m1 * 60, (m1 + FOR + 1) * 60, 15): v[t] = random.randint(110, 180)
    v[(m1 + 1) * 60 + 15] = random.randint(60, 95)
    m2 = m1 + FOR + 3 + random.randint(0, 2); s2 = m2 * 60 + random.choice([0, 15, 30, 45])
    for t in range(s2, min(1800, s2 + (FOR + 6) * 60), 15): v[t] = random.randint(110, 180)
    for t in random.sample([t for t in range(s2 + 15, s2 + (FOR + 1) * 60, 15) if t % 60 != 15], random.randint(1, 2)): v[t] = random.randint(60, 98)
    def sim(gw):
        act = None
        for m in range(30):
            e = m * 60 + 20; ok = v[m * 60 + 15] > 100
            if not ok: act = None; continue
            if act is None: act = e
            if e - act >= FOR * 60: return e + gw
    def naive():
        run = None
        for t in range(0, 1800, 15):
            if v[t] > 100:
                run = t if run is None else run
                if t - run >= FOR * 60: return t + GW
            else: run = None
    a = sim(GW)
    if a and a < 1800 and a != sim(0) and a != naive(): break
open('/srv/prom/queue_depth.txt', 'w').write('# 2026-12-17 queue_depth{queue="orders"} 의 샘플 (15초마다 긁음)\n' + ''.join('%s %d\n' % (fmt(t), v[t]) for t in range(0, 1800, 15)))
open('/srv/prom/prometheus.yml', 'w').write('global:\n  scrape_interval: 15s\n  evaluation_interval: 1m\n\nrule_files:\n  - rules.yml\n')
open('/srv/prom/rules.yml', 'w').write('groups:\n  - name: queue\n    rules:\n      - alert: OrderQueueBacklog\n        expr: queue_depth{queue="orders"} > 100\n        for: %dm\n        labels:\n          severity: page\n' % FOR)
open('/srv/am/alertmanager.yml', 'w').write('route:\n  receiver: oncall\n  group_by: [alertname]\n  group_wait: %ds\n  group_interval: 5m\n  repeat_interval: 4h\n\nreceivers:\n  - name: oncall\n    webhook_configs:\n      - url: http://pager.example.com/hook\n' % GW)
json.dump({'answer': fmt(a)}, open('/var/tmp/.lab_answer.json', 'w'))
''')

b = SetBuilder(1453, '관측 장애 손연습 2: 느린 수집기 찾아 빼기, 이름이 바뀐 메트릭과 빈 대시보드, 회전 뒤 놓친 로그, 디버그 로그 폭주, 시간대가 다른 로그, 늦게 오는 알림',
               '관측 도구 자체가 말썽일 때를 손으로 풀어 봅니다. exporter 안에서 어느 수집기와 경로가 긁기를 늦추는지 찾아 빼고, 업그레이드로 이름과 레이블이 바뀐 메트릭에 맞춰 대시보드 식을 고치고, '
               '로그 회전 뒤 옛 파일을 붙든 수집기를 inode 로 확인해 빠짐·중복 없이 고치고, 디스크를 채우는 디버그 로그를 재시작 없이 끄고 비우고, 시간대가 다른 세 로그를 UTC 로 줄 세우고, '
               '평가 주기·for·group_wait 로 알림이 실제로 도착하는 시각을 계산합니다. exporter·수집기·서비스는 python 으로 만든 진짜 프로세스입니다.',
               'linux', '관측', 146, 1453, '🧯',
               [{"title": "Prometheus 알림 규칙 (for)", "url": "https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/"},
                {"title": "Alertmanager 설정 (group_wait)", "url": "https://prometheus.io/docs/alerting/latest/configuration/"},
                {"title": "Promtail positions", "url": "https://grafana.com/docs/loki/latest/send-data/promtail/configuration/#positions"},
                {"title": "Prometheus 메트릭 이름 짓기", "url": "https://prometheus.io/docs/practices/naming/"}], 1453)
b.use_case = '수집이 느려지거나, 대시보드가 비거나, 로그가 빠지거나 디스크를 채우거나, 알림이 늦게 올 때 관측 도구 쪽 원인을 직접 짚고 고칠 수 있어요.'

# 1
b.nt('긁기를 늦추는 수집기와 경로 찾아 빼기',
     'Prometheus 가 `127.0.0.1:9100` exporter 를 긁을 때마다 시간 초과가 납니다(`/srv/prom/prometheus.log`, `scrape_timeout: 3s`). exporter 는 `/etc/lab-exporter.ini` 에 적힌 수집기(`cpu`, `meminfo`, `dirsize`)를 긁을 때마다 돌리고, '
     '`dirsize` 는 `paths` 의 폴더마다 크기를 잽니다. 그중 하나는 응답이 느린 네트워크 저장소입니다.\n\n'
     '1. 시간 제한을 넉넉히 주고 직접 긁어, exporter 가 내는 소요 시간 메트릭으로 **어느 경로**가 느린지 찾으세요.\n'
     '2. 그 경로만 `paths` 에서 빼세요. 다른 경로의 크기는 계속 재야 하니 `dirsize` 수집기를 통째로 끄면 안 됩니다. Prometheus 설정(`scrape_timeout`)은 그대로 둡니다.\n'
     '3. exporter 가 설정을 다시 읽게 하세요(`kill -HUP`, PID 는 `/run/lab-exporter.pid`. 다시 띄우려면 `/srv/lab/start-exporter.sh`). 고친 뒤에는 긁기가 1초 안에 끝나야 합니다.',
     '`curl -s -m 15 주소` 는 15초까지 기다립니다. 결과에서 `_seconds` 로 끝나는 메트릭을 보세요. 수집기별 시간과 경로별 시간이 따로 있습니다.',
     "curl -s -m 15 -o /tmp/m.out -w '걸린 초: %{time_total}\\n' 127.0.0.1:9100/metrics\n"
     "grep -E '^lab_(exporter_collector_duration|dir_scan)_seconds' /tmp/m.out\n"
     "slow=$(awk -F'\"' '/^lab_dir_scan_seconds/ { split($3, a, \" \"); if (a[2] > max) { max = a[2]; p = $2 } } END { print p }' /tmp/m.out)\n"
     "echo \"느린 경로: $slow\"\n"
     "awk -v s=\"$slow\" -F' *= *' '/^paths/ { n = split($2, a, / *, */); o = \"\"; for (i = 1; i <= n; i++) if (a[i] != s) o = o (o == \"\" ? \"\" : \", \") a[i]; print \"paths = \" o; next } { print }' /etc/lab-exporter.ini > /tmp/ini && cat /tmp/ini > /etc/lab-exporter.ini\n"
     "cat /etc/lab-exporter.ini\n"
     "kill -HUP $(cat /run/lab-exporter.pid); sleep 0.5\n"
     "curl -s -m 2 -o /dev/null -w '걸린 초: %{time_total}\\n' 127.0.0.1:9100/metrics\n"
     "curl -s -m 2 127.0.0.1:9100/metrics | grep '^lab_dir_size_bytes'\n\n"
     "# timeout 만 늘리면 매 긁기가 몇 초씩 걸리고, 저장소가 아예 멈추면 다시 실패한다. 수집기별 소요 시간(node_exporter 의 node_scrape_collector_duration_seconds)으로 범인을 찾는다.\n"
     "# 실제 node_exporter 에서는 --collector.filesystem.mount-points-exclude 로 멈춘 NFS 마운트를 빼는 것이 같은 처방이다",
     S1,
     [chk('느린 경로만 빠지고 수집기·다른 경로는 그대로다', run('slow', 'conf')),
      chk('exporter 가 1초 안에 응답하고 남은 경로의 크기를 낸다', run('slow', 'fast'))])

# 2
b.nt('이름과 레이블이 바뀐 메트릭에 맞춰 빈 대시보드 고치기',
     'exporter 를 v2.0 으로 올린 뒤 Grafana 대시보드 `/srv/grafana/shop.json` 의 패널 다섯 개 가운데 네 개가 비었습니다. 업그레이드 전 `/metrics` 결과는 `/srv/lab/metrics-v1.txt` 에 있고, 지금 exporter 는 `127.0.0.1:9400/metrics` 에서 돌고 있습니다.\n\n'
     '옛 메트릭과 새 메트릭을 짝지어 각 패널의 `expr` 를 고치세요. 패널이 보여 주던 뜻(초당 요청, 5xx 비율, p95, 메일 큐, 재고 갱신 실패)은 그대로여야 하고, 함수(`sum`, `rate`, `histogram_quantile` 등)와 구간 `[5m]` 도 그대로 둡니다. '
     '레이블 이름이나 값의 모양이 바뀐 곳도 맞추세요. 바뀌지 않은 패널은 건드리지 않습니다. JSON 형식이 깨지지 않게 하세요(`python3 -m json.tool 파일` 은 JSON 을 읽어 보기 좋게 찍고, 깨졌으면 오류를 냅니다).',
     '이름이 바뀌어도 `# HELP` 설명은 같습니다. 두 결과의 `# HELP` 줄을 나란히 놓아 보세요. 레이블은 각 메트릭의 샘플 줄을 직접 보면 됩니다.',
     "grep '^# HELP' /srv/lab/metrics-v1.txt; echo ---; curl -s 127.0.0.1:9400/metrics | grep '^# HELP'\n"
     "curl -s 127.0.0.1:9400/metrics | grep '^shop_http_requests_total'\n"
     "grep '\"expr\"' /srv/grafana/shop.json\n"
     "sed -i -e 's/shop_http_requests{status=\\\\\"5xx\\\\\"}/shop_http_requests_total{code=~\\\\\"5..\\\\\"}/' \\\n"
     "  -e 's/shop_http_requests\\[/shop_http_requests_total[/g' -e 's/shop_latency_seconds_bucket/shop_request_duration_seconds_bucket/' \\\n"
     "  -e 's/shop_queue_depth{/shop_queue_length{/' /srv/grafana/shop.json\n"
     "grep '\"expr\"' /srv/grafana/shop.json\n"
     "python3 -m json.tool /srv/grafana/shop.json > /dev/null && echo json ok\n\n"
     "# counter 는 _total 로 끝나게, 단위는 이름에 붙이게 바뀌는 업그레이드가 흔하다. status=\"5xx\" 처럼 묶인 값이 code=\"503\" 처럼 풀리면 정규식 =~\"5..\" 로 고른다.\n"
     "# 다시 비지 않게 absent(메트릭) 알림이나 대시보드 식 검사(promtool, 대시보드 lint)를 배포 단계에 둔다",
     S2,
     [chk('식의 메트릭·레이블·값이 모두 지금 /metrics 에 있다', run('dash', 'names')),
      chk('패널마다 뜻이 같은 새 메트릭을 쓰고 바뀌지 않은 패널은 그대로다', run('dash', 'panels'))])

# 3
b.nt('로그 회전 뒤 옛 파일을 붙든 수집기 고치기',
     '`/var/log/app/app.log` 를 읽어 보내는 수집기(`/srv/lab/shipper.py`, 설정 `/etc/shipper.conf`, PID `/run/shipper.pid`)가 있습니다. 보낸 줄은 `/var/spool/shipper/sent.log` 에 쌓이고, 어디까지 읽었는지는 `/var/lib/shipper/positions.json` 에 inode 와 offset 으로 적습니다. '
     '조금 전 로그가 회전(`/usr/local/bin/rotate-app-log`: `app.log` → `app.log.1`, 새 `app.log`)된 뒤로 새 줄이 하나도 보내지지 않습니다.\n\n'
     '1. 수집기가 지금 실제로 열고 읽는 파일의 **inode 번호**를 `/proc` 에서 찾아 `/tmp/reading_inode.txt` 에 쓰세요.\n'
     '2. 설정의 `follow` 를 `name`(경로를 따라가기)으로 바꾸고 수집기를 다시 띄우세요(`/srv/lab/start-shipper.sh`). `positions.json` 은 지우지 마세요.\n\n'
     '채점은 로그를 한 번 더 회전시킨 뒤, 지금까지 쓰인 모든 줄(`app.log*`)이 **빠짐없이, 한 번씩만** 보내졌는지 봅니다.',
     '`ls -l /proc/PID/fd` 는 프로세스가 연 파일을 보여 주고, `ls -i` 나 `stat -c %i` 는 inode 번호를 보여 줍니다. 이름이 바뀌어도 열린 파일의 inode 는 그대로입니다.',
     "ls -l /proc/$(cat /run/shipper.pid)/fd\n"
     "ls -i /var/log/app/; cat /var/lib/shipper/positions.json; echo\n"
     "stat -L -c %i /proc/$(cat /run/shipper.pid)/fd/* 2>/dev/null | while read i; do ls -i /var/log/app | awk -v i=$i '$1 == i { print i }'; done > /tmp/reading_inode.txt\n"
     "cat /tmp/reading_inode.txt\n"
     "sed -i 's/^follow = descriptor/follow = name/' /etc/shipper.conf\n"
     "/srv/lab/start-shipper.sh; sleep 1.5\n"
     "sort /var/spool/shipper/sent.log | uniq -d | wc -l; cat /var/log/app/app.log* | wc -l; wc -l < /var/spool/shipper/sent.log\n\n"
     "# 파일을 붙들고(descriptor) 읽는 수집기는 회전 뒤에도 이름이 바뀐 옛 inode 만 본다. 경로를 따라가는(name, tail -F 와 같은 뜻) 수집기는 inode 가 바뀌면 옛 파일을 끝까지 읽고 새 파일로 옮긴다.\n"
     "# positions 를 지우면 처음부터 다시 읽어 중복이 생기거나, 끝에서 시작해 빠짐이 생긴다. copytruncate 회전은 자르는 순간 쓴 줄을 잃을 수 있어 수집기와 함께 쓰지 않는다",
     S3,
     [chk('수집기가 읽고 있던 파일의 inode 를 찾았다', run('exact', '/tmp/reading_inode.txt')),
      chk('follow 가 name 이고 나머지 설정은 그대로다', run('ship', 'conf')),
      chk('회전을 한 번 더 해도 모든 줄을 빠짐없이 한 번씩 보낸다', run('ship', 'sent'))])

# 4
b.nt('디스크를 채우는 디버그 로그를 재시작 없이 끄고 비우기',
     '`/var/log/svc/` 의 로그가 디스크를 빠르게 채우고 있습니다. 서비스 세 개(`/srv/lab/svc.py 이름`, PID 는 `/run/svc-이름.pid`, 설정 `/etc/svc/이름.conf`)가 각자 `이름.log` 에 씁니다. 누군가 장애를 보다가 한 서비스의 `level` 을 `debug` 로 바꿔 두고 잊었습니다.\n\n'
     '1. 지금 **가장 빨리 커지는** 로그를 찾으세요(가장 큰 파일과 다를 수 있습니다).\n'
     '2. 그 서비스의 `level` 을 `info` 로 바꾸고, 서비스를 **다시 띄우지 말고** `kill -HUP` 으로 설정을 다시 읽게 하세요. 진행 중인 작업이 있어 재시작하면 안 됩니다.\n'
     '3. 그 로그 파일이 차지한 공간을 비우세요. 서비스는 계속 같은 파일에 써야 합니다. 다른 서비스의 로그와 설정은 건드리지 않습니다.',
     '`ls -l` 을 몇 초 간격으로 두 번 찍어 크기 차이를 비교하세요. 프로세스가 열어 둔 파일을 지우는 것과 내용만 비우는 것이 디스크 공간과 서비스에 어떻게 다른지 생각해 보세요.',
     "ls -l /var/log/svc/; sleep 2; ls -l /var/log/svc/\n"
     "bad=$(for f in /var/log/svc/*.log; do echo \"$(stat -c %s $f) $f\"; done > /tmp/a.out; sleep 2; for f in /var/log/svc/*.log; do echo \"$(stat -c %s $f) $f\"; done > /tmp/b.out\n"
     "  paste /tmp/a.out /tmp/b.out | awk '{ print $3 - $1, $2 }' | sort -rn | head -n 1 | sed 's#.*/##; s#\\.log##')\n"
     "echo \"범인: $bad\"\n"
     "sed -i 's/^level = debug/level = info/' /etc/svc/$bad.conf\n"
     "kill -HUP $(cat /run/svc-$bad.pid); sleep 0.5\n"
     ": > /var/log/svc/$bad.log\n"
     "sleep 2; ls -l /var/log/svc/\n\n"
     "# 크기를 비울 때는 rm 이 아니라 truncate(: > 파일, truncate -s 0) 를 쓴다. 서비스가 O_APPEND 로 열어 두었으니 다음 줄부터 파일 앞에서 다시 쓴다.\n"
     "# 디버그 수준은 기한을 정해 켜고, 로그 크기·증가 속도를 메트릭으로 보고 알림을 건다(node_filesystem_avail_bytes 의 predict_linear 등)",
     S4,
     [chk('그 서비스만 level 이 info 이고 다른 설정은 그대로다', run('flood', 'level')),
      chk('세 서비스 모두 원래 프로세스 그대로 돌고 있다', run('flood', 'pid')),
      chk('그 로그가 더는 빠르게 커지지 않는다', run('flood', 'quiet')),
      chk('그 로그 공간을 비웠고 서비스는 같은 파일에 계속 쓴다', run('flood', 'space'))])

# 5
b.nt('시간대가 다른 세 로그를 UTC 로 줄 세우기',
     '주문 하나가 이상하게 처리되어 세 시스템의 로그를 맞춰 보려 합니다. 주문 번호는 `/srv/lab/ORDER` 에 있습니다. 세 로그는 시각을 남기는 방식이 다릅니다.\n\n'
     '- `/var/log/edge/access.log`: 웹 서버 형식 `[15/Dec/2026:10:03:12 +0900]` (한국 시각)\n'
     '- `/var/log/pay/pay.jsonl`: JSON 의 `ts` 가 `2026-12-15T01:03:13.120Z` (UTC, 밀리초까지)\n'
     '- `/var/log/partner/partner.log`: `2026-12-14 20:03:14 -0500` (미국 동부 협력사)\n\n'
     '그 주문이 나오는 줄을 세 로그에서 모두 찾아, 한 줄에 하나씩 `UTC시각 로그이름` 꼴로 **시간 순서대로** `/tmp/timeline.txt` 에 쓰세요. '
     'UTC 시각은 `2026-12-15T01:03:13Z` 처럼 쓰고 초 아래는 버립니다. 로그이름은 `edge`, `pay`, `partner` 중 하나입니다.',
     '`date -u -d \"시각 문자열\"` 은 시간대가 붙은 시각을 읽어 UTC 로 보여 줍니다. 웹 서버 형식은 `date` 가 그대로 읽지 못합니다.',
     "o=$(cat /srv/lab/ORDER)\n"
     "{ grep \"$o\" /var/log/edge/access.log | sed 's/.*\\[\\([0-9]*\\)\\/\\([A-Za-z]*\\)\\/\\([0-9]*\\):\\([0-9:]*\\) \\([-+0-9]*\\)\\].*/\\1 \\2 \\3 \\4 \\5/' | while read d; do echo \"$(date -u -d \"$d\" +%Y-%m-%dT%H:%M:%SZ) edge\"; done\n"
     "  grep \"\\\"$o\\\"\" /var/log/pay/pay.jsonl | sed 's/.*\"ts\": *\"\\([^.\"]*\\)[^\"]*\".*/\\1Z pay/'\n"
     "  grep \"order=$o \" /var/log/partner/partner.log | while read d t z rest; do echo \"$(date -u -d \"$d $t $z\" +%Y-%m-%dT%H:%M:%SZ) partner\"; done\n"
     "} | sort > /tmp/timeline.txt\n"
     "cat /tmp/timeline.txt\n\n"
     "# 같은 형식(ISO 8601, UTC 의 Z)으로 맞추면 글자 순 정렬이 곧 시간 순이 된다. 시간대 없는 지역 시각은 서버 설정을 알아야만 해석된다.\n"
     "# 그래서 로그는 처음부터 UTC 와 오프셋을 함께 남기고, 수집기에서 시각을 파싱해 저장 시각으로 쓴다",
     S5,
     [chk('/tmp/timeline.txt 를 썼다', '[ -s /tmp/timeline.txt ]'),
      chk('그 주문의 줄이 UTC 로 바뀌어 시간 순서대로 있다', run('seq', '/tmp/timeline.txt'))])

# 6
b.nt('평가 주기·for·group_wait 로 알림이 도착한 시각 계산하기',
     '주문 큐가 밀렸는데 당직자 호출이 생각보다 늦게 왔다는 불만이 나왔습니다. 오늘 10시부터의 샘플은 `/srv/prom/queue_depth.txt`(15초마다), 규칙은 `/srv/prom/rules.yml`, Prometheus 설정은 `/srv/prom/prometheus.yml`, Alertmanager 설정은 `/srv/am/alertmanager.yml` 입니다.\n\n'
     '이렇게 동작한다고 봅니다.\n\n'
     '- 규칙 평가는 **매분 20초**(10:00:20, 10:01:20, …)에 돌고, 평가 때는 그 시각 **이전의 가장 최근 샘플** 하나만 봅니다.\n'
     '- 조건이 참이 된 첫 평가에서 알림이 pending 이 되고, 평가 때마다 계속 참이어서 pending 이 된 뒤 `for` 만큼 지난 평가에서 firing 이 됩니다. 한 번이라도 거짓인 평가가 있으면 처음부터 다시 셉니다.\n'
     '- firing 이 된 순간 Alertmanager 로 가고, 새 묶음은 `group_wait` 만큼 기다린 뒤 당직자에게 보냅니다.\n\n'
     '당직자에게 **처음** 알림이 간 시각을 `HH:MM:SS` 로 `/tmp/notify_at.txt` 에 쓰세요.',
     '먼저 평가가 실제로 보는 샘플만 골라 보세요(매분 15초 샘플). 샘플 사이에 잠깐 내려간 값은 평가가 못 봅니다.',
     "grep -E 'for|group_wait|evaluation_interval' /srv/prom/rules.yml /srv/prom/prometheus.yml /srv/am/alertmanager.yml\n"
     "f=$(awk '/for:/ { print $2 + 0 }' /srv/prom/rules.yml); g=$(awk '/group_wait:/ { print $2 + 0 }' /srv/am/alertmanager.yml)\n"
     "awk -v f=$f -v g=$g '/^#/ { next } { split($1, a, \":\"); s = a[2] * 60 + a[3]; if (s % 60 != 15) next; e = s + 5\n"
     "  if ($2 > 100) { if (act == \"\") act = e; if (e - act >= f * 60 && !done) { n = e + g; printf \"10:%02d:%02d\\n\", int(n / 60), n % 60; done = 1 } } else act = \"\" }' /srv/prom/queue_depth.txt > /tmp/notify_at.txt\n"
     "cat /tmp/notify_at.txt\n\n"
     "# 최악의 늦음은 대략 긁기 간격 + 평가 주기 + for + group_wait 이다. for 가 길수록 잡음은 줄지만 늦게 온다.\n"
     "# 평가 순간에 우연히 낮은 값이 걸리면 for 가 처음부터 다시 시작한다. 들쭉날쭉한 값은 max_over_time(...[2m]) 처럼 구간 값으로 판단하게 바꾸기도 한다",
     S6,
     [chk('/tmp/notify_at.txt 에 시각 하나를 썼다', '[ "$(grep -c . /tmp/notify_at.txt 2>/dev/null)" = 1 ]'),
      chk('처음 알림이 간 시각이 맞다', run('exact', '/tmp/notify_at.txt'))])

b.choice('긁기 간격을 늘렸더니 비어 버린 rate 패널',
         'Prometheus 저장 공간을 줄이려고 `scrape_interval` 을 15초에서 1분으로 늘렸더니, `rate(http_requests_total[1m])` 을 쓰는 패널이 빈 그래프가 되었습니다. 메트릭은 잘 수집되고 있습니다. 왜 그럴까요?',
         'rate() 는 구간 안의 샘플 여러 개로 기울기를 계산합니다. 1분 구간에 샘플이 몇 개 들어가는지 세어 보세요.',
         ['1분 구간에 샘플이 하나뿐이라 기울기를 못 구한다. 구간을 긁기 간격의 4배 이상으로 넓힌다',
          '긁기 간격이 바뀌면 카운터가 0 부터 다시 시작해서 처음 몇 시간은 rate 가 빈 값을 돌려준다',
          'rate 는 15초 간격 데이터에만 맞춰져 있어 1분 간격에서는 irate 로 바꿔야만 값이 계산된다',
          '긁기 간격이 1분이면 Prometheus 가 그 메트릭을 오래된(stale) 값으로 보고 쿼리에서 바로 뺀다'], 0,
         'rate() 는 구간 안의 첫 샘플과 마지막 샘플로 증가율을 구하므로 샘플이 두 개 이상 있어야 합니다. 1분 간격으로 긁으면 `[1m]` 안에 샘플이 하나뿐이거나 없어 결과가 빕니다. '
         '구간은 긁기 간격의 4배 이상(여기서는 `[4m]`~`[5m]`)으로 잡거나, Grafana 의 `$__rate_interval` 을 씁니다. irate 도 샘플 두 개가 필요해 같은 문제가 납니다. stale 표시는 5분 동안 새 샘플이 없을 때라 1분 간격과는 관계없습니다.')

b.fill('메트릭이 사라지면 울리는 알림',
       '2번처럼 메트릭 이름이 바뀌어 대시보드가 조용히 비는 일을 막으려 합니다. `shop_http_requests_total` 이 10분 넘게 하나도 없으면 울리는 알림 규칙의 빈칸을 고르세요.',
       '"없음" 을 값 1 짜리 결과로 바꿔 주는 함수가 있습니다. 잠깐 빈 것은 무시하려면 조건이 얼마나 이어져야 하는지 적는 칸이 필요합니다.',
       '- alert: ShopMetricsMissing\n  expr: {0}(shop_http_requests_total{job="shop"})\n  {1}: 10m',
       ['absent', 'count', 'rate', 'for', 'keep_firing_for'], [0, 3],
       '`absent(선택자)` 는 맞는 시계열이 하나도 없을 때 값 1 인 결과를 돌려주고, 하나라도 있으면 빈 결과라 알림이 꺼집니다. `count(...) == 0` 은 시계열이 없으면 결과 자체가 비어 울리지 않습니다. '
       '`for: 10m` 은 조건이 10분 동안 이어져야 firing 이 되게 합니다. `keep_firing_for` 는 조건이 풀린 뒤에도 알림을 더 켜 두는 설정이라 뜻이 반대입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# 시간을 넉넉히 주고 직접 긁어, 경로마다 걸린 시간을 본다
curl -s -m 15 127.0.0.1:9100/metrics | grep lab_dir_scan_seconds

# 몇 초씩 걸리는 /srv/uploads 만 뺀다
```edit /etc/lab-exporter.ini
-paths = /srv/data, /var/log, /srv/uploads, /mnt/archive
+paths = /srv/data, /var/log, /mnt/archive
```

kill -HUP $(cat /run/lab-exporter.pid); sleep 0.5
time curl -s 127.0.0.1:9100/metrics | grep lab_dir_size_bytes

# timeout 만 늘리면 매 긁기가 몇 초씩 걸리고, 저장소가 아예 멈추면 다시 실패한다. 수집기별 소요 시간(node_exporter 의 node_scrape_collector_duration_seconds)으로 범인을 찾는다.
# 실제 node_exporter 에서는 --collector.filesystem.mount-points-exclude 로 멈춘 NFS 마운트를 빼는 것이 같은 처방이다''',
    2: '''# 옛 이름과 새 이름을 설명(HELP)으로 짝짓고, 레이블이 어떻게 바뀌었는지 본다
grep '^# HELP' /srv/lab/metrics-v1.txt
curl -s 127.0.0.1:9400/metrics | grep '^# HELP'
curl -s 127.0.0.1:9400/metrics | grep '^shop_http_requests_total'

# 이름을 바꾸고, status="5xx" 는 code 가 5 로 시작하는 것(code=~"5..")으로 바꾼다
```edit /srv/grafana/shop.json
-          "expr": "sum(rate(shop_http_requests[5m]))"
+          "expr": "sum(rate(shop_http_requests_total[5m]))"
```

```edit /srv/grafana/shop.json
-          "expr": "sum(rate(shop_http_requests{status=\\"5xx\\"}[5m])) / sum(rate(shop_http_requests[5m]))"
+          "expr": "sum(rate(shop_http_requests_total{code=~\\"5..\\"}[5m])) / sum(rate(shop_http_requests_total[5m]))"
```

```edit /srv/grafana/shop.json
-          "expr": "histogram_quantile(0.95, sum by (le) (rate(shop_latency_seconds_bucket[5m])))"
+          "expr": "histogram_quantile(0.95, sum by (le) (rate(shop_request_duration_seconds_bucket[5m])))"
```

```edit /srv/grafana/shop.json
-          "expr": "max(shop_queue_depth{queue=\\"mail\\"})"
+          "expr": "max(shop_queue_length{queue=\\"mail\\"})"
```

python3 -m json.tool /srv/grafana/shop.json > /dev/null && echo ok

# counter 는 _total 로 끝나게, 단위는 이름에 붙이게 바뀌는 업그레이드가 흔하다. status="5xx" 처럼 묶인 값이 code="503" 처럼 풀리면 정규식 =~"5.." 로 고른다.
# 다시 비지 않게 absent(메트릭) 알림이나 대시보드 식 검사(promtool, 대시보드 lint)를 배포 단계에 둔다''',
    3: EX + '''# 수집기가 연 파일은 /proc 의 fd 에 보인다. 이름이 바뀐 옛 파일 app.log.1 을 붙들고 있다
ls -l /proc/$(cat /run/shipper.pid)/fd
ls -i /var/log/app
echo 1810525 > /tmp/reading_inode.txt

```edit /etc/shipper.conf
 path = /var/log/app/app.log
-follow = descriptor
+follow = name
```

/srv/lab/start-shipper.sh; sleep 1.5
cat /var/log/app/app.log* | wc -l; wc -l /var/spool/shipper/sent.log      # 두 수가 비슷하면 따라잡은 것이다

# 파일을 붙들고(descriptor) 읽는 수집기는 회전 뒤에도 이름이 바뀐 옛 inode 만 본다. 경로를 따라가는(name, tail -F 와 같은 뜻) 수집기는 inode 가 바뀌면 옛 파일을 끝까지 읽고 새 파일로 옮긴다.
# positions 를 지우면 처음부터 다시 읽어 중복이 생기거나, 끝에서 시작해 빠짐이 생긴다. copytruncate 회전은 자르는 순간 쓴 줄을 잃을 수 있어 수집기와 함께 쓰지 않는다''',
    4: EX + '''# 2초 사이를 두고 두 번 봐서 가장 많이 커진 파일을 찾는다
ls -l /var/log/svc; sleep 2; ls -l /var/log/svc

```edit /etc/svc/billing.conf
-level = debug
+level = info
```

kill -HUP $(cat /run/svc-billing.pid); sleep 0.5

# 서비스가 열어 둔 파일이라 지우지 않고 내용만 비운다
truncate -s 0 /var/log/svc/billing.log
sleep 2; ls -l /var/log/svc

# 크기를 비울 때는 rm 이 아니라 truncate(: > 파일, truncate -s 0) 를 쓴다. 서비스가 O_APPEND 로 열어 두었으니 다음 줄부터 파일 앞에서 다시 쓴다.
# 디버그 수준은 기한을 정해 켜고, 로그 크기·증가 속도를 메트릭으로 보고 알림을 건다(node_filesystem_avail_bytes 의 predict_linear 등)''',
    5: EX + '''cat /srv/lab/ORDER
grep ORD-81763 /var/log/edge/access.log /var/log/pay/pay.jsonl /var/log/partner/partner.log

# edge(+0900)는 9시간을 빼고, partner(-0500)는 5시간을 더하면 UTC 다. 손으로 헷갈리면 date 에 맡긴다
date -u -d '2026-12-15 10:03:12 +0900' +%Y-%m-%dT%H:%M:%SZ

cat > /tmp/timeline.txt <<'EOF'
2026-12-15T01:17:56Z edge
2026-12-15T01:18:09Z pay
2026-12-15T01:18:13Z partner
2026-12-15T01:18:34Z pay
2026-12-15T01:18:47Z partner
2026-12-15T01:18:56Z pay
2026-12-15T01:19:00Z edge
EOF

# 같은 형식(ISO 8601, UTC 의 Z)으로 맞추면 글자 순 정렬이 곧 시간 순이 된다. 시간대 없는 지역 시각은 서버 설정을 알아야만 해석된다.
# 그래서 로그는 처음부터 UTC 와 오프셋을 함께 남기고, 수집기에서 시각을 파싱해 저장 시각으로 쓴다''',
    6: EX + '''cat /srv/prom/rules.yml /srv/prom/prometheus.yml /srv/am/alertmanager.yml

# 매분 20초의 평가는 바로 앞 15초 샘플을 본다. 그 샘플만 골라 100 을 넘는지 본다
grep ':15 ' /srv/prom/queue_depth.txt

# 처음으로 끊기지 않고 for(2분)를 채우는 구간: 10:06:20 에 pending, 10:08:20 에 firing. 거기에 group_wait 60초를 더한다
echo 10:09:20 > /tmp/notify_at.txt

# 최악의 늦음은 대략 긁기 간격 + 평가 주기 + for + group_wait 이다. for 가 길수록 잡음은 줄지만 늦게 온다.
# 평가 순간에 우연히 낮은 값이 걸리면 for 가 처음부터 다시 시작한다. 들쭉날쭉한 값은 max_over_time(...[2m]) 처럼 구간 값으로 판단하게 바꾸기도 한다''',
}, vi=[4])

if __name__ == '__main__':
    preview(b)
