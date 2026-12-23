import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1206: 메시지 큐 단원 148(Kafka 운영) 실습 — 보안(SASL·ACL·브로커 인증서)과 스키마 레지스트리 호환성. 1204 뒤에 둔다.
# 근거: 2026-12-15 미들웨어 나누기 뒤 메시지 큐 실습 비율이 낮다. 백로그 gap_middleware.md 17("Kafka 스키마·compaction 깊이 확장")의 스키마 쪽,
#   분야 안에 Kafka 보안(SASL·ACL)을 다룬 문제가 하나도 없다(로컬 DB 에서 SASL·kafka-acls·Schema Registry 검색 0건).
# 샌드박스 linux: Kafka·Schema Registry 는 없다. 설정 파일·`kafka-acls --list` 출력·등록 오류 로그를 읽고 고치는 방식이다(1015·1200·1204 와 같은 방식).
#   브로커 인증서는 setup 이 진짜 openssl 로 만들고, 학습자도 진짜 openssl 로 확인한다. 스키마는 진짜 JSON(.avsc) 파일이다.
#   값은 실행마다 무작위이고 정답은 /var/tmp/.lab_answer 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다).
# 비교한 세트: 67(퀴즈: ISR·acks·advertised.listeners·순차 재시작), 89(lag·ISR·커넥터 오타·retention), 1015(노는 컨슈머·핫 파티션·되돌리기·
#   프로듀서 acks·멱등), 1204(파티션 늘리기·compaction·세그먼트·재배치), 1200(없는 토픽·디스크·리밸런싱·지워진 메시지), 1202(Connect),
#   1205(RabbitMQ 소비 전용 권한 정규식 — 다른 브로커·다른 권한 모델), 566(네트워크 분야 TLS 기초). 새 각도: 리스너별 보안 프로토콜과
#   SASL 메커니즘에 맞춘 클라이언트 설정, ACL 의 LITERAL·PREFIXED·DENY 로 실제 읽을 수 있는 사용자 판정, 브로커 인증서 SAN 과 광고 주소,
#   BACKWARD 호환성을 깨는 스키마 변경 찾기와 기본값으로 고치기.

K = "/srv/kafka"
S = "/srv/schema"
PREP = f"rm -rf {K} {S} /tmp/*.txt /var/tmp/.lab_answer /var/tmp/.lab_*; mkdir -p {K} {S}"


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


def pyrun(code):
    return PREP + "; " + put('/var/tmp/.g.py', code) + ' && python3 /var/tmp/.g.py; rc=$?; rm -f /var/tmp/.g.py; [ $rc = 0 ]'


def prop(path, key):
    # 같은 키가 여러 번 있으면 마지막 값이 쓰인다
    return f"grep -E '^[[:space:]]*{key}[[:space:]]*=' {path} | tail -n 1 | sed 's/^[^=]*=//; s/[[:space:]]//g'"


def same_lines(f):
    # 줄 순서와 상관없이 정답 목록과 같은지 (빈 줄·앞뒤 공백 무시)
    return f'[ -s /var/tmp/.lab_answer ] && [ -s {f} ] && [ "$(sed "s/[[:space:]]//g" {f} | grep . | sort | tr "\\n" " ")" = "$(sort /var/tmp/.lab_answer | tr "\\n" " ")" ]'


# 1: 앱이 붙는 리스너의 보안 프로토콜·SASL 메커니즘과 다른 클라이언트 설정
G1 = r'''
import random
proto = random.choice(['SASL_SSL', 'SASL_PLAINTEXT']); mech = random.choice(['SCRAM-SHA-256', 'SCRAM-SHA-512'])
wrong = 'SASL_PLAINTEXT' if proto == 'SASL_SSL' else 'SASL_SSL'
pw = ''.join(random.choice('abcdefghjkmnpqrstuvwxyz23456789') for _ in range(12))
open('/srv/kafka/server.properties', 'w').write(f"""# kafka-0 브로커 설정 (일부)
node.id=0
process.roles=broker
listeners=INTERNAL://:9092,CLIENT://:9094
advertised.listeners=INTERNAL://kafka-0.example.com:9092,CLIENT://kafka-0.example.com:9094
listener.security.protocol.map=INTERNAL:SASL_PLAINTEXT,CLIENT:{proto}
inter.broker.listener.name=INTERNAL
sasl.enabled.mechanisms={mech}
sasl.mechanism.inter.broker.protocol={mech}
ssl.keystore.location=/etc/kafka/kafka-0.keystore.jks
authorizer.class.name=org.apache.kafka.metadata.authorizer.StandardAuthorizer
""")
open('/srv/kafka/client.properties', 'w').write(f"""# 주문 서비스의 Kafka 클라이언트 설정
bootstrap.servers=kafka-0.example.com:9094,kafka-1.example.com:9094,kafka-2.example.com:9094
security.protocol={wrong}
sasl.mechanism=PLAIN
sasl.jaas.config=org.apache.kafka.common.security.plain.PlainLoginModule required username="order-svc" password="{pw}";
ssl.truststore.location=/etc/kafka/truststore.jks
client.id=order-svc
""")
open('/srv/kafka/app.log', 'w').write("""2026-12-15 09:40:02 INFO  OrderPublisher starting, bootstrap=kafka-0.example.com:9094,kafka-1.example.com:9094,kafka-2.example.com:9094
2026-12-15 09:40:03 WARN  [Producer clientId=order-svc] Bootstrap broker kafka-0.example.com:9094 (id: -1 rack: null) disconnected
2026-12-15 09:40:03 WARN  [Producer clientId=order-svc] Bootstrap broker kafka-1.example.com:9094 (id: -1 rack: null) disconnected
2026-12-15 09:40:04 WARN  [Producer clientId=order-svc] Bootstrap broker kafka-2.example.com:9094 (id: -1 rack: null) disconnected
2026-12-15 09:41:03 ERROR OrderPublisher send failed: org.apache.kafka.common.errors.TimeoutException: Topic orders not present in metadata after 60000 ms.
""")
open('/var/tmp/.lab_answer', 'w').write(f"{proto}\n{mech}\norg.apache.kafka.common.security.scram.ScramLoginModulerequiredusername=\"order-svc\"password=\"{pw}\";\n")
'''

