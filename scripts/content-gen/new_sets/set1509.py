import sys, os, base64, json; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from set1216 import YAML_PY  # 실습 채점용 작은 YAML 읽개(PyYAML 이 이미지에 없다)
from set1508 import EXPR_PY  # `메트릭{매처} 비교 숫자` 식 읽개
# 세트 1509: 관측 단원 145(Prometheus 운영) 손연습 5 — 세트 1486(Prometheus 운영 손연습 4) 뒤에 둔다.
# 근거: 2026-12-22 관측 분야 보강 지시(단원 145 실습 비율 48% → 올리기). 단원 145 의 실습은 수집 쪽(relabel·file_sd·exporter·Pushgateway·federation·버킷)과
#   녹화 규칙 만들기·이름 짓기, 보존 기간 계산(1216)이 있다. 이 세트는 "Prometheus 서버 자체를 운영하는 손"이다: remote_write 큐 밀림 읽기,
#   평가가 주기를 넘는 규칙 그룹 나누기, rate·irate·increase 를 Prometheus 처럼 계산하기, 조용히 실패한 설정 다시 읽기, 이중화 두 대의 알림 중복.
# 샌드박스 linux: Prometheus 바이너리는 없다. 1·2·4번은 python 으로 만든 Prometheus 흉내(/srv/lab/prom.py: 설정·규칙 읽기와 검증, /-/reload·SIGHUP,
#   /metrics 의 remote_storage·rule_group·config_last_reload 메트릭, /api/v1/rules·targets·status/config)를 띄우고 curl 로 다룬다.
#   오류 문구는 Prometheus 2.x 의 config.go·rulefmt 문구를 따랐다. 3번은 학습자 스크립트를 숨은 시계열로 다시 돌리고, 5번은 relabel 규칙을 채점이 직접 적용해 본다.
# 비교한 세트: 1216:2·1462:3(녹화 규칙 만들기·이름 짓기 — 여기서는 이미 있는 규칙의 평가 시간을 읽고 그룹을 나눔), 1216:3·6(보존 기간 — 이 세트에서 다루지 않음),
#   74:4(remote_write 방향 퀴즈 — 여기서는 큐 메트릭으로 밀림 초·원인을 읽고 max_shards 를 고침), 90:1·1052:4(초당 요청 수 — 여기서는 외삽과 irate·리셋을 숨은 입력으로),
#   1215:2·1475:2(카운터 리셋 증가량), 88:3·104:1(설정 반영 순서·명령 퀴즈 — 여기서는 SIGHUP 이 조용히 실패한 설정을 메트릭·로그로 찾아 고침),
#   1217:3·1462:5(묶기·억제·silence — 여기서는 Prometheus 두 대의 external_labels 때문에 생기는 중복과 alert_relabel_configs, LB 를 거친 Alertmanager 주소),
#   1216:1·1462:2(relabel 결과 — 여기서는 알림 쪽 relabel), 1486:3(honor_labels·federation).
#   새 각도: remote_write 지연 = highest_timestamp - queue_highest_sent, shards_desired 와 shards_max, 재시도, 규칙 그룹 평가 시간과 놓친 반복, extrapolatedRate, last_reload_successful, HA 알림 중복 제거.
# 값은 실행마다 무작위이고 정답은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다). 채점은 dash 에서 python3 로 돈다.


def b64(text): return base64.b64encode(text.encode()).decode()
def put(path, text): return f"echo {b64(text)} | base64 -d > {path}"


