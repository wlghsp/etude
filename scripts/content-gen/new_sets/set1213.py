import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from es_lab import setup_cmd, check_cmd
# 세트 1213: Elasticsearch 단원 152(기초) 실습 — 검색 질의(Query DSL)를 직접 써서 보내 본다. 1210 뒤에 둔다.
# 근거: 2026-12-15 미들웨어 나누기 뒤 Elasticsearch 실습 비율이 낮다(gap_middleware.md "Elasticsearch 112·113 T, 62·71·76 Q").
#   62(query/filter 컨텍스트, text/keyword 퀴즈)와 112(검색 JSON 따옴표 고치기)·1210(분석기·match or/and)을 넘어, bool 을 조합한 질의를 직접 보내 결과로 확인한다.
# 샌드박스 linux: Elasticsearch 는 없다. es_lab.py 의 작은 흉내 서버를 127.0.0.1:9200 에 띄워 curl 로 질의하고, 응답은 ES 와 같은 꼴이다.
#   채점은 학습자 질의 파일을 엔진에 직접 넣어 기준 질의와 결과(문서 ID)를 비교한다. setup 데이터(무작위 seed)와 채점 때 고정 seed 로 새로 만든 데이터
#   두 벌에서 비교하므로 ID 를 나열하는 식의 답은 통과하지 못한다. seed 는 /var/tmp/.es_seed 에 있다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다).
# 비교한 세트: 62(개념), 112:6·7·10(_search 응답 읽기, 복잡한 검색은 Query DSL, 따옴표 빠진 JSON), 1210:2·4(_analyze 토큰과 term, match or/and),
#   1115:3(slowlog), 1212:5·8(오래 도는 검색, 와일드카드). 겹치지 않는 각도: term/match 를 필드 타입에 맞게 고쳐 0건 질의 살리기,
#   bool filter 에 range·must_not 조합(경계값 포함·제외), filter 옆 should 가 선택이 되는 함정과 minimum_should_match,
#   동점이 있는 정렬과 from/size 페이지, max_result_window 를 넘는 내보내기를 search_after 와 동점 깨는 정렬로.

GEN = r'''
import random
def gen(seed):
    r = random.Random(seed)
    items = [('Running Shoes', 'shoes'), ('Trail Running Shoes', 'shoes'), ('Rain Shoes', 'shoes'), ('Canvas Shoes', 'shoes'),
             ('Running Socks', 'accessories'), ('Running Cap', 'accessories'), ('Rain Jacket', 'outerwear'), ('Running Jacket', 'outerwear'),
             ('Shoe Bag', 'bags'), ('Backpack', 'bags')]
    colors = ['Red', 'Blue', 'Black', 'White', 'Green', 'Gray']
    stores = ['Gangnam', 'Gangnam Station', 'Seoul Station', 'Pangyo', 'Pangyo Station']
    base = int(datetime.datetime(2026, 11, 24, tzinfo=UTC).timestamp())
    slots = sorted(r.sample(range(21 * 1440), 400))
    nums = r.sample(range(100000, 1000000), 4000)
    docs = []
    for n in nums:
        name, cat = r.choice(items)
        d = {"order_id": "ORD-%d" % n, "customer": "c%04d" % r.randint(1, 900),
             "product": r.choice(colors) + ' ' + name, "category": cat, "store": r.choice(stores),
             "status": r.choices(['paid', 'shipped', 'cancelled', 'refunded'], [25, 60, 8, 7])[0],
             "channel": r.choice(['web', 'app']), "amount": r.randint(5, 180) * 1000,
             "created_at": datetime.datetime.fromtimestamp(base + r.choice(slots) * 60, UTC).strftime('%Y-%m-%dT%H:%M:%SZ')}
        if r.random() < 0.3:
            d["coupon"] = r.choice(['WELCOME10', 'WINTER5', 'VIP20'])
        docs.append(d)
    # 경계값 문서: 기간의 시작·끝 시각, 금액 50000·100000 딱 그 값
    def edge(i, **kw):
        docs[i].update(kw)
        docs[i].pop('coupon', None)
    edge(0, created_at='2026-12-01T00:00:00Z', amount=50000, status='paid')
    edge(1, created_at='2026-12-08T00:00:00Z', amount=120000, status='paid')
    edge(2, created_at='2026-12-07T23:59:00Z', amount=49000, status='shipped')
    edge(3, created_at='2026-11-30T23:59:00Z', amount=90000, status='shipped')
    edge(4, created_at='2026-12-03T09:30:00Z', amount=80000, status='refunded')
    edge(5, channel='app', amount=100000, status='paid')
    edge(6, channel='app', amount=99000, status='shipped')
    edge(7, channel='web', amount=150000, status='paid')
    r.shuffle(docs)
    kw = {"type": "keyword"}
    tk = {"type": "text", "fields": {"keyword": {"type": "keyword", "ignore_above": 256}}}
    props = {"order_id": kw, "customer": kw, "product": tk, "category": kw, "store": tk, "status": kw, "channel": kw,
             "coupon": kw, "amount": {"type": "long"}, "created_at": {"type": "date"}}
    meta = {"mappings": {"properties": props}, "settings": {"index": {"number_of_shards": "1", "number_of_replicas": "0", "max_result_window": "1000"}}}
    return {"orders": (meta, [{"_id": d["order_id"], "_source": d} for d in docs])}
'''


