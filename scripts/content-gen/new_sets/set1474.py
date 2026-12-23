import sys, os, base64, json; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1474: 관측 단원 144(관측 기초) 로그 기초 손연습 — 세트 1463(지표 고르기 손연습) 뒤에 둔다.
# 근거: 2026-12-17 관측 분야 보강 지시(로그 기초 손연습). 단원 144 의 실습(1215·1231·1452·1463)은 메트릭·trace 중심이고, 로그는 1452:3(JSON 필드로 거르기)·1463:6(샘플링)뿐이다.
#   로그를 "남기는 쪽"에서 정해야 할 것(필드 이름·수준, 서비스 사이 trace_id 잇기, 파일 회전 예산, 실행 중 수준 바꾸기, 개인정보 가리기)을 손으로 해 본다.
# 샌드박스 linux: 모두 진짜로 돈다. 2·3번은 서로 부르는 python 서비스 둘(front→back, 재시도 포함), 4·5·6번은 python logging 으로 파일에 쓰는 서비스(dictConfig, 관리 엔드포인트, Filter)다.
#   logrotate·journald 는 이미지에 없어 회전은 python logging 의 RotatingFileHandler 로 하고, logrotate 설정은 빈칸 퀴즈(8번)로만 다룬다.
# 비교한 세트: 1452:3(JSON 로그를 필드로 거르기 — 여기서는 서로 다른 세 형식을 한 형식으로 바꾸는 변환기를 쓰고 숨은 입력으로 채점),
#   1219:1(게이트웨이 502 를 request_id 로 뒷단 Pod 까지 따라가기, 미리 만든 로그 — 여기서는 진짜 두 서비스가 W3C traceparent 를 넘기게 고치고(2번),
#   같은 주문을 여러 번 눌러 생긴 요청들 가운데 실패한 하나의 trace 를 재시도 줄까지 모은다(3번)), 1215:4·1231:1(span 자료에서 끊긴 trace 찾기·이어 붙이기 — 로그가 아니라 trace 자료),
#   1453:3(회전 뒤 옛 파일을 붙든 수집기 — 여기서는 앱 쪽 회전 정책을 디스크 예산으로 정함), 1453:4(설정 level 을 HUP 으로 다시 읽어 서비스 전체 디버그 끄기 —
#   여기서는 관리 엔드포인트로 한 모듈 로거만 켜고, 명시 수준이 걸린 하위 로거까지 맞춤), 1219:4(수집기에서 줄 버리기), 1217:4(수집기 레이블).
#   새 각도: 같은 키 이름(time)이 서비스마다 다른 형(문자열·에포크 ms)인 함정과 수준 이름 대응표, traceparent 의 parent-id 는 자기 span_id,
#   RotatingFileHandler 의 maxBytes·backupCount 를 디스크 예산과 최소 보관량으로 계산, 로거 계층의 실효 수준, 마스킹 Filter 와 sed -i 뒤 열린 파일 함정.
# 값은 실행마다 무작위이고 정답은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다). 채점은 dash 에서 python3 로 돈다.


def b64(text): return base64.b64encode(text.encode()).decode()
def put(path, text): return f"echo {b64(text)} | base64 -d > {path}"