# 2: kafka-acls --list 출력. 토픽 orders 를 자기 그룹으로 읽을 수 있는 사용자
G2 = r'''
import random
names = random.sample(['billing', 'report', 'audit', 'search', 'notify', 'fraud', 'ledger', 'export', 'mailer'], 7)
while True:
    acl = []   # (rtype, name, ptype, principal, op, perm)
    for n in names:
        g = n + '-cg'
        t = random.choice(['lit', 'all', 'pre', 'pre_bad', 'write', 'other', 'lit'])
        if t == 'lit': acl.append(('TOPIC', 'orders', 'LITERAL', n, 'READ', 'ALLOW'))
        if t == 'all': acl.append(('TOPIC', 'orders', 'LITERAL', n, 'ALL', 'ALLOW'))
        if t == 'pre': acl.append(('TOPIC', random.choice(['ord', 'orders']), 'PREFIXED', n, 'READ', 'ALLOW'))
        if t == 'pre_bad': acl.append(('TOPIC', 'orders-', 'PREFIXED', n, 'READ', 'ALLOW'))
        if t == 'write': acl.append(('TOPIC', 'orders', 'LITERAL', n, 'WRITE', 'ALLOW'))
        if t == 'other': acl.append(('TOPIC', 'orders-archive', 'LITERAL', n, 'READ', 'ALLOW'))
        acl.append(('TOPIC', 'orders', 'LITERAL', n, 'DESCRIBE', 'ALLOW'))
        gt = random.choice(['lit', 'lit', 'pre', 'wrong', 'none'])
        if gt == 'lit': acl.append(('GROUP', g, 'LITERAL', n, 'READ', 'ALLOW'))
        if gt == 'pre': acl.append(('GROUP', n + '-', 'PREFIXED', n, 'READ', 'ALLOW'))
        if gt == 'wrong': acl.append(('GROUP', n + '-v2', 'LITERAL', n, 'READ', 'ALLOW'))
    deny = random.sample(names, 2)
    acl.append(('TOPIC', 'orders', 'LITERAL', deny[0], 'READ', 'DENY'))
    acl.append(('TOPIC', 'ord', 'PREFIXED', deny[1], 'ALL', 'DENY'))
    def hit(rt, name, n, perm):
        for (a, b, p, who, op, pm) in acl:
            if a == rt and who == n and pm == perm and op in ('READ', 'ALL') and (b == name if p == 'LITERAL' else name.startswith(b)):
                return True
        return False
    ok = [n for n in names if hit('TOPIC', 'orders', n, 'ALLOW') and hit('GROUP', n + '-cg', n, 'ALLOW')
          and not hit('TOPIC', 'orders', n, 'DENY') and not hit('GROUP', n + '-cg', n, 'DENY')]
    almost = [n for n in deny if hit('TOPIC', 'orders', n, 'ALLOW') and hit('GROUP', n + '-cg', n, 'ALLOW')]
    traps = [n for n in names if n not in deny and hit('GROUP', n + '-cg', n, 'ALLOW') and not hit('TOPIC', 'orders', n, 'ALLOW')]
    pre_ok = [n for n in ok if any(w == n and p == 'PREFIXED' for (a, b, p, w, o, pm) in acl)]
    if 2 <= len(ok) <= 4 and almost and traps and pre_ok:
        break
res = {}
for (a, b, p, who, op, pm) in acl:
    res.setdefault((a, b, p), []).append(f"(principal=User:{who}, host=*, operation={op}, permissionType={pm})")
keys = list(res); random.shuffle(keys)
with open('/srv/kafka/acls.txt', 'w') as f:
    for (a, b, p) in keys:
        f.write(f"Current ACLs for resource `ResourcePattern(resourceType={a}, name={b}, patternType={p})`: \n")
        for line in res[(a, b, p)]:
            f.write(" \t" + line + " \n")
        f.write("\n")
with open('/srv/kafka/apps.txt', 'w') as f:
    f.write("# 사용자(principal)  컨슈머 그룹(group.id)\n")
    for n in names: f.write(f"User:{n}  {n}-cg\n")
open('/var/tmp/.lab_answer', 'w').write(''.join(n + '\n' for n in sorted(ok)))
'''

