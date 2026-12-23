import sys, os, base64, gzip; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
import set1456, set1466
from set1456 import es_check, CT
# 세트 1476: Elasticsearch 단원 152(기초) 실습 — 검색 품질 손연습. 1466 뒤에 둔다.
# 근거: 기초 단원 152 의 실습은 매핑·분석기 읽기(1210), 질의 조건 맞추기(1213), 집계(1214), 문서 넣기(1466)라 "찾기는 되는데 순서·범위가 마음에 안 드는" 검색 품질을
#   직접 고치는 손연습이 없다. 분석기는 1210 이 standard 토큰을 읽고 term 결과를 맞히는 데서 멈췄고, 76:1·2·3·4 는 분석기 3단계·BM25 퀴즈다.
# 샌드박스 linux: Elasticsearch 는 없다. 흉내 서버는 set1466.py 의 문서 저장소 확장(SERVER = set1456 ESOPS + 1466 EXT)을 그대로 쓰고, 이 원본 안에서
#   한 겹 더 감싼다(EXTQ): 인덱스 analysis 설정(standard·whitespace·keyword·ngram·edge_ngram 토크나이저, lowercase·stop·synonym·ngram·edge_ngram 필터,
#   index.max_ngram_diff 검사), _analyze, 필드별 analyzer/search_analyzer, BM25 점수(k1=1.2, b=0.75, 샤드 하나), match·multi_match(best_fields·most_fields·phrase,
#   tie_breaker, 필드^가중치)·match_phrase·bool·dis_max·constant_score, highlight(unified 꼴: 문장 단위 조각), _close/_open 과 닫힌 인덱스의 analysis 바꾸기.
#   분석 설정을 바꾸면 그 뒤에 쓴 문서만 새 색인 분석기로 토큰이 된다(이미 들어간 문서는 옛 토큰 그대로). 공유 파일과 1456·1457·1466·1467 원본은 고치지 않았다.
#   응답 꼴은 ES 8.15 를 따른다(공백 없는 JSON, _score 는 float 정밀도). 채점은 실제 _search·_analyze 호출과 /_lab/state 를 본다.
# 비교한 세트: 62(역색인·text/keyword), 76:1·2(분석기 3단계, 색인·검색 분석기가 다르면 — 퀴즈), 76:3·4(BM25 퀴즈), 1210:2·4(_analyze 토큰으로 term 결과 맞히기,
#   match or/and), 1213(bool·filter·should·정렬), 1466(문서 넣기). 겹치지 않는 각도: 한국어(nori 없음)를 ngram 색인 분석기 + standard 검색 분석기로 부분 일치,
#   multi_match best_fields 에 필드 가중치, most_fields 로 여러 필드 함께 맞은 문서 올리기, synonym 필터와 lowercase 의 순서를 닫고-고치고-열기로 바로잡기,
#   highlight 조각 모양 정하기, 부분 일치 결과는 그대로 두고 정확히 같은 이름만 맨 위로(bool should + keyword term).

