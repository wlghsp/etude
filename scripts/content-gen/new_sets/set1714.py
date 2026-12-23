import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, MONGO_NOTE, MONGO_DOCS, put, mongo_setup, mq
# 세트 1714: NoSQL·시계열 단원 188(MongoDB 인덱스와 explain) 세 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-21 Jiho 승인(단원당 2세트 → 4세트 보강).
# 1692 는 explain·ESR·커버드·부분 고유, 1702 는 TTL·배열 복합·텍스트·collation 이었다. 여기서는 인덱스를 "정리하고 지키는" 쪽을 다룬다:
#   접두사가 겹치는 인덱스 지우기, $indexStats 로 안 쓰는 인덱스를 찾아 지우기 전에 숨기기, $or 의 갈래마다 인덱스, 중복을 정리하고 고유 복합 인덱스 걸기.
# 실제로 확인한 것(8.0): $indexStats 의 accesses.ops 는 서버 시작 뒤 그 인덱스를 쓴 횟수(노드마다, 재시작하면 0). 숨긴 인덱스는 getIndexes() 에 hidden: true 로 보이고 계획에서 빠지지만 쓰기 때 계속 갱신된다.
#   $or 의 갈래 하나라도 인덱스가 없으면 전체가 COLLSCAN 이다. 갈래마다 인덱스가 있으면 OR 아래 IXSCAN 들로 풀린다.

DOCS = MONGO_DOCS + [{"title": "MongoDB 매뉴얼: $indexStats", "url": "https://www.mongodb.com/docs/manual/reference/operator/aggregation/indexStats/"},
                     {"title": "MongoDB 매뉴얼: Hidden Indexes", "url": "https://www.mongodb.com/docs/manual/core/index-hidden/"},
                     {"title": "MongoDB 매뉴얼: Compound Indexes (Index Prefixes)", "url": "https://www.mongodb.com/docs/manual/core/indexes/index-types/index-compound/"},
                     {"title": "MongoDB 매뉴얼: Unique Indexes", "url": "https://www.mongodb.com/docs/manual/core/index-unique/"}]

b = SetBuilder(1714, 'MongoDB 인덱스 3: 겹치는 인덱스 정리, 지우기 전에 숨기기, $or 의 갈래마다 인덱스, 중복 정리 뒤 고유 인덱스',
               '인덱스는 만들수록 쓰기·메모리 비용이 붙으니 정리도 필요합니다. 다른 인덱스의 앞부분과 같은 인덱스를 찾아 지우고, $indexStats 로 안 쓰는 인덱스를 찾아 지우기 전에 숨겨 보고, '
               '$or 조건이 통째로 컬렉션을 훑는 이유를 고치고, 중복 데이터를 정리한 뒤 고유 복합 인덱스로 다시 생기지 않게 합니다.',
               'linux-nosql', 'NoSQL·시계열', 188, 36, '🍃', DOCS, 1714)
b.use_case = '쌓이기만 한 MongoDB 인덱스를 근거를 갖고 정리하고, 지운 뒤 느려지는 사고 없이 숨겨서 먼저 시험하며, 중복 데이터를 막는 제약을 걸 수 있어요.'

b.choice('읽은 수로 보는 문제',
         '어떤 쿼리의 `explain("executionStats")` 가 `totalKeysExamined: 9800, totalDocsExamined: 9800, nReturned: 12` 입니다. 승인 단계는 `IXSCAN { status: 1 }` 입니다. 가장 알맞은 해석은?',
         '키를 읽은 만큼 문서도 읽었고, 돌려준 것은 그중 아주 일부입니다.',
         ['인덱스로 좁힌 뒤 남은 조건을 문서에서 걸러 냈다', '인덱스가 아예 쓰이지 않아 컬렉션 전체를 다 읽었다', '커버드 쿼리라서 문서를 하나도 읽지 않고 답했다', '정렬을 메모리에서 하느라 같은 키를 두 번씩 읽었다'], 0,
         'status 인덱스로 9800건을 골랐지만 나머지 조건(예: 고객·기간)은 문서를 읽어 걸렀고 12건만 남았습니다. 거른 조건까지 담은 복합 인덱스(같음 조건 → 정렬 → 범위)로 바꾸면 읽는 수가 nReturned 에 가까워집니다. '
         '승인 단계가 IXSCAN 이니 COLLSCAN 이 아니고, 문서를 읽었으니 커버드도 아니며, 메모리 정렬은 SORT 단계로 따로 보입니다.')