# 3: 브로커 인증서의 SAN 과 광고 주소 (진짜 openssl 로 만든 인증서)
G3 = r'''
import random, subprocess, os
os.makedirs('/srv/kafka/certs', exist_ok=True)
while True:
    kinds = [random.choice(['exact', 'exact', 'wild', 'multi', 'wild_deep', 'other']) for _ in range(5)]
    bad = [i for i, k in enumerate(kinds) if k in ('wild_deep', 'other')]
    if 1 <= len(bad) <= 3 and 'wild' in kinds:
        break
adv = []
for i, k in enumerate(kinds):
    host = f'kafka-{i}.mq.example.com' if k == 'wild_deep' else f'kafka-{i}.example.com'
    san = {'exact': f'DNS:{host}', 'wild': 'DNS:*.example.com', 'multi': f'DNS:kafka-{i}.internal.example.com,DNS:{host}',
           'wild_deep': 'DNS:*.example.com', 'other': f'DNS:kafka-{(i + 1) % 5}.example.com'}[k]
    subprocess.run(['openssl', 'req', '-x509', '-newkey', 'ec', '-pkeyopt', 'ec_paramgen_curve:prime256v1', '-nodes', '-days', '365',
                    '-keyout', '/dev/null', '-out', f'/srv/kafka/certs/kafka-{i}.pem', '-subj', f'/O=Example/CN={host}',
                    '-addext', f'subjectAltName={san}'], check=True, capture_output=True)
    adv.append(f'{i} CLIENT://{host}:9094')
open('/srv/kafka/advertised.txt', 'w').write('# 브로커 id 와 그 브로커의 advertised.listeners (클라이언트는 이 이름으로 접속한다)\n' + '\n'.join(adv) + '\n')
open('/srv/kafka/client-ssl.properties', 'w').write('security.protocol=SSL\nssl.truststore.location=/etc/kafka/truststore.jks\n# ssl.endpoint.identification.algorithm 은 기본값(https)이라 접속한 이름이 인증서와 맞는지 확인한다\n')
open('/var/tmp/.lab_answer', 'w').write(''.join(f'{i}\n' for i in bad))
'''

# 4: 스키마 레지스트리 BACKWARD 호환성을 깨는 후보 찾기
V1 = {"type": "record", "name": "Order", "namespace": "com.example.shop", "fields": [
    {"name": "order_id", "type": "string"},
    {"name": "amount", "type": "long"},
    {"name": "quantity", "type": "int"},
    {"name": "currency", "type": "string", "default": "KRW"},
    {"name": "coupon", "type": ["null", "string"], "default": None},
    {"name": "memo", "type": "string"}]}
G4 = r'''
import random, json, copy
V1 = json.loads(open('/srv/schema/v1.avsc').read())
def change(kind, s):
    f = s['fields']
    idx = {x['name']: i for i, x in enumerate(f)}
    if kind == 'add_default': f.append({"name": "channel", "type": "string", "default": "WEB"})
    if kind == 'add_nodefault': f.append({"name": "channel", "type": "string"})
    if kind == 'add_null': f.append({"name": "gift_note", "type": ["null", "string"], "default": None})
    if kind == 'remove': del f[idx[random.choice(['memo', 'coupon', 'currency'])]]
    if kind == 'widen': f[idx['quantity']]['type'] = 'long'
    if kind == 'narrow': f[idx['amount']]['type'] = 'int'
    if kind == 'str2int': f[idx['memo']]['type'] = 'int'
    if kind == 'to_union': f[idx['memo']] = {"name": "memo", "type": ["null", "string"], "default": None}
    if kind == 'from_union': f[idx['coupon']] = {"name": "coupon", "type": "string", "default": ""}
    if kind == 'rename': f[idx['memo']]['name'] = 'note'
    return s
BAD = {'add_nodefault', 'narrow', 'str2int', 'from_union', 'rename'}
GOOD = ['add_default', 'add_null', 'remove', 'widen', 'to_union']
while True:
    kinds = random.sample(sorted(BAD), random.randint(2, 3)) + random.sample(GOOD, 3)
    random.shuffle(kinds)
    if kinds[0] not in BAD or kinds[-1] not in BAD:
        break
ans = []
for i, k in enumerate(kinds, 1):
    s = change(k, copy.deepcopy(V1))
    open(f'/srv/schema/cand-{i}.avsc', 'w').write(json.dumps(s, indent=2, ensure_ascii=False) + '\n')
    if k in BAD: ans.append(f'cand-{i}')
open('/var/tmp/.lab_answer', 'w').write(''.join(a + '\n' for a in ans))
'''

