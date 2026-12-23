import sys, os; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); sys.path.insert(0, os.path.dirname(__file__)); from gen_pilot_sets import *
from nosql_lab import L, put, COMMON
# 세트 1723: NoSQL·시계열 단원 192(와이드 컬럼 모델링, Cassandra) 네 번째 세트. 객관식 3 + 순서 1 + 실습 4.
# 근거: 명세 docs/specs/spec_comm_nosql_sandbox.md 단원 표 "퀴즈·출력 읽기", 2026-12-21 Jiho "보강작업 하자 진행"(단원당 4세트).
# Cassandra 는 띄우지 않는다(JVM 1GB 초과). 1697·1707·1722 처럼 setup 의 python3 가 무작위 입력을 만들고 학습자가 규칙대로 계산한다.
# 다루는 것: 힌티드 핸드오프 창(max_hint_window 3시간), BATCH 크기·여러 파티션 경고 한도, nodetool toppartitions 로 뜨거운 파티션 나누기, 데이터센터 두 개의 일관성 수준.
# 규칙(문제 글에 적음, cassandra.yaml 4.x 기본값):
#   max_hint_window 3h: 노드가 내려간 지 3시간이 지난 뒤의 쓰기는 힌트를 남기지 않는다.
#   batch_size_warn_threshold 5KiB, batch_size_fail_threshold 50KiB, unlogged_batch_across_partitions_warn_threshold 10.
#   크기 검사는 파티션이 둘 이상인 배치에만 한다(CASSANDRA-10876). 여기서는 파티션 = (테이블, 파티션 키) 쌍이고, 크기는 문장 크기의 합으로 단순화.
#   QUORUM = (모든 DC RF 합)/2 + 1, LOCAL_QUORUM = (로컬 DC RF)/2 + 1, EACH_QUORUM = DC 마다 그 DC 의 과반수.

DOCS = [{"title": "Apache Cassandra 문서: Hints", "url": "https://cassandra.apache.org/doc/latest/cassandra/managing/operating/hints.html"},
        {"title": "Apache Cassandra 문서: Dynamo (일관성 수준)", "url": "https://cassandra.apache.org/doc/latest/cassandra/architecture/dynamo.html"},
        {"title": "Apache Cassandra 문서: BATCH 와 경량 트랜잭션 (DML)", "url": "https://cassandra.apache.org/doc/latest/cassandra/developing/cql/dml.html"}]


def setup(py):
    s = COMMON + put('/var/tmp/.s.py', py) + '\npython3 /var/tmp/.s.py\nrm -f /var/tmp/.s.py\n'
    return put('/var/tmp/.s.sh', s) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'


SAME = '[ -s /var/tmp/{a} ] && [ "$(tr -d "\\r" < {f} 2>/dev/null | sed "s/[[:space:]]*$//" | grep .)" = "$(cat /var/tmp/{a})" ]'

b = SetBuilder(1723, '와이드 컬럼 4: 경량 트랜잭션, 힌트 창, BATCH 한도, 뜨거운 파티션, 두 데이터센터 일관성',
               '노드가 꺼지고 쓰기가 몰리는 상황에서 Cassandra 가 어떻게 버티는지 숫자로 따져 봅니다. 노드가 오래 꺼지면 힌트가 끊겨 무엇이 빠지는지, BATCH 가 어떤 한도에서 경고·실패하는지, '
               'toppartitions 출력으로 몇 개로 나눠야 하는지, 데이터센터가 둘일 때 일관성 수준마다 어떤 요청이 성공하는지 계산합니다.',
               'linux-nosql', 'NoSQL·시계열', 192, 77, '🛰️', DOCS, 1723)
b.use_case = 'Cassandra 계열 클러스터에서 노드 장애 뒤 repair 가 필요한지, BATCH·쓰기 몰림이 문제인지, 두 데이터센터 설정에서 어떤 일관성 수준을 쓸지 숫자로 판단할 수 있어요.'

