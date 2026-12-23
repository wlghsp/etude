import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from set1216 import YAML_PY  # 실습 채점용 작은 YAML 읽개(PyYAML 이 이미지에 없다)
# 세트 1217: 관측 단원 146(장애 대응) 실습 — 상황집 104 뒤에 둔다.
# 근거: 2026-12-15 관측 분야 실습 비율 29%. 단원 146 은 104 하나뿐이고 104 는 타깃 DOWN(포트 오타)·빈 쿼리(레이블 오타)·알림 안 옴(라우트 매처)·promtool 문법을 다룬다.
#   백로그 gap_middleware.md P1(카디널리티와 메모리), L1(파싱 실패 로그·레이블), 3차 후보(Prometheus 설정 (2)).
# 샌드박스 linux: Prometheus·Alertmanager·Promtail 은 이미지에 없다. 2번은 진짜로 느린 exporter(python)를 띄워 curl 로 응답 시간을 재고,
#   나머지는 실제 API 출력·설정 형식을 흉내 낸 파일을 읽고 고친다. 채점은 설정을 YAML 로 읽어 실제 규칙을 돌려 본다
#   (Alertmanager 의 묶기·억제를 경보 목록에 적용, Promtail regex 단계를 진짜 로그 줄에 적용, 고친 timeout 으로 exporter 를 실제로 긁기).
# 비교한 세트: 104(위 장애들, 104:4 는 context deadline exceeded 의 뜻을 묻는 퀴즈 — 여기서는 실제로 재고 고친다), 103(group_by·silence 개념 퀴즈, critical 라우팅),
#   90:8(user_id 카디널리티 세기), 1216(같은 회차: metric_relabel 로 버리기·Promtail __path__·positions — 여기서는 원인을 찾는 쪽과 다른 고장),
#   1119:3·4(데이터 없음을 OK 로 보는 감시, 깜빡이는 알림 — 시스템 설계), 428·738·804(시계 개념·NTP 실습은 리눅스 쪽 — 여기서는 node_time_seconds 로 어긋난 서버 찾기).
#   겹치지 않게: TSDB 상태 비교로 늘어난 메트릭·레이블 찾기, 스크레이프 시간 초과 고치기, 알림 폭주를 묶기·억제로 줄이기, 로그 형식이 바뀌어 레이블이 빠짐, 시계 어긋남.
# 값은 실행마다 무작위이고 정답과 원본 사본은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다). 채점은 dash 에서 python3 로 돈다.


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


