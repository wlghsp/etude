import sys, os, base64, json; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1498: 관측 단원 144(관측 기초) 손연습 3 — 세트 1474(로그 기초 손연습) 뒤에 둔다.
# 근거: 2026-12-18 관측 분야 보강 지시("진짜 리눅스 신호를 직접 읽는 기초 새 각도"). 단원 144 의 실습(1215·1231·1452·1463·1474)은 미리 만든 메트릭 텍스트·span·로그를
#   읽거나 남기는 쪽이 중심이고, 운영체제가 직접 내놓는 신호(/proc, PSI)와 앱이 내놓는 상태 신호(gauge, 확인 주소)를 손으로 만지는 문제가 없다.
# 샌드박스 linux: 모두 진짜로 돈다. 1번은 같은 명령줄의 python 프로세스 다섯 개(CPU·쓰기·메모리·한가·예전에만 바빴던 것), 2번은 진짜 /proc/pressure 형식,
#   3·5·6번은 python 웹 앱을 고쳐 다시 띄운다(채점이 직접 다시 띄워 확인), 4번은 중첩 JSON 로그 집계 스크립트를 숨은 입력으로 채점.
# 비교한 세트: 709:1(PSI 표본 파일의 avg10 문턱으로 한 단어 판정 — 여기서는 avg10 이 아니라 누적 total 을 두 번 읽어 그 구간의 비율을 내고, avg10 을 거꾸로 둬 avg10 풀이를 떨어뜨림),
#   680:2·806:7(loadavg ÷ 코어 수 판정 스크립트 — 여기서는 객관식 7번에서 load 가 D 상태를 포함한다는 해석만), 652:3(vmstat 표본 계산),
#   1452:3(JSON 로그를 필드로 거르기)·1474:1(세 형식 로그를 바꾸는 변환기 — 여기서는 앱이 남길 때부터 JSON 한 줄, extra 필드의 형 유지, 예외를 한 줄 안에),
#   1219:2(수집기의 multiline 설정), 1452:4·1463:5(요청 counter 붙이기·프로브 빼고 세기 — 여기서는 오류 경로에서 새는 gauge 와 counter 의 TYPE·_total),
#   1215:3(큐 길이 gauge 내보내기 — 값 하나를 적는 것), 1479:1(배포 스크립트가 /ready 를 기다림)·1479:6(liveness 에 DB 를 넣으면, 객관식 — 여기서는 앱 쪽에서 live/ready 를 나눠 구현하고
#   SIGTERM 뒤 먼저 준비 상태를 내리고 잠시 받은 뒤 끝내는 것까지), 1474:2·3(trace_id 잇기·모으기 — 이번 세트에서는 다루지 않음).
#   새 각도: 같은 명령줄 프로세스를 누적값이 아닌 구간 차이로 가리기(ps %CPU 는 시작 뒤 평균), PSI 누적 total 의 구간 비율, 표준 LogRecord 밖 필드만 골라 싣기,
#   중첩 JSON·깨진 줄·null 지연을 지키는 집계, gauge 를 finally 로 내리기, 준비 상태와 살아 있음을 나누고 종료 때 순서 지키기.
# 값은 실행마다 무작위이고 정답은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다). 채점은 dash 에서 python3 로 돈다.


def b64(text): return base64.b64encode(text.encode()).decode()
def put(path, text): return f"echo {b64(text)} | base64 -d > {path}"


