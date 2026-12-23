import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1216: 관측 단원 145(Prometheus 운영) 실습 — 88 뒤(단원 끝)에 둔다.
# 근거: 2026-12-15 관측 분야 실습 비율 29%. 백로그 gap_middleware.md P1(exporter·용량: node_exporter 지표, 보존·TSDB 디스크, 카디널리티),
#   3차 후보 "Prometheus 설정 (2): metric_relabel 로 지표 버리기, 보존(time·size)", L1(로그 수집 파이프라인 설정 읽고 고치기).
# 샌드박스 linux: Prometheus·Promtail 은 이미지에 없다. 실제 설정 파일 형식(YAML)·명령행 인자·/metrics 텍스트를 흉내 낸 파일을 읽고 고친다.
#   채점은 setup 이 두는 작은 YAML 읽개(/var/tmp/.lab_yaml.py, PyYAML 이 없어서)로 설정을 읽고, 규칙을 실제로 적용해 본다:
#   metric_relabel 은 저장된 시계열에 relabel 을 돌려 보고, Promtail 경로는 진짜 로그 파일에 glob 을 돌려 본다.
# 비교한 세트: 90(PromQL·LogQL 빈칸, 메트릭 합산, user_id 카디널리티 세기), 103(알림 규칙·for·up·p95 버킷·라우팅), 104(scrape 포트·레이블 오타·promtool),
#   1052(HAProxy /metrics 의 rate 를 손으로), 74(federation·recording rule·remote_write·Vector 개념 퀴즈), 88(scrape job 추가·Kafka 보관 기간).
#   겹치지 않게: metric_relabel_configs 로 비싼 메트릭 버리기, 대시보드에서 반복되는 식을 녹화 규칙으로(이름 규칙과 rule_files), 디스크에 맞춘 retention.time·size,
#   node_exporter 의 CPU 사용률 식, Promtail 의 __path__·positions 를 고친다.
# 값은 실행마다 무작위이고 정답과 원본 사본은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다). 채점은 dash 에서 python3 로 돈다.


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


# 실습 채점용 작은 YAML 읽개. 1217 도 이것을 쓴다(from set1216 import YAML_PY).
YAML_PY = r"""
# 작은 YAML 읽개 (실습 채점용). Prometheus·Alertmanager·Promtail 설정에 쓰는 만큼만: 블록 매핑·목록, [a, b] 목록, {} , 따옴표 문자열, 주석.
import re
class YErr(Exception): pass
def _strip_comment(s):
    q = None; i = 0
    while i < len(s):
        c = s[i]
        if q:
            if q == '"' and c == '\\': i += 2; continue
            if c == q:
                if q == "'" and i + 1 < len(s) and s[i+1] == "'": i += 2; continue
                q = None
        elif c in '\'"' and (i == 0 or s[i-1] in ' \t[{,:-'): q = c
        elif c == '#' and (i == 0 or s[i-1] in ' \t'): return s[:i].rstrip()
        i += 1
    if q: raise YErr('따옴표가 닫히지 않았습니다: ' + s)
    return s.rstrip()
def _dq(body):
    out = []; i = 0
    while i < len(body):
        c = body[i]
        if c == '\\':
            if i + 1 >= len(body): raise YErr('잘못된 이스케이프')
            n = body[i+1]; m = {'\\': '\\', '"': '"', 'n': '\n', 't': '\t', '/': '/'}
            if n not in m: raise YErr('큰따옴표 안의 \\' + n + ' 는 YAML 이 받지 않는 이스케이프입니다')
            out.append(m[n]); i += 2
        else: out.append(c); i += 1
    return ''.join(out)
def _split_flow(s):
    parts, cur, q, depth = [], '', None, 0
    for c in s:
        if q:
            cur += c
            if c == q: q = None
        elif c in '\'"': q = c; cur += c
        elif c in '[{': depth += 1; cur += c
        elif c in ']}': depth -= 1; cur += c
        elif c == ',' and depth == 0: parts.append(cur.strip()); cur = ''
        else: cur += c
    if cur.strip(): parts.append(cur.strip())
    return parts
def scalar(s):
    s = s.strip()
    if s == '': return None
    if s[0] == "'":
        if not s.endswith("'") or len(s) < 2: raise YErr('작은따옴표가 닫히지 않았습니다: ' + s)
        return s[1:-1].replace("''", "'")
    if s[0] == '"':
        if not s.endswith('"') or len(s) < 2: raise YErr('큰따옴표가 닫히지 않았습니다: ' + s)
        return _dq(s[1:-1])
    if s[0] == '[':
        if not s.endswith(']'): raise YErr('[ 가 닫히지 않았습니다: ' + s)
        return [scalar(p) for p in _split_flow(s[1:-1])]
    if s[0] == '{':
        if not s.endswith('}'): raise YErr('{ 가 닫히지 않았습니다: ' + s)
        d = {}
        for p in _split_flow(s[1:-1]):
            k, v = _kv(p)
            if k is None: raise YErr('잘못된 매핑: ' + s)
            d[k] = scalar(v)
        return d
    if s in ('true', 'True'): return True
    if s in ('false', 'False'): return False
    if s in ('null', '~'): return None
    if re.fullmatch(r'-?[0-9]+', s): return int(s)
    if re.fullmatch(r'-?[0-9]+\.[0-9]+', s): return float(s)
    return s
def _kv(t):
    m = re.match(r'''^("(?:[^"\\]|\\.)*"|'(?:[^']|'')*'|[^'"\s][^:]*?)\s*:(?:\s+(.*))?$''', t)
    if not m: return None, None
    k = m.group(1)
    if k[0] in '\'"': k = scalar(k)
    return k, (m.group(2) or '')
def load(text):
    lines = []
    for raw in text.split('\n'):
        if '\t' in raw[:len(raw) - len(raw.lstrip())]: raise YErr('들여쓰기에 탭이 있습니다')
        s = _strip_comment(raw)
        if s.strip() in ('', '---'): continue
        lines.append([len(s) - len(s.lstrip(' ')), s.strip()])
    if not lines: return None
    v, i = _block(lines, 0, lines[0][0])
    if i != len(lines): raise YErr('들여쓰기가 맞지 않는 줄: ' + lines[i][1])
    return v
def _isseq(t): return t == '-' or t.startswith('- ')
def _block(L, i, ind):
    if _isseq(L[i][1]): return _seq(L, i, ind)
    return _map(L, i, ind)
def _seq(L, i, ind):
    out = []
    while i < len(L) and L[i][0] == ind and _isseq(L[i][1]):
        rest = L[i][1][1:].lstrip()
        if rest == '':
            i += 1
            if i < len(L) and L[i][0] > ind: v, i = _block(L, i, L[i][0])
            else: v = None
            out.append(v)
        elif _isseq(rest) or (_kv(rest)[0] is not None and not rest.startswith(('[', '{', '"', "'")) ) or re.match(r'''^("[^"]*"|'[^']*')\s*:''', rest):
            L[i] = [ind + (len(L[i][1]) - len(rest)), rest]
            v, i = _block(L, i, L[i][0]); out.append(v)
        else:
            out.append(scalar(rest)); i += 1
    return out, i
def _map(L, i, ind):
    out = {}
    while i < len(L) and L[i][0] == ind and not _isseq(L[i][1]):
        k, v = _kv(L[i][1])
        if k is None: raise YErr('키: 값 모양이 아닌 줄: ' + L[i][1])
        if k in out: raise YErr('같은 키가 두 번 있습니다: ' + str(k))
        i += 1
        if v.strip() in ('|', '>', '|-', '>-'): raise YErr('여러 줄 문자열(|, >)은 이 실습에서 쓰지 않습니다')
        if v.strip() == '':
            if i < len(L) and L[i][0] > ind: out[k], i = _block(L, i, L[i][0])
            elif i < len(L) and L[i][0] == ind and _isseq(L[i][1]): out[k], i = _seq(L, i, ind)
            else: out[k] = None
        else:
            out[k] = scalar(v)
    if i < len(L) and L[i][0] > ind: raise YErr('들여쓰기가 맞지 않는 줄: ' + L[i][1])
    return out, i
"""

