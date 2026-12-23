import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, RS_URI, put, mongo_setup, mq
# 세트 1719: NoSQL·시계열 단원 190(MongoDB 복제셋과 쓰기 보장) 네 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-21 Jiho 승인(단원당 2세트 → 4세트 보강).
# 1694·1704·1718 은 장애 조치·priority 0·writeConcern·oplog·지연 노드·체인지 스트림·stepDown·기본 보장·태그 읽기·oplog 크기였다.
# 여기서는 구성을 바꾸는 일: arbiter 를 데이터 노드로 바꾸기(멤버 추가·초기 동기화), 순서 있는 재시작(secondary 먼저, primary 는 넘긴 뒤),
#   과반을 잃은 노드 하나로 강제 재구성(force), 데이터 센터 태그로 만든 쓰기 보장(getLastErrorModes).
# 학습자가 mongod 를 직접 띄우는 실습은 /srv/lab/start-node.sh 를 준다(mongo-lab-start 와 같은 옵션, PID 를 /run/mongolab/n.pid 에 적어 다음 문제의 setup 이 끌 수 있게).
# 실제로 확인한 것(8.0): 두 secondary 를 멈춰도 2초 안이면 primary 는 그대로. 27019 를 SIGSTOP 하면 w:'multiDC'(dc 2곳) 쓰기는 wtimeout 으로 실패하고 w:'majority' 는 바로 끝난다.
#   rs.reconfig(c, {force: true}) 로 살아남은 secondary 하나만 남기면 몇 초 뒤 그 노드가 primary 가 된다.
#   arbiter 를 넣으려면 먼저 setDefaultRWConcern 으로 기본 쓰기 보장을 정해야 한다(암묵 기본값이 바뀌는 reconfig 는 거절된다).

DOCS = [{"title": "MongoDB 매뉴얼: Replica Set Arbiter", "url": "https://www.mongodb.com/docs/manual/core/replica-set-arbiter/"},
        {"title": "MongoDB 매뉴얼: Reconfigure a Replica Set with Unavailable Members", "url": "https://www.mongodb.com/docs/manual/tutorial/reconfigure-replica-set-with-unavailable-members/"},
        {"title": "MongoDB 매뉴얼: Configure Replica Set Tag Sets", "url": "https://www.mongodb.com/docs/manual/tutorial/configure-replica-set-tag-sets/"},
        {"title": "MongoDB 매뉴얼: Rollbacks During Replica Set Failover", "url": "https://www.mongodb.com/docs/manual/core/replica-set-rollbacks/"}]
NOTE = ('이 터미널에는 MongoDB 복제셋 `rs0` 이 떠 있습니다. 노드는 `localhost:27017` 부터이고, '
        f'복제셋 전체로 붙으려면 `mongosh "{RS_URI}"`, 노드 하나에 붙으려면 `mongosh --port 27018` 처럼 씁니다. '
        '노드 n(포트 27017+n)의 mongod PID 는 `/run/mongolab/n.pid` 에 있습니다.')
START = '''#!/bin/sh
# 사용: sh /srv/lab/start-node.sh <n>
# 노드 n(포트 27017+n)의 mongod 를 복제셋 rs0 의 데이터 노드로 띄운다. 데이터 폴더 /srv/mongo/n 이 있으면 그대로 쓰고, 없으면 새로 만든다(빈 노드).
# PID 는 /run/mongolab/n.pid 에 적는다. 포트가 열리면 끝난다(복제셋 안의 상태는 직접 확인한다).
n=$1; port=$((27017 + n))
mkdir -p /srv/mongo/$n /run/mongolab /var/log/mongolab
nohup mongod --dbpath /srv/mongo/$n --port $port --bind_ip 127.0.0.1 --replSet rs0 --wiredTigerCacheSizeGB 0.25 \\
  --setParameter diagnosticDataCollectionEnabled=false > /var/log/mongolab/$n.log 2>&1 &
echo $! > /run/mongolab/$n.pid
i=0; until nc -z 127.0.0.1 $port 2>/dev/null; do i=$((i+1)); if [ $i -ge 150 ]; then echo "mongod $n did not start"; tail -5 /var/log/mongolab/$n.log; exit 1; fi; sleep 0.2; done
echo "node $n started (pid $(cat /run/mongolab/$n.pid))"
'''
SEED = r'''
const docs = []; for (let i = 1; i <= 2000; i++) docs.push({ _id: i, v: Math.floor(Math.random() * 100000) });
db.items.insertMany(docs, { writeConcern: { w: 'majority' } });
'''
WAIT_PRIMARY = r'''i=0; until [ "$(mongosh --quiet --port 27017 --eval 'db.hello().isWritablePrimary' 2>/dev/null)" = true ]; do i=$((i+1)); [ $i -lt 60 ] || exit 1; sleep 0.5; done
'''

