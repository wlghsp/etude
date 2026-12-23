import sys, os, base64, gzip; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
import set1456, set1466, set1477
from set1456 import es_check, CT
# 세트 1511: Elasticsearch 단원 153(운영) 실습 — 운영 손연습 5. 1487 뒤에 둔다.
# 근거: 운영 단원 153 의 실습은 1019(ILM 출력 읽기), 1115(운영 출력 읽기), 1211(스냅샷·템플릿·alias·샤드 수 정하기), 1457(reindex+별칭, 삭제 문서 정리,
#   대량 색인 설정, 조건부 롤오버, 노드 비우기, 작업 ID 받기), 1467(ingest 파이프라인), 1487(ILM·템플릿·스냅샷·SLM)이다.
#   샤드 수를 "늘리는" split, 노드 수에 맞춘 replica 와 auto_expand_replicas, 돌고 있는 reindex 작업을 골라 취소하고 다시 하기,
#   한 노드에 몰린 샤드를 total_shards_per_node 로 나누기, 만들 때만 정할 수 있는 index sorting 은 없다(1477:3 은 shrink 로 줄이기, 1211:6 은 샤드 수 계산 퀴즈).
# 샌드박스 linux: Elasticsearch 는 없다. 흉내 서버는 set1477.py 의 SERVER(set1456 ESOPS + 1466 문서 저장소 + 1477 스냅샷·shrink)를 그대로 쓰고,
#   이 원본 안에서 한 겹 더 감싼다(EXT11): _split(쓰기 블록 필요, 대상 샤드 수는 원본의 배수이면서 number_of_routing_shards 의 약수, 기본 routing shards 는
#   원본 × 2^k ≤ 1024, 원본 설정을 물려받아 index.blocks.write 도 따라옴), index.auto_expand_replicas(노드 수에 맞춰 replica 수를 바꿈),
#   index.routing.allocation.total_shards_per_node(할당 판정자와 넘친 노드에서 옮기기), 돌고 있는 reindex 의 대상 인덱스를 지우면 다시 자동 생성(동적 매핑),
#   만들 때만 정할 수 있는 index.sort.*(매핑에 없는 필드·text 필드 거절, resize 로 바꾸기 거절). 공유 파일과 1456·1466·1477 원본은 고치지 않았다.
#   응답 꼴은 ES 8.15 를 따르려 했지만 오류 문구는 진짜와 다를 수 있다. 채점은 /_lab/state(흉내 전용)와 실제 API 호출로 결과 상태를 본다.
# 비교한 세트: 1477:3·6(shrink 로 줄이기·shrink 약수 퀴즈), 1211:6(하루 데이터량으로 primary 수 정하기), 1457:1(reindex+별칭), 1457:5(노드 비우기 exclude),
#   1457:6(reindex 작업 ID 받기), 1230:2(reindex 남은 시간·rethrottle), 1212:5(오래 도는 검색 취소 명령 만들기), 76:7·8(재시작·리밸런싱 개념).
#   겹치지 않는 각도: 샤드 크기 기준에서 split 가능한 가장 적은 수 고르기(6 은 안 되는 이유), 노드 수보다 많은 replica 로 yellow 인 인덱스와 replica 0 인 인덱스를
#   함께 바로잡고 참조 인덱스는 auto_expand 로, 세 개 돌던 reindex 중 잘못된 것과 그 대상을 함께 쓰던 작업까지 취소하고 대상 인덱스를 다시 만들기(지우기만 하면
#   reindex 가 다시 만든다), 한 노드에 몰린 primary 를 인덱스별 노드당 샤드 수 한도로 나누되 노드 하나를 잃어도 할당되는 값 고르기,
#   정적 설정인 index sorting 을 새 인덱스에 걸고 옮기기. forcemerge 는 1457:2 에 있어 넣지 않았다.