b.choice('지우기 전에 숨기는 이유',
         '6개월 동안 안 쓰인 듯한 인덱스를 지우려 합니다. `dropIndex` 대신 먼저 `hideIndex` 를 하는 이유로 가장 알맞은 것은?',
         '지운 인덱스를 되살리는 데 드는 시간을 생각해 보세요.',
         ['플래너에서만 빼 보고 느려지면 다시 만들지 않고 바로 되돌린다', '숨긴 인덱스는 쓰기 때 갱신되지 않아 바로 쓰기가 빨라진다', '숨기면 디스크와 메모리를 곧바로 돌려받아 크기를 잴 수 있다', '숨긴 인덱스는 고유 제약도 함께 꺼져 중복을 넣을 수 있다'], 0,
         '숨긴 인덱스는 실행 계획에서만 빠지고 계속 갱신되므로, 느려지는 쿼리가 있으면 `unhideIndex` 로 즉시 되돌립니다. 지운 뒤 다시 만들면 큰 컬렉션은 오래 걸립니다. '
         '숨겨도 쓰기 비용·저장 공간은 그대로이고, 고유 인덱스를 숨겨도 고유 제약은 계속 지켜집니다.')
b.choice('hint 를 쓸 때',
         '`find(...).hint({status: 1, created: -1})` 처럼 인덱스를 직접 지정하는 hint 에 대한 설명으로 맞는 것은?',
         'hint 가 플래너에게 "권고"인지 "강제"인지, 그리고 나중에 데이터 분포가 바뀌면 어떻게 되는지 생각해 보세요.',
         ['플래너가 잘못 고를 때 쓰지만 데이터가 바뀌어도 그 인덱스에 묶인다', 'hint 를 주면 그 인덱스를 새로 만들어 쓴 뒤 지워 준다', 'hint 는 권고일 뿐이라 플래너가 더 나은 인덱스를 찾으면 무시한다', 'hint 를 주면 결과를 캐시해 다음 같은 쿼리를 바로 돌려준다'], 0,
         'hint 는 플래너의 선택을 강제로 바꿉니다. 지정한 인덱스가 없으면 오류가 나고, 데이터 분포가 바뀌어 다른 인덱스가 나아져도 계속 그 인덱스를 씁니다. '
         '그래서 진단·임시 조치나 플래너 캐시 문제 확인에 쓰고, 근본적으로는 인덱스·쿼리 모양을 고칩니다. 결과를 캐시하는 기능은 없습니다(계획 캐시는 계획만 저장).')
b.fill('안 쓰는 인덱스 찾아 숨기기',
       '서버가 뜬 뒤 인덱스마다 몇 번 쓰였는지 보고, 안 쓰인 인덱스를 지우기 전에 숨깁니다. 빈칸을 채우세요.',
       '첫째는 인덱스 사용 통계를 내는 집계 단계, 둘째는 플래너에서만 빼는 메서드입니다.',
       'db.orders.aggregate([{ {0}: {} }, { $project: { name: 1, ops: "$accesses.ops" } }])\ndb.orders.{1}("region_1")',
       ['$indexStats', 'hideIndex', '$collStats', 'dropIndex', '$listIndexes', 'unhideIndex'], [0, 1],
       '`$indexStats` 는 인덱스마다 `accesses.ops`(쓰인 횟수)와 `since`(세기 시작한 때)를 줍니다. 노드마다 따로 세고 재시작하면 0 부터라, 복제셋이면 모든 노드에서 충분히 긴 기간을 봅니다. '
       '`hideIndex` 로 숨긴 뒤 문제가 없으면 `dropIndex` 합니다.')