b = SetBuilder(1719, 'MongoDB 복제셋 4: arbiter 를 데이터 노드로, 순서 있는 재시작, 과반을 잃었을 때 강제 재구성, 데이터 센터 쓰기 보장',
               '복제셋의 구성을 바꾸는 일을 해 봅니다. 과반 쓰기를 멈추게 하는 arbiter 를 데이터 노드로 바꾸고, 쓰기를 끊지 않게 secondary 부터 차례로 재시작하고, '
               '과반을 잃고 혼자 남은 노드를 강제 재구성으로 살리고, 두 데이터 센터에 모두 남아야 성공하는 쓰기 보장을 만듭니다.',
               'linux-nosql', 'NoSQL·시계열', 190, 57, '🍃', DOCS, 1719)
b.use_case = 'MongoDB 복제셋의 노드를 바꾸거나 재시작하고, 과반을 잃은 사고를 수습하고, 데이터 센터 단위로 쓰기를 보장하는 구성을 직접 할 수 있어요.'

b.choice('arbiter 를 둔 3노드의 함정',
         'primary·secondary·arbiter(PSA) 복제셋에서 secondary 가 고장 나 하루 동안 꺼져 있었습니다. 이때 생기는 일로 맞는 것은?',
         'arbiter 는 투표만 하고 데이터를 받지 않습니다. 과반 확인은 데이터를 가진 노드만 해 줄 수 있습니다.',
         ['primary 는 남지만 과반 쓰기는 확인을 못 받아 멈춘다', 'arbiter 가 데이터를 대신 받아 과반 쓰기가 그대로 끝난다', '과반 투표를 잃어 primary 가 내려오고 쓰기가 모두 멈춘다', '복제셋이 자동으로 arbiter 를 데이터 노드로 바꿔 준다'], 0,
         'primary 와 arbiter 둘로 투표 과반은 남아 primary 는 유지됩니다. 하지만 데이터를 가진 노드는 primary 하나뿐이라 `w: "majority"` 는 확인을 못 받아 wtimeout 까지 기다리거나 끝나지 않고, '
         '과반 커밋 지점이 멈춰 primary 의 캐시 압박도 커집니다. 그래서 운영에서는 arbiter 대신 데이터 노드 셋(PSS)을 권합니다.')
b.choice('롤백되는 쓰기',
         'primary 가 `w: 1` 로 쓰기 몇 건을 받은 직후 네트워크에서 떨어져 나갔고, 남은 노드가 새 primary 를 뽑았습니다. 옛 primary 가 돌아오면 그 쓰기는?',
         '옛 primary 에만 있고 새 primary 에는 없는 쓰기를 떠올려 보세요.',
         ['복제되지 못한 쓰기는 되돌려져 rollback 폴더 파일로 빠진다', '옛 primary 가 돌아오면 새 primary 에 자동으로 다시 넣는다', '두 primary 의 쓰기를 시각 순으로 합쳐 모두 남긴다', '옛 primary 가 다시 primary 가 되어 새 primary 쓰기를 지운다'], 0,
         '옛 primary 는 새 primary 의 기록에 맞추려고 복제되지 못한 쓰기를 되돌리고(rollback), 그 문서를 `rollback` 폴더의 파일로 남깁니다. 자동으로 다시 넣어 주지 않으니 사람이 보고 판단해야 합니다. '
         '`w: "majority"` 로 확인받은 쓰기는 과반에 있어 새 primary 에도 있으므로 롤백되지 않습니다.')
