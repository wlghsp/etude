import sys, os, base64, json; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from set1216 import YAML_PY  # 실습 채점용 작은 YAML 읽개(PyYAML 이 이미지에 없다)
# 세트 1486: 관측 단원 145(Prometheus 운영) 손연습 — 세트 1462(운영 손연습 3) 뒤에 둔다(1462 가 대상 찾기·relabel·알림 경로·exporter 줄이기, 이 세트가 긁은 뒤 레이블·Pushgateway·버킷·staleness).
# 근거: 2026-12-18 관측 분야 보강 지시(단원 145 실습 45%, 진짜 명령 실습 위주). 단원 145 의 실습(88·90·103·1052·1216·1218·1462)과 1215·1217·1463 은
#   경로 레이블이 원시 ID 로 폭발하는 계측 고치기, Pushgateway 에 curl 로 올리고 지우기(PUT 과 POST 차이, 그룹이 사라지지 않음),
#   honor_labels 와 exported_ 레이블(Pushgateway·federation), federation 의 match[], 분위수 오차를 줄이는 버킷 설계, staleness 를 손으로 하지 않는다.
# 샌드박스 linux: Prometheus·Pushgateway 바이너리는 없다. 1번은 진짜 python 앱을 학습자가 고치고 채점이 다시 띄워 진짜 요청을 보내 /metrics 를 센다.
#   2번은 Pushgateway 흉내(API·출력 꼴을 따름: PUT 은 그룹 통째 교체, POST 는 같은 이름만 교체, DELETE, 마지막 줄바꿈 없으면 400, 타임스탬프 거부)에 curl 로 올린다.
#   3번은 Pushgateway 흉내·federation 흉내(/federate?match[], 선택자가 없으면 빈 200)·앱 exporter 를 띄우고, 학습자가 고친 prometheus.yml 로
#   Prometheus 의 대상 레이블 붙이기 규칙(honor_labels, exported_ 접두어, 빈 값 레이블 삭제)을 그대로 따르는 prom-sim 이 실제로 긁어 결과 시계열을 비교한다.
#   4번은 진짜 exporter 의 --buckets 를 바꿔 다시 띄우고 채점이 /metrics 에 histogram_quantile 과 같은 보간을 해 원시 데이터의 실제 분위수와 비교한다.
#   5번은 긁기 기록을 읽고 staleness 규칙(사라진 시계열·실패한 긁기·빠진 대상은 바로 stale, 타임스탬프를 붙인 시계열은 5분 되돌아보기만)으로 instant query 결과를 맞힌다.
# 비교한 세트: 90:6·8(user_id 카디널리티 개념·세기), 1217:1(TSDB 상태로 늘어난 레이블 찾기), 1216:1(metric_relabel 로 메트릭 버리기), 1462:6(exporter 인자로 레이블·버킷 줄이기, sample_limit),
#   1463:1(접근 로그의 원시 경로를 틀로 묶어 RED)·1463:5(앱 계측에서 헬스체크 빼기), 1215:1·1463:3·103:11(버킷 보간으로 분위수 계산), 1218:1(버킷으로 SLI),
#   74:12(federation 엔드포인트 퀴즈), 1462:2(대상 relabel 결과 맞히기), 1217:2(scrape timeout).
#   새 각도: 앱 계측이 path 레이블에 원시 경로를 넣는 것을 경로 틀로 바꾸기(스캐너 404 는 other), Pushgateway 그룹 교체·삭제,
#   honor_labels 가 필요한 대상과 아닌 대상 가르기 + federation match[], 원시 분포를 보고 분위수 근처에 버킷을 두기, staleness 마커와 5분 되돌아보기.
# 값은 실행마다 무작위이고 정답은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다). 채점은 dash 에서 python3 로 돈다.


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


# ---------- 공용: 텍스트 형식 읽기, Go 의 숫자 꼴
COMMON = r'''
import re
from decimal import Decimal
SAMPLE_RE = re.compile(r'^([a-zA-Z_:][a-zA-Z0-9_:]*)(?:\{(.*)\})?[ \t]+(\S+)(?:[ \t]+(-?[0-9]+))?[ \t]*$')
LABEL_RE = re.compile(r'\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*=\s*"((?:[^"\\]|\\.)*)"\s*(?:,|$)')
def unesc(v): return re.sub(r'\\(.)', lambda m: '\n' if m.group(1) == 'n' else m.group(1), v)
def esc(v): return v.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')
def parse_labels(s):
    out, pos = {}, 0
    s = s or ''
    while pos < len(s.rstrip()):
        m = LABEL_RE.match(s, pos)
        if not m or m.end() == pos: raise ValueError('레이블 모양이 아닙니다: {' + s + '}')
        out[m.group(1)] = unesc(m.group(2)); pos = m.end()
    return out
def parse_text(text):
    out = []
    for i, l in enumerate(text.split('\n'), 1):
        if not l.strip() or l.lstrip().startswith('#'): continue
        m = SAMPLE_RE.match(l)
        if not m: raise ValueError('line %d: 샘플 줄 모양이 아닙니다: %s' % (i, l))
        float(m.group(3))
        out.append((m.group(1), parse_labels(m.group(2)), m.group(3), m.group(4)))
    return out
def gf(x):
    # Go 의 strconv.FormatFloat(x, 'g', -1, 64): Prometheus·Pushgateway 가 값을 쓰는 꼴 (1797300000 -> 1.7973e+09)
    x = float(x)
    if x != x: return 'NaN'
    if x in (float('inf'), float('-inf')): return '+Inf' if x > 0 else '-Inf'
    if x == 0: return '0'
    sign, digits, e = Decimal(repr(x)).normalize().as_tuple()
    ds = ''.join(map(str, digits)); exp = len(ds) + e - 1; s = '-' if sign else ''
    if exp < -4 or exp >= 6:
        return s + ds[0] + ('.' + ds[1:] if len(ds) > 1 else '') + 'e' + ('-' if exp < 0 else '+') + '%02d' % abs(exp)
    if exp >= len(ds) - 1: return s + ds + '0' * (exp - len(ds) + 1)
    if exp >= 0: return s + ds[:exp + 1] + '.' + ds[exp + 1:]
    return s + '0.' + '0' * (-exp - 1) + ds
def fmt_series(name, lb):
    return name + ('{' + ','.join('%s="%s"' % (k, esc(v)) for k, v in sorted(lb.items())) + '}' if lb else '')
'''

# ---------- Pushgateway 흉내 (2·3번)
PGW = r'''import json, re, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote
exec(open('/srv/lab/promtext.py').read())
# Pushgateway 흉내 (127.0.0.1:9091). 진짜와 같은 API: PUT/POST/DELETE /metrics/job/<job>[/<레이블>/<값>...], GET /metrics
LOCK = threading.Lock()
G = {}   # 묶음 키(정렬한 (이름, 값) 튜플) -> {'key': {...}, 'fams': {이름: {'type','help','samples': [[레이블, 값]]}}, 'push': 시각}
for g in json.load(open(sys.argv[1])):
    G[tuple(sorted(g['key'].items()))] = g
KINDS = ('counter', 'gauge', 'untyped', 'summary', 'histogram')
def parse_body(body, key):
    if body and not body.endswith('\n'):
        raise ValueError('text format parsing error in line %d: unexpected end of input stream' % (body.count('\n') + 1))
    types, helps, fams = {}, {}, {}
    for i, l in enumerate(body.split('\n'), 1):
        if not l.strip(): continue
        if l.startswith('#'):
            m = re.match(r'#\s*(TYPE|HELP)\s+([a-zA-Z_:][a-zA-Z0-9_:]*)\s*(.*)$', l)
            if m and m.group(1) == 'TYPE':
                if m.group(3).strip() not in KINDS: raise ValueError('text format parsing error in line %d: unknown metric type "%s"' % (i, m.group(3).strip()))
                types[m.group(2)] = m.group(3).strip()
            elif m: helps[m.group(2)] = m.group(3)
            continue
        m = SAMPLE_RE.match(l)
        if not m: raise ValueError('text format parsing error in line %d: invalid metric name or value' % i)
        name, lbs, val, ts = m.groups()
        try: lb = parse_labels(lbs); float(val)
        except ValueError: raise ValueError('text format parsing error in line %d: invalid label or value' % i)
        if ts: raise ValueError('pushed metrics are invalid or inconsistent with existing metrics: pushed metrics must not have timestamps (line %d)' % i)
        for k, v in key.items(): lb[k] = v   # 본문 레이블이 그룹 키와 부딪히면 URL 의 그룹 키 값으로 덮는다
        fam = name
        for suf in ('_bucket', '_sum', '_count'):
            if name.endswith(suf) and types.get(name[:-len(suf)]) in ('histogram', 'summary'): fam = name[:-len(suf)]
        f = fams.setdefault(fam, {'type': types.get(fam, 'untyped'), 'help': helps.get(fam, 'Metric read from push.'), 'samples': []})
        f['samples'].append([name, lb, val])
    for f, d in fams.items():
        d['type'] = types.get(f, d['type']); d['help'] = helps.get(f, d['help'])
    return fams
def key_of(path):
    parts = path.split('/')[1:]
    if len(parts) < 3 or parts[0] != 'metrics' or parts[1] != 'job' or len(parts) % 2 != 1 or parts[2] == '': return None
    key = {'job': unquote(parts[2])}
    for k, v in zip(parts[3::2], parts[4::2]):
        if not re.fullmatch(r'[a-zA-Z_][a-zA-Z0-9_]*', k) or v == '': return None
        key[k] = unquote(v)
    return key
def render():
    fams = {}
    with LOCK:
        for g in G.values():
            base = dict(g['key'])
            for name, f in g['fams'].items():
                d = fams.setdefault(name, {'type': f['type'], 'help': f['help'], 'lines': []})
                for sname, lb, val in f['samples']:
                    l = dict(lb); l.update(base); l.setdefault('instance', '')
                    d['lines'].append(fmt_series(sname, l) + ' ' + gf(val))
            for name, v in (('push_time_seconds', g['push']), ('push_failure_time_seconds', 0)):
                d = fams.setdefault(name, {'type': 'gauge', 'help': 'Last Unix time when changing this group in the Pushgateway succeeded.' if name == 'push_time_seconds' else 'Last Unix time when changing this group in the Pushgateway failed.', 'lines': []})
                l = dict(base); l.setdefault('instance', ''); d['lines'].append(fmt_series(name, l) + ' ' + gf(v))
    fams['pushgateway_build_info'] = {'type': 'gauge', 'help': 'A metric with a constant 1 value labeled by version, revision, branch, and goversion from which pushgateway was built.',
                                      'lines': ['pushgateway_build_info{branch="HEAD",goversion="go1.20.5",revision="lab",version="1.6.0"} 1']}
    out = []
    for name in sorted(fams):
        d = fams[name]
        out += ['# HELP %s %s' % (name, d['help']), '# TYPE %s %s' % (name, d['type'])] + sorted(d['lines'])
    return ('\n'.join(out) + '\n').encode()
class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): pass
    def reply(self, code, body=b''):
        self.send_response(code); self.send_header('Content-Type', 'text/plain; charset=utf-8'); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
    def body(self):
        if self.headers.get('Transfer-Encoding', '').lower() == 'chunked':
            out = b''
            while True:
                n = int(self.rfile.readline().strip().split(b';')[0], 16)
                if n == 0: self.rfile.readline(); break
                out += self.rfile.read(n); self.rfile.readline()
            return out
        return self.rfile.read(int(self.headers.get('Content-Length') or 0))
    def do_GET(self):
        if self.path.split('?')[0] == '/metrics': return self.reply(200, render())
        self.reply(404, b'404 page not found\n')
    def change(self, how):
        key = key_of(self.path.split('?')[0])
        data = self.body().decode('utf-8', 'replace') if how != 'DELETE' else ''
        if key is None: return self.reply(404, b'404 page not found\n')
        k = tuple(sorted(key.items()))
        if how == 'DELETE':
            with LOCK: G.pop(k, None)
            return self.reply(202)
        try: fams = parse_body(data, key)
        except ValueError as e: return self.reply(400, (str(e) + '\n').encode())
        with LOCK:
            g = G.get(k)
            if how == 'PUT' or g is None: G[k] = g = {'key': key, 'fams': {}, 'push': 0}
            if how == 'PUT': g['fams'] = fams
            else: g['fams'].update(fams)
            g['push'] = time.time()
        self.reply(200)
    def do_PUT(self): self.change('PUT')
    def do_POST(self): self.change('POST')
    def do_DELETE(self): self.change('DELETE')
ThreadingHTTPServer(('127.0.0.1', 9091), H).serve_forever()
'''