CHK = r'''import json, os, re, sys, time, urllib.request
exec(open('/var/tmp/.lab_yaml.py').read())
def fail(msg): print(msg); sys.exit(1)
def ans(): return json.load(open('/var/tmp/.lab_answer.json'))
def yload(path):
    if not os.path.exists(path): fail(path + ' 이 없습니다')
    try: return load(open(path).read())
    except YErr as e: fail(path + ' 을 YAML 로 읽지 못했습니다: ' + str(e))
def lines(path):
    if not os.path.exists(path): fail(path + ' 이 없습니다')
    return [l.strip() for l in open(path) if l.strip()]

def t_exact(path):
    v = lines(path)
    if len(v) != 1 or v[0].split() != ans()['answer'].split(): fail('값이 다릅니다')

def t_set(path):
    v = lines(path)
    if len(v) != len(set(v)) or set(v) != set(ans()['answer']): fail('목록이 다릅니다')

# ---------- 2 scrape timeout
def dur(s):
    s = str(s); m = re.fullmatch(r'(?:(\d+)h)?(?:(\d+)m(?!s))?(?:(\d+)s)?(?:(\d+)ms)?', s)
    if not m or not s: fail('기간 형식이 아닙니다: ' + s)
    h, mi, se, ms = (int(x) if x else 0 for x in m.groups())
    return h * 3600 + mi * 60 + se + ms / 1000
def eff(cfg, name):
    g = cfg.get('global') or {}
    js = [j for j in (cfg.get('scrape_configs') or []) if isinstance(j, dict) and j.get('job_name') == name]
    if len(js) != 1: fail('job_name ' + name + ' 이 하나 있어야 합니다')
    j = js[0]; iv = dur(j.get('scrape_interval') or g.get('scrape_interval') or '1m')
    to = dur(j['scrape_timeout']) if j.get('scrape_timeout') else min(dur(g.get('scrape_timeout') or '10s'), iv)
    return j, iv, to
def t_timeout(mode):
    cfg = yload('/srv/prom/prometheus.yml'); a = ans()
    if mode == 'node':
        g = cfg.get('global') or {}
        if str(g.get('scrape_interval')) != '15s' or str(g.get('scrape_timeout')) != '10s': fail('global 이 바뀌었습니다')
        j, iv, to = eff(cfg, 'node')
        if 'scrape_interval' in j or 'scrape_timeout' in j or j.get('static_configs') != [{'targets': ['127.0.0.1:9100']}]: fail('node job 이 바뀌었습니다')
        return
    j, iv, to = eff(cfg, 'batch')
    if j.get('static_configs') != [{'targets': ['127.0.0.1:9300']}]: fail('batch 의 대상이 바뀌었습니다')
    if mode == 'long':
        if to < a['delay'] + 0.9: fail('scrape_timeout 이 실제 응답 시간보다 1초 이상 길지 않습니다')
    elif mode == 'interval':
        if to > iv: fail('scrape_timeout 이 scrape_interval 보다 깁니다 (Prometheus 가 설정을 거부합니다)')
        if iv > 60: fail('scrape_interval 이 1분보다 깁니다')
    else:
        t0 = time.time()
        try: urllib.request.urlopen('http://127.0.0.1:9300/metrics', timeout=min(to, 12)).read()
        except Exception as e: fail('그 timeout 안에 응답을 받지 못했습니다: ' + str(e))

# ---------- 3 알림 묶기·억제
def matcher(s):
    m = re.fullmatch(r'\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*(=~|!~|!=|=)\s*(?:"((?:[^"\\]|\\.)*)"|(\S*))\s*', str(s))
    if not m: fail('매처를 읽지 못했습니다: ' + str(s))
    v = m.group(3) if m.group(3) is not None else m.group(4)
    return (m.group(1), m.group(2), v)
def matchers(r, kind):
    out = [matcher(x) for x in (r.get(kind + '_matchers') or [])]
    out += [(k, '=', str(v)) for k, v in (r.get(kind + '_match') or {}).items()]
    out += [(k, '=~', str(v)) for k, v in (r.get(kind + '_match_re') or {}).items()]
    return out
def ok(lb, ms):
    for k, op, v in ms:
        x = lb.get(k, '')
        if op == '=' and x != v: return False
        if op == '!=' and x == v: return False
        if op == '=~' and not re.fullmatch(v, x): return False
        if op == '!~' and re.fullmatch(v, x): return False
    return True
def route_of(r, lb, gb):
    gb = r.get('group_by', gb)
    for c in (r.get('routes') or []):
        ms = [matcher(x) for x in (c.get('matchers') or [])] + [(k, '=', str(v)) for k, v in (c.get('match') or {}).items()]
        if ok(lb, ms): return route_of(c, lb, gb)
    return id(r), gb
def t_alerts(mode):
    cfg = yload('/srv/am/alertmanager.yml')
    if not isinstance(cfg.get('route'), dict) or cfg['route'].get('receiver') != 'oncall': fail('route 의 receiver 가 바뀌었습니다')
    al = [x['labels'] for x in json.load(open('/var/tmp/.lab_alerts.json'))]
    rules = cfg.get('inhibit_rules') or []
    def inhibited(i):
        t = al[i]
        for r in rules:
            if not ok(t, matchers(r, 'target')): continue
            for k, s in enumerate(al):
                if k != i and ok(s, matchers(r, 'source')) and all(s.get(l, '') == t.get(l, '') for l in (r.get('equal') or [])): return True
        return False
    a = ans(); z = a['zone']
    if mode == 'inhibit':
        if not all(inhibited(i) for i, x in enumerate(al) if x['alertname'] == 'InstanceDown' and x['zone'] == z): fail('구역 장애 때 그 구역의 InstanceDown 이 아직 나갑니다')
        return
    live = [x for i, x in enumerate(al) if not inhibited(i)]
    if mode == 'others':
        if len(live) != a['live']: fail('억제하면 안 되는 알림까지 억제됩니다')
        return
    keys = {}
    for x in live:
        rid, gb = route_of(cfg['route'], x, None)
        gb = gb or []
        key = (rid, tuple(sorted(x.items()))) if '...' in gb else (rid, tuple((l, x.get(l, '')) for l in gb))
        keys[tuple(sorted(x.items()))] = key
    for x in live:
        for y in live:
            same = keys[tuple(sorted(x.items()))] == keys[tuple(sorted(y.items()))]
            if x['alertname'] == y['alertname'] and x['zone'] == y['zone'] and not same: fail('같은 구역의 같은 알림이 따로따로 나갑니다')
            if x['zone'] != y['zone'] and same: fail('다른 구역의 알림이 한 알림으로 섞입니다')
            if x['alertname'] != y['alertname'] and same: fail('다른 알림(alertname)이 한 알림으로 섞입니다')

# ---------- 4 Promtail regex 단계
def stages():
    cfg = yload('/etc/promtail/config.yml')
    js = [j for j in (cfg.get('scrape_configs') or []) if isinstance(j, dict) and j.get('job_name') == 'app']
    if len(js) != 1: fail('job_name app 이 하나 있어야 합니다')
    st = js[0].get('pipeline_stages')
    if not isinstance(st, list): fail('pipeline_stages 목록이 없습니다')
    return st
def t_parser(mode):
    st = stages()
    rx = []
    for s in st:
        if isinstance(s, dict) and isinstance(s.get('regex'), dict):
            e = str(s['regex'].get('expression') or '')
            if re.search(r'\(\?(=|!|<=|<!|>|P=)|\\[1-9]', e): fail('RE2(Go) 가 모르는 문법(앞뒤 살피기·역참조)이 있습니다')
            try: rx.append(re.compile(re.sub(r'\(\?<(?![=!])', '(?P<', e)))
            except re.error as err: fail('expression 을 정규식으로 읽지 못했습니다: ' + str(err))
    if not rx: fail('regex 단계가 없습니다')
    if mode == 'labels':
        if not any(isinstance(s, dict) and isinstance(s.get('labels'), dict) and 'level' in s['labels'] for s in st): fail('labels 단계에 level 이 없습니다')
        return
    want = json.load(open('/var/tmp/.lab_levels.json'))
    for line, lv in zip(open('/var/tmp/.lab_app.log').read().splitlines(), want):
        ex = {}
        for r in rx:
            m = r.search(line)
            if m: ex.update({k: v for k, v in m.groupdict().items() if v is not None})
        if ex.get('level') != lv: fail('level 을 바르게 뽑지 못하는 줄이 있습니다: ' + line)

if __name__ == '__main__':
    t = sys.argv[1]; m = sys.argv[2] if len(sys.argv) > 2 else ''
    {'exact': t_exact, 'set': t_set, 'timeout': t_timeout, 'alerts': t_alerts, 'parser': t_parser}[t](m)
'''

PREP = ("cd /; pkill -f '^python3 /srv/lab/' 2>/dev/null; rm -rf /srv/prom /srv/am /srv/lab /etc/promtail /var/log/app /tmp/*.txt /var/tmp/.lab_*; mkdir -p /srv/prom /srv/lab; "
        + put('/var/tmp/.lab_yaml.py', YAML_PY) + ' && ' + put('/var/tmp/.lab_chk.py', CHK))


def setup(py):
    return PREP + ' && ' + put('/var/tmp/.s.py', py) + ' && python3 /var/tmp/.s.py; rc=$?; rm -f /var/tmp/.s.py; exit $rc'


def run(task, arg=''):
    return f'python3 /var/tmp/.lab_chk.py {task} {arg}'.strip()


