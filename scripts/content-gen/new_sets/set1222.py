import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1222: 배포 파이프라인 단원 157(시크릿 관리) 실습 — 110·111(Vault 퀴즈), 1008(Vault 운영 기록), 1050(저장소 비밀 유출) 뒤에 둔다.
# 근거: 2026-12-15 미들웨어 나누기 뒤 배포 파이프라인 분야 실습 비율 31%. 백로그 gap_middleware.md V1("Vault 실습과 k8s Secret 비교", D18 "k8s Secret 한계·로테이션").
# 샌드박스 linux-db(etude-linux + MariaDB 10.6): Vault 는 없다. vault CLI 출력·감사 로그는 실제 형식을 흉내 낸 파일로 읽고,
#   비밀번호가 맞는지·계정 로테이션·남은 동적 계정 정리는 진짜 MariaDB 로 한다. 값은 실행마다 무작위, 정답은 /var/tmp/.lab_answer(위협 모델 안).
# 비교한 세트: 110·111(Vault 개념·백업 퀴즈), 1008(봉인 해제 키 수·KV v2 정책 경로·최소 권한·만료 없는 토큰·스냅샷 cron·스냅샷 정리),
#   1050(git 유출 커밋·훅·.env·인증서), 1109:5(docker config.json 의 base64 로그인 정보), 12:6·224:11·712:3(Secret 키 하나를 풀어 읽기),
#   742:8(명령줄 비밀번호), 750:1(서비스 어카운트 토큰 폐기), 682:2(잠긴 Secret 갈아끼우기). 겹치지 않게:
#   여러 Secret 을 모두 풀어 유출된 값이 든 곳 찾기(인코딩한 값으로 grep 하면 놓친다), 감사 로그의 HMAC 으로 유출 토큰이 실제로 읽은 경로,
#   KV v2 버전 중 진짜 DB 에 맞는 것 찾아 rollback, 계정 두 개로 끊김 없는 비밀번호 로테이션, Vault 가 못 지운 동적 계정 정리만 다룬다.


def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"


def py(src):
    return 'python3 -c "$(echo ' + base64.b64encode(src.encode()).decode() + ' | base64 -d)"'


V = "/srv/vault"
PREP = f"rm -rf {V} /srv/sec /srv/app /tmp/*.txt /var/tmp/.lab*; mkdir -p {V}"

# ---------------------------------------------------------------- 1. Secret 덤프에서 유출된 값 찾기
GEN1 = r'''
import random, string, json, base64, os
r = random.SystemRandom()
A = string.ascii_letters + string.digits
w = lambda n: ''.join(r.choice(A) for _ in range(n))
b = lambda s: base64.b64encode(s.encode()).decode()
leak = w(16)
os.makedirs('/srv/sec', exist_ok=True)
open('/srv/sec/leaked.txt', 'w').write(leak + '\n')
def env(p): return 'DB_HOST=db.example.com\nDB_USER=app\nDB_PASS=%s\nLOG_LEVEL=info\n' % p
def url(p): return 'mysql://app:%s@db.example.com:3306/shop' % p
specs = [('shop', 'shop-db', 'Opaque', lambda p: {'username': 'app', 'password': p}),
         ('shop', 'shop-env', 'Opaque', lambda p: {'.env': env(p)}),
         ('billing', 'billing-db', 'Opaque', lambda p: {'DATABASE_URL': url(p)}),
         ('billing', 'stripe', 'Opaque', lambda p: {'api-key': 'sk_test_' + w(24)}),
         ('ci', 'registry-basic', 'kubernetes.io/basic-auth', lambda p: {'username': 'ci-bot', 'password': p}),
         ('ci', 'deploy-env', 'Opaque', lambda p: {'.env': env(p)}),
         ('monitoring', 'grafana-admin', 'Opaque', lambda p: {'admin-user': 'admin', 'admin-password': p}),
         ('auth', 'session', 'Opaque', lambda p: {'secret': w(32)}),
         ('auth', 'web-tls', 'kubernetes.io/tls', lambda p: {'tls.crt': '-----BEGIN CERTIFICATE-----\n' + w(60) + '\n-----END CERTIFICATE-----\n', 'tls.key': '-----BEGIN PRIVATE KEY-----\n' + w(60) + '\n-----END PRIVATE KEY-----\n'})]
can = [i for i, s in enumerate(specs) if s[0] != 'auth' and s[1] != 'stripe']
while True:
    hit = set(r.sample(can, r.randint(2, 3)))
    # 적어도 하나는 다른 글자 사이에 섞여 있어야 한다(인코딩한 값으로 grep 하면 놓치는 경우)
    if any(specs[i][1] in ('shop-env', 'billing-db', 'deploy-env') for i in hit): break
items = []; ans = []
for i, (ns, name, typ, f) in enumerate(specs):
    data = f(leak if i in hit else w(16))
    items.append({'apiVersion': 'v1', 'data': {k: b(v) for k, v in data.items()}, 'kind': 'Secret',
                  'metadata': {'creationTimestamp': '2026-1%d-%02dT0%d:12:33Z' % (r.randint(0, 1), r.randint(1, 28), r.randint(0, 9)), 'name': name, 'namespace': ns,
                               'resourceVersion': str(r.randint(10000, 99999)), 'uid': '%s-%s-%s-%s-%s' % (w(8).lower(), w(4).lower(), w(4).lower(), w(4).lower(), w(12).lower())},
                  'type': typ})
    if i in hit: ans.append(ns + '/' + name)
json.dump({'apiVersion': 'v1', 'items': items, 'kind': 'List', 'metadata': {'resourceVersion': ''}}, open('/srv/sec/secrets.json', 'w'), indent=4)
open('/var/tmp/.lab_answer', 'w').write('\n'.join(sorted(ans)) + '\n')
'''
S1 = PREP + "; " + py(GEN1)