b.choice('경량 트랜잭션을 아껴 쓰는 이유',
         '`INSERT ... IF NOT EXISTS`·`UPDATE ... IF 조건` 같은 경량 트랜잭션(LWT)을 주문 상태 갱신마다 쓰려 합니다. 먼저 따져야 할 비용은?',
         'LWT 는 복제본끼리 합의(Paxos)를 합니다. 보통 쓰기는 왕복이 몇 번일까요?',
         ['합의로 복제본 왕복이 여러 번 늘어 느리다', 'LWT 는 클러스터 전체 쓰기를 잠깐 멈춘다', 'LWT 를 쓰면 그 테이블에 TTL 을 못 건다', 'LWT 는 복제 계수를 1 로 낮춰서만 돈다'], 0,
         'LWT 는 Paxos 로 준비·읽기·제안·커밋 단계를 거쳐 보통 쓰기(한 번 보내고 끝)보다 왕복이 몇 배이고, 같은 파티션에 동시 LWT 가 몰리면 경합으로 재시도합니다. '
         '그래서 가입 아이디처럼 "한 번만" 이 꼭 필요한 곳에 쓰고, 같은 파티션에서 LWT 와 보통 쓰기를 섞지 않습니다(보통 쓰기는 합의를 거치지 않아 보장이 깨짐). 클러스터 전체를 멈추지는 않습니다.')
b.choice('다섯 시간 꺼졌던 노드',
         '`max_hint_window` 기본값(3시간)인 클러스터에서 노드 하나가 5시간 꺼졌다가 돌아왔습니다. 그사이 그 노드가 복제본인 쓰기는 어떻게 되나?',
         '힌트는 노드가 내려간 뒤 일정 시간까지만 쌓입니다.',
         ['처음 3시간 쓰기만 힌트로 받아 나머지는 repair 해야 한다', '5시간 동안의 쓰기를 모두 힌트로 받아 따로 할 일이 없다', '힌트는 1시간분만 남고 나머지 쓰기는 모든 노드에서 사라진다', '그 노드는 돌아올 때 스스로 전체 repair 를 마치고 합류한다'], 0,
         '코디네이터는 복제본이 내려가 있으면 힌트를 저장했다가 돌아오면 보내 주지만, 내려간 지 `max_hint_window`(기본 3시간)가 지나면 힌트를 더 쌓지 않습니다. '
         '그 뒤의 쓰기는 다른 복제본에만 있으므로 돌아온 노드에 `nodetool repair` 를 돌려야 합니다(쓰기 자체는 다른 복제본에 있어 사라지지 않음). 자동 전체 repair 는 없습니다.')
b.choice('여러 파티션에 걸친 BATCH',
         '개발자가 "한 번에 보내면 빠르겠지" 하며 서로 다른 파티션 키 200개의 INSERT 를 BATCH 하나(LOGGED)로 묶었습니다. 어떻게 되나?',
         'BATCH 는 성능 도구일까요, 원자성 도구일까요? 코디네이터 노드 하나가 무엇을 해야 할지 생각해 보세요.',
         ['코디네이터 하나가 모두 떠맡고 batchlog 까지 써서 더 느리다', '파티션마다 알맞은 노드로 바로 가서 따로 보낸 것보다 빠르다', '200개가 한 파티션으로 합쳐져 한 노드의 복제본에만 저장된다', 'LOGGED 배치는 200개 중 하나라도 실패하면 앞의 것을 모두 되돌린다'], 0,
         '여러 파티션 BATCH 는 코디네이터 한 대가 모든 복제본에 보내고, LOGGED 면 batchlog 를 다른 노드에 먼저 써서 "결국 모두 적용" 을 보장합니다. 그래서 따로 비동기로 보내는 것보다 느리고 코디네이터에 부담이 몰립니다. '
         'LOGGED 는 롤백이 아니라 "결국 모두 적용" 이고 격리도 없습니다. 같은 파티션 안의 여러 행을 묶는 BATCH 는 한 번의 쓰기라 효율적입니다.')
