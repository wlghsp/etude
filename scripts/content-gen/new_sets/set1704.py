import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, put, mongo_setup, mq, RS_URI
# 세트 1704: NoSQL·시계열 단원 190(MongoDB 복제셋과 쓰기 보장) 두 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-17 Jiho "계속 진행"(단원마다 두 번째 세트).
# 1694 는 primary 찾기·장애 조치·priority 0·writeConcern 이었다. 여기서는 oplog 읽기, 뒤처진 노드 찾고 풀기(fsyncLock), 체인지 스트림 이어 받기(resume token), 숨은 지연 노드.
# 샌드박스 linux-nosql: mongo-lab-start --replset 3 (27017 이 primary). 데이터는 작게 둔다(1GiB).
# 실제로 확인한 것(8.0): rs.conf() 의 secondaryDelaySecs 는 Long 이라 Number() 로 비교한다. secondary 에 db.fsyncLock() 을 걸면 oplog 적용이 멈춰 rs.status() 의 optimeDate 가 뒤처지고, fsyncUnlock 뒤 따라잡는다.
#   watch(pipeline, {resumeAfter: token}) 의 tryNext() 는 쌓인 이벤트를 돌려주고 없으면 null. getResumeToken() 은 마지막 이벤트(없으면 배치 끝) 토큰.

DOCS = [{"title": "MongoDB 매뉴얼: Replica Set Oplog", "url": "https://www.mongodb.com/docs/manual/core/replica-set-oplog/"},
        {"title": "MongoDB 매뉴얼: Change Streams", "url": "https://www.mongodb.com/docs/manual/changeStreams/"},
        {"title": "MongoDB 매뉴얼: Delayed Replica Set Members", "url": "https://www.mongodb.com/docs/manual/core/replica-set-delayed-member/"}]
NOTE = ('이 터미널에는 MongoDB 복제셋 `rs0` 이 떠 있습니다. 노드 셋은 `localhost:27017`(primary), `localhost:27018`, `localhost:27019` 이고, '
        f'복제셋 전체로 붙으려면 `mongosh "{RS_URI}"`, 노드 하나에 붙으려면 `mongosh --port 27018` 처럼 씁니다.')


def rs_setup(js='', after='', files=None):
    return mongo_setup(js, replset=3, after=after, files=files)


b = SetBuilder(1704, 'MongoDB 복제셋 2: oplog 읽기, 뒤처진 노드, 체인지 스트림 이어 받기, 지연 노드',
               '복제셋이 데이터를 옮기는 방법(oplog)을 직접 읽고, 복제가 뒤처진 노드를 찾아 원인을 풀고, oplog 위에서 동작하는 체인지 스트림을 끊겼다 이어 받고, '
               '실수로 지운 데이터를 되살릴 시간을 버는 지연 노드를 만듭니다.',
               'linux-nosql', 'NoSQL·시계열', 190, 55, '🪞', DOCS, 1704)
b.use_case = '"방금 쓴 데이터가 왜 secondary 에 없지", "복제가 몇 초 늦나", "주문 상태 변경을 다른 서비스로 흘려보내기" 같은 운영 질문을 직접 확인하고 해결할 수 있어요.'

b.choice('oplog 창이 짧으면',
         'oplog 크기가 작아 최근 1시간 치만 담깁니다. secondary 하나가 점검으로 3시간 꺼져 있다가 다시 켜지면?',
         'secondary 는 primary 의 oplog 에서 자기가 멈춘 지점부터 이어 받습니다.',
         ['이어 받을 지점이 없어 처음부터 다시 받는다', '꺼져 있던 3시간 치를 바로 이어 받는다', 'primary 가 그동안 쓰기를 거부하고 기다린다', '나머지 노드가 자동으로 oplog 를 늘려 준다'], 0,
         '꺼진 동안 oplog 가 한 바퀴 돌아 멈춘 지점이 지워졌으면 이어 받을 수 없어 RECOVERING 에 머물고, 데이터를 처음부터 다시 받아야 합니다(initial sync). '
         'oplog 창(가장 오래된 항목부터 지금까지의 시간)은 `rs.printReplicationInfo()` 로 보고, 점검·장애가 길어질 수 있는 만큼 넉넉히 잡습니다.')
