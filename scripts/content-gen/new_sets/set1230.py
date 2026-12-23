import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1230: Elasticsearch 단원 154(장애) 실습 — 운영 작업(롤링 재시작, reindex, 키·역할 관리) 뒤에 남은 장애를 푼다. 1212 뒤에 둔다.
# 근거: gap_middleware.md 의 Elasticsearch 실습 부족, 장애 단원 154 는 113·1212 두 세트뿐. 76:7·11 은 재시작 전 할당 끄기를 퀴즈로만 다뤘다.
# 샌드박스 linux: Elasticsearch 는 없다. 1·2 는 클러스터 설정과 작업(task)을 기억하는 작은 흉내 서버(127.0.0.1:9200)에 curl 로 직접 PUT·POST 하고,
#   3~5 는 실제 API 응답과 같은 꼴의 파일을 읽고 고친다. 값은 setup 마다 무작위이고 기대값은 /var/tmp/.lab_answer 에 남긴다
#   (서버 상태는 /var/tmp/.es_cluster.json. 학습자가 root 라 읽고 고칠 수 있지만 위협 모델 안이다).
# 비교한 세트: 113(health·미할당 샤드·explain 판정자 이름·읽기 전용 블록 해제 명령 적기·오래된 인덱스 삭제), 76:7·8·11(재시작 때 할당 끄기 퀴즈, 리밸런싱 속도),
#   1212(bootstrap check, breaker, 매핑 충돌, 샤드 한도, 오래 도는 검색 취소, 못 붙는 노드), 1211(스냅샷·alias), 1115(_bulk 실패·거절, 힙),
#   1019(ILM). 겹치지 않는 각도: transient 가 persistent 를 덮어 계속 막힌 할당을 서버에 직접 풀기, 느린 reindex 남은 시간과 rethrottle,
#   만료·무효화된 API 키를 키 ID 로 찾기(교체한 키와 이름이 같은 함정), 403 을 가장 좁은 권한으로 고치기, 복구 남은 시간 계산,
#   롤링 재시작 순서, 지연 할당(delayed_timeout).

