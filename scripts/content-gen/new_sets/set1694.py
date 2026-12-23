import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, put, mongo_setup, mq, RS_URI
# 세트 1694: NoSQL·시계열 단원 190(MongoDB 복제셋과 쓰기 보장) 첫 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md (2026-12-17 Jiho "진행").
# 샌드박스 linux-nosql: mongo-lab-start --replset 3 (rs0, localhost:27017·27018·27019, 시작 약 3.4초, 선출 제한 2초).
#   노드 n 의 mongod PID 는 /run/mongolab/n.pid (포트 27017+n). 학습자도 이 파일로 노드를 끈다(명령줄 패턴으로 찾지 않는다).
#   setup 은 무작위 노드의 priority 를 올려 primary 를 바꾼다(선출 약 2~3초). 데이터는 작게(수십 건) 둔다.
# 실제로 확인한 것(8.0): primary 를 kill -9 하면 약 2초 뒤 다른 노드가 primary. 세 노드 중 하나가 죽은 채로 {w: 3} 쓰기는 wtimeout 이 없으면 끝나지 않고,
#   {w: 'majority'} 는 바로 끝난다. rs.reconfig 로 priority 0 을 주면 그 노드는 primary 가 되지 않는다.
# 겹침: Redis 복제·Sentinel 세트(단원 31)는 Redis 다. MongoDB 복제셋은 처음이다.

DOCS = [{"title": "MongoDB 매뉴얼: Replication", "url": "https://www.mongodb.com/docs/manual/replication/"},
        {"title": "MongoDB 매뉴얼: Write Concern", "url": "https://www.mongodb.com/docs/manual/reference/write-concern/"},
        {"title": "MongoDB 매뉴얼: Priority 0 Replica Set Members", "url": "https://www.mongodb.com/docs/manual/core/replica-set-priority-0-member/"}]
NOTE = ('이 터미널에는 MongoDB 복제셋 `rs0` 이 떠 있습니다. 노드 셋은 `localhost:27017`, `localhost:27018`, `localhost:27019` 이고, '
        f'복제셋 전체로 붙으려면 `mongosh "{RS_URI}"`, 노드 하나에 붙으려면 `mongosh --port 27018` 처럼 씁니다. '
        '노드 n(포트 27017+n)의 mongod PID 는 `/run/mongolab/n.pid` 에 있습니다.')

# 무작위 노드를 primary 로 만든다(priority 3). 끝나면 /var/tmp/.lab_primary 에 그 포트
PRIMARY = r'''K=$(( RANDOM % 3 )); P=$((27017 + K))
mongosh --quiet --port 27017 --eval "const c = rs.conf(); c.members.forEach(m => m.priority = 1); c.members[$K].priority = 3; rs.reconfig(c)" >/dev/null
i=0; until [ "$(mongosh --quiet --port $P --eval 'db.hello().isWritablePrimary' 2>/dev/null)" = true ]; do i=$((i+1)); [ $i -lt 60 ] || exit 1; sleep 0.5; done
echo $P > /var/tmp/.lab_primary
'''
SEED = r'''
const docs = []; for (let i = 1; i <= 30; i++) docs.push({ _id: i, v: Math.floor(Math.random() * 1000) });
db.items.insertMany(docs, { writeConcern: { w: 'majority' } });
'''

b = SetBuilder(1694, 'MongoDB 복제셋 1: 복제셋, 장애 조치, priority 0 노드, 쓰기 보장(writeConcern)',
               '노드 세 개짜리 MongoDB 복제셋을 다룹니다. 지금 primary 가 누구인지 찾고, primary 를 죽여 자동 장애 조치를 보고, '
               '절대 primary 가 되면 안 되는 백업용 노드를 설정하고, 노드 하나가 죽었을 때 멈춰 버리는 쓰기를 알맞은 쓰기 보장으로 고칩니다.',
               'linux-nosql', 'NoSQL·시계열', 190, 50, '🔁', DOCS, 1694)
b.use_case = 'MongoDB 복제셋에서 장애 조치가 일어날 때 무슨 일이 생기는지 알고, 데이터 유실과 무한 대기 없이 쓰는 writeConcern 을 고를 수 있어요.'

