import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, MONGO_NOTE, put, mongo_setup, mq
# 세트 1692: NoSQL·시계열 단원 188(MongoDB 인덱스와 explain) 첫 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md (2026-12-17 Jiho "진행").
# 샌드박스 linux-nosql: mongo-lab-start(단일 서버). 데이터는 8,000건 안팎(명세: 10k 이하로 nosql 등급 1GiB 안).
# 채점은 실행 시간이 아니라 explain('executionStats') 의 단계(COLLSCAN·IXSCAN·SORT·FETCH)와 totalDocsExamined·totalKeysExamined 로 본다.
#   채점 쿼리는 문제 글에 적힌 그대로 채점 쪽에서 다시 실행한다. 학습자는 인덱스만 만들면 된다.
# 실제로 확인한 것(8.0): {status, created} 인덱스에서 status 같음 + created 정렬 + amount 범위면 SORT 단계가 없다(ESR).
#   찾는 필드와 돌려줄 필드가 모두 인덱스에 있고 _id 를 빼면 totalDocsExamined 0(커버드 쿼리).
#   unique + partialFilterExpression 이면 조건 밖 문서는 중복이 허용된다.

DOCS = [{"title": "MongoDB 매뉴얼: Explain Results", "url": "https://www.mongodb.com/docs/manual/reference/explain-results/"},
        {"title": "MongoDB 매뉴얼: The ESR (Equality, Sort, Range) Guideline", "url": "https://www.mongodb.com/docs/manual/tutorial/equality-sort-range-guideline/"},
        {"title": "MongoDB 매뉴얼: Partial Indexes", "url": "https://www.mongodb.com/docs/manual/core/index-partial/"}]

ORDERS = r'''
const pick = a => a[Math.floor(Math.random() * a.length)];
const st = ['paid', 'paid', 'paid', 'shipped', 'shipped', 'cancelled', 'pending'];
const docs = [];
for (let i = 1; i <= 8000; i++) {
  docs.push({ _id: i, customer: 'c' + String(1 + Math.floor(Math.random() * 2000)).padStart(4, '0'), status: pick(st),
              amount: (1 + Math.floor(Math.random() * 500)) * 100, created: new Date(Date.UTC(2026, 10, 1) + Math.floor(Math.random() * 30 * 86400000)),
              note: 'x'.repeat(40) });
}
db.orders.insertMany(docs);
'''
# 채점 JS 공통: 실행 계획의 단계 이름을 모두 모은다
STAGES = r'''
const stages = p => !p ? [] : [p.stage].concat(stages(p.inputStage), ...(p.inputStages || []).map(stages));
'''

b = SetBuilder(1692, 'MongoDB 인덱스 1: explain 읽기, 복합 인덱스 순서(ESR), 커버드 쿼리, 부분 고유 인덱스',
               '느린 MongoDB 쿼리를 explain 으로 들여다보고 인덱스로 고칩니다. 전체를 훑는지(COLLSCAN), 메모리에서 정렬하는지(SORT), 문서를 몇 개나 읽는지 숫자로 확인하고, '
               '같음·정렬·범위 순서로 복합 인덱스를 만들고, 문서를 아예 읽지 않는 커버드 쿼리를 만들고, 조건에 맞는 문서에만 고유 제약을 겁니다.',
               'linux-nosql', 'NoSQL·시계열', 188, 30, '🔎', DOCS, 1692)
b.use_case = 'MongoDB 슬로 쿼리를 explain 으로 원인을 찾아 알맞은 인덱스를 만들고, 그 인덱스가 실제로 쓰이는지 숫자로 확인할 수 있어요.'

b.choice('explain 에서 먼저 볼 숫자',
         "`db.orders.find({customer: 'c0042'}).explain('executionStats')` 결과가 nReturned 3, totalKeysExamined 0, totalDocsExamined 8000, 단계 COLLSCAN 입니다. 뜻으로 맞는 것은?",
         '돌려준 문서 수와 읽은 문서 수를 비교하고, 인덱스 키를 하나라도 봤는지 보세요.',
         ['인덱스 없이 8000건을 다 읽어 3건을 찾았다', '인덱스로 3건만 읽어 빠르게 찾았다', '결과가 캐시에 있어 문서를 읽지 않았다', '인덱스 키 8000개를 읽고 문서는 3건만 읽었다'], 0,
         'COLLSCAN 은 컬렉션 전체를 훑는다는 뜻이고 totalKeysExamined 0 은 인덱스를 쓰지 않았다는 뜻입니다. 이상적인 쿼리는 totalKeysExamined·totalDocsExamined 가 nReturned 와 비슷합니다. '
         '`{customer: 1}` 인덱스를 만들면 IXSCAN → FETCH 로 3건만 읽습니다.')