# ---------------------------------------------------------------- 2. 감사 로그
GEN2 = r'''
import random, string, json, os, uuid
r = random.SystemRandom()
hx = lambda: 'hmac-sha256:' + ''.join(r.choice('0123456789abcdef') for _ in range(64))
T = hx(); others = [hx() for _ in range(3)]
os.makedirs('/srv/vault', exist_ok=True)
open('/srv/vault/leaked-hash.txt', 'w').write(T + '\n')
paths = ['secret/data/shop/db', 'secret/data/shop/api-key', 'secret/data/billing/stripe', 'secret/data/ci/registry', 'secret/data/auth/session', 'database/creds/shop-ro', 'secret/data/monitoring/grafana']
r.shuffle(paths)
ok = paths[:r.randint(2, 4)]                # 유출 토큰이 실제로 읽은 경로
denied = paths[len(ok):len(ok) + 2]         # 읽으려다 거부된 경로
ev = []
for p in ok: ev += [(T, 'read', p, '')] * r.randint(1, 2)
for p in denied: ev.append((T, 'read', p, '1 error occurred:\n\t* permission denied\n\n'))
ev.append((T, 'list', 'secret/metadata/shop', ''))
ev.append((T, 'update', 'secret/data/shop/db', '1 error occurred:\n\t* permission denied\n\n'))
for k in range(14):
    ev.append((r.choice(others), r.choice(['read', 'read', 'list']), r.choice(paths + ['auth/token/lookup-self']), ''))
r.shuffle(ev)
out = []; sec = r.randint(0, 3000)
for tok, op, p, err in ev:
    sec += r.randint(3, 90); t = '2026-12-14T%02d:%02d:%02d.%06dZ' % (sec // 3600 % 24, sec // 60 % 60, sec % 60, r.randint(0, 999999))
    rid = str(uuid.UUID(int=r.getrandbits(128)))
    auth = {'client_token': tok, 'accessor': hx(), 'display_name': 'approle', 'policies': ['default', 'app'], 'token_policies': ['default', 'app'], 'token_type': 'service'}
    mt = 'kv' if p.startswith('secret/') else ('database' if p.startswith('database/') else 'token')
    req = {'id': rid, 'operation': op, 'mount_type': mt, 'client_token': tok, 'client_token_accessor': auth['accessor'], 'namespace': {'id': 'root'}, 'path': p, 'remote_address': '192.0.2.%d' % r.randint(10, 60)}
    a = {'time': t, 'type': 'request', 'auth': auth, 'request': req}   # 실제 Vault 처럼 error 는 응답 줄에만
    b = {'time': t, 'type': 'response', 'auth': auth, 'request': req, 'response': {'mount_type': mt}}
    if err:
        b['error'] = err
    elif op == 'read' and mt == 'kv':
        b['response']['data'] = {'data': {'password': hx()}, 'metadata': {'version': r.randint(1, 9)}}
    elif op == 'list':
        b['response']['data'] = {'keys': [hx(), hx()]}
    out += [json.dumps(a), json.dumps(b)]
open('/srv/vault/audit.log', 'w').write('\n'.join(out) + '\n')
open('/var/tmp/.lab_answer', 'w').write('\n'.join(sorted(ok)) + '\n')
'''
S2 = PREP + "; " + py(GEN2)

