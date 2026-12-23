import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
import gzip
# 세트 1456: Elasticsearch 단원 154(장애) 실습 — 상태를 기억하는 흉내 클러스터에 curl 로 직접 고친다. 1230 뒤에 둔다.
# 근거: 장애 단원 154 는 113(퀴즈 위주)·1212·1230 뿐이고, 미할당 샤드·디스크 블록은 113 에서 "명령 적기·판정자 이름 찾기"로만 다뤘다.
# 샌드박스 linux: Elasticsearch 는 없다(docs/research/real_kafka_es_lab.md: ES 는 흉내 유지). es_lab.py(1213·1214)는 읽기 전용 검색 흉내라
#   설정·별칭·샤드 배치가 바뀌는 실습을 못 한다. 그래서 이 원본 안에 상태를 기억하는 작은 흉내 클러스터(ESOPS, python3 표준 라이브러리)를 두고
#   127.0.0.1:9200 에 띄운다. 응답 꼴(필드 이름·상태 코드·오류 type/reason)은 ES 8.15 를 따른다. 세트 1457 도 이 흉내를 가져다 쓴다.
#   서버 파일 이름은 1213·1230 과 같은 /srv/es/bin/es_server.py 라서 어느 세트 setup 이든 앞 세트의 서버를 찾아 끈다.
#   채점은 서버의 /_lab/state(흉내 전용)와 실제 API 호출로 결과 상태를 본다. 기준값은 /var/tmp/.lab_* 에 둔다(학습자는 root, 위협 모델 안).
# 비교한 세트: 113(health·explain 판정자 이름 찾기·read_only_allow_delete 해제 명령 적기·오래된 인덱스 삭제 명령 적기), 1212(bootstrap, breaker,
#   매핑 충돌, 샤드 수 한도, 오래 도는 검색, 못 붙는 노드), 1230(transient 할당 설정, reindex rethrottle, API 키, 403, 복구 시간, 재시작 순서),
#   1115:5(매핑 폭발 필드 세기), 1211:5(alias 한 번에 옮기기), 1213:5(search_after). 겹치지 않는 각도:
#   (1) 이유가 다른 미할당 replica 두 개를 explain 으로 각각 읽고 고치기(노드 속성 require 필터, max_retry 뒤 retry_failed),
#   (2) 노드를 잃어 red 가 된 primary 를 오래된(stale) 복사본 중 손상되지 않은 것으로 살리기(allocate_stale_primary),
#   (3) 디스크 flood stage 를 보관 기간에 맞춰 이름으로 지우고(와일드카드 삭제 거부) 자동 해제까지 확인,
#   (4) 필드 수 한도를 올리지 않고 labels 객체만 dynamic:false 로 막아 밀린 문서 다시 넣기, (5) 두 인덱스에 걸린 별칭의 쓰기 인덱스 지정.
#   from+size 한도는 1213:5 에 있어 넣지 않았다.