b.choice('우선순위가 높은 노드가 돌아오면',
         '27017 의 priority 가 2, 나머지가 1 입니다. 27017 이 재시작하는 동안 27018 이 primary 가 됐습니다. 27017 이 다시 뜨면?',
         '높은 우선순위의 노드는 따라잡은 뒤 선거를 겁니다.',
         ['따라잡은 뒤 선거를 걸어 primary 를 되찾는다', '이미 primary 가 있으니 27017 은 계속 secondary 로 남는다', '27017 이 뜨자마자 데이터와 상관없이 즉시 primary 를 빼앗는다', '두 노드가 함께 primary 가 되어 쓰기를 나눠 받는다'], 0,
         'priority 가 더 높은 secondary 는 primary 의 최신 기록을 따라잡으면(몇 초 안) 선거를 걸어 primary 를 되찾습니다. 이 때문에 primary 가 한 번 더 바뀌어 쓰기가 잠깐 끊깁니다. '
         '순서 있는 재시작에서는 우선순위를 같게 두거나 이 두 번째 전환을 감안합니다. 따라잡기 전에는 선거를 걸지 않고, primary 는 늘 하나입니다.')
b.fill('강제 재구성과 데이터 센터 쓰기 보장',
       '과반을 잃고 혼자 남은 노드를 살리고, 두 데이터 센터에 모두 남아야 성공하는 쓰기 보장 이름을 만듭니다. 빈칸을 채우세요.',
       '첫째는 과반 없이 설정을 바꾸는 reconfig 옵션, 둘째는 사용자 정의 쓰기 보장을 담는 settings 의 필드입니다.',
       'rs.reconfig(c, { {0}: true })\n\nc.settings.{1} = { multiDC: { dc: 2 } }\nrs.reconfig(c)\ndb.orders.insertOne(doc, { writeConcern: { w: "multiDC", wtimeout: 3000 } })',
       ['force', 'getLastErrorModes', 'majority', 'tags', 'replace', 'writeConcernModes'], [0, 1],
       '`force: true` 는 과반이 없을 때도 그 노드의 설정을 바꿉니다(되돌릴 수 없는 결정이니 죽은 노드가 정말 돌아오지 않을 때만). '
       '`settings.getLastErrorModes` 에 `{이름: {태그 이름: 서로 다른 값 수}}` 를 두면 `w: "이름"` 으로 "dc 태그 값이 2가지 이상인 노드들이 받을 때까지" 를 요구할 수 있습니다.')

# ---- 실습 1: arbiter → 데이터 노드
# chainingAllowed=false: 새 데이터 노드가 27018 에서 이어 받으면(chaining) 채점이 27018 을 멈췄을 때 sync source 를 다시 고르느라 wtimeout 안에 과반이 안 된다
#   (2026-12-21 verify 1/3 실패, 손 재현 8번 중 3번 27019 의 syncSourceHost 가 27018). 학습자 몫이 아니라 환경에서 primary 에서만 받게 한다.
#   채점에서 replSetSyncFrom 으로 고정해 보았으나 쓰기가 없으면 sync source 가 빈 채로 남아 더 자주 실패했다.
AFTER1 = r'''mongosh --quiet --port 27017 --eval "db.adminCommand({setDefaultRWConcern: 1, defaultWriteConcern: {w: 'majority'}})" >/dev/null
mongosh --quiet --port 27017 --eval "const c = rs.conf(); c.settings.chainingAllowed = false; rs.reconfig(c)" >/dev/null
mkdir -p /srv/mongo/arb
nohup mongod --dbpath /srv/mongo/arb --port 27019 --bind_ip 127.0.0.1 --replSet rs0 --wiredTigerCacheSizeGB 0.25 --setParameter diagnosticDataCollectionEnabled=false > /var/log/mongolab/2.log 2>&1 &
echo $! > /run/mongolab/2.pid
i=0; until nc -z 127.0.0.1 27019; do i=$((i+1)); [ $i -lt 150 ] || exit 1; sleep 0.2; done
mongosh --quiet --port 27017 --eval "rs.addArb('localhost:27019')" >/dev/null
i=0; until [ "$(mongosh --quiet --port 27017 --eval "print(rs.status().members.find(m => m.name === 'localhost:27019').stateStr)")" = ARBITER ]; do i=$((i+1)); [ $i -lt 60 ] || exit 1; sleep 0.5; done
chmod 755 /srv/lab/start-node.sh
'''
CHK1_CONF = mq(r'''
const c = rs.conf();
const m = c.members.find(x => x.host === 'localhost:27019');
const s = rs.status().members.find(x => x.name === 'localhost:27019') || {};
const n = db.getMongo().getDB('lab');
print(c.members.length === 3 && c.members.every(x => !x.arbiterOnly && x.votes === 1) && m && s.stateStr === 'SECONDARY' ? 'OK' : 'NG ' + JSON.stringify(c.members.map(x => [x.host, !!x.arbiterOnly])) + ' ' + s.stateStr);
''', uri='mongodb://127.0.0.1:27017/lab')
CHK1_DATA = '[ "$(mongosh --quiet "mongodb://127.0.0.1:27019/lab?directConnection=true&readPreference=secondaryPreferred" --eval "print(db.items.countDocuments())")" = 2000 ]'
CHK1_RUN = (r'''P=$(cat /run/mongolab/1.pid); kill -STOP $P; '''
            r'''out=$(timeout 6 mongosh --quiet --port 27017 --eval "try { db.getSiblingDB('lab').probe.insertOne({at: new Date()}, {writeConcern: {w: 'majority', wtimeout: 4000}}); print('OK') } catch (e) { print('NG ' + e.codeName) }" 2>&1); '''
            r'''kill -CONT $P; echo "$out" | grep -qx OK''')