# ---------- federation 흉내 + 앱 exporter (3번)
EDGE = r'''import json, re, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs
exec(open('/srv/lab/promtext.py').read())
# 9095: 지점(edge) Prometheus 의 /federate 흉내. 9300: 앱 exporter.
D = json.load(open(sys.argv[1]))
SERIES, EXTERNAL, APP = D['series'], D['external'], D['app']
def parse_sel(s):
    s = s.strip()
    m = re.fullmatch(r'([a-zA-Z_:][a-zA-Z0-9_:]*)?\s*(?:\{(.*)\})?', s, re.S)
    if not s or not m: raise ValueError('parse error: unexpected character in selector: ' + s)
    ms = [('__name__', '=', m.group(1))] if m.group(1) else []
    body = (m.group(2) or '').strip()
    pos = 0
    while pos < len(body):
        mm = re.compile(r'\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*(=~|!~|!=|=)\s*("(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\')\s*(?:,|$)').match(body, pos)
        if not mm or mm.end() == pos: raise ValueError('parse error: unexpected character inside braces: ' + body)
        ms.append((mm.group(1), mm.group(2), unesc(mm.group(3)[1:-1]))); pos = mm.end()
    for k, op, v in ms:
        if op in ('=~', '!~'):
            try: re.compile(v)
            except re.error as e: raise ValueError('parse error: invalid regular expression ' + v)
    def hit(op, v, x):
        if op == '=': return x == v
        if op == '!=': return x != v
        r = re.fullmatch(v, x) is not None
        return r if op == '=~' else not r
    if not ms or all(hit(op, v, '') for k, op, v in ms): raise ValueError('vector selector must contain at least one non-empty matcher')
    return lambda lb: all(hit(op, v, lb.get(k, '')) for k, op, v in ms)
class Fed(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def reply(self, code, body, ctype='text/plain; version=0.0.4; charset=utf-8'):
        self.send_response(code); self.send_header('Content-Type', ctype); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        u = urlsplit(self.path)
        if u.path != '/federate': return self.reply(404, b'404 page not found\n')
        try: sels = [parse_sel(s) for s in parse_qs(u.query, keep_blank_values=True).get('match[]', [])]
        except ValueError as e: return self.reply(400, (str(e) + '\n').encode())
        hits = {}
        for name, lb, val, ts in SERIES:
            l = dict(lb); l['__name__'] = name
            if any(f(l) for f in sels):
                o = dict(lb)
                for k, v in EXTERNAL.items(): o.setdefault(k, v)
                hits.setdefault(name, []).append('%s %s %d' % (fmt_series(name, o), gf(val), ts))
        out = []
        for name in sorted(hits): out += ['# TYPE %s untyped' % name] + sorted(hits[name])
        self.reply(200, ('\n'.join(out) + '\n' if out else '').encode())
class App(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path.split('?')[0] != '/metrics':
            self.send_response(404); self.end_headers(); return
        b = APP.encode(); self.send_response(200); self.send_header('Content-Type', 'text/plain; version=0.0.4'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
threading.Thread(target=lambda: ThreadingHTTPServer(('127.0.0.1', 9300), App).serve_forever(), daemon=True).start()
ThreadingHTTPServer(('127.0.0.1', 9095), Fed).serve_forever()
'''

# ---------- prom-sim: 설정대로 한 번 긁어 저장될 시계열을 보여 주는 도구 (3번, 채점도 같은 함수를 쓴다)
SIM = r'''
import urllib.request, urllib.error
from urllib.parse import urlencode
def sim_target_labels(cfg_job, sc, t):
    tl = {'job': str(cfg_job['job_name']), 'instance': str(t)}
    for k, v in ((sc.get('labels') or {}).items()): tl[str(k)] = str(v)
    return tl
def sim_merge(scraped, tl, honor):
    # Prometheus scrape 의 mutateSampleLabels 와 같은 규칙
    lb = dict(scraped)
    if honor:
        for k, v in tl.items():
            if k not in lb: lb[k] = v           # 긁은 쪽에 있으면(빈 값이어도) 긁은 값이 이긴다
    else:
        conflict = [(k, lb[k]) for k in tl if lb.get(k, '') != '']
        for k, v in tl.items(): lb[k] = v       # 대상 레이블이 이기고
        for k, v in sorted(conflict, key=lambda x: len(x[0])):
            n = k
            while True:
                n = 'exported_' + n             # 긁은 값은 exported_ 를 붙여 옮긴다(이미 있으면 한 번 더)
                if lb.get(n, '') == '': lb[n] = v; break
    return {k: v for k, v in lb.items() if v != ''}  # 빈 값 레이블은 없는 것
def sim_job(job):
    path = str(job.get('metrics_path') or '/metrics')
    params = job.get('params') or {}
    if not isinstance(params, dict): raise ValueError('params 는 이름: [값, ...] 묶음이어야 합니다')
    q = []
    for k, vs in params.items():
        if not isinstance(vs, list): raise ValueError('params 의 값은 목록이어야 합니다: ' + str(k))
        q += [(str(k), str(v)) for v in vs]
    honor = job.get('honor_labels') is True
    res = []
    for sc in job.get('static_configs') or []:
        for t in sc.get('targets') or []:
            tl = sim_target_labels(job, sc, t)
            url = 'http://%s%s' % (t, path) + ('?' + urlencode(q) if q else '')
            try:
                text = urllib.request.urlopen(url, timeout=5).read().decode()
                series = [(fmt_series(n, sim_merge(lb, tl, honor)), v) for n, lb, v, ts in parse_text(text)]
                res.append((tl, 1, '', sorted(series)))
            except urllib.error.HTTPError as e:
                res.append((tl, 0, 'server returned HTTP status %d %s' % (e.code, e.read().decode(errors='replace').strip()), []))
            except Exception as e:
                res.append((tl, 0, str(e), []))
    return res
def sim_all(cfg):
    out = {}
    for job in (cfg or {}).get('scrape_configs') or []:
        out[str(job.get('job_name'))] = sim_job(job)
    return out
'''
PROMSIM = r'''#!/usr/bin/env python3
# prom-sim: Prometheus 대신 /srv/prom/prometheus.yml 의 static 대상들을 한 번 긁어, 저장될 시계열(대상 레이블을 붙인 뒤)을 보여 준다.
# 사용: prom-sim [job 이름]
import sys
exec(open('/srv/lab/promtext.py').read())
exec(open('/srv/lab/yaml_mini.py').read())
exec(open('/srv/lab/promsim_lib.py').read())
try: cfg = load(open('/srv/prom/prometheus.yml').read())
except YErr as e: sys.exit('prometheus.yml 을 YAML 로 읽지 못했습니다: %s' % e)
KNOWN = {'job_name', 'honor_labels', 'params', 'metrics_path', 'static_configs'}
for job in (cfg or {}).get('scrape_configs') or []:
    for k in job:
        if k not in KNOWN: print('경고: job=%s 의 %s 는 이 도구가 반영하지 않습니다(무시함)' % (job.get('job_name'), k), file=sys.stderr)
    for sc in job.get('static_configs') or []:
        for k in sc:
            if k not in ('targets', 'labels'): print('경고: job=%s static_configs 의 %s 는 이 도구가 반영하지 않습니다(무시함)' % (job.get('job_name'), k), file=sys.stderr)
for name, rs in sim_all(cfg).items():
    if len(sys.argv) > 1 and name not in sys.argv[1:]: continue
    for tl, up, err, series in rs:
        print('## job=%s instance=%s  up=%d  긁은 샘플 %d 개%s' % (tl['job'], tl['instance'], up, len(series), ('  (' + err + ')') if err else ''))
        for s, v in series: print(s, v)
    print()
'''

