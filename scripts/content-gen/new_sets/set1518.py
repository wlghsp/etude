import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
import es_lab
# 세트 1518: Elasticsearch 단원 152(기초) 실습 — 객체 배열과 nested. 1214(집계) 뒤에 둔다.
# 근거: 2026-12-23 학습자 눈 점검. 주문·상품처럼 객체 배열을 넣는 일이 흔한데 분야 전체에 nested 가 한 번도 나오지 않는다.
# 샌드박스 linux: es_lab.py 의 흉내 서버에 nested 질의·nested/reverse_nested 집계와 객체 배열 펼치기(EXT)를 이 세트에서만 더한다(1213·1214 의 setup 은 그대로).
#   흉내의 결과·오류 꼴은 진짜 Elasticsearch 8.15.3 에 같은 데이터와 요청 17가지를 넣어 맞춰 보았다(2026-12-23).
# 비교한 세트: 1210(text·keyword), 1213(bool·term·range), 1214(terms·하위 집계), 1457(reindex 로 매핑 바꾸기 — 여기서는 옮기는 절차를 다루지 않고 새 매핑만 쓴다).

EXT = r'''
import copy
_walk0, _ev0, _aggs0 = Index.walk, ev, run_aggs
def _walk(self, p, pre):
    self.__dict__.setdefault('nested', set()); self.__dict__.setdefault('scope', '')
    for k, v in p.items():
        if v.get('type') == 'nested':
            self.nested.add(pre + k)
    _walk0(self, p, pre)
def _npath(self, f):
    c = [n for n in self.nested if f.startswith(n + '.')]
    return max(c, key=len) if c else ''
def _vals(self, src, f):
    t, sp = self.flat.get(f, (None, None))
    if t is None or self.npath(f) != self.scope:   # nested 안의 필드는 nested 질의·집계 안에서만 보인다
        return []
    cur = [src]
    for part in sp.split('.'):
        nx = []
        for c in cur:
            if isinstance(c, dict) and part in c:
                nx += c[part] if isinstance(c[part], list) else [c[part]]
        cur = nx                                   # object 배열은 필드마다 값 목록 하나로 펼쳐진다
    return [x for x in cur if x is not None]
Index.walk, Index.npath, Index.vals = _walk, _npath, _vals
def _enter(ix, path):
    c = copy.copy(ix); c.scope = path; return c
def _items(src, path):
    ks = path.split('.')
    cur = src
    for k in ks:
        cur = cur.get(k) if isinstance(cur, dict) else None
    out = []
    for e in (cur if isinstance(cur, list) else [cur] if cur else []):
        d = e
        for k in reversed(ks):
            d = {k: d}
        out.append(d)
    return out
def ev(ix, src, q):
    if isinstance(q, dict) and list(q) == ['nested']:
        v = q['nested']
        if not isinstance(v, dict) or 'path' not in v or 'query' not in v:
            fail(400, 'illegal_argument_exception', "[nested] requires '%s' field" % ('path' if not isinstance(v, dict) or 'path' not in v else 'query'))
        bad = set(v) - {'path', 'query', 'score_mode', 'ignore_unmapped'}
        if bad:
            fail(400, 'parsing_exception', '[nested] query does not support [%s]' % sorted(bad)[0])
        if v['path'] not in ix.nested:
            fail(400, 'query_shard_exception', 'failed to create query: [nested] failed to find nested object under path [%s]' % v['path'])
        c = _enter(ix, v['path'])
        ss = [s for ok, s in (ev(c, e, v['query']) for e in _items(src, v['path'])) if ok]
        if not ss:
            ev(c, {}, v['query'])                 # 품목이 없는 문서라도 질의 문법은 검사한다
        return bool(ss), (sum(ss) / len(ss) if ss else 0.0)
    return _ev0(ix, src, q)
def run_aggs(ix, hs, spec):
    if not isinstance(spec, dict) or not spec:
        return _aggs0(ix, hs, spec)
    out = {}
    for name, a in spec.items():
        if isinstance(a, dict) and 'nested' in a:
            p = a['nested'].get('path')
            v = [(h[0], h[1], e, h[3], h[2] if len(h) < 5 else h[4]) for h in hs for e in _items(h[2], p)] if p in ix.nested else []
            out[name] = dict({"doc_count": len(v)}, **run_aggs(_enter(ix, p), v, subs(a)))
        elif isinstance(a, dict) and 'reverse_nested' in a:
            if not ix.scope:
                fail(400, 'illegal_argument_exception', 'Reverse nested aggregation [%s] can only be used inside a [nested] aggregation' % name)
            seen = {}
            for h in hs:
                seen.setdefault(h[1], (h[0], h[1], h[4], h[3]))
            v = list(seen.values())
            out[name] = dict({"doc_count": len(v)}, **run_aggs(_enter(ix, ''), v, subs(a)))
        else:
            out.update(_aggs0(ix, hs, {name: a}))
    return out
'''

