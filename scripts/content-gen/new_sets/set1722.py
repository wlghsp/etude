import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, put, COMMON
# 세트 1722: NoSQL·시계열 단원 192(와이드 컬럼 모델링, Cassandra) 세 번째 세트. 객관식 3 + 빈칸 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md 단원 표 "퀴즈·출력 읽기", 2026-12-21 Jiho "보강작업 하자 진행"(단원당 4세트).
# Cassandra 는 JVM 이라 nosql 등급(1GiB)에 띄우지 않는다. 1697·1707 처럼 setup 의 python3 가 무작위 입력(로그·메타데이터)을 만들고 학습자가 규칙대로 계산한다.
# 1697(파티션 키·토큰 링·일관성 수준·tablestats), 1707(파티션 크기·LWW·기본 키 쿼리)과 겹치지 않게 운영 쪽을 다룬다:
#   툼스톤 경고·중단 로그 집계, TWCS 에서 통째로 지울 수 있는 만료 SSTable 과 그것을 막는 겹침, repair 간격과 gc_grace_seconds, 카운터 재시도 과다 집계.
# 규칙(문제 글에 적음):
#   tombstone_warn_threshold 1000, tombstone_failure_threshold 100000(cassandra.yaml 기본값).
#   완전 만료 SSTable: maxLocalDeletionTime < now - gc_grace. 만료되지 않은 다른 SSTable 중 minTimestamp <= 후보의 maxTimestamp 인 것이 있으면 막힌다
#   (CompactionController.getFullyExpiredSSTables 의 규칙을 "모든 SSTable 의 토큰 범위가 겹친다" 고 단순화. 실제 도구는 sstableexpiredblockers).
#   로그 줄 모양은 Cassandra 4 의 ReadCommand 경고·TombstoneOverwhelmingException 메시지를 줄여 따랐다(실제 Cassandra 로 재현하지 않음, 출력 읽기 연습용).

DOCS = [{"title": "Apache Cassandra 문서: Compaction", "url": "https://cassandra.apache.org/doc/latest/cassandra/managing/operating/compaction/index.html"},
        {"title": "Apache Cassandra 문서: Dynamo (복제·일관성·힌트)", "url": "https://cassandra.apache.org/doc/latest/cassandra/architecture/dynamo.html"},
        {"title": "Apache Cassandra 문서: Repair", "url": "https://cassandra.apache.org/doc/latest/cassandra/managing/operating/repair.html"}]


def setup(py):
    s = COMMON + put('/var/tmp/.s.py', py) + '\npython3 /var/tmp/.s.py\nrm -f /var/tmp/.s.py\n'
    return put('/var/tmp/.s.sh', s) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


SAME = '[ -s /var/tmp/{a} ] && [ "$(tr -d "\\r" < {f} 2>/dev/null | sed "s/[[:space:]]*$//" | grep .)" = "$(cat /var/tmp/{a})" ]'

b = SetBuilder(1722, '와이드 컬럼 3: 컴팩션 전략, 툼스톤 경고 로그, 통째로 지울 SSTable, repair 와 gc_grace',
               'Cassandra 같은 와이드 컬럼 DB 를 운영할 때 디스크와 지운 데이터를 다루는 규칙을 직접 계산합니다. 쓰기 모양에 맞는 컴팩션 전략을 고르고, '
               'system.log 의 툼스톤 경고를 테이블별로 모으고, 시간 창 컴팩션(TWCS)에서 만료된 SSTable 이 왜 안 지워지는지 찾고, repair 간격이 gc_grace_seconds 를 넘는 위험한 테이블을 가립니다.',
               'linux-nosql', 'NoSQL·시계열', 192, 76, '🗜️', DOCS, 1722)
b.use_case = 'Cassandra 계열 클러스터에서 디스크가 줄지 않거나 읽기가 툼스톤 때문에 느려질 때, 로그·메타데이터를 읽어 원인 테이블과 위험한 운영 습관을 찾을 수 있어요.'