CHK = r'''import datetime, json, math, os, random, re, shutil, signal, socket, subprocess, sys, tempfile, threading, time, urllib.request, urllib.error
U = datetime.timezone.utc
def fail(msg): print(msg); sys.exit(1)
def ans(): return json.load(open('/var/tmp/.lab_answer.json'))
def http(url, t=3):
    try:
        r = urllib.request.urlopen(url, timeout=t); return r.status, r.read().decode()
    except urllib.error.HTTPError as e: return e.code, e.read().decode()
    except Exception as e: return None, str(e)
def size(p): return os.path.getsize(p) if os.path.exists(p) else 0
def after(p, off):
    if not os.path.exists(p): return ''
    f = open(p, errors='replace')
    if os.path.getsize(p) >= off: f.seek(off)
    return f.read()
def state(pid):
    try: return open('/proc/%d/stat' % pid).read().rsplit(')', 1)[1].split()[0]
    except OSError: return None
def procs(script):
    out = []
    for d in os.listdir('/proc'):
        if not d.isdigit(): continue
        try: a = open('/proc/%s/cmdline' % d, 'rb').read().split(b'\0')
        except OSError: continue
        if len(a) > 1 and os.path.basename(a[0].decode(errors='replace')).startswith('python3') and a[1].decode(errors='replace') == script and state(int(d)) not in (None, 'Z'):
            out.append(int(d))
    return out
def alive(pid, script):
    return pid in procs(script)
def port_open(port):
    try: socket.create_connection(('127.0.0.1', port), 0.3).close(); return True
    except OSError: return False
def kill_all(script, port=None):
    for p in procs(script):
        try: os.kill(p, signal.SIGKILL)
        except OSError: pass
    for i in range(40):
        if not procs(script) and (port is None or not port_open(port)): return
        time.sleep(0.05)
def launch(script, port, err):
    kill_all(script, port)
    p = subprocess.Popen(['python3', script], stdin=subprocess.DEVNULL, stdout=open(err, 'a'), stderr=subprocess.STDOUT, start_new_session=True, cwd='/')
    for i in range(60):
        if port_open(port): return p.pid
        if p.poll() is not None: break
        time.sleep(0.05)
    tail = open(err, errors='replace').read()[-600:] if os.path.exists(err) else ''
    fail('%s 가 %d 포트에서 뜨지 않습니다. 오류 끝부분:\n%s' % (script, port, tail))

# ---------- 1 다섯 프로세스 가리기
def t_kinds(mode):
    a = ans()['kinds']
    for p in a:
        if not alive(int(p), '/srv/lab/worker.py'): fail('PID %s 워커가 없습니다. 워커는 끄지 말고 관찰만 하세요 (처음부터 하려면 문제를 다시 시작하세요)' % p)
    P = '/tmp/kinds.txt'
    if not os.path.exists(P): fail(P + ' 이 없습니다')
    got = {}
    for l in open(P):
        f = l.split()
        if not f: continue
        if len(f) != 2: fail('줄 꼴이 "PID 종류" 가 아닙니다: ' + l.strip())
        if f[1] not in ('cpu', 'io', 'mem', 'idle'): fail('종류는 cpu, io, mem, idle 가운데 하나입니다: ' + l.strip())
        if f[0] in got: fail('같은 PID 가 두 번 있습니다: ' + f[0])
        got[f[0]] = f[1]
    if sorted(got) != sorted(a): fail('적은 PID 가 /srv/lab/worker.py 프로세스 다섯 개와 다릅니다')
    if mode == 'pids': return
    wrong = [p for p in a if got[p] != a[p]]
    if wrong: fail('%d 개 프로세스의 종류가 지금 하는 일과 다릅니다' % len(wrong))

# ---------- 2 PSI 구간 비율
R = ('cpu', 'memory', 'io')
def psi_text(k, some, full, a10):
    s = 'some avg10=%.2f avg60=%.2f avg300=%.2f total=%d\n' % (a10, a10 * 0.8, a10 * 0.5, some)
    return s + 'full avg10=%.2f avg60=%.2f avg300=%.2f total=%d\n' % ((0, 0, 0, 0) if k == 'cpu' else (a10 * 0.6, a10 * 0.5, a10 * 0.3, full))
def parse_psi(out, where):
    ls = [l.split() for l in out.strip().splitlines()]
    if len(ls) != 4 or [l[0] if l else '' for l in ls] != ['cpu', 'memory', 'io', 'worst'] or any(len(l) != 2 for l in ls):
        fail('%s: 출력은 cpu·memory·io·worst 네 줄이어야 합니다. 받은 출력:\n%s' % (where, out[:400]))
    try: v = {l[0]: float(l[1]) for l in ls[:3]}
    except ValueError: fail('%s: 비율이 숫자가 아닙니다:\n%s' % (where, out[:400]))
    return v, ls[3][1]
def run_psi(d, sec, t=10):
    try: return subprocess.run(['python3', '/root/pressure.py', d, str(sec)], capture_output=True, text=True, timeout=t)
    except subprocess.TimeoutExpired: fail('pressure.py 가 %d초 안에 끝나지 않았습니다' % t)
def t_psi(mode):
    if not os.path.exists('/root/pressure.py'): fail('/root/pressure.py 가 없습니다')
    if mode == 'real':
        if not os.path.exists('/proc/pressure/cpu'):
            print('이 커널에는 /proc/pressure 가 없어 형식 확인을 건너뜁니다'); return
        r = run_psi('/proc/pressure', 1)
        if r.returncode != 0: fail('/proc/pressure 로 돌리면 오류로 끝납니다: ' + r.stderr.strip()[-300:])
        v, w = parse_psi(r.stdout, '/proc/pressure')
        if any(x < 0 or x > 100 for x in v.values()): fail('비율이 0~100 밖입니다: %s' % v)
        m = max(v.values())
        if (m == 0 and w != 'none') or (m > 0 and w not in [k for k in R if v[k] == m]): fail('worst 가 가장 큰 비율의 이름이 아닙니다: %s' % r.stdout)
        return
    for trial in ('busy', 'quiet'):
        d = tempfile.mkdtemp(prefix='psi'); sec = 2
        base = {k: random.randint(10 ** 8, 10 ** 10) for k in R}
        if trial == 'busy':
            while True:
                pct = {k: random.randint(5, 900) / 10 for k in R}
                vs = sorted(pct.values())
                if vs[1] - vs[0] >= 3 and vs[2] - vs[1] >= 3: break
        else: pct = {k: 0.0 for k in R}
        order = sorted(R, key=lambda k: pct[k]); fake = dict(zip(order, (71.3, 24.6, 3.2)))  # avg10 은 일부러 실제 구간과 거꾸로
        for k in R: open(os.path.join(d, k), 'w').write(psi_text(k, base[k], base[k] // 2, fake[k]))
        p = subprocess.Popen(['python3', '/root/pressure.py', d, str(sec)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        time.sleep(1.0)
        for k in R:
            ds = round(pct[k] * 10) * sec * 1000
            tmp = os.path.join(d, '.' + k); open(tmp, 'w').write(psi_text(k, base[k] + ds, base[k] // 2 + ds // 3, fake[k])); os.replace(tmp, os.path.join(d, k))
        try: out, err = p.communicate(timeout=8)
        except subprocess.TimeoutExpired: p.kill(); fail('pressure.py 가 8초 안에 끝나지 않았습니다')
        shutil.rmtree(d, True)
        if p.returncode != 0: fail('pressure.py 가 오류로 끝났습니다: ' + err.strip()[-300:])
        v, w = parse_psi(out, '시험 폴더')
        for k in R:
            if abs(v[k] - pct[k]) > 0.15: fail('%s 비율이 %.1f 이어야 하는데 %s 입니다 (시험 폴더의 avg10 은 %.1f)' % (k, pct[k], v[k], fake[k]))
        want = 'none' if trial == 'quiet' else max(R, key=lambda k: pct[k])
        if w != want: fail('worst 가 %s 이어야 하는데 %s 입니다' % (want, w))

# ---------- 3 JSON 한 줄 로그
TS = re.compile(r'^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$')
ALLOWED = {'ts', 'level', 'logger', 'msg', 'exc', 'route', 'status', 'dur_ms'}
def t_json(mode):
    L = '/var/log/app3/app.log'; off = size(L)
    launch('/srv/lab/app3.py', 8300, '/var/log/app3.err')
    n = random.randint(100, 999)
    for path, code in (('/items?id=%d' % n, 200), ('/slow', 200), ('/boom', 500), ('/nope%d' % n, 404)):
        st, _ = http('http://127.0.0.1:8300' + path)
        if st != code: fail('앱이 %s 에 %s 를 돌려줍니다 (%s 이어야 합니다). 응답은 바꾸지 않습니다' % (path, st, code))
    recs = []
    for i in range(20):
        txt = after(L, off)
        if txt.count('\n') >= 6: break
        time.sleep(0.1)
    for l in txt.splitlines():
        if not l.strip(): continue
        try: d = json.loads(l)
        except ValueError: fail('JSON 이 아닌 줄이 있습니다 (기록 하나는 한 줄이어야 합니다): ' + l[:150])
        if not isinstance(d, dict): fail('줄이 JSON 객체가 아닙니다: ' + l[:150])
        recs.append(d)
    if not recs: fail('새 요청의 로그가 %s 에 남지 않습니다' % L)
    now = datetime.datetime.now(U)
    for d in recs:
        for k in ('ts', 'level', 'logger', 'msg'):
            if k not in d: fail('%s 키가 없는 기록이 있습니다: %s' % (k, json.dumps(d, ensure_ascii=False)[:200]))
        extra = set(d) - ALLOWED
        if extra: fail('정해진 키 밖의 키가 있습니다: %s' % sorted(extra))
        if not isinstance(d['ts'], str) or not TS.match(d['ts']): fail('ts 꼴이 다릅니다 (UTC, 밀리초 세 자리, Z): %r' % d['ts'])
        t = datetime.datetime.strptime(d['ts'], '%Y-%m-%dT%H:%M:%S.%fZ').replace(tzinfo=U)
        if abs((t - now).total_seconds()) > 120: fail('ts 가 지금 UTC 시각과 다릅니다: %s' % d['ts'])
        if d['level'] not in ('debug', 'info', 'warning', 'error', 'critical'): fail('level 은 소문자 수준 이름이어야 합니다: %r' % d['level'])
        if d['logger'] != 'shop.api': fail('logger 가 로거 이름이 아닙니다: %r' % d['logger'])
    def one(pred, what):
        m = [d for d in recs if pred(d)]
        if len(m) != 1: fail('%s 기록을 하나 찾아야 하는데 %d 개입니다' % (what, len(m)))
        return m[0]
    d = one(lambda d: d.get('msg') == 'request done' and d.get('route') == '/items', '/items 의 "request done"')
    if d.get('status') != 200 or type(d.get('status')) is not int: fail('status 가 숫자 200 으로 남지 않습니다: %r' % d.get('status'))
    if type(d.get('dur_ms')) not in (int, float): fail('dur_ms 가 숫자로 남지 않습니다: %r' % d.get('dur_ms'))
    if d['level'] != 'info' or 'exc' in d: fail('/items 기록의 level·exc 가 맞지 않습니다: %s' % json.dumps(d, ensure_ascii=False))
    d = one(lambda d: str(d.get('msg', '')).startswith('slow request /slow took '), '느린 요청 경고("slow request /slow took ...")')
    if d['level'] != 'warning': fail('느린 요청 경고의 level 이 warning 이 아닙니다')
    d = one(lambda d: d.get('msg') == 'handler failed', '/boom 의 "handler failed"')
    exc = d.get('exc')
    if d['level'] != 'error' or not isinstance(exc, str) or 'Traceback (most recent call last)' not in exc or 'ZeroDivisionError' not in exc:
        fail('예외 기록에 level error 와 스택 트레이스 전체(exc)가 없습니다: %s' % json.dumps(d, ensure_ascii=False)[:300])
    if d.get('route') != '/boom': fail('예외 기록에 route 가 없습니다')
    d = one(lambda d: d.get('msg') == 'request done' and d.get('route') == '/boom', '/boom 의 "request done"')
    if d.get('status') != 500 or 'exc' in d: fail('/boom 의 "request done" 은 status 500 이고 exc 키가 없어야 합니다')

# ---------- 4 중첩 JSON 로그 집계
ROUTES = ['/cart', '/items', '/login', '/pay', '/search']
def gen_access(rnd, n):
    rs = rnd.sample(ROUTES, rnd.randint(3, 5)); out = []
    t = datetime.datetime(2026, 12, 18, rnd.randint(0, 20), tzinfo=U)
    err = {r: rnd.choice([0.01, 0.03, 0.08, 0.15]) for r in rs}; slow = {r: rnd.choice([40, 90, 180, 400]) for r in rs}
    for i in range(n):
        t += datetime.timedelta(milliseconds=rnd.randint(5, 900)); ts = t.strftime('%Y-%m-%dT%H:%M:%S.') + '%03dZ' % (t.microsecond // 1000)
        x = rnd.random()
        if x < 0.06:
            out.append(json.dumps({'ts': ts, 'level': 'warn', 'msg': 'upstream returned "status": %d for %s, retrying' % (rnd.choice([502, 503]), rnd.choice(rs))})); continue
        if x < 0.09:
            out.append(json.dumps({'ts': ts, 'level': 'info', 'msg': 'cache refreshed', 'keys': rnd.randint(100, 900)})); continue
        r = rnd.choice(rs); st = rnd.choice([200, 200, 200, 201, 304, 404])
        if rnd.random() < err[r]: st = rnd.choice([500, 502, 504])
        dur = None if st == 504 else round(rnd.expovariate(1 / slow[r]) + 1, 1)
        d = {'ts': ts, 'level': 'error' if st >= 500 else 'info', 'msg': 'request done', 'http': {'method': rnd.choice(['GET', 'POST']), 'route': r, 'status': st}, 'dur_ms': dur,
             'trace_id': '%032x' % rnd.getrandbits(128)}
        out.append(json.dumps(d))
    for r in rs:
        for k in range(5):
            out.append(json.dumps({'ts': ts, 'level': 'info', 'msg': 'request done', 'http': {'method': 'GET', 'route': r, 'status': 200}, 'dur_ms': round(rnd.uniform(1, 50), 1), 'trace_id': '%032x' % rnd.getrandbits(128)}))
    bad = ['=== app restarted (pid %d) ===' % rnd.randint(100, 9999), '{"ts": "%s", "level": "info", "msg": "request done", "http": {"route": "/pay", "sta' % ts,
           'Traceback (most recent call last):', '{"ts": "%s", "level": "error", "msg": "request done", "http": {"route": "/items", "status": 500}, "dur_ms": 12.' % ts]
    for b in rnd.sample(bad, rnd.randint(2, 4)): out.insert(rnd.randint(1, len(out) - 1), b)
    return out
def agg_want(lines):
    per, broken = {}, 0
    for l in lines:
        try: d = json.loads(l)
        except ValueError: broken += 1; continue
        h = d.get('http')
        if not h: continue
        c = per.setdefault(h['route'], [0, 0, []]); c[0] += 1
        if h['status'] >= 500: c[1] += 1
        if d.get('dur_ms') is not None: c[2].append(d['dur_ms'])
    out = []
    for r in sorted(per):
        n, e, ds = per[r]; ds.sort()
        out.append('%s\t%d\t%d\t%.1f' % (r, n, e, ds[math.ceil(0.95 * len(ds)) - 1]))
    return out + ['broken\t%d' % broken]
def cmp_rows(got, want, where):
    g = [l.rstrip() for l in got.strip().splitlines()]
    if g == want: return
    if len(g) != len(want): fail('%s: 줄 수가 %d 이어야 하는데 %d 입니다' % (where, len(want), len(g)))
    for a, b in zip(g, want):
        if a != b: fail('%s: 기대 %r, 받음 %r' % (where, b, a))
def t_agg(mode):
    if mode == 'file':
        P = '/tmp/routes.tsv'
        if not os.path.exists(P): fail(P + ' 이 없습니다')
        cmp_rows(open(P).read(), ans()['want'], P); return
    if not os.path.exists('/root/agg.py'): fail('/root/agg.py 가 없습니다')
    lines = gen_access(random.Random(), 500)
    try: r = subprocess.run(['python3', '/root/agg.py'], input='\n'.join(lines) + '\n', capture_output=True, text=True, timeout=10)
    except subprocess.TimeoutExpired: fail('agg.py 가 10초 안에 끝나지 않았습니다 (표준 입력을 끝까지 읽고 끝나야 합니다)')
    if r.returncode != 0: fail('agg.py 가 오류로 끝났습니다: ' + r.stderr.strip()[-300:])
    cmp_rows(r.stdout, agg_want(lines), '처음 보는 입력')

# ---------- 5 counter 와 gauge
LINE = re.compile(r'^([A-Za-z_:][A-Za-z0-9_:]*)(\{[^}]*\})?\s+(\S+)\s*$')
def scrape():
    st, body = http('http://127.0.0.1:8500/metrics')
    if st != 200: fail('/metrics 가 %s 를 돌려줍니다' % st)
    types, vals = {}, {}
    for l in body.splitlines():
        m = re.match(r'^# TYPE (\S+) (\S+)', l)
        if m: types[m.group(1)] = m.group(2); continue
        if not l.strip() or l.startswith('#'): continue
        m = LINE.match(l)
        if not m: fail('/metrics 에 형식이 틀린 줄이 있습니다: ' + l)
        code = re.search(r'code="([^"]*)"', m.group(2) or '')
        vals[(m.group(1), code.group(1) if code else None)] = float(m.group(3))
    return types, vals
def t_gauge(mode):
    launch('/srv/lab/app5.py', 8500, '/var/log/app5.err')
    types, v0 = scrape()
    if mode == 'types':
        if types.get('app_inflight_requests') != 'gauge': fail('처리 중 요청 수의 TYPE 이 맞지 않습니다: %s' % types.get('app_inflight_requests'))
        if types.get('app_requests_total') != 'counter': fail('app_requests_total 의 TYPE 이 counter 가 아닙니다 (이름·TYPE 줄을 확인하세요)')
        if 'app_requests' in types: fail('옛 이름 app_requests 가 아직 있습니다')
        return
    if v0.get(('app_inflight_requests', None)) != 0: fail('막 띄운 앱의 app_inflight_requests 가 0 이 아닙니다: %s' % v0.get(('app_inflight_requests', None)))
    res = []
    def go(path): res.append((path, http('http://127.0.0.1:8500' + path, 6)[0]))
    paths = ['/work?ms=2000'] * 3 + ['/fail'] * 2 + ['/nope'] * 2
    th = [threading.Thread(target=go, args=(p,)) for p in paths]
    for x in th: x.start()
    time.sleep(0.8)
    _, v1 = scrape()
    for x in th: x.join()
    _, v2 = scrape()
    want = {'/work?ms=2000': 200, '/fail': 500, '/nope': 404}
    for p, st in res:
        if st != want[p]: fail('%s 의 응답이 %s 입니다 (%s 이어야 합니다). 응답은 바꾸지 않습니다' % (p, st, want[p]))
    g1, g2 = v1.get(('app_inflight_requests', None)), v2.get(('app_inflight_requests', None))
    if g1 != 3: fail('2초 걸리는 요청 3개가 도는 동안 app_inflight_requests 가 3 이 아니라 %s 입니다' % g1)
    if g2 != 0: fail('모든 요청이 끝났는데 app_inflight_requests 가 0 이 아니라 %s 입니다' % g2)
    for code, n in (('200', 3), ('500', 2), ('404', 2)):
        a, b, c = (v.get(('app_requests_total', code), 0) for v in (v0, v1, v2))
        if not (a <= b <= c): fail('app_requests_total{code="%s"} 가 줄었습니다 (%s → %s → %s)' % (code, a, b, c))
        if c - a != n: fail('app_requests_total{code="%s"} 가 %d 늘어야 하는데 %s 늘었습니다' % (code, n, c - a))

# ---------- 6 live 와 ready
def ensure_db():
    if port_open(8601): return
    subprocess.Popen(['python3', '/srv/lab/fakedb.py'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, cwd='/')
    for i in range(40):
        if port_open(8601): return
        time.sleep(0.05)
    fail('주문 DB 흉내(8601)가 뜨지 않습니다')
def ready_app():
    if procs('/srv/lab/app6.py') and http('http://127.0.0.1:8600/readyz', 1)[0] == 200: return
    launch('/srv/lab/app6.py', 8600, '/var/log/app6.err')
    for i in range(50):
        if http('http://127.0.0.1:8600/readyz', 1)[0] == 200: return
        time.sleep(0.1)
    fail('앱을 다시 띄운 뒤 5초가 지나도 /readyz 가 200 이 아닙니다')
def t_health(mode):
    ensure_db(); A = 'http://127.0.0.1:8600'
    if mode == 'warm':
        launch('/srv/lab/app6.py', 8600, '/var/log/app6.err')
        l, r = http(A + '/livez', 1)[0], http(A + '/readyz', 1)[0]
        if l != 200: fail('막 뜬 앱의 /livez 가 %s 입니다. 프로세스가 답할 수 있으면 200 이어야 합니다' % l)
        if r != 503: fail('캐시를 적재하는 동안 /readyz 가 %s 입니다 (503 이어야 합니다)' % r)
        for i in range(50):
            if http(A + '/readyz', 1)[0] == 200: break
            time.sleep(0.1)
        else: fail('적재가 끝났는데도 /readyz 가 200 이 되지 않습니다')
        if http(A + '/items', 1)[0] != 200: fail('/items 가 200 이 아닙니다')
        return
    ready_app()
    if mode == 'dep':
        try:
            kill_all('/srv/lab/fakedb.py', 8601)
            t0 = time.time(); l = http(A + '/livez', 2)[0]
            if l != 200 or time.time() - t0 > 1: fail('DB 가 멈추자 /livez 가 %s 입니다. 살아 있음은 DB 와 상관없어야 합니다 (오케스트레이터가 멀쩡한 앱을 다시 띄웁니다)' % l)
            for i in range(15):
                if http(A + '/readyz', 2)[0] == 503: break
                time.sleep(0.1)
            else: fail('DB 가 멈췄는데 /readyz 가 503 이 되지 않습니다')
            ensure_db()
            for i in range(20):
                if http(A + '/readyz', 2)[0] == 200: break
                time.sleep(0.1)
            else: fail('DB 가 돌아왔는데 /readyz 가 200 으로 돌아오지 않습니다')
        finally: ensure_db()
        return
    pid = procs('/srv/lab/app6.py')[0]; os.kill(pid, signal.SIGTERM); t0 = time.time()
    try:
        for i in range(10):
            if http(A + '/readyz', 1)[0] == 503: break
            time.sleep(0.05)
        else: fail('SIGTERM 을 받은 뒤 0.5초 안에 /readyz 가 503 이 되지 않습니다 (꺼졌다면 받던 요청을 버린 것입니다)')
        time.sleep(max(0, t0 + 1.0 - time.time()))
        if http(A + '/livez', 1)[0] != 200 or http(A + '/items', 1)[0] != 200: fail('SIGTERM 뒤 1초 시점에 /livez·/items 를 처리하지 않습니다 (2초 동안은 받던 요청을 계속 처리해야 합니다)')
        while time.time() - t0 < 4.5:
            if pid not in procs('/srv/lab/app6.py'): break
            time.sleep(0.05)
        else: fail('SIGTERM 을 받고 4.5초가 지나도 프로세스가 끝나지 않습니다')
        if time.time() - t0 < 1.5: fail('SIGTERM 을 받고 %.1f초 만에 끝났습니다 (2초 동안 받은 뒤 끝내야 합니다)' % (time.time() - t0))
    finally:
        launch('/srv/lab/app6.py', 8600, '/var/log/app6.err')

if __name__ == '__main__':
    t = sys.argv[1]; m = sys.argv[2] if len(sys.argv) > 2 else ''
    {'kinds': t_kinds, 'psi': t_psi, 'json': t_json, 'agg': t_agg, 'gauge': t_gauge, 'health': t_health}[t](m)
'''