# ---------------------------------------------------------------- 3. KV v2 에서 되돌릴 버전
GEN3 = r'''
import random, string, os, subprocess
r = random.SystemRandom()
A = string.ascii_letters + string.digits
w = lambda n: ''.join(r.choice(A) for _ in range(n))
n = r.randint(5, 7)
K = r.randint(2, n - 1)                     # DB 에 맞는 버전
others = [v for v in range(1, n) if v != K]
r.shuffle(others)
destroyed = set(others[:1]); deleted = set(others[1:2])
pw = {v: w(18) for v in range(1, n + 1)}
pw[n] = 'CHANGE_ME'                         # 잘못 덮어쓴 최신 버전
os.makedirs('/srv/vault/kv', exist_ok=True)
ts = lambda v: '2026-%02d-%02dT0%d:%02d:%02d.%06dZ' % (10 + v // 4, v * 3 % 28 + 1, v % 9, v * 7 % 60, v * 13 % 60, v * 1234 % 999999)
def meta(v):
    dt = ts(v).replace('T0', 'T1') if v in deleted or v in destroyed else 'n/a'
    return dt, ('true' if v in destroyed else 'false')
L = ['======= Metadata Path =======', 'secret/metadata/app/db', '', '========== Metadata ==========', 'Key                     Value', '---                     -----',
     'cas_required            false', 'created_time            ' + ts(1), 'current_version         %d' % n, 'custom_metadata         <nil>', 'delete_version_after    0s',
     'max_versions            0', 'oldest_version          0', 'updated_time            ' + ts(n)]
for v in range(1, n + 1):
    dt, ds = meta(v)
    L += ['', '====== Version %d ======' % v, 'Key              Value', '---              -----', 'created_time     ' + ts(v), 'deletion_time    ' + dt, 'destroyed        ' + ds]
open('/srv/vault/kv/metadata.txt', 'w').write('\n'.join(L) + '\n')
for v in range(1, n + 1):
    dt, ds = meta(v)
    G = ['====== Secret Path ======', 'secret/data/app/db', '', '======= Metadata =======', 'Key                Value', '---                -----',
         'created_time       ' + ts(v), 'custom_metadata    <nil>', 'deletion_time      ' + dt, 'destroyed          ' + ds, 'version            %d' % v]
    if dt == 'n/a':
        G += ['', '====== Data ======', 'Key         Value', '---         -----', 'password    ' + pw[v], 'username    app']
    open('/srv/vault/kv/get-v%d.txt' % v, 'w').write('\n'.join(G) + '\n')
sql = "DROP USER IF EXISTS 'app'@'localhost'; CREATE USER 'app'@'localhost' IDENTIFIED BY '%s'; DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; GRANT SELECT ON shop.* TO 'app'@'localhost';" % pw[K]
subprocess.run(['mariadb', '-e', sql], check=True)
open('/var/tmp/.lab_answer', 'w').write('%d\n' % K)
'''
S3 = DBUP + "; " + PREP + "; " + py(GEN3)
RB = "/tmp/rollback.txt"
C3 = joined(RB, [
    chk('주석이 아닌 명령이 한 줄이다', f'[ "$(grep -cvE "^[[:space:]]*(#|$)" {RB} 2>/dev/null)" = 1 ]'),
    chk('KV 버전을 되돌리는 명령이다',
        f'l=$(grep -vE "^[[:space:]]*(#|$)" {RB}) && echo "$l" | grep -Eq "^[[:space:]]*vault kv rollback " && '
        '{ echo "$l" | grep -Eq " secret/app/db[[:space:]]*$" || { echo "$l" | grep -Eq "(^| )--?mount=secret( |$)" && echo "$l" | grep -Eq " app/db[[:space:]]*$"; }; }'),
    chk('DB 에 맞는 버전으로 되돌린다',
        f'[ -s /var/tmp/.lab_answer ] && k=$(cat /var/tmp/.lab_answer) && grep -vE "^[[:space:]]*(#|$)" {RB} | grep -Eq -- "(^| )--?version(=| +)$k( |$)"')])

# ---------------------------------------------------------------- 4. 계정 두 개로 로테이션
APP4 = '''#!/bin/sh
# 앱 흉내: 0.3초마다 설정 파일을 읽어 DB 에 접속하고 결과를 남긴다
while :; do
  c=$(cat /srv/app/db.conf)    # 한 번에 읽는다(바꿔치기 사이에 끼어 옛 user 와 새 password 를 섞지 않게)
  u=$(echo "$c" | sed -n 's/^user=//p')
  p=$(echo "$c" | sed -n 's/^password=//p')
  if mariadb -u"$u" -p"$p" shop -e 'SELECT 1' >/dev/null 2>&1; then r=OK; else r=FAIL; fi
  echo "$(date +%T) $r $u" >> /srv/app/app.log
  sleep 0.3
done
'''
S4 = (DBUP + "; " + PREP + "; umask 022; mkdir -p /srv/app; b=$(head -c 30 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | cut -c1-20); g=$(head -c 30 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | cut -c1-20); "
      "mariadb -e \"DROP DATABASE IF EXISTS shop; CREATE DATABASE shop; DROP USER IF EXISTS 'app_blue'@'localhost', 'app_green'@'localhost'; "
      "CREATE USER 'app_blue'@'localhost' IDENTIFIED BY '$b'; CREATE USER 'app_green'@'localhost' IDENTIFIED BY '$g'; GRANT SELECT ON shop.* TO 'app_blue'@'localhost', 'app_green'@'localhost';\" && "
      "printf 'user=app_blue\\npassword=%s\\n' \"$b\" > /srv/app/db.conf && chmod 600 /srv/app/db.conf && echo \"$b $g\" > /var/tmp/.lab_answer && "
      + put('/srv/app/app.sh', APP4) + " && : > /srv/app/app.log; setsid sh /srv/app/app.sh </dev/null >/dev/null 2>&1 & "
      "sleep 0.2; pgrep -f '^sh /srv/app/app.sh' | head -n 1 > /srv/app/app.pid; i=0; while ! grep -q OK /srv/app/app.log && [ $i -lt 30 ]; do sleep 0.2; i=$((i+1)); done")
CONF = "u=$(sed -n 's/^user=//p' /srv/app/db.conf) && p=$(sed -n 's/^password=//p' /srv/app/db.conf) && read b g < /var/tmp/.lab_answer && "

