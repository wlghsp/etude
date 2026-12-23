import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, MONGO_NOTE, put, mongo_setup, mq
# 세트 1693: NoSQL·시계열 단원 189(MongoDB 집계 파이프라인) 첫 세트. 객관식 2 + 빈칸 1 + 순서 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md (2026-12-17 Jiho "진행").
# 샌드박스 linux-nosql: mongo-lab-start(단일 서버). 데이터는 setup 의 mongosh 가 Math.random 으로 만들고, 기대값도 setup 이 다른 방법(JS 반복문)으로 계산해 /var/tmp/.lab_ans 에 둔다.
# 실제로 확인한 것(8.0): $dateToString 에 timezone: 'Asia/Seoul' 을 주면 한국 날짜로 묶인다(기본은 UTC). $unwind 는 빈 배열 문서를 없앤다.
# 겹침: 1691(조회·수정), 1692(인덱스)와 달리 여기서는 집계 단계만 다룬다.

DOCS = [{"title": "MongoDB 매뉴얼: Aggregation Pipeline", "url": "https://www.mongodb.com/docs/manual/core/aggregation-pipeline/"},
        {"title": "MongoDB 매뉴얼: $lookup", "url": "https://www.mongodb.com/docs/manual/reference/operator/aggregation/lookup/"},
        {"title": "MongoDB 매뉴얼: $dateToString", "url": "https://www.mongodb.com/docs/manual/reference/operator/aggregation/dateToString/"}]

DATA = r'''
const pick = a => a[Math.floor(Math.random() * a.length)];
const fs = require('fs');
const skus = { A1: 1200, A2: 3500, B1: 800, B2: 15000, C1: 4300, C2: 990, D1: 25000 };
const cities = ['Seoul', 'Busan', 'Daejeon', 'Gwangju'];
const custs = [];
for (let i = 1; i <= 80; i++) custs.push({ _id: 'c' + String(i).padStart(3, '0'), city: pick(cities), tier: pick(['gold', 'silver', 'silver', 'basic', 'basic']) });
db.customers.insertMany(custs);
const orders = [];
const base = Date.UTC(2026, 10, 1);
for (let i = 1; i <= 1500; i++) {
  const n = Math.floor(Math.random() * 4); const items = []; const used = new Set();
  while (items.length < n) { const s = pick(Object.keys(skus)); if (used.has(s)) continue; used.add(s); items.push({ sku: s, qty: 1 + Math.floor(Math.random() * 4), price: skus[s] }); }
  orders.push({ _id: i, customer: pick(custs)._id, status: pick(['paid', 'paid', 'paid', 'cancelled']), created: new Date(base + Math.floor(Math.random() * 30 * 86400000)), items });
}
db.orders.insertMany(orders);
const total = o => o.items.reduce((s, it) => s + it.qty * it.price, 0);
'''

b = SetBuilder(1693, 'MongoDB 집계 1: 집계 파이프라인, 배열 펼치기, 컬렉션 잇기, 한국 날짜로 묶기',
               '여러 단계를 차례로 거치는 MongoDB 집계 파이프라인으로 보고서 숫자를 만듭니다. 고객별 합계와 순위를 내고, 주문 안의 품목 배열을 펼쳐 상품별 매출을 내고, '
               '다른 컬렉션을 이어 등급별로 묶고, UTC 로 저장된 시각을 한국 날짜로 묶습니다.',
               'linux-nosql', 'NoSQL·시계열', 189, 40, '🧮', DOCS, 1693)
b.use_case = 'MongoDB 에 쌓인 주문·로그로 일별·상품별·고객별 보고서 숫자를 집계 파이프라인 하나로 뽑을 수 있어요.'

b.choice('$match 를 앞에 두는 이유',
         '주문 100만 건에서 11월 결제 완료 주문만 고객별로 합계를 냅니다. `$match` 를 `$group` 보다 **앞에** 두는 것이 좋은 이유는?',
         '각 단계는 앞 단계가 넘긴 문서만 받습니다. 인덱스는 컬렉션에서 처음 읽을 때만 쓸 수 있습니다.',
         ['처리할 문서를 일찍 줄이고 인덱스도 쓸 수 있다', '$group 뒤에 두면 문법 오류로 실행되지 않는다', '$match 는 맨 앞에서만 비교 연산자를 쓸 수 있다', '결과 순서가 날짜순으로 저절로 맞춰진다'], 0,
         '파이프라인 맨 앞의 `$match`(와 `$sort`)는 인덱스를 쓸 수 있고, 뒤 단계로 넘어가는 문서 수를 줄여 메모리와 시간을 아낍니다. '
         '`$group` 뒤의 `$match` 도 문법상 되지만, 그때는 묶인 결과(예: 합계가 얼마 이상)를 거르는 데 씁니다(SQL 의 HAVING).')