CHK = r'''import datetime, glob, hashlib, json, os, random, re, subprocess, sys, time, urllib.request, urllib.error
U = datetime.timezone.utc
def fail(msg): print(msg); sys.exit(1)
def ans(): return json.load(open('/var/tmp/.lab_answer.json'))
def http(url, t=3, data=None, headers=None, method=None):
    req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
    try:
        r = urllib.request.urlopen(req, timeout=t); return r.status, r.read().decode()
    except urllib.error.HTTPError as e: return e.code, e.read().decode()
    except Exception as e: fail('%s 에 연결하지 못했습니다: %s' % (url, e))
def size(p): return os.path.getsize(p) if os.path.exists(p) else 0
def after(p, off):
    if not os.path.exists(p): return ''
    f = open(p, errors='replace')
    if os.path.getsize(p) >= off: f.seek(off)
    return f.read()
def wait_for(p, off, pred, sec=1.5):
    t = ''
    for i in range(int(sec * 10)):
        t = after(p, off)
        if pred(t): return t
        time.sleep(0.1)
    return t
def pid_ok(pid, word):
    try: return word in open('/proc/%d/cmdline' % pid).read() and open('/proc/%d/stat' % pid).read().split(')')[1].split()[0] != 'Z'
    except OSError: return False

# ---------- 1 필드 통일
MSGS = ['결제 승인 요청', '재고 확인', '세션 만료', 'cache miss', '쿠폰 적용', '배송지 검증', 'retrying upstream', '영수증 발송']
JUNK = ['Traceback (most recent call last):', '  File "/app/api.py", line 42, in charge', 'ValueError: amount must be positive']
def gen_norm(rnd, n):
    base = datetime.datetime(2026, 12, 17, tzinfo=U) + datetime.timedelta(seconds=rnd.randint(0, 80000))
    used, rows = set(), []
    while len(rows) < n:
        ms = rnd.randint(0, 3600000)
        if ms in used: continue
        used.add(ms)
        t = base + datetime.timedelta(milliseconds=ms); k = t.microsecond // 1000
        svc = rnd.choice(['api', 'worker', 'billing']); lv = rnd.choice(['debug', 'info', 'info', 'warn', 'error', 'fatal'])
        msg = '%s %d' % (rnd.choice(MSGS), rnd.randint(1, 999))
        rid = None if rnd.random() < 0.15 else 'r-%08x' % rnd.getrandbits(32)
        iso = t.strftime('%Y-%m-%dT%H:%M:%S.') + '%03dZ' % k
        if svc == 'api':
            lt = t.astimezone(datetime.timezone(datetime.timedelta(hours=9)))
            d = {'time': lt.strftime('%Y-%m-%dT%H:%M:%S.') + '%03d+09:00' % k, 'lvl': lv.upper(), 'svc': 'api', 'msg': msg}
            if rid: d['rid'] = rid
        elif svc == 'worker':
            d = {'@timestamp': iso, 'severity': {'warn': 'warning', 'fatal': 'critical'}.get(lv, lv), 'service': 'worker', 'message': msg}
            if rid: d['request_id'] = rid
        else:
            d = {'level': {'debug': 20, 'info': 30, 'warn': 40, 'error': 50, 'fatal': 60}[lv], 'time': int(t.timestamp()) * 1000 + k, 'pid': rnd.randint(100, 999), 'hostname': 'bill-1', 'name': 'billing', 'msg': msg}
            if rid: d['reqId'] = rid
        items = list(d.items()); rnd.shuffle(items)
        rows.append((svc, json.dumps(dict(items), ensure_ascii=False), {'ts': iso, 'level': 'error' if lv == 'fatal' else lv, 'service': svc, 'msg': msg, 'request_id': rid}))
    return rows
def mk_norm():
    rows = gen_norm(random.Random(), 45)
    os.makedirs('/var/log/raw', exist_ok=True)
    for s in ('api', 'worker', 'billing'):
        ls = [r[1] for r in rows if r[0] == s]
        if s == 'api':
            i = random.randint(1, len(ls) - 1); ls[i:i] = JUNK
        open('/var/log/raw/%s.jsonl' % s, 'w').write('\n'.join(ls) + '\n')
    json.dump({'unified': sorted((r[2] for r in rows), key=lambda d: d['ts'])}, open('/var/tmp/.lab_answer.json', 'w'), ensure_ascii=False)
def parse_out(text, where):
    out = []
    for l in text.splitlines():
        if not l.strip(): continue
        try: out.append(json.loads(l))
        except ValueError: fail('%s 에 JSON 이 아닌 줄이 있습니다: %s' % (where, l[:120]))
    return out
def same(got, want, where):
    if len(got) != len(want): fail('%s: 줄 수가 %d 이어야 하는데 %d 입니다 (JSON 이 아닌 줄은 건너뛰고, 기록마다 한 줄)' % (where, len(want), len(got)))
    for g, w in zip(got, want):
        if not isinstance(g, dict) or sorted(g) != sorted(w): fail('%s: 키는 ts, level, service, msg, request_id 다섯 개여야 합니다. 받은 키: %s' % (where, sorted(g) if isinstance(g, dict) else g))
        for k in ('ts', 'level', 'service', 'msg', 'request_id'):
            if g[k] != w[k]: fail('%s: %s 가 다릅니다. 기대 %r, 받음 %r (기록: %s)' % (where, k, w[k], g[k], json.dumps(w, ensure_ascii=False)))
def t_norm(mode):
    if mode == 'file':
        if not os.path.exists('/var/log/unified.jsonl'): fail('/var/log/unified.jsonl 이 없습니다')
        same(parse_out(open('/var/log/unified.jsonl').read(), 'unified.jsonl'), ans()['unified'], 'unified.jsonl'); return
    if not os.path.exists('/root/normalize.py'): fail('/root/normalize.py 가 없습니다')
    rows = gen_norm(random.Random(), 60); inp = [r[1] for r in rows]
    i = random.randint(1, len(inp) - 1); inp[i:i] = JUNK
    try: r = subprocess.run(['python3', '/root/normalize.py'], input='\n'.join(inp) + '\n', capture_output=True, text=True, timeout=10)
    except subprocess.TimeoutExpired: fail('normalize.py 가 10초 안에 끝나지 않았습니다 (표준 입력을 끝까지 읽고 끝나야 합니다)')
    if r.returncode != 0: fail('normalize.py 가 오류로 끝났습니다: ' + r.stderr.strip()[-300:])
    same(parse_out(r.stdout, '새 입력의 출력'), [x[2] for x in rows], '새 입력')

# ---------- 2 traceparent 넘기기
def rows_of(p, off, key, val):
    out = []
    for l in after(p, off).splitlines():
        try: d = json.loads(l)
        except ValueError: continue
        if d.get(key) == val: out.append(d)
    return out
def t_prop(mode):
    if mode == 'back':
        if hashlib.sha256(open('/srv/lab/back.py', 'rb').read()).hexdigest() != ans()['back']: fail('back.py 가 바뀌었습니다. 고칠 곳은 front 입니다')
        return
    F, B = '/var/log/shop/front.log', '/var/log/shop/back.log'
    fo, bo = size(F), size(B)
    tid = '%032x' % random.getrandbits(128); par = '%016x' % random.getrandbits(64)
    o1, o2 = 'chk%06d' % random.randint(0, 999999), 'chk%06d' % random.randint(0, 999999)
    st, _ = http('http://127.0.0.1:8201/order/' + o1, headers={'traceparent': '00-%s-%s-01' % (tid, par)})
    if st != 200: fail('front 가 %s 를 돌려줍니다' % st)
    http('http://127.0.0.1:8201/order/' + o2)
    time.sleep(0.3)
    for o, given in ((o1, True), (o2, False)):
        f = [d for d in rows_of(F, fo, 'order', o) if d.get('msg') == 'order handled']; b = rows_of(B, bo, 'order', o)
        if len(f) != 1 or not b: fail('주문 %s 의 front·back 로그 줄을 찾지 못했습니다' % o)
        f = f[0]; what = 'traceparent 를 받은 요청' if given else 'traceparent 없이 들어온 요청'
        if given and (f.get('trace_id') != tid or f.get('parent_id') != par): fail('front 가 들어온 traceparent 를 이어받지 않습니다')
        for d in b:
            if d.get('trace_id') != f.get('trace_id'): fail('%s: back 로그의 trace_id 가 front 와 다릅니다' % what)
            if d.get('parent_id') != f.get('span_id'): fail('%s: back 의 parent_id 가 front 의 span_id 가 아닙니다 (받은 traceparent 를 그대로 넘기면 front 를 건너뛴 trace 가 됩니다)' % what)

# ---------- 3 한 요청의 로그 모으기
def t_trace(mode):
    p = '/tmp/trace.log'
    if not os.path.exists(p): fail(p + ' 이 없습니다')
    got = [l.strip() for l in open(p) if l.strip()]; want = ans()['lines']
    if sorted(got) != sorted(want):
        miss = len(set(want) - set(got)); extra = len(set(got) - set(want))
        fail('모은 줄이 다릅니다 (빠진 줄 %d, 다른 요청의 줄 %d)' % (miss, extra))
    if got != want: fail('줄은 맞지만 ts 순서가 아닙니다')

# ---------- 4 회전 예산
MiB = 1048576
def t_rot(mode):
    try: c = json.load(open('/etc/app4/logging.json'))
    except Exception as e: fail('logging.json 을 읽지 못했습니다: %s' % e)
    hs = [(n, h) for n, h in (c.get('handlers') or {}).items() if h.get('filename') == '/var/log/app4/app.log']
    if len(hs) != 1: fail('/var/log/app4/app.log 에 쓰는 핸들러가 하나여야 합니다')
    n, h = hs[0]
    if n not in ((c.get('root') or {}).get('handlers') or []): fail('root 로거가 그 핸들러를 쓰지 않습니다')
    if h.get('class') != 'logging.handlers.RotatingFileHandler': fail('크기로 회전하는 핸들러(logging.handlers.RotatingFileHandler)가 아닙니다')
    mb, bc = h.get('maxBytes'), h.get('backupCount')
    if not isinstance(mb, int) or not isinstance(bc, int) or mb <= 0 or bc <= 0: fail('maxBytes·backupCount 가 0 보다 큰 정수가 아닙니다')
    if mb > 4 * MiB: fail('파일 하나가 4 MiB 를 넘을 수 있습니다')
    if (bc + 1) * mb > 20 * MiB: fail('파일을 모두 합치면 20 MiB 를 넘을 수 있습니다')
    if bc * mb < 12 * MiB: fail('회전 직후에 남는 지난 로그가 12 MiB 보다 적습니다')
    if mode == 'conf': return
    burst = -(-(bc + 1) * mb // MiB) + 3
    st, _ = http('http://127.0.0.1:8401/burst?mb=%d' % burst, t=12)
    if st != 200: fail('앱이 /burst 에 %s 를 돌려줍니다' % st)
    fs = glob.glob('/var/log/app4/app.log*')
    big = [f for f in fs if os.path.getsize(f) > mb]
    if big: fail('maxBytes 보다 큰 파일이 있습니다: %s (앱을 새 설정으로 다시 띄웠나요?)' % ', '.join(sorted(big)))
    tot = sum(os.path.getsize(f) for f in fs)
    if len(fs) > bc + 1: fail('파일이 %d 개라 backupCount+1 보다 많습니다' % len(fs))
    if tot > 20 * MiB: fail('폴더 합이 20 MiB 를 넘습니다 (%d 바이트)' % tot)
    if tot < 12 * MiB: fail('남은 로그가 12 MiB 보다 적습니다 (%d 바이트)' % tot)

# ---------- 5 한 모듈만 디버그
def t_lv(mode):
    a = ans()
    if not pid_ok(a['pid'], 'app5.py'): fail('원래 프로세스(PID %d)가 없습니다. 다시 띄우지 말고 실행 중에 바꾸세요' % a['pid'])
    st, body = http('http://127.0.0.1:8502/admin/loggers')
    try: L = json.loads(body)
    except ValueError: fail('관리 엔드포인트가 JSON 을 주지 않습니다')
    want = {'root': 'INFO', 'app.http': 'INFO', 'app.cache': 'INFO', 'app.db': 'DEBUG', 'app.db.pool': 'DEBUG'}
    for n, w in want.items():
        got = (L.get(n) or {}).get('effective')
        if got != w: fail('%s 의 실제 수준이 %s 입니다 (%s 이어야 합니다)' % (n, got, w))
    if mode == 'state': return
    P = '/var/log/app5/app.log'; off = size(P); item = random.randint(10000, 99999)
    http('http://127.0.0.1:8501/item/%d' % item)
    t = wait_for(P, off, lambda t: ('id=%d' % item) in t and 'DEBUG app.db.pool' in t)
    if not re.search(r'DEBUG app\.db .*id=%d' % item, t): fail('app.db 의 디버그 줄(쿼리)이 로그에 없습니다')
    if 'DEBUG app.db.pool' not in t: fail('app.db.pool 의 디버그 줄이 로그에 없습니다')
    for n in ('app.http', 'app.cache'):
        if 'DEBUG %s ' % n in t: fail(n + ' 의 디버그 줄까지 나옵니다')

# ---------- 6 개인정보 가리기
def masks(r):
    loc, dom = r['email'].split('@')
    ph = r['phone'].split('-'); d = re.sub(r'\D', '', r['card'])
    return ['%s***@%s' % (loc[0], dom), '%s-****-%s' % (ph[0], ph[2]), '****-****-****-%s' % d[12:]]
def leaks(text, r):
    bad = []
    if r['email'] in text: bad.append('이메일 ' + r['email'])
    if r['phone'] in text: bad.append('전화번호 ' + r['phone'])
    if re.sub(r'\D', '', r['card']) in re.sub(r'[- ]', '', text): bad.append('카드 번호')
    return bad
def gen_pii(rnd):
    loc = rnd.choice(['kim', 'lee', 'park', 'choi', 'jung', 'han']) + rnd.choice(['.', '_', '']) + rnd.choice(['minsu', 'jiyoon', 'dev', 'ops', 'hana']) + str(rnd.randint(1, 99))
    card = '%04d%04d%04d%04d' % tuple(rnd.randint(1000, 9999) for i in range(4))
    if rnd.random() < 0.5: card = '-'.join(card[i:i + 4] for i in (0, 4, 8, 12))
    return {'email': loc + '@' + rnd.choice(['example.com', 'example.org', 'mail.example.net']), 'phone': '010-%d-%04d' % (rnd.randint(100, 9999), rnd.randint(0, 9999)),
            'card': card, 'plan': rnd.choice(['free', 'pro', 'team'])}
def signup(r):
    import urllib.parse
    return http('http://127.0.0.1:8601/signup?' + urllib.parse.urlencode(r))[0]
def t_pii(mode):
    P = '/var/log/app6/app.log'
    if mode == 'old':
        if not os.path.exists(P): fail(P + ' 이 없습니다')
        t = open(P, errors='replace').read(); old = ans()['old']
        if t.count('signup ') < len(old): fail('예전 signup 줄이 %d 개보다 적습니다. 지우지 말고 가리세요' % len(old))
        for r in old:
            b = leaks(t, r)
            if b: fail('예전 로그에 아직 개인정보가 있습니다: ' + b[0])
            for m in masks(r):
                if m not in t: fail('예전 로그에 가린 값 %s 이 없습니다' % m)
        return
    rnd = random.Random()
    for i in range(3):
        r = gen_pii(rnd); off = size(P)
        if signup(r) != 200: fail('앱이 /signup 에 200 을 돌려주지 않습니다')
        t = wait_for(P, off, lambda t: r['plan'] in t and 'signup' in t)
        if 'signup' not in t: fail('새 signup 줄이 ' + P + ' 에 써지지 않습니다 (sed -i 처럼 파일을 새로 만들었다면 앱은 옛 파일에 계속 씁니다)')
        b = leaks(t, r)
        if b: fail('새 로그에 개인정보가 그대로 남습니다: ' + b[0] + ' (고친 뒤 앱을 다시 띄웠나요?)')
        for m in masks(r):
            if m not in t: fail('새 로그에 가린 값 %s 가 없습니다 (입력: %s)' % (m, json.dumps(r, ensure_ascii=False)))

if __name__ == '__main__':
    t = sys.argv[1]; m = sys.argv[2] if len(sys.argv) > 2 else ''
    {'mk_norm': lambda m: mk_norm(), 'norm': t_norm, 'prop': t_prop, 'trace': t_trace, 'rot': t_rot, 'lv': t_lv, 'pii': t_pii}[t](m)
'''

