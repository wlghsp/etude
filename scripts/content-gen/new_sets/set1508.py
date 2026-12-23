import sys, os, base64, json; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from set1216 import YAML_PY  # 실습 채점용 작은 YAML 읽개(PyYAML 이 이미지에 없다)
# 세트 1508: 관측 단원 146(장애 대응) 관측 장애 손연습 4 — 세트 1475(관측 장애 손연습 3) 뒤에 둔다.
# 근거: 2026-12-22 관측 분야 보강 지시(단원 146 다섯 번째 세트, 실습 60% 이상). 단원 146 의 실습(1217·1219·1453·1475)은 관측 도구가 틀리게 보여 주는 함정
#   (카디널리티·스크레이프·회전·시간대·평균·재시작·폭증·깜빡임·버퍼)을 다룬다. 이 세트는 "장애를 대응하는 사람의 손" 쪽이다:
#   사고 시각표 세우기, 울려야 했는데 안 울린 규칙 고치기, 재시작 전에 스택 증거 남기기, 감시가 죽은 것을 알리는 Watchdog·dead man's switch, 느린 로그 배송기에 막힌 앱 살리기.
# 샌드박스 linux: Prometheus·Alertmanager 바이너리는 없다. 2번은 Prometheus 규칙 평가(매처·비교·for)를 흉내 낸 python replay, 4번은 Alertmanager 라우팅 규칙(dispatch/route.go)을
#   채점이 따져 보고, 3번(faulthandler 스레드 덤프)·5번(파이프가 가득 찬 쓰기, /proc/PID/wchan·fd, SIGHUP 으로 설정 다시 읽기)은 진짜 python 프로세스다.
# 비교한 세트: 1453:6(평가 주기·for·group_wait 로 알림 도착 시각 계산 — 여기서는 사고 시각표의 탐지·완화·회복 시각과 걸린 분), 1218:3(소진 속도 알림 켜짐·꺼짐 시각),
#   104:7·10·11(알림 안 옴·레이블 오타로 빈 쿼리·라우트 — 여기서는 세 규칙의 서로 다른 원인(매처·단위·for)을 replay 로 찾아 숨은 평소·사고 시계열로 채점),
#   1475:4(for·keep_firing_for 로 깜빡임), 1462:5(silence·억제 뒤 나가는 알림), 1453:8(absent 빈칸 — 여기서는 경로 전체가 죽은 것을 밖에서 아는 Watchdog),
#   692:4(USR1 을 받으면 상태를 적는 스크립트 만들기 — 여기서는 이미 걸린 faulthandler 로 멈춘 프로세스의 스택을 재시작 전에 남기고 잠금을 쥔 함수를 읽음),
#   1475:5(stdout 블록 버퍼로 로그가 늦음 — 여기서는 반대로 로그를 받는 쪽이 느려 파이프가 차고 앱이 쓰기에서 멈춤), 1453:4(디버그 로그 폭주를 HUP 으로 끔),
#   516:6·7·711:4·986·1498(리눅스: 지운 파일·쓰기 많은 프로세스·fd 한도 — 같은 도구·상황이라 이 세트에서는 다루지 않음), 1217:2·5·1453:1(스크레이프 시간 초과·시계 어긋남 — 이미 있어 뺌).
#   새 각도: 영향·탐지·완화·회복 시각표와 TTD·TTR, 규칙이 빈 결과·단위·for 로 침묵하는 것, 스레드 덤프로 잠금 쥔 곳 찾기, Watchdog 경로와 group_interval 함정, 파이프 역압.
# 값은 실행마다 무작위이고 정답은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다). 채점은 dash 에서 python3 로 돈다.


def b64(text): return base64.b64encode(text.encode()).decode()
def put(path, text): return f"echo {b64(text)} | base64 -d > {path}"


# `메트릭{매처} 비교 숫자` 꼴의 식 읽기·맞추기 (1509 도 쓴다: from set1508 import EXPR_PY)
EXPR_PY = r'''
import re
_SEL = re.compile(r'^\s*([a-zA-Z_:][a-zA-Z0-9_:]*)\s*(?:\{(.*)\})?\s*(>=|<=|==|!=|>|<)\s*([-+]?(?:[0-9]+\.?[0-9]*|\.[0-9]+)(?:[eE][-+]?[0-9]+)?)\s*$')
_MAT = re.compile(r'\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*(=~|!~|!=|=)\s*"((?:[^"\\]|\\.)*)"\s*(?:,|$)')
def parse_expr(expr):
    m = _SEL.match(str(expr))
    if not m: raise ValueError('`메트릭{레이블 매처} 비교 숫자` 꼴이 아닙니다: ' + str(expr))
    name, body, op, num = m.groups(); ms = []; body = (body or '').strip(); pos = 0
    while pos < len(body):
        mm = _MAT.match(body, pos)
        if not mm or mm.end() == pos: raise ValueError('레이블 매처를 읽지 못했습니다: {' + body + '}')
        v = mm.group(3).replace('\\"', '"').replace('\\\\', '\\')
        if mm.group(2) in ('=~', '!~'):
            try: re.compile(v)
            except re.error: raise ValueError('정규식을 읽지 못했습니다: ' + v)
        ms.append((mm.group(1), mm.group(2), v)); pos = mm.end()
    return name, ms, op, float(num)
def sel_match(ms, labels):
    for k, op, v in ms:
        x = labels.get(k, '')
        if op == '=' and x != v: return False
        if op == '!=' and x == v: return False
        if op in ('=~', '!~') and (re.fullmatch(v, x) is not None) != (op == '=~'): return False
    return True
def compare(op, a, b):
    return {'>': a > b, '<': a < b, '>=': a >= b, '<=': a <= b, '==': a == b, '!=': a != b}[op]
'''

# Prometheus 규칙 평가 흉내 (rules/alerting.go: 시계열(레이블 묶음)마다 pending → for 경과 → firing, 거짓이면 pending 은 버리고 firing 은 keep_firing_for 동안 유지)
SIM = r'''
def dur(s):
    s = str(s if s is not None else '0s').strip()
    if s == '0': return 0
    m = re.fullmatch(r'(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?', s)
    if not s or not m or s in ('',): raise ValueError('시간 형식이 아닙니다: ' + s)
    return int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60 + int(m.group(3) or 0)
def read_rules(path):
    try: doc = load(open(path).read())
    except YErr as e: raise ValueError('YAML 을 읽지 못했습니다: ' + str(e))
    out = []
    for g in (doc or {}).get('groups') or []:
        for r in (g or {}).get('rules') or []:
            if not isinstance(r, dict) or 'alert' not in r: continue
            name, ms, op, th = parse_expr(r.get('expr'))
            out.append(dict(alert=str(r['alert']), expr=str(r.get('expr')), name=name, ms=ms, op=op, th=th,
                            hold=dur(r.get('for', '0s')), keep=dur(r.get('keep_firing_for', '0s')), labels=r.get('labels') or {}))
    return out
_LINE = re.compile(r'^(\d\d):(\d\d)\s+([a-zA-Z_:][a-zA-Z0-9_:]*)\{(.*)\}\s+(\S+)$')
def read_data(path):
    rows = []
    for l in open(path):
        l = l.strip()
        if not l or l.startswith('#'): continue
        m = _LINE.match(l)
        if not m: raise ValueError('읽을 수 없는 줄: ' + l)
        rows.append((int(m.group(1)) * 60 + int(m.group(2)), m.group(3), dict(re.findall(r'(\w+)="([^"]*)"', m.group(4))), float(m.group(5))))
    return rows
def key(lb): return '{' + ', '.join('%s="%s"' % (k, lb[k]) for k in sorted(lb)) + '}'
def replay(rule, rows):
    """돌려줌: (맞은 시계열 수, [(분, 상태, 시계열)])"""
    mins = sorted(set(r[0] for r in rows)); seen = set(); st = {}; ev = []
    by = {}
    for m, n, lb, v in rows:
        if n == rule['name'] and sel_match(rule['ms'], lb): by.setdefault(m, {})[key(lb)] = v; seen.add(key(lb))
    for m in mins:
        t = m * 60; cur = by.get(m, {})
        for k in sorted(seen):
            s = st.setdefault(k, {'st': 'inactive', 'active': None, 'since': None})
            true = k in cur and compare(rule['op'], cur[k], rule['th'])
            if true:
                s['since'] = None
                if s['st'] == 'inactive': s['st'], s['active'] = 'pending', t; ev.append((m, 'pending', k))
                if s['st'] == 'pending' and t - s['active'] >= rule['hold']: s['st'] = 'firing'; ev.append((m, 'firing', k))
            elif s['st'] == 'pending': s['st'] = 'inactive'; ev.append((m, 'inactive', k))
            elif s['st'] == 'firing':
                if rule['keep']:
                    if s['since'] is None: s['since'] = t
                    if t - s['since'] < rule['keep']: continue
                s['st'] = 'inactive'; ev.append((m, 'resolved', k))
    return len(seen), ev
'''

