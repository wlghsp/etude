import sys, os, base64, gzip; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
import set1456, set1466
from set1456 import es_check, CT
# 세트 1477: Elasticsearch 단원 154(장애 대응) 실습 — 장애 손연습 4. 1456 뒤에 둔다.
# 근거: 장애 단원 154 는 113(퀴즈·명령 적기), 1212(노드·breaker·매핑 충돌·샤드 한도 읽기), 1230(transient 할당 설정 하나, reindex rethrottle, API 키, 복구 시간),
#   1456(미할당 이유, stale primary, flood stage, 필드 수 한도, 쓰기 인덱스) 이다. 스냅샷 복원·shrink 를 흉내 서버에서 직접 해 보는 실습은 없고,
#   1211:3·7 은 복원 요청 본문 쓰기와 순서 놓기(파일)뿐이다.
# 샌드박스 linux: Elasticsearch 는 없다. 흉내 서버는 set1466.py 의 문서 저장소 확장(SERVER = set1456 ESOPS + 1466 EXT)을 그대로 쓰고, 이 원본 안에서
#   한 겹 더 감싼다(EXTO): 스냅샷 저장소·스냅샷 목록(_snapshot, _cat/snapshots)과 복원(indices·rename_pattern/rename_replacement·include_aliases·index_settings,
#   열린 같은 이름 인덱스면 snapshot_restore_exception), shrink(쓰기 블록 필요, 샤드 수 약수, 원본 설정을 물려받아 index.blocks.write 도 따라옴),
#   _aliases 의 remove_index 와 같은 이름 별칭 add 를 한 요청에(진짜 ES 처럼). 공유 파일과 1456·1457·1466·1467 원본은 고치지 않았다.
#   응답 꼴은 ES 8.15 를 따른다. 채점은 /_lab/state(흉내 전용)의 인덱스·문서·별칭·클러스터 설정과 실제 쓰기 호출을 본다.
# 비교한 세트: 1211:1·2·3·7·8(저장소 등록 고치기, 스냅샷 고르기, 다른 이름 복원 본문 쓰기, 복원 순서, 스냅샷 정리), 1212:4(샤드 수 한도에서 빈 인덱스 샤드 세기),
#   1230:1(transient 할당 설정 하나 되돌리기), 1456:5(쓰기 인덱스), 1457:1(reindex 로 매핑 바꾸고 별칭 옮기기), 1466:6(reindex 가 대상을 자동 생성하는 함정).
#   겹치지 않는 각도: 복원을 실제로 실행해 열린 인덱스 충돌을 받고 다른 이름으로 하나만 복원하되 스냅샷에 든 별칭이 따라와 쓰기가 깨지는 함정(include_aliases),
#   별칭이 가리키던 인덱스가 지워진 뒤 앱이 같은 이름으로 써서 생긴 진짜 인덱스를 별칭으로 되돌리기(remove_index), 작은 인덱스의 샤드를 shrink 로 줄이고
#   옛 이름은 별칭으로 남기기, 실패한 reindex 가 남긴 쓰기 블록·반쯤 찬 인덱스 정리와 첫 묶음에서 멈춘 failures 너머의 원인 문서 찾기,
#   persistent·transient 두 층에 남은 설정을 기준표와 대조해 정리하기(여러 키, transient 에만 있는 의도된 값은 persistent 로).