CHK = r'''import glob, json, os, re, shlex, sys
exec(open('/var/tmp/.lab_yaml.py').read())
def fail(msg): print(msg); sys.exit(1)
def ans(): return json.load(open('/var/tmp/.lab_answer.json'))
def yload(path):
    if not os.path.exists(path): fail(path + ' 이 없습니다')
    try: return load(open(path).read())
    except YErr as e: fail(path + ' 을 YAML 로 읽지 못했습니다: ' + str(e))

def job(cfg, name):
    if not isinstance(cfg, dict) or not isinstance(cfg.get('scrape_configs'), list): fail('scrape_configs 목록이 없습니다')
    js = [j for j in cfg['scrape_configs'] if isinstance(j, dict) and j.get('job_name') == name]
    if len(js) != 1: fail('job_name ' + name + ' 이 하나 있어야 합니다')
    return js[0]

# ---------- 1 metric_relabel
def series(path):
    out = []
    for l in open(path):
        l = l.strip()
        if not l or l.startswith('#'): continue
        m = re.match(r'^([a-zA-Z_:][a-zA-Z0-9_:]*)(?:\{(.*)\})?\s+\S+$', l)
        lb = dict(re.findall(r'([a-zA-Z_][a-zA-Z0-9_]*)="((?:[^"\\]|\\.)*)"', m.group(2) or ''))
        lb['__name__'] = m.group(1); out.append(lb)
    return out

def relabel(lb, rules):
    for r in rules:
        if not isinstance(r, dict): fail('relabel 규칙은 키: 값 묶음이어야 합니다')
        act = str(r.get('action') or 'replace').lower()
        src = r.get('source_labels') or []
        if not isinstance(src, list): src = [src]
        try: R = re.compile('^(?:' + str(r.get('regex', '(.*)')) + ')$')
        except re.error as e: fail('regex 를 읽지 못했습니다: ' + str(e))
        val = str(r.get('separator', ';')).join(lb.get(s, '') for s in src)
        if act == 'drop':
            if R.match(val): return None
        elif act == 'keep':
            if not R.match(val): return None
        elif act == 'labeldrop': lb = {k: v for k, v in lb.items() if k == '__name__' or not R.match(k)}
        elif act == 'labelkeep': lb = {k: v for k, v in lb.items() if k == '__name__' or R.match(k)}
        elif act == 'replace':
            m = R.match(val)
            if m and r.get('target_label'):
                rep = str(r.get('replacement', '$1'))
                lb = dict(lb); lb[r['target_label']] = re.sub(r'\$\{?(\w+)\}?', lambda g: (m.group(int(g.group(1))) if g.group(1).isdigit() else m.group(g.group(1))) or '', rep)
        else: fail('이 실습의 채점은 drop·keep·labeldrop·labelkeep·replace 만 압니다: ' + act)
    return lb

def t_relabel(mode):
    cfg = yload('/srv/prom/prometheus.yml'); a = ans()
    for n in ('prometheus', 'app', 'node'): job(cfg, n)
    if mode == 'cfg': return
    rules = job(cfg, 'app').get('metric_relabel_configs') or []
    if not isinstance(rules, list): fail('metric_relabel_configs 는 목록이어야 합니다')
    before, after = {}, {}
    for s in series('/var/tmp/.lab_metrics.txt'):
        before.setdefault(s['__name__'], set()).add(tuple(sorted(s.items())))
        r = relabel(dict(s), rules)
        if r is not None: after.setdefault(s['__name__'], set()).add(tuple(sorted(r.items())))
    if mode == 'gone':
        if a['culprit'] in after: fail('그 메트릭이 아직 저장됩니다')
    else:
        for n, v in before.items():
            if n != a['culprit'] and len(after.get(n, ())) != len(v): fail('다른 메트릭도 줄었습니다: ' + n)

# ---------- 2 녹화 규칙
def norm(e): return re.sub(r'\s+', '', str(e))
def t_record(mode):
    a = ans()
    if mode == 'rule':
        cfg = yload('/srv/prom/rules/recording.yml')
        if not isinstance(cfg, dict) or not isinstance(cfg.get('groups'), list): fail('groups 목록이 없습니다')
        rules = []
        for g in cfg['groups']:
            if not isinstance(g, dict) or not g.get('name') or not isinstance(g.get('rules'), list): fail('group 마다 name 과 rules 목록이 있어야 합니다')
            rules += g['rules']
        hit = [r for r in rules if isinstance(r, dict) and r.get('record') == a['record']]
        if len(hit) != 1: fail('규칙 이름이 다르거나 없습니다')
        if norm(hit[0].get('expr', '')) not in a['exprs']: fail('녹화하는 식이 대시보드의 식과 다릅니다')
    else:
        cfg = yload('/srv/prom/prometheus.yml')
        rf = cfg.get('rule_files') if isinstance(cfg, dict) else None
        if not isinstance(rf, list): fail('rule_files 목록이 없습니다')
        got = set()
        for p in rf: got |= {os.path.realpath(x) for x in glob.glob(os.path.join('/srv/prom', str(p)))}
        for f in ('/srv/prom/rules/alerts.yml', '/srv/prom/rules/recording.yml'):
            if f not in got: fail(f + ' 이 rule_files 에 걸리지 않습니다')

# ---------- 3 보존
def dur(s):
    m = re.fullmatch(r'(?:(\d+)y)?(?:(\d+)w)?(?:(\d+)d)?(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?(?:(\d+)ms)?', s)
    if not m or not s: fail('기간 형식이 아닙니다: ' + s)
    k = [365 * 86400, 7 * 86400, 86400, 3600, 60, 1, 0.001]
    return sum(int(v) * k[i] for i, v in enumerate(m.groups()) if v)
def size(s):
    m = re.fullmatch(r'(\d+)(B|KB|MB|GB|TB|KiB|MiB|GiB|TiB)', s)
    if not m: fail('크기 형식이 아닙니다: ' + s)
    return int(m.group(1)) * 1024 ** {'B': 0, 'K': 1, 'M': 2, 'G': 3, 'T': 4}[m.group(2)[0]]
def args():
    lines = [l for l in open('/etc/default/prometheus') if re.match(r'^\s*ARGS=', l)]
    if len(lines) != 1: fail('ARGS= 줄이 하나 있어야 합니다')
    try: words = ' '.join(shlex.split(lines[0].split('=', 1)[1])).split()
    except ValueError: fail('ARGS 따옴표가 맞지 않습니다')
    f = {}
    for w in words:
        k, _, v = w.partition('='); f[k] = v
    return f
def t_retention(mode):
    a = ans(); f = args()
    if mode == 'time':
        if '--storage.tsdb.retention.time' not in f: fail('retention.time 이 없습니다')
        s = dur(f['--storage.tsdb.retention.time'])
        if not ((a['days'] - 1) * 86400 < s <= a['days'] * 86400): fail('보존 기간이 디스크에 맞지 않습니다')
    elif mode == 'size':
        if '--storage.tsdb.retention.size' not in f: fail('retention.size 가 없습니다')
        b = size(f['--storage.tsdb.retention.size'])
        if not (0.7 * a['disk'] <= b <= 0.8 * a['disk']): fail('크기 상한이 디스크의 70~80% 가 아닙니다')
    else:
        for k, v in (('--config.file', '/etc/prometheus/prometheus.yml'), ('--storage.tsdb.path', '/var/lib/prometheus'), ('--web.listen-address', ':9090')):
            if f.get(k) != v: fail(k + ' 가 바뀌었습니다')
        if '--storage.tsdb.retention' in f: fail('옛 이름 --storage.tsdb.retention 이 남아 있습니다')

# ---------- 4 CPU
def t_cpu():
    p = '/tmp/cpu.txt'
    if not os.path.exists(p): fail(p + ' 이 없습니다')
    v = [l.strip() for l in open(p) if l.strip()]
    if len(v) != 1 or not re.fullmatch(r'[0-9]+(\.[0-9]+)?', v[0]): fail('숫자 하나만 씁니다')
    if abs(float(v[0]) - ans()['cpu']) > 1: fail('CPU 사용률이 다릅니다')

# ---------- 5 Promtail
def braces(p):
    m = re.search(r'\{([^{}]*)\}', p)
    if not m: return [p]
    return [x for alt in m.group(1).split(',') for x in braces(p[:m.start()] + alt + p[m.end():])]
def files(pattern):
    return {os.path.realpath(x) for e in braces(pattern) for x in glob.glob(e, recursive=True) if os.path.isfile(x)}
def t_promtail(mode):
    cfg = yload('/etc/promtail/config.yml'); a = ans()
    j = [s for s in (cfg.get('scrape_configs') or []) if isinstance(s, dict) and s.get('job_name') == 'app']
    if len(j) != 1: fail('job_name app 이 하나 있어야 합니다')
    sc = [x for x in (j[0].get('static_configs') or []) if isinstance(x, dict) and isinstance(x.get('labels'), dict)]
    if mode == 'path':
        got = set()
        for x in sc:
            p = x['labels'].get('__path__')
            if not p: continue
            if not str(p).startswith('/'): fail('__path__ 는 절대 경로여야 합니다')
            got |= files(str(p)) - (files(str(x['labels']['__path_exclude__'])) if x['labels'].get('__path_exclude__') else set())
        if got != set(a['logs']): fail('읽는 파일 목록이 서비스 폴더의 .log 파일 전체와 다릅니다')
    elif mode == 'positions':
        f = str((cfg.get('positions') or {}).get('filename') or '')
        if not f.startswith('/') or re.match(r'^/(tmp|run|var/tmp|dev/shm)/', f): fail('positions 파일이 재부팅 뒤에도 남는 곳에 있지 않습니다')
        if not os.path.isdir(os.path.dirname(f)): fail('positions 파일이 들어갈 폴더가 없습니다')
    else:
        if [c.get('url') for c in (cfg.get('clients') or []) if isinstance(c, dict)] != ['http://loki.example.com:3100/loki/api/v1/push']: fail('clients 가 바뀌었습니다')
        if not any(x['labels'].get('job') == 'app' and x['labels'].get('host') == 'web-1' for x in sc): fail('job·host 레이블이 바뀌었습니다')

if __name__ == '__main__':
    t = sys.argv[1]; m = sys.argv[2] if len(sys.argv) > 2 else ''
    {'relabel': t_relabel, 'record': t_record, 'retention': t_retention, 'promtail': t_promtail}.get(t, lambda m: t_cpu())(m)
'''