PREP = ("cd /; pkill -f '^python3 /srv/lab/' 2>/dev/null; sleep 0.3; rm -rf /srv/lab /var/tmp/.wk /var/log/app3 /var/log/app4 /var/log/app3.err /var/log/app5.err /var/log/app6.err "
        "/tmp/kinds.txt /root/pressure.py /root/agg.py /tmp/routes.tsv /var/tmp/.lab_*; mkdir -p /srv/lab; " + put('/var/tmp/.lab_chk.py', CHK))

PY = r'''import base64, json, os, random, socket, subprocess, sys, time, urllib.request, urllib.error
def W(p, b, mode=0o644):
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w').write(base64.b64decode(b).decode()); os.chmod(p, mode)
def start(args, port=None, out='/dev/null'):
    p = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=open(out, 'a'), stderr=subprocess.STDOUT, start_new_session=True, cwd='/')
    if port:
        for i in range(60):
            try: socket.create_connection(('127.0.0.1', port), 1).close(); return p.pid
            except OSError: time.sleep(0.1)
        raise SystemExit('port %d did not open' % port)
    return p.pid
def get(url):
    try: return urllib.request.urlopen(url, timeout=5).status
    except urllib.error.HTTPError as e: return e.code
'''


def setup(py, files=()):
    body = PY + ''.join(f"W({p!r}, {b64(t)!r}, {m})\n" for p, t, m in files) + py
    return PREP + ' && ' + put('/var/tmp/.s.py', body) + ' && python3 /var/tmp/.s.py; rc=$?; rm -f /var/tmp/.s.py; exit $rc'


def run(task, arg=''):
    return f'python3 /var/tmp/.lab_chk.py {task} {arg}'.strip()


def restart_sh(app, port):
    return f'''#!/bin/sh
# {app} 를 다시 띄운다 (떠 있으면 먼저 끈다)
for p in $(pgrep -f '^python3 /srv/lab/{app}'); do kill "$p"; done
i=0; while [ $i -lt 30 ] && pgrep -f '^python3 /srv/lab/{app}' >/dev/null; do sleep 0.1; i=$((i+1)); done
setsid python3 /srv/lab/{app} </dev/null >>/var/log/{app.replace('.py', '')}.err 2>&1 &
i=0; while [ $i -lt 30 ] && ! nc -z 127.0.0.1 {port} 2>/dev/null; do sleep 0.1; i=$((i+1)); done
'''


