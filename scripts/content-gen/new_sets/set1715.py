import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, MONGO_NOTE, MONGO_DOCS, put, mongo_setup, mq
# 세트 1715: NoSQL·시계열 단원 188(MongoDB 인덱스와 explain) 네 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-21 Jiho 승인(단원당 2세트 → 4세트 보강).
# 1692·1702·1714 는 explain·ESR·커버드·부분 고유·TTL·배열·텍스트·collation·접두사 정리·숨기기·$or·고유 복합이었다.
# 여기서는 와일드카드 인덱스(1711 의 속성 패턴과 같은 문제를 모델 대신 인덱스로), 일부 문서만 담는 부분 인덱스의 크기, $in + 정렬의 SORT_MERGE,
#   쿼리 셋 중 읽은 수/돌려준 수 비율이 가장 나쁜 것 찾아 고치기.
# 채점은 실행 계획 단계 이름(정확히 같은 이름으로 비교: SORT 와 SORT_MERGE 를 가른다), executionStats, validate().keysPerIndex(인덱스별 키 수)로 본다.
# 실제로 확인한 것(8.0): {status:1, created:-1} 인덱스에 status $in 2개 + created 정렬 + limit 20 은 LIMIT·FETCH·SORT_MERGE·IXSCAN×2, 읽은 문서 20.
#   $in 값이 200개까지는 SORT_MERGE, 201개부터는 메모리 SORT 로 바뀐다. sparse 인덱스는 필드가 없는 문서를 빠뜨려 정렬에 쓰이지 않는다(SORT + COLLSCAN).

DOCS = MONGO_DOCS + [{"title": "MongoDB 매뉴얼: Wildcard Indexes", "url": "https://www.mongodb.com/docs/manual/core/indexes/index-types/index-wildcard/"},
                     {"title": "MongoDB 매뉴얼: Partial Indexes", "url": "https://www.mongodb.com/docs/manual/core/index-partial/"},
                     {"title": "MongoDB 매뉴얼: Explain Results", "url": "https://www.mongodb.com/docs/manual/reference/explain-results/"}]

STAGES = r'''const stages = p => { const r = []; const w = x => { if (!x || typeof x !== 'object') return; if (x.stage) r.push(x.stage); Object.values(x).forEach(w); }; w(p); return r; };
'''

b = SetBuilder(1715, 'MongoDB 인덱스 4: 와일드카드 인덱스, 일부 문서만 담는 인덱스, $in 과 정렬, 가장 나쁜 쿼리 찾기',
               '필드 이름을 미리 모르는 문서에 와일드카드 인덱스를 걸고, 일부 문서만 담는 부분 인덱스로 인덱스 크기를 줄이고, $in 조건과 정렬을 함께 쓰는 쿼리를 메모리 정렬 없이 풀고, '
               '여러 쿼리 가운데 읽은 문서 수 대비 돌려준 수가 가장 나쁜 쿼리를 찾아 고칩니다.',
               'linux-nosql', 'NoSQL·시계열', 188, 37, '🍃', DOCS, 1715)
b.use_case = '사양 필드가 제각각인 상품 검색, 열린 티켓만 보는 화면, 여러 상태 목록의 최신순 정렬처럼 흔한 화면의 MongoDB 쿼리를 인덱스 크기와 읽는 양까지 따져 고칠 수 있어요.'

b.choice('sparse 와 partial',
         '`coupon` 필드가 있는 문서만 인덱스에 넣으려고 합니다. sparse 인덱스와 부분(partial) 인덱스에 대한 설명으로 맞는 것은?',
         '인덱스에 빠진 문서가 있으면 그 인덱스만 보고 답할 수 없는 쿼리가 생깁니다.',
         ['partial 은 조건식을, sparse 는 필드 유무만 본다', 'sparse 인덱스는 필드 없는 문서까지 넣어 정렬에 늘 쓰인다', 'partial 인덱스는 조건과 무관한 쿼리에도 똑같이 쓰인다', '둘은 인덱스 크기도 같고 이름만 다른 똑같은 기능이다'], 0,
         'partialFilterExpression 은 `{status: "open"}`, `{amount: {$gt: 0}}` 같은 조건을 줄 수 있고, sparse 는 "그 필드가 있는 문서" 만 담는 특수한 경우입니다(MongoDB 는 partial 을 권합니다). '
         '둘 다 빠진 문서가 있어, 쿼리 조건이 인덱스 범위 안이라고 확인될 때만 쓰입니다. 그래서 sparse 인덱스는 전체 정렬에 쓰이지 않습니다(필드 없는 문서를 빠뜨리므로).')
