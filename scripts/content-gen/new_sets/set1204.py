import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1204: 메시지 큐 단원 148(Kafka 운영) 실습. 1015 뒤에 둔다.
# 근거: 2026-12-15 미들웨어 나누기 뒤 메시지 큐 실습 비율이 낮다. 백로그 gap_middleware.md 17("Kafka 스키마·compaction 깊이 확장"),
#   현장 메모 정리의 "파티션은 늘리기만 됨"·재배치.
# 샌드박스 linux: Kafka 는 없다. 키 → 파티션은 Kafka 기본 파티셔너와 같은 계산(murmur2, Kafka 테스트 값으로 확인)을 하는 파이썬 스크립트로 직접 돌리고,
#   세그먼트는 진짜 파일(수정 시각)로, 나머지는 실제 명령 출력·JSON 을 읽고 쓰는 방식이다(1015·1200 과 같은 방식).
#   값은 실행마다 무작위이고 정답은 /var/tmp/.lab_answer 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다).
# 비교한 세트: 67(퀴즈: ISR·acks·min.insync·순차 재시작·보관 정책 개념), 89(lag 합계·ISR 모자람·커넥터 오타·retention.ms 계산, 파티션 늘릴 때 주의 퀴즈),
#   1015(노는 컨슈머·핫 파티션·되돌리기 건수·따라잡는 시간·프로듀서), 1200(디스크 먹는 토픽·찰 시각·지워진 메시지), 1202(내부 토픽 cleanup.policy),
#   1007(선호 리더로 돌아오지 않은 리더), 1110(CRC32 로 고른 파티션 검사). 겹치지 않게: 파티션을 늘리면 실제로 어느 키가 옮겨지는지 계산,
#   compaction 뒤 남는 키와 tombstone, 보관 기간이 세그먼트 단위로 지우는 것, 브로커를 빼는 재배치 JSON, 재배치에 걸리는 시간(throttle).

K = "/srv/kafka"
PREP = f"rm -rf {K} /tmp/*.txt /tmp/*.json /var/tmp/.lab_answer; mkdir -p {K}"


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


def first_line(f, n=1):
    return f'[ -s /var/tmp/.lab_answer ] && [ "$(grep . {f} | sed -n {n}p | tr -d " \\t")" = "$(sed -n {n}p /var/tmp/.lab_answer)" ]'


def same_sorted(f):
    return '[ -s /var/tmp/.lab_answer ] && [ "$(tr -s " \\t\\n" "\\n" < ' + f + ' | grep . | sort | tr "\\n" " ")" = "$(tr -s " \\t\\n" "\\n" < /var/tmp/.lab_answer | grep . | sort | tr "\\n" " ")" ]'


# 1: 파티션을 늘리면 옮겨지는 키
PARTITIONER = '''#!/usr/bin/env python3
# Kafka 기본 파티셔너가 키로 파티션을 고르는 계산과 같다: murmur2(키 바이트) 의 양수 값 % 파티션 수
# 사용법: partitioner.py 키 파티션수
import sys


def murmur2(data):
    m, r = 0x5bd1e995, 24
    h = (0x9747b28c ^ len(data)) & 0xffffffff
    n4 = len(data) // 4
    for i in range(n4):
        k = data[i * 4] | (data[i * 4 + 1] << 8) | (data[i * 4 + 2] << 16) | (data[i * 4 + 3] << 24)
        k = (k * m) & 0xffffffff
        k ^= k >> r
        k = (k * m) & 0xffffffff
        h = (h * m) & 0xffffffff
        h ^= k
    rest = len(data) % 4
    base = n4 * 4
    if rest == 3:
        h ^= data[base + 2] << 16
    if rest >= 2:
        h ^= data[base + 1] << 8
    if rest >= 1:
        h ^= data[base]
        h = (h * m) & 0xffffffff
    h ^= h >> 13
    h = (h * m) & 0xffffffff
    h ^= h >> 15
    return h


if __name__ == '__main__':
    key, n = sys.argv[1], int(sys.argv[2])
    print((murmur2(key.encode()) & 0x7fffffff) % n)
'''
S1 = PREP + '; ' + put(f'{K}/partitioner.py', PARTITIONER) + f'; chmod +x {K}/partitioner.py; python3 - <<\'PYEOF\'\n' + r'''import random, sys
sys.path.insert(0, '/srv/kafka'); from partitioner import murmur2
p = lambda k, n: (murmur2(k.encode()) & 0x7fffffff) % n
while True:
    a = random.choice([3, 4, 6]); b = a + random.choice([2, 3, 4])
    keys = sorted({'order-%05d' % random.randint(10000, 99999) for _ in range(12)})
    moved = [k for k in keys if p(k, a) != p(k, b)]
    if 0 < len(moved) < len(keys):
        break
open('/srv/kafka/plan.txt', 'w').write(
    '[작업 계획] orders 토픽 파티션 늘리기\n'
    '- 지금 파티션 수: %d\n- 늘린 뒤 파티션 수: %d\n- 명령: kafka-topics --bootstrap-server kafka-0:9092 --alter --topic orders --partitions %d\n'
    '- 프로듀서는 주문 번호를 키로 보낸다(기본 파티셔너)\n' % (a, b, b))
open('/srv/kafka/keys.txt', 'w').write('\n'.join(keys) + '\n')
open('/var/tmp/.lab_answer', 'w').write('\n'.join(moved) + '\n')
PYEOF'''