# ---------- 1 프로세스 다섯
WORKER = r'''import os, sys, time
# 배치 작업자. 무엇을 할지는 띄운 쪽이 표준 입력으로 한 번만 알려 준다
role = sys.stdin.readline().strip()
fd = os.open('/var/tmp/.wk/%d.dat' % os.getpid(), os.O_RDWR | os.O_CREAT, 0o600)
buf = b'x' * 262144
if role == 'mem':
    hold = b'm' * (96 << 20)
if role == 'burst':
    t = time.time()
    while time.time() - t < 1.5: pass
    for i in range(600): os.pwrite(fd, buf, 0)
while True:
    if role == 'cpu':
        t = time.time()
        while time.time() - t < 0.12: pass
        time.sleep(0.38)
    elif role == 'io':
        os.pwrite(fd, buf, 0); os.pwrite(fd, buf, 0)
        time.sleep(0.2)
    else:
        time.sleep(1)
'''
S1 = setup(r'''
os.makedirs('/var/tmp/.wk', exist_ok=True)
roles = ['cpu', 'io', 'mem', 'idle', 'burst']; random.shuffle(roles); kinds = {}
for r in roles:
    p = subprocess.Popen(['python3', '/srv/lab/worker.py'], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, cwd='/')
    p.stdin.write((r + '\n').encode()); p.stdin.close()
    kinds[str(p.pid)] = 'idle' if r == 'burst' else r
json.dump({'kinds': kinds}, open('/var/tmp/.lab_answer.json', 'w'))
time.sleep(2.5)
''', [('/srv/lab/worker.py', WORKER, '0o644')])

# ---------- 2 PSI
S2 = setup(r'''
import importlib.machinery
C = importlib.machinery.SourceFileLoader('chk', '/var/tmp/.lab_chk.py').load_module()
os.makedirs('/srv/lab/psi_a', exist_ok=True); os.makedirs('/srv/lab/psi_b', exist_ok=True)
base = {k: random.randint(10 ** 8, 10 ** 10) for k in C.R}; inc = {'cpu': 50000, 'memory': 0, 'io': 1730000}
for k in C.R:
    open('/srv/lab/psi_a/' + k, 'w').write(C.psi_text(k, base[k], base[k] // 2, {'cpu': 0.3, 'memory': 0.0, 'io': 11.2}[k]))
    open('/srv/lab/psi_b/' + k, 'w').write(C.psi_text(k, base[k] + inc[k], base[k] // 2 + inc[k] // 3, {'cpu': 0.6, 'memory': 0.0, 'io': 15.4}[k]))
''')

# ---------- 3 JSON 로그
APP3 = r'''import logging, sys, time, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
sys.path.insert(0, '/srv/lab')
import logconf  # 로그 설정은 /srv/lab/logconf.py (시작할 때 한 번 읽는다)
# 상품 API(8300). 요청이 끝날 때마다 route·status·dur_ms 를 extra 로 넘겨 남긴다
log = logging.getLogger('shop.api')
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        t0 = time.monotonic(); route = urllib.parse.urlparse(self.path).path
        try:
            if route == '/items': code = 200
            elif route == '/slow':
                time.sleep(0.25); code = 200
            elif route == '/boom':
                code = 200; ratio = 1 / 0  # 아직 고치지 못한 버그
            else: code = 404
        except Exception:
            log.exception('handler failed', extra={'route': route})
            code = 500
        dur = round((time.monotonic() - t0) * 1000, 1)
        if dur > 200: log.warning('slow request %s took %.0fms', route, dur)
        log.info('request done', extra={'route': route, 'status': code, 'dur_ms': dur})
        self.send_response(code); self.send_header('Content-Length', '0'); self.end_headers()
ThreadingHTTPServer(('127.0.0.1', 8300), H).serve_forever()
'''
LOGCONF0 = '''import logging
# 로그 설정. app3.py 가 시작할 때 import 한다
logging.basicConfig(filename='/var/log/app3/app.log', level=logging.INFO,
                    format='%(asctime)s %(levelname)s %(name)s %(message)s')
'''
S3 = setup(r'''
os.makedirs('/var/log/app3', exist_ok=True)
start(['python3', '/srv/lab/app3.py'], 8300, '/var/log/app3.err')
for p in ['/items?id=7', '/slow', '/boom', '/items?id=8', '/cart']: get('http://127.0.0.1:8300' + p)
''', [('/srv/lab/app3.py', APP3, '0o644'), ('/srv/lab/logconf.py', LOGCONF0, '0o644'), ('/srv/lab/restart-app3.sh', restart_sh('app3.py', 8300), '0o755')])

# ---------- 4 집계
S4 = setup(r'''
import importlib.machinery
C = importlib.machinery.SourceFileLoader('chk', '/var/tmp/.lab_chk.py').load_module()
lines = C.gen_access(random.Random(), random.randint(2500, 3500))
os.makedirs('/var/log/app4', exist_ok=True)
open('/var/log/app4/access.jsonl', 'w').write('\n'.join(lines) + '\n')
json.dump({'want': C.agg_want(lines)}, open('/var/tmp/.lab_answer.json', 'w'))
''')

# ---------- 5 counter·gauge
APP5 = r'''import threading, time, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
# 결제 작업 서비스(8500). /work?ms=N 은 N 밀리초 걸리는 일, /fail 은 뒷단 오류로 500, /metrics 는 Prometheus 텍스트 형식
INFLIGHT = 0   # 지금 처리 중인 요청 수
DONE = {}      # 응답 코드별로 끝난 요청 수
LK = threading.Lock()
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def reply(self, code, body):
        b = body.encode(); self.send_response(code); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def work(self, u):
        if u.path == '/work':
            time.sleep(int(urllib.parse.parse_qs(u.query).get('ms', ['100'])[0]) / 1000); return 200
        if u.path == '/fail':
            time.sleep(0.05); raise RuntimeError('payment backend down')
        return 404
    def do_GET(self):
        global INFLIGHT
        u = urllib.parse.urlparse(self.path)
        if u.path == '/metrics': return self.reply(200, metrics())
        with LK: INFLIGHT += 1
        try:
            code = self.work(u)
        except Exception:
            return self.reply(500, 'error\n')
        with LK:
            INFLIGHT -= 1
            DONE[code] = DONE.get(code, 0) + 1
        self.reply(code, 'ok\n' if code == 200 else 'not found\n')
def metrics():
    with LK:
        out = ['# HELP app_inflight_requests Requests being processed now.', '# TYPE app_inflight_requests counter', 'app_inflight_requests %d' % INFLIGHT,
               '# HELP app_requests Finished requests.', '# TYPE app_requests gauge']
        out += ['app_requests{code="%d"} %d' % (c, n) for c, n in sorted(DONE.items())]
    return '\n'.join(out) + '\n'
ThreadingHTTPServer(('127.0.0.1', 8500), H).serve_forever()
'''
APP5_OK = APP5.replace('''        with LK: INFLIGHT += 1
        try:
            code = self.work(u)
        except Exception:
            return self.reply(500, 'error\\n')
        with LK:
            INFLIGHT -= 1
            DONE[code] = DONE.get(code, 0) + 1
        self.reply(code, 'ok\\n' if code == 200 else 'not found\\n')''', '''        with LK: INFLIGHT += 1
        code = 500
        try:
            code = self.work(u)
        except Exception:
            pass
        finally:
            with LK:
                INFLIGHT -= 1
                DONE[code] = DONE.get(code, 0) + 1
        self.reply(code, {200: 'ok\\n', 404: 'not found\\n'}.get(code, 'error\\n'))''').replace(
    "'# TYPE app_inflight_requests counter'", "'# TYPE app_inflight_requests gauge'").replace(
    "'# HELP app_requests Finished requests.', '# TYPE app_requests gauge'", "'# HELP app_requests_total Finished requests.', '# TYPE app_requests_total counter'").replace(
    "'app_requests{code=", "'app_requests_total{code=")
assert APP5_OK.count('finally') == 1 and 'app_requests_total{code=' in APP5_OK and 'TYPE app_inflight_requests gauge' in APP5_OK
S5 = setup(r'''
start(['python3', '/srv/lab/app5.py'], 8500, '/var/log/app5.err')
import threading
th = [threading.Thread(target=get, args=('http://127.0.0.1:8500' + p,)) for p in ['/work?ms=50'] * 4 + ['/fail'] * 3 + ['/x']]
for t in th: t.start()
for t in th: t.join()
''', [('/srv/lab/app5.py', APP5, '0o644'), ('/srv/lab/restart-app5.sh', restart_sh('app5.py', 8500), '0o755')])

# ---------- 6 live·ready
FAKEDB = r'''import socket
# 주문 DB 흉내(127.0.0.1:8601). 연결을 받기만 한다
s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(('127.0.0.1', 8601)); s.listen(64)
while True:
    c, _ = s.accept(); c.close()
'''
DBSH = '''#!/bin/sh
# 주문 DB 흉내를 끄고 켠다: db.sh stop | start
case "$1" in
stop) for p in $(pgrep -f '^python3 /srv/lab/fakedb.py'); do kill "$p"; done ;;
start) pgrep -f '^python3 /srv/lab/fakedb.py' >/dev/null || { setsid python3 /srv/lab/fakedb.py </dev/null >/dev/null 2>&1 & sleep 0.3; } ;;
*) echo "사용: $0 stop|start"; exit 2 ;;
esac
'''
APP6 = r'''import socket, threading, time, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
# 주문 조회 서비스(8600). 시작하면 캐시를 2초 동안 적재하고, 주문 DB(127.0.0.1:8601)에 붙어 일한다
WARM = threading.Event()
def warm():
    time.sleep(2)  # 캐시 적재 흉내
    WARM.set()
def db_ok():
    try:
        socket.create_connection(('127.0.0.1', 8601), 0.3).close(); return True
    except OSError:
        return False
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def reply(self, code, body):
        b = body.encode(); self.send_response(code); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        p = urllib.parse.urlparse(self.path).path
        if p == '/health':  # 지금은 확인 주소가 이것 하나다
            return self.reply(200, 'ok\n') if db_ok() else self.reply(503, 'db down\n')
        if p == '/items':
            if not WARM.is_set(): return self.reply(503, 'cache loading\n')
            return self.reply(200, '[1, 2, 3]\n')
        self.reply(404, 'not found\n')
threading.Thread(target=warm, daemon=True).start()
srv = ThreadingHTTPServer(('127.0.0.1', 8600), H)
srv.serve_forever()
'''
APP6_OK = APP6.replace('import socket, threading', 'import signal, socket, threading').replace(
    "        if p == '/items':", """        if p == '/livez':
            return self.reply(200, 'alive\\n')
        if p == '/readyz':
            ok = WARM.is_set() and not DRAIN.is_set() and db_ok()
            return self.reply(200 if ok else 503, 'ready\\n' if ok else 'not ready\\n')
        if p == '/items':""").replace("srv.serve_forever()", """DRAIN = threading.Event()
def on_term(sig, frame):
    DRAIN.set()                               # 먼저 준비 상태를 내린다
    threading.Timer(2, srv.shutdown).start()  # 2초 동안 받은 뒤 멈춘다
signal.signal(signal.SIGTERM, on_term)
srv.serve_forever()""")
assert APP6_OK.count('DRAIN') == 3 and '/readyz' in APP6_OK
S6 = setup(r'''
start(['python3', '/srv/lab/fakedb.py'], 8601)
start(['python3', '/srv/lab/app6.py'], 8600, '/var/log/app6.err')
''', [('/srv/lab/fakedb.py', FAKEDB, '0o644'), ('/srv/lab/db.sh', DBSH, '0o755'), ('/srv/lab/app6.py', APP6, '0o644'), ('/srv/lab/restart-app6.sh', restart_sh('app6.py', 8600), '0o755')])