PREP = ("cd /; pkill -f '^python3 /srv/lab/' 2>/dev/null; sleep 0.3; rm -rf /srv/lab /var/log/raw /var/log/unified.jsonl /var/log/shop /var/log/app4 /var/log/app5 /var/log/app6 /etc/app4 /etc/app6 "
        "/root/normalize.py /tmp/trace.log /var/tmp/.lab_*; mkdir -p /srv/lab; " + put('/var/tmp/.lab_chk.py', CHK))

PY = r'''import base64, json, os, random, socket, subprocess, sys, time, urllib.request, urllib.error
def W(p, b, mode=0o644):
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w').write(base64.b64decode(b).decode()); os.chmod(p, mode)
def start(args, port=None, pidfile=None, out='/dev/null'):
    p = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=open(out, 'a'), stderr=subprocess.STDOUT, start_new_session=True)
    if pidfile: open(pidfile, 'w').write('%d\n' % p.pid)
    if port:
        for i in range(60):
            try: socket.create_connection(('127.0.0.1', port), 1).close(); return p.pid
            except OSError: time.sleep(0.1)
        raise SystemExit('port %d did not open' % port)
    return p.pid
def get(url, headers=None):
    try: return urllib.request.urlopen(urllib.request.Request(url, headers=headers or {}), timeout=5).status
    except urllib.error.HTTPError as e: return e.code
'''


def setup(py, files=()):
    body = PY + ''.join(f"W({p!r}, {b64(t)!r}, {m})\n" for p, t, m in files) + py
    return PREP + ' && ' + put('/var/tmp/.s.py', body) + ' && python3 /var/tmp/.s.py; rc=$?; rm -f /var/tmp/.s.py; exit $rc'


def run(task, arg=''):
    return f'python3 /var/tmp/.lab_chk.py {task} {arg}'.strip()


# ---------- 2·3 front·back
FRONT = r'''import datetime, json, random, re, threading, urllib.error, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
# 주문 서비스(front, 8201). /order/주문번호 를 받으면 재고 서비스(back, 8202)를 부르고, 실패하면 3번까지 부른다
LOG = open('/var/log/shop/front.log', 'a', buffering=1); LK = threading.Lock()
def log(**kw):
    d = {'ts': datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%S.%fZ'), 'service': 'front'}; d.update(kw)
    with LK: LOG.write(json.dumps(d) + '\n')
TP = re.compile(r'^00-([0-9a-f]{32})-([0-9a-f]{16})-0[01]$')  # W3C traceparent: 00-trace_id-부모span_id-플래그
def call_back(order, trace_id, span_id):
    HEADERS
    req = urllib.request.Request('http://127.0.0.1:8202/stock/' + order, headers=headers)
    try: return urllib.request.urlopen(req, timeout=2).status
    except urllib.error.HTTPError as e: return e.code
    except OSError: return 599
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if not self.path.startswith('/order/'):
            self.send_response(404); self.end_headers(); return
        order = self.path.split('/')[2]
        m = TP.match(self.headers.get('traceparent', ''))
        trace_id, parent_id = (m.group(1), m.group(2)) if m else ('%032x' % random.getrandbits(128), None)
        span_id = '%016x' % random.getrandbits(64)  # 이 서비스가 이 요청을 처리하는 구간(span)의 id
        log(level='info', msg='order received', trace_id=trace_id, span_id=span_id, parent_id=parent_id, order=order)
        for attempt in (1, 2, 3):
            st = call_back(order, trace_id, span_id)
            if st == 200: break
            log(level='warn', msg='stock call failed', trace_id=trace_id, span_id=span_id, order=order, attempt=attempt, status=st)
        code = 200 if st == 200 else 502
        log(level='info' if code == 200 else 'error', msg='order handled', trace_id=trace_id, span_id=span_id, parent_id=parent_id, order=order, status=code)
        self.send_response(code); self.send_header('Content-Length', '0'); self.end_headers()
ThreadingHTTPServer(('127.0.0.1', 8201), H).serve_forever()
'''
FRONT_BUG = FRONT.replace('HEADERS', 'headers = {}  # 뒷단으로 보낼 헤더')
FRONT_OK = FRONT.replace('HEADERS', "headers = {'traceparent': '00-%s-%s-01' % (trace_id, span_id)}  # 뒷단으로 보낼 헤더")
BACK = r'''import datetime, json, random, re, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
# 재고 서비스(back, 8202). 들어온 traceparent 가 있으면 그 trace 를 잇고, 없으면 새 trace 를 시작한다
LOG = open('/var/log/shop/back.log', 'a', buffering=1); LK = threading.Lock()
FAIL = float(sys.argv[1]) if len(sys.argv) > 1 else 0.0  # 재고 DB 가 가끔 시간 초과를 내는 비율
def log(**kw):
    d = {'ts': datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%S.%fZ'), 'service': 'back'}; d.update(kw)
    with LK: LOG.write(json.dumps(d) + '\n')
TP = re.compile(r'^00-([0-9a-f]{32})-([0-9a-f]{16})-0[01]$')
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        m = TP.match(self.headers.get('traceparent', ''))
        trace_id, parent_id = (m.group(1), m.group(2)) if m else ('%032x' % random.getrandbits(128), None)
        span_id = '%016x' % random.getrandbits(64)
        order = self.path.rsplit('/', 1)[-1]
        time.sleep(random.uniform(0.005, 0.03))
        code = 503 if random.random() < FAIL else 200
        log(level='info' if code == 200 else 'error', msg='stock checked' if code == 200 else 'stock db timeout', trace_id=trace_id, span_id=span_id, parent_id=parent_id, order=order, status=code)
        self.send_response(code); self.send_header('Content-Length', '0'); self.end_headers()
ThreadingHTTPServer(('127.0.0.1', 8202), H).serve_forever()
'''
START_SHOP = '''#!/bin/sh
# front·back 을 다시 띄운다 (떠 있으면 먼저 끈다)
for n in front back; do [ -f /run/$n.pid ] && kill "$(cat /run/$n.pid)" 2>/dev/null; done; sleep 0.5
setsid python3 /srv/lab/back.py FAIL </dev/null >>/var/log/shop/back.err 2>&1 &
echo $! > /run/back.pid
setsid python3 /srv/lab/front.py </dev/null >>/var/log/shop/front.err 2>&1 &
echo $! > /run/front.pid
sleep 0.7
'''
SHOP_START = r'''
os.makedirs('/var/log/shop', exist_ok=True)
start(['python3', '/srv/lab/back.py', 'FAIL'], 8202, '/run/back.pid', '/var/log/shop/back.err')
start(['python3', '/srv/lab/front.py'], 8201, '/run/front.pid', '/var/log/shop/front.err')
'''
S2 = setup(SHOP_START.replace('FAIL', '0') + r'''
import hashlib
for i in range(6):
    tp = {'traceparent': '00-%032x-%016x-01' % (random.getrandbits(128), random.getrandbits(64))} if i % 2 else {}
    get('http://127.0.0.1:8201/order/O-%04d' % random.randint(1000, 9999), tp)
json.dump({'back': hashlib.sha256(open('/srv/lab/back.py', 'rb').read()).hexdigest()}, open('/var/tmp/.lab_answer.json', 'w'))
''', [('/srv/lab/front.py', FRONT_BUG, '0o644'), ('/srv/lab/back.py', BACK, '0o644'), ('/srv/lab/start-shop.sh', START_SHOP.replace('FAIL', '0'), '0o755')])