PREP = ("cd /; rm -rf /srv/prom /etc/promtail /var/log/app /var/lib/promtail /etc/default/prometheus /tmp/*.txt /var/tmp/.lab_*; mkdir -p /srv/prom; "
        + put('/var/tmp/.lab_yaml.py', YAML_PY) + ' && ' + put('/var/tmp/.lab_chk.py', CHK))


def setup(py):
    return PREP + ' && ' + put('/var/tmp/.s.py', py) + ' && python3 /var/tmp/.s.py; rc=$?; rm -f /var/tmp/.s.py; exit $rc'


def run(task, mode=''):
    return f'python3 /var/tmp/.lab_chk.py {task} {mode}'.strip()


PROM_YML = """global:
  scrape_interval: 15s
  evaluation_interval: 15s

scrape_configs:
  - job_name: prometheus
    static_configs:
      - targets: ['localhost:9090']

  - job_name: app
    static_configs:
      - targets: ['app.example.com:8080']
    relabel_configs:
      - source_labels: [__address__]
        regex: '([^:]+):\\d+'
        target_label: host
        replacement: '$1'

  - job_name: node
    static_configs:
      - targets: ['app.example.com:9100']
"""

# ---------- 1 metric_relabel 로 비싼 메트릭 버리기
S1 = setup(r'''import json, random, string
P = r"""PROMYML"""
open('/srv/prom/prometheus.yml', 'w').write(P)
fam = []
def add(name, typ, help, rows): fam.append((name, typ, help, rows))
add('http_requests_total', 'counter', 'HTTP requests.', [('http_requests_total', {'method': m, 'code': c, 'handler': h}, random.randint(10, 9000)) for m in ('GET', 'POST') for c in ('200', '404', '500') for h in ('/api/cart', '/api/order', '/api/search')])
rows = []
for h in ('/api/cart', '/api/order', '/api/search'):
    c = 0
    for le in ('0.05', '0.1', '0.25', '0.5', '1', '2.5', '5', '+Inf'):
        c += random.randint(0, 300); rows.append(('http_request_duration_seconds_bucket', {'handler': h, 'le': le}, c))
    rows += [('http_request_duration_seconds_sum', {'handler': h}, round(c * 0.13, 3)), ('http_request_duration_seconds_count', {'handler': h}, c)]
add('http_request_duration_seconds', 'histogram', 'Request latency.', rows)
add('process_resident_memory_bytes', 'gauge', 'Resident memory size in bytes.', [('process_resident_memory_bytes', {}, random.randint(10**8, 4 * 10**8))])
add('app_build_info', 'gauge', 'Build information.', [('app_build_info', {'version': '2.14.%d' % random.randint(0, 9)}, 1)])
cand = ['app_cart_items', 'app_search_requests_total', 'app_user_last_seen_timestamp_seconds']
culprit = random.choice(cand)
for n in cand:
    big = n == culprit
    if n == 'app_cart_items':
        r = [(n, {'session_id': ''.join(random.choice('0123456789abcdef') for _ in range(12))} if big else {'store': s}, random.randint(0, 20)) for s in (range(random.randint(300, 500)) if big else ('seoul', 'busan', 'online'))]
        add(n, 'gauge', 'Items in cart.', r)
    elif n == 'app_search_requests_total':
        words = ['shoes', 'jacket', 'bag', 'socks', 'hat', 'watch', 'phone', 'case', 'cable', 'lamp']
        r = [(n, {'query': '%s %s %d' % (random.choice(words), random.choice(words), i)} if big else {'kind': k}, random.randint(1, 50)) for i, k in enumerate(range(random.randint(300, 500)) if big else ('keyword', 'category'))]
        add(n, 'counter', 'Search requests.', r)
    else:
        r = [(n, {'user_id': str(100000 + i * 7)} if big else {'tier': t}, 1797326000 + random.randint(0, 9999)) for i, t in enumerate(range(random.randint(300, 500)) if big else ('free', 'paid'))]
        add(n, 'gauge', 'Last time the user was seen.', r)
random.shuffle(fam)
out = []
for name, typ, help, rows in fam:
    out += ['# HELP %s %s' % (name, help), '# TYPE %s %s' % (name, typ)]
    for n, lb, v in rows:
        out.append(n + ('{' + ','.join('%s="%s"' % kv for kv in lb.items()) + '}' if lb else '') + ' ' + str(v))
txt = '\n'.join(out) + '\n'
open('/srv/prom/app_metrics.txt', 'w').write(txt); open('/var/tmp/.lab_metrics.txt', 'w').write(txt)
json.dump({'culprit': culprit}, open('/var/tmp/.lab_answer.json', 'w'))
'''.replace('PROMYML', PROM_YML))