b = SetBuilder(1498, '관측 기초 손연습 3: 같은 이름 프로세스가 쓰는 자원 가리기, PSI 로 막힌 자원 재기, 앱이 JSON 한 줄 로그 남기기, jq 없이 로그 집계, counter 와 gauge, live 와 ready',
               '대시보드 뒤에 있는 진짜 신호를 손으로 읽고 만들어 봅니다. 같은 명령줄로 도는 프로세스 다섯 개가 지금 무엇을 쓰는지 /proc 로 가리고, PSI 누적값으로 CPU·메모리·IO 가운데 어디서 기다렸는지 재고, '
               '앱이 처음부터 JSON 한 줄 로그를 남기게 바꾸고, jq 없이 중첩 JSON 로그를 경로별로 집계하고, 오류 때 새는 gauge 와 잘못 붙은 TYPE 을 고치고, 살아 있음과 받을 준비를 나눈 확인 주소를 만듭니다.',
               'linux', '관측', 144, 1498, '🩺',
               [{"title": "proc(5) — /proc/[pid]/stat, io, status", "url": "https://man7.org/linux/man-pages/man5/proc.5.html"},
                {"title": "PSI - Pressure Stall Information (커널 문서)", "url": "https://docs.kernel.org/accounting/psi.html"},
                {"title": "Python logging — LogRecord 속성", "url": "https://docs.python.org/3/library/logging.html#logrecord-attributes"},
                {"title": "Prometheus 메트릭 종류 (counter, gauge)", "url": "https://prometheus.io/docs/concepts/metric_types/"},
                {"title": "Kubernetes liveness·readiness 프로브", "url": "https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/"}], 1498)
b.use_case = '서버가 느릴 때 CPU·메모리·디스크 가운데 어디가 막혔는지 운영체제 신호로 가리고, 앱이 집계하기 좋은 로그·메트릭·확인 주소를 내놓게 만들 수 있어요.'

# 1
b.nt('같은 이름의 다섯 프로세스가 지금 쓰는 자원 가려내기',
     '배치 작업자 다섯 개가 모두 `python3 /srv/lab/worker.py` 라는 같은 명령줄로 돌고 있어서, 이름만으로는 누가 무엇을 하는지 알 수 없습니다. '
     '프로세스마다 **지금** 하는 일을 다음 기준으로 가려 `/tmp/kinds.txt` 에 `PID 종류` 꼴로 한 줄씩(다섯 줄) 쓰세요.\n\n'
     '- `cpu`: 2초 넘게 떨어뜨려 두 번 재면, 그 사이 CPU 시간(사용자+커널)이 0.1초 넘게 늘었다\n'
     '- `io`: 그 사이 파일에 쓴 바이트가 1 MB 넘게 늘었다\n'
     '- `mem`: 지금 실제로 차지한 메모리(RSS)가 64 MiB 를 넘는다\n'
     '- `idle`: 셋 다 아니다\n\n'
     '셋 가운데 둘에 걸리는 프로세스는 없습니다. 누적값을 한 번만 보면 예전에만 바빴던 프로세스에 속습니다. 워커는 끄지 마세요.',
     '프로세스 하나의 신호는 `/proc/PID/` 아래에 있습니다. CPU 시간은 `stat` 의 14·15번째 칸(단위 clock tick, `getconf CLK_TCK` 가 보통 100), 쓴 바이트는 `io` 의 `wchar`, RSS 는 `status` 의 `VmRSS` 입니다. '
     '`ps` 의 `%CPU` 는 프로세스가 시작된 뒤의 평균이라 "지금" 을 보여 주지 않습니다.',
     "pgrep -af '^python3 /srv/lab/worker.py'\n"
     "cat > /tmp/snap.sh <<'EOF'\n"
     "for p in $(pgrep -f '^python3 /srv/lab/worker.py'); do\n"
     "  echo \"$p $(awk '{print $14+$15}' /proc/$p/stat) $(awk '/^wchar/{print $2}' /proc/$p/io) $(awk '/^VmRSS/{print $2}' /proc/$p/status)\"\n"
     "done\n"
     "EOF\n"
     "sh /tmp/snap.sh > /tmp/s1; sleep 3; sh /tmp/snap.sh > /tmp/s2\n"
     "paste -d' ' /tmp/s1 /tmp/s2 | awk '{ c=$6-$2; w=$7-$3; k=\"idle\"; if (c > 10) k=\"cpu\"; else if (w > 1000000) k=\"io\"; else if ($8 > 65536) k=\"mem\"; print $1, k }' > /tmp/kinds.txt\n"
     "cat /tmp/kinds.txt\n\n"
     "# CPU 시간·wchar 는 시작부터 쌓인 카운터라 두 번 읽은 차이가 '지금' 이다. 한 번 읽은 큰 값은 예전에 바빴다는 뜻일 수도 있다(top 도 내부에서 같은 차이를 쓴다).\n"
     "# wchar 는 write 호출로 넘긴 바이트라 캐시에만 쓴 것도 센다. 실제 디스크까지 간 양은 write_bytes 다. VmRSS 는 지금 값(gauge)이라 한 번만 읽어도 된다",
     S1,
     [chk('다섯 워커를 빠짐없이 적었다', run('kinds', 'pids')),
      chk('워커마다 지금 쓰는 자원이 맞다', run('kinds', 'kind'))])

# 2
b.nt('PSI 로 CPU·메모리·IO 가운데 막힌 곳 재기',
     '커널은 `/proc/pressure/cpu`, `memory`, `io` 에 "일할 수 있는데 그 자원을 기다리느라 멈춘 시간" 을 적어 둡니다. `cat /proc/pressure/io` 로 보세요.\n\n'
     '```\nsome avg10=0.14 avg60=1.08 avg300=0.66 total=4102521\nfull avg10=0.14 avg60=1.08 avg300=0.65 total=3991360\n```\n\n'
     '`some` 은 기다린 작업이 하나라도 있던 시간, `full` 은 모두가 기다린 시간입니다. `total` 은 부팅 뒤 쌓인 **마이크로초**, `avg10` 은 커널이 계산한 최근 10초 평균 비율입니다.\n\n'
     '`python3 /root/pressure.py 폴더 초` 를 만드세요. 폴더 안 `cpu`·`memory`·`io` 파일의 `some` 줄 `total` 을 읽고, 주어진 초만큼 기다렸다가 다시 읽어 **그 사이** 기다린 비율(%)을 냅니다.\n\n'
     '- 비율 = total 증가량 ÷ (초 × 1,000,000) × 100, 소수 첫째 자리 (나누는 시간은 실제로 잰 시간이 아니라 주어진 초)\n'
     '- 출력은 네 줄: `cpu 12.5`, `memory 0.0`, `io 40.2`, 그리고 가장 큰 자원 이름 `worst io`. 셋 다 0.0 이면 `worst none`\n\n'
     '연습용으로 10초 간격을 두고 받아 둔 앞뒤 표본이 `/srv/lab/psi_a`, `/srv/lab/psi_b` 에 있습니다. 두 total 의 차이로 그 10초의 비율을 손으로 계산해 avg10 과 견줘 보세요(비슷하지만 같지는 않습니다. avg10 은 지수 평균이라 구간이 딱 맞지 않습니다). '
     '만든 뒤 `python3 /root/pressure.py /proc/pressure 5` 로 이 서버의 진짜 값도 보세요(컨테이너에서는 서버 전체 값입니다). 채점은 avg10 이 실제 구간과 다른 시험 폴더를 쓰는 동안 바꿔 가며 돌려 봅니다.',
     '`avg10` 은 이미 평균이라 "지금부터 몇 초 동안" 을 잴 수 없습니다. 카운터(`total`)는 두 번 읽어 차이를 냅니다. `some` 줄과 `full` 줄 모두에 `total=` 이 있으니 줄을 골라서 읽으세요.',
     "cat /proc/pressure/cpu /proc/pressure/memory /proc/pressure/io\n"
     "cat > /root/pressure.py <<'EOF'\n"
     "import sys, time\n"
     "d, sec = sys.argv[1], float(sys.argv[2])\n"
     "R = ('cpu', 'memory', 'io')\n"
     "def some_total(k):\n"
     "    for line in open('%s/%s' % (d, k)):\n"
     "        f = line.split()\n"
     "        if f and f[0] == 'some':\n"
     "            return int(dict(x.split('=') for x in f[1:])['total'])\n"
     "a = {k: some_total(k) for k in R}\n"
     "time.sleep(sec)\n"
     "pct = {k: round((some_total(k) - a[k]) / (sec * 1e6) * 100, 1) for k in R}\n"
     "for k in R: print(k, '%.1f' % pct[k])\n"
     "m = max(R, key=lambda k: pct[k])\n"
     "print('worst', m if pct[m] > 0 else 'none')\n"
     "EOF\n"
     "python3 /root/pressure.py /proc/pressure 3\n\n"
     "# avg10 은 커널이 지수 평균으로 낸 값이라 내가 정한 구간과 맞지 않는다. 장애 시점 앞뒤 비교나 내 수집기의 비율은 total 카운터 두 번 읽기로 낸다(Prometheus node_exporter 도 total 을 카운터로 내보낸다).\n"
     "# cpu some 이 높으면 CPU 가 모자라고, io 가 높으면 디스크를, memory 가 높으면 회수·스왑을 기다린 것이다. cgroup v2 에서는 /sys/fs/cgroup/<그룹>/cpu.pressure 로 컨테이너 몫만 본다",
     S2,
     [chk('시험 폴더로 그 구간의 비율과 가장 막힌 자원을 낸다', run('psi', 'synth')),
      chk('진짜 /proc/pressure 로도 같은 꼴을 낸다', run('psi', 'real'))])

