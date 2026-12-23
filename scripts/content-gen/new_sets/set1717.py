import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, MONGO_NOTE, MONGO_DOCS, put, mongo_setup, mq
# 세트 1717: NoSQL·시계열 단원 189(MongoDB 집계 파이프라인) 네 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-21 Jiho 승인(단원당 2세트 → 4세트 보강).
# 1693·1703·1716 은 $group·$unwind·$lookup·한국 날짜·$bucket·누적 합·$merge·$graphLookup·$facet·$rank·$topN 이었다.
# 여기서는 시간·여러 컬렉션·메모리 한도를 다룬다: $dateTrunc 로 한국 기준 주 단위, $densify·$fill 로 빈 시간 채우기, $unionWith 로 보관 컬렉션과 합치기,
#   메모리 정렬 한도(QueryExceededMemoryLimitNoDiskUseAllowed)와 allowDiskUse·인덱스.
# 요일은 python 달력으로 확인: 2036-01-01 화, 2036-01-06 일, 2036-01-07 월, 2036-01-13 일, 2036-01-14 월.
# 실제로 확인한 것(8.0): $dateTrunc {unit: 'week', timezone: 'Asia/Seoul', startOfWeek: 'monday'} 는 2036-01-01(화) 을 2035-12-30T15:00Z(한국 월요일 0시)로 자른다.
#   $densify(bounds 'partition') 뒤 $fill locf 는 새로 생긴 문서에 앞 값을 채운다. $type 이 'missing' 인지로 채운 문서를 표시할 수 있다.
#   setParameter allowDiskUseByDefault=false·internalQueryMaxBlockingSortMemoryUsageBytes=1MiB 에서 2만 건 $sort 는 위 오류, allowDiskUse:true 면 통과, $sort+$limit 3 은 통과(상위 n 만 유지).

DOCS = MONGO_DOCS + [{"title": "MongoDB 매뉴얼: $dateTrunc", "url": "https://www.mongodb.com/docs/manual/reference/operator/aggregation/dateTrunc/"},
                     {"title": "MongoDB 매뉴얼: $densify", "url": "https://www.mongodb.com/docs/manual/reference/operator/aggregation/densify/"},
                     {"title": "MongoDB 매뉴얼: $fill", "url": "https://www.mongodb.com/docs/manual/reference/operator/aggregation/fill/"},
                     {"title": "MongoDB 매뉴얼: $unionWith", "url": "https://www.mongodb.com/docs/manual/reference/operator/aggregation/unionWith/"}]

IS_VIEW = r'''const isView = n => { const i = db.getCollectionInfos({ name: n })[0]; return !!i && i.type === 'view'; };
'''

b = SetBuilder(1717, 'MongoDB 집계 4: 한국 기준 주 단위, 빈 시간 채우기($densify·$fill), 보관 컬렉션과 합치기($unionWith), 메모리 한도',
               '시간 축 집계에서 자주 만나는 일을 다룹니다. 한국 시각 월요일부터 주 단위로 묶고, 측정이 빠진 시간을 만들어 앞 값으로 채우고, 지난해 보관 컬렉션과 올해 컬렉션을 한 번에 집계하고, '
               '큰 정렬이 메모리 한도에 걸린 보고서를 서버 설정을 바꾸지 않고 고칩니다.',
               'linux-nosql', 'NoSQL·시계열', 189, 47, '🍃', DOCS, 1717)
b.use_case = '주간 매출, 빠짐없는 시간별 그래프, 보관 데이터까지 합친 월별 통계, 메모리 한도에 걸린 배치 보고서를 MongoDB 집계로 바로 고칠 수 있어요.'

b.choice('주 단위로 자를 때',
         '주문 시각(UTC 저장)을 "한국 시각 월요일 0시부터 한 주" 로 묶으려 합니다. 맞는 식은?',
         '날짜를 자르는 기준(시간대)과 주의 시작 요일을 모두 정해야 합니다.',
         ["$dateTrunc: {date: '$at', unit: 'week', timezone: 'Asia/Seoul', startOfWeek: 'monday'}", "$dateTrunc: {date: '$at', unit: 'week', startOfWeek: 'monday'} 로 자르고 결과에 9시간을 더한다", "$week: '$at' 와 $isoWeekYear: '$at' 로 (연도, 주 번호)를 만들어 묶는다", "$dateToString: {format: '%Y-%m-%d', date: '$at', timezone: 'Asia/Seoul'} 로 날짜별로 묶는다"], 0,
         '`$dateTrunc` 는 시간대 기준으로 잘라 그 시각을 UTC 로 돌려주므로, 한국 월요일 0시는 일요일 15:00Z 로 나옵니다. 기본 startOfWeek 는 일요일이고 시간대는 UTC 입니다. '
         'UTC 로 자른 뒤 9시간을 더하면 경계(일요일 15시~24시 주문)가 틀리고, `$week` 는 시간대 없이 UTC 기준·일요일 시작 주 번호라 월요일 시작인 `$isoWeekYear` 와 짝도 맞지 않습니다. `$dateToString` 은 시간대를 줘도 하루 단위로 묶습니다.')