CHK = r'''import json, math, os, random, re, subprocess, sys, time, urllib.request, urllib.error
exec(open('/var/tmp/.lab_text.py').read())
exec(open('/var/tmp/.lab_yaml.py').read())
exec(open('/var/tmp/.lab_sim.py').read())
def fail(msg): print(msg); sys.exit(1)
def ans(): return json.load(open('/var/tmp/.lab_answer.json'))
def lines(path):
    if not os.path.exists(path): fail(path + ' 이 없습니다')
    return [l.strip() for l in open(path) if l.strip() and not l.strip().startswith('#')]
def get(url, timeout=5):
    try: return urllib.request.urlopen(url, timeout=timeout).read().decode()
    except Exception: return None
def restart(script):
    r = subprocess.run(['sh', script], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=10)
    if r.returncode != 0: fail(script + ' 로 다시 띄우지 못했습니다: ' + r.stdout.decode()[-400:])
def scraped(url):
    t = get(url)
    if t is None: fail(url + ' 가 응답하지 않습니다')
    try: return parse_text(t)
    except ValueError as e: fail(str(e))

# ---------- 1 경로 틀
def t_card(mode):
    restart('/srv/lab/run-api.sh')
    exp = {}
    for i in range(80):
        k = random.random()
        if k < 0.3: p, t = '/orders/%d' % random.randint(1, 9999999), '/orders/:id'
        elif k < 0.55: p, t = '/users/%d/cart' % random.randint(1, 999999), '/users/:id/cart'
        elif k < 0.75: p, t = '/items/%s%04d' % (random.choice('ABCDEFGH'), random.randint(0, 9999)), '/items/:sku'
        elif k < 0.85: p, t = '/health', '/health'
        else: p, t = random.choice(['/wp-login.php', '/.env', '/orders/x%d' % random.randint(1, 999), '/admin/%d' % random.randint(1, 99999), '/users/%d' % random.randint(1, 99)]), 'other'
        code = '404' if t == 'other' else '200'
        try: urllib.request.urlopen('http://127.0.0.1:8080' + p, timeout=5).read()
        except urllib.error.HTTPError: pass
        except Exception as e: fail('앱에 요청을 보내지 못했습니다: ' + str(e))
        exp[(t, code)] = exp.get((t, code), 0) + 1
    S = scraped('http://127.0.0.1:8080/metrics')
    allowed = {'/orders/:id', '/users/:id/cart', '/items/:sku', '/health', 'other'}
    got, cnt = {}, {}
    for n, lb, v, ts in S:
        if n == 'api_requests_total':
            if set(lb) != {'method', 'path', 'code'}: fail('api_requests_total 의 레이블은 method·path·code 그대로여야 합니다: ' + fmt_series(n, lb))
            if lb['path'] not in allowed: fail('path 값이 경로 틀이 아닙니다: ' + fmt_series(n, lb))
            got[(lb['path'], lb['code'])] = got.get((lb['path'], lb['code']), 0) + float(v)
        if n.startswith('api_request_duration_seconds'):
            if lb.get('path') not in allowed: fail('지연 히스토그램의 path 값이 경로 틀이 아닙니다: ' + fmt_series(n, lb))
            if n.endswith('_count'): cnt[lb['path']] = cnt.get(lb['path'], 0) + float(v)
    if mode == 'counts':
        if got != {k: float(v) for k, v in exp.items()}: fail('경로 틀·응답 코드별 요청 수가 보낸 요청과 다릅니다(채점이 보낸 요청: %s)' % ', '.join('%s %s=%d' % (k[0], k[1], v) for k, v in sorted(exp.items())))
        want = {}
        for (t, c), v in exp.items(): want[t] = want.get(t, 0) + v
        if cnt != {k: float(v) for k, v in want.items()}: fail('지연 히스토그램의 경로 틀별 _count 가 보낸 요청과 다릅니다')

# ---------- 2 Pushgateway
def groups():
    S = scraped('http://127.0.0.1:9091/metrics')
    g = {}
    for n, lb, v, ts in S:
        if 'job' not in lb or n in ('push_time_seconds', 'push_failure_time_seconds'): continue
        g.setdefault((lb['job'], lb.get('instance', '')), {})[n] = float(v)
    return g
def t_pgw(mode):
    a = ans()['pgw']; g = groups()
    if mode == 'db2':
        m = g.get(('nightly_backup', 'db2'))
        if m is None: fail('nightly_backup / db2 묶음이 없습니다')
        if set(m) != {'backup_last_success_timestamp_seconds', 'backup_size_bytes'}: fail('db2 묶음의 메트릭이 두 개가 아닙니다: ' + ', '.join(sorted(m)))
        if m['backup_last_success_timestamp_seconds'] != a['mtime']: fail('마지막 성공 시각이 새 백업 파일의 수정 시각과 다릅니다')
        if m['backup_size_bytes'] != a['size']: fail('백업 크기가 새 백업 파일의 크기와 다릅니다')
    elif mode == 'old':
        if ('nightly_backup', 'db-old') in g: fail('내린 서버 db-old 의 묶음이 아직 있습니다')
    else:
        for k in a['keep']:
            if g.get(tuple(k[0])) != k[1]: fail('다른 묶음이 바뀌었거나 없어졌습니다: %s %s' % tuple(k[0]))

# ---------- 3 honor_labels·federation
def t_honor(mode):
    try: cfg = load(open('/srv/prom/prometheus.yml').read())
    except (OSError, YErr) as e: fail('prometheus.yml 을 읽지 못했습니다: ' + str(e))
    try: got = sim_all(cfg)
    except Exception as e: fail('설정대로 긁지 못했습니다: ' + str(e))
    want = ans()['sim']
    job = mode
    if job not in got: fail('job ' + job + ' 이 없습니다')
    rs = got[job]
    if len(rs) != 1 or rs[0][1] != 1: fail('job %s 의 대상이 하나이고 up=1 이어야 합니다' % job)
    if [list(x) for x in rs[0][3]] != want[job]:
        fail('job %s 에서 저장될 시계열이 바라는 결과와 다릅니다. prom-sim %s 로 확인하세요' % (job, job))

# ---------- 4 버킷
def hq(q, bk):
    # Prometheus 의 histogram_quantile 과 같은 보간
    bk = sorted(bk)
    if not bk or bk[-1][0] != float('inf') or len(bk) < 2: return float('nan')
    n = bk[-1][1]; rank = q * n
    b = next(i for i, x in enumerate(bk) if x[1] >= rank)
    if b == len(bk) - 1: return bk[-2][0]
    start, end, c = 0.0, bk[b][0], bk[b][1]
    if b > 0: start = bk[b - 1][0]; c -= bk[b - 1][1]; rank -= bk[b - 1][1]
    return start + (end - start) * (rank / c)
def t_hist(mode):
    a = ans()['hist']
    if mode == 'run': restart('/srv/lab/run-exporter.sh')
    S = scraped('http://127.0.0.1:9400/metrics')
    bk = [(float(lb['le']), float(v)) for n, lb, v, ts in S if n == 'checkout_request_duration_seconds_bucket']
    cnt = [float(v) for n, lb, v, ts in S if n == 'checkout_request_duration_seconds_count']
    if not bk or cnt != [a['n']]: fail('checkout_request_duration_seconds 히스토그램이 원래 데이터를 담고 있지 않습니다')
    fin = [b for b, c in bk if b != float('inf')]
    if mode == 'run':
        if len(fin) > 8: fail('유한 버킷이 %d 개로 8 개를 넘습니다' % len(fin))
        if 0.3 not in fin: fail('SLO 경계 버킷 le="0.3" 이 없습니다')
    else:
        for q, key in ((0.5, 'p50'), (0.99, 'p99')):
            est, true = hq(q, bk), a[key]
            if not (abs(est - true) <= 0.05 * true): fail('histogram_quantile(%s) 추정 %.4f 가 실제 %s %.4f 와 5%% 넘게 다릅니다' % (q, est, key, true))

# ---------- 5 staleness
def t_rows(path):
    v = [tuple(l.split()) for l in lines(path)]
    if len(v) != len(set(v)): fail('같은 줄이 두 번 있습니다')
    if set(v) != set(tuple(x) for x in ans()['rows']): fail('나오는 시계열 목록이나 값이 다릅니다')

if __name__ == '__main__':
    t = sys.argv[1]; m = sys.argv[2] if len(sys.argv) > 2 else ''
    {'card': t_card, 'pgw': t_pgw, 'honor': t_honor, 'hist': t_hist, 'rows': t_rows}[t](m)
'''

PREP = ("cd /; umask 022; pkill -f '^python3 /srv/lab/' 2>/dev/null; rm -rf /srv/lab /srv/prom /srv/backup /etc/default/checkout-exporter /usr/local/bin/prom-sim /tmp/*.txt /var/tmp/.lab_*; "
        "mkdir -p /srv/lab; "
        + put('/var/tmp/.lab_yaml.py', YAML_PY) + ' && ' + put('/var/tmp/.lab_text.py', COMMON) + ' && ' + put('/var/tmp/.lab_sim.py', SIM)
        + ' && ' + put('/var/tmp/.lab_chk.py', CHK) + ' && cp /var/tmp/.lab_text.py /srv/lab/promtext.py')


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


def runner(name, script, port, extra='', args=''):
    return r'''#!/bin/sh
# NAME 을 다시 띄운다EXTRA
if [ -f /run/NAME.pid ]; then
  pid=$(cat /run/NAME.pid)
  if grep -q SCRIPT /proc/$pid/cmdline 2>/dev/null; then kill $pid; fi
  for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do kill -0 $pid 2>/dev/null || break; sleep 0.1; done
fi
setsid python3 SCRIPT ARGSV </dev/null >/var/log/NAME.log 2>&1 &
echo $! > /run/NAME.pid
for i in $(seq 1 50); do
  curl -s -o /dev/null 127.0.0.1:PORT/metrics && { echo "NAME 시작 (pid $(cat /run/NAME.pid))"; exit 0; }
  kill -0 $(cat /run/NAME.pid) 2>/dev/null || break
  sleep 0.1
done
echo "NAME 이 뜨지 않았습니다:"; cat /var/log/NAME.log; exit 1
'''.replace('NAME', name).replace('SCRIPT', script).replace('PORT', str(port)).replace('EXTRA', extra).replace('ARGSV', args)


