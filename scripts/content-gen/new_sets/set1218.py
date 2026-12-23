import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from set1216 import YAML_PY  # 실습 채점용 작은 YAML 읽개(PyYAML 이 이미지에 없다)
# 세트 1218: 관측 단원 145(Prometheus 운영) 실습 — SLO 와 오류 예산을 Prometheus 쪽에서 다룬다. 1216 뒤에 둔다.
# 근거: gap_middleware.md D5 'SLI/SLO·에러 버짓' 이 관측 분야에 없음(시스템 설계 분야에만 있다). 2026-12-15 관측 분야 실습 보강 회차.
# 샌드박스 linux(etude-linux, python3 3.10·curl·awk, Prometheus·promtool 없음). 1번은 진짜로 도는 작은 exporter 의 /metrics 를 긁고,
#   나머지는 Prometheus 규칙 파일·API 출력·분당 집계 파일을 읽고 고친다. 채점은 규칙 식을 실제로 계산해 본다
#   (2번: 소진 속도 알림 식을 4096 가지 창 값 조합에 넣어 보기, 4번: 녹화 규칙 식을 작은 PromQL 계산기로 두 데이터에 돌려 보기).
# 비교한 세트: 837:4(시스템 설계 — 접속 로그에서 남은 에러 예산 건수), 1075:1(시스템 설계 — 로그에서 지금 1h·5m 소진 속도를 구해 page/ok 판단),
#   789·832(시스템 설계 SLO 퀴즈), 1215:1(히스토그램 버킷 안 보간으로 p90 — 여기서는 경계 버킷 하나로 '기준 안에 끝난 비율' SLI),
#   1052:3(HAProxy 백엔드 오류 비율), 1216:2(녹화 규칙 쓰기), 103·104(알림 규칙 for·라우팅).
#   겹치지 않게: 지연 SLI 를 두 시점의 누적 버킷 차이로, SLO 값에서 임계값을 계산해 여러 창 소진 속도 알림 식 쓰기, 분당 집계로 알림이 켜지고 꺼지는 시각
#   (짧은 창이 있어야 빨리 꺼진다), 서버별 비율 평균의 함정을 녹화 규칙에서 고치기, 30일 이동 창이 회복되는 날.
# 값은 실행마다 무작위이고 정답은 /var/tmp/.lab_answer.json 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다). 채점은 dash 에서 python3 로 돈다.


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