b.choice('$unwind 로 빠지는 문서',
         '`items` 배열을 `$unwind` 로 펼친 뒤 주문 수를 세었더니 전체 주문 수보다 적게 나왔습니다(품목이 여러 개인 주문은 여러 번 세지 않게 했음). 이유로 맞는 것은?',
         '배열이 비어 있는 주문을 펼치면 몇 개의 문서가 나올지 생각해 보세요.',
         ['빈 배열이나 필드가 없는 주문은 결과에서 빠진다', '$unwind 는 처음 100개 원소만 펼친다', '같은 품목이 겹치는 주문은 하나로 합쳐진다', '$unwind 는 취소된 주문을 저절로 거른다'], 0,
         '`$unwind` 는 배열 원소마다 문서를 하나씩 만듭니다. 원소가 없으면 만들 문서도 없어 그 주문이 사라집니다. '
         '남기려면 `{$unwind: {path: "$items", preserveNullAndEmptyArrays: true}}` 를 씁니다.')
b.order('파이프라인 단계 놓기',
        '"11월 결제 완료 주문에서 고객별 합계를 내고, 합계가 큰 순서로 상위 5명만" 보는 집계입니다. 단계를 실행 순서대로 놓으세요.',
        '거르기 → 묶기 → 정렬 → 자르기 순서로 생각해 보세요.',
        ["{$sort: {total: -1}}", "{$match: {status: 'paid', created: {$gte: 11월1일, $lt: 12월1일}}}", "{$limit: 5}", "{$group: {_id: '$customer', total: {$sum: '$amount'}}}"], [1, 3, 0, 2],
        '먼저 `$match` 로 대상 문서를 줄이고(인덱스 사용), `$group` 으로 고객별 합계를 낸 뒤, `$sort` 로 합계순 정렬, `$limit` 으로 상위 5명을 남깁니다. '
        '`$sort` 바로 뒤의 `$limit` 은 서버가 상위 5개만 유지하며 정렬하도록 합쳐 처리합니다.')
b.fill('합계와 개수 묶기',
       '고객별 주문 수와 금액 합계를 냅니다. 빈칸을 채우세요.',
       '묶는 단계 이름과, 그 안에서 값을 더하는 누산기입니다.',
       "db.orders.aggregate([\n  { {0}: { _id: '$customer', n: { $sum: 1 }, total: { {1}: '$amount' } } }\n])",
       ['$group', '$sum', '$bucket', '$add', '$project', '$count'], [0, 1],
       '`$group` 은 `_id` 식이 같은 문서를 한 문서로 묶고, 그 안의 누산기(`$sum`·`$avg`·`$max`·`$push` 등)로 값을 모읍니다. `$sum: 1` 은 개수, `$sum: \'$amount\'` 는 합계입니다. '
       '`$add` 는 한 문서 안의 값끼리 더하는 식이라 묶은 문서들을 더하지 못합니다.')

# ---- 실습 1: 고객별 합계 상위 3
JS1 = DATA + r'''
const m = {};
for (const o of orders) if (o.status === 'paid') m[o.customer] = (m[o.customer] || 0) + total(o);
const top = Object.entries(m).sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1)).slice(0, 3);
fs.writeFileSync('/var/tmp/.lab_ans', top.map(([c, t]) => c + ' ' + t).join('\n') + '\n');
'''
b.nt('결제 금액이 가장 큰 고객 3명',
     MONGO_NOTE + '\n\n`orders` 의 주문은 이렇게 생겼습니다(금액 필드는 없고 품목마다 수량·단가가 있음):\n'
     '```\n{ _id: 5, customer: "c017", status: "paid", created: ISODate("2026-11-03T..."), items: [ { sku: "A2", qty: 2, price: 3500 }, ... ] }\n```\n'
     '`status` 가 `paid` 인 주문만 보고, 고객별 결제 금액(품목마다 qty × price 의 합) 합계가 큰 고객 3명을 `/srv/lab/top.txt` 에 `고객 합계` 로 한 줄씩 적으세요(큰 순서, 합계가 같으면 고객 이름순).',
     '주문 하나의 금액은 `$sum` 에 배열 식을 주거나(`$map`·`$multiply`), `$unwind` 로 품목을 펼친 뒤 더할 수 있습니다. 결과는 `.forEach(d => print(d._id, d.total))` 로 찍으면 됩니다.',
     "mongosh --quiet lab --eval 'db.orders.aggregate([\n"
     "  {$match: {status: \"paid\"}},\n"
     "  {$unwind: \"$items\"},\n"
     "  {$group: {_id: \"$customer\", total: {$sum: {$multiply: [\"$items.qty\", \"$items.price\"]}}}},\n"
     "  {$sort: {total: -1, _id: 1}}, {$limit: 3}\n"
     "]).forEach(d => print(d._id, d.total))' > /srv/lab/top.txt\ncat /srv/lab/top.txt\n\n"
     '# $unwind 로 빈 품목 주문이 빠지지만 금액이 0 이라 합계에는 영향이 없다. 정렬 키에 _id 를 넣어 같은 합계의 순서를 정한다',
     mongo_setup(JS1),
     [chk('상위 3명과 합계가 맞다', '[ "$(awk \'NF{print $1, $2}\' /srv/lab/top.txt 2>/dev/null)" = "$(cat /var/tmp/.lab_ans)" ]')])