# ======================================================================= 흉내 서버 확장(1477 SERVER 의 서버 시작 앞에 넣는다)
EXT11 = r'''
# ---------------------------------------------------------------- 1511 확장: split, auto_expand_replicas, total_shards_per_node, reindex 대상 재생성, index sorting
IDYN.update({'index.auto_expand_replicas', 'index.routing.allocation.total_shards_per_node'})
SORTK = ('index.sort.field', 'index.sort.order', 'index.sort.missing', 'index.sort.mode')
ISTATIC.update({'index.number_of_routing_shards'} | set(SORTK))
AUTO_RE = re.compile(r'^(\d+)-(\d+|all)$')


def lst(v):
    return [x.strip() for x in str(v).split(',') if x.strip()]


def check_sort(ix):
    st = ix['settings']
    if 'index.sort.field' not in st:
        for k in SORTK[1:]:
            if k in st:
                raise E(400, 'illegal_argument_exception', 'index.sort.field is required when %s is set' % k)
        return
    fs = lst(st['index.sort.field'])
    for k in SORTK[1:]:
        if k in st and len(lst(st[k])) != len(fs):
            raise E(400, 'illegal_argument_exception', 'index.sort.field:%s index.sort.%s:%s, size mismatch' % (fs, k.split('.')[-1], lst(st[k])))
    for o in lst(st.get('index.sort.order', '')):
        if o not in ('asc', 'desc'):
            raise E(400, 'illegal_argument_exception', 'Illegal sort order:%s' % o)
    for f in fs:
        t, _ = ffield(ix, f)
        if t is None:
            raise E(400, 'illegal_argument_exception', 'unknown index sort field:[%s]' % f)
        if t in ('text', 'match_only_text', 'object', 'nested'):
            raise E(400, 'illegal_argument_exception', 'docvalues not found for index sort field:[%s]' % f)


_oci11 = create_index


def create_index(name, body, created=None):
    ix = _oci11(name, body, created)
    try:
        check_sort(ix)
    except E:
        S['indices'].pop(name, None)
        raise
    return ix


# ---------------------------------------------------------------- split
def routing_shards(ix):
    v = ix['settings'].get('index.number_of_routing_shards')
    if v:
        return int(v)
    n = nshards(ix)
    rs = n
    while rs * 2 <= 1024:
        rs *= 2
    return rs


def split(src, tgt, body):
    if src not in S['indices']:
        raise E(404, 'index_not_found_exception', 'no such index [%s]' % src, index=src)
    ix = S['indices'][src]
    body = body if isinstance(body, dict) else {}
    for k in body:
        if k not in ('settings', 'aliases'):
            raise E(400, 'x_content_parse_exception', '[1:2] [resize_request] unknown field [%s]' % k)
    req = norm_isettings(body.get('settings') or {})
    if any(k in req for k in SORTK):
        raise E(400, 'illegal_argument_exception', "can't override index sort when resizing an index")
    if tgt in S['indices']:
        raise E(400, 'resource_already_exists_exception', 'index [%s/%s] already exists' % (tgt, S['indices'][tgt]['uuid']), index=tgt, index_uuid=S['indices'][tgt]['uuid'])
    check_name(tgt)
    if not truthy(ix['settings'].get('index.blocks.write')) and not truthy(ix['settings'].get('index.blocks.read_only')):
        raise E(500, 'illegal_state_exception', 'index %s must be read-only to resize index. use "index.blocks.write=true"' % src)
    n = nshards(ix)
    if req.get('index.number_of_shards') is None:
        raise E(400, 'illegal_argument_exception', '[lab] split 요청에는 settings 의 index.number_of_shards 가 필요합니다')
    want = int(req['index.number_of_shards'])
    if want <= n:
        raise E(400, 'illegal_argument_exception', 'the number of source shards [%d] must be less that the number of target shards [%d]' % (n, want))
    if want % n:
        raise E(400, 'illegal_argument_exception', 'the number of source shards [%d] must be a factor of [%d]' % (n, want))
    rs = routing_shards(ix)
    if rs % want:
        raise E(400, 'illegal_argument_exception', 'the number of routing shards [%d] must be a multiple of the target shards [%d]' % (rs, want))
    if any(c['state'] not in ('STARTED', 'RELOCATING') for c in ix['copies'] if c['p']):
        raise E(500, 'illegal_state_exception', 'index %s must have all primary shards active to split' % src)
    st = {k: v for k, v in ix['settings'].items() if k != 'index.number_of_shards'}
    for k, v in req.items():
        if v is None:
            st.pop(k, None)
        else:
            st[k] = v
    st['index.number_of_shards'] = str(want)
    nix = create_index(tgt, {'settings': st, 'mappings': json.loads(json.dumps(ix['mappings']))})
    if ix.get('dstore'):
        for i, (did, d) in enumerate(sorted(ix['live'].items())):
            nix['live'][did] = {'src': json.loads(json.dumps(d['src'])), 'seq': i, 'ver': 1, 'wt': now()}
        nix['seqc'] = len(ix['live'])
        drefresh(nix)
    else:
        for k in ('dstore', 'live', 'snap', 'seqc', 'last_ref', 'dts'):
            nix.pop(k, None)
        tot, dl = docs_of(ix), dels_of(ix)
        nix['sdocs'] = [tot // want + (1 if i < tot % want else 0) for i in range(want)]
        nix['sdel'] = [dl // want + (1 if i < dl % want else 0) for i in range(want)]
        nix['avg'] = ix['avg']
        nix['vis'] = tot
    for a, spec in (body.get('aliases') or {}).items():
        nix['aliases'][a] = {k: v for k, v in (spec or {}).items() if k == 'is_write_index'}
    nix['resized_from'] = src
    S['hist'].append({'type': 'split', 'source': src, 'target': tgt, 'shards': want, 't': now()})
    tick()
    return {"acknowledged": True, "shards_acknowledged": True, "index": tgt}


# ---------------------------------------------------------------- auto_expand_replicas
def auto_expand():
    nn = len(S['nodes'])
    for name, ix in S['indices'].items():
        m = AUTO_RE.match(str(ix['settings'].get('index.auto_expand_replicas', '')))
        if not m:
            continue
        lo = int(m.group(1))
        hi = nn - 1 if m.group(2) == 'all' else int(m.group(2))
        want = max(lo, min(hi, nn - 1))
        if want != int(iset(ix, 'index.number_of_replicas')):
            ix['settings']['index.number_of_replicas'] = str(want)
            H.set_replicas(None, name, ix, want)


# ---------------------------------------------------------------- total_shards_per_node
def tspn(ix):
    v = ix['settings'].get('index.routing.allocation.total_shards_per_node')
    try:
        v = int(v)
    except (TypeError, ValueError):
        return None
    return None if v < 0 else v


def on_node(ix, n, skip=None):
    return sum(1 for c in ix['copies'] if c is not skip and (c['node'] == n or (c.get('reloc') and c['reloc']['to'] == n)))


_odec11 = deciders


def deciders(name, ix, c, n, moving=False):
    out = _odec11(name, ix, c, n, moving)
    lim = tspn(ix)
    if lim is not None:
        k = on_node(ix, n, skip=c)
        if k >= lim:
            out.append(('shards_limit', 'NO', 'too many shards [%d] allocated to this node for index [%s], index setting [index.routing.allocation.total_shards_per_node=%d]' % (k, name, lim)))
    return out


def spread_out():
    t = now()
    for name in sorted(S['indices']):
        ix = S['indices'][name]
        lim = tspn(ix)
        if lim is None:
            continue
        for n in sorted(S['nodes']):
            if on_node(ix, n) <= lim:
                continue
            here = sorted([c for c in ix['copies'] if c['node'] == n and c['state'] == 'STARTED' and not c.get('reloc')], key=lambda c: (c['p'], c['s']))
            for c in here:
                if on_node(ix, n) <= lim:
                    break
                for m in sorted(S['nodes'], key=lambda x: (nshards_on(x), x)):
                    if m != n and not deciders(name, ix, c, m, moving=True):
                        c['reloc'] = {'to': m, 't': t}
                        c['state'] = 'RELOCATING'
                        break


# ---------------------------------------------------------------- 돌고 있는 reindex 의 대상이 지워지면 다시 자동 생성(동적 매핑)
def dyn_of(names):
    props = {}
    for n in names:
        for k, v in S['indices'].get(n, {}).get('mappings', {}).get('properties', {}).items():
            t = ftype(v)
            props.setdefault(k, {'type': 'text', 'fields': {'keyword': {'type': 'keyword', 'ignore_above': 256}}} if t in ('text', 'keyword') else
                             {'type': 'long'} if t in ('long', 'integer', 'short', 'byte') else {'type': 'float'} if t in ('float', 'double', 'scaled_float') else json.loads(json.dumps(v)))
    return props


def recreate_dest():
    for tid, tk in list(S['tasks'].items()):
        if tk.get('done') or 'reindex' not in tk['action'] or tk['dest'] in S['indices']:
            continue
        ix = create_index(tk['dest'], {})
        for k in ('dstore', 'live', 'snap', 'seqc', 'last_ref', 'dts'):
            ix.pop(k, None)
        ix['mappings'] = {'properties': dyn_of(tk['src'])}
        S['hist'].append({'type': 'auto_create', 'index': tk['dest'], 'by': tid, 't': now()})


_ore11 = reindex


def reindex(body, qs):
    tid, tk = _ore11(body, qs)
    dst = S['indices'].get(tk['dest'])
    if dst is not None and dst.get('dstore') and not dst.get('live'):
        for k in ('dstore', 'live', 'snap', 'seqc', 'last_ref', 'dts'):
            dst.pop(k, None)
    return tid, tk


_otick11 = tick


def tick():
    auto_expand()
    recreate_dest()
    _otick11()
    spread_out()


H11B = H


class H11(H11B):
    def route_locked(self, parts, qs, raw, body, path, m, P, need, nd):
        r = self.route_y(parts, qs, raw, body, path, m, P, need, nd)
        if r is not None:
            return r
        return H11B.route_locked(self, parts, qs, raw, body, path, m, P, need, nd)

    def route_y(self, parts, qs, raw, body, path, m, P, need, nd):
        if len(parts) < 2 or parts[0].startswith('_'):
            return None
        if len(parts) == 3 and parts[1] == '_split':
            P('resize')
            need('POST', 'PUT')
            return 200, split(parts[0], parts[2], body)
        if len(parts) == 3 and parts[1] in ('_shrink', '_clone') and isinstance(body, dict):
            if any(k in norm_isettings(body.get('settings') or {}) for k in SORTK):
                raise E(400, 'illegal_argument_exception', "can't override index sort when resizing an index")
            return None
        if len(parts) == 2 and parts[1] == '_settings' and m == 'PUT':
            st = norm_isettings(body)
            v = st.get('index.auto_expand_replicas')
            if v is not None and v != 'false' and not AUTO_RE.match(v):
                raise E(400, 'illegal_argument_exception', 'failed to parse [index.auto_expand_replicas] from value [%s] at index -1' % v)
            v = st.get('index.routing.allocation.total_shards_per_node')
            if v is not None and not re.match(r'^-?\d+$', v):
                raise E(400, 'illegal_argument_exception', 'Failed to parse value [%s] for setting [index.routing.allocation.total_shards_per_node]' % v)
        return None


H = H11
'''

