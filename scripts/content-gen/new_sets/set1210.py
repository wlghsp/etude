import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1210: Elasticsearch 단원 152(기초) 실습 — 매핑(text/keyword)·분석기(토큰)·역색인을 손으로 확인한다. 단원 끝(112 뒤)에 둔다.
# 근거: 2026-12-15 미들웨어 나누기(docs/specs/spec_middleware_split.md) 뒤 Elasticsearch 분야 실습 비율 29%. 기초 단원 152 는 62(퀴즈만)·112(실습 5).
#   백로그 gap_middleware.md D13 "매핑·분석기", 62 를 손으로 해 보는 짝.
# 샌드박스 linux: Elasticsearch 는 없다. _mapping·_analyze 응답과 같은 꼴의 파일을 읽고, python3 로 작은 역색인을 직접 만들어
#   검색 결과가 왜 그렇게 나오는지 재현한다(1115 와 같은 방식). 값은 setup 마다 무작위이고 기대값은 /var/tmp/.lab_* 에 남긴다
#   (학습자가 root 라 읽을 수 있지만 위협 모델 안이다). 분석은 standard 분석기를 단순화한 규칙(소문자, 영문자·숫자가 아닌 곳에서 자름)이고,
#   문제의 글자는 영문자·숫자·공백·-·/·,·( ) 만 써서 실제 standard 분석기 결과와 같게 했다(밑줄·마침표·따옴표는 실제 규칙이 달라 쓰지 않는다).
# 비교한 세트: 62(역색인·text/keyword·query/filter 개념 퀴즈), 112(health·docs.count·검색 JSON 따옴표·오류 type·_bulk 형식),
#   76(분석기 3단계·BM25 퀴즈), 1115:5(매핑의 필드 수 세기). 겹치지 않게: 매핑에서 정확히 일치 검색이 되는 필드 경로 고르기,
#   _analyze 토큰과 term 질의, 역색인 직접 만들기, match 의 or/and, keyword 필드 집계 버킷(대소문자), text 필드 집계 오류 고치기만 다룬다.

