import sys, os, base64, gzip; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
import set1456, set1466
from set1456 import es_check, CT
# 세트 1487: Elasticsearch 단원 153(운영) 실습 — 운영 손연습 4. 1457 뒤에 둔다.
# 근거: 운영 단원 153 은 71·76(퀴즈), 1019·1115·1211(출력·설정 파일 읽기), 1457·1467(흉내 클러스터 손연습) 이라 실습 비율이 49% 다.
#   ILM·인덱스 템플릿·스냅샷 저장소·SLM 은 71(ILM 개념 퀴즈), 1019(ILM ERROR·보관 기간을 파일에서 읽기), 1211(저장소 등록 요청·템플릿 우선순위를
#   파일로 고르기·복원 본문 쓰기)에서 "파일을 읽고 적는" 방식으로만 다뤘고, 클러스터에 직접 걸어 보고 결과를 보는 손연습은 없다.
# 샌드박스 linux: Elasticsearch 는 없다. 흉내 서버는 set1466.py 의 SERVER(set1456 ESOPS + 1466 문서 저장소 확장)를 그대로 쓰고, 이 원본 안에서
#   한 겹 더 감싼다(EXT7, 1477 과 같은 방식): ILM(정책 PUT/GET/DELETE·검증(단계별 허용 동작, 단계 순서, min_age 단위), _ilm/explain·retry·remove,
#   점검 주기 indices.lifecycle.poll_interval 마다 도는 rollover·delete, 자동 재시도, origination_date·롤오버 시각 기준 나이),
#   조합형 인덱스 템플릿(_index_template·_component_template, 같은 우선순위 겹침 거부, _simulate_index), 스냅샷 저장소(path.repo 밖 위치 거부,
#   상대 경로), 스냅샷 만들기(indices 와일드카드·제외·별칭, include_global_state, 날짜 수식 이름), SLM(cron 검증, 이름 날짜 수식, 보존, _execute),
#   _nodes/settings. 공유 파일과 1456·1457·1466·1467·1477 원본은 고치지 않았다. 응답 꼴은 ES 8.15 를 따른다(공백 없는 JSON).
#   채점은 /_lab/state(흉내 전용)의 정책·템플릿·인덱스 설정·별칭·스냅샷과 흉내의 템플릿 해석(template_for)으로 결과 상태를 본다.
# 비교한 세트: 71(ILM 단계·rollover·정책과 템플릿 차이 퀴즈), 1019:1·2·5(ILM ERROR 인덱스 찾기·보관 기간 바꾸기·min_age 기준, 파일),
#   1211:1·2·3·4·7·8(저장소 등록 요청 고치기·스냅샷 고르기·다른 이름 복원 본문·템플릿 가리기·복원 순서·스냅샷 정리, 파일), 1457:1·4·7(reindex 와 별칭 전환,
#   수동 조건부 롤오버, is_write_index 없는 롤오버), 1456:1(미할당 explain), 1477:1(스냅샷 복원 실행). 겹치지 않는 각도:
#   (1) rollover_alias 가 빠져 ERROR 로 멈춘 ILM 을 인덱스와 템플릿 둘 다 고쳐 실제 롤오버까지(템플릿만 놓치면 다음 인덱스가 또 멈춤),
#   (2) 넓은 템플릿이 더 높은 우선순위로 팀 템플릿을 가려 잘못된 보관 정책이 붙은 인덱스(같은 우선순위 거부 함정)와 이미 만들어진 인덱스 고치기,
#   (3) 다른 클러스터에서 옮겨 온 인덱스의 ILM 나이를 origination_date 로 바로잡아 보관 기간대로 지워지게(이름 형식이 달라 parse 는 거부),
#   (4) path.repo 안에 저장소를 등록하고 업무 인덱스만(별칭 포함, 전역 상태 제외) 업그레이드 전 스냅샷 찍기,
#   (5) 한국 시간 새벽 백업을 UTC cron 으로 적은 SLM 정책과 보존 규칙, 한 번 실행해 확인, (6) 초안의 오류(max_size, 단위 없는 min_age)를 고쳐
#   ILM 정책·템플릿·첫 인덱스(쓰기 별칭)를 처음부터 걸기. 스냅샷 복원은 1477 에, reindex·별칭 전환은 1457 에 있어 넣지 않았다.