b.choice('체인지 스트림을 다시 열 때',
         '주문 변경을 체인지 스트림으로 받아 다른 서비스에 넘기는 프로그램이 재시작됐습니다. 그사이 변경을 놓치지 않으려면?',
         '체인지 스트림은 이벤트마다 "여기까지 읽었다" 는 표를 줍니다.',
         ['마지막 token 을 저장해 두고 이어 연다', '재시작할 때 컬렉션 전체를 다시 읽어 비교한다', '같은 스트림을 두 개 열어 두고 번갈아 쓴다', 'secondary 노드에서만 스트림을 열어 둔다'], 0,
         '이벤트의 `_id` 가 resume token 입니다. 처리한 뒤 저장해 두고 `watch(pipeline, {resumeAfter: token})` 으로 열면 그다음부터 받습니다. '
         '단, 그 지점이 oplog 에서 밀려났으면 이어 받을 수 없습니다(창 안에서 재시작해야 함).')
b.choice('지연 노드를 두는 이유',
         '복제셋에 `secondaryDelaySecs: 3600`, `hidden: true`, `priority: 0` 인 노드를 하나 둡니다. 이 노드의 쓰임새로 맞는 것은?',
         '모든 노드에 똑같이 복제되는 것은 실수도 마찬가지입니다.',
         ['실수로 지운 데이터를 1시간 안에 되살릴 사본', '읽기 부하를 나눠 받는 빠른 사본', '장애 때 가장 먼저 primary 가 될 후보', '쓰기를 과반에 빨리 닿게 하는 노드'], 0,
         '지연 노드는 한 시간 전 상태를 들고 있어, 잘못된 삭제·업데이트가 복제되기 전에 그 노드에서 데이터를 꺼낼 수 있습니다. '
         '오래된 데이터라 앱이 읽으면 안 되므로 hidden, primary 가 되면 안 되므로 priority 0 으로 둡니다. 투표권이 있으면 w: majority 가 이 노드를 기다릴 수 있어 votes: 0 도 검토합니다.')
b.fill('숨은 지연 노드로 바꾸기',
       '`rs.conf()` 의 세 번째 멤버를 한 시간 늦게 따라오는 숨은 노드로 바꿉니다. 빈칸을 채우세요.',
       '숨기는 옵션과 지연 초 옵션입니다(MongoDB 5.0 부터의 이름).',
       'c = rs.conf(); m = c.members[2]\nm.priority = 0; m.{0} = true; m.{1} = 3600\nrs.reconfig(c)',
       ['hidden', 'secondaryDelaySecs', 'slaveDelay', 'delay', 'arbiterOnly', 'buildIndexes'], [0, 1],
       '`hidden: true` 는 드라이버가 이 노드에서 읽지 않게 하고, `secondaryDelaySecs` 는 적용을 늦춥니다(4.4 까지는 `slaveDelay`). 숨거나 지연된 노드는 priority 0 이어야 합니다.')

# ---- 실습 1: oplog 읽기
JS1 = r'''
for (let i = 1; i <= 30; i++) db.orders.insertOne({ _id: i, customer: 'c' + (i % 5), qty: 1, status: 'new' });
const X = 1 + Math.floor(Math.random() * 30);
let k = 0;
const n = 4 + Math.floor(Math.random() * 6);
for (let t = 0; t < n; t++) {
  if (Math.random() < 0.5) { db.orders.updateOne({ _id: X }, { $inc: { qty: 1 } }); k++; }
  else { const r = db.orders.updateMany({ customer: 'c' + (X % 5) }, { $inc: { qty: 1 } }); k++; }
  db.orders.updateOne({ _id: (X % 30) + 1 }, { $inc: { qty: 1 } });
}
db.orders.updateOne({ _id: X }, { $set: { status: 'new' } });   // 값이 그대로라 oplog 에 남지 않는 업데이트
require('fs').writeFileSync('/srv/lab/order.txt', X + '\n');
require('fs').writeFileSync('/var/tmp/.lab_ans', String(k));
'''
b.nt('한 주문이 oplog 에 남긴 업데이트 세기',
     NOTE + '\n\n`lab.orders` 의 주문 하나(`/srv/lab/order.txt` 의 _id)가 여러 번 고쳐졌습니다. 복제셋은 모든 변경을 `local` DB 의 `oplog.rs` 에 남기고 secondary 가 이를 따라 적용합니다.\n\n'
     'oplog 에서 **이 주문 문서에 적용된 업데이트 항목 수**를 세어 `/srv/lab/count.txt` 에 숫자만 적으세요.',
     'oplog 항목은 `{op: "u", ns: "lab.orders", o2: {_id: ...}, o: {...}}` 모양입니다(op 는 i 넣기, u 고치기, d 지우기). `db.getSiblingDB("local").oplog.rs.countDocuments({...})`. '
     'updateMany 한 번이 여러 문서를 고치면 문서마다 항목이 따로 남습니다.',
     'X=$(cat /srv/lab/order.txt)\n'
     "mongosh --quiet --port 27017 --eval \"print(db.getSiblingDB('local').oplog.rs.countDocuments({ ns: 'lab.orders', op: 'u', 'o2._id': $X }))\" > /srv/lab/count.txt\n"
     "mongosh --quiet --port 27017 --eval \"db.getSiblingDB('local').oplog.rs.find({ ns: 'lab.orders', 'o2._id': $X }).sort({\\$natural: -1}).limit(2).forEach(e => printjson(e))\"\n\n"
     '# oplog 은 "무엇을 했나" 가 아니라 "결과가 어떻게 됐나" 를 적는다($inc 도 다시 적용해도 같은 결과가 되는 형태로). '
     '값이 바뀌지 않은 업데이트는 남지 않는다',
     rs_setup(JS1),
     [chk('이 주문의 업데이트 항목 수가 맞다', '[ -s /var/tmp/.lab_ans ] && [ "$(tr -d "[:space:]" < /srv/lab/count.txt)" = "$(cat /var/tmp/.lab_ans)" ]')])

