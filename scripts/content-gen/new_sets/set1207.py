import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1207: 메시지 큐 단원 150(CDC 와 아웃박스) 실습 — 트랜잭션·재시도·DLQ 로 보는 전달 보장. 1202 뒤에 둔다.
# 근거: 2026-12-15 미들웨어 나누기 뒤 메시지 큐 실습 비율이 낮다. 퀴즈 101(전달 보장·DLQ 흐름)·58:7(멱등 프로듀서)·101:11(exactly-once 의 한계)을
#   손으로 해 볼 실습이 없다(로컬 DB 에서 read_committed·transactional·재시도 토픽 검색 0건). 아웃박스(1110)가 "DB 와 Kafka 를 한 트랜잭션에 묶을 수 없어서"
#   생긴 패턴이라, Kafka 쪽 트랜잭션이 어디까지 보장하는지를 같은 단원에서 본다.
# 샌드박스 linux: Kafka 는 없다. `kafka-dump-log --print-data-log` 출력, 처리 로그, 인스턴스 설정, DLQ 를 `kafka-console-consumer` 로 읽은 출력을
#   흉내 낸 파일을 읽고 고치는 방식이다(1015·1200·1202 와 같은 방식). 값은 실행마다 무작위이고 정답은 /var/tmp/.lab_answer 에 남긴다.
# 비교한 세트: 1015:5(acks=all·enable.idempotence 설정 — 여기서는 멱등 설정을 다시 묻지 않는다), 1203(event_id 로 중복 거르기·ack 시점),
#   1040:4(전달 횟수로 DLQ 빼기), 1110(아웃박스 릴레이·중복 없이 다시 보내기), 1200(읽기 전에 지워진 메시지), 101·68(퀴즈).
#   새 각도: read_committed 와 read_uncommitted 가 실제로 받는 메시지 수(abort·제어 레코드), 끝나지 않은 트랜잭션이 막는 LSO,
#   같은 transactional.id 로 서로 펜싱하는 인스턴스, 재시도 토픽이 바꾼 처리 순서로 낡은 값이 남는 키, DLQ 에서 다시 넣을 메시지 고르기.

K = "/srv/kafka"
PREP = f"rm -rf {K} /tmp/*.txt /var/tmp/.lab_answer; mkdir -p {K}"


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


def pyrun(code):
    return PREP + "; " + put('/var/tmp/.g.py', code) + ' && python3 /var/tmp/.g.py; rc=$?; rm -f /var/tmp/.g.py; [ $rc = 0 ]'


def prop(path, key):
    return f"grep -E '^[[:space:]]*{key}[[:space:]]*=' {path} | tail -n 1 | sed 's/^[^=]*=//; s/[[:space:]]//g'"


def lines_eq(f, n=None):
    # n 이 있으면 n 줄짜리 정답과 줄마다 같은지, 없으면 줄 순서와 상관없이 같은지
    if n:
        return f'[ -s /var/tmp/.lab_answer ] && [ "$(grep -c . {f})" = {n} ] && [ "$(grep . {f} | tr -d " \\t" | tr "\\n" " ")" = "$(tr "\\n" " " < /var/tmp/.lab_answer)" ]'
    return f'[ -s /var/tmp/.lab_answer ] && [ -s {f} ] && [ "$(tr -d " \\t" < {f} | grep . | sort | tr "\\n" " ")" = "$(sort /var/tmp/.lab_answer | tr "\\n" " ")" ]'


