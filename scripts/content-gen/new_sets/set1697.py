import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, put, COMMON
# 세트 1697: NoSQL·시계열 단원 192(와이드 컬럼 모델링, Cassandra) 첫 세트. 객관식 4 + 빈칸 1 + 실습 3.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md 단원 표 "퀴즈·출력 읽기"(2026-12-17 Jiho "진행"). Cassandra 는 JVM 이라 nosql 등급(1GiB)에 띄우지 않는다.
# 실습은 Cassandra 가 내는 출력 모양(nodetool ring·status·tablestats)을 setup 의 python3 가 무작위로 만들고, 학습자가 그 출력으로 답을 계산한다(출력 읽기 실습).
#   토큰 범위 규칙: 노드는 (앞 노드 토큰, 자기 토큰] 을 맡고, 키 토큰보다 크거나 같은 첫 노드가 주 복제본, SimpleStrategy RF=3 이면 시계 방향 다음 두 노드가 나머지 복제본.
#   단순하게 노드마다 토큰 하나(num_tokens 1)로 둔다. 실제 기본값은 vnode 16개라는 점을 실습 글에 적는다.
# 겹침: 새 분야. Kafka·Redis Cluster 의 파티션·해시 슬롯 세트와 개념은 닮았지만 Cassandra 토큰 링·일관성 수준은 처음이다.

DOCS = [{"title": "Apache Cassandra 문서: Data Modeling", "url": "https://cassandra.apache.org/doc/latest/cassandra/developing/data-modeling/index.html"},
        {"title": "Apache Cassandra 문서: Dynamo (토큰 링·복제·일관성 수준)", "url": "https://cassandra.apache.org/doc/latest/cassandra/architecture/dynamo.html"},
        {"title": "Apache Cassandra 문서: nodetool tablestats", "url": "https://cassandra.apache.org/doc/latest/cassandra/managing/tools/nodetool/tablestats.html"}]


def setup(py):
    s = COMMON + put('/var/tmp/.s.py', py) + '\npython3 /var/tmp/.s.py\nrm -f /var/tmp/.s.py\n'
    return put('/var/tmp/.s.sh', s) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


RING = r'''
import random
ips = ['10.0.0.%d' % i for i in random.sample(range(11, 60), 6)]
toks = sorted(set(random.randint(-9 * 10**18, 9 * 10**18) for _ in range(6)))
assert len(toks) == 6
nodes = list(zip(toks, ips))
def replicas(t, rf=3):
    i = next((k for k, (tk, _) in enumerate(nodes) if tk >= t), 0)
    return [nodes[(i + j) % 6][1] for j in range(rf)]
'''

b = SetBuilder(1697, '와이드 컬럼 1: 파티션 키 설계, 토큰 링, 일관성 수준, tablestats 읽기',
               'Cassandra 같은 와이드 컬럼 저장소는 "어떤 쿼리를 할지" 로 테이블을 설계합니다. 파티션 키·클러스터링 키를 고르는 기준을 보고, '
               'nodetool 출력으로 키가 어느 노드에 저장되는지, 노드가 죽었을 때 어떤 요청이 성공하는지, 어느 테이블이 위험한지 직접 계산합니다.',
               'linux-nosql', 'NoSQL·시계열', 192, 70, '🧩', DOCS, 1697)
b.use_case = 'Cassandra 계열 저장소의 테이블을 쿼리 중심으로 설계하고, 노드 장애 때 일관성 수준별로 무엇이 실패할지 nodetool 출력으로 판단할 수 있어요.'