# 2번 시계열 만들기 (사고 시계열과 평소 시계열)
GEN = r'''
import random
def gen_data(rnd, incident):
    N = 180; rows = []; S = {}
    def blips(n, width, avoid):
        # 첫 튐은 가장 긴 폭(width 분)으로, 나머지는 1~width 분
        out = []
        while len(out) < n:
            s = rnd.randint(3, N - 8)
            if any(abs(s - a) < 14 for a in avoid) or any(abs(s - x) < 8 for x, w in out): continue
            out.append((s, width if not out else rnd.randint(1, width))); avoid.append(s)
        return out
    inc = {}
    if incident:
        for k in ('err', 'lat', 'q'): inc[k] = (rnd.randint(25, 125), rnd.randint(17, 28))
    def inside(k, m): return k in inc and inc[k][0] <= m < inc[k][0] + inc[k][1]
    def near(k): return [inc[k][0], inc[k][0] + inc[k][1]] if k in inc else []
    eb = blips(2, 2, near('err')); lb = blips(2, 2, near('lat')); qb = blips(2, 4, near('q'))
    def inb(bl, m): return any(s <= m < s + w for s, w in bl)
    st_s = rnd.randint(10, 90); st_w = rnd.randint(20, 40); ad_s = rnd.randint(10, 120); ad_w = rnd.randint(15, 30)
    for m in range(N):
        hm = '%02d:%02d' % (m // 60, m % 60)
        e = rnd.uniform(0.07, 0.3) if inside('err', m) else rnd.uniform(0.06, 0.09) if inb(eb, m) else rnd.uniform(0.001, 0.012)
        rows.append('%s job:http_errors:ratio5m{job="checkout-api"} %.4f' % (hm, e))
        rows.append('%s job:http_errors:ratio5m{job="checkout-api-staging"} %.4f' % (hm, rnd.uniform(0.1, 0.4) if st_s <= m < st_s + st_w else rnd.uniform(0.0, 0.03)))
        rows.append('%s job:http_errors:ratio5m{job="search-api"} %.4f' % (hm, rnd.uniform(0.0, 0.01)))
        l = rnd.uniform(0.9, 2.6) if inside('lat', m) else rnd.uniform(0.6, 0.95) if inb(lb, m) else rnd.uniform(0.08, 0.32)
        rows.append('%s job:http_request_duration_seconds:p99_5m{job="api"} %.3f' % (hm, l))
        rows.append('%s job:http_request_duration_seconds:p99_5m{job="admin"} %.3f' % (hm, rnd.uniform(0.7, 1.3) if ad_s <= m < ad_s + ad_w else rnd.uniform(0.3, 0.45)))
        if inside('q', m): a = 650 + (m - inc['q'][0]) * rnd.uniform(40, 70)
        elif inb(qb, m): a = rnd.uniform(650, 1000)
        else: a = rnd.uniform(4, 140)
        rows.append('%s queue_oldest_message_age_seconds{queue="orders"} %.0f' % (hm, a))
        rows.append('%s queue_oldest_message_age_seconds{queue="orders-retry"} %.0f' % (hm, rnd.uniform(900, 3200)))
        rows.append('%s queue_oldest_message_age_seconds{queue="emails"} %.0f' % (hm, rnd.uniform(1, 60)))
    return rows, {k: v[0] for k, v in inc.items()}
'''

CHK = YAML_PY + EXPR_PY + SIM + GEN + r'''
import json, os, random, signal, subprocess, sys, time, urllib.request, urllib.error
def fail(msg): print(msg); sys.exit(1)
def ans(): return json.load(open('/var/tmp/.lab_answer.json'))
def lines(path):
    if not os.path.exists(path): fail(path + ' 이 없습니다')
    return [' '.join(l.split()) for l in open(path, errors='replace') if l.strip()]
def http(url, t=3):
    try:
        r = urllib.request.urlopen(url, timeout=t); return r.status, r.read().decode(errors='replace')
    except urllib.error.HTTPError as e: return e.code, ''
    except Exception as e: return None, str(e)
def alive(pid):
    try:
        os.kill(pid, 0)
        return open('/proc/%d/stat' % pid).read().split(') ')[1].split()[0] != 'Z'
    except Exception: return False
def pidof(p):
    try: return int(open(p).read().strip())
    except Exception: return None

# ---------- 1 시각표
def t_timeline(mode):
    a = ans()
    if mode == 'tl':
        if lines('/root/timeline.txt') != a['timeline']: fail('시각표의 줄이나 값이 다릅니다')
    else:
        if lines('/root/minutes.txt') != [a['minutes']]: fail('걸린 분이 다릅니다')

# ---------- 2 울리지 않은 알림
EXPECT = {'CheckoutErrorRate': ('err', 0.05, 'job:http_errors:ratio5m', '{job="checkout-api"}'),
          'ApiLatencyHigh': ('lat', 0.5, 'job:http_request_duration_seconds:p99_5m', '{job="api"}'),
          'OrderQueueStuck': ('q', 600.0, 'queue_oldest_message_age_seconds', '{queue="orders"}')}
def rules_ok():
    try: rs = read_rules('/srv/prom/rules.yml')
    except Exception as e: fail('규칙 파일: ' + str(e))
    names = sorted(r['alert'] for r in rs)
    if names != sorted(EXPECT): fail('알림 규칙은 이름 그대로 세 개여야 합니다 (지금: %s)' % ', '.join(names))
    for r in rs:
        k, th, metric, _ = EXPECT[r['alert']]
        if r['name'] != metric: fail(r['alert'] + ' 이 보는 메트릭이 바뀌었습니다')
        if r['op'] not in ('>', '>=') or abs(r['th'] - th) > 1e-9: fail(r['alert'] + ' 의 문턱이 원래 뜻과 다릅니다 (단위를 맞춰 같은 값을 쓰세요)')
        if str((r['labels'] or {}).get('severity')) != 'page': fail(r['alert'] + ' 의 labels 가 바뀌었습니다')
    return rs
def judge(rs, rows, starts, tag):
    for r in rs:
        k, th, metric, want = EXPECT[r['alert']]
        n, ev = replay(r, rows)
        fired = [(m, s) for m, st, s in ev if st == 'firing']
        if k not in starts:
            if fired: fail('%s: 평소 시계열(%s)에서 %02d:%02d 에 %s 가 울렸습니다' % (tag, r['alert'], fired[0][0] // 60, fired[0][0] % 60, fired[0][1])); continue
            continue
        s0 = starts[k]
        if not fired: fail('%s: 사고가 %02d:%02d 에 시작됐는데 %s 가 울리지 않았습니다' % (tag, s0 // 60, s0 % 60, r['alert']))
        bad = [x for x in fired if x[1] != want]
        if bad: fail('%s: %s 가 사고가 아닌 시계열 %s 에서도 울렸습니다' % (tag, r['alert'], bad[0][1]))
        if fired[0][0] < s0: fail('%s: %s 가 사고 전(%02d:%02d)에 울렸습니다' % (tag, r['alert'], fired[0][0] // 60, fired[0][0] % 60))
        if fired[0][0] > s0 + 15: fail('%s: %s 가 사고 시작 %d분 뒤에야 울렸습니다' % (tag, r['alert'], fired[0][0] - s0))
def t_rules(mode):
    rs = rules_ok()
    if mode == 'night':
        judge(rs, read_data('/srv/prom/replay/last-night.txt'), ans()['starts'], '어젯밤 기록'); return
    rnd = random.Random()
    for i, inc in enumerate([True, False, True, False]):
        rows, starts = gen_data(rnd, inc)
        open('/tmp/.lab_hidden.txt', 'w').write('\n'.join(rows) + '\n')
        judge(rs, read_data('/tmp/.lab_hidden.txt'), starts, '처음 보는 %s 시계열 %d' % ('사고' if inc else '평소', i + 1))
    os.remove('/tmp/.lab_hidden.txt')

# ---------- 3 스레드 덤프
def t_dump(mode):
    a = ans()
    if mode == 'dump':
        t = open('/var/log/orders/stack.log', errors='replace').read() if os.path.exists('/var/log/orders/stack.log') else ''
        if 'most recent call first' not in t: fail('stack.log 에 스레드 스택이 없습니다')
        if ('in %s\n' % a['blocked']) not in t or ('in %s\n' % a['holder']) not in t:
            fail('stack.log 에 멈춘 프로세스의 스택이 없습니다 (멈춘 채로 덤프를 남기기 전에 다시 띄웠나요?)')
        return
    if mode == 'culprit':
        if lines('/root/culprit.txt') != [a['holder']]: fail('잠금을 쥐고 멈춘 함수가 아닙니다')
        return
    old = a['pid']; new = pidof('/run/orders.pid')
    if alive(old): fail('멈춘 프로세스가 아직 떠 있습니다')
    if not new or new == old or not alive(new): fail('/srv/lab/start-orders.sh 로 띄운 새 프로세스가 없습니다')
    st, b = http('http://127.0.0.1:8601/order', 3)
    if st != 200: fail('주문이 3초 안에 처리되지 않습니다 (%s)' % st)

# ---------- 4 Watchdog
def am_matchers(r):
    out = []
    for s in r.get('matchers') or []:
        m = re.fullmatch(r'\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*(=~|!~|!=|=)\s*(.*?)\s*', str(s))
        if not m: fail('matchers 를 읽지 못했습니다: ' + str(s))
        v = m.group(3)
        if len(v) >= 2 and v[0] == '"' and v[-1] == '"': v = v[1:-1].replace('\\"', '"')
        out.append((m.group(1), m.group(2), v))
    for k, v in (r.get('match') or {}).items(): out.append((str(k), '=', str(v)))
    for k, v in (r.get('match_re') or {}).items(): out.append((str(k), '=~', str(v)))
    return out
def am_route(r, labels, inh, root=False):
    if not root and not sel_match(am_matchers(r), labels): return []
    cur = dict(inh)
    for k in ('receiver', 'group_wait', 'group_interval', 'repeat_interval'):
        if r.get(k) is not None: cur[k] = r[k]
    out = []
    for ch in r.get('routes') or []:
        if not isinstance(ch, dict): fail('routes 의 항목을 읽지 못했습니다')
        got = am_route(ch, labels, cur)
        out += got
        if got and not ch.get('continue'): break
    return out or [cur]
def t_watch(mode):
    if mode == 'rule':
        try: doc = load(open('/srv/prom/rules.yml').read())
        except Exception as e: fail('rules.yml 을 읽지 못했습니다: ' + str(e))
        rs = [r for g in (doc or {}).get('groups') or [] for r in (g or {}).get('rules') or [] if isinstance(r, dict)]
        w = [r for r in rs if r.get('alert') == 'Watchdog']
        if len(w) != 1: fail('Watchdog 알림 규칙이 하나 있어야 합니다')
        if re.sub(r'\s', '', str(w[0].get('expr'))) != 'vector(1)': fail('Watchdog 의 식이 늘 참인 시계열 하나가 아닙니다')
        try:
            if dur(w[0].get('for', '0s')) != 0: fail('Watchdog 에 for 가 있으면 시작 직후 한동안 핑이 없습니다')
        except ValueError as e: fail(str(e))
        if str((w[0].get('labels') or {}).get('severity')) != 'none': fail('Watchdog 의 severity 레이블이 none 이 아닙니다')
        if sorted(r.get('alert') for r in rs if r.get('alert') != 'Watchdog') != ['DiskWillFill', 'InstanceDown']: fail('기존 알림 규칙이 바뀌었습니다')
        return
    if mode == 'route':
        try: c = load(open('/srv/am/alertmanager.yml').read())
        except Exception as e: fail('alertmanager.yml 을 읽지 못했습니다: ' + str(e))
        recv = {str(x.get('name')): x for x in c.get('receivers') or [] if isinstance(x, dict)}
        if [w.get('url') for w in (recv.get('deadman') or {}).get('webhook_configs') or []] != ['http://127.0.0.1:9095/ping']: fail('deadman 수신자의 주소가 바뀌었습니다')
        root = c.get('route') or {}
        base = {'group_wait': '30s', 'group_interval': '5m', 'repeat_interval': '4h'}
        got = am_route(root, {'alertname': 'Watchdog', 'severity': 'none'}, base, True)
        if [g.get('receiver') for g in got] != ['deadman']: fail('Watchdog 이 가는 수신자: %s (deadman 하나여야 합니다)' % ', '.join(str(g.get('receiver')) for g in got))
        try: gi, ri = dur(got[0]['group_interval']), dur(got[0]['repeat_interval'])
        except ValueError as e: fail(str(e))
        # Alertmanager: group_interval 마다 묶음을 다시 따지고, 마지막 전송 기록이 (지금 - repeat_interval) 보다 이전일 때만 다시 보낸다.
        # 기록은 전송 뒤에 남아 지금보다 조금 늦으므로 repeat_interval 이 group_interval 의 배수면 한 주기를 더 기다린다.
        every = gi * (ri // gi + 1) if gi else ri
        if not gi or not ri or every > 60: fail('Watchdog 이 다시 나가는 간격이 %d초입니다 (1분마다 나가야 합니다)' % every)
        for lb, want in (({'alertname': 'DiskWillFill', 'severity': 'page'}, ['pager']), ({'alertname': 'CertExpiry', 'severity': 'ticket'}, ['ticket'])):
            r = [g.get('receiver') for g in am_route(root, lb, base, True)]
            if r != want: fail('%s 알림이 %s 로 가야 하는데 %s 로 갑니다' % (lb['alertname'], want[0], ', '.join(map(str, r))))
        return
    f = '/var/lib/deadman/last_ping'
    if not os.path.exists('/root/deadman.sh'): fail('/root/deadman.sh 가 없습니다')
    def run():
        try: return subprocess.run(['/root/deadman.sh'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5).returncode
        except subprocess.TimeoutExpired: fail('deadman.sh 가 5초 안에 끝나지 않습니다')
        except OSError as e: fail('deadman.sh 를 실행하지 못했습니다: ' + str(e))
    try: os.remove(f)
    except FileNotFoundError: pass
    if run() == 0: fail('핑을 한 번도 받지 못했는데 정상(0)으로 끝납니다')
    req = urllib.request.Request('http://127.0.0.1:9095/ping', data=b'{"status":"firing","alerts":[{"labels":{"alertname":"Watchdog"}}]}', headers={'Content-Type': 'application/json'})
    try: urllib.request.urlopen(req, timeout=3).read()
    except Exception as e: fail('deadman 수신기에 핑을 보내지 못했습니다: ' + str(e))
    if run() != 0: fail('방금 핑을 받았는데 정상(0)으로 끝나지 않습니다')
    for age, ok in ((40, True), (250, True), (330, False), (7200, False), (120, True)):
        then = int(time.time()) - age
        open(f, 'w').write('%d\n' % then); os.utime(f, (then, then))
        rc = run()
        if ok and rc != 0: fail('마지막 핑이 %d초 전인데 정상(0)으로 끝나지 않습니다' % age)
        if not ok and rc == 0: fail('마지막 핑이 %d초 전인데 정상(0)으로 끝납니다' % age)

# ---------- 5 파이프에 막힌 API
def t_pipe(mode):
    a = ans()
    if not alive(a['api']) or not alive(a['ship']): fail('처음 띄운 API 와 로그 배송기가 그대로 살아 있어야 합니다 (다시 띄우면 쌓인 로그를 잃습니다)')
    if not alive(a['traffic']): fail('손님 주문 흐름(/srv/lab/traffic.py)은 그대로 둬야 합니다')
    if mode == 'pid': return
    if mode == 'burst':
        t0 = time.time(); ids = []
        for i in range(150):
            rid = 'chk%d-%03d' % (os.getpid(), i); ids.append(rid)
            st, b = http('http://127.0.0.1:8711/order?id=' + rid, 2)
            if st != 200: fail('주문 %d번째가 2초 안에 처리되지 않습니다' % (i + 1))
            if time.time() - t0 > 7: fail('주문 150건이 7초 안에 끝나지 않습니다')
        json.dump(ids, open('/var/tmp/.lab_burst.json', 'w')); return
    try: ids = a['ids'] + json.load(open('/var/tmp/.lab_burst.json'))
    except Exception: fail('먼저 주문 처리부터 확인해야 합니다')
    for i in range(50):
        t = open('/var/log/shipped.log', errors='replace').read() if os.path.exists('/var/log/shipped.log') else ''
        miss = [x for x in ids if ('"rid": "%s"' % x) not in t]
        if not miss: return
        time.sleep(0.1)
    fail('보낸 로그에 없는 주문이 %d건 있습니다 (로그를 잃었거나 아직 배송기 안에 있습니다)' % len(miss))

if __name__ == '__main__':
    t = sys.argv[1]; m = sys.argv[2] if len(sys.argv) > 2 else ''
    {'tl': t_timeline, 'rules': t_rules, 'dump': t_dump, 'watch': t_watch, 'pipe': t_pipe}[t](m)
'''

