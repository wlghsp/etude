import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, MONGO_NOTE, put, mongo_setup, mq
# 세트 1691: NoSQL·시계열 단원 187(MongoDB 문서 모델링과 CRUD) 첫 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md (2026-12-17 Jiho "진행").
# 샌드박스 linux-nosql: setup 이 mongo-lab-start(단일 서버 27017)로 새로 띄우고, mongosh 스크립트가 Math.random 으로 데이터를 만든다.
#   기대값은 setup 이 /var/tmp/.lab_* 에 둔다. 채점은 mongosh --eval 로 DB 상태나 기대값과 비교한다.
# 실제로 확인한 것(mongod 8.0, mongosh 2.x): mongo-lab-start 0.4초, mongosh 한 번 0.5초. 배열 필드에 조건 두 개를 따로 쓰면 서로 다른 원소가 각각 맞아도 걸린다($elemMatch 와 다름).
# 겹침: 새 분야. DB 분야는 MariaDB 만 다룬다.

DOCS = [{"title": "MongoDB 매뉴얼: Data Modeling", "url": "https://www.mongodb.com/docs/manual/data-modeling/"},
        {"title": "MongoDB 매뉴얼: Query an Array of Embedded Documents", "url": "https://www.mongodb.com/docs/manual/tutorial/query-array-of-documents/"},
        {"title": "MongoDB 매뉴얼: Update Operators", "url": "https://www.mongodb.com/docs/manual/reference/operator/update/"}]

PRODUCTS = r'''
const cats = ['desk', 'audio', 'net', 'light'];
const tagsAll = ['new', 'sale', 'eco', 'pro', 'mini'];
const pick = a => a[Math.floor(Math.random() * a.length)];
const docs = [];
for (let i = 1; i <= 240; i++) {
  const tags = tagsAll.filter(() => Math.random() < 0.3);
  docs.push({ _id: i, name: 'p' + String(i).padStart(3, '0'), category: pick(cats), price: 500 + Math.floor(Math.random() * 30000),
              stock: Math.floor(Math.random() * 60), tags });
}
db.products.insertMany(docs);
'''

b = SetBuilder(1691, 'MongoDB 문서 1: 문서 모델링, 조회·수정 연산자, 배열 조건, 참조를 포함으로',
               '관계형 테이블 대신 JSON 같은 문서로 저장하는 MongoDB 를 mongosh 로 다룹니다. 조건·정렬로 문서를 찾고, 업데이트 연산자로 필요한 필드만 바꾸고, '
               '배열 안의 문서를 조건으로 찾을 때 생기는 함정을 확인하고, 따로 있던 컬렉션을 한 문서 안에 포함시키는 모델로 바꿉니다.',
               'linux-nosql', 'NoSQL·시계열', 187, 20, '🍃', DOCS, 1691)
b.use_case = '주문·상품처럼 구조가 자주 바뀌는 데이터를 MongoDB 문서로 설계하고, 배열 조건이나 부분 수정 같은 쿼리를 틀리지 않고 쓸 수 있어요.'

b.choice('포함할까 참조할까',
         '블로그 글에 댓글이 달립니다. 인기 글은 댓글이 수십만 개까지 늘고, 화면은 글과 최근 댓글 20개만 보여 줍니다. 댓글을 글 문서의 배열에 모두 포함(embed)하는 설계의 문제로 가장 큰 것은?',
         'MongoDB 문서 하나에는 크기 한도가 있고, 배열이 끝없이 커지면 문서를 읽고 고치는 비용도 함께 커집니다.',
         ['문서가 16MB 한도를 넘을 수 있다', '글과 댓글을 한 번에 읽을 수 없게 된다', '댓글 배열은 정렬해서 읽을 수가 없게 된다', '댓글 하나를 넣을 때 글 전체가 지워진다'], 0,
         '함께 읽고 개수가 정해진(작은) 것은 포함하고, 끝없이 늘어나는 것은 따로 두고 참조합니다. BSON 문서 하나는 16MB 가 한도이고, 큰 배열은 수정할 때마다 큰 문서를 다루게 됩니다. '
         '이럴 때는 댓글을 따로 두고 글 문서에는 최근 댓글 몇 개만 복사해 두는 방식(subset 패턴)을 씁니다.')
