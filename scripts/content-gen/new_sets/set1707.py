import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, put, COMMON
# 세트 1707: NoSQL·시계열 단원 192(와이드 컬럼 모델링, Cassandra) 두 번째 세트. 객관식 3 + 빈칸 1 + 실습 3.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md 단원 표 "퀴즈·출력 읽기", 2026-12-17 Jiho "계속 진행"(단원마다 두 번째 세트).
# Cassandra 는 JVM 이라 nosql 등급(1GiB)에 띄우지 않는다. 1697 처럼 setup 의 python3 가 무작위 입력을 만들고 학습자가 규칙대로 계산한다.
# 1697 은 토큰 링·일관성 수준·tablestats 였다. 여기서는 시간 버킷으로 파티션 크기 맞추기, 셀 단위 마지막 쓰기 승리(LWW)와 tombstone, 기본 키 규칙으로 쿼리 가능 여부 가리기.
# LWW 규칙(Cassandra): 셀마다 쓰기 시각이 큰 것이 이긴다. 시각이 같으면 삭제가 이기고, 둘 다 값이면 값의 바이트가 큰 쪽이 이긴다.

DOCS = [{"title": "Apache Cassandra 문서: Data Modeling - Partition size", "url": "https://cassandra.apache.org/doc/latest/cassandra/developing/data-modeling/data-modeling_refining.html"},
        {"title": "Apache Cassandra 문서: Dynamo (Data Versioning)", "url": "https://cassandra.apache.org/doc/latest/cassandra/architecture/dynamo.html"},
        {"title": "Apache Cassandra 문서: SELECT (WHERE 절 제약)", "url": "https://cassandra.apache.org/doc/latest/cassandra/developing/cql/dml.html"}]


def setup(py):
    s = COMMON + put('/var/tmp/.s.py', py) + '\npython3 /var/tmp/.s.py\nrm -f /var/tmp/.s.py\n'
    return put('/var/tmp/.s.sh', s) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


SAME = '[ -s /var/tmp/{a} ] && [ "$(tr -d "\\r" < {f} | sed "s/[[:space:]]*$//" | grep .)" = "$(cat /var/tmp/{a})" ]'

b = SetBuilder(1707, '와이드 컬럼 2: 파티션 크기 맞추기, 마지막 쓰기 승리, 기본 키로 쿼리 가리기',
               'Cassandra 같은 와이드 컬럼 DB 에서 설계를 좌우하는 규칙 세 가지를 직접 계산합니다. 시간 버킷을 파티션 키에 넣어 파티션 크기를 맞추고, '
               '여러 노드에 엇갈려 들어온 쓰기와 삭제가 셀마다 어떻게 합쳐지는지(마지막 쓰기 승리) 따져 보고, 기본 키 모양으로 어떤 WHERE 절이 그냥 돌고 어떤 것이 막히는지 가립니다.',
               'linux-nosql', 'NoSQL·시계열', 192, 75, '🧾', DOCS, 1707)
b.use_case = '센서·로그 테이블의 파티션 키를 숫자로 정하고, "왜 지운 값이 다시 살아났지" 를 설명하고, 쿼리를 보고 테이블이 맞는지 판단할 수 있어요.'

b.choice('시계를 맞춰야 하는 이유',
         'Cassandra 는 같은 셀에 두 쓰기가 오면 쓰기 시각(timestamp)이 큰 쪽을 남깁니다. 앱 서버 한 대의 시계가 5분 늦으면?',
         '시각을 누가 붙이는지 생각해 보세요(보통 클라이언트·코디네이터).',
         ['나중에 쓴 값이 옛 값에 져서 사라진다', '그 서버의 쓰기만 거부되고 오류가 난다', '노드들이 다수결로 값을 골라 문제없다', '읽을 때 가장 최근에 받은 값을 돌려준다'], 0,
         '마지막 쓰기 승리는 "도착 순서" 가 아니라 붙은 시각으로 고릅니다. 시계가 늦은 서버가 나중에 쓴 값은 시각이 작아 앞선 값에 집니다. 그래서 모든 서버의 NTP 를 맞추고, '
         '같은 셀을 여러 곳에서 고치는 설계를 피하거나 경량 트랜잭션(IF 조건, Paxos)을 씁니다.')