E = "/srv/es"
GEN = r'''import json, random, os, re
r = random.Random()
D = '/srv/es'; H = '/var/tmp'
os.makedirs(D, exist_ok=True)
def w(p, s):
    open(p, 'w').write(s)
def toks(t):
    return re.findall(r'[a-z0-9]+', t.lower())

A = ['Wireless', 'Ergonomic', 'Compact', 'Mechanical', 'Portable', 'Slim', 'Silent']
B = ['Mouse', 'Keyboard', 'Hub', 'Charger', 'Stand', 'Headset', 'Webcam']
C = ['M720', 'K8', 'X200', 'Pro', 'Mini', 'S3', 'Air']
X = ['USB-C', 'Wi-Fi', 'Black/Gray', '2-Pack', 'Bluetooth 5', '4K HDMI', 'White/Blue', 'Multi-Device']
def title():
    a, b_, c, x = r.choice(A), r.choice(B), r.choice(C), r.choice(X)
    f = r.choice(['{a} {b} {c}, {x}', '{a} {b} {c} ({x})', '{a} {b} - {x} {c}', '{x} {a} {b} {c}'])
    return f.format(a=a, b=b_, c=c, x=x)

# 1. 매핑
kw = {"type": "keyword"}
tx = {"type": "text"}
tk = {"type": "text", "fields": {"keyword": {"type": "keyword", "ignore_above": 256}}}
aggf = r.choice(['category', 'color'])
props = {
    "title": r.choice([tx, tk]),
    "description": tx,
    "brand": kw,
    "sku": kw,
    "category": tk if aggf == 'category' else r.choice([kw, tk]),
    "color": tk if aggf == 'color' else r.choice([kw, tk]),
    "tags": r.choice([kw, tx]),
    "price": {"type": "float"},
    "created_at": {"type": "date"},
    "seller": {"properties": {"id": kw, "name": r.choice([tx, tk])}},
}
keys = list(props); r.shuffle(keys)
props = {k: props[k] for k in keys}
w(f'{D}/mapping.json', json.dumps({"products": {"mappings": {"properties": props}}}, indent=2) + '\n')
def exact(p, pre=''):
    out = []
    for k, v in p.items():
        if v.get('type') == 'keyword': out.append(pre + k)
        for sk, sv in v.get('fields', {}).items():
            if sv.get('type') == 'keyword': out.append(pre + k + '.' + sk)
        out += exact(v.get('properties', {}), pre + k + '.')
    return out
w(f'{H}/.lab_exact', '\n'.join(sorted(exact(props))) + '\n')

# 2. _analyze 와 term 질의
while True:
    t = title()
    hy = [x for x in X if '-' in x and x in t]
    if hy: break
low = t.lower()
tl = []
for i, m in enumerate(re.finditer(r'[a-z0-9]+', low)):
    tl.append({"token": m.group(), "start_offset": m.start(), "end_offset": m.end(), "type": "<NUM>" if m.group().isdigit() else "<ALPHANUM>", "position": i})
w(f'{D}/analyze.json', json.dumps({"tokens": tl}, indent=2) + '\n')
w(f'{D}/analyze_request.txt', 'POST products/_analyze\n' + json.dumps({"field": "title", "text": t}) + '\n')
words = re.findall(r'[A-Za-z0-9]+', t)
toks2 = [x['token'] for x in tl]
cand = []
hit = [x for x in toks2 if not x.isdigit()]
r.shuffle(hit)
cand += hit[:2]
caps = [x for x in words if x != x.lower()]
r.shuffle(caps)
cand += caps[:1]
cand.append(hy[0].lower())
long_ = [x for x in toks2 if len(x) >= 6]
if long_: cand.append(long_[0][:4])
cand.append(r.choice(['usb', 'hdmi', 'gray', 'pack', 'blue', 'fi']))
seen = []
for c in cand:
    if c not in seen: seen.append(c)
r.shuffle(seen)
w(f'{D}/queries.txt', '\n'.join(seen) + '\n')
w(f'{H}/.lab_hits', '\n'.join(c for c in seen if c in toks2) + '\n')

# 3~5. 문서
BR = ['Nova', 'nova', 'Arco', 'ARCO', 'Kibo', 'Zento']
while True:
    n = r.randint(12, 15)
    docs = []
    for i in range(n):
        docs.append({"id": f"p{i+1:02d}", "title": title(), "brand": r.choice(BR)})
    inv = {}
    for d in docs:
        for k in set(toks(d['title'])):
            inv.setdefault(k, []).append(d['id'])
    d0 = r.choice(docs)
    ws = [x for x in re.findall(r'[A-Za-z0-9]+', d0['title']) if not x.isdigit()]
    r.shuffle(ws)
    q = ws[:2]
    if len(q) < 2 or q[0].lower() == q[1].lower(): continue
    s1, s2 = set(inv[q[0].lower()]), set(inv[q[1].lower()])
    o, a = sorted(s1 | s2), sorted(s1 & s2)
    if len(o) > len(a) >= 1 and len(o) < n: break
w(f'{D}/docs.ndjson', ''.join(json.dumps(d) + '\n' for d in docs))
w(f'{H}/.lab_inv', ''.join(f'{k} {",".join(sorted(v))}\n' for k, v in sorted(inv.items())))
qs = ' '.join(q)
w(f'{D}/search.txt', 'GET products/_search\n' + json.dumps({"query": {"match": {"title": {"query": qs}}}}) + '\n\nGET products/_search\n'
  + json.dumps({"query": {"match": {"title": {"query": qs, "operator": "and"}}}}) + '\n')
w(f'{H}/.lab_match', ','.join(o) + '\n' + ','.join(a) + '\n')
cnt = {}
for d in docs: cnt[d['brand']] = cnt.get(d['brand'], 0) + 1
w(f'{H}/.lab_agg', ''.join(f'{k} {v}\n' for k, v in sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))))

# 6. text 필드 집계 오류
aname = r.choice(['by_' + aggf, aggf + 's', 'top_' + aggf])
asize = r.choice([5, 10, 20])
w(f'{D}/agg.json', json.dumps({"size": 0, "aggs": {aname: {"terms": {"field": aggf, "size": asize}}}}, indent=2) + '\n')
msg = ("Text fields are not optimised for operations that require per-document field data like aggregations and sorting, so these operations are disabled by default. "
       f"Please use a keyword field instead. Alternatively, set fielddata=true on [{aggf}] in order to load field data by uninverting the inverted index. Note that this can use significant memory.")
w(f'{D}/agg_error.json', json.dumps({"error": {"root_cause": [{"type": "illegal_argument_exception", "reason": msg}], "type": "search_phase_execution_exception",
  "reason": "all shards failed", "phase": "query", "grouped": True, "failed_shards": [{"shard": 0, "index": "products", "node": "es-data-1",
  "reason": {"type": "illegal_argument_exception", "reason": msg}}], "caused_by": {"type": "illegal_argument_exception", "reason": msg}}, "status": 400}, indent=2) + '\n')
w(f'{H}/.lab_aggfix', f'{aname} {aggf}.keyword {asize}\n')
'''
SETUP = (f"rm -rf {E} /tmp/*.txt /tmp/*.json /var/tmp/.lab_*; mkdir -p {E}; "
         f"echo {base64.b64encode(GEN.encode()).decode()} | base64 -d > /var/tmp/.lab_gen.py && python3 /var/tmp/.lab_gen.py; rc=$?; rm -f /var/tmp/.lab_gen.py; exit $rc")