PREP = ("cd /; pkill -f '^python3 /srv/lab/' 2>/dev/null; sleep 0.3; rm -rf /srv/lab /srv/prom /srv/am /srv/incident /var/log/orders /var/lib/orders /var/lib/deadman /var/log/shipped.log "
        "/etc/shipper.ini /usr/local/bin/alert-replay /root/timeline.txt /root/minutes.txt /root/culprit.txt /root/deadman.sh /tmp/*.txt /var/tmp/.lab_*; mkdir -p /srv/lab /srv/prom; "
        + put('/var/tmp/.lab_chk.py', CHK))

PY = r'''import base64, importlib.machinery, json, os, random, socket, subprocess, sys, threading, time, urllib.request, urllib.error
C = importlib.machinery.SourceFileLoader('chk', '/var/tmp/.lab_chk.py').load_module()
def W(p, b, mode=0o644):
    os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'w').write(base64.b64decode(b).decode()); os.chmod(p, mode)
def wait_port(port):
    for i in range(60):
        try: socket.create_connection(('127.0.0.1', port), 1).close(); return
        except OSError: time.sleep(0.1)
    raise SystemExit('port %d did not open' % port)
def start(args, port=None, pidfile=None, out='/dev/null', env=None):
    p = subprocess.Popen(args, stdin=subprocess.DEVNULL, stdout=open(out, 'a'), stderr=subprocess.STDOUT, start_new_session=True, env=env)
    if pidfile: open(pidfile, 'w').write('%d\n' % p.pid)
    if port: wait_port(port)
    return p.pid
def fire(url, t):
    try: urllib.request.urlopen(url, timeout=t).read()
    except Exception: pass
'''


def setup(py, files=()):
    body = PY + ''.join(f"W({p!r}, {b64(t)!r}, {m})\n" for p, t, m in files) + py
    return PREP + ' && ' + put('/var/tmp/.s.py', body) + ' && python3 /var/tmp/.s.py; rc=$?; rm -f /var/tmp/.s.py; exit $rc'


def run(task, arg=''):
    return f'python3 /var/tmp/.lab_chk.py {task} {arg}'.strip()


# ---------- 1 사고 시각표
S1 = setup(r'''
rnd = random.Random()
def hm(m): return '%02d:%02d' % (m // 60, m % 60)
def hms(s): return '%02d:%02d:%02d' % (s // 3600, s // 60 % 60, s % 60)
def iso(s): return '2026-12-21T' + hms(s) + 'Z'
canary = rnd.randint(118, 128); canary_s = canary * 60 + rnd.randint(5, 50); impact = canary + 1
full = canary + rnd.randint(6, 9); full_s = full * 60 + rnd.randint(5, 50)
detect_s = (full + rnd.randint(5, 7)) * 60 + rnd.randint(1, 58)
mit_s = detect_s + rnd.randint(7, 14) * 60 + rnd.randint(0, 59); mit = mit_s // 60
recover = mit + rnd.randint(2, 4)
b1 = rnd.randint(98, 104); b2 = rnd.randint(108, 112)
ratio = []
for m in range(90, 211):
    if m < impact: v = rnd.uniform(0.021, 0.03) if m in (b1, b2, b2 + 1) else rnd.uniform(0.002, 0.009)
    elif m <= full: v = rnd.uniform(0.026, 0.045)
    elif m <= mit: v = rnd.uniform(0.18, 0.32)
    elif m < recover: v = rnd.uniform(0.025, 0.09)
    else: v = rnd.uniform(0.002, 0.012) if rnd.random() > 0.15 else rnd.uniform(0.012, 0.019)
    ratio.append('%s %.4f' % (hm(m), v))
dep = [(canary_s - rnd.randint(38, 50) * 60, 'env=staging service=checkout action=deploy version=v42 weight=100'),
       (canary_s - rnd.randint(8, 15) * 60, 'env=prod service=search action=deploy version=v18 weight=100'),
       (canary_s - rnd.randint(25, 32) * 60, 'env=staging service=checkout action=rollback version=v41 weight=100'),
       (canary_s, 'env=prod service=checkout action=canary version=v42 weight=10'),
       (full_s, 'env=prod service=checkout action=deploy version=v42 weight=100'),
       (detect_s + rnd.randint(100, 200), 'env=prod service=payments action=config-reload version=v77 weight=100'),
       (mit_s, 'env=prod service=checkout action=rollback version=v41 weight=100'),
       (mit_s + rnd.randint(1500, 2400), 'env=staging service=checkout action=deploy version=v43 weight=100')]
al = [(canary_s - rnd.randint(33, 37) * 60, 'status=firing alertname=CheckoutErrorRate env=staging severity=ticket'),
      (canary_s - rnd.randint(18, 22) * 60, 'status=resolved alertname=CheckoutErrorRate env=staging severity=ticket'),
      (canary_s - rnd.randint(50, 70) * 60, 'status=firing alertname=DiskWillFill env=prod severity=ticket instance=log-02'),
      (detect_s, 'status=firing alertname=CheckoutErrorRate env=prod severity=page'),
      (detect_s + 240, 'status=firing alertname=CheckoutErrorRate env=prod severity=page'),
      (detect_s + rnd.randint(60, 170), 'status=firing alertname=CheckoutLatencyHigh env=prod severity=page'),
      (recover * 60 + rnd.randint(70, 200), 'status=resolved alertname=CheckoutErrorRate env=prod severity=page'),
      (recover * 60 + rnd.randint(30, 60), 'status=resolved alertname=CheckoutLatencyHigh env=prod severity=page')]
os.makedirs('/srv/incident', exist_ok=True)
open('/srv/incident/deploy.log', 'w').write(''.join('%s %s\n' % (iso(s), t) for s, t in sorted(dep)))
open('/srv/incident/alerts.log', 'w').write(''.join('%s %s\n' % (iso(s), t) for s, t in sorted(al)))
open('/srv/incident/checkout_error_ratio.txt', 'w').write('# 2026-12-21 (UTC) 운영 checkout 의 분당 5xx 비율\n' + '\n'.join(ratio) + '\n')
ttd = (detect_s - impact * 60) // 60; ttr = recover - impact
json.dump({'timeline': ['impact ' + hm(impact), 'detect ' + hms(detect_s), 'mitigate ' + hms(mit_s), 'recover ' + hm(recover)], 'minutes': '%d %d' % (ttd, ttr)},
          open('/var/tmp/.lab_answer.json', 'w'))
''')