b.choice('복합 인덱스의 필드 순서',
         "자주 쓰는 쿼리가 `find({status: 'paid', amount: {$gte: 10000}}).sort({created: -1})` 입니다. MongoDB 의 ESR 지침에 맞는 복합 인덱스는?",
         'E(같음 조건), S(정렬), R(범위 조건) 순서입니다.',
         ['{status: 1, created: -1, amount: 1}', '{amount: 1, status: 1, created: -1}', '{created: -1, amount: 1, status: 1}', '{status: 1, amount: 1, created: -1}'], 0,
         '같음 조건(status)을 맨 앞에 두면 범위가 크게 좁혀지고, 다음에 정렬 필드(created)를 두면 인덱스 순서대로 읽어 메모리 정렬(SORT 단계)이 없어집니다. '
         '범위 조건(amount)은 마지막에 두어 인덱스 안에서 걸러 냅니다. 범위를 정렬보다 앞에 두면 범위 안의 여러 값이 섞여 정렬 순서가 깨지므로 SORT 단계가 생깁니다.')
b.choice('인덱스가 많을 때의 비용',
         '쓰기가 아주 많은 컬렉션에 "혹시 몰라" 인덱스를 12개 만들었습니다. 생기는 문제로 가장 알맞은 것은?',
         '문서를 하나 넣을 때 무엇을 함께 갱신해야 하는지 생각해 보세요.',
         ['쓸 때마다 모든 인덱스를 고쳐 쓰기가 느려진다', '인덱스가 많을수록 읽기가 느려지기만 한다', '인덱스 수만큼 컬렉션의 문서가 복제된다', '12개를 넘으면 MongoDB 가 인덱스를 거부한다'], 0,
         '문서를 넣고·바꾸고·지울 때마다 관련 인덱스를 모두 갱신하므로 쓰기 비용과 메모리 사용이 늘어납니다. 플래너가 고를 후보도 많아집니다. '
         '`$indexStats` 로 거의 쓰이지 않는 인덱스를 찾아 지우고, 비슷한 인덱스는 앞부분이 겹치는 복합 인덱스 하나로 합칩니다(한 컬렉션 한도는 64개).')
b.fill('실행 통계와 인덱스 만들기',
       '쿼리가 실제로 몇 건을 읽었는지 보고, 필요한 인덱스를 만듭니다. 빈칸을 채우세요.',
       'explain 에 줄 상세 수준 이름(실제로 실행한 통계)과 인덱스를 만드는 메서드입니다.',
       "db.orders.find({customer: 'c0042'}).explain('{0}')\n\ndb.orders.{1}({customer: 1})",
       ['executionStats', 'createIndex', 'queryPlanner', 'ensureKey', 'allPlansExecution', 'addIndex'], [0, 1],
       "`explain('executionStats')` 는 쿼리를 실제로 돌려 nReturned·totalKeysExamined·totalDocsExamined·executionTimeMillis 를 보여 줍니다. 기본값 `queryPlanner` 는 계획만 보여 줍니다. "
       '`createIndex({필드: 1})` 로 오름차순 인덱스를 만듭니다(단일 필드는 방향이 상관없음).')

