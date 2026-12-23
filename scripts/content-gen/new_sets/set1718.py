import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, RS_URI, put, mongo_setup, mq
# 세트 1718: NoSQL·시계열 단원 190(MongoDB 복제셋과 쓰기 보장) 세 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md, 2026-12-21 Jiho 승인(단원당 2세트 → 4세트 보강).
# 1694 는 primary 찾기·장애 조치·priority 0·writeConcern, 1704 는 oplog·뒤처진 노드·체인지 스트림·지연 노드였다.
# 여기서는 운영 중 손대는 일: 설정을 바꾸지 않고 원하는 노드로 primary 넘기기(stepDown + freeze), 클러스터 기본 읽기·쓰기 보장(setDefaultRWConcern),
#   태그로 분석 쿼리를 정해진 secondary 에 보내기(readPreference tags), 노드마다 oplog 크기 바꾸기(replSetResizeOplog).
# 샌드박스: mongo-lab-start --replset 3 (약 3.4초). 데이터는 작게(수천 건 안) 둔다.
# 실제로 확인한 것(8.0, mongosh 2.14):
#   - 우선순위를 모두 1 로 두고 한 secondary 를 rs.freeze(120) 한 뒤 primary 에서 rs.stepDown(60) 하면 나머지 secondary 가 primary 가 된다(설정 version 은 그대로, 선출 이유 stepUpRequestSkipDryRun).
#   - 두 secondary 를 SIGSTOP 하면 w:'majority' 쓰기는 끝나지 않고, w:1 은 0.4초에 끝난다. 2초 안에 SIGCONT 하면 primary 는 그대로였다.
#   - secondaryDelaySecs 멤버는 hello 의 hosts·passives 에 나오지 않아 드라이버가 그 노드로 읽기를 보내지 않는다(hidden 멤버와 함께 두면 readPreference secondary 가 서버 선택 시간 초과).
#   - $collStats queryExecStats.collectionScans.total 은 노드마다 그 컬렉션의 COLLSCAN 수라, 읽기가 어느 노드로 갔는지 셀 수 있다(opcounters 는 내부 동작으로도 는다).
#   - replSetResizeOplog 는 명령을 받은 노드의 oplog 만 바꾼다(다른 노드는 그대로).

DOCS = [{"title": "MongoDB 매뉴얼: rs.stepDown()", "url": "https://www.mongodb.com/docs/manual/reference/method/rs.stepDown/"},
        {"title": "MongoDB 매뉴얼: setDefaultRWConcern", "url": "https://www.mongodb.com/docs/manual/reference/command/setDefaultRWConcern/"},
        {"title": "MongoDB 매뉴얼: Read Preference Tag Sets", "url": "https://www.mongodb.com/docs/manual/core/read-preference-tags/"},
        {"title": "MongoDB 매뉴얼: replSetResizeOplog", "url": "https://www.mongodb.com/docs/manual/reference/command/replSetResizeOplog/"},
        {"title": "MongoDB 매뉴얼: Read Concern", "url": "https://www.mongodb.com/docs/manual/reference/read-concern/"}]
NOTE = ('이 터미널에는 MongoDB 복제셋 `rs0` 이 떠 있습니다. 노드 셋은 `localhost:27017`, `localhost:27018`, `localhost:27019` 이고, '
        f'복제셋 전체로 붙으려면 `mongosh "{RS_URI}"`, 노드 하나에 붙으려면 `mongosh --port 27018` 처럼 씁니다. '
        '노드 n(포트 27017+n)의 mongod PID 는 `/run/mongolab/n.pid` 에 있습니다.')
SEED = r'''
const docs = []; for (let i = 1; i <= 2000; i++) docs.push({ _id: i, region: ['seoul', 'busan', 'jeju'][i % 3], amount: Math.floor(Math.random() * 100000) });
db.sales.insertMany(docs, { writeConcern: { w: 3 } });
'''
WAIT_PRIMARY = r'''i=0; until [ "$(mongosh --quiet --port 27017 --eval 'db.hello().isWritablePrimary' 2>/dev/null)" = true ]; do i=$((i+1)); [ $i -lt 60 ] || exit 1; sleep 0.5; done
'''

