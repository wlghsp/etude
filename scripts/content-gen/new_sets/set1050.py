import sys, os, base64; sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..')); from gen_pilot_sets import *
# 세트 1050: 미들웨어 단원 28(보안·시크릿) 실습 — Vault 실습 1008 바로 뒤에 둔다.
# 근거: 2026-12-05 실습 비율 보강(Jiho "실습 비율 높이는 작업 진행하죠 남은것들"). 미들웨어 분야 실습 문항 비율 25.9%(공개 기준 29%),
#   단원 28 은 19%이고 실습은 1008(Vault 현장 파일 읽기) 하나뿐이다. 번호 1050~1059 는 2026-12-05 실습 비율 보강용.
# 샌드박스 linux: 이미지의 진짜 git·openssl 로 한다. Vault 가 없어도 시크릿 운영의 흔한 사고(저장소에 비밀 커밋, 추적 중인 .env,
#   만료 직전 인증서, 짝이 안 맞는 키)는 진짜 명령으로 다룰 수 있다. git filter-repo 는 이미지에 없어 git 에 들어 있는 filter-branch 를 쓴다.
# 비교한 세트: 110·111(Vault 퀴즈), 1008(Vault 파일), 1023(HAProxy TLS: PEM 합치기·인증서 교체), Git 분야(되돌리기·reflog).
#   겹치지 않게 TLS 종료는 빼고 만료 점검·키 짝 찾기만, Git 은 "비밀 유출" 관점(찾기·기록에서 지우기·막는 훅·추적 끊기)만 다룬다.
# 값은 실행마다 무작위이고 정답은 /var/tmp/.lab_answer 에 남긴다(학습자가 root 라 읽을 수 있지만 위협 모델 안이다. 1008 과 같은 방식).

A = '/srv/app'

def put(path, text):
    return f"echo {base64.b64encode(text.encode()).decode()} | base64 -d > {path}"

COMMON = r'''set -e
cd /
rm -rf /srv/app /srv/certs /srv/tls /tmp/*.txt /tmp/.g /var/tmp/.lab_answer /var/tmp/.lab_*
git config --global user.name "dev" ; git config --global user.email "dev@example.com"
git config --global init.defaultBranch main ; git config --global advice.detachedHead false
rnd() { tr -dc 'A-Za-z0-9' </dev/urandom | head -c "$1"; }
c() { git -C /srv/app add -A && git -C /srv/app commit -qm "$1"; }
# 운영 설정 파일이 들어갔다가 비밀번호가 채워지고 나중에 지워진 저장소를 만든다
leaky_repo() {
  mkdir -p /srv/app && git -C /srv/app init -q
  printf '# order-api\n' > /srv/app/README.md; printf 'print("v1")\n' > /srv/app/app.py; c "first commit"
  mkdir -p /srv/app/config; printf 'DB_HOST=db.dev\nDB_PASSWORD=devpass\n' > /srv/app/config/dev.env; c "add dev config"
  for i in $(seq 1 $(( 1 + RANDOM % 3 ))); do printf 'print("v%s")\n' "$i$RANDOM" > /srv/app/app.py; c "app: change $i"; done
  printf 'DB_HOST=db.prod\nDB_PASSWORD=\n' > /srv/app/config/prod.env; c "add prod config template"
  for i in $(seq 1 $(( 1 + RANDOM % 3 ))); do printf '\n- note %s\n' "$i" >> /srv/app/README.md; c "docs: note $i"; done
  PW=$(rnd 16); printf 'DB_HOST=db.prod\nDB_PASSWORD=%s\n' "$PW" > /srv/app/config/prod.env; c "fix prod config"
  git -C /srv/app rev-parse HEAD > /var/tmp/.lab_leak
  git -C /srv/app rev-parse HEAD:config/prod.env > /var/tmp/.lab_blob
  for i in $(seq 1 $(( 1 + RANDOM % 3 ))); do printf 'print("w%s")\n' "$i$RANDOM" > /srv/app/app.py; c "app: tweak $i"; done
  git -C /srv/app rm -q config/prod.env; c "remove prod config"
  printf 'print("final%s")\n' "$RANDOM" > /srv/app/app.py; c "app: final"
  git -C /srv/app show HEAD:app.py | sha256sum > /var/tmp/.lab_app; git -C /srv/app show HEAD:README.md | sha256sum > /var/tmp/.lab_readme
  git -C /srv/app show HEAD:config/dev.env | sha256sum > /var/tmp/.lab_dev
}
'''