# ---- 실습 1: 접두사가 겹치는 인덱스
JS1 = r'''
const st = ['paid', 'shipped', 'done', 'cancel'], rg = ['seoul', 'busan', 'jeju'];
const docs = [];
for (let i = 1; i <= 5000; i++) docs.push({ customerId: Math.floor(Math.random() * 800), status: st[Math.floor(Math.random() * 4)], region: rg[Math.floor(Math.random() * 3)],
  created: new Date(Date.UTC(2026, 0, 1) + Math.floor(Math.random() * 3e10)), amount: Math.floor(Math.random() * 100000), sku: 'S' + i, qty: 1 + Math.floor(Math.random() * 9) });
db.orders.insertMany(docs);
const ix = [
  [{ customerId: 1 }, {}], [{ customerId: 1, created: -1 }, {}],
  [{ status: 1 }, {}], [{ status: 1, created: -1 }, {}], [{ status: 1, created: -1, amount: 1 }, {}],
  [{ sku: 1 }, { unique: true }], [{ sku: 1, qty: 1 }, {}],
  [{ region: 1, created: 1 }, {}], [{ region: 1, created: -1, amount: 1 }, {}],
  [{ created: -1 }, {}],
];
for (let i = ix.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [ix[i], ix[j]] = [ix[j], ix[i]]; }
ix.forEach(([k, o]) => db.orders.createIndex(k, o));
'''
KEEP1 = ['{"_id":1}', '{"customerId":1,"created":-1}', '{"status":1,"created":-1,"amount":1}', '{"sku":1}', '{"sku":1,"qty":1}',
         '{"region":1,"created":1}', '{"region":1,"created":-1,"amount":1}', '{"created":-1}']
CHK1 = mq('''
const keep = %s.sort();
const got = db.orders.getIndexes().map(i => JSON.stringify(i.key)).sort();
const sku = db.orders.getIndexes().find(i => JSON.stringify(i.key) === '{"sku":1}');
print(JSON.stringify(got) === JSON.stringify(keep) && sku && sku.unique === true && db.orders.countDocuments() === 5000 ? 'OK' : 'NG ' + got.join(' '));
''' % json.dumps(KEEP1))
b.nt('다른 인덱스의 앞부분과 같은 인덱스 지우기',
     MONGO_NOTE + '\n\n`orders` 에 여러 사람이 그때그때 만든 인덱스가 10개 있어 쓰기가 느립니다. **다른 인덱스가 이미 대신할 수 있는 인덱스**만 지우세요.\n'
     '- 어떤 인덱스의 필드·방향이 다른 복합 인덱스의 **앞부분(접두사)** 과 똑같으면, 그 복합 인덱스가 같은 쿼리를 받아 줍니다.\n'
     '- 다만 **고유(unique)** 인덱스는 제약을 지키는 일을 하므로 남깁니다. 방향이 다른 것은 앞부분이 같다고 보지 않습니다.\n\n`_id` 인덱스와 데이터는 그대로 둡니다.',
     '`db.orders.getIndexes()` 의 `key` 를 나란히 놓고, 각 인덱스가 다른 인덱스 key 의 앞쪽 필드들과 이름·방향까지 같은지 보세요. 지우기는 `db.orders.dropIndex(이름)` 입니다.',
     "mongosh --quiet lab --eval 'db.orders.getIndexes().forEach(i => print(i.name, JSON.stringify(i.key), i.unique || \"\"))'\n"
     "mongosh --quiet lab --eval '[\"customerId_1\", \"status_1\", \"status_1_created_-1\"].forEach(n => db.orders.dropIndex(n)); db.orders.getIndexes().forEach(i => print(i.name))'\n\n"
     '# {status:1, created:-1, amount:1} 은 status 만, status+created 만 거는 쿼리도 받는다. sku_1 은 sku_1_qty_1 의 접두사지만 고유 제약이라 남기고, '
     '{region:1, created:1} 은 방향이 달라 남긴다(정렬 방향이 섞인 쿼리에 쓰인다). 실제로는 지우기 전에 숨겨서 먼저 확인한다(실습 2)',
     mongo_setup(JS1),
     [chk('겹치는 일반 인덱스 셋만 지워졌고 고유·방향 다른 인덱스는 남았다', CHK1 + ' | grep -qx OK')])

