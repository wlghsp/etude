import sys, os, base64, json; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1475: 관측 단원 146(장애 대응) 관측 장애 손연습 3 — 세트 1453(관측 장애 손연습 2) 뒤에 둔다.
# 근거: 2026-12-17 관측 분야 보강 지시(관측 장애 손연습 3). 단원 146 의 실습(1217·1219·1453)은 관측 도구 쪽 고장(카디널리티·스크레이프·수집기·회전·시간대·알림 지연)을 다룬다.
#   이 세트는 "관측은 정상인데 보이는 것이 틀린" 함정을 다룬다: 평균·중앙값에 가린 한 고객, 재시작을 값으로만 찾는 셈, 긁기 사이에 끝나는 폭증, 깜빡이는 알림, 버퍼에 갇힌 로그.
# 샌드박스 linux: Prometheus 바이너리는 없다. 3번은 진짜 python exporter 와 배치 프로세스(SIGSTOP 으로 채점 중 멈춤), 5번은 진짜 python 서비스의 stdout 버퍼(SIGINT 로 비우기),
#   4번은 Prometheus 규칙 평가(for·keep_firing_for, rules/alerting.go 의 상태 전이)를 흉내 낸 python 시뮬레이터, 2번은 학습자 스크립트를 숨은 입력으로 다시 돌린다.
# 비교한 세트: 1215:2(값이 줄어든 곳에서 카운터 리셋 찾기 — 여기서는 값이 줄지 않은 재시작을 process_start_time 으로 찾고, 여러 인스턴스·두 번 재시작을 스크립트로),
#   103:6(평균 대신 p95 개념 퀴즈)·1218:4(서버별 가용성 평균)·1463:1(경로별 RED — 여기서는 고객(tenant)별로 나눠야 보이는 느림, 표본이 적은 고객 거르기),
#   1453:6(평가 주기·for·group_wait 로 도착 시각 계산)·1218:3(소진 속도 알림 켜짐·꺼짐 시각)·103:5·9(for) — 여기서는 for 와 keep_firing_for 를 골라 깜빡임을 없애고 숨은 시계열로 채점,
#   1453:8(absent 빈칸, keep_firing_for 는 오답 보기) — 여기서는 keep_firing_for 를 실제로 쓴다, 1453:4(디버그 로그 폭주), 1452:5(마지막 성공 시각).
#   새 각도: 넣는 순간 최댓값을 기록하는 gauge 로 긁기 사이 폭증 잡기, stdout 블록 버퍼(SIGTERM 은 버퍼를 버리고 SIGINT 는 비운다), 재시작 감지에 changes(process_start_time_seconds).
# 값은 실행마다 무작위이고 정답은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다). 채점은 dash 에서 python3 로 돈다.


def b64(text): return base64.b64encode(text.encode()).decode()
def put(path, text): return f"echo {b64(text)} | base64 -d > {path}"


# Prometheus 규칙 평가 흉내 (rules/alerting.go: pending → for 경과 → firing, 거짓이면 pending 은 버리고 firing 은 keep_firing_for 동안 유지)
SIM = r'''import re
def dur(s):
    m = re.fullmatch(r'(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?', s.strip())
    if not s.strip() or not m: raise ValueError('시간 형식이 아닙니다: ' + s)
    return int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60 + int(m.group(3) or 0)
def read_rule(path):
    # 알림 항목(- alert: ...)과 같은 들여쓰기의 키만 읽는다. 들여쓰기가 틀린 키는 Prometheus 가 받지 않으니 여기서도 오류로 본다
    lines = open(path).read().split('\n')
    if any('\t' in l for l in lines): raise ValueError('YAML 에는 탭을 쓸 수 없습니다')
    at = [i for i, l in enumerate(lines) if re.match(r'^ *- alert:', l)]
    if len(at) != 1: raise ValueError('알림 규칙(- alert:)이 하나여야 합니다')
    col = lines[at[0]].index('alert'); keys = {}
    for i, l in enumerate(lines[at[0] + 1:]):
        if not l.strip() or l.lstrip().startswith('#'): continue
        ind = len(l) - len(l.lstrip(' '))
        if ind < col: break
        if ind > col: continue
        m = re.match(r'^ *([A-Za-z_]+):\s*(.*?)\s*$', l)
        if not m: raise ValueError('읽을 수 없는 줄입니다: ' + l.strip())
        if m.group(1) in keys: raise ValueError(m.group(1) + ' 가 두 번 있습니다')
        keys[m.group(1)] = m.group(2)
    bad = [x for x in lines if x.strip() and not x.lstrip().startswith('#') and re.match(r'^ *(for|keep_firing_for|expr):', x)
           and (len(x) - len(x.lstrip(' '))) != col]
    if bad: raise ValueError('들여쓰기가 alert 와 다른 줄이 있습니다: ' + bad[0].strip())
    if 'expr' not in keys: raise ValueError('expr 가 없습니다')
    th = re.search(r'>\s*([0-9.]+)$', keys['expr'])
    if not th: raise ValueError('expr 가 "식 > 숫자" 꼴이 아닙니다')
    return keys['expr'], float(th.group(1)), dur(keys.get('for', '0s')), dur(keys.get('keep_firing_for', '0s'))
def read_series(path):
    out = []
    for l in open(path):
        if l.strip() and not l.startswith('#'):
            hm, v = l.split(); h, m = hm.split(':'); out.append((int(h) * 60 + int(m), float(v)))
    return out
def simulate(series, th, hold, keep):
    st, active, since, ev = 'inactive', None, None, []
    for m, v in series:
        t = m * 60
        if v > th:
            since = None
            if st == 'inactive': st, active = 'pending', t; ev.append((m, 'pending'))
            if st == 'pending' and t - active >= hold: st = 'firing'; ev.append((m, 'firing'))
        elif st == 'pending': st = 'inactive'; ev.append((m, 'inactive'))
        elif st == 'firing':
            if keep:
                if since is None: since = t
                if t - since < keep: continue
            st = 'inactive'; ev.append((m, 'resolved'))
    return ev
'''