b.choice('파티션 키 고르기',
         '센서 10만 개가 10초마다 값을 보냅니다. 조회는 늘 "센서 하나의 하루치를 최신순으로" 입니다. 알맞은 기본 키는?',
         '파티션 하나가 끝없이 커지지 않으면서, 한 쿼리가 파티션 하나만 읽게 하세요.',
         ['PRIMARY KEY ((sensor_id, day), ts)', 'PRIMARY KEY (sensor_id, ts)', 'PRIMARY KEY ((day), sensor_id, ts)', 'PRIMARY KEY (ts, sensor_id)'], 0,
         '파티션 키 (sensor_id, day) 는 센서·하루마다 파티션을 하나 만들어 크기가 하루치(8,640행)로 묶이고, 쿼리가 파티션 하나만 읽습니다. 클러스터링 키 ts 로 파티션 안이 시각순 정렬됩니다(WITH CLUSTERING ORDER BY (ts DESC)). '
         'sensor_id 만 파티션 키면 파티션이 영원히 커지고, day 만이면 하루 동안 모든 쓰기가 한 파티션(한 노드 묶음)에 몰립니다.')
b.choice('읽기와 쓰기 일관성 수준',
         '복제 계수(RF)가 3 입니다. 방금 쓴 값을 다음 읽기에서 **반드시** 보려면 쓰기·읽기 일관성 수준을 어떻게 해야 하나?',
         '쓰기를 확인한 복제본 수 W 와 읽기에서 묻는 복제본 수 R 이 겹치려면 R + W 가 얼마보다 커야 할까요?',
         ['쓰기 QUORUM, 읽기 QUORUM', '쓰기 ONE, 읽기 LOCAL_ONE', '쓰기 ONE, 읽기 QUORUM', '쓰기 ANY, 읽기 QUORUM'], 0,
         'R + W > RF 면 읽는 복제본 중 적어도 하나는 최신 값을 가집니다. RF 3 에서 QUORUM 은 2 라 2 + 2 = 4 > 3. ONE+QUORUM 은 1 + 2 = 3 이라 겹치지 않을 수 있습니다. '
         'QUORUM/QUORUM 이면 노드 하나가 죽어도 읽기·쓰기가 모두 됩니다(ALL 은 하나만 죽어도 실패).')
b.choice('지우기가 비싼 이유',
         'Cassandra 에서 큐처럼 행을 넣고 처리 후 DELETE 하는 테이블을 만들었더니, 시간이 갈수록 읽기가 느려지고 "tombstone" 경고가 쏟아졌습니다. 이유로 맞는 것은?',
         'Cassandra 는 파일(SSTable)을 고쳐 쓰지 않고 새로 씁니다. 지운 사실은 어떻게 기록될까요?',
         ['지운 표시(tombstone)를 읽을 때 훑는다', '삭제할 때마다 모든 노드가 잠겨 쓰기를 막는다', 'DELETE 는 행을 지우지 않고 무시해 버린다', '삭제된 행이 다른 파티션으로 옮겨 간다'], 0,
         '삭제는 "지웠다" 는 표시(tombstone)를 새로 쓰는 일이고, gc_grace_seconds(기본 10일)가 지나 컴팩션될 때까지 남습니다. 읽기는 그 표시들을 모두 훑어야 해서 느려집니다. '
         '그래서 큐처럼 넣고 지우는 패턴은 Cassandra 에서 안티패턴이고, 시간으로 만료되는 데이터는 TTL 과 시간 단위 테이블·TWCS 컴팩션을 씁니다.')
b.choice('ALLOW FILTERING 경고',
         "`SELECT * FROM readings WHERE temp > 30;` 을 실행하니 Cassandra 가 ALLOW FILTERING 을 붙이라고 합니다. 붙이면 생기는 일은?",
         '파티션 키 조건이 없으면 어느 노드의 어느 파티션을 읽어야 할지 모릅니다.',
         ['모든 노드의 파티션을 훑어 거른다', 'temp 에 인덱스가 자동으로 만들어진다', '조건에 맞는 파티션 하나만 골라 읽는다', '결과를 캐시해 두 번째부터는 빠르다'], 0,
         '파티션 키 없이 거르면 클러스터 전체를 훑습니다. 데이터가 작을 때만 쓸 수 있고 운영 쿼리에는 쓰면 안 됩니다. '
         '이런 조회가 필요하면 그 쿼리에 맞는 테이블(예: 온도 구간을 파티션 키로 한 테이블)을 하나 더 만들어 함께 씁니다(쿼리마다 테이블, 비정규화).')