# ======================================================================= 흉내 서버 확장(1466 SERVER 의 서버 시작 앞에 넣는다)
EXTQ = r'''
# ---------------------------------------------------------------- 1476 확장: 분석기·_analyze·BM25·multi_match·highlight·close/open
import math, struct, unicodedata
IDYN.update({'index.max_ngram_diff', 'index.max_shingle_diff'})
PARAMS['analyze'] = set()
PARAMS['oc'] = {'wait_for_active_shards', 'timeout', 'master_timeout', 'expand_wildcards', 'ignore_unavailable', 'allow_no_indices'}
PARAMS['search'] = set(PARAMS['search']) | {'explain', 'search_type', 'typed_keys', 'min_score'}
K1, BB = 1.2, 0.75


def f32(v):
    return struct.unpack('f', struct.pack('f', v))[0]


def jf(v):
    # ES 는 점수를 float 로 낸다: 1.3862942 처럼 짧게
    v = f32(v)
    return float('%.8g' % v)


def ia(reason):
    return E(400, 'illegal_argument_exception', reason)


# ---------------- 토크나이저
def is_hangul(ch):
    return '\uac00' <= ch <= '\ud7a3' or '\u1100' <= ch <= '\u11ff' or '\u3130' <= ch <= '\u318f'


def cls(ch):
    if ch.isspace():
        return 'whitespace'
    if ch.isdigit():
        return 'digit'
    if ch.isalpha():
        return 'letter'
    cat = unicodedata.category(ch)
    if cat.startswith('P'):
        return 'punctuation'
    return 'symbol'


def runs_std(text):
    """standard 토크나이저를 단순화: 글자·숫자 덩어리. 한글과 다른 글자가 붙어 있으면 나눈다"""
    out = []
    for m in re.finditer(r'[^\W_]+', text):
        s, w = m.start(), m.group(0)
        i = 0
        while i < len(w):
            j = i + 1
            while j < len(w) and is_hangul(w[j]) == is_hangul(w[i]):
                j += 1
            out.append((w[i:j], s + i, s + j))
            i = j
    return out


def ttype(w):
    if any(is_hangul(c) for c in w):
        return '<HANGUL>'
    if w.isdigit():
        return '<NUM>'
    return '<ALPHANUM>'


def grams(w, s, mn, mx, edge):
    out = []
    starts = [0] if edge else range(len(w))
    for i in starts:
        for n in range(mn, mx + 1):
            if i + n <= len(w):
                out.append((w[i:i + n], s + i, s + i + n))
    return out


def tokenize(tk, text):
    t = tk['type']
    if t == 'standard':
        mx = int(tk.get('max_token_length', 255))
        return [{'token': w[:mx], 'start_offset': a, 'end_offset': b, 'type': ttype(w)} for w, a, b in runs_std(text)]
    if t == 'whitespace':
        return [{'token': m.group(0), 'start_offset': m.start(), 'end_offset': m.end(), 'type': 'word'} for m in re.finditer(r'\S+', text)]
    if t == 'keyword':
        return [{'token': text, 'start_offset': 0, 'end_offset': len(text), 'type': 'word'}] if text != '' else []
    if t == 'letter':
        return [{'token': m.group(0), 'start_offset': m.start(), 'end_offset': m.end(), 'type': 'word'} for m in re.finditer(r'[^\W\d_]+', text)]
    if t in ('ngram', 'edge_ngram'):
        mn, mx = int(tk.get('min_gram', 1)), int(tk.get('max_gram', 2))
        tc = tk.get('token_chars') or []
        if isinstance(tc, str):
            tc = [x.strip() for x in tc.split(',') if x.strip()]
        if tc:
            pieces, cur, st = [], '', 0
            for i, ch in enumerate(text):
                if cls(ch) in tc:
                    if not cur:
                        st = i
                    cur += ch
                elif cur:
                    pieces.append((cur, st))
                    cur = ''
            if cur:
                pieces.append((cur, st))
        else:
            pieces = [(text, 0)] if text else []
        out = []
        for w, s in pieces:
            out += [{'token': g, 'start_offset': a, 'end_offset': b, 'type': 'word'} for g, a, b in grams(w, s, mn, mx, t == 'edge_ngram')]
        return out
    raise ia('[lab] 알 수 없는 토크나이저 [%s]' % t)


BUILTIN_TK = {'standard': {'type': 'standard'}, 'whitespace': {'type': 'whitespace'}, 'keyword': {'type': 'keyword'}, 'letter': {'type': 'letter'},
              'ngram': {'type': 'ngram'}, 'edge_ngram': {'type': 'edge_ngram'}}
TK_TYPES = {'standard', 'whitespace', 'keyword', 'letter', 'ngram', 'edge_ngram'}
TF_TYPES = {'lowercase', 'uppercase', 'stop', 'synonym', 'synonym_graph', 'ngram', 'edge_ngram', 'asciifolding', 'trim', 'unique'}
EN_STOP = ['a', 'an', 'and', 'are', 'as', 'at', 'be', 'but', 'by', 'for', 'if', 'in', 'into', 'is', 'it', 'no', 'not', 'of', 'on', 'or', 'such', 'that', 'the',
           'their', 'then', 'there', 'these', 'they', 'this', 'to', 'was', 'will', 'with']


def check_gram(cfg, what, name, A):
    mn, mx = int(cfg.get('min_gram', 1)), int(cfg.get('max_gram', 2))
    lim = int(A.get('_max_ngram_diff', 1))
    if mx - mn > lim:
        raise ia('The difference between max_gram and min_gram in %s must be less than or equal to: [%d] but was [%d]. This limit can be set by changing the [index.max_ngram_diff] index level setting.'
                 % (what, lim, mx - mn))
    if mn > mx:
        raise ia('[lab] min_gram 이 max_gram 보다 큽니다 [%s]' % name)


def get_tok(spec, A, owner):
    if isinstance(spec, dict):
        t = spec.get('type')
        if t not in TK_TYPES:
            raise ia('failed to find global tokenizer under [%s]' % t)
        if t == 'ngram':
            check_gram(spec, 'NGram Tokenizer', owner, A)
        return spec
    if spec in (A.get('tokenizer') or {}):
        d = A['tokenizer'][spec]
        if d.get('type') not in TK_TYPES:
            raise ia('Unknown tokenizer type [%s] for [%s]' % (d.get('type'), spec))
        if d['type'] == 'ngram':
            check_gram(d, 'NGram Tokenizer', spec, A)
        return d
    if spec in BUILTIN_TK:
        return BUILTIN_TK[spec]
    return None


def get_filter(spec, A):
    if isinstance(spec, dict):
        if spec.get('type') not in TF_TYPES:
            raise ia('failed to find global token filter under [%s]' % spec.get('type'))
        return spec
    if spec in (A.get('filter') or {}):
        d = A['filter'][spec]
        if d.get('type') not in TF_TYPES:
            raise ia('Unknown filter type [%s] for [%s]' % (d.get('type'), spec))
        return d
    if spec in TF_TYPES and spec not in ('synonym', 'synonym_graph'):
        return {'type': spec}
    return None


def lst(v):
    if v is None:
        return []
    if isinstance(v, list):
        return v
    return [x.strip() for x in str(v).split(',') if x.strip()] if isinstance(v, str) and ',' in v and '=>' not in v else [v]


def run_filters(toks, fs):
    for f in fs:
        toks = f(toks)
    return toks


def mk_filter(cfg, A, prev, fname):
    t = cfg['type']
    if t == 'lowercase':
        return lambda ts: [dict(x, token=x['token'].lower()) for x in ts]
    if t == 'uppercase':
        return lambda ts: [dict(x, token=x['token'].upper()) for x in ts]
    if t == 'asciifolding':
        return lambda ts: [dict(x, token=''.join(c for c in unicodedata.normalize('NFKD', x['token']) if not unicodedata.combining(c))) for x in ts]
    if t == 'trim':
        return lambda ts: [dict(x, token=x['token'].strip()) for x in ts]
    if t == 'unique':
        def un(ts):
            seen, out = set(), []
            for x in ts:
                if x['token'] not in seen:
                    seen.add(x['token'])
                    out.append(x)
            return out
        return un
    if t == 'stop':
        sw = cfg.get('stopwords', '_english_')
        words = set(EN_STOP if sw == '_english_' else ([] if sw == '_none_' else lst(sw)))
        ic = str(cfg.get('ignore_case', 'false')).lower() == 'true'

        def stop(ts):
            out, gap = [], 0
            for x in ts:
                if (x['token'].lower() if ic else x['token']) in words:
                    gap += x.get('inc', 1)
                    continue
                out.append(dict(x, inc=x.get('inc', 1) + gap))
                gap = 0
            return out
        return stop
    if t in ('ngram', 'edge_ngram'):
        if t == 'ngram':
            check_gram(cfg, 'NGramTokenFilter', fname, A)
        mn, mx = int(cfg.get('min_gram', 1)), int(cfg.get('max_gram', 2))

        def gf(ts):
            out = []
            for x in ts:
                gs = grams(x['token'], 0, mn, mx, t == 'edge_ngram')
                for k, (g, a, b) in enumerate(gs):
                    out.append(dict(x, token=g, inc=x.get('inc', 1) if k == 0 else 0))
            return out
        return gf
    if t in ('synonym', 'synonym_graph'):
        rules = cfg.get('synonyms')
        if rules is None:
            if cfg.get('synonyms_path') or cfg.get('synonyms_set'):
                raise ia('[lab] 이 흉내 서버는 synonyms_path·synonyms_set 을 읽지 못합니다. synonyms 에 규칙을 직접 적으세요')
            raise ia('synonym requires either `synonyms`, `synonyms_set` or `synonyms_path` to be configured')
        rules = rules if isinstance(rules, list) else [rules]
        expand = str(cfg.get('expand', 'true')).lower() != 'false'

        def parse_word(w):
            # 규칙의 낱말은 이 필터 앞의 토크나이저·필터를 거쳐 읽힌다(진짜 ES 와 같다)
            ts = run_filters(tokenize(prev[0], w), prev[1])
            ws = [x['token'] for x in ts]
            if len(ws) != 1:
                if not ws:
                    raise E(400, 'illegal_argument_exception', 'failed to build synonyms', caused_by={"type": "parse_exception", "reason": "Invalid synonym rule at line 1"})
                raise ia('[lab] 이 흉내 서버는 여러 낱말로 된 동의어(%s)를 지원하지 않습니다' % w)
            return ws[0]
        mp = {}
        for rule in rules:
            rule = str(rule).strip()
            if not rule or rule.startswith('#'):
                continue
            if '=>' in rule:
                l, r = rule.split('=>', 1)
                ls = [parse_word(x.strip()) for x in l.split(',') if x.strip()]
                rs = [parse_word(x.strip()) for x in r.split(',') if x.strip()]
                for x in ls:
                    mp.setdefault(x, [])
                    mp[x] += [y for y in rs if y not in mp[x]]
                    mp.setdefault('__repl', set()).add(x)
            else:
                ws = [parse_word(x.strip()) for x in rule.split(',') if x.strip()]
                for x in ws:
                    mp.setdefault(x, [])
                    tgt = ws if expand else ws[:1]
                    mp[x] += [y for y in tgt if y not in mp[x]]
        repl = mp.pop('__repl', set())

        def syn(ts):
            out = []
            for x in ts:
                w = x['token']
                if w not in mp:
                    out.append(x)
                    continue
                alts = mp[w]
                first = True
                if w not in repl and w in alts:
                    out.append(x)
                    first = False
                for y in alts:
                    if y == w and not first:
                        continue
                    out.append(dict(x, token=y, type='SYNONYM', inc=(x.get('inc', 1) if first else 0)))
                    first = False
            return out
        return syn
    raise ia('[lab] 알 수 없는 필터 [%s]' % t)


BUILTIN_AN = {'standard': ('standard', ['lowercase']), 'simple': ('letter', ['lowercase']), 'whitespace': ('whitespace', []), 'keyword': ('keyword', [])}


def build_analyzer(name, A):
    """(이름, 분석 설정) → 함수 text -> 토큰 목록. 없으면 None"""
    defs = A.get('analyzer') or {}
    if name in defs:
        d = defs[name]
        t = d.get('type', 'custom')
        if t == 'custom':
            if 'tokenizer' not in d:
                raise ia('custom analyzer [%s] must be configured with a tokenizer' % name)
            tk = get_tok(d['tokenizer'], A, name)
            if tk is None:
                raise ia('Custom Analyzer [%s] failed to find tokenizer under name [%s]' % (name, d['tokenizer']))
            if d.get('char_filter'):
                raise ia('[lab] 이 흉내 서버는 char_filter 를 지원하지 않습니다')
            fs, prev = [], [tk, []]
            for fx in lst(d.get('filter')):
                cfg = get_filter(fx, A)
                if cfg is None:
                    raise ia('Custom Analyzer [%s] failed to find filter under name [%s]' % (name, fx))
                f = mk_filter(cfg, A, (tk, list(fs)), fx if isinstance(fx, str) else cfg.get('type'))
                fs.append(f)
            return lambda text: run_filters(tokenize(tk, text), fs)
        if t in BUILTIN_AN:
            tkn, fl = BUILTIN_AN[t]
            fs = [mk_filter({'type': x}, A, None, x) for x in fl]
            if t == 'standard' and d.get('stopwords') not in (None, '_none_'):
                fs.append(mk_filter({'type': 'stop', 'stopwords': d['stopwords']}, A, None, 'stop'))
            tk = dict(BUILTIN_TK[tkn])
            if 'max_token_length' in d:
                tk['max_token_length'] = d['max_token_length']
            return lambda text: run_filters(tokenize(tk, text), fs)
        raise ia('Unknown analyzer type [%s] for [%s]' % (t, name))
    if name in BUILTIN_AN:
        tkn, fl = BUILTIN_AN[name]
        fs = [mk_filter({'type': x}, A, None, x) for x in fl]
        return lambda text: run_filters(tokenize(BUILTIN_TK[tkn], text), fs)
    return None


def positions(ts, base=0):
    out, pos = [], base - 1
    for x in ts:
        inc = x.get('inc', 1)
        pos += inc if inc else 0
        if pos < base:
            pos = base
        y = {'token': x['token'], 'start_offset': x['start_offset'], 'end_offset': x['end_offset'], 'type': x['type'], 'position': pos}
        out.append(y)
    return out


def analyze_text(fn, text):
    vals = text if isinstance(text, list) else [text]
    out, base, off = [], 0, 0
    for v in vals:
        ts = positions(fn(str(v)), base)
        for t in ts:
            t['start_offset'] += off
            t['end_offset'] += off
        out += ts
        if ts:
            base = ts[-1]['position'] + 101
        off += len(str(v)) + 1
    return out


def ana_of(ix, seq=None):
    A = ix.get('analysis') or {}
    if seq is not None:
        for fr, a in ix.get('ahist', []):
            if fr <= seq:
                A = a
    return A


def with_diff(A, ix):
    A = dict(A)
    A['_max_ngram_diff'] = int(ix['settings'].get('index.max_ngram_diff', 1)) if ix else 1
    return A


def validate_analysis(A, ix_settings):
    AA = dict(A)
    AA['_max_ngram_diff'] = int(ix_settings.get('index.max_ngram_diff', 1))
    for sec in A:
        if sec not in ('analyzer', 'tokenizer', 'filter', 'char_filter', 'normalizer'):
            raise ia('unknown setting [index.analysis.%s] please check that any required plugins are installed, or check the breaking changes documentation for removed settings' % sec)
    for n, d in (A.get('tokenizer') or {}).items():
        if not isinstance(d, dict) or d.get('type') not in TK_TYPES:
            raise ia('Unknown tokenizer type [%s] for [%s]' % ((d or {}).get('type') if isinstance(d, dict) else d, n))
        if d['type'] == 'ngram':
            check_gram(d, 'NGram Tokenizer', n, AA)
    for n, d in (A.get('filter') or {}).items():
        if not isinstance(d, dict) or d.get('type') not in TF_TYPES:
            raise ia('Unknown filter type [%s] for [%s]' % ((d or {}).get('type') if isinstance(d, dict) else d, n))
    for n in (A.get('analyzer') or {}):
        build_analyzer(n, AA)
    if A.get('normalizer'):
        raise ia('[lab] 이 흉내 서버는 normalizer 를 지원하지 않습니다')


def walk_fields(props, pre=''):
    for k, v in (props or {}).items():
        if not isinstance(v, dict):
            continue
        yield pre + k, v
        for sk, sv in (v.get('fields') or {}).items():
            if isinstance(sv, dict):
                yield pre + k + '.' + sk, sv
        for x in walk_fields(v.get('properties'), pre + k + '.'):
            yield x


def check_mapping_analyzers(props, A):
    for path, node in walk_fields(props):
        for key in ('analyzer', 'search_analyzer', 'search_quote_analyzer'):
            if key in node:
                if node.get('type') not in ('text', 'match_only_text', None):
                    raise E(400, 'mapper_parsing_exception', 'Failed to parse mapping: unknown parameter [%s] on mapper [%s] of type [%s]' % (key, path.split('.')[-1], node.get('type')))
                if build_analyzer(node[key], with_diff(A, None) if '_max_ngram_diff' not in A else A) is None:
                    e = E(400, 'mapper_parsing_exception', 'Failed to parse mapping: analyzer [%s] has not been configured in mappings' % node[key])
                    e.cause = {"type": "illegal_argument_exception", "reason": "analyzer [%s] has not been configured in mappings" % node[key]}
                    raise e
        if 'search_analyzer' in node and 'analyzer' not in node:
            raise E(400, 'mapper_parsing_exception', 'Failed to parse mapping: analyzer on field [%s] must be set when search_analyzer is set' % path.split('.')[-1])


def pull_analysis(st):
    """settings 본문에서 analysis 를 떼어 낸다. 돌려줌: (analysis 또는 None, 남은 settings)"""
    if not isinstance(st, dict):
        return None, st
    st = json.loads(json.dumps(st))
    found = {}
    if isinstance(st.get('index'), dict) and 'analysis' in st['index']:
        found = st['index'].pop('analysis')
        if not st['index']:
            st.pop('index')
    if 'analysis' in st:
        found = deep_merge(found, st.pop('analysis')) if found else st.pop('analysis')
    fl = {k: st.pop(k) for k in list(st) if k.startswith('index.analysis.') or k.startswith('analysis.')}
    if fl:
        nn = nest({(k[6:] if k.startswith('index.') else k)[len('analysis.'):]: v for k, v in fl.items()})
        found = deep_merge(found or {}, nn)
    return (found if found else None), st


def deep_merge(a, b):
    out = json.loads(json.dumps(a))
    for k, v in b.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def flat_a(d, pre):
    out = {}
    for k, v in d.items():
        if isinstance(v, dict):
            out.update(flat_a(v, pre + k + '.'))
        else:
            out[pre + k] = [str(x) for x in v] if isinstance(v, list) else sval(v)
    return out


def nest_a(d):
    out = {}
    for k, v in d.items():
        cur = out
        ps = k.split('.')
        for p in ps[:-1]:
            cur = cur.setdefault(p, {})
        cur[ps[-1]] = v
    return out


# ---------------- 필드와 분석기
def fnode(ix, f):
    """필드 이름 → (매핑 노드, 값 경로) 또는 (None, f)"""
    props = ix['mappings'].get('properties', {})
    ps = f.split('.')
    cur = props
    for i, p in enumerate(ps):
        if p not in cur:
            return None, f
        node = cur[p]
        if i == len(ps) - 1:
            return node, f
        if 'properties' in node:
            cur = node['properties']
            continue
        rest = '.'.join(ps[i + 1:])
        sub = (node.get('fields') or {}).get(rest)
        if sub:
            return sub, '.'.join(ps[:i + 1])
        return None, f
    return None, f


def all_fields(ix):
    return [p for p, n in walk_fields(ix['mappings'].get('properties', {})) if n.get('type') in ('text', 'keyword') or ('type' in n and n['type'] in NUMT)]


def idx_an(ix, node, A):
    A = with_diff(A, ix)
    name = node.get('analyzer') or ('default' if 'default' in (A.get('analyzer') or {}) else 'standard')
    return build_analyzer(name, A) or build_analyzer('standard', A)


def srch_an(ix, node, override=None):
    A = with_diff(ana_of(ix), ix)
    if override:
        fn = build_analyzer(override, A)
        if fn is None:
            raise E(400, 'query_shard_exception', 'failed to create query: [lab] analyzer [%s] not found' % override)
        return fn
    an = A.get('analyzer') or {}
    name = node.get('search_analyzer') or node.get('analyzer') or ('default_search' if 'default_search' in an else ('default' if 'default' in an else 'standard'))
    return build_analyzer(name, A) or build_analyzer('standard', A)


TCACHE = {}


def doc_tokens(ix, n, did, src, f):
    node, path = fnode(ix, f)
    if node is None:
        return None, []
    vs = gvals(src, path)
    if not vs:
        return node, []
    t = node.get('type', 'object')
    if t == 'keyword':
        ia_ = node.get('ignore_above')
        return node, [{'token': str(v) if not isinstance(v, bool) else ('true' if v else 'false'), 'position': i, 'start_offset': 0, 'end_offset': len(str(v))}
                      for i, v in enumerate(vs) if not (ia_ and len(str(v)) > int(ia_))]
    if t != 'text':
        return node, []
    live = ix['live'].get(did)
    seq = live['seq'] if live else 0
    key = (ix['uuid'], did, seq, f, json.dumps(src.get(path.split('.')[0]), sort_keys=True, ensure_ascii=False), len(ix.get('ahist', [])))
    if key in TCACHE:
        return node, TCACHE[key]
    A = ana_of(ix, seq)
    fn = idx_an(ix, node, A)
    ts = analyze_text(fn, [str(v) for v in vs])
    if len(TCACHE) > 50000:
        TCACHE.clear()
    TCACHE[key] = ts
    return node, ts


def flen(ts):
    ps = set(t['position'] for t in ts)
    return len(ps)


class Ctx(object):
    def __init__(self, n, ix, docs):
        self.n, self.ix, self.docs = n, ix, docs
        self.stats = {}

    def fstats(self, f):
        if f in self.stats:
            return self.stats[f]
        dc, tot, df = 0, 0, {}
        for did, src in self.docs:
            node, ts = doc_tokens(self.ix, self.n, did, src, f)
            if not ts:
                continue
            dc += 1
            tot += len(ts)
            for w in set(t['token'] for t in ts):
                df[w] = df.get(w, 0) + 1
        self.stats[f] = (dc, (tot / dc) if dc else 1.0, df)
        return self.stats[f]


def bm25(ctx, f, did, src, term, boost, norms=True):
    node, ts = doc_tokens(ctx.ix, ctx.n, did, src, f)
    tf = sum(1 for t in ts if t['token'] == term)
    if not tf:
        return 0.0
    dc, avg, df = ctx.fstats(f)
    n = df.get(term, 0)
    idf = math.log(1 + (dc - n + 0.5) / (n + 0.5))
    if norms:
        dl = flen(ts)
        norm = K1 * (1 - BB + BB * dl / avg)
    else:
        norm = K1
    # Lucene 8+ (ES 8) BM25 는 분자의 (k1+1) 을 뺐다(순위는 같고 점수 절댓값만 달라짐)
    return boost * idf * tf / (tf + norm)


def qe(reason, typ='parsing_exception'):
    return E(400, typ, reason, line=1, col=10)


def fexpand(ix, fields):
    out = []
    for fs in fields:
        fs = str(fs)
        b = 1.0
        if '^' in fs:
            fs, bs = fs.rsplit('^', 1)
            try:
                b = float(bs)
            except ValueError:
                raise qe('[multi_match] failed to parse field boost [%s]' % bs)
        if '*' in fs:
            for p in all_fields(ix):
                if fnmatch.fnmatchcase(p, fs):
                    out.append((p, b))
        else:
            out.append((fs, b))
    return out


def qgroups(ctx, f, text, an=None):
    """검색어를 분석해 위치별 낱말 묶음으로. 동의어는 같은 위치에 모인다"""
    node, path = fnode(ctx.ix, f)
    if node is None:
        return node, []
    t = node.get('type')
    if t == 'keyword':
        return node, [[str(text)]]
    if t != 'text':
        return node, [[text]]
    ts = analyze_text(srch_an(ctx.ix, node, an), str(text))
    g = {}
    for x in ts:
        g.setdefault(x['position'], [])
        if x['token'] not in g[x['position']]:
            g[x['position']].append(x['token'])
    return node, [g[k] for k in sorted(g)]


def msm_need(msm, n):
    if msm is None:
        return 1
    s = str(msm).strip()
    if s.endswith('%'):
        p = int(float(s[:-1]))
        v = int(math.floor(n * abs(p) / 100.0))
        need = v if p >= 0 else n - v
    else:
        v = int(s)
        need = v if v >= 0 else n + v
    return max(0, min(n, need)) if n else 0


def num_eq(node, v, x):
    try:
        return nval(node.get('type'), v) == nval(node.get('type'), x)
    except E:
        return False


def m_field(ctx, did, src, f, text, opts, hl):
    """match 하나(필드 하나). 돌려줌: (맞음, 점수)"""
    boost = float(opts.get('boost', 1.0))
    node, gs = qgroups(ctx, f, text, opts.get('analyzer'))
    if node is None or not gs:
        return False, 0.0
    t = node.get('type')
    if t not in ('text', 'keyword'):
        _, path = fnode(ctx.ix, f)
        ok = any(num_eq(node, v, text) for v in gvals(src, path))
        return ok, (boost if ok else 0.0)
    opr = str(opts.get('operator', 'or')).lower()
    need = len(gs) if opr == 'and' else msm_need(opts.get('minimum_should_match'), len(gs))
    hit, sc = 0, 0.0
    for g in gs:
        ss = [bm25(ctx, f, did, src, w, boost, t == 'text') for w in g]
        if any(s > 0 for s in ss):
            hit += 1
            sc += max(ss)
    for g in gs:
        hl.setdefault(f, set()).update(g)
    if hit >= max(need, 1):
        return True, sc
    return False, 0.0


def phrase_field(ctx, did, src, f, text, opts, hl):
    boost = float(opts.get('boost', 1.0))
    node, gs = qgroups(ctx, f, text, opts.get('analyzer'))
    if node is None or not gs:
        return False, 0.0
    for g in gs:
        hl.setdefault(f, set()).update(g)
    if node.get('type') != 'text':
        return m_field(ctx, did, src, f, text, opts, {})
    slop = int(opts.get('slop', 0))
    _, ts = doc_tokens(ctx.ix, ctx.n, did, src, f)
    pos = {}
    for x in ts:
        pos.setdefault(x['token'], set()).add(x['position'])
    starts = set(p for w in gs[0] for p in pos.get(w, ()))
    ok = False
    for p0 in starts:
        cur = p0
        good = True
        for g in gs[1:]:
            nxt = [p for w in g for p in pos.get(w, ()) if cur < p <= cur + 1 + slop]
            if not nxt:
                good = False
                break
            cur = min(nxt)
        if good:
            ok = True
            break
    if not ok:
        return False, 0.0
    return True, sum(max(bm25(ctx, f, did, src, w, boost) for w in g) for g in gs)


def L(x):
    return x if isinstance(x, list) else ([x] if x is not None else [])


def qeval(ctx, did, src, q, hl):
    if not isinstance(q, dict) or len(q) != 1:
        raise qe('[_na] query malformed, must start with start_object' if not isinstance(q, dict) else '[%s] malformed query, expected [END_OBJECT] but found [FIELD_NAME]' % list(q)[0])
    (k, p), = q.items()
    if not isinstance(p, dict):
        raise qe('[%s] query malformed, no start_object after query name' % k)
    if k == 'match_all':
        return True, float(p.get('boost', 1.0))
    if k == 'match_none':
        return False, 0.0
    if k == 'ids':
        ok = did in L(p.get('values'))
        return ok, float(p.get('boost', 1.0)) if ok else 0.0
    if k == 'exists':
        node, path = fnode(ctx.ix, p.get('field', ''))
        ok = node is not None and bool(gvals(src, path))
        return ok, float(p.get('boost', 1.0)) if ok else 0.0
    if k == 'constant_score':
        if 'filter' not in p:
            raise qe('[constant_score] requires a \'filter\' element')
        ok, _ = qeval(ctx, did, src, p['filter'], {})
        return ok, float(p.get('boost', 1.0)) if ok else 0.0
    if k == 'dis_max':
        tie = float(p.get('tie_breaker', 0.0))
        ss = []
        for c in L(p.get('queries')):
            ok, s = qeval(ctx, did, src, c, hl)
            if ok:
                ss.append(s)
        if not ss:
            return False, 0.0
        m = max(ss)
        return True, (m + tie * (sum(ss) - m)) * float(p.get('boost', 1.0))
    if k == 'bool':
        for kk in p:
            if kk not in ('must', 'filter', 'should', 'must_not', 'minimum_should_match', 'boost', '_name'):
                raise qe('[bool] query does not support [%s]' % kk)
        sc = 0.0
        for c in L(p.get('must')):
            ok, s = qeval(ctx, did, src, c, hl)
            if not ok:
                return False, 0.0
            sc += s
        for c in L(p.get('filter')):
            ok, _ = qeval(ctx, did, src, c, {})
            if not ok:
                return False, 0.0
        for c in L(p.get('must_not')):
            ok, _ = qeval(ctx, did, src, c, {})
            if ok:
                return False, 0.0
        sh = L(p.get('should'))
        base = 0 if (p.get('must') or p.get('filter') or p.get('must_not')) else (1 if sh else 0)
        need = base if p.get('minimum_should_match') is None else msm_need(p['minimum_should_match'], len(sh))
        got = 0
        for c in sh:
            ok, s = qeval(ctx, did, src, c, hl)
            if ok:
                got += 1
                sc += s
        if got < need:
            return False, 0.0
        if not (p.get('must') or p.get('should')):
            sc = 0.0
        return True, sc * float(p.get('boost', 1.0))
    if k in ('match', 'match_phrase'):
        fs = [x for x in p if x not in ('boost', '_name')]
        if len(fs) != 1:
            raise qe('[%s] query doesn\'t support multiple fields, found [%s] and [%s]' % (k, fs[0], fs[1]) if len(fs) > 1 else '[%s] query malformed, no field' % k)
        f = fs[0]
        spec = p[f]
        opts = dict(spec) if isinstance(spec, dict) else {'query': spec}
        if 'query' not in opts:
            raise qe('[%s] requires query value' % k)
        for o in opts:
            if o not in ('query', 'operator', 'minimum_should_match', 'boost', 'analyzer', 'slop', 'zero_terms_query', 'lenient', 'auto_generate_synonyms_phrase_query'):
                if o in ('fuzziness', 'prefix_length', 'max_expansions', 'fuzzy_transpositions'):
                    raise ia('[lab] 이 흉내 서버는 fuzziness 를 지원하지 않습니다')
                raise qe('[%s] query does not support [%s]' % (k, o))
        if k == 'match':
            return m_field(ctx, did, src, f, opts['query'], opts, hl)
        return phrase_field(ctx, did, src, f, opts['query'], opts, hl)
    if k == 'multi_match':
        for o in p:
            if o not in ('query', 'fields', 'type', 'tie_breaker', 'operator', 'minimum_should_match', 'boost', 'analyzer', 'slop', 'lenient', 'zero_terms_query', '_name', 'auto_generate_synonyms_phrase_query'):
                if o in ('fuzziness', 'prefix_length', 'max_expansions'):
                    raise ia('[lab] 이 흉내 서버는 fuzziness 를 지원하지 않습니다')
                raise qe('[multi_match] query does not support [%s]' % o)
        if 'query' not in p:
            raise qe('No text specified for multi_match query')
        typ = p.get('type', 'best_fields')
        if typ not in ('best_fields', 'most_fields', 'phrase', 'cross_fields', 'phrase_prefix', 'bool_prefix'):
            raise qe('[multi_match] query does not support type %s' % typ)
        if typ in ('cross_fields', 'phrase_prefix', 'bool_prefix'):
            raise ia('[lab] 이 흉내 서버의 multi_match 는 best_fields·most_fields·phrase 만 압니다')
        fields = fexpand(ctx.ix, L(p.get('fields')) or ['*'])
        tie = float(p.get('tie_breaker', 0.0))
        ss = []
        for f, fb in fields:
            opts = {k2: p[k2] for k2 in ('operator', 'minimum_should_match', 'analyzer', 'slop') if k2 in p}
            opts['boost'] = fb
            node, _ = fnode(ctx.ix, f)
            if node is not None and node.get('type') not in ('text', 'keyword'):
                try:
                    nval(node.get('type'), p['query'])
                except E:
                    continue
            ok, s = (phrase_field if typ == 'phrase' else m_field)(ctx, did, src, f, p['query'], opts, hl)
            if ok:
                ss.append(s)
        if not ss:
            return False, 0.0
        if typ == 'most_fields':
            sc = sum(ss)
        else:
            m = max(ss)
            sc = m + tie * (sum(ss) - m)
        return True, sc * float(p.get('boost', 1.0))
    if k in ('term', 'terms', 'range', 'prefix'):
        if k == 'terms':
            fs = [(a, b) for a, b in p.items() if a not in ('boost', '_name')]
            if len(fs) != 1:
                raise qe('[terms] query does not support multiple fields')
            f, vals = fs[0]
            if not isinstance(vals, list):
                raise qe('[terms] query does not support [%s]' % f)
            ok = any(qeval(ctx, did, src, {'term': {f: v}}, hl)[0] for v in vals)
            return ok, float(p.get('boost', 1.0)) if ok else 0.0
        fs = [x for x in p if x not in ('boost', '_name')]
        if len(fs) != 1:
            raise qe('[%s] query doesn\'t support multiple fields' % k)
        f = fs[0]
        spec = p[f]
        node, path = fnode(ctx.ix, f)
        if node is None:
            return False, 0.0
        t = node.get('type')
        if k == 'range':
            ok = ev(ctx.ix, dict(src, __id=did), {'range': {f: spec}})
            return ok, float(spec.get('boost', 1.0)) if ok and isinstance(spec, dict) else (1.0 if ok else 0.0)
        val = spec.get('value') if isinstance(spec, dict) else spec
        boost = float(spec.get('boost', 1.0)) if isinstance(spec, dict) else 1.0
        ci = isinstance(spec, dict) and str(spec.get('case_insensitive', 'false')).lower() == 'true'
        if t in ('text', 'keyword'):
            _, ts = doc_tokens(ctx.ix, ctx.n, did, src, f)
            sv = str(val)
            if k == 'prefix':
                ok = any(x['token'].startswith(sv) for x in ts)
                if ok:
                    hl.setdefault(f, set()).update(x['token'] for x in ts if x['token'].startswith(sv))
                return ok, boost if ok else 0.0
            ok = any(x['token'] == sv or (ci and x['token'].lower() == sv.lower()) for x in ts)
            hl.setdefault(f, set()).add(sv)
            if not ok:
                return False, 0.0
            w = next(x['token'] for x in ts if x['token'] == sv or (ci and x['token'].lower() == sv.lower()))
            return True, bm25(ctx, f, did, src, w, boost, t == 'text')
        ok = any(num_eq(node, v, val) for v in gvals(src, path))
        return ok, boost if ok else 0.0
    if k in ('query_string', 'simple_query_string', 'wildcard', 'regexp', 'fuzzy', 'match_bool_prefix', 'match_phrase_prefix', 'nested', 'function_score', 'script_score',
             'combined_fields', 'more_like_this', 'boosting'):
        raise ia('[lab] 이 흉내 서버는 [%s] 질의를 지원하지 않습니다' % k)
    raise qe('unknown query [%s]' % k)


# ---------------- 하이라이트
SENT = re.compile(r'(?<=[.!?。])\s+|\n+')


def passages(text, fsize):
    out = []
    pos = 0
    for m in list(SENT.finditer(text)) + [None]:
        end = m.start() if m else len(text)
        nxt = m.end() if m else len(text)
        seg_s, seg_e = pos, end
        while seg_e - seg_s > fsize:
            cut = text.find(' ', seg_s + fsize)
            if cut < 0 or cut >= seg_e:
                break
            out.append((seg_s, cut))
            seg_s = cut + 1
        if seg_e > seg_s:
            out.append((seg_s, seg_e))
        pos = nxt
    return out


def esc(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;').replace("'", '&#x27;').replace('/', '&#x2F;')


def hl_value(ctx, did, src, f, terms, opt, top):
    node, path = fnode(ctx.ix, f)
    if node is None or node.get('type') not in ('text', 'keyword') or not terms:
        return None
    vs = [str(v) for v in gvals(src, path)]
    if not vs:
        return None
    pre = L(opt.get('pre_tags', top.get('pre_tags'))) or ['<em>']
    post = L(opt.get('post_tags', top.get('post_tags'))) or ['</em>']
    enc = opt.get('encoder', top.get('encoder', 'default'))
    nfrag = int(opt.get('number_of_fragments', top.get('number_of_fragments', 5)))
    fsize = int(opt.get('fragment_size', top.get('fragment_size', 100)))
    order = opt.get('order', top.get('order', 'none'))
    typ = opt.get('type', top.get('type', 'unified'))
    if typ == 'fvh':
        raise ia('the field [%s] should be indexed with term vector with position offsets to be used with fast vector highlighter' % f)
    if typ not in ('unified', 'plain'):
        raise ia('unknown highlighter type [%s] for the field [%s]' % (typ, f))
    if node.get('type') == 'keyword':
        spans_by = [[(0, len(v))] if v in terms else [] for v in vs]
    else:
        A = ana_of(ctx.ix, (ctx.ix['live'].get(did) or {}).get('seq', 0))
        fn = idx_an(ctx.ix, node, A)
        spans_by = []
        for v in vs:
            sp = sorted((x['start_offset'], x['end_offset']) for x in positions(fn(v)) if x['token'] in terms)
            merged = []
            for a, b in sp:
                if merged and a < merged[-1][1]:
                    merged[-1] = (merged[-1][0], max(b, merged[-1][1]))
                else:
                    merged.append((a, b))
            spans_by.append(merged)
    if not any(spans_by):
        return None

    def render(v, a, b, spans):
        out, cur = '', a
        for x, y in spans:
            if x < a or y > b:
                continue
            seg = v[cur:x]
            out += (esc(seg) if enc == 'html' else seg) + pre[0] + (esc(v[x:y]) if enc == 'html' else v[x:y]) + post[0]
            cur = y
        seg = v[cur:b]
        return out + (esc(seg) if enc == 'html' else seg)
    if nfrag == 0:
        return [render(v, 0, len(v), sp) for v, sp in zip(vs, spans_by) if sp]
    cands = []
    for vi, (v, sp) in enumerate(zip(vs, spans_by)):
        if not sp:
            continue
        for a, b in passages(v, fsize):
            inside = [s for s in sp if s[0] >= a and s[1] <= b]
            if inside:
                distinct = len(set(v[x:y].lower() for x, y in inside))
                cands.append((distinct, len(inside), vi, a, b, inside))
    best = sorted(cands, key=lambda c: (-c[0], -c[1], c[2], c[3]))[:nfrag]
    if order != 'score':
        best = sorted(best, key=lambda c: (c[2], c[3]))
    return [render(vs[c[2]], c[3], c[4], c[5]).strip() for c in best]


def do_highlight(ctx, did, src, spec, hl):
    if not isinstance(spec, dict) or 'fields' not in spec:
        raise qe('[highlight] requires [fields]')
    fl = spec['fields']
    items = []
    if isinstance(fl, dict):
        items = list(fl.items())
    else:
        for x in fl:
            items += list(x.items())
    rfm = str(spec.get('require_field_match', 'true')).lower() != 'false'
    allterms = set(t for s in hl.values() for t in s)
    out = {}
    for pat, opt in items:
        opt = opt or {}
        names = [x for x in all_fields(ctx.ix) if fnmatch.fnmatchcase(x, pat)] if '*' in pat else [pat]
        for f in names:
            terms = hl.get(f, set()) if rfm and str(opt.get('require_field_match', 'true')).lower() != 'false' else allterms
            r = hl_value(ctx, did, src, f, terms, opt, spec)
            if r:
                out[f] = r
    return out


# ---------------- 검색
def closed_err(n):
    return E(400, 'index_closed_exception', 'closed', index_uuid=S['indices'][n]['uuid'], index=n)


def src_filter(src, sf):
    if sf in (True, 'true', None):
        return src
    if sf in (False, 'false'):
        return None
    inc, exc = [], []
    if isinstance(sf, str):
        inc = sf.split(',')
    elif isinstance(sf, list):
        inc = sf
    elif isinstance(sf, dict):
        inc = L(sf.get('includes', sf.get('include')))
        exc = L(sf.get('excludes', sf.get('exclude')))
    fl = flat(src)
    keep = {}
    for k, v in fl.items():
        if inc and not any(fnmatch.fnmatchcase(k, p) or k.startswith(p + '.') for p in inc):
            continue
        if any(fnmatch.fnmatchcase(k, p) or k.startswith(p + '.') for p in exc):
            continue
        keep[k] = v
    return nest_a(keep)


TOPK = ('query', 'size', 'from', 'sort', '_source', 'aggs', 'aggregations', 'track_total_hits', 'highlight', 'min_score', 'explain', 'track_scores', 'seq_no_primary_term', 'version')


def qsearch(names, body, qs, count_only):
    body = body if isinstance(body, dict) else {}
    for k in body:
        if k not in TOPK:
            raise qe('Unknown key for a START_OBJECT in [%s].' % k)
    for n in names:
        if S['indices'][n].get('closed'):
            raise closed_err(n)
    if 'q' in qs:
        q = qstring(qs['q'][0])
        if '__any' in q:
            q = {'multi_match': {'query': q['__any'], 'fields': ['*'], 'lenient': True}}
    else:
        q = body.get('query', {'match_all': {}})
    hits = []
    hlmap = {}
    for n in names:
        ix = S['indices'][n]
        docs = sorted(ix['snap'].items(), key=lambda kv: (ix['live'].get(kv[0], {}).get('seq', 0), kv[0]))
        ctx = Ctx(n, ix, docs)
        for did, src in docs:
            hl = {}
            ok, sc = qeval(ctx, did, src, q, hl)
            if ok:
                hits.append([n, did, src, sc, ctx])
                hlmap[(n, did)] = hl
    ms = body.get('min_score', qs.get('min_score', [None])[0])
    if ms is not None:
        hits = [h for h in hits if f32(h[3]) >= float(ms)]
    tot = sum(nshards(S['indices'][n]) for n in names)
    sh = {"total": tot, "successful": tot, "skipped": 0, "failed": 0}
    if count_only:
        return {"count": len(hits), "_shards": sh}
    size = int(qs.get('size', [body.get('size', 10)])[0])
    frm = int(qs.get('from', [body.get('from', 0)])[0])
    sort = body.get('sort')
    if 'sort' in qs:
        sort = [{x.split(':')[0]: (x.split(':') + ['asc'])[1]} for x in qs['sort'][0].split(',')]
    spec = []
    for s1 in L(sort):
        if isinstance(s1, str):
            spec.append((s1, 'desc' if s1 == '_score' else 'asc'))
        else:
            (f, o), = s1.items()
            spec.append((f, o.get('order', 'desc' if f == '_score' else 'asc') if isinstance(o, dict) else o))
    for f, o in spec:
        if f in ('_score', '_doc'):
            continue
        for n in names:
            node, _ = fnode(S['indices'][n], f)
            if node is not None and node.get('type') == 'text':
                raise fielddata_err(f, 'text', n, 'sort')
    order_idx = {id(h): i for i, h in enumerate(hits)}
    if not spec or spec == [('_score', 'desc')]:
        hits.sort(key=lambda h: (-f32(h[3]), order_idx[id(h)]))
        scored = True
    else:
        import functools

        def kv(h, f):
            if f == '_score':
                return f32(h[3])
            if f == '_doc':
                return order_idx[id(h)]
            node, path = fnode(S['indices'][h[0]], f)
            vs = gvals(h[2], path) if node is not None else []
            if not vs:
                return None
            return nval(node.get('type'), vs[0], fmt=node.get('format'))

        def cmp(a, b):
            for f, o in spec:
                x, y = kv(a, f), kv(b, f)
                if x == y:
                    continue
                if x is None:
                    return 1
                if y is None:
                    return -1
                r = -1 if x < y else 1
                return -r if o == 'desc' else r
            return order_idx[id(a)] - order_idx[id(b)]
        hits.sort(key=functools.cmp_to_key(cmp))
        scored = any(f == '_score' for f, _ in spec) or str(body.get('track_scores', 'false')).lower() == 'true'
    page = hits[frm:frm + size]
    srcf = body.get('_source', qs.get('_source', [True])[0])
    out = []
    for n, did, src, sc, ctx in page:
        h = {"_index": n, "_id": did, "_score": jf(sc) if scored else None}
        fs = src_filter(src, srcf)
        if fs is not None:
            h["_source"] = fs
        if spec and spec != [('_score', 'desc')]:
            vals = []
            for f, o in spec:
                if f == '_score':
                    vals.append(jf(sc))
                    continue
                if f == '_doc':
                    vals.append(0)
                    continue
                node, path = fnode(S['indices'][n], f)
                vs = gvals(src, path) if node is not None else []
                v = nval(node.get('type'), vs[0], fmt=node.get('format')) if vs else None
                vals.append(int(v) if isinstance(v, float) and v.is_integer() else v)
            h["sort"] = vals
        if body.get('highlight'):
            hlo = do_highlight(ctx, did, src, body['highlight'], hlmap[(n, did)])
            if hlo:
                h["highlight"] = hlo
        out.append(h)
    ms_out = (jf(max(h[3] for h in hits)) if hits else None) if scored and (not spec or spec == [('_score', 'desc')]) else None
    if not hits and scored:
        ms_out = None
    res = {"took": RND.randint(1, 6), "timed_out": False, "_shards": sh, "hits": {"total": {"value": len(hits), "relation": "eq"}, "max_score": ms_out, "hits": out}}
    ag = body.get('aggs', body.get('aggregations'))
    if ag:
        res['aggregations'] = aggs_run(names, [(h[0], h[1], h[2]) for h in hits], ag)
    S['hist'].append({'type': 'qsearch', 'indices': names, 'n': len(hits), 't': now(), 'body': body})
    return res


# ---------------- _analyze
def analyze_api(name, body):
    if not isinstance(body, dict):
        body = {}
    for k in body:
        if k not in ('analyzer', 'tokenizer', 'filter', 'token_filters', 'char_filter', 'text', 'field', 'explain', 'attributes', 'normalizer'):
            raise E(400, 'x_content_parse_exception', '[1:2] [analyze_request] unknown field [%s]' % k)
    if 'text' not in body:
        raise E(400, 'action_request_validation_exception', 'Validation Failed: 1: text is missing;')
    if str(body.get('explain', 'false')).lower() == 'true':
        raise ia('[lab] 이 흉내 서버의 _analyze 는 explain 을 지원하지 않습니다')
    ix = S['indices'][name] if name else None
    A = with_diff(ana_of(ix), ix) if ix else {'_max_ngram_diff': 1}
    if 'field' in body:
        if not ix:
            raise ia('[lab] field 를 쓰려면 인덱스 주소(/인덱스/_analyze)로 보내야 합니다')
        node, _ = fnode(ix, body['field'])
        if node is None or node.get('type') not in ('text', 'keyword'):
            fn = build_analyzer('standard', A)
        elif node.get('type') == 'keyword':
            fn = build_analyzer('keyword', A)
        else:
            fn = idx_an(ix, node, ana_of(ix))
    elif 'analyzer' in body:
        if 'tokenizer' in body or 'filter' in body:
            raise ia('Validation Failed: 1: cannot define extra components on a named analyzer;')
        fn = build_analyzer(body['analyzer'], A)
        if fn is None:
            raise ia(('failed to find analyzer [%s]' if ix else 'failed to find global analyzer [%s]') % body['analyzer'])
    elif 'tokenizer' in body:
        tk = get_tok(body['tokenizer'], A, '_anonymous_')
        if tk is None:
            raise ia('failed to find global tokenizer under [%s]' % body['tokenizer'])
        fs = []
        for fx in L(body.get('filter', body.get('token_filters'))):
            cfg = get_filter(fx, A)
            if cfg is None:
                raise ia('failed to find global filter under [%s]' % fx)
            fs.append(mk_filter(cfg, A, (tk, list(fs)), fx if isinstance(fx, str) else cfg.get('type')))
        fn = lambda text: run_filters(tokenize(tk, text), fs)
    else:
        fn = build_analyzer('standard', A)
    S['hist'].append({'type': 'analyze', 'index': name, 'body': body, 't': now()})
    return {"tokens": analyze_text(fn, body['text'] if isinstance(body['text'], list) else str(body['text']))}


HQ = H


class H3(HQ):
    def isettings(self, n, f):
        st = HQ.isettings(self, n, f)
        A = S['indices'][n].get('analysis')
        if A:
            if f:
                st.update(flat_a(A, 'index.analysis.'))
                st = dict(sorted(st.items()))
            else:
                st['index']['analysis'] = json.loads(json.dumps(A))
        return st

    def route_locked(self, parts, qs, raw, body, path, m, P, need, nd):
        r = self.route_q(parts, qs, raw, body, path, m, P, need, nd)
        if r is not None:
            return r
        return HQ.route_locked(self, parts, qs, raw, body, path, m, P, need, nd)

    def route_q(self, parts, qs, raw, body, path, m, P, need, nd):
        if not parts:
            return None
        p0 = parts[0]
        if p0 == '_analyze':
            P('analyze')
            need('GET', 'POST')
            return 200, analyze_api(None, body)
        if p0 in ('_search', '_count'):
            names = [n for n in sorted(S['indices']) if S['indices'][n].get('dstore') and not S['indices'][n].get('closed')]
            P('count' if p0 == '_count' else 'search')
            need('GET', 'POST')
            return 200, qsearch(names, body, qs, p0 == '_count')
        if p0.startswith('_'):
            return None
        if len(parts) == 1 and m == 'PUT':
            P('index')
            bd = body if isinstance(body, dict) else {}
            A, rest = pull_analysis(bd.get('settings', {}))
            st = norm_isettings(rest or {})
            AA = A or {}
            if A:
                validate_analysis(A, st)
            if 'mappings' in bd and isinstance(bd['mappings'], dict):
                check_mapping_analyzers(bd['mappings'].get('properties'), with_diff(AA, {'settings': st}))
            nb = dict(bd)
            if 'settings' in bd:
                nb['settings'] = rest
            ix = create_index(p0, nb)
            if A:
                ix['analysis'] = A
            ix['ahist'] = [[0, ix.get('analysis') or {}]]
            return 200, {"acknowledged": True, "shards_acknowledged": True, "index": p0}
        if len(parts) < 2:
            return None
        r0 = parts[1]
        if r0 == '_analyze':
            P('analyze')
            need('GET', 'POST')
            return 200, analyze_api(dix(p0), body)
        if r0 in ('_close', '_open'):
            P('oc')
            need('POST')
            names = resolve(p0, allow_alias=False) if '*' in p0 or ',' in p0 else [dix(p0)] if p0 not in S['indices'] else [p0]
            for n in names:
                S['indices'][n]['closed'] = (r0 == '_close')
            S['hist'].append({'type': r0[1:], 'indices': names, 't': now()})
            if r0 == '_close':
                return 200, {"acknowledged": True, "shards_acknowledged": True, "indices": {n: {"closed": True} for n in names}}
            return 200, {"acknowledged": True, "shards_acknowledged": True}
        if r0 in ('_search', '_count'):
            names = resolve(p0)
            if not names or not all(S['indices'][n].get('dstore') for n in names):
                return None
            P('count' if r0 == '_count' else 'search')
            need('GET', 'POST')
            return 200, qsearch(names, body, qs, r0 == '_count')
        if r0 in ('_doc', '_create', '_update', '_bulk', '_source') and p0 in S['indices'] and S['indices'][p0].get('closed'):
            raise closed_err(p0)
        if r0 == '_mapping' and m in ('PUT', 'POST') and isinstance(body, dict):
            for n in resolve(p0):
                check_mapping_analyzers(body.get('properties'), with_diff(S['indices'][n].get('analysis') or {}, S['indices'][n]))
            return None
        if r0 == '_settings' and m == 'PUT':
            P('isettings')
            A, rest = pull_analysis(body if isinstance(body, dict) else {})
            if A is None:
                return None
            names = resolve(p0)
            keys = sorted(flat_a(A, 'index.analysis.'))
            op = [n for n in names if not S['indices'][n].get('closed')]
            if op:
                raise ia("Can't update non dynamic settings [[%s]] for open indices [%s]" % (', '.join(keys), ', '.join('[%s/%s]' % (n, S['indices'][n]['uuid']) for n in op)))
            newAs = {}
            for n in names:
                ix = S['indices'][n]
                cur = flat_a(ix.get('analysis') or {}, '')
                for k, v in flat_a(A, '').items():
                    if v is None or v == 'None':
                        cur.pop(k, None)
                    else:
                        cur[k] = v
                newA = nest_a(cur)
                validate_analysis(newA, ix['settings'])
                check_mapping_analyzers(ix['mappings'].get('properties'), with_diff(newA, ix))
                newAs[n] = newA
            for n in names:
                ix = S['indices'][n]
                ix['analysis'] = newAs[n]
                ix.setdefault('ahist', [[0, {}]]).append([ix['seqc'], ix['analysis']])
            S['hist'].append({'type': 'analysis_update', 'indices': names, 't': now()})
            if rest:
                return HQ.route_locked(self, parts, qs, json.dumps(rest).encode(), rest, path, m, P, need, nd)
            return 200, {"acknowledged": True}
        return None


H = H3
'''

