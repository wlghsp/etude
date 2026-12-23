import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1488: 배포 파이프라인 단원 157(시크릿 관리) 실습 — 세트 1469 뒤에 둔다. 실습 6개 + 퀴즈 2개(실습 75%).
# 근거: 2026-12-18 4차 보강. 단원 157 은 실습 비율 41%(110·111 Vault 퀴즈 세트가 크다). 기존: 110·111(Vault 퀴즈), 1008(Vault 기록), 1050(git 유출·인증서),
#   1222(Secret 풀기·감사 로그·KV 버전·계정 두 개 로테이션·남은 동적 계정), 1469(/proc environ·옵션 파일·암호화 설정 고치기·HUP 토큰 교체·덤프 가리기).
# 샌드박스 linux(etude-linux, git 2.34, OpenSSL 3.0.2). Vault·sops·age 는 없으므로 진짜 git·openssl 로 한다.
# 비교한 세트: 1050(처음 들어간 커밋 찾기 -S·filter-branch 로 지우기·pre-commit 훅·.env 를 git rm --cached·인증서 만료·키 짝),
#   1469:3(openssl enc 파일 하나를 평문 없이 고치기), 1469:4·1222:4(재시작 없는/계정 두 개 로테이션), 1221:5·6(set -x 로그), 1220:5(Jenkinsfile 크리덴셜).
#   새 각도: 유출 키가 든 릴리스 태그(tag --contains 함정, 트리로 판정), 원격에 실제로 올라간 키만 고르기(amend·로컬 브랜치·stash·fetch 안 한 원격 브랜치),
#   원격 주소(url·pushurl)에 박힌 토큰을 credential store 로 옮기기, 받는 사람 공개키로 봉투 암호화(RSA 크기 한계), 반쯤 끝난 키 교체를 망가뜨리지 않고 마저 다시 암호화,
#   부정 규칙(!config/**)이 비밀을 다시 넣는 .gitignore 를 check-ignore -v 로 고치고 ls-files -ci 로 추적 끊기. 겹치는 기간(rotation overlap)은 퀴즈로만(실습은 1469:4·1222:4).
# 정답 기준값은 /var/tmp/.lab_* (위협 모델: 학습자는 root, 신뢰). 채점은 dash.

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

CLEAN = r'''umask 022
git config --global user.name lab; git config --global user.email lab@example.com; git config --global advice.detachedHead false
r() { tr -dc 'a-z0-9' < /dev/urandom | head -c "$1"; }
n() { echo $(( $(od -An -N1 -tu1 /dev/urandom) % $1 )); }
'''

def setup(body):
    return put('/var/tmp/.s.sh', 'set -e\n' + CLEAN + body) + ' && sh /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'

# 평문이 남은 곳 찾기(채점용). /var/tmp/.lab_* 는 기준값이라 뺀다
def leftover(var):
    return f'[ -z "$(grep -rlsF -- "{var}" /srv /tmp /root /home /opt /var/tmp /dev/shm 2>/dev/null | grep -v "^/var/tmp/.lab_")" ]'

# 1: 결제 키가 v1.a~v1.(b-1) 에 들어 있다가 빠졌고, 핫픽스 태그 하나에 스크립트로 다시 들어갔다
S1 = setup(r'''rm -rf /srv/api /srv/incident.txt /tmp/leaked_tags.txt /var/tmp/.lab_tags
mkdir -p /srv/api/config /srv/api/scripts; cd /srv/api; git init -q -b main
K="sk_live_$(r 24)"
a=$(( $(n 2) + 1 )); b=$(( a + 2 + $(n 2) )); h=$(n 6)
echo "print('api')" > app.py; printf '#!/bin/sh\ncurl -s -H "Authorization: Bearer $PAYMENT_SECRET_KEY" https://api.pay.example/v1/ping\n' > scripts/smoke.sh
: > /var/tmp/.lab_tags
for i in 0 1 2 3 4 5 6; do
  if [ $i -ge $a ] && [ $i -lt $b ]; then printf 'provider: pg\nsecret_key: %s\n' "$K"; m='결제 설정 정리'; echo v1.$i >> /var/tmp/.lab_tags
  else printf 'provider: pg\nsecret_key: ${PAYMENT_SECRET_KEY}\n'; m='기능 개선'; fi > config/payment.yml
  [ $i = $b ] && m='결제 키는 환경 변수로'
  echo "VERSION = '1.$i'" > version.py; git add -A; git commit -qm "$m"
  if [ $((i % 2)) = 0 ]; then git tag -a v1.$i -m "릴리스 1.$i"; else git tag v1.$i; fi
done
git checkout -q -b hotfix v1.$h
printf '#!/bin/sh\ncurl -s -H "Authorization: Bearer %s" https://api.pay.example/v1/ping\n' "$K" > scripts/smoke.sh
echo "VERSION = '1.$h.1'" > version.py; git add -A; git commit -qm '긴급 수정: 스모크 테스트 고침'; git tag -a v1.$h.1 -m "핫픽스 1.$h.1"
echo v1.$h.1 >> /var/tmp/.lab_tags; sort -u -o /var/tmp/.lab_tags /var/tmp/.lab_tags
git checkout -q main
printf '보안팀 알림\n- 외부에 샌 결제 키: %s\n- 이 키가 들어 있는 릴리스(태그)는 배포본을 회수하고 다시 빌드해야 합니다.\n' "$K" > /srv/incident.txt
''')