# ======================================================================= 흉내 서버 확장(1466 SERVER 의 서버 시작 앞에 넣는다)
EXTO = r'''
# ---------------------------------------------------------------- 1477 확장: 스냅샷·복원·shrink·remove_index
PARAMS['snapshot'] = {'master_timeout', 'verbose', 'ignore_unavailable', 'index_details', 'include_repository', 'sort', 'size', 'order', 'from_sort_value', 'after', 'offset', 'slm_policy_filter'}
PARAMS['restore'] = {'master_timeout', 'wait_for_completion'}
PARAMS['resize'] = {'master_timeout', 'timeout', 'wait_for_active_shards'}
PARAMS['repo'] = {'master_timeout', 'local'}


def snap_list(repo):
    if repo not in S.get('repos', {}):
        raise E(404, 'repository_missing_exception', '[%s] missing' % repo)
    return S.setdefault('snaps', {}).setdefault(repo, [])


def snap_get(repo, name):
    for s in snap_list(repo):
        if s['snapshot'] == name:
            return s
    raise E(404, 'snapshot_missing_exception', '[%s:%s] is missing' % (repo, name))


def snap_obj(repo, s):
    return {"snapshot": s['snapshot'], "uuid": s['uuid'], "repository": repo, "version_id": 8150099, "version": "8.15.0", "indices": sorted(s['indices']),
            "data_streams": [], "include_global_state": s.get('global', True), "state": "SUCCESS", "start_time": iso(s['start']), "start_time_in_millis": s['start'],
            "end_time": iso(s['end']), "end_time_in_millis": s['end'], "duration_in_millis": s['end'] - s['start'], "failures": [],
            "shards": {"total": sum(int(x['settings'].get('index.number_of_shards', '1')) for x in s['indices'].values()), "failed": 0,
                       "successful": sum(int(x['settings'].get('index.number_of_shards', '1')) for x in s['indices'].values())}, "feature_states": []}


def jrepl(rep):
    # 자바 정규식 바꿀 값의 $1 을 파이썬 \1 로
    return re.sub(r'\$(\d+)', r'\\g<\1>', rep.replace('\\', '\\\\'))


def make_dindex(name, settings, mappings, docs, aliases=None):
    st = {k: v for k, v in settings.items() if k not in ('index.uuid', 'index.creation_date', 'index.provided_name')}
    ix = create_index(name, {'settings': st, 'mappings': json.loads(json.dumps(mappings))})
    for i, (did, src) in enumerate(sorted(docs.items())):
        ix['live'][did] = {'src': json.loads(json.dumps(src)), 'seq': i, 'ver': 1, 'wt': now()}
    ix['seqc'] = len(docs)
    drefresh(ix)
    n = nshards(ix)
    L_ = len(ix['live'])
    ix['sdocs'] = [L_ // n + (1 if i < L_ % n else 0) for i in range(n)]
    ix['vis'] = len(ix['snap'])
    for a, spec in (aliases or {}).items():
        ix['aliases'][a] = dict(spec)
    tick()
    return ix


def restore(repo, name, body, qs):
    s = snap_get(repo, name)
    body = body if isinstance(body, dict) else {}
    for k in body:
        if k not in ('indices', 'ignore_unavailable', 'include_global_state', 'include_aliases', 'rename_pattern', 'rename_replacement', 'index_settings',
                     'ignore_index_settings', 'partial', 'feature_states', 'rename_alias_pattern', 'rename_alias_replacement'):
            raise E(400, 'illegal_argument_exception', 'Unknown parameter %s' % k)
    if 'rename_alias_pattern' in body:
        raise E(400, 'illegal_argument_exception', '[lab] 이 흉내 서버는 rename_alias_pattern 을 지원하지 않습니다')
    pats = body.get('indices', '*')
    pats = [x.strip() for x in (pats.split(',') if isinstance(pats, str) else pats) if x.strip()]
    pick = []
    for p in pats:
        if p.startswith('-'):
            pick = [x for x in pick if not fnmatch.fnmatchcase(x, p[1:])]
            continue
        hit = [x for x in sorted(s['indices']) if fnmatch.fnmatchcase(x, p)]
        if not hit and '*' not in p and str(body.get('ignore_unavailable', 'false')).lower() != 'true':
            raise E(404, 'index_not_found_exception', 'no such index [%s]' % p, index=p)
        pick += [x for x in hit if x not in pick]
    tag = '%s:%s/%s' % (repo, name, s['uuid'])
    rp, rr = body.get('rename_pattern'), body.get('rename_replacement')
    plan = []
    for x in pick:
        tgt = x
        if rp is not None and rr is not None:
            try:
                tgt = re.sub(rp, jrepl(rr), x)
            except (re.error, IndexError) as e:
                raise E(400, 'illegal_argument_exception', '[lab] rename_pattern/rename_replacement 오류: %s' % e)
        plan.append((x, tgt))
    seen = {}
    for x, tgt in plan:
        if tgt in seen:
            raise E(500, 'snapshot_restore_exception', '[%s] indices [%s] and [%s] are renamed into the same index [%s]' % (tag, seen[tgt], x, tgt))
        seen[tgt] = x
        check_name(tgt)
        if tgt in S['indices'] and not S['indices'][tgt].get('closed'):
            raise E(500, 'snapshot_restore_exception', '[%s] cannot restore index [%s] because an open index with same name already exists in the cluster. '
                    'Either close or delete the existing index or restore the index under a different name by providing a rename pattern and replacement name' % (tag, tgt))
        if any(tgt in ix['aliases'] for ix in S['indices'].values()):
            raise E(500, 'snapshot_restore_exception', '[%s] cannot rename index [%s] into [%s] because of conflict with an alias with the same name' % (tag, x, tgt))
    inc_al = str(body.get('include_aliases', 'true')).lower() != 'false'
    over = norm_isettings(body.get('index_settings') or {})
    ign = [k if k.startswith('index.') else 'index.' + k for k in L_(body.get('ignore_index_settings'))]
    made = []
    for x, tgt in plan:
        rec = s['indices'][x]
        st = {k: v for k, v in rec['settings'].items() if k not in ign}
        st.update({k: v for k, v in over.items() if v is not None})
        for k, v in over.items():
            if v is None:
                st.pop(k, None)
        if tgt in S['indices']:
            del S['indices'][tgt]
        als = rec.get('aliases', {}) if inc_al else {}
        for a in als:
            if a in S['indices']:
                raise E(500, 'snapshot_restore_exception', '[%s] cannot restore index [%s] because of conflict with an index with the same name as alias [%s]' % (tag, tgt, a))
        make_dindex(tgt, st, rec['mappings'], rec['docs'], als)
        made.append(tgt)
    if str(body.get('include_global_state', 'false')).lower() == 'true':
        S['hist'].append({'type': 'global_restore', 't': now()})
        for k, v in s.get('gpersistent', {}).items():
            S['persistent'][k] = v
    S['hist'].append({'type': 'restore', 'repo': repo, 'snapshot': name, 'indices': made, 'body': body, 't': now()})
    tot = sum(nshards(S['indices'][m]) for m in made)
    if qs.get('wait_for_completion', ['false'])[0] in ('', 'true'):
        return {"snapshot": {"snapshot": name, "indices": made, "shards": {"total": tot, "failed": 0, "successful": tot}}}
    return {"accepted": True}


def L_(x):
    return x if isinstance(x, list) else ([y.strip() for y in str(x).split(',') if y.strip()] if x else [])


def shrink(src, tgt, body, kind):
    if src not in S['indices']:
        raise E(404, 'index_not_found_exception', 'no such index [%s]' % src, index=src)
    ix = S['indices'][src]
    body = body if isinstance(body, dict) else {}
    for k in body:
        if k not in ('settings', 'aliases', 'max_primary_shard_size'):
            raise E(400, 'x_content_parse_exception', '[1:2] [resize_request] unknown field [%s]' % k)
    if 'max_primary_shard_size' in body:
        raise E(400, 'illegal_argument_exception', '[lab] 이 흉내 서버는 max_primary_shard_size 를 지원하지 않습니다. number_of_shards 를 주세요')
    req = norm_isettings(body.get('settings') or {})
    if tgt in S['indices']:
        raise E(400, 'resource_already_exists_exception', 'index [%s/%s] already exists' % (tgt, S['indices'][tgt]['uuid']), index=tgt, index_uuid=S['indices'][tgt]['uuid'])
    check_name(tgt)
    if not truthy(ix['settings'].get('index.blocks.write')) and not truthy(ix['settings'].get('index.blocks.read_only')):
        raise E(500, 'illegal_state_exception', 'index %s must be read-only to resize index. use "index.blocks.write=true"' % src)
    n = nshards(ix)
    want = int(req.get('index.number_of_shards') or (1 if kind == 'shrink' else n))
    if kind == 'shrink':
        if want > n:
            raise E(400, 'illegal_argument_exception', 'the number of target shards [%d] must be less that the number of source shards [%d]' % (want, n))
        if n % want:
            raise E(400, 'illegal_argument_exception', 'the number of source shards [%d] must be a multiple of [%d]' % (n, want))
    elif want != n:
        raise E(400, 'illegal_argument_exception', 'the number of target shards (%d) must be the same as the source shards (%d)' % (want, n))
    if any(c['state'] != 'STARTED' for c in ix['copies'] if c['p']):
        raise E(500, 'illegal_state_exception', 'index %s must have all shards allocated on the same node to shrink index' % src)
    st = {k: v for k, v in ix['settings'].items() if k not in ('index.number_of_shards',)}
    for k, v in req.items():
        if v is None:
            st.pop(k, None)
        else:
            st[k] = v
    st['index.number_of_shards'] = str(want)
    docs = {k: v['src'] for k, v in ix['live'].items()}
    al = {}
    for a, spec in (body.get('aliases') or {}).items():
        al[a] = {k: v for k, v in (spec or {}).items() if k == 'is_write_index'}
    nix = make_dindex(tgt, st, ix['mappings'], docs, al)
    nix['resized_from'] = src
    S['hist'].append({'type': kind, 'source': src, 'target': tgt, 't': now()})
    return {"acknowledged": True, "shards_acknowledged": True, "index": tgt}


_oapply = apply_aliases


def apply_aliases(actions):
    # 진짜 ES 처럼 remove_index 로 지우는 인덱스와 같은 이름의 별칭을 한 요청에서 더할 수 있게 한다
    # 흉내는 actions 안 순서와 무관하게 remove_index 를 먼저 처리해 통과시킨다(진짜 ES 는 한 요청을 원자적으로 적용).
    # 정답·힌트는 공식 문서 예시대로 remove_index 먼저, add 나중으로 쓴다
    if not isinstance(actions, list) or not actions:
        return _oapply(actions)
    rm = []
    for act in actions:
        if isinstance(act, dict) and len(act) == 1 and 'remove_index' in act:
            a = act['remove_index'] or {}
            for p in (a.get('indices') or ([a['index']] if 'index' in a else [])):
                for n in resolve(p, allow_alias=False):
                    if n not in rm:
                        rm.append(n)
    if not rm:
        return _oapply(actions)
    rest = [a for a in actions if not (isinstance(a, dict) and 'remove_index' in a)]
    held = {n: S['indices'].pop(n) for n in rm}
    try:
        if rest:
            _oapply(rest)
    except E:
        S['indices'].update(held)
        raise
    S['hist'].append({'type': 'delete', 'indices': rm, 't': now()})


def cat_snapshots(qs, repo):
    cols = {'id': 's', 'repository': 's', 'status': 's', 'start_epoch': 'num', 'start_time': 's', 'end_epoch': 'num', 'end_time': 's', 'duration': 's',
            'indices': 'num', 'successful_shards': 'num', 'failed_shards': 'num', 'total_shards': 'num', 'reason': 's'}
    rows = []
    for rn in ([repo] if repo else sorted(S.get('repos', {}))):
        for s in snap_list(rn):
            o = snap_obj(rn, s)
            rows.append({'id': s['snapshot'], 'repository': rn, 'status': 'SUCCESS', 'start_epoch': s['start'] // 1000, 'start_time': time.strftime('%H:%M:%S', time.gmtime(s['start'] / 1000)),
                         'end_epoch': s['end'] // 1000, 'end_time': time.strftime('%H:%M:%S', time.gmtime(s['end'] / 1000)), 'duration': ftime(s['end'] - s['start']),
                         'indices': len(s['indices']), 'successful_shards': o['shards']['successful'], 'failed_shards': 0, 'total_shards': o['shards']['total']})
    return cat_table(cols, rows, qs, ['id', 'repository', 'status', 'start_epoch', 'start_time', 'end_epoch', 'end_time', 'duration', 'indices', 'successful_shards', 'failed_shards', 'total_shards'])


HO = H


class H4(HO):
    def route_locked(self, parts, qs, raw, body, path, m, P, need, nd):
        r = self.route_o(parts, qs, raw, body, path, m, P, need, nd)
        if r is not None:
            return r
        return HO.route_locked(self, parts, qs, raw, body, path, m, P, need, nd)

    def route_o(self, parts, qs, raw, body, path, m, P, need, nd):
        if not parts:
            return None
        p0 = parts[0]
        if parts[:2] == ['_cat', 'snapshots']:
            P('cat')
            need('GET')
            return 200, cat_snapshots(qs, parts[2] if len(parts) > 2 else None)
        if p0 == '_snapshot':
            if len(parts) <= 2:
                P('repo')
                if m != 'GET':
                    raise E(400, 'illegal_argument_exception', '[lab] 이 실습의 저장소는 이미 등록되어 있습니다. 저장소를 새로 만들거나 바꾸지 않습니다')
                rs = S.get('repos', {})
                if len(parts) == 1 or parts[1] in ('_all', '*'):
                    return 200, rs
                names = [x for x in rs if any(fnmatch.fnmatchcase(x, p) for p in parts[1].split(','))]
                if not names:
                    raise E(404, 'repository_missing_exception', '[%s] missing' % parts[1])
                return 200, {x: rs[x] for x in names}
            repo = parts[1]
            if len(parts) == 3:
                P('snapshot')
                if m != 'GET':
                    raise E(400, 'illegal_argument_exception', '[lab] 이 실습에서는 스냅샷을 새로 만들거나 지우지 않습니다')
                ss = snap_list(repo)
                pats = parts[2].split(',')
                if any(p in ('_all', '*') for p in pats):
                    pick = list(ss)
                else:
                    pick = []
                    for p in pats:
                        hit = [s for s in ss if fnmatch.fnmatchcase(s['snapshot'], p)]
                        if not hit and '*' not in p:
                            raise E(404, 'snapshot_missing_exception', '[%s:%s] is missing' % (repo, p))
                        pick += hit
                return 200, {"snapshots": [snap_obj(repo, s) for s in pick], "total": len(pick), "remaining": 0}
            if len(parts) == 4 and parts[3] == '_restore':
                P('restore')
                need('POST')
                return 200, restore(repo, parts[2], body, qs)
            if len(parts) == 4 and parts[3] == '_status':
                need('GET')
                s = snap_get(repo, parts[2])
                return 200, {"snapshots": [{"snapshot": s['snapshot'], "repository": repo, "uuid": s['uuid'], "state": "SUCCESS", "include_global_state": s.get('global', True)}]}
            raise E(400, 'illegal_argument_exception', 'no handler found for uri [%s] and method [%s]' % (path, m))
        if p0.startswith('_'):
            return None
        if len(parts) == 3 and parts[1] in ('_shrink', '_clone'):
            P('resize')
            need('POST', 'PUT')
            return 200, shrink(p0, parts[2], body, parts[1][1:])
        if len(parts) >= 2 and parts[1] == '_split':
            raise E(400, 'illegal_argument_exception', '[lab] 이 흉내 서버는 _split 을 지원하지 않습니다')
        return None


H = H4
'''