b.choice('$densify 와 $fill',
         '센서가 가끔 측정을 빠뜨려 시간별 그래프에 구멍이 납니다. `$densify` 와 `$fill` 의 역할로 맞는 것은?',
         '하나는 문서를 새로 만들고, 하나는 비어 있는 값을 채웁니다.',
         ['$densify 는 빠진 시각의 문서를 만들고 $fill 은 비어 있는 값을 채운다', '$densify 는 값을 앞뒤로 보간하고 $fill 은 빠진 시각을 만든다', '둘 다 빠진 시각을 만들고 $fill 만 정렬을 하지 않는다', '$densify 는 중복 시각을 지우고 $fill 은 null 을 0 으로 바꾼다'], 0,
         '`$densify` 는 정한 간격(step·unit)으로 비어 있는 시각의 문서를 만들어 끼웁니다(그 문서에는 다른 필드가 없습니다). `$fill` 은 null·없는 필드를 앞 값(locf)·선형 보간(linear)·고정값으로 채웁니다. '
         '센서마다 따로 하려면 둘 다 partitionByFields 를 줍니다.')
b.choice('$unionWith 와 $lookup',
         '올해 주문 `orders` 와 지난해 보관 컬렉션 `orders_2025` 를 함께 월별로 집계하려 합니다. `$unionWith` 가 맞는 이유는?',
         '"옆에 붙이기" 와 "아래로 이어 붙이기" 를 구별하세요.',
         ['두 컬렉션 문서를 한 흐름으로 이어 붙여 함께 처리한다', '두 컬렉션을 _id 로 짝지어 한 문서 안의 배열로 붙인다', '두 컬렉션 가운데 문서가 더 많은 쪽만 골라서 집계한다', '두 컬렉션을 합친 새 컬렉션을 디스크에 새로 만들어 둔다'], 0,
         '`$unionWith` 는 SQL 의 UNION ALL 처럼 다른 컬렉션(그 컬렉션용 파이프라인도 줄 수 있음)의 문서를 흐름 뒤에 이어 붙입니다. 그 뒤의 $group 이 두 컬렉션을 함께 묶습니다. '
         '`$lookup` 은 문서마다 다른 컬렉션의 짝을 배열로 붙이는 "옆에 붙이기" 이고, $unionWith 는 결과를 저장하지 않습니다(저장은 $out·$merge).')
b.fill('보관 컬렉션을 잇고 큰 정렬 허용',
       '지난해 컬렉션을 이어 붙여 집계하고, 정렬이 메모리 한도를 넘으면 디스크 임시 파일을 쓰게 합니다. 빈칸을 채우세요.',
       '첫째는 다른 컬렉션의 문서를 흐름에 이어 붙이는 단계, 둘째는 aggregate 의 옵션 이름입니다.',
       'db.orders.aggregate([\n  { {0}: { coll: "orders_2025" } },\n  { $group: { _id: "$customer", total: { $sum: "$amount" } } },\n  { $sort: { total: -1 } }\n], { {1}: true })',
       ['$unionWith', 'allowDiskUse', '$lookup', 'maxTimeMS', '$merge', 'bypassDocumentValidation'], [0, 1],
       '`$unionWith` 는 다른 컬렉션 문서를 이어 붙입니다. `allowDiskUse: true` 는 $sort·$group 이 메모리 한도(기본 100MB)를 넘을 때 임시 파일을 쓰게 합니다. 6.0 부터는 서버 설정 allowDiskUseByDefault 가 기본으로 켜져 있지만, 꺼 둔 서버에서는 이 옵션이 필요합니다. '
       '`maxTimeMS` 는 실행 시간 제한입니다.')

