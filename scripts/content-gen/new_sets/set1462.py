import sys, os, base64, json; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from set1216 import YAML_PY  # 실습 채점용 작은 YAML 읽개(PyYAML 이 이미지에 없다)
# 세트 1462: 관측 단원 145(Prometheus 운영) 손연습 3 — 세트 1216(운영 손보기) 뒤에 둔다(1216 이 metric_relabel·녹화 규칙·보존, 이 세트가 대상 찾기·relabel·알림 경로).
# 근거: 2026-12-17 관측 분야 보강 지시(운영 손연습 3). 단원 145 의 실습은 88(scrape job 추가)·90·103·1052·1216·1218 인데,
#   대상 목록을 파일로 관리하는 file_sd, 대상 relabel(__meta_ 레이블에서 정규식 캡처), Alertmanager 라우팅 트리의 continue, silence·억제가 겹칠 때의 결과,
#   exporter 쪽에서 /metrics 크기를 줄이는 일은 아무 세트도 손으로 하지 않는다.
# 샌드박스 linux: Prometheus·Alertmanager 바이너리는 없다. 1번은 진짜 exporter(python) 여러 개를 띄워 학습자가 만든 file_sd 대상을 실제로 긁어 보고,
#   6번은 진짜 exporter 의 실행 인자를 바꿔 curl 로 크기를 잰다. 2·5번은 설정과 목록을 읽고 결과를 손으로 맞히며(채점은 setup 이 같은 규칙으로 계산한 값과 비교),
#   3번은 녹화 규칙 다섯 개(rate·비율·평균·avg·1h 창)의 이름을 level:metric:operations 로 바꾸고 알림 규칙·대시보드의 참조까지 고친다(앞부분이 같은 메트릭 이름 함정),
#   4번은 학습자가 고친 alertmanager.yml 을 작은 YAML 읽개로 읽어 라우팅 규칙(자식 순서, continue, 상속)을 여러 경보에 적용해 본다.
# 비교한 세트: 88:2·10(static scrape job 추가), 104:8·10·11(포트 오타·레이블 오타·라우트 매처 값 하나 고치기), 103:7·8·12(group_by·silence 개념, critical 라우트 하나),
#   1216:1(metric_relabel 로 메트릭 버리기)·1216:2(식 하나를 rate 녹화 규칙 하나로 만들기, 이름은 job:x:rate5m 한 가지), 1217:3(group_by 와 inhibit 규칙 쓰기)·1217:7(silence 명령),
#   1217:1(TSDB 에서 늘어난 레이블 찾기), 90:8(카디널리티 세기), 1453:1(느린 수집기 빼기).
#   새 각도: file_sd JSON 을 서비스 목록에서 만들고 낡은 파일까지 정리(__metrics_path__ 레이블), 대상 relabel 의 keep·drop·주소 바꾸기·캡처 결과 맞히기(정규식 전체 일치),
#   continue 를 쓰는 라우팅 트리 짜기('null' 따옴표 함정), silence 정규식·기한과 억제(해결된 원인·양쪽에 없는 equal 레이블)가 겹칠 때 실제로 나가는 알림,
#   exporter 의 레이블·버킷·디버그 메트릭을 줄여 시계열 수 한도 맞추기(SLO 경계 버킷은 남김).
# 값은 실행마다 무작위이고 정답은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다). 채점은 dash 에서 python3 로 돈다.


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


CHK = r'''import glob, json, os, re, socket, subprocess, sys, time, urllib.request, urllib.error
exec(open('/var/tmp/.lab_yaml.py').read())
def fail(msg): print(msg); sys.exit(1)
def ans(): return json.load(open('/var/tmp/.lab_answer.json'))
def lines(path):
    if not os.path.exists(path): fail(path + ' 이 없습니다')
    return [l.strip() for l in open(path) if l.strip() and not l.strip().startswith('#')]
def yload(path):
    if not os.path.exists(path): fail(path + ' 이 없습니다')
    try: return load(open(path).read())
    except YErr as e: fail(path + ' 을 YAML 로 읽지 못했습니다: ' + str(e))

# ---------- 1 file_sd
def fsd_targets():
    files = sorted(glob.glob('/etc/prometheus/file_sd/*.json'))
    out = []
    for f in files:
        try: groups = json.load(open(f))
        except ValueError as e: fail(f + ' 이 올바른 JSON 이 아닙니다(Prometheus 는 이 파일 전체를 버립니다): ' + str(e))
        if not isinstance(groups, list): fail(f + ' 의 맨 바깥은 목록([ ... ])이어야 합니다')
        for g in groups:
            if not isinstance(g, dict) or not isinstance(g.get('targets'), list): fail(f + ' 의 묶음마다 targets 목록이 있어야 합니다')
            lb = g.get('labels') or {}
            if not isinstance(lb, dict) or not all(isinstance(v, str) for v in lb.values()): fail(f + ' 의 labels 값은 모두 문자열이어야 합니다')
            for t in g['targets']:
                if not isinstance(t, str) or not re.fullmatch(r'[A-Za-z0-9.-]+:[0-9]+', t): fail(f + ' 의 대상은 "호스트:포트" 문자열이어야 합니다: ' + repr(t))
                out.append((t, lb))
    return out
def scrape(t, lb):
    path = lb.get('__metrics_path__', '/metrics')
    try:
        r = urllib.request.urlopen('http://' + t + path, timeout=3)
        return r.status == 200 and b'# TYPE' in r.read()
    except Exception: return False
def t_fsd(mode):
    a = ans(); ts = fsd_targets()
    insts = [t for t, lb in ts]
    if len(insts) != len(set(insts)): fail('같은 대상이 두 번 들어 있습니다')
    if mode == 'set':
        got = sorted([t, lb.get('env', ''), lb.get('team', '')] for t, lb in ts)
        if got != sorted(a['fsd']): fail('대상 목록이나 env·team 레이블이 서비스 목록과 다릅니다')
    else:
        bad = [t for t, lb in ts if not scrape(t, lb)]
        if bad: fail('긁히지 않는 대상이 있습니다: ' + ' '.join(bad))

# ---------- 2·5 결과 맞히기
def t_rows(path):
    v = [tuple(l.split()) for l in lines(path)]
    if len(v) != len(set(v)): fail('같은 줄이 두 번 있습니다')
    if set(v) != set(tuple(x) for x in ans()['rows']): fail('목록이 다릅니다')


# ---------- 3 녹화 규칙 이름
def norm(e): return re.sub(r'\s+', '', str(e))
def t_rec(mode):
    a = ans()['rec']
    if mode == 'rules':
        cfg = yload('/srv/prom/rules/shop-recording.yml')
        try: rules = [r for g in cfg['groups'] for r in g['rules']]
        except (TypeError, KeyError): fail('groups → rules 구조가 아닙니다')
        got = {}
        for r in rules:
            if not isinstance(r, dict) or 'record' not in r: fail('record 가 없는 규칙이 있습니다')
            if not re.fullmatch(r'[a-zA-Z_:][a-zA-Z0-9_:]*', str(r['record'])): fail('메트릭 이름으로 쓸 수 없는 이름입니다: ' + str(r['record']))
            got.setdefault(norm(r.get('expr')), []).append(r['record'])
        if sorted(got) != sorted(a['rules']): fail('규칙의 식(expr)이 바뀌었거나 규칙 수가 다릅니다. 이름만 바꿉니다')
        for e, names in got.items():
            if names != [a['rules'][e]]: fail('이름이 규칙과 다릅니다: ' + ', '.join(map(str, names)))
    elif mode == 'alerts':
        cfg = yload('/srv/prom/rules/shop-alerts.yml')
        try: rules = {r['alert']: norm(r['expr']) for g in cfg['groups'] for r in g['rules']}
        except (TypeError, KeyError): fail('shop-alerts.yml 의 구조가 깨졌습니다')
        if rules != a['alerts']: fail('알림 규칙의 식이 새 이름을 쓰는 원래 식과 다릅니다: ' + ', '.join(k for k in a['alerts'] if rules.get(k) != a['alerts'][k]))
    else:
        try: d = json.load(open('/srv/grafana/shop-overview.json'))
        except (OSError, ValueError) as e: fail('대시보드 JSON 을 읽지 못했습니다: ' + str(e))
        got = [norm(t['expr']) for p in d.get('panels', []) for t in p.get('targets', [])]
        if got != a['dash']: fail('대시보드 패널의 식이 새 이름을 쓰는 원래 식과 다릅니다')

# ---------- 4 라우팅 트리
def parse_matcher(s):
    m = re.fullmatch(r'\s*([A-Za-z_][A-Za-z0-9_]*)\s*(=~|!~|!=|=)\s*(.*?)\s*', str(s))
    if not m: fail('매처 모양이 아닙니다: ' + str(s))
    v = m.group(3)
    if len(v) >= 2 and v[0] == '"' and v[-1] == '"': v = re.sub(r'\\(.)', r'\1', v[1:-1])
    return m.group(1), m.group(2), v
def matches(route, al):
    ms = []
    for s in route.get('matchers') or []: ms.append(parse_matcher(s))
    for k, v in (route.get('match') or {}).items(): ms.append((k, '=', str(v)))
    for k, v in (route.get('match_re') or {}).items(): ms.append((k, '=~', str(v)))
    for k, op, v in ms:
        x = al.get(k, '')
        if op == '=' and x != v: return False
        if op == '!=' and x == v: return False
        if op in ('=~', '!~'):
            try: hit = re.fullmatch(v, x) is not None
            except re.error: fail('정규식을 읽지 못했습니다: ' + v)
            if (op == '=~') != hit: return False
    return True
def walk(route, al, recv):
    r = route.get('receiver')
    if r is None or r == '': r = recv
    if not isinstance(r, str): fail('receiver 는 문자열이어야 합니다')
    out = []
    for c in route.get('routes') or []:
        if not isinstance(c, dict): fail('routes 의 항목은 키: 값 묶음이어야 합니다')
        if matches(c, al):
            out += walk(c, al, r)
            if c.get('continue') is not True: break
    return out or [r]
def want_recv(al):
    if al.get('env') == 'staging': return {'null'}
    s = set()
    if al.get('severity') == 'critical': s.add('oncall-pager')
    if al.get('team') == 'db': s.add('db-slack')
    if al.get('team') in ('web', 'api') and al.get('severity') != 'critical': s.add('web-slack')
    return s or {'default-mail'}
def t_route(mode):
    cfg = yload('/srv/am/alertmanager.yml')
    if not isinstance(cfg, dict) or not isinstance(cfg.get('route'), dict): fail('route 가 없습니다')
    names = [r.get('name') for r in cfg.get('receivers') or [] if isinstance(r, dict)]
    if mode == 'keep':
        if names != ans()['receivers']: fail('receivers 목록이 바뀌었습니다')
        if cfg['route'].get('receiver') != 'default-mail': fail('맨 위 route 의 receiver 가 default-mail 이 아닙니다')
        if cfg['route'].get('group_by') != ['alertname', 'instance']: fail('group_by 가 바뀌었습니다')
        return
    def check_names(r):
        x = r.get('receiver')
        if x not in (None, '') and x not in names: fail('정의되지 않은 receiver 를 씁니다: ' + str(x))
        for c in r.get('routes') or []: check_names(c)
    check_names(cfg['route'])
    for env in ('prod', 'staging', None):
        for sev in ('critical', 'warning', 'info', None):
            for team in ('db', 'web', 'api', 'pay', None):
                al = {'alertname': 'X', 'instance': 'h1'}
                if env: al['env'] = env
                if sev: al['severity'] = sev
                if team: al['team'] = team
                got = walk(cfg['route'], al, None)
                if set(got) != want_recv(al) or len(got) != len(set(got)):
                    fail('이 경보의 수신자가 규칙과 다릅니다: %s → %s' % (json.dumps(al), ', '.join(got)))

# ---------- 6 exporter 줄이기
def get(port, path='/metrics'):
    try:
        r = urllib.request.urlopen('http://127.0.0.1:%d%s' % (port, path), timeout=5); return r.read().decode()
    except Exception as e: return None
def samples(text): return [l for l in text.splitlines() if l.strip() and not l.startswith('#')]
def restart():
    r = subprocess.run(['sh', '/srv/lab/run-exporter.sh'], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=10)
    if r.returncode != 0: fail('run-exporter.sh 가 실패합니다: ' + r.stdout.decode()[-300:])
def lbl(l):
    m = re.match(r'^([a-zA-Z_:][a-zA-Z0-9_:]*)(?:\{(.*)\})?\s+(\S+)$', l)
    if not m: fail('샘플 줄 모양이 아닙니다: ' + l)
    return m.group(1), dict(re.findall(r'([a-zA-Z_][a-zA-Z0-9_]*)="([^"]*)"', m.group(2) or '')), float(m.group(3))
def t_exp(mode):
    a = ans()
    if mode == 'size':
        restart(); text = get(9300)
        if text is None: fail('9300/metrics 가 응답하지 않습니다')
        n = len(samples(text))
        if n > a['limit']: fail('샘플 줄이 %d 개로 한도 %d 를 넘습니다' % (n, a['limit']))
        return
    text = get(9300)
    if text is None: fail('9300/metrics 가 응답하지 않습니다')
    S = [lbl(l) for l in samples(text)]
    if mode == 'nouser':
        if any('user_id' in lb for n, lb, v in S): fail('user_id 레이블이 남아 있습니다')
    elif mode == 'req':
        got = {}
        for n, lb, v in S:
            if n == 'shop_http_requests_total':
                if 'route' not in lb or 'code' not in lb: fail('shop_http_requests_total 에 route·code 레이블이 있어야 합니다')
                k = lb['route'] + ' ' + lb['code']; got[k] = got.get(k, 0) + v
        if got != {k: float(v) for k, v in a['req'].items()}: fail('route·code 별 요청 수가 원래 데이터와 다릅니다')
        bk = {}
        for n, lb, v in S:
            if n == 'shop_http_request_duration_seconds_bucket':
                if 'route' not in lb: fail('지연 히스토그램에 route 레이블이 있어야 합니다')
                k = lb['route'] + ' ' + lb.get('le', ''); bk[k] = bk.get(k, 0) + v
        for k, v in a['slo'].items():
            if bk.get(k) != float(v): fail('route 별 SLO 경계 버킷(0.1·0.5·1 초) 값이 맞지 않습니다: ' + k)
    elif mode == 'count':
        v = lines('/tmp/series.txt')
        if len(v) != 1 or len(v[0].split()) != 2: fail('한 줄에 숫자 두 개를 씁니다')
        try: x, y = [int(z) for z in v[0].split()]
        except ValueError: fail('정수 두 개를 씁니다')
        if x != a['before']: fail('처음 샘플 줄 수가 다릅니다')
        if y != len(S): fail('지금 샘플 줄 수가 다릅니다')

if __name__ == '__main__':
    t = sys.argv[1]; m = sys.argv[2] if len(sys.argv) > 2 else ''
    {'fsd': t_fsd, 'rows': t_rows, 'rec': t_rec, 'route': t_route, 'exp': t_exp}[t](m)
'''

