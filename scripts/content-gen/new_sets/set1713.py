import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, MONGO_NOTE, MONGO_DOCS, RS_URI, put, mongo_setup, mq
# 세트 1713: NoSQL·시계열 단원 187(MongoDB 문서 모델링과 CRUD) 네 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-21 Jiho 승인(단원당 2세트 → 4세트 보강).
# 1691·1701·1712 는 조회·수정 연산자, upsert 카운터, arrayFilters, bulkWrite, 낙관적 잠금, 계산 필드였다.
# 여기서는 여러 문서·여러 컬렉션에 걸친 모델링을 다룬다: 다중 문서 트랜잭션(복제셋 1노드로 띄운다), 확장 참조와 복사본 갱신,
#   처음 만들 때만 넣는 값($setOnInsert)과 서버 시각($currentDate), 일부 문서만 큰 배열을 따로 빼는 이상치 패턴.
# 트랜잭션은 독립 mongod 에서 안 되므로 실습 1 만 mongo-lab-start --replset 1(약 1초)로 띄운다. `mongosh lab` 은 27017(primary)에 바로 붙는다.
# 실제로 확인한 것(8.0, mongosh 2.14): session.withTransaction 의 콜백에서 던진 오류는 트랜잭션을 되돌리고 그대로 다시 던진다.
#   같은 계좌를 동시에 빼는 두 트랜잭션은 WriteConflict(TransientTransactionError)로 하나가 되돌려지고 withTransaction 이 다시 돌린다.
#   동시에 같은 _id 로 upsert 하면 서버가 중복 키를 알아서 다시 시도해 문서가 하나만 생긴다.

DOCS = MONGO_DOCS + [{"title": "MongoDB 매뉴얼: Transactions", "url": "https://www.mongodb.com/docs/manual/core/transactions/"},
                     {"title": "MongoDB 블로그: Building with Patterns — The Extended Reference Pattern", "url": "https://www.mongodb.com/blog/post/building-with-patterns-the-extended-reference-pattern"},
                     {"title": "MongoDB 블로그: Building with Patterns — The Outlier Pattern", "url": "https://www.mongodb.com/blog/post/building-with-patterns-the-outlier-pattern"}]

b = SetBuilder(1713, 'MongoDB 문서 4: 다중 문서 트랜잭션, 확장 참조, 처음 본 시각 지키기, 이상치 패턴',
               '여러 문서와 컬렉션에 걸친 쓰기와 모델링을 다룹니다. 이체를 트랜잭션으로 묶어 중간 실패를 되돌리고, 주문에 고객 정보 일부를 복사해 두고 함께 갱신하고, '
               '처음 만들 때만 넣는 값을 지키고, 몇몇 문서만 큰 배열을 따로 빼는 이상치 패턴을 만듭니다.',
               'linux-nosql', 'NoSQL·시계열', 187, 27, '🍃', DOCS, 1713)
b.use_case = '포인트 이체·주문 화면·기기 접속 기록·인기 상품처럼 여러 문서가 함께 맞아야 하거나 일부만 유난히 큰 데이터를 MongoDB 로 안전하게 모델링할 수 있어요.'

b.choice('트랜잭션을 쓰려면',
         '개발 PC 에 `mongod` 하나만 띄워 두고 `session.startTransaction()` 을 쓰자 "Transaction numbers are only allowed on a replica set member or mongos" 오류가 났습니다. 맞는 설명은?',
         '트랜잭션은 복제에 쓰는 기록(oplog)과 세션 기능 위에서 돕니다.',
         ['단일 노드라도 복제셋으로 띄워야 트랜잭션을 쓸 수 있다', '트랜잭션은 샤드 클러스터에서만 쓰이는 기능이다', '드라이버 버전이 낮아 트랜잭션 명령을 못 보낸다', '컬렉션을 미리 capped 로 만들어야 트랜잭션이 된다'], 0,
         '다중 문서 트랜잭션은 복제셋(또는 샤드 클러스터)에서만 됩니다. 개발 환경에서도 `--replSet` 으로 띄우고 `rs.initiate()` 한 1노드 복제셋이면 충분합니다. '
         '샤드 클러스터 전용이 아니며(4.0 은 복제셋, 4.2 부터 샤드도), 오류 문구가 말하듯 드라이버 문제가 아니고, capped 컬렉션은 오히려 트랜잭션 안에서 쓸 수 없습니다.')