# ---- 실습 1: COLLSCAN 을 IXSCAN 으로
JS1 = ORDERS + r'''
const c = db.orders.aggregate([{ $group: { _id: '$customer', n: { $sum: 1 } } }, { $match: { n: { $gte: 4 } } }, { $sample: { size: 1 } }]).toArray()[0]._id;
require('fs').writeFileSync('/srv/lab/customer.txt', c + '\n');
'''
CHK1 = STAGES + r'''
const c = require('fs').readFileSync('/srv/lab/customer.txt', 'utf8').trim();
const e = db.orders.find({ customer: c }).explain('executionStats');
const s = stages(e.executionStats.executionStages);
const r = e.executionStats;
print(!s.includes('COLLSCAN') && s.includes('IXSCAN') && r.totalDocsExamined === r.nReturned && r.nReturned > 0 ? 'OK' : 'NG ' + s.join('>') + ' ' + r.totalDocsExamined + '/' + r.nReturned);
'''
b.nt('전체를 훑는 고객 조회 고치기',
     MONGO_NOTE + '\n\n`orders` 에 주문 8,000건이 있습니다(`{_id, customer, status, amount, created, note}`). 다음 쿼리가 느립니다(고객 이름은 `/srv/lab/customer.txt`):\n'
     "```\ndb.orders.find({customer: '고객'})\n```\n"
     "먼저 `.explain('executionStats')` 로 왜 느린지 확인하고, 이 쿼리가 **돌려주는 문서만 읽도록** 인덱스를 만드세요(totalDocsExamined = nReturned).",
     "explain 결과의 `executionStats.executionStages.stage`, `totalDocsExamined`, `nReturned` 를 보세요. `--eval` 에서는 `printjson(...)` 이나 `.executionStats` 처럼 필요한 부분만 찍으면 읽기 쉽습니다.",
     "C=$(cat /srv/lab/customer.txt)\n"
     "mongosh --quiet lab --eval \"const r = db.orders.find({customer: '$C'}).explain('executionStats').executionStats; print(r.executionStages.stage, r.totalDocsExamined, r.nReturned)\"   # COLLSCAN 8000 n\n"
     "mongosh --quiet lab --eval 'db.orders.createIndex({customer: 1})'\n"
     "mongosh --quiet lab --eval \"const r = db.orders.find({customer: '$C'}).explain('executionStats').executionStats; print(r.executionStages.stage, r.executionStages.inputStage.stage, r.totalDocsExamined, r.nReturned)\"   # FETCH IXSCAN n n\n\n"
     '# 인덱스가 없으면 조건에 맞는 문서가 몇 개든 전체를 읽는다. 읽은 수와 돌려준 수를 비교하는 습관을 들인다',
     mongo_setup(JS1),
     [chk('고객 조회가 인덱스로 돌려줄 문서만 읽는다', mq(CHK1) + ' | grep -qx OK')])

# ---- 실습 2: ESR 복합 인덱스
JS2 = ORDERS + r'''
const S = ['paid', 'shipped'][Math.floor(Math.random() * 2)], A = (300 + Math.floor(Math.random() * 100)) * 100;
require('fs').writeFileSync('/srv/lab/query.txt', `status=${S} min_amount=${A}\n`);
db.orders.createIndex({ amount: 1 });
'''
CHK2 = STAGES + r'''
const t = require('fs').readFileSync('/srv/lab/query.txt', 'utf8');
const S = t.match(/status=(\S+)/)[1], A = +t.match(/min_amount=(\d+)/)[1];
const e = db.orders.find({ status: S, amount: { $gte: A } }).sort({ created: -1 }).limit(20).explain('executionStats');
const r = e.executionStats, s = stages(r.executionStages);
const ix = JSON.stringify(e.queryPlanner.winningPlan);
print(!s.includes('SORT') && !s.includes('COLLSCAN') && s.includes('IXSCAN') && /"status"/.test(ix) && r.totalKeysExamined < 300 ? 'OK' : 'NG ' + s.join('>') + ' keys=' + r.totalKeysExamined);
'''
b.nt('메모리 정렬 없는 최신 주문 목록',
     MONGO_NOTE + '\n\n관리 화면이 다음 쿼리를 계속 부릅니다(값은 `/srv/lab/query.txt`):\n'
     "```\ndb.orders.find({status: '상태', amount: {$gte: 최소금액}}).sort({created: -1}).limit(20)\n```\n"
     '지금은 `amount` 인덱스만 있어 많은 키를 읽고 메모리에서 정렬합니다. 인덱스를 만들어 실행 계획에 **SORT 단계가 없고**, 읽는 인덱스 키가 **300개 미만**이 되게 하세요. '
     '기존 인덱스는 지우지 않아도 됩니다.',
     '같음(Equality) → 정렬(Sort) → 범위(Range) 순서로 복합 인덱스를 만들어 보세요. explain 의 `winningPlan` 에서 어떤 인덱스(`indexName`)를 골랐는지, SORT 단계가 있는지 확인합니다.',
     "S=$(sed -E 's/.*status=([^ ]+).*/\\1/' /srv/lab/query.txt); A=$(sed -E 's/.*min_amount=([0-9]+).*/\\1/' /srv/lab/query.txt)\n"
     "mongosh --quiet lab --eval 'db.orders.createIndex({status: 1, created: -1, amount: 1})'\n"
     "mongosh --quiet lab --eval \"const e = db.orders.find({status: '$S', amount: {\\$gte: $A}}).sort({created: -1}).limit(20).explain('executionStats'); "
     "print(e.queryPlanner.winningPlan.inputStage.indexName || e.queryPlanner.winningPlan.inputStage.stage, e.executionStats.totalKeysExamined)\"   # status_1_created_-1_amount_1 20 쯤\n"
     '# {status, amount, created} 순서면 amount 범위 안에서 created 가 섞여 SORT 가 다시 생긴다. limit 20 이면 정렬 순서대로 읽다가 20건에서 멈춘다',
     mongo_setup(JS2),
     [chk('SORT 없이 적은 키만 읽는다', mq(CHK2) + ' | grep -qx OK')])