CHK = SIM + r'''
import json, os, random, signal, subprocess, sys, time, urllib.request, urllib.error
def fail(msg): print(msg); sys.exit(1)
def ans(): return json.load(open('/var/tmp/.lab_answer.json'))
def http(url, t=3):
    try:
        r = urllib.request.urlopen(url, timeout=t); return r.status, r.read().decode()
    except urllib.error.HTTPError as e: return e.code, e.read().decode()
    except Exception as e: fail('%s 에 연결하지 못했습니다: %s' % (url, e))
def size(p): return os.path.getsize(p) if os.path.exists(p) else 0

def t_exact(path):
    if not os.path.exists(path): fail(path + ' 이 없습니다')
    v = [l.split() for l in open(path) if l.strip()]
    if len(v) != 1 or v[0] != ans()[os.path.basename(path)].split(): fail('값이 다릅니다')

# ---------- 2 카운터 증가량
def gen_scr(rnd):
    names = sorted(rnd.sample(['worker-a', 'worker-b', 'worker-c', 'worker-d', 'worker-e'], 4))
    while True:
        kinds = {n: rnd.choice([[], ['drop'], ['hidden'], ['drop', 'hidden'], ['hidden', 'drop']]) for n in names}
        allk = [k for v in kinds.values() for k in v]
        if 'drop' in allk and 'hidden' in allk and any(not v for v in kinds.values()): break
    t0 = 1765929600 + rnd.randint(0, 80000) // 15 * 15; N = 60; rows = []; want = {}
    for n in names:
        while True:  # 값이 줄지 않은 재시작이 현실적으로 나오는 경우만 쓴다
            at = sorted(rnd.sample(range(10, N - 3), len(kinds[n])))
            if len(at) == 2 and at[1] - at[0] < 12: continue
            # hidden: worker 가 멈춰 긁기가 4~8번 실패한 사이에 재시작하고, 밀린 일을 처리해 값이 앞 값보다 커진 경우
            gap = {i: rnd.randint(4, 8) for i, k in zip(at, kinds[n]) if k == 'hidden'}
            hole = {j for i, g in gap.items() for j in range(i - g, i)}
            fresh = kinds[n][:1] == ['hidden']
            st = t0 - (rnd.randint(120, 900) if fresh else rnd.randint(3600, 90000)); v = rnd.randint(0, 60) if fresh else rnd.randint(2000, 90000)
            inc = 0; prev = None; out = []; ok = True
            for i in range(N):
                ts = t0 + i * 15
                if i in at:
                    if i in gap:
                        st = ts - rnd.randint(10, gap[i] * 15 - 5); cap = 3 * (ts - st)  # 재시작 뒤 초당 3개까지 따라잡는다
                        if v + 1 > cap: ok = False; break
                        v = rnd.randint(v + 1, cap)
                    else:
                        st = ts - rnd.randint(1, 14); v = rnd.randint(0, min(3 * (ts - st), v - 1))
                    inc += v
                elif prev is not None and i not in hole:
                    d = rnd.randint(0, 12); v += d; inc += d
                if i in hole: continue  # 멈춘 worker 는 일도 안 하고 긁기도 실패한다
                if 0 < i < N - 1 and rnd.random() < 0.05 and i not in at and i + 1 not in at and i + 1 not in hole: prev = v; continue  # 긁기 실패로 빠진 샘플
                out.append((ts, n, st, v)); prev = v
            if ok: break
        rows += out; want[n] = inc
    rows.sort()
    # 긁기 실패로 빠진 샘플이 있어도 합은 같다: 빠진 구간의 증가가 다음 샘플 차이에 들어간다
    return ['# ts instance process_start_time_seconds jobs_processed_total'] + ['%d %s %d %d' % r for r in rows], want
def t_inc(mode):
    p = '/root/increase'
    if not os.path.exists(p) or not os.access(p, os.X_OK): fail(p + ' 가 없거나 실행할 수 없습니다 (chmod +x)')
    for k in range(2):
        lines, want = gen_scr(random.Random())
        f = '/var/tmp/.lab_scr%d.txt' % k; open(f, 'w').write('\n'.join(lines) + '\n')
        try: r = subprocess.run([p, f], capture_output=True, text=True, timeout=10)
        except subprocess.TimeoutExpired: fail('10초 안에 끝나지 않았습니다')
        os.remove(f)
        if r.returncode != 0: fail('오류로 끝났습니다: ' + r.stderr.strip()[-300:])
        got = [l.split() for l in r.stdout.splitlines() if l.strip()]
        exp = [[n, str(want[n])] for n in sorted(want)]
        if got != exp: fail('새 긁기 기록에서 결과가 다릅니다.\n기대:\n%s\n받음:\n%s' % ('\n'.join(' '.join(x) for x in exp), r.stdout.strip()[:400]))

# ---------- 3 짧은 폭증
def metric(text, name):
    for l in text.splitlines():
        s = l.split()
        if len(s) == 2 and s[0] == name: return float(s[1])
    return None
def t_spike(mode):
    try: bp = int(open('/run/batch.pid').read())
    except (OSError, ValueError): bp = None
    if bp:
        try: os.kill(bp, signal.SIGSTOP)
        except OSError: bp = None
    try:
        def depth():
            st, t = http('http://127.0.0.1:9301/metrics', 2)
            if st != 200: fail('exporter 가 %s 를 돌려줍니다' % st)
            d = metric(t, 'lab_queue_depth')
            if d is None: fail('lab_queue_depth 가 사라졌습니다')
            return d, t
        for i in range(20):
            if depth()[0] < 5: break
            time.sleep(0.1)
        n = random.randint(300, 450)
        http('http://127.0.0.1:9301/burst?n=%d' % n); t0 = time.time()
        for i in range(40):
            d, t = depth()
            if d < 5: break
            time.sleep(0.1)
        else: fail('큐가 4초 안에 비지 않습니다 (작업자 처리 속도를 바꿨나요?)')
        if '# TYPE lab_queue_depth_max gauge' not in t: fail('lab_queue_depth_max 의 TYPE gauge 줄이 없습니다')
        m = metric(t, 'lab_queue_depth_max')
        if m is None: fail('lab_queue_depth_max 가 없습니다 (exporter 를 다시 띄웠나요?)')
        if m < 0.9 * n: fail('방금 %d 개가 몰렸는데 lab_queue_depth_max 가 %g 입니다' % (n, m))
        if m > n + 5: fail('lab_queue_depth_max 가 %g 로, 방금 몰린 %d 개보다 큽니다 (누적이 아니라 최근 10초 동안의 가장 큰 깊이입니다)' % (m, n))
        # 창이 지나면 내려와야 한다 (배치는 멈춰 있으니 그 사이 새 폭증은 없다): 감쇠 없는 누적 최댓값을 거른다
        time.sleep(max(0, t0 + 10.8 - time.time()))
        m2 = metric(depth()[1], 'lab_queue_depth_max')
        if m2 is None or m2 >= 0.5 * n: fail('폭증 뒤 10초가 지났는데 lab_queue_depth_max 가 %s 입니다. 최근 10초 창을 벗어난 값은 버려야 합니다' % m2)
    finally:
        if bp:
            try: os.kill(bp, signal.SIGCONT)
            except OSError: pass

# ---------- 4 깜빡이는 알림
def gen_series(rnd):
    while True:
        v = [round(rnd.uniform(0.003, 0.03), 4) for i in range(180)]
        s = rnd.randint(55, 80); e = s + rnd.randint(35, 50)
        for t in range(s, e): v[t] = round(rnd.uniform(0.07, 0.16), 4)
        lens = [3] + [rnd.randint(1, 3) for i in range(rnd.randint(1, 2))]; rnd.shuffle(lens)
        pos, t = [], s + 7
        for L in lens:
            t += rnd.randint(0, 6); pos.append((t, L)); t += L + 4
        if t > e - 4: continue
        for p, L in pos:
            for k in range(L): v[p + k] = round(rnd.uniform(0.02, 0.045), 4)
        sp = [1, 2, rnd.randint(1, 2)]; rnd.shuffle(sp); slots = []
        cand = [t for t in range(5, s - 12)] + [t for t in range(e + 12, 172)]
        ok = True
        for L in sp:
            c = [t for t in cand if all(abs(t - x) >= 8 for x in slots)]
            if not c: ok = False; break
            x = rnd.choice(c); slots.append(x)
            for k in range(L): v[x + k] = round(rnd.uniform(0.06, 0.12), 4)
        if ok: return [(540 + i, v[i]) for i in range(180)], 540 + s, 540 + e
def fmt(m): return '%02d:%02d' % (m // 60, m % 60)
def t_flap(mode):
    a = ans()
    try: expr, th, hold, keep = read_rule('/srv/prom/rules.yml')
    except (OSError, ValueError) as e: fail('규칙을 읽지 못했습니다: %s' % e)
    if ' '.join(expr.split()) != a['expr']: fail('expr 가 바뀌었습니다. 식과 문턱은 그대로 두고 for·keep_firing_for 로 고치세요')
    if 'alert: CheckoutErrorRateHigh' not in open('/srv/prom/rules.yml').read(): fail('알림 이름이 바뀌었습니다')
    cases = [(read_series('/srv/prom/error_ratio.txt'), a['s'], a['e'], '/srv/prom/error_ratio.txt')]
    rnd = random.Random()
    for i in range(3):
        sr, s, e = gen_series(rnd); cases.append((sr, s, e, '새 시계열 %d' % (i + 1)))
    for sr, s, e, name in cases:
        ev = simulate(sr, th, hold, keep)
        fire = [m for m, x in ev if x == 'firing']; res = [m for m, x in ev if x == 'resolved']
        if len(fire) != 1: fail('%s: firing 이 %d 번입니다 (사고 %s~%s 에 한 번이어야 합니다). firing 시각: %s' % (name, len(fire), fmt(s), fmt(e), ', '.join(fmt(m) for m in fire) or '없음'))
        if not (s <= fire[0] <= s + 5): fail('%s: 사고가 %s 에 시작했는데 firing 이 %s 입니다 (5분 안이어야 합니다)' % (name, fmt(s), fmt(fire[0])))
        if not res or res[0] > e + 10: fail('%s: 사고가 %s 에 끝났는데 resolved 가 %s 입니다 (10분 안이어야 합니다)' % (name, fmt(e), fmt(res[0]) if res else '없음'))

# ---------- 5 버퍼에 갇힌 로그
LOGP = '/var/log/pay/pay.log'
def wait_line(pid_id, off, sec=1.0):
    for i in range(int(sec * 20)):
        f = open(LOGP, errors='replace'); f.seek(min(off, size(LOGP))); t = f.read()
        if ('id=%s ' % pid_id) in t: return True
        time.sleep(0.05)
    return False
def pay_once(why):
    i = 'chk%06d' % random.randint(0, 999999); off = size(LOGP)
    st, _ = http('http://127.0.0.1:8701/pay?id=%s&amount=1000' % i)
    if st != 200: fail('결제 서비스가 %s 를 돌려줍니다' % st)
    if not wait_line(i, off): fail(why)
def t_buf(mode):
    if mode == 'kept':
        t = open(LOGP, errors='replace').read() if os.path.exists(LOGP) else ''
        miss = [i for i in ans()['ids'] if ('id=%s ' % i) not in t]
        if miss: fail('이미 처리한 결제 %d 건 가운데 %d 건의 로그가 없습니다 (버퍼에 있던 줄을 버리고 끝냈나요?)' % (len(ans()['ids']), len(miss)))
        return
    if mode == 'live':
        pay_once('결제를 처리했는데 1초 안에 로그에 줄이 보이지 않습니다'); return
    t = open(LOGP, errors='replace').read() if os.path.exists(LOGP) else ''
    if any(('id=%s ' % i) not in t for i in ans()['ids']): fail('이미 처리한 결제의 로그부터 남겨야 합니다 (그 전에는 채점이 서비스를 다시 띄우지 않습니다)')
    r = subprocess.run(['/srv/lab/start-pay.sh'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
    pay_once('start-pay.sh 로 다시 띄우면 로그가 다시 늦게 나옵니다. 시작 스크립트도 고치세요')

if __name__ == '__main__':
    t = sys.argv[1]; m = sys.argv[2] if len(sys.argv) > 2 else ''
    {'exact': t_exact, 'inc': t_inc, 'spike': t_spike, 'flap': t_flap, 'buf': t_buf}[t](m)
'''

