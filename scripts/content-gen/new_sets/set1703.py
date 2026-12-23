import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, MONGO_NOTE, MONGO_DOCS, put, mongo_setup, mq
# 세트 1703: NoSQL·시계열 단원 189(MongoDB 집계 파이프라인) 두 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-17 Jiho "계속 진행"(단원마다 두 번째 세트).
# 1693 은 $group·$unwind·$lookup·한국 날짜 묶기였다. 여기서는 $bucket(가격대 분포), $setWindowFields(누적 합), $merge(요약 컬렉션 갱신), $graphLookup(조직도 아래 전부).
# 기대값은 setup 의 mongosh 가 파이프라인을 쓰지 않는 평범한 JS 로 계산해 /var/tmp/.lab_* 에 둔다.

DOCS = MONGO_DOCS + [{"title": "MongoDB 매뉴얼: $bucket", "url": "https://www.mongodb.com/docs/manual/reference/operator/aggregation/bucket/"},
                     {"title": "MongoDB 매뉴얼: $setWindowFields", "url": "https://www.mongodb.com/docs/manual/reference/operator/aggregation/setWindowFields/"},
                     {"title": "MongoDB 매뉴얼: $merge", "url": "https://www.mongodb.com/docs/manual/reference/operator/aggregation/merge/"},
                     {"title": "MongoDB 매뉴얼: $graphLookup", "url": "https://www.mongodb.com/docs/manual/reference/operator/aggregation/graphLookup/"}]


def retry_setup(js, files=None):
    return mongo_setup('', files=files, after=put('/var/tmp/.s.js', js) + '\nfor k in 1 2 3 4 5 6 7 8 9 10; do mongosh --quiet lab --eval "db.dropDatabase()" >/dev/null; '
                       'mongosh --quiet lab /var/tmp/.s.js >/dev/null 2>&1 && break; [ $k -lt 10 ] || exit 1; done\nrm -f /var/tmp/.s.js\n')


SAME = '[ -s /var/tmp/{a} ] && [ "$(tr -d " \\r" < {f} | grep .)" = "$(cat /var/tmp/{a})" ]'

b = SetBuilder(1703, 'MongoDB 집계 2: 가격대 분포, 누적 합, 요약 컬렉션 갱신, 조직도 아래 전부',
               '집계 파이프라인의 고급 단계를 씁니다. 값의 범위로 묶는 $bucket, 문서 순서대로 누적 합을 내는 $setWindowFields, '
               '집계 결과를 요약 컬렉션에 다시 써도 안전하게 넣는 $merge, 자기 자신을 따라가며 조직도·카테고리 트리를 펼치는 $graphLookup 입니다.',
               'linux-nosql', 'NoSQL·시계열', 189, 45, '🧮', DOCS, 1703)
b.use_case = '가격대별 상품 분포, 고객별 누적 결제가 기준을 넘은 날, 매일 갱신하는 매출 요약, 팀장 아래 모든 팀원 같은 리포트를 파이프라인 하나로 만들 수 있어요.'

b.choice('$merge 와 $out',
         '매일 밤 집계 결과를 `daily_sales` 컬렉션에 씁니다. 오늘 날짜 문서만 다시 계산해 넣고, 다른 날 문서는 남겨야 합니다. 알맞은 마지막 단계는?',
         '하나는 컬렉션을 통째로 바꾸고, 하나는 문서 단위로 합칩니다.',
         ['$merge 로 날짜별 문서만 바꿔 넣는다', '$out 으로 컬렉션을 통째로 다시 쓴다', '$group 뒤에 $project 를 붙여 쓴다', '$lookup 으로 기존 문서를 붙여 쓴다'], 0,
         '`$out` 은 대상 컬렉션을 결과로 통째로 바꿔 다른 날 문서가 사라집니다. `$merge` 는 `on` 필드(기본 _id)로 문서를 맞춰 있으면 바꾸고(replace/merge), 없으면 넣어서, '
         '같은 파이프라인을 여러 번 돌려도 결과가 같습니다(증분 갱신).')