# ---- 실습 1: $dateTrunc 주 단위
JS1 = r'''
const t0 = Date.UTC(2036, 0, 1), docs = [];
for (let i = 1; i <= 3000; i++) docs.push({ _id: i, at: new Date(t0 + Math.floor(Math.random() * 70 * 86400) * 1000), amount: (1 + Math.floor(Math.random() * 100)) * 100 });
// 주 경계 근처(일요일 14~16시 UTC = 한국 일요일 23시~월요일 1시) 주문을 일부러 섞는다
for (let w = 0; w < 9; w++) for (let k = 0; k < 5; k++) docs.push({ _id: 10000 + w * 10 + k, at: new Date(Date.UTC(2036, 0, 6 + w * 7, 14, 0, 0) + Math.floor(Math.random() * 7200) * 1000), amount: 777 });
db.orders.insertMany(docs);
'''
WEEK_JS = r'''
const monKST = d => { const k = new Date(d.getTime() + 9 * 3600000); const dow = (k.getUTCDay() + 6) % 7; return Date.UTC(k.getUTCFullYear(), k.getUTCMonth(), k.getUTCDate() - dow) - 9 * 3600000; };
const expect = () => { const m = {}; db.orders.find().forEach(o => { const w = monKST(o.at); m[w] = m[w] || [0, 0]; m[w][0]++; m[w][1] += o.amount; });
  return Object.keys(m).map(Number).sort((a, b) => a - b).map(w => [new Date(w).toISOString(), m[w][0], m[w][1]].join(':')).join(','); };
const got = () => db.weekly_sales.find().sort({ _id: 1 }).toArray().map(d => [d._id instanceof Date ? d._id.toISOString() : String(d._id), d.orders, d.revenue].join(':')).join(',');
'''
CHK1 = mq(IS_VIEW + WEEK_JS + r'''
let ok = isView('weekly_sales') && got() === expect();
db.orders.insertOne({ _id: 99999, at: new Date(Date.UTC(2036, 0, 13, 15, 30)), amount: 1 });   // 한국 1/14(월) 0:30, UTC 로는 1/13(일)
ok = ok && got() === expect();
db.orders.deleteOne({ _id: 99999 });
print(ok ? 'OK' : 'NG ' + got().slice(0, 160) + ' | ' + expect().slice(0, 160));
''')
b.nt('한국 시각 월요일부터 주간 매출',
     MONGO_NOTE + '\n\n`orders`(`{_id, at, amount}`, `at` 은 UTC 로 저장)로 주간 매출 뷰 `weekly_sales` 를 만드세요. 한 주는 **한국 시각 월요일 0시**부터입니다. 문서 모양:\n'
     '```\n{ _id: 그 주 월요일 0시(한국)의 시각(Date), orders: 주문 수, revenue: amount 합 }\n```\n'
     '예를 들어 한국 시각 2036년 1월 7일(월) 0시는 `ISODate("2036-01-06T15:00:00Z")` 입니다. 한국 일요일 밤 11시 주문과 월요일 새벽 1시 주문은 다른 주입니다.',
     '날짜를 단위로 잘라 주는 식이 있고, 시간대와 주의 시작 요일을 옵션으로 받습니다(객관식 1).',
     "mongosh --quiet lab --eval 'db.createView(\"weekly_sales\", \"orders\", [\n"
     '  {$group: {_id: {$dateTrunc: {date: "$at", unit: "week", timezone: "Asia/Seoul", startOfWeek: "monday"}}, orders: {$sum: 1}, revenue: {$sum: "$amount"}}},\n'
     '  {$sort: {_id: 1}}\n'
     "]); db.weekly_sales.find().limit(3).forEach(d => printjson(d))'\n\n"
     '# DB 에는 UTC 로 두고, 묶을 때 시간대를 준다. 시간대 없이 자르면 한국 월요일 0~9시 주문이 앞 주로 간다',
     mongo_setup(JS1),
     [chk('한국 월요일 기준 주별 주문 수·매출이 맞고 원본을 따라온다', CHK1 + ' | grep -qx OK')])