# ---------- 1 카디널리티 폭발: 어제와 오늘의 TSDB 상태 비교
S1 = setup(r'''import json, random
metric, label = random.choice([('http_request_duration_seconds_bucket', 'path'), ('app_login_attempts_total', 'user_id'), ('api_calls_total', 'request_id')])
grow = random.randint(45000, 90000); base_cpu = random.choice([96000, 128000, 160000])
M0 = {'node_cpu_seconds_total': base_cpu, metric: random.randint(1500, 2600), 'node_filesystem_avail_bytes': random.randint(4000, 6000),
      'kube_pod_status_phase': random.randint(5000, 9000), 'container_memory_working_set_bytes': random.randint(6000, 12000),
      'node_network_receive_bytes_total': random.randint(3000, 5000), 'up': random.randint(900, 1100), 'http_requests_total': random.randint(2000, 4000)}
M1 = {k: (v + grow if k == metric else int(v * random.uniform(0.97, 1.12))) for k, v in M0.items()}
L0 = {'instance': random.randint(900, 1100), 'pod': random.randint(1500, 3000), '__name__': random.randint(600, 900), 'job': random.randint(20, 40),
      'le': 15, 'cpu': 64, 'mode': 8, 'code': 9, 'device': random.randint(20, 40), label: random.randint(30, 80)}
L1 = {k: (v + int(grow * random.uniform(0.6, 0.9)) if k == label else int(v * random.uniform(1.0, 1.3)) if k in ('pod', 'instance') else v) for k, v in L0.items()}
def dump(path, day, M, L):
    ns = sum(M.values()) + random.randint(20000, 40000)
    out = ['{', '  "status": "success",', '  "data": {', '    "headStats": {"numSeries": %d, "numLabelPairs": %d, "chunkCount": %d},' % (ns, sum(L.values()) * 3, ns * 3),
           '    "seriesCountByMetricName": [']
    items = sorted(M.items(), key=lambda kv: -kv[1])
    out += ['      {"name": "%s", "value": %d}%s' % (k, v, ',' if i < len(items) - 1 else '') for i, (k, v) in enumerate(items)]
    out += ['    ],', '    "labelValueCountByLabelName": [']
    items = sorted(L.items(), key=lambda kv: -kv[1])
    out += ['      {"name": "%s", "value": %d}%s' % (k, v, ',' if i < len(items) - 1 else '') for i, (k, v) in enumerate(items)]
    out += ['    ]', '  }', '}']
    open(path, 'w').write('# curl -s localhost:9090/api/v1/status/tsdb  (%s)\n' % day + '\n'.join(out) + '\n')
dump('/srv/prom/tsdb_1214.json', '2026-12-14 10:00', M0, L0); dump('/srv/prom/tsdb_1215.json', '2026-12-15 10:00', M1, L1)
mem = random.uniform(5, 7)
open('/srv/prom/memory.txt', 'w').write('# process_resident_memory_bytes{job="prometheus"} 를 하루 한 번 본 값 (GiB 로 바꿈)\n' +
    ''.join('2026-12-%02d %.1f\n' % (d, mem + (0.1 * (d - 9) if d < 14 else 0.6 + 3 * (d - 13))) for d in range(9, 16)) +
    '# dmesg: Out of memory: Killed process 1234 (prometheus) 가 2026-12-15 03:12 에 한 번 있었다\n')
json.dump({'answer': metric + ' ' + label}, open('/var/tmp/.lab_answer.json', 'w'))
''')

# ---------- 2 스크레이프 시간 초과 (진짜로 느린 exporter)
EXP = r'''import sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
port, delay = int(sys.argv[1]), float(sys.argv[2])
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        time.sleep(delay)
        b = ('# HELP batch_jobs_pending Jobs waiting.\n# TYPE batch_jobs_pending gauge\nbatch_jobs_pending 17\n' if port == 9300 else
             '# HELP node_load1 1m load average.\n# TYPE node_load1 gauge\nnode_load1 0.42\n').encode()
        self.send_response(200); self.send_header('Content-Type', 'text/plain; version=0.0.4'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
ThreadingHTTPServer(('127.0.0.1', port), H).serve_forever()
'''
PROM2 = """global:
  scrape_interval: 15s
  scrape_timeout: 10s

scrape_configs:
  - job_name: node
    static_configs:
      - targets: ['127.0.0.1:9100']

  - job_name: batch
    scrape_interval: 5s
    scrape_timeout: 2s
    static_configs:
      - targets: ['127.0.0.1:9300']
"""
S2 = setup(r'''import base64, json, random, socket, subprocess, time
open('/srv/lab/exporter.py', 'w').write(base64.b64decode('EXPB64').decode())
open('/srv/prom/prometheus.yml', 'w').write("""PROM2""")
d = round(random.uniform(3.0, 5.5), 1)
for port, delay in ((9100, 0.01), (9300, d)):
    subprocess.Popen(['python3', '/srv/lab/exporter.py', str(port), str(delay)], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
for port in (9100, 9300):
    for i in range(50):
        try: socket.create_connection(('127.0.0.1', port), 1).close(); break
        except OSError: time.sleep(0.1)
log = []
for i in range(6):
    log.append('ts=2026-12-15T10:%02d:%02d.%03dZ caller=scrape.go:1384 level=debug component="scrape manager" scrape_pool=batch target=http://127.0.0.1:9300/metrics msg="Scrape failed" err="Get \\"http://127.0.0.1:9300/metrics\\": context deadline exceeded"' % (i // 12, i * 5 % 60, random.randint(0, 999)))
open('/srv/prom/prometheus.log', 'w').write('\n'.join(log) + '\n')
open('/srv/prom/up.txt', 'w').write('# up 쿼리 결과\nup{instance="127.0.0.1:9100", job="node"}  1\nup{instance="127.0.0.1:9300", job="batch"} 0\n')
json.dump({'delay': d}, open('/var/tmp/.lab_answer.json', 'w'))
'''.replace('EXPB64', base64.b64encode(EXP.encode()).decode()).replace('PROM2', PROM2))