b = SetBuilder(1718, 'MongoDB 복제셋 3: 원하는 노드로 primary 넘기기, 클러스터 기본 쓰기 보장, 분석 쿼리는 태그 노드로, 노드마다 oplog 크기',
               '복제셋을 운영하며 손대는 일을 해 봅니다. 설정을 바꾸지 않고 점검할 노드에서 원하는 노드로 primary 를 넘기고, 앱이 쓰기 보장을 빠뜨려도 과반 쓰기가 되게 클러스터 기본값을 정하고, '
               '무거운 분석 쿼리를 태그 붙인 secondary 로만 보내고, oplog 크기를 노드마다 바꿉니다.',
               'linux-nosql', 'NoSQL·시계열', 190, 56, '🍃', DOCS, 1718)
b.use_case = 'MongoDB 복제셋 점검 때 primary 를 계획대로 옮기고, 기본 쓰기·읽기 보장과 분석용 노드를 정해 장애 때 데이터를 잃거나 앱이 느려지지 않게 할 수 있어요.'

b.choice('readConcern "majority" 로 읽으면',
         '복제셋에서 `readConcern: {level: "majority"}` 로 읽을 때 보장되는 것은?',
         '롤백될 수 있는 데이터가 무엇인지 떠올려 보세요.',
         ['과반 노드에 복제돼 롤백되지 않을 데이터만 보인다', '읽는 순간 모든 노드에 똑같이 있는 데이터만 보인다', '가장 최근에 쓴 값을 늘 바로 볼 수 있다', '읽는 동안 다른 쓰기가 잠겨 값이 바뀌지 않는다'], 0,
         '"majority" 는 과반 노드가 받았다고 확인된 시점까지의 데이터만 돌려주므로, 장애 조치로 롤백될 쓰기를 읽는 일이 없습니다. 대신 방금 쓴 값이 아직 과반에 닿지 않았으면 안 보일 수 있습니다. '
         '"local"(기본)은 그 노드에 있는 최신 값을 주지만 롤백될 수 있습니다. 모든 노드에 있는지 보지는 않고, 읽기가 쓰기를 잠그지도 않습니다.')
b.choice('방금 쓴 것을 secondary 에서 읽기',
         '프로필을 고친 직후 같은 사용자가 화면을 다시 열면, 읽기를 secondary 로 보내는 앱이 가끔 옛 프로필을 보여 줍니다. secondary 에서 읽으면서 "내가 쓴 것은 꼭 보이게" 하려면?',
         '쓰기와 읽기를 한 세션으로 묶어 순서를 서버에 알려 주는 기능이 있습니다.',
         ['인과 일관성 세션에서 과반 쓰기·과반 읽기를 쓴다', '쓴 뒤 앱에서 1초를 기다렸다가 secondary 에서 읽는다', 'readPreference 를 nearest 로 바꿔 가까운 노드에서 읽는다', '쓰기를 w: 1 로 바꿔 primary 에 더 빨리 기록한다'], 0,
         '`causalConsistency: true` 세션은 쓰기의 시각(operationTime)을 기억해 다음 읽기에 `afterClusterTime` 으로 붙이고, secondary 는 그 시각까지 따라잡은 뒤 답합니다. '
         '확실한 보장을 위해 쓰기는 `w: "majority"`, 읽기는 `readConcern: "majority"` 와 함께 씁니다. 고정 대기는 복제가 늦으면 소용없고, nearest·w:1 은 순서를 보장하지 않습니다.')
