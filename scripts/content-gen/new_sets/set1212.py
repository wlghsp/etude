import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1212: Elasticsearch 단원 154(장애 대응) 실습 — 노드가 안 뜰 때(bootstrap check), circuit breaker, 매핑 충돌로 색인 실패, 샤드 수 한도,
#   오래 도는 검색 취소, 클러스터에 못 붙는 새 노드. 단원 끝(113 뒤)에 둔다.
# 근거: 2026-12-15 미들웨어 나누기(docs/specs/spec_middleware_split.md) 뒤 Elasticsearch 분야 실습 비율 29%. 장애 단원 154 는 113 하나(실습 5/12).
#   gap_middleware.md 3차 후보 "설치 전제 점검: vm.max_map_count"·상황집 실습화.
# 샌드박스 linux: Elasticsearch 는 없다. 로그·응답·설정과 같은 꼴의 파일을 읽고 고친다(1019·1115 와 같은 방식). sysctl·systemd 는 실제로 바꾸지 못하므로
#   /srv/es 아래의 sysctl.d·systemd 디렉터리에 파일을 쓴다. 값은 setup 마다 무작위이고 기대값은 /var/tmp/.lab_* 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다).
# 비교한 세트: 113(yellow/red·미할당 샤드·allocation explain·디스크 워터마크·read_only_allow_delete 해제·오래된 인덱스 삭제), 1115(_bulk 실패 항목 뽑기·429 재전송·
#   slowlog 상위 3개·힙 찬 노드·매핑 폭발·thread_pool 거절), 1019(ILM·큰 샤드), 88(jvm 힙 Xms/Xmx). 그래서 flood stage 해제·slowlog 읽기는 넣지 않았다.
#   새 각도: bootstrap check 실패(vm.max_map_count·파일 수·메모리 잠금), circuit breaker 통계, 매핑 충돌을 템플릿에서 고치기, 샤드 수 한도와 빈 인덱스,
#   _tasks 로 오래 도는 검색 취소, cluster.name 불일치. 1115:1 은 실패 문서를 뽑는 것이고 여기서는 원인 필드를 찾아 다음 인덱스의 매핑을 고친다.
# 샘플 로그·오류 문구는 Elasticsearch 7~8 의 형식을 따랐지만 실제 클러스터에서 찍은 것은 아니다.

