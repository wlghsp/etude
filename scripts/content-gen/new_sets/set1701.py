import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, MONGO_NOTE, MONGO_DOCS, put, mongo_setup, mq
# 세트 1701: NoSQL·시계열 단원 187(MongoDB 문서 모델과 CRUD) 두 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-17 Jiho "계속 진행"(단원마다 두 번째 세트).
# 1691 은 find 조건·updateMany·$elemMatch·포함 모델이었다. 여기서는 upsert 카운터, arrayFilters 로 배열 안 일부만 고치기,
#   중복이 섞인 일괄 넣기(ordered: false), findOneAndUpdate 로 작업 하나를 원자적으로 가져가기.
# 기대값은 setup 의 mongosh 가 만든다(원본 사본 컬렉션 *_before 또는 /var/tmp/.lab_*). 채점 JS 는 mq() 로 base64 로 넘긴다.

DOCS = MONGO_DOCS + [{"title": "MongoDB 매뉴얼: Upsert", "url": "https://www.mongodb.com/docs/manual/reference/method/db.collection.updateOne/#upsert"},
                     {"title": "MongoDB 매뉴얼: arrayFilters ($[<identifier>])", "url": "https://www.mongodb.com/docs/manual/reference/operator/update/positional-filtered/"},
                     {"title": "MongoDB 매뉴얼: findOneAndUpdate", "url": "https://www.mongodb.com/docs/manual/reference/method/db.collection.findOneAndUpdate/"}]


def retry_setup(js):
    """무작위 데이터가 조건을 못 맞추면 JS 가 throw 하고 다시 만든다(1691 과 같은 방식)"""
    return mongo_setup('', after=put('/var/tmp/.s.js', js) + '\nfor k in 1 2 3 4 5 6 7 8 9 10; do mongosh --quiet lab --eval "db.dropDatabase()" >/dev/null; '
                       'mongosh --quiet lab /var/tmp/.s.js >/dev/null 2>&1 && break; [ $k -lt 10 ] || exit 1; done\nrm -f /var/tmp/.s.js\n')


b = SetBuilder(1701, 'MongoDB 문서 2: upsert 카운터, 배열 안 일부만 고치기, 중복 섞인 일괄 넣기, 작업 원자적으로 가져가기',
               'MongoDB 쓰기에서 자주 쓰는 네 가지 기술을 익힙니다. 없으면 만들고 있으면 더하는 upsert, 배열 안에서 조건에 맞는 원소만 고치는 arrayFilters, '
               '일부가 실패해도 나머지는 넣는 일괄 쓰기, 여러 작업자가 같은 작업을 집지 않게 하는 findOneAndUpdate 입니다.',
               'linux-nosql', 'NoSQL·시계열', 187, 25, '✍️', DOCS, 1701)
b.use_case = '조회수 집계, 주문 안 품목 상태 변경, 대량 데이터 적재, 작업 큐처럼 실제 서비스의 쓰기 코드를 MongoDB 로 안전하게 짤 수 있어요.'

b.choice('읽고 나서 쓰면 생기는 일',
         '조회수를 `doc = findOne({_id}); doc.count += 1; replaceOne({_id}, doc)` 로 올립니다. 요청이 동시에 몰리면?',
         '두 요청이 같은 값을 읽은 뒤 각자 +1 해서 씁니다.',
         ['동시에 더한 횟수 일부가 사라져 적게 센다', '두 번째 쓰기가 오류로 거부된다', 'MongoDB 가 자동으로 순서대로 처리한다', '문서가 두 개로 복제되어 남는다'], 0,
         '읽고-고치고-쓰기는 사이에 다른 쓰기가 끼어 갱신 손실이 납니다. `updateOne({_id}, {$inc: {count: 1}}, {upsert: true})` 는 서버가 한 문서 안에서 원자적으로 더하므로 빠지지 않습니다. '
         '조건부 갱신이 필요하면 필터에 이전 값(버전 필드)을 넣어 낙관적 잠금을 합니다.')