# ---------- 3 알림 폭주
AM = """route:
  receiver: oncall
  group_by: ['alertname', 'instance']
  group_wait: 30s
  group_interval: 5m
  repeat_interval: 4h

receivers:
  - name: oncall
    webhook_configs:
      - url: http://pager.example.com/hook
"""
S3 = setup(r'''import json, os, random
os.makedirs('/srv/am'); open('/srv/am/alertmanager.yml', 'w').write("""AMYML""")
zones = ['zone-a', 'zone-b', 'zone-c', 'zone-d']; random.shuffle(zones); z, y, w = zones[0], zones[1], zones[2]
al = [{'alertname': 'ZoneDown', 'zone': z, 'severity': 'critical'}]
n = random.randint(12, 25)
al += [{'alertname': 'InstanceDown', 'zone': z, 'instance': 'node-%s-%02d.example.com:9100' % (z[-1], i), 'severity': 'critical'} for i in range(1, n + 1)]
m = random.randint(2, 3)
al += [{'alertname': 'InstanceDown', 'zone': y, 'instance': 'node-%s-%02d.example.com:9100' % (y[-1], i), 'severity': 'critical'} for i in random.sample(range(1, 30), m)]
al += [{'alertname': 'HighErrorRate', 'zone': z, 'service': 'checkout', 'severity': 'critical'},
       {'alertname': 'DiskFull', 'zone': w, 'instance': 'node-%s-07.example.com:9100' % w[-1], 'severity': 'warning'}]
random.shuffle(al)
out = [{'labels': a, 'annotations': {}, 'startsAt': '2026-12-15T10:%02d:00Z' % random.randint(0, 5), 'status': {'state': 'active'}} for a in al]
txt = json.dumps(out, indent=1)
open('/srv/am/alerts.json', 'w').write(txt); open('/var/tmp/.lab_alerts.json', 'w').write(txt)
json.dump({'zone': z, 'live': len(al) - n}, open('/var/tmp/.lab_answer.json', 'w'))
'''.replace('AMYML', AM))

# ---------- 4 로그 형식이 바뀌어 level 레이블이 빠짐
PT4 = """server:
  http_listen_port: 9080
  grpc_listen_port: 0

positions:
  filename: /var/lib/promtail/positions.yaml

clients:
  - url: http://loki.example.com:3100/loki/api/v1/push

scrape_configs:
  - job_name: app
    static_configs:
      - targets: [localhost]
        labels:
          job: app
          __path__: /var/log/app/app.log
    pipeline_stages:
      - regex:
          expression: '^(?P<ts>\\S+ \\S+) (?P<level>[A-Z]+) (?P<msg>.*)$'
      - labels:
          level:
"""
S4 = setup(r'''import json, os, random
os.makedirs('/etc/promtail'); os.makedirs('/var/log/app'); open('/etc/promtail/config.yml', 'w').write(r"""PT4YML""")
msgs = ['payment failed order=%d', 'retrying call to stock attempt=%d', 'request handled id=%d', 'cache miss key=item:%d', 'slow query took=%dms', 'user logged in id=%d']
lv = ['INFO', 'INFO', 'INFO', 'WARN', 'ERROR', 'DEBUG']
lines, want = [], []
for i in range(random.randint(8, 14)):
    l = random.choice(lv); lines.append('2026-12-15 09:%02d:%02d %s %s' % (40 + i, random.randint(0, 59), l, random.choice(msgs) % random.randint(100, 9999))); want.append(l)
lines.append('2026-12-15 09:59:58 INFO shutting down for deploy version=2.14.0'); want.append('INFO')
for i in range(random.randint(10, 16)):
    l = random.choice(lv) if i else 'INFO'
    lines.append('2026-12-15T10:%02d:%02d.%03dZ [%s] %s' % (i, random.randint(0, 59), random.randint(0, 999), l, ('started version=2.15.0 pid=%d' if i == 0 else random.choice(msgs)) % random.randint(100, 9999))); want.append(l)
txt = '\n'.join(lines) + '\n'
open('/var/log/app/app.log', 'w').write(txt); open('/var/tmp/.lab_app.log', 'w').write(txt)
json.dump(want, open('/var/tmp/.lab_levels.json', 'w'))
open('/srv/prom/promtail.log', 'w').write('level=debug ts=2026-12-15T10:05:12.031Z component=file_pipeline component=stage type=regex msg="regex did not match" input="%s" regex="^(?P<ts>\\\\S+ \\\\S+) (?P<level>[A-Z]+) (?P<msg>.*)$"\n' % lines[-1])
'''.replace('PT4YML', PT4))

# ---------- 5 시계가 어긋난 서버
S5 = setup(r'''import json, random
E = 1797328800; hosts = ['web-1', 'web-2', 'web-3', 'web-4', 'db-1', 'db-2', 'cache-1', 'batch-1']
bad = set(random.sample(hosts, random.choice([2, 3]))); q1, q2, ans = [], [], []
for h in hosts:
    inst = '%s.example.com:9100' % h
    ts = E - random.uniform(0.5, 14.5)
    sk = random.choice([-1, 1]) * random.uniform(3, 45) if h in bad else random.uniform(-0.3, 0.3)
    lb = '{instance="%s", job="node"}' % inst
    q1.append('node_time_seconds%s  %.3f' % (lb, ts + sk + random.uniform(0.001, 0.05))); q2.append('%s  %.3f' % (lb, ts))
    if h in bad: ans.append(inst)
open('/srv/prom/node_time.txt', 'w').write('# Prometheus 화면(Table) 결과를 복사한 것. 쿼리 시각 2026-12-15 10:00:00 (%d)\n# 쿼리 1: node_time_seconds\n' % E + '\n'.join(q1) +
    '\n# 쿼리 2: timestamp(node_time_seconds)\n' + '\n'.join(q2) + '\n')
behind = [h for h in hosts if h in bad]
open('/srv/prom/loki.log', 'w').write('level=warn ts=2026-12-15T10:00:03Z caller=push.go:63 msg="push rejected" host=%s err="entry with timestamp 2026-12-15 09:59:2%d +0000 UTC ignored, reason: \'entry too far behind\'"\n' % (behind[0], random.randint(0, 9)))
json.dump({'answer': ans}, open('/var/tmp/.lab_answer.json', 'w'))
''')