# ---------------------------------------------------------------- 5. Vault 가 지우지 못한 동적 계정
GEN5 = r'''
import random, string, os, subprocess
r = random.SystemRandom()
A = string.ascii_letters + string.digits
w = lambda n: ''.join(r.choice(A) for _ in range(n))
users = ['v-ci-app-' + w(16) for _ in range(7)]
gone = ['v-ci-app-' + w(16) for _ in range(3)]        # 정상으로 폐기된 계정(이미 DB 에 없다)
leases = {u: w(24) for u in users + gone}
live = r.sample(users, 3)
log = []; sec = 0
for u in r.sample(users + gone, len(users + gone)):
    sec += r.randint(60, 900)
    log.append('2026-12-15T%02d:%02d:%02dZ issued lease_id=database/creds/app/%s lease_duration=1h username=%s' % (sec // 3600 % 24, sec // 60 % 60, sec % 60, leases[u], u))
    if u in gone:
        log.append('2026-12-15T%02d:%02d:%02dZ revoked lease_id=database/creds/app/%s' % ((sec + 3600) // 3600 % 24, sec // 60 % 60, sec % 60, leases[u]))
os.makedirs('/srv/vault', exist_ok=True)
open('/srv/vault/creds.log', 'w').write('\n'.join(log) + '\n')
open('/srv/vault/leases.txt', 'w').write('$ vault list sys/leases/lookup/database/creds/app\nKeys\n----\n' + '\n'.join(sorted(leases[u] for u in live)) + '\n')
sql = "DROP DATABASE IF EXISTS shop; CREATE DATABASE shop;"
for u in users:
    sql += "CREATE USER '%s'@'%%' IDENTIFIED BY '%s'; GRANT SELECT ON shop.* TO '%s'@'%%';" % (u, w(20), u)
for u, h in (('backup', 'localhost'), ('monitor', '%'), ('app_blue', 'localhost')):
    sql += "DROP USER IF EXISTS '%s'@'%s'; CREATE USER '%s'@'%s' IDENTIFIED BY '%s';" % (u, h, u, h, w(20))
old = subprocess.run(['mariadb', '-N', '-e', "SELECT CONCAT('DROP USER `', User, '`@`', Host, '`;') FROM mysql.user WHERE User LIKE 'v-%'"], check=True, capture_output=True, text=True).stdout
subprocess.run(['mariadb', '-e', old + sql], check=True)
open('/var/tmp/.lab_answer', 'w').write('\n'.join(sorted(live)) + '\n')
'''
S5 = DBUP + "; " + PREP + "; " + py(GEN5)

b = SetBuilder(1222, '시크릿 손연습: Secret 을 다 풀어 유출 찾기, 감사 로그로 유출 토큰이 읽은 곳, KV 버전 되돌리기, 계정 두 개로 끊김 없는 로테이션, Vault 가 못 지운 계정',
               'k8s Secret 이 암호화가 아니라 base64 일 뿐임을 직접 풀어 확인하고, Vault 감사 로그·KV 버전 기록을 읽습니다. 비밀번호가 맞는지, 계정 로테이션, Vault 가 남긴 동적 계정 정리는 진짜 MariaDB 로 합니다. '
               '이 실습 환경에는 Vault 가 없어서 vault 명령의 출력과 감사 로그는 실제 형식을 흉내 낸 파일입니다.',
               'linux-db', '배포 파이프라인', 157, 140, '🔑',
               [{"title": "Kubernetes: Secrets (base64 는 암호화가 아니다)", "url": "https://kubernetes.io/docs/concepts/configuration/secret/"},
                {"title": "Vault: Audit devices (HMAC 된 값)", "url": "https://developer.hashicorp.com/vault/docs/audit"},
                {"title": "Vault: kv rollback / undelete", "url": "https://developer.hashicorp.com/vault/docs/commands/kv"},
                {"title": "Vault: Database secrets engine (동적 자격 증명)", "url": "https://developer.hashicorp.com/vault/docs/secrets/databases"}], 1222)
b.use_case = '비밀이 샜을 때 어디에 퍼졌고 누가 무엇을 읽었는지 찾고, 서비스를 끊지 않고 비밀번호를 바꾸고, Vault 가 남긴 계정을 정리할 수 있어요.'

# 1
b.nt('Secret 을 모두 풀어 유출된 비밀번호가 든 곳 찾기',
     '채팅에 DB 비밀번호 하나가 올라갔습니다(`/srv/sec/leaked.txt`). 클러스터의 모든 Secret 을 `kubectl get secrets -A -o json` 으로 떠 둔 것이 `/srv/sec/secrets.json` 입니다. '
     'Secret 의 `data` 값은 암호화가 아니라 **base64 로 인코딩만** 한 것이라 누구나 풀어 볼 수 있습니다.\n\n'
     '값을 풀었을 때 **유출된 비밀번호가 들어 있는**(값 전체이든, 연결 주소나 `.env` 안의 일부이든) Secret 을 `네임스페이스/이름` 으로 한 줄에 하나씩, 이름순으로 `/tmp/found.txt` 에 쓰세요.',
     '비밀번호를 base64 로 바꿔 JSON 에서 grep 하면, 다른 글자 사이에 섞인 경우를 놓칩니다(앞 글자 수에 따라 인코딩 결과가 달라집니다). 값을 하나씩 풀어서 비교하세요. '
     '`python3` 의 `json` 과 `base64.b64decode` 를 쓰면 짧게 됩니다.',
     "cat /srv/sec/leaked.txt\nleak=$(cat /srv/sec/leaked.txt)\npython3 - \"$leak\" > /tmp/found.txt <<'EOF'\nimport json, base64, sys\nleak = sys.argv[1]\n"
     "for s in json.load(open('/srv/sec/secrets.json'))['items']:\n    for k, v in s.get('data', {}).items():\n        if leak in base64.b64decode(v).decode(errors='replace'):\n"
     "            print(s['metadata']['namespace'] + '/' + s['metadata']['name']); break\nEOF\nsort -o /tmp/found.txt /tmp/found.txt; cat /tmp/found.txt\n\n"
     "# 셸만으로는: grep 으로 값을 하나씩 뽑아 echo 값 | base64 -d 로 푼다\n"
     "# 그래서 Secret 을 읽을 수 있는 권한(get/list secrets)이 곧 비밀번호를 볼 수 있는 권한이다. 권한을 좁히고, etcd 저장 암호화(EncryptionConfiguration)를 켠다\n"
     "# 찾은 곳 모두에서 비밀번호를 바꿔야 한다. 같은 비밀번호를 여러 곳에 쓰면 유출 하나가 여러 시스템으로 번진다",
     S1,
     [chk('목록이 맞다', '[ -s /var/tmp/.lab_answer ] && [ "$(grep . /tmp/found.txt 2>/dev/null | tr -d " \\t")" = "$(cat /var/tmp/.lab_answer)" ]')])