# 5: 등록이 거부된 새 스키마를 기본값으로 고치기
G5 = r'''
import random, json, copy
V1 = json.loads(open('/srv/schema/v1.avsc').read())
name = random.choice(['channel', 'region', 'source', 'device'])
pos = random.randint(2, len(V1['fields']))
s = copy.deepcopy(V1); s['fields'].insert(pos, {"name": name, "type": "string", "doc": "주문이 들어온 경로"})
open('/srv/schema/orders-v2.avsc', 'w').write(json.dumps(s, indent=2, ensure_ascii=False) + '\n')
open('/srv/schema/register.log', 'w').write(
    "$ curl -s -X POST -H 'Content-Type: application/vnd.schemaregistry.v1+json' --data @orders-v2.json http://schema-registry.example.com:8081/subjects/orders-value/versions\n"
    '{"error_code":409,"message":"Schema being registered is incompatible with an earlier schema for subject \\"orders-value\\", details: '
    f"[{{errorType:'READER_FIELD_MISSING_DEFAULT_VALUE', description:'The field '{name}' at path '/fields/{pos}' in the new schema has no default value and is missing in the old schema', additionalInfo:'{name}'}}, "
    "{oldSchemaVersion: 3}, {compatibility: 'BACKWARD'}]\"}\n")
open('/var/tmp/.lab_answer', 'w').write(name + '\n')
open('/var/tmp/.lab_chk5.py', 'w').write("""import json, sys
v1 = json.load(open('/srv/schema/v1.avsc')); name = open('/var/tmp/.lab_answer').read().strip()
try:
    s = json.load(open('/srv/schema/orders-v2.avsc'))
except Exception:
    sys.exit(3)
f = {x['name']: x for x in s.get('fields', [])}
mode = sys.argv[1]
if mode == 'same':
    old = {x['name']: x for x in v1['fields']}
    ok = s.get('name') == v1['name'] and s.get('namespace') == v1['namespace'] and set(f) == set(old) | {name} and all(f[k] == old[k] for k in old)
    sys.exit(0 if ok else 1)
x = f.get(name)
if x is None or 'default' not in x:
    sys.exit(1)
t, d = x['type'], x['default']
first = t[0] if isinstance(t, list) else t
if isinstance(t, list) and 'string' not in t:
    sys.exit(1)
if not isinstance(t, list) and t != 'string':
    sys.exit(1)
sys.exit(0 if (first == 'null' and d is None) or (first == 'string' and isinstance(d, str)) else 1)
""")
'''

V1TXT = json.dumps(V1, indent=2, ensure_ascii=False) + '\n'
S1 = pyrun(G1)
S2 = pyrun(G2)
S3 = pyrun(G3)
S4 = PREP + "; " + put(f"{S}/v1.avsc", V1TXT) + "; " + put('/var/tmp/.g.py', G4) + ' && python3 /var/tmp/.g.py; rc=$?; rm -f /var/tmp/.g.py; [ $rc = 0 ]'
S5 = PREP + "; " + put(f"{S}/v1.avsc", V1TXT) + "; " + put('/var/tmp/.g.py', G5) + ' && python3 /var/tmp/.g.py; rc=$?; rm -f /var/tmp/.g.py; [ $rc = 0 ]'

b = SetBuilder(1206, 'Kafka 보안과 스키마 손연습: 리스너에 맞춘 SASL 설정, ACL 로 읽을 수 있는 사용자, 브로커 인증서 이름, 호환성을 깨는 스키마, 기본값으로 고치기',
               'Kafka 에 붙지 못하거나 권한·인증서·스키마 때문에 막히는 상황을 설정 파일, `kafka-acls` 출력, 인증서, 스키마 파일로 직접 풀어 봅니다. '
               '이 실습 환경에는 Kafka 와 스키마 레지스트리가 없어서 그 출력과 설정을 흉내 낸 파일을 읽고 고칩니다. 인증서는 진짜 openssl 로 확인합니다.',
               'linux', '메시지 큐', 148, 113, '🔐',
               [{"title": "Kafka 보안: SASL 인증", "url": "https://kafka.apache.org/documentation/#security_sasl"},
                {"title": "Kafka 보안: ACL 과 kafka-acls", "url": "https://kafka.apache.org/documentation/#security_authz"},
                {"title": "Kafka 보안: SSL 과 호스트 이름 확인", "url": "https://kafka.apache.org/documentation/#security_ssl"},
                {"title": "Schema Registry 호환성 종류", "url": "https://docs.confluent.io/platform/current/schema-registry/fundamentals/schema-evolution.html"}], 1206)
b.use_case = '새 서비스가 Kafka 에 붙지 못하거나, 권한 오류로 읽지 못하거나, 인증서 확인에서 끊기거나, 스키마 등록이 거부될 때 어디를 고칠지 바로 짚을 수 있어요.'