# 3
b.nt('앱이 처음부터 JSON 한 줄 로그를 남기게 바꾸기',
     '상품 API(`127.0.0.1:8300`, `/srv/lab/app3.py`)는 요청이 끝날 때 `log.info(\'request done\', extra={\'route\': ..., \'status\': ..., \'dur_ms\': ...})` 처럼 값을 넘기지만, '
     '로그 설정(`/srv/lab/logconf.py`)이 평문 형식이라 그 값이 `/var/log/app3/app.log` 에 남지 않고, 예외가 나면 스택 트레이스가 여러 줄로 쪼개져 수집기가 줄마다 다른 기록으로 읽습니다. `curl 127.0.0.1:8300/boom` 을 보내고 로그를 보세요.\n\n'
     '`logconf.py` 만 고쳐 모든 기록이 **JSON 한 줄**로 남게 하세요. 키는 이렇습니다.\n\n'
     '- `ts`: UTC, 밀리초 세 자리, `Z` 로 끝남 (예: `2026-12-18T01:02:03.045Z`)\n'
     '- `level`: 수준 이름 소문자(`info`, `warning`, `error` …), `logger`: 로거 이름, `msg`: `%s` 를 채운 완성된 메시지\n'
     '- `extra` 로 넘긴 값(`route`, `status`, `dur_ms`)은 맨 위 키로, **형을 그대로**(`status` 는 숫자)\n'
     '- 예외가 있으면 `exc` 에 스택 트레이스 전체, 없으면 `exc` 키를 넣지 않음. 이 밖의 키는 넣지 않습니다\n\n'
     '`app3.py` 와 응답은 바꾸지 않고, 고친 뒤 `/srv/lab/restart-app3.sh` 로 다시 띄워 확인하세요. 채점은 앱을 직접 다시 띄워 여러 요청을 보내고 새로 남은 줄을 읽습니다.',
     'python logging 은 `Formatter` 의 `format(record)` 가 돌려준 문자열을 한 줄로 씁니다. `extra` 로 넘긴 값은 `record` 의 속성이 되니, 기본 LogRecord 에 원래 있는 속성 이름을 빼면 extra 만 남습니다. '
     '`json.dumps` 는 문자열 안의 줄바꿈을 `\\n` 으로 바꿔 한 줄을 지킵니다.',
     "curl -s -o /dev/null 127.0.0.1:8300/boom; tail -n 8 /var/log/app3/app.log\n"
     "cat > /srv/lab/logconf.py <<'EOF'\n"
     "import datetime, json, logging\n"
     "STD = set(vars(logging.makeLogRecord({}))) | {'message', 'asctime'}  # 기본 속성. 나머지가 extra\n"
     "class JsonFormatter(logging.Formatter):\n"
     "    def format(self, r):\n"
     "        t = datetime.datetime.fromtimestamp(r.created, datetime.timezone.utc)\n"
     "        d = {'ts': t.strftime('%Y-%m-%dT%H:%M:%S.') + '%03dZ' % (t.microsecond // 1000),\n"
     "             'level': r.levelname.lower(), 'logger': r.name, 'msg': r.getMessage()}\n"
     "        d.update({k: v for k, v in vars(r).items() if k not in STD})\n"
     "        if r.exc_info: d['exc'] = self.formatException(r.exc_info)\n"
     "        return json.dumps(d, ensure_ascii=False)\n"
     "h = logging.FileHandler('/var/log/app3/app.log'); h.setFormatter(JsonFormatter())\n"
     "logging.basicConfig(level=logging.INFO, handlers=[h])\n"
     "EOF\n"
     "/srv/lab/restart-app3.sh\n"
     "curl -s -o /dev/null 127.0.0.1:8300/items; curl -s -o /dev/null 127.0.0.1:8300/boom; tail -n 3 /var/log/app3/app.log\n\n"
     "# 남길 때부터 JSON 한 줄이면 수집기에 multiline 규칙도 정규식 파싱도 필요 없고, status 가 숫자로 남아 '>= 500' 같은 범위 조건을 바로 쓴다.\n"
     "# 평문 형식은 extra 값을 조용히 버린다. msg 에는 r.msg(틀) 대신 getMessage() 로 채운 문장을 넣어야 '%s' 가 남지 않는다",
     S3,
     [chk('새로 남는 기록이 정한 키의 JSON 한 줄이다', run('json'))])

# 4
b.nt('jq 없이 중첩 JSON 로그를 경로별로 집계하기',
     '`/var/log/app4/access.jsonl` 은 한 줄에 JSON 하나인 로그입니다. 요청 기록은 이렇게 생겼습니다.\n\n'
     '```\n{"ts": "...", "level": "info", "msg": "request done", "http": {"method": "GET", "route": "/pay", "status": 200}, "dur_ms": 41.2, "trace_id": "..."}\n```\n\n'
     '`http` 가 없는 기록(다른 종류의 로그)도 섞여 있고, 시간 초과(504)는 `dur_ms` 가 `null` 이며, 재시작 때 잘린 줄처럼 JSON 이 아닌 줄도 몇 개 있습니다. 이 서버에는 jq 가 없습니다.\n\n'
     '표준 입력으로 이런 로그를 읽어 다음을 출력하는 `/root/agg.py` 를 만드세요.\n\n'
     '- 요청 기록의 경로(`http.route`)마다 한 줄: `경로<탭>요청 수<탭>5xx 수<탭>p95`, 경로 이름 순서\n'
     '- 요청 수·5xx 수(`status` 가 500 이상)는 `dur_ms` 가 null 인 것도 셉니다. p95 는 null 을 뺀 `dur_ms` 를 오름차순으로 놓고 **ceil(0.95 × 개수)번째** 값, 소수 첫째 자리\n'
     '- 마지막 줄: `broken<탭>JSON 이 아닌 줄 수`\n\n'
     '그다음 `/var/log/app4/access.jsonl` 의 결과를 `/tmp/routes.tsv` 에 남기세요. 채점은 처음 보는 입력으로 `agg.py` 를 다시 돌려 봅니다.',
     '`grep \'"status": 5\'` 로 세면 메시지 안에 같은 글자가 든 경고 줄까지 셉니다. 줄마다 `json.loads` 로 읽고, 실패하면 깨진 줄로 셉니다. n번째는 1부터 세니 목록 인덱스로는 하나를 빼야 합니다.',
     "head -n 3 /var/log/app4/access.jsonl\n"
     "cat > /root/agg.py <<'EOF'\n"
     "import json, math, sys\n"
     "per, broken = {}, 0\n"
     "for line in sys.stdin:\n"
     "    try: d = json.loads(line)\n"
     "    except ValueError:\n"
     "        broken += 1; continue\n"
     "    h = d.get('http')\n"
     "    if not h: continue\n"
     "    c = per.setdefault(h['route'], [0, 0, []]); c[0] += 1\n"
     "    if h['status'] >= 500: c[1] += 1\n"
     "    if d.get('dur_ms') is not None: c[2].append(d['dur_ms'])\n"
     "for r in sorted(per):\n"
     "    n, e, ds = per[r]; ds.sort()\n"
     "    print('%s\\t%d\\t%d\\t%.1f' % (r, n, e, ds[math.ceil(0.95 * len(ds)) - 1]))\n"
     "print('broken\\t%d' % broken)\n"
     "EOF\n"
     "python3 /root/agg.py < /var/log/app4/access.jsonl > /tmp/routes.tsv; cat /tmp/routes.tsv\n\n"
     "# 글자 grep 은 메시지 안의 같은 글자, 중첩 필드, null 을 구분하지 못한다. 구조화 로그는 파서로 읽어야 하고, 깨진 줄은 버리지 말고 수를 세어 둬야 수집 문제를 알아챈다.\n"
     "# 시간 초과는 지연 값이 없어도 요청 수·오류 수에는 들어가야 한다. 빼면 가장 나쁜 요청이 통계에서 사라져 p95 가 좋아 보인다",
     S4,
     [chk('처음 보는 입력도 경로별로 바르게 집계한다', run('agg', 'run')),
      chk('주어진 로그의 결과를 남겼다', run('agg', 'file'))])

# 5
b.nt('줄지 않는 처리 중 요청 수와 사라진 500 고치기',
     '결제 작업 서비스(`127.0.0.1:8500`, `/srv/lab/app5.py`)의 `/metrics` 를 보면 이상합니다. `curl -s 127.0.0.1:8500/metrics` 로 보세요.\n\n'
     '- 처리 중인 요청 수 `app_inflight_requests` 가 요청이 없는데도 0 으로 돌아오지 않고 계속 늘기만 합니다\n'
     '- 끝난 요청 수에 500 응답이 없습니다\n'
     '- TYPE 줄이 거꾸로라 Prometheus 가 두 값을 잘못 다룹니다\n\n'
     '`app5.py` 를 고쳐 다음처럼 내보내게 하고 `/srv/lab/restart-app5.sh` 로 다시 띄우세요.\n\n'
     '- `app_inflight_requests`: 지금 처리 중인 요청 수(`/metrics` 요청은 빼고). 오류로 끝난 요청도 끝나면 빠집니다\n'
     '- `app_requests_total{code="..."}`: 응답 코드별로 끝난 요청 수. 500 도 셉니다. 옛 이름 `app_requests` 는 없앱니다\n'
     '- 두 메트릭의 TYPE 줄을 값의 성질에 맞게\n'
     '- 응답 코드·내용은 지금과 같게(`/fail` 은 500)\n\n'
     '채점은 앱을 직접 다시 띄운 뒤 2초짜리 요청·실패 요청·없는 주소를 동시에 보내며 도중과 끝난 뒤의 `/metrics` 를 읽습니다.',
     '요청이 예외로 끝나는 길을 따라가 보세요. 수를 올렸다가 내리는 값은 어느 길로 끝나든 내려야 합니다. '
     '처리 중 요청 수는 오르내리는 값이고, 끝난 요청 수는 다시 띄우기 전까지 늘기만 하는 값입니다.',
     "curl -s 127.0.0.1:8500/metrics\n"
     "cat > /srv/lab/app5.py <<'EOF'\n" + APP5_OK + "EOF\n"
     "/srv/lab/restart-app5.sh\n"
     "curl -s -o /dev/null 127.0.0.1:8500/fail; curl -s 127.0.0.1:8500/metrics\n\n"
     "# 올리고 내리는 gauge 는 finally 에서 내려야 예외 길에서 새지 않는다. 새는 gauge 는 '처리 중 요청이 계속 늘어난다' 는 거짓 경보를 만든다.\n"
     "# counter 는 _total 이름에 TYPE counter 로 내보내야 rate()·increase() 가 재시작(0 으로 돌아감)을 리셋으로 보정한다. 오르내리는 값을 counter 로 두면 줄어들 때마다 리셋으로 오해해 큰 가짜 증가가 생긴다",
     S5,
     [chk('두 메트릭의 이름과 TYPE 이 값의 성질에 맞다', run('gauge', 'types')),
      chk('도중과 끝난 뒤의 값이 실제 요청과 맞는다', run('gauge', 'live'))])