# ---------- 2 녹화 규칙
CANDS = [('sum by (job) (rate(http_requests_total[5m]))', 'job:http_requests:rate5m', 'sum(rate(http_requests_total[5m])) by (job)'),
         ('sum by (instance) (rate(node_network_receive_bytes_total[5m]))', 'instance:node_network_receive_bytes:rate5m', 'sum(rate(node_network_receive_bytes_total[5m])) by (instance)'),
         ('sum by (service) (rate(app_errors_total[5m]))', 'service:app_errors:rate5m', 'sum(rate(app_errors_total[5m])) by (service)')]
ALERTS = """groups:
  - name: alerts
    rules:
      - alert: InstanceDown
        expr: up == 0
        for: 5m
        labels:
          severity: critical
"""
S2 = setup(r'''import json, os, random, re
C = CANDSJSON
open('/srv/prom/prometheus.yml', 'w').write("""global:
  scrape_interval: 15s
  evaluation_interval: 15s

rule_files:
  - rules/alerts.yml

scrape_configs:
  - job_name: prometheus
    static_configs:
      - targets: ['localhost:9090']
""")
os.makedirs('/srv/prom/rules'); os.makedirs('/srv/prom/dashboards')
open('/srv/prom/rules/alerts.yml', 'w').write(r"""ALERTSYML""")
random.shuffle(C); reps = [4, 2, 1]
exprs = []
for (e, rec, alt), n in zip(C, reps): exprs += [e] * n
exprs += ['up{job="node"}', 'node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes', 'histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket[5m])))']
random.shuffle(exprs)
panels = [{'id': i + 1, 'type': 'timeseries', 'title': 'panel %d' % (i + 1), 'targets': [{'refId': 'A', 'expr': e}]} for i, e in enumerate(exprs)]
json.dump({'title': 'Service overview', 'refresh': '30s', 'panels': panels}, open('/srv/prom/dashboards/overview.json', 'w'), indent=2)
e, rec, alt = C[0]
json.dump({'record': rec, 'exprs': [re.sub(r'\s+', '', e), re.sub(r'\s+', '', alt)]}, open('/var/tmp/.lab_answer.json', 'w'))
'''.replace('CANDSJSON', repr(CANDS)).replace('ALERTSYML', ALERTS))

# ---------- 3 보존 기간과 크기
S3 = setup(r'''import json, math, random
disk = random.choice([100, 150, 200, 250, 300]); used = random.randint(20, 60)
rate = random.randint(20, 80) * 1000; t0 = random.randint(10**9, 3 * 10**9)
days = math.floor(0.8 * disk * 2**30 / (rate * 2 * 86400))
open('/srv/prom/df.txt', 'w').write('Filesystem      Size  Used Avail Use%% Mounted on\n/dev/sdc1       %dG   %dG  %dG  %d%% /var/lib/prometheus\n' % (disk, used, disk - used, used * 100 // disk))
open('/srv/prom/samples.txt', 'w').write(
    '# curl -s localhost:9090/metrics | grep ^prometheus_tsdb_head_samples_appended_total  (10:00:00 에 실행)\n'
    'prometheus_tsdb_head_samples_appended_total{type="float"} %d\n'
    '# 같은 명령 (10:01:00 에 실행)\n'
    'prometheus_tsdb_head_samples_appended_total{type="float"} %d\n' % (t0, t0 + rate * 60))
open('/etc/default/prometheus', 'w').write('# /etc/default/prometheus : systemd 유닛이 읽는 실행 인자\n'
    'ARGS="--config.file=/etc/prometheus/prometheus.yml --storage.tsdb.path=/var/lib/prometheus --storage.tsdb.retention.time=365d --web.listen-address=:9090"\n')
json.dump({'days': days, 'disk': disk * 2**30}, open('/var/tmp/.lab_answer.json', 'w'))
''')