# ======================================================================= 흉내 서버 확장(1466 SERVER 의 서버 시작 앞에 넣는다)
EXT7 = r'''
# ---------------------------------------------------------------- 1487 확장: ILM·조합형 템플릿·스냅샷 저장소·스냅샷·SLM·_nodes
_ptime0 = ptime
def ptime(v, what):
    # 실제 ES TimeValue 처럼 단위 없는 "0" 은 받는다("30" 같은 다른 숫자는 여전히 단위가 없다고 거부)
    if str(v).strip() == '0': return 0
    return _ptime0(v, what)
CDEF['indices.lifecycle.poll_interval'] = '10m'
IDYN.update({'index.lifecycle.name', 'index.lifecycle.rollover_alias', 'index.lifecycle.origination_date', 'index.lifecycle.parse_origination_date',
             'index.lifecycle.indexing_complete', 'index.priority'})
PARAMS['ilm'] = {'master_timeout', 'timeout', 'only_errors', 'only_managed'}
PARAMS['itemplate'] = {'create', 'master_timeout', 'cause', 'flat_settings', 'include_defaults', 'local'}
PARAMS['repo'] = {'master_timeout', 'timeout', 'verify', 'local'}
PARAMS['snapshot'] = {'master_timeout', 'wait_for_completion', 'verbose', 'ignore_unavailable', 'index_details', 'include_repository', 'sort', 'size', 'order',
                      'from_sort_value', 'after', 'offset', 'slm_policy_filter'}
PARAMS['slm'] = {'master_timeout', 'timeout'}
PARAMS['nodes'] = {'flat_settings', 'timeout'}
PHASES = ['hot', 'warm', 'cold', 'frozen', 'delete']
PACTS = {'hot': ['set_priority', 'unfollow', 'rollover', 'readonly', 'downsample', 'shrink', 'forcemerge', 'searchable_snapshot'],
         'warm': ['set_priority', 'unfollow', 'readonly', 'downsample', 'allocate', 'migrate', 'shrink', 'forcemerge'],
         'cold': ['set_priority', 'unfollow', 'readonly', 'downsample', 'searchable_snapshot', 'allocate', 'migrate', 'freeze'],
         'frozen': ['unfollow', 'searchable_snapshot'],
         'delete': ['wait_for_snapshot', 'delete']}
ALL_ACTS = {'set_priority', 'unfollow', 'rollover', 'readonly', 'downsample', 'shrink', 'forcemerge', 'searchable_snapshot', 'allocate', 'migrate', 'freeze',
            'wait_for_snapshot', 'delete'}
STEP = {'rollover': 'check-rollover-ready', 'delete': 'wait-for-shard-history-leases', 'forcemerge': 'forcemerge', 'set_priority': 'set_priority', 'readonly': 'readonly'}


def lab_only(what):
    raise E(400, 'illegal_argument_exception', '[lab] 이 흉내 서버는 %s 를 지원하지 않습니다' % what)


def vtime(v, phase):
    try:
        return ptime(v, 'min_age')
    except E:
        raise E(400, 'x_content_parse_exception', '[1:1] [phase] failed to parse field [min_age]',
                caused_by={"type": "illegal_argument_exception", "reason": "failed to parse setting [min_age] with value [%s] as a time value: unit is missing or unrecognized" % v})


def vpolicy(name, body):
    if not isinstance(body, dict) or 'policy' not in body:
        k = sorted(body)[0] if isinstance(body, dict) and body else None
        if k:
            raise E(400, 'x_content_parse_exception', '[1:2] [put_lifecycle_request] unknown field [%s]' % k)
        raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: policy is missing;')
    for k in body:
        if k != 'policy':
            raise E(400, 'x_content_parse_exception', '[1:2] [put_lifecycle_request] unknown field [%s]' % k)
    pol = body['policy']
    if not isinstance(pol, dict):
        raise E(400, 'x_content_parse_exception', '[1:11] [put_lifecycle_request] failed to parse field [policy]')
    for k in pol:
        if k not in ('phases', '_meta'):
            raise E(400, 'x_content_parse_exception', '[1:13] [lifecycle_policy] unknown field [%s]' % k)
    phs = pol.get('phases')
    if not isinstance(phs, dict):
        raise E(400, 'x_content_parse_exception', '[1:13] [lifecycle_policy] failed to parse field [phases]')
    out = {}
    for ph, spec in phs.items():
        if ph not in PHASES:
            raise E(400, 'illegal_argument_exception', 'Timeseries lifecycle does not support phase [%s]' % ph)
        if not isinstance(spec, dict):
            raise E(400, 'x_content_parse_exception', '[1:24] [phases] failed to parse field [%s]' % ph)
        for k in spec:
            if k not in ('min_age', 'actions'):
                raise E(400, 'x_content_parse_exception', '[1:24] [phase] unknown field [%s]' % k)
        ma = spec.get('min_age', '0ms')
        vtime(str(ma), ph)
        acts = spec.get('actions', {})
        if not isinstance(acts, dict):
            raise E(400, 'x_content_parse_exception', '[1:24] [phase] failed to parse field [actions]')
        for a, av in acts.items():
            if a not in ALL_ACTS:
                raise E(400, 'x_content_parse_exception', '[1:40] [phase] failed to parse field [actions]',
                        caused_by={"type": "named_object_not_found_exception", "reason": "[1:40] unknown field [%s]" % a})
            if a not in PACTS[ph]:
                raise E(400, 'illegal_argument_exception', 'invalid action [%s] defined in phase [%s]' % (a, ph))
            av = av if isinstance(av, dict) else {}
            if a == 'rollover':
                if not av:
                    raise E(400, 'illegal_argument_exception', 'At least one rollover condition must be set.')
                for k, v in av.items():
                    if k not in RCOND:
                        raise E(400, 'x_content_parse_exception', '[1:60] [rollover] unknown field [%s]' % k)
                    kind = k.split('_', 1)[1]
                    if kind == 'age':
                        ptime(v, k)
                    elif kind in ('docs', 'primary_shard_docs'):
                        try:
                            int(v)
                        except (TypeError, ValueError):
                            raise E(400, 'x_content_parse_exception', '[1:60] [rollover] failed to parse field [%s]' % k)
                    else:
                        pbytes(v, k)
                if not any(k.startswith('max_') for k in av):
                    raise E(400, 'illegal_argument_exception', 'At least one max_* rollover condition must be set.')
            elif a == 'forcemerge':
                for k in av:
                    if k not in ('max_num_segments', 'index_codec'):
                        raise E(400, 'x_content_parse_exception', '[1:60] [forcemerge] unknown field [%s]' % k)
                try:
                    if int(av.get('max_num_segments', 0)) <= 0:
                        raise ValueError
                except (TypeError, ValueError):
                    raise E(400, 'illegal_argument_exception', '[max_num_segments] must be a positive integer')
            elif a == 'set_priority':
                for k in av:
                    if k != 'priority':
                        raise E(400, 'x_content_parse_exception', '[1:60] [set_priority] unknown field [%s]' % k)
            elif a == 'delete':
                for k in av:
                    if k != 'delete_searchable_snapshot':
                        raise E(400, 'x_content_parse_exception', '[1:60] [delete] unknown field [%s]' % k)
            elif a == 'readonly' and av:
                raise E(400, 'x_content_parse_exception', '[1:60] [readonly] unknown field [%s]' % sorted(av)[0])
        if ph == 'hot' and 'rollover' not in acts:
            need_ro = [a for a in ('forcemerge', 'shrink', 'searchable_snapshot', 'downsample') if a in acts]
            if need_ro:
                raise E(400, 'illegal_argument_exception', 'the [%s] action(s) may not be used in the [hot] phase without an accompanying [rollover] action' % ','.join(need_ro))
        out[ph] = {'min_age': str(ma), 'actions': acts}
    order = [p for p in PHASES if p in out]
    for i in range(len(order) - 1):
        a, b_ = order[i], order[i + 1]
        if ptime(out[b_]['min_age'], 'min_age') < ptime(out[a]['min_age'], 'min_age'):
            raise E(400, 'illegal_argument_exception',
                    'Your policy is configured to run the %s phase (min_age: %s) before the %s phase (min_age: %s). You should change the phase timing so that the '
                    'phases will execute in the order of %s.' % (b_, out[b_]['min_age'], a, out[a]['min_age'], ', '.join(order[:-1]) + ', then ' + order[-1]))
    res = {'phases': out}
    if '_meta' in pol:
        res['_meta'] = pol['_meta']
    return res


def ilm_lifedate(ix):
    o = ix['settings'].get('index.lifecycle.origination_date')
    if o not in (None, ''):
        return int(o)
    if ix.get('rolled'):
        return ix['rolled']
    return ix['created']


def ilm_set(st, phase, action, step, pdef=None):
    t = now()
    if st.get('phase') != phase:
        st['pt'] = t
        st['pdef'] = pdef
    if st.get('action') != action or st.get('phase') != phase:
        st['at'] = t
    st['phase'], st['action'], st['step'], st['stt'] = phase, action, step, t


def ilm_fail(st, step, typ, reason):
    st['fail'] = step
    st['step'] = 'ERROR'
    st['stt'] = now()
    st['info'] = {'type': typ, 'reason': reason}
    return 'error'


def next_act(st, after=None):
    pdef = st.get('pdef') or {}
    acts = [a for a in PACTS.get(st['phase'], []) if a in (pdef.get('actions') or {})]
    if after is not None:
        acts = acts[acts.index(after) + 1:] if after in acts else []
    return acts[0] if acts else None


def ilm_act(name, ix, st, light):
    act = st['action']
    spec = ((st.get('pdef') or {}).get('actions') or {}).get(act) or {}
    if act == 'rollover':
        if truthy(ix['settings'].get('index.lifecycle.indexing_complete')):
            return 'done'
        if light:
            return 'wait'
        alias = ix['settings'].get('index.lifecycle.rollover_alias')
        if not alias:
            return ilm_fail(st, 'check-rollover-ready', 'illegal_argument_exception',
                            'setting [index.lifecycle.rollover_alias] for index [%s] is empty or not defined' % name)
        if alias not in ix['aliases']:
            return ilm_fail(st, 'check-rollover-ready', 'illegal_argument_exception',
                            'index.lifecycle.rollover_alias [%s] does not point to index [%s]' % (alias, name))
        f = ix['aliases'][alias].get('is_write_index')
        if f is False or (f is not True and len(alias_members(alias)) > 1):
            return ilm_fail(st, 'check-rollover-ready', 'illegal_argument_exception', 'index [%s] is not the write index for alias [%s]' % (name, alias))
        cond = dict(spec)
        if not any(k in cond for k in ('min_docs', 'min_primary_shard_docs')):
            cond['min_docs'] = 1
        try:
            r = rollover(alias, None, {'conditions': cond}, {})
        except E as e:
            return ilm_fail(st, 'attempt-rollover', e.typ, e.reason)
        if not r['rolled_over']:
            return 'wait'
        if name in S['indices']:
            ix['settings']['index.lifecycle.indexing_complete'] = 'true'
            ix['rolled'] = now()
        S['hist'].append({'type': 'ilm_rollover', 'index': name, 'new': r['new_index'], 't': now()})
        return 'done'
    if act == 'delete':
        if light:
            return 'wait'
        had = bool(ix['aliases'])
        del S['indices'][name]
        S['hist'].append({'type': 'delete', 'indices': [name], 'ilm': True, 't': now()})
        if had:
            S['hist'].append({'type': 'aliases', 't': now(), 'state': alias_state()})
        return 'gone'
    if act == 'set_priority':
        p = spec.get('priority')
        if p is None:
            ix['settings'].pop('index.priority', None)
        else:
            ix['settings']['index.priority'] = str(p)
        return 'done'
    if act == 'readonly':
        ix['settings']['index.blocks.write'] = 'true'
        return 'done'
    if act == 'forcemerge':
        if light:
            return 'wait'
        ix['sdel'] = [0] * nshards(ix)
        ix['merges'] = ix.get('merges', 0) + 1
        return 'done'
    return 'done'


def ilm_run(name, light=False):
    ix = S['indices'].get(name)
    if ix is None:
        return
    pol = ix['settings'].get('index.lifecycle.name')
    if not pol:
        ix.pop('ilm', None)
        return
    st = ix.setdefault('ilm', {})
    P = S.setdefault('ilm', {}).get(pol)
    if P is None:
        return
    if not st.get('phase'):
        ilm_set(st, 'new', 'complete', 'complete')
        st['retries'] = 0
    st['policy'] = pol
    if st['step'] == 'ERROR':
        if light:
            return
        st['retries'] = st.get('retries', 0) + 1
        st['step'] = st['fail']
        st['info'] = None
    for _ in range(30):
        if st['phase'] != 'new' and st['action'] != 'complete':
            r = ilm_act(name, ix, st, light)
            if r in ('gone', 'wait', 'error'):
                return
            nx = next_act(st, st['action'])
            ilm_set(st, st['phase'], nx or 'complete', STEP.get(nx, nx) if nx else 'complete', st.get('pdef'))
            st['fail'], st['info'] = None, None
            continue
        phs = P['policy']['phases']
        after = PHASES.index(st['phase']) + 1 if st['phase'] in PHASES else 0
        cand = [p for p in PHASES[after:] if p in phs]
        if not cand:
            return
        nx = cand[0]
        if now() - ilm_lifedate(ix) < ptime(phs[nx].get('min_age', '0ms'), 'min_age'):
            return
        pdef = json.loads(json.dumps(phs[nx]))
        st['pver'], st['pmod'] = P['version'], P['modified']
        ilm_set(st, nx, 'complete', 'complete', pdef)
        a = next_act(st)
        if a:
            ilm_set(st, nx, a, STEP.get(a, a), pdef)


_ilm_busy = [False]


def ilm_tick():
    if _ilm_busy[0]:
        return
    _ilm_busy[0] = True
    try:
        t = now()
        iv = ptime(cset('indices.lifecycle.poll_interval'), 'indices.lifecycle.poll_interval')
        full = t - S.get('ilm_last', 0) >= iv
        if full:
            S['ilm_last'] = t
        for name in sorted(S['indices']):
            ix = S['indices'].get(name)
            if ix is None or not ix['settings'].get('index.lifecycle.name'):
                if ix is not None:
                    ix.pop('ilm', None)
                continue
            st = ix.get('ilm') or {}
            if full:
                ilm_run(name)
            elif not st.get('phase') or st.get('policy') != ix['settings'].get('index.lifecycle.name'):
                ilm_run(name, light=True)
    finally:
        _ilm_busy[0] = False


_o7tick = tick


def tick():
    _o7tick()
    ilm_tick()


def explain_obj(name, ix):
    pol = ix['settings'].get('index.lifecycle.name')
    if not pol:
        return {"index": name, "managed": False}
    o = {"index": name, "managed": True, "index_creation_date_millis": ix['created'], "time_since_index_creation": ftime(now() - ix['created']), "policy": pol}
    if pol not in S.get('ilm', {}):
        o['step_info'] = {"type": "illegal_argument_exception", "reason": "policy [%s] does not exist" % pol}
        return o
    ld = ilm_lifedate(ix)
    o['lifecycle_date_millis'] = ld
    o['age'] = ftime(max(0, now() - ld))
    st = ix.get('ilm') or {}
    if st.get('phase'):
        o.update({"phase": st['phase'], "phase_time_millis": st['pt'], "action": st['action'], "action_time_millis": st['at'], "step": st['step'], "step_time_millis": st['stt']})
        if st['step'] == 'ERROR':
            o.update({"failed_step": st['fail'], "is_auto_retryable_error": True, "failed_step_retry_count": st.get('retries', 0), "step_info": st['info']})
        if st.get('pdef') is not None:
            o['phase_execution'] = {"policy": pol, "phase_definition": st['pdef'], "version": st.get('pver', 1), "modified_date_in_millis": st.get('pmod', 0)}
    return o


def policy_out(name):
    P = S['ilm'][name]
    use = [n for n, ix in sorted(S['indices'].items()) if ix['settings'].get('index.lifecycle.name') == name]
    tps = [n for n, tp in sorted(S['templates'].items()) if norm_isettings(tmerged(tp)['template'].get('settings', {})).get('index.lifecycle.name') == name]
    return {"version": P['version'], "modified_date": iso(P['modified']), "policy": P['policy'],
            "in_use_by": {"indices": use, "data_streams": [], "composable_templates": tps}}


# ---------------------------------------------------------------- 조합형 템플릿
TKEYS = ('index_patterns', 'template', 'composed_of', 'priority', 'version', '_meta', 'data_stream', 'allow_auto_create', 'ignore_missing_component_templates', 'deprecated')


def vtemplate_body(t, where):
    if t is None:
        return {}
    if not isinstance(t, dict):
        raise E(400, 'x_content_parse_exception', '[1:2] [%s] failed to parse field [template]' % where)
    for k in t:
        if k not in ('settings', 'mappings', 'aliases', 'lifecycle'):
            raise E(400, 'x_content_parse_exception', '[1:15] [template] unknown field [%s]' % k)
    if 'lifecycle' in t:
        lab_only('데이터 스트림 lifecycle')
    out = {}
    if 'settings' in t:
        st = norm_isettings(t['settings'] or {})
        for k, v in st.items():
            if k not in IDYN and k not in ISTATIC and not IFILTER.match(k):
                raise E(400, 'illegal_argument_exception', 'unknown setting [%s] please check that any required plugins are installed, or check the breaking changes documentation for removed settings' % k)
        out['settings'] = {k: v for k, v in st.items() if v is not None}
    if 'mappings' in t:
        out['mappings'] = merge_mapping({'properties': {}}, t['mappings'] or {}, '_template')
    if 'aliases' in t:
        out['aliases'] = {a: dict(s or {}) for a, s in (t['aliases'] or {}).items()}
    return out


def overlap(p, q):
    return fnmatch.fnmatchcase(p.replace('*', 'x'), q) or fnmatch.fnmatchcase(q.replace('*', 'x'), p)


def put_itemplate(name, body, qs):
    if not isinstance(body, dict):
        raise E(400, 'x_content_parse_exception', '[1:1] [index_template] failed to parse')
    for k in body:
        if k not in TKEYS:
            raise E(400, 'x_content_parse_exception', '[1:2] [index_template] unknown field [%s]' % k)
    if 'data_stream' in body:
        lab_only('data_stream 템플릿')
    if qs.get('create', ['false'])[0] in ('', 'true') and name in S['templates']:
        raise E(400, 'illegal_argument_exception', 'index template [%s] already exists' % name)
    pats = body.get('index_patterns')
    if isinstance(pats, str):
        pats = [pats]
    if not pats:
        raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: index patterns are missing;')
    pri = body.get('priority')
    if pri is not None:
        try:
            pri = int(pri)
        except (TypeError, ValueError):
            raise E(400, 'x_content_parse_exception', '[1:2] [index_template] failed to parse field [priority]')
        if pri < 0:
            raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: index template priority must be >= 0;')
    comp = body.get('composed_of') or []
    miss = [c for c in comp if c not in S['ctemplates']]
    if miss:
        raise E(400, 'invalid_index_template_exception', 'index_template [%s] invalid, cause [index template [%s] specifies component templates %s that do not exist]' % (name, name, '[' + ', '.join(miss) + ']'))
    tb = vtemplate_body(body.get('template'), 'index_template')
    same = []
    for on, ot in sorted(S['templates'].items()):
        if on == name:
            continue
        if (ot.get('priority') or 0) == (pri or 0) and any(overlap(p, q) for p in pats for q in ot['index_patterns']):
            same.append((on, ot))
    if same:
        raise E(400, 'illegal_argument_exception',
                'index template [%s] has index patterns %s matching patterns from existing templates [%s] with patterns (%s) that have the same priority [%d], '
                'multiple index templates may not match during index creation, please use a different priority'
                % (name, '[' + ', '.join(pats) + ']', ','.join(n for n, _ in same), ','.join('%s => [%s]' % (n, ', '.join(t['index_patterns'])) for n, t in same), pri or 0))
    rec = {'index_patterns': list(pats), 'template': tb, 'composed_of': list(comp)}
    for k in ('priority', 'version', '_meta', 'allow_auto_create'):
        if k in body:
            rec[k] = pri if k == 'priority' else body[k]
    S['templates'][name] = rec
    S['hist'].append({'type': 'itemplate', 'name': name, 't': now()})
    return {"acknowledged": True}


def tmerged(tp):
    st, mp, al = {}, {'properties': {}}, {}
    for c in tp.get('composed_of', []):
        ct = (S['ctemplates'].get(c) or {}).get('template', {})
        st.update(ct.get('settings', {}))
        if 'mappings' in ct:
            mp = merge_mapping(mp, ct['mappings'], '_template')
        al.update(ct.get('aliases', {}))
    t = tp.get('template', {})
    st.update(t.get('settings', {}))
    if 'mappings' in t:
        mp = merge_mapping(mp, t['mappings'], '_template')
    al.update(t.get('aliases', {}))
    return {'priority': tp.get('priority', 0), 'template': {'settings': st, 'mappings': mp, 'aliases': al}}


def match_templates(name):
    return sorted([(tn, tp) for tn, tp in S['templates'].items() if any(fnmatch.fnmatchcase(name, p) for p in tp['index_patterns'])],
                  key=lambda x: (-(x[1].get('priority') or 0), x[0]))


def template_for(name):
    m = match_templates(name)
    return tmerged(m[0][1]) if m else None


def tpl_out(tp):
    o = {'index_patterns': tp['index_patterns']}
    t = {}
    if 'settings' in tp['template']:
        t['settings'] = nest(tp['template']['settings']) if tp['template']['settings'] else {}
    for k in ('mappings', 'aliases'):
        if k in tp['template']:
            t[k] = tp['template'][k]
    if t:
        o['template'] = t
    o['composed_of'] = tp.get('composed_of', [])
    for k in ('priority', 'version', '_meta', 'allow_auto_create'):
        if k in tp:
            o[k] = tp[k]
    return o


# ---------------------------------------------------------------- 스냅샷 저장소·스냅샷
SNAME_BAD = re.compile(r'[\s,"*\\<|>/?#]')


def datemath(name):
    if not (name.startswith('<') and name.endswith('>')):
        return name
    inner = name[1:-1]
    t = time.gmtime(now() / 1000)

    def rep(mo):
        unit, fmt = mo.group(1), mo.group(3)
        if unit not in (None, '/d', '/M', '/y'):
            lab_only('이 날짜 수식(%s)' % mo.group(0))
        f = fmt or 'yyyy.MM.dd'
        if re.search(r'[^yMd.\-_]', f):
            lab_only('이 날짜 형식(%s)' % f)
        return f.replace('yyyy', '%04d' % t.tm_year).replace('MM', '%02d' % t.tm_mon).replace('dd', '%02d' % t.tm_mday)
    out = re.sub(r'\{now(/[a-zA-Z])?(\{([^{}|]+)\})?\}', rep, inner)
    if '{' in out or '}' in out:
        lab_only('이 날짜 수식(%s)' % name)
    return out


def check_sname(repo, name):
    if not name:
        raise E(400, 'invalid_snapshot_name_exception', '[%s:] Invalid snapshot name [], cannot be empty' % repo)
    if name != name.lower():
        raise E(400, 'invalid_snapshot_name_exception', '[%s:%s] Invalid snapshot name [%s], must be lowercase' % (repo, name, name))
    if SNAME_BAD.search(name) or name.startswith('_'):
        raise E(400, 'invalid_snapshot_name_exception', '[%s:%s] Invalid snapshot name [%s], must not contain the following characters [ , \", *, \\, <, |, >, /, ?, #] and must not start with \'_\'' % (repo, name, name))


def repo_loc(name, loc):
    roots = S.get('path_repo', [])
    if not roots:
        raise E(500, 'repository_exception', '[%s] location [%s] doesn\'t match any of the locations specified by path.repo because this setting is empty' % (name, loc))
    p = os.path.normpath(loc if loc.startswith('/') else os.path.join(roots[0], loc))
    for r_ in roots:
        if p == r_ or p.startswith(r_.rstrip('/') + '/'):
            return p
    raise E(500, 'repository_exception', '[%s] location [%s] doesn\'t match any of the locations specified by path.repo' % (name, loc))


def put_repo(name, body):
    if not isinstance(body, dict) or 'type' not in body:
        raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: type is missing;')
    for k in body:
        if k not in ('type', 'settings'):
            raise E(400, 'illegal_argument_exception', 'Unknown parameter %s' % k)
    typ = body['type']
    if typ != 'fs':
        if typ in ('s3', 'gcs', 'azure', 'url', 'hdfs', 'source'):
            lab_only('저장소 type [%s](이 클러스터는 공유 폴더 fs 저장소만 씁니다)' % typ)
        raise E(500, 'repository_exception', '[%s] repository type [%s] does not exist' % (name, typ))
    st = {k: sval(v) for k, v in flat(body.get('settings') or {}).items()}
    if 'location' not in st:
        raise E(500, 'repository_exception', '[%s] missing location' % name)
    res = repo_loc(name, st['location'])
    S['repos'][name] = {'type': 'fs', 'settings': st, '_resolved': res}
    S['snaps'].setdefault(name, [])
    S['hist'].append({'type': 'repo', 'name': name, 't': now()})
    return {"acknowledged": True}


def snap_list(repo):
    if repo not in S['repos']:
        raise E(404, 'repository_missing_exception', '[%s] missing' % repo)
    return S['snaps'].setdefault(repo, [])


def resolve_snap_indices(spec, ignore_unav):
    pats = spec if isinstance(spec, list) else [x.strip() for x in str(spec).split(',')]
    pats = [x for x in pats if x] or ['*']
    out = []
    for p in pats:
        if p.startswith('-'):
            out = [x for x in out if not fnmatch.fnmatchcase(x, p[1:])]
            continue
        if p in ('_all', '*'):
            hit = sorted(S['indices'])
        elif '*' in p:
            hit = [n for n in sorted(S['indices']) if fnmatch.fnmatchcase(n, p)]
        elif p in S['indices']:
            hit = [p]
        elif alias_members(p):
            hit = alias_members(p)
        elif ignore_unav:
            hit = []
        else:
            raise E(404, 'index_not_found_exception', 'no such index [%s]' % p, index=p, **{"resource.type": "index_or_alias", "resource.id": p, "index_uuid": "_na_"})
        out += [x for x in hit if x not in out]
    return out


def snap_obj(repo, s):
    tot = sum(nshards(S['indices'][x]) if x in S['indices'] else 1 for x in s['indices'])
    o = {"snapshot": s['snapshot'], "uuid": s['uuid'], "repository": repo, "version_id": 8150099, "version": "8.15.0", "indices": sorted(s['indices']),
         "data_streams": [], "include_global_state": s['global'], "state": "SUCCESS", "start_time": iso(s['start']), "start_time_in_millis": s['start'],
         "end_time": iso(s['end']), "end_time_in_millis": s['end'], "duration_in_millis": s['end'] - s['start'], "failures": [],
         "shards": {"total": tot, "failed": 0, "successful": tot}, "feature_states": []}
    if s.get('metadata') is not None:
        o['metadata'] = s['metadata']
    return o


def make_snapshot(repo, name, body, by_policy=None):
    ss = snap_list(repo)
    check_sname(repo, name)
    if any(x['snapshot'] == name for x in ss):
        raise E(400, 'invalid_snapshot_name_exception', '[%s:%s] Invalid snapshot name [%s], snapshot with the same name already exists' % (repo, name, name))
    body = body if isinstance(body, dict) else {}
    for k in body:
        if k not in ('indices', 'ignore_unavailable', 'include_global_state', 'partial', 'metadata', 'feature_states', 'expand_wildcards'):
            raise E(400, 'illegal_argument_exception', 'Unknown parameter %s' % k)
    names = resolve_snap_indices(body.get('indices', '*'), str(body.get('ignore_unavailable', 'false')).lower() == 'true')
    md = body.get('metadata')
    if by_policy:
        md = dict(md or {})
        md['policy'] = by_policy
    t0 = now()
    rec = {'snapshot': name, 'uuid': uid(), 'indices': names, 'global': str(body.get('include_global_state', 'true')).lower() != 'false',
           'start': t0, 'end': t0 + 1000 + 37 * len(names), 'metadata': md, 'policy': by_policy}
    ss.append(rec)
    S['hist'].append({'type': 'snapshot', 'repo': repo, 'snapshot': name, 't': t0})
    return rec


def cat_snapshots(qs, repo):
    cols = {'id': 's', 'repository': 's', 'status': 's', 'start_epoch': 'num', 'start_time': 's', 'end_epoch': 'num', 'end_time': 's', 'duration': 's',
            'indices': 'num', 'successful_shards': 'num', 'failed_shards': 'num', 'total_shards': 'num', 'reason': 's'}
    rows = []
    for rn in ([repo] if repo else sorted(S['repos'])):
        for s in snap_list(rn):
            o = snap_obj(rn, s)
            rows.append({'id': s['snapshot'], 'repository': rn, 'status': 'SUCCESS', 'start_epoch': s['start'] // 1000, 'start_time': time.strftime('%H:%M:%S', time.gmtime(s['start'] / 1000)),
                         'end_epoch': s['end'] // 1000, 'end_time': time.strftime('%H:%M:%S', time.gmtime(s['end'] / 1000)), 'duration': ftime(s['end'] - s['start']),
                         'indices': len(s['indices']), 'successful_shards': o['shards']['successful'], 'failed_shards': 0, 'total_shards': o['shards']['total']})
    return cat_table(cols, rows, qs, ['id', 'repository', 'status', 'start_epoch', 'start_time', 'end_epoch', 'end_time', 'duration', 'indices', 'successful_shards', 'failed_shards', 'total_shards'])


# ---------------------------------------------------------------- SLM
CRON_F = re.compile(r'^[0-9A-Z*?/,\-LW#]+$')


def vcron(s):
    if not isinstance(s, str) or not s.strip():
        raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: invalid schedule [%s]: must not be empty;' % (s or ''))
    if re.match(r'^\d+(ms|s|m|h|d)$', s.strip()):
        lab_only('간격(%s) 일정. cron 식으로 적어 주세요' % s)
    f = s.split()
    if len(f) < 6:
        raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: invalid schedule: Unexpected end of expression.;')
    if len(f) > 7 or not all(CRON_F.match(x.upper()) for x in f):
        raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: invalid schedule: Illegal characters for this position: \'%s\';' % s)
    if f[3] != '?' and f[5] != '?':
        raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: invalid schedule: Support for specifying both a day-of-week AND a day-of-month parameter is not implemented.;')
    return f


def next_cron(f):
    try:
        sec, mi, hr = int(f[0]), int(f[1]), int(f[2])
    except ValueError:
        return None
    if f[3] not in ('*', '?') or f[4] != '*' or f[5] not in ('*', '?'):
        return None
    t = now() // 1000
    day = t - t % 86400
    for d in (0, 1):
        x = day + d * 86400 + hr * 3600 + mi * 60 + sec
        if x > t:
            return x * 1000
    return None


def put_slm(pid, body):
    if not isinstance(body, dict):
        raise E(400, 'x_content_parse_exception', '[1:1] [snapshot_lifecycle_policy] failed to parse')
    for k in body:
        if k not in ('schedule', 'name', 'repository', 'config', 'retention'):
            raise E(400, 'x_content_parse_exception', '[1:2] [snapshot_lifecycle_policy] unknown field [%s]' % k)
    for k in ('schedule', 'name', 'repository'):
        if k not in body:
            raise E(400, 'x_content_parse_exception', '[1:2] Required [%s]' % k)
    vcron(body['schedule'])
    nm = str(body['name'])
    check_sname(body['repository'], datemath(nm) if nm.startswith('<') else nm)
    if body['repository'] not in S['repos']:
        raise E(400, 'illegal_argument_exception', 'no such repository [%s]' % body['repository'])
    cfg = body.get('config') or {}
    for k in cfg:
        if k not in ('indices', 'ignore_unavailable', 'include_global_state', 'partial', 'metadata', 'feature_states', 'expand_wildcards'):
            raise E(400, 'illegal_argument_exception', 'Unknown parameter %s' % k)
    ret = body.get('retention') or {}
    for k in ret:
        if k not in ('expire_after', 'min_count', 'max_count'):
            raise E(400, 'x_content_parse_exception', '[1:2] [snapshot_retention] unknown field [%s]' % k)
    if 'expire_after' in ret:
        ptime(ret['expire_after'], 'expire_after')
    for k in ('min_count', 'max_count'):
        if k in ret:
            try:
                if int(ret[k]) < 1:
                    raise ValueError
            except (TypeError, ValueError):
                raise E(400, 'illegal_argument_exception', '%s count must be greater than 0' % ('minimum' if k == 'min_count' else 'maximum'))
    if 'min_count' in ret and 'max_count' in ret and int(ret['min_count']) > int(ret['max_count']):
        raise E(400, 'illegal_argument_exception', 'minimum snapshot count %s cannot be larger than maximum snapshot count %s' % (ret['min_count'], ret['max_count']))
    old = S['slm'].get(pid)
    S['slm'][pid] = {'version': (old['version'] + 1) if old else 1, 'modified': now(), 'policy': dict(body), 'taken': (old or {}).get('taken', 0),
                     'last': (old or {}).get('last')}
    S['hist'].append({'type': 'slm', 'id': pid, 't': now()})
    return {"acknowledged": True}


def slm_out(pid):
    P = S['slm'][pid]
    o = {"version": P['version'], "modified_date_millis": P['modified'], "policy": dict(P['policy'], name=P['policy']['name'])}
    if P.get('last'):
        o['last_success'] = P['last']
    nx = next_cron(P['policy']['schedule'].split())
    if nx:
        o['next_execution_millis'] = nx
    o['stats'] = {"policy": pid, "snapshots_taken": P['taken'], "snapshots_failed": 0, "snapshots_deleted": 0, "snapshot_deletion_failures": 0}
    return o


def nodes_out(settings):
    out = {}
    for n in sorted(S['nodes']):
        x = S['nodes'][n]
        o = {"name": n, "transport_address": x['ip'] + ':9300', "host": x['ip'], "ip": x['ip'], "version": "8.15.0", "build_flavor": "default", "build_type": "docker",
             "roles": ["data", "ingest", "master"], "attributes": x.get('attr', {})}
        o['settings'] = {"cluster": {"name": S['cluster']}, "node": {"name": n}, "path": {"home": "/usr/share/elasticsearch", "logs": "/var/log/elasticsearch",
                                                                                         "data": ["/var/lib/elasticsearch"], "repo": list(S.get('path_repo', []))},
                         "network": {"host": x['ip']}}
        out[x['id']] = o
    return {"_nodes": {"total": len(out), "successful": len(out), "failed": 0}, "cluster_name": S['cluster'], "nodes": out}


H7O = H


class H7(H7O):
    def route_locked(self, parts, qs, raw, body, path, m, P, need, nd):
        for k in ('ilm', 'ctemplates', 'repos', 'snaps', 'slm'):
            S.setdefault(k, {})
        r = self.route_7(parts, qs, raw, body, path, m, P, need, nd)
        if r is not None:
            return r
        return H7O.route_locked(self, parts, qs, raw, body, path, m, P, need, nd)

    def route_7(self, parts, qs, raw, body, path, m, P, need, nd):
        if not parts:
            return None
        p0 = parts[0]
        nohandler = E(400, 'illegal_argument_exception', 'no handler found for uri [%s] and method [%s]' % (path, m))
        if p0 == '_ilm':
            P('ilm')
            if parts[1:2] == ['status']:
                need('GET')
                return 200, {"operation_mode": "RUNNING"}
            if parts[1:2] == ['move']:
                lab_only('_ilm/move')
            if parts[1:2] != ['policy']:
                raise nohandler
            if len(parts) == 2:
                need('GET')
                return 200, {n: policy_out(n) for n in sorted(S['ilm'])}
            pn = parts[2]
            if m == 'GET':
                names = [n for n in sorted(S['ilm']) if any(fnmatch.fnmatchcase(n, p) for p in pn.split(','))]
                if not names:
                    raise E(404, 'resource_not_found_exception', 'Lifecycle policy not found: %s' % pn)
                return 200, {n: policy_out(n) for n in names}
            if m == 'PUT':
                check_name(pn)
                pol = vpolicy(pn, body)
                old = S['ilm'].get(pn)
                S['ilm'][pn] = {'version': (old['version'] + 1) if old else 1, 'modified': now(), 'policy': pol}
                S['hist'].append({'type': 'ilm_policy', 'name': pn, 't': now()})
                tick()
                return 200, {"acknowledged": True}
            if m == 'DELETE':
                if pn not in S['ilm']:
                    raise E(404, 'resource_not_found_exception', 'Lifecycle policy not found: %s' % pn)
                use = [n for n, ix in sorted(S['indices'].items()) if ix['settings'].get('index.lifecycle.name') == pn]
                if use:
                    raise E(400, 'illegal_argument_exception', 'Cannot delete policy [%s]. It is in use by one or more indices: [%s]' % (pn, ', '.join(use)))
                del S['ilm'][pn]
                return 200, {"acknowledged": True}
            need('GET', 'PUT', 'DELETE')
        if p0 in ('_index_template', '_component_template'):
            P('itemplate')
            comp = p0 == '_component_template'
            store = S['ctemplates'] if comp else S['templates']
            if not comp and len(parts) >= 2 and parts[1] in ('_simulate_index', '_simulate'):
                if parts[1] == '_simulate':
                    lab_only('_index_template/_simulate (이 실습에서는 _simulate_index/<이름> 을 씁니다)')
                need('GET', 'POST')
                if len(parts) != 3:
                    raise nohandler
                mt = match_templates(parts[2])
                if not mt:
                    return 200, {"overlapping": []}
                t = tmerged(mt[0][1])['template']
                return 200, {"template": {"settings": nest(t['settings']) if t['settings'] else {}, "mappings": t['mappings'], "aliases": t['aliases']},
                             "overlapping": [{"name": n, "index_patterns": tp['index_patterns']} for n, tp in mt[1:]]}
            key = 'component_templates' if comp else 'index_templates'
            if len(parts) == 1:
                need('GET')
                return 200, {key: [{"name": n, ("component_template" if comp else "index_template"): (store[n] if comp else tpl_out(store[n]))} for n in sorted(store)]}
            tn = parts[1]
            if m in ('GET', 'HEAD'):
                names = [n for n in sorted(store) if any(fnmatch.fnmatchcase(n, p) for p in tn.split(','))]
                if not names:
                    raise E(404, 'resource_not_found_exception', '%s matching [%s] not found' % ('component template' if comp else 'index template', tn))
                return 200, {key: [{"name": n, ("component_template" if comp else "index_template"): (store[n] if comp else tpl_out(store[n]))} for n in names]}
            if m in ('PUT', 'POST'):
                if comp:
                    if not isinstance(body, dict) or 'template' not in body:
                        raise E(400, 'x_content_parse_exception', '[1:1] Required [template]')
                    for k in body:
                        if k not in ('template', 'version', '_meta', 'deprecated'):
                            raise E(400, 'x_content_parse_exception', '[1:2] [component_template] unknown field [%s]' % k)
                    store[tn] = dict({k: v for k, v in body.items() if k != 'template'}, template=vtemplate_body(body['template'], 'component_template'))
                    return 200, {"acknowledged": True}
                return 200, put_itemplate(tn, body, qs)
            if m == 'DELETE':
                names = [n for n in sorted(store) if any(fnmatch.fnmatchcase(n, p) for p in tn.split(','))]
                if not names:
                    raise E(404, 'resource_not_found_exception', '%s matching [%s] not found' % ('component template' if comp else 'index template', tn))
                if comp:
                    use = [n for n, tp in sorted(S['templates'].items()) if any(c in names for c in tp.get('composed_of', []))]
                    if use:
                        raise E(400, 'illegal_argument_exception', 'component templates [%s] cannot be removed as they are still in use by index templates [%s]' % (', '.join(names), ', '.join(use)))
                for n in names:
                    del store[n]
                S['hist'].append({'type': 'itemplate_delete', 'names': names, 't': now()})
                return 200, {"acknowledged": True}
            need('GET', 'PUT', 'POST', 'DELETE')
        if p0 == '_template':
            lab_only('옛 _template API. 조합형 _index_template 을 쓰세요')
        if p0 == '_nodes':
            P('nodes')
            need('GET')
            rest = [x for x in parts[1:] if x not in ('_all', '_local')]
            if rest and rest != ['settings']:
                lab_only('_nodes/%s (이 흉내는 _nodes 와 _nodes/settings 만 돌려줍니다)' % '/'.join(rest))
            return 200, nodes_out(True)
        if parts[:2] == ['_cat', 'snapshots']:
            P('cat')
            need('GET')
            return 200, cat_snapshots(qs, parts[2] if len(parts) > 2 else None)
        if parts[:2] == ['_cat', 'repositories']:
            P('cat')
            need('GET')
            return 200, cat_table({'id': 's', 'type': 's'}, [{'id': n, 'type': r['type']} for n, r in sorted(S['repos'].items())], qs, ['id', 'type'])
        if p0 == '_snapshot':
            if len(parts) <= 2:
                P('repo')
                if len(parts) == 1 or m == 'GET':
                    need('GET')
                    rs = {n: {"type": r['type'], "settings": nest(r['settings'])} for n, r in S['repos'].items()}
                    if len(parts) == 1 or parts[1] in ('_all', '*'):
                        return 200, rs
                    names = [x for x in rs if any(fnmatch.fnmatchcase(x, p) for p in parts[1].split(','))]
                    if not names:
                        raise E(404, 'repository_missing_exception', '[%s] missing' % parts[1])
                    return 200, {x: rs[x] for x in names}
                if m in ('PUT', 'POST'):
                    return 200, put_repo(parts[1], body)
                if m == 'DELETE':
                    if parts[1] not in S['repos']:
                        raise E(404, 'repository_missing_exception', '[%s] missing' % parts[1])
                    del S['repos'][parts[1]]
                    return 200, {"acknowledged": True}
                need('GET', 'PUT', 'POST', 'DELETE')
            repo = parts[1]
            if len(parts) == 3 and parts[2] == '_verify':
                P('repo')
                need('POST')
                snap_list(repo)
                return 200, {"nodes": {S['nodes'][n]['id']: {"name": n} for n in sorted(S['nodes'])}}
            if len(parts) == 3:
                P('snapshot')
                ss = snap_list(repo)
                if m in ('PUT', 'POST'):
                    name = datemath(parts[2])
                    rec = make_snapshot(repo, name, body)
                    if qs.get('wait_for_completion', ['false'])[0] in ('', 'true'):
                        return 200, {"snapshot": snap_obj(repo, rec)}
                    return 200, {"accepted": True}
                if m == 'DELETE':
                    names = [s['snapshot'] for s in ss if any(fnmatch.fnmatchcase(s['snapshot'], p) for p in parts[2].split(','))]
                    if not names:
                        raise E(404, 'snapshot_missing_exception', '[%s:%s] is missing' % (repo, parts[2]))
                    S['snaps'][repo] = [s for s in ss if s['snapshot'] not in names]
                    S['hist'].append({'type': 'snapshot_delete', 'repo': repo, 'names': names, 't': now()})
                    return 200, {"acknowledged": True}
                need('GET', 'PUT', 'POST', 'DELETE')
                pats = parts[2].split(',')
                if any(p in ('_all', '*') for p in pats):
                    pick = list(ss)
                else:
                    pick = []
                    for p in pats:
                        hit = [s for s in ss if fnmatch.fnmatchcase(s['snapshot'], datemath(p))]
                        if not hit and '*' not in p:
                            raise E(404, 'snapshot_missing_exception', '[%s:%s] is missing' % (repo, p))
                        pick += [h for h in hit if h not in pick]
                return 200, {"snapshots": [snap_obj(repo, s) for s in pick], "total": len(pick), "remaining": 0}
            if len(parts) == 4 and parts[3] == '_restore':
                lab_only('복원(이 실습은 저장소와 스냅샷 만들기까지만 합니다)')
            if len(parts) == 4 and parts[3] == '_status':
                need('GET')
                s = next((x for x in snap_list(repo) if x['snapshot'] == parts[2]), None)
                if s is None:
                    raise E(404, 'snapshot_missing_exception', '[%s:%s] is missing' % (repo, parts[2]))
                return 200, {"snapshots": [{"snapshot": s['snapshot'], "repository": repo, "uuid": s['uuid'], "state": "SUCCESS", "include_global_state": s['global']}]}
            raise nohandler
        if p0 == '_slm':
            P('slm')
            if parts[1:2] == ['status']:
                need('GET')
                return 200, {"operation_mode": "RUNNING"}
            if parts[1:2] in (['_execute_retention'], ['stats'], ['start'], ['stop']):
                lab_only('_slm/%s' % parts[1])
            if parts[1:2] != ['policy']:
                raise nohandler
            if len(parts) == 2:
                need('GET')
                return 200, {p: slm_out(p) for p in sorted(S['slm'])}
            pid = parts[2]
            if len(parts) == 4 and parts[3] == '_execute':
                need('POST', 'PUT')
                if pid not in S['slm']:
                    raise E(404, 'resource_not_found_exception', 'no such snapshot lifecycle policy [%s]' % pid)
                pol = S['slm'][pid]['policy']
                nm = datemath(str(pol['name'])) + '-' + ''.join(RND.choice(string.ascii_lowercase + string.digits + '_-') for _ in range(22))
                rec = make_snapshot(pol['repository'], nm, pol.get('config') or {}, by_policy=pid)
                S['slm'][pid]['taken'] += 1
                S['slm'][pid]['last'] = {"snapshot_name": nm, "start_time": rec['start'], "time": rec['end']}
                return 200, {"snapshot_name": nm}
            if len(parts) != 3:
                raise nohandler
            if m == 'GET':
                names = [p for p in sorted(S['slm']) if any(fnmatch.fnmatchcase(p, x) for x in pid.split(','))]
                if not names:
                    raise E(404, 'resource_not_found_exception', 'snapshot lifecycle policy or policies [%s] not found, no policies are configured' % pid)
                return 200, {p: slm_out(p) for p in names}
            if m == 'PUT':
                return 200, put_slm(pid, body)
            if m == 'DELETE':
                if pid not in S['slm']:
                    raise E(404, 'resource_not_found_exception', 'Snapshot lifecycle policy not found: %s' % pid)
                del S['slm'][pid]
                return 200, {"acknowledged": True}
            need('GET', 'PUT', 'DELETE')
        if p0.startswith('_') and p0 not in ('_all',):
            return None
        rest = parts[1:]
        if rest[:1] == ['_ilm']:
            P('ilm')
            names = resolve(p0)
            if rest[1:] == ['explain']:
                need('GET')
                oe = qs.get('only_errors', ['false'])[0] in ('', 'true')
                om = qs.get('only_managed', ['false'])[0] in ('', 'true')
                out = {}
                for n in names:
                    o = explain_obj(n, S['indices'][n])
                    if (oe and o.get('step') != 'ERROR') or (om and not o['managed']):
                        continue
                    out[n] = o
                return 200, {"indices": out}
            if rest[1:] == ['retry']:
                need('POST')
                for n in names:
                    st = S['indices'][n].get('ilm') or {}
                    if st.get('step') != 'ERROR':
                        raise E(400, 'illegal_argument_exception', 'cannot retry an action for an index [%s] that has not encountered an error when running a Lifecycle Policy' % n)
                for n in names:
                    st = S['indices'][n]['ilm']
                    st['step'], st['info'], st['stt'] = st['fail'], None, now()
                S['hist'].append({'type': 'ilm_retry', 'indices': names, 't': now()})
                return 200, {"acknowledged": True}
            if rest[1:] == ['remove']:
                need('POST')
                for n in names:
                    S['indices'][n]['settings'].pop('index.lifecycle.name', None)
                    S['indices'][n].pop('ilm', None)
                S['hist'].append({'type': 'ilm_remove', 'indices': names, 't': now()})
                return 200, {"has_failures": False, "failed_indexes": []}
            raise nohandler
        if rest[:1] == ['_settings'] and m == 'PUT':
            st = norm_isettings(body)
            names = resolve(p0)
            v = st.get('index.lifecycle.origination_date')
            if v is not None and not re.match(r'^-?\d+$', str(v)):
                raise E(400, 'illegal_argument_exception', 'Failed to parse value [%s] for setting [index.lifecycle.origination_date]' % v)
            if str(st.get('index.lifecycle.parse_origination_date', '')).lower() == 'true':
                for n in names:
                    if not re.match(r'^.*-\d{4}\.\d{2}\.\d{2}(-\d+)?$', n):
                        raise E(400, 'illegal_argument_exception', "index name [%s] does not match pattern '^.*-\\d{4}.\\d{2}.\\d{2}(-[\\d]+)?$'" % n)
        return None


H = H7
'''