b.choice('한 문서 안의 원자성',
         '주문 문서 하나에 `status` 와 `items` 배열이 있습니다. `updateOne` 한 번으로 status 를 바꾸고 items 에 원소 하나를 넣었습니다. 다른 클라이언트가 같은 순간 이 문서를 읽으면?',
         'MongoDB 가 트랜잭션 없이도 보장하는 단위가 무엇인지 떠올려 보세요.',
         ['둘 다 바뀐 문서나 둘 다 그대로인 문서만 본다', 'status 만 바뀐 중간 상태를 볼 수도 있다', '트랜잭션을 열지 않았으므로 문서가 깨질 수 있다', '배열 수정이 끝날 때까지 읽기가 실패로 끝난다'], 0,
         'MongoDB 에서 문서 하나에 대한 쓰기는 원자적입니다. 한 번의 updateOne 이 여러 필드·배열을 바꿔도 다른 쪽은 전부 바뀐 뒤나 전의 문서만 봅니다. '
         '그래서 함께 바뀌어야 하는 값을 한 문서에 두면 다중 문서 트랜잭션 없이도 일관성을 지킬 수 있습니다(포함 설계의 장점).')
b.choice('$push 와 $addToSet',
         '상품의 `tags` 배열에 "sale" 을 넣는 수정을 같은 상품에 실수로 두 번 실행했습니다. 두 번 실행해도 "sale" 이 한 번만 남게 하려면?',
         '"집합에 넣는다" 는 이름의 연산자가 있습니다.',
         ['$addToSet 으로 넣는다', '$push 로 넣는다', '$set 으로 배열 전체를 바꾼다', '$inc 로 횟수를 올린다'], 0,
         '`$addToSet` 은 같은 값이 이미 있으면 넣지 않아 여러 번 실행해도 결과가 같습니다(멱등). `$push` 는 실행할 때마다 붙입니다. '
         '`$set` 으로 배열을 통째로 바꾸면 그 사이 다른 쓰기가 넣은 값을 지울 수 있습니다.')
b.fill('재고 하나 줄이기',
       '상품 17 의 재고(stock)를 1 줄이고 마지막 판매 시각을 기록합니다. 다른 필드는 그대로 둡니다. 빈칸을 채우세요.',
       '숫자를 더하는 연산자와 필드 값을 정하는 연산자입니다.',
       'db.products.updateOne(\n  { _id: 17, stock: { $gt: 0 } },\n  { {0}: { stock: -1 }, {1}: { lastSoldAt: new Date() } }\n)',
       ['$inc', '$set', '$add', '$replace', '$sum', '$put'], [0, 1],
       '`$inc` 는 숫자 필드에 값을 더하고(음수면 뺌) `$set` 은 필드 값을 정합니다. 둘 다 문서의 나머지는 건드리지 않습니다. '
       '조건에 `stock: { $gt: 0 }` 을 넣으면 재고가 0 일 때는 아무것도 바뀌지 않아(matchedCount 0) 음수 재고를 막습니다. 문서 하나 안이라 동시에 팔려도 원자적으로 줄어듭니다.')