E = "/srv/es"
GEN = r'''import json, random, os
r = random.Random()
D = '/srv/es'; H = '/var/tmp'
os.makedirs(D, exist_ok=True)
def w(p, s):
    open(p, 'w').write(s)
def hb(n):
    for u, k in (('gb', 1 << 30), ('mb', 1 << 20), ('kb', 1 << 10)):
        if n >= k: return f'{n / k:.1f}{u}'
    return f'{n}b'

# 1. bootstrap check
fd = r.random() < 0.6
ml = (not fd) or r.random() < 0.5
fails = ['max virtual memory areas vm.max_map_count [65530] is too low, increase to at least [262144]']
if fd: fails.append('max file descriptors [4096] for elasticsearch process is too low, increase to at least [65535]')
if ml: fails.append('memory locking requested for elasticsearch process but memory is not locked')
r.shuffle(fails)
n = len(fails)
log = ['[2026-12-15T09:01:10,112][INFO ][o.e.n.Node               ] [es-data-3] version[8.11.1], pid[2817], build[deb], OS[Linux/5.15.0-91-generic/amd64], JVM[Eclipse Adoptium/OpenJDK 64-Bit Server VM/21.0.1/21.0.1+12-LTS]',
       '[2026-12-15T09:01:10,115][INFO ][o.e.n.Node               ] [es-data-3] JVM arguments [-Xms8g, -Xmx8g, -XX:+UseG1GC, -Des.path.home=/usr/share/elasticsearch]',
       '[2026-12-15T09:01:12,904][INFO ][o.e.t.TransportService   ] [es-data-3] publish_address {192.0.2.23:9300}, bound_addresses {[::]:9300}',
       '[2026-12-15T09:01:12,931][INFO ][o.e.b.BootstrapChecks    ] [es-data-3] bound or publishing to a non-loopback address, enforcing bootstrap checks',
       f'[2026-12-15T09:01:12,940][ERROR][o.e.b.Elasticsearch      ] [es-data-3] node validation exception',
       f'[{n}] bootstrap checks failed. You must address the points described in the following [{n}] lines before starting Elasticsearch. For more information see [https://www.elastic.co/guide/en/elasticsearch/reference/8.11/bootstrap-checks.html]']
for i, f in enumerate(fails):
    log.append(f'bootstrap check failure [{i + 1}] of [{n}]: {f}; for more information see [https://www.elastic.co/guide/en/elasticsearch/reference/8.11/bootstrap-checks.html]')
log.append('[2026-12-15T09:01:12,951][INFO ][o.e.n.Node               ] [es-data-3] stopping ...')
w(f'{D}/elasticsearch.log', '\n'.join(log) + '\n')
w(f'{D}/elasticsearch.yml', 'cluster.name: logs\nnode.name: es-data-3\nnode.roles: [ data ]\nnetwork.host: 0.0.0.0\nbootstrap.memory_lock: true\ndiscovery.seed_hosts: ["es-master-1", "es-master-2", "es-master-3"]\n')
os.makedirs(f'{D}/sysctl.d', exist_ok=True)
w(f'{D}/sysctl.d/10-network.conf', '# 네트워크 기본값\nnet.core.somaxconn = 1024\n')
w(f'{H}/.lab_boot', f'{int(fd)} {int(ml)}\n')

# 2. circuit breaker
names = ['es-data-1', 'es-data-2', 'es-data-3', 'es-data-4']
heap = 8 << 30
nodes = {}
best = None
while True:
    trip = {(nm, b): r.randint(0, 40) for nm in names for b in ('request', 'fielddata', 'in_flight_requests')}
    k = r.choice(list(trip)); trip[k] = r.randint(300, 2000)
    srt = sorted(trip.values())
    if srt[-1] > srt[-2] * 2: break
for i, nm in enumerate(names):
    nid = ''.join(r.choice('abcdefghijklmnopqrstuvwxyzABCDEFGHIJ0123456789') for _ in range(22))
    br = {}
    for b, frac, ov in (('request', 0.6, 1.0), ('fielddata', 0.4, 1.03), ('in_flight_requests', 1.0, 2.0)):
        lim = int(heap * frac); est = r.randint(0, lim // 3)
        br[b] = {"limit_size_in_bytes": lim, "limit_size": hb(lim), "estimated_size_in_bytes": est, "estimated_size": hb(est), "overhead": ov, "tripped": trip[(nm, b)]}
    lim = int(heap * 0.95); est = int(heap * r.uniform(0.5, 0.9))
    br['parent'] = {"limit_size_in_bytes": lim, "limit_size": hb(lim), "estimated_size_in_bytes": est, "estimated_size": hb(est), "overhead": 1.0, "tripped": r.randint(0, 30)}
    nodes[nid] = {"timestamp": 1765789200000, "name": nm, "transport_address": f"192.0.2.{21 + i}:9300", "host": f"192.0.2.{21 + i}", "ip": f"192.0.2.{21 + i}:9300",
                  "roles": ["data", "ingest"], "breakers": br}
w(f'{D}/nodes_breaker.json', json.dumps({"_nodes": {"total": 4, "successful": 4, "failed": 0}, "cluster_name": "logs", "nodes": nodes}, indent=2) + '\n')
w(f'{H}/.lab_breaker', f'{k[0]} {k[1]}\n')

# 3. 매핑 충돌
cands = [("http", "status", "long", "OK"), ("http", "bytes", "long", "-"), ("event", "duration_ms", "long", "12ms"), ("user", "id", "long", "u-4821"), ("event", "retries", "integer", "none")]
ob, fl, ty, bad = r.choice(cands)
props = {"@timestamp": {"type": "date"}, "message": {"type": "text"}, "level": {"type": "keyword"}, "service": {"type": "keyword"},
         "http": {"properties": {"status": {"type": "long"}, "bytes": {"type": "long"}, "method": {"type": "keyword"}}},
         "event": {"properties": {"duration_ms": {"type": "long"}, "retries": {"type": "integer"}, "action": {"type": "keyword"}}},
         "user": {"properties": {"id": {"type": "long"}, "name": {"type": "keyword"}}}}
tpl = {"index_patterns": ["logs-app-*"], "priority": 200, "template": {"settings": {"number_of_shards": 3, "number_of_replicas": 1}, "mappings": {"properties": props}}}
w(f'{D}/logs-template.json', json.dumps(tpl, indent=2) + '\n')
props2 = json.loads(json.dumps(props)); props2[ob]["properties"][fl] = {"type": "keyword"}
w(f'{H}/.lab_tpl.json', json.dumps(props2) + '\n')
w(f'{H}/.lab_field', f'{ob}.{fl}\n')
L = []
for i in range(r.randint(5, 9)):
    did = ''.join(r.choice('abcdefghijklmnopqrstuvwxyz0123456789') for _ in range(20))
    if r.random() < 0.75:
        L.append(f'2026-12-15T10:{i * 5 + 2:02d}:{r.randint(10, 59):02d}Z INFO  bulk ok index=logs-app-2026.12.15 items={r.randint(400, 500)} took_ms={r.randint(30, 400)}')
    L.append(f"2026-12-15T10:{i * 5 + 3:02d}:{r.randint(10, 59):02d}Z WARN  bulk item failed index=logs-app-2026.12.15 id={did} status=400 "
             f"type=mapper_parsing_exception reason=\"failed to parse field [{ob}.{fl}] of type [{ty}] in document with id '{did}'. Preview of field's value: '{bad}'\"")
w(f'{D}/indexer.log', '\n'.join(L) + '\n')

# 4. 샤드 수 한도
rows = []; tot = 0; i = 0
while tot < 2995:
    kind = r.random(); i += 1
    if kind < 0.55:
        nm = f'logs-app-2026.{r.randint(9, 12):02d}.{r.randint(1, 28):02d}-{i}'; pri = r.choice([1, 2, 3])
    elif kind < 0.8:
        nm = f'metrics-node-2026.{r.randint(9, 12):02d}.{r.randint(1, 28):02d}-{i}'; pri = r.choice([1, 2])
    else:
        nm = f'tmp-import-{r.randint(1000, 9999)}-{i}'; pri = r.choice([1, 3, 5])
    if tot + pri * 2 > 3000: pri = 1
    docs = 0 if r.random() < 0.12 else r.randint(1, 5000000)
    rows.append([nm, pri, 1, docs]); tot += pri * 2
r.shuffle(rows)
out = ['health status index                              pri rep docs.count store.size']
for nm, p, rp, dc in rows:
    sz = '225b' if dc == 0 else f'{max(1, dc // 3000)}mb'
    if dc == 0: sz = f'{225 * p * 2}b'
    out.append(f'green  open   {nm:<34} {p:>3} {rp:>3} {dc:>10} {sz:>10}')
w(f'{D}/cat_indices.txt', '\n'.join(out) + '\n')
add = 6
w(f'{D}/create_error.json', json.dumps({"error": {"root_cause": [{"type": "validation_exception", "reason": f"Validation Failed: 1: this action would add [{add}] shards, but this cluster currently has [{tot}]/[3000] maximum normal shards open;"}],
  "type": "validation_exception", "reason": f"Validation Failed: 1: this action would add [{add}] shards, but this cluster currently has [{tot}]/[3000] maximum normal shards open;"}, "status": 400}, indent=2) + '\n')
w(f'{H}/.lab_empty', f'{sum(p * (1 + rp) for _, p, rp, dc in rows if dc == 0)}\n')

# 5. 오래 도는 검색
qs = ['{"query":{"wildcard":{"message":{"value":"*timeout*"}}}}', '{"size":0,"aggs":{"users":{"terms":{"field":"user.name","size":100000}}}}',
      '{"query":{"match":{"message":"payment failed"}},"size":20}', '{"query":{"range":{"@timestamp":{"gte":"now-15m"}}},"size":100}',
      '{"query":{"query_string":{"query":"*error* OR *exception*"}}}', '{"query":{"term":{"service":"checkout"}},"size":10}']
nids = {nm: ''.join(r.choice('abcdefghijklmnopqrstuvwxyzABCDEFGHIJ0123456789') for _ in range(22)) for nm in ('es-coord-1', 'es-data-1', 'es-data-2')}
tasks = {nm: {} for nm in nids}
tops = []
for q in r.sample(qs, 5):
    nm = 'es-coord-1'; tid = r.randint(100000, 999999)
    rt = r.randint(200, 600000) * 1000000
    tops.append((nm, tid, rt))
    tasks[nm][f'{nids[nm]}:{tid}'] = {"node": nids[nm], "id": tid, "type": "transport", "action": "indices:data/read/search",
      "description": f"indices[logs-app-*], search_type[QUERY_THEN_FETCH], source[{q}]", "start_time_in_millis": 1765789200000 - rt // 1000000,
      "running_time_in_nanos": rt, "cancellable": True, "cancelled": False, "headers": {}}
    for dn in ('es-data-1', 'es-data-2'):
        cid = r.randint(100000, 999999); crt = max(1, rt - r.randint(1, 50) * 1000000)
        tasks[dn][f'{nids[dn]}:{cid}'] = {"node": nids[dn], "id": cid, "type": "transport", "action": "indices:data/read/search[phase/query]",
          "description": "shardId[[logs-app-2026.12.15][0]]", "start_time_in_millis": 1765789200000 - crt // 1000000, "running_time_in_nanos": crt,
          "cancellable": True, "cancelled": False, "parent_task_id": f"{nids[nm]}:{tid}", "headers": {}}
tops.sort(key=lambda t: -t[2])
ck = list(tasks['es-coord-1'])
# 가장 오래 돈 것은 이미 취소 요청이 들어간 작업으로 만든다
first = f'{nids[tops[0][0]]}:{tops[0][1]}'
tasks['es-coord-1'][first]['cancelled'] = True
ans = f'{nids[tops[1][0]]}:{tops[1][1]}'
nodes_out = {}
for nm, nid in nids.items():
    nodes_out[nid] = {"name": nm, "transport_address": f"192.0.2.{30 + len(nodes_out)}:9300", "host": f"192.0.2.{30 + len(nodes_out)}", "ip": f"192.0.2.{30 + len(nodes_out)}:9300",
                      "roles": ["data"] if nm.startswith('es-data') else [], "tasks": tasks[nm]}
w(f'{D}/tasks.json', json.dumps({"nodes": nodes_out}, indent=2) + '\n')
w(f'{H}/.lab_task', ans + '\n')

# 6. cluster.name 불일치
cn = r.choice(['logs-prod', 'search-prod', 'es-main'])
mode = r.choice(['comment', 'typo'])
local = 'elasticsearch' if mode == 'comment' else cn.replace('-prod', '-prd').replace('es-main', 'es_main')
cl = f'#cluster.name: {cn}' if mode == 'comment' else f'cluster.name: {local}'
w(f'{D}/es-data-4.yml', f"""# ---------------------------------- Cluster -----------------------------------
{cl}
# ------------------------------------ Node ------------------------------------
node.name: es-data-4
node.roles: [ data, ingest ]
# ----------------------------------- Paths ------------------------------------
path.data: /var/lib/elasticsearch
path.logs: /var/log/elasticsearch
# ---------------------------------- Network -----------------------------------
network.host: 0.0.0.0
# --------------------------------- Discovery ----------------------------------
discovery.seed_hosts: ["192.0.2.11", "192.0.2.12", "192.0.2.13"]
""")
ml_ = []
for s_ in range(3):
    ml_.append(f'[2026-12-15T11:0{s_}:1{s_},402][WARN ][o.e.c.c.ClusterFormationFailureHelper] [es-data-4] master not discovered yet: have discovered [{{es-data-4}}{{Xc1Lq2mVQkS9n0aZr4bT7w}}{{192.0.2.24}}{{192.0.2.24:9300}}{{di}}]; '
               f'discovery will continue using [192.0.2.11:9300, 192.0.2.12:9300, 192.0.2.13:9300] from hosts providers and [] from last-known cluster state; node term 0, last-accepted version 0 in term 0')
    for ip in ('192.0.2.11', '192.0.2.12'):
        ml_.append(f'[2026-12-15T11:0{s_}:1{s_},517][WARN ][o.e.d.PeerFinder         ] [es-data-4] address [{ip}:9300], node [null], requesting [false] discovery result: '
                   f'[][{ip}:9300] connect_exception: Failed execution: java.lang.IllegalStateException: handshake with [{{{ip}:9300}}{{{ip}}}{{{ip}:9300}}] failed: '
                   f'remote cluster name [{cn}] does not match local cluster name [{local}]')
w(f'{D}/es-data-4.log', '\n'.join(ml_) + '\n')
w(f'{H}/.lab_cn', cn + '\n')
'''
SETUP = (f"rm -rf {E} /tmp/*.txt /tmp/*.json /var/tmp/.lab_*; mkdir -p {E}; "
         f"echo {base64.b64encode(GEN.encode()).decode()} | base64 -d > /var/tmp/.lab_gen.py && python3 /var/tmp/.lab_gen.py; rc=$?; rm -f /var/tmp/.lab_gen.py; exit $rc")


