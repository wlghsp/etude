import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from set1216 import YAML_PY  # 실습 채점용 작은 YAML 읽개(PyYAML 이 이미지에 없다)
# 세트 1219: 관측 단원 146(장애 대응) 실습 — 로그 쪽 장애. 1217 뒤에 둔다.
# 근거: gap_middleware.md D7 'Loki·LogQL 필터'·'로그 수집 에이전트 파이프라인 설정' 이 얕음. 2026-12-15 관측 분야 실습 보강 회차.
# 샌드박스 linux: Loki·Promtail 은 이미지에 없다. 로그 파일은 진짜로 만들고(회전·gzip 포함), Promtail 설정은 채점이 YAML 로 읽어
#   실제 단계 규칙(json·regex·labels·labeldrop·drop·multiline, 정규식은 Go 처럼 찾기(search))을 로그 줄에 돌려 본다.
# 비교한 세트: 1216:5(Promtail __path__·positions), 1217:4(Promtail regex 단계로 level 레이블 되살리기), 1217:1(메트릭 카디널리티),
#   90:3·1216:7(LogQL |= 필터·count_over_time), 57:9·57:13(Loki 가 레이블만 색인한다는 퀴즈),
#   리눅스 분야 795(로그 분석 상황집: 분당 에러율로 시작 시각·사람 수·스택 트레이스 근본 원인·멈춘 구간), 689:8(여러 줄 기록 통째로 뽑기),
#   659:6·662:3(회전된 gz 로그 읽기), 762:6·812:10(시간대가 다른 로그) — 이 분석 각도는 쓰지 않았다.
#   겹치지 않게: request_id 로 게이트웨이 502 를 뒷단 Pod 까지 따라가기, Promtail multiline 의 firstline 고치기(채점이 진짜 로그를 묶어 봄),
#   로그 저장소를 채운 로그를 바이트로 찾기, Promtail drop 단계로 버릴 줄만 버리기, Loki 스트림 폭증을 labels 단계에서 줄이기.
# 값은 실행마다 무작위이고 정답과 원본 사본은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다). 채점은 dash 에서 python3 로 돈다.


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

# ---------- Promtail 설정과 단계 (실습에 쓰는 만큼)
def rx(e):
    e = str(e)
    if re.search(r'\(\?(=|!|<=|<!|P=)|\\[1-9]', e): fail('RE2(Go) 가 모르는 문법(앞뒤 살피기·역참조)이 있습니다: ' + e)
    try: return re.compile(re.sub(r'\(\?<(?![=!])', '(?P<', e))
    except re.error as err: fail('정규식으로 읽지 못했습니다: ' + e + ' (' + str(err) + ')')
def job(path, name):
    cfg = yload(path)
    if not isinstance(cfg, dict) or not isinstance(cfg.get('scrape_configs'), list): fail('scrape_configs 목록이 없습니다')
    js = [j for j in cfg['scrape_configs'] if isinstance(j, dict) and j.get('job_name') == name]
    if len(js) != 1: fail('job_name ' + name + ' 이 하나 있어야 합니다')
    j = js[0]; st = j.get('pipeline_stages')
    if not isinstance(st, list): fail('pipeline_stages 목록이 없습니다')
    sc = j.get('static_configs') or []
    if not sc or not isinstance(sc[0], dict) or not isinstance(sc[0].get('labels'), dict): fail('static_configs 의 labels 가 없습니다')
    return st, {k: str(v) for k, v in sc[0]['labels'].items() if not str(k).startswith('__')}, sc[0]['labels'].get('__path__')
def sval(v):
    if isinstance(v, bool): return 'true' if v else 'false'
    if isinstance(v, float) and v == int(v): return str(int(v))
    return str(v)
def apply(st, line, static):
    ext, lab = {}, dict(static)
    for s in st:
        if not isinstance(s, dict) or len(s) != 1: fail('단계 하나는 "- 단계이름:" 하나로 씁니다')
        (k, v), = s.items(); v = v if v is not None else {}
        if k == 'json':
            ex = v.get('expressions') or {}
            try: obj = json.loads(ext[v['source']] if v.get('source') else line)
            except Exception: continue
            for n, p in ex.items():
                p = p or n
                if isinstance(obj, dict) and p in obj and obj[p] is not None: ext[n] = sval(obj[p])
        elif k == 'regex':
            src = v.get('source'); t = ext.get(src) if src else line
            if t is None: continue
            m = rx(v.get('expression') or '').search(t)
            if m: ext.update({a: b for a, b in m.groupdict().items() if b is not None})
        elif k == 'labels':
            if not isinstance(v, dict): fail('labels 단계는 "레이블: 원천" 매핑입니다')
            for n, src in v.items():
                src = src or n
                if src in ext: lab[n] = ext[src]
        elif k == 'labeldrop':
            for n in (v if isinstance(v, list) else []): lab.pop(n, None)
        elif k == 'structured_metadata':
            pass
        elif k == 'drop':
            if not isinstance(v, dict): fail('drop 단계는 매핑입니다')
            if set(v) - {'source', 'value', 'expression', 'drop_counter_reason'}: fail('이 실습의 drop 단계에는 source, value, expression 만 씁니다')
            src = v.get('source')
            if src is not None and src not in ext: continue
            t = ext[src] if src is not None else line
            if v.get('value') is not None and v.get('expression') is not None: fail('drop 단계에 value 와 expression 을 함께 쓸 수 없습니다')
            if v.get('value') is not None: hit = t == sval(v['value'])
            elif v.get('expression') is not None: hit = rx(v['expression']).search(t) is not None
            else: hit = src is not None
            if hit: return None
        elif k == 'multiline':
            pass
        else: fail('이 실습에서 쓰지 않는 단계입니다: ' + str(k))
    return lab

# ---------- 1 request_id 따라가기
# ---------- 2 multiline
def t_multi(mode):
    st, static, path = job('/etc/promtail/config.yml', 'orders')
    if path != '/var/log/orders/app.log' or static.get('job') != 'orders': fail('job·__path__ 가 바뀌었습니다')
    ms = [s['multiline'] for s in st if isinstance(s, dict) and 'multiline' in s]
    if len(ms) != 1 or not isinstance(ms[0], dict) or not ms[0].get('firstline'): fail('multiline 단계와 firstline 이 하나 있어야 합니다')
    r = rx(ms[0]['firstline'])
    if mode == 'shape': return
    logs = ['/var/log/orders/app.log'] if mode == 'here' else ['/var/tmp/.lab_app2.log']
    for f in logs:
        L = open(f).read().splitlines(); recs = []
        for l in L:
            if not recs or r.search(l): recs.append([l])
            else: recs[-1].append(l)
        heads = [l for l in L if re.match(r'^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{3} ', l)]
        if len(recs) != len(heads) or any(not re.match(r'^\d{4}-\d{2}-\d{2} ', x[0]) for x in recs):
            fail('%s 를 묶으면 기록이 %d 개입니다. 시각으로 시작하는 기록은 %d 개입니다' % ('app.log' if mode == 'here' else '다른 날짜의 로그', len(recs), len(heads)))