# ---------- 2 울리지 않은 알림 규칙
RULES2 = '''groups:
  - name: page
    rules:
      - alert: CheckoutErrorRate
        expr: job:http_errors:ratio5m{job="checkout"} > 0.05
        for: 5m
        labels:
          severity: page
        annotations:
          summary: 운영 checkout 의 5xx 비율이 5% 를 넘었습니다

      - alert: ApiLatencyHigh
        expr: job:http_request_duration_seconds:p99_5m{job="api"} > 500
        for: 5m
        labels:
          severity: page
        annotations:
          summary: api 의 p99 지연이 500ms 를 넘었습니다

      - alert: OrderQueueStuck
        expr: queue_oldest_message_age_seconds{queue="orders"} > 600
        for: 30m
        labels:
          severity: page
        annotations:
          summary: orders 큐에서 가장 오래 기다린 메시지가 10분을 넘었습니다
'''
REPLAY = '#!/usr/bin/env python3\n' + YAML_PY + EXPR_PY + SIM + r'''
import sys
# Prometheus 규칙 평가 흉내: 1분마다 평가한다고 보고, 기록된 시계열 값으로 알림마다 상태가 바뀌는 때를 찍는다
rules = sys.argv[1] if len(sys.argv) > 1 else '/srv/prom/rules.yml'
data = sys.argv[2] if len(sys.argv) > 2 else '/srv/prom/replay/last-night.txt'
try: rs = read_rules(rules); rows = read_data(data)
except Exception as e: print('오류:', e); sys.exit(1)
for r in rs:
    n, ev = replay(r, rows)
    print('== %s  (expr: %s | for: %ds)  맞은 시계열 %d개' % (r['alert'], r['expr'], r['hold'], n))
    for m, st, k in ev: print('  %02d:%02d %-8s %s' % (m // 60, m % 60, st, k))
    if not ev: print('  (상태 변화 없음)')
'''
S2 = setup(r'''
rows, starts = C.gen_data(random.Random(), True)
os.makedirs('/srv/prom/replay', exist_ok=True)
open('/srv/prom/replay/last-night.txt', 'w').write('# 2026-12-20 밤 00:00~02:59 (UTC), 1분마다 평가한 값. 시각 시계열 값\n' + '\n'.join(rows) + '\n')
json.dump({'starts': starts}, open('/var/tmp/.lab_answer.json', 'w'))
''', [('/srv/prom/rules.yml', RULES2, '0o644'), ('/usr/local/bin/alert-replay', REPLAY, '0o755')])

# ---------- 3 재시작 전에 스레드 덤프
ORDERS = r'''import faulthandler, os, signal, threading, time, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
# 주문 서비스(8601). 주문 하나를 가격 → 재고 → 감사 기록 순서로 처리한다. /health 는 프로세스가 떠 있는지만 본다
# 운영 규칙: SIGUSR1 을 받으면 모든 스레드의 스택을 /var/log/orders/stack.log 에 덧붙인다 (프로세스는 계속 돈다)
STACK = open('/var/log/orders/stack.log', 'a')
faulthandler.register(signal.SIGUSR1, file=STACK, all_threads=True)
PRICE_LOCK = threading.Lock(); STOCK_LOCK = threading.Lock(); AUDIT_LOCK = threading.Lock()
FLAG = '/var/lib/orders/nightly.flag'

def call(port, path):
    # 내부 서비스 호출 (제한 시간을 두지 않았다)
    return urllib.request.urlopen('http://127.0.0.1:%d%s' % (port, path)).read()

def load_price():
    with PRICE_LOCK:
        return 1200

def reserve_stock():
    with STOCK_LOCK:
        return True

def write_audit():
    with AUDIT_LOCK:
        return True

# 야간 정리: cron 이 nightly.flag 를 만들면 지우고 세 가지를 차례로 한다. 저마다 자기 잠금을 쥔 채 내부 서비스를 부른다
def rebuild_price_cache():
    with PRICE_LOCK:
        call(8611, '/prices')

def compact_stock():
    with STOCK_LOCK:
        call(8612, '/compact')

def rotate_audit():
    with AUDIT_LOCK:
        call(8613, '/rotate')

def nightly_job():
    for job in (rebuild_price_cache, compact_stock, rotate_audit):
        job()

def watch_flag():
    while True:
        if os.path.exists(FLAG):
            os.remove(FLAG)
            nightly_job()
        time.sleep(0.2)

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path == '/health': b = b'ok\n'
        elif self.path.startswith('/order'):
            load_price(); reserve_stock(); write_audit(); b = b'ordered\n'
        else:
            self.send_response(404); self.end_headers(); return
        self.send_response(200); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)

threading.Thread(target=watch_flag, daemon=True).start()
ThreadingHTTPServer(('127.0.0.1', 8601), H).serve_forever()
'''
DEPS = r'''import json, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
# 내부 서비스 흉내: 가격(8611)·재고(8612)·감사 저장소(8613)
HUNG = json.load(open('/var/tmp/.lab_answer.json'))['port']
def serve(port):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            if port == HUNG: time.sleep(86400)
            self.send_response(200); self.send_header('Content-Length', '3'); self.end_headers(); self.wfile.write(b'ok\n')
    ThreadingHTTPServer(('127.0.0.1', port), H).serve_forever()
for p in (8611, 8612, 8613): threading.Thread(target=serve, args=(p,), daemon=True).start()
while True: time.sleep(3600)
'''
START_ORDERS = '''#!/bin/sh
# 주문 서비스를 다시 띄운다 (떠 있으면 먼저 끈다)
[ -f /run/orders.pid ] && kill "$(cat /run/orders.pid)" 2>/dev/null; sleep 0.5
setsid python3 /srv/lab/orders.py </dev/null >>/var/log/orders/orders.err 2>&1 &
echo $! > /run/orders.pid
sleep 0.7
'''
S3 = setup(r'''
os.makedirs('/var/log/orders', exist_ok=True); os.makedirs('/var/lib/orders', exist_ok=True)
port, holder, blocked = random.choice([(8611, 'rebuild_price_cache', 'load_price'), (8612, 'compact_stock', 'reserve_stock'), (8613, 'rotate_audit', 'write_audit')])
json.dump({'port': port, 'holder': holder, 'blocked': blocked}, open('/var/tmp/.lab_answer.json', 'w'))
start(['python3', '/srv/lab/deps.py'])
for p in (8611, 8612, 8613): wait_port(p)
open('/var/lib/orders/nightly.flag', 'w').write('2026-12-22T03:00:00Z\n')
pid = start(['python3', '/srv/lab/orders.py'], 8601, '/run/orders.pid', '/var/log/orders/orders.err')
for i in range(40):
    if not os.path.exists('/var/lib/orders/nightly.flag'): break
    time.sleep(0.1)
time.sleep(0.5)
ts = [threading.Thread(target=fire, args=('http://127.0.0.1:8601/order?n=%d' % i, 0.5)) for i in range(3)]
for t in ts: t.start()
for t in ts: t.join()
a = json.load(open('/var/tmp/.lab_answer.json')); a['pid'] = pid; json.dump(a, open('/var/tmp/.lab_answer.json', 'w'))
''', [('/srv/lab/orders.py', ORDERS, '0o644'), ('/srv/lab/deps.py', DEPS, '0o644'), ('/srv/lab/start-orders.sh', START_ORDERS, '0o755')])