# ---------- 4 node_exporter CPU 사용률
S4 = setup(r'''import json, random
ncpu = random.choice([2, 4, 8]); modes = ['idle', 'iowait', 'irq', 'nice', 'softirq', 'steal', 'system', 'user']
target = random.uniform(0.2, 0.85); a, b = [], []; busy_tot = 0.0
for c in range(ncpu):
    busy = min(0.97, max(0.02, random.gauss(target, 0.12))); busy_tot += busy
    base = {m: random.uniform(1000, 90000) for m in modes}; base['idle'] = random.uniform(200000, 900000)
    share = {'user': random.uniform(0.5, 0.7), 'system': random.uniform(0.15, 0.3), 'iowait': random.uniform(0.02, 0.15), 'softirq': 0.02, 'irq': 0.01, 'nice': 0.0, 'steal': 0.0}
    s = sum(share.values())
    for m in modes:
        inc = 30 * (1 - busy) if m == 'idle' else 30 * busy * share[m] / s
        a.append('node_cpu_seconds_total{cpu="%d",mode="%s"} %.2f' % (c, m, base[m])); b.append('node_cpu_seconds_total{cpu="%d",mode="%s"} %.2f' % (c, m, base[m] + inc))
    for m in ('nice', 'user'):
        g = random.uniform(10, 500); a.append('node_cpu_guest_seconds_total{cpu="%d",mode="%s"} %.2f' % (c, m, g)); b.append('node_cpu_guest_seconds_total{cpu="%d",mode="%s"} %.2f' % (c, m, g + random.uniform(0, 5)))
head = ['# HELP node_cpu_seconds_total Seconds the CPUs spent in each mode.', '# TYPE node_cpu_seconds_total counter']
gh = ['# HELP node_cpu_guest_seconds_total Seconds the CPUs spent in guests (VMs) for each mode.', '# TYPE node_cpu_guest_seconds_total counter']
load = '# HELP node_load1 1m load average.\n# TYPE node_load1 gauge\nnode_load1 %.2f\n' % (ncpu * target * random.uniform(0.8, 1.6))
for f, rows, t in (('/srv/prom/node_1.txt', a, '10:00:00'), ('/srv/prom/node_2.txt', b, '10:00:30')):
    open(f, 'w').write('# curl -s web-1.example.com:9100/metrics 를 %s 에 긁은 값 (일부)\n' % t + '\n'.join(gh + [x for x in rows if 'guest' in x] + head + [x for x in rows if 'guest' not in x]) + '\n' + load)
json.dump({'cpu': 100 * busy_tot / ncpu}, open('/var/tmp/.lab_answer.json', 'w'))
''')

# ---------- 5 Promtail 경로·positions
PROMTAIL = """server:
  http_listen_port: 9080
  grpc_listen_port: 0

positions:
  filename: /tmp/positions.yaml

clients:
  - url: http://loki.example.com:3100/loki/api/v1/push

scrape_configs:
  - job_name: app
    static_configs:
      - targets: [localhost]
        labels:
          job: app
          host: web-1
          __path__: /var/log/app/*.log
"""
S5 = setup(r'''import gzip, json, os, random
os.makedirs('/etc/promtail'); open('/etc/promtail/config.yml', 'w').write(r"""PROMTAILYML""")
svcs = random.sample(['payment', 'order', 'shipping', 'member', 'coupon'], 3); logs = []
for i, s in enumerate(svcs):
    d = '/var/log/app/' + s; os.makedirs(d)
    line = lambda day: ''.join('2026-12-%s 10:%02d:%02d INFO %s handled request id=%d\n' % (day, k // 60, k % 60, s, random.randint(1000, 9999)) for k in range(random.randint(5, 20)))
    open(d + '/2026-12-15.log', 'w').write(line('15')); logs.append(d + '/2026-12-15.log')
    if i == 0: open(d + '/2026-12-14.log', 'w').write(line('14')); logs.append(d + '/2026-12-14.log')
    with gzip.open(d + '/2026-12-13.log.gz', 'wt') as g: g.write(line('13'))
open('/var/log/app/README', 'w').write('서비스마다 폴더를 두고 하루에 파일 하나씩 남긴다. 이틀 지난 파일은 gzip 으로 압축한다.\n')
open('/srv/prom/promtail_metrics.txt', 'w').write('# curl -s localhost:9080/metrics | grep -E "files_active|read_lines"\n# HELP promtail_files_active_total Number of active files.\n# TYPE promtail_files_active_total gauge\npromtail_files_active_total 0\n')
json.dump({'logs': sorted(logs)}, open('/var/tmp/.lab_answer.json', 'w'))
'''.replace('PROMTAILYML', PROMTAIL))

b = SetBuilder(1216, 'Prometheus 운영 손보기: metric_relabel 로 버리기, 녹화 규칙, 디스크에 맞춘 보존, node_exporter CPU, Promtail 수집 경로',
               'Prometheus 를 운영하며 자주 손대는 설정을 직접 고칩니다. 카디널리티가 큰 메트릭을 수집 단계에서 버리고, 대시보드가 되풀이하는 식을 녹화 규칙으로 만들고, '
               '디스크 크기에 맞춰 보존 기간과 크기 상한을 정합니다. node_exporter 의 CPU 카운터로 사용률을 계산하고, 로그를 하나도 못 읽는 Promtail 의 경로와 위치 파일을 고칩니다. '
               '이 실습 환경에는 Prometheus·Promtail 이 없어서 실제 설정 파일과 출력 형식을 그대로 흉내 낸 파일을 다룹니다.',
               'linux', '관측', 145, 105, '🛠️',
               [{"title": "Prometheus 설정 (relabel_config, metric_relabel_configs)", "url": "https://prometheus.io/docs/prometheus/latest/configuration/configuration/"},
                {"title": "녹화 규칙과 이름 규칙", "url": "https://prometheus.io/docs/practices/rules/"},
                {"title": "Prometheus 저장소: 용량 계획과 보존", "url": "https://prometheus.io/docs/prometheus/latest/storage/"},
                {"title": "Promtail 설정", "url": "https://grafana.com/docs/loki/latest/send-data/promtail/configuration/"}], 1216)
b.use_case = 'Prometheus 메모리·디스크가 늘거나 대시보드가 느리거나 로그가 안 들어올 때, 설정에서 어디를 어떻게 고칠지 바로 손댈 수 있어요.'