ESOPS = r'''
import json, time, re, sys, os, threading, traceback, fnmatch, random, string
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit, parse_qs, unquote
ST = '/var/tmp/.es_ops.json'
TOKEN = sys.argv[1] if len(sys.argv) > 1 else ''
S = json.load(open(ST))
LOCK = threading.RLock()
GB = 1024 ** 3
RND = random.Random()
INIT_MS, RELOC_MS = 900, 1200
CDEF = {'cluster.routing.allocation.enable': 'all', 'cluster.routing.allocation.disk.watermark.low': '85%',
        'cluster.routing.allocation.disk.watermark.high': '90%', 'cluster.routing.allocation.disk.watermark.flood_stage': '95%',
        'cluster.routing.allocation.node_concurrent_recoveries': '2', 'action.destructive_requires_name': 'true',
        'cluster.routing.rebalance.enable': 'all', 'indices.recovery.max_bytes_per_sec': '40mb', 'cluster.max_shards_per_node': '1000'}
CFILTER = re.compile(r'^cluster\.routing\.allocation\.(require|include|exclude)\.[A-Za-z0-9_]+$')
IDEF = {'index.number_of_shards': '1', 'index.number_of_replicas': '1', 'index.refresh_interval': '1s', 'index.mapping.total_fields.limit': '1000',
        'index.allocation.max_retries': '5', 'index.max_result_window': '10000'}
IDYN = {'index.number_of_replicas', 'index.refresh_interval', 'index.mapping.total_fields.limit', 'index.allocation.max_retries', 'index.max_result_window',
        'index.blocks.read_only', 'index.blocks.read_only_allow_delete', 'index.blocks.write', 'index.blocks.read'}
IFILTER = re.compile(r'^index\.routing\.allocation\.(require|include|exclude)\.[A-Za-z0-9_]+$')
ISTATIC = {'index.number_of_shards', 'index.codec'}


class E(Exception):
    def __init__(self, st, typ, reason, **extra):
        Exception.__init__(self, reason)
        self.st, self.typ, self.reason, self.extra = st, typ, reason, extra


def err_body(e):
    rc = dict({"type": e.typ, "reason": e.reason}, **e.extra)
    return {"error": {"root_cause": [rc], "type": e.typ, "reason": e.reason, **e.extra}, "status": e.st}


def now():
    return int(time.time() * 1000)


def save():
    json.dump(S, open(ST + '.tmp', 'w'))
    os.replace(ST + '.tmp', ST)


def uid(n=22):
    return ''.join(RND.choice(string.ascii_letters + string.digits + '_-') for _ in range(n))


def flat(d, pre=''):
    out = {}
    for k, v in d.items():
        if isinstance(v, dict) and v:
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


def sval(v):
    if isinstance(v, bool):
        return 'true' if v else 'false'
    if isinstance(v, list):
        return ','.join(str(x) for x in v)
    return str(v)


UNITS = {'b': 1, 'kb': 1024, 'mb': 1024 ** 2, 'gb': 1024 ** 3, 'tb': 1024 ** 4, 'pb': 1024 ** 5}
TUNITS = {'nanos': 1e-6, 'micros': 1e-3, 'ms': 1, 's': 1000, 'm': 60000, 'h': 3600000, 'd': 86400000}


def pbytes(v, what):
    m = re.match(r'^\s*([0-9]*\.?[0-9]+)\s*([a-zA-Z]+)\s*$', str(v))
    if not m or m.group(2).lower() not in UNITS:
        raise E(400, 'parse_exception', 'failed to parse setting [%s] with value [%s] as a size in bytes: unit is missing or unrecognized' % (what, v))
    return int(float(m.group(1)) * UNITS[m.group(2).lower()])


def ptime(v, what):
    m = re.match(r'^\s*([0-9]*\.?[0-9]+)\s*([a-zA-Z]+)\s*$', str(v))
    if not m or m.group(2) not in TUNITS:
        raise E(400, 'parse_exception', 'failed to parse setting [%s] with value [%s] as a time value: unit is missing or unrecognized' % (what, v))
    return int(float(m.group(1)) * TUNITS[m.group(2)])


def fbytes(n):
    # ES ByteSizeValue 의 사람이 읽는 꼴: 가장 큰 단위, 소수 한 자리, .0 은 뗀다
    for u in ('pb', 'tb', 'gb', 'mb', 'kb'):
        if n >= UNITS[u]:
            s = '%.1f' % (n / UNITS[u])
            return (s[:-2] if s.endswith('.0') else s) + u
    return '%db' % n


def ftime(ms):
    for u in ('d', 'h', 'm', 's'):
        if ms >= TUNITS[u]:
            s = '%.1f' % (ms / TUNITS[u])
            return (s[:-2] if s.endswith('.0') else s) + u
    return '%dms' % ms


def cset(k):
    return S['transient'].get(k, S['persistent'].get(k, CDEF.get(k)))


def iset(ix, k):
    return ix['settings'].get(k, IDEF.get(k))


def truthy(v):
    return str(v).lower() == 'true'


# ---------------------------------------------------------------- 샤드와 디스크
def copies(ix, s=None):
    return [c for c in ix['copies'] if s is None or c['s'] == s]


def nshards(ix):
    return int(iset(ix, 'index.number_of_shards'))


def ssize(ix, s):
    return int((ix['sdocs'][s] + ix['sdel'][s]) * ix['avg'])


def pri_active(ix, s):
    return any(c['p'] and c['state'] in ('STARTED', 'RELOCATING') for c in copies(ix, s))


def docs_of(ix):
    return sum(ix['sdocs'][s] for s in range(nshards(ix)) if pri_active(ix, s))


def dels_of(ix):
    return sum(ix['sdel'][s] for s in range(nshards(ix)) if pri_active(ix, s))


def node_used(n):
    u = S['nodes'][n]['base']
    for ix in S['indices'].values():
        for c in ix['copies']:
            if c['node'] == n or (c.get('reloc') and c['reloc']['to'] == n):
                u += ssize(ix, c['s'])
    return u


def wm(key, n):
    """워터마크를 '이만큼 쓰면 넘는다'는 바이트로. % 와 비율, 남은 공간(바이트) 꼴을 안다"""
    v = str(cset(key)).strip()
    tot = S['nodes'][n]['total']
    if v.endswith('%'):
        return tot * float(v[:-1]) / 100.0
    try:
        f = float(v)
        return tot * f
    except ValueError:
        return tot - pbytes(v, key)


def used_pct(n):
    return node_used(n) * 100.0 / S['nodes'][n]['total']


def attr_of(n, a):
    nd = S['nodes'][n]
    return {'_name': n, '_ip': nd['ip'], '_host': nd['ip'], '_id': nd['id']}.get(a, nd.get('attr', {}).get(a))


def fmatch(n, a, vals):
    v = attr_of(n, a)
    return v is not None and any(fnmatch.fnmatchcase(v, p.strip()) for p in vals.split(',') if p.strip())


def filters_for(kind, src):
    out = []
    for k, v in sorted(src.items()):
        m = re.match(r'^(?:cluster|index)\.routing\.allocation\.(require|include|exclude)\.(.+)$', k)
        if m and v not in (None, '') and m.group(1) == kind:
            out.append((m.group(2), v))
    return out


def filter_dec(ix, n):
    """filter 판정자. 실패하면 설명 문장, 통과하면 None"""
    cl = dict(S['persistent'], **S['transient'])
    for who, src, label in (('index', ix['settings'], 'index setting [index.routing.allocation.%s]'),
                            ('cluster', cl, 'cluster setting [cluster.routing.allocation.%s]')):
        req = filters_for('require', src)
        for a, v in req:
            if not fmatch(n, a, v):
                return 'node does not match %s filters [%s]' % (label % 'require', ','.join('%s:"%s"' % x for x in req))
        inc = filters_for('include', src)
        if inc and not any(fmatch(n, a, v) for a, v in inc):
            return 'node does not match %s filters [%s]' % (label % 'include', ','.join('%s:"%s"' % x for x in inc))
        exc = filters_for('exclude', src)
        for a, v in exc:
            if fmatch(n, a, v):
                return 'node matches %s filters [%s]' % (label % 'exclude', ','.join('%s:"%s"' % x for x in exc))
    return None


def incoming(n):
    k = 0
    for ix in S['indices'].values():
        for c in ix['copies']:
            if (c['state'] == 'INITIALIZING' and c['node'] == n) or (c.get('reloc') and c['reloc']['to'] == n):
                k += 1
    return k


def outgoing(n):
    return sum(1 for ix in S['indices'].values() for c in ix['copies'] if c.get('reloc') and c['node'] == n)


def deciders(name, ix, c, n, moving=False):
    out = []
    en = cset('cluster.routing.allocation.enable')
    if en == 'none' or (en in ('primaries', 'new_primaries') and not c['p']):
        out.append(('enable', 'NO', ('no allocations are allowed due to cluster setting [cluster.routing.allocation.enable=none]' if en == 'none' else
                                     'replica allocations are forbidden due to cluster setting [cluster.routing.allocation.enable=%s]' % en)))
    if not moving and c.get('un') and c['un'].get('failed', 0) >= int(iset(ix, 'index.allocation.max_retries')):
        u = c['un']
        out.append(('max_retry', 'NO', 'shard has exceeded the maximum number of retries [%s] on failed allocation attempts - manually call [POST /_cluster/reroute?retry_failed&metric=none] to retry, '
                    '[unassigned_info[[reason=ALLOCATION_FAILED], at[%s], failed_attempts[%d], failed_nodes[[%s]], delayed=false, last_node[%s], details[%s], allocation_status[no_attempt]]]'
                    % (iset(ix, 'index.allocation.max_retries'), u['at'], u['failed'], S['nodes'].get(u.get('last_node'), {}).get('id', ''),
                       S['nodes'].get(u.get('last_node'), {}).get('id', ''), u.get('details', ''))))
    for o in copies(ix, c['s']):
        if o is not c and (o['node'] == n or (o.get('reloc') and o['reloc']['to'] == n)):
            out.append(('same_shard', 'NO', 'a copy of this shard is already allocated to this node [[%s][%d], node[%s], [%s], s[%s], a[id=%s]]'
                        % (name, c['s'], S['nodes'][n]['id'], 'P' if o['p'] else 'R', o['state'], o['aid'])))
            break
    f = filter_dec(ix, n)
    if f:
        out.append(('filter', 'NO', f))
    used, tot = node_used(n), S['nodes'][n]['total']
    low, high = wm('cluster.routing.allocation.disk.watermark.low', n), wm('cluster.routing.allocation.disk.watermark.high', n)
    if (not c['p'] or moving) and used >= low:
        out.append(('disk_threshold', 'NO', 'the node is above the low watermark cluster setting [cluster.routing.allocation.disk.watermark.low=%s], having less than the minimum required [%s] free space, actual free: [%s], actual used: [%.1f%%]'
                    % (cset('cluster.routing.allocation.disk.watermark.low'), fbytes(tot - low), fbytes(tot - used), used * 100.0 / tot)))
    elif used + ssize(ix, c['s']) >= high:
        out.append(('disk_threshold', 'NO', 'allocating the shard to this node will bring the node above the high watermark cluster setting [cluster.routing.allocation.disk.watermark.high=%s] and cause it to have less disk space than the minimum required [%s] free space (free: [%s], used: [%.1f%%], shard size: [%s], free after allocating shard: [%s])'
                    % (cset('cluster.routing.allocation.disk.watermark.high'), fbytes(tot - high), fbytes(tot - used), used * 100.0 / tot, fbytes(ssize(ix, c['s'])), fbytes(max(0, tot - used - ssize(ix, c['s']))))))
    if not out and incoming(n) >= int(cset('cluster.routing.allocation.node_concurrent_recoveries')) and not (c['p'] and not moving):
        out.append(('throttling', 'THROTTLE', 'reached the limit of incoming shard recoveries [%s], cluster setting [cluster.routing.allocation.node_concurrent_incoming_recoveries=%s] (can also be set via [cluster.routing.allocation.node_concurrent_recoveries])'
                    % (cset('cluster.routing.allocation.node_concurrent_recoveries'), cset('cluster.routing.allocation.node_concurrent_recoveries'))))
    return out


def nshards_on(n):
    return sum(1 for ix in S['indices'].values() for c in ix['copies'] if c['node'] == n)


def tick():
    t = now()
    for ix in S['indices'].values():
        for c in ix['copies']:
            if c['state'] == 'INITIALIZING' and t - c['t'] >= INIT_MS:
                c['state'] = 'STARTED'
            if c.get('reloc') and t - c['reloc']['t'] >= RELOC_MS:
                c['node'], c['reloc'], c['state'] = c['reloc']['to'], None, 'STARTED'
    for tid, tk in S['tasks'].items():
        if tk.get('done'):
            continue
        prog = min(1.0, (t - tk['start']) / float(tk['dur']))
        dst = S['indices'].get(tk['dest'])
        made = int(tk['total'] * prog)
        if dst is not None:
            add = made - tk.get('made', 0)
            for i in range(add):
                dst['sdocs'][(tk.get('made', 0) + i) % nshards(dst)] += 1
        tk['made'] = made
        if prog >= 1.0 or dst is None:
            tk['done'] = True
            tk['end'] = t
    for ix in S['indices'].values():
        if iset(ix, 'index.refresh_interval') != '-1':
            ix['vis'] = docs_of(ix)
    # flood stage 블록: 넘은 노드에 샤드가 있는 인덱스에 걸고, 그 인덱스의 모든 노드가 high 아래로 내려가면 푼다(ES 7.4+)
    for name, ix in S['indices'].items():
        ns = set(c['node'] for c in ix['copies'] if c['node'])
        if any(node_used(n) >= wm('cluster.routing.allocation.disk.watermark.flood_stage', n) for n in ns):
            ix['settings']['index.blocks.read_only_allow_delete'] = 'true'
        elif truthy(ix['settings'].get('index.blocks.read_only_allow_delete')) and all(node_used(n) < wm('cluster.routing.allocation.disk.watermark.high', n) for n in ns):
            ix['settings'].pop('index.blocks.read_only_allow_delete', None)
    for name in sorted(S['indices']):
        ix = S['indices'][name]
        for c in ix['copies']:
            if c['state'] != 'UNASSIGNED' or c.get('nodata'):
                continue
            if not c['p'] and not any(o['p'] and o['state'] in ('STARTED', 'RELOCATING') for o in copies(ix, c['s'])):
                continue
            for n in sorted(S['nodes'], key=lambda x: (nshards_on(x), x)):
                if not deciders(name, ix, c, n):
                    c.update(state='INITIALIZING', node=n, t=t, un=None, aid=uid())
                    break
        for c in ix['copies']:
            if c['state'] == 'STARTED' and not c.get('reloc') and c['node'] and filter_dec(ix, c['node']):
                if outgoing(c['node']) >= int(cset('cluster.routing.allocation.node_concurrent_recoveries')):
                    continue
                for n in sorted(S['nodes'], key=lambda x: (nshards_on(x), x)):
                    if n != c['node'] and not deciders(name, ix, c, n, moving=True):
                        c['reloc'] = {'to': n, 't': t}
                        c['state'] = 'RELOCATING'
                        break


def ihealth(ix):
    if any(c['p'] and c['state'] in ('UNASSIGNED', 'INITIALIZING') for c in ix['copies']):
        return 'red'
    if any(c['state'] in ('UNASSIGNED', 'INITIALIZING') for c in ix['copies']):
        return 'yellow'
    return 'green'


def health(names=None):
    ixs = [S['indices'][n] for n in (names if names is not None else sorted(S['indices']))]
    cs = [c for ix in ixs for c in ix['copies']]
    st = 'green'
    for ix in ixs:
        h = ihealth(ix)
        if h == 'red' or (h == 'yellow' and st == 'green'):
            st = h
    act = sum(1 for c in cs if c['state'] in ('STARTED', 'RELOCATING'))
    return {"cluster_name": S['cluster'], "status": st, "timed_out": False, "number_of_nodes": len(S['nodes']) + 1, "number_of_data_nodes": len(S['nodes']),
            "active_primary_shards": sum(1 for c in cs if c['p'] and c['state'] in ('STARTED', 'RELOCATING')), "active_shards": act,
            "relocating_shards": sum(1 for c in cs if c['state'] == 'RELOCATING'), "initializing_shards": sum(1 for c in cs if c['state'] == 'INITIALIZING'),
            "unassigned_shards": sum(1 for c in cs if c['state'] == 'UNASSIGNED'), "unassigned_primary_shards": sum(1 for c in cs if c['p'] and c['state'] == 'UNASSIGNED'),
            "delayed_unassigned_shards": 0, "number_of_pending_tasks": 0, "number_of_in_flight_fetch": 0, "task_max_waiting_in_queue_millis": 0,
            "active_shards_percent_as_number": round(act * 100.0 / len(cs), 1) if cs else 100.0}


# ---------------------------------------------------------------- 인덱스·별칭 찾기
def resolve(expr, allow_alias=True, missing_ok=False):
    out = []
    for p in [x for x in expr.split(',') if x]:
        if p in ('_all', '*'):
            out += sorted(S['indices'])
        elif '*' in p:
            out += [n for n in sorted(S['indices']) if fnmatch.fnmatchcase(n, p)]
            if allow_alias:
                out += [n for n, ix in sorted(S['indices'].items()) if any(fnmatch.fnmatchcase(a, p) for a in ix['aliases'])]
        elif p in S['indices']:
            out.append(p)
        elif allow_alias and any(p in ix['aliases'] for ix in S['indices'].values()):
            out += [n for n, ix in sorted(S['indices'].items()) if p in ix['aliases']]
        elif not missing_ok:
            raise E(404, 'index_not_found_exception', 'no such index [%s]' % p, index=p, **{"resource.type": "index_or_alias", "resource.id": p, "index_uuid": "_na_"})
    return list(dict.fromkeys(out))


def alias_members(a):
    return [n for n, ix in sorted(S['indices'].items()) if a in ix['aliases']]


def write_target(name, auto=True):
    if name in S['indices']:
        return name
    mem = alias_members(name)
    if mem:
        flags = {n: S['indices'][n]['aliases'][name].get('is_write_index') for n in mem}
        w = [n for n, f in flags.items() if f is True]
        if w:
            return w[0]
        if len(mem) == 1 and flags[mem[0]] is not False:
            return mem[0]
        raise E(400, 'illegal_argument_exception', 'no write index is defined for alias [%s]. The write index may be explicitly disabled using is_write_index=false or the alias points to multiple indices without one being designated as a write index' % name)
    if not auto:
        raise E(404, 'index_not_found_exception', 'no such index [%s]' % name, index=name)
    create_index(name, {})
    return name


def check_name(name):
    if name != name.lower():
        raise E(400, 'invalid_index_name_exception', 'Invalid index name [%s], must be lowercase' % name, index=name, index_uuid='_na_')
    if re.search(r'[\\/*?"<>| ,#:]', name) or name[0] in '_-+' or name in ('.', '..'):
        raise E(400, 'invalid_index_name_exception', 'Invalid index name [%s], must not contain the following characters [\'\\\\\',\'/\',\'*\',\'?\',\'\"\',\'<\',\'>\',\'|\',\' \',\',\']' % name, index=name, index_uuid='_na_')


def norm_isettings(body):
    if isinstance(body, dict) and set(body) == {'settings'} and isinstance(body['settings'], dict):
        body = body['settings']
    if not isinstance(body, dict):
        raise E(400, 'x_content_parse_exception', 'settings must be an object')
    out = {}
    for k, v in flat(body).items():
        k = k if k.startswith('index.') else 'index.' + k
        out[k] = None if v is None else sval(v)
    return out


def template_for(name):
    best = None
    for tn, tp in S.get('templates', {}).items():
        if any(fnmatch.fnmatchcase(name, p) for p in tp['index_patterns']):
            if best is None or tp.get('priority', 0) > best.get('priority', 0):
                best = tp
    return best


def create_index(name, body, created=None):
    check_name(name)
    if name in S['indices']:
        raise E(400, 'resource_already_exists_exception', 'index [%s/%s] already exists' % (name, S['indices'][name]['uuid']), index=name, index_uuid=S['indices'][name]['uuid'])
    if any(name in ix['aliases'] for ix in S['indices'].values()):
        raise E(400, 'invalid_index_name_exception', 'Invalid index name [%s], already exists as alias' % name, index=name, index_uuid='_na_')
    tp = template_for(name) or {}
    st = norm_isettings(tp.get('template', {}).get('settings', {}))
    st.update(norm_isettings(body.get('settings', {})))
    for k, v in list(st.items()):
        if v is None:
            del st[k]
        elif k not in IDYN and k not in ISTATIC and not IFILTER.match(k):
            raise E(400, 'illegal_argument_exception', 'unknown setting [%s] please check that any required plugins are installed, or check the breaking changes documentation for removed settings' % k)
    mp = json.loads(json.dumps(tp.get('template', {}).get('mappings', {'properties': {}})))
    if 'mappings' in body:
        mp = merge_mapping(mp, body['mappings'], name)
    mp.setdefault('properties', {})
    ix = {'uuid': uid(), 'created': created or now(), 'settings': st, 'mappings': mp, 'aliases': {}, 'avg': 600, 'vis': 0, 'copies': []}
    n = int(st.get('index.number_of_shards', IDEF['index.number_of_shards']))
    ix['sdocs'], ix['sdel'] = [0] * n, [0] * n
    rep = int(st.get('index.number_of_replicas', IDEF['index.number_of_replicas']))
    for s in range(n):
        for r in range(rep + 1):
            ix['copies'].append({'s': s, 'p': r == 0, 'node': None, 'state': 'UNASSIGNED', 'aid': uid(), 'un': {'reason': 'INDEX_CREATED', 'at': iso(now())}})
    S['indices'][name] = ix
    for a, spec in dict(tp.get('template', {}).get('aliases', {}), **body.get('aliases', {})).items():
        ix['aliases'][a] = {k: v for k, v in (spec or {}).items() if k == 'is_write_index'}
    if ix['aliases']:
        S['hist'].append({'type': 'aliases', 't': now(), 'state': alias_state()})
    tick()
    return ix


def iso(ms):
    return time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime(ms / 1000)) + '.%03dZ' % (ms % 1000)


# ---------------------------------------------------------------- 매핑
def count_fields(props):
    n = 0
    for k, v in props.items():
        n += 1
        if 'properties' in v:
            n += count_fields(v['properties'])
        n += len(v.get('fields', {}))
    return n


def total_fields(ix):
    return count_fields(ix['mappings'].get('properties', {})) + len(ix['mappings'].get('runtime', {}))


def ftype(v):
    if 'properties' in v and 'type' not in v:
        return 'object'
    return v.get('type', 'object')


def merge_mapping(cur, new, name):
    if not isinstance(new, dict):
        raise E(400, 'mapper_parsing_exception', 'Failed to parse mapping: Expected map for property [mappings]')
    out = json.loads(json.dumps(cur))

    def go(dst, src, pre):
        for k, v in src.items():
            path = pre + k
            if not isinstance(v, dict):
                raise E(400, 'mapper_parsing_exception', 'Expected map for property [fields] on field [%s] but got a class java.lang.String' % path)
            if k in dst:
                a, b = ftype(dst[k]), ftype(v)
                if a != b:
                    raise E(400, 'illegal_argument_exception', "can't merge a non object mapping [%s] with an object mapping" % path if 'object' in (a, b) else
                            'mapper [%s] cannot be changed from type [%s] to [%s]' % (path, a, b))
                if b == 'object':
                    if 'dynamic' in v:
                        dst[k]['dynamic'] = v['dynamic']
                    dst[k].setdefault('properties', {})
                    go(dst[k]['properties'], v.get('properties', {}), path + '.')
                else:
                    for sk, sv in v.get('fields', {}).items():
                        dst[k].setdefault('fields', {})[sk] = sv
            else:
                t = ftype(v)
                if t == 'object':
                    nv = {kk: vv for kk, vv in v.items() if kk not in ('properties', 'type')}
                    nv['properties'] = {}
                    if v.get('type') == 'object':
                        pass
                    dst[k] = nv
                    go(nv['properties'], v.get('properties', {}), path + '.')
                else:
                    dst[k] = json.loads(json.dumps(v))
    for k in new:
        if k not in ('properties', 'dynamic', 'runtime', '_source', 'dynamic_templates', '_meta'):
            raise E(400, 'mapper_parsing_exception', 'Root mapping definition has unsupported parameters:  [%s : %s]' % (k, json.dumps(new[k])))
    if 'dynamic' in new:
        out['dynamic'] = new['dynamic']
    for k in ('runtime', '_source', '_meta'):
        if k in new:
            out[k] = dict(out.get(k, {}), **new[k])
    out.setdefault('properties', {})
    go(out['properties'], new.get('properties', {}), '')
    return out


DATE_RE = re.compile(r'^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:?\d{2})?)?$')


def infer(v):
    if isinstance(v, bool):
        return {'type': 'boolean'}
    if isinstance(v, int):
        return {'type': 'long'}
    if isinstance(v, float):
        return {'type': 'float'}
    if isinstance(v, dict):
        return {'properties': {}}
    if isinstance(v, list):
        return infer(v[0]) if v else None
    if isinstance(v, str) and DATE_RE.match(v):
        return {'type': 'date'}
    return {'type': 'text', 'fields': {'keyword': {'type': 'keyword', 'ignore_above': 256}}}


def map_doc(name, ix, doc):
    """동적 매핑을 적용한 새 매핑을 돌려준다(아직 반영 안 함). 한도·strict 오류는 E"""
    mp = json.loads(json.dumps(ix['mappings']))
    added = [0]

    def go(props, obj, pre, dyn):
        for k, v in obj.items():
            path = pre + k
            if v is None:
                continue
            if k in props:
                f = props[k]
                if ftype(f) == 'object':
                    if isinstance(v, dict):
                        go(f.setdefault('properties', {}), v, path + '.', str(f.get('dynamic', dyn)).lower())
                    continue
                t = f.get('type')
                if t in ('long', 'integer', 'short', 'byte') and not (isinstance(v, int) or (isinstance(v, str) and re.match(r'^-?\d+$', v))):
                    raise E(400, 'document_parsing_exception', "[1:2] failed to parse field [%s] of type [%s] in document with id '%s'. Preview of field's value: '%s'" % (path, t, '?', v))
                continue
            if dyn == 'false':
                continue
            if dyn == 'strict':
                raise E(400, 'strict_dynamic_mapping_exception', '[1:2] mapping set to strict, dynamic introduction of [%s] within [%s] is not allowed' % (k, pre[:-1] or '_doc'))
            if dyn == 'runtime':
                if not isinstance(v, dict):
                    mp.setdefault('runtime', {})[path] = {'type': 'keyword' if isinstance(v, str) else 'long' if isinstance(v, int) else 'double'}
                    added[0] += 1
                continue
            f = infer(v)
            if f is None:
                continue
            props[k] = f
            added[0] += 1 + len(f.get('fields', {}))
            if 'properties' in f:
                go(f['properties'], v, path + '.', dyn)
    go(mp.setdefault('properties', {}), doc, '', str(mp.get('dynamic', 'true')).lower())
    if added[0]:
        lim = int(iset(ix, 'index.mapping.total_fields.limit'))
        tot = count_fields(mp['properties']) + len(mp.get('runtime', {}))
        if tot > lim:
            raise E(400, 'illegal_argument_exception', 'Limit of total fields [%d] has been exceeded while adding new fields [%d]' % (lim, added[0]))
    return mp


def write_doc(target, doc, _id=None, op='index'):
    name = write_target(target)
    ix = S['indices'][name]
    st = ix['settings']
    if truthy(st.get('index.blocks.read_only_allow_delete')):
        raise E(429, 'cluster_block_exception', 'index [%s] blocked by: [TOO_MANY_REQUESTS/12/disk usage exceeded flood-stage watermark, index has read-only-allow-delete block];' % name)
    if truthy(st.get('index.blocks.read_only')):
        raise E(403, 'cluster_block_exception', 'index [%s] blocked by: [FORBIDDEN/5/index read-only (api)];' % name)
    if truthy(st.get('index.blocks.write')):
        raise E(403, 'cluster_block_exception', 'index [%s] blocked by: [FORBIDDEN/8/index write (api)];' % name)
    if not isinstance(doc, dict):
        raise E(400, 'document_parsing_exception', '[1:1] failed to parse: not an object')
    known = ix.setdefault('ids', {})
    if _id is not None and op == 'create' and _id in known:
        raise E(409, 'version_conflict_engine_exception', '[%s]: version conflict, document already exists (current version [%d])' % (_id, known[_id]))
    given = _id is not None
    _id = _id or uid(20)
    s = sum(ord(ch) for ch in _id) % nshards(ix)
    if not pri_active(ix, s):
        raise E(503, 'unavailable_shards_exception', '[%s][%d] primary shard is not active Timeout: [1m], request: [BulkShardRequest [[%s][%d]] containing [1] requests]' % (name, s, name, s))
    ix['mappings'] = map_doc(name, ix, doc)
    ver = known.get(_id, 0) + 1 if _id in known else 1
    if ver == 1:
        ix['sdocs'][s] += 1
    if given:
        known[_id] = ver
    n = len(ix['copies']) // nshards(ix)
    return {"_index": name, "_id": _id, "_version": ver, "result": "created" if ver == 1 else "updated", "_shards": {"total": n, "successful": sum(1 for c in copies(ix, s) if c['state'] in ('STARTED', 'RELOCATING')), "failed": 0},
            "_seq_no": ix['sdocs'][s] - 1, "_primary_term": 1}


# ---------------------------------------------------------------- 설명(explain)·reroute
def ninfo(n):
    nd = S['nodes'][n]
    return {"node_id": nd['id'], "node_name": n, "transport_address": nd['ip'] + ':9300', "node_attributes": dict(nd.get('attr', {})), "roles": ["data", "ingest"]}


def explain(name, ix, c):
    out = {"index": name, "shard": c['s'], "primary": c['p'], "current_state": c['state'].lower()}
    if c['state'] == 'UNASSIGNED':
        u = c['un'] or {}
        ui = {"reason": u.get('reason', 'INDEX_CREATED'), "at": u.get('at', iso(now()))}
        if u.get('failed'):
            ui['failed_allocation_attempts'] = u['failed']
        if u.get('details'):
            ui['details'] = u['details']
        if c['p'] and c.get('nodata'):
            ui['last_allocation_status'] = 'no_valid_shard_copy'
            out['unassigned_info'] = ui
            out['can_allocate'] = 'no_valid_shard_copy'
            out['allocate_explanation'] = ("Elasticsearch can't allocate this shard because all the copies of its data in the cluster are stale or corrupt. Elasticsearch will allocate this shard when a node "
                                           "containing a good copy of its data joins the cluster. If no such node is available, restore this index from a recent snapshot.")
            nds = []
            for n in sorted(S['nodes']):
                d = dict(ninfo(n), node_decision='no')
                sc = ix.get('stale', {}).get(str(c['s']), {}).get(n)
                if sc:
                    d['store'] = {"in_sync": False, "allocation_id": sc['aid']}
                    if sc.get('corrupt'):
                        d['store']['store_exception'] = {"type": "corrupt_index_exception", "reason": "failed engine (reason: [corrupt file (source: [start])]) (resource=preexisting_corruption)"}
                else:
                    d['store'] = {"found": False}
                nds.append(d)
            out['node_allocation_decisions'] = nds
            return out
        if not c['p'] and not pri_active(ix, c['s']):
            ui['last_allocation_status'] = 'no_attempt'
            out['unassigned_info'] = ui
            out['can_allocate'] = 'no'
            out['allocate_explanation'] = "Elasticsearch isn't allowed to allocate this shard because its primary shard is not active. Wait for the primary shard to be allocated."
            return out
        ui['last_allocation_status'] = 'no_attempt' if not u.get('failed') else 'no'
        out['unassigned_info'] = ui
        nds, any_yes, thr = [], False, False
        for n in sorted(S['nodes']):
            ds = deciders(name, ix, c, n)
            dec = 'yes' if not ds else 'throttle' if all(x[1] == 'THROTTLE' for x in ds) else 'no'
            any_yes |= dec == 'yes'
            thr |= dec == 'throttle'
            d = dict(ninfo(n), node_decision=dec)
            if ds:
                d['deciders'] = [{"decider": a, "decision": b, "explanation": e} for a, b, e in ds]
            nds.append(d)
        out['can_allocate'] = 'yes' if any_yes else 'throttled' if thr else 'no'
        out['allocate_explanation'] = ("Elasticsearch can allocate the shard." if any_yes else
                                       "Elasticsearch is currently busy with other activities. It expects to be able to allocate this shard when those activities finish. Please wait." if thr else
                                       "Elasticsearch isn't allowed to allocate this shard to any of the nodes in the cluster. Choose a node to which you expect this shard to be allocated, find this node in the node-by-node explanation, and address the reasons which prevent Elasticsearch from allocating this shard there.")
        out['node_allocation_decisions'] = nds
        return out
    n = c['node']
    out['current_node'] = {"id": S['nodes'][n]['id'], "name": n, "transport_address": S['nodes'][n]['ip'] + ':9300', "attributes": dict(S['nodes'][n].get('attr', {}))}
    f = filter_dec(ix, n)
    nds = []
    can_move = False
    for m in sorted(S['nodes']):
        if m == n:
            continue
        ds = deciders(name, ix, c, m, moving=True)
        can_move |= not ds
        d = dict(ninfo(m), node_decision='yes' if not ds else 'no')
        if ds:
            d['deciders'] = [{"decider": a, "decision": b, "explanation": e} for a, b, e in ds]
        nds.append(d)
    if f:
        out['can_remain_on_current_node'] = 'no'
        out['can_remain_decisions'] = [{"decider": "filter", "decision": "NO", "explanation": f}]
        out['can_move_to_other_node'] = 'yes' if can_move else 'no'
        out['move_explanation'] = ("This shard may not remain on its current node. Elasticsearch is moving it to another node." if can_move else
                                   "This shard may not remain on its current node, but Elasticsearch isn't allowed to move it to another node. Choose a node to which you expect this shard to be allocated, find this node in the node-by-node explanation, and address the reasons which prevent Elasticsearch from allocating this shard there.")
    else:
        out['can_remain_on_current_node'] = 'yes'
        out['can_rebalance_cluster'] = 'yes'
        out['can_rebalance_to_other_node'] = 'no'
        out['rebalance_explanation'] = ("Elasticsearch cannot rebalance this shard to another node since there is no node to which allocation is permitted which would improve the cluster balance. "
                                        "If you expect this shard to be rebalanced to another node, find this node in the node-by-node explanation and address any reasons which prevent Elasticsearch from rebalancing this shard there.")
    out['node_allocation_decisions'] = nds
    return out


def reroute(body, qs):
    cmds = body.get('commands', []) if isinstance(body, dict) else []
    for cmd in cmds:
        if not isinstance(cmd, dict) or len(cmd) != 1:
            raise E(400, 'x_content_parse_exception', '[1:14] [cluster_reroute] failed to parse field [commands]')
        (op, a), = cmd.items()
        if op not in ('allocate_stale_primary', 'allocate_empty_primary', 'allocate_replica', 'move', 'cancel'):
            raise E(400, 'x_content_parse_exception', '[1:30] unknown field [%s]' % op)
        for k in ('index', 'shard'):
            if k not in a:
                raise E(400, 'illegal_argument_exception', '[%s] command missing the %s parameter' % (op, k))
        name, s = a['index'], int(a['shard'])
        if name not in S['indices']:
            raise E(404, 'index_not_found_exception', 'no such index [%s]' % name, index=name)
        ix = S['indices'][name]
        node = a.get('node') or a.get('to_node')
        if node is not None and node not in S['nodes'] and node not in [x['id'] for x in S['nodes'].values()]:
            raise E(400, 'illegal_argument_exception', '[%s] could not find [%s] among the routing nodes' % (op, node))
        node = next((n for n, x in S['nodes'].items() if n == node or x['id'] == node), None)
        if op in ('allocate_stale_primary', 'allocate_empty_primary'):
            if node is None:
                raise E(400, 'illegal_argument_exception', '[%s] command missing the node parameter' % op)
            pc = [c for c in copies(ix, s) if c['p']][0]
            if pc['state'] != 'UNASSIGNED':
                raise E(400, 'illegal_argument_exception', '[%s] primary [%s][%d] is already assigned' % (op, name, s))
            if not truthy(a.get('accept_data_loss', False)):
                raise E(400, 'illegal_argument_exception', '[%s] allocating %s primary for [%s][%d] can result in data loss. Please confirm by setting the accept_data_loss parameter to true'
                        % (op, 'an empty' if op == 'allocate_empty_primary' else 'a stale', name, s))
            st = ix.get('stale', {}).get(str(s), {})
            if op == 'allocate_stale_primary':
                if node not in st:
                    raise E(400, 'illegal_argument_exception', '[allocate_stale_primary] No data for shard [%d] of index [%s] found on node [%s]' % (s, name, node))
                sc = st.pop(node)
                if sc.get('corrupt'):
                    f = pc.setdefault('un', {}).get('failed', 0) + 1
                    pc['un'] = {'reason': 'ALLOCATION_FAILED', 'at': iso(now()), 'failed': f, 'last_node': node,
                                'details': 'failed shard on node [%s]: shard failure, reason [failed to recover from translog], failure EngineCreationFailureException[failed to open reader on writer]; nested: CorruptIndexException[checksum failed (hardware problem?)]' % S['nodes'][node]['id']}
                    S['hist'].append({'type': 'stale_primary', 'index': name, 'shard': s, 'node': node, 'corrupt': True, 't': now()})
                    continue
                ix['sdocs'][s] = sc['docs']
                ix['sdel'][s] = 0
                S['hist'].append({'type': 'stale_primary', 'index': name, 'shard': s, 'node': node, 't': now()})
            else:
                ix['sdocs'][s] = 0
                ix['sdel'][s] = 0
                st.pop(node, None)
                S['hist'].append({'type': 'empty_primary', 'index': name, 'shard': s, 'node': node, 't': now()})
            pc.update(node=node, state='INITIALIZING', t=now(), un=None, nodata=False, aid=uid())
        elif op == 'cancel':
            cs = [c for c in copies(ix, s) if c['node'] == node]
            if not cs:
                raise E(400, 'illegal_argument_exception', '[cancel_allocation] can\'t cancel %d, failed to find it on node %s' % (s, node))
            c = cs[0]
            if c['p'] and not truthy(a.get('allow_primary', False)):
                raise E(400, 'illegal_argument_exception', '[cancel_allocation] can\'t cancel [%s][%d] on node %s, shard is primary and started' % (name, s, node))
            c.update(node=None, state='UNASSIGNED', reloc=None, un={'reason': 'REROUTE_CANCELLED', 'at': iso(now())})
        elif op == 'move':
            fr = a.get('from_node')
            cs = [c for c in copies(ix, s) if c['node'] == fr or S['nodes'].get(c['node'] or '', {}).get('id') == fr]
            if not cs or node is None:
                raise E(400, 'illegal_argument_exception', '[move_allocation] can\'t move %d, failed to find it on node %s' % (s, fr))
            ds = deciders(name, ix, cs[0], node, moving=True)
            if ds:
                raise E(400, 'illegal_argument_exception', '[move_allocation] can\'t move [%s][%d], from %s, to %s, since its not allowed, reason: %s' % (name, s, fr, node, '; '.join('[%s] %s' % (x[0], x[2]) for x in ds)))
            cs[0]['reloc'] = {'to': node, 't': now()}
            cs[0]['state'] = 'RELOCATING'
        else:
            raise E(400, 'illegal_argument_exception', '[allocate_replica] trying to allocate a replica shard [%s][%d], while corresponding primary shard is still unassigned' % (name, s))
    if 'retry_failed' in qs and qs['retry_failed'][0] in ('', 'true'):
        for ix in S['indices'].values():
            for c in ix['copies']:
                if c['state'] == 'UNASSIGNED' and c.get('un') and c['un'].get('failed'):
                    c['un']['failed'] = 0
        S['hist'].append({'type': 'retry_failed', 't': now()})
    tick()
    S['version'] += 1
    return {"acknowledged": True} if qs.get('metric', [''])[0] == 'none' else {"acknowledged": True, "state": {"cluster_uuid": S.get('cluster_uuid', 'x'), "version": S['version'], "state_uuid": uid()}}


# ---------------------------------------------------------------- 별칭
def alias_state():
    out = {}
    for n, ix in sorted(S['indices'].items()):
        for a, sp in ix['aliases'].items():
            out.setdefault(a, []).append([n, sp.get('is_write_index')])
    return out


def apply_aliases(actions):
    if not isinstance(actions, list) or not actions:
        raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: Must specify at least one alias action;')
    saved = json.loads(json.dumps({n: ix['aliases'] for n, ix in S['indices'].items()}))
    removed = []
    try:
        for act in actions:
            if not isinstance(act, dict) or len(act) != 1:
                raise E(400, 'x_content_parse_exception', '[1:13] [alias_action] failed to parse field [actions]')
            (op, a), = act.items()
            if op not in ('add', 'remove', 'remove_index'):
                raise E(400, 'x_content_parse_exception', '[1:25] [alias_action] unknown field [%s]' % op)
            idx = a.get('indices') or ([a['index']] if 'index' in a else [])
            if not idx:
                raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: One of [index] or [indices] is required;')
            names = []
            for p in idx:
                names += resolve(p, allow_alias=False)
            if op == 'remove_index':
                for n in names:
                    if n not in S['indices']:
                        continue
                    removed.append(n)
                continue
            al = a.get('aliases') or ([a['alias']] if 'alias' in a else [])
            if not al:
                raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: One of [alias] or [aliases] is required;')
            for n in names:
                for x in al:
                    if op == 'add':
                        if x in S['indices']:
                            raise E(400, 'invalid_alias_name_exception', 'Invalid alias name [%s]: an index or data stream exists with the same name as the alias' % x)
                        sp = {}
                        if 'is_write_index' in a and a['is_write_index'] is not None:
                            sp['is_write_index'] = truthy(a['is_write_index'])
                        S['indices'][n]['aliases'][x] = sp
                    else:
                        hit = [k for k in list(S['indices'][n]['aliases']) if fnmatch.fnmatchcase(k, x)]
                        if not hit and a.get('must_exist') is not False:
                            raise E(404, 'aliases_not_found_exception', 'aliases [%s] missing' % x, **{"resource.type": "aliases", "resource.id": x})
                        for k in hit:
                            del S['indices'][n]['aliases'][k]
        for a, mem in alias_state().items():
            w = [n for n, f in mem if f is True and n not in removed]
            if len(w) > 1:
                raise E(400, 'illegal_state_exception', 'alias [%s] has more than one write index [%s]' % (a, ','.join(w)))
    except E:
        for n, al in saved.items():
            if n in S['indices']:
                S['indices'][n]['aliases'] = al
        raise
    for n in removed:
        S['indices'].pop(n, None)
    S['hist'].append({'type': 'aliases', 't': now(), 'state': alias_state()})


def alias_get(names, alias=None):
    out = {}
    for n in names:
        al = {a: sp for a, sp in S['indices'][n]['aliases'].items() if alias is None or any(fnmatch.fnmatchcase(a, p) for p in alias.split(','))}
        if alias is None or al:
            out[n] = {"aliases": al}
    return out


# ---------------------------------------------------------------- 작업(tasks)·reindex
def task_obj(tid, tk, detailed=True):
    node, num = tid.split(':')
    o = {"node": node, "id": int(num), "type": "transport", "action": tk['action'], "start_time_in_millis": tk['start'],
         "running_time_in_nanos": ((tk.get('end') or now()) - tk['start']) * 1000000, "cancellable": True, "cancelled": bool(tk.get('cancelled')), "headers": {}}
    if detailed:
        o['status'] = {"total": tk['total'], "updated": 0, "created": tk.get('made', 0), "deleted": 0, "batches": tk.get('made', 0) // 1000 + 1, "version_conflicts": 0,
                       "noops": 0, "retries": {"bulk": 0, "search": 0}, "throttled_millis": 0, "requests_per_second": -1.0, "throttled_until_millis": 0}
        o['description'] = tk['desc']
    return o


def task_result(tk):
    return {"took": tk['end'] - tk['start'], "timed_out": False, "total": tk['total'], "updated": 0, "created": tk.get('made', 0), "deleted": 0,
            "batches": tk.get('made', 0) // 1000 + 1, "version_conflicts": 0, "noops": 0, "retries": {"bulk": 0, "search": 0}, "throttled": "0s",
            "throttled_millis": 0, "requests_per_second": -1.0, "throttled_until": "0s", "throttled_until_millis": 0, "failures": []}


def reindex(body, qs):
    if not isinstance(body, dict) or 'source' not in body or 'dest' not in body:
        raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: use _all if you really want to copy from all existing indexes;2: destination index is missing;')
    src = body['source'].get('index')
    src = ','.join(src) if isinstance(src, list) else src
    dest = body['dest'].get('index')
    if not src or not dest:
        raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: index must be specified;')
    if 'query' in body['source'] and list(body['source']['query']) != ['match_all']:
        raise E(400, 'illegal_argument_exception', '[lab] 이 흉내 서버의 reindex 는 source.query 를 match_all 만 압니다')
    names = resolve(src)
    if dest in names:
        raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: reindex cannot write into an index its reading from [%s];' % dest)
    if dest not in S['indices'] and not alias_members(dest):
        # 대상이 없으면 자동 생성: 원본 매핑이 아니라 문서 값으로 다시 추론한 동적 매핑이 붙는다(문자열은 text + keyword 하위 필드)
        ix = create_index(dest, {})
        for n in names:
            for k, v in S['indices'][n]['mappings'].get('properties', {}).items():
                if k in ix['mappings']['properties']:
                    continue
                t = ftype(v)
                ix['mappings']['properties'][k] = ({'type': 'text', 'fields': {'keyword': {'type': 'keyword', 'ignore_above': 256}}} if t in ('text', 'keyword') else
                                                   {'type': 'long'} if t in ('long', 'integer', 'short', 'byte') else {'type': 'float'} if t in ('float', 'double', 'scaled_float') else
                                                   json.loads(json.dumps(v)))
        S['hist'].append({'type': 'auto_create', 'index': dest, 't': now()})
    dest = write_target(dest)
    total = sum(docs_of(S['indices'][n]) for n in names)
    nid = S['nodes'][sorted(S['nodes'])[0]]['id']
    S['seq'] += RND.randint(3, 40)
    tid = '%s:%d' % (nid, S['seq'])
    wfc = qs.get('wait_for_completion', ['true'])[0] != 'false'
    tk = {'action': 'indices:data/write/reindex', 'desc': 'reindex from [%s] to [%s]' % (src, dest), 'start': now(), 'dur': max(2500, min(6000, total // 30)),
          'total': total, 'made': 0, 'src': names, 'dest': dest, 'wfc': wfc}
    S['tasks'][tid] = tk
    S['hist'].append({'type': 'reindex', 'task': tid, 't': now(), 'src': names, 'dest': dest, 'wfc': wfc})
    return tid, tk


# ---------------------------------------------------------------- 롤오버
RCOND = ('max_age', 'max_docs', 'max_size', 'max_primary_shard_size', 'max_primary_shard_docs',
         'min_age', 'min_docs', 'min_size', 'min_primary_shard_size', 'min_primary_shard_docs')


def rollover(alias, new_name, body, qs):
    mem = alias_members(alias)
    if not mem:
        if alias in S['indices']:
            raise E(400, 'illegal_argument_exception', 'rollover target [%s] does not point to an alias or data stream' % alias)
        raise E(404, 'resource_not_found_exception', 'rollover target [%s] does not exist' % alias)
    flags = {n: S['indices'][n]['aliases'][alias].get('is_write_index') for n in mem}
    w = [n for n, f in flags.items() if f is True]
    if w:
        old = w[0]
    elif len(mem) == 1 and flags[mem[0]] is None:
        old = mem[0]
    else:
        raise E(400, 'illegal_argument_exception', 'rollover target [%s] does not point to a write index' % alias)
    cond = body.get('conditions', {}) if isinstance(body, dict) else {}
    if not isinstance(cond, dict):
        raise E(400, 'x_content_parse_exception', '[1:15] [rollover] failed to parse field [conditions]')
    for k in cond:
        if k not in RCOND:
            raise E(400, 'x_content_parse_exception', '[1:16] [conditions] unknown field [%s]' % k)
    if any(k.startswith('min_') for k in cond) and not any(k.startswith('max_') for k in cond):
        raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: at least one max_* rollover condition must be set when using min_* conditions;')
    ix = S['indices'][old]
    age = now() - ix['created']
    pdocs = docs_of(ix)
    psize = sum(ssize(ix, s) for s in range(nshards(ix)))
    pmax = max(ssize(ix, s) for s in range(nshards(ix)))
    pmaxd = max(ix['sdocs'])
    res, norm = {}, {}
    for k, v in cond.items():
        kind = k.split('_', 1)[1]
        if kind == 'age':
            val = ptime(v, k)
            cur, disp = age, ftime(val)
        elif kind in ('docs', 'primary_shard_docs'):
            try:
                val = int(v)
            except (TypeError, ValueError):
                raise E(400, 'x_content_parse_exception', '[1:30] [conditions] failed to parse field [%s]' % k)
            cur, disp = (pdocs if kind == 'docs' else pmaxd), str(val)
        else:
            val = pbytes(v, k)
            cur, disp = {'size': psize, 'primary_shard_size': pmax}[kind], fbytes(val)
        ok = cur >= val
        res['[%s: %s]' % (k, disp)] = ok
        norm[k] = val
    maxs = [v for k, v in res.items() if k.startswith('[max_')]
    mins = [v for k, v in res.items() if k.startswith('[min_')]
    rolled = (not cond) or (any(maxs) and all(mins))
    if new_name is None:
        m = re.match(r'^(.*-)(\d+)$', old)
        if not m:
            raise E(400, 'illegal_argument_exception', "index name [%s] does not match pattern '^.*-\\d+$'" % old)
        new_name = m.group(1) + '%0*d' % (len(m.group(2)), int(m.group(2)) + 1)
    dry = 'dry_run' in qs and qs['dry_run'][0] in ('', 'true')
    if rolled and not dry:
        if new_name in S['indices']:
            raise E(400, 'resource_already_exists_exception', 'index [%s/%s] already exists' % (new_name, S['indices'][new_name]['uuid']), index=new_name)
        create_index(new_name, {k: v for k, v in (body or {}).items() if k in ('settings', 'mappings')})
        if flags[old] is True:
            ix['aliases'][alias]['is_write_index'] = False
            S['indices'][new_name]['aliases'][alias] = {'is_write_index': True}
        else:
            del ix['aliases'][alias]
            S['indices'][new_name]['aliases'][alias] = {}
        S['hist'].append({'type': 'aliases', 't': now(), 'state': alias_state()})
    S['hist'].append({'type': 'rollover', 'alias': alias, 'old': old, 'new': new_name, 'conds': norm, 'rolled': rolled and not dry, 'dry': dry, 't': now()})
    return {"acknowledged": rolled and not dry, "shards_acknowledged": rolled and not dry, "old_index": old, "new_index": new_name, "rolled_over": rolled and not dry,
            "dry_run": dry, "lazy": False, "conditions": res}


# ---------------------------------------------------------------- _cat
def cat_table(cols, rows, qs, default_h):
    h = qs.get('h', [None])[0]
    names = [c.strip() for c in h.split(',')] if h else default_h
    bad = [c for c in names if c not in cols and not any(fnmatch.fnmatchcase(x, c) for x in cols)]
    if bad:
        raise E(400, 'illegal_argument_exception', 'Unknown column [%s]' % bad[0])
    exp = []
    for c in names:
        exp += [c] if c in cols else [x for x in cols if fnmatch.fnmatchcase(x, c)]
    names = exp
    bunit = qs.get('bytes', [None])[0]
    if bunit is not None and bunit not in ('b', 'kb', 'mb', 'gb', 'tb', 'pb'):
        raise E(400, 'illegal_argument_exception', 'No enum constant org.elasticsearch.common.unit.ByteSizeUnit.%s' % bunit.upper())
    srt = qs.get('s', [None])[0]
    if srt:
        for spec in reversed([x for x in srt.split(',') if x]):
            col, _, d = spec.partition(':')
            if col not in cols:
                raise E(400, 'unsupported_operation_exception', 'Unable to sort by unknown sort key `%s`' % col)
            rows.sort(key=lambda r: (r.get(col) is None, r.get(col) if r.get(col) is not None else 0), reverse=(d == 'desc'))

    def fmt(c, v):
        if v is None:
            return None if qs.get('format', [''])[0] == 'json' else ''
        if cols[c] == 'bytes':
            return (str(v // UNITS[bunit]) if bunit else fbytes(v))
        return str(v)
    out = [[fmt(c, r.get(c)) for c in names] for r in rows]
    if qs.get('format', [''])[0] == 'json':
        return [dict(zip(names, r)) for r in out]
    v = 'v' in qs and qs['v'][0] in ('', 'true')
    tab = ([names] if v else []) + [[x if x is not None else '' for x in r] for r in out]
    if not tab:
        return ''
    w = [max(len(r[i]) for r in tab) for i in range(len(names))]
    num = [cols[c] in ('num', 'bytes') for c in names]
    lines = []
    for r in tab:
        head = v and r is tab[0]
        lines.append(' '.join((r[i].rjust(w[i]) if num[i] and not head else r[i].ljust(w[i])) for i in range(len(names))).rstrip())
    return '\n'.join(lines) + '\n'


def cat_indices(qs, expr):
    names = resolve(expr) if expr else sorted(S['indices'])
    cols = {'health': 's', 'status': 's', 'index': 's', 'uuid': 's', 'pri': 'num', 'rep': 'num', 'docs.count': 'num', 'docs.deleted': 'num',
            'store.size': 'bytes', 'pri.store.size': 'bytes', 'dataset.size': 'bytes', 'creation.date': 'num', 'creation.date.string': 's'}
    rows = []
    for n in names:
        ix = S['indices'][n]
        pri = sum(ssize(ix, s) for s in range(nshards(ix)) if pri_active(ix, s))
        tot = sum(ssize(ix, c['s']) for c in ix['copies'] if c['state'] in ('STARTED', 'RELOCATING'))
        rows.append({'health': ihealth(ix), 'status': 'open', 'index': n, 'uuid': ix['uuid'], 'pri': nshards(ix), 'rep': int(iset(ix, 'index.number_of_replicas')),
                     'docs.count': ix['vis'], 'docs.deleted': dels_of(ix), 'store.size': tot, 'pri.store.size': pri, 'dataset.size': pri,
                     'creation.date': ix['created'], 'creation.date.string': iso(ix['created'])})
    return cat_table(cols, rows, qs, ['health', 'status', 'index', 'uuid', 'pri', 'rep', 'docs.count', 'docs.deleted', 'store.size', 'pri.store.size', 'dataset.size'])


def cat_shards(qs, expr):
    names = resolve(expr) if expr else sorted(S['indices'])
    cols = {'index': 's', 'shard': 'num', 'prirep': 's', 'state': 's', 'docs': 'num', 'store': 'bytes', 'dataset': 'bytes', 'ip': 's', 'node': 's',
            'id': 's', 'unassigned.reason': 's', 'unassigned.at': 's', 'unassigned.details': 's'}
    rows = []
    for n in names:
        ix = S['indices'][n]
        for c in sorted(ix['copies'], key=lambda c: (c['s'], not c['p'])):
            r = {'index': n, 'shard': c['s'], 'prirep': 'p' if c['p'] else 'r', 'state': c['state']}
            if c['node']:
                r.update(docs=ix['sdocs'][c['s']], store=ssize(ix, c['s']), dataset=ssize(ix, c['s']), ip=S['nodes'][c['node']]['ip'],
                         node=c['node'] + (' -> %s %s %s' % (S['nodes'][c['reloc']['to']]['ip'], S['nodes'][c['reloc']['to']]['id'], c['reloc']['to']) if c.get('reloc') else ''),
                         id=S['nodes'][c['node']]['id'][:4])
            else:
                u = c.get('un') or {}
                r.update({'unassigned.reason': u.get('reason'), 'unassigned.at': u.get('at'), 'unassigned.details': u.get('details')})
            rows.append(r)
    return cat_table(cols, rows, qs, ['index', 'shard', 'prirep', 'state', 'docs', 'store', 'dataset', 'ip', 'node'])


def cat_allocation(qs):
    cols = {'shards': 'num', 'shards.undesired': 'num', 'write_load.forecast': 's', 'disk.indices.forecast': 'bytes', 'disk.indices': 'bytes', 'disk.used': 'bytes',
            'disk.avail': 'bytes', 'disk.total': 'bytes', 'disk.percent': 'num', 'host': 's', 'ip': 's', 'node': 's', 'node.role': 's'}
    rows = []
    for n in sorted(S['nodes']):
        u, t = node_used(n), S['nodes'][n]['total']
        di = u - S['nodes'][n]['base']
        rows.append({'shards': nshards_on(n), 'shards.undesired': 0, 'write_load.forecast': '0.0', 'disk.indices.forecast': di, 'disk.indices': di, 'disk.used': u,
                     'disk.avail': t - u, 'disk.total': t, 'disk.percent': int(u * 100 // t), 'host': S['nodes'][n]['ip'], 'ip': S['nodes'][n]['ip'], 'node': n, 'node.role': 'di'})
    un = sum(1 for ix in S['indices'].values() for c in ix['copies'] if c['state'] == 'UNASSIGNED')
    if un:
        rows.append({'shards': un, 'node': 'UNASSIGNED'})
    return cat_table(cols, rows, qs, ['shards', 'shards.undesired', 'write_load.forecast', 'disk.indices.forecast', 'disk.indices', 'disk.used', 'disk.avail', 'disk.total',
                                      'disk.percent', 'host', 'ip', 'node', 'node.role'])


def cat_aliases(qs, expr):
    cols = {'alias': 's', 'index': 's', 'filter': 's', 'routing.index': 's', 'routing.search': 's', 'is_write_index': 's'}
    rows = []
    for a, mem in sorted(alias_state().items()):
        if expr and not any(fnmatch.fnmatchcase(a, p) for p in expr.split(',')):
            continue
        for n, f in mem:
            rows.append({'alias': a, 'index': n, 'filter': '-', 'routing.index': '-', 'routing.search': '-', 'is_write_index': '-' if f is None else str(f).lower()})
    return cat_table(cols, rows, qs, list(cols))


def cat_health(qs):
    h = health()
    t = now()
    cols = {'epoch': 'num', 'timestamp': 's', 'cluster': 's', 'status': 's', 'node.total': 'num', 'node.data': 'num', 'shards': 'num', 'pri': 'num', 'relo': 'num',
            'init': 'num', 'unassign': 'num', 'unassign.pri': 'num', 'pending_tasks': 'num', 'max_task_wait_time': 's', 'active_shards_percent': 's'}
    r = {'epoch': t // 1000, 'timestamp': time.strftime('%H:%M:%S', time.gmtime(t / 1000)), 'cluster': S['cluster'], 'status': h['status'], 'node.total': h['number_of_nodes'],
         'node.data': h['number_of_data_nodes'], 'shards': h['active_shards'], 'pri': h['active_primary_shards'], 'relo': h['relocating_shards'], 'init': h['initializing_shards'],
         'unassign': h['unassigned_shards'], 'unassign.pri': h['unassigned_primary_shards'], 'pending_tasks': 0, 'max_task_wait_time': '-', 'active_shards_percent': '%.1f%%' % h['active_shards_percent_as_number']}
    return cat_table(cols, [r], qs, list(cols))


# ---------------------------------------------------------------- HTTP
GLOBAL = {'pretty', 'human', 'error_trace'}
CATP = {'v', 'h', 's', 'bytes', 'format', 'help', 'expand_wildcards', 'local', 'master_timeout', 'health', 'pri', 'time'}
PARAMS = {'root': set(), 'health': {'wait_for_status', 'timeout', 'master_timeout', 'level', 'local', 'wait_for_no_relocating_shards', 'wait_for_no_initializing_shards',
                                    'wait_for_active_shards', 'wait_for_nodes', 'wait_for_events', 'expand_wildcards'},
          'csettings': {'flat_settings', 'include_defaults', 'master_timeout', 'timeout', 'local'}, 'explain': {'include_disk_info', 'include_yes_decisions', 'master_timeout'},
          'reroute': {'retry_failed', 'dry_run', 'explain', 'metric', 'master_timeout', 'timeout'}, 'cat': CATP,
          'tasks': {'actions', 'detailed', 'group_by', 'nodes', 'parent_task_id', 'wait_for_completion', 'timeout'}, 'task': {'wait_for_completion', 'timeout'},
          'cancel': {'actions', 'nodes', 'parent_task_id', 'wait_for_completion'},
          'reindex': {'wait_for_completion', 'refresh', 'timeout', 'requests_per_second', 'slices', 'scroll', 'max_docs', 'wait_for_active_shards', 'require_alias'},
          'aliases': {'master_timeout', 'timeout'}, 'alias': {'expand_wildcards', 'ignore_unavailable', 'allow_no_indices', 'local', 'master_timeout', 'timeout'},
          'bulk': {'refresh', 'routing', 'timeout', 'wait_for_active_shards', 'pipeline', 'require_alias'},
          'doc': {'refresh', 'routing', 'timeout', 'op_type', 'wait_for_active_shards', 'pipeline', 'require_alias', 'if_seq_no', 'if_primary_term'},
          'index': {'master_timeout', 'timeout', 'wait_for_active_shards', 'flat_settings', 'include_defaults', 'expand_wildcards', 'ignore_unavailable', 'allow_no_indices'},
          'isettings': {'flat_settings', 'include_defaults', 'master_timeout', 'timeout', 'preserve_existing', 'expand_wildcards', 'ignore_unavailable', 'allow_no_indices', 'reopen'},
          'mapping': {'master_timeout', 'timeout', 'expand_wildcards', 'ignore_unavailable', 'allow_no_indices', 'write_index_only'},
          'count': {'q', 'expand_wildcards', 'ignore_unavailable', 'allow_no_indices'}, 'search': {'size', 'from', 'track_total_hits', 'expand_wildcards', 'ignore_unavailable', 'allow_no_indices'},
          'refresh': {'expand_wildcards', 'ignore_unavailable', 'allow_no_indices'},
          'forcemerge': {'only_expunge_deletes', 'max_num_segments', 'flush', 'wait_for_completion', 'expand_wildcards', 'ignore_unavailable', 'allow_no_indices'},
          'rollover': {'dry_run', 'master_timeout', 'timeout', 'wait_for_active_shards', 'lazy'}, 'lab': set()}


def wait_health(qs, names):
    want = qs.get('wait_for_status', [None])[0]
    norel = 'wait_for_no_relocating_shards' in qs and qs['wait_for_no_relocating_shards'][0] in ('', 'true')
    noinit = 'wait_for_no_initializing_shards' in qs and qs['wait_for_no_initializing_shards'][0] in ('', 'true')
    rank = {'green': 0, 'yellow': 1, 'red': 2}
    if want is not None and want not in rank:
        raise E(400, 'illegal_argument_exception', 'unknown cluster health status [%s]' % want)
    tmo = ptime(qs.get('timeout', ['30s'])[0], 'timeout')
    end = now() + tmo
    while True:
        with LOCK:
            tick()
            h = health(names)
        ok = (want is None or rank[h['status']] <= rank[want]) and (not norel or h['relocating_shards'] == 0) and (not noinit or h['initializing_shards'] == 0)
        if ok or (want is None and not norel and not noinit):
            return 200, h
        if now() >= end:
            h['timed_out'] = True
            return 408, h
        time.sleep(0.2)


class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, *a):
        pass

    def send(self, code, obj, pretty=False):
        if isinstance(obj, str):
            b, ct = obj.encode(), 'text/plain; charset=UTF-8'
        else:
            b, ct = ((json.dumps(obj, ensure_ascii=False, indent=2) + '\n') if pretty else json.dumps(obj, ensure_ascii=False, separators=(',', ':'))).encode(), 'application/json'
        self.send_response(code)
        self.send_header('Content-Type', ct)
        self.send_header('Content-Length', str(len(b)))
        self.send_header('X-Lab-Token', TOKEN)
        self.send_header('X-elastic-product', 'Elasticsearch')
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(b)

    def any(self):
        u = urlsplit(self.path)
        qs = parse_qs(u.query, keep_blank_values=True)
        parts = [unquote(x) for x in u.path.split('/') if x]
        n = int(self.headers.get('Content-Length') or 0)
        raw = self.rfile.read(n) if n else b''
        pretty = 'pretty' in qs and qs['pretty'][0] in ('', 'true')
        try:
            code, obj = self.route(parts, qs, raw, u.path)
            if isinstance(obj, (dict, list)) and 'format' in qs and qs['format'][0] == 'json' and isinstance(obj, list):
                pass
            return self.send(code, obj, pretty)
        except E as e:
            return self.send(e.st, err_body(e), pretty)
        except Exception as e:
            traceback.print_exc()
            return self.send(500, err_body(E(500, 'exception', '%s: %s' % (type(e).__name__, e))), pretty)

    def route(self, parts, qs, raw, path):
        m = self.command
        ct = (self.headers.get('Content-Type') or '').lower()
        nd = len(parts) >= 1 and parts[-1] == '_bulk'
        if raw.strip() and 'json' not in ct:
            # ES 8 은 본문의 Content-Type 을 검사한다. curl -d 에 헤더를 안 주면 application/x-www-form-urlencoded 로 간다
            return 406, {"error": "Content-Type header [%s] is not supported" % (self.headers.get('Content-Type') or ''), "status": 406}
        body = {}
        if raw.strip() and not nd:
            try:
                body = json.loads(raw)
            except ValueError as e:
                raise E(400, 'x_content_parse_exception', '[1:1] Unexpected character: %s' % str(e).split(':')[0])

        def P(kind):
            bad = sorted(k for k in qs if k not in GLOBAL and k not in PARAMS[kind])
            if bad:
                raise E(400, 'illegal_argument_exception', 'request [%s] contains unrecognized parameter%s: %s' % (path, 's' if len(bad) > 1 else '', ', '.join('[%s]' % k for k in bad)))

        def need(*ms):
            if m not in ms:
                raise E(405, 'method_not_allowed', 'Incorrect HTTP method for uri [%s] and method [%s], allowed: [%s]' % (path, m, ', '.join(ms)))
        if parts[:2] == ['_cluster', 'health']:
            P('health')
            need('GET', 'HEAD')
            names = resolve(parts[2]) if len(parts) > 2 else None
            return wait_health(qs, names)
        with LOCK:
            tick()
            r = self.route_locked(parts, qs, raw, body, path, m, P, need, nd)
            save()
        if isinstance(r, tuple) and len(r) == 3:
            # 기다리는 reindex: 잠금 없이 끝날 때까지 기다린다
            tid = r[2]
            while True:
                time.sleep(0.2)
                with LOCK:
                    tick()
                    tk = S['tasks'][tid]
                    if tk.get('done'):
                        save()
                        return 200, task_result(tk)
        return r

    def route_locked(self, parts, qs, raw, body, path, m, P, need, nd):
        if parts == ['_lab', 'state']:
            return 200, S
        if not parts:
            P('root')
            return 200, {"name": sorted(S['nodes'])[0], "cluster_name": S['cluster'], "cluster_uuid": S.get('cluster_uuid', 'x'),
                         "version": {"number": "8.15.0", "build_flavor": "default", "build_type": "docker", "lucene_version": "9.11.1", "minimum_wire_compatibility_version": "7.17.0",
                                     "minimum_index_compatibility_version": "7.0.0"}, "tagline": "You Know, for Search"}
        p0 = parts[0]
        if p0 == '_cluster':
            if parts[1:] == ['settings']:
                P('csettings')
                need('GET', 'PUT')
                if m == 'GET':
                    f = qs.get('flat_settings', ['false'])[0] in ('', 'true')
                    out = {k: (dict(S[k]) if f else nest(S[k])) for k in ('persistent', 'transient')}
                    if qs.get('include_defaults', ['false'])[0] in ('', 'true'):
                        d = {k: v for k, v in CDEF.items() if k not in S['persistent'] and k not in S['transient']}
                        out['defaults'] = d if f else nest(d)
                    return 200, out
                if not isinstance(body, dict) or not body or set(body) - {'persistent', 'transient'}:
                    raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: no settings to update;')
                chg = {}
                for layer in ('persistent', 'transient'):
                    if layer not in body:
                        continue
                    fl = flat(body[layer]) if isinstance(body[layer], dict) else None
                    if fl is None:
                        raise E(400, 'x_content_parse_exception', '[%s] must be an object' % layer)
                    for k in fl:
                        if k not in CDEF and not CFILTER.match(k):
                            raise E(400, 'illegal_argument_exception', '%s setting [%s], not recognized' % (layer, k))
                    for k, v in fl.items():
                        if v is None:
                            S[layer].pop(k, None)
                        else:
                            S[layer][k] = sval(v)
                    chg[layer] = nest({k: sval(v) for k, v in fl.items() if v is not None})
                S['hist'].append({'type': 'csettings', 't': now(), 'persistent': dict(S['persistent']), 'transient': dict(S['transient'])})
                tick()
                return 200, {"acknowledged": True, "persistent": chg.get('persistent', {}), "transient": chg.get('transient', {})}
            if parts[1:] == ['allocation', 'explain']:
                P('explain')
                need('GET', 'POST')
                if body:
                    for k in body:
                        if k not in ('index', 'shard', 'primary', 'current_node'):
                            raise E(400, 'x_content_parse_exception', '[1:2] [cluster/allocation/explain] unknown field [%s]' % k)
                    if not all(k in body for k in ('index', 'shard', 'primary')):
                        raise E(400, 'illegal_argument_exception', 'Explain request must specify all of [index, shard, primary] or none of them')
                    name = body['index']
                    if name not in S['indices']:
                        raise E(404, 'index_not_found_exception', 'no such index [%s]' % name, index=name)
                    ix = S['indices'][name]
                    s = int(body['shard'])
                    if s >= nshards(ix) or s < 0:
                        raise E(400, 'illegal_argument_exception', 'No shard id [%d] found for index [%s]' % (s, name))
                    cs = [c for c in copies(ix, s) if c['p'] == truthy(body['primary'])]
                    if 'current_node' in body:
                        cs = [c for c in cs if c['node'] == body['current_node']] or cs
                    cs.sort(key=lambda c: c['state'] != 'UNASSIGNED')
                    return 200, explain(name, ix, cs[0])
                for name in sorted(S['indices']):
                    for c in sorted(S['indices'][name]['copies'], key=lambda c: (not c['p'], c['s'])):
                        if c['state'] == 'UNASSIGNED':
                            return 200, explain(name, S['indices'][name], c)
                raise E(400, 'illegal_argument_exception', 'No shard was specified in the request which means the response should explain a randomly-chosen unassigned shard, but there are no unassigned shards in this cluster. '
                        'To explain the allocation of an assigned shard you must specify the target shard in the request.')
            if parts[1:] == ['reroute']:
                P('reroute')
                need('POST')
                return 200, reroute(body, qs)
            raise E(400, 'illegal_argument_exception', 'no handler found for uri [%s] and method [%s]' % (path, m))
        if p0 == '_cat':
            P('cat')
            need('GET')
            what = parts[1] if len(parts) > 1 else ''
            expr = parts[2] if len(parts) > 2 else None
            fn = {'indices': lambda: cat_indices(qs, expr), 'shards': lambda: cat_shards(qs, expr), 'allocation': lambda: cat_allocation(qs),
                  'aliases': lambda: cat_aliases(qs, expr), 'health': lambda: cat_health(qs)}.get(what)
            if fn is None:
                if not what:
                    return 200, '=^.^=\n/_cat/allocation\n/_cat/shards\n/_cat/shards/{index}\n/_cat/indices\n/_cat/indices/{index}\n/_cat/aliases\n/_cat/aliases/{alias}\n/_cat/health\n'
                raise E(400, 'illegal_argument_exception', 'no handler found for uri [%s] and method [%s]' % (path, m))
            return 200, fn()
        if p0 == '_tasks':
            if len(parts) == 1:
                P('tasks')
                need('GET')
                acts = qs.get('actions', ['*'])[0].split(',')
                det = 'detailed' in qs and qs['detailed'][0] in ('', 'true')
                live = {tid: tk for tid, tk in S['tasks'].items() if not tk.get('done') and any(fnmatch.fnmatchcase(tk['action'], a) for a in acts)}
                if qs.get('group_by', ['nodes'])[0] == 'none':
                    return 200, {"tasks": [task_obj(t, k, det) for t, k in live.items()]}
                if qs.get('group_by', ['nodes'])[0] == 'parents':
                    return 200, {"tasks": {t: task_obj(t, k, det) for t, k in live.items()}}
                nodes = {}
                for tid, tk in live.items():
                    nn = next(n for n, x in S['nodes'].items() if x['id'] == tid.split(':')[0])
                    nodes.setdefault(tid.split(':')[0], {"name": nn, "transport_address": S['nodes'][nn]['ip'] + ':9300', "host": S['nodes'][nn]['ip'], "ip": S['nodes'][nn]['ip'] + ':9300',
                                                         "roles": ["data", "ingest"], "tasks": {}})['tasks'][tid] = task_obj(tid, tk, det)
                return 200, {"nodes": nodes}
            tid = parts[1]
            if not re.match(r'^[^:]+:\d+$', tid):
                raise E(400, 'illegal_argument_exception', 'malformed task id %s' % tid)
            tk = S['tasks'].get(tid)
            if len(parts) == 3 and parts[2] == '_cancel':
                P('cancel')
                need('POST')
                if tk is None or tk.get('done'):
                    return 200, {"node_failures": [], "nodes": {}} if tk is None else {"nodes": {}}
                tk['cancelled'] = True
                tk['done'] = True
                tk['end'] = now()
                nn = next(n for n, x in S['nodes'].items() if x['id'] == tid.split(':')[0])
                return 200, {"nodes": {tid.split(':')[0]: {"name": nn, "roles": ["data", "ingest"], "tasks": {tid: task_obj(tid, tk)}}}}
            P('task')
            need('GET')
            if tk is None:
                raise E(404, 'resource_not_found_exception', 'task [%s] belongs to the node [%s] which isn\'t part of the cluster and there is no record of the task' % (tid, tid.split(':')[0]))
            if tk.get('done') and not tk.get('wfc'):
                S['hist'].append({'type': 'task_get', 'task': tid, 't': now(), 'completed': True})
            out = {"completed": bool(tk.get('done')), "task": task_obj(tid, tk)}
            if tk.get('done'):
                out['response'] = task_result(tk)
            return 200, out
        if p0 == '_reindex':
            P('reindex')
            need('POST')
            tid, tk = reindex(body, qs)
            if not tk['wfc']:
                return 200, {"task": tid}
            return (200, None, tid)
        if p0 == '_aliases':
            P('aliases')
            need('POST')
            apply_aliases(body.get('actions') if isinstance(body, dict) else None)
            return 200, {"acknowledged": True, "errors": False}
        if p0 == '_alias':
            P('alias')
            need('GET', 'HEAD')
            names = sorted(S['indices'])
            al = parts[1] if len(parts) > 1 else None
            out = alias_get(names, al)
            if al and not out:
                return 404, {"error": "alias [%s] missing" % al, "status": 404}
            return 200, out
        if p0 == '_bulk':
            P('bulk')
            need('POST', 'PUT')
            return 200, self.bulk(raw, None)
        if p0 in ('_count', '_search', '_refresh', '_forcemerge', '_settings', '_mapping'):
            parts = ['_all'] + parts
            p0 = '_all'
        if p0.startswith('_') and p0 != '_all':
            raise E(400, 'illegal_argument_exception', 'no handler found for uri [%s] and method [%s]' % (path, m))
        rest = parts[1:]
        if not rest:
            P('index')
            if m == 'PUT':
                create_index(p0, body if isinstance(body, dict) else {})
                return 200, {"acknowledged": True, "shards_acknowledged": True, "index": p0}
            if m == 'DELETE':
                ps = p0.split(',')
                if truthy(cset('action.destructive_requires_name')) and any('*' in x or x == '_all' for x in ps):
                    raise E(400, 'illegal_argument_exception', 'Wildcard expressions or all indices are not allowed')
                for x in ps:
                    if x not in S['indices'] and any(x in ix['aliases'] for ix in S['indices'].values()):
                        raise E(400, 'illegal_argument_exception', 'The provided expression [%s] matches an alias, specify the corresponding concrete indices instead.' % x)
                names = resolve(p0, allow_alias=False)
                had = any(S['indices'][x]['aliases'] for x in names)
                for x in names:
                    del S['indices'][x]
                S['hist'].append({'type': 'delete', 'indices': names, 't': now()})
                if had:
                    S['hist'].append({'type': 'aliases', 't': now(), 'state': alias_state()})
                tick()
                return 200, {"acknowledged": True}
            need('GET', 'HEAD', 'PUT', 'DELETE')
            names = resolve(p0)
            return 200, {n: {"aliases": S['indices'][n]['aliases'], "mappings": S['indices'][n]['mappings'], "settings": self.isettings(n, False)} for n in names}
        r0 = rest[0]
        if r0 == '_settings':
            P('isettings')
            if m == 'GET':
                f = qs.get('flat_settings', ['false'])[0] in ('', 'true')
                return 200, {n: {"settings": self.isettings(n, f)} for n in resolve(p0)}
            need('GET', 'PUT')
            names = resolve(p0)
            st = norm_isettings(body)
            if not st:
                raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: no settings to update;')
            for k in st:
                if k in ISTATIC:
                    raise E(400, 'illegal_argument_exception', "Can't update non dynamic settings [[%s]] for open indices [%s]" % (k, ', '.join('[%s/%s]' % (n, S['indices'][n]['uuid']) for n in names)))
                if k not in IDYN and not IFILTER.match(k):
                    raise E(400, 'illegal_argument_exception', 'unknown setting [%s] please check that any required plugins are installed, or check the breaking changes documentation for removed settings' % k)
                if k == 'index.number_of_replicas' and st[k] is not None and not re.match(r'^\d+$', st[k]):
                    raise E(400, 'illegal_argument_exception', 'Failed to parse value [%s] for setting [index.number_of_replicas]' % st[k])
                if k == 'index.refresh_interval' and st[k] is not None and st[k] != '-1':
                    ptime(st[k], k)
            for n in names:
                ix = S['indices'][n]
                for k, v in st.items():
                    if v is None:
                        ix['settings'].pop(k, None)
                    else:
                        ix['settings'][k] = v
                    if k == 'index.number_of_replicas':
                        self.set_replicas(n, ix, int(v if v is not None else 1))
                S['hist'].append({'type': 'isettings', 'index': n, 't': now(), 'set': st})
            tick()
            return 200, {"acknowledged": True}
        if r0 == '_mapping':
            P('mapping')
            names = resolve(p0)
            if m == 'GET':
                return 200, {n: {"mappings": S['indices'][n]['mappings']} for n in names}
            need('GET', 'PUT', 'POST')
            for n in names:
                ix = S['indices'][n]
                new = merge_mapping(ix['mappings'], body, n)
                lim = int(iset(ix, 'index.mapping.total_fields.limit'))
                if count_fields(new['properties']) + len(new.get('runtime', {})) > lim:
                    raise E(400, 'illegal_argument_exception', 'Limit of total fields [%d] has been exceeded' % lim)
                ix['mappings'] = new
            S['hist'].append({'type': 'mapping', 'indices': names, 't': now(), 'body': body})
            return 200, {"acknowledged": True}
        if r0 == '_alias' or r0 == '_aliases':
            P('alias')
            names = resolve(p0)
            if m == 'GET':
                return 200, alias_get(names, rest[1] if len(rest) > 1 else None)
            if len(rest) < 2:
                raise E(400, 'illegal_argument_exception', 'no handler found for uri [%s] and method [%s]' % (path, m))
            if m in ('PUT', 'POST'):
                spec = dict(body or {})
                apply_aliases([{"add": dict({"indices": names, "alias": rest[1]}, **({"is_write_index": spec['is_write_index']} if 'is_write_index' in spec else {}))}])
                return 200, {"acknowledged": True}
            need('GET', 'PUT', 'POST', 'DELETE')
            apply_aliases([{"remove": {"indices": names, "alias": rest[1]}}])
            return 200, {"acknowledged": True}
        if r0 == '_doc' or r0 == '_create':
            P('doc')
            if m == 'GET':
                raise E(400, 'illegal_argument_exception', '[lab] 이 흉내 서버는 문서 내용을 돌려주지 않습니다(건수만 셉니다)')
            need('GET', 'PUT', 'POST')
            if m == 'PUT' and len(rest) < 2:
                raise E(405, 'method_not_allowed', 'Incorrect HTTP method for uri [%s] and method [PUT], allowed: [POST]' % path)
            r = write_doc(p0, body, rest[1] if len(rest) > 1 else None, 'create' if r0 == '_create' else 'index')
            ix = S['indices'][r['_index']]
            S['hist'].append({'type': 'write', 'index': r['_index'], 'n': 1, 't': now(), 'refresh': iset(ix, 'index.refresh_interval'), 'replicas': iset(ix, 'index.number_of_replicas')})
            return (201 if r['result'] == 'created' else 200), r
        if r0 == '_bulk':
            P('bulk')
            need('POST', 'PUT')
            return 200, self.bulk(raw, p0)
        if r0 in ('_count', '_search'):
            P('count' if r0 == '_count' else 'search')
            need('GET', 'POST')
            names = resolve(p0)
            q = body.get('query') if isinstance(body, dict) else None
            if q is not None and list(q) != ['match_all']:
                raise E(400, 'illegal_argument_exception', '[lab] 이 흉내 서버는 질의 없이(또는 match_all 로) 전체 건수만 셉니다')
            for n in names:
                if ihealth(S['indices'][n]) == 'red':
                    raise E(503, 'search_phase_execution_exception', 'all shards failed') if all(not pri_active(S['indices'][n], s) for s in range(nshards(S['indices'][n]))) else E(503, 'no_shard_available_action_exception', 'No shard available for [%s]' % n)
            cnt = sum(S['indices'][x]['vis'] for x in names)
            tot = sum(nshards(S['indices'][x]) for x in names)
            sh = {"total": tot, "successful": tot, "skipped": 0, "failed": 0}
            if r0 == '_count':
                return 200, {"count": cnt, "_shards": sh}
            return 200, {"took": 1, "timed_out": False, "_shards": sh, "hits": {"total": {"value": min(cnt, 10000), "relation": "eq" if cnt <= 10000 else "gte"}, "max_score": None, "hits": []}}
        if r0 == '_refresh':
            P('refresh')
            need('GET', 'POST')
            names = resolve(p0)
            for x in names:
                S['indices'][x]['vis'] = docs_of(S['indices'][x])
            S['hist'].append({'type': 'refresh', 'indices': names, 't': now()})
            tot = sum(len(S['indices'][x]['copies']) for x in names)
            ok = sum(1 for x in names for c in S['indices'][x]['copies'] if c['state'] in ('STARTED', 'RELOCATING'))
            return 200, {"_shards": {"total": tot, "successful": ok, "failed": 0}}
        if r0 == '_forcemerge':
            P('forcemerge')
            need('POST')
            names = resolve(p0)
            exp = 'only_expunge_deletes' in qs and qs['only_expunge_deletes'][0] in ('', 'true')
            mx = qs.get('max_num_segments', [None])[0]
            if exp and mx is not None:
                raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: cannot set only_expunge_deletes and max_num_segments at the same time, those two parameters are mutually exclusive;')
            for x in names:
                ix = S['indices'][x]
                for s in range(nshards(ix)):
                    if not exp or ix['sdel'][s] > 0.1 * (ix['sdocs'][s] + ix['sdel'][s]):
                        ix['sdel'][s] = 0
                ix['merges'] = ix.get('merges', 0) + 1
            S['hist'].append({'type': 'forcemerge', 'indices': names, 'expunge': exp, 'max_num_segments': mx, 't': now()})
            tot = sum(len(S['indices'][x]['copies']) for x in names)
            return 200, {"_shards": {"total": tot, "successful": tot, "failed": 0}}
        if r0 == '_rollover':
            P('rollover')
            need('POST')
            return 200, rollover(p0, rest[1] if len(rest) > 1 else None, body if isinstance(body, dict) else {}, qs)
        raise E(400, 'illegal_argument_exception', 'no handler found for uri [%s] and method [%s]' % (path, m))

    def isettings(self, n, f):
        ix = S['indices'][n]
        st = dict(ix['settings'])
        st.setdefault('index.number_of_shards', IDEF['index.number_of_shards'])
        st.setdefault('index.number_of_replicas', IDEF['index.number_of_replicas'])
        st.update({'index.uuid': ix['uuid'], 'index.creation_date': str(ix['created']), 'index.provided_name': n})
        return st if f else {"index": nest(st)['index']}

    def set_replicas(self, n, ix, rep):
        for s in range(nshards(ix)):
            cs = copies(ix, s)
            reps = [c for c in cs if not c['p']]
            if len(reps) < rep:
                for _ in range(rep - len(reps)):
                    ix['copies'].append({'s': s, 'p': False, 'node': None, 'state': 'UNASSIGNED', 'aid': uid(), 'un': {'reason': 'REPLICA_ADDED', 'at': iso(now())}})
            elif len(reps) > rep:
                order = sorted(reps, key=lambda c: (c['state'] != 'UNASSIGNED', not (c['node'] and filter_dec(ix, c['node'])), c['state'] != 'INITIALIZING', c['node'] or ''))
                for c in order[:len(reps) - rep]:
                    ix['copies'].remove(c)

    def bulk(self, raw, default):
        txt = raw.decode('utf-8', 'replace')
        if txt and not txt.endswith('\n'):
            raise E(400, 'illegal_argument_exception', 'The bulk request must be terminated by a newline [\\n]')
        lines = [l for l in txt.split('\n') if l.strip()]
        items, errors, i = [], False, 0
        t0 = now()
        while i < len(lines):
            try:
                act = json.loads(lines[i])
            except ValueError:
                raise E(400, 'x_content_parse_exception', '[1:2] Malformed action/metadata line [%d], expected START_OBJECT or END_OBJECT but found [VALUE_STRING]' % (i + 1))
            if not isinstance(act, dict) or len(act) != 1:
                raise E(400, 'illegal_argument_exception', 'Malformed action/metadata line [%d], expected a simple value for field [_index] but found [START_OBJECT]' % (i + 1))
            (op, meta), = act.items()
            if op not in ('index', 'create', 'delete', 'update'):
                raise E(400, 'illegal_argument_exception', 'Malformed action/metadata line [%d], expected field [create], [delete], [index] or [update] but found [%s]' % (i + 1, op))
            tgt = meta.get('_index') or default
            if tgt is None:
                raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: index is missing;')
            if op == 'delete':
                i += 1
                items.append({op: {"_index": tgt, "_id": meta.get('_id'), "status": 404, "result": "not_found"}})
                continue
            if i + 1 >= len(lines):
                raise E(400, 'illegal_argument_exception', 'The bulk request must be terminated by a newline [\\n]')
            try:
                doc = json.loads(lines[i + 1])
            except ValueError:
                doc = None
            i += 2
            try:
                if op == 'update':
                    raise E(400, 'illegal_argument_exception', '[lab] 이 흉내 서버의 _bulk 는 index·create 만 압니다')
                r = write_doc(tgt, doc, meta.get('_id'), op)
                r['status'] = 201 if r['result'] == 'created' else 200
                items.append({op: r})
            except E as e:
                errors = True
                d = {"_index": tgt, "_id": meta.get('_id') or uid(20), "status": e.st, "error": dict({"type": e.typ, "reason": e.reason}, **e.extra)}
                if e.typ == 'cluster_block_exception' or e.typ == 'unavailable_shards_exception':
                    pass
                items.append({op: d})
        okn = {}
        for it in items:
            (_, d), = it.items()
            if d.get('status') in (200, 201):
                okn[d['_index']] = okn.get(d['_index'], 0) + 1
        for nm, k in okn.items():
            ix = S['indices'][nm]
            S['hist'].append({'type': 'bulk', 'index': nm, 'n': k, 't': now(), 'refresh': iset(ix, 'index.refresh_interval'), 'replicas': iset(ix, 'index.number_of_replicas')})
        return {"errors": errors, "took": max(1, now() - t0), "items": items}

    do_GET = do_POST = do_PUT = do_DELETE = do_HEAD = any


ThreadingHTTPServer.allow_reuse_address = True
ThreadingHTTPServer.daemon_threads = True
with LOCK:
    tick()
    save()
ThreadingHTTPServer(('127.0.0.1', 9200), H).serve_forever()
'''