# 2: compaction 뒤 남는 키와 값
S2 = PREP + "; awk '" + r'''
BEGIN{ srand(); f="/srv/kafka/user-profile.txt"; split("free silver gold", pl, " "); nk=6+int(rand()*3); n=0;
  for(i=1;i<=nk;i++) u[i]=sprintf("user-%d", 100+int(rand()*900)+i*1000);
  # 모든 키를 한 번 넣고, 그 뒤로 무작위로 바꾸거나 지운다. 지운 키를 다시 넣는 경우와 마지막이 지우기인 경우를 꼭 만든다
  for(i=1;i<=nk;i++){ v[n]=pl[1+int(rand()*3)]; k[n]=u[i]; n++ }
  for(j=0;j<18;j++){ i=1+int(rand()*nk); k[n]=u[i]; v[n]=(rand()<0.2)? "null" : pl[1+int(rand()*3)]; n++ }
  k[n]=u[1]; v[n]="null"; n++; k[n]=u[1]; v[n]="gold"; n++;
  k[n]=u[2]; v[n]="silver"; n++; k[n]=u[2]; v[n]="null"; n++;
  base=4000+int(rand()*3000);
  for(x=0;x<n;x++){ printf "Offset:%d\t%s\t%s\n", base+x, k[x], (v[x]=="null")? "null" : "plan=" v[x] > f; last[k[x]]=v[x] }
  for(i=1;i<=nk;i++) if(last[u[i]]!="null") print u[i] " plan=" last[u[i]] > "/var/tmp/.lab_answer" }' '''

# 3: 보관 기간이 지나 지워질 세그먼트. 파일 수정 시각을 세그먼트의 가장 늦은 메시지 시각으로 본다
S3 = PREP + r'''; D=/srv/kafka/data/clicks-0; mkdir -p $D; now=$(date +%s); days=$(( 2 + $(od -An -N1 -tu1 /dev/urandom) % 4 ))
ret=$(( days * 86400000 )); cut=$(( now - days * 86400 )); n=$(( 6 + $(od -An -N1 -tu1 /dev/urandom) % 4 )); del=$(( 2 + $(od -An -N1 -tu1 /dev/urandom) % (n - 3) ))
cat > /srv/kafka/clicks-config.txt <<EOF
Dynamic configs for topic clicks are:
  retention.ms=$ret sensitive=false synonyms={DYNAMIC_TOPIC_CONFIG:retention.ms=$ret, DEFAULT_CONFIG:log.retention.hours=168}
EOF
off=0; first=
for i in $(seq 1 $n); do
  name=$(printf '%020d' $off)
  if [ $i -le $del ]; then t=$(( cut - (del - i + 1) * 9000 - 3600 )); else t=$(( cut + (i - del) * 9000 + 3600 )); [ -z "$first" ] && first=$off; fi
  [ $i = $n ] && t=$(( now - 120 ))
  head -c $(( 2000 + $(od -An -N2 -tu2 /dev/urandom) % 3000 )) /dev/zero > $D/$name.log; : > $D/$name.index; : > $D/$name.timeindex
  touch -d @$t $D/$name.log $D/$name.index $D/$name.timeindex
  off=$(( off + 30000 + $(od -An -N2 -tu2 /dev/urandom) ))
done
printf '%s\n%s\n' $first $del > /var/tmp/.lab_answer'''