# 1
b.nt('리스너에 맞춘 SASL 접속 설정',
     f'주문 서비스가 브로커에 접속하자마자 끊깁니다. 서비스 로그는 `{K}/app.log`, 클라이언트 설정은 `{K}/client.properties`, 브로커 설정은 `{K}/server.properties` 입니다(세 브로커 설정이 같습니다).\n\n'
     '브로커는 리스너(포트)마다 보안 방식이 다릅니다. `listeners` 로 포트와 리스너 이름을 짝짓고, `listener.security.protocol.map` 이 리스너 이름마다 보안 프로토콜(SASL_SSL 은 암호화+인증, SASL_PLAINTEXT 는 인증만)을 정합니다. '
     '`sasl.enabled.mechanisms` 는 브로커가 받는 인증 방식입니다.\n\n'
     '앱이 붙는 포트의 리스너에 맞게 클라이언트의 `security.protocol` 과 `sasl.mechanism` 을 고치고, 인증 방식에 맞는 로그인 모듈로 `sasl.jaas.config` 를 고치세요. 사용자 이름·비밀번호와 다른 설정은 그대로 둡니다.',
     '`bootstrap.servers` 의 포트 → `listeners` 에서 그 포트의 리스너 이름 → 프로토콜 맵 순서로 따라가세요. SCRAM 방식의 로그인 모듈은 PLAIN 과 패키지·클래스 이름이 다릅니다(`org.apache.kafka.common.security.scram` 아래).',
     f"grep -E '^(listeners|listener.security|sasl)' {K}/server.properties\n"
     f"p=$(grep '^listener.security.protocol.map=' {K}/server.properties | grep -oE 'CLIENT:[A-Z_]+' | cut -d: -f2)\n"
     f"m=$(grep '^sasl.enabled.mechanisms=' {K}/server.properties | cut -d= -f2)\n"
     f"sed -i \"s/^security.protocol=.*/security.protocol=$p/; s/^sasl.mechanism=.*/sasl.mechanism=$m/; s/security.plain.PlainLoginModule/security.scram.ScramLoginModule/\" {K}/client.properties\n"
     f"cat {K}/client.properties\n\n"
     "# 프로토콜이 리스너와 다르면 인증 단계까지 가지도 못하고 연결이 끊긴다(로그의 disconnected 만 보인다). 메커니즘이 다르면\n"
     "# 'Client SASL mechanism ... not enabled in the server' 오류가 난다. SCRAM 은 비밀번호를 그대로 보내지 않는 방식이라 PLAIN 과 로그인 모듈이 다르다",
     S1,
     [chk('security.protocol 이 리스너와 맞다', f'[ -s /var/tmp/.lab_answer ] && [ "$({prop(f"{K}/client.properties", "security\\.protocol")})" = "$(sed -n 1p /var/tmp/.lab_answer)" ]'),
      chk('sasl.mechanism 이 브로커가 받는 방식이다', f'[ -s /var/tmp/.lab_answer ] && [ "$({prop(f"{K}/client.properties", "sasl\\.mechanism")})" = "$(sed -n 2p /var/tmp/.lab_answer)" ]'),
      chk('로그인 모듈이 인증 방식과 맞고 계정은 그대로다', f'[ -s /var/tmp/.lab_answer ] && [ "$({prop(f"{K}/client.properties", "sasl\\.jaas\\.config")})" = "$(sed -n 3p /var/tmp/.lab_answer)" ]'),
      chk('다른 설정은 그대로다', f'[ "$({prop(f"{K}/client.properties", "bootstrap\\.servers")})" = kafka-0.example.com:9094,kafka-1.example.com:9094,kafka-2.example.com:9094 ] && [ "$({prop(f"{K}/client.properties", "client\\.id")})" = order-svc ] && [ "$({prop(f"{K}/client.properties", "ssl\\.truststore\\.location")})" = /etc/kafka/truststore.jks ]')])

# 2
b.nt('ACL 로 토픽을 실제로 읽을 수 있는 사용자',
     f'`{K}/acls.txt` 는 `kafka-acls --list` 결과이고, `{K}/apps.txt` 에는 사용자마다 쓰는 컨슈머 그룹이 있습니다. 이 클러스터는 ACL 이 없으면 거부합니다.\n\n'
     '컨슈머가 그룹으로 토픽을 읽으려면 **토픽에 대한 READ** 와 **자기 그룹에 대한 READ** 가 모두 허용(ALLOW)돼야 합니다. ACL 을 읽는 규칙은 다음과 같습니다.\n'
     '- `patternType=LITERAL` 은 그 이름 하나, `PREFIXED` 는 이름이 그 글자로 **시작하는** 모든 리소스에 걸립니다.\n'
     '- `operation=ALL` 은 READ 를 포함합니다. DESCRIBE·WRITE 는 READ 가 아닙니다.\n'
     '- 같은 작업에 DENY 가 하나라도 걸리면 ALLOW 보다 우선합니다.\n\n'
     '토픽 `orders` 를 자기 그룹으로 읽을 수 있는 사용자 이름(`User:` 뒤의 이름)을 한 줄에 하나씩 `/tmp/can_read.txt` 에 쓰세요.',
     '사용자마다 토픽 쪽 허용, 그룹 쪽 허용, 거부가 있는지 세 가지를 따로 확인해 보세요. `orders-` 로 시작하는 접두어는 `orders` 라는 이름에 걸릴까요?',
     f"cat {K}/apps.txt\ngrep -E 'Current ACLs|User:billing' {K}/acls.txt | grep -B1 'User:billing'   # 사용자 하나씩 걸린 리소스를 본다\n\n"
     "# 아래는 같은 판단을 스크립트로 한 것이다\npython3 - <<'EOF' > /tmp/can_read.txt\nimport re\nacl, res = [], None\n"
     f"for line in open('{K}/acls.txt'):\n"
     "    m = re.search(r'resourceType=(\\w+), name=([^,]+), patternType=(\\w+)', line)\n    if m: res = m.groups(); continue\n"
     "    m = re.search(r'principal=User:([\\w-]+), host=\\*, operation=(\\w+), permissionType=(\\w+)', line)\n    if m: acl.append(res + m.groups())\n"
     "def hit(rt, name, who, perm):\n    return any(a == rt and w == who and pm == perm and op in ('READ', 'ALL') and (n == name if p == 'LITERAL' else name.startswith(n)) for a, n, p, w, op, pm in acl)\n"
     f"for line in open('{K}/apps.txt'):\n    if line.startswith('#'): continue\n    who, grp = line.split(); who = who[5:]\n"
     "    if hit('TOPIC', 'orders', who, 'ALLOW') and hit('GROUP', grp, who, 'ALLOW') and not hit('TOPIC', 'orders', who, 'DENY') and not hit('GROUP', grp, who, 'DENY'):\n        print(who)\nEOF\ncat /tmp/can_read.txt\n\n"
     "# 그룹 READ 가 없으면 GroupAuthorizationException, 토픽 READ 가 없으면 TopicAuthorizationException 이 난다.\n"
     "# PREFIXED 'orders-' 는 orders-archive 에는 걸리지만 orders 에는 걸리지 않는다. 거부(DENY)는 어디에 걸리든 허용보다 먼저다",
     S2,
     [chk('사용자 이름을 한 줄에 하나씩 썼다', '[ -s /tmp/can_read.txt ] && ! grep -q "User:" /tmp/can_read.txt'),
      chk('읽을 수 있는 사용자 목록이 맞다', same_lines('/tmp/can_read.txt'))])