b.choice('와일드카드 인덱스가 맞지 않는 곳',
         '와일드카드 인덱스(`{"attrs.$**": 1}`)를 고르기에 가장 어울리지 **않는** 상황은?',
         '와일드카드 인덱스는 필드마다 따로 키를 만들고, 쿼리 하나에 필드 하나만 인덱스로 씁니다.',
         ['늘 같은 두 필드로 거르고 세 번째 필드로 정렬하는 목록 화면', '사용자가 고른 아무 사양 하나로 상품을 찾는 검색 화면', '고객사마다 이름이 다른 사용자 정의 필드로 찾는 관리 화면', '필드가 계속 늘어나 인덱스를 미리 정할 수 없는 로그 문서'], 0,
         '와일드카드 인덱스는 필드를 미리 모를 때 아무 필드 하나의 조건을 받아 줍니다. 쿼리 모양이 정해진 화면(같음 두 개 + 정렬)은 그 순서대로 만든 복합 인덱스가 훨씬 좁게 읽고 정렬도 인덱스로 합니다. '
         '와일드카드 인덱스는 문서마다 모든 하위 필드의 키를 만들어 크고, 여러 필드 조건을 한꺼번에 좁히지 못합니다.')
b.choice('$in 값이 아주 많으면',
         '`{status: 1, created: -1}` 인덱스로 `find({status: {$in: [...]}}).sort({created: -1}).limit(20)` 을 돌립니다. $in 값이 2개일 때는 메모리 정렬이 없었는데, 300개로 늘리자 SORT 단계가 나타났습니다. 이유로 맞는 것은?',
         '값마다 이미 정렬된 인덱스 구간을 하나씩 열어 합치는 방식을 떠올려 보세요.',
         ['값마다 연 구간을 합치는 SORT_MERGE 에 개수 한도가 있다', '$in 값이 많아지면 인덱스를 아예 쓸 수 없어 전체를 훑는다', 'limit 20 이 $in 값의 개수보다 작아서 정렬이 생긴 것이다', '값이 300개가 되면 인덱스 방향이 바뀌어 거꾸로 읽어야 한다'], 0,
         '$in 값마다 `created` 순으로 정렬된 구간이 있으니 각 구간을 열어 SORT_MERGE 로 합치면 메모리 정렬이 필요 없습니다. 하지만 구간이 너무 많으면(8.0 에서 직접 재 보니 200개까지) 플래너가 이 방식을 버리고 인덱스로 고른 뒤 메모리에서 정렬합니다. '
         '인덱스는 여전히 쓰이고(IXSCAN), limit 이나 방향 때문이 아닙니다. 값이 아주 많으면 상태를 묶는 필드를 따로 두는 것도 방법입니다.')
b.fill('필드를 모를 때와 일부 문서만 담을 때',
       '아무 사양 필드나 찾게 하는 인덱스와, 열린 티켓만 담는 인덱스를 만듭니다. 빈칸을 채우세요.',
       '첫째는 하위 필드 전체를 가리키는 표기, 둘째는 일부 문서만 담는 인덱스 옵션입니다.',
       'db.products.createIndex({ "attrs.{0}": 1 })\ndb.tickets.createIndex({ priority: -1 }, { {1}: { status: "open" } })',
       ['$**', 'partialFilterExpression', '*', 'sparse', '$[]', 'collation'], [0, 1],
       '`"attrs.$**"` 는 attrs 아래 모든 필드(중첩 포함)를 인덱스에 넣는 와일드카드 인덱스입니다. `partialFilterExpression` 은 조건에 맞는 문서만 담아 인덱스를 작게 합니다. '
       '쿼리에도 `status: "open"` 이 있어야 이 인덱스를 씁니다. `sparse` 는 조건식 없이 필드가 있는지만 봅니다.')

