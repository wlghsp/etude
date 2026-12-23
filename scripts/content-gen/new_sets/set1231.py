import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from set1216 import YAML_PY  # 실습 채점용 작은 YAML 읽개(PyYAML 이 이미지에 없다)
# 세트 1231: 관측 단원 144(관측 기초) 실습 — 분산 추적 두 번째. 1215 뒤에 둔다.
# 근거: gap_middleware.md D8 '분산 추적 개념·OTel'(샘플링, OTel 계측 개념) 이 얕음. 1215 가 trace/span·끊긴 전파·임계 경로를 다뤘고, 샘플링과 OTel 설정은 아직 없다.
# 샌드박스 linux(python3·curl·awk). 1번은 진짜로 도는 작은 서비스에 traceparent 를 실어 보내고, 나머지는 trace 출력·OTel Collector 설정 형식을 흉내 낸 파일을 읽고 고친다.
#   4번 채점은 설정을 YAML 로 읽어 tail_sampling 정책을 trace 목록에 실제로 적용해 본다.
# 비교한 세트: 1215:4(traceparent 를 넘기지 않는 서비스 찾기 — 여기서는 다른 도구가 보여 준 10진수·대문자 id 를 traceparent 로 바꾸고 sampled 표시를 다룬다),
#   1215:5(병렬 호출의 임계 경로), 1119:1(시스템 설계 — span 자기 시간), 1160:10(알고리즘 — 호출 추적의 가장 깊은 경로),
#   832:6(traceparent 헤더 이름 퀴즈), 57(관측 개념 퀴즈), 1217:1·90:8(메트릭 카디널리티 — 여기서는 span 이름).
#   겹치지 않게: 이미 시작된 trace 에 이어 붙이기(id 형식 바꾸기·sampled), 재시도로 복구된 오류를 빼고 오류가 처음 난 span 찾기,
#   머리 샘플링 비율로 실제 요청 수 추정하기, 꼬리 샘플링 정책과 파이프라인 고치기, span 이름의 id 를 경로 틀로 바꾸기.
# 값은 실행마다 무작위이고 정답은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다). 채점은 dash 에서 python3 로 돈다.


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


CHK = r'''import json, os, re, sys
exec(open('/var/tmp/.lab_yaml.py').read())
def fail(msg): print(msg); sys.exit(1)
def ans(): return json.load(open('/var/tmp/.lab_answer.json'))
def lines(path):
    if not os.path.exists(path): fail(path + ' 이 없습니다')
    return [l.strip() for l in open(path) if l.strip()]
def yload(path):
    if not os.path.exists(path): fail(path + ' 이 없습니다')
    try: return load(open(path).read())
    except YErr as e: fail(path + ' 을 YAML 로 읽지 못했습니다: ' + str(e))
def t_exact(path):
    v = lines(path)
    if len(v) != 1 or v[0].split() != ans()['answer'].split(): fail('값이 다릅니다')

# ---------- 1 이어 붙이기
def t_join(mode):
    # spans.log 가 아니라 서비스가 실제로 받은 헤더(메모리에 둔 것)를 HTTP 로 묻는다
    import urllib.request
    a = ans()
    try: seen = json.loads(urllib.request.urlopen('http://127.0.0.1:9100/_lab/seen', timeout=3).read())
    except Exception: fail('inventory 서비스(127.0.0.1:9100)에 물어보지 못했습니다. 서비스가 떠 있어야 합니다')
    hit = [o for o in seen if isinstance(o, dict) and o.get('service') == 'inventory' and o.get('trace') == a['trace'] and re.fullmatch(r'[0-9a-f]{16}', str(o.get('span')))]
    if not hit: fail('inventory 가 그 trace id 로 남긴 span 이 없습니다')
    if mode == 'parent' and not any(o.get('parent') == a['parent'] and o.get('got_header') == '00-%s-%s-01' % (a['trace'], a['parent']) for o in hit): fail('그 trace 에 span 은 있지만 상위 span 이 티켓의 span 이 아닙니다')

# ---------- 4 꼬리 샘플링
def t_tail(mode):
    cfg = yload('/etc/otelcol/config.yaml'); a = ans()
    try:
        ts = cfg['processors']['tail_sampling']; pl = cfg['service']['pipelines']['traces']
    except (KeyError, TypeError): fail('processors.tail_sampling 이나 service.pipelines.traces 가 없습니다')
    if mode == 'pipeline':
        pr = pl.get('processors') or []
        if 'tail_sampling' not in pr: fail('traces 파이프라인의 processors 에 tail_sampling 이 없습니다 (정의만 하고 쓰지 않는 상태)')
        if 'batch' not in pr or pr.index('tail_sampling') > pr.index('batch'): fail('tail_sampling 은 batch 보다 앞에 둡니다')
        if pl.get('receivers') != ['otlp'] or pl.get('exporters') != ['otlp']: fail('receivers·exporters 가 바뀌었습니다')
        return
    ps = ts.get('policies') if isinstance(ts, dict) else None
    if not isinstance(ps, list) or not ps: fail('policies 목록이 없습니다')
    def keep(err, dur):
        for p in ps:
            if not isinstance(p, dict): fail('정책 하나는 매핑입니다')
            t = p.get('type'); c = p.get(t) if isinstance(p.get(t), dict) else {}
            if t == 'status_code':
                codes = c.get('status_codes') or []
                if ('ERROR' if err else 'UNSET') in codes or (not err and 'OK' in codes): return True
            elif t == 'latency':
                if not isinstance(c.get('threshold_ms'), int): fail('latency 정책의 threshold_ms 는 정수(ms)입니다')
                if dur >= c['threshold_ms']: return True
            elif t == 'probabilistic':
                pass
            else: fail('이 실습에서 쓰지 않는 정책 종류입니다: ' + str(t))
        return False
    probs = [p for p in ps if isinstance(p, dict) and p.get('type') == 'probabilistic']
    if mode == 'rest':
        if len(probs) != 1 or not isinstance(probs[0].get('probabilistic'), dict) or probs[0]['probabilistic'].get('sampling_percentage') != 10: fail('나머지를 10% 남기는 probabilistic 정책이 하나 있어야 합니다')
        return
    T = a['threshold']
    for err, dur in a['traces']:
        k = keep(err, dur)
        if mode == 'error':
            if err and not k: fail('오류가 난 trace 가 남지 않습니다')
            if not err and dur < T and k: fail('오류도 없고 빠른 trace 가 모두 남습니다 (status_codes 를 확인하세요)')
        elif mode == 'slow':
            if not err and dur >= T and not k: fail('%d ms 걸린 trace 가 남지 않습니다' % dur)
            if not err and dur < T and k: fail('%d ms 걸린 trace 까지 남습니다' % dur)
    if mode == 'count':
        v = lines('/tmp/kept.txt')
        if len(v) != 1 or v[0] != str(a['kept']): fail('반드시 남는 trace 수가 다릅니다')

# ---------- 5 span 이름
def t_names(mode):
    v = lines('/tmp/span_routes.txt'); want = ans()['routes']
    got = [' '.join(x.split()) for x in v]
    if len(got) != len(set(got)): fail('같은 줄이 두 번 있습니다')
    if mode == 'count':
        if len(got) != len(want): fail('정리한 이름의 개수가 맞지 않습니다')
    elif set(got) != set(want): fail('정리한 이름 목록이 다릅니다')

if __name__ == '__main__':
    t = sys.argv[1]; m = sys.argv[2] if len(sys.argv) > 2 else ''
    {'exact': t_exact, 'join': t_join, 'tail': t_tail, 'names': t_names}[t](m)
'''