b.choice('쓰기 모양에 맞는 컴팩션 전략',
         '센서 값이 시각순으로만 들어오고 고치지 않으며, 모든 행에 30일 TTL 이 걸린 테이블입니다. 조회는 대부분 최근 하루치입니다. 어울리는 컴팩션 전략은?',
         '같은 시간대에 쓴 데이터를 한 파일에 모아 두면, 만료될 때 무엇을 할 수 있을까요?',
         ['TimeWindowCompactionStrategy', 'LeveledCompactionStrategy', 'SizeTieredCompactionStrategy', '컴팩션을 끄고 TTL 에만 맡긴다'], 0,
         'TWCS 는 시간 창(예: 하루)마다 SSTable 을 하나로 모으고 창끼리는 섞지 않아, 창 전체가 만료되면 파일을 통째로 버립니다. 시계열·TTL 데이터에 맞습니다. '
         'LCS 는 갱신이 잦고 읽기가 많은 테이블에서 한 파티션이 적은 파일에 있게 하지만 쓰기 증폭이 큽니다. STCS 는 기본값으로 쓰기가 많은 일반 테이블에 무난하지만 만료 데이터와 새 데이터가 섞입니다. '
         '컴팩션을 끄면 툼스톤과 만료 셀이 디스크에서 사라지지 않습니다.')
b.choice('보조 인덱스로 이메일 찾기',
         '`users(user_id PRIMARY KEY, email, ...)` 에 `CREATE INDEX ON users (email)` 을 만들고 `WHERE email = ?` 로 로그인합니다. 사용자가 늘수록 느려지는 이유는?',
         'Cassandra 의 보조 인덱스는 어디에 저장될까요? 이메일 하나가 어느 노드에 있는지 알 수 있나요?',
         ['인덱스가 노드마다 자기 데이터만 담아 여러 노드에 물어야 한다', '보조 인덱스는 쓰기마다 모든 노드를 잠가 경합이 커진다', '인덱스가 클러스터 전체에 하나뿐이라 한 노드에 몰린다', '이메일은 문자열이라 인덱스 대신 ALLOW FILTERING 이 쓰인다'], 0,
         '보조 인덱스는 노드마다 로컬이라(자기가 가진 행만 색인), 파티션 키 없이 찾으면 코디네이터가 여러 노드(최악은 전부)에 물어야 합니다. 거의 유일한 값(이메일)일수록 낭비가 큽니다. '
         '그래서 `users_by_email(email PRIMARY KEY, user_id)` 같은 조회용 테이블을 따로 두고 함께 씁니다(쿼리마다 테이블). 보조 인덱스는 파티션 키와 함께 쓰거나 값 종류가 적당할 때만 씁니다.')
b.choice('카운터 갱신이 시간 초과됐을 때',
         '`UPDATE page_views SET n = n + 1 WHERE page = ?` (counter 열)가 시간 초과 오류를 냈습니다. 드라이버가 같은 요청을 자동으로 다시 보내면?',
         '시간 초과는 "실패" 가 아니라 "결과를 모름" 입니다. 카운터 더하기를 두 번 하면 어떻게 될까요?',
         ['이미 반영됐다면 두 번 더해져 값이 커진다', 'Cassandra 가 같은 요청을 알아보고 한 번만 더한다', '카운터는 마지막 쓰기 승리라 값이 덮여 문제없다', '재시도는 앞의 더하기를 취소한 뒤 다시 더한다'], 0,
         '카운터 더하기는 멱등하지 않습니다. 앞 요청이 일부 복제본에 이미 반영됐는데 응답만 늦었다면 재시도가 한 번 더 더합니다(요청 id 로 중복을 걸러 주지 않음). '
         '그래서 카운터 쓰기는 자동 재시도에서 빼고, 정확한 수가 필요하면 이벤트를 고유 키로 따로 저장해 세거나(멱등) 근삿값임을 받아들입니다.')