# ---- 실습 1: 와일드카드 인덱스
JS1 = r'''
const keys = [];
for (let i = 0; i < 40; i++) keys.push(['color', 'size', 'volt', 'mat', 'cap', 'watt', 'len', 'port'][i % 8] + Math.floor(i / 8));
const docs = [];
for (let i = 1; i <= 6000; i++) {
  const attrs = {};
  for (const k of keys) if (Math.random() < 0.12) attrs[k] = Math.random() < 0.5 ? k + '-' + Math.floor(Math.random() * 10) : Math.floor(Math.random() * 30);
  docs.push({ _id: i, name: 'item' + i, attrs });
}
db.products.insertMany(docs);
db.products.createIndex({ name: 1 });
require('fs').writeFileSync('/var/tmp/.lab_keys', JSON.stringify(keys));
'''
CHK1 = mq(STAGES + r'''
const keys = JSON.parse(require('fs').readFileSync('/var/tmp/.lab_keys', 'utf8'));
let ok = db.products.getIndexes().length <= 3 && db.products.countDocuments() === 6000, why = '';
for (let t = 0; t < 4 && ok; t++) {
  const d = db.products.aggregate([{ $sample: { size: 1 } }]).toArray()[0];
  const ks = Object.keys(d.attrs); if (!ks.length) { t--; continue; }
  const k = ks[Math.floor(Math.random() * ks.length)];
  const e = db.products.find({ ['attrs.' + k]: d.attrs[k] }).explain('executionStats');
  const st = stages(e.queryPlanner.winningPlan);
  if (!st.includes('IXSCAN') || st.includes('COLLSCAN') || e.executionStats.totalDocsExamined !== e.executionStats.nReturned) { ok = false; why = k + ' ' + st.join(','); }
}
print(ok ? 'OK' : 'NG ' + why + ' ix=' + db.products.getIndexes().length);
''')
b.nt('필드 이름을 모르는 사양으로 찾기(와일드카드 인덱스)',
     MONGO_NOTE + '\n\n`products` 의 `attrs` 에는 상품마다 다른 사양 필드가 40종쯤 섞여 있습니다(`{color0: "color0-3", volt2: 11, ...}`). '
     '검색 화면은 사용자가 고른 사양 **하나**로 `find({"attrs.<이름>": 값})` 을 부르는데, 지금은 늘 전체를 읽습니다.\n\n'
     '어떤 사양 이름으로 찾든 **인덱스로** 풀리고 맞는 문서만 읽게 하세요. 문서 모양은 바꾸지 않고, 인덱스는 `_id` 포함 **3개까지**만 둡니다(사양마다 인덱스를 만들 수 없습니다). '
     '채점은 아무 사양이나 골라 네 번 찾아봅니다.',
     '하위 필드 전체를 한 인덱스에 담는 방식이 있습니다(빈칸 문제). 같은 문제를 문서 모양으로 푸는 방법으로는 속성 패턴(`{k, v}` 배열 + 복합 인덱스)도 있습니다.',
     "mongosh --quiet lab --eval 'db.products.createIndex({\"attrs.$**\": 1})'\n"
     "mongosh --quiet lab --eval 'const e = db.products.find({\"attrs.volt2\": 11}).explain(\"executionStats\"); printjson(e.queryPlanner.winningPlan); print(e.executionStats.totalDocsExamined, e.executionStats.nReturned)'\n\n"
     '# 와일드카드 인덱스는 문서 모양을 바꾸지 않고 아무 하위 필드 하나의 조건을 받는다. 대신 모든 하위 필드의 키를 만들어 크고, 여러 필드를 한꺼번에 좁히거나 정렬까지 하려면 복합 인덱스·속성 패턴이 낫다',
     mongo_setup(JS1),
     [chk('아무 사양으로 찾아도 인덱스로 풀리고 맞는 문서만 읽으며 인덱스는 3개 이하다', CHK1 + ' | grep -qx OK')])