# ---------- 4 Watchdog 과 dead man's switch
RULES4 = '''groups:
  - name: node
    rules:
      - alert: InstanceDown
        expr: up == 0
        for: 2m
        labels:
          severity: page
        annotations:
          summary: '{{ $labels.instance }} 를 긁지 못합니다'

      - alert: DiskWillFill
        expr: predict_linear(node_filesystem_avail_bytes[6h], 24 * 3600) < 0
        for: 30m
        labels:
          severity: ticket
        annotations:
          summary: '{{ $labels.instance }} 디스크가 하루 안에 찹니다'
'''
AM4 = '''route:
  receiver: pager
  group_by: ['alertname']
  group_wait: 30s
  group_interval: 5m
  repeat_interval: 4h
  routes:
    - matchers: ['severity="ticket"']
      receiver: ticket

receivers:
  - name: pager
    webhook_configs:
      - url: http://127.0.0.1:9094/page
  - name: ticket
    webhook_configs:
      - url: http://127.0.0.1:9094/ticket
  - name: deadman
    webhook_configs:
      - url: http://127.0.0.1:9095/ping
'''
DEADMAN = r'''import json, os, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
# dead man's switch 수신기(9095). 감시 묶음 바깥(다른 서버)에서 돈다고 생각하자
# POST /ping  : Alertmanager 의 webhook 을 받으면 받은 시각(유닉스 초)을 /var/lib/deadman/last_ping 에 쓴다
# GET /status : {"last_ping": 유닉스 초 또는 null}
F = '/var/lib/deadman/last_ping'
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def reply(self, code, b):
        self.send_response(code); self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        n = int(self.headers.get('Content-Length') or 0); self.rfile.read(n)
        if self.path != '/ping': return self.reply(404, b'{}')
        os.makedirs(os.path.dirname(F), exist_ok=True); open(F, 'w').write('%d\n' % time.time())
        self.reply(200, b'{"ok":true}')
    def do_GET(self):
        if self.path != '/status': return self.reply(404, b'{}')
        try: v = int(open(F).read().strip())
        except Exception: v = None
        self.reply(200, json.dumps({'last_ping': v}).encode())
ThreadingHTTPServer(('127.0.0.1', 9095), H).serve_forever()
'''
S4 = setup(r'''
os.makedirs('/var/lib/deadman', exist_ok=True)
start(['python3', '/srv/lab/deadman.py'], 9095, '/run/deadman.pid')
''', [('/srv/prom/rules.yml', RULES4, '0o644'), ('/srv/am/alertmanager.yml', AM4, '0o644'), ('/srv/lab/deadman.py', DEADMAN, '0o644')])

# ---------- 5 느린 로그 배송기에 막힌 API
API5 = r'''import datetime, json, sys, threading, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
# 주문 API(8711). 요청마다 표준 출력에 JSON 로그 한 줄(요청 내용 포함)을 찍는다. 표준 출력은 로그 배송기로 이어져 있다
LK = threading.Lock()
def log(rec):
    line = json.dumps(rec) + '\n'
    with LK:
        sys.stdout.write(line); sys.stdout.flush()
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        u = urllib.parse.urlparse(self.path); q = dict(urllib.parse.parse_qsl(u.query))
        log({'ts': datetime.datetime.utcnow().isoformat() + 'Z', 'rid': q.get('id', '-'), 'path': u.path, 'headers': dict(self.headers), 'cart': 'sku-0001x2;' * 80})
        b = b'ok\n'
        self.send_response(200); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
ThreadingHTTPServer(('127.0.0.1', 8711), H).serve_forever()
'''
SHIP5 = r'''import configparser, os, select, signal, sys, time
# 로그 배송기: 표준 입력으로 받은 줄을 모아 중앙 로그 저장소로 보낸다 (여기서는 /var/log/shipped.log 에 덧붙이는 것으로 흉내)
# 저장소까지 한 번 보낼 때마다 왕복 0.2초가 걸린다. 설정: /etc/shipper.ini, SIGHUP 을 받으면 설정을 다시 읽는다
CONF = '/etc/shipper.ini'
def load():
    c = configparser.ConfigParser(); c.read(CONF)
    return max(1, c.getint('send', 'batch_lines')), max(0.05, c.getfloat('send', 'flush_seconds'))
BATCH, FLUSH = load()
again = False
def hup(*a):
    global again
    again = True
signal.signal(signal.SIGHUP, hup)
def send(lines):
    time.sleep(0.2)
    with open('/var/log/shipped.log', 'ab') as f: f.write(b''.join(lines))
fd = sys.stdin.fileno(); pend = b''; buf = []; last = time.time(); eof = False
while not eof or buf:
    wait = None if not buf else max(0.0, FLUSH - (time.time() - last))
    r = select.select([fd], [], [], wait)[0] if not eof else []
    if r:
        chunk = os.read(fd, 65536)
        if not chunk: eof = True
        pend += chunk
        *done, pend = pend.split(b'\n')
        buf.extend(x + b'\n' for x in done)
    if again:
        again = False; BATCH, FLUSH = load()
        sys.stderr.write('설정을 다시 읽었습니다: batch_lines=%d flush_seconds=%s\n' % (BATCH, FLUSH)); sys.stderr.flush()
    while len(buf) >= BATCH and not again:
        send(buf[:BATCH]); del buf[:BATCH]; last = time.time()
    if buf and (eof or time.time() - last >= FLUSH):
        send(buf); buf = []; last = time.time()
'''
SHIPINI = '''[send]
# 한 번에 보내는 줄 수. 이만큼 모이거나 flush_seconds 가 지나면 보낸다
batch_lines = 1
flush_seconds = 1.0
'''
TRAFFIC5 = r'''import threading, time, urllib.request
# 손님 주문 흐름 흉내: 손님 100명이 저마다 주문을 보내고 응답을 받으면 5초 쉬었다 다시 보낸다 (평소 초당 20건 남짓)
def guest(n):
    i = 0
    while True:
        i += 1
        try: urllib.request.urlopen('http://127.0.0.1:8711/order?id=g%02d-%d' % (n, i), timeout=120).read()
        except Exception: time.sleep(1)
        time.sleep(5)
for n in range(100): threading.Thread(target=guest, args=(n,), daemon=True).start(); time.sleep(0.05)
while True: time.sleep(3600)
'''
START5 = '''#!/bin/sh
# 주문 API 와 로그 배송기를 파이프로 이어 띄운다 (둘 다 떠 있지 않을 때만 쓴다)
cd /srv/lab
setsid sh -c 'python3 /srv/lab/api.py | python3 /srv/lab/shipper.py 2>>/var/log/shipper.err' </dev/null >/dev/null 2>&1 &
'''
S5 = setup(r'''
api = subprocess.Popen(['python3', '/srv/lab/api.py'], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=open('/var/log/api.err', 'a'), start_new_session=True)
ship = subprocess.Popen(['python3', '/srv/lab/shipper.py'], stdin=api.stdout, stdout=subprocess.DEVNULL, stderr=open('/var/log/shipper.err', 'a'), start_new_session=True)
api.stdout.close()
open('/run/api.pid', 'w').write('%d\n' % api.pid); open('/run/shipper.pid', 'w').write('%d\n' % ship.pid)
wait_port(8711)
traffic = start(['python3', '/srv/lab/traffic.py'])
ids = ['ord-%06d' % x for x in random.sample(range(100000, 999999), 140)]
ts = [threading.Thread(target=fire, args=('http://127.0.0.1:8711/order?id=' + i, 0.7)) for i in ids]
for t in ts: t.start(); time.sleep(0.005)
for t in ts: t.join()
json.dump({'api': api.pid, 'ship': ship.pid, 'traffic': traffic, 'ids': ids}, open('/var/tmp/.lab_answer.json', 'w'))
''', [('/srv/lab/api.py', API5, '0o644'), ('/srv/lab/shipper.py', SHIP5, '0o644'), ('/etc/shipper.ini', SHIPINI, '0o644'), ('/srv/lab/start-api.sh', START5, '0o755'), ('/srv/lab/traffic.py', TRAFFIC5, '0o644')])


b = SetBuilder(1508, '관측 장애 손연습 4: 사고 시각표와 TTD·TTR, 울리지 않은 알림 규칙, 재시작 전 스레드 덤프, Watchdog 과 dead man\'s switch, 로그 배송기에 막힌 API',
               '장애를 맞은 당직자의 손으로 풀어 봅니다. 배포·알림·오류율 기록으로 사고 시각표를 세워 탐지와 복구에 걸린 분을 재고, 어젯밤 울리지 않은 알림 규칙 세 개의 서로 다른 원인을 replay 로 찾아 고치고, '
               '멈춘 서비스를 다시 띄우기 전에 스레드 덤프를 남겨 잠금을 쥔 곳을 읽고, 감시 묶음 자체가 죽은 것을 밖에서 알아채는 Watchdog 경로를 만들고, 느린 로그 배송기 때문에 쓰기에서 멈춘 API 를 로그 한 줄 잃지 않고 살립니다.',
               'linux', '관측', 146, 1508, '🚒',
               [{"title": "Google SRE 책: Managing Incidents", "url": "https://sre.google/sre-book/managing-incidents/"},
                {"title": "Prometheus 알림 규칙 (for)", "url": "https://prometheus.io/docs/prometheus/latest/configuration/alerting_rules/"},
                {"title": "Alertmanager 설정 (route, group_interval, repeat_interval)", "url": "https://prometheus.io/docs/alerting/latest/configuration/"},
                {"title": "Python faulthandler", "url": "https://docs.python.org/3/library/faulthandler.html"},
                {"title": "pipe(7) — 파이프 용량과 막힘", "url": "https://man7.org/linux/man-pages/man7/pipe.7.html"}], 1508)
b.use_case = '사고가 났을 때 시각표를 세우고, 침묵한 알림·멈춘 프로세스·죽은 감시·막힌 로그 경로를 증거를 남기며 직접 짚고 살릴 수 있어요.'