# ---------- 1 경로 틀로 카디널리티 줄이기
API = r'''import re, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
# 주문 API. 요청마다 api_requests_total{method,path,code} 와 지연 히스토그램 api_request_duration_seconds{path} 를 센다.

# 앱이 받는 경로의 틀. 위에서부터 보고 처음 맞는 틀을 쓴다.
ROUTES = [
    (r'/orders/[0-9]+', '/orders/:id'),
    (r'/users/[0-9]+/cart', '/users/:id/cart'),
    (r'/items/[A-Z][0-9]{4}', '/items/:sku'),
    (r'/health', '/health'),
]
BUCKETS = [0.005, 0.01, 0.05, 0.1, 0.5]
LOCK = threading.Lock()
REQS = {}   # (method, path 레이블, code) -> 횟수
HIST = {}   # path 레이블 -> [버킷별 수, 합, 수]


def route_of(path):
    """요청 경로에 맞는 경로 틀. 맞는 틀이 없으면 'other'(404)."""
    for rx, tpl in ROUTES:
        if re.fullmatch(rx, path):
            return tpl
    return 'other'


def path_label(path, tpl):
    """메트릭의 path 레이블에 넣을 값."""
    return path


def observe(method, label, code, dur):
    with LOCK:
        k = (method, label, code)
        REQS[k] = REQS.get(k, 0) + 1
        h = HIST.setdefault(label, [[0] * len(BUCKETS), 0.0, 0])
        for i, b in enumerate(BUCKETS):
            if dur <= b:
                h[0][i] += 1
        h[1] += dur
        h[2] += 1


def metrics():
    out = ['# HELP api_requests_total Requests handled.', '# TYPE api_requests_total counter']
    with LOCK:
        for (m, p, c), n in sorted(REQS.items()):
            out.append('api_requests_total{method="%s",path="%s",code="%s"} %d' % (m, p, c, n))
        out += ['# HELP api_request_duration_seconds Time spent answering requests.', '# TYPE api_request_duration_seconds histogram']
        for p, (bs, s, n) in sorted(HIST.items()):
            for b, v in zip(BUCKETS, bs):
                out.append('api_request_duration_seconds_bucket{path="%s",le="%g"} %d' % (p, b, v))
            out.append('api_request_duration_seconds_bucket{path="%s",le="+Inf"} %d' % (p, n))
            out.append('api_request_duration_seconds_sum{path="%s"} %.6f' % (p, s))
            out.append('api_request_duration_seconds_count{path="%s"} %d' % (p, n))
    return '\n'.join(out) + '\n'


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        path = self.path.split('?')[0]
        if path == '/metrics':
            body = metrics().encode()
            self.send_response(200); self.send_header('Content-Type', 'text/plain; version=0.0.4'); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
            return
        t0 = time.time()
        tpl = route_of(path)
        code = 404 if tpl == 'other' else 200
        body = b'not found\n' if code == 404 else b'{"ok": true}\n'
        self.send_response(code); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
        observe('GET', path_label(path, tpl), str(code), time.time() - t0)


ThreadingHTTPServer(('127.0.0.1', 8080), H).serve_forever()
'''
S1 = setup(r'''import base64, json, os, random, subprocess, urllib.request, urllib.error
open('/srv/lab/api.py', 'w').write(base64.b64decode('APIB64').decode())
open('/srv/lab/run-api.sh', 'w').write(base64.b64decode('RUNB64').decode())
subprocess.run(['sh', '/srv/lab/run-api.sh'], check=True, stdout=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
for i in range(random.randint(260, 340)):
    k = random.random()
    if k < 0.35: p = '/orders/%d' % random.randint(100000, 999999)
    elif k < 0.6: p = '/users/%d/cart' % random.randint(1, 99999)
    elif k < 0.8: p = '/items/%s%04d' % (random.choice('ABCDEFGH'), random.randint(0, 9999))
    elif k < 0.9: p = '/health'
    else: p = random.choice(['/wp-login.php', '/.env', '/.git/config', '/phpmyadmin/', '/admin/%d' % random.randint(1, 999), '/api/v1/%d' % random.randint(1, 9999)])
    try: urllib.request.urlopen('http://127.0.0.1:8080' + p, timeout=5).read()
    except urllib.error.HTTPError: pass
json.dump({}, open('/var/tmp/.lab_answer.json', 'w'))
'''.replace('APIB64', base64.b64encode(API.encode()).decode()).replace('RUNB64', base64.b64encode(runner('api', '/srv/lab/api.py', 8080).encode()).decode()))
CARD_SOL = r'''curl -s 127.0.0.1:8080/metrics | grep '^api_requests_total' | grep -o 'path="[^"]*"' | sort -u | wc -l   # 지금 path 값 가짓수
cp /srv/lab/api.py /srv/lab/api.py.bak
python3 - <<'EOF'
t = open('/srv/lab/api.py').read()
old = '    """메트릭의 path 레이블에 넣을 값."""\n    return path\n'
assert old in t
t = t.replace(old, '    """메트릭의 path 레이블에 넣을 값."""\n    return tpl\n', 1)
open('/srv/lab/api.py', 'w').write(t)
EOF
sh /srv/lab/run-api.sh
curl -s 127.0.0.1:8080/orders/123 >/dev/null; curl -s 127.0.0.1:8080/orders/456 >/dev/null; curl -s 127.0.0.1:8080/nope >/dev/null
curl -s 127.0.0.1:8080/metrics | grep '^api_requests_total'
'''

# ---------- 2 Pushgateway 에 올리고 지우기
S2 = setup(START + r'''import base64, json, os, random, time
open('/srv/lab/pgw.py', 'w').write(base64.b64decode('PGWB64').decode())
os.makedirs('/srv/backup')
now = int(time.time())
def tar(name, size, mtime):
    with open('/srv/backup/' + name, 'wb') as f: f.write(os.urandom(size))
    os.utime('/srv/backup/' + name, (mtime, mtime))
day = time.strftime('%Y%m%d', time.gmtime(now))
prev = time.strftime('%Y%m%d', time.gmtime(now - 2 * 86400))
m_new = now - random.randint(600, 1500); m_old = now - 2 * 86400 - random.randint(0, 3000)
s_new = random.randint(200000, 900000); s_old = random.randint(200000, 900000)
tar('db2-%s.tar.gz' % prev, s_old, m_old)
tar('db2-%s.tar.gz' % day, s_new, m_new)
tar('db1-%s.tar.gz' % day, random.randint(200000, 900000), now - random.randint(2000, 4000))
def grp(key, metrics, push):
    fams = {}
    for n, v in metrics: fams[n] = {'type': 'gauge', 'help': 'Metric read from push.', 'samples': [[n, {}, str(v)]]}
    return {'key': key, 'fams': fams, 'push': push}
db1 = [('backup_last_success_timestamp_seconds', now - random.randint(2000, 4000)), ('backup_size_bytes', random.randint(10 ** 8, 9 * 10 ** 8))]
db2 = [('backup_last_success_timestamp_seconds', m_old), ('backup_size_bytes', s_old), ('backup_failed_files', random.randint(2, 9))]
old = [('backup_last_success_timestamp_seconds', now - 40 * 86400 - random.randint(0, 9999)), ('backup_size_bytes', random.randint(10 ** 8, 9 * 10 ** 8))]
rot = [('logrotate_last_run_timestamp_seconds', now - random.randint(3000, 9000)), ('logrotate_rotated_files', random.randint(10, 60))]
G = [grp({'job': 'nightly_backup', 'instance': 'db1'}, db1, now - 3000), grp({'job': 'nightly_backup', 'instance': 'db2'}, db2, now - 86400),
     grp({'job': 'nightly_backup', 'instance': 'db-old'}, old, now - 40 * 86400), grp({'job': 'log_rotate'}, rot, now - 3000)]
json.dump(G, open('/srv/lab/pgw-state.json', 'w'))
keep = [[['nightly_backup', 'db1'], {n: float(v) for n, v in db1}], [['log_rotate', ''], {n: float(v) for n, v in rot}]]
json.dump({'pgw': {'mtime': float(m_new), 'size': float(s_new), 'keep': keep}}, open('/var/tmp/.lab_answer.json', 'w'))
start(['python3', '/srv/lab/pgw.py', '/srv/lab/pgw-state.json'], [9091])
'''.replace('PGWB64', base64.b64encode(PGW.encode()).decode()))
PGW_SOL = r'''curl -s 127.0.0.1:9091/metrics | grep -v '^#' | grep nightly_backup     # 지금 올라가 있는 묶음
F=$(ls -t /srv/backup/db2-*.tar.gz | head -1)                                  # 가장 새 db2 백업
TS=$(stat -c %Y "$F"); SZ=$(stat -c %s "$F")
cat <<EOF | curl -sS --fail-with-body -X PUT --data-binary @- http://127.0.0.1:9091/metrics/job/nightly_backup/instance/db2
# TYPE backup_last_success_timestamp_seconds gauge
backup_last_success_timestamp_seconds $TS
# TYPE backup_size_bytes gauge
backup_size_bytes $SZ
EOF
curl -sS --fail-with-body -X DELETE http://127.0.0.1:9091/metrics/job/nightly_backup/instance/db-old
curl -s 127.0.0.1:9091/metrics | grep -v '^#' | grep -E 'nightly_backup|log_rotate'
'''