# 2: 키 다섯 개. 원격에 올라간 것은 두 개(지운 커밋, 다른 사람이 올린 원격 브랜치)
S2 = setup(r'''rm -rf /srv/remote /srv/shop /srv/scan /tmp/rotate.txt /var/tmp/.lab_rotate
mkdir -p /srv/remote /srv/scan; git init -q --bare -b main /srv/remote/shop.git
git clone -q /srv/remote/shop.git /srv/shop 2>/dev/null; cd /srv/shop
k() { echo "AKIA$(tr -dc 'A-Z0-9' < /dev/urandom | head -c 16)"; }
KA=$(k); KB=$(k); KC=$(k); KD=$(k); KE=$(k)
echo '# shop' > README.md; git add -A; git commit -qm '처음'; git push -q origin main 2>/dev/null
printf 'AWS_ACCESS_KEY_ID=%s\n' "$KA" > deploy.env; git add -A; git commit -qm '배포 설정 추가'; git push -q origin main 2>/dev/null
git rm -q deploy.env; git commit -qm '배포 설정은 저장소 밖으로'; git push -q origin main 2>/dev/null
printf 'AWS_ACCESS_KEY_ID=%s\n' "$KB" > ci.env; echo 'CI 안내' >> README.md; git add -A; git commit -qm 'CI 설정'
git rm -q --cached ci.env; rm -f ci.env; git commit -q --amend -m 'CI 안내'; git push -q origin main 2>/dev/null
git checkout -q -b wip; printf 'key=%s\n' "$KC" > notes.txt; git add -A; git commit -qm '작업 중'; git checkout -q main
git clone -q /srv/remote/shop.git /var/tmp/.o 2>/dev/null; cd /var/tmp/.o; git checkout -q -b feature/export
printf '#!/bin/sh\nAWS_ACCESS_KEY_ID=%s aws s3 cp out.csv s3://shop-export/\n' "$KD" > export.sh; git add -A; git commit -qm '내보내기 스크립트'
git push -q origin feature/export 2>/dev/null; cd /; rm -rf /var/tmp/.o
cd /srv/shop; printf 'AWS_ACCESS_KEY_ID=%s\n' "$KE" > local.env; git add local.env; git stash -q
printf '%s\n' "$KA" "$KD" | sort > /var/tmp/.lab_rotate
{ echo '# 비밀 스캐너가 찾은 AWS 액세스 키 (개발자 PC 의 /srv/shop 과 사내 저장소를 함께 훑은 결과)'; printf '%s\n' "$KA" "$KB" "$KC" "$KD" "$KE" | shuf; } > /srv/scan/report.txt
''')

# 3: 저장소 다섯 개. 토큰이 url·pushurl 에 박혀 있다
S3 = setup(r'''rm -rf /srv/repos /root/.git-credentials /root/.config/git/credentials /var/tmp/.lab_t1 /var/tmp/.lab_t2 /var/tmp/.lab_urls
git config --global --unset-all credential.helper 2>/dev/null || true
T1="tok_$(r 32)"; T2="tok_$(r 32)"; echo "$T1" > /var/tmp/.lab_t1; echo "$T2" > /var/tmp/.lab_t2
mk() { git init -q -b main /srv/repos/$1; git -C /srv/repos/$1 remote add origin "$2"; }
mk billing "https://deploy:$T1@git.corp.example/team/billing.git"
mk catalog "https://git.corp.example/team/catalog.git"; git -C /srv/repos/catalog remote set-url --push origin "https://deploy:$T1@git.corp.example/team/catalog.git"
mk search "https://ci-bot:$T2@mirror.corp.example/search/search.git"; git -C /srv/repos/search remote add upstream "https://git.corp.example/team/search.git"
mk notify "https://git.corp.example/team/notify.git"
mk docs "git@git.corp.example:team/docs.git"
for r in billing catalog docs notify search; do git -C /srv/repos/$r config --get-regexp '^remote\..*url$' | sed -E "s#^#$r #; s#//[^/@]*@#//#"; done > /var/tmp/.lab_urls
''')

# 4: 넘길 설정 파일과 운영팀 공개키
S4 = setup(r'''rm -rf /srv/handoff /var/tmp/.lab_ops.key /var/tmp/.lab_env_sum /var/tmp/.lab_env_pw /dev/shm/* 2>/dev/null || true
mkdir -p /srv/handoff; cd /srv/handoff
( umask 077; openssl genpkey -algorithm RSA -pkeyopt rsa_keygen_bits:2048 -out /var/tmp/.lab_ops.key 2>/dev/null )
openssl pkey -in /var/tmp/.lab_ops.key -pubout -out ops.pub.pem
P="$(r 28)"; echo "$P" > /var/tmp/.lab_env_pw
{ echo '# 운영 DB 이관 정보 (운영팀 전달용)'; echo 'DB_HOST=db-prod-01.corp.example'; echo 'DB_PORT=3306'; echo 'DB_NAME=shop'; echo 'DB_USER=shop_app'
  echo "DB_PASSWORD=$P"; echo 'DB_READONLY_USER=shop_ro'; echo "DB_READONLY_PASSWORD=$(r 28)"; echo 'REPLICA_HOST=db-prod-02.corp.example'
  echo "REPLICATION_PASSWORD=$(r 28)"; echo "BACKUP_S3_KEY=AKIA$(tr -dc 'A-Z0-9' < /dev/urandom | head -c 16)"; echo "BACKUP_S3_SECRET=$(r 40)"
  echo '# 이관 창: 토요일 02:00~04:00, 연락: 운영팀 당직'; echo '# 바꾼 뒤에는 앱 서버 4대의 /etc/shop/db.env 를 함께 갱신한다'; } > db.env
sha256sum < db.env > /var/tmp/.lab_env_sum
''')

# 5: 파일 여섯 개 중 둘은 이미 새 키로 바뀌어 있다
FILES5 = 'db cache mail payment search queue'
S5 = setup(r'''rm -rf /srv/secrets /etc/app /var/tmp/.lab_s5; mkdir -p /srv/secrets /etc/app /var/tmp/.lab_s5
( umask 077; openssl rand -hex 32 > /etc/app/key.old; openssl rand -hex 32 > /etc/app/key.new )
cp /etc/app/key.old /var/tmp/.lab_s5/old; cp /etc/app/key.new /var/tmp/.lab_s5/new
done2=$(printf '%s\n' ''' + FILES5 + r''' | shuf -n 2 | tr '\n' ' ')
for f in ''' + FILES5 + r'''; do
  U=$(echo $f | tr a-z A-Z); p="$(r 24)"; echo "$p" >> /var/tmp/.lab_s5/pw
  printf '%s_USER=svc_%s\n%s_PASSWORD=%s\n' "$U" "$f" "$U" "$p" > /var/tmp/.lab_s5/plain
  sha256sum < /var/tmp/.lab_s5/plain > /var/tmp/.lab_s5/$f.sum
  case " $done2 " in *" $f "*) k=/etc/app/key.new;; *) k=/etc/app/key.old;; esac
  openssl enc -aes-256-cbc -pbkdf2 -pass file:$k -in /var/tmp/.lab_s5/plain -out /srv/secrets/$f.enc
done
rm -f /var/tmp/.lab_s5/plain
printf '키 교체 작업 기록\n- 새 키: /etc/app/key.new, 옛 키: /etc/app/key.old\n- 다시 암호화 스크립트가 중간에 멈춤(어디까지 했는지 기록 없음)\n- 남은 일: 모든 파일을 새 키로, 끝나면 옛 키 폐기\n' > /srv/secrets/ROTATION.txt
''')