# ---- 실습 1: 조건·정렬로 찾기
JS1 = PRODUCTS + r'''
const C = pick(cats);
const T = pick(['new', 'eco', 'pro', 'mini']);
const P = 10000 + Math.floor(Math.random() * 12000);
const fs = require('fs');
fs.writeFileSync('/srv/lab/query.txt', `category=${C} tag=${T} max_price=${P}\n`);
const ans = db.products.find({ category: C, tags: T, price: { $lte: P } }).sort({ price: 1, name: 1 }).toArray().map(d => d.name);
fs.writeFileSync('/var/tmp/.lab_ans', ans.join('\n') + '\n');
if (ans.length < 2) throw new Error('too few');
'''
S1 = mongo_setup('', after=put('/var/tmp/.s1.js', JS1) + '\nfor k in 1 2 3 4 5 6 7 8 9 10; do mongosh --quiet lab --eval "db.dropDatabase()" >/dev/null; mongosh --quiet lab /var/tmp/.s1.js >/dev/null 2>&1 && break; [ $k -lt 10 ] || exit 1; done\nrm -f /var/tmp/.s1.js\n')
b.nt('조건에 맞는 상품을 가격순으로 찾기',
     MONGO_NOTE + '\n\n`products` 컬렉션의 문서는 이렇게 생겼습니다:\n```\n{ _id: 17, name: "p017", category: "audio", price: 12300, stock: 4, tags: ["sale", "eco"] }\n```\n'
     '`/srv/lab/query.txt` 의 조건(분류, 태그 하나를 **포함**, 가격 상한 **이하**)에 맞는 상품의 `name` 을 **가격이 싼 순서**(가격이 같으면 name 순)로 `/srv/lab/names.txt` 에 한 줄에 하나씩 적으세요.',
     '배열 필드에 값 하나를 조건으로 주면 "그 값을 포함한 배열" 을 찾습니다. 비교는 `$lte`, 정렬은 `.sort({필드: 1})`. '
     '`--eval` 안에서 `.forEach(d => print(d.name))` 로 한 줄씩 찍을 수 있습니다.',
     'Q=$(cat /srv/lab/query.txt); echo "$Q"\n'
     'C=$(echo "$Q" | sed -E "s/.*category=([^ ]+).*/\\1/"); T=$(echo "$Q" | sed -E "s/.*tag=([^ ]+).*/\\1/"); P=$(echo "$Q" | sed -E "s/.*max_price=([0-9]+).*/\\1/")\n'
     "mongosh --quiet lab --eval \"db.products.find({category: '$C', tags: '$T', price: {\\$lte: $P}}).sort({price: 1, name: 1}).forEach(d => print(d.name))\" > /srv/lab/names.txt\n"
     'cat /srv/lab/names.txt\n\n'
     '# tags: "eco" 는 배열에 eco 가 들어 있는 문서를 찾는다(배열 전체가 ["eco"] 인 문서만이 아니다)',
     S1,
     [chk('조건에 맞는 상품을 가격순으로 모두 적었다', '[ -s /srv/lab/names.txt ] && [ "$(grep -v "^$" /srv/lab/names.txt | tr -d "\\r ")" = "$(cat /var/tmp/.lab_ans)" ]')])