CHK = r'''import json, os, re, sys
exec(open('/var/tmp/.lab_yaml.py').read())
def fail(msg): print(msg); sys.exit(1)
def ans(): return json.load(open('/var/tmp/.lab_answer.json'))
def lines(path):
    if not os.path.exists(path): fail(path + ' 이 없습니다')
    return [l.strip() for l in open(path) if l.strip()]
def num(s):
    try: x = float(s)
    except ValueError: fail('숫자가 아닙니다: ' + s)
    if x != x or x in (float('inf'), float('-inf')): fail('숫자가 아닙니다: ' + s)
    return x
def yload(path):
    if not os.path.exists(path): fail(path + ' 이 없습니다')
    try: return load(open(path).read())
    except YErr as e: fail(path + ' 을 YAML 로 읽지 못했습니다: ' + str(e))
def rules_of(path):
    cfg = yload(path)
    if not isinstance(cfg, dict) or not isinstance(cfg.get('groups'), list): fail('groups 목록이 없습니다')
    out = []
    for g in cfg['groups']:
        if not isinstance(g, dict) or not isinstance(g.get('rules'), list): fail('그룹마다 rules 목록이 있어야 합니다')
        out += [r for r in g['rules'] if isinstance(r, dict)]
    return out

# ---------- 1 지연 SLI
def t_latency(mode):
    v = lines('/tmp/latency_sli.txt'); a = ans()
    if len(v) != 2: fail('두 줄(비율, met 또는 missed)을 씁니다')
    if mode == 'ratio':
        if abs(num(v[0].rstrip('%')) - a['ratio']) > 0.011: fail('지난 1시간의 비율이 아닙니다')
    elif v[1] != a['state']: fail('목표 달성 여부가 다릅니다')

# ---------- 2 여러 창 소진 속도 알림
NAMES = {'slo:error_ratio:rate5m': 'm5', 'slo:error_ratio:rate30m': 'm30', 'slo:error_ratio:rate1h': 'h1', 'slo:error_ratio:rate6h': 'h6'}
TOK = re.compile(r'\s*(?:(slo:error_ratio:rate(?:5m|30m|1h|6h))(\{[^}]*\})?|([0-9]+(?:\.[0-9]*)?(?:[eE][-+]?[0-9]+)?|\.[0-9]+)|(>=|>|\*|/|\(|\))|(and|or)\b|(\S+))')
def burn_expr():
    rs = rules_of('/srv/prom/rules/slo.yml')
    rec = {r.get('record'): str(r.get('expr')) for r in rs if r.get('record')}
    if rec != ans()['records']: fail('녹화 규칙(record)이 바뀌었습니다')
    al = [r for r in rs if r.get('alert')]
    if len(al) != 1 or al[0].get('alert') != 'CheckoutErrorBudgetBurn': fail('알림 규칙 CheckoutErrorBudgetBurn 하나만 있어야 합니다')
    if (al[0].get('labels') or {}).get('severity') != 'page': fail('labels 의 severity: page 가 바뀌었습니다')
    e = str(al[0].get('expr') or ''); py = []; pos = 0
    while pos < len(e):
        m = TOK.match(e, pos)
        if not m or m.end() == pos: break
        pos = m.end()
        if m.group(1):
            if m.group(2) and m.group(2).replace(' ', '') not in ('{}', '{job="checkout"}'): fail('녹화 규칙 이름 뒤의 레이블 조건은 쓰지 않습니다: ' + m.group(2))
            py.append('v["%s"]' % NAMES[m.group(1)])
        elif m.group(3): py.append(m.group(3))
        elif m.group(4): py.append(m.group(4))
        elif m.group(5): py.append(' %s ' % m.group(5))
        elif m.group(6): fail('이 실습의 식에는 녹화 규칙 이름, 숫자, > (또는 >=), * /, 괄호, and, or 만 씁니다: ' + m.group(6))
    src = ' '.join(py)
    if '>' not in src: fail('비교(>)가 없는 식입니다')
    try: code = compile(src, 'expr', 'eval')
    except SyntaxError: fail('식을 읽지 못했습니다: ' + e)
    return code
def t_burn(mode):
    code = burn_expr(); a = ans(); t1, t2 = 14.4 * a['budget'], 6 * a['budget']
    if mode == 'parse':
        return
    M = [0.2, 0.6, 0.9, 0.97, 1.03, 1.1, 2, 5]
    for m5 in M:
        for h1 in M:
            for m30 in M:
                for h6 in M:
                    fast, slow = (h1 > 1 and m5 > 1), (h6 > 1 and m30 > 1)
                    if mode == 'fast' and (h6 > 1 or m30 > 1): continue
                    if mode == 'slow' and (h1 > 1 or m5 > 1): continue
                    v = {'m5': m5 * t1, 'h1': h1 * t1, 'm30': m30 * t2, 'h6': h6 * t2}
                    try: got = bool(eval(code, {'__builtins__': {}}, {'v': v}))
                    except Exception: fail('식을 계산하지 못했습니다')
                    if got != (fast or slow):
                        fail('1시간 %.4f, 5분 %.4f, 6시간 %.4f, 30분 %.4f 일 때 %s' % (v['h1'], v['m5'], v['h6'], v['m30'], '울려야 하는데 울리지 않습니다' if not got else '울리면 안 되는데 울립니다'))

# ---------- 3 알림이 켜지고 꺼지는 때
def t_times(mode):
    v = lines('/tmp/alert_times.txt'); a = ans()['times']
    if len(v) != 3: fail('세 줄을 씁니다')
    i = {'start': 0, 'end': 1, 'long': 2}[mode]
    if v[i] != a[i]: fail('%d 번째 줄의 시각이 다릅니다' % (i + 1))

# ---------- 4 서버별 비율 평균의 함정: 작은 PromQL 계산기
class P:
    def __init__(s, text, data):
        s.t = re.findall(r'[a-zA-Z_:][a-zA-Z0-9_:]*|[0-9]+(?:\.[0-9]+)?(?:[eE][-+]?[0-9]+)?|=~|!~|!=|"(?:[^"\\]|\\.)*"|\[[^\]]*\]|\S', text); s.i = 0; s.d = data
    def peek(s): return s.t[s.i] if s.i < len(s.t) else None
    def take(s, want=None):
        x = s.peek()
        if x is None or (want and x != want): fail('식을 읽지 못했습니다 (%s 근처)' % (x or '끝'))
        s.i += 1; return x
    def labels(s):
        s.take('('); out = []
        while s.peek() != ')':
            out.append(s.take())
            if s.peek() == ',': s.take()
        s.take(')'); return out
    def expr(s):
        v = s.mul()
        while s.peek() in ('+', '-'): op = s.take(); v = s.bin(op, v, s.mul)
        return v
    def mul(s):
        v = s.unary()
        while s.peek() in ('*', '/'): op = s.take(); v = s.bin(op, v, s.unary)
        return v
    def bin(s, op, a, nxt):
        mod = None
        if s.peek() in ('on', 'ignoring'): mod = (s.take(), s.labels())
        if s.peek() in ('group_left', 'group_right'): fail('group_left·group_right 는 이 실습에서 필요 없습니다')
        b = nxt(); f = {'+': lambda x, y: x + y, '-': lambda x, y: x - y, '*': lambda x, y: x * y, '/': lambda x, y: x / y if y else float('nan')}[op]
        if isinstance(a, float) and isinstance(b, float): return f(a, b)
        if isinstance(a, float): return [(l, f(a, x)) for l, x in b]
        if isinstance(b, float): return [(l, f(x, b)) for l, x in a]
        def sig(l):
            if mod and mod[0] == 'on': return tuple(sorted((k, v) for k, v in l if k in mod[1]))
            if mod: return tuple(sorted((k, v) for k, v in l if k not in mod[1]))
            return tuple(sorted(l))
        rb = {}
        for l, x in b:
            if sig(l) in rb: fail('짝이 되는 시계열이 여럿입니다: 오른쪽')
            rb[sig(l)] = x
        out, seen = [], set()
        for l, x in a:
            k = sig(l)
            if k in seen: fail('짝이 되는 시계열이 여럿입니다: 왼쪽')
            seen.add(k)
            if k in rb: out.append((k if mod and mod[0] == 'on' else tuple(sorted(l)) if not mod else k, f(x, rb[k])))
        return out
    def unary(s):
        if s.peek() == '-': s.take(); v = s.unary(); return -v if isinstance(v, float) else [(l, -x) for l, x in v]
        return s.prim()
    def prim(s):
        x = s.peek()
        if x is None: fail('식이 덜 끝났습니다')
        if x == '(':
            s.take(); v = s.expr(); s.take(')'); return v
        if re.fullmatch(r'[0-9].*', x): s.take(); return float(x)
        if x in ('sum', 'avg', 'min', 'max', 'count'):
            s.take(); grp = None
            if s.peek() in ('by', 'without'): grp = (s.take(), s.labels())
            s.take('('); v = s.expr(); s.take(')')
            if s.peek() in ('by', 'without'): grp = (s.take(), s.labels())
            if isinstance(v, float): fail(x + '() 안에는 시계열이 와야 합니다')
            g = {}
            for l, y in v:
                if grp and grp[0] == 'by': k = tuple(sorted((a, b) for a, b in l if a in grp[1]))
                elif grp: k = tuple(sorted((a, b) for a, b in l if a not in grp[1]))
                else: k = ()
                g.setdefault(k, []).append(y)
            agg = {'sum': sum, 'avg': lambda z: sum(z) / len(z), 'min': min, 'max': max, 'count': lambda z: float(len(z))}[x]
            return [(k, agg(z)) for k, z in g.items()]
        if x in ('rate', 'increase'):
            s.take(); s.take('('); sel = s.selector(); rng = s.take()
            if not re.fullmatch(r'\[\s*(1h|60m|3600s)\s*\]', rng): fail('지난 1시간 창([1h])으로 계산합니다: ' + rng)
            s.take(')'); k = 3600.0 if x == 'rate' else 1.0
            return [(l, y / k) for l, y in sel]
        if x == 'http_requests_total': fail('카운터는 increase() 나 rate() 로 감싸서 씁니다')
        fail('이 실습에서 쓰지 않는 이름입니다: ' + x)
    def selector(s):
        if s.take() != 'http_requests_total': fail('http_requests_total 을 씁니다')
        ms = []
        if s.peek() == '{':
            s.take('{')
            while s.peek() != '}':
                k = s.take(); op = s.take()
                if op not in ('=', '!=', '=~', '!~'): fail('레이블 조건을 읽지 못했습니다')
                v = s.take()
                if not v.startswith('"'): fail('레이블 값은 큰따옴표로 감쌉니다')
                ms.append((k, op, json.loads(v)))
                if s.peek() == ',': s.take()
            s.take('}')
        out = []
        for l, y in s.d:
            ok = True
            for k, op, v in ms:
                z = l.get(k, '')
                if (op == '=' and z != v) or (op == '!=' and z == v) or (op == '=~' and not re.fullmatch(v, z)) or (op == '!~' and re.fullmatch(v, z)): ok = False
            if ok: out.append((tuple(sorted(l.items())), y))
        return out
def evalq(text, data):
    p = P(text, data); v = p.expr()
    if p.peek() is not None: fail('식을 끝까지 읽지 못했습니다 (%s 근처)' % p.peek())
    if isinstance(v, float): return v
    if len(v) != 1: fail('결과가 시계열 %d 개입니다. 서비스 전체 값 하나가 나와야 합니다' % len(v))
    return v[0][1]
def t_avail(mode):
    a = ans()
    if mode == 'number':
        v = lines('/tmp/availability.txt')
        if len(v) != 1: fail('숫자 한 줄만 씁니다')
        if abs(num(v[0].rstrip('%')) - a['pct']) > 0.0011: fail('전체 요청으로 계산한 가용성이 아닙니다')
        return
    rs = [r for r in rules_of('/srv/prom/rules/sli.yml') if r.get('record') == 'job:availability:ratio_1h']
    if len(rs) != 1: fail('record: job:availability:ratio_1h 규칙이 하나 있어야 합니다')
    e = str(rs[0].get('expr') or '')
    for k, data in enumerate(a['data']):
        want = a['avail'][k]; got = evalq(e, [(d['l'], d['v']) for d in data])
        if got != got or abs(got - want) > 1e-9: fail('계산해 보니 %.6f 인데, 전체 요청으로 낸 가용성은 %.6f 입니다%s' % (got, want, '' if k == 0 else ' (다른 데이터로 시험)'))

# ---------- 5 30일 창이 회복되는 날
def t_window(mode):
    v = lines('/tmp/recover.txt'); a = ans()
    if len(v) != 2: fail('두 줄(지금 쓴 비율, 날짜)을 씁니다')
    if mode == 'used':
        if abs(num(v[0].rstrip('%')) - a['used']) > 0.11: fail('지금까지 쓴 예산 비율이 다릅니다')
    elif v[1] != a['date']: fail('날짜가 다릅니다')

if __name__ == '__main__':
    t = sys.argv[1]; m = sys.argv[2] if len(sys.argv) > 2 else ''
    {'latency': t_latency, 'burn': t_burn, 'times': t_times, 'avail': t_avail, 'window': t_window}[t](m)
'''