# 1
b.nt('metric_relabel 로 시계열이 가장 많은 메트릭 버리기',
     'Prometheus 메모리가 계속 늘고 있습니다. `/srv/prom/app_metrics.txt` 는 job `app` 이 긁어 가는 `/metrics` 의 지금 내용이고, 설정은 `/srv/prom/prometheus.yml` 입니다.\n\n'
     '1. 메트릭 이름(`{` 앞, 레이블이 없으면 공백 앞)별로 시계열(값 줄) 수를 세어 **가장 많은 메트릭**을 찾으세요.\n'
     '2. job `app` 에 `metric_relabel_configs` 를 더해 **그 메트릭 하나만** 저장하지 않게 하세요. 다른 메트릭은 모두 그대로 저장돼야 합니다.\n\n'
     '`metric_relabel_configs` 는 긁어 온 시계열마다 저장 직전에 적용되는 규칙 목록입니다. 한 규칙은 `source_labels`(값을 볼 레이블 목록, 메트릭 이름은 `__name__`), '
     '`regex`(그 값 **전체**와 맞춰 볼 정규식), `action`(`drop` 이면 맞는 시계열을 버림)으로 씁니다. job 에 이미 있는 `relabel_configs` 는 긁기 **전에** 타깃 목록에 적용되는 다른 설정입니다.',
     '`#` 으로 시작하는 줄은 빼고, 줄마다 `{` 나 공백 앞까지만 잘라 이름만 남긴 뒤 같은 이름끼리 세면 됩니다. regex 는 값 전체와 맞춰 보므로 이름을 그대로 쓰면 그 이름만 맞습니다.',
     "grep -v '^#' /srv/prom/app_metrics.txt | sed 's/[{ ].*//' | sort | uniq -c | sort -rn | head -5\n"
     "name=$(grep -v '^#' /srv/prom/app_metrics.txt | sed 's/[{ ].*//' | sort | uniq -c | sort -rn | awk 'NR==1{print $2}')\n"
     "# 편집기로 job app 아래(relabel_configs 와 같은 들여쓰기)에 넣어도 된다\n"
     "awk -v n=\"$name\" '/^  - job_name: node/ { print \"    metric_relabel_configs:\"; print \"      - source_labels: [__name__]\"; print \"        regex: \" n; print \"        action: drop\"; print \"\" } { print }' /srv/prom/prometheus.yml > /tmp/p.yml && mv /tmp/p.yml /srv/prom/prometheus.yml\n"
     "cat /srv/prom/prometheus.yml\n\n"
     "# 실제 서버에서는 promtool check config 로 확인한 뒤 curl -X POST localhost:9090/-/reload (또는 SIGHUP) 로 다시 읽힌다.\n"
     "# 버리는 것은 임시 조치다. 세션 id·검색어 같은 끝없이 늘어나는 값을 레이블에 넣지 않도록 앱을 고친다",
     S1,
     [chk('설정이 YAML 로 읽히고 job 세 개가 그대로 있다', run('relabel', 'cfg')),
      chk('시계열이 가장 많은 메트릭이 저장되지 않는다', run('relabel', 'gone')),
      chk('다른 메트릭은 모두 그대로 저장된다', run('relabel', 'kept'))])

# 2
b.nt('대시보드가 되풀이하는 식을 녹화 규칙으로',
     '대시보드 `/srv/prom/dashboards/overview.json` 을 열 때마다 Prometheus 가 느려집니다. 패널 여러 개가 **같은 무거운 식**(`expr`)을 저마다 계산하기 때문입니다.\n\n'
     '1. 패널들의 `expr` 가운데 **가장 많이 되풀이되는 식**을 찾으세요.\n'
     '2. 그 식을 미리 계산해 두는 녹화 규칙을 `/srv/prom/rules/recording.yml` 에 만드세요. 형식은 같은 폴더의 `alerts.yml` 과 같고(`groups:` → `name`, `rules:`), 규칙 하나는 `record: 새이름` 과 `expr: 식` 입니다.\n'
     '3. 이름은 Prometheus 이름 규칙 `묶는레이블:메트릭이름:연산` 을 따릅니다. 메트릭 이름에서 카운터의 `_total` 은 빼고, 연산에는 함수와 구간을 붙여 씁니다. 예: `sum by (cluster) (rate(api_calls_total[1m]))` → `cluster:api_calls:rate1m`.\n'
     '4. `/srv/prom/prometheus.yml` 의 `rule_files` 가 새 파일도 읽게 하세요(경로는 이 설정 파일이 있는 폴더 기준). 기존 `alerts.yml` 도 계속 읽어야 합니다.',
     '`grep \'"expr"\' 파일 | sort | uniq -c | sort -rn` 으로 되풀이 횟수를 볼 수 있습니다. JSON 안의 `\\"` 는 YAML 에서는 그냥 `"` 입니다. `rule_files` 에는 `rules/*.yml` 처럼 glob 도 쓸 수 있습니다.',
     "grep '\"expr\"' /srv/prom/dashboards/overview.json | sort | uniq -c | sort -rn\n"
     "# 가장 많은 식이 sum by (job) (rate(http_requests_total[5m])) 였다면:\n"
     "e=$(grep '\"expr\"' /srv/prom/dashboards/overview.json | sort | uniq -c | sort -rn | head -n 1 | sed 's/.*\"expr\": \"//; s/\"$//')\n"
     "m=$(echo \"$e\" | sed 's/.*rate(\\([a-z_]*\\)_total.*/\\1/'); by=$(echo \"$e\" | sed 's/sum by (\\([a-z]*\\)).*/\\1/')\n"
     "printf 'groups:\\n  - name: recording\\n    rules:\\n      - record: %s:%s:rate5m\\n        expr: %s\\n' \"$by\" \"$m\" \"$e\" > /srv/prom/rules/recording.yml\n"
     "cat /srv/prom/rules/recording.yml\n"
     "sed -i 's#^  - rules/alerts.yml#  - rules/*.yml#' /srv/prom/prometheus.yml\n"
     "cat /srv/prom/prometheus.yml\n\n"
     "# 대시보드는 이제 새 이름(예: job:http_requests:rate5m)을 쓰면 된다. 녹화 규칙은 evaluation_interval 마다 계산해 새 시계열로 저장한다.\n"
     "# 실제 서버에서는 promtool check rules rules/recording.yml 로 확인한 뒤 다시 읽힌다",
     S2,
     [chk('녹화 규칙의 이름과 식이 맞다', run('record', 'rule')),
      chk('rule_files 가 alerts.yml 과 새 파일을 모두 읽는다', run('record', 'files'))])

# 3
b.nt('디스크 크기에 맞춰 보존 기간과 크기 상한 정하기',
     'Prometheus 데이터 디스크(`/srv/prom/df.txt`, `df -h` 결과)가 보존 기간 365일을 버티지 못해 곧 가득 찹니다. 실행 인자는 `/etc/default/prometheus` 의 `ARGS` 줄에 있습니다.\n\n'
     '1. `/srv/prom/samples.txt` 의 두 값(1분 간격)으로 **초당 저장하는 샘플 수**를 구하세요.\n'
     '2. 필요한 디스크 = 보존 초 × 초당 샘플 수 × 샘플당 바이트 입니다. 샘플당 **2바이트**로 잡고, 디스크 크기의 **80%** 만 쓸 때 버틸 수 있는 **최대 일수**(소수점 아래 버림)로 `--storage.tsdb.retention.time` 을 고치세요(예: `23d`).\n'
     '3. 계산이 빗나가도 디스크가 넘치지 않게 `--storage.tsdb.retention.size` 도 더하세요. 값은 디스크 크기의 80% 이하이고 70% 이상이어야 합니다(예: `120GB`).\n\n'
     '`df -h` 의 `G` 와 Prometheus 크기 단위 `GB` 는 둘 다 1024³ 바이트입니다. 다른 인자는 그대로 둡니다.',
     '초당 샘플 = (뒤 값 - 앞 값) ÷ 60. 하루 쓰는 양 = 초당 샘플 × 2 × 86400 바이트. 쓸 수 있는 양 = 디스크 G × 0.8 × 1024³ 바이트. 셸 셈은 정수만 되니 `awk` 로 나누세요.',
     "cat /srv/prom/df.txt /srv/prom/samples.txt /etc/default/prometheus\n"
     "rate=$(awk '/^prometheus_tsdb/ { v[++n] = $2 } END { print (v[2] - v[1]) / 60 }' /srv/prom/samples.txt)\n"
     "disk=$(awk 'NR==2 { print $2 + 0 }' /srv/prom/df.txt)\n"
     "days=$(awk -v r=$rate -v d=$disk 'BEGIN { print int(d * 0.8 * 1024^3 / (r * 2 * 86400)) }')\n"
     "size=$(awk -v d=$disk 'BEGIN { print int(d * 0.8) }')\n"
     "echo \"$rate samples/s, ${days}d, ${size}GB\"\n"
     "sed -i \"s/--storage.tsdb.retention.time=[^ \\\"]*/--storage.tsdb.retention.time=${days}d --storage.tsdb.retention.size=${size}GB/\" /etc/default/prometheus\n"
     "cat /etc/default/prometheus\n\n"
     "# 두 값을 다 주면 먼저 닿는 쪽 기준으로 가장 오래된 블록부터 지운다. size 에는 WAL·head 도 들어가지만 지우는 단위가 블록(보통 2시간~며칠)이라\n"
     "# 디스크를 꽉 채운 값으로 잡으면 넘칠 수 있다. 그래서 여유를 둔다. 바꾼 뒤에는 systemctl restart prometheus 로 다시 띄운다",
     S3,
     [chk('retention.time 이 디스크에 맞는 최대 일수다', run('retention', 'time')),
      chk('retention.size 가 디스크의 70~80% 다', run('retention', 'size')),
      chk('다른 실행 인자는 그대로다', run('retention', 'kept'))])