# setup 이 상태를 만드는 데 쓰는 도우미(파이썬). 기준값은 /var/tmp/.lab_* 에 쓴다
BUILD = r'''
import json, os, random, shutil, string, time, subprocess, urllib.request, signal, secrets, datetime
r = random.Random()
GB = 1024 ** 3
NOW = int(time.time() * 1000)
DAY = 86400000
def uid(n=22):
    return ''.join(r.choice(string.ascii_letters + string.digits + '_-') for _ in range(n))
def iso(ms):
    return time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime(ms / 1000)) + '.%03dZ' % (ms % 1000)
def new_state(cluster):
    return {'cluster': cluster, 'cluster_uuid': uid(), 'nodes': {}, 'persistent': {}, 'transient': {}, 'indices': {}, 'tasks': {}, 'hist': [], 'templates': {},
            'seq': r.randint(100000, 900000), 'version': r.randint(100, 900)}
def add_node(S, name, ip, total_gb, base_gb, attr=None):
    S['nodes'][name] = {'id': uid(), 'ip': ip, 'total': int(total_gb * GB), 'base': int(base_gb * GB), 'attr': attr or {}}
def add_index(S, name, place, docs, deleted=0, avg=800, created=None, settings=None, mappings=None, aliases=None):
    """place: 샤드마다 [primary 노드, replica 노드...]. None 이면 미할당"""
    n = len(place)
    rep = len(place[0]) - 1
    st = {'index.number_of_shards': str(n), 'index.number_of_replicas': str(rep)}
    st.update(settings or {})
    sd = [docs // n + (1 if i < docs % n else 0) for i in range(n)]
    dl = [deleted // n + (1 if i < deleted % n else 0) for i in range(n)]
    cps = []
    for s, nodes in enumerate(place):
        for k, nd in enumerate(nodes):
            cps.append({'s': s, 'p': k == 0, 'node': nd, 'state': 'STARTED' if nd else 'UNASSIGNED', 'aid': uid(), 'reloc': None,
                        'un': None if nd else {'reason': 'INDEX_CREATED', 'at': iso(NOW)}})
    S['indices'][name] = {'uuid': uid(), 'created': created or NOW - r.randint(1, 30) * DAY, 'settings': st, 'mappings': mappings or {'properties': {}},
                          'aliases': aliases or {}, 'sdocs': sd, 'sdel': dl, 'avg': avg, 'vis': docs, 'copies': cps, 'stale': {}}
    return S['indices'][name]
def spread(nodes, shards, rep, k=0):
    out = []
    for s in range(shards):
        out.append([nodes[(k + s + j) % len(nodes)] for j in range(rep + 1)])
    return out
def lab(name, v):
    json.dump(v, open('/var/tmp/.lab_' + name, 'w'))
'''