PREP = ("cd /; pkill -f '^python3 /srv/lab/' 2>/dev/null; rm -rf /srv/lab /srv/prom /tmp/*.txt /tmp/*.prom /var/tmp/.lab_*; mkdir -p /srv/lab /srv/prom/rules; "
        + put('/var/tmp/.lab_yaml.py', YAML_PY) + ' && ' + put('/var/tmp/.lab_chk.py', CHK))


def setup(py):
    return PREP + ' && ' + put('/var/tmp/.s.py', py) + ' && python3 /var/tmp/.s.py; rc=$?; rm -f /var/tmp/.s.py; exit $rc'


def run(task, mode=''):
    return f'python3 /var/tmp/.lab_chk.py {task} {mode}'.strip()


# ---------- 1 지연 SLI: 진짜로 도는 exporter 와 1시간 전에 저장한 출력
EXP = r'''from http.server import BaseHTTPRequestHandler, HTTPServer
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path != '/metrics':
            self.send_response(404); self.end_headers(); return
        b = open('/var/tmp/.lab_now.prom', 'rb').read()
        self.send_response(200); self.send_header('Content-Type', 'text/plain; version=0.0.4'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
HTTPServer(('127.0.0.1', 8000), H).serve_forever()
'''
S1 = setup(r'''import base64, json, random, subprocess, time, urllib.request
LE = ['0.05', '0.1', '0.3', '0.5', '1', '+Inf']
def split(n, good):  # 버킷별(누적 아님) 개수
    g = [0] * 6; a = random.uniform(0.5, 0.8); b = random.uniform(0.6, 0.9)
    g[0] = int(good * a); g[1] = int((good - g[0]) * b); g[2] = good - g[0] - g[1]
    s = n - good; g[3] = int(s * random.uniform(0.5, 0.8)); g[4] = int((s - g[3]) * random.uniform(0.5, 0.9)); g[5] = s - g[3] - g[4]
    return g
def text(hist, title):
    out = ['# HELP api_request_duration_seconds Time spent serving API requests.', '# TYPE api_request_duration_seconds histogram']
    for route, (g, sm) in hist.items():
        c = 0
        for le, x in zip(LE, g):
            c += x; out.append('api_request_duration_seconds_bucket{route="%s",le="%s"} %d' % (route, le, c))
        out.append('api_request_duration_seconds_sum{route="%s"} %.3f' % (route, sm)); out.append('api_request_duration_seconds_count{route="%s"} %d' % (route, c))
    return (title + '\n' if title else '') + '\n'.join(out) + '\n'
while True:
    hour_met = random.random() < 0.5
    n = random.randint(40000, 70000)
    r = random.uniform(99.15, 99.8) if hour_met else random.uniform(97.6, 98.85)
    good = round(n * r / 100)
    N0 = random.randint(150000, 300000)
    r0 = random.uniform(96.5, 98.4) if hour_met else random.uniform(99.5, 99.9)  # 1시간 전까지의 누적은 반대쪽으로 둔다
    good0 = round(N0 * r0 / 100)
    ratio = 100.0 * good / n; cum = 100.0 * (good + good0) / (n + N0)
    if (ratio >= 99) == hour_met and (cum >= 99) != hour_met and abs(ratio - 99) > 0.1 and abs(cum - ratio) > 0.3: break
b0 = split(N0, good0); d = split(n, good); now = [x + y for x, y in zip(b0, d)]
s0 = random.uniform(80, 120) * N0 / 1000; s1 = s0 + random.uniform(80, 140) * n / 1000
m0 = random.randint(500000, 900000); mg0 = round(m0 * 0.999); mn = random.randint(200000, 300000); mg = round(mn * random.uniform(0.95, 0.99))
sb0 = split(m0, mg0); sd = split(mn, mg); snow = [x + y for x, y in zip(sb0, sd)]
open('/srv/lab/before.prom', 'w').write(text({'/checkout': (b0, s0), '/search': (sb0, m0 * 0.04)}, '# 1시간 전(09:00:00)에 curl -s 127.0.0.1:8000/metrics 로 저장한 출력'))
open('/var/tmp/.lab_now.prom', 'w').write(text({'/checkout': (now, s1), '/search': (snow, (m0 + mn) * 0.04)}, ''))
open('/srv/lab/exporter.py', 'w').write(base64.b64decode('EXPB64').decode())
subprocess.Popen(['python3', '/srv/lab/exporter.py'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
for i in range(50):
    try: urllib.request.urlopen('http://127.0.0.1:8000/metrics', timeout=1); break
    except Exception: time.sleep(0.1)
json.dump({'ratio': round(ratio, 2), 'state': 'met' if ratio >= 99 else 'missed'}, open('/var/tmp/.lab_answer.json', 'w'))
'''.replace('EXPB64', base64.b64encode(EXP.encode()).decode()))

# ---------- 2 여러 창 소진 속도 알림
RECORDS = {f'slo:error_ratio:rate{w}': f'sum(rate(http_requests_total{{job="checkout",code=~"5.."}}[{w}])) / sum(rate(http_requests_total{{job="checkout"}}[{w}]))'
           for w in ['5m', '30m', '1h', '6h']}