# ---- 실습 2: 뒤처진 노드
LAG = r'''K=$(( 1 + RANDOM % 2 )); S=$((27017 + K)); echo $S > /var/tmp/.lab_lag
mongosh --quiet --port $S --eval "db.fsyncLock()" >/dev/null
for i in 1 2 3 4 5 6 7 8 9 10; do mongosh --quiet --port 27017 lab --eval "db.events.insertOne({ n: $i, at: new Date() })" >/dev/null; sleep 0.3; done
'''
CAUGHT = r'''
const s = rs.status(); const p = s.members.find(m => m.stateStr === 'PRIMARY');
const lag = s.members.filter(m => m.stateStr === 'SECONDARY').map(m => p.optimeDate - m.optimeDate);
const locked = +require('fs').readFileSync('/var/tmp/.lab_lag', 'utf8');
const c = db.getSiblingDB('lab').events.countDocuments();
const sc = new Mongo('mongodb://127.0.0.1:' + locked + '/?directConnection=true').getDB('lab'); sc.getMongo().setReadPref('secondary');
print(lag.length === 2 && lag.every(x => x < 3000) && sc.events.countDocuments() === c && c >= 10 ? 'OK' : 'NG');
'''
b.nt('복제가 멈춘 노드를 찾아 풀기',
     NOTE + '\n\n누군가 백업하려고 secondary 하나에 쓰기 잠금을 걸어 둔 채 잊었습니다. 그 노드는 복제를 적용하지 못해 점점 뒤처지고 있습니다.\n'
     '1. 뒤처진 노드의 **포트**를 `/srv/lab/lagging.txt` 에 적으세요.\n2. 그 노드의 잠금을 풀어 다시 따라잡게 하세요.',
     '`rs.status()` 의 멤버별 `optimeDate` 를 primary 와 비교하거나 `rs.printSecondaryReplicationInfo()` 를 보세요. 잠금은 `db.fsyncLock()` 으로 걸고 그 노드에 직접 붙어 `db.fsyncUnlock()` 으로 풉니다.',
     "mongosh --quiet --port 27017 --eval \"rs.printSecondaryReplicationInfo()\"\n"
     "mongosh --quiet --port 27017 --eval \"const s = rs.status(); s.members.forEach(m => print(m.name, m.stateStr, m.optimeDate))\"\n"
     'P=$(mongosh --quiet --port 27017 --eval "const s = rs.status(); const p = s.members.find(m => m.stateStr === \'PRIMARY\'); '
     'print(s.members.filter(m => m.stateStr === \'SECONDARY\').sort((a, b) => a.optimeDate - b.optimeDate)[0].name.split(\':\')[1])")\n'
     'echo $P > /srv/lab/lagging.txt\nmongosh --quiet --port $P --eval "db.fsyncUnlock()"\n\n'
     '# 잠긴 노드도 하트비트는 보내서 상태는 SECONDARY 로 보인다. 상태만 보지 말고 optime(복제 지연)을 봐야 한다. 지연이 길면 w: majority 쓰기도 느려질 수 있다',
     rs_setup('', after=LAG),
     [chk('뒤처진 노드를 맞게 적었다', '[ -s /var/tmp/.lab_lag ] && [ "$(tr -d "[:space:]" < /srv/lab/lagging.txt)" = "$(cat /var/tmp/.lab_lag)" ]'),
      chk('잠금이 풀려 모든 노드가 따라잡았다', 'sleep 1; ' + mq(CAUGHT, uri='mongodb://127.0.0.1:27017/lab?directConnection=true') + ' | grep -qx OK')])