# kafka-dump-log --print-data-log 흉내. hung=True 면 일찍 시작해 끝나지 않은 트랜잭션 하나를 둔다
DUMP = r'''
import random, json
def dump(hung):
    while True:
        tx = random.sample([4001, 4002, 4003, 4004], 3); plain = 5001
        epoch = {p: random.randint(0, 3) for p in tx}
        seq = {p: 0 for p in tx + [plain]}
        state = {p: None for p in tx}          # 열린 트랜잭션의 레코드 수 (None 이면 열린 것 없음)
        first = {}                              # 열린 트랜잭션의 첫 오프셋
        hung_p = tx[0] if hung else None
        out, off, t = [], 0, 1765760400000 + random.randint(0, 86400) * 1000
        total = committed = aborts = 0
        steps = random.randint(13, 17); hs = random.randint(2, 5)
        for step in range(steps):
            t += random.randint(1500, 9000)
            cands = tx + [plain]
            if hung and hs <= step <= hs + 1: p = hung_p
            elif hung: p = random.choice([x for x in cands if x != hung_p])
            else: p = random.choice(cands)
            if p != plain and state[p] is not None and p != hung_p and random.random() < 0.55:
                kind = 'ABORT' if random.random() < 0.35 else 'COMMIT'
                out.append(('ctl', off, p, kind, t))
                if kind == 'COMMIT': committed += state[p]
                else: aborts += 1
                state[p] = None; first.pop(p, None); off += 1
                continue
            c = random.randint(1, 3)
            out.append(('data', off, p, c, t))
            if p == plain: committed += c
            else:
                if state[p] is None: state[p] = 0; first[p] = off
                state[p] += c
            total += c; off += c
        if not hung:
            for p in tx:
                if state[p] is not None:
                    t += 2000; kind = random.choice(['COMMIT', 'ABORT'])
                    out.append(('ctl', off, p, kind, t))
                    if kind == 'COMMIT': committed += state[p]
                    else: aborts += 1
                    state[p] = None; off += 1
        opens = sorted((first[p], p) for p in first)
        if hung and (not opens or opens[0][1] != hung_p): continue
        if aborts >= 1 and 0 < committed < total and (not hung or len([o for o in out if o[0] == 'ctl']) >= 2):
            break
    lines = ['Dumping /var/lib/kafka/data/payments-0/00000000000000000000.log', 'Log starting offset: 0']
    pos = 0
    for o in out:
        if o[0] == 'data':
            _, b, p, c, ts = o; tr = 'false' if p == plain else 'true'; e = 0 if p == plain else epoch[p]
            size = 70 + 52 * c
            lines.append(f'baseOffset: {b} lastOffset: {b + c - 1} count: {c} baseSequence: {seq[p]} lastSequence: {seq[p] + c - 1} producerId: {p} producerEpoch: {e} '
                         f'partitionLeaderEpoch: 7 isTransactional: {tr} isControl: false deleteHorizonMs: OptionalLong.empty position: {pos} CreateTime: {ts} size: {size} '
                         f'magic: 2 compresscodec: none crc: {random.randint(10**8, 4 * 10**9)} isvalid: true')
            for i in range(c):
                key = f'pay-{random.randint(1000, 9999)}'
                val = json.dumps({"payment_id": key, "amount": random.randint(1, 500) * 100}, separators=(',', ':'))
                lines.append(f'| offset: {b + i} CreateTime: {ts} keySize: {len(key)} valueSize: {len(val)} sequence: {seq[p] + i} headerKeys: [] key: {key} payload: {val}')
            seq[p] += c
        else:
            _, b, p, kind, ts = o; size = 78
            lines.append(f'baseOffset: {b} lastOffset: {b} count: 1 baseSequence: -1 lastSequence: -1 producerId: {p} producerEpoch: {epoch[p]} '
                         f'partitionLeaderEpoch: 7 isTransactional: true isControl: true deleteHorizonMs: OptionalLong.empty position: {pos} CreateTime: {ts} size: {size} '
                         f'magic: 2 compresscodec: none crc: {random.randint(10**8, 4 * 10**9)} isvalid: true')
            lines.append(f'| offset: {b} CreateTime: {ts} keySize: 4 valueSize: 6 sequence: -1 headerKeys: [] endTxnMarker: {kind} coordinatorEpoch: 12')
        pos += size
    open('/srv/kafka/dump.txt', 'w').write('\n'.join(lines) + '\n')
    return total, committed, (opens[0] if hung else None), off
'''

G1 = DUMP + r'''
total, committed, _, _ = dump(False)
open('/var/tmp/.lab_answer', 'w').write(f'{total}\n{committed}\n')
'''

G2 = DUMP + r'''
total, committed, (lso, pid), _ = dump(True)
open('/var/tmp/.lab_answer', 'w').write(f'{pid}\n{lso}\n')
'''

# 3: 같은 transactional.id 를 쓰는 두 인스턴스
G3 = r'''
import random
names = random.sample(['east-1', 'east-2', 'west-1', 'west-2', 'west-3'], 4)
new = names[-1]; src = random.choice(names[:-1])
for n in names:
    tid = f'payments-tx-{src}' if n == new else f'payments-tx-{n}'
    open(f'/srv/kafka/processor-{n}.properties', 'w').write(f"""# 결제 정산 처리기 ({n})
bootstrap.servers=kafka-0.example.com:9094,kafka-1.example.com:9094,kafka-2.example.com:9094
transactional.id={tid}
enable.idempotence=true
isolation.level=read_committed
group.id=settlement
""")
order = names[:-1]; random.shuffle(order)
dep = ['# 배포 기록 (시각, 인스턴스, 내용)']
for i, n in enumerate(order):
    dep.append(f'2026-12-1{i} 14:0{i}  processor-{n}  최초 배포')
dep.append(f'2026-12-15 09:5{random.randint(0, 9)}  processor-{new}  처리량이 늘어 인스턴스 추가')
open('/srv/kafka/deploy.log', 'w').write('\n'.join(dep) + '\n')
L = []
e = random.randint(3, 9)
for i in range(4):
    who = src if i % 2 == 0 else new
    L.append(f'2026-12-15 10:0{i * 2}:1{i} ERROR [Producer clientId=processor-{who}, transactionalId=payments-tx-{src}] '
             'org.apache.kafka.common.errors.ProducerFencedException: There is a newer producer with the same transactionalId which fences the current one.')
    L.append(f'2026-12-15 10:0{i * 2}:2{i} INFO  [Producer clientId=processor-{who}, transactionalId=payments-tx-{src}] ProducerId set to 4007 with epoch {e + i + 1}')
open('/srv/kafka/processor.log', 'w').write('\n'.join(L) + '\n')
open('/var/tmp/.lab_answer', 'w').write(new + '\n' + ' '.join(names) + '\n')
'''