# ---- 실습 2: $densify + $fill
JS2 = r'''
const t0 = Date.UTC(2036, 0, 1), H = 3600000, docs = [];
for (const s of ['s1', 's2', 's3']) {
  const start = Math.floor(Math.random() * 5), len = 40 + Math.floor(Math.random() * 20);
  for (let h = start; h < start + len; h++) {
    if (h !== start && h !== start + len - 1 && Math.random() < 0.25) continue;   // 빠진 시각(처음·끝은 남긴다)
    docs.push({ sensor: s, ts: new Date(t0 + h * H), temp: Math.round((10 + Math.random() * 20) * 10) / 10 });
  }
}
db.readings.insertMany(docs);
'''
CHK2 = mq(IS_VIEW + r'''
const H = 3600000;
const expect = () => {
  const by = {}; db.readings.find().sort({ ts: 1 }).forEach(r => (by[r.sensor] = by[r.sensor] || []).push(r));
  const out = [];
  Object.keys(by).sort().forEach(s => { const xs = by[s]; const m = {}; xs.forEach(x => m[x.ts.getTime()] = x.temp);
    let last = null; for (let t = xs[0].ts.getTime(); t <= xs[xs.length - 1].ts.getTime(); t += H) { const has = t in m; if (has) last = m[t]; out.push([s, new Date(t).toISOString(), last, !has].join(':')); } });
  return out.join(',');
};
const got = () => db.hourly_filled.find().toArray().sort((a, b) => a.sensor < b.sensor ? -1 : a.sensor > b.sensor ? 1 : a.ts - b.ts).map(d => [d.sensor, d.ts.toISOString(), d.temp, d.filled].join(':')).join(',');
let ok = isView('hourly_filled') && got() === expect();
const last = db.readings.find({ sensor: 's2' }).sort({ ts: -1 }).limit(1).toArray()[0];
const r = db.readings.insertOne({ sensor: 's2', ts: new Date(last.ts.getTime() + 3 * H), temp: 99.9 });
ok = ok && got() === expect();
db.readings.deleteOne({ _id: r.insertedId });
print(ok ? 'OK' : 'NG ' + got().slice(0, 200));
''')
b.nt('빠진 시간을 만들어 앞 값으로 채우기($densify·$fill)',
     MONGO_NOTE + '\n\n`readings`(`{sensor, ts, temp}`)는 센서 셋이 정시마다 보낸 온도인데, 가끔 빠진 시각이 있어 그래프가 끊깁니다. 뷰 `hourly_filled` 를 만드세요.\n'
     '- 센서마다 **그 센서의 첫 측정부터 마지막 측정까지** 1시간 간격의 모든 시각에 문서가 하나씩 있다.\n'
     '- 빠졌던 시각의 `temp` 는 **바로 앞 시각의 값**으로 채우고, 그런 문서에는 `filled: true`, 원래 있던 문서에는 `filled: false` 를 둔다.\n\n'
     '문서 모양은 `{sensor, ts, temp, filled}` 입니다(다른 필드가 있어도 됩니다). 채점은 측정을 하나 더 넣어 뷰가 따라오는지도 봅니다.',
     '`$densify` 의 `partitionByFields` 와 `range: {step, unit, bounds: "partition"}`, `$fill` 의 `partitionByFields`·`sortBy`·`output: {temp: {method: "locf"}}` 를 보세요. '
     '새로 생긴 문서에는 temp 필드가 아예 없으니, 채우기 **전에** `$type` 이 "missing" 인지로 filled 를 정합니다.',
     "mongosh --quiet lab --eval 'db.createView(\"hourly_filled\", \"readings\", [\n"
     '  {$densify: {field: "ts", partitionByFields: ["sensor"], range: {step: 1, unit: "hour", bounds: "partition"}}},\n'
     '  {$set: {filled: {$eq: [{$type: "$temp"}, "missing"]}}},\n'
     '  {$fill: {partitionByFields: ["sensor"], sortBy: {ts: 1}, output: {temp: {method: "locf"}}}}\n'
     "]); db.hourly_filled.find({filled: true}).limit(3).forEach(d => printjson(d))'\n\n"
     '# bounds "partition" 은 센서마다 자기 처음~끝까지만 만든다("full" 이면 전체 처음~끝). 앞 값 채우기(locf)는 온도처럼 천천히 바뀌는 값에, 선형 보간(linear)은 고르게 변하는 값에 쓴다',
     mongo_setup(JS2),
     [chk('센서마다 빠진 시각이 앞 값으로 채워지고 표시되며 원본을 따라온다', CHK2 + ' | grep -qx OK')])