MARK = 'ThreadingHTTPServer.allow_reuse_address = True'
assert set1466.SERVER.count(MARK) == 1
SERVER = set1466.SERVER.replace(MARK, EXT7 + '\n\n' + MARK)
START = set1456.START.replace(repr(set1456.ESOPS), repr(SERVER))
assert START != set1456.START

# setup 도우미
B7 = r'''
import calendar
def init7(S):
    for k in ('ilm', 'ctemplates', 'repos', 'snaps', 'slm'):
        S.setdefault(k, {})
def policy(S, name, phases):
    S['ilm'][name] = {'version': r.randint(1, 6), 'modified': NOW - r.randint(20, 90) * DAY, 'policy': {'phases': phases}}
def tpl(S, name, pats, pri, settings, extra=None):
    S['templates'][name] = dict({'index_patterns': pats, 'priority': pri, 'composed_of': [], 'template': {'settings': settings}}, **(extra or {}))
def day0(ms):
    return ms - ms % DAY
def ymd(ms, sep='.'):
    t = time.gmtime(ms / 1000)
    return sep.join(['%04d' % t.tm_year, '%02d' % t.tm_mon, '%02d' % t.tm_mday])
'''


def es_setup(code):
    prog = set1456.BUILD + set1466.DBUILD + B7 + "shutil.rmtree('/srv/es', ignore_errors=True); os.makedirs('/srv/es')\n" + code + START
    z = base64.b64encode(gzip.compress(prog.encode(), 9, mtime=0)).decode()
    return (f"rm -rf /tmp/*.txt /tmp/*.json /tmp/*.sh /tmp/*.ndjson /tmp/*.py /var/tmp/.lab_* /var/tmp/.es_ops.json; echo {z} | base64 -d | gunzip > /var/tmp/.lab_setup.py "
            "&& python3 /var/tmp/.lab_setup.py; rc=$?; rm -f /var/tmp/.lab_setup.py; exit $rc")


