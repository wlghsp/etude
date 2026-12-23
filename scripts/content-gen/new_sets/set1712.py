import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, MONGO_NOTE, MONGO_DOCS, put, mongo_setup, mq
# 세트 1712: NoSQL·시계열 단원 187(MongoDB 문서 모델링과 CRUD) 세 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-21 Jiho 승인(단원당 2세트 → 4세트 보강).
# 1691 은 find 조건·updateMany·$elemMatch·포함 모델, 1701 은 upsert $inc 카운터·arrayFilters·ordered:false·findOneAndUpdate 가져가기였다.
# 여기서는 쓰기 쪽 연산자를 더 다룬다: $min·$max 로 경쟁 없이 최저·최고 갱신, bulkWrite 로 왕복 줄이기, 버전 필드 낙관적 잠금, 업데이트 파이프라인으로 계산 필드.
# "한 번에" 를 요구하는 실습은 serverStatus().metrics.commands 의 update·insert·delete 명령 수가 setup 뒤 얼마나 늘었는지로 본다(setup 이 기준값을 /var/tmp/.lab_cmd 에 둔다).
# mongosh 한 번이 메모리를 꽤 써서(nosql 등급 1GiB) 12개를 동시에 띄우자 OOM 으로 Killed 가 났다. 동시 실행은 4개까지 둔다.
# 실제로 확인한 것(8.0, mongosh 2.14): ordered:false bulkWrite 에 updateOne 30개·deleteOne 2개·insertOne 1개를 주면 update·delete·insert 명령이 하나씩만 는다.
#   updateOne 을 3번 따로 부르면 update 명령이 3 는다. 파이프라인 updateMany 는 update 명령 1.

DOCS = MONGO_DOCS + [{"title": "MongoDB 매뉴얼: Update Operators ($min·$max·$inc)", "url": "https://www.mongodb.com/docs/manual/reference/operator/update/"},
                     {"title": "MongoDB 매뉴얼: db.collection.bulkWrite()", "url": "https://www.mongodb.com/docs/manual/reference/method/db.collection.bulkWrite/"},
                     {"title": "MongoDB 매뉴얼: Updates with Aggregation Pipeline", "url": "https://www.mongodb.com/docs/manual/tutorial/update-documents-with-aggregation-pipeline/"}]

# setup 뒤 명령 수 기준값: "update delete insert"
CMD_BASE = r'''mongosh --quiet lab --eval 'const m = db.serverStatus().metrics.commands; print([m.update.total, m.delete.total, m.insert.total].map(String).join(" "))' > /var/tmp/.lab_cmd
'''
CMD_JS = r'''
const m = db.serverStatus().metrics.commands;
const base = require('fs').readFileSync('/var/tmp/.lab_cmd', 'utf8').trim().split(' ').map(Number);
const d = [Number(m.update.total) - base[0], Number(m.delete.total) - base[1], Number(m.insert.total) - base[2]];
'''

b = SetBuilder(1712, 'MongoDB 문서 3: 최저·최고값 갱신, 묶어서 쓰기(bulkWrite), 버전 필드로 덮어쓰기 막기, 계산 필드 한 번에',
               '읽고 나서 쓰지 않고 서버가 한 번에 바꾸게 하는 쓰기 방법을 더 익힙니다. $min·$max 로 최저·최고가를 경쟁 없이 갱신하고, '
               '바뀐 목록을 bulkWrite 한 번으로 보내고, 버전 필드로 남의 수정을 덮어쓰지 않게 하고, 업데이트 파이프라인으로 계산 필드를 채웁니다.',
               'linux-nosql', 'NoSQL·시계열', 187, 26, '🍃', DOCS, 1712)
b.use_case = '가격 집계·일괄 반영·관리 화면 동시 수정처럼 여러 요청이 같은 문서를 건드리는 곳에서, 값이 빠지거나 덮이지 않는 MongoDB 쓰기를 고를 수 있어요.'