b.fill('하루 창 TWCS 와 30일 기본 TTL',
       '센서 테이블을 하루 단위 시간 창으로 컴팩션하고, 모든 행이 30일(2592000초) 뒤 만료되게 합니다. 빈칸을 채우세요.',
       '시간 창 컴팩션 클래스 이름과, 테이블 전체에 거는 기본 수명 옵션입니다.',
       "ALTER TABLE readings WITH compaction = {\n  'class': '{0}',\n  'compaction_window_unit': 'DAYS', 'compaction_window_size': 1\n} AND {1} = 2592000;",
       ['TimeWindowCompactionStrategy', 'default_time_to_live', 'LeveledCompactionStrategy', 'gc_grace_seconds', 'SizeTieredCompactionStrategy', 'ttl'], [0, 1],
       '`TimeWindowCompactionStrategy` 에 창 단위·크기를 주고, `default_time_to_live` 로 TTL 을 따로 주지 않은 쓰기에 30일 수명을 겁니다. 창 하나가 통째로 만료되면 그 SSTable 을 버립니다. '
       '`gc_grace_seconds` 는 툼스톤을 지우기 전 기다리는 시간이고, `ttl` 이라는 테이블 옵션은 없습니다(쓰기마다 `USING TTL`).')

# ---- 실습 1: 툼스톤 경고 로그 집계
PY1 = r'''
import random
tables = ['shop.cart_items', 'shop.queue_jobs', 'shop.sessions', 'iot.readings', 'iot.alerts', 'auth.tokens']
bad = random.sample(tables, 4)
lines = []
cnt = {}
t0 = 1798761600
for k in range(900):
    t = t0 + k * 7 + random.randint(0, 5)
    ts = '2027-01-01 %02d:%02d:%02d,%03d' % ((t - t0) // 3600, (t - t0) // 60 % 60, (t - t0) % 60, random.randint(0, 999))
    r = random.random()
    if r < 0.55:
        lines.append('INFO  [CompactionExecutor:%d] %s CompactionTask.java:241 - Compacted (%08x) 4 sstables to [...] to level=0.' % (random.randint(1, 4), ts, random.getrandbits(32)))
    elif r < 0.65:
        lines.append('INFO  [ScheduledTasks:1] %s StatusLogger.java:65 - Pool Name    Active   Pending' % ts)
    else:
        tb = random.choice(bad)
        ks, tn = tb.split('.')
        c = cnt.setdefault(tb, [0, 0])
        if random.random() < 0.15:
            n = random.randint(100001, 100500)
            lines.append("ERROR [ReadStage-%d] %s ReadCommand.java:536 - Scanned over %d tombstones during query 'SELECT * FROM %s WHERE id = %d LIMIT 5000' (last scanned row token was %d and partion key was (%d)); query aborted"
                         % (random.randint(1, 8), ts, n, tb, random.randint(1, 999), random.randint(-9 * 10**18, 9 * 10**18), random.randint(1, 999)))
            c[1] += 1
        else:
            n = random.randint(1001, 99999)
            lines.append('WARN  [ReadStage-%d] %s ReadCommand.java:597 - Read %d live rows and %d tombstone cells for query SELECT * FROM %s WHERE id = %d LIMIT 5000; token %d (see tombstone_warn_threshold)'
                         % (random.randint(1, 8), ts, random.randint(0, 50), n, tb, random.randint(1, 999), random.randint(-9 * 10**18, 9 * 10**18)))
            c[0] += 1
open('/srv/lab/system.log', 'w').write('\n'.join(lines) + '\n')
open('/var/tmp/.lab_ans', 'w').write('\n'.join('%s %d %d' % (tb, c[0], c[1]) for tb, c in sorted(cnt.items())))
'''
b.nt('system.log 에서 툼스톤 경고를 테이블별로 모으기',
     '`/srv/lab/system.log` 는 Cassandra 노드 하나의 system.log 하루치입니다(줄 모양은 실제 로그를 줄여 따랐습니다). 이 클러스터는 기본값 `tombstone_warn_threshold: 1000`, `tombstone_failure_threshold: 100000` 을 씁니다.\n'
     '- 툼스톤을 1,000개 넘게 읽은 쿼리는 `WARN ... Read N live rows and M tombstone cells for query SELECT ... FROM 키스페이스.테이블 ...` 줄을 남깁니다.\n'
     '- 100,000개를 넘으면 쿼리가 중단되고 `ERROR ... Scanned over N tombstones during query \'SELECT ... FROM 키스페이스.테이블 ...\' ... query aborted` 줄을 남깁니다.\n\n'
     '`/srv/lab/tomb.txt` 에 경고나 중단이 한 번이라도 있었던 테이블마다 `키스페이스.테이블 경고수 중단수` 를 테이블 이름 순서로 적으세요.',
     "`grep` 으로 두 종류 줄을 따로 뽑고, `FROM` 다음 낱말이 테이블 이름입니다(`sed -E 's/.* FROM ([a-z_.]+) .*/\\1/'`). 뽑은 이름을 `sort | uniq -c` 로 세면 됩니다.",
     "awk '/tombstone cells for query/ {for (i = 1; i < NF; i++) if ($i == \"FROM\") w[$(i+1)]++}\n"
     "     /tombstones during query/ && /query aborted/ {for (i = 1; i < NF; i++) if ($i == \"FROM\") e[$(i+1)]++}\n"
     "     END {for (t in w) s[t] = 1; for (t in e) s[t] = 1; for (t in s) print t, w[t] + 0, e[t] + 0}' /srv/lab/system.log | sort > /srv/lab/tomb.txt\n"
     'cat /srv/lab/tomb.txt\n\n'
     '# 경고가 많은 테이블은 큐처럼 넣고 지우는 패턴이거나 넓은 범위 삭제를 쓰는 곳이다. 한도를 올리기보다 데이터 모델(TTL·시간 단위 테이블)을 고친다',
     setup(PY1),
     [chk('테이블별 경고·중단 수가 맞다', SAME.format(a='.lab_ans', f='/srv/lab/tomb.txt'))])