SERVER = r'''
import json, time, re, sys, traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs
ST = '/var/tmp/.es_cluster.json'
KNOWN = ['cluster.routing.allocation.enable', 'cluster.routing.rebalance.enable', 'indices.recovery.max_bytes_per_sec',
         'cluster.routing.allocation.disk.watermark.low', 'cluster.routing.allocation.disk.watermark.high', 'cluster.routing.allocation.disk.watermark.flood_stage',
         'cluster.routing.allocation.node_concurrent_recoveries', 'action.destructive_requires_name', 'cluster.max_shards_per_node']
ENABLE = ('all', 'primaries', 'new_primaries', 'none')
TOKEN = sys.argv[1] if len(sys.argv) > 1 else ''
# 경로마다 아는 URL 파라미터(ES 8 에서 유효한 것). pretty·human·error_trace 는 어디서나 받는다.
# 구현한 것: flat_settings, include_defaults, actions, detailed, group_by, requests_per_second, health 의 wait_for_status(기다리지 않고 바로 판정).
# 나머지는 받기만 하고 결과를 바꾸지 않는다(이 흉내 클러스터는 상태가 저절로 바뀌지 않아 기다릴 일이 없다)
GLOBAL = {'pretty', 'human', 'error_trace'}
PARAMS = {'root': set(),
          'health': {'wait_for_status', 'timeout', 'master_timeout', 'level', 'local', 'wait_for_nodes', 'wait_for_active_shards', 'wait_for_events',
                     'wait_for_no_relocating_shards', 'wait_for_no_initializing_shards', 'expand_wildcards'},
          'settings': {'flat_settings', 'include_defaults', 'master_timeout', 'timeout', 'local'},
          'explain': {'include_disk_info', 'include_yes_decisions', 'master_timeout'},
          'tasks': {'actions', 'detailed', 'group_by', 'nodes', 'parent_task_id', 'wait_for_completion', 'timeout'},
          'task': {'wait_for_completion', 'timeout'},
          'rethrottle': {'requests_per_second'}}
DEFAULTS = {'cluster.routing.allocation.enable': 'all', 'cluster.routing.rebalance.enable': 'all', 'indices.recovery.max_bytes_per_sec': '40mb',
            'cluster.routing.allocation.disk.watermark.low': '85%', 'cluster.routing.allocation.disk.watermark.high': '90%',
            'cluster.routing.allocation.disk.watermark.flood_stage': '95%', 'cluster.routing.allocation.node_concurrent_recoveries': '2',
            'action.destructive_requires_name': 'true', 'cluster.max_shards_per_node': '1000'}


class E(Exception):
    def __init__(self, st, typ, reason):
        Exception.__init__(self, reason); self.st, self.typ, self.reason = st, typ, reason


def load():
    return json.load(open(ST))


def save(s):
    json.dump(s, open(ST, 'w'), indent=2)


def flat(d, pre=''):
    out = {}
    for k, v in d.items():
        if isinstance(v, dict):
            out.update(flat(v, pre + k + '.'))
        else:
            out[pre + k] = v
    return out


def nest(d):
    out = {}
    for k, v in sorted(d.items()):
        cur = out
        ps = k.split('.')
        for p in ps[:-1]:
            cur = cur.setdefault(p, {})
        cur[ps[-1]] = v
    return out


def enable(s):
    k = 'cluster.routing.allocation.enable'
    return s['transient'].get(k, s['persistent'].get(k, 'all'))


def health(s):
    blocked = enable(s) != 'all'
    un = s['unassigned'] if blocked else 0
    tot = s['primaries'] * 2
    return {"cluster_name": "logs-prod", "status": "yellow" if un else "green", "timed_out": False, "number_of_nodes": 3, "number_of_data_nodes": 3,
            "active_primary_shards": s['primaries'], "active_shards": tot - un, "relocating_shards": 0, "initializing_shards": 0, "unassigned_shards": un,
            "delayed_unassigned_shards": 0, "number_of_pending_tasks": 0, "number_of_in_flight_fetch": 0, "task_max_waiting_in_queue_millis": 0,
            "active_shards_percent_as_number": round((tot - un) * 100.0 / tot, 1)}


def task_obj(tid, t):
    node, num = tid.split(':')
    return {"node": node, "id": int(num), "type": "transport", "action": "indices:data/write/reindex", "status": t['status'], "description": t['description'],
            "start_time_in_millis": t['start'], "running_time_in_nanos": t['running'], "cancellable": True, "cancelled": False, "headers": {}}


def by_node(s, ids):
    nodes = {}
    for tid in ids:
        t = s['tasks'][tid]
        n = nodes.setdefault(tid.split(':')[0], {"name": t['node_name'], "roles": ["data", "ingest", "master"], "tasks": {}})
        n['tasks'][tid] = task_obj(tid, t)
    return {"nodes": nodes}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def send(self, code, obj, pretty=True):
        if isinstance(obj, str):
            b, ct = obj.encode(), 'text/plain; charset=UTF-8'
        else:
            b, ct = (json.dumps(obj, indent=2 if pretty else None) + '\n').encode(), 'application/json'
        self.send_response(code); self.send_header('Content-Type', ct); self.send_header('Content-Length', str(len(b))); self.send_header('X-Lab-Token', TOKEN); self.end_headers()
        self.wfile.write(b)

    def any(self):
        u = urlsplit(self.path); qs = parse_qs(u.query, keep_blank_values=True)
        parts = [x for x in u.path.split('/') if x]
        n = int(self.headers.get('Content-Length') or 0); raw = self.rfile.read(n) if n else b''
        pretty = 'pretty' in qs
        m = self.command
        try:
            if raw.strip() and 'json' not in (self.headers.get('Content-Type') or '').lower():
                # ES 8 은 본문의 Content-Type 을 검사한다. curl -d 에 헤더를 안 주면 application/x-www-form-urlencoded 로 간다
                return self.send(406, {"error": "Content-Type header [%s] is not supported" % (self.headers.get('Content-Type') or ''), "status": 406}, pretty)
            try:
                body = json.loads(raw) if raw.strip() else {}
            except ValueError as e:
                raise E(400, 'x_content_parse_exception', 'Failed to parse request body: %s' % e)
            s = load()
            kind = ('root' if not parts else 'health' if parts == ['_cluster', 'health'] else 'settings' if parts == ['_cluster', 'settings'] else
                    'explain' if parts == ['_cluster', 'allocation', 'explain'] else 'tasks' if parts == ['_tasks'] else
                    'task' if len(parts) == 2 and parts[0] == '_tasks' else 'rethrottle' if len(parts) == 3 and parts[0] == '_reindex' else None)
            bad = sorted(k for k in qs if k not in GLOBAL and k not in PARAMS.get(kind, ()))
            if kind and bad:
                raise E(400, 'illegal_argument_exception', 'request [%s] contains unrecognized parameter%s: %s' % (u.path, 's' if len(bad) > 1 else '', ', '.join('[%s]' % k for k in bad)))
            if not parts:
                return self.send(200, {"name": "es-master-1", "cluster_name": "logs-prod", "version": {"number": "8.15.0"}, "tagline": "You Know, for Search"}, pretty)
            if parts == ['_cluster', 'health']:
                h = health(s)
                w = qs.get('wait_for_status', [None])[0]
                if w is not None:
                    rank = {'green': 0, 'yellow': 1, 'red': 2}
                    if w not in rank:
                        raise E(400, 'illegal_argument_exception', 'unknown cluster health status [%s]' % w)
                    if rank[h['status']] > rank[w]:
                        # 진짜 ES 는 timeout(기본 30s)까지 기다린 뒤 timed_out 과 408 로 답한다. 이 흉내는 상태가 저절로 바뀌지 않아 바로 답한다
                        h['timed_out'] = True
                        return self.send(408, h, pretty)
                return self.send(200, h, pretty)
            if parts == ['_cluster', 'settings']:
                if m == 'GET':
                    f = qs.get('flat_settings', ['false'])[0] in ('', 'true')
                    out = {k: (s[k] if f else nest(s[k])) for k in ('persistent', 'transient')}
                    if qs.get('include_defaults', ['false'])[0] in ('', 'true'):
                        dfl = {k: v for k, v in DEFAULTS.items() if k not in s['persistent'] and k not in s['transient']}
                        out['defaults'] = dfl if f else nest(dfl)
                    return self.send(200, out, pretty)
                if m != 'PUT':
                    raise E(405, 'method_not_allowed', 'Incorrect HTTP method for uri [%s] and method [%s], allowed: [PUT, GET]' % (u.path, m))
                if not isinstance(body, dict) or not body or set(body) - {'persistent', 'transient'}:
                    raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: no settings to update;')
                changed = {}
                for layer in ('persistent', 'transient'):
                    if layer not in body:
                        continue
                    if not isinstance(body[layer], dict):
                        raise E(400, 'x_content_parse_exception', '[%s] must be an object' % layer)
                    fl = flat(body[layer])
                    for k, v in fl.items():
                        if k.endswith('*'):
                            if v is not None:
                                raise E(400, 'illegal_argument_exception', 'Can not set wildcard setting [%s]' % k)
                            continue
                        if k not in KNOWN:
                            raise E(400, 'illegal_argument_exception', '%s setting [%s], not recognized' % (layer, k))
                        if k == 'cluster.routing.allocation.enable' and v is not None and str(v).lower() not in ENABLE:
                            raise E(400, 'illegal_argument_exception', 'Illegal allocation.enable value [%s]' % str(v).upper())
                    new = dict(s[layer])
                    for k, v in fl.items():
                        if k.endswith('*'):
                            for x in [x for x in new if x.startswith(k[:-1])]:
                                del new[x]
                        elif v is None:
                            new.pop(k, None)
                        else:
                            new[k] = str(v).lower() if k == 'cluster.routing.allocation.enable' else str(v)
                    changed[layer] = nest({k: new[k] for k, v in fl.items() if v is not None and not k.endswith('*')})
                    s[layer] = new
                save(s)
                return self.send(200, {"acknowledged": True, "persistent": changed.get('persistent', {}), "transient": changed.get('transient', {})}, pretty)
            if parts == ['_cluster', 'allocation', 'explain']:
                if enable(s) == 'all':
                    raise E(400, 'illegal_argument_exception', 'No shard was specified in the request which means the response should explain a randomly-chosen unassigned shard, but there are no unassigned shards in this cluster.')
                v = enable(s)
                why = ('no allocations are allowed due to cluster setting [cluster.routing.allocation.enable=none]' if v == 'none' else
                       'replica allocations are forbidden due to cluster setting [cluster.routing.allocation.enable=%s]' % v)
                return self.send(200, {"index": s['index'], "shard": 0, "primary": False, "current_state": "unassigned",
                                       "unassigned_info": {"reason": "NODE_LEFT", "at": "2026-12-15T01:12:40.112Z", "details": "node_left [es-data-2]", "last_allocation_status": "no_attempt"},
                                       "can_allocate": "no",
                                       "allocate_explanation": "Elasticsearch isn't allowed to allocate this shard to any of the nodes in the cluster. Choose a node to which you expect this shard to be allocated, find this node in the node-by-node explanation, and address the reasons which prevent Elasticsearch from allocating this shard there.",
                                       "node_allocation_decisions": [{"node_name": nn, "node_decision": "no", "deciders": [{"decider": "enable", "decision": "NO", "explanation": why}]}
                                                                     for nn in ('es-data-1', 'es-data-2', 'es-data-3')]}, pretty)
            if parts == ['_tasks']:
                acts = qs.get('actions', ['*'])[0]
                ids = sorted(s['tasks']) if re.search(acts.replace('*', '.*'), 'indices:data/write/reindex') else []
                g = qs.get('group_by', ['nodes'])[0]
                if g == 'nodes':
                    return self.send(200, by_node(s, ids), pretty)
                if g == 'parents':
                    return self.send(200, {"tasks": {tid: task_obj(tid, s['tasks'][tid]) for tid in ids}}, pretty)
                if g == 'none':
                    return self.send(200, {"tasks": [task_obj(tid, s['tasks'][tid]) for tid in ids]}, pretty)
                raise E(400, 'illegal_argument_exception', 'No enum constant org.elasticsearch.action.admin.cluster.node.tasks.list.ListTasksResponse.GroupBy.%s' % g.upper())
            if len(parts) == 2 and parts[0] == '_tasks':
                if parts[1] not in s['tasks']:
                    raise E(404, 'resource_not_found_exception', 'task [%s] isn\'t running and hasn\'t stored its results' % parts[1])
                return self.send(200, {"completed": False, "task": task_obj(parts[1], s['tasks'][parts[1]])}, pretty)
            if len(parts) == 3 and parts[0] == '_reindex' and parts[2] == '_rethrottle':
                if m != 'POST':
                    raise E(405, 'method_not_allowed', 'Incorrect HTTP method for uri [%s] and method [%s], allowed: [POST]' % (u.path, m))
                if parts[1] not in s['tasks']:
                    raise E(404, 'resource_not_found_exception', 'task [%s] is missing' % parts[1])
                if 'requests_per_second' not in qs:
                    raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: requests_per_second must be set;')
                raw_v = qs['requests_per_second'][0]
                try:
                    rps = float(raw_v)
                except ValueError:
                    raise E(400, 'illegal_argument_exception', '[requests_per_second] must be a float greater than 0. Use -1 to disable throttling.')
                if rps <= 0 and rps != -1:
                    raise E(400, 'illegal_argument_exception', '[requests_per_second] must be a float greater than 0. Use -1 to disable throttling.')
                st = s['tasks'][parts[1]]['status']
                st['requests_per_second'] = -1.0 if rps == -1 else rps
                st['throttled_until_millis'] = 0
                save(s)
                return self.send(200, by_node(s, [parts[1]]), pretty)
            raise E(400, 'illegal_argument_exception', 'no handler found for uri [%s] and method [%s]' % (u.path, m))
        except E as e:
            return self.send(e.st, {"error": {"root_cause": [{"type": e.typ, "reason": e.reason}], "type": e.typ, "reason": e.reason}, "status": e.st}, pretty)
        except Exception as e:
            traceback.print_exc()
            r = '%s: %s' % (type(e).__name__, e)
            return self.send(500, {"error": {"root_cause": [{"type": "exception", "reason": r}], "type": "exception", "reason": r}, "status": 500}, pretty)

    do_GET = do_POST = do_PUT = do_DELETE = do_HEAD = any


ThreadingHTTPServer.allow_reuse_address = True
ThreadingHTTPServer(('127.0.0.1', 9200), H).serve_forever()
'''