b = SetBuilder(1217, '관측 시스템 장애 손연습: 카디널리티 폭발, 스크레이프 시간 초과, 알림 폭주, 로그 레이블 빠짐, 시계 어긋남',
               '상황집 104 에 없는 관측 시스템 자체의 장애를 직접 풀어 봅니다. TSDB 상태를 어제와 비교해 메모리를 늘린 메트릭과 레이블을 찾고, 진짜로 느린 exporter 의 응답 시간을 재서 '
               'scrape_timeout 을 고치고, 한 구역 장애에 수십 통 오는 알림을 묶기와 억제 규칙으로 줄이고, 로그 형식이 바뀌어 빠진 level 레이블을 되살리고, 시계가 어긋난 서버를 찾습니다. '
               'Prometheus·Alertmanager·Promtail 은 이 환경에 없어서 실제 출력과 설정 형식을 흉내 낸 파일을 다룹니다.',
               'linux', '관측', 146, 106, '🚨',
               [{"title": "Prometheus TSDB 상태 API", "url": "https://prometheus.io/docs/prometheus/latest/querying/api/#tsdb-stats"},
                {"title": "Prometheus scrape_config", "url": "https://prometheus.io/docs/prometheus/latest/configuration/configuration/#scrape_config"},
                {"title": "Alertmanager 설정 (route, inhibit_rules)", "url": "https://prometheus.io/docs/alerting/latest/configuration/"},
                {"title": "Promtail regex 단계", "url": "https://grafana.com/docs/loki/latest/send-data/promtail/stages/regex/"}], 1217)
b.use_case = '모니터링 시스템 자체가 메모리를 먹거나, 수집이 실패하거나, 알림이 쏟아지거나, 로그가 비거나, 값이 이상할 때 원인을 짚고 설정을 고칠 수 있어요.'

# 1
b.nt('메모리를 늘린 메트릭과 레이블 찾기',
     'Prometheus 메모리가 며칠 사이에 크게 늘어 새벽에 OOM 으로 한 번 죽었습니다(`/srv/prom/memory.txt`). '
     '`/srv/prom/tsdb_1214.json`(어제)과 `/srv/prom/tsdb_1215.json`(오늘)은 TSDB 상태 API 결과입니다. `seriesCountByMetricName` 은 메트릭별 시계열 수, `labelValueCountByLabelName` 은 레이블별로 서로 다른 값의 개수입니다.\n\n'
     '시계열을 갑자기 늘린 **메트릭 이름**과, 그 원인이 된 **레이블 이름**을 찾아 `메트릭 레이블` 꼴로 `/tmp/culprit.txt` 에 쓰세요(예: `foo_total user_agent`).',
     '오늘 가장 큰 메트릭이 범인인 것은 아닙니다. 어제와 오늘 사이에 **얼마나 늘었는지**를 보세요. 레이블도 같은 방법으로 비교합니다.',
     "cat /srv/prom/memory.txt\n"
     "# 메트릭 표와 레이블 표를 날짜별로 나눈다\n"
     "for d in 1214 1215; do sed -n '/seriesCount/,/labelValueCount/p' /srv/prom/tsdb_$d.json > /tmp/m$d.txt; sed -n '/labelValueCount/,$p' /srv/prom/tsdb_$d.json > /tmp/l$d.txt; done\n"
     "# 이름별로 오늘 - 어제 를 구해 가장 많이 는 것부터 본다\n"
     "for t in m l; do awk -F'\"' '/\"name\"/ { v = $7; gsub(/[^0-9]/, \"\", v); if (FNR == NR) a[$4] = v; else b[$4] = v } END { for (k in b) print b[k] - a[k], k }' /tmp/${t}1214.txt /tmp/${t}1215.txt | sort -rn > /tmp/${t}grow.txt; head -3 /tmp/${t}grow.txt; done\n"
     "m=$(awk 'NR==1{print $2}' /tmp/mgrow.txt); l=$(awk 'NR==1{print $2}' /tmp/lgrow.txt)\n"
     "echo \"$m $l\" > /tmp/culprit.txt\ncat /tmp/culprit.txt\n\n"
     "# 경로에 주문 번호가 든 path, 사용자 id, 요청 id 처럼 값이 끝없이 늘어나는 레이블이 흔한 원인이다. 당장은 metric_relabel_configs 로 그 메트릭(또는 레이블)을 버리고,\n"
     "# 앱에서 값을 묶어(예: /orders/{id}) 내보내게 고친다. 실제 서버에서는 Prometheus 화면의 Status → TSDB Status 에서 같은 표를 볼 수 있다",
     S1,
     [chk('/tmp/culprit.txt 에 메트릭과 레이블을 썼다', '[ "$(grep -c . /tmp/culprit.txt 2>/dev/null)" = 1 ]'),
      chk('시계열을 늘린 메트릭과 레이블이다', run('exact', '/tmp/culprit.txt'))])