def same(f, h):
    """빈 줄과 줄 끝 공백을 빼고 기대값과 같은지"""
    return f'[ -s {h} ] && [ "$(sed "s/[ \\t]*$//" {f} 2>/dev/null | grep .)" = "$(grep . {h})" ]'


def py(code):
    return f"echo {base64.b64encode(code.encode()).decode()} | base64 -d | python3 - 2>/dev/null"


SYSCTL = f"{E}/sysctl.d/99-elasticsearch.conf"
OVR = f"{E}/systemd/elasticsearch.service.d/override.conf"
BOOTCHK = r'''import re, sys
fd, ml = [x == '1' for x in open('/var/tmp/.lab_boot').read().split()]
def kv(path, sec=None):
    out, cur = {}, None
    try:
        lines = open(path).read().splitlines()
    except OSError:
        return {}
    for ln in lines:
        s = ln.strip()
        if not s or s[0] in '#;':
            continue
        if s.startswith('['):
            cur = s
            continue
        if '=' in s and (sec is None or cur == sec):
            k, v = s.split('=', 1)
            out[k.strip()] = v.strip()
    return out
mode = sys.argv[1]
if mode == 'sysctl':
    v = kv('/srv/es/sysctl.d/99-elasticsearch.conf').get('vm.max_map_count', '')
    sys.exit(0 if v.isdigit() and int(v) >= 262144 else 1)
o = kv('/srv/es/systemd/elasticsearch.service.d/override.conf', '[Service]')
ok = True
if fd:
    v = o.get('LimitNOFILE', '')
    ok = ok and (v == 'infinity' or (v.isdigit() and int(v) >= 65535))
if ml:
    ok = ok and o.get('LimitMEMLOCK', '') == 'infinity'
sys.exit(0 if ok else 1)
'''
MAPCHK = r'''import json, sys
d = json.load(open('/srv/es/logs-template.json'))
want = json.load(open('/var/tmp/.lab_tpl.json'))
ok = (d['template']['mappings']['properties'] == want and d['index_patterns'] == ['logs-app-*'] and d['priority'] == 200
      and d['template']['settings'] == {"number_of_shards": 3, "number_of_replicas": 1})
sys.exit(0 if ok else 1)
'''
YMLCHK = r'''import sys
cn = open('/var/tmp/.lab_cn').read().strip()
vals, other = [], []
for ln in open('/srv/es/es-data-4.yml').read().splitlines():
    s = ln.strip()
    if not s or s.startswith('#'):
        continue
    k, _, v = s.partition(':')
    if k.strip() == 'cluster.name':
        vals.append(v.strip().strip('"').strip("'"))
    else:
        other.append(s)
exp = ['node.name: es-data-4', 'node.roles: [ data, ingest ]', 'path.data: /var/lib/elasticsearch', 'path.logs: /var/log/elasticsearch',
       'network.host: 0.0.0.0', 'discovery.seed_hosts: ["192.0.2.11", "192.0.2.12", "192.0.2.13"]']
sys.exit(0 if vals and vals[-1] == cn and len(vals) == 1 and other == exp else 1)
'''