# 4: 브로커 4 를 빼는 재배치 JSON
S4 = PREP + f"; python3 - <<'PYEOF'\n" + r'''import json, random
cur = []
for t, n in (('payments', 8), ('refunds', 3)):
    for p in range(n):
        r = random.sample([1, 2, 3, 4], 3)
        if p in (1, 4) and 4 not in r:
            r[random.randrange(3)] = 4
        cur.append({"topic": t, "partition": p, "replicas": r, "log_dirs": ["any"] * 3})
if not any(c["replicas"][0] == 4 for c in cur):
    r = cur[1]["replicas"]; r.remove(4); r.insert(0, 4)  # 선호 리더가 4 인 파티션도 하나는 둔다
open('/srv/kafka/current.json', 'w').write(json.dumps({"version": 1, "partitions": cur}, separators=(',', ':')) + '\n')
open('/var/tmp/.lab_current.json', 'w').write(json.dumps({"version": 1, "partitions": cur}, separators=(',', ':')) + '\n')  # 채점용 사본(학습자가 current.json 을 고쳐도 기대값은 그대로)
PYEOF'''


def reassign_check(cond):
    return ("python3 -c 'import json\n"
            "cur={(c[\"topic\"],c[\"partition\"]):c[\"replicas\"] for c in json.load(open(\"/var/tmp/.lab_current.json\"))[\"partitions\"]}\n"
            "d=json.load(open(\"/tmp/reassign.json\")); ps=d[\"partitions\"]; new={(c[\"topic\"],c[\"partition\"]):c for c in ps}\n"
            f"ok={cond}\n"
            "raise SystemExit(0 if ok else 1)'")


# 5: 브로커 4 에 있는 payments 복제본을 옮기는 데 걸리는 시간
S5 = PREP + f"; python3 - <<'PYEOF'\n" + r'''import json, random, math
parts, tot = [], 0
for t, n in (('payments', 8), ('audit', 4)):
    for p in random.sample(range(n), random.randint(2, 4) if t == 'payments' else 2):
        size = random.randint(3, 40) * 1073741824 + random.randint(0, 999999999)
        parts.append({"partition": "%s-%d" % (t, p), "size": size, "offsetLag": 0, "isFuture": False})
        if t == 'payments':
            tot += size
random.shuffle(parts)
mb = random.choice([50, 80, 100, 120])
out = {"version": 1, "brokers": [{"broker": 4, "logDirs": [{"logDir": "/var/lib/kafka/data", "error": None, "partitions": parts}]}]}
open('/srv/kafka/log-dirs.txt', 'w').write('Querying brokers for log directories information\nReceived log directory information from brokers 4\n' + json.dumps(out, separators=(',', ':')) + '\n')
open('/srv/kafka/plan.txt', 'w').write('[작업 계획] 브로커 4 의 payments 복제본을 브로커 5 로 옮긴다 (audit 은 이번에 옮기지 않는다)\n'
    '- 명령: kafka-reassign-partitions --bootstrap-server kafka-0:9092 --reassignment-json-file reassign.json --execute --throttle %d\n'
    '- --throttle 은 초당 바이트다. 브로커 5 는 이 속도로만 받는다고 본다\n' % (mb * 1000000))
open('/var/tmp/.lab_answer', 'w').write('%d\n' % math.ceil(tot / (mb * 1000000) / 60))
PYEOF'''