PREP = ("cd /; pkill -f '^python3 /srv/lab/' 2>/dev/null; rm -rf /srv/lab /etc/otelcol /tmp/*.txt /var/tmp/.lab_*; mkdir -p /srv/lab; "
        + put('/var/tmp/.lab_yaml.py', YAML_PY) + ' && ' + put('/var/tmp/.lab_chk.py', CHK))


def setup(py):
    return PREP + ' && ' + put('/var/tmp/.s.py', py) + ' && python3 /var/tmp/.s.py; rc=$?; rm -f /var/tmp/.s.py; exit $rc'


def run(task, mode=''):
    return f'python3 /var/tmp/.lab_chk.py {task} {mode}'.strip()


# ---------- 1 이미 시작된 trace 에 이어 붙이기 (진짜 서비스)
SVC = r'''import json, os, re, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
lock = threading.Lock(); seen = []
TP = re.compile(r'^00-([0-9a-f]{32})-([0-9a-f]{16})-([0-9a-f]{2})$')
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path == '/_lab/seen':  # 채점용: 받은 헤더로 남긴 span 목록
            with lock: b = json.dumps(seen).encode()
            self.send_response(200); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b); return
        if not self.path.startswith('/reserve'):
            self.send_response(404); self.end_headers(); return
        h = (self.headers.get('traceparent') or '').strip(); m = TP.match(h); span = os.urandom(8).hex()
        if m and m.group(1) != '0' * 32 and m.group(2) != '0' * 16:
            trace, parent, sampled = m.group(1), m.group(2), int(m.group(3), 16) & 1 == 1
        else:  # 없거나 형식이 틀리면 버리고 새 trace 를 시작한다 (이 서비스는 새 trace 를 모두 남긴다)
            trace, parent, sampled = os.urandom(16).hex(), '', True
        if sampled:
            o = {'trace': trace, 'span': span, 'parent': parent, 'service': 'inventory', 'name': 'GET /reserve', 'got_header': h}
            with lock, open('/srv/lab/spans.log', 'a') as f:
                seen.append(o); f.write(json.dumps(o) + '\n')
        b = b'reserved\n'
        self.send_response(200); self.send_header('traceparent', '00-%s-%s-%s' % (trace, span, '01' if sampled else '00'))
        self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
ThreadingHTTPServer(('127.0.0.1', 9100), H).serve_forever()
'''
S1 = setup(r'''import base64, json, os, random, subprocess, time, urllib.request
trace = os.urandom(16).hex()
while True:
    p = random.randint(2 ** 52, 2 ** 60 - 1)  # 16진수로 15자리 이하라 앞에 0 을 채워야 16자리가 된다
    if len('%x' % p) < 16 and any(c in '%x' % p for c in 'abcdef'): break
open('/srv/lab/ticket.txt', 'w').write(
    '[재현 요청] 결제 화면에서 재고 예약이 가끔 실패합니다.\n'
    '같은 요청 흐름 안에서 보이도록, 원래 trace 의 checkout span 아래에 재고 서비스(inventory, 127.0.0.1:9100, GET /reserve) 호출을 하나 붙여 주세요.\n\n'
    '- trace id (APM 화면에서 복사): %s\n'
    '- checkout span id (checkout 로그의 span_id, 10진수): %d\n' % (trace.upper(), p))
open('/srv/lab/inventory.py', 'w').write(base64.b64decode('SVCB64').decode())
subprocess.Popen(['python3', '/srv/lab/inventory.py'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
for i in range(50):
    try: urllib.request.urlopen('http://127.0.0.1:9100/reserve', timeout=1); break
    except Exception: time.sleep(0.1)
json.dump({'trace': trace, 'parent': '%016x' % p}, open('/var/tmp/.lab_answer.json', 'w'))
'''.replace('SVCB64', base64.b64encode(SVC.encode()).decode()))