b.choice('들어온 값이 더 낮을 때만 바꾸기',
         '상품마다 지금까지 본 최저가(`low`)를 문서에 둡니다. 여러 서버가 동시에 가격을 보내도 최저가가 틀리지 않게 하려면 어떤 쓰기가 맞습니까?',
         '비교와 쓰기를 서버가 한 문서 안에서 한 번에 하게 하세요.',
         ['updateOne({sku}, {$min: {low: 가격}})', 'findOne 으로 low 를 읽고 작으면 $set 으로 쓴다', 'updateOne({sku}, {$set: {low: 가격}})', 'updateOne({sku}, {$inc: {low: 가격 - 이전값}})'], 0,
         '`$min` 은 주어진 값이 지금 값보다 작을 때만 바꾸고(필드가 없으면 만듭니다), 한 문서 안에서 원자적으로 비교·쓰기를 하므로 동시에 와도 가장 작은 값이 남습니다. '
         '읽고 비교한 뒤 쓰면 그 사이에 들어온 더 작은 값을 덮을 수 있고, 무조건 $set 은 마지막 값이 이깁니다. $inc 에 쓸 이전값도 결국 읽어야 해 같은 문제가 생깁니다.')
b.choice('`$set` 에 필드 이름을 적으면',
         '`db.orders.updateMany({}, {$set: {total: "$amount"}})` 를 실행했더니 모든 주문의 total 이 문자열 `"$amount"` 가 되었습니다. 다른 필드 값으로 계산하려면?',
         '`$필드` 를 "그 필드의 값" 으로 읽는 것은 집계 식 안에서뿐입니다.',
         ['갱신 내용을 대괄호로 감싼 집계 파이프라인으로 준다', '$set 대신 $inc 로 바꾸면 값을 읽어 온다', '"$amount" 를 따옴표 없이 적으면 값으로 읽는다', 'updateMany 대신 replaceOne 을 쓰면 계산된다'], 0,
         '보통 갱신 문서(`{$set: {...}}`)의 값은 글자 그대로 들어갑니다. 갱신을 `[{$set: {total: "$amount"}}]` 처럼 파이프라인으로 주면 `$amount` 가 그 문서의 필드 값이 되고, `$multiply`·`$sum` 같은 식도 씁니다(4.2부터). '
         '$inc 는 숫자만 더하고, 따옴표 없는 `$amount` 는 JS 변수로 읽혀 ReferenceError 가 나며, replaceOne 도 값을 글자 그대로 넣습니다.')
b.choice('버전 조건 갱신이 0건을 바꿨다',
         '`updateOne({_id: 7, version: 3}, {$set: {title: "새 제목"}, $inc: {version: 1}})` 의 결과가 `matchedCount: 0` 입니다. 문서 7 은 있습니다. 어떤 뜻이고 무엇을 해야 합니까?',
         '필터에 넣은 version 3 이 지금도 맞는지 생각해 보세요.',
         ['읽은 뒤 누가 먼저 고쳤으니 다시 읽고 사용자에게 알린다', '쓰기가 느렸으니 같은 명령을 그대로 다시 보낸다', 'version 조건을 빼고 다시 보내 덮어쓰게 한다', '문서가 잠겨 있으니 잠금이 풀릴 때까지 기다린다'], 0,
         '낙관적 잠금은 잠그지 않고, 쓸 때 "내가 읽은 버전 그대로인가" 를 필터로 확인합니다. 0건이면 그 사이 다른 사람이 고쳐 버전이 올라간 것이니, 최신 문서를 다시 읽어 합치거나 사용자에게 충돌을 알립니다. '
         '같은 명령을 다시 보내도 계속 0건이고, 조건을 빼면 남의 수정을 덮습니다. MongoDB 는 이 쓰기 때문에 문서를 잠가 두지 않습니다.')