b.nt('arbiter 를 데이터 노드로 바꾸기',
     NOTE + '\n\n이 복제셋은 27017(primary)·27018(secondary)·27019(**arbiter**) 입니다. 27018 이 멈추면 과반 쓰기가 끝나지 않는 문제가 있어(객관식 1), arbiter 를 데이터 노드로 바꾸기로 했습니다.\n'
     '1. 27019 의 arbiter 를 끄고 복제셋에서 뺀다(PID 는 `/run/mongolab/2.pid`).\n'
     '2. 27019 에 **빈 데이터 노드**를 띄운다: `sh /srv/lab/start-node.sh 2` (데이터 폴더 `/srv/mongo/2`, PID 를 같은 파일에 적습니다).\n'
     '3. 복제셋에 데이터 노드로 넣고, 초기 동기화가 끝나 **SECONDARY** 가 될 때까지 기다린다.\n\n'
     '채점은 27018 을 잠깐 멈춘 채 과반 쓰기가 끝나는지도 봅니다.',
     '멤버 빼기·넣기는 primary 에서 `rs.remove("호스트:포트")`, `rs.add("호스트:포트")` 입니다. 새 노드의 상태는 `rs.status().members` 의 `stateStr` 로 봅니다(STARTUP2 → SECONDARY).',
     "kill $(cat /run/mongolab/2.pid); sleep 1\n"
     "mongosh --quiet --port 27017 --eval 'rs.remove(\"localhost:27019\")'\n"
     'sh /srv/lab/start-node.sh 2\n'
     "mongosh --quiet --port 27017 --eval 'rs.add(\"localhost:27019\")'\n"
     "until [ \"$(mongosh --quiet --port 27017 --eval 'print(rs.status().members.find(m => m.name === \"localhost:27019\").stateStr)')\" = SECONDARY ]; do sleep 1; done\n"
     "mongosh --quiet --port 27017 --eval 'rs.status().members.forEach(m => print(m.name, m.stateStr))'\n\n"
     '# 새 멤버는 STARTUP2(초기 동기화: 전체 복사 뒤 oplog 따라잡기)를 거쳐 SECONDARY 가 된다. 데이터가 크면 몇 시간 걸리고 그동안 sync source 에 부하가 가니 한가할 때 한다. 이제 데이터 노드가 셋이라 하나가 멈춰도 과반 쓰기가 끝난다',
     mongo_setup(SEED, replset=2, files={f'{L}/start-node.sh': START}, after=AFTER1),
     [chk('27019 가 arbiter 가 아닌 데이터 노드 SECONDARY 다', CHK1_CONF + ' | grep -qx OK'),
      chk('27019 에 데이터가 모두 복제됐다', CHK1_DATA),
      chk('27018 이 멈춰도 과반 쓰기가 끝난다', CHK1_RUN)])