b.fill('쿼리에 맞춘 테이블',
       '"센서 하나의 하루치를 최신순으로" 읽는 테이블입니다. 빈칸을 채우세요.',
       '파티션 안 정렬 순서를 정하는 절과, 그 순서의 방향입니다.',
       'CREATE TABLE readings_by_sensor_day (\n  sensor_id text, day date, ts timestamp, temp double,\n  PRIMARY KEY ((sensor_id, day), ts)\n) WITH {0} (ts {1});',
       ['CLUSTERING ORDER BY', 'DESC', 'ORDER BY', 'ASC', 'PARTITION BY', 'SORTED BY'], [0, 1],
       '`WITH CLUSTERING ORDER BY (ts DESC)` 는 파티션 안의 행을 디스크에 시각 내림차순으로 둡니다. 그래서 `LIMIT 100` 같은 최신 조회가 앞에서부터 바로 읽힙니다. '
       '쿼리의 `ORDER BY` 는 클러스터링 키 순서나 그 반대로만 쓸 수 있습니다.')

# ---- 실습 1: 토큰 링에서 복제본 찾기
PY1 = RING + r'''
lines = ['Datacenter: dc1', '==========', 'Address      Rack   Status State   Load        Owns    Token', '']
for t, ip in nodes:
    lines.append('%-12s rack1  Up     Normal  %-10s  ?       %d' % (ip, '%.2f GiB' % random.uniform(10, 30), t))
open('/srv/lab/ring.txt', 'w').write('\n'.join(lines) + '\n')
keys = []
for k in range(6):
    t = random.randint(-9 * 10**18, 9 * 10**18)
    if k == 0: t = random.randint(toks[-1] + 1, 9 * 10**18)       # 마지막 토큰보다 큰 키(한 바퀴 돌아감)
    keys.append(('dev-%d' % random.randint(1000, 9999), t))
open('/srv/lab/keys.txt', 'w').write(''.join('%s %d\n' % kt for kt in keys))
open('/var/tmp/.lab_ans', 'w').write(''.join('%s %s\n' % (k, ' '.join(replicas(t))) for k, t in keys))
'''
b.nt('토큰 링에서 키의 복제본 찾기',
     '`/srv/lab/ring.txt` 는 노드 6개짜리 Cassandra 클러스터의 `nodetool ring` 출력이고(설명을 쉽게 하려고 노드마다 토큰 하나), '
     '`/srv/lab/keys.txt` 는 파티션 키와 그 Murmur3 토큰입니다(`키 토큰`).\n\n'
     '키스페이스는 `SimpleStrategy`, 복제 계수 3 입니다. 규칙:\n'
     '- 노드는 (앞 노드 토큰, 자기 토큰] 범위를 맡는다. 키 토큰 **이상**인 첫 노드가 첫 복제본(가장 큰 토큰보다 크면 맨 앞 노드로 돌아감).\n'
     '- 나머지 두 복제본은 링을 따라 다음 두 노드.\n\n'
     '`/srv/lab/replicas.txt` 에 키마다 `키 첫복제본 둘째 셋째`(IP) 를 `keys.txt` 와 같은 순서로 적으세요.',
     '링 출력은 이미 토큰순입니다. 키 토큰이 어느 두 줄 사이에 드는지 찾으면 됩니다. 음수는 절댓값이 클수록 작은 수이고, 자릿수가 다른 것도 있으니 조심하세요. 실제 클러스터에서는 `nodetool getendpoints 키스페이스 테이블 키` 가 이 계산을 해 줍니다.',
     "python3 - <<'PY'\nring = [l.split() for l in open('/srv/lab/ring.txt') if l.startswith('10.')]\n"
     "nodes = sorted((int(r[-1]), r[0]) for r in ring)\nout = []\n"
     "for line in open('/srv/lab/keys.txt'):\n    k, t = line.split(); t = int(t)\n"
     "    i = next((n for n, (tk, _) in enumerate(nodes) if tk >= t), 0)\n"
     "    out.append(k + ' ' + ' '.join(nodes[(i + j) % len(nodes)][1] for j in range(3)))\n"
     "open('/srv/lab/replicas.txt', 'w').write('\\n'.join(out) + '\\n')\nPY\ncat /srv/lab/replicas.txt\n\n"
     '# 실제 기본값은 노드마다 vnode 토큰 16개(num_tokens)라 범위가 잘게 섞이고, NetworkTopologyStrategy 는 랙·데이터센터가 겹치지 않게 고른다',
     setup(PY1),
     [chk('키마다 복제본 세 노드가 맞다', '[ "$(awk \'NF{print $1, $2, $3, $4}\' /srv/lab/replicas.txt 2>/dev/null)" = "$(cat /var/tmp/.lab_ans)" ]')])