SLO_YML = '\n'.join(['groups:', '  - name: checkout-slo', '    rules:']
                    + [f'      - record: {k}\n        expr: {v}' for k, v in RECORDS.items()]
                    + ['', '  - name: checkout-slo-alerts', '    rules:', '      - alert: CheckoutErrorBudgetBurn',
                       '        # 여기를 고친다: 지금은 1시간 오류 비율 하나만 본다', '        expr: slo:error_ratio:rate1h > 0.001',
                       '        labels:', '          severity: page', '        annotations:', '          summary: 결제 API 가 오류 예산을 빠르게 쓰고 있습니다']) + '\n'
S2 = setup(r'''import json, random
slo = random.choice([99.0, 99.5, 99.9])
open('/srv/prom/rules/slo.yml', 'w').write(SLOYML)
open('/srv/lab/slo.txt', 'w').write('서비스: 결제 API (job="checkout")\nSLO: 30일 동안 요청의 %s%% 가 5xx 없이 끝난다\n' % slo)
json.dump({'budget': round(1 - slo / 100, 6), 'records': RECORDS}, open('/var/tmp/.lab_answer.json', 'w'))
'''.replace('SLOYML', repr(SLO_YML)).replace('RECORDS', repr(RECORDS)))

# ---------- 3 분당 집계로 알림이 켜지고 꺼지는 시각
S3 = setup(r'''import json, random
T = 0.0144
while True:
    n = 360; R = [random.randint(800, 1200) for _ in range(n)]
    E = [round(r * random.uniform(0.0005, 0.002)) for r in R]
    s = random.randint(120, 200); L = random.randint(15, 40)
    for i in range(s, s + L): E[i] = round(R[i] * random.uniform(0.04, 0.12))
    def win(i, w): return sum(E[i - w + 1:i + 1]) / sum(R[i - w + 1:i + 1])
    tm = ['%02d:%02d' % (9 + i // 60, i % 60) for i in range(n)]
    A, B, near = [], [], False
    for i in range(59, n):
        h, f = win(i, 60), win(i, 5)
        if abs(h - T) < 1e-9 or abs(f - T) < 1e-9: near = True
        A.append(h > T); B.append(h > T and f > T)
    if near: continue
    def eps(x): return sum(1 for k in range(len(x)) if x[k] and (k == 0 or not x[k - 1]))
    if eps(A) != 1 or eps(B) != 1 or A[-1] or B[-1] or A[0]: continue
    bs = B.index(True); be = bs + B[bs:].index(False); ast = A.index(True); ae = ast + A[ast:].index(False)
    if ae - be < 10: continue
    break
open('/srv/lab/minutes.txt', 'w').write(''.join('%s %d %d\n' % (tm[i], R[i], E[i]) for i in range(n)))
json.dump({'times': [tm[bs + 59], tm[be + 59], tm[ae + 59]]}, open('/var/tmp/.lab_answer.json', 'w'))
''')

# ---------- 4 서버별 비율 평균의 함정
SLI_YML = '''groups:
  - name: api-sli
    rules:
      # 대시보드의 '지난 1시간 가용성' 패널이 이 값을 그린다
      - record: job:availability:ratio_1h
        expr: avg(1 - (sum by (instance) (increase(http_requests_total{job="api",code=~"5.."}[1h])) / sum by (instance) (increase(http_requests_total{job="api"}[1h]))))
'''
S4 = setup(r'''import json, random
def dataset(k):
    while True:
        rows, per = [], []
        n = random.randint(3, 4); small_bad = random.random() < 0.5
        for i in range(n + 1):
            inst = '192.0.2.%d:8080' % (11 + i + 10 * k)
            small = i == n
            tot = random.uniform(2000, 6000) if small else random.uniform(150000, 400000)
            er = (random.uniform(0.08, 0.2) if small_bad else 0.0) if small else random.uniform(0.004, 0.02)
            c4 = tot * random.uniform(0.01, 0.03); c5 = tot * er; c503 = c5 * random.uniform(0.2, 0.5); c500 = c5 - c503; c2 = tot - c4 - c5
            for code, v in (('200', c2), ('404', c4), ('500', c500), ('503', c503)):
                rows.append({'l': {'job': 'api', 'instance': inst, 'code': code}, 'v': round(v, 2)})
            per.append(inst)
        T = sum(r['v'] for r in rows); X = sum(r['v'] for r in rows if r['l']['code'].startswith('5'))
        true = 1 - X / T
        avg = sum(1 - sum(r['v'] for r in rows if r['l']['instance'] == p and r['l']['code'].startswith('5')) / sum(r['v'] for r in rows if r['l']['instance'] == p) for p in per) / len(per)
        if abs(true - avg) > 0.002: return rows, true
d0, a0 = dataset(0); d1, a1 = dataset(1)
res = [{'metric': r['l'], 'value': [1765789200, '%.2f' % r['v']]} for r in d0]
random.shuffle(res)
open('/srv/lab/increase_1h.json', 'w').write(json.dumps({'status': 'success', 'data': {'resultType': 'vector', 'result': res}}) + '\n')
open('/srv/prom/rules/sli.yml', 'w').write(SLIYML)
json.dump({'pct': round(a0 * 100, 3), 'avail': [a0, a1], 'data': [d0, d1]}, open('/var/tmp/.lab_answer.json', 'w'))
'''.replace('SLIYML', repr(SLI_YML)))

# ---------- 5 30일 이동 창이 회복되는 날
S5 = setup(r'''import datetime, json, random
today = datetime.date(2026, 12, 15)
while True:
    R = [random.randint(1800000, 2300000) for _ in range(30)]
    E = [round(r * random.uniform(0.0002, 0.0005)) for r in R]
    a, b = sorted(random.sample(range(2, 27), 2))
    if b - a < 4: continue
    E[a] = round(R[a] * random.uniform(0.012, 0.03)); E[b] = round(R[b] * random.uniform(0.008, 0.02))
    fr = random.randint(1900000, 2100000); fe = round(fr * random.uniform(0.0002, 0.0004))
    used = 100.0 * sum(E) / (0.001 * sum(R))
    if not 130 < used < 320: continue
    d, prev = None, None
    for k in range(1, 31):
        rr = R[k:] + [fr] * k; ee = E[k:] + [fe] * k; x = sum(ee) / sum(rr)
        if x <= 0.001:
            d = k
            if prev is None or x > 0.001 * 0.998 or prev < 0.001 * 1.002: d = None
            break
        prev = x
    if d and d >= 3: break
days = [today - datetime.timedelta(days=29 - i) for i in range(30)]
open('/srv/lab/daily.txt', 'w').write(''.join('%s %d %d\n' % (days[i].isoformat(), R[i], E[i]) for i in range(30)))
open('/srv/lab/forecast.txt', 'w').write('앞으로 매일: 요청 %d 건, 오류 %d 건\n' % (fr, fe))
json.dump({'used': round(used, 1), 'date': (today + datetime.timedelta(days=d)).isoformat()}, open('/var/tmp/.lab_answer.json', 'w'))
''')