# 6: 부정 규칙 때문에 키·.env.production 이 추적되고 있다
GI6 = '''# 비밀은 올리지 않는다
*.key
*.pem
.env
secrets/

# 설정 파일은 모두 저장소에 둔다
!config/**
'''
S6 = setup(r'''rm -rf /srv/web /var/tmp/.lab_s6; mkdir -p /srv/web /var/tmp/.lab_s6; cd /srv/web; git init -q -b main
mkdir -p config/tls certs
''' + put('.gitignore', GI6) + r'''
echo 'port: 8080' > config/app.yml; echo 'pool: 10' > config/db.yml; echo '# web' > README.md
printf 'DB_PASSWORD=\nAPI_TOKEN=\n' > .env.example
printf -- '-----BEGIN CERTIFICATE-----\nMIIB%s\n-----END CERTIFICATE-----\n' "$(r 40)" > certs/ca.crt
git add -A; git commit -qm '처음'
printf -- '-----BEGIN PRIVATE KEY-----\nMIIE%s\n-----END PRIVATE KEY-----\n' "$(r 60)" > config/tls/server.key
printf 'DB_PASSWORD=%s\nAPI_TOKEN=%s\n' "$(r 20)" "$(r 32)" > .env.production
echo 'timeout: 30' >> config/app.yml
git add -A; git commit -qm '운영 설정 추가'
for f in config/tls/server.key .env.production; do sha256sum < $f > /var/tmp/.lab_s6/$(echo $f | tr / _).sum; done
git rev-parse HEAD > /var/tmp/.lab_s6/head
''')

IGN = 'config/tls/k$R.key config/k$R.pem certs/k$R.key svc$R/.env .env.stg$R config/.env.local svc$R/.env.prod a$R/secrets/x.yml config/secrets/db$R.yml'
KEEP = 'config/app$R.yml config/db/r$R.yml .env.example svc$R/.env.example certs/ca.crt README.md'

b = SetBuilder(1488, '시크릿 손연습 2: 키가 든 릴리스 태그, 원격에 올라간 키만 고르기, 원격 주소의 토큰 치우기, 공개키로 봉투 암호화, 반쯤 끝난 키 교체, 비밀을 다시 넣는 .gitignore',
               '진짜 git·openssl 로 시크릿 사고 뒤처리를 합니다. 샌 키가 든 릴리스를 트리로 가려내고, 원격에 실제로 올라간 키만 골라 교체 목록을 만들고, 원격 주소에 박힌 토큰을 자격 증명 저장소로 옮기고, '
               '받는 사람 공개키로만 열리게 파일을 봉투 암호화하고, 중간에 멈춘 키 교체를 망가뜨리지 않고 마저 끝내고, 비밀을 다시 넣는 .gitignore 규칙을 고칩니다.',
               'linux', '배포 파이프라인', 157, 0, '🔐',
               [{"title": "git-grep / git-log -S (pickaxe)", "url": "https://git-scm.com/docs/git-log"},
                {"title": "git-credential-store", "url": "https://git-scm.com/docs/git-credential-store"},
                {"title": "gitignore 와 git check-ignore", "url": "https://git-scm.com/docs/gitignore"},
                {"title": "openssl enc / pkeyutl", "url": "https://docs.openssl.org/3.0/man1/openssl-pkeyutl/"},
                {"title": "OWASP Secrets Management Cheat Sheet", "url": "https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html"}], 1488)
b.use_case = '키가 샌 뒤 어떤 릴리스·저장소를 손봐야 하는지 가려내고, 비밀을 안전하게 넘기거나 새 키로 바꾸고, 다시 새지 않게 막을 때 그대로 써요.'

# 1
b.nt('샌 결제 키가 들어 있는 릴리스 태그 모두 찾기',
     '`/srv/incident.txt` 에 외부에 샌 결제 키가 적혀 있습니다. `/srv/api` 저장소의 릴리스 태그 가운데 **그 태그의 파일들 안에 이 키가 들어 있는 것**을 모두 찾아, '
     '태그 이름을 한 줄에 하나씩 `/tmp/leaked_tags.txt` 에 쓰세요. 이 태그들의 배포본은 회수하고 다시 빌드합니다.\n\n'
     '키는 한동안 들어 있다가 빠졌고, 핫픽스 브랜치에도 태그가 있습니다.',
     '키가 처음 들어간 커밋을 찾아 `git tag --contains` 로 뽑으면, 키를 지운 뒤의 태그까지 나옵니다. 태그마다 그 시점의 파일 내용을 직접 뒤지는 쪽이 정확합니다. '
     '`git grep 문자열 <태그>` 는 그 태그의 트리를 검색합니다(`git grep -q` 는 출력 없이 찾았는지만 종료 코드로, `git grep -F` 는 정규식이 아닌 글자 그대로 찾기).',
     "cd /srv/api\nK=$(grep -o 'sk_live_[a-z0-9]*' /srv/incident.txt)\n"
     "for t in $(git tag); do git grep -qF \"$K\" \"$t\" && echo \"$t\"; done | sort > /tmp/leaked_tags.txt\ncat /tmp/leaked_tags.txt\n"
     "git tag --contains $(git log --all --format=%H -S \"$K\" | tail -1)      # 비교용: 지운 뒤의 태그까지 섞여 나온다\n\n"
     "# --contains 는 '그 커밋 뒤에 있는가'만 본다. 뒤에서 키를 지웠으면 그 태그는 깨끗하다\n"
     "# 다른 브랜치(핫픽스)의 태그는 다른 파일에 키를 넣었을 수 있어, 경로를 정하지 않고 트리 전체를 검색한다",
     S1,
     [chk('/tmp/leaked_tags.txt 에 태그 이름만 한 줄씩 썼다', '[ -s /tmp/leaked_tags.txt ] && ! grep -vqE "^[[:space:]]*v[0-9.]+[[:space:]]*$" /tmp/leaked_tags.txt'),
      chk('키가 든 태그를 모두, 그것만 골랐다', '[ -s /var/tmp/.lab_tags ] && [ "$(grep . /tmp/leaked_tags.txt | tr -d " \\t" | sort -u)" = "$(sort -u /var/tmp/.lab_tags)" ]')])