def setup(body):
    script = COMMON + body
    return put('/var/tmp/.s.sh', script) + ' && bash /var/tmp/.s.sh; rc=$?; rm -f /var/tmp/.s.sh; exit $rc'

S1 = setup('leaky_repo\n')
S2 = setup('leaky_repo\n')
S3 = setup(r'''mkdir -p /srv/app && git -C /srv/app init -q
printf '# order-api\n' > /srv/app/README.md; printf 'print("v1")\n' > /srv/app/app.py; c "first commit"
''')
S4 = setup(r'''mkdir -p /srv/app && git -C /srv/app init -q
printf '# order-api\n' > /srv/app/README.md; printf 'print("v1")\n' > /srv/app/app.py; printf '*.log\n__pycache__/\n' > /srv/app/.gitignore
printf 'API_TOKEN=%s\nDEBUG=0\n' "$(rnd 24)" > /srv/app/.env; c "first commit"
printf 'print("v2")\n' > /srv/app/app.py; c "app: v2"
# 로컬에서 쓰는 값으로 바꿔 둔 상태(아직 커밋 안 함). 이 내용을 잃으면 안 된다
printf 'API_TOKEN=%s\nDEBUG=1\n' "$(rnd 24)" > /srv/app/.env
sha256sum /srv/app/.env | cut -d' ' -f1 > /var/tmp/.lab_env; git -C /srv/app rev-list --count HEAD > /var/tmp/.lab_n
''')
S5 = setup(r'''mkdir -p /srv/certs; cd /srv/certs
names=$(printf 'api\nadmin\nmail\nvpn\nwiki\nsso\nregistry\ngit\n' | shuf | head -7); k=0; : > /var/tmp/.lab_answer
for n in $names; do k=$(( k + 1 ))
  if [ $k -le $(( 2 + RANDOM % 2 )) ]; then d=$(( 2 + RANDOM % 24 )); echo "$n.crt" >> /var/tmp/.lab_answer; else d=$(( 40 + RANDOM % 700 )); fi
  openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -keyout /dev/null -out $n.crt -days $d -subj "/CN=$n.example.com" 2>/dev/null
done
sort -o /var/tmp/.lab_answer /var/tmp/.lab_answer
''')
S6 = setup(r'''mkdir -p /srv/tls; cd /srv/tls
for i in 1 2 3 4; do openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 -out key$i.pem 2>/dev/null; done
chmod 644 key*.pem; m=$(( 1 + RANDOM % 4 ))
openssl req -x509 -new -key key$m.pem -out server.crt -days 365 -subj "/CN=api.example.com" 2>/dev/null
sha256sum server.crt | cut -d" " -f1 > /var/tmp/.lab_crt
''')

RL = lambda: f'git -C {A}'

b = SetBuilder(1050, '비밀이 샌 저장소와 인증서 다루기: 유출 커밋 찾기, 기록에서 지우기, 막는 훅, .env 추적 끊기, 만료 임박 인증서, 짝 맞는 키',
               '시크릿 사고는 대개 저장소와 인증서에서 납니다. 진짜 git 과 openssl 로, 기록 속에 숨은 비밀번호를 찾고, 모든 기록에서 지워 되살릴 수 없게 하고, '
               '다음에는 커밋 단계에서 막는 훅을 걸고, 실수로 추적 중인 .env 를 로컬 값은 지키며 저장소에서 빼 봅니다. 이어서 곧 만료될 인증서를 골라내고, '
               '여러 키 가운데 인증서와 짝이 맞는 키를 찾아 안전한 권한으로 둡니다.',
               'linux', '배포 파이프라인', 157, 0, '🔑',
               [{"title": "git log -G / -S (Pro Git)", "url": "https://git-scm.com/docs/git-log"},
                {"title": "git filter-branch", "url": "https://git-scm.com/docs/git-filter-branch"},
                {"title": "GitHub: 저장소에서 민감한 데이터 제거", "url": "https://docs.github.com/ko/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository"},
                {"title": "githooks (pre-commit)", "url": "https://git-scm.com/docs/githooks"},
                {"title": "openssl x509", "url": "https://docs.openssl.org/3.0/man1/openssl-x509/"}], 1050)