DOCS = [{"title": "Elasticsearch: Index lifecycle management", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/index-lifecycle-management.html"},
        {"title": "Elasticsearch: Troubleshooting index lifecycle management errors", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/index-lifecycle-error-handling.html"},
        {"title": "Elasticsearch: Index lifecycle settings (origination_date, poll_interval)", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/ilm-settings.html"},
        {"title": "Elasticsearch: Index templates (priority)", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/index-templates.html"},
        {"title": "Elasticsearch: Register a snapshot repository (path.repo)", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/snapshots-filesystem-repository.html"},
        {"title": "Elasticsearch: Create a snapshot / SLM", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/snapshots-take-snapshot.html"},
        {"title": "Elasticsearch: Date math in index and snapshot names", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/api-conventions.html#api-date-math-index-names"}]

b = SetBuilder(1487, 'Elasticsearch 운영 손연습 4: 멈춘 ILM 롤오버, 템플릿 우선순위, 옮겨 온 인덱스의 보관 기준일, 스냅샷 저장소와 스냅샷, SLM 정책, ILM 새로 걸기',
               'Elasticsearch 흉내 클러스터에 인덱스 수명 관리와 백업을 직접 겁니다. rollover_alias 가 빠져 ERROR 로 멈춘 ILM 고치기, 넓은 템플릿에 가려진 팀 템플릿의 '
               '우선순위 바로잡기, 옮겨 온 인덱스의 ILM 나이를 origination_date 로 맞추기, path.repo 안에 저장소를 등록하고 업무 인덱스만 스냅샷 찍기, '
               '한국 시간 새벽 백업을 UTC cron 으로 적은 SLM 정책 만들기, 초안의 오류를 고쳐 ILM 정책·템플릿·첫 인덱스를 처음부터 걸기를 합니다.',
               'linux', 'Elasticsearch', 153, 128, '🗄️', DOCS, 1487)
b.use_case = '로그·지표 인덱스가 정한 크기와 기간대로 넘어가고 지워지게 하고, 업그레이드 전·매일 밤 백업이 제대로 쌓이는지 직접 걸고 확인할 수 있어요.'

INTRO = ('이 실습 환경의 `127.0.0.1:9200` 은 Elasticsearch 8 흉내 서버입니다. 정책·템플릿·설정·별칭·스냅샷을 기억하고, 응답 꼴은 같고 오류 문구(type·reason·상태 코드)는 비슷하게 흉내 냈습니다. '
         '본문을 보낼 때는 `-H \'Content-Type: application/json\'` 을 붙입니다.')

CHK = r'''
def tset(name):
    # 흉내 서버가 새 인덱스 name 에 적용할 템플릿 설정(우선순위가 가장 높은 것)
    s = state()
    m = [(n, t) for n, t in s['templates'].items() if any(__import__('fnmatch').fnmatchcase(name, p) for p in t['index_patterns'])]
    if not m:
        return {}
    m.sort(key=lambda x: (-(x[1].get('priority') or 0), x[0]))
    st = {}
    for c in m[0][1].get('composed_of', []):
        st.update(s['ctemplates'].get(c, {}).get('template', {}).get('settings', {}))
    st.update(m[0][1].get('template', {}).get('settings', {}))
    return st
def sim(name):
    st, r = api('POST', '/_index_template/_simulate_index/' + name)
    if st != 200:
        return {}
    def fl(d, pre=''):
        o = {}
        for k, v in d.items():
            if isinstance(v, dict):
                o.update(fl(v, pre + k + '.'))
            else:
                o[pre + k] = v
        return o
    return fl(r.get('template', {}).get('settings', {}))
'''

# ---------- 1. rollover_alias 가 빠져 ERROR 로 멈춘 ILM: 인덱스와 템플릿 둘 다 고치고 실제 롤오버까지
S1 = es_setup(r'''
S = new_state('log-prod')
init7(S)
single(S)
S['persistent']['indices.lifecycle.poll_interval'] = '10s'
app = r.choice(['checkout', 'gateway', 'auth'])
policy(S, 'logs-%s' % app, {'hot': {'min_age': '0ms', 'actions': {'rollover': {'max_age': '1d', 'max_primary_shard_size': '50gb'}, 'set_priority': {'priority': 100}}},
                            'delete': {'min_age': '14d', 'actions': {'delete': {}}}})
policy(S, 'logs-web', {'hot': {'min_age': '0ms', 'actions': {'rollover': {'max_age': '1d', 'max_primary_shard_size': '50gb'}, 'set_priority': {'priority': 100}}},
                       'delete': {'min_age': '14d', 'actions': {'delete': {}}}})
tpl(S, 'logs-web', ['logs-web-*'], 150, {'index.lifecycle.name': 'logs-web', 'index.lifecycle.rollover_alias': 'logs-web', 'index.number_of_replicas': '0'})
tpl(S, 'logs-%s' % app, ['logs-%s-*' % app], 150, {'index.lifecycle.name': 'logs-%s' % app, 'index.number_of_replicas': '0'})
def logdocs(n, p):
    return [('%s%06d' % (p, i), {'msg': 'GET /api/v1/items %d' % r.randint(200, 504), 'ms': r.randint(1, 900)}) for i in range(n)]
w1 = NOW - 2 * DAY - r.randint(1, 20) * 3600000
ws = {'index.lifecycle.name': 'logs-web', 'index.lifecycle.rollover_alias': 'logs-web', 'index.number_of_replicas': '0'}
x = add_dindex(S, 'logs-web-000001', 'es-node-1', logdocs(r.randint(300, 500), 'w1'), settings=dict(ws, **{'index.lifecycle.indexing_complete': 'true'}),
               aliases={'logs-web': {'is_write_index': False}}, created=w1)
x['rolled'] = w1 + DAY + 600000
x = add_dindex(S, 'logs-web-000002', 'es-node-1', logdocs(r.randint(300, 500), 'w2'), settings=dict(ws, **{'index.lifecycle.indexing_complete': 'true'}),
               aliases={'logs-web': {'is_write_index': False}}, created=w1 + DAY + 600000)
x['rolled'] = w1 + 2 * DAY + 900000
add_dindex(S, 'logs-web-000003', 'es-node-1', logdocs(r.randint(100, 200), 'w3'), settings=ws, aliases={'logs-web': {'is_write_index': True}}, created=w1 + 2 * DAY + 900000)
a1 = NOW - 3 * DAY - r.randint(1, 20) * 3600000
add_dindex(S, 'logs-%s-000001' % app, 'es-node-1', logdocs(r.randint(800, 1500), 'a1'),
           settings={'index.lifecycle.name': 'logs-%s' % app, 'index.number_of_replicas': '0', 'index.priority': '100'},
           aliases={'logs-%s' % app: {'is_write_index': True}}, created=a1)
open('/srv/es/ticket.txt', 'w').write('\n'.join([
    '[운영 문의] logs-%s-000001 이 사흘째 롤오버되지 않고 계속 커지고 있습니다.' % app,
    '정책 logs-%s 는 하루가 지나면 넘어가게 되어 있고, 같은 방식으로 만든 logs-web 은 매일 잘 넘어갑니다.' % app,
    '앱은 별칭 logs-%s 로 씁니다. 이 클러스터는 ILM 점검 주기(indices.lifecycle.poll_interval)를 10초로 줄여 두었습니다.' % app,
]) + '\n')
lab('ilm', {'app': app})
''')

C1a = es_check(CHK + r'''
app = lab('ilm')['app']
al, i1, i2 = 'logs-%s' % app, 'logs-%s-000001' % app, 'logs-%s-000002' % app
s = settle(lambda s: i2 in s['indices'] or not s['indices'].get(i1, {}).get('settings', {}).get('index.lifecycle.rollover_alias'), 13)
ix = s['indices'].get(i1)
if ix is None or ix['settings'].get('index.lifecycle.rollover_alias') != al or ix['settings'].get('index.lifecycle.name') != al:
    sys.exit(1)
if i2 not in s['indices'] or s['indices'][i2]['aliases'].get(al, {}).get('is_write_index') is not True:
    sys.exit(1)
if ix['aliases'].get(al, {}).get('is_write_index') is not False:
    sys.exit(1)
st, r = api('GET', '/%s/_ilm/explain' % i1)
if st != 200 or r['indices'][i1].get('step') == 'ERROR':
    sys.exit(1)
''')
C1b = es_check(CHK + r'''
app = lab('ilm')['app']
al, i2 = 'logs-%s' % app, 'logs-%s-000002' % app
for nm in ('logs-%s-000003' % app, 'logs-%s-000099' % app):
    t = tset(nm)
    if t.get('index.lifecycle.rollover_alias') != al or t.get('index.lifecycle.name') != al:
        sys.exit(1)
s = state()
ix = s['indices'].get(i2)
if ix is None or ix['settings'].get('index.lifecycle.rollover_alias') != al or ix['settings'].get('index.lifecycle.name') != al:
    sys.exit(1)
if set(n for n in s['indices'] if n.startswith('logs-web-')) != {'logs-web-000001', 'logs-web-000002', 'logs-web-000003'}:
    sys.exit(1)
''')

b.nt('rollover_alias 가 빠져 ERROR 로 멈춘 ILM 을 인덱스와 템플릿 둘 다 고치기',
     INTRO + '\n\n'
     '`/srv/es/ticket.txt` 의 문의를 처리합니다. 앱 로그 인덱스 하나(`logs-<앱>-000001`)가 사흘째 롤오버되지 않습니다.\n\n'
     '1. `GET logs-*/_ilm/explain` 으로 어느 인덱스가 어느 단계에서 멈췄는지, `step_info` 의 이유를 읽습니다.\n'
     '2. 잘 넘어가는 `logs-web` 쪽 인덱스·템플릿 설정과 비교해 빠진 것을 찾습니다.\n'
     '3. 멈춘 인덱스를 고쳐 **실제로 롤오버가 일어나게** 하고(`-000002` 가 생기고 쓰기 별칭이 그쪽으로), '
     '**다음에 만들어질 인덱스도** 같은 문제로 멈추지 않게 합니다.\n\n'
     '끝 상태: 앱 별칭의 쓰기 인덱스가 `-000002` 이고, `-000001`·`-000002` 와 앞으로 만들어질 인덱스 모두 같은 정책과 롤오버 별칭 설정을 가집니다. `logs-web` 은 그대로입니다.',
     'ILM 의 rollover 동작은 인덱스 설정 `index.lifecycle.rollover_alias` 로 어느 별칭을 넘길지 압니다. 롤오버로 새로 생기는 인덱스는 템플릿에서 설정을 받으므로, '
     '템플릿(`GET _index_template/<이름>` 으로 보고 PUT 은 본문 전체를 다시 보냄)도 고쳐야 합니다. 설정을 고친 뒤 `POST <인덱스>/_ilm/retry` 로 다시 시도하게 할 수 있고, '
     '실제 롤오버는 다음 점검 주기(10초)에 일어납니다.',
     "cat /srv/es/ticket.txt\n"
     "curl -s '127.0.0.1:9200/logs-*/_ilm/explain?only_errors=true&pretty'\n"
     "APP=$(curl -s '127.0.0.1:9200/logs-*/_ilm/explain?only_errors=true&filter_path=indices.*.policy' | grep -o 'logs-[a-z]*' | head -1)\n"
     "curl -s \"127.0.0.1:9200/_index_template/$APP?pretty\"; curl -s '127.0.0.1:9200/_index_template/logs-web?filter_path=**.settings&pretty'\n"
     "curl -s -X PUT " + CT + " \"127.0.0.1:9200/_index_template/$APP\" -d \"{\\\"index_patterns\\\": [\\\"$APP-*\\\"], \\\"priority\\\": 150,\n"
     "  \\\"template\\\": {\\\"settings\\\": {\\\"index.lifecycle.name\\\": \\\"$APP\\\", \\\"index.lifecycle.rollover_alias\\\": \\\"$APP\\\", \\\"index.number_of_replicas\\\": \\\"0\\\"}}}\"; echo\n"
     "curl -s -X PUT " + CT + " \"127.0.0.1:9200/$APP-000001/_settings\" -d \"{\\\"index.lifecycle.rollover_alias\\\": \\\"$APP\\\"}\"; echo\n"
     "curl -s -X POST \"127.0.0.1:9200/$APP-000001/_ilm/retry\"; echo; sleep 12\n"
     "curl -s \"127.0.0.1:9200/_cat/aliases/$APP?v\"; curl -s \"127.0.0.1:9200/$APP-*/_ilm/explain?filter_path=**.step,**.phase&pretty\"\n\n"
     "# 오류는 check-rollover-ready 단계의 'rollover_alias ... is empty or not defined'. 인덱스 설정만 고치면 이번 롤오버는 되지만\n"
     "# 롤오버로 생긴 -000002 가 같은 템플릿에서 설정을 받아 하루 뒤 또 멈춘다. 그래서 템플릿을 먼저 고친 뒤 retry 한다",
     S1,
     [chk('멈췄던 인덱스가 롤오버되어 쓰기 별칭이 -000002 로 넘어갔고 ERROR 가 없다', C1a),
      chk('템플릿과 새 인덱스에도 롤오버 별칭이 들어 있고 logs-web 은 그대로다', C1b)])

# ---------- 2. 넓은 템플릿이 팀 템플릿을 가려 잘못된 보관 정책이 붙은 인덱스
S2 = es_setup(r'''
S = new_state('log-prod')
init7(S)
single(S)
policy(S, 'logs-30d', {'delete': {'min_age': '30d', 'actions': {'delete': {}}}})
policy(S, 'pay-400d', {'delete': {'min_age': '400d', 'actions': {'delete': {}}}})
ppri = r.choice([100, 120, 150])
dpri = r.choice([200, 250, 300])
tpl(S, 'logs-pay', ['logs-pay-*'], ppri, {'index.lifecycle.name': 'pay-400d', 'index.number_of_replicas': '0'}, {'_meta': {'owner': 'payments', 'note': '전자금융 로그 보관 400일'}})
k = r.randint(4, 7)
cut = day0(NOW) - k * DAY
tpl(S, 'logs-default', ['logs-*'], dpri, {'index.lifecycle.name': 'logs-30d', 'index.number_of_replicas': '0'}, {'_meta': {'owner': 'platform', 'added': ymd(cut, '-')}})
wrong, right = [], []
for d in range(1, 19):
    t = day0(NOW) - d * DAY
    for kind in ('pay', 'web', 'api'):
        n = 'logs-%s-%s' % (kind, ymd(t))
        pol = 'logs-30d' if kind != 'pay' or t >= cut else 'pay-400d'
        add_dindex(S, n, 'es-node-1', [('d%d' % i, {'msg': 'x'}) for i in range(r.randint(3, 9))],
                   settings={'index.lifecycle.name': pol, 'index.number_of_replicas': '0'}, created=t + r.randint(0, 120) * 1000)
        if kind == 'pay':
            (wrong if pol == 'logs-30d' else right).append(n)
open('/srv/es/audit-note.txt', 'w').write('\n'.join([
    '[감사 지적] 결제 로그(logs-pay-*)는 400일 보관(정책 pay-400d)이어야 하는데, 최근 며칠 치 인덱스에 30일 정책이 붙어 있다.',
    '팀 템플릿 logs-pay 는 바뀐 적이 없다. 플랫폼팀이 %s 에 모든 로그용 템플릿 logs-default 를 새로 넣었다.' % ymd(cut, '-'),
    '요청: 앞으로 만들어질 결제 로그 인덱스와 이미 잘못 만들어진 인덱스를 모두 바로잡을 것. 다른 로그(web, api 등)는 지금처럼 logs-30d.',
]) + '\n')
lab('tp', {'wrong': wrong, 'right': right})
''')

C2a = es_check(CHK + r'''
s = state()
if set(s['templates']) != {'logs-pay', 'logs-default'}:
    sys.exit(1)
if s['templates']['logs-pay']['index_patterns'] != ['logs-pay-*'] or s['templates']['logs-default']['index_patterns'] != ['logs-*']:
    sys.exit(1)
for nm, want in (('logs-pay-2099.01.01', 'pay-400d'), ('logs-pay-2030.06.15', 'pay-400d'), ('logs-web-2099.01.01', 'logs-30d'), ('logs-api-2099.01.01', 'logs-30d'),
                 ('logs-batch-2099.01.01', 'logs-30d')):
    if tset(nm).get('index.lifecycle.name') != want or sim(nm).get('index.lifecycle.name') != want:
        sys.exit(1)
''')
C2b = es_check(CHK + r'''
w = lab('tp')
s = state()
for n in w['wrong'] + w['right']:
    ix = s['indices'].get(n)
    if ix is None or ix['settings'].get('index.lifecycle.name') != 'pay-400d':
        sys.exit(1)
for n, ix in s['indices'].items():
    if not n.startswith('logs-pay-') and ix['settings'].get('index.lifecycle.name') != 'logs-30d':
        sys.exit(1)
if len(s['indices']) != 54:
    sys.exit(1)
''')

b.nt('넓은 템플릿에 가려진 팀 템플릿의 우선순위 바로잡기',
     INTRO + '\n\n'
     '`/srv/es/audit-note.txt` 의 감사 지적을 처리합니다. 결제 로그 `logs-pay-<날짜>` 는 앱이 날마다 쓰면서 자동으로 만들어지고, 그때 맞는 인덱스 템플릿에서 보관 정책을 받습니다.\n\n'
     '1. `GET _index_template` 으로 두 템플릿의 `index_patterns`·`priority`·설정을 보고, `POST _index_template/_simulate_index/logs-pay-2099.01.01` 로 '
     '새 결제 로그 인덱스가 지금 어떤 설정을 받는지 확인합니다.\n'
     '2. 새 결제 로그 인덱스는 `pay-400d`, 그 밖의 `logs-*` 는 계속 `logs-30d` 를 받게 템플릿을 고칩니다(템플릿을 지우거나 패턴을 바꾸지 않습니다).\n'
     '3. 이미 잘못 만들어진 결제 로그 인덱스의 정책도 `pay-400d` 로 바꿉니다.\n\n'
     '끝 상태: 모든 `logs-pay-*` 인덱스와 앞으로 만들 `logs-pay-*` 는 `pay-400d`, 나머지 로그 인덱스는 `logs-30d` 이고 인덱스는 하나도 지워지지 않았습니다.',
     '여러 조합형 템플릿이 한 이름에 맞으면 `priority` 가 가장 높은 **하나만** 쓰입니다(더 구체적인 패턴이 이기지 않습니다). 패턴이 겹치는 두 템플릿은 '
     '우선순위가 같을 수 없습니다. PUT 은 템플릿 전체를 바꾸므로 기존 본문을 그대로 두고 `priority` 만 바꿔 보냅니다. 기존 인덱스의 정책은 `PUT <인덱스>/_settings` 의 '
     '`index.lifecycle.name` 으로 바꿉니다.',
     "cat /srv/es/audit-note.txt\n"
     "curl -s '127.0.0.1:9200/_index_template?pretty'\n"
     "curl -s -X POST '127.0.0.1:9200/_index_template/_simulate_index/logs-pay-2099.01.01?pretty'\n"
     "DP=$(curl -s '127.0.0.1:9200/_index_template/logs-default?filter_path=**.priority' | tr -cd '0-9')\n"
     "curl -s -X PUT " + CT + " 127.0.0.1:9200/_index_template/logs-pay -d \"{\\\"index_patterns\\\": [\\\"logs-pay-*\\\"], \\\"priority\\\": $((DP + 100)),\n"
     "  \\\"template\\\": {\\\"settings\\\": {\\\"index.lifecycle.name\\\": \\\"pay-400d\\\", \\\"index.number_of_replicas\\\": \\\"0\\\"}},\n"
     "  \\\"_meta\\\": {\\\"owner\\\": \\\"payments\\\", \\\"note\\\": \\\"전자금융 로그 보관 400일\\\"}}\"; echo\n"
     "curl -s -X PUT " + CT + " '127.0.0.1:9200/logs-pay-*/_settings' -d '{\"index.lifecycle.name\": \"pay-400d\"}'; echo\n"
     "curl -s -X POST '127.0.0.1:9200/_index_template/_simulate_index/logs-pay-2099.01.01?filter_path=template.settings'; echo\n"
     "curl -s '127.0.0.1:9200/logs-*/_settings/index.lifecycle.name?flat_settings=true' | tr ',' '\\n' | grep -c pay-400d\n\n"
     "# logs-default(logs-*)가 logs-pay(logs-pay-*)보다 priority 가 높아 결제 로그에도 logs-30d 가 붙었다. 패턴이 더 좁다고 이기지 않는다\n"
     "# priority 를 logs-default 와 같게 주면 겹치는 패턴이라 거부된다. 더 높게 주고, 템플릿은 새 인덱스에만 적용되므로 기존 인덱스는 따로 고친다",
     S2,
     [chk('새 결제 로그는 pay-400d, 다른 로그는 logs-30d 를 받게 템플릿이 고쳐졌다', C2a),
      chk('이미 만들어진 결제 로그 인덱스가 모두 pay-400d 이고 다른 인덱스는 그대로다', C2b)])

# ---------- 3. 옮겨 온 인덱스의 ILM 나이를 origination_date 로 바로잡기
S3 = es_setup(r'''
S = new_state('audit-prod')
init7(S)
single(S)
S['persistent']['indices.lifecycle.poll_interval'] = '2s'
policy(S, 'audit-60d', {'hot': {'min_age': '0ms', 'actions': {'set_priority': {'priority': 50}}}, 'delete': {'min_age': '60d', 'actions': {'delete': {}}}})
tpl(S, 'audit', ['audit-*'], 100, {'index.lifecycle.name': 'audit-60d', 'index.number_of_replicas': '0'})
today = day0(NOW)
moved = NOW - 2 * DAY - r.randint(1, 10) * 3600000
native = sorted(r.sample(range(1, 27), 9))
old_days = sorted(r.sample(list(range(64, 96)), 6))
young_days = sorted(r.sample(list(range(30, 57)), 5))
imp, gone, keep = {}, [], []
def docs():
    return [('e%d' % i, {'user': 'u%03d' % r.randint(1, 200), 'act': r.choice(['login', 'export', 'delete', 'grant'])}) for i in range(r.randint(5, 12))]
for d in native:
    t = today - d * DAY
    add_dindex(S, 'audit-%s' % ymd(t, ''), 'es-node-1', docs(), settings={'index.lifecycle.name': 'audit-60d', 'index.number_of_replicas': '0'},
               created=t + r.randint(1, 300) * 1000)
for d in old_days + young_days:
    t = today - d * DAY
    n = 'audit-%s' % ymd(t, '')
    add_dindex(S, n, 'es-node-1', docs(), settings={'index.lifecycle.name': 'audit-60d', 'index.number_of_replicas': '0'}, created=moved + r.randint(1, 900) * 1000)
    imp[n] = t
    (gone if d in old_days else keep).append(n)
open('/srv/es/migration.txt', 'w').write('\n'.join([
    '%s 옛 감사 클러스터에서 audit-YYYYMMDD 인덱스 %d개를 스냅샷 복원으로 옮겨 왔다(이름 그대로).' % (ymd(moved, '-'), len(imp)),
    '규정: 감사 로그는 그날로부터 60일 보관 뒤 삭제(정책 audit-60d). 인덱스 이름의 날짜(UTC 00:00)가 그날이다.',
    '증상: 옮겨 온 지 이틀이 지났는데 두 달이 넘은 날짜의 인덱스가 하나도 지워지지 않는다. 디스크가 차 간다.',
    '이 클러스터는 ILM 점검 주기를 2초로 줄여 두었다.',
]) + '\n')
lab('og', {'imp': imp, 'gone': gone, 'keep': keep, 'native': ['audit-%s' % ymd(today - d * DAY, '') for d in native]})
''')

C3a = es_check(CHK + r'''
w = lab('og')
s = settle(lambda s: not any(n in s['indices'] for n in w['gone']), 6)
if any(n in s['indices'] for n in w['gone']):
    sys.exit(1)
if any(n not in s['indices'] for n in w['keep'] + w['native']):
    sys.exit(1)
''')
C3b = es_check(CHK + r'''
w = lab('og')
s = state()
for n in w['keep']:
    st = s['indices'][n]['settings']
    if str(st.get('index.lifecycle.origination_date')) != str(w['imp'][n]) or st.get('index.lifecycle.name') != 'audit-60d':
        sys.exit(1)
for n in w['native']:
    st = s['indices'][n]['settings']
    o = st.get('index.lifecycle.origination_date')
    if st.get('index.lifecycle.name') != 'audit-60d':
        sys.exit(1)
    if o is not None and abs(int(o) - s['indices'][n]['created']) > 86400000:
        sys.exit(1)
''')

b.nt('옮겨 온 인덱스의 ILM 나이를 origination_date 로 바로잡기',
     INTRO + '\n\n'
     '`/srv/es/migration.txt` 의 상황입니다. 옛 클러스터에서 옮겨 온 감사 로그 인덱스가 보관 기간(60일)이 지나도 지워지지 않습니다.\n\n'
     '1. `GET audit-*/_ilm/explain` 의 `age`·`lifecycle_date_millis` 를 인덱스 이름의 날짜와 비교해 원인을 찾습니다.\n'
     '2. 옮겨 온 인덱스마다 ILM 이 나이를 **이름의 날짜(UTC 00:00)부터** 세게 합니다. 값은 밀리초 epoch 입니다.\n'
     '3. 그러면 60일이 지난 것은 ILM 이 알아서 지웁니다(점검 주기 2초). 손으로 지워도 되지만, 남는 인덱스도 제날짜에 지워지도록 설정이 들어가야 합니다.\n\n'
     '끝 상태: 날짜가 60일 넘은 감사 인덱스는 없고, 남은 옮겨 온 인덱스에는 이름 날짜의 기준일이 들어 있습니다. 원래 이 클러스터에서 만든 인덱스는 그대로입니다.',
     'ILM 은 인덱스를 만든 시각(롤오버했다면 롤오버 시각)부터 나이를 셉니다. 복원·reindex 로 옮긴 인덱스는 만든 시각이 옮긴 날이라 그날부터 다시 셉니다. '
     '인덱스 설정 `index.lifecycle.origination_date` 를 주면 그 값부터 셉니다. 이름에서 날짜를 읽는 `parse_origination_date` 는 `-yyyy.MM.dd` 꼴 이름만 됩니다. '
     '`date -u -d 20261002 +%s` 는 그날 UTC 00:00 의 초입니다.',
     "cat /srv/es/migration.txt\n"
     "curl -s '127.0.0.1:9200/audit-*/_ilm/explain?filter_path=**.age,**.lifecycle_date_millis&pretty' | head -30\n"
     "curl -s '127.0.0.1:9200/_cat/indices/audit-*?h=index,creation.date.string&s=index'\n"
     "for i in $(curl -s '127.0.0.1:9200/_cat/indices/audit-*?h=index'); do\n"
     "  ms=$(( $(date -u -d \"${i#audit-}\" +%s) * 1000 ))\n"
     "  curl -s -X PUT " + CT + " \"127.0.0.1:9200/$i/_settings\" -d \"{\\\"index.lifecycle.origination_date\\\": $ms}\" >/dev/null\n"
     "done\n"
     "sleep 4; curl -s '127.0.0.1:9200/_cat/indices/audit-*?h=index&s=index'\n\n"
     "# 복원으로 옮긴 인덱스는 creation_date 가 옮긴 날이라 ILM 나이가 이틀뿐이다. origination_date 로 원래 날짜를 주면 그때부터 센다\n"
     "# 이 이름(audit-YYYYMMDD)은 parse_origination_date 의 yyyy.MM.dd 꼴이 아니라 이 흉내에서는 거부된다(실제 ES 에서는 ILM 오류로 나타날 수 있다). 원래 인덱스에 같은 날짜를 줘도 결과는 같다",
     S3,
     [chk('60일이 넘은 날짜의 감사 인덱스가 지워졌고 나머지는 남아 있다', C3a),
      chk('남은 옮겨 온 인덱스에 이름 날짜의 origination_date 가 들어 있다', C3b)])

# ---------- 4. path.repo 안에 저장소 등록, 업무 인덱스만 업그레이드 전 스냅샷
S4 = es_setup(r'''
S = new_state('shop-prod')
init7(S)
for i, n in enumerate(['es-data-1', 'es-data-2', 'es-data-3']):
    add_node(S, n, '10.0.7.%d' % (21 + i), 500, 60)
S['path_repo'] = ['/mnt/es-backup']
ns = sorted(S['nodes'])
pv = 'products-v%d' % r.randint(3, 6)
idx = {'orders-2026.10': 2, 'orders-2026.11': 2, 'orders-2026.12': 2, 'customers': 1, pv: 2, 'products-v%d' % (int(pv[-1]) - 1): 1}
for k, (n, sh) in enumerate(sorted(idx.items())):
    add_index(S, n, spread(ns, sh, 1, k), r.randint(20000, 300000), created=NOW - r.randint(5, 200) * DAY)
S['indices'][pv]['aliases'] = {'products': {}}
logs = []
for d in range(1, r.randint(5, 8)):
    n = 'logs-shop-' + ymd(day0(NOW) - d * DAY)
    add_index(S, n, spread(ns, 3, 1, d), r.randint(3000000, 9000000), avg=1200, created=day0(NOW) - d * DAY)
    logs.append(n)
add_index(S, 'tmp-reindex-%04d' % r.randint(1000, 9999), spread(ns, 1, 0), r.randint(1000, 9000))
want = sorted([n for n in idx if n.startswith('orders-')] + ['customers', pv])
loc = r.choice(['search-prod', 'shop-search'])
open('/srv/es/upgrade-runbook.txt', 'w').write('\n'.join([
    '# 8.16 업그레이드 전 백업 (오늘 밤)',
    '1. NAS 공유 폴더를 스냅샷 저장소 nas-backup(type fs, 압축 켬)으로 등록한다. 저장소 폴더는 NAS 의 %s 폴더다.' % loc,
    '   NAS 는 모든 노드에 같은 경로로 마운트되어 있다(경로는 노드 설정 path.repo 를 확인).',
    '2. 스냅샷 이름은 pre-upgrade-8.16. 담을 것: 주문 인덱스 전부(orders-*), customers, 그리고 앱이 별칭 products 로 쓰는 인덱스(지금 가리키는 것만).',
    '   로그(logs-*)·임시 인덱스(tmp-*)·옛 상품 인덱스는 담지 않는다(크기 문제). 클러스터 전역 상태(템플릿·설정)는 담지 않는다.',
    '3. 끝날 때까지 기다려 SUCCESS 를 확인한다.',
]) + '\n')
open('/srv/es/register.sh', 'w').write("# 지난번 담당자가 쓰던 명령(실패했다고 함)\ncurl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/_snapshot/nas-backup "
                                       "-d '{\"type\": \"fs\", \"settings\": {\"location\": \"/backup/%s\", \"compress\": true}}'\n" % loc)
lab('sn', {'want': want, 'loc': '/mnt/es-backup/' + loc})
''')

C4a = es_check(CHK + r'''
w = lab('sn')
s = state()
rp = s['repos'].get('nas-backup')
if not rp or rp['type'] != 'fs' or rp['_resolved'] != w['loc'] or str(rp['settings'].get('compress')).lower() != 'true':
    sys.exit(1)
''')
C4b = es_check(CHK + r'''
w = lab('sn')
s = state()
ss = [x for x in s['snaps'].get('nas-backup', []) if x['snapshot'] == 'pre-upgrade-8.16']
if len(ss) != 1 or sorted(ss[0]['indices']) != w['want'] or ss[0]['global'] is not False:
    sys.exit(1)
st, r = api('GET', '/_snapshot/nas-backup/pre-upgrade-8.16')
if st != 200 or r['snapshots'][0]['state'] != 'SUCCESS':
    sys.exit(1)
''')

b.nt('path.repo 안에 저장소를 등록하고 업무 인덱스만 업그레이드 전 스냅샷 찍기',
     INTRO + '\n\n'
     '`/srv/es/upgrade-runbook.txt` 대로 업그레이드 전 백업을 합니다. 지난번 담당자가 쓰던 저장소 등록 명령은 `/srv/es/register.sh` 에 있는데 실패했다고 합니다.\n\n'
     '1. `register.sh` 를 돌려 오류를 읽고, 노드 설정(`GET _nodes/settings`)에서 스냅샷 저장소로 쓸 수 있는 경로를 찾아 저장소 `nas-backup` 을 등록합니다.\n'
     '2. 런북의 대상만 담은 스냅샷 `pre-upgrade-8.16` 을 만들고 끝날 때까지 기다립니다. 별칭 `products` 가 **지금** 가리키는 인덱스만 들어가야 합니다.\n\n'
     '끝 상태: `nas-backup` 이 NAS 의 런북 폴더를 가리키고(압축 켬), `pre-upgrade-8.16` 에 런북의 인덱스만 들어 있고 전역 상태는 빠져 있습니다. '
     '잘못 찍었다면 지우고 같은 이름으로 다시 찍어도 됩니다.',
     'fs 저장소의 `location` 은 모든 노드의 `path.repo` 아래여야 합니다(절대 경로로 주거나, 상대 경로를 주면 `path.repo` 아래로 풉니다). '
     '스냅샷 본문의 `indices` 는 쉼표로 여러 개, 와일드카드, 별칭을 받고, `include_global_state` 는 기본이 true 입니다. `?wait_for_completion=true` 를 주면 끝난 결과를 돌려줍니다.',
     "cat /srv/es/upgrade-runbook.txt /srv/es/register.sh; sh /srv/es/register.sh; echo\n"
     "curl -s '127.0.0.1:9200/_nodes/settings?filter_path=nodes.*.settings.path.repo&pretty'\n"
     "LOC=$(grep -o '/backup/[a-z-]*' /srv/es/register.sh | sed 's#/backup#/mnt/es-backup#')\n"
     "curl -s -X PUT " + CT + " 127.0.0.1:9200/_snapshot/nas-backup -d \"{\\\"type\\\": \\\"fs\\\", \\\"settings\\\": {\\\"location\\\": \\\"$LOC\\\", \\\"compress\\\": true}}\"; echo\n"
     "curl -s '127.0.0.1:9200/_cat/aliases/products?v'; curl -s '127.0.0.1:9200/_cat/indices?h=index&s=index'\n"
     "curl -s -X PUT " + CT + " '127.0.0.1:9200/_snapshot/nas-backup/pre-upgrade-8.16?wait_for_completion=true' "
     "-d '{\"indices\": \"orders-*,customers,products\", \"include_global_state\": false}'; echo\n"
     "curl -s '127.0.0.1:9200/_snapshot/nas-backup/pre-upgrade-8.16?filter_path=snapshots.indices,snapshots.state,snapshots.include_global_state'; echo\n\n"
     "# 노드 path.repo 밖의 경로(/backup/...)는 'doesn't match any of the locations specified by path.repo' 로 거부된다. NAS 는 /mnt/es-backup 에 붙어 있다\n"
     "# indices 를 빼먹으면 로그까지 전부 담기고, include_global_state 기본값 true 는 템플릿·설정까지 담는다. 별칭 products 는 가리키는 인덱스로 풀린다",
     S4,
     [chk('저장소 nas-backup 이 path.repo 아래 런북 폴더를 압축 켜고 가리킨다', C4a),
      chk('pre-upgrade-8.16 에 런북의 인덱스만 들어 있고 전역 상태는 빠졌다', C4b)])

# ---------- 5. SLM: 한국 시간 새벽 백업을 UTC cron 으로, 보존 규칙, 한 번 실행
S5 = es_setup(r'''
S = new_state('shop-prod')
init7(S)
for i, n in enumerate(['es-data-1', 'es-data-2', 'es-data-3']):
    add_node(S, n, '10.0.7.%d' % (21 + i), 500, 60)
S['path_repo'] = ['/mnt/es-backup']
S['repos']['nas-backup'] = {'type': 'fs', 'settings': {'location': '/mnt/es-backup/search-prod', 'compress': 'true'}, '_resolved': '/mnt/es-backup/search-prod'}
S['snaps']['nas-backup'] = []
ns = sorted(S['nodes'])
names = ['orders-2026.11', 'orders-2026.12', 'customers', 'coupons']
for k, n in enumerate(names):
    add_index(S, n, spread(ns, 1, 1, k), r.randint(20000, 300000), created=NOW - r.randint(5, 200) * DAY)
for d in range(1, 5):
    add_index(S, 'logs-shop-' + ymd(day0(NOW) - d * DAY), spread(ns, 2, 1, d), r.randint(3000000, 9000000), avg=1200, created=day0(NOW) - d * DAY)
hh, mm = r.choice([(1, 30), (2, 0), (3, 30), (0, 45)])
keep, mn, mx = r.choice([(14, 7, 40), (10, 5, 30), (21, 10, 60)])
open('/srv/es/backup-policy.txt', 'w').write('\n'.join([
    '# 검색 클러스터 정기 백업 기준 (보안팀 승인)',
    '- 정책 이름: nightly, 저장소: nas-backup',
    '- 매일 한국 시간(KST, UTC+9) %02d:%02d:00 에 찍는다.' % (hh, mm),
    '- 스냅샷 이름: nightly-<찍은 날짜(UTC), yyyy.MM.dd> 뒤에 SLM 이 붙이는 꼬리',
    '- 대상: 주문(orders-*), customers, coupons. 로그는 담지 않는다. 클러스터 전역 상태는 담지 않는다.',
    '- 보존: %d일이 지난 스냅샷은 지우되, 최소 %d개는 남기고, 최대 %d개까지만 둔다.' % (keep, mn, mx),
    '- 정책을 만든 뒤 한 번 바로 실행해 스냅샷이 생기는지 확인한다.',
]) + '\n')
lab('slm', {'h': (hh - 9) % 24, 'm': mm, 'keep': keep, 'min': mn, 'max': mx, 'want': sorted(names)})
''')

C5a = es_check(CHK + r'''
w = lab('slm')
s = state()
p = s['slm'].get('nightly')
if not p:
    sys.exit(1)
p = p['policy']
f = p['schedule'].split()
if len(f) not in (6, 7) or [x.lstrip('0') or '0' for x in f[:3]] != ['0', str(w['m']), str(w['h'])]:
    sys.exit(1)
if f[4] != '*' or {f[3], f[5]} not in ({'*', '?'}, {'?'}) or (len(f) == 7 and f[6] != '*'):
    sys.exit(1)
if p['repository'] != 'nas-backup':
    sys.exit(1)
ret = p.get('retention') or {}
import re
mo = re.match(r'^(\d+)(d|h)$', str(ret.get('expire_after', '')))
if not mo or int(mo.group(1)) * (24 if mo.group(2) == 'd' else 1) != w['keep'] * 24:
    sys.exit(1)
if int(ret.get('min_count', -1)) != w['min'] or int(ret.get('max_count', -1)) != w['max']:
    sys.exit(1)
''')
C5b = es_check(CHK + r'''
import time
w = lab('slm')
s = state()
p = s['slm'].get('nightly')
if not p:
    sys.exit(1)
cfg = p['policy'].get('config') or {}
if str(cfg.get('include_global_state', 'true')).lower() != 'false':
    sys.exit(1)
ss = [x for x in s['snaps'].get('nas-backup', []) if x.get('policy') == 'nightly']
if not ss:
    sys.exit(1)
x = ss[-1]
d = time.strftime('%Y.%m.%d', time.gmtime(x['start'] / 1000))
if not x['snapshot'].startswith('nightly-' + d + '-') or sorted(x['indices']) != w['want'] or x['global'] is not False:
    sys.exit(1)
if not str(p['policy']['name']).startswith('<'):
    sys.exit(1)
''')

b.nt('한국 시간 새벽 백업을 UTC cron 으로 적은 SLM 정책 만들기',
     INTRO + '\n\n'
     '스냅샷 저장소 `nas-backup` 은 이미 등록되어 있습니다. `/srv/es/backup-policy.txt` 의 기준대로 정기 백업을 SLM(스냅샷 수명 관리) 정책 `nightly` 로 만들고, '
     '한 번 바로 실행해 스냅샷이 생기는지 확인하세요.\n\n'
     '끝 상태: 정책의 시각·이름·대상·전역 상태·보존 규칙이 기준과 같고, 그 정책이 만든 스냅샷이 `nas-backup` 에 하나 이상 있습니다.',
     'SLM 의 `schedule` 은 `초 분 시 일 월 요일` 꼴 cron 이고 **UTC** 로 돕니다(일과 요일 가운데 하나는 `?`). `name` 에 날짜 수식 `<nightly-{now/d}>` 를 쓰면 찍을 때 날짜로 풀립니다. '
     '대상과 전역 상태는 `config`, 보존은 `retention` 의 `expire_after`·`min_count`·`max_count` 입니다. 바로 실행은 `POST _slm/policy/<이름>/_execute`.',
     "cat /srv/es/backup-policy.txt\n"
     "T=$(grep -o '[0-9][0-9]:[0-9][0-9]:00' /srv/es/backup-policy.txt)\n"
     "H=$(echo $T | cut -d: -f1 | sed 's/^0//'); M=$(echo $T | cut -d: -f2 | sed 's/^0//'); UH=$(( (H + 24 - 9) % 24 ))\n"
     "set -- $(grep '보존' /srv/es/backup-policy.txt | grep -o '[0-9]\\+'); KEEP=$1 MIN=$2 MAX=$3\n"
     "curl -s -X PUT " + CT + " 127.0.0.1:9200/_slm/policy/nightly -d \"{\\\"schedule\\\": \\\"0 $M $UH * * ?\\\", \\\"name\\\": \\\"<nightly-{now/d}>\\\",\n"
     "  \\\"repository\\\": \\\"nas-backup\\\", \\\"config\\\": {\\\"indices\\\": [\\\"orders-*\\\", \\\"customers\\\", \\\"coupons\\\"], \\\"include_global_state\\\": false},\n"
     "  \\\"retention\\\": {\\\"expire_after\\\": \\\"${KEEP}d\\\", \\\"min_count\\\": $MIN, \\\"max_count\\\": $MAX}}\"; echo\n"
     "curl -s -X POST 127.0.0.1:9200/_slm/policy/nightly/_execute; echo\n"
     "curl -s '127.0.0.1:9200/_cat/snapshots/nas-backup?v'; curl -s '127.0.0.1:9200/_slm/policy/nightly?filter_path=*.next_execution_millis,*.policy.schedule'; echo\n\n"
     "# SLM cron 은 UTC 다. KST 새벽 1시 30분은 전날 16시 30분(UTC)이라 '0 30 16 * * ?'. KST 그대로 적으면 한낮(10:30 KST)에 돈다\n"
     "# 일·요일을 둘 다 * 로 두면 거부된다. min_count 는 오래돼도 남길 최소 개수라 백업이 멈춰도 마지막 몇 개는 지워지지 않는다",
     S5,
     [chk('nightly 정책의 시각(UTC)·저장소·보존 규칙이 기준과 같다', C5a),
      chk('정책이 만든 스냅샷이 날짜 이름으로 대상만 담겨 있다', C5b)])

# ---------- 6. 초안 오류를 고쳐 ILM 정책·템플릿·첫 인덱스를 처음부터 걸기
S6 = es_setup(r'''
S = new_state('metrics-prod')
init7(S)
single(S)
base = r.choice(['metrics', 'apm-metrics', 'node-metrics'])
sz, age, warm, dele = r.choice([('30gb', '1d', '3d', '30d'), ('40gb', '1d', '7d', '45d'), ('25gb', '12h', '2d', '14d')])
draft = {'policy': {'phases': {
    'hot': {'actions': {'rollover': {'max_size': sz, 'max_age': age}}},
    'warm': {'min_age': warm, 'actions': {'forcemerge': {'max_num_segments': 1}}},
    'delete': {'min_age': dele.rstrip('d'), 'actions': {'delete': {}}}}}}
open('/srv/es/%s-policy.json' % base, 'w').write(json.dumps(draft, indent=2, ensure_ascii=False) + '\n')
open('/srv/es/spec.txt', 'w').write('\n'.join([
    '# %s 인덱스 수명 기준' % base,
    '- ILM 정책 이름 %s. 초안: /srv/es/%s-policy.json (동료가 쓴 것, 검토 전)' % (base, base),
    '- hot: primary 샤드 하나가 %s 이 되거나 %s 가 지나면(먼저 오는 쪽) 롤오버' % (sz, age),
    '- warm: 롤오버 뒤 %s 가 지나면 세그먼트를 1개로 forcemerge' % warm,
    '- delete: 롤오버 뒤 %s 이 지나면 삭제' % dele,
    '- 인덱스 템플릿 %s: 패턴 %s-*, priority 200, replica 0, 위 정책과 롤오버 별칭 %s' % (base, base, base),
    '- 첫 인덱스 %s-000001 을 만들고 별칭 %s 를 쓰기 인덱스로 건다. 수집기는 별칭 %s 로 쓴다.' % (base, base, base),
]) + '\n')
lab('np', {'base': base, 'sz': sz, 'age': age, 'warm': warm, 'del': dele})
''')

C6a = es_check(CHK + r'''
w = lab('np')
s = state()
p = s['ilm'].get(w['base'])
if not p:
    sys.exit(1)
ph = p['policy']['phases']
if set(ph) != {'hot', 'warm', 'delete'}:
    sys.exit(1)
U = {'b': 1, 'kb': 1024, 'mb': 1024 ** 2, 'gb': 1024 ** 3, 'tb': 1024 ** 4}
T = {'s': 1, 'm': 60, 'h': 3600, 'd': 86400}
import re
def by(v):
    mo = re.match(r'^(\d+)(b|kb|mb|gb|tb)$', str(v).lower())
    return int(mo.group(1)) * U[mo.group(2)] if mo else None
def tm(v):
    mo = re.match(r'^(\d+)(s|m|h|d)$', str(v))
    return int(mo.group(1)) * T[mo.group(2)] if mo else None
ha = ph['hot']['actions']
if set(ha) - {'rollover', 'set_priority'} or set(ha['rollover']) != {'max_primary_shard_size', 'max_age'}:
    sys.exit(1)
if by(ha['rollover']['max_primary_shard_size']) != by(w['sz']) or tm(ha['rollover']['max_age']) != tm(w['age']) or tm(ph['hot'].get('min_age', '0s')) not in (0, None):
    sys.exit(1)
wa = ph['warm']['actions']
if tm(ph['warm']['min_age']) != tm(w['warm']) or set(wa) - {'forcemerge', 'set_priority'} or int(wa.get('forcemerge', {}).get('max_num_segments', 0)) != 1:
    sys.exit(1)
if tm(ph['delete']['min_age']) != tm(w['del']) or set(ph['delete']['actions']) != {'delete'}:
    sys.exit(1)
''')
C6b = es_check(CHK + r'''
w = lab('np')
B = w['base']
s = state()
t = s['templates'].get(B)
if not t or t['index_patterns'] != [B + '-*'] or t.get('priority') != 200:
    sys.exit(1)
for nm in (B + '-000002', B + '-000123'):
    st = tset(nm)
    if st.get('index.lifecycle.name') != B or st.get('index.lifecycle.rollover_alias') != B or str(st.get('index.number_of_replicas')) != '0':
        sys.exit(1)
ix = s['indices'].get(B + '-000001')
if ix is None or ix['aliases'].get(B, {}).get('is_write_index') is not True or B in s['indices']:
    sys.exit(1)
if ix['settings'].get('index.lifecycle.name') != B or ix['settings'].get('index.lifecycle.rollover_alias') != B:
    sys.exit(1)
st, r = api('GET', '/%s-000001/_ilm/explain' % B)
o = r['indices'][B + '-000001'] if st == 200 else {}
if o.get('phase') != 'hot' or o.get('step') == 'ERROR' or o.get('action') != 'rollover':
    sys.exit(1)
''')

b.nt('초안의 오류를 고쳐 ILM 정책·템플릿·첫 인덱스를 처음부터 걸기',
     INTRO + '\n\n'
     '새 지표 인덱스에 수명 관리를 처음부터 겁니다. 기준은 `/srv/es/spec.txt` 이고, 동료가 쓴 정책 초안(`/srv/es/*-policy.json`)이 있습니다.\n\n'
     '1. 초안을 그대로 `PUT _ilm/policy/<이름>` 으로 보내 보고, 오류와 기준표를 비교해 초안을 고쳐 등록합니다(오류가 안 나도 기준과 다른 곳이 있을 수 있습니다).\n'
     '2. 기준표대로 인덱스 템플릿을 만듭니다.\n'
     '3. 첫 인덱스 `<이름>-000001` 을 쓰기 별칭과 함께 만듭니다.\n\n'
     '끝 상태: 정책이 기준표와 같고, 템플릿이 정책과 롤오버 별칭을 주며, 첫 인덱스가 ILM 의 hot 단계 rollover 동작에서 ERROR 없이 기다리고 있습니다. '
     '별칭 이름과 같은 **인덱스**가 생기면 안 됩니다.',
     '롤오버 조건 `max_size` 는 primary 샤드 전체의 합이고, 샤드 하나의 크기는 `max_primary_shard_size` 입니다. `min_age` 는 단위(`d`, `h`)가 있어야 하고 '
     '단계 순서(hot → warm → delete)대로 커져야 합니다. 첫 인덱스는 `PUT <이름>-000001` 본문의 `aliases` 에 `{"<별칭>": {"is_write_index": true}}` 로 겁니다. '
     '별칭이 없을 때 별칭 이름으로 먼저 쓰면 그 이름의 인덱스가 자동으로 만들어집니다.',
     "cat /srv/es/spec.txt; F=$(ls /srv/es/*-policy.json); B=$(basename $F -policy.json); cat $F\n"
     "curl -s -X PUT " + CT + " \"127.0.0.1:9200/_ilm/policy/$B\" -d @$F; echo\n"
     "SZ=$(grep -o '[0-9][0-9]*gb' /srv/es/spec.txt); AGE=$(grep hot: /srv/es/spec.txt | grep -o '[0-9][0-9]*[dh] 가' | cut -d' ' -f1)\n"
     "WARM=$(grep warm: /srv/es/spec.txt | grep -o '[0-9][0-9]*d'); DEL=$(grep delete: /srv/es/spec.txt | grep -o '[0-9][0-9]*d')\n"
     "curl -s -X PUT " + CT + " \"127.0.0.1:9200/_ilm/policy/$B\" -d \"{\\\"policy\\\": {\\\"phases\\\": {\n"
     "  \\\"hot\\\": {\\\"actions\\\": {\\\"rollover\\\": {\\\"max_primary_shard_size\\\": \\\"$SZ\\\", \\\"max_age\\\": \\\"$AGE\\\"}}},\n"
     "  \\\"warm\\\": {\\\"min_age\\\": \\\"$WARM\\\", \\\"actions\\\": {\\\"forcemerge\\\": {\\\"max_num_segments\\\": 1}}},\n"
     "  \\\"delete\\\": {\\\"min_age\\\": \\\"$DEL\\\", \\\"actions\\\": {\\\"delete\\\": {}}}}}}\"; echo\n"
     "curl -s -X PUT " + CT + " \"127.0.0.1:9200/_index_template/$B\" -d \"{\\\"index_patterns\\\": [\\\"$B-*\\\"], \\\"priority\\\": 200,\n"
     "  \\\"template\\\": {\\\"settings\\\": {\\\"index.number_of_replicas\\\": 0, \\\"index.lifecycle.name\\\": \\\"$B\\\", \\\"index.lifecycle.rollover_alias\\\": \\\"$B\\\"}}}\"; echo\n"
     "curl -s -X PUT " + CT + " \"127.0.0.1:9200/$B-000001\" -d \"{\\\"aliases\\\": {\\\"$B\\\": {\\\"is_write_index\\\": true}}}\"; echo\n"
     "curl -s \"127.0.0.1:9200/$B-000001/_ilm/explain?filter_path=**.phase,**.action,**.step\"; echo\n\n"
     "# 초안의 delete min_age 는 단위가 없어 거부되고, 고쳐도 max_size 는 샤드 합계라 기준(샤드 하나)과 다르다. 오류가 없다고 맞는 정책은 아니다\n"
     "# 템플릿에 rollover_alias 가 있어야 롤오버로 생기는 다음 인덱스도 멈추지 않는다. 첫 인덱스는 -000001 처럼 숫자로 끝나야 다음 이름이 만들어진다",
     S6,
     [chk('ILM 정책이 기준표와 같다', C6a),
      chk('템플릿과 첫 인덱스(쓰기 별칭)가 걸려 hot 단계 rollover 에서 기다린다', C6b)])

b.choice('백업이 멈춘 동안 SLM 보존 정리가 지우는 스냅샷 수',
         'SLM 정책의 보존 규칙이 `"expire_after": "14d", "min_count": 7, "max_count": 40` 입니다. 저장소 장애로 3주째 새 스냅샷이 만들어지지 않았고, '
         '이 정책이 만든 스냅샷 10개(모두 성공)가 남아 있는데 모두 14일보다 오래됐습니다. 다음 보존 정리 때 어떻게 될까요?',
         'min_count 와 max_count 가 각각 무엇을 막는지 떠올려 보세요.',
         ['가장 오래된 3개가 지워지고 7개가 남는다 — 기간이 지나도 min_count 만큼은 남긴다',
          '10개가 모두 지워진다 — expire_after 가 지난 스냅샷은 min_count 와 상관없이 지운다',
          '하나도 지워지지 않는다 — 스냅샷 수가 max_count 40 에 못 미치면 정리하지 않는다',
          '가장 오래된 7개가 지워지고 3개가 남는다 — min_count 는 한 번에 지울 개수다'], 0,
         '보존 정리는 `expire_after` 가 지난 스냅샷을 지우되 정책의 스냅샷이 `min_count` 보다 적어지게는 지우지 않습니다. 그래서 오래된 순서로 3개만 지우고 7개를 남깁니다. '
         '`max_count` 는 반대로 기간과 상관없이 개수가 그보다 많을 때 오래된 것부터 지우는 상한이라 여기서는 쓰이지 않습니다. 백업이 멈췄을 때 마지막 스냅샷이 모두 '
         '사라지지 않게 하는 것이 `min_count` 의 역할입니다(5번 실습).')

b.fill('날짜 수식 스냅샷 이름을 URL 에 넣기',
       '오늘 날짜(UTC)가 붙은 스냅샷 `manual-2026.12.18` 같은 이름을 날짜 수식 `<manual-{now/d}>` 로 만들려고 합니다. curl 로 보내는 요청 경로에 들어갈 알맞은 것은 무엇일까요?',
       '경로에 그대로 쓰면 안 되는 글자가 있습니다. 특히 `/` 는 경로를 나누는 글자입니다.',
       "curl -s -X PUT '127.0.0.1:9200/_snapshot/nas-backup/{0}?wait_for_completion=true'",
       ['%3Cmanual-%7Bnow%2Fd%7D%3E', '<manual-{now/d}>', 'manual-{now/d}', '%3Cmanual-%7Bnow%252Fd%7D%3E'], [0],
       '날짜 수식은 `<` `>` 로 감싸고 `{now/d}` 를 넣는데, 요청 경로에 쓸 때는 `<`→`%3C`, `{`→`%7B`, `/`→`%2F`, `}`→`%7D`, `>`→`%3E` 로 바꿔야 합니다. '
       '그대로 쓰면 `/` 에서 경로가 끊겨 다른 API 로 읽히고, curl 은 `{}` 를 여러 주소 묶음으로 풀어 버립니다. `<` `>` 가 없으면 날짜 수식이 아니라 글자 그대로의 이름이고, '
       '`%252F` 처럼 두 번 바꾸면 서버가 한 번만 풀어 `{now%2Fd}` 가 남아 수식으로 읽지 못합니다. SLM 정책 본문의 `name` 처럼 JSON 안에 쓸 때는 바꾸지 않습니다(5번 실습).')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /srv/es/ticket.txt
curl -s '127.0.0.1:9200/logs-*/_ilm/explain?only_errors=true&pretty'

# logs-web 템플릿에는 rollover_alias 가 있고 logs-auth 에는 없다
curl -s '127.0.0.1:9200/_index_template?pretty'

# 다음 인덱스도 설정을 받도록 템플릿을 먼저 고친다. PUT 은 통째로 바꾸니 있던 값도 함께 적는다
curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/_index_template/logs-auth -d '{
  "index_patterns": ["logs-auth-*"],
  "priority": 150,
  "template": {"settings": {
    "index.lifecycle.name": "logs-auth",
    "index.lifecycle.rollover_alias": "logs-auth",
    "index.number_of_replicas": "0"}}}'; echo

# 멈춘 인덱스에도 같은 설정을 주고 다시 시도하게 한다
curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/logs-auth-000001/_settings -d '{"index.lifecycle.rollover_alias": "logs-auth"}'; echo
curl -s -X POST 127.0.0.1:9200/logs-auth-000001/_ilm/retry; echo

# 점검 주기(10초)만큼 기다린 뒤 본다
sleep 12; curl -s '127.0.0.1:9200/_cat/aliases/logs-auth?v'

# 오류는 check-rollover-ready 단계의 'rollover_alias ... is empty or not defined'. 인덱스 설정만 고치면 이번 롤오버는 되지만
# 롤오버로 생긴 -000002 가 같은 템플릿에서 설정을 받아 하루 뒤 또 멈춘다. 그래서 템플릿을 먼저 고친 뒤 retry 한다''',
    2: EX + '''cat /srv/es/audit-note.txt

# logs-pay 의 priority(120)가 logs-default(300)보다 낮아 결제 로그에도 logs-default 가 붙는다
curl -s '127.0.0.1:9200/_index_template?pretty'
curl -s -X POST '127.0.0.1:9200/_index_template/_simulate_index/logs-pay-2099.01.01?pretty'

# priority 만 더 높게 바꾼다. PUT 은 통째로 바꾸니 나머지도 함께 적는다
curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/_index_template/logs-pay -d '{
  "index_patterns": ["logs-pay-*"],
  "priority": 400,
  "template": {"settings": {"index.lifecycle.name": "pay-400d", "index.number_of_replicas": "0"}},
  "_meta": {"owner": "payments", "note": "전자금융 로그 보관 400일"}}'; echo

# 템플릿은 새 인덱스에만 적용된다. 이미 있는 인덱스는 따로 바꾼다
curl -s -X PUT -H 'Content-Type: application/json' '127.0.0.1:9200/logs-pay-*/_settings' -d '{"index.lifecycle.name": "pay-400d"}'; echo
curl -s -X POST '127.0.0.1:9200/_index_template/_simulate_index/logs-pay-2099.01.01?pretty'

# logs-default(logs-*)가 logs-pay(logs-pay-*)보다 priority 가 높아 결제 로그에도 logs-30d 가 붙었다. 패턴이 더 좁다고 이기지 않는다
# priority 를 logs-default 와 같게 주면 겹치는 패턴이라 거부된다. 더 높게 주고, 템플릿은 새 인덱스에만 적용되므로 기존 인덱스는 따로 고친다''',
    3: '''cat /srv/es/migration.txt

# 이름의 날짜는 오래됐는데 ILM 이 세는 나이(age)는 이틀쯤인 인덱스가 있다
curl -s '127.0.0.1:9200/audit-*/_ilm/explain?pretty' | grep -E '"(index|age|lifecycle_date_millis)"'

# ILM 은 만든 날(creation.date)부터 세는데, 옮겨 온 인덱스는 그 날이 옮겨 온 날이다
curl -s '127.0.0.1:9200/_cat/indices/audit-*?h=index,creation.date.string&s=index'

# 이름 끝의 날짜를 밀리초로 바꿔 인덱스마다 넣는다. date 의 +%s 는 초라서 뒤에 000 을 붙인다
# 원래 여기서 만든 인덱스는 만든 날이 이름과 같아 같은 값을 줘도 달라지지 않는다
for i in $(curl -s '127.0.0.1:9200/_cat/indices/audit-*?h=index'); do
  ms=$(date -u -d "${i#audit-}" +%s)000
  curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/$i/_settings -d "{\\"index.lifecycle.origination_date\\": $ms}"; echo
done

# ILM 이 지울 때까지 잠깐 기다린다
sleep 4; curl -s '127.0.0.1:9200/_cat/indices/audit-*?h=index&s=index'

# 복원으로 옮긴 인덱스는 creation_date 가 옮긴 날이라 ILM 나이가 이틀뿐이다. origination_date 로 원래 날짜를 주면 그때부터 센다
# 이 이름(audit-YYYYMMDD)은 parse_origination_date 의 yyyy.MM.dd 꼴이 아니라 이 흉내에서는 거부된다(실제 ES 에서는 ILM 오류로 나타날 수 있다). 원래 인덱스에 같은 날짜를 줘도 결과는 같다''',
    4: EX + '''cat /srv/es/upgrade-runbook.txt /srv/es/register.sh
sh /srv/es/register.sh; echo

# 저장소로 쓸 수 있는 경로는 노드의 path.repo 안뿐이다
curl -s '127.0.0.1:9200/_nodes/settings?filter_path=nodes.*.settings.path.repo&pretty'
curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/_snapshot/nas-backup -d '{"type": "fs", "settings": {"location": "/mnt/es-backup/search-prod", "compress": true}}'; echo

# products 는 별칭이라 지금 가리키는 인덱스만 담긴다
curl -s '127.0.0.1:9200/_cat/aliases/products?v'
curl -s -X PUT -H 'Content-Type: application/json' '127.0.0.1:9200/_snapshot/nas-backup/pre-upgrade-8.16?wait_for_completion=true' -d '{"indices": "orders-*,customers,products", "include_global_state": false}'; echo

# 노드 path.repo 밖의 경로(/backup/...)는 'doesn't match any of the locations specified by path.repo' 로 거부된다. NAS 는 /mnt/es-backup 에 붙어 있다
# indices 를 빼먹으면 로그까지 전부 담기고, include_global_state 기본값 true 는 템플릿·설정까지 담는다. 별칭 products 는 가리키는 인덱스로 풀린다''',
    5: EX + '''cat /srv/es/backup-policy.txt

# SLM 의 schedule 은 UTC 이고 "초 분 시 일 월 요일" 순서다. KST 02:00 에서 9시간을 빼면 17시 0분이다
curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/_slm/policy/nightly -d '{
  "schedule": "0 0 17 * * ?",
  "name": "<nightly-{now/d}>",
  "repository": "nas-backup",
  "config": {"indices": ["orders-*", "customers", "coupons"], "include_global_state": false},
  "retention": {"expire_after": "14d", "min_count": 7, "max_count": 40}}'; echo

# 한 번 바로 돌려 스냅샷이 생기는지 본다
curl -s -X POST 127.0.0.1:9200/_slm/policy/nightly/_execute; echo
curl -s '127.0.0.1:9200/_cat/snapshots/nas-backup?v'

# SLM cron 은 UTC 다. KST 새벽 1시 30분은 전날 16시 30분(UTC)이라 '0 30 16 * * ?'. KST 그대로 적으면 한낮(10:30 KST)에 돈다
# 일·요일을 둘 다 * 로 두면 거부된다. min_count 는 오래돼도 남길 최소 개수라 백업이 멈춰도 마지막 몇 개는 지워지지 않는다''',
    6: EX + '''cat /srv/es/spec.txt /srv/es/metrics-policy.json

# 오류는 단위가 없는 min_age 다
curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/_ilm/policy/metrics -d @/srv/es/metrics-policy.json; echo

# max_size 는 모든 primary 샤드를 합한 크기다. 기준은 샤드 하나의 크기라 이름을 바꾼다
```edit /srv/es/metrics-policy.json
-            "max_size": "40gb",
+            "max_primary_shard_size": "40gb",
```

```edit /srv/es/metrics-policy.json
-        "min_age": "45",
+        "min_age": "45d",
```

curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/_ilm/policy/metrics -d @/srv/es/metrics-policy.json; echo

# 롤오버로 생기는 인덱스가 정책과 별칭을 받도록 템플릿을 만든다
curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/_index_template/metrics -d '{
  "index_patterns": ["metrics-*"],
  "priority": 200,
  "template": {"settings": {
    "index.number_of_replicas": 0,
    "index.lifecycle.name": "metrics",
    "index.lifecycle.rollover_alias": "metrics"}}}'; echo

# 첫 인덱스를 쓰기 별칭과 함께 만든다
curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/metrics-000001 -d '{"aliases": {"metrics": {"is_write_index": true}}}'; echo
curl -s '127.0.0.1:9200/metrics-000001/_ilm/explain?pretty' | grep -E '"(phase|action|step)"'

# 초안의 delete min_age 는 단위가 없어 거부되고, 고쳐도 max_size 는 샤드 합계라 기준(샤드 하나)과 다르다. 오류가 없다고 맞는 정책은 아니다
# 템플릿에 rollover_alias 가 있어야 롤오버로 생기는 다음 인덱스도 멈추지 않는다. 첫 인덱스는 -000001 처럼 숫자로 끝나야 다음 이름이 만들어진다''',
}, vi=[6])

if __name__ == '__main__':
    preview(b)