b.choice('배열에서 조건에 맞는 원소 모두 고치기',
         '`items` 배열에서 `sku` 가 "A1" 인 원소가 여러 개일 수 있습니다. 그 원소들의 `status` 만 모두 바꾸려면?',
         '`$` 하나는 처음 맞은 원소 하나만 가리킵니다.',
         ['$[el] 과 arrayFilters 로 맞는 원소를 고른다', 'items.$.status 를 updateMany 로 고친다', 'items.status 를 $set 으로 한 번에 바꾼다', '배열을 통째로 읽고 고쳐 다시 덮어쓴다'], 0,
         '`$[식별자]` 와 `arrayFilters` 는 조건에 맞는 원소 모두를 가리킵니다. `items.$` 는 문서마다 처음 맞은 원소 하나뿐이고, `items.status` 에 $set 하면 오류가 납니다. '
         '통째로 덮어쓰기는 동시에 다른 원소를 고친 쓰기를 지웁니다.')
b.choice('일괄 넣기 도중 중복 키 오류',
         '`insertMany(10만 건)` 중 3번째 문서가 중복 `_id` 로 실패했습니다. 기본 설정(ordered: true)이면 결과는?',
         '"순서대로" 넣으라는 뜻은 앞이 실패하면 멈춘다는 뜻이기도 합니다.',
         ['앞 2건만 들어가고 나머지는 넣지 않는다', '실패한 1건만 빼고 모두 들어간다', '10만 건이 모두 되돌려진다', '중복 문서가 새 _id 로 바뀌어 들어간다'], 0,
         'ordered: true 는 순서대로 넣다가 첫 오류에서 멈추고, 이미 들어간 것은 그대로 둡니다(트랜잭션이 아님). `ordered: false` 면 실패한 것만 빼고 계속 넣고, 오류 목록을 한꺼번에 돌려줍니다. '
         '다시 돌려도 안전하게 하려면 중복 오류(코드 11000)는 무시하거나 upsert 로 넣습니다.')
b.fill('작업 하나를 원자적으로 가져가기',
       '대기 중인 작업 중 우선순위가 가장 높은 것 하나를 "실행 중" 으로 바꾸면서 바뀐 문서를 돌려받습니다. 빈칸을 채우세요.',
       '찾기와 고치기를 한 번에 하는 메서드, 그리고 바뀐 뒤 문서를 돌려받는 옵션 값입니다.',
       'db.jobs.{0}({status: "pending"}, {$set: {status: "running"}}, {sort: {priority: -1}, returnDocument: "{1}"})',
       ['findOneAndUpdate', 'after', 'updateOne', 'before', 'findAndModify', 'new'], [0, 1],
       '`findOneAndUpdate` 는 고를 문서를 찾고 고치는 일을 한 문서 단위로 원자적으로 해서, 작업자 둘이 같은 작업을 집지 않습니다. 기본은 고치기 **전** 문서를 돌려주므로 `returnDocument: "after"` 를 줍니다. '
       '`findAndModify` 는 옛 이름의 명령으로 옵션 이름(new: true)이 다릅니다.')