b = SetBuilder(1204, 'Kafka 운영 손연습 2: 파티션을 늘리면 옮겨지는 키, compaction 과 tombstone, 세그먼트 단위 보관, 브로커를 빼는 재배치와 걸리는 시간',
               '퀴즈 67 과 실습 89·1015 에서 다룬 Kafka 운영을 한 걸음 더 들어갑니다. 이 실습 환경에는 Kafka 가 없어서, 키로 파티션을 고르는 계산은 Kafka 기본 파티셔너와 같은 스크립트로 직접 돌리고, '
               '세그먼트 파일·명령 출력·재배치 JSON 을 읽고 씁니다.',
               'linux', '메시지 큐', 148, 113, '🗂️',
               [{"title": "Kafka: Log Compaction", "url": "https://kafka.apache.org/documentation/#compaction"},
                {"title": "Kafka: Topic configs (retention.ms, segment.ms, delete.retention.ms)", "url": "https://kafka.apache.org/documentation/#topicconfigs"},
                {"title": "Kafka: Expanding your cluster (reassign partitions)", "url": "https://kafka.apache.org/documentation/#basic_ops_cluster_expansion"},
                {"title": "Kafka: Limiting bandwidth usage during data migration", "url": "https://kafka.apache.org/documentation/#rep-throttle"}], 1204)
b.use_case = '파티션을 늘리거나 보관 설정을 바꾸거나 브로커를 교체하기 전에, 순서가 깨질 키·지워질 데이터·재배치 계획과 걸리는 시간을 미리 따질 수 있어요.'

# 1
b.nt('파티션을 늘리면 옮겨지는 키',
     f'처리량이 모자라 `orders` 토픽의 파티션을 늘리려 합니다. 계획은 `{K}/plan.txt`, 지금 처리 중인 주문 번호(키)는 `{K}/keys.txt` 에 있습니다. '
     f'`python3 {K}/partitioner.py 키 파티션수` 는 Kafka 기본 파티셔너와 같은 계산으로 그 키가 갈 파티션 번호를 알려 줍니다.\n\n'
     '파티션을 늘린 뒤 **다른 파티션으로 가게 되는 키**를 한 줄에 하나씩 `/tmp/moved.txt` 에 쓰세요. 이 키들은 늘리기 전에 보낸 메시지와 뒤에 보낸 메시지가 다른 파티션에 있어 순서가 뒤바뀔 수 있습니다.',
     '키마다 지금 파티션 수와 늘린 뒤 파티션 수로 두 번 돌려 결과가 다른 키만 고르세요. `while read k; do ...; done < 파일` 로 한 줄씩 돌릴 수 있습니다.',
     f"cat {K}/plan.txt\na=$(sed -n 's/^- 지금 파티션 수: //p' {K}/plan.txt); b=$(sed -n 's/^- 늘린 뒤 파티션 수: //p' {K}/plan.txt)\n"
     f"while read k; do [ \"$(python3 {K}/partitioner.py $k $a)\" = \"$(python3 {K}/partitioner.py $k $b)\" ] || echo $k; done < {K}/keys.txt > /tmp/moved.txt\ncat /tmp/moved.txt\n\n"
     "# 키 → 파티션은 '해시 % 파티션 수' 라서 파티션 수가 바뀌면 많은 키의 파티션이 바뀐다. Kafka 는 기존 메시지를 옮기지 않는다.\n"
     "# 순서가 중요한 토픽은 처음부터 파티션을 넉넉히 만들거나, 늘릴 때 프로듀서를 멈추고 기존 파티션을 다 소비한 뒤 다시 보낸다",
     S1,
     [chk('/tmp/moved.txt 를 썼다', '[ -s /tmp/moved.txt ]'),
      chk('옮겨지는 키를 모두, 그것만 골랐다', same_sorted('/tmp/moved.txt'))])