b.choice('j: true 의 뜻',
         '`writeConcern: {w: 1, j: true}` 에 대한 설명으로 맞는 것은?',
         'j 는 journal(디스크의 쓰기 기록)입니다.',
         ['primary 가 저널에 디스크로 기록한 뒤에 성공을 알린다', 'secondary 하나가 받아 적은 뒤에 성공을 알린다', '저널을 꺼서 쓰기를 더 빠르게 끝낸다', '모든 노드가 저널을 맞춘 뒤에 성공을 알린다'], 0,
         '`j: true` 는 응답 전에 그 쓰기가 저널(디스크)에 남았음을 보장해, 그 노드가 바로 꺼져도 재시작 때 되살아납니다. 몇 노드가 받았는지는 `w` 가 정합니다. '
         '`w: "majority"` 는 기본으로 과반 노드의 저널까지 기다립니다(writeConcernMajorityJournalDefault). w:1 만으로는 롤백을 막지 못합니다.')
b.fill('과반 쓰기·저널·과반 읽기',
       '중요한 결제 기록을 과반 노드의 저널까지 남기고 3초 넘게 기다리지 않으며, 읽을 때는 롤백되지 않을 데이터만 봅니다. 빈칸을 채우세요.',
       '첫째는 저널 보장 옵션 이름, 둘째는 롤백되지 않을 데이터만 읽는 읽기 수준입니다.',
       'db.payments.insertOne(doc, { writeConcern: { w: "majority", {0}: true, wtimeout: 3000 } })\n'
       'db.payments.find({ user: 7 }).readConcern("{1}")',
       ['j', 'majority', 'fsync', 'local', 'journal', 'available'], [0, 1],
       '`j: true` 는 저널까지 남긴 뒤 응답합니다. `readConcern("majority")` 는 과반이 확인한 데이터만 돌려줍니다. '
       '`local`·`available` 은 그 노드의 최신 데이터(롤백될 수 있음)이고, `fsync` 는 옛 옵션 이름입니다.')

# ---- 실습 1: stepDown + freeze
# 대상은 늘 27019. priority 가 같으면 stepDown 의 선출 넘기기(election handoff)는 따라잡은 secondary 중 멤버 번호가 낮은 27018 을 고른다
#   (2026-12-21 확인: 조용한 복제셋에서 27017 rs.stepDown 5번 모두 27018). 대상을 무작위로 두면 stepDown 만 한 풀이가 절반은 통과해서 고정했다.
AFTER1 = r'''mongosh --quiet --port 27017 --eval "const c = rs.conf(); c.members.forEach(m => m.priority = 1); rs.reconfig(c)" >/dev/null
''' + WAIT_PRIMARY + r'''mongosh --quiet --port 27017 --eval 'print(rs.conf().version)' > /var/tmp/.lab_ver
cat /run/mongolab/0.pid /run/mongolab/1.pid /run/mongolab/2.pid | tr '\n' ' ' > /var/tmp/.lab_pids
echo 27019 > /srv/lab/target.txt
'''
CHK1 = (r'''T=$(cat /srv/lab/target.txt); [ "$(cat /run/mongolab/0.pid /run/mongolab/1.pid /run/mongolab/2.pid | tr '\n' ' ')" = "$(cat /var/tmp/.lab_pids)" ] && '''
        r'''for n in 0 1 2; do p=$(cat /run/mongolab/$n.pid); kill -0 $p && [ "$(sed 's/.*) //' /proc/$p/stat | cut -c1)" != Z ] || exit 1; done && '''
        r'''[ "$(mongosh --quiet --port $T --eval 'db.hello().isWritablePrimary')" = true ] && '''
        r'''[ "$(mongosh --quiet --port $T --eval 'print(rs.conf().version)')" = "$(cat /var/tmp/.lab_ver)" ]''')
