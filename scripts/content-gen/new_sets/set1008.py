import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1008: 미들웨어 단원 28(보안·시크릿) 쉬운 실습 — 퀴즈 110(Vault 입문)·111(Vault 백업과 복원) 뒤에 둔다.
# 근거: 2026-12-04 실습 비중 보강. 미들웨어 분야는 실습 비율 19%이고, 단원 28 은 퀴즈 둘뿐 실습이 없었다. 번호 1000~1019 는 실습 비중 보강 세트용.
# 샌드박스 linux: Vault 는 없다. 현장 파일(vault status 출력, 정책 HCL, token lookup 출력, 백업 cron 줄, 스냅샷 폴더)을 읽고 고치는 방식이다
#   (미들웨어 실습 89·113·115 와 같은 방식). 값은 실행마다 무작위다.
# 비교한 세트: 110·111(퀴즈). Vault 실습은 처음이다.
# 새 각도: 봉인 해제에 더 필요한 키 수, KV v2 정책 경로(secret/data/...), 앱 정책 최소 권한, 만료 없는 토큰 찾기,
#   스냅샷 cron 줄의 % 함정, 오래된 스냅샷 정리.
# 정답은 setup 이 /var/tmp/.lab_answer 에 남긴다. 학습자가 root 라 읽을 수 있지만 위협 모델(사내 구성원) 안이다.

V = "/srv/vault"
PREP = f"rm -rf {V} /tmp/*.txt /var/tmp/.lab_answer; mkdir -p {V}"

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

def same(f):
    return '[ -s /var/tmp/.lab_answer ] && [ "$(tr -d "[:space:]" < ' + f + ')" = "$(tr -d "[:space:]" < /var/tmp/.lab_answer)" ]'

# 1: 봉인된 Vault. 키 n 개 중 t 개가 있어야 열리고, 지금 p 개를 넣었다
S1 = PREP + "; awk '" + r'''BEGIN{srand(); n=5; t=int(rand()*2)+3; p=int(rand()*t);
  printf "Key                Value\n---                -----\nSeal Type          shamir\nInitialized        true\nSealed             true\nTotal Shares       %d\nThreshold          %d\nUnseal Progress    %d/%d\nUnseal Nonce       3f1c2a9e-7d4b-4e1a-9c2f-8a5b6d7e0f11\nVersion            1.15.4\nStorage Type       raft\nHA Enabled         true\n", n, t, p, t > "/srv/vault/status.txt";
  print t-p > "/var/tmp/.lab_answer" }''' + "'"

# 2: KV v2 엔진(secret/)인데 정책 경로를 v1 처럼 썼다
POL2 = '''# 앱이 자기 비밀을 읽는 정책
path "secret/app/*" {
  capabilities = ["read"]
}
'''
S2 = PREP + "; " + put(f"{V}/app-read.hcl", POL2) + f"; printf 'Path      Type    Options\\n----      ----    -------\\nsecret/   kv      map[version:2]\\nsys/      system  n/a\\n' > {V}/secrets-list.txt"

# 3: 앱은 비밀을 읽기만 하는데 정책이 모든 권한을 준다
POL3 = '''# shop-api 정책 (앱은 secret/data/shop/* 를 읽기만 한다)
path "secret/data/shop/*" {
  capabilities = ["create", "read", "update", "delete", "list", "sudo"]
}
'''
S3 = PREP + "; " + put(f"{V}/shop-api.hcl", POL3)

# 4: token lookup 출력 넷. 하나만 만료가 없다(ttl 0, expire_time 없음)
S4 = PREP + "; awk '" + r'''BEGIN{srand(); w=int(rand()*4)+1; split("ci-deploy shop-api batch-report admin-temp",nm," ");
  for(i=1;i<=4;i++){ acc=""; for(k=0;k<24;k++) acc=acc substr("abcdefghijklmnopqrstuvwxyz0123456789", int(rand()*36)+1, 1);
    f="/srv/vault/token-" nm[i] ".txt";
    if(i==w){ ttl="0s"; et="<nil>"; ex="0s"; pol="[root]" } else { h=int(rand()*20)+1; ttl=h "h"; et=sprintf("2026-12-04T%02d:00:00Z", 2+h); ex="768h"; pol="[default " nm[i] "]" }
    printf "Key                 Value\n---                 -----\naccessor            %s\ncreation_time       1796342400\ndisplay_name        token-%s\nexpire_time         %s\nexplicit_max_ttl    %s\npolicies            %s\nrenewable           %s\nttl                 %s\n", acc, nm[i], et, (i==w? "0s" : ex), pol, (i==w? "false" : "true"), ttl > f;
    if(i==w) print acc > "/var/tmp/.lab_answer" } }''' + "'"