b.fill('바뀐 목록을 한 번에 보내기',
       '가격 변경 여러 건과 단종 상품 삭제를 왕복 한 번으로 보내고, 하나가 실패해도 나머지는 계속 적용합니다. 빈칸을 채우세요.',
       '여러 종류의 쓰기를 한 목록으로 받는 메서드와, 실패에서 멈추지 않게 하는 옵션 값입니다.',
       'db.products.{0}([\n  {updateOne: {filter: {sku: "A1"}, update: {$set: {price: 1200}}}},\n  {updateOne: {filter: {sku: "B7"}, update: {$set: {price: 800}}}},\n  {deleteOne: {filter: {sku: "Z9"}}}\n], {ordered: {1}})',
       ['bulkWrite', 'false', 'insertMany', 'true', 'updateMany', '"majority"'], [0, 1],
       '`bulkWrite` 는 insertOne·updateOne·updateMany·deleteOne·replaceOne 을 섞은 목록을 받아 종류별로 묶어 서버에 보냅니다. 수천 건을 하나씩 보내는 왕복을 크게 줄입니다. '
       '`ordered: false` 면 실패한 것만 빼고 나머지를 계속하고(순서도 서버가 정함), 기본 `true` 는 첫 실패에서 멈춥니다. 여러 문서를 묶어도 트랜잭션은 아닙니다.')

# ---- 실습 1: $min·$max·$inc
OBS = '''#!/bin/sh
# 사용: sh /srv/lab/observe.sh <sku> <가격>
# 가격을 하나 관측해 prices 컬렉션의 그 상품 통계(n: 관측 수, sum: 합, low: 최저, high: 최고)를 갱신한다. 상품 문서가 없으면 만든다.
mongosh --quiet lab --eval "
const sku = '$1', p = Number('$2');
const d = db.prices.findOne({_id: sku}) || {n: 0, sum: 0, low: p, high: p};
sleep(300);   // 다른 일을 하는 시간(지우지 않는다)
db.prices.replaceOne({_id: sku}, {n: d.n + 1, sum: d.sum + p, low: Math.min(d.low, p), high: Math.max(d.high, p)}, {upsert: true});
print('ok');
"
'''
JS1 = r'''
const docs = [];
for (let i = 1; i <= 50; i++) { const a = 1000 + Math.floor(Math.random() * 9000), c = 1000 + Math.floor(Math.random() * 9000);
  docs.push({ _id: 'P' + i, n: 3, sum: a * 2 + c, low: Math.min(a, c), high: Math.max(a, c) }); }
db.prices.insertMany(docs);
'''
CHK1 = ("grep -qF 'sleep(300)' /srv/lab/observe.sh && " + r'''S=Z$(date +%s%N); i=0; for p in 5300 2900 7000 4100; do i=$((i+1)); sh /srv/lab/observe.sh $S $p > /tmp/.o1_$i 2>&1 & done; wait; '''
        + mq(r'''
const sku = db.prices.find({ _id: /^Z/ }).sort({ _id: -1 }).limit(1).toArray()[0] || {};
const ok = sku.n === 4 && sku.sum === 19300 && sku.low === 2900 && sku.high === 7000;
db.prices.deleteOne({ _id: sku._id });
print(ok ? 'OK' : 'NG ' + JSON.stringify(sku));
''') + ' | grep -qx OK')
CHK1_OLD = ('K=P$(( 1 + $(date +%s) % 50 )); export K; ' + mq(r'''const d = db.prices.findOne({ _id: process.env.K }); require('fs').writeFileSync('/tmp/.o1b', JSON.stringify(d));''', uri='lab')
            + '; sh /srv/lab/observe.sh $K 10 >/dev/null & sh /srv/lab/observe.sh $K 99999 >/dev/null & wait; '
            + mq(r'''
const b = JSON.parse(require('fs').readFileSync('/tmp/.o1b', 'utf8'));
const d = db.prices.findOne({ _id: b._id });
const ok = d.n === b.n + 2 && d.sum === b.sum + 100009 && d.low === 10 && d.high === 99999;
db.prices.replaceOne({ _id: b._id }, b);
print(ok ? 'OK' : 'NG ' + JSON.stringify(d));
''') + ' | grep -qx OK')
b.nt('동시에 와도 최저·최고가가 틀리지 않게($min·$max)',
     MONGO_NOTE + '\n\n가격 수집기가 `sh /srv/lab/observe.sh <sku> <가격>` 으로 관측값을 보내면, `prices` 의 상품 문서(`{_id: sku, n, sum, low, high}`)가 갱신됩니다. '
     '수집기 여러 대가 동시에 보내자 관측 수가 모자라고 최저가가 틀리게 남습니다. 확인해 보세요:\n'
     '```\nfor p in 500 300 900; do sh /srv/lab/observe.sh T1 $p & done; wait\nmongosh --quiet lab --eval \'printjson(db.prices.findOne({_id: "T1"}))\'\n```\n'
     '`observe.sh` 를 고쳐, 읽지 않고 **업데이트 한 번**으로 관측 수·합·최저·최고를 갱신하게 하세요(상품 문서가 없으면 만듭니다). `sleep(300)` 줄은 그대로 둡니다. '
     '채점은 새 상품에 가격 4개를 동시에 보내고, 기존 상품에 더 낮은 값과 더 높은 값을 동시에 보냅니다.',
     '한 문서 안에서 서버가 비교해 바꾸는 갱신 연산자(객관식 1 참고)와 더하기 연산자를 한 업데이트에 함께 쓸 수 있습니다. 없으면 만드는 옵션도 함께 줍니다.',
     "cat > /srv/lab/observe.sh <<'EOF'\n#!/bin/sh\nmongosh --quiet lab --eval \"\nconst sku = '$1', p = Number('$2');\nsleep(300);\n"
     "db.prices.updateOne({_id: sku}, {\\$inc: {n: 1, sum: p}, \\$min: {low: p}, \\$max: {high: p}}, {upsert: true});\nprint('ok');\n\"\nEOF\n"
     "for p in 500 300 900; do sh /srv/lab/observe.sh T1 $p & done; wait\nmongosh --quiet lab --eval 'printjson(db.prices.findOne({_id: \"T1\"}))'\n\n"
     '# $inc·$min·$max 는 한 문서 안에서 원자적으로 비교·계산하므로 동시에 와도 빠지는 값이 없다. upsert 로 처음 만들 때도 $min·$max 가 그 값을 넣는다',
     mongo_setup(JS1, files={f'{L}/observe.sh': OBS}),
     [chk('sleep 줄을 두고 새 상품에 동시에 보낸 4개가 모두 반영된다', CHK1),
      chk('기존 상품에 동시에 보낸 더 낮은 값·더 높은 값이 모두 반영된다', CHK1_OLD)])