# 4: 재시도 토픽으로 돌아간 이벤트가 나중 버전을 덮어써 낡은 값이 남은 키
G4 = r'''
import random
while True:
    keys = [f'acct-{n:02d}' for n in random.sample(range(1, 40), random.randint(8, 10))]
    evs = []
    for k in keys:
        evs += [(k, v) for v in range(1, random.randint(2, 4) + 1)]
    # 키마다 버전 순서는 지키면서 섞는다
    random.shuffle(evs)
    nxt = {k: 1 for k in keys}; order = []
    pool = list(evs)
    while pool:
        for i, (k, v) in enumerate(pool):
            if v == nxt[k]:
                order.append((k, v)); nxt[k] += 1; pool.pop(i); break
    log = []; t = 0
    for (k, v) in order:
        t += 2
        if random.random() < 0.2:
            ex = random.choice(['TimeoutException', 'SocketTimeoutException'])
            log.append((t, f'main   key={k} version={v} FAILED ({ex}) -> settlement-retry'))
            log.append((t + 31, f'retry  key={k} version={v} APPLIED'))
        else:
            log.append((t, f'main   key={k} version={v} APPLIED'))
    log.sort()
    last, mx, retried = {}, {}, set()
    for _, s in log:
        f = s.split(); k = f[1][4:]; v = int(f[2][8:])
        mx[k] = max(mx.get(k, 0), v)
        if f[0] == 'retry': retried.add(k)
        if f[3] == 'APPLIED': last[k] = v
    stale = sorted(k for k in keys if last[k] != mx[k])
    if 2 <= len(stale) <= 4 and retried - set(stale):
        break
with open('/srv/kafka/processing.log', 'w') as f:
    for s, line in log:
        f.write(f'10:{s // 60:02d}:{s % 60:02d} {line}\n')
open('/var/tmp/.lab_answer', 'w').write(''.join(k + '\n' for k in stale))
'''

# 5: DLQ 에서 다시 넣을 메시지 고르기
G5 = r'''
import random, json
RETRY = ['java.net.SocketTimeoutException', 'org.apache.kafka.common.errors.TimeoutException', 'com.example.pay.GatewayUnavailableException']
DATA = ['org.apache.kafka.common.errors.SerializationException', 'com.example.pay.ValidationException']
while True:
    recs = []; used = set()
    for i in range(random.randint(14, 18)):
        p = random.randint(0, 5); o = random.randint(18000, 18400)
        if (p, o) in used: continue
        used.add((p, o)); ex = random.choice(RETRY + RETRY + DATA)
        recs.append((p, o, ex))
    # 같은 오프셋 번호가 다른 파티션에 있는 경우를 하나 넣는다 (한쪽은 데이터 문제)
    p, o, ex = recs[0]; q = (p + 1) % 6
    if (q, o) in used: continue
    recs.append((q, o, random.choice(DATA))); used.add((q, o)); recs[0] = (p, o, RETRY[0])
    retry = [(p, o) for p, o, ex in recs if ex in RETRY]
    if len(retry) < 6: continue
    done = set(random.sample(retry, 2))
    rows = list(recs) + [random.choice([r for r in recs if r[2] in RETRY and (r[0], r[1]) not in done])]   # 두 번 들어간 메시지
    random.shuffle(rows)
    ans = sorted({f'{p}:{o}' for p, o, ex in recs if ex in RETRY and (p, o) not in done})
    if len(ans) >= 4: break
with open('/srv/kafka/dlq.txt', 'w') as f:
    for p, o, ex in rows:
        k = f'pay-{random.randint(1000, 9999)}'
        hdr = f'x-original-topic:payments,x-original-partition:{p},x-original-offset:{o},x-exception:{ex},x-attempts:4'
        f.write(f'{hdr}\t{k}\t' + json.dumps({"payment_id": k, "amount": random.randint(1, 900) * 100}, separators=(',', ':')) + '\n')
with open('/srv/kafka/replayed.txt', 'w') as f:
    f.write('# 어제 이미 다시 넣은 메시지 (파티션:오프셋)\n')
    for p, o in sorted(done): f.write(f'{p}:{o}\n')
open('/srv/kafka/replay-policy.txt', 'w').write(
    '어제 10:00~10:40 외부 결제 게이트웨이 장애로 DLQ(payments.dlq)에 들어간 메시지를 원래 토픽에 다시 넣는다.\n'
    '- 다시 넣는 것: 예외가 ' + ', '.join(RETRY) + ' 인 것 (일시적인 장애)\n'
    '- 다시 넣지 않는 것: 데이터 자체가 잘못된 것 (' + ', '.join(DATA) + ')\n'
    '- 같은 원본 메시지(파티션+오프셋)는 한 번만 넣는다. 어제 이미 넣은 것(replayed.txt)은 빼고 넣는다.\n')
open('/var/tmp/.lab_answer', 'w').write(''.join(a + '\n' for a in ans))
'''