# 2
b.nt('compaction 뒤 남는 키',
     f'회원 등급을 담는 `user-profile` 토픽은 `cleanup.policy=compact` 입니다. 키는 회원 ID, 값은 등급이고, 값이 `null` 인 메시지는 그 키를 지운다는 표시(tombstone)입니다. '
     f'`kafka-console-consumer ... --from-beginning --property print.offset=true --property print.key=true` 로 받은 지금까지의 메시지가 `{K}/user-profile.txt` 에 있습니다.\n\n'
     'compaction 이 끝까지 돌고 tombstone 을 남겨 두는 시간(`delete.retention.ms`)도 지났다고 할 때, 토픽에 남는 키와 그 값을 `키 값` 꼴(예: `user-1234 plan=gold`)로 한 줄에 하나씩 `/tmp/compacted.txt` 에 쓰세요.',
     'compaction 은 키마다 가장 나중(오프셋이 가장 큰) 메시지만 남깁니다. 그 마지막 메시지가 tombstone 이면 시간이 지난 뒤 키 자체가 사라집니다. awk 배열에 키별로 마지막 값을 덮어쓰면 됩니다.',
     f"awk -F'\\t' '{{v[$2]=$3}} END {{for (k in v) if (v[k] != \"null\") print k, v[k]}}' {K}/user-profile.txt | sort > /tmp/compacted.txt\ncat /tmp/compacted.txt\n\n"
     "# compaction 은 '키마다 최신 값' 을 보장할 뿐, 옛 값이 바로 사라지지는 않는다(활성 세그먼트는 정리하지 않고, min.cleanable.dirty.ratio 를 넘어야 돈다).\n"
     "# tombstone 은 delete.retention.ms 동안 남아 있어, 늦게 읽는 컨슈머도 '지워졌다' 를 볼 수 있다. 지운 뒤 다시 넣은 키는 새 값으로 남는다",
     S2,
     [chk('/tmp/compacted.txt 를 썼다', '[ -s /tmp/compacted.txt ]'),
      chk('남는 키와 값이 맞다',
          '[ -s /var/tmp/.lab_answer ] && [ "$(grep . /tmp/compacted.txt | tr -s " \\t" " " | sed "s/^ //; s/ $//" | sort | tr "\\n" "|")" = "$(sort /var/tmp/.lab_answer | tr "\\n" "|")" ]')])

# 3
b.nt('보관 기간은 세그먼트 단위로 지운다',
     f'`clicks` 토픽 0번 파티션의 데이터 디렉터리가 `{K}/data/clicks-0` 에 있습니다. 파일 이름의 숫자는 그 세그먼트의 첫 오프셋(base offset)입니다. 토픽 설정은 `{K}/clicks-config.txt` 에 있습니다. '
     '이 실습에서는 `.log` 파일의 수정 시각을 그 세그먼트에 든 **가장 늦은 메시지의 시각**으로 봅니다.\n\n'
     '지금 보관 기간 점검이 돈다면, 지워진 뒤 이 파티션에서 읽을 수 있는 가장 오래된 오프셋(log start offset)을 `/tmp/retention.txt` 첫 줄에, 지워지는 세그먼트 수를 둘째 줄에 쓰세요. '
     '앞자리 0 은 빼고 숫자로 씁니다.',
     'Kafka 는 메시지 하나하나가 아니라 세그먼트 통째로 지웁니다. 세그먼트 안의 **가장 늦은** 메시지까지 보관 기간을 넘겨야 지울 수 있습니다. '
     '`ls -l --time-style=+%s` 는 수정 시각을 초로 보여 주고, `date +%s` 는 지금 시각(초)입니다. retention.ms 는 밀리초입니다.',
     f"cat {K}/clicks-config.txt\nret=$(grep -o 'retention.ms=[0-9]*' {K}/clicks-config.txt | head -1 | cut -d= -f2)\ncut=$(( $(date +%s) - ret / 1000 ))\n"
     f"ls -l --time-style=+%s {K}/data/clicks-0/*.log\n"
     f"ls -l --time-style=+%s {K}/data/clicks-0/*.log | awk -v c=$cut '{{n=split($7,p,\"/\"); o=p[n]; sub(/\\.log$/,\"\",o); if ($6 < c) d++; else if (s==\"\") s=o+0}} END {{print s; print d+0}}' > /tmp/retention.txt\ncat /tmp/retention.txt\n\n"
     "# 그래서 메시지는 retention.ms 보다 오래 남을 수 있다(세그먼트가 닫히고, 그 안의 마지막 메시지까지 기간이 지나야 한다).\n"
     "# 드물게 쓰는 토픽은 segment.ms(기본 7일)마다 세그먼트를 닫으므로, 보관 기간을 짧게 잡았다면 segment.ms 도 함께 줄인다",
     S3,
     [chk('/tmp/retention.txt 가 두 줄이다', '[ "$(grep -c . /tmp/retention.txt)" = 2 ]'),
      chk('남는 가장 오래된 오프셋이 맞다', first_line('/tmp/retention.txt', 1)),
      chk('지워지는 세그먼트 수가 맞다', first_line('/tmp/retention.txt', 2))])