# 1
b.nt('배포·알림·오류율 기록으로 사고 시각표 세우기',
     '어젯밤(2026-12-21, UTC) 운영 checkout 에 사고가 있었고 사후 검토에 쓸 시각표를 만들어야 합니다. 기록은 `/srv/incident/` 에 있습니다.\n\n'
     '- `deploy.log` : 배포 기록 (`시각 env= service= action= version= weight=`)\n'
     '- `alerts.log` : Alertmanager 가 보낸 알림 기록 (`시각 status= alertname= env= ...`)\n'
     '- `checkout_error_ratio.txt` : 운영 checkout 의 분당 5xx 비율\n\n'
     '`/root/timeline.txt` 에 아래 네 줄을 이 순서로 쓰세요.\n\n'
     '```\nimpact HH:MM       # 사고 시작: 5xx 비율이 2% 를 넘는 분이 3분 이상 이어진 첫 구간의 첫 분\n'
     'detect HH:MM:SS    # 탐지: 운영(env=prod) CheckoutErrorRate 알림이 처음 firing 으로 나간 시각\n'
     'mitigate HH:MM:SS  # 완화: 이 사고를 부른 배포를 되돌린 시각\n'
     'recover HH:MM      # 회복: 되돌린 뒤 5xx 비율이 2% 이하로 내려와 그 뒤로 다시 넘지 않은 첫 분\n```\n\n'
     '그리고 `/root/minutes.txt` 에 `탐지까지분 회복까지분` 을 한 줄로 쓰세요. 둘 다 impact 분의 0초부터 센 경과 시간을 분 단위로 버림한 값입니다(예: 12분 40초 → 12).',
     '기록마다 사고와 상관없는 줄(스테이징, 다른 서비스, 같은 알림의 반복 발송, 1~2분짜리 튐)이 섞여 있습니다. 시각이 `2026-12-21T02:13:07Z` 꼴이면 `cut -c12-19` 로 시:분:초만 잘라 낼 수 있습니다.',
     "sort /srv/incident/deploy.log /srv/incident/alerts.log | grep -v 'env=staging'\n"
     "R=/srv/incident/checkout_error_ratio.txt\n"
     "impact=$(awk '!/^#/ { if ($2 > 0.02) { if (run == 0) s = $1; run++; if (run == 3) { print s; exit } } else run = 0 }' $R)\n"
     "detect=$(grep 'status=firing alertname=CheckoutErrorRate env=prod' /srv/incident/alerts.log | head -n 1 | cut -c12-19)\n"
     "mitigate=$(grep 'env=prod service=checkout action=rollback' /srv/incident/deploy.log | head -n 1 | cut -c12-19)\n"
     "recover=$(awk -v m=\"$(echo $mitigate | cut -c1-5)\" '!/^#/ && $1 > m { if ($2 <= 0.02) { if (r == \"\") r = $1 } else r = \"\" } END { print r }' $R)\n"
     "printf 'impact %s\\ndetect %s\\nmitigate %s\\nrecover %s\\n' $impact $detect $mitigate $recover | tee /root/timeline.txt\n"
     "echo $impact $detect $recover | awk '{ split($1, a, \":\"); split($2, b, \":\"); split($3, c, \":\"); i = a[1] * 3600 + a[2] * 60\n"
     "  printf \"%d %d\\n\", int((b[1] * 3600 + b[2] * 60 + b[3] - i) / 60), int((c[1] * 3600 + c[2] * 60 - i) / 60) }' | tee /root/minutes.txt\n\n"
     "# 사고 시작은 전체 배포가 아니라 10% 카나리가 나간 직후다. 탐지는 같은 알림의 반복 발송·스테이징·다른 알림이 아니라 운영의 첫 firing, 완화는 다른 서비스의 배포가 아니라 원인 배포의 롤백이다.\n"
     "# TTD(탐지까지)·TTR(회복까지)을 사고마다 같은 정의로 재야 '알림 for 를 줄일까, 롤백을 자동화할까' 같은 개선을 숫자로 비교할 수 있다",
     S1,
     [chk('시각표 네 줄이 맞다', run('tl', 'tl')),
      chk('탐지까지·회복까지 걸린 분이 맞다', run('tl', 'min'))])

# 2
b.nt('어젯밤 울리지 않은 알림 규칙 세 개 고치기',
     '어젯밤 checkout 오류, api 지연, orders 큐 막힘이 있었는데 아무도 호출을 받지 못했습니다. 알림 규칙은 `/srv/prom/rules.yml`, 그 시간의 평가 값은 `/srv/prom/replay/last-night.txt`(1분마다, `시각 시계열 값`)에 있습니다. '
     '`alert-replay [규칙파일] [값파일]` 은 규칙을 그 값으로 Prometheus 처럼 평가해 알림마다 맞은 시계열 수와 상태 변화를 찍어 줍니다(인자를 빼면 위 두 파일).\n\n'
     '세 규칙이 침묵한 원인은 서로 다릅니다. 원인을 찾아 규칙을 고치세요.\n\n'
     '- 사고가 시작되고 **15분 안에** 울려야 하고, 사고가 아닌 시계열(스테이징, 다른 job·큐)이나 평소의 짧은 튐(1~4분)에는 울리면 안 됩니다.\n'
     '- 알림 이름·`labels`·보는 메트릭과 문턱의 **뜻**(5%, 500ms, 10분)은 그대로 둡니다. 식은 `메트릭{레이블 매처} > 숫자` 꼴을 지킵니다.\n\n'
     '채점은 어젯밤 기록과, 처음 보는 사고·평소 시계열 네 개로 다시 평가합니다.',
     '`alert-replay` 의 "맞은 시계열 0개" 는 식이 빈 결과라는 뜻입니다. 값 파일에서 그 메트릭의 실제 레이블과 값의 크기(단위)를 확인하고, 사고가 몇 분 이어졌는지 규칙이 firing 전에 기다리는 시간과 견주어 보세요.',
     "alert-replay | grep '=='\n"
     "grep -o 'job:http_errors:ratio5m{[^}]*}' /srv/prom/replay/last-night.txt | sort | uniq -c\n"
     "grep 'p99_5m{job=\"api\"}' /srv/prom/replay/last-night.txt | sort -k3 -n | tail -n 3\n"
     "grep 'queue=\"orders\"}' /srv/prom/replay/last-night.txt | awk '$3 > 600' | head -n 3\n"
     "sed -i -e 's/{job=\"checkout\"} > 0.05/{job=\"checkout-api\"} > 0.05/' -e 's/p99_5m{job=\"api\"} > 500$/p99_5m{job=\"api\"} > 0.5/' -e 's/^        for: 30m$/        for: 5m/' /srv/prom/rules.yml\n"
     "alert-replay | grep -E '==|firing'\n\n"
     "# 1) 레이블이 checkout-api 로 바뀌어 식이 빈 결과였다(빈 결과는 거짓이라 영원히 조용하다). =~\"checkout.*\" 처럼 넓히면 스테이징에도 울린다.\n"
     "# 2) 메트릭은 초 단위인데 500 과 비교했다(_seconds 는 0.5). 3) 사고가 20분 남짓인데 for 가 30m 라 pending 에서 끝났다. 짧은 튐(4분)은 걸러야 하니 for 는 5m 남짓이 맞다",
     S2,
     [chk('어젯밤 기록으로 평가하면 세 알림이 제때 울린다', run('rules', 'night')),
      chk('처음 보는 사고에는 제때 울리고 평소에는 울리지 않는다', run('rules', 'hidden'))])

# 3
b.nt('멈춘 주문 서비스를 다시 띄우기 전에 스레드 덤프 남기기',
     '주문 서비스(`127.0.0.1:8601`, `/srv/lab/orders.py`)에 들어온 주문이 응답 없이 쌓이고 있습니다. `/health` 는 200 이라 오케스트레이터는 멀쩡하다고 봅니다. '
     '다시 띄우면 일단 살아나겠지만, 원인을 모른 채 다시 띄우면 오늘 밤 또 멈춥니다. 이 팀의 규칙은 **멈춘 프로세스는 다시 띄우기 전에 스택을 남긴다** 입니다.\n\n'
     '1. 멈춘 프로세스의 모든 스레드 스택을 `/var/log/orders/stack.log` 에 남기세요(서비스 코드 맨 위의 주석을 보세요).\n'
     '2. 스택을 읽고, 주문 스레드들이 기다리는 **잠금을 쥔 채 멈춘 함수 이름**을 `/root/culprit.txt` 에 쓰세요.\n'
     '3. `/srv/lab/start-orders.sh` 로 다시 띄워 주문이 다시 처리되게 하세요.\n\n'
     '**먼저 다시 띄우면 멈춘 상태의 증거는 사라져 되돌릴 수 없습니다**(문제를 다시 시작해야 함).',
     '주문 스레드가 어느 `with ..._LOCK` 줄에서 서 있는지 보고, 같은 잠금을 쥔 다른 스레드가 무엇을 기다리는지 찾으세요. faulthandler 는 스레드마다 `Thread 0x...` 줄 아래에 가장 최근 호출부터 찍습니다.',
     "curl -s -m 2 127.0.0.1:8601/health; curl -s -m 2 127.0.0.1:8601/order || echo '주문이 2초 안에 안 끝남'\n"
     "head -n 6 /srv/lab/orders.py\n"
     "kill -USR1 $(cat /run/orders.pid); sleep 0.5\n"
     "grep -E 'Thread|orders.py' /var/log/orders/stack.log\n"
     "grep -B 1 'in nightly_job' /var/log/orders/stack.log | head -n 1 | awk '{ print $NF }' | tee /root/culprit.txt\n"
     "/srv/lab/start-orders.sh\n"
     "curl -s -m 3 127.0.0.1:8601/order\n\n"
     "# 주문 스레드들은 같은 잠금의 with 줄에서, 야간 정리 스레드는 그 잠금을 쥔 채 제한 시간 없는 내부 호출(call)에서 멈춰 있다. 원인은 '잠금 안에서 기다리는 네트워크 호출'과 '제한 시간 없음'이다.\n"
     "# 자바는 jstack 이나 kill -3, 파이썬은 faulthandler·py-spy dump 로 같은 증거를 남긴다. /health 가 프로세스만 보면 이런 멈춤을 못 잡는다",
     S3,
     [chk('멈춘 프로세스의 스레드 스택이 남았다', run('dump', 'dump')),
      chk('잠금을 쥐고 멈춘 함수를 찾았다', run('dump', 'culprit')),
      chk('다시 띄운 서비스가 주문을 처리한다', run('dump', 'up'))])