# ---- 실습 2: 통째로 지울 수 있는 SSTable
PY2 = r'''
import random
while True:
    now = 1800000000 + random.randint(0, 10**6)
    gc = 3 * 86400
    rows = []
    day = 86400
    for k in range(12):
        mn = now - (14 - k) * day + random.randint(0, 3600)
        mx = mn + day - random.randint(3600, 7200)
        ldt = mx + 7 * day                            # TTL 7일
        rows.append(['nb-%d' % (k + 1), mn, mx, ldt])
    # 읽기 복구·힌트로 옛 시각의 셀이 섞인 최근 SSTable 하나
    j = random.randint(9, 11)
    rows[j][1] = now - random.randint(12, 13) * day + random.randint(0, 3600)
    cand = [r for r in rows if r[3] < now - gc]
    rest = [r for r in rows if r[3] >= now - gc]
    mmin = min(r[1] for r in rest)
    drop = [r[0] for r in cand if r[2] < mmin]
    blocked = [r[0] for r in cand if r[2] >= mmin]
    if drop and blocked:
        break
random.shuffle(rows)
hdr = '# now=%d gc_grace_seconds=%d (시각은 모두 유닉스 초)\n# sstable  min_timestamp  max_timestamp  max_local_deletion_time\n' % (now, gc)
open('/srv/lab/sstables.txt', 'w').write(hdr + ''.join('%s %d %d %d\n' % tuple(r) for r in rows))
key = lambda n: int(n.split('-')[1])
open('/var/tmp/.lab_ans', 'w').write('\n'.join(['drop ' + n for n in sorted(drop, key=key)] + ['blocked ' + n for n in sorted(blocked, key=key)]))
'''
b.nt('만료됐는데 지워지지 않는 SSTable 찾기',
     '시간 창 컴팩션(TWCS)과 TTL 7일을 쓰는 테이블의 SSTable 12개 정보가 `/srv/lab/sstables.txt` 에 있습니다(`sstablemetadata` 에서 뽑은 값, 설명을 쉽게 하려고 모두 초 단위). 디스크가 기대만큼 줄지 않습니다.\n\n'
     'Cassandra 가 SSTable 을 통째로 버리는 규칙(모든 SSTable 의 토큰 범위가 겹친다고 봅니다):\n'
     '1. **만료 후보**: `max_local_deletion_time < now − gc_grace_seconds` 인 SSTable(안의 모든 셀이 만료되고 gc_grace 도 지남).\n'
     '2. 후보가 아닌 SSTable 들의 `min_timestamp` 중 가장 작은 값보다 후보의 `max_timestamp` 가 **작으면** 버린다. 아니면 그 오래된 셀이 후보의 툼스톤에 가려져야 할 수 있어 **막힌다**.\n\n'
     '`/srv/lab/expired.txt` 에 버릴 수 있는 것은 `drop 이름`, 후보인데 막힌 것은 `blocked 이름` 으로 적으세요. drop 줄을 먼저, 각각 이름의 번호 순서로.',
     '첫 줄의 now 에서 gc_grace_seconds 를 빼 기준 시각을 구하고, `sort -k4,4n` 으로 마지막 열 순서로 줄 세우면 기준보다 작은 위쪽 줄이 후보입니다. 나머지 줄에서 가장 작은 min_timestamp 를 찾아 후보의 max_timestamp 와 견주세요.',
     "NOW=$(sed -n 's/.*now=\\([0-9]*\\).*/\\1/p' /srv/lab/sstables.txt); GC=$(sed -n 's/.*gc_grace_seconds=\\([0-9]*\\).*/\\1/p' /srv/lab/sstables.txt)\n"
     "MIN=$(awk -v c=$((NOW - GC)) '!/^#/ && $4 >= c {print $2}' /srv/lab/sstables.txt | sort -n | head -1)\n"
     "awk -v c=$((NOW - GC)) -v m=$MIN '!/^#/ && $4 < c {print ($3 < m ? \"drop\" : \"blocked\"), $1}' /srv/lab/sstables.txt | sort -k1,1r -t' ' > /tmp/x\n"
     "{ grep '^drop' /tmp/x | sort -t- -k2,2n; grep '^blocked' /tmp/x | sort -t- -k2,2n; } > /srv/lab/expired.txt\ncat /srv/lab/expired.txt\n\n"
     '# 실제 클러스터에서는 sstableexpiredblockers 키스페이스 테이블 이 막는 SSTable 을 알려 준다. 옛 시각 셀이 최근 파일에 섞이는 원인은 읽기 복구·힌트·USING TIMESTAMP 쓰기다',
     setup(PY2),
     [chk('버릴 것과 막힌 것을 맞게 가렸다', SAME.format(a='.lab_ans', f='/srv/lab/expired.txt'))])