# 앞의 서버(세트 1213·1214 의 서버 포함)를 pid 파일과 명령줄로 찾아 끄고, 새 서버가 자기 토큰으로 답할 때까지 기다린다(옛 서버가 남아 답하는 것을 막는다)
START = r'''
import subprocess, time, urllib.request, os, signal, secrets
pids = set()
try:
    pids.add(int(open('/var/tmp/.es_pid').read()))
except Exception:
    pass
for d in os.listdir('/proc'):
    if d.isdigit():
        try:
            if b'/srv/es/bin/es_server.py' in open('/proc/%s/cmdline' % d, 'rb').read():
                pids.add(int(d))
        except Exception:
            pass
pids.discard(os.getpid())
for pid in pids:
    try:
        os.kill(pid, signal.SIGTERM)
    except Exception:
        pass
if pids:
    time.sleep(0.3)
os.makedirs('/srv/es/bin', exist_ok=True)
open('/srv/es/bin/es_server.py', 'w').write(SERVER_SRC)
TOKEN = secrets.token_hex(8)
p = subprocess.Popen(['python3', '/srv/es/bin/es_server.py', TOKEN], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
open('/var/tmp/.es_pid', 'w').write(str(p.pid))
for i in range(100):
    try:
        if urllib.request.urlopen('http://127.0.0.1:9200/', timeout=1).headers.get('X-Lab-Token') == TOKEN:
            break
    except Exception:
        pass
    if p.poll() is not None:
        raise SystemExit('es server exited')
    time.sleep(0.1)
else:
    raise SystemExit('es server did not start')
'''.replace('SERVER_SRC', repr(SERVER))


def setup(code, server=False):
    prog = ("import json, os, random, shutil, base64, math\nshutil.rmtree('/srv/es', ignore_errors=True); os.makedirs('/srv/es')\n"
            "r = random.Random()\n" + code + (START if server else ''))
    return (f"rm -rf /tmp/*.txt /tmp/*.json /tmp/*.sh /var/tmp/.lab_* /var/tmp/.es_cluster.json; echo {base64.b64encode(prog.encode()).decode()} | base64 -d > /var/tmp/.lab_setup.py "
            "&& python3 /var/tmp/.lab_setup.py; rc=$?; rm -f /var/tmp/.lab_setup.py; exit $rc")


def py(code):
    return f"echo {base64.b64encode(code.encode()).decode()} | base64 -d | python3 - >/dev/null 2>&1"


def one_value(f):
    return (f'[ -s /var/tmp/.lab_answer ] && [ -s {f} ] && [ "$(grep -c . {f})" = 1 ] && '
            f'[ "$(grep . {f} | tr -d " \\t")" = "$(cat /var/tmp/.lab_answer)" ]')


def same(f):
    return f'[ -s /var/tmp/.lab_answer ] && [ "$(sed "s/[ \\t]*$//" {f} 2>/dev/null | grep .)" = "$(grep . /var/tmp/.lab_answer)" ]'


# ---------- 1. 롤링 재시작 뒤 transient 가 덮어쓴 할당 설정
S1 = setup(r'''
blk = r.choice(['primaries', 'new_primaries', 'none'])
per = {"indices.recovery.max_bytes_per_sec": r.choice(['60mb', '80mb', '100mb']), "cluster.routing.allocation.disk.watermark.low": r.choice(['80%', '85%']),
       "action.destructive_requires_name": "true"}
per["cluster.routing.allocation.enable"] = r.choice(['all', 'all', blk])
st = {"persistent": per, "transient": {"cluster.routing.allocation.enable": blk}, "primaries": r.randint(40, 90),
      "index": "logs-app-2026.12.%02d" % r.randint(1, 14), "tasks": {}}
st["unassigned"] = r.randint(8, st["primaries"] // 2)
json.dump(st, open('/var/tmp/.es_cluster.json', 'w'), indent=2)
json.dump({k: v for k, v in per.items() if k != "cluster.routing.allocation.enable"}, open('/var/tmp/.lab_keep', 'w'))
''', server=True)

C1 = py(r'''
import json, sys
s = json.load(open('/var/tmp/.es_cluster.json'))
k = 'cluster.routing.allocation.enable'
for layer in ('persistent', 'transient'):
    if s[layer].get(k, 'all') != 'all':
        sys.exit(1)
''')
C1b = py(r'''
import json, sys
s = json.load(open('/var/tmp/.es_cluster.json')); keep = json.load(open('/var/tmp/.lab_keep'))
p = {k: v for k, v in s['persistent'].items() if k != 'cluster.routing.allocation.enable'}
t = {k: v for k, v in s['transient'].items() if k != 'cluster.routing.allocation.enable'}
sys.exit(0 if p == keep and t == {} else 1)
''')