# 5: 매일 새벽 2시 스냅샷 cron 줄. % 를 그대로 써서 명령이 잘린다
CRON = "# Vault 스냅샷 (매일 새벽 2시)\n0 2 * * * root /usr/local/bin/vault operator raft snapshot save /backup/vault/vault-$(date +%F).snap\n"
S5 = PREP + "; " + put(f"{V}/vault-snapshot.cron", CRON)

# 6: 스냅샷 폴더. 14일보다 오래된 것은 지우고, 최근 것은 남긴다
S6 = (PREP + f"; mkdir -p /backup/vault; rm -f /backup/vault/*; for d in 1 2 3 7 13 15 20 30 45; do f=/backup/vault/vault-$(date -d \"$d days ago\" +%F).snap; echo snap > $f; touch -d \"$d days ago\" $f; done; "
      + "echo keep > /backup/vault/README; touch -d '60 days ago' /backup/vault/README")

b = SetBuilder(1008, 'Vault 운영 기록 읽고 고치기: 봉인 해제에 더 필요한 키, KV v2 정책 경로, 최소 권한, 만료 없는 토큰, 스냅샷 cron 의 %, 오래된 스냅샷 정리',
               '앞 퀴즈에서 본 Vault 의 봉인·정책·토큰·백업을 현장 파일로 직접 다뤄 봅니다. 상태 출력에서 남은 키 수를 읽고, KV v2 정책 경로와 앱 권한을 고치고, 만료 없는 토큰을 찾고, 스냅샷 cron 줄과 보관 정리를 손봅니다.',
               'linux', '배포 파이프라인', 157, 0, '🔐',
               [{"title": "Vault 정책", "url": "https://developer.hashicorp.com/vault/docs/concepts/policies"}, {"title": "KV v2 시크릿 엔진", "url": "https://developer.hashicorp.com/vault/docs/secrets/kv/kv-v2"}, {"title": "Raft 스냅샷", "url": "https://developer.hashicorp.com/vault/docs/commands/operator/raft"}], 1008)
b.use_case = 'Vault 를 재시작한 뒤 봉인을 풀거나, 앱이 비밀을 못 읽을 때 정책을 고치거나, 보안 점검과 백업 운영을 할 때 써요.'

# 1
b.nt('봉인 해제에 더 필요한 키',
     f'Vault 를 재시작했더니 봉인(Sealed) 상태입니다. 담당자 몇 명이 이미 키를 넣었습니다. `{V}/status.txt` 의 `vault status` 출력을 보고, 봉인을 풀려면 키를 몇 개 더 넣어야 하는지 숫자만 `/tmp/need.txt` 에 쓰세요.',
     'Total Shares 는 나눠 준 키의 수이고, 열려면 그중 Threshold 만큼이 필요합니다. Unseal Progress 는 지금까지 넣은 수입니다.',
     f"grep -E 'Sealed|Threshold|Progress' {V}/status.txt\nawk '/^Threshold/ {{t=$2}} /^Unseal Progress/ {{split($3,a,\"/\"); p=a[1]}} END {{print t-p}}' {V}/status.txt > /tmp/need.txt\ncat /tmp/need.txt\n\n# 키는 서로 다른 사람이 vault operator unseal 로 하나씩 넣는다. 재시작하면 다시 봉인되므로 자동 봉인 해제(KMS 등)를 쓰는 곳도 많다",
     S1,
     [chk('/tmp/need.txt 에 숫자를 썼다', 'grep -Eq "^[[:space:]]*[0-9]+[[:space:]]*$" /tmp/need.txt'),
      chk('더 필요한 키 수가 맞다', same('/tmp/need.txt'))])