# ---- 실습 2: 순서 있는 재시작
AFTER2 = r'''mongosh --quiet --port 27017 --eval "const c = rs.conf(); c.members.forEach(m => m.priority = 1); rs.reconfig(c)" >/dev/null
''' + WAIT_PRIMARY + r'''cat /run/mongolab/0.pid /run/mongolab/1.pid /run/mongolab/2.pid | tr '\n' ' ' > /var/tmp/.lab_pids
chmod 755 /srv/lab/start-node.sh
'''
CHK2_PROC = (r'''set -- $(cat /var/tmp/.lab_pids); o0=$1; o1=$2; o2=$3; '''
             r'''for n in 0 1 2; do p=$(cat /run/mongolab/$n.pid); kill -0 $p 2>/dev/null && [ "$(sed 's/.*) //' /proc/$p/stat | cut -c1)" != Z ] || exit 1; done; '''
             r'''n0=$(cat /run/mongolab/0.pid); n1=$(cat /run/mongolab/1.pid); n2=$(cat /run/mongolab/2.pid); '''
             r'''[ $n0 != $o0 ] && [ $n1 != $o1 ] && [ $n2 != $o2 ] && '''
             r'''s0=$(sed 's/.*) //' /proc/$n0/stat | awk '{print $20}'); s1=$(sed 's/.*) //' /proc/$n1/stat | awk '{print $20}'); s2=$(sed 's/.*) //' /proc/$n2/stat | awk '{print $20}'); '''
             r'''[ $s0 -gt $s1 ] && [ $s0 -gt $s2 ]''')
CHK2_RS = mq(r'''
const st = rs.status().members.map(m => m.stateStr).sort().join(',');
let reason = '';
for (const p of [27017, 27018, 27019]) {
  try { const c = new Mongo('mongodb://127.0.0.1:' + p + '/?directConnection=true'); const s = c.getDB('admin').runCommand({ replSetGetStatus: 1 });
        if (s.myState === 1) reason = (s.electionCandidateMetrics || {}).lastElectionReason; } catch (e) {}
}
print(st === 'PRIMARY,SECONDARY,SECONDARY' && reason && reason !== 'electionTimeout' ? 'OK' : 'NG ' + st + ' ' + reason);
''', uri='mongodb://127.0.0.1:27017/lab')
b.nt('쓰기를 끊지 않는 순서로 세 노드 재시작',
     NOTE + '\n\n설정 파일 변경을 반영하려고 세 노드의 mongod 를 **모두 한 번씩 재시작**해야 합니다. 지금 primary 는 27017 이고, 세 노드의 priority 는 모두 1 입니다. 쓰기가 끊기는 시간을 줄이는 순서로 하세요.\n'
     '- secondary 를 하나씩 끄고(`kill` 로 **정상 종료**, `-9` 아님) `sh /srv/lab/start-node.sh <n>` 으로 다시 띄운 뒤, SECONDARY 로 돌아오면 다음 노드로 넘어간다.\n'
     '- primary(27017)는 **마지막에**, 갑자기 죽이지 말고 primary 를 먼저 넘긴 뒤 재시작한다.\n\n'
     '채점은 세 mongod 가 모두 새 프로세스인지, 27017 이 마지막에 떴는지, 지금 primary 가 장애(선거 시간 초과)가 아니라 넘겨받아 뽑혔는지 봅니다.',
     '노드 n 의 PID 는 `/run/mongolab/n.pid` 입니다. `kill <PID>`(SIGTERM)는 정상 종료이고, 기존 연결을 정리하느라 15초쯤 걸리니 20초쯤 기다렸다가 다시 띄우세요. 이 컨테이너에서는 끝난 mongod 가 좀비(`/proc/<PID>/stat` 의 상태 Z)로 남을 수 있어 `kill -0` 만으로는 끝났는지 알 수 없습니다. primary 는 `rs.stepDown()` 으로 먼저 넘깁니다.',
     "restart() {  # $1: 노드 번호\n  p=$(cat /run/mongolab/$1.pid); kill $p\n  while kill -0 $p 2>/dev/null && [ \"$(sed 's/.*) //' /proc/$p/stat 2>/dev/null | cut -c1)\" != Z ]; do sleep 0.3; done   # 끝난 뒤 거둬지지 않은 좀비(Z)도 꺼진 것\n  sh /srv/lab/start-node.sh $1\n"
     "  until [ \"$(mongosh --quiet --port $((27017 + $1)) --eval 'print(db.hello().secondary)' 2>/dev/null)\" = true ]; do sleep 0.5; done\n}\n"
     "restart 1; restart 2\n"
     "mongosh --quiet --port 27017 --eval 'rs.stepDown(60)'\n"
     "until [ \"$(mongosh --quiet --port 27017 --eval 'print(db.hello().secondary)')\" = true ]; do sleep 0.5; done\n"
     "restart 0\nmongosh --quiet --port 27018 --eval 'rs.status().members.forEach(m => print(m.name, m.stateStr))'\n\n"
     '# secondary 재시작은 쓰기를 끊지 않는다. primary 는 넘긴 뒤(stepDown, 또는 SIGTERM 정상 종료도 먼저 넘긴다) 재시작해 쓰기가 끊기는 시간을 선출 1~2초로 줄인다. '
     'kill -9 로 primary 를 죽이면 다른 노드가 선거 시간 제한만큼 기다린 뒤 뽑아 더 오래 끊기고, 복제 안 된 쓰기는 롤백될 수 있다',
     mongo_setup(SEED, replset=3, files={f'{L}/start-node.sh': START}, after=AFTER2),
     [chk('세 mongod 가 모두 새로 떴고 27017 이 마지막이다', CHK2_PROC),
      chk('PRIMARY 하나·SECONDARY 둘이고 primary 는 넘겨받아 뽑혔다', CHK2_RS + ' | grep -qx OK')])