b = SetBuilder(1218, 'SLO 와 오류 예산 손으로: 지연 SLI, 여러 창 소진 속도 알림, 알림이 켜지고 꺼지는 때, 평균의 함정, 30일 창이 회복되는 날',
               'SLO(서비스 수준 목표)와 오류 예산을 Prometheus 쪽에서 직접 다룹니다. 진짜로 도는 exporter 의 히스토그램과 1시간 전 출력을 비교해 지연 SLI 를 구하고, '
               'SLO 값에서 임계값을 계산해 여러 창 소진 속도 알림 식을 쓰고, 분당 집계로 그 알림이 언제 켜지고 꺼지는지 따져 봅니다. '
               '서버별 비율을 평균 내는 녹화 규칙을 고치고, 큰 장애가 30일 창에서 빠져 예산이 회복되는 날을 계산합니다. '
               'Prometheus 는 이 환경에 없어서 규칙 파일과 API 출력 형식을 흉내 낸 파일을 다룹니다.',
               'linux', '관측', 145, 105, '🎯',
               [{"title": "Google SRE Workbook: Alerting on SLOs", "url": "https://sre.google/workbook/alerting-on-slos/"},
                {"title": "Prometheus 알림 규칙", "url": "https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/"},
                {"title": "Prometheus 녹화 규칙", "url": "https://prometheus.io/docs/prometheus/latest/configuration/recording_rules/"},
                {"title": "PromQL 연산자 (and, or, 집계)", "url": "https://prometheus.io/docs/prometheus/latest/querying/operators/"}], 1218)
b.use_case = 'SLO 를 숫자로 재고, 예산을 빨리 쓸 때만 사람을 깨우는 알림을 쓰고, 대시보드의 가용성 숫자가 맞는지 따질 수 있어요.'

M = 'curl -s 127.0.0.1:8000/metrics'

# 1
b.nt('지난 1시간의 지연 SLI 를 히스토그램 버킷으로 구하기',
     f'결제 API 의 SLO 는 "**`/checkout` 요청의 99% 가 0.3초 안에 끝난다**" 입니다. 지금 `{M}` 로 exporter 의 메트릭을 볼 수 있고, '
     '1시간 전에 같은 명령으로 저장해 둔 출력이 `/srv/lab/before.prom` 에 있습니다.\n\n'
     '**지난 1시간 동안**의 `/checkout` 요청 가운데 0.3초 안에 끝난 비율(%)을 구해 `/tmp/latency_sli.txt` 첫 줄에 소수 둘째 자리까지 쓰고, '
     '둘째 줄에는 목표를 지켰으면 `met`, 못 지켰으면 `missed` 를 쓰세요.\n\n'
     '- `api_request_duration_seconds_bucket{route="/checkout",le="0.3"}` 은 "0.3초 이하로 끝난 요청 수"의 **누적** 카운터이고, `_count` 는 전체 요청 수입니다.\n'
     '- 두 값 모두 exporter 가 켜진 뒤로 계속 늘어난 값입니다. 지난 1시간 치는 **지금 값 - 1시간 전 값**입니다.',
     '지금 값만으로 나누면 exporter 가 켜진 뒤 전체의 비율이 됩니다. `grep \'route="/checkout"\'` 로 두 출력에서 `le="0.3"` 줄과 `_count` 줄을 뽑아 각각 차이를 내세요.',
     f"{M} > /tmp/now.prom\n"
     "grep -h 'route=\"/checkout\"' /srv/lab/before.prom /tmp/now.prom | grep -E 'le=\"0.3\"|_count'\n"
     "awk '/route=\"\\/checkout\"/ && /le=\"0.3\"/ { g[FILENAME] = $2 }\n"
     "     /^api_request_duration_seconds_count\\{route=\"\\/checkout\"\\}/ { t[FILENAME] = $2 }\n"
     "     END { good = g[\"/tmp/now.prom\"] - g[\"/srv/lab/before.prom\"]; all = t[\"/tmp/now.prom\"] - t[\"/srv/lab/before.prom\"]\n"
     "           r = 100 * good / all; printf \"%.2f\\n%s\\n\", r, (r >= 99 ? \"met\" : \"missed\") }' /srv/lab/before.prom /tmp/now.prom > /tmp/latency_sli.txt\n"
     "cat /tmp/latency_sli.txt\n\n"
     "# PromQL 이면 sum(increase(api_request_duration_seconds_bucket{route=\"/checkout\",le=\"0.3\"}[1h])) / sum(increase(api_request_duration_seconds_count{route=\"/checkout\"}[1h])) 이다.\n"
     "# 분위수(p99)를 재서 목표와 비교하는 것보다, 기준 시간을 버킷 경계(le)로 두고 '기준 안에 끝난 비율'을 세는 쪽이 정확하고 서버끼리 더하기도 쉽다",
     S1,
     [chk('/tmp/latency_sli.txt 에 두 줄을 썼다', '[ "$(grep -c . /tmp/latency_sli.txt 2>/dev/null)" = 2 ]'),
      chk('지난 1시간의 비율이 맞다', run('latency', 'ratio')),
      chk('목표 달성 여부가 맞다', run('latency', 'state'))])