# ---- 실습 3: repair 간격과 gc_grace
PY3 = r'''
import random
day = 86400
now = 1800000000 + random.randint(0, 10**6)
names = ['shop.orders', 'shop.carts', 'iot.readings', 'iot.devices', 'auth.tokens', 'auth.users', 'log.events']
random.shuffle(names)
# 역할: 안전 2~3개, 위험 2~3개(경계에 가까운 위험 하나, failed 줄 때문에만 위험한 하나는 늘 넣는다)
roles = ['safe'] * random.randint(2, 3) + ['edge', 'failgap'] + ['stale'] * random.randint(0, 1)
random.shuffle(roles)
tables = names[:len(roles)]

def chain(g, n, big=None):
    # now 에서 거꾸로 completed 시각을 만든다. 보통 간격은 g/2 이하, big 이 있으면 그 간격 하나를 중간에 끼운다
    t = now - random.randint(g // 10, g // 2); ts = [t]
    pos = random.randint(1, n - 2) if big else -1
    for i in range(1, n):
        t -= big if i == pos else random.randint(g // 4, g // 2)
        ts.append(t)
    return sorted(ts), (ts[pos] + ts[pos - 1]) // 2 if big else None

while True:
    gc = {}; logs = []; risky = []; ok = True
    for t, r in zip(tables, roles):
        g = random.choice([2, 3, 5, 10]) * day; gc[t] = g; n = random.randint(4, 8)
        mid = None
        if r == 'safe':
            ts, _ = chain(g, n)
        elif r == 'edge':      # 간격 하나가 gc_grace 를 1분~1시간만 넘는다
            ts, _ = chain(g, n, g + random.randint(60, 3600)); risky.append(t)
        elif r == 'failgap':   # completed 사이가 gc_grace 의 1.2~1.8배인데 그 사이에 failed 가 하나 있다
            ts, mid = chain(g, n, random.randint(g * 6 // 5, g * 9 // 5)); risky.append(t)
        else:                  # 마지막 성공이 오래됐다
            ts, _ = chain(g, n); d = random.randint(g, 2 * g); ts = [x - d for x in ts]; risky.append(t)
        if ts[0] < now - 59 * day:
            ok = False; break
        logs += [(x, t, 'completed') for x in ts]
        if mid:
            logs.append((mid, t, 'failed'))
        for _ in range(random.randint(0, 2)):   # 판정과 상관없는 실패 줄
            logs.append((random.randint(ts[0], now - 3600), t, 'failed'))
    if ok:
        break
logs.sort()
open('/srv/lab/repairs.log', 'w').write('# now=%d\n' % now + ''.join('%d repair %s %s\n' % l for l in logs))
open('/srv/lab/gc_grace.txt', 'w').write(''.join('%s %d\n' % (t, gc[t]) for t in sorted(tables)))
open('/var/tmp/.lab_ans', 'w').write('\n'.join(sorted(risky)))
'''
b.nt('repair 간격이 gc_grace_seconds 를 넘는 테이블',
     '지운 데이터가 되살아나지 않으려면 테이블마다 **gc_grace_seconds 안에 한 번은** repair 가 끝나야 합니다(툼스톤이 지워지기 전에 모든 복제본에 퍼져야 함).\n'
     '- `/srv/lab/gc_grace.txt`: `키스페이스.테이블 gc_grace_seconds`\n'
     '- `/srv/lab/repairs.log`: 지난 60일 repair 기록 `유닉스초 repair 테이블 completed|failed`, 첫 줄에 지금 시각(`# now=`)\n\n'
     '성공한(completed) repair 사이의 간격과, 마지막 성공부터 지금까지의 간격 중 **하나라도** 그 테이블의 gc_grace_seconds 보다 길면 위험합니다(failed 는 repair 가 없었던 것으로 봅니다). '
     '위험한 테이블을 이름순으로 한 줄씩 `/srv/lab/risky.txt` 에 적으세요.',
     '`grep completed` 로 성공한 것만 고르고 `sort -k3,3 -k1,1n` 으로 테이블·시각 순으로 줄 세운 뒤, 앞뒤 시각의 차이를 테이블의 gc_grace_seconds 와 견주세요. 마지막 성공은 now 와 견줍니다.',
     "NOW=$(sed -n 's/^# now=//p' /srv/lab/repairs.log)\n"
     "awk -v now=$NOW 'NR == FNR {gc[$1] = $2; next}\n"
     "  $4 == \"completed\" {if ($3 in last && $1 - last[$3] > mx[$3]) mx[$3] = $1 - last[$3]; last[$3] = $1}\n"
     "  END {for (t in gc) {g = (t in last) ? now - last[t] : now; if (g > mx[t]) mx[t] = g; if (mx[t] > gc[t]) print t}}' /srv/lab/gc_grace.txt /srv/lab/repairs.log | sort > /srv/lab/risky.txt\n"
     'cat /srv/lab/risky.txt\n\n'
     '# 위험한 테이블은 repair 주기를 gc_grace 보다 짧게 하거나(Reaper 같은 도구로 자동화), gc_grace 를 늘린다(툼스톤이 더 오래 남는 대가)',
     setup(PY3),
     [chk('위험한 테이블을 모두 찾았다', SAME.format(a='.lab_ans', f='/srv/lab/risky.txt'))])