# Prometheus 흉내. 실습 상태는 /var/tmp/.lab_prom.json (원격 저장소 역할·규칙 비용)
PROM = r'''import glob, json, math, os, re, signal, sys, threading, time, urllib.parse, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
exec(open('/srv/lab/yaml_mini.py').read())
# Prometheus 흉내(127.0.0.1:9090). 설정·규칙 파일 읽기와 다시 읽기(POST /-/reload, SIGHUP), /metrics, /api/v1/rules, /api/v1/targets, /api/v1/status/config 만 한다.
# 실제로 긁어 저장하거나 규칙을 계산하지는 않는다. 로그: /var/log/prometheus/prometheus.log
CONF = '/srv/prom/prometheus.yml'; LOG = '/var/log/prometheus/prometheus.log'
LAB = json.load(open('/var/tmp/.lab_prom.json'))
START = time.time(); LK = threading.Lock()
S = {'ok': 1, 'ok_ts': 0.0, 'cfg': None, 'seg': {}, 'reloads': 0, 'fails': 0}

def log(level, msg, **kv):
    ts = time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime()) + '.%03dZ' % (time.time() * 1000 % 1000)
    extra = ''.join(' %s=%s' % (k, json.dumps(v, ensure_ascii=False)) for k, v in kv.items())
    with open(LOG, 'a') as f: f.write('ts=%s level=%s msg=%s%s\n' % (ts, level, json.dumps(msg, ensure_ascii=False), extra))

DUR = re.compile(r'^(?:(\d+)y)?(?:(\d+)w)?(?:(\d+)d)?(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?(?:(\d+)ms)?$')
def pdur(v):
    s = str(v)
    if s == '0': return 0.0
    m = DUR.match(s)
    if not s or not m or not any(m.groups()): raise ValueError('not a valid duration string: "%s"' % s)
    y, w, d, h, mi, se, ms = [int(x or 0) for x in m.groups()]
    return y * 31536000 + w * 604800 + d * 86400 + h * 3600 + mi * 60 + se + ms / 1000.0
def need(d, what):
    if d is None: return {}
    if not isinstance(d, dict): raise ValueError('yaml: unmarshal errors: cannot unmarshal into ' + what)
    return d
def nint(v, what):
    if isinstance(v, bool) or not isinstance(v, int): raise ValueError('yaml: unmarshal errors: cannot unmarshal %r into %s' % (v, what))
    return v
TOP = {'global', 'scrape_configs', 'rule_files', 'remote_write', 'alerting'}
SC = {'job_name', 'scrape_interval', 'scrape_timeout', 'metrics_path', 'scheme', 'static_configs', 'relabel_configs', 'metric_relabel_configs', 'honor_labels'}
QC = {'capacity', 'max_shards', 'min_shards', 'max_samples_per_send', 'batch_send_deadline', 'min_backoff', 'max_backoff'}

def load_rules(paths, ei):
    groups = []
    for p in paths:
        try: doc = load(open(p).read())
        except YErr as e: raise ValueError('%s: yaml: %s' % (p, e))
        seen = set()
        for g in need(doc, 'rulefmt.RuleGroups').get('groups') or []:
            g = need(g, 'rulefmt.RuleGroup'); n = g.get('name')
            if not n: raise ValueError('%s: groupname must not be empty' % p)
            if n in seen: raise ValueError('%s: %d:%d: groupname: "%s" is repeated in the same file' % (p, 0, 0, n))
            seen.add(n); rules = []
            for r in g.get('rules') or []:
                r = need(r, 'rulefmt.Rule')
                if ('record' in r) == ('alert' in r): raise ValueError('%s: group "%s": one of \'record\' or \'alert\' must be set' % (p, n))
                if not str(r.get('expr') or '').strip(): raise ValueError('%s: group "%s": field \'expr\' must be set in rule' % (p, n))
                if r.get('for') is not None: pdur(r['for'])
                rules.append({'name': str(r.get('record') or r.get('alert')), 'type': 'recording' if 'record' in r else 'alerting', 'query': str(r['expr']), 'for': r.get('for')})
            groups.append({'file': p, 'name': str(n), 'interval': pdur(g['interval']) if g.get('interval') is not None else ei, 'rules': rules})
    return groups

def load_conf():
    text = open(CONF).read()
    try: c = load(text)
    except YErr as e: raise ValueError('yaml: ' + str(e))
    c = need(c, 'config.plain')
    for k in c:
        if k not in TOP: raise ValueError('yaml: unmarshal errors:\n  field %s not found in type config.plain' % k)
    g = need(c.get('global'), 'config.GlobalConfig')
    si = pdur(g.get('scrape_interval', '1m')); st = pdur(g.get('scrape_timeout', '10s')); ei = pdur(g.get('evaluation_interval', '1m'))
    if st > si: raise ValueError('global scrape timeout greater than scrape interval')
    jobs = {}
    for s in c.get('scrape_configs') or []:
        s = need(s, 'config.ScrapeConfig')
        for k in s:
            if k not in SC: raise ValueError('yaml: unmarshal errors:\n  field %s not found in type config.ScrapeConfig' % k)
        name = s.get('job_name')
        if not name: raise ValueError('job_name is empty')
        i = pdur(s['scrape_interval']) if s.get('scrape_interval') is not None else si
        t = pdur(s['scrape_timeout']) if s.get('scrape_timeout') is not None else min(st, i)
        if t > i: raise ValueError('scrape timeout greater than scrape interval for scrape config with job name "%s"' % name)
        if str(name) in jobs: raise ValueError('found multiple scrape configs with job name "%s"' % name)
        tg = []
        for sc in s.get('static_configs') or []:
            for x in need(sc, 'targetgroup.Group').get('targets') or []: tg.append(str(x))
        jobs[str(name)] = {'interval': i, 'timeout': t, 'targets': tg}
    rw = {}
    for r in c.get('remote_write') or []:
        r = need(r, 'config.RemoteWriteConfig')
        if not r.get('url'): raise ValueError('url for remote_write is empty')
        n = str(r.get('name') or r['url'])
        if n in rw: raise ValueError('found multiple remote write configs with remote name "%s"' % n)
        q = need(r.get('queue_config'), 'config.QueueConfig')
        for k in q:
            if k not in QC: raise ValueError('yaml: unmarshal errors:\n  field %s not found in type config.QueueConfig' % k)
        rw[n] = {'url': str(r['url']), 'max_shards': nint(q.get('max_shards', 50), 'int'), 'capacity': nint(q.get('capacity', 10000), 'int')}
    files = []
    for pat in c.get('rule_files') or []:
        files += sorted(glob.glob(os.path.join(os.path.dirname(CONF), str(pat))))
    return {'text': text, 'jobs': jobs, 'rw': rw, 'groups': load_rules(files, ei)}

# ---- 원격 저장소 큐 흉내: 밀린 초는 구간마다 일정한 기울기로 변한다
def lag_at(name, t):
    seg = [x for x in S['seg'].get(name, []) if x[0] <= t] or S['seg'].get(name, [])[:1]
    t0, l0, k = seg[-1]
    return max(3.0, l0 + k * (t - t0))
def slope(r, cfg):
    if r['role'] == 'failing': return 1.0
    if r['role'] == 'capped':
        mx = (cfg['rw'].get(r['name']) or {}).get('max_shards', 0) if cfg else 0
        return -3.0 if mx >= math.ceil(r['desired']) else 0.4
    return 0.0
def apply(cfg, now):
    for r in LAB.get('remotes', []):
        seg = S['seg'].setdefault(r['name'], [])
        if not seg: seg.append((now, float(r['lag0']), slope(r, cfg)))
        else: seg.append((now, lag_at(r['name'], now), slope(r, cfg)))

def reload(src):
    with LK:
        S['reloads'] += 1
        try: new = load_conf()
        except Exception as e:
            S['ok'] = 0; S['fails'] += 1
            err = "couldn't load configuration (--config.file=\"%s\"): parsing YAML file %s: %s" % (CONF, CONF, e)
            log('error', 'Error reloading config', err=err); return False, err
        now = time.time(); apply(new, now)
        S.update(cfg=new, ok=1, ok_ts=now)
        log('info', 'Completed loading of configuration file', filename=CONF, source=src, rule_groups=len(new['groups']))
        return True, ''

def metrics():
    now = time.time(); up = now - START; c = S['cfg']; out = []
    def m(name, typ, help, rows):
        out.append('# HELP %s %s' % (name, help)); out.append('# TYPE %s %s' % (name, typ))
        for lb, v in rows:
            out.append('%s%s %s' % (name, ('{' + ','.join('%s="%s"' % kv for kv in lb) + '}') if lb else '', ('%.3f' % v).rstrip('0').rstrip('.') if isinstance(v, float) else v))
    m('prometheus_config_last_reload_successful', 'gauge', 'Whether the last configuration reload attempt was successful.', [((), S['ok'])])
    m('prometheus_config_last_reload_success_timestamp_seconds', 'gauge', 'Timestamp of the last successful configuration reload.', [((), float(int(S['ok_ts'])))])
    if c['groups']:
        rows = {k: [] for k in ('iv', 'dur', 'miss', 'it', 'n')}
        for g in c['groups']:
            lb = (('rule_group', '%s;%s' % (g['file'], g['name'])),)
            d = sum(LAB.get('cost', {}).get(r['name'], 0.02) for r in g['rules']); span = max(1, math.ceil(d / g['interval'])) if g['interval'] else 1
            n = int((now - S['ok_ts']) // (g['interval'] * span)) if g['interval'] else 0
            rows['iv'].append((lb, float(g['interval']))); rows['dur'].append((lb, float(d))); rows['n'].append((lb, len(g['rules'])))
            rows['miss'].append((lb, n * (span - 1))); rows['it'].append((lb, n * span))
        m('prometheus_rule_group_interval_seconds', 'gauge', 'The interval of a rule group.', rows['iv'])
        m('prometheus_rule_group_last_duration_seconds', 'gauge', 'The duration of the last rule group evaluation.', rows['dur'])
        m('prometheus_rule_group_iterations_missed_total', 'counter', 'The total number of rule group evaluations missed due to slow rule group evaluation.', rows['miss'])
        m('prometheus_rule_group_iterations_total', 'counter', 'The total number of scheduled rule group evaluations, whether executed or missed.', rows['it'])
        m('prometheus_rule_group_rules', 'gauge', 'The number of rules.', rows['n'])
    rs = LAB.get('remotes', [])
    if rs:
        IN = LAB['in_rate']
        def L(r): return (('remote_name', r['name']), ('url', r['url']))
        m('prometheus_remote_storage_highest_timestamp_in_seconds', 'gauge', 'Highest timestamp that has come into the remote storage via the Appender interface, in seconds since epoch.', [((), float(int(now) - 1))])
        m('prometheus_remote_storage_samples_in_total', 'counter', 'Samples in to remote storage, compare to samples out for queue managers.', [((), int(IN * up) + 81234567)])
        sent, mx, sh, ds, mn, pend, retr, fail, hs = [], [], [], [], [], [], [], [], []
        for r in rs:
            cmax = c['rw'].get(r['name'], {}).get('max_shards', r['max0']); cap = c['rw'].get(r['name'], {}).get('capacity', 10000)
            shards = min(cmax, math.ceil(r['desired'])); lag = lag_at(r['name'], now)
            frac = {'ok': 1.0, 'capped': min(1.0, cmax / r['desired']), 'failing': 0.04}[r['role']]
            sent.append((L(r), int(IN * up * frac) + 40000000)); mx.append((L(r), cmax)); mn.append((L(r), 1)); sh.append((L(r), shards))
            ds.append((L(r), r['desired'] + 0.0)); pend.append((L(r), 0 if r['role'] == 'ok' or lag < 30 else shards * cap))
            retr.append((L(r), int(IN * 0.9 * up) + 5100000 if r['role'] == 'failing' else 0)); fail.append((L(r), 0))
            hs.append((L(r), float(int(now - 1 - lag))))
        m('prometheus_remote_storage_queue_highest_sent_timestamp_seconds', 'gauge', 'Timestamp from a WAL sample, the highest timestamp successfully sent by this queue, in seconds since epoch.', hs)
        m('prometheus_remote_storage_samples_total', 'counter', 'Total number of samples sent to remote storage.', sent)
        m('prometheus_remote_storage_samples_retried_total', 'counter', 'Total number of samples which failed on send to remote storage but were retried because the send error was recoverable.', retr)
        m('prometheus_remote_storage_samples_failed_total', 'counter', 'Total number of samples which failed on send to remote storage, non-recoverable errors.', fail)
        m('prometheus_remote_storage_samples_pending', 'gauge', 'The number of samples pending in the queues shards to be sent to the remote storage.', pend)
        m('prometheus_remote_storage_shards', 'gauge', 'The number of shards used for parallel sending to the remote storage.', sh)
        m('prometheus_remote_storage_shards_min', 'gauge', 'The minimum number of shards that the queue is allowed to run.', mn)
        m('prometheus_remote_storage_shards_max', 'gauge', 'The maximum number of shards that the queue is allowed to run.', mx)
        m('prometheus_remote_storage_shards_desired', 'gauge', 'The number of shards that the queues shard calculation wants to run based on the rate of samples in vs. samples out.', ds)
    return '\n'.join(out) + '\n'

def iso(t): return time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime(t)) + 'Z'
def rules_api():
    now = time.time(); gs = []
    for g in S['cfg']['groups']:
        rr = [{'name': r['name'], 'query': r['query'], 'type': r['type'], 'health': 'ok', 'evaluationTime': LAB.get('cost', {}).get(r['name'], 0.02),
               'lastEvaluation': iso(now - 5)} for r in g['rules']]
        gs.append({'name': g['name'], 'file': g['file'], 'interval': g['interval'], 'evaluationTime': round(sum(x['evaluationTime'] for x in rr), 3), 'lastEvaluation': iso(now - 5), 'rules': rr})
    return {'status': 'success', 'data': {'groups': gs}}
def probe(t, timeout):
    try:
        r = urllib.request.urlopen('http://%s/metrics' % t, timeout=min(timeout, 1.5)); r.read(); return 'up', ''
    except Exception as e: return 'down', 'Get "http://%s/metrics": %s' % (t, e)
def targets_api():
    out = []
    for job, j in S['cfg']['jobs'].items():
        for t in j['targets']:
            h, e = probe(t, j['timeout'])
            out.append({'labels': {'job': job, 'instance': t}, 'scrapePool': job, 'scrapeUrl': 'http://%s/metrics' % t, 'health': h, 'lastError': e,
                        'scrapeInterval': '%ds' % j['interval'], 'scrapeTimeout': '%ds' % j['timeout']})
    return {'status': 'success', 'data': {'activeTargets': out}}

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def reply(self, code, body, ct='application/json'):
        b = body.encode() if isinstance(body, str) else json.dumps(body).encode()
        self.send_response(code); self.send_header('Content-Type', ct); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        self.rfile.read(int(self.headers.get('Content-Length') or 0))
        if self.path != '/-/reload': return self.reply(404, '404 page not found\n', 'text/plain')
        ok, err = reload('api')
        self.reply(200 if ok else 500, '' if ok else 'failed to reload config: %s\n' % err, 'text/plain')
    def do_GET(self):
        u = urllib.parse.urlparse(self.path); q = dict(urllib.parse.parse_qsl(u.query))
        with LK:
            if u.path == '/metrics': return self.reply(200, metrics(), 'text/plain; version=0.0.4')
            if u.path == '/api/v1/rules': return self.reply(200, rules_api())
            if u.path == '/api/v1/status/config': return self.reply(200, {'status': 'success', 'data': {'yaml': S['cfg']['text']}})
            if u.path == '/-/healthy': return self.reply(200, 'Prometheus Server is Healthy.\n', 'text/plain')
            if u.path == '/lab/state': return self.reply(200, {'ok': S['ok'], 'ok_ts': S['ok_ts'], 'rw': S['cfg']['rw'], 'jobs': S['cfg']['jobs'],
                                                              'groups': [[g['file'], g['name'], g['interval'], [r['name'] for r in g['rules']]] for g in S['cfg']['groups']],
                                                              'rules': [r for g in S['cfg']['groups'] for r in g['rules']]})
            if u.path == '/lab/lag': return self.reply(200, {'lag': lag_at(q.get('name', ''), float(q.get('t', time.time())))})
        if u.path == '/api/v1/targets': return self.reply(200, targets_api())
        self.reply(404, '404 page not found\n', 'text/plain')

try: first = load_conf()
except Exception as e:
    log('error', 'Error loading config', err=str(e)); sys.exit(1)
now = time.time(); apply(first, now); S.update(cfg=first, ok=1, ok_ts=now)
log('info', 'Server is ready to receive web requests.')
signal.signal(signal.SIGHUP, lambda *a: reload('signal'))
ThreadingHTTPServer(('127.0.0.1', 9090), H).serve_forever()
'''

# 실습 2번 규칙 (무거운 규칙은 setup 이 3·4번 녹화 규칙 가운데 하나로 정한다)
RULES_API = '''groups:
  - name: api
    rules:
      - record: job:http_requests:rate5m
        expr: sum by (job) (rate(http_requests_total[5m]))

      - record: job:http_errors:ratio5m
        expr: sum by (job) (rate(http_requests_total{code=~"5.."}[5m])) / job:http_requests:rate5m

      - record: path:http_request_duration_seconds:p99_5m
        expr: histogram_quantile(0.99, sum by (path, le) (rate(http_request_duration_seconds_bucket[5m])))

      - record: tenant_path:http_requests:rate5m
        expr: sum by (tenant, path) (rate(http_requests_total[5m]))

      - alert: ApiErrorRateHigh
        expr: job:http_errors:ratio5m > 0.05
        for: 5m
        labels:
          severity: page

      - alert: ApiSlowPath
        expr: path:http_request_duration_seconds:p99_5m > 2
        for: 10m
        labels:
          severity: ticket

      - alert: TenantTrafficSpike
        expr: tenant_path:http_requests:rate5m > 500
        for: 10m
        labels:
          severity: ticket

      - alert: ApiDown
        expr: up{job="api"} == 0
        for: 2m
        labels:
          severity: page
'''
RULES_NODE = '''groups:
  - name: node
    interval: 1m
    rules:
      - record: instance:node_cpu_utilisation:rate5m
        expr: 1 - avg by (instance) (rate(node_cpu_seconds_total{mode="idle"}[5m]))

      - alert: NodeHighCpu
        expr: instance:node_cpu_utilisation:rate5m > 0.9
        for: 15m
        labels:
          severity: ticket
'''