# ---- 실습 3: 강제 재구성
AFTER3 = r'''kill -9 $(cat /run/mongolab/0.pid) $(cat /run/mongolab/1.pid)
i=0; until [ "$(mongosh --quiet --port 27019 --eval 'print(db.hello().secondary)' 2>/dev/null)" = true ]; do i=$((i+1)); [ $i -lt 30 ] || exit 1; sleep 0.5; done
'''
CHK3 = mq(r'''
const h = db.hello();
const c = rs.conf();
let w = false;
if (h.isWritablePrimary) { try { db.getSiblingDB('lab').after.insertOne({ at: new Date() }); w = true; } catch (e) {} }
print(h.isWritablePrimary && c.members.length === 1 && c.members[0].host === 'localhost:27019' && db.getSiblingDB('lab').items.countDocuments() === 2000 && w ? 'OK' : 'NG ' + h.isWritablePrimary + ' ' + c.members.length);
''', uri='mongodb://127.0.0.1:27019/lab?directConnection=true')
b.nt('과반을 잃고 혼자 남은 노드 살리기(강제 재구성)',
     NOTE + '\n\n데이터 센터 사고로 27017·27018 서버가 디스크째 망가져 돌아오지 않습니다(다시 띄우지 않습니다). 남은 27019 는 과반(3개 중 2개)을 못 얻어 **SECONDARY 로 멈춰 있고** 쓰기를 받지 못합니다. 확인해 보세요:\n'
     "```\nmongosh --port 27019 --eval 'rs.status().members.forEach(m => print(m.name, m.stateStr))'\n```\n"
     '27019 를 **데이터를 지키면서** 쓰기를 받는 primary 로 만드세요. 27019 의 mongod 를 다시 띄우거나 데이터를 지우지 않습니다. 복제셋에는 27019 하나만 남깁니다(새 노드는 나중에 붙입니다).',
     '과반이 없으면 보통 reconfig 는 거절됩니다. 살아 있는 노드에서 설정을 받아 멤버를 자기만 남기고, 과반 없이도 적용하는 옵션(빈칸 문제)을 주세요. 적용 뒤 선출까지 몇 초 걸립니다.',
     "mongosh --quiet --port 27019 --eval 'const c = rs.conf(); c.members = c.members.filter(m => m.host === \"localhost:27019\"); rs.reconfig(c, {force: true})'\n"
     "until [ \"$(mongosh --quiet --port 27019 --eval 'db.hello().isWritablePrimary')\" = true ]; do sleep 0.5; done\n"
     "mongosh --quiet --port 27019 --eval 'print(db.getSiblingDB(\"lab\").items.countDocuments())'\n\n"
     '# force 는 과반의 동의 없이 그 노드의 설정을 바꾼다. 죽은 노드가 나중에 돌아오면 설정이 갈라지고, 그 노드에만 있던 쓰기는 버려진다. 정말 돌아오지 않을 때만 쓰고, 곧바로 새 노드를 붙여 셋으로 되돌린다',
     mongo_setup(SEED, replset=3, after=AFTER3),
     [chk('27019 혼자 primary 이고 데이터가 그대로이며 쓰기를 받는다', CHK3 + ' | grep -qx OK')])