# 2
b.nt('스크레이프 시간 초과 고치기',
     '`batch` 타깃의 `up` 이 계속 0 이고(`/srv/prom/up.txt`), Prometheus 로그(`/srv/prom/prometheus.log`)에는 `context deadline exceeded` 가 쌓입니다. 설정은 `/srv/prom/prometheus.yml` 입니다. '
     'batch exporter 는 `127.0.0.1:9300` 에서 진짜로 돌고 있습니다.\n\n'
     '1. exporter 가 `/metrics` 에 응답하는 데 실제로 몇 초 걸리는지 재세요.\n'
     '2. job `batch` 의 `scrape_timeout` 을 **잰 시간보다 1초 이상** 길게 고치세요.\n'
     '3. Prometheus 는 `scrape_timeout` 이 `scrape_interval` 보다 길면 설정을 거부합니다. 필요하면 batch 의 `scrape_interval` 도 늘리되 1분은 넘기지 마세요.\n\n'
     '`global` 과 job `node` 는 그대로 둡니다.',
     '`curl -s -o /dev/null -w "%{time_total}\\n" 주소` 는 응답을 버리고 걸린 초만 출력합니다. 기간은 `7s`, `1m` 처럼 씁니다.',
     "curl -s -o /dev/null -w '%{time_total}\\n' http://127.0.0.1:9300/metrics\n"
     "t=$(curl -s -o /dev/null -w '%{time_total}' http://127.0.0.1:9300/metrics)\n"
     "to=$(awk -v t=$t 'BEGIN { print int(t + 2) }')\n"
     "sed -i \"s/^    scrape_interval: 5s/    scrape_interval: 30s/; s/^    scrape_timeout: 2s/    scrape_timeout: ${to}s/\" /srv/prom/prometheus.yml\n"
     "cat /srv/prom/prometheus.yml\n\n"
     "# 실제 서버에서는 promtool check config 로 확인하고 다시 읽힌 뒤 Targets 화면의 Last Scrape Duration 과 up 을 본다.\n"
     "# timeout 만 늘리는 것은 증상 처리다. exporter 가 왜 느린지(수집 대상이 많음, 매번 무거운 쿼리) 함께 본다. 느린 exporter 는 결과를 미리 계산해 두게 고치기도 한다",
     S2,
     [chk('batch 의 scrape_timeout 이 실제 응답 시간보다 1초 이상 길다', run('timeout', 'long')),
      chk('scrape_timeout 이 scrape_interval 보다 길지 않고 interval 은 1분 이하다', run('timeout', 'interval')),
      chk('그 timeout 안에 exporter 응답을 실제로 받는다', run('timeout', 'real')),
      chk('global 과 node job 은 그대로다', run('timeout', 'node'))])

# 3
b.nt('한 구역 장애에 쏟아지는 알림 줄이기',
     '어느 구역(`zone`)의 전원이 나가자 당직자에게 알림이 수십 통 왔습니다. 지금 울리고 있는 알림 목록은 `/srv/am/alerts.json`, Alertmanager 설정은 `/srv/am/alertmanager.yml` 입니다.\n\n'
     '두 가지를 고치세요.\n\n'
     '1. **묶기**: 지금은 `group_by` 에 `instance` 가 있어 서버마다 따로 알림이 갑니다. 같은 알림(`alertname`)은 **구역마다 한 통**으로 묶여 오게 하세요. 다른 구역의 알림이나 다른 알림(`alertname`)끼리는 섞이면 안 됩니다.\n'
     '2. **억제**: `ZoneDown` 이 울리는 동안에는 **같은 구역**의 `InstanceDown` 을 보내지 않게 `inhibit_rules` 를 더하세요. 다른 구역의 `InstanceDown` 과 다른 알림은 그대로 나가야 합니다.\n\n'
     '억제 규칙 하나는 `source_matchers`(이 알림이 울리면), `target_matchers`(이 알림을 막는다), `equal`(이 레이블 값이 서로 같을 때만)로 씁니다. 매처는 `alertname="ZoneDown"` 꼴의 문자열 목록입니다. `receiver` 는 그대로 둡니다.',
     '`grep alertname /srv/am/alerts.json | sort | uniq -c` 로 어떤 알림이 몇 개인지 보세요. 억제에 `equal` 이 없으면 한 구역의 장애가 모든 구역의 InstanceDown 을 막습니다.',
     "grep -E '\"(alertname|zone)\"' /srv/am/alerts.json | paste - - | sort | uniq -c\n"
     "cat > /srv/am/alertmanager.yml <<'EOF'\n"
     "route:\n  receiver: oncall\n  group_by: ['alertname', 'zone']\n  group_wait: 30s\n  group_interval: 5m\n  repeat_interval: 4h\n\n"
     "inhibit_rules:\n  - source_matchers: ['alertname=\"ZoneDown\"']\n    target_matchers: ['alertname=\"InstanceDown\"']\n    equal: ['zone']\n\n"
     "receivers:\n  - name: oncall\n    webhook_configs:\n      - url: http://pager.example.com/hook\nEOF\n"
     "cat /srv/am/alertmanager.yml\n\n"
     "# 실제 서버에서는 amtool check-config 로 확인한 뒤 curl -X POST localhost:9093/-/reload 로 다시 읽힌다.\n"
     "# 묶은 알림 하나에는 서버 목록이 함께 실린다. 같은 장애로 생기는 하위 알림은 억제하고, 원인에 가까운 알림 하나만 사람을 깨우게 한다",
     S3,
     [chk('ZoneDown 구역의 InstanceDown 은 억제된다', run('alerts', 'inhibit')),
      chk('다른 구역의 InstanceDown 과 다른 알림은 억제되지 않는다', run('alerts', 'others')),
      chk('같은 알림은 구역마다 한 통으로 묶이고 다른 구역·다른 알림끼리는 섞이지 않는다', run('alerts', 'group'))])