b.choice('누적 합의 창',
         '`$setWindowFields: {partitionBy: "$customer", sortBy: {at: 1}, output: {cum: {$sum: "$amount", window: {documents: [X, "current"]}}}}` 에서 고객별 처음부터 지금까지의 누적 합이 되려면 X 는?',
         '창의 시작을 파티션의 맨 앞으로 잡아야 합니다.',
         ['"unbounded" (맨 앞부터)', '-1 (직전 문서 하나부터)', '0 (현재 문서 자리부터)', '"current" (현재 문서부터)'], 0,
         '`documents: ["unbounded", "current"]` 는 파티션 첫 문서부터 현재 문서까지입니다. `[-1, "current"]` 는 직전 문서와 현재 문서 두 개만이라 이동 합이 되고, '
         '`range` 창을 쓰면 문서 수가 아니라 sortBy 값(시각)의 범위로 잡습니다(예: 최근 7일 합).')
b.choice('$graphLookup 이 멈추는 곳',
         '직원 문서 `{_id, manager}` 로 어떤 사람 아래의 모든 부하를 찾습니다. `$graphLookup` 에서 `maxDepth: 0` 을 주면?',
         '깊이는 0 부터 셉니다.',
         ['바로 아래 직속만 찾는다', '부하를 하나도 찾지 않는다', '모든 단계의 부하를 찾는다', '자기 자신만 결과에 넣는다'], 0,
         '`maxDepth` 는 첫 매칭(깊이 0) 다음 몇 단계를 더 따라갈지입니다. 0 이면 startWith 로 바로 맞은 문서(직속)만, 생략하면 끝까지 따라갑니다. '
         '`depthField` 를 주면 각 문서가 몇 단계 아래인지 붙여 줍니다. 결과 배열은 순서가 보장되지 않아 필요하면 다시 정렬합니다.')
b.fill('가격대로 묶기',
       '상품을 가격대 [0, 10000), [10000, 50000), [50000, ∞) 로 묶어 개수를 셉니다. 50000 이상은 "50000+" 로 모읍니다. 빈칸을 채우세요.',
       '경계 목록과, 경계 밖 값을 모을 이름을 정하는 옵션입니다.',
       'db.products.aggregate([{ $bucket: { groupBy: "$price", {0}: [0, 10000, 50000], {1}: "50000+", output: { n: { $sum: 1 } } } }])',
       ['boundaries', 'default', 'buckets', 'else', 'ranges', 'otherwise'], [0, 1],
       '`boundaries` 는 오름차순 경계(아래 포함, 위 제외)이고 마지막 경계 이상이나 첫 경계 미만은 `default` 묶음으로 갑니다. default 가 없는데 범위 밖 값이 있으면 오류가 납니다. '
       '경계를 몰라 개수만 정하고 싶으면 `$bucketAuto`(buckets: N)를 씁니다.')