PREP = ("cd /; pkill -f '^python3 /srv/lab/' 2>/dev/null; pkill -f '^python3 -u /srv/lab/' 2>/dev/null; sleep 0.3; rm -rf /srv/lab /srv/prom /srv/grafana /var/log/api /var/log/pay /var/log/batch.log /var/log/queue.err "
        "/usr/local/bin/alert-sim /root/increase /tmp/*.txt /var/tmp/.lab_*; mkdir -p /srv/lab /srv/prom /srv/grafana; " + put('/var/tmp/.lab_chk.py', CHK))

PY = r'''import base64, importlib.machinery, json, math, os, random, socket, subprocess, sys, time, urllib.request, urllib.error
C = importlib.machinery.SourceFileLoader('chk', '/var/tmp/.lab_chk.py').load_module()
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
def get(url):
    try: return urllib.request.urlopen(url, timeout=5).status
    except urllib.error.HTTPError as e: return e.code
'''


def setup(py, files=()):
    body = PY + ''.join(f"W({p!r}, {b64(t)!r}, {m})\n" for p, t, m in files) + py
    return PREP + ' && ' + put('/var/tmp/.s.py', body) + ' && python3 /var/tmp/.s.py; rc=$?; rm -f /var/tmp/.s.py; exit $rc'


def run(task, arg=''):
    return f'python3 /var/tmp/.lab_chk.py {task} {arg}'.strip()


# ---------- 1 한 고객만 느림
S1 = setup(r'''
import datetime
os.makedirs('/var/log/api', exist_ok=True)
NAMES = ['acme', 'globex', 'initech', 'umbrella', 'hooli', 'stark', 'wayne', 'wonka', 'tyrell', 'cyberdyne', 'soylent', 'oscorp', 'vandelay', 'piedpiper', 'dunder']
def p(vals, q): s = sorted(vals); return s[math.ceil(len(s) * q / 100) - 1]
while True:
    ts = random.sample(NAMES, 13); slow, tiny, rest = ts[0], ts[1], ts[2:]
    cnt = {slow: random.randint(180, 260), tiny: 6}
    w = {t: random.randint(1, 10) for t in rest}; left = 8000 - sum(cnt.values())
    for t in rest: cnt[t] = max(120, left * w[t] // sum(w.values()))
    reqs = []
    for t, c in cnt.items():
        for i in range(c):
            d = int(random.lognormvariate(math.log(38), 0.5)) + 1
            if random.random() < 0.004: d = random.randint(200, 420)
            if t == tiny or (t == slow and random.random() < 0.55): d = random.randint(900, 2600) if t == slow else random.randint(2500, 4000)
            reqs.append((t, d))
    random.shuffle(reqs)
    allv = [d for t, d in reqs]
    big = {t: p([d for x, d in reqs if x == t], 99) for t in cnt if cnt[t] >= 100}
    top = sorted(big.values())
    if p(allv, 99) >= 800 and top[-1] > 3 * top[-2] and max(big, key=big.get) == slow: break
t0 = datetime.datetime(2026, 12, 17, 1, 0, tzinfo=datetime.timezone.utc)
with open('/var/log/api/access.jsonl', 'w') as f:
    for i, (t, d) in enumerate(reqs):
        at = t0 + datetime.timedelta(milliseconds=i * 3600000 // len(reqs))
        f.write(json.dumps({'ts': at.strftime('%Y-%m-%dT%H:%M:%S.') + '%03dZ' % (at.microsecond // 1000), 'tenant': t, 'method': random.choice(['GET', 'GET', 'POST']),
                            'path': random.choice(['/api/orders', '/api/items', '/api/cart']), 'status': 200, 'dur_ms': d}) + '\n')
open('/srv/grafana/latency-panel.txt', 'w').write('API 지연 패널 (2026-12-17 10:00~11:00 KST, 모든 요청)\n  평균   %.0f ms\n  중앙값 %d ms\n' % (sum(allv) / len(allv), p(allv, 50)))
json.dump({'overall.txt': '%d %d' % (p(allv, 50), p(allv, 99)), 'slow_tenant.txt': slow}, open('/var/tmp/.lab_answer.json', 'w'))
''')