# ---- 실습 3: 체인지 스트림 이어 받기
JS3 = r'''
for (let i = 1; i <= 20; i++) db.orders.insertOne({ _id: i, status: 'new', amount: 1000 * i });
const cs = db.orders.watch(); cs.tryNext();
const tok = cs.getResumeToken(); cs.close();
require('fs').writeFileSync('/srv/lab/token.json', EJSON.stringify(tok) + '\n');
const ids = [];
for (let t = 0; t < 14; t++) {
  const id = 1 + Math.floor(Math.random() * 20); const r = Math.random();
  if (r < 0.45) { const d = db.orders.findOne({ _id: id }); if (d.status !== 'paid') ids.push(id); db.orders.updateOne({ _id: id }, { $set: { status: 'paid' } }); }
  else if (r < 0.7) db.orders.updateOne({ _id: id }, { $set: { status: 'shipped' } });
  else if (r < 0.85) db.orders.updateOne({ _id: id }, { $inc: { amount: 100 } });
  else db.orders.insertOne({ _id: 100 + t, status: 'paid', amount: 500 });
}
if (ids.length < 3) throw new Error('retry');
require('fs').writeFileSync('/var/tmp/.lab_ans', ids.join('\n') + '\n');
'''
RS3 = mongo_setup('', replset=3, after=put('/var/tmp/.s.js', JS3) + f'\nfor k in 1 2 3 4 5 6 7 8 9 10; do mongosh --quiet "{RS_URI}" --eval "db.dropDatabase()" >/dev/null; '
                  f'mongosh --quiet "{RS_URI}" /var/tmp/.s.js >/dev/null 2>&1 && break; [ $k -lt 10 ] || exit 1; done\nrm -f /var/tmp/.s.js\n')
ADD3 = r'''
const ids = [];
for (const id of [3, 7, 12, 18]) { const d = db.orders.findOne({ _id: id }); db.orders.updateOne({ _id: id }, { $set: { status: 'shipped' } }); }
for (const id of [5, 11]) { db.orders.updateOne({ _id: id }, { $set: { status: 'refunded' } }); db.orders.updateOne({ _id: id }, { $set: { status: 'paid' } }); ids.push(id); }
db.orders.updateOne({ _id: 9 }, { $inc: { amount: 1 } });
require('fs').appendFileSync('/var/tmp/.lab_ans', ids.join('\n') + '\n');
'''
CHK3 = (mq(ADD3, uri=RS_URI) + ' >/dev/null && timeout 12 sh /srv/lab/watch.sh >/dev/null 2>&1; '
        '[ "$(tr -d " \\r" < /srv/lab/paid.txt | grep .)" = "$(grep . /var/tmp/.lab_ans)" ]')
b.nt('놓친 결제 완료 변경을 체인지 스트림으로 이어 받기',
     NOTE + '\n\n`lab.orders` 에서 **status 가 "paid" 로 바뀐** 주문을 정산 서비스에 넘기려 합니다. 정산 프로그램은 잠시 꺼져 있었고, 마지막으로 받은 지점의 resume token 이 `/srv/lab/token.json` 에 있습니다(EJSON).\n\n'
     '`/srv/lab/watch.sh` 를 만드세요. 실행하면\n- token 다음부터 지금까지 일어난 변경 중 **업데이트로 status 가 "paid" 가 된 것**의 주문 `_id` 를 `/srv/lab/paid.txt` 끝에 일어난 순서대로 한 줄씩 붙이고\n'
     '- 마지막으로 받은 지점의 token 을 `token.json` 에 저장한 뒤, 기다리지 않고 끝난다.\n\n새로 넣은 문서(insert)나 다른 값으로의 변경은 넣지 않습니다. 채점은 변경을 더 만든 뒤 `watch.sh` 를 다시 실행해 이어 붙는지도 봅니다.',
     '`db.orders.watch([{$match: {operationType: "update", "updateDescription.updatedFields.status": "paid"}}], {resumeAfter: EJSON.parse(파일)})` 로 열고, '
     '`tryNext()` 가 null 을 줄 때까지 돌면 쌓인 것만 받고 끝낼 수 있습니다. 끝나기 전 `getResumeToken()` 을 저장하세요.',
     "cat > /srv/lab/watch.sh <<'EOF'\n#!/bin/sh\nmongosh --quiet \"" + RS_URI + "\" --eval \"\nconst fs = require('fs');\n"
     "const cs = db.orders.watch([{ \\$match: { operationType: 'update', 'updateDescription.updatedFields.status': 'paid' } }],\n"
     "                           { resumeAfter: EJSON.parse(fs.readFileSync('/srv/lab/token.json', 'utf8')) });\n"
     "let e; while ((e = cs.tryNext()) !== null) fs.appendFileSync('/srv/lab/paid.txt', e.documentKey._id + '\\\\n');\n"
     "fs.writeFileSync('/srv/lab/token.json', EJSON.stringify(cs.getResumeToken()) + '\\\\n'); cs.close();\n\"\nEOF\n"
     'sh /srv/lab/watch.sh; cat /srv/lab/paid.txt\n\n'
     '# $match 로 고른 스트림이라도 getResumeToken() 은 거른 이벤트까지 지나간 위치를 준다. 처리(파일에 쓰기)를 끝낸 뒤 token 을 저장해야 놓치지 않는다(대신 다시 받을 수 있음)',
     RS3,
     [chk('놓친 결제 완료 주문을 순서대로 이어 받았다', CHK3)])