# 3
b.nt('호스트 이름 확인에서 끊기는 브로커 인증서',
     f'브로커 인증서를 새로 바꾼 뒤 일부 브로커에 접속할 때만 `SSLHandshakeException` 이 납니다. 클라이언트는 `ssl.endpoint.identification.algorithm` 기본값(https)이라 **접속한 이름이 인증서에 들어 있는지** 확인합니다.\n\n'
     f'`{K}/advertised.txt` 에 브로커마다 클라이언트가 접속하는 이름이, `{K}/certs/kafka-<id>.pem` 에 그 브로커의 인증서가 있습니다. 이름 확인에 실패할 브로커 id 를 한 줄에 하나씩 `/tmp/bad_certs.txt` 에 쓰세요.',
     '인증서에 SAN(subjectAltName) DNS 이름이 있으면 CN 은 보지 않습니다. `openssl x509 -in 파일 -noout -ext subjectAltName` 으로 SAN 을 보고, `openssl x509 -in 파일 -noout -checkhost 이름` 은 그 이름이 맞는지 바로 알려 줍니다. `*` 는 이름 한 칸(점 사이)만 대신합니다.',
     f"for f in {K}/certs/*.pem; do echo \"$f\"; openssl x509 -in \"$f\" -noout -subject -ext subjectAltName; done\n"
     f"grep -v '^#' {K}/advertised.txt | while read id l; do h=$(echo \"$l\" | sed 's#.*//##; s#:.*##'); openssl x509 -in {K}/certs/kafka-$id.pem -noout -checkhost \"$h\" | grep -q 'does match' || echo $id; done > /tmp/bad_certs.txt\n"
     "cat /tmp/bad_certs.txt\n\n# CN 이 맞아도 SAN 에 그 이름이 없으면 실패한다. *.example.com 은 kafka-1.example.com 에는 맞지만 kafka-1.mq.example.com 처럼 칸이 하나 더 있는 이름에는 맞지 않는다.\n"
     "# 고칠 때는 인증서를 다시 발급하는 것이 맞다. 확인을 끄는 설정(ssl.endpoint.identification.algorithm=)은 중간자 공격을 막지 못한다",
     S3,
     [chk('브로커 id 목록이 맞다', same_lines('/tmp/bad_certs.txt'))])

# 4
b.nt('BACKWARD 호환성을 깨는 스키마 변경 찾기',
     f'주문 토픽 값의 스키마(subject `orders-value`)는 호환성 규칙이 BACKWARD 입니다. **새 스키마로 옛 스키마로 쓴 데이터를 읽을 수 있어야** 등록됩니다. 지금 스키마는 `{S}/v1.avsc`, 팀원들이 올리려는 후보는 `{S}/cand-1.avsc` 부터 번호순으로 5~6개입니다(후보마다 한 군데만 바뀌었습니다).\n\n'
     '새 스키마(읽는 쪽)로 옛 데이터(쓴 쪽)를 읽을 때 Avro 규칙은 다음과 같습니다.\n'
     '- 옛 데이터에 없는 필드를 새 스키마가 읽으려면 그 필드에 `default` 가 있어야 합니다. 이름을 바꾸는 것도 옛 필드를 지우고 새 필드를 더한 것과 같습니다.\n'
     '- 옛 데이터에만 있는 필드는 읽을 때 버려집니다.\n'
     '- 타입은 옛 값을 잃지 않고 담을 수 있을 때만 읽힙니다: 같은 타입, `int`→`long` 처럼 넓히기, 옛 타입을 포함한 union(예: `"string"`→`["null","string"]`). 반대 방향은 안 됩니다.\n\n'
     '레지스트리가 거부할 후보의 파일 이름(확장자 없이, 예: `cand-9`)을 한 줄에 하나씩 `/tmp/incompatible.txt` 에 쓰세요.',
     '후보마다 `diff v1.avsc cand-N.avsc` 로 바뀐 곳을 찾고, 그 변경이 "옛 데이터를 새 스키마로 읽기" 에서 문제가 되는지 위 규칙으로 따져 보세요.',
     f"cd {S}\nfor f in cand-*.avsc; do echo \"== $f\"; diff v1.avsc \"$f\"; done\n\n# 아래는 같은 판단을 스크립트로 한 것이다\n"
     "python3 - <<'EOF' > /tmp/incompatible.txt\nimport json, glob\nold = {f['name']: f for f in json.load(open('v1.avsc'))['fields']}\n"
     "def readable(w, r):\n    if w == r: return True\n    if w == 'int' and r == 'long': return True\n    if isinstance(r, list) and not isinstance(w, list): return w in r\n    return False\n"
     "for path in sorted(glob.glob('cand-*.avsc')):\n    new = json.load(open(path))['fields']\n    bad = False\n"
     "    for f in new:\n        o = old.get(f['name'])\n        if o is None: bad |= 'default' not in f\n        else: bad |= not readable(o['type'], f['type'])\n"
     "    if bad: print(path[:-5])\nEOF\ncat /tmp/incompatible.txt\n\n"
     "# 필드 삭제는 BACKWARD 에서는 되지만, 옛 스키마로 새 데이터를 읽는 FORWARD 에서는 그 필드에 기본값이 없으면 안 된다.\n"
     "# 컨슈머를 먼저 올리고 프로듀서를 나중에 올리는 순서가 BACKWARD 의 전제다",
     S4,
     [chk('후보 이름을 한 줄에 하나씩 썼다', '[ -s /tmp/incompatible.txt ] && ! grep -q "avsc" /tmp/incompatible.txt'),
      chk('거부될 후보 목록이 맞다', same_lines('/tmp/incompatible.txt'))])