# 4
b.nt('node_exporter 카운터로 CPU 사용률 계산하기',
     '`/srv/prom/node_1.txt` 와 `/srv/prom/node_2.txt` 는 서버 `web-1` 의 node_exporter 를 30초 간격으로 긁은 값입니다.\n\n'
     '`node_cpu_seconds_total{cpu, mode}` 는 CPU 코어마다, 상태(`mode`)마다 **지금까지 쓴 초**를 세는 카운터입니다. 코어 하나는 1초에 모든 mode 를 합쳐 1초씩 씁니다.\n\n'
     '이 30초 동안 서버 전체의 **CPU 사용률(%)**, 곧 `idle` 이 아닌 시간의 비율을 모든 코어 평균으로 구해 `/tmp/cpu.txt` 에 숫자 하나로 쓰세요(소수점 아래는 버려도 됩니다). '
     'Prometheus 에서는 보통 `100 * (1 - avg(rate(node_cpu_seconds_total{mode="idle"}[5m])))` 처럼 긁기 간격의 몇 배 되는 구간으로 구합니다(구간 안에 샘플이 2개 이상 있어야 계산되기 때문). 여기서는 두 번 긁은 사이 **30초 구간만** 봅니다.',
     '코어마다 idle 의 증가량 ÷ 30 이 그 코어가 쉰 비율입니다. 이것을 코어 수로 평균내서 1 에서 뺍니다. `node_cpu_guest_seconds_total` 은 다른 메트릭입니다.',
     "grep -c 'mode=\"idle\"' /srv/prom/node_1.txt\n"
     "awk 'FNR == 1 { f++ } /^node_cpu_seconds_total.*mode=\"idle\"/ { v[f, $1] = $2; k[$1] = 1 }\n"
     "  END { for (x in k) { s += (v[2, x] - v[1, x]) / 30; n++ } printf \"%.1f\\n\", 100 * (1 - s / n) }' /srv/prom/node_1.txt /srv/prom/node_2.txt > /tmp/cpu.txt\n"
     "cat /tmp/cpu.txt\n\n"
     "# iowait 는 CPU 가 디스크를 기다리며 쉰 시간이지만 idle 이 아니라서 이 식에서는 '사용' 으로 잡힌다.\n"
     "# 어느 mode 가 큰지 보려면 sum by (mode) (rate(node_cpu_seconds_total{mode!=\"idle\"}[5m])) 를 본다",
     S4,
     [chk('/tmp/cpu.txt 에 숫자 하나를 썼다', 'grep -qxE "[[:space:]]*[0-9]+(\\.[0-9]+)?[[:space:]]*" /tmp/cpu.txt && [ "$(grep -c . /tmp/cpu.txt)" = 1 ]'),
      chk('30초 동안의 CPU 사용률과 1 안쪽으로 맞다', run('cpu'))])

# 5
b.nt('로그를 하나도 못 읽는 Promtail 고치기',
     'Promtail(`/etc/promtail/config.yml`)이 Loki 로 로그를 하나도 보내지 않습니다. 읽고 있는 파일 수는 0 입니다(`/srv/prom/promtail_metrics.txt`). 또 지난번 재부팅 뒤에는 이미 보낸 로그를 처음부터 다시 보내 Loki 에 중복이 생겼습니다.\n\n'
     '로그는 `/var/log/app` 아래 서비스마다 폴더를 두고 쌓입니다(`/var/log/app/README`). 두 가지를 고치세요.\n\n'
     '1. `__path__` 를 고쳐 **서비스 폴더 안의 `.log` 파일을 모두** 읽고, 압축된 `.gz` 파일은 읽지 않게 하세요. `__path__` 는 glob 입니다(`*` 는 `/` 를 넘지 않음, `**` 는 폴더 여러 단계).\n'
     '2. 어디까지 읽었는지 적는 **positions 파일**을 재부팅 뒤에도 남는 `/var/lib/promtail/positions.yaml` 로 옮기세요(폴더도 만드세요).\n\n'
     '`job`·`host` 레이블과 `clients` 는 그대로 둡니다.',
     '`ls -R /var/log/app` 으로 실제 파일 위치를 보세요. `/tmp` 는 재부팅 때 비워집니다.',
     "ls -R /var/log/app\n"
     "sed -i 's#__path__: /var/log/app/\\*.log#__path__: /var/log/app/*/*.log#; s#filename: /tmp/positions.yaml#filename: /var/lib/promtail/positions.yaml#' /etc/promtail/config.yml\n"
     "mkdir -p /var/lib/promtail\n"
     "cat /etc/promtail/config.yml\n\n"
     "# 실제 서버에서는 promtail -config.file=/etc/promtail/config.yml -dry-run 으로 읽을 파일과 줄을 미리 볼 수 있고,\n"
     "# 다시 띄운 뒤 promtail_files_active_total 이 파일 수만큼 오르는지 본다. .gz 를 읽게 두면 압축 바이트가 깨진 줄로 들어간다",
     S5,
     [chk('서비스 폴더의 .log 파일만 모두 읽는다', run('promtail', 'path')),
      chk('positions 파일이 재부팅 뒤에도 남는 곳에 있다', run('promtail', 'positions')),
      chk('레이블과 clients 는 그대로다', run('promtail', 'kept'))])