# 2
b.nt('원격에 실제로 올라간 키만 골라 교체 목록 만들기',
     '비밀 스캐너가 AWS 액세스 키 다섯 개를 찾았습니다(`/srv/scan/report.txt`). 개발자 PC 의 클론 `/srv/shop` 에서 찾은 것과 사내 저장소에서 찾은 것이 섞여 있습니다.\n\n'
     '사내 저장소(원격 `origin`, 실제 위치 `/srv/remote/shop.git`)에 **한 번이라도 올라간** 키는 다른 사람이 이미 받아 갔을 수 있으니 바로 폐기해야 합니다. '
     '그런 키만 한 줄에 하나씩 `/tmp/rotate.txt` 에 쓰세요. 올라간 뒤 다음 커밋에서 지운 것도 포함합니다.',
     '`git log -S 문자열` 은 그 문자열을 넣거나 뺀 커밋을 찾습니다. 어느 참조에서 찾느냐가 핵심입니다: `--all` 은 로컬 브랜치와 stash 까지 보고, `--remotes` 는 원격 추적 브랜치만 봅니다. '
     '원격 추적 브랜치는 마지막 `git fetch` 때의 모습입니다(`git fetch -q` 는 진행 출력 없이 받기, `git branch -r` 은 원격 추적 브랜치 목록).',
     "cd /srv/shop\ngit fetch -q origin      # 다른 사람이 올린 원격 브랜치까지 받아 온다\ngit branch -r\n"
     "for k in $(grep -o 'AKIA[A-Z0-9]*' /srv/scan/report.txt); do\n  [ -n \"$(git log --remotes --format=%H -S \"$k\")\" ] && echo \"$k\"\ndone | sort > /tmp/rotate.txt\ncat /tmp/rotate.txt\n"
     "# 원격에서 직접 확인해도 된다: git -C /srv/remote/shop.git log --all --oneline -S 키\n\n"
     "# --all 은 올리지 않은 wip 브랜치와 stash 까지 잡고, amend 로 덮은 커밋(reflog 에만 남음)은 못 잡는다. fetch 없이 --remotes 만 보면 남이 올린 브랜치를 놓친다\n"
     "# 올리지 않은 키도 PC 에서 지워야 하지만(reflog expire, stash drop, gc), 폐기 우선순위는 이미 퍼진 키가 먼저다",
     S2,
     [chk('/tmp/rotate.txt 에 키만 한 줄씩 썼다', '[ -s /tmp/rotate.txt ] && ! grep -vqE "^[[:space:]]*AKIA[A-Z0-9]{16}[[:space:]]*$" /tmp/rotate.txt'),
      chk('원격에 올라간 키를 모두, 그것만 골랐다', '[ -s /var/tmp/.lab_rotate ] && [ "$(grep . /tmp/rotate.txt | tr -d " \\t" | sort -u)" = "$(cat /var/tmp/.lab_rotate)" ]')])

# 3
FILL = 'printf "protocol=https\\nhost=%s\\n\\n" "$2" | (cd /srv/repos/$1 && GIT_TERMINAL_PROMPT=0 GIT_ASKPASS=/bin/false SSH_ASKPASS= git credential fill 2>/dev/null) | grep -qxF "password=$3"'
b.nt('원격 주소에 박힌 토큰을 자격 증명 저장소로 옮기기',
     '`/srv/repos` 아래 저장소 다섯 개 중 몇 개는 원격 주소에 배포 토큰이 그대로 들어 있습니다(`https://사용자:토큰@호스트/...`). '
     '`.git/config` 는 누구나 읽을 수 있고, 저장소를 복사하거나 `git remote -v` 를 화면에 띄울 때 토큰이 함께 나갑니다.\n\n'
     '- 모든 저장소의 원격 주소에서 토큰을 빼세요. 호스트·경로는 그대로여야 합니다(사용자 이름은 남겨도 됩니다).\n'
     '- 토큰은 git 자격 증명 도우미 `store` 로 옮겨, 그 저장소에서 git 이 호스트별로 같은 토큰을 꺼내 쓸 수 있게 하세요.\n'
     '- 토큰이 든 파일은 주인만 읽을 수 있어야 합니다.',
     '`git config --get-regexp \'^remote\\..*url$\'` 는 `url` 과 `pushurl` 을 모두 보여 줍니다. push 주소가 따로 있는 저장소도 있습니다. '
     '`printf \'url=https://사용자:토큰@호스트/경로\\n\\n\' | git credential approve` 는 설정된 도우미에 그 자격 증명을 저장합니다. 꺼내 보기는 `git credential fill`.',
     "cd /srv/repos\ngit config --global credential.helper store      # ~/.git-credentials 에 600 으로 저장한다\n"
     "for r in *; do\n  git -C $r config --get-regexp '^remote\\..*url$' | while read k u; do\n    case \"$u\" in https://*:*@*)\n"
     "      printf 'url=%s\\n\\n' \"$u\" | git credential approve\n"
     "      git -C $r config \"$k\" \"$(echo \"$u\" | sed -E 's#//([^:/@]+):[^@]*@#//\\1@#')\";;\n    esac\n  done\ndone\n"
     "grep -rn 'tok_' /srv/repos/*/.git/config; ls -l ~/.git-credentials\n"
     "printf 'protocol=https\\nhost=git.corp.example\\n\\n' | git credential fill\n\n"
     "# git remote get-url origin 은 fetch 주소만 보여 준다. pushurl 에 숨은 토큰은 --get-regexp 나 git remote -v 로 봐야 보인다\n"
     "# 토큰을 지우기만 하면 다음 push 가 막힌다. 먼저 도우미에 넣고 주소를 바꾼다. store 는 평문 파일이니 가능하면 OS 키체인·단기 토큰을 쓴다",
     S3,
     [chk('저장소 설정에 토큰이 남아 있지 않다', '[ -s /var/tmp/.lab_t1 ] && ! grep -rqsF -e "$(cat /var/tmp/.lab_t1)" -e "$(cat /var/tmp/.lab_t2)" /srv/repos'),
      chk('원격 주소의 호스트·경로가 그대로다',
          '[ "$(for r in billing catalog docs notify search; do git -C /srv/repos/$r config --get-regexp "^remote\\..*url$" | sed -E "s#^#$r #; s#//[^/@]*@#//#"; done)" = "$(cat /var/tmp/.lab_urls)" ]'),
      chk('git 이 호스트별로 맞는 토큰을 꺼내 쓴다',
          'f() { ' + FILL + '; }; f billing git.corp.example "$(cat /var/tmp/.lab_t1)" && f catalog git.corp.example "$(cat /var/tmp/.lab_t1)" && f search mirror.corp.example "$(cat /var/tmp/.lab_t2)"'),
      chk('토큰이 든 파일은 주인만 읽을 수 있다',
          'for f in $(grep -rlsF -e "$(cat /var/tmp/.lab_t1)" -e "$(cat /var/tmp/.lab_t2)" /root /etc /home /opt /srv /tmp 2>/dev/null); do [ -z "$(find "$f" -perm /077)" ] || exit 1; done; exit 0')])