def starter(path, obj):
    return f"\njson.dump({obj!r}, open({path!r}, 'w'), indent=2)\n"


Q1_START = {"query": {"bool": {"must": [{"term": {"product": "Running Shoes"}}, {"match": {"status": "Paid"}}]}}}
Q3_START = {"query": {"bool": {"filter": [{"term": {"channel": "app"}}], "should": [{"exists": {"field": "coupon"}}, {"range": {"amount": {"gte": 100000}}}]}}}

R1 = {"bool": {"filter": [{"match": {"product": {"query": "running shoes", "operator": "and"}}}, {"term": {"status": "paid"}}]}}
R2 = {"bool": {"filter": [{"range": {"created_at": {"gte": "2026-12-01T00:00:00Z", "lt": "2026-12-08T00:00:00Z"}}}, {"range": {"amount": {"gte": 50000}}}],
               "must_not": [{"terms": {"status": ["cancelled", "refunded"]}}]}}
R3 = {"bool": {"filter": [{"term": {"channel": "app"}}], "should": [{"exists": {"field": "coupon"}}, {"range": {"amount": {"gte": 100000}}}], "minimum_should_match": 1}}
R4 = {"query": {"term": {"status": "paid"}}, "sort": [{"amount": "desc"}, {"order_id": "asc"}], "from": 10, "size": 10}


def same_set(path, ref):
    """학습자 질의 파일의 query 가 고르는 문서 집합이 기준과 같은지 (두 데이터에서). 응답이 오류여도 실패"""
    return check_cmd(GEN, f'''
b = body_of({path!r})
for ds in (setup_data(), data(20261215)):
    ix = ds['orders']
    safe(search, ix, b)
    got = set(h[1] for h in safe(matched, ix, b.get('query', {{'match_all': {{}}}})))
    want = set(h[1] for h in matched(ix, {ref!r}))
    if got != want:
        sys.exit(1)
''')


def runs_ok(path):
    return check_cmd(GEN, f'''
b = body_of({path!r})
safe(search, setup_data()['orders'], b)
''')


Q4CHK = check_cmd(GEN, f'''
b = body_of('/srv/es/q4.json')
for ds in (setup_data(), data(20261215)):
    ix = ds['orders']
    got = [h['_id'] for h in safe(search, ix, b)['hits']['hits']]
    want = [h['_id'] for h in search(ix, {R4!r})['hits']['hits']]
    if got != want:
        sys.exit(1)
''')

Q5CHK = check_cmd(GEN, r'''
ix = setup_data()['orders']
allh = sorted(matched(ix, {"term": {"status": "shipped"}}), key=lambda h: (h[2]['created_at'], h[2]['order_id']))
want = [h[1] for h in allh]
got = [l.strip() for l in open('/tmp/shipped_ids.txt') if l.strip()]
if got != want:
    sys.exit(1)
''')