# ---------- 2. 느린 reindex: 남은 시간과 rethrottle
S2 = setup(r'''
def nid():
    return ''.join(r.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-') for _ in range(22))
mon = r.choice(['10', '11'])
total = r.randint(2000, 6000) * 1000
done = int(total * r.uniform(0.1, 0.4))
rps = float(r.choice([100, 200, 250, 400, 500]))
vc = r.randint(int(rps * 60), int(rps * 60) + 3000)   # 빼먹으면 분 값이 반드시 1 이상 달라진다
cr = done - vc
t1 = '%s:%d' % (nid(), r.randint(100000, 999999))
t2 = '%s:%d' % (nid(), r.randint(100000, 999999))
now = 1797325200000
def task(desc, node, total, created, vc, rps, batches):
    sec = r.randint(3600, 7200)
    return {"node_name": node, "description": desc, "start": now - sec * 1000, "running": sec * 10**9 + r.randint(0, 10**9 - 1),
            "status": {"total": total, "updated": 0, "created": created, "deleted": 0, "batches": batches, "version_conflicts": vc, "noops": 0,
                       "retries": {"bulk": 0, "search": 0}, "throttled_millis": r.randint(10**6, 5 * 10**6), "requests_per_second": rps,
                       "throttled_until_millis": r.randint(100, 900)}}
other_total = r.randint(300, 900) * 1000
other_rps = float(r.choice([2000, 5000]))
st = {"persistent": {}, "transient": {}, "primaries": 30, "unassigned": 0, "index": "", "tasks": {
    t1: task("reindex from [logs-app-2026.%s] to [logs-app-2026.%s-v2]" % (mon, mon), "es-data-%d" % r.randint(1, 3), total, cr, vc, rps, done // 1000 + 1),
    t2: task("reindex from [metrics-2026.%s] to [metrics-2026.%s-v2]" % (mon, mon), "es-data-%d" % r.randint(1, 3), other_total, other_total // 3, 0, other_rps, other_total // 3000)}}
json.dump(st, open('/var/tmp/.es_cluster.json', 'w'), indent=2)
open('/var/tmp/.lab_answer', 'w').write('%d\n' % int((total - done) / rps // 60))
open('/var/tmp/.lab_task', 'w').write('%s %s %s\n' % (t1, t2, other_rps))
open('/srv/es/README.txt', 'w').write('logs-app-2026.%s 를 매핑을 바꾼 logs-app-2026.%s-v2 로 옮기는 중\n' % (mon, mon))
''', server=True)

C2b = py(r'''
import json, sys
s = json.load(open('/var/tmp/.es_cluster.json'))
t1, t2, o = open('/var/tmp/.lab_task').read().split()
sys.exit(0 if s['tasks'][t1]['status']['requests_per_second'] == -1 and s['tasks'][t2]['status']['requests_per_second'] == float(o) else 1)
''')

# ---------- 3. 만료·무효화된 API 키를 쓰는 앱
S3 = setup(r'''
now = 1797325200000
DAY = 86400000
def kid():
    return ''.join(r.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_-') for _ in range(20))
apps = ['order-api', 'search-ui', 'log-shipper', 'report-batch', 'admin-tool', 'billing-sync']
r.shuffle(apps)
keys, use, bad = [], {}, []
def key(name, **kw):
    k = {"id": kid(), "name": name, "creation": now - r.randint(40, 300) * DAY + r.randint(0, DAY), "invalidated": False, "username": "svc-deploy", "realm": "native1", "metadata": {}}
    k.update(kw)
    if 'expiration' in k:
        k['creation'] = min(k['creation'], k['expiration'] - r.randint(30, 90) * DAY)
    keys.append(k)
    return k
# 교체했는데 앱이 옛 키를 그대로 쓴다: 같은 이름의 새 키는 유효하다
a = apps[0]; old = key(a, invalidated=True, creation=now - r.randint(200, 300) * DAY); key(a, expiration=now + r.randint(30, 300) * DAY, creation=now - r.randint(3, 60) * DAY)
use[a] = old; bad.append(a)
# 만료
a = apps[1]; use[a] = key(a, expiration=now - r.randint(1, 72) * 3600000); bad.append(a)
# 셋째는 무효화되었거나 만료
a = apps[2]
if r.random() < 0.5:
    use[a] = key(a, invalidated=True); bad.append(a)
else:
    use[a] = key(a, expiration=now - r.randint(2, 30) * DAY); bad.append(a)
# 제대로 교체한 앱: 같은 이름의 옛 키는 만료됐지만 앱은 새 키를 쓴다
a = apps[3]; key(a, expiration=now - r.randint(5, 60) * DAY, creation=now - r.randint(200, 300) * DAY)
use[a] = key(a, expiration=now + r.randint(1, 20) * DAY, creation=now - r.randint(10, 30) * DAY)
# 만료가 없는 키, 곧 만료될 키
a = apps[4]; use[a] = key(a)
a = apps[5]; use[a] = key(a, expiration=now + r.randint(2, 40) * 3600000)
key('old-ci', expiration=now - 90 * DAY)
r.shuffle(keys)
json.dump({"api_keys": [dict(sorted(k.items(), key=lambda kv: ['id', 'name', 'creation', 'expiration', 'invalidated', 'username', 'realm', 'metadata'].index(kv[0]))) for k in keys]},
          open('/srv/es/api_keys.json', 'w'), indent=2)
os.makedirs('/srv/es/apps')
for a, k in use.items():
    sec = ''.join(r.choice('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789') for _ in range(22))
    open('/srv/es/apps/%s.env' % a, 'w').write('ES_URL=https://es.example.com:9200\nES_API_KEY=%s\n' % base64.b64encode(('%s:%s' % (k['id'], sec)).encode()).decode())
open('/var/tmp/.lab_answer', 'w').write(''.join(x + '\n' for x in sorted(bad)))
''')

# ---------- 4. 403: 역할을 가장 좁게 고치기
S4 = setup(r'''
v = r.choice(['names', 'privs', 'both'])
day = r.randint(1, 14)
names = ['logs-app-*'] if v == 'privs' else [r.choice(['log-app-*', 'logs-ap-*', 'logs-app', 'logs-app-2026.11.*'])]
privs = ['create_doc'] if v == 'names' else ['read', 'view_index_metadata']
role = {"cluster": ["monitor"], "indices": [{"names": names, "privileges": privs}, {"names": ["metrics-app-*"], "privileges": ["create_doc"]}]}
json.dump(role, open('/srv/es/role_logs_ingest.json', 'w'), indent=2)
idx = 'logs-app-2026.12.%02d' % day
open('/srv/es/ingest.log', 'w').write(
    '[2026-12-15T02:%02d:11,204][WARN ][svc-ingest] bulk request failed: 403\n' % r.randint(0, 59) +
    json.dumps({"error": {"root_cause": [{"type": "security_exception", "reason": "action [indices:data/write/bulk[s]] is unauthorized for user [svc-ingest] with effective roles [logs_ingest] on indices [%s], this action is granted by the index privileges [create_doc,create,index,write,all]" % idx}],
                "type": "security_exception", "reason": "action [indices:data/write/bulk[s]] is unauthorized for user [svc-ingest] with effective roles [logs_ingest] on indices [%s], this action is granted by the index privileges [create_doc,create,index,write,all]" % idx}, "status": 403}) + '\n')
open('/var/tmp/.lab_idx', 'w').write(idx + '\n')
''')