# 4
# 운영팀 개인키로 비밀문구를 풀어(PKCS#1 v1.5, OAEP-SHA1, OAEP-SHA256) db.env.enc 가 원래대로 풀리면 K 에 비밀문구 첫 줄을 둔다. 임시 파일은 바로 지운다
PASS4 = ('d=/var/tmp/.lab_chk; K=; for o in "" "-pkeyopt rsa_padding_mode:oaep" "-pkeyopt rsa_padding_mode:oaep -pkeyopt rsa_oaep_md:sha256"; do rm -f $d; '
         'openssl pkeyutl -decrypt -inkey /var/tmp/.lab_ops.key $o -in /srv/handoff/db.pass.enc -out $d 2>/dev/null || continue; '
         '[ "$(openssl enc -d -aes-256-cbc -pbkdf2 -pass file:$d -in /srv/handoff/db.env.enc 2>/dev/null | sha256sum)" = "$(cat /var/tmp/.lab_env_sum)" ] && { K=$(head -n1 $d); rm -f $d; break; }; done; rm -f $d; ')
DEC4 = PASS4 + '[ -n "$K" ]'
b.nt('운영팀 공개키로만 열리게 설정 파일 넘기기 (봉투 암호화)',
     '`/srv/handoff/db.env` 에 운영 DB 비밀번호가 여럿 들어 있습니다. 이 파일을 메신저로 운영팀에 넘겨야 하는데, 운영팀의 개인키로만 열 수 있어야 합니다. 운영팀 공개키는 `/srv/handoff/ops.pub.pem` 입니다.\n\n'
     '1. 무작위 비밀문구를 만들어 `openssl enc -aes-256-cbc -pbkdf2` (반복 횟수는 기본값)로 `db.env` 를 `/srv/handoff/db.env.enc` 로 암호화하세요. 비밀문구는 `-pass file:` 로 넘깁니다.\n'
     '2. 그 비밀문구 파일을 운영팀 공개키로 암호화해 `/srv/handoff/db.pass.enc` 로 두세요.\n'
     '3. 끝나면 `/srv/handoff` 에는 `db.env.enc`·`db.pass.enc`·`ops.pub.pem` 만 남고, 평문(`db.env` 내용과 비밀문구)은 **어디에도** 남지 않아야 합니다.',
     'RSA 는 키 크기보다 작은 데이터만 바로 암호화할 수 있습니다(2048비트 키면 200여 바이트). 그래서 큰 파일은 대칭키로 암호화하고, 그 작은 대칭키만 공개키로 암호화합니다. '
     '공개키로 암호화할 때는 `openssl pkeyutl -encrypt -pubin -inkey 공개키`. 무작위 비밀문구는 `openssl rand -hex 32`(32바이트를 16진수 글자로), `openssl enc -pass file:경로` 는 그 파일의 첫 줄을 비밀문구로 씁니다. '
     '비밀문구는 디스크가 아닌 `/dev/shm` 에 두고, 다 쓴 평문은 `shred -u 파일`(내용을 덮어쓴 뒤 지움)로 없앱니다.',
     "cd /srv/handoff\nopenssl pkeyutl -encrypt -pubin -inkey ops.pub.pem -in db.env -out /dev/null      # 파일이 커서 실패한다(data too large)\n"
     "( umask 077; openssl rand -hex 32 > /dev/shm/k )\n"
     "openssl enc -aes-256-cbc -pbkdf2 -pass file:/dev/shm/k -in db.env -out db.env.enc\n"
     "openssl pkeyutl -encrypt -pubin -inkey ops.pub.pem -in /dev/shm/k -out db.pass.enc\n"
     "shred -u db.env /dev/shm/k\nls /srv/handoff\n"
     "# 받는 쪽: openssl pkeyutl -decrypt -inkey ops.key -in db.pass.enc -out /dev/shm/k\n"
     "#         openssl enc -d -aes-256-cbc -pbkdf2 -pass file:/dev/shm/k -in db.env.enc\n\n"
     "# 비밀문구를 같은 메신저로 따로 보내면 둘 다 가진 사람은 누구나 연다. 공개키로 싸면 개인키를 가진 운영팀만 연다\n"
     "# 확인한다고 /tmp 에 풀어 두면 평문이 다시 생긴다. 확인은 파이프로(… | head) 하고 파일로 남기지 않는다",
     S4,
     [chk('폴더에 암호문 두 개와 공개키만 있다', '[ "$(ls -A /srv/handoff | tr "\\n" " ")" = "db.env.enc db.pass.enc ops.pub.pem " ]'),
      chk('운영팀 개인키로 비밀문구를 풀어 원래 파일을 되살릴 수 있다', DEC4),
      chk('평문 비밀번호가 남은 파일이 없다', 'P=$(cat /var/tmp/.lab_env_pw) && [ -n "$P" ] && ' + leftover('$P')),
      chk('비밀문구가 남은 파일이 없다', PASS4 + '[ -n "$K" ] && ' + leftover('$K'))])