b.nt('설정을 바꾸지 않고 원하는 노드로 primary 넘기기',
     NOTE + '\n\n27017 서버를 점검하려 합니다. 그 전에 primary 를 `/srv/lab/target.txt` 의 노드로 옮기세요. 조건이 있습니다.\n'
     '- 복제셋 설정(`rs.conf()`)은 **바꾸지 않는다**(priority 를 바꾸면 점검 뒤 되돌리는 일이 남습니다). 지금은 세 노드 모두 priority 1 입니다.\n'
     '- 어떤 mongod 도 **끄지 않는다**.\n\n그냥 primary 를 물러나게만 하면 남은 두 secondary 중 어느 쪽이 될지 모릅니다.',
     '물러나기는 `rs.stepDown(초)` 를 primary 에서, 한동안 primary 후보가 되지 않게 하는 것은 `rs.freeze(초)` 를 그 secondary 에서 합니다. 순서를 생각해 보세요. 선출에 몇 초 걸립니다.',
     'T=$(cat /srv/lab/target.txt); for p in 27018 27019; do [ $p = $T ] || O=$p; done\n'
     "mongosh --quiet --port $O --eval 'rs.freeze(120)'      # 다른 secondary 는 2분 동안 후보에서 빠진다\n"
     "mongosh --quiet --port 27017 --eval 'rs.stepDown(60)'  # 27017 은 60초 동안 다시 primary 가 되지 않는다\n"
     "until [ \"$(mongosh --quiet --port $T --eval 'db.hello().isWritablePrimary')\" = true ]; do sleep 0.5; done\n"
     "mongosh --quiet --port $T --eval 'rs.status().members.forEach(m => print(m.name, m.stateStr))'\n\n"
     '# stepDown 은 따라잡은 secondary 가 있을 때만 물러나고, 그 secondary 에게 바로 선출을 넘긴다(election handoff). freeze 로 후보를 하나로 좁히면 설정을 건드리지 않고 원하는 노드로 옮긴다. '
     'replSetStepUp 명령을 대상 노드에서 직접 보내는 방법도 있다',
     mongo_setup(SEED, replset=3, after=AFTER1),
     [chk('대상 노드가 primary 이고 설정 version·mongod 프로세스가 그대로다', CHK1)])

# ---- 실습 2: setDefaultRWConcern
APP2 = '''#!/bin/sh
# 결제 기록 앱(실습용). 결제 하나를 넣고 saved 를 찍는다.
mongosh --quiet "%s" --eval "
print('connected');
db.payments.insertOne({at: new Date(), amount: 1000}, {writeConcern: {w: 1}});
print('saved');
"
''' % RS_URI
CHK2_CONF = mq(r'''
const d = db.adminCommand({ getDefaultRWConcern: 1 });
const w = d.defaultWriteConcern || {}, r = d.defaultReadConcern || {};
print(w.w === 'majority' && Number(w.wtimeout) > 0 && Number(w.wtimeout) <= 5000 && r.level === 'majority' ? 'OK' : 'NG ' + JSON.stringify(d));
''', uri=RS_URI)
CHK2_RUN = (r'''P1=$(cat /run/mongolab/1.pid); P2=$(cat /run/mongolab/2.pid); kill -STOP $P1 $P2; timeout 2.5 sh /srv/lab/app.sh > /tmp/.a2 2>&1; kill -CONT $P1 $P2; '''
            r'''i=0; until [ "$(mongosh --quiet --port 27017 --eval 'db.hello().isWritablePrimary' 2>/dev/null)" = true ]; do i=$((i+1)); [ $i -lt 20 ] || break; sleep 0.3; done; '''
            r'''grep -q connected /tmp/.a2 && ! grep -q saved /tmp/.a2 && timeout 5 sh /srv/lab/app.sh | grep -q saved''')
