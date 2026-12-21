import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, MONGO_NOTE, MONGO_DOCS, put, mongo_setup, mq
# 세트 1716: NoSQL·시계열 단원 189(MongoDB 집계 파이프라인) 세 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-21 Jiho 승인(단원당 2세트 → 4세트 보강).
# 1693 은 $group·$unwind·$lookup(같음)·한국 날짜, 1703 은 $bucket·누적 합·$merge·$graphLookup 이었다.
# 여기서는 $facet(한 번에 여러 요약), 파이프라인을 받는 $lookup(그때 가격 찾기), $setWindowFields 의 $rank(동순위), $group 의 $topN 을 다룬다.
# 실습은 모두 뷰(createView)를 만들게 한다. 채점은 평범한 JS 로 기대값을 계산해 비교하고, 원본에 문서를 더해 뷰가 따라오는지 본 뒤 지운다(답을 컬렉션에 적어 두는 우회를 막는다).
# 실제로 확인한 것(8.0): 뷰는 getCollectionInfos 에 type 'view' 로 보인다. $topN 의 sortBy 에 두 번째 기준을 주면 같은 값끼리 순서가 정해진다.

DOCS = MONGO_DOCS + [{"title": "MongoDB 매뉴얼: $facet", "url": "https://www.mongodb.com/docs/manual/reference/operator/aggregation/facet/"},
                     {"title": "MongoDB 매뉴얼: $lookup", "url": "https://www.mongodb.com/docs/manual/reference/operator/aggregation/lookup/"},
                     {"title": "MongoDB 매뉴얼: $setWindowFields", "url": "https://www.mongodb.com/docs/manual/reference/operator/aggregation/setWindowFields/"},
                     {"title": "MongoDB 매뉴얼: $topN", "url": "https://www.mongodb.com/docs/manual/reference/operator/aggregation/topN/"}]

IS_VIEW = r'''const isView = n => { const i = db.getCollectionInfos({ name: n })[0]; return !!i && i.type === 'view'; };
'''

b = SetBuilder(1716, 'MongoDB 집계 3: 한 번에 여러 요약($facet), 그때 가격 찾기($lookup 파이프라인), 동순위($rank), 그룹별 상위 N($topN)',
               '집계 단계를 더 넓게 씁니다. 검색 화면의 여러 요약을 한 번에 만들고, 주문 시각에 맞는 가격을 이력에서 찾아 붙이고, 지역별 판매 순위를 동순위까지 매기고, '
               '분류마다 가장 비싼 상품 둘을 고릅니다. 결과는 모두 뷰로 만들어 원본이 바뀌면 바로 따라오게 합니다.',
               'linux-nosql', 'NoSQL·시계열', 189, 46, '🍃', DOCS, 1716)
b.use_case = '검색 결과 옆 필터 개수, 주문 당시 가격, 지역별 순위표, 분류별 대표 상품처럼 화면에 바로 쓰는 요약을 MongoDB 집계 한 번으로 만들 수 있어요.'

b.choice('$facet 안의 단계',
         '상품 검색 화면에서 분류별 개수·브랜드 상위·가격 통계를 `$facet` 한 번으로 만듭니다. 맞는 설명은?',
         '$facet 은 같은 입력 문서를 여러 갈래 파이프라인에 나눠 줍니다.',
         ['인덱스는 $facet 앞 단계에서만 쓰일 수 있다', '갈래마다 컬렉션을 다시 읽어 각자 인덱스를 고른다', '갈래 하나의 결과가 다음 갈래의 입력으로 넘어간다', '갈래 결과는 갈래마다 다른 문서로 따로 나온다'], 0,
         '$facet 은 앞 단계에서 온 문서 묶음을 모든 갈래에 똑같이 넘기고, 갈래 결과를 배열 필드로 담은 **문서 하나**를 냅니다. 컬렉션을 다시 읽지 않으므로 갈래 안의 단계는 인덱스를 쓸 수 없고, '
         '좁히는 조건은 $facet 앞의 $match 에 둬야 합니다. 출력 문서 하나도 16MB 한도를 받으니 갈래마다 $limit 을 둡니다.')