# ---- 실습 2: bulkWrite
JS2 = r'''
const docs = [];
for (let i = 1; i <= 200; i++) docs.push({ sku: 'S' + String(i).padStart(3, '0'), name: 'item' + i, price: 1000 + Math.floor(Math.random() * 90) * 100 });
db.products.insertMany(docs);
db.products.createIndex({ sku: 1 }, { unique: true });
const pick = () => docs[Math.floor(Math.random() * docs.length)].sku;
const used = new Set(), ch = [];
while (ch.length < 40) { const s = pick(); if (used.has(s)) continue; used.add(s); ch.push({ op: 'price', sku: s, price: 1000 + Math.floor(Math.random() * 90) * 100 }); }
while (ch.length < 46) { const s = pick(); if (used.has(s)) continue; used.add(s); ch.push({ op: 'discontinue', sku: s }); }
for (let i = 0; i < 4; i++) ch.push({ op: 'new', sku: 'N' + i + Math.floor(Math.random() * 1000), name: 'new' + i, price: 5000 + i * 100 });
for (let i = ch.length - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [ch[i], ch[j]] = [ch[j], ch[i]]; }
require('fs').writeFileSync('/srv/lab/changes.json', JSON.stringify(ch, null, 1));
const exp = {}; docs.forEach(d => exp[d.sku] = d.price);
ch.forEach(c => { if (c.op === 'price') exp[c.sku] = c.price; else if (c.op === 'discontinue') delete exp[c.sku]; else exp[c.sku] = c.price; });
require('fs').writeFileSync('/var/tmp/.lab_exp', JSON.stringify(exp));
'''
CHK2_STATE = mq(r'''
const exp = JSON.parse(require('fs').readFileSync('/var/tmp/.lab_exp', 'utf8'));
const got = {}; db.products.find({}, { _id: 0, sku: 1, price: 1 }).forEach(d => got[d.sku] = d.price);
const k1 = Object.keys(exp).sort(), k2 = Object.keys(got).sort();
print(JSON.stringify(k1) === JSON.stringify(k2) && k1.every(k => exp[k] === got[k]) && db.products.countDocuments({ name: /^new/ }) === 4 ? 'OK' : 'NG ' + k1.length + '/' + k2.length);
''')
CHK2_CMD = mq(CMD_JS + "print(d[0] >= 1 && d[0] <= 3 && d[1] >= 1 && d[1] <= 3 && d[2] >= 1 && d[2] <= 3 ? 'OK' : 'NG ' + d.join(','));")
b.nt('바뀐 목록 50건을 bulkWrite 한 번으로',
     MONGO_NOTE + '\n\n상품 시스템에서 받은 변경 목록 `/srv/lab/changes.json` 을 `products` 에 반영해야 합니다. 항목은 세 종류입니다.\n'
     '- `{op: "price", sku, price}`: 그 상품의 가격을 바꾼다.\n- `{op: "discontinue", sku}`: 그 상품을 지운다.\n- `{op: "new", sku, name, price}`: 새 상품을 넣는다.\n\n'
     '50건을 하나씩 보내면 왕복이 50번이라 느립니다. **`bulkWrite` 한 번**으로 모두 반영하세요(실패한 것이 있어도 나머지는 계속). '
     '채점은 결과와 함께, 이 문제를 연 뒤 서버가 받은 update·delete·insert 명령 수를 봅니다(종류마다 3번까지). 하나씩 고쳐 보며 연습했다면 문제를 다시 열어 처음부터 하세요.',
     'mongosh 스크립트에서 `JSON.parse(require("fs").readFileSync(파일, "utf8"))` 로 목록을 읽고, `map` 으로 bulkWrite 의 연산 문서(`{updateOne: {...}}`, `{deleteOne: {...}}`, `{insertOne: {document: ...}}`)로 바꿉니다.',
     "mongosh --quiet lab --eval '\n"
     'const ch = JSON.parse(require("fs").readFileSync("/srv/lab/changes.json", "utf8"));\n'
     'const ops = ch.map(c => c.op === "price" ? {updateOne: {filter: {sku: c.sku}, update: {$set: {price: c.price}}}}\n'
     '                    : c.op === "discontinue" ? {deleteOne: {filter: {sku: c.sku}}}\n'
     '                    : {insertOne: {document: {sku: c.sku, name: c.name, price: c.price}}});\n'
     "printjson(db.products.bulkWrite(ops, {ordered: false}))'\n\n"
     '# bulkWrite 는 종류별로 묶어 명령 몇 개로 보낸다(ordered: false 면 순서를 섞어 더 잘 묶는다). 같은 문서를 여러 번 바꾸는 목록이라면 순서가 중요하니 ordered: true 로 둔다',
     mongo_setup(JS2, after=CMD_BASE),
     [chk('변경 목록대로 가격·삭제·새 상품이 반영됐다', CHK2_STATE + ' | grep -qx OK'),
      chk('update·delete·insert 명령을 종류마다 3번 안에 보냈다', CHK2_CMD + ' | grep -qx OK')])