b.use_case = '비밀번호가 저장소에 커밋됐거나 인증서 만료·키 짝 문제로 장애가 날 때, 찾아내고 지우고 다시 안 생기게 막는 일을 직접 할 수 있어요.'

# 1
b.nt('운영 비밀번호가 처음 들어간 커밋 찾기',
     f'`{A}` 저장소에 운영 설정 `config/prod.env` 가 들어갔다가 지금은 지워져 있습니다. 보안팀이 **운영 DB 비밀번호 값이 처음 들어간 커밋**이 언제인지 묻습니다.\n\n'
     '그 커밋의 전체 해시(40자)를 `/tmp/leak.txt` 에 쓰세요. 빈 값(`DB_PASSWORD=`)만 있던 커밋은 답이 아닙니다.',
     '지금 파일이 없어도 `git log` 에 경로를 주면 그 파일을 건드린 커밋이 나옵니다. 내용 변화로 커밋을 찾는 옵션(`-G 정규식`, `-S 문자열`)과 `-p` 로 바뀐 줄을 함께 보세요. 지운 커밋도 같은 줄을 바꾼 커밋입니다.',
     f"cd {A}\ngit log --oneline -- config/prod.env\ngit log -p -- config/prod.env | grep -E '^(commit|[-+]DB_PASSWORD)'\n"
     "git log -G 'DB_PASSWORD=.+' --format=%H -- config/prod.env | tail -1 > /tmp/leak.txt\ncat /tmp/leak.txt\n\n"
     "# -G 는 바뀐 줄이 정규식에 맞는 커밋을 모두 고른다(넣은 커밋과 지운 커밋). 가장 오래된 것이 처음 들어간 커밋이다.\n"
     "# 지워도 기록에는 남는다. 이 커밋이 푸시된 때부터 비밀번호는 샌 것으로 본다",
     S1,
     [chk('/tmp/leak.txt 에 커밋 해시를 썼다', 'grep -qxE "[0-9a-f]{40}" /tmp/leak.txt'),
      chk('비밀번호 값이 처음 들어간 커밋이다', '[ "$(cat /tmp/leak.txt)" = "$(cat /var/tmp/.lab_leak)" ]')])