# 2
b.nt('SLO 에 맞춰 여러 창 소진 속도 알림 식 쓰기',
     '`/srv/prom/rules/slo.yml` 에는 결제 API 의 오류 비율(0~1)을 창 길이별로 계산하는 녹화 규칙 네 개(`slo:error_ratio:rate5m`, `rate30m`, `rate1h`, `rate6h`)와, '
     '1시간 오류 비율 하나만 보는 알림 `CheckoutErrorBudgetBurn` 이 있습니다. 이 서비스의 SLO 는 `/srv/lab/slo.txt` 에 있습니다.\n\n'
     '**오류 예산** = 1 - SLO (예: SLO 99.9% 면 0.001), **소진 속도** = 오류 비율 ÷ 오류 예산 입니다. 알림의 `expr` 을 고쳐 아래 둘 중 하나라도 맞으면 울리게 하세요.\n\n'
     '- **빠른 소진**: 1시간 창과 5분 창의 소진 속도가 **모두** 14.4 보다 크다 (30일 예산의 2% 를 1시간에 쓰는 속도)\n'
     '- **느린 소진**: 6시간 창과 30분 창의 소진 속도가 **모두** 6 보다 크다 (30일 예산의 5% 를 6시간에 쓰는 속도)\n\n'
     '식은 녹화 규칙 이름, 숫자, `>`, `*`, `/`, 괄호, `and`, `or` 로 한 줄에 씁니다. 녹화 규칙과 `labels` 는 그대로 둡니다. '
     '채점은 네 창의 값을 여러 가지로 바꿔 가며 식을 계산해 봅니다.',
     '녹화 규칙은 소진 속도가 아니라 **오류 비율**이니, 비교할 숫자는 "소진 속도 × 오류 예산" 입니다. `and` 는 `or` 보다 먼저 묶이지만 괄호로 두 조건을 감싸 두면 읽기 쉽습니다.',
     "cat /srv/lab/slo.txt /srv/prom/rules/slo.yml\n"
     "# 예산 = 1 - SLO. 임계 오류 비율 = 14.4 × 예산, 6 × 예산\n"
     "B=$(awk '/^SLO/ { v = $0; sub(/.*요청의 /, \"\", v); sub(/%.*/, \"\", v); printf \"%.6f\", 1 - v / 100 }' /srv/lab/slo.txt)\n"
     "F=$(awk -v b=$B 'BEGIN { printf \"%g\", 14.4 * b }'); S=$(awk -v b=$B 'BEGIN { printf \"%g\", 6 * b }')\n"
     "echo \"예산 $B, 빠른 소진 $F, 느린 소진 $S\"\n"
     "sed -i \"s|^        expr: slo:error_ratio:rate1h > 0.001|        expr: (slo:error_ratio:rate1h > $F and slo:error_ratio:rate5m > $F) or (slo:error_ratio:rate6h > $S and slo:error_ratio:rate30m > $S)|\" /srv/prom/rules/slo.yml\n"
     "grep -A1 'alert:' /srv/prom/rules/slo.yml\n\n"
     "# 긴 창(1h, 6h)은 '정말 예산을 많이 썼나', 짧은 창(5m, 30m)은 '지금도 그러고 있나'를 본다. 긴 창 하나만 쓰면 장애가 끝난 뒤에도 한참 울린다(다음 문제).\n"
     "# 실제로는 promtool check rules /srv/prom/rules/slo.yml 로 문법을 확인하고, 느린 소진은 page 대신 ticket 으로 보내기도 한다",
     S2,
     [chk('규칙 파일을 읽을 수 있고 알림 식이 비교식이다', run('burn', 'parse')),
      chk('빠른 소진(1시간·5분)일 때 맞게 울린다', run('burn', 'fast')),
      chk('느린 소진(6시간·30분)일 때 맞게 울린다', run('burn', 'slow')),
      chk('네 창의 값이 섞인 모든 경우에 맞다', run('burn', 'all'))])

# 3
b.nt('분당 집계로 소진 속도 알림이 켜지고 꺼지는 시각 찾기',
     '`/srv/lab/minutes.txt` 는 09:00 부터 6시간 동안 결제 API 의 분당 집계입니다. 한 줄이 1분이고 모양은 `시각 요청수 오류수` 입니다(예: `11:23 1034 2`). 중간에 장애가 한 번 있었습니다.\n\n'
     'SLO 는 99.9%(예산 0.001)이고, 두 알림을 비교하려 합니다. 어느 분의 **1시간 창**은 그 분을 포함한 마지막 60줄, **5분 창**은 마지막 5줄이고, 창의 오류 비율 = 창 안의 오류 합 ÷ 요청 합 입니다. '
     '창이 60줄이 처음 차는 09:59 부터 봅니다.\n\n'
     '- **알림 A**: 1시간 창의 오류 비율이 0.0144(소진 속도 14.4)보다 크다\n'
     '- **알림 B**: 1시간 창과 5분 창이 **모두** 0.0144 보다 크다\n\n'
     '`/tmp/alert_times.txt` 에 세 줄로 쓰세요: 1) 알림 B 가 처음 울린 분, 2) 그 뒤 알림 B 가 처음으로 울리지 않은 분, 3) 알림 A 가 울리다가 처음으로 울리지 않은 분. 시각은 `HH:MM` 모양입니다.',
     'awk 로 모든 줄을 배열에 담아 두고 END 에서 60번째 줄부터 창 합계를 다시 계산하세요. "울리는 중인가" 를 분마다 구해 앞 분과 달라지는 곳을 찾으면 됩니다.',
     "awk '{ t[NR] = $1; r[NR] = $2; e[NR] = $3 }\n"
     "  END { for (i = 60; i <= NR; i++) {\n"
     "          R = 0; E = 0; for (k = i - 59; k <= i; k++) { R += r[k]; E += e[k] }; h = E / R\n"
     "          R = 0; E = 0; for (k = i - 4; k <= i; k++) { R += r[k]; E += e[k] }; f = E / R\n"
     "          a = (h > 0.0144); bb = (a && f > 0.0144)\n"
     "          if (bb && bs == \"\") bs = t[i]\n"
     "          if (bs != \"\" && !bb && be == \"\") be = t[i]\n"
     "          if (a) seen = 1\n"
     "          if (seen && !a && ae == \"\") ae = t[i] }\n"
     "        print bs; print be; print ae }' /srv/lab/minutes.txt > /tmp/alert_times.txt\n"
     "cat /tmp/alert_times.txt\n\n"
     "# 1시간 창은 장애가 끝난 뒤에도 나쁜 분들을 한 시간 가까이 품고 있어 A 는 한참 더 울린다. 5분 창을 함께 보면 장애가 끝나고 몇 분 안에 B 가 꺼진다.\n"
     "# 켜지는 시각은 두 알림이 거의 같다. 짧은 창은 '빨리 켜기' 보다 '빨리 끄기' 를 위해 붙인다",
     S3,
     [chk('/tmp/alert_times.txt 에 세 줄을 썼다', '[ "$(grep -c . /tmp/alert_times.txt 2>/dev/null)" = 3 ]'),
      chk('알림 B 가 켜진 시각이 맞다', run('times', 'start')),
      chk('알림 B 가 꺼진 시각이 맞다', run('times', 'end')),
      chk('알림 A 가 꺼진 시각이 맞다', run('times', 'long'))])