# ---- 실습 1: upsert 카운터
JS1 = r'''
const pages = ['/home', '/cart', '/item', '/search', '/event'];
const days = ['2026-12-01', '2026-12-02', '2026-12-03'];
const pick = a => a[Math.floor(Math.random() * a.length)];
const exp = {};
// 이미 있는 집계: 일부 (page, day) 만
for (const p of pages) for (const d of days) if (Math.random() < 0.4) {
  const c = 1 + Math.floor(Math.random() * 50);
  db.page_views.insertOne({ page: p, day: d, count: c }); exp[p + '|' + d] = c;
}
const lines = [];
for (let i = 0; i < 60 + Math.floor(Math.random() * 40); i++) { const p = pick(pages), d = pick(days); lines.push(p + ' ' + d); exp[p + '|' + d] = (exp[p + '|' + d] || 0) + 1; }
const before = db.page_views.countDocuments();
if (before < 2 || Object.keys(exp).length - before < 2) throw new Error('retry');
db.page_views.createIndex({ page: 1, day: 1 }, { unique: true });
require('fs').writeFileSync('/srv/lab/views.txt', lines.join('\n') + '\n');
require('fs').writeFileSync('/var/tmp/.lab_ans', Object.keys(exp).sort().map(k => k + ' ' + exp[k]).join('\n'));
'''
CHK1 = r'''
const exp = require('fs').readFileSync('/var/tmp/.lab_ans', 'utf8').trim();
const got = db.page_views.find().toArray().map(d => d.page + '|' + d.day + ' ' + d.count).sort().join('\n');
print(got === exp ? 'OK' : 'NG');
'''
b.nt('조회 기록을 upsert 로 더하기',
     MONGO_NOTE + '\n\n`page_views` 컬렉션에는 페이지·날짜별 조회수 `{page, day, count}` 가 일부 이미 쌓여 있습니다((page, day) 고유 인덱스 있음). '
     '`/srv/lab/views.txt` 에는 새로 들어온 조회가 한 줄에 하나씩 `페이지 날짜` 로 있습니다.\n\n'
     '새 조회를 모두 반영하세요. 이미 있는 (page, day) 는 count 를 **더하고**, 없는 것은 새로 만듭니다. 다른 필드나 문서를 더 만들지 마세요.',
     '`updateOne({page, day}, {$inc: {count: 1}}, {upsert: true})` 는 없으면 필터의 값으로 문서를 만든 뒤 더합니다. 줄이 많으면 mongosh 스크립트 안에서 파일을 읽어(`fs.readFileSync`) 반복하세요.',
     "mongosh --quiet lab --eval \"\nfor (const l of require('fs').readFileSync('/srv/lab/views.txt', 'utf8').trim().split('\\n')) {\n"
     "  const [page, day] = l.split(' ');\n  db.page_views.updateOne({ page, day }, { \\$inc: { count: 1 } }, { upsert: true });\n}\n"
     "db.page_views.find({}, {_id: 0}).sort({page: 1, day: 1}).forEach(d => print(JSON.stringify(d)))\"\n\n"
     '# 같은 (page, day) 를 셀 때마다 읽고 쓰지 않는다. 같은 키로 동시에 처음 upsert 하면 둘 다 넣으려 할 수 있는데, 고유 인덱스가 둘째를 막고 서버가(4.2 부터, 필터가 고유 키와 같으면) 한 번 다시 시도해 갱신으로 바꾼다. '
     '여러 줄을 묶어 bulkWrite 로 보내면 왕복이 준다',
     retry_setup(JS1),
     [chk('모든 (page, day) 의 조회수가 맞다', mq(CHK1) + ' | grep -qx OK')])