# ---------- 4 drop
def t_drop(mode):
    st, static, path = job('/etc/promtail/config.yml', 'api')
    for f, want in (('/var/log/api/app.log', '/var/tmp/.lab_keep1.json'), ('/var/tmp/.lab_api2.log', '/var/tmp/.lab_keep2.json')):
        L = open(f).read().splitlines(); keep = json.load(open(want))
        for i, l in enumerate(L):
            o = json.loads(l); got = apply(st, l, static) is not None
            if mode == 'debug' and o['level'] == 'debug' and got: fail('debug 줄이 남습니다: ' + l)
            if mode == 'probe' and o['route'] in ('/healthz', '/metrics') and got: fail('헬스 체크·스크레이프 줄이 남습니다: ' + l)
            if mode == 'keep' and keep[i] and not got: fail('남겨야 할 줄이 버려집니다: ' + l)
    if mode == 'keep':
        labs = [apply(st, l, static) for l in open('/var/log/api/app.log').read().splitlines()]
        if not any(x and x.get('level') for x in labs): fail('level 레이블이 사라졌습니다')

# ---------- 5 스트림 폭증
def t_streams(mode):
    a = ans()
    if mode == 'count':
        v = lines('/tmp/streams.txt')
        if len(v) != 1 or v[0] != str(a['before']): fail('지금 설정이 만드는 스트림 수가 아닙니다')
        return
    st, static, path = job('/etc/promtail/config.yml', 'api')
    if static != {'job': 'api', 'host': 'web-1'}: fail('static_configs 의 레이블이 바뀌었습니다')
    labs = [apply(st, l, static) for l in open('/var/log/api/access.log').read().splitlines()]
    labs = [x for x in labs if x is not None]
    if len(labs) != a['lines']: fail('버려지는 줄이 생겼습니다')
    for x in labs:
        for need in ('level', 'method', 'route', 'status'):
            if need not in x: fail(need + ' 레이블이 없는 줄이 있습니다 (대시보드가 씁니다)')
    n = len({tuple(sorted(x.items())) for x in labs})
    if n > 500: fail('스트림이 %d 개로 아직 500 개보다 많습니다' % n)

if __name__ == '__main__':
    t = sys.argv[1]; m = sys.argv[2] if len(sys.argv) > 2 else ''
    {'exact': t_exact, 'multi': t_multi, 'drop': t_drop, 'streams': t_streams}[t](m)
'''

PREP = ("cd /; rm -rf /srv/logs /etc/promtail /var/lib/promtail /var/log/orders /var/log/api /var/log/shop /tmp/*.txt /var/tmp/.lab_*; mkdir -p /srv/logs /etc/promtail; "
        + put('/var/tmp/.lab_yaml.py', YAML_PY) + ' && ' + put('/var/tmp/.lab_chk.py', CHK))


def setup(py):
    return PREP + ' && ' + put('/var/tmp/.s.py', py) + ' && python3 /var/tmp/.s.py; rc=$?; rm -f /var/tmp/.s.py; exit $rc'


def run(task, mode=''):
    return f'python3 /var/tmp/.lab_chk.py {task} {mode}'.strip()


# ---------- 1 request_id 로 게이트웨이 502 를 뒷단 Pod 까지
S1 = setup(r'''import json, os, random
def hx(n): return ''.join(random.choice('0123456789abcdef') for _ in range(n))
while True:
    pods = ['orders-%s-%s' % (hx(9), ''.join(random.choice('bcdfghjklmnpqrstvwxz2456789') for _ in range(5))) for _ in range(3)]
    X, Y, Z = pods
    n502 = {X: random.randint(10, 16), Y: random.randint(6, 10), Z: random.randint(1, 4)}
    if n502[X] - n502[Y] < 3 or 2 * n502[Y] <= n502[X] + 2: continue  # 줄 수로 세면 Y 가 앞서게
    break
os.makedirs('/srv/logs/orders')
t0 = 10 * 3600 + 15 * 60; reqs = []
for i in range(random.randint(520, 640)):
    reqs.append(dict(t=t0 + random.uniform(0, 1800), id=hx(12), pod=random.choice(pods), st=random.choice([200] * 12 + [201, 204, 404, 422]), kind='ok'))
for p, k in n502.items():
    for i in range(k): reqs.append(dict(t=t0 + random.uniform(300, 1500), id=hx(12), pod=p, st=502, kind='kill' if p == X else 'err'))