# ---- 실습 4: 데이터 센터 쓰기 보장
APP4 = '''#!/bin/sh
# 주문 저장 앱(실습용). 주문 하나를 넣고 saved 를 찍는다.
mongosh --quiet "%s" --eval "
print('connected');
db.orders.insertOne({at: new Date(), by: 'app'}, {writeConcern: {w: 'majority', wtimeout: 3000}});
print('saved');
"
''' % RS_URI
CHK4_CONF = mq(r'''
const b = 'localhost:' + require('fs').readFileSync('/srv/lab/busan.txt', 'utf8').trim();
const c = rs.conf();
const dc = c.members.map(m => (m.tags || {}).dc);
const okTags = c.members.every(m => (m.tags || {}).dc === (m.host === b ? 'busan' : 'seoul'));
const mode = ((c.settings || {}).getLastErrorModes || {}).multiDC || {};
print(okTags && Number(mode.dc) === 2 && Object.keys(mode).length === 1 && c.members.every(m => m.priority > 0) ? 'OK' : 'NG ' + JSON.stringify(dc) + ' ' + JSON.stringify(mode));
''', uri='mongodb://127.0.0.1:27017/lab')
CHK4_RUN = (r'''B=$(cat /srv/lab/busan.txt); P=$(cat /run/mongolab/$((B - 27017)).pid); timeout 5 sh /srv/lab/app.sh | grep -q saved && '''
            r'''kill -STOP $P && { timeout 5 sh /srv/lab/app.sh > /tmp/.a4 2>&1; kill -CONT $P; } && grep -q connected /tmp/.a4 && ! grep -q saved /tmp/.a4''')