# 2
b.nt('모든 기록에서 운영 설정 파일 지우기',
     f'`{A}` 의 **모든 커밋**에서 `config/prod.env` 를 없애세요. 기록을 고친 뒤 남는 백업(원래 기록을 가리키는 참조, reflog)까지 정리해서, '
     '예전 비밀번호가 담긴 파일 내용이 저장소 안에 **객체로도 남지 않게** 해야 합니다.\n\n'
     '`config/prod.env` 말고 다른 파일(`app.py`, `README.md`, `config/dev.env`)의 최신 내용은 그대로여야 합니다. (이 이미지에는 git filter-repo 가 없어 git 에 들어 있는 filter-branch 를 씁니다.)',
     '`git filter-branch --index-filter` 는 커밋마다 작업 트리를 꺼내지 않고 인덱스에서만 파일을 지워 빠릅니다. 파일이 없는 커밋에서도 실패하지 않게 하는 `git rm` 옵션이 있습니다. '
     '고친 뒤 `refs/original/` 아래 백업 참조와 reflog 가 옛 커밋을 붙잡고 있으면 gc 가 객체를 지우지 못합니다. (`FILTER_BRANCH_SQUELCH_WARNING=1` 을 주면 시작 전 경고와 대기를 건너뜁니다.)',
     f"cd {A}\nexport FILTER_BRANCH_SQUELCH_WARNING=1\n"
     "git filter-branch --index-filter 'git rm -q --cached --ignore-unmatch config/prod.env' -- --all\n"
     "git log --all --oneline -- config/prod.env   # 아무것도 안 나와야 한다\n"
     "git for-each-ref --format='%(refname)' refs/original/ | xargs -r -n1 git update-ref -d\n"
     "git reflog expire --expire=now --all\ngit gc -q --prune=now\ngit count-objects -v\n\n"
     "# 기록을 고쳐도 이미 푸시된 비밀번호는 다른 사람의 클론·CI 캐시에 남는다. 비밀번호 교체가 먼저고, 기록 정리는 그 뒤에 하는 뒷정리다.\n"
     "# 원격에는 git push --force --all 로 올리고, 다른 사람은 다시 클론해야 한다",
     S2,
     [chk('어느 커밋에도 config/prod.env 가 없다', f'[ -z "$({RL()} log --all --format=%H -- config/prod.env)" ]'),
      chk('옛 비밀번호가 담긴 객체가 저장소에 남지 않았다', f'! {RL()} cat-file -e "$(cat /var/tmp/.lab_blob)" 2>/dev/null'),
      chk('다른 파일의 최신 내용은 그대로다',
          f'[ "$({RL()} show HEAD:app.py | sha256sum)" = "$(cat /var/tmp/.lab_app)" ] && [ "$({RL()} show HEAD:README.md | sha256sum)" = "$(cat /var/tmp/.lab_readme)" ] && '
          f'[ "$({RL()} show HEAD:config/dev.env | sha256sum)" = "$(cat /var/tmp/.lab_dev)" ]')])

# 3
GH = (f'rm -rf /tmp/.g && cp -a {A} /tmp/.g && cd /tmp/.g && git reset -q --hard && '
      'try() { printf "%s\\n" "$1" > "$2" && git add "$2" && git commit -qm t >/dev/null 2>&1; r=$?; git reset -q --hard HEAD >/dev/null 2>&1; rm -f "$2"; return $r; }; ')
b.nt('비밀이 든 커밋을 막는 pre-commit 훅 걸기',
     f'`{A}` 저장소에 pre-commit 훅을 걸어, 커밋하려는 변경(스테이징된 내용)에 다음 중 하나가 **새로 들어가면** 커밋을 거부하게 하세요.\n\n'
     '- AWS 액세스 키 모양: `AKIA` 뒤에 대문자·숫자 16자\n- 값이 있는 비밀번호 줄: `PASSWORD=` 뒤에 공백이 아닌 글자가 이어짐 (`DB_PASSWORD=abc` 는 막고, 값이 빈 `DB_PASSWORD=` 는 허용)\n\n'
     '평범한 변경은 그대로 커밋되어야 합니다. 거부할 때는 이유를 한 줄 알려 주면 좋습니다.',
     '훅은 `.git/hooks/pre-commit` 실행 파일이고, 0 이 아닌 값으로 끝나면 커밋이 멈춥니다. 스테이징된 변경은 `git diff --cached` 로 보고, 추가된 줄은 `+` 로 시작합니다. 실행 권한을 잊지 마세요.',
     f"cat > {A}/.git/hooks/pre-commit <<'EOF'\n#!/bin/sh\n"
     "if git diff --cached -U0 | grep '^+' | grep -qE 'AKIA[0-9A-Z]{16}|PASSWORD=[^[:space:]]'; then\n"
     "  echo '비밀번호나 키가 들어 있어 커밋을 막았습니다. 값은 비밀 저장소에 두세요.' >&2\n  exit 1\nfi\nEOF\n"
     f"chmod +x {A}/.git/hooks/pre-commit\ncd {A} && echo 'k=AKIAABCDEFGHIJKLMNOP' > t.txt && git add t.txt && git commit -m test; git reset -q t.txt; rm t.txt\n\n"
     "# 훅은 각자의 .git 안에 있어 클론해도 따라가지 않는다. 팀 전체에는 pre-commit 프레임워크·서버 쪽 검사(push 보호, CI 의 시크릿 스캔)를 함께 쓴다",
     S3,
     [chk('훅이 실행 파일로 있다', f'[ -x {A}/.git/hooks/pre-commit ]'),
      chk('AWS 키가 든 커밋을 막는다', GH + 'k="AKIA$(tr -dc A-Z0-9 </dev/urandom | head -c 16)"; ! try "aws_key=$k" leak1.txt'),
      chk('값이 있는 비밀번호 줄을 막는다', GH + '! try "DB_PASSWORD=$(tr -dc a-z0-9 </dev/urandom | head -c 9)" leak2.env'),
      chk('빈 비밀번호 줄과 평범한 변경은 커밋된다', GH + 'try "DB_PASSWORD=" tmpl.env && try "hello $RANDOM" ok.txt')])