def same(f, h):
    """빈 줄과 줄 끝 공백을 빼고 기대값과 같은지"""
    return f'[ -s {h} ] && [ "$(sed "s/[ \\t]*$//" {f} 2>/dev/null | grep .)" = "$(grep . {h})" ]'


AGGCHK = r'''import json, sys
name, field, size = open('/var/tmp/.lab_aggfix').read().split()
d = json.load(open('/srv/es/agg.json'))
t = d['aggs'][name]['terms']
ok = set(d) == {'size', 'aggs'} and d['size'] == 0 and list(d['aggs']) == [name] and set(t) == {'field', 'size'} and t['field'] == field and t['size'] == int(size)
sys.exit(0 if ok else 1)
'''


def py(code):
    return f"echo {base64.b64encode(code.encode()).decode()} | base64 -d | python3 - 2>/dev/null"


b = SetBuilder(1210, 'Elasticsearch 매핑·분석기 손연습: text 와 keyword, 토큰, 역색인을 직접 만들어 보기',
               '입문 퀴즈에서 본 역색인·분석기·text 와 keyword 를 손으로 확인합니다. 이 실습 환경에는 Elasticsearch 가 없어서 _mapping·_analyze 응답과 같은 꼴의 파일을 읽고, '
               'python3 로 작은 역색인을 직접 만들어 검색 결과가 왜 그렇게 나오는지 재현합니다.',
               'linux', 'Elasticsearch', 152, 125, '🔤',
               [{"title": "Elasticsearch: Mapping (text 와 keyword)", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/mapping-types.html"},
                {"title": "Elasticsearch: Analyze API", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/indices-analyze.html"},
                {"title": "Elasticsearch: Standard analyzer", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/analysis-standard-analyzer.html"},
                {"title": "Elasticsearch: Match query", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/query-dsl-match-query.html"}], 1210)
b.use_case = '검색어를 넣었는데 문서가 안 나오거나 너무 많이 나올 때, 집계가 오류를 내거나 같은 값이 두 칸으로 갈릴 때 매핑과 토큰을 보고 이유를 짚을 수 있어요.'

b.nt('매핑에서 정확히 일치 검색이 되는 필드 고르기',
     f'`{E}/mapping.json` 은 `GET products/_mapping` 의 응답입니다. `text` 필드는 저장할 때 분석기가 잘게 자른 토큰으로 색인되고, `keyword` 필드는 값 전체가 한 덩어리로 색인됩니다. '
     '그래서 "값 전체가 정확히 같은 문서"를 찾는 `term` 질의와 집계·정렬은 `keyword` 필드에 씁니다.\n\n'
     '`type` 이 `keyword` 인 필드의 경로를 모두 찾아 **이름순으로** 한 줄에 하나씩 `/tmp/exact.txt` 에 쓰세요. 경로는 이렇게 씁니다.\n\n'
     '- 하위 필드(`fields` 안, multi-field): `title.keyword` 처럼 `부모.하위`\n'
     '- 객체 안의 필드(`properties` 안): `seller.id` 처럼 `객체.필드`',
     '한 필드가 `"type": "text"` 이면서 `"fields": {"keyword": {"type": "keyword"}}` 를 가지면, 원래 이름은 text 이고 `이름.keyword` 는 keyword 입니다. 파일이 길지 않으니 `cat` 으로 열어 `"type": "keyword"` 를 하나씩 찾고, 바깥 이름부터 점으로 이으면 됩니다.',
     f"python3 - <<'EOF' | sort > /tmp/exact.txt\nimport json\nprops = json.load(open('{E}/mapping.json'))['products']['mappings']['properties']\n"
     "def walk(p, pre=''):\n    for k, v in p.items():\n        if v.get('type') == 'keyword':\n            print(pre + k)\n"
     "        for sk, sv in v.get('fields', {}).items():\n            if sv.get('type') == 'keyword':\n                print(pre + k + '.' + sk)\n"
     "        walk(v.get('properties', {}), pre + k + '.')\nwalk(props)\nEOF\ncat /tmp/exact.txt\n\n"
     "# 문자열을 매핑 없이 넣으면(동적 매핑) text 와 .keyword 하위 필드가 함께 생긴다. 하위 필드는 같은 값을 두 방식으로 색인하므로 디스크를 더 쓴다\n"
     "# ignore_above: 256 은 256자보다 긴 값은 keyword 쪽에 색인하지 않는다는 뜻이다(긴 본문을 keyword 로 두지 않는다)",
     SETUP,
     [chk('keyword 필드 경로가 빠짐없이 이름순으로 있다', same('/tmp/exact.txt', '/var/tmp/.lab_exact'))])

b.nt('_analyze 토큰으로 term 질의 결과 맞혀 보기',
     f'`{E}/analyze_request.txt` 는 상품 제목 하나를 `title` 필드의 분석기로 잘라 보는 요청이고(`_analyze` API: 이 글이 어떤 토큰으로 색인되는지 보여 줍니다), '
     f'`{E}/analyze.json` 이 그 응답입니다. 이 제목의 문서 하나만 있는 인덱스에서, `{E}/queries.txt` 의 값을 하나씩 `{{"term": {{"title": "값"}}}}` 질의로 찾으려 합니다.\n\n'
     '`term` 질의는 검색어를 **분석하지 않고** 토큰과 글자 하나까지 같은지만 봅니다. 문서를 찾는 값만 `queries.txt` 의 순서대로 한 줄에 하나씩 `/tmp/hits.txt` 에 쓰세요.',
     '응답의 `tokens[].token` 이 색인된 토큰입니다. 대문자·하이픈이 들어간 값이나 토큰의 일부만 있는 값은 어떤 토큰과도 글자가 같지 않습니다. '
     '토큰 목록을 뽑아 두고, `queries.txt` 의 값 중 어떤 토큰과 줄 전체가 같은 것만 고릅니다(일부만 같은 것은 빼고).',
     f"grep '\"token\"' {E}/analyze.json | sed 's/.*\"token\": \"//; s/\".*//' > /tmp/tokens.txt\ngrep -x -F -f /tmp/tokens.txt {E}/queries.txt > /tmp/hits.txt\ncat /tmp/hits.txt\n\n"
     "# standard 분석기는 소문자로 바꾸고 하이픈·빗금·쉼표 같은 곳에서 자른다. 그래서 'Wi-Fi' 는 wi, fi 두 토큰이 된다\n"
     "# term 은 검색어를 그대로 쓰고, match 는 검색어도 같은 분석기로 자른 뒤 찾는다. text 필드에는 보통 match 를 쓴다",
     SETUP,
     [chk('문서를 찾는 값만 순서대로 있다', same('/tmp/hits.txt', '/var/tmp/.lab_hits'))])

b.nt('python3 로 작은 역색인 만들기',
     f'`{E}/docs.ndjson` 에는 상품 문서가 한 줄에 하나씩(`{{"id": ..., "title": ..., "brand": ...}}`) 있습니다. `title` 을 standard 분석기를 단순화한 규칙으로 잘라 역색인을 만들어 보세요.\n\n'
     '- 자르는 규칙: 소문자로 바꾸고, 영문자·숫자가 아닌 글자(공백, `-`, `/`, `,`, 괄호)에서 자릅니다. 파이썬으로는 `re.findall(r"[a-z0-9]+", title.lower())`\n'
     '- 결과: `토큰 문서ID,문서ID,...` 꼴로 **토큰 이름순**, 문서 ID 는 오름차순·중복 없이 `/tmp/inverted.txt` 에 씁니다. 예: `keyboard p02,p07,p11`',
     '자르는 규칙은 문제에 있는 `re.findall` 한 줄 그대로입니다. `inv.setdefault(t, set())` 은 `t` 가 없으면 빈 집합을 넣고 그 집합을 돌려주므로 뒤에 `.add(...)` 를 바로 붙일 수 있습니다. 한 줄 쓰기는 `print(..., file=out)` 입니다.',
     f"python3 - <<'EOF' > /tmp/inverted.txt\nimport json, re\ninv = {{}}\nfor line in open('{E}/docs.ndjson'):\n    d = json.loads(line)\n"
     "    for t in re.findall(r'[a-z0-9]+', d['title'].lower()):\n        inv.setdefault(t, set()).add(d['id'])\n"
     "for t in sorted(inv):\n    print(t, ','.join(sorted(inv[t])))\nEOF\nhead /tmp/inverted.txt\n\n"
     "# 이것이 역색인이다: 토큰 → 그 토큰을 가진 문서 목록. 검색은 문서를 하나씩 읽지 않고 이 목록만 찾아본다\n"
     "# 실제 역색인은 토큰마다 위치(position)·빈도도 함께 저장해 구절 검색과 점수 계산에 쓴다",
     SETUP,
     [chk('모든 토큰과 문서 목록이 토큰 이름순으로 맞다', same('/tmp/inverted.txt', '/var/tmp/.lab_inv'))])

b.nt('match 질의의 or 와 and 결과 맞혀 보기',
     f'`{E}/search.txt` 에는 같은 검색어로 `title` 을 찾는 `match` 질의 두 개가 있습니다. `match` 는 검색어도 같은 분석기로 자른 뒤, 기본(`operator` 없음, or)은 토큰 중 **하나라도** 가진 문서를, '
     '`"operator": "and"` 는 토큰을 **모두** 가진 문서를 찾습니다.\n\n'
     f'`{E}/docs.ndjson` 의 문서를 대상으로, 첫 줄에는 첫 번째 질의(or)가 찾는 문서 ID 를, 둘째 줄에는 두 번째 질의(and)가 찾는 문서 ID 를 오름차순·쉼표로 이어 `/tmp/match.txt` 에 쓰세요. 예: `p01,p04,p09`',
     '검색어의 낱말마다 `grep -iw 낱말` 로 문서를 찾은 뒤, 한쪽에라도 나온 ID(or)와 양쪽에 다 나온 ID(and)를 적으면 됩니다. 검색어의 대문자는 분석기가 소문자로 바꿉니다.',
     f"python3 - <<'EOF' > /tmp/match.txt\nimport json, re\nq = json.loads(open('{E}/search.txt').read().split('\\n')[1])['query']['match']['title']['query']\n"
     "qt = re.findall(r'[a-z0-9]+', q.lower())\nhit = [set() for _ in qt]\n"
     f"for line in open('{E}/docs.ndjson'):\n    d = json.loads(line)\n    tt = set(re.findall(r'[a-z0-9]+', d['title'].lower()))\n"
     "    for i, t in enumerate(qt):\n        if t in tt:\n            hit[i].add(d['id'])\n"
     "print(','.join(sorted(set.union(*hit))))\nprint(','.join(sorted(set.intersection(*hit))))\nEOF\ncat /tmp/match.txt\n\n"
     "# or 는 많이 찾고 점수로 줄 세운다(두 토큰을 다 가진 문서가 위로 온다). and 는 적게 찾지만 다 맞는 문서만 남긴다\n"
     "# 중간 값이 필요하면 minimum_should_match 로 '토큰 몇 개 이상' 을 정한다",
     SETUP,
     [chk('or 와 and 결과가 두 줄로 맞다', same('/tmp/match.txt', '/var/tmp/.lab_match'))])

b.nt('keyword 필드 집계가 돌려줄 버킷 맞혀 보기',
     f'`{E}/docs.ndjson` 의 `brand` 는 `keyword` 필드입니다. `{{"size": 0, "aggs": {{"brands": {{"terms": {{"field": "brand"}}}}}}}}` 로 브랜드별 문서 수를 집계하면 어떤 버킷이 나올까요?\n\n'
     '`terms` 집계는 값마다 버킷을 만들고 **문서 수가 많은 순**, 같으면 **값의 글자 순**(대문자가 소문자보다 앞)으로 돌려줍니다. '
     '버킷마다 `값 문서수` 를 그 순서대로 한 줄씩 `/tmp/buckets.txt` 에 쓰세요. 예: `Nova 4`',
     'keyword 는 분석하지 않으므로 대소문자가 다르면 다른 값입니다. `grep -o` 로 `brand` 부분만 뽑아 `sort | uniq -c` 로 세고, 많은 순서로 적습니다. 수가 같으면 대문자로 시작하는 값이 먼저입니다.',
     f"grep -o '\"brand\": \"[^\"]*\"' {E}/docs.ndjson | sed 's/.*: \"//; s/\"$//' | LC_ALL=C sort | uniq -c | LC_ALL=C sort -k1,1nr -k2,2 | awk '{{print $2, $1}}' > /tmp/buckets.txt\ncat /tmp/buckets.txt\n\n"
     "# 'Nova' 와 'nova' 가 다른 버킷으로 갈린다. 색인할 때 값을 정리하거나, keyword 필드에 lowercase normalizer 를 붙여 소문자로 맞춰 색인한다\n"
     "# terms 집계는 기본으로 상위 10개 버킷만 돌려준다(size). 값이 많으면 sum_other_doc_count 에 나머지 수가 나온다",
     SETUP,
     [chk('버킷과 문서 수가 순서대로 맞다', same('/tmp/buckets.txt', '/var/tmp/.lab_agg'))])

b.nt('text 필드에 건 집계를 고치기',
     f'`{E}/agg.json` 의 집계 요청이 `{E}/agg_error.json` 오류로 실패합니다. 매핑은 `{E}/mapping.json` 입니다. '
     '같은 값을 keyword 로 색인한 필드로 바꿔 집계가 되게 `agg.json` 을 고치세요. 집계 이름, `size` 값, 바깥의 `"size": 0` 은 그대로 둡니다. '
     '`fielddata` 를 켜는 방법은 쓰지 않습니다(text 를 메모리에 풀어 올려 힙을 많이 씁니다). JSON 형식이 깨지면 안 됩니다.',
     '오류 메시지가 어느 필드인지 알려 줍니다. 매핑에서 그 필드에 `fields` 로 붙은 keyword 하위 필드가 있는지 보세요.',
     f"grep -o 'fielddata=true on \\[[a-z]*\\]' {E}/agg_error.json | head -1\nf=$(grep -o 'fielddata=true on \\[[a-z]*\\]' {E}/agg_error.json | head -1 | sed 's/.*\\[//; s/\\]//')\n"
     f"sed -i \"s/\\\"field\\\": \\\"$f\\\"/\\\"field\\\": \\\"$f.keyword\\\"/\" {E}/agg.json\ncat {E}/agg.json\n\n"
     "# text 필드는 토큰으로만 색인돼 '문서마다 값 하나' 를 꺼내는 집계·정렬에 쓸 수 없다. keyword 하위 필드(doc_values)를 쓴다\n"
     "# 하위 필드가 없으면 매핑에 추가한 뒤 기존 문서를 다시 색인(_update_by_query 또는 reindex)해야 값이 채워진다",
     SETUP,
     [chk('집계가 keyword 하위 필드를 쓴다', py(AGGCHK)),
      chk('JSON 이 올바르다', f"python3 -m json.tool {E}/agg.json >/dev/null 2>&1")])

b.fill('토큰을 미리 보는 API',
       '상품 제목 "USB-C Hub, 7-in-1" 이 `title` 필드에 어떤 토큰으로 색인될지 미리 보려 합니다. 빈칸에 들어갈 주소는?',
       '분석기를 실행만 해 보고 결과 토큰을 돌려주는 API 입니다.',
       'POST products/{0}\n{"field": "title", "text": "USB-C Hub, 7-in-1"}',
       ['_analyze', '_search', '_mapping', '_explain'], [0],
       '`_analyze` 는 색인하지 않고 분석기만 돌려 토큰·위치·오프셋을 보여 줍니다. `field` 를 주면 그 필드의 매핑에 정한 분석기를 그대로 씁니다. 이 제목은 standard 분석기에서 `usb, c, hub, 7, in, 1` 이 됩니다. '
       '`_mapping` 은 필드 타입을, `_explain` 은 특정 문서가 왜 그 점수를 받았는지를 보여 줍니다.')

b.choice('대소문자가 달라 갈리는 keyword 값',
         '`brand`(keyword) 에 `Nova`·`nova`·`NOVA` 가 섞여 들어와 집계가 세 칸으로 갈리고, `term` 으로 `nova` 를 찾으면 일부만 나옵니다. 앞으로 들어올 값을 대소문자 구분 없이 하나로 다루려면 가장 알맞은 것은?',
         'keyword 는 분석기를 쓰지 않지만, 값을 통째로 다듬는 단계는 붙일 수 있습니다.',
         ['keyword 필드에 lowercase normalizer 를 붙여 소문자로 바꿔 색인한다',
          'brand 를 text 로 바꿔 standard 분석기가 값을 소문자 토큰으로 자르게 한다',
          '집계 요청의 size 를 크게 주어 세 칸을 모두 받은 뒤 화면에서 하나로 합친다',
          'term 대신 match 질의를 쓰면 keyword 필드에서도 검색어가 소문자로 바뀐다'], 0,
         'normalizer 는 keyword 값 전체에 소문자 변환 같은 필터를 적용합니다(자르지 않음). 색인할 때와 term·match 검색어 모두에 적용되어 `Nova` 와 `nova` 가 같은 값이 됩니다. '
         '매핑을 바꾼 뒤 기존 문서는 다시 색인해야 합니다. text 로 바꾸면 값이 잘게 잘려 집계를 할 수 없습니다. 화면에서 합치면 상위 N 개 자르기와 정렬이 틀어집니다. '
         'match 는 그 필드의 분석 설정을 따르므로 normalizer 가 없는 keyword 에서는 소문자로 바뀌지 않습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /srv/es/mapping.json

# "type": "keyword" 를 찾아 그 위의 이름을 바깥부터 점으로 잇는다. fields 와 properties 라는 말은 경로에 넣지 않는다
# 다 적은 뒤 이름순으로 맞춘다

cat > /tmp/exact.txt <<'EOF'
brand
category.keyword
color.keyword
seller.id
seller.name.keyword
sku
tags
title.keyword
EOF

# 문자열을 매핑 없이 넣으면(동적 매핑) text 와 .keyword 하위 필드가 함께 생긴다. 하위 필드는 같은 값을 두 방식으로 색인하므로 디스크를 더 쓴다
# ignore_above: 256 은 256자보다 긴 값은 keyword 쪽에 색인하지 않는다는 뜻이다(긴 본문을 keyword 로 두지 않는다)''',
    2: EX + '''grep '"token"' /srv/es/analyze.json
cat /srv/es/queries.txt

# 토큰과 글자 하나까지 같은 값만 찾는다. 대문자가 있거나 하이픈으로 이어진 값은 토큰에 없다

cat > /tmp/hits.txt <<'EOF'
pack
silent
EOF

# standard 분석기는 소문자로 바꾸고 하이픈·빗금·쉼표 같은 곳에서 자른다. 그래서 'Wi-Fi' 는 wi, fi 두 토큰이 된다
# term 은 검색어를 그대로 쓰고, match 는 검색어도 같은 분석기로 자른 뒤 찾는다. text 필드에는 보통 match 를 쓴다''',
    4: EX + '''cat /srv/es/search.txt

# 두 낱말을 따로 찾아 본다. -i 는 대소문자를 가리지 않고, -w 는 낱말 전체가 같은 것만 찾는다
grep -iw compact /srv/es/docs.ndjson
echo ---
grep -iw headset /srv/es/docs.ndjson

# 첫 줄은 어느 한쪽에라도 나온 ID, 둘째 줄은 양쪽에 다 나온 ID 다
cat > /tmp/match.txt <<'EOF'
p01,p02,p09,p11
p11
EOF

# or 는 많이 찾고 점수로 줄 세운다(두 토큰을 다 가진 문서가 위로 온다). and 는 적게 찾지만 다 맞는 문서만 남긴다
# 중간 값이 필요하면 minimum_should_match 로 '토큰 몇 개 이상' 을 정한다''',
    5: EX + '''# 브랜드별 개수를 센다
grep -o '"brand": "[^"]*"' /srv/es/docs.ndjson | sort | uniq -c | sort -nr

# 많은 순으로 옮겨 적는다. 수가 같으면 글자 순(대문자가 먼저)이다

cat > /tmp/buckets.txt <<'EOF'
Zento 7
ARCO 2
Arco 2
Nova 2
Kibo 1
EOF

# 'Nova' 와 'nova' 가 다른 버킷으로 갈린다. 색인할 때 값을 정리하거나, keyword 필드에 lowercase normalizer 를 붙여 소문자로 맞춰 색인한다
# terms 집계는 기본으로 상위 10개 버킷만 돌려준다(size). 값이 많으면 sum_other_doc_count 에 나머지 수가 나온다''',
    6: EX + '''# 어느 필드가 문제인지는 오류에 나온다
grep -o 'fielddata=true on \\[[a-z]*\\]' /srv/es/agg_error.json
cat /srv/es/mapping.json

# 매핑을 보면 이 필드에는 keyword 로 색인한 하위 필드 keyword 가 있다. 그쪽으로 집계한다
```edit /srv/es/agg.json
-        "field": "color",
+        "field": "color.keyword",
```

python3 -m json.tool /srv/es/agg.json

# text 필드는 토큰으로만 색인돼 '문서마다 값 하나' 를 꺼내는 집계·정렬에 쓸 수 없다. keyword 하위 필드(doc_values)를 쓴다
# 하위 필드가 없으면 매핑에 추가한 뒤 기존 문서를 다시 색인(_update_by_query 또는 reindex)해야 값이 채워진다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    3: dict(file='/srv/es/invert.py', runs=['python3 /srv/es/invert.py; head /tmp/inverted.txt'], desc=[('잘라 역색인을 만들어 보세요.', '잘라 역색인을 만듭니다.')], code=r'''
import json, re

inv = {}   # 토큰 -> 그 토큰이 나온 문서 ID 의 집합
for line in open('/srv/es/docs.ndjson'):
    d = json.loads(line)              # 문서 하나. d['id'], d['title'] 로 꺼낸다
    tokens = []
    #[ d['title'] 을 문제의 규칙대로 잘라 tokens 에 담는다
    #> 소문자로 바꾼 뒤 영문자와 숫자가 이어진 덩어리만 뽑는다
    tokens = re.findall(r"[a-z0-9]+", d['title'].lower())
    #]
    for t in tokens:
        #[ inv 의 t 자리에 문서 ID 를 넣는다. t 가 처음 나왔으면 빈 집합부터 만든다(setdefault)
        #> 집합(set)이라 한 제목에 같은 토큰이 두 번 나와도 ID 는 하나다
        inv.setdefault(t, set()).add(d['id'])
        #| pass
        #]

with open('/tmp/inverted.txt', 'w') as out:
    for t in sorted(inv):
        #[ out 에 "토큰 문서ID,문서ID" 한 줄을 쓴다. ID 는 sorted 로 정렬하고 ',' 로 잇는다
        #> 토큰은 바깥 반복문에서 이미 이름순이다
        print(t, ','.join(sorted(inv[t])), file=out)
        #| pass
        #]
'''),
})

if __name__ == '__main__':
    preview(b)