# ---------- 2 카운터 증가량
S2 = setup(r'''
lines, want = C.gen_scr(random.Random())
open('/srv/prom/scrapes.txt', 'w').write('\n'.join(lines) + '\n')
first, last = {}, {}
for l in lines[1:]:
    ts, n, st, v = l.split(); first.setdefault(n, int(v)); last[n] = int(v)
open('/srv/grafana/panel.txt', 'w').write('"처리한 작업 수 (지난 15분)" 패널: 마지막 값 - 첫 값\n' + ''.join('  %s %d\n' % (n, last[n] - first[n]) for n in sorted(last)))
''')

# ---------- 3 짧은 폭증
QUEUE = r'''import random, threading, time, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
# 주문 큐(9301). 작업자가 0.01초마다 4개씩(초당 400개) 꺼내 처리한다. /burst?n= 은 배치가 주문을 한꺼번에 넣는 입구다
LK = threading.Lock(); depth = 0; enq = 0
def add(n):
    global depth, enq
    with LK:
        depth += n; enq += n
def worker():
    global depth
    while True:
        time.sleep(0.01)
        with LK: depth = max(0, depth - 4)
threading.Thread(target=worker, daemon=True).start()
def metrics():
    with LK: d, e = depth, enq
    return ['# HELP lab_queue_depth Orders waiting in the queue right now.', '# TYPE lab_queue_depth gauge', 'lab_queue_depth %d' % d,
            '# HELP lab_queue_enqueued_total Orders put into the queue.', '# TYPE lab_queue_enqueued_total counter', 'lab_queue_enqueued_total %d' % e]
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if u.path == '/metrics': b = ('\n'.join(metrics()) + '\n').encode()
        elif u.path == '/burst': add(int(urllib.parse.parse_qs(u.query).get('n', ['0'])[0])); b = b'ok\n'
        else: self.send_response(404); self.end_headers(); return
        self.send_response(200); self.send_header('Content-Type', 'text/plain; version=0.0.4'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
ThreadingHTTPServer(('127.0.0.1', 9301), H).serve_forever()
'''
BATCH = r'''import random, time, urllib.request
# 정산 배치: 15~22초마다 주문을 한꺼번에 큐에 넣는다
while True:
    time.sleep(random.uniform(15, 22)); n = random.randint(150, 250)
    try: urllib.request.urlopen('http://127.0.0.1:9301/burst?n=%d' % n, timeout=2).read()
    except OSError: continue
    with open('/var/log/batch.log', 'a') as f: f.write('%s burst n=%d\n' % (time.strftime('%H:%M:%S'), n))
'''
START_Q = '''#!/bin/sh
# 큐 exporter 를 다시 띄운다 (배치는 그대로 둔다)
[ -f /run/queue.pid ] && kill "$(cat /run/queue.pid)" 2>/dev/null; sleep 0.5
setsid python3 /srv/lab/queue.py </dev/null >>/var/log/queue.err 2>&1 &
echo $! > /run/queue.pid
sleep 0.7
'''
S3 = setup(r'''
start(['python3', '/srv/lab/queue.py'], 9301, '/run/queue.pid', '/var/log/queue.err')
start(['python3', '/srv/lab/batch.py'], None, '/run/batch.pid')
get('http://127.0.0.1:9301/burst?n=%d' % random.randint(150, 250))
open('/srv/prom/prometheus.yml', 'w').write("global:\n  scrape_interval: 10s\n\nscrape_configs:\n  - job_name: orders-queue\n    static_configs:\n      - targets: ['127.0.0.1:9301']\n")
''', [('/srv/lab/queue.py', QUEUE, '0o644'), ('/srv/lab/batch.py', BATCH, '0o644'), ('/srv/lab/start-queue.sh', START_Q, '0o755')])

# ---------- 4 깜빡이는 알림
ALERTSIM = '#!/usr/bin/env python3\n' + SIM + r'''
import sys
# Prometheus 규칙 평가 흉내: 1분마다 평가한다고 보고, 시계열의 각 분 값으로 알림 상태가 바뀌는 때를 찍는다
rules = sys.argv[1] if len(sys.argv) > 1 else '/srv/prom/rules.yml'
data = sys.argv[2] if len(sys.argv) > 2 else '/srv/prom/error_ratio.txt'
expr, th, hold, keep = read_rule(rules)
print('expr: %s | for: %ds | keep_firing_for: %ds' % (expr, hold, keep))
ev = simulate(read_series(data), th, hold, keep)
for m, s in ev: print('%02d:%02d %s' % (m // 60, m % 60, s))
print('firing 이 된 횟수: %d' % sum(1 for m, s in ev if s == 'firing'))
'''
RULES = '''groups:
  - name: checkout
    rules:
      - alert: CheckoutErrorRateHigh
        expr: job:checkout_error_ratio:rate1m > 0.05
        for: 0m
        labels:
          severity: page
        annotations:
          summary: 결제 오류율이 5% 를 넘었습니다
'''
S4 = setup(r'''
while True:
    sr, s, e = C.gen_series(random.Random())
    if sum(1 for m, x in C.simulate(sr, 0.05, 0, 0) if x == 'firing') >= 5: break
open('/srv/prom/error_ratio.txt', 'w').write('# 2026-12-17 job:checkout_error_ratio:rate1m (1분마다 평가)\n' + ''.join('%s %.4f\n' % (C.fmt(m), v) for m, v in sr))
json.dump({'expr': 'job:checkout_error_ratio:rate1m > 0.05', 's': s, 'e': e}, open('/var/tmp/.lab_answer.json', 'w'))
''', [('/usr/local/bin/alert-sim', ALERTSIM, '0o755'), ('/srv/prom/rules.yml', RULES, '0o644')])

# ---------- 5 버퍼에 갇힌 로그
PAY = r'''import datetime, threading, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
# 결제 서비스(8701). 처리한 결제를 표준 출력에 한 줄씩 찍는다. 표준 출력은 시작 스크립트가 /var/log/pay/pay.log 로 돌려 둔다
LK = threading.Lock(); paid = 0
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        global paid
        u = urllib.parse.urlparse(self.path); q = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
        if u.path == '/pay':
            with LK: paid += 1
            print('%s INFO paid id=%s amount=%s' % (datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%S.%fZ'), q.get('id'), q.get('amount')))
            b = b'ok\n'
        elif u.path == '/metrics':
            b = ('# HELP lab_payments_total Payments processed.\n# TYPE lab_payments_total counter\nlab_payments_total %d\n' % paid).encode()
        else:
            self.send_response(404); self.end_headers(); return
        self.send_response(200); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
ThreadingHTTPServer(('127.0.0.1', 8701), H).serve_forever()
'''
START_PAY = '''#!/bin/sh
# 결제 서비스를 다시 띄운다 (떠 있으면 먼저 끈다)
[ -f /run/pay.pid ] && kill "$(cat /run/pay.pid)" 2>/dev/null; sleep 0.5
setsid python3 /srv/lab/pay.py </dev/null >>/var/log/pay/pay.log 2>&1 &
echo $! > /run/pay.pid
sleep 0.7
'''
S5 = setup(r'''
os.makedirs('/var/log/pay', exist_ok=True)
start(['python3', '/srv/lab/pay.py'], 8701, '/run/pay.pid', '/var/log/pay/pay.log')
ids = ['P-%06d' % x for x in random.sample(range(100000, 999999), random.randint(35, 45))]
for i in ids: get('http://127.0.0.1:8701/pay?id=%s&amount=%d' % (i, random.randint(1, 300) * 100))
json.dump({'ids': ids}, open('/var/tmp/.lab_answer.json', 'w'))
''', [('/srv/lab/pay.py', PAY, '0o644'), ('/srv/lab/start-pay.sh', START_PAY, '0o755')])