# ---------- 3 honor_labels 와 federation
PROM3 = '''global:
  scrape_interval: 30s
scrape_configs:
  - job_name: app
    static_configs:
      - targets: ['127.0.0.1:9300']
  - job_name: pushgateway
    static_configs:
      - targets: ['127.0.0.1:9091']
  - job_name: federate-edge
    metrics_path: /federate
    static_configs:
      - targets: ['127.0.0.1:9095']
'''
PROM3_OK = '''global:
  scrape_interval: 30s
scrape_configs:
  - job_name: app
    static_configs:
      - targets: ['127.0.0.1:9300']
  - job_name: pushgateway
    honor_labels: true
    static_configs:
      - targets: ['127.0.0.1:9091']
  - job_name: federate-edge
    metrics_path: /federate
    honor_labels: true
    params:
      'match[]': ['{__name__=~"job:.*"}']
    static_configs:
      - targets: ['127.0.0.1:9095']
'''
S3 = setup(START + r'''import base64, json, os, random, time
os.makedirs('/srv/prom')
open('/srv/lab/pgw.py', 'w').write(base64.b64decode('PGWB64').decode())
open('/srv/lab/edge.py', 'w').write(base64.b64decode('EDGEB64').decode())
open('/srv/lab/yaml_mini.py', 'w').write(open('/var/tmp/.lab_yaml.py').read())
open('/srv/lab/promsim_lib.py', 'w').write(open('/var/tmp/.lab_sim.py').read())
open('/usr/local/bin/prom-sim', 'w').write(base64.b64decode('SIMB64').decode()); os.chmod('/usr/local/bin/prom-sim', 0o755)
open('/srv/prom/prometheus.yml', 'w').write(base64.b64decode('P3B64').decode())
now = int(time.time())
def grp(key, metrics, push):
    return {'key': key, 'fams': {n: {'type': 'gauge', 'help': 'Metric read from push.', 'samples': [[n, {}, str(v)]]} for n, v in metrics}, 'push': push}
dbs = random.sample(['db1', 'db2', 'db3', 'db4'], 2)
G = [grp({'job': 'nightly_backup', 'instance': d}, [('backup_last_success_timestamp_seconds', now - random.randint(2000, 9000))], now - random.randint(2000, 9000)) for d in dbs]
G.append(grp({'job': 'log_rotate'}, [('logrotate_rotated_files', random.randint(10, 60))], now - random.randint(2000, 9000)))
json.dump(G, open('/srv/lab/pgw-state.json', 'w'))
ts = now * 1000 - random.randint(1000, 20000)
jobs = random.sample(['shop', 'pay', 'search', 'cart'], 2)
S = []
for j in jobs:
    S.append(['job:http_requests:rate5m', {'job': j}, str(round(random.uniform(5, 90), 2)), ts])
    S.append(['job:http_errors:ratio_rate5m', {'job': j}, str(round(random.uniform(0.001, 0.03), 4)), ts])
    for k in range(3):
        inst = '10.0.%d.%d:8080' % (random.randint(1, 9), random.randint(2, 250))
        S.append(['up', {'job': j, 'instance': inst}, '1', ts])
        S.append(['instance:http_requests:rate5m', {'job': j, 'instance': inst}, str(round(random.uniform(1, 30), 2)), ts])
        for c in ('200', '500'):
            S.append(['http_requests_total', {'job': j, 'instance': inst, 'code': c}, str(random.randint(1000, 99999)), ts])
dc = random.choice(['edge-seoul', 'edge-busan', 'edge-daejeon'])
APP = ('# HELP app_info Build information.\n# TYPE app_info gauge\napp_info{instance="localhost",version="2.%d.%d"} 1\n'
       '# HELP app_queue_depth Jobs waiting in each queue.\n# TYPE app_queue_depth gauge\n'
       'app_queue_depth{instance="localhost",queue="mail"} %d\napp_queue_depth{instance="localhost",queue="sms"} %d\n') % (random.randint(1, 9), random.randint(0, 9), random.randint(0, 40), random.randint(0, 40))
json.dump({'series': S, 'external': {'dc': dc}, 'app': APP}, open('/srv/lab/edge.json', 'w'))
start(['python3', '/srv/lab/pgw.py', '/srv/lab/pgw-state.json'], [9091])
start(['python3', '/srv/lab/edge.py', '/srv/lab/edge.json'], [9095, 9300])
exec(open('/var/tmp/.lab_text.py').read()); exec(open('/var/tmp/.lab_yaml.py').read()); exec(open('/var/tmp/.lab_sim.py').read())
want = {k: [[s, v] for s, v in rs[0][3]] for k, rs in sim_all(load(base64.b64decode('OKB64').decode())).items()}
assert all(want.values())
json.dump({'sim': want}, open('/var/tmp/.lab_answer.json', 'w'))
'''.replace('PGWB64', base64.b64encode(PGW.encode()).decode()).replace('EDGEB64', base64.b64encode(EDGE.encode()).decode())
   .replace('SIMB64', base64.b64encode(PROMSIM.encode()).decode()).replace('P3B64', base64.b64encode(PROM3.encode()).decode())
   .replace('OKB64', base64.b64encode(PROM3_OK.encode()).decode()))
HONOR_SOL = r'''prom-sim                                   # 고치기 전: exported_job·exported_instance 가 생기고 federate-edge 는 샘플 0 개
cp /srv/prom/prometheus.yml /srv/prom/prometheus.yml.bak
cat > /srv/prom/prometheus.yml <<'EOF'
global:
  scrape_interval: 30s
scrape_configs:
  - job_name: app
    static_configs:
      - targets: ['127.0.0.1:9300']
  - job_name: pushgateway
    honor_labels: true
    static_configs:
      - targets: ['127.0.0.1:9091']
  - job_name: federate-edge
    metrics_path: /federate
    honor_labels: true
    params:
      'match[]': ['{__name__=~"job:.*"}']
    static_configs:
      - targets: ['127.0.0.1:9095']
EOF
prom-sim
'''

# ---------- 4 버킷 설계
HEXP = r'''import argparse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
p = argparse.ArgumentParser(description='checkout exporter: 결제 요청 지연(/srv/lab/data/latency.txt, 초)을 히스토그램으로 내보낸다')
p.add_argument('--listen', default='127.0.0.1:9400')
p.add_argument('--buckets', default='0.1,0.25,0.5,1,2.5,5', help='버킷 경계(초, 쉼표). +Inf 는 자동으로 붙는다')
a = p.parse_args()
try: BK = [float(x) for x in a.buckets.split(',') if x.strip()]
except ValueError: p.error('버킷 경계는 숫자여야 합니다: ' + a.buckets)
if not BK or BK != sorted(set(BK)) or BK[0] <= 0: p.error('버킷 경계는 0 보다 큰 수를 작은 것부터 겹치지 않게 적습니다: ' + a.buckets)
DATA = [float(l) for l in open('/srv/lab/data/latency.txt') if l.strip()]
def fmt(v): return '%g' % v
def render():
    out = ['# HELP checkout_request_duration_seconds Checkout request latency.', '# TYPE checkout_request_duration_seconds histogram']
    for b in BK: out.append('checkout_request_duration_seconds_bucket{le="%s"} %d' % (fmt(b), sum(1 for x in DATA if x <= b)))
    out.append('checkout_request_duration_seconds_bucket{le="+Inf"} %d' % len(DATA))
    out.append('checkout_request_duration_seconds_sum %.4f' % sum(DATA))
    out.append('checkout_request_duration_seconds_count %d' % len(DATA))
    return ('\n'.join(out) + '\n').encode()
class H(BaseHTTPRequestHandler):
    def log_message(self, *x): pass
    def do_GET(self):
        if self.path != '/metrics':
            self.send_response(404); self.end_headers(); return
        b = render(); self.send_response(200); self.send_header('Content-Type', 'text/plain; version=0.0.4'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
host, port = a.listen.rsplit(':', 1)
ThreadingHTTPServer((host, int(port)), H).serve_forever()
'''
S4 = setup(r'''import base64, json, math, os, random, subprocess
os.makedirs('/srv/lab/data')
open('/srv/lab/checkout_exporter.py', 'w').write(base64.b64decode('EXPB64').decode())
open('/srv/lab/run-exporter.sh', 'w').write(base64.b64decode('RUNB64').decode())
open('/etc/default/checkout-exporter', 'w').write('# checkout exporter 실행 인자. 바꾼 뒤 sh /srv/lab/run-exporter.sh 로 다시 띄운다\nARGS="--buckets=0.1,0.25,0.5,1,2.5,5"\n')
exec(open('/var/tmp/.lab_chk.py').read().split("if __name__ == '__main__':")[0].split('# ---------- 4 버킷')[1].split('def t_hist')[0])
N = 4000
while True:
    m1, m2 = random.uniform(0.045, 0.08), random.uniform(0.6, 1.2)
    D = [round(random.lognormvariate(math.log(m1), 0.35), 4) for i in range(N - 140)] + [round(random.lognormvariate(math.log(m2), 0.2), 4) for i in range(140)]
    D = [max(x, 0.0005) for x in D]
    s = sorted(D); p50, p99 = s[N // 2 - 1], s[N * 99 // 100 - 1]
    old = [0.1, 0.25, 0.5, 1, 2.5, 5]
    bk = [(b, sum(1 for x in D if x <= b)) for b in old] + [(float('inf'), N)]
    e50, e99 = abs(hq(0.5, bk) - p50) / p50, abs(hq(0.99, bk) - p99) / p99
    if 0.35 < p99 and max(e50, e99) > 0.15 and p50 < 0.25: break
random.shuffle(D)
open('/srv/lab/data/latency.txt', 'w').write(''.join('%.4f\n' % x for x in D))
subprocess.run(['sh', '/srv/lab/run-exporter.sh'], check=True, stdout=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
json.dump({'hist': {'n': float(N), 'p50': p50, 'p99': p99}}, open('/var/tmp/.lab_answer.json', 'w'))
'''.replace('EXPB64', base64.b64encode(HEXP.encode()).decode())
   .replace('RUNB64', base64.b64encode(runner('checkout-exporter', '/srv/lab/checkout_exporter.py', 9400, '\n# 실행 인자는 /etc/default/checkout-exporter 의 ARGS\n. /etc/default/checkout-exporter', '$ARGS').encode()).decode()))