# 4
b.nt('감시가 죽어도 알 수 있게 Watchdog 과 dead man\'s switch 만들기',
     'Prometheus 가 멈추거나 Alertmanager 설정이 깨지면 알림이 **하나도 오지 않고**, 사람들은 "조용하니 괜찮다"고 믿습니다. 이것을 막는 흔한 방법은 늘 울리는 알림(Watchdog)을 감시 묶음 **바깥**의 수신기로 계속 보내고, 핑이 끊기면 바깥에서 알리는 것입니다. '
     '바깥 수신기 `127.0.0.1:9095`(`/srv/lab/deadman.py`)는 이미 떠 있고, 핑을 받을 때마다 받은 시각을 `/var/lib/deadman/last_ping` 에 씁니다.\n\n'
     '1. `/srv/prom/rules.yml` 에 늘 firing 인 알림 `Watchdog` 을 더하세요(`for` 없이, `labels` 에 `severity: none`). 기존 규칙은 그대로 둡니다.\n'
     '2. `/srv/am/alertmanager.yml` 에서 Watchdog 이 `deadman` 수신자로**만** 가고, **1분마다** 다시 나가게 하세요. 다른 알림의 경로(page → pager, ticket → ticket)는 그대로여야 합니다.\n'
     '3. 바깥에서 cron 이 돌릴 `/root/deadman.sh` 를 만드세요. 마지막 핑이 **5분(300초)보다 오래됐거나 한 번도 받지 못했으면** 0 이 아닌 값으로 끝나고, 아니면 0 으로 끝납니다. 채점이 `/root/deadman.sh` 로 바로 실행하므로 첫 줄의 `#!/bin/sh` 같은 shebang 과 실행 권한이 있어야 합니다.\n\n'
     '이 실습에는 Prometheus·Alertmanager 프로세스가 없습니다. 채점은 설정을 Alertmanager 의 라우팅 규칙대로 따져 보고, 핑 기록을 바꿔 가며 `deadman.sh` 를 돌립니다. '
     '다시 나가는 간격은 실제 Alertmanager 처럼 셉니다: `group_interval` 마다 묶음을 다시 따지고, 그때 **마지막으로 보낸 때가 `repeat_interval` 보다 더 지났을 때만** 다시 보냅니다(보낸 기록은 보낸 직후에 남습니다).',
     '값이 1 인 레이블 없는 시계열을 만드는 PromQL 함수가 있습니다. Alertmanager 가 묶음을 내보낼지 따지는 주기는 다시 보내는 간격과 따로 있어서, 한쪽만 줄이면 다시 나가는 간격이 줄지 않습니다. 자식 경로는 적지 않은 값을 부모에게서 물려받습니다.',
     "cat >> /srv/prom/rules.yml <<'EOF'\n\n"
     "      - alert: Watchdog\n"
     "        expr: vector(1)\n"
     "        labels:\n"
     "          severity: none\n"
     "        annotations:\n"
     "          summary: 알림 경로 전체가 살아 있음을 바깥에 알리는 늘 켜진 알림\n"
     "EOF\n"
     "python3 - <<'EOF'\n"
     "p = '/srv/am/alertmanager.yml'; s = open(p).read()\n"
     "s = s.replace('  routes:\\n', '  routes:\\n    - matchers: [\\'alertname=\"Watchdog\"\\']\\n      receiver: deadman\\n      group_wait: 0s\\n      group_interval: 1m\\n      repeat_interval: 50s\\n', 1)\n"
     "open(p, 'w').write(s)\n"
     "EOF\n"
     "cat > /root/deadman.sh <<'EOF'\n"
     "#!/bin/sh\n"
     "f=/var/lib/deadman/last_ping\n"
     "if [ ! -s \"$f\" ]; then echo 'CRITICAL: Watchdog 핑을 받은 적이 없습니다'; exit 2; fi\n"
     "age=$(( $(date +%s) - $(cat \"$f\") ))\n"
     "if [ \"$age\" -gt 300 ]; then echo \"CRITICAL: 마지막 Watchdog 핑이 ${age}초 전\"; exit 2; fi\n"
     "echo \"OK: 마지막 핑 ${age}초 전\"\n"
     "EOF\n"
     "chmod +x /root/deadman.sh\n"
     "curl -s -X POST -d '{}' 127.0.0.1:9095/ping; /root/deadman.sh; echo \"종료 코드 $?\"\n\n"
     "# Watchdog 경로는 맨 앞에 두어 page 로 새지 않게 한다. group_interval 을 물려받은 5m 로 두면 repeat_interval 1m 여도 5분마다만 나간다.\n"
     "# 함정: group_interval 1m·repeat_interval 1m 이면 1분 뒤 따질 때 '마지막 전송이 1분보다 더 지남'이 아직 아니라 2분마다 나간다. repeat_interval 을 group_interval 보다 조금 짧게 둔다.\n"
     "# 핑이 '한 번도 없음'도 죽음으로 봐야 한다. 감시 대상과 같은 서버·같은 Alertmanager 에서 돌리면 함께 죽으니 dead man's switch 는 바깥(다른 서버나 외부 서비스)에 둔다",
     S4,
     [chk('늘 울리는 알림 규칙이 있다', run('watch', 'rule')),
      chk('Watchdog 만 바깥 수신자로 1분마다 간다', run('watch', 'route')),
      chk('핑이 끊기거나 없으면 deadman.sh 가 실패로 끝난다', run('watch', 'script'))])

# 5
b.nt('느린 로그 배송기 때문에 멈춘 API 를 로그 잃지 않고 살리기',
     '주문 API(`127.0.0.1:8711`, `/srv/lab/api.py`)가 몇 분 전부터 응답하지 않습니다. 프로세스는 살아 있고 CPU 도 거의 쓰지 않습니다. API 는 `/srv/lab/start-api.sh` 처럼 로그 배송기(`/srv/lab/shipper.py`)와 이어져 떠 있습니다.\n\n'
     '1. API 가 **어디서** 기다리는지 `/proc` 으로 확인하세요.\n'
     '2. API 와 배송기를 **다시 띄우지 않고** API 가 다시 응답하게 하세요. 지금까지의 주문 로그와 앞으로의 로그는 한 줄도 잃으면 안 됩니다.\n\n'
     '손님 주문은 지금도 쉬지 않고 들어옵니다(`/srv/lab/traffic.py` 가 흉내, 평소 초당 20건 남짓). 손님 흐름은 끄지 않고 그대로 둡니다. 채점은 처음 띄운 세 프로세스가 그대로인지, 주문 150건이 바로 처리되는지, 그 주문과 멈춰 있던 주문의 로그가 모두 저장소(`/var/log/shipped.log`)에 들어갔는지 봅니다.',
     '`/proc/PID/task/*/wchan` 은 스레드마다 커널의 어느 함수에서 잠들어 있는지(`/proc/PID/wchan` 은 주 스레드 하나만), `ls -l /proc/PID/fd` 는 무엇에 쓰고 있는지 보여 줍니다(`pipe:[번호]`). 같은 번호의 파이프를 읽는 쪽도 `/proc/*/fd` 에서 찾을 수 있습니다. 읽는 쪽이 왜 느린지는 그 코드와 설정에 있습니다.',
     "curl -s -m 2 '127.0.0.1:8711/order?id=probe' || echo '응답 없음'\n"
     "A=$(cat /run/api.pid); S=$(cat /run/shipper.pid)\n"
     "for t in /proc/$A/task/*; do cat $t/wchan; echo; done | sort | uniq -c\n"
     "ls -l /proc/$A/fd/1\n"
     "ls -l /proc/[0-9]*/fd/0 2>/dev/null | grep -F \"$(readlink /proc/$A/fd/1)\"\n"
     "cat /proc/$S/cmdline | tr '\\0' ' '; echo; head -n 3 /srv/lab/shipper.py; cat /etc/shipper.ini\n"
     "sed -i 's/^batch_lines = .*/batch_lines = 500/' /etc/shipper.ini\n"
     "kill -HUP $S; sleep 2\n"
     "for t in /proc/$A/task/*; do cat $t/wchan; echo; done | sort | uniq -c; curl -s -m 2 '127.0.0.1:8711/order?id=after-fix'; sleep 1.5; grep -c after-fix /var/log/shipped.log\n\n"
     "# API 의 한 스레드는 파이프 쓰기(pipe_write 류)에서, 나머지 요청 스레드는 로그 잠금(futex)에서 잠들어 있다. 파이프는 64KiB 가 차면 쓰는 쪽을 막고, 모든 요청이 그 잠금 뒤에 줄 선다.\n"
     "# 배송기는 한 줄마다 0.2초 왕복이라 초당 5줄밖에 못 보낸다. 묶어 보내게 바꾸고 HUP 으로 다시 읽힌다. 배송기를 죽이면 파이프가 끊겨 쌓인 로그를 잃고 API 도 쓰기 오류를 낸다",
     S5,
     [chk('처음 띄운 API·배송기·손님 흐름이 그대로 살아 있다', run('pipe', 'pid')),
      chk('주문 150건이 바로 처리된다', run('pipe', 'burst')),
      chk('멈춰 있던 주문과 새 주문의 로그가 모두 저장소에 들어갔다', run('pipe', 'shipped'))])

b.choice('배포 직후 오류율이 치솟을 때 당직자가 먼저 할 일',
         '결제 서비스 v42 를 전체에 배포하고 8분 뒤 5xx 비율이 30% 로 올랐습니다. 다른 변경은 없었고, v41 로 되돌리는 롤백은 2분이면 끝납니다. 원인 코드는 아직 모릅니다. 당직자가 가장 먼저 할 일로 알맞은 것을 고르세요.',
         '사고 대응의 첫 목표가 "원인 규명"인지 "사용자 영향 줄이기"인지 생각해 보세요. 되돌린 뒤에는 무엇이 사라지는지도요.',
         ['로그·스레드 덤프를 몇 분 안에 남긴 뒤 v41 로 롤백해 영향부터 줄이고, 원인은 그다음에 찾는다',
          'v42 의 변경 내용을 읽어 원인 줄을 찾고, 고친 핫픽스 v43 을 만들어 배포 파이프라인으로 올린다',
          '결제 Pod 를 한꺼번에 다시 띄워 쌓인 상태를 비우고, 오류율이 내려가는지 10분쯤 지켜본다',
          '사후 검토 문서를 열어 시각표부터 적고, 관련 팀장을 모두 모은 회의에서 롤백 여부를 정한다'], 0,
         '사고 중에는 원인보다 **완화**가 먼저입니다. 배포가 유력한 원인이고 롤백이 빠르면 되돌리는 것이 사용자 영향을 가장 빨리 줄입니다. 다만 되돌리면 그 상태의 증거가 사라지니 로그·덤프를 짧게 남깁니다. '
         '핫픽스는 원인을 찾고 만들고 배포하는 동안 사고가 이어지고, 새 변경이 또 다른 장애를 낼 수 있습니다. 한꺼번에 재시작하면 같은 v42 가 다시 떠 효과가 없고 증거만 지웁니다. 시각표와 회의는 완화 뒤에 하는 일이고, 롤백 같은 정해진 완화는 당직자가 바로 할 수 있어야 합니다.')