GEN = r'''
import random
def gen(seed):
    r = random.Random(seed)
    skus = ['A-100', 'A-200', 'B-100', 'B-200', 'C-100', 'C-200', 'D-100', 'D-200']
    cols = ['black', 'white', 'blue', 'red']
    wt = r.sample(range(3, 30), len(skus)); qm = r.sample(range(1, 9), len(skus))
    docs = []
    for n in range(r.randint(900, 1300)):
        its = [{"sku": s, "color": r.choice(cols), "qty": max(1, min(12, int(r.gauss(qm[skus.index(s)], 1))))} for s in dict.fromkeys(r.choices(skus, wt, k=r.randint(1, 4)))]
        docs.append({"order_id": "O-%05d" % (10000 + n), "status": r.choice(['paid', 'paid', 'paid', 'cancelled']), "items": its})
    kw = {"type": "keyword"}
    ip = {"sku": kw, "color": kw, "qty": {"type": "integer"}}
    st = {"index": {"number_of_shards": "1", "number_of_replicas": "0"}}
    out = {}
    for name, it in (("orders", {"properties": ip}), ("orders-nested", {"type": "nested", "properties": ip})):
        out[name] = ({"mappings": {"properties": {"order_id": kw, "status": kw, "items": it}}, "settings": st}, [{"_id": d["order_id"], "_source": d} for d in docs])
    return out
'''


def with_ext(fn, *a, **k):
    old = es_lab.ENGINE
    es_lab.ENGINE = old + EXT
    try:
        return fn(*a, **k)
    finally:
        es_lab.ENGINE = old