# ---- 실습 2: 부분 인덱스
JS2 = r'''
const docs = [];
let open = 0;
for (let i = 1; i <= 20000; i++) { const o = Math.random() < 0.03; if (o) open++;
  docs.push({ _id: i, status: o ? 'open' : 'closed', priority: Math.floor(Math.random() * 10), created: new Date(Date.UTC(2026, 0, 1) + i * 60000), title: 't' + i }); }
db.tickets.insertMany(docs);
require('fs').writeFileSync('/var/tmp/.lab_open', String(open));
'''
CHK2 = mq(STAGES + r'''
const open = Number(require('fs').readFileSync('/var/tmp/.lab_open', 'utf8'));
const e = db.tickets.find({ status: 'open', priority: { $gte: 7 } }).sort({ priority: -1 }).explain('executionStats');
const st = stages(e.queryPlanner.winningPlan);
const ixName = (JSON.stringify(e.queryPlanner.winningPlan).match(/"indexName":"([^"]+)"/) || [])[1];
const ix = db.tickets.getIndexes().find(i => i.name === ixName) || {};
const kp = db.tickets.validate().keysPerIndex || {};
const n = db.tickets.countDocuments({ status: 'open' });
print(st.includes('IXSCAN') && !st.includes('SORT') && !st.includes('COLLSCAN') && e.executionStats.totalDocsExamined === e.executionStats.nReturned
  && JSON.stringify(ix.partialFilterExpression) === JSON.stringify({ status: 'open' }) && Number(kp[ixName]) <= n + 50 && open > 0 ? 'OK' : 'NG ' + st.join(',') + ' ' + ixName + ' keys=' + kp[ixName]);
''')
b.nt('열린 티켓만 담는 작은 인덱스',
     MONGO_NOTE + '\n\n`tickets` 2만 건 가운데 `status: "open"` 은 3% 쯤입니다. 상담원 화면은 늘 열린 티켓만 봅니다:\n'
     "```\ndb.tickets.find({ status: 'open', priority: { $gte: 7 } }).sort({ priority: -1 })\n```\n"
     '이 쿼리가 **인덱스로** 풀리고(메모리 정렬 없이, 맞는 문서만 읽기), 그 인덱스에는 **열린 티켓만** 들어가게 하세요. 닫힌 티켓 2만 건 가까이를 인덱스에 담지 않는 것이 목적입니다. '
     '채점은 실행 계획과 그 인덱스의 키 수(`validate().keysPerIndex`)를 봅니다.',
     '조건에 맞는 문서만 담는 인덱스 옵션이 있습니다(빈칸 문제). 쿼리 조건 `status: "open"` 이 그 옵션의 조건과 같아야 플래너가 그 인덱스를 고릅니다.',
     "mongosh --quiet lab --eval 'db.tickets.createIndex({priority: -1}, {partialFilterExpression: {status: \"open\"}})'\n"
     "mongosh --quiet lab --eval 'printjson(db.tickets.validate().keysPerIndex); print(db.tickets.find({status: \"open\", priority: {$gte: 7}}).sort({priority: -1}).explain(\"executionStats\").executionStats.totalDocsExamined)'\n\n"
     '# 부분 인덱스는 조건에 맞는 문서만 담아 작고(여기서는 약 30분의 1), 쓰기 때도 그 문서만 인덱스를 고친다. 쿼리에 같은 조건이 없으면(예: status 없이 priority 만) 이 인덱스를 쓰지 못한다',
     mongo_setup(JS2),
     [chk('열린 티켓 쿼리가 열린 티켓만 담은 인덱스로 정렬까지 풀린다', CHK2 + ' | grep -qx OK')])

# ---- 실습 3: $in + 정렬
JS3 = r'''
const st = ['paid', 'shipped', 'done', 'cancel', 'refund'];
const docs = [];
for (let i = 1; i <= 15000; i++) { const r = Math.random();
  docs.push({ _id: i, status: r < 0.03 ? 'paid' : r < 0.06 ? 'shipped' : st[2 + Math.floor(Math.random() * 3)], created: new Date(Date.UTC(2026, 0, 1) + Math.floor(Math.random() * 3e10)), amount: Math.floor(Math.random() * 1e5) }); }
db.orders.insertMany(docs);
db.orders.createIndex({ created: -1 });
db.orders.createIndex({ status: 1 });
'''
CHK3 = mq(STAGES + r'''
const e = db.orders.find({ status: { $in: ['paid', 'shipped'] } }).sort({ created: -1 }).limit(20).explain('executionStats');
const st = stages(e.queryPlanner.winningPlan);
const s = e.executionStats;
const exp = db.orders.find({ status: { $in: ['paid', 'shipped'] } }).toArray().sort((a, b) => b.created - a.created).slice(0, 20).map(d => d._id).join(',');
const got = db.orders.find({ status: { $in: ['paid', 'shipped'] } }).sort({ created: -1 }).limit(20).toArray().map(d => d._id).join(',');
print(!st.includes('SORT') && !st.includes('COLLSCAN') && st.includes('IXSCAN') && s.totalDocsExamined <= 40 && got === exp ? 'OK' : 'NG ' + st.join(',') + ' docs=' + s.totalDocsExamined);
''')
b.nt('두 상태의 최신 주문 20개를 정렬 없이',
     MONGO_NOTE + '\n\n주문 관리 화면의 "처리할 주문" 목록입니다.\n'
     "```\ndb.orders.find({ status: { $in: ['paid', 'shipped'] } }).sort({ created: -1 }).limit(20)\n```\n"
     '`created`, `status` 에 인덱스가 하나씩 있지만, 한쪽을 쓰면 많은 문서를 읽고 다른 쪽을 쓰면 메모리 정렬(SORT)을 합니다. explain 으로 두 계획을 확인해 보고, '
     '이 쿼리가 **메모리 정렬 없이** 문서를 **40개 이하로** 읽게 인덱스를 더하세요.',
     '같음 조건 필드 다음에 정렬 필드를 두는 복합 인덱스입니다. $in 은 값마다 구간을 열어, 구간마다 이미 정렬된 결과를 합칩니다(SORT_MERGE). SORT_MERGE 는 메모리 정렬(SORT)과 다른 단계입니다.',
     "mongosh --quiet lab --eval 'db.orders.createIndex({status: 1, created: -1})'\n"
     "mongosh --quiet lab --eval 'const e = db.orders.find({status: {$in: [\"paid\", \"shipped\"]}}).sort({created: -1}).limit(20).explain(\"executionStats\"); printjson(e.queryPlanner.winningPlan); print(e.executionStats.totalDocsExamined)'\n\n"
     '# 값마다 created 순으로 정렬된 구간 두 개를 앞에서부터 합쳐 20개를 채우면 멈춘다. $in 값이 200개를 넘으면 이 방식을 버리고 메모리 정렬로 바뀌니 값이 많을 때는 다른 모델을 검토한다',
     mongo_setup(JS3),
     [chk('메모리 정렬 없이 40개 이하로 읽고 결과 순서가 맞다', CHK3 + ' | grep -qx OK')])