MARK = 'ThreadingHTTPServer.allow_reuse_address = True'
assert set1466.SERVER.count(MARK) == 1
SERVER = set1466.SERVER.replace(MARK, EXTQ + '\n\n' + MARK)
START = set1456.START.replace(repr(set1456.ESOPS), repr(SERVER))
assert START != set1456.START


def es_setup(code, verify=''):
    """verify: 서버를 띄운 뒤 데이터가 문제 조건을 만족하는지 실제 검색으로 확인하는 코드. ok 가 False 면 데이터를 다시 만든다(최대 25번)"""
    head = "_TRY = int(os.environ.get('LAB_TRY', '0'))\nshutil.rmtree('/srv/es', ignore_errors=True); os.makedirs('/srv/es')\n"
    tail = ''
    if verify:
        tail = (VLIB + verify + "\nif not ok:\n    if _TRY >= 25:\n        raise SystemExit('lab data: no valid sample')\n"
                "    os.environ['LAB_TRY'] = str(_TRY + 1)\n    os.execv(sys.executable, [sys.executable, '/var/tmp/.lab_setup.py'])\n")
    prog = set1456.BUILD + set1466.DBUILD + 'import sys\n' + head + code + START + tail
    z = base64.b64encode(gzip.compress(prog.encode(), 9, mtime=0)).decode()
    return (f"rm -rf /tmp/*.txt /tmp/*.json /tmp/*.sh /tmp/*.ndjson /tmp/*.py /var/tmp/.lab_* /var/tmp/.es_ops.json; echo {z} | base64 -d | gunzip > /var/tmp/.lab_setup.py "
            "&& python3 /var/tmp/.lab_setup.py; rc=$?; rm -f /var/tmp/.lab_setup.py; exit $rc")