MARK = 'ThreadingHTTPServer.allow_reuse_address = True'
assert set1466.SERVER.count(MARK) == 1
SERVER = set1466.SERVER.replace(MARK, EXTO + '\n\n' + MARK)
START = set1456.START.replace(repr(set1456.ESOPS), repr(SERVER))
assert START != set1456.START

# setup 도우미: 샤드 여러 개짜리 문서 인덱스(노드 하나, replica 0)
MBUILD = r'''
def add_mindex(S, name, nsh, docs, settings=None, mappings=None, aliases=None, created=None):
    st = {'index.number_of_replicas': '0'}
    st.update(settings or {})
    ix = add_index(S, name, [['es-node-1'] for _ in range(nsh)], len(docs), avg=420, created=created, settings=st, mappings=mappings, aliases=aliases)
    ix['dstore'] = True
    ix['live'] = {did: {'src': src, 'seq': i, 'ver': 1} for i, (did, src) in enumerate(docs)}
    ix['seqc'] = len(docs)
    ix['snap'] = {k: v['src'] for k, v in ix['live'].items()}
    ix['vis'] = len(ix['snap'])
    ix['last_ref'] = NOW
    return ix
'''


def es_setup(code):
    prog = set1456.BUILD + set1466.DBUILD + MBUILD + "shutil.rmtree('/srv/es', ignore_errors=True); os.makedirs('/srv/es')\n" + code + START
    z = base64.b64encode(gzip.compress(prog.encode(), 9, mtime=0)).decode()
    return (f"rm -rf /tmp/*.txt /tmp/*.json /tmp/*.sh /tmp/*.ndjson /tmp/*.py /var/tmp/.lab_* /var/tmp/.es_ops.json; echo {z} | base64 -d | gunzip > /var/tmp/.lab_setup.py "
            "&& python3 /var/tmp/.lab_setup.py; rc=$?; rm -f /var/tmp/.lab_setup.py; exit $rc")