b.order('경량 트랜잭션(Paxos) 단계',
        '`UPDATE accounts SET owner = \'kim\' WHERE id = 7 IF owner = null` 이 복제본들과 합의하는 단계입니다. 실행 순서대로 놓으세요.',
        '과반수에게 "이 순번보다 옛 제안은 받지 않겠다" 는 약속을 먼저 받아야 그 뒤 단계가 안전합니다. 값을 적용하는 일은 맨 마지막입니다.',
        ['제안(propose): 새 값을 보내 과반수의 수락(accept)을 받는다', '읽기: 과반수에서 현재 값을 읽어 IF 조건을 확인한다', '커밋(commit): 수락된 값을 복제본에 적용한다', '준비(prepare): 순번(ballot)을 보내 과반수의 약속(promise)을 받는다'],
        [3, 1, 0, 2],
        'Cassandra 의 LWT 는 준비/약속 → 현재 값 읽기(조건 확인) → 제안/수락 → 커밋의 네 단계라 왕복이 네 번입니다(5.0 의 Paxos v2 는 일부를 합쳐 줄임). '
        '조건이 맞지 않으면 읽기 단계 뒤에 `[applied] False` 와 현재 값을 돌려주고 끝납니다. 과반수는 SERIAL(또는 LOCAL_SERIAL) 일관성 수준으로 정합니다.')

# ---- 실습 1: 힌트 창
PY1 = r'''
import random
ips = ['10.0.1.%d' % i for i in sorted(random.sample(range(11, 60), 6))]
t0 = 1800000000 + random.randint(0, 10**6)
a, c = random.sample(ips, 2)
down = {a: (t0 + random.randint(600, 3000), random.randint(4 * 3600, 6 * 3600)), c: (t0 + random.randint(5000, 9000), random.randint(1800, 7000))}
ev = []
for ip, (s, d) in down.items():
    ev.append((s, ip, 'DOWN')); ev.append((s + d, ip, 'UP'))
ev.sort()
open('/srv/lab/gossip.log', 'w').write(''.join('%d %s %s\n' % e for e in ev))
W = 10800
res = {ip: [0, 0] for ip in down}
writes = []
end = t0 + 9 * 3600
for k in range(2500):
    t = random.randint(t0, end)
    reps = random.sample(ips, 3)
    writes.append((t, 'k%d' % k, reps))
writes.sort()
for t, k, reps in writes:
    for ip in reps:
        if ip in down:
            s, d = down[ip]
            if s <= t < s + d:
                res[ip][0 if t - s < W else 1] += 1
open('/srv/lab/writes.log', 'w').write(''.join('%d %s %s\n' % (t, k, ','.join(r)) for t, k, r in writes))
open('/var/tmp/.lab_ans', 'w').write('\n'.join('%s %d %d' % (ip, res[ip][0], res[ip][1]) for ip in sorted(down, key=lambda x: int(x.split('.')[-1]))))
'''
b.nt('힌트가 끊긴 뒤의 쓰기 세기',
     '노드 6개 클러스터에서 노드 둘이 한동안 내려갔다 돌아왔습니다. `max_hint_window` 는 기본값 3시간(10800초)입니다.\n'
     '- `/srv/lab/gossip.log`: `유닉스초 IP DOWN|UP` (노드마다 한 번씩 내려갔다 올라옴)\n'
     '- `/srv/lab/writes.log`: 쓰기마다 `유닉스초 키 복제본IP,복제본IP,복제본IP`\n\n'
     '규칙: 복제본이 내려가 있는 동안(DOWN 시각 ≤ 쓰기 < UP 시각)의 쓰기는, 내려간 지 **10800초 미만**이면 힌트로 남고(hinted), 그 이상이면 힌트 없이 빠집니다(missed).\n\n'
     '`/srv/lab/hints.txt` 에 내려갔던 노드마다 `IP hinted수 missed수` 를 IP 마지막 숫자 순서로 적으세요.',
     "gossip.log 에서 노드별 DOWN·UP 시각을 봐 둡니다. writes.log 는 `awk '$1 >= 시작 && $1 < 끝'` 으로 그 사이의 줄만 고르고, `grep -cw IP` 로 그 노드가 들어 있는 줄을 셉니다.",
     "awk 'NR == FNR {if ($3 == \"DOWN\") s[$2] = $1; else u[$2] = $1; next}\n"
     "  {n = split($3, r, \",\"); for (i = 1; i <= n; i++) if ((r[i] in s) && $1 >= s[r[i]] && $1 < u[r[i]]) { if ($1 - s[r[i]] < 10800) h[r[i]]++; else m[r[i]]++ } }\n"
     "  END {for (ip in s) print ip, h[ip] + 0, m[ip] + 0}' /srv/lab/gossip.log /srv/lab/writes.log | sort -t. -k4,4n > /srv/lab/hints.txt\n"
     'cat /srv/lab/hints.txt\n\n'
     '# missed 가 0 보다 큰 노드는 돌아온 뒤 nodetool repair 가 필요하다. 그 전까지 그 노드만 읽는 ONE 읽기는 옛 값을 볼 수 있다',
     setup(PY1),
     [chk('노드별 hinted·missed 수가 맞다', SAME.format(a='.lab_ans', f='/srv/lab/hints.txt'))])