# 4
b.nt('브로커를 빼는 재배치 계획 쓰기',
     f'브로커 4 를 장비 교체로 빼고, 새 브로커 5 가 그 자리를 맡습니다. 지금 복제본 배치(`kafka-reassign-partitions --generate` 가 보여 준 Current partition replica assignment)가 `{K}/current.json` 에 있습니다.\n\n'
     '`--execute` 에 넘길 재배치 계획을 `/tmp/reassign.json` 에 쓰세요. 조건은 이렇습니다.\n'
     '- 모든 파티션을 담고, `version` 은 1 입니다.\n'
     '- 복제본 목록에서 **브로커 4 만 5 로** 바꾸고, 나머지 브로커와 **목록의 순서**(첫 번째가 선호 리더)는 그대로 둡니다.\n'
     '- `log_dirs` 를 둔다면 복제본 수와 길이가 같아야 합니다.',
     '`python3 -m json.tool 파일` 로 보기 좋게 펼쳐 보세요. 복제본 목록 안의 값만 바꾸는 방법을 찾으세요. 짧은 파이썬은 `python3 -c \'코드\'` 로 바로 실행할 수 있습니다.',
     f"python3 -m json.tool {K}/current.json | head -20\npython3 -c '\nimport json\nd = json.load(open(\"{K}/current.json\"))\n"
     "for p in d[\"partitions\"]:\n    p[\"replicas\"] = [5 if r == 4 else r for r in p[\"replicas\"]]\njson.dump(d, open(\"/tmp/reassign.json\", \"w\"))\n'\n"
     "python3 -m json.tool /tmp/reassign.json | grep -c '\"partition\"'\n\n"
     "# 실제로는 이 파일로 --execute 한 뒤 --verify 로 끝났는지 확인한다. 선호 리더가 4 였던 파티션은 5 가 선호 리더가 된다.\n"
     "# --generate 가 제안하는 계획은 복제본을 많이 섞어 옮기는 양이 커질 수 있어, 바꿀 브로커만 바꾼 계획을 직접 쓰는 경우가 많다",
     S4,
     [chk('/tmp/reassign.json 이 올바른 JSON 이다', 'python3 -m json.tool /tmp/reassign.json > /dev/null'),
      chk('version 이 1 이고 모든 파티션을 담았다', reassign_check('d.get("version")==1 and len(ps)==len(new)==len(cur) and set(new)==set(cur)')),
      chk('브로커 4 만 5 로 바뀌고 순서는 그대로다', reassign_check('set(new)==set(cur) and all(new[k]["replicas"]==[5 if r==4 else r for r in cur[k]] for k in cur)')),
      chk('log_dirs 를 두었다면 길이가 맞다', reassign_check('all(len(c.get("log_dirs", c["replicas"]))==len(c["replicas"]) for c in ps)'))])