# 4
b.nt('로그 형식이 바뀌어 사라진 level 레이블 되살리기',
     '10시 배포 뒤로 Grafana 의 `{job="app", level="ERROR"}` 패널이 비었습니다. 로그는 계속 들어오는데 `level` 레이블이 붙지 않습니다. '
     'Promtail 설정은 `/etc/promtail/config.yml`, 앱 로그는 `/var/log/app/app.log`, Promtail 디버그 로그는 `/srv/prom/promtail.log` 입니다.\n\n'
     '`pipeline_stages` 의 `regex` 단계 `expression` 을 고쳐 **배포 전과 배포 후 형식의 모든 줄**에서 `level` 값(`INFO`, `WARN` 등, 대괄호 없이)을 뽑게 하세요. `labels` 단계는 그대로 둡니다.\n\n'
     'Promtail 의 정규식은 Go(RE2) 문법이라 앞뒤 살피기(`(?=`, `(?<=`)와 역참조는 쓸 수 없습니다. 이름 붙은 묶음은 `(?P<이름>...)` 입니다. '
     'YAML 에서 정규식은 작은따옴표로 감싸세요(큰따옴표 안에서는 `\\S` 같은 역슬래시가 YAML 오류입니다).',
     '배포 전 줄과 배포 후 줄을 하나씩 나란히 놓고 어디가 다른지 보세요. `?` 는 바로 앞 것이 있어도 되고 없어도 된다는 뜻이고, 대괄호 글자는 `\\[` `\\]` 로 씁니다.',
     "head -n 3 /var/log/app/app.log; tail -n 3 /var/log/app/app.log\ncat /srv/prom/promtail.log\n"
     "cat > /etc/promtail/config.yml <<'EOF'\n"
     "server:\n  http_listen_port: 9080\n  grpc_listen_port: 0\n\n"
     "positions:\n  filename: /var/lib/promtail/positions.yaml\n\n"
     "clients:\n  - url: http://loki.example.com:3100/loki/api/v1/push\n\n"
     "scrape_configs:\n  - job_name: app\n    static_configs:\n      - targets: [localhost]\n        labels:\n          job: app\n          __path__: /var/log/app/app.log\n"
     "    pipeline_stages:\n      - regex:\n          expression: '^(?P<ts>\\S+(?: \\S+)?) \\[?(?P<level>[A-Z]+)\\]? (?P<msg>.*)$'\n      - labels:\n          level:\n"
     "EOF\n"
     "cat /etc/promtail/config.yml\n\n"
     "# 실제 서버에서는 cat app.log | promtail -config.file=... -stdin -dry-run -inspect 로 줄마다 뽑힌 값을 미리 본다.\n"
     "# regex 가 안 맞는 줄도 Loki 로는 들어가므로 '로그는 오는데 레이블만 빈' 상태가 된다. 로그 형식은 앱과 수집 설정이 함께 바뀌어야 하는 계약이다",
     S4,
     [chk('regex 단계가 RE2 로 읽히는 정규식이다', run('parser', 'yaml')),
      chk('배포 전·후 모든 줄에서 level 을 바르게 뽑는다', run('parser', 'level')),
      chk('labels 단계에 level 이 그대로 있다', run('parser', 'labels'))])

# 5
b.nt('시계가 어긋난 서버 찾기',
     'Loki 가 일부 서버의 로그를 "너무 오래된 시각" 이라며 거부하고(`/srv/prom/loki.log`), 대시보드에서 몇 서버의 그래프가 옆으로 밀려 보입니다. 서버 시계가 어긋난 것 같습니다.\n\n'
     '`/srv/prom/node_time.txt` 에는 두 쿼리 결과가 있습니다. `node_time_seconds` 는 **서버 자신의 시계**로 잰 지금 시각이고, `timestamp(node_time_seconds)` 는 Prometheus 가 그 값을 **긁은 시각**(Prometheus 의 시계)입니다.\n\n'
     '두 값의 차이가 **1초보다 큰**(앞서든 뒤지든) 서버의 `instance` 값을 한 줄에 하나씩 `/tmp/skew.txt` 에 쓰세요(예: `web-9.example.com:9100`).',
     '쿼리 시각과 비교하면 안 됩니다. 서버마다 긁은 시각이 달라서 정상 서버도 몇 초씩 달라 보입니다. 같은 instance 의 두 값을 빼세요.',
     "cat /srv/prom/node_time.txt /srv/prom/loki.log\n"
     "awk '/^# 쿼리 1/ { q = 1; next } /^# 쿼리 2/ { q = 2; next } /^#/ { next }\n"
     "  { match($0, /instance=\"[^\"]+\"/); i = substr($0, RSTART + 10, RLENGTH - 11); v[q, i] = $NF; k[i] = 1 }\n"
     "  END { for (i in k) { d = v[1, i] - v[2, i]; if (d > 1 || d < -1) print i } }' /srv/prom/node_time.txt > /tmp/skew.txt\n"
     "cat /tmp/skew.txt\n\n"
     "# PromQL 이면 abs(node_time_seconds - timestamp(node_time_seconds)) > 1 이고, node_timex_sync_status == 0 이면 NTP 동기화가 안 된 상태다.\n"
     "# 그 서버에서 chronyc tracking 으로 어긋난 정도를 보고 NTP 설정을 고친다. 시계가 어긋나면 로그 순서·인증서·토큰 만료 판단도 함께 틀린다",
     S5,
     [chk('/tmp/skew.txt 를 썼다', '[ -s /tmp/skew.txt ]'),
      chk('시계가 어긋난 서버 목록이 맞다', run('set', '/tmp/skew.txt'))])

b.choice('TSDB 디스크가 가득 찼을 때 먼저 지울 것',
         'Prometheus 데이터 디스크가 가득 차서 `no space left on device` 를 남기고 멈췄습니다. 데이터 폴더에는 `01JF...` 같은 이름의 블록 폴더 여러 개와 `wal`, `chunks_head` 가 있습니다. 당장 공간을 만들되 **최근 데이터는 지키려면** 어떻게 하나요?',
         '블록 폴더 하나는 몇 시간~며칠 구간의 데이터이고, wal 과 chunks_head 는 아직 블록이 되지 않은 가장 최근 데이터입니다.',
         ['가장 오래된 블록 폴더부터 지우고 보존 크기를 정해 띄운다', 'wal 폴더를 통째로 지우고 같은 설정으로 그대로 다시 띄운다', 'chunks_head 폴더를 지우고 같은 설정으로 그대로 다시 띄운다', '가장 최근 블록 폴더부터 지우고 같은 설정으로 다시 띄운다'], 0,
         '블록 폴더 이름(ULID)은 시각 순서라 가장 오래된 것부터 지우면 오래된 구간만 잃습니다(각 폴더의 meta.json 의 minTime·maxTime 으로 구간을 확인). `wal` 과 `chunks_head` 는 아직 블록으로 내려가지 않은 최근 몇 시간의 데이터라 지우면 바로 그 구간이 사라집니다. 다시 차지 않게 `--storage.tsdb.retention.size` 를 디스크보다 넉넉히 작게 정합니다.')