b.choice('같음이 아닌 조건으로 잇기',
         '주문마다 "주문 시각 직전에 시작된 가격" 을 가격 이력 컬렉션에서 찾아 붙이려 합니다. 알맞은 방법은?',
         '`localField`/`foreignField` 는 값이 같은지만 봅니다.',
         ['$lookup 에 let 과 pipeline 을 주고 $expr 로 시각을 비교한다', '$lookup 의 localField 에 시각, foreignField 에 시작일을 준다', '$unwind 로 이력을 펼친 뒤 $group 으로 첫 값을 고른다', '$graphLookup 으로 이력을 시작일 순으로 따라간다'], 0,
         '파이프라인을 받는 $lookup 은 `let` 으로 바깥 문서 값을 변수로 넘기고, 안쪽 `$match` 의 `$expr` 에서 `$$sku`·`$$at` 과 비교·`$sort`·`$limit` 을 할 수 있습니다. '
         'localField/foreignField 는 같은 값만 잇고, 이력을 모두 펼쳐 묶는 방법은 문서가 크게 불어나며, $graphLookup 은 같은 컬렉션 안의 관계를 재귀로 따라갑니다.')
b.choice('동점일 때의 순위',
         '판매액 [900, 800, 800, 700] 에 순위를 매깁니다. `$rank`, `$denseRank`, `$documentNumber` 의 결과로 맞는 것은?',
         '세 연산자는 동점을 다루는 방식이 다릅니다. 동점 다음 번호를 건너뛰는지, 동점에도 서로 다른 번호를 주는지 따져 보세요.',
         ['$rank 1,2,2,4 · $denseRank 1,2,2,3 · $documentNumber 1,2,3,4', '$rank 1,2,2,3 · $denseRank 1,2,2,4 · $documentNumber 1,2,3,4', '$rank 1,2,3,4 · $denseRank 1,2,2,3 · $documentNumber 1,2,2,4', '셋 다 1,2,2,3 이고 출력 필드 이름만 다르다'], 0,
         '`$rank` 는 동점에 같은 순위를 주고 다음 순위를 동점 수만큼 건너뜁니다(1,2,2,4). `$denseRank` 는 건너뛰지 않고(1,2,2,3), `$documentNumber` 는 동점과 무관하게 정렬 순서대로 번호를 붙입니다. '
         '"3위까지 상" 을 줄 때 동점자를 모두 넣으려면 $rank 나 $denseRank 를 씁니다.')
b.fill('그룹마다 상위 N 과 순위',
       '분류마다 가장 비싼 상품 이름 2개를 모으고, 지역마다 판매액 순위를 매깁니다. 빈칸을 채우세요.',
       '첫째는 $group 안에서 정렬 기준으로 앞의 n 개를 모으는 누산기, 둘째는 동점에 같은 순위를 주는 창 연산자입니다.',
       '{ $group: { _id: "$category", top: { {0}: { n: 2, sortBy: { price: -1, name: 1 }, output: "$name" } } } }\n\n'
       '{ $setWindowFields: { partitionBy: "$region", sortBy: { total: -1 }, output: { rank: { {1}: {} } } } }',
       ['$topN', '$rank', '$firstN', '$documentNumber', '$push', '$sum'], [0, 1],
       '`$topN` 은 그룹 안에서 sortBy 순서로 앞의 n 개를 고릅니다(5.2+). `$firstN` 은 정렬 기준 없이 들어온 순서대로 n 개라, 앞에 $sort 가 있어야 같은 뜻입니다. '
       '`$rank` 는 partitionBy 마다 sortBy 순서의 순위를 매기고 동점은 같은 순위입니다.')