b = SetBuilder(1207, 'Kafka 전달 보장 손연습: read_committed 가 받는 메시지, 끝나지 않은 트랜잭션, 서로 밀어내는 인스턴스, 재시도 토픽이 바꾼 순서, DLQ 에서 다시 넣기',
               'Kafka 트랜잭션과 재시도·DLQ 가 실제로 무엇을 보장하고 무엇을 놓치는지 로그 덤프와 처리 기록으로 직접 따져 봅니다. '
               '이 실습 환경에는 Kafka 가 없어서 `kafka-dump-log`·`kafka-console-consumer` 출력과 처리 로그를 흉내 낸 파일을 읽고 고칩니다.',
               'linux', '메시지 큐', 150, 119, '🧾',
               [{"title": "Kafka 설계: 전달 보장과 트랜잭션", "url": "https://kafka.apache.org/documentation/#semantics"},
                {"title": "Kafka 컨슈머 설정 (isolation.level)", "url": "https://kafka.apache.org/documentation/#consumerconfigs_isolation.level"},
                {"title": "Kafka 프로듀서 설정 (transactional.id)", "url": "https://kafka.apache.org/documentation/#producerconfigs_transactional.id"},
                {"title": "KIP-664: 멈춘 트랜잭션 찾고 끝내기 (kafka-transactions)", "url": "https://cwiki.apache.org/confluence/display/KAFKA/KIP-664%3A+Provide+tooling+to+detect+and+abort+hanging+transactions"}], 1207)
b.use_case = '트랜잭션으로 쓴 토픽의 컨슈머가 멈추거나, 정산 인스턴스가 서로 펜싱되거나, 재시도 뒤 값이 낡아 있거나, DLQ 를 다시 넣어야 할 때 무엇을 볼지 알 수 있어요.'

# 1
b.nt('read_committed 컨슈머가 받는 메시지 수',
     f'`{K}/dump.txt` 는 `payments` 토픽 0번 파티션을 `kafka-dump-log --print-data-log` 로 읽은 결과입니다. `baseOffset:` 으로 시작하는 줄이 배치 하나이고, 그 아래 `| offset:` 줄이 배치 안의 레코드입니다.\n\n'
     '- `isTransactional: true` 배치는 트랜잭션 안에서 쓴 것입니다. 같은 `producerId` 의 트랜잭션은 `isControl: true` 배치(제어 레코드)의 `endTxnMarker` 가 COMMIT 이면 확정, ABORT 면 취소입니다.\n'
     '- 제어 레코드는 오프셋을 하나 차지하지만 애플리케이션에 전달되지 않습니다.\n'
     '- 컨슈머 설정 `isolation.level` 이 `read_uncommitted`(기본값)면 취소된 메시지까지 받고, `read_committed` 면 확정된 트랜잭션과 트랜잭션 밖에서 쓴 메시지만 받습니다.\n\n'
     '이 파티션을 처음부터 끝까지 읽을 때 애플리케이션이 받는 메시지 수를 `/tmp/visible.txt` 에 두 줄로 쓰세요. 첫 줄은 `read_uncommitted`, 둘째 줄은 `read_committed` 입니다.',
     '배치 줄의 `count:` 가 레코드 수입니다. producerId 마다 아직 끝나지 않은 트랜잭션의 레코드 수를 모아 두었다가, 그 producerId 의 제어 레코드를 만나면 COMMIT 인지 ABORT 인지에 따라 더하거나 버립니다.',
     f"grep -c '^| offset' {K}/dump.txt\ngrep -E 'isControl: true' -A1 {K}/dump.txt | grep -oE 'endTxnMarker: [A-Z]+' | sort | uniq -c\n"
     "awk '/^baseOffset/ { for (i = 1; i < NF; i++) f[$i] = $(i + 1); p = f[\"producerId:\"]\n"
     "                     if (f[\"isControl:\"] == \"true\") { ctl = 1; next } ctl = 0; all += f[\"count:\"]\n"
     "                     if (f[\"isTransactional:\"] == \"true\") pend[p] += f[\"count:\"]; else ok += f[\"count:\"]; next }\n"
     "     ctl && /endTxnMarker: COMMIT/ { ok += pend[p]; pend[p] = 0 }\n"
     "     ctl && /endTxnMarker: ABORT/  { pend[p] = 0 }\n"
     f"     END {{ print all + 0; print ok + 0 }}' {K}/dump.txt > /tmp/visible.txt\ncat /tmp/visible.txt\n\n"
     "# 취소된 레코드도 로그에는 남아 오프셋을 차지한다. 그래서 read_committed 컨슈머의 오프셋은 받은 메시지 수보다 빨리 늘어난다.\n"
     "# 트랜잭션으로 쓰는 프로듀서를 두었다면 읽는 쪽도 read_committed 여야 취소된 결과를 처리하지 않는다",
     pyrun(G1),
     [chk('두 줄에 숫자를 썼다', '[ "$(grep -c . /tmp/visible.txt)" = 2 ] && ! grep . /tmp/visible.txt | tr -d " \\t" | grep -qvxE "[0-9]+"'),
      chk('두 격리 수준에서 받는 메시지 수가 맞다', lines_eq('/tmp/visible.txt', 2))])