# 5
b.nt('등록이 거부된 스키마를 기본값으로 고치기',
     f'새 필드를 더한 `{S}/orders-v2.avsc` 를 등록하려 했더니 거부됐습니다. 요청과 응답은 `{S}/register.log` 에 있습니다(지금 등록된 스키마는 `{S}/v1.avsc`). 로그의 `--data @orders-v2.json` 은 curl 이 그 파일 내용을 요청 본문으로 보냈다는 뜻입니다(레지스트리 API 는 `orders-v2.avsc` 를 `{{"schema": "..."}}` 로 감싼 본문을 받습니다).\n\n'
     '새 필드는 그대로 두고(이름과 문자열 값이라는 점은 유지), 옛 데이터를 읽을 수 있게 `orders-v2.avsc` 를 고치세요. 다른 필드는 바꾸지 않습니다. 고친 파일은 올바른 JSON 이어야 합니다.',
     '오류의 errorType 과 description 이 어느 필드에 무엇이 없는지 알려 줍니다. Avro 필드의 기본값은 `"default"` 키로 주고, 값은 그 필드 타입(union 이면 첫 번째 타입)에 맞아야 합니다.',
     f"cat {S}/register.log\nname=$(grep -oE \"additionalInfo:'[a-z_]+'\" {S}/register.log | cut -d\"'\" -f2)\n"
     f"python3 - \"$name\" <<'EOF'\nimport json, sys\np = '{S}/orders-v2.avsc'\ns = json.load(open(p))\nfor f in s['fields']:\n    if f['name'] == sys.argv[1]:\n        f['default'] = 'UNKNOWN'\n"
     "json.dump(s, open(p, 'w'), indent=2, ensure_ascii=False)\nEOF\n"
     f"python3 -m json.tool {S}/orders-v2.avsc\n\n"
     "# 기본값이 있으면 옛 데이터를 읽을 때 그 값으로 채운다. [\"null\",\"string\"] 에 default null 로 바꿔도 된다(union 의 기본값은 첫 번째 타입이어야 한다).\n"
     "# 기본값은 '정말 모를 때 쓸 값' 이다. 컨슈머가 그 값을 따로 다루게 해 둔다",
     S5,
     [chk('올바른 JSON 이고 다른 필드는 그대로다', 'python3 /var/tmp/.lab_chk5.py same'),
      chk('새 필드가 옛 데이터를 읽을 수 있게 고쳐졌다', 'python3 /var/tmp/.lab_chk5.py default')])

b.choice('FORWARD 호환성에서 거부되는 변경',
         '다른 subject 는 호환성이 FORWARD 입니다. **옛 스키마를 쓰는 컨슈머가 새 스키마로 쓴 데이터를 읽을 수 있어야** 등록됩니다. 다음 중 거부되는 변경은?',
         '이번에는 읽는 쪽이 옛 스키마, 쓴 쪽이 새 스키마입니다. 옛 스키마에만 있는 필드를 읽으려면 무엇이 필요했나요?',
         ['기본값이 없는 필드를 지운다', '기본값이 없는 새 필드를 더한다', '기본값이 있는 필드를 지운다', '기본값이 있는 새 필드를 더한다'], 0,
         'FORWARD 에서는 옛 스키마가 읽는 쪽입니다. 새 데이터에 없는 필드를 옛 스키마가 읽으려면 옛 스키마의 그 필드에 기본값이 있어야 하므로, 기본값 없는 필드를 지우면 거부됩니다. '
         '새로 더한 필드는 옛 스키마가 모르는 필드라 버려질 뿐이라 기본값이 없어도 됩니다. FORWARD 는 프로듀서를 먼저 올리고 컨슈머를 나중에 올리는 경우에 씁니다. 양쪽 모두 지키려면 FULL 입니다.')