# ---- 실습 2: BATCH 한도
PY2 = r'''
import random, json
tables = ['shop.orders', 'shop.order_items', 'shop.orders_by_user', 'shop.audit']
out = []; ans = []
kinds = ['single_big', 'multi_small', 'multi_warn', 'multi_fail', 'unlogged_many', 'unlogged_few', 'single_small', 'multi_ok']
random.shuffle(kinds)
kinds += [random.choice(kinds) for _ in range(4)]
for i, kd in enumerate(kinds, 1):
    typ = 'UNLOGGED' if kd.startswith('unlogged') else 'LOGGED'
    if kd.startswith('single'):
        pk = 'o-%d' % random.randint(1000, 9999); t = 'shop.order_items'
        n = random.randint(20, 60)
        per = random.randint(1500, 3000) if kd == 'single_big' else random.randint(40, 80)
        st = [{'table': t, 'pk': pk, 'bytes': per + random.randint(0, 50)} for _ in range(n)]
    elif kd == 'unlogged_many':
        st = [{'table': 'shop.audit', 'pk': 'a-%d' % j, 'bytes': random.randint(60, 120)} for j in random.sample(range(10**5), random.randint(11, 30))]
    elif kd == 'unlogged_few':
        st = [{'table': 'shop.audit', 'pk': 'a-%d' % j, 'bytes': random.randint(60, 120)} for j in random.sample(range(10**5), random.randint(2, 10))]
    else:
        p = random.randint(2, 4)
        target = {'multi_small': 1500, 'multi_ok': 4000, 'multi_warn': random.randint(7000, 40000), 'multi_fail': random.randint(60000, 90000)}[kd]
        st = []
        while sum(s['bytes'] for s in st) < target - 400:
            k = len(st) % p
            st.append({'table': tables[k], 'pk': '%s-%d' % (tables[k][5:8], 100 + k), 'bytes': random.randint(100, 400)})
    random.shuffle(st)
    out.append(json.dumps({'id': 'b%d' % i, 'type': typ, 'stmts': st}))
    parts = len(set((s['table'], s['pk']) for s in st)); size = sum(s['bytes'] for s in st)
    if parts > 1 and size > 51200: v = 'fail'
    elif (parts > 1 and size > 5120) or (typ == 'UNLOGGED' and parts > 10): v = 'warn'
    else: v = 'ok'
    ans.append('b%d %d %s' % (i, parts, v))
open('/srv/lab/batches.jsonl', 'w').write('\n'.join(out) + '\n')
open('/var/tmp/.lab_ans', 'w').write('\n'.join(ans))
'''
b.nt('BATCH 마다 경고·실패 판정하기',
     '`/srv/lab/batches.jsonl` 에 앱이 보낸 BATCH 가 한 줄에 하나씩 JSON 으로 있습니다: `{"id", "type": "LOGGED|UNLOGGED", "stmts": [{"table", "pk", "bytes"}...]}`. '
     '이 클러스터는 기본값 `batch_size_warn_threshold: 5KiB`(5120바이트), `batch_size_fail_threshold: 50KiB`(51200바이트), `unlogged_batch_across_partitions_warn_threshold: 10` 입니다.\n\n'
     '규칙(파티션 = 서로 다른 (table, pk) 쌍, 배치 크기 = bytes 합):\n'
     '- 크기 검사는 **파티션이 둘 이상인** 배치에만 한다. 크기 > 51200 이면 `fail`(거부).\n'
     '- 그 밖에 크기 > 5120(파티션 둘 이상) 이거나, UNLOGGED 이면서 파티션이 10개를 넘으면 `warn`.\n'
     '- 나머지는 `ok`.\n\n'
     '`/srv/lab/verdict.txt` 에 배치마다 `id 파티션수 판정` 을 파일 순서대로 적으세요.',
     '`jq -r` 로 줄마다 id, type, 파티션 수(`[.stmts[] | [.table, .pk]] | unique | length`), 크기(`[.stmts[].bytes] | add`)를 한 줄로 뽑으면, 열두 줄이라 눈으로 판정할 수 있습니다.',
     "jq -r '[.id, .type, ([.stmts[] | [.table, .pk]] | unique | length), ([.stmts[].bytes] | add)] | @tsv' /srv/lab/batches.jsonl |\n"
     "  awk '{v = \"ok\"; if ($3 > 1 && $4 > 51200) v = \"fail\"; else if (($3 > 1 && $4 > 5120) || ($2 == \"UNLOGGED\" && $3 > 10)) v = \"warn\"; print $1, $3, v}' > /srv/lab/verdict.txt\n"
     'cat /srv/lab/verdict.txt\n\n'
     '# 한 파티션의 여러 행을 묶는 배치는 크기가 커도 한 번의 쓰기라 검사하지 않는다(CASSANDRA-10876). 여러 파티션 쓰기는 배치 대신 비동기로 따로 보낸다',
     setup(PY2),
     [chk('배치마다 파티션 수와 판정이 맞다', SAME.format(a='.lab_ans', f='/srv/lab/verdict.txt'))])