# ---- 실습 2: $indexStats → hideIndex
JS2 = r'''
const docs = [];
for (let i = 1; i <= 4000; i++) docs.push({ a: Math.floor(Math.random() * 500), b: Math.floor(Math.random() * 500), c: Math.floor(Math.random() * 500),
  d: Math.floor(Math.random() * 500), e: Math.floor(Math.random() * 500), f: Math.floor(Math.random() * 500) });
db.events.insertMany(docs);
const fs = ['a', 'b', 'c', 'd', 'e', 'f'];
fs.forEach(x => db.events.createIndex({ [x]: 1 }));
for (let i = fs.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [fs[i], fs[j]] = [fs[j], fs[i]]; }
const used = fs.slice(0, 2 + Math.floor(Math.random() * 3));
for (const x of used) for (let k = 0; k < 3 + Math.floor(Math.random() * 20); k++) db.events.find({ [x]: Math.floor(Math.random() * 500) }).toArray();
require('fs').writeFileSync('/var/tmp/.lab_unused', JSON.stringify(fs.filter(x => !used.includes(x)).map(x => x + '_1').sort()));
'''
CHK2 = mq(r'''
const unused = JSON.parse(require('fs').readFileSync('/var/tmp/.lab_unused', 'utf8'));
const ix = db.events.getIndexes();
const names = ix.map(i => i.name).sort();
const hidden = ix.filter(i => i.hidden === true).map(i => i.name).sort();
print(names.length === 7 && JSON.stringify(hidden) === JSON.stringify(unused) ? 'OK' : 'NG ' + names.length + ' hidden=' + hidden.join(','));
''')
CHK2_PLAN = mq(r'''
const unused = JSON.parse(require('fs').readFileSync('/var/tmp/.lab_unused', 'utf8'));
const f = unused[0].replace('_1', '');
const p = JSON.stringify(db.events.find({ [f]: 7 }).explain().queryPlanner.winningPlan);
print(p.includes('COLLSCAN') ? 'OK' : 'NG ' + p.slice(0, 120));
''')
b.nt('안 쓰는 인덱스를 찾아 지우기 전에 숨기기',
     MONGO_NOTE + '\n\n`events` 에는 필드 a~f 마다 인덱스가 하나씩 있습니다. 서버가 뜬 뒤 앱이 쿼리를 몇 번 돌렸는데, 그중 **한 번도 쓰이지 않은 인덱스**가 있습니다.\n\n'
     '인덱스 사용 통계로 쓰이지 않은 인덱스를 모두 찾아 **숨기세요**(지우지 않습니다). 쓰인 인덱스와 `_id` 인덱스는 숨기지 않습니다. '
     '통계를 보기 전에 다른 쿼리를 돌리면 숫자가 바뀌니 먼저 통계부터 보세요(바뀌었으면 문제를 다시 열면 됩니다).',
     '빈칸 문제의 집계 단계로 인덱스별 `accesses.ops` 를 봅니다. 숨긴 인덱스는 `getIndexes()` 에 `hidden: true` 로 보이고, 숨긴 필드로 찾으면 실행 계획이 COLLSCAN 이 됩니다.',
     "mongosh --quiet lab --eval 'db.events.aggregate([{$indexStats: {}}]).forEach(s => print(s.name, s.accesses.ops))'\n"
     "mongosh --quiet lab --eval 'db.events.aggregate([{$indexStats: {}}]).toArray().filter(s => s.name !== \"_id_\" && Number(s.accesses.ops) === 0).forEach(s => { db.events.hideIndex(s.name); print(\"hidden\", s.name) })'\n\n"
     '# 숨긴 동안 느려진 쿼리가 없는지 slow 로그·프로파일러로 지켜본 뒤 dropIndex 한다. accesses.ops 는 노드마다, 서버를 다시 띄우면 0 부터라 짧은 기간·한 노드만 보고 지우면 위험하다',
     mongo_setup(JS2),
     [chk('쓰이지 않은 인덱스만 숨겼고 지운 인덱스가 없다', CHK2 + ' | grep -qx OK'),
      chk('숨긴 인덱스의 필드로 찾으면 계획에서 빠진다', CHK2_PLAN + ' | grep -qx OK')])