# ---- 실습 3: 낙관적 잠금
EDIT = '''#!/bin/sh
# 사용: sh /srv/lab/edit.sh <문서 번호> <새 제목>
# 관리 화면의 "제목 고치기". 문서를 읽어 화면에 띄우고, 사람이 고치는 동안(1초) 기다렸다가 저장한다. 저장하면 saved 를 찍는다.
mongosh --quiet lab --eval "
const id = Number('$1'), title = '$2';
const d = db.notices.findOne({_id: id});
sleep(1000);   // 사람이 화면에서 고치는 시간(지우지 않는다)
db.notices.updateOne({_id: id}, {\\$set: {title: title, version: d.version + 1}});
print('saved');
"
'''
JS3 = r'''
const docs = [];
for (let i = 1; i <= 30; i++) docs.push({ _id: i, title: 'notice ' + i, version: 1 + Math.floor(Math.random() * 5) });
db.notices.insertMany(docs);
'''
CHK3 = ("grep -qF 'sleep(1000)' /srv/lab/edit.sh && " + r'''I=$(( 1 + $(date +%s) % 30 )); V=$(mongosh --quiet lab --eval "print(db.notices.findOne({_id: $I}).version)"); '''
        r'''A=a$(date +%s%N); B=b$(date +%s%N); sh /srv/lab/edit.sh $I $A > /tmp/.e3a 2>&1 & sh /srv/lab/edit.sh $I $B > /tmp/.e3b 2>&1 & wait; '''
        r'''T=$(mongosh --quiet lab --eval "const d = db.notices.findOne({_id: $I}); print(d.title + ' ' + d.version)"); '''
        r'''if grep -q saved /tmp/.e3a && grep -q conflict /tmp/.e3b; then W=$A; elif grep -q saved /tmp/.e3b && grep -q conflict /tmp/.e3a; then W=$B; else exit 1; fi; '''
        r'''[ "$T" = "$W $((V + 1))" ]''')