# ---- 실습 3: 뜨거운 파티션
PY3 = r'''
import random, math
dur = random.choice([10, 20, 30]) * 1000
lim = 1000
parts = []
for i in range(10):
    rate = random.choice([random.uniform(50, 900), random.uniform(1100, 7000)]) if i < 6 else random.uniform(10, 600)
    parts.append(('sensor-%d' % random.randint(100, 999), int(rate * dur / 1000)))
parts = list({p: c for p, c in parts}.items())
parts.sort(key=lambda x: -x[1])
lines = ['WRITES Sampler:', '  Cardinality: ~%d (256 capacity)' % random.randint(300, 900), '  Top %d partitions:' % len(parts), '\tPartition\tCount\t+/-']
for p, c in parts:
    lines.append('\t%s\t\t%d\t\t%d' % (p, c, random.randint(0, 30)))
open('/srv/lab/toppartitions.txt', 'w').write('# nodetool toppartitions iot readings %d\n' % dur + '\n'.join(lines) + '\n')
ans = ['%s %d' % (p, math.ceil(c / (dur / 1000) / lim)) for p, c in parts if c / (dur / 1000) > lim]
if not ans:
    p, c = parts[0]
ans.sort()
open('/var/tmp/.lab_ans', 'w').write('\n'.join(ans) if ans else 'none')
'''
b.nt('뜨거운 파티션을 몇 개로 나눌지 정하기',
     '`/srv/lab/toppartitions.txt` 는 `nodetool toppartitions iot readings <샘플링ms>` 출력입니다(첫 줄의 마지막 수가 샘플링한 밀리초). Count 는 그동안 그 파티션에 들어온 쓰기 수입니다.\n\n'
     '이 팀은 파티션 하나에 **초당 1,000번 넘게** 쓰지 않기로 했습니다. 넘는 파티션은 키에 버킷 번호(0~N−1)를 붙여 N 개로 나눕니다. '
     'N 은 나눈 뒤 버킷 하나가 초당 1,000번 이하가 되는 가장 작은 수입니다(초당 쓰기 ÷ 1000 의 올림).\n\n'
     '`/srv/lab/buckets.txt` 에 넘는 파티션마다 `파티션 N` 을 파티션 이름순으로 적으세요. 넘는 파티션이 없으면 `none` 한 줄.',
     '샘플링 시간을 초로 바꿔 Count 를 나누면 초당 쓰기입니다. 그 값을 1,000 으로 나눠 올림하면 N 입니다(예: 초당 6,200 이면 7).',
     "D=$(head -1 /srv/lab/toppartitions.txt | awk '{print $NF}')\n"
     "awk -v d=$D '$1 ~ /^sensor-/ {r = $2 / (d / 1000); if (r > 1000) {n = int(r / 1000); if (n * 1000 < r) n++; print $1, n}}' /srv/lab/toppartitions.txt | sort > /srv/lab/buckets.txt\n"
     '[ -s /srv/lab/buckets.txt ] || echo none > /srv/lab/buckets.txt\ncat /srv/lab/buckets.txt\n\n'
     '# 버킷을 붙이면 쓰기는 고르게 퍼지지만, 읽을 때는 N 개 파티션을 모두 읽어 합쳐야 한다. 그래서 N 은 필요한 만큼만 작게 잡는다',
     setup(PY3),
     [chk('나눌 파티션과 버킷 수가 맞다', SAME.format(a='.lab_ans', f='/srv/lab/buckets.txt'))])