# ---------- 3번 시계열 만들기와 Prometheus 식 계산 (채점 기준)
RATE = r'''
def gen_series(rnd, kind):
    """kind: plain | gap | reset | lastreset | future | few"""
    T0 = 1766300000 + rnd.randint(0, 50000); n = 24; t = T0; v = rnd.randint(40000, 900000); S = []
    for i in range(n):
        S.append([t, v]); t += 15; v += rnd.randint(10, 260)
    T = S[-1][0] + rnd.randint(1, 14)
    if kind == 'future':
        T = S[-6][0] + rnd.randint(1, 14)
    w = [i for i, (x, y) in enumerate(S) if T - 120 < x <= T]
    if kind == 'gap':
        for i in rnd.sample(w[1:-1], 2): S[i] = None
    if kind in ('reset', 'lastreset'):
        k = rnd.choice(w[2:-2]) if kind == 'reset' else w[-1]
        base = rnd.randint(0, 40)
        for j in range(k, len(S)):
            S[j][1] = base; base += rnd.randint(10, 260)
    if kind == 'few':
        T = S[-1][0] + rnd.randint(1, 14)
        S = [s for s in S if s[0] <= T - 120 or s[0] == S[-1][0]]
    S = [s for s in S if s]
    return S, T
def prom(S, T):
    w = [(x, y) for x, y in S if T - 120 < x <= T]
    if len(w) < 2: return None
    c = sum(w[i - 1][1] for i in range(1, len(w)) if w[i][1] < w[i - 1][1])
    res = w[-1][1] - w[0][1] + c; sampled = w[-1][0] - w[0][0]; avg = sampled / (len(w) - 1)
    ds, de = w[0][0] - (T - 120), T - w[-1][0]
    if res > 0 and w[0][1] >= 0: ds = min(ds, sampled * (w[0][1] / res))
    th = avg * 1.1; ext = sampled + (ds if ds < th else avg / 2) + (de if de < th else avg / 2)
    rate = res * ext / sampled / 120.0
    a, b = w[-2], w[-1]
    ir = (b[1] if b[1] < a[1] else b[1] - a[1]) / (b[0] - a[0])
    return rate, ir, rate * 120.0
'''

CHK = YAML_PY + EXPR_PY + RATE + r'''
import glob, json, math, os, random, re, subprocess, sys, time, urllib.request, urllib.error
def fail(msg): print(msg); sys.exit(1)
def ans(): return json.load(open('/var/tmp/.lab_answer.json'))
def lab(): return json.load(open('/var/tmp/.lab_prom.json'))
def http(url, t=3, data=None):
    try:
        r = urllib.request.urlopen(url, data=data, timeout=t); return r.status, r.read().decode(errors='replace')
    except urllib.error.HTTPError as e: return e.code, e.read().decode(errors='replace')
    except Exception as e: fail('Prometheus(%s)에 연결하지 못했습니다: %s' % (url, e))
def state():
    st, b = http('http://127.0.0.1:9090/lab/state'); return json.loads(b)
def metric(text, name, **lb):
    for l in text.splitlines():
        if l.startswith(name) and (l[len(name)] in ' {'):
            got = dict(re.findall(r'(\w+)="([^"]*)"', l.split('}')[0])) if '{' in l else {}
            if all(got.get(k) == v for k, v in lb.items()): return float(l.rsplit(' ', 1)[1])
    return None
def yload(p):
    try: return load(open(p).read())
    except Exception as e: fail('%s 을 읽지 못했습니다: %s' % (p, e))

# ---------- 1 remote_write
def t_rw(mode):
    L = lab(); rs = {r['name']: r for r in L['remotes']}
    if mode == 'lag':
        p = '/root/lag.txt'
        if not os.path.exists(p): fail(p + ' 이 없습니다')
        mt = os.path.getmtime(p); got = {}
        for l in open(p):
            f = l.split()
            if not f: continue
            if len(f) != 2: fail('줄마다 `remote_name 초` 꼴이어야 합니다: ' + l.strip())
            try: got[f[0]] = float(f[1])
            except ValueError: fail('초가 숫자가 아닙니다: ' + l.strip())
        want = {}
        for n in rs:
            st, b = http('http://127.0.0.1:9090/lab/lag?name=%s&t=%f' % (n, mt))
            want[n] = json.loads(b)['lag']
        exp = sorted(n for n, v in want.items() if v > 60)
        if sorted(got) != exp: fail('밀린 원격 저장소 목록이 다릅니다')
        for n in exp:
            if abs(got[n] - want[n]) > max(120, want[n] * 0.15): fail('%s 의 밀린 초가 파일을 쓴 때의 값과 다릅니다' % n)
        return
    c = yload('/srv/prom/prometheus.yml'); rw = {}
    for r in c.get('remote_write') or []:
        if isinstance(r, dict): rw[str(r.get('name'))] = r
    if sorted(rw) != sorted(rs): fail('remote_write 의 원격 저장소 목록이 바뀌었습니다')
    for n, r in rs.items():
        cur = rw[n]
        if cur.get('url') != r['url']: fail(n + ' 의 url 이 바뀌었습니다')
        q = cur.get('queue_config') or {}
        if r['role'] == 'capped':
            mx = q.get('max_shards')
            if not isinstance(mx, int) or isinstance(mx, bool): fail(n + ' 의 max_shards 가 정수가 아닙니다')
            need = math.ceil(r['desired'])
            if mx < need: fail('%s 의 max_shards %d 로는 따라잡지 못합니다' % (n, mx))
            if mx > 2 * need: fail('%s 의 max_shards 가 필요한 양의 두 배를 넘습니다 (받는 쪽에 부담을 줍니다)' % n)
        elif q != r['q0']: fail('%s 의 queue_config 를 바꾸면 안 됩니다 (샤드가 모자라서 밀린 것이 아닙니다)' % n)
    if mode == 'conf': return
    s = state()
    if not s['ok']: fail('마지막 설정 다시 읽기가 실패한 상태입니다')
    for n, r in rs.items():
        if s['rw'].get(n, {}).get('max_shards') != (rw[n].get('queue_config') or {}).get('max_shards', 50): fail('고친 설정을 Prometheus 가 아직 읽지 않았습니다')

# ---------- 2 규칙 그룹 나누기
def t_groups(mode):
    A = ans(); cost = lab()['cost']; orig = A['rules']; heavy = A['heavy']
    files = sorted(glob.glob('/srv/prom/rules/*.yml')); groups = []
    for p in files:
        d = yload(p) or {}; seen = set()
        for g in d.get('groups') or []:
            if not isinstance(g, dict): fail(p + ': 그룹을 읽지 못했습니다')
            n = g.get('name')
            if not n or n in seen: fail('%s: 그룹 이름이 비었거나 겹칩니다' % p)
            seen.add(n)
            try: iv = pdur(g.get('interval', '30s'))
            except ValueError as e: fail('%s %s: %s' % (p, n, e))
            rr = []
            for r in g.get('rules') or []:
                if not isinstance(r, dict): fail('규칙을 읽지 못했습니다')
                rr.append({'name': str(r.get('record') or r.get('alert')), 'expr': ' '.join(str(r.get('expr')).split()), 'for': str(r.get('for')), 'labels': r.get('labels') or {},
                           'kind': 'record' if 'record' in r else 'alert'})
            groups.append((p, n, iv, rr))
    flat = [r for g in groups for r in g[3]]
    if sorted(r['name'] for r in flat) != sorted(orig): fail('규칙이 빠졌거나 두 번 들어 있습니다')
    for r in flat:
        o = orig[r['name']]
        if [r['kind'], r['expr'], r['for'], r['labels']] != [o['kind'], o['expr'], o['for'], o['labels']]: fail(r['name'] + ' 규칙의 내용이 바뀌었습니다')
    rec = [n for n in orig if orig[n]['kind'] == 'record']
    def uses(expr, name): return re.search(r'(?<![\w:])' + re.escape(name) + r'(?![\w:])', expr) is not None
    slow = {heavy} | {n for n in orig if uses(orig[n]['expr'], heavy)}
    where = {}
    for gi, (p, n, iv, rr) in enumerate(groups):
        for i, r in enumerate(rr): where[r['name']] = (gi, i)
    for p, n, iv, rr in groups:
        d = sum(cost.get(r['name'], 0.02) for r in rr)
        if d > 0.8 * iv: fail('그룹 %s 의 평가 시간이 %.1f초로 주기 %d초의 80%% 를 넘습니다' % (n, d, iv))
        for r in rr:
            lim = max(60 if r['name'] in slow else 0, orig[r['name']]['iv'])
            if iv > lim: fail('%s 의 평가 주기가 %d초입니다 (%d초를 넘으면 안 됩니다)' % (r['name'], iv, lim))
            for x in rec:
                if x != r['name'] and uses(r['expr'], x) and (where[x][0] != where[r['name']][0] or where[x][1] > where[r['name']][1]):
                    fail('%s 는 같은 그룹에서 %s 뒤에 있어야 합니다 (그래야 방금 계산한 값을 씁니다)' % (r['name'], x))
    if mode == 'file': return
    s = state()
    if not s['ok']: fail('마지막 설정 다시 읽기가 실패한 상태입니다')
    live = sorted((os.path.basename(f), n, iv, tuple(rr)) for f, n, iv, rr in s['groups'])
    mine = sorted((os.path.basename(p), n, float(iv), tuple(r['name'] for r in rr)) for p, n, iv, rr in groups)
    if live != mine: fail('고친 규칙 파일을 Prometheus 가 아직 읽지 않았습니다')

# ---------- 3 rate·irate·increase
def t_rate(mode):
    exe = '/root/promrate'
    if not os.access(exe, os.X_OK): fail(exe + ' 이 없거나 실행 파일이 아닙니다')
    rnd = random.Random()
    for i, kind in enumerate(['plain', 'gap', 'reset', 'lastreset', 'future', 'few', 'reset']):
        S, T = gen_series(rnd, kind)
        f = '/tmp/.lab_series_%d' % i
        open(f, 'w').write('# 유닉스초 값\n' + ''.join('%d %d\n' % (x, y) for x, y in S))
        try: r = subprocess.run([exe, f, str(T)], stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=5)
        except subprocess.TimeoutExpired: fail('promrate 가 5초 안에 끝나지 않습니다')
        os.remove(f)
        want = prom(S, T); out = r.stdout.split()
        if want is None:
            if out: fail('처음 보는 시계열 %d: 창 안 샘플이 2개보다 적으면 아무것도 찍지 않아야 합니다' % (i + 1))
            continue
        try: got = [float(x) for x in out]
        except ValueError: fail('처음 보는 시계열 %d: 숫자 세 개를 찍어야 합니다: %s' % (i + 1, r.stdout.strip()[:80]))
        if len(got) != 3: fail('처음 보는 시계열 %d: 숫자 세 개(rate irate increase)를 찍어야 합니다' % (i + 1))
        for nm, g, w in zip(('rate', 'irate', 'increase'), got, want):
            if abs(g - w) > max(0.01, abs(w) * 0.001): fail('처음 보는 시계열 %d(%s): %s 가 다릅니다' % (i + 1, {'plain': '고른 샘플', 'gap': '긁기 실패로 빠진 샘플', 'reset': '창 안의 재시작', 'lastreset': '마지막 샘플이 재시작', 'future': '평가 시각 뒤의 샘플'}[kind], nm))

# ---------- 4 조용히 실패한 다시 읽기
def t_reload(mode):
    st, text = http('http://127.0.0.1:9090/metrics')
    if mode == 'ok':
        if metric(text, 'prometheus_config_last_reload_successful') != 1: fail('마지막 설정 다시 읽기가 실패한 상태입니다')
        if state()['ok_ts'] <= ans()['setup_ts']: fail('설정을 성공적으로 다시 읽은 적이 없습니다')
        return
    if mode == 'targets':
        st, b = http('http://127.0.0.1:9090/api/v1/targets', 8); ts = json.loads(b)['data']['activeTargets']
        by = {}
        for t in ts: by.setdefault(t['labels']['job'], []).append((t['labels']['instance'], t['health']))
        iv = {t['labels']['job']: t.get('scrapeInterval') for t in ts if t['labels'].get('instance') == '127.0.0.1:9311'}
        if sorted(by.get('node', [])) != [('127.0.0.1:9100', 'up')]: fail('node job 의 대상이 원래와 다릅니다')
        if sorted(by.get('prometheus', [])) != [('127.0.0.1:9090', 'up')]: fail('prometheus job 의 대상이 원래와 다릅니다')
        pay = [j for j, v in by.items() if j not in ('node', 'prometheus') and ('127.0.0.1:9311', 'up') in v]
        if not pay: fail('결제 exporter(127.0.0.1:9311)를 긁는 job 이 없거나 down 입니다')
        if any(iv.get(j) != '10s' for j in pay): fail('결제 exporter 를 긁는 주기가 10초가 아닙니다')
        return
    s = state(); hit = []
    for r in s['rules']:
        if r['type'] != 'alerting': continue
        try: name, ms, op, th = parse_expr(r['query'])
        except ValueError: continue
        lb = {'__name__': name, 'job': 'prometheus', 'instance': '127.0.0.1:9090'}
        if name == 'prometheus_config_last_reload_successful' and sel_match(ms, lb) and compare(op, 0.0, th) and not compare(op, 1.0, th): hit.append(r['name'])
    if not hit: fail('다시 읽기가 실패하면 울리는 알림 규칙을 Prometheus 가 읽고 있지 않습니다')

# ---------- 5 이중화 두 대의 알림
ALERTS = [{'alertname': 'InstanceDown', 'severity': 'page', 'job': 'node', 'instance': '10.0.1.5:9100'},
          {'alertname': 'MongoReplicaLag', 'severity': 'ticket', 'replica_set': 'rs-orders', 'member': 'mongo-2'},
          {'alertname': 'KubePodCrashLooping', 'severity': 'page', 'namespace': 'shop', 'pod': 'cart-7d9f'},
          {'alertname': 'EdgeSyncLag', 'severity': 'ticket', 'cluster': 'edge-1'},
          {'alertname': 'Watchdog', 'severity': 'none'}]
def expand(tpl, m):
    def sub(x):
        k = x.group(1) or x.group(2)
        try: return m.group(int(k)) if k.isdigit() else m.group(k)
        except (IndexError, error_t): return ''
    return re.sub(r'\$\{(\w+)\}|\$(\w+)', sub, tpl) if m else tpl
error_t = re.error
def relabel(lb, cfgs):
    lb = dict(lb)
    for c in cfgs or []:
        if not isinstance(c, dict): fail('alert_relabel_configs 의 항목을 읽지 못했습니다')
        act = str(c.get('action', 'replace')).lower(); rx = str(c.get('regex', '(.*)'))
        try: R = re.compile('^(?:' + rx + ')$')
        except re.error: fail('정규식을 읽지 못했습니다: ' + rx)
        val = str(c.get('separator', ';')).join(lb.get(s, '') for s in (c.get('source_labels') or []))
        if act == 'replace':
            m = R.match(val)
            if not m or not c.get('target_label'): continue
            t = expand(str(c['target_label']), m); v = expand(str(c.get('replacement', '$1')), m)
            if v == '': lb.pop(t, None)
            else: lb[t] = v
        elif act == 'keep':
            if not R.match(val): return None
        elif act == 'drop':
            if R.match(val): return None
        elif act == 'labeldrop': lb = {k: v for k, v in lb.items() if not R.match(k)}
        elif act == 'labelkeep': lb = {k: v for k, v in lb.items() if R.match(k)}
        elif act == 'labelmap':
            for k, v in list(lb.items()):
                m = R.match(k)
                if m: lb[expand(str(c.get('replacement', '$1')), m)] = v
        else: fail('이 실습의 채점은 action %s 를 따지지 않습니다 (replace, keep, drop, labeldrop, labelkeep, labelmap)' % act)
    return {k: v for k, v in lb.items() if v != ''}
def t_ha(mode):
    out = {}
    for rep in ('a', 'b'):
        p = '/srv/prom/prom-%s.yml' % rep; c = yload(p) or {}
        g = c.get('global') or {}
        if (g.get('external_labels') or {}) != {'cluster': 'prod-kr', 'replica': rep}: fail(p + ': external_labels 는 그대로 두어야 합니다 (Thanos 가 replica 로 중복을 지웁니다)')
        if c.get('remote_write') != [{'url': 'http://thanos-receive:19291/api/v1/receive'}]: fail(p + ': remote_write 가 바뀌었습니다')
        al = c.get('alerting') or {}
        tg = sorted(str(t) for am in al.get('alertmanagers') or [] for sc in (am or {}).get('static_configs') or [] for t in (sc or {}).get('targets') or [])
        if mode == 'am':
            if tg != ['am-1:9093', 'am-2:9093']: fail(p + ': 알림을 보내는 Alertmanager 주소 목록이 알맞지 않습니다 (%s)' % ', '.join(tg))
            continue
        res = []
        for a in ALERTS:
            lb = dict(g.get('external_labels')); lb.update(a)
            res.append(relabel(lb, al.get('alert_relabel_configs')))
        out[rep] = res
    if mode == 'am': return
    for i, a in enumerate(ALERTS):
        want = dict(a); want.setdefault('cluster', 'prod-kr')
        for rep in ('a', 'b'):
            if out[rep][i] != want: fail('%s 알림이 Alertmanager 에 닿을 때의 레이블이 알맞지 않습니다 (prom-%s): %s' % (a['alertname'], rep, json.dumps(out[rep][i], ensure_ascii=False, sort_keys=True)))

if __name__ == '__main__':
    t = sys.argv[1]; m = sys.argv[2] if len(sys.argv) > 2 else ''
    {'rw': t_rw, 'groups': t_groups, 'rate': t_rate, 'reload': t_reload, 'ha': t_ha}[t](m)
'''
# 위 CHK 의 t_groups 가 쓰는 pdur 은 PROM 에만 있으므로 같은 정의를 붙인다
CHK = CHK.replace("def t_groups(mode):", r'''DUR = re.compile(r'^(?:(\d+)y)?(?:(\d+)w)?(?:(\d+)d)?(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?(?:(\d+)ms)?$')
def pdur(v):
    s = str(v)
    if s == '0': return 0.0
    m = DUR.match(s)
    if not s or not m or not any(m.groups()): raise ValueError('not a valid duration string: "%s"' % s)
    y, w, d, h, mi, se, ms = [int(x or 0) for x in m.groups()]
    return y * 31536000 + w * 604800 + d * 86400 + h * 3600 + mi * 60 + se + ms / 1000.0
def t_groups(mode):''', 1)