PREP = ("cd /; umask 022; pkill -f '^python3 /srv/lab/' 2>/dev/null; rm -rf /srv/lab /srv/prom /srv/am /srv/grafana /etc/prometheus /etc/default/shop-exporter /tmp/*.txt /var/tmp/.lab_*; "
        "sed -i '/# lab1462$/d' /etc/hosts 2>/dev/null; mkdir -p /srv/lab; "
        + put('/var/tmp/.lab_yaml.py', YAML_PY) + ' && ' + put('/var/tmp/.lab_chk.py', CHK))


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

# ---------- 1 file_sd
FLEET = r'''import json, sys, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
# 사용법: fleet.py 목록.json  — [[포트, 경로, 서비스이름], ...] 마다 exporter 하나
def serve(port, path, name):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            if self.path.split('?')[0] != path:
                self.send_response(404); self.end_headers(); return
            b = ('# HELP app_build_info Build of %s.\n# TYPE app_build_info gauge\napp_build_info{service="%s",version="1.4.2"} 1\n'
                 '# HELP app_requests_total Requests handled.\n# TYPE app_requests_total counter\napp_requests_total %d\n' % (name, name, port * 7)).encode()
            self.send_response(200); self.send_header('Content-Type', 'text/plain; version=0.0.4'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    ThreadingHTTPServer(('127.0.0.1', port), H).serve_forever()
for port, path, name in json.load(open(sys.argv[1])):
    threading.Thread(target=serve, args=(port, path, name), daemon=True).start()
threading.Event().wait()
'''
MINI = r'''#!/usr/bin/env python3
# mini-scrape: Prometheus 대신 file_sd 대상들을 한 번 긁어 up 을 보여 주는 작은 도구 (job "services" 와 같은 규칙)
import glob, json, sys, urllib.request
for f in sorted(glob.glob('/etc/prometheus/file_sd/*.json')):
    try: groups = json.load(open(f))
    except ValueError as e: print('%s: JSON 오류, 이 파일 전체를 건너뜀: %s' % (f, e)); continue
    for g in groups:
        lb = dict(g.get('labels') or {})
        for t in g.get('targets') or []:
            path = lb.get('__metrics_path__', '/metrics')
            try: ok = urllib.request.urlopen('http://%s%s' % (t, path), timeout=3).status == 200
            except Exception as e: ok = False; err = str(e)
            show = ','.join('%s="%s"' % (k, v) for k, v in sorted(lb.items()) if not k.startswith('__'))
            print('up{job="services",instance="%s"%s} %d   # %s%s' % (t, ',' + show if show else '', 1 if ok else 0, f.rsplit('/', 1)[1], '' if ok else '  ' + err))
'''
S1 = setup(START + r'''import base64, json, os, random
os.makedirs('/etc/prometheus/file_sd')
open('/srv/lab/fleet.py', 'w').write(base64.b64decode('FLEETB64').decode())
open('/usr/local/bin/mini-scrape', 'w').write(base64.b64decode('MINIB64').decode()); os.chmod('/usr/local/bin/mini-scrape', 0o755)
svcs = [('pay-api', 'pay'), ('order-api', 'order'), ('search', 'search'), ('cart', 'order'), ('auth', 'platform'), ('stock-sync', 'order'), ('mailer', 'platform')]
random.shuffle(svcs)
ports = random.sample(range(9101, 9190), 20)
rows, hosts, fleet, want = [], [], [], []
paths = ['/metrics'] * 4 + ['/admin/metrics', '/actuator/prometheus']
for i, (svc, team) in enumerate(svcs[:5]):
    path = '/metrics' if i < 2 else random.choice(paths)
    if i == 2: path = '/admin/metrics'
    for n in range(1, random.randint(1, 2) + 1):
        h = '%s-%d.lab' % (svc, n); p = ports.pop(); env = 'staging' if (i == 4 and n == 1) else 'prod'
        en = 'no' if (i == 3 and n == 1) else 'yes'
        rows.append('%s,%s,%d,%s,%s,%s,%s' % (svc, h, p, path, env, team, en)); hosts.append(h)
        if en == 'yes':
            fleet.append([p, path, svc]); want.append(['%s:%d' % (h, p), env, team])
if not any(r.endswith(',no') for r in rows):
    h = 'old-%s-9.lab' % svcs[5][0]; p = ports.pop(); rows.append('%s,%s,%d,/metrics,prod,%s,no' % (svcs[5][0], h, p, svcs[5][1])); hosts.append(h)
random.shuffle(rows)
open('/srv/lab/services.csv', 'w').write('# 서비스 목록 (CMDB 에서 내보냄). enabled=no 는 내린 서버\nname,host,port,metrics_path,env,team,enabled\n' + '\n'.join(rows) + '\n')
open('/etc/hosts', 'a').write(''.join('127.0.0.1 %s # lab1462\n' % h for h in hosts))
json.dump(fleet, open('/srv/lab/.fleet.json', 'w'))
old = svcs[6]
json.dump([{'targets': ['%s-1.lab:9199' % old[0]], 'labels': {'env': 'prod', 'team': old[1]}}], open('/etc/prometheus/file_sd/legacy.json', 'w'), indent=2)
open('/etc/prometheus/prometheus.yml', 'w').write("""global:
  scrape_interval: 30s
scrape_configs:
  - job_name: services
    file_sd_configs:
      - files: ['/etc/prometheus/file_sd/*.json']
""")
json.dump({'fsd': want}, open('/var/tmp/.lab_answer.json', 'w'))
start(['python3', '/srv/lab/fleet.py', '/srv/lab/.fleet.json'], [f[0] for f in fleet])
'''.replace('FLEETB64', base64.b64encode(FLEET.encode()).decode()).replace('MINIB64', base64.b64encode(MINI.encode()).decode()))