S3 = setup(SHOP_START.replace('FAIL', '0.3') + r'''
from concurrent.futures import ThreadPoolExecutor
orders = ['O-%04d' % x for x in random.sample(range(1000, 9999), 25)]
pick = None
for rnd in range(10):
    with ThreadPoolExecutor(8) as ex: list(ex.map(lambda o: get('http://127.0.0.1:8201/order/' + o), [random.choice(orders) for i in range(160)]))
    time.sleep(0.3)
    hs = [json.loads(l) for l in open('/var/log/shop/front.log') if '"order handled"' in l]
    for o in orders:
        mine = [h for h in hs if h['order'] == o]
        bad = [h for h in mine if h['status'] == 502]
        if len(bad) == 1 and len(mine) >= 3: pick = (o, bad[0]['trace_id']); break
    if pick: break
assert pick, 'no complaint candidate'
key = '"trace_id": "%s"' % pick[1]
lines = [l.strip() for f in ('/var/log/shop/front.log', '/var/log/shop/back.log') for l in open(f) if key in l]
lines.sort(key=lambda l: json.loads(l)['ts'])
json.dump({'lines': lines}, open('/var/tmp/.lab_answer.json', 'w'))
open('/srv/lab/COMPLAINT', 'w').write('주문 %s: 고객이 "주문 실패(502)" 화면을 봤다고 합니다. 같은 주문 버튼을 여러 번 눌렀다고 합니다.\n' % pick[0])
''', [('/srv/lab/front.py', FRONT_OK, '0o644'), ('/srv/lab/back.py', BACK, '0o644'), ('/srv/lab/start-shop.sh', START_SHOP.replace('FAIL', '0.3'), '0o755')])

# ---------- 4 회전
APP4 = r'''import json, logging, logging.config, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
# 리포트 서비스(8401). 로그 설정은 시작할 때 /etc/app4/logging.json 에서 한 번 읽는다
logging.config.dictConfig(json.load(open('/etc/app4/logging.json')))
log = logging.getLogger('app')
PAD = 'x' * 960
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        u = urllib.parse.urlparse(self.path); q = urllib.parse.parse_qs(u.query)
        if u.path == '/burst':  # 부하 흉내: 약 1 KiB 짜리 줄을 mb MiB 만큼 남긴다
            for i in range(int(float(q.get('mb', ['1'])[0]) * 1024)): log.info('report row %07d %s', i, PAD)
        else:
            log.info('GET %s', u.path)
        self.send_response(200); self.send_header('Content-Length', '0'); self.end_headers()
ThreadingHTTPServer(('127.0.0.1', 8401), H).serve_forever()
'''
LOG4 = {"version": 1, "disable_existing_loggers": False,
        "formatters": {"plain": {"format": "%(asctime)s %(levelname)s %(name)s %(message)s"}},
        "handlers": {"file": {"class": "logging.FileHandler", "filename": "/var/log/app4/app.log", "formatter": "plain"}},
        "root": {"level": "INFO", "handlers": ["file"]}}
START4 = '''#!/bin/sh
# 리포트 서비스를 다시 띄운다 (로그 설정은 시작할 때만 읽는다)
[ -f /run/app4.pid ] && kill "$(cat /run/app4.pid)" 2>/dev/null; sleep 0.5
setsid python3 /srv/lab/app4.py </dev/null >>/var/log/app4.err 2>&1 &
echo $! > /run/app4.pid
sleep 0.7
'''
S4 = setup(r'''
os.makedirs('/var/log/app4', exist_ok=True)
open('/var/log/app4/app.log', 'w').write(('2026-12-16 23:59:59,000 INFO app report row 0000000 ' + 'x' * 960 + '\n') * 2000)
start(['python3', '/srv/lab/app4.py'], 8401, '/run/app4.pid', '/var/log/app4.err')
''', [('/srv/lab/app4.py', APP4, '0o644'), ('/etc/app4/logging.json', json.dumps(LOG4, indent=2) + '\n', '0o644'), ('/srv/lab/start-app4.sh', START4, '0o755')])

# ---------- 5 한 모듈만 디버그
APP5 = r'''import json, logging, random, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
# 상품 서비스. 8501 은 손님 요청, 8502 는 안쪽 관리용(로거 수준 보기·바꾸기)
logging.basicConfig(filename='/var/log/app5/app.log', level=logging.INFO, format='%(asctime)s %(levelname)s %(name)s %(message)s')
logging.getLogger('app.db.pool').setLevel(logging.WARNING)  # 커넥션 풀 잡음이 많아 예전에 WARNING 으로 묶어 두었다
http, cache, db, pool = (logging.getLogger(n) for n in ('app.http', 'app.cache', 'app.db', 'app.db.pool'))
NAMES = ['root', 'app', 'app.http', 'app.cache', 'app.db', 'app.db.pool']
def lg(n): return logging.getLogger() if n == 'root' else logging.getLogger(n)
class Shop(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        i = self.path.rsplit('/', 1)[-1]
        http.debug('headers %s', dict(self.headers))
        cache.debug('miss key=item:%s', i)
        pool.debug('borrow conn=%d idle=%d', random.randint(1, 8), random.randint(0, 4))
        t = random.randint(2, 40); db.debug('SELECT name, price FROM item WHERE id=%s took %dms', i, t)
        http.info('GET %s 200', self.path)
        b = json.dumps({'id': i}).encode()
        self.send_response(200); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
class Admin(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def reply(self, code, obj):
        b = (json.dumps(obj, indent=2) + '\n').encode()
        self.send_response(code); self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def state(self):
        return {n: {'configured': logging.getLevelName(lg(n).level) if lg(n).level else None, 'effective': logging.getLevelName(lg(n).getEffectiveLevel())} for n in NAMES}
    def do_GET(self):
        if self.path.rstrip('/') == '/admin/loggers': return self.reply(200, self.state())
        self.reply(404, {'error': 'GET /admin/loggers, POST /admin/loggers/<이름> {"level": "DEBUG"}'})
    def do_POST(self):
        n = self.path.rstrip('/').split('/admin/loggers/')[-1] if self.path.startswith('/admin/loggers/') else None
        if n not in NAMES: return self.reply(404, {'error': '모르는 로거입니다', 'loggers': NAMES})
        try: lv = json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)) or b'{}').get('level')
        except ValueError: return self.reply(400, {'error': '본문은 {"level": "DEBUG"} 꼴의 JSON 입니다'})
        if lv is not None and lv not in ('DEBUG', 'INFO', 'WARNING', 'ERROR'): return self.reply(400, {'error': 'level 은 DEBUG, INFO, WARNING, ERROR, null 가운데 하나입니다'})
        lg(n).setLevel(lv or logging.NOTSET); logging.getLogger('app').warning('logger %s level set to %s', n, lv)
        self.reply(200, self.state()[n])
threading.Thread(target=ThreadingHTTPServer(('127.0.0.1', 8502), Admin).serve_forever, daemon=True).start()
ThreadingHTTPServer(('127.0.0.1', 8501), Shop).serve_forever()
'''
S5 = setup(r'''
os.makedirs('/var/log/app5', exist_ok=True)
pid = start(['python3', '/srv/lab/app5.py'], 8501, '/run/app5.pid', '/var/log/app5.err')
for i in range(3): get('http://127.0.0.1:8501/item/%d' % random.randint(100, 999))
json.dump({'pid': pid}, open('/var/tmp/.lab_answer.json', 'w'))
''', [('/srv/lab/app5.py', APP5, '0o644')])

# ---------- 6 개인정보 가리기
APP6 = r'''import json, logging, logging.config, sys, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
sys.path.insert(0, '/srv/lab')  # labmask.py 를 찾는 곳
# 가입 서비스(8601). 로그 설정은 시작할 때 /etc/app6/logging.json 에서 한 번 읽는다
logging.config.dictConfig(json.load(open('/etc/app6/logging.json')))
log = logging.getLogger('signup')
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        u = urllib.parse.urlparse(self.path); q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
        if u.path != '/signup':
            self.send_response(404); self.end_headers(); return
        log.info('signup email=%s phone=%s card=%s plan=%s', q.get('email'), q.get('phone'), q.get('card'), q.get('plan'))
        self.send_response(200); self.send_header('Content-Length', '0'); self.end_headers()
ThreadingHTTPServer(('127.0.0.1', 8601), H).serve_forever()
'''
MASK0 = '''import logging
# 로그에 남기 전에 기록(record)을 고치는 필터. logging.json 의 file 핸들러에 걸려 있다


class MaskFilter(logging.Filter):
    def filter(self, record):
        # TODO: 개인정보 가리기
        return True
'''
LOG6 = {"version": 1, "disable_existing_loggers": False,
        "filters": {"mask": {"()": "labmask.MaskFilter"}},
        "formatters": {"plain": {"format": "%(asctime)s %(levelname)s %(name)s %(message)s"}},
        "handlers": {"file": {"class": "logging.FileHandler", "filename": "/var/log/app6/app.log", "formatter": "plain", "filters": ["mask"]}},
        "root": {"level": "INFO", "handlers": ["file"]}}
