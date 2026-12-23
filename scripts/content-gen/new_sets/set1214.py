import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from es_lab import setup_cmd, check_cmd
# 세트 1214: Elasticsearch 단원 152(기초) 실습 — 집계(aggregations)를 직접 써서 보내 본다. 1213(검색 질의) 뒤에 둔다.
# 근거: gap_middleware.md 의 Elasticsearch 실습 부족. 집계는 62·112·76 퀴즈와 1210:5·6(keyword 집계 버킷, text 필드 집계 오류)에서 terms 만 짧게 나왔다.
# 샌드박스 linux: es_lab.py 의 흉내 서버(127.0.0.1:9200)에 curl 로 집계를 보낸다. 인덱스 orders 는 샤드 3개이고, terms 집계는 ES 처럼 샤드마다
#   shard_size 개만 모아 합치므로 근사 오차(doc_count_error_upper_bound)가 실제로 생긴다. 채점은 학습자 요청 파일을 엔진에 직접 넣어
#   기준 요청과 집계 결과를 setup 데이터와 채점 때 고정 seed 로 만든 데이터 두 벌에서 비교한다.
# 비교한 세트: 1210:5·6(keyword 필드 terms 버킷, text 필드 집계 → .keyword), 112(_search 응답 읽기), 1213(검색 질의·정렬).
#   겹치지 않는 각도: 하위 집계 값으로 버킷 정렬, 시간대를 지정한 일별 date_histogram, 범위 안의 고유 고객 수(cardinality),
#   샤드 쏠림으로 틀린 terms 상위 N 과 shard_size, range 집계의 경계(from 포함·to 미포함).

GEN = r'''
import random
def gen(seed):
    r = random.Random(seed)
    names = ['s-%03d' % x for x in r.sample(range(100, 1000), 95)]
    loc, win, noise = names[:60], names[60:65], names[65:]
    # 샤드별로 문서 ID 를 모은다 (엔진과 같은 규칙: crc32(id) % 3)
    pool = {0: [], 1: [], 2: []}
    k = r.randint(10000, 50000)
    while min(len(v) for v in pool.values()) < 1400:
        i = 'o-%07d' % k; k += 1
        pool[zlib.crc32(i.encode()) % 3].append(i)
    for v in pool.values():
        r.shuffle(v)
    plan = []   # (shard, seller)
    for s in range(3):
        for nm in loc[s * 20:(s + 1) * 20]:
            plan += [(s, nm)] * r.randint(22, 38)   # 한 샤드에만 몰린 판매자: 샤드 안에서는 크지만 전체로는 작다
    for nm, tot in zip(win, r.sample(range(40, 49), 5)):
        while True:   # 세 샤드에 고르게: 샤드마다 12~16 이라 샤드 안 상위 17 에는 못 든다
            a, b_ = r.randint(12, 16), r.randint(12, 16)
            c = tot - a - b_
            if 12 <= c <= 16:
                break
        plan += [(0, nm)] * a + [(1, nm)] * b_ + [(2, nm)] * c
    for nm in noise:
        plan += [(r.randrange(3), nm) for _ in range(r.randint(1, 8))]
    r.shuffle(plan)
    cats = ['shoes', 'outerwear', 'bags', 'accessories', 'kids', 'outdoor', 'sports']
    while True:
        wt = [r.randint(5, 30) for _ in cats]
        mean = dict(zip(cats, r.sample(range(20000, 100000, 10000), len(cats))))
        by_cnt = [c for _, c in sorted(zip(wt, cats), key=lambda x: (-x[0], x[1]))][:3]
        by_avg = sorted(cats, key=lambda c: -mean[c])[:3]
        if by_cnt != by_avg and len(set(wt)) == len(wt):
            break
    start = int(datetime.datetime(2026, 11, 30, 15, tzinfo=UTC).timestamp())
    docs = []
    for s, nm in plan:
        cat = r.choices(cats, wt)[0]
        amt = max(1000, int(r.gauss(mean[cat], mean[cat] * 0.25) / 100) * 100)
        if amt in (30000, 100000):
            amt += 100
        d = {"order_id": pool[s].pop(), "seller": nm, "category": cat, "customer": "c%04d" % r.randint(1, 400), "amount": amt,
             "created_at": datetime.datetime.fromtimestamp(start + r.randrange(7 * 86400), UTC).strftime('%Y-%m-%dT%H:%M:%SZ')}
        docs.append(d)
    for i, a in enumerate([30000, 30000, 100000, 100000, 29900, 99900]):   # 경계 금액
        docs[i]['amount'] = a
    kw = {"type": "keyword"}
    props = {"order_id": kw, "seller": kw, "category": kw, "customer": kw, "amount": {"type": "long"}, "created_at": {"type": "date"}}
    meta = {"mappings": {"properties": props}, "settings": {"index": {"number_of_shards": "3", "number_of_replicas": "0", "max_result_window": "10000"}}}
    return {"orders": (meta, [{"_id": d["order_id"], "_source": d} for d in docs])}
'''