# 5
DEC5 = 'openssl enc -d -aes-256-cbc -pbkdf2 -pass file:$2 -in /srv/secrets/$1.enc 2>/dev/null | sha256sum'
b.nt('중간에 멈춘 키 교체를 망가뜨리지 않고 마저 끝내기',
     '`/srv/secrets/*.enc` 여섯 파일은 `openssl enc -aes-256-cbc -pbkdf2 -pass file:키파일` 로 암호화돼 있습니다. 키를 `/etc/app/key.old` 에서 `/etc/app/key.new` 로 바꾸는 스크립트가 **중간에 멈췄고**, '
     '어느 파일까지 바뀌었는지 기록이 없습니다(`ROTATION.txt`).\n\n'
     '- 여섯 파일이 모두 **새 키로** 풀리고, 내용은 원래와 같아야 합니다. 파일 이름은 그대로입니다.\n'
     '- 옛 키로는 어느 파일도 풀리지 않아야 하고, 끝나면 옛 키 파일 `/etc/app/key.old` 를 없애세요(새 키 파일은 그대로).\n'
     '- 평문 파일을 디스크에 남기지 마세요.',
     '이미 새 키로 바뀐 파일을 옛 키로 풀면 실패합니다. 이때 실패를 무시하고 빈 결과를 새 키로 암호화해 덮어쓰면 그 파일은 영영 잃습니다. 파일마다 먼저 새 키로 풀리는지 보고, '
     '옛 키로 푼 결과가 제대로일 때만 바꿉니다. 풀기는 같은 명령에 `-d` 를 더합니다(`openssl enc -d -aes-256-cbc -pbkdf2 -pass file:키 -in 파일`). 내용은 `이름_USER=...`·`이름_PASSWORD=...` 두 줄입니다. '
     '틀린 키로 풀면 대개 실패로 끝나지만, 마지막 블록의 패딩이 우연히 맞으면(약 256번에 한 번) 깨진 바이트를 내보내고 종료 코드 0 으로 끝납니다. 그래서 종료 코드만 믿지 말고 풀린 내용의 모양도 함께 봅니다.',
     "cd /srv/secrets\nok() { echo \"$1\" | grep -qE '^[A-Z]+_PASSWORD=[a-z0-9]+$'; }      # 제대로 풀렸는지: 종료 코드 + 내용 모양\nfor f in *.enc; do\n"
     "  if p=$(openssl enc -d -aes-256-cbc -pbkdf2 -pass file:/etc/app/key.new -in $f 2>/dev/null) && ok \"$p\"; then echo \"$f: 이미 새 키\"; continue; fi\n"
     "  p=$(openssl enc -d -aes-256-cbc -pbkdf2 -pass file:/etc/app/key.old -in $f 2>/dev/null) && ok \"$p\" || { echo \"$f: 어느 키로도 안 풀림, 건드리지 않음\"; continue; }\n"
     "  printf '%s\\n' \"$p\" | openssl enc -aes-256-cbc -pbkdf2 -pass file:/etc/app/key.new -out $f.new && mv $f.new $f && echo \"$f: 바꿈\"\n"
     "done\nbad=0; for f in *.enc; do p=$(openssl enc -d -aes-256-cbc -pbkdf2 -pass file:/etc/app/key.new -in $f 2>/dev/null) && ok \"$p\" || bad=1; done\n"
     "[ $bad = 0 ] && shred -u /etc/app/key.old      # 모두 새 키로 풀릴 때만 옛 키를 없앤다\n\n"
     "# 틀린 키라도 마지막 블록 패딩이 우연히 맞으면(약 1/256) openssl 이 깨진 내용을 내고 0 으로 끝난다. 종료 코드만 보면 '이미 새 키'로 잘못 건너뛰어 그 파일을 잃는다\n"
     "# 평문은 변수와 파이프로만 넘겨 디스크에 쓰지 않는다. 새 파일에 쓴 뒤 mv 로 바꾸면 중간에 멈춰도 원본이 남는다",
     S5,
     [chk('여섯 파일이 모두 새 키로 원래 내용대로 풀린다',
          'f() { ' + DEC5 + '; }; [ -s /var/tmp/.lab_s5/new ] && cmp -s /etc/app/key.new /var/tmp/.lab_s5/new || exit 1; for x in ' + FILES5 + '; do [ "$(f $x /etc/app/key.new)" = "$(cat /var/tmp/.lab_s5/$x.sum)" ] || exit 1; done; exit 0'),
      chk('옛 키로는 어느 파일도 풀리지 않는다',
          'f() { ' + DEC5 + '; }; [ -s /var/tmp/.lab_s5/old ] || exit 1; for x in ' + FILES5 + '; do [ -s /srv/secrets/$x.enc ] || exit 1; [ "$(f $x /var/tmp/.lab_s5/old)" = "$(cat /var/tmp/.lab_s5/$x.sum)" ] && exit 1; done; exit 0'),
      chk('옛 키 파일이 없고, 평문 파일도 남지 않았다',
          '[ ! -e /etc/app/key.old ] && [ "$(ls -A /srv/secrets | grep -v "\\.enc$" | tr "\\n" " ")" = "ROTATION.txt " ] || exit 1; [ -s /var/tmp/.lab_s5/pw ] && [ -z "$(grep -rlsF -f /var/tmp/.lab_s5/pw /srv /tmp /root /home /opt /var/tmp /dev/shm 2>/dev/null | grep -v "^/var/tmp/.lab_")" ]')])