b.fill('컨슈머에게 필요한 권한 한 번에 주기',
       '사용자 `report` 가 그룹 `report-cg` 로 토픽 `orders` 를 읽게 하려 합니다. 토픽 READ·DESCRIBE 와 그룹 READ 를 한 번에 더하는 옵션을 고르세요.',
       '읽는 쪽(컨슈머)에 필요한 권한 묶음을 뜻하는 옵션입니다.',
       'kafka-acls --bootstrap-server kafka-0.example.com:9094 --command-config admin.properties --add --allow-principal User:report {0} --topic orders --group report-cg',
       ['--consumer', '--producer', '--operation', '--read'], [0],
       '`--consumer` 는 토픽에 READ·DESCRIBE, 그룹에 READ 를 한 번에 더합니다(그래서 `--group` 이 필요합니다). `--producer` 는 토픽 WRITE·DESCRIBE(와 토픽 만들기 권한)를 줍니다. '
       '하나씩 주려면 `--operation Read` 를 토픽과 그룹에 따로 적어야 하고, `--read` 라는 옵션은 없습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# 앱은 9094 포트로 붙는다. 9094 는 CLIENT 리스너다. 보안 프로토콜은 listener.security.protocol.map 에서 CLIENT: 뒤의 값이다(이 예시는 SASL_SSL)
grep -E '^(listeners|listener.security|sasl)' /srv/kafka/server.properties
cat /srv/kafka/client.properties

# 프로토콜과 인증 방식을 브로커에 맞춘다. SCRAM 방식은 로그인 모듈도 ScramLoginModule 이다
```edit /srv/kafka/client.properties
-security.protocol=SASL_PLAINTEXT
-sasl.mechanism=PLAIN
-sasl.jaas.config=org.apache.kafka.common.security.plain.PlainLoginModule required username="order-svc" password="3peewf7ec9zr";
+security.protocol=SASL_SSL
+sasl.mechanism=SCRAM-SHA-512
+sasl.jaas.config=org.apache.kafka.common.security.scram.ScramLoginModule required username="order-svc" password="3peewf7ec9zr";
```

cat /srv/kafka/client.properties

# 프로토콜이 리스너와 다르면 인증 단계까지 가지도 못하고 연결이 끊긴다(로그의 disconnected 만 보인다). 메커니즘이 다르면
# 'Client SASL mechanism ... not enabled in the server' 오류가 난다. SCRAM 은 비밀번호를 그대로 보내지 않는 방식이라 PLAIN 과 로그인 모듈이 다르다''',
    2: EX + '''cat /srv/kafka/apps.txt
cat /srv/kafka/acls.txt

# 사용자마다 세 가지를 차례로 본다.
# 1. 토픽 orders 에 READ 나 ALL 허용이 있나. 이름이 orders 인 LITERAL 과, orders 의 앞부분인 PREFIXED 만 본다(orders- 는 맞지 않는다)
# 2. 자기 그룹에도 READ 나 ALL 허용이 있나. apps.txt 에 적힌 그룹 이름과 같은지 본다
# 3. 둘 중 어디에든 READ 나 ALL 의 DENY 가 걸려 있으면 뺀다

cat > /tmp/can_read.txt <<'EOF'
fraud
audit
EOF

# 그룹 READ 가 없으면 GroupAuthorizationException, 토픽 READ 가 없으면 TopicAuthorizationException 이 난다.
# PREFIXED 'orders-' 는 orders-archive 에는 걸리지만 orders 에는 걸리지 않는다. 거부(DENY)는 어디에 걸리든 허용보다 먼저다''',
    3: EX + '''# 브로커마다 접속하는 이름과, 인증서에 든 이름(Subject Alternative Name)을 본다
cat /srv/kafka/advertised.txt
for f in /srv/kafka/certs/*.pem; do echo "$f"; openssl x509 -in "$f" -noout -ext subjectAltName; done

# 접속하는 이름이 SAN 에 없는 브로커를 적는다. *.example.com 의 * 는 점 없는 한 칸만 대신한다

cat > /tmp/bad_certs.txt <<'EOF'
1
4
EOF

# CN 이 맞아도 SAN 에 그 이름이 없으면 실패한다. *.example.com 은 kafka-1.example.com 에는 맞지만 kafka-1.mq.example.com 처럼 칸이 하나 더 있는 이름에는 맞지 않는다.
# 고칠 때는 인증서를 다시 발급하는 것이 맞다. 확인을 끄는 설정(ssl.endpoint.identification.algorithm=)은 중간자 공격을 막지 못한다''',
    4: EX + '''# 후보마다 무엇이 바뀌었는지 본다. < 는 지금 스키마, > 는 후보다
cd /srv/schema; for f in cand-*.avsc; do echo "== $f"; diff v1.avsc "$f"; done

# 더한 필드에 default 가 없으면 거부된다(이름을 바꾼 것도 더한 필드로 본다). 필드를 지운 것은 괜찮다.
# 타입이 바뀌었으면 옛 값이 새 타입에 다 들어가는지 본다. int 를 long 으로는 되고, long 을 int 로는 안 된다

cat > /tmp/incompatible.txt <<'EOF'
cand-3
cand-4
EOF

# 필드 삭제는 BACKWARD 에서는 되지만, 옛 스키마로 새 데이터를 읽는 FORWARD 에서는 그 필드에 기본값이 없으면 안 된다.
# 컨슈머를 먼저 올리고 프로듀서를 나중에 올리는 순서가 BACKWARD 의 전제다''',
    5: EX + '''# region 필드에 기본값이 없어서 거부됐다
cat /srv/schema/register.log

# 옛 데이터에는 이 필드가 없으니, 그때 채울 값을 정해 준다. 앞줄 끝에 쉼표를 더한다
```edit /srv/schema/orders-v2.avsc
       "name": "region",
       "type": "string",
-      "doc": "주문이 들어온 경로"
+      "doc": "주문이 들어온 경로",
+      "default": "UNKNOWN"
     },
```

python3 -m json.tool /srv/schema/orders-v2.avsc

# 기본값이 있으면 옛 데이터를 읽을 때 그 값으로 채운다. ["null","string"] 에 default null 로 바꿔도 된다(union 의 기본값은 첫 번째 타입이어야 한다).
# 기본값은 '정말 모를 때 쓸 값' 이다. 컨슈머가 그 값을 따로 다루게 해 둔다''',
})

if __name__ == '__main__':
    preview(b)