for i in range(random.randint(2, 5)): reqs.append(dict(t=t0 + random.uniform(300, 1500), id=hx(12), pod=None, st=502, kind='lost'))
for i in range(random.randint(25, 40)): reqs.append(dict(t=t0 + random.uniform(0, 1800), id=hx(12), pod=Y, st=422, kind='bad'))
reqs.sort(key=lambda r: r['t'])
def ts(t): return '2026-12-15T%02d:%02d:%06.3fZ' % (t // 3600, t % 3600 // 60, t % 60)
paths = ['/api/orders', '/api/orders/%d', '/api/orders/%d/items', '/api/cart']
gw, back = [], {p: [] for p in pods}
for r in reqs:
    p = random.choice(paths); p = p % random.randint(1000, 99999) if '%d' in p else p
    m = 'POST' if p == '/api/orders' else 'GET'; dur = random.randint(8, 120) if r['st'] != 502 else random.randint(900, 3000)
    gw.append('%s 198.51.100.%d "%s %s HTTP/1.1" %d %d %dms req_id=%s' % (ts(r['t'] + dur / 1000), random.randint(2, 250), m, p, r['st'], 0 if r['st'] == 502 else random.randint(80, 4000), dur, r['id']))
    if r['pod'] is None: continue
    L = back[r['pod']]
    L.append((r['t'] + 0.002, {'ts': ts(r['t'] + 0.002), 'pod': r['pod'], 'level': 'info', 'request_id': r['id'], 'msg': 'request started', 'path': p}))
    if r['kind'] == 'ok': L.append((r['t'] + dur / 1000 - 0.003, {'ts': ts(r['t'] + dur / 1000 - 0.003), 'pod': r['pod'], 'level': 'info', 'request_id': r['id'], 'msg': 'request finished', 'status': r['st']}))
    elif r['kind'] == 'bad': L.append((r['t'] + 0.01, {'ts': ts(r['t'] + 0.01), 'pod': r['pod'], 'level': 'error', 'request_id': r['id'], 'msg': 'validation failed: quantity must be positive', 'status': 422}))
    elif r['kind'] == 'err': L.append((r['t'] + dur / 1000 - 0.01, {'ts': ts(r['t'] + dur / 1000 - 0.01), 'pod': r['pod'], 'level': 'error', 'request_id': r['id'], 'msg': 'stock service call failed: connection reset by peer', 'status': 502}))
    else: L.append((r['t'] + 0.5, {'ts': ts(r['t'] + 0.5), 'pod': r['pod'], 'level': 'warn', 'msg': 'worker %d heartbeat missed, restarting' % random.randint(1, 8)}))
nx = random.randint(3, 6)  # 요청과 상관없는 heartbeat 경고를 모든 Pod 에 넣는다. 정답 Pod 의 경고 수가 502 수와 달라지고, 경고가 가장 많은 Pod 가 답이 되지 않게
for p, k in ((X, nx), (Y, n502[X] + nx + random.randint(2, 6)), (Z, random.randint(4, 9))):
    for i in range(k):
        t = t0 + random.uniform(0, 1800); back[p].append((t, {'ts': ts(t), 'pod': p, 'level': 'warn', 'msg': 'worker %d heartbeat missed, restarting' % random.randint(1, 8)}))
gw.sort()
open('/srv/logs/gateway.log', 'w').write('\n'.join(gw) + '\n')
for k, p in enumerate(pods):
    open('/srv/logs/orders/node-%s.jsonl' % 'abc'[k], 'w').write(''.join(json.dumps(o) + '\n' for _, o in sorted(back[p], key=lambda x: x[0])))
json.dump({'answer': '%s %d' % (X, n502[X])}, open('/var/tmp/.lab_answer.json', 'w'))
''')

# ---------- 2 Promtail multiline
PT_ORDERS = r"""server:
  http_listen_port: 9080

positions:
  filename: /var/lib/promtail/positions.yaml

clients:
  - url: http://loki.example.com:3100/loki/api/v1/push

scrape_configs:
  - job_name: orders
    static_configs:
      - targets: [localhost]
        labels:
          job: orders
          __path__: /var/log/orders/app.log
    pipeline_stages:
      - multiline:
          # 한 기록의 첫 줄을 알아보는 정규식
          firstline: '^\S'
          max_wait_time: 3s
"""
S2 = setup(r'''import os, random, re
EXC = [('java.lang.IllegalStateException', 'payment declined for order %d at %s'), ('org.springframework.dao.QueryTimeoutException', 'query timed out after 3000 ms (started %s)'),
       ('java.util.NoSuchElementException', 'no stock row for item %d')]
CAUSE = ['java.net.SocketTimeoutException: Read timed out', 'java.sql.SQLTransientConnectionException: pool exhausted (30/30)', 'java.io.IOException: Broken pipe']
def make(day):
    out = []; t = random.uniform(9 * 3600, 9 * 3600 + 600)
    for i in range(random.randint(50, 70)):
        t += random.uniform(0.3, 8)
        stamp = '%s %02d:%02d:%06.3f' % (day, t // 3600, t % 3600 // 60, t % 60)
        if random.random() < 0.3:
            out.append('%s ERROR [http-nio-8080-exec-%d] OrderService - order failed' % (stamp, random.randint(1, 9)))
            cls, msg = random.choice(EXC)
            msg = msg.replace('%d', str(random.randint(1000, 99999)), 1).replace('%s', stamp[:19])
            out.append('%s: %s' % (cls, msg))
            for k in range(random.randint(2, 4)): out.append('\tat com.example.orders.%s.%s(%s.java:%d)' % (random.choice(['OrderService', 'PaymentClient', 'StockDao']), random.choice(['place', 'charge', 'find']), 'X', random.randint(20, 300)))
            if random.random() < 0.7:
                out.append('Caused by: ' + random.choice(CAUSE))
                out.append('\tat java.base/java.net.SocketInputStream.read(SocketInputStream.java:%d)' % random.randint(100, 200))
                out.append('\t... %d more' % random.randint(5, 40))
            if random.random() < 0.4: out.append('%d rows rolled back, %d retries left' % (random.randint(1, 499), random.randint(0, 3)))  # 숫자로 시작하지만 시각이 아닌 줄
        else:
            out.append('%s %s [http-nio-8080-exec-%d] OrderController - %s' % (stamp, random.choice(['INFO ', 'INFO ', 'WARN ']), random.randint(1, 9), random.choice(['order %d placed', 'cart %d updated', 'order %d shipped']) % random.randint(1000, 99999)))
    if not any(re.match(r'^[a-z].*[0-9]{4}-[0-9]{2}-[0-9]{2}', l) for l in out) or not any(l.startswith('Caused by') for l in out) or not any(re.match(r'^[0-9]+ rows', l) for l in out): return make(day)  # ^ 없는 정규식과 '^\\S' 를 가르는 줄이 꼭 있게
    return '\n'.join(out) + '\n'
os.makedirs('/var/log/orders'); os.makedirs('/var/lib/promtail', exist_ok=True)
open('/var/log/orders/app.log', 'w').write(make('2026-12-15'))
open('/var/tmp/.lab_app2.log', 'w').write(make('2027-01-03'))
open('/etc/promtail/config.yml', 'w').write(CFG)
'''.replace('CFG', repr(PT_ORDERS)))

# ---------- 3 저장소를 채운 로그
S3 = setup(r'''import gzip, json, os, random
EV = {'cart': ['cart_updated', 'cart_viewed', 'coupon_checked'], 'order': ['order_placed', 'order_paid', 'stock_reserved'],
      'search': ['query_served', 'cache_miss', 'price_debug'], 'user': ['login_ok', 'session_refreshed', 'profile_viewed']}
def line(s, e, t):
    o = {'ts': '2026-12-%02dT%02d:%02d:%02d.%03dZ' % (t[0], t[1], t[2], t[3], random.randint(0, 999)), 'service': s, 'level': 'debug' if e.endswith('debug') else 'info', 'event': e}
    if e == 'price_debug': o['dump'] = json.dumps([{'sku': random.randint(10 ** 6, 10 ** 7), 'price': random.randint(1000, 90000), 'rule': random.choice(['base', 'member', 'coupon'])} for _ in range(random.randint(25, 45))])
    elif e == 'session_refreshed': o['user'] = 'u%d' % random.randint(1, 99999)
    else: o.update({'user': 'u%d' % random.randint(1, 99999), 'took_ms': random.randint(1, 900)})
    return json.dumps(o, separators=(',', ':'))
while True:
    files = [[] for _ in range(4)]; size, cnt, size_plain = {}, {}, {}
    hot = random.choice(['session_refreshed', 'cart_viewed', 'query_served'])
    for f in range(4):
        dbg = random.randint(70, 110) if f >= 2 else random.randint(0, 6)  # 디버그 덤프는 며칠 전(gz 로 회전된 파일)에 몰려 있다
        for i in range(random.randint(2500, 3200)):
            s = random.choice(list(EV)); e = random.choice(EV[s][:2])
            if random.random() < 0.2: e = hot; s = [k for k in EV if hot in EV[k]][0]
            files[f].append((s, e))
        files[f] += [('search', 'price_debug')] * dbg
        random.shuffle(files[f])
    out = []
    for f in range(4):
        L = [line(s, e, (15 - f, 23 - (i * 24 // len(files[f])), random.randint(0, 59), random.randint(0, 59))) for i, (s, e) in enumerate(files[f])]
        L.sort(key=lambda x: x[:30])
        out.append(L)
        for l, (s, e) in zip(L, [(json.loads(x)['service'], json.loads(x)['event']) for x in L]):
            k = s + ' ' + e; size[k] = size.get(k, 0) + len(l) + 1; cnt[k] = cnt.get(k, 0) + 1
            if f < 2: size_plain[k] = size_plain.get(k, 0) + len(l) + 1
    top = sorted(size, key=lambda k: -size[k]); topc = max(cnt, key=lambda k: cnt[k]); topp = max(size_plain, key=lambda k: size_plain[k])
    if top[0] != topc and top[0] != topp and size[top[0]] > 1.1 * size[top[1]]: break
os.makedirs('/var/log/shop')
open('/var/log/shop/app.log', 'w').write('\n'.join(out[0]) + '\n'); open('/var/log/shop/app.log.1', 'w').write('\n'.join(out[1]) + '\n')
for f in (2, 3):
    with gzip.open('/var/log/shop/app.log.%d.gz' % f, 'wt') as g: g.write('\n'.join(out[f]) + '\n')
json.dump({'answer': top[0]}, open('/var/tmp/.lab_answer.json', 'w'))
''')

# ---------- 4 drop 단계
PT_API = """server:
  http_listen_port: 9080

positions:
  filename: /var/lib/promtail/positions.yaml

clients:
  - url: http://loki.example.com:3100/loki/api/v1/push

scrape_configs:
  - job_name: api
    static_configs:
      - targets: [localhost]
        labels:
          job: api
          host: web-1
          __path__: /var/log/api/app.log
    pipeline_stages:
      - json:
          expressions:
            level: level
            route: route
      - labels:
          level:
      - drop:
          source: level
          value: DEBUG
      - drop:
          expression: /metrics
"""
S4 = setup(r'''import json, os, random
R = ['/api/orders', '/api/cart', '/api/metrics/summary', '/api/users/me']
def make():
    out, keep = [], []
    for i in range(random.randint(500, 700)):
        x = random.random(); t = 'T10:%02d:%02d.%03dZ' % (i * 60 // 700, random.randint(0, 59), random.randint(0, 999))
        if x < 0.25: o = {'level': 'info', 'route': '/healthz', 'status': 200, 'msg': 'ok'}
        elif x < 0.35: o = {'level': 'info', 'route': '/metrics', 'status': 200, 'msg': 'scrape served'}
        elif x < 0.55: o = {'level': 'debug', 'route': random.choice(R), 'status': 200, 'msg': 'cache lookup'}
        elif x < 0.6: o = {'level': 'error', 'route': random.choice(R[:2]), 'status': 503, 'msg': 'upstream check of /healthz failed'}
        elif x < 0.68: o = {'level': 'info', 'route': '/api/metrics/summary', 'status': 200, 'msg': 'report built'}
        else: o = {'level': random.choice(['info', 'info', 'warn', 'error']), 'route': random.choice(R), 'status': random.choice([200, 200, 201, 404, 500]), 'msg': 'request done'}
        o = dict({'ts': '2026-12-15' + t}, **o); out.append(json.dumps(o, separators=(',', ':')))
        keep.append(o['level'] != 'debug' and o['route'] not in ('/healthz', '/metrics'))
    return out, keep
os.makedirs('/var/log/api'); os.makedirs('/var/lib/promtail', exist_ok=True)
a, ka = make(); b, kb = make()
open('/var/log/api/app.log', 'w').write('\n'.join(a) + '\n'); open('/var/tmp/.lab_api2.log', 'w').write('\n'.join(b) + '\n')
json.dump(ka, open('/var/tmp/.lab_keep1.json', 'w')); json.dump(kb, open('/var/tmp/.lab_keep2.json', 'w'))
open('/etc/promtail/config.yml', 'w').write(CFG)
'''.replace('CFG', repr(PT_API)))

# ---------- 5 스트림 폭증
PT_STREAM = """server:
  http_listen_port: 9080

positions:
  filename: /var/lib/promtail/positions.yaml

clients:
  - url: http://loki.example.com:3100/loki/api/v1/push

scrape_configs:
  - job_name: api
    static_configs:
      - targets: [localhost]
        labels:
          job: api
          host: web-1
          __path__: /var/log/api/access.log
    pipeline_stages:
      - json:
          expressions:
            level: level
            method: method
            route: route
            status: status
            user_id: user_id
            request_id: request_id
      - labels:
          level:
          method:
          route:
          status:
          user_id:
          request_id:
"""
S5 = setup(r'''import json, os, random
def hx(n): return ''.join(random.choice('0123456789abcdef') for _ in range(n))
RT = [('GET', '/api/products'), ('GET', '/api/products/{id}'), ('GET', '/api/cart'), ('POST', '/api/cart/items'), ('DELETE', '/api/cart/items/{id}'),
      ('POST', '/api/orders'), ('GET', '/api/orders/{id}'), ('PUT', '/api/users/me')]
while True:
    users = ['u%05d' % random.randint(1, 99999) for _ in range(random.randint(300, 500))]
    out, labs = [], []
    for i in range(random.randint(2500, 3200)):
        m, r = random.choice(RT); st = random.choice([200] * 10 + [201, 204, 400, 404, 500, 503] if m != 'GET' else [200] * 10 + [304, 404, 500])
        lv = 'error' if st >= 500 else 'warn' if st >= 400 else 'info'
        o = {'ts': '2026-12-15T11:%02d:%02d.%03dZ' % (i * 60 // 3200, random.randint(0, 59), random.randint(0, 999)), 'level': lv, 'method': m, 'route': r, 'status': st, 'dur_ms': random.randint(3, 900)}
        if random.random() < 0.85: o['user_id'] = random.choice(users)
        if random.random() < 0.9: o['request_id'] = hx(16)
        out.append(json.dumps(o, separators=(',', ':')))
        lab = {'job': 'api', 'host': 'web-1', 'level': lv, 'method': m, 'route': r, 'status': str(st)}
        lab.update({k: o[k] for k in ('user_id', 'request_id') if k in o}); labs.append(tuple(sorted(lab.items())))
    before = len(set(labs)); after = len({tuple(x for x in l if x[0] not in ('user_id', 'request_id')) for l in labs})
    keep_user = len({tuple(x for x in l if x[0] != 'request_id') for l in labs})
    if after < 400 and keep_user > 600 and before != len(out): break
os.makedirs('/var/log/api'); os.makedirs('/var/lib/promtail', exist_ok=True)
open('/var/log/api/access.log', 'w').write('\n'.join(out) + '\n')
open('/etc/promtail/config.yml', 'w').write(CFG)
open('/srv/logs/promtail.err', 'w').write('level=warn ts=2026-12-15T11:59:58.214Z caller=client.go:430 component=client host=loki.example.com:3100 msg="error sending batch, will retry" status=429 tenant= error="server returned HTTP status 429 Too Many Requests (429): Maximum active stream limit exceeded, reduce the number of active streams (reduce labels or reduce label values), or contact your Loki administrator to see if the limit can be increased, user: \'fake\'"\n')
json.dump({'before': before, 'lines': len(out)}, open('/var/tmp/.lab_answer.json', 'w'))
'''.replace('CFG', repr(PT_STREAM)))

b = SetBuilder(1219, '로그로 장애 좁히기: request_id 로 뒷단 따라가기, 여러 줄 로그 묶기, 저장소를 채운 로그, 버릴 줄만 버리기, 스트림 폭증',
               '로그 쪽 장애를 직접 풀어 봅니다. 게이트웨이의 502 를 request_id 로 뒷단 Pod 까지 따라가 범인 Pod 를 찾고, 스택 트레이스가 기록 여러 개로 쪼개지는 Promtail multiline 설정을 고칩니다. '
               '회전·압축된 로그까지 합쳐 저장소를 채운 로그를 바이트로 찾고, drop 단계로 헬스 체크와 debug 줄만 버리고, Loki 가 스트림 한도로 로그를 거부할 때 레이블을 줄입니다. '
               'Loki·Promtail 은 이 환경에 없어서 설정을 고치면 채점이 Promtail 단계 규칙을 진짜 로그 줄에 돌려 봅니다.',
               'linux', '관측', 146, 106, '🪵',
               [{"title": "Promtail 파이프라인 단계", "url": "https://grafana.com/docs/loki/latest/send-data/promtail/stages/"},
                {"title": "Promtail multiline 단계", "url": "https://grafana.com/docs/loki/latest/send-data/promtail/stages/multiline/"},
                {"title": "Promtail drop 단계", "url": "https://grafana.com/docs/loki/latest/send-data/promtail/stages/drop/"},
                {"title": "Loki 레이블과 카디널리티", "url": "https://grafana.com/docs/loki/latest/get-started/labels/cardinality/"},
                {"title": "LogQL 로그 쿼리", "url": "https://grafana.com/docs/loki/latest/query/log_queries/"}], 1219)
b.use_case = '장애 때 여러 서비스의 로그를 request_id 로 이어 보고, 수집 설정 때문에 로그가 쪼개지거나 넘치거나 거부되는 문제를 고칠 수 있어요.'

# 1
b.nt('게이트웨이의 502 를 request_id 로 뒷단 Pod 까지 따라가기',
     '주문 API 앞의 게이트웨이가 10시 20분쯤부터 가끔 **502** 를 돌려줍니다. 게이트웨이 로그는 `/srv/logs/gateway.log`, 주문 서비스 Pod 세 개의 로그는 `/srv/logs/orders/` 에 노드별 파일로 있습니다. '
     '게이트웨이 줄 끝의 `req_id=` 값이 주문 서비스 로그의 `"request_id"` 와 같은 값입니다.\n\n'
     '게이트웨이가 502 를 준 요청들을 주문 서비스 로그에서 찾아, **502 요청을 가장 많이 받았던 Pod** 의 이름(`"pod"` 값)과 그 Pod 가 받은 **502 요청 수**를 `/tmp/culprit.txt` 에 `Pod이름 요청수` 꼴로 쓰세요.\n\n'
     '- 주문 서비스는 요청 하나에 줄을 여러 개 남기기도 합니다. 줄 수가 아니라 **요청(request_id) 수**를 셉니다.\n'
     '- 주문 서비스 로그에 아예 없는 502 요청은 세지 않습니다.',
     '게이트웨이 줄은 공백으로 나누면 상태 코드가 여섯째 칸입니다. 502 줄의 id 목록을 파일로 만든 뒤 `grep -hFf 목록파일 로그들` 로 주문 서비스 줄을 고르고, '
     '`grep -o` 로 `"pod"` 와 `"request_id"` 값을 뽑아 `sort -u` 로 겹친 줄을 지운 다음 Pod 별로 세세요.',
     "awk '$6 == 502 { sub(/^req_id=/, \"\", $NF); print $NF }' /srv/logs/gateway.log > /tmp/ids502.lst\n"
     "wc -l < /tmp/ids502.lst\n"
     "grep -hFf /tmp/ids502.lst /srv/logs/orders/*.jsonl | head -n 5\n"
     "grep -hFf /tmp/ids502.lst /srv/logs/orders/*.jsonl \\\n"
     "  | sed 's/.*\"pod\": \"\\([^\"]*\\)\".*\"request_id\": \"\\([^\"]*\\)\".*/\\1 \\2/' | sort -u \\\n"
     "  | awk '{ n[$1]++ } END { for (p in n) print p, n[p] }' | sort -k2,2nr > /tmp/by_pod.txt\n"
     "cat /tmp/by_pod.txt\n"
     "head -n 1 /tmp/by_pod.txt > /tmp/culprit.txt\n"
     "cat /tmp/culprit.txt\n\n"
     "# 그 Pod 는 502 요청마다 'request started' 뒤에 아무 줄도 없다(일하던 프로세스가 죽어 연결이 끊김). 다른 Pod 의 502 는 뒷단 호출 실패를 기록하고 끝났다.\n"
     "# 게이트웨이가 요청 ID 를 만들어 헤더(X-Request-ID 등)로 넘기고 모든 서비스가 같은 이름으로 찍어야 이렇게 이어 볼 수 있다",
     S1,
     [chk('/tmp/culprit.txt 에 한 줄을 썼다', '[ "$(grep -c . /tmp/culprit.txt 2>/dev/null)" = 1 ]'),
      chk('Pod 와 요청 수가 맞다', run('exact', '/tmp/culprit.txt'))])

# 2
b.nt('스택 트레이스가 여러 기록으로 쪼개지는 multiline 설정 고치기',
     '주문 서비스(Java)의 로그 `/var/log/orders/app.log` 를 Promtail 이 Loki 로 보냅니다. 그런데 Grafana 에서 보면 예외 하나가 `java.lang....` 줄, `Caused by:` 줄 같은 **기록 여러 개로 쪼개져** 보입니다.\n\n'
     '`/etc/promtail/config.yml` 의 `multiline` 단계는 `firstline` 정규식에 맞는 줄이 나오면 새 기록을 시작하고, 맞지 않는 줄은 앞 기록에 붙입니다. '
     '정규식은 줄 **어디에서든** 맞으면 맞는 것으로 봅니다(Go 의 `MatchString`).\n\n'
     '`firstline` 을 고쳐 **`2026-12-15 09:01:02.345` 처럼 날짜와 시각으로 시작하는 줄에서만** 새 기록이 시작되게 하세요. 채점은 이 파일과, 같은 형식의 **다른 날짜** 로그를 고친 설정으로 묶어 봅니다. 다른 설정은 그대로 둡니다.',
     '예외 메시지 안에도 날짜가 들어 있는 줄이 있습니다. 줄 맨 앞을 뜻하는 `^` 를 붙이세요. 작은따옴표로 감싼 YAML 문자열 안에서는 `\\d` 를 그대로 쓸 수 있습니다(큰따옴표 안에서는 YAML 이 `\\d` 를 거부합니다).',
     "grep -nv '^[0-9]' /var/log/orders/app.log | head\n"
     "grep -c '^[0-9]\\{4\\}-' /var/log/orders/app.log\n"
     "sed -i \"s|^          firstline: .*|          firstline: '^[0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}'|\" /etc/promtail/config.yml\n"
     "grep -n firstline /etc/promtail/config.yml\n\n"
     "# '^\\S' 는 들여 쓰지 않은 줄을 모두 새 기록으로 본다. 예외 이름 줄과 Caused by 줄은 들여 쓰지 않아서 쪼개졌다.\n"
     "# ^ 없이 날짜만 찾으면 메시지 안에 날짜가 든 줄에서 또 쪼개진다. 바꾼 뒤에는 promtail -dry-run 이나 Grafana 에서 한 번 더 확인한다",
     S2,
     [chk('multiline 단계와 job 설정이 그대로 있다', run('multi', 'shape')),
      chk('app.log 의 기록이 시각으로 시작하는 줄마다 하나씩 묶인다', run('multi', 'here')),
      chk('다른 날짜의 로그도 맞게 묶인다', run('multi', 'other'))])

# 3
b.nt('로그 저장소를 채운 로그를 바이트로 찾기',
     '로그 저장소 사용량이 며칠 사이에 크게 늘었습니다. 쇼핑몰 서비스들이 함께 쓰는 로그가 `/var/log/shop/` 에 있습니다: 오늘 `app.log`, 어제 `app.log.1`, 그 전은 gzip 으로 압축된 `app.log.2.gz`, `app.log.3.gz`. '
     '한 줄이 JSON 하나이고 `"service"` 와 `"event"` 가 있습니다.\n\n'
     '네 파일 전체(압축을 푼 내용)에서 **(service, event) 짝마다 차지한 바이트**를 세어, 가장 많이 차지한 짝을 `/tmp/biggest.txt` 에 `service event` 꼴로 쓰세요. '
     '한 줄의 바이트는 줄 길이 + 줄바꿈 1 입니다. 로그는 모두 영문이라 글자 수와 바이트 수가 같습니다.',
     '줄 수가 가장 많은 짝과 바이트가 가장 많은 짝은 다를 수 있습니다. `zcat` 으로 압축 파일을 풀어 내용만 내보내고 `{ cat ...; zcat ...; } | awk ...` 로 한 번에 넘기세요. awk 의 `length($0)` 가 줄 길이입니다.',
     "cd /var/log/shop\n"
     "ls -l\n"
     "{ cat app.log app.log.1; zcat app.log.2.gz app.log.3.gz; } \\\n"
     "  | awk '{ match($0, /\"service\":\"[^\"]*\"/); s = substr($0, RSTART + 11, RLENGTH - 12)\n"
     "         match($0, /\"event\":\"[^\"]*\"/); e = substr($0, RSTART + 9, RLENGTH - 10)\n"
     "         b[s \" \" e] += length($0) + 1; n[s \" \" e]++ }\n"
     "       END { for (k in b) print b[k], n[k], k }' | sort -rn | head -n 5\n"
     "{ cat app.log app.log.1; zcat app.log.2.gz app.log.3.gz; } \\\n"
     "  | awk '{ match($0, /\"service\":\"[^\"]*\"/); s = substr($0, RSTART + 11, RLENGTH - 12)\n"
     "         match($0, /\"event\":\"[^\"]*\"/); e = substr($0, RSTART + 9, RLENGTH - 10)\n"
     "         b[s \" \" e] += length($0) + 1 }\n"
     "       END { for (k in b) print b[k], k }' | sort -rn | head -n 1 | cut -d' ' -f2- > /tmp/biggest.txt\n"
     "cat /tmp/biggest.txt\n\n"
     "# 줄 수는 적어도 한 줄에 큰 덤프를 싣는 debug 로그가 저장소를 채운다. 며칠 전에 켜 둔 debug 가 압축 파일 쪽에 몰려 있어서 오늘 파일만 보면 놓친다.\n"
     "# Loki 라면 sum by (service, event) (bytes_over_time({job=\"shop\"} | json [1d])) 로 같은 값을 볼 수 있다",
     S3,
     [chk('/tmp/biggest.txt 에 한 줄을 썼다', '[ "$(grep -c . /tmp/biggest.txt 2>/dev/null)" = 1 ]'),
      chk('바이트를 가장 많이 차지한 짝이다', run('exact', '/tmp/biggest.txt'))])

# 4
b.nt('drop 단계로 헬스 체크와 debug 줄만 버리기',
     '`/var/log/api/app.log` 를 보내는 Promtail 설정 `/etc/promtail/config.yml` 에 줄을 버리는 `drop` 단계가 두 개 있는데, 버려야 할 줄은 남고 남겨야 할 줄이 버려집니다.\n\n'
     '설정을 고쳐 다음과 같이 되게 하세요.\n\n'
     '- `level` 이 `debug` 인 줄은 버린다\n'
     '- `route` 가 정확히 `/healthz` 이거나 정확히 `/metrics` 인 줄(헬스 체크·스크레이프)은 버린다\n'
     '- 그 밖의 줄은 모두 남긴다 (예: `/api/metrics/summary` 경로, 메시지에 `/healthz` 라는 글자가 든 오류 줄)\n\n'
     '`drop` 단계는 `source`(앞 단계가 뽑은 값의 이름)와 `value`(값이 정확히 같으면 버림) 또는 `expression`(정규식이 맞으면 버림)으로 씁니다. `source` 가 없으면 `expression` 을 줄 전체에 맞춥니다. '
     '정규식은 값 **어디에서든** 맞으면 맞는 것으로 봅니다. 채점은 이 로그와 다른 로그에 고친 단계들을 돌려 봅니다.',
     '`grep -o` 로 로그에 찍힌 `level`·`route` 값을 먼저 보고 설정의 값과 한 글자씩 견줘 보세요. 정규식이 값 어디에서든 맞는다는 점도 기억하세요.',
     "grep -o '\"level\":\"[a-z]*\"' /var/log/api/app.log | sort | uniq -c\n"
     "grep -o '\"route\":\"[^\"]*\"' /var/log/api/app.log | sort | uniq -c\n"
     "sed -i '/^      - drop:/,$d' /etc/promtail/config.yml\n"
     "cat >> /etc/promtail/config.yml <<'EOF'\n"
     "      - drop:\n"
     "          source: level\n"
     "          value: debug\n"
     "      - drop:\n"
     "          source: route\n"
     "          expression: '^/(healthz|metrics)$'\n"
     "EOF\n"
     "tail -n 12 /etc/promtail/config.yml\n\n"
     "# 원래 설정은 value 가 로그 값과 대소문자가 달라 debug 줄이 남았고, 줄 전체에 /metrics 를 찾아 /api/metrics/summary 같은 줄도 버렸다.\n"
     "# source: route 로 뽑은 값에 value 를 쓰거나, 정규식을 ^...$ 로 묶어 값 전체와 맞춘다.\n"
     "# drop 단계는 Loki 로 보내기 전에 줄을 버려 저장량과 비용을 줄인다. 무엇을 버렸는지는 promtail 의 /metrics 에서\n"
     "# promtail_dropped_entries_total 로 보이니, drop_counter_reason 으로 이유를 달아 두면 나중에 확인하기 쉽다",
     S4,
     [chk('debug 줄이 버려진다', run('drop', 'debug')),
      chk('/healthz·/metrics 줄이 버려진다', run('drop', 'probe')),
      chk('남겨야 할 줄은 모두 남고 level 레이블도 남는다', run('drop', 'keep'))])

# 5
b.nt('스트림 한도에 걸린 Loki: 레이블을 줄여 스트림 수 낮추기',
     'Promtail 이 Loki 로 로그를 보내지 못하고 있습니다. 오류는 `/srv/logs/promtail.err` 에 있습니다. Loki 는 **레이블 값의 조합 하나를 스트림 하나**로 저장하는데, 이 테넌트의 활성 스트림 한도를 넘었습니다.\n\n'
     '1. 지금 설정(`/etc/promtail/config.yml`)으로 `/var/log/api/access.log` 를 보내면 **스트림이 몇 개** 생기는지 세어 `/tmp/streams.txt` 에 숫자만 쓰세요. '
     '스트림의 레이블은 `static_configs` 의 레이블(`job`, `host`)과 `labels` 단계가 붙이는 레이블입니다. 줄에 그 값이 없으면 그 레이블은 붙지 않습니다.\n'
     '2. 설정을 고쳐 스트림이 **500 개 이하**가 되게 하세요. 대시보드가 `level`, `method`, `route`, `status` 레이블을 쓰므로 이 넷은 남깁니다. 줄을 버리지는 않습니다.',
     '레이블 값의 종류를 레이블마다 세어 보세요(`grep -o \'"user_id":"[^"]*"\' 파일 | sort -u | wc -l`). 스트림 수는 줄마다 붙는 레이블 묶음을 한 줄 문자열로 만들어 `sort -u | wc -l` 로 셀 수 있습니다. '
     '값이 거의 모든 줄마다 다른 레이블은 레이블이 아니라 줄 안에서 찾는 값입니다.',
     "cat /srv/logs/promtail.err\n"
     "for k in level method route status user_id request_id; do printf '%s ' $k; grep -o \"\\\"$k\\\":[^,}]*\" /var/log/api/access.log | sort -u | wc -l; done\n"
     "# 줄마다 레이블 묶음(값이 없으면 빠짐)을 만들어 서로 다른 것만 센다\n"
     "awk '{ k = \"\"; n = split(\"level method route status user_id request_id\", L, \" \")\n"
     "       for (i = 1; i <= n; i++) if (match($0, \"\\\"\" L[i] \"\\\":[^,}]*\")) k = k \" \" substr($0, RSTART, RLENGTH)\n"
     "       print k }' /var/log/api/access.log | sort -u | wc -l > /tmp/streams.txt\n"
     "cat /tmp/streams.txt\n"
     "sed -i '/^          user_id:$/d; /^          request_id:$/d' /etc/promtail/config.yml\n"
     "sed -n '/labels:$/,$p' /etc/promtail/config.yml | tail -n 6\n\n"
     "# request_id·user_id 는 거의 줄마다 값이 달라 스트림을 줄 수만큼 만든다. 레이블로 두지 말고 LogQL 에서 {job=\"api\"} | json | user_id=\"u01234\" 처럼\n"
     "# 줄 안에서 찾는다(json 단계의 expressions 에서는 그대로 뽑아 두어도 레이블이 되지 않는다). 새 Loki 라면 structured_metadata 단계로 붙일 수도 있다",
     S5,
     [chk('지금 설정의 스트림 수가 맞다', run('streams', 'count')),
      chk('스트림이 500 개 이하이고 대시보드 레이블은 남는다', run('streams', 'fix'))])

b.choice('여러 서버의 로그 시각을 맞춰 보기 쉽게 남기기',
         '서버 수십 대와 여러 나라의 서비스 로그를 한곳에 모아 시간 순서로 맞춰 보려 합니다. 로그의 시각은 어떻게 남기는 것이 가장 좋을까요?',
         '모은 뒤에 사람이 따로 고쳐 계산하지 않아도 되는 방법을 고르세요.',
         ['UTC 로 맞추고 시간대 표시(Z)까지 함께 남긴다', '서버마다 현지 시간으로, 시간대 표시는 빼고 남긴다', '수집기가 받은 시각으로 바꿔서 한 기준으로 남긴다', '밀리초는 빼고 초 단위 시각까지만 짧게 남긴다'], 0,
         '모든 서버가 UTC 로 찍고 `2026-12-15T01:02:03.456Z` 처럼 시간대 표시를 붙이면 모은 뒤 그대로 정렬·비교할 수 있습니다. 현지 시간에 표시가 없으면 어느 시간대인지 알 길이 없고, '
         '수집기가 받은 시각은 전송 지연·묶음 전송 때문에 실제 사건 순서와 어긋납니다. 한 초에 수십 줄이 찍히는 서비스에서 밀리초를 빼면 순서를 가릴 수 없습니다. 화면에 보여 줄 때만 현지 시간으로 바꿉니다.')

b.fill('LogQL: JSON 로그에서 경로별 5xx 줄 수',
       'JSON 로그에서 상태 코드가 500 이상인 줄을 경로(`route`)별로 5분 동안 세는 LogQL 입니다. 빈칸을 고르세요.',
       '먼저 JSON 을 풀어 필드를 레이블처럼 쓸 수 있게 하고, 그 다음 숫자로 비교합니다.',
       'sum by (route) (count_over_time({job="api"} | {0} | status {1} 500 [5m]))',
       ['json', 'logfmt', 'line_format', '>=', '=~', '|='], [0, 3],
       '`| json` 은 JSON 줄의 필드(`route`, `status` 등)를 뽑아 그 줄의 레이블처럼 쓸 수 있게 합니다(`logfmt` 는 `key=value` 꼴 로그용). '
       '그 뒤 `| status >= 500` 처럼 레이블 필터로 숫자를 비교합니다. `|=` 는 줄 글자를 찾는 필터라 `|= "500"` 은 응답 시간이나 다른 숫자에 든 500 도 잡습니다. '
       '이렇게 뽑은 값은 쿼리할 때만 쓰이고 저장된 스트림 레이블이 되지 않아, 5번처럼 스트림이 늘지 않습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/logs
# 게이트웨이가 502 를 준 요청 번호만 모은다
grep '" 502 ' gateway.log | grep -o 'req_id=.*' | cut -d= -f2 > /tmp/ids.txt

# 그 번호가 든 줄에서 pod 와 request_id 만 뽑고, 한 요청의 여러 줄은 하나로 합친다(sort -u)
grep -hFf /tmp/ids.txt orders/*.jsonl | cut -d, -f2,4 | sort -u > /tmp/hits.txt
head -n 3 /tmp/hits.txt

# Pod 마다 요청 수를 센다. 가장 많은 것을 적는다
cut -d, -f1 /tmp/hits.txt | uniq -c
echo "orders-9e975e87f-rc8z5 13" > /tmp/culprit.txt

# 그 Pod 는 502 요청마다 'request started' 뒤에 아무 줄도 없다(일하던 프로세스가 죽어 연결이 끊김). 다른 Pod 의 502 는 뒷단 호출 실패를 기록하고 끝났다.
# 게이트웨이가 요청 ID 를 만들어 헤더(X-Request-ID 등)로 넘기고 모든 서비스가 같은 이름으로 찍어야 이렇게 이어 볼 수 있다''',
    2: '''grep -v '^[0-9]' /var/log/orders/app.log | head      # 앞 기록에 붙어야 하는 줄들

# 날짜와 시각으로 시작하는 줄만 첫 줄로 본다
```edit /etc/promtail/config.yml
           # 한 기록의 첫 줄을 알아보는 정규식
-          firstline: '^\\S'
+          firstline: '^\\d{4}-\\d{2}-\\d{2} \\d{2}:\\d{2}:\\d{2}'
```

# '^\\S' 는 들여 쓰지 않은 줄을 모두 새 기록으로 본다. 예외 이름 줄과 Caused by 줄은 들여 쓰지 않아서 쪼개졌다.
# ^ 없이 날짜만 찾으면 메시지 안에 날짜가 든 줄에서 또 쪼개진다. 바꾼 뒤에는 promtail -dry-run 이나 Grafana 에서 한 번 더 확인한다''',
    3: EX + '''cd /var/log/shop
ls -l; head -n 1 app.log

# 따옴표로 나누면 8번째 칸이 service, 16번째 칸이 event 다. 짝마다 줄 길이를 더한다 (zcat -f 는 압축하지 않은 파일도 읽는다)
zcat -f app.log* | awk -F'"' '{b[$8 " " $16] += length($0) + 1} END {for (k in b) print b[k], k}' | sort -rn | head -n 5
echo "search price_debug" > /tmp/biggest.txt

# 줄 수는 적어도 한 줄에 큰 덤프를 싣는 debug 로그가 저장소를 채운다. 며칠 전에 켜 둔 debug 가 압축 파일 쪽에 몰려 있어서 오늘 파일만 보면 놓친다.
# Loki 라면 sum by (service, event) (bytes_over_time({job="shop"} | json [1d])) 로 같은 값을 볼 수 있다''',
    4: '''grep -o '"level":"[a-z]*"' /var/log/api/app.log | sort | uniq -c        # 소문자 debug 다
grep -o '"route":"[^"]*"' /var/log/api/app.log | sort | uniq -c

# 줄 전체가 아니라 route 값에 맞추고, ^ 와 $ 로 묶어 정확히 같은 것만 고른다
```edit /etc/promtail/config.yml
       - drop:
           source: level
-          value: DEBUG
+          value: debug
       - drop:
-          expression: /metrics
+          source: route
+          expression: '^/(healthz|metrics)$'
```

# 원래 설정은 value 가 로그 값과 대소문자가 달라 debug 줄이 남았고, 줄 전체에 /metrics 를 찾아 /api/metrics/summary 같은 줄도 버렸다.
# source: route 로 뽑은 값에 value 를 쓰거나, 정규식을 ^...$ 로 묶어 값 전체와 맞춘다.
# drop 단계는 Loki 로 보내기 전에 줄을 버려 저장량과 비용을 줄인다. 무엇을 버렸는지는 promtail 의 /metrics 에서
# promtail_dropped_entries_total 로 보이니, drop_counter_reason 으로 이유를 달아 두면 나중에 확인하기 쉽다''',
    5: EX + '''cat /srv/logs/promtail.err
head -n 3 /var/log/api/access.log

# 레이블이 아닌 값(ts, dur_ms)을 지우고 서로 다른 줄만 세면 그것이 스트림 수다
sed 's/"ts":"[^"]*",//; s/"dur_ms":[0-9]*,*//' /var/log/api/access.log | sort -u | wc -l
echo 2987 > /tmp/streams.txt

# 줄마다 값이 다른 user_id, request_id 는 레이블에서 뺀다
```edit /etc/promtail/config.yml
           route:
           status:
-          user_id:
-          request_id:
```

# request_id·user_id 는 거의 줄마다 값이 달라 스트림을 줄 수만큼 만든다. 레이블로 두지 말고 LogQL 에서 {job="api"} | json | user_id="u01234" 처럼
# 줄 안에서 찾는다(json 단계의 expressions 에서는 그대로 뽑아 두어도 레이블이 되지 않는다). 새 Loki 라면 structured_metadata 단계로 붙일 수도 있다''',
})

if __name__ == '__main__':
    preview(b)