# 2
b.nt('끝나지 않은 트랜잭션이 막은 컨슈머',
     f'`settlement` 그룹(`isolation.level=read_committed`)이 `payments` 0번 파티션에서 더 나아가지 못하고 lag 이 계속 늘어납니다. 프로듀서들은 잘 쓰고 있습니다. 그 파티션의 덤프는 `{K}/dump.txt` 입니다.\n\n'
     'read_committed 컨슈머는 **아직 끝나지 않은 트랜잭션 중 가장 먼저 시작한 것의 첫 오프셋** 앞까지만 읽을 수 있습니다. 이 위치를 LSO(last stable offset)라고 합니다. 그 트랜잭션이 끝나야(COMMIT 이든 ABORT 든) 뒤의 메시지도 받습니다.\n\n'
     '컨슈머를 막고 있는 트랜잭션의 `producerId` 를 첫 줄에, LSO 를 둘째 줄에 써서 `/tmp/hung.txt` 를 만드세요.',
     '트랜잭션 배치를 쓴 producerId 마다 제어 레코드(endTxnMarker)로 끝났는지 확인해 보세요. 끝나지 않은 트랜잭션이 여럿이면 가장 먼저 시작한 것이 기준입니다.',
     f"grep -c 'isTransactional: true isControl: false' {K}/dump.txt\n"
     "awk '/^baseOffset/ { for (i = 1; i < NF; i++) f[$i] = $(i + 1); p = f[\"producerId:\"]\n"
     "                     if (f[\"isTransactional:\"] == \"true\" && f[\"isControl:\"] == \"false\" && !(p in start)) start[p] = f[\"baseOffset:\"]\n"
     "                     if (f[\"isControl:\"] == \"true\") delete start[p] }\n"
     f"     END {{ for (p in start) print start[p], p }}' {K}/dump.txt | sort -n | head -1 | awk '{{print $2; print $1}}' > /tmp/hung.txt\ncat /tmp/hung.txt\n\n"
     "# 프로듀서가 트랜잭션을 연 채 죽거나 멈추면 transaction.timeout.ms 가 지나 코디네이터가 취소할 때까지 LSO 가 멈춘다.\n"
     "# 그래도 끝나지 않는 트랜잭션은 kafka-transactions find-hanging 으로 찾고 abort 로 끝낸다",
     pyrun(G2),
     [chk('두 줄에 숫자를 썼다', '[ "$(grep -c . /tmp/hung.txt)" = 2 ] && ! grep . /tmp/hung.txt | tr -d " \\t" | grep -qvxE "[0-9]+"'),
      chk('막고 있는 트랜잭션과 LSO 가 맞다', lines_eq('/tmp/hung.txt', 2))])