# ---- 실습 1: $bucket
JS1 = r'''
const docs = [];
for (let i = 1; i <= 400; i++) {
  const r = Math.random();
  const price = r < 0.3 ? 500 + Math.floor(Math.random() * 9500) : r < 0.7 ? 10000 + Math.floor(Math.random() * 20000) : r < 0.95 ? 30000 + Math.floor(Math.random() * 70000) : 100000 + Math.floor(Math.random() * 400000);
  docs.push({ _id: i, name: 'p' + i, price, rating: 1 + Math.floor(Math.random() * 5) });
}
docs.push({ _id: 401, name: 'p401', price: 30000, rating: 3 }, { _id: 402, name: 'p402', price: 100000, rating: 4 });
db.products.insertMany(docs);
// 평균 반올림은 서버의 $round 와 같게(반올림 규칙 차이를 피한다), 개수는 JS 로 따로 센다
const b = [[0, 10000, '0'], [10000, 30000, '10000'], [30000, 100000, '30000'], [100000, Infinity, '100000+']];
const avg = {}; db.products.aggregate([{ $bucket: { groupBy: '$price', boundaries: [0, 10000, 30000, 100000], default: '100000+', output: { a: { $avg: '$rating' } } } }, { $project: { a: { $round: ['$a', 2] } } }]).forEach(d => { avg[String(d._id)] = d.a; });
const out = b.map(([lo, hi, name]) => name + ' ' + docs.filter(d => d.price >= lo && d.price < hi).length + ' ' + avg[name]);
require('fs').writeFileSync('/var/tmp/.lab_ans', out.join('\n'));
'''
b.nt('가격대별 상품 수와 평균 평점',
     MONGO_NOTE + '\n\n`products`(`{_id, name, price, rating}`)를 가격대로 묶어 `/srv/lab/buckets.txt` 에 한 줄에 하나씩 `묶음이름 상품수 평균평점` 으로 적으세요(평균은 소수 둘째 자리 반올림).\n\n'
     '| 묶음이름 | 가격 |\n|---|---|\n| 0 | 0 이상 10000 미만 |\n| 10000 | 10000 이상 30000 미만 |\n| 30000 | 30000 이상 100000 미만 |\n| 100000+ | 100000 이상 |\n\n'
     '예)\n```\n0 120 3.02\n10000 160 2.95\n30000 98 3.1\n100000+ 24 2.88\n```',
     '`$bucket` 의 `boundaries: [0, 10000, 30000, 100000]`, `default: "100000+"`. 묶음의 `_id` 는 아래 경계(숫자) 또는 default 이름입니다. 평균은 `{$round: [{$avg: "$rating"}, 2]}`.',
     "mongosh --quiet lab --eval \"db.products.aggregate([\n  { \\$bucket: { groupBy: '\\$price', boundaries: [0, 10000, 30000, 100000], default: '100000+',\n"
     "      output: { n: { \\$sum: 1 }, avg: { \\$avg: '\\$rating' } } } },\n  { \\$project: { n: 1, avg: { \\$round: ['\\$avg', 2] } } }\n]).forEach(d => print(d._id, d.n, d.avg))\" > /srv/lab/buckets.txt\n"
     'cat /srv/lab/buckets.txt\n\n'
     '# 경계 값(30000, 100000)은 위쪽 묶음에 들어간다(아래 포함, 위 제외). 경계 밖 값이 있는데 default 가 없으면 오류',
     retry_setup(JS1),
     [chk('묶음별 상품 수와 평균 평점이 맞다', SAME.format(a='.lab_ans', f='/srv/lab/buckets.txt').replace('tr -d " \\r"', 'tr -s " " | tr -d "\\r"'))])

# ---- 실습 2: 누적 합이 기준을 처음 넘은 날
JS2 = r'''
const cs = ['c1', 'c2', 'c3', 'c4', 'c5', 'c6'];
const docs = []; let id = 1;
for (const c of cs) { const cap = 4 + Math.floor(Math.random() * 18); for (let d = 1; d <= 30; d++) if (Math.random() < 0.5) docs.push({ _id: id++, customer: c, at: new Date(Date.UTC(2026, 10, d, Math.floor(Math.random() * 24))), amount: 1000 * (1 + Math.floor(Math.random() * cap)) }); }
db.payments.insertMany(docs.sort(() => Math.random() - 0.5));
const out = [];
for (const c of cs) {
  let s = 0; let hit = null;
  for (const p of docs.filter(d => d.customer === c).sort((a, b) => a.at - b.at)) { s += p.amount; if (s >= 100000) { hit = p.at.toISOString().slice(0, 10); break; } }
  if (hit) out.push(c + ' ' + hit);
}
if (out.length < 3 || out.length === cs.length) throw new Error('retry');
require('fs').writeFileSync('/var/tmp/.lab_ans', out.join('\n'));
'''
b.nt('고객별 누적 결제가 10만 원을 처음 넘은 날',
     MONGO_NOTE + '\n\n`payments`(`{customer, at, amount}`)에는 11월 결제가 섞여 있습니다. 고객마다 시각 순으로 결제 금액을 누적했을 때 **처음으로 100000 이상이 된 결제의 날짜(UTC, YYYY-MM-DD)** 를 구해 '
     '`/srv/lab/vip.txt` 에 `고객 날짜` 로 고객 이름 순으로 적으세요. 한 번도 넘지 못한 고객은 적지 않습니다.',
     '`$setWindowFields: {partitionBy: "$customer", sortBy: {at: 1}, output: {cum: {$sum: "$amount", window: {documents: ["unbounded", "current"]}}}}` 다음, '
     'cum 이 100000 이상인 것만 남겨 고객별 가장 이른 것을 고르세요(`$group` 과 `$min` 또는 `$first`).',
     "mongosh --quiet lab --eval \"db.payments.aggregate([\n"
     "  { \\$setWindowFields: { partitionBy: '\\$customer', sortBy: { at: 1 }, output: { cum: { \\$sum: '\\$amount', window: { documents: ['unbounded', 'current'] } } } } },\n"
     "  { \\$match: { cum: { \\$gte: 100000 } } },\n  { \\$group: { _id: '\\$customer', at: { \\$min: '\\$at' } } },\n  { \\$sort: { _id: 1 } }\n"
     "]).forEach(d => print(d._id, d.at.toISOString().slice(0, 10)))\" > /srv/lab/vip.txt\ncat /srv/lab/vip.txt\n\n"
     '# 창 함수는 문서를 줄이지 않고 옆에 값을 붙인다($group 과 다름). 그래서 "누적이 넘은 첫 문서" 처럼 문서 단위로 고를 수 있다',
     retry_setup(JS2),
     [chk('고객별 처음 넘은 날이 맞다', SAME.format(a='.lab_ans', f='/srv/lab/vip.txt').replace('tr -d " \\r"', 'tr -s " " | tr -d "\\r"'))])