# ---- 실습 2: 노드가 죽었을 때 성공하는 요청
PY2 = RING + r'''
down = set(random.sample(ips, 2))
st = ['Datacenter: dc1', '===============', 'Status=Up/Down', '|/ State=Normal/Leaving/Joining/Moving',
      '--  Address      Load        Tokens  Owns   Host ID                               Rack']
import uuid
for t, ip in nodes:
    st.append('%s  %-11s  %-10s  1       ?      %s  rack1' % ('DN' if ip in down else 'UN', ip, '%.2f GiB' % random.uniform(10, 30), uuid.uuid4()))
open('/srv/lab/status.txt', 'w').write('\n'.join(st) + '\n')
keys = {('k%d' % i): random.randint(-9 * 10**18, 9 * 10**18) for i in range(1, 7)}
open('/srv/lab/endpoints.txt', 'w').write(''.join('%s %s\n' % (k, ' '.join(replicas(t))) for k, t in keys.items()))
need = {'ONE': 1, 'TWO': 2, 'QUORUM': 2, 'ALL': 3}
reqs = []; ans = []
for i in range(1, 11):
    k = random.choice(list(keys)); cl = random.choice(list(need))
    alive = sum(1 for ip in replicas(keys[k]) if ip not in down)
    reqs.append('r%d %s %s' % (i, k, cl)); ans.append('r%d %s' % (i, 'ok' if alive >= need[cl] else 'fail'))
open('/srv/lab/requests.txt', 'w').write('\n'.join(reqs) + '\n')
open('/var/tmp/.lab_ans', 'w').write('\n'.join(ans) + '\n')
'''
b.nt('노드 둘이 죽었을 때 성공하는 요청 가리기',
     '노드 6개, 복제 계수 3 인 Cassandra 클러스터에서 노드 둘이 죽었습니다.\n'
     '- `/srv/lab/status.txt`: `nodetool status` 출력(`UN` 살아 있음, `DN` 죽음)\n'
     '- `/srv/lab/endpoints.txt`: 키마다 복제본 세 노드(`nodetool getendpoints` 결과를 모은 것, `키 IP IP IP`)\n'
     '- `/srv/lab/requests.txt`: 들어온 요청(`요청id 키 일관성수준`)\n\n'
     '일관성 수준마다 응답해야 하는 복제본 수는 ONE 1, TWO 2, QUORUM 2(= 3/2 + 1), ALL 3 입니다. '
     '요청마다 성공하는지 판단해 `/srv/lab/result.txt` 에 `요청id ok` 또는 `요청id fail` 을 요청 순서대로 적으세요(살아 있는 복제본 수로 판단, 힌티드 핸드오프는 생각하지 않음).',
     '죽은 노드 목록을 먼저 뽑고(`awk \'$1 == "DN" {print $2}\'`), 키의 복제본 중 살아 있는 수를 세어 필요한 수와 비교하세요.',
     "awk '$1 == \"DN\" {print $2}' /srv/lab/status.txt > /tmp/down\n"
     "while read -r id k cl; do\n  alive=0\n  for ip in $(grep \"^$k \" /srv/lab/endpoints.txt | cut -d' ' -f2-); do grep -qx \"$ip\" /tmp/down || alive=$((alive+1)); done\n"
     "  case $cl in ONE) need=1;; TWO|QUORUM) need=2;; ALL) need=3;; esac\n"
     "  [ $alive -ge $need ] && echo \"$id ok\" || echo \"$id fail\"\ndone < /srv/lab/requests.txt > /srv/lab/result.txt\ncat /srv/lab/result.txt\n\n"
     '# 같은 키라도 복제본이 어느 노드냐에 따라 결과가 갈린다. 실패한 쓰기도 일부 복제본에는 남을 수 있어(롤백 없음) 재시도는 멱등하게 짠다',
     setup(PY2),
     [chk('요청마다 성공·실패가 맞다', '[ "$(awk \'NF{print $1, $2}\' /srv/lab/result.txt 2>/dev/null)" = "$(cat /var/tmp/.lab_ans)" ]')])