COMMON = r'''
def ids(ix, q):
    return sorted(h[1] for h in matched(ix, q))
def each():
    return [setup_data(), data(20261223), data(77)]
'''
CQ = with_ext(es_lab.check_cmd, GEN, COMMON + r'''
b = body_of('/srv/es/q1.json')
for ds in each():
    ix = ds['orders-nested']
    safe(search, ix, b)
    want = sorted(i for _, i, s in ix.docs if any(x['sku'] == 'A-100' and x['color'] == 'blue' for x in s['items']))
    if safe(ids, ix, b.get('query', {'match_all': {}})) != want:
        sys.exit(1)
''')
RUN1 = with_ext(es_lab.check_cmd, GEN, COMMON + r'''
b = body_of('/srv/es/q1.json')
safe(search, setup_data()['orders-nested'], b)
''')
CM1 = with_ext(es_lab.check_cmd, GEN, COMMON + r'''
b = body_of('/srv/es/reviews-index.json')
p = b.get('mappings', {}).get('properties', {})
if p.get('product_id') != {"type": "keyword"} or p.get('title') != {"type": "text"}:
    sys.exit(1)
rp = p.get('reviews', {}).get('properties', {})
if rp.get('user') != {"type": "keyword"} or rp.get('stars') != {"type": "integer"} or rp.get('written_at') != {"type": "date"}:
    sys.exit(1)
''')
CM2 = with_ext(es_lab.check_cmd, GEN, COMMON + r'''
b = body_of('/srv/es/reviews-index.json')
D = [{"_id": "1", "_source": {"product_id": "p1", "title": "a", "reviews": [{"user": "kim", "stars": 5, "written_at": "2026-12-01"}, {"user": "lee", "stars": 1, "written_at": "2026-12-02"}]}},
     {"_id": "2", "_source": {"product_id": "p2", "title": "b", "reviews": [{"user": "kim", "stars": 1, "written_at": "2026-12-01"}]}}]
Q = {"nested": {"path": "reviews", "query": {"bool": {"filter": [{"term": {"reviews.user": "kim"}}, {"term": {"reviews.stars": 1}}]}}}}
if safe(ids, Index('reviews', b, D), Q) != ['2']:
    sys.exit(1)
''')
CA = with_ext(es_lab.check_cmd, GEN, COMMON + r'''
b = body_of('/srv/es/q3.json')
def buckets(o):
    if isinstance(o, dict):
        if isinstance(o.get('buckets'), list):
            return o['buckets']
        for v in o.values():
            x = buckets(v)
            if x is not None:
                return x
    return None
for ds in each():
    ix = ds['orders-nested']
    t = {}
    for _, i, s in ix.docs:
        for x in s['items']:
            t[x['sku']] = t.get(x['sku'], 0) + x['qty']
    want = [k for k, v in sorted(t.items(), key=lambda kv: (-kv[1], kv[0]))[:3]]
    got = [x['key'] for x in (buckets(safe(search, ix, b).get('aggregations', {})) or [])][:3]
    if got != want or len(buckets(search(ix, b)['aggregations'])) != 3:
        sys.exit(1)
''')

START1 = r'''
open('/srv/es/q1.json', 'w').write("""{
  "size": 5,
  "query": {
    "bool": {
      "filter": [
        {"term": {"items.sku": "A-100"}},
        {"term": {"items.color": "blue"}}
      ]
    }
  }
}
""")
'''
START2 = r'''
open('/srv/es/reviews-index.json', 'w').write("""{
  "mappings": {
    "properties": {
      "product_id": {"type": "keyword"},
      "title": {"type": "text"},
      "reviews": {
        "properties": {
          "user": {"type": "keyword"},
          "stars": {"type": "integer"},
          "written_at": {"type": "date"}
        }
      }
    }
  }
}
""")
'''