# setup 의 확인 코드가 쓰는 도우미: 실제 서버에 검색을 보낸다
VLIB = r'''
def _search(index, body):
    req = urllib.request.Request('http://127.0.0.1:9200/%s/_search' % index, json.dumps(body).encode(), {'Content-Type': 'application/json'}, method='POST')
    return json.load(urllib.request.urlopen(req, timeout=10))
def fscores(index, field, text, ids):
    """필드 하나에 match 를 보내 문서별 점수(없으면 0)"""
    r = _search(index, {'size': 1000, 'query': {'match': {field: text}}})
    d = {h['_id']: h['_score'] for h in r['hits']['hits']}
    return {i: d.get(i, 0.0) for i in ids}
'''


DOCS = [{"title": "Elasticsearch: Analyze API", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/indices-analyze.html"},
        {"title": "Elasticsearch: N-gram tokenizer", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/analysis-ngram-tokenizer.html"},
        {"title": "Elasticsearch: search_analyzer", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/search-analyzer.html"},
        {"title": "Elasticsearch: Multi-match query (best_fields, most_fields)", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/query-dsl-multi-match-query.html"},
        {"title": "Elasticsearch: Synonym token filter", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/analysis-synonym-tokenfilter.html"},
        {"title": "Elasticsearch: Update index settings (analysis on closed index)", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/indices-update-settings.html"},
        {"title": "Elasticsearch: Highlighting", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/highlighting.html"}]

b = SetBuilder(1476, 'Elasticsearch 검색 품질 손연습: 한국어 부분 일치 분석기, 필드 가중치, most_fields, 동의어 필터 순서, 하이라이트 조각, 정확히 같은 이름 맨 위로',
               '찾기는 되는데 결과가 빠지거나 순서가 마음에 안 드는 검색을 Elasticsearch 흉내 서버에서 직접 고칩니다. `_analyze` 로 토큰을 보고 한국어 상품명에 맞는 분석기 고르기, '
               'multi_match 에 필드 가중치 주기, 여러 필드에 함께 나온 문서를 올리는 most_fields, 대소문자 때문에 안 먹는 동의어 필터 순서 고치기, '
               '화면에 넣을 하이라이트 조각 만들기, 부분 일치 결과는 그대로 두고 이름이 정확히 같은 상품만 맨 위로 올리기를 합니다.',
               'linux', 'Elasticsearch', 152, 129, '🔎', DOCS, 1476)
b.use_case = '쇼핑몰·도움말 검색에서 "있는데 안 나온다", "엉뚱한 게 위에 뜬다"는 문의를 받았을 때 분석기와 질의를 직접 고쳐 검색 품질을 올릴 수 있어요.'

INTRO = ('이 실습 환경의 `127.0.0.1:9200` 은 Elasticsearch 8 흉내 서버입니다(노드 하나, 샤드 하나). 분석기로 토큰을 만들고 BM25 로 점수를 매기며, 응답 꼴과 오류(type·reason·상태 코드)도 같습니다. '
         '본문을 보낼 때는 `-H \'Content-Type: application/json\'` 을 붙입니다. 토크나이저는 standard·whitespace·keyword·letter·ngram·edge_ngram, '
         '필터는 lowercase·uppercase·stop·synonym·ngram·edge_ngram·asciifolding·trim·unique, 질의는 match·match_phrase·multi_match(best_fields·most_fields·phrase)·term·terms·range·'
         'exists·ids·bool·dis_max·constant_score 를 압니다(한국어 형태소 분석기 nori 는 설치되어 있지 않습니다).')

# 채점 도우미: 학습자 질의 파일의 검색어를 다른 검색어로 바꿔 다시 돌린다
QLIB = r'''
def subst(o, old, new):
    if isinstance(o, dict):
        return {k: subst(v, old, new) for k, v in o.items()}
    if isinstance(o, list):
        return [subst(v, old, new) for v in o]
    if isinstance(o, str) and old in o:
        return o.replace(old, new)
    return o
def load_q(path, need):
    try:
        q = json.load(open(path))
    except Exception:
        sys.exit(1)
    if not isinstance(q, dict) or need not in json.dumps(q, ensure_ascii=False):
        sys.exit(1)
    return q
def run(index, body):
    body = dict(body)
    body['size'] = 500
    body.pop('from', None)
    st, r = api('POST', '/%s/_search' % index, body)
    if st != 200:
        sys.exit(1)
    return r['hits']['hits']
def live_docs(name):
    ix = state()['indices'].get(name)
    return {k: v['src'] for k, v in ix['live'].items()} if ix else None
'''

# ---------- 1. _analyze 로 분석기 고르기: 한국어 상품명 부분 일치
S1 = es_setup(r'''
PRE = ['무선', '게이밍', '블루투스', '기계식', '저소음', '휴대용', '접이식', '대용량', '초경량', '유선']
NOUN = ['마우스', '키보드', '마우스패드', '헤드셋', '스피커', '충전기', '거치대', '보조배터리', '웹캠', '모니터암', '키보드덮개', '손목받침']
DECOY = ['하우스슬리퍼', '실내하우스화', '보드게임세트', '패드형체중계', '스피드큐브', '거치형선풍기']
COLOR = ['', '', ' 블랙', ' 화이트', ' 그레이']
S = new_state('shop-dev')
single(S)
names = set()
while len(names) < 34:
    names.add(r.choice(PRE) + r.choice(NOUN) + r.choice(COLOR))
names = sorted(names) + DECOY
r.shuffle(names)
docs = [('p%03d' % (i + 1), {'name': n, 'price': r.randint(9, 199) * 1000}) for i, n in enumerate(names)]
add_dindex(S, 'goods', 'es-node-1', docs, mappings={'properties': {'name': {'type': 'text'}, 'price': {'type': 'long'}}})
lab('ng', {'docs': dict(docs)})
''')

C1a = es_check(QLIB + r'''
w = lab('ng')
if live_docs('goods-v2') != w['docs']:
    sys.exit(1)
''')
C1b = es_check(QLIB + r'''
import random
w = lab('ng')
rr = random.Random()
names = {k: v['name'] for k, v in w['docs'].items()}
probes = {'마우스', '우스', '키보드', '보드', '패드', '거치'}
words = [x for n in names.values() for x in n.split()]
while len(probes) < 14:
    x = rr.choice(words)
    k = rr.choice([2, 3])
    if len(x) >= k:
        i = rr.randint(0, len(x) - k)
        probes.add(x[i:i + k])
for p in probes:
    want = {k for k, n in names.items() if any(p in x for x in n.split())}
    got = {h['_id'] for h in run('goods-v2', {'query': {'match': {'name': p}}})}
    if got != want:
        sys.exit(1)
''')

b.nt('_analyze 로 토큰을 보고 한국어 상품명에 맞는 분석기 고르기',
     INTRO + '\n\n'
     '상품 인덱스 `goods` 의 `name` 은 기본 분석기(standard)로 색인되어 있습니다. 고객이 `마우스` 로 찾으면 `무선마우스` 가 나오지 않고, `키보드` 로 찾으면 `기계식키보드 블랙` 이 나오지 않는다는 문의가 왔습니다.\n\n'
     '1. `_analyze` 로 standard 분석기가 `무선마우스 블랙` 을 어떤 토큰으로 자르는지 보고, 왜 안 나오는지 확인합니다.\n'
     '2. 새 인덱스 `goods-v2` 를 만들어 `name` 을 **2~3글자 조각(ngram)** 으로 색인하고, 검색할 때는 검색어를 조각내지 않게 합니다. `price` 는 `long` 입니다.\n'
     '3. `goods` 의 문서를 모두 `goods-v2` 로 옮깁니다(`goods` 는 그대로 둡니다).\n\n'
     '채점은 `goods-v2` 에 2~3글자 검색어 여러 개(채점 때 새로 고름)를 `{"match": {"name": 검색어}}` 로 보내, 결과가 **그 글자를 이름에 포함한 상품과 정확히 같은지**(빠진 것도 엉뚱한 것도 없이) 봅니다. '
     '`하우스슬리퍼` 같은 상품이 `마우스` 결과에 섞이면 안 됩니다.',
     '`_analyze` 에는 `{"tokenizer": {...}, "text": ...}` 처럼 토크나이저를 바로 넣어 볼 수도 있습니다. ngram 토크나이저는 `min_gram`·`max_gram`·`token_chars` 를 받고, 두 값의 차이가 1 보다 크면 '
     '인덱스 설정 `index.max_ngram_diff` 를 올려야 합니다. 필드 매핑에서 색인용은 `analyzer`, 검색용은 `search_analyzer` 입니다. 검색어도 ngram 으로 자르면 `우스` 조각이 무엇과 맞을지 생각해 보세요.',
     "curl -s " + CT + " 127.0.0.1:9200/goods/_analyze -d '{\"analyzer\": \"standard\", \"text\": \"무선마우스 블랙\"}'; echo\n"
     "curl -s " + CT + " 127.0.0.1:9200/_analyze -d '{\"tokenizer\": {\"type\": \"ngram\", \"min_gram\": 2, \"max_gram\": 3, \"token_chars\": [\"letter\", \"digit\"]}, \"text\": \"무선마우스\"}'; echo\n"
     "curl -s -X PUT " + CT + " 127.0.0.1:9200/goods-v2 -d '{\"settings\": {\"analysis\": {\"tokenizer\": {\"ko_ng\": {\"type\": \"ngram\", \"min_gram\": 2, \"max_gram\": 3, \"token_chars\": [\"letter\", \"digit\"]}}, "
     "\"analyzer\": {\"ko_ngram\": {\"type\": \"custom\", \"tokenizer\": \"ko_ng\", \"filter\": [\"lowercase\"]}}}}, "
     "\"mappings\": {\"properties\": {\"name\": {\"type\": \"text\", \"analyzer\": \"ko_ngram\", \"search_analyzer\": \"standard\"}, \"price\": {\"type\": \"long\"}}}}'; echo\n"
     "curl -s -X POST " + CT + " '127.0.0.1:9200/_reindex?refresh=true' -d '{\"source\": {\"index\": \"goods\"}, \"dest\": {\"index\": \"goods-v2\"}}'; echo\n"
     "curl -s " + CT + " '127.0.0.1:9200/goods-v2/_search?filter_path=hits.hits._source.name' -d '{\"query\": {\"match\": {\"name\": \"마우스\"}}}'; echo\n\n"
     "# standard 는 띄어쓰기 덩어리(무선마우스)를 토큰 하나로 둬서 '마우스' 토큰과 맞지 않는다. ngram 으로 색인하면 마우·마우스·우스 조각이 생긴다\n"
     "# 검색어까지 ngram 으로 자르면 '마우스' 가 '우스' 조각으로 하우스슬리퍼와도 맞는다. 검색 분석기는 standard 로 두어 검색어를 통째로 조각과 맞춘다",
     S1,
     [chk('goods-v2 에 모든 상품이 그대로 옮겨졌다', C1a),
      chk('2~3글자 검색어 결과가 그 글자를 포함한 상품과 정확히 같다', C1b)])

# ---------- 2. multi_match best_fields 에 필드 가중치: 제목에 나온 글을 위로
GEN2 = r'''
TOP = [('refund', 'policy'), ('shipping', 'address'), ('password', 'reset'), ('invoice', 'download'), ('coupon', 'code'), ('account', 'delete'), ('delivery', 'delay')]
FILL = ('you can find the steps below and contact our support team if anything looks wrong please keep your order number ready '
        'most requests are handled within one business day we will send an email when the change is complete '
        'some options depend on the country and the payment method used for the purchase').split()
TITLES = ['{a} {b} guide', 'How to check your {a} {b}', 'Understanding the {a} {b} rules', '{a} {b} questions from new customers', 'Why {a} {b} changes take time',
          'Common {a} problems', '{b} help for business accounts']
def body(rr, n, words):
    out = [rr.choice(FILL) for _ in range(n)]
    for w, k in words:
        for _ in range(k):
            out.insert(rr.randint(0, len(out)), w)
    s = ' '.join(out)
    return s[0].upper() + s[1:] + '.'
def gen_kb(rr):
    docs = []
    i = 0
    used = set()
    for a, bb in TOP:
        for t in rr.sample(TITLES, 4):
            used.add((t, a))
            i += 1
            docs.append(('kb%03d' % i, {'title': t.format(a=a, b=bb)[0].upper() + t.format(a=a, b=bb)[1:], 'body': body(rr, rr.randint(45, 70), [(a, rr.randint(0, 1)), (bb, rr.randint(0, 1))])}))
        for _ in range(2):
            i += 1
            while True:
                o = rr.choice([x for x in TOP if x != (a, bb)])
                t = rr.choice(TITLES)
                if (t, o[0]) not in used:
                    break
            used.add((t, o[0]))
            docs.append(('kb%03d' % i, {'title': t.format(a=o[0], b=o[1]).capitalize(), 'body': body(rr, rr.randint(8, 16), [(a, rr.randint(2, 3)), (bb, rr.randint(1, 3))])}))
    rr.shuffle(docs)
    return docs
'''

S2 = es_setup(GEN2 + r'''
S = new_state('help-dev')
single(S)
docs = gen_kb(r)
add_dindex(S, 'kb', 'es-node-1', docs, mappings={'properties': {'title': {'type': 'text'}, 'body': {'type': 'text'}}})
phr = ' '.join(r.choice(TOP))
json.dump({'query': {'multi_match': {'query': phr, 'fields': ['title', 'body']}}}, open('/srv/es/q2.json', 'w'), indent=2)
lab('bf', {'phrase': phr, 'docs': dict(docs)})
''', r'''
w = json.load(open('/var/tmp/.lab_bf'))
ids = list(w['docs'])
def need_boost(p):
    t, bo = fscores('kb', 'title', p, ids), fscores('kb', 'body', p, ids)
    tdocs = [i for i in ids if t[i] > 0]
    bonly = [i for i in ids if t[i] == 0 and bo[i] > 0]
    if not tdocs or not bonly:
        return None
    m = max(bo[i] for i in bonly)
    need = [m / t[i] for i in tdocs if bo[i] <= m]
    return max(need) if need else 0.0
ok = False
nb = need_boost(w['phrase'])
if nb is not None and 1.2 < nb < 4.0:
    probes = []
    for a, bb in TOP:
        p = a + ' ' + bb
        if p != w['phrase']:
            x = need_boost(p)
            if x is not None and x < nb:
                probes.append(p)
    if len(probes) >= 2:
        w['probes'] = probes[:3]
        json.dump(w, open('/var/tmp/.lab_bf', 'w'))
        ok = True
''')

C2a = es_check(QLIB + r'''
w = lab('bf')
q = load_q('/srv/es/q2.json', w['phrase'])
mm = json.dumps(q)
if 'multi_match' not in mm:
    sys.exit(1)
for p in [w['phrase']] + w['probes']:
    qq = subst(q, w['phrase'], p)
    got = [h['_id'] for h in run('kb', qq)]
    words = p.split()
    def has(i, f):
        return any(x in words for x in __import__('re').findall(r'[a-z0-9]+', w['docs'][i][f].lower()))
    want = {i for i in w['docs'] if has(i, 'title') or has(i, 'body')}
    if set(got) != want or len(got) != len(want):
        sys.exit(1)
    seen_body_only = False
    for i in got:
        if has(i, 'title'):
            if seen_body_only:
                sys.exit(1)
        else:
            seen_body_only = True
''')
C2b = es_check(QLIB + r'''
w = lab('bf')
if live_docs('kb') != w['docs']:
    sys.exit(1)
''')

b.nt('multi_match 에 필드 가중치를 줘서 제목에 나온 글을 위로',
     INTRO + '\n\n'
     '도움말 인덱스 `kb` 는 `title` 과 `body` 가 있습니다. 검색 화면은 `/srv/es/q2.json` 의 질의를 씁니다(`multi_match`, 기본 `best_fields`). '
     '그런데 제목은 딴 이야기인데 본문 몇 줄에 검색어가 여러 번 나온 짧은 글이, **제목에 검색어가 들어간 글보다 위에** 뜹니다.\n\n'
     '`/srv/es/q2.json` 을 고쳐 다음을 만족하게 하세요(검색어 문자열은 바꾸지 않습니다).\n\n'
     '- 제목에 검색어 낱말이 하나라도 있는 글은 모두, 본문에만 있는 글보다 위에 온다.\n'
     '- 찾는 글의 범위는 지금과 같다(제목이나 본문에 낱말이 하나라도 있는 글은 모두 나온다).\n\n'
     '고친 뒤 `curl ... -d @/srv/es/q2.json` 으로 직접 결과를 확인하세요. 채점은 같은 질의 틀에 다른 검색어 몇 개를 넣어서도 순서를 봅니다. `kb` 의 문서는 바꾸지 않습니다.',
     '`fields` 의 필드 이름 뒤에 `^숫자` 를 붙이면 그 필드에서 나온 점수에 곱해집니다. best_fields 는 필드별 점수 중 **가장 큰 것**을 문서 점수로 씁니다. '
     '결과의 `_score` 를 보며 가중치를 2, 3, 5 처럼 올려 보세요.',
     "cat /srv/es/q2.json\n"
     "curl -s " + CT + " '127.0.0.1:9200/kb/_search?filter_path=hits.hits._score,hits.hits._source.title' -d @/srv/es/q2.json; echo\n"
     "python3 - <<'EOF'\n"
     "import json\n"
     "q = json.load(open('/srv/es/q2.json'))\n"
     "q['query']['multi_match']['fields'] = ['title^5', 'body']\n"
     "json.dump(q, open('/srv/es/q2.json', 'w'), indent=2)\n"
     "EOF\n"
     "curl -s " + CT + " '127.0.0.1:9200/kb/_search?size=50&filter_path=hits.hits._score,hits.hits._source.title' -d @/srv/es/q2.json; echo\n\n"
     "# BM25 는 짧은 필드에 낱말이 여러 번 나오면 점수가 커서, 본문이 짧은 글이 제목에 나온 글을 이긴다. best_fields 는 필드 점수 중 큰 것 하나만 쓴다\n"
     "# 제목에 ^ 가중치를 주면 제목 점수가 곱해져 위로 온다. 범위를 줄이는 filter 를 쓰지 않으니 본문에만 있는 글도 그대로 아래에 나온다",
     S2,
     [chk('제목에 나온 글이 모두 본문에만 나온 글보다 위에 오고 범위는 같다', C2a),
      chk('kb 의 문서는 그대로다', C2b)])

# ---------- 3. most_fields: 여러 필드에 함께 나온 문서를 위로
GEN3 = r'''
PAIRS = [('garlic', 'chicken'), ('tomato', 'basil'), ('lemon', 'salmon'), ('mushroom', 'cream'), ('ginger', 'pork'), ('honey', 'carrot')]
BASE_ING = ['salt', 'pepper', 'olive oil', 'onion', 'butter', 'rice', 'water', 'soy sauce', 'flour', 'egg', 'sugar', 'potato', 'milk', 'parsley']
STEP = ('heat the pan and add the oil then stir gently for a few minutes until everything turns golden season to taste and serve warm '
        'cover with a lid and simmer on low heat let it rest before cutting slice thinly and arrange on a plate').split()
def steps(rr, n, words):
    out = [rr.choice(STEP) for _ in range(n)]
    for w, k in words:
        for _ in range(k):
            out.insert(rr.randint(0, len(out)), w)
    return ' '.join(out).capitalize() + '.'
def gen_rc(rr):
    docs, i = [], 0
    for a, bb in PAIRS:
        for _ in range(3):                      # 세 필드 모두
            i += 1
            docs.append(('r%03d' % i, {'title': rr.choice(['Easy', 'Weekend', 'Family', 'Quick', 'Classic']) + ' ' + rr.choice([a, bb]) + ' ' + rr.choice(['bowl', 'plate', 'dinner', 'stew', 'bake']) + ' with ' + rr.choice(['rice', 'noodles', 'salad', 'bread', 'greens']),
                                        'ingredients': ', '.join(rr.sample(BASE_ING, rr.randint(5, 8)) + [a, bb]),
                                        'steps': steps(rr, rr.randint(30, 45), [(a, 1), (bb, 1)])}))
        for _ in range(2):                      # 조리법에만 여러 번
            i += 1
            o = rr.choice([x for x in PAIRS if x != (a, bb)])
            docs.append(('r%03d' % i, {'title': rr.choice(['Easy', 'Weekend', 'Family', 'Quick', 'Classic']) + ' ' + o[0] + ' ' + rr.choice(['bowl', 'plate', 'dinner', 'stew', 'bake']),
                                        'ingredients': ', '.join(rr.sample(BASE_ING, rr.randint(5, 8)) + [o[0], o[1]]),
                                        'steps': steps(rr, rr.randint(8, 14), [(a, 2), (bb, rr.randint(1, 2))])}))
        i += 1                                  # 두 필드
        docs.append(('r%03d' % i, {'title': 'Simple ' + a + ' ' + rr.choice(['soup', 'toast', 'wrap']),
                                    'ingredients': ', '.join(rr.sample(BASE_ING, rr.randint(5, 8)) + [a]), 'steps': steps(rr, rr.randint(25, 40), [])}))
    rr.shuffle(docs)
    return docs
'''

S3 = es_setup(GEN3 + r'''
S = new_state('recipe-dev')
single(S)
docs = gen_rc(r)
add_dindex(S, 'recipes', 'es-node-1', docs, mappings={'properties': {'title': {'type': 'text'}, 'ingredients': {'type': 'text'}, 'steps': {'type': 'text'}}})
pair = r.choice(PAIRS)
phr = pair[0] + ' ' + pair[1]
json.dump({'query': {'multi_match': {'query': phr, 'fields': ['title', 'ingredients', 'steps']}}}, open('/srv/es/q3.json', 'w'), indent=2)
lab('mf', {'phrase': phr, 'docs': dict(docs)})
''', r'''
w = json.load(open('/var/tmp/.lab_mf'))
ids = list(w['docs'])
F = ['title', 'ingredients', 'steps']
def judge(p):
    sc = {f: fscores('recipes', f, p, ids) for f in F}
    k = {i: sum(1 for f in F if sc[f][i] > 0) for i in ids}
    k3 = [i for i in ids if k[i] == 3]
    k1 = [i for i in ids if k[i] == 1]
    if not k3 or not k1:
        return None, None
    most = min(sum(sc[f][i] for f in F) for i in k3) > max(sum(sc[f][i] for f in F) for i in k1) * 1.05
    best = min(max(sc[f][i] for f in F) for i in k3) > max(max(sc[f][i] for f in F) for i in k1)
    return most, best
ok = False
m, bst = judge(w['phrase'])
if m and bst is False:
    probes = []
    for a, bb in PAIRS:
        p = a + ' ' + bb
        if p != w['phrase'] and judge(p)[0]:
            probes.append(p)
    if len(probes) >= 2:
        w['probes'] = probes[:3]
        json.dump(w, open('/var/tmp/.lab_mf', 'w'))
        ok = True
''')

C3a = es_check(QLIB + r'''
import re
w = lab('mf')
q = load_q('/srv/es/q3.json', w['phrase'])
F = ['title', 'ingredients', 'steps']
for p in [w['phrase']] + w['probes']:
    words = p.split()
    def k(i):
        return sum(1 for f in F if any(x in words for x in re.findall(r'[a-z0-9]+', w['docs'][i][f].lower())))
    got = [h['_id'] for h in run('recipes', subst(q, w['phrase'], p))]
    want = {i for i in w['docs'] if k(i) > 0}
    if set(got) != want or len(got) != len(want):
        sys.exit(1)
    ks = [k(i) for i in got]
    last3 = max(n for n, x in enumerate(ks) if x == 3)
    first1 = min(n for n, x in enumerate(ks) if x == 1)
    if last3 > first1:
        sys.exit(1)
''')
C3b = es_check(QLIB + r'''
w = lab('mf')
if live_docs('recipes') != w['docs']:
    sys.exit(1)
''')

b.nt('most_fields 로 여러 필드에 함께 나온 레시피를 위로',
     INTRO + '\n\n'
     '레시피 인덱스 `recipes` 에는 `title`·`ingredients`·`steps` 가 있고, 검색 화면은 `/srv/es/q3.json` 의 `multi_match` 를 씁니다. '
     '검색어 재료가 제목·재료·조리법에 **모두** 나오는 레시피보다, 다른 요리인데 짧은 조리법에 그 재료 이름이 여러 번 나온 레시피가 위에 뜹니다.\n\n'
     '`/srv/es/q3.json` 을 고쳐, 세 필드 모두에 검색어 낱말이 나온 레시피가 **한 필드에만 나온 레시피보다 모두 위**에 오게 하세요. '
     '검색어 문자열과 찾는 범위(세 필드 중 어디든 낱말이 있으면 나온다)는 그대로 둡니다. 필드 가중치(`^`)는 쓰지 않습니다.\n\n'
     '채점은 같은 질의 틀에 다른 재료 검색어도 넣어 봅니다.',
     '지금 질의의 `type` 은 기본값입니다. 필드별 점수 중 가장 큰 것 하나만 쓰는 방식과, 맞은 필드의 점수를 **모두 더하는** 방식이 있습니다. '
     '`multi_match` 문서에서 `type` 값들을 비교해 보세요.',
     "cat /srv/es/q3.json\n"
     "curl -s " + CT + " '127.0.0.1:9200/recipes/_search?filter_path=hits.hits._score,hits.hits._source.title' -d @/srv/es/q3.json; echo\n"
     "python3 - <<'EOF'\n"
     "import json\n"
     "q = json.load(open('/srv/es/q3.json'))\n"
     "q['query']['multi_match']['type'] = 'most_fields'\n"
     "json.dump(q, open('/srv/es/q3.json', 'w'), indent=2)\n"
     "EOF\n"
     "curl -s " + CT + " '127.0.0.1:9200/recipes/_search?size=50&filter_path=hits.hits._score,hits.hits._source.title' -d @/srv/es/q3.json; echo\n\n"
     "# best_fields 는 가장 센 필드 하나의 점수만 써서, 짧은 조리법에 낱말이 몰린 레시피가 이긴다\n"
     "# most_fields 는 맞은 필드 점수를 더해 여러 곳에 함께 나온 문서를 올린다. 같은 효과를 bool should 에 match 세 개를 넣어 낼 수도 있다",
     S3,
     [chk('세 필드에 모두 나온 레시피가 한 필드에만 나온 레시피보다 모두 위에 온다', C3a),
      chk('recipes 의 문서는 그대로다', C3b)])

# ---------- 4. synonym 필터와 lowercase 순서: 닫고 고치고 열기
S4 = es_setup(r'''
GROUPS = [['tv', 'television'], ['wifi', 'wlan'], ['laptop', 'notebook'], ['phone', 'smartphone', 'mobile'], ['earbuds', 'earphones'], ['charger', 'adapter']]
SHOW = {'tv': 'TV', 'wifi': 'WiFi', 'wlan': 'WLAN'}
TPL = ['How do I connect my {w} to the app', 'My {w} does not turn on after the update', 'Can I use two {w} accounts at the same time',
       'Where is the reset button on the {w}', 'Why is my {w} so slow in the evening', 'How long does the {w} warranty last',
       'What should I do if the {w} screen goes black', 'Is a cracked {w} covered by repair service']
S = new_state('support-dev')
single(S)
r.shuffle(GROUPS)
rules = [', '.join(g) for g in GROUPS]
docs, i = [], 0
for g in GROUPS:
    for t in r.sample(TPL, 4):
        i += 1
        w = r.choice(g)
        w = SHOW.get(w, w) if r.random() < 0.6 else w
        docs.append(('f%03d' % i, {'question': t.format(w=w), 'answer': 'Please follow the guide in the help center or contact support.'}))
r.shuffle(docs)
ana = {'filter': {'faq_synonyms': {'type': 'synonym', 'synonyms': rules}},
       'analyzer': {'faq_search': {'type': 'custom', 'tokenizer': 'standard', 'filter': ['faq_synonyms', 'lowercase']}}}
ix = add_dindex(S, 'faq', 'es-node-1', docs, mappings={'properties': {'question': {'type': 'text', 'analyzer': 'standard', 'search_analyzer': 'faq_search'}, 'answer': {'type': 'text'}}})
ix['analysis'] = ana
ix['ahist'] = [[0, ana]]
open('/srv/es/report.txt', 'w').write('고객 문의: 검색창에 "TV" 라고 치면 television 이 들어간 글이 안 나오는데, "tv" 라고 치면 나옵니다. "WiFi" 도 마찬가지입니다.\n')
lab('syn', {'docs': dict(docs), 'groups': GROUPS, 'uuid': ix['uuid']})
''')

C4a = es_check(QLIB + r'''
import random, re
w = lab('syn')
rr = random.Random()
for g in w['groups']:
    for _ in range(2):
        x = rr.choice(g)
        x = rr.choice([x.upper(), x.capitalize(), x, x[0] + x[1:].upper()])
        want = {k for k, d in w['docs'].items() if set(re.findall(r'[a-z0-9]+', d['question'].lower())) & set(g)}
        got = {h['_id'] for h in run('faq', {'query': {'match': {'question': x}}})}
        if got != want:
            sys.exit(1)
''')
C4b = es_check(QLIB + r'''
w = lab('syn')
ix = state()['indices'].get('faq')
if not ix or ix['uuid'] != w['uuid'] or ix.get('closed') or live_docs('faq') != w['docs']:
    sys.exit(1)
''')

b.nt('대소문자 때문에 안 먹는 동의어 필터 순서 고치기',
     INTRO + '\n\n'
     'FAQ 인덱스 `faq` 의 `question` 은 색인할 때 standard, 검색할 때 동의어를 넣는 `faq_search` 분석기를 씁니다(동의어는 검색 쪽에만 있어 색인된 문서는 그대로입니다). '
     '고객 문의는 `/srv/es/report.txt` 에 있습니다.\n\n'
     '1. `GET faq/_settings` 로 `faq_search` 의 정의를 보고, `faq/_analyze` 로 `TV` 와 `tv` 가 어떤 토큰이 되는지 비교해 원인을 찾습니다.\n'
     '2. **인덱스를 다시 만들거나 문서를 다시 넣지 않고** `faq_search` 를 고칩니다. 분석 설정은 열린 인덱스에서는 바꿀 수 없으니 닫았다가 바꾸고 다시 엽니다.\n\n'
     '끝 상태: `faq` 가 열려 있고, 동의어 묶음의 어느 낱말을 어떤 대소문자로 찾아도 그 묶음의 낱말이 들어간 글이 모두 나와야 합니다.',
     '분석기의 `filter` 는 적힌 순서대로 토큰을 바꿉니다. 동의어 규칙은 소문자로 적혀 있습니다. 닫기·열기는 `POST faq/_close`, `POST faq/_open` 이고, '
     '바꿀 때는 `PUT faq/_settings` 에 바꿀 분석기 정의만 보내면 됩니다.',
     "curl -s '127.0.0.1:9200/faq/_settings?pretty' | grep -A12 analysis\n"
     "curl -s " + CT + " 127.0.0.1:9200/faq/_analyze -d '{\"analyzer\": \"faq_search\", \"text\": \"TV\"}'; echo\n"
     "curl -s " + CT + " 127.0.0.1:9200/faq/_analyze -d '{\"analyzer\": \"faq_search\", \"text\": \"tv\"}'; echo\n"
     "curl -s -X POST 127.0.0.1:9200/faq/_close; echo\n"
     "curl -s -X PUT " + CT + " 127.0.0.1:9200/faq/_settings -d '{\"analysis\": {\"analyzer\": {\"faq_search\": {\"type\": \"custom\", \"tokenizer\": \"standard\", \"filter\": [\"lowercase\", \"faq_synonyms\"]}}}}'; echo\n"
     "curl -s -X POST 127.0.0.1:9200/faq/_open; echo\n"
     "curl -s " + CT + " '127.0.0.1:9200/faq/_search?filter_path=hits.hits._source.question' -d '{\"query\": {\"match\": {\"question\": \"TV\"}}}'; echo\n\n"
     "# 동의어 필터가 lowercase 앞에 있으면 'TV' 가 소문자 규칙 'tv' 와 맞지 않은 채 지나가고 나서야 소문자가 된다. lowercase 를 먼저 둔다\n"
     "# 동의어를 검색 분석기에만 두면 규칙을 바꿀 때 닫기·열기만 하면 되고 다시 색인할 필요가 없다. 닫혀 있는 동안은 검색이 index_closed_exception 으로 실패한다",
     S4,
     [chk('어떤 대소문자로 찾아도 동의어 묶음의 글이 모두 나온다', C4a),
      chk('같은 인덱스가 열려 있고 문서는 그대로다', C4b)])

# ---------- 5. 하이라이트 조각: 화면에 넣을 한 문장, <mark>, html 이스케이프
S5 = es_setup(r'''
WORDS = ['maintenance', 'outage', 'payment', 'login', 'update', 'password', 'delivery', 'coupon']
SENTS = ['The {w} window starts at 02:00 and ends at 04:00.', 'During the {w} you may see a short delay.', 'Our R&D team prepared the {w} notes for partners.',
         'Open the <Settings> menu to check the {w} status.', 'If the {w} fails, the app shows the error page.', 'We will post a new notice when the {w} is over.',
         'Thank you for your patience while we work on this.', 'Contact support if the problem continues after the {w}.', 'Prices and orders are not affected.',
         'Older apps may need a restart to receive the {w} message.', 'Use the code A<B only when the support team asks you.']
S = new_state('notice-dev')
single(S)
docs = []
for i in range(24):
    ws = r.sample(WORDS, 2)
    ss = r.sample(SENTS, r.randint(3, 5))
    body = ' '.join(x.format(w=r.choice(ws)) for x in ss)
    title = r.choice(['Scheduled {w} notice', 'About the {w} on Friday', 'Notice: {w}', 'Changes to {w}']).format(w=ws[0]).capitalize() if r.random() < 0.7 else 'Service notice %d' % (i + 1)
    if i == 0:
        body = 'Open the <Settings> menu to check the maintenance status. ' + SENTS[6] + ' Our R&D team prepared the maintenance notes for partners.'
    docs.append(('n%03d' % (i + 1), {'title': title, 'date': '2026-12-%02d' % r.randint(1, 16), 'body': body}))
r.shuffle(docs)
add_dindex(S, 'notices', 'es-node-1', docs, mappings={'properties': {'title': {'type': 'text'}, 'date': {'type': 'date'}, 'body': {'type': 'text'}}})
json.dump({'query': {'multi_match': {'query': 'maintenance', 'fields': ['title', 'body']}}}, open('/srv/es/q5.json', 'w'), indent=2)
lab('hl', {'docs': dict(docs), 'words': WORDS})
''')

C5a = es_check(QLIB + r'''
import re
w = lab('hl')
q = load_q('/srv/es/q5.json', 'maintenance')
for p in ['maintenance'] + [x for x in w['words'] if x != 'maintenance']:
    hs = run('notices', subst(q, 'maintenance', p))
    want = {k for k, d in w['docs'].items() if p in re.findall(r'[a-z0-9]+', (d['title'] + ' ' + d['body']).lower())}
    if {h['_id'] for h in hs} != want:
        sys.exit(1)
    for h in hs:
        d = w['docs'][h['_id']]
        if set(h.get('_source', {})) != {'title', 'date'}:
            sys.exit(1)
        hl = h.get('highlight', {})
        inbody = p in re.findall(r'[a-z0-9]+', d['body'].lower())
        if set(hl) != ({'body'} if inbody else set()):
            sys.exit(1)
        if inbody:
            fr = hl['body']
            if len(fr) != 1 or '<mark>' + p not in fr[0].lower().replace('<MARK>', '<mark>'):
                sys.exit(1)
            plain = fr[0].replace('<mark>', '').replace('</mark>', '')
            if '<' in plain or '>' in plain or re.search(r'&(?!(amp|lt|gt|quot|#x27|#x2F);)', plain):
                sys.exit(1)
            if len(re.findall(r'[.!?](\s|$)', plain)) > 1:
                sys.exit(1)
''')

b.nt('화면에 넣을 하이라이트 조각 만들기',
     INTRO + '\n\n'
     '공지 인덱스 `notices`(`title`, `date`, `body`)의 검색 결과 화면을 만듭니다. 지금 질의는 `/srv/es/q5.json` 입니다. 화면 개발자의 요청은 이렇습니다.\n\n'
     '- 결과마다 `_source` 는 `title` 과 `date` 만 받는다(본문 전체는 보내지 않는다).\n'
     '- 본문에서 검색어가 나온 **가장 좋은 문장 하나**만 미리보기로 받는다. 제목은 하이라이트하지 않는다.\n'
     '- 검색어는 `<mark>` 와 `</mark>` 로 감싼다.\n'
     '- 하이라이트 조각을 화면 HTML 에 **그대로** 넣는다. 본문에는 `<Settings>`, `R&D`, `A<B` 같은 글자가 있으니, 조각 안의 이런 글자는 HTML 로 이스케이프되어 와야 한다.\n\n'
     '`/srv/es/q5.json` 을 고쳐 위 요청을 맞추세요(검색어 `maintenance` 와 `multi_match` 부분은 그대로 둡니다). 채점은 같은 질의 틀에 다른 검색어도 넣어 봅니다.',
     '`highlight` 에는 `pre_tags`/`post_tags`, `fields`, 필드별 `number_of_fragments`, 그리고 조각 안의 글자를 HTML 로 바꾸는 `encoder` 옵션이 있습니다. '
     '기본 조각 수는 5개입니다. `_source` 에는 받을 필드 이름 목록을 줄 수 있습니다.',
     "cat /srv/es/q5.json\n"
     "cat > /srv/es/q5.json <<'EOF'\n"
     "{\n"
     "  \"_source\": [\"title\", \"date\"],\n"
     "  \"query\": {\"multi_match\": {\"query\": \"maintenance\", \"fields\": [\"title\", \"body\"]}},\n"
     "  \"highlight\": {\"pre_tags\": [\"<mark>\"], \"post_tags\": [\"</mark>\"], \"encoder\": \"html\",\n"
     "                \"fields\": {\"body\": {\"number_of_fragments\": 1}}}\n"
     "}\n"
     "EOF\n"
     "curl -s " + CT + " '127.0.0.1:9200/notices/_search?size=3&pretty' -d @/srv/es/q5.json\n\n"
     "# 하이라이트는 원문 조각을 그대로 잘라 오므로 encoder 를 html 로 두지 않으면 본문의 <Settings> 가 화면에서 태그로 해석된다\n"
     "# 조각은 문장 단위로 잘리고 number_of_fragments 1 이면 검색어가 가장 많이 나온 문장 하나만 온다. 0 으로 두면 필드 전체가 온다",
     S5,
     [chk('본문 한 문장 조각이 <mark> 와 이스케이프된 글자로 오고 _source 는 title·date 만이다', C5a)])

# ---------- 6. 부분 일치 결과는 그대로, 이름이 정확히 같은 상품만 맨 위로
S6 = es_setup(r'''
ADJ = ['Wireless', 'Gaming', 'Silent', 'Ergonomic', 'Compact', 'Bluetooth', 'Portable']
NOUN = ['Mouse', 'Keyboard', 'Headset', 'Speaker', 'Webcam']
ACC = ['Pad', 'Stand', 'Cable', 'Case', 'Cover']
FILL = ('built for long work days with a quiet click and a long battery life it pairs in seconds and comes with a two year warranty '
        'the body is light and the finish resists fingerprints').split()
def desc(n, words):
    out = [r.choice(FILL) for _ in range(n)]
    for w_ in words:
        out.insert(r.randint(0, len(out)), w_)
    return ' '.join(out).capitalize() + '.'
S = new_state('shop-dev')
single(S)
names = set()
mains = []
while len(mains) < 9:
    n = r.choice(ADJ) + ' ' + r.choice(NOUN)
    if n not in names:
        names.add(n)
        mains.append(n)
docs, i = [], 0
for n in mains:
    i += 1
    docs.append(('s%03d' % i, {'name': n, 'description': desc(r.randint(25, 35), [])}))
    for _ in range(2):
        acc = n.split()[1] + ' ' + r.choice(ACC)
        if acc in names:
            continue
        names.add(acc)
        i += 1
        a, nn = n.lower().split()
        docs.append(('s%03d' % i, {'name': acc, 'description': desc(r.randint(5, 9), ['for', a, nn, 'and', 'any', a, nn] + [a] * r.randint(0, 1))}))
r.shuffle(docs)
add_dindex(S, 'catalog', 'es-node-1', docs, mappings={'properties': {'name': TK, 'description': {'type': 'text'}}})
x = r.choice(mains)
json.dump({'query': {'multi_match': {'query': x, 'fields': ['name', 'description']}}}, open('/srv/es/q6.json', 'w'), indent=2)
lab('ex', {'phrase': x, 'docs': dict(docs), 'mains': mains})
''', r'''
w = json.load(open('/var/tmp/.lab_ex'))
def top(p):
    r_ = _search('catalog', {'size': 100, 'query': {'multi_match': {'query': p, 'fields': ['name', 'description']}}})['hits']['hits']
    return [h['_id'] for h in r_]
byname = {d['name']: k for k, d in w['docs'].items()}
hs = top(w['phrase'])
ok = bool(hs) and hs[0] != byname[w['phrase']] and len(hs) >= 4
if ok:
    pr = [m for m in w['mains'] if m != w['phrase'] and len(top(m)) >= 3]
    acc = [d['name'] for d in w['docs'].values() if d['name'] not in w['mains']]
    ok = len(pr) >= 2 and len(acc) >= 1
    w['probes'] = pr[:2] + acc[:1]
    json.dump(w, open('/var/tmp/.lab_ex', 'w'))
''')

C6a = es_check(QLIB + r'''
w = lab('ex')
q = load_q('/srv/es/q6.json', w['phrase'])
byname = {d['name']: k for k, d in w['docs'].items()}
for p in [w['phrase']] + w['probes']:
    naive = run('catalog', {'query': {'multi_match': {'query': p, 'fields': ['name', 'description']}}})
    got = run('catalog', subst(q, w['phrase'], p))
    if {h['_id'] for h in got} != {h['_id'] for h in naive} or len(got) != len(naive):
        sys.exit(1)
    if not got or got[0]['_id'] != byname[p]:
        sys.exit(1)
''')
C6b = es_check(QLIB + r'''
w = lab('ex')
if live_docs('catalog') != w['docs']:
    sys.exit(1)
''')

b.nt('부분 일치 결과는 그대로 두고 이름이 정확히 같은 상품만 맨 위로',
     INTRO + '\n\n'
     '상품 인덱스 `catalog` 의 `name` 은 text 이고 하위 필드 `name.keyword`(keyword)가 있습니다. 검색 질의는 `/srv/es/q6.json` 입니다. '
     '고객이 상품 이름을 **그대로** 쳤는데, 그 상품보다 설명에 같은 낱말이 여러 번 나오는 액세서리가 먼저 나옵니다.\n\n'
     '`/srv/es/q6.json` 을 고쳐 다음을 만족하게 하세요.\n\n'
     '- 검색어와 이름이 **정확히 같은** 상품이 있으면 맨 위에 온다.\n'
     '- 결과에 나오는 상품의 범위는 지금 질의와 똑같다(정확히 같은 상품이 없어도 지금처럼 부분 일치 결과가 나온다).\n\n'
     '검색어 문자열은 그대로 두세요. 채점은 같은 질의 틀에 다른 상품 이름도 넣어 봅니다.',
     '`bool` 의 `must` 에 지금 질의를 두면 범위가 그대로이고, `should` 에 둔 조건은 범위는 바꾸지 않고 맞으면 점수만 더합니다. '
     'text 필드는 낱말로 쪼개져 있어 "정확히 같은 이름"을 가리지 못하니, 쪼개지지 않은 하위 필드를 쓰세요. 점수 차이가 충분하도록 `boost` 를 줍니다.',
     "cat /srv/es/q6.json; X=$(python3 -c 'import json; print(json.load(open(\"/srv/es/q6.json\"))[\"query\"][\"multi_match\"][\"query\"])')\n"
     "curl -s " + CT + " '127.0.0.1:9200/catalog/_search?filter_path=hits.hits._score,hits.hits._source.name' -d @/srv/es/q6.json; echo\n"
     "cat > /srv/es/q6.json <<EOF\n"
     "{\"query\": {\"bool\": {\n"
     "  \"must\": [{\"multi_match\": {\"query\": \"$X\", \"fields\": [\"name\", \"description\"]}}],\n"
     "  \"should\": [{\"term\": {\"name.keyword\": {\"value\": \"$X\", \"boost\": 10}}}]\n"
     "}}}\n"
     "EOF\n"
     "curl -s " + CT + " '127.0.0.1:9200/catalog/_search?filter_path=hits.hits._score,hits.hits._source.name' -d @/srv/es/q6.json; echo\n\n"
     "# should 에 둔 term 은 문서를 거르지 않고 정확히 같은 이름에만 점수를 더한다. must 나 filter 에 두면 부분 일치 결과가 사라진다\n"
     "# text 의 match_phrase 는 'Wireless Mouse Pad' 같은 더 긴 이름과도 맞아서 정확히 같은지 가리지 못한다. keyword 는 문자열 전체로 비교한다",
     S6,
     [chk('이름이 같은 상품이 맨 위이고 결과 범위는 지금 질의와 같다', C6a),
      chk('catalog 의 문서는 그대로다', C6b)])

b.fill('tie_breaker 를 준 best_fields 점수 계산하기',
       '`{"multi_match": {"query": "refund", "fields": ["title", "body", "tags"], "type": "best_fields", "tie_breaker": 0.3}}` 로 찾았더니, 어떤 문서의 필드별 점수가 '
       '`title` 4.0, `body` 2.0, `tags` 1.0 이었습니다. 이 문서의 점수는 얼마일까요?',
       'best_fields 는 가장 큰 필드 점수를 쓰고, tie_breaker 는 나머지 필드 점수에 곱해 더합니다.',
       '문서 점수 = {0}',
       ['4.9', '4.0', '7.0', '5.2'], [0],
       '가장 큰 4.0 에 나머지 합(2.0 + 1.0)의 0.3 배인 0.9 를 더해 4.9 입니다. tie_breaker 가 0 이면 4.0(가장 센 필드 하나), 1 이면 7.0 으로 most_fields 처럼 모두 더한 값이 됩니다. '
       '그래서 tie_breaker 는 "한 필드에 몰린 문서"와 "여러 필드에 걸친 문서" 사이를 조절하는 손잡이입니다.')

b.choice('검색창 자동완성에 맞는 분석기 고르기',
         '상품 검색창에 `블루` 까지만 쳐도 `블루투스스피커` 가 제안되게 하려 합니다(앞글자부터 이어서 입력). 문서 수가 많아 검색은 빨라야 합니다. 어떻게 색인하는 것이 가장 알맞을까요?',
         '사용자가 치는 글자는 늘 이름의 앞부분입니다. 색인 크기와 검색 속도도 함께 따져 보세요.',
         ['edge_ngram 으로 앞부분 조각만 색인하고, 검색어는 standard 로 통째로 맞춘다',
          'ngram 으로 모든 위치의 조각을 색인하고, 검색어도 같은 ngram 으로 잘라서 맞춘다',
          'keyword 로 이름 전체를 색인하고, 검색어 뒤에 * 를 붙인 wildcard 질의로 찾는다',
          'standard 로 색인한 채 두고, 검색할 때 match_phrase 로 낱말 순서까지 맞춘다'], 0,
         'edge_ngram 은 `블`, `블루`, `블루투` 처럼 앞에서부터 자른 조각만 만들어 ngram 보다 색인이 작고, 검색어를 standard 로 통째로 두면 조각 하나와 바로 맞습니다. '
         'ngram 은 가운데 글자까지 맞추는 대신 색인이 크고, 검색어까지 ngram 으로 자르면 엉뚱한 조각이 섞입니다(1번 실습). '
         'keyword + wildcard 는 결과는 맞지만 문서마다 문자열을 훑어 느리고, standard 는 `블루투스스피커` 를 토큰 하나로 둬서 `블루` 와 맞지 않습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''# standard 는 무선마우스를 토큰 하나로 둔다. ngram 으로 자르면 마우스 조각이 생긴다
curl -s -H 'Content-Type: application/json' 127.0.0.1:9200/goods/_analyze -d '{"analyzer": "standard", "text": "무선마우스 블랙"}'; echo
curl -s -H 'Content-Type: application/json' 127.0.0.1:9200/_analyze -d '{"tokenizer": {"type": "ngram", "min_gram": 2, "max_gram": 3, "token_chars": ["letter", "digit"]}, "text": "무선마우스"}'; echo

# 색인할 때는 ngram 분석기, 검색할 때(search_analyzer)는 standard 를 쓰는 인덱스를 만든다
curl -s -X PUT -H 'Content-Type: application/json' 127.0.0.1:9200/goods-v2 -d '{
  "settings": {"analysis": {
    "tokenizer": {"ko_ng": {"type": "ngram", "min_gram": 2, "max_gram": 3, "token_chars": ["letter", "digit"]}},
    "analyzer": {"ko_ngram": {"type": "custom", "tokenizer": "ko_ng", "filter": ["lowercase"]}}}},
  "mappings": {"properties": {
    "name": {"type": "text", "analyzer": "ko_ngram", "search_analyzer": "standard"},
    "price": {"type": "long"}}}}'; echo

curl -s -X POST -H 'Content-Type: application/json' '127.0.0.1:9200/_reindex?refresh=true' -d '{"source": {"index": "goods"}, "dest": {"index": "goods-v2"}}'; echo
curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/goods-v2/_search?filter_path=hits.hits._source.name' -d '{"query": {"match": {"name": "마우스"}}}'; echo

# standard 는 띄어쓰기 덩어리(무선마우스)를 토큰 하나로 둬서 '마우스' 토큰과 맞지 않는다. ngram 으로 색인하면 마우·마우스·우스 조각이 생긴다
# 검색어까지 ngram 으로 자르면 '마우스' 가 '우스' 조각으로 하우스슬리퍼와도 맞는다. 검색 분석기는 standard 로 두어 검색어를 통째로 조각과 맞춘다''',
    2: '''curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/kb/_search?filter_path=hits.hits._score,hits.hits._source.title&pretty' -d @/srv/es/q2.json

# 제목 점수를 5배로 친다
```edit /srv/es/q2.json
-        "title",
+        "title^5",
```

curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/kb/_search?size=50&filter_path=hits.hits._score,hits.hits._source.title&pretty' -d @/srv/es/q2.json

# BM25 는 짧은 필드에 낱말이 여러 번 나오면 점수가 커서, 본문이 짧은 글이 제목에 나온 글을 이긴다. best_fields 는 필드 점수 중 큰 것 하나만 쓴다
# 제목에 ^ 가중치를 주면 제목 점수가 곱해져 위로 온다. 범위를 줄이는 filter 를 쓰지 않으니 본문에만 있는 글도 그대로 아래에 나온다''',
    3: '''curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/recipes/_search?filter_path=hits.hits._score,hits.hits._source.title&pretty' -d @/srv/es/q3.json

# 기본값 best_fields 는 가장 높은 필드 하나의 점수만 쓴다. 맞은 필드의 점수를 모두 더하게 한다
```edit /srv/es/q3.json
     "multi_match": {
+      "type": "most_fields",
```

curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/recipes/_search?size=50&filter_path=hits.hits._score,hits.hits._source.title&pretty' -d @/srv/es/q3.json

# best_fields 는 가장 센 필드 하나의 점수만 써서, 짧은 조리법에 낱말이 몰린 레시피가 이긴다
# most_fields 는 맞은 필드 점수를 더해 여러 곳에 함께 나온 문서를 올린다. 같은 효과를 bool should 에 match 세 개를 넣어 낼 수도 있다''',
    5: '''cat /srv/es/q5.json

# 맨 바깥에 _source 와 highlight 를 더한다. encoder 가 html 이면 본문의 < 와 & 를 바꿔 준다
```edit /srv/es/q5.json
 {
+  "_source": ["title", "date"],
+  "highlight": {
+    "pre_tags": ["<mark>"],
+    "post_tags": ["</mark>"],
+    "encoder": "html",
+    "fields": {"body": {"number_of_fragments": 1}}
+  },
   "query": {
```

curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/notices/_search?size=3&pretty' -d @/srv/es/q5.json

# 하이라이트는 원문 조각을 그대로 잘라 오므로 encoder 를 html 로 두지 않으면 본문의 <Settings> 가 화면에서 태그로 해석된다
# 조각은 문장 단위로 잘리고 number_of_fragments 1 이면 검색어가 가장 많이 나온 문장 하나만 온다. 0 으로 두면 필드 전체가 온다''',
    6: EX + '''# query 에 적힌 이름을 봐 둔다. 아래에서 value 에 똑같이 넣는다
cat /srv/es/q6.json
curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/catalog/_search?filter_path=hits.hits._score,hits.hits._source.name&pretty' -d @/srv/es/q6.json

# 지금 질의를 bool 의 must 안에 넣는다. 결과에 나오는 상품은 여기서 정해진다
```edit /srv/es/q6.json
   "query": {
+    "bool": {"must": {
     "multi_match": {
```

# should 에는 이름이 정확히 같은 상품에 점수를 더하는 조건을 둔다
```edit /srv/es/q6.json
       ]
     }
+    }, "should": {"term": {"name.keyword": {"value": "Compact Headset", "boost": 10}}}}
   }
```

curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/catalog/_search?filter_path=hits.hits._score,hits.hits._source.name&pretty' -d @/srv/es/q6.json

# should 에 둔 term 은 문서를 거르지 않고 정확히 같은 이름에만 점수를 더한다. must 나 filter 에 두면 부분 일치 결과가 사라진다
# text 의 match_phrase 는 'Wireless Mouse Pad' 같은 더 긴 이름과도 맞아서 정확히 같은지 가리지 못한다. keyword 는 문자열 전체로 비교한다''',
})

if __name__ == '__main__':
    preview(b)