# ---- 실습 3: $or 의 갈래마다 인덱스
JS3 = r'''
const docs = [];
for (let i = 1; i <= 8000; i++) docs.push({ _id: i, email: 'u' + i + '@ex.com', phone: '010' + String(10000000 + Math.floor(Math.random() * 89999999)),
  kakaoId: Math.random() < 0.5 ? 'k' + Math.floor(Math.random() * 1e9) : null, name: 'user' + i });
db.users.insertMany(docs);
db.users.createIndex({ email: 1 }, { unique: true });
const u = docs[Math.floor(Math.random() * docs.length)];
require('fs').writeFileSync('/var/tmp/.lab_q', JSON.stringify({ email: 'u' + (1 + Math.floor(Math.random() * 8000)) + '@ex.com', phone: u.phone, kakaoId: 'k' + Math.floor(Math.random() * 1e9) }));
'''
CHK3 = mq(r'''
const v = JSON.parse(require('fs').readFileSync('/var/tmp/.lab_q', 'utf8'));
const q = { $or: [{ email: v.email }, { phone: v.phone }, { kakaoId: v.kakaoId }] };
const e = db.users.find(q).explain('executionStats');
const p = JSON.stringify(e.queryPlanner.winningPlan);
const n = (p.match(/IXSCAN/g) || []).length;
const s = e.executionStats;
const ixs = db.users.getIndexes().length;
print(!p.includes('COLLSCAN') && n >= 3 && s.totalDocsExamined <= s.nReturned + 2 && ixs <= 4 ? 'OK' : 'NG ' + n + ' ' + s.totalDocsExamined + '/' + s.nReturned + ' ix=' + ixs);
''')
b.nt('$or 로 찾는 로그인이 전체를 훑을 때',
     MONGO_NOTE + '\n\n로그인 화면은 이메일·전화번호·카카오 id 가운데 무엇을 넣어도 사용자를 찾습니다.\n'
     "```\ndb.users.find({ $or: [{ email: '...' }, { phone: '...' }, { kakaoId: '...' }] })\n```\n"
     '`email` 에는 인덱스가 있는데도 이 쿼리는 늘 컬렉션 전체(COLLSCAN)를 읽습니다. explain 으로 확인하고, 이 쿼리가 **갈래마다 인덱스로** 풀려 맞는 문서만 읽게 고치세요. '
     '인덱스는 `_id` 포함 4개까지만 둡니다.',
     '`$or` 는 갈래마다 따로 계획을 세웁니다. 한 갈래라도 인덱스가 없으면 그 갈래 때문에 결국 전체를 읽어야 합니다. 세 필드를 한 복합 인덱스에 넣으면 갈래마다 쓸 수 있을까요?',
     "mongosh --quiet lab --eval 'db.users.createIndex({phone: 1}); db.users.createIndex({kakaoId: 1})'\n"
     "mongosh --quiet lab --eval 'const e = db.users.find({$or: [{email: \"u1@ex.com\"}, {phone: \"01012345678\"}, {kakaoId: \"k1\"}]}).explain(\"executionStats\");\n"
     "printjson(e.queryPlanner.winningPlan); print(e.executionStats.totalDocsExamined)'\n\n"
     '# 승인 계획은 OR(또는 FETCH 아래 OR) 밑에 IXSCAN 이 세 개다. 복합 인덱스 {email, phone, kakaoId} 하나로는 phone·kakaoId 갈래를 앞부분으로 받지 못한다. 갈래마다 맨 앞이 그 필드인 인덱스가 필요하다',
     mongo_setup(JS3),
     [chk('$or 의 세 갈래가 모두 인덱스로 풀리고 맞는 문서만 읽는다', CHK3 + ' | grep -qx OK')])