FSD_SOL = r'''python3 - <<'EOF'
import csv, json
groups = {}
for r in csv.DictReader(l for l in open('/srv/lab/services.csv') if not l.startswith('#')):
    if r['enabled'] != 'yes':
        continue
    labels = {'env': r['env'], 'team': r['team']}
    if r['metrics_path'] != '/metrics':
        labels['__metrics_path__'] = r['metrics_path']
    groups.setdefault(json.dumps(labels, sort_keys=True), []).append('%s:%s' % (r['host'], r['port']))
out = [{'targets': sorted(t), 'labels': json.loads(k)} for k, t in sorted(groups.items())]
json.dump(out, open('/etc/prometheus/file_sd/services.json.tmp', 'w'), indent=2)
EOF
mv /etc/prometheus/file_sd/services.json.tmp /etc/prometheus/file_sd/services.json
rm /etc/prometheus/file_sd/legacy.json
mini-scrape
'''

# ---------- 2 relabel 결과 맞히기
RELABEL_YML = r'''scrape_configs:
  - job_name: k8s-pods
    kubernetes_sd_configs:
      - role: pod
    relabel_configs:
      # (1) scrape 하라고 표시한 Pod 만 남긴다
      - source_labels: [__meta_kubernetes_pod_annotation_prometheus_io_scrape]
        action: keep
        regex: "true"
      # (2) 시험용 네임스페이스는 버린다
      - source_labels: [__meta_kubernetes_namespace]
        action: drop
        regex: "test-.*|sandbox"
      # (3) 주석에 포트가 있으면 주소의 포트를 그 값으로 바꾼다
      - source_labels: [__address__, __meta_kubernetes_pod_annotation_prometheus_io_port]
        regex: "([^:]+)(?::\\d+)?;(\\d+)"
        replacement: "$1:$2"
        target_label: __address__
      # (4) Pod 이름에서 Deployment 이름을 뽑는다
      - source_labels: [__meta_kubernetes_pod_name]
        regex: "(.+)-[a-z0-9]{8,10}-[a-z0-9]{5}"
        target_label: deployment
'''
S2 = setup(r'''import json, os, random, re, string
os.makedirs('/srv/prom')
open('/srv/prom/prometheus.yml', 'w').write(open('/var/tmp/.lab_rl.yml').read())
os.remove('/var/tmp/.lab_rl.yml')
def rs(n, al=string.ascii_lowercase + string.digits): return ''.join(random.choice(al) for i in range(n))
def dep(name): return '%s-%s-%s' % (name, rs(random.choice([9, 10])), rs(5))
ips = random.sample(range(2, 250), 30)
def ip(): return '10.42.%d.%d' % (random.randint(0, 7), ips.pop())
T = []
def add(ns, pod, addr, scrape, port):
    l = {'__address__': addr, '__meta_kubernetes_namespace': ns, '__meta_kubernetes_pod_name': pod}
    if scrape is not None: l['__meta_kubernetes_pod_annotation_prometheus_io_scrape'] = scrape
    if port is not None: l['__meta_kubernetes_pod_annotation_prometheus_io_port'] = port
    T.append(l)
apps = random.sample(['web', 'order-sync', 'pay-api', 'search', 'cart-v2', 'auth', 'image-resizer'], 6)
add('shop', dep(apps[0]), ip() + ':8080', 'true', None)
add('shop', dep(apps[1]), ip() + ':8080', 'true', str(random.choice([9090, 9102, 9187])))
add('payments', dep(apps[2]), ip(), 'true', str(random.choice([9100, 9464])))
add('shop', 'redis-%d' % random.randint(0, 2), ip() + ':6379', 'true', '9121')
add('monitoring', 'node-exporter-' + rs(5), ip() + ':9100', 'true', None)
add('prod-test', dep(apps[3]), ip() + ':8080', 'true', '9095')
add('sandbox-2', dep(apps[4]), ip() + ':3000', 'true', None)
add('shop', dep(apps[5]), ip() + ':8080', 'True', '9090')
add('shop', dep(apps[0]), ip() + ':8080', 'false', '9090')
add('shop', dep(apps[1]), ip() + ':8080', None, None)
add('test-' + rs(3), dep(apps[2]), ip() + ':8080', 'true', '9100')
add('sandbox', dep(apps[3]), ip() + ':8080', 'true', None)
random.shuffle(T)
# 정답: 위 네 규칙을 Prometheus 와 같은 방식(정규식은 값 전체와 일치, 값은 ; 로 이음)으로 적용
rows = []
for l in T:
    if not re.fullmatch('true', l.get('__meta_kubernetes_pod_annotation_prometheus_io_scrape', '')): continue
    if re.fullmatch('test-.*|sandbox', l['__meta_kubernetes_namespace']): continue
    m = re.fullmatch(r'([^:]+)(?::\d+)?;(\d+)', l['__address__'] + ';' + l.get('__meta_kubernetes_pod_annotation_prometheus_io_port', ''))
    addr = m.group(1) + ':' + m.group(2) if m else l['__address__']
    m = re.fullmatch(r'(.+)-[a-z0-9]{8,10}-[a-z0-9]{5}', l['__meta_kubernetes_pod_name'])
    rows.append([addr, m.group(1) if m else '-'])
json.dump([{'labels': l} for l in T], open('/srv/prom/discovered.json', 'w'), indent=2)
json.dump({'rows': rows}, open('/var/tmp/.lab_answer.json', 'w'))
''').replace('python3 /var/tmp/.s.py', put('/var/tmp/.lab_rl.yml', RELABEL_YML) + ' && python3 /var/tmp/.s.py')

RELABEL_SOL = r'''python3 - <<'EOF'
import json, re
# relabel 규칙을 위에서부터 차례로 적용한다. 정규식은 값 전체와 맞아야 하고(^...$), 여러 source_labels 는 ; 로 이어 붙인다
out = []
for t in json.load(open('/srv/prom/discovered.json')):
    l = t['labels']
    if not re.fullmatch('true', l.get('__meta_kubernetes_pod_annotation_prometheus_io_scrape', '')):
        continue
    if re.fullmatch('test-.*|sandbox', l['__meta_kubernetes_namespace']):
        continue
    m = re.fullmatch(r'([^:]+)(?::\d+)?;(\d+)', l['__address__'] + ';' + l.get('__meta_kubernetes_pod_annotation_prometheus_io_port', ''))
    addr = m.group(1) + ':' + m.group(2) if m else l['__address__']
    m = re.fullmatch(r'(.+)-[a-z0-9]{8,10}-[a-z0-9]{5}', l['__meta_kubernetes_pod_name'])
    out.append('%s %s' % (addr, m.group(1) if m else '-'))
open('/tmp/targets.txt', 'w').write('\n'.join(out) + '\n')
EOF
cat /tmp/targets.txt
'''

# ---------- 3 녹화 규칙 이름 짓기
REC_RULES = """groups:
  - name: shop-recording
    interval: 30s
    rules:
      - record: shop_rps
        expr: sum by (job) (rate(shop_http_requests_total[5m]))
      - record: RouteErrorRatio
        expr: sum by (job, route) (rate(shop_http_failures_total[5m])) / sum by (job, route) (rate(shop_http_requests_total[5m]))
      - record: route_latency_avg
        expr: sum by (route) (rate(shop_http_request_duration_seconds_sum[5m])) / sum by (route) (rate(shop_http_request_duration_seconds_count[5m]))
      - record: cpu_busy_avg_by_job
        expr: avg by (job) (rate(process_cpu_seconds_total[5m]))
      - record: shop_err_1h
        expr: sum by (job) (rate(shop_http_failures_total[1h]))
"""
REC_ALERTS = """groups:
  - name: shop-alerts
    rules:
      - alert: ShopTrafficNearLimit
        expr: shop_rps > shop_rps_limit * 0.9
        for: 10m
      - alert: ShopRouteErrors
        expr: RouteErrorRatio > 0.05
        for: 5m
      - alert: ShopSlowRoute
        expr: route_latency_avg > 0.3
        for: 10m
      - alert: ShopCpuBusy
        expr: cpu_busy_avg_by_job > 0.8
        for: 15m
      - alert: ShopErrorsLastHour
        expr: shop_err_1h > 2
        for: 30m
"""
REC_DASH = {'title': 'shop overview', 'panels': [
    {'title': '초당 요청', 'targets': [{'expr': 'shop_rps'}, {'expr': 'shop_rps_limit'}]},
    {'title': '경로별 오류 비율(%)', 'targets': [{'expr': 'RouteErrorRatio * 100'}]},
    {'title': '경로별 평균 지연', 'targets': [{'expr': 'route_latency_avg'}]},
    {'title': 'CPU', 'targets': [{'expr': 'cpu_busy_avg_by_job'}]},
    {'title': '지난 1시간 초당 실패', 'targets': [{'expr': 'shop_err_1h'}, {'expr': 'sum(rate(shop_http_requests_total[5m]))'}]}]}