b.nt('서울·부산 두 곳에 모두 남아야 성공하는 쓰기',
     NOTE + '\n\n세 노드 가운데 `/srv/lab/busan.txt` 의 노드는 부산 데이터 센터에, 나머지 둘은 서울에 있습니다. 주문 앱 `sh /srv/lab/app.sh` 는 `w: "majority"` 로 쓰는데, 서울 두 노드만으로 과반이 차서 부산에는 아직 없는 주문도 성공으로 끝납니다.\n'
     '1. 각 노드에 태그 `dc` 를 붙이세요(부산 노드 `busan`, 나머지 `seoul`). priority 는 그대로 둡니다.\n'
     '2. **서로 다른 dc 두 곳**이 받아야 성공하는 쓰기 보장 이름 `multiDC` 를 만드세요.\n'
     '3. `app.sh` 가 `multiDC` 로 쓰게 고치세요(wtimeout 3000 은 그대로, `print(\'connected\')` 줄도 그대로).\n\n'
     '채점은 평소에 saved 가 찍히는지, 부산 노드를 잠깐 멈췄을 때는 saved 가 찍히지 않는지 봅니다.',
     '태그는 멤버의 `tags`, 이름 붙인 쓰기 보장은 `settings.getLastErrorModes` 에 둡니다(빈칸 문제). 둘 다 `rs.conf()` 를 고쳐 primary 에서 `rs.reconfig` 합니다.',
     'B=$(cat /srv/lab/busan.txt)\n'
     "mongosh --quiet --port 27017 --eval \"const c = rs.conf(); c.members.forEach(m => m.tags = {dc: m.host === 'localhost:$B' ? 'busan' : 'seoul'});\n"
     "c.settings.getLastErrorModes = {multiDC: {dc: 2}}; rs.reconfig(c)\"\n"
     "sed -i \"s/w: 'majority'/w: 'multiDC'/\" /srv/lab/app.sh\ngrep writeConcern /srv/lab/app.sh\nsh /srv/lab/app.sh\n\n"
     '# {dc: 2} 는 "dc 태그 값이 서로 다른 노드 둘 이상이 받을 때" 라는 뜻이다. 부산이 멈추면 이 쓰기는 wtimeout 오류가 나지만 primary 에는 이미 쓰였다(되돌려지지 않음). 앱은 오류를 "실패" 가 아니라 "확인 못 함" 으로 다룬다',
     mongo_setup(SEED, replset=3, files={f'{L}/app.sh': APP4}, after="echo $(( 27018 + RANDOM % 2 )) > /srv/lab/busan.txt\n"),
     [chk('dc 태그와 multiDC 쓰기 보장이 설정됐다', CHK4_CONF + ' | grep -qx OK'),
      chk('평소엔 저장되고 부산 노드가 멈추면 saved 가 찍히지 않는다', CHK4_RUN)])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    6: '''# secondary 인 27018(1번)부터 정상 종료하고 다시 띄운다. 복제셋의 mongod 는 kill 을 받고도 기존 연결을 정리하느라 15초쯤 더 떠 있으니 넉넉히 기다린다
kill $(cat /run/mongolab/1.pid); sleep 20
sh /srv/lab/start-node.sh 1; sleep 5
mongosh --quiet --port 27017 --eval 'rs.status().members.forEach(m => print(m.name, m.stateStr))'

# 1번이 SECONDARY 로 돌아온 것을 보고 27019(2번)로 넘어간다
kill $(cat /run/mongolab/2.pid); sleep 20
sh /srv/lab/start-node.sh 2; sleep 5
mongosh --quiet --port 27017 --eval 'rs.status().members.forEach(m => print(m.name, m.stateStr))'

# 둘 다 SECONDARY 이면 primary 를 넘기고, 27017 이 SECONDARY 가 된 것을 본 뒤 재시작한다
mongosh --quiet --port 27017 --eval 'rs.stepDown(60)'
sleep 5; mongosh --quiet --port 27018 --eval 'rs.status().members.forEach(m => print(m.name, m.stateStr))'
kill $(cat /run/mongolab/0.pid); sleep 20
sh /srv/lab/start-node.sh 0; sleep 5
mongosh --quiet --port 27018 --eval 'rs.status().members.forEach(m => print(m.name, m.stateStr))'

# secondary 재시작은 쓰기를 끊지 않는다. primary 는 넘긴 뒤(stepDown, 또는 SIGTERM 정상 종료도 먼저 넘긴다) 재시작해 쓰기가 끊기는 시간을 선출 1~2초로 줄인다. kill -9 로 primary 를 죽이면 다른 노드가 선거 시간 제한만큼 기다린 뒤 뽑아 더 오래 끊기고, 복제 안 된 쓰기는 롤백될 수 있다''',
    8: EX + '''cat /srv/lab/busan.txt
mongosh --quiet --port 27017 --eval 'rs.conf().members.forEach((m, i) => print(i, m.host))'

# 노드마다 dc 태그를 붙이고, "dc 값이 서로 다른 두 곳" 이라는 쓰기 보장에 multiDC 라는 이름을 준다
# 여기서는 busan.txt 가 27019(members[2])인 예다. 27018 이면 members[1] 을 busan, 나머지를 seoul 로 한다
mongosh --quiet --port 27017 --eval '
const c = rs.conf();
c.members[0].tags = {dc: "seoul"};
c.members[1].tags = {dc: "seoul"};
c.members[2].tags = {dc: "busan"};
c.settings.getLastErrorModes = {multiDC: {dc: 2}};
rs.reconfig(c)'

```edit /srv/lab/app.sh
 print('connected');
-db.orders.insertOne({at: new Date(), by: 'app'}, {writeConcern: {w: 'majority', wtimeout: 3000}});
+db.orders.insertOne({at: new Date(), by: 'app'}, {writeConcern: {w: 'multiDC', wtimeout: 3000}});
 print('saved');
```

sh /srv/lab/app.sh

# {dc: 2} 는 "dc 태그 값이 서로 다른 노드 둘 이상이 받을 때" 라는 뜻이다. 부산이 멈추면 이 쓰기는 wtimeout 오류가 나지만 primary 에는 이미 쓰였다(되돌려지지 않음). 앱은 오류를 "실패" 가 아니라 "확인 못 함" 으로 다룬다''',
})

if __name__ == '__main__':
    preview(b)