# 6
b.nt('비밀을 다시 들여보내는 .gitignore 고치고 추적 끊기',
     '`/srv/web` 의 `.gitignore` 에 `*.key` 가 있는데도 `config/tls/server.key` 가, 그리고 `.env.production` 이 커밋돼 버렸습니다. 규칙을 고치고 추적을 끊으세요.\n\n'
     '- 무시해야 하는 것: 어느 폴더에 있든 `*.key`·`*.pem`, `.env` 와 `.env.무엇` (단 `.env.example` 은 올린다), 어느 위치든 `secrets/` 폴더.\n'
     '- 올려야 하는 것: `config/` 아래 `.yml` 설정, `.env.example`, `certs/ca.crt`.\n'
     '- 이미 커밋된 비밀 파일은 저장소에서만 빼고(작업 폴더의 파일은 내용 그대로), 고친 `.gitignore` 와 함께 **새 커밋**으로 남기세요. 끝나면 `git status` 가 깨끗해야 합니다.',
     '`git check-ignore -v --no-index 경로` 는 그 경로에 마지막으로 걸린 규칙(파일:줄)을 보여 줍니다. 앞줄에서 무시해도 뒤의 `!` 규칙이 다시 포함시킵니다. '
     '`git ls-files -ci --exclude-standard` 는 추적 중인데 무시 규칙에 걸리는 파일을 보여 줍니다.',
     "cd /srv/web\ngit check-ignore -v --no-index config/tls/server.key .env.production      # !config/** 가 이겼고, .env.production 은 아무 규칙에도 안 걸린다\n"
     "cat > .gitignore <<'EOF'\n# 비밀은 올리지 않는다\n*.key\n*.pem\n.env\n.env.*\n!.env.example\nsecrets/\nEOF\n"
     "git ls-files -ci --exclude-standard      # 이제 무시되는데 추적 중인 파일\n"
     "git ls-files -ci --exclude-standard -z | xargs -0 git rm -q --cached\n"
     "git add .gitignore && git commit -qm '비밀 파일 추적 끊기, 무시 규칙 고침'\ngit status --short; git check-ignore -v --no-index config/tls/new.key\n\n"
     "# 규칙은 아래로 갈수록 우선한다. 넓은 ! 규칙(!config/**)은 위에서 막은 것을 되살리니 꼭 필요한 것만 좁게 쓴다\n"
     "# 추적을 끊어도 예전 커밋에는 남는다. 이미 올라간 키는 교체가 먼저다",
     S6,
     [chk('비밀 경로는 모두 무시되고, 올릴 파일은 무시되지 않는다',
          'cd /srv/web || exit 1; R=$(od -An -N2 -tu2 /dev/urandom | tr -d " "); for p in ' + IGN + '; do git check-ignore -q --no-index "$p" || exit 1; done; '
          'for p in ' + KEEP + '; do git check-ignore -q --no-index "$p" && exit 1; done; exit 0'),
      chk('비밀 파일 추적이 끊겼고 작업 폴더의 파일은 그대로다',
          'cd /srv/web && [ -z "$(git ls-files -ci --exclude-standard)" ] && ! git ls-files --error-unmatch config/tls/server.key >/dev/null 2>&1 && ! git ls-files --error-unmatch .env.production >/dev/null 2>&1 && '
          'git ls-files --error-unmatch .env.example config/app.yml config/db.yml certs/ca.crt >/dev/null 2>&1 && '
          '[ "$(sha256sum < config/tls/server.key)" = "$(cat /var/tmp/.lab_s6/config_tls_server.key.sum)" ] && [ "$(sha256sum < .env.production)" = "$(cat /var/tmp/.lab_s6/.env.production.sum)" ]'),
      chk('새 커밋으로 남겼고 남은 변경이 없다',
          'cd /srv/web && [ -s /var/tmp/.lab_s6/head ] && git merge-base --is-ancestor "$(cat /var/tmp/.lab_s6/head)" HEAD && [ "$(git rev-parse HEAD)" != "$(cat /var/tmp/.lab_s6/head)" ] && [ -z "$(git status --porcelain)" ] && '
          '[ "$(git show HEAD:config/app.yml 2>/dev/null)" = "$(cat config/app.yml)" ]')])

b.choice('겹쳐 받는 기간을 끝내도 되는 때',
         'API 토큰 서명 키를 바꿉니다. 토큰 유효 기간은 1시간이고, 발급 서버 여러 대가 서명하고 검증 서비스가 확인합니다. '
         '검증 서비스에 새 키를 먼저 넣어 **옛 키와 새 키를 둘 다** 받게 했고, 그다음 발급 서버들을 새 키로 바꿨습니다. 검증 서비스에서 옛 키를 빼도 되는 가장 이른 때는?',
         '옛 키로 서명된 토큰이 언제까지 들어올 수 있는지 생각해 보세요.',
         ['마지막 발급 서버가 새 키로 바뀐 뒤 토큰 유효 기간(1시간)이 지났을 때',
          '발급 서버들이 모두 새 키로 서명하기 시작한 것을 로그로 확인한 바로 그때',
          '검증 서비스의 오류율이 새 키를 넣은 뒤 10분 동안 전혀 오르지 않았을 때',
          '옛 키로 서명된 토큰이 지난 5분 동안 검증 로그에 한 건도 보이지 않았을 때'], 0,
         '마지막 발급 서버가 바뀌기 직전에 옛 키로 서명한 토큰도 1시간 동안은 정상 토큰입니다. 그래서 겹쳐 받는 기간은 "모든 발급처가 바뀐 시점 + 최대 유효 기간"까지 둬야 합니다. '
         '바뀐 직후에 빼면 그 토큰을 든 사용자가 갑자기 거부됩니다. 오류율이나 최근 몇 분의 로그는 아직 쓰이지 않은 토큰을 보장하지 못합니다. 반대로 검증 쪽보다 발급 쪽을 먼저 바꾸면 새 토큰이 바로 거부됩니다.')