# 4
b.nt('추적 중인 .env 를 저장소에서 빼기',
     f'`{A}` 에 토큰이 든 `.env` 가 실수로 커밋되어 추적되고 있습니다. 지금 작업 폴더의 `.env` 는 로컬에서 쓰려고 고쳐 둔 내용입니다.\n\n'
     '`.env` 를 **저장소에서만** 빼고(작업 폴더의 파일과 지금 내용은 그대로), 앞으로 `git add -A` 를 해도 다시 들어가지 않게 한 뒤, 이 변경을 커밋 하나로 남기세요. 끝나면 `git status` 에 남은 변경이 없어야 합니다.',
     '`git rm` 에는 작업 폴더의 파일은 두고 인덱스에서만 빼는 옵션이 있습니다. 다시 안 들어가게 하는 설정 파일은 이미 저장소에 있습니다.',
     f"cd {A}\ngit rm --cached .env\necho '.env' >> .gitignore\ngit add .gitignore\ngit commit -m 'stop tracking .env'\ngit status --short\ngit check-ignore -v .env\n\n"
     "# 추적만 끊어도 예전 커밋에는 토큰이 남아 있다. 이미 푸시했다면 토큰을 교체한다(앞 문제처럼 기록 정리는 그다음).\n"
     "# git update-index --assume-unchanged 는 추적을 끊는 것이 아니라 변경을 못 본 척하는 것이라 이 목적에 맞지 않다",
     S4,
     [chk('작업 폴더의 .env 와 로컬 내용이 그대로다', f'[ "$(sha256sum {A}/.env 2>/dev/null | cut -d" " -f1)" = "$(cat /var/tmp/.lab_env)" ]'),
      chk('.env 가 최신 커밋에 없다', f'! {RL()} cat-file -e HEAD:.env 2>/dev/null && ! {RL()} ls-files --error-unmatch .env >/dev/null 2>&1'),
      chk('.env 는 무시 대상이다', f'{RL()} check-ignore -q .env'),
      chk('변경을 커밋 하나로 남겼고 남은 변경이 없다',
          f'[ "$({RL()} rev-list --count HEAD)" = "$(( $(cat /var/tmp/.lab_n) + 1 ))" ] && [ -z "$({RL()} status --porcelain)" ]')])

# 5
b.nt('30일 안에 만료되는 인증서 고르기',
     '`/srv/certs` 에 여러 서비스의 인증서(`*.crt`)가 있습니다. **지금부터 30일 안에 만료되는** 인증서의 파일 이름만 한 줄에 하나씩 `/tmp/expiring.txt` 에 쓰세요(예: `api.crt`).',
     '`openssl x509` 로 만료 시각(`-enddate`)을 볼 수 있고, `-checkend 초` 는 그 시간 안에 만료되면 0 이 아닌 값으로 끝납니다. 30일은 2592000초입니다.',
     "cd /srv/certs\nfor f in *.crt; do echo \"$f $(openssl x509 -in $f -noout -enddate)\"; done\n"
     "for f in *.crt; do openssl x509 -in \"$f\" -noout -checkend 2592000 >/dev/null || echo \"$f\"; done > /tmp/expiring.txt\ncat /tmp/expiring.txt\n\n"
     "# -checkend 는 모니터링 스크립트에 바로 쓰기 좋다. 운영 중인 서버의 인증서는 openssl s_client -connect 호스트:443 | openssl x509 -noout -enddate 로 본다",
     S5,
     [chk('/tmp/expiring.txt 를 만들었다', '[ -s /tmp/expiring.txt ]'),
      chk('30일 안에 만료되는 인증서만 모두 골랐다', '[ "$(sed "s#.*/##" /tmp/expiring.txt | grep -v "^$" | sort | tr "\\n" " ")" = "$(tr "\\n" " " < /var/tmp/.lab_answer)" ]')])