b = SetBuilder(1475, '관측 장애 손연습 3: 평균에 가린 한 고객, 값이 줄지 않은 재시작, 긁기 사이에 끝나는 폭증, 깜빡이는 알림, 버퍼에 갇힌 로그',
               '관측은 멀쩡히 도는데 보이는 것이 틀린 장애를 손으로 풀어 봅니다. 평균·중앙값에 가린 한 고객의 느림을 로그에서 찾고, 재시작을 값이 아니라 프로세스 시작 시각으로 가려 카운터 증가량을 바로 세고, '
               '10초 긁기 사이에 끝나는 큐 폭증을 exporter 에서 잡고, for·keep_firing_for 로 깜빡이는 알림을 한 번만 울리게 하고, 메트릭은 올라가는데 로그가 비는 서비스의 버퍼를 줄 하나 잃지 않고 풉니다.',
               'linux', '관측', 146, 1475, '🔦',
               [{"title": "Prometheus 알림 규칙 (for, keep_firing_for)", "url": "https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/"},
                {"title": "PromQL changes()·resets()", "url": "https://prometheus.io/docs/prometheus/latest/querying/functions/#changes"},
                {"title": "Python -u 와 PYTHONUNBUFFERED", "url": "https://docs.python.org/3/using/cmdline.html#cmdoption-u"},
                {"title": "Prometheus 계측 모범 사례 (gauge 와 counter)", "url": "https://prometheus.io/docs/practices/instrumentation/"}], 1475)
b.use_case = '대시보드·알림·로그가 "정상"으로 보이는데 사용자는 아프다고 할 때, 관측이 놓친 곳(분포·재시작·긁기 간격·깜빡임·버퍼)을 짚어 바로잡을 수 있어요.'

# 1
b.nt('대시보드는 정상인데 한 고객만 느릴 때',
     '"주문 화면이 몇 초씩 걸린다"는 문의가 들어왔는데 지연 패널(`/srv/grafana/latency-panel.txt`)의 평균과 중앙값은 평소와 같습니다. 지난 1시간의 API 접근 로그가 `/var/log/api/access.jsonl` 에 있습니다(줄마다 `tenant` 고객, `dur_ms` 걸린 밀리초).\n\n'
     '1. 모든 요청의 **p50 과 p99** 를 `p50 p99` 꼴로 `/tmp/overall.txt` 에 쓰세요.\n'
     '2. 요청이 **100건 이상**인 고객 가운데 p99 가 가장 큰 고객 이름을 `/tmp/slow_tenant.txt` 에 쓰세요.\n\n'
     '백분위수는 값을 작은 것부터 늘어놓고 `올림(건수 × p / 100)` 번째(1부터 셈) 값으로 정합니다. 값은 정수 밀리초입니다.',
     '`dur_ms` 와 `tenant` 를 grep·sed·awk 로 뽑아 `sort -n` 한 뒤 몇 번째 값인지 세면 됩니다. 요청이 몇 건뿐인 고객은 몇 건만 느려도 p99 가 크게 나옵니다. 같은 계산을 되풀이하면 `pct() { sort -n | awk ...; }` 처럼 셸 함수 `pct` 로 묶어 두면 편합니다.',
     "cat /srv/grafana/latency-panel.txt\n"
     "sed 's/.*\"tenant\": \"\\([^\"]*\\)\".*\"dur_ms\": \\([0-9]*\\).*/\\1 \\2/' /var/log/api/access.jsonl > /tmp/td.out\n"
     "pct() { sort -n | awk -v p=$1 '{ v[NR] = $1 } END { i = int((NR * p + 99) / 100); print v[i] }'; }\n"
     "echo \"$(awk '{ print $2 }' /tmp/td.out | pct 50) $(awk '{ print $2 }' /tmp/td.out | pct 99)\" > /tmp/overall.txt\n"
     "for t in $(awk '{ print $1 }' /tmp/td.out | sort | uniq -c | awk '$1 >= 100 { print $2 }'); do\n"
     "  echo \"$(awk -v t=$t '$1 == t { print $2 }' /tmp/td.out | pct 99) $t\"; done | sort -rn | head -n 3\n"
     "for t in $(awk '{ print $1 }' /tmp/td.out | sort | uniq -c | awk '$1 >= 100 { print $2 }'); do\n"
     "  echo \"$(awk -v t=$t '$1 == t { print $2 }' /tmp/td.out | pct 99) $t\"; done | sort -rn | head -n 1 | awk '{ print $2 }' > /tmp/slow_tenant.txt\n"
     "cat /tmp/overall.txt /tmp/slow_tenant.txt\n\n"
     "# 전체 요청의 2~3% 를 내는 고객 하나가 몇 초씩 걸려도 평균·중앙값은 거의 움직이지 않는다. p99 와 고객별로 나눈 분포를 봐야 보인다.\n"
     "# 고객 id 를 메트릭 레이블로 다 넣으면 시계열이 폭증하니, 큰 고객만 레이블로 두거나 로그·trace 에서 나눠 본다(엑젬플러로 느린 요청의 trace 로 건너가기도 한다)",
     S1,
     [chk('전체 p50·p99 가 맞다', run('exact', '/tmp/overall.txt')),
      chk('느린 고객을 찾았다', run('exact', '/tmp/slow_tenant.txt'))])

# 2
b.nt('값이 줄지 않은 재시작까지 가려 카운터 증가량 세기',
     '"처리한 작업 수" 패널(`/srv/grafana/panel.txt`)이 마지막 값에서 첫 값을 빼서 그리는 바람에 어떤 worker 는 음수, 어떤 worker 는 너무 작게 나옵니다. 지난 15분의 긁기 기록이 `/srv/prom/scrapes.txt` 에 있습니다(줄마다 `시각 인스턴스 process_start_time_seconds jobs_processed_total`).\n\n'
     '긁기 기록 파일 경로를 인자로 받아 인스턴스마다 실제로 처리한 작업 수를 `인스턴스 증가량` 꼴로, 인스턴스 이름 순서로 찍는 실행 파일 `/root/increase` 를 만드세요(셸·awk·python 아무거나, `#` 로 시작하는 줄은 건너뜀).\n\n'
     '- 같은 인스턴스의 앞 샘플과 비교해 `process_start_time_seconds` 가 바뀌었거나 값이 줄었으면 **재시작**입니다. 재시작 뒤 값은 0 부터 다시 센 것이니 그 값 전체가 증가량입니다.\n'
     '- 재시작이 아니면 두 샘플의 차이가 증가량입니다. 인스턴스의 첫 샘플은 기준이라 더하지 않습니다.\n\n'
     '기록에는 긁기가 실패해 샘플이 빠진 구간도 있습니다(빠진 동안의 증가는 다음 샘플 차이에 들어 있습니다). 채점은 처음 보는 긁기 기록 두 개로 다시 돌립니다.',
     'worker 가 멈춰 긁기가 1~2분 실패한 사이에 재시작하고 밀린 일을 처리하면, 다음 샘플 값이 앞 샘플보다 커서 줄지 않은 것처럼 보입니다. 값만 보면 이 재시작을 놓칩니다. 인스턴스마다 앞 샘플의 시작 시각과 값을 awk 배열에 기억해 두세요.',
     "cat /srv/grafana/panel.txt; head -n 5 /srv/prom/scrapes.txt\n"
     "cat > /root/increase <<'EOF'\n"
     "#!/bin/sh\n"
     "awk '/^#/ || NF < 4 { next }\n"
     "  { n = $2; s = $3; v = $4 + 0\n"
     "    if (n in pv) { if (s != ps[n] || v < pv[n]) inc[n] += v; else inc[n] += v - pv[n] } else inc[n] += 0\n"
     "    ps[n] = s; pv[n] = v }\n"
     "  END { for (n in inc) printf \"%s %.0f\\n\", n, inc[n] }' \"$1\" | sort\n"
     "EOF\n"
     "chmod +x /root/increase\n"
     "/root/increase /srv/prom/scrapes.txt\n\n"
     "# Prometheus 의 rate()·increase() 는 값이 줄어든 곳만 리셋으로 보고 보정한다. 줄지 않은 재시작은 그 사이의 처리량을 잃는다.\n"
     "# 그래서 재시작 여부는 changes(process_start_time_seconds[...]) 로 따로 보고, 마지막-첫 값 같은 단순 차이는 카운터에 쓰지 않는다",
     S2,
     [chk('/root/increase 가 처음 보는 긁기 기록에서도 증가량을 바로 센다', run('inc'))])