PREP = ("cd /; pkill -f '^python3 /srv/lab/' 2>/dev/null; sleep 0.3; rm -rf /srv/lab /srv/prom /var/log/prometheus /root/lag.txt /root/promrate /tmp/*.txt /var/tmp/.lab_*; "
        "mkdir -p /srv/lab /srv/prom/rules /var/log/prometheus; " + put('/var/tmp/.lab_chk.py', CHK) + ' && ' + put('/srv/lab/yaml_mini.py', YAML_PY) + ' && ' + put('/srv/lab/prom.py', PROM))

PY = r'''import base64, importlib.machinery, json, math, os, random, socket, subprocess, sys, threading, time, urllib.request, urllib.error
C = importlib.machinery.SourceFileLoader('chk', '/var/tmp/.lab_chk.py').load_module()
def W(p, b, mode=0o644):
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w').write(base64.b64decode(b).decode()); os.chmod(p, mode)
def start(args, port=None, pidfile=None, out='/dev/null'):
    p = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=open(out, 'a'), stderr=subprocess.STDOUT, start_new_session=True)
    if pidfile: open(pidfile, 'w').write('%d\n' % p.pid)
    if port:
        for i in range(80):
            try: socket.create_connection(('127.0.0.1', port), 1).close(); return p.pid
            except OSError: time.sleep(0.1)
        raise SystemExit('port %d did not open' % port)
    return p.pid
def prom(lab):
    json.dump(lab, open('/var/tmp/.lab_prom.json', 'w'))
    return start(['python3', '/srv/lab/prom.py'], 9090, '/run/prometheus.pid', '/var/log/prometheus/stderr.log')
'''


def setup(py, files=()):
    body = PY + ''.join(f"W({p!r}, {b64(t)!r}, {m})\n" for p, t, m in files) + py
    return PREP + ' && ' + put('/var/tmp/.s.py', body) + ' && python3 /var/tmp/.s.py; rc=$?; rm -f /var/tmp/.s.py; exit $rc'


def run(task, arg=''):
    return f'python3 /var/tmp/.lab_chk.py {task} {arg}'.strip()