b.choice('노드를 홀수로 두는 이유',
         '복제셋을 노드 4개로 만들면 3개보다 나은 점이 거의 없다고 합니다. 이유로 맞는 것은?',
         'primary 를 뽑으려면 투표권의 과반이 필요합니다. 3개와 4개에서 과반은 각각 몇이고, 몇 개까지 죽어도 되나요?',
         ['4개도 과반이 3이라 견디는 장애 수가 1로 같다', '노드가 짝수면 복제가 아예 시작되지 않는다', '4개면 두 노드가 동시에 primary 가 된다', '짝수 노드는 쓰기를 모든 노드에 두 번 한다'], 0,
         '과반은 3개일 때 2, 4개일 때 3 이라 둘 다 노드 1개 장애까지만 견딥니다. 4개를 둘씩 갈라지면 어느 쪽도 과반이 없어 primary 가 없습니다. '
         '그래서 홀수로 두거나, 데이터 없이 투표만 하는 arbiter 를 쓰기도 합니다(쓰기 보장이 약해져 권장되지는 않음).')
b.choice('w: 1 로 쓴 데이터가 사라지는 때',
         '앱이 `{w: 1}` 로 쓰고 "성공" 을 받았습니다. 바로 다음 순간 primary 가 죽고 다른 노드가 새 primary 가 되었는데, 그 데이터가 없습니다. 이유로 맞는 것은?',
         'w: 1 은 누가 받았을 때 성공을 돌려주는지 보세요.',
         ['primary 만 받고 복제 전에 죽어 롤백됐다', '새 primary 가 오래된 데이터를 일부러 지웠다', 'w: 1 은 디스크가 아니라 캐시에만 쓴다', '장애 조치 중에는 모든 쓰기가 취소된다'], 0,
         '`w: 1` 은 primary 하나가 받으면 성공입니다. 복제되기 전에 primary 가 죽으면 그 쓰기는 다른 노드에 없고, 옛 primary 가 돌아오면 롤백됩니다. '
         '`w: "majority"` 는 과반 노드가 받은 뒤 성공을 돌려주므로 장애 조치 뒤에도 남습니다(MongoDB 5.0 부터 기본값).')
b.choice('secondary 에서 읽을 때',
         '보고서 쿼리를 secondary 로 보내려고 `readPreference: "secondaryPreferred"` 를 켰습니다. 주의할 점으로 맞는 것은?',
         'secondary 는 primary 의 기록(oplog)을 받아 따라가는 노드입니다.',
         ['복제 지연만큼 방금 쓴 값이 안 보일 수 있다', 'secondary 에서 읽으면 쓰기도 그 노드로 간다', 'secondary 읽기는 인덱스를 쓰지 못한다', 'secondary 가 하나면 읽기가 실패로 끝난다'], 0,
         'secondary 는 비동기로 따라가므로 지연만큼 오래된 값을 볼 수 있습니다. 방금 쓴 것을 바로 읽어야 하는 화면은 primary 에서 읽거나, '
         '인과적 일관성 세션(causal consistency)을 씁니다. 쓰기는 언제나 primary 로 갑니다.')
b.fill('과반 쓰기와 제한 시간',
       '노드 일부가 느리거나 죽어도 무한히 기다리지 않으면서, 장애 조치 뒤에도 남는 쓰기입니다. 빈칸을 채우세요.',
       '과반을 뜻하는 w 값과, 쓰기 보장을 기다릴 최대 밀리초 옵션입니다.',
       "db.items.insertOne(\n  { _id: 'x1', v: 1 },\n  { writeConcern: { w: '{0}', {1}: 3000 } }\n)",
       ['majority', 'wtimeout', 'all', 'maxTimeMS', 'quorum', 'timeoutMS'], [0, 1],
       "`w: 'majority'` 는 투표 노드의 과반이 받으면 성공입니다. `wtimeout` 은 쓰기 보장을 기다리는 최대 시간이고, 넘으면 오류를 돌려줍니다(쓰기 자체가 취소되는 것은 아님). "
       '`maxTimeMS` 는 쿼리 실행 시간 제한이라 복제 대기에는 쓰이지 않습니다.')