# ---- 실습 4: 카운터 재시도로 부풀려진 값
PY4 = r'''
import random
keys = ['/home', '/cart', '/search', '/item', '/help', '/login', '/pay', '/faq']
client = []; server = []
want = {k: 0 for k in keys}; got = {k: 0 for k in keys}
for i in range(1, 401):
    k = random.choice(keys); d = random.randint(1, 5)
    want[k] += d
    r = random.random()
    if r < 0.12:      # 시간 초과: 실제로는 반영됨, 재시도도 반영됨
        client.append('req=%d key=%s delta=%d result=timeout' % (i, k, d)); server.append('applied req=%d key=%s delta=%d' % (i, k, d))
        client.append('req=%d key=%s delta=%d result=ok retry=1' % (i, k, d)); server.append('applied req=%d key=%s delta=%d' % (i, k, d))
        got[k] += 2 * d
    elif r < 0.18:    # 시간 초과: 반영 안 됨, 재시도만 반영
        client.append('req=%d key=%s delta=%d result=timeout' % (i, k, d))
        client.append('req=%d key=%s delta=%d result=ok retry=1' % (i, k, d)); server.append('applied req=%d key=%s delta=%d' % (i, k, d))
        got[k] += d
    else:
        client.append('req=%d key=%s delta=%d result=ok' % (i, k, d)); server.append('applied req=%d key=%s delta=%d' % (i, k, d))
        got[k] += d
open('/srv/lab/client.log', 'w').write('\n'.join(client) + '\n')
open('/srv/lab/applied.log', 'w').write('\n'.join(server) + '\n')
open('/var/tmp/.lab_ans', 'w').write('\n'.join('%s %d' % (k, got[k] - want[k]) for k in sorted(keys) if got[k] != want[k]))
'''
b.nt('재시도로 부풀려진 카운터 찾기',
     '페이지 조회수를 Cassandra 카운터 열로 셉니다(`UPDATE page_views SET n = n + delta WHERE page = ?`). 드라이버가 시간 초과 때 자동으로 다시 보내도록 설정돼 있었습니다.\n'
     '- `/srv/lab/client.log`: 앱이 보낸 요청과 결과(`req=번호 key=페이지 delta=더한값 result=ok|timeout [retry=1]`). 같은 req 번호는 같은 요청입니다.\n'
     '- `/srv/lab/applied.log`: 서버에 실제로 반영된 더하기(`applied req=번호 key=페이지 delta=더한값`)\n\n'
     '페이지마다 "앱이 의도한 값"(요청 번호마다 delta 한 번)과 "실제 카운터 값"(applied 를 모두 더함)을 비교해, **다른 페이지만** `/srv/lab/diff.txt` 에 `페이지 실제−의도` 로 페이지 이름순으로 적으세요.',
     "의도한 값은 client.log 에서 `retry` 줄을 빼고(`grep -v retry`) 더하면 요청마다 한 번씩입니다. 실제 값은 applied.log 를 그대로 더합니다. `-F'[ =]'` 로 나누면 필드를 꺼내기 쉽습니다.",
     "awk -F'[ =]' 'NR == FNR {if (!seen[$2]++) want[$4] += $6; next} {got[$5] += $7}\n"
     "  END {for (k in got) if (got[k] != want[k]) print k, got[k] - want[k]}' /srv/lab/client.log /srv/lab/applied.log | sort > /srv/lab/diff.txt\n"
     'cat /srv/lab/diff.txt\n\n'
     '# 카운터 더하기는 멱등하지 않아 "결과를 모르는" 시간 초과 뒤 재시도가 두 번 더한다. 카운터는 재시도 정책에서 빼거나, 정확해야 하면 이벤트를 고유 키로 저장해 센다',
     setup(PY4),
     [chk('부풀려진 페이지와 차이가 맞다', SAME.format(a='.lab_ans', f='/srv/lab/diff.txt'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: EX + '''# 경고(WARN)를 테이블별로 센다. FROM 뒤에 테이블 이름이 있다
grep 'tombstone cells for query' /srv/lab/system.log | grep -o 'FROM [a-z_.]*' | sort | uniq -c

# 중단(ERROR)도 같은 방법으로 센다
grep 'query aborted' /srv/lab/system.log | grep -o 'FROM [a-z_.]*' | sort | uniq -c

# 두 결과를 테이블 이름 순서로 합쳐 적는다. 한쪽에 없으면 0 이다

cat > /srv/lab/tomb.txt <<'EOF'
auth.tokens 68 13
iot.alerts 62 13
shop.queue_jobs 67 7
shop.sessions 64 17
EOF

# 경고가 많은 테이블은 큐처럼 넣고 지우는 패턴이거나 넓은 범위 삭제를 쓰는 곳이다. 한도를 올리기보다 데이터 모델(TTL·시간 단위 테이블)을 고친다''',
    6: EX + '''head -2 /srv/lab/sstables.txt

# now - gc_grace_seconds 를 구한다
echo $((1800283602 - 259200))

# 마지막 열로 줄 세운다. 마지막 열이 1800024402 보다 작은 위쪽 줄이 만료 후보다
sort -k4,4n /srv/lab/sstables.txt

# 후보가 아닌 아래쪽 줄에서 둘째 열(min_timestamp)이 가장 작은 값은 1799161747 이다
# 후보의 셋째 열(max_timestamp)이 그보다 작으면 drop, 아니면 blocked 다. drop 줄을 먼저, 각각 번호 순서로 적는다
cat > /srv/lab/expired.txt <<'EOF'
drop nb-1
blocked nb-2
blocked nb-3
blocked nb-4
EOF

# 실제 클러스터에서는 sstableexpiredblockers 키스페이스 테이블 이 막는 SSTable 을 알려 준다. 옛 시각 셀이 최근 파일에 섞이는 원인은 읽기 복구·힌트·USING TIMESTAMP 쓰기다''',
    7: EX + '''cat /srv/lab/gc_grace.txt
head -1 /srv/lab/repairs.log

# 성공한 것만 테이블별로 모으고, 바로 앞 줄과의 간격(초)을 옆에 찍는다
grep completed /srv/lab/repairs.log | sort -k3,3 -k1,1n | awk '{print $3, $1, $1 - prev; prev = $1}'

# 테이블마다 간격이 gc_grace_seconds 보다 긴 줄이 있는지 본다(테이블이 바뀌는 첫 줄의 간격은 뜻이 없다)
# 마지막 성공부터 지금(now)까지도 뺄셈으로 견준다

cat > /srv/lab/risky.txt <<'EOF'
auth.users
shop.carts
EOF

# 위험한 테이블은 repair 주기를 gc_grace 보다 짧게 하거나(Reaper 같은 도구로 자동화), gc_grace 를 늘린다(툼스톤이 더 오래 남는 대가)''',
    8: EX + '''# 앱이 의도한 값: 다시 보낸 줄(retry)을 빼고 페이지마다 delta 를 더한다
grep -v retry /srv/lab/client.log | awk -F'[ =]' '{n[$4] += $6} END {for (k in n) print k, n[k]}' | sort

# 실제 값: 서버에 반영된 delta 를 모두 더한다
awk -F'[ =]' '{n[$5] += $7} END {for (k in n) print k, n[k]}' /srv/lab/applied.log | sort

# 두 값이 다른 페이지만 "페이지 차이" 로 적는다

cat > /srv/lab/diff.txt <<'EOF'
/cart 12
/faq 23
/help 7
/home 16
/item 13
/login 15
/pay 17
/search 15
EOF

# 카운터 더하기는 멱등하지 않아 "결과를 모르는" 시간 초과 뒤 재시도가 두 번 더한다. 카운터는 재시도 정책에서 빼거나, 정확해야 하면 이벤트를 고유 키로 저장해 센다''',
})

if __name__ == '__main__':
    preview(b)