# 3
b.nt('같은 transactional.id 로 서로 밀어내는 인스턴스',
     f'결제 정산 처리기를 한 대 늘린 뒤부터 두 인스턴스가 번갈아 `ProducerFencedException` 을 내며 처리가 멈춥니다. 인스턴스 설정은 `{K}/processor-<이름>.properties`, 배포 기록은 `{K}/deploy.log`, 오류는 `{K}/processor.log` 입니다.\n\n'
     '`transactional.id` 가 같은 프로듀서가 새로 시작하면 브로커는 epoch 를 올리고 예전 프로듀서를 펜싱합니다(좀비 인스턴스를 막는 장치). 팀 규칙은 인스턴스마다 `payments-tx-<인스턴스 이름>` 입니다.\n\n'
     '**새로 추가한** 인스턴스의 `transactional.id` 를 규칙대로 고치세요. 원래 있던 인스턴스와 다른 설정은 그대로 둡니다.',
     '설정 파일들에서 transactional.id 가 겹치는 두 인스턴스를 찾고, 배포 기록에서 어느 쪽이 나중에 추가됐는지 보세요.',
     f"grep -H '^transactional.id' {K}/processor-*.properties\ncat {K}/deploy.log\n"
     f"new=$(tail -n 1 {K}/deploy.log | awk '{{print $3}}' | sed 's/^processor-//')\n"
     f"sed -i \"s/^transactional.id=.*/transactional.id=payments-tx-$new/\" {K}/processor-$new.properties\ngrep -H '^transactional.id' {K}/processor-*.properties\n\n"
     "# transactional.id 는 인스턴스가 재시작해도 같아야 한다(그래야 죽기 전 열려 있던 트랜잭션을 정리한다). 그래서 무작위 값이 아니라 인스턴스 이름처럼 고정된 값을 쓴다.\n"
     "# 설정을 복사해 인스턴스를 늘릴 때 이 값까지 복사되면 두 인스턴스가 서로를 계속 펜싱한다",
     pyrun(G3),
     [chk('새 인스턴스의 transactional.id 가 규칙대로다',
          f'[ -s /var/tmp/.lab_answer ] && n=$(sed -n 1p /var/tmp/.lab_answer) && [ "$({prop(K + "/processor-$n.properties", "transactional\\.id")})" = "payments-tx-$n" ] && [ "$(grep -cE "^[[:space:]]*transactional\\.id" {K}/processor-$n.properties)" = 1 ]'),
      chk('원래 인스턴스와 다른 설정은 그대로다',
          f'[ -s /var/tmp/.lab_answer ] && ok=1; for n in $(sed -n 2p /var/tmp/.lab_answer); do f={K}/processor-$n.properties; '
          f'[ "$n" = "$(sed -n 1p /var/tmp/.lab_answer)" ] || [ "$({prop("$f", "transactional\\.id")})" = "payments-tx-$n" ] || ok=0; '
          f'[ "$({prop("$f", "bootstrap\\.servers")})" = kafka-0.example.com:9094,kafka-1.example.com:9094,kafka-2.example.com:9094 ] && [ "$({prop("$f", "isolation\\.level")})" = read_committed ] && [ "$({prop("$f", "group\\.id")})" = settlement ] && [ "$({prop("$f", "enable\\.idempotence")})" = true ] || ok=0; done; [ $ok = 1 ]')])

# 4
b.nt('재시도 토픽 때문에 낡은 값이 남은 키',
     f'정산 컨슈머는 계좌(key)마다 이벤트의 값으로 상태를 **덮어씁니다**(버전 비교 없음). 처리에 실패한 이벤트는 막히지 않도록 재시도 토픽 `settlement-retry` 로 보내고, 약 30초 뒤 재시도 컨슈머가 처리합니다. 처리 기록은 `{K}/processing.log` 입니다(시각 순).\n\n'
     '같은 계좌의 이벤트는 버전 1, 2, 3… 순서로 원래 토픽에 들어왔습니다. 처리가 모두 끝난 지금, 상태가 **그 계좌의 마지막 버전이 아닌** 계좌 이름을 한 줄에 하나씩 `/tmp/stale.txt` 에 쓰세요.',
     '계좌마다 "로그에 나온 가장 큰 버전" 과 "마지막으로 APPLIED 된 버전" 을 비교해 보세요. 재시도된 이벤트가 같은 계좌의 다음 버전보다 늦게 적용됐는지가 핵심입니다.',
     f"grep -- '-> settlement-retry' {K}/processing.log\n"
     "awk '{ split($4, a, \"=\"); v = a[2] + 0; if (v > mx[$3]) mx[$3] = v }\n"
     "     $5 == \"APPLIED\" { split($4, a, \"=\"); last[$3] = a[2] + 0 }\n"
     f"     END {{ for (k in mx) if (last[k] != mx[k]) {{ sub(\"key=\", \"\", k); print k }} }}' {K}/processing.log | sort > /tmp/stale.txt\ncat /tmp/stale.txt\n\n"
     "# 재시도 토픽은 원래 토픽을 막지 않는 대신 같은 키의 순서를 깬다. 순서가 중요한 상태는 버전(또는 이벤트 시각)을 비교해 더 오래된 것은 버리게 하거나,\n"
     "# 키 하나가 재시도 중이면 그 키의 뒤 이벤트도 함께 재시도 쪽으로 보내 순서를 지킨다",
     pyrun(G4),
     [chk('계좌 이름을 한 줄에 하나씩 썼다', '[ -s /tmp/stale.txt ] && ! grep -qE "key=|version" /tmp/stale.txt'),
      chk('낡은 값이 남은 계좌 목록이 맞다', lines_eq('/tmp/stale.txt'))])