b.choice('확장 참조에 복사할 필드',
         '주문 목록 화면이 주문마다 고객 정보를 다시 읽느라 느려 주문 문서에 고객 정보 일부를 복사(확장 참조)하기로 했습니다. 복사할 필드로 가장 알맞은 것은?',
         '복사본은 원본이 바뀔 때마다 함께 고쳐야 합니다.',
         ['화면에 필요하고 거의 안 바뀌는 이름·도시만', '나중에 쓸지 모르니 고객 문서 전체를', '자주 바뀌는 포인트 잔액과 마지막 접속 시각', '고객 _id 는 빼고 이름과 전화번호만'], 0,
         '확장 참조는 읽기에 꼭 필요하고 잘 안 바뀌는 필드만 복사해 조인을 없앱니다. 원본이 바뀌면 복사본도 고쳐야 하니, 자주 바뀌는 값을 복사하면 갱신 비용과 어긋남이 커집니다. '
         '전체를 복사하면 문서가 커지고, `_id` 를 빼면 원본을 다시 찾아 갱신할 수 없습니다.')
b.choice('이상치 패턴이 맞는 데이터',
         '책마다 구매자 id 배열을 책 문서에 둡니다. 다음 중 이상치(outlier) 패턴이 가장 잘 맞는 상황은?',
         '"대부분은 작은데 몇 개만 유난히 크다" 를 떠올려 보세요.',
         ['대부분 수십 명인데 베스트셀러 몇 권만 수십만 명', '모든 책의 구매자가 고르게 수백만 명씩 계속 늘어남', '모든 책의 구매자가 열 명 안팎이고 거의 늘지 않음', '구매자가 늘 때마다 책 문서를 새로 복사해 둠'], 0,
         '이상치 패턴은 흔한 경우에 맞춰 포함 모델을 그대로 두고, 아주 큰 몇 문서만 표시(`hasExtras`)를 달아 넘친 부분을 다른 컬렉션으로 뺍니다. 대부분의 조회는 문서 하나로 끝납니다. '
         '모두가 크게 자라면 처음부터 참조(별도 컬렉션)로 모델링하고, 모두 작으면 포함으로 충분합니다.')
b.fill('처음 만들 때만 넣는 값',
       '기기가 접속할 때마다 부르는 갱신입니다. 문서가 없으면 만들고, `firstSeen` 은 **처음 만들 때만** 넣고, `lastSeen` 은 서버 시각으로 매번 바꿉니다. 빈칸을 채우세요.',
       '없으면 만드는 갱신에서 "만들 때만" 적용되는 연산자와, 그 갱신을 켜는 옵션입니다.',
       'db.devices.updateOne(\n  {_id: "dev-17"},\n  {{0}: {firstSeen: new Date()}, $currentDate: {lastSeen: true}, $inc: {hits: 1}},\n  {{1}: true}\n)',
       ['$setOnInsert', 'upsert', '$set', 'multi', '$push', 'returnDocument'], [0, 1],
       '`$setOnInsert` 는 upsert 로 새 문서가 만들어질 때만 적용되고, 이미 있으면 무시됩니다. `$currentDate` 는 서버 시각을 넣어 여러 앱 서버의 시계가 달라도 기준이 하나입니다. '
       '`$set` 이면 접속할 때마다 firstSeen 이 덮입니다. `multi` 는 옛 update 의 여러 문서 옵션입니다.')

# ---- 실습 1: 다중 문서 트랜잭션
TRANSFER = '''#!/bin/sh
# 사용: sh /srv/lab/transfer.sh <보내는 계좌> <받는 계좌> <금액>
# 잔액이 모자라면 insufficient, 끝나면 done 을 찍는다. ledger 에 이체 기록을 남긴다.
mongosh --quiet lab --eval "
const from = '$1', to = '$2', amt = Number('$3');
const a = db.accounts.findOne({_id: from});
if (a.balance < amt) { print('insufficient'); quit(1); }
db.accounts.updateOne({_id: from}, {\\$inc: {balance: -amt}});
if (require('fs').existsSync('/srv/lab/crash')) throw new Error('crash after debit');   // 장애 흉내(지우지 않는다)
db.accounts.updateOne({_id: to}, {\\$inc: {balance: amt}});
db.ledger.insertOne({from, to, amt, at: new Date()});
print('done');
"
'''
JS1 = r'''
const docs = [];
for (let i = 1; i <= 20; i++) docs.push({ _id: 'A' + i, balance: 1000 + Math.floor(Math.random() * 9000) });
db.accounts.insertMany(docs, { writeConcern: { w: 'majority' } });
db.ledger.insertOne({ from: 'init', to: 'init', amt: 0, at: new Date() });
'''
BAL = r'''const bal = () => db.accounts.find().sort({ _id: 1 }).toArray().map(d => d._id + ':' + d.balance).join(',');'''
# CHK1_CRASH(crash 줄이 남았는지 grep + 장애 때 아무것도 안 바뀌는지)와 CHK1_OK(정상 이체가 커밋됨)는 함께 방어한다: 아무것도 안 하는 transfer.sh 는 CHK1_OK 가, crash 줄을 지운 풀이는 grep 이 막는다.
CHK1_CRASH = ("grep -q '/srv/lab/crash' /srv/lab/transfer.sh && " + mq(BAL + " print(bal() + '|' + db.ledger.countDocuments());") + ' > /tmp/.t1; '
              'touch /srv/lab/crash; timeout 10 sh /srv/lab/transfer.sh A3 A4 100 >/dev/null 2>&1; rm -f /srv/lab/crash; '
              '[ "$(' + mq(BAL + " print(bal() + '|' + db.ledger.countDocuments());") + ')" = "$(cat /tmp/.t1)" ]')