# ---- 실습 1: $facet
JS1 = r'''
const cats = ['phone', 'laptop', 'audio', 'camera', 'watch'], brands = ['acme', 'nova', 'zen', 'orbit', 'pico', 'luma'];
const docs = [];
for (let i = 1; i <= 3000; i++) docs.push({ _id: i, category: cats[Math.floor(Math.random() * 5)], brand: brands[Math.floor(Math.random() * 6)],
  price: (10 + Math.floor(Math.random() * 990)) * 1000, stock: Math.random() < 0.3 ? 0 : 1 + Math.floor(Math.random() * 50) });
db.products.insertMany(docs);
'''
CHK1 = mq(IS_VIEW + r'''
const expect = () => {
  const xs = db.products.find({ stock: { $gt: 0 } }).toArray();
  const cnt = f => { const m = {}; xs.forEach(x => m[x[f]] = (m[x[f]] || 0) + 1); return Object.entries(m).sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1)); };
  return JSON.stringify({ c: cnt('category'), b: cnt('brand').slice(0, 3), s: [xs.length, Math.min(...xs.map(x => x.price)), Math.max(...xs.map(x => x.price))] });
};
const got = () => {
  const d = db.product_summary.find().toArray();
  if (d.length !== 1) return 'len' + d.length;
  const x = d[0], s = (x.stats || [])[0] || {};
  return JSON.stringify({ c: (x.byCategory || []).map(y => [y._id, y.n]), b: (x.topBrands || []).map(y => [y._id, y.n]), s: [s.n, s.minPrice, s.maxPrice] });
};
let ok = isView('product_summary') && got() === expect();
const g1 = got();
db.products.insertOne({ _id: 99999, category: 'watch', brand: 'zz', price: 1, stock: 3 });
ok = ok && got() === expect() && got() !== g1;
db.products.deleteOne({ _id: 99999 });
print(ok ? 'OK' : 'NG ' + got().slice(0, 200));
''')
b.nt('검색 화면 요약 셋을 한 번에($facet)',
     MONGO_NOTE + '\n\n상품 목록 옆에 붙는 요약 셋을 쿼리 세 번이 아니라 **한 번**으로 만들려고 합니다. `products`(`{_id, category, brand, price, stock}`)에서 **재고가 있는(stock > 0)** 상품만 대상으로 하는 뷰 `product_summary` 를 만드세요. 뷰는 문서 하나를 냅니다.\n'
     '```\n{ byCategory: [ {_id: 분류, n: 개수}, ... ],      // 모든 분류, 개수 많은 순(같으면 _id 순)\n'
     '  topBrands:  [ {_id: 브랜드, n: 개수}, ... ],    // 개수 많은 순(같으면 _id 순) 3개\n'
     '  stats:      [ {_id: null, n: 개수, minPrice: 최저가, maxPrice: 최고가} ] }\n```\n'
     '채점은 상품을 하나 더 넣어 뷰가 따라오는지도 봅니다.',
     '`db.createView("product_summary", "products", [ {$match: ...}, {$facet: {byCategory: [...], topBrands: [...], stats: [...]}} ])`. 갈래마다 `$group`·`$sort`·`$limit` 을 씁니다.',
     "mongosh --quiet lab --eval 'db.createView(\"product_summary\", \"products\", [\n  {$match: {stock: {$gt: 0}}},\n  {$facet: {\n"
     '    byCategory: [{$group: {_id: "$category", n: {$sum: 1}}}, {$sort: {n: -1, _id: 1}}],\n'
     '    topBrands:  [{$group: {_id: "$brand", n: {$sum: 1}}}, {$sort: {n: -1, _id: 1}}, {$limit: 3}],\n'
     '    stats:      [{$group: {_id: null, n: {$sum: 1}, minPrice: {$min: "$price"}, maxPrice: {$max: "$price"}}}]\n'
     "  }}\n]); printjson(db.product_summary.findOne())'\n\n"
     '# $facet 은 같은 입력을 갈래마다 나눠 한 번 읽고 여러 요약을 낸다. 갈래 안에서는 인덱스를 못 쓰니 좁히는 $match 를 앞에 두고, 결과 문서 하나가 16MB 를 넘지 않게 갈래마다 $limit 을 둔다',
     mongo_setup(JS1),
     [chk('재고 있는 상품의 분류별 개수·브랜드 상위 3·가격 통계를 내는 뷰이고 원본을 따라온다', CHK1 + ' | grep -qx OK')])