# 5
b.nt('DLQ 에서 다시 넣을 메시지 고르기',
     f'`{K}/dlq.txt` 는 DLQ 토픽 `payments.dlq` 를 `kafka-console-consumer --property print.headers=true --property print.key=true` 로 읽은 결과입니다. 줄마다 헤더(쉼표로 구분한 `이름:값`), 키, 값이 탭으로 나뉩니다. '
     f'헤더에 원래 토픽·파티션·오프셋과 실패한 예외가 있습니다.\n\n`{K}/replay-policy.txt` 의 규칙대로 다시 넣을 원본 메시지를 `파티션:오프셋` 꼴로 한 줄에 하나씩 `/tmp/replay.txt` 에 쓰세요. 이미 넣은 목록은 `{K}/replayed.txt` 입니다.',
     '헤더에서 파티션·오프셋·예외만 뽑아 보세요. 같은 오프셋 번호라도 파티션이 다르면 다른 메시지이고, DLQ 에 같은 원본이 두 번 들어 있을 수 있습니다.',
     f"cat {K}/replay-policy.txt\ncut -f1 {K}/dlq.txt | head -3\n"
     "awk -F'\\t' '{ n = split($1, h, \",\"); for (i = 1; i <= n; i++) { split(h[i], kv, \":\"); H[kv[1]] = kv[2] }\n"
     "             if (H[\"x-exception\"] ~ /SocketTimeoutException$|errors\\.TimeoutException$|GatewayUnavailableException$/) print H[\"x-original-partition\"] \":\" H[\"x-original-offset\"] }' "
     f"{K}/dlq.txt | sort -u | grep -vxF -f {K}/replayed.txt > /tmp/replay.txt\ncat /tmp/replay.txt\n\n"
     "# 일시적인 장애로 들어간 것만 다시 넣는다. 데이터가 잘못된 메시지는 다시 넣어도 또 실패해 DLQ 로 돌아온다.\n"
     "# 다시 넣어도 안전하려면 컨슈머가 같은 결제를 두 번 처리하지 않게(멱등) 되어 있어야 한다",
     pyrun(G5),
     [chk('파티션:오프셋 꼴로 썼다', '[ -s /tmp/replay.txt ] && ! grep . /tmp/replay.txt | tr -d " \\t" | grep -qvxE "[0-9]+:[0-9]+"'),
      chk('다시 넣을 메시지 목록이 맞다', lines_eq('/tmp/replay.txt'))])

b.choice('취소된 결과까지 처리하는 컨슈머',
         '정산 처리기는 트랜잭션으로 결과 토픽에 쓰고, 처리 중 오류가 나면 트랜잭션을 취소(abort)합니다. 그런데 결과 토픽을 읽는 알림 서비스가 취소된 결과까지 고객에게 보냈습니다. 알림 서비스 쪽에서 고칠 것은?',
         '컨슈머가 트랜잭션 결과를 어디까지 보느냐를 정하는 설정이 있습니다. 기본값이 무엇인지 떠올려 보세요.',
         ['isolation.level 을 read_committed 로 바꾼다', 'enable.auto.commit 을 false 로 바꾼다', 'auto.offset.reset 을 earliest 로 바꿔 처음부터 다시 읽는다', 'max.poll.records 를 1 로 줄이고 하나씩 처리한다'], 0,
         '컨슈머 기본값은 `isolation.level=read_uncommitted` 라 취소된 트랜잭션의 레코드도 받습니다. `read_committed` 로 바꾸면 확정된 것과 트랜잭션 밖에서 쓴 것만 받습니다. '
         '자동 커밋·오프셋 시작 위치·한 번에 받는 양은 취소된 레코드를 걸러 내지 못합니다. 쓰는 쪽만 트랜잭션을 써서는 exactly-once 가 되지 않고, 읽는 쪽 설정이 함께 맞아야 합니다.')