# 6
b.nt('살아 있음과 받을 준비를 나눈 확인 주소 만들기',
     '주문 조회 서비스(`127.0.0.1:8600`, `/srv/lab/app6.py`)는 시작하면 캐시를 2초 동안 적재하고, 주문 DB(`127.0.0.1:8601`, 흉내)에 붙어 일합니다. 확인 주소는 DB 에 붙으면 200 인 `/health` 하나뿐인데, '
     '오케스트레이터가 이것을 "살아 있나" 와 "요청을 보내도 되나" 양쪽에 쓰다 보니, DB 가 잠깐 멈추면 멀쩡한 앱까지 다시 시작되고, 적재가 덜 끝난 앱에 요청이 갑니다. 또 배포 때 SIGTERM 을 받으면 바로 꺼져 받던 요청이 끊깁니다.\n\n'
     '`app6.py` 를 고쳐 다음을 지키게 하고 `/srv/lab/restart-app6.sh` 로 다시 띄우세요(`/health`·`/items` 는 그대로 둡니다).\n\n'
     '- `/livez`: 프로세스가 요청에 답할 수 있으면 200 (DB·적재와 상관없이)\n'
     '- `/readyz`: 적재가 끝났고 DB 에 연결되면 200, 아니면 503\n'
     '- SIGTERM 을 받으면 곧바로 `/readyz` 를 503 으로 바꾸고, **2초 동안** 다른 요청을 계속 처리한 뒤 끝납니다\n\n'
     'DB 흉내는 `/srv/lab/db.sh stop`, `start` 로 끄고 켭니다. 채점은 앱을 직접 다시 띄우고, DB 를 잠깐 끄고, SIGTERM 을 보내 봅니다.',
     '"다시 시작하면 나아지는가" 가 살아 있음의 기준이고, "지금 요청을 보내도 되는가" 가 준비의 기준입니다. '
     'SIGTERM 처리 함수 안에서 서버를 바로 멈추는 함수를 부르면 같은 스레드에서 서로 기다리다 멈출 수 있으니, 멈추는 일은 따로 미뤄 두세요.',
     "curl -s 127.0.0.1:8600/health; /srv/lab/db.sh stop; curl -s 127.0.0.1:8600/health; /srv/lab/db.sh start\n"
     "cat > /srv/lab/app6.py <<'EOF'\n" + APP6_OK + "EOF\n"
     "/srv/lab/restart-app6.sh\n"
     "curl -s 127.0.0.1:8600/livez; curl -s 127.0.0.1:8600/readyz; sleep 2.5; curl -s 127.0.0.1:8600/readyz\n\n"
     "# liveness 에 DB 같은 바깥 의존을 넣으면 DB 가 멈출 때 모든 앱이 함께 재시작돼 장애가 커진다. 바깥 의존·적재 상태는 readiness 로만 보고, 떨어지면 요청만 빠진다.\n"
     "# 종료 때 먼저 준비 상태를 내리고 잠시 받는 이유: 로드밸런서·엔드포인트 목록이 이 앱을 빼는 데 시간이 걸려, 그 사이 들어온 요청을 버리지 않으려는 것이다(신호 처리 함수에서 shutdown() 을 바로 부르면 serve_forever 와 같은 스레드라 멈춘다)",
     S6,
     [chk('시작 직후와 적재 뒤의 두 확인 주소가 맞다', run('health', 'warm')),
      chk('DB 가 멈춰도 살아 있음은 그대로고 준비만 빠진다', run('health', 'dep')),
      chk('종료 신호를 받으면 먼저 빠지고 잠시 받은 뒤 끝난다', run('health', 'term'))])

b.choice('부하 평균은 높은데 CPU 는 한가할 때',
         'vCPU 4개 서버가 느리다는 연락을 받고 확인한 값입니다.\n\n'
         '- `cat /proc/loadavg` → `9.80 9.10 7.40 3/412 22110`\n'
         '- `vmstat 1` 몇 줄 → `r` 1~3, `b` 8~9, `us` 4, `sy` 3, `id` 3, `wa` 90\n'
         '- `/proc/pressure/io` → `some avg10=86.02`, `full avg10=71.47`\n'
         '- `/proc/pressure/cpu` → `some avg10=2.10`\n\n'
         '가장 알맞은 판단을 고르세요.',
         '리눅스의 부하 평균에는 CPU 를 기다리는 프로세스 말고 무엇이 더 들어가는지, vmstat 의 `b` 와 `wa` 가 무엇을 세는지 떠올려 보세요.',
         ['디스크를 기다리며 멈춘 프로세스(vmstat b, D 상태)가 부하 평균을 올렸다. CPU 를 늘려도 나아지지 않고 IO 쪽을 봐야 한다',
          'CPU 가 모자라다. 부하 평균 9.8 이 vCPU 4개의 두 배를 넘었으니 vCPU 를 8개 이상으로 늘리면 대기가 풀린다',
          'wa 90 은 CPU 가 계산하느라 90% 를 쓴다는 뜻이라 CPU 포화다. PSI cpu 의 2.1 은 10초 평균이라 아직 덜 올라온 값이다',
          '메모리가 모자라 스왑 중이다. io 의 full 이 70 을 넘으면 커널이 메모리를 회수하려고 디스크를 쓰는 중이라는 뜻이다'], 0,
         '리눅스의 부하 평균은 CPU 를 쓰거나 기다리는 프로세스(R)에 더해 디스크 같은 IO 를 기다리며 멈춘 프로세스(D)도 셉니다. vmstat 의 `r` 은 1~3 으로 vCPU 4개보다 적고 `b`(D 상태)가 8~9 라, 부하 9.8 의 대부분은 IO 기다림입니다. '
         '`wa` 는 CPU 가 할 일이 없는데 IO 를 기다리는 프로세스가 있던 시간이라 오히려 CPU 가 놀고 있다는 뜻이고, PSI 도 io 86% 대 cpu 2% 로 같은 말을 합니다. 그래서 vCPU 를 늘려도 대기가 풀리지 않습니다. '
         '스왑이라면 PSI memory 가 함께 오르고 vmstat 의 `si`·`so` 가 0 이 아니어야 하는데 그런 근거는 없습니다. 다음 단계는 `iostat -x` 로 장치별 대기를, `/proc/PID/stat` 의 상태 D 로 멈춘 프로세스를 찾는 것입니다.')