HIST_SOL = r'''curl -s 127.0.0.1:9400/metrics | grep _bucket                       # 지금 버킷
python3 - <<'EOF'
import math
v = sorted(float(l) for l in open('/srv/lab/data/latency.txt') if l.strip())
n = len(v)
p50, p99 = v[math.ceil(0.5 * n) - 1], v[math.ceil(0.99 * n) - 1]        # 원시 데이터의 실제 분위수
print('실제 p50 %.4f  p99 %.4f' % (p50, p99))
b = sorted({round(p50 * 0.97, 4), round(p50 * 1.03, 4), 0.1, 0.3, round(p99 * 0.97, 3), round(p99 * 1.03, 3), 2.5})
args = ','.join('%g' % x for x in b)
open('/etc/default/checkout-exporter', 'w').write('ARGS="--buckets=%s"\n' % args)
print('새 버킷', args)
EOF
sh /srv/lab/run-exporter.sh
curl -s 127.0.0.1:9400/metrics | grep _bucket
'''

# ---------- 5 staleness
S5 = setup(r'''import json, os, random
os.makedirs('/srv/prom')
def hm(s): return '%02d:%02d:%02d' % (s // 3600, s % 3600 // 60, s % 60)
T0 = 10 * 3600; TQ = T0 + 600
ticks = list(range(T0, TQ, 30))
insts = ['worker-%d:9100' % i for i in random.sample(range(1, 10), 6)]
roles = ['steady', 'vanish', 'down', 'removed', 'stamped', 'recovered']
random.shuffle(roles)
log, rows = [], []
def late(lo, hi): return random.choice([t for t in ticks if T0 + lo <= t <= T0 + hi])
for inst, role in zip(insts, roles):
    qs = random.sample(['mail', 'sms', 'push', 'report', 'image', 'billing'], 3 if role == 'vanish' else 2)
    if role == 'stamped': qs = ['batch', 'nightly']
    last = {}
    tv = late(330, 540); tf = late(330, 540); tr = late(360, 510); t_rec = (late(120, 180), late(240, 300))
    tb = late(330, 420); tn = T0 + random.choice([150, 180, 210, 240, 270])
    vb_old, vb_new, vn = random.randint(1, 50), random.randint(1, 50), random.randint(1, 50)
    for t in ticks:
        if role == 'removed' and t >= tr:
            if t == tr: log.append((t, inst, 'removed', '(서비스 찾기 결과에서 빠짐, 더는 긁지 않음)'))
            continue
        if (role == 'down' and t >= tf) or (role == 'recovered' and t_rec[0] <= t < t_rec[1]):
            log.append((t, inst, 'fail', '(context deadline exceeded)')); continue
        if role == 'stamped':
            b = '%d@%s' % (vb_new, hm(tb)) if t >= tb else '%d@%s' % (vb_old, hm(T0 - 300))
            log.append((t, inst, 'ok', 'batch=%s nightly=%d@%s' % (b, vn, hm(tn) if t >= tn else hm(T0 - 1800)))); continue
        cur = [q for q in qs if not (role == 'vanish' and q == qs[2] and t >= tv)]
        vals = {q: random.randint(0, 60) for q in cur}
        last = vals
        log.append((t, inst, 'ok', ' '.join('%s=%d' % (q, vals[q]) for q in cur)))
    if role in ('steady', 'recovered'): rows += [[inst, q, str(v)] for q, v in last.items()]
    elif role == 'vanish': rows += [[inst, q, str(last[q])] for q in qs[:2]]
    elif role == 'stamped': rows.append([inst, 'batch', str(vb_new)])
log.sort()
with open('/srv/prom/scrapes.log', 'w') as f:
    f.write('# job "workers" 긁기 기록 (UTC). 30초마다 대상마다 한 줄. 메트릭은 모두 jobs_queued{queue="..."} (gauge)\n')
    f.write('# 시각     대상            결과     노출된 샘플: queue=값  (값 뒤의 @시각 은 exporter 가 샘플에 직접 붙인 타임스탬프)\n')
    for t, inst, r, s in log: f.write('%s  %-14s  %-7s  %s\n' % (hm(t), inst, r, s))
json.dump({'rows': rows}, open('/var/tmp/.lab_answer.json', 'w'))
''')
STALE_SOL = r'''python3 - <<'EOF'
import re
def sec(s): h, m, x = map(int, s.split(':')); return h * 3600 + m * 60 + x
T = sec('10:10:00'); LOOKBACK = 300
last = {}     # (대상, queue) -> (샘플 시각, 값, 'v' 값 / 'stale' 표시, 타임스탬프를 붙였나)
prev = {}     # 대상 -> 바로 앞 긁기에서 본 queue 들
for line in open('/srv/prom/scrapes.log'):
    if line.startswith('#') or not line.strip(): continue
    t, inst, r, rest = line.split(None, 3); t = sec(t)
    seen = {}
    if r == 'ok':
        for tok in rest.split():
            q, v = tok.split('=', 1)
            if '@' in v: v, ts = v.split('@'); seen[q] = (sec(ts), v, 'v', True)
            else: seen[q] = (t, v, 'v', False)
    # 앞 긁기에 있었는데 이번에 없는 시계열(실패·대상 빠짐 포함)은 이 시각에 stale 표시. 단, 타임스탬프를 붙인 시계열은 표시하지 않는다
    for q in prev.get(inst, set()) - set(seen):
        if not last[(inst, q)][3]: last[(inst, q)] = (t, None, 'stale', False)
    for q, x in seen.items(): last[(inst, q)] = x
    prev[inst] = set(seen)
out = ['%s %s %s' % (i, q, v) for (i, q), (ts, v, k, st) in sorted(last.items()) if k == 'v' and T - LOOKBACK < ts <= T]
open('/tmp/result.txt', 'w').write('\n'.join(out) + '\n')
EOF
cat /tmp/result.txt
'''


b = SetBuilder(1486, 'Prometheus 운영 손연습 4: 경로 틀로 카디널리티 줄이기, Pushgateway 에 올리고 지우기, honor_labels 와 federation, 분위수 오차를 줄이는 버킷, staleness 로 사라지는 시계열',
               'Prometheus 가 긁은 뒤에 생기는 일을 손으로 다룹니다. 앱 계측이 path 레이블에 실제 주소를 넣어 시계열이 폭발한 것을 경로 틀로 고치고, '
               'Pushgateway 에 배치 결과를 curl 로 올리고 내린 서버의 묶음을 지우고, honor_labels 와 federation 의 match[] 로 긁은 레이블을 지키고, '
               '원시 지연 분포를 보고 분위수 근처에 버킷을 두어 histogram_quantile 오차를 줄이고, staleness 규칙으로 instant query 결과를 맞힙니다. '
               'Prometheus·Pushgateway 는 이 환경에 없어서 같은 규칙으로 동작하는 작은 흉내 서버와 도구(prom-sim)를 씁니다.',
               'linux', '관측', 145, 1486, '🧭',
               [{"title": "계측 모범 사례: 레이블과 카디널리티", "url": "https://prometheus.io/docs/practices/instrumentation/#use-labels"},
                {"title": "Pushgateway: 언제 쓰나와 API", "url": "https://github.com/prometheus/pushgateway/blob/master/README.md"},
                {"title": "scrape_config 의 honor_labels", "url": "https://prometheus.io/docs/prometheus/latest/configuration/configuration/#scrape_config"},
                {"title": "Federation", "url": "https://prometheus.io/docs/prometheus/latest/federation/"},
                {"title": "히스토그램과 서머리(분위수 오차)", "url": "https://prometheus.io/docs/practices/histograms/"},
                {"title": "Staleness", "url": "https://prometheus.io/docs/prometheus/latest/querying/basics/#staleness"}], 1486)
b.use_case = 'Prometheus 의 메모리가 늘거나 대시보드 숫자가 이상할 때, 계측·Pushgateway·긁기 레이블·버킷·staleness 가운데 어디서 생긴 일인지 가려내고 직접 고칠 수 있어요.'

# 1
b.nt('path 레이블에 들어간 실제 주소를 경로 틀로 바꾸기',
     '`127.0.0.1:8080` 의 주문 API(`/srv/lab/api.py`)는 요청마다 `api_requests_total{method,path,code}` 와 지연 히스토그램 `api_request_duration_seconds{path}` 를 셉니다. '
     '그런데 `path` 레이블에 `/orders/482913` 같은 **실제 주소**를 그대로 넣어서, 주문 번호마다 시계열이 새로 생기고 스캐너가 두드린 이상한 주소까지 시계열이 됩니다. '
     '`curl -s 127.0.0.1:8080/metrics` 로 지금 모습을 보세요.\n\n'
     '`/srv/lab/api.py` 를 고쳐 `path` 레이블에 **경로 틀**(`ROUTES` 표의 `/orders/:id`, `/users/:id/cart`, `/items/:sku`, `/health`)이 들어가게 하고, '
     '어느 틀에도 맞지 않는 404 요청은 `other` 로 세게 하세요. 레이블 이름(`method`·`path`·`code`)과 응답은 그대로 둡니다. '
     '고친 뒤 `sh /srv/lab/run-api.sh` 로 다시 띄웁니다.\n\n'
     '채점은 `run-api.sh` 로 앱을 다시 띄우고 새 주문 번호·사용자·상품과 없는 주소로 요청을 보낸 뒤, 틀·응답 코드별 수와 히스토그램을 봅니다.',
     '요청을 처리하는 곳에서 경로 틀을 이미 구하고 있습니다. 그 값이 레이블까지 가는지 따라가 보세요.',
     CARD_SOL + "\n"
     "# 레이블 값의 가짓수만큼 시계열이 생기고, 히스토그램은 거기에 버킷 수만큼 곱해진다. 주문 번호·사용자 ID 처럼 끝없이 늘어나는 값은 레이블에 넣지 않고 로그·trace 로 남긴다.\n"
     "# 틀에 맞지 않는 주소를 그대로 두면 스캐너 한 번에 시계열 수백 개가 생긴다. 그래서 404 는 하나(other)로 묶는다",
     S1,
     [chk('경로 틀·응답 코드별 요청 수와 히스토그램이 보낸 요청과 같다', run('card', 'counts'))])