# ---------- 1 remote_write 큐 밀림
S1 = setup(r'''
rnd = random.Random()
names = ['longterm', 'analytics', 'dr-site']; rnd.shuffle(names)
urls = {'longterm': 'http://longterm-store:9201/api/v1/write', 'analytics': 'http://analytics-ingest:8080/prometheus/write', 'dr-site': 'http://dr-receive.backup:19291/api/v1/receive'}
cap_max = rnd.choice([4, 6, 8])
roles = [('ok', 50, round(rnd.uniform(2.1, 3.8), 2), rnd.uniform(3, 6)), ('capped', cap_max, round(cap_max * rnd.uniform(1.6, 2.2), 2), rnd.uniform(400, 900)),
         ('failing', 50, round(rnd.uniform(8.2, 12.6), 2), rnd.uniform(500, 1100))]
rem = []; conf = ['global:', '  scrape_interval: 15s', '  evaluation_interval: 30s', '', 'scrape_configs:', '  - job_name: prometheus', '    static_configs:', "      - targets: ['127.0.0.1:9090']", '', 'remote_write:']
for n, (role, mx, des, lag0) in zip(names, roles):
    q0 = {'capacity': 10000, 'max_shards': mx, 'max_samples_per_send': 2000}
    rem.append({'name': n, 'url': urls[n], 'role': role, 'max0': mx, 'desired': des, 'lag0': lag0, 'q0': q0})
    conf += ['  - name: ' + n, '    url: ' + urls[n], '    queue_config:', '      capacity: 10000', '      max_shards: %d' % mx, '      max_samples_per_send: 2000', '']
open('/srv/prom/prometheus.yml', 'w').write('\n'.join(conf))
prom({'remotes': rem, 'in_rate': rnd.randint(42000, 65000)})
''')

# ---------- 2 규칙 그룹 나누기
S2 = setup(r'''
rnd = random.Random()
heavy, other = rnd.sample(['path:http_request_duration_seconds:p99_5m', 'tenant_path:http_requests:rate5m'], 2)
cost = {'job:http_requests:rate5m': round(rnd.uniform(0.6, 1.2), 3), 'job:http_errors:ratio5m': round(rnd.uniform(0.8, 1.5), 3),
        heavy: round(rnd.uniform(25.5, 28.5), 3), other: round(rnd.uniform(3.0, 4.5), 3),
        'ApiErrorRateHigh': 0.012, 'ApiSlowPath': 0.009, 'TenantTrafficSpike': 0.011, 'ApiDown': 0.004,
        'instance:node_cpu_utilisation:rate5m': round(rnd.uniform(0.3, 0.6), 3), 'NodeHighCpu': 0.006}
open('/srv/prom/prometheus.yml', 'w').write("global:\n  scrape_interval: 15s\n  evaluation_interval: 30s\n\nrule_files:\n  - rules/*.yml\n\nscrape_configs:\n  - job_name: prometheus\n    static_configs:\n      - targets: ['127.0.0.1:9090']\n")
rules = {}
for p in ('/srv/prom/rules/api.yml', '/srv/prom/rules/node.yml'):
    for g in C.load(open(p).read())['groups']:
        for r in g['rules']:
            rules[str(r.get('record') or r.get('alert'))] = {'iv': C.pdur(g.get('interval', '30s')), 'kind': 'record' if 'record' in r else 'alert', 'expr': ' '.join(str(r['expr']).split()), 'for': str(r.get('for')), 'labels': r.get('labels') or {}}
json.dump({'heavy': heavy, 'rules': rules}, open('/var/tmp/.lab_answer.json', 'w'))
prom({'cost': cost})
''', [('/srv/prom/rules/api.yml', RULES_API, '0o644'), ('/srv/prom/rules/node.yml', RULES_NODE, '0o644')])

# ---------- 3 rate·irate·increase
S3 = setup(r'''
S, T = C.gen_series(random.Random(), 'reset')
open('/srv/prom/series.txt', 'w').write('# http_requests_total{job="api"} 의 샘플 (유닉스초 값). 15초마다 긁는다\n' + ''.join('%d %d\n' % (x, y) for x, y in S))
r, ir, inc = C.prom(S, T)
open('/srv/prom/panel.txt', 'w').write('평가 시각 %d 에 Grafana 가 보여 준 값\n  rate(http_requests_total{job="api"}[2m])     %.4f\n  irate(http_requests_total{job="api"}[2m])    %.4f\n  increase(http_requests_total{job="api"}[2m]) %.4f\n' % (T, r, ir, inc))
open('/srv/prom/eval_time.txt', 'w').write('%d\n' % T)
''')

# ---------- 4 조용히 실패한 설정 다시 읽기
EXP4 = r'''import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
# node exporter(9100)와 결제 exporter(9311) 흉내
def serve(port, body):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            b = body.encode(); self.send_response(200); self.send_header('Content-Type', 'text/plain; version=0.0.4'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    ThreadingHTTPServer(('127.0.0.1', port), H).serve_forever()
threading.Thread(target=serve, args=(9100, 'node_load1 0.42\n'), daemon=True).start()
serve(9311, '# TYPE payments_processed_total counter\npayments_processed_total 18233\n')
'''
CONF4 = '''global:
  scrape_interval: 15s
  evaluation_interval: 30s

rule_files:
  - rules/*.yml

scrape_configs:
  - job_name: prometheus
    static_configs:
      - targets: ['127.0.0.1:9090']

  - job_name: node
    static_configs:
      - targets: ['127.0.0.1:9100']
'''
ADD4 = '''
  # 2026-12-21 추가: 결제 exporter (결제는 10초마다 보고 싶다)
  - job_name: node
    scrape_interval: 10s
    scrape_timeout: 15s
    static_configs:
      - targets: ['127.0.0.1:9311']
'''
ALERTS4 = '''groups:
  - name: targets
    rules:
      - alert: TargetDown
        expr: up == 0
        for: 5m
        labels:
          severity: page
'''
S4 = setup(r'''
start(['python3', '/srv/lab/exporters.py'], 9311)
pid = prom({})
open('/srv/prom/prometheus.yml', 'a').write(ADD)
os.kill(pid, 1); time.sleep(0.5)
json.dump({'setup_ts': time.time()}, open('/var/tmp/.lab_answer.json', 'w'))
'''.replace('ADD', repr(ADD4)), [('/srv/lab/exporters.py', EXP4, '0o644'), ('/srv/prom/prometheus.yml', CONF4, '0o644'), ('/srv/prom/rules/alerts.yml', ALERTS4, '0o644')])

# ---------- 5 이중화 두 대의 알림 중복
def promconf(rep, ams):
    return f'''global:
  scrape_interval: 15s
  evaluation_interval: 30s
  external_labels:
    cluster: prod-kr
    replica: {rep}

alerting:
  alertmanagers:
    - static_configs:
        - targets: {ams}

rule_files:
  - rules/*.yml

remote_write:
  - url: http://thanos-receive:19291/api/v1/receive
'''
RECV5 = '''# Alertmanager(am-1) 가 2026-12-21 03:10 에 받은 알림 (같은 묶음 안의 알림 레이블)
{alertname="InstanceDown", cluster="prod-kr", instance="10.0.1.5:9100", job="node", replica="a", severity="page"}
{alertname="InstanceDown", cluster="prod-kr", instance="10.0.1.5:9100", job="node", replica="b", severity="page"}
{alertname="MongoReplicaLag", cluster="prod-kr", member="mongo-2", replica="a", replica_set="rs-orders", severity="ticket"}
{alertname="MongoReplicaLag", cluster="prod-kr", member="mongo-2", replica="b", replica_set="rs-orders", severity="ticket"}

# am-2 는 prom-b 의 알림을 받지 못한 때가 있었다 (am-lb 가 am-1 로만 보낸 시간)
'''
S5 = setup(r'''
pass
''', [('/srv/prom/prom-a.yml', promconf('a', "['am-1:9093', 'am-2:9093']"), '0o644'), ('/srv/prom/prom-b.yml', promconf('b', "['am-lb:9093']"), '0o644'),
      ('/srv/am/received.txt', RECV5, '0o644')])


b = SetBuilder(1509, 'Prometheus 운영 손연습 5: remote_write 큐 밀림, 주기를 넘는 규칙 그룹 나누기, rate·irate·increase 계산, 조용히 실패한 다시 읽기, 이중화 두 대의 알림 중복',
               'Prometheus 서버 자체를 운영하는 손을 익힙니다. 자기 메트릭으로 remote_write 가 몇 초 밀렸는지와 그 까닭(샤드 상한·받는 쪽 오류)을 가려 고치고, 평가 시간이 주기를 넘는 규칙 그룹을 의존 관계를 지키며 나누고, '
               'rate·irate·increase 를 Prometheus 처럼 직접 계산해 increase 가 정수가 아닌 까닭을 보고, SIGHUP 뒤 조용히 실패한 설정을 메트릭·로그로 찾아 고치고, 이중화한 두 대가 보내는 알림이 한 번만 오게 합니다.',
               'linux', '관측', 145, 1509, '🛰️',
               [{"title": "Prometheus remote write 튜닝", "url": "https://prometheus.io/docs/practices/remote_write/"},
                {"title": "Prometheus 녹화 규칙과 그룹", "url": "https://prometheus.io/docs/prometheus/latest/configuration/recording_rules/"},
                {"title": "PromQL rate()·irate()·increase()", "url": "https://prometheus.io/docs/prometheus/latest/querying/functions/#rate"},
                {"title": "Prometheus 설정 다시 읽기 (configuration)", "url": "https://prometheus.io/docs/prometheus/latest/configuration/configuration/"},
                {"title": "Alertmanager 고가용성 (Prometheus 쪽 설정)", "url": "https://prometheus.io/docs/alerting/latest/alertmanager/#high-availability"}], 1509)
b.use_case = 'Prometheus 가 원격 저장소에 밀리거나, 규칙 평가가 늦거나, 설정이 조용히 안 먹거나, 이중화 알림이 두 번 올 때 서버 자체의 메트릭으로 원인을 짚고 고칠 수 있어요.'