# 5
b.nt('재배치에 걸리는 시간 어림하기',
     f'앞 문제처럼 브로커 4 의 `payments` 복제본을 브로커 5 로 옮깁니다. 작업 계획(throttle 값 포함)은 `{K}/plan.txt`, 브로커 4 의 `kafka-log-dirs --describe --broker-list 4` 결과는 `{K}/log-dirs.txt` 에 있습니다. '
     '`size` 는 파티션 복제본의 바이트 수입니다.\n\n'
     '`payments` 복제본을 모두 옮기는 데 걸리는 시간을 분 단위로, 소수점은 **올려서** 정수로 `/tmp/minutes.txt` 에 쓰세요. 옮기는 동안 새로 들어오는 메시지는 생각하지 않습니다.',
     '마지막 줄이 JSON 입니다. 파티션 이름이 `payments-` 로 시작하는 것의 size 만 더하고, throttle(초당 바이트)로 나눠 초를 구한 뒤 60 으로 나눕니다. 올림은 `math.ceil` 을 쓰면 됩니다.',
     f"cat {K}/plan.txt\nt=$(grep -o -- '--throttle [0-9]*' {K}/plan.txt | awk '{{print $2}}')\n"
     f"tail -1 {K}/log-dirs.txt | python3 -c '\nimport json, sys, math\nd = json.load(sys.stdin)\n"
     "s = sum(p[\"size\"] for b in d[\"brokers\"] for l in b[\"logDirs\"] for p in l[\"partitions\"] if p[\"partition\"].startswith(\"payments-\"))\n"
     "print(math.ceil(s / int(sys.argv[1]) / 60))\n' $t > /tmp/minutes.txt\ncat /tmp/minutes.txt\n\n"
     "# throttle 이 없으면 복제 트래픽이 디스크·네트워크를 다 써서 서비스 요청이 느려진다. 너무 낮으면 새 메시지 유입을 못 따라가 끝나지 않는다.\n"
     "# 끝나면 --verify 를 돌려야 걸어 둔 throttle 설정이 지워진다",
     S5,
     [chk('/tmp/minutes.txt 에 숫자를 썼다', 'grep -qxE "[0-9]+" /tmp/minutes.txt'),
      chk('걸리는 시간이 맞다', first_line('/tmp/minutes.txt', 1))])

b.choice('tombstone 을 바로 지우지 않는 이유',
         'compact 토픽에서 키를 지우려고 값이 null 인 메시지(tombstone)를 보냈습니다. compaction 이 돈 뒤에도 tombstone 이 `delete.retention.ms` 동안 남아 있는 이유로 맞는 것은?',
         '그 키를 읽어 자기 저장소에 반영하는 쪽을 생각해 보세요.',
         ['늦게 읽는 컨슈머도 그 키가 지워졌다는 것을 보게 하려고',
          '지운 키를 나중에 되살릴 수 있게 옛 값을 보관하려고',
          '리더가 바뀌면 팔로워가 옛 값을 복구하는 데 쓰려고',
          'compaction 이 같은 키를 두 번 정리하지 않게 표시하려고'], 0,
         'tombstone 이 바로 사라지면, 잠시 멈췄다가 다시 읽는 컨슈머는 지우기를 못 보고 옛 값을 계속 들고 있게 됩니다. 그래서 delete.retention.ms(기본 1일) 동안 남겨 둡니다. '
         'tombstone 에는 옛 값이 없어 되살릴 수 없고, 복제·compaction 표시와는 관계없습니다. 컨슈머가 이 시간보다 오래 멈추면 지우기를 놓칠 수 있습니다.')