b.nt('앱이 빠뜨려도 과반 쓰기가 되게(클러스터 기본값)',
     NOTE + '\n\n결제 앱 `sh /srv/lab/app.sh` 가 `w: 1` 로 써서, 장애 조치 때 결제가 롤백될 수 있습니다. 앱이 여럿이라 하나하나 고치기 전에 **복제셋 전체의 기본값**부터 정하기로 했습니다.\n'
     '1. 클러스터 기본 쓰기 보장을 **과반(majority)**, 기다리는 시간 제한을 **5초 이하**로, 기본 읽기 수준을 **majority** 로 정하세요.\n'
     '2. `app.sh` 가 이 기본값을 따르게 고치세요(쓰기 보장을 따로 적으면 그 값이 기본값보다 우선합니다). `print(\'connected\')` 줄은 그대로 둡니다.\n\n'
     '채점은 secondary 둘을 잠깐 멈춘 채 `app.sh` 를 돌려, 과반 확인 없이 saved 가 찍히지 않는지 봅니다.',
     '`db.adminCommand({setDefaultRWConcern: 1, defaultWriteConcern: {...}, defaultReadConcern: {...}})` 를 primary 에 보냅니다. 지금 값은 `getDefaultRWConcern` 으로 봅니다.',
     f"mongosh --quiet \"{RS_URI}\" --eval 'db.adminCommand({{setDefaultRWConcern: 1, defaultWriteConcern: {{w: \"majority\", wtimeout: 3000}}, defaultReadConcern: {{level: \"majority\"}}}})'\n"
     "sed -i 's/, {writeConcern: {w: 1}}//' /srv/lab/app.sh\ngrep insertOne /srv/lab/app.sh\nsh /srv/lab/app.sh\n"
     f"mongosh --quiet \"{RS_URI}\" --eval 'printjson(db.adminCommand({{getDefaultRWConcern: 1}}))'\n\n"
     '# 기본값은 요청에 쓰기·읽기 보장이 없을 때만 쓰인다. 5.0 부터 기본 쓰기 보장은 대개 majority 이지만 arbiter 가 있는 구성 등에서는 w:1 이 되니, 운영에서는 setDefaultRWConcern 으로 못박아 둔다',
     mongo_setup(SEED, replset=3, files={f'{L}/app.sh': APP2}),
     [chk('클러스터 기본 쓰기는 majority(제한 5초 이하), 읽기는 majority 다', CHK2_CONF + ' | grep -qx OK'),
      chk('secondary 둘이 멈추면 app.sh 가 saved 를 찍지 않고, 풀리면 저장된다', CHK2_RUN)])

# ---- 실습 3: 태그 읽기
REPORT3 = '''#!/bin/sh
# 지역별 매출 보고서(무거운 분석 쿼리). 지금은 primary 에서 돈다.
mongosh --quiet "%s" --eval "
db.sales.aggregate([{\\$group: {_id: '\\$region', total: {\\$sum: '\\$amount'}}}, {\\$sort: {_id: 1}}]).forEach(d => print(d._id, d.total));
"
''' % RS_URI
SCANS = r'''for p in 27017 27018 27019; do mongosh --quiet "mongodb://127.0.0.1:$p/lab?directConnection=true&readPreference=secondaryPreferred" --eval 'print(Number(db.sales.aggregate([{$collStats: {queryExecStats: {}}}]).toArray()[0].queryExecStats.collectionScans.total))'; done | tr '\n' ' ' '''
CHK3_TAG = mq(r'''
const a = 'localhost:' + require('fs').readFileSync('/srv/lab/analytics.txt', 'utf8').trim();
const c = rs.conf();
print(c.members.every(m => m.host === a ? (m.tags || {}).role === 'analytics' : (m.tags || {}).role !== 'analytics') && c.members.every(m => m.priority > 0 && !m.hidden) ? 'OK' : 'NG');
''', uri='mongodb://127.0.0.1:27017/lab')
CHK3_RUN = ('A=$(cat /srv/lab/analytics.txt); B=$(' + SCANS + '); out=$(timeout 10 sh /srv/lab/report.sh 2>&1); C=$(' + SCANS + '); '
            'set -- $B; b0=$1; b1=$2; b2=$3; set -- $C; '
            'case $A in 27018) [ $2 -gt $b1 ] && [ $1 = $b0 ] && [ $3 = $b2 ];; 27019) [ $3 -gt $b2 ] && [ $1 = $b0 ] && [ $2 = $b1 ];; *) false;; esac && '
            'echo "$out" | grep -q "^busan "')