START6 = '''#!/bin/sh
# 가입 서비스를 다시 띄운다 (labmask.py 와 로그 설정은 시작할 때만 읽는다)
[ -f /run/app6.pid ] && kill "$(cat /run/app6.pid)" 2>/dev/null; sleep 0.5
setsid python3 /srv/lab/app6.py </dev/null >>/var/log/app6.err 2>&1 &
echo $! > /run/app6.pid
sleep 0.7
'''
S6 = setup(r'''
import importlib.machinery, urllib.parse
C = importlib.machinery.SourceFileLoader('chk', '/var/tmp/.lab_chk.py').load_module()
os.makedirs('/var/log/app6', exist_ok=True)
start(['python3', '/srv/lab/app6.py'], 8601, '/run/app6.pid', '/var/log/app6.err')
old = [C.gen_pii(random) for i in range(random.randint(25, 35))]
for r in old: get('http://127.0.0.1:8601/signup?' + urllib.parse.urlencode(r))
json.dump({'old': old}, open('/var/tmp/.lab_answer.json', 'w'))
''', [('/srv/lab/app6.py', APP6, '0o644'), ('/srv/lab/labmask.py', MASK0, '0o644'), ('/etc/app6/logging.json', json.dumps(LOG6, indent=2) + '\n', '0o644'), ('/srv/lab/start-app6.sh', START6, '0o755')])

S1 = setup("subprocess.run(['python3', '/var/tmp/.lab_chk.py', 'mk_norm'], check=True)\n")

b = SetBuilder(1474, '로그 기초 손연습: 세 형식을 한 형식으로, 서비스 사이 trace_id 잇기, 한 요청의 로그 모으기, 디스크 예산에 맞춘 회전, 한 모듈만 디버그, 개인정보 가리기',
               '로그를 "남기는 쪽"에서 정해야 할 것들을 진짜로 도는 서비스에서 직접 해 봅니다. 서비스마다 다른 필드 이름과 수준 이름을 한 형식으로 바꾸고, 서로 부르는 두 서비스가 W3C traceparent 로 trace_id 를 잇게 고치고, '
               '여러 번 눌린 주문 가운데 실패한 요청 하나의 로그를 재시도까지 모으고, 디스크 예산에 맞춰 파일 회전을 정하고, 실행 중인 서비스에서 한 모듈만 디버그를 켜고, 개인정보를 가린 채 로그를 남기게 고칩니다.',
               'linux', '관측', 144, 1474, '📜',
               [{"title": "W3C Trace Context (traceparent)", "url": "https://www.w3.org/TR/trace-context/"},
                {"title": "Python logging.handlers.RotatingFileHandler", "url": "https://docs.python.org/3/library/logging.handlers.html#rotatingfilehandler"},
                {"title": "Python logging 로거 계층과 수준", "url": "https://docs.python.org/3/library/logging.html#logger-objects"},
                {"title": "OpenTelemetry 로그 데이터 모델 (SeverityNumber)", "url": "https://opentelemetry.io/docs/specs/otel/logs/data-model/"}], 1474)
b.use_case = '서비스 로그를 한 형식으로 맞추고, 요청 하나의 로그를 여러 서비스에서 모을 수 있게 만들고, 회전·수준·개인정보를 운영 중에 안전하게 다룰 수 있어요.'

# 1
b.nt('세 서비스의 로그를 한 형식으로 바꾸는 변환기 쓰기',
     '서비스 세 개가 JSON 로그를 남기지만 필드 이름과 수준 표기가 제각각이라, 한 화면에서 같이 거르거나 시간순으로 합칠 수가 없습니다. 예시는 `/var/log/raw/api.jsonl`, `worker.jsonl`, `billing.jsonl` 에 있습니다.\n\n'
     '| 서비스 | 시각 | 수준 | 메시지 | 요청 id |\n|---|---|---|---|---|\n'
     '| api | `time` (한국 시각 문자열 `+09:00`) | `lvl`: DEBUG INFO WARN ERROR FATAL | `msg` | `rid` |\n'
     '| worker | `@timestamp` (UTC 문자열) | `severity`: debug info warning error critical | `message` | `request_id` |\n'
     '| billing | `time` (에포크 **밀리초** 정수) | `level`: 20 30 40 50 60 (debug info warn error fatal) | `msg` | `reqId` |\n\n'
     '서비스 이름은 api 의 `svc`, worker 의 `service`, billing 의 `name` 에 있습니다.\n\n'
     '표준 입력으로 섞여 들어온 줄을 읽어 기록마다 JSON 한 줄을 표준 출력에 쓰는 `/root/normalize.py` 를 만드세요. 출력 키는 정확히 다섯 개입니다.\n\n'
     '- `ts`: UTC, 밀리초 세 자리, `Z` 로 끝남 (예: `2026-12-17T01:02:03.045Z`)\n'
     '- `level`: `debug`, `info`, `warn`, `error` 넷 중 하나 (FATAL·critical·60 은 `error`)\n'
     '- `service`, `msg`, `request_id` (요청 id 가 없는 기록은 `null`)\n\n'
     'JSON 이 아닌 줄(스택 트레이스 조각 등)은 건너뛰고, 줄 순서는 입력 순서를 지킵니다. 그다음 세 예시 파일을 모두 바꿔 **ts 순서로** `/var/log/unified.jsonl` 에 남기세요. 채점은 처음 보는 입력으로 변환기를 다시 돌려 봅니다.',
     '같은 키 이름 `time` 이 api 에서는 문자열, billing 에서는 정수입니다. 키 이름만 보지 말고 값의 형도 보세요. 출력의 첫 키를 `ts` 로 두면 줄을 그대로 정렬해도 시간순이 됩니다.',
     "head -n 2 /var/log/raw/*.jsonl\n"
     "cat > /root/normalize.py <<'EOF'\n"
     "import datetime, json, sys\n"
     "U = datetime.timezone.utc\n"
     "LV = {'debug': 'debug', 'info': 'info', 'warn': 'warn', 'warning': 'warn', 'error': 'error', 'fatal': 'error', 'critical': 'error',\n"
     "      20: 'debug', 30: 'info', 40: 'warn', 50: 'error', 60: 'error'}\n"
     "def iso(t): return t.astimezone(U).strftime('%Y-%m-%dT%H:%M:%S.') + '%03dZ' % (t.microsecond // 1000)\n"
     "for line in sys.stdin:\n"
     "    try: d = json.loads(line)\n"
     "    except ValueError: continue\n"
     "    if 'svc' in d: svc, t, lv, msg, rid = d['svc'], d['time'], d['lvl'], d['msg'], d.get('rid')\n"
     "    elif '@timestamp' in d: svc, t, lv, msg, rid = d['service'], d['@timestamp'], d['severity'], d['message'], d.get('request_id')\n"
     "    else: svc, t, lv, msg, rid = d['name'], d['time'], d['level'], d['msg'], d.get('reqId')\n"
     "    if isinstance(t, int): t = datetime.datetime.fromtimestamp(t // 1000, U).replace(microsecond=t % 1000 * 1000)\n"
     "    else: t = datetime.datetime.fromisoformat(t.replace('Z', '+00:00'))\n"
     "    lv = LV[lv.lower() if isinstance(lv, str) else lv]\n"
     "    print(json.dumps({'ts': iso(t), 'level': lv, 'service': svc, 'msg': msg, 'request_id': rid}, ensure_ascii=False))\n"
     "EOF\n"
     "cat /var/log/raw/*.jsonl | python3 /root/normalize.py | sort > /var/log/unified.jsonl\n"
     "head -n 3 /var/log/unified.jsonl\n\n"
     "# 같은 이름 다른 형(time 문자열·정수), 같은 뜻 다른 이름(rid·request_id·reqId)이 섞이면 거르기·합치기가 조용히 틀린다. 필드 이름과 수준 대응표를 한 번 정해 모든 서비스가 따르게 한다.\n"
     "# 에포크 밀리초를 float 로 나누면 반올림으로 1ms 씩 어긋날 수 있어 정수로 나눈다. 시각은 UTC 와 고정 자릿수로 남겨야 글자 순 정렬이 곧 시간 순이 된다",
     S1,
     [chk('처음 보는 입력도 다섯 키의 한 형식으로 바꾼다', run('norm', 'run')),
      chk('세 예시를 바꿔 ts 순서로 합쳐 두었다', run('norm', 'file'))])