# ---- 실습 3: $unionWith
JS3 = r'''
const mk = (y, n, off) => Array.from({ length: n }, (_, i) => ({ _id: off + i, at: new Date(Date.UTC(y, Math.floor(Math.random() * 12), 1 + Math.floor(Math.random() * 28), Math.floor(Math.random() * 24))), amount: (1 + Math.floor(Math.random() * 50)) * 1000 }));
db.orders_2025.insertMany(mk(2025, 2500, 1));
db.orders.insertMany(mk(2026, 2500, 100000));
db.orders.insertMany(Array.from({ length: 20 }, (_, i) => ({ _id: 200000 + i, at: new Date(Date.UTC(2026, 0, 1, 0, 30)), amount: 5000, refund: true })));   // 환불은 뺀다
'''
CHK3 = mq(IS_VIEW + r'''
const expect = () => { const m = {};
  [...db.orders_2025.find().toArray(), ...db.orders.find({ refund: { $ne: true } }).toArray()].forEach(o => { const k = o.at.toISOString().slice(0, 7); m[k] = m[k] || [0, 0]; m[k][0]++; m[k][1] += o.amount; });
  return Object.keys(m).sort().map(k => [k, m[k][0], m[k][1]].join(':')).join(','); };
const got = () => db.monthly_all.find().sort({ _id: 1 }).toArray().map(d => [d._id, d.orders, d.revenue].join(':')).join(',');
let ok = isView('monthly_all') && got() === expect();
db.orders_2025.insertOne({ _id: 99999, at: new Date(Date.UTC(2025, 5, 3)), amount: 1 });
ok = ok && got() === expect();
db.orders_2025.deleteOne({ _id: 99999 });
print(ok ? 'OK' : 'NG ' + got().slice(0, 160));
''')
b.nt('지난해 보관 컬렉션과 합친 월별 통계($unionWith)',
     MONGO_NOTE + '\n\n주문은 해마다 보관 컬렉션으로 옮깁니다. 지금은 `orders_2025`(지난해)와 `orders`(올해)가 있고, 둘 다 `{_id, at, amount}` 입니다. 올해 컬렉션에는 `refund: true` 인 환불 주문이 섞여 있어 통계에서 빼야 합니다.\n\n'
     '두 컬렉션을 합쳐 **월별(UTC 기준 `"YYYY-MM"`)** 주문 수와 매출을 내는 뷰 `monthly_all` 을 만드세요. 문서 모양: `{ _id: "2025-03", orders: 주문 수, revenue: amount 합 }`. '
     '채점은 보관 컬렉션에 주문을 하나 더 넣어 뷰가 따라오는지도 봅니다.',
     '`orders` 에서 시작해 환불을 거르고, `$unionWith` 로 `orders_2025` 를 이어 붙인 뒤 묶습니다. 월 문자열은 `$dateToString` 의 `%Y-%m` 입니다.',
     "mongosh --quiet lab --eval 'db.createView(\"monthly_all\", \"orders\", [\n"
     '  {$match: {refund: {$ne: true}}},\n  {$unionWith: {coll: "orders_2025"}},\n'
     '  {$group: {_id: {$dateToString: {format: "%Y-%m", date: "$at"}}, orders: {$sum: 1}, revenue: {$sum: "$amount"}}},\n  {$sort: {_id: 1}}\n'
     "]); db.monthly_all.find().forEach(d => print(d._id, d.orders, d.revenue))'\n\n"
     '# $unionWith 앞의 $match 는 orders 에만 걸린다. 보관 컬렉션에도 조건이 필요하면 {$unionWith: {coll, pipeline: [{$match: ...}]}} 로 그쪽 파이프라인에 따로 준다',
     mongo_setup(JS3),
     [chk('두 해를 합친 월별 주문 수·매출이 맞고(환불 제외) 보관 컬렉션을 따라온다', CHK3 + ' | grep -qx OK')])