# 2
b.nt('앱이 비밀을 못 읽는 정책 고치기',
     f'앱이 `vault kv get secret/app/db` 로 비밀을 읽으려다 `permission denied` 를 받습니다. 정책 `{V}/app-read.hcl` 은 `secret/app/*` 를 읽게 해 두었습니다. `{V}/secrets-list.txt` 를 보고 엔진 종류에 맞게 정책의 경로만 고치세요. 권한은 그대로 읽기만입니다.',
     'secret/ 엔진의 버전을 보세요. 이 버전은 `vault kv get secret/app/db` 를 API 로 보낼 때 경로 가운데에 한 단어를 끼워 넣습니다. 정책은 실제 API 경로에 걸어야 합니다.',
     f"cat {V}/secrets-list.txt\nsed -i 's#\"secret/app/\\*\"#\"secret/data/app/*\"#' {V}/app-read.hcl\ncat {V}/app-read.hcl\n\n# KV v2 는 읽기·쓰기가 secret/data/..., 목록은 secret/metadata/... 경로로 간다. vault kv 명령은 이를 숨겨 주지만 정책은 실제 경로로 써야 한다",
     S2,
     [chk('경로가 KV v2 의 데이터 경로다', f'grep -Eq "^path \\"secret/data/app/\\*\\"" {V}/app-read.hcl && ! grep -q "\\"secret/app/" {V}/app-read.hcl'),
      chk('권한은 읽기만이다', f'grep -Eq "capabilities = \\[ *\\"read\\" *\\]" {V}/app-read.hcl')])

# 3
b.nt('앱 정책을 최소 권한으로',
     f'보안 점검에서 `{V}/shop-api.hcl` 정책이 너무 넓다는 지적을 받았습니다. shop-api 앱은 `secret/data/shop/*` 의 비밀을 읽기만 합니다. 경로는 그대로 두고 권한을 앱이 하는 일에 필요한 것만 남기세요.',
     'capabilities 목록에서 앱이 실제로 하는 일에 해당하는 것 하나만 남기세요. sudo 는 root 로 지켜진 경로에 쓰는 특별 권한입니다.',
     f"cat {V}/shop-api.hcl\nsed -i 's/capabilities = \\[.*\\]/capabilities = [\"read\"]/' {V}/shop-api.hcl\ncat {V}/shop-api.hcl\n\n# 앱마다 정책을 나누고 필요한 권한만 준다. 토큰이 새어도 그 앱의 비밀을 읽는 데서 피해가 멈춘다",
     S3,
     [chk('경로는 그대로다', f'grep -q "^path \\"secret/data/shop/\\*\\"" {V}/shop-api.hcl'),
      chk('읽기 권한만 남았다', f'grep -Eq "capabilities = \\[ *\\"read\\" *\\]" {V}/shop-api.hcl')])

# 4
b.nt('만료 없는 토큰 찾기',
     f'보안 점검을 위해 토큰 넷의 `vault token lookup` 결과를 `{V}/token-*.txt` 에 모았습니다. 이 중 만료가 없는 토큰이 하나 있습니다. 그 토큰의 accessor 값을 `/tmp/accessor.txt` 에 쓰세요.',
     '만료가 없는 토큰은 남은 시간(ttl)과 만료 시각(expire_time)이 비어 있거나 0 입니다. accessor 는 토큰 값을 몰라도 그 토큰을 조회·폐기할 수 있는 이름입니다.',
     f"grep -H -E '^(ttl|expire_time|policies)' {V}/token-*.txt\nf=$(grep -l '^ttl  *0s$' {V}/token-*.txt)\nawk '/^accessor/ {{print $2}}' $f > /tmp/accessor.txt\ncat /tmp/accessor.txt\n\n# 만료 없는 root 토큰은 초기 설정 뒤 vault token revoke -accessor 로 폐기하고, 필요할 때 vault operator generate-root 로 다시 만든다",
     S4,
     [chk('/tmp/accessor.txt 에 값을 썼다', '[ -s /tmp/accessor.txt ]'),
      chk('만료 없는 토큰의 accessor 다', same('/tmp/accessor.txt'))])