CHK3_SEQ = (r'''I=$(( 1 + ($(date +%s) + 7) % 30 )); V=$(mongosh --quiet lab --eval "print(db.notices.findOne({_id: $I}).version)"); '''
            r'''C=c$(date +%s%N); sh /srv/lab/edit.sh $I $C | grep -q saved && '''
            r'''[ "$(mongosh --quiet lab --eval "const d = db.notices.findOne({_id: $I}); print(d.title + ' ' + d.version)")" = "$C $((V + 1))" ]''')
b.nt('두 사람이 동시에 고칠 때 덮어쓰지 않게(버전 필드)',
     MONGO_NOTE + '\n\n공지 `notices` 는 `{_id, title, version}` 입니다. 관리 화면의 저장은 `sh /srv/lab/edit.sh <번호> <새 제목>` 이 합니다. '
     '두 관리자가 같은 공지를 동시에 고치면 둘 다 "saved" 가 나오지만 한 사람의 수정은 조용히 사라집니다.\n\n'
     '`edit.sh` 를 고쳐 **낙관적 잠금**을 하세요.\n- 읽을 때 본 `version` 이 저장하는 순간에도 같을 때만 제목을 바꾸고 `version` 을 1 올린 뒤 `saved` 를 찍는다.\n'
     '- 그 사이 누가 먼저 고쳤으면 아무것도 바꾸지 않고 `conflict` 를 찍는다(다시 시도하지 않는다).\n\n`sleep(1000)` 줄은 그대로 둡니다. 채점은 같은 공지를 두 번 동시에 고쳐 봅니다.',
     '필터에 읽은 version 을 함께 넣고, 결과의 `matchedCount`(또는 `modifiedCount`)로 성공을 가립니다. 셸 안의 `$` 는 `\\$` 로 씁니다.',
     "cat > /srv/lab/edit.sh <<'EOF'\n#!/bin/sh\nmongosh --quiet lab --eval \"\nconst id = Number('$1'), title = '$2';\nconst d = db.notices.findOne({_id: id});\nsleep(1000);\n"
     "const r = db.notices.updateOne({_id: id, version: d.version}, {\\$set: {title: title}, \\$inc: {version: 1}});\n"
     "print(r.matchedCount === 1 ? 'saved' : 'conflict');\n\"\nEOF\n"
     'sh /srv/lab/edit.sh 3 hello & sh /srv/lab/edit.sh 3 world & wait\n\n'
     '# 잠그지 않고 "내가 읽은 버전 그대로일 때만" 쓰므로 충돌이 드문 곳에서 빠르다. 충돌이 잦으면 다시 읽어 합치거나 순서를 한 곳으로 모으는 설계를 검토한다',
     mongo_setup(JS3, files={f'{L}/edit.sh': EDIT}),
     [chk('sleep 줄을 두고 같은 공지를 동시에 고치면 하나만 저장되고 하나는 conflict 다', CHK3),
      chk('혼자 고치면 저장되고 버전이 1 오른다', CHK3_SEQ)])