b.nt('무거운 분석 쿼리는 분석용 노드로만',
     NOTE + '\n\n지역별 매출 보고서 `sh /srv/lab/report.sh` 가 primary 에서 돌아 주문 처리를 느리게 합니다. `/srv/lab/analytics.txt` 의 노드를 분석 전용으로 쓰기로 했습니다.\n'
     '1. 그 노드에 태그 `role: "analytics"` 를 붙이세요(다른 노드에는 붙이지 않습니다. priority·hidden 은 그대로).\n'
     '2. `report.sh` 가 **그 태그가 붙은 secondary 에서만** 읽게 고치세요.\n\n'
     '채점은 `report.sh` 를 돌리고, 노드마다 `sales` 를 전체 훑은 횟수(`$collStats` 의 `queryExecStats.collectionScans`)가 어디서 늘었는지 봅니다.',
     '태그는 `rs.conf()` 의 멤버에 `tags: {...}` 를 넣고 `rs.reconfig` 합니다. 읽기 대상은 연결 문자열의 `readPreference=secondary&readPreferenceTags=role:analytics` 로 정할 수 있습니다.',
     'A=$(cat /srv/lab/analytics.txt)\n'
     "mongosh --quiet --port 27017 --eval \"const c = rs.conf(); c.members.forEach(m => { if (m.host === 'localhost:$A') m.tags = {role: 'analytics'}; }); rs.reconfig(c)\"\n"
     "sed -i 's/replicaSet=rs0/replicaSet=rs0\\&readPreference=secondary\\&readPreferenceTags=role:analytics/' /srv/lab/report.sh\n"
     'grep mongosh /srv/lab/report.sh\nsh /srv/lab/report.sh\n\n'
     '# 태그에 맞는 노드가 없으면 읽기가 실패한다(다른 노드로 넘어가지 않는다). 태그 목록을 여러 개 주거나 마지막에 {} 를 두면 차례로 물러선다. 분석 노드가 늦게 따라오면 보고서도 그만큼 옛 데이터다',
     mongo_setup(SEED, replset=3, after="echo $(( 27018 + RANDOM % 2 )) > /srv/lab/analytics.txt\n", files={f'{L}/report.sh': REPORT3}),
     [chk('분석 노드에만 role: analytics 태그가 있다', CHK3_TAG + ' | grep -qx OK'),
      chk('report.sh 의 읽기가 분석 노드에서만 일어난다', CHK3_RUN)])