# 4
b.nt('서버별 가용성을 평균 내는 녹화 규칙 고치기',
     '대시보드의 "지난 1시간 가용성" 이 `/srv/prom/rules/sli.yml` 의 녹화 규칙 `job:availability:ratio_1h` 로 그려지는데, 체감과 다르다는 말이 나왔습니다. '
     '`/srv/lab/increase_1h.json` 은 Prometheus API 로 `sum by (job, instance, code) (increase(http_requests_total{job="api"}[1h]))` 를 조회한 결과입니다(서버·상태 코드별 지난 1시간 요청 수).\n\n'
     '1. 이 결과로 **서비스 전체** 가용성(5xx 가 아닌 요청 ÷ 전체 요청, %)을 구해 `/tmp/availability.txt` 에 소수 셋째 자리까지 쓰세요. 4xx 는 성공으로 칩니다.\n'
     '2. 녹화 규칙의 `expr` 을 고쳐 1번과 같은 값(0~1 비율)이 나오게 하세요. 결과는 시계열 하나여야 합니다. 채점은 작은 PromQL 계산기로 이 데이터와 **다른 데이터**에 식을 돌려 봅니다.',
     '지금 식은 서버마다 비율을 낸 뒤 평균합니다. 요청이 아주 적은 서버도 큰 서버와 같은 무게를 받습니다. 요청 수를 먼저 모두 더한 뒤 나누세요. '
     'JSON 은 `python3 -c \'import json; ...\'` 로 읽거나, `grep -o` 로 `"code": "5..."` 와 값만 뽑아도 됩니다.',
     "python3 -c '\n"
     "import json\n"
     "r = json.load(open(\"/srv/lab/increase_1h.json\"))[\"data\"][\"result\"]\n"
     "tot = sum(float(x[\"value\"][1]) for x in r)\n"
     "bad = sum(float(x[\"value\"][1]) for x in r if x[\"metric\"][\"code\"].startswith(\"5\"))\n"
     "print(\"%.3f\" % (100 * (1 - bad / tot)))' > /tmp/availability.txt\n"
     "cat /tmp/availability.txt\n"
     "sed -i 's|^        expr: .*|        expr: 1 - (sum(increase(http_requests_total{job=\"api\",code=~\"5..\"}[1h])) / sum(increase(http_requests_total{job=\"api\"}[1h])))|' /srv/prom/rules/sli.yml\n"
     "cat /srv/prom/rules/sli.yml\n\n"
     "# 비율의 평균은 서버마다 요청 수가 다르면 전체 비율과 다르다. 카나리처럼 요청이 적은 서버가 0% 나 20% 를 내면 평균이 크게 흔들린다.\n"
     "# SLI 는 '좋은 사건 수 합 ÷ 전체 사건 수 합' 으로 계산하고, 서버별로 보고 싶으면 sum by (instance) 로 나눈 값을 따로 둔다",
     S4,
     [chk('/tmp/availability.txt 의 값이 서비스 전체 가용성이다', run('avail', 'number')),
      chk('녹화 규칙이 전체 요청으로 가용성을 계산한다', run('avail', 'rule'))])

# 5
b.nt('큰 장애가 30일 창에서 빠져 예산이 회복되는 날 찾기',
     'SLO 가 "**최근 30일** 동안 요청의 99.9% 가 오류 없이" 인 서비스입니다. `/srv/lab/daily.txt` 는 오늘(2026-12-15)을 포함한 최근 30일의 하루 집계(`날짜 요청수 오류수`)이고, '
     '앞으로의 예상치는 `/srv/lab/forecast.txt` 에 있습니다. 이번 달 장애 때문에 예산을 이미 넘겨 써서 새 기능 배포가 멈춰 있습니다.\n\n'
     '`/tmp/recover.txt` 에 두 줄로 쓰세요.\n\n'
     '1. 오늘까지 30일 창에서 **쓴 예산의 비율(%)** = 오류 합 ÷ (요청 합 × 0.001) × 100, 소수 첫째 자리까지\n'
     '2. 앞으로 예상치대로 간다면, 30일 창(그날 포함 30일)의 오류 비율이 **처음으로 0.001 이하**가 되는 날짜 (`YYYY-MM-DD`)\n\n'
     '창은 하루씩 밀립니다. 내일의 창은 가장 오래된 하루(2026-11-16)가 빠지고 내일 하루가 들어옵니다.',
     'k 일 뒤의 창은 daily.txt 의 k+1 번째 줄부터 끝까지와 예상치 k 일로 이루어집니다. k 를 1 부터 늘려 가며 계산하세요. 날짜는 `date -d "2026-12-15 + 3 day" +%F` 처럼 구합니다.',
     "cat /srv/lab/forecast.txt\n"
     "FR=$(awk '{ print $4 }' /srv/lab/forecast.txt); FE=$(awk '{ print $7 }' /srv/lab/forecast.txt)\n"
     "awk '{ R += $2; E += $3 } END { printf \"%.1f\\n\", 100 * E / (R * 0.001) }' /srv/lab/daily.txt > /tmp/recover.txt\n"
     "K=$(awk -v fr=$FR -v fe=$FE '{ r[NR] = $2; e[NR] = $3 }\n"
     "  END { for (k = 1; k <= 30; k++) { R = fr * k; E = fe * k; for (i = k + 1; i <= 30; i++) { R += r[i]; E += e[i] }\n"
     "          if (E / R <= 0.001) { print k; exit } } }' /srv/lab/daily.txt)\n"
     "date -d \"2026-12-15 + $K day\" +%F >> /tmp/recover.txt\n"
     "cat /tmp/recover.txt\n\n"
     "# 이동 창에서는 큰 장애 하나가 30일 동안 창에 남아 예산을 묶어 둔다. 하루 오류를 조금 줄여도 회복 날은 거의 바뀌지 않고, 장애 날이 창에서 빠지는 날이 결정한다.\n"
     "# 그래서 예산 정책(배포 동결 등)은 '언제 풀리는지'를 함께 계산해 알려 준다",
     S5,
     [chk('/tmp/recover.txt 에 두 줄을 썼다', '[ "$(grep -c . /tmp/recover.txt 2>/dev/null)" = 2 ]'),
      chk('쓴 예산의 비율이 맞다', run('window', 'used')),
      chk('회복되는 날짜가 맞다', run('window', 'date'))])

b.choice('소진 속도가 3 으로 이어지면',
         'SLO 가 "30일 동안 요청의 99.9% 성공" 인 서비스의 오류 비율이 0.3% 로 계속됩니다(소진 속도 3). 30일 치 오류 예산을 처음부터 다 쓰는 데 얼마나 걸리나요?',
         '소진 속도 1 은 예산을 창 길이(30일)에 딱 맞춰 쓰는 속도입니다.',
         ['10일', '3일', '30일', '90일'], 0,
         '소진 속도는 "예산을 창 길이에 딱 맞게 쓰는 속도의 몇 배인가" 입니다. 소진 속도 1 이면 30일에 예산을 다 쓰고, 3 이면 30 ÷ 3 = 10일에 다 씁니다. '
         '14.4 는 30일(720시간) 예산의 2% 를 1시간에 쓰는 속도(720 × 0.02 = 14.4)라서, 이 속도면 약 50시간 만에 예산이 바닥납니다. '
         '그래서 큰 소진 속도는 사람을 바로 깨우고, 작은 소진 속도는 긴 창으로 오래 지켜본 뒤 티켓으로 처리합니다.')