# 6
b.nt('인증서와 짝이 맞는 키 찾아 안전하게 두기',
     '`/srv/tls` 에 인증서 `server.crt` 와 키 파일 4개(`key1.pem`~`key4.pem`)가 있습니다. 누가 키를 섞어 두어서 어느 것이 이 인증서의 키인지 모릅니다.\n\n'
     '`server.crt` 는 그대로 두고, 짝이 맞는 키를 `/srv/tls/server.key` 로 복사하고, 그 파일은 **소유자만 읽고 쓸 수 있게** 권한을 주세요.',
     '인증서에는 공개키가 들어 있고, 개인키에서도 공개키를 뽑을 수 있습니다(`openssl x509 -pubkey`, `openssl pkey -pubout`). 둘이 같으면 짝입니다. 이 키들은 EC 키라 RSA 의 modulus 비교는 쓸 수 없습니다.',
     "cd /srv/tls\nc=$(openssl x509 -in server.crt -noout -pubkey | sha256sum)\n"
     "for k in key*.pem; do [ \"$(openssl pkey -in $k -pubout | sha256sum)\" = \"$c\" ] && echo $k; done\n"
     "k=$(for k in key*.pem; do [ \"$(openssl pkey -in $k -pubout | sha256sum)\" = \"$c\" ] && echo $k; done)\n"
     "cp \"$k\" server.key\nchmod 600 server.key\nls -l server.key\n\n"
     "# 짝이 안 맞는 키로 서버를 띄우면 nginx 는 'key values mismatch', haproxy 는 'inconsistencies between private key and certificate' 로 시작을 거부한다.\n"
     "# 개인키가 누구나 읽을 수 있으면 같은 서버의 다른 계정도 인증서를 사칭할 수 있다",
     S6,
     [chk('server.key 가 원래 인증서와 짝이 맞는 키다',
          '[ "$(sha256sum /srv/tls/server.crt | cut -d" " -f1)" = "$(cat /var/tmp/.lab_crt)" ] && [ -f /srv/tls/server.key ] && [ "$(openssl pkey -in /srv/tls/server.key -pubout 2>/dev/null | sha256sum)" = "$(openssl x509 -in /srv/tls/server.crt -noout -pubkey | sha256sum)" ]'),
      chk('server.key 는 소유자만 읽고 쓸 수 있다', '[ "$(stat -c %a /srv/tls/server.key)" = 600 ]')])

b.choice('푸시된 비밀번호를 발견했을 때 가장 먼저',
         '어제 원격 저장소에 운영 DB 비밀번호가 든 커밋이 푸시된 것을 방금 알았습니다. 가장 먼저 할 일은 무엇인가요?',
         '기록을 고치는 동안에도 이미 받아 간 사람·시스템에는 비밀번호가 남아 있습니다.',
         ['비밀번호를 바꾸고 옛 비밀번호를 쓸 수 없게 한다', '기록에서 파일을 지우고 강제 푸시한다', '파일을 지우는 커밋을 새로 올린다', '저장소를 비공개로 바꾼다'], 0,
         '이미 푸시된 비밀은 클론·포크·CI 캐시·로그에 복사됐다고 보고, 먼저 교체(폐기)해 쓸모없게 만듭니다. 기록 정리와 강제 푸시는 그 뒤의 뒷정리이고, 지우는 커밋만 올리면 예전 커밋에 그대로 남습니다.')