# ---- 실습 4: 메모리 한도
REPORT = '''#!/bin/sh
# 사용: sh /srv/lab/report.sh
# 모든 주문을 금액이 큰 순(같으면 _id 순)으로 /srv/lab/report.csv 에 "_id,customer,amount" 로 쓴다.
mongosh --quiet lab --eval '
const rows = db.orders.aggregate([
  {$sort: {amount: -1, _id: 1}},
  {$project: {customer: 1, amount: 1}}
]).toArray().map(d => d._id + "," + d.customer + "," + d.amount);
require("fs").writeFileSync("/srv/lab/report.csv", rows.join("\\n") + "\\n");
print("rows", rows.length);
'
'''
JS4 = r'''
const docs = [];
for (let i = 1; i <= 20000; i++) docs.push({ _id: i, customer: 'c' + Math.floor(Math.random() * 3000), amount: Math.floor(Math.random() * 1000000), memo: 'x'.repeat(80) });
db.orders.insertMany(docs);
db.adminCommand({ setParameter: 1, allowDiskUseByDefault: false, internalQueryMaxBlockingSortMemoryUsageBytes: 1048576 });
'''
CHK4_PARAM = mq(r'''const p = db.adminCommand({ getParameter: 1, allowDiskUseByDefault: 1, internalQueryMaxBlockingSortMemoryUsageBytes: 1 });
print(p.allowDiskUseByDefault === false && Number(p.internalQueryMaxBlockingSortMemoryUsageBytes) === 1048576 ? 'OK' : 'NG');''') + " | grep -qx OK && ! grep -q setParameter /srv/lab/report.sh"
CHK4_RUN = ('rm -f /srv/lab/report.csv; timeout 14 sh /srv/lab/report.sh >/dev/null 2>&1; [ -s /srv/lab/report.csv ] && ' + mq(r'''
const lines = require('fs').readFileSync('/srv/lab/report.csv', 'utf8').trim().split('\n');
const exp = db.orders.find({}, { customer: 1, amount: 1 }).toArray().sort((a, b) => b.amount - a.amount || a._id - b._id);
const ok = lines.length === exp.length && [0, 1, 2, 100, 9999, exp.length - 1].every(i => lines[i] === exp[i]._id + ',' + exp[i].customer + ',' + exp[i].amount);
print(ok ? 'OK' : 'NG ' + lines.length + ' ' + lines[0]);
''') + ' | grep -qx OK')
b.nt('메모리 한도에 걸린 정렬 보고서 고치기',
     MONGO_NOTE + '\n\n밤마다 도는 `sh /srv/lab/report.sh` 가 다음 오류로 실패합니다. 실행해 확인해 보세요.\n'
     '```\nQueryExceededMemoryLimitNoDiskUseAllowed ... Sort exceeded memory limit of 1048576 bytes, but did not opt in to external sorting.\n```\n'
     '이 서버는 운영 정책으로 큰 정렬이 디스크를 쓰는 것을 기본으로 꺼 두었고(`allowDiskUseByDefault: false`), 정렬 메모리 한도도 작게 잡혀 있습니다. **서버 설정은 바꾸지 말고** 보고서가 끝까지 돌게 고치세요(`report.sh` 를 고치거나 인덱스를 더할 수 있습니다). 결과 파일 모양은 그대로여야 합니다.',
     '방법은 두 가지입니다. 이 집계만 디스크 임시 파일을 쓰도록 옵션을 주거나(빈칸 문제), 정렬 순서와 같은 인덱스를 만들어 메모리 정렬 자체를 없애는 것입니다.',
     "sed -i 's/^\\]).toArray()/], {allowDiskUse: true}).toArray()/' /srv/lab/report.sh\n"
     'grep -n allowDiskUse /srv/lab/report.sh\nsh /srv/lab/report.sh && head -3 /srv/lab/report.csv\n\n'
     '# allowDiskUse 는 그 집계만 한도를 넘는 정렬·묶기를 임시 파일로 돌린다. {amount: -1, _id: 1} 인덱스를 만들면 인덱스 순서대로 읽어 메모리 정렬이 아예 없어진다(자주 도는 보고서라면 이쪽이 낫다)',
     mongo_setup(JS4, files={f'{L}/report.sh': REPORT}),
     [chk('서버의 메모리·디스크 설정은 그대로다', CHK4_PARAM),
      chk('보고서가 끝까지 돌고 결과가 금액 순으로 맞다', CHK4_RUN)])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    8: '''# 이 집계만 디스크를 써도 된다고 알린다. aggregate 의 두 번째 인자가 옵션이다
```edit /srv/lab/report.sh
   {$project: {customer: 1, amount: 1}}
-]).toArray().map(d => d._id + "," + d.customer + "," + d.amount);
+], {allowDiskUse: true}).toArray().map(d => d._id + "," + d.customer + "," + d.amount);
```

sh /srv/lab/report.sh
head -3 /srv/lab/report.csv

# allowDiskUse 는 그 집계만 한도를 넘는 정렬·묶기를 임시 파일로 돌린다. {amount: -1, _id: 1} 인덱스를 만들면 인덱스 순서대로 읽어 메모리 정렬이 아예 없어진다(자주 도는 보고서라면 이쪽이 낫다)'''
})

if __name__ == '__main__':
    preview(b)