# ---- 실습 2: 업데이트 연산자로 여러 문서 고치기
JS2 = PRODUCTS + r'''
const C = pick(cats);
const S = 30 + Math.floor(Math.random() * 15);
require('fs').writeFileSync('/srv/lab/task.txt', `category=${C} min_stock=${S}\n`);
// 기대: 분류 C 이고 stock > S 인 상품은 tags 에 sale 이 정확히 한 번, price 는 10% 내림(정수, 내림). 나머지는 그대로
const target = db.products.find({ category: C, stock: { $gt: S } }).toArray();
if (target.length < 3 || !target.some(d => d.tags.includes('sale')) || !target.some(d => !d.tags.includes('sale'))) throw new Error('retry');
db.products_before.insertMany(db.products.find().toArray());
'''
S2 = mongo_setup('', after=put('/var/tmp/.s2.js', JS2) + '\nfor k in 1 2 3 4 5 6 7 8 9 10; do mongosh --quiet lab --eval "db.dropDatabase()" >/dev/null; mongosh --quiet lab /var/tmp/.s2.js >/dev/null 2>&1 && break; [ $k -lt 10 ] || exit 1; done\nrm -f /var/tmp/.s2.js\n')
CHK2 = r'''
const t = require('fs').readFileSync('/srv/lab/task.txt', 'utf8');
const C = t.match(/category=(\S+)/)[1], S = +t.match(/min_stock=(\d+)/)[1];
let ok = true;
for (const o of db.products_before.find().toArray()) {
  const n = db.products.findOne({ _id: o._id });
  if (!n) { ok = false; break; }
  const hit = o.category === C && o.stock > S;
  const expTags = hit ? (o.tags.includes('sale') ? o.tags : o.tags.concat(['sale'])) : o.tags;
  const expPrice = hit ? Math.floor(o.price * 0.9) : o.price;
  if (JSON.stringify(n.tags) !== JSON.stringify(expTags) || n.price !== expPrice || n.stock !== o.stock || n.name !== o.name) { ok = false; break; }
}
print(ok && db.products.countDocuments() === db.products_before.countDocuments() ? 'OK' : 'NG');
'''
b.nt('조건에 맞는 상품만 세일로 바꾸기',
     MONGO_NOTE + '\n\n`products`(실습 1 과 같은 모양)에서 `/srv/lab/task.txt` 의 분류이고 재고가 `min_stock` **보다 많은** 상품을 모두 세일로 바꾸세요.\n'
     '- `tags` 에 `"sale"` 을 넣는다. 이미 있으면 **또 넣지 않는다**(기존 태그 순서는 그대로, 새로 넣으면 맨 뒤).\n'
     '- `price` 를 10% 내린다. 정수로 **버림**한 값(예: 12345 → 11110)\n- 다른 문서와 다른 필드는 건드리지 않는다.\n\n'
     '`products_before` 는 채점용 원본이니 그대로 두세요.',
     '태그는 `$addToSet`, 가격은 `$mul` 다음 버림이 필요합니다. 업데이트를 파이프라인(배열 `[{$set: ...}]`)으로 쓰면 `$floor`·`$multiply` 같은 식을 쓸 수 있습니다.',
     'C=$(sed -E "s/.*category=([^ ]+).*/\\1/" /srv/lab/task.txt); S=$(sed -E "s/.*min_stock=([0-9]+).*/\\1/" /srv/lab/task.txt)\n'
     "mongosh --quiet lab --eval \"db.products.updateMany({category: '$C', stock: {\\$gt: $S}}, [{\\$set: {\n"
     "  tags: {\\$cond: [{\\$in: ['sale', '\\$tags']}, '\\$tags', {\\$concatArrays: ['\\$tags', ['sale']]}]},\n"
     "  price: {\\$floor: {\\$multiply: ['\\$price', 0.9]}}}}])\"\n\n"
     '# 두 단계로 해도 된다: updateMany(조건, {$addToSet: {tags: "sale"}}) 다음 파이프라인으로 price 만 버림.\n'
     '# $mul: {price: 0.9} 만 쓰면 소수(11110.5)가 남는다. 같은 수정을 두 번 돌리면 가격이 두 번 내려가니 한 번만 실행한다',
     S2,
     [chk('세일 대상만 정확히 바뀌었다', mq(CHK2) + ' | grep -qx OK')])