C4 = py(r'''
import json, sys, re
d = json.load(open('/srv/es/role_logs_ingest.json'))
idx = open('/var/tmp/.lab_idx').read().strip()
if not isinstance(d, dict) or set(d) - {'cluster', 'indices', 'applications', 'run_as', 'metadata'} or d.get('cluster') != ['monitor']:
    sys.exit(1)
ent = d.get('indices')
if not isinstance(ent, list) or not all(isinstance(e, dict) for e in ent):
    sys.exit(1)
def names(e):
    n = e.get('names', [])
    n = [n] if isinstance(n, str) else n
    if not isinstance(n, list) or not all(isinstance(x, str) for x in n):
        sys.exit(1)
    return n
def privs(e):
    p = e.get('privileges', [])
    if not isinstance(p, list) or not all(isinstance(x, str) for x in p):
        sys.exit(1)
    return set(x.lower() for x in p)
def pat(p, i):
    # 이 실습에서는 * 만 와일드카드로 받는다(진짜 ES 는 ? 와 /.../ 정규식도 받지만 문제 본문에서 * 만 쓰라고 적었다). / 로 시작하면 실패
    if p.startswith('/'):
        sys.exit(1)
    return re.match('^' + '.*'.join(re.escape(t) for t in p.split('*')) + '$', i) is not None
def union(i):
    got = set()
    for e in ent:
        if any(pat(p, i) for p in names(e)):
            got |= privs(e)
    return got
# logs-app- 로 시작하는 여러 날짜(해·달이 바뀌는 것 포함)에 대해 권한 합집합이 정확히 create_doc 하나
for i in (idx, 'logs-app-2026.12.31', 'logs-app-2027.01.01', 'logs-app-2025.12.31', 'logs-app-2026.01.05', 'logs-app-2026.11.20', 'logs-app-2028.06.15',
          'logs-app-2030.01.01', 'logs-app-2099.12.31'):
    if union(i) != {'create_doc'}:
        sys.exit(1)
if not any(e == {"names": ["metrics-app-*"], "privileges": ["create_doc"]} for e in ent):
    sys.exit(1)
for other in ('logs-db-2026.12.15', 'billing-2026.12.15', '.security-7', 'audit-2026.12.15', 'logs-apps-2026.12.15'):
    if union(other):
        sys.exit(1)
''')

# ---------- 5. 복구가 끝나기까지
S5 = setup(r'''
rate = r.choice([40, 50, 80, 100])
nodes = ['es-data-1', 'es-data-2', 'es-data-3', 'es-data-4']
GB = 1024 ** 3
while True:
    rows = []
    for i in range(r.randint(10, 15)):
        tgt = r.choice(nodes); src = r.choice([n for n in nodes if n != tgt])
        tot = r.randint(2 * GB, 40 * GB)
        stg = r.choice(['index', 'index', 'index', 'translog', 'finalize'])
        rec = int(tot * r.uniform(0.02, 0.95)) if stg == 'index' else tot
        rows.append(("logs-app-2026.12.%02d" % r.randint(1, 14), r.randint(0, 5), tgt, src, tot, rec, stg))
    rem = {}
    for x in rows:
        rem[x[2]] = rem.get(x[2], 0) + x[4] - x[5]
    s = sorted(rem.values(), reverse=True)
    if len(s) > 1 and s[0] > 0 and s[0] != s[1] and rem.get('es-data-3', 0) != s[0]:
        break
hdr = ('index', 'shard', 'time', 'type', 'stage', 'source_node', 'target_node', 'bytes_total', 'bytes_recovered', 'bytes_percent')
out = ['%-20s %-5s %-6s %-4s %-8s %-11s %-11s %-12s %-15s %s' % hdr]
for ix, sh_, tgt, src, tot, rec, stg in rows:
    out.append('%-20s %-5d %-6s %-4s %-8s %-11s %-11s %-12d %-15d %.1f%%' % (ix, sh_, '%.1fm' % r.uniform(0.5, 30), 'peer', stg, src, tgt, tot, rec, rec * 100.0 / tot))
open('/srv/es/recovery.txt', 'w').write('\n'.join(out) + '\n')
json.dump({"persistent": {"indices": {"recovery": {"max_bytes_per_sec": "%dmb" % rate}}}, "transient": {}}, open('/srv/es/cluster_settings.json', 'w'), indent=2)
open('/var/tmp/.lab_answer', 'w').write('%d\n' % math.ceil(max(rem.values()) / (rate * 1024 * 1024)))
''')