# 2
b.nt('감사 로그에서 유출된 토큰이 실제로 읽은 비밀 찾기',
     f'앱 토큰 하나가 유출됐습니다. Vault 감사 로그(`{V}/audit.log`, 한 줄에 JSON 하나)에는 토큰이 그대로 적히지 않고 **HMAC 값**(`hmac-sha256:...`)으로 적힙니다. '
     f'보안 담당이 `vault write sys/audit-hash/file input=<토큰>` 으로 이 토큰의 HMAC 값을 구해 `{V}/leaked-hash.txt` 에 두었습니다.\n\n'
     '이 토큰으로 **읽기(read)에 성공한** 경로를 한 줄에 하나씩, 겹치지 않게 이름순으로 `/tmp/paths.txt` 에 쓰세요. 감사 로그에는 요청(`"type": "request"`)과 응답(`"type": "response"`)이 따로 한 줄씩 남고, '
     '거부된 요청은 응답 줄에 `error` 칸이 있습니다. 목록 보기(list)·쓰기(update)는 빼고, 거부된 읽기도 뺍니다.',
     'jq 가 없으니 `python3` 의 `json` 으로 한 줄씩 읽어 칸을 꺼내 보세요. 한 요청이 줄 두 개로 남는다는 점과, 성공했는지가 어느 줄에 드러나는지 보세요.',
     f"h=$(cat {V}/leaked-hash.txt)\npython3 - \"$h\" <<'EOF' | sort -u > /tmp/paths.txt\nimport json, sys\nfor line in open('/srv/vault/audit.log'):\n    e = json.loads(line)\n"
     "    if e['type'] == 'response' and e['auth']['client_token'] == sys.argv[1] and e['request']['operation'] == 'read' and not e.get('error'):\n        print(e['request']['path'])\nEOF\ncat /tmp/paths.txt\n\n"
     "# 감사 로그는 토큰·비밀 값을 HMAC 으로만 남겨서, 로그가 새도 값은 드러나지 않는다. 대신 아는 값을 같은 키로 HMAC 해(sys/audit-hash) 맞춰 볼 수 있다\n"
     "# 읽힌 비밀은 모두 바꾸고, 토큰은 폐기한다(vault token revoke -accessor). 거부된 시도는 공격자가 무엇을 노렸는지 알려 준다",
     S2,
     [chk('경로 목록이 맞다', '[ -s /var/tmp/.lab_answer ] && [ "$(grep . /tmp/paths.txt 2>/dev/null | tr -d " \\t")" = "$(cat /var/tmp/.lab_answer)" ]')])

# 3
b.nt('잘못 덮어쓴 비밀을 DB 에 맞는 버전으로 되돌리기',
     f'누군가 KV v2 비밀 `secret/app/db` 에 비밀번호를 `CHANGE_ME` 로 덮어써서, 새로 뜬 앱이 DB 에 접속하지 못합니다. DB 의 `app` 계정 비밀번호는 바뀌지 않았습니다. '
     f'`vault kv metadata get secret/app/db` 결과가 `{V}/kv/metadata.txt`, 버전마다의 `vault kv get -version=N secret/app/db` 결과가 `{V}/kv/get-vN.txt` 에 있습니다.\n\n'
     '이 서버의 MariaDB 에 **실제로 접속되는** 버전을 찾아, 비밀을 그 버전으로 되돌리는 `vault kv rollback` 명령 한 줄을 `/tmp/rollback.txt` 에 적으세요(실행하지 않습니다).',
     '지워졌거나(deletion_time 이 있음) 파기된(destroyed true) 버전은 값을 볼 수 없습니다. 남은 버전의 비밀번호로 `mariadb -u app -p\'비밀번호\' -e \'SELECT 1\'` 를 하나씩 해 보세요. '
     '되돌리기 명령의 모양은 `vault kv rollback -version=번호 경로` 입니다.',
     f"cd {V}/kv && grep -A4 '^====== Version' metadata.txt\ngrep -H '^password' get-v*.txt\n"
     "for f in get-v*.txt; do p=$(sed -n 's/^password *//p' $f); [ -n \"$p\" ] && mariadb -u app -p\"$p\" -e 'SELECT 1' >/dev/null 2>&1 && echo \"$f works\"; done\n"
     "k=$(for f in get-v*.txt; do p=$(sed -n 's/^password *//p' $f); [ -n \"$p\" ] && mariadb -u app -p\"$p\" -e 'SELECT 1' >/dev/null 2>&1 && sed -n 's/^version *//p' $f; done)\n"
     "echo \"vault kv rollback -version=$k secret/app/db\" > /tmp/rollback.txt\ncat /tmp/rollback.txt\n\n"
     "# rollback 은 옛 버전을 지우는 것이 아니라 그 내용을 새 버전(current_version + 1)으로 다시 쓴다. 기록은 모두 남는다\n"
     "# 지운(delete) 버전은 undelete 로 살릴 수 있지만, 파기한(destroy) 버전은 되살릴 수 없다",
     S3, C3)