COMMON = r'''
def the_agg(resp):
    a = resp.get('aggregations', {})
    if len(a) != 1:
        sys.exit(1)
    return list(a.values())[0]
def run_both(path, fn):
    b = body_of(path)
    for ds in (setup_data(), data(20261215)):
        ix = ds['orders']
        if fn(ix, the_agg(safe(search, ix, b))) is False:
            sys.exit(1)
'''

R1 = {"size": 0, "aggs": {"c": {"terms": {"field": "category", "size": 3, "order": {"avg_amount": "desc"}}, "aggs": {"avg_amount": {"avg": {"field": "amount"}}}}}}
R2 = {"size": 0, "aggs": {"d": {"date_histogram": {"field": "created_at", "calendar_interval": "day", "time_zone": "+09:00"}}}}
R3 = {"size": 0, "query": {"range": {"created_at": {"gte": "2026-12-03T00:00:00+09:00", "lt": "2026-12-04T00:00:00+09:00"}}}, "aggs": {"u": {"cardinality": {"field": "customer"}}}}
R5 = {"size": 0, "aggs": {"a": {"range": {"field": "amount", "ranges": [{"to": 30000}, {"from": 30000, "to": 100000}, {"from": 100000}]}}}}
Q4_START = {"size": 0, "aggs": {"top_sellers": {"terms": {"field": "seller", "size": 5}}}}

C1 = check_cmd(GEN, COMMON + f'''
def f(ix, a):
    got = [x['key'] for x in a.get('buckets', [])][:3]
    want = [x['key'] for x in search(ix, {R1!r})['aggregations']['c']['buckets']]
    return len(got) == 3 and got == want
run_both('/srv/es/q1.json', f)
''')

C2 = check_cmd(GEN, COMMON + f'''
def f(ix, a):
    got = [(x['key'], x['doc_count']) for x in a.get('buckets', []) if x.get('doc_count')]
    want = [(x['key'], x['doc_count']) for x in search(ix, {R2!r})['aggregations']['d']['buckets'] if x['doc_count']]
    return got == want
run_both('/srv/es/q2.json', f)
''')

C3 = check_cmd(GEN, COMMON + f'''
def vals(o):
    out = []
    if isinstance(o, dict):
        for k, v in o.items():
            if k == 'value':
                out.append(v)
            else:
                out += vals(v)
    elif isinstance(o, list):
        for v in o:
            out += vals(v)
    return out
def f(ix, a):
    want = search(ix, {R3!r})['aggregations']['u']['value']
    return vals(a) == [want]
run_both('/srv/es/q3.json', f)
''')

C4 = check_cmd(GEN, COMMON + r'''
def f(ix, a):
    cnt = {}
    for i, _id, src in ix.docs:
        cnt[src['seller']] = cnt.get(src['seller'], 0) + 1
    want = sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))[:5]
    got = [(x['key'], x['doc_count']) for x in a.get('buckets', [])][:5]
    return got == want
run_both('/srv/es/q4.json', f)
''')

C5 = check_cmd(GEN, COMMON + f'''
def f(ix, a):
    got = [x['doc_count'] for x in a.get('buckets', [])]
    want = [x['doc_count'] for x in search(ix, {R5!r})['aggregations']['a']['buckets']]
    return got == want
run_both('/srv/es/q5.json', f)
''')


def runs_ok(path):
    return check_cmd(GEN, COMMON + f'''
b = body_of({path!r})
the_agg(safe(search, setup_data()['orders'], b))
''')