DOCS = [{"title": "Elasticsearch: Rolling restart (full-cluster·rolling)", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/restart-cluster.html"},
        {"title": "Elasticsearch: Cluster update settings API (persistent·transient)", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/cluster-update-settings.html"},
        {"title": "Elasticsearch: Reindex API (requests_per_second, rethrottle)", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/docs-reindex.html"},
        {"title": "Elasticsearch: Get API key information", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/security-api-get-api-key.html"},
        {"title": "Elasticsearch: Security privileges", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/security-privileges.html"},
        {"title": "Elasticsearch: Delaying allocation when a node leaves", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/delayed-allocation.html"}]

b = SetBuilder(1230, 'Elasticsearch 작업 뒤 장애 손연습: 되돌리지 않은 할당 설정, 느린 reindex, 만료된 API 키, 403 권한, 복구 남은 시간',
               '롤링 재시작·reindex·키 교체·역할 변경 같은 운영 작업 뒤에 남은 장애를 직접 풉니다. 이 실습 환경에는 진짜 Elasticsearch 대신 클러스터 설정과 작업을 기억하는 작은 흉내 서버가 '
               '`127.0.0.1:9200` 에 떠 있어 curl 로 직접 고치고, 나머지는 실제 API 응답과 같은 꼴의 파일을 읽고 고칩니다.',
               'linux', 'Elasticsearch', 154, 130, '🛠️', DOCS, 1230)
b.use_case = '재시작이나 마이그레이션을 끝냈는데 클러스터가 yellow 에서 안 돌아오거나, 앱이 401·403 으로 막히거나, 복사·복구가 언제 끝날지 물을 때 바로 짚을 수 있어요.'

CURL = "curl -s '127.0.0.1:9200/_cluster/health?pretty'"

b.nt('재시작 뒤 yellow 에서 돌아오지 않는 클러스터',
     '어젯밤 노드를 하나씩 재시작하는 작업을 했습니다. 재시작 전에 복제본 샤드 할당을 막아 두고(`cluster.routing.allocation.enable`), 끝나고 되돌렸다고 하는데 클러스터가 아직 **yellow** 입니다. '
     f'`127.0.0.1:9200` 은 이 클러스터를 흉내 낸 서버입니다. `{CURL}` 로 상태를 보고, `_cluster/allocation/explain` 과 `_cluster/settings` 로 원인을 찾아 **흉내 서버에 직접 고치세요**.\n\n'
     '- 설정은 `persistent`(재시작해도 남음)와 `transient`(클러스터 전체가 재시작되면 사라짐) 두 층에 둘 수 있고, 같은 설정이 두 층에 있으면 **transient 가 이깁니다**.\n'
     "- 설정 바꾸기: `curl -s -X PUT 127.0.0.1:9200/_cluster/settings -H 'Content-Type: application/json' -d '{\"transient\": {\"설정 이름\": 값}}'`. 값에 `null` 을 주면 그 층에서 설정을 지워 기본값(`all`)으로 돌아갑니다.\n\n"
     '클러스터 전체를 다시 시작해도 다시 막히지 않게, **두 층 모두에서** 할당이 막히지 않도록 하고 다른 설정은 그대로 둡니다.\n\n'
     '흉내 서버가 다루는 주소 뒤 파라미터: 어디서나 `pretty`, `_cluster/settings` 의 `flat_settings`·`include_defaults`, `_cluster/health` 의 `wait_for_status`(기다리지 않고 바로 답합니다). '
     '`timeout`·`level`·`master_timeout` 처럼 진짜 ES 에 있는 다른 파라미터는 받기만 하고 결과는 바뀌지 않습니다.',
     '`allocation/explain` 의 `deciders` 가 어떤 설정 값을 탓하는지 보고, `_cluster/settings` 에서 그 설정이 어느 층에 어떤 값으로 있는지 확인하세요.',
     f"{CURL}\ncurl -s '127.0.0.1:9200/_cluster/allocation/explain?pretty' | grep -A2 decider\ncurl -s '127.0.0.1:9200/_cluster/settings?pretty&flat_settings=true'\n"
     "curl -s -X PUT 127.0.0.1:9200/_cluster/settings -H 'Content-Type: application/json' -d '{\"persistent\": {\"cluster.routing.allocation.enable\": null}, \"transient\": {\"cluster.routing.allocation.enable\": null}}'\n"
     f"{CURL}\n\n"
     "# 재시작 절차에서 transient 로 막고 persistent 로 되돌리면, transient 값이 계속 이겨서 복제본이 할당되지 않는다\n"
     "# transient 설정은 8.x 에서 쓰지 말라고 권하는 방식이다(클러스터 전체 재시작 때 사라져 예측하기 어렵다). 작업용 설정도 persistent 로 바꾸고 null 로 되돌린다",
     S1,
     [chk('두 층 모두에서 샤드 할당이 막히지 않는다', C1),
      chk('다른 클러스터 설정은 그대로다', C1b),
      chk('클러스터가 green 이다', "curl -s 127.0.0.1:9200/_cluster/health | grep -q '\"status\": \"green\"'")])

b.nt('끝나지 않는 reindex: 남은 시간과 속도 제한 풀기',
     f'매핑을 바꾸려고 시작한 reindex 가 몇 시간째 돕니다(`/srv/es/README.txt`). 시작할 때 `requests_per_second` 로 속도를 묶어 둔 것 같습니다. '
     "`curl -s '127.0.0.1:9200/_tasks?actions=*reindex&detailed&pretty'` 로 도는 reindex 작업을 보세요.\n\n"
     '1. README 에 적힌 reindex 작업이 **지금 제한 속도 그대로라면** 끝날 때까지 몇 분이 걸릴지, 소수점 아래를 버린 정수를 `/tmp/eta.txt` 에 쓰세요. '
     '이 실습에서는 이미 처리한 문서를 `status` 의 `created`·`updated`·`deleted`·`noops`·`version_conflicts` 를 모두 더한 수로 봅니다. `requests_per_second` 는 초당 처리할 문서 수의 상한입니다.\n'
     '2. 그 작업의 속도 제한을 **없애세요**(값 `-1`). 도는 작업의 제한은 `POST /_reindex/<작업 ID>/_rethrottle?requests_per_second=값` 으로 바꿉니다. 작업 ID 는 `노드ID:번호` 꼴입니다. 다른 reindex 는 건드리지 않습니다.\n\n'
     '흉내 서버가 다루는 주소 뒤 파라미터: 어디서나 `pretty`, `_tasks` 의 `actions`·`detailed`·`group_by`(`nodes`·`parents`·`none`), `_rethrottle` 의 `requests_per_second`. '
     '`wait_for_completion`·`timeout`·`nodes` 처럼 진짜 ES 에 있는 다른 파라미터는 받기만 하고 결과는 바뀌지 않습니다.',
     '`description` 으로 작업을 고르고, `total` 에서 이미 처리한 수를 빼면 남은 문서 수입니다. 작업 ID 는 `tasks` 아래의 키입니다.',
     "curl -s '127.0.0.1:9200/_tasks?actions=*reindex&detailed&pretty' > /tmp/tasks.json\ncat /srv/es/README.txt\n"
     "python3 - <<'EOF'\nimport json\nsrc = open('/srv/es/README.txt').read().split()[0]\n"
     "for node in json.load(open('/tmp/tasks.json'))['nodes'].values():\n    for tid, t in node['tasks'].items():\n"
     "        if '[%s]' % src in t['description']:\n            s = t['status']\n"
     "            done = s['created'] + s['updated'] + s['deleted'] + s['noops'] + s['version_conflicts']\n"
     "            open('/tmp/eta.txt', 'w').write('%d\\n' % ((s['total'] - done) / s['requests_per_second'] // 60))\n"
     "            open('/tmp/tid.txt', 'w').write(tid)\nEOF\n"
     "cat /tmp/eta.txt\ncurl -s -X POST \"127.0.0.1:9200/_reindex/$(cat /tmp/tid.txt)/_rethrottle?requests_per_second=-1&pretty\" | grep requests_per_second\n\n"
     "# requests_per_second 는 배치 사이에 기다리는 시간을 넣어 평균 속도를 맞춘다. 운영 트래픽이 많을 때는 일부러 낮춘다\n"
     "# 속도를 올릴 때는 바로 반영되고, 낮출 때는 지금 배치가 끝난 뒤 반영된다. 오래 걸릴 reindex 는 ?wait_for_completion=false 로 작업 ID 를 받아 두고 _tasks 로 지켜본다",
     S2,
     [chk('남은 시간(분)을 썼다', one_value('/tmp/eta.txt')),
      chk('그 작업만 속도 제한이 풀렸다', C2b)])

b.nt('401 을 받는 앱 찾기: 만료·무효화된 API 키',
     '몇몇 앱이 Elasticsearch 에 붙지 못하고 `401 security_exception: unable to authenticate with provided credentials` 를 받습니다. '
     '앱마다 설정이 `/srv/es/apps/<앱이름>.env` 에 있고, `ES_API_KEY` 는 `키ID:비밀값` 을 base64 로 인코딩한 값입니다(`echo 값 | base64 -d` 로 풀 수 있습니다). '
     '`/srv/es/api_keys.json` 은 `GET /_security/api_key` 의 응답이고, `creation`·`expiration` 은 밀리초 단위 시각입니다. 지금 시각은 **1797325200000**(2026-12-15 09:00 UTC) 입니다.\n\n'
     '**만료되었거나 무효화된 키를 쓰는 앱 이름**을 이름순으로 한 줄에 하나씩 `/tmp/bad_apps.txt` 에 쓰세요.',
     '키 목록에는 이름이 같은 키가 여럿 있을 수 있습니다(교체하면서 새로 만든 키). 앱이 실제로 쓰는 키는 이름이 아니라 **키 ID** 로 찾습니다. `expiration` 이 없는 키는 만료되지 않습니다.',
     "python3 - <<'EOF' | sort > /tmp/bad_apps.txt\nimport base64, glob, json, os\nnow = 1797325200000\n"
     "keys = {k['id']: k for k in json.load(open('/srv/es/api_keys.json'))['api_keys']}\n"
     "for f in glob.glob('/srv/es/apps/*.env'):\n    v = [l.split('=', 1)[1].strip() for l in open(f) if l.startswith('ES_API_KEY=')][0]\n"
     "    kid = base64.b64decode(v).decode().split(':')[0]\n    k = keys.get(kid)\n"
     "    if k is None or k['invalidated'] or k.get('expiration', now + 1) <= now:\n        print(os.path.basename(f)[:-4])\nEOF\ncat /tmp/bad_apps.txt\n\n"
     "# API 키는 ID 와 비밀값의 짝이다. 이름은 사람이 붙인 꼬리표라 겹칠 수 있다\n"
     "# 키를 교체할 때는 새 키를 만들어 앱에 넣고, 앱이 새 키로 붙는 것을 확인한 뒤 옛 키를 무효화한다(POST /_security/api_key 로 만들고 DELETE /_security/api_key 로 무효화)",
     S3,
     [chk('앱 목록이 맞다', same('/tmp/bad_apps.txt'))])

b.nt('403 을 가장 좁은 권한으로 고치기',
     '로그 수집기 계정 `svc-ingest` 가 새 로그를 넣지 못합니다. 오류는 `/srv/es/ingest.log` 에 있습니다. 이 계정의 역할 `logs_ingest` 의 정의(`PUT /_security/role/logs_ingest` 의 본문)는 '
     '`/srv/es/role_logs_ingest.json` 입니다.\n\n'
     '수집기는 `logs-app-날짜` 인덱스(이미 만들어져 있습니다)에 **새 문서를 넣기만** 하고, 읽거나 고치거나 지우지 않습니다. 역할 파일을 고쳐 이 계정이 **`logs-app-` 로 시작하는 모든 날짜의 인덱스**에 '
     '**새 문서를 넣는 데 필요한 가장 좁은 권한**만 갖게 하세요. 다른 인덱스(`logs-db-*`, `billing-*` 등)로 권한을 넓히지 않고, `cluster` 와 `metrics-app-*` 항목은 그대로 둡니다.\n\n'
     '- `indices` 의 항목 하나는 `{"names": [인덱스 이름 패턴...], "privileges": [권한...]}` 입니다. 이름 패턴에는 `*` 를 쓸 수 있습니다. 이 실습의 채점은 `*` 만 와일드카드로 봅니다(`?`·`/정규식/` 은 쓰지 마세요).\n'
     '- 오류 문장 끝의 "granted by the index privileges [...]" 는 이 동작을 허용하는 권한들입니다. 앞에 있을수록 좁습니다.',
     '오류에 나온 인덱스 이름이 지금 역할의 `names` 패턴에 맞는지, 맞는 항목의 `privileges` 에 문서를 넣는 권한이 있는지 둘 다 보세요.',
     "cat /srv/es/ingest.log\ncat /srv/es/role_logs_ingest.json\n"
     "python3 - <<'EOF'\nimport json\np = '/srv/es/role_logs_ingest.json'\nd = json.load(open(p))\n"
     "d['indices'][0] = {'names': ['logs-app-*'], 'privileges': ['create_doc']}\njson.dump(d, open(p, 'w'), indent=2)\nEOF\ncat /srv/es/role_logs_ingest.json\n\n"
     "# create_doc 는 새 문서만 넣을 수 있다(같은 ID 로 덮어쓰기·수정은 안 된다). index 는 덮어쓰기·수정, write 는 지우기까지, all 은 인덱스 관리까지 허용한다\n"
     "# read·view_index_metadata 는 넣는 데 필요 없다. 인덱스가 이미 있으니 auto_configure(없는 인덱스·매핑을 자동으로 만들 때 필요)도 뺀다",
     S4,
     [chk('logs-app 인덱스에 새 문서를 넣는 권한만 있다', C4)])

b.nt('복제본 복구가 끝나기까지 남은 시간',
     '노드를 재시작한 뒤 복제본 샤드가 다른 노드에서 복사되어 오는 중입니다. `/srv/es/recovery.txt` 는 '
     '`GET _cat/recovery?v&active_only=true&bytes=b&h=index,shard,time,type,stage,source_node,target_node,bytes_total,bytes_recovered,bytes_percent` 의 결과이고, '
     '`/srv/es/cluster_settings.json` 은 클러스터 설정입니다.\n\n'
     '`indices.recovery.max_bytes_per_sec` 는 노드 하나의 복구 속도 상한입니다(`mb` 는 1024×1024 바이트). 이 실습에서는 받는 쪽 상한만 봅니다. 받는 노드(`target_node`)마다 이 속도로 꽉 채워 받는다고 할 때, '
     '**모든 복구가 끝나기까지 몇 초**가 걸릴까요? 올림한 정수를 `/tmp/recovery_sec.txt` 에 쓰세요.',
     '받는 노드끼리는 동시에 받습니다. 노드마다 남은 바이트(`bytes_total - bytes_recovered`)를 더하고, 가장 늦게 끝나는 노드를 봅니다.',
     "cat /srv/es/cluster_settings.json\nrate=$(grep max_bytes_per_sec /srv/es/cluster_settings.json | tr -dc 0-9)\n"
     "awk -v r=$rate 'NR>1{rem[$7]+=$8-$9} END{m=0; for(n in rem) if(rem[n]>m) m=rem[n]; s=m/(r*1024*1024); print (s==int(s))? s : int(s)+1}' /srv/es/recovery.txt > /tmp/recovery_sec.txt\n"
     "cat /tmp/recovery_sec.txt\n\n"
     "# 받는 노드 하나로 몰리면 그 노드가 전체 시간을 정한다. 실제로는 보내는 노드에도 같은 상한이 걸려, 한 노드가 여러 곳으로 보내면 더 오래 걸릴 수 있다\n"
     "# 급하면 PUT _cluster/settings 로 이 값을 잠시 올리고, 끝나면 null 로 되돌린다. 디스크·네트워크가 버티는지 먼저 본다",
     S5,
     [chk('남은 시간(초)을 썼다', one_value('/tmp/recovery_sec.txt'))])

b.order('노드를 하나씩 재시작하는 순서',
        '데이터 노드 3대를 하나씩 재시작해 설정을 바꾸려 합니다. 노드 하나를 다룰 때의 순서를 고르세요. 마지막 카드까지 끝나면 다음 노드로 넘어갑니다.',
        '노드가 빠지는 동안 쓸데없는 복사를 막는 것과, 돌아온 뒤 복사를 다시 허락하는 것이 언제여야 하는지 생각해 보세요.',
        ['`_cat/nodes` 로 그 노드가 클러스터에 다시 들어왔는지 확인한다',
         '`cluster.routing.allocation.enable` 을 `null` 로 되돌린다',
         '노드 하나를 멈추고 설정을 바꾼 뒤 다시 띄운다',
         '`cluster.routing.allocation.enable` 을 `primaries` 로 바꾸고 `_flush` 를 한다',
         '`_cat/health` 로 green 이 될 때까지 기다린다'],
        [3, 2, 0, 1, 4],
        '노드를 멈추기 전에 복제본 할당을 막아야(primaries), 노드가 빠진 동안 그 노드의 복제본을 다른 노드로 통째로 복사하지 않습니다. flush 는 복구할 translog 를 줄여 줍니다. '
        '노드가 돌아와 클러스터에 붙은 것을 확인한 뒤에야 할당을 되돌려야 그 노드의 디스크에 있던 복제본을 다시 씁니다. 할당을 되돌린 뒤 green 을 확인하고 다음 노드로 넘어가야 '
        '복제본이 모자란 채 또 노드를 빼지 않습니다.')

b.choice('잠깐 빠진 노드를 기다려 주는 설정',
         '할당을 막지 않고 노드 하나가 2분쯤 재시작되었습니다. 그사이 클러스터가 그 노드의 복제본을 다른 노드에 새로 복사하기 시작해 디스크와 네트워크가 바빠졌습니다. '
         '노드가 잠깐 빠졌을 때 복제본을 다른 노드에 새로 만들기 전에 기다리는 시간을 정하는 설정은?',
         '미할당 이유가 NODE_LEFT 인 복제본을 바로 다시 배치할지 정하는 인덱스 설정입니다.',
         ['`index.unassigned.node_left.delayed_timeout`',
          '`cluster.routing.allocation.node_concurrent_recoveries`',
          '`indices.recovery.max_bytes_per_sec`',
          '`cluster.routing.rebalance.enable`'], 0,
         '`index.unassigned.node_left.delayed_timeout`(기본 1m)은 노드가 빠져 생긴 미할당 복제본을 그 시간만큼 기다렸다가 다른 노드에 만듭니다. 그 안에 노드가 돌아오면 디스크에 있던 복제본을 다시 씁니다. '
         '재시작이 길어질 줄 알면 이 값을 늘리거나 할당을 primaries 로 막습니다. `node_concurrent_recoveries` 는 노드당 동시에 도는 복구 수, `max_bytes_per_sec` 는 복구 속도 상한, '
         '`rebalance.enable` 은 이미 할당된 샤드를 고르게 옮기는 리밸런싱을 켜고 끄는 설정이라 기다리는 시간과는 관계가 없습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''cat /srv/es/README.txt
curl -s '127.0.0.1:9200/_tasks?actions=*reindex&detailed&pretty'

# README 의 작업은 description 으로 가린다. 처리한 수는 status 의 created, updated, deleted, noops, version_conflicts 를 더한 것이다(0 인 것은 뺐다)
# 전체(total)에서 처리한 수를 뺀 남은 문서를 초당 처리 수로 나누고, 60 으로 나눠 분으로 바꾼다
echo $(( (3915000 - (1198108 + 8130)) / 100 / 60 ))
echo 451 > /tmp/eta.txt

# 그 작업의 ID 로 속도 제한을 없앤다
curl -s -X POST '127.0.0.1:9200/_reindex/6lDp4OSpRdR73-EziW_HY3:913599/_rethrottle?requests_per_second=-1&pretty' | grep requests_per_second

# requests_per_second 는 배치 사이에 기다리는 시간을 넣어 평균 속도를 맞춘다. 운영 트래픽이 많을 때는 일부러 낮춘다
# 속도를 올릴 때는 바로 반영되고, 낮출 때는 지금 배치가 끝난 뒤 반영된다. 오래 걸릴 reindex 는 ?wait_for_completion=false 로 작업 ID 를 받아 두고 _tasks 로 지켜본다''',
    3: EX + '''# 앱마다 키를 풀어 본다. 콜론 앞이 키 ID 다
cd /srv/es/apps
for f in *.env; do echo "$f $(grep ES_API_KEY $f | cut -d= -f2- | base64 -d)"; done

# 키 목록에서 그 ID 를 찾아 invalidated 가 true 이거나 expiration 이 1797325200000 보다 작은지 본다
# 이름(name)이 같아도 ID 가 다르면 다른 키다
grep -E '"id"|"expiration"|"invalidated"' /srv/es/api_keys.json

cat > /tmp/bad_apps.txt <<'EOF'
billing-sync
report-batch
search-ui
EOF

# API 키는 ID 와 비밀값의 짝이다. 이름은 사람이 붙인 꼬리표라 겹칠 수 있다
# 키를 교체할 때는 새 키를 만들어 앱에 넣고, 앱이 새 키로 붙는 것을 확인한 뒤 옛 키를 무효화한다(POST /_security/api_key 로 만들고 DELETE /_security/api_key 로 무효화)''',
    4: EX + '''cat /srv/es/ingest.log /srv/es/role_logs_ingest.json

# 오류에 나온 인덱스가 names 의 패턴에 맞는지, privileges 에 넣는 권한이 있는지 본다. 둘 중 하나만 틀렸으면 그쪽만 고친다
# 패턴은 logs-app- 으로 시작하는 모든 날짜, 권한은 오류에 나온 것 중 가장 앞의(가장 좁은) create_doc 하나다
```edit /srv/es/role_logs_ingest.json
   "indices": [
     {
       "names": [
-        "logs-ap-*"
+        "logs-app-*"
       ],
       "privileges": [
-        "read",
-        "view_index_metadata"
+        "create_doc"
       ]
     },
```

python3 -m json.tool /srv/es/role_logs_ingest.json

# create_doc 는 새 문서만 넣을 수 있다(같은 ID 로 덮어쓰기·수정은 안 된다). index 는 덮어쓰기·수정, write 는 지우기까지, all 은 인덱스 관리까지 허용한다
# read·view_index_metadata 는 넣는 데 필요 없다. 인덱스가 이미 있으니 auto_configure(없는 인덱스·매핑을 자동으로 만들 때 필요)도 뺀다''',
    5: EX + '''cat /srv/es/cluster_settings.json /srv/es/recovery.txt

# 받는 노드(일곱째 열)마다 남은 바이트(bytes_total - bytes_recovered)를 더한다
awk 'NR > 1 {left[$7] += $8 - $9} END {for (n in left) printf "%s %.0f\\n", n, left[n]}' /srv/es/recovery.txt

# 가장 많이 남은 es-data-1 이 끝나야 모두 끝난다. 속도로 나누고 소수점 아래는 올림한다
awk 'BEGIN {print 48278601525 / (40 * 1024 * 1024)}'

echo 1152 > /tmp/recovery_sec.txt

# 받는 노드 하나로 몰리면 그 노드가 전체 시간을 정한다. 실제로는 보내는 노드에도 같은 상한이 걸려, 한 노드가 여러 곳으로 보내면 더 오래 걸릴 수 있다
# 급하면 PUT _cluster/settings 로 이 값을 잠시 올리고, 끝나면 null 로 되돌린다. 디스크·네트워크가 버티는지 먼저 본다''',
})

if __name__ == '__main__':
    preview(b)