b.choice('삭제한 값이 되살아나는 때',
         '노드 하나가 꺼진 사이 데이터를 지웠고, 그 노드는 `gc_grace_seconds`(기본 10일)가 지난 뒤 다시 켜졌습니다. 그사이 repair 는 한 번도 안 돌았습니다. 무슨 일이 생길 수 있나?',
         'tombstone(삭제 표시)은 gc_grace 가 지나면 컴팩션 때 사라집니다.',
         ['지운 데이터가 그 노드에서 다시 퍼져 되살아난다', '그 노드가 켜질 때 자동으로 삭제를 따라 한다', '삭제는 시각이 커서 그 노드의 값을 늘 이긴다', '그 노드는 gc_grace 가 지나 클러스터에서 빠진다'], 0,
         '다른 노드의 tombstone 이 이미 지워졌으므로 꺼져 있던 노드의 옛 값을 이길 표시가 없습니다. 읽기 복구나 repair 가 그 값을 다른 노드로 퍼뜨려 "좀비" 데이터가 됩니다. '
         '그래서 gc_grace_seconds 안에 repair 를 꼭 돌리고, 그보다 오래 꺼진 노드는 데이터를 비우고 다시 붙입니다.')
b.choice('아이디 중복 가입 막기',
         '`users_by_name(name PRIMARY KEY, id)` 에 두 사람이 거의 동시에 같은 아이디로 가입합니다. 둘 다 그냥 INSERT 하면 어떻게 되고, 막으려면?',
         'Cassandra 의 INSERT 는 "있으면 덮어쓰기(upsert)" 입니다.',
         ['나중 시각이 덮어써 둘 다 성공하므로 IF NOT EXISTS 를 쓴다', '두 번째 INSERT 가 기본 키 중복 오류로 실패하므로 그대로 둔다', '두 행이 모두 남아 같은 이름이 둘이 되므로 배치로 묶는다', 'ALLOW FILTERING 을 붙이면 쓰기 전에 중복을 찾아 막는다'], 0,
         'Cassandra 는 쓰기 전에 읽지 않아서 같은 기본 키 INSERT 는 마지막 쓰기 승리로 조용히 덮어씁니다. `INSERT ... IF NOT EXISTS`(경량 트랜잭션)는 Paxos 로 노드끼리 합의해 한 명만 [applied] true 를 받습니다. '
         '대신 왕복이 여러 번이라 느리므로 가입처럼 꼭 필요한 곳에만 씁니다.')
b.fill('한 번만 만들고 하루 뒤 사라지는 행',
       '인증 코드 행을 "없을 때만" 넣고, 하루(86400초) 뒤 저절로 지워지게 합니다. 빈칸을 채우세요.',
       '경량 트랜잭션 조건과, 쓰기마다 주는 수명 옵션입니다.',
       "INSERT INTO otp (phone, code) VALUES ('010-1234', '482913')\n{0} USING {1} 86400;",
       ['IF NOT EXISTS', 'TTL', 'ON CONFLICT', 'EXPIRE', 'UNIQUE', 'TIMESTAMP'], [0, 1],
       '`IF NOT EXISTS` 는 그 기본 키가 없을 때만 넣고, `USING TTL 초` 는 그 쓰기의 셀들에 수명을 줍니다. 만료된 셀은 tombstone 이 되었다가 gc_grace 뒤 컴팩션으로 사라집니다. '
       '`USING TIMESTAMP` 는 쓰기 시각을 직접 정하는 옵션이고, `ON CONFLICT` 는 PostgreSQL 문법입니다.')