ST1 = mq("const c = db.serverStatus().transactions.totalCommitted; print([Number(c), db.accounts.findOne({_id: 'A5'}).balance, db.accounts.findOne({_id: 'A6'}).balance, db.ledger.countDocuments()].join(' '))")
CHK1_OK = ('B=$(' + ST1 + '); timeout 10 sh /srv/lab/transfer.sh A5 A6 30 | grep -q done && A=$(' + ST1 + ') && set -- $B && c0=$1 && a0=$2 && b0=$3 && n0=$4 && set -- $A && '
           '[ "$1" -gt "$c0" ] && [ "$2" = $((a0 - 30)) ] && [ "$3" = $((b0 + 30)) ] && [ "$4" = $((n0 + 1)) ]')
CHK1_RACE = (mq("db.accounts.updateOne({_id: 'A7'}, {$set: {balance: 150}}, {writeConcern: {w: 'majority'}}); print(db.ledger.countDocuments())") + ' > /tmp/.t3; '
             'timeout 12 sh /srv/lab/transfer.sh A7 A8 100 > /tmp/.t3a 2>&1 & timeout 12 sh /srv/lab/transfer.sh A7 A9 100 > /tmp/.t3b 2>&1 & wait; '
             '[ "$(cat /tmp/.t3a /tmp/.t3b | grep -c "^done")" = 1 ] && '
             '[ "$(' + mq("print(db.accounts.findOne({_id: 'A7'}).balance + ' ' + db.ledger.countDocuments())") + ')" = "50 $(( $(cat /tmp/.t3) + 1 ))" ]')
b.nt('이체를 트랜잭션으로 묶기',
     MONGO_NOTE + ' 이 문제의 서버는 트랜잭션을 쓸 수 있게 1노드 복제셋으로 떠 있습니다.\n\n'
     '`sh /srv/lab/transfer.sh <보내는 계좌> <받는 계좌> <금액>` 은 `accounts` 의 잔액을 옮기고 `ledger` 에 기록을 남깁니다. 두 가지 문제가 있습니다.\n'
     '- 보내는 쪽을 뺀 뒤 장애가 나면(`/srv/lab/crash` 파일이 있으면 흉내 냅니다) 돈이 사라집니다.\n- 같은 계좌에서 동시에 두 번 보내면 잔액이 음수가 될 수 있습니다.\n\n'
     '`transfer.sh` 를 고쳐 잔액 확인·빼기·더하기·기록을 **한 트랜잭션**으로 묶으세요. 장애 흉내 줄은 그 자리(빼기와 더하기 사이)에 둡니다. '
     '성공하면 `done`, 잔액이 모자라면 `insufficient` 를 찍고 아무것도 바꾸지 않습니다. 채점은 장애 흉내, 정상 이체, 잔액 150 계좌에서 100 씩 동시에 두 번 보내기를 해 봅니다.',
     '`const s = db.getMongo().startSession(); const d = s.getDatabase("lab");` 로 세션의 DB 를 얻고, `s.withTransaction(() => { ... })` 안에서 `d.accounts` 로 읽고 씁니다. 콜백에서 오류를 던지면 되돌려집니다. 동시 충돌(WriteConflict)은 withTransaction 이 알아서 다시 돌립니다.',
     "cat > /srv/lab/transfer.sh <<'EOF'\n#!/bin/sh\nmongosh --quiet lab --eval \"\nconst from = '$1', to = '$2', amt = Number('$3');\n"
     "const s = db.getMongo().startSession(); const d = s.getDatabase('lab');\ntry {\n  s.withTransaction(() => {\n"
     "    const a = d.accounts.findOne({_id: from});\n    if (a.balance < amt) throw new Error('insufficient');\n"
     "    d.accounts.updateOne({_id: from}, {\\$inc: {balance: -amt}});\n"
     "    if (require('fs').existsSync('/srv/lab/crash')) throw new Error('crash after debit');\n"
     "    d.accounts.updateOne({_id: to}, {\\$inc: {balance: amt}});\n    d.ledger.insertOne({from, to, amt, at: new Date()});\n  });\n"
     "  print('done');\n} catch (e) { print(e.message); quit(1); }\n\"\nEOF\n"
     'sh /srv/lab/transfer.sh A1 A2 10\n\n'
     '# 트랜잭션 안의 쓰기는 커밋 전까지 밖에서 보이지 않고, 실패하면 모두 되돌려진다. 같은 문서를 동시에 고치는 트랜잭션은 하나가 WriteConflict 로 되돌려져 다시 돌며 바뀐 잔액을 읽는다. '
     '한 문서 안에서 끝나는 일(잔액 조건부 $inc)이면 트랜잭션 없이도 원자적이니, 트랜잭션은 여러 문서를 함께 맞춰야 할 때 쓴다',
     mongo_setup(JS1, replset=1, files={f'{L}/transfer.sh': TRANSFER}),
     [chk('빼기 뒤 장애가 나면 잔액과 기록이 그대로다', CHK1_CRASH),
      chk('정상 이체는 트랜잭션으로 커밋되고 양쪽 잔액과 기록이 맞다', CHK1_OK),
      chk('잔액 150 에서 100 씩 동시에 두 번 보내면 하나만 된다', CHK1_RACE)])