# 2
b.nt('앞 서비스가 뒤 서비스로 trace_id 를 넘기게 고치기',
     '주문 서비스 front(`127.0.0.1:8201`, `/srv/lab/front.py`)는 요청마다 재고 서비스 back(`127.0.0.1:8202`, `/srv/lab/back.py`)을 부릅니다. 두 서비스 모두 JSON 로그(`/var/log/shop/front.log`, `back.log`)에 `trace_id`, `span_id`, `parent_id` 를 남기지만, '
     '같은 요청인데도 두 로그의 `trace_id` 가 달라 한 요청의 로그를 이어 볼 수 없습니다.\n\n'
     'back 은 W3C `traceparent` 헤더(`00-<trace_id 32자>-<부모 span_id 16자>-01`)를 받으면 그 trace 를 잇고 부모를 `parent_id` 로 남기도록 이미 되어 있습니다. '
     'front 를 고쳐 back 을 부를 때 이 헤더를 보내게 하고, `/srv/lab/start-shop.sh` 로 다시 띄우세요. back 은 건드리지 않습니다.\n\n'
     '채점은 traceparent 를 붙인 요청과 붙이지 않은 요청을 front 에 보내, back 의 `trace_id` 가 front 와 같고 back 의 `parent_id` 가 **front 의 span_id** 인지 봅니다.',
     '먼저 `curl` 로 요청을 하나 보내고 두 로그의 마지막 줄을 나란히 보세요. 뒤 서비스에게 부모는 앞 서비스가 받은 부모가 아니라 앞 서비스 자신입니다.',
     "curl -s -o /dev/null -w '%{http_code}\\n' 127.0.0.1:8201/order/O-1; tail -n 1 /var/log/shop/front.log /var/log/shop/back.log\n"
     "grep -n 'headers' /srv/lab/front.py\n"
     "sed -i \"s/headers = {}  #/headers = {'traceparent': '00-%s-%s-01' % (trace_id, span_id)}  #/\" /srv/lab/front.py\n"
     "/srv/lab/start-shop.sh\n"
     "curl -s -o /dev/null -H 'traceparent: 00-0af7651916cd43dd8448eb211c80319c-b7ad6b7169203331-01' 127.0.0.1:8201/order/O-2\n"
     "tail -n 1 /var/log/shop/front.log /var/log/shop/back.log\n\n"
     "# 받은 traceparent 를 그대로 넘기면 trace_id 는 같아도 back 의 부모가 front 를 건너뛰어, 추적 화면에서 front 구간이 빠진 나무가 된다. 부모 자리에는 자기 span_id 를 넣는다.\n"
     "# 실제로는 OpenTelemetry 계측 라이브러리가 HTTP 클라이언트·서버에서 이 헤더를 자동으로 읽고 넣는다. 로그에 trace_id 를 함께 찍으면 로그와 trace 를 오갈 수 있다",
     S2,
     [chk('back.py 는 그대로다', run('prop', 'back')),
      chk('front 와 back 이 같은 trace 를 잇고, back 의 부모가 front 의 span 이다', run('prop', 'live'))])

# 3
b.nt('실패한 요청 하나의 로그를 두 서비스에서 모으기',
     '이제 front 와 back 이 trace 를 잇습니다. 고객 문의가 `/srv/lab/COMPLAINT` 에 있습니다. 고객은 같은 주문 버튼을 여러 번 눌렀고 그 가운데 한 번 실패 화면을 봤습니다. '
     'front 는 back 이 실패하면 3번까지 다시 부르고, 그래도 안 되면 502 를 돌려줍니다.\n\n'
     '그 **실패한 요청 하나**에 속한 줄을 `/var/log/shop/front.log` 와 `back.log` 에서 모두 찾아(재시도 때문에 back 쪽 줄이 여러 개입니다), 줄을 고치지 않고 그대로 `ts` 순서대로 `/tmp/trace.log` 에 쓰세요. '
     '같은 주문의 다른(성공한) 요청 줄은 넣지 않습니다.',
     '주문 번호로 찾으면 여러 요청이 섞입니다. 먼저 front 로그에서 그 주문의 결과가 502 인 줄을 찾아 그 요청의 id 를 얻으세요. 줄마다 `ts` 가 맨 앞 키라 그대로 정렬하면 시간순입니다.',
     "cat /srv/lab/COMPLAINT\n"
     "o=$(grep -o 'O-[0-9]*' /srv/lab/COMPLAINT)\n"
     "grep \"\\\"order\\\": \\\"$o\\\"\" /var/log/shop/front.log | grep '\"order handled\"'\n"
     "tid=$(grep \"\\\"order\\\": \\\"$o\\\"\" /var/log/shop/front.log | grep '\"order handled\"' | grep '\"status\": 502' | grep -o '\"trace_id\": \"[0-9a-f]*\"' | cut -d'\"' -f4)\n"
     "grep -h \"\\\"trace_id\\\": \\\"$tid\\\"\" /var/log/shop/front.log /var/log/shop/back.log | sort > /tmp/trace.log\n"
     "cat /tmp/trace.log\n\n"
     "# 주문 번호처럼 업무 키는 여러 요청에 걸친다. 요청 하나를 가르는 것은 trace_id 이고, 재시도·하위 호출이 모두 같은 trace_id 로 묶여야 한 번에 모인다.\n"
     "# 로그 저장소(Loki·Elasticsearch)에서도 같은 방식이다: trace_id 를 레이블이 아닌 필드로 두고 |= 나 필드 질의로 찾는다(레이블로 두면 스트림이 폭증한다)",
     S3,
     [chk('/tmp/trace.log 를 썼다', '[ -s /tmp/trace.log ]'),
      chk('실패한 요청 하나의 줄이 빠짐없이 ts 순서로 있다', run('trace'))])

# 4
b.nt('디스크 예산에 맞춰 로그 파일 회전 정하기',
     '리포트 서비스(`127.0.0.1:8401`, `/srv/lab/app4.py`)는 python logging 으로 `/var/log/app4/app.log` 에 씁니다. 로그 설정은 `/etc/app4/logging.json`(dictConfig)이고 시작할 때만 읽습니다. '
     '이 서버에는 journald 도 logrotate 도 없어서 파일이 끝없이 커집니다. 앱이 스스로 크기로 회전하도록 바꾸세요.\n\n'
     '- 파일 하나는 4 MiB(4194304 바이트) 이하 (편집기로 열 수 있게)\n'
     '- 회전된 파일까지 모두 합쳐 20 MiB 이하 (이 앱에 준 디스크 예산)\n'
     '- 회전 직후에도 지난 로그가 12 MiB 이상 남아야 함 (장애를 거슬러 볼 양)\n\n'
     '`logging.handlers.RotatingFileHandler` 의 `maxBytes`·`backupCount` 를 정해 설정을 고치고 `/srv/lab/start-app4.sh` 로 다시 띄우세요. '
     '채점은 앱의 `/burst?mb=N`(약 1 KiB 줄을 N MiB 만큼 남기는 부하 흉내)으로 로그를 쏟아낸 뒤 파일 크기와 개수를 잽니다.',
     'RotatingFileHandler 는 `app.log` 하나와 `app.log.1` … `app.log.N`(N = backupCount)을 남깁니다. 가장 많이 남을 때와 회전 직후 가장 적게 남을 때를 각각 maxBytes 와 backupCount 로 적어 보세요.',
     "cat /etc/app4/logging.json; ls -l /var/log/app4/\n"
     "python3 - <<'EOF'\n"
     "import json\n"
     "p = '/etc/app4/logging.json'; c = json.load(open(p))\n"
     "c['handlers']['file'].update({'class': 'logging.handlers.RotatingFileHandler', 'maxBytes': 4 * 1048576, 'backupCount': 3})\n"
     "json.dump(c, open(p, 'w'), indent=2)\n"
     "EOF\n"
     "/srv/lab/start-app4.sh\n"
     "curl -s -m 12 '127.0.0.1:8401/burst?mb=20' > /dev/null; ls -l /var/log/app4/; du -cb /var/log/app4/app.log* | tail -n 1\n\n"
     "# 가장 많을 때 (backupCount+1)×maxBytes = 16 MiB ≤ 20, 회전 직후 backupCount×maxBytes = 12 MiB ≥ 12. 2 MiB × 6~9개도 맞는다.\n"
     "# 여러 프로세스가 한 파일을 각자 회전하면 서로 덮어쓴다(gunicorn 워커 등). 그때는 stdout 으로 내보내 수집기·logrotate·journald 한 곳이 회전을 맡게 한다",
     S4,
     [chk('크기로 회전하고 예산·최소 보관량 조건을 지키는 설정이다', run('rot', 'conf')),
      chk('로그를 쏟아내도 파일 크기·개수·합이 예산 안이다', run('rot', 'live'))])