# 흉내 서버가 메모리에 남긴 기록(정렬한 _search 가 200 으로 답한 것)을 로컬 HTTP 로 묻는다. 처음 요청(search_after 없음)부터
# 각 search_after 값이 바로 앞 응답의 마지막 sort 와 같게 이어진 묶음이, search_after 요청 2번 이상으로 shipped 전체를 다 받았어야 한다.
# 전체 건수는 응답의 hits.total 이 아니라 서버가 따로 남긴 전체 매칭 수(matched)로 본다(track_total_hits:false 나 정수 상한을 써도 통과)
SA_USED = check_cmd(GEN, r'''
import urllib.request
hist = json.load(urllib.request.urlopen('http://127.0.0.1:9200/_lab/history', timeout=5))
want = len(matched(setup_data()['orders'], {"term": {"status": "shipped"}}))
chain, prev, ok = None, None, False
for rec in hist:
    sa = rec.get('search_after')
    if rec.get('index') != 'orders':
        chain = None
    elif sa is None:
        chain = {'n': rec['n'], 'sa': 0, 'matched': rec.get('matched')}
    elif chain is not None and prev is not None and sa == prev.get('last'):
        chain['n'] += rec['n']
        chain['sa'] += 1
    else:
        chain = None
    if chain and chain['sa'] >= 2 and chain['n'] == want and chain['matched'] == want:
        ok = True
    prev = rec
sys.exit(0 if ok else 1)
''')