DOCS = [{"title": "Elasticsearch: Nested field type", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/nested.html"},
        {"title": "Elasticsearch: Nested query", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/query-dsl-nested-query.html"},
        {"title": "Elasticsearch: Nested aggregation", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/search-aggregations-bucket-nested-aggregation.html"}]
b = SetBuilder(1518, '객체 배열과 nested: 엉뚱한 주문이 섞이는 이유, nested 질의, 매핑 고치기, 품목별 판매 수량 집계',
               '주문 하나에 품목 여러 개처럼 객체 배열을 넣으면 Elasticsearch 는 기본으로 어느 값이 어느 품목 것인지 잊어버립니다. 그래서 엉뚱한 주문이 검색되는 것을 직접 보고, nested 타입과 nested 질의·집계로 바로잡습니다. '
               '진짜 Elasticsearch 대신 같은 꼴로 답하는 작은 흉내 서버가 `127.0.0.1:9200` 에 떠 있습니다.',
               'linux', 'Elasticsearch', 152, 126, '🪆', DOCS, 1518)
b.use_case = '주문 품목·상품 리뷰처럼 배열로 넣은 데이터에서 엉뚱한 문서가 검색될 때 원인을 알아보고 매핑과 질의를 고칠 수 있어요.'

b.choice('객체 배열은 어떻게 저장되나',
         '`items` 를 따로 매핑하지 않고(기본 `object`) 이런 주문을 넣었습니다.\n\n```\n{"order_id": "O-1", "items": [\n  {"sku": "A-100", "color": "red"},\n  {"sku": "B-200", "color": "blue"}\n]}\n```\n\n'
         '`items.sku` 가 `A-100` 이고 `items.color` 가 `blue` 인 문서를 `bool` 의 `filter` 로 찾으면 이 주문은 어떻게 될까요?',
         '기본 매핑에서 배열 안의 객체가 필드별로 어떤 목록이 되는지 생각해 보세요.',
         ['검색된다. 필드마다 값 목록으로 펼쳐져 서로 다른 품목의 값이 섞인다',
          '검색되지 않는다. 품목 하나가 두 조건을 모두 맞춰야 하기 때문이다',
          '색인할 때 오류가 난다. 객체 배열은 매핑 없이는 넣을 수 없기 때문이다',
          '검색되지 않는다. 배열에서는 첫 번째 품목만 색인되기 때문이다'], 0,
         '기본 `object` 배열은 `items.sku: [A-100, B-200]`, `items.color: [red, blue]` 처럼 필드별 목록으로 **펼쳐져** 저장됩니다. 어느 색이 어느 상품의 것인지는 남지 않으므로, 빨간 A-100 과 파란 B-200 을 산 주문이 "파란 A-100" 검색에 걸립니다. '
         '품목끼리의 짝을 지키려면 `nested` 타입을 씁니다.')

b.nt('파란 A-100 을 산 주문만 찾기',
     '이 터미널의 `127.0.0.1:9200` 은 Elasticsearch 흉내 서버이고, 같은 주문이 두 인덱스에 들어 있습니다.\n\n'
     '- `orders`: `items` 가 기본 `object`\n- `orders-nested`: `items` 가 `nested` (품목마다 따로 색인해 짝을 지킵니다)\n\n'
     '`/srv/es/q1.json` 은 **파란색(`blue`) `A-100` 을 산 주문**을 찾으려는 질의입니다. 두 인덱스에 보내 보세요.\n\n'
     "```\ncurl -s -H 'Content-Type: application/json' '127.0.0.1:9200/orders/_search?pretty' -d @/srv/es/q1.json\ncurl -s -H 'Content-Type: application/json' '127.0.0.1:9200/orders-nested/_search?pretty' -d @/srv/es/q1.json\n```\n\n"
     '`orders` 는 다른 색 A-100 을 산 주문까지 섞어 주고, `orders-nested` 는 0건입니다. nested 필드는 `nested` 질의로 감싸야 보이기 때문입니다. `path` 에는 nested 필드 이름을, `query` 에는 품목 하나에 거는 조건을 씁니다(이 흉내 서버는 `inner_hits` 를 모릅니다).\n\n'
     '```\n{"query": {"nested": {"path": "필드", "query": { ... }}}}\n```\n\n'
     '`orders-nested` 에 보냈을 때 뜻대로 찾도록 `/srv/es/q1.json` 을 고치세요.',
     '지금 있는 `bool` 을 통째로 `nested` 의 `query` 안으로 옮기면 됩니다. 조건 두 개를 `nested` 두 개로 따로 감싸면 다시 짝이 풀립니다.',
     "cat > /srv/es/q1.json <<'EOF'\n"
     '{\n  "size": 5,\n  "query": {\n    "nested": {\n      "path": "items",\n      "query": {\n        "bool": {\n          "filter": [\n            {"term": {"items.sku": "A-100"}},\n            {"term": {"items.color": "blue"}}\n          ]\n        }\n      }\n    }\n  }\n}\nEOF\n'
     "curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/orders-nested/_search?pretty' -d @/srv/es/q1.json | head -30\n\n"
     '# nested 질의는 품목 하나하나에 조건을 대어 보고, 두 조건을 함께 맞춘 품목이 하나라도 있는 주문을 돌려준다. 안쪽 필드 이름은 items.sku 처럼 전체 경로로 쓴다',
     with_ext(es_lab.setup_cmd, GEN, START1),
     [chk('/srv/es/q1.json 이 오류 없이 실행되는 요청이다', RUN1), chk('orders-nested 에서 파란 A-100 이 든 주문만 모두 찾는다', CQ)])

b.nt('리뷰 배열을 nested 로 매핑하기',
     '상품 문서에 리뷰를 배열로 넣어 "kim 이 별 1개를 준 상품" 을 찾으려 합니다. 새 인덱스를 만들 때 보낼 본문이 `/srv/es/reviews-index.json` 에 있는데, 지금 이대로면 kim 이 5점, lee 가 1점을 준 상품까지 섞여 나옵니다.\n\n'
     '`reviews` 의 리뷰 하나하나가 짝을 지키도록 이 파일을 고치세요. 다른 필드의 타입은 그대로 둡니다. 이 실습에서는 파일만 고치면 됩니다(흉내 서버는 새 인덱스를 만들지 않습니다).\n\n'
     '`orders-nested` 의 매핑을 보고 따라 해도 됩니다: `curl -s \'127.0.0.1:9200/orders-nested/_mapping?pretty\'`',
     '`reviews` 는 `properties` 만 있고 `type` 이 없습니다. `type` 을 적지 않은 객체는 `object` 로 다뤄집니다.',
     "curl -s '127.0.0.1:9200/orders-nested/_mapping?pretty'\n"
     "sed -i 's/\"reviews\": {/\"reviews\": {\\n        \"type\": \"nested\",/' /srv/es/reviews-index.json\ncat /srv/es/reviews-index.json\n\n"
     '# 이미 만든 인덱스의 object 필드를 nested 로 바꿀 수는 없다. 새 매핑으로 인덱스를 만들고 _reindex 로 옮긴다',
     with_ext(es_lab.setup_cmd, GEN, START2),
     [chk('product_id·title 과 리뷰 필드의 타입이 그대로이고 올바른 JSON 이다', CM1), chk('kim 이 1점을 준 상품만 nested 질의로 찾을 수 있는 매핑이다', CM2)])

b.nt('가장 많이 팔린 상품 3개를 수량으로 뽑기',
     '이 터미널의 `127.0.0.1:9200` 은 Elasticsearch 흉내 서버이고, 인덱스 `orders-nested` 의 `items` 는 `nested` 입니다(필드 `items.sku`, `items.color`, `items.qty`).\n\n'
     '**판매 수량(`items.qty`)의 합이 큰 상품(`items.sku`) 3개**를 큰 순서로 돌려주는 집계 요청을 `/srv/es/q3.json` 에 쓰세요.\n\n'
     'nested 필드는 집계에서도 먼저 안으로 들어가야 합니다. `nested` 집계를 두고 그 안의 `aggs` 에 평소처럼 `terms` 와 하위 집계를 씁니다.\n\n'
     '```\n{"size": 0, "aggs": {"in_items": {"nested": {"path": "필드"}, "aggs": { ... }}}}\n```\n\n'
     "보내기: `curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/orders-nested/_search?pretty' -d @/srv/es/q3.json`",
     '안쪽은 `terms`(상품별) 아래에 `sum`(수량)을 두고, `terms` 의 `order` 에 그 `sum` 의 이름을 적습니다. 품목 줄 수(`doc_count`)가 많은 순서와 수량이 많은 순서는 다릅니다.',
     "cat > /srv/es/q3.json <<'EOF'\n"
     '{\n  "size": 0,\n  "aggs": {\n    "in_items": {\n      "nested": {"path": "items"},\n      "aggs": {\n        "by_sku": {\n          "terms": {"field": "items.sku", "size": 3, "order": {"sold": "desc"}},\n          "aggs": {"sold": {"sum": {"field": "items.qty"}}}\n        }\n      }\n    }\n  }\n}\nEOF\n'
     "curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/orders-nested/_search?pretty' -d @/srv/es/q3.json\n\n"
     '# nested 집계 안의 doc_count 는 주문 수가 아니라 품목 수다. 주문 수로 세려면 안쪽에 reverse_nested 집계를 두어 바깥 문서로 되돌아온다',
     with_ext(es_lab.setup_cmd, GEN),
     [chk('/srv/es/q3.json 의 집계 버킷이 판매 수량이 큰 상품 3개만 순서대로 담는다', CA)])

b.fill('nested 필드를 찾는 질의',
       '`reviews` 가 `nested` 인 인덱스에서 **kim 이 쓴 리뷰가 있는 상품**을 찾습니다. 빈칸을 채우세요.',
       '어느 배열로 들어갈지 알려 주는 키와, 안쪽 필드의 전체 이름입니다.',
       '{"query": {"nested": {"{0}": "reviews",\n  "query": {"term": {"{1}": "kim"}}}}}', ['path', 'reviews.user', 'field', 'user', 'type', 'reviews'], [0, 1],
       '`path` 에 nested 필드 이름을 적고, 안쪽 질의의 필드 이름은 `reviews.user` 처럼 **전체 경로**로 씁니다. `user` 라고만 쓰면 그런 필드가 없어 0건이 나옵니다. `path` 를 빠뜨리면 400 오류가 납니다.')

b.choice('nested 를 쓸 때 드는 값',
         '상품마다 리뷰가 수천 개까지 붙고, 새 리뷰가 하루에도 여러 번 달립니다. `reviews` 를 `nested` 로 상품 문서 안에 두면 가장 문제가 되는 것은?',
         'nested 품목은 안에서 따로 색인되는 문서입니다. 리뷰 하나를 더할 때 무엇이 다시 색인되는지 생각해 보세요.',
         ['리뷰 하나만 더해도 상품 문서와 모든 리뷰가 다시 색인된다',
          'nested 필드는 디스크에 저장되지 않아 재시작하면 리뷰가 사라진다',
          'nested 안에서는 숫자·날짜 필드를 범위로 검색할 수 없다',
          'nested 를 쓰는 인덱스는 replica 를 둘 수 없어 장애에 약하다'], 0,
         'nested 배열의 객체는 하나하나가 숨은 문서로 색인되고, 바깥 문서와 한 덩어리로 다시 써집니다. 리뷰 5,000개인 상품에 하나를 더하면 5,001개가 다시 색인됩니다. 문서 하나의 nested 객체 수에도 상한이 있습니다(`index.mapping.nested_objects.limit`, 기본 10,000). '
         '계속 늘고 자주 바뀌는 것은 리뷰마다 문서 하나로 따로 색인하고 상품 id 를 넣어 두는 편이 낫습니다. nested 는 주문 품목처럼 수가 적고 잘 바뀌지 않는 배열에 맞습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    2: '''curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/orders-nested/_search?pretty' -d @/srv/es/q1.json

# 지금 있는 bool 을 nested 의 query 안으로 넣는다. 앞에서 여는 괄호 둘을 뒤에서 닫는다
```edit /srv/es/q1.json
   "query": {
+    "nested": {"path": "items", "query": {
     "bool": {
```

```edit /srv/es/q1.json
       ]
     }
+    }}
   }
```

curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/orders-nested/_search?pretty' -d @/srv/es/q1.json

# nested 질의는 품목 하나하나에 조건을 대어 보고, 두 조건을 함께 맞춘 품목이 하나라도 있는 주문을 돌려준다. 안쪽 필드 이름은 items.sku 처럼 전체 경로로 쓴다''',
    3: '''curl -s '127.0.0.1:9200/orders-nested/_mapping?pretty'

# 리뷰마다 따로 색인되게 타입을 nested 로 정한다
```edit /srv/es/reviews-index.json
       "reviews": {
+        "type": "nested",
         "properties": {
```

cat /srv/es/reviews-index.json

# 이미 만든 인덱스의 object 필드를 nested 로 바꿀 수는 없다. 새 매핑으로 인덱스를 만들고 _reindex 로 옮긴다''',
})

if __name__ == '__main__':
    preview(b)