# ---- 실습 4: 숨은 지연 노드
CONF4 = r'''
const c = rs.conf(); const m = c.members.find(x => x.host.endsWith(':27019'));
const others = c.members.filter(x => !x.host.endsWith(':27019'));
print(m && m.hidden === true && m.priority === 0 && Number(m.secondaryDelaySecs) === 3600 && others.every(x => !x.hidden && x.priority > 0 && !Number(x.secondaryDelaySecs || 0)) && c.members.length === 3 ? 'OK' : 'NG');
'''
b.nt('27019 를 한 시간 늦은 숨은 노드로',
     NOTE + '\n\n실수로 지운 데이터를 되살릴 수 있게, `localhost:27019` 노드를 **한 시간(3600초) 늦게 따라오는 숨은 노드**로 바꾸세요. '
     '이 노드는 앱이 읽지 않아야 하고 primary 가 되어서도 안 됩니다. 다른 두 노드는 그대로 둡니다.',
     '`rs.conf()` 를 받아 그 멤버의 `priority`, `hidden`, `secondaryDelaySecs` 를 바꾸고 `rs.reconfig(c)` 를 primary 에서 실행합니다.',
     "mongosh --quiet --port 27017 --eval \"\nconst c = rs.conf(); const m = c.members.find(x => x.host.endsWith(':27019'));\nm.priority = 0; m.hidden = true; m.secondaryDelaySecs = 3600;\nrs.reconfig(c);\n"
     "rs.conf().members.forEach(x => print(x.host, x.priority, x.hidden, x.secondaryDelaySecs))\"\n\n"
     '# 지연 노드의 데이터는 한 시간 전 것이므로 지운 뒤 한 시간 안에 발견해야 쓸모가 있다. 지연 노드가 투표 과반에 꼭 필요하면 w: majority 쓰기가 한 시간 기다릴 수 있으니 노드 구성을 함께 본다',
     rs_setup(''),
     [chk('27019 만 priority 0, hidden, 3600초 지연이다', mq(CONF4, uri='mongodb://127.0.0.1:27017/lab?directConnection=true') + ' | grep -qx OK')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: EX + '''cat /srv/lab/order.txt

# oplog 항목에서 ns 는 컬렉션, op "u" 는 업데이트, o2._id 는 바뀐 문서다. 먼저 하나를 열어 모양을 본다
mongosh --quiet --port 27017 --eval 'db.getSiblingDB("local").oplog.rs.findOne({ns: "lab.orders", op: "u"})'
mongosh --quiet --port 27017 --eval 'db.getSiblingDB("local").oplog.rs.countDocuments({ns: "lab.orders", op: "u", "o2._id": 10})' > /srv/lab/count.txt
cat /srv/lab/count.txt

# oplog 은 "무엇을 했나" 가 아니라 "결과가 어떻게 됐나" 를 적는다($inc 도 다시 적용해도 같은 결과가 되는 형태로). 값이 바뀌지 않은 업데이트는 남지 않는다''',
    6: EX + '''# secondary 마다 primary 보다 얼마나 늦었는지(behind) 본다
mongosh --quiet --port 27017 --eval 'rs.printSecondaryReplicationInfo()'

# 늦은 노드의 포트를 적고, 그 노드에 직접 붙어 잠금을 푼다
echo 27019 > /srv/lab/lagging.txt
mongosh --quiet --port 27019 --eval 'db.fsyncUnlock()'
sleep 2; mongosh --quiet --port 27017 --eval 'rs.printSecondaryReplicationInfo()'

# 잠긴 노드도 하트비트는 보내서 상태는 SECONDARY 로 보인다. 상태만 보지 말고 optime(복제 지연)을 봐야 한다. 지연이 길면 w: majority 쓰기도 느려질 수 있다''',
    8: '''# 27019 는 members 의 셋째(0 부터 세어 2)다
mongosh --quiet --port 27017 --eval 'rs.conf().members.forEach((m, i) => print(i, m.host))'

# priority 0 은 primary 가 되지 않게, hidden 은 앱이 읽지 않게, secondaryDelaySecs 는 늦게 따라오게 한다
mongosh --quiet --port 27017 --eval 'const c = rs.conf(); c.members[2].priority = 0; c.members[2].hidden = true; c.members[2].secondaryDelaySecs = 3600; rs.reconfig(c)'
mongosh --quiet --port 27017 --eval 'rs.conf().members.forEach(m => print(m.host, m.priority, m.hidden, m.secondaryDelaySecs))'

# 지연 노드의 데이터는 한 시간 전 것이므로 지운 뒤 한 시간 안에 발견해야 쓸모가 있다. 지연 노드가 투표 과반에 꼭 필요하면 w: majority 쓰기가 한 시간 기다릴 수 있으니 노드 구성을 함께 본다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    7: dict(file='/srv/lab/watch.sh', runs=['sh /srv/lab/watch.sh; cat /srv/lab/paid.txt'], mark='//', buttons=[], desc=[('`/srv/lab/watch.sh` 를 만드세요.', '`/srv/lab/watch.sh` 를 완성하세요. 세 곳을 모두 채운 뒤에 돌리세요. 덜 채우고 돌리면 token.json 이 앞으로 넘어가 놓친 변경을 다시 받을 수 없거나 paid.txt 에 잘못 쌓이니, 그랬다면 문제를 다시 여세요.')], hint='바뀐 필드는 `"updateDescription.updatedFields.필드이름"` 처럼 점으로 이어 견줍니다. 이어 받는 옵션은 `resumeAfter` 입니다. 파일 쓰기는 `fs.writeFileSync(파일, 글자)` 이고, token 은 객체라 `EJSON.stringify()` 로 글자로 바꿔야 합니다.', code=r'''
#!/bin/sh
# 사용: sh /srv/lab/watch.sh
# token.json 의 지점 다음부터 지금까지의 변경을 읽어 paid.txt 에 붙이고, 읽은 지점을 token.json 에 남긴다
mongosh --quiet "mongodb://127.0.0.1:27017,127.0.0.1:27018,127.0.0.1:27019/lab?replicaSet=rs0" --eval '
const fs = require("fs");
const token = EJSON.parse(fs.readFileSync("/srv/lab/token.json", "utf8"));
const only = {$match: {
  operationType: "update",
  #[ 업데이트로 status 가 "paid" 가 된 것만 남긴다. 바뀐 필드는 updateDescription.updatedFields 아래에 있다
  #> 바뀐 필드의 값을 점 표기로 견준다. 다른 필드만 바뀐 업데이트에는 이 필드가 없어 걸러진다
  "updateDescription.updatedFields.status": "paid"
  #]
}};
const cs = db.orders.watch([only], {
  #[ token 다음부터 이어 받는 옵션을 준다
  #> resumeAfter 는 그 token 의 바로 다음 변경부터 준다
  resumeAfter: token
  #]
});
let e;
while ((e = cs.tryNext()) !== null) {        // 더 없으면 기다리지 않고 null
  fs.appendFileSync("/srv/lab/paid.txt", e.documentKey._id + "\n");
}
#[ 다음에 이어 받을 지점(cs.getResumeToken())을 EJSON.stringify 로 글자로 바꿔 token.json 에 쓴다
#> 파일에 붙이는 일을 끝낸 뒤에 저장해야 중간에 죽어도 놓치지 않는다
fs.writeFileSync("/srv/lab/token.json", EJSON.stringify(cs.getResumeToken()) + "\n");
#]
cs.close();
'
'''),
})

if __name__ == '__main__':
    preview(b)