# ---- 실습 3: $merge 로 요약 컬렉션 갱신
JS3 = r'''
const docs = [];
for (let i = 1; i <= 200; i++) docs.push({ _id: i, day: '2026-12-0' + (1 + Math.floor(Math.random() * 5)), amount: 1000 * (1 + Math.floor(Math.random() * 50)), status: Math.random() < 0.85 ? 'paid' : 'cancelled' });
db.orders.insertMany(docs);
// 지난달 요약(이 파이프라인이 만들지 않는 날)은 남아 있어야 한다
db.daily_sales.insertMany([{ _id: '2026-11-29', total: 812000, count: 31 }, { _id: '2026-11-30', total: 655000, count: 24 }]);
'''
EXP3 = r'''
const m = {};
for (const o of db.orders.find({ status: 'paid' }).toArray()) { m[o.day] = m[o.day] || { total: 0, count: 0 }; m[o.day].total += o.amount; m[o.day].count++; }
m['2026-11-29'] = { total: 812000, count: 31 }; m['2026-11-30'] = { total: 655000, count: 24 };
const exp = Object.keys(m).sort().map(k => k + ' ' + m[k].total + ' ' + m[k].count).join('|');
const got = db.daily_sales.find().sort({ _id: 1 }).toArray().map(d => d._id + ' ' + d.total + ' ' + d.count + (Object.keys(d).length === 3 ? '' : ' extra')).join('|');
print(exp === got ? 'OK' : 'NG');
'''
CHK3 = ('timeout 10 sh /srv/lab/refresh.sh >/dev/null 2>&1; ' + mq(EXP3) + ' | grep -qx OK && '
        + mq("const n = Date.now(); db.orders.insertMany([{ _id: n * 10, day: '2026-12-03', amount: 7000, status: 'paid' }, { _id: n * 10 + 1, day: '2026-12-06', amount: 3000, status: 'paid' }, { _id: n * 10 + 2, day: '2026-12-06', amount: 5000, status: 'cancelled' }])")
        + ' >/dev/null && timeout 10 sh /srv/lab/refresh.sh >/dev/null 2>&1; ' + mq(EXP3) + ' | grep -qx OK')
b.nt('다시 돌려도 안전한 일별 매출 요약',
     MONGO_NOTE + '\n\n`orders`(`{day, amount, status}`)에서 **결제 완료(status "paid")** 주문만 날짜별로 묶어 요약 컬렉션 `daily_sales` 에 `{_id: 날짜, total: 금액 합, count: 주문 수}` 로 넣는 '
     '`/srv/lab/refresh.sh` 를 만드세요(필드는 이 셋만).\n\n'
     '- `daily_sales` 에 이미 있는 지난달 문서(11-29, 11-30)는 지우지 않는다.\n- 주문이 늘어난 뒤 다시 실행하면 그 날짜 문서가 새 값으로 바뀌고, 새 날짜는 추가된다.\n\n'
     '채점은 `refresh.sh` 를 실행해 보고, 주문을 더 넣은 뒤 다시 실행해 봅니다.',
     '`$group` 의 `_id` 를 날짜로 하면 결과 문서의 `_id` 가 날짜가 됩니다. 마지막 단계 `{$merge: {into: "daily_sales", on: "_id", whenMatched: "replace", whenNotMatched: "insert"}}`.',
     "cat > /srv/lab/refresh.sh <<'EOF'\n#!/bin/sh\nmongosh --quiet lab --eval \"db.orders.aggregate([\n  { \\$match: { status: 'paid' } },\n"
     "  { \\$group: { _id: '\\$day', total: { \\$sum: '\\$amount' }, count: { \\$sum: 1 } } },\n"
     "  { \\$merge: { into: 'daily_sales', on: '_id', whenMatched: 'replace', whenNotMatched: 'insert' } }\n])\"\nEOF\n"
     "sh /srv/lab/refresh.sh; mongosh --quiet lab --eval \"db.daily_sales.find().sort({_id: 1}).forEach(d => print(JSON.stringify(d)))\"\n\n"
     '# $out 이면 지난달 문서가 사라진다. 운영에서는 $match 로 바뀐 날짜만 다시 계산해 $merge 하면 전체를 다시 읽지 않는다',
     retry_setup(JS3),
     [chk('두 번 갱신해도 요약이 정확하고 지난달 문서가 남았다', CHK3)])