DOCS = [{"title": "Elasticsearch: Aggregations", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/search-aggregations.html"},
        {"title": "Elasticsearch: Terms aggregation (shard_size, 오차)", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/search-aggregations-bucket-terms-aggregation.html"},
        {"title": "Elasticsearch: Date histogram aggregation", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/search-aggregations-bucket-datehistogram-aggregation.html"},
        {"title": "Elasticsearch: Cardinality aggregation", "url": "https://www.elastic.co/guide/en/elasticsearch/reference/current/search-aggregations-metrics-cardinality-aggregation.html"}]

b = SetBuilder(1214, 'Elasticsearch 집계 손연습: 하위 집계로 정렬, 한국 시간 일별 건수, 고유 고객 수, 틀린 상위 5개와 shard_size, 금액 구간',
               '검색 결과를 묶어 세는 집계(aggregations)를 직접 써서 보냅니다. 이 실습 환경에는 진짜 Elasticsearch 대신 같은 꼴로 답하는 작은 흉내 서버가 '
               '`127.0.0.1:9200` 에 떠 있고, 샤드 3개짜리 주문 인덱스 `orders` 가 들어 있습니다. 대시보드 숫자를 집계로 뽑으면서 시간대·근사 오차·경계값 때문에 숫자가 틀어지는 곳을 확인합니다.',
               'linux', 'Elasticsearch', 152, 125, '📊', DOCS, 1214)
b.use_case = 'Kibana 나 대시보드의 숫자가 이상할 때 집계 요청을 직접 보내 시간대·샤드 근사 오차·구간 경계 때문인지 가려낼 수 있어요.'

INTRO = ('이 실습 환경의 `127.0.0.1:9200` 은 Elasticsearch 흉내 서버이고, 인덱스 `orders` 의 필드는 `order_id`·`seller`·`category`·`customer`(keyword), `amount`(long, 원), `created_at`(date, UTC 로 저장) 입니다. '
         '요청 본문을 파일로 써 두고 이렇게 보냅니다(본문을 보낼 때 `Content-Type: application/json` 헤더를 빼면 진짜 ES 처럼 406 오류가 납니다).\n\n'
         "```\ncurl -s -H 'Content-Type: application/json' '127.0.0.1:9200/orders/_search?pretty' -d @/srv/es/q1.json\n```\n\n"
         '집계는 본문의 `"aggs": {"내가 붙일 이름": {"집계 종류": {...}}}` 에 쓰고, 결과는 응답의 `aggregations.내가 붙인 이름` 에 나옵니다. 문서 목록이 필요 없으면 `"size": 0` 을 둡니다. '
         '흉내 서버가 아는 집계는 `terms`, `date_histogram`, `range`, `filter`, `missing`, `cardinality`, `avg`, `sum`, `min`, `max`, `value_count` 이고, 질의는 `match_all`·`match`·`term`·`terms`·`range`·`exists`·`bool` 입니다. '
         '주소 뒤 파라미터는 `pretty`·`size`·`from` 만 압니다. 요청 파일의 최상위 집계는 **하나만** 둡니다.')

b.nt('평균 금액이 높은 카테고리 3개',
     INTRO + '\n\n'
     '**카테고리별 평균 주문 금액이 높은 순서로 3개 카테고리**를 돌려주는 요청을 `/srv/es/q1.json` 에 쓰세요. 집계 결과의 버킷이 그 순서로 나와야 합니다.\n\n'
     '버킷 집계(`terms` 등) 안에 `"aggs"` 를 한 번 더 두면 버킷마다 하위 집계가 계산됩니다. 예: `{"terms": {"field": "category"}, "aggs": {"avg_amount": {"avg": {"field": "amount"}}}}`. '
     '`terms` 의 버킷 순서는 `"order"` 로 바꿀 수 있습니다(기본은 문서 수 `_count` 내림차순).',
     '`order` 에는 `_count`, `_key` 말고 하위 집계 이름도 쓸 수 있습니다. 문서 수가 많은 순서와 평균이 높은 순서가 다르다는 점을 응답으로 확인해 보세요.',
     "cat > /srv/es/q1.json <<'EOF'\n"
     '{"size": 0,\n "aggs": {"by_cat": {\n   "terms": {"field": "category", "size": 3, "order": {"avg_amount": "desc"}},\n   "aggs": {"avg_amount": {"avg": {"field": "amount"}}}\n }}}\nEOF\n'
     "curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/orders/_search?pretty' -d @/srv/es/q1.json\n\n"
     "# order 를 빼면 문서 수가 많은 카테고리 3개가 나온다. 평균이 높은 3개와 다르다\n"
     "# 하위 집계 값으로 정렬하면 샤드마다 고른 후보가 전체 순서와 어긋날 수 있다. 카테고리처럼 값 종류가 적으면 문제없다",
     setup_cmd(GEN),
     [chk('요청이 오류 없이 실행된다', runs_ok('/srv/es/q1.json')),
      chk('카테고리 3개가 평균 금액 순서로 나온다', C1)])

b.nt('한국 시간으로 하루씩 세기',
     INTRO.replace('q1.json', 'q2.json') + '\n\n'
     '운영 보고서에 **한국 시간(UTC+9) 기준 날짜별 주문 수**를 넣으려 합니다. `date_histogram` 집계로 하루 단위 버킷을 만드는 요청을 `/srv/es/q2.json` 에 쓰세요.\n\n'
     '`date_histogram` 은 `{"field": "날짜 필드", "calendar_interval": "day"}` 처럼 씁니다. 날짜는 UTC 로 저장되어 있어서, 아무것도 주지 않으면 **UTC 의 0시**를 기준으로 하루를 자릅니다. '
     '`"time_zone"` 을 주면 그 시간대의 0시 기준으로 자릅니다(값 예: `+09:00`, `Asia/Seoul`).',
     '버킷의 `key_as_string` 끝에 붙은 시간대 표시와 시각을 보세요. 한국 시간 하루는 UTC 로 전날 15시에 시작합니다.',
     "cat > /srv/es/q2.json <<'EOF'\n"
     '{"size": 0,\n "aggs": {"per_day": {"date_histogram": {"field": "created_at", "calendar_interval": "day", "time_zone": "+09:00"}}}}\nEOF\n'
     "curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/orders/_search?pretty' -d @/srv/es/q2.json | grep -E 'key_as_string|doc_count'\n\n"
     "# time_zone 이 없으면 한국 시간 0~9시 주문이 전날 버킷에 들어가 날짜별 숫자가 어긋난다\n"
     "# Kibana 는 브라우저 시간대를 time_zone 으로 붙여 보낸다. 직접 만든 보고서 쿼리는 빠뜨리기 쉽다",
     setup_cmd(GEN),
     [chk('요청이 오류 없이 실행된다', runs_ok('/srv/es/q2.json')),
      chk('한국 시간 하루 단위로 나뉜 건수가 맞다', C2)])

b.nt('하루 동안 주문한 고유 고객 수',
     INTRO.replace('q1.json', 'q3.json') + '\n\n'
     '**한국 시간 2026-12-03 하루 동안 주문한 서로 다른 고객(`customer`) 수**를 돌려주는 요청을 `/srv/es/q3.json` 에 쓰세요. 결과 숫자는 집계의 `value` 하나로 나와야 합니다.\n\n'
     '- 고유한 값의 수는 `{"cardinality": {"field": "필드"}}` 집계로 셉니다. `value_count` 는 값의 개수(주문 수)를 셉니다.\n'
     '- 기간은 본문의 `"query"` 에 `range` 로 거릅니다. 날짜 값에는 `2026-12-03T00:00:00+09:00` 처럼 시간대를 붙이거나, range 안에 `"time_zone": "+09:00"` 을 둘 수 있습니다.',
     '"하루"를 이상·미만으로 잡고, 그 시각이 어느 시간대 기준인지 확인하세요. 같은 고객이 여러 번 주문했다면 한 번만 셉니다.',
     "cat > /srv/es/q3.json <<'EOF'\n"
     '{"size": 0,\n "query": {"range": {"created_at": {"gte": "2026-12-03T00:00:00+09:00", "lt": "2026-12-04T00:00:00+09:00"}}},\n'
     ' "aggs": {"uniq_customers": {"cardinality": {"field": "customer"}}}}\nEOF\n'
     "curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/orders/_search?pretty' -d @/srv/es/q3.json | grep -A2 uniq\n\n"
     "# 진짜 Elasticsearch 의 cardinality 는 HyperLogLog++ 로 어림한 값이다. precision_threshold(기본 3000) 아래에서는 거의 정확하고, 그 위로는 약간 오차가 있다\n"
     "# 이 흉내 서버는 정확히 센다",
     setup_cmd(GEN),
     [chk('요청이 오류 없이 실행된다', runs_ok('/srv/es/q3.json')),
      chk('그날 주문한 고유 고객 수가 맞다', C3)])

S4 = setup_cmd(GEN, f"\nimport json\njson.dump({Q4_START!r}, open('/srv/es/q4.json', 'w'), indent=2)\n")
b.nt('샤드 쏠림으로 틀린 상위 5개 판매자',
     INTRO.replace('q1.json', 'q4.json') + '\n\n'
     '`/srv/es/q4.json` 은 "주문이 가장 많은 판매자 5명"을 뽑는 요청입니다. 그런데 정산 DB 로 센 숫자와 순위·건수가 다릅니다. 응답의 `doc_count_error_upper_bound` 도 0 이 아닙니다.\n\n'
     '`terms` 집계는 샤드마다 상위 `shard_size` 개(기본값 `size × 1.5 + 10`)만 골라 보내고, 조정 노드가 그것을 합쳐 최종 `size` 개를 고릅니다. '
     '어떤 판매자가 샤드마다 조금씩 고르게 많으면, 샤드 안에서는 상위에 못 들어 아예 빠질 수 있습니다. '
     '`doc_count_error_upper_bound` 는 이렇게 빠졌을 수 있는 건수의 최대치입니다.\n\n'
     '같은 파일을 고쳐 **실제 주문 수 기준 상위 5명이 정확한 건수로** 첫 5개 버킷에 나오게 하세요.',
     '샤드마다 후보를 몇 개씩 보내는지 늘리면 합칠 때 빠지는 판매자가 줄어듭니다. `doc_count_error_upper_bound` 가 0 이 되면 빠진 것이 없다는 뜻입니다.',
     "curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/orders/_search?pretty' -d @/srv/es/q4.json\n"
     "cat > /srv/es/q4.json <<'EOF'\n"
     '{"size": 0,\n "aggs": {"top_sellers": {"terms": {"field": "seller", "size": 5, "shard_size": 200}}}}\nEOF\n'
     "curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/orders/_search?pretty' -d @/srv/es/q4.json\n\n"
     "# 기본 shard_size 로는 한 샤드에만 몰린 판매자들이 샤드마다 상위를 차지하고, 세 샤드에 고르게 많은 판매자는 어느 샤드에서도 상위에 못 든다\n"
     "# shard_size 를 늘리면 정확해지는 대신 샤드가 보내는 버킷이 늘어 메모리·네트워크를 더 쓴다. 값 종류가 아주 많으면 composite 집계로 전부 넘겨 받는 방법도 있다",
     S4,
     [chk('요청이 오류 없이 실행된다', runs_ok('/srv/es/q4.json')),
      chk('실제 상위 5명이 정확한 건수로 나온다', C4)])

b.nt('금액 구간별 주문 수와 경계값',
     INTRO.replace('q1.json', 'q5.json') + '\n\n'
     '주문 금액을 세 구간으로 나눠 주문 수를 세는 요청을 `/srv/es/q5.json` 에 쓰세요. 버킷은 아래 순서로 세 개가 나와야 합니다.\n\n'
     '1. 30000원 미만\n2. 30000원 이상 100000원 미만\n3. 100000원 이상\n\n'
     '`range` 집계는 `{"range": {"field": "필드", "ranges": [{"to": 값}, {"from": 값, "to": 값}, {"from": 값}]}}` 처럼 씁니다.',
     '`range` 집계의 `from` 과 `to` 가 각각 그 값을 포함하는지 문서에서 확인하고, 금액이 딱 30000·100000 인 주문이 어느 버킷에 들어가는지 봅니다.',
     "cat > /srv/es/q5.json <<'EOF'\n"
     '{"size": 0,\n "aggs": {"amount_band": {"range": {"field": "amount", "ranges": [\n   {"to": 30000}, {"from": 30000, "to": 100000}, {"from": 100000}\n ]}}}}\nEOF\n'
     "curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/orders/_search?pretty' -d @/srv/es/q5.json\n\n"
     "# range 집계는 from 을 포함하고 to 는 포함하지 않는다. 그래서 30000 은 두 번째, 100000 은 세 번째 버킷에 들어간다\n"
     "# 구간이 겹치거나 비어 있어도 오류는 나지 않는다. 한 문서가 두 버킷에 함께 셀 수 있으니 구간을 맞물리게 쓴다",
     setup_cmd(GEN),
     [chk('요청이 오류 없이 실행된다', runs_ok('/srv/es/q5.json')),
      chk('세 구간의 주문 수가 맞다', C5)])

b.fill('달마다 자르는 간격',
       '월별 주문 수를 `date_histogram` 으로 뽑으려 합니다. 달마다 길이(28~31일)가 다르므로, 달력을 따라 자르는 간격 옵션을 써야 합니다. 빈칸에 들어갈 옵션은?',
       '길이가 고정된 간격과 달력을 따르는 간격을 따로 적습니다.',
       '"date_histogram": {"field": "created_at", "{0}": "month", "time_zone": "+09:00"}',
       ['calendar_interval', 'fixed_interval', 'interval', 'period'], [0],
       '`calendar_interval` 은 달력 단위(minute·hour·day·week·month·quarter·year)로 자르고, 서머타임이나 달의 길이를 따릅니다. '
       '`fixed_interval` 은 `30m`, `12h`, `7d` 처럼 길이가 고정된 간격만 받고, `month` 처럼 길이가 바뀌는 단위는 오류입니다. 옛 `interval` 옵션은 7.2 에서 두 가지로 나뉘며 쓰지 않게 됐고 8.0 에서 없어졌습니다.')

b.choice('cardinality 결과가 정확하지 않은 이유',
         '고유 방문자가 수백만 명인 로그 인덱스에서 `cardinality` 집계로 센 값이 DB 의 `COUNT(DISTINCT)` 와 1% 남짓 다릅니다. 가장 알맞은 설명은?',
         '수백만 개의 서로 다른 값을 모두 기억하려면 메모리가 얼마나 필요할지 생각해 보세요.',
         ['HyperLogLog++ 로 어림하는 집계라 값이 많으면 오차가 난다',
          '샤드 하나에 있는 문서만 세고 나머지 샤드의 문서는 건너뛰기 때문이다',
          'keyword 필드는 대소문자를 구분하지 않고 같은 값으로 묶어 세기 때문이다',
          'refresh 되기 전의 문서까지 세그먼트마다 두 번씩 세기 때문이다'], 0,
         '`cardinality` 는 값마다 해시를 만들어 HyperLogLog++ 로 어림합니다. `precision_threshold`(기본 3000, 최대 40000) 아래에서는 거의 정확하고, 그보다 많으면 메모리를 일정하게 쓰는 대신 작은 오차가 납니다. '
         '모든 샤드의 결과를 합치며, keyword 는 대소문자를 구분하고, refresh 전 문서는 아예 보이지 않습니다. 정확한 값이 꼭 필요하면 composite 집계로 값을 모두 넘겨 받아 셉니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    4: '''curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/orders/_search?pretty' -d @/srv/es/q4.json

# 샤드마다 더 많은 후보를 보내게 한다. 판매자 수보다 넉넉하면 빠지는 판매자가 없다
```edit /srv/es/q4.json
-        "size": 5
+        "size": 5,
+        "shard_size": 200
```

curl -s -H 'Content-Type: application/json' '127.0.0.1:9200/orders/_search?pretty' -d @/srv/es/q4.json

# 기본 shard_size 로는 한 샤드에만 몰린 판매자들이 샤드마다 상위를 차지하고, 세 샤드에 고르게 많은 판매자는 어느 샤드에서도 상위에 못 든다
# shard_size 를 늘리면 정확해지는 대신 샤드가 보내는 버킷이 늘어 메모리·네트워크를 더 쓴다. 값 종류가 아주 많으면 composite 집계로 전부 넘겨 받는 방법도 있다''',
})

if __name__ == '__main__':
    preview(b)