START = r'''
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
json.dump(S, open('/var/tmp/.es_ops.json', 'w'))
os.makedirs('/srv/es/bin', exist_ok=True)
open('/srv/es/bin/es_server.py', 'w').write(SERVER_SRC)
TOKEN = secrets.token_hex(8)
p = subprocess.Popen(['python3', '/srv/es/bin/es_server.py', TOKEN], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=open('/var/tmp/.es_err', 'w'), start_new_session=True)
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
'''.replace('SERVER_SRC', repr(ESOPS))


def es_setup(code):
    """code 는 BUILD 도우미로 상태 S 를 만든다. 그 뒤 서버를 띄운다"""
    prog = BUILD + "shutil.rmtree('/srv/es', ignore_errors=True); os.makedirs('/srv/es')\n" + code + START
    # 서버 소스가 커서 명령줄 한 인자 한도(128KiB)를 넘지 않게 gzip 으로 줄여 넣는다
    z = base64.b64encode(gzip.compress(prog.encode(), 9, mtime=0)).decode()
    return (f"rm -rf /tmp/*.txt /tmp/*.json /tmp/*.sh /tmp/*.ndjson /var/tmp/.lab_* /var/tmp/.es_ops.json; echo {z} | base64 -d | gunzip > /var/tmp/.lab_setup.py "
            "&& python3 /var/tmp/.lab_setup.py; rc=$?; rm -f /var/tmp/.lab_setup.py; exit $rc")