# ---- 실습 4: $graphLookup
JS4 = r'''
const names = [];
for (let i = 1; i <= 60; i++) names.push('e' + String(i).padStart(2, '0'));
const docs = [{ _id: 'e01', name: 'ceo', manager: null }];
for (let i = 1; i < 60; i++) docs.push({ _id: names[i], name: 'emp' + (i + 1), manager: names[Math.floor(Math.random() * Math.min(i, 1 + Math.floor(i / 2) + 3))] });
db.employees.insertMany(docs.sort(() => Math.random() - 0.5));
// 직속 부하가 있고, 아래 단계가 3단계 이상인 사람 하나를 고른다
const kids = {}; for (const d of docs) if (d.manager) (kids[d.manager] = kids[d.manager] || []).push(d._id);
const all = id => { const out = []; const st = [...(kids[id] || [])]; while (st.length) { const x = st.pop(); out.push(x); st.push(...(kids[x] || [])); } return out; };
const depth = id => (kids[id] || []).reduce((m, k) => Math.max(m, 1 + depth(k)), 0);
const cand = names.filter(n => n !== 'e01' && depth(n) >= 3 && all(n).length >= 6 && all(n).length <= 25);
if (cand.length === 0) throw new Error('retry');
const P = cand[Math.floor(Math.random() * cand.length)];
require('fs').writeFileSync('/srv/lab/who.txt', P + '\n');
require('fs').writeFileSync('/var/tmp/.lab_ans', all(P).sort().join('\n'));
'''
b.nt('한 사람 아래의 모든 부하 찾기',
     MONGO_NOTE + '\n\n`employees`(`{_id, name, manager}`, manager 는 상사의 _id)는 조직도입니다. `/srv/lab/who.txt` 의 사람 **아래에 있는 모든 사람**(직속, 직속의 부하, 그 아래 …)의 `_id` 를 '
     '`/srv/lab/team.txt` 에 한 줄에 하나씩 `_id` 순으로 적으세요(본인은 빼고).',
     '`$graphLookup: {from: "employees", startWith: "$_id", connectFromField: "_id", connectToField: "manager", as: "team"}` 은 그 사람의 _id 를 manager 로 가진 문서부터 시작해 끝까지 따라갑니다. 결과 배열 순서는 정해져 있지 않으니 정렬하세요.',
     'P=$(cat /srv/lab/who.txt)\n'
     "mongosh --quiet lab --eval \"db.employees.aggregate([\n  { \\$match: { _id: '$P' } },\n"
     "  { \\$graphLookup: { from: 'employees', startWith: '\\$_id', connectFromField: '_id', connectToField: 'manager', as: 'team' } }\n"
     "]).forEach(d => d.team.map(t => t._id).sort().forEach(x => print(x)))\" > /srv/lab/team.txt\ncat /srv/lab/team.txt\n\n"
     '# manager 에 인덱스가 있어야 단계마다 컬렉션을 훑지 않는다. 메모리 한도(100MB)가 있어 아주 큰 그래프는 allowDiskUse 가 듣지 않으니 maxDepth 로 제한한다',
     retry_setup(JS4),
     [chk('아래의 모든 사람을 빠짐없이 적었다', SAME.format(a='.lab_ans', f='/srv/lab/team.txt'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: '''# boundaries 는 묶음의 아래 경계들이다. 마지막 경계 이상은 default 로 간다
mongosh --quiet lab --eval 'db.products.aggregate([
  {$bucket: {groupBy: "$price", boundaries: [0, 10000, 30000, 100000], default: "100000+",
             output: {n: {$sum: 1}, avg: {$avg: "$rating"}}}},
  {$set: {avg: {$round: ["$avg", 2]}}}
]).forEach(d => print(d._id, d.n, d.avg))' > /srv/lab/buckets.txt
cat /srv/lab/buckets.txt

# 경계 값(30000, 100000)은 위쪽 묶음에 들어간다(아래 포함, 위 제외). 경계 밖 값이 있는데 default 가 없으면 오류''',
    6: '''# 고객마다 시각 순으로 처음부터 지금 문서까지 더한 값(cum)을 붙이고, 10만 이상인 것 가운데 가장 이른 시각을 고른다
mongosh --quiet lab --eval 'db.payments.aggregate([
  {$setWindowFields: {partitionBy: "$customer", sortBy: {at: 1},
    output: {cum: {$sum: "$amount", window: {documents: ["unbounded", "current"]}}}}},
  {$match: {cum: {$gte: 100000}}},
  {$group: {_id: "$customer", at: {$min: "$at"}}},
  {$sort: {_id: 1}}
]).forEach(d => print(d._id, d.at.toISOString().slice(0, 10)))' > /srv/lab/vip.txt
cat /srv/lab/vip.txt

# 창 함수는 문서를 줄이지 않고 옆에 값을 붙인다($group 과 다름). 그래서 "누적이 넘은 첫 문서" 처럼 문서 단위로 고를 수 있다''',
    8: EX + '''cat /srv/lab/who.txt

# $graphLookup 은 찾은 사람의 _id 를 manager 로 가진 사람을 끝까지 따라간다
mongosh --quiet lab --eval 'db.employees.aggregate([
  {$match: {_id: "e05"}},
  {$graphLookup: {from: "employees", startWith: "$_id", connectFromField: "_id", connectToField: "manager", as: "team"}},
  {$unwind: "$team"},
  {$sort: {"team._id": 1}}
]).forEach(d => print(d.team._id))' > /srv/lab/team.txt
cat /srv/lab/team.txt

# manager 에 인덱스가 있어야 단계마다 컬렉션을 훑지 않는다. 메모리 한도(100MB)가 있어 아주 큰 그래프는 allowDiskUse 가 듣지 않으니 maxDepth 로 제한한다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    7: dict(file='/srv/lab/refresh.sh', runs=['sh /srv/lab/refresh.sh', "mongosh --quiet lab --eval 'db.daily_sales.find().sort({_id: 1})'"], mark='//', desc=[('로 넣는 `/srv/lab/refresh.sh` 를 만드세요', '로 넣는 `/srv/lab/refresh.sh` 를 완성하세요')], hint='합은 `{$sum: "$필드"}`, 문서 수는 `{$sum: 1}` 입니다. 결과를 다른 컬렉션에 합치는 단계는 `$merge` 이고, `into`(넣을 컬렉션), `on`(같은 문서인지 볼 필드), `whenMatched`, `whenNotMatched` 를 정합니다.', code=r'''
#!/bin/sh
# 사용: sh /srv/lab/refresh.sh
# 결제 완료 주문을 날짜별로 묶어 daily_sales 에 합친다
mongosh --quiet lab --eval '
db.orders.aggregate([
  {$match: {status: "paid"}},
  {$group: {
    _id: "$day",
    #[ total 에 amount 의 합, count 에 주문 수를 구한다
    #> 문서마다 1 을 더하면 문서 수가 된다
    total: {$sum: "$amount"},
    count: {$sum: 1}
    #]
  }},
  #[ 결과를 daily_sales 에 합친다($merge). 같은 _id 가 있으면 새 값으로 바꾸고 없으면 넣는다
  #> $merge 는 $out 과 달리 결과에 없는 지난달 문서를 지우지 않는다
  {$merge: {into: "daily_sales", on: "_id", whenMatched: "replace", whenNotMatched: "insert"}}
  #]
])'
'''),
})

if __name__ == '__main__':
    preview(b)