DOCS = [{"title": "Elasticsearch: Restore a snapshot", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/snapshots-restore-snapshot.html"},
        {"title": "Elasticsearch: Restore snapshot API (rename_pattern, include_aliases)", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/restore-snapshot-api.html"},
        {"title": "Elasticsearch: Aliases API (remove_index)", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/indices-aliases.html"},
        {"title": "Elasticsearch: Shrink index API", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/indices-shrink-index.html"},
        {"title": "Elasticsearch: Size your shards", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/size-your-shards.html"},
        {"title": "Elasticsearch: Reindex API (failures)", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/docs-reindex.html"},
        {"title": "Elasticsearch: Cluster update settings API", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/cluster-update-settings.html"}]

b = SetBuilder(1477, 'Elasticsearch 장애 손연습 4: 복원 충돌과 따라온 별칭, 사라진 별칭 뒤의 진짜 인덱스, shrink 로 샤드 줄이기, 실패한 reindex 정리, 남은 클러스터 설정',
               '사고 뒤 정리를 Elasticsearch 흉내 클러스터에 직접 합니다. 같은 이름 인덱스가 있어 실패하는 스냅샷 복원을 다른 이름으로 하나만 되살리기(따라오는 별칭 주의), '
               '별칭이 가리키던 인덱스가 지워진 뒤 앱이 만들어 버린 진짜 인덱스를 별칭으로 되돌리기, 작은 인덱스의 샤드를 shrink 로 줄이고 빈 인덱스 정리하기, '
               '매핑을 바꾸려다 실패한 reindex 가 남긴 것 치우기, persistent·transient 에 남은 옛 설정을 기준표대로 정리하기를 합니다.',
               'linux', 'Elasticsearch', 154, 127, '🧯', DOCS, 1477)
b.use_case = '복원·이관·정리 작업이 어설프게 끝나 쓰기가 막히거나 데이터가 엉뚱한 곳에 쌓일 때, 데이터를 잃지 않고 클러스터를 원래 모습으로 되돌릴 수 있어요.'

INTRO = ('이 실습 환경의 `127.0.0.1:9200` 은 Elasticsearch 8 흉내 서버입니다. 문서 내용·설정·별칭·샤드를 기억하고, 응답 꼴과 오류(type·reason·상태 코드)도 같습니다. '
         '본문을 보낼 때는 `-H \'Content-Type: application/json\'` 을 붙입니다. 복원·shrink 는 요청을 받는 즉시 끝납니다.')

CHK = r'''
def live(name):
    ix = state()['indices'].get(name)
    return {k: v['src'] for k, v in ix['live'].items()} if ix else None
def probe_write(alias, doc):
    import random
    did = 'probe-%d' % random.randint(10 ** 8, 10 ** 9)
    st, r = api('PUT', '/%s/_doc/%s?refresh=true' % (alias, did), doc)
    if st not in (200, 201):
        return None
    api('DELETE', '/%s/_doc/%s?refresh=true' % (r['_index'], did))
    return r['_index']
'''

# ---------- 1. 같은 이름 인덱스가 있어 실패하는 복원: 다른 이름으로 하나만, 별칭 없이
GEN_ORD = r'''
ST = ['paid', 'shipped', 'delivered', 'paid', 'shipped']
def order(rr, i):
    return ('o%05d' % i, {'order_id': 'o%05d' % i, 'customer': 'c%04d' % rr.randint(1, 900), 'amount': rr.randint(5, 400) * 100, 'status': rr.choice(ST),
                          'created': '2026-12-%02dT%02d:%02d:00Z' % (rr.randint(1, 15), rr.randint(0, 23), rr.randint(0, 59))})
'''

S1 = es_setup(GEN_ORD + r'''
import copy
S = new_state('shop-prod')
single(S)
OM = {'properties': {'order_id': {'type': 'keyword'}, 'customer': {'type': 'keyword'}, 'amount': {'type': 'long'}, 'status': {'type': 'keyword'}, 'created': {'type': 'date'}}}
CM = {'properties': {'customer': {'type': 'keyword'}, 'name': {'type': 'text'}, 'grade': {'type': 'keyword'}}}
n0 = r.randint(260, 320)
allo = [order(r, i + 1) for i in range(n0 + 60)]
cust = [('c%04d' % i, {'customer': 'c%04d' % i, 'name': 'Customer %d' % i, 'grade': r.choice(['bronze', 'silver', 'gold'])}) for i in range(1, 121)]
S['repos'] = {'nightly': {'type': 'fs', 'settings': {'location': '/mnt/es-backup/nightly', 'compress': 'true'}}}
ss = []
DAYc = 86400000
import calendar
for k, cnt in enumerate([n0 - 40, n0 - 20, n0]):
    t0 = calendar.timegm((2026, 12, 14 + k, 1, 30, 0)) * 1000 + r.randint(0, 9000)
    ss.append({'snapshot': 'nightly-2026.12.%02d' % (14 + k), 'uuid': uid(), 'start': t0, 'end': t0 + r.randint(40, 90) * 1000, 'global': True,
               'indices': {'orders-2026.12': {'settings': {'index.number_of_shards': '1', 'index.number_of_replicas': '0'}, 'mappings': OM, 'aliases': {'orders': {}},
                                              'docs': dict(copy.deepcopy(allo[:cnt]))},
                           'customers': {'settings': {'index.number_of_shards': '1', 'index.number_of_replicas': '0'}, 'mappings': CM, 'aliases': {}, 'docs': dict(cust)}}})
S['snaps'] = {'nightly': ss}
live_docs = copy.deepcopy(allo)
bad = r.sample(range(n0), r.randint(25, 40))
for i in bad:
    live_docs[i][1]['status'] = 'cancelled'
add_dindex(S, 'orders-2026.12', 'es-node-1', live_docs, mappings=OM, aliases={'orders': {}})
add_dindex(S, 'customers', 'es-node-1', cust, mappings=CM)
open('/srv/es/incident.txt', 'w').write('\n'.join([
    '12-16 10:20 정산 배치가 잘못된 조건으로 돌아 orders-2026.12 의 일부 주문 status 를 cancelled 로 바꿨다(배치는 멈춤).',
    '지금 인덱스에는 그 뒤에 들어온 새 주문도 있어서 통째로 되돌리지 않는다.',
    '결정: 사고 직전 스냅샷 nightly-2026.12.16 의 orders-2026.12 만 restored-orders-2026.12 라는 이름으로 옆에 되살려, 개발팀이 주문별로 비교해 고친다.',
    '주의: 앱은 별칭 orders 로 읽고 쓴다. 복원 중에도 앱이 멈추면 안 된다.',
]) + '\n')
lab('rs', {'snap': dict(allo[:n0]), 'live': dict(live_docs), 'cust': dict(cust)})
''')

C1a = es_check(CHK + r'''
w = lab('rs')
if live('restored-orders-2026.12') != w['snap']:
    sys.exit(1)
s = state()
if set(s['indices']) != {'orders-2026.12', 'customers', 'restored-orders-2026.12'}:
    sys.exit(1)
if live('orders-2026.12') != w['live'] or live('customers') != w['cust']:
    sys.exit(1)
''')
C1b = es_check(CHK + r'''
s = state()
if 'restored-orders-2026.12' not in s['indices']:
    sys.exit(1)
mem = sorted(n for n, ix in s['indices'].items() if 'orders' in ix['aliases'])
if mem != ['orders-2026.12']:
    sys.exit(1)
if probe_write('orders', {'order_id': 'probe', 'amount': 1, 'status': 'paid'}) != 'orders-2026.12':
    sys.exit(1)
''')

b.nt('같은 이름 인덱스가 있어 실패하는 복원을 다른 이름으로, 별칭 없이 하기',
     INTRO + '\n\n'
     '`/srv/es/incident.txt` 의 결정대로 스냅샷에서 주문 인덱스를 옆에 되살립니다. 스냅샷 저장소 이름은 `nightly` 입니다.\n\n'
     '1. 먼저 `nightly-2026.12.16` 을 그대로 복원해 보고, 어떤 오류가 나는지 읽습니다.\n'
     '2. `orders-2026.12` **하나만** `restored-orders-2026.12` 라는 이름으로 복원합니다. `customers` 와 클러스터 전체 상태는 건드리지 않습니다.\n'
     '3. 복원 뒤 앱이 쓰는 별칭 `orders` 로 문서를 하나 써 보세요. 별칭 `orders` 는 지금처럼 `orders-2026.12` 만 가리켜야 합니다.\n\n'
     '끝 상태: `restored-orders-2026.12` 에 스냅샷 시점의 주문이 그대로 있고, 지금 인덱스·`customers`·별칭은 복원 전과 같아야 합니다(다른 인덱스가 새로 생기면 안 됩니다).',
     '스냅샷 안의 정보는 `GET _snapshot/nightly/nightly-2026.12.16` 으로 봅니다. 복원 본문에는 `indices`, `rename_pattern`·`rename_replacement`(정규식, 잡은 부분은 `$1`), '
     '`include_global_state`, 그리고 스냅샷에 함께 든 **별칭**을 복원할지 정하는 옵션이 있습니다. 이미 별칭이 따라왔다면 `_aliases` 의 `remove` 로 뗄 수 있습니다.',
     "cat /srv/es/incident.txt\n"
     "curl -s '127.0.0.1:9200/_cat/snapshots/nightly?v'\n"
     "curl -s -X POST " + CT + " 127.0.0.1:9200/_snapshot/nightly/nightly-2026.12.16/_restore -d '{}'; echo\n"
     "curl -s -X POST " + CT + " '127.0.0.1:9200/_snapshot/nightly/nightly-2026.12.16/_restore?wait_for_completion=true' -d '{\"indices\": \"orders-2026.12\", "
     "\"rename_pattern\": \"(.+)\", \"rename_replacement\": \"restored-$1\", \"include_aliases\": false, \"include_global_state\": false}'; echo\n"
     "curl -s '127.0.0.1:9200/_cat/aliases/orders?v'; curl -s '127.0.0.1:9200/_cat/indices/*orders*?v&h=index,docs.count'\n\n"
     "# 열린 같은 이름 인덱스 위에는 복원할 수 없다(snapshot_restore_exception). 이름을 바꾸면 되지만 스냅샷에 든 별칭은 이름이 그대로 따라온다\n"
     "# 그러면 orders 가 두 인덱스를 가리켜 검색 결과가 겹치고 쓰기 대상이 없어 앱의 쓰기가 실패한다. include_aliases 를 false 로 준다",
     S1,
     [chk('restored-orders-2026.12 만 스냅샷 내용으로 새로 생겼고 나머지는 그대로다', C1a),
      chk('별칭 orders 는 지금 인덱스만 가리키고 쓰기가 된다', C1b)])

# ---------- 2. 별칭이 가리키던 인덱스가 지워진 뒤 생긴 진짜 인덱스를 별칭으로 되돌리기
S2 = es_setup(r'''
S = new_state('shop-prod')
single(S)
PM = {'properties': {'sku': {'type': 'keyword'}, 'name': TK, 'price': {'type': 'long'}, 'stock': {'type': 'integer'}, 'updated': {'type': 'date'}}}
CAT = ['Desk Lamp', 'Office Chair', 'Coffee Mug', 'Notebook', 'Backpack', 'Water Bottle', 'Monitor Stand', 'Cable Box', 'Plant Pot', 'Wall Clock']
def prod(i, day):
    return ('sku-%05d' % i, {'sku': 'sku-%05d' % i, 'name': r.choice(CAT) + ' ' + r.choice(['S', 'M', 'L', 'Pro', 'Mini']), 'price': r.randint(3, 250) * 100,
                             'stock': r.randint(0, 500), 'updated': '2026-12-%02dT%02d:%02d:00Z' % (day, r.randint(0, 23), r.randint(0, 59))})
base = [prod(i, r.randint(1, 15)) for i in range(1, r.randint(180, 220))]
import calendar
add_dindex(S, 'products-v2', 'es-node-1', base, mappings=PM, created=calendar.timegm((2026, 12, 15, 6, 12, 9)) * 1000)
stray = []
for k in range(r.randint(7, 11)):
    did = uid(20)
    p = prod(r.randint(30000, 39999), 16)[1]
    stray.append((did, p))
DYN = {'properties': {'sku': TK, 'name': TK, 'price': {'type': 'long'}, 'stock': {'type': 'long'}, 'updated': {'type': 'date'}}}
add_dindex(S, 'products', 'es-node-1', stray, mappings=DYN, created=calendar.timegm((2026, 12, 16, 1, 3, 40)) * 1000)
S['indices']['products']['settings']['index.number_of_replicas'] = '1'
open('/srv/es/app.log', 'w').write('\n'.join([
    '2026-12-16T01:00:02Z cleanup.sh: DELETE /products-v1 -> {"acknowledged":true}   # 이관이 끝났다고 보고 옛 인덱스 삭제',
    '2026-12-16T01:00:05Z api: GET /products/_search -> 404 index_not_found_exception',
    '2026-12-16T01:03:40Z admin: POST /products/_doc -> 201 (새 상품 등록)',
    '2026-12-16T01:03:41Z api: GET /products/_search -> 200 hits.total=1',
    '2026-12-16T09:12:10Z cs: "상품 목록에 새 상품 몇 개만 보이고 기존 상품이 다 사라졌어요"',
]) + '\n')
open('/srv/es/runbook.txt', 'w').write('이관 계획(12-15): products-v1 -> products-v2 reindex 완료, 그다음 별칭 products 를 products-v2 로 옮긴다(이 단계가 빠졌다).\n')
lab('al', {'base': dict(base), 'stray': dict(stray)})
''')

C2a = es_check(CHK + r'''
w = lab('al')
want = dict(w['base'])
want.update(w['stray'])
got = live('products-v2')
if got is None or set(got) != set(want):
    sys.exit(1)
for k, v in want.items():
    g = got[k]
    if any(g.get(f) != v.get(f) for f in ('sku', 'name', 'price', 'stock', 'updated')):
        sys.exit(1)
''')
C2b = es_check(CHK + r'''
s = state()
if 'products' in s['indices']:
    sys.exit(1)
mem = sorted(n for n, ix in s['indices'].items() if 'products' in ix['aliases'])
if mem != ['products-v2']:
    sys.exit(1)
if probe_write('products', {'sku': 'probe', 'name': 'probe item', 'price': 100, 'stock': 1}) != 'products-v2':
    sys.exit(1)
st, r = api('POST', '/products/_search', {'size': 0, 'query': {'match_all': {}}})
if st != 200 or r['hits']['total']['value'] != len(live('products-v2')):
    sys.exit(1)
''')

b.nt('별칭이 가리키던 인덱스가 지워진 뒤 생긴 진짜 인덱스를 별칭으로 되돌리기',
     INTRO + '\n\n'
     '상품 목록에서 기존 상품이 사라지고 새 상품 몇 개만 보인다는 문의가 왔습니다. 앱은 이름 `products` 로 읽고 씁니다. `/srv/es/app.log` 와 `/srv/es/runbook.txt` 를 보고, '
     '`_cat/indices`·`_cat/aliases` 로 지금 `products` 가 무엇인지 확인하세요.\n\n'
     '고칠 것:\n\n'
     '- 사고 뒤 `products` 로 들어온 새 상품을 **잃지 않고** `products-v2` 로 옮깁니다(문서 `_id` 그대로).\n'
     '- `products` 가 다시 `products-v2` 를 가리키는 **별칭**이 되게 합니다. 같은 이름의 인덱스는 남지 않아야 합니다.\n\n'
     '끝 상태: `products` 로 읽으면 기존 상품과 새 상품이 모두 보이고, `products` 로 쓰면 `products-v2` 에 들어가야 합니다.',
     '별칭이 없는 이름으로 문서를 쓰면 그 이름의 인덱스가 자동으로 생깁니다. 같은 이름의 인덱스가 있으면 그 이름으로 별칭을 만들 수 없는데, '
     '`POST _aliases` 의 `actions` 에 `remove_index` 와 `add` 를 함께 넣으면 인덱스 삭제와 별칭 추가가 한 번에(사이에 빈틈 없이) 일어납니다. 옮기기 전에 지우면 새 상품을 잃습니다.',
     "cat /srv/es/app.log /srv/es/runbook.txt\n"
     "curl -s '127.0.0.1:9200/_cat/indices/products*?v&h=index,docs.count,creation.date.string'; curl -s '127.0.0.1:9200/_cat/aliases/products?v'\n"
     "curl -s -X POST " + CT + " '127.0.0.1:9200/_reindex?refresh=true' -d '{\"source\": {\"index\": \"products\"}, \"dest\": {\"index\": \"products-v2\", \"op_type\": \"create\"}}'; echo\n"
     "curl -s -X POST " + CT + " 127.0.0.1:9200/_aliases -d '{\"actions\": [{\"remove_index\": {\"index\": \"products\"}}, {\"add\": {\"index\": \"products-v2\", \"alias\": \"products\"}}]}'; echo\n"
     "curl -s '127.0.0.1:9200/products/_count'; echo\n\n"
     "# 별칭이 가리키던 인덱스를 지우면 별칭도 함께 사라지고, 그 이름으로 온 쓰기가 같은 이름의 진짜 인덱스를 자동으로 만든다(동적 매핑으로)\n"
     "# 먼저 그 인덱스의 문서를 옮기고, remove_index 와 add 를 한 요청에 넣어 이름이 비는 순간 없이 별칭으로 바꾼다. op_type create 는 같은 _id 를 덮어쓰지 않는다",
     S2,
     [chk('사고 뒤 들어온 상품까지 products-v2 에 모두 있다', C2a),
      chk('products 는 products-v2 만 가리키는 별칭이고 쓰기도 그리로 간다', C2b)])

# ---------- 3. 작은 인덱스의 샤드를 shrink 로 줄이고 옛 이름은 별칭으로, 빈 인덱스 정리
S3 = es_setup(r'''
S = new_state('logs-prod')
single(S)
LM = {'properties': {'@timestamp': {'type': 'date'}, 'level': {'type': 'keyword'}, 'svc': {'type': 'keyword'}, 'msg': {'type': 'text'}}}
days = sorted(r.sample(range(20, 29), 4))
old = []
for d in days:
    name = 'app-logs-2026.11.%02d' % d
    n = r.randint(40, 90)
    docs = [('%s-%03d' % (d, i), {'@timestamp': '2026-11-%02dT%02d:%02d:00Z' % (d, r.randint(0, 23), r.randint(0, 59)), 'level': r.choice(['INFO', 'INFO', 'WARN', 'ERROR']),
                                  'svc': r.choice(['api', 'web', 'batch']), 'msg': r.choice(['request done', 'slow query', 'cache miss', 'retrying upstream'])}) for i in range(n)]
    add_mindex(S, name, r.choice([5, 6]), docs, mappings=LM)
    old.append(name)
add_mindex(S, 'app-logs-2026.12', 3, [('c%03d' % i, {'@timestamp': '2026-12-17T01:%02d:00Z' % (i % 60), 'level': 'INFO', 'svc': 'api', 'msg': 'request done'}) for i in range(30)], mappings=LM,
           aliases={'app-logs-write': {'is_write_index': True}})
empty = ['scratch-%s' % x for x in r.sample(['load-test', 'tmp-1', 'tmp-2', 'perf-a', 'perf-b', 'debug'], 4)]
for e in empty:
    add_mindex(S, e, r.choice([3, 5]), [])
add_mindex(S, 'scratch-reports', 3, [('rp%02d' % i, {'@timestamp': '2026-12-01T00:00:00Z', 'msg': 'monthly report %d' % i}) for i in range(r.randint(3, 8))])
open('/srv/es/ticket.txt', 'w').write('\n'.join([
    '노드 하나짜리 로그 클러스터에 작은 인덱스마다 샤드가 5~6개씩 있어 샤드 수가 너무 많다(검색이 느리고 힙을 많이 쓴다).',
    '1) 11월 일별 인덱스(app-logs-2026.11.*)는 더 쓰지 않는다. 각각 샤드 1개짜리 "원래이름-shrunk" 로 줄이고 원래 인덱스는 지운다.',
    '   대시보드가 원래 이름으로 찾으므로 원래 이름은 줄인 인덱스를 가리키는 별칭으로 남긴다.',
    '   줄인 인덱스는 나중에 보정 데이터를 넣을 수 있게 쓰기가 막혀 있으면 안 된다.',
    '2) 문서가 하나도 없는 scratch-* 인덱스는 지운다. 문서가 있는 것은 남긴다.',
    '3) app-logs-2026.12 는 지금 쓰는 인덱스라 건드리지 않는다.',
]) + '\n')
lab('sh', {'old': old, 'docs': {n: {k: v['src'] for k, v in S['indices'][n]['live'].items()} for n in old}, 'empty': empty,
           'keep': {k: v['src'] for k, v in S['indices']['scratch-reports']['live'].items()}, 'cur': len(S['indices']['app-logs-2026.12']['live'])})
''')

C3a = es_check(CHK + r'''
w = lab('sh')
s = state()
for n in w['old']:
    t = n + '-shrunk'
    ix = s['indices'].get(t)
    if not ix or n in s['indices']:
        sys.exit(1)
    if int(ix['settings'].get('index.number_of_shards', '1')) != 1 or live(t) != w['docs'][n]:
        sys.exit(1)
    if str(ix['settings'].get('index.blocks.write', 'false')).lower() == 'true' or str(ix['settings'].get('index.blocks.read_only', 'false')).lower() == 'true':
        sys.exit(1)
    if sorted(x for x, y in s['indices'].items() if n in y['aliases']) != [t]:
        sys.exit(1)
    st, r = api('GET', '/%s/_count' % n)
    if st != 200 or r['count'] != len(w['docs'][n]):
        sys.exit(1)
''')
C3b = es_check(CHK + r'''
w = lab('sh')
s = state()
if any(e in s['indices'] for e in w['empty']):
    sys.exit(1)
if live('scratch-reports') != w['keep']:
    sys.exit(1)
cur = s['indices'].get('app-logs-2026.12')
if not cur or len(cur['live']) != w['cur'] or int(cur['settings'].get('index.number_of_shards')) != 3 or not cur['aliases'].get('app-logs-write', {}).get('is_write_index'):
    sys.exit(1)
''')

b.nt('작은 인덱스의 샤드를 shrink 로 줄이고 옛 이름은 별칭으로 남기기',
     INTRO + '\n\n'
     '`/srv/es/ticket.txt` 의 정리 요청을 그대로 해 주세요. `_cat/indices?v&h=index,pri,docs.count` 와 `_cat/shards` 로 지금 모습을 먼저 봅니다.\n\n'
     '요약:\n\n'
     '1. `app-logs-2026.11.*` 각각을 샤드 1개짜리 `<원래이름>-shrunk` 로 줄이고, 원래 인덱스는 지운 뒤 원래 이름을 줄인 인덱스의 별칭으로 남깁니다. 줄인 인덱스는 쓰기가 막혀 있으면 안 됩니다.\n'
     '2. 문서가 없는 `scratch-*` 만 지웁니다.\n'
     '3. `app-logs-2026.12` 는 건드리지 않습니다.\n\n'
     '이 클러스터는 와일드카드로 인덱스를 지우지 못하게 되어 있습니다(`action.destructive_requires_name`).',
     'shrink(`POST 원본/_shrink/대상`)는 원본에 쓰기 블록(`index.blocks.write`)이 있어야 하고, 대상 샤드 수는 원본 샤드 수의 약수여야 합니다. '
     '대상 인덱스는 원본의 설정을 물려받으니, 요청 `settings` 에서 물려받지 않을 설정은 `null` 로 지웁니다. 지우기와 별칭 걸기는 `_aliases` 의 `remove_index` 와 `add` 를 한 요청에 넣으면 됩니다.',
     "cat /srv/es/ticket.txt; curl -s '127.0.0.1:9200/_cat/indices?v&h=index,pri,docs.count&s=index'\n"
     "for n in $(curl -s '127.0.0.1:9200/_cat/indices/app-logs-2026.11.*?h=index'); do\n"
     "  curl -s -X PUT " + CT + " 127.0.0.1:9200/$n/_settings -d '{\"index.blocks.write\": true}'; echo\n"
     "  curl -s -X POST " + CT + " 127.0.0.1:9200/$n/_shrink/$n-shrunk -d '{\"settings\": {\"index.number_of_shards\": 1, \"index.blocks.write\": null}}'; echo\n"
     "  curl -s -X POST " + CT + " 127.0.0.1:9200/_aliases -d \"{\\\"actions\\\": [{\\\"remove_index\\\": {\\\"index\\\": \\\"$n\\\"}}, {\\\"add\\\": {\\\"index\\\": \\\"$n-shrunk\\\", \\\"alias\\\": \\\"$n\\\"}}]}\"; echo\n"
     "done\n"
     "for e in $(curl -s '127.0.0.1:9200/_cat/indices/scratch-*?h=index,docs.count' | awk '$2 == 0 {print $1}'); do curl -s -X DELETE 127.0.0.1:9200/$e; echo; done\n"
     "curl -s '127.0.0.1:9200/_cat/indices?v&h=index,pri,docs.count&s=index'; curl -s '127.0.0.1:9200/_cat/aliases?v'\n\n"
     "# 샤드마다 힙·파일 핸들·검색 스레드를 쓰므로 문서가 적은 인덱스를 샤드 여러 개로 두면 낭비다. shrink 는 다시 색인하지 않고 세그먼트를 묶어 줄인다\n"
     "# 대상은 원본 설정(index.blocks.write 포함)을 물려받는다. null 로 지우지 않으면 줄인 인덱스도 쓰기가 막힌 채 남는다",
     S3,
     [chk('11월 일별 인덱스가 샤드 1개로 줄었고 옛 이름은 별칭으로 남았다', C3a),
      chk('빈 scratch 인덱스만 지웠고 지금 쓰는 인덱스는 그대로다', C3b)])

# ---------- 4. 매핑을 바꾸려다 실패한 reindex 뒤 정리
S4 = es_setup(r'''
S = new_state('shop-prod')
single(S)
N = r.randint(1300, 1500)
BADV = ['3개', 'two', '1 box', 'N/A', '2.5kg', '-', 'x2', 'ten']
nbad = r.randint(14, 22)
badi = set(r.sample(range(N), nbad))
while not any(i < 1000 for i in badi) or not any(i >= 1000 for i in badi) or sum(1 for i in badi if i < 1000) < 4:
    badi = set(r.sample(range(N), nbad))
docs = []
for i in range(N):
    did = 'ord-%06d' % (100000 + i)
    q = r.choice(BADV) if i in badi else str(r.randint(1, 9))
    docs.append((did, {'order_id': did, 'sku': 'sku-%04d' % r.randint(1, 3000), 'qty': q, 'price': r.randint(5, 300) * 100}))
V1 = {'properties': {'order_id': {'type': 'keyword'}, 'sku': {'type': 'keyword'}, 'qty': {'type': 'keyword'}, 'price': {'type': 'long'}}}
V2 = {'dynamic': 'strict', 'properties': {'order_id': {'type': 'keyword'}, 'sku': {'type': 'keyword'}, 'qty': {'type': 'integer'}, 'price': {'type': 'long'}}}
add_dindex(S, 'orders-v1', 'es-node-1', docs, mappings=V1, settings={'index.blocks.write': 'true'}, aliases={'orders': {}})
first = docs[:1000]
okd = [(k, dict(v, qty=int(v['qty']))) for k, v in first if v['qty'].isdigit()]
add_dindex(S, 'orders-v2', 'es-node-1', okd, mappings=V2, settings={'index.refresh_interval': '-1'})
fails = []
for k, v in first:
    if not v['qty'].isdigit():
        fails.append({"index": "orders-v2", "id": k, "cause": {"type": "document_parsing_exception",
                      "reason": "[1:%d] failed to parse field [qty] of type [integer] in document with id '%s'. Preview of field's value: '%s'" % (40 + len(k), k, v['qty']),
                      "caused_by": {"type": "number_format_exception", "reason": 'For input string: "%s"' % v['qty']}}, "status": 400})
out = {"took": r.randint(900, 2400), "timed_out": False, "total": N, "updated": 0, "created": len(okd), "deleted": 0, "batches": 1, "version_conflicts": 0, "noops": 0,
       "retries": {"bulk": 0, "search": 0}, "throttled_millis": 0, "requests_per_second": -1.0, "throttled_until_millis": 0, "failures": fails}
json.dump(out, open('/srv/es/reindex_out.json', 'w'), indent=2, ensure_ascii=False)
open('/srv/es/handover.txt', 'w').write('\n'.join([
    '어젯밤 qty 를 keyword 에서 integer 로 바꾸려고 이관을 시작했다.',
    '  1) 이관 중 새 주문이 빠지지 않게 orders-v1 에 쓰기 블록을 걸었다',
    '  2) orders-v2 를 새 매핑(strict, qty integer)으로 만들고 refresh 를 껐다',
    '  3) POST _reindex {"source":{"index":"orders-v1"},"dest":{"index":"orders-v2"}} -> 결과는 reindex_out.json',
    '결과가 이상해서 거기서 멈추고 퇴근했다. 아침부터 주문 저장이 403 으로 실패한다는 알림이 온다.',
    '오늘은 이관을 미루고 서비스를 원래대로 돌린다. qty 가 숫자가 아닌 주문은 개발팀이 고치기로 했다.',
]) + '\n')
lab('ri', {'v1': dict(docs), 'bad': sorted(docs[i][0] for i in badi)})
''')

C4a = es_check(CHK + r'''
w = lab('ri')
s = state()
ix = s['indices'].get('orders-v1')
if not ix or str(ix['settings'].get('index.blocks.write', 'false')).lower() == 'true':
    sys.exit(1)
if sorted(n for n, x in s['indices'].items() if 'orders' in x['aliases']) != ['orders-v1']:
    sys.exit(1)
if probe_write('orders', {'order_id': 'probe', 'sku': 'sku-0000', 'qty': '1', 'price': 100}) != 'orders-v1':
    sys.exit(1)
cur = live('orders-v1')
if any(cur.get(k) != v for k, v in w['v1'].items()):
    sys.exit(1)
''')
C4b = es_check(CHK + r'''
if 'orders-v2' in state()['indices']:
    sys.exit(1)
''')
C4c = es_check(CHK + r'''
w = lab('ri')
try:
    got = [x.strip() for x in open('/tmp/bad_ids.txt').read().split('\n') if x.strip()]
except Exception:
    sys.exit(1)
if len(got) != len(set(got)) or sorted(got) != w['bad']:
    sys.exit(1)
''')

b.nt('매핑을 바꾸려다 실패한 reindex 뒤 정리하기',
     INTRO + '\n\n'
     '어젯밤 작업자의 인수인계 메모가 `/srv/es/handover.txt`, 멈춘 reindex 의 응답이 `/srv/es/reindex_out.json` 에 있습니다. 오늘은 이관을 미루고 서비스를 원래대로 돌립니다.\n\n'
     '1. 앱이 별칭 `orders` 로 주문을 다시 저장할 수 있게 합니다(`orders-v1` 에 있던 문서는 그대로 둡니다).\n'
     '2. 반쯤 채워진 `orders-v2` 를 지워, 누가 실수로 별칭을 옮기지 않게 합니다.\n'
     '3. 다음 이관을 위해 `orders-v1` 에서 `qty` 가 정수로 읽히지 않는 주문의 `_id` 를 **모두** 한 줄에 하나씩 `/tmp/bad_ids.txt` 에 적습니다.\n\n'
     '`reindex_out.json` 의 `failures` 만 보고 3번을 끝내지 마세요. 응답의 `total`·`created`·`batches` 를 함께 읽어 보세요.',
     'reindex 는 묶음(기본 1000건)으로 읽어 넣다가 한 묶음에 실패가 있으면 거기서 멈춥니다. 그래서 `failures` 에는 첫 묶음의 실패만 있습니다. `orders-v1` 의 문서는 `_search?size=` 로 한 번에 받을 수 있습니다(문서 수가 `index.max_result_window` 10000 보다 적습니다). `_id` 와 `qty` 만 뽑아 한 줄에 놓고, `qty` 가 숫자뿐인 줄을 `grep -v` 로 빼면 남는 것이 답입니다. 쓰기 블록은 `null` 로 지웁니다.',
     "cat /srv/es/handover.txt; python3 -c 'import json; r=json.load(open(\"/srv/es/reindex_out.json\")); print(r[\"total\"], r[\"created\"], r[\"batches\"], len(r[\"failures\"]))'\n"
     "curl -s -X PUT " + CT + " 127.0.0.1:9200/orders-v1/_settings -d '{\"index.blocks.write\": null}'; echo\n"
     "curl -s -X DELETE 127.0.0.1:9200/orders-v2; echo\n"
     "curl -s " + CT + " '127.0.0.1:9200/orders-v1/_search?size=5000&_source=qty' -d '{\"query\": {\"match_all\": {}}}' | python3 -c '\n"
     "import json, sys, re\n"
     "for h in json.load(sys.stdin)[\"hits\"][\"hits\"]:\n"
     "    if not re.fullmatch(r\"[+-]?[0-9]+\", str(h[\"_source\"].get(\"qty\", \"\")).strip()):\n"
     "        print(h[\"_id\"])\n"
     "' > /tmp/bad_ids.txt\n"
     "wc -l < /tmp/bad_ids.txt; curl -s -X POST " + CT + " 127.0.0.1:9200/orders/_doc -d '{\"order_id\": \"test\", \"sku\": \"sku-0001\", \"qty\": \"1\", \"price\": 100}'; echo\n\n"
     "# reindex 는 실패가 난 묶음에서 멈추므로 failures 는 첫 1000건 안의 것뿐이다. total 과 created 를 보면 아직 읽지도 않은 문서가 남은 것을 알 수 있다\n"
     "# 이관용 쓰기 블록은 이관이 멈추면 서비스 장애가 된다. 블록을 풀고 반쯤 찬 대상은 지워서 별칭이 그리로 옮겨지는 사고를 막는다",
     S4,
     [chk('orders 로 다시 쓸 수 있고 orders-v1 문서는 그대로다', C4a),
      chk('반쯤 찬 orders-v2 를 지웠다', C4b),
      chk('qty 가 정수가 아닌 주문 _id 를 모두 적었다', C4c)])

# ---------- 5. persistent·transient 에 남은 옛 설정을 기준표대로 정리
S5 = es_setup(r'''
S = new_state('search-prod')
ns = ['es-data-1', 'es-data-2', 'es-data-3']
for i, n in enumerate(ns):
    add_node(S, n, '10.0.4.%d' % (11 + i), 500, r.randint(80, 160))
for k, nm in enumerate(['articles-v3', 'users-v2', 'events-2026.12']):
    add_index(S, nm, spread(ns, r.choice([1, 2, 3]), 1, k), r.randint(100000, 900000), avg=700)
ix = add_index(S, 'sessions-2026.12', [[r.choice(ns), None]], r.randint(50000, 90000))
for c in ix['copies']:
    if not c['p']:
        c['un'] = {'reason': 'NODE_LEFT', 'at': iso(NOW - 26 * 3600000), 'details': 'node_left [es-data-4]'}
base = {'indices.recovery.max_bytes_per_sec': r.choice(['100mb', '160mb', '200mb']),
        'cluster.routing.allocation.disk.watermark.low': r.choice(['87%', '88%']),
        'cluster.max_shards_per_node': r.choice(['1200', '1500'])}
S['persistent'] = {'indices.recovery.max_bytes_per_sec': base['indices.recovery.max_bytes_per_sec'],
                   'cluster.routing.allocation.disk.watermark.low': base['cluster.routing.allocation.disk.watermark.low'],
                   'cluster.routing.allocation.enable': 'primaries', 'cluster.routing.allocation.exclude._name': 'es-data-4'}
S['transient'] = {'cluster.routing.rebalance.enable': 'none', 'cluster.routing.allocation.node_concurrent_recoveries': str(r.choice([6, 8])),
                  'cluster.routing.allocation.disk.watermark.low': '80%', 'cluster.max_shards_per_node': base['cluster.max_shards_per_node']}
open('/srv/es/baseline.txt', 'w').write('\n'.join([
    '# 검색 클러스터 운영 기준 설정 (2026-12 개정)',
    '# 아래 값만 persistent 에 둔다. 나머지는 모두 기본값으로 둔다. transient 는 쓰지 않는다(8.x 에서 권장되지 않음).',
    'indices.recovery.max_bytes_per_sec = %s' % base['indices.recovery.max_bytes_per_sec'],
    'cluster.routing.allocation.disk.watermark.low = %s' % base['cluster.routing.allocation.disk.watermark.low'],
    'cluster.max_shards_per_node = %s' % base['cluster.max_shards_per_node'],
]) + '\n')
open('/srv/es/history.txt', 'w').write('\n'.join([
    '11-03 노드 교체: es-data-4 를 빼려고 allocation.exclude._name 을 걸었다(교체 끝, es-data-4 는 폐기)',
    '11-20 롤링 재시작: allocation.enable=primaries, rebalance 끔',
    '12-02 디스크 경보: watermark.low 를 transient 로 잠깐 낮춤, 복구 빠르게 하려고 동시 복구 수를 올림',
    '12-10 샤드 한도 경보: max_shards_per_node 를 올림',
]) + '\n')
lab('cs', {'base': base})
''')

C5a = es_check(CHK + r'''
w = lab('cs')
if state()['persistent'] != w['base']:
    sys.exit(1)
''')
C5b = es_check(CHK + r'''
s = state()
if s['transient'] != {}:
    sys.exit(1)
st, r = api('GET', '/_cluster/settings?flat_settings=true')
if st != 200 or r['transient'] != {}:
    sys.exit(1)
''')

b.nt('persistent·transient 에 남은 옛 설정을 기준표대로 정리하기',
     INTRO + '\n\n'
     '이 클러스터는 지난 몇 달 동안 장애 대응을 하며 클러스터 설정을 여러 번 바꿨고, 되돌리지 않은 것이 남아 있습니다(`/srv/es/history.txt`). '
     '그 탓에 클러스터가 yellow 에서 돌아오지 않습니다. 운영 기준은 `/srv/es/baseline.txt` 입니다.\n\n'
     '`GET _cluster/settings?flat_settings=true` 로 두 층(persistent, transient)을 모두 보고, 끝 상태가 다음과 같게 정리하세요.\n\n'
     '- persistent 에는 기준표의 설정이 기준표의 값으로 **딱 그것만** 있다.\n'
     '- transient 에는 아무것도 없다.\n\n'
     '같은 설정이 두 층에 있으면 transient 가 이기므로, 지금 실제로 쓰이는 값이 기준표와 다를 수 있습니다.',
     '설정을 지우려면 그 설정이 **있는 층**에 `null` 을 보냅니다(다른 층에 보내면 아무 일도 없습니다). 한 요청에 `persistent` 와 `transient` 를 함께 보낼 수 있고, '
     '한 층 안에서 여러 설정을 한꺼번에 바꿀 수 있습니다. 기준표의 값이 transient 에만 있다면 persistent 로 옮겨야 합니다.',
     "cat /srv/es/baseline.txt /srv/es/history.txt\n"
     "curl -s '127.0.0.1:9200/_cluster/settings?flat_settings=true&pretty'\n"
     "curl -s -X PUT " + CT + " 127.0.0.1:9200/_cluster/settings -d \"{\n"
     "  \\\"persistent\\\": {\\\"cluster.routing.allocation.enable\\\": null, \\\"cluster.routing.allocation.exclude._name\\\": null,\n"
     "                 \\\"cluster.max_shards_per_node\\\": \\\"$(awk -F' = ' '/max_shards_per_node/ {print $2}' /srv/es/baseline.txt)\\\"},\n"
     "  \\\"transient\\\": {\\\"cluster.routing.rebalance.enable\\\": null, \\\"cluster.routing.allocation.node_concurrent_recoveries\\\": null,\n"
     "                \\\"cluster.routing.allocation.disk.watermark.low\\\": null, \\\"cluster.max_shards_per_node\\\": null}}\"; echo\n"
     "curl -s '127.0.0.1:9200/_cluster/settings?flat_settings=true&pretty'; curl -s '127.0.0.1:9200/_cluster/health?filter_path=status'; echo\n\n"
     "# transient 는 클러스터 전체를 재시작하면 사라지고 같은 키의 persistent 를 가린다. 그래서 지금 값과 재시작 뒤 값이 달라지는 함정이 생긴다\n"
     "# null 은 그 층의 값만 지운다. 기준값이 transient 에만 있으면 persistent 에 먼저 적고 transient 를 지워야 재시작 뒤에도 남는다",
     S5,
     [chk('persistent 가 기준표와 똑같다', C5a),
      chk('transient 가 비어 있다', C5b)])

b.fill('shrink 할 수 있는 샤드 수 고르기',
       '샤드 12개인 인덱스 `metrics-2026.11` 을 shrink 로 줄이려 합니다. 보기 가운데 대상 인덱스의 샤드 수로 쓸 수 있는 값은 무엇일까요?',
       'shrink 는 원본 샤드 여러 개를 대상 샤드 하나로 그대로 묶습니다.',
       '{"settings": {"index.number_of_shards": {0}}}',
       ['4', '5', '8', '24'], [0],
       '대상 샤드 수는 원본 샤드 수의 약수여야 합니다(12 → 1, 2, 3, 4, 6). 원본 샤드 3개씩이 대상 샤드 하나가 되는 4 는 되고, 5·8 은 나누어떨어지지 않아 '
       '`the number of source shards [12] must be a multiple of [5]` 처럼 거절됩니다. 24 처럼 늘리는 것은 shrink 가 아니라 split 이고, split 도 배수만 됩니다.')

b.choice('transient 와 persistent 에 같은 설정이 있을 때 전체 재시작 뒤의 값',
         '`cluster.routing.allocation.enable` 이 persistent 에 `primaries`, transient 에 `none` 으로 들어 있습니다. 이 상태에서 **클러스터 전체를 재시작**하면 이 설정은 어떤 값으로 동작할까요?',
         '두 층이 재시작을 어떻게 견디는지 떠올려 보세요.',
         ['primaries — transient 는 전체 재시작 때 사라지고 persistent 값이 남는다',
          'none — 마지막으로 바꾼 transient 값이 재시작 뒤에도 그대로 쓰인다',
          'all — 전체 재시작을 하면 두 층의 설정이 모두 기본값으로 돌아간다',
          'none — 같은 키가 두 층에 있으면 더 엄격한 쪽 값이 늘 이긴다'], 0,
         '살아 있는 동안은 transient 가 같은 키의 persistent 를 가려 `none` 으로 동작하지만, transient 는 클러스터 상태에 저장되지 않아 전체 재시작 때 사라집니다. '
         '그러면 가려져 있던 persistent 의 `primaries` 가 드러나 replica 가 할당되지 않습니다. 그래서 8.x 문서는 transient 를 쓰지 말라고 권하고, '
         '정리할 때는 두 층을 모두 확인합니다(5번 실습). persistent 는 재시작해도 남고, "더 엄격한 값" 같은 규칙은 없습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    3: EX + '''cat /srv/es/ticket.txt
curl -s '127.0.0.1:9200/_cat/indices?v&h=index,pri,docs.count&s=index'

# 11월 인덱스마다 같은 일을 한다. 쓰기를 막고, 샤드 1개로 줄이고, 원래 이름을 별칭으로 바꾼다
# blocks.write 를 null 로 주지 않으면 줄인 인덱스도 쓰기가 막힌다
for n in app-logs-2026.11.22 app-logs-2026.11.23 app-logs-2026.11.25 app-logs-2026.11.27; do
  curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/$n/_settings -d '{"index.blocks.write": true}'
  curl -s -X POST -H 'Content-Type: application/json' 127.0.0.1:9200/$n/_shrink/$n-shrunk -d '{"settings": {"index.number_of_shards": 1, "index.blocks.write": null}}'
  curl -s -X POST -H 'Content-Type: application/json' 127.0.0.1:9200/_aliases -d "{\\"actions\\": [{\\"remove_index\\": {\\"index\\": \\"$n\\"}}, {\\"add\\": {\\"index\\": \\"$n-shrunk\\", \\"alias\\": \\"$n\\"}}]}"
  echo
done

# 문서가 0 인 scratch 인덱스만 이름을 이어 지운다
curl -s -X DELETE 127.0.0.1:9200/scratch-debug,scratch-perf-a,scratch-perf-b,scratch-tmp-1; echo
curl -s '127.0.0.1:9200/_cat/indices?v&h=index,pri,docs.count&s=index'
curl -s '127.0.0.1:9200/_cat/aliases?v'

# 샤드마다 힙·파일 핸들·검색 스레드를 쓰므로 문서가 적은 인덱스를 샤드 여러 개로 두면 낭비다. shrink 는 다시 색인하지 않고 세그먼트를 묶어 줄인다
# 대상은 원본 설정(index.blocks.write 포함)을 물려받는다. null 로 지우지 않으면 줄인 인덱스도 쓰기가 막힌 채 남는다''',
    4: '''cat /srv/es/handover.txt

# total 보다 created 가 훨씬 적다. 첫 묶음에서 멈춰 뒤쪽 문서는 읽지도 않았다
grep -E '"(total|created|batches)"' /srv/es/reindex_out.json

# 쓰기 블록을 풀고, 반쯤 찬 orders-v2 를 지운다
curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/orders-v1/_settings -d '{"index.blocks.write": null}'; echo
curl -s -X DELETE 127.0.0.1:9200/orders-v2; echo

# 문서를 모두 받아 "ID qty" 를 한 줄로 붙이고, qty 가 숫자뿐인 줄을 뺀다
curl -s '127.0.0.1:9200/orders-v1/_search?size=5000' | grep -oE '"_id":"[^"]*"|"qty":"[^"]*"' | paste - - > /tmp/qty.txt
grep -vE '"qty":"[0-9]+"' /tmp/qty.txt

# 나온 줄에서 ID 만 적는다
grep -vE '"qty":"[0-9]+"' /tmp/qty.txt | cut -d'"' -f4 > /tmp/bad_ids.txt

# 앱이 쓰는 이름으로 저장되는지 본다
curl -s -X POST -H 'Content-Type: application/json' 127.0.0.1:9200/orders/_doc -d '{"order_id": "test", "sku": "sku-0001", "qty": "1", "price": 100}'; echo

# reindex 는 실패가 난 묶음에서 멈추므로 failures 는 첫 1000건 안의 것뿐이다. total 과 created 를 보면 아직 읽지도 않은 문서가 남은 것을 알 수 있다
# 이관용 쓰기 블록은 이관이 멈추면 서비스 장애가 된다. 블록을 풀고 반쯤 찬 대상은 지워서 별칭이 그리로 옮겨지는 사고를 막는다''',
    5: EX + '''cat /srv/es/baseline.txt /srv/es/history.txt
curl -s '127.0.0.1:9200/_cluster/settings?flat_settings=true&pretty'

# 기준표에 없는 것은 null 로 지운다. max_shards_per_node 는 transient 에만 있으니 persistent 에 옮겨 적는다
curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/_cluster/settings -d '{
  "persistent": {
    "cluster.routing.allocation.enable": null,
    "cluster.routing.allocation.exclude._name": null,
    "cluster.max_shards_per_node": "1500"},
  "transient": {
    "cluster.routing.rebalance.enable": null,
    "cluster.routing.allocation.node_concurrent_recoveries": null,
    "cluster.routing.allocation.disk.watermark.low": null,
    "cluster.max_shards_per_node": null}}'; echo

curl -s '127.0.0.1:9200/_cluster/settings?flat_settings=true&pretty'
curl -s '127.0.0.1:9200/_cluster/health?pretty' | grep status

# transient 는 클러스터 전체를 재시작하면 사라지고 같은 키의 persistent 를 가린다. 그래서 지금 값과 재시작 뒤 값이 달라지는 함정이 생긴다
# null 은 그 층의 값만 지운다. 기준값이 transient 에만 있으면 persistent 에 먼저 적고 transient 를 지워야 재시작 뒤에도 남는다''',
})

if __name__ == '__main__':
    preview(b)