CHECK_LIB = r'''
import json, sys, time, urllib.request, urllib.error
def api(method, path, body=None, nd=False):
    data, h = None, {}
    if body is not None:
        data = (body if isinstance(body, str) else json.dumps(body)).encode()
        h['Content-Type'] = 'application/x-ndjson' if nd else 'application/json'
    req = urllib.request.Request('http://127.0.0.1:9200' + path, data, h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as f:
            t = f.read()
            return f.status, (json.loads(t) if t.strip()[:1] in (b'{', b'[') else t.decode())
    except urllib.error.HTTPError as e:
        t = e.read()
        return e.code, (json.loads(t) if t.strip()[:1] in (b'{', b'[') else t.decode())
def state():
    return api('GET', '/_lab/state')[1]
def lab(name):
    return json.load(open('/var/tmp/.lab_' + name))
def settle(cond, sec=3.0):
    # 옮기는 중인 샤드가 끝날 짧은 여유를 준다
    end = time.time() + sec
    while True:
        s = state()
        if cond(s) or time.time() > end:
            return s
        time.sleep(0.3)
def started(ix):
    return all(c['state'] == 'STARTED' for c in ix['copies'])
'''


def es_check(code):
    prog = CHECK_LIB + code
    return f"echo {base64.b64encode(prog.encode()).decode()} | base64 -d | python3 - >/dev/null 2>&1"