# ---- 실습 1: primary 찾기
S1 = mongo_setup(SEED, replset=3, after=PRIMARY)
b.nt('지금 primary 는 어느 노드인가',
     NOTE + '\n\n이 복제셋의 primary 가 방금 바뀌었습니다. 지금 primary 인 노드의 **포트 번호**를 `/srv/lab/primary.txt` 에 적으세요. '
     '그리고 각 노드의 상태(PRIMARY·SECONDARY)를 `rs.status()` 로 확인해 보세요.',
     '`db.hello()` 의 `primary` 필드나 `rs.status().members` 의 `name`·`stateStr` 을 보세요. 아무 노드에 붙어도 됩니다.',
     "mongosh --quiet --port 27017 --eval 'rs.status().members.forEach(m => print(m.name, m.stateStr))'\n"
     "mongosh --quiet --port 27017 --eval 'db.hello().primary' | cut -d: -f2 > /srv/lab/primary.txt\ncat /srv/lab/primary.txt\n\n"
     '# 드라이버는 복제셋 URI 로 붙으면 이렇게 primary 를 찾아 쓰기를 보낸다. 노드 하나의 주소만 박아 두면 장애 조치 뒤에 쓰기가 실패한다',
     S1,
     [chk('primary 포트가 맞다', '[ "$(tr -d "[:space:]" < /srv/lab/primary.txt)" = "$(cat /var/tmp/.lab_primary)" ]')])

# ---- 실습 2: 장애 조치
S2 = mongo_setup(SEED, replset=3, after=PRIMARY)
CHK2_DEAD = ('P=$(cat /var/tmp/.lab_primary); p=$(cat /run/mongolab/$((P - 27017)).pid); '
             '! kill -0 "$p" 2>/dev/null || [ "$(sed \'s/.*) //\' /proc/$p/stat 2>/dev/null | cut -c1)" = Z ]')  # 죽은 뒤 거둬지지 않은 좀비도 꺼진 것
CHK2_NEW = mq(r'''
const old = 'localhost:' + require('fs').readFileSync('/var/tmp/.lab_primary', 'utf8').trim();
const h = db.hello();
const f = require('fs').existsSync('/srv/lab/new_primary.txt') ? require('fs').readFileSync('/srv/lab/new_primary.txt', 'utf8').trim() : '';
const d = db.items.findOne({ _id: 'after-failover' });
print(h.primary && h.primary !== old && h.primary.endsWith(':' + f) && d ? 'OK' : 'NG ' + h.primary + ' ' + f + ' ' + !!d);
''', uri=RS_URI.replace('/lab?', '/lab?serverSelectionTimeoutMS=5000&'))
b.nt('primary 를 죽이고 장애 조치 확인하기',
     NOTE + '\n\n장애 조치를 직접 일으켜 봅니다.\n1. 지금 primary 노드의 mongod 를 **PID 파일로 찾아** 강제로 끄세요(`kill -9`).\n'
     '2. 남은 두 노드 중 새 primary 가 뽑히면, 그 포트를 `/srv/lab/new_primary.txt` 에 적으세요.\n'
     "3. **복제셋 URI 로** 붙어 `items` 에 `{_id: 'after-failover'}` 문서를 넣으세요.",
     'primary 의 포트에서 27017 을 빼면 PID 파일 번호입니다. 선출은 몇 초 걸리니 `db.hello().primary` 를 다시 확인하세요.',
     "P=$(mongosh --quiet --port 27017 --eval 'db.hello().primary' | cut -d: -f2); echo \"old primary $P\"\n"
     'kill -9 $(cat /run/mongolab/$((P - 27017)).pid)\n'
     'for q in 27017 27018 27019; do [ $q = $P ] || OTHER=$q; done\n'
     "until N=$(mongosh --quiet --port $OTHER --eval 'db.hello().primary' 2>/dev/null) && echo \"$N\" | grep -q '^localhost:' && [ \"$N\" != localhost:$P ]; do sleep 0.5; done   # 옛 primary 가 사라질 때까지\n"
     "mongosh --quiet --port $OTHER --eval 'db.hello().primary' | cut -d: -f2 | tee /srv/lab/new_primary.txt\n"
     f"mongosh --quiet \"{RS_URI}\" --eval \"db.items.insertOne({{_id: 'after-failover'}})\"\n\n"
     '# 과반(3개 중 2개)이 남아 있으므로 새 primary 를 뽑는다. 장애 조치 동안(약 2초) 쓰기는 실패하므로 앱은 재시도 가능한 쓰기(retryWrites, 기본 켬)로 넘긴다',
     S2,
     [chk('옛 primary 의 mongod 가 꺼졌다', CHK2_DEAD),
      chk('새 primary 를 적었고 복제셋에 문서가 들어갔다', CHK2_NEW + ' | grep -qx OK')])