REC_MAP = [('shop_rps', 'job:shop_http_requests:rate5m'),
           ('RouteErrorRatio', 'job_route:shop_http_failures_per_shop_http_requests:ratio_rate5m'),
           ('route_latency_avg', 'route:shop_http_request_duration_seconds:mean5m'),
           ('cpu_busy_avg_by_job', 'job:process_cpu_seconds:avg_rate5m'),
           ('shop_err_1h', 'job:shop_http_failures:rate1h')]
S_REC = setup(r"""import base64, json, os, re
os.makedirs('/srv/prom/rules'); os.makedirs('/srv/grafana')
R = base64.b64decode('RB64').decode(); A = base64.b64decode('AB64').decode(); D = json.loads(base64.b64decode('DB64').decode()); M = json.loads(base64.b64decode('MB64').decode())
open('/srv/prom/rules/shop-recording.yml', 'w').write(R)
open('/srv/prom/rules/shop-alerts.yml', 'w').write(A)
json.dump(D, open('/srv/grafana/shop-overview.json', 'w'), ensure_ascii=False, indent=2)
def norm(e): return re.sub(r'\s+', '', e)
def sub(e):
    for old, new in M: e = re.sub(r'(?<![\w:])' + old + r'(?![\w:])', new, e)
    return norm(e)
rules = {norm(e): dict(M)[n] for n, e in re.findall(r'record: (\S+)\n\s+expr: (.+)', R)}
alerts = {n: sub(e) for n, e in re.findall(r'alert: (\S+)\n\s+expr: (.+)', A)}
dash = [sub(t['expr']) for p in D['panels'] for t in p['targets']]
json.dump({'rec': {'rules': rules, 'alerts': alerts, 'dash': dash}}, open('/var/tmp/.lab_answer.json', 'w'))
""".replace('RB64', base64.b64encode(REC_RULES.encode()).decode()).replace('AB64', base64.b64encode(REC_ALERTS.encode()).decode())
   .replace('DB64', base64.b64encode(json.dumps(REC_DASH).encode()).decode()).replace('MB64', base64.b64encode(json.dumps(REC_MAP).encode()).decode()))
REC_SOL = ("cd /srv/prom/rules\n"
           "cp shop-recording.yml shop-recording.yml.bak; cp shop-alerts.yml shop-alerts.yml.bak; cp /srv/grafana/shop-overview.json /srv/grafana/shop-overview.json.bak\n"
           "sed -i -E \\\n"
           + ''.join("  -e 's/\\b%s\\b/%s/g' \\\n" % (o, n) for o, n in REC_MAP) +
           "  shop-recording.yml shop-alerts.yml /srv/grafana/shop-overview.json\n"
           "grep -n 'record:' shop-recording.yml; grep -n 'expr:' shop-alerts.yml; grep -n '\"expr\"' /srv/grafana/shop-overview.json\n")

# ---------- 4 라우팅 트리
AM3 = '''global:
  resolve_timeout: 5m
  smtp_smarthost: mail.example.com:587
  smtp_from: alertmanager@example.com

route:
  receiver: default-mail
  group_by: [alertname, instance]
  routes:
    - matchers: ['team="db"']
      receiver: db-slack
    - matchers: ['severity="critical"']
      receiver: oncall-pager
    - matchers: ['team=~"web|api"']
      receiver: web-slack

receivers:
  - name: default-mail
    email_configs:
      - to: ops@example.com
  - name: oncall-pager
    webhook_configs:
      - url: http://pager.example.com/hook
  - name: db-slack
    webhook_configs:
      - url: http://chat.example.com/hook/db
  - name: web-slack
    webhook_configs:
      - url: http://chat.example.com/hook/web
  - name: 'null'
'''
S3 = setup(r'''import base64, json, os
os.makedirs('/srv/am')
open('/srv/am/alertmanager.yml', 'w').write(base64.b64decode('AMB64').decode())
json.dump({'receivers': ['default-mail', 'oncall-pager', 'db-slack', 'web-slack', 'null']}, open('/var/tmp/.lab_answer.json', 'w'))
'''.replace('AMB64', base64.b64encode(AM3.encode()).decode()))
AM3_ROUTE = '''route:
  receiver: default-mail
  group_by: [alertname, instance]
  routes:
    - matchers: ['env="staging"']
      receiver: 'null'
    - matchers: ['severity="critical"']
      receiver: oncall-pager
      continue: true
    - matchers: ['team="db"']
      receiver: db-slack
    - matchers: ['team=~"web|api"', 'severity!="critical"']
      receiver: web-slack
'''

# ---------- 5 silence·억제 결과
AM4 = '''route:
  receiver: ops
  group_by: [alertname, instance]

inhibit_rules:
  # 서버가 죽으면 그 서버의 자잘한 경보는 보내지 않는다
  - source_matchers: ['alertname="NodeDown"']
    target_matchers: ['severity=~"warning|info"']
    equal: [instance]
  # 클러스터 점검 중에는 그 클러스터의 warning 을 보내지 않는다
  - source_matchers: ['alertname="ClusterMaintenance"']
    target_matchers: ['severity="warning"']
    equal: [cluster]

receivers:
  - name: ops
'''
S4 = setup(r'''import json, os, random, re, time
os.makedirs('/srv/am')
open('/srv/am/alertmanager.yml', 'w').write(open('/var/tmp/.lab_am4.yml').read()); os.remove('/var/tmp/.lab_am4.yml')
now = int(time.time())
def iso(t): return time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(t))
db, web, web2, nas = 'db-%d' % random.randint(1, 4), 'web-%d' % random.randint(5, 8), 'web-%d' % random.randint(2, 3), 'nas-%d' % random.randint(1, 3)
sub = 'web-1'
A = []
def al(labels, firing=True):
    labels.setdefault('cluster', random.choice(['c1', 'c2']))
    if labels['cluster'] is None: del labels['cluster']
    A.append({'labels': labels, 'startsAt': iso(now - random.randint(600, 5400)), 'endsAt': iso(now + random.randint(6 * 3600, 24 * 3600) if firing else now - random.randint(900, 2400))})
al({'alertname': 'NodeDown', 'instance': db, 'severity': 'critical'})
al({'alertname': 'DiskFull', 'instance': db, 'severity': 'warning'})
al({'alertname': 'NodeDown', 'instance': web, 'severity': 'critical'}, firing=False)
al({'alertname': 'DiskFull', 'instance': web, 'severity': 'warning'})
al({'alertname': 'HighLatency', 'instance': sub, 'severity': 'warning'})
al({'alertname': 'HighLatency', 'instance': sub + str(random.randint(0, 9)), 'severity': 'warning'})
al({'alertname': 'BackupFailed', 'instance': nas, 'severity': 'critical'})
al({'alertname': 'QueueBacklog', 'instance': web2, 'severity': 'critical'})
al({'alertname': 'HighCPU', 'instance': web2, 'severity': 'critical', 'env': 'staging'})
al({'alertname': 'HighCPU', 'instance': db, 'severity': 'critical', 'env': 'prod'})
al({'alertname': 'SlowQuery', 'instance': db, 'severity': 'critical', 'team': 'db'})
al({'alertname': 'SlowQuery', 'instance': web2, 'severity': 'critical', 'team': 'web'})
al({'alertname': 'ClusterMaintenance', 'severity': 'none', 'cluster': None})
al({'alertname': 'CertExpiring', 'instance': 'api.example.com', 'severity': 'warning', 'cluster': None})
al({'alertname': 'CertExpiring', 'instance': 'shop.example.com', 'severity': 'warning', 'cluster': 'c2'})
random.shuffle(A)
def m(n, v, rx=False, eq=True): return {'name': n, 'value': v, 'isRegex': rx, 'isEqual': eq}
S = [
 {'id': 's-%04x' % random.randint(0, 65535), 'matchers': [m('alertname', 'HighLatency'), m('instance', sub, rx=True)], 'startsAt': iso(now - 1800), 'endsAt': iso(now + 48 * 3600), 'comment': sub + ' 교체 작업'},
 {'id': 's-%04x' % random.randint(0, 65535), 'matchers': [m('alertname', 'BackupFailed')], 'startsAt': iso(now - 6 * 3600), 'endsAt': iso(now - 2 * 3600), 'comment': 'NAS 펌웨어 갱신'},
 {'id': 's-%04x' % random.randint(0, 65535), 'matchers': [m('alertname', 'QueueBacklog')], 'startsAt': iso(now + 30 * 3600), 'endsAt': iso(now + 34 * 3600), 'comment': '야간 배치 이전'},
 {'id': 's-%04x' % random.randint(0, 65535), 'matchers': [m('alertname', 'HighCPU'), m('env', 'staging')], 'startsAt': iso(now - 3600), 'endsAt': iso(now + 48 * 3600), 'comment': '스테이징 부하 시험'},
 {'id': 's-%04x' % random.randint(0, 65535), 'matchers': [m('alertname', 'SlowQuery'), m('team', 'db', eq=False)], 'startsAt': iso(now - 3600), 'endsAt': iso(now + 48 * 3600), 'comment': 'db 팀 외에는 슬로 쿼리 알림 잠시 끔'},
]
random.shuffle(S)
json.dump(A, open('/srv/am/alerts.json', 'w'), indent=2)
json.dump(S, open('/srv/am/silences.json', 'w'), indent=2)
# 시각 경계(울리는 경보 endsAt ≥ +6h, 효력 있는 silence 끝 +48h, 아직 안 시작한 silence +30h)를 멀리 두어 몇 시간 동안 풀어도 정답이 바뀌지 않는다
# 정답 계산: 지금 firing(endsAt > now)인 경보 가운데 silence 에도, 억제에도 걸리지 않는 것
def t(s): return int(time.mktime(time.strptime(s, '%Y-%m-%dT%H:%M:%SZ'))) - time.timezone
def mm(x, l):
    v = l.get(x['name'], '')
    hit = re.fullmatch(x['value'], v) is not None if x['isRegex'] else v == x['value']
    return hit if x['isEqual'] else not hit
def rx(ms, l):
    for s in ms:
        k, op, v = re.fullmatch(r'(\w+)(=~|=)"(.*)"', s).groups()
        if (re.fullmatch(v, l.get(k, '')) is None) if op == '=~' else l.get(k, '') != v: return False
    return True
firing = [a['labels'] for a in A if t(a['endsAt']) > now]
rules = [(['alertname="NodeDown"'], ['severity=~"warning|info"'], ['instance']), (['alertname="ClusterMaintenance"'], ['severity="warning"'], ['cluster'])]
rows = []
for l in firing:
    if any(t(s['startsAt']) <= now < t(s['endsAt']) and all(mm(x, l) for x in s['matchers']) for s in S): continue
    if any(rx(tg, l) and any(rx(src, o) and o is not l and all(o.get(e, '') == l.get(e, '') for e in eq) for o in firing) for src, tg, eq in rules): continue
    rows.append([l['alertname'], l.get('instance', '-')])
json.dump({'rows': rows}, open('/var/tmp/.lab_answer.json', 'w'))
''').replace('python3 /var/tmp/.s.py', put('/var/tmp/.lab_am4.yml', AM4) + ' && python3 /var/tmp/.s.py')