# 3
b.nt('10초 긁기 사이에 끝나는 큐 폭증 잡기',
     '정산 배치(`/srv/lab/batch.py`)가 15~22초마다 주문을 한꺼번에 큐에 넣는데, 큐 길이 그래프는 늘 0 근처라 "주문이 1초 넘게 밀린다"는 불만과 맞지 않습니다. '
     '큐 exporter 는 `127.0.0.1:9301/metrics`(`/srv/lab/queue.py`)이고 Prometheus 는 10초마다 긁습니다(`/srv/prom/prometheus.yml`).\n\n'
     'exporter 에 gauge `lab_queue_depth_max` 를 더해 **최근 10초(긁기 간격) 동안 큐가 가장 길었을 때의 깊이**를 내보내게 하고(`# HELP`, `# TYPE ... gauge` 줄 포함), `/srv/lab/start-queue.sh` 로 다시 띄우세요. 기존 메트릭은 그대로 둡니다.\n\n'
     '채점은 배치를 잠시 멈추고 주문 수백 개를 한꺼번에 넣은 뒤, 큐가 다 비고 나서 긁어 `lab_queue_depth_max` 가 그 폭증을 담고 있는지 보고, 10초가 지난 뒤 다시 긁어 값이 내려왔는지(창을 벗어난 값을 버리는지) 봅니다.',
     '`for i in $(seq 30); do curl -s 127.0.0.1:9301/metrics | grep \'^lab_queue_depth \'; sleep 0.2; done` 처럼 촘촘히 보면 폭증이 몇 초 만에 끝나는 것이 보입니다. 큐 깊이는 언제만 커지는지 코드에서 찾아보세요.',
     "for i in $(seq 25); do curl -s 127.0.0.1:9301/metrics | grep '^lab_queue_depth '; sleep 0.2; done | sort -k2 -n | tail -n 1; cat /var/log/batch.log\n"
     "python3 - <<'EOF'\n"
     "p = '/srv/lab/queue.py'; s = open(p).read()\n"
     "s = s.replace('        depth += n; enq += n\\n', '        depth += n; enq += n\\n        PEAK.append((time.time(), depth))\\n')\n"
     "s = s.replace('def metrics():\\n    with LK: d, e = depth, enq\\n', 'PEAK = collections.deque()\\ndef metrics():\\n    with LK:\\n        d, e = depth, enq\\n'\n"
     "              '        while PEAK and PEAK[0][0] < time.time() - 10: PEAK.popleft()\\n        m = max([d] + [x for t, x in PEAK])\\n')\n"
     "s = s.replace(\"'lab_queue_depth %d' % d,\", \"'lab_queue_depth %d' % d, '# HELP lab_queue_depth_max Highest queue depth in the last 10 seconds.', '# TYPE lab_queue_depth_max gauge', 'lab_queue_depth_max %d' % m,\")\n"
     "open(p, 'w').write('import collections\\n' + s)\n"
     "EOF\n"
     "/srv/lab/start-queue.sh\n"
     "curl -s '127.0.0.1:9301/burst?n=300' > /dev/null; sleep 1.5; curl -s 127.0.0.1:9301/metrics | grep '^lab_queue_depth'\n\n"
     "# 깊이는 넣는 순간에만 커지니 넣을 때마다 기록하면 최댓값을 놓치지 않는다. 긁는 쪽(max_over_time, 짧은 긁기 간격)은 긁은 샘플만 보니 사이의 폭증을 되살릴 수 없다.\n"
     "# 긁을 때마다 0 으로 되돌리는 '지난 긁기 이후 최댓값' 은 Prometheus 가 둘(이중화)이면 서로 값을 빼앗는다. 넣은 수 counter 와 대기 시간 히스토그램을 함께 내보내는 것이 더 튼튼하다",
     S3,
     [chk('lab_queue_depth_max 가 긁기 사이에 끝난 폭증을 담는다', run('spike'))])

# 4
b.nt('for·keep_firing_for 로 깜빡이는 알림 잡기',
     '결제 오류율 알림(`/srv/prom/rules.yml`)이 오늘 아침 켜졌다 꺼졌다를 되풀이해 당직자가 호출을 여러 번 받았습니다. 그 시간의 평가 값은 `/srv/prom/error_ratio.txt`(1분마다)에 있고, '
     '`alert-sim` 은 규칙과 값으로 알림 상태가 바뀌는 때를 Prometheus 처럼 계산해 찍어 줍니다(`alert-sim 규칙파일 값파일`, 인자를 빼면 위 두 파일).\n\n'
     '`expr` 는 그대로 두고 `for` 와 `keep_firing_for` 만 정해 규칙을 고치세요. 이 서비스의 오류율은 이렇게 움직입니다.\n\n'
     '- 진짜 사고는 몇십 분 이어지는데, 그 사이에도 1~3분씩 문턱 아래로 내려가는 때가 있습니다.\n'
     '- 사고가 아닐 때도 1~2분짜리 튐이 있습니다.\n\n'
     '바라는 동작: 사고 하나에 firing 은 **한 번**, 튐에는 알림 없음, 사고가 시작되고 **5분 안에** firing, 사고가 끝나고 **10분 안에** resolved. '
     '채점은 이 파일과 처음 보는 시계열 세 개로 시뮬레이션합니다.',
     '`alert-sim` 으로 지금 규칙이 몇 번 firing 하는지부터 보세요. `for` 는 켜지기 전에 참이 이어져야 하는 시간, `keep_firing_for` 는 거짓이 된 뒤에도 켜 둘 시간입니다. 1분마다 평가할 때 참이 몇 번 이어져야 `for: 2m` 을 넘는지 세어 보세요.',
     "alert-sim | tail -n 4\n"
     "sed -i -e 's/^        for: 0m$/        for: 3m\\n        keep_firing_for: 5m/' /srv/prom/rules.yml\n"
     "cat /srv/prom/rules.yml\n"
     "alert-sim\n\n"
     "# for 는 짧은 튐을 거르고(켜기 쪽 문턱), keep_firing_for 는 사고 중 잠깐 내려간 값을 넘긴다(끄기 쪽 문턱). 둘이 히스테리시스를 만든다.\n"
     "# for 를 너무 길게 하면 늦게 울리고, keep_firing_for 를 너무 길게 하면 끝난 사고가 오래 켜져 다음 사고를 가린다. Alertmanager 의 묶기·반복 설정(group_interval·repeat_interval)도 호출을 일부 줄이지만, 규칙 자체가 켰다 껐다 하는 것은 for·keep_firing_for 로 고친다",
     S4,
     [chk('사고마다 한 번만, 튐에는 안 울리고, 제때 켜지고 꺼진다', run('flap'))])