# ---------- 2 오류가 처음 난 span
S2 = setup(r'''import json, os, random
def sp(): return os.urandom(8).hex()
bank = random.choice(['card-gateway', 'bank-api', 'card-network']); adapter = random.choice(['bank-adapter', 'psp-adapter'])
fraud = random.choice(['fraud-check', 'risk-score']); cache = random.choice(['pricing-cache', 'price-cache']); rates = random.choice(['rates-db', 'price-db'])
extra = random.choice(['coupon', 'points', 'tax'])
deep = random.random() < 0.5  # payment 와 맨 아래 사이에 adapter 를 한 단계 끼우는지
rows = []
def add(parent, service, name, start, dur, err, msg=''):
    s = sp(); rows.append(dict(span=s, parent=parent, service=service, name=name, start_ms=start, dur_ms=dur, status='ERROR' if err else 'OK', **({'status_message': msg} if msg else {}))); return s
total = random.randint(2400, 3200)
g = add('', 'gateway', 'POST /checkout', 0, total, True, 'upstream returned 500')
c = add(g, 'checkout', 'place_order', 4, total - 10, True, 'payment failed')
t = 12
p1 = add(c, 'pricing', 'GET /price', t, 1000, True, 'deadline exceeded')  # 재시도로 복구된 오류
x = add(p1, cache, 'GET', t + 3, 990, True, 'timeout')
add(x, rates, 'SELECT', t + 6, 980, True, 'lock wait timeout')
t += 1000
add(c, 'pricing', 'GET /price', t + 5, random.randint(30, 80), False)
t += 100
add(c, 'inventory', 'POST /reserve', t, random.randint(40, 120), False)
t += 130
pay = add(c, 'payment', 'POST /charge', t, total - t - 30, True, 'charge failed')
add(pay, fraud, 'POST /score', t + 4, random.randint(30, 90), False)
if random.random() < 0.5: add(pay, extra, 'GET', t + 100, random.randint(10, 40), False)
if deep:
    ad = add(pay, adapter, 'POST /authorize', t + 150, total - t - 200, True, 'upstream error')
    ls = t + 155; leaf = add(ad, bank, 'POST /v1/auth', ls, total - t - 210, True, 'card network timeout')
else:
    ls = t + 150; leaf = add(pay, bank, 'POST /v1/auth', ls, total - t - 200, True, 'card network timeout')
add(leaf, 'dns', 'lookup', ls + 2, 2, False)
tid = os.urandom(16).hex()
random.shuffle(rows)
open('/srv/lab/trace_err.jsonl', 'w').write(''.join(json.dumps(dict({'trace': tid}, **r)) + '\n' for r in rows))
json.dump({'answer': bank}, open('/var/tmp/.lab_answer.json', 'w'))
''')

# ---------- 3 머리 샘플링 비율로 실제 요청 수 추정
S3 = setup(r'''import json, os, random
while True:
    rows = []
    cut = random.randint(20, 40)  # 10:cut 에 /search 의 비율을 바꿨다
    plan = {'/checkout': [(1.0, random.randint(300, 600))], '/cart': [(0.25, random.randint(120, 260))], '/product': [(0.5, random.randint(250, 500))],
            '/search': [(0.1, random.randint(40, 110)), (0.05, random.randint(20, 70))]}
    est = {r: sum(n / p for p, n in v) for r, v in plan.items()}
    kept = {r: sum(n for p, n in v) for r, v in plan.items()}
    naive = {r: sum(n for p, n in v) / v[0][0] for r, v in plan.items()}
    best = max(est, key=est.get); second = sorted(est.values())[-2]
    if best == '/search' and max(kept, key=kept.get) != best and est[best] - second > 30 and abs(naive['/search'] - est['/search']) > 50: break
for r, v in plan.items():
    for k, (p, n) in enumerate(v):
        for i in range(n):
            m = random.randint(cut, 59) if (r == '/search' and k == 1) else random.randint(0, cut - 1) if r == '/search' else random.randint(0, 59)
            rows.append({'trace': os.urandom(16).hex(), 'span': os.urandom(8).hex(), 'parent': '', 'service': 'web', 'name': 'GET ' + r,
                         'ts': '2026-12-15T10:%02d:%02d.%03dZ' % (m, random.randint(0, 59), random.randint(0, 999)),
                         'attributes': {'http.route': r, 'http.status_code': random.choice([200] * 20 + [500]), 'sampler.ratio': p}})
rows.sort(key=lambda x: x['ts'])
open('/srv/lab/roots.jsonl', 'w').write(''.join(json.dumps(x) + '\n' for x in rows))
json.dump({'answer': '%s %d' % (best, round(est[best]))}, open('/var/tmp/.lab_answer.json', 'w'))
''')

# ---------- 4 꼬리 샘플링 정책과 파이프라인
OTEL = """receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317

processors:
  batch: {}
  tail_sampling:
    decision_wait: 10s
    policies:
      - name: errors
        type: status_code
        status_code:
          status_codes: [OK]
      - name: slow
        type: latency
        latency:
          threshold_ms: 15000
      - name: some-of-the-rest
        type: probabilistic
        probabilistic:
          sampling_percentage: 100

exporters:
  otlp:
    endpoint: tempo.example.com:4317

service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [batch]
      exporters: [otlp]
"""
S4 = setup(r'''import json, os, random
T = random.choice([800, 1200, 1500, 2000])
os.makedirs('/etc/otelcol', exist_ok=True)
open('/etc/otelcol/config.yaml', 'w').write(CFG)
open('/srv/lab/policy.txt', 'w').write('trace 보관 정책\n- 오류(ERROR) span 이 하나라도 있는 trace 는 모두 남긴다\n- 처음부터 끝까지 %d ms 이상 걸린 trace 는 모두 남긴다\n- 그 밖의 trace 는 10%% 만 남긴다\n' % T)
def mk(n):
    out = []
    for i in range(n):
        err = random.random() < 0.08; d = random.choice([random.randint(20, T - 1), random.randint(20, T - 1), random.randint(T + 1, 3 * T)])
        if random.random() < 0.15: d = T + random.choice([-1, 1]) * random.randint(1, 30)
        out.append([err, d])
    return out
last = mk(random.randint(400, 600))
open('/srv/lab/last_hour.txt', 'w').write('# 지난 1시간 trace 요약: trace_id 걸린시간ms 오류span수\n' + ''.join('%s %d %d\n' % (os.urandom(16).hex(), d, random.randint(1, 3) if e else 0) for e, d in last))
test = mk(400) + [[False, T], [False, T - 1], [False, T + 1], [True, 5], [False, 5]]
json.dump({'threshold': T, 'traces': test, 'kept': sum(1 for e, d in last if e or d >= T)}, open('/var/tmp/.lab_answer.json', 'w'))
'''.replace('CFG', repr(OTEL)))