NOTIFY_SOL = r'''python3 - <<'EOF'
import json, re, time
now = time.time()
def ts(s): return time.mktime(time.strptime(s, '%Y-%m-%dT%H:%M:%SZ')) - time.timezone
def hit(x, l):
    v = l.get(x['name'], '')                      # 없는 레이블은 빈 문자열
    ok = re.fullmatch(x['value'], v) is not None if x['isRegex'] else v == x['value']
    return ok if x['isEqual'] else not ok
firing = [a['labels'] for a in json.load(open('/srv/am/alerts.json')) if ts(a['endsAt']) > now]
sil = [s for s in json.load(open('/srv/am/silences.json')) if ts(s['startsAt']) <= now < ts(s['endsAt'])]
def inhibited(l):
    for o in firing:
        if o is l: continue
        if o['alertname'] == 'NodeDown' and l.get('severity') in ('warning', 'info') and o.get('instance', '') == l.get('instance', ''): return True
        if o['alertname'] == 'ClusterMaintenance' and l.get('severity') == 'warning' and o.get('cluster', '') == l.get('cluster', ''): return True
    return False
out = ['%s %s' % (l['alertname'], l.get('instance', '-')) for l in firing
       if not any(all(hit(x, l) for x in s['matchers']) for s in sil) and not inhibited(l)]
open('/tmp/notify.txt', 'w').write('\n'.join(out) + '\n')
EOF
cat /tmp/notify.txt
'''

# ---------- 6 exporter 줄이기
EXPORTER = r'''import argparse, json, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
p = argparse.ArgumentParser(description='shop exporter: 요청 기록을 Prometheus 메트릭으로 내보낸다')
p.add_argument('--listen', default='127.0.0.1:9300')
p.add_argument('--labels', default='route,code', help='요청 메트릭에 붙일 레이블(쉼표). 고를 수 있는 것: route, method, code, user_id. 지연 히스토그램은 이 가운데 code 를 뺀 레이블을 쓴다')
p.add_argument('--buckets', default='0.1,0.5,1', help='지연 히스토그램 버킷 경계(초, 쉼표)')
p.add_argument('--collect.cache-debug', dest='debug', action='store_true', help='캐시 항목마다 나이를 내보낸다(디버그용)')
a = p.parse_args()
LB = [x for x in a.labels.split(',') if x]
for x in LB:
    if x not in ('route', 'method', 'code', 'user_id'): p.error('모르는 레이블: ' + x)
BK = sorted(float(x) for x in a.buckets.split(',') if x)
REQ = [json.loads(l) for l in open('/srv/lab/data/requests.jsonl')]
CACHE = [json.loads(l) for l in open('/srv/lab/data/cache.jsonl')]
def fmt(v): return ('%g' % v)
def lab(d): return '{' + ','.join('%s="%s"' % kv for kv in d) + '}' if d else ''
def render():
    out = ['# HELP shop_http_requests_total HTTP requests handled.', '# TYPE shop_http_requests_total counter']
    c = {}
    for r in REQ:
        k = tuple((x, str(r[x])) for x in LB); c[k] = c.get(k, 0) + 1
    out += ['shop_http_requests_total%s %d' % (lab(k), v) for k, v in sorted(c.items())]
    out += ['# HELP shop_http_request_duration_seconds Time spent answering requests.', '# TYPE shop_http_request_duration_seconds histogram']
    hl = [x for x in LB if x != 'code']; h = {}
    for r in REQ:
        k = tuple((x, str(r[x])) for x in hl)
        s = h.setdefault(k, [[0] * len(BK), 0.0, 0])
        for i, b in enumerate(BK):
            if r['dur'] <= b: s[0][i] += 1
        s[1] += r['dur']; s[2] += 1
    for k, (bs, sm, n) in sorted(h.items()):
        for b, v in zip(BK, bs): out.append('shop_http_request_duration_seconds_bucket%s %d' % (lab(k + (('le', fmt(b)),)), v))
        out.append('shop_http_request_duration_seconds_bucket%s %d' % (lab(k + (('le', '+Inf'),)), n))
        out.append('shop_http_request_duration_seconds_sum%s %.3f' % (lab(k), sm))
        out.append('shop_http_request_duration_seconds_count%s %d' % (lab(k), n))
    if a.debug:
        out += ['# HELP shop_cache_entry_age_seconds Age of each cache entry.', '# TYPE shop_cache_entry_age_seconds gauge']
        out += ['shop_cache_entry_age_seconds{key="%s"} %d' % (e['key'], e['age']) for e in CACHE]
    out += ['# HELP shop_cache_entries Entries in the cache.', '# TYPE shop_cache_entries gauge', 'shop_cache_entries %d' % len(CACHE),
            '# HELP process_start_time_seconds Start time of the process.', '# TYPE process_start_time_seconds gauge', 'process_start_time_seconds 1797300000']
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
RUNEXP = r'''#!/bin/sh
# shop exporter 를 /etc/default/shop-exporter 의 ARGS 로 다시 띄운다
. /etc/default/shop-exporter
if [ -f /run/shop-exporter.pid ]; then
  pid=$(cat /run/shop-exporter.pid)
  if grep -q shop_exporter /proc/$pid/cmdline 2>/dev/null; then kill $pid; fi
  for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do kill -0 $pid 2>/dev/null || break; sleep 0.1; done
fi
setsid python3 /srv/lab/shop_exporter.py $ARGS </dev/null >/var/log/shop-exporter.log 2>&1 &
echo $! > /run/shop-exporter.pid
for i in $(seq 1 50); do
  curl -s -o /dev/null 127.0.0.1:9300/metrics && { echo "shop exporter 시작 (pid $(cat /run/shop-exporter.pid))"; exit 0; }
  kill -0 $(cat /run/shop-exporter.pid) 2>/dev/null || break
  sleep 0.1
done
echo "shop exporter 가 뜨지 않았습니다:"; cat /var/log/shop-exporter.log; exit 1
'''
S5 = setup(r'''import base64, json, os, random, subprocess, urllib.request
os.makedirs('/srv/lab/data')
open('/srv/lab/shop_exporter.py', 'w').write(base64.b64decode('EXPB64').decode())
open('/srv/lab/run-exporter.sh', 'w').write(base64.b64decode('RUNB64').decode()); os.chmod('/srv/lab/run-exporter.sh', 0o755)
routes = ['/api/items', '/api/cart', '/api/pay', '/api/search', '/api/login', '/api/orders']
users = ['u%04d' % random.randint(0, 9999) for i in range(60)]
REQ = []
for i in range(random.randint(2600, 3400)):
    r = random.choice(routes)
    REQ.append({'route': r, 'method': random.choice(['GET', 'GET', 'POST']), 'code': random.choice(['200'] * 12 + ['201', '400', '404', '500', '503']),
                'user_id': random.choice(users), 'dur': round(random.lognormvariate(-2.2, 0.9), 4)})
open('/srv/lab/data/requests.jsonl', 'w').write(''.join(json.dumps(r) + '\n' for r in REQ))
open('/srv/lab/data/cache.jsonl', 'w').write(''.join(json.dumps({'key': 'k%05d' % i, 'age': random.randint(1, 86400)}) + '\n' for i in random.sample(range(99999), random.randint(280, 360))))
BK = '0.005,0.01,0.025,0.05,0.075,0.1,0.15,0.2,0.25,0.3,0.4,0.5,0.75,1,1.5,2,2.5,5,7.5,10'
open('/etc/default/shop-exporter', 'w').write('# shop exporter 실행 인자. 바꾼 뒤 sh /srv/lab/run-exporter.sh 로 다시 띄운다\nARGS="--labels=route,method,code,user_id --buckets=%s --collect.cache-debug"\n' % BK)
req = {}
for r in REQ: req[r['route'] + ' ' + r['code']] = req.get(r['route'] + ' ' + r['code'], 0) + 1
slo = {}
for r in REQ:
    for b in ('0.1', '0.5', '1'):
        k = r['route'] + ' ' + b; slo.setdefault(k, 0)
        if r['dur'] <= float(b): slo[k] += 1