# 5
b.nt('메트릭은 올라가는데 로그가 비어 있는 서비스',
     '결제 서비스(`127.0.0.1:8701`, `/srv/lab/pay.py`)의 `lab_payments_total` 은 이미 수십 건인데 로그 `/var/log/pay/pay.log` 에는 한 줄도 없습니다. 이 서비스는 처리한 결제를 `print` 로 표준 출력에 찍고, '
     '시작 스크립트 `/srv/lab/start-pay.sh` 가 표준 출력을 로그 파일로 돌려 둡니다.\n\n'
     '1. **이미 처리한 결제의 로그를 하나도 잃지 말고** 지금 프로세스를 끝내세요.\n'
     '2. 시작 스크립트를 고쳐 결제 줄이 처리하자마자 파일에 써지게 하고, 그 스크립트로 다시 띄우세요.\n\n'
     '채점은 예전 결제 줄이 모두 있는지, 새 결제가 1초 안에 로그에 보이는지, 시작 스크립트로 다시 띄워도 그런지 봅니다. **한 번 `kill`(SIGTERM)로 끝내면 버퍼에 있던 줄은 사라져 되돌릴 수 없습니다**(문제를 다시 시작해야 함). 끝내기 전에 먼저 생각해 보세요.',
     'python 은 표준 출력이 터미널이 아니라 파일이면 몇 KB 씩 모아 한 번에 씁니다. 모아 둔 것은 정상 종료할 때 쓰이는데, `kill` 의 기본 신호(TERM)와 Ctrl+C 의 신호(INT)가 python 에서 어떻게 다르게 끝나는지 생각해 보세요.',
     "curl -s 127.0.0.1:8701/metrics | grep '^lab_payments_total'; wc -l < /var/log/pay/pay.log\n"
     "kill -INT $(cat /run/pay.pid); sleep 1\n"
     "grep -c 'INFO paid' /var/log/pay/pay.log\n"
     "sed -i 's#setsid python3 /srv/lab/pay.py#setsid python3 -u /srv/lab/pay.py#' /srv/lab/start-pay.sh\n"
     "/srv/lab/start-pay.sh\n"
     "curl -s '127.0.0.1:8701/pay?id=T-1&amount=500' > /dev/null; sleep 0.2; tail -n 1 /var/log/pay/pay.log\n\n"
     "# python 은 SIGTERM 을 받으면 바로 죽어 버퍼를 버리고, SIGINT 는 KeyboardInterrupt 로 정상 종료하며 버퍼를 쓴다. 버퍼에 갇힌 줄은 죽은 뒤에는 되살릴 수 없다.\n"
     "# 단, 셸 스크립트에서 setsid ... & 로 띄운 프로세스는 SIGINT 가 무시된 채 시작할 수 있다(그러면 python 도 KeyboardInterrupt 를 걸지 않는다). 그때는 신호로 버퍼를 비울 수 없으니 처음부터 버퍼를 끈다(이 문제의 첫 프로세스는 setup 이 직접 띄워 SIGINT 가 살아 있다).\n"
     "# 컨테이너·서비스에서는 python -u 나 PYTHONUNBUFFERED=1(또는 print(..., flush=True), logging)로 줄마다 내보낸다. 크래시 직전 로그가 비어 있는 흔한 원인이다",
     S5,
     [chk('이미 처리한 결제의 로그가 모두 남았다', run('buf', 'kept')),
      chk('지금 도는 서비스의 새 결제가 1초 안에 로그에 보인다', run('buf', 'live')),
      chk('시작 스크립트로 다시 띄워도 새 결제가 바로 보인다', run('buf', 'script'))])

b.choice('15초 긁기로 1~2초짜리 폭증을 보려면',
         '큐 깊이 gauge 를 15초마다 긁는데, 배치가 넣은 주문은 1~2초 만에 처리되어 그래프에는 늘 0 근처로만 보입니다. 폭증을 대시보드와 알림에서 볼 수 있게 하는 방법으로 맞는 것을 고르세요.',
         '긁기 사이에 일어난 일을 나중에 알 수 있는 곳이 어디인지 생각해 보세요. 긁은 샘플에 없는 값은 쿼리로 만들어 낼 수 없습니다.',
         ['앱이 큐에 넣을 때마다 최근 15초의 깊이 최댓값을 기록해 gauge 로 내보낸다',
          '패널 식을 max_over_time(lab_queue_depth[15m]) 로 바꿔 구간에서 가장 큰 샘플을 보여 준다',
          'Grafana 패널의 최소 간격(Min interval)을 1초로 낮춰 더 촘촘한 점이 그려지게 한다',
          '패널 식을 rate(lab_queue_depth[1m]) 로 바꿔 짧은 변화를 초당 기울기로 잡아낸다'], 0,
         '긁기 사이의 값은 앱만 압니다. 앱이 최댓값(최근 창의 high-water mark)을 기록해 gauge 로 내보내거나, 넣은 개수를 counter 로 내보내면 `increase()` 로 몇 개가 몰렸는지 셀 수 있습니다. '
         '`max_over_time` 은 긁은 샘플 가운데 최댓값이라 긁을 때 0 이었으면 여전히 0 입니다. Grafana 최소 간격은 그리는 점만 촘촘해질 뿐 없는 샘플을 만들지 못합니다. '
         '`rate()` 는 counter 용이라 gauge 에 쓰면 오르내림을 리셋으로 잘못 읽습니다.')