# 1
b.nt('remote_write 가 몇 초 밀렸는지 읽고 샤드가 모자란 곳만 고치기',
     '장기 보관 대시보드의 최근 몇 분이 비어 있습니다. Prometheus(`127.0.0.1:9090`, 설정 `/srv/prom/prometheus.yml`)는 원격 저장소 세 곳에 `remote_write` 로 보냅니다. '
     '이 실습의 Prometheus 는 흉내 서버(`/srv/lab/prom.py`)라 `/metrics` 의 자기 메트릭과 설정 다시 읽기(`curl -X POST 127.0.0.1:9090/-/reload`)만 합니다.\n\n'
     '1. `/metrics` 로 원격 저장소마다 **몇 초 밀렸는지** 재서, **60초 넘게 밀린** 곳만 `/root/lag.txt` 에 `remote_name 초` 꼴로 한 줄씩 쓰세요(초는 정수, 파일을 쓴 때의 값).\n'
     '2. 밀린 곳 가운데 **샤드 수 상한 때문에** 따라잡지 못하는 곳만 `queue_config` 를 고치고 Prometheus 가 다시 읽게 하세요. 상한은 필요한 만큼만 올리고(두 배를 넘기지 않음), 다른 원격 저장소의 설정은 건드리지 않습니다.',
     '받아들인 가장 최근 샘플 시각과, 원격 저장소마다 보내는 데 성공한 가장 최근 샘플 시각을 각각 내보내는 메트릭이 있습니다. 샤드는 지금 수·상한·Prometheus 가 원하는 수가 따로 나옵니다. 받는 쪽이 오류를 내면 무엇이 늘어나는지도 보세요.',
     "M=$(curl -s 127.0.0.1:9090/metrics)\n"
     "echo \"$M\" | grep -E '^prometheus_remote_storage_(highest_timestamp_in_seconds|queue_highest_sent_timestamp_seconds|shards|shards_max|shards_desired|samples_retried_total)'\n"
     "echo \"$M\" | awk 'function nm(s) { match(s, /remote_name=\"[^\"]*\"/); return substr(s, RSTART + 13, RLENGTH - 14) }\n"
     "  /^prometheus_remote_storage_highest_timestamp_in_seconds / { h = $2 }\n"
     "  /^prometheus_remote_storage_queue_highest_sent_timestamp_seconds/ { s[nm($0)] = $2 }\n"
     "  END { for (n in s) if (h - s[n] > 60) printf \"%s %d\\n\", n, h - s[n] }' | tee /root/lag.txt\n"
     "echo \"$M\" | awk 'function nm(s) { match(s, /remote_name=\"[^\"]*\"/); return substr(s, RSTART + 13, RLENGTH - 14) }\n"
     "  /^prometheus_remote_storage_shards_max/ { m[nm($0)] = $2 } /^prometheus_remote_storage_shards_desired/ { d[nm($0)] = $2 }\n"
     "  END { for (n in m) if (d[n] > m[n]) { c = int(d[n]); if (c < d[n]) c++; print n, c + 2 } }' > /tmp/cap.txt\n"
     "cat /tmp/cap.txt\n"
     "read name want < /tmp/cap.txt\n"
     "awk -v n=\"$name\" -v w=\"$want\" '$0 == \"  - name: \" n { f = 1 } f && /max_shards:/ { sub(/[0-9]+/, w); f = 0 } { print }' /srv/prom/prometheus.yml > /tmp/p.yml && cat /tmp/p.yml > /srv/prom/prometheus.yml\n"
     "curl -s -X POST 127.0.0.1:9090/-/reload; curl -s 127.0.0.1:9090/metrics | grep -E 'shards_max|shards_desired'\n\n"
     "# 밀린 초 = highest_timestamp_in_seconds - queue_highest_sent_timestamp_seconds. 샤드가 상한(shards_max)에 붙어 있고 shards_desired 가 더 크면 상한 때문이다.\n"
     "# 다른 하나는 샤드가 상한 아래인데 samples_retried_total 이 빠르게 늘고 보낸 수는 거의 늘지 않는다. 받는 쪽 오류라 샤드를 늘리면 재시도만 더 몰린다",
     S1,
     [chk('밀린 원격 저장소와 밀린 초를 적었다', run('rw', 'lag')),
      chk('상한 때문에 밀린 곳만 고쳤다', run('rw', 'conf')),
      chk('Prometheus 가 고친 설정을 읽었다', run('rw', 'live'))])

# 2
b.nt('평가가 주기를 넘는 규칙 그룹을 의존 관계를 지키며 나누기',
     '`ApiErrorRateHigh` 알림이 가끔 몇 분씩 늦게 울립니다. 규칙 파일은 `/srv/prom/rules/*.yml` 이고, Prometheus(`127.0.0.1:9090`)는 `/api/v1/rules` 에 그룹·규칙마다 마지막 평가 시간(`evaluationTime`, 초)을, `/metrics` 에 그룹별 평가 메트릭을 내보냅니다.\n\n'
     '규칙을 그룹으로 다시 나누고 Prometheus 가 다시 읽게 하세요(`curl -X POST 127.0.0.1:9090/-/reload`). 지킬 것:\n\n'
     '- 그룹마다 평가 시간의 합이 그 그룹 주기의 **80% 이하**.\n'
     '- 규칙마다 평가 주기는 지금 값(전역 기본 30초, `node` 그룹 1분)보다 늘리지 않습니다. 단 가장 무거운 녹화 규칙 하나와 **그 결과를 쓰는 규칙**만 **60초**까지 늦춰도 된다고 팀이 합의했습니다.\n'
     '- 녹화 규칙의 결과를 쓰는 규칙은 그 녹화 규칙과 **같은 그룹, 그 뒤**에 둡니다.\n'
     '- 규칙의 내용(이름·식·for·labels)은 그대로 두고, 빠지거나 두 번 들어가면 안 됩니다.',
     '한 그룹의 규칙은 차례로 하나씩 평가되고, 그룹끼리는 따로 돕니다. 평가가 주기보다 오래 걸리면 다음 평가를 건너뜁니다(`iterations_missed`). 어느 규칙이 무거운지는 `evaluationTime` 으로, 누가 누구 결과를 쓰는지는 식 안의 이름으로 봅니다.',
     "curl -s 127.0.0.1:9090/metrics | grep -E '^prometheus_rule_group_(interval_seconds|last_duration_seconds|iterations_missed_total)'\n"
     "curl -s 127.0.0.1:9090/api/v1/rules | python3 -c 'import json, sys\n"
     "for g in json.load(sys.stdin)[\"data\"][\"groups\"]:\n"
     "    for r in g[\"rules\"]: print(g[\"name\"], r[\"evaluationTime\"], r[\"name\"])' | sort -k2 -n\n"
     "python3 - <<'EOF'\n"
     "import json, re, urllib.request\n"
     "rs = [r for g in json.load(urllib.request.urlopen('http://127.0.0.1:9090/api/v1/rules'))['data']['groups'] if g['name'] == 'api' for r in g['rules']]\n"
     "heavy = max(rs, key=lambda r: r['evaluationTime'])['name']\n"
     "p = '/srv/prom/rules/api.yml'; text = open(p).read()\n"
     "blocks = re.split(r'\\n(?=      - (?:record|alert): )', text.split('    rules:\\n', 1)[1].rstrip() + '\\n')\n"
     "name = lambda b: re.search(r'- (?:record|alert): (\\S+)', b).group(1)\n"
     "slow = [b for b in blocks if name(b) == heavy or re.search(r'(?<![\\w:])' + re.escape(heavy) + r'(?![\\w:])', b.split('expr:')[1].split('\\n')[0])]\n"
     "fast = [b for b in blocks if b not in slow]\n"
     "out = 'groups:\\n  - name: api\\n    rules:\\n' + '\\n'.join(x.rstrip() + '\\n' for x in fast)\n"
     "out += '\\n  - name: api-slow\\n    interval: 1m\\n    rules:\\n' + '\\n'.join(x.rstrip() + '\\n' for x in slow)\n"
     "open(p, 'w').write(out); print(out)\n"
     "EOF\n"
     "curl -s -X POST 127.0.0.1:9090/-/reload; curl -s 127.0.0.1:9090/metrics | grep -E '^prometheus_rule_group_last_duration_seconds'\n\n"
     "# 무거운 규칙 하나 때문에 그룹 전체가 주기를 넘어 알림 규칙까지 평가를 건너뛰었다. 그룹을 나누면 따로 돈다.\n"
     "# 그 결과를 쓰는 알림은 같은 그룹 뒤에 두어야 방금 계산한 값을 본다(다른 그룹이면 한 주기 늦은 값을 볼 수 있다). 주기를 통째로 늘리면 급한 알림까지 늦어진다",
     S2,
     [chk('그룹마다 평가 시간이 주기 안에 들고 의존 순서를 지킨다', run('groups', 'file')),
      chk('Prometheus 가 고친 규칙 파일을 읽었다', run('groups', 'live'))])

# 3
b.nt('rate·irate·increase 를 Prometheus 처럼 계산하는 스크립트',
     '`increase(http_requests_total{job="api"}[2m])` 패널(`/srv/prom/panel.txt`)이 소수점 있는 값을 보여 줘서 "요청 수가 어떻게 소수냐"는 질문을 받았습니다. 샘플은 `/srv/prom/series.txt`(`유닉스초 값`, 시각 순), 평가 시각은 `/srv/prom/eval_time.txt` 에 있습니다.\n\n'
     '`/root/promrate 파일 평가시각` 으로 돌리면 창 **2분**의 `rate irate increase` 를 공백으로 나눠 한 줄에 찍는 실행 파일을 만드세요(셸·awk·python 아무거나, `#` 줄은 건너뜀). Prometheus 는 이렇게 셉니다.\n\n'
     '- 창은 **(평가시각 − 120초, 평가시각]** 입니다. 창 안 샘플이 2개보다 적으면 결과가 없습니다(아무것도 찍지 않음).\n'
     '- 값이 앞 샘플보다 줄었으면 카운터가 다시 시작한 것으로 보고, 줄기 전 값을 더해 이어 붙입니다.\n'
     '- `rate` 는 창 안 첫·마지막 샘플 사이의 (이어 붙인) 증가량을 그 사이 시간으로 나눈 기울기를 **창 양 끝까지 같은 기울기로 늘려 잡은** 초당 값이고, `increase` 는 `rate × 창 길이` 입니다(이 실습의 샘플은 15초마다라 늘려 잡는 길이가 늘 창 끝까지입니다).\n'
     '- `irate` 는 창 안 **마지막 두 샘플**만 씁니다(마지막이 줄었으면 마지막 값 자체가 증가량).\n\n'
     '`/srv/prom/panel.txt` 의 세 값과 같게 나와야 하고, 채점은 처음 보는 시계열(긁기 실패로 빠진 샘플, 재시작, 평가 시각 뒤의 샘플 등)로 다시 돌립니다.',
     '`awk -v T=평가시각` 으로 창 안 샘플만 배열에 모은 뒤 END 에서 계산하면 됩니다. 평가 시각 뒤의 샘플도 파일에 있을 수 있습니다. 소수는 넉넉히(예: 소수점 넷째 자리) 찍으세요.',
     "cat /srv/prom/panel.txt\n"
     "cat > /root/promrate <<'EOF'\n"
     "#!/bin/sh\n"
     "# 사용: promrate 파일 평가시각 → rate irate increase (창 2분)\n"
     "awk -v T=\"$2\" '!/^#/ && NF == 2 && $1 > T - 120 && $1 <= T { n++; t[n] = $1; v[n] = $2 }\n"
     "END {\n"
     "  if (n < 2) exit\n"
     "  c = 0; for (i = 2; i <= n; i++) if (v[i] < v[i - 1]) c += v[i - 1]\n"
     "  r = (v[n] - v[1] + c) / (t[n] - t[1])\n"
     "  d = (v[n] < v[n - 1]) ? v[n] : v[n] - v[n - 1]\n"
     "  printf \"%.4f %.4f %.4f\\n\", r, d / (t[n] - t[n - 1]), r * 120 }' \"$1\"\n"
     "EOF\n"
     "chmod +x /root/promrate\n"
     "/root/promrate /srv/prom/series.txt $(cat /srv/prom/eval_time.txt)\n\n"
     "# 창 안 샘플은 창 끝에서 몇 초씩 떨어져 있어 실제로 본 구간은 120초보다 짧다. Prometheus 는 그 기울기로 창 끝까지 늘려 잡으므로 increase 는 '본 증가량 × 120 / 본 구간' 이라 정수가 아니다.\n"
     "# irate 는 마지막 두 샘플만 보니 그래프가 출렁이고 몇 분짜리 알림 식에는 맞지 않는다. 샘플이 창 끝에서 평균 간격의 1.1배보다 멀면(대상이 사라짐) 반 간격만 늘려 잡는다",
     S3,
     [chk('처음 보는 시계열에서도 rate·irate·increase 가 Prometheus 와 같다', run('rate'))])