# ---- 실습 3: priority 0 노드
S3 = mongo_setup(SEED, replset=3, after=r'''K=$(( 1 + RANDOM % 2 )); echo $((27017 + K)) > /srv/lab/backup_node.txt
''')
CHK3 = mq(r'''
const p = require('fs').readFileSync('/srv/lab/backup_node.txt', 'utf8').trim();
const c = rs.conf();
const m = c.members.find(x => x.host.endsWith(':' + p));
const others = c.members.filter(x => x !== m);
print(c.members.length === 3 && m && m.priority === 0 && m.votes === 1 && !m.hidden && others.every(x => x.priority > 0) && db.hello().isWritablePrimary !== undefined ? 'OK' : 'NG ' + JSON.stringify(c.members.map(x => [x.host, x.priority, x.votes])));
''', uri='mongodb://127.0.0.1:27017/lab')
b.nt('백업 전용 노드가 primary 가 되지 않게 하기',
     NOTE + '\n\n`/srv/lab/backup_node.txt` 의 노드는 디스크가 느린 백업 전용 서버라, **절대 primary 가 되면 안 됩니다**. 하지만 데이터는 계속 복제받고 선출 투표에는 참여해야 합니다.\n\n'
     '복제셋 설정을 바꿔 이 노드가 primary 후보가 되지 않게 하세요. 다른 두 노드는 primary 가 될 수 있어야 하고, 노드 셋 모두 복제셋에 남아 있어야 합니다.',
     '`rs.conf()` 로 설정을 받아 해당 멤버의 값을 바꾼 뒤 `rs.reconfig(설정)` 을 primary 에서 실행합니다. 투표(`votes`)는 그대로 두세요.',
     "B=$(cat /srv/lab/backup_node.txt)\n"
     "mongosh --quiet --port 27017 --eval \"const c = rs.conf(); c.members.find(m => m.host.endsWith(':$B')).priority = 0; rs.reconfig(c)\"\n"
     "mongosh --quiet --port 27017 --eval 'rs.conf().members.forEach(m => print(m.host, m.priority, m.votes))'\n\n"
     '# priority 0 은 복제·투표는 하고 primary 후보에서만 빠진다. hidden 을 함께 켜면 앱의 읽기 대상에서도 빠지고, 지연 복제(secondaryDelaySecs)용 노드도 이렇게 만든다',
     S3,
     [chk('백업 노드만 priority 0 이고 셋 모두 투표한다', CHK3 + ' | grep -qx OK')])

# ---- 실습 4: 노드 하나가 죽으면 멈추는 쓰기
APP = '''#!/bin/sh
# 주문 저장 앱(실습용). 주문 하나를 넣고 "saved" 를 찍는다.
URI="%s"
mongosh --quiet "$URI" --eval "db.orders.insertOne({at: new Date(), by: 'app'}, {writeConcern: {w: 3}}); print('saved')"
''' % RS_URI
S4 = mongo_setup(SEED, replset=3, files={f'{L}/app.sh': APP}, after=r'''chmod 755 /srv/lab/app.sh
K=$(( 1 + RANDOM % 2 )); kill -9 $(cat /run/mongolab/$K.pid); echo $((27017 + K)) > /var/tmp/.lab_down
''')
CNT4 = mq("print(db.orders.countDocuments({by: 'app'}))", uri=RS_URI)
CHK4 = (CNT4 + ' > /tmp/.b; out=$(timeout 10 sh /srv/lab/app.sh 2>&1); '
        '[ "$(' + CNT4 + ')" -gt "$(cat /tmp/.b)" ] && echo "$out" | grep -q saved')