# 4
b.nt('계정 두 개로 끊김 없이 DB 비밀번호 바꾸기',
     '앱(`/srv/app/app.sh`, 지금 돌고 있음)은 0.3초마다 `/srv/app/db.conf` 를 읽어 DB 에 접속하고 결과를 `/srv/app/app.log` 에 남깁니다. 지금은 계정 `app_blue` 를 씁니다. '
     'DB 에는 번갈아 쓰려고 만들어 둔 계정 `app_green` 도 있는데, 비밀번호는 오래된 값이라 설정 파일에는 없습니다.\n\n'
     '정기 로테이션입니다. **앱 접속이 한 번도 실패하지 않게** 다음을 하세요.\n\n'
     '- 앱이 `app_green` 과 **새로 만든 비밀번호**(16자 이상, 이전 두 비밀번호와 다름)로 접속하게 한다\n- `app_blue` 의 지금 비밀번호로는 더 이상 접속되지 않게 한다(계정은 다음 로테이션 때 쓰니 지우지 않는다)\n'
     '- 앱은 계속 돌고 있어야 한다\n\n'
     'MariaDB 비밀번호는 root 로 `mariadb -e "ALTER USER \'계정\'@\'localhost\' IDENTIFIED BY \'새비밀번호\'"` 로 바꿉니다. 설정 파일은 `sed -i` 처럼 한 번에 바꿔치기해야 앱이 반쯤 쓴 파일을 읽지 않습니다.',
     '어느 계정의 비밀번호를 언제 바꾸느냐에 따라 앱이 실패하는 틈이 생깁니다. 지금 앱이 어느 계정을 쓰는지, 그 계정의 비밀번호를 바꾸는 순간 앱이 무엇을 읽고 있을지 생각해 보세요.',
     "tail -3 /srv/app/app.log\nnew=$(head -c 30 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | cut -c1-24)\n"
     "mariadb -e \"ALTER USER 'app_green'@'localhost' IDENTIFIED BY '$new'\"          # 1. 쉬고 있는 계정에 새 비밀번호\n"
     "mariadb -u app_green -p\"$new\" shop -e 'SELECT 1'                              # 2. 새 값으로 접속되는지 먼저 확인\n"
     "sed -i \"s/^user=.*/user=app_green/; s/^password=.*/password=$new/\" /srv/app/db.conf   # 3. 앱 설정을 한 번에 바꾼다\nsleep 1; tail -3 /srv/app/app.log\n"
     "mariadb -e \"ALTER USER 'app_blue'@'localhost' IDENTIFIED BY '$(head -c 30 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | cut -c1-24)'\"   # 4. 옛 계정의 옛 비밀번호를 막는다\n"
     "grep -c FAIL /srv/app/app.log    # 0\n\n"
     "# 계정 하나로 바꾸면 'DB 비밀번호 변경' 과 '모든 앱 설정 변경' 사이에 반드시 틈이 생긴다. 계정 두 개를 번갈아 쓰면 틈이 없다\n"
     "# Vault 의 database 엔진에서는 정적 역할(static role) 로테이션이나 동적 자격 증명이 이 일을 대신 해 준다",
     S4,
     [chk('앱이 app_green 과 새 비밀번호로 접속한다',
          CONF + "[ \"$u\" = app_green ] && [ ${#p} -ge 16 ] && [ \"$p\" != \"$b\" ] && [ \"$p\" != \"$g\" ] && mariadb -uapp_green -p\"$p\" shop -e 'SELECT 1' >/dev/null 2>&1"),
      chk('app_blue 의 옛 비밀번호로는 접속되지 않고, 계정은 남아 있다',
          "read b g < /var/tmp/.lab_answer && ! mariadb -uapp_blue -p\"$b\" -e 'SELECT 1' >/dev/null 2>&1 && [ \"$(mariadb -N -e \"SELECT COUNT(*) FROM mysql.user WHERE User = 'app_blue'\")\" = 1 ]"),
      chk('앱이 계속 돌고, 접속이 한 번도 실패하지 않았다',
          "kill -0 \"$(cat /srv/app/app.pid)\" 2>/dev/null && sleep 0.7 && [ -s /srv/app/app.log ] && ! grep -q FAIL /srv/app/app.log && [ \"$(tail -n 1 /srv/app/app.log | cut -d' ' -f2-)\" = 'OK app_green' ]")])