b.order('비밀 유출 사고를 처리하는 순서',
        '저장소에 클라우드 액세스 키가 커밋되어 푸시된 것을 알았습니다. 처리 순서로 카드를 놓으세요.',
        '피해를 막는 일이 먼저, 흔적 정리가 그다음, 재발 방지가 마지막입니다.',
        ['기록에서 파일을 지우고 강제 푸시한 뒤 다른 사람은 다시 클론하게 한다', '키를 폐기하고 새 키를 발급해 서비스에 넣는다', 'pre-commit 훅과 CI 의 시크릿 스캔으로 재발을 막는다', '유출된 키로 그사이 어떤 호출이 있었는지 접근 기록을 확인한다'], [1, 3, 0, 2],
        '먼저 키를 폐기·교체해 더 쓰이지 못하게 하고, 유출된 동안 악용이 있었는지 접근 기록을 봅니다. 그다음 기록에서 지우고 강제 푸시해 흔적을 정리하고, 훅과 스캔으로 다시 생기지 않게 막습니다.')

# 화면 풀이: 사람이 하는 순서 (위 nt 의 정답은 검증용으로 남는다)
from plain_sol import EX, plain
plain(b, {
    1: EX + '''cd /srv/app
# 이 파일을 바꾼 커밋을 오래된 것부터, 바뀐 내용과 함께 본다. -- 는 뒤가 파일 이름이라는 표시다
git log -p --reverse -- config/prod.env

# +DB_PASSWORD= 뒤에 값이 처음으로 붙은 커밋의 해시다
echo 805d4f38da03807d5cf8ed05277ec22b11fd316b > /tmp/leak.txt

# 커밋이 많으면 git log -G 'DB_PASSWORD=.' -- config/prod.env 로 그 줄을 바꾼 커밋만 볼 수 있다
# 지워도 기록에는 남는다. 이 커밋이 푸시된 때부터 비밀번호는 샌 것으로 본다''',
    6: EX + '''cd /srv/tls
# 인증서에 든 공개키와, 키마다 만든 공개키의 해시를 견준다
openssl x509 -in server.crt -noout -pubkey | sha256sum
for f in key*.pem; do echo "$f $(openssl pkey -in $f -pubout | sha256sum)"; done

# 같은 값이 나온 키가 짝이다
cp key3.pem server.key
chmod 600 server.key
ls -l server.key

# 짝이 안 맞는 키로 서버를 띄우면 nginx 는 'key values mismatch', haproxy 는 'inconsistencies between private key and certificate' 로 시작을 거부한다.
# 개인키가 누구나 읽을 수 있으면 같은 서버의 다른 계정도 인증서를 사칭할 수 있다'''
})

# 뼈대에서 핵심 줄만 채우기 (skel_sol.py)
from skel_sol import skel
skel(b, {
    3: dict(file='/srv/app/.git/hooks/pre-commit', runs=['cd /srv/app; echo \'k=AKIAABCDEFGHIJKLMNOP\' > t.txt; git add t.txt; sh .git/hooks/pre-commit; echo "rc=$?"; git reset -q t.txt; rm t.txt'], code=r'''
#!/bin/sh
# 0 이 아닌 값으로 끝나면 커밋이 막힌다

#[ 스테이징된 변경에서 새로 들어가는 줄(+ 로 시작하는 줄)만 added 에 담는다 (git diff 의 --cached)
#> --cached 가 있어야 커밋될 내용을 본다. 빼면 작업 폴더에서 아직 스테이징하지 않은 변경을 보게 된다
#| added=
added=$(git diff --cached | grep '^+')
#]

#[ added 에 두 모양 가운데 하나라도 있으면 bad=1 로 둔다 (grep -qE '모양1|모양2')
#> [0-9A-Z]{16} 은 대문자나 숫자 16자, [^[:space:]] 는 공백이 아닌 글자 하나다. 값이 빈 DB_PASSWORD= 는 뒤에 글자가 없어 맞지 않는다
if echo "$added" | grep -qE 'AKIA[0-9A-Z]{16}|PASSWORD=[^[:space:]]'; then bad=1; fi
#]

if [ "$bad" = 1 ]; then
  echo '비밀번호나 키가 들어 있어 커밋을 막았습니다. 값은 비밀 저장소에 두세요.' >&2
  exit 1
fi
'''),
})

if __name__ == '__main__':
    preview(b)