b.nt('노드 하나가 죽자 멈춘 주문 저장 고치기',
     NOTE + '\n\n노드 하나가 죽었습니다(복구는 내일). 그 뒤로 주문 저장 앱 `sh /srv/lab/app.sh` 가 **끝나지 않고 멈춥니다**(Ctrl-C 로 끊으세요).\n\n'
     '`/srv/lab/app.sh` 의 쓰기 보장을 고쳐, 노드 하나가 죽어도 **장애 조치 뒤에 남는 수준**으로 저장되고, 복제가 늦어져도 **3초 넘게 기다리지 않게** 하세요. '
     '채점은 `app.sh` 를 실행해 "saved" 가 찍히고 주문이 늘었는지 봅니다.',
     '`w: 3` 은 세 노드 모두 받아야 성공이라, 하나가 죽으면 영원히 기다립니다. 과반 쓰기와 기다림 제한 옵션을 쓰세요(빈칸 문제 참고).',
     "sed -i \"s/{w: 3}/{w: 'majority', wtimeout: 3000}/\" /srv/lab/app.sh\ngrep writeConcern /srv/lab/app.sh\nsh /srv/lab/app.sh\n\n"
     "# w: 1 로 낮추면 멈추지는 않지만 장애 조치 때 롤백될 수 있다. 과반이 살아 있는 한 'majority' 는 바로 끝나고, wtimeout 은 과반마저 늦을 때의 안전장치다",
     S4,
     [chk('쓰기 보장이 과반이고 제한 시간이 3초 이하다', "grep -q \"w: *['\\\"]majority['\\\"]\" /srv/lab/app.sh && grep -oE 'wtimeout(MS)?: *[0-9]+' /srv/lab/app.sh | grep -oE '[0-9]+$' | awk '$1 > 0 && $1 <= 3000 {f=1} END {exit !f}'"),
      chk('노드 하나가 죽은 채로 저장이 끝난다', CHK4)])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: EX + '''mongosh --quiet --port 27017 --eval 'rs.status().members.forEach(m => print(m.name, m.stateStr))'

# PRIMARY 인 노드의 포트를 적는다

echo '27017' > /srv/lab/primary.txt

# 드라이버는 복제셋 URI 로 붙으면 이렇게 primary 를 찾아 쓰기를 보낸다. 노드 하나의 주소만 박아 두면 장애 조치 뒤에 쓰기가 실패한다''',
    6: EX + '''# 지금 primary 를 보고, 그 노드 번호(포트 - 27017)의 PID 파일로 끈다
mongosh --quiet --port 27017 --eval 'rs.status().members.forEach(m => print(m.name, m.stateStr))'
kill -9 $(cat /run/mongolab/0.pid)

# 잠깐 기다렸다가 살아 있는 노드에 새 primary 를 물어본다. 아직 없으면 조금 뒤 다시 본다
sleep 15; mongosh --quiet --port 27019 --eval 'rs.status().members.forEach(m => print(m.name, m.stateStr))'

# 새 primary 의 포트를 적는다
mongosh --quiet --port 27019 --eval 'print(db.hello().primary.split(":")[1])' > /srv/lab/new_primary.txt
cat /srv/lab/new_primary.txt

mongosh --quiet "mongodb://127.0.0.1:27017,127.0.0.1:27018,127.0.0.1:27019/lab?replicaSet=rs0" --eval 'db.items.insertOne({_id: "after-failover"})'

# 과반(3개 중 2개)이 남아 있으므로 새 primary 를 뽑는다. 장애 조치 동안(약 2초) 쓰기는 실패하므로 앱은 재시도 가능한 쓰기(retryWrites, 기본 켬)로 넘긴다''',
    7: EX + '''cat /srv/lab/backup_node.txt

# members 에서 몇 번째인지 본다(0 부터 센다)
mongosh --quiet --port 27017 --eval 'rs.conf().members.forEach((m, i) => print(i, m.host, m.priority))'

# 설정을 받아 그 노드의 priority 만 0 으로 바꿔 다시 건다
mongosh --quiet --port 27017 --eval 'const c = rs.conf(); c.members[2].priority = 0; rs.reconfig(c)'
mongosh --quiet --port 27017 --eval 'rs.conf().members.forEach((m, i) => print(i, m.host, m.priority))'

# priority 0 은 복제·투표는 하고 primary 후보에서만 빠진다. hidden 을 함께 켜면 앱의 읽기 대상에서도 빠지고, 지연 복제(secondaryDelaySecs)용 노드도 이렇게 만든다''',
    8: '''# w: 3 은 세 노드가 모두 받아야 끝난다. 과반만 받으면 되게 하고 3초까지만 기다린다
```edit /srv/lab/app.sh
-mongosh --quiet "$URI" --eval "db.orders.insertOne({at: new Date(), by: 'app'}, {writeConcern: {w: 3}}); print('saved')"
+mongosh --quiet "$URI" --eval "db.orders.insertOne({at: new Date(), by: 'app'}, {writeConcern: {w: 'majority', wtimeout: 3000}}); print('saved')"
```

sh /srv/lab/app.sh

# w: 1 로 낮추면 멈추지는 않지만 장애 조치 때 롤백될 수 있다. 과반이 살아 있는 한 'majority' 는 바로 끝나고, wtimeout 은 과반마저 늦을 때의 안전장치다''',
})

if __name__ == '__main__':
    preview(b)