# 5
b.nt('Vault 가 지우지 못하고 남긴 동적 계정 정리하기',
     f'Vault 의 database 엔진은 앱이 요청할 때마다 `v-ci-app-...` 같은 짧게 쓸 DB 계정을 만들고, 임대(lease)가 끝나면 지웁니다. 그런데 한동안 Vault 가 DB 에 접속하지 못해 '
     '**임대는 끝났는데 DB 계정은 남은** 것들이 생겼습니다.\n\n'
     f'- `{V}/creds.log`: 계정을 발급하거나 폐기한 기록(lease_id 와 username)\n- `{V}/leases.txt`: 지금 살아 있는 임대 목록(`vault list sys/leases/lookup/database/creds/app` 결과)\n\n'
     '이 서버 MariaDB 에서 **살아 있는 임대의 계정은 남기고, 임대가 없는 `v-` 계정만** 지우세요. Vault 가 만든 계정이 아닌 다른 계정은 건드리지 않습니다. '
     '계정 목록은 `mariadb -e "SELECT User, Host FROM mysql.user"`, 지우기는 `DROP USER \'이름\'@\'호스트\'` 입니다(이름에 `-` 가 있으니 따옴표로 감쌉니다).',
     '살아 있는 임대 ID 를 creds.log 에서 찾으면 그 계정 이름이 나옵니다. DB 의 `v-` 계정 가운데 그 목록에 없는 것이 지울 대상입니다.',
     f"cd {V}\ntail -n +4 leases.txt > /tmp/live_ids\ngrep -F -f /tmp/live_ids creds.log | grep issued | sed 's/.*username=//' | sort > /tmp/keep\n"
     "mariadb -N -e \"SELECT User FROM mysql.user WHERE User LIKE 'v-%'\" | sort > /tmp/now\n"
     "comm -23 /tmp/now /tmp/keep | while read -r u; do mariadb -e \"DROP USER '$u'@'%'\"; done\n"
     "mariadb -e \"SELECT User, Host FROM mysql.user ORDER BY User\"\n\n"
     "# 임대 기반 계정은 Vault 가 지워야 끝난다. Vault 가 DB 에 닿지 못하면 폐기가 실패해 계정이 남고, Vault 는 다시 시도하다 포기할 수 있다\n"
     "# 그래서 가끔 'DB 의 v- 계정' 과 'Vault 의 살아 있는 임대' 를 맞춰 보는 점검을 둔다. 지우기 전에 그 계정의 접속이 남아 있는지(SHOW PROCESSLIST)도 본다",
     S5,
     [chk('v- 계정이 살아 있는 임대의 계정만 남았다',
          "[ -s /var/tmp/.lab_answer ] && [ \"$(mariadb -N -e \"SELECT User FROM mysql.user WHERE User LIKE 'v-%' ORDER BY User\")\" = \"$(cat /var/tmp/.lab_answer)\" ]"),
      chk('Vault 가 만들지 않은 계정은 그대로다',
          "[ \"$(mariadb -N -e \"SELECT COUNT(*) FROM mysql.user WHERE (User, Host) IN (('backup', 'localhost'), ('monitor', '%'), ('app_blue', 'localhost'))\")\" = 3 ]")])

b.choice('k8s Secret 을 실제로 지키는 것',
         '팀원이 "Secret 은 base64 로 바뀌어 저장되니 안전하다" 고 말합니다. 실습 1 처럼 값을 바로 풀 수 있다면, Secret 의 값을 실제로 지키는 것으로 가장 알맞은 것은?',
         'base64 는 열쇠 없이 누구나 되돌릴 수 있는 인코딩입니다. 값에 닿을 수 있는 길이 어디인지 생각해 보세요.',
         ['읽기 권한(get·list)을 꼭 필요한 주체에만 주고, etcd 저장 암호화를 켠다',
          '값을 base64 로 두 번 인코딩해 넣어서 한 번 풀어서는 못 읽게 한다',
          'Secret 대신 ConfigMap 에 넣고 이름을 다른 사람이 알기 어렵게 짓는다',
          'Secret 의 type 을 Opaque 에서 kubernetes.io/basic-auth 로 바꾼다'], 0,
         'base64 는 바이너리 값을 YAML·JSON 에 담으려는 인코딩일 뿐 보호 장치가 아닙니다. 값을 지키는 것은 누가 Secret 을 읽을 수 있는지(RBAC 의 get·list·watch, 그리고 Pod 를 만들 수 있는 권한도 Secret 을 마운트해 읽을 수 있다)와 '
         'etcd 에 평문으로 남지 않게 하는 저장 암호화(EncryptionConfiguration, KMS)입니다. 두 번 인코딩해도 두 번 풀면 되고, ConfigMap 은 오히려 덜 보호되며, type 은 키 이름 검사만 바꿉니다.')