# ---- 실습 2: 파이프라인 $lookup
JS2 = r'''
const skus = Array.from({ length: 30 }, (_, i) => 'K' + (i + 1));
const t0 = Date.UTC(2026, 0, 1), day = 86400000;
const hist = [];
for (const s of skus) { let t = t0; hist.push({ sku: s, price: (5 + Math.floor(Math.random() * 50)) * 100, from: new Date(t) });
  for (let k = 0; k < 4; k++) { t += (5 + Math.floor(Math.random() * 60)) * day; hist.push({ sku: s, price: (5 + Math.floor(Math.random() * 50)) * 100, from: new Date(t) }); } }
db.price_history.insertMany(hist);
const os = [];
for (let i = 1; i <= 2000; i++) os.push({ _id: i, sku: skus[Math.floor(Math.random() * 30)], qty: 1 + Math.floor(Math.random() * 5), at: new Date(t0 + Math.floor(Math.random() * 300) * day + 3600000) });
db.orders.insertMany(os);
'''
CHK2 = mq(IS_VIEW + r'''
const expect = () => {
  const h = {}; db.price_history.find().sort({ from: 1 }).forEach(x => (h[x.sku] = h[x.sku] || []).push(x));
  return db.orders.find().sort({ _id: 1 }).toArray().map(o => { const p = h[o.sku].filter(x => x.from <= o.at).pop(); return [o._id, o.sku, o.qty, p.price, o.qty * p.price].join(':'); }).join(',');
};
const got = () => db.order_lines.find().sort({ _id: 1 }).toArray().map(d => [d._id, d.sku, d.qty, d.price, d.amount].join(':')).join(',');
let ok = isView('order_lines') && got() === expect();
const o = db.orders.findOne({ _id: 7 });
const r = db.price_history.insertOne({ sku: o.sku, price: 1, from: new Date(o.at.getTime() - 1000) });
const line = db.order_lines.findOne({ _id: 7 }) || {};
ok = ok && line.price === 1 && line.amount === o.qty && got() === expect();
db.price_history.deleteOne({ _id: r.insertedId });
print(ok ? 'OK' : 'NG ' + JSON.stringify(line));
''')
b.nt('주문 시각에 맞는 가격 붙이기($lookup 파이프라인)',
     MONGO_NOTE + '\n\n`price_history`(`{sku, price, from}`)는 상품 가격이 `from` 시각부터 바뀐 이력입니다(다음 이력 전까지 그 가격). `orders` 는 `{_id, sku, qty, at}` 입니다.\n\n'
     '주문마다 **주문 시각(`at`) 에 유효했던 가격**, 곧 `from <= at` 인 이력 가운데 가장 늦은 것의 가격을 붙인 뷰 `order_lines` 를 만드세요. 문서 모양:\n'
     '```\n{ _id: 주문 _id, sku, qty, price: 그때 가격, amount: qty × price }\n```\n'
     '채점은 이력을 하나 더 넣어 뷰가 바로 따라오는지도 봅니다.',
     '`$lookup` 에 `let: {s: "$sku", t: "$at"}` 과 `pipeline` 을 주고, 안쪽에서 `$match: {$expr: {$and: [{$eq: ["$sku", "$$s"]}, {$lte: ["$from", "$$t"]}]}}` → `$sort` → `$limit: 1` 을 합니다. 붙은 배열에서 값을 꺼내는 데는 `$first` 가 편합니다.',
     "mongosh --quiet lab --eval 'db.createView(\"order_lines\", \"orders\", [\n"
     '  {$lookup: {from: "price_history", let: {s: "$sku", t: "$at"}, as: "p", pipeline: [\n'
     '    {$match: {$expr: {$and: [{$eq: ["$sku", "$$s"]}, {$lte: ["$from", "$$t"]}]}}}, {$sort: {from: -1}}, {$limit: 1}]}},\n'
     '  {$project: {sku: 1, qty: 1, price: {$first: "$p.price"}}},\n'
     '  {$set: {amount: {$multiply: ["$qty", "$price"]}}}\n'
     "]); printjson(db.order_lines.findOne())'\n\n"
     '# 같음이 아닌 조건(범위·최근 하나)으로 잇는 $lookup 은 주문마다 안쪽 파이프라인을 돈다. price_history 에 {sku: 1, from: -1} 인덱스를 두면 안쪽 $match·$sort 가 빨라진다',
     mongo_setup(JS2),
     [chk('주문마다 그때 가격과 금액이 맞고 이력을 더하면 뷰가 따라온다', CHK2 + ' | grep -qx OK')])