# 2
b.nt('Pushgateway 에 백업 결과를 올리고 내린 서버의 묶음 지우기',
     '밤마다 도는 백업 작업은 끝나면 결과를 Pushgateway(`127.0.0.1:9091`)에 올립니다. Pushgateway 는 **job·instance 묶음**마다 마지막으로 올라온 메트릭을 들고 있다가 Prometheus 가 긁어 갈 때 내줍니다. '
     '`curl -s 127.0.0.1:9091/metrics` 로 지금 올라가 있는 묶음을 보세요.\n\n'
     '1. 방금 db2 백업이 성공해 `/srv/backup/` 에 **가장 새** `db2-날짜.tar.gz` 가 생겼습니다. 묶음 `job=nightly_backup`, `instance=db2` 를 다음 **두 메트릭만** 담게 올리세요. '
     '지난번 실패 때 올라간 `backup_failed_files` 는 남으면 안 됩니다.\n'
     '   - `backup_last_success_timestamp_seconds`: 그 파일의 수정 시각(유닉스 초)\n'
     '   - `backup_size_bytes`: 그 파일의 크기(바이트)\n'
     '2. 서버 `db-old` 는 한 달 전에 내렸습니다. 그 묶음(`job=nightly_backup`, `instance=db-old`)을 지우세요.\n'
     '3. 다른 묶음(db1, log_rotate)은 건드리지 않습니다.\n\n'
     'API: `curl --data-binary @- http://127.0.0.1:9091/metrics/job/<job>/instance/<instance>` 에 Prometheus 텍스트 형식(`이름 값` 줄)을 보냅니다. '
     '`-X PUT` 은 묶음을 통째로 바꾸고, `-X POST`(기본)는 보낸 이름의 메트릭만 바꾸고, `-X DELETE` 는 묶음을 지웁니다. '
     '`curl --fail-with-body` 를 붙이면 Pushgateway 가 거절(4xx)할 때 오류 문구를 보여 주고 실패로 끝납니다.',
     '`stat -c %Y 파일`, `stat -c %s 파일` 로 수정 시각과 크기를 얻습니다. 본문의 마지막 줄도 줄바꿈으로 끝나야 Pushgateway 가 받습니다.',
     PGW_SOL + "\n"
     "# POST 로 올리면 같은 이름만 바뀌어 backup_failed_files 가 남는다. 묶음을 한 번의 실행 결과로 통째로 바꿀 때는 PUT 을 쓴다.\n"
     "# Pushgateway 의 메트릭은 저절로 사라지지 않는다. 내린 서버의 묶음을 지우지 않으면 '백업이 40일째 안 됨' 알림이 계속 울린다. 그래서 알림은 push_time_seconds·마지막 성공 시각으로 건다",
     S2,
     [chk('db2 묶음이 새 백업의 시각·크기 두 메트릭만 담는다', run('pgw', 'db2')),
      chk('db-old 묶음이 없다', run('pgw', 'old')),
      chk('다른 묶음은 그대로다', run('pgw', 'keep'))])

# 3
b.nt('honor_labels 와 match[] 로 Pushgateway·federation 레이블 지키기',
     '`/srv/prom/prometheus.yml` 에는 job 세 개가 있습니다. Prometheus 는 긁은 시계열에 대상 레이블(`job`=job 이름, `instance`=대상 주소)을 붙이는데, '
     '긁은 데이터에 같은 이름의 레이블이 이미 있으면 어느 쪽을 남길지 `honor_labels` 로 정합니다.\n\n'
     '- `app`(`127.0.0.1:9300`): 앱이 실수로 모든 메트릭에 `instance="localhost"` 를 붙여 내보냅니다. 이 job 은 **대상 레이블이 이겨야** 합니다(어느 서버인지 잃으면 안 됩니다).\n'
     '- `pushgateway`(`127.0.0.1:9091`): 배치 작업이 올린 메트릭이 **올린 job·instance 그대로** 저장되어야 합니다. instance 없이 올린 묶음은 instance 레이블이 없어야 합니다.\n'
     '- `federate-edge`(`127.0.0.1:9095/federate`): 지점 Prometheus 에서 **이름이 `job:` 으로 시작하는 녹화 규칙 시계열만** 가져오고, 원래 `job` 레이블을 지켜야 합니다. '
     '`/federate` 는 쿼리 파라미터 `match[]` 로 고른 시계열만 내줍니다.\n\n'
     '설정을 고치세요. `prom-sim` 을 실행하면 지금 설정대로 한 번 긁어 **저장될 시계열**을 보여 줍니다(`prom-sim pushgateway` 처럼 job 하나만 볼 수도 있습니다). '
     '채점도 같은 방식으로 긁어 job 마다 결과를 비교합니다. 이 도구는 `honor_labels`·`params`·`metrics_path`·`static_configs` 의 `labels` 만 반영합니다(`relabel_configs` 같은 다른 키는 경고만 내고 무시합니다).',
     '`honor_labels` 가 없으면 부딪힌 레이블은 `exported_` 를 붙여 옮겨집니다. scrape job 의 `params` 는 `이름: [값, ...]` 꼴로 URL 쿼리를 붙입니다.',
     HONOR_SOL + "\n"
     "# Pushgateway·federation 은 다른 곳의 시계열을 대신 내주므로 그 안의 job·instance 가 진짜 값이다. honor_labels: true 로 긁은 값을 지킨다.\n"
     "# 일반 exporter 에는 켜지 않는다. 앱이 붙인 instance=localhost 가 대상 주소를 덮어 서버 여러 대가 한 시계열로 부딪힌다. match[] 가 없으면 /federate 는 빈 응답이라 up=1 인데 데이터가 없다",
     S3,
     [chk('app: 대상 레이블이 이기고 앱이 붙인 값은 exported_instance 로 남는다', run('honor', 'app')),
      chk('pushgateway: 올린 job·instance 그대로 저장된다', run('honor', 'pushgateway')),
      chk('federate-edge: job: 녹화 규칙만 원래 job 으로 가져온다', run('honor', 'federate-edge'))])

# 4
b.nt('분위수 근처에 버킷을 두어 histogram_quantile 오차 줄이기',
     '`127.0.0.1:9400/metrics` 의 checkout exporter 는 결제 요청 지연(`/srv/lab/data/latency.txt`, 한 줄에 한 요청, 초)을 히스토그램 `checkout_request_duration_seconds` 로 내보냅니다. '
     '대시보드는 `histogram_quantile(0.5, ...)` 와 `histogram_quantile(0.99, ...)` 로 p50·p99 를 그리는데, 지금 버킷으로는 실제 값과 크게 다릅니다.\n\n'
     '`/etc/default/checkout-exporter` 의 `ARGS` 에서 `--buckets` 를 고쳐 다음을 만족시키고 `sh /srv/lab/run-exporter.sh` 로 다시 띄우세요.\n\n'
     '- 이 히스토그램에 `histogram_quantile` 을 적용한 p50·p99 가 원시 데이터의 **실제 p50·p99 와 5% 안**으로 맞는다. 실제 분위수는 정렬했을 때 `ceil(q × 개수)` 번째 값입니다.\n'
     '- 유한 버킷(+Inf 제외)은 **8개 이하**(시계열 수를 늘리지 않기 위해)\n'
     '- SLO 경계 `0.3` 초 버킷은 꼭 있어야 한다(“0.3초 안에 끝난 비율”을 정확히 세려고)\n\n'
     '`histogram_quantile` 은 분위수가 떨어진 버킷 안에서 값이 **고르게 퍼져 있다고 보고** 선형으로 나눠 추정합니다.',
     '먼저 원시 데이터로 실제 p50·p99 를 구해 보세요. 오차는 그 값이 든 버킷의 폭만큼 생깁니다.',
     HIST_SOL + "\n"
     "# 보간 오차는 분위수가 든 버킷의 폭에서 나온다. 버킷을 고르게 늘리는 대신, 자주 보는 분위수와 SLO·알림 경계 근처에만 촘촘히 둔다.\n"
     "# 분포가 바뀌면 분위수도 움직이니 버킷은 가끔 다시 본다. 버킷 경계를 바꾸면 옛 시계열과 섞어 계산하지 않는다(le 값이 달라 rate 합이 틀어진다)",
     S4,
     [chk('다시 띄운 exporter 의 버킷이 8개 이하이고 0.3 을 담는다', run('hist', 'run')),
      chk('추정 p50·p99 가 실제 값과 5% 안이다', run('hist', 'err'))])

# 5
b.nt('staleness 규칙으로 instant query 결과 맞히기',
     '`/srv/prom/scrapes.log` 는 job `workers` 의 긁기 기록입니다(10:00:00~10:09:30, 30초마다). '
     '**10:10:00** 에 instant query `jobs_queued` 를 하면 나오는 시계열을 한 줄에 하나씩 `instance queue 값` 으로 `/tmp/result.txt` 에 쓰세요. 순서는 상관없습니다.\n\n'
     'Prometheus 의 규칙:\n'
     '- instant query 는 시계열마다 질의 시각에서 **5분 안**(되돌아보기)의 가장 최근 샘플을 씁니다. 5분 안에 샘플이 없으면 그 시계열은 나오지 않습니다.\n'
     '- 바로 앞 긁기에 있던 시계열이 이번 긁기에 **없으면**, 그 시각에 **stale 표시**를 씁니다. 긁기가 **실패**했거나 대상이 서비스 찾기에서 **빠졌을** 때도 그 대상의 시계열 모두에 stale 표시를 씁니다. '
     '가장 최근 샘플이 stale 표시면 5분이 지나지 않았어도 나오지 않습니다.\n'
     '- exporter 가 샘플에 **타임스탬프를 직접 붙인** 시계열은 stale 표시를 쓰지 않고, 붙은 타임스탬프를 샘플 시각으로 씁니다.',
     '대상마다 마지막 몇 줄을 보세요. 실패·빠짐·사라진 queue·@시각 이 각각 어떤 규칙에 걸리는지 나눠 봅니다.',
     STALE_SOL + "\n"
     "# 대상이 죽은 직후에도 그 시계열은 바로 사라진다(stale 표시). 그래서 up==0 알림은 되고, 사라진 시계열에 걸린 알림은 '값 없음' 이 되어 꺼진다.\n"
     "# 타임스탬프를 붙인 시계열은 stale 표시가 없어 마지막 값이 5분 동안 남고, 그보다 오래된 타임스탬프는 아예 안 보인다. exporter 는 보통 타임스탬프를 붙이지 않는다",
     S5,
     [chk('/tmp/result.txt 를 썼다', '[ -s /tmp/result.txt ]'),
      chk('나오는 시계열과 값이 맞다', run('rows', '/tmp/result.txt'))])