# ---- 실습 3: tablestats 에서 위험한 테이블 찾기
PY3 = r'''
import random
names = ['ks.events', 'ks.users', 'ks.sessions', 'ks.readings', 'ks.queue', 'ks.audit']
random.shuffle(names)
big = names[0]; tomb = names[1]
out = []
for n in names:
    ks, t = n.split('.')
    mx = random.randint(2, 60) * 1024 * 1024
    if n == big: mx = random.randint(300, 900) * 1024 * 1024
    tb = round(random.uniform(0, 40), 1)
    if n == tomb: tb = round(random.uniform(500, 2000), 1)
    out.append('Keyspace : %s\n\tRead Count: %d\n\tWrite Count: %d\n\t\tTable: %s\n\t\tSSTable count: %d\n\t\tSpace used (live): %d\n'
               '\t\tCompacted partition minimum bytes: %d\n\t\tCompacted partition maximum bytes: %d\n\t\tCompacted partition mean bytes: %d\n'
               '\t\tAverage live cells per slice (last five minutes): %.1f\n\t\tMaximum live cells per slice (last five minutes): %d\n'
               '\t\tAverage tombstones per slice (last five minutes): %.1f\n\t\tMaximum tombstones per slice (last five minutes): %d\n----------------\n'
               % (ks, random.randint(10**4, 10**7), random.randint(10**4, 10**7), t, random.randint(2, 40), random.randint(10**8, 10**11),
                  random.randint(20, 400), mx, random.randint(1000, 200000), random.uniform(1, 50), random.randint(50, 500), tb, int(tb * 3) + 1))
open('/srv/lab/tablestats.txt', 'w').write('Total number of tables: %d\n----------------\n' % len(names) + ''.join(out))
open('/var/tmp/.lab_ans', 'w').write('big=%s tomb=%s\n' % (big, tomb))
'''
b.nt('tablestats 에서 위험한 테이블 찾기',
     '`/srv/lab/tablestats.txt` 는 `nodetool tablestats` 출력입니다. 운영 점검에서 두 가지를 찾으세요.\n'
     '- **big**: 가장 큰 파티션이 가장 큰 테이블(`Compacted partition maximum bytes` 가 가장 큼). 큰 파티션은 컴팩션·복구·읽기를 느리게 한다.\n'
     '- **tomb**: 읽을 때 tombstone 을 가장 많이 훑는 테이블(`Average tombstones per slice (last five minutes)` 가 가장 큼).\n\n'
     '`/srv/lab/check.txt` 에 `big=키스페이스.테이블 tomb=키스페이스.테이블` 한 줄로 적으세요.',
     "테이블 이름(`Table:`)은 그 아래 숫자들보다 먼저 나옵니다. `grep -E 'Table:|partition maximum|tombstones per slice'` 로 필요한 줄만 뽑아 보면 한눈에 견줄 수 있습니다. 키스페이스 이름은 `Keyspace :` 줄에 있습니다.",
     "awk -F': ' '/^Keyspace/{ks=$2} /Table:/{t=ks\".\"$2}\n"
     "  /Compacted partition maximum bytes/{if ($2+0 > bm) {bm=$2+0; big=t}}\n"
     "  /Average tombstones per slice/{if ($2+0 > tm) {tm=$2+0; tomb=t}}\n"
     "  END{print \"big=\" big \" tomb=\" tomb}' /srv/lab/tablestats.txt > /srv/lab/check.txt\ncat /srv/lab/check.txt\n\n"
     '# 파티션이 수백 MB 면 파티션 키에 시간 버킷을 넣어 쪼갠다. tombstone 이 많으면 지우는 패턴(큐처럼 쓰기)을 TTL·시간 단위 테이블로 바꾼다',
     setup(PY3),
     [chk('큰 파티션 테이블과 tombstone 테이블이 맞다', '[ "$(tr -d "[:space:]" < /srv/lab/check.txt)" = "$(tr -d "[:space:]" < /var/tmp/.lab_ans)" ]')])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    6: EX + '''# 토큰이 작은 순서로 노드가 나온다
cat /srv/lab/ring.txt
cat /srv/lab/keys.txt

# 키 토큰보다 크거나 같은 첫 토큰의 노드가 첫 복제본이고, 그 아래 두 줄이 나머지다. 맨 아래를 지나면 맨 위로 돌아간다
# 음수는 절댓값이 클수록 작은 수다

cat > /srv/lab/replicas.txt <<'EOF'
dev-1195 10.0.0.22 10.0.0.51 10.0.0.34
dev-9704 10.0.0.22 10.0.0.51 10.0.0.34
dev-5977 10.0.0.15 10.0.0.38 10.0.0.35
dev-2468 10.0.0.34 10.0.0.15 10.0.0.38
dev-9293 10.0.0.15 10.0.0.38 10.0.0.35
dev-5314 10.0.0.15 10.0.0.38 10.0.0.35
EOF

# 실제 기본값은 노드마다 vnode 토큰 16개(num_tokens)라 범위가 잘게 섞이고, NetworkTopologyStrategy 는 랙·데이터센터가 겹치지 않게 고른다''',
    7: EX + '''# DN 인 노드 둘을 봐 둔다
grep '^DN' /srv/lab/status.txt

# 키마다 복제본 셋 가운데 죽은 노드를 빼고 몇 개가 남는지 센다
cat /srv/lab/endpoints.txt

# 남은 수가 요청의 일관성 수준(ONE 1, TWO·QUORUM 2, ALL 3) 이상이면 ok 다. 아래의 ok, fail 은 예시이니 내 파일로 다시 판단한다
cat /srv/lab/requests.txt

cat > /srv/lab/result.txt <<'EOF'
r1 ok
r2 ok
r3 fail
r4 fail
r5 ok
r6 ok
r7 fail
r8 ok
r9 ok
r10 ok
EOF

# 같은 키라도 복제본이 어느 노드냐에 따라 결과가 갈린다. 실패한 쓰기도 일부 복제본에는 남을 수 있어(롤백 없음) 재시도는 멱등하게 짠다''',
    8: EX + '''# 테이블마다 필요한 두 줄만 골라 본다
grep -E 'Keyspace|Table:|partition maximum|tombstones per slice' /srv/lab/tablestats.txt

# 가장 큰 파티션을 가진 테이블과 tombstone 평균이 가장 큰 테이블을 적는다

echo 'big=ks.audit tomb=ks.sessions' > /srv/lab/check.txt

# 파티션이 수백 MB 면 파티션 키에 시간 버킷을 넣어 쪼갠다. tombstone 이 많으면 지우는 패턴(큐처럼 쓰기)을 TTL·시간 단위 테이블로 바꾼다''',
})

if __name__ == '__main__':
    preview(b)