# ---- 실습 3: 배열 안 문서 조건($elemMatch)
JS3 = r'''
const skus = ['A1', 'A2', 'B1', 'B2', 'C1', 'C2'];
const pick = a => a[Math.floor(Math.random() * a.length)];
const docs = [];
for (let i = 1; i <= 400; i++) {
  const n = 1 + Math.floor(Math.random() * 4); const items = [];
  const used = new Set();
  while (items.length < n) { const s = pick(skus); if (used.has(s)) continue; used.add(s); items.push({ sku: s, qty: 1 + Math.floor(Math.random() * 5) }); }
  docs.push({ _id: i, customer: 'c' + (1 + Math.floor(Math.random() * 50)), items });
}
db.orders.insertMany(docs);
const S = pick(skus), Q = 3 + Math.floor(Math.random() * 2);
const fs = require('fs');
fs.writeFileSync('/srv/lab/question.txt', `sku=${S} min_qty=${Q}\n`);
const right = db.orders.countDocuments({ items: { $elemMatch: { sku: S, qty: { $gte: Q } } } });
const wrong = db.orders.countDocuments({ 'items.sku': S, 'items.qty': { $gte: Q } });
if (right === wrong) throw new Error('retry');
fs.writeFileSync('/var/tmp/.lab_ans', String(right) + '\n');
'''
S3 = mongo_setup('', after=put('/var/tmp/.s3.js', JS3) + '\nfor k in 1 2 3 4 5 6 7 8 9 10; do mongosh --quiet lab --eval "db.dropDatabase()" >/dev/null; mongosh --quiet lab /var/tmp/.s3.js >/dev/null 2>&1 && break; [ $k -lt 10 ] || exit 1; done\nrm -f /var/tmp/.s3.js\n')
b.nt('한 품목이 수량 조건을 만족하는 주문 세기',
     MONGO_NOTE + '\n\n`orders` 컬렉션의 주문은 품목 배열을 가집니다:\n```\n{ _id: 7, customer: "c12", items: [ { sku: "A1", qty: 2 }, { sku: "B2", qty: 5 } ] }\n```\n'
     '`/srv/lab/question.txt` 의 `sku` 품목을 **그 품목 하나가** `min_qty` 개 이상 담은 주문이 몇 개인지 세어 `/srv/lab/count.txt` 에 숫자만 적으세요.\n\n'
     '위 예의 주문은 sku A1·min_qty 3 조건에 **해당하지 않습니다**(A1 은 2개, 5개는 B2).',
     "`{'items.sku': ..., 'items.qty': ...}` 처럼 쓰면 두 조건을 서로 다른 원소가 맞춰도 걸립니다. 같은 원소가 두 조건을 함께 맞춰야 할 때 쓰는 연산자가 있습니다.",
     'S=$(sed -E "s/.*sku=([^ ]+).*/\\1/" /srv/lab/question.txt); Q=$(sed -E "s/.*min_qty=([0-9]+).*/\\1/" /srv/lab/question.txt)\n'
     "mongosh --quiet lab --eval \"db.orders.countDocuments({items: {\\$elemMatch: {sku: '$S', qty: {\\$gte: $Q}}}})\" > /srv/lab/count.txt\n"
     "mongosh --quiet lab --eval \"db.orders.countDocuments({'items.sku': '$S', 'items.qty': {\\$gte: $Q}})\"   # 더 크게 나온다\n"
     'cat /srv/lab/count.txt\n\n'
     '# 점 표기 조건 두 개는 "배열 어딘가에 sku 가 맞는 원소가 있고, 어딘가에 qty 가 맞는 원소가 있다" 는 뜻이다',
     S3,
     [chk('같은 품목이 수량 조건을 만족하는 주문 수다', '[ "$(tr -d "[:space:]" < /srv/lab/count.txt)" = "$(tr -d "[:space:]" < /var/tmp/.lab_ans)" ]')])