# ---------- 5 span 이름의 id 를 경로 틀로
S5 = setup(r'''import json, random, uuid
T = [('user-api', 'GET', '/api/v2/users/{id}'), ('user-api', 'GET', '/api/v2/users/{id}/orders'), ('user-api', 'PUT', '/api/v2/users/{id}'),
     ('order-api', 'GET', '/api/orders/{uuid}'), ('order-api', 'POST', '/api/orders'), ('order-api', 'GET', '/api/orders/{uuid}/items/{id}'),
     ('catalog', 'GET', '/api/v1/products/{id}'), ('catalog', 'GET', '/api/v1/products'), ('web', 'GET', '/static/app.{hash}.js'), ('web', 'GET', '/healthz')]
use = random.sample(T, 8)
if not any('{hash}' in p for _, _, p in use): use[0] = T[8]
want, out = set(), []
H = '%06x' % random.randint(0x100000, 0xffffff)
while not any(c in 'abcdef' for c in H): H = '%06x' % random.randint(0x100000, 0xffffff)
for s, m, p in use:
    want.add('%s %s %s' % (s, m, p.replace('{uuid}', '{id}').replace('{hash}', H)))
    for i in range(random.randint(5, 25)):
        q = p.replace('{uuid}', str(uuid.uuid4())).replace('{hash}', H)
        while '{id}' in q: q = q.replace('{id}', str(random.randint(1, 999999)), 1)
        if random.random() < 0.3 and m == 'GET': q += random.choice(['?page=%d' % random.randint(1, 9), '?sort=price', '?lang=ko'])
        out.append('%s %s %s' % (s, m, q))
random.shuffle(out)
open('/srv/lab/span_names.txt', 'w').write('\n'.join(out) + '\n')
json.dump({'routes': sorted(want)}, open('/var/tmp/.lab_answer.json', 'w'))
''')

b = SetBuilder(1231, '분산 추적 손으로 2: 이미 시작된 trace 에 이어 붙이기, 오류가 처음 난 span, 샘플링 비율로 요청 수 추정, 꼬리 샘플링 설정, span 이름 정리',
               '1215 에서 trace 를 처음 다뤄 봤다면, 이번에는 운영에서 자주 만나는 일을 해 봅니다. 다른 도구가 10진수·대문자로 보여 준 id 를 traceparent 로 바꿔 진짜 서비스의 span 을 원래 trace 에 붙이고, '
               '재시도로 복구된 오류를 빼고 오류가 처음 난 span 을 찾습니다. 머리 샘플링 비율로 실제 요청 수를 추정하고, OpenTelemetry Collector 의 꼬리 샘플링 정책과 파이프라인을 고치고, '
               'id 가 섞여 수천 개가 된 span 이름을 경로 틀로 정리합니다.',
               'linux', '관측', 144, 100, '🧵',
               [{"title": "W3C Trace Context (traceparent)", "url": "https://www.w3.org/TR/trace-context/"},
                {"title": "OpenTelemetry 샘플링", "url": "https://opentelemetry.io/docs/concepts/sampling/"},
                {"title": "Collector tail_sampling 프로세서", "url": "https://github.com/open-telemetry/opentelemetry-collector-contrib/tree/main/processor/tailsamplingprocessor"},
                {"title": "OpenTelemetry HTTP span 이름 규칙", "url": "https://opentelemetry.io/docs/specs/semconv/http/http-spans/"}], 1231)
b.use_case = '재현 요청을 원래 trace 에 붙여 보고, 오류의 시작점을 짚고, 샘플링된 trace 로도 실제 규모를 읽고, 남길 trace 를 정책으로 고를 수 있어요.'