b.fill('재배치가 끝났는지 확인하기',
       '`kafka-reassign-partitions ... --execute --throttle 50000000` 으로 재배치를 시작했습니다. 끝났는지 확인하고, 끝났으면 걸어 둔 throttle 설정도 지우는 명령의 빈칸을 고르세요.',
       '같은 JSON 파일을 넘깁니다.',
       'kafka-reassign-partitions --bootstrap-server kafka-0:9092 --reassignment-json-file reassign.json --{0}',
       ['verify', 'generate', 'execute', 'cancel'], [0],
       '`--verify` 는 파티션마다 재배치가 끝났는지 보여 주고, 모두 끝났으면 throttle 설정을 지웁니다. 끝난 뒤 verify 를 돌리지 않으면 throttle 이 남아 이후 복제가 계속 느립니다. '
       '`--generate` 는 계획만 만들고, `--execute` 는 시작, `--cancel` 은 진행 중인 재배치를 되돌립니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cat /srv/kafka/plan.txt

# 키마다 파티션이 3개일 때와 5개일 때 갈 번호를 나란히 본다
for k in $(cat /srv/kafka/keys.txt); do echo "$k $(python3 /srv/kafka/partitioner.py $k 3) $(python3 /srv/kafka/partitioner.py $k 5)"; done

# 두 번호가 다른 키를 적는다
cat > /tmp/moved.txt <<'EOF'
order-10690
order-14561
order-33043
order-57016
order-79762
order-80743
order-82082
order-87436
EOF

# 키 → 파티션은 '해시 % 파티션 수' 라서 파티션 수가 바뀌면 많은 키의 파티션이 바뀐다. Kafka 는 기존 메시지를 옮기지 않는다.
# 순서가 중요한 토픽은 처음부터 파티션을 넉넉히 만들거나, 늘릴 때 프로듀서를 멈추고 기존 파티션을 다 소비한 뒤 다시 보낸다''',
    2: EX + '''# 키(둘째 칸)끼리 모으되, 같은 키 안에서는 원래 순서를 지킨다(-s)
sort -s -k2,2 /srv/kafka/user-profile.txt

# 키마다 맨 아래 줄이 남는 값이다. 그 값이 null 이면 지워진 키라 적지 않는다

cat > /tmp/compacted.txt <<'EOF'
user-1127 plan=gold
user-3114 plan=free
user-4102 plan=gold
user-5938 plan=silver
user-6209 plan=gold
user-7948 plan=gold
EOF

# compaction 은 '키마다 최신 값' 을 보장할 뿐, 옛 값이 바로 사라지지는 않는다(활성 세그먼트는 정리하지 않고, min.cleanable.dirty.ratio 를 넘어야 돈다).
# tombstone 은 delete.retention.ms 동안 남아 있어, 늦게 읽는 컨슈머도 '지워졌다' 를 볼 수 있다. 지운 뒤 다시 넣은 키는 새 값으로 남는다''',
    3: EX + '''# 보관 기간은 retention.ms 밀리초, 곧 172800초다. 지금부터 그만큼 앞의 시각을 구한다
cat /srv/kafka/clicks-config.txt
date -d '-172800 seconds' '+%F %T'

# 세그먼트마다 마지막 메시지의 시각을 본다. 위 시각보다 이른 것이 지워진다
ls -l --time-style='+%F %T' /srv/kafka/data/clicks-0/*.log

# 지워지지 않는 첫 파일의 이름(앞자리 0 은 뺀다)과, 지워지는 파일 수를 적는다
cat > /tmp/retention.txt <<'EOF'
179601
3
EOF

# 그래서 메시지는 retention.ms 보다 오래 남을 수 있다(세그먼트가 닫히고, 그 안의 마지막 메시지까지 기간이 지나야 한다).
# 드물게 쓰는 토픽은 segment.ms(기본 7일)마다 세그먼트를 닫으므로, 보관 기간을 짧게 잡았다면 segment.ms 도 함께 줄인다''',
    4: '''python3 -m json.tool /srv/kafka/current.json | head -20

# 목록 안의 4 는 맨 앞([4,), 가운데(,4,), 맨 뒤(,4])에 있다. 세 꼴만 바꾸면 "partition":4 는 그대로다
sed 's/\\[4,/[5,/g; s/,4,/,5,/g; s/,4]/,5]/g' /srv/kafka/current.json > /tmp/reassign.json

# 바꾸기 전과 뒤의 목록을 견준다
grep -oE '"replicas":[^]]*]' /srv/kafka/current.json
grep -oE '"replicas":[^]]*]' /tmp/reassign.json

# 실제로는 이 파일로 --execute 한 뒤 --verify 로 끝났는지 확인한다. 선호 리더가 4 였던 파티션은 5 가 선호 리더가 된다.
# --generate 가 제안하는 계획은 복제본을 많이 섞어 옮기는 양이 커질 수 있어, 바꿀 브로커만 바꾼 계획을 직접 쓰는 경우가 많다''',
    5: EX + '''# --throttle 뒤의 숫자가 1초에 옮기는 바이트 수다
cat /srv/kafka/plan.txt

# payments 파티션의 크기만 본다(audit 은 옮기지 않는다)
grep -oE '"payments-[0-9]+","size":[0-9]+' /srv/kafka/log-dirs.txt

awk 'BEGIN { print (41004362805 + 6451469024 + 15812803553 + 14529149584) / 120000000 / 60 }'

# 소수점 아래가 있으면 올린다
echo 11 > /tmp/minutes.txt

# throttle 이 없으면 복제 트래픽이 디스크·네트워크를 다 써서 서비스 요청이 느려진다. 너무 낮으면 새 메시지 유입을 못 따라가 끝나지 않는다.
# 끝나면 --verify 를 돌려야 걸어 둔 throttle 설정이 지워진다''',
})

if __name__ == '__main__':
    preview(b)