# ---- 실습 2: 품목을 펼쳐 상품별 판매 수량·매출
JS2 = DATA + r'''
const m = {};
for (const o of orders) if (o.status === 'paid') for (const it of o.items) { m[it.sku] = m[it.sku] || [0, 0]; m[it.sku][0] += it.qty; m[it.sku][1] += it.qty * it.price; }
const rows = Object.entries(m).sort((a, b) => b[1][1] - a[1][1]);
fs.writeFileSync('/var/tmp/.lab_ans', rows.map(([s, v]) => s + ' ' + v[0] + ' ' + v[1]).join('\n') + '\n');
'''
b.nt('상품별 판매 수량과 매출',
     MONGO_NOTE + '\n\n`orders`(실습 1 과 같은 모양)의 결제 완료(`paid`) 주문에서 **상품(sku)별** 판매 수량 합계와 매출(qty × price 합계)을 구해, '
     '`/srv/lab/sku.txt` 에 `sku 수량 매출` 로 한 줄씩, **매출이 큰 순서**로 모든 상품을 적으세요.',
     '주문 하나에 품목이 여러 개라 먼저 배열을 품목 하나당 문서 하나로 펼쳐야 sku 로 묶을 수 있습니다.',
     "mongosh --quiet lab --eval 'db.orders.aggregate([\n"
     "  {$match: {status: \"paid\"}},\n  {$unwind: \"$items\"},\n"
     "  {$group: {_id: \"$items.sku\", qty: {$sum: \"$items.qty\"}, revenue: {$sum: {$multiply: [\"$items.qty\", \"$items.price\"]}}}},\n"
     "  {$sort: {revenue: -1}}\n]).forEach(d => print(d._id, d.qty, d.revenue))' > /srv/lab/sku.txt\ncat /srv/lab/sku.txt\n\n"
     '# $unwind 뒤에는 "items" 가 배열이 아니라 원소 하나(문서)라서 $items.sku 로 묶을 수 있다',
     mongo_setup(JS2),
     [chk('상품별 수량·매출이 매출순으로 맞다', '[ "$(awk \'NF{print $1, $2, $3}\' /srv/lab/sku.txt 2>/dev/null)" = "$(cat /var/tmp/.lab_ans)" ]')])

# ---- 실습 3: $lookup 으로 고객 등급을 이어 묶기
JS3 = DATA + r'''
const tier = {}; for (const c of custs) tier[c._id] = c.tier;
const m = {};
for (const o of orders) if (o.status === 'paid') { const t = tier[o.customer]; m[t] = m[t] || [0, 0]; m[t][0] += 1; m[t][1] += total(o); }
const rows = Object.entries(m).sort((a, b) => (a[0] < b[0] ? -1 : 1));
fs.writeFileSync('/var/tmp/.lab_ans', rows.map(([t, v]) => t + ' ' + v[0] + ' ' + Math.round(v[1] / v[0])).join('\n') + '\n');
'''
b.nt('고객 등급별 주문 수와 평균 주문 금액',
     MONGO_NOTE + '\n\n고객 등급은 주문이 아니라 `customers` 컬렉션에 있습니다(`{_id: "c017", city: "Busan", tier: "gold"}`). 주문의 `customer` 가 고객의 `_id` 입니다.\n\n'
     '결제 완료(`paid`) 주문을 고객 **등급(tier)별**로 묶어 주문 수와 **평균 주문 금액**(주문 하나의 금액 = 품목 qty × price 합, 평균은 .5 를 올리는 반올림으로 정수)을 구해, '
     '`/srv/lab/tier.txt` 에 `등급 주문수 평균금액` 으로 등급 이름순으로 적으세요.',
     '`$lookup` 으로 고객 문서를 붙이면 배열로 붙습니다(`$unwind` 나 `$first` 로 하나를 꺼내세요). 주문 금액은 `$sum` 에 `$map` 결과를 주면 한 주문 안에서 계산됩니다. 반올림은 결과를 찍을 때 JS 의 `Math.round` 로 하세요(MongoDB `$round` 는 .5 를 짝수 쪽으로 보냅니다).',
     "mongosh --quiet lab --eval 'db.orders.aggregate([\n"
     "  {$match: {status: \"paid\"}},\n"
     "  {$set: {amount: {$sum: {$map: {input: \"$items\", in: {$multiply: [\"$$this.qty\", \"$$this.price\"]}}}}}},\n"
     "  {$lookup: {from: \"customers\", localField: \"customer\", foreignField: \"_id\", as: \"c\"}},\n"
     "  {$unwind: \"$c\"},\n"
     "  {$group: {_id: \"$c.tier\", n: {$sum: 1}, avg: {$avg: \"$amount\"}}},\n"
     "  {$sort: {_id: 1}}\n]).forEach(d => print(d._id, d.n, Math.round(d.avg)))' > /srv/lab/tier.txt\ncat /srv/lab/tier.txt\n\n"
     '# 품목을 $unwind 해서 평균을 내면 "품목 평균" 이 되어 주문 평균과 달라진다. 주문 금액을 먼저 계산하고 묶는다',
     mongo_setup(JS3),
     [chk('등급별 주문 수와 평균 금액이 맞다', '[ "$(awk \'NF{print $1, $2, $3}\' /srv/lab/tier.txt 2>/dev/null)" = "$(cat /var/tmp/.lab_ans)" ]')])