# ---- 실습 2: arrayFilters
JS2 = r'''
const skus = ['A1', 'B2', 'C3', 'D4', 'E5'];
const pick = a => a[Math.floor(Math.random() * a.length)];
const S = pick(skus);
for (let i = 1; i <= 40; i++) {
  const items = [];
  for (let k = 0; k < 1 + Math.floor(Math.random() * 5); k++) items.push({ sku: pick(skus), qty: 1 + Math.floor(Math.random() * 4), status: Math.random() < 0.7 ? 'pending' : 'shipped' });
  db.orders.insertOne({ _id: i, customer: 'c' + (i % 7), items });
}
const n = db.orders.countDocuments({ items: { $elemMatch: { sku: S, status: 'pending' } } });
const multi = db.orders.find().toArray().filter(o => o.items.filter(x => x.sku === S && x.status === 'pending').length >= 2).length;
const shipped = db.orders.countDocuments({ items: { $elemMatch: { sku: S, status: 'shipped' } } });
if (n < 5 || multi < 2 || shipped < 2) throw new Error('retry');
db.orders_before.insertMany(db.orders.find().toArray());
require('fs').writeFileSync('/var/tmp/.lab_sku', S);
require('fs').writeFileSync('/srv/lab/recall.txt', 'sku=' + S + '\n');
'''
CHK2 = r'''
const S = require('fs').readFileSync('/var/tmp/.lab_sku', 'utf8').trim();
let ok = db.orders.countDocuments() === db.orders_before.countDocuments();
for (const o of db.orders_before.find().toArray()) {
  const n = db.orders.findOne({ _id: o._id });
  const exp = o.items.map(x => (x.sku === S && x.status === 'pending') ? Object.assign({}, x, { status: 'cancelled' }) : x);
  if (!n || JSON.stringify(n.items) !== JSON.stringify(exp) || n.customer !== o.customer) { ok = false; break; }
}
print(ok ? 'OK' : 'NG');
'''
b.nt('리콜된 품목만 주문 안에서 취소하기',
     MONGO_NOTE + '\n\n`orders` 의 문서는 이렇게 생겼습니다:\n```\n{ _id: 3, customer: "c3", items: [ {sku: "A1", qty: 2, status: "pending"}, {sku: "B2", qty: 1, status: "shipped"} ] }\n```\n'
     '`/srv/lab/recall.txt` 의 상품(sku)이 리콜되었습니다. 모든 주문에서 그 sku 이면서 **아직 pending 인 품목만** `status` 를 `"cancelled"` 로 바꾸세요. '
     '한 주문에 같은 sku 품목이 여러 개면 모두 바꿉니다. 이미 shipped 인 품목, 다른 품목, 품목 순서는 그대로여야 합니다.',
     '`updateMany(필터, {$set: {"items.$[el].status": "cancelled"}}, {arrayFilters: [{"el.sku": S, "el.status": "pending"}]})` 모양입니다.',
     'S=$(sed -n "s/^sku=//p" /srv/lab/recall.txt)\n'
     "mongosh --quiet lab --eval \"db.orders.updateMany({ items: { \\$elemMatch: { sku: '$S', status: 'pending' } } }, { \\$set: { 'items.\\$[el].status': 'cancelled' } }, { arrayFilters: [ { 'el.sku': '$S', 'el.status': 'pending' } ] })\"\n\n"
     '# items.$ 는 문서마다 처음 맞은 원소 하나만 바꿔 같은 sku 가 두 줄인 주문에서 하나가 남는다. arrayFilters 의 조건은 원소 하나에 함께 적용된다',
     retry_setup(JS2),
     [chk('리콜 품목 중 pending 만 모두 취소되고 나머지는 그대로다', mq(CHK2) + ' | grep -qx OK')])