CT = "-H 'Content-Type: application/json'"

DOCS = [{"title": "Elasticsearch: Cluster allocation explain API", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/cluster-allocation-explain.html"},
        {"title": "Elasticsearch: Cluster reroute API (allocate_stale_primary)", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/cluster-reroute.html"},
        {"title": "Elasticsearch: Fix watermark errors", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/fix-watermark-errors.html"},
        {"title": "Elasticsearch: Mapping limit settings (total_fields.limit)", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/mapping-settings-limit.html"},
        {"title": "Elasticsearch: Aliases (write index)", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/aliases.html"}]

INTRO = ('이 실습 환경의 `127.0.0.1:9200` 은 Elasticsearch 8 흉내 서버입니다. 진짜처럼 설정·별칭·샤드 배치를 기억하고, 응답 꼴과 오류(type·reason·상태 코드)도 같습니다. '
         '본문을 보낼 때는 `-H \'Content-Type: application/json\'` 을 붙입니다(빼면 406). 흉내 서버는 문서 내용을 돌려주지 않고 건수만 셉니다.')

b = SetBuilder(1456, 'Elasticsearch 장애 손연습 3: 미할당 이유 두 가지, 오래된 복사본으로 red 살리기, 디스크 flood stage, 필드 수 한도, 쓰기 인덱스 없는 별칭',
                   '상태를 기억하는 Elasticsearch 흉내 클러스터에 curl 로 직접 고칩니다. allocation explain 으로 미할당 이유를 읽고 고치기, 노드를 잃어 red 가 된 샤드를 '
                   '오래된 복사본으로 되살리기, 디스크가 차서 읽기 전용이 된 인덱스를 보관 기간에 맞춰 정리하기, 필드 수 한도에 걸린 색인을 한도를 올리지 않고 풀기, '
                   '두 인덱스에 걸린 별칭에 쓰기 인덱스 정하기를 합니다.',
               'linux', 'Elasticsearch', 154, 126, '🩺', DOCS, 1456)
b.use_case = 'Elasticsearch 클러스터가 yellow·red 가 되거나 색인이 429·400 으로 막혔을 때, 오류 응답과 explain 을 읽고 데이터를 지키면서 바로 고칠 수 있어요.'

# ---------- 1. 이유가 다른 미할당 replica 두 개
S1 = es_setup(r'''
S = new_state('shop-prod')
ns = ['es-data-1', 'es-data-2', 'es-data-3']
hot = r.choice(ns)
for i, n in enumerate(ns):
    add_node(S, n, '10.0.1.%d' % (11 + i), 500, r.randint(60, 120), {'box_type': 'hot' if n == hot else 'warm'})
others = [n for n in ns if n != hot]
for k, nm in enumerate(['orders-2026.12', 'customers', 'products-v3']):
    add_index(S, nm, spread(ns, r.choice([1, 2, 3]), 1, k), r.randint(200000, 900000), avg=700)
a = r.choice(['clicks-2026.12.%02d' % r.randint(10, 16), 'events-hot-2026.12.%02d' % r.randint(10, 16)])
ia = add_index(S, a, [[hot, None]], r.randint(300000, 800000), settings={'index.routing.allocation.require.box_type': 'hot'})
bname = r.choice(['sessions-2026.12', 'carts-2026.12'])
pb, rb = r.sample(ns, 2)
ib = add_index(S, bname, [[pb, None], [rb, pb]], r.randint(100000, 400000))
for c in ib['copies']:
    if c['s'] == 0 and not c['p']:
        c['un'] = {'reason': 'ALLOCATION_FAILED', 'at': iso(NOW - r.randint(3, 9) * 3600000), 'failed': 5, 'last_node': rb,
                   'details': 'failed shard on node [%s]: failed recovery, failure RecoveryFailedException[[%s][0]: Recovery failed from {%s} into {%s}]; nested: IOException[No space left on device]' % (S['nodes'][rb]['id'], bname, pb, rb)}
for c in ia['copies']:
    if not c['p']:
        c['un'] = {'reason': 'INDEX_CREATED', 'at': iso(NOW - r.randint(1, 5) * 3600000)}
lab('keep', {n: ix['uuid'] for n, ix in S['indices'].items()})
lab('pair', [a, bname])
''')

C1 = es_check(r'''
keep = lab('keep')
s = settle(lambda s: all(started(ix) for ix in s['indices'].values()), 4)
if set(s['indices']) != set(keep) or any(s['indices'][n]['uuid'] != u for n, u in keep.items()):
    sys.exit(1)
for n in lab('pair'):
    ix = s['indices'][n]
    if ix['settings'].get('index.number_of_replicas') != '1' or len(ix['copies']) != 2 * int(ix['settings']['index.number_of_shards']):
        sys.exit(1)
if not all(started(ix) for ix in s['indices'].values()):
    sys.exit(1)
''')

b.nt('이유가 다른 미할당 replica 두 개를 explain 으로 읽고 고치기',
     INTRO + '\n\n'
     '아침부터 클러스터가 **yellow** 입니다. `_cat/shards` 를 보면 replica 두 개가 `UNASSIGNED` 인데, 두 인덱스의 원인이 서로 다릅니다. '
     '`_cluster/allocation/explain` 으로 각 샤드가 왜 배치되지 않는지 읽고, 원인을 고쳐 클러스터를 **green** 으로 돌리세요.\n\n'
     '- explain 에 본문이 없으면 미할당 샤드 하나를 골라 설명합니다. 특정 샤드를 물으려면 본문에 `{"index": "이름", "shard": 0, "primary": false}` 를 줍니다.\n'
     '- 응답의 `node_allocation_decisions` 에 노드마다 막은 판정자(`decider`)와 이유(`explanation`)가 나옵니다.\n'
     '- 어젯밤 한 데이터 노드의 디스크가 잠깐 가득 찼다가 정리됐습니다. 지금 디스크는 모두 여유가 있습니다.\n'
     '- replica 수를 0 으로 줄여 green 을 만드는 것은 답이 아닙니다(replica 는 1 로 둡니다). 인덱스를 지우고 다시 만들지도 않습니다.',
     '판정자 이름이 `filter` 면 인덱스나 클러스터 설정의 배치 조건(노드 이름·속성)을, `max_retry` 면 실패 횟수 한도를 봅니다. max_retry 는 원인이 사라져도 저절로 다시 시도하지 않습니다.',
     "curl -s '127.0.0.1:9200/_cat/shards?v&h=index,shard,prirep,state,node,unassigned.reason' | grep -v STARTED\n"
     "curl -s '127.0.0.1:9200/_cluster/allocation/explain?pretty'\n"
     "A=$(curl -s '127.0.0.1:9200/_cat/shards?h=index,state' | awk '$2==\"UNASSIGNED\"{print $1}' | sort -u | head -1)\n"
     "B=$(curl -s '127.0.0.1:9200/_cat/shards?h=index,state' | awk '$2==\"UNASSIGNED\"{print $1}' | sort -u | tail -1)\n"
     "for I in $A $B; do curl -s " + CT + " '127.0.0.1:9200/_cluster/allocation/explain' -d \"{\\\"index\\\": \\\"$I\\\", \\\"shard\\\": 0, \\\"primary\\\": false}\" | python3 -m json.tool | grep -E '\"(index|decider|explanation)\"'; done\n"
     "# 한쪽: filter 판정자 — index.routing.allocation.require.box_type: hot 인데 hot 노드는 하나뿐이라 replica 가 갈 곳이 없다\n"
     "for I in $A $B; do curl -s -X PUT " + CT + " \"127.0.0.1:9200/$I/_settings\" -d '{\"index.routing.allocation.require.box_type\": null}'; done\n"
     "# 다른 쪽: max_retry 판정자 — 디스크 부족으로 5번 실패한 뒤 멈춰 있다. 원인이 정리됐으니 다시 시도시킨다\n"
     "curl -s -X POST '127.0.0.1:9200/_cluster/reroute?retry_failed=true&metric=none'\n"
     "curl -s '127.0.0.1:9200/_cluster/health?wait_for_status=green&timeout=20s&pretty'\n\n"
     "# require 는 primary·replica 모두에 걸린다. 같은 샤드의 복사본은 한 노드에 둘 수 없어(same_shard) hot 노드가 하나면 replica 는 영영 못 간다\n"
     "# max_retry 로 멈춘 샤드는 원인을 고쳐도 기다리기만 해서는 돌아오지 않는다. retry_failed 로 실패 횟수를 0 으로 되돌려야 다시 배치한다",
     S1,
     [chk('replica 를 줄이거나 인덱스를 다시 만들지 않았다', es_check(r'''
keep = lab('keep')
s = state()
if set(s['indices']) != set(keep) or any(s['indices'][n]['uuid'] != u for n, u in keep.items()):
    sys.exit(1)
for n in lab('pair'):
    ix = s['indices'][n]
    if ix['settings'].get('index.number_of_replicas') != '1' or len(ix['copies']) != 2 * int(ix['settings']['index.number_of_shards']):
        sys.exit(1)
''')),
      chk('모든 샤드가 배치되어 green 이다', C1)])

# ---------- 2. red: 오래된 복사본 중 손상되지 않은 것으로 primary 살리기
S2 = es_setup(r'''
S = new_state('pay-prod')
ns = ['es-data-1', 'es-data-2', 'es-data-4']
for i, n in enumerate(ns):
    add_node(S, n, '10.0.2.%d' % (11 + i), 400, r.randint(40, 90))
for k, nm in enumerate(['merchants', 'refunds-2026.12', 'settlements-2026.11']):
    add_index(S, nm, spread(ns, r.choice([1, 2]), 1, k), r.randint(50000, 300000))
name = r.choice(['payments-2026.12', 'transfers-2026.12'])
other = r.sample(ns, 2)
ix = add_index(S, name, [[None, None], other], 0, avg=900, created=NOW - 16 * DAY)
full = r.randint(400000, 700000)
ix['sdocs'] = [full, r.randint(300000, 600000)]
ix['vis'] = ix['sdocs'][1]
good, bad = r.sample(ns, 2)
gd = full - r.randint(1500, 9000)
ix['stale'] = {'0': {good: {'aid': uid(), 'docs': gd}, bad: {'aid': uid(), 'docs': full - r.randint(10, 900), 'corrupt': True}}}
for c in ix['copies']:
    if c['s'] == 0:
        c['un'] = {'reason': 'NODE_LEFT', 'at': iso(NOW - r.randint(30, 200) * 60000), 'details': 'node_left [%s]' % uid()}
        if c['p']:
            c['nodata'] = True
lab('red', {'index': name, 'uuid': ix['uuid'], 'good': good, 'docs': gd})
''')

C2 = es_check(r'''
w = lab('red')
s = settle(lambda s: w['index'] in s['indices'] and started(s['indices'][w['index']]), 4)
ix = s['indices'].get(w['index'])
if not ix or ix['uuid'] != w['uuid']:
    sys.exit(1)
p = [c for c in ix['copies'] if c['s'] == 0 and c['p']][0]
if p['state'] not in ('STARTED', 'RELOCATING') or ix['sdocs'][0] != w['docs']:
    sys.exit(1)
if not any(h['type'] == 'stale_primary' and h['index'] == w['index'] and h['node'] == w['good'] and not h.get('corrupt') for h in s['hist']):
    sys.exit(1)
''')
C2b = es_check(r'''
w = lab('red')
s = settle(lambda s: w['index'] in s['indices'] and started(s['indices'][w['index']]), 6)
ix = s['indices'][w['index']]
if not started(ix) or len(ix['copies']) != 4:
    sys.exit(1)
''')

b.nt('노드를 잃어 red 가 된 샤드를 오래된 복사본으로 살리기',
     INTRO + '\n\n'
     '데이터 노드 하나가 디스크 고장으로 영영 돌아오지 못합니다. 그 뒤 결제 인덱스 하나가 **red** 입니다. 스냅샷은 없어서, 남은 노드에 있는 **오래된(stale) 복사본**으로라도 '
     '샤드를 살려 서비스를 돌려야 합니다. 빠지는 문서는 나중에 원본 시스템에서 다시 넣기로 했습니다.\n\n'
     '1. explain 으로 그 primary 의 상태를 봅니다. `can_allocate` 가 `no_valid_shard_copy` 면 자동으로는 배치하지 않습니다.\n'
     '2. `node_allocation_decisions` 의 `store` 에서 어느 노드에 복사본이 있는지(`allocation_id`), 쓸 수 없는 복사본(`store_exception`)은 없는지 봅니다.\n'
     '3. `POST _cluster/reroute` 의 `allocate_stale_primary` 명령으로 **쓸 수 있는 복사본이 있는 노드**에 primary 를 배치합니다. 데이터 손실을 받아들인다는 표시가 필요합니다.\n\n'
     '빈 샤드로 만드는 `allocate_empty_primary` 는 그 샤드의 문서를 모두 버리므로 쓰지 않습니다. 끝나면 replica 까지 배치되어 그 인덱스가 green 이 될 때까지 기다리세요.',
     '`allocate_stale_primary` 의 본문은 `{"commands": [{"allocate_stale_primary": {"index": ..., "shard": ..., "node": ..., "accept_data_loss": ...}}]}` 꼴입니다. 복사본이 둘이면 어느 쪽이 손상됐는지 먼저 가립니다.',
     "curl -s '127.0.0.1:9200/_cat/indices?v&health=red'\n"
     "I=$(curl -s '127.0.0.1:9200/_cat/indices?h=index,health' | awk '$2==\"red\"{print $1}')\n"
     "curl -s " + CT + " '127.0.0.1:9200/_cluster/allocation/explain?pretty' -d \"{\\\"index\\\": \\\"$I\\\", \\\"shard\\\": 0, \\\"primary\\\": true}\"\n"
     "N=$(curl -s " + CT + " '127.0.0.1:9200/_cluster/allocation/explain' -d \"{\\\"index\\\": \\\"$I\\\", \\\"shard\\\": 0, \\\"primary\\\": true}\" | python3 -c '\n"
     "import json, sys\nfor d in json.load(sys.stdin)[\"node_allocation_decisions\"]:\n    st = d.get(\"store\", {})\n"
     "    if \"allocation_id\" in st and \"store_exception\" not in st:\n        print(d[\"node_name\"])')\n"
     "curl -s -X POST " + CT + " '127.0.0.1:9200/_cluster/reroute?metric=none' -d \"{\\\"commands\\\": [{\\\"allocate_stale_primary\\\": {\\\"index\\\": \\\"$I\\\", \\\"shard\\\": 0, \\\"node\\\": \\\"$N\\\", \\\"accept_data_loss\\\": true}}]}\"\n"
     "curl -s \"127.0.0.1:9200/_cluster/health/$I?wait_for_status=green&timeout=20s&pretty\"\n\n"
     "# stale 복사본은 노드가 빠지기 전 마지막 쓰기 일부를 못 받은 것이다. 그만큼의 문서는 잃는다(그래서 accept_data_loss 를 요구한다)\n"
     "# store_exception(corrupt_index_exception)이 붙은 복사본을 고르면 샤드가 다시 실패한다. empty_primary 는 문서를 전부 버린다",
     S2,
     [chk('쓸 수 있는 복사본이 있는 노드에서 primary 가 살아났다', C2),
      chk('그 인덱스의 replica 까지 배치됐다', C2b)])

# ---------- 3. flood stage: 보관 기간 지난 인덱스를 이름으로 지우고 쓰기 되살리기
S3 = es_setup(r'''
S = new_state('logs-prod')
today = datetime.datetime.fromtimestamp(NOW / 1000, datetime.timezone.utc).date()
names, sizes = [], []
for d in range(39, -1, -1):
    day = today - datetime.timedelta(days=d)
    names.append('logs-' + day.strftime('%Y.%m.%d'))
    sizes.append(r.uniform(3.6, 5.4) * GB if d else r.uniform(0.6, 1.2) * GB)
base = 10 * GB
total = int((sum(sizes) + base) / r.uniform(0.957, 0.968))
add_node(S, 'es-logs-1', '10.0.3.11', 1, 0)
S['nodes']['es-logs-1'].update(total=total, base=base)
keep, old = {}, []
for d, (nm, sz) in enumerate(zip(names, sizes)):
    age = 39 - d
    docs = int(sz / 700)
    ix = add_index(S, nm, [['es-logs-1']], docs, avg=700, created=NOW - age * DAY - r.randint(0, 3000000), settings={'index.number_of_replicas': '0'})
    if age <= 30:
        keep[nm] = ix['uuid']
    else:
        old.append(nm)
add_index(S, 'app-config', [['es-logs-1']], 120, avg=500, settings={'index.number_of_replicas': '0'})
keep['app-config'] = S['indices']['app-config']['uuid']
lab('keep', keep)
lab('today', names[-1])
lab('old', old)
open('/srv/es/today.txt', 'w').write(today.strftime('%Y.%m.%d') + '\n')
lab('total', total)
''')

C3a = es_check(r'''
keep = lab('keep')
s = state()
if any(n not in s['indices'] or s['indices'][n]['uuid'] != u for n, u in keep.items()):
    sys.exit(1)
if any(n in s['indices'] for n in lab('old')):
    sys.exit(1)
''')
C3b = es_check(r'''
s = state()
n = s['nodes']['es-logs-1']
used = n['base'] + sum((ix['sdocs'][c['s']] + ix['sdel'][c['s']]) * ix['avg'] for ix in s['indices'].values() for c in ix['copies'] if c['node'] == 'es-logs-1')
if n['total'] != lab('total') or used >= 0.9 * n['total']:
    sys.exit(1)
for k in ('cluster.routing.allocation.disk.watermark.high', 'cluster.routing.allocation.disk.watermark.flood_stage'):
    if k in s['persistent'] or k in s['transient']:
        sys.exit(1)
''')
C3c = es_check(r'''
st, r = api('POST', '/%s/_doc' % lab('today'), {"@timestamp": "2026-12-17T00:00:00Z", "message": "lab check"})
if st != 201:
    sys.exit(1)
''')

b.nt('디스크 flood stage 로 막힌 쓰기를 보관 기간에 맞춰 풀기',
     INTRO + '\n\n'
     '로그 노드 `es-logs-1` 하나짜리 클러스터입니다. 오늘 로그 인덱스에 쓰기가 이렇게 실패합니다.\n\n'
     '```\n{"error":{"type":"cluster_block_exception","reason":"index [logs-…] blocked by: [TOO_MANY_REQUESTS/12/disk usage exceeded flood-stage watermark, index has read-only-allow-delete block];"},"status":429}\n```\n\n'
     '디스크 사용률이 flood stage(기본 95%)를 넘으면 Elasticsearch 는 그 노드에 샤드가 있는 인덱스에 `index.blocks.read_only_allow_delete` 를 겁니다. '
     '팀 보관 정책은 **"오늘 기준 30일 이내 로그(`logs-YYYY.MM.DD`)는 남긴다"** 입니다. 기준 날짜(오늘)는 `/srv/es/today.txt` 에 적혀 있습니다. '
     '**오늘을 포함해 오늘부터 30일 전 날짜까지 31개 날짜의 인덱스는 남기고**, 그보다 오래된(31일 전 이전) 로그 인덱스는 모두 지워 디스크를 high 워터마크(90%) 아래로 내리고, '
     '오늘 인덱스에 다시 쓸 수 있게 하세요.\n\n'
     '- 디스크는 `_cat/allocation?v`, 인덱스 크기는 `_cat/indices` 의 `h`(열 고르기)·`s`(정렬)로 봅니다.\n'
     '- 이 클러스터는 ES 8 기본값대로 `action.destructive_requires_name: true` 라서 `DELETE logs-2026.10.*` 같은 와일드카드 삭제는 거부됩니다. 이름을 쉼표로 잇거나 하나씩 지웁니다.\n'
     '- 워터마크 값을 올리는 것은 답이 아닙니다. 30일 이내 인덱스와 `app-config` 는 지우지 않습니다.',
     'ES 7.4 부터는 디스크가 high 워터마크 아래로 내려가면 블록을 저절로 풉니다. 공간을 비우지 않고 블록만 풀면 다음 점검에서 다시 걸립니다. 날짜 계산은 `date -u -d "2026-12-17 -30 days" +%Y.%m.%d` 처럼 기준 날짜에서 빼면 됩니다.',
     "curl -s '127.0.0.1:9200/_cat/allocation?v&h=node,disk.used,disk.total,disk.percent'\n"
     "curl -s '127.0.0.1:9200/_cat/indices/logs-*?v&h=index,store.size&s=index' | head\n"
     "T=$(cat /srv/es/today.txt)\n"
     "CUT=$(date -u -d \"$(echo $T | tr . -) -30 days\" +%Y.%m.%d)\n"
     "OLD=$(curl -s '127.0.0.1:9200/_cat/indices/logs-*?h=index&s=index' | awk -v c=\"logs-$CUT\" '$1 < c' | paste -sd, -)\n"
     "echo \"$OLD\"\n"
     "curl -s -X DELETE \"127.0.0.1:9200/$OLD\"\n"
     "curl -s '127.0.0.1:9200/_cat/allocation?v&h=node,disk.percent'\n"
     "curl -s " + CT + " -X POST \"127.0.0.1:9200/logs-$T/_doc\" -d '{\"message\": \"ok\"}'\n\n"
     "# 이름이 날짜라 글자 순서 비교가 곧 날짜 비교다. 기준 날짜는 today.txt 를 쓴다(date -u 로 오늘을 구하면 UTC 자정 근처에 하루 어긋날 수 있다)\n"
     "# 블록은 디스크가 high 워터마크 아래로 내려가면 풀린다. 옛 버전(7.3 이하)이면 PUT _settings 로 index.blocks.read_only_allow_delete 를 null 로 직접 지운다",
     S3,
     [chk('30일 이내 로그와 다른 인덱스는 그대로고, 31일 전 이전 로그는 남지 않았다', C3a),
      chk('워터마크를 바꾸지 않고 디스크가 high 워터마크 아래다', C3b),
      chk('오늘 로그 인덱스에 다시 쓸 수 있다', C3c)])

# ---------- 4. 필드 수 한도: labels 만 dynamic:false 로
S4 = es_setup(r'''
S = new_state('obs-prod')
ns = ['es-data-1', 'es-data-2']
for i, n in enumerate(ns):
    add_node(S, n, '10.0.4.%d' % (11 + i), 500, 80)
kw = lambda: {'type': 'text', 'fields': {'keyword': {'type': 'keyword', 'ignore_above': 256}}}
labels = {}
words = ['team', 'region', 'pod', 'build', 'branch', 'cart', 'req', 'user', 'exp', 'flag', 'ab', 'tenant', 'zone', 'shard', 'job']
k = 0
while len(labels) < 497:
    labels['%s_%s' % (r.choice(words), uid(6).lower().replace('-', 'x').replace('_', 'y'))] = kw()
props = {'@timestamp': {'type': 'date'}, 'service': {'type': 'keyword'}, 'level': {'type': 'keyword'}, 'message': {'type': 'text'}, 'host': {'type': 'keyword'},
         'labels': {'properties': labels}}
# 5 + 1 + 497*2 = 1000 이 되면 안 되니 999 로 맞춘다: 숫자 label 하나(1)와 문자열 496개(992)
lk = sorted(labels)
del labels[lk[0]]
labels['retry_' + uid(5).lower().replace('-', 'x').replace('_', 'y')] = {'type': 'long'}
name = r.choice(['events', 'app-events'])
docs = r.randint(500000, 900000)
add_index(S, name, spread(ns, 2, 1), docs, avg=600, mappings={'properties': props})
n = 0
for x in props.values():
    n += 1 + len(x.get('fields', {}))
    for y in x.get('properties', {}).values():
        n += 1 + len(y.get('fields', {}))
assert n == 999, n
back = r.randint(150, 260)
with open('/srv/es/backlog.ndjson', 'w') as f:
    for i in range(back):
        lab_ = {r.choice(sorted(k for k, v in labels.items() if v['type'] == 'text')): 'v%d' % r.randint(1, 9)}
        if r.random() < 0.8:
            lab_['%s_%s' % (r.choice(words), uid(6).lower())] = 'x%d' % r.randint(1, 99)
        f.write(json.dumps({'index': {'_id': 'evt-%s' % uid(12)}}) + '\n')
        f.write(json.dumps({'@timestamp': iso(NOW - r.randint(0, 3600000)), 'service': r.choice(['cart', 'pay', 'search']), 'level': r.choice(['INFO', 'WARN']),
                            'message': 'request done', 'host': 'web-%02d' % r.randint(1, 12), 'labels': lab_}) + '\n')
lab('fields', {'index': name, 'uuid': S['indices'][name]['uuid'], 'docs': docs, 'back': back})
''')

C4a = es_check(r'''
w = lab('fields')
s = state()
ix = s['indices'].get(w['index'])
if not ix or ix['uuid'] != w['uuid'] or ix['settings'].get('index.mapping.total_fields.limit', '1000') != '1000':
    sys.exit(1)
if str(ix['mappings'].get('dynamic', 'true')).lower() != 'true':
    sys.exit(1)
''')
C4b = es_check(r'''
w = lab('fields')
ix = state()['indices'][w['index']]
if sum(ix['sdocs']) - (1 if 'lab-check' in ix.get('ids', {}) else 0) != w['docs'] + w['back']:
    sys.exit(1)
''')
C4c = es_check(r'''
import random
w = lab('fields')
k = 'chk_%06d' % random.randint(0, 999999)
st, r = api('PUT', '/%s/_doc/lab-check' % w['index'], {"service": "cart", "labels": {k: "x"}, "attempt_no": 3})
if st == 200:
    st = 201
if st != 201:
    sys.exit(1)
ix = state()['indices'][w['index']]
if k in ix['mappings']['properties']['labels'].get('properties', {}) or 'attempt_no' not in ix['mappings']['properties']:
    sys.exit(1)
if ix['mappings']['properties']['attempt_no'].get('type') != 'long':
    sys.exit(1)
''')

b.nt('필드 수 한도에 걸린 색인을 한도를 올리지 않고 풀기',
     INTRO + '\n\n'
     '로그 수집기가 보낸 문서가 계속 거절되어 `/srv/es/backlog.ndjson` 에 밀려 있습니다(`_bulk` 형식). 다시 보내 보면 항목마다 이런 오류가 납니다.\n\n'
     '```\n"error":{"type":"illegal_argument_exception","reason":"Limit of total fields [1000] has been exceeded while adding new fields [2]"}\n```\n\n'
     '원인은 `labels` 객체입니다. 앱이 요청마다 새 이름의 label 을 붙여서, 동적 매핑이 그때마다 필드를 만들어 한도(`index.mapping.total_fields.limit`, 기본 1000)를 다 썼습니다. '
     '한도를 올리면 잠깐은 되지만 같은 일이 되풀이되고 매핑이 커질수록 클러스터가 느려집니다.\n\n'
     '**한도를 올리지 않고**, `labels` 아래의 새 키는 더 이상 필드로 만들지 않되(문서의 `_source` 에는 남게) 문서는 받아들이도록 매핑을 바꾸세요. '
     '다른 곳(최상위)의 새 필드는 지금처럼 자동으로 매핑되어야 합니다. 그다음 밀린 문서를 모두 다시 넣으세요.\n\n'
     '`_bulk` 는 `curl -s -H \'Content-Type: application/x-ndjson\' -X POST 127.0.0.1:9200/인덱스/_bulk --data-binary @파일` 로 보냅니다(`-d` 는 줄바꿈을 지웁니다).',
     '이미 있는 필드의 타입은 바꿀 수 없지만, 객체의 `dynamic` 값은 `PUT 인덱스/_mapping` 으로 바꿀 수 있습니다. `strict` 는 새 키가 든 문서를 거절하고, 최상위의 `dynamic` 을 바꾸면 다른 새 필드까지 막힙니다.',
     "I=$(curl -s '127.0.0.1:9200/_cat/indices?h=index' | grep events)\n"
     "curl -s -H 'Content-Type: application/x-ndjson' -X POST \"127.0.0.1:9200/$I/_bulk\" --data-binary @/srv/es/backlog.ndjson | head -c 400; echo\n"
     "curl -s -X PUT " + CT + " \"127.0.0.1:9200/$I/_mapping\" -d '{\"properties\": {\"labels\": {\"type\": \"object\", \"dynamic\": false}}}'\n"
     "curl -s -H 'Content-Type: application/x-ndjson' -X POST \"127.0.0.1:9200/$I/_bulk\" --data-binary @/srv/es/backlog.ndjson | python3 -c 'import json,sys; print(json.load(sys.stdin)[\"errors\"])'\n\n"
     "# dynamic:false 인 객체 아래의 새 키는 색인·매핑하지 않고 _source 에만 남긴다. 검색은 안 되지만 문서는 들어간다\n"
     "# 키가 끝없이 늘어나는 데이터는 처음부터 flattened 타입(새 인덱스에서만 가능)이나 key/value 배열로 설계한다",
     S4,
     [chk('한도와 최상위 dynamic 을 그대로 두었다', C4a),
      chk('밀린 문서가 모두 들어갔다', C4b),
      chk('labels 의 새 키는 필드가 늘지 않고 최상위 새 필드는 매핑된다', C4c)])

# ---------- 5. 두 인덱스에 걸린 별칭의 쓰기 인덱스
S5 = es_setup(r'''
S = new_state('shop-prod')
ns = ['es-data-1', 'es-data-2', 'es-data-3']
for i, n in enumerate(ns):
    add_node(S, n, '10.0.5.%d' % (11 + i), 500, 80)
base = r.choice(['orders', 'invoices', 'carts'])
v = r.randint(2, 6)
old, new = '%s-v%d' % (base, v), '%s-v%d' % (base, v + 1)
add_index(S, old, spread(ns, 2, 1), r.randint(300000, 900000), created=NOW - 200 * DAY, aliases={base: {}})
add_index(S, new, spread(ns, 2, 1, 1), r.randint(0, 50), created=NOW - 1 * DAY, aliases={base: {}})
add_index(S, base + '-archive', spread(ns, 1, 1, 2), r.randint(1000000, 2000000), created=NOW - 400 * DAY)
lab('alias', {'alias': base, 'old': old, 'new': new, 'arch': base + '-archive'})
''')

C5a = es_check(r'''
w = lab('alias')
s = state()
mem = {n for n, ix in s['indices'].items() if w['alias'] in ix['aliases']}
if mem != {w['old'], w['new']}:
    sys.exit(1)
''')
C5b = es_check(r'''
w = lab('alias')
st, r = api('POST', '/%s/_doc' % w['alias'], {"order_id": "lab-check", "amount": 1000})
if st != 201 or r.get('_index') != w['new']:
    sys.exit(1)
''')

b.nt('두 인덱스에 걸린 별칭에 쓰기 인덱스 정하기',
     INTRO + '\n\n'
     '매핑을 바꾼 새 인덱스로 옮기는 중입니다. 동료가 앱이 쓰는 별칭에 새 인덱스를 **더했는데**(옛 데이터도 계속 검색되게 옛 인덱스는 그대로 둠), 그 뒤로 앱의 색인 요청이 모두 이렇게 실패합니다.\n\n'
     '```\n"type":"illegal_argument_exception","reason":"no write index is defined for alias [...]. The write index may be explicitly disabled using is_write_index=false or the alias points to multiple indices without one being designated as a write index"\n```\n\n'
     '`_cat/aliases?v` 로 별칭과 인덱스를 보고, **별칭은 두 인덱스를 그대로 가리키게 두면서** 새 문서는 **새 인덱스(번호가 큰 쪽)** 에 들어가도록 고치세요.',
     '별칭이 인덱스 하나만 가리키면 그 인덱스가 저절로 쓰기 대상이지만, 둘 이상이면 어느 쪽인지 별칭 설정에 적어야 합니다. `POST _aliases` 의 `add` 동작에 쓰는 옵션을 찾아보세요.',
     "curl -s '127.0.0.1:9200/_cat/aliases?v'\n"
     "A=$(curl -s '127.0.0.1:9200/_cat/aliases?h=alias' | sort -u | head -1)\n"
     "NEW=$(curl -s \"127.0.0.1:9200/_cat/aliases/$A?h=index\" | sort -V | tail -1)\n"
     "curl -s -X POST " + CT + " 127.0.0.1:9200/_aliases -d \"{\\\"actions\\\": [{\\\"add\\\": {\\\"index\\\": \\\"$NEW\\\", \\\"alias\\\": \\\"$A\\\", \\\"is_write_index\\\": true}}]}\"\n"
     "curl -s '127.0.0.1:9200/_cat/aliases?v'\n"
     "curl -s -X POST " + CT + " \"127.0.0.1:9200/$A/_doc\" -d '{\"order_id\": \"t1\"}'\n\n"
     "# is_write_index 는 별칭마다 한 인덱스만 true 일 수 있다. 읽기는 별칭의 모든 인덱스에서, 쓰기는 그 하나로 간다\n"
     "# 옛 인덱스를 별칭에서 빼면 쓰기는 되지만 옛 데이터가 검색에서 사라진다",
     S5,
     [chk('별칭이 두 인덱스를 그대로 가리킨다', C5a),
      chk('별칭으로 쓴 문서가 새 인덱스에 들어간다', C5b)])

b.choice('allocate_stale_primary 뒤에 생기는 일',
         'red 인덱스의 primary 를 `allocate_stale_primary` 로 노드 B 의 오래된 복사본에 배치해 살렸습니다. 다음 날, 고장 났던 노드 A 가 고쳐져 클러스터에 다시 붙었습니다. '
         'A 에는 그 샤드의 최신(in-sync) 복사본이 남아 있었습니다. 어떻게 될까요?',
         '살린 순간 B 의 복사본이 새 기준(in-sync)이 됩니다. 클러스터가 기억하는 in-sync 목록을 떠올려 보세요.',
         ['A 의 복사본은 in-sync 가 아니어서 버리고, B 에서 replica 를 새로 만든다',
          'A 의 복사본이 더 최신이므로 primary 를 A 로 바꾸고 B 에 빠졌던 문서를 채운다',
          '두 복사본의 문서를 _seq_no 로 맞춰 합친 뒤, 겹치는 문서는 최신 버전을 남긴다',
          'A 가 붙는 순간 샤드가 두 primary 를 가진 상태가 되어 그 인덱스가 다시 red 가 된다'], 0,
         '`allocate_stale_primary` 는 고른 복사본을 새 primary 로 정하면서 클러스터 상태의 in-sync 할당 ID 목록을 그 복사본 하나로 바꿉니다. 그래서 나중에 돌아온 A 의 복사본은 '
         '"오래된 것"으로 취급되어 쓰이지 않고, replica 는 B 에서 새로 복사됩니다. 그 사이 잃은 문서는 A 에서 되살아나지 않으니, 정말 돌아올 노드가 없을 때만 씁니다. '
         'ES 는 복사본을 합치지 않고, primary 는 샤드마다 하나뿐입니다.')

b.fill('특정 replica 의 미할당 이유를 묻는 본문',
       'explain 은 본문이 없으면 미할당 샤드 하나를 골라 설명합니다. `logs-2026.12` 인덱스의 0번 샤드 **replica** 를 콕 집어 물으려면 본문을 어떻게 쓸까요?',
       'primary 인지 replica 인지를 참·거짓으로 적는 키입니다.',
       'GET _cluster/allocation/explain\n{"index": "logs-2026.12", "shard": 0, "{0}": false}',
       ['primary', 'replica', 'prirep', 'current_node'], [0],
       '본문에는 `index`, `shard`, `primary` 셋을 모두 적어야 합니다(하나라도 빠지면 오류). replica 를 물을 때는 `"primary": false` 입니다. '
       '`current_node` 는 이미 배치된 샤드 중 특정 노드의 복사본을 고를 때 더하는 선택 항목이고, `prirep` 는 `_cat/shards` 의 열 이름입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# 배치되지 않은 샤드를 찾는다
curl -s '127.0.0.1:9200/_cat/shards?v&h=index,shard,prirep,state,node,unassigned.reason' | grep -v STARTED

# clicks-2026.12.15 는 filter 판정자가 막는다. box_type 이 hot 인 노드에만 두라는 설정인데 그런 노드가 하나뿐이다
curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/_cluster/allocation/explain?pretty' -d '{"index": "clicks-2026.12.15", "shard": 0, "primary": false}'
curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/clicks-2026.12.15/_settings -d '{"index.routing.allocation.require.box_type": null}'; echo

# sessions-2026.12 는 max_retry 판정자가 막는다. 다섯 번 실패한 뒤 멈춰 있다. 디스크는 정리됐으니 다시 시도하게 한다
curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/_cluster/allocation/explain?pretty' -d '{"index": "sessions-2026.12", "shard": 0, "primary": false}'
curl -s -X POST '127.0.0.1:9200/_cluster/reroute?retry_failed=true&metric=none'; echo

curl -s '127.0.0.1:9200/_cluster/health?wait_for_status=green&timeout=20s&pretty'

# require 는 primary·replica 모두에 걸린다. 같은 샤드의 복사본은 한 노드에 둘 수 없어(same_shard) hot 노드가 하나면 replica 는 영영 못 간다
# max_retry 로 멈춘 샤드는 원인을 고쳐도 기다리기만 해서는 돌아오지 않는다. retry_failed 로 실패 횟수를 0 으로 되돌려야 다시 배치한다''',
    2: EX + '''curl -s '127.0.0.1:9200/_cat/indices?v&health=red'

# 노드마다 store 를 본다. allocation_id 가 있으면 복사본이 있고, store_exception 이 있으면 깨진 복사본이다
curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/_cluster/allocation/explain?pretty' -d '{"index": "payments-2026.12", "shard": 0, "primary": true}'

# 깨지지 않은 복사본은 es-data-4 에 있다
curl -s -X POST -H 'Content-Type: application/json' '127.0.0.1:9200/_cluster/reroute?metric=none' -d '{"commands": [
  {"allocate_stale_primary": {"index": "payments-2026.12", "shard": 0, "node": "es-data-4", "accept_data_loss": true}}]}'; echo

curl -s '127.0.0.1:9200/_cluster/health/payments-2026.12?wait_for_status=green&timeout=20s&pretty'

# stale 복사본은 노드가 빠지기 전 마지막 쓰기 일부를 못 받은 것이다. 그만큼의 문서는 잃는다(그래서 accept_data_loss 를 요구한다)
# store_exception(corrupt_index_exception)이 붙은 복사본을 고르면 샤드가 다시 실패한다. empty_primary 는 문서를 전부 버린다''',
    3: EX + '''cat /srv/es/today.txt
curl -s '127.0.0.1:9200/_cat/allocation?v&h=node,disk.used,disk.total,disk.percent'

# 남길 첫 날짜를 구한다
date -d '2026-12-23 -30 days' +%Y.%m.%d

# 2026.11.23 보다 앞선 인덱스를 골라 이름을 쉼표로 이어 지운다
curl -s '127.0.0.1:9200/_cat/indices/logs-*?v&h=index,store.size&s=index'
curl -s -X DELETE 127.0.0.1:9200/logs-2026.11.14,logs-2026.11.15,logs-2026.11.16,logs-2026.11.17,logs-2026.11.18,logs-2026.11.19,logs-2026.11.20,logs-2026.11.21,logs-2026.11.22; echo

# 사용률이 내려갔는지 보고, 오늘 인덱스에 써 본다
curl -s '127.0.0.1:9200/_cat/allocation?v&h=node,disk.percent'
curl -s -X POST -H 'Content-Type: application/json' 127.0.0.1:9200/logs-2026.12.23/_doc -d '{"message": "ok"}'; echo

# 이름이 날짜라 글자 순서 비교가 곧 날짜 비교다. 기준 날짜는 today.txt 를 쓴다(date -u 로 오늘을 구하면 UTC 자정 근처에 하루 어긋날 수 있다)
# 블록은 디스크가 high 워터마크 아래로 내려가면 풀린다. 옛 버전(7.3 이하)이면 PUT _settings 로 index.blocks.read_only_allow_delete 를 null 로 직접 지운다''',
    4: EX + '''curl -s '127.0.0.1:9200/_cat/indices?v'

# 밀린 문서를 다시 보내 오류를 확인한다
curl -s -H 'Content-Type: application/x-ndjson' -X POST 127.0.0.1:9200/events/_bulk --data-binary @/srv/es/backlog.ndjson | head -c 400; echo

# labels 아래의 새 키만 더는 필드로 만들지 않게 한다
curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/events/_mapping -d '{"properties": {"labels": {"type": "object", "dynamic": false}}}'; echo

curl -s -H 'Content-Type: application/x-ndjson' -X POST 127.0.0.1:9200/events/_bulk --data-binary @/srv/es/backlog.ndjson | grep -o '"errors":[ a-z]*'

# dynamic:false 인 객체 아래의 새 키는 색인·매핑하지 않고 _source 에만 남긴다. 검색은 안 되지만 문서는 들어간다
# 키가 끝없이 늘어나는 데이터는 처음부터 flattened 타입(새 인덱스에서만 가능)이나 key/value 배열로 설계한다''',
    5: EX + '''curl -s '127.0.0.1:9200/_cat/aliases?v'

# 번호가 큰 invoices-v7 을 쓰기 인덱스로 정한다. 옛 인덱스는 그대로 둔다
curl -s -X POST -H 'Content-Type: application/json' 127.0.0.1:9200/_aliases -d '{"actions": [
  {"add": {"index": "invoices-v7", "alias": "invoices", "is_write_index": true}}]}'; echo

curl -s '127.0.0.1:9200/_cat/aliases?v'
curl -s -X POST -H 'Content-Type: application/json' 127.0.0.1:9200/invoices/_doc -d '{"order_id": "t1"}'; echo

# is_write_index 는 별칭마다 한 인덱스만 true 일 수 있다. 읽기는 별칭의 모든 인덱스에서, 쓰기는 그 하나로 간다
# 옛 인덱스를 별칭에서 빼면 쓰기는 되지만 옛 데이터가 검색에서 사라진다''',
})

if __name__ == '__main__':
    preview(b)