# ---- 실습 3: $rank
JS3 = r'''
const regions = ['seoul', 'busan', 'daegu', 'jeju'];
const docs = [];
for (let i = 1; i <= 2500; i++) docs.push({ region: regions[Math.floor(Math.random() * 4)], seller: 'p' + Math.floor(Math.random() * 12), amount: (1 + Math.floor(Math.random() * 5)) * 1000 });
db.sales.insertMany(docs);
// 지역마다 동점이 하나쯤 생기게: 한 지역에서 3위 판매자의 합계를 2위와 같게 맞춘다
const r = regions[Math.floor(Math.random() * 4)];
const t = db.sales.aggregate([{ $match: { region: r } }, { $group: { _id: '$seller', s: { $sum: '$amount' } } }, { $sort: { s: -1 } }, { $limit: 3 }]).toArray();
if (t.length === 3 && t[1].s > t[2].s) db.sales.insertOne({ region: r, seller: t[2]._id, amount: t[1].s - t[2].s });
'''
CHK3 = mq(IS_VIEW + r'''
const expect = () => {
  const m = {}; db.sales.find().forEach(x => { const k = x.region + '|' + x.seller; m[k] = (m[k] || 0) + x.amount; });
  const by = {}; Object.entries(m).forEach(([k, v]) => { const [r, s] = k.split('|'); (by[r] = by[r] || []).push([s, v]); });
  const out = [];
  Object.keys(by).sort().forEach(r => { const xs = by[r].sort((a, b) => b[1] - a[1]); xs.forEach(([s, v]) => { const rank = 1 + xs.filter(y => y[1] > v).length; if (rank <= 3) out.push([r, s, v, rank].join(':')); }); });
  return out.sort().join(',');
};
const got = () => db.region_rank.find().toArray().map(d => [d.region, d.seller, d.total, d.rank].join(':')).sort().join(',');
let ok = isView('region_rank') && got() === expect();
const r = db.sales.insertOne({ region: 'jeju', seller: 'newcomer', amount: 10000000 });
ok = ok && got() === expect() && db.region_rank.countDocuments({ seller: 'newcomer', rank: 1 }) === 1;
db.sales.deleteOne({ _id: r.insertedId });
print(ok ? 'OK' : 'NG ' + got().slice(0, 200));
''')
b.nt('지역별 판매 순위 3위까지, 동점 포함($rank)',
     MONGO_NOTE + '\n\n`sales`(`{region, seller, amount}`)는 판매 기록입니다. 지역마다 판매자별 합계로 순위를 매겨 **3위 안**(동점 포함)인 판매자를 보여 주는 뷰 `region_rank` 를 만드세요. 문서 모양:\n'
     '```\n{ region, seller, total: 그 지역에서 그 판매자의 합계, rank: 순위 }\n```\n'
     '순위는 합계가 큰 순이고, 합계가 같으면 같은 순위, 그다음 순위는 동점 수만큼 건너뜁니다(1, 2, 2, 4). 그래서 한 지역에서 3명보다 많이 나올 수 있습니다.',
     '먼저 `$group` 으로 (지역, 판매자) 합계를 내고, `$setWindowFields` 로 지역(partitionBy)마다 합계 순(sortBy) 순위를 매긴 뒤 `$match` 로 거릅니다. 동점 규칙에 맞는 연산자는 객관식 3 을 보세요.',
     "mongosh --quiet lab --eval 'db.createView(\"region_rank\", \"sales\", [\n"
     '  {$group: {_id: {region: "$region", seller: "$seller"}, total: {$sum: "$amount"}}},\n'
     '  {$project: {_id: 0, region: "$_id.region", seller: "$_id.seller", total: 1}},\n'
     '  {$setWindowFields: {partitionBy: "$region", sortBy: {total: -1}, output: {rank: {$rank: {}}}}},\n'
     '  {$match: {rank: {$lte: 3}}}\n'
     "]); db.region_rank.find().sort({region: 1, rank: 1}).forEach(d => print(d.region, d.rank, d.seller, d.total))'\n\n"
     '# 순위 거르기는 창 계산 뒤에 해야 한다($match 를 앞에 두면 순위를 매길 대상이 줄어든다). 순위표·"상위 N%"·전 기간 대비 같은 계산을 $setWindowFields 하나로 한다',
     mongo_setup(JS3),
     [chk('지역별 3위 안 판매자와 합계·동순위가 맞고 원본을 따라온다', CHK3 + ' | grep -qx OK')])