# ---- 실습 3: 중복 섞인 일괄 넣기
JS3 = r'''
const cats = ['audio', 'desk', 'light'];
for (let i = 1; i <= 30; i++) db.products.insertOne({ _id: 'p' + String(i).padStart(3, '0'), name: 'old' + i, price: 1000 * i, category: cats[i % 3] });
const batch = []; const used = new Set();
const ids = [];
for (let i = 0; i < 25; i++) {
  let id;
  if (Math.random() < 0.3) id = 'p' + String(1 + Math.floor(Math.random() * 30)).padStart(3, '0');
  else id = 'p' + String(31 + Math.floor(Math.random() * 60)).padStart(3, '0');
  if (used.has(id)) continue; used.add(id); ids.push(id);
  batch.push({ _id: id, name: 'new-' + id, price: 500 * (1 + Math.floor(Math.random() * 40)), category: cats[Math.floor(Math.random() * 3)] });
}
const dup = batch.filter(d => db.products.findOne({ _id: d._id })).length;
if (dup < 3 || batch.length - dup < 8 || !db.products.findOne({ _id: batch[1]._id })) throw new Error('retry');
db.products_before.insertMany(db.products.find().toArray());
require('fs').writeFileSync('/srv/lab/batch.json', JSON.stringify(batch, null, 1));
'''
CHK3 = r'''
const batch = JSON.parse(require('fs').readFileSync('/srv/lab/batch.json', 'utf8'));
let ok = true;
for (const o of db.products_before.find().toArray()) { const n = db.products.findOne({ _id: o._id }); if (!n || n.name !== o.name || n.price !== o.price) ok = false; }
const fresh = batch.filter(d => !db.products_before.findOne({ _id: d._id }));
for (const d of fresh) { const n = db.products.findOne({ _id: d._id }); if (!n || n.name !== d.name || n.price !== d.price) ok = false; }
if (db.products.countDocuments() !== db.products_before.countDocuments() + fresh.length) ok = false;
print(ok ? 'OK' : 'NG');
'''
b.nt('이미 있는 상품이 섞인 묶음에서 새 상품만 넣기',
     MONGO_NOTE + '\n\n`/srv/lab/batch.json` 은 협력사가 보낸 상품 묶음(JSON 배열)인데, 일부는 `products` 에 이미 있는 `_id` 입니다. '
     '그냥 `insertMany` 하면 첫 중복 문서에서 멈춥니다(직접 해 봐도 됩니다. 그때 들어간 문서는 그대로 두면 됩니다).\n\n'
     '**새 `_id` 인 상품은 모두 넣고**, 이미 있는 상품은 **바꾸지 않은 채** 두세요.',
     '`insertMany(docs, {ordered: false})` 는 중복 오류가 난 문서만 빼고 계속 넣은 뒤 오류를 던집니다. 오류는 `try { } catch (e) { }` 로 받아 `e.result` 나 `e.writeErrors` 로 볼 수 있습니다.',
     "mongosh --quiet lab --eval \"\nconst docs = JSON.parse(require('fs').readFileSync('/srv/lab/batch.json', 'utf8'));\n"
     "try { db.products.insertMany(docs, { ordered: false }); } catch (e) { print('중복으로 건너뜀:', e.writeErrors.length); }\nprint(db.products.countDocuments());\"\n\n"
     '# ordered: false 는 순서 보장 대신 끝까지 간다. 이미 있는 것을 새 값으로 바꾸고 싶다면 bulkWrite 의 replaceOne + upsert 를 쓴다',
     retry_setup(JS3),
     [chk('새 상품은 모두 들어가고 기존 상품은 그대로다', mq(CHK3) + ' | grep -qx OK')])