b.fill('1시간 창 오류 비율을 구하는 PromQL',
       '결제 API 의 지난 1시간 오류 비율(5xx ÷ 전체)을 구하는 녹화 규칙 식입니다. 빈칸을 고르세요.',
       '서버 오류만 고르는 정규식과, 카운터를 초당 증가량으로 바꾸는 함수를 생각해 보세요.',
       'sum(rate(http_requests_total{job="checkout",code=~"{0}"}[1h])) / sum({1}(http_requests_total{job="checkout"}[1h]))',
       ['5..', '4..', 'rate', 'irate', 'avg', '2..'], [0, 2],
       '`code=~"5.."` 는 5 로 시작하는 세 자리 상태 코드(서버 오류)만 고릅니다. 4xx 는 보통 사용자 쪽 잘못이라 SLO 오류에서 뺍니다. '
       '분자와 분모를 같은 함수(`rate`)와 같은 창(`[1h]`)으로 계산해야 비율이 맞습니다. `irate` 는 창 안의 마지막 두 샘플만 보므로 1시간 창의 평균 비율이 되지 않습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''grep /checkout /srv/lab/before.prom | grep -E '"0.3"|_count'                          # 218197 , 218832
curl -s 127.0.0.1:8000/metrics | grep /checkout | grep -E '"0.3"|_count'              # 258799 , 260410

# 0.3초 안에 끝난 수가 늘어난 만큼 / 전체가 늘어난 만큼
python3 -c 'print(100 * (258799 - 218197) / (260410 - 218832))'
printf '97.65\\nmissed\\n' > /tmp/latency_sli.txt

# PromQL 이면 sum(increase(api_request_duration_seconds_bucket{route="/checkout",le="0.3"}[1h])) / sum(increase(api_request_duration_seconds_count{route="/checkout"}[1h])) 이다.
# 분위수(p99)를 재서 목표와 비교하는 것보다, 기준 시간을 버킷 경계(le)로 두고 '기준 안에 끝난 비율'을 세는 쪽이 정확하고 서버끼리 더하기도 쉽다''',
    2: EX + '''# 예산 = 1 - 99.5/100 = 0.005.  오류 비율로 바꾸면 빠른 소진 14.4 × 0.005 = 0.072, 느린 소진 6 × 0.005 = 0.03
cat /srv/lab/slo.txt

```edit /srv/prom/rules/slo.yml
         # 여기를 고친다: 지금은 1시간 오류 비율 하나만 본다
-        expr: slo:error_ratio:rate1h > 0.001
+        expr: (slo:error_ratio:rate1h > 0.072 and slo:error_ratio:rate5m > 0.072) or (slo:error_ratio:rate6h > 0.03 and slo:error_ratio:rate30m > 0.03)
         labels:
```

# 긴 창(1h, 6h)은 '정말 예산을 많이 썼나', 짧은 창(5m, 30m)은 '지금도 그러고 있나'를 본다. 긴 창 하나만 쓰면 장애가 끝난 뒤에도 한참 울린다(다음 문제).
# 실제로는 promtool check rules /srv/prom/rules/slo.yml 로 문법을 확인하고, 느린 소진은 page 대신 ticket 으로 보내기도 한다''',
    3: EX + '''cd /srv/lab
# 앞에서 $1 줄 가운데 마지막 $2 줄의 오류 비율
rate() { head -n $1 minutes.txt | tail -n $2 | awk '{r += $2; e += $3} END {print e / r}'; }

# 60번째 줄(09:59)부터 분마다 "시각 1시간창 5분창" 을 적는다
for i in $(seq 60 360); do
  echo "$(sed -n "${i}p" minutes.txt | cut -d' ' -f1) $(rate $i 60) $(rate $i 5)"
done > /tmp/windows.txt

awk '$2 > 0.0144 && $3 > 0.0144' /tmp/windows.txt     # 알림 B 가 울린 분들: 첫 줄이 1), 마지막 줄의 다음 분이 2)
awk '$2 > 0.0144' /tmp/windows.txt | tail -n 1        # 알림 A 가 울린 마지막 분: 그다음 분이 3)

cat > /tmp/alert_times.txt <<'EOF'
11:13
11:25
12:12
EOF

# 1시간 창은 장애가 끝난 뒤에도 나쁜 분들을 한 시간 가까이 품고 있어 A 는 한참 더 울린다. 5분 창을 함께 보면 장애가 끝나고 몇 분 안에 B 가 꺼진다.
# 켜지는 시각은 두 알림이 거의 같다. 짧은 창은 '빨리 켜기' 보다 '빨리 끄기' 를 위해 붙인다''',
    4: '''# code 와 값만 뽑아 본다. 따옴표로 나누면 4번째가 코드, 끝에서 두 번째가 요청 수다
grep -o '"code": "[^]]*' /srv/lab/increase_1h.json
grep -o '"code": "[^]]*' /srv/lab/increase_1h.json | awk -F'"' '
  {all += $(NF-1)}
  $4 >= 500 {bad += $(NF-1)}
  END {printf "%.3f\\n", 100 * (1 - bad / all)}' > /tmp/availability.txt
cat /tmp/availability.txt

# 서버별 비율을 평균 내지 말고, 모두 더한 뒤 한 번만 나눈다
```edit /srv/prom/rules/sli.yml
       - record: job:availability:ratio_1h
-        expr: avg(1 - (sum by (instance) (increase(http_requests_total{job="api",code=~"5.."}[1h])) / sum by (instance) (increase(http_requests_total{job="api"}[1h]))))
+        expr: 1 - sum(increase(http_requests_total{job="api",code=~"5.."}[1h])) / sum(increase(http_requests_total{job="api"}[1h]))
```

# 비율의 평균은 서버마다 요청 수가 다르면 전체 비율과 다르다. 카나리처럼 요청이 적은 서버가 0% 나 20% 를 내면 평균이 크게 흔들린다.
# SLI 는 '좋은 사건 수 합 ÷ 전체 사건 수 합' 으로 계산하고, 서버별로 보고 싶으면 sum by (instance) 로 나눈 값을 따로 둔다''',
    5: EX + '''cd /srv/lab
cat forecast.txt
sort -k3 -n daily.txt | tail -n 3          # 오류가 유난히 많은 날(장애)이 언제 창에서 빠지는지가 관건이다

# 쓴 예산의 비율
awk '{r += $2; e += $3} END {print 100 * e / (r * 0.001)}' daily.txt

# k 일 뒤의 창 = 지금 기록의 마지막 (30 - k)일 + 예상치 k 일. 날마다 오류 비율을 구한다
for k in $(seq 1 30); do
  { tail -n $((30 - k)) daily.txt; for j in $(seq $k); do echo "예상 2059889 412"; done; } |
    awk -v d=$(date -d "2026-12-15 + $k day" +%F) '{r += $2; e += $3} END {print d, e / r}'
done

# 처음으로 0.001 이하가 된 날짜를 적는다
cat > /tmp/recover.txt <<'EOF'
148.0
2026-12-25
EOF

# 이동 창에서는 큰 장애 하나가 30일 동안 창에 남아 예산을 묶어 둔다. 하루 오류를 조금 줄여도 회복 날은 거의 바뀌지 않고, 장애 날이 창에서 빠지는 날이 결정한다.
# 그래서 예산 정책(배포 동결 등)은 '언제 풀리는지'를 함께 계산해 알려 준다''',
})

if __name__ == '__main__':
    preview(b)