# 1
b.nt('다른 도구가 보여 준 id 로 원래 trace 에 span 이어 붙이기',
     '`/srv/lab/ticket.txt` 의 재현 요청을 처리하세요. 재고 서비스 `inventory`(`127.0.0.1:9100`, `GET /reserve`)는 요청을 받을 때 `traceparent` 헤더를 읽어 span 을 `/srv/lab/spans.log` 에 JSON 한 줄로 남깁니다.\n\n'
     '`traceparent` 모양은 `00-<trace id>-<상위 span id>-<표시>` 입니다.\n\n'
     '- trace id 는 **소문자** 16진수 32자리, 상위 span id 는 **소문자** 16진수 16자리입니다(자리가 모자라면 앞을 0 으로 채웁니다). 형식이 틀리면 서비스는 헤더를 버리고 새 trace 를 시작합니다.\n'
     '- 표시는 16진수 두 자리이고 `01` 은 "이 trace 를 남긴다(sampled)", `00` 은 "남기지 않는다" 입니다. sampled 가 아니면 이 서비스는 span 을 남기지 않습니다.\n'
     '- 셸에서 10진수를 16진수로 바꿀 때는 `printf` 를 씁니다. 예: `printf \'%04x\\n\' 255` → `00ff` (자리 수만큼 앞을 0 으로 채움).\n\n'
     '티켓의 trace 아래, 티켓이 알려 준 checkout span 의 **자식**으로 inventory span 이 남게 요청을 보내세요.',
     '티켓의 두 id 를 traceparent 가 요구하는 모양(소문자 16진수, 정해진 자리 수)과 하나씩 견줘 보세요. 보낸 뒤 `/srv/lab/spans.log` 의 마지막 줄에서 trace 와 parent 가 티켓과 같은지 확인하세요.',
     "cat /srv/lab/ticket.txt\n"
     "T=$(grep 'trace id' /srv/lab/ticket.txt | awk '{ print $NF }' | tr A-F a-f)\n"
     "P=$(printf '%016x' $(grep 'span id' /srv/lab/ticket.txt | awk '{ print $NF }'))\n"
     "echo \"00-$T-$P-01\"\n"
     "curl -s -H \"traceparent: 00-$T-$P-01\" 127.0.0.1:9100/reserve\n"
     "tail -n 1 /srv/lab/spans.log\n\n"
     "# trace id 는 대문자라 tr A-F a-f 로 바꾸고, span id 는 10진수라 printf '%016x' 로 16진수 16자리(앞을 0 으로 채움)로 바꾼다.\n"
     "# 같은 trace 라도 도구마다 id 를 다르게 보여 준다(10진수 64비트, 대문자, 하이픈 등). W3C traceparent 는 소문자 16진수에 자리 수가 정해져 있고,\n"
     "# 틀리면 받는 쪽이 조용히 새 trace 를 시작해서 화면에서는 '이어지지 않은 trace' 로만 보인다. 끝의 01 이 빠지면 아예 남지 않는다",
     S1,
     [chk('inventory 가 티켓의 trace 에 span 을 남겼다', run('join', 'trace')),
      chk('그 span 의 상위 span 이 티켓의 checkout span 이다', run('join', 'parent'))])

# 2
b.nt('재시도로 복구된 오류를 빼고 오류가 처음 난 span 찾기',
     '`/srv/lab/trace_err.jsonl` 은 500 으로 끝난 결제 요청 하나의 trace 입니다. span 이 한 줄에 하나씩 섞여 있습니다(`span`, `parent`(최상위는 빈 값), `service`, `start_ms`, `dur_ms`, `status`(`OK`/`ERROR`), `status_message`).\n\n'
     '오류는 아래에서 위로 전해집니다. 자식이 실패하면 부모도 `ERROR` 로 끝나는 식입니다. 다만 **같은 부모가 같은 서비스를 다시 불러(재시도) 그 호출이 `OK` 로 끝났다면**, 앞의 실패와 그 아래 span 들은 이미 복구된 오류라 이 요청의 실패와 상관이 없습니다.\n\n'
     '이 요청을 실패하게 만든 오류가 **처음 난 span**(복구되지 않은 오류 사슬을 최상위에서부터 따라 내려가 더 내려갈 `ERROR` 자식이 없는 span)의 `service` 를 `/tmp/origin.txt` 에 쓰세요.',
     '가장 깊은 ERROR 나 가장 먼저 시작한 ERROR 를 고르면 재시도로 복구된 쪽이 걸릴 수 있습니다. 최상위 span 부터 자식들을 보고, 복구되지 않은 ERROR 자식으로 한 단계씩 내려가세요. 자식은 `grep \'"parent": "span값"\'` 으로 찾습니다.',
     "# 최상위 span 에서 시작해, 자식들(서비스, 상태, 시작 시각, span)을 시작 순으로 보고 한 단계씩 내려간다\n"
     "cur=$(grep '\"parent\": \"\"' /srv/lab/trace_err.jsonl | sed 's/.*\"span\": \"\\([0-9a-f]*\\)\".*/\\1/')\n"
     "while :; do\n"
     "  grep \"\\\"parent\\\": \\\"$cur\\\"\" /srv/lab/trace_err.jsonl | sed 's/.*\"span\": \"\\([0-9a-f]*\\)\".*\"service\": \"\\([^\"]*\\)\".*\"start_ms\": \\([0-9]*\\).*\"status\": \"\\([A-Z]*\\)\".*/\\2 \\4 \\3 \\1/' | sort -k3,3n > /tmp/kids.lst\n"
     "  cat /tmp/kids.lst; echo ---\n"
     "  # 복구되지 않은 ERROR 자식(같은 서비스가 뒤에 OK 로 다시 불리지 않은 것)으로 내려간다\n"
     "  next=$(awk '{ s[NR] = $1; st[NR] = $2; id[NR] = $4 } END { for (i = 1; i <= NR; i++) if (st[i] == \"ERROR\") { ok = 0; for (j = i + 1; j <= NR; j++) if (s[j] == s[i] && st[j] == \"OK\") ok = 1; if (!ok) print id[i] } }' /tmp/kids.lst)\n"
     "  [ -z \"$next\" ] && break\n"
     "  cur=$next\n"
     "done\n"
     "grep \"\\\"span\\\": \\\"$cur\\\"\" /srv/lab/trace_err.jsonl\n"
     "grep \"\\\"span\\\": \\\"$cur\\\"\" /srv/lab/trace_err.jsonl | sed 's/.*\"service\": \"\\([^\"]*\\)\".*/\\1/' > /tmp/origin.txt\n"
     "cat /tmp/origin.txt\n\n"
     "# 위쪽 span 의 'payment failed', 'upstream returned 500' 은 아래 오류를 전한 것일 뿐이다. 재시도로 복구된 쪽은 가장 깊고 먼저 시작했지만 결과에 영향이 없다.\n"
     "# Jaeger·Tempo 화면에서도 빨간 span 이 여럿이면 같은 방법으로 사슬을 따라 내려간다",
     S2,
     [chk('/tmp/origin.txt 에 서비스 이름을 썼다', '[ "$(grep -c . /tmp/origin.txt 2>/dev/null)" = 1 ]'),
      chk('오류가 처음 난 서비스다', run('exact', '/tmp/origin.txt'))])