# ---- 실습 4: 작업 원자적으로 가져가기
JS4 = r'''
for (let i = 1; i <= 30; i++) db.jobs.insertOne({ _id: 'job-' + String(i).padStart(2, '0'), status: Math.random() < 0.2 ? 'done' : 'pending', priority: 1 + Math.floor(Math.random() * 3), created: i });
if (db.jobs.countDocuments({ status: 'pending' }) < 18) throw new Error('retry');
'''
CLAIM = '''#!/bin/sh
# 사용: sh /srv/lab/claim.sh <작업자 이름>
# 대기 중인(pending) 작업 하나를 가져가 실행 중(running)으로 바꾸고, 그 작업 _id 를 찍는다. 가져갈 것이 없으면 아무것도 찍지 않는다.
W=$1
mongosh --quiet lab --eval "
const j = db.jobs.find({ status: 'pending' }).sort({ priority: -1, created: 1 }).limit(1).toArray()[0];
if (j) { sleep(300); db.jobs.updateOne({ _id: j._id }, { \\$set: { status: 'running', worker: '$W' } }); print(j._id); }
"
'''
# 채점 시점의 상위 4개를 먼저 적어 두고(앞서 풀이·연습으로 가져간 것은 빼고), 넷을 동시에 돌린다
CHK4 = (mq("print(db.jobs.find({ status: 'pending' }).sort({ priority: -1, created: 1 }).limit(4).toArray().map(d => d._id).sort().join(' ') + '|' + db.jobs.countDocuments({ status: 'running' }))") + ' > /var/tmp/.lab_top; '
        'for w in w1 w2 w3 w4; do timeout 12 sh /srv/lab/claim.sh $w > /var/tmp/.lab_c_$w 2>/dev/null & done; wait; '
        'G=$(cat /var/tmp/.lab_c_w1 /var/tmp/.lab_c_w2 /var/tmp/.lab_c_w3 /var/tmp/.lab_c_w4 | tr -d "\\r" | grep . | sort | tr "\\n" " " | sed "s/ $//"); '
        '[ "$G" = "$(cut -d"|" -f1 /var/tmp/.lab_top)" ] && '
        + mq(r'''const r0 = +require('fs').readFileSync('/var/tmp/.lab_top', 'utf8').trim().split('|')[1];
const ok = ['w1', 'w2', 'w3', 'w4'].every(w => { const id = require('fs').readFileSync('/var/tmp/.lab_c_' + w, 'utf8').trim(); const d = db.jobs.findOne({ _id: id }); return d && d.status === 'running' && d.worker === w; }) && db.jobs.countDocuments({ status: 'running' }) === r0 + 4;
print(ok ? 'OK' : 'NG');''') + ' | grep -qx OK')
b.nt('작업자 넷이 같은 작업을 집지 않게',
     MONGO_NOTE + '\n\n`jobs` 컬렉션은 작업 큐입니다(`{_id, status, priority, created}`). `/srv/lab/claim.sh <작업자>` 는 대기 중 작업 중 **우선순위가 높고(priority 큰 것) 먼저 만든(created 작은 것)** 하나를 '
     '가져가 `status: "running"`, `worker: 작업자` 로 바꾸고 `_id` 를 찍습니다. 그런데 작업자 넷이 동시에 돌리면 **같은 작업을 여럿이 가져갑니다**(찾기와 바꾸기 사이에 틈이 있음).\n\n'
     '`claim.sh` 를 고쳐 동시에 넷이 돌려도 각자 다른 작업을, 정해진 순서대로 가져가게 하세요. 채점은 `claim.sh w1` ~ `w4` 를 동시에 실행해 봅니다.',
     '찾기와 바꾸기를 `findOneAndUpdate` 한 번으로 하세요. 필터에 `status: "pending"` 이 있어야 이미 남이 가져간 것을 다시 집지 않습니다. 정렬은 `sort` 옵션으로 줍니다.',
     "cat > /srv/lab/claim.sh <<'EOF'\n#!/bin/sh\nW=$1\nmongosh --quiet lab --eval \"\n"
     "const j = db.jobs.findOneAndUpdate({ status: 'pending' }, { \\$set: { status: 'running', worker: '$W' } }, { sort: { priority: -1, created: 1 }, returnDocument: 'after' });\n"
     "if (j) print(j._id);\n\"\nEOF\n"
     'for w in w1 w2 w3 w4; do sh /srv/lab/claim.sh $w & done; wait\n'
     "mongosh --quiet lab --eval \"db.jobs.find({status: 'running'}).forEach(d => print(d._id, d.worker))\"\n\n"
     '# 한 문서에 대한 findOneAndUpdate 는 원자적이라, 둘이 같은 문서를 노려도 하나만 pending 조건에 맞아 바뀌고 나머지는 다음 문서로 간다. '
     '작업자가 죽은 경우를 위해 가져간 시각(lease)을 적어 두고 오래된 running 을 되돌리는 정리 작업을 둔다',
     mongo_setup('', files={f'{L}/claim.sh': CLAIM}, after=put('/var/tmp/.s.js', JS4) + '\nfor k in 1 2 3 4 5 6 7 8 9 10; do mongosh --quiet lab --eval "db.dropDatabase()" >/dev/null; '
                 'mongosh --quiet lab /var/tmp/.s.js >/dev/null 2>&1 && break; [ $k -lt 10 ] || exit 1; done\nrm -f /var/tmp/.s.js\n'),
     [chk('네 작업자가 우선순위 상위 4개를 하나씩 가져갔다', CHK4)])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: '''head -3 /srv/lab/views.txt

# 한 줄마다 count 를 1 올린다. upsert 는 맞는 문서가 없을 때 새로 만든다
mongosh --quiet lab --eval '
const lines = require("fs").readFileSync("/srv/lab/views.txt", "utf8").trim().split("\\n");
for (const l of lines) {
  const [page, day] = l.split(" ");
  db.page_views.updateOne({page: page, day: day}, {$inc: {count: 1}}, {upsert: true});
}'
mongosh --quiet lab --eval 'db.page_views.find({}, {_id: 0}).sort({page: 1, day: 1})'

# 같은 (page, day) 를 셀 때마다 읽고 쓰지 않는다. 같은 키로 동시에 처음 upsert 하면 둘 다 넣으려 할 수 있는데, 고유 인덱스가 둘째를 막고 서버가(4.2 부터, 필터가 고유 키와 같으면) 한 번 다시 시도해 갱신으로 바꾼다. 여러 줄을 묶어 bulkWrite 로 보내면 왕복이 준다''',
    6: EX + '''cat /srv/lab/recall.txt

# items.$[el] 은 arrayFilters 조건에 맞는 원소만 가리킨다. el 은 내가 붙인 이름이다
mongosh --quiet lab --eval 'db.orders.updateMany({"items.sku": "A1"}, {$set: {"items.$[el].status": "cancelled"}}, {arrayFilters: [{"el.sku": "A1", "el.status": "pending"}]})'

# 남은 pending 이 없는지 확인한다
mongosh --quiet lab --eval 'db.orders.countDocuments({items: {$elemMatch: {sku: "A1", status: "pending"}}})'

# items.$ 는 문서마다 처음 맞은 원소 하나만 바꿔 같은 sku 가 두 줄인 주문에서 하나가 남는다. arrayFilters 의 조건은 원소 하나에 함께 적용된다''',
    8: '''# 찾기와 바꾸기가 두 명령이라 그 사이에 다른 작업자가 같은 작업을 본다. findOneAndUpdate 는 둘을 한 번에 한다
# 정렬(sort)로 우선순위를 지키고, 가져간 문서를 돌려받아 번호를 찍는다. 셸의 큰따옴표 안이라 $set 의 $ 앞에 \\ 를 붙인다. 셸 변수 $W 에는 붙이지 않는다
```edit /srv/lab/claim.sh
 mongosh --quiet lab --eval "
-const j = db.jobs.find({ status: 'pending' }).sort({ priority: -1, created: 1 }).limit(1).toArray()[0];
-if (j) { sleep(300); db.jobs.updateOne({ _id: j._id }, { \\$set: { status: 'running', worker: '$W' } }); print(j._id); }
+const j = db.jobs.findOneAndUpdate({ status: 'pending' }, { \\$set: { status: 'running', worker: '$W' } }, { sort: { priority: -1, created: 1 } });
+if (j) print(j._id);
 "
```

# 넷을 동시에 돌려 서로 다른 번호가 나오는지 본다
for w in w1 w2 w3 w4; do sh /srv/lab/claim.sh $w & done; wait

# 한 문서에 대한 findOneAndUpdate 는 원자적이라, 둘이 같은 문서를 노려도 하나만 pending 조건에 맞아 바뀌고 나머지는 다음 문서로 간다. 작업자가 죽은 경우를 위해 가져간 시각(lease)을 적어 두고 오래된 running 을 되돌리는 정리 작업을 둔다''',
})

if __name__ == '__main__':
    preview(b)