b = SetBuilder(1212, 'Elasticsearch 장애 손연습: 안 뜨는 노드, circuit breaker, 매핑 충돌, 샤드 수 한도, 오래 도는 검색, 못 붙는 노드',
               '상황집 113 에서 다루지 않은 Elasticsearch 장애를 로그·응답·설정 파일로 직접 풀어 봅니다. 이 실습 환경에는 Elasticsearch 가 없어서 실제 출력과 같은 꼴의 파일을 읽고 고칩니다. '
               'sysctl·systemd 설정도 실제 시스템 대신 `/srv/es` 아래에 같은 꼴로 씁니다.',
               'linux', 'Elasticsearch', 154, 130, '🚑',
               [{"title": "Elasticsearch: Bootstrap checks", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/bootstrap-checks.html"},
                {"title": "Elasticsearch: Circuit breaker settings", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/circuit-breaker.html"},
                {"title": "Elasticsearch: Cluster shard limit", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/misc-cluster-settings.html#cluster-shard-limit"},
                {"title": "Elasticsearch: Task management API", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/tasks.html"},
                {"title": "Elasticsearch: Discovery and cluster formation", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/modules-discovery.html"}], 1212)
b.use_case = '새 노드가 뜨지 않거나 클러스터에 붙지 않을 때, 요청이 circuit breaker·샤드 한도에 막힐 때, 색인이 일부 실패하거나 검색 하나가 클러스터를 붙잡고 있을 때 원인을 짚고 바로 손볼 수 있어요.'

b.nt('bootstrap check 에 걸려 안 뜨는 노드 고치기',
     f'새 데이터 노드가 켜지자마자 꺼집니다. 로그는 `{E}/elasticsearch.log`, 노드 설정은 `{E}/elasticsearch.yml` 입니다. '
     '노드가 루프백이 아닌 주소에 붙으면 Elasticsearch 는 운영체제 설정이 충분한지 미리 검사(bootstrap check)하고, 하나라도 모자라면 뜨지 않습니다.\n\n'
     '로그에 나온 실패를 모두 고치세요. 이 실습에서는 실제 `/etc` 대신 아래 파일에 씁니다(디렉터리가 없으면 만듭니다). 필요한 값은 로그에 나온 최솟값 이상으로 둡니다.\n\n'
     f'- 커널 설정(sysctl): `{SYSCTL}` 에 `키 = 값` 한 줄씩. 예: `net.core.somaxconn = 1024`\n'
     f'- 프로세스 한도(systemd): `{OVR}` 의 `[Service]` 아래에 `이름=값`. 열 수 있는 파일 수는 `LimitNOFILE`, 메모리 잠금 한도는 `LimitMEMLOCK`(제한 없음은 `infinity`)',
     '`bootstrap check failure` 줄마다 무엇이 모자란지와 최솟값이 나옵니다. vm 으로 시작하는 값은 커널 설정이고, 파일 수·메모리 잠금은 프로세스 한도입니다. 로그에 없는 항목은 고치지 않아도 됩니다.',
     f"grep 'bootstrap check failure' {E}/elasticsearch.log\nmkdir -p {E}/sysctl.d {E}/systemd/elasticsearch.service.d\n"
     f"echo 'vm.max_map_count = 262144' > {SYSCTL}\n{{ echo '[Service]'\n"
     f"  grep -q 'max file descriptors' {E}/elasticsearch.log && echo 'LimitNOFILE=65535'\n"
     f"  grep -q 'memory is not locked' {E}/elasticsearch.log && echo 'LimitMEMLOCK=infinity'\n}} > {OVR}\ncat {SYSCTL} {OVR}\n\n"
     "# 실제 서버에서는 /etc/sysctl.d/99-elasticsearch.conf 에 쓰고 sysctl --system(또는 sysctl -w)으로 바로 적용한다\n"
     "# systemd 한도는 /etc/systemd/system/elasticsearch.service.d/override.conf 에 쓰고 systemctl daemon-reload 뒤 재시작한다. /etc/security/limits.conf 는 systemd 서비스에는 적용되지 않는다\n"
     "# vm.max_map_count 는 Lucene 이 세그먼트 파일을 메모리에 매핑(mmap)할 수 있는 영역 수다. 컨테이너·k8s 에서는 호스트(노드)에서 올려야 한다",
     SETUP,
     [chk('vm.max_map_count 를 sysctl 파일에 최솟값 이상으로 적었다', py(BOOTCHK) .replace('python3 -', 'python3 - sysctl')),
      chk('로그에 나온 프로세스 한도를 systemd override 의 [Service] 에 적었다', py(BOOTCHK).replace('python3 -', 'python3 - systemd'))])

b.nt('circuit breaker 가 가장 많이 끊은 곳 찾기',
     '검색과 색인이 가끔 `circuit_breaking_exception`(HTTP 429)으로 실패합니다. circuit breaker 는 요청 하나가 힙을 너무 많이 쓸 것 같으면 미리 끊어 노드가 메모리 부족으로 죽는 것을 막습니다. '
     f'`{E}/nodes_breaker.json` 은 `GET _nodes/stats/breaker` 의 응답입니다.\n\n'
     '`parent`(전체 합)를 뺀 브레이커 중 노드가 켜진 뒤로 **끊은 횟수(`tripped`)가 가장 많은** 것을 `노드이름 브레이커이름` 한 줄로 `/tmp/breaker.txt` 에 쓰세요. 예: `es-data-2 request`',
     '`nodes` 아래 노드마다 `name` 과 `breakers` 가 있습니다. `grep -E` 로 노드 이름, 브레이커 이름, `tripped` 줄만 골라 보면 한눈에 비교할 수 있습니다.',
     f"python3 - <<'EOF' > /tmp/breaker.txt\nimport json\nd = json.load(open('{E}/nodes_breaker.json'))\n"
     "rows = [(b['tripped'], n['name'], k) for n in d['nodes'].values() for k, b in n['breakers'].items() if k != 'parent']\n"
     "t, name, br = max(rows)\nprint(name, br)\nEOF\ncat /tmp/breaker.txt\n\n"
     "# fielddata: text 필드에 fielddata=true 로 집계·정렬할 때. keyword 필드로 바꾼다\n"
     "# request: 한 요청의 집계 구조(버킷이 아주 많은 terms 등). size 를 줄이거나 composite 집계로 나눠 받는다\n"
     "# in_flight_requests: 들어오는 요청 본문 크기 합. 너무 큰 _bulk 를 나눠 보낸다. 한도를 올리는 것은 마지막 수단이다",
     SETUP,
     [chk('노드와 브레이커 이름이 맞다', same('/tmp/breaker.txt', '/var/tmp/.lab_breaker'))])

b.nt('매핑 충돌로 실패하는 필드를 다음 인덱스부터 고치기',
     f'로그 적재기의 기록 `{E}/indexer.log` 에 같은 이유로 실패한 문서가 계속 나옵니다. 한 서비스가 숫자로 정한 필드에 글자를 보내고 있고, 그 값도 버리지 않고 남기기로 했습니다.\n\n'
     f'실패하는 필드를 찾아, 하루마다 새 인덱스에 붙는 템플릿 `{E}/logs-template.json` 에서 그 필드의 타입을 `keyword` 로 바꾸세요. 다른 필드와 설정은 그대로 두고 JSON 형식이 깨지면 안 됩니다.',
     '실패 줄의 `failed to parse field [...]` 에 필드 경로가 나옵니다. `a.b` 경로는 매핑에서 `a` 의 `properties` 안의 `b` 입니다.',
     f"grep -o 'failed to parse field \\[[^]]*\\]' {E}/indexer.log | sort | uniq -c\n"
     f"python3 - <<'EOF'\nimport json, re\nlog = open('{E}/indexer.log').read()\nob, fl = re.search(r'failed to parse field \\[([^]]+)\\]', log).group(1).split('.')\n"
     f"t = json.load(open('{E}/logs-template.json'))\nt['template']['mappings']['properties'][ob]['properties'][fl] = {{'type': 'keyword'}}\n"
     f"json.dump(t, open('{E}/logs-template.json', 'w'), indent=2)\nEOF\ncat {E}/logs-template.json\n\n"
     "# 이미 만든 인덱스의 필드 타입은 바꿀 수 없다. 템플릿을 고치고 rollover(또는 다음 날 인덱스)부터 적용되며, 지난 인덱스가 필요하면 새 매핑으로 reindex 한다\n"
     "# 같은 alias 로 묶인 인덱스끼리 한 필드가 long 과 keyword 로 다르면 그 필드의 집계·정렬이 어긋난다. 가능하면 보내는 쪽에서 값을 고친다",
     SETUP,
     [chk('그 필드만 keyword 로 바뀌고 나머지 매핑은 그대로다', py(MAPCHK)),
      chk('JSON 이 올바르다', f"python3 -m json.tool {E}/logs-template.json >/dev/null 2>&1")])

b.nt('샤드 수 한도에 걸려 인덱스를 못 만들 때',
     f'새 인덱스를 만들려는데 `{E}/create_error.json` 오류가 납니다. 데이터 노드가 3대라서 한도는 노드당 1,000개(`cluster.max_shards_per_node` 기본값) × 3 = 3,000 개입니다. '
     f'`{E}/cat_indices.txt` 는 `GET _cat/indices?v&h=health,status,index,pri,rep,docs.count,store.size` 의 출력입니다.\n\n'
     '먼저 문서가 하나도 없는(`docs.count` 가 0) 인덱스를 정리하려 합니다. 이 인덱스들이 차지하는 샤드 수(primary 와 replica 를 모두 센 수)를 `/tmp/empty_shards.txt` 에 숫자 하나로 쓰세요.',
     '한 인덱스의 샤드 수는 `pri × (1 + rep)` 입니다. 머리글 줄을 빼고 `awk` 로 docs.count 칸이 0 인 줄만 더하세요.',
     f"awk 'NR > 1 && $6 == 0 {{s += $4 * (1 + $5)}} END {{print s + 0}}' {E}/cat_indices.txt > /tmp/empty_shards.txt\ncat /tmp/empty_shards.txt\n\n"
     "# replica 도 한도에 들어간다. 빈 인덱스·아주 작은 일별 인덱스가 많으면 샤드만 늘어 힙과 클러스터 상태를 잡아먹는다\n"
     "# 지우기 전 목록을 꼭 확인하고, 작은 일별 인덱스는 월별로 합치거나(reindex) 샤드 1개로 줄인다(shrink). 한도를 올리는 것은 마지막 수단이다",
     SETUP,
     [chk('샤드 수를 하나 썼다', '[ -s /tmp/empty_shards.txt ] && [ "$(grep -c . /tmp/empty_shards.txt)" = 1 ]'),
      chk('빈 인덱스의 샤드 수가 맞다', same('/tmp/empty_shards.txt', '/var/tmp/.lab_empty'))])

b.nt('오래 도는 검색 하나를 찾아 취소 명령 만들기',
     f'검색 하나가 몇 분째 돌며 데이터 노드 CPU 를 붙잡고 있습니다. `{E}/tasks.json` 은 `GET _tasks?actions=*search*&detailed` 의 응답입니다(노드별로 지금 도는 작업 목록). '
     '데이터 노드의 `[phase/query]` 작업은 조정 노드의 검색 작업이 나눠 보낸 하위 작업이라 `parent_task_id` 가 있고, 위쪽 작업을 취소하면 함께 멈춥니다.\n\n'
     '하위 작업이 아닌 검색 작업 중, 아직 취소 요청이 들어가지 않은(`cancelled` 가 `false`) 것으로 **가장 오래 돈** 작업을 취소하는 `curl` 명령을 **한 줄**로 `/tmp/cancel.txt` 에 쓰세요(실행하지 않습니다). '
     '작업 ID 는 `노드ID:번호` 꼴이고 취소는 `POST localhost:9200/_tasks/작업ID/_cancel` 입니다.',
     '`nodes` 아래 노드마다 `tasks` 사전이 있고, 키가 곧 작업 ID 입니다. `running_time_in_nanos` 가 돈 시간입니다. `parent_task_id` 가 있는 것과 `cancelled` 가 true 인 것은 뺍니다.',
     f"id=$(python3 - <<'EOF'\nimport json\nd = json.load(open('{E}/tasks.json'))\n"
     "ts = [(t['running_time_in_nanos'], k) for n in d['nodes'].values() for k, t in n['tasks'].items() if 'parent_task_id' not in t and not t['cancelled']]\n"
     "print(max(ts)[1])\nEOF\n)\necho \"curl -X POST \\\"localhost:9200/_tasks/$id/_cancel\\\"\" > /tmp/cancel.txt\ncat /tmp/cancel.txt\n\n"
     "# description 의 source 를 보면 왜 느린지 짐작할 수 있다(앞에 * 가 붙은 wildcard, 버킷이 아주 많은 집계 등)\n"
     "# 취소는 작업이 다음 확인 지점에 닿아야 멈춘다. cancelled: true 인데 계속 보이면 조금 기다린다. 같은 검색이 또 오지 않게 search.default_search_timeout 이나 앱의 timeout 을 둔다",
     SETUP,
     joined('/tmp/cancel.txt', [
         chk('주석이 아닌 명령이 한 줄이다', '[ "$(grep -cvE "^[[:space:]]*(#|$)" /tmp/cancel.txt)" = 1 ]'),
         chk('curl 로 POST 를 보낸다', 'grep -vE "^[[:space:]]*#" /tmp/cancel.txt | grep -E "(^|[[:space:]])curl[[:space:]]" | grep -qE "(-X[[:space:]]*|--request[[:space:]=]+)[\\"\x27]?POST"'),
         chk('그 작업의 _cancel 주소다', '[ -s /var/tmp/.lab_task ] && grep -vE "^[[:space:]]*#" /tmp/cancel.txt | grep -qE "localhost:9200/_tasks/$(cat /var/tmp/.lab_task)/_cancel([\\"\x27[:space:]?]|$)"'),
         chk('작업 하나만 취소하고 다른 명령을 잇지 않는다', 'l=$(grep -vE "^[[:space:]]*#" /tmp/cancel.txt); [ "$(printf "%s\\n" "$l" | grep -o _cancel | grep -c .)" = 1 ] && [ "$(printf "%s\\n" "$l" | grep -o "_tasks/" | grep -c .)" = 1 ] && ! printf "%s\\n" "$l" | grep -qE ";|&&|[|]"'),
     ]))

b.nt('클러스터에 붙지 못하는 새 노드',
     f'새로 띄운 `es-data-4` 가 마스터를 찾지 못한다는 경고만 남기고 클러스터에 붙지 않습니다. 로그는 `{E}/es-data-4.log`, 설정은 `{E}/es-data-4.yml` 입니다. '
     '마스터 노드(192.0.2.11~13)에는 접속이 됩니다.\n\n'
     '이 노드가 기존 클러스터에 붙도록 설정을 고치세요. `cluster.name` 이 적용되는 줄은 하나만 두고, 다른 설정은 그대로 둡니다.',
     '`PeerFinder` 경고 줄 끝에 상대(remote)와 이 노드(local)가 각각 어떤 클러스터 이름을 쓰는지 나옵니다. `cluster.name` 을 적지 않으면 기본값 `elasticsearch` 가 쓰입니다.',
     f"grep -o 'remote cluster name \\[[^]]*\\] does not match local cluster name \\[[^]]*\\]' {E}/es-data-4.log | sort -u\n"
     f"cn=$(grep -o 'remote cluster name \\[[^]]*\\]' {E}/es-data-4.log | head -1 | sed 's/.*\\[//; s/\\]//')\n"
     f"sed -i -E \"s/^#?cluster\\.name:.*/cluster.name: $cn/\" {E}/es-data-4.yml\ncat {E}/es-data-4.yml\n\n"
     "# 노드는 cluster.name 이 같은 노드끼리만 클러스터를 이룬다. 이름을 바꾸면 노드를 다시 시작해야 한다\n"
     "# 처음 클러스터를 만들 때만 cluster.initial_master_nodes 를 쓴다. 기존 클러스터에 붙는 새 노드에 넣으면 따로 새 클러스터를 만들 수 있다",
     SETUP,
     [chk('cluster.name 이 한 줄이고 기존 클러스터 이름이다', py(YMLCHK))])

b.fill('재부팅 없이 커널 값을 바로 바꾸기',
       '파일에 적은 값은 다음 부팅(또는 `sysctl --system`)부터 적용됩니다. 지금 바로 노드를 띄우려고 실행 중인 커널 값을 바꾸려 합니다. 빈칸에 들어갈 옵션은?',
       '파일을 거치지 않고 실행 중인 값에 바로 적용하는 옵션입니다.',
       'sysctl {0} vm.max_map_count=262144',
       ['-w', '-p', '-a', '--system'], [0],
       '`sysctl -w 키=값` 은 실행 중인 커널 값을 바로 바꾸지만 재부팅하면 사라집니다. 그래서 `/etc/sysctl.d/` 의 파일에도 함께 적어 둡니다. '
       '`-p 파일` 은 파일의 값을 읽어 적용하므로 여기서는 `vm.max_map_count=262144` 라는 파일을 찾다가 실패합니다. `-a` 는 모든 값을 보여 주기만 하고, `--system` 은 `/etc/sysctl.d/` 등의 설정 파일을 모두 다시 읽어 적용할 뿐 뒤에 적은 키=값은 쓰지 않습니다.')

b.choice('앞에 * 가 붙은 와일드카드 검색이 느린 이유',
         '위 `_tasks` 응답에서 오래 도는 검색 중에는 `{"wildcard": {"message": {"value": "*timeout*"}}}` 같은 질의가 있습니다. 이런 검색이 유난히 느린 이유로 가장 알맞은 것은?',
         '역색인의 토큰은 사전처럼 앞글자 순으로 정렬되어 있습니다.',
         ['앞이 정해지지 않아 정렬된 토큰 사전에서 거의 모든 토큰을 맞춰 봐야 한다',
          '와일드카드 질의는 replica 샤드를 쓰지 못하고 primary 샤드에서만 돌기 때문이다',
          '와일드카드 질의는 결과를 모두 힙에 올린 뒤 점수를 매겨야 끝나기 때문이다',
          '와일드카드 질의는 refresh 를 기다려야 해서 새 세그먼트가 생길 때마다 다시 돈다'], 0,
         '토큰 사전은 정렬되어 있어 `time*` 처럼 앞이 정해지면 그 구간만 보면 되지만, `*timeout*` 은 모든 토큰을 훑어야 합니다. 토큰이 많은 `message` 같은 필드에서 특히 무겁습니다. '
         '단어 단위로 찾으면 되는 경우는 `match` 를 쓰고, 부분 문자열 검색이 꼭 필요하면 `wildcard` 필드 타입이나 n-gram 분석기를 씁니다. '
         '`search.allow_expensive_queries: false` 로 이런 질의를 막을 수도 있습니다. replica 사용·힙·refresh 는 이 느림과 관계가 없습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''grep 'bootstrap check failure' /srv/es/elasticsearch.log

# vm.max_map_count 는 커널 설정이다
echo 'vm.max_map_count = 262144' > /srv/es/sysctl.d/99-elasticsearch.conf

# 프로세스 한도를 적는다. max file descriptors 는 LimitNOFILE, memory is not locked 는 LimitMEMLOCK 이다. 로그에 없는 것은 빼도 된다
mkdir -p /srv/es/systemd/elasticsearch.service.d
cat > /srv/es/systemd/elasticsearch.service.d/override.conf <<'EOF'
[Service]
LimitNOFILE=65535
LimitMEMLOCK=infinity
EOF

# 실제 서버에서는 /etc/sysctl.d/99-elasticsearch.conf 에 쓰고 sysctl --system(또는 sysctl -w)으로 바로 적용한다
# systemd 한도는 /etc/systemd/system/elasticsearch.service.d/override.conf 에 쓰고 systemctl daemon-reload 뒤 재시작한다. /etc/security/limits.conf 는 systemd 서비스에는 적용되지 않는다
# vm.max_map_count 는 Lucene 이 세그먼트 파일을 메모리에 매핑(mmap)할 수 있는 영역 수다. 컨테이너·k8s 에서는 호스트(노드)에서 올려야 한다''',
    2: EX + '''# 노드 이름, 브레이커 이름, 끊은 횟수만 본다
grep -E '"name"|"(request|fielddata|in_flight_requests|parent)": |"tripped"' /srv/es/nodes_breaker.json

# parent 를 빼고 tripped 가 가장 큰 곳을 적는다

echo 'es-data-1 fielddata' > /tmp/breaker.txt

# fielddata: text 필드에 fielddata=true 로 집계·정렬할 때. keyword 필드로 바꾼다
# request: 한 요청의 집계 구조(버킷이 아주 많은 terms 등). size 를 줄이거나 composite 집계로 나눠 받는다
# in_flight_requests: 들어오는 요청 본문 크기 합. 너무 큰 _bulk 를 나눠 보낸다. 한도를 올리는 것은 마지막 수단이다''',
    3: EX + '''# 실패한 필드와 횟수를 본다
grep -o 'failed to parse field \\[[^]]*\\] of type \\[[^]]*\\]' /srv/es/indexer.log | sort | uniq -c

# http.status 는 http 아래의 status 이다. 글자도 받도록 타입을 바꾼다
```edit /srv/es/logs-template.json
             "status": {
-              "type": "long"
+              "type": "keyword"
```

python3 -m json.tool /srv/es/logs-template.json

# 이미 만든 인덱스의 필드 타입은 바꿀 수 없다. 템플릿을 고치고 rollover(또는 다음 날 인덱스)부터 적용되며, 지난 인덱스가 필요하면 새 매핑으로 reindex 한다
# 같은 alias 로 묶인 인덱스끼리 한 필드가 long 과 keyword 로 다르면 그 필드의 집계·정렬이 어긋난다. 가능하면 보내는 쪽에서 값을 고친다''',
    4: EX + '''# docs.count 는 여섯째 열이다. 0 인 줄만 본다
awk '$6 == 0' /srv/es/cat_indices.txt

# 인덱스 하나의 샤드 수는 pri x (1 + rep) 이다. 넷째와 다섯째 열로 곱해 모두 더한다
awk '$6 == 0 {s += $4 * (1 + $5)} END {print s}' /srv/es/cat_indices.txt

echo 368 > /tmp/empty_shards.txt

# replica 도 한도에 들어간다. 빈 인덱스·아주 작은 일별 인덱스가 많으면 샤드만 늘어 힙과 클러스터 상태를 잡아먹는다
# 지우기 전 목록을 꼭 확인하고, 작은 일별 인덱스는 월별로 합치거나(reindex) 샤드 1개로 줄인다(shrink). 한도를 올리는 것은 마지막 수단이다''',
    5: EX + '''# 작업 ID, 돈 시간, 취소 여부, 부모 작업만 본다
grep -E '^ +"[^"]*:[0-9]+": |running_time|"cancelled"|parent_task_id' /srv/es/tasks.json

# parent_task_id 가 없고 cancelled 가 false 인 것 중 running_time_in_nanos 가 가장 큰 작업의 ID 를 쓴다

echo 'curl -X POST "localhost:9200/_tasks/l12iC93GCgGjh7c81onv92:111477/_cancel"' > /tmp/cancel.txt

# description 의 source 를 보면 왜 느린지 짐작할 수 있다(앞에 * 가 붙은 wildcard, 버킷이 아주 많은 집계 등)
# 취소는 작업이 다음 확인 지점에 닿아야 멈춘다. cancelled: true 인데 계속 보이면 조금 기다린다. 같은 검색이 또 오지 않게 search.default_search_timeout 이나 앱의 timeout 을 둔다''',
    6: EX + '''# 마스터(remote)와 이 노드(local)의 클러스터 이름이 다르다
grep -o 'remote cluster name \\[[^]]*\\] does not match local cluster name \\[[^]]*\\]' /srv/es/es-data-4.log | sort -u

# 마스터 쪽 이름으로 맞춘다. 주석이면 # 를 지우고, 이름이 틀렸으면 이름을 고친다
```edit /srv/es/es-data-4.yml
-#cluster.name: es-main
+cluster.name: es-main
```

grep cluster.name /srv/es/es-data-4.yml

# 노드는 cluster.name 이 같은 노드끼리만 클러스터를 이룬다. 이름을 바꾸면 노드를 다시 시작해야 한다
# 처음 클러스터를 만들 때만 cluster.initial_master_nodes 를 쓴다. 기존 클러스터에 붙는 새 노드에 넣으면 따로 새 클러스터를 만들 수 있다''',
})

if __name__ == '__main__':
    preview(b)