# 3
b.nt('머리 샘플링 비율로 실제 요청 수 추정하기',
     '웹 서비스는 요청이 들어올 때 정해진 비율로만 trace 를 남깁니다(머리 샘플링). 남은 trace 의 최상위 span 이 `/srv/lab/roots.jsonl` 에 있고, '
     '`attributes` 의 `sampler.ratio` 가 그 trace 를 남길 때 쓴 비율입니다(0.1 이면 10개 중 1개를 남김). 비율은 경로마다 다르고, 중간에 바꾼 경로도 있습니다.\n\n'
     '지난 1시간 동안 **실제 요청이 가장 많았을 것으로 추정되는 경로**(`http.route`)와 그 추정 요청 수를 `/tmp/busiest.txt` 에 `경로 요청수` 꼴로 쓰세요(예: `/cart 1234`). '
     '남은 trace 하나는 실제 요청 1 ÷ 비율 개를 대표합니다.',
     '남은 trace 수가 많은 경로가 실제 요청도 많은 것은 아닙니다. 경로마다 한 비율을 곱하지 말고, trace 하나하나의 비율로 1 ÷ 비율 을 더하세요. 값은 `grep -o` 로 `"http.route": "..."` 와 `"sampler.ratio": 숫자` 를 뽑으면 됩니다.',
     "grep -o '\"http.route\": \"[^\"]*\"\\|\"sampler.ratio\": [0-9.]*' /srv/lab/roots.jsonl | paste - - | sort | uniq -c\n"
     "sed 's/.*\"http.route\": \"\\([^\"]*\\)\".*\"sampler.ratio\": \\([0-9.]*\\).*/\\1 \\2/' /srv/lab/roots.jsonl \\\n"
     "  | awk '{ est[$1] += 1 / $2; n[$1]++ } END { for (r in est) printf \"%s %.0f %d\\n\", r, est[r], n[r] }' | sort -k2,2nr\n"
     "sed 's/.*\"http.route\": \"\\([^\"]*\\)\".*\"sampler.ratio\": \\([0-9.]*\\).*/\\1 \\2/' /srv/lab/roots.jsonl \\\n"
     "  | awk '{ est[$1] += 1 / $2 } END { for (r in est) printf \"%s %.0f\\n\", r, est[r] }' | sort -k2,2nr | head -n 1 > /tmp/busiest.txt\n"
     "cat /tmp/busiest.txt\n\n"
     "# 남은 trace 로 '몇 건인가' 를 셀 때는 비율로 되돌려 계산해야 한다. 비율을 바꾸면 같은 경로 안에서도 trace 마다 무게가 달라진다.\n"
     "# 그래서 요청 수·오류율 같은 숫자는 샘플링하지 않은 메트릭에서 보고, trace 는 '어디서 느린가·왜 실패했나' 를 보는 데 쓴다",
     S3,
     [chk('/tmp/busiest.txt 에 한 줄을 썼다', '[ "$(grep -c . /tmp/busiest.txt 2>/dev/null)" = 1 ]'),
      chk('경로와 추정 요청 수가 맞다', run('exact', '/tmp/busiest.txt'))])

# 4
b.nt('OpenTelemetry Collector 의 꼬리 샘플링 정책과 파이프라인 고치기',
     'trace 저장 비용을 줄이려고 Collector 에 꼬리 샘플링(trace 가 끝난 뒤 남길지 정하는 방식)을 넣었는데, 저장량이 그대로이고 오류 trace 도 남지 않습니다. '
     '설정은 `/etc/otelcol/config.yaml`, 지켜야 할 정책은 `/srv/lab/policy.txt` 에 있습니다.\n\n'
     '1. 설정을 고쳐 정책대로 되게 하세요. `tail_sampling` 의 정책은 **하나라도 맞으면** 그 trace 를 남깁니다.\n'
     '   - `status_code` 정책: `status_codes` 목록(`ERROR`, `OK`, `UNSET`)에 든 상태의 span 이 있으면 남김\n'
     '   - `latency` 정책: trace 전체 시간이 `threshold_ms` **이상**이면 남김\n'
     '   - `probabilistic` 정책: `sampling_percentage` % 만 남김\n'
     '   - 프로세서는 `processors:` 아래 정의만 해서는 쓰이지 않습니다. `service.pipelines.traces.processors` 목록에 넣어야 하고, `batch` 보다 앞에 둡니다.\n'
     '2. 고친 설정이면 `/srv/lab/last_hour.txt` 의 trace 가운데 **확률과 상관없이 반드시 남는** trace 수를 `/tmp/kept.txt` 에 숫자만 쓰세요.',
     'policy.txt 의 줄과 설정의 정책을 하나씩 견줘 보고, 정의한 프로세서가 파이프라인에서 실제로 쓰이는지도 확인하세요. 확률 정책은 "반드시 남는" 수에 넣지 않습니다.',
     "cat /srv/lab/policy.txt\n"
     "T=$(grep -o '[0-9]* ms' /srv/lab/policy.txt | awk '{ print $1 }')\n"
     "sed -i \"s/status_codes: \\[OK\\]/status_codes: [ERROR]/; s/threshold_ms: 15000/threshold_ms: $T/; s/sampling_percentage: 100/sampling_percentage: 10/; s/processors: \\[batch\\]/processors: [tail_sampling, batch]/\" /etc/otelcol/config.yaml\n"
     "sed -n '/tail_sampling:/,/^exporters/p; /pipelines:/,$p' /etc/otelcol/config.yaml\n"
     "awk -v t=$T '!/^#/ && ($3 > 0 || $2 >= t) { n++ } END { print n }' /srv/lab/last_hour.txt > /tmp/kept.txt\n"
     "cat /tmp/kept.txt\n\n"
     "# 고칠 곳은 넷이다: 오류 정책이 OK 를 고름, 느린 기준 15000 ms 가 정책의 값과 다름, 나머지 비율이 100, tail_sampling 이 파이프라인에 없음.\n"
     "# 꼬리 샘플링은 trace 의 span 이 다 모일 때까지(decision_wait) 기다렸다가 정하므로 오류·느린 trace 를 빠짐없이 남길 수 있다.\n"
     "# 대신 한 trace 의 span 이 모두 같은 Collector 로 와야 해서, Collector 가 여러 대면 앞에 trace id 로 나눠 보내는 loadbalancing exporter 를 둔다",
     S4,
     [chk('tail_sampling 이 traces 파이프라인에서 batch 앞에 있다', run('tail', 'pipeline')),
      chk('오류가 난 trace 는 남고 오류 정책이 다른 trace 를 남기지 않는다', run('tail', 'error')),
      chk('느린 trace 기준이 정책과 맞다', run('tail', 'slow')),
      chk('나머지는 10% 만 남긴다', run('tail', 'rest')),
      chk('반드시 남는 trace 수가 맞다', run('tail', 'count'))])