b.fill('추적 중인데 이제 무시되는 파일 보기',
       '`.gitignore` 를 고친 뒤, 이미 커밋돼 있어서 규칙과 상관없이 계속 추적되는 파일을 한 번에 보고 싶습니다. 빈칸에 들어갈 옵션은?',
       '"추적 중(cached)" 이면서 "무시 규칙에 걸리는(ignored)" 파일입니다.',
       'git ls-files {0} --exclude-standard',
       ['-ci', '-o', '-m', '-d'], [0],
       '`-c`(추적 중)와 `-i`(무시 규칙에 걸림)를 함께 쓰면 "규칙상 무시돼야 하는데 이미 추적 중인" 파일이 나옵니다. 이 목록을 `git rm --cached` 로 넘겨 추적을 끊습니다. '
       '`-o --exclude-standard` 는 추적하지 않으면서 무시되지도 않는 새 파일, `-m` 은 고친 파일, `-d` 는 지운 파일입니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: '''cat /srv/incident.txt
cd /srv/api
git tag

# 알림에 적힌 키를 변수에 담는다. 화면에서 복사해 넣어도 된다
key=$(grep -o 'sk_live_[a-z0-9]*' /srv/incident.txt)

# git grep 에 태그를 주면 그 태그의 파일 전체에서 찾는다. 찾은 태그만 적는다
for t in $(git tag); do
  git grep -q $key $t && echo $t
done > /tmp/leaked_tags.txt
cat /tmp/leaked_tags.txt

# --contains 는 '그 커밋 뒤에 있는가'만 본다. 뒤에서 키를 지웠으면 그 태그는 깨끗하다
# 다른 브랜치(핫픽스)의 태그는 다른 파일에 키를 넣었을 수 있어, 경로를 정하지 않고 트리 전체를 검색한다''',
    2: EX + '''cat /srv/scan/report.txt

# 다른 사람이 올린 브랜치까지 받아 온다
cd /srv/shop
git fetch origin; git branch -r

# -S 는 그 글자를 넣거나 뺀 커밋을 찾는다. --remotes 는 원격에 올라간 브랜치만 본다
for k in AKIASNXPSHMAUAMHJLBG AKIASQG7OC0VT2U03ZMF AKIAPSCX2H9TRN3U9PTY AKIAUT0WDSJ73UHDRKDA AKIA6DILZVULJYO85ASX; do
  echo "== $k"
  git log --remotes --oneline -S $k
done

# 커밋이 나온 키만 적는다
cat > /tmp/rotate.txt <<'EOF'
AKIASNXPSHMAUAMHJLBG
AKIASQG7OC0VT2U03ZMF
EOF

# --all 은 올리지 않은 wip 브랜치와 stash 까지 잡고, amend 로 덮은 커밋(reflog 에만 남음)은 못 잡는다. fetch 없이 --remotes 만 보면 남이 올린 브랜치를 놓친다
# 올리지 않은 키도 PC 에서 지워야 하지만(reflog expire, stash drop, gc), 폐기 우선순위는 이미 퍼진 키가 먼저다''',
    3: EX + '''# 저장소마다 주소를 모두 본다. fetch 주소와 push 주소가 다를 수 있다
cd /srv/repos
for r in *; do echo "== $r"; git -C $r config --get-regexp 'url$'; done

# store 도우미는 ~/.git-credentials 에 한 줄에 하나씩 https://사용자:토큰@호스트 꼴로 둔다
git config --global credential.helper store
install -m 600 /dev/null ~/.git-credentials
cat > ~/.git-credentials <<'EOF'
https://ci-bot:tok_w30tjx0j7vfj0ukcc0z9ljoqrcoy6e6m@mirror.corp.example
https://deploy:tok_nj7rt8vdp6powye6sugqchgmthvbyof1@git.corp.example
EOF
ls -l ~/.git-credentials

# 토큰이 든 주소를 토큰 없는 주소로 바꾼다
git -C billing config remote.origin.url https://deploy@git.corp.example/team/billing.git
git -C catalog config remote.origin.pushurl https://deploy@git.corp.example/team/catalog.git
git -C search config remote.origin.url https://ci-bot@mirror.corp.example/search/search.git

# 남은 토큰이 없는지, git 이 호스트에 맞는 토큰을 꺼내 오는지 본다
grep tok_ */.git/config
echo url=https://git.corp.example | git credential fill

# git remote get-url origin 은 fetch 주소만 보여 준다. pushurl 에 숨은 토큰은 --get-regexp 나 git remote -v 로 봐야 보인다
# 토큰을 지우기만 하면 다음 push 가 막힌다. 먼저 도우미에 넣고 주소를 바꾼다. store 는 평문 파일이니 가능하면 OS 키체인·단기 토큰을 쓴다''',
    5: EX + '''# 새 키로 하나씩 풀어 본다. cat -v 는 글자가 아닌 값이 화면을 어지럽히지 않게 한다
cd /srv/secrets
for f in *.enc; do echo "== $f"; openssl enc -d -aes-256-cbc -pbkdf2 -pass file:/etc/app/key.new -in $f | cat -v; done

# 이름_PASSWORD=값 이 제대로 나온 파일은 이미 새 키다. bad decrypt 나 깨진 글자가 나온 파일만 옛 키로 풀어 새 키로 다시 잠근다.
# && 로 이으면 옛 키로 풀기에 실패한 파일은 건드리지 않는다
for f in db.enc mail.enc payment.enc queue.enc; do
  p=$(openssl enc -d -aes-256-cbc -pbkdf2 -pass file:/etc/app/key.old -in $f) &&
  echo "$p" | openssl enc -aes-256-cbc -pbkdf2 -pass file:/etc/app/key.new -out $f.new &&
  mv $f.new $f
done

# 여섯 파일이 모두 새 키로 제대로 풀리는지 눈으로 확인한다
for f in *.enc; do echo "== $f"; openssl enc -d -aes-256-cbc -pbkdf2 -pass file:/etc/app/key.new -in $f | cat -v; done

# 여섯 개가 모두 제대로 나왔을 때만 옛 키를 없앤다. 하나라도 깨졌으면 여기서 멈춘다
shred -u /etc/app/key.old; ls /etc/app /srv/secrets

# 틀린 키라도 마지막 블록 패딩이 우연히 맞으면(약 1/256) openssl 이 깨진 내용을 내고 0 으로 끝난다. 종료 코드만 보면 '이미 새 키'로 잘못 건너뛰어 그 파일을 잃는다
# 평문은 변수와 파이프로만 넘겨 디스크에 쓰지 않는다. 새 파일에 쓴 뒤 mv 로 바꾸면 중간에 멈춰도 원본이 남는다''',
    6: '''# 어느 규칙 때문에 무시되지 않는지 본다. !config/** 가 위의 *.key 를 되살렸고, .env.production 에 맞는 규칙은 없다
cd /srv/web && git check-ignore -v --no-index config/tls/server.key .env.production

```edit /srv/web/.gitignore
 .env
+.env.*
+!.env.example
 secrets/
-
-# 설정 파일은 모두 저장소에 둔다
-!config/**
```

# --cached 는 저장소에서만 빼고 작업 폴더의 파일은 남긴다
cd /srv/web && git rm --cached config/tls/server.key .env.production
cd /srv/web && git add .gitignore && git commit -m '비밀 파일 추적 끊기, 무시 규칙 고침'
cd /srv/web && git status --short; git ls-files

# 규칙은 아래로 갈수록 우선한다. 넓은 ! 규칙(!config/**)은 위에서 막은 것을 되살리니 꼭 필요한 것만 좁게 쓴다
# 추적을 끊어도 예전 커밋에는 남는다. 이미 올라간 키는 교체가 먼저다''',
})

if __name__ == '__main__':
    preview(b)