# ---- 실습 2: 확장 참조
JS2 = r'''
const cities = ['Seoul', 'Busan', 'Incheon', 'Daegu', 'Gwangju', 'Daejeon'];
const cs = [];
for (let i = 1; i <= 400; i++) cs.push({ _id: i, name: 'cust' + i + '-' + Math.floor(Math.random() * 1000), city: cities[Math.floor(Math.random() * 6)],
  phone: '010-' + Math.floor(1000 + Math.random() * 9000), grade: ['basic', 'vip'][Math.floor(Math.random() * 2)], memo: 'x'.repeat(200) });
db.customers.insertMany(cs);
const os = [];
for (let i = 1; i <= 4000; i++) os.push({ _id: i, customerId: 1 + Math.floor(Math.random() * 400), amount: (1 + Math.floor(Math.random() * 100)) * 1000 });
db.orders.insertMany(os);
'''
CHK2_DATA = mq(r'''
const c = {}; db.customers.find().forEach(x => c[x._id] = x);
let bad = 0;
db.orders.find().forEach(o => {
  const x = c[o.customerId], e = o.customer;
  if (!e || Object.keys(e).sort().join(',') !== 'city,id,name' || e.id !== o.customerId || e.name !== x.name || e.city !== x.city || typeof o.amount !== 'number') bad++;
});
print(bad === 0 && db.orders.countDocuments() === 4000 ? 'OK' : 'NG ' + bad);
''')
CHK2_RENAME = ('C=$(( 1 + $(date +%s) % 400 )); N=renamed$(date +%s%N); export C N; timeout 10 sh /srv/lab/rename.sh $C $N >/dev/null 2>&1; ' + mq(r'''
const id = Number(process.env.C), n = process.env.N;
const total = db.orders.countDocuments({ customerId: id }), hit = db.orders.countDocuments({ customerId: id, 'customer.name': n });
print(db.customers.findOne({ _id: id }).name === n && total > 0 && hit === total && db.orders.countDocuments({ 'customer.name': n }) === total ? 'OK' : 'NG ' + total + ' ' + hit);
''') + ' | grep -qx OK')
b.nt('주문에 고객 이름·도시를 복사해 두기(확장 참조)',
     MONGO_NOTE + '\n\n주문 목록 화면은 `orders`(`{_id, customerId, amount}`)를 읽을 때마다 `customers` 에서 이름과 도시를 다시 읽습니다. 확장 참조 패턴으로 바꾸세요.\n'
     '1. 모든 주문에 `customer: {id, name, city}` 를 넣는다. 값은 그 고객 문서에서 복사하고, **이 세 필드만** 둔다(`customerId`·`amount` 는 그대로).\n'
     '2. `/srv/lab/rename.sh <고객 id> <새 이름>` 을 만든다. 고객 이름을 바꾸면서 **그 고객 주문의 복사본 이름도** 함께 바꾼다.\n\n'
     '채점은 아무 고객이나 골라 `sh /srv/lab/rename.sh` 를 불러 봅니다.',
     '1 은 고객을 붙이는 집계 결과를 orders 에 다시 써 넣는 방법(집계 단계 문서 참고)이나 mongosh 반복문으로 할 수 있습니다. 2 는 고객 문서만 바꾸면 복사본이 남는다는 점을 떠올리세요.',
     "mongosh --quiet lab --eval '\ndb.orders.aggregate([\n"
     '  {$lookup: {from: "customers", localField: "customerId", foreignField: "_id", as: "c"}},\n'
     '  {$project: {customer: {id: {$first: "$c._id"}, name: {$first: "$c.name"}, city: {$first: "$c.city"}}}},\n'
     "  {$merge: {into: \"orders\", on: \"_id\", whenMatched: \"merge\", whenNotMatched: \"discard\"}}\n]); printjson(db.orders.findOne())'\n"
     "cat > /srv/lab/rename.sh <<'EOF'\n#!/bin/sh\nmongosh --quiet lab --eval \"\nconst id = Number('$1'), name = '$2';\n"
     "db.customers.updateOne({_id: id}, {\\$set: {name}});\ndb.orders.updateMany({customerId: id}, {\\$set: {'customer.name': name}});\nprint('renamed');\n\"\nEOF\n"
     'sh /srv/lab/rename.sh 1 Jiho\n\n'
     '# 확장 참조는 조인을 없애는 대신 복사본을 갱신하는 책임이 생긴다. 이름처럼 드물게 바뀌는 필드만 복사하고, 바뀔 때 함께 고치는 곳(여기서는 rename.sh)을 한 군데로 모은다',
     mongo_setup(JS2),
     [chk('모든 주문에 고객 id·이름·도시 복사본만 들어 있다', CHK2_DATA + ' | grep -qx OK'),
      chk('rename.sh 가 고객과 그 고객 주문의 복사본 이름을 함께 바꾼다', CHK2_RENAME)])