subprocess.run(['sh', '/srv/lab/run-exporter.sh'], check=True, stdout=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
text = urllib.request.urlopen('http://127.0.0.1:9300/metrics', timeout=10).read().decode()
before = len([l for l in text.splitlines() if l.strip() and not l.startswith('#')])
json.dump({'limit': 150, 'req': req, 'slo': slo, 'before': before}, open('/var/tmp/.lab_answer.json', 'w'))
'''.replace('EXPB64', base64.b64encode(EXPORTER.encode()).decode()).replace('RUNB64', base64.b64encode(RUNEXP.encode()).decode()))


b = SetBuilder(1462, 'Prometheus 운영 손연습 3: 서비스 목록으로 file_sd 만들기, relabel 결과 맞히기, 녹화 규칙 이름 짓기, continue 로 알림 경로 짜기, silence·억제 뒤 나가는 알림, exporter 시계열 줄이기',
               'Prometheus 를 운영하며 손으로 자주 하는 일을 해 봅니다. 서비스 목록에서 대상 파일(file_sd)을 만들어 진짜 exporter 들을 긁히게 하고, relabel 규칙이 어떤 대상을 남기고 어떤 레이블을 만드는지 직접 맞히고, 녹화 규칙 이름을 약속대로 바꾸고, '
               'Alertmanager 라우팅 트리를 continue 로 짜고, silence 와 억제가 겹칠 때 실제로 사람에게 가는 알림을 가려내고, exporter 의 실행 인자를 바꿔 /metrics 시계열 수를 한도 안으로 줄입니다. '
               'Prometheus·Alertmanager 는 이 환경에 없어서 같은 규칙으로 직접 계산하거나 curl 로 확인합니다.',
               'linux', '관측', 145, 1462, '🧭',
               [{"title": "file_sd_config", "url": "https://prometheus.io/docs/prometheus/latest/configuration/configuration/#file_sd_config"},
                {"title": "relabel_config", "url": "https://prometheus.io/docs/prometheus/latest/configuration/configuration/#relabel_config"},
                {"title": "Alertmanager route·inhibit_rule", "url": "https://prometheus.io/docs/alerting/latest/configuration/"},
                {"title": "Prometheus 계측 모범 사례(레이블과 카디널리티)", "url": "https://prometheus.io/docs/practices/instrumentation/#use-labels"}], 1462)
b.use_case = '대상이 늘고 바뀌는 Prometheus 를 맡았을 때, 대상 목록·relabel·알림 경로·exporter 크기를 설정만 보고 결과를 예측하고 직접 고칠 수 있어요.'

# 1
b.nt('서비스 목록으로 file_sd 대상 파일 만들기',
     'Prometheus 의 job `services` 는 `/etc/prometheus/prometheus.yml` 에서 보듯 `file_sd_configs` 로 **`/etc/prometheus/file_sd/*.json` 파일들**에서 대상을 읽습니다. '
     '서비스 목록은 CMDB 에서 내보낸 `/srv/lab/services.csv` 입니다.\n\n'
     '`/etc/prometheus/file_sd/services.json` 을 만들어 job `services` 의 대상이 **목록에서 `enabled` 가 `yes` 인 서버와 정확히 같게** 하세요.\n\n'
     '- 형식: `[{"targets": ["호스트:포트", ...], "labels": {"이름": "값", ...}}, ...]` (묶음 하나에 같은 레이블을 받는 대상 여러 개)\n'
     '- 대상마다 레이블 `env`, `team` 을 목록의 값으로 붙입니다.\n'
     '- 메트릭 경로가 `/metrics` 가 아닌 서버는 그 경로에서 긁혀야 합니다. 대상 레이블 `__metrics_path__` 를 주면 그 대상만 경로가 바뀝니다.\n\n'
     '`mini-scrape` 를 실행하면 지금 파일들로 대상마다 한 번 긁어 `up` 을 보여 줍니다. 채점도 같은 폴더의 모든 `.json` 을 읽습니다.',
     'csv 의 첫 줄은 주석입니다. `#` 로 시작하는 줄을 빼고 읽으세요. 폴더에 원래 있던 파일도 같은 job 의 대상이 됩니다.',
     FSD_SOL + "\n"
     "# file_sd 는 파일이 바뀌면 Prometheus 가 알아채 다시 읽는다(재시작·reload 없음). 반쯤 쓴 파일을 읽지 않게 임시 파일에 쓰고 mv 로 바꿔치기한다.\n"
     "# JSON 이 하나라도 틀리면 그 파일의 대상이 통째로 빠지고, 내린 서버를 담은 옛 파일이 남아 있으면 up=0 이 계속 울린다",
     S1,
     [chk('services.json 이 있다', '[ -s /etc/prometheus/file_sd/services.json ]'),
      chk('대상과 env·team 이 켜진 서버 목록과 같다', run('fsd', 'set')),
      chk('모든 대상이 제 경로에서 긁힌다', run('fsd', 'up'))])

# 2
b.nt('relabel 규칙이 남기는 대상과 만드는 레이블 맞히기',
     '`/srv/prom/prometheus.yml` 의 job `k8s-pods` 는 Kubernetes 에서 찾은 Pod 마다 `relabel_configs` 를 위에서부터 차례로 적용해 긁을 대상을 정합니다. '
     '쿠버네티스가 알려 준 Pod 들(relabel 전 레이블)은 `/srv/prom/discovered.json` 에 있습니다.\n\n'
     'relabel 이 끝난 뒤 **남는 대상마다** 한 줄씩 `instance deployment` 를 `/tmp/targets.txt` 에 쓰세요. '
     '`instance` 는 마지막 `__address__` 값이고, `deployment` 레이블이 생기지 않은 대상은 `-` 로 씁니다. 순서는 상관없습니다.\n\n'
     'relabel 규칙의 뜻:\n'
     '- `source_labels` 의 값들을 `;` 로 이어 붙인 문자열에 `regex` 를 맞춥니다. 없는 레이블은 빈 문자열입니다.\n'
     '- `keep` 은 맞지 않으면, `drop` 은 맞으면 대상을 버립니다.\n'
     '- `action` 이 없으면 `replace` 입니다. 맞으면 `target_label` 에 `replacement`(기본 `$1`)를 넣고, 맞지 않으면 아무것도 바꾸지 않습니다.',
     'Prometheus 의 relabel 정규식은 **값 전체**와 맞아야 합니다(앞뒤에 `^`·`$` 가 붙은 것처럼). 대소문자도 구분합니다. python 의 `re.fullmatch` 가 같은 방식입니다.',
     RELABEL_SOL + "\n"
     "# 'prod-test' 는 test-.* 와 전체가 맞지 않아 남고, 'True' 는 \"true\" 와 달라 버려진다. 포트 주석이 없으면 '주소;' 가 \\d+ 를 못 채워 주소가 그대로다.\n"
     "# StatefulSet Pod(redis-0)는 해시 두 토막이 없어 deployment 가 생기지 않는다. 그런데 DaemonSet Pod node-exporter-xxxxx 는 'node'+'-exporter'(8자)+'-xxxxx' 로\n"
     "# 정규식에 맞아 deployment=node 로 잘못 뽑힌다. 정규식이 느슨하면 이렇게 엉뚱한 값이 생긴다. 실제 결과는 Prometheus 의 /targets 화면(Discovered labels)에서 본다",
     S2,
     [chk('/tmp/targets.txt 를 썼다', '[ -s /tmp/targets.txt ]'),
      chk('남는 대상과 deployment 값이 맞다', run('rows', '/tmp/targets.txt'))])

# 3
b.nt('녹화 규칙 이름을 level:metric:operations 로 바꾸고 쓰는 곳까지 고치기',
     '`/srv/prom/rules/shop-recording.yml` 의 녹화 규칙 다섯 개가 사람마다 제멋대로 이름을 지어 무엇을 계산한 값인지 이름만 봐서는 알 수 없습니다. '
     'Prometheus 의 이름 규칙 **`레벨:메트릭:연산`** 으로 이름을 바꾸세요.\n\n'
     '- **레벨**: 결과에 남는 레이블, 곧 `by (...)` 안의 레이블을 적힌 순서대로 `_` 로 잇습니다. 예: `by (job, route)` → `job_route`\n'
     '- **메트릭**: 원래 메트릭 이름. `rate` 를 썼으면 끝의 `_total` 을 뗍니다. 히스토그램의 `_sum ÷ _count` 로 평균을 냈으면 `_sum`·`_count` 를 뗀 이름입니다. 두 메트릭을 나눴으면 `분자_per_분모` 입니다.\n'
     '- **연산**: `rate` 는 창을 붙여 `rate5m`·`rate1h`. 나눈 비율은 앞에 `ratio_`, `avg by` 로 모았으면 앞에 `avg_` 를 붙입니다. `_sum ÷ _count` 평균은 `mean5m` 입니다.\n\n'
     '예: `sum by (instance) (rate(node_network_receive_bytes_total[5m]))` → `instance:node_network_receive_bytes:rate5m`\n\n'
     '옛 이름은 알림 규칙 `/srv/prom/rules/shop-alerts.yml` 과 대시보드 `/srv/grafana/shop-overview.json` 도 씁니다. 그곳도 새 이름으로 바꾸고, 식(`expr`)의 나머지 부분은 그대로 둡니다.',
     '옛 이름 가운데 하나는 다른 메트릭 이름의 앞부분이기도 합니다. 글자만 바꾸면 그 메트릭까지 망가집니다. `sed -E` 의 `\\b` 는 단어 경계입니다.',
     REC_SOL + "\n"
     "# 이름만 보고 '무엇을 어떤 레이블로 몇 분 창으로 계산했는지' 알 수 있어야 대시보드·알림을 쓰는 사람이 원본 식을 찾아보지 않는다. 콜론(:)은 녹화 규칙 이름에만 쓰는 약속이다.\n"
     "# shop_rps 를 \\b 없이 바꾸면 shop_rps_limit 까지 바뀐다. 이름을 바꾸면 옛 시계열은 더 이상 쌓이지 않으니, 실제로는 옛 이름과 새 이름을 함께 두었다가 쓰는 곳을 다 옮긴 뒤 옛 규칙을 지운다",
     S_REC,
     [chk('녹화 규칙의 식은 그대로이고 이름이 규칙에 맞다', run('rec', 'rules')),
      chk('알림 규칙이 새 이름을 쓴다', run('rec', 'alerts')),
      chk('대시보드 패널이 새 이름을 쓴다', run('rec', 'dash'))])

# 4
b.nt('continue 로 알림 경로 짜기',
     '`/srv/am/alertmanager.yml` 의 `route` 를 고쳐 경보가 아래 규칙대로 수신자에게 가게 하세요.\n\n'
     '1. `env="staging"` 경보는 수신자 `null`(아무 데도 보내지 않음) **하나로만** 갑니다. 등급·팀과 상관없습니다.\n'
     '2. 그 밖의 경보 가운데 `severity="critical"` 은 `oncall-pager` 가 받습니다.\n'
     '3. 그 밖의 경보 가운데 `team="db"` 는 등급과 상관없이 `db-slack` 이 받습니다. critical 이면 `oncall-pager` 와 **둘 다** 받습니다.\n'
     '4. 그 밖의 경보 가운데 `team` 이 `web` 이나 `api` 이고 critical 이 **아닌** 것은 `web-slack` 이 받습니다.\n'
     '5. 2~4 어디에도 들지 않으면 `default-mail` 이 받습니다.\n\n'
     '`receivers` 목록과 맨 위 route 의 `receiver`·`group_by` 는 그대로 둡니다. 채점은 여러 레이블 조합의 경보를 고친 라우팅 트리에 흘려 보고 수신자 목록을 비교합니다.',
     '자식 route 는 위에서부터 보고, 처음 맞는 자식에서 멈춥니다. `continue: true` 인 자식은 맞아도 다음 형제를 계속 봅니다. '
     '맞는 자식이 하나라도 있으면 부모의 receiver 는 쓰이지 않습니다. YAML 에서 따옴표 없는 `null` 은 문자열이 아닙니다.',
     "cp /srv/am/alertmanager.yml /srv/am/alertmanager.yml.bak\n"
     "python3 - <<'EOF'\n"
     "t = open('/srv/am/alertmanager.yml').read()\n"
     "s, e = t.index('route:'), t.index('receivers:')\n"
     "open('/srv/am/alertmanager.yml', 'w').write(t[:s] + '''" + AM3_ROUTE + "\n''' + t[e:])\n"
     "EOF\n"
     "cat /srv/am/alertmanager.yml\n\n"
     "# staging 을 맨 앞에서 잡아야 뒤의 critical·db 경로로 새지 않는다. critical 에 continue 를 달아야 db 경보가 db-slack 까지 내려간다.\n"
     "# receiver: null 은 YAML 의 빈 값이라 부모의 default-mail 을 물려받는다. 'null' 처럼 따옴표로 문자열을 만든다. 진짜 환경에서는 amtool config routes test 로 확인한다",
     S3,
     [chk('receivers 와 맨 위 receiver·group_by 를 그대로 두었다', run('route', 'keep')),
      chk('모든 레이블 조합에서 수신자가 규칙과 같다', run('route', 'tree'))])

# 5
b.nt('silence 와 억제를 지나 실제로 나가는 알림 가려내기',
     '지금 Alertmanager 에 들어와 있는 경보는 `/srv/am/alerts.json`, 등록된 silence 는 `/srv/am/silences.json`, 억제 규칙은 `/srv/am/alertmanager.yml` 의 `inhibit_rules` 에 있습니다. '
     '모든 시각은 UTC 이고, **지금**은 이 터미널의 `date -u` 입니다.\n\n'
     '**지금 사람에게 알림이 나가는 경보**만 골라 한 줄에 하나씩 `alertname instance` 로 `/tmp/notify.txt` 에 쓰세요. `instance` 레이블이 없는 경보는 `-` 로 씁니다.\n\n'
     '- `endsAt` 이 지난 경보는 이미 해결된 경보입니다. 알림 대상도 아니고, 다른 경보를 억제하지도 않습니다. 울리는 경보의 `endsAt` 은 미래 시각입니다(Alertmanager 가 계속 늦춰 줍니다).\n'
     '- silence 는 `startsAt` ≤ 지금 < `endsAt` 일 때만 효력이 있고, 매처가 **모두** 맞는 경보를 막습니다. `isRegex` 는 정규식 매처, `isEqual: false` 는 같지 **않을** 때 맞는 매처입니다.\n'
     '- 억제는 `source_matchers` 에 맞는 경보가 울리는 동안 `target_matchers` 에 맞는 경보를 막습니다. 단, `equal` 에 적힌 레이블 값이 두 경보에서 같아야 합니다.',
     '정규식 매처는 값 전체와 맞아야 합니다. `equal` 의 레이블이 두 경보 모두에 없으면 둘 다 빈 값이라 같은 것으로 칩니다.',
     NOTIFY_SOL + "\n"
     "# instance=~\"web-1\" 은 web-1 만 막고 web-1x 는 막지 않는다. 기한이 지났거나 아직 시작하지 않은 silence 는 아무것도 막지 않는다.\n"
     "# 해결된 NodeDown 은 그 서버의 DiskFull 을 막지 못한다. cluster 레이블이 없는 ClusterMaintenance 는 cluster 가 없는 warning 을 모두 막는다(실수로 레이블을 빠뜨린 경보가 엉뚱한 알림을 삼킨다).\n"
     "# 근거: Alertmanager 문서 inhibit_rule(https://prometheus.io/docs/alerting/latest/configuration/#inhibit_rule)에 '없는 레이블과 빈 값은 같다. equal 의 레이블이 양쪽 경보에 모두 없으면 억제가 적용된다'고 적혀 있다",
     S4,
     [chk('/tmp/notify.txt 를 썼다', '[ -s /tmp/notify.txt ]'),
      chk('알림이 나가는 경보 목록이 맞다', run('rows', '/tmp/notify.txt'))])

# 6
b.nt('exporter 의 레이블·버킷을 줄여 시계열 수 한도 맞추기',
     '`127.0.0.1:9300/metrics` 의 shop exporter 가 내는 샘플이 너무 많아 Prometheus 의 `sample_limit: 150` 에 걸려 긁기가 통째로 실패합니다. '
     'exporter 의 실행 인자는 `/etc/default/shop-exporter` 의 `ARGS` 에 있고, 고친 뒤 `sh /srv/lab/run-exporter.sh` 로 다시 띄웁니다. 인자 설명은 `python3 /srv/lab/shop_exporter.py --help` 에 있습니다.\n\n'
     '1. 고치기 **전** 샘플 줄 수(`#` 로 시작하지 않는 줄)를 세어 두세요.\n'
     '2. 샘플 줄이 **150 개 이하**가 되게 `ARGS` 를 고치고 exporter 를 다시 띄우세요. 단, 다음은 남아야 합니다.\n'
     '   - `shop_http_requests_total` 의 `route`·`code` 레이블(오류율 대시보드가 씁니다). `user_id` 레이블은 어디에도 없어야 합니다.\n'
     '   - 지연 히스토그램의 `route` 레이블과 SLO 경계 버킷 `0.1`, `0.5`, `1`(초).\n'
     '3. `/tmp/series.txt` 에 `고치기전줄수 지금줄수` 를 한 줄로 쓰세요.',
     '레이블 하나를 뺄 때마다 시계열 수가 그 레이블 값의 가짓수만큼 나뉘어 줄어듭니다. 히스토그램 하나는 레이블 조합마다 (버킷 수 + `+Inf` + `_sum` + `_count`) 줄을 냅니다.',
     "N0=$(curl -s 127.0.0.1:9300/metrics | grep -vc '^#')\n"
     "curl -s 127.0.0.1:9300/metrics | grep -v '^#' | sed 's/{.*//' | sort | uniq -c | sort -rn | head\n"
     "sed -i 's/^ARGS=.*/ARGS=\"--labels=route,code --buckets=0.05,0.1,0.25,0.5,1,2.5\"/' /etc/default/shop-exporter\n"
     "sh /srv/lab/run-exporter.sh\n"
     "N1=$(curl -s 127.0.0.1:9300/metrics | grep -vc '^#')\n"
     "echo \"$N0 $N1\" > /tmp/series.txt; cat /tmp/series.txt\n\n"
     "# user_id 처럼 값이 끝없이 늘어나는 레이블이 가장 크고, 히스토그램은 버킷 수만큼 곱해진다. 디버그용 항목별 메트릭은 운영 긁기에서 끈다.\n"
     "# metric_relabel 로 버리는 것보다 exporter 에서 덜 만드는 편이 exporter·네트워크·Prometheus 모두 싸다. 버킷은 SLO·알림 경계를 꼭 남긴다",
     S5,
     [chk('다시 띄운 exporter 의 샘플 줄이 한도 안이다', run('exp', 'size')),
      chk('user_id 레이블이 없다', run('exp', 'nouser')),
      chk('route·code 별 요청 수와 SLO 경계 버킷이 그대로다', run('exp', 'req')),
      chk('고치기 전과 지금 샘플 줄 수를 맞게 적었다', run('exp', 'count'))])

b.choice('file_sd 파일을 고친 뒤',
         'job 하나가 `file_sd_configs` 로 `/etc/prometheus/file_sd/*.json` 을 읽고 있습니다. 새 서버를 `web.json` 에 더했습니다. 이 대상이 긁히기 시작하려면 무엇이 필요할까요?',
         'file_sd 가 파일을 언제 다시 읽는지 떠올려 보세요.',
         ['할 일 없다. 바뀐 파일을 Prometheus 가 알아채 다시 읽고, refresh_interval 마다도 읽는다',
          'prometheus.yml 의 files 목록에 web.json 이름을 한 번 더 적고 설정을 reload 해야 새 대상이 생긴다',
          'Prometheus 를 재시작해야 한다. file_sd 는 시작할 때 한 번만 읽고 reload 로는 다시 읽지 않는다',
          '대상 파일을 고친 뒤 promtool check config 를 돌려야 Prometheus 가 그 파일을 다시 읽어 들인다'], 0,
         'file_sd 는 지정한 파일(glob)을 감시해 바뀌면 바로 다시 읽고, 감시를 놓칠 때를 대비해 `refresh_interval`(기본 5분)마다도 다시 읽습니다. 그래서 대상 추가·삭제에 재시작이나 reload 가 필요 없고, '
         'CMDB·배포 도구가 파일만 바꾸면 됩니다. glob 에 이미 걸리는 새 파일도 같습니다. `promtool check config` 는 설정 파일을 검사할 뿐 실행 중인 Prometheus 에 영향을 주지 않습니다.')

b.fill('relabel_configs 와 metric_relabel_configs',
       '두 relabel 설정이 언제 무엇에 적용되는지입니다. 빈칸을 고르세요.',
       '`__meta_` 레이블은 서비스 찾기가 붙여 주는 레이블입니다.',
       '`relabel_configs` 는 {0} 에 적용되어 `__meta_` 레이블을 쓸 수 있고, `metric_relabel_configs` 는 {1} 에 적용된다.',
       ['긁기 전 대상', '긁어 온 시계열을 저장하기 전', '알림을 보내기 전 경보', '쿼리 결과를 화면에 그리기 전'], [0, 1],
       '`relabel_configs` 는 서비스 찾기가 돌려준 대상에 적용되어 어떤 대상을 긁을지, 주소·경로·대상 레이블을 무엇으로 할지 정합니다. 이 단계가 끝나면 `__` 로 시작하는 레이블은 사라집니다. '
       '`metric_relabel_configs` 는 긁어 온 시계열마다 저장 직전에 적용되어 메트릭·레이블을 버리거나 바꿉니다(긁기 비용은 그대로). 경보 레이블을 바꾸는 것은 `alert_relabel_configs` 입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /srv/lab/services.csv
cat /etc/prometheus/prometheus.yml; cat /etc/prometheus/file_sd/legacy.json

# enabled 가 yes 인 서버만, env·team·경로가 같은 것끼리 한 묶음으로 적는다
cat > /etc/prometheus/file_sd/services.json.tmp <<'EOF'
[
  {"targets": ["auth-2.lab:9137"], "labels": {"env": "prod", "team": "platform"}},
  {"targets": ["search-2.lab:9119"], "labels": {"env": "prod", "team": "search", "__metrics_path__": "/admin/metrics"}},
  {"targets": ["search-1.lab:9122"], "labels": {"env": "staging", "team": "search", "__metrics_path__": "/admin/metrics"}},
  {"targets": ["stock-sync-2.lab:9125", "order-api-1.lab:9117", "stock-sync-1.lab:9177"], "labels": {"env": "prod", "team": "order"}},
  {"targets": ["cart-1.lab:9189"], "labels": {"env": "prod", "team": "order", "__metrics_path__": "/admin/metrics"}}
]
EOF
mv /etc/prometheus/file_sd/services.json.tmp /etc/prometheus/file_sd/services.json

# 목록에 없는 옛 서버가 든 파일도 *.json 이라 함께 읽힌다. 지운다
rm /etc/prometheus/file_sd/legacy.json
mini-scrape

# file_sd 는 파일이 바뀌면 Prometheus 가 알아채 다시 읽는다(재시작·reload 없음). 반쯤 쓴 파일을 읽지 않게 임시 파일에 쓰고 mv 로 바꿔치기한다.
# JSON 이 하나라도 틀리면 그 파일의 대상이 통째로 빠지고, 내린 서버를 담은 옛 파일이 남아 있으면 up=0 이 계속 울린다''',
    2: EX + '''cat /srv/prom/prometheus.yml
grep -E 'address|namespace|pod_name|scrape|io_port|}' /srv/prom/discovered.json

# Pod 마다 규칙을 위에서부터 따라간다. 정규식은 값 전체와 맞아야 한다
# (1) scrape 주석이 정확히 true 인 것만 남는다. 없거나 false, True 면 버린다
# (2) 네임스페이스가 sandbox 이거나 test- 로 시작하면 버린다. prod-test, sandbox-2 는 맞지 않아 남는다
# (3) port 주석이 있으면 주소의 포트를 그 값으로 바꾼다
# (4) 이름 끝이 -8~10자-5자 이면 그 앞이 deployment 다. redis-2 같은 이름은 맞지 않으니 - 로 적는다
cat > /tmp/targets.txt <<'EOF'
10.42.3.101:9121 -
10.42.7.232:9464 search
10.42.2.201:9187 image-resizer
10.42.5.110:9095 cart-v2
10.42.3.185:8080 auth
10.42.3.203:9100 node
10.42.3.147:3000 web
EOF

# 'prod-test' 는 test-.* 와 전체가 맞지 않아 남고, 'True' 는 "true" 와 달라 버려진다. 포트 주석이 없으면 '주소;' 가 \\d+ 를 못 채워 주소가 그대로다.
# StatefulSet Pod(redis-0)는 해시 두 토막이 없어 deployment 가 생기지 않는다. 그런데 DaemonSet Pod node-exporter-xxxxx 는 'node'+'-exporter'(8자)+'-xxxxx' 로
# 정규식에 맞아 deployment=node 로 잘못 뽑힌다. 정규식이 느슨하면 이렇게 엉뚱한 값이 생긴다. 실제 결과는 Prometheus 의 /targets 화면(Discovered labels)에서 본다''',
    4: '''# 위에서부터 처음 맞는 경로로 간다. staging 은 맨 앞에서 끝낸다.
# critical 뒤에 continue 를 달아야 db 경보가 다음 경로도 본다. critical 이 아닌 web, api 만 web-slack 으로 보낸다
```edit /srv/am/alertmanager.yml
   routes:
-    - matchers: ['team="db"']
-      receiver: db-slack
+    - matchers: ['env="staging"']
+      receiver: 'null'
     - matchers: ['severity="critical"']
       receiver: oncall-pager
-    - matchers: ['team=~"web|api"']
+      continue: true
+    - matchers: ['team="db"']
+      receiver: db-slack
+    - matchers: ['team=~"web|api"', 'severity!="critical"']
       receiver: web-slack
```

# staging 을 맨 앞에서 잡아야 뒤의 critical·db 경로로 새지 않는다. critical 에 continue 를 달아야 db 경보가 db-slack 까지 내려간다.
# receiver: null 은 YAML 의 빈 값이라 부모의 default-mail 을 물려받는다. 'null' 처럼 따옴표로 문자열을 만든다. 진짜 환경에서는 amtool config routes test 로 확인한다''',
    5: EX + '''date -u
cat /srv/am/alerts.json
cat /srv/am/silences.json
grep -A20 inhibit_rules /srv/am/alertmanager.yml

# 경보마다 셋을 차례로 본다: 이미 끝났나, 지금 효력이 있는 silence 가 막나, 억제 규칙이 막나. 빠지는 것은 이렇다
# HighLatency web-1: silence s-8a30 가 막는다
# SlowQuery web-2: silence s-539c 가 막는다
# CertExpiring api.example.com: ClusterMaintenance 와 cluster 가 같아(둘 다 없어도 같다) 억제된다
# HighCPU web-2: silence s-c1db 가 막는다
# DiskFull db-1: 같은 서버의 NodeDown 이 울리고 있어 억제된다
# NodeDown web-6: endsAt 이 지났다(해결됨)

cat > /tmp/notify.txt <<'EOF'
QueueBacklog web-2
BackupFailed nas-2
HighCPU db-1
DiskFull web-6
NodeDown db-1
SlowQuery db-1
CertExpiring shop.example.com
HighLatency web-11
ClusterMaintenance -
EOF

# instance=~"web-1" 은 web-1 만 막고 web-1x 는 막지 않는다. 기한이 지났거나 아직 시작하지 않은 silence 는 아무것도 막지 않는다.
# 해결된 NodeDown 은 그 서버의 DiskFull 을 막지 못한다. cluster 레이블이 없는 ClusterMaintenance 는 cluster 가 없는 warning 을 모두 막는다(실수로 레이블을 빠뜨린 경보가 엉뚱한 알림을 삼킨다).
# 근거: Alertmanager 문서 inhibit_rule(https://prometheus.io/docs/alerting/latest/configuration/#inhibit_rule)에 '없는 레이블과 빈 값은 같다. equal 의 레이블이 양쪽 경보에 모두 없으면 억제가 적용된다'고 적혀 있다''',
    6: '''# 고치기 전 줄 수를 세고, 어느 메트릭이 많은지 본다
curl -s 127.0.0.1:9300/metrics | grep -vc '^#' > /tmp/before.txt; cat /tmp/before.txt
curl -s 127.0.0.1:9300/metrics | grep -v '^#' | cut -d'{' -f1 | sort | uniq -c | sort -rn | head
python3 /srv/lab/shop_exporter.py --help

# 끝없이 느는 user_id 와 쓰지 않는 method, 디버그 항목을 빼고, 버킷은 SLO 경계를 남기고 줄인다
```edit /etc/default/shop-exporter
-ARGS="--labels=route,method,code,user_id --buckets=0.005,0.01,0.025,0.05,0.075,0.1,0.15,0.2,0.25,0.3,0.4,0.5,0.75,1,1.5,2,2.5,5,7.5,10 --collect.cache-debug"
+ARGS="--labels=route,code --buckets=0.05,0.1,0.25,0.5,1,2.5"
```

sh /srv/lab/run-exporter.sh
echo "$(cat /tmp/before.txt) $(curl -s 127.0.0.1:9300/metrics | grep -vc '^#')" > /tmp/series.txt
cat /tmp/series.txt

# user_id 처럼 값이 끝없이 늘어나는 레이블이 가장 크고, 히스토그램은 버킷 수만큼 곱해진다. 디버그용 항목별 메트릭은 운영 긁기에서 끈다.
# metric_relabel 로 버리는 것보다 exporter 에서 덜 만드는 편이 exporter·네트워크·Prometheus 모두 싸다. 버킷은 SLO·알림 경계를 꼭 남긴다''',
})

if __name__ == '__main__':
    preview(b)