# ---- 실습 4: 가장 나쁜 쿼리 찾기
JS4 = r'''
const lv = r => r < 0.80 ? 'info' : r < 0.95 ? 'warn' : r < 0.99 ? 'error' : 'fatal';
const docs = [];
const t0 = Date.UTC(2026, 10, 1);
for (let i = 1; i <= 12000; i++) docs.push({ svc: 'svc' + Math.floor(Math.random() * 8), level: lv(Math.random()), user: 'u' + Math.floor(Math.random() * 1500), ts: new Date(t0 + i * 60000) });
db.logs.insertMany(docs);
const pick = docs[Math.floor(Math.random() * docs.length)];
const T = new Date(t0 + 10800 * 60000);
const q = {
  q1: { svc: 'svc' + Math.floor(Math.random() * 8), level: 'error' },
  q2: { user: pick.user, svc: pick.svc },
  q3: { level: 'fatal', ts: { $gte: T } },
};
const good = { q1: { svc: 1, level: 1 }, q2: { user: 1, svc: 1 }, q3: { level: 1, ts: 1 } };
const poor = { q1: { svc: 1 }, q2: { svc: 1 }, q3: { ts: 1 } };
const worst = ['q1', 'q2', 'q3'][Math.floor(Math.random() * 3)];
for (const k of ['q1', 'q2', 'q3']) db.logs.createIndex(k === worst ? poor[k] : good[k]);
require('fs').writeFileSync('/srv/lab/queries.txt', ['q1', 'q2', 'q3'].map(k => k + ' ' + EJSON.stringify(q[k], { relaxed: true })).join('\n') + '\n');
require('fs').writeFileSync('/var/tmp/.lab_q', EJSON.stringify(q));
require('fs').writeFileSync('/var/tmp/.lab_worst', worst);
'''
CHK4_NAME = '[ "$(tr -d "[:space:]" < /srv/lab/worst.txt 2>/dev/null)" = "$(cat /var/tmp/.lab_worst)" ]'
CHK4_FIX = mq(r'''
const q = EJSON.parse(require('fs').readFileSync('/var/tmp/.lab_q', 'utf8'));
let ok = true, why = '';
for (const k of ['q1', 'q2', 'q3']) {
  const s = db.logs.find(q[k]).explain('executionStats').executionStats;
  if (s.nReturned === 0 || s.totalDocsExamined > s.nReturned * 1.5) { ok = false; why += k + ' ' + s.totalDocsExamined + '/' + s.nReturned + ' '; }
}
print(ok && db.logs.countDocuments() === 12000 ? 'OK' : 'NG ' + why);
''')
b.nt('세 쿼리 가운데 가장 낭비가 큰 것 찾아 고치기',
     MONGO_NOTE + '\n\n`logs` 를 읽는 쿼리 셋이 `/srv/lab/queries.txt` 에 있습니다(한 줄에 `이름 조건`). 모두 인덱스를 쓰지만, 그중 하나는 **읽은 문서 수에 비해 돌려주는 문서가 아주 적습니다**.\n'
     '1. 쿼리마다 `explain("executionStats")` 로 `totalDocsExamined ÷ nReturned` 를 재서, 이 비율이 가장 나쁜 쿼리의 이름(`q1`·`q2`·`q3`)을 `/srv/lab/worst.txt` 에 적으세요.\n'
     '2. 그 쿼리가 읽은 문서 수가 돌려준 수의 **1.5배 이하**가 되게 인덱스를 더하세요. 다른 두 쿼리도 계속 그 기준을 지켜야 합니다.',
     '`mongosh` 에서 `db.logs.find(조건).explain("executionStats").executionStats` 의 `totalDocsExamined`·`nReturned` 와 승인 계획의 인덱스를 보세요. 조건에 쓰인 필드를 모두 담은 복합 인덱스면 거르기가 인덱스 안에서 끝납니다.',
     "mongosh --quiet lab --eval '\nconst best = {}; let worst = null, wr = 0;\n"
     'require("fs").readFileSync("/srv/lab/queries.txt", "utf8").trim().split("\\n").forEach(l => {\n'
     '  const i = l.indexOf(" "), name = l.slice(0, i), q = EJSON.parse(l.slice(i + 1), {relaxed: false});\n'
     '  const s = db.logs.find(q).explain("executionStats").executionStats; const r = s.totalDocsExamined / Math.max(s.nReturned, 1);\n'
     '  print(name, s.totalDocsExamined, s.nReturned, r.toFixed(1)); if (r > wr) { wr = r; worst = name; } });\n'
     'require("fs").writeFileSync("/srv/lab/worst.txt", worst + "\\n");\n'
     'const fix = {q1: {svc: 1, level: 1}, q2: {user: 1, svc: 1}, q3: {level: 1, ts: 1}};\n'
     "db.logs.createIndex(fix[worst]); print(\"worst\", worst)'\n\n"
     '# 비율이 크면 인덱스로 고른 뒤 나머지 조건을 문서에서 거르고 있다는 뜻이다. 같음 조건 필드를 먼저, 범위 조건 필드를 뒤에 둔 복합 인덱스로 거르기를 인덱스 안으로 옮긴다',
     mongo_setup(JS4),
     [chk('가장 나쁜 쿼리의 이름이 맞다', CHK4_NAME),
      chk('세 쿼리 모두 읽은 문서가 돌려준 수의 1.5배 이하다', CHK4_FIX + ' | grep -qx OK')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    8: EX + '''cat /srv/lab/queries.txt

# 쿼리마다 읽은 문서 수와 돌려준 문서 수를 본다. 날짜가 든 조건({"$date": ...})은 EJSON.parse 로 감싸 넣는다
mongosh --quiet lab --eval 'const s = db.logs.find(EJSON.parse(`{"svc":"svc7","level":"error"}`)).explain("executionStats").executionStats; print("q1", s.totalDocsExamined, s.nReturned)'
mongosh --quiet lab --eval 'const s = db.logs.find(EJSON.parse(`{"user":"u1046","svc":"svc4"}`)).explain("executionStats").executionStats; print("q2", s.totalDocsExamined, s.nReturned)'
mongosh --quiet lab --eval 'const s = db.logs.find(EJSON.parse(`{"level":"fatal","ts":{"$gte":{"$date":"2026-11-08T12:00:00Z"}}}`)).explain("executionStats").executionStats; print("q3", s.totalDocsExamined, s.nReturned)'

# 읽은 수가 돌려준 수보다 훨씬 많은 것이 가장 나쁘다(어느 쿼리인지는 문제를 열 때마다 다르다)
echo q1 > /srv/lab/worst.txt

# 그 쿼리의 조건에 나온 두 필드로 복합 인덱스를 만든다. q1 이면 svc·level, q2 면 user·svc, q3 이면 level·ts 다(같음 조건을 앞에, 범위 조건을 뒤에)
mongosh --quiet lab --eval 'db.logs.createIndex({svc: 1, level: 1})'

# 비율이 크면 인덱스로 고른 뒤 나머지 조건을 문서에서 거르고 있다는 뜻이다. 같음 조건 필드를 먼저, 범위 조건 필드를 뒤에 둔 복합 인덱스로 거르기를 인덱스 안으로 옮긴다''',
})

if __name__ == '__main__':
    preview(b)