# 5
b.nt('실행 중인 서비스에서 한 모듈만 디버그 켜기',
     '상품 서비스(`/srv/lab/app5.py`, 손님 요청은 `127.0.0.1:8501/item/번호`)의 조회가 가끔 느려 DB 쪽을 보려 합니다. 진행 중인 작업이 있어 **다시 띄우면 안 됩니다**. '
     '이 서비스는 안쪽 관리 엔드포인트 `127.0.0.1:8502` 에서 로거 수준을 보고 바꿀 수 있습니다(`GET /admin/loggers`, `POST /admin/loggers/<이름>` 에 본문 `{"level": "DEBUG"}`, `null` 은 설정을 지움).\n\n'
     'DB 쿼리 로그(`app.db`)와 커넥션 풀 로그(`app.db.pool`)의 DEBUG 줄이 `/var/log/app5/app.log` 에 나오게 하세요. 나머지(root, `app.http`, `app.cache`)는 지금 수준(INFO)으로 둡니다. '
     'HTTP 헤더를 통째로 찍는 `app.http` 디버그가 켜지면 로그가 폭증합니다.',
     '`GET /admin/loggers` 의 `configured`(직접 정한 수준)와 `effective`(실제로 쓰는 수준)를 보세요. 직접 정한 수준이 없는 로거는 가장 가까운 윗 로거의 수준을 따릅니다.',
     "curl -s 127.0.0.1:8502/admin/loggers\n"
     "curl -s -X POST -d '{\"level\": \"DEBUG\"}' 127.0.0.1:8502/admin/loggers/app.db\n"
     "curl -s -X POST -d '{\"level\": null}' 127.0.0.1:8502/admin/loggers/app.db.pool\n"
     "curl -s 127.0.0.1:8502/admin/loggers\n"
     "curl -s 127.0.0.1:8501/item/42 > /dev/null; tail -n 4 /var/log/app5/app.log\n\n"
     "# app.db 만 DEBUG 로 바꾸면 WARNING 이 직접 걸린 app.db.pool 은 그대로다. 실효 수준은 자기 설정 → 없으면 가장 가까운 윗 로거 순서로 정해진다(pool 을 DEBUG 로 직접 바꿔도 된다).\n"
     "# 루트를 DEBUG 로 올리면 다른 모듈까지 쏟아진다. 디버그는 범위(모듈)와 기한을 정해 켜고, 끝나면 null·INFO 로 되돌린다(Spring Boot 의 /actuator/loggers 가 같은 방식)",
     S5,
     [chk('app.db·app.db.pool 만 DEBUG 이고 원래 프로세스 그대로다', run('lv', 'state')),
      chk('요청을 보내면 DB 디버그 줄만 나오고 다른 모듈 디버그는 없다', run('lv', 'live'))])

# 6
b.nt('로그에 남는 개인정보 가리기',
     '가입 서비스(`127.0.0.1:8601/signup`, `/srv/lab/app6.py`)가 이메일·전화번호·카드 번호를 그대로 `/var/log/app6/app.log` 에 남기고 있습니다. 로그 설정 `/etc/app6/logging.json` 의 file 핸들러에는 `/srv/lab/labmask.py` 의 `MaskFilter` 가 걸려 있지만 아직 아무것도 하지 않습니다.\n\n'
     '1. `MaskFilter` 를 고쳐 앞으로 남는 줄이 이렇게 가려지게 하고, `/srv/lab/start-app6.sh` 로 다시 띄우세요.\n'
     '   - 이메일 `kim.minsu7@example.com` → `k***@example.com` (`@` 앞은 첫 글자만)\n'
     '   - 전화 `010-1234-5678` → `010-****-5678` (가운데 3~4자리)\n'
     '   - 카드 `1234-5678-9012-3456` 또는 `1234567890123456` → `****-****-****-3456`\n'
     '2. 이미 남은 줄도 같은 규칙으로 가리세요. 줄을 지우면 안 됩니다.\n\n'
     '채점은 새 가입 요청을 보내 새 줄이 가려졌는지, 예전 줄에 원래 값이 남지 않았는지 봅니다.',
     '필터는 `record.getMessage()` 로 완성된 메시지를 얻어 고친 뒤 `record.msg` 에 넣고 `record.args` 를 비우면 됩니다. 파일을 새로 써서 바꾸는 도구(`sed -i`)를 쓴 뒤에는 앱이 아직 옛 파일을 붙들고 있다는 점도 생각해 보세요.',
     "tail -n 2 /var/log/app6/app.log; cat /srv/lab/labmask.py\n"
     "cat > /srv/lab/labmask.py <<'EOF'\n"
     "import logging, re\n"
     "EMAIL = re.compile(r'\\b([A-Za-z0-9])[A-Za-z0-9._%+-]*@([A-Za-z0-9.-]+\\.[A-Za-z]{2,})')\n"
     "CARD = re.compile(r'\\b\\d{4}-?\\d{4}-?\\d{4}-?(\\d{4})\\b')\n"
     "PHONE = re.compile(r'\\b(01[0-9])-\\d{3,4}-(\\d{4})\\b')\n"
     "def mask(s): return PHONE.sub(r'\\1-****-\\2', CARD.sub(r'****-****-****-\\1', EMAIL.sub(r'\\1***@\\2', s)))\n"
     "class MaskFilter(logging.Filter):\n"
     "    def filter(self, record):\n"
     "        record.msg = mask(record.getMessage()); record.args = None\n"
     "        return True\n"
     "EOF\n"
     "python3 -c \"import sys; sys.path.insert(0, '/srv/lab'); import labmask; p = '/var/log/app6/app.log'; t = open(p).read(); open(p, 'w').write(labmask.mask(t))\"\n"
     "/srv/lab/start-app6.sh\n"
     "curl -s '127.0.0.1:8601/signup?email=lee.ops3@example.org&phone=010-222-3333&card=4111111111111111&plan=pro'; tail -n 2 /var/log/app6/app.log\n\n"
     "# 가리기는 남기는 쪽(앱 로거 필터)에서 해야 수집기·저장소·백업 어디에도 원래 값이 안 남는다. 수집기에서 지우는 것은 보조 수단이다.\n"
     "# sed -i 는 새 파일을 만들어 이름을 바꿔 치우므로, 다시 띄우지 않으면 앱은 지워진 옛 파일(inode)에 계속 써서 새 줄이 사라진다. 다시 띄우거나 같은 파일에 덮어쓴다",
     S6,
     [chk('새로 남는 줄의 이메일·전화·카드가 가려진다', run('pii', 'new')),
      chk('예전 줄도 지우지 않고 가렸다', run('pii', 'old'))])

b.choice('사건에 맞는 로그 수준 고르기',
         '주문 서비스에 다음 네 사건이 있습니다. 당직자를 깨우는 알림은 ERROR 줄 수로 겁니다. 수준을 가장 알맞게 짝지은 것을 고르세요.\n\n'
         'ㄱ. 결제 대행사 호출이 한 번 시간 초과됐지만 재시도로 성공했다\n'
         'ㄴ. 재시도 3번이 모두 실패해 고객이 주문 실패 화면을 봤다\n'
         'ㄷ. 주문 하나가 정상 처리됐다\n'
         'ㄹ. 고객이 형식이 틀린 우편번호를 보내 400 을 돌려줬다',
         '"사람이 지금 무언가 해야 하는가", "스스로 회복했는가", "서비스 잘못인가 손님 입력 탓인가" 를 나눠 보세요.',
         ['ㄱ WARN, ㄴ ERROR, ㄷ INFO, ㄹ INFO',
          'ㄱ ERROR, ㄴ ERROR, ㄷ INFO, ㄹ WARN',
          'ㄱ WARN, ㄴ ERROR, ㄷ DEBUG, ㄹ ERROR',
          'ㄱ INFO, ㄴ WARN, ㄷ INFO, ㄹ ERROR'], 0,
         'ㄱ 은 스스로 회복했지만 늘어나면 볼 신호라 WARN 입니다. ERROR 로 두면 재시도로 해결된 일마다 당직자가 깹니다. ㄴ 은 손님이 실패를 겪었고 사람이 봐야 하니 ERROR 입니다(WARN 으로 두면 알림에서 빠집니다). '
         'ㄷ 정상 처리는 운영 중에도 남길 기록이라 INFO 입니다. ㄹ 은 손님 입력 탓이고 서비스는 제대로 동작했으니 INFO(많으면 DEBUG)이고, ERROR 로 두면 남의 실수로 알림이 울립니다. '
         '입력 오류가 갑자기 늘어나는 것은 로그 수준이 아니라 4xx 비율 메트릭으로 봅니다.')