b.choice('retention.time 과 retention.size 를 함께 주면',
         'Prometheus 를 `--storage.tsdb.retention.time=30d --storage.tsdb.retention.size=100GB` 로 띄웠습니다. 오래된 데이터는 언제 지워지나요?',
         '두 조건이 "그리고" 인지 "또는" 인지 생각해 보세요.',
         ['둘 중 먼저 닿는 조건에 따라 가장 오래된 블록부터 지운다', '30일과 100GB 를 둘 다 넘었을 때만 지운다', 'size 를 주면 time 은 무시하고 100GB 만 지킨다', 'time 을 주면 size 는 무시하고 30일만 지킨다'], 0,
         '두 값을 함께 주면 어느 쪽이든 먼저 닿는 조건이 삭제를 일으킵니다. 30일이 안 됐어도 100GB 를 넘으면 가장 오래된 블록부터 지웁니다. 지우는 단위가 블록이라 정확히 그 값에서 끊기지는 않으므로 size 는 디스크보다 넉넉히 작게 잡습니다.')

b.fill('LogQL: 5분 동안 timeout 이 든 줄 수',
       'Loki 에서 job `app` 로그 가운데 `timeout` 이 든 줄이 서비스별로 **최근 5분 동안 몇 줄**(초당이 아니라 개수)인지 보려 합니다. 빈칸을 고르세요.',
       '로그 줄을 거르는 연산자와, 구간 안의 줄 수를 세는 함수입니다.',
       'sum by (service) ({0}({job="app"} {1} "timeout" [5m]))',
       ['count_over_time', 'rate', '|=', '!=', 'grep'], [0, 2],
       '`|=` 는 문자열이 든 줄만 남기고 `!=` 는 반대로 그 줄을 뺍니다. `count_over_time(...[5m])` 은 5분 동안의 줄 수이고, `rate(...[5m])` 는 같은 것을 초로 나눈 초당 줄 수입니다. 결과를 `sum by (service)` 로 서비스별로 합칩니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# 이름만 남기고({ 나 공백 뒤를 지운다) 이름마다 줄 수를 센다
grep -v '^#' /srv/prom/app_metrics.txt | sed 's/[{ ].*//' | sort | uniq -c | sort -rn | head -5

# 가장 많은 이름을 job app 에서 버린다. relabel_configs 와 같은 깊이에 넣는다
```edit /srv/prom/prometheus.yml
         regex: '([^:]+):\\d+'
         target_label: host
         replacement: '$1'
+    metric_relabel_configs:
+      - source_labels: [__name__]
+        regex: app_cart_items
+        action: drop
 
   - job_name: node
```

# 실제 서버에서는 promtool check config 로 확인한 뒤 curl -X POST localhost:9090/-/reload (또는 SIGHUP) 로 다시 읽힌다.
# 버리는 것은 임시 조치다. 세션 id·검색어 같은 끝없이 늘어나는 값을 레이블에 넣지 않도록 앱을 고친다''',
    2: EX + '''# 같은 식이 몇 번 나오는지 센다
grep '"expr"' /srv/prom/dashboards/overview.json | sort | uniq -c | sort -rn

# 가장 많은 식을 규칙으로 만든다. 이름은 묶는레이블:메트릭이름(_total 뺌):연산
cat /srv/prom/rules/alerts.yml
cat > /srv/prom/rules/recording.yml <<'EOF'
groups:
  - name: recording
    rules:
      - record: instance:node_network_receive_bytes:rate5m
        expr: sum by (instance) (rate(node_network_receive_bytes_total[5m]))
EOF

```edit /srv/prom/prometheus.yml
 rule_files:
   - rules/alerts.yml
+  - rules/recording.yml
```

# 대시보드는 이제 새 이름(예: job:http_requests:rate5m)을 쓰면 된다. 녹화 규칙은 evaluation_interval 마다 계산해 새 시계열로 저장한다.
# 실제 서버에서는 promtool check rules rules/recording.yml 로 확인한 뒤 다시 읽힌다''',
    3: EX + '''cat /srv/prom/df.txt /srv/prom/samples.txt

# 초당 샘플 = 1분 동안 늘어난 만큼 / 60
echo $(((2759049045 - 2757549045) / 60))                                       # 25000

# 버틸 일수 = 디스크의 80% / (초당 샘플 × 2바이트 × 하루 86400초)
python3 -c 'print(250 * 0.8 * 1024**3 / (25000 * 2 * 86400))'      # 소수점 아래를 버리면 49일
python3 -c 'print(250 * 0.8)'                                      # 크기 상한 200GB

```edit /etc/default/prometheus
-ARGS="--config.file=/etc/prometheus/prometheus.yml --storage.tsdb.path=/var/lib/prometheus --storage.tsdb.retention.time=365d --web.listen-address=:9090"
+ARGS="--config.file=/etc/prometheus/prometheus.yml --storage.tsdb.path=/var/lib/prometheus --storage.tsdb.retention.time=49d --storage.tsdb.retention.size=200GB --web.listen-address=:9090"
```

# 두 값을 다 주면 먼저 닿는 쪽 기준으로 가장 오래된 블록부터 지운다. size 에는 WAL·head 도 들어가지만 지우는 단위가 블록(보통 2시간~며칠)이라
# 디스크를 꽉 채운 값으로 잡으면 넘칠 수 있다. 그래서 여유를 둔다. 바꾼 뒤에는 systemctl restart prometheus 로 다시 띄운다''',
    4: EX + '''# 코어마다 idle 줄이 하나씩 있다
grep idle /srv/prom/node_1.txt
grep idle /srv/prom/node_2.txt

# 코어마다 늘어난 idle 초를 더해 30초와 코어 수(2)로 나누면 쉰 비율이다. 1 에서 빼면 사용률이다
python3 -c 'print(100 * (1 - ((528333.76 - 528320.19) + (446641.47 - 446627.23)) / 30 / 2))'
echo 53.6 > /tmp/cpu.txt

# iowait 는 CPU 가 디스크를 기다리며 쉰 시간이지만 idle 이 아니라서 이 식에서는 '사용' 으로 잡힌다.
# 어느 mode 가 큰지 보려면 sum by (mode) (rate(node_cpu_seconds_total{mode!="idle"}[5m])) 를 본다''',
    5: '''# 로그는 서비스 폴더 한 단계 아래에 있다. .gz 도 섞여 있다
ls -R /var/log/app

```edit /etc/promtail/config.yml
           host: web-1
-          __path__: /var/log/app/*.log
+          __path__: /var/log/app/*/*.log
```

# /tmp 는 재부팅하면 지워진다. 어디까지 읽었는지는 남는 곳에 적는다
```edit /etc/promtail/config.yml
 positions:
-  filename: /tmp/positions.yaml
+  filename: /var/lib/promtail/positions.yaml
```

mkdir -p /var/lib/promtail

# 실제 서버에서는 promtail -config.file=/etc/promtail/config.yml -dry-run 으로 읽을 파일과 줄을 미리 볼 수 있고,
# 다시 띄운 뒤 promtail_files_active_total 이 파일 수만큼 오르는지 본다. .gz 를 읽게 두면 압축 바이트가 깨진 줄로 들어간다''',
})

if __name__ == '__main__':
    preview(b)