b.choice('metric_relabel 로 path 값을 묶으면',
         '앱이 `path` 레이블에 `/orders/1234` 같은 실제 주소를 넣어 시계열이 폭발했습니다. 앱을 고치는 대신 `metric_relabel_configs` 의 `replace` 로 `path` 를 `/orders/:id` 로 바꾸면 `api_requests_total` 은 어떻게 될까요?',
         '한 번 긁은 결과 안에서 레이블이 같아지는 시계열이 여러 개 생깁니다.',
         ['한 긁기 안에 레이블이 같은 시계열이 여러 개 생겨 첫 값만 저장되고 나머지는 중복으로 버려져 합이 틀린다',
          '레이블이 같아진 시계열의 값을 Prometheus 가 긁을 때 모두 더해 하나로 저장하므로 앱을 고친 것과 결과가 같다',
          'metric_relabel 은 긁기 전에 적용되므로 exporter 가 처음부터 묶인 path 로 답하고 /metrics 크기도 같이 준다',
          '이름과 레이블이 같은 시계열이 생기면 설정을 읽을 때 오류가 나서 Prometheus 가 그 job 을 아예 긁지 않는다'], 0,
         '`metric_relabel_configs` 는 긁어 온 시계열마다 저장 직전에 레이블을 바꿀 뿐, 값을 더하지 않습니다. `/orders/1` 과 `/orders/2` 가 둘 다 `/orders/:id` 가 되면 같은 시각에 같은 시계열 샘플이 두 개라, '
         '첫 것만 들어가고 나머지는 중복으로 버려집니다(`prometheus_target_scrapes_sample_duplicate_timestamp_total` 이 늘어남). 그래서 합이 틀어지고 counter 가 오르내려 rate 도 망가집니다. '
         '레이블을 줄이는 일은 계측하는 쪽(앱·exporter)에서 하고, Prometheus 쪽에서는 메트릭·레이블을 통째로 버리는 것만 안전합니다. 레이블을 바꿔도 앱의 /metrics 와 긁기 비용은 그대로입니다.')

b.fill('histogram_quantile 이 값을 추정하는 방식',
       '`histogram_quantile` 이 버킷만 보고 분위수를 추정하는 방식입니다. 빈칸을 고르세요.',
       '버킷은 “이 경계 이하인 관측 수”만 알려 줍니다.',
       '`histogram_quantile` 은 분위수가 떨어진 버킷 안에서 관측값이 {0}고 보고 위치를 계산하고, 분위수가 `+Inf` 버킷에 떨어지면 {1}을 돌려준다.',
       ['고르게 퍼져 있다', '마지막 유한 버킷의 상한', '버킷 상한에 몰려 있다', '관측값 가운데 가장 큰 값'], [0, 1],
       '버킷에는 경계 이하인 관측 수만 있고 버킷 안의 실제 값은 없습니다. 그래서 분위수의 순위가 든 버킷을 찾은 뒤 그 안에서 값이 고르게 퍼져 있다고 보고 선형으로 나눕니다. '
       '버킷이 넓으면 실제 값과 크게 다를 수 있어서, 자주 보는 분위수와 SLO 경계 근처에 버킷을 둡니다. '
       '`+Inf` 버킷에는 상한이 없어 보간할 수 없으므로, 그 경우에는 마지막 유한 버킷의 상한을 돌려줍니다. p99 가 그 값에 붙어 움직이지 않으면 위쪽 버킷이 모자란 것입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''curl -s 127.0.0.1:8080/metrics | grep '^api_requests_total' | head

# 레이블 값을 정하는 함수다. 실제 주소(path) 대신 이미 구해 둔 틀(tpl, 없으면 other)을 쓴다
```edit /srv/lab/api.py
     ""\"메트릭의 path 레이블에 넣을 값.""\"
-    return path
+    return tpl
```

sh /srv/lab/run-api.sh
curl -s 127.0.0.1:8080/orders/123; curl -s 127.0.0.1:8080/orders/456; curl -s 127.0.0.1:8080/nope
curl -s 127.0.0.1:8080/metrics | grep ^api_requests_total

# 레이블 값의 가짓수만큼 시계열이 생기고, 히스토그램은 거기에 버킷 수만큼 곱해진다. 주문 번호·사용자 ID 처럼 끝없이 늘어나는 값은 레이블에 넣지 않고 로그·trace 로 남긴다.
# 틀에 맞지 않는 주소를 그대로 두면 스캐너 한 번에 시계열 수백 개가 생긴다. 그래서 404 는 하나(other)로 묶는다''',
    2: EX + '''curl -s 127.0.0.1:9091/metrics | grep nightly_backup

# 크기와 수정 시각(유닉스 초)을 함께 본다. 가장 새 db2 파일은 db2-20261223.tar.gz 다
ls -l --time-style=+%s /srv/backup

# PUT 은 묶음을 통째로 바꾸므로 옛 backup_failed_files 가 사라진다
curl -s --fail-with-body -X PUT --data-binary @- http://127.0.0.1:9091/metrics/job/nightly_backup/instance/db2 <<'EOF'
backup_last_success_timestamp_seconds 1798010196
backup_size_bytes 762984
EOF

# 내린 서버의 묶음을 지운다
curl -s --fail-with-body -X DELETE http://127.0.0.1:9091/metrics/job/nightly_backup/instance/db-old
curl -s 127.0.0.1:9091/metrics | grep nightly_backup

# POST 로 올리면 같은 이름만 바뀌어 backup_failed_files 가 남는다. 묶음을 한 번의 실행 결과로 통째로 바꿀 때는 PUT 을 쓴다.
# Pushgateway 의 메트릭은 저절로 사라지지 않는다. 내린 서버의 묶음을 지우지 않으면 '백업이 40일째 안 됨' 알림이 계속 울린다. 그래서 알림은 push_time_seconds·마지막 성공 시각으로 건다''',
    3: '''prom-sim          # exported_job, exported_instance 가 생겼고, federate-edge 는 0 개다

# honor_labels: true 면 긁은 데이터에 든 job, instance 를 그대로 둔다. match[] 는 가져올 시계열을 고른다
```edit /srv/prom/prometheus.yml
   - job_name: pushgateway
+    honor_labels: true
     static_configs:
       - targets: ['127.0.0.1:9091']
   - job_name: federate-edge
     metrics_path: /federate
+    honor_labels: true
+    params:
+      'match[]': ['{__name__=~"job:.*"}']
     static_configs:
```

prom-sim

# Pushgateway·federation 은 다른 곳의 시계열을 대신 내주므로 그 안의 job·instance 가 진짜 값이다. honor_labels: true 로 긁은 값을 지킨다.
# 일반 exporter 에는 켜지 않는다. 앱이 붙인 instance=localhost 가 대상 주소를 덮어 서버 여러 대가 한 시계열로 부딪힌다. match[] 가 없으면 /federate 는 빈 응답이라 up=1 인데 데이터가 없다''',
    4: EX + '''# 실제 p50, p99: 작은 것부터 늘어놓고 4000줄의 50%, 99% 번째 줄을 본다
sort -n /srv/lab/data/latency.txt | sed -n '2000p;3960p'       # 0.0517 , 1.2012

# 두 값을 바로 아래와 위에서 감싸는 버킷을 두면 그 사이 폭이 좁아 오차가 작다. 0.3 은 꼭 남긴다
```edit /etc/default/checkout-exporter
-ARGS="--buckets=0.1,0.25,0.5,1,2.5,5"
+ARGS="--buckets=0.0501,0.0533,0.1,0.3,1.165,1.237,2.5"
```

sh /srv/lab/run-exporter.sh
curl -s 127.0.0.1:9400/metrics | grep _bucket

# 보간 오차는 분위수가 든 버킷의 폭에서 나온다. 버킷을 고르게 늘리는 대신, 자주 보는 분위수와 SLO·알림 경계 근처에만 촘촘히 둔다.
# 분포가 바뀌면 분위수도 움직이니 버킷은 가끔 다시 본다. 버킷 경계를 바꾸면 옛 시계열과 섞어 계산하지 않는다(le 값이 달라 rate 합이 틀어진다)''',
    5: EX + '''# 대상마다 마지막 5분(10:05:00 뒤)의 기록만 따로 본다. 여섯 대상을 하나씩 바꿔 가며 읽는다
grep worker-3 /srv/prom/scrapes.log | tail -n 10

# 마지막 긁기에 있는 시계열: 그 값이 나온다
# 마지막 긁기에 없는 시계열(항목이 사라짐, fail, removed): stale 표시가 붙어 5분이 안 지났어도 나오지 않는다
# 뒤에 @시각 이 붙은 시계열: 그 시각이 10:05:00 보다 뒤일 때만 나온다
cat > /tmp/result.txt <<'EOF'
worker-1:9100 billing 17
worker-1:9100 sms 26
worker-4:9100 mail 20
worker-4:9100 push 43
worker-6:9100 image 15
worker-6:9100 report 53
worker-7:9100 batch 5
EOF

# 대상이 죽은 직후에도 그 시계열은 바로 사라진다(stale 표시). 그래서 up==0 알림은 되고, 사라진 시계열에 걸린 알림은 '값 없음' 이 되어 꺼진다.
# 타임스탬프를 붙인 시계열은 stale 표시가 없어 마지막 값이 5분 동안 남고, 그보다 오래된 타임스탬프는 아예 안 보인다. exporter 는 보통 타임스탬프를 붙이지 않는다''',
})

if __name__ == '__main__':
    preview(b)