# ---- 실습 4: 업데이트 파이프라인으로 계산 필드
JS4 = r'''
const docs = [];
for (let i = 1; i <= 3000; i++) {
  const items = Array.from({ length: 1 + Math.floor(Math.random() * 4) }, () => ({ qty: 1 + Math.floor(Math.random() * 5), price: (1 + Math.floor(Math.random() * 50)) * 100 }));
  docs.push({ _id: i, items, discount: [0, 0, 500, 1000, 2000][Math.floor(Math.random() * 5)] });
}
db.orders.insertMany(docs);
'''
CHK4_STATE = mq(r'''
let bad = 0;
db.orders.find().forEach(d => { const t = d.items.reduce((s, x) => s + x.qty * x.price, 0) - d.discount; if (d.total !== t) bad++; });
print(bad === 0 && db.orders.countDocuments() === 3000 ? 'OK' : 'NG ' + bad);
''')
CHK4_CMD = mq(CMD_JS + "print(d[0] >= 1 && d[0] <= 3 && d[2] === 0 && d[1] === 0 ? 'OK' : 'NG ' + d.join(','));")
b.nt('주문 3000건의 합계를 업데이트 한 번에',
     MONGO_NOTE + '\n\n`orders` 는 `{_id, items: [{qty, price}], discount}` 입니다. 목록 화면에서 매번 합계를 계산하지 않도록 **계산 필드** `total` 을 주문 문서에 두기로 했습니다.\n\n'
     '모든 주문에 `total = Σ(qty × price) − discount` 를 채우세요. 문서마다 따로 보내지 말고 **업데이트 명령 한 번**으로 합니다(채점은 이 문제를 연 뒤 서버가 받은 update 명령 수를 봅니다, 3번까지). '
     '문서를 지우거나 다시 넣지 마세요.',
     '갱신 내용을 집계 파이프라인으로 주면(객관식 2) 같은 문서의 배열 필드를 계산식에 쓸 수 있습니다. 배열 원소마다 계산하고 더하는 집계 연산자를 찾아보세요.',
     "mongosh --quiet lab --eval '\n"
     'db.orders.updateMany({}, [{$set: {total: {$subtract: [\n'
     '  {$sum: {$map: {input: \"$items\", in: {$multiply: [\"$$this.qty\", \"$$this.price\"]}}}}, \"$discount\"]}}}]);\n'
     "printjson(db.orders.findOne())'\n\n"
     '# 계산 필드 패턴: 읽기가 많고 값이 쓰기 때만 바뀌면 쓸 때 계산해 둔다. 앞으로 items 를 바꾸는 쓰기도 같은 파이프라인으로 total 을 함께 갱신해야 어긋나지 않는다',
     mongo_setup(JS4, after=CMD_BASE),
     [chk('모든 주문의 total 이 맞다', CHK4_STATE + ' | grep -qx OK'),
      chk('update 명령 한 번(3번 안)으로 했고 지우거나 넣지 않았다', CHK4_CMD + ' | grep -qx OK')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import plain
plain(b, {
    5: '''# 읽은 값으로 계산해 통째로 덮어쓰면, 기다리는 동안 다른 수집기가 쓴 값이 사라진다. 읽는 줄을 지운다
```edit /srv/lab/observe.sh
 const sku = '$1', p = Number('$2');
-const d = db.prices.findOne({_id: sku}) || {n: 0, sum: 0, low: p, high: p};
 sleep(300);   // 다른 일을 하는 시간(지우지 않는다)
```

# 계산을 서버에 맡긴다. $inc 는 더하고, $min·$max 는 더 작거나 클 때만 바꾼다. 셸의 큰따옴표 안이라 $ 앞에 \\ 를 붙인다
```edit /srv/lab/observe.sh
 sleep(300);   // 다른 일을 하는 시간(지우지 않는다)
-db.prices.replaceOne({_id: sku}, {n: d.n + 1, sum: d.sum + p, low: Math.min(d.low, p), high: Math.max(d.high, p)}, {upsert: true});
+db.prices.updateOne({_id: sku}, {\\$inc: {n: 1, sum: p}, \\$min: {low: p}, \\$max: {high: p}}, {upsert: true});
 print('ok');
```

for p in 500 300 900; do sh /srv/lab/observe.sh T1 $p & done; wait
mongosh --quiet lab --eval 'db.prices.findOne({_id: "T1"})'

# $inc·$min·$max 는 한 문서 안에서 원자적으로 비교·계산하므로 동시에 와도 빠지는 값이 없다. upsert 로 처음 만들 때도 $min·$max 가 그 값을 넣는다''',
    7: '''# 읽을 때 본 version 을 조건에 넣는다. 그 사이 누가 고쳤으면 맞는 문서가 없어(matchedCount 0) 아무것도 바뀌지 않는다
```edit /srv/lab/edit.sh
-db.notices.updateOne({_id: id}, {\\$set: {title: title, version: d.version + 1}});
-print('saved');
+const r = db.notices.updateOne({_id: id, version: d.version}, {\\$set: {title: title, version: d.version + 1}});
+print(r.matchedCount === 1 ? 'saved' : 'conflict');
 "
```

# 동시에 고치면 하나는 saved, 하나는 conflict 가 나온다
sh /srv/lab/edit.sh 3 hello & sh /srv/lab/edit.sh 3 world & wait

# 잠그지 않고 "내가 읽은 버전 그대로일 때만" 쓰므로 충돌이 드문 곳에서 빠르다. 충돌이 잦으면 다시 읽어 합치거나 순서를 한 곳으로 모으는 설계를 검토한다'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    6: dict(file='/srv/lab/apply.js', runs=['mongosh --quiet lab /srv/lab/apply.js'], mark='//', desc=[('하나씩 고쳐 보며 연습했다면 문제를 다시 열어 처음부터 하세요.', '다 채운 뒤 `mongosh --quiet lab /srv/lab/apply.js` 로 돌립니다. 여러 번 돌려 명령 수가 넘쳤다면 문제를 다시 열어 처음부터 하세요.')], hint='bulkWrite 는 할 일의 배열을 받습니다. 지우기는 `{deleteOne: {filter: {...}}}`, 넣기는 `{insertOne: {document: {...}}}` 이고, 두 번째 인자 `{ordered: false}` 는 실패한 것이 있어도 나머지를 계속하게 합니다.', code=r'''
// 실행: mongosh --quiet lab /srv/lab/apply.js
const fs = require("fs");
const changes = JSON.parse(fs.readFileSync("/srv/lab/changes.json", "utf8"));

const ops = [];     // bulkWrite 에 넘길 할 일 목록
for (const c of changes) {
  // 가격 바꾸기는 이렇게 적는다
  if (c.op === "price") ops.push({updateOne: {filter: {sku: c.sku}, update: {$set: {price: c.price}}}});
  #[ c.op 가 "discontinue" 면 deleteOne 을, "new" 면 insertOne 을 ops 에 넣는다(새 문서는 sku, name, price)
  #> 위의 updateOne 과 같은 모양이다. deleteOne 은 filter 만, insertOne 은 document 만 받는다
  if (c.op === "discontinue") ops.push({deleteOne: {filter: {sku: c.sku}}});
  if (c.op === "new") ops.push({insertOne: {document: {sku: c.sku, name: c.name, price: c.price}}});
  #]
}
print("할 일", ops.length, "건");

#[ ops 를 products 에 bulkWrite 한 번으로 보낸다. 실패한 것이 있어도 나머지를 계속하는 옵션을 붙인다
#> ordered: false 는 하나가 실패해도 나머지를 계속한다
printjson(db.products.bulkWrite(ops, {ordered: false}));
#]
'''),
})

if __name__ == '__main__':
    preview(b)