# 4
b.nt('SIGHUP 뒤 조용히 실패한 설정을 찾아 고치고 실패를 알리는 규칙 더하기',
     '어제 동료가 `/srv/prom/prometheus.yml` 에 결제 exporter(`127.0.0.1:9311`)를 긁는 job 을 더하고 `kill -HUP` 으로 Prometheus 에 다시 읽게 했습니다(종료 코드 0). 그런데 오늘 결제 메트릭이 하나도 없습니다. '
     'Prometheus 는 `127.0.0.1:9090`(흉내 서버 `/srv/lab/prom.py`, 로그 `/var/log/prometheus/prometheus.log`)입니다.\n\n'
     '1. 다시 읽기가 실패했는지 Prometheus 의 **자기 메트릭**과 로그로 확인하고, 설정을 고쳐 결제 exporter 를 긁게 하세요. 기존 job(`prometheus`, `node`)과 대상은 그대로여야 하고, 결제는 10초마다 긁는다는 뜻은 지킵니다.\n'
     '2. 다음에는 이런 실패를 사람이 알 수 있게, **설정 다시 읽기가 실패한 상태면 참이 되는 알림 규칙**을 `/srv/prom/rules/` 아래 파일에 더하고 다시 읽게 하세요(식은 `메트릭{매처} 비교 숫자` 꼴).\n\n'
     '`curl -X POST 127.0.0.1:9090/-/reload` 는 실패하면 500 과 오류를 돌려줍니다. 오류는 한 번에 하나씩만 나옵니다. JSON 응답(`/api/v1/targets`)은 `python3 -m json.tool` 로 펼쳐 보면 읽기 쉽습니다.',
     '`/metrics` 에서 `reload` 가 든 메트릭을 찾아보세요. 하나를 고쳐 다시 읽어도 또 실패하면 새 오류 문구를 끝까지 읽으세요. 오류는 한 번에 하나씩만 나옵니다.',
     "curl -s 127.0.0.1:9090/metrics | grep reload\n"
     "tail -n 2 /var/log/prometheus/prometheus.log\n"
     "sed -i 's/^    scrape_timeout: 15s$/    scrape_timeout: 8s/' /srv/prom/prometheus.yml\n"
     "curl -s -X POST 127.0.0.1:9090/-/reload; echo\n"
     "awk '/job_name: node$/ { n++; if (n == 2) sub(/node$/, \"payments\") } { print }' /srv/prom/prometheus.yml > /tmp/p.yml && cat /tmp/p.yml > /srv/prom/prometheus.yml\n"
     "cat > /srv/prom/rules/prometheus.yml <<'EOF'\n"
     "groups:\n"
     "  - name: prometheus-self\n"
     "    rules:\n"
     "      - alert: PrometheusConfigReloadFailed\n"
     "        expr: prometheus_config_last_reload_successful == 0\n"
     "        for: 10m\n"
     "        labels:\n"
     "          severity: ticket\n"
     "EOF\n"
     "curl -s -X POST 127.0.0.1:9090/-/reload; echo\n"
     "curl -s 127.0.0.1:9090/metrics | grep reload\n"
     "curl -s 127.0.0.1:9090/api/v1/targets | python3 -m json.tool | grep -E '\"(job|instance|health)\"'\n\n"
     "# SIGHUP 은 실패해도 아무 말이 없고 Prometheus 는 옛 설정으로 계속 돈다. prometheus_config_last_reload_successful 이 0 인지, 로그의 'Error reloading config' 로 안다.\n"
     "# 고치기 전에 promtool check config 로 미리 거르고, 반영은 /-/reload(실패하면 500)로 하면 바로 안다. 실패 알림은 for 를 두어 고치는 동안의 잠깐 실패에는 울리지 않게 한다",
     S4,
     [chk('설정 다시 읽기가 성공한 상태다', run('reload', 'ok')),
      chk('결제 exporter 를 긁고 기존 대상은 그대로다', run('reload', 'targets')),
      chk('다시 읽기 실패를 알리는 규칙을 Prometheus 가 읽었다', run('reload', 'rule'))])

# 5
b.nt('이중화한 Prometheus 두 대의 알림이 한 번만 오게 하기',
     '같은 대상을 긁는 Prometheus 두 대(`/srv/prom/prom-a.yml`, `/srv/prom/prom-b.yml`)가 같은 규칙으로 알림을 보내는데, 당직자는 같은 알림을 두 번씩 받습니다(`/srv/am/received.txt`). '
     'Alertmanager 는 `am-1:9093`, `am-2:9093` 두 대가 서로 알림 상태를 나누는 클러스터이고, `am-lb:9093` 은 그 앞의 부하 분산기입니다. Alertmanager 는 레이블이 똑같은 알림만 하나로 봅니다.\n\n'
     '두 설정 파일을 고치세요.\n\n'
     '- 두 대가 보낸 같은 알림이 Alertmanager 에 **똑같은 레이블**로 닿게 하세요. `cluster` 레이블은 남아야 하고, 알림 자신의 레이블은 그대로여야 합니다.\n'
     '- 두 대 모두 Alertmanager 클러스터에 맞는 주소로 알림을 보내게 하세요.\n'
     '- `external_labels` 와 `remote_write` 는 그대로 둡니다(장기 보관 쪽 Thanos 가 `replica` 로 두 대의 중복을 지웁니다).\n\n'
     '이 실습에는 Prometheus·Alertmanager 프로세스가 없습니다. 채점은 알림 몇 개에 `external_labels` 를 붙이고 알림 쪽 relabel 규칙을 Prometheus 처럼 적용해 봅니다.',
     '`external_labels` 는 밖으로 나가는 모든 것(알림, remote_write, federation)에 붙습니다. 알림에만 적용되는 relabel 설정이 `alerting` 아래에 있습니다. 레이블 이름이 비슷한 알림 레이블도 있으니 정규식은 이름 전체와 맞는다는 점을 기억하세요. 부하 분산기 뒤로 보내면 Alertmanager 한 대가 죽었을 때 어떻게 될지도 생각해 보세요.',
     "cat /srv/am/received.txt; grep -n -A3 'alertmanagers' /srv/prom/prom-*.yml\n"
     "for f in /srv/prom/prom-a.yml /srv/prom/prom-b.yml; do\n"
     "  sed -i \"s/targets: \\['am-lb:9093'\\]/targets: ['am-1:9093', 'am-2:9093']/\" $f\n"
     "  awk '/^alerting:$/ { print; print \"  alert_relabel_configs:\"; print \"    - action: labeldrop\"; print \"      regex: replica\"; next } { print }' $f > /tmp/p.yml && cat /tmp/p.yml > $f\n"
     "done\n"
     "cat /srv/prom/prom-b.yml\n\n"
     "# replica 는 두 대를 가르는 external_label 이라 알림에 붙으면 두 알림의 레이블이 달라 Alertmanager 가 중복을 못 지운다. 알림에서만 labeldrop 으로 뗀다.\n"
     "# 정규식은 레이블 이름 전체와 맞으니 replica 라고 써야 replica_set 같은 알림 레이블이 살아남는다. Alertmanager 는 부하 분산기 없이 모든 인스턴스에 직접 보내야 한쪽이 죽어도 클러스터가 알림 상태를 나눈다",
     S5,
     [chk('두 대 모두 Alertmanager 클러스터에 알맞게 보낸다', run('ha', 'am')),
      chk('같은 알림이 두 대에서 똑같은 레이블로 닿는다', run('ha', 'labels'))])

b.choice('irate 를 for 가 있는 알림에 쓸 때',
         '`irate(http_requests_total{job="api"}[5m]) > 100` 에 `for: 10m` 을 단 알림이 있습니다. 15초마다 긁고 30초마다 평가합니다. 그래프로 보면 20분째 초당 120건 안팎인데 알림이 울리지 않습니다. 까닭과 고칠 방향으로 맞는 것을 고르세요.',
         '`for` 가 있는 알림이 firing 이 되려면 평가 결과가 어떻게 이어져야 하는지, 그 값이 몇 개의 샘플에서 나오는지 생각해 보세요.',
         ['irate 는 마지막 두 샘플의 순간 기울기라 한 번만 문턱 아래로 출렁여도 pending 이 처음부터 다시 시작된다. rate(...[5m]) 로 바꾼다', '창 [5m] 이 for 10m 보다 짧아서 평가할 때마다 앞선 5분을 잊고 pending 시간이 이어지지 않는다. 창을 for 와 같은 [10m] 로 늘린다', 'irate 는 카운터 리셋을 보정하지 않아 Pod 가 다시 뜰 때 음수가 나오고 식이 거짓이 된다. increase(...[5m]) / 300 으로 바꿔 보정한다', 'irate 결과는 job 레이블까지 모두 잃어서 Alertmanager 로 보낼 알림 레이블이 비게 된다. sum by (job) 으로 묶어 레이블을 되살린다'], 0,
         '`for: 10m` 은 10분 동안 **평가마다 빠짐없이** 참이어야 firing 이 되고, 한 번이라도 거짓이면 pending 이 버려져 처음부터 다시 셉니다. `irate` 는 창이 5분이어도 마지막 두 샘플(15초 사이)만 써서 순간 출렁임이 그대로 드러나므로, 평균 120 이어도 가끔 100 아래로 떨어지면 끝내 울리지 않습니다. 몇 분짜리 판단에는 창 전체를 고르게 보는 `rate` 를 씁니다. '
         '창 길이와 `for` 는 따로 동작합니다. `for` 의 시간은 규칙 상태가 들고 있으니 창이 짧다고 잊지 않습니다. `irate` 도 리셋을 보정합니다(마지막 값이 줄었으면 그 값 자체를 증가량으로 봄). `irate` 는 메트릭 이름(`__name__`)만 떼고 `job` 같은 레이블은 그대로 둡니다.')