# ---- 실습 4: 노드마다 oplog 크기
CHK4 = (r'''for p in 27017 27018 27019; do mongosh --quiet "mongodb://127.0.0.1:$p/lab?directConnection=true&readPreference=secondaryPreferred" --eval 'print(Number(db.getSiblingDB("local").oplog.rs.stats().maxSize))'; done | sort -u | tr -d '\n' | grep -qx 2097152000''')
b.nt('세 노드의 oplog 를 모두 2000MB 로',
     NOTE + '\n\n쓰기가 많아져 oplog 창(secondary 가 끊겼다 돌아와도 따라잡을 수 있는 시간)이 짧아질까 걱정입니다. 디스크를 검토해 oplog 를 **세 노드 모두 2000MB** 로 맞추기로 했습니다(재시작하지 않습니다).\n\n'
     '지금 크기를 노드마다 확인한 뒤 바꾸세요. 채점은 노드마다 직접 붙어 `local.oplog.rs` 의 최대 크기를 봅니다.',
     '`db.adminCommand({replSetResizeOplog: 1, size: MB})` 입니다. 이 명령이 어느 노드의 oplog 를 바꾸는지 확인해 보세요. 크기는 `db.getSiblingDB("local").oplog.rs.stats().maxSize`(바이트)입니다.',
     "for p in 27017 27018 27019; do\n  mongosh --quiet --port $p --eval 'db.adminCommand({replSetResizeOplog: 1, size: 2000}); print(db.getSiblingDB(\"local\").oplog.rs.stats().maxSize)'\ndone\n\n"
     '# oplog 크기는 노드마다 따로다. 복제셋 URI 로 한 번만 보내면 primary 만 바뀐다. secondary 의 oplog 가 작으면 그 노드가 primary 가 됐을 때 다른 노드가 따라잡을 창이 짧아지니 모두 맞춘다. 창 길이는 rs.printReplicationInfo() 로 본다',
     mongo_setup(SEED, replset=3),
     [chk('세 노드 모두 oplog 최대 크기가 2000MB 다', CHK4)])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: EX + '''cat /srv/lab/target.txt

# 대상이 아닌 secondary 를 2분 동안 후보에서 뺀다
mongosh --quiet --port 27018 --eval 'rs.freeze(120)'

# 27017 이 물러나면 남은 후보는 27019 하나뿐이다
mongosh --quiet --port 27017 --eval 'rs.stepDown(60)'
sleep 5; mongosh --quiet --port 27019 --eval 'rs.status().members.forEach(m => print(m.name, m.stateStr))'

# stepDown 은 따라잡은 secondary 가 있을 때만 물러나고, 그 secondary 에게 바로 선출을 넘긴다(election handoff). freeze 로 후보를 하나로 좁히면 설정을 건드리지 않고 원하는 노드로 옮긴다. replSetStepUp 명령을 대상 노드에서 직접 보내는 방법도 있다''',
    6: '''mongosh --quiet "mongodb://127.0.0.1:27017,127.0.0.1:27018,127.0.0.1:27019/lab?replicaSet=rs0" --eval 'db.adminCommand({setDefaultRWConcern: 1, defaultWriteConcern: {w: "majority", wtimeout: 3000}, defaultReadConcern: {level: "majority"}})'

# 앱이 따로 적은 값이 기본값보다 우선하므로 지운다
```edit /srv/lab/app.sh
 print('connected');
-db.payments.insertOne({at: new Date(), amount: 1000}, {writeConcern: {w: 1}});
+db.payments.insertOne({at: new Date(), amount: 1000});
 print('saved');
```

sh /srv/lab/app.sh
mongosh --quiet "mongodb://127.0.0.1:27017,127.0.0.1:27018,127.0.0.1:27019/lab?replicaSet=rs0" --eval 'db.adminCommand({getDefaultRWConcern: 1})'

# 기본값은 요청에 쓰기·읽기 보장이 없을 때만 쓰인다. 5.0 부터 기본 쓰기 보장은 대개 majority 이지만 arbiter 가 있는 구성 등에서는 w:1 이 되니, 운영에서는 setDefaultRWConcern 으로 못박아 둔다''',
    7: EX + '''cat /srv/lab/analytics.txt
mongosh --quiet --port 27017 --eval 'rs.conf().members.forEach((m, i) => print(i, m.host))'

# 번호는 0 부터라 27018 은 members[1], 27019 는 members[2] 다
mongosh --quiet --port 27017 --eval 'const c = rs.conf(); c.members[1].tags = {role: "analytics"}; rs.reconfig(c)'

# 접속 주소 끝에 읽을 곳을 적는다. secondary 이면서 태그가 맞는 노드에서만 읽는다
```edit /srv/lab/report.sh
-mongosh --quiet "mongodb://127.0.0.1:27017,127.0.0.1:27018,127.0.0.1:27019/lab?replicaSet=rs0" --eval "
+mongosh --quiet "mongodb://127.0.0.1:27017,127.0.0.1:27018,127.0.0.1:27019/lab?replicaSet=rs0&readPreference=secondary&readPreferenceTags=role:analytics" --eval "
```

sh /srv/lab/report.sh

# 태그에 맞는 노드가 없으면 읽기가 실패한다(다른 노드로 넘어가지 않는다). 태그 목록을 여러 개 주거나 마지막에 {} 를 두면 차례로 물러선다. 분석 노드가 늦게 따라오면 보고서도 그만큼 옛 데이터다''',
})

if __name__ == '__main__':
    preview(b)