# ---- 실습 1: 파티션 크기 맞추기
PY1 = r'''
import random
LIMIT = 100 * 1024 * 1024
spans = [('hour', 3600), ('day', 86400), ('week', 7 * 86400), ('month', 30 * 86400)]
while True:
    sensors = []
    for i in range(8):
        rate = round(random.choice([0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50]) * random.uniform(0.8, 1.2), 3)
        size = random.randint(40, 400)
        sensors.append(('s%02d' % i, rate, size))
    ok = [n for n, sec in spans if max(r * s * sec for _, r, s in sensors) <= LIMIT]
    if ok and ok[-1] != 'month' and ok[-1] != 'hour' or (ok and random.random() < 0.15):
        break
best = ok[-1]; sec = dict(spans)[best]
mx = max(r * s * sec for _, r, s in sensors)
open('/srv/lab/sensors.txt', 'w').write('# sensor rows_per_sec avg_row_bytes\n' + ''.join('%s %s %d\n' % x for x in sensors))
open('/var/tmp/.lab_ans', 'w').write('%s\n%d' % (best, mx // (1024 * 1024)))
'''
b.nt('파티션이 100MB 를 넘지 않는 가장 큰 시간 버킷',
     '센서 값 테이블을 `PRIMARY KEY ((sensor_id, bucket), ts)` 로 만들려고 합니다. `/srv/lab/sensors.txt` 에 센서마다 `초당 행 수` 와 `행 평균 바이트` 가 있습니다.\n\n'
     '버킷 후보는 `hour`(3600초), `day`(86400초), `week`(7일), `month`(30일)입니다. 파티션 크기 = 초당 행 수 × 행 바이트 × 버킷 초 로 보고, '
     '**모든 센서**의 파티션이 100MB(100 × 1024 × 1024 바이트) 이하가 되는 **가장 큰 버킷**을 고르세요.\n\n'
     '`/srv/lab/bucket.txt` 에 두 줄로 적으세요.\n```\n버킷이름\n그 버킷에서 가장 큰 파티션 크기(MB, 소수 버림)\n```',
     '센서마다 `rate × bytes × 초` 를 계산해 가장 큰 값이 한도 이하인지 버킷마다 보면 됩니다. awk 나 python3 로 계산하세요. MB 는 1024 × 1024 바이트입니다.',
     "python3 - <<'EOF' > /srv/lab/bucket.txt\nL = 100 * 1024 * 1024\nrows = [l.split() for l in open('/srv/lab/sensors.txt') if not l.startswith('#')]\n"
     "best = None\nfor name, sec in [('hour', 3600), ('day', 86400), ('week', 604800), ('month', 2592000)]:\n"
     "    mx = max(float(r) * int(s) * sec for _, r, s in rows)\n    if mx <= L: best = (name, mx)\n"
     "print(best[0]); print(int(best[1] // (1024 * 1024)))\nEOF\ncat /srv/lab/bucket.txt\n\n"
     '# 가장 바쁜 센서가 버킷을 정한다. 센서마다 속도 차이가 크면 바쁜 센서만 작은 버킷을 쓰게(버킷 크기를 키로 저장) 하기도 한다',
     setup(PY1),
     [chk('버킷과 가장 큰 파티션 크기가 맞다', SAME.format(a='.lab_ans', f='/srv/lab/bucket.txt'))])