# ---- 실습 4: 참조를 포함으로 바꾸기
JS4 = r'''
const cities = ['Seoul', 'Busan', 'Daejeon', 'Gwangju', 'Incheon'];
const pick = a => a[Math.floor(Math.random() * a.length)];
const users = [], addrs = [];
let aid = 1;
for (let i = 1; i <= 60; i++) {
  users.push({ _id: i, name: 'user' + i, joined: new Date(Date.UTC(2026, 0, 1 + i)) });
  const n = Math.floor(Math.random() * 4);
  for (let k = 0; k < n; k++) addrs.push({ _id: aid++, user_id: i, label: pick(['home', 'work', 'etc']), city: pick(cities), zip: String(10000 + Math.floor(Math.random() * 89999)) });
}
db.users.insertMany(users); db.addresses.insertMany(addrs);
'''
CHK4 = r'''
let ok = db.users_v2.countDocuments() === db.users.countDocuments();
for (const u of db.users.find().toArray()) {
  const v = db.users_v2.findOne({ _id: u._id });
  if (!v || v.name !== u.name || !Array.isArray(v.addresses)) { ok = false; break; }
  const exp = db.addresses.find({ user_id: u._id }).sort({ _id: 1 }).toArray().map(a => [a._id, a.label, a.city, a.zip].join('|')).join(',');
  const got = v.addresses.map(a => [a._id, a.label, a.city, a.zip].join('|')).join(',');
  if (exp !== got || v.addresses.some(a => 'user_id' in a)) { ok = false; break; }
}
print(ok ? 'OK' : 'NG');
'''
b.nt('주소를 사용자 문서 안에 포함시키기',
     MONGO_NOTE + '\n\n지금은 사용자와 주소가 관계형처럼 따로 있습니다:\n```\nusers:     { _id: 3, name: "user3", joined: ISODate(...) }\naddresses: { _id: 9, user_id: 3, label: "home", city: "Busan", zip: "48000" }\n```\n'
     '화면은 늘 사용자와 주소(한 사람에 많아야 몇 개)를 함께 보여 주므로, 주소를 사용자 문서에 포함한 새 컬렉션 `users_v2` 를 만드세요.\n'
     '- 사용자 모두(주소가 없는 사용자도)가 들어가고, 원래 필드는 그대로 둔다.\n'
     '- `addresses` 배열에 그 사용자의 주소를 주소 `_id` 순으로 넣는다. 원소에는 `user_id` 를 빼고 `_id, label, city, zip` 을 남긴다(주소가 없으면 빈 배열).\n'
     '- `users`·`addresses` 는 지우지 마세요.',
     '집계의 `$lookup`(다른 컬렉션을 배열로 붙이기)과 `$out`(결과를 새 컬렉션으로 저장)을 쓰면 한 번에 됩니다. `$lookup` 에 `pipeline` 을 주면 붙일 문서를 정렬하고 필드를 뺄 수 있습니다.',
     "mongosh --quiet lab --eval 'db.users.aggregate([\n"
     "  {$lookup: {from: \"addresses\", localField: \"_id\", foreignField: \"user_id\", as: \"addresses\",\n"
     "             pipeline: [{$sort: {_id: 1}}, {$project: {user_id: 0}}]}},\n"
     "  {$out: \"users_v2\"}\n])'\n"
     "mongosh --quiet lab --eval 'db.users_v2.findOne({\"addresses.1\": {$exists: true}})'\n\n"
     '# 함께 읽고 개수가 작게 정해진 것은 포함한다. 한 번 읽기로 끝나고, 사용자와 주소를 한 문서에서 원자적으로 바꿀 수 있다',
     mongo_setup(JS4),
     [chk('모든 사용자에 주소가 순서대로 포함됐다', mq(CHK4) + ' | grep -qx OK')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: EX + '''cat /srv/lab/query.txt

# 태그 배열에 그 태그가 들어 있기만 하면 tags: "태그" 조건에 맞는다. 상한 이하는 $lte 다
mongosh --quiet lab --eval 'db.products.find({category: "desk", tags: "eco", price: {$lte: 12900}}).sort({price: 1, name: 1}).forEach(d => print(d.name))' > /srv/lab/names.txt
cat /srv/lab/names.txt

# tags: "eco" 는 배열에 eco 가 들어 있는 문서를 찾는다(배열 전체가 ["eco"] 인 문서만이 아니다)''',
    6: EX + '''cat /srv/lab/task.txt

# $addToSet 은 이미 있는 태그를 또 넣지 않는다
mongosh --quiet lab --eval 'db.products.updateMany({category: "net", stock: {$gt: 42}}, {$addToSet: {tags: "sale"}})'

# 버림($floor)처럼 지금 값으로 계산해 넣을 때는 두 번째 인자를 [ ] 로 감싼 업데이트 파이프라인을 쓴다. 두 번 돌리면 값이 두 번 내려가니 한 번만 한다
mongosh --quiet lab --eval 'db.products.updateMany({category: "net", stock: {$gt: 42}}, [{$set: {price: {$floor: {$multiply: ["$price", 0.9]}}}}])'

# $mul: {price: 0.9} 만 쓰면 소수(11110.5)가 남는다. 두 번 돌렸다면 문제를 다시 열어 처음부터 한다
# 한 번에 하고 싶으면 파이프라인 하나에서 $cond 로 태그까지 함께 넣을 수도 있다''',
    7: EX + '''cat /srv/lab/question.txt

# 배열 원소 하나가 두 조건을 함께 만족해야 하므로 $elemMatch 를 쓴다
mongosh --quiet lab --eval 'db.orders.countDocuments({items: {$elemMatch: {sku: "A2", qty: {$gte: 3}}}})' > /srv/lab/count.txt
cat /srv/lab/count.txt

# 조건을 따로 걸면 다른 품목끼리 맞은 주문까지 세어 더 크게 나온다
mongosh --quiet lab --eval 'db.orders.countDocuments({"items.sku": "A2", "items.qty": {$gte: 3}})'

# 점 표기 조건 두 개는 "배열 어딘가에 sku 가 맞는 원소가 있고, 어딘가에 qty 가 맞는 원소가 있다" 는 뜻이다''',
})

if __name__ == '__main__':
    preview(b)