b.fill('멈춘 트랜잭션 끝내기',
       '프로듀서가 사라져 끝나지 않는 트랜잭션이 `payments` 0번 파티션의 오프셋 1200 에서 시작해 컨슈머를 막고 있습니다. 이 트랜잭션을 취소해 LSO 를 풀려고 합니다. 빈칸을 고르세요.',
       '트랜잭션을 "취소" 하는 하위 명령입니다.',
       'kafka-transactions --bootstrap-server kafka-0.example.com:9094 {0} --topic payments --partition 0 --start-offset 1200',
       ['abort', 'list', 'describe-producers', 'find-hanging'], [0],
       '`kafka-transactions ... abort --topic T --partition P --start-offset N` 은 그 오프셋에서 시작한 트랜잭션에 ABORT 표시를 써서 끝냅니다(KIP-664, Kafka 3.0 이상). '
       '`find-hanging` 은 이런 트랜잭션을 찾고, `describe-producers` 는 파티션에 쓰는 프로듀서와 열린 트랜잭션의 시작 오프셋을 보여 줍니다. `list` 는 트랜잭션 목록입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# 배치마다 시작 오프셋, 레코드 수(count), 프로듀서, 트랜잭션인지, 제어 배치인지만 본다. 제어 배치의 결과는 따로 본다
grep '^baseOffset' /srv/kafka/dump.txt | cut -d' ' -f1,2,5,6,11,12,17-20
grep endTxnMarker /srv/kafka/dump.txt | cut -d' ' -f2,3,14,15

# 제어 배치(isControl: true)를 뺀 count 를 모두 더하면 21 이다
echo 21 > /tmp/visible.txt

# ABORT 로 끝난 것은 producerId 4002(오프셋 17), producerId 4001(오프셋 26) 이다.
# 그 앞에 있는 같은 producerId 의 배치가 취소된 메시지다. 앞쪽에 그 프로듀서의 끝난 트랜잭션이 또 있으면 그 뒤부터만 센다
echo $(( 21 - (3 + 3 + 1) )) >> /tmp/visible.txt
cat /tmp/visible.txt

# 취소된 레코드도 로그에는 남아 오프셋을 차지한다. 그래서 read_committed 컨슈머의 오프셋은 받은 메시지 수보다 빨리 늘어난다.
# 트랜잭션으로 쓰는 프로듀서를 두었다면 읽는 쪽도 read_committed 여야 취소된 결과를 처리하지 않는다''',
    2: EX + '''# 배치마다 시작 오프셋, 프로듀서, 트랜잭션인지, 제어 배치인지만 본다. 제어 배치의 결과는 따로 본다
grep '^baseOffset' /srv/kafka/dump.txt | cut -d' ' -f1,2,11,12,17-20
grep endTxnMarker /srv/kafka/dump.txt | cut -d' ' -f2,3,14,15

# 트랜잭션 배치(isTransactional: true isControl: false)를 쓴 producerId 가운데, 뒤에 제어 배치가 없는 것이 아직 안 끝난 트랜잭션이다.
# 둘 이상이면 먼저 시작한 쪽이다. 그 트랜잭션의 첫 배치의 오프셋이 LSO 다

cat > /tmp/hung.txt <<'EOF'
4002
5
EOF

# 프로듀서가 트랜잭션을 연 채 죽거나 멈추면 transaction.timeout.ms 가 지나 코디네이터가 취소할 때까지 LSO 가 멈춘다.
# 그래도 끝나지 않는 트랜잭션은 kafka-transactions find-hanging 으로 찾고 abort 로 끝낸다''',
    3: EX + '''# 두 파일이 같은 transactional.id 를 쓴다. 배포 기록에서 어느 쪽이 나중에 더한 것인지 본다
grep -H '^transactional.id' /srv/kafka/processor-*.properties
cat /srv/kafka/deploy.log

# 나중에 더한 east-2 에 자기 이름을 붙인다
```edit /srv/kafka/processor-east-2.properties
-transactional.id=payments-tx-west-2
+transactional.id=payments-tx-east-2
```

grep -H '^transactional.id' /srv/kafka/processor-*.properties

# transactional.id 는 인스턴스가 재시작해도 같아야 한다(그래야 죽기 전 열려 있던 트랜잭션을 정리한다). 그래서 무작위 값이 아니라 인스턴스 이름처럼 고정된 값을 쓴다.
# 설정을 복사해 인스턴스를 늘릴 때 이 값까지 복사되면 두 인스턴스가 서로를 계속 펜싱한다''',
    4: EX + '''# 상태를 바꾼 것(APPLIED)만 계좌끼리 모아 본다. 같은 계좌 안에서는 일어난 순서다
grep APPLIED /srv/kafka/processing.log | sort -s -b -k3,3

# 계좌마다 맨 아래 줄이 지금 상태다. 그 버전보다 큰 버전이 위에 있으면, 늦게 온 재시도가 옛 값으로 덮은 것이다

cat > /tmp/stale.txt <<'EOF'
acct-24
acct-28
EOF

# 재시도 토픽은 원래 토픽을 막지 않는 대신 같은 키의 순서를 깬다. 순서가 중요한 상태는 버전(또는 이벤트 시각)을 비교해 더 오래된 것은 버리게 하거나,
# 키 하나가 재시도 중이면 그 키의 뒤 이벤트도 함께 재시도 쪽으로 보내 순서를 지킨다''',
    5: EX + '''cat /srv/kafka/replay-policy.txt /srv/kafka/replayed.txt

# 일시적인 장애로 들어온 것의 파티션과 오프셋만 본다. 같은 줄은 한 번만 나온다
grep -E 'SocketTimeoutException|errors.TimeoutException|GatewayUnavailableException' /srv/kafka/dlq.txt | cut -d, -f2,3 | sort -u

# replayed.txt 에 있는 것을 빼고 적는다

cat > /tmp/replay.txt <<'EOF'
0:18119
0:18266
2:18064
2:18316
3:18125
3:18126
3:18228
4:18059
4:18088
4:18194
5:18212
5:18217
EOF

# 일시적인 장애로 들어간 것만 다시 넣는다. 데이터가 잘못된 메시지는 다시 넣어도 또 실패해 DLQ 로 돌아온다.
# 다시 넣어도 안전하려면 컨슈머가 같은 결제를 두 번 처리하지 않게(멱등) 되어 있어야 한다''',
}, vi=[3])

if __name__ == '__main__':
    preview(b)