b.fill('재시작과 카운터 리셋을 따로 세기',
       '2번에서 본 것처럼 값이 줄지 않은 재시작은 카운터 리셋으로 보이지 않습니다. 지난 1시간의 worker 재시작 횟수와, Prometheus 가 리셋으로 보고 보정한 횟수를 따로 보려 합니다. 빈칸을 고르세요.',
       '하나는 "값이 바뀐 횟수"를, 다른 하나는 "값이 줄어든 횟수"를 셉니다.',
       '# 지난 1시간 동안 다시 시작한 횟수 (값이 줄지 않은 재시작도 센다)\n{0}(process_start_time_seconds{job="worker"}[1h])\n\n# 지난 1시간 동안 카운터 값이 줄어든 횟수\n{1}(jobs_processed_total{job="worker"}[1h])',
       ['changes', 'resets', 'increase', 'delta', 'idelta'], [0, 1],
       '`changes()` 는 구간 안에서 값이 바뀐 횟수라, 재시작마다 새 값이 되는 `process_start_time_seconds` 에 쓰면 재시작 횟수가 됩니다. `resets()` 는 counter 값이 줄어든 횟수로, `rate()`·`increase()` 가 보정하는 곳과 같습니다. '
       '두 값이 다르면 값이 줄지 않은 재시작이 있었다는 뜻이고, 그 사이의 처리량은 increase() 에서 빠집니다. `increase` 는 증가량, `delta`·`idelta` 는 gauge 의 차이라 횟수를 세지 않습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /srv/grafana/latency-panel.txt
cd /var/log/api; head -n 2 access.jsonl

# 전체 7996건을 작은 것부터 늘어놓고 50%(3998번째), 99%(7917번째) 줄을 본다
grep -o 'dur_ms": [0-9]*' access.jsonl | cut -d' ' -f2 | sort -n | sed -n '3998p;7917p'
echo "39 1520" > /tmp/overall.txt

# 고객마다 건수와 p99 를 구한다. 100건이 안 되는 고객은 빼고 가장 큰 고객을 고른다
for t in $(grep -o '"tenant": "[^"]*' access.jsonl | cut -d'"' -f4 | sort -u); do
  n=$(grep -c "\\"$t\\"" access.jsonl)
  p99=$(grep "\\"$t\\"" access.jsonl | grep -o 'dur_ms": [0-9]*' | cut -d' ' -f2 | sort -n | sed -n "$(( (n * 99 + 99) / 100 ))p")
  echo "$p99 $t $n"
done | sort -n
echo stark > /tmp/slow_tenant.txt

# 전체 요청의 2~3% 를 내는 고객 하나가 몇 초씩 걸려도 평균·중앙값은 거의 움직이지 않는다. p99 와 고객별로 나눈 분포를 봐야 보인다.
# 고객 id 를 메트릭 레이블로 다 넣으면 시계열이 폭증하니, 큰 고객만 레이블로 두거나 로그·trace 에서 나눠 본다(엑젬플러로 느린 요청의 trace 로 건너가기도 한다)''',
    3: '''# 넣는 순간에만 길어진다. 넣을 때마다 (시각, 깊이)를 적어 두고, 긁을 때 최근 10초 것의 최댓값을 낸다
```edit /srv/lab/queue.py
-LK = threading.Lock(); depth = 0; enq = 0
+LK = threading.Lock(); depth = 0; enq = 0; seen = []
 def add(n):
     global depth, enq
     with LK:
         depth += n; enq += n
+        seen.append((time.time(), depth))
```

```edit /srv/lab/queue.py
 def metrics():
-    with LK: d, e = depth, enq
+    with LK:
+        d, e = depth, enq
+        seen[:] = [(t, x) for t, x in seen if t > time.time() - 10]   # 10초가 지난 것은 버린다
+        m = max([d] + [x for t, x in seen])
     return ['# HELP lab_queue_depth Orders waiting in the queue right now.', '# TYPE lab_queue_depth gauge', 'lab_queue_depth %d' % d,
+            '# HELP lab_queue_depth_max Highest queue depth in the last 10 seconds.', '# TYPE lab_queue_depth_max gauge', 'lab_queue_depth_max %d' % m,
```

/srv/lab/start-queue.sh
curl -s '127.0.0.1:9301/burst?n=300'; sleep 1.5; curl -s 127.0.0.1:9301/metrics | grep ^lab_queue_depth

# 깊이는 넣는 순간에만 커지니 넣을 때마다 기록하면 최댓값을 놓치지 않는다. 긁는 쪽(max_over_time, 짧은 긁기 간격)은 긁은 샘플만 보니 사이의 폭증을 되살릴 수 없다.
# 긁을 때마다 0 으로 되돌리는 '지난 긁기 이후 최댓값' 은 Prometheus 가 둘(이중화)이면 서로 값을 빼앗는다. 넣은 수 counter 와 대기 시간 히스토그램을 함께 내보내는 것이 더 튼튼하다''',
    4: '''alert-sim           # 켜졌다 꺼졌다를 되풀이한다

# 튐은 1~2분이니 3분 이어질 때만 켜고, 사고 중에 1~3분 내려가는 것은 5분까지 봐준다
```edit /srv/prom/rules.yml
         expr: job:checkout_error_ratio:rate1m > 0.05
-        for: 0m
+        for: 3m
+        keep_firing_for: 5m
         labels:
```

alert-sim

# for 는 짧은 튐을 거르고(켜기 쪽 문턱), keep_firing_for 는 사고 중 잠깐 내려간 값을 넘긴다(끄기 쪽 문턱). 둘이 히스테리시스를 만든다.
# for 를 너무 길게 하면 늦게 울리고, keep_firing_for 를 너무 길게 하면 끝난 사고가 오래 켜져 다음 사고를 가린다. Alertmanager 의 묶기·반복 설정(group_interval·repeat_interval)도 호출을 일부 줄이지만, 규칙 자체가 켰다 껐다 하는 것은 for·keep_firing_for 로 고친다''',
    5: '''curl -s 127.0.0.1:8701/metrics | grep '^lab_payments_total'; wc -l /var/log/pay/pay.log

# 결제 줄은 아직 프로세스의 버퍼에 있다. SIGINT(Ctrl+C 와 같은 신호)로 끝내면 python 이 버퍼를 쓰고 끝난다.
# 그 전에 다시 띄울 때 쓸 스크립트부터 고친다
# -u 를 붙이면 버퍼에 모으지 않고 바로 쓴다
```edit /srv/lab/start-pay.sh
-setsid python3 /srv/lab/pay.py </dev/null >>/var/log/pay/pay.log 2>&1 &
+setsid python3 -u /srv/lab/pay.py </dev/null >>/var/log/pay/pay.log 2>&1 &
```

# 다시 띄울 때도 도는 프로세스는 꼭 SIGINT 로 먼저 끝낸다. start-pay.sh 만 돌리면 버퍼에 남은 줄이 사라진다
kill -INT $(cat /run/pay.pid); sleep 1; /srv/lab/start-pay.sh
curl -s '127.0.0.1:8701/pay?id=T-1&amount=500'; sleep 0.5; tail -n 3 /var/log/pay/pay.log

# python 은 SIGTERM 을 받으면 바로 죽어 버퍼를 버리고, SIGINT 는 KeyboardInterrupt 로 정상 종료하며 버퍼를 쓴다. 버퍼에 갇힌 줄은 죽은 뒤에는 되살릴 수 없다.
# 단, 셸 스크립트에서 setsid ... & 로 띄운 프로세스는 SIGINT 가 무시된 채 시작할 수 있다(그러면 python 도 KeyboardInterrupt 를 걸지 않는다). 그때는 신호로 버퍼를 비울 수 없으니 처음부터 버퍼를 끈다(이 문제의 첫 프로세스는 setup 이 직접 띄워 SIGINT 가 살아 있다).
# 컨테이너·서비스에서는 python -u 나 PYTHONUNBUFFERED=1(또는 print(..., flush=True), logging)로 줄마다 내보낸다. 크래시 직전 로그가 비어 있는 흔한 원인이다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    2: dict(file='/root/increase', runs=['/root/increase /srv/prom/scrapes.txt'], hint='재시작은 두 가지로 압니다. `start != old_start` 이거나 `value < old_value` 이면 재시작입니다. 둘 중 하나만 맞아도 `value` 전체를 더하세요.', code=r'''
#!/usr/bin/env python3
# 사용: increase 긁기기록파일  ->  인스턴스마다 "이름 증가량"
import sys

inc = {}       # 인스턴스 -> 지금까지 더한 증가량
prev = {}      # 인스턴스 -> (앞 샘플의 시작 시각, 앞 샘플의 값)
for line in open(sys.argv[1]):
    if line.startswith('#') or not line.strip():
        continue
    ts, name, start, value = line.split()
    value = int(value)
    if name not in prev:
        inc[name] = 0              # 첫 샘플은 기준이라 더하지 않는다
    else:
        old_start, old_value = prev[name]
        #[ 재시작(start 가 바뀌었거나 값이 줄었음)이면 value 전체를, 아니면 앞 값과의 차이를 inc[name] 에 더한다
        #> 재시작한 뒤 금세 앞 값보다 커지면 값만 봐서는 모른다. 그래서 시작 시각도 함께 본다
        if start != old_start or value < old_value:
            inc[name] += value
        else:
            inc[name] += value - old_value
        #]
    prev[name] = (start, value)

for name in sorted(inc):
    print(name, inc[name])
'''),
})

if __name__ == '__main__':
    preview(b)