MARK = 'ThreadingHTTPServer.allow_reuse_address = True'
assert set1477.SERVER.count(MARK) == 1
SERVER = set1477.SERVER.replace(MARK, EXT11 + '\n\n' + MARK)
START = set1456.START.replace(repr(set1456.ESOPS), repr(SERVER))
assert START != set1456.START


def es_setup(code):
    prog = set1456.BUILD + set1466.DBUILD + set1477.MBUILD + "shutil.rmtree('/srv/es', ignore_errors=True); os.makedirs('/srv/es')\n" + code + START
    z = base64.b64encode(gzip.compress(prog.encode(), 9, mtime=0)).decode()
    return (f"rm -rf /tmp/*.txt /tmp/*.json /tmp/*.sh /tmp/*.ndjson /tmp/*.py /var/tmp/.lab_* /var/tmp/.es_ops.json; echo {z} | base64 -d | gunzip > /var/tmp/.lab_setup.py "
            "&& python3 /var/tmp/.lab_setup.py; rc=$?; rm -f /var/tmp/.lab_setup.py; exit $rc")


DOCS = [{"title": "Elasticsearch: Split index API", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/indices-split-index.html"},
        {"title": "Elasticsearch: Size your shards", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/size-your-shards.html"},
        {"title": "Elasticsearch: Index settings (auto_expand_replicas)", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/index-modules.html"},
        {"title": "Elasticsearch: Task management API (cancel)", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/tasks.html"},
        {"title": "Elasticsearch: Total shards per node", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/allocation-total-shards.html"},
        {"title": "Elasticsearch: Index sorting", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/index-modules-index-sorting.html"}]

b = SetBuilder(1511, 'Elasticsearch 운영 손연습 5: split 으로 샤드 늘리기, 노드 수에 맞춘 replica, 잘못 돈 reindex 취소, 한 노드에 몰린 샤드, index sorting',
               '흉내 Elasticsearch 클러스터에서 샤드와 작업을 직접 다룹니다. 너무 큰 샤드를 split 으로 나누기(가능한 샤드 수 고르기), 노드 수보다 많은 replica 와 replica 0 을 '
               '바로잡고 참조 인덱스는 노드 수를 따라가게 하기, 돌고 있는 reindex 가운데 잘못된 작업을 골라 취소하고 대상 인덱스를 다시 만들기, 한 노드에 몰린 '
               'primary 를 노드당 샤드 수 한도로 나누기, 만들 때만 정할 수 있는 index sorting 을 새 인덱스에 걸어 옮기기를 합니다.',
               'linux', 'Elasticsearch', 153, 129, '🛠️', DOCS, 1511)
b.use_case = '샤드가 너무 커졌거나 한 노드에 몰렸을 때, 잘못 돌린 작업을 멈춰야 할 때, 데이터를 다시 넣지 않고도 샤드와 복사본을 원하는 모양으로 바꿀 수 있어요.'

INTRO = ('이 실습 환경의 `127.0.0.1:9200` 은 Elasticsearch 8 흉내 서버입니다. 설정·인덱스·샤드 배치·작업을 기억하고 응답 꼴은 ES 8 을 따르지만, 오류 문구는 진짜와 조금 다를 수 있습니다. '
         '본문을 보낼 때는 `-H \'Content-Type: application/json\'` 을 붙입니다. 샤드 복사·이동은 1~2초 걸립니다.')

# ---------- 1. split 으로 샤드 늘리기
S1 = es_setup(r'''
S = new_state('events-prod')
ns = ['es-data-1', 'es-data-2', 'es-data-3']
for i, n in enumerate(ns):
    add_node(S, n, '10.0.7.%d' % (11 + i), 2000, r.randint(150, 250))
EM = {'properties': {'@timestamp': {'type': 'date'}, 'user': {'type': 'keyword'}, 'action': {'type': 'keyword'}, 'detail': {'type': 'text'}}}
T = r.choice([r.randint(95, 118), r.randint(130, 230)])
want = 4 if T <= 118 else 8
avg = 2000
docs = T * GB // avg
add_index(S, 'events-2026.12', spread(ns, 2, 1), docs, avg=avg, mappings=EM, aliases={'events': {'is_write_index': True}})
add_index(S, 'users', spread(ns, 1, 1, 1), r.randint(50000, 90000), avg=900)
add_index(S, 'sessions-2026.12', spread(ns, 2, 1, 2), r.randint(800000, 1500000), avg=700)
open('/srv/es/ticket.txt', 'w').write('\n'.join([
    'events-2026.12 의 primary 샤드가 너무 커서 노드 재시작 뒤 복구와 재배치가 오래 걸린다.',
    '기준: primary 샤드 하나가 30GB 이하. 이 기준을 만족하는 가장 적은 샤드 수로 split 해서 events-2026.12-split 을 만든다.',
    '앱은 별칭 events 로 읽고 쓴다. 별칭(쓰기 인덱스 포함)은 새 인덱스로 옮기고, 새 인덱스에는 바로 쓸 수 있어야 한다.',
    '원본 events-2026.12 는 되돌릴 일에 대비해 지우지 않는다(쓰기가 막힌 채로 둬도 된다).',
]) + '\n')
lab('sp', {'want': want, 'docs': docs})
''')

C1a = es_check(r'''
w = lab('sp')
s = settle(lambda s: 'events-2026.12-split' in s['indices'] and started(s['indices']['events-2026.12-split']), 4)
ix = s['indices'].get('events-2026.12-split')
if not ix or not started(ix) or ix['settings'].get('index.number_of_shards') != str(w['want']):
    sys.exit(1)
if sum(ix['sdocs']) != w['docs']:
    sys.exit(1)
src = s['indices'].get('events-2026.12')
if not src or sum(src['sdocs']) != w['docs']:
    sys.exit(1)
''')
C1b = es_check(r'''
s = state()
mem = sorted(n for n, ix in s['indices'].items() if 'events' in ix['aliases'])
if mem != ['events-2026.12-split']:
    sys.exit(1)
ix = s['indices']['events-2026.12-split']
if ix['aliases']['events'].get('is_write_index') is False:
    sys.exit(1)
for k in ('index.blocks.write', 'index.blocks.read_only', 'index.blocks.read_only_allow_delete'):
    if str(ix['settings'].get(k, 'false')).lower() == 'true':
        sys.exit(1)
''')

b.nt('너무 큰 샤드를 split 으로 나누고 별칭 옮기기',
     INTRO + '\n\n'
     '`/srv/es/ticket.txt` 대로 `events-2026.12` 의 샤드를 늘립니다.\n\n'
     '1. 지금 primary 샤드 수와 크기를 보고, 기준(primary 하나 30GB 이하)을 만족하는 **가장 적은** 샤드 수를 정합니다. split 으로 만들 수 있는 수인지도 따져 보세요.\n'
     '2. `events-2026.12-split` 으로 split 합니다.\n'
     '3. 별칭 `events` 를 새 인덱스로 옮깁니다(쓰기 인덱스 포함). 새 인덱스에는 바로 쓸 수 있어야 합니다.\n\n'
     '끝 상태: 새 인덱스가 정한 샤드 수로 모두 할당되어 있고 문서 수가 원본과 같으며, 원본은 그대로 남아 있습니다.',
     'split 은 원본이 쓰기 금지 상태여야 하고, 새 인덱스는 원본의 설정을 물려받습니다. 대상 샤드 수는 원본 샤드 수의 배수여야 할 뿐 아니라, '
     '인덱스를 만들 때 정해진 routing shards 수(따로 정하지 않았으면 원본 샤드 수에 2를 거듭 곱해 1024 를 넘지 않는 가장 큰 수)를 나누어떨어지게 해야 합니다. '
     '크기는 `_cat/shards` 나 `_cat/indices` 의 `bytes=b` 로 바이트 단위로 볼 수 있습니다.',
     "cat /srv/es/ticket.txt; curl -s '127.0.0.1:9200/_cat/shards/events-2026.12?v&h=index,shard,prirep,store'\n"
     "T=$(curl -s '127.0.0.1:9200/_cat/indices/events-2026.12?h=pri.store.size&bytes=b' | tr -d ' \\n')\n"
     "N=4; while [ $(( T / N )) -gt $(( 30 * 1073741824 )) ]; do N=$(( N * 2 )); done; echo \"pri=$T bytes -> $N shards\"\n"
     "curl -s -X PUT " + CT + " 127.0.0.1:9200/events-2026.12/_settings -d '{\"index.blocks.write\": true}'; echo\n"
     "curl -s -X POST " + CT + " 127.0.0.1:9200/events-2026.12/_split/events-2026.12-split -d \"{\\\"settings\\\": {\\\"index.number_of_shards\\\": $N, \\\"index.blocks.write\\\": null}}\"; echo\n"
     "curl -s '127.0.0.1:9200/_cluster/health/events-2026.12-split?wait_for_status=green&timeout=10s'; echo\n"
     "curl -s -X POST " + CT + " 127.0.0.1:9200/_aliases -d '{\"actions\": [{\"remove\": {\"index\": \"events-2026.12\", \"alias\": \"events\"}}, "
     "{\"add\": {\"index\": \"events-2026.12-split\", \"alias\": \"events\", \"is_write_index\": true}}]}'; echo\n"
     "curl -s '127.0.0.1:9200/_cat/indices/events-*?v&h=index,pri,rep,docs.count,pri.store.size'\n\n"
     "# 원본 2샤드의 기본 routing shards 는 1024 라 대상은 4·8·16… 만 된다. 30GB 기준에 6 이 맞아 보여도 split 으로는 만들 수 없다\n"
     "# 새 인덱스는 원본의 index.blocks.write 까지 물려받으므로 split 요청에서 null 로 풀어 줘야 별칭을 옮긴 뒤 쓰기가 된다",
     S1,
     [chk('새 인덱스가 기준에 맞는 가장 적은 샤드 수로 모두 할당됐고 문서 수가 같다', C1a),
      chk('별칭이 새 인덱스로 옮겨졌고 새 인덱스에 쓸 수 있다', C1b)])

# ---------- 2. 노드 수에 맞춘 replica 와 auto_expand_replicas
S2 = es_setup(r'''
S = new_state('shop-prod')
ns = ['es-data-1', 'es-data-2', 'es-data-3']
for i, n in enumerate(ns):
    add_node(S, n, '10.0.8.%d' % (11 + i), 500, r.randint(60, 120))
o = r.randrange(3)
add_index(S, 'orders-2026.12', [[ns[(o + s) % 3]] for s in range(3)], r.randint(400000, 900000), avg=800)
add_index(S, 'products', spread(ns, 2, 1, 1), r.randint(20000, 60000), avg=900)
add_index(S, 'logs-2026.12', spread(ns, 2, 1, 2), r.randint(900000, 2000000), avg=500)
g = add_index(S, 'geo-lookup', [[ns[0], ns[1], ns[2], None]], r.randint(3000, 9000), avg=300)
for c in g['copies']:
    if c['node'] is None:
        c['un'] = {'reason': 'REPLICA_ADDED', 'at': iso(NOW - 2 * 86400000)}
open('/srv/es/ticket.txt', 'w').write('\n'.join([
    '클러스터가 이틀째 yellow 다. 데이터 노드는 3대.',
    '요구 1: 노드 하나가 죽어도 모든 인덱스의 데이터가 남아 있어야 한다.',
    '요구 2: 클러스터는 green 이어야 한다.',
    '요구 3: geo-lookup 은 작은 참조 인덱스라 모든 검색이 같이 읽는다. 노드마다 복사본이 하나씩 있어야 하고,',
    '        다음 달 노드를 4대, 5대로 늘릴 때에도 사람이 다시 손대지 않아도 늘어난 노드마다 복사본이 생겨야 한다.',
    '그 밖의 인덱스는 지금 replica 가 요구 1·2 를 만족하면 그대로 둔다.',
]) + '\n')
lab('rp', {'keep': {'products': '1', 'logs-2026.12': '1'}})
''')

C2a = es_check(r'''
w = lab('rp')
s = settle(lambda s: all(started(ix) for ix in s['indices'].values()), 4)
if not all(started(ix) for ix in s['indices'].values()):
    sys.exit(1)
st, h = api('GET', '/_cluster/health')
if h.get('status') != 'green':
    sys.exit(1)
for n, ix in s['indices'].items():
    if int(ix['settings'].get('index.number_of_replicas', '1')) < 1:
        sys.exit(1)
for n, rep in w['keep'].items():
    if s['indices'][n]['settings'].get('index.number_of_replicas') != rep:
        sys.exit(1)
''')
C2b = es_check(r'''
import re
s = state()
ix = s['indices']['geo-lookup']
m = re.match(r'^(\d+)-all$', str(ix['settings'].get('index.auto_expand_replicas', '')))
if not m or int(m.group(1)) > 2:
    sys.exit(1)
if sorted(c['node'] for c in ix['copies'] if c['state'] == 'STARTED') != sorted(s['nodes']):
    sys.exit(1)
''')

b.nt('노드 수에 맞게 replica 를 바로잡고 참조 인덱스는 노드 수를 따라가게 하기',
     INTRO + '\n\n'
     '`/srv/es/ticket.txt` 의 요구를 모두 만족하게 고칩니다.\n\n'
     '1. 어떤 인덱스의 어떤 복사본이 왜 할당되지 않는지 explain 으로 확인합니다.\n'
     '2. 노드 하나를 잃으면 데이터가 사라지는 인덱스가 있는지도 찾습니다.\n'
     '3. 요구대로 인덱스 설정을 바꿉니다. 요구 3 은 노드가 늘어날 때도 저절로 맞춰져야 합니다.\n\n'
     '끝 상태: 클러스터가 green 이고, 모든 인덱스의 replica 가 1 이상이며, geo-lookup 은 노드마다 복사본이 하나씩 있습니다.',
     '같은 샤드의 복사본 두 개는 한 노드에 놓이지 않습니다. 노드가 3대면 샤드 하나에 놓을 수 있는 복사본은 몇 개일까요? '
     '`_cat/indices` 의 `rep` 칸이 0 인 인덱스를 찾아보세요. replica 수를 고정하지 않고 노드 수에 맞춰 바뀌게 하는 인덱스 설정이 있습니다(범위로 적습니다).',
     "cat /srv/es/ticket.txt; curl -s '127.0.0.1:9200/_cat/indices?v&h=health,index,pri,rep'\n"
     "curl -s " + CT + " 127.0.0.1:9200/_cluster/allocation/explain -d '{\"index\": \"geo-lookup\", \"shard\": 0, \"primary\": false}' | head -c 600; echo\n"
     "curl -s -X PUT " + CT + " 127.0.0.1:9200/geo-lookup/_settings -d '{\"index.auto_expand_replicas\": \"0-all\"}'; echo\n"
     "curl -s -X PUT " + CT + " 127.0.0.1:9200/orders-2026.12/_settings -d '{\"index.number_of_replicas\": 1}'; echo\n"
     "curl -s '127.0.0.1:9200/_cluster/health?wait_for_status=green&timeout=10s'; echo\n"
     "curl -s '127.0.0.1:9200/_cat/shards/geo-lookup?v'\n\n"
     "# 같은 샤드의 복사본은 한 노드에 둘 수 없어(same_shard) 노드 3대에서 replica 3 은 하나가 영원히 미할당이다. replica 0 인 인덱스는 노드 하나만 잃어도 데이터가 사라진다\n"
     "# auto_expand_replicas 0-all 은 replica 수를 '데이터 노드 수 - 1' 로 늘 맞춰 노드가 늘어도 손댈 필요가 없다(작은 참조 인덱스에만 쓴다)",
     S2,
     [chk('클러스터가 green 이고 모든 인덱스가 노드 하나를 잃어도 데이터가 남는다', C2a),
      chk('geo-lookup 은 노드 수를 따라 노드마다 복사본이 있다', C2b)])

# ---------- 3. 잘못 돈 reindex 를 골라 취소하고 대상 다시 만들기
S3 = es_setup(r'''
S = new_state('logs-prod')
single(S)
V1 = {'properties': {'@timestamp': {'type': 'date'}, 'svc': {'type': 'text'}, 'code': {'type': 'keyword'}, 'msg': {'type': 'text'}}}
V2 = {'properties': {'@timestamp': {'type': 'date'}, 'svc': {'type': 'keyword'}, 'code': {'type': 'integer'}, 'msg': {'type': 'text'}}}
d10, d11 = r.randint(4000000, 6000000), r.randint(4000000, 6000000)
add_index(S, 'logs-2026.10', [['es-node-1']], d10, avg=500, mappings=V1, settings={'index.number_of_replicas': '0'})
add_index(S, 'logs-2026.11', [['es-node-1']], d11, avg=500, mappings=V1, settings={'index.number_of_replicas': '0'})
nid = S['nodes']['es-node-1']['id']
MIN = 60000
def task(src, dest, total, ago, dur):
    S['seq'] += r.randint(50, 900)
    tid = '%s:%d' % (nid, S['seq'])
    made = int(total * ago / float(dur))
    S['tasks'][tid] = {'action': 'indices:data/write/reindex', 'desc': 'reindex from [%s] to [%s]' % (src, dest), 'start': NOW - ago, 'dur': dur,
                       'total': total, 'made': made, 'src': [src], 'dest': dest, 'wfc': False}
    return tid, made
ta, ma = task('logs-2026.10', 'logs-2026.10-v2', d10, r.randint(6, 9) * MIN, 8 * 60 * MIN)
tb, mb = task('logs-2026.11', 'logs-2026.11-v2', d11, r.randint(6, 9) * MIN, 9 * 60 * MIN)
tc, mc = task('logs-2026.11', 'logs-2026.10-v2', d11, r.randint(2, 4) * MIN, 9 * 60 * MIN)
add_index(S, 'logs-2026.10-v2', [['es-node-1']], ma + mc, avg=500, mappings=V2, settings={'index.number_of_replicas': '0'})
add_index(S, 'logs-2026.11-v2', [['es-node-1']], mb, avg=500, mappings=V2, settings={'index.number_of_replicas': '0'})
json.dump({'settings': {'index.number_of_replicas': 0}, 'mappings': V2}, open('/srv/es/v2_index.json', 'w'), indent=2)
open('/srv/es/ticket.txt', 'w').write('\n'.join([
    '10월·11월 로그를 새 매핑(v2)으로 옮기는 중이다. 계획: logs-2026.10 → logs-2026.10-v2, logs-2026.11 → logs-2026.11-v2 (각각 reindex 하나).',
    'v2 인덱스는 /srv/es/v2_index.json 본문으로 미리 만들었고, reindex 는 wait_for_completion=false 로 돌렸다.',
    '그런데 작업 목록에 reindex 가 셋 보인다. 하나는 원본을 잘못 적어 돌렸다고 한다.',
    '요청: 잘못된 작업 때문에 데이터가 섞인 v2 인덱스는 처음부터 다시 채운다(같은 본문으로 다시 만들고, 올바른 원본에서만).',
    '      문제없는 다른 v2 작업은 오래 걸리니 건드리지 않는다.',
]) + '\n')
lab('tk', {'a': ta, 'b': tb, 'c': tc, 'uuid10': S['indices']['logs-2026.10-v2']['uuid'], 'd10': d10, 'v2': V2['properties']})
''')

C3a = es_check(r'''
w = lab('tk')
s = state()
tc, tb = s['tasks'][w['c']], s['tasks'][w['b']]
if not tc.get('cancelled'):
    sys.exit(1)
if tb.get('cancelled') or tb.get('done'):
    sys.exit(1)
''')
C3b = es_check(r'''
w = lab('tk')
def busy(s):
    return any(not t.get('done') and t['dest'] == 'logs-2026.10-v2' for t in s['tasks'].values())
s = settle(lambda s: not busy(s), 9)
ix = s['indices'].get('logs-2026.10-v2')
if not ix or busy(s) or ix['uuid'] == w['uuid10']:
    sys.exit(1)
if ix['mappings'].get('properties') != w['v2']:
    sys.exit(1)
if sum(ix['sdocs']) != w['d10']:
    sys.exit(1)
''')

b.nt('잘못 돌린 reindex 를 골라 취소하고 섞인 대상 인덱스를 다시 채우기',
     INTRO + '\n\n'
     '`/srv/es/ticket.txt` 를 읽고 작업을 정리합니다.\n\n'
     '1. 돌고 있는 reindex 작업을 자세히(어디서 어디로) 봅니다.\n'
     '2. 잘못된 작업을 취소합니다. 데이터가 섞인 v2 인덱스에 지금도 쓰고 있는 작업이 더 있는지도 따져 봅니다.\n'
     '3. 섞인 v2 인덱스를 `/srv/es/v2_index.json` 본문으로 다시 만들고, 올바른 원본 하나에서만 다시 reindex 합니다.\n\n'
     '끝 상태: 잘못된 작업은 취소됐고, 다른 v2 작업은 그대로 돌고 있으며, 다시 채운 v2 인덱스는 v2 매핑에 원본과 같은 문서 수를 가집니다.',
     '작업 목록은 `_tasks` 에 `actions` 로 종류를 거르고 `detailed` 를 주면 설명(description)까지 나옵니다. 취소는 작업 id 로 합니다. '
     '돌고 있는 reindex 의 대상 인덱스를 지우면 어떻게 될지(대상이 없으면 reindex 가 무엇을 하는지) 먼저 생각해 보세요.',
     "cat /srv/es/ticket.txt\n"
     "curl -s '127.0.0.1:9200/_tasks?actions=*reindex&detailed=true&group_by=none&pretty' | grep -E '\"(node|id|description)\"'\n"
     "for T in $(curl -s '127.0.0.1:9200/_tasks?actions=*reindex&detailed=true&group_by=none' | python3 -c '\n"
     "import json, sys\n"
     "for t in json.load(sys.stdin)[\"tasks\"]:\n"
     "    if t[\"description\"].endswith(\"to [logs-2026.10-v2]\"):\n"
     "        print(\"%s:%d\" % (t[\"node\"], t[\"id\"]))'); do curl -s -X POST \"127.0.0.1:9200/_tasks/$T/_cancel\"; echo; done\n"
     "curl -s -X DELETE 127.0.0.1:9200/logs-2026.10-v2; echo\n"
     "curl -s -X PUT " + CT + " 127.0.0.1:9200/logs-2026.10-v2 -d @/srv/es/v2_index.json; echo\n"
     "curl -s -X POST " + CT + " 127.0.0.1:9200/_reindex -d '{\"source\": {\"index\": \"logs-2026.10\"}, \"dest\": {\"index\": \"logs-2026.10-v2\"}}'; echo\n"
     "curl -s '127.0.0.1:9200/_cat/indices/logs-*?v&h=index,docs.count'\n\n"
     "# 잘못된 작업(11월 → 10월 v2)만 끄면 10월 v2 에는 이미 11월 문서가 섞여 있다. 그 인덱스에 쓰던 10월 작업도 함께 꺼야 지울 수 있다\n"
     "# 돌고 있는 reindex 의 대상을 지우면 다음 묶음에서 동적 매핑으로 다시 만들어진다. 취소가 먼저, 삭제·재생성·reindex 는 그 뒤다",
     S3,
     [chk('잘못된 작업은 취소됐고 다른 v2 작업은 계속 돈다', C3a),
      chk('섞였던 v2 인덱스를 v2 매핑으로 다시 만들어 올바른 원본으로만 채웠다', C3b)])

# ---------- 4. 한 노드에 몰린 샤드를 노드당 샤드 수 한도로 나누기
S4 = es_setup(r'''
S = new_state('search-prod')
ns = ['es-data-1', 'es-data-2', 'es-data-3', 'es-data-4']
for i, n in enumerate(ns):
    add_node(S, n, '10.0.9.%d' % (11 + i), 800, r.randint(80, 160))
hot = r.choice(ns)
rest = [n for n in ns if n != hot]
r.shuffle(rest)
add_index(S, 'search-hot', [[hot, rest[s]] for s in range(3)], r.randint(3000000, 5000000), avg=1500)
add_index(S, 'articles', [[rest[0], rest[1]], [rest[1], rest[2]]], r.randint(500000, 900000), avg=1200)
add_index(S, 'users', [[rest[2], rest[0]]], r.randint(80000, 120000), avg=800)
open('/srv/es/ticket.txt', 'w').write('\n'.join([
    '검색이 몰리는 search-hot(primary 3, replica 1)의 샤드 3개가 노드 하나에 몰려 그 노드만 검색 부하가 높다.',
    '노드를 늘린 뒤 자동 재배치가 이 인덱스를 고르게 나누어 준다는 보장이 없어서, 인덱스 설정으로 노드 하나에 놓일 search-hot 샤드(primary·replica 합) 수를 제한한다.',
    '조건: 지금 데이터 노드 4대에서 고르게 나뉘어야 하고, 노드 하나가 죽어도 search-hot 의 모든 복사본이 남은 3대에 다시 할당될 수 있어야 한다.',
    'search-hot 의 replica 수와 다른 인덱스는 바꾸지 않는다.',
]) + '\n')
lab('ts', {'hot': hot})
''')

C4a = es_check(r'''
s = state()
ix = s['indices']['search-hot']
if ix['settings'].get('index.routing.allocation.total_shards_per_node') != '2' or ix['settings'].get('index.number_of_replicas') != '1':
    sys.exit(1)
''')
C4b = es_check(r'''
s = settle(lambda s: all(started(ix) for ix in s['indices'].values()), 5)
if not all(started(ix) for ix in s['indices'].values()):
    sys.exit(1)
ix = s['indices']['search-hot']
cnt = {}
for c in ix['copies']:
    cnt[c['node']] = cnt.get(c['node'], 0) + 1
if len(ix['copies']) != 6 or max(cnt.values()) > 2:
    sys.exit(1)
for n in ('articles', 'users'):
    if s['indices'][n]['settings'].get('index.number_of_replicas') != '1' or 'index.routing.allocation.total_shards_per_node' in s['indices'][n]['settings']:
        sys.exit(1)
''')

b.nt('한 노드에 몰린 샤드를 노드당 샤드 수 한도로 나누기',
     INTRO + '\n\n'
     '`/srv/es/ticket.txt` 를 읽고 `search-hot` 의 샤드를 나눕니다.\n\n'
     '1. `_cat/shards` 로 search-hot 의 샤드가 어느 노드에 있는지 봅니다.\n'
     '2. 노드 하나에 놓일 search-hot 샤드 수를 제한하는 인덱스 설정을 겁니다. 값은 티켓의 두 조건(지금 고르게, 노드 하나가 죽어도 모두 할당)을 함께 만족해야 합니다.\n'
     '3. 샤드가 옮겨질 때까지 기다린 뒤 다시 봅니다.\n\n'
     '끝 상태: search-hot 의 복사본 6개가 모두 STARTED 이고 어느 노드에도 2개를 넘게 있지 않습니다.',
     '한도를 너무 낮게 잡으면 "놓을 수 없는" 복사본이 생깁니다. 복사본 수 ÷ 노드 수를 지금(4대)과 한 대가 빠졌을 때(3대) 각각 계산해 보세요. '
     '한도는 인덱스 설정이라 다른 인덱스에는 영향이 없습니다.',
     "cat /srv/es/ticket.txt; curl -s '127.0.0.1:9200/_cat/shards/search-hot?v&h=index,shard,prirep,state,node'\n"
     "curl -s -X PUT " + CT + " 127.0.0.1:9200/search-hot/_settings -d '{\"index.routing.allocation.total_shards_per_node\": 2}'; echo\n"
     "sleep 3; curl -s '127.0.0.1:9200/_cluster/health?wait_for_no_relocating_shards=true&timeout=10s'; echo\n"
     "curl -s '127.0.0.1:9200/_cat/shards/search-hot?v&h=index,shard,prirep,state,node'\n\n"
     "# 복사본 6개를 노드 4대에 나누면 노드당 최대 2. 1 로 두면 4개밖에 못 놓아 2개가 남고, 노드 하나가 빠진 3대에서도 2 × 3 = 6 이라 다시 할당된다\n"
     "# 3 이상이면 지금처럼 한 노드에 3개가 남아도 허용되어 나뉘지 않는다. 한도는 primary·replica 를 합해 세는 상한일 뿐, primary 만 고르게 나누는 기능은 아니다",
     S4,
     [chk('search-hot 에만 알맞은 노드당 한도를 걸었다', C4a),
      chk('search-hot 의 샤드가 노드마다 2개 이하로 모두 할당됐다', C4b)])

# ---------- 5. 만들 때만 정할 수 있는 index sorting
S5 = es_setup(r'''
S = new_state('metrics-prod')
single(S)
MM = {'properties': {'@timestamp': {'type': 'date'}, 'host': {'type': 'keyword'}, 'cpu': {'type': 'float'}, 'mem': {'type': 'float'}, 'note': {'type': 'text'}}}
hosts = ['web-%02d' % i for i in range(1, 9)]
docs = [('m%05d' % i, {'@timestamp': '2026-12-%02dT%02d:%02d:00Z' % (r.randint(1, 21), r.randint(0, 23), r.randint(0, 59)), 'host': r.choice(hosts),
                       'cpu': round(r.uniform(1, 99), 1), 'mem': round(r.uniform(10, 95), 1), 'note': r.choice(['ok', 'gc pause', 'disk slow', 'ok'])}) for i in range(1, r.randint(260, 320))]
add_dindex(S, 'metrics-v1', 'es-node-1', docs, mappings=MM, aliases={'metrics': {'is_write_index': True}})
open('/srv/es/ticket.txt', 'w').write('\n'.join([
    '대시보드 질의 대부분이 "최근 것부터 N개" 다. @timestamp 내림차순으로 index sorting 을 건 인덱스로 옮겨, 정렬 검색이 일찍 끝나게 한다.',
    '새 인덱스: metrics-v2. 매핑은 metrics-v1 과 똑같이, 설정은 단일 노드라 replica 0, 그 밖에는 정렬 설정만 더한다.',
    '문서를 모두 옮기고 별칭 metrics(앱이 읽고 쓰는 이름, 쓰기 인덱스)를 새 인덱스로 옮긴다. metrics-v1 은 지우지 않는다.',
]) + '\n')
lab('so', {'docs': {k: v for k, v in docs}, 'map': MM['properties']})
''')

C5a = es_check(r'''
w = lab('so')
ix = state()['indices'].get('metrics-v2')
if not ix:
    sys.exit(1)
st = ix['settings']
if st.get('index.sort.field') != '@timestamp' or st.get('index.sort.order') != 'desc' or st.get('index.number_of_replicas') != '0':
    sys.exit(1)
if ix['mappings'].get('properties') != w['map']:
    sys.exit(1)
''')
C5b = es_check(r'''
w = lab('so')
s = state()
v2, v1 = s['indices'].get('metrics-v2'), s['indices'].get('metrics-v1')
if not v2 or not v1:
    sys.exit(1)
if {k: d['src'] for k, d in v2['live'].items()} != w['docs'] or {k: d['src'] for k, d in v1['live'].items()} != w['docs']:
    sys.exit(1)
mem = sorted(n for n, ix in s['indices'].items() if 'metrics' in ix['aliases'])
if mem != ['metrics-v2'] or v2['aliases']['metrics'].get('is_write_index') is False:
    sys.exit(1)
''')

b.nt('만들 때만 정할 수 있는 index sorting 을 새 인덱스에 걸고 옮기기',
     INTRO + '\n\n'
     '`/srv/es/ticket.txt` 대로 `metrics-v1` 을 정렬된 새 인덱스로 옮깁니다.\n\n'
     '1. 먼저 `metrics-v1` 에 정렬 설정을 바로 걸어 보고 어떤 오류가 나는지 읽습니다.\n'
     '2. `metrics-v2` 를 티켓대로 만듭니다(매핑은 v1 과 똑같이).\n'
     '3. 문서를 모두 옮기고 별칭 `metrics` 를 새 인덱스로 옮깁니다.\n\n'
     '끝 상태: metrics-v2 에 정렬 설정·replica 0·v1 과 같은 매핑이 있고 문서가 모두 들어 있으며, 별칭은 v2 만 가리키고 v1 은 그대로 남아 있습니다.',
     'index sorting 은 세그먼트를 쓰는 방식이라 인덱스를 만든 뒤에는 바꿀 수 없는 정적 설정입니다. 정렬 필드는 그 인덱스의 매핑에 있어야 하므로 '
     '매핑을 같은 생성 요청에 넣어야 합니다. 대상 인덱스를 만들지 않고 reindex 하면 정렬도 매핑도 없는 인덱스가 자동으로 생깁니다.',
     "cat /srv/es/ticket.txt\n"
     "curl -s -X PUT " + CT + " 127.0.0.1:9200/metrics-v1/_settings -d '{\"index.sort.field\": \"@timestamp\", \"index.sort.order\": \"desc\"}'; echo\n"
     "M=$(curl -s 127.0.0.1:9200/metrics-v1/_mapping | python3 -c 'import json, sys; print(json.dumps(json.load(sys.stdin)[\"metrics-v1\"][\"mappings\"]))')\n"
     "curl -s -X PUT " + CT + " 127.0.0.1:9200/metrics-v2 -d \"{\\\"settings\\\": {\\\"index.number_of_replicas\\\": 0, \\\"index.sort.field\\\": \\\"@timestamp\\\", "
     "\\\"index.sort.order\\\": \\\"desc\\\"}, \\\"mappings\\\": $M}\"; echo\n"
     "curl -s -X POST " + CT + " '127.0.0.1:9200/_reindex?refresh=true' -d '{\"source\": {\"index\": \"metrics-v1\"}, \"dest\": {\"index\": \"metrics-v2\"}}'; echo\n"
     "curl -s -X POST " + CT + " 127.0.0.1:9200/_aliases -d '{\"actions\": [{\"remove\": {\"index\": \"metrics-v1\", \"alias\": \"metrics\"}}, "
     "{\"add\": {\"index\": \"metrics-v2\", \"alias\": \"metrics\", \"is_write_index\": true}}]}'; echo\n"
     "curl -s '127.0.0.1:9200/metrics-v2/_settings?flat_settings=true'; echo\n\n"
     "# index.sort.* 는 정적 설정이라 열린 인덱스에 PUT 하면 거절된다. 새 인덱스를 만들 때 매핑과 함께 넣고 reindex 로 옮긴다\n"
     "# 대상을 먼저 만들지 않으면 reindex 가 정렬 없는 인덱스를 동적 매핑으로 만들어 버린다. 별칭 옮기기는 한 _aliases 요청으로 한다",
     S5,
     [chk('metrics-v2 를 정렬 설정·replica 0·같은 매핑으로 만들었다', C5a),
      chk('문서를 모두 옮기고 별칭을 새 인덱스로 옮겼으며 v1 은 그대로다', C5b)])

b.fill('split 으로 만들 수 있는 샤드 수 고르기',
       'primary 샤드 3개로 만든 인덱스 `metrics-2026.11`(만들 때 `index.number_of_routing_shards` 를 따로 정하지 않음)을 split 하려 합니다. 빈칸에 넣을 수 있는 대상 샤드 수는?',
       '기본 routing shards 수가 얼마인지 먼저 구해 보세요.',
       '{"settings": {"index.number_of_shards": {0}}}',
       ['6', '9', '15', '4'], [0],
         'routing shards 를 따로 정하지 않으면 원본 샤드 수에 2를 거듭 곱해 1024 를 넘지 않는 가장 큰 수, 곧 3 × 2⁸ = 768 이 됩니다. 대상 샤드 수는 원본(3)의 배수이면서 '
         '768 을 나누어떨어지게 해야 하므로 6·12·24… 만 됩니다. 9·15 는 3의 배수지만 768 을 나누지 못하고, 4 는 3의 배수가 아닙니다. '
         '3배·5배로 늘릴 계획이 있다면 인덱스를 만들 때 routing shards 를 그에 맞게 정해 둡니다(1번 실습에서 6 이 안 된 이유와 같습니다).')

b.choice('취소한 reindex 가 이미 옮긴 문서',
         '`wait_for_completion=false` 로 돌던 reindex 를 절반쯤 진행된 때 `_tasks/<id>/_cancel` 로 취소했습니다. 대상 인덱스는 어떻게 될까요?',
         '취소가 무엇을 멈추고 무엇은 하지 않는지 생각해 보세요.',
         ['이미 옮긴 문서는 남는다 — 취소는 다음 묶음부터 멈출 뿐 되돌리지 않는다',
          '대상 인덱스가 reindex 를 시작하기 전 모습으로 자동으로 되돌아간다',
          '대상 인덱스는 자동으로 지워지고 원본 인덱스만 그대로 남는다',
          '지금 묶음을 끝내지 못했으니 그 묶음까지 포함해 모두 다시 원본으로 옮겨진다'], 0,
         'reindex 는 묶음(batch)마다 _bulk 로 쓰므로, 취소는 아직 하지 않은 묶음을 멈추게 할 뿐 이미 쓴 문서를 지우거나 되돌리지 않습니다. '
         '그래서 잘못 돈 reindex 를 취소한 뒤에는 대상 인덱스에 반쯤 들어간 문서가 남고, 3번 실습처럼 대상 인덱스를 지우고 다시 만들어 채워야 합니다. '
         '자동으로 지우거나 되돌리는 기능은 없습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /srv/es/ticket.txt
curl -s '127.0.0.1:9200/_cat/shards/events-2026.12?v&h=index,shard,prirep,store'

# 하나에 76gb 인 샤드가 둘이다. 둘을 더하면 152GB 다
# split 은 원본 샤드 수의 2배, 4배, 8배처럼만 늘릴 수 있다. 4개면 하나가 38GB 라 30GB 를 넘고, 8개면 19GB 다. 30GB 이하가 되는 가장 작은 수를 고른다
# 먼저 쓰기를 막는다. split 하려면 원본이 읽기 전용이어야 한다
curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/events-2026.12/_settings -d '{"index.blocks.write": true}'; echo
curl -s -X POST -H 'Content-Type: application/json' 127.0.0.1:9200/events-2026.12/_split/events-2026.12-split -d '{"settings": {"index.number_of_shards": 8, "index.blocks.write": null}}'; echo
curl -s '127.0.0.1:9200/_cluster/health/events-2026.12-split?wait_for_status=green&timeout=10s'; echo

# 별칭을 한 요청으로 옮긴다
curl -s -X POST -H 'Content-Type: application/json' 127.0.0.1:9200/_aliases -d '{"actions": [
  {"remove": {"index": "events-2026.12", "alias": "events"}},
  {"add": {"index": "events-2026.12-split", "alias": "events", "is_write_index": true}}]}'; echo
curl -s '127.0.0.1:9200/_cat/indices/events-*?v&h=index,pri,rep,docs.count,pri.store.size'

# 원본 2샤드의 기본 routing shards 는 1024 라 대상은 4·8·16… 만 된다. 30GB 기준에 6 이 맞아 보여도 split 으로는 만들 수 없다
# 새 인덱스는 원본의 index.blocks.write 까지 물려받으므로 split 요청에서 null 로 풀어 줘야 별칭을 옮긴 뒤 쓰기가 된다''',
    3: EX + '''cat /srv/es/ticket.txt
curl -s '127.0.0.1:9200/_tasks?actions=*reindex&detailed=true&group_by=none&pretty' | grep -E '"(node|id|description)"'

# 작업 ID 는 "node:id" 다. logs-2026.10-v2 에 쓰는 작업은 둘이다. 원본이 맞는 작업도 섞인 인덱스에 쓰고 있으니 함께 끈다
curl -s -X POST 127.0.0.1:9200/_tasks/xGo4P3FU6px5Nb9ZRe3hmx:595354/_cancel; echo
curl -s -X POST 127.0.0.1:9200/_tasks/xGo4P3FU6px5Nb9ZRe3hmx:596471/_cancel; echo

# 지우고 같은 본문으로 다시 만든 뒤, 올바른 원본에서만 채운다
curl -s -X DELETE 127.0.0.1:9200/logs-2026.10-v2; echo
curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/logs-2026.10-v2 -d @/srv/es/v2_index.json; echo
curl -s -X POST -H 'Content-Type: application/json' 127.0.0.1:9200/_reindex -d '{"source": {"index": "logs-2026.10"}, "dest": {"index": "logs-2026.10-v2"}}'; echo
curl -s '127.0.0.1:9200/_cat/indices/logs-*?v&h=index,docs.count'

# 잘못된 작업(11월 → 10월 v2)만 끄면 10월 v2 에는 이미 11월 문서가 섞여 있다. 그 인덱스에 쓰던 10월 작업도 함께 꺼야 지울 수 있다
# 돌고 있는 reindex 의 대상을 지우면 다음 묶음에서 동적 매핑으로 다시 만들어진다. 취소가 먼저, 삭제·재생성·reindex 는 그 뒤다''',
    5: '''cat /srv/es/ticket.txt

# 이미 만든 인덱스에는 걸 수 없다
curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/metrics-v1/_settings -d '{"index.sort.field": "@timestamp", "index.sort.order": "desc"}'; echo

# v1 의 매핑을 보고 똑같이 적으면서 정렬 설정을 함께 준다
curl -s '127.0.0.1:9200/metrics-v1/_mapping?pretty'
curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/metrics-v2 -d '{
  "settings": {"index.number_of_replicas": 0, "index.sort.field": "@timestamp", "index.sort.order": "desc"},
  "mappings": {"properties": {
    "@timestamp": {"type": "date"},
    "host": {"type": "keyword"},
    "cpu": {"type": "float"},
    "mem": {"type": "float"},
    "note": {"type": "text"}}}}'; echo

curl -s -X POST -H 'Content-Type: application/json' '127.0.0.1:9200/_reindex?refresh=true' -d '{"source": {"index": "metrics-v1"}, "dest": {"index": "metrics-v2"}}'; echo
curl -s -X POST -H 'Content-Type: application/json' 127.0.0.1:9200/_aliases -d '{"actions": [
  {"remove": {"index": "metrics-v1", "alias": "metrics"}},
  {"add": {"index": "metrics-v2", "alias": "metrics", "is_write_index": true}}]}'; echo
curl -s '127.0.0.1:9200/metrics-v2/_settings?flat_settings=true'; echo

# index.sort.* 는 정적 설정이라 열린 인덱스에 PUT 하면 거절된다. 새 인덱스를 만들 때 매핑과 함께 넣고 reindex 로 옮긴다
# 대상을 먼저 만들지 않으면 reindex 가 정렬 없는 인덱스를 동적 매핑으로 만들어 버린다. 별칭 옮기기는 한 _aliases 요청으로 한다''',
})

if __name__ == '__main__':
    preview(b)