# ---- 실습 2: 마지막 쓰기 승리
PY2 = r'''
import random
keys = ['u1', 'u2', 'u3', 'u4']
cols = ['email', 'plan', 'city']
vals = {'email': ['a@x.io', 'b@x.io', 'c@x.io', 'z@x.io'], 'plan': ['free', 'pro', 'team'], 'city': ['seoul', 'busan', 'jeju', 'daegu']}
nodes = ['n1', 'n2', 'n3']
while True:
    ops = []
    base = 1765000000000000
    for _ in range(36):
        k = random.choice(keys); c = random.choice(cols)
        ts = base + random.randint(0, 40) * 1000
        if random.random() < 0.2: ops.append((ts, random.choice(nodes), 'DELETE', k, c, '-'))
        else: ops.append((ts, random.choice(nodes), 'SET', k, c, random.choice(vals[c])))
    # 같은 셀·같은 시각 충돌을 몇 개 일부러 넣는다
    for _ in range(3):
        t = random.choice(ops)
        if t[2] == 'SET': ops.append((t[0], random.choice(nodes), 'SET', t[3], t[4], random.choice(vals[t[4]])))
    t = random.choice([o for o in ops if o[2] == 'SET'])
    ops.append((t[0], random.choice(nodes), 'DELETE', t[3], t[4], '-'))
    random.shuffle(ops)
    final = {}
    for k in keys:
        for c in cols:
            cell = [o for o in ops if o[3] == k and o[4] == c]
            if not cell: continue
            top = max(o[0] for o in cell)
            win = [o for o in cell if o[0] == top]
            if any(o[2] == 'DELETE' for o in win): continue
            final[(k, c)] = max(o[5].encode() for o in win).decode()
    tie_set = sum(1 for k in keys for c in cols if len({o[5] for o in ops if o[3] == k and o[4] == c and o[2] == 'SET' and o[0] == max([p[0] for p in ops if p[3] == k and p[4] == c] or [0])}) > 1)
    if len(final) >= 5 and tie_set >= 1: break
open('/srv/lab/writes.txt', 'w').write('# timestamp_us node op key column value\n' + ''.join('%d %s %s %s %s %s\n' % o for o in ops))
out = []
for k in keys:
    parts = ['%s=%s' % (c, final[(k, c)]) for c in cols if (k, c) in final]
    if parts: out.append(k + ' ' + ' '.join(parts))
open('/var/tmp/.lab_ans', 'w').write('\n'.join(out))
'''
b.nt('엇갈려 들어온 쓰기와 삭제 합치기',
     '`/srv/lab/writes.txt` 는 여러 노드가 받은 쓰기와 삭제를 도착 순서대로 모은 것입니다(`시각(마이크로초) 노드 SET|DELETE 키 열 값`). Cassandra 의 규칙으로 최종 값을 구하세요.\n'
     '- 셀(키 + 열)마다 따로 정한다. **시각이 가장 큰 것**이 이긴다(도착 순서·노드와 상관없음).\n- 가장 큰 시각에 DELETE 가 하나라도 있으면 그 셀은 지워진 것이다.\n'
     '- 가장 큰 시각에 SET 만 여럿이면 값의 바이트가 큰(사전순으로 뒤인) 값이 이긴다.\n\n'
     '`/srv/lab/final.txt` 에 키 순서대로 `키 열=값 열=값 ...` 을 적으세요. 열은 `email plan city` 순서로, 살아 있는 셀만 씁니다. 살아 있는 셀이 없는 키는 적지 않습니다.\n\n예)\n```\nu1 email=b@x.io city=jeju\nu3 plan=pro\n```',
     '`sort -k4,4 -k5,5 -k1,1n` 으로 키·열·시각 순으로 줄 세우면 셀(키와 열)마다 마지막 줄이 이긴 쓰기입니다. 마지막 시각이 같은 줄이 여럿이면 위의 규칙으로 가리세요.',
     "python3 - <<'EOF' > /srv/lab/final.txt\nops = [l.split() for l in open('/srv/lab/writes.txt') if not l.startswith('#')]\nbest = {}\n"
     "for ts, node, op, k, c, v in ops:\n    key = (int(ts), op == 'DELETE', v.encode())   # 시각 > 삭제 > 값 바이트\n"
     "    if (k, c) not in best or key > best[(k, c)]: best[(k, c)] = key\n"
     "for k in sorted({o[3] for o in ops}):\n    parts = ['%s=%s' % (c, best[(k, c)][2].decode()) for c in ('email', 'plan', 'city') if (k, c) in best and not best[(k, c)][1]]\n"
     "    if parts: print(k, ' '.join(parts))\nEOF\ncat /srv/lab/final.txt\n\n"
     '# 행 전체가 아니라 셀(열) 단위로 겨룬다. 그래서 두 서버가 같은 행의 다른 열을 동시에 고쳐도 둘 다 남는다. 대신 "읽고 고쳐 쓰기" 는 보호되지 않는다',
     setup(PY2),
     [chk('셀마다 최종 값이 맞다', SAME.format(a='.lab_ans', f='/srv/lab/final.txt').replace('sed "s/[[:space:]]*$//"', 'sed "s/[[:space:]]*$//; s/  */ /g"'))])