# 5
b.nt('id 가 섞여 수천 개가 된 span 이름을 경로 틀로 정리하기',
     '어느 서비스가 span 이름에 실제 경로를 그대로 넣어(`GET /api/v2/users/48213`) span 이름 종류가 수천 개가 됐습니다. 그래서 이름별 지연 시간 집계가 쓸모없어졌습니다. '
     '`/srv/lab/span_names.txt` 는 지난 1시간 span 들의 `서비스 방식 경로` 목록입니다.\n\n'
     '아래 규칙으로 경로를 정리해, 서로 다른 `서비스 방식 경로` 를 한 줄에 하나씩 `/tmp/span_routes.txt` 에 쓰세요(순서는 상관없음).\n\n'
     '- `?` 부터 끝까지(쿼리 문자열)는 지웁니다.\n'
     '- `/` 사이의 한 칸이 **숫자로만** 되어 있거나 **UUID**(`8-4-4-4-12` 자리의 16진수와 하이픈)이면 `{id}` 로 바꿉니다.\n'
     '- 그 밖의 칸(`v2`, `app.3f9a1c.js` 처럼 숫자와 글자가 섞인 칸)은 그대로 둡니다.\n\n'
     '`/` 가 많은 경로는 `sed -E` 에서 구분자를 `#` 으로 바꾸면 읽기 쉽습니다. 예: `echo /a/7 | sed -E \'s#/([0-9])$#/n\\1#\'` → `/a/n7` (`\\1` 은 괄호로 묶은 부분).',
     '칸 하나를 맞출 때 앞의 `/` 와 뒤의 `/`(또는 줄 끝)까지 함께 맞춰야 `v2`·`app.3f9a1c.js` 같은 칸을 건드리지 않습니다. 쿼리 문자열을 먼저 지우고, 마지막에 겹친 줄을 지우세요.',
     "head /srv/lab/span_names.txt\n"
     "sed -E 's/\\?.*$//; s#/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}(/|$)#/{id}\\1#g; s#/[0-9]+(/|$)#/{id}\\1#g' /srv/lab/span_names.txt | sort -u > /tmp/span_routes.txt\n"
     "wc -l < /srv/lab/span_names.txt; sort -u /srv/lab/span_names.txt | wc -l; wc -l < /tmp/span_routes.txt\n"
     "cat /tmp/span_routes.txt\n\n"
     "# s#/[0-9]+(/|$)#/{id}\\1#g 처럼 칸 뒤의 / 나 줄 끝까지 맞춰야 /v2/ 나 /app.3f9a1c.js 의 숫자를 건드리지 않는다.\n"
     "# 계측 라이브러리는 보통 프레임워크의 경로 틀(http.route)을 알아서 'GET /api/v2/users/{id}' 같은 낮은 카디널리티 이름을 쓴다.\n"
     "# 직접 만든 span 이면 이름에는 틀을, 실제 값은 속성(url.path, user.id)에 넣는다",
     S5,
     [chk('/tmp/span_routes.txt 의 줄 수가 맞다', run('names', 'count')),
      chk('정리한 이름 목록이 맞다', run('names', 'set'))])

b.choice('오류 trace 를 빠짐없이 남기면서 저장량 줄이기',
         '하루 trace 가 너무 많아 저장 비용을 10분의 1 로 줄여야 합니다. 그래도 **오류가 난 trace 는 하나도 빠짐없이** 남겨야 합니다. 어떤 샘플링이 맞을까요?',
         '요청이 막 시작될 때는 그 요청이 실패할지 아직 모릅니다.',
         ['trace 가 끝난 뒤 span 을 모아 보고 남길지 정한다', '요청이 들어올 때 10% 를 골라 그 trace 만 남긴다', '서비스마다 따로 span 을 10% 씩 골라서 남긴다', '오류 span 만 남기고 같은 trace 의 나머지는 버린다'], 0,
         '머리 샘플링(요청이 들어올 때 결정)은 싸고 단순하지만 그때는 오류 여부를 모르므로 오류 trace 의 90% 도 함께 버립니다. 서비스마다 따로 고르면 한 trace 의 span 이 일부만 남아 trace 가 조각납니다. '
         '오류 span 만 남기면 어디서부터 실패가 전해졌는지 볼 부모·형제 span 이 없습니다. 꼬리 샘플링은 trace 가 끝날 때까지 span 을 모아 둔 뒤 "오류가 있으면 남김, 아니면 10%" 처럼 정하므로 조건을 지킬 수 있습니다(대신 Collector 메모리가 더 듭니다).')