# ---- 실습 4: 중복 정리 뒤 고유 복합 인덱스
JS4 = r'''
const docs = [];
const keep = {};
let id = 1;
for (let i = 0; i < 3000; i++) {
  const u = 1 + Math.floor(Math.random() * 300), p = 1 + Math.floor(Math.random() * 200);
  const at = new Date(Date.UTC(2026, 0, 1) + Math.floor(Math.random() * 3e10));
  docs.push({ _id: id, userId: u, productId: p, rating: 1 + Math.floor(Math.random() * 5), at });
  const k = u + ':' + p;
  if (!keep[k] || keep[k].at < at) keep[k] = { id, at };
  id++;
}
db.reviews.insertMany(docs);
db.reviews.createIndex({ userId: 1 });
require('fs').writeFileSync('/var/tmp/.lab_keep', JSON.stringify(Object.values(keep).map(x => x.id).sort((a, b) => a - b)));
'''
CHK4 = mq(r'''
const keep = JSON.parse(require('fs').readFileSync('/var/tmp/.lab_keep', 'utf8'));
const ids = db.reviews.find({}, { _id: 1 }).toArray().map(d => d._id).sort((a, b) => a - b);
const ix = db.reviews.getIndexes().find(i => JSON.stringify(i.key) === '{"userId":1,"productId":1}' && i.unique === true);
let dup = false;
const one = db.reviews.findOne();
try { db.reviews.insertOne({ userId: one.userId, productId: one.productId, rating: 5, at: new Date() }); db.reviews.deleteOne({ userId: one.userId, productId: one.productId, _id: { $type: 'objectId' } }); } catch (e) { dup = e.code === 11000; }
print(JSON.stringify(ids) === JSON.stringify(keep) && ix && dup ? 'OK' : 'NG ' + ids.length + '/' + keep.length + ' ix=' + !!ix + ' dup=' + dup);
''')
b.nt('같은 상품에 두 번 쓴 리뷰 정리하고 다시 못 쓰게',
     MONGO_NOTE + '\n\n`reviews`(`{_id, userId, productId, rating, at}`)는 한 사람이 한 상품에 리뷰 하나만 쓰는 규칙인데, 앱 버그로 같은 (userId, productId) 리뷰가 여럿인 경우가 있습니다.\n'
     '1. (userId, productId) 마다 **`at` 이 가장 늦은 리뷰 하나만** 남기고 나머지를 지우세요(같은 시각은 없습니다).\n'
     '2. 앞으로 같은 (userId, productId) 리뷰가 **DB 에서 거절되게** 하세요.\n\n채점은 남은 리뷰 목록과, 같은 쌍으로 하나를 더 넣어 거절되는지 봅니다.',
     '고유 인덱스는 중복이 남아 있으면 만들어지지 않습니다(E11000). 먼저 `$group` 으로 쌍마다 남길 `_id` 를 고르세요(`$sort` 뒤 `$first`). 지울 것은 "남길 목록에 없는 것" 입니다.',
     "mongosh --quiet lab --eval '\n"
     'const keep = db.reviews.aggregate([{$sort: {at: -1}}, {$group: {_id: {u: \"$userId\", p: \"$productId\"}, id: {$first: \"$_id\"}}}]).toArray().map(x => x.id);\n'
     'print(db.reviews.deleteMany({_id: {$nin: keep}}).deletedCount);\n'
     "db.reviews.createIndex({userId: 1, productId: 1}, {unique: true})'\n\n"
     '# 고유 복합 인덱스는 필드 조합이 겹치지 않게 지킨다. 앱의 "있으면 안 넣기" 검사는 동시에 두 요청이 오면 둘 다 통과하니, 마지막 방어선은 DB 제약이다. 이 인덱스는 userId 만 거는 쿼리도 받으니 userId_1 은 이제 겹친다(실습 1)',
     mongo_setup(JS4),
     [chk('쌍마다 가장 늦은 리뷰만 남았고 같은 쌍을 다시 넣으면 거절된다', CHK4 + ' | grep -qx OK')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    6: EX + '''# 인덱스마다 쓰인 횟수를 본다
mongosh --quiet lab --eval 'db.events.aggregate([{$indexStats: {}}]).forEach(s => print(s.name, s.accesses.ops))'

# 0 인 인덱스를 하나씩 모두 숨긴다(_id_ 는 빼고). 몇 개인지는 문제를 열 때마다 다르다
mongosh --quiet lab --eval 'db.events.hideIndex("b_1")'
mongosh --quiet lab --eval 'db.events.hideIndex("d_1")'
mongosh --quiet lab --eval 'db.events.hideIndex("c_1")'

# 숨긴 동안 느려진 쿼리가 없는지 slow 로그·프로파일러로 지켜본 뒤 dropIndex 한다. accesses.ops 는 노드마다, 서버를 다시 띄우면 0 부터라 짧은 기간·한 노드만 보고 지우면 위험하다''',
})

if __name__ == '__main__':
    preview(b)