# ---- 실습 3: $setOnInsert·$currentDate
SEEN = '''#!/bin/sh
# 사용: sh /srv/lab/seen.sh <기기 id> <IP>
# 기기가 접속할 때마다 부른다. devices 문서: {_id, ip, firstSeen, lastSeen, hits}
mongosh --quiet lab --eval "
db.devices.updateOne({_id: '$1'}, {\\$set: {ip: '$2', firstSeen: new Date(), lastSeen: new Date()}, \\$inc: {hits: 1}}, {upsert: true});
print('ok');
"
'''
JS3 = r'''
const docs = [];
for (let i = 1; i <= 50; i++) { const f = new Date(Date.UTC(2025, Math.floor(Math.random() * 12), 1 + Math.floor(Math.random() * 28)));
  docs.push({ _id: 'dev-' + i, ip: '10.0.0.' + i, firstSeen: f, lastSeen: new Date(f.getTime() + 86400000), hits: 1 + Math.floor(Math.random() * 100) }); }
db.devices.insertMany(docs);
'''
CHK3_NEW = ('D=new$(date +%s%N); sh /srv/lab/seen.sh $D 10.9.9.1 >/dev/null 2>&1; sleep 1.1; sh /srv/lab/seen.sh $D 10.9.9.2 >/dev/null 2>&1; export D; '
            + mq(r'''
const d = db.devices.findOne({ _id: process.env.D }) || {};
const ok = d.hits === 2 && d.ip === '10.9.9.2' && d.firstSeen instanceof Date && d.lastSeen instanceof Date && d.lastSeen - d.firstSeen >= 1000 && Date.now() - d.lastSeen < 60000;
db.devices.deleteOne({ _id: process.env.D });
print(ok ? 'OK' : 'NG ' + JSON.stringify(d));
''') + ' | grep -qx OK')
CHK3_OLD = ('K=dev-$(( 1 + $(date +%s) % 50 )); export K; ' + mq("const d = db.devices.findOne({_id: process.env.K}); require('fs').writeFileSync('/tmp/.s3', EJSON.stringify(d));")
            + '; sh /srv/lab/seen.sh $K 10.8.8.8 >/dev/null 2>&1; ' + mq(r'''
const b = EJSON.parse(require('fs').readFileSync('/tmp/.s3', 'utf8'));
const d = db.devices.findOne({ _id: b._id });
print(d.firstSeen.getTime() === b.firstSeen.getTime() && d.hits === b.hits + 1 && d.ip === '10.8.8.8' && Date.now() - d.lastSeen < 60000 ? 'OK' : 'NG');
''') + " | grep -qx OK && grep -qE 'currentDate|NOW' /srv/lab/seen.sh")
b.nt('처음 본 시각은 지키고 마지막 본 시각만 갱신',
     MONGO_NOTE + '\n\n기기가 접속할 때마다 `sh /srv/lab/seen.sh <기기 id> <IP>` 가 `devices` 문서를 갱신합니다(없으면 만듭니다). '
     '그런데 접속할 때마다 `firstSeen`(처음 본 시각)까지 지금 시각으로 덮여, "작년에 처음 본 기기" 를 찾을 수 없게 되었습니다.\n\n'
     '`seen.sh` 를 고치세요.\n- `firstSeen` 은 **문서를 처음 만들 때만** 넣는다.\n- `lastSeen` 은 매번 바꾸되, 앱 서버 시계가 아니라 **DB 서버의 시각**으로 넣는다.\n'
     '- `ip` 는 매번 바꾸고 `hits` 는 1 늘린다. 갱신은 지금처럼 한 번(upsert)으로 한다.',
     '빈칸 문제의 두 연산자를 보세요. `$set` 과 같은 필드를 함께 쓰면 충돌 오류가 나니 firstSeen·lastSeen 은 $set 에서 빼야 합니다.',
     "cat > /srv/lab/seen.sh <<'EOF'\n#!/bin/sh\nmongosh --quiet lab --eval \"\n"
     "db.devices.updateOne({_id: '$1'}, {\\$set: {ip: '$2'}, \\$setOnInsert: {firstSeen: new Date()}, \\$currentDate: {lastSeen: true}, \\$inc: {hits: 1}}, {upsert: true});\nprint('ok');\n\"\nEOF\n"
     "sh /srv/lab/seen.sh dev-1 10.1.1.1; mongosh --quiet lab --eval 'printjson(db.devices.findOne({_id: \"dev-1\"}))'\n\n"
     '# $setOnInsert 는 upsert 가 새로 만들 때만 적용된다. 같은 필드를 $set 과 $setOnInsert 에 함께 두면 "conflict" 오류다. $currentDate 는 DB 서버 시각이라 앱 서버 시계가 어긋나도 순서가 맞는다',
     mongo_setup(JS3, files={f'{L}/seen.sh': SEEN}),
     [chk('새 기기는 두 번 접속해도 처음 시각이 남고 마지막 시각·IP·횟수가 바뀐다', CHK3_NEW),
      chk('작년부터 있던 기기의 firstSeen 이 그대로이고 DB 서버 시각으로 lastSeen 을 넣는다', CHK3_OLD)])