b.fill('원격 저장소가 밀리면 울리는 알림 식',
       '1번에서 손으로 잰 "밀린 초"를 모든 원격 저장소에 대해 알림으로 걸려 합니다. 왼쪽 메트릭에는 `remote_name`·`url` 레이블이 없고 오른쪽에는 있습니다. 빈칸을 고르세요.',
       '두 메트릭의 레이블이 다르면 그냥 빼기는 짝을 찾지 못해 빈 결과가 됩니다. 두 레이블이 어느 쪽에만 있는지, 결과가 원격 저장소마다 나오려면 어느 편 시계열이 여럿인지 생각해 보세요.',
       '(\n  max_over_time(prometheus_remote_storage_highest_timestamp_in_seconds[5m])\n- {0}(remote_name, url) {1}\n  max_over_time(prometheus_remote_storage_queue_highest_sent_timestamp_seconds[5m])\n) > 120',
       ['ignoring', 'on', 'group_left', 'group_right', 'without', 'by'], [0, 3],
       '`ignoring(remote_name, url)` 은 짝을 지을 때 그 두 레이블을 빼고 봅니다. 오른쪽(원격 저장소마다 하나씩)이 여러 시계열이고 왼쪽은 하나라 "많은 쪽이 오른쪽"인 `group_right` 를 써야 결과가 원격 저장소마다 나옵니다. '
       '`on(remote_name, url)` 은 그 레이블로만 짝을 짓는데 왼쪽에는 그 레이블이 없어 빈 결과입니다. `group_left` 는 왼쪽이 많은 쪽일 때 씁니다. `without`·`by` 는 집계 연산자의 꾸밈말이라 이항 연산의 짝 짓기에 쓰지 않습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# 밀린 초 = highest_timestamp(1798012311) - 저장소마다의 queue_highest_sent_timestamp
curl -s 127.0.0.1:9090/metrics | grep -E '^prometheus_remote_storage.*highest'
cat > /root/lag.txt <<'EOF'
longterm 668
analytics 734
EOF

# 필요한 샤드(shards_desired)가 상한(shards_max)보다 큰 곳이 상한 때문에 밀린 곳이다. longterm 은 상한 6, 필요한 수가 11.36 이다.
# 새 상한은 필요한 수를 올림한 값에 여유를 조금 더한다. 두 배를 넘기지는 않는다
curl -s 127.0.0.1:9090/metrics | grep -E '^prometheus_remote_storage_(shards|samples_retried)'

```edit /srv/prom/prometheus.yml
   - name: longterm
     url: http://longterm-store:9201/api/v1/write
     queue_config:
       capacity: 10000
-      max_shards: 6
+      max_shards: 14
```

curl -s -X POST 127.0.0.1:9090/-/reload
curl -s 127.0.0.1:9090/metrics | grep shards_max

# 밀린 초 = highest_timestamp_in_seconds - queue_highest_sent_timestamp_seconds. 샤드가 상한(shards_max)에 붙어 있고 shards_desired 가 더 크면 상한 때문이다.
# 다른 하나는 샤드가 상한 아래인데 samples_retried_total 이 빠르게 늘고 보낸 수는 거의 늘지 않는다. 받는 쪽 오류라 샤드를 늘리면 재시도만 더 몰린다''',
    2: EX + '''# 규칙마다 걸린 시간을 본다. path:http_request_duration_seconds:p99_5m 하나가 27초 넘게 걸려 api 그룹의 합이 주기 30초를 넘는다
curl -s 127.0.0.1:9090/api/v1/rules | python3 -m json.tool | grep -E '"(name|evaluationTime)"'

# 무거운 규칙과, 그 결과를 쓰는 ApiSlowPath 를 새 그룹(1분 주기)으로 옮긴다. 먼저 지금 자리에서 뺀다.
# 어느 규칙이 무거운지는 시작할 때마다 다르다. 다른 규칙이 무거우면 그 규칙과 그것을 쓰는 알림을 같은 방법으로 옮긴다
```edit /srv/prom/rules/api.yml
-      - record: path:http_request_duration_seconds:p99_5m
-        expr: histogram_quantile(0.99, sum by (path, le) (rate(http_request_duration_seconds_bucket[5m])))
-
       - record: tenant_path:http_requests:rate5m
```

```edit /srv/prom/rules/api.yml
-      - alert: ApiSlowPath
-        expr: path:http_request_duration_seconds:p99_5m > 2
-        for: 10m
-        labels:
-          severity: ticket
-
       - alert: TenantTrafficSpike
```

# 파일 끝에 새 그룹으로 넣는다. 녹화 규칙이 앞, 그것을 쓰는 알림이 뒤다
```edit /srv/prom/rules/api.yml
         expr: up{job="api"} == 0
         for: 2m
         labels:
           severity: page
+
+  - name: api-slow
+    interval: 1m
+    rules:
+      - record: path:http_request_duration_seconds:p99_5m
+        expr: histogram_quantile(0.99, sum by (path, le) (rate(http_request_duration_seconds_bucket[5m])))
+
+      - alert: ApiSlowPath
+        expr: path:http_request_duration_seconds:p99_5m > 2
+        for: 10m
+        labels:
+          severity: ticket
```

curl -s -X POST 127.0.0.1:9090/-/reload
curl -s 127.0.0.1:9090/metrics | grep ^prometheus_rule_group_last_duration

# 무거운 규칙 하나 때문에 그룹 전체가 주기를 넘어 알림 규칙까지 평가를 건너뛰었다. 그룹을 나누면 따로 돈다.
# 그 결과를 쓰는 알림은 같은 그룹 뒤에 두어야 방금 계산한 값을 본다(다른 그룹이면 한 주기 늦은 값을 볼 수 있다). 주기를 통째로 늘리면 급한 알림까지 늦어진다''',
    4: '''# 마지막 다시 읽기가 실패했다(0). 까닭은 로그에 있다
curl -s 127.0.0.1:9090/metrics | grep last_reload_successful
tail -n 1 /var/log/prometheus/prometheus.log

# 다시 읽기가 실패한 상태(0)면 참이 되는 규칙
cat > /srv/prom/rules/prometheus.yml <<'EOF'
groups:
  - name: prometheus-self
    rules:
      - alert: PrometheusConfigReloadFailed
        expr: prometheus_config_last_reload_successful == 0
        for: 10m
        labels:
          severity: ticket
EOF

# 로그에 나온 대로 timeout 이 interval(10초)보다 길다. job 이름 node 도 이미 있는 이름이라,
# timeout 만 고치면 다음에는 이름이 겹친다는 오류가 난다
```edit /srv/prom/prometheus.yml
   # 2026-12-21 추가: 결제 exporter (결제는 10초마다 보고 싶다)
-  - job_name: node
+  - job_name: payments
     scrape_interval: 10s
-    scrape_timeout: 15s
+    scrape_timeout: 8s
     static_configs:
```

curl -s -X POST 127.0.0.1:9090/-/reload
curl -s 127.0.0.1:9090/metrics | grep last_reload_successful
curl -s 127.0.0.1:9090/api/v1/targets | python3 -m json.tool | grep -E "job|instance|health"

# SIGHUP 은 실패해도 아무 말이 없고 Prometheus 는 옛 설정으로 계속 돈다. prometheus_config_last_reload_successful 이 0 인지, 로그의 'Error reloading config' 로 안다.
# 고치기 전에 promtool check config 로 미리 거르고, 반영은 /-/reload(실패하면 500)로 하면 바로 안다. 실패 알림은 for 를 두어 고치는 동안의 잠깐 실패에는 울리지 않게 한다''',
    5: '''cat /srv/am/received.txt        # 두 알림은 replica 값만 다르다
diff /srv/prom/prom-a.yml /srv/prom/prom-b.yml

# 알림에서만 replica 레이블을 떼어 낸다
```edit /srv/prom/prom-a.yml
 alerting:
+  alert_relabel_configs:
+    - action: labeldrop
+      regex: replica
   alertmanagers:
```

# b 도 같게 하고, 부하 분산기 대신 두 Alertmanager 에 직접 보낸다
```edit /srv/prom/prom-b.yml
 alerting:
+  alert_relabel_configs:
+    - action: labeldrop
+      regex: replica
   alertmanagers:
     - static_configs:
-        - targets: ['am-lb:9093']
+        - targets: ['am-1:9093', 'am-2:9093']
```

# replica 는 두 대를 가르는 external_label 이라 알림에 붙으면 두 알림의 레이블이 달라 Alertmanager 가 중복을 못 지운다. 알림에서만 labeldrop 으로 뗀다.
# 정규식은 레이블 이름 전체와 맞으니 replica 라고 써야 replica_set 같은 알림 레이블이 살아남는다. Alertmanager 는 부하 분산기 없이 모든 인스턴스에 직접 보내야 한쪽이 죽어도 클러스터가 알림 상태를 나눈다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    3: dict(file='/root/promrate', runs=['cat /srv/prom/panel.txt', '/root/promrate /srv/prom/series.txt $(cat /srv/prom/eval_time.txt)'], hint='창에 드는지는 `now - 120 < 시각 <= now` 로 가립니다. `rate` 는 늘어난 양을 첫 샘플과 마지막 샘플 사이의 시간으로 나눈 값이고, `increase` 는 거기에 120 을 곱한 값입니다. `panel.txt` 의 값과 견줘 보세요.', code=r'''
#!/usr/bin/env python3
# 사용: promrate 파일 평가시각  ->  rate irate increase (창 2분)
import sys

now = float(sys.argv[2])
t, v = [], []                      # 창 안 샘플의 시각과 값
for line in open(sys.argv[1]):
    if line.startswith('#') or not line.strip():
        continue
    sec, value = line.split()
    #[ 시각이 창 (now - 120, now] 안에 있을 때만 t 와 v 에 넣는다 (수로 바꿔서)
    #> 왼쪽 끝은 넣지 않고(>) 오른쪽 끝은 넣는다(<=)
    if now - 120 < float(sec) <= now:
        t.append(float(sec))
        v.append(float(value))
    #]
if len(t) < 2:
    sys.exit()                     # 샘플이 모자라면 아무것도 찍지 않는다

grown = 0                          # 창 안에서 늘어난 양
for i in range(1, len(v)):
    #[ 앞 값(v[i - 1])에서 얼마나 늘었는지 grown 에 더한다. 줄었으면 재시작이라 새 값 전체를 더한다
    #> 재시작하면 0 부터 다시 세므로 지금 값이 곧 재시작 뒤에 늘어난 양이다
    #| pass
    if v[i] < v[i - 1]:
        grown += v[i]
    else:
        grown += v[i] - v[i - 1]
    #]
last = v[-1] if v[-1] < v[-2] else v[-1] - v[-2]     # 마지막 두 샘플 사이에 늘어난 양

rate = irate = increase = 0
#[ 세 값을 구한다. 첫 샘플과 마지막 샘플의 시각은 t[0], t[-1] 이고 바로 앞 샘플은 t[-2] 다
#> rate 는 실제로 본 구간의 시간으로 나누고, increase 는 그 기울기를 120초로 늘린 값이라 소수가 나온다
rate = grown / (t[-1] - t[0])
irate = last / (t[-1] - t[-2])
increase = rate * 120
#]
print('%.4f %.4f %.4f' % (rate, irate, increase))
'''),
})

if __name__ == '__main__':
    preview(b)