# 5
b.nt('스냅샷 cron 줄 고치기',
     f'`{V}/vault-snapshot.cron` 은 매일 새벽 2시에 Raft 스냅샷을 날짜 이름 파일로 남기려는 `/etc/cron.d` 형식의 줄입니다. 그런데 cron 에서 돌면 파일 이름이 `vault-$(date +` 에서 잘리고 스냅샷이 남지 않습니다. 시각과 명령은 그대로 두고 cron 이 줄을 잘못 읽는 부분만 고치세요.',
     'cron 줄의 명령 부분에서 특별한 뜻을 가진 문자가 있습니다(줄바꿈으로 바뀌고 그 뒤는 입력으로 넘어갑니다). 그 문자를 문자 그대로 쓰는 방법을 찾으세요.',
     f"cat {V}/vault-snapshot.cron\nsed -i 's/+%F/+\\\\%F/' {V}/vault-snapshot.cron\ncat {V}/vault-snapshot.cron\n\n# crontab 의 % 는 줄바꿈으로 바뀐다. \\% 로 쓰거나, 명령을 스크립트 파일로 빼서 cron 에는 스크립트 경로만 둔다",
     S5,
     [chk('매일 새벽 2시 그대로다', f'grep -Eq "^0 2 \\* \\* \\* root " {V}/vault-snapshot.cron'),
      chk('% 를 cron 이 잘못 읽지 않는다', f'l=$(grep "snapshot save" {V}/vault-snapshot.cron); [ -n "$l" ] && ! printf "%s" "$l" | sed "s/\\\\\\\\%//g" | grep -q "%"'),
      chk('날짜 이름 스냅샷 명령은 그대로다', r"grep -Eq 'vault operator raft snapshot save /backup/vault/vault-\$\(date \+(\\%[A-Za-z][-_.]?)+\)\.snap' " + f"{V}/vault-snapshot.cron")])

# 6
b.nt('오래된 스냅샷 정리',
     '`/backup/vault` 에 스냅샷(`vault-날짜.snap`)이 쌓여 있습니다. 14일보다 오래된 스냅샷 파일만 지우세요. 최근 14일 안의 스냅샷과 스냅샷이 아닌 파일(README)은 남겨야 합니다. 지우기 전에 목록부터 확인하세요.',
     'find 로 이름과 수정 시각을 함께 조건으로 거세요. 지우기 전에 같은 조건으로 목록만 먼저 봅니다.',
     "find /backup/vault -name 'vault-*.snap' -mtime +14 -print\nfind /backup/vault -name 'vault-*.snap' -mtime +14 -delete\nls -l /backup/vault\n\n# 스냅샷에는 모든 비밀이 (암호화된 채) 들어 있다. 보관 기간을 정해 지우고, 다른 곳에 사본을 두되 접근을 좁힌다",
     S6,
     [chk('14일보다 오래된 스냅샷이 없다', '[ -z "$(find /backup/vault -name "vault-*.snap" -mtime +14)" ]'),
      chk('최근 스냅샷 다섯 개는 남았다', '[ "$(find /backup/vault -name "vault-*.snap" -mtime -14 | wc -l)" = 5 ]'),
      chk('README 는 남았다', '[ -f /backup/vault/README ]')])

b.choice('봉인 해제 키를 나누는 까닭',
         'Vault 를 초기화할 때 봉인 해제 키를 5개로 나누고 3개가 모여야 열리게 했습니다. 이렇게 하는 가장 큰 까닭은?',
         '보안 면에서 생각해 보세요.',
         ['한 사람이 혼자 금고를 열 수 없게 한다', '봉인을 더 빨리 풀게 한다', '키를 한 곳에 모아 보관하기 쉽게 한다', '토큰 만료를 늘린다'], 0,
         '키를 나눠 여러 사람이 가지면 누구 한 명이 혼자 Vault 를 열 수 없고, 몇 명이 자리에 없어도(5개 중 3개) 열 수 있습니다.')