# ---- 실습 4: 이상치 패턴
JS4 = r'''
const books = [];
const big = new Set();
while (big.size < 3) big.add(1 + Math.floor(Math.random() * 300));
for (let i = 1; i <= 300; i++) {
  const n = big.has(i) ? 2500 + Math.floor(Math.random() * 2000) : 5 + Math.floor(Math.random() * 300);
  const s = new Set(); while (s.size < n) s.add(1 + Math.floor(Math.random() * 100000));
  books.push({ _id: i, title: 'book' + i, buyers: [...s] });
}
db.books.insertMany(books);
db.books_before.insertMany(books);
'''
CHK4 = mq(r'''
let ok = db.books.countDocuments() === 300, why = '';
db.books_before.find().forEach(o => {
  if (!ok) return;
  const d = db.books.findOne({ _id: o._id });
  const ex = db.book_extras.find({ bookId: o._id }).toArray();
  const all = d.buyers.concat(...ex.map(e => e.buyers));
  const big = o.buyers.length > 1000;
  if (d.buyers.length > 1000 || (big ? d.hasExtras !== true : d.hasExtras === true) || (!big && ex.length > 0)) { ok = false; why = 'shape ' + o._id; return; }
  if (big && JSON.stringify(d.buyers) !== JSON.stringify(o.buyers.slice(0, 1000))) { ok = false; why = 'first1000 ' + o._id; return; }
  if (ex.some(e => !Array.isArray(e.buyers) || e.buyers.length > 1000 || e.buyers.length === 0)) { ok = false; why = 'chunk ' + o._id; return; }
  if (all.length !== o.buyers.length || JSON.stringify([...all].sort((a, b) => a - b)) !== JSON.stringify([...o.buyers].sort((a, b) => a - b))) { ok = false; why = 'lost ' + o._id; }
});
print(ok ? 'OK' : 'NG ' + why);
''')
b.nt('베스트셀러만 구매자 목록을 따로 빼기(이상치 패턴)',
     MONGO_NOTE + '\n\n`books` 는 `{_id, title, buyers: [구매자 id...]}` 입니다. 책 대부분은 구매자가 수백 명 안쪽인데, 베스트셀러 몇 권은 수천 명이라 문서가 커지고 목록 화면까지 느려집니다. 이상치 패턴으로 바꾸세요.\n'
     '- 구매자가 **1000명을 넘는 책**만: `buyers` 에는 **앞의 1000명**(지금 배열 순서 그대로)만 남기고 `hasExtras: true` 를 단다. 나머지 구매자는 `book_extras` 컬렉션에 `{bookId, buyers: [...]}` 문서로 옮기되, 문서 하나에 **1000명까지** 담는다.\n'
     '- 1000명 이하인 책은 손대지 않는다(`hasExtras` 도 달지 않는다).\n\n구매자가 하나도 빠지거나 겹치면 안 됩니다. `books_before` 는 채점용 원본이니 고치지 마세요.',
     '배열 길이가 기준을 넘는지는 배열 원소의 위치(인덱스 번호)를 필드 경로로 써서 찾을 수 있습니다. 나누기는 mongosh(JavaScript) 반복문으로 하면 편합니다.',
     "mongosh --quiet lab --eval '\n"
     'db.books.find({"buyers.1000": {$exists: true}}).forEach(b => {\n'
     '  const rest = b.buyers.slice(1000);\n'
     '  for (let i = 0; i < rest.length; i += 1000) db.book_extras.insertOne({bookId: b._id, buyers: rest.slice(i, i + 1000)});\n'
     '  db.books.updateOne({_id: b._id}, {$set: {buyers: b.buyers.slice(0, 1000), hasExtras: true}});\n});\n'
     "print(db.books.countDocuments({hasExtras: true}), db.book_extras.countDocuments())'\n\n"
     '# 흔한 경우(문서 하나로 끝)는 그대로 빠르고, 드문 큰 문서만 hasExtras 를 보고 book_extras 를 더 읽는다. 앱 코드가 두 경우를 모두 알아야 한다는 것이 대가다',
     mongo_setup(JS4),
     [chk('큰 책만 앞 1000명과 표시를 남기고 나머지를 1000명 단위로 옮겼고 빠진 구매자가 없다', CHK4 + ' | grep -qx OK')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    5: '''# 세션을 열고, 그 세션으로 붙은 DB 를 d 라는 이름으로 쓴다. 트랜잭션에 넣을 일은 모두 d 로 해야 한다
# 잔액 확인도 트랜잭션 안에 넣는다. 안에서 throw 하면 지금까지 한 일이 모두 되돌려진다
```edit /srv/lab/transfer.sh
 const from = '$1', to = '$2', amt = Number('$3');
-const a = db.accounts.findOne({_id: from});
-if (a.balance < amt) { print('insufficient'); quit(1); }
-db.accounts.updateOne({_id: from}, {\\$inc: {balance: -amt}});
+const s = db.getMongo().startSession();
+const d = s.getDatabase('lab');
+try {
+s.withTransaction(() => {
+const a = d.accounts.findOne({_id: from});
+if (a.balance < amt) throw new Error('insufficient');
+d.accounts.updateOne({_id: from}, {\\$inc: {balance: -amt}});
 if (require('fs').existsSync('/srv/lab/crash')) throw new Error('crash after debit');   // 장애 흉내(지우지 않는다)
```

# 더하기와 기록까지가 한 트랜잭션이다. 던져진 오류의 글(insufficient)은 catch 에서 찍는다
```edit /srv/lab/transfer.sh
-db.accounts.updateOne({_id: to}, {\\$inc: {balance: amt}});
-db.ledger.insertOne({from, to, amt, at: new Date()});
+d.accounts.updateOne({_id: to}, {\\$inc: {balance: amt}});
+d.ledger.insertOne({from, to, amt, at: new Date()});
+});
 print('done');
+} catch (e) { print(e.message); quit(1); }
 "
```

sh /srv/lab/transfer.sh A1 A2 10

# 트랜잭션 안의 쓰기는 커밋 전까지 밖에서 보이지 않고, 실패하면 모두 되돌려진다. 같은 문서를 동시에 고치는 트랜잭션은 하나가 WriteConflict 로 되돌려져 다시 돌며 바뀐 잔액을 읽는다. 한 문서 안에서 끝나는 일(잔액 조건부 $inc)이면 트랜잭션 없이도 원자적이니, 트랜잭션은 여러 문서를 함께 맞춰야 할 때 쓴다''',
    6: '''# 고객마다, 그 고객의 주문에 id·이름·도시를 복사한다
mongosh --quiet lab --eval '
db.customers.find().forEach(c => {
  db.orders.updateMany({customerId: c._id}, {$set: {customer: {id: c._id, name: c.name, city: c.city}}});
})'
mongosh --quiet lab --eval 'db.orders.findOne()'

# 이름을 바꾸는 곳에서 주문의 복사본도 함께 바꾼다. 셸의 큰따옴표 안이라 $set 의 $ 앞에 \\ 를 붙인다
cat > /srv/lab/rename.sh <<'EOF'
#!/bin/sh
mongosh --quiet lab --eval "
db.customers.updateOne({_id: Number('$1')}, {\\$set: {name: '$2'}});
db.orders.updateMany({customerId: Number('$1')}, {\\$set: {'customer.name': '$2'}});
"
EOF
sh /srv/lab/rename.sh 1 Minsu
mongosh --quiet lab --eval 'db.orders.findOne({customerId: 1})'

# 확장 참조는 조인을 없애는 대신 복사본을 갱신하는 책임이 생긴다. 이름처럼 드물게 바뀌는 필드만 복사하고, 바뀔 때 함께 고치는 곳(여기서는 rename.sh)을 한 군데로 모은다''',
    7: '''# firstSeen 은 $setOnInsert 로 옮겨 새로 만들 때만 넣는다. lastSeen 은 $currentDate 로 DB 서버의 시각을 넣는다
```edit /srv/lab/seen.sh
 mongosh --quiet lab --eval "
-db.devices.updateOne({_id: '$1'}, {\\$set: {ip: '$2', firstSeen: new Date(), lastSeen: new Date()}, \\$inc: {hits: 1}}, {upsert: true});
+db.devices.updateOne({_id: '$1'}, {\\$set: {ip: '$2'}, \\$setOnInsert: {firstSeen: new Date()}, \\$currentDate: {lastSeen: true}, \\$inc: {hits: 1}}, {upsert: true});
 print('ok');
```

# 두 번 불러 firstSeen 은 그대로이고 lastSeen 과 hits 만 바뀌는지 본다
sh /srv/lab/seen.sh dev-1 10.1.1.1; mongosh --quiet lab --eval 'db.devices.findOne({_id: "dev-1"})'
sleep 1; sh /srv/lab/seen.sh dev-1 10.1.1.2; mongosh --quiet lab --eval 'db.devices.findOne({_id: "dev-1"})'

# $setOnInsert 는 upsert 가 새로 만들 때만 적용된다. 같은 필드를 $set 과 $setOnInsert 에 함께 두면 "conflict" 오류다. $currentDate 는 DB 서버 시각이라 앱 서버 시계가 어긋나도 순서가 맞는다'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    8: dict(file='/srv/lab/split.js', runs=['mongosh --quiet lab /srv/lab/split.js'], mark='//', desc=[('채점용 원본이니 고치지 마세요.', '채점용 원본이니 고치지 마세요.\n\n두 곳을 모두 채운 뒤 `mongosh --quiet lab /srv/lab/split.js` 로 돌립니다. 하나만 채우고 돌리면 구매자를 잃거나 두 번 담으니, 그랬다면 문제를 다시 여세요.')], hint='배열의 일부는 `배열.slice(시작, 끝)` 으로 자릅니다(끝 번호는 빠집니다). 문서 넣기는 `db.book_extras.insertOne({...})`, 고치기는 `db.books.updateOne({_id: b._id}, {$set: {...}})` 입니다.', code=r'''
// 실행: mongosh --quiet lab /srv/lab/split.js
const MAX = 1000;

// buyers 의 1001번째(번호 1000) 원소가 있는 책 = 구매자가 1000명을 넘는 책
db.books.find({"buyers.1000": {$exists: true}}).forEach(b => {
  const rest = b.buyers.slice(MAX);        // 1001번째부터 끝까지
  for (let i = 0; i < rest.length; i += MAX) {
    #[ rest 의 i 번째부터 MAX 명을 book_extras 에 문서 하나로 넣는다: {bookId, buyers}
    #> slice(시작, 끝)은 끝을 빼고 자른다
    db.book_extras.insertOne({bookId: b._id, buyers: rest.slice(i, i + MAX)});
    #]
  }
  #[ 이 책의 buyers 를 앞의 MAX 명으로 줄이고 hasExtras: true 를 단다
  #> 나머지를 옮긴 뒤에 줄여야 중간에 멈춰도 잃는 구매자가 없다
  db.books.updateOne({_id: b._id}, {$set: {buyers: b.buyers.slice(0, MAX), hasExtras: true}});
  #]
});
print("나눈 책", db.books.countDocuments({hasExtras: true}), "넘친 문서", db.book_extras.countDocuments());
'''),
})

if __name__ == '__main__':
    preview(b)