b.fill('실수로 지운 버전 살리기',
       'KV v2 비밀 `secret/app/db` 의 3번 버전을 `vault kv delete -versions=3` 으로 실수로 지웠습니다(파기한 것은 아닙니다). 이 버전을 다시 읽을 수 있게 하는 명령의 빈칸은?',
       'delete 의 반대말입니다. 지운(delete) 버전은 데이터가 남아 있어 표시만 되돌리면 됩니다.',
       'vault kv {0} -versions=3 secret/app/db',
       ['undelete', 'rollback', 'restore', 'recover'], [0],
       '`vault kv delete` 는 버전에 지운 표시(deletion_time)만 하므로 `vault kv undelete -versions=3` 으로 되살립니다. `vault kv destroy` 로 파기한 버전은 데이터가 없어 되살릴 수 없습니다. '
       '`rollback` 은 옛 버전의 내용을 새 버전으로 다시 쓰는 명령이고, 지운 버전의 표시 자체를 거두는 명령은 `undelete` 입니다. `restore`·`recover` 라는 kv 하위 명령은 없습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    2: EX + '''cat /srv/vault/leaked-hash.txt

# 이 토큰의 줄 가운데 응답(response)이고 읽기(read)이며 error 칸이 없는 것만 남기고, path 만 뽑는다
grep 'hmac-sha256:66c027e64fdf71857ea0d3a524f4425eecf55056fb2e064d18c24759fd0fc521' /srv/vault/audit.log | grep '"type": "response"' | grep '"operation": "read"' | grep -v '"error"' | grep -o '"path": "[^"]*"' | sort -u

# 나온 경로를 적는다
cat > /tmp/paths.txt <<'EOF'
secret/data/billing/stripe
secret/data/shop/api-key
EOF

# 감사 로그는 토큰·비밀 값을 HMAC 으로만 남겨서, 로그가 새도 값은 드러나지 않는다. 대신 아는 값을 같은 키로 HMAC 해(sys/audit-hash) 맞춰 볼 수 있다
# 읽힌 비밀은 모두 바꾸고, 토큰은 폐기한다(vault token revoke -accessor). 거부된 시도는 공격자가 무엇을 노렸는지 알려 준다''',
    3: EX + '''# 버전마다의 비밀번호를 본다. password 줄이 없는 버전은 지워졌거나 파기된 것이다
cd /srv/vault/kv
grep '^password' get-v*.txt

# 하나씩 접속해 본다. Access denied 가 나오지 않는 것이 지금 DB 의 비밀번호다
mariadb -u app -p'orO7wV6eQbPhfY8LXw' -e 'SELECT 1'    # get-v1.txt
mariadb -u app -p'bmqisfKLF2x2efDMd6' -e 'SELECT 1'    # get-v3.txt
mariadb -u app -p'e0rwYB0YbJhqKmnEqR' -e 'SELECT 1'    # get-v4.txt

# 접속된 버전(4)으로 되돌리는 명령을 적는다
echo 'vault kv rollback -version=4 secret/app/db' > /tmp/rollback.txt

# rollback 은 옛 버전을 지우는 것이 아니라 그 내용을 새 버전(current_version + 1)으로 다시 쓴다. 기록은 모두 남는다
# 지운(delete) 버전은 undelete 로 살릴 수 있지만, 파기한(destroy) 버전은 되살릴 수 없다''',
    4: '''tail -n 3 /srv/app/app.log; cat /srv/app/db.conf

# 1. 쉬고 있는 계정에 새 비밀번호를 준다
new=$(openssl rand -hex 16)
mariadb -e "ALTER USER 'app_green'@'localhost' IDENTIFIED BY '$new'"

# 2. 새 값으로 접속되는지 먼저 확인한다
mariadb -u app_green -p"$new" shop -e 'SELECT 1'

# 3. 앱 설정의 두 줄을 한 번에 바꾸고, 앱이 새 계정으로 붙는지 본다
sed -i "s/^user=.*/user=app_green/; s/^password=.*/password=$new/" /srv/app/db.conf
sleep 1; tail -n 3 /srv/app/app.log

# 4. 그다음에야 옛 계정의 비밀번호를 아무도 모르는 값으로 바꿔 막는다
mariadb -e "ALTER USER 'app_blue'@'localhost' IDENTIFIED BY '$(openssl rand -hex 16)'"
sleep 1; grep -c FAIL /srv/app/app.log

# 계정 하나로 바꾸면 'DB 비밀번호 변경' 과 '모든 앱 설정 변경' 사이에 반드시 틈이 생긴다. 계정 두 개를 번갈아 쓰면 틈이 없다
# Vault 의 database 엔진에서는 정적 역할(static role) 로테이션이나 동적 자격 증명이 이 일을 대신 해 준다''',
    5: EX + '''# 살아 있는 임대의 ID 로 발급 기록을 찾으면 남겨야 할 계정이 나온다
cat /srv/vault/leases.txt
grep -e RV53K0Aa3LP2A1pFpslTzvue -e XCgm1l8UbReISwcLH4onnU2g -e elqoBQxfSCLSU5cXqzWseVQO /srv/vault/creds.log

# DB 에 있는 v- 계정을 본다
mariadb -e "SELECT User, Host FROM mysql.user WHERE User LIKE 'v-%'"

# 위에서 나오지 않은 v- 계정만 지운다
mariadb -e "DROP USER 'v-ci-app-J1hXCmQ3y8GPF5nX'@'%'"
mariadb -e "DROP USER 'v-ci-app-c1RD4QQBQPx2yQBT'@'%'"
mariadb -e "DROP USER 'v-ci-app-jaHfeVlnqQjMJA2C'@'%'"
mariadb -e "DROP USER 'v-ci-app-pBWmam4QrUQkQ4dz'@'%'"
mariadb -e "SELECT User, Host FROM mysql.user"

# 임대 기반 계정은 Vault 가 지워야 끝난다. Vault 가 DB 에 닿지 못하면 폐기가 실패해 계정이 남고, Vault 는 다시 시도하다 포기할 수 있다
# 그래서 가끔 'DB 의 v- 계정' 과 'Vault 의 살아 있는 임대' 를 맞춰 보는 점검을 둔다. 지우기 전에 그 계정의 접속이 남아 있는지(SHOW PROCESSLIST)도 본다''',
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    1: dict(file='/srv/sec/find.py', runs=['python3 /srv/sec/find.py > /tmp/found.txt; cat /tmp/found.txt'], run=True, code=r'''
# 모든 Secret 의 값을 풀어, 유출된 비밀번호가 든 것의 이름을 찍는다
import base64
import json

leak = open('/srv/sec/leaked.txt').read().strip()
items = json.load(open('/srv/sec/secrets.json'))['items']

found = set()                       # 찾은 '네임스페이스/이름'. set 은 같은 이름을 한 번만 담는다
for s in items:
    name = s['metadata']['namespace'] + '/' + s['metadata']['name']
    for value in s.get('data', {}).values():
        #[ value 를 base64 로 풀어 text 에 담는다 (base64.b64decode(값).decode())
        #> b64decode 는 바이트를 돌려주므로 decode() 로 글자로 바꿔야 비밀번호와 견줄 수 있다
        #| text = ''
        text = base64.b64decode(value).decode()
        #]
        #[ text 안에 leak 이 들어 있으면 name 을 found 에 더한다 (found.add)
        #> in 은 연결 주소나 .env 처럼 긴 글의 일부로 들어 있어도 찾는다. == 로 견주면 그런 곳을 놓친다
        if leak in text:
            found.add(name)
        #]

for name in sorted(found):
    print(name)
'''),
})

if __name__ == '__main__':
    preview(b)