# ---- 실습 3: 커버드 쿼리
JS3 = ORDERS + r'''
const S = ['shipped', 'cancelled', 'pending'][Math.floor(Math.random() * 3)];
require('fs').writeFileSync('/srv/lab/status.txt', S + '\n');
'''
CHK3 = r'''
const S = require('fs').readFileSync('/srv/lab/status.txt', 'utf8').trim();
const e = db.orders.find({ status: S }, { _id: 0, status: 1, amount: 1 }).explain('executionStats');
const r = e.executionStats;
const out = require('fs').existsSync('/srv/lab/sum.txt') ? require('fs').readFileSync('/srv/lab/sum.txt', 'utf8').trim() : '';
const sum = db.orders.aggregate([{ $match: { status: S } }, { $group: { _id: null, s: { $sum: '$amount' } } }]).toArray()[0].s;
print(r.totalDocsExamined === 0 && r.nReturned > 0 ? (out === String(sum) ? 'OK' : 'SUM') : 'NG docs=' + r.totalDocsExamined);
'''
b.nt('문서를 읽지 않고 답하는 쿼리 만들기',
     MONGO_NOTE + '\n\n정산 배치가 상태별 금액만 읽습니다(상태는 `/srv/lab/status.txt`):\n'
     "```\ndb.orders.find({status: '상태'}, {_id: 0, status: 1, amount: 1})\n```\n"
     '이 쿼리가 **문서를 하나도 읽지 않고 인덱스만으로** 답하게 인덱스를 만드세요(totalDocsExamined 0). '
     '그리고 이 쿼리 결과의 `amount` 합계를 `/srv/lab/sum.txt` 에 숫자만 적으세요.',
     '찾는 조건의 필드와 돌려줄 필드가 모두 인덱스 안에 있으면 FETCH 없이 끝납니다(커버드 쿼리). `_id` 를 빼는 이유도 생각해 보세요.',
     "S=$(cat /srv/lab/status.txt)\n"
     "mongosh --quiet lab --eval 'db.orders.createIndex({status: 1, amount: 1})'\n"
     "mongosh --quiet lab --eval \"const r = db.orders.find({status: '$S'}, {_id: 0, status: 1, amount: 1}).explain('executionStats').executionStats; print(r.executionStages.stage, r.totalDocsExamined)\"   # PROJECTION_COVERED 0\n"
     "mongosh --quiet lab --eval \"let s = 0; db.orders.find({status: '$S'}, {_id: 0, status: 1, amount: 1}).forEach(d => s += d.amount); print(s)\" > /srv/lab/sum.txt\n\n"
     '# _id 는 이 인덱스에 없으므로 투영에서 빼지 않으면 문서를 읽으러(FETCH) 간다',
     mongo_setup(JS3),
     [chk('문서를 읽지 않고(totalDocsExamined 0) 답한다', mq(CHK3) + ' | grep -qE "^(OK|SUM)$"'),
      chk('금액 합계가 맞다', mq(CHK3) + ' | grep -qx OK')])