# ---- 실습 4: 한국 날짜로 일별 주문 수
JS4 = DATA + r'''
const d0 = 3 + Math.floor(Math.random() * 20);
const days = [];
for (let k = 0; k < 5; k++) days.push(`2026-11-${String(d0 + k).padStart(2, '0')}`);
fs.writeFileSync('/srv/lab/days.txt', days[0] + ' ~ ' + days[4] + '\n');
const kst = d => new Date(d.getTime() + 9 * 3600000).toISOString().slice(0, 10);
const m = {}; for (const d of days) m[d] = 0;
for (const o of orders) { const k = kst(o.created); if (k in m) m[k]++; }
fs.writeFileSync('/var/tmp/.lab_ans', days.map(d => d + ' ' + m[d]).join('\n') + '\n');
'''
b.nt('한국 날짜 기준 일별 주문 수',
     MONGO_NOTE + '\n\n`orders` 의 `created` 는 UTC 로 저장된 시각입니다. 운영팀은 **한국 시간(Asia/Seoul) 날짜**로 하루를 셉니다(한국 날짜 11월 5일 = UTC 11월 4일 15:00 ~ 11월 5일 15:00).\n\n'
     '`/srv/lab/days.txt` 의 5일 동안 한국 날짜별 주문 수(상태 상관없이 모두)를 `/srv/lab/daily.txt` 에 `YYYY-MM-DD 주문수` 로 날짜순으로 적으세요.',
     '`$dateToString` 에는 `timezone` 옵션이 있습니다. 시간대 없이 묶으면 UTC 날짜로 묶여 아침 9시 전 주문이 전날로 갑니다.',
     "F=$(cut -d' ' -f1 /srv/lab/days.txt); T=$(cut -d' ' -f3 /srv/lab/days.txt)\n"
     "mongosh --quiet lab --eval \"db.orders.aggregate([\n"
     "  {\\$group: {_id: {\\$dateToString: {date: '\\$created', format: '%Y-%m-%d', timezone: 'Asia/Seoul'}}, n: {\\$sum: 1}}},\n"
     "  {\\$match: {_id: {\\$gte: '$F', \\$lte: '$T'}}},\n  {\\$sort: {_id: 1}}\n]).forEach(d => print(d._id, d.n))\" > /srv/lab/daily.txt\ncat /srv/lab/daily.txt\n\n"
     '# 데이터가 많으면 created 범위를 UTC 로 바꿔 $match 를 맨 앞에 두는 편이 낫다(인덱스 사용). 여기서는 문자열 날짜로 거른다',
     mongo_setup(JS4),
     [chk('한국 날짜별 주문 수가 맞다', '[ "$(awk \'NF{print $1, $2}\' /srv/lab/daily.txt 2>/dev/null)" = "$(cat /var/tmp/.lab_ans)" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    8: EX + '''cat /srv/lab/days.txt

# created 를 한국 날짜 문자열로 바꿔 날짜별로 센 뒤, 그 5일만 남긴다
mongosh --quiet lab --eval 'db.orders.aggregate([
  {$group: {_id: {$dateToString: {date: "$created", format: "%Y-%m-%d", timezone: "Asia/Seoul"}}, n: {$sum: 1}}},
  {$match: {_id: {$gte: "2026-11-19", $lte: "2026-11-23"}}},
  {$sort: {_id: 1}}
]).forEach(d => print(d._id, d.n))' > /srv/lab/daily.txt
cat /srv/lab/daily.txt

# 데이터가 많으면 created 범위를 UTC 로 바꿔 $match 를 맨 앞에 두는 편이 낫다(인덱스 사용). 여기서는 문자열 날짜로 거른다''',
})

if __name__ == '__main__':
    preview(b)