# ---- 실습 4: $topN
JS4 = r'''
const cats = ['phone', 'laptop', 'audio', 'camera', 'watch', 'tv'];
const docs = [];
for (let i = 1; i <= 2000; i++) docs.push({ _id: i, category: cats[Math.floor(Math.random() * 6)], name: 'n' + String(Math.floor(Math.random() * 100000)).padStart(5, '0') + '-' + i, price: (1 + Math.floor(Math.random() * 300)) * 1000 });
// 분류마다 1위 가격과 같은 가격의 상품을 하나 더 넣어 동점을 만든다(두 번째 정렬 기준이 필요하다)
for (const c of cats) { const top = db.products.find({ category: c }).sort({ price: -1 }).limit(1).toArray()[0] || docs.filter(d => d.category === c).sort((a, b) => b.price - a.price)[0];
  docs.push({ _id: 5000 + cats.indexOf(c), category: c, name: 'a-tie-' + c, price: top.price }); }
db.products.insertMany(docs);
'''
CHK4 = mq(IS_VIEW + r'''
const expect = () => {
  const by = {}; db.products.find().forEach(p => (by[p.category] = by[p.category] || []).push(p));
  return Object.keys(by).sort().map(c => c + '=' + by[c].sort((a, b) => b.price - a.price || (a.name < b.name ? -1 : a.name > b.name ? 1 : 0)).slice(0, 2).map(p => p.name + '/' + p.price).join(';')).join(',');
};
const got = () => db.top2_by_category.find().sort({ _id: 1 }).toArray().map(d => d._id + '=' + (d.top || []).map(p => p.name + '/' + p.price).join(';')).join(',');
let ok = isView('top2_by_category') && got() === expect();
db.products.insertOne({ _id: 99999, category: 'tv', name: 'aaa-probe', price: 99999999 });
ok = ok && got() === expect();
db.products.deleteOne({ _id: 99999 });
print(ok ? 'OK' : 'NG ' + got().slice(0, 200));
''')
b.nt('분류마다 가장 비싼 상품 둘($topN)',
     MONGO_NOTE + '\n\n`products`(`{_id, category, name, price}`)로 분류마다 **가장 비싼 상품 2개**를 보여 주는 뷰 `top2_by_category` 를 만드세요. 가격이 같으면 **name 이 사전순으로 앞선 것**을 먼저 둡니다. 문서 모양:\n'
     '```\n{ _id: 분류, top: [ {name, price}, {name, price} ] }   // 비싼 순\n```\n'
     '분류마다 1위와 가격이 같은 상품이 있으니 두 번째 정렬 기준을 꼭 넣으세요.',
     '`$group` 안에서 정렬 기준으로 앞의 n 개를 모으는 누산기(빈칸 문제)를 씁니다. `output` 에 `{name: "$name", price: "$price"}` 처럼 문서를 줄 수 있습니다.',
     "mongosh --quiet lab --eval 'db.createView(\"top2_by_category\", \"products\", [\n"
     '  {$group: {_id: "$category", top: {$topN: {n: 2, sortBy: {price: -1, name: 1}, output: {name: "$name", price: "$price"}}}}}\n'
     "]); db.top2_by_category.find().sort({_id: 1}).forEach(d => printjson(d))'\n\n"
     '# $topN 은 그룹마다 전체를 정렬해 배열에 모으지 않고 n 개만 유지해 메모리를 적게 쓴다. $sort + $push + $slice 로도 되지만 그룹 안 문서를 모두 배열에 담는다',
     mongo_setup(JS4),
     [chk('분류마다 가격 순(같으면 이름 순) 상위 2개가 맞고 원본을 따라온다', CHK4 + ' | grep -qx OK')])

if __name__ == '__main__':
    preview(b)