b.fill('점검 작업 동안 알림 잠시 끄기',
       '`zone-b` 의 랙을 2시간 동안 교체합니다. 그동안 그 구역의 `InstanceDown` 알림만 잠시 끄는 silence 를 명령으로 만들려 합니다. 빈칸을 고르세요.',
       'amtool 은 Alertmanager 명령줄 도구입니다. 알림을 끄는 기능의 이름과 기간 옵션입니다.',
       'amtool {0} add alertname="InstanceDown" zone="zone-b" {1}=2h --comment="zone-b 랙 교체"',
       ['silence', 'inhibit', '--duration', '--timeout', 'alert'], [0, 2],
       '`amtool silence add 매처... --duration=2h --comment=...` 는 매처에 맞는 알림을 2시간 동안 보내지 않는 silence 를 만듭니다(`amtool silence query` 로 목록, `amtool silence expire ID` 로 일찍 끝냄). silence 는 사람이 정한 기간 동안 끄는 것이고, inhibit 는 다른 알림이 울리는 동안 자동으로 막는 설정 규칙이라 명령으로 만들지 않습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /srv/prom/memory.txt

# 어제(<)와 오늘(>)을 견준다. 위쪽 표(시계열 수)에서 크게 는 메트릭, 아래쪽 표(값의 개수)에서 크게 는 레이블을 찾는다
diff /srv/prom/tsdb_1214.json /srv/prom/tsdb_1215.json
echo "api_calls_total request_id" > /tmp/culprit.txt

# 경로에 주문 번호가 든 path, 사용자 id, 요청 id 처럼 값이 끝없이 늘어나는 레이블이 흔한 원인이다. 당장은 metric_relabel_configs 로 그 메트릭(또는 레이블)을 버리고,
# 앱에서 값을 묶어(예: /orders/{id}) 내보내게 고친다. 실제 서버에서는 Prometheus 화면의 Status → TSDB Status 에서 같은 표를 볼 수 있다''',
    2: EX + '''time curl -s -o /dev/null http://127.0.0.1:9300/metrics      # 4.002304초쯤

# timeout 은 잰 시간보다 1초 넘게 길게, interval 은 timeout 보다 길게 둔다
```edit /srv/prom/prometheus.yml
   - job_name: batch
-    scrape_interval: 5s
-    scrape_timeout: 2s
+    scrape_interval: 30s
+    scrape_timeout: 6s
     static_configs:
```

# 실제 서버에서는 promtool check config 로 확인하고 다시 읽힌 뒤 Targets 화면의 Last Scrape Duration 과 up 을 본다.
# timeout 만 늘리는 것은 증상 처리다. exporter 가 왜 느린지(수집 대상이 많음, 매번 무거운 쿼리) 함께 본다. 느린 exporter 는 결과를 미리 계산해 두게 고치기도 한다''',
    3: '''grep -E '"(alertname|zone)"' /srv/am/alerts.json | paste - - | sort | uniq -c

# 서버(instance) 대신 구역(zone)으로 묶는다
```edit /srv/am/alertmanager.yml
   receiver: oncall
-  group_by: ['alertname', 'instance']
+  group_by: ['alertname', 'zone']
   group_wait: 30s
```

# ZoneDown 이 울리는 동안 zone 이 같은 InstanceDown 을 막는다
```edit /srv/am/alertmanager.yml
   repeat_interval: 4h
 
+inhibit_rules:
+  - source_matchers: ['alertname="ZoneDown"']
+    target_matchers: ['alertname="InstanceDown"']
+    equal: ['zone']
+
 receivers:
```

# 실제 서버에서는 amtool check-config 로 확인한 뒤 curl -X POST localhost:9093/-/reload 로 다시 읽힌다.
# 묶은 알림 하나에는 서버 목록이 함께 실린다. 같은 장애로 생기는 하위 알림은 억제하고, 원인에 가까운 알림 하나만 사람을 깨우게 한다''',
    4: '''head -n 2 /var/log/app/app.log     # 옛 형식: 날짜 시각 LEVEL 메시지
tail -n 2 /var/log/app/app.log     # 새 형식: 날짜T시각Z [LEVEL] 메시지

# 시각은 한 토막이거나 두 토막이다: 둘째 토막을 (?: ...)? 로 감싸 없어도 되게 한다. 대괄호도 \\[? \\]? 로 없어도 되게 한다
```edit /etc/promtail/config.yml
       - regex:
-          expression: '^(?P<ts>\\S+ \\S+) (?P<level>[A-Z]+) (?P<msg>.*)$'
+          expression: '^(?P<ts>\\S+(?: \\S+)?) \\[?(?P<level>[A-Z]+)\\]? (?P<msg>.*)$'
       - labels:
```

# 실제 서버에서는 cat app.log | promtail -config.file=... -stdin -dry-run -inspect 로 줄마다 뽑힌 값을 미리 본다.
# regex 가 안 맞는 줄도 Loki 로는 들어가므로 '로그는 오는데 레이블만 빈' 상태가 된다. 로그 형식은 앱과 수집 설정이 함께 바뀌어야 하는 계약이다''',
    5: EX + '''# instance 순으로 늘어놓으면 같은 서버의 두 시각이 위아래로 붙는다. 1초 넘게 차이 나는 짝을 찾는다
grep -o 'instance=.*' /srv/prom/node_time.txt | sort

cat > /tmp/skew.txt <<'EOF'
web-1.example.com:9100
db-1.example.com:9100
EOF

# PromQL 이면 abs(node_time_seconds - timestamp(node_time_seconds)) > 1 이고, node_timex_sync_status == 0 이면 NTP 동기화가 안 된 상태다.
# 그 서버에서 chronyc tracking 으로 어긋난 정도를 보고 NTP 설정을 고친다. 시계가 어긋나면 로그 순서·인증서·토큰 만료 판단도 함께 틀린다''',
})

if __name__ == '__main__':
    preview(b)