# ---- 실습 4: 부분 고유 인덱스
JS4 = r'''
const docs = [];
const n = 300 + Math.floor(Math.random() * 100);
for (let i = 1; i <= n; i++) docs.push({ _id: i, email: 'u' + i + '@ex.com', active: true });
// 탈퇴한(active false) 계정: 같은 이메일이 활성 계정이나 다른 탈퇴 계정과 겹친다
const k = 20 + Math.floor(Math.random() * 20);
for (let j = 0; j < k; j++) docs.push({ _id: n + 1 + j, email: 'u' + (1 + Math.floor(Math.random() * 30)) + '@ex.com', active: false });
db.users.insertMany(docs);
require('fs').writeFileSync('/var/tmp/.lab_n', String(docs.length));
'''
CHK4 = r'''
const n = +require('fs').readFileSync('/var/tmp/.lab_n', 'utf8');
let ok = db.users.countDocuments() === n;
const t = 'probe' + Date.now() + '@ex.com';
const tryIns = d => { try { db.users.insertOne(d); return true; } catch (e) { return false; } };
const a = tryIns({ _id: 'p1', email: t, active: true });
const b = tryIns({ _id: 'p2', email: t, active: true });       // 활성끼리 중복: 막혀야 한다
const c = tryIns({ _id: 'p3', email: t, active: false });      // 탈퇴 계정: 들어가야 한다
db.users.deleteMany({ _id: { $in: ['p1', 'p2', 'p3'] } });
print(ok && a && !b && c ? 'OK' : 'NG ' + [ok, a, b, c].join(','));
'''
b.nt('탈퇴한 사람 이메일은 다시 쓸 수 있는 고유 제약',
     MONGO_NOTE + '\n\n`users` 의 문서는 `{_id, email, active}` 입니다. 탈퇴하면 문서를 지우지 않고 `active: false` 로 둡니다. 규칙은 이렇습니다:\n'
     '- **활성(active: true)** 계정끼리는 email 이 겹치면 안 된다.\n- 탈퇴 계정은 email 이 겹쳐도 된다(같은 사람이 탈퇴 후 다시 가입).\n\n'
     '이 규칙을 DB 가 지키게 인덱스를 만드세요. 기존 문서는 지우거나 고치지 마세요. 채점은 같은 email 로 활성 계정 둘(두 번째가 막혀야 함)과 탈퇴 계정 하나(들어가야 함)를 넣어 봅니다.',
     '`{email: 1}` 에 `unique: true` 만 걸면 지금 데이터의 탈퇴 계정 중복 때문에 만들어지지 않습니다. 인덱스에 들어갈 문서를 조건으로 고르는 옵션이 있습니다.',
     "mongosh --quiet lab --eval 'db.users.createIndex({email: 1}, {unique: true})'   # E11000 duplicate key 로 실패\n"
     "mongosh --quiet lab --eval 'db.users.createIndex({email: 1}, {unique: true, partialFilterExpression: {active: true}})'\n"
     "mongosh --quiet lab --eval 'db.users.insertOne({email: \"u1@ex.com\", active: true})'   # 막힌다\n\n"
     '# 부분 인덱스는 조건에 맞는 문서만 담는다. 고유 제약도 그 문서끼리만 걸린다. 쿼리가 이 인덱스를 쓰려면 쿼리 조건에 active: true 가 들어 있어야 한다',
     mongo_setup(JS4),
     [chk('활성 계정만 이메일이 고유하다', mq(CHK4) + ' | grep -qx OK')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: EX + '''cat /srv/lab/customer.txt

# 8000건을 모두 읽고 몇 건만 돌려준다
mongosh --quiet lab --eval 'const s = db.orders.find({customer: "c0778"}).explain("executionStats").executionStats; print(s.totalDocsExamined, s.nReturned)'

# 조건에 쓰는 필드에 인덱스를 만들면 읽은 수와 돌려준 수가 같아진다
mongosh --quiet lab --eval 'db.orders.createIndex({customer: 1})'
mongosh --quiet lab --eval 'const s = db.orders.find({customer: "c0778"}).explain("executionStats").executionStats; print(s.totalDocsExamined, s.nReturned)'

# 인덱스가 없으면 조건에 맞는 문서가 몇 개든 전체를 읽는다. 읽은 수와 돌려준 수를 비교하는 습관을 들인다''',
    6: EX + '''cat /srv/lab/query.txt

# 같음 조건(status), 정렬(created), 범위 조건(amount) 순서로 둔다
mongosh --quiet lab --eval 'db.orders.createIndex({status: 1, created: -1, amount: 1})'

# 고른 계획(winningPlan)에 SORT 가 없고 마지막 줄의 읽은 키 수가 300 보다 작은지 본다
mongosh --quiet lab --eval '
const e = db.orders.find({status: "shipped", amount: {$gte: 30300}}).sort({created: -1}).limit(20).explain("executionStats");
printjson(e.queryPlanner.winningPlan);
print(e.executionStats.totalKeysExamined);'

# {status, amount, created} 순서면 amount 범위 안에서 created 가 섞여 SORT 가 다시 생긴다. limit 20 이면 정렬 순서대로 읽다가 20건에서 멈춘다''',
    7: EX + '''cat /srv/lab/status.txt

# 조건(status)과 돌려줄 값(amount)이 모두 인덱스에 있으면 문서를 읽지 않는다
mongosh --quiet lab --eval 'db.orders.createIndex({status: 1, amount: 1})'
mongosh --quiet lab --eval 'db.orders.find({status: "shipped"}, {_id: 0, status: 1, amount: 1}).explain("executionStats").executionStats.totalDocsExamined'

# 합계를 구한다
mongosh --quiet lab --eval 'let sum = 0; db.orders.find({status: "shipped"}, {_id: 0, status: 1, amount: 1}).forEach(d => sum += d.amount); print(sum)' > /srv/lab/sum.txt
cat /srv/lab/sum.txt

# _id 는 이 인덱스에 없으므로 투영에서 빼지 않으면 문서를 읽으러(FETCH) 간다''',
})

if __name__ == '__main__':
    preview(b)