# ---- 실습 3: 기본 키 규칙으로 쿼리 가리기
PY3 = r'''
import random
# 테이블: PRIMARY KEY ((tenant, day), service, ts, req_id), 그 밖의 열: status, latency
PK = ['tenant', 'day']; CK = ['service', 'ts', 'req_id']; OTHER = ['status', 'latency']
alt = {'tenant': "'globex'", 'day': "'2026-12-02'", 'service': "'web'", 'ts': "'2026-12-01 11:00'", 'req_id': "'r2'", 'status': '503', 'latency': '400'}
vals = {'tenant': "'acme'", 'day': "'2026-12-01'", 'service': "'api'", 'ts': "'2026-12-01 10:00'", 'req_id': "'r1'", 'status': '500', 'latency': '300'}
def judge(conds):
    cols = {c: op for c, op in conds}
    if any(c in OTHER for c in cols): return 'filter'
    if not all(c in cols and cols[c] in ('=', 'IN') for c in PK): return 'filter'
    ck = [c for c in CK if c in cols]
    if ck != CK[:len(ck)]: return 'filter'
    for c in ck[:-1]:
        if cols[c] not in ('=', 'IN'): return 'filter'
    return 'ok'
def render(conds):
    out = []
    for c, op in conds:
        if op == 'IN': out.append("%s IN (%s, %s)" % (c, vals[c], alt[c]))
        else: out.append('%s %s %s' % (c, op, vals[c]))
    return 'SELECT * FROM requests WHERE ' + ' AND '.join(out) + ';'
qs = []
while len(qs) < 8:
    conds = []
    for c in PK:
        r = random.random()
        if r < 0.8: conds.append((c, '='))
        elif r < 0.9: conds.append((c, 'IN'))
    n = random.choice([0, 1, 2, 3])
    pick = CK[:n] if random.random() < 0.7 else random.sample(CK, n)
    for i, c in enumerate(pick):
        conds.append((c, random.choice(['=', '=', '>', '<', 'IN']) if c != 'req_id' else random.choice(['=', '>'])))
    if random.random() < 0.2: conds.append((random.choice(OTHER), random.choice(['=', '>'])))
    if not conds: continue
    q = render(conds)
    if q in [x[0] for x in qs]: continue
    qs.append((q, judge(conds)))
if not (2 <= sum(1 for _, j in qs if j == 'ok') <= 6): raise SystemExit(1)
open('/srv/lab/queries.txt', 'w').write(''.join('q%d %s\n' % (i + 1, q) for i, (q, _) in enumerate(qs)))
open('/var/tmp/.lab_ans', 'w').write('\n'.join('q%d %s' % (i + 1, j) for i, (_, j) in enumerate(qs)))
'''
S3 = setup('import subprocess, sys\nfor _ in range(30):\n    if subprocess.call([sys.executable, "-c", ' + repr(PY3) + ']) == 0: break\nelse: raise SystemExit(1)\n')
b.nt('ALLOW FILTERING 없이 도는 쿼리 가리기',
     '테이블은 이렇습니다.\n```\nCREATE TABLE requests (tenant text, day date, service text, ts timestamp, req_id text, status int, latency int,\n'
     '  PRIMARY KEY ((tenant, day), service, ts, req_id));\n```\n'
     '`/srv/lab/queries.txt` 의 쿼리마다 보조 인덱스 없이 **그냥 도는지(ok)**, **ALLOW FILTERING 이 필요하거나 거부되는지(filter)** 가리세요. 규칙(Cassandra 4 기준을 단순화):\n'
     '1. 파티션 키 열(tenant, day)은 **모두** `=` 또는 `IN` 으로 조건이 있어야 한다.\n'
     '2. 클러스터링 열(service, ts, req_id)은 **앞에서부터 빈틈없이** 조건을 줄 수 있다(service 없이 ts 는 안 됨).\n'
     '3. 범위 조건(`>`, `<`)은 조건을 준 클러스터링 열 중 **마지막 열에만** 쓸 수 있다.\n4. 키가 아닌 열(status, latency)에 조건이 있으면 filter.\n\n'
     '`/srv/lab/answer.txt` 에 `q1 ok` 처럼 쿼리 번호 순서대로 한 줄씩 적으세요.',
     '파티션 키가 다 정해져야 어느 노드로 갈지 압니다. 파티션 안에서는 클러스터링 열 순서로 정렬돼 있어, 앞 열이 같음으로 고정돼야 뒤 열을 범위로 잘라 읽을 수 있습니다.',
     "python3 - <<'EOF' > /srv/lab/answer.txt\nimport re\nPK, CK, OTHER = ['tenant', 'day'], ['service', 'ts', 'req_id'], ['status', 'latency']\n"
     "for line in open('/srv/lab/queries.txt'):\n    qid, sql = line.split(' ', 1)\n"
     "    conds = re.findall(r'(\\w+) (=|>|<|IN) ', sql.split('WHERE ', 1)[1] + ' ')\n    cols = dict(conds)\n"
     "    ok = not any(c in OTHER for c in cols) and all(cols.get(c) in ('=', 'IN') for c in PK)\n"
     "    ck = [c for c in CK if c in cols]\n    ok = ok and ck == CK[:len(ck)] and all(cols[c] in ('=', 'IN') for c in ck[:-1])\n"
     "    print(qid, 'ok' if ok else 'filter')\nEOF\ncat /srv/lab/answer.txt\n\n"
     '# filter 쿼리는 여러 파티션이나 파티션 전체를 훑는다. 운영에서는 쿼리마다 그 쿼리에 맞는 테이블을 하나 더 만든다(쿼리 우선 설계, 데이터 중복을 받아들임)',
     S3,
     [chk('쿼리마다 ok/filter 가 맞다', SAME.format(a='.lab_ans', f='/srv/lab/answer.txt'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: EX + '''# 초당 바이트(초당 행 수 x 행 바이트)가 가장 큰 센서를 찾는다. 이 센서가 들어가면 나머지도 모두 들어간다
grep -v '^#' /srv/lab/sensors.txt | awk '{print $2 * $3, $1}' | sort -n

# s03 의 초당 바이트에 버킷 초를 곱해 MB 로 바꾼다. 차례로 hour, day, week, month 다
awk 'BEGIN {b = 13073.432 / 1024 / 1024; print b * 3600, b * 86400, b * 604800, b * 2592000}'

# 100 이하인 것 가운데 가장 큰 버킷과 그 크기(소수 버림)를 적는다
cat > /srv/lab/bucket.txt <<'EOF'
hour
44
EOF

# 가장 바쁜 센서가 버킷을 정한다. 센서마다 속도 차이가 크면 바쁜 센서만 작은 버킷을 쓰게(버킷 크기를 키로 저장) 하기도 한다''',
    6: EX + '''# 키, 열, 시각 순으로 줄 세우면 셀마다 마지막 줄이 이긴 쓰기다
sort -k4,4 -k5,5 -k1,1n /srv/lab/writes.txt

# 셀마다 마지막 줄이 SET 이면 그 값이 살아 있고, DELETE 면 지워졌다
# 마지막 시각이 같은 줄이 여럿이면 DELETE 가 이기고, SET 만 있으면 사전순으로 뒤인 값이 이긴다
# 적을 때 열 순서는 email, plan, city 다

cat > /srv/lab/final.txt <<'EOF'
u1 plan=free
u2 email=c@x.io plan=free
u3 email=z@x.io city=busan
u4 email=z@x.io plan=team city=busan
EOF

# 행 전체가 아니라 셀(열) 단위로 겨룬다. 그래서 두 서버가 같은 행의 다른 열을 동시에 고쳐도 둘 다 남는다. 대신 "읽고 고쳐 쓰기" 는 보호되지 않는다''',
    7: EX + '''cat /srv/lab/queries.txt

# 쿼리마다 다음을 차례로 본다. 하나라도 걸리면 filter 다
# 1) tenant 와 day 가 모두 = 또는 IN 인가  2) status, latency 조건이 없는가
# 3) service, ts, req_id 를 앞에서부터 빈틈없이 쓰는가  4) > 나 < 뒤에 다른 클러스터링 열 조건이 없는가
# 아래의 ok, filter 는 예시이니 내 쿼리로 다시 판단한다

cat > /srv/lab/answer.txt <<'EOF'
q1 filter
q2 ok
q3 filter
q4 filter
q5 ok
q6 filter
q7 ok
q8 filter
EOF

# filter 쿼리는 여러 파티션이나 파티션 전체를 훑는다. 운영에서는 쿼리마다 그 쿼리에 맞는 테이블을 하나 더 만든다(쿼리 우선 설계, 데이터 중복을 받아들임)''',
})

if __name__ == '__main__':
    preview(b)