b.fill('logrotate 로 파일 로그 회전 정하기',
       'logrotate 가 있는 서버에서 `/var/log/shop/*.log` 를 매일 회전하고 14개를 남기려 합니다. 앱은 `HUP` 신호를 받으면 로그 파일을 **다시 엽니다**. 회전하는 순간 쓰던 줄을 잃지 않게 빈칸을 고르세요.',
       '앱이 파일을 다시 열 수 있으면, 옛 파일은 이름만 바꾸고 새 파일을 만든 뒤 앱에게 알려 주면 됩니다.',
       '/var/log/shop/*.log {\n    daily\n    {0} 14\n    {1}\n    compress\n    delaycompress\n    missingok\n    postrotate\n        kill -{2} $(cat /run/shop.pid)\n    endscript\n}',
       ['rotate', 'maxage', 'create', 'copytruncate', 'HUP', 'KILL'], [0, 2, 4],
       '`rotate 14` 는 회전된 파일을 14개까지 남깁니다(`maxage` 는 날짜로 지우는 별도 조건). `create` 는 옛 파일 이름을 바꾼 뒤 빈 새 파일을 만들고, `postrotate` 의 `kill -HUP` 으로 앱이 새 파일을 다시 열게 합니다. '
       '`copytruncate` 는 복사한 뒤 원본을 잘라 다시 열 수 없는 앱에 쓰지만, 복사와 자르기 사이에 쓴 줄을 잃을 수 있습니다. `KILL` 은 앱을 죽입니다. '
       '`delaycompress` 는 가장 최근 회전 파일(`.1`)의 압축을 다음 회전 때까지 미뤄, 아직 옛 파일에 쓰던 앱이나 수집기가 끝까지 읽게 합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: '''# 같은 요청인데 두 로그의 trace_id 가 다르다
curl -s 127.0.0.1:8201/order/O-1; tail -n 1 /var/log/shop/front.log /var/log/shop/back.log

# front 가 뒷단을 부를 때 자기 trace_id 와, 부모 자리에 자기 span_id 를 넣어 보낸다
```edit /srv/lab/front.py
 def call_back(order, trace_id, span_id):
-    headers = {}  # 뒷단으로 보낼 헤더
+    headers = {'traceparent': '00-' + trace_id + '-' + span_id + '-01'}  # 뒷단으로 보낼 헤더
     req = urllib.request.Request('http://127.0.0.1:8202/stock/' + order, headers=headers)
```

/srv/lab/start-shop.sh
curl -s 127.0.0.1:8201/order/O-2; tail -n 1 /var/log/shop/front.log /var/log/shop/back.log

# 받은 traceparent 를 그대로 넘기면 trace_id 는 같아도 back 의 부모가 front 를 건너뛰어, 추적 화면에서 front 구간이 빠진 나무가 된다. 부모 자리에는 자기 span_id 를 넣는다.
# 실제로는 OpenTelemetry 계측 라이브러리가 HTTP 클라이언트·서버에서 이 헤더를 자동으로 읽고 넣는다. 로그에 trace_id 를 함께 찍으면 로그와 trace 를 오갈 수 있다''',
    3: EX + '''cat /srv/lab/COMPLAINT

# 그 주문의 줄 가운데 502 로 끝난 줄을 찾고, 그 줄의 trace_id 를 복사한다
grep O-7593 /var/log/shop/front.log | grep 'order handled' | grep '"status": 502'

# 같은 trace_id 의 줄을 두 로그에서 모아 시각 순으로 늘어놓는다 (-h: 파일 이름을 붙이지 않는다)
grep -h 6dce4a95f6882112a7eccd9d5e77e06e /var/log/shop/front.log /var/log/shop/back.log | sort > /tmp/trace.log
cat /tmp/trace.log

# 주문 번호처럼 업무 키는 여러 요청에 걸친다. 요청 하나를 가르는 것은 trace_id 이고, 재시도·하위 호출이 모두 같은 trace_id 로 묶여야 한 번에 모인다.
# 로그 저장소(Loki·Elasticsearch)에서도 같은 방식이다: trace_id 를 레이블이 아닌 필드로 두고 |= 나 필드 질의로 찾는다(레이블로 두면 스트림이 폭증한다)''',
    4: '''# 가장 많을 때는 (backupCount + 1) × maxBytes = 16 MiB, 회전 직후에도 backupCount × maxBytes = 12 MiB 가 남는다
```edit /etc/app4/logging.json
     "file": {
-      "class": "logging.FileHandler",
+      "class": "logging.handlers.RotatingFileHandler",
+      "maxBytes": 4194304,
+      "backupCount": 3,
       "filename": "/var/log/app4/app.log",
```

/srv/lab/start-app4.sh
curl -s '127.0.0.1:8401/burst?mb=20'; ls -l /var/log/app4/

# 가장 많을 때 (backupCount+1)×maxBytes = 16 MiB ≤ 20, 회전 직후 backupCount×maxBytes = 12 MiB ≥ 12. 2 MiB × 6~9개도 맞는다.
# 여러 프로세스가 한 파일을 각자 회전하면 서로 덮어쓴다(gunicorn 워커 등). 그때는 stdout 으로 내보내 수집기·logrotate·journald 한 곳이 회전을 맡게 한다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    1: dict(file='/root/normalize.py', runs=['head -n 2 /var/log/raw/*.jsonl', 'cat /var/log/raw/*.jsonl | python3 /root/normalize.py | sort > /var/log/unified.jsonl', 'head -n 5 /var/log/unified.jsonl'], code=r'''
# 세 서비스의 로그를 한 형식(ts, level, service, msg, request_id)으로 바꾼다
import datetime, json, sys

UTC = datetime.timezone.utc
# 서비스마다 다른 수준 표기 -> 우리가 쓸 표기
LEVEL = {'debug': 'debug', 'info': 'info', 'warn': 'warn', 'warning': 'warn', 'error': 'error', 'fatal': 'error', 'critical': 'error',
         20: 'debug', 30: 'info', 40: 'warn', 50: 'error', 60: 'error'}


def to_utc(t):
    # 시각 글자나 에포크 밀리초 정수를 2026-12-17T01:02:03.045Z 모양으로 바꾼다
    if isinstance(t, int):
        d = datetime.datetime.fromtimestamp(t // 1000, UTC).replace(microsecond=t % 1000 * 1000)
    else:
        d = datetime.datetime.fromisoformat(t.replace('Z', '+00:00')).astimezone(UTC)
    return d.isoformat(timespec='milliseconds').replace('+00:00', 'Z')


for line in sys.stdin:
    try:
        d = json.loads(line)
    except ValueError:
        continue                       # JSON 이 아닌 줄은 건너뛴다
    if 'svc' in d:                     # api
        out = {'ts': to_utc(d['time']), 'level': LEVEL[d['lvl'].lower()], 'service': d['svc'],
               'msg': d['msg'], 'request_id': d.get('rid')}
    #[ api 처럼 worker 를 바꾼다. worker 는 '@timestamp' 키로 알아본다
    #> d.get('키') 는 키가 없으면 None 을 주고, JSON 으로는 null 이 된다
    #| elif '@timestamp' in d:
    #|     continue
    elif '@timestamp' in d:
        out = {'ts': to_utc(d['@timestamp']), 'level': LEVEL[d['severity'].lower()], 'service': d['service'],
               'msg': d['message'], 'request_id': d.get('request_id')}
    #]
    #[ 나머지는 billing 이다. level 이 숫자라 lower() 없이 LEVEL 에서 찾는다
    #> LEVEL 에 20, 30 같은 숫자 키도 들어 있다
    #| else:
    #|     continue
    else:
        out = {'ts': to_utc(d['time']), 'level': LEVEL[d['level']], 'service': d['name'],
               'msg': d['msg'], 'request_id': d.get('reqId')}
    #]
    print(json.dumps(out, ensure_ascii=False))
'''),
    6: dict(file='/srv/lab/labmask.py', runs=['python3 /srv/lab/labmask.py /var/log/app6/app.log; tail -n 2 /var/log/app6/app.log', '/srv/lab/start-app6.sh', "curl -s '127.0.0.1:8601/signup?email=lee.ops3@example.org&phone=010-222-3333&card=4111111111111111&plan=pro'; tail -n 2 /var/log/app6/app.log"], desc=[('`MaskFilter` 가 걸려 있지만 아직 아무것도 하지 않습니다.', '`MaskFilter` 가 걸려 있습니다. 지금 도는 앱의 필터는 아무것도 가리지 않고, 새로 쓰던 `labmask.py` 는 이메일만 가립니다.'), ('`MaskFilter` 를 고쳐', '`labmask.py` 의 `mask` 를 마저 채워')], code=r'''
import logging, re, sys
# 로그에 남기 전에 기록(record)을 고치는 필터. logging.json 의 file 핸들러에 걸려 있다


def mask(s):
    # re.sub(찾을 모양, 바꿀 글, s) 에서 \1, \2 는 괄호로 묶은 부분이다
    s = re.sub(r'\b(\w)[\w.%+-]*@([\w.-]+)', r'\1***@\2', s)          # 이메일: 첫 글자와 @ 뒤만 남긴다
    #[ 카드: 숫자 4자리가 넷, 사이의 - 는 있을 수도 없을 수도 있다. 마지막 4자리만 남긴다
    #> -? 는 - 가 있거나 없다는 뜻이다. \b 는 숫자가 더 이어지지 않는 자리다
    s = re.sub(r'\b\d{4}-?\d{4}-?\d{4}-?(\d{4})\b', r'****-****-****-\1', s)
    #]
    #[ 전화: 010-1234-5678 처럼 가운데가 3~4자리다. 앞과 끝을 남긴다
    #> \d{3,4} 는 숫자 3~4자리다
    s = re.sub(r'\b(01\d)-\d{3,4}-(\d{4})\b', r'\1-****-\2', s)
    #]
    return s


class MaskFilter(logging.Filter):
    def filter(self, record):
        record.msg = mask(record.getMessage())
        record.args = None
        return True


if __name__ == '__main__':
    # python3 labmask.py 파일 : 이미 남은 파일을 같은 규칙으로 가린다
    text = open(sys.argv[1]).read()
    open(sys.argv[1], 'w').write(mask(text))
'''),
})

if __name__ == '__main__':
    preview(b)