b.fill('counter 와 gauge 에 맞는 PromQL 함수',
       '`app_requests_total` 은 counter, `app_inflight_requests` 는 gauge 입니다. 대시보드 두 패널의 식을 채우세요.\n\n'
       '- 위: 지난 5분 동안의 **평균 초당** 요청 수\n'
       '- 아래: 지난 5분 동안 동시에 처리한 요청 수의 **가장 큰 값**',
       '늘기만 하는 값은 구간의 기울기를, 오르내리는 값은 구간 안의 표본 자체를 봅니다.',
       'sum({0}(app_requests_total[5m]))\nmax({1}(app_inflight_requests[5m]))',
       ['rate', 'increase', 'deriv', 'max_over_time', 'sum_over_time', 'delta'], [0, 3],
       '`rate` 는 counter 의 구간 증가량을 초로 나눈 평균 초당 값이고, 앱 재시작으로 0 이 된 곳을 리셋으로 보고 이어 붙입니다. `increase` 는 같은 계산의 5분 합계라 "초당" 이 아닙니다. '
       '`max_over_time` 은 gauge 의 5분 안 표본 가운데 가장 큰 값입니다. `deriv`·`delta` 는 gauge 가 오르내린 기울기·차이라 최댓값이 아니고, `sum_over_time` 은 표본을 더해 긁기 간격에 따라 값이 바뀝니다. '
       'gauge 에 `rate` 를 쓰면 값이 줄 때마다 리셋으로 오해해 가짜 증가가 생깁니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# top 의 둘째 화면은 3초 동안의 CPU 사용이다. 지금 CPU 를 쓰는 것(%CPU)과 메모리가 큰 것(RES, KB)을 찾는다
top -b -d 3 -n 2 | grep python3

# 파일에 쓴 바이트(wchar)는 3초 사이를 두고 두 번 읽어 늘어난 것을 찾는다
grep wchar $(pgrep -f '^python3 /srv/lab/worker.py' | sed 's|.*|/proc/&/io|')
sleep 3
grep wchar $(pgrep -f '^python3 /srv/lab/worker.py' | sed 's|.*|/proc/&/io|')

# 어디에도 걸리지 않으면 idle 이다
cat > /tmp/kinds.txt <<'EOF'
23 idle
24 idle
25 io
26 mem
27 cpu
EOF

# CPU 시간·wchar 는 시작부터 쌓인 카운터라 두 번 읽은 차이가 '지금' 이다. 한 번 읽은 큰 값은 예전에 바빴다는 뜻일 수도 있다(top 도 내부에서 같은 차이를 쓴다).
# wchar 는 write 호출로 넘긴 바이트라 캐시에만 쓴 것도 센다. 실제 디스크까지 간 양은 write_bytes 다. VmRSS 는 지금 값(gauge)이라 한 번만 읽어도 된다''',
    5: '''curl -s 127.0.0.1:8500/metrics

# 오류가 나면 except 에서 바로 돌아가, 아래의 "빼고 세는" 줄을 지나치는 것이 원인이다.
# code 를 500 으로 두고 계속 내려가게 하면 오류도 빼고 센다
```edit /srv/lab/app5.py
             code = self.work(u)
         except Exception:
-            return self.reply(500, 'error\\n')
+            code = 500
         with LK:
             INFLIGHT -= 1
             DONE[code] = DONE.get(code, 0) + 1
-        self.reply(code, 'ok\\n' if code == 200 else 'not found\\n')
+        self.reply(code, {200: 'ok\\n', 404: 'not found\\n', 500: 'error\\n'}[code])
```

# 오르내리는 값은 gauge, 쌓이기만 하는 값은 counter 이고 이름이 _total 로 끝난다
```edit /srv/lab/app5.py
-        out = ['# HELP app_inflight_requests Requests being processed now.', '# TYPE app_inflight_requests counter', 'app_inflight_requests %d' % INFLIGHT,
-               '# HELP app_requests Finished requests.', '# TYPE app_requests gauge']
-        out += ['app_requests{code="%d"} %d' % (c, n) for c, n in sorted(DONE.items())]
+        out = ['# HELP app_inflight_requests Requests being processed now.', '# TYPE app_inflight_requests gauge', 'app_inflight_requests %d' % INFLIGHT,
+               '# HELP app_requests_total Finished requests.', '# TYPE app_requests_total counter']
+        out += ['app_requests_total{code="%d"} %d' % (c, n) for c, n in sorted(DONE.items())]
```

/srv/lab/restart-app5.sh
curl -s 127.0.0.1:8500/fail
curl -s 127.0.0.1:8500/metrics

# 처리 중 수는 오류로 끝난 요청도 내려야 한다. 새는 gauge 는 처리 중 요청이 계속 늘어난다는 거짓 경보를 만든다.
# counter 는 _total 이름에 TYPE counter 로 내보내야 rate()·increase() 가 재시작(0 으로 돌아감)을 알아채 보정한다''',
    6: '''# 살아 있음(/livez)은 답만 하면 되고, 받을 준비(/readyz)는 적재·DB·종료 중인지를 함께 본다
```edit /srv/lab/app6.py
             return self.reply(200, 'ok\\n') if db_ok() else self.reply(503, 'db down\\n')
+        if p == '/livez':
+            return self.reply(200, 'alive\\n')
+        if p == '/readyz':
+            if WARM.is_set() and db_ok() and not DRAIN.is_set(): return self.reply(200, 'ready\\n')
+            return self.reply(503, 'not ready\\n')
         if p == '/items':
```

# SIGTERM 을 받으면 먼저 준비 상태를 내리고(DRAIN), 2초 뒤에 서버를 멈춘다
```edit /srv/lab/app6.py
 threading.Thread(target=warm, daemon=True).start()
 srv = ThreadingHTTPServer(('127.0.0.1', 8600), H)
+DRAIN = threading.Event()
+def on_term(sig, frame):
+    DRAIN.set()
+    threading.Timer(2, srv.shutdown).start()
+signal.signal(signal.SIGTERM, on_term)
 srv.serve_forever()
```

```edit /srv/lab/app6.py
-import socket, threading, time, urllib.parse
+import signal, socket, threading, time, urllib.parse
 from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
```

/srv/lab/restart-app6.sh
curl -s 127.0.0.1:8600/livez; curl -s 127.0.0.1:8600/readyz                 # alive, not ready
sleep 2.5; curl -s 127.0.0.1:8600/readyz                                     # ready
/srv/lab/db.sh stop; curl -s 127.0.0.1:8600/livez; curl -s 127.0.0.1:8600/readyz; /srv/lab/db.sh start

# liveness 에 DB 같은 바깥 의존을 넣으면 DB 가 멈출 때 모든 앱이 함께 재시작돼 장애가 커진다. 바깥 의존·적재 상태는 readiness 로만 보고, 떨어지면 요청만 빠진다.
# 종료 때 먼저 준비 상태를 내리고 잠시 받는 이유: 로드밸런서·엔드포인트 목록이 이 앱을 빼는 데 시간이 걸려, 그 사이 들어온 요청을 버리지 않으려는 것이다(신호 처리 함수에서 shutdown() 을 바로 부르면 serve_forever 와 같은 스레드라 멈춘다)''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    2: dict(file='/root/pressure.py', runs=['cat /proc/pressure/io', 'python3 /root/pressure.py /proc/pressure 3'], code=r'''
# 사용: pressure.py 폴더 초
import sys, time

folder, sec = sys.argv[1], float(sys.argv[2])
NAMES = ['cpu', 'memory', 'io']


def some_total(name):
    # 파일의 some 줄에서 total= 뒤의 수를 꺼낸다
    for line in open(folder + '/' + name):
        if line.startswith('some'):
            return int(line.split('total=')[1])


before = {n: some_total(n) for n in NAMES}
pct = {}
#[ sec 초 기다렸다가 다시 읽어, 자원마다 기다린 비율을 pct[n] 에 넣는다 (소수 첫째 자리로 반올림)
#> total 은 부팅 뒤 쌓인 값이라 두 번 읽은 차이만 뜻이 있다. 단위가 마이크로초라 초에 1,000,000 을 곱해 나눈다
#| pct = {n: 0.0 for n in NAMES}
time.sleep(sec)
for n in NAMES:
    pct[n] = round((some_total(n) - before[n]) / (sec * 1000000) * 100, 1)
#]

for n in NAMES:
    print(n, pct[n])
#[ 가장 큰 자원 이름을 worst 뒤에 찍는다. 모두 0.0 이면 none 이다
#> max(..., key=pct.get) 은 pct 값이 가장 큰 이름을 고른다
#| print('worst none')
worst = max(NAMES, key=pct.get)
print('worst', worst if pct[worst] > 0 else 'none')
#]
'''),
    3: dict(file='/srv/lab/logconf.py', runs=['/srv/lab/restart-app3.sh', 'curl -s 127.0.0.1:8300/items; curl -s 127.0.0.1:8300/boom; tail -n 3 /var/log/app3/app.log'], desc=[('로그 설정(`/srv/lab/logconf.py`)이 평문 형식이라', '지금 도는 앱의 로그 설정이 평문 형식이라'), ('`logconf.py` 만 고쳐', 'JSON 으로 바꾸다 만 새 로그 설정이 `/srv/lab/logconf.py` 에 있습니다. 이 파일만 고쳐')], code=r'''
# 로그 설정. app3.py 가 시작할 때 import 한다
import datetime, json, logging

# 모든 기록에 원래 있는 속성 이름들. 여기 없는 속성이 extra 로 넘긴 값이다
STD = set(vars(logging.makeLogRecord({}))) | {'message', 'asctime'}


class JsonFormatter(logging.Formatter):
    def format(self, r):
        # r 이 기록 하나다. 돌려준 글자가 로그 한 줄이 된다
        t = datetime.datetime.fromtimestamp(r.created, datetime.timezone.utc)
        d = {'ts': t.isoformat(timespec='milliseconds').replace('+00:00', 'Z')}
        #[ level(소문자), logger, msg 를 넣는다. 쓸 것: r.levelname, r.name, r.getMessage()
        #> r.msg 는 %s 가 남아 있는 틀이고, getMessage() 가 값을 채운 문장이다
        d['level'] = r.levelname.lower()
        d['logger'] = r.name
        d['msg'] = r.getMessage()
        #]
        #[ vars(r) 의 이름과 값 가운데 STD 에 없는 것을 그대로 d 에 넣는다
        #> 글자로 바꾸지 않고 넣어야 status 가 숫자로 남는다
        for k, v in vars(r).items():
            if k not in STD:
                d[k] = v
        #]
        #[ r.exc_info 가 있으면 self.formatException(r.exc_info) 를 exc 에 넣는다
        #> 줄바꿈이 있어도 json.dumps 가 \n 글자로 바꿔 한 줄이 된다
        if r.exc_info:
            d['exc'] = self.formatException(r.exc_info)
        #]
        return json.dumps(d, ensure_ascii=False)


handler = logging.FileHandler('/var/log/app3/app.log')
handler.setFormatter(JsonFormatter())
logging.basicConfig(level=logging.INFO, handlers=[handler])
'''),
    4: dict(file='/root/agg.py', runs=['python3 /root/agg.py < /var/log/app4/access.jsonl > /tmp/routes.tsv; cat /tmp/routes.tsv'], code=r'''
import json, math, sys

count, errors, times = {}, {}, {}   # 경로 -> 요청 수, 5xx 수, dur_ms 목록
broken = 0
for line in sys.stdin:
    #[ line 을 JSON 으로 읽어 d 에 넣는다. JSON 이 아니면(ValueError) broken 을 1 늘리고 다음 줄로 간다
    #> 깨진 줄을 조용히 버리지 않고 세어 둔다
    #| d = {}
    try:
        d = json.loads(line)
    except ValueError:
        broken += 1
        continue
    #]
    if 'http' not in d:
        continue                    # 요청 기록이 아니다
    route = d['http']['route']
    count[route] = count.get(route, 0) + 1
    errors.setdefault(route, 0)
    times.setdefault(route, [])
    #[ status 가 500 이상이면 errors 를 늘리고, dur_ms 가 null(None) 이 아니면 times 에 넣는다
    #> 시간 초과(null)도 요청 수와 5xx 수에는 들어가고 p95 에서만 빠진다
    if d['http']['status'] >= 500:
        errors[route] += 1
    if d['dur_ms'] is not None:
        times[route].append(d['dur_ms'])
    #]

for route in sorted(count):
    v = sorted(times[route])
    #[ v 에서 ceil(0.95 × 개수)번째 값을 p95 에 넣는다 (올림은 math.ceil)
    #> 목록의 첫 값이 0번이라 1 을 뺀다
    #| p95 = 0
    p95 = v[math.ceil(0.95 * len(v)) - 1]
    #]
    print('%s\t%d\t%d\t%.1f' % (route, count[route], errors[route], p95))
print('broken\t%d' % broken)
'''),
})

if __name__ == '__main__':
    preview(b)