b.fill('KV v2 에서 비밀 읽기 정책 경로',
       'KV v2 엔진 secret/ 에서 `vault kv get secret/app/db` 를 허용하는 정책 경로입니다. 빈칸을 고르세요.',
       'KV v2 는 데이터와 메타데이터 경로를 나눕니다.',
       'path "secret/{0}/app/*" { capabilities = ["read"] }',
       ['data', 'metadata', 'kv', 'v2'], [0],
       'KV v2 의 읽기·쓰기는 `secret/data/...`, 목록·버전 관리는 `secret/metadata/...` 로 갑니다.')

b.order('Vault 스냅샷으로 복원하는 순서',
        'Vault 데이터가 망가져 어젯밤 스냅샷으로 되돌리려 합니다. 알맞은 순서로 카드를 놓으세요.',
        '복원 뒤에 무엇이 필요한지 퀴즈에서 보았습니다.',
        ['vault operator raft snapshot restore 로 복원한다', '스냅샷 파일이 온전한지와 날짜를 확인한다', '그 스냅샷 시점의 unseal 키로 봉인을 푼다', '앱이 비밀을 읽는지 확인한다'], [1, 0, 2, 3],
        '쓸 스냅샷을 확인하고 복원한 뒤, 그 시점의 unseal 키로 봉인을 풀고 앱이 비밀을 읽는지 봅니다. 스냅샷과 키는 함께 관리해야 합니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''# Threshold 가 필요한 키 수, Unseal Progress 의 앞 숫자가 이미 넣은 키 수다. 빼면 남은 수다
cat /srv/vault/status.txt
echo 1 > /tmp/need.txt

# 키는 서로 다른 사람이 vault operator unseal 로 하나씩 넣는다. 재시작하면 다시 봉인되므로 자동 봉인 해제(KMS 등)를 쓰는 곳도 많다''',
    2: '''# secret/ 엔진의 버전(version)이 2 인지 본다. KV v2 의 비밀은 실제로 secret/data/ 아래에 있다
cat /srv/vault/secrets-list.txt

```edit /srv/vault/app-read.hcl
-path "secret/app/*" {
+path "secret/data/app/*" {
   capabilities = ["read"]
```

# KV v2 는 읽기·쓰기가 secret/data/..., 목록은 secret/metadata/... 경로로 간다. vault kv 명령은 이를 숨겨 주지만 정책은 실제 경로로 써야 한다''',
    3: '''# 읽기만 하는 앱에는 read 하나면 된다
```edit /srv/vault/shop-api.hcl
 path "secret/data/shop/*" {
-  capabilities = ["create", "read", "update", "delete", "list", "sudo"]
+  capabilities = ["read"]
 }
```

# 앱마다 정책을 나누고 필요한 권한만 준다. 토큰이 새어도 그 앱의 비밀을 읽는 데서 피해가 멈춘다''',
    4: EX + '''# 만료가 없는 토큰은 ttl 이 0s 이고 expire_time 이 <nil> 이다
grep -E '^(ttl|expire_time)' /srv/vault/token-*.txt

# 그 파일의 accessor 를 보고 적는다
grep accessor /srv/vault/token-batch-report.txt
echo xm7o6ec759kirkejfe8cqxmf > /tmp/accessor.txt

# 만료 없는 root 토큰은 초기 설정 뒤 vault token revoke -accessor 로 폐기하고, 필요할 때 vault operator generate-root 로 다시 만든다''',
    5: '''# cron 은 % 를 줄바꿈으로 바꿔 읽는다. 앞에 \\ 를 붙이면 글자 그대로 넘긴다
```edit /srv/vault/vault-snapshot.cron
-0 2 * * * root /usr/local/bin/vault operator raft snapshot save /backup/vault/vault-$(date +%F).snap
+0 2 * * * root /usr/local/bin/vault operator raft snapshot save /backup/vault/vault-$(date +\\%F).snap
```

# crontab 의 % 는 줄바꿈으로 바뀐다. \\% 로 쓰거나, 명령을 스크립트 파일로 빼서 cron 에는 스크립트 경로만 둔다'''
})

if __name__ == '__main__':
    preview(b)