b.fill('OpenTelemetry SDK 의 머리 샘플링 설정',
       '앱의 OpenTelemetry SDK 를 환경 변수로 설정합니다. **위에서 넘어온 sampled 표시가 있으면 그것을 따르고**, 이 앱에서 새로 시작하는 trace 는 **10%** 만 남기려 합니다. 빈칸을 고르세요.',
       'traceparent 끝 두 자리(sampled)를 따르는 샘플러 이름에는 "부모" 가 들어갑니다. 비율은 0~1 사이 값입니다.',
       'OTEL_TRACES_SAMPLER={0}\nOTEL_TRACES_SAMPLER_ARG={1}',
       ['parentbased_traceidratio', 'traceidratio', 'always_on', '0.1', '10'], [0, 3],
       '`parentbased_traceidratio` 는 부모(위에서 넘어온 traceparent)가 있으면 그 sampled 표시를 그대로 따르고, 부모가 없는 새 trace 에만 trace id 기반 비율을 적용합니다. '
       '`traceidratio` 만 쓰면 위 서비스가 남기기로 한 trace 를 이 앱이 버려 trace 가 중간에 끊길 수 있습니다. 비율 인자는 0~1 사이 값이라 10% 는 `0.1` 입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /srv/lab/ticket.txt

# trace id 는 대문자를 소문자로, span id 는 10진수를 16진수 16자리로 바꾼다
echo DD45019F5AE3295055D665CF8F18EB98 | tr A-F a-f          # dd45019f5ae3295055d665cf8f18eb98
printf '%016x\\n' 12596117224656446           # 002cc01a14b98e3e

# 끝의 01 은 "남긴다" 표시다
curl -s -H "traceparent: 00-dd45019f5ae3295055d665cf8f18eb98-002cc01a14b98e3e-01" 127.0.0.1:9100/reserve
tail -n 1 /srv/lab/spans.log

# trace id 는 대문자라 tr A-F a-f 로 바꾸고, span id 는 10진수라 printf '%016x' 로 16진수 16자리(앞을 0 으로 채움)로 바꾼다.
# 같은 trace 라도 도구마다 id 를 다르게 보여 준다(10진수 64비트, 대문자, 하이픈 등). W3C traceparent 는 소문자 16진수에 자리 수가 정해져 있고,
# 틀리면 받는 쪽이 조용히 새 trace 를 시작해서 화면에서는 '이어지지 않은 trace' 로만 보인다. 끝의 01 이 빠지면 아예 남지 않는다''',
    2: EX + '''# span, parent, service, start_ms, status 만 골라 시작한 순서로 본다
cut -d, -f2,3,4,6,8 /srv/lab/trace_err.jsonl | sort -t, -k4.14n

# parent 가 빈 span 에서 시작해, 그 span 값을 parent 로 가진 ERROR 줄로 한 단계씩 내려간다.
# pricing 는 같은 부모가 다시 불러 OK 로 끝났으니(재시도) 그 아래로는 내려가지 않는다
# gateway → checkout → payment → bank-adapter → card-gateway
echo card-gateway > /tmp/origin.txt

# 위쪽 span 의 'payment failed', 'upstream returned 500' 은 아래 오류를 전한 것일 뿐이다. 재시도로 복구된 쪽은 가장 깊고 먼저 시작했지만 결과에 영향이 없다.
# Jaeger·Tempo 화면에서도 빨간 span 이 여럿이면 같은 방법으로 사슬을 따라 내려간다''',
    3: EX + '''# 경로와 비율이 같은 줄끼리 세어 본다
grep -o '"http.route": "[^"]*"\\|"sampler.ratio": [0-9.]*' /srv/lab/roots.jsonl | paste - - | sort | uniq -c

# 줄 수 / 비율 이 추정한 실제 요청 수다. 비율이 둘인 경로는 따로 나눈 뒤 더한다. 경로마다 나눠서 견주면 가장 큰 경로는 /search 다
python3 -c 'print(51 / 0.05 + 94 / 0.1)'
echo "/search 1960" > /tmp/busiest.txt

# 남은 trace 로 '몇 건인가' 를 셀 때는 비율로 되돌려 계산해야 한다. 비율을 바꾸면 같은 경로 안에서도 trace 마다 무게가 달라진다.
# 그래서 요청 수·오류율 같은 숫자는 샘플링하지 않은 메트릭에서 보고, trace 는 '어디서 느린가·왜 실패했나' 를 보는 데 쓴다''',
    4: EX + '''cat /srv/lab/policy.txt

# 오류 span 이 있거나(셋째 칸) 2000ms 이상인(둘째 칸) 줄이 남는 요청이다. 그 수를 센다
awk '!/^#/ && ($3 > 0 || $2 >= 2000)' /srv/lab/last_hour.txt | wc -l > /tmp/kept.txt
cat /tmp/kept.txt

# 오류를 골라야 하는데 OK 를 고르고, 느린 기준과 나머지 비율이 정책과 다르다
```edit /etc/otelcol/config.yaml
         status_code:
-          status_codes: [OK]
+          status_codes: [ERROR]
       - name: slow
         type: latency
         latency:
-          threshold_ms: 15000
+          threshold_ms: 2000
       - name: some-of-the-rest
         type: probabilistic
         probabilistic:
-          sampling_percentage: 100
+          sampling_percentage: 10
```

# 정책을 정의만 하고 파이프라인에 넣지 않았다. batch 앞에 넣는다
```edit /etc/otelcol/config.yaml
       receivers: [otlp]
-      processors: [batch]
+      processors: [tail_sampling, batch]
       exporters: [otlp]
```

# 고칠 곳은 넷이다: 오류 정책이 OK 를 고름, 느린 기준 15000 ms 가 정책의 값과 다름, 나머지 비율이 100, tail_sampling 이 파이프라인에 없음.
# 꼬리 샘플링은 trace 의 span 이 다 모일 때까지(decision_wait) 기다렸다가 정하므로 오류·느린 trace 를 빠짐없이 남길 수 있다.
# 대신 한 trace 의 span 이 모두 같은 Collector 로 와야 해서, Collector 가 여러 대면 앞에 trace id 로 나눠 보내는 loadbalancing exporter 를 둔다''',
})

if __name__ == '__main__':
    preview(b)