b.fill('돌고 있는 프로세스의 스택을 남기는 명령',
       '3번처럼 멈춘 서비스를 다시 띄우기 전에, 언어마다 쓰는 스택 남기기 명령입니다. 두 명령 모두 프로세스를 끝내지 않습니다. 빈칸을 고르세요.',
       '자바 런타임은 특정 신호를 받으면 모든 스레드의 스택을 표준 출력에 찍습니다. 파이썬 도구는 하위 명령마다 하는 일이 다르니, 프로세스를 그대로 둔 채 지금 상태를 한 번만 남기는 것을 고르세요.',
       '# 자바 서비스: 모든 스레드의 스택을 표준 출력(로그)에 찍는다\nkill -{0} <PID>\n\n# 파이썬 서비스: 코드에 faulthandler 가 없어도 밖에서 붙어 지금 스택을 찍는다\npy-spy {1} --pid <PID>',
       ['3', '9', '15', 'dump', 'top', 'record'], [0, 3],
       '자바 JVM 은 SIGQUIT(3)을 받으면 스레드 덤프를 표준 출력에 찍고 계속 돕니다(`jstack <PID>` 도 같은 정보). `kill -9` 는 즉시 죽여 증거를 남기지 못하고, `kill -15`(TERM)는 정상 종료를 부탁합니다. '
       '`py-spy dump` 는 돌고 있는 파이썬 프로세스의 지금 스택을 한 번 찍고, `top` 은 함수별 CPU 를 계속 보여 주며, `record` 는 일정 시간 표본을 모아 불꽃 그래프를 만듭니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/incident
# impact: 2% 를 넘는 분이 3분 넘게 이어지는 첫 구간의 첫 분. 한두 분짜리 튐은 아니다
awk '$2 > 0.02' checkout_error_ratio.txt

# detect: 운영(prod) CheckoutErrorRate 의 첫 firing,  mitigate: 운영 checkout 의 rollback
sort deploy.log alerts.log | grep env=prod

# recover: 되돌린 뒤 비율이 2% 이하로 내려와 다시 넘지 않은 첫 분
grep -A 10 '^02:28' checkout_error_ratio.txt

cat > /root/timeline.txt <<'EOF'
impact 02:04
detect 02:16:10
mitigate 02:28:38
recover 02:31
EOF

# impact 분의 0초부터 detect, recover 까지 지난 분(버림)
echo "12 27" > /root/minutes.txt

# 사고 시작은 전체 배포가 아니라 10% 카나리가 나간 직후다. 탐지는 같은 알림의 반복 발송·스테이징·다른 알림이 아니라 운영의 첫 firing, 완화는 다른 서비스의 배포가 아니라 원인 배포의 롤백이다.
# TTD(탐지까지)·TTR(회복까지)을 사고마다 같은 정의로 재야 '알림 for 를 줄일까, 롤백을 자동화할까' 같은 개선을 숫자로 비교할 수 있다''',
    2: '''alert-replay

# 기록에 실제로 있는 이름과 값을 규칙과 견준다
grep http_errors /srv/prom/replay/last-night.txt | cut -d' ' -f2 | sort | uniq -c      # job 이 checkout-api 로 바뀌었다
grep p99 /srv/prom/replay/last-night.txt | sort -k3 -n | tail -n 3                     # 단위가 초다. 500ms 는 0.5
grep 'queue="orders"}' /srv/prom/replay/last-night.txt | awk '$3 > 600'                # 짧게 튄 구간은 5분이 안 되고, 길게 막힌 구간도 30분이 안 된다

```edit /srv/prom/rules.yml
-        expr: job:http_errors:ratio5m{job="checkout"} > 0.05
+        expr: job:http_errors:ratio5m{job="checkout-api"} > 0.05
```

```edit /srv/prom/rules.yml
-        expr: job:http_request_duration_seconds:p99_5m{job="api"} > 500
+        expr: job:http_request_duration_seconds:p99_5m{job="api"} > 0.5
```

```edit /srv/prom/rules.yml
         expr: queue_oldest_message_age_seconds{queue="orders"} > 600
-        for: 30m
+        for: 5m
```

alert-replay

# 1) 레이블이 checkout-api 로 바뀌어 식이 빈 결과였다(빈 결과는 거짓이라 영원히 조용하다). =~"checkout.*" 처럼 넓히면 스테이징에도 울린다.
# 2) 메트릭은 초 단위인데 500 과 비교했다(_seconds 는 0.5). 3) 사고가 20분 남짓인데 for 가 30m 라 pending 에서 끝났다. 짧은 튐(4분)은 걸러야 하니 for 는 5m 남짓이 맞다''',
    3: EX + '''curl -s -m 2 127.0.0.1:8601/order          # 2초 안에 답이 없다
head -n 6 /srv/lab/orders.py               # SIGUSR1 을 보내면 스택을 남긴다

kill -USR1 $(cat /run/orders.pid); sleep 0.5
grep -E 'Thread|orders.py' /var/log/orders/stack.log

# 주문 스레드는 모두 같은 줄에서 잠금을 기다린다. nightly_job 스레드만 rotate_audit 안에서 바깥 호출(call)을 기다리고 있다.
# 그 함수가 잠금을 쥐고 있는지 코드에서 확인한다
grep -A 6 'def rotate_audit' /srv/lab/orders.py
echo rotate_audit > /root/culprit.txt

/srv/lab/start-orders.sh
curl -s -m 3 127.0.0.1:8601/order

# 주문 스레드들은 같은 잠금의 with 줄에서, 야간 정리 스레드는 그 잠금을 쥔 채 제한 시간 없는 내부 호출(call)에서 멈춰 있다. 원인은 '잠금 안에서 기다리는 네트워크 호출'과 '제한 시간 없음'이다.
# 자바는 jstack 이나 kill -3, 파이썬은 faulthandler·py-spy dump 로 같은 증거를 남긴다. /health 가 프로세스만 보면 이런 멈춤을 못 잡는다''',
    4: '''# 마지막 핑이 300초 안이면 0, 아니면 1 로 끝난다. 받은 적이 없으면 0(1970년)으로 쳐서 늘 실패한다
cat > /root/deadman.sh <<'EOF'
#!/bin/sh
last=$(cat /var/lib/deadman/last_ping 2>/dev/null)
now=$(date +%s)
[ $((now - ${last:-0})) -le 300 ]
EOF
chmod +x /root/deadman.sh

# vector(1) 은 늘 값이 있으니 늘 firing 이다
```edit /srv/prom/rules.yml
         annotations:
           summary: '{{ $labels.instance }} 디스크가 하루 안에 찹니다'
+
+      - alert: Watchdog
+        expr: vector(1)
+        labels:
+          severity: none
```

# 맨 앞에 두어 다른 경로로 새지 않게 한다. repeat 을 1분보다 조금 짧게 두어야 1분마다 다시 나간다
```edit /srv/am/alertmanager.yml
   routes:
+    - matchers: ['alertname="Watchdog"']
+      receiver: deadman
+      group_interval: 1m
+      repeat_interval: 50s
     - matchers: ['severity="ticket"']
```

curl -s -X POST -d '{}' 127.0.0.1:9095/ping; /root/deadman.sh; echo "종료 코드 $?"

# Watchdog 경로는 맨 앞에 두어 page 로 새지 않게 한다. group_interval 을 물려받은 5m 로 두면 repeat_interval 1m 여도 5분마다만 나간다.
# 함정: group_interval 1m·repeat_interval 1m 이면 1분 뒤 따질 때 '마지막 전송이 1분보다 더 지남'이 아직 아니라 2분마다 나간다. repeat_interval 을 group_interval 보다 조금 짧게 둔다.
# 핑이 '한 번도 없음'도 죽음으로 봐야 한다. 감시 대상과 같은 서버·같은 Alertmanager 에서 돌리면 함께 죽으니 dead man's switch 는 바깥(다른 서버나 외부 서비스)에 둔다''',
    5: '''curl -s -m 2 '127.0.0.1:8711/order?id=probe'          # 답이 없다

# 스레드마다 커널 어디에서 자는지 본다. 하나는 파이프 쓰기(pipe_write)에서, 나머지는 잠금(futex)에서 기다린다
grep . /proc/$(cat /run/api.pid)/task/*/wchan | cut -d: -f2 | sort | uniq -c
ls -l /proc/$(cat /run/api.pid)/fd/1                    # 표준 출력이 배송기로 가는 파이프다

# 배송기는 한 줄 보낼 때마다 0.2초가 걸려 초당 5줄밖에 못 보낸다. 한 번에 많이 모아 보내게 한다
head -n 4 /srv/lab/shipper.py
```edit /etc/shipper.ini
-batch_lines = 1
+batch_lines = 500
```

kill -HUP $(cat /run/shipper.pid); sleep 2
curl -s -m 2 '127.0.0.1:8711/order?id=after-fix'; sleep 1.5; grep after-fix /var/log/shipped.log

# API 의 한 스레드는 파이프 쓰기(pipe_write 류)에서, 나머지 요청 스레드는 로그 잠금(futex)에서 잠들어 있다. 파이프는 64KiB 가 차면 쓰는 쪽을 막고, 모든 요청이 그 잠금 뒤에 줄 선다.
# 배송기는 한 줄마다 0.2초 왕복이라 초당 5줄밖에 못 보낸다. 묶어 보내게 바꾸고 HUP 으로 다시 읽힌다. 배송기를 죽이면 파이프가 끊겨 쌓인 로그를 잃고 API 도 쓰기 오류를 낸다''',
})

if __name__ == '__main__':
    preview(b)