# ---- 실습 4: 두 데이터센터 일관성
PY4 = r'''
import random, uuid
dc1 = ['10.1.0.%d' % i for i in range(11, 16)]
dc2 = ['10.2.0.%d' % i for i in range(11, 15)]
down = set(random.sample(dc1, random.randint(1, 2)) + random.sample(dc2, random.randint(1, 2)))
st = []
for dc, ips in (('dc1', dc1), ('dc2', dc2)):
    st += ['Datacenter: %s' % dc, '===============', 'Status=Up/Down', '|/ State=Normal/Leaving/Joining/Moving',
           '--  Address    Load       Tokens  Owns  Host ID                               Rack']
    for ip in ips:
        st.append('%s  %-9s  %-9s  16      ?     %s  rack1' % ('DN' if ip in down else 'UN', ip, '%.1f GiB' % random.uniform(5, 30), uuid.uuid4()))
open('/srv/lab/status.txt', 'w').write('\n'.join(st) + '\n')
keys = {}
for i in range(1, 7):
    keys['k%d' % i] = random.sample(dc1, 3) + random.sample(dc2, 2)
open('/srv/lab/endpoints.txt', 'w').write(''.join('%s %s\n' % (k, ' '.join(v)) for k, v in keys.items()))
cls = ['ONE', 'LOCAL_ONE', 'QUORUM', 'LOCAL_QUORUM', 'EACH_QUORUM', 'ALL']
reqs = []; ans = []
for i in range(1, 13):
    k = random.choice(list(keys)); cl = cls[(i - 1) % len(cls)] if i <= 6 else random.choice(cls); dc = random.choice(['dc1', 'dc2'])
    a1 = sum(1 for ip in keys[k] if ip.startswith('10.1.') and ip not in down)
    a2 = sum(1 for ip in keys[k] if ip.startswith('10.2.') and ip not in down)
    loc = a1 if dc == 'dc1' else a2; lrf = 3 if dc == 'dc1' else 2
    ok = {'ONE': a1 + a2 >= 1, 'LOCAL_ONE': loc >= 1, 'QUORUM': a1 + a2 >= 3, 'LOCAL_QUORUM': loc >= lrf // 2 + 1,
          'EACH_QUORUM': a1 >= 2 and a2 >= 2, 'ALL': a1 + a2 == 5}[cl]
    reqs.append('r%d %s %s %s' % (i, k, cl, dc)); ans.append('r%d %s' % (i, 'ok' if ok else 'fail'))
open('/srv/lab/requests.txt', 'w').write('\n'.join(reqs) + '\n')
open('/var/tmp/.lab_ans', 'w').write('\n'.join(ans))
'''
b.nt('데이터센터 둘에서 일관성 수준별 성공 가리기',
     '키스페이스가 `NetworkTopologyStrategy {\'dc1\': 3, \'dc2\': 2}` 입니다(키마다 dc1 에 복제본 3개, dc2 에 2개, 합 5개). 노드 몇 개가 죽었습니다.\n'
     '- `/srv/lab/status.txt`: `nodetool status`(데이터센터별, `UN` 살아 있음, `DN` 죽음)\n'
     '- `/srv/lab/endpoints.txt`: 키마다 복제본 5개 IP(`10.1.` 은 dc1, `10.2.` 는 dc2)\n'
     '- `/srv/lab/requests.txt`: `요청id 키 일관성수준 코디네이터DC`\n\n'
     '필요한 살아 있는 복제본 수: ONE 어디든 1, LOCAL_ONE 코디네이터 DC 에서 1, QUORUM 전체 5/2+1 = 3, LOCAL_QUORUM 코디네이터 DC 에서 RF/2+1(dc1 은 2, dc2 는 2), '
     'EACH_QUORUM dc1 에서 2 그리고 dc2 에서 2, ALL 5 모두.\n\n'
     '`/srv/lab/result.txt` 에 요청마다 `요청id ok|fail` 을 요청 순서대로 적으세요.',
     '죽은 IP 목록을 먼저 뽑고(`awk \'$1 == "DN" {print $2}\'`), 키마다 DC 별로 살아 있는 복제본 수를 센 다음 일관성 수준마다 조건을 비교하세요.',
     "awk '$1 == \"DN\" {print $2}' /srv/lab/status.txt > /tmp/down\n"
     "while read -r id k cl dc; do\n  a1=0; a2=0\n"
     "  for ip in $(grep \"^$k \" /srv/lab/endpoints.txt | cut -d' ' -f2-); do grep -qx \"$ip\" /tmp/down && continue; case $ip in 10.1.*) a1=$((a1+1));; *) a2=$((a2+1));; esac; done\n"
     "  if [ $dc = dc1 ]; then loc=$a1; lq=2; else loc=$a2; lq=2; fi\n"
     "  case $cl in\n    ONE) ok=$(( a1 + a2 >= 1 ));; LOCAL_ONE) ok=$(( loc >= 1 ));; QUORUM) ok=$(( a1 + a2 >= 3 ));;\n"
     "    LOCAL_QUORUM) ok=$(( loc >= lq ));; EACH_QUORUM) ok=$(( a1 >= 2 && a2 >= 2 ));; ALL) ok=$(( a1 + a2 == 5 ));;\n  esac\n"
     "  [ $ok = 1 ] && echo \"$id ok\" || echo \"$id fail\"\ndone < /srv/lab/requests.txt > /srv/lab/result.txt\ncat /srv/lab/result.txt\n\n"
     '# 데이터센터 하나가 통째로 끊겨도 서비스하려면 LOCAL_QUORUM 을 쓴다. QUORUM·EACH_QUORUM 은 DC 사이 왕복을 기다려 느리고 다른 DC 장애에 함께 실패한다',
     setup(PY4),
     [chk('요청마다 성공·실패가 맞다', SAME.format(a='.lab_ans', f='/srv/lab/result.txt'))])

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    5: EX + '''cat /srv/lab/gossip.log

# 노드마다 내려가 있던 동안의 쓰기를, 내려간 뒤 10800초 앞과 뒤로 나눠 센다
awk '$1 >= 1800393285 && $1 < 1800393285 + 10800 && $1 < 1800414865' /srv/lab/writes.log | grep -cw 10.0.1.29
awk '$1 >= 1800393285 + 10800 && $1 < 1800414865' /srv/lab/writes.log | grep -cw 10.0.1.29
awk '$1 >= 1800398669 && $1 < 1800398669 + 10800 && $1 < 1800400678' /srv/lab/writes.log | grep -cw 10.0.1.35
awk '$1 >= 1800398669 + 10800 && $1 < 1800400678' /srv/lab/writes.log | grep -cw 10.0.1.35

# 차례로 hinted, missed 다. IP 마지막 숫자 순서로 적는다
cat > /srv/lab/hints.txt <<'EOF'
10.0.1.29 394 426
10.0.1.35 69 0
EOF

# missed 가 0 보다 큰 노드는 돌아온 뒤 nodetool repair 가 필요하다. 그 전까지 그 노드만 읽는 ONE 읽기는 옛 값을 볼 수 있다''',
    6: EX + '''# 배치마다 id, 종류, 서로 다른 (table, pk) 의 수, 바이트 합을 한 줄로 본다
jq -c '[.id, .type, (.stmts | unique_by([.table, .pk]) | length), (.stmts | map(.bytes) | add)]' /srv/lab/batches.jsonl

# 파티션이 둘 이상이고 51200 을 넘으면 fail, 5120 을 넘으면 warn 이다. UNLOGGED 이고 파티션이 10개를 넘어도 warn 이다

cat > /srv/lab/verdict.txt <<'EOF'
b1 4 fail
b2 1 ok
b3 3 ok
b4 29 warn
b5 4 warn
b6 2 ok
b7 1 ok
b8 9 ok
b9 3 ok
b10 1 ok
b11 1 ok
b12 4 warn
EOF

# 한 파티션의 여러 행을 묶는 배치는 크기가 커도 한 번의 쓰기라 검사하지 않는다(CASSANDRA-10876). 여러 파티션 쓰기는 배치 대신 비동기로 따로 보낸다''',
    7: EX + '''# 첫 줄 끝의 수가 샘플링한 밀리초다. Count 를 그 초로 나누면 초당 쓰기 수가 된다
cat /srv/lab/toppartitions.txt

# 초당 1000 을 넘는 파티션만, 1000 으로 나눠 올림한 수를 붙여 이름순으로 적는다. 넘는 파티션이 하나도 없으면 none 한 줄을 적는다

cat > /srv/lab/buckets.txt <<'EOF'
sensor-270 2
sensor-390 2
sensor-569 7
sensor-605 2
EOF

# 버킷을 붙이면 쓰기는 고르게 퍼지지만, 읽을 때는 N 개 파티션을 모두 읽어 합쳐야 한다. 그래서 N 은 필요한 만큼만 작게 잡는다''',
    8: EX + '''# 죽은 노드를 봐 둔다
grep '^DN' /srv/lab/status.txt

# 키마다 살아 있는 복제본이 dc1(10.1.)에 몇 개, dc2(10.2.)에 몇 개인지 센다
cat /srv/lab/endpoints.txt

# 요청의 일관성 수준에 필요한 수와 견준다. LOCAL_ 로 시작하면 요청 끝에 적힌 데이터센터만 센다
cat /srv/lab/requests.txt

cat > /srv/lab/result.txt <<'EOF'
r1 ok
r2 ok
r3 ok
r4 fail
r5 fail
r6 fail
r7 ok
r8 fail
r9 ok
r10 ok
r11 ok
r12 ok
EOF

# 데이터센터 하나가 통째로 끊겨도 서비스하려면 LOCAL_QUORUM 을 쓴다. QUORUM·EACH_QUORUM 은 DC 사이 왕복을 기다려 느리고 다른 DC 장애에 함께 실패한다''',
})

if __name__ == '__main__':
    preview(b)