DOCS = [{"title": "Elasticsearch: Query DSL (bool query)", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/query-dsl-bool-query.html"},
        {"title": "Elasticsearch: Term-level queries 와 full text queries", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/term-level-queries.html"},
        {"title": "Elasticsearch: Range query", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/query-dsl-range-query.html"},
        {"title": "Elasticsearch: Paginate search results (from/size, search_after)", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/paginate-search-results.html"}]

b = SetBuilder(1213, 'Elasticsearch 검색 질의 손연습: term 과 match, bool 조합, 범위, should 함정, 정렬과 search_after',
               '검색 질의(Query DSL)를 직접 써서 보내고 결과로 확인합니다. 이 실습 환경에는 진짜 Elasticsearch 대신 같은 꼴로 답하는 작은 흉내 서버가 '
               '`127.0.0.1:9200` 에 떠 있고, 주문 인덱스 `orders` 가 들어 있습니다. curl 로 질의를 보내 보며 0건이던 질의를 살리고, 조건을 조합하고, 깊은 페이지를 끝까지 읽어 냅니다.',
               'linux', 'Elasticsearch', 152, 125, '🔎', DOCS, 1213)
b.use_case = '검색 API 가 0건을 돌려주거나 엉뚱하게 많이 돌려줄 때 질의를 고치고, 화면 페이지나 데이터 내보내기를 깊은 페이지까지 빠짐없이 읽게 만들 수 있어요.'

INTRO = ('이 실습 환경의 `127.0.0.1:9200` 은 Elasticsearch 흉내 서버입니다. 질의는 파일로 써 두고 이렇게 보냅니다.\n\n'
         "```\ncurl -s -H 'Content-Type: application/json' '127.0.0.1:9200/orders/_search?pretty' -d @/srv/es/q1.json\n```\n\n"
         '`-d @파일` 은 파일 내용을 요청 본문으로 보낸다는 뜻입니다. 진짜 Elasticsearch 처럼 본문을 보낼 때 `Content-Type: application/json` 헤더를 빼면 406 오류가 납니다. 매핑은 `curl -s 127.0.0.1:9200/orders/_mapping?pretty`, 건수만 볼 때는 `_search` 대신 `_count` 를 씁니다. '
         '흉내 서버가 아는 질의는 `match_all`, `match`, `term`, `terms`, `range`, `exists`, `bool` 이고, 주소 뒤 파라미터는 `pretty`·`size`·`from` 만 압니다(`?q=` 같은 나머지는 오류).')

S1 = setup_cmd(GEN, "\nimport json\n" + starter('/srv/es/q1.json', Q1_START))
b.nt('0건을 돌려주는 질의 고치기',
     INTRO + '\n\n'
     '`/srv/es/q1.json` 은 "상품 이름(`product`)에 **running 과 shoes 두 단어가 모두** 들어가고 상태(`status`)가 **paid** 인 주문"을 찾으려고 쓴 질의인데, 결과가 0건입니다. '
     '매핑에서 두 필드의 타입을 확인하고, 같은 파일을 고쳐 원래 뜻대로 찾게 하세요.\n\n'
     '- `text` 필드는 저장할 때 소문자 단어(토큰)로 잘려 색인됩니다. `term` 은 검색어를 자르지 않고 토큰 하나와 글자까지 같은지 봅니다.\n'
     '- `match` 는 검색어도 같은 규칙으로 자른 뒤 찾습니다. 단어를 모두 요구하려면 `{"match": {"필드": {"query": "단어 단어", "operator": "and"}}}` 처럼 씁니다.\n'
     '- `keyword` 필드는 값 전체가 한 덩어리입니다. 대소문자도 다르면 다른 값입니다.',
     '`_mapping` 에서 `product` 와 `status` 의 `type` 을 보세요. 문서 하나를 `size=1` 로 열어 `status` 값이 실제로 어떤 글자인지도 확인합니다. 고친 뒤 `hits.total.value` 가 0 이 아닌지 봅니다.',
     "curl -s 127.0.0.1:9200/orders/_mapping?pretty\n"
     "curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/orders/_search?pretty' -d @/srv/es/q1.json | head -20\n"
     "cat > /srv/es/q1.json <<'EOF'\n"
     '{"query": {"bool": {"filter": [\n  {"match": {"product": {"query": "running shoes", "operator": "and"}}},\n  {"term": {"status": "paid"}}\n]}}}\nEOF\n'
     "curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/orders/_count?pretty' -d @/srv/es/q1.json\n\n"
     "# product 는 text 라 'Running Shoes' 는 running, shoes 두 토큰으로 색인된다. term 'Running Shoes' 는 그런 토큰이 없어 0건이다\n"
     "# status 는 keyword 라 값 전체가 같아야 한다. 'Paid' 와 'paid' 는 다른 값이다\n"
     "# operator 를 빼면(or) Running Socks, Rain Shoes 처럼 한 단어만 맞는 상품도 섞인다",
     S1,
     [chk('질의가 오류 없이 실행된다', runs_ok('/srv/es/q1.json')),
      chk('running·shoes 를 모두 가진 paid 주문만 고른다', same_set('/srv/es/q1.json', R1))])

S2 = setup_cmd(GEN)
b.nt('기간·금액 범위와 제외 조건 묶기',
     INTRO.replace('q1.json', 'q2.json') + '\n\n'
     '정산팀이 이런 주문을 찾아 달라고 합니다. 질의를 `/srv/es/q2.json` 에 쓰세요(시각은 모두 UTC 입니다).\n\n'
     '- 주문 시각 `created_at` 이 **2026-12-01T00:00:00Z 이상, 2026-12-08T00:00:00Z 미만**\n'
     '- 금액 `amount` 가 **50000 이상**\n'
     '- 상태 `status` 가 `cancelled`, `refunded` 가 **아닌** 것\n\n'
     '범위는 `{"range": {"필드": {"gte": 값, "lt": 값}}}` 처럼 씁니다(`gte` 이상, `gt` 초과, `lte` 이하, `lt` 미만). '
     '`bool` 안에서 `filter` 는 모두 맞아야 하는 조건(점수 계산 없음), `must_not` 은 맞으면 빼는 조건입니다.',
     '조건 셋을 `bool` 하나에 모읍니다. 경계값(딱 그 시각, 딱 그 금액)이 포함인지 제외인지 문장과 맞춰 보세요. 여러 값 중 하나에 맞는지는 `terms` 로 한 번에 볼 수 있습니다.',
     "cat > /srv/es/q2.json <<'EOF'\n"
     '{"query": {"bool": {\n  "filter": [\n    {"range": {"created_at": {"gte": "2026-12-01T00:00:00Z", "lt": "2026-12-08T00:00:00Z"}}},\n'
     '    {"range": {"amount": {"gte": 50000}}}\n  ],\n  "must_not": [{"terms": {"status": ["cancelled", "refunded"]}}]\n}}}\nEOF\n'
     "curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/orders/_count?pretty' -d @/srv/es/q2.json\n\n"
     "# 날짜 범위는 '이상 ~ 다음 날 0시 미만'(gte/lt)으로 쓰면 하루 끝의 초·밀리초를 따질 필요가 없다\n"
     "# 점수가 필요 없는 조건은 filter 에 둔다. 점수를 계산하지 않고 결과를 캐시할 수 있어 빠르다",
     S2,
     [chk('질의가 오류 없이 실행된다', runs_ok('/srv/es/q2.json')),
      chk('기간·금액·상태 조건에 맞는 주문만 고른다', same_set('/srv/es/q2.json', R2))])

S3 = setup_cmd(GEN, "\nimport json\n" + starter('/srv/es/q3.json', Q3_START))
b.nt('filter 옆에 둔 should 가 아무것도 거르지 않을 때',
     INTRO.replace('q1.json', 'q3.json') + '\n\n'
     '마케팅팀이 "**앱(`channel` 이 app) 주문 중에서 쿠폰(`coupon` 필드)을 썼거나 금액이 100000 이상인 주문**"을 뽑으려고 `/srv/es/q3.json` 을 썼습니다. '
     '그런데 결과 건수가 앱 주문 전체와 같습니다. 같은 파일을 고쳐 원래 뜻대로 거르게 하세요.\n\n'
     '`exists` 는 그 필드에 값이 있는 문서를 고릅니다. `bool` 의 `should` 는 "맞으면 점수를 더하는" 조건이고, 몇 개 이상 맞아야 하는지는 `minimum_should_match` 로 정합니다.',
     '`should` 만 있는 `bool` 과 `must`·`filter` 가 함께 있는 `bool` 에서 `should` 가 필수인지 선택인지 기본값이 다릅니다. 두 질의(지금 파일, 채널 조건만)의 `_count` 를 비교해 보세요.',
     "curl -s -H 'Content-Type: application/json' 127.0.0.1:9200/orders/_count -d @/srv/es/q3.json\n"
     "curl -s -H 'Content-Type: application/json' 127.0.0.1:9200/orders/_count -d '{\"query\": {\"term\": {\"channel\": \"app\"}}}'\n"
     "cat > /srv/es/q3.json <<'EOF'\n"
     '{"query": {"bool": {\n  "filter": [{"term": {"channel": "app"}}],\n  "should": [\n    {"exists": {"field": "coupon"}},\n    {"range": {"amount": {"gte": 100000}}}\n  ],\n'
     '  "minimum_should_match": 1\n}}}\nEOF\n'
     "curl -s -H 'Content-Type: application/json' 127.0.0.1:9200/orders/_count -d @/srv/es/q3.json\n\n"
     "# bool 에 must 나 filter 가 있으면 minimum_should_match 의 기본값은 0 이다. should 는 점수만 올리고 결과를 거르지 않는다\n"
     "# should 만 있으면 기본값이 1 이라 하나는 맞아야 한다. 둘 다 같은 결과를 원하면 minimum_should_match 를 직접 적는 편이 읽기 쉽다\n"
     "# '또는' 묶음을 bool 하나로 따로 만들어 filter 안에 넣어도 같다: filter: [ term, {bool: {should: [...]}} ]",
     S3,
     [chk('질의가 오류 없이 실행된다', runs_ok('/srv/es/q3.json')),
      chk('앱 주문 중 쿠폰을 썼거나 금액 조건에 맞는 것만 고른다', same_set('/srv/es/q3.json', R3))])

S4 = setup_cmd(GEN)
b.nt('동점이 있는 정렬로 두 번째 페이지 읽기',
     INTRO.replace('q1.json', 'q4.json') + '\n\n'
     '고객센터 화면은 **paid** 주문을 **금액이 큰 순서**로 한 페이지에 10건씩 보여 줍니다. 금액이 같은 주문이 많아서, 같은 금액끼리는 **`order_id` 오름차순**으로 순서를 고정하기로 했습니다. '
     '이 순서의 **두 번째 페이지(11~20번째)** 를 돌려주는 요청 본문을 `/srv/es/q4.json` 에 쓰세요.\n\n'
     '정렬은 `"sort": [{"필드": "desc"}, {"필드": "asc"}]` 처럼 앞 기준이 같을 때 다음 기준을 봅니다. 페이지는 `"from"`(건너뛸 건수)과 `"size"`(가져올 건수)로 정합니다.',
     '첫 페이지가 `from` 0 이라면 두 번째 페이지의 `from` 은 몇일까요. 동점 깨는 기준을 빼면 같은 금액끼리의 순서가 색인 순서를 따라 바뀝니다.',
     "cat > /srv/es/q4.json <<'EOF'\n"
     '{"query": {"term": {"status": "paid"}},\n "sort": [{"amount": "desc"}, {"order_id": "asc"}],\n "from": 10, "size": 10}\nEOF\n'
     "curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/orders/_search' -d @/srv/es/q4.json | python3 -c 'import json,sys; [print(h[\"_id\"], h[\"sort\"]) for h in json.load(sys.stdin)[\"hits\"][\"hits\"]]'\n\n"
     "# sort 를 주면 _score 는 계산하지 않고(null) hits 마다 sort 값이 붙는다\n"
     "# 동점 깨는 기준이 없으면 같은 값끼리의 순서는 샤드·세그먼트 사정에 따라 요청마다 달라질 수 있어, 페이지 사이에 같은 문서가 겹치거나 빠진다",
     S4,
     [chk('요청이 오류 없이 실행된다', runs_ok('/srv/es/q4.json')),
      chk('정렬 기준에 맞는 두 번째 페이지 10건이 순서대로 나온다', Q4CHK)])

S5 = setup_cmd(GEN)
b.nt('max_result_window 를 넘는 내보내기를 search_after 로',
     INTRO.replace('q1.json', 'q5.json') + ' 이 문제는 파일을 만들지 않고 스크립트에서 본문을 바로 보내도 됩니다.\n\n'
     '배송 시스템을 옮기려고 상태가 **shipped** 인 주문의 `order_id` 를 모두 내보내야 합니다. 순서는 **`created_at` 오름차순, 같으면 `order_id` 오름차순**이고, '
     '`/tmp/shipped_ids.txt` 에 한 줄에 하나씩 씁니다.\n\n'
     '이 인덱스는 `index.max_result_window` 가 1000 이라 `from + size` 가 1000 을 넘으면 오류가 납니다(`_settings` 로 확인). 그래서 `from` 대신 **`search_after`** 로 이어 읽습니다. '
     '정렬한 요청의 응답에는 hit 마다 `"sort": [...]` 값이 붙는데, 다음 요청 본문에 `"search_after": 그 페이지 마지막 hit 의 sort 값` 을 넣으면 그 뒤부터 돌려줍니다. '
     '돌아오는 hit 가 없을 때까지 되풀이합니다. 한 번에 1000건씩 받으면 요청 서너 번이면 끝나니, `curl` 로 하나씩 이어 보내도 됩니다.',
     '`search_after` 는 마지막 sort 값보다 **뒤에 오는** 문서만 돌려줍니다. sort 기준이 `created_at` 하나뿐이면 페이지 경계에서 같은 시각의 주문이 빠질 수 있습니다. 다 받은 뒤 줄 수가 `_count` 와 같은지 맞춰 보세요.',
     "python3 - <<'EOF'\nimport json, urllib.request\n"
     "body = {'query': {'term': {'status': 'shipped'}}, 'sort': [{'created_at': 'asc'}, {'order_id': 'asc'}], 'size': 500}\n"
     "out = []\nwhile True:\n    req = urllib.request.Request('http://127.0.0.1:9200/orders/_search', json.dumps(body).encode(), {'Content-Type': 'application/json'})\n"
     "    hits = json.load(urllib.request.urlopen(req))['hits']['hits']\n    if not hits:\n        break\n"
     "    out += [h['_id'] for h in hits]\n    body['search_after'] = hits[-1]['sort']\n"
     "open('/tmp/shipped_ids.txt', 'w').write(''.join(x + '\\n' for x in out))\nprint(len(out))\nEOF\n"
     "curl -s -H 'Content-Type: application/json' 127.0.0.1:9200/orders/_count -d '{\"query\": {\"term\": {\"status\": \"shipped\"}}}'\n\n"
     "# from 은 앞의 문서를 매번 다시 모아 버리므로 깊어질수록 비싸다. 그래서 max_result_window(기본 10000)로 막는다\n"
     "# search_after 는 마지막 위치부터 이어 읽는다. sort 마지막에 값이 겹치지 않는 필드(여기서는 order_id)를 둬야 경계에서 빠지거나 겹치지 않는다\n"
     "# 읽는 동안 문서가 바뀌면 순서가 흔들린다. 한 시점으로 고정하려면 point in time(PIT)과 함께 쓴다",
     S5,
     [chk('search_after 로 직전 페이지 끝에서 이어 읽어 끝까지 받았다', SA_USED),
      chk('shipped 주문이 빠짐없이 정한 순서대로 있다', Q5CHK)])

b.fill('search_after 에 넣는 값',
       '정렬한 검색으로 한 페이지를 받았습니다. 다음 페이지를 이어 받으려면 요청 본문의 `search_after` 에 무엇을 넣을까요?',
       '정렬한 검색의 응답에서 hit 마다 붙는 값입니다.',
       '"search_after": 이전 페이지 마지막 hit 의 {0} 값',
       ['sort', '_id', '_score', '_source'], [0],
       '`search_after` 에는 정렬 기준 수만큼의 값, 즉 이전 페이지 마지막 hit 의 `sort` 배열을 그대로 넣습니다. `_id` 하나만으로는 정렬 위치를 알 수 없고, '
       'sort 를 주면 `_score` 는 계산하지 않습니다(null). sort 값의 개수가 sort 기준 수와 다르면 오류가 납니다.')

b.choice('내보내는 도중에 새 문서가 들어올 때',
         'search_after 로 주문 수십만 건을 내보내는 데 몇 분이 걸립니다. 그동안에도 새 주문이 계속 색인되고 상태도 바뀝니다. 내보내기를 시작한 순간의 모습 그대로 끝까지 읽으려면 어떻게 할까요?',
         '요청마다 그때의 최신 인덱스를 보면 순서가 흔들립니다. 한 시점을 붙잡아 두는 기능이 있습니다.',
         ['PIT 를 열어 두고 모든 요청에 PIT id 와 search_after 를 넣는다',
          '요청마다 `refresh=true` 를 붙여 새 문서가 바로 보이게 맞춰 둔다',
          '`from` 으로 바꾸고 `max_result_window` 를 문서 수보다 크게 늘린다',
          'search_after 값에 처음 요청의 `took` 을 함께 넣어 기준 시각을 고정한다'], 0,
         'PIT(point in time, `POST /인덱스/_pit?keep_alive=1m`)는 그 순간의 세그먼트를 붙잡아 두어, 이후 요청이 새 문서나 바뀐 문서를 보지 않게 합니다. PIT 를 쓰는 요청은 본문의 `pit` 에 id 를 넣고 인덱스 이름을 주소에서 뺍니다. '
         'refresh 는 오히려 새 문서를 더 빨리 보이게 합니다. max_result_window 를 늘리면 깊은 페이지에서 메모리를 많이 쓰고, 시점 고정도 되지 않습니다. `took` 은 처리 시간(밀리초)일 뿐 기준 시각이 아닙니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''curl -s '127.0.0.1:9200/orders/_mapping?pretty'
cat /srv/es/q1.json

# product 는 text 라 토큰으로 찾아야 한다. term 을 match 로 바꾸고 두 낱말을 모두 요구한다
```edit /srv/es/q1.json
-          "term": {
-            "product": "Running Shoes"
+          "match": {
+            "product": {"query": "running shoes", "operator": "and"}
```

# status 는 keyword 라 대소문자까지 같아야 한다
```edit /srv/es/q1.json
-            "status": "Paid"
+            "status": "paid"
```

curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/orders/_count?pretty' -d @/srv/es/q1.json

# product 는 text 라 'Running Shoes' 는 running, shoes 두 토큰으로 색인된다. term 'Running Shoes' 는 그런 토큰이 없어 0건이다
# status 는 keyword 라 값 전체가 같아야 한다. 'Paid' 와 'paid' 는 다른 값이다
# operator 를 빼면(or) Running Socks, Rain Shoes 처럼 한 단어만 맞는 상품도 섞인다''',
    3: '''# 두 건수가 같다. should 가 아무것도 거르지 못하고 있다
curl -s -H 'Content-Type: application/json' 127.0.0.1:9200/orders/_count -d @/srv/es/q3.json
curl -s -H 'Content-Type: application/json' 127.0.0.1:9200/orders/_count -d '{"query": {"term": {"channel": "app"}}}'

# should 중 하나는 꼭 맞아야 한다고 적는다
```edit /srv/es/q3.json
       ],
+      "minimum_should_match": 1,
       "should": [
```

curl -s -H 'Content-Type: application/json' 127.0.0.1:9200/orders/_count -d @/srv/es/q3.json

# bool 에 must 나 filter 가 있으면 minimum_should_match 의 기본값은 0 이다. should 는 점수만 올리고 결과를 거르지 않는다
# should 만 있으면 기본값이 1 이라 하나는 맞아야 한다. 둘 다 같은 결과를 원하면 minimum_should_match 를 직접 적는 편이 읽기 쉽다
# '또는' 묶음을 bool 하나로 따로 만들어 filter 안에 넣어도 같다: filter: [ term, {bool: {should: [...]}} ]''',
    5: EX + '''# 모두 몇 건인지 본다. 한 번에 1000건까지 받으니 세 번이면 된다
curl -s -H 'Content-Type: application/json' 127.0.0.1:9200/orders/_count -d '{"query": {"term": {"status": "shipped"}}}'

# 첫 1000건을 받아 두고, 마지막 문서의 sort 값을 본다
curl -s -H 'Content-Type: application/json' 127.0.0.1:9200/orders/_search -d '{"size": 1000, "query": {"term": {"status": "shipped"}},
  "sort": [{"created_at": "asc"}, {"order_id": "asc"}]}' > /tmp/p1.json
grep -o '"sort": \\[[^]]*\\]' /tmp/p1.json | tail -1

# 그 값을 search_after 에 넣어 다음 1000건을 받는다
curl -s -H 'Content-Type: application/json' 127.0.0.1:9200/orders/_search -d '{"size": 1000, "query": {"term": {"status": "shipped"}},
  "sort": [{"created_at": "asc"}, {"order_id": "asc"}],
  "search_after": [1796223240000, "ORD-234725"]}' > /tmp/p2.json
grep -o '"sort": \\[[^]]*\\]' /tmp/p2.json | tail -1

# 같은 방법으로 나머지를 받는다
curl -s -H 'Content-Type: application/json' 127.0.0.1:9200/orders/_search -d '{"size": 1000, "query": {"term": {"status": "shipped"}},
  "sort": [{"created_at": "asc"}, {"order_id": "asc"}],
  "search_after": [1797008400000, "ORD-954816"]}' > /tmp/p3.json

# 받은 순서대로 _id 만 뽑는다. 줄 수가 처음 센 건수와 같아야 한다
cat /tmp/p1.json /tmp/p2.json /tmp/p3.json | grep -o '"_id": "[^"]*"' | cut -d'"' -f4 > /tmp/shipped_ids.txt
wc -l /tmp/shipped_ids.txt

# from 은 앞의 문서를 매번 다시 모아 버리므로 깊어질수록 비싸다. 그래서 max_result_window(기본 10000)로 막는다
# search_after 는 마지막 위치부터 이어 읽는다. sort 마지막에 값이 겹치지 않는 필드(여기서는 order_id)를 둬야 경계에서 빠지거나 겹치지 않는다
# 읽는 동안 문서가 바뀌면 순서가 흔들린다. 한 시점으로 고정하려면 point in time(PIT)과 함께 쓴다''',
})

if __name__ == '__main__':
    preview(b)
